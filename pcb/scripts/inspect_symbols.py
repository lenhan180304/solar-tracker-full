import re

with open(r'D:\kicad\share\kicad\symbols\power.kicad_sym', 'r', encoding='utf-8') as f:
    text = f.read()

symbols = re.findall(r'\(symbol "([^"]+)"', text)
print("Power symbols:")
for s in symbols:
    if any(k in s for k in ['GND', '+3V3', '+5V', '+12V', 'VCC']):
        print(" ", s)

with open(r'D:\kicad\share\kicad\symbols\Connector_Generic.kicad_sym', 'r', encoding='utf-8') as f:
    text2 = f.read()

symbols2 = re.findall(r'\(symbol "([^"]+)"', text2)
print("Connector symbols:")
for s in symbols2:
    if any(k in s for k in ['Conn_01x02', 'Conn_01x03', 'Conn_01x04', 'Conn_01x06', 'Conn_01x08', 'Conn_01x14', 'Conn_01x15']):
        print(" ", s)
