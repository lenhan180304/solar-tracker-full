import sys
sys.path.insert(0, '.')
import pcbnew
import math
import heapq
import solve_pcb_routing_v17 as v17

# Test routing for M1_1A
x1, y1 = v17.get_pad_pos("DRV1_R", "5")
x2, y2 = v17.get_pad_pos("J_MOT1", "3")
net_id = v17.net_name_to_id["/M1_1A"]
print(f"M1_1A: from ({x1}, {y1}) to ({x2}, {y2}), net_id={net_id}")

test_router = v17.FastRouter(10.0, 5.0, 110.0, 110.0, 0.254)
for ref, fp in v17.placed_fps.items():
    for pad in fp.Pads():
        p_num = pad.GetNumber()
        net = v17.find_net_for_pin(ref, p_num)
        nid = v17.net_name_to_id[net.GetNetname()] if net else 9999
        pos = pad.GetPosition()
        px, py = pos.x / 1e6, pos.y / 1e6
        test_router.block_pad(px, py, 1.05, nid)

path = test_router.route(x1, y1, x2, y2, net_id, 0.40)
print("Fresh route result:", "SUCCESS, len=" + str(len(path)) if path else "FAILED")
