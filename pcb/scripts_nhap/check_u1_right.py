with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

import re

# Find wires with x1 = 205.24 or x2 = 205.24
wires = re.findall(r'\(wire\s+\(pts\s+\(xy\s+205\.24\s+([^\)]+)\)\s+\(xy\s+([^\s]+)\s+([^\)]+)\)\)', text)
labels = dict(re.findall(r'\(label\s+"([^"]+)"\s+\(at\s+222\.00\s+([^\s]+)\s+0\)', text))

print("Right side of U1 (pin labels):")
for y1, x2, y2 in wires:
    lbl = labels.get(y2, 'NO_LABEL')
    print(f"y={y1:6s} -> {lbl}")
