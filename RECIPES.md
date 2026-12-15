# Connects Recipes

Five real-world recipes, each self-contained: what to configure in **Connects**, what Action Tree to paste into **Tasks**, and what to expect. Copy-paste friendly.

> For each recipe, replace `<your-...>` placeholders with your own values. Secrets go into the Connect's API key field (Fernet-encrypted at rest), never into the tree JSON.

---

## 1. Notion — append a row to a database

**What it does:** every night, the Pride summarizes the day's Journal and appends a row to your Notion database.

### Connect

- **Name:** `notion`
- **Protocol:** `https`
- **Host:** `api.notion.com`
- **Port:** `443`
- **Path:** `/v1/`
- **Network type:** `public`
- **API key:** your Notion integration token (`secret_...`)
- **Extra headers:** `Notion-Version: 2022-06-28`

> The integration must be shared with the target database (Notion → database → ⋯ → Connections → add integration).

### Trail

```json
{
  "op": "THEN",
  "items": [
    {"act": "log_search", "params": {"hours": 24, "min_level": "info"}},
    {"act": "generate_text", "params": {
        "prompt": "Summarize today's activity in 3 bullet points.\n\nLogs:\n{logs.text}"
    }},
    {"act": "http_call", "params": {
        "connect": "notion",
        "method": "POST",
        "path": "/v1/pages",
        "json": {
          "parent": {"database_id": "<your-database-id>"},
          "properties": {
            "Name": {"title": [{"text": {"content": "Daily digest — {date}"}}]},
            "Summary": {"rich_text": [{"text": {"content": "{text}"}}]}
          }
        },
        "require_approval": "true"
    }}
  ]
}
```

**Expect:** once a day, a Telegram approval prompt asks you to approve the row. On Approve, the row lands in Notion. On Reject or timeout, nothing is sent.

---

## 2. Google Sheets — send data via Apps Script webhook

**What it does:** appends a row to a Google Sheet without OAuth. Uses a small Apps Script Web App as the receiver.

### Setup (one time)

1. Open your Google Sheet → **Extensions → Apps Script**.
2. Paste:

```javascript
function doPost(e) {
  const sheet = SpreadsheetApp.getActiveSheet();
  const data = JSON.parse(e.postData.contents);
  sheet.appendRow(data.row);
  return ContentService.createTextOutput(JSON.stringify({ok: true}))
    .setMimeType(ContentService.MimeType.JSON);
}
```

3. **Deploy → New deployment → Web app**, execute as *Me*, access *Anyone*. Copy the Web App URL.

### Connect

- **Name:** `gscript`
- **Protocol:** `https`
- **Host:** `script.google.com`
- **Port:** `443`
- **Path:** `/macros/s/<your-deployment-id>/exec`
- **Network type:** `public`
- **API key:** leave empty

### Trail

```json
{
  "op": "THEN",
  "items": [
    {"act": "generate_text", "params": {"prompt": "Write a one-line status update about the Pride."}},
    {"act": "http_call", "params": {
        "connect": "gscript",
        "method": "POST",
        "json": {"row": ["{date}", "{text}"]}
    }}
  ]
}
```

**Expect:** the row appears in your sheet within a second or two. If the Apps Script returns an error, the Journal shows the exact response.

> For production, protect the Apps Script with a shared secret: add a `secret` field in the JSON body and check it in `doPost`.

---

## 3. Solana — check a wallet balance (public RPC, no key)

**What it does:** every hour, checks the SOL balance of a wallet and alerts you if it drops below a threshold.

### Connect

- **Name:** `solana-rpc`
- **Protocol:** `https`
- **Host:** `api.mainnet-beta.solana.com`
- **Port:** `443`
- **Path:** `/`
- **Network type:** `public`
- **API key:** leave empty (public RPC)

> The public RPC is rate-limited. For production, point at a paid provider (Helius, Triton, QuickNode) by changing the Host and adding your key.

### Trail

