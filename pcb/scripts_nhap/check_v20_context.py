with open('solve_pcb_routing_v20.py', 'r', encoding='utf-8') as fp:
    c = fp.read()

pos = c.find('SYSTEM PINOUT MAP')
print(c[pos-300:pos+500])
