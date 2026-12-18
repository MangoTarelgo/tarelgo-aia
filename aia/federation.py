"""TarelGo AIA 1.1.0 — federation core DATA (TGF v2.5 §5, R1): no network.

The local draft federation: ``tgf_``, ``federation_name`` (generated,
rename ONCE -> ``federation_rename_locked``), ``federation_core_tga``
(the first AIA-founder, immutable while the federation exists), the
unified participant registry (``node | external | federation``), charter
structure, trust anchors, certificates (exactly ONE ``is_default`` among
active) and basic capability negotiation. Members live in
``federation_members`` (roles core/member/provider/consumer); in 1.1.0
the only real member is the core itself — ``external`` rows (``tgw_``)
are reserved data, never created here.

Governance machinery (probation, revocation endpoint, voting, multi-
federation join) is 2.0.0 — the tables and field placeholders already
exist so the migration stays idempotent.
"""
import json
from datetime import datetime, timezone

from . import config, db, identity
from .fedtransport import LocalDraftProvider

NAME_MIN, NAME_MAX = 3, 64
ROLES = ("core", "member", "provider", "consumer")
STATUSES = ("candidate", "active", "probation", "degraded", "revoked")
KINDS = ("node", "external", "federation")


class FederationError(ValueError):
    """A federation data operation refused (code maps to HTTP 400 in routes)."""


class FederationLocked(FederationError):
    """rename-once enforced: ``federation_rename_locked=true``."""


class PermissionDenied(PermissionError):
    """Only the federation core / Architector may do this."""


def _audit(action: str, details: str = "", actor: str = "federation") -> None:
    try:
        db.ex("INSERT INTO audit_log(ip,actor,action,details) VALUES(?,?,?,?)",
              ["local", actor, action, details[:2000]])
    except Exception:  # noqa: BLE001
        pass


def _bell(level: str, message: str) -> None:
    try:
        db.event(level, "federation", message)
    except Exception:  # noqa: BLE001
        pass


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ charter
def charter_structure(version: int = 1) -> dict:
    """The charter STRUCTURE (§5: версия, hash, подпись). The charter text
    itself arrives with 2.0 governance; R1 fixes the shape and hashes it."""
    return {
        "version": version,
        "title": "TarelGo Federation Charter (draft)",
        "principles": [
            "identity sovereignty: a federation never owns a node ID",
            "irreversible actions are never federated without HITL",
            "silence never approves",
        ],
        "hash": "",
        "signature": "",
    }


def certificate_structure() -> list[str]:
    """The canonical certificate field list (§5, P3-13)."""
    return ["federation_id", "tga", "instance_id_hash", "pubkey", "role", "caps",
            "quotas", "issued_at", "expires_at", "signature_of_federation",
            "priority", "is_default", "certificate_hash"]


# ------------------------------------------------------------------ mode gate
def _require_preview() -> None:
    """Draft operations need TARELGO_FEDERATION_MODE=preview (§1 mode table:
    off = "federation core не используется"; core = available in 2.0)."""
    if config.FEDERATION_MODE == "core":
        raise identity.FederationModeError(
            "TARELGO_FEDERATION_MODE=core is the AIA 2.0 Federation Core — "
            "available in 2.0 (this kernel is 1.1.0)")
    if config.FEDERATION_MODE != "preview":
        raise FederationError(
            "federation operations need TARELGO_FEDERATION_MODE=preview "
            "(current mode: off — the federation core is not in use)")


