import re

path = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\.history\machpcb.kicad_sch"
with open(path, "r", encoding="utf-8") as f:
    c = f.read()

# find wires and labels near J_BUCK_IN and J_BUCK_OUT
for ref in ["J_BUCK_IN", "J_BUCK_OUT", "J_BAT", "J_PV", "R_DHT"]:
    idx = c.find(f'"{ref}"')
    if idx != -1:
        print(f"--- {ref} context ---")
        print(c[max(0, idx-200):min(len(c), idx+400)])
