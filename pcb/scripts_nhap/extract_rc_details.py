import re

with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    text = f.read()

# Match each footprint block
# A footprint block starts with (footprint "name"
# Let's split by \n\t(footprint or similar
fps = re.split(r'\n\t\(footprint\s+', text)
print(f"Total footprints found: {len(fps)-1}")

rc_list = []
all_components = []

for block in fps[1:]:
    lines = block.split('\n')
    header = lines[0].strip(' "\t\r')
    
    ref_match = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
    val_match = re.search(r'\(property\s+"Value"\s+"([^"]+)"', block)
    fp_match = re.search(r'\(property\s+"Footprint"\s+"([^"]*)"', block)
    
    ref = ref_match.group(1) if ref_match else "UNKNOWN"
    val = val_match.group(1) if val_match else "UNKNOWN"
    fp = fp_match.group(1) if (fp_match and fp_match.group(1)) else header
    
    # Extract pads and nets
    pads = re.findall(r'\(pad\s+"?([^"\s]+)"?\s+([^\s]+)\s+([^\s]+)\s+.*?\(net\s+(\d+)\s+"([^"]+)"\)', block)
    
    comp_info = {
        'ref': ref,
        'val': val,
        'fp': fp,
        'pads': pads
    }
    all_components.append(comp_info)
    
    if ref.startswith('R') or ref.startswith('C') or ref.startswith('L') or ref.startswith('D'):
        rc_list.append(comp_info)

print("\n=== RESISTORS, CAPACITORS, DIODES, INDUCTORS IN PCB ===")
for c in rc_list:
    print(f"Ref: {c['ref']:10s} | Value: {c['val']:15s} | Footprint: {c['fp']}")
    for pad in c['pads']:
        print(f"    Pin {pad[0]} -> Net {pad[4]}")

print("\n=== ALL COMPONENTS IN PCB ===")
for c in sorted(all_components, key=lambda x: x['ref']):
    print(f"Ref: {c['ref']:12s} | Value: {c['val']:15s} | Footprint: {c['fp']}")
