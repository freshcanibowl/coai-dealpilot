"""Print the key fields of a DealPilot probe receipt (safe for on-camera display)."""
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open(sys.argv[1], encoding='utf-8'))
for k in ('gate', 'real_model_verified', 'sdk_version', 'session_id', 'tool_calls', 'elapsed_ms'):
    print(f'{k}: {json.dumps(d.get(k), ensure_ascii=False)}')
