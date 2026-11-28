import re

path = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\.history\machpcb.kicad_sch"
with open(path, "r", encoding="utf-8") as f:
    c = f.read()

# find labels near (85, 60) and (115, 60)
labels = re.findall(r'\(label "([^"]+)"[\s\S]*?\(at ([\d.]+) ([\d.]+)', c)
for l, x, y in labels:
    x_f, y_f = float(x), float(y)
    if (70 <= x_f <= 130) and (45 <= y_f <= 75):
        print(f"Label: {l:15} at ({x_f}, {y_f})")
