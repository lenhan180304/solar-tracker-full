from solve_pcb_routing_v3 import router, get_pad_pos, net_name_to_id

x1, y1 = get_pad_pos("U1", "19")
x2, y2 = get_pad_pos("U_BUCK", "3")
net_id = net_name_to_id["/+5V"]

print(f"Routing /+5V from ({x1:.2f}, {y1:.2f}) to ({x2:.2f}, {y2:.2f})")
path = router.route(x1, y1, x2, y2, net_id, 0.4)
print("Path found:", path is not None and len(path) > 0)
if not path:
    g1 = router.to_grid(x1, y1)
    g2 = router.to_grid(x2, y2)
    print("Start grid:", g1, "val:", router.grid[g1[0]][g1[1]])
    print("End grid:  ", g2, "val:", router.grid[g2[0]][g2[1]])
