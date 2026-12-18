# compliance-evidence-chain — the regulator-grade journal

Where `security-audit` records incidents, this plugin records **all of it**:
every tool call and every LLM call lands in an append-only, **hash-chained**
JSONL journal inside the plugin's fs jail. Each line is
`{ts, seq, kind, data, prev_hash, hash}` with `hash = SHA-256(prev_hash + body)`
— any later edit or deletion breaks the chain, and `evidence_verify` names the
exact line where it broke.

![compliance-evidence-chain — plugin card in the admin panel](../../docs/screenshots/plugins/compliance-evidence-chain.png)

| Action | What it does |
|---|---|
| `evidence_verify` | Re-walk the whole chain in-process; report the first broken line, or a clean head |
| `evidence_bundle` | Export a slice (chain head + lines) as an offline-verifiable bundle |

## How it records

- Hooks: `before_tool_call`, `after_tool_call`, `before_llm_call`,
  `after_llm_call` — observation of everything, blocking nothing.
- `hash = SHA-256(prev_hash + body)` — the chain continues across size
  rotations via the carried `prev_hash`.
- Optional **OWASP Agentic Top 10** slot per entry (LLM01 injection traffic,
  LLM02 output handling, LLM05 improper tool use, LLM07 prompt leakage,
  LLM10 consumption).

## Permissions

| Permission | Value |
|---|---|
| `network` / `secrets` / `ingest` | none |
| `fs` | yes — size-rotated hash-chained journal in the plugin jail |
| hooks | 4 (all observing), `on_failure: fail-open` — evidence must never block real traffic |

## Config (Plugins page)

- **max_mb** — journal rotation size in MB, 1–50 (default `20`).
- **keep_rotations** — how many rotated journal files stay (default `5`).
- **owasp_map** — `1` tags each entry with its coarse OWASP slot (default `1`).

Ships **default on** (Wave S4 security finale). The point is provability:
hand an auditor the bundle, they re-walk the chain offline, any tampering
names itself.
