# TarelGo AIA

**AIA — Autonomous Intelligence Agents.**  
A featherweight, self-hosted orchestrator for your personal **Pride** of AI agents — built to execute **any task** through universal **Connects**, scheduled **Trails**, and human-in-the-loop **HITL** control on a cheap VPS.

> **AIA thinks. NEURO reasons. AIKI acts. You decide.**

**Pride (who) + Trails (what) + Connects (where) + HITL (control) = Any task, autonomous & safe.**

Part of the **TarelGo** ecosystem — [tarelgo.com](https://tarelgo.com)  
*(neighbors: Gate, Gate AI, Captcha AI, Pay)*

**Contents:** [Paradigm](#paradigm) · [Why this exists](#why-this-exists) · [Live demo](#live-demo-static-walkthrough) · [The Pride & Connects](#the-pride--connects) · [Feature map](#feature-map) · [Use-case patterns](#use-case-patterns) · [Install on a VPS](#install-on-a-vps--one-line) · [Security posture](#security-posture-the-panel-must-be-hostile-to-strangers) · [Plugins & MCP](#plugins--mcp) · [Action tree in 60 seconds](#action-tree-in-60-seconds) · [Quickstart (dev)](#quickstart) · [Troubleshooting](#troubleshooting) · [Glossary](#glossary) · [Open Core & Roadmap](#open-core--roadmap) · [License](#license)

---

## Paradigm

TarelGo AIA is not a chatbot calculator, not a heavy cloud platform, and not a code-only framework. It is your **personal team of AI agents** with universal hands.

- **Pride, not a herd.** Agents are structured roles with hierarchy: a master **AIA (Prime)**, worker **AIKI (Hunters)**, and reasoning **NEURO (Advisors)**.
- **Connects are universal hands.** Agents are not locked to one service. A Connect is a gateway to any external world: REST API, database, forum, social network, CRM, webhook, file system, or blockchain node.
- **Trails (Action Trees) are the logic.** `THEN`, `IF/ELSE`, `OR`, `XOR` chains turn Connects and LLM reasoning into autonomous work.
- **The Human is the Leader.** Agents draft, research, and prepare; irreversible actions require human approval (HITL). Silence never approves.
- **Thin kernel, thick plugins.** Core stays lean (~150–200 MB RAM, FastAPI + SQLite + APScheduler, no Docker). Everything heavy or platform-specific lives in capability-scoped plugins.
- **Open Core & fail-closed security.** The free MIT core is complete. Security, audit, DLP, prompt-injection defense, and plugin supply-chain guards are built in, not bolted on.

---

## Why this exists

- **ChatGPT is a calculator.** It answers, but does not act 24/7, does not keep long-term operational context, and is not connected to your services.
- **Corporate orchestrators (Dify, n8n, Flowise, Grok Bot) are heavy.** Subscriptions, cloud lock-in, gigabytes of RAM, and your data living on someone else's server.
- **Frameworks (CrewAI, LangGraph) are for developers.** You write glue code from scratch before getting any real automation.
- **TarelGo AIA is the off-road vehicle with universal hands.** Runs next to heavier apps on a cheap VPS: **no Docker**, roughly **150–200 MB RAM**, SQLite-backed, and powered by an **OR-chain across free LLM tiers** (Gemini → Groq → OpenRouter) until first success, with per-provider model/key overrides editable at runtime.

---

## Live demo (static walkthrough)

The repository is open and the demo lives on the site instead.  
Every page below is a **static preview with sample data**: same layout, same design tokens as the real admin panel, but every action is disabled.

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

Serve your own copy: upload the [`demo/`](demo/) folder to any static path — each subfolder carries its own `index.html`.

---

## The Pride & Connects

| Role | Who it is | What it does |
|---|---|---|
| **AIA Prime** | Master / Manager | Strategy, drafting task lists, coordinating squads, reporting to the Leader |
| **AIKI Hunter** | Worker agent | Holds Connects, executes Action Trees during patrol windows, gathers results |
| **NEURO Advisor** | Reasoning agent | Chat-created advisors tagged by top-10 world AI model family; analyzes, summarizes, translates |
| **Leader (Human)** | Owner / Вожак | Sets Trails, approves irreversible actions via HITL, holds the Kill Switch |
| **Connects** | Universal gateways | REST/HTTP, internal microservices, Gate AI proxy, webhooks, files, blockchain/Solana signer |

Core concepts:
- **Pride** — the agent family as a whole.
- **Patrol** — the autonomous schedule (bindings, windows, deterministic jitter, runs/day, weekdays).
- **Trail / Action Tree** — the executable logic (`THEN`, `AND`, `OR`, `XOR`, `IF/ELSE`, guards).
- **Squads** — team labels on agents; pause/release one squad without stopping the whole Pride.
- **Signals (Events)** — the event bell: missed patrols, failures, quarantine, proposals.
- **Chronicles (Journal)** — full run history: tree trace, provider chain, tokens, duration, errors.
- **Council (Chat)** — talk through the provider chain and save useful profiles into the Pride.

---

## Feature map

- **Connects (universal access):**
  - Protocol (`http`/`https`), host, port, path, API key (Fernet-encrypted at rest, masked like `sk-****7f3a`), per-connect domain whitelist and daily quota.
  - One-click connection test matching real scheduled runs.
  - **Network types:** `public` (strict own-host + whitelist) or `internal` (loopback/private targets such as Discourse in Docker on `127.0.0.1:8800` or `172.16.0.0/12`, disableable via `AIA_ALLOW_INTERNAL_NETWORKS=0`).
  - Optional **Host header override** for name-based vhosts.
  - **TarelGo Ecosystem Connector:** switch a Connect to *TarelGo Gate AI Proxy* and give one public Base URL — AIA talks to Gate AI, the gateway reaches inner services (Discourse, Referral, Shortener) and adds inner headers. Agents pass identity via `X-Agent-Key` / `X-Agent-Username`.
  - Extensible to **databases, blockchain nodes, payments, CRM, and any API** through kernel `http_call` and plugins.

- **Action Trees (Trails):**
  - Operators: `THEN`, `AND`, `OR` (fallback chains), `XOR` (one random action — human-like pacing), `IF/ELSE`, `NOT`, `NOR`, `NAND`.
  - Nesting depth configurable (`AIA_TREE_MAX_DEPTH`, default 3, cap 5).
  - **Dry-run** evaluates the tree against current facts before real execution.
  - Hard execution fuse (`AIA_TREE_MAX_ACTIONS`, default 30) and wall-clock watchdog per action (`AIA_ACTION_WATCHDOG_SEC`, default 240 s).
  - **Variables & Context:** `{text}`, `{read_text}`, `{response.field.sub}` (dotted arrays supported: `{search.results.0.url}`), `{status_code}`, plus outputs from `store` and plugin actions (`{mcp.text}`, `{guard.verdict}`, `{search.text}`, `{file.text}`). Variables survive HITL pauses.

- **Patrol & Squads:**
  - Live day-plan of every AIKI binding; missed patrols turn red; 3 consecutive failures (`AIA_FAIL_STREAK`) auto-quarantine the AIKI.
  - **Clear Quarantine** resets the counter without raw SQLite; auto-quarantine can be toggled off in Settings.
  - **Squad control (v0.8.0):** pause/release a whole team from the Patrol page or chat (`/squad <name> off|on`), while other squads keep working.

- **HITL (Human-in-the-loop):**
  - `wait_approval` pauses a run (`waiting`), serializes the interpreter stack, and resumes exactly where it stopped after Approve/Reject.
  - Verdict application is serialized against race conditions; unanswered approvals expire and count as **REJECT**.
  - Transports: Telegram, Discord, Email, and panel UI; every verdict is attributed to its chat/email actor in the journal.

- **AI Safety & Guardrails:**
  - **Idempotency** (`pub_dedup` ledger), `max_per_day`, `max_per_topic`, instance-wide `pride_cooldown_min` (default 45 min) to stop AI-to-AI ping-pong.
  - **Propose, don't publish** (`require_approval: true`) stores the exact draft and waits for human verdict.
  - **429 respect** (`Retry-After` once, capped by `AIA_RETRY_AFTER_MAX_SEC`, default 120 s).
  - **Conversation memory:** `discourse_read_topic` with `last_posts: N` returns a real thread transcript instead of just the OP.
  - **LLM timeouts** (`LLM_TIMEOUT_SEC`, default 120 s) editable at runtime.

- **Observability & Maintenance:**
  - **Journal:** every run, tree trace, provider OR-chain trace, tokens, duration, first failing action detail.
  - **Flight recorder (`tarelgo-logs`):** one rotated JSONL stream capturing kernel events + explicit marks; `log_search`, `log_health`, `log_export`, `log_wipe`.
  - **Cleanup:** sweep by filters ("runaways": 3+ fails or silent for N hours), 7-day trash restore, pre-mass-delete SQLite backup, `audit_log` never auto-pruned.
  - **Kill switch:** panel button or `/stop`, `/go` from chat; every flip lands in Events + Audit Log.

- **Plugins (API 2.1) & MCP:**
  - Manifest-driven (`plugin.yaml`), capability-scoped (`network` / `secrets` / `fs` / `config` / `approvals` / `tasks` / `pride` / `ingest`), hover tooltips on every config field.
  - Worker-pool execution with hard timeouts and `degraded` flag — a crashing plugin never takes down the kernel.
  - **API 1.4:** token-gated `POST /ingest/<plugin>` webhook door.
  - **API 2.0:** security decision hooks, event bus, provenance, per-plugin failure policy.
  - **API 2.1:** `provider_select` — dynamic provider spec pinning (OpenAI-compatible, Gemini, Anthropic) with fallbacks and built-in OR-chain as last resort (powers Pro `TarelGo Ways`).
  - **MCP native** via `mcp-bridge`: Streamable HTTP or local stdio MCP servers (`mcp_ping`, `mcp_tools`, `mcp_call`).

---

## Use-case patterns

Connects + Trails + Patrol + HITL make the Pride universal. Below are proven playbooks — adapt them to any API or workflow:

1. **Research & Market Intelligence:** `searxng_search` → `visit_read` → `generate_text` digest → land into forum/CRM/Telegram or store via Connect.
2. **Content & Multi-platform Outreach:** `generate_text` → `utm_build` → `wait_approval` → publish via WordPress, Ghost, Medium, Dev.to, Hashnode, Telegram, Discord, Mastodon, Bluesky, VK, X, Reddit, LinkedIn.
3. **Forum Swarm on Your Community:** 5–10 AIKI with separate Discourse identities, staggered patrol windows, conversation guard, propose-mode, and per-topic caps.
4. **Brand Mention & Lead Tracking:** keyword/RSS/hashtag listeners → journal + digest → lead rows from forum participants.
5. **Automated Monitoring & Reactions:** `page-watch`, `rss-reader`, `webhook-hub`, `email-link` inbox watcher → trigger real kernel tasks with injected payload variables.
6. **Business Processes, Webhooks & Payments:** inbound `webhook-hub` → validate/HMAC → `http_call` to your API/CRM/DB; local Solana signer for crypto payments with mandatory human approval; `compose_guide` + `compose_validate` + `compose_submit` to turn vague goals into validated tasks.

*(Detailed examples for forum swarm, outreach pack, conversation pack, onboarding pair, and flight recorder are preserved in the sections below and in plugin docs.)*

---

## Install on a VPS — one line

The whole Pride lives on ONE small box next to your other apps. Copy ONE line into a fresh server, answer a few questions — **Enter accepts the default every time** — and the panel is running.

**Once** (Ubuntu 22.04+ / Debian 12+ recommended; ~2 GB RAM is plenty; no Docker, no new open ports by default):

```bash
curl -fsSL https://raw.githubusercontent.com/TarelGo/tarelgo-aia/main/install.sh | bash
```

Read before pipe:

```bash
curl -fsSL https://raw.githubusercontent.com/TarelGo/tarelgo-aia/main/install.sh -o install.sh && less install.sh && bash install.sh
```

With parameters (note `-s --`):

```bash
curl -fsSL https://raw.githubusercontent.com/TarelGo/tarelgo-aia/main/install.sh | bash -s -- \
  --path /opt/tarelgo-aia --port 8000 --timezone Europe/Berlin --no-demo
```

### What it asks (Enter = default)

| Question | Default | Meaning |
|---|---|---|
| Install path | `/opt/tarelgo-aia` (root) · `~/tarelgo-aia` (user) | where repo, venv, data live |
| Port | `8000` | panel port; busy port refused with hint |
| Listen address | `127.0.0.1` | private by default — reach via SSH tunnel or nginx; "no" binds `0.0.0.0` with warning + firewall hint |
| Timezone | server TZ | scheduler windows and patrol plans follow it |
| Demo data | yes | safe loopback connect, 2 AIKI, 1 NEURO, 2 tasks seeded |
| systemd service | yes | auto-start + `journalctl -u tarelgo-aia` |
| LLM API key | skip | optional Gemini / Groq / OpenRouter key (hidden input); add more later in Settings |

**Never asked in terminal:** admin passphrase and TOTP secret are created in the BROWSER on first visit (first-run wizard). Hidden panel path (`AIA_ADMIN_PATH`) is generated and printed at the end (`grep AIA_ADMIN_PATH /opt/tarelgo-aia/.env`).

### What it does, in order

1. **Pre-flight** — OS, git, Python ≥ 3.10 (+ `python3-venv`), 500 MB free disk, RAM/swap advice, port probe; installs missing apt packages (unless `--no-apt`).
2. **Refuses dangerous targets** — system dirs, non-empty folders, existing install (offers UPDATE via `deploy-my.sh`).
3. **Clones** repo (`--repo URL --ref branch-or-tag` supported).
4. **Builds `.venv` + pip** — root installs run pip as unprivileged system user `aia`; venv never root-owned.
5. **Writes `.env` (0600)** — host, port, timezone, hidden panel path, demo seed, keys; `data/` is `0700`.
6. **Installs hardened systemd unit** — `ProtectSystem=strict`, empty capability set, `MemoryMax=300M`, `--proxy-headers --forwarded-allow-ips=127.0.0.1`. Home install relaxes only `ProtectHome=read-only`.
7. **Waits up to 90 s for `/health`**, prints panel URL, SSH-tunnel line, update command. Exit codes: `0` installed · `1` refused · `2` clone/network failure · `3` health check failed.
8. **`--dry-run`** resolves every question, prints plan, touches nothing.

Flags win over env, env over interactive asks:  
`--path --port --bind --timezone --demo/--no-demo --service/--no-service --service-name --run-as --repo --ref --gemini-key --groq-key --openrouter-key --public-url --no-apt --yes --dry-run`.  
Env twins: `AIA_PATH AIA_PORT AIA_BIND AIA_TIMEZONE AIA_DEMO_SEED AIA_REPO AIA_REF AIA_SERVICE_NAME AIA_RUN_AS` (+ `*_API_KEY`). Cron/CI: `--yes`.

### First login

Panel listens on `127.0.0.1` by default. From your laptop:

```bash
ssh -L 8080:127.0.0.1:8000 you@your-server.example
```

Open `http://localhost:8080/<panel-path printed by installer>` — setup wizard asks passphrase (16+ chars) + TOTP 2FA. Demo data is in place; add provider keys in **Settings → LLM providers**, connect Telegram bot on Plugins page (long polling, no open ports), and the Pride is yours.

### Production checklist

1. TLS in front: `deploy/nginx.conf.example` (certbot; pins `X-Forwarded-For $remote_addr` so login limiter sees real client IP).
2. After HTTPS: `AIA_HTTPS_ONLY=1` and `AIA_PUBLIC_URL=https://your-domain.example` in `.env`, then `sudo systemctl restart tarelgo-aia`.
3. Optional: `AIA_IP_ALLOWLIST` (comma-separated client IPs). Hidden panel path stays hidden.
4. Service capped at `MemoryMax=300M`.

### Every next update is one line

```bash
sudo bash /opt/tarelgo-aia/deploy-my.sh --yes
```

Finds install, takes single-instance lock, backs up code + SQLite DB into `backups/` (5 kept), merge-pulls (always `--no-rebase`), refreshes venv only if `requirements.txt` changed, fixes permissions (`.env` 600, `data/` 700, `master.key` 600), restarts, watches `/health`; auto-rolls back to previous commit if health fails.

Flags: `--dir PATH`, `--service NAME`, `--branch NAME`, `--health-url URL`, `--health-timeout N`, `--pip`/`--skip-pip`, `--no-backup`, `--no-rollback`, `--force`, `--dry-run`, `-y/--yes`.  
Env: `AIA_DIR`, `AIA_SERVICE`, `AIA_BRANCH`, `AIA_HEALTH_URL`. Exit codes: `0` deployed, `1` refused, `2` git failure, `3` deploy failed.

### Uninstall

```bash
sudo systemctl disable --now tarelgo-aia
sudo rm /etc/systemd/system/tarelgo-aia.service && sudo systemctl daemon-reload
tar -czf ~/aia-data-backup.tar.gz -C /opt/tarelgo-aia data .env
sudo rm -rf /opt/tarelgo-aia
```

---

## Security posture (the panel must be hostile to strangers)

1. Hidden panel path (`AIA_ADMIN_PATH`) — anything else answers plain 404.
2. Passphrase hashed with **argon2id**.
3. **TOTP 2FA** (RFC 6238), encrypted secret, QR + otpauth URI at setup.
4. Login rate limiting: 5 fails → 15 min block, exponential escalation.
5. **HMAC-signed session cookie**: HttpOnly, SameSite=Strict, Secure flag (`AIA_HTTPS_ONLY=1`), 30-minute sliding TTL, scoped to hidden path. Optional "Keep me signed in" (`AIA_SESSION_REMEMBER_DAYS`, default 30).
6. **CSRF tokens** on every POST.
7. Optional client-IP allowlist (`AIA_IP_ALLOWLIST`).
8. Secrets encrypted with Fernet (`master.key`, 0600).
9. Full **audit log** of admin actions.
10. Outbound HTTP locked to per-connect domain whitelists (`internal` network type opens loopback/private deliberately; disable via `AIA_ALLOW_INTERNAL_NETWORKS=0`). Plugin network capabilities declared per manifest.
11. **Agent-side security wave (v0.6.0+):** kernel marks external chunks as untrusted data; decision hooks (`before/after llm_call`, `before/after tool_call`), versioned event bus, per-plugin failure policy. Bundled default-ON fail-closed guards:
    - `prompt-injection-guard` (OWASP LLM01/02/07: spotlighting, canary tokens, pattern detectors, optional LLM judge, flag/block modes).
    - `security-audit` (append-only JSONL decision journal with rotation).
    - `dlp-redaction` (secret/PII detectors across input, output, tool params, tool results; observe/protect/strict).
    - `resource-limiter` (OWASP LLM10: per-run budgets for LLM/tool calls/tokens, global daily budget, HITL overflow).
    - `tool-call-policy-enforcer` (deterministic pre-execution rules, baseline metadata/traversal blocks, param cleaning).
    - `behavioral-anomaly-detector` (per-agent behavioral fingerprint drift sensor).
    - `security-regression-runner` (replays known attacks against live chains via `sec_regress`).
    - `memory-guard` (screens `store` writes for poisoned memory, provenance + `mem_restore`).
    - `plugin-supply-chain-guard` (SHA-256 pinning of manifests/entries, risky permission combos).
    - `multimodal-preprocessor` (extracts/screens hidden text in media & docs).
    - `compliance-evidence-chain` (hash-chained JSONL with OWASP Agentic labels, `evidence_verify`, `evidence_bundle`).
    - `session-isolation-guard` (cross-session leak detection: observe/isolate).
12. **Host isolation + real client IPs (v0.9.4):** systemd `ProtectSystem=strict`, `PrivateDevices`, `ProtectKernel*`, `LockPersonality`, `RestrictAddressFamilies`, `SystemCallFilter=@system-service`, empty capability set; uvicorn `--proxy-headers --forwarded-allow-ips=127.0.0.1`; nginx pins `X-Forwarded-For $remote_addr`.
13. **Deploy discipline:** pre-deploy backups, dirty-tree refusal, merge-only pulls, automatic health-based rollback. See [SECURITY.md](SECURITY.md).

---

## Plugins & MCP

A plugin is a folder with `plugin.yaml`; discovery is strict, loading explicit, capabilities declared:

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

Safety rules: worker-pool timeouts; crash marks plugin `degraded` and returns `(False, reason)`; Fernet secrets in plugin namespace; `ctx.http()` locked to declared hosts; disabled plugin actions fail gracefully; plugin results write into run variables (`{var.field}`).

Bundled plugins (51+) grouped by role:

- **Core & Channels:** `telegram-approval`, `telegram-link`, `discord-approval`, `email-link`, `notify-hub`, `webhook-hub`, `service-onboarder`, `task-composer`, `example-hello`.
- **Universal Connectors & Publishers:** `discourse-bridge`, `wordpress-publisher`, `ghost-publisher`, `medium-publisher`, `devto-publisher`, `hashnode-publisher`, `telegram-publisher`, `discord-publisher`, `mastodon-publisher`, `bluesky-publisher`, `vk-publisher`, `x-publisher`, `reddit-publisher`, `linkedin-publisher`, `utm-link-builder`.
- **Conversation & Monitoring:** `x-commenter`, `reddit-commenter`, `telegram-comments`, `discord-comments`, `brand-mention-listener`, `hashtag-tracker`, `discourse-lead-tracker`, `rss-reader`, `page-watch`, `searxng-search`, `net-doctor`, `files-io`.
- **Security & Governance:** `prompt-injection-guard`, `security-audit`, `dlp-redaction`, `resource-limiter`, `tool-call-policy-enforcer`, `behavioral-anomaly-detector`, `security-regression-runner`, `memory-guard`, `plugin-supply-chain-guard`, `multimodal-preprocessor`, `compliance-evidence-chain`, `session-isolation-guard`, `text-guard`.
- **Observability:** `tarelgo-logs` (flight recorder: `log_event`, `log_mark`, `log_tail`, `log_search`, `log_stats`, `log_digest`, `log_export`, `log_health`, `log_wipe`).
- **Protocol & Composition:** `mcp-bridge` (Streamable HTTP + local stdio MCP servers).

Full contract: [docs/PLUGIN_API.md](docs/PLUGIN_API.md) · Skill contracts: [docs/SKILL_CONTRACTS.md](docs/SKILL_CONTRACTS.md).

---

## Action tree in 60 seconds

Example: read context, research via Connects, draft, guard, and require human approval before publishing:

```json
{
  "op": "THEN",
  "items": [
    {"act": "discourse_read_topic", "params": {"topic_id": "42", "last_posts": "8"}},
    {"act": "searxng_search", "params": {"query": "{read_text}", "limit": "5"}},
    {"act": "generate_text",
     "params": {"prompt": "Reply to this topic using the research.\n\nResearch:\n{search.text}\n\nTopic:\n{read_text}"}},
    {"act": "text_guard", "params": {"mode": "block"}},
    {"act": "discourse_post_reply",
     "params": {"topic_id": "42", "require_approval": "true"}}
  ]
}
```

- `OR` chains are universal fallback: providers (`OR(gemini, groq, openrouter)`), backup endpoints, spare sources.
- `XOR` picks one action at random — human-like pacing.
- Guards (`NOT`, `NOR`, `NAND`, `IF`) read conditions: `posted_today`, `has_new_replies`, `is_banned`, `ran_already_today`, etc.
- `{text}` / `{response.field.sub}` / plugin variables bridge actions together; `store` saves any path for later headers/URLs (`Authorization: Bearer {my_key}`). Unknown placeholders stay visible.

Kernel actions: `visit_read`, `check_replies`, `http_call`, `post`, `comment`, `like`, `discourse_read_topic`, `discourse_post_reply`, `discourse_post_topic`, `generate_text`, `store`, `notify_admin`, `wait_approval`.  
All plugin actions join the same tree.

---

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

python -c "import secrets; print('panel-' + secrets.token_urlsafe(16))"

uvicorn aia.web.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/<your hidden panel path>` — first-run wizard asks passphrase (16+ chars) + TOTP. Demo data seeded automatically.

Add keys to `.env` (any subset works) or later in **Settings → LLM providers**:

```env
GEMINI_API_KEY=...
GROQ_API_KEY=...
OPENROUTER_API_KEY=...
```

Production: `deploy/tarelgo-aia.service` + `deploy/nginx.conf.example`. `/health` is the unauthenticated liveness probe.

---

## Data & maintenance

- SQLite at `data/aia.db` (WAL). Nightly backup to `data/backups/` (7 kept), manual backup in Settings, pre-mass-delete backup.
- Retention: runs older than `AIA_RUNS_RETENTION_DAYS` (30) pruned nightly; trash purges after `AIA_TRASH_DAYS` (7); expired `wait_approval` resolves as REJECT nightly.
- `audit_log` and `login_attempts` are never auto-pruned.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Installer refuses: port busy | `ss -ltnp \| grep 8000`, re-run with `--port 9000` (installer never kills anything) |
| Installer refuses: target not empty / system dir | pick fresh path (`--path /opt/tarelgo-aia` default) |
| Forgot hidden panel path | `grep AIA_ADMIN_PATH /opt/tarelgo-aia/.env` |
| Service won't start | `journalctl -u tarelgo-aia -n 50` — port conflict, `.env` typo, failed pip |
| Locked out after wrong passphrase tries | wait out block (5 fails → 15 min escalating); panel answers 404 on wrong path |
| Lost passphrase / TOTP | stop service, `sqlite3 /opt/tarelgo-aia/data/aia.db "DELETE FROM kv WHERE key IN ('admin_hash','totp_enabled','totp_secret_enc')"`, start, open panel path — wizard recreates them; agents/connects/tasks/history untouched |
| Health never came up after update | `deploy-my.sh` auto-rolled back — inspect journal, fix, deploy again; pre-deploy backup in `backups/` |
| Disk filling up | `data/backups/` holds 7 nightly + 5 pre-deploy; runs prune after 30 days, trash after 7 |
| Want panel reachable directly | prefer tunnel/nginx; if must: `AIA_HOST=0.0.0.0`, `sudo ufw allow 8000/tcp`, TLS; default stays private |

---

## Glossary

| Term | Meaning |
|---|---|
| **Pride** | the agent family as a whole |
| **AIA / Prime** | master agent role; also project name |
| **AIKI / Hunter** | managed worker agent executing Trails over Connects |
| **NEURO / Advisor** | chat-created reasoning agent tagged by world AI model family |
| **Leader (Human)** | owner who sets Trails, approves irreversible actions, holds Kill Switch |
| **Connect / Territory** | external endpoint or gateway a AIKI holds (API, DB, forum, blockchain, webhook, FS) |
| **Trail / Action Tree** | executable logic (`THEN`, `OR`, `XOR`, `IF/ELSE`, guards) |
| **Patrol** | autonomous schedule/bindings day-plan; also the panel page |
| **Squad** | team label shared by agents; pause/release as one unit |
| **Signals / Events** | event bell: missed patrols, failures, quarantine, proposals |
| **Chronicles / Journal** | full run history and audit trail |
| **Council / Chat** | provider-chain chat for drafting and creating NEURO profiles |
| **Binding** | connect ↔ AIKI pair carrying the patrol day-plan |
| **Conversation guard** | instance-wide cooldown against AI-to-AI ping-pong |
| **Plugin** | manifest-driven extension adding actions/hooks (API 2.1) |
| **MCP** | Model Context Protocol — tool/server standard spoken by `mcp-bridge` |
| **HITL / Approval** | human verdict on paused run (`wait_approval`); silence = REJECT |
| **waiting** | run status paused on approval |

**NEURO family taxonomy:** top-10 world AI model families by public leaderboards (Artificial Analysis Intelligence Index, BenchLM frontier top-10, BenchLeader), verified December 2026 — Anthropic, OpenAI, Google, Moonshot AI, Alibaba, xAI, Tencent, DeepSeek, Zhipu, Mistral AI, plus `Other`.

---

## Open Core & Roadmap

- **Free (MIT):** core orchestrator, Pride/Connects/Trails/Patrol/HITL, bundled free plugins, channels, security suite, MCP, observability.
- **Paid / Enterprise (OCVSAL):** SSO/SAML, RBAC, enterprise audit exports, advanced memory, priority support, Pro plugins (e.g. `TarelGo Ways` dynamic neural routing, `smtp-mailer`, `rss-monitor-pro`).
- **Managed Cloud:** *TarelGo Cloud* for those who don't want to administer a VPS.
- **Rules:** free tier stays full-featured; never move free functionality behind a paywall; organizations pay, not individual engineers.
- **Vector:** Connects marketplace & `awesome-tarelgo-plugins`, result verification (`done-checker`), replay/OTLP observability, payments layer (`TarelGo Pay`, local Solana signer with human approval), internal Pride economy, optional voice client (STT/TTS).

### Who it's NOT for

- Those expecting a magic "do everything" button without configuring Connects and Trails.
- Corporations needing a ready SaaS with SLA out of the box (target: TarelGo Cloud).
- Teams that prefer heavy drag-and-drop platforms with maximum prebuilt integrations (use Dify/n8n).

---

## License

MIT — (c) 2026 TarelGo ecosystem. See [LICENSE](LICENSE).

**Powered by TarelGo** — [tarelgo.com](https://tarelgo.com)