# ------------------------------------------------------------------ draft
def create_draft(name: str = "", actor_tga: str = "") -> dict:
    """Create the LOCAL DRAFT federation (§5): core = this node's ``tga_``,
    members = the core row only. R1 never joins anything — no network."""
    _require_preview()
    ident = identity.load_or_create()
    if get_active():
        raise FederationError("this node already has an active draft federation")
    actor = actor_tga or ident["tga"]
    if actor != ident["tga"]:
        raise PermissionDenied("only this node's own tga_ may create its draft federation")
    tgf = ident["tgf"]
    fed_name = (name or config.TARELGO_FEDERATION_NAME or
                f"Federation {tgf}").strip()[:NAME_MAX]
    if len(fed_name) < NAME_MIN:
        raise FederationError(f"federation_name must be {NAME_MIN}..{NAME_MAX} characters")
    db.ex(
        "INSERT INTO federations(tgf, federation_name, federation_core_tga, "
        "federation_rename_locked, federation_url, charter_version, charter_hash, "
        "charter_signature, trust_anchors, status) VALUES(?,?,?,?,?,?,?,?,?,?)",
        [tgf, fed_name, ident["tga"], 0, "", 1, "", "", "[]", "draft"])
    # the unified participant registry (§5): this node, kind=node
    db.ex("INSERT OR REPLACE INTO participants(kind,pid,subtype,status,meta) "
          "VALUES('node',?,'','active',?)",
          [ident["tga"], identity.obj_hash({"tga": ident["tga"], "kind": "node"})])
    # the core member row (member_id == federation_core_tga, role=core)
    add_member(tgf, ident["tga"], kind="node", role="core", status="active")
    # the self certificate (signed with the node key, is_default=1)
    cert = LocalDraftProvider(tgf).issue_self_certificate(role="core")
    db.ex(
        "INSERT INTO certificates(federation_id,tga,instance_id_hash,pubkey,role,caps,"
        "quotas,issued_at,expires_at,signature,status,priority,is_default,certificate_hash) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [cert["federation_id"], cert["tga"], cert["instance_id_hash"], cert["pubkey"],
         cert["role"], identity.canonical_json(cert["caps"]).decode("utf-8"),
         identity.canonical_json(cert["quotas"]).decode("utf-8"), cert["issued_at"],
         cert["expires_at"], cert["signature_of_federation"], "active",
         cert["priority"], cert["is_default"], cert["certificate_hash"]])
    _audit("federation.draft.create", f"tgf={tgf} name={fed_name!r} core={ident['tga']}")
    _bell("info", f"Draft federation created: {fed_name} ({tgf}), core {ident['tga']}. "
                  f"federation_name may be changed ONCE.")
    return get_active_dict()


def get_active() -> dict | None:
    row = db.one("SELECT * FROM federations WHERE status!='dissolved' "
                 "ORDER BY created_at DESC LIMIT 1")
    return dict(row) if row else None


def get_active_dict() -> dict | None:
    fed = get_active()
    if not fed:
        return None
    ident = identity.load_or_create()
    members = db.q("SELECT COUNT(*) c FROM federation_members WHERE federation_id=?",
                   [fed["tgf"]])
    cert = db.one("SELECT * FROM certificates WHERE federation_id=? AND status='active' "
                  "ORDER BY is_default DESC, priority DESC LIMIT 1", [fed["tgf"]])
    fed = dict(fed)
    fed["members_count"] = members[0]["c"] if members else 0
    fed["certificate"] = dict(cert) if cert else None
    fed["is_core"] = fed["federation_core_tga"] == ident["tga"]
    fed["role_label"] = "Core" if fed["is_core"] else "Member"
    fed["rename_allowed"] = bool(fed["is_core"] and not fed["federation_rename_locked"])
    return fed


# ------------------------------------------------------------------ members
def add_member(federation_id: str, member_id: str, kind: str = "node",
               role: str = "member", status: str = "candidate") -> None:
    """Insert one member row. In 1.1.0 only the CORE row is created (by
    create_draft); external members (``tgw_``) are a 2.0 concept — refused
    here so the draft can never quietly grow a network."""
    if kind not in KINDS:
        raise FederationError(f"member_kind must be one of {KINDS}")
    if role not in ROLES:
        raise FederationError(f"role must be one of {ROLES}")
    if status not in STATUSES:
        raise FederationError(f"status must be one of {STATUSES}")
    if kind == "external":
        raise FederationError(
            "external members (tgw_) join through the Ways Hub — available in 2.0")
    db.ex("INSERT OR REPLACE INTO federation_members(federation_id,member_id,"
          "member_kind,role,status,joined_at) VALUES(?,?,?,?,?,?)",
          [federation_id, member_id, kind, role, status, _now()])


def members(federation_id: str | None = None) -> list[dict]:
    fed = federation_id or (get_active() or {}).get("tgf")
    if not fed:
        return []
    return [dict(r) for r in db.q(
        "SELECT * FROM federation_members WHERE federation_id=? ORDER BY role, member_id",
        [fed])]


