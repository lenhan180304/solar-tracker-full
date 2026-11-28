with open(r'D:\kicad\share\kicad\demos\pic_programmer\pic_programmer.kicad_sch', 'r', encoding='utf-8') as f:
    lines = f.readlines()

found = 0
for i, l in enumerate(lines):
    if l.strip().startswith('(symbol (lib_id'):
        print(f"--- Symbol instance {found+1} ---")
        for j in range(i, min(i + 35, len(lines))):
            print(lines[j], end='')
        found += 1
        if found >= 2:
            break
