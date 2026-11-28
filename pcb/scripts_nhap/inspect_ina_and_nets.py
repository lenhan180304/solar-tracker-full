import re

with open("machpcb.net", "r", encoding="utf-8") as f:
    text = f.read()

net_blocks = re.findall(r'\(net\s+\(code "\d+"\)\s+\(name "([^"]+)"\)([\s\S]*?)(?=\(net|\Z\))', text)

print(f"Total nets in netlist: {len(net_blocks)}")
for name, body in net_blocks:
    nodes = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', body)
    ina_nodes = [n for n in nodes if "INA" in n[0]]
    if ina_nodes:
        print(f"Net: {name} -> INA nodes: {ina_nodes}, All nodes: {nodes}")
    if "PV" in name or "BAT" in name or "BUCK" in name:
        print(f"Power Net: {name} -> Nodes: {nodes}")
