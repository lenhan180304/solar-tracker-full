with open(r'C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

import re

# Find pin connections to J_INA1 and J_INA2
for ref in ['J_INA1', 'J_INA2']:
    print(f"=== {ref} ===")
    pattern = rf'\(symbol[\s\S]*?\(property "Reference" "{ref}"[\s\S]*?\n\t\)'
    m = re.search(pattern, text)
    if m:
        sym_str = m.group(0)
        # find pin instances
        for pm in re.finditer(r'\(pin "([^"]+)" \(uuid "([^"]+)"\)\)', sym_str):
            pin_num = pm.group(1)
            pin_uuid = pm.group(2)
            print(f"  Pin {pin_num} (uuid {pin_uuid})")
