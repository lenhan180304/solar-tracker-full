with open('machpcb.kicad_sch', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('(symbol "ESP32_NodeMCU_38P"')
if pos != -1:
    pos2 = text.find('(number "20"', pos)
    print(text[pos2-100:pos2+3000])
