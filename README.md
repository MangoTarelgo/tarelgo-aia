# TarelGo AIA

**AIA — Autonomous Intelligence Agents.** A free, featherweight orchestrator
for a pride of AI agents: one master **AIA**, a family of worker **AIKI**
(managed agents acting over whitelisted HTTP connects), and reasoning
**NEURO** agents you create from a chat and categorize by the top-10 world
AI model families. Extendable through **plugins** — thin kernel, thick
plugins, **MCP native** via the bundled `mcp-bridge`.

Part of the **TarelGo** ecosystem — [tarelgo.com](https://tarelgo.com)
(neighbors: Gate, Gate AI, Captcha AI, Pay).

> **AIA thinks. NEURO reason. AIKI act.**

**Contents:** [Live demo](#live-demo-static-walkthrough) · [Why](#why-this-exists) ·
[Install on a VPS — one line](#install-on-a-vps--one-line) · [The pride](#the-pride) ·
[Feature map](#feature-map) · [Security posture](#security-posture-the-panel-must-be-hostile-to-strangers) ·
[Quickstart (dev)](#quickstart) · [Plugins in 60 seconds](#plugins-in-60-seconds) ·
[Action tree in 60 seconds](#action-tree-in-60-seconds) · [Forum swarm playbook](#the-forum-swarm-playbook-v080) ·
[Outreach pack](#the-outreach-pack-v090) · [Conversation pack](#the-conversation-pack-v091) ·
[Onboarding pair](#the-onboarding-pair-v093) · [Flight recorder](#the-flight-recorder-v092) ·
[Data & maintenance](#data--maintenance) · [Troubleshooting](#troubleshooting) ·
[Glossary](#glossary) · [License](#license)

---

## Live demo (static walkthrough)

The repository is private for now — the demo lives on the site instead.
Every page below is a **static preview with sample data**: same layout, same
design tokens as the real admin panel, but every action is disabled.

| Page | Preview |
|---|---|
| Demo hub | <https://tarelgo.com/aia/> |
| Dashboard | <https://tarelgo.com/aia/demo_admin_panel/> |
| Pride · AIKI | <https://tarelgo.com/aia/demo_aiki/> |
| Pride · NEURO | <https://tarelgo.com/aia/demo_neuro/> |
| Connects | <https://tarelgo.com/aia/demo_connects/> |
| Tasks | <https://tarelgo.com/aia/demo_tasks/> |
| Patrol | <https://tarelgo.com/aia/demo_watch/> |
| Journal | <https://tarelgo.com/aia/demo_runs/> |
| Events | <https://tarelgo.com/aia/demo_events/> |

Serve your own copy: upload the [`demo/`](demo/) folder to any static path —
each subfolder carries its own `index.html`, so a plain directory index is
enough (nginx: `location /aia/ { alias /var/www/.../aia/; index index.html; }`).

---

## Why this exists

- Runs on a small VPS next to heavier apps: **no Docker**, FastAPI + SQLite +
  APScheduler, roughly 150–200 MB RAM, ~1–2 workload spikes per day.
- **All free LLM tiers**: an OR-chain across Gemini -> Groq -> OpenRouter
  (`:free`), tried until first success, fully logged. Per-provider model and
  key overrides live on the Settings page and win over `.env` without a
  restart.
- Everything is yours: no third-party platforms, no fair-code licenses,
  MIT licensed.

## Install on a VPS — one line

The whole pride lives on ONE small box next to your other apps. Copy ONE
line into a fresh server, answer a few questions — **Enter accepts the
default every time** — and the panel is running.

**Once** (Ubuntu 22.04+ / Debian 12+ recommended; ~2 GB RAM is plenty;
no Docker, no new open ports by default):

```bash
curl -fsSL https://raw.githubusercontent.com/TarelGo/tarelgo-aia/main/install.sh | bash
```

The right instinct is to read a piped script before running it — `install.sh`
is one commented file, sized for exactly that:
`curl -fsSL https://raw.githubusercontent.com/TarelGo/tarelgo-aia/main/install.sh -o install.sh && less install.sh`, then `bash install.sh`.

With parameters (note the `-s --` — everything after it belongs to the
INSTALLER, not to bash):

```bash
curl -fsSL https://raw.githubusercontent.com/TarelGo/tarelgo-aia/main/install.sh | bash -s -- \
  --path /opt/tarelgo-aia --port 8000 --timezone Europe/Berlin --no-demo
```

### What it asks (Enter = default)

| Question | Default | Meaning |
|---|---|---|
| Install path | `/opt/tarelgo-aia` (root) · `~/tarelgo-aia` (user) | where the repo, venv and data live |
| Port | `8000` | panel port; a busy port is refused with a hint |
| Listen address | `127.0.0.1` | **private by default** — reach the panel via an SSH tunnel or nginx; answering "no" binds `0.0.0.0` with a loud warning + firewall hint |
| Timezone | server timezone | scheduler windows and patrol plans follow it |
| Demo data | yes | a safe loopback connect, 2 AIKI, 1 NEURO, 2 tasks seeded on first start |
| systemd service | yes | auto-start on boot, `journalctl -u tarelgo-aia` logs; boxes without systemd get the manual start command instead |
| LLM API key | skip | optionally paste a Gemini / Groq / OpenRouter key now (hidden input); any subset works, more later in **Settings → LLM providers** |

**Never asked in the terminal:** the admin passphrase and the TOTP secret
are created in the BROWSER on the first visit (the first-run wizard) —
they never touch the shell, the history or the disk. The hidden panel
path (`AIA_ADMIN_PATH`) is generated by the installer and printed at the
end (lost it? `grep AIA_ADMIN_PATH /opt/tarelgo-aia/.env`).

### What it does, in order

1. **Pre-flight** — OS, git, Python ≥ 3.10 (+ `python3-venv`), 500 MB free
   disk, RAM/swap advice, port-free probe; missing system packages are
   installed via apt (never with `--no-apt`).
2. **Refuses dangerous targets** — system directories, non-empty folders,
   and an existing AIA install (the latter is offered an UPDATE instead:
   one `deploy-my.sh` run, see below).
3. **Clones** the repo (`--repo URL --ref branch-or-tag` for forks, mirrors
   and pinned tags).
4. **Builds `.venv` + pip** — on root installs pip runs as the unprivileged
   service user (a dedicated system user `aia`, no login shell, owns the
   tree; the venv never becomes root-owned).
5. **Writes `.env` (mode 0600)** — host, port, timezone, the generated
   hidden panel path, demo seed, your keys. `data/` is created 0700.
6. **Installs the hardened systemd unit** rendered from
   `deploy/tarelgo-aia.service` — the v0.9.4 isolation is kept
   (`ProtectSystem=strict`, empty capability set, `MemoryMax=300M`,
   `--proxy-headers --forwarded-allow-ips=127.0.0.1`), enabled and started.
   A home-directory install automatically relaxes `ProtectHome` to
   read-only, nothing else.
7. **Waits up to 90 s for `/health`** to report the fresh version, then
   prints the panel URL, the SSH-tunnel line and the update command.
   Exit codes: `0` installed · `1` refused (pre-flight / your choice) ·
   `2` clone or network failure · `3` service failed its health check.
8. **`--dry-run`** resolves every question, prints the full plan and
   touches nothing.

All flags (flags win over env vars, env over the interactive asks):
`--path --port --bind --timezone --demo/--no-demo --service/--no-service
--service-name --run-as --repo --ref --gemini-key --groq-key
--openrouter-key --public-url --no-apt --yes --dry-run`. Env twins:
`AIA_PATH AIA_PORT AIA_BIND AIA_TIMEZONE AIA_DEMO_SEED AIA_REPO AIA_REF
AIA_SERVICE_NAME AIA_RUN_AS` (+ the three `*_API_KEY` vars). Cron/CI:
`--yes` accepts every default without a terminal.

### First login

The panel listens on `127.0.0.1` by default — nothing is exposed. From
YOUR laptop, one line opens the tunnel:

```bash
ssh -L 8080:127.0.0.1:8000 you@your-server.example
```

Open `http://localhost:8080/<panel-path printed by the installer>` — the
first-run setup wizard asks for a passphrase (16+ chars) and TOTP 2FA
(scan the QR with any authenticator app). Demo data is already in place;
add provider keys in **Settings → LLM providers**, connect your Telegram
bot on the Plugins page (no open ports — long polling), and the pride is
yours.

### Production checklist

1. TLS in front: `deploy/nginx.conf.example` (certbot; it pins
   `X-Forwarded-For $remote_addr` to match the unit's `--proxy-headers`,
   so the login rate limiter sees the REAL client address).
2. After HTTPS works: `AIA_HTTPS_ONLY=1` and
   `AIA_PUBLIC_URL=https://your-domain.example` in `.env`, then
   `sudo systemctl restart tarelgo-aia`.
3. Optional extra narrowing: `AIA_IP_ALLOWLIST` (comma-separated client
   IPs). The hidden panel path stays hidden regardless.
4. Keep the box lean: the unit caps the service at `MemoryMax=300M`.

### Every next update is one line

The update script lives in the repo root, so a fresh install already
carries the newest version of it:

```bash
sudo bash /opt/tarelgo-aia/deploy-my.sh --yes
```

What the one line does, in order: finds the install, takes a single-instance
lock, backs up the code + the SQLite DB into `backups/` (5 kept), merge-pulls
(**always `--no-rebase`** — the merge discipline is enforced in the script,
a rebase can never happen even if the local git config asks for one),
refreshes the venv ONLY when `requirements.txt` really changed, runs pip as
the service user (the venv never becomes root-owned), fixes runtime
permissions (`.env` 600, `data/` 700, `master.key` 600), restarts the
service and watches `/health` until it reports the version of the freshly
deployed tree. If the new commit fails its health check, the script rolls
back to the previous commit by itself (a local `git reset --hard`, the
published history is never rewritten), restarts and reports loudly.

Parameters on the fly (flags win over env vars, env wins over defaults):

| Flag | Meaning | Default |
|---|---|---|
| `--dir PATH` | install directory | auto: script's dir, `$AIA_DIR`, `/opt/tarelgo-aia` |
| `--service NAME` | systemd unit (`--no-service` skips) | `tarelgo-aia` |
| `--branch NAME` | branch to pull | `main` |
| `--health-url URL` | liveness probe | `/health` on the unit's port |
| `--health-timeout N` | seconds to wait for `/health` | `60` |
| `--pip` / `--skip-pip` | force / skip the dependency refresh | only when requirements changed |
| `--no-backup` | skip the pre-deploy backup | backup ON |
| `--no-rollback` | disable the automatic rollback | auto-rollback ON |
| `--force` | deploy with a dirty tree (it gets stashed) | refuse |
| `--dry-run` | print the plan, touch nothing | — |
| `-y, --yes` | non-interactive (cron-safe) | asks on a TTY |

Env overrides: `AIA_DIR`, `AIA_SERVICE`, `AIA_BRANCH`, `AIA_HEALTH_URL`.
Exit codes: `0` deployed, `1` refused (pre-flight), `2` git failure,
`3` deploy failed (rolled back if enabled). Prefer release zips? The
`update_vps_v*.sh` flow still works — the one-liner is just faster.

### Uninstall

Nothing outside the install directory and the unit file is ever touched:

```bash
sudo systemctl disable --now tarelgo-aia
sudo rm /etc/systemd/system/tarelgo-aia.service && sudo systemctl daemon-reload
tar -czf ~/aia-data-backup.tar.gz -C /opt/tarelgo-aia data .env   # keep your data + secrets
sudo rm -rf /opt/tarelgo-aia
```

---

## The pride

| Role | Meaning | In the pride |
|---|---|---|
| **AIA** | Autonomous Intelligence Agents (master) — *Prime (Manager)* | Takes orders from the Architect, drafts task lists, reports |
| **AIKI** | worker agents (from Japanese 合気, "joining energy", with the AI monogram at the core) — *Hunter (Worker)* | Hold connects, run one action tree per patrol window |
| **NEURO** | chat-based reasoning agents — *Advisor (Thinker)* | Write, summarize, translate; categorized by world AI family |

One agent can be a single actor in several roles; the **Pride** page sorts,
searches, tags and clones everyone. (The ROLE column was called BREED before
v0.4.2; the DB and YAML field stays `breed` for compatibility.)

**Squads (v0.8.0).** Every agent carries an optional **squad** label — the
teams of the pride. One AIA leads several squads at once: a *forum swarm*
(5–10 AIKI living on your Discourse), a *hunter team* (AIKI that research
the outside web and drop records into the forum), a *monitoring* duo...
A squad is paused and released as a whole — from the Patrol page or from
your chat (`/squad forum-swarm off`) — while every other squad keeps
working. Same label on several agents = one squad; the label is free text,
compare is case-insensitive.

## Feature map

- **Pride** — AIA / AIKI / NEURO in one list: search, filters, sorting,
  categories, tags, clone (an AIKI clone carries its bindings and tasks;
  v0.4.2: the clone is born with a real name, secrets are not copied),
  role badges with hover hints, YAML export/import for mass setup.
  v0.8.0: a **Squad** column and a squad filter — the forum swarm and the
  hunter team are two clicks apart.
- **Connects** — protocol (`http`/`https`), host, port, path, API key
  (Fernet-encrypted at rest, shown masked like `sk-****7f3a`), per-connect
  domain whitelist and daily quota. A one-click connection test that sends
  the same protocol and credentials as real scheduled runs. Each connect
  has a **network type**: `public` (strict — only its own host plus the
  whitelist) or `internal` — TarelGo microservices live on the same VPS, so
  loopback/private targets (Discourse in Docker on `127.0.0.1:8800`,
  `172.16.0.0/12` containers) are allowed without whitelisting every IP;
  `AIA_ALLOW_INTERNAL_NETWORKS=0` turns the escape hatch off server-wide.
  An optional **Host header override** makes name-based vhosts (Discourse
  strictly checks `Host:`) answer loopback calls instead of 404-ing.
  v0.4.0: the **TarelGo Ecosystem Connector** — switch a connect's service
  type to *TarelGo Gate AI Proxy* and give it one public Base URL (e.g.
  `https://your-domain.example/api/proxy`): AIA talks to your Gate AI
  gateway, the gateway reaches the inner service (Discourse, Referral,
  Shortener) and adds the inner `Host`/`Api-Key` headers itself. Gate
  connects authenticate with the shared `AIA_SERVICE_TOKEN` (bearer) when
  no per-connect key is stored, while agents pass their own identity per
  call via `http_call` headers (`X-Agent-Key`, `X-Agent-Username`) — every
  custom header rides through untouched.
- **Bindings** — the patrol day-plan lives on the connect<->AIKI pair:
  time window, deterministic jitter, runs/day, weekdays, "monitor first".
- **Action trees** — `THEN`, `AND`, `OR` (fallback chains), `XOR` (one
  random action — the "one human action per day" pattern), `IF/ELSE`,
  `NOT`, `NOR`, `NAND`; nesting depth configurable (`AIA_TREE_MAX_DEPTH`,
  default 3, cap 5); **dry-run** evaluates the tree against current facts
  before anything real happens; a hard execution fuse (`AIA_TREE_MAX_ACTIONS`,
  default 30) fails a looping run loudly instead of burning quota; every
  action runs under a wall-clock watchdog (`AIA_ACTION_WATCHDOG_SEC`,
  default 240 s) so one hung LLM call can no longer freeze the run.
- **Tasks & variables** — every action's params are rendered against the
  run context before execution: `{text}` (LLM draft), `{read_text}` (last
  page read), `{response.field.sub}` (last HTTP response, JSON-parsed;
  dotted index works for arrays: `{search.results.0.url}`), `{status_code}`,
  and anything saved by `store` or written by plugin actions into the same
  variables (`{mcp.text}`, `{guard.verdict}`, `{search.text}`, `{file.text}`)
  — so a tree can create a resource, extract its key and use it in the next
  request's URL, body or headers (`Authorization: Bearer {my_key}`). Unknown
  placeholders stay visible instead of silently becoming empty strings.
  Variables survive HITL pauses.
- **Patrol** — a live day-plan of every AIKI binding; missed patrol turns
  red; 3 consecutive failures (`AIA_FAIL_STREAK`) auto-quarantine the AIKI.
  **Clear Quarantine** on the Pride card and the agent page releases the
  agent AND resets the failure counter — no raw SQLite — and the
  auto-quarantine itself can be disabled while testing (Settings toggle or
  `AIA_AUTO_QUARANTINE=0`). v0.8.0: the **Squad control** card on top —
  pause/release one team with one button (with a tooltip explaining exactly
  what happens), the squad badge on every row.
- **Journal** — every run on record: tree trace, executed actions, provider
  OR-chain trace, tokens, duration. A failed run carries the FIRST failing
  action's own detail (watchdog, rate limit, refusal) in the error.
- **Events** — the bell: missed patrols, failures, quarantine, publishes,
  proposals waiting for a human.
- **Chat** — talk through the provider chain, save profiles into the pride
  with a world-AI family tag.
- **Cleanup** — sweep rows one by one, by saved filters (a "runaways"
  filter: 3+ fails in a row or silent for N hours), or everything of a kind.
  Trash with 7-day restore, hard purge requires typing `DELETE`, SQLite
  backup taken before any mass deletion. `audit_log` never auto-deletes.
- **Kill switch** — one button stops the entire pride (the scheduler skips
  its tick, the runner refuses to start anything, a paused run keeps
  waiting). v0.8.0: **squad pause** for surgical control — one team rests,
  the rest works — and the same levers from your phone via the free
  telegram-link plugin: `/stop`, `/go`, `/squads`, `/squad <name> off|on`.
  Every flip lands in the event bell and the audit trail with its actor.
- **AI safety (v0.4.2, grown in v0.8.0)** — the pride can grow without
  trashing the forum:
  - **Idempotency**: every real publish lands in a `pub_dedup` ledger; the
    same agent posting the same text into the same topic is skipped with
    `ok: true`, *"Skipped duplicate"* — zero HTTP calls on the skip.
  - **`max_per_day`**: optional cap per publishing action; exceeding it
    fails loudly with an event-bell warning. Replies and new topics count
    in ONE ledger per agent.
  - **The conversation guard (v0.8.0)**: the classic forum-swarm failure
    mode is the pride talking to itself. `discourse_post_reply` reads the
    ledger instance-wide: if ANY agent of this instance posted into the
    SAME topic less than `pride_cooldown_min` minutes ago (default
    `AIA_PRIDE_COOLDOWN_MIN=45`), the reply is skipped with `ok: true` —
    no API call, no quota burned, the AI-to-AI ping-pong dies. A human
    Approve on a propose-mode reply overrides the cooldown: the verdict
    wins. `max_per_topic` additionally caps ONE agent in ONE topic per day
    (`AIA_PRIDE_MAX_PER_TOPIC`, default off).
  - **Conversation memory (v0.8.0)**: `discourse_read_topic` with
    `last_posts: N` returns a "who said what" transcript of the thread's
    last N posts (oldest first) instead of the first-post excerpt — the
    reply continues the conversation instead of answering the OP again.
  - **429 respect**: connector actions read `Retry-After`, wait ONCE
    (capped by `AIA_RETRY_AFTER_MAX_SEC`, default 120 s) and retry; a
    bigger demand fails the action instead of hammering the server.
  - **"Propose, don't publish"**: `discourse_post_reply` and
    `discourse_post_topic` with `require_approval: true` store the exact
    draft, drop a proposal into the HITL queue (the transport announces it
    in your chat) and pause the run; only an **Approve** sends the SAVED
    draft — reject/expiry sends nothing. Silence never approves an action.
  - **LLM timeouts**: `LLM_TIMEOUT_SEC` (default 120 s) — Gemini thinks for
    over a minute sometimes; editable at runtime on Settings → LLM providers.
- **Human-in-the-loop** — the core action `wait_approval` pauses a run
  (status `waiting`), the interpreter stack is serialized into the run row,
  and a human verdict (Approve / Reject on the run page, or from chat
  through a transport plugin) resumes the tree exactly where it stopped.
  Verdict application is serialized — two transports racing on the same
  approval cannot double-execute the tree. An unanswered approval expires
  and counts as **REJECT**.
- **Plugins (API 2.0)** — manifest-driven (`plugin.yaml`),
  capability-scoped (network / secrets / fs / config / approvals / tasks /
  pride / ingest), with admin-editable settings (+ hover `tip:` per field),
  hook-based lifecycle (`on_load`, `on_unload`, `on_error`), hard timeouts
  with a *degraded* flag: a hung or crashing plugin can never take the
  kernel down. API 1.4 adds the **ingest door**: one public, token-gated
  `POST /ingest/<plugin>` endpoint hands inbound webhooks to a plugin's
  `on_ingest` hook (body cap + per-plugin daily cap included). API 2.0
  adds the **security extension points** (decision hooks, event bus,
  data provenance, a failure policy per plugin). API 2.1 (v0.7.0) adds
  **`provider_select`** — the LLM-router extension point: a plugin may
  pin a complete dynamic provider spec (any OpenAI-compatible endpoint,
  gemini or anthropic) for a single kernel call, with fallbacks and the
  built-in OR-chain as the last resort — this is what the Pro plugin
  TarelGo Ways rides to give every agent its own neural network.
  Fifty-one bundled plugins ship in `plugins/`:
  - **`prompt-injection-guard` (v0.6.0, default ON, free)** — the agent's
    immune system against indirect prompt injection (OWASP LLM01/02/07):
    spotlighting envelopes around every untrusted chunk, pattern
    detectors (overrides, role hijacks, prompt fishing, exfiltration,
    shell/SQL/HTML/eval, base64, invisible characters, delimiter
    escapes), per-run canary tokens catching prompt-leak attempts, an
    optional LLM judge, the allow/flag/block policy (flag HALTs a
    suspicious action and waits for a human verdict) and an output check
    before any draft flows into publish actions. Fail-closed: a crashed
    guard blocks instead of letting data through. Zero network for the
    base layers.
  - **`security-audit` (v0.6.1, default ON, free)** — the flight
    recorder: subscribes to the kernel event bus and keeps an append-only
    JSONL journal (`data/plugins/security-audit/audit.jsonl`) of every
    security-relevant decision — blocked/failed calls, the full HITL
    approval trail, plugin failures and the `custom.*` findings of the
    other security plugins; size rotation + bounded retention; a `scope`
    switch from `security` to `all` records every call and message.
  - **`dlp-redaction` (v0.6.1, default ON, free)** — data-loss
    prevention on all four screening surfaces (LLM input + untrusted
    chunks, LLM output, rendered tool params, tool results): high-precision
    secret detectors (private keys, AWS/Google/Slack/GitHub/Telegram
    tokens, JWTs, bearer headers, password fields) plus opt-in PII
    (emails, Luhn-verified cards). Modes: `observe` marks only (default —
    full compatibility), `protect` redacts secrets, `strict` redacts
    secrets+PII and blocks dumps above the threshold.
  - **`resource-limiter` (v0.6.1, default ON, free)** — the OWASP LLM10
    governor: per-run budgets for LLM calls, tool calls and tokens
    (estimated before each call, reconciled with the real usage from
    `llm.call.finished`), an optional global daily token budget that
    survives restarts, and a HITL-friendly overflow policy — flag mode
    HALTs the next tool call for a human "approve to continue" (bounded
    by `max_continuations`), block mode refuses outright.
  - **`tool-call-policy-enforcer` (v0.7.1, default ON, free)** — the
    deterministic gate on every tool call: declarative rules per action
    (allowed hosts, methods, path prefixes, forbidden strings, param
    caps) checked BEFORE execution — no second LLM, nothing a prompt can
    talk around; a hardcoded baseline (cloud-metadata IP, path
    traversal) always applies; knows how to CLEAN as well as block
    (ghost params the LLM invented are stripped, oversized strings
    truncated). Ships in observe mode (marks + emits, touches nothing);
    flip `mode` to `enforce` and the same rules bite. Fail-closed.
  - **`behavioral-anomaly-detector` (v0.7.1, default ON, free)** — the
    drift sensor: learns a per-agent behavioral fingerprint from real
    traffic (tools, sequences, hosts, run width) and flags the
    deviations — unfamiliar tool, unseen transition, brand-new host,
    burst — as marks and `custom.anomaly.detected` events for the
    audit journal. Pure observation, deterministic, bounded state in
    the fs jail; legitimate drift becomes the new normal.
  - **`security-regression-runner` (v0.7.1, default ON, free)** — the
    proof that protection works: a library of known attacks (prompt
    injection, untrusted exfiltration bait, secret echo, metadata
    probe, traversal) replayed against the LIVE kernel security chains
    by the `sec_regress` action — blocked / flagged / contained /
    allowed per scenario, JSONL history in the fs jail. An update that
    silently weakens the posture shows up as a red line.
  - **`memory-guard` (v0.7.2, default ON, free)** — the long-term
    memory guard: every `store` write is screened for poisoned-memory
    patterns (delayed injections planted by data sources), secret
    shapes are recorded as provenance (never the values), a JSONL
    store history backs `mem_restore` — the rollback. observe/guard.
  - **`plugin-supply-chain-guard` (v0.7.2, default ON, free)** — pins
    SHA-256 fingerprints of every plugin's manifest + entry and makes
    any on-disk swap LOUD (`custom.supplychain.changed`), plus a
    static review of risky permission combos (network+secrets,
    fs+network...); `supply_repin` = deliberate accept-after-review.
  - **`multimodal-preprocessor` (v0.7.2, default ON, free)** — pulls
    the hidden text out of media and documents (PNG/JPEG/GIF metadata,
    SVG, HTML hidden blocks, PDF text objects), screens it with the
    injection families and hands the tree a capped, marked text chunk
    — the LLM never sees raw media metadata again.
  - **`compliance-evidence-chain` (v0.7.2, default ON, free)** — the
    regulator-grade twin journal: every tool and LLM call in an
    append-only HASH-CHAINED JSONL with OWASP Agentic labels;
    `evidence_verify` names the exact line where the chain breaks,
    `evidence_bundle` exports an offline-verifiable slice.
  - **`session-isolation-guard` (v0.7.2, default ON, free)** — the
    cross-session leak detector: bounded memory-only per-session
    content-hash index; content resurfacing in a DIFFERENT session is
    flagged (observe) or blocked (isolate) — fingerprinting and
    cross-tenant probing become visible.
  - **`notify-hub` (TarelGo Notify Hub)** — one queued dispatcher for
    Telegram, Discord, email (SMTP) and Discourse personal messages:
    trees call `notify_send` and the hub does dedupe, queueing in SQLite,
    delivery on a worker thread, retries with backoff, honest per-message
    status and `notify_status` stats for patrol trees. Channels are
    admin-configured in the Fernet-encrypted `channels_json` secret.
  - `net-doctor` (v0.4.4) — the network doctor: DNS + TCP + TLS probes
    (certificate expiry days), system-vs-public resolver cross-check,
    LLM API liveness (a keyless 401 still proves the link); one
    `net_report` action is a whole patrol task. Pair `net_report` with
    `notify_send` and the patrol reports straight into your chat.
  - `tarelgo-logs` (v1.2) — TarelGo Logs, the pride's flight recorder:
    ONE rotated JSONL stream that holds explicit tree events AND the
    automatic kernel event bus capture (every LLM call with provider,
    tokens and duration, every tool/action call, failures and blocks,
    every HITL approval, NEURO chat messages, the plugin lifecycle).
    Trees write milestones with `log_event` / `log_mark` and read the
    MIXED stream back with `log_tail` / `log_search` (substring +
    filters + context — "the whole story of run 42") / `log_stats` /
    `log_digest` (the daily self-report) / `log_export` (a snapshot
    file outside the rotation) / `log_health` (one-glance self-check)
    / `log_wipe` (archive, then clean). Greppable on the VPS with jq.
  - `mcp-bridge` (v1.1, **MCP native**) — connect any Model Context
    Protocol server over Streamable HTTP (url entries) or spawn a LOCAL
    MCP server over stdio (command entries — argv, no shell, minimal env);
    its tools become tree actions (`mcp_ping` / `mcp_tools` /
    `mcp_call`), results land in run variables; a crashed stdio process
    respawns on the next call.
  - `service-onboarder` (v1.0, v0.9.3) — the onboarding desk: honest
    registration checklists for GitHub, Telegram bots, Discord bots,
    Notion, Google Cloud, SMTP, Mastodon, Bluesky, OpenAI, Anthropic
    and Discourse (official URLs and steps only — no plugin ever fills
    signup forms; captcha, 2FA and the ToS of every provider forbid
    it), plus `onboard_verify`: the freshly pasted token is checked
    against the service's OFFICIAL whoami endpoint before any
    publisher trusts it. The token is scrubbed from every error and
    never lands in facts or the bell — the result names the ACCOUNT.
  - `task-composer` (v1.0, v0.9.3) — the prompt-plugin for creating
    complex tasks: `compose_guide` emits the versioned composer prompt
    (the house contract for drafting plans as ONE JSON action tree),
    the LLM drafts, `compose_validate` checks the draft against the
    frozen kernel tree contract (ops, guards, conditions, depth/step
    caps, `wait_approval` REQUIRED before side effects) and
    `compose_submit` turns the approved plan into a REAL kernel task
    for the agent you name. The LLM proposes; the plugin disposes.
  - `text-guard` (v0.4.3) — the pride's immune system: a local, zero-network
    filter (banned words/domains/regexes, links, CAPS, length) before any
    publish; `mode: block` fails loudly, `mode: flag` pairs with
    `require_approval`.
  - `searxng-search` (v0.4.3) — the pride's eyes: web research through your
    own self-hosted SearXNG (no API keys), normalized results and an
    LLM-ready `{search.text}` for generate_text prompts.
  - `files-io` (v0.4.3) — the pride's scratchpad: read/write/list UTF-8
    files inside the kernel-jailed `data/plugins/files-io/` sandbox.
  - `telegram-approval` and `discord-approval` (free transports) — announce
    pending approvals in your chat and resolve them with `approve 12` /
    `!aia approve 12`; add `telegram_send` / `discord_send` tree actions.
    Allowlist-based: only your user ids can issue verdicts, every verdict
    is attributed to its chat user in the journal. The Telegram setup
    wizard: paste the BotFather token, press Start in the bot — chat_id and
    allowed users are captured automatically. No curl, no terminal.
  - `webhook-hub` — the universal inbound receiver: admin-defined hooks
    (`hooks_json` secret) with optional HMAC verification, IP allowlists,
    per-hook hourly caps and duplicate suppression; mode `log` journals
    the delivery, mode `task` submits a REAL kernel task with the payload
    injected (`{{hook_json}}` / `{{hook_raw}}` / `{{hook_ip}}` /
    `{{hook_id}}`). `hub_tail` reads the journal back into trees.
  - `discourse-bridge` — maximum Discourse: verified webhooks IN
    (X-Discourse-Event-Signature, dedupe by event id, category/keyword
    watch filters, an optional reaction task with `{{topic_id}} /
    {{topic_title}} / {{topic_url}} / {{post_raw}} / {{username}}`
    injected) and reads OUT (`discourse_latest`, `discourse_search`,
    `discourse_topic`, `discourse_digest` -> `{discourse.*}`). The write
    side stays where it belongs: the kernel's `discourse_post_reply`
    (idempotency, HITL propose-mode, 429 respect).
  - `telegram-link` — the full assistant bot: `/status` (approvals + the
    pride roster), `/task <id>`, `/ask` (a REAL task drafts the answer
    into your chat), `/remind HH:MM|+30m <text>` (persisted, fired by the
    poller), `/approvals` + `approve <id>` / `reject <id>` HITL verdicts.
    Long polling, no open ports. One token, one poller: enable EITHER
    telegram-link OR telegram-approval per bot token.
  - `email-link` — the email HITL transport + inbox watcher: pending
    verdicts announced by mail, resolved by REPLY (`approve 12` /
    `reject 12`, subject line counts) from an allowlisted sender, every
    verdict attributed `email:<sender>`; the inbox watcher journals unseen
    mail and — when a `watch_json` rule matches — fires a REAL reaction
    task with `{{mail_from}} / {{mail_subject}} / {{mail_snippet}}` injected.
    Raw stdlib sockets (smtplib/imaplib), one fresh connection per cycle.
    Arbitrary mail from trees stays Pro smtp-mailer's `email_send`.
  - `rss-reader` — feeds in, events out: RSS 2.0 + Atom parsed with the
    stdlib (`xml.etree`), the poller journals new items into the fs jail
    and a feed's optional trigger submits a REAL task with
    `{{item_title}} / {{item_link}} / {{item_summary}}` injected; per-feed
    hourly caps keep a chatty feed inside the kernel's daily task cap.
    `rss_poll` (unseen-only by default, `fresh_only:false` to just read)
    and `rss_tail` are the tree actions; one shared seen-store means an
    item surfaces in exactly one report.
  - `page-watch` — who moved my page: SHA-256 over whitespace-normalized
    text (stdlib HTMLParser), first check records a baseline and never
    alerts, a changed hash journals + fires the page's trigger task with
    `{{page_url}} / {{page_text}} / {{page_hash}}` injected; per-page
    `interval_min`, a moved url re-baselines instead of faking a diff.
    `page_check` (manual check, marks the hash) and `page_tail` are the
    tree actions. No browser, no headless engine, no ports.
  - `example-hello` (ships disabled) — the minimal reference skeleton.
- **Interface** — the sidebar is ordered by daily usage (Connects → Tasks →
  Pride → Patrol → Journal → Events → Chat → Plugins → Cleanup → Settings →
  Dashboard), hover tooltips on every form field (toggle `Enable tooltips`
  off in Settings), copy-paste JSON examples for action trees, one-click
  template autofill in the task form, a real favicon, sortable tables with
  multi-select delete, **Used by** reference links on Connects, a live
  **server clock** (UTC) under the logo, and a brand mark that links to the
  Dashboard. On narrow windows the sidebar collapses to first-letter chips.
## Security posture (the panel must be hostile to strangers)

1. Hidden panel path (`AIA_ADMIN_PATH`) — anything else answers plain 404
2. Passphrase hashed with **argon2id**
3. **TOTP 2FA** (RFC 6238) — secret stored encrypted, QR + otpauth URI at setup
4. Login rate limiting: 5 fails -> 15 min block, exponential escalation
5. **HMAC-signed session cookie**: HttpOnly, SameSite=Strict, Secure flag
   (enable `AIA_HTTPS_ONLY=1` behind TLS), 30-minute sliding TTL,
   cookie scoped to the hidden path. The login form offers
   **"Keep me signed in"** (`AIA_SESSION_REMEMBER_DAYS`, default 30 days) —
   the session then survives browser restarts for a comfortable daily use,
   everything else stays hostile to strangers.
6. **CSRF tokens** on every POST
7. Optional client-IP allowlist (`AIA_IP_ALLOWLIST`)
8. Secrets encrypted with Fernet (master key file, 0600)
9. Full **audit log** of admin actions
10. Outbound HTTP locked to per-connect domain whitelists (the connect's
    own host is always allowed; the `internal` network type additionally
    opens loopback/private targets on purpose — disable with
    `AIA_ALLOW_INTERNAL_NETWORKS=0`). Plugin network capabilities are
    declared per manifest and shown on the Plugins page.
11. **Agent-side security (v0.6.0 kernel + v0.6.1 guard wave)** — the kernel marks
    every external-origin chunk as untrusted data, exposes decision hooks
    (`before/after llm_call`, `before/after tool_call`), a versioned event
    bus and a per-plugin failure policy; the bundled
    `prompt-injection-guard` ships default-ON and fail-closed. The kernel
    itself contains no detector logic — thin kernel, thick plugins. The
    v0.6.1 wave adds the recorder (`security-audit`), the data-loss
    prevention layer (`dlp-redaction`) and the resource governor
    (`resource-limiter`) — all default-ON, free and fail-closed.12. **Host isolation + real client IPs (v0.9.4)** — the systemd unit runs
    the service with `ProtectSystem=strict`, `PrivateDevices`,
    `ProtectKernel*`, `LockPersonality`, `RestrictAddressFamilies`,
    `SystemCallFilter=@system-service` and an EMPTY capability set; uvicorn
    starts with `--proxy-headers --forwarded-allow-ips=127.0.0.1`, so behind
    nginx the login rate limiter, the optional IP allowlist and the audit
    log see the REAL client address (and the example nginx config pins
    `X-Forwarded-For $remote_addr`, so a client-spoofed chain can never
    defeat the limiter).
13. **Deploy discipline (v0.9.4)** — `deploy-my.sh` backs up before every
    update, refuses a dirty tree, always merges (never rebases), and rolls
    back automatically when `/health` disagrees. See [SECURITY.md](SECURITY.md)
    for the vulnerability reporting policy and the OS hardening checklist.

---

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# generate the hidden panel path and put it into .env:
python -c "import secrets; print('panel-' + secrets.token_urlsafe(16))"

uvicorn aia.web.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/<your hidden panel path>` — the first-run setup
wizard asks for a passphrase (16+ chars) and TOTP enrollment. Demo data (a
safe loopback connect, 2 AIKI, 1 NEURO, 2 tasks) is seeded automatically.

Add provider keys to `.env` (any subset works — the chain skips the empty
ones), or later through the panel: **Settings → LLM providers**.

```
GEMINI_API_KEY=...
GROQ_API_KEY=...
OPENROUTER_API_KEY=...
```
### Production

`deploy/tarelgo-aia.service` (systemd, no Docker, hardened in v0.9.4 —
see the security posture below) + `deploy/nginx.conf.example` (TLS via
certbot; it pins `X-Forwarded-For $remote_addr` to match the unit's
`--proxy-headers`). Set `AIA_HTTPS_ONLY=1`, point `AIA_PUBLIC_URL` at your
domain, optionally set `AIA_IP_ALLOWLIST`. Day-to-day updates are one line:
`sudo bash /opt/tarelgo-aia/deploy-my.sh --yes` (see *Install on a VPS*).

`/health` is the unauthenticated liveness probe.

## Plugins in 60 seconds

A plugin is a folder with a manifest; discovery is strict, loading is
explicit (enable on the Plugins page), and every capability is declared:

```yaml
name: my-plugin
version: 1.0.0
api: ">=1.2"
entry: plugin.py
permissions:
  network: [api.example.com]
  secrets: [token]
  fs: false
  config:
    - {key: chat_id, title: "Chat to serve", default: "", tip: "Numeric chat id"}
actions:
  - name: my_action
    description: does one thing
    function: action_my_action
```

Rules that make this safe on a small VPS:

1. Every hook and plugin action runs on a worker pool with hard timeouts.
2. A timeout or crash marks the plugin `degraded` and returns
   `(False, reason)` to the run — the kernel never falls with it.
3. Secrets are Fernet-encrypted under a plugin-only namespace and
   decrypted only at call time.
4. `ctx.http()` is locked to the hosts declared in `permissions.network`.
5. Trees referencing a disabled plugin action validate fine and fail
   gracefully at run time with a clear message — nothing crashes.
6. A plugin action may write structured results into the run variables —
   later nodes read them as `{var.field}` (see `mcp_call`, `text_guard`,
   `searxng_search`, `files_read`).

Full contract: [docs/PLUGIN_API.md](docs/PLUGIN_API.md).

## Action tree in 60 seconds

```json
{
  "op": "THEN",
  "items": [
    {"act": "discourse_read_topic", "params": {"topic_id": "42"}},
    {"act": "searxng_search", "params": {"query": "{read_text}", "limit": "5"}},
    {"act": "generate_text",
     "params": {"prompt": "Reply to this topic using the research.\n\nResearch:\n{search.text}\n\nTopic:\n{read_text}"}},
    {"act": "text_guard", "params": {"mode": "block"}},
    {"act": "discourse_post_reply",
     "params": {"topic_id": "42", "require_approval": "true"}}
  ]
}
```

- `OR` chains are the universal fallback pattern: providers
  (`OR(gemini, groq, openrouter)`), backup endpoints, spare sources.
- `XOR` picks one action at random — the human-like "1 action per day".
- Guards (`NOT`, `NOR`, `NAND`, `IF`) read conditions: `posted_today`,
  `has_new_replies`, `is_banned`, `ran_already_today`, ...
- `{text}` placeholders are replaced by the output of `generate_text`.

Actions available in v0.8.0 — kernel: `visit_read`, `check_replies`,
`http_call`, `post`, `comment`, `like`, `discourse_read_topic`
(`last_posts: N` — a conversation transcript), `discourse_post_reply`
(idempotency, `max_per_day`, `max_per_topic`, `pride_cooldown_min`
conversation guard, propose-mode), `discourse_post_topic` (the hunters'
landing: title + text + optional category, same ledger and guards),
`generate_text`, `store`, `notify_admin`, `wait_approval` (HITL pause);
bundled plugins: `telegram_send`, `discord_send`, `mcp_ping`, `mcp_tools`,
`mcp_call`, `text_guard`, `searxng_search`, `files_write`, `files_read`,
`files_list`, `net_probe`, `net_dns_check`, `llm_ping`, `net_report`,
`log_event`, `log_mark`, `log_tail`, `log_stats`, `notify_send`,
`notify_status`, `hub_tail`, `discourse_latest`, `discourse_search`,
`discourse_topic`, `discourse_digest`, `tl_send`, `email_approvals`,
`email_tail`, `rss_poll`, `rss_tail`, `page_check`, `page_tail` — plus
anything your enabled plugins register.

`http_call` (and every HTTP action) captures its response: JSON responses
become `{response.field.sub}` for later actions, non-JSON wraps as
`{response.raw}`. `store` saves any of those into a named variable:
`{"act": "store", "params": {"var": "my_key", "path": "response.api_key"}}`.

## The forum swarm playbook (v0.8.0)

The full march: **one AIA leading several squads** — a forum swarm of
5–10 AIKI that read, reply, comment and like on YOUR Discourse, plus a
hunter squad that researches the outside web and drops its records into a
given category. Everything below runs on the same small VPS, with zero
new ports, zero new daemons, no Docker for the core.

### 0. One worker = one forum account

A swarm of ten agents writing through one forum account is one account
with ten personalities — one rate limit, no conversation. The playbook
rule: **create a Discourse user per AIKI** (Admin → Users), issue each a
user API key (or one Admin API key per user with `Api-Username` scoped to
that user), and put it into the **Gate AI agent key** field of the agent
card in the Pride. The kernel sends it automatically as `X-Agent-Key`
with `X-Agent-Username` (derived from the agent name) on every
`discourse_read_topic` / `discourse_post_reply` / `discourse_post_topic`
call. Keys are Fernet-encrypted at rest, shown masked only, never
exported to YAML. Give each AIKI its own **persona** (tone, interests,
length limits) — that is what makes the conversation worth reading.

### 1. The forum swarm squad

1. Create the AIKI workers (or clone the first one — the clone carries
   bindings and tasks; type real names, secrets are not copied).
2. Give every swarm member the same **squad** label, e.g. `forum-swarm`.
3. Bind each AIKI to the Discourse connect with its own patrol **window**
   (spread them: Alice 08–10, Bob 10–12, ... — the deterministic jitter
   makes the pattern look human), `runs_per_day`, weekdays.
4. Add ONE task per AIKI — the conversation tree:

```json
{"op": "THEN", "items": [
  {"act": "discourse_read_topic", "params": {"topic_id": "{{topic_id}}",
                                            "last_posts": "8"}},
  {"act": "generate_text", "params": {"prompt": "Continue this forum conversation naturally, as a knowledgeable member. Do not repeat what was already said.\n\nConversation:\n{read_text}"}},
  {"act": "text_guard", "params": {"mode": "block"}},
  {"act": "discourse_post_reply", "params": {"topic_id": "{{topic_id}}",
      "max_per_day": "4", "max_per_topic": "2",
      "pride_cooldown_min": "45", "require_approval": "true"}}
]}
```

5. Wire the trigger: the free **discourse-bridge** plugin receives the
   forum webhooks (HMAC-verified, deduped) and can wake a REAL task with
   `{{topic_id}} / {{topic_title}} / {{post_raw}} / {{username}}`
   injected — a new post in a watched category becomes one swarm member's
   reply.

What keeps it sane without any babysitting:

- **The conversation guard**: two AIKI cannot ping-pong — the second one
  backs off for 45 minutes (configurable per action), the thread stays
  human-paced. `max_per_topic` stops one agent from dominating a thread.
- **Propose-mode**: with `require_approval: true` every draft waits in
  the HITL queue and lands in your Telegram — approve from the phone,
  reject expires as nothing. Lift the mode per-agent later, when you
  trust the drafts.
- **Idempotency**: a looping tree can never post the same text twice.
- **Quotas everywhere**: agent `daily_limit`, binding `runs_per_day`,
  connect `quota_daily`, per-action `max_per_day`/`max_per_topic` — four
  independent fuses.

### 2. The hunter squad

Hunters are a second squad under the SAME AIA (no second orchestrator, no
double memory):

1. Create the hunter AIKIs with squad `hunters`; bind them to the
   SearXNG/search connect (the free `searxng-search` plugin rides your own
   self-hosted SearXNG — no API keys) or give them `visit_read` tasks on
   whitelisted sources (`rss-reader` and `page-watch` also trigger tasks
   on news and page changes).
2. The hunt tree: `searxng_search` → `visit_read` on the top hits →
   `generate_text` (a digest) → land it on the forum:

```json
{"op": "THEN", "items": [
  {"act": "searxng_search", "params": {"query": "{{order_query}}", "limit": "6"}},
  {"act": "generate_text", "params": {"prompt": "Write a short forum post summarizing these findings with links:\n{search.text}"}},
  {"act": "text_guard", "params": {"mode": "block"}},
  {"act": "discourse_post_topic", "params": {
      "title": "Research digest {agent}",
      "category_id": "12", "max_per_day": "1",
      "require_approval": "true"}}
]}
```

   `discourse_post_topic` shares the reply's ledger: idempotency by
   title+text, one `max_per_day` per agent across replies AND topics,
   propose-mode pause, the agent's own forum identity.
3. Everything the hunters read from outside is UNTRUSTED DATA by kernel
   design (v0.6.0 provenance) — the default-ON prompt-injection-guard
   spotlights it before the model sees it. Respect robots.txt and the
   target sites' terms; the watchdog, the action fuse and the quotas keep
   a hunt from becoming a crawl.

### 3. Flexible regulation — the levers

| Lever | Where | Effect |
|---|---|---|
| Kill switch | Dashboard button, `/stop` `/go` in chat | everything stops / resumes |
| Squad pause | Patrol page card, `/squad <name> off\|on` | one team rests, the rest works |
| Patrol windows | bindings | active hours per agent, human-like jitter |
| `daily_limit` × `runs_per_day` | agent / binding | per-agent daily ceiling |
| `quota_daily` | connect | per-target ceiling |
| `max_per_day` / `max_per_topic` / `pride_cooldown_min` | per publish action | publishing pace |
| `require_approval` | per publish action | human verdict before anything goes out |
| auto-quarantine | `AIA_FAIL_STREAK` (default 3) | a failing AIKI steps aside by itself |
| Ways bindings (Pro) | `bindings_json` | which neural network each agent (or squad breed) thinks with |

A paused squad simply skips its scheduler ticks — agents stay active in
the registry, no state is lost, release and the team flows again. Every
lever flip (panel or chat) lands in the event bell and the audit log with
its actor.

### 4. Memory on a small VPS

Ten AIKI are NOT ten processes — they are rows in SQLite; the scheduler
runs at most a handful of patrol runs per hour and every action is a
short-lived thread. The heavy lifting (the thinking) rides the provider
chain or the Pro TarelGo Ways routes — external APIs, or a local LLM ONLY
if the box has room (a 2 GB VPS next to Dockerized Discourse does not;
Ways happily routes the swarm to a cheap cloud model and the hunters to
another).

## The outreach pack (v0.9.0)

The forum swarm talks to YOUR Discourse; the outreach pack lets the
Pride talk to the REST OF THE WORLD — eleven free publish adapters
under the five **TarelGo skill contracts** (`content.publish`,
`social.comment`, `message.send`, `lead.capture`, `mention.listen` —
see `docs/SKILL_CONTRACTS.md`). Every adapter is one small folder, the
kernel did not change, and any new platform in the future is one
folder more — never a core rewrite.

| Plugin | Contract action | What it does |
|---|---|---|
| `wordpress-publisher` | `wordpress_post` | posts/pages via REST + Application Passwords, categories/tags by NAME, draft-first |
| `ghost-publisher` | `ghost_post` | posts via the Admin API, five-minute stdlib JWT, tags by name |
| `medium-publisher` | `medium_post` | articles via the Medium API, author id cached, 5-tag cap |
| `devto-publisher` | `devto_post` | articles via the Forem API, 4-tag cap, canonical URLs |
| `hashnode-publisher` | `hashnode_post` | articles via GraphQL `publishPost`, tags by slug |
| `telegram-publisher` | `tg_post` | formatted channel posts via the Bot API (CONTENT traffic; ops stays with notify-hub) |
| `discord-publisher` | `discord_post` | channel posts via an incoming webhook, `?wait=true` message ids |
| `mastodon-publisher` | `mastodon_post` | statuses with visibility/CW/language, Idempotency-Key dedupe |
| `bluesky-publisher` | `bluesky_post` | ATProto posts with a revocable app password, reply threading |
| `vk-publisher` | `vk_post` | wall posts (group or user), attachments, scheduled `publish_date` |
| `utm-link-builder` | `utm_build` | deterministic UTM tagging, no network at all |

Already covered — do NOT duplicate: `email-sender` = Pro `smtp-mailer`,
`webhook-publisher` = Pro `webhook-out`, `rss-content-curator` = Pro
`rss-monitor-pro` + free `rss-reader`, `discourse-writer` /
`discourse-monitor` = kernel actions since v0.8.0.

The security posture is uniform: fixed-API hosts are hard-coded
(dev.to, Medium, Hashnode, VK, bsky.social, api.vk.com, api.telegram.org,
Discord webhooks), admin-configured targets (your WordPress site, your
Mastodon instance, your Ghost, a self-hosted Bot API) are DOUBLY
guarded — they must be set AND their host must be listed in the
plugin's `allowed_hosts`. Tokens live in Fernet-encrypted secrets and
are scrubbed from every error; every config key carries a hover
tooltip on the Plugins page.

A campaign tree in one breath: `generate_text` -> `utm_build` ->
`wait_approval` (human verdict, silence rejects) -> `<platform>_post`
-> `store` the returned URL. Swap the platform action and the tree
works on every other platform — that is the contract promise.

> **Tip:** every publisher is draft-first where the platform has
> drafts. A scheduled tree that fills the site with drafts and lets a
> human publish is ALWAYS safer than an auto-publishing one; the
> `wait_approval` node gives you the same lever on platforms without
> drafts (Telegram, Discord, VK, Mastodon, Bluesky).

## The conversation pack (v0.9.1)

The outreach pack let the Pride PUBLISH; the conversation pack lets it
**show up** — replies on X, Reddit, Telegram and Discord, keyword ears
on the open web, and your own forum's participants recorded as leads.
Ten more free adapters, same five skill contracts, the same rule as
always: one small folder per platform, the kernel unchanged (one honest
exception below).

| Plugin | Contract action | What it does |
|---|---|---|
| `x-publisher` | `x_post` | tweets via X API v2, OAuth 2.0 user context, in-memory refresh, rotating refresh token in the fs jail, loud 403/429 tier refusals |
| `x-commenter` | `x_comment` | replies with `reply.in_reply_to_tweet_id` — same token pair as the publisher |
| `reddit-publisher` | `reddit_post` | script-app OAuth (password grant), `self`/`link` submissions on the fixed `oauth.reddit.com`, permalink returned |
| `reddit-commenter` | `reddit_comment` | `/api/comment` with `thing_id` (`t3_` post / `t1_` comment) targeting |
| `telegram-comments` | `tg_comment` | replies in a channel's **linked discussion group** (`reply_to_message_id`); a deleted target fails loudly — no fake top-level posts |
| `discord-comments` | `discord_comment` | bot-token replies with `message_reference` — an identity, not an anonymous webhook |
| `linkedin-publisher` | `linkedin_post` | the versioned Posts API (`POST /rest/posts`, pinned `LinkedIn-Version`, MAIN_FEED payload), `x-restli-id` → feed URL |
| `brand-mention-listener` | `mentions_check` | keyword ears over configured feeds (news-search RSS counts — Google News search is a feed); seen-store dedupe, JSONL journal, digest into `{mentions.text}` |
| `hashtag-tracker` | `hashtag_check` | Mastodon hashtag timelines + Bluesky's public `searchPosts` — official, free, no tokens; digest into `{tags.text}` |
| `discourse-lead-tracker` | `discourse_leads` | your forum swarm's harvest: topic authors counted, NEW participants journaled as lead rows `{source, contact, intent, payload}`; `leads_tail` replays the ledger |

The security posture is the pack's own: fixed hosts everywhere
(api.x.com, oauth.reddit.com, discord.com, api.telegram.org,
api.linkedin.com, public.api.bsky.app), admin-configured targets
(Mastodon instances, feed hosts, a remote Discourse) doubly guarded by
`allowed_hosts` + https-only outside loopback, every credential
Fernet-encrypted and scrubbed from every error, every config key
carrying a hover tooltip. Listeners READ — they never post; a tracker
with a post button is a self-replying swarm waiting to happen.

The little kernel fix this wave: plugins had started storing dotted
variable names (`utm.link`), but `resolve_var` only walked nested roots —
so `{utm.link}` never resolved in real trees. Now the literal dotted key
is tried first (nested dicts still walk; the kernel `store` action still
refuses dotted names). The v0.9.0 contract promise — capture the
publisher's URL with `{utm.link}` — actually holds now.

A conversation tree in one breath (watch, listen, answer, remember):

```json
[
 {"act": "mentions_check", "params": {}},
 {"act": "notify_send", "params": {"channel": "telegram",
         "title": "Brand radar", "text": "{mentions.text}"}},
 {"act": "wait_approval", "params": {"prompt": "Reply on X?", "via": "telegram"}},
 {"act": "x_comment", "params": {"target_id": "{tweet_id}", "text": "{text}"}},
 {"act": "discourse_leads", "params": {"topic_id": 42, "min_posts": 2}}
]
```

> **Tip:** comment etiquette is swarm discipline wearing a different
> hat: one reply per thread per day, a `wait_approval` node until the
> drafts earn trust, and `min_posts: 2` on the lead tracker so drive-bys
> don't pollute the funnel. The conversation guard (v0.8.0) protects
> your Discourse; on foreign platforms YOU are the guard.

## The onboarding pair (v0.9.3)

Two waves in one question — *how does a newcomer (or a buyer) get onto
GitHub / Telegram / Notion, and how does anyone turn a vague goal into
a real task?* The honest answer: plugins and prompts, one plugin each.

**`service-onboarder` — registration is human, verification is code.**
No plugin fills signup forms: captcha, 2FA and every provider's terms
forbid it, and none of them offers a "create account" API (this pack
ships nothing without one). The desk does what a tree CAN do:

- `onboard_checklist service="telegram-bot"` renders the official
  walkthrough — start URL, exact steps, the credential shape, where it
  is pasted in AIA, how it is checked. Mail it, chat it, print it.
- `onboard_verify service="github"` checks the pasted credential
  against the service's official whoami endpoint BEFORE the first
  publish: `api.github.com /user`, `/bot<token>/getMe`,
  `/api/v10/users/@me`, Notion `/v1/users`, OpenAI / Anthropic
  `/v1/models`, any allowlisted Mastodon instance. The token is
  scrubbed from every error and never lands in facts — the result
  names the ACCOUNT (`credential OK — @octocat`).

Eleven guides, seven of them with live verification; the four without
say the honest reason right in the checklist (a service-account JSON
is a per-request JWT; an SMTP app password is tested by a real
letter).

**`task-composer` — the prompt-plugin for complex tasks.** A plugin
does one deterministic thing; a complex task is a PLAN. The composer
ships the plan-making as a versioned prompt (`compose_guide` — the
house contract: tree schema, operator semantics, HITL before side
effects, draft first, no inline secrets) and enforces it in code:

- `compose_validate` reads the draft from `{llm_output}` (markdown
  fences and prose tolerated) and checks it against the FROZEN kernel
  tree contract — hallucinated action names, guards with executors
  inside, unknown conditions, depth/step overflow: all die here.
- The house rule in code: a plan with side-effect actions (`_post`,
  `_send`, `_grant`, ...) and NO `wait_approval` node is REFUSED
  (`require_hitl=warn` to downgrade). Silence never approves — and
  neither does an unprompted plan.
- `compose_submit` names the agent (params > config > first active
  aia-breed) and calls `ctx.tasks_submit`: a REAL kernel task with
  every kernel guard (full validator, daily caps, kill switch). The
  plan journal keeps who composed what — never the parameters.

The chat loop is a one-template habit:

```json
{"op": "THEN", "items": [
  {"act": "compose_guide", "params": {}},
  {"act": "generate_text", "params": {"prompt": "{composer_prompt}\n\nGOAL: {{text}}"}},
  {"act": "compose_validate", "params": {}},
  {"act": "wait_approval", "params": {"prompt": "Submit?\n{composer_tree_json}", "via": "telegram"}},
  {"act": "compose_submit", "params": {"name": "composed from chat"}}
]}
```

## The flight recorder (v0.9.2)

Testing a swarm means answering one question over and over: **what
actually happened?** Until v0.9.2 the answer lived in three places (the
event bell, the runs page, and whatever trees chose to write into
`tarelgo-logs`). Now it lives in ONE greppable JSONL stream: the
recorder (`tarelgo-logs` v1.2, free, default-on) subscribes to the
kernel event bus and captures EVERY kernel event — same file, same
rotation, same format as the explicit records:

| Captured | What the record shows |
|---|---|
| LLM calls | provider, tokens, duration; failures with the reason; blocks with the blocker's name |
| Tool/action calls | started / finished (with the result detail) / FAILED / blocked by a guard |
| HITL approvals | requested (via, prompt), granted, denied |
| NEURO chat | messages received/sent per agent |
| Plugin lifecycle | loaded, unloaded, FAILED with the reason |

Captured records are tagged `bus`, carry the event name in `ev` and a
capped payload in `data` (every field truncated to
`capture_max_chars`, default 400 — big prompts become stubs). The
`capture` config switches the scope: `all` (default — testing),
`errors` (quiet production), `off` (v1.1 behaviour). The `level` config
filters writing for explicit AND captured records alike.

New read-side actions make the stream useful DURING tests:

- `log_search` — substring + `hours` / `min_level` / `tag` / `agent` /
  `run_id` filters + up to 5 neighbouring records per hit: "the whole
  story of run 42" is one action away;
- `log_health` — the one-glance self-check (files and sizes, errors and
  warns in the last 24h, the last error record, bus counters): run it
  after a suspicious silence before you even open the panel;
- `log_export` — copy the selection into `export-<name>.jsonl` OUTSIDE
  the rotation, yours to download over SSH;
- `log_wipe` — archive everything into one chronological
  `archive-<ts>.jsonl`, then start clean (refuses without
  `confirm='yes'` — a wipe that answers politely to a stray call is a
  wipe that deletes evidence).

```json
{"op": "THEN", "items": [
  {"act": "log_search", "params": {"q": "failed", "hours": 24,
          "min_level": "warn", "context": 1}},
  {"act": "notify_send", "params": {"channel": "telegram",
          "text": "Failures of the day:\n{logs.hits.text}"}}
]}
```

> **Tip:** while testing keep `capture=all` and `level=debug` — every
> provider answer, every guard verdict and every refusal lands in the
> stream. For production flip to `capture=errors`, `level=info`: the
> rotation (5 MB x 3 files by default) keeps the disk bounded either
> way. The daily `log_digest` patrol tree (see the plugin's README)
> posts the same story to Discourse in human form.

## Data & maintenance

- SQLite at `data/aia.db` (WAL). Nightly backup to `data/backups/` (7 kept),
  manual backup from Settings, automatic pre-mass-delete backup.
- Retention: runs older than `AIA_RUNS_RETENTION_DAYS` (default 30) are
  pruned nightly; trash purges after `AIA_TRASH_DAYS` (default 7);
  expired `wait_approval` verdicts resolve as REJECT nightly.
- `audit_log` and `login_attempts` are never auto-pruned.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Installer refuses: port busy | another app owns it — `ss -ltnp \| grep 8000`, then re-run with `--port 9000` (the installer never kills anything) |
| Installer refuses: target not empty / system dir | pick a fresh path (`--path /opt/tarelgo-aia` is the default); the installer never deletes other people's files |
| Forgot the hidden panel path | `grep AIA_ADMIN_PATH /opt/tarelgo-aia/.env` |
| Service won't start | `journalctl -u tarelgo-aia -n 50` — a port conflict, a typo in `.env` or a failed pip are the usual three |
| Locked out after wrong passphrase tries | wait it out: 5 fails → 15 minutes, escalating — the block expires by itself, the panel answers 404 on the wrong path anyway |
| Lost the passphrase / TOTP device | re-run the first-run wizard: stop the service, `sqlite3 /opt/tarelgo-aia/data/aia.db "DELETE FROM kv WHERE key IN ('admin_hash','totp_enabled','totp_secret_enc')"`, start it, open the panel path — passphrase + TOTP are re-created; agents, connects, tasks and history are untouched |
| Health never came up after an update | `deploy-my.sh` already rolled back to the previous commit — inspect `journalctl -u tarelgo-aia -n 50`, fix, deploy again; the pre-deploy backup is in `backups/` |
| Disk filling up | `data/backups/` holds 7 nightly + 5 pre-deploy archives; runs auto-prune after `AIA_RUNS_RETENTION_DAYS` (30) and trash after `AIA_TRASH_DAYS` (7) |
| Want the panel reachable directly | keep the tunnel or nginx — but if you must: `AIA_HOST=0.0.0.0` in `.env` + `sudo ufw allow 8000/tcp` + TLS; the default stays private on purpose |

## Glossary

| Term | Meaning |
|---|---|
| The Pride | the agent family as a whole — intentional, not a herd |
| AIA | the master agent role (Prime); also the project name |
| AIKI | managed worker agent (one AIKI, many AIKI) — Hunter |
| NEURO | chat-created reasoning agent, tagged by world AI family — Advisor |
| Squad | (v0.8.0) a team label shared by several agents; pause/release the whole team without touching the kill switch |
| Connect | an external endpoint a AIKI holds (host/port/path/key) |
| Binding | the connect<->AIKI pair carrying the patrol day-plan |
| Patrol | the page where you see who walked, who missed, who failed — and the Squad control |
| Conversation guard | (v0.8.0) the pride cooldown: any agent backs off a topic the pride spoke in minutes ago |
| Plugin | a manifest-driven extension adding action types and hooks |
| MCP | Model Context Protocol — the open tool-plug standard the bridge speaks |
| Approval | a human verdict on a paused (HITL) run: approve / reject |
| waiting | run status: paused on `wait_approval`, resumes on a verdict |

NEURO family taxonomy: top-10 world AI model families by public leaderboards
(Artificial Analysis Intelligence Index, BenchLM frontier top-10,
BenchLeader), verified December 2026 — Anthropic, OpenAI, Google, Moonshot AI,
Alibaba, xAI, Tencent, DeepSeek, Zhipu, Mistral AI, plus `Other`.

## License

MIT — (c) 2026 TarelGo ecosystem. See [LICENSE](LICENSE).

**Powered by TarelGo** — [tarelgo.com](https://tarelgo.com)
