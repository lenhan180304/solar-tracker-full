with open('solve_pcb_routing_v19.py', 'r', encoding='utf-8') as fp:
    c = fp.read()

import re
matches = [l for l in c.split('\n') if 'SYSTEM PINOUT' in l or 'add_silk_text' in l]
print(f"Total silk text in v19: {len(matches)}")
for l in matches[-15:]:
    print(l.strip())
