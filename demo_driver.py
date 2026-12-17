"""Demo driver: runs the DealPilot demo stages in sequence inside this terminal.
Run with the project venv python. Stages pause so a screen recording catches each.
"""
import os, subprocess, sys, time
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.abspath(__file__))
PY = os.environ.get('DEMO_PYTHON', sys.executable)
env = dict(os.environ, PYTHONUTF8='1')

def banner(txt):
    print()
    print('=' * 72)
    print('  ' + txt)
    print('=' * 72, flush=True)
    time.sleep(2.5)

def run(cmd, show=True):
    print(f'\nPS> {cmd}\n', flush=True)
    time.sleep(1.2)
    subprocess.run(cmd, shell=True, cwd=ROOT, env=env)

banner('CoAi DealPilot - Cortensor Hackathon #5 demo')
banner('Stage 1/4: A messy customer message becomes structured slots via a REAL model')
run(f'"{PY}" agent_receipt.py --message "我要2包鸡肉鲜食送去Mont Kiara" --output evidence/demo_probe.json')
banner('Stage 2/4: The receipt - REAL_SDK_TOOL_CALLS_OBSERVED with tool traces')
run(f'"{PY}" show_receipt.py evidence/demo_probe.json')
banner('Stage 3/4: Deterministic commerce engine - quote, human approval, synthetic payment')
run(f'"{PY}" demo_build02.py')
banner('Stage 4/4: 41 automated safety tests')
run(f'"{PY}" -m unittest discover -s tests 2>&1')
banner('Demo complete - repo: github.com/freshcanibowl/coai-dealpilot')
print('\nDONE', flush=True)
