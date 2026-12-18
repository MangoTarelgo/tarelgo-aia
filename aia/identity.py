"""TarelGo AIA 1.1.0 — node identity: tga_ / tgf_ / instance_id, keys, Architector.

TarelGo Federation Infrastructure (TGF v2.5) — R1 scope, §2 and §4:

- ``tga_`` (this AIA), ``tgf_`` (its federation) and ``instance_id`` (UUID v4)
  are generated LOCALLY at first start — once, silently, forever. They live in
  ``data/identity.json`` (``schema_version: 1``) and are part of every backup.
- Keys, four different purposes, four different lifetimes (P4-1):
    ``node.key``     Ed25519, the node signs with it; data/node.key 0600;
    ``approval.key`` Ed25519, HITL signing in 2.0.0; MAY live on the server
                     (data/approval.key 0600); losing it degrades, never blocks;
    ``backup.key``   AES-256-GCM, encrypts identity backups; data/backup.key
                     0600; the offline copy belongs to the Creator;
    ``creator.key``  Ed25519, OFFLINE with the Creator (the Architector) —
                     never on the server, not even encrypted: only the PUBLIC
                     half is pinned (TARELGO_CREATOR_PUBKEY / _FILE) plus
                     TARELGO_CREATOR_UID as the reference.
- Changing / deleting IDs is the exclusive right of the Architector = the
  Creator of this AIA: creator.key signature + TARELGO_CREATOR_UID + the
  literal confirm phrase. There is no routine ``--reset-identity`` command and
  there never will be recovery: losing creator.key means losing the ability to
  change IDs — the node keeps working (an explicit design choice, review v2.4).
- ``POST /identity/reset`` (routes_federation.py) is a LOOPBACK-ONLY admin
  door (P4-2) that authenticates with creator.key + UID, never with a session
  or an API key.
- ``schema_version``: lower -> auto-migration with a backup; higher -> the
  node REFUSES TO START (IdentityVersionError).
"""
import base64
import hashlib
import json
import os
import pathlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey, Ed25519PublicKey)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from . import config, crypto, db, security

IDENTITY_SCHEMA_VERSION = 1
BASE32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
GENESIS_HASH = "0" * 64
# P3-15: the literal confirm phrase of the privileged procedure (CLI prompts
# for it verbatim; the API takes it in the JSON body; --confirm="..." form).
CONFIRM_PHRASE = "I understand: this changes node identity"
CHALLENGE_RESET = "tarelgo-identity-reset"
CHALLENGE_ROTATE = "tarelgo-node-key-rotation"


class IdentityError(RuntimeError):
    """Identity subsystem failure (corrupt files, missing keys)."""


class IdentityVersionError(IdentityError):
    """identity.json was written by a NEWER AIA — the node refuses to start."""


class FederationModeError(IdentityError):
    """A federation mode/feature this kernel does not provide (available in 2.0)."""


class PermissionDenied(PermissionError):
    """The Architector procedure refused (wrong UID / missing creator key)."""


# ------------------------------------------------------------------ ID model
def _b32(n: int = 8) -> str:
    return "".join(secrets.choice(BASE32) for _ in range(n))


def new_tga() -> str:
    """``tga_`` + 8 base32 — the identity of THIS AIA. Globally unique
    regardless of any federation; generated once at first start."""
    return "tga_" + _b32()


def new_tgw() -> str:
    """``tgw_`` + 8 base32 — Ways Hub external identity. NOT generated in
    1.1.0 (kept for the 2.0 contract); exposed so tests and tooling share
    one canonical generator."""
    return "tgw_" + _b32()


def new_tgf() -> str:
    """``tgf_`` + 8 base32 — the federation ID, generated at first start."""
    return "tgf_" + _b32()


def is_valid_id(value: str, prefix: str) -> bool:
    """Soundness check of the ``<prefix>`` + 8 base32 shape."""
    body = value[len(prefix):] if isinstance(value, str) and value.startswith(prefix) else ""
    return len(body) == 8 and all(c in BASE32 for c in body)


