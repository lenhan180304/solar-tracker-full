with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    sch = f.read()

# Let's see the schematic connections around C1, C2, R_ESTOP, R_DHT, R_RST, R_FAN_PD, R_PWR
import re

target_refs = ['C1', 'C2', 'R_ESTOP', 'R_DHT', 'R_RST', 'R_FAN_PD', 'R_PWR']

symbols = sch.split('(symbol')
for s in symbols:
    ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', s)
    if ref_m and ref_m.group(1) in target_refs:
        ref = ref_m.group(1)
        val_m = re.search(r'\(property\s+"Value"\s+"([^"]+)"', s)
        val = val_m.group(1) if val_m else ""
        at_m = re.search(r'\(at\s+([^\)]+)\)', s)
        at = at_m.group(1) if at_m else ""
        print(f"SCHEMATIC SYMBOL: {ref} = {val} at ({at})")

# Let's inspect the wires/labels connected to these positions or pins
wires = re.findall(r'\(wire\s+\(pts\s+\(xy\s+([^\)]+)\)\s+\(xy\s+([^\)]+)\)\)', sch)
labels = re.findall(r'\(label\s+"([^"]+)"\s+\(at\s+([^\)]+)\)', sch)
global_labels = re.findall(r'\(global_label\s+"([^"]+)"\s+.*?\s+\(at\s+([^\)]+)\)', sch)

print(f"Total wires: {len(wires)}, labels: {len(labels)}, global_labels: {len(global_labels)}")
