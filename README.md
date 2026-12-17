# CoAi DealPilot — Cortensor Hackathon #5

**From customer one-liner to quotable order.** A commerce inquiry agent that turns a messy WhatsApp-style customer message ("我要2包鸡肉鲜食送去Mont Kiara") into a structured, price-verified quote draft — with the LLM doing language understanding and tool orchestration, and deterministic code owning every price, stock, and payment decision.

Built on **OpenMinion 0.1.25** Python SDK for the Cortensor Hackathon #5.

## What it does

1. **Customer message** (natural language, mixed English/Chinese/Malay) →
2. **OpenMinion Agent** (real model) calls two read-only SDK tools:
   - `get_catalog` — reads actual SKU prices/stock from SQLite, never invents prices
   - `parse_customer_message` — deterministic slot extraction (SKU, qty, delivery area)
3. **Deterministic engine** (`dealpilot.py`) — quote calculation, two-phase stock reservation, state machine, follow-up queue
4. **Merchant approval** — human-in-the-loop action; the model has no tool to approve, reserve, or charge
5. **Synthetic payment callback** (HMAC-signed, idempotent) → inventory deduction → fulfillment

**Core safety property:** the model can read and ask, but cannot quote a price, reserve stock, approve an order, or claim a payment. Every money-touching path is deterministic code with fail-closed checks.

## Architecture

```
customer message ─► OpenMinion Agent (real LLM, tools: get_catalog, parse_customer_message)
                        │  structured slots
                        ▼
              dealpilot.py (deterministic core: pricing, stock, SQLite state machine)
                        │  DRAFT quote
                        ▼
        merchant_approve_and_reserve()  ◄── HUMAN approval, not model-accessible
                        ▼
        mock_payment_callback()  (synthetic gateway only, HMAC + idempotency)
                        ▼
        fulfill()  + follow-up queue (due_followups / complete_followup)
```

## Quickstart (Windows)

```powershell
python -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" -m pip install openminion==0.1.25
```

Run the full test suite (41 tests) and the synthetic end-to-end demo — no API key needed:

```powershell
& ".\.venv\Scripts\python.exe" -m unittest discover -s tests
& ".\.venv\Scripts\python.exe" demo_build02.py
```

### Real model run (requires provider)

Configure a provider (OpenAI / Anthropic / OpenRouter / Ollama / MiniMax):

```powershell
& ".\.venv\Scripts\python.exe" -m openminion setup --no-chat
```

Then run the probe, which writes an honest receipt to `evidence/openminion_probe.json`:

```powershell
& ".\.venv\Scripts\python.exe" agent_receipt.py
```

The probe gate only reports `REAL_SDK_TOOL_CALLS_OBSERVED` when **both** tools executed in an actual `Agent.run` with a non-empty model response. On any failure it writes an explicit `NOT_VERIFIED` receipt — no fake traces.

## Test coverage highlights

- Quote math and unsupported delivery area / qty / SKU rejection (`RuleError`)
- Quote does NOT reserve stock; only merchant approval does
- Oversell blocked at reserve; reservation expiry releases stock
- Payment requires RESERVED state + exact amount; wrong amount leaves inventory unchanged
- Payment event id replay is idempotent; event-id reuse with mismatched amount is rejected
- Paid orders cancel pending follow-ups; unpaid RESERVED orders surface in the due queue
- Fulfillment only from PAID state

## Demo scope and honest limits

- Catalog data is **synthetic** (CB-CHICKEN-400 @ MYR 18.90, CB-FISH-400 @ MYR 21.90) — not CaniBowl's real prices.
- `mock_payment_callback` is a **local synthetic gateway** for testing only. Not an internet-facing webhook, not a payment integration, never real money.
- No WhatsApp integration; customer messages come from CLI args and test fixtures.
- The `parse_customer_message` slots come from a deterministic demo parser, deliberately not an NLP model, so the demo is reproducible.

## SDK experience (0.1.25)

- `@tool(min_scope=..., idempotent=True)` + `forced_tools` made the two-tool workflow deterministic to reproduce.
- `Agent.run(..., timeout_seconds=)` + `TurnTimeoutError`/`ProviderError` give clean failure separation in receipts.
- Setup is interactive by default; `setup --no-chat --provider ...` works non-interactively once a credential env var is set.
- Windows note: with `sqlite3.connect` used via `with`, connections are not closed (the context manager is transaction-scoped only), which keeps file handles open and breaks temp-dir cleanup on Windows. Close explicitly.

## Status

| Check | Status |
|---|---|
| Local deterministic engine + tests | 41/41 PASS |
| Synthetic E2E (quote → reserve → pay → fulfill) | PASS |
| OpenMinion 0.1.25 SDK import | PASS |
| Real provider tool-call receipt | see `evidence/openminion_probe.json` |
| Real WhatsApp / real payments / production | Explicitly out of scope |

## License / attribution

Hackathon project by Team CoAi (freshcanibowl). Apache-2.0 for derived OpenMinion SDK usage examples.
