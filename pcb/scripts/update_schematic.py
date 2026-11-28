import re

with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    sch = f.read()

# Replace J_PV pin 2 GND label with PV_NEG
sch_mod = sch.replace(
    '(label "GND"\n\t\t(at 18.00 162.54 180)',
    '(label "PV_NEG"\n\t\t(at 18.00 162.54 180)'
)

# Replace J_MPPT pin 2 GND label with PV_NEG
sch_mod = sch_mod.replace(
    '(label "GND"\n\t\t(at 18.00 177.54 180)',
    '(label "PV_NEG"\n\t\t(at 18.00 177.54 180)'
)

# Update LED circuit for Active-LOW:
# J_LED_PWR:1 (at 372.00 265.00 180) -> +3V3
# J_LED_PWR:2 (at 372.00 267.54 180) -> LED_CATHODE
# R_PWR:2 (at 355.00 273.00) -> LED_CATHODE
# R_PWR:1 (at 355.00 257.00) -> LED_POWER

sch_mod = sch_mod.replace(
    '(label "LED_ANODE"\n\t\t(at 372.00 265.00 180)',
    '(label "+3V3"\n\t\t(at 372.00 265.00 180)'
)

sch_mod = sch_mod.replace(
    '(label "GND"\n\t\t(at 372.00 267.54 180)',
    '(label "LED_CATHODE"\n\t\t(at 372.00 267.54 180)'
)

# For R_PWR:
sch_mod = re.sub(
    r'\(label\s+\"LED_ANODE\"\s+\(at\s+355\.00\s+273\.00(?:\s+\d+)?\)',
    '(label "LED_CATHODE" (at 355.00 273.00 0)',
    sch_mod
)

with open('machpcb.kicad_sch', 'w', encoding='utf-8') as f:
    f.write(sch_mod)

print("Updated schematic with exact labels!")
