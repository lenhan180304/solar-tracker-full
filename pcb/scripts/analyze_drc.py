import re

with open(r"C:\Users\Admin\Downloads\vemachpcb\machpcb\drc_report.txt", "r", encoding="utf-8") as f:
    text = f.read()

violations = re.findall(r'\[([a-zA-Z_]+)\]:\s+([^\n]+)', text)
v_counts = {}
for v_type, v_msg in violations:
    key = f"[{v_type}] {v_msg}"
    v_counts[key] = v_counts.get(key, 0) + 1

print(f"Total DRC Violations: {len(violations)}")
for k, v in v_counts.items():
    print(f"  {k}: {v}")

# Print first 5 items of each type
print("\n--- Details of top violations ---")
blocks = text.split('\n\n')
for b in blocks[:15]:
    if "[" in b:
        print(b[:250])
        print("---")
