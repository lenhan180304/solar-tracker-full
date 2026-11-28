import sys
sys.stdout.reconfigure(encoding='utf-8')
with open('extracted_routes.cpp', 'r', encoding='utf-8') as f:
    text = f.read()

idx1 = text.find('server.on(')
idx2 = text.find('server.on(', idx1+1)
idx3 = text.find('server.on(', idx2+1)

print("Route 1:", text[idx1:idx1+30])
print("Route 2:", text[idx2:idx3])
