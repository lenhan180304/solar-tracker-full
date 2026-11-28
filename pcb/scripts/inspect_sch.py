import re

with open('machpcb.net', 'r', encoding='utf-8') as f:
    net = f.read()

m = re.search(r'\(net\s+\(code \"\d+\"\)\s+\(name \"/GND\"\)[\s\S]*?(?=\(net|\Z)', net)
if m:
    print("Is R_FAN_PD:2 in /GND?", "R_FAN_PD" in m.group(0))
