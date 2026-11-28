with open('machpcb.kicad_pcb', 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()

import re
nets = re.findall(r'\(net\s+(\d+)\s+"([^"]+)"\)', text)
power_nets = {}
for num, name in nets:
    if any(k in name.upper() for k in ['3V3', '5V', 'VIN', 'VCC', 'GND', 'BAT']):
        power_nets[num] = name
        print(f"Net {num}: {name}")

# Now find which footprint pins connect to each power net
footprints = re.findall(r'\(footprint\s+"([^"]+)".*?\(fp_text reference "([^"]+)".*?\n((?:\s+\(pad\s+.*?\n)+)', text, re.DOTALL)
print(f"\nFound {len(footprints)} footprints")
for fp_lib, ref, pads in footprints:
    pad_matches = re.findall(r'\(pad\s+"?([^"\s]+)"?\s+.*\(net\s+(\d+)', pads)
    connected = []
    for p_num, net_id in pad_matches:
        if net_id in power_nets:
            connected.append(f"pin {p_num}->{power_nets[net_id]}")
    if connected:
        print(f"{ref} ({fp_lib}): {', '.join(connected)}")

