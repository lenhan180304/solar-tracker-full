with open(r'C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_pcb', 'r', encoding='utf-8', errors='ignore') as f:
    for line in f:
        if '(net ' in line and len(line) < 60:
            print(line.strip())
