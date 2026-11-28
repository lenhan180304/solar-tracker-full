with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

import re

labels = re.findall(r'\(label\s+"([^"]+)"\s+\(at\s+([^\s]+)\s+([^\s]+)\s+0\)', text)
for lbl, x, y in labels:
    if float(x) > 200 and float(x) < 250:
        print(f"Label: {lbl:20s} at ({x}, {y})")
