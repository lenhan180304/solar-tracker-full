import re

pcb_path = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_pcb"
with open(pcb_path, "r", encoding="utf-8") as f:
    c = f.read()

refs = re.findall(r'\(property "Reference" "([^"]+)"', c)
print(f"Total references: {len(refs)}")
print(refs)

# Also let's extract position for each reference
matches = re.finditer(r'\(footprint "([^"]+)"[\s\S]*?\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)[\s\S]*?\(property "Reference" "([^"]+)"', c)
for m in matches:
    fp = m.group(1)
    x = float(m.group(2))
    y = float(m.group(3))
    rot = float(m.group(4)) if m.group(4) else 0.0
    ref = m.group(5)
    print(f"  {ref:12} : at ({x:6.2f}, {y:6.2f}, {rot:5.1f}) -> {fp}")
