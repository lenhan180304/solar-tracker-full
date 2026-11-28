from solve_pcb_routing_v3 import router, get_pad_pos

p19_x, p19_y = get_pad_pos("U1", "19")
gx, gy = router.to_grid(p19_x, p19_y)
print(f"U1 Pin 19 at ({p19_x:.2f}, {p19_y:.2f}) -> grid ({gx}, {gy})")
for dy in range(-3, 4):
    row_f = [router.grid[gx + dx][gy + dy][0] for dx in range(-4, 5)]
    row_b = [router.grid[gx + dx][gy + dy][1] for dx in range(-4, 5)]
    print(f"  dy={dy:2} | F.Cu: {row_f} | B.Cu: {row_b}")
