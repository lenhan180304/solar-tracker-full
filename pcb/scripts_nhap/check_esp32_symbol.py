with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's search symbol "ESP32_NodeMCU_38P" definition
pos = text.find('(symbol "ESP32_NodeMCU_38P"')
if pos != -1:
    print(text[pos:pos+3500])
