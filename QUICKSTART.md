# Quick Start — from zero to your first useful agent in 15 minutes

## ⚡ Install in one line

The whole Pride lives on ONE small box next to your other apps. Copy ONE line into a fresh VPS (Ubuntu 22.04+ / Debian 12+ recommended, ~2 GB RAM, no Docker, no new open ports):

```bash
curl -fsSL https://raw.githubusercontent.com/TarelGo/tarelgo-aia/main/install.sh | bash
```

Press **Enter** at every question to accept the default. When it finishes, the installer prints:

- the panel URL (something like `http://127.0.0.1:8000/panel-xxxxxxxx`),
- the SSH-tunnel line,
- the update command.

Read before pipe (recommended):

```bash
curl -fsSL https://raw.githubusercontent.com/TarelGo/tarelgo-aia/main/install.sh -o install.sh && less install.sh && bash install.sh
```

With parameters (note `-s --`):

```bash
curl -fsSL https://raw.githubusercontent.com/TarelGo/tarelgo-aia/main/install.sh | bash -s -- \
  --path /opt/tarelgo-aia --port 8000 --timezone Europe/Berlin --no-demo
```

Full flags, env twins, exit codes, uninstall, production checklist, and troubleshooting: see the **Install on a VPS — one line** section in the main [README.md](README.md).

> **What it does, briefly:** pre-flight checks → refuses dangerous targets → clones the repo → builds `.venv` → writes `.env` (0600) → installs the hardened systemd unit (`MemoryMax=300M`) → waits up to 90 s for `/health` → prints the panel URL + SSH-tunnel line + update command.

---

This guide assumes you have:
- a small VPS (Ubuntu 22.04+ or Debian 12+ recommended, ~2 GB RAM is plenty),
- SSH access to it,
- a Telegram account.

You will end up with an AIKI agent that checks a public API every hour and pings you in Telegram when a price crosses a threshold. No Docker, no nginx, no external SaaS.

---

## Step 0 — Connect to your panel (≈ 1 minute)

The panel listens on `127.0.0.1:8000` by default — nothing is exposed. From **your laptop** (not the server) open an SSH tunnel:

```bash
ssh -L 8080:127.0.0.1:8000 you@your-server.example
```

Keep that terminal open. Open the panel URL printed by the installer in your browser, replacing `8000` with `8080`:

```
http://localhost:8080/panel-xxxxxxxx
```

Lost the path? On the server:

```bash
grep AIA_ADMIN_PATH /opt/tarelgo-aia/.env
```

---

## Step 1 — First-run wizard (≈ 1 minute)

The first time you open the panel, the wizard asks for:

1. a **passphrase** (16+ characters),
2. **TOTP 2FA** — scan the QR with any authenticator app (Google Authenticator, 1Password, Aegis, etc.).

That's it. Demo data is already in place — you'll see 2 AIKI, 1 NEURO, and 2 tasks. You can delete them later; for now, leave them alone.

---

## Step 2 — Add a Telegram bot (≈ 2 minutes)

1. In Telegram, open **@BotFather**, send `/newbot`, pick a name and username. Copy the token.
2. In the AIA panel, go to **Plugins → telegram-link** and paste the token.
3. Press **Enable**, then send `/start` to your bot in Telegram.
4. The plugin captures your `chat_id` automatically and shows it on the plugin page.

Now the panel can talk to you on Telegram, and you can approve/reject actions from your phone.

---

## Step 3 — Create a Connect (≈ 2 minutes)

For this example we'll monitor a public cryptocurrency price. We'll use CoinGecko's free API — no key needed.

1. Go to **Connects → New**.
2. Fill in:
   - **Name:** `coingecko`
   - **Protocol:** `https`
   - **Host:** `api.coingecko.com`
   - **Port:** `443`
   - **Path:** `/api/v3/simple/price`
   - **Network type:** `public`
   - **API key:** leave empty
3. Save and press **Test connection**. You should see a 200 OK with a JSON body.

---

## Step 4 — Create an AIKI agent (≈ 2 minutes)

1. Go to **Pride → New AIKI**.
2. Fill in:
   - **Name:** `price-watcher`
   - **Squad:** `monitoring`
   - **Daily limit:** `24` (one run per hour max)
3. Save.

---

## Step 5 — Create a Trail (Action Tree) (≈ 3 minutes)

Go to **Tasks → New Task**, name it `btc-price-alert`, and paste this tree:

```json
{
  "op": "THEN",
  "items": [
    {"act": "http_call", "params": {
        "connect": "coingecko",
        "method": "GET",
        "path": "/api/v3/simple/price",
        "query": "ids=bitcoin&vs_currencies=usd"
    }},
    {"act": "generate_text", "params": {
        "prompt": "The current BTC price is {response.bitcoin.usd} USD. If it is above 100000, write one short sentence: 'BTC is above 100k'. Otherwise write exactly: 'NO_ALERT'."
    }},
    {"act": "notify_send", "params": {
        "channel": "telegram",
        "title": "BTC alert",
        "text": "{text}"
    }}
  ]
}
```

What this does:

1. `http_call` hits CoinGecko, response lands in `{response}`.
2. `generate_text` reads `{response.bitcoin.usd}` and produces either an alert or `NO_ALERT`.
3. `notify_send` sends the result to your Telegram.

> For a real alert you'd add an `IF` guard to skip `notify_send` when `{text}` equals `NO_ALERT`. Left as an exercise — see **Action Trees** in the main README.

---

## Step 6 — Bind and arm the patrol (≈ 1 minute)

1. Open the AIKI card (`price-watcher`).
2. Under **Bindings**, add:
   - **Connect:** `coingecko`
   - **Task:** `btc-price-alert`
   - **Window:** `00:00–23:59`
   - **Runs per day:** `24`
3. Save. The Patrol page now shows the binding scheduled.

---

## Step 7 — Test it

On the Task page, press **Run now**. Watch the Journal:

- every action is logged,
- tokens and durations are shown,
- the first failing action's detail is shown if anything goes wrong.

If all is well, you'll get a Telegram message within a few seconds.

---

## What you just built

- A **Connect** to an external API (`coingecko`).
- An **AIKI** worker (`price-watcher`) with a daily quota.
- A **Trail** (`btc-price-alert`) that fetches, reasons, and notifies.
- A **Binding** that runs it 24 times a day on a schedule.

Scale it up: add more Connects (Notion, Google Sheets, Solana RPC, your CRM), more AIKI (each with its own squad and window), and more Trails. The formula is the same every time:

**Pride + Trails + Connects + HITL = any task.**

---

## Next steps

- [RECIPES.md](RECIPES.md) — 5 ready-made Connects recipes (Notion, Google Sheets, Solana, page-watch, Telegram channel).
- [PLAYBOOKS.md](PLAYBOOKS.md) — bigger scenarios (forum swarm, outreach pack, conversation pack).
- Main [README.md](README.md) — production checklist, security posture, troubleshooting.

---

## Clean up the demo data (optional)

If you want to start fresh:

1. **Pride** → delete the 2 demo AIKI and 1 NEURO.
2. **Connects** → delete the loopback demo connect.
3. **Tasks** → delete the 2 demo tasks.
4. **Patrol** → confirm the bindings are gone.

Nothing breaks — the panel stays up, and you can create your own from scratch.