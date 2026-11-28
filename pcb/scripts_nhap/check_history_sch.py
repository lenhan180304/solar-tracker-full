import re

path = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\.history\machpcb.kicad_sch"
with open(path, "r", encoding="utf-8") as f:
    c = f.read()

comps = re.findall(r'\(property "Reference" "([^"]+)"[\s\S]*?\(property "Value" "([^"]+)"[\s\S]*?\(property "Footprint" "([^"]+)"', c)
print(f"Total symbols in history sch: {len(comps)}")
for r, v, fp in sorted(comps, key=lambda x: x[0]):
    print(f"  {r:12} | {v:25} | {fp}")
