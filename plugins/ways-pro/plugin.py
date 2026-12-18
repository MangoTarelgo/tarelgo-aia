"""ways-pro — TarelGo Ways Pro, the Ways Hub router (Pro, AIA 2.0.0 / R3).

INSTALLED, DISABLED in AIA 1.1.0 (TGF v2.5 §1, R1). Same triple gate as
tarelgo-hub:

    1. kernel: manager.enable() -> refused (audited);
    2. kernel: manager.load()  -> refused (defense in depth);
    3. plugin: on_load()       -> RuntimeError (last resort).

The provider_select hook (Plugin API 2.1) is declared in the manifest but
returns None on a 1.x kernel: no pinning, the kernel's built-in provider
OR-chain answers. That is the honest dormant behavior for a router —
fail-open by design, matching on_failure: fail-open in the manifest.

No network code exists in this file — R1 is data-only; the OAuth 2.1 + PKCE
surface, the API-key rotation with kid/jkt and reuse detection, and the
sandboxed external providers all arrive with the Ways Hub in 2.0.0.
"""

MARKER = "available in 2.0"
REFUSAL = ("ways-pro is part of the AIA 2.0 Ways Hub — available in 2.0 "
           "(this kernel keeps it installed, disabled)")

CTX = None


class WaysUnavailableError(RuntimeError):
    """Raised by on_load on any 1.x kernel."""


def on_load(ctx):
    global CTX
    CTX = ctx
    raise WaysUnavailableError("ways-pro " + REFUSAL + "; nothing was loaded")


def on_unload(ctx):
    if CTX is not None:
        CTX.log("info", "ways-pro unloaded (2.0 preview state)")


def hook_provider_select(payload):
    """Plugin API 2.1 decision point. Dormant on a 1.x kernel: return None
    (no pin, no fallbacks) so the built-in OR-chain serves the call. In 2.0
    this returns modify({"provider": spec, "fallbacks": [...]}) from the
    admin's route table."""
    return None


def _refuse(params, run_ctx, what: str):
    ctx = globals().get("CTX")
    if ctx is not None:
        try:
            ctx.log("warn", f"ways-pro: {what} refused — {MARKER}")
        except Exception:  # noqa: BLE001 — never raise from an action
            pass
    return False, f"{what}: {REFUSAL}"


def action_ways_status(params, run_ctx):
    return False, ("ways_status: ways-pro is dormant — " + REFUSAL)


def action_ways_test(params, run_ctx):
    """2.0: connection test of one named route."""
    return _refuse(params, run_ctx, "ways_test")


def action_ways_ledger(params, run_ctx):
    """2.0: usage ledger (tokens, latency, via=direct|gate_ai_proxy)."""
    return _refuse(params, run_ctx, "ways_ledger")


def action_ways_route(params, run_ctx):
    """2.0: pin one route for the next call."""
    return _refuse(params, run_ctx, "ways_route")
