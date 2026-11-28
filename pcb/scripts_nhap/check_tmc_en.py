with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    text = f.read()

import re

# Find all pads connected to /TMC_EN
fps = re.split(r'\n\t\(footprint\s+', text)
for block in fps[1:]:
    if '/TMC_EN' in block:
        ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
        val_m = re.search(r'\(property\s+"Value"\s+"([^"]+)"', block)
        ref = ref_m.group(1) if ref_m else "UNKNOWN"
        val = val_m.group(1) if val_m else ""
        print(f"Footprint: {ref} ({val})")
        for pad in block.split('(pad '):
            if '/TMC_EN' in pad:
                p_num = pad.split()[0].replace('"', '')
                print(f"  Pad {p_num} is connected to /TMC_EN")
