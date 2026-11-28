with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    text = f.read()

import re

# Let's search all net names containing 17 or TMC or EN
nets = set(re.findall(r'\(net\s+"([^"]*)"\)', text))
print("Nets matching 17 or TMC or EN:")
for n in sorted(nets):
    if any(k in n.upper() for k in ['17', 'TMC', 'EN', 'DRV', 'STEP', 'DIR']):
        print(" ", n)

# Also let's check what is connected to ESP32 Pin for GPIO17
# Look for ESP32 footprint or U1 pads
pos = text.find('ESP32_NodeMCU_38P')
if pos != -1:
    block = text[pos-200:pos+2500]
    print("\nESP32 snippet around GPIO 17:")
    for line in block.split('\n'):
        if '17' in line or 'TMC' in line:
            print(" ", line.strip())
