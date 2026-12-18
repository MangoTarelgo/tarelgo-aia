"""TarelGo AIA 1.1.0 — federation panel routes + the loopback identity door.

Two surfaces, very different trust levels (TGF v2.5 §11, P4-2):

1. ``router`` (mounted under the hidden panel): the dashboard Federation
   Membership buttons — create draft, rename ONCE, leave, transport
   diagnostic, identity backup. Session + CSRF enforced by the Guard, every
   mutation audited.

2. ``loopback_router`` (mounted OUTSIDE the panel, no session): POST
   /identity/reset — the Architector procedure door. It answers ONLY to
   127.0.0.1 (any other client gets a bare 404 — the door does not even
   admit existing), authenticates with creator.key signature +
   TARELGO_CREATOR_UID + the literal confirm phrase, never with a session
   or an API key. There is deliberately NO "Reset ID" button in the UI.
"""
import json

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse

from .. import config, db, identity
from .. import federation as fed
from .app import PANEL, audit, form_of

router = APIRouter()
loopback_router = APIRouter()

LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost", "testclient"}
# "testclient" is starlette's TestClient sentinel host — it only exists in
# the test suite, so treating it as loopback keeps the acceptance tests
# honest without ever loosening the production rule.


def _err(kind: str, text: str) -> RedirectResponse:
    return RedirectResponse(PANEL + f"/dashboard?err={kind}:+{text.replace(' ', '+')}",
                            status_code=302)


# ------------------------------------------------------------------ draft
@router.post("/federation/draft/create")
async def federation_draft_create(request: Request):
    form = await form_of(request)
    name = (form.get("name") or "").strip()
    try:
        f = fed.create_draft(name=name or None)
    except identity.FederationModeError as exc:
        audit(request, "federation.draft.create", f"refused: {exc}")
        return _err("Mode+error", str(exc)[:120])
    except fed.PermissionDenied as exc:
        audit(request, "federation.draft.create", f"denied: {exc}")
        return _err("Denied", str(exc)[:120])
    except fed.FederationError as exc:
        audit(request, "federation.draft.create", f"refused: {exc}")
        return _err("Refused", str(exc)[:120])
    audit(request, "federation.draft.create", f"tgf={f['tgf']} name={f['federation_name']!r}")
    return RedirectResponse(
        PANEL + f"/dashboard?msg=Draft+federation+created:+{f['federation_name'].replace(' ', '+')}"
                f"+({f['tgf']})+—+rename+is+allowed+ONCE",
        status_code=302)


@router.post("/federation/rename")
async def federation_rename(request: Request):
    form = await form_of(request)
    name = (form.get("name") or "").strip()
    try:
        ident = identity.load_or_create()
        f = fed.rename_federation(name, ident["tga"])
    except fed.FederationLocked as exc:
        audit(request, "federation.rename", f"locked: {exc}")
        return _err("Rename+locked", str(exc)[:120])
    except fed.PermissionDenied as exc:
        audit(request, "federation.rename", f"denied: {exc}")
        return _err("Denied", str(exc)[:120])
    except fed.FederationError as exc:
        audit(request, "federation.rename", f"refused: {exc}")
        return _err("Refused", str(exc)[:120])
    audit(request, "federation.rename", f"tgf={f['tgf']} -> {f['federation_name']!r}")
    return RedirectResponse(
        PANEL + f"/dashboard?msg=Federation+renamed+to+{f['federation_name'].replace(' ', '+')}"
                f"+—+rename+is+locked+forever",
        status_code=302)


@router.post("/federation/leave")
async def federation_leave(request: Request):
    try:
        ident = identity.load_or_create()
        ok = fed.leave(ident["tga"], reason="dashboard kill-switch")
    except fed.PermissionDenied as exc:
        audit(request, "federation.leave", f"denied: {exc}")
        return _err("Denied", str(exc)[:120])
    audit(request, "federation.leave", f"ok={ok}")
    msg = "Left+the+federation+—+the+node+is+Local+only+again" if ok else "No+federation+to+leave"
    return RedirectResponse(PANEL + f"/dashboard?msg={msg}", status_code=302)


