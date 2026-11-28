with open('machpcb.kicad_sch', 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

for i in range(2840, 2875):
    if i < len(lines):
        print(f'{i}: {lines[i]}', end='')
