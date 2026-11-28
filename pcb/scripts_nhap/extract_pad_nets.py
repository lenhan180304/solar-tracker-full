import re

with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    text = f.read()

target_refs = ['C1', 'C2', 'R_ESTOP', 'R_DHT', 'R_RST', 'R_FAN_PD', 'R_PWR']

fps = re.split(r'\n\t\(footprint\s+', text)
for block in fps[1:]:
    ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
    if ref_m and ref_m.group(1) in target_refs:
        ref = ref_m.group(1)
        val_m = re.search(r'\(property\s+"Value"\s+"([^"]+)"', block)
        val = val_m.group(1) if val_m else ""
        print(f"\nComponent: {ref} ({val})")
        
        # Split by (pad
        pad_parts = block.split('(pad ')
        for p in pad_parts[1:]:
            pad_num = p.split()[0].replace('"', '')
            net_m = re.search(r'\(net\s+"([^"]*)"\)', p)
            if net_m:
                print(f"  Pad {pad_num:2s} -> Net: {net_m.group(1)}")
            else:
                print(f"  Pad {pad_num:2s} -> No net")
