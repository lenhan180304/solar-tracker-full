with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

for line in text.split('\n'):
    if 'PV_NEG' in line:
        print(line.strip())
