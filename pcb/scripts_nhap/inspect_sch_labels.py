with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    lines = f.readlines()

coords = [
    ('C1', 205.00, 30.00),
    ('C2', 205.00, 80.00),
    ('R_RST', 252.00, 185.00),
    ('R_DHT', 252.00, 245.00),
    ('R_ESTOP', 325.00, 265.00),
    ('R_PWR', 355.00, 265.00),
    ('R_FAN_PD', 345.00, 235.00)
]

for name, cx, cy in coords:
    print(f"\n--- Checking vicinity of {name} at ({cx}, {cy}) ---")
    for i, line in enumerate(lines):
        if '(label' in line or '(wire' in line:
            # check if line contains numbers near cx, cy
            import re
            nums = [float(n) for n in re.findall(r'[-+]?\d*\.\d+|\d+', line)]
            # check if any num is within 15 units of cx and cy
            has_x = any(abs(n - cx) < 15 for n in nums)
            has_y = any(abs(n - cy) < 15 for n in nums)
            if has_x and has_y:
                print(f"  Line {i+1}: {line.strip()[:100]}")
