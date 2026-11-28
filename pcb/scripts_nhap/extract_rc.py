import re

with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    text = f.read()

# KiCad 6/7/8 footprint syntax can be (footprint "..." or (footprint ...
blocks = re.findall(r'\(footprint\s+([^\n\r]+)[\s\S]*?\n  \)', text)
print(f"Total footprint blocks found: {len(blocks)}")

# Let's search all fp_text reference and fp_text value in the whole file
refs = re.findall(r'\(fp_text\s+reference\s+"([^"]+)"\s+\(at\s+([^\)]+)\)', text)
values = re.findall(r'\(fp_text\s+value\s+"([^"]+)"\s+\(at\s+([^\)]+)\)', text)
print("All References in PCB:")
for r in refs:
    print("  ", r)

# Also let's find the full details of each footprint block:
pattern = re.compile(r'\(footprint\s+([^\s]+)[\s\S]*?\(fp_text\s+reference\s+"([^"]+)"[\s\S]*?\(fp_text\s+value\s+"([^"]+)"', re.MULTILINE)
print("\nMatched Footprints:")
for m in pattern.finditer(text):
    fp, ref, val = m.groups()
    print(f"  {ref:12s} | {val:15s} | Footprint: {fp}")