def instance_id_hash(instance_uuid: str) -> str:
    """base64url(SHA-256(ASCII(UUID))) — §2."""
    digest = hashlib.sha256(str(instance_uuid).encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def canonical_json(obj) -> bytes:
    """Canonical JSON (§2): sorted keys, no whitespace, UTF-8. Total and
    deterministic: ``surrogatepass`` keeps even unpaired surrogates stable
    instead of raising mid-encode."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8", "surrogatepass")


def obj_hash(obj) -> str:
    """base64url(SHA-256(canonical_json(obj))) — the certificate_hash shape."""
    return base64.urlsafe_b64encode(
        hashlib.sha256(canonical_json(obj)).digest()).decode("ascii").rstrip("=")


def fingerprint(pub_pem: str) -> str:
    """``sha256:<64 hex>`` over the raw 32-byte Ed25519 public key."""
    key = serialization.load_pem_public_key(pub_pem.encode("utf-8"))
    raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def fpr_short(fp: str, n: int = 16) -> str:
    """Display form: the first 16 hex characters of the fingerprint."""
    body = fp.split(":", 1)[1] if ":" in fp else fp
    return body[:n]


def masked_instance(instance_uuid: str) -> str:
    """instance_id never renders in full in the UI (§11.2)."""
    s = str(instance_uuid)
    if len(s) < 14:
        return "****"
    return f"{s[:8]}-****-****-****-{s[-12:]}"


# ------------------------------------------------------------------ keys
def _generate_ed25519_pem() -> tuple[str, str]:
    """(private_pem, public_pem) for a fresh Ed25519 key."""
    key = Ed25519PrivateKey.generate()
    priv = key.private_bytes(serialization.Encoding.PEM,
                             serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption()).decode("utf-8")
    pub = key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo).decode("utf-8")
    return priv, pub


def _write_private(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass  # some filesystems (e.g. FAT in tests) do not support chmod


def _sign_b64(private_pem: str, message) -> str:
    key = serialization.load_pem_private_key(
        private_pem.encode("utf-8"), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise IdentityError("node.key is not an Ed25519 key")
    data = message.encode("utf-8", "surrogatepass") if isinstance(message, str) else message
    return base64.b64encode(key.sign(data)).decode("ascii")


def verify_b64(public_pem: str, message, signature_b64: str) -> bool:
    try:
        key = serialization.load_pem_public_key(public_pem.encode("utf-8"))
        if not isinstance(key, Ed25519PublicKey):
            return False
        data = message.encode("utf-8", "surrogatepass") if isinstance(message, str) else message
        key.verify(base64.b64decode(signature_b64), data)
        return True
    except Exception:  # noqa: BLE001 — any malformed input is just "bad signature"
        return False


def sign_with_node_key(message: str) -> str:
    return _sign_b64(_node_key_pem(), message)


# ------------------------------------------------------------------ paths
def _approval_path() -> pathlib.Path:
    return pathlib.Path(config.TARELGO_APPROVAL_KEY_PATH)


def _backup_key_path() -> pathlib.Path:
    return pathlib.Path(config.TARELGO_BACKUP_KEY_PATH)


def _identity_path() -> pathlib.Path:
    return config.DATA_DIR / "identity.json"


def _node_key_path() -> pathlib.Path:
    return config.DATA_DIR / "node.key"


def _backups_dir() -> pathlib.Path:
    return config.BACKUP_DIR


# ------------------------------------------------------------------ backup.key
def _load_backup_key() -> bytes:
    path = _backup_key_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(base64.b64encode(secrets.token_bytes(32)).decode("ascii"),
                        encoding="ascii")
        try:
            path.chmod(0o600)
        except OSError:
            pass
        _audit("identity.backup-key.created", str(path))
    try:
        raw = base64.b64decode(path.read_text(encoding="ascii").strip())
        if len(raw) != 32:
            raise ValueError
        return raw
    except Exception as exc:  # noqa: BLE001
        raise IdentityError(f"backup.key is unreadable: {exc}") from exc


def _encrypt_bundle(bundle: dict) -> bytes:
    nonce = secrets.token_bytes(12)
    ct = AESGCM(_load_backup_key()).encrypt(nonce, canonical_json(bundle), None)
    return nonce + ct


def _decrypt_bundle(blob: bytes) -> dict:
    if len(blob) < 13:
        raise IdentityError("backup file is truncated")
    try:
        plain = AESGCM(_load_backup_key()).decrypt(blob[:12], blob[12:], None)
    except InvalidTag as exc:
        raise IdentityError(
            "backup.key does not match this backup — wrong key, refusing") from exc
    return json.loads(plain.decode("utf-8"))


# ------------------------------------------------------------------ audit
def _audit(action: str, details: str = "", actor: str = "identity") -> None:
    try:
        security.audit("local", action, details, actor=actor)
    except Exception:  # noqa: BLE001 — audit is best-effort on corrupt DBs
        pass


def _bell(level: str, message: str) -> None:
    try:
        db.event(level, "identity", message)
    except Exception:  # noqa: BLE001
        pass


# ------------------------------------------------------------------ core
def load_or_create() -> dict:
    """Read ``data/identity.json`` or generate the whole identity at first
    start. IDs NEVER regenerate while identity.json exists — this function
    is the only writer, and it writes exactly once per lifetime."""
    path = _identity_path()
    if path.exists():
        try:
            ident = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise IdentityError(f"identity.json is corrupt: {exc}") from exc
        if not isinstance(ident, dict):
            raise IdentityError("identity.json must be a JSON object")
        sv = ident.get("schema_version", 0)
        if not isinstance(sv, int):
            raise IdentityVersionError("identity.json schema_version is not an integer")
        if sv > IDENTITY_SCHEMA_VERSION:
            raise IdentityVersionError(
                f"identity.json schema_version {sv} was written by a newer AIA "
                f"(this kernel speaks schema {IDENTITY_SCHEMA_VERSION}) — refusing to start")
        if sv < IDENTITY_SCHEMA_VERSION:
            # §4: "<" -> auto-migration with a backup. The backup snapshots the
            # RAW file (never re-reads identity.json, so a half-migrated file
            # cannot recurse), then the version is bumped in place.
            _backup_raw_identity(path.read_text(encoding="utf-8"), tag="pre-migration")
            ident["schema_version"] = IDENTITY_SCHEMA_VERSION
            path.write_text(json.dumps(ident, indent=2, ensure_ascii=False),
                            encoding="utf-8")
            _audit("identity.schema.migrated", f"schema_version -> {IDENTITY_SCHEMA_VERSION}")
        _check_keys(ident)
        return ident

    # ---- first start: generate once, silently, forever ------------------
    tga, tgf, instance = new_tga(), new_tgf(), str(uuid.uuid4())
    node_priv, node_pub = _generate_ed25519_pem()
    appr_priv, appr_pub = _generate_ed25519_pem()
    _write_private(_node_key_path(), node_priv)
    _write_private(_approval_path(), appr_priv)
    _load_backup_key()  # creates data/backup.key 0600 on first start
    crypto.fernet()     # guarantees data/master.key 0600 on first start
    creator_ref, creator_fpr = _creator_ref()
    ident = {
        "schema_version": IDENTITY_SCHEMA_VERSION,
        "tga": tga,
        "tgf": tgf,
        "instance_id": instance,
        "pubkey": node_pub,
        "fingerprint": fingerprint(node_pub),
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "approval_key_ref": f"file:{_approval_path()}",
        "approval_status": "ok",
        "creator_key_ref": creator_ref,
        "creator_pub_fpr": creator_fpr,
        "previous_keys": [],
    }
    path.write_text(json.dumps(ident, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    _audit("identity.created", f"tga={tga} tgf={tgf} instance_id_hash={instance_id_hash(instance)}")
    _bell("info", f"Node identity generated (first start): {tga} · fingerprint "
                  f"{fpr_short(ident['fingerprint'])} · IDs are permanent")
    return ident


def _creator_ref() -> tuple[str, str]:
    """The server keeps only a REFERENCE to the offline creator.key (P4-1):
    the fingerprint of the pinned PUBLIC half. The private half never
    touches the server."""
    pub = _creator_pub_pem()
    if not pub:
        return "offline:not-pinned", ""
    return f"creator-pinned:{fpr_short(fingerprint(pub))}", fpr_short(fingerprint(pub))


def _creator_pub_pem() -> str:
    if config.TARELGO_CREATOR_PUBKEY:
        return config.TARELGO_CREATOR_PUBKEY.strip()
    if config.TARELGO_CREATOR_PUBKEY_FILE:
        p = pathlib.Path(config.TARELGO_CREATOR_PUBKEY_FILE)
        if p.exists():
            return p.read_text(encoding="utf-8").strip()
    return ""


def _pub_of(pem: str) -> str:
    """The PUBLIC pem of a public OR private PEM (rotation convenience)."""
    try:
        key = serialization.load_pem_private_key(pem.encode("utf-8"), password=None)
        return key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo).decode("utf-8")
    except Exception:  # noqa: BLE001 — not a private key: assume it IS public
        return pem.strip()


def _node_key_pem() -> str:
    path = _node_key_path()
    if not path.exists():
        raise IdentityError("node.key is missing — identity files are corrupt; "
                            "restore from an encrypted backup (no recovery exists)")
    return path.read_text(encoding="utf-8")


def _check_keys(ident: dict) -> None:
    """Integrity of the key files on an EXISTING identity. node.key missing
    is fatal (no recovery). approval.key missing is degraded, not fatal
    (P3-14: in 1.1.0 approval.key is not used yet — the node keeps working).
    Also refreshes the creator REFERENCE (a fingerprint of the pinned PUBLIC
    half — the private key never touches the server), so pinning the creator
    key after first start updates identity.json on the next read."""
    ident["pubkey"] = ident.get("pubkey") or ""
    ref, fpr = _creator_ref()
    if ident.get("creator_key_ref") != ref:
        ident["creator_key_ref"] = ref
        ident["creator_pub_fpr"] = fpr
        try:
            _identity_path().write_text(
                json.dumps(ident, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
        _audit("identity.creator.ref", f"creator reference -> {ref}")
    try:
        _node_key_pem()
        node_ok = True
    except IdentityError:
        node_ok = False
    if not node_ok:
        raise IdentityError(
            "node.key is missing while identity.json exists — restore the node "
            "key from the encrypted backup; generating a new key under the same "
            "ID is forbidden")
    appr_path = _approval_path()
    if not appr_path.exists():
        if ident.get("approval_status") != "degraded":
            ident["approval_status"] = "degraded"
            _audit("identity.approval-key.degraded",
                   "approval.key is missing (P3-14): degraded, node keeps working")
            _bell("warn", "approval.key is missing — HITL signing degraded "
                          "(recovery: Architector --revoke-approval-key procedure, 2.0 tooling)")
    else:
        ident["approval_status"] = "ok"
        ident["approval_key_ref"] = f"file:{appr_path}"


def ensure() -> dict:
    """Boot entry point (app startup + tests): generate/load the identity,
    then enforce the federation mode semantics (§1)."""
    ident = load_or_create()
    if config.FEDERATION_MODE == "core":
        raise FederationModeError(
            "TARELGO_FEDERATION_MODE=core is the AIA 2.0 Federation Core — "
            "available in 2.0 (this kernel is 1.1.0; use off or preview)")
    return ident


# ------------------------------------------------------------------ backup
def _backup_raw_identity(raw_json: str, tag: str = "") -> str:
    """Encrypted snapshot of the RAW identity.json text (+ key files) — used
    by the schema migration path, which must not re-read identity.json."""
    bundle = {
        "kind": "tarelgo-identity-backup/1.0",
        "backed_up_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "identity_raw": raw_json,
        "node_key": _node_key_pem() if _node_key_path().exists() else "",
        "approval_key": _approval_path().read_text(encoding="utf-8")
        if _approval_path().exists() else "",
    }
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    name = f"identity-{stamp}{('-' + tag) if tag else ''}.enc"
    out = _backups_dir() / name
    _backups_dir().mkdir(parents=True, exist_ok=True)
    out.write_bytes(_encrypt_bundle(bundle))
    return name


def backup_identity(tag: str = "") -> str:
    """Encrypted snapshot (backup.key, AES-256-GCM): identity.json + node.key
    + approval.key. Returns the file name written into data/backups/."""
    ident = load_or_create()
    bundle = {
        "kind": "tarelgo-identity-backup/1.0",
        "backed_up_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "identity": ident,
        "node_key": _node_key_pem(),
        "approval_key": _approval_path().read_text(encoding="utf-8")
        if _approval_path().exists() else "",
    }
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    name = f"identity-{stamp}{('-' + tag) if tag else ''}.enc"
    out = _backups_dir() / name
    _backups_dir().mkdir(parents=True, exist_ok=True)
    out.write_bytes(_encrypt_bundle(bundle))
    _audit("identity.backup", f"{name} (tga={ident['tga']})")
    _bell("info", f"Identity backup written: {name}")
    return name


def restore_from_backup(name: str) -> dict:
    """Decrypt an identity backup over the current files. An explicit,
    audited, MANUAL procedure — there is no automatic recovery of IDs, this
    only restores lost key FILES under the SAME identity."""
    path = _backups_dir() / name
    if not path.exists():
        raise IdentityError(f"backup {name} not found")
    bundle = _decrypt_bundle(path.read_bytes())
    ident = bundle["identity"]
    _write_private(_node_key_path(), bundle["node_key"])
    if bundle.get("approval_key"):
        _write_private(_approval_path(), bundle["approval_key"])
    _identity_path().write_text(json.dumps(ident, indent=2, ensure_ascii=False),
                                encoding="utf-8")
    _audit("identity.backup.restored", f"{name} (tga={ident['tga']})")
    _bell("warn", f"Identity restored from backup {name} — verify node.key integrity")
    return ident


def backups() -> list[str]:
    return sorted((p.name for p in _backups_dir().glob("identity-*.enc")), reverse=True)


# ------------------------------------------------------------------ Architector
def creator_pinned() -> bool:
    return bool(_creator_pub_pem())


def reset_challenge(uid: str) -> str:
    """The exact string the Creator signs OFFLINE with creator.key."""
    return f"{CHALLENGE_RESET}|node:{load_or_create()['tga']}|uid:{uid}|confirm:{CONFIRM_PHRASE}"


def identity_reset(uid: str, confirm: str, signature_b64: str) -> dict:
    """The Architector procedure (§4, review P3-8..P3-17): creator.key
    signature + TARELGO_CREATOR_UID + the literal confirm phrase. Anything
    less is refused with an audit trail. On success: mandatory backup, auto
    Leave federation, NEW tga_/tgf_/instance_id/node.key/approval.key —
    the old identity is superseded forever."""
    _audit("identity.reset.attempt", f"uid={uid}")
    pub = _creator_pub_pem()
    if not pub:
        _audit("identity.reset.denied", "creator public key is not pinned")
        raise PermissionDenied(
            "creator.key is not pinned on this server — set TARELGO_CREATOR_PUBKEY "
            "(or TARELGO_CREATOR_PUBKEY_FILE) to the Creator's PUBLIC half first")
    if not config.TARELGO_CREATOR_UID or str(uid) != config.TARELGO_CREATOR_UID:
        _audit("identity.reset.denied", f"uid mismatch: {uid}")
        raise PermissionDenied("TARELGO_CREATOR_UID does not match — only the "
                               "Architector (the Creator of this AIA) may change IDs")
    if str(confirm) != CONFIRM_PHRASE:
        _audit("identity.reset.denied", "confirm phrase mismatch")
        raise ValueError(f"confirm phrase must be verbatim: {CONFIRM_PHRASE!r}")
    challenge = reset_challenge(str(uid))
    if not signature_b64 or not verify_b64(pub, challenge, str(signature_b64)):
        _audit("identity.reset.denied", "creator.key signature invalid")
        raise PermissionDenied("invalid creator.key signature over the reset challenge")
    ident = load_or_create()
    backup_identity(tag="pre-reset")
    # auto Leave federation (§4): the draft dies with the old identity
    try:
        from . import federation
        fed = federation.get_active()
        if fed:
            federation.leave(ident["tga"], reason="identity reset (auto leave)")
    except Exception as exc:  # noqa: BLE001 — leave is best-effort but audited
        _audit("identity.reset.leave-failed", str(exc))
    old_fpr = ident["fingerprint"]
    tga, tgf, instance = new_tga(), new_tgf(), str(uuid.uuid4())
    node_priv, node_pub = _generate_ed25519_pem()
    appr_priv, _ = _generate_ed25519_pem()
    _write_private(_node_key_path(), node_priv)
    _write_private(_approval_path(), appr_priv)
    previous = ident.get("previous_keys") or []
    previous.append({
        "fingerprint": old_fpr,
        "superseded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "superseded_by": None,  # the whole identity is replaced, not rotated
    })
    new_ident = {
        "schema_version": IDENTITY_SCHEMA_VERSION,
        "tga": tga, "tgf": tgf, "instance_id": instance,
        "pubkey": node_pub, "fingerprint": fingerprint(node_pub),
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "approval_key_ref": f"file:{_approval_path()}",
        "approval_status": "ok",
        "creator_key_ref": ident.get("creator_key_ref") or _creator_ref()[0],
        "creator_pub_fpr": ident.get("creator_pub_fpr") or _creator_ref()[1],
        "previous_keys": previous,
    }
    _identity_path().write_text(json.dumps(new_ident, indent=2, ensure_ascii=False),
                                encoding="utf-8")
    _audit("identity.reset.done",
           f"old={ident['tga']} new={tga} new_tgf={tgf} backup=pre-reset")
    _bell("warn", f"IDENTITY RESET by the Architector: {ident['tga']} -> {tga}. "
                  f"Old ID superseded; the node re-joins any federation as a new node.")
    return new_ident


# ------------------------------------------------------------------ key rotation
def rotation_challenge(new_pub_pem: str) -> str:
    """The handover string both keys sign. ``new_pub_pem`` may be the new
    PRIVATE pem (the public half is derived from it)."""
    pub = _pub_of(new_pub_pem)
    return f"{CHALLENGE_ROTATE}|node:{load_or_create()['tga']}|new:{fingerprint(pub)}"


def rotate_node_key(new_priv_pem: str, sig_old_b64: str, sig_new_b64: str) -> dict:
    """Rotate the SIGNING key, never the ID (§4): dual signature — the old
    key signs the handover (proof of legitimate supersession), the new key
    signs it too (proof of possession). The new PRIVATE key arrives over the
    privileged loopback door (it will live on this server anyway), the server
    derives its public half and installs it as node.key. The old public key
    coexists for TARELGO_KEY_COEXISTENCE_HOURS (default 72) so 2.0 envelope
    verification keeps working during the window. IDs never change."""
    ident = load_or_create()
    new_priv_pem = str(new_priv_pem).strip()
    try:
        key = serialization.load_pem_private_key(
            new_priv_pem.encode("utf-8"), password=None)
        if not isinstance(key, Ed25519PrivateKey):
            raise ValueError("not an Ed25519 private key")
        new_pub_pem = key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo).decode("utf-8")
    except Exception as exc:  # noqa: BLE001
        raise IdentityError(f"new node key is unusable: {exc}") from exc
    new_fpr = fingerprint(new_pub_pem)
    challenge = rotation_challenge(new_pub_pem)
    if not verify_b64(ident["pubkey"], challenge, str(sig_old_b64)):
        _audit("identity.rotate.denied", "sig_old invalid")
        raise PermissionDenied("sig_old must be signed by the CURRENT node.key")
    if not verify_b64(new_pub_pem, challenge, str(sig_new_b64)):
        _audit("identity.rotate.denied", "sig_new invalid")
        raise PermissionDenied("sig_new must be signed by the NEW node.key")
    until = datetime.now(timezone.utc) + timedelta(hours=config.TARELGO_KEY_COEXISTENCE_HOURS)
    previous = ident.get("previous_keys") or []
    previous.append({
        "fingerprint": ident["fingerprint"],
        "superseded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "superseded_by": new_fpr,
        "coexistence_until": until.strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    _write_private(_node_key_path(), new_priv_pem)  # the signing key actually turns
    ident["pubkey"] = new_pub_pem
    ident["fingerprint"] = new_fpr
    ident["previous_keys"] = previous
    _identity_path().write_text(json.dumps(ident, indent=2, ensure_ascii=False),
                                encoding="utf-8")
    _audit("identity.rotate.done", f"new_fpr={new_fpr} window_h={config.TARELGO_KEY_COEXISTENCE_HOURS}")
    _bell("info", f"Node signing key rotated (dual signature): {fpr_short(new_fpr)} … "
                  f"old key coexists {config.TARELGO_KEY_COEXISTENCE_HOURS}h")
    return ident


# ------------------------------------------------------------------ view (UI)
def view() -> dict:
    """The Identity + Federation Membership UI payload (§11.1/§11.2).
    Never raises — a degraded identity renders as degraded, the panel
    must keep working."""
    try:
        ident = load_or_create()
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "error": str(exc)[:200],
                "mode": getattr(config, "FEDERATION_MODE", "off")}
    ident = dict(ident)
    ident["available"] = True
    ident["instance_masked"] = masked_instance(ident.get("instance_id", ""))
    ident["fingerprint_short"] = fpr_short(ident.get("fingerprint", ""))
    ident["mode"] = config.FEDERATION_MODE
    ident["mode_core_error"] = bool(config.FEDERATION_MODE == "core")
    ident["creator_pinned"] = bool(ident.get("creator_pub_fpr"))
    ident["identity_backups"] = backups()[:5]
    return ident


def is_uuid(value: str) -> bool:
    try:
        uuid.UUID(str(value))
        return True
    except (ValueError, AttributeError, TypeError):
        return False
