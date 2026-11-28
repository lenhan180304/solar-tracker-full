with open('machpcb.kicad_pcb', 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()

idx = text.find('"U1"')
lines = text[idx:idx+25000].splitlines()
cur_pad = None
for l in lines:
    if '(pad "' in l:
        cur_pad = l.strip()
    elif '(net ' in l and cur_pad:
        print(f'{cur_pad} -> {l.strip()}')
        cur_pad = None
    elif '(footprint' in l and 'U1' not in l:
        break
