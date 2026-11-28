import pcbnew
import os

board = pcbnew.LoadBoard(r"C:\Users\Admin\Downloads\vemachpcb\machpcb\scratch_3d_test.kicad_pcb")

# Let's inspect ESP32 pads
u1 = board.FindFootprintByReference("U1")
print("U1 pads count:", len(u1.Pads()))
p1 = None
p19 = None
p20 = None
p38 = None
for p in u1.Pads():
    if p.GetName() == "1": p1 = p.GetPosition()
    elif p.GetName() == "19": p19 = p.GetPosition()
    elif p.GetName() == "20": p20 = p.GetPosition()
    elif p.GetName() == "38": p38 = p.GetPosition()

print(f"P1: ({p1.x/1e6}, {p1.y/1e6})")
print(f"P19: ({p19.x/1e6}, {p19.y/1e6})")
print(f"P20: ({p20.x/1e6}, {p20.y/1e6})")
print(f"P38: ({p38.x/1e6}, {p38.y/1e6})")
center_x = (p1.x + p20.x) / 2 / 1e6
center_y = (p1.y + p19.y) / 2 / 1e6
print(f"ESP32 Pad Array Center: ({center_x}, {center_y})")
