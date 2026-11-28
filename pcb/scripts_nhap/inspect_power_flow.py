import re

with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    text = f.read()

target_connectors = ['J_PV', 'J_MPPT', 'J_BAT', 'J_INA1', 'J_INA2', 'J_BUCK_IN', 'J_BUCK_OUT']

fps = re.split(r'\n\t\(footprint\s+', text)
for block in fps[1:]:
    ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
    if ref_m and ref_m.group(1) in target_connectors:
        ref = ref_m.group(1)
        val_m = re.search(r'\(property\s+"Value"\s+"([^"]+)"', block)
        val = val_m.group(1) if val_m else ""
        print(f"\nConnector: {ref} ({val})")
        pad_parts = block.split('(pad ')
        for p in pad_parts[1:]:
            pad_num = p.split()[0].replace('"', '')
            net_m = re.search(r'\(net\s+"([^"]*)"\)', p)
            net = net_m.group(1) if net_m else "NO_NET"
            print(f"  Pin {pad_num:2s} -> Net: {net}")