```json
{
  "op": "THEN",
  "items": [
    {"act": "http_call", "params": {
        "connect": "solana-rpc",
        "method": "POST",
        "json": {
          "jsonrpc": "2.0",
          "id": 1,
          "method": "getBalance",
          "params": ["<your-wallet-pubkey>"]
        }
    }},
    {"act": "store", "params": {"var": "lamports", "path": "response.result.value"}},
    {"act": "generate_text", "params": {
        "prompt": "The wallet balance is {lamports} lamports (1 SOL = 1,000,000,000 lamports). If the balance is below 0.05 SOL, write a one-sentence warning. Otherwise write exactly: 'OK'."
    }},
    {"act": "notify_send", "params": {
        "channel": "telegram",
        "title": "Solana wallet check",
        "text": "{text}"
    }}
  ]
}
```

**Expect:** a Telegram message every hour. When the balance drops below the threshold, the message becomes a warning.

> For payments *out* of the wallet, use the Pro local Solana signer plugin (see [OPEN_CORE.md](OPEN_CORE.md)). The Pride drafts, you approve, the signer sends — the key never leaves your server.

---

## 4. Page-watch — monitor a website for changes

**What it does:** every 30 minutes, checks a page; if the normalized text hash changes, sends you a digest of the change.

> Uses the free `page-watch` plugin (bundled).

### Setup

1. Enable **Plugins → page-watch**.
2. On the plugin page, add a page:
   - **URL:** `https://example.com/pricing`
   - **Interval:** `30` (minutes)
   - **Trigger task:** `page-diff` (create it in step 3)

### Trail (`page-diff`)

```json
{
  "op": "THEN",
  "items": [
    {"act": "generate_text", "params": {
        "prompt": "A watched page changed. Here is the new text:\n\n{page_text}\n\nSummarize what changed in 2–3 sentences."
    }},
    {"act": "notify_send", "params": {
        "channel": "telegram",
        "title": "Page changed: {page_url}",
        "text": "{text}"
    }}
  ]
}
```

**Expect:** the first check records a baseline (no alert). Every subsequent change fires a Telegram message with a summary.

---

## 5. Telegram channel — publish a post

**What it does:** generates a short post from the latest RSS item and publishes it to your Telegram channel.

### Setup

1. Create a bot (or reuse your existing one) and add it as an **admin** of your channel.
2. Enable **Plugins → telegram-publisher**.
3. On the plugin page, set:
   - **Channel:** `@yourchannel`
   - **Bot token:** `<your-bot-token>`

### Connect (optional — for the RSS source)

- **Name:** `my-feed`
- **Protocol:** `https`
- **Host:** `<your-feed-host>`
- **Port:** `443`
- **Path:** `<your-feed-path>`
- **Network type:** `public`
- **API key:** leave empty if public

> Alternatively, enable the bundled `rss-reader` plugin and point it at the same feed — it polls and triggers tasks with `{item_title}`, `{item_link}`, `{item_summary}` injected.

### Trail

```json
{
  "op": "THEN",
  "items": [
    {"act": "rss_poll", "params": {"feed": "my-feed", "fresh_only": true}},
    {"act": "generate_text", "params": {
        "prompt": "Write a short Telegram post (max 3 sentences) about this news item.\n\nTitle: {item_title}\nSummary: {item_summary}\nLink: {item_link}"
    }},
    {"act": "tg_post", "params": {
        "channel": "@yourchannel",
        "text": "{text}\n\n{item_link}"
    }}
  ]
}
```

**Expect:** every new RSS item becomes a Telegram post within a minute. Duplicates are suppressed by the plugin's own seen-store.

> Add `wait_approval` before `tg_post` if you want to review drafts on your phone before they go out.

---

## Notes on all recipes

- **Secrets never go into tree JSON.** Use the Connect's API key field or the plugin's secret field. The kernel scrubs secrets from every error and never writes them to facts or the event bell.
- **`require_approval: true`** on any action that writes to the outside world is the recommended default until you trust the drafts. Silence = REJECT.
- **Dry-run** on the Task page evaluates the tree against current facts before any real HTTP call. Use it while iterating.
- **Watchdog and execution fuse** protect against loops: `AIA_ACTION_WATCHDOG_SEC` (default 240 s) and `AIA_TREE_MAX_ACTIONS` (default 30).
- **Idempotency** applies to publishing actions: a looping tree cannot post the same text twice into the same target.

More scenarios: [PLAYBOOKS.md](PLAYBOOKS.md).