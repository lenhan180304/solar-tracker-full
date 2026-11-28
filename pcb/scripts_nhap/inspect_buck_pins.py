import re

path = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\.history\machpcb.kicad_sch"
with open(path, "r", encoding="utf-8") as f:
    c = f.read()

for ref in ["J_BUCK_IN", "J_BUCK_OUT"]:
    idx = c.find(f'"{ref}"')
    if idx != -1:
        print(f"--- {ref} full ---")
        print(c[idx:idx+1200])
