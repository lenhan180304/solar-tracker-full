import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('machpcb.kicad_sch', 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()

for line in text.splitlines():
    if 'tft_bl' in line.lower() or 'gpio 27' in line.lower() or 'gpio27' in line.lower():
        print(line)
