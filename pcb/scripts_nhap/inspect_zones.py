import pcbnew

b = pcbnew.LoadBoard("machpcb.kicad_pcb")
print(f"Total zones on board: {b.GetAreaCount()}")
for i in range(b.GetAreaCount()):
    z = b.GetArea(i)
    layer = z.GetLayerName()
    net = z.GetNetname()
    poly_list = z.GetFilledPolysList(z.GetLayer())
    print(f"Zone {i}: Layer={layer}, Net={net}, OutlineCount={poly_list.OutlineCount()}")
