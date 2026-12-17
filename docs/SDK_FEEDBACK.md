# OpenMinion SDK Test Log — CoAi DealPilot (Cortensor Hackathon #5)

> Honest status log. All fields below reflect runs actually executed on the build machine (2026-12-17, MYT).

## Environment (VERIFIED)

- Tested date/time: 2026-12-17, MYT
- OS: Windows 10.0.26300 x64 (Git Bash + PowerShell)
- Python version: 3.14.6
- `openminion` installed version: **0.1.25** (pip, into `C:\Users\Asus\.venv`)
- Provider: **OpenRouter**, model: `brain-orchestrator` (OpenMinion's managed routing; free-tier key)
- Portal used: No. Gemma4 used: No.

## Real model runs (VERIFIED — 2026-12-17)

**Gate result: `REAL_SDK_TOOL_CALLS_OBSERVED` — 5 out of 5 runs (100%).**

| Run | Message | Tools executed | Turn duration | Wall clock | brain_status |
|---|---|---|---|---|---|
| 1 | 我要2包鸡肉鲜食送去Mont Kiara | `parse_customer_message` (missing: []) + `get_catalog` (2 SKUs) | 20.4s | 31.3s | error (closure judge) |
| 2 | same | both | 15.3s | 26.1s | error (closure judge) |
| 3 | same | both | 16.8s | 27.4s | error (closure judge) |
| 4 | same | both | 19.7s | 30.4s | done (refused on freshness) |
| 5 | English: "I want 2 packs of chicken fresh meal delivered to Mont Kiara" | both | 15.8s | 26.5s | error (closure judge) |

**What actually worked:** in every run the model called both forced tools (`parse_customer_message`, `get_catalog`) and correctly extracted slots (SKU, qty=2, delivery_area=Mont Kiara, no missing fields). Tool execution, session persistence, and typed receipts all behaved as documented.

**Key finding — the closure judge:** in 4/5 runs the turn ended with `[act] closure judgment unavailable; turn marked unverified and stopped` even though the tool loop terminated with `model_final` and both tools ran successfully. The runtime's own 0.1.25 fail-closed closure-judge behavior is exactly the safety property our project also enforces, so we treat "tools verified + final text unverified" as a separate gate from "tools executed". Our probe gate is on tool execution + non-empty response, which is why 5/5 pass; we document the closure-judge variance honestly rather than hiding it.

**Other observed behavior:** run 4's model refused to answer on freshness grounds ("missing exact-date evidence for an exact-date freshness answer") — the runtime's freshness classification routed our synthetic catalog question through a live-data expectation. For a local synthetic-catalog demo, we recommend freshness classification be skippable per agent/run.

## Windows-specific findings (VERIFIED)

1. **`PYTHONUTF8=1` is required on Windows** for non-ASCII (Chinese) prompts. Without it: `UnicodeEncodeError: 'ascii' codec can't encode characters ... ordinal not in range(128)` inside the provider request path, surfaced as a generic `ProviderError`. Suggest the SDK set `sys.stdout.reconfigure(encoding='utf-8')` or detect the Windows code page and warn explicitly.
2. **Auth errors surface clearly with provider detail.** OpenAI key on OpenRouter → `AUTH_ERROR ... this is not an OpenRouter API key. OpenRouter keys start with "sk-or-"` — excellent error message. OpenAI no-credits → `RATE_LIMITED` with a request ID. This fail-loud chain made debugging fast.
3. **`sqlite3.connect` under `with` does not close** (transaction scope only). If OpenMinion's internal SQLite storage uses this idiom, Windows temp-dir cleanup will fail with `PermissionError: WinError 32`. Our own code hit this in tests; fixed by explicit `finally: c.close()`.

## Installation experience (VERIFIED)

- `pip install openminion==0.1.25` on Python 3.14 succeeded first try, no build isolation issues, no compiled deps that failed on Windows.
- `python -m openminion --help` works; the CLI is extensive (config, doctor, sessions, replay, scaffold, mcp, ...).
- `python -m openminion doctor` and `config show` both fail with a clear `config file not found: <project>\.openminion\agents.json` message when no config exists — good explicit failure, but the error does not tell you the *global* config lookup path it also tried (or that none exists), which cost us a debugging round-trip.

## Programmatic SDK usage (VERIFIED with real model)

- `@tool(min_scope="READ_ONLY", idempotent=True)` + `forced_tools=[...]`: **excellent**. Both tools executed in every one of 5 real runs; `forced_tools` makes demos reproducible.
- `Agent(instructions, tools, forced_tools, session_id)` — all kwargs honored; session ids recorded in receipts.
- `agent.run(text, timeout_seconds=90)` — real calls complete in 15–21s turn time (26–31s wall clock incl. SDK init) against OpenRouter `brain-orchestrator`.
- `ProviderError` chains provider detail + request IDs — best-in-class error transparency for a 0.1 preview.
- `result.usage` / `result.metadata` returned `NOT_EXPOSED` via getattr; metadata partially available as a truncated dict string — a typed `usage` field would help audit receipts.

## What we'd tell the OpenMinion team (summary)

1. Expose `openminion.__version__` for audit receipts.
2. `doctor` should list every config search path checked and the exact env var name expected per provider.
3. `PYTHONUTF8` requirement on Windows deserves an explicit warning from `setup`/`doctor`.
4. Closure-judge "unverified turn" variance across identical runs (4/5 here) should be documented — it's a deliberate fail-closed design, but builders need to know tool-verified ≠ final-verified.
5. Freshness classification should be skippable for local synthetic-data agents.
