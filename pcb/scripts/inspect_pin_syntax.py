from test_extract_symbols import extract_symbol

sym2 = extract_symbol("Connector_Generic", "Conn_01x02")
for line in sym2.splitlines():
    if '(pin ' in line or '(name ' in line or '(number ' in line:
        print(line)
