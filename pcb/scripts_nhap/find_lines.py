with open("machpcb.kicad_sch", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if any(k in l for k in ['(label "PV_POS"', '(label "PV_LOAD"', '(label "BAT_RAW_POS"', '(label "BAT_LOAD"']):
        print(f"Line {i+1}: {l.strip()} followed by {lines[i+1].strip()}")
