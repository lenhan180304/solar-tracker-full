with open(r'D:\kicad\share\kicad\demos\pic_programmer\pic_programmer.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer(r'\(symbol\s+\(lib_id', text)]
print('Matches found:', len(matches))
if matches:
    print(text[matches[0]:matches[0]+800])