# ------------------------------------------------------------------ rename once
def rename_federation(new_name: str, actor_tga: str) -> dict:
    """One-time rename (§2, §9): only the federation core (the founder AIA)
    / Architector, only while ``federation_rename_locked=false``. After the
    first rename the flag locks forever and a second attempt is refused."""
    fed = get_active()
    if not fed:
        raise FederationError("no active federation to rename")
    if str(actor_tga) != fed["federation_core_tga"]:
        _audit("federation.rename.denied", f"actor {actor_tga} is not the core "
                f"{fed['federation_core_tga']}")
        raise PermissionDenied("only federation_core_tga (the founder) may rename "
                               "the federation")
    if fed["federation_rename_locked"]:
        _audit("federation.rename.denied", "rename_locked=true (already renamed once)")
        raise FederationLocked(
            "federation_name was already changed once — rename is locked forever")
    name = str(new_name).strip()[:NAME_MAX]
    if len(name) < NAME_MIN:
        raise FederationError(f"federation_name must be {NAME_MIN}..{NAME_MAX} characters")
    db.ex("UPDATE federations SET federation_name=?, federation_renamed_at=?, "
          "federation_rename_locked=1 WHERE tgf=?", [name, _now(), fed["tgf"]])
    _audit("federation.rename", f"tgf={fed['tgf']} {fed['federation_name']!r} -> {name!r} "
            f"(rename_locked=true; member notifications go out in 2.0.0)")
    _bell("warn", f"Federation renamed (one-time right used): {fed['federation_name']} "
                  f"-> {name}. Further renames are locked.")
    return get_active_dict()


# ------------------------------------------------------------------ certificates
def certificates(federation_id: str | None = None, active_only: bool = True) -> list[dict]:
    fed = federation_id or (get_active() or {}).get("tgf")
    if not fed:
        return []
    sql = "SELECT * FROM certificates WHERE federation_id=?"
    if active_only:
        sql += " AND status='active'"
    sql += " ORDER BY is_default DESC, priority DESC, id"
    return [dict(r) for r in db.q(sql, [fed])]


def set_default_certificate(cert_id: int) -> None:
    """Multi-federation rule (§5): exactly ONE ``is_default`` among active;
    a second one is a hard error (HTTP 400 in routes) + audit."""
    active = certificates(active_only=True)
    target = next((c for c in active if int(c["id"]) == int(cert_id)), None)
    if target is None:
        raise FederationError("certificate is unknown or not active")
    if target["is_default"]:
        return  # already the default — nothing to change
    if any(c["is_default"] for c in active):
        # Re-pointing by hand would create a second default (or a window
        # with none): refuse strictly, R1 keeps the invariant set at issue.
        _audit("federation.default.denied", f"second default requested (cert {cert_id})")
        raise FederationError(
            "exactly one default certificate is allowed among active "
            "(is_default) — request refused (HTTP 400)")
    db.ex("UPDATE certificates SET is_default=1 WHERE id=?", [int(cert_id)])
    _audit("federation.default.set", f"cert {cert_id}")


def verify_certificate_integrity(cert_row: dict) -> dict:
    """Recompute the certificate hash of a stored row (tamper check)."""
    if not cert_row:
        return {"ok": False, "detail": "no certificate"}
    cert = {
        "federation_id": cert_row["federation_id"], "tga": cert_row["tga"],
        "instance_id_hash": cert_row["instance_id_hash"], "pubkey": cert_row["pubkey"],
        "role": cert_row["role"],
        "caps": _json_or(cert_row["caps"], {}),
        "quotas": _json_or(cert_row["quotas"], {}),
        "issued_at": cert_row["issued_at"], "expires_at": cert_row["expires_at"],
        "signature_of_federation": cert_row["signature"],
        "priority": cert_row["priority"], "is_default": cert_row["is_default"],
    }
    stored = cert_row.get("certificate_hash") or ""
    if not stored:
        return {"ok": False, "detail": "certificate_hash is empty"}
    recomputed = identity.obj_hash(cert)
    ok = stored == recomputed
    return {"ok": ok, "detail": "hash ok" if ok else
            f"certificate_hash mismatch (stored {stored[:12]}…, recomputed {recomputed[:12]}…)"}


def _json_or(text: str, default):
    try:
        return json.loads(text) if (text or "").strip() else default
    except ValueError:
        return default


