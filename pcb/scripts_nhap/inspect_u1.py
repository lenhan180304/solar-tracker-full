with open('machpcb.kicad_pcb', 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()

import re
fps = text.split('(footprint ')
for fp in fps[1:]:
    ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', fp)
    if not ref_m:
        continue
    ref = ref_m.group(1)
    if ref in ['U1', 'J_TFT', 'C1', 'C2', 'J_BUCK_OUT', 'J_BUCK_IN']:
        print(f"\n=== Footprint: {ref} ===")
        # Find every pad block
        for pad_match in re.finditer(r'\(pad\s+"([^"]+)"', fp):
            pad_name = pad_match.group(1)
            # Find the net in this pad
            pad_start = pad_match.start()
            net_match = re.search(r'\(net\s+"([^"]+)"\)', fp[pad_start:pad_start+400])
            net_name = net_match.group(1) if net_match else "None"
            print(f"  Pad {pad_name} -> {net_name}")
