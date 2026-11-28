with open(r'C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer(r'J_INA', text)]
for idx in matches:
    print(text[max(0, idx-100):min(len(text), idx+300)])
    print("-" * 50)
