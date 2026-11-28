with open(r'C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_pcb', 'r', encoding='utf-8', errors='ignore') as f:
    c = f.read()
for b in c.split('(footprint '):
    if '"U1"' in b:
        for line in b.split('\n'):
            if '/+5V' in line or '/+3V3' in line or 'VIN' in line:
                print(line.strip())
