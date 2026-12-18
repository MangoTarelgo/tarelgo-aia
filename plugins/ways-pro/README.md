# ways-pro

**TarelGo Ways Pro** — the Ways Hub router, Pro, part of the **AIA 2.0.0
Federation Core** (R3 of the TarelGo Federation Infrastructure, TGF v2.5).

> **Status in AIA 1.1.0: installed, disabled, refuse-to-enable.**
> The kernel answers "available in 2.0" to every enable attempt, and the
> plugin refuses to load on any 1.x kernel. The `provider_select` hook stays
> silent (`None`) — the kernel's built-in provider OR-chain answers every
> call. No network code exists in the file; that is the R1 discipline.

Ways is how external LLM orchestration (and external clients, `tgw_`)
reaches the pride without ever seeing a raw key. AIA 1.1.0 already carries
the API 2.1 `provider_select` decision point in the kernel — this plugin is
its Pro consumer, dormant until the Ways Hub ships.

## What it does in 2.0

| Piece | Contract (TGF v2.5 §7–§8) |
|---|---|
| Named routes | `{name, kind: openai|gemini|anthropic, base_url, model, key_ref, timeout, params}` — keys live Fernet-encrypted in the `ways_keys_json` secret, referenced by name, never inline |
| Bindings | per-agent: AIA / AIKI / NEURO, one agent, or `*`; failover chains ("local first, cloud backup", max 3 fallbacks, deduplicated) |
| `provider_select` | one payload, one chance, zero prompt access; kernel validates every spec defensively; internal security traffic (`meta._internal`) bypasses it |
| OAuth 2.1 + PKCE | S256 for ALL clients; `code_verifier` 43–128 chars, TTL <= 10 min, one-time; `redirect_uri` exact match; discovery at `/.well-known/tarelgo-ways.json` |
| API keys | TTL + rotation, `kid`/`jkt`, reuse detection revokes the whole grant |
| `tgw_` identities | `external_client` / `external_provider` / `external_agent` (reserved), invite-only, per-`tgw_` quotas (token bucket) |
| Sandbox | separate UID, `python -I`, `data/` 0700, read-only API, loopback/unix-socket network only, internet forbidden, cgroups/`ulimit` CPU+memory caps |
| Ecosystem Connector | `via: direct | gate_ai_proxy` on ledger + envelope; `tgw_` reaches the federation through Gate AI Proxy without contract changes |

## Actions (declared in the manifest)

| Action | Answer on a 1.x kernel |
|---|---|
| `ways_status` | `(False, "ways_status: ways-pro is dormant — available in 2.0 …")` |
| `ways_test` | `(False, "ways_test: … available in 2.0 …")` |
| `ways_ledger` | `(False, "ways_ledger: … available in 2.0 …")` |
| `ways_route` | `(False, "ways_route: … available in 2.0 …")` |

Trees that reference these actions validate and journal a clear failure at
run time — nothing crashes (Plugin API compatibility rules).

## Hook

`provider_select` (declared, API 2.1): returns `None` on a 1.x kernel. In
2.0 it answers `modify({"provider": spec, "fallbacks": [...]})` from the
admin's route table. The hook receives no prompt text — the router's
business is routes, not words.

## Permissions (declared)

| Permission | Value | Note |
|---|---|---|
| `network` | `[]` | Route targets are declared per route in 2.0; 1.1.0 has no network surface. |
| `secrets` | `ways_keys_json` | The route key vault (Fernet at rest, set on the Plugins page). |
| `fs` | `true` | Private data dir `data/plugins/ways-pro/`. |
| `config` | 8 keys | Routes, bindings, timeouts, OAuth clients, sandbox, Gate AI Proxy switch. |

## Why enabling fails

1. **Kernel, `enable()`** — refused, audited, event-bell warning.
2. **Kernel, `load()`** — refuses even when `enabled=1` was smuggled into
   the database.
3. **Plugin, `on_load()`** — raises `WaysUnavailableError`; the manager
   rolls back and marks the row `error`.

## Install

Ships in the AIA 1.1.0 distribution under `plugins/ways-pro/` — discovery
marks it *installed, disabled*. For the standalone plugins repository: copy
the folder as-is; the tests in `tests/` run offline (`pytest tests/ -q`).

## Upgrade path

AIA 2.0.0 (R3) ships the OAuth surface, the sandbox, the ledger and the
federated LLM route (an OpenAI-compatible endpoint discovered from
`tarelgo-hub`). The kernel gate flips from "refuse" to "require
`TARELGO_FEDERATION_MODE=core`" and this plugin's version moves to 1.0.0.

---
*Инструкция по коммиту (единственная инструкция на русском): этот плагин входит в тот же пакет R1 — коммитьте вместе с ядром одной командой из README пакета `tarelgo-aia-1.1.0-federation` (ветка `feat/tgf-r1-federation-core`).*
