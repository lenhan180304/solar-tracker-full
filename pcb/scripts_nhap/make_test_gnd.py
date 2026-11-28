with open('solve_pcb_routing_v14.py', 'r', encoding='utf-8') as f:
    code = f.read()

old_nets = 'nets_to_route = ['
new_nets = '''nets_to_route = [
    ("/GND", 0.4),
'''
code2 = code.replace(old_nets, new_nets)
with open('scratch/test_route_gnd.py', 'w', encoding='utf-8') as f:
    f.write(code2)
print('Successfully wrote scratch/test_route_gnd.py')
