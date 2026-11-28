import re

with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    pcb = f.read()

fps = pcb.split('(footprint ')

target_refs = ['J_BAT', 'J_PV', 'J_MPPT', 'J_INA1', 'J_INA2', 'J_BUCK_IN', 'J_BUCK_OUT', 
               'J_RELAY', 'J_ESTOP', 'SW_RST', 'R_RST', 'R_ESTOP', 'R_PWR', 'J_LED_PWR',
               'TFT1', 'U1', 'U2', 'A1', 'J_LDR_TL', 'J_LDR_TR', 'J_LDR_BL', 'J_LDR_BR', 'J_DHT11']

for fp in fps[1:]:
    ref_m = re.search(r'\(property \"Reference\" \"([^\"]+)\"', fp)
    if not ref_m: continue
    ref = ref_m.group(1)
    if any(ref == t or ref.startswith(t + '_') for t in target_refs):
        print(f"\n=== {ref} ===")
        # Find all pads
        pad_blocks = re.findall(r'\(pad\s+\"([^\"]+)\"[\s\S]*?\n\t\t\)', fp)
        pads = re.findall(r'\(pad\s+\"([^\"]+)\"[\s\S]*?\(net\s+(?:\d+\s+)?\"([^\"]+)\"\)', fp)
        for p_num, net_name in pads:
            print(f"  Pin {p_num:3} -> Net: {net_name}")
