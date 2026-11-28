with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'TMC_EN' in l or 'TOUCH_CS' in l or 'FAN:12' in l:
        print(f"L{i+1}: {l.strip()}")
        for j in range(max(0, i-4), min(len(lines), i+5)):
            print(f"   {lines[j].strip()}")
        print("-" * 40)
