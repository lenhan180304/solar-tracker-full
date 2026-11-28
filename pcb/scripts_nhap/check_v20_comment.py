import re

with open('solve_pcb_routing_v20.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Search for TMC:17 or comments explaining it
lines = text.split('\n')
for i, l in enumerate(lines):
    if 'TMC:17' in l or 'SYSTEM PINOUT MAP' in l:
        for j in range(max(0, i-5), min(len(lines), i+8)):
            print(f"L{j+1}: {lines[j]}")
        break
