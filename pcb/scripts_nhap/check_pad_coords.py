import pcbnew

footprints_base = r'D:\kicad\share\kicad\footprints'
board = pcbnew.BOARD()

def check_fp(lib, name, ref, px, py, rot):
    p = f'{footprints_base}\\{lib}.pretty'
    fp = pcbnew.FootprintLoad(p, name)
    fp.SetReference(ref)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
    fp.SetOrientationDegrees(rot)
    print(f'=== {ref} at ({px}, {py}, rot={rot}) ===')
    for pad in fp.Pads():
        pos = pad.GetPosition()
        print(f'  Pad {pad.GetNumber()}: ({pos.x/1e6:.2f}, {pos.y/1e6:.2f})')

check_fp('Connector_PinHeader_2.54mm', 'PinHeader_1x08_P2.54mm_Vertical', 'DRV1_R', 61.24, 20.0, 0)
check_fp('Connector_JST', 'JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical', 'J_MOT1', 54.6, 12.0, 0)
check_fp('Capacitor_THT', 'CP_Radial_D6.3mm_P2.50mm', 'C1', 66.5, 12.0, 90)
