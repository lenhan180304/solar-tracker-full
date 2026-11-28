import re

with open(r"C:\Users\Admin\Downloads\vemachpcb\machpcb\drc_report.txt", "r", encoding="utf-8") as f:
    text = f.read()

unconn = re.findall(r'\[unconnected_items\]:[^\n]+\n\s+Local override; error\n\s+(@[^\n]+)\n\s+(@[^\n]+)', text)
print(f"Total unconnected items: {len(unconn)}")
for a, b in unconn:
    print(f"  {a}  <--->  {b}")