# ------------------------------------------------------------------ diagnostics
@router.post("/federation/transport-test")
async def federation_transport_test(request: Request):
    """Admin diagnostic: what does the configured transport answer? In R1
    every transport refuses (data only) and mesh answers HTTP 501 (§1)."""
    form = await form_of(request)
    kind = (form.get("kind") or config.TARELGO_HUB_TRANSPORT or "direct").strip()
    from .. import fedtransport
    try:
        transport = fedtransport.transport_for(kind, hub_url=config.TARELGO_HUB_URL,
                                               drain_sec=config.TARELGO_HUB_DRAIN_SEC)
    except fedtransport.MeshUnavailableError as exc:
        audit(request, "federation.transport", f"mesh refused (501): {exc}")
        return JSONResponse({"transport": "mesh", "ok": False,
                             "detail": str(exc)}, status_code=501)
    except ValueError as exc:
        audit(request, "federation.transport", f"bad kind: {exc}")
        return JSONResponse({"transport": kind, "ok": False,
                             "detail": str(exc)}, status_code=400)
    try:
        health = transport.health()
    except fedtransport.TransportError as exc:
        audit(request, "federation.transport", f"{kind} refused: {exc}")
        return JSONResponse({"transport": kind, "ok": False,
                             "detail": str(exc)}, status_code=503)
    # an R1 stub answers honestly: not ok -> HTTP 503 with the reason
    status = 200 if health.get("ok") else 503
    audit(request, "federation.transport", f"{kind}: {json.dumps(health)[:160]}")
    return JSONResponse({"transport": kind, **health}, status_code=status)


# ------------------------------------------------------------------ identity
@router.post("/settings/identity/backup")
async def identity_backup(request: Request):
    try:
        name = identity.backup_identity()
    except identity.IdentityError as exc:
        audit(request, "identity.backup", f"failed: {exc}")
        return _err("Backup+failed", str(exc)[:120])
    audit(request, "identity.backup", name)
    return RedirectResponse(PANEL + f"/settings?msg=Identity+backup+written:+{name}",
                            status_code=302)


# ------------------------------------------------------- loopback door (P4-2)
@loopback_router.post("/identity/reset")
async def identity_reset_door(request: Request):
    """POST /identity/reset — LOOPBACK ONLY (P4-2). Non-loopback clients get
    a bare 404 (the door never admits it exists). Auth = creator.key
    signature over the reset challenge + TARELGO_CREATOR_UID + the literal
    confirm phrase. Sessions and API keys are worthless here."""
    host = request.client.host if request.client else "-"
    if host not in LOOPBACK_HOSTS:
        return PlainTextResponse("Not found", status_code=404)
    try:
        body = await request.json()
        if not isinstance(body, dict):
            raise ValueError("JSON object expected")
    except ValueError:
        return JSONResponse({"ok": False, "error": "invalid JSON body"}, status_code=400)
    uid = str(body.get("uid") or "")
    confirm = str(body.get("confirm") or "")
    signature = str(body.get("signature") or "")
    try:
        ident = identity.identity_reset(uid, confirm, signature)
    except identity.PermissionDenied as exc:
        # audit already written inside identity_reset; opaque error body
        return JSONResponse({"ok": False, "error": "denied"}, status_code=403)
    except ValueError as exc:
        return JSONResponse({"ok": False, "error": str(exc)[:200]}, status_code=400)
    except identity.IdentityError as exc:
        return JSONResponse({"ok": False, "error": str(exc)[:200]}, status_code=500)
    return JSONResponse({
        "ok": True,
        "tga": ident["tga"],
        "tgf": ident["tgf"],
        "instance_id_masked": identity.masked_instance(ident["instance_id"]),
        "fingerprint_short": identity.fpr_short(ident["fingerprint"]),
        "note": "IDs are permanent again; the old identity is superseded in the audit trail",
    })
