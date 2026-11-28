with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's find U1 pin definitions in schematic around y = 205.04 and 210.12
u1_idx = text.find('(property "Reference" "U1"')
u1_block = text[u1_idx-500:u1_idx+5000]

lines = u1_block.split('\n')
for i, l in enumerate(lines):
    if '205.04' in l or '210.12' in l or 'GPIO' in l or '17' in l or '16' in l:
        print(f"L{i}: {l.strip()}")
        for j in range(max(0, i-2), min(len(lines), i+3)):
            print(f"   {lines[j].strip()}")
        print("-" * 30)
