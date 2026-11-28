import re

with open('machpcb.kicad_pcb', 'r', encoding='utf-8') as f:
    text = f.read()

# Find all gr_text
gr_texts = re.findall(r'\(gr_text\s+"([^"]+)"\s+\(at\s+([^\)]+)\)\s+\(layer\s+"([^"]+)"\)', text)
print(f"Total gr_text items: {len(gr_texts)}")
for t, at, layer in gr_texts:
    if any(k in t.upper() for k in ['TMC', '17', 'DRV', 'EN', 'DIR', 'STEP']):
        print(f"gr_text: {t:30s} | at {at} | layer: {layer}")

# Also find all fp_text or property text in footprints
fp_texts = re.findall(r'\(property\s+"([^"]+)"\s+"([^"]+)"', text)
for k, v in fp_texts:
    if 'TMC' in v.upper() or '17' in v:
        print(f"property: {k} = {v}")

# Search any string containing 17 or TMC
lines = text.split('\n')
for i, l in enumerate(lines):
    if 'TMC' in l and '17' in l:
        print(f"Line {i+1}: {l.strip()}")
    elif 'TMC:' in l or 'TMC :' in l:
        print(f"Line {i+1}: {l.strip()}")
    elif '17' in l and ('DRV' in l or 'MOT' in l or 'STEP' in l or 'EN' in l):
        print(f"Line {i+1}: {l.strip()}")

