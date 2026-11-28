import re

with open('machpcb.net', 'r', encoding='utf-8') as f:
    c = f.read()

comps = re.findall(r'\(comp\s+\(ref\s+"([^"]+)"\)\s+\(value\s+"([^"]+)"\)\s+\(footprint\s+"([^"]+)"\)', c)
print(f"Total components in netlist: {len(comps)}")
for r, v, fp in sorted(comps, key=lambda x: x[0]):
    print(f"  {r:12} | {v:25} | {fp}")

# Also print all nets
nets = re.findall(r'\(net\s+\(code\s+"\d+"\)\s+\(name\s+"([^"]+)"\)', c)
print(f"\nTotal nets: {len(nets)}")
print(", ".join(sorted(nets)))
