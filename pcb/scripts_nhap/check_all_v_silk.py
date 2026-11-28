import glob

for f in sorted(glob.glob('solve_pcb_routing_v*.py')):
    with open(f, 'r', encoding='utf-8') as fp:
        c = fp.read()
        if 'TMC:17' in c:
            print(f"Found in {f}")
