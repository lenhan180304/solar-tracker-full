with open(r'D:\kicad\share\kicad\demos\pic_programmer\pic_programmer.kicad_sch', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '(wire' in l:
        print("Wire example:")
        for j in range(i, min(i + 5, len(lines))):
            print(" ", lines[j], end='')
        break

for i, l in enumerate(lines):
    if '(label ' in l or '(global_label ' in l:
        print("Label example:")
        for j in range(i, min(i + 8, len(lines))):
            print(" ", lines[j], end='')
        break

for i, l in enumerate(lines):
    if '(symbol (lib_id' in l:
        print("Symbol instance example:")
        for j in range(i, min(i + 25, len(lines))):
            print(" ", lines[j], end='')
        break