# ------------------------------------------------------------------ caps
def negotiate_caps(caps_a: dict, caps_b: dict) -> dict:
    """Basic capability negotiation (§5): the intersection of both caps;
    the contract version is the MINIMUM of the version intersection.
    Empty intersection -> ``ok=false`` — in 2.0.0 the ``accept`` step refuses."""
    common = sorted((set(caps_a or {}) & set(caps_b or {})) - {"contract_versions"})
    va = set((caps_a or {}).get("contract_versions") or [])
    vb = set((caps_b or {}).get("contract_versions") or [])
    common_versions = sorted(va & vb)
    version = min(common_versions) if common_versions else None
    ok = bool(common) and (version is not None if (va or vb) else True)
    return {"ok": ok, "caps": common, "contract_version": version,
            "detail": "" if ok else "capability/contract intersection is empty — "
                        "accept will be refused (2.0.0)"}


# ------------------------------------------------------------------ leave
def leave(actor_tga: str, reason: str = "") -> bool:
    """Kill-switch (§9): drop the local draft — the federation rows, the
    members, the certificates. In 1.1.0 this is a local data operation;
    in 2.0.0 it also notifies the Hub."""
    fed = get_active()
    if not fed:
        return False
    if str(actor_tga) != fed["federation_core_tga"] and str(actor_tga) != identity.load_or_create()["tga"]:
        raise PermissionDenied("only the node's own tga_ (or the core) may leave")
    db.ex("DELETE FROM federation_members WHERE federation_id=?", [fed["tgf"]])
    db.ex("DELETE FROM certificates WHERE federation_id=?", [fed["tgf"]])
    # hard delete: a dissolved draft must not occupy the tgf_ primary key —
    # re-creating a draft later uses the SAME tgf_ (identity.json owns it).
    db.ex("DELETE FROM federations WHERE tgf=?", [fed["tgf"]])
    _audit("federation.leave", f"tgf={fed['tgf']} name={fed['federation_name']!r} "
            f"reason={reason or 'manual'}")
    _bell("warn", f"Left the federation (draft dissolved): {fed['federation_name']} "
                  f"({fed['tgf']}). The node is Local only again.")
    return True


# ------------------------------------------------------------------ view (UI)
def view() -> dict:
    """The dashboard Federation Membership payload (§11.1). Never raises."""
    try:
        ident = identity.load_or_create()
    except Exception:  # noqa: BLE001 — identity errors render in the Identity card
        return {"available": False, "joined": False, "mode": config.FEDERATION_MODE}
    fed = None
    try:
        fed = get_active_dict()
    except Exception:  # noqa: BLE001
        pass
    out = {
        "available": True,
        "mode": config.FEDERATION_MODE,
        "mode_core_error": config.FEDERATION_MODE == "core",
        "joined": bool(fed),
        "tga": ident["tga"],
        "tgf": ident.get("tgf", ""),
        "can_create_draft": config.FEDERATION_MODE == "preview" and not fed,
    }
    if fed:
        cert = fed.get("certificate") or {}
        cert_check = {"ok": False, "detail": "no certificate"}
        try:
            cert_check = verify_certificate_integrity(cert)
        except Exception:  # noqa: BLE001 — the block must always render
            pass
        out.update({
            "federation_name": fed["federation_name"],
            "tgf_active": fed["tgf"],
            "role": "core" if fed["is_core"] else "member",
            "role_label": fed["role_label"],
            "status": "active",
            "core_tga": fed["federation_core_tga"],
            "joined_at": fed["created_at"],
            "members_count": fed["members_count"],
            "is_core": fed["is_core"],
            "rename_allowed": fed["rename_allowed"],
            "rename_locked": bool(fed["federation_rename_locked"]),
            "renamed_at": fed["federation_renamed_at"] or "",
            "cert_id": cert.get("id"),
            "cert_role": cert.get("role"),
            "cert_hash": (cert.get("certificate_hash") or "")[:16],
            "cert_ok": bool(cert_check.get("ok")),
            "cert_detail": str(cert_check.get("detail", ""))[:160],
        })
    return out


def ensure() -> None:
    """Boot hook: nothing to arm in R1 (data only). Placeholder so app
    startup stays symmetric with identity.ensure() in 2.0."""
    return None
