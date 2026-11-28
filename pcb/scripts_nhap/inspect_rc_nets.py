with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    text = f.read()

target_refs = ['C1', 'C2', 'R_ESTOP', 'R_DHT', 'R_RST', 'R_FAN_PD', 'R_PWR']

for ref in target_refs:
    target = f'(property "Reference" "{ref}"'
    pos = text.find(target)
    if pos != -1:
        # Find start of footprint
        fp_start = text.rfind('(footprint', 0, pos)
        fp_end = text.find('\n\t)', pos)
        block = text[fp_start:fp_end]
        print(f"==================== {ref} ====================")
        for line in block.split('\n'):
            if '(pad' in line or '(property "Value"' in line or '(footprint' in line or '(at' in line:
                print(" ", line.strip())
