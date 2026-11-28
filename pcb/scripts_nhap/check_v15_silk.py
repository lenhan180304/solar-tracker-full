with open('solve_pcb_routing_v15.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'add_silk_text\([^)]+\)', text)
for m in matches:
    if 'TMC' in m or 'M1:' in m or 'SYSTEM' in m:
        print(m)
