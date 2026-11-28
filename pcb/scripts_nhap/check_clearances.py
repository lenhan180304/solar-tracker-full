import pcbnew
import os

footprints_base = r"D:\kicad\share\kicad\footprints"

from test_fps_load import components_placement

board = pcbnew.BOARD()
fps = []
for ref, lib, fp_name, val, px, py, rot in components_placement:
    pretty = os.path.join(footprints_base, lib + ".pretty")
    fp = pcbnew.FootprintLoad(pretty, fp_name)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
    fp.SetOrientationDegrees(rot)
    fp.SetReference(ref)
    board.Add(fp)
    fps.append((ref, fp))

# Add ESP32
# ESP32 at (80.0, 66.0)
esp32_fp = pcbnew.FOOTPRINT(board)
esp32_fp.SetReference("U1")
for i in range(19):
    pad = pcbnew.PAD(esp32_fp)
    pad.SetNumber(str(i+1))
    pad.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(-12.7), pcbnew.FromMM(-22.86 + i*2.54)))
    esp32_fp.Add(pad)
for i in range(19):
    pad = pcbnew.PAD(esp32_fp)
    pad.SetNumber(str(20+i))
    pad.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(12.7), pcbnew.FromMM(-22.86 + i*2.54)))
    esp32_fp.Add(pad)
esp32_fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(80.0), pcbnew.FromMM(66.0)))
board.Add(esp32_fp)
fps.append(("U1", esp32_fp))

print(f"Total footprints in test: {len(fps)}")

# Check minimum distance between pads of different components
min_pad_dist = 1e9
closest_pair = None

for i in range(len(fps)):
    ref1, fp1 = fps[i]
    for j in range(i+1, len(fps)):
        ref2, fp2 = fps[j]
        for p1 in fp1.Pads():
            pos1 = p1.GetPosition()
            x1, y1 = pos1.x / 1e6, pos1.y / 1e6
            for p2 in fp2.Pads():
                pos2 = p2.GetPosition()
                x2, y2 = pos2.x / 1e6, pos2.y / 1e6
                d = ((x1-x2)**2 + (y1-y2)**2)**0.5
                if d < min_pad_dist:
                    min_pad_dist = d
                    closest_pair = (ref1, p1.GetNumber(), ref2, p2.GetNumber())
                if d < 1.8: # if pad center-to-center distance < 1.8mm (clearance error)
                    print(f"WARNING: Close pads between {ref1}:{p1.GetNumber()} and {ref2}:{p2.GetNumber()}: {d:.2f} mm")

print(f"Minimum pad center-to-center distance on entire board: {min_pad_dist:.2f} mm ({closest_pair})")
