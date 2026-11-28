with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    sch = f.read()

import re

# Find U1 symbol pins
u1_idx = sch.find('(property "Reference" "U1"')
if u1_idx != -1:
    block = sch[u1_idx-500:u1_idx+5000]
    # search for pins near pad 32 or pin names
    pins = re.findall(r'\(pin\s+"([^"]+)"\s+\(uuid\s+"[^"]+"\)\)', block)
    print("Found pins:", len(pins))

# Let's search labels on U1
for line in sch.split('\n'):
    if any(k in line for k in ['TMC_EN', 'FAN:12', 'TMC:17', 'M1:25', 'TOUCH_CS']):
        print(line.strip())
