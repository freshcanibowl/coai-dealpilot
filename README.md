# CoAi DealPilot — Build 03 | Windows OpenMinion Verification Gate

**Current status (2026-12-17):** Synthetic commerce code tests PASS. Windows OpenMinion import, configured model call, and actual SDK tool execution on the user's machine **NOT YET VERIFIED**. No live WhatsApp, merchant inventory, payment or public deployment.

## What changed from Build 02

- Added `run_build03_windows.ps1`: automatically finds the project's `.venv` or the user's previously installed `$HOME\.venv`; does not require recreating the environment.
- Distinguishes SDK import, Python dependencies, unit tests, synthetic demo and opt-in real model call.
- Uses the existing **read-only** `agent_receipt.py`. Real model invocation is **opt-in** via `-RunAgent`; never fakes API calls.
- Added preflight safety tests. Did not alter deterministic commerce/payment code.

## Run on Windows — copy and paste

1. Unzip. Open PowerShell in the folder containing `run_build03_windows.ps1`.
2. Execute:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_build03_windows.ps1 -RunDemo
```

If `DEALPILOT_DEPS_MISSING` appears, install in the *detected* interpreter, for example:

```powershell
& "$HOME\.venv\Scripts\python.exe" -m pip install -r requirements.txt
```

If `OPENMINION_IMPORT_FAILED` appears, verify where the package was installed:

```powershell
& "$HOME\.venv\Scripts\python.exe" -m pip show openminion
```

3. With a real provider configured (never paste keys into chat), opt in to an actual model turn:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_build03_windows.ps1 -RunAgent
```

Output goes to `evidence/build03_openminion_probe_local.json`. Share only after checking the receipt contains no personal information or credentials. The tool receipt demonstrates SDK tool execution, **not** the legitimacy of payment or independent confirmation of the provider identity.

For configuration, inspect `& "$HOME\.venv\Scripts\python.exe" -m openminion --help`, then use `-m openminion setup --no-chat` when needed. Do **not** publish `agents.json`, environment secrets or provider credentials.

## Test / demo scope

- Synthetic products: CB-CHICKEN-400 (MYR 18.90) and CB-FISH-400 (MYR 21.90). These are invented demo prices, not CaniBowl's current prices.
- Demo subtotal, delivery fees, reservation, HMAC-signed **synthetic** payment events, duplicate-event handling and follow-up queue are implemented from Build 02.
- Real provider **not tested here**. No production use or real customer messages.

## Cortensor submission gating

1. Provider configured, real model turn captured, both `get_catalog` and `parse_customer_message` invoked by SDK, plus independently verified provider logs.
2. Publish only source without secrets, real customer records, or local SQLite data.
3. Record 1–5 minute video demonstrating one genuine model tool call and a separate clearly labeled synthetic order workflow.
4. Include SDK version, provider, latency, limitations, prior-work disclosure, and reproduce commands.
5. Obtain DoraHacks **actual submitted receipt**. A local ZIP is not a competition submission.

**Deadline cross-check:** Organizers' public updates say 2026-12-18 23:59 UTC-8, equivalent to **2026-12-19 15:59 MYT**. Verify the DoraHacks project submission page before final action.

## Continue Rationale / Stop Criteria

**Continue:** local deterministic logic is stable, OpenMinion installed on Windows earlier, minimal tool run can be demonstrated without payment integration.

**STOP/NO-GO:** missing real model/tool evidence; falsely claiming simulated payments as real; leaking customer/merchant secrets; user making production payment or sending messages without authentication and consent.
