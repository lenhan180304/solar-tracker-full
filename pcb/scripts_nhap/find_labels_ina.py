with open(r'C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

import re
# Find all global_label or label near (70 170-180) and (70 230-240)
for m in re.finditer(r'\((global_label|label)\s+"([^"]+)"[\s\S]*?\(at\s+([\d\.]+)\s+([\d\.]+)', text):
    kind, name, x, y = m.group(1), m.group(2), float(m.group(3)), float(m.group(4))
    if 50 <= x <= 90 and (160 <= y <= 190 or 220 <= y <= 250):
        print(f"Label '{name}' at ({x}, {y})")
