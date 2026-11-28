import json

with open('drc_report_v20.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

for v in d.get('violations', []):
    t = v.get('type', '')
    if 'silk' in t or 'text' in t:
        print(f"{t:22}: {v.get('description', '')}")
