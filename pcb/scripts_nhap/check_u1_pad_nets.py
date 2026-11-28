with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    text = f.read()

import re

# Look inside footprint U1
pos = text.find('(property "Reference" "U1"')
pos_start = text.rfind('(footprint', 0, pos)
pos_end = text.find('\n\t)', pos)

u1_block = text[pos_start:pos_end]

for p in u1_block.split('(pad '):
    if len(p) > 5:
        p_num = p.split()[0].replace('"', '')
        net_m = re.search(r'\(net\s+"([^"]*)"\)', p)
        net = net_m.group(1) if net_m else "NO_NET"
        if p_num in ['11', '12', '13', '14', '30', '31', '32', '33', '34', '35']:
            print(f"U1 Pin {p_num:3s} -> Net: {net}")
