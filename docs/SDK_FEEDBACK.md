# OpenMinion SDK Test Log — CoAi DealPilot (Cortensor Hackathon #5)

> Honest status log. Fields marked **VERIFIED** were actually executed on the build machine.
> Fields marked **PENDING** require a configured model provider and will be filled after the first successful real-model run. Nothing here is extrapolated.

## Environment (VERIFIED)

- Tested date/time: 2026-12-17, MYT
- OS: Windows 10.0.26300 x64 (Git Bash + PowerShell)
- Python version: 3.14.6
- `openminion` installed version: **0.1.25** (pip, into `C:\Users\Asus\.venv`)
- Installed dependency set resolved cleanly: SQLAlchemy 2.1.10, aiosqlite 0.22.1, alembic 1.18.4, pydantic 2.14.4, typer 0.29.3, rich 15.0.0, sophiagraph 0.0.12, graphfakos 0.0.14, etc.
- Provider and model: **PENDING** (no provider configured at time of writing; OpenRouter/OpenAI/Anthropic presets confirmed via `setup --list-providers --json`)
- Portal used: No. Gemma4 used: No.

## Installation experience (VERIFIED)

- `pip install openminion==0.1.25` on Python 3.14 succeeded first try, no build isolation issues, no compiled deps that failed on Windows.
- `python -m openminion --help` works; the CLI is extensive (config, doctor, sessions, replay, scaffold, mcp, ...).
- `python -m openminion doctor` and `config show` both fail with a clear `config file not found: <project>\.openminion\agents.json` message when no config exists — good explicit failure, but the error does not tell you the *global* config lookup path it also tried (or that none exists), which cost us a debugging round-trip.

## Programmatic SDK usage (VERIFIED imports; runtime PENDING)

- `from openminion import Agent, tool` imports fine on 0.1.25.
- `@tool(min_scope="READ_ONLY", idempotent=True)` decorator accepted our two typed tools (`get_catalog`, `parse_customer_message`) without any registration ceremony — this is the smoothest part of the SDK.
- `Agent(instructions=..., tools=[...], forced_tools=[...], session_id=...)` constructor accepted all documented kwargs.
- `agent.run(text, timeout_seconds=90)` — **PENDING real model call**. Our probe (`agent_receipt.py`) writes a fail-closed receipt: `gate` stays `NOT_VERIFIED` unless both tools executed inside an actual `Agent.run` with a non-empty response.
- Observed `ConfigManagerError` when running the probe without setup (expected fail-closed behavior; receipt captured in `evidence/build03_probe_no_provider.json`).

## SDK friction points found so far (VERIFIED)

1. **`setup` is interactive-first.** `setup --no-chat` still prompts for provider selection; fully non-interactive setup requires `--provider <preset>` plus a credential env var (`OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `OPENROUTER_API_KEY`), which is only discoverable via `setup --list-providers --json`. Recommend: `doctor` should print "no provider configured; run setup --provider X" when config is missing.
2. **`openminion.__version__` is not exposed** — `getattr(openminion, '__version__')` returns fallback; we had to hardcode 0.1.25 from pip. Recommend exposing `__version__`.
3. **Config lookup is project-cwd-relative.** The probe run from the project dir looked for `.openminion/agents.json` inside the project. For hackathon reproducibility it would help if `doctor` reported every search path it checked.
4. **Windows + Python 3.14 note (our code, but worth documenting):** `with sqlite3.connect(...)` does not close the connection (transaction scope only), which held file locks and broke `tempfile` cleanup on Windows. Not an OpenMinion bug, but the SDK's own SQLite storage will hit the same pattern on Windows if it relies on `with`.

## Repeatability plan (after provider is configured)

- 5 repeated runs of `agent_receipt.py` with the same synthetic message; record per-run tool latency and total latency in this file.
- Record: model id, response correctness vs deterministic parser slots, any `ProviderError` codes, finish reasons.

## Verdict so far

SDK install and tool-definition ergonomics are genuinely good for a 0.1 preview. The main risk for hackathon participants is the provider setup discoverability gap. Will update with real model behavior, latency and reliability numbers once the provider gate is passed.
