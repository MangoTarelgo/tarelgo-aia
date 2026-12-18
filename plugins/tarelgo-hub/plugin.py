"""tarelgo-hub — the TarelGo Federation Hub plugin (Pro, AIA 2.0.0 / R2).

INSTALLED, DISABLED in AIA 1.1.0 (TGF v2.5 §1, R1). The kernel refuses to
enable it with "available in 2.0" (aia/plugins/manager.py) — and THIS module
refuses to load even if someone flips the enabled flag in the database by
hand. Triple gate, in order:

    1. kernel: manager.enable() -> refused (audited);
    2. kernel: manager.load()  -> refused (defense in depth);
    3. plugin: on_load()       -> RuntimeError (last resort).

The action functions below are the frozen 2.0 contract: they exist so that a
2.0 kernel finds them exactly where the manifest promised, and so that any
accidental call on a 1.x kernel answers (False, "available in 2.0") instead
of AttributeError. No network code exists in this file — that is the whole
point of R1.
"""

MARKER = "available in 2.0"
REFUSAL = ("tarelgo-hub is part of the AIA 2.0 Federation Core — available in "
           "2.0 (this kernel keeps it installed, disabled)")

CTX = None


class HubUnavailableError(RuntimeError):
    """Raised by on_load on any 1.x kernel."""


def on_load(ctx):
    global CTX
    CTX = ctx
    # The kernel treats a raising on_load as a failed load (status=error) and
    # rolls the registration back — exactly the loud refusal R1 wants.
    raise HubUnavailableError(
        "tarelgo-hub " + REFUSAL + "; nothing was loaded")


def on_unload(ctx):
    if CTX is not None:
        CTX.log("info", "tarelgo-hub unloaded (2.0 preview state)")


def _refuse(params, run_ctx, what: str):
    ctx = globals().get("CTX")
    if ctx is not None:
        try:
            ctx.log("warn", f"tarelgo-hub: {what} refused — {MARKER}")
        except Exception:  # noqa: BLE001 — never raise from an action
            pass
    return False, f"{what}: {REFUSAL}"


def action_hub_status(params, run_ctx):
    """2.0: transport/mode/rates card. 1.x: an honest 'available in 2.0'."""
    return False, ("hub_status: tarelgo-hub is dormant — " + REFUSAL)


def action_hub_join(params, run_ctx):
    """2.0: hello -> challenge -> proof -> terms -> accept -> certificate."""
    return _refuse(params, run_ctx, "hub_join")


def action_hub_send(params, run_ctx):
    """2.0: one signed envelope with replay protection and rate limits."""
    return _refuse(params, run_ctx, "hub_send")


def action_hub_peers(params, run_ctx):
    """2.0: discovery peer list (ETag polling, >= 30s interval)."""
    return _refuse(params, run_ctx, "hub_peers")


def action_hub_leave(params, run_ctx):
    """2.0: kill switch — leave the federation, revoke the certificate."""
    return _refuse(params, run_ctx, "hub_leave")
