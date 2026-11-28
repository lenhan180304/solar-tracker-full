import re

netlist_path = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.net"

with open(netlist_path, "r", encoding="utf-8") as f:
    content = f.read()

# Split into net blocks
net_section_start = content.find('(nets')
nets_text = content[net_section_start:]

# Regex matching each net block
net_matches = re.finditer(r'\t\t\(net\s+\(code "(\d+)"\)\s+\(name "([^"]+)"\)([\s\S]*?)\n\t\t\)', nets_text)

nets = {}
for m in net_matches:
    code = m.group(1)
    name = m.group(2)
    body = m.group(3)
    nodes = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', body)
    nets[name] = nodes
    print(f"Net {code:2}: {name:20} ({len(nodes)} nodes) -> {nodes}")

print(f"\nTotal unique valid nets: {len(nets)}")
