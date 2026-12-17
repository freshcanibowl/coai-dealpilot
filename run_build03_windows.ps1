# CoAi DealPilot Build03 Windows preflight — no installs, no credentials displayed, no live payments.
param([switch]$RunAgent,[switch]$RunDemo)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$local=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$shared=Join-Path $HOME '.venv\Scripts\python.exe'
$candidates=@($local,$shared)
$python=$candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $python) { throw 'NO_PYTHON_VENV: Expected project .venv or HOME\.venv. Create one with py -3.12 -m venv .venv.' }
Write-Host "PYTHON_PATH=$python"
& $python -c 'import sys; print("PYTHON_VERSION="+sys.version.split()[0])'
if ($LASTEXITCODE -ne 0) { throw 'PYTHON_UNAVAILABLE' }
& $python -c 'import importlib.metadata as m; import openminion; from openminion import Agent,tool; print("OPENMINION_IMPORT=PASS"); print("OPENMINION_VERSION="+m.version("openminion"))'
if ($LASTEXITCODE -ne 0) { throw 'OPENMINION_IMPORT_FAILED; Check which virtual environment received the pip installation.' }
& $python -c 'import fastapi, httpx; print("DEALPILOT_DEPS=PASS")'
if ($LASTEXITCODE -ne 0) { throw 'DEALPILOT_DEPS_MISSING: run & $python -m pip install -r requirements.txt' }
& $python -m unittest discover -s tests -q
if ($LASTEXITCODE -ne 0) { throw 'UNIT_TESTS_FAILED' }
Write-Host 'UNIT_TEST_GATE=PASS'
if ($RunDemo) {
  & $python demo_build02.py
  if ($LASTEXITCODE -ne 0) { throw 'SYNTHETIC_DEMO_FAILED' }
  Write-Host 'SYNTHETIC_COMMERCE_GATE=PASS'
}
if ($RunAgent) {
  # Agent only has catalog and parsing read-only tools.
  # It can use the configured paid provider. No API key is printed here.
  & $python agent_receipt.py --output 'evidence/build03_openminion_probe_local.json' --message '我要2包鸡肉鲜食送到Mont Kiara'
  $code=$LASTEXITCODE
  if ($code -ne 0) { Write-Warning "OPENMINION_TOOL_GATE=NOT_VERIFIED (exit $code). Inspect sanitized evidence/build03_openminion_probe_local.json"; exit 2 }
  Write-Host 'OPENMINION_TOOL_GATE=OBSERVED; independently verify provider identity and actual request logs.'
} else { Write-Host 'OPENMINION_TOOL_GATE=NOT_RUN (use -RunAgent after setting up your provider)' }
