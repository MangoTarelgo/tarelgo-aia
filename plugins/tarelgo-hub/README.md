# tarelgo-hub

**The TarelGo Federation Hub plugin** — Pro, part of the **AIA 2.0.0 Federation Core** (R2–R4 of the TarelGo Federation Infrastructure, TGF v2.5).

> **Status in AIA 1.1.0: installed, disabled, refuse-to-enable.**
> The kernel answers "available in 2.0" to every enable attempt, and the
> plugin refuses to load on any 1.x kernel. Nothing dials out; the file has
> no network code at all — that is the R1 discipline.

This plugin is the network half of the federation that AIA 1.1.0 prepares as
pure data (identity, draft federation, certificates, ledger). Its manifest is
the **frozen 2.0 contract preview**: the Plugins page already shows what will
switch on, and the 1.1 -> 2.0 upgrade flips one flag instead of shipping new
files.

## What it does in 2.0

| Piece | Contract (TGF v2.5 §6) |
|---|---|
| Join handshake | `hello(tga, instance_id, pubkey, version)` -> `challenge(nonce)` -> `proof(sign)` -> `terms(charter hash)` -> `accept` -> `certificate` |
| Envelopes | `{version, trace_id (W3C), request_hash, from_tga, to_tga, action, params, idempotency_key, ttl, federation_id, via, signature}` |
| Replay protection | `max_age <= 300s`, `max_skew <= 60s`, persistent nonce cache, sliding window per peer + monotonic sequence |
| Discovery | versioned JSON, `ETag / If-None-Match`, polling >= 30s, untrusted input, version negotiation `min(intersection)` |
| Rate limits | join 10/min (burst 5), verify 60/min (burst 20), discovery 2/min (burst 2), fail-closed |
| Clone detection | Hub arbiter challenge; the active node stays `active` while it answers; retry 2–3 with backoff; different `instance_id` -> clone |
| Quotas | token bucket `burst_limit` + `refill_rate`, circuit breaker, `429/503` |
| Transports | `direct` / `relay` (2.0), `mesh` -> HTTP 501 until R4 |

## Actions (declared in the manifest)

| Action | Answer on a 1.x kernel |
|---|---|
| `hub_status` | `(False, "hub_status: tarelgo-hub is dormant — available in 2.0 …")` |
| `hub_join` | `(False, "hub_join: … available in 2.0 …")` |
| `hub_send` | `(False, "hub_send: … available in 2.0 …")` |
| `hub_peers` | `(False, "hub_peers: … available in 2.0 …")` |
| `hub_leave` | `(False, "hub_leave: … available in 2.0 …")` |

Trees that reference these actions validate and journal a clear failure at
run time — per the Plugin API compatibility rules, nothing crashes.

## Permissions (declared)

| Permission | Value | Note |
|---|---|---|
| `network` | `[]` | The Hub host of `TARELGO_HUB_URL` is pinned here in 2.0. |
| `secrets` | `hub_client_key` | The 2.0 join credential (Fernet at rest, set on the Plugins page). |
| `fs` | `true` | Private data dir `data/plugins/tarelgo-hub/` (nonce cache, discovery cache). |
| `config` | 8 keys | Hub URL, transport, federation id, rate limits, drain window, clone timeout. |

## Why enabling fails

Three independent gates, so the 2.0 surface can never come alive by
accident on a 1.x kernel:

1. **Kernel, `enable()`** — refused, audited, event-bell warning:
   `part of the Federation Core — available in 2.0 (this kernel is 1.1.0…)`.
2. **Kernel, `load()`** — refuses even when `enabled=1` was smuggled into
   the database directly.
3. **Plugin, `on_load()`** — raises `HubUnavailableError`; the manager rolls
   the registration back and marks the row `error`.

## Install

Ships in the AIA 1.1.0 distribution under `plugins/tarelgo-hub/` — discovery
marks it *installed, disabled*. There is nothing to configure; the config
keys are the 2.0 knobs, shown greyed on the Plugins page.

For the standalone plugins repository: copy the folder as-is; the tests in
`tests/` run offline (`pytest tests/ -q`).

## Upgrade path

AIA 2.0.0 (R2) ships the transport implementations (direct/relay), the join
handshake and the Hub panels. The kernel gate flips from "refuse" to
"require `TARELGO_FEDERATION_MODE=core`", the discovery document appears at
`/.well-known/tarelgo-federation.json`, and this plugin's version moves to
1.0.0. IDs, the draft federation and certificates created in 1.1.0 are kept
as-is — `tga_`, `tgf_`, `instance_id` and `federation_core_tga` never change.

---
*Инструкция по коммиту (единственная инструкция на русском): создайте ветку `feat/tgf-r1-federation-core`, добавьте файлы этого пакета в репозиторий `tarelgo-aia` одним коммитом: `git checkout -b feat/tgf-r1-federation-core && git add -A && git commit -m "feat(tgf): AIA 1.1.0 — IDs + federation core (R1), plugins tarelgo-hub/ways-pro installed, disabled" && git push -u origin feat/tgf-r1-federation-core`.*
