import re

with open(r"c:\Users\Admin\Downloads\solar_tracker_wifi\solar_tracker_kicad\solar_tracker.kicad_sch", "r", encoding="utf-8", errors="ignore") as f:
    content = f.read()

# find pins of U1_L and U1_R
# let's look for labels near pin positions or pin connections
matches = re.findall(r'(\(pin "[0-9]+" "[^"]*".*?\))', content, re.DOTALL)
print(f"Total pins: {len(matches)}")
# Let's search labels and positions
labels = re.findall(r'\(label "([^"]+)"\s+\(at ([\d\.]+) ([\d\.]+)', content)
for name, x, y in labels:
    print(f"Label: {name:15} at ({x}, {y})")

