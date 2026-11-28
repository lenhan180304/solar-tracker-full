import pcbnew

board = pcbnew.LoadBoard(r'C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_pcb')
for ref in ['J_INA1', 'J_INA2']:
    fp = board.FindFootprintByReference(ref)
    if fp:
        print(f"Footprint {ref}:")
        for pad in fp.Pads():
            net = pad.GetNetname()
            pos = pad.GetPosition()
            print(f"  Pad {pad.GetName()}: net={net} pos=({pos.x/1e6:.2f}, {pos.y/1e6:.2f})")
