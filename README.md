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

The repository is private for now — the demo lives on the site instead.  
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
