# Cortensor Hackathon #5 — Submission Materials (CoAi DealPilot)

Official checklist verified from https://dorahacks.io/hackathon/2418/detail on 2026-12-17 (MYT).
**Deadline: 2026-12-19 15:59 (UTC+8) — 2 days left at time of writing.**

## Submission PR contents (per official checklist)

Public repo: https://github.com/freshcanibowl/coai-dealpilot

1. ✅ Public source repository + README with setup and run instructions
2. ⬇️ OpenMinion SDK workflow explanation (below)
3. ⬇️ Working example + 1–5 min demo video (to record after provider gate passes)
4. ⬇️ Building Blocks Tested note (below)
5. ⬇️ What We Learned note (below)

---

## OpenMinion SDK workflow (explanation for PR)

CoAi DealPilot is a commerce inquiry agent: a customer sends one natural-language
message (mixed English/Chinese/Malay, e.g. "我要2包鸡肉鲜食送去Mont Kiara"), and the
system produces a price-verified quote draft. The OpenMinion SDK owns the agent loop;
deterministic Python owns every price/stock/payment decision.

Flow (`agent_receipt.py`, `openminion_agent.py`):

1. `Agent(instructions=..., tools=[get_catalog, parse_customer_message], forced_tools=[...], session_id=...)` — two `@tool(min_scope="READ_ONLY", idempotent=True)` decorated typed functions are exposed for that run only.
2. `agent.run(message, timeout_seconds=90)` — the real model must call both tools before answering; the receipt gate fails closed (`NOT_VERIFIED`) if either tool is missing from the trace.
3. Tool results feed a deterministic engine (`dealpilot.py`): quote math, two-phase stock reservation, SQLite state machine (DRAFT → RESERVED → PAID → FULFILLED), HMAC-verified idempotent synthetic payment callback, follow-up queue.
4. Merchant approval is a human-only application action — the model has no tool to approve, reserve, charge, or claim payment.

## Building Blocks Tested

| OpenMinion building block | How used | What worked | What didn't |
|---|---|---|---|
| `Agent` + Python SDK entry point | Single agent, one useful repeatable workflow | Constructor accepts instructions/tools/forced_tools/session_id cleanly | — |
| Tools (`@tool` decorator) | Two read-only typed tools with risk metadata | Decorating and passing `tools=` is zero-ceremony; `min_scope`/`idempotent` preserved | — |
| Forced tool execution | `forced_tools=['get_catalog','parse_customer_message']` | Makes the demo reproducible across runs | — |
| Run results / sessions | `AgentRunResult` text + session id captured into evidence receipt | Receipt JSON records session id and response text | `usage`/`metadata` fields were `NOT_EXPOSED` in our result object |
| Provider config | `openminion setup --no-chat --provider <preset>` | Presets listed cleanly via `--list-providers --json` | Setup is interactive-first; credential env var names only discoverable through the JSON listing |
| Diagnostics | `openminion doctor`, `config show` | Fail fast without config | Error doesn't list all config search paths tried; cost us a debugging round-trip |
| `ProviderError` / `TurnTimeoutError` | Receipt distinguishes provider failure from deadline | Imports fine; fail-closed handling in probe | Real-model behavior pending first configured run |

Version pinned and tested: **openminion 0.1.25**, Python 3.14.6, Windows 10 x64.
Portal: not used (no access). Gemma4: not used.

## What We Learned (actionable product feedback)

1. **`openminion.__version__` is not exposed.** Programs can't self-report the SDK version for audit receipts. Suggest adding `__version__` to the package root.
2. **`doctor`/`config show` should report every config search path checked.** The "config file not found" error names only the cwd-relative `.openminion/agents.json`; participants waste a round-trip discovering there is no global fallback.
3. **Non-interactive setup deserves first-class docs.** `setup --no-chat --provider X` works, but you must find the credential env var name (`OPENAI_API_KEY`, `OPENROUTER_API_KEY`, ...) via `--list-providers --json`. A table in the quickstart would remove the biggest hackathon friction.
4. **Fail-closed receipts are a good pattern that the SDK makes easy.** Our probe refuses to report success unless both tools executed inside a real `Agent.run` — this matched the SDK's own philosophy (ProviderError surfaces instead of fake answers). Keep and document this as a recommended integration pattern.
5. **Windows note for SDK maintainers:** `with sqlite3.connect(...)` does not close the connection (it's a transaction scope only). If OpenMinion's SQLite-backed session/task storage uses this idiom, file handles stay open on Windows and temp-dir cleanup fails. Close explicitly in `finally`.

## Demo video script (1–5 min, to record)

1. (0:00–0:30) Problem: small merchants lose customers to slow quote replies; show the messy customer message.
2. (0:30–1:30) Run `python agent_receipt.py` live: real model call, both SDK tools executing, receipt JSON printing `REAL_SDK_TOOL_CALLS_OBSERVED` with latencies.
3. (1:30–2:30) Show the deterministic gate: `demo_build02.py` — quote → merchant approval (human action) → synthetic payment → stock deduction → follow-up queue. Point at the code where the model has no payment tool.
4. (2:30–3:30) Tests: `41/41 PASS` unittest run, including oversell/replay/wrong-amount rejections.
5. (3:30–4:00) Recap safety property + SDK feedback highlights.

## Submission steps remaining

- [ ] Configure provider (user API key) → run `agent_receipt.py` → commit real receipt
- [ ] Update `docs/SDK_FEEDBACK.md` with real latency/reliability numbers
- [x] Demo video recorded and uploaded: https://youtu.be/-JPQqAurP0U (YouTube, public, channel @CorwinLim)
- [ ] Watch for the Hackathon #5 submission repository URL (official says "will be added before kickoff" — check Cortensor Discord #hackathon announcements)
- [ ] Submit PR linking repo + video + this document
- [x] Submitted on DoraHacks: https://dorahacks.io/build/55192 — status "Under Review" (verified 2026-12-18). Build name + description + tags + video + GitHub repo all present.

## Account status

- Registered on DoraHacks (corwinlim@gmail.com session observed in-browser, "Unregister" visible = registration active).
- GitHub repo published under `freshcanibowl`.
