with open('solve_pcb_routing_v21.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'TMC:17' in l or 'FAN:12' in l:
        print(f"L{i+1}: {l.strip()}")
        for j in range(max(0, i-5), min(len(lines), i+6)):
            print(f"   {lines[j].strip()}")
