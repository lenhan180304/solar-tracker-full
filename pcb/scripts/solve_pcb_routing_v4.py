import pcbnew
import os
import math
import heapq
import re
import subprocess

target_dir = r"C:\Users\Admin\Downloads\vemachpcb\machpcb"
pcb_file = os.path.join(target_dir, "machpcb.kicad_pcb")
netlist_file = os.path.join(target_dir, "machpcb.net")
footprints_base = r"D:\kicad\share\kicad\footprints"

board = pcbnew.BOARD()

# Set Design Settings
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = pcbnew.FromMM(0.25)
ds.m_ViasMinSize = pcbnew.FromMM(0.8)
ds.m_ViasMinDrill = pcbnew.FromMM(0.4)

# ==============================================================================
# 1. PARSE NETLIST
# ==============================================================================
with open(netlist_file, "r", encoding="utf-8") as f:
    net_content = f.read()

net_section_start = net_content.find('(nets')
nets_text = net_content[net_section_start:]
net_matches = re.finditer(r'\t\t\(net\s+\(code "(\d+)"\)\s+\(name "([^"]+)"\)([\s\S]*?)\n\t\t\)', nets_text)

net_dict = {}
net_connections = {}
net_name_to_id = {}

for m in net_matches:
    code = int(m.group(1))
    name = m.group(2)
    body = m.group(3)
    nodes = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', body)
    
    net_item = pcbnew.NETINFO_ITEM(board, name)
    board.Add(net_item)
    net_dict[name] = net_item
    net_connections[name] = nodes
    net_name_to_id[name] = code

def find_net_for_pin(ref, pin_str):
    for net_name, nodes in net_connections.items():
        if (ref, pin_str) in nodes:
            return net_dict[net_name]
    return None

# ==============================================================================
# 2. FOOTPRINT CREATION & PLACEMENT
# ==============================================================================
def load_fp(lib_name, fp_name, ref, val):
    pretty_dir = os.path.join(footprints_base, lib_name + ".pretty")
    fp = pcbnew.FootprintLoad(pretty_dir, fp_name)
    if not fp:
        raise RuntimeError(f"Could not load footprint {lib_name}:{fp_name}")
    fp.SetReference(ref)
    fp.SetValue(val)
    return fp

def create_esp32_38pin_fp():
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference("U1")
    fp.SetValue("ESP32_NodeMCU_38P")
    
    # Left row: pins 1..19 at X = -12.7 mm
    for i in range(19):
        pad = pcbnew.PAD(fp)
        pad.SetNumber(str(i + 1))
        pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        pad.SetShape(pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.75), pcbnew.FromMM(1.75)))
        pad.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.0)))
        y = -22.86 + i * 2.54
        pad.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(-12.7), pcbnew.FromMM(y)))
        pad.SetLayerSet(pad.PTHMask())
        fp.Add(pad)
        
    # Right row: pins 20..38 at X = +12.7 mm
    for i in range(19):
        pin_num = 20 + i
        pad = pcbnew.PAD(fp)
        pad.SetNumber(str(pin_num))
        pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.75), pcbnew.FromMM(1.75)))
        pad.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.0)))
        y = -22.86 + i * 2.54
        pad.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(12.7), pcbnew.FromMM(y)))
        pad.SetLayerSet(pad.PTHMask())
        fp.Add(pad)
        
    outline_pts = [(-14.0, -25.4), (14.0, -25.4), (14.0, 25.4), (-14.0, 25.4), (-14.0, -25.4)]
    for k in range(len(outline_pts) - 1):
        line = pcbnew.PCB_SHAPE(fp)
        line.SetShape(pcbnew.SHAPE_T_SEGMENT)
        line.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(outline_pts[k][0]), pcbnew.FromMM(outline_pts[k][1])))
        line.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(outline_pts[k+1][0]), pcbnew.FromMM(outline_pts[k+1][1])))
        line.SetWidth(pcbnew.FromMM(0.15))
        line.SetLayer(pcbnew.F_SilkS)
        fp.Add(line)
        
    return fp

# Board Size: 135 mm x 100 mm (X: 10..145, Y: 5..105)
components_placement = [
    ("J_BAT", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BATTERY_12V_IN", 25.0, 25.0, 0),
    ("SW1", "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "MAIN_SW", 42.0, 25.0, 0),
    ("U_BUCK", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LM2596_BUCK", 25.0, 44.0, 0),
    ("SW2", "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "MOTOR_SW", 42.0, 44.0, 0),
    ("J_PV", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "PV_PANEL_20W", 25.0, 64.0, 0),
    ("J_INA1", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_PV", 25.0, 84.0, 0),
    ("J_INA2", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_BAT", 42.0, 84.0, 0),
    
    # Motor Drivers
    ("DRV1_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_L", 60.0, 25.0, 0),
    ("DRV1_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_R", 75.24, 25.0, 0),
    ("C1", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_35V", 83.0, 16.0, 90),
    ("J_MOT1", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "MOTOR1_AZ", 68.0, 12.0, 90),
    
    ("DRV2_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_L", 96.0, 25.0, 0),
    ("DRV2_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_R", 111.24, 25.0, 0),
    ("C2", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_35V", 119.0, 16.0, 90),
    ("J_MOT2", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "MOTOR2_EL", 104.0, 12.0, 90),
    
    # Bottom 4 LM393 LDR headers
    ("J_LDR_TL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TL", 60.0, 98.0, 90),
    ("J_LDR_TR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TR", 76.0, 98.0, 90),
    ("J_LDR_BL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BL", 92.0, 98.0, 90),
    ("J_LDR_BR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BR", 108.0, 98.0, 90),
    
    # Right side: TFT at X=131, SW_RST at X=120, DHT11 at X=120
    ("J_TFT", "Connector_PinHeader_2.54mm", "PinHeader_1x14_P2.54mm_Vertical", "ILI9341_TOUCH", 131.0, 48.0, 0),
    ("SW_RST", "Button_Switch_THT", "SW_PUSH_6mm", "SAFE_RST", 120.0, 75.0, 0),
    ("R_RST", "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "10k", 136.0, 75.0, 90),
    ("J_DHT11", "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "DHT11", 120.0, 92.0, 0),
    ("R_DHT", "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "4.7k", 136.0, 92.0, 90),
]

placed_fps = {}

for ref, lib, fp_name, val, px, py, rot in components_placement:
    fp = load_fp(lib, fp_name, ref, val)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    placed_fps[ref] = fp

u1_fp = create_esp32_38pin_fp()
u1_fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(80.0), pcbnew.FromMM(60.0)))
board.Add(u1_fp)
placed_fps["U1"] = u1_fp

for ref, fp in placed_fps.items():
    for pad in fp.Pads():
        p_num = pad.GetNumber()
        net = find_net_for_pin(ref, p_num)
        if net:
            pad.SetNet(net)

def get_pad_pos(ref, pin_str):
    fp = placed_fps[ref]
    for p in fp.Pads():
        if p.GetNumber() == pin_str:
            pos = p.GetPosition()
            return pos.x / 1e6, pos.y / 1e6
    raise ValueError(f"Pin {pin_str} not found on {ref}")

# ==============================================================================
# 3. HIGH-PERFORMANCE A* MAZE ROUTER (0.254 mm Resolution = 10 mil grid)
# ==============================================================================
class FastRouter:
    def __init__(self, x_min=10.0, y_min=5.0, x_max=145.0, y_max=105.0, res=0.254):
        self.x_min = x_min
        self.y_min = y_min
        self.res = res
        self.nx = int(math.ceil((x_max - x_min) / res)) + 1
        self.ny = int(math.ceil((y_max - y_min) / res)) + 1
        # Layer 0: F.Cu, Layer 1: B.Cu
        self.grid = [[ [0, 0] for _ in range(self.ny) ] for _ in range(self.nx)]
        
    def to_grid(self, x, y):
        gx = int(round((x - self.x_min) / self.res))
        gy = int(round((y - self.y_min) / self.res))
        return max(0, min(self.nx - 1, gx)), max(0, min(self.ny - 1, gy))
        
    def to_coord(self, gx, gy):
        return self.x_min + gx * self.res, self.y_min + gy * self.res

    def block_pad(self, x, y, keepout_radius, net_id):
        gx, gy = self.to_grid(x, y)
        gr = int(math.ceil(keepout_radius / self.res))
        for dx in range(-gr, gr + 1):
            for dy in range(-gr, gr + 1):
                dist = math.hypot(dx * self.res, dy * self.res)
                if dist <= keepout_radius:
                    nx, ny = gx + dx, gy + dy
                    if 0 <= nx < self.nx and 0 <= ny < self.ny:
                        if dx == 0 and dy == 0:
                            self.grid[nx][ny][0] = net_id
                            self.grid[nx][ny][1] = net_id
                        else:
                            self.grid[nx][ny][0] = -net_id
                            self.grid[nx][ny][1] = -net_id

    def route(self, x1, y1, x2, y2, net_id, width_mm=0.25, preferred_layer=0):
        start_gx, start_gy = self.to_grid(x1, y1)
        end_gx, end_gy = self.to_grid(x2, y2)
        
        if (start_gx, start_gy) == (end_gx, end_gy):
            return []

        h0 = math.hypot(start_gx - end_gx, start_gy - end_gy) * 1.05
        open_set = [
            (h0, 0.0, start_gx, start_gy, preferred_layer),
            (h0 + 1.0, 1.0, start_gx, start_gy, 1 - preferred_layer)
        ]
        
        best_g = {}
        best_g[(start_gx, start_gy, preferred_layer)] = 0.0
        best_g[(start_gx, start_gy, 1 - preferred_layer)] = 1.0
        
        came_from = {}
        found_end = None
        max_iter = 400000
        count = 0
        
        while open_set and count < max_iter:
            count += 1
            f, g, gx, gy, layer = heapq.heappop(open_set)
            
            if (gx, gy) == (end_gx, end_gy):
                found_end = (gx, gy, layer)
                break
                
            if g > best_g.get((gx, gy, layer), 1e9):
                continue
                
            # 4 Direction Steps
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                nx, ny = gx + dx, gy + dy
                if 0 <= nx < self.nx and 0 <= ny < self.ny:
                    cell_val = self.grid[nx][ny][layer]
                    if cell_val == 0 or abs(cell_val) == net_id or (nx, ny) == (end_gx, end_gy):
                        step_cost = 1.0
                        if layer == 0 and dy != 0:
                            step_cost = 1.15
                        elif layer == 1 and dx != 0:
                            step_cost = 1.15
                            
                        new_g = g + step_cost
                        if new_g < best_g.get((nx, ny, layer), 1e9):
                            best_g[(nx, ny, layer)] = new_g
                            came_from[(nx, ny, layer)] = (gx, gy, layer)
                            h = math.hypot(nx - end_gx, ny - end_gy) * 1.05
                            heapq.heappush(open_set, (new_g + h, new_g, nx, ny, layer))
                            
            # Via transition (switch layer)
            other_layer = 1 - layer
            # Via requires clear space on other layer (±1 cell)
            is_endpoint = ((gx, gy) == (start_gx, start_gy) or (gx, gy) == (end_gx, end_gy))
            can_via = False
            if is_endpoint:
                can_via = True
            else:
                can_via = True
                for vdx in [-1, 0, 1]:
                    for vdy in [-1, 0, 1]:
                        vx, vy = gx + vdx, gy + vdy
                        if 0 <= vx < self.nx and 0 <= vy < self.ny:
                            v_cell = self.grid[vx][vy][other_layer]
                            if v_cell != 0 and abs(v_cell) != net_id:
                                can_via = False
                                break
                    if not can_via:
                        break
                        
            if can_via:
                via_cost = 4.0
                new_g = g + via_cost
                if new_g < best_g.get((gx, gy, other_layer), 1e9):
                    best_g[(gx, gy, other_layer)] = new_g
                    came_from[(gx, gy, other_layer)] = (gx, gy, layer)
                    h = math.hypot(gx - end_gx, gy - end_gy) * 1.05
                    heapq.heappush(open_set, (new_g + h, new_g, gx, gy, other_layer))
                    
        if not found_end:
            return None
            
        curr = found_end
        path = [curr]
        while curr in came_from:
            curr = came_from[curr]
            path.append(curr)
        path.reverse()
        
        # Mark path in grid
        for idx, (px, py, pl) in enumerate(path):
            is_via = (idx > 0 and pl != path[idx-1][2]) or (idx < len(path)-1 and pl != path[idx+1][2])
            
            if is_via:
                # Mark via on both layers
                for mark_l in [0, 1]:
                    for bx in [-1, 0, 1]:
                        for by in [-1, 0, 1]:
                            nx, ny = px + bx, py + by
                            if 0 <= nx < self.nx and 0 <= ny < self.ny:
                                if self.grid[nx][ny][mark_l] == 0:
                                    self.grid[nx][ny][mark_l] = net_id
            else:
                # Mark track on its own layer (±1 cell gives 0.508mm track pitch = 0.258mm clearance > 0.20mm!)
                for bx in [-1, 0, 1]:
                    for by in [-1, 0, 1]:
                        nx, ny = px + bx, py + by
                        if 0 <= nx < self.nx and 0 <= ny < self.ny:
                            if self.grid[nx][ny][pl] == 0:
                                self.grid[nx][ny][pl] = net_id
                            
        return path

router = FastRouter(10.0, 5.0, 145.0, 105.0, res=0.254)

# ==============================================================================
# BLOCK PADS WITH EXACT DRC-SAFE KEEPOUT RADII
# ==============================================================================
# Standard THT header: 1.75mm pad diameter -> 1.18mm keepout (blocks cell 4, leaves cell 5 open at 1.27mm!)
# MKDS Phoenix block: 2.40mm pad diameter -> 1.60mm keepout
# Resistors & Buttons: 1.85mm pad diameter -> 1.20mm keepout
# Capacitors: 2.00mm pad diameter -> 1.30mm keepout
# ESP32 U1: 1.75mm pad diameter -> 1.18mm keepout
for ref, fp in placed_fps.items():
    for pad in fp.Pads():
        p_num = pad.GetNumber()
        net = find_net_for_pin(ref, p_num)
        net_id = net_name_to_id[net.GetNetname()] if net else 9999
        pos = pad.GetPosition()
        px = pos.x / 1e6
        py = pos.y / 1e6
        
        if ref in ["J_BAT", "J_PV"]:
            pad_radius = 1.60
        elif ref in ["C1", "C2"]:
            pad_radius = 1.30
        elif ref in ["R_RST", "R_DHT", "SW_RST"]:
            pad_radius = 1.20
        else:
            pad_radius = 1.18
            
        router.block_pad(px, py, pad_radius, net_id)

# Block mounting holes (3.2mm drill -> 2.2mm keepout)
m_holes = [(16.0, 11.0), (139.0, 11.0), (16.0, 99.0), (139.0, 99.0)]
for hx, hy in m_holes:
    router.block_pad(hx, hy, 2.2, 9999)

def commit_path(path, net_item, track_w):
    if not path:
        return
    segments = []
    current_start = path[0]
    for idx in range(1, len(path)):
        prev = path[idx - 1]
        curr = path[idx]
        if curr[2] != prev[2]:
            segments.append((current_start, prev))
            # Place via only if not directly on start or end pad
            if prev[:2] != path[0][:2] and prev[:2] != path[-1][:2]:
                vx, vy = router.to_coord(prev[0], prev[1])
                via = pcbnew.PCB_VIA(board)
                via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(vx), pcbnew.FromMM(vy)))
                via.SetWidth(pcbnew.FromMM(0.8))
                via.SetDrill(pcbnew.FromMM(0.4))
                via.SetNet(net_item)
                board.Add(via)
            current_start = curr
        elif idx > 1:
            prev_dir = (prev[0] - path[idx-2][0], prev[1] - path[idx-2][1])
            curr_dir = (curr[0] - prev[0], curr[1] - prev[1])
            if prev_dir != curr_dir:
                segments.append((current_start, prev))
                current_start = prev
    segments.append((current_start, path[-1]))
    
    for seg in segments:
        c1_x, c1_y = router.to_coord(seg[0][0], seg[0][1])
        c2_x, c2_y = router.to_coord(seg[1][0], seg[1][1])
        layer = pcbnew.F_Cu if seg[0][2] == 0 else pcbnew.B_Cu
        
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(c1_x), pcbnew.FromMM(c1_y)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(c2_x), pcbnew.FromMM(c2_y)))
        t.SetWidth(pcbnew.FromMM(track_w))
        t.SetLayer(layer)
        t.SetNet(net_item)
        board.Add(t)

# ==============================================================================
# 4. EXPLICIT ROUTING FOR SHARED TFT SPI JUMPERS (RIGHT-SIDE OF J_TFT)
# ==============================================================================
def add_direct_track(x1, y1, x2, y2, layer, w, net_name):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
    t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
    t.SetWidth(pcbnew.FromMM(w))
    t.SetLayer(layer)
    if net_name in net_dict:
        t.SetNet(net_dict[net_name])
    board.Add(t)

p7_x, p7_y = get_pad_pos("J_TFT", "7")
p10_x, p10_y = get_pad_pos("J_TFT", "10")
add_direct_track(p7_x, p7_y, 134.5, p7_y, pcbnew.B_Cu, 0.25, "/SPI_SCK")
add_direct_track(134.5, p7_y, 134.5, p10_y, pcbnew.B_Cu, 0.25, "/SPI_SCK")
add_direct_track(134.5, p10_y, p10_x, p10_y, pcbnew.B_Cu, 0.25, "/SPI_SCK")

p6_x, p6_y = get_pad_pos("J_TFT", "6")
p12_x, p12_y = get_pad_pos("J_TFT", "12")
add_direct_track(p6_x, p6_y, 136.0, p6_y, pcbnew.B_Cu, 0.25, "/SPI_MOSI")
add_direct_track(136.0, p6_y, 136.0, p12_y, pcbnew.B_Cu, 0.25, "/SPI_MOSI")
add_direct_track(136.0, p12_y, p12_x, p12_y, pcbnew.B_Cu, 0.25, "/SPI_MOSI")

p9_x, p9_y = get_pad_pos("J_TFT", "9")
p13_x, p13_y = get_pad_pos("J_TFT", "13")
add_direct_track(p9_x, p9_y, 137.5, p9_y, pcbnew.B_Cu, 0.25, "/SPI_MISO")
add_direct_track(137.5, p9_y, 137.5, p13_y, pcbnew.B_Cu, 0.25, "/SPI_MISO")
add_direct_track(137.5, p13_y, p13_x, p13_y, pcbnew.B_Cu, 0.25, "/SPI_MISO")

print("Added dedicated right-side SPI jumpers for J_TFT.")

# Block the right side of J_TFT jumpers in the router grid (CORRECT TO_GRID MAPPING)
min_jump_y = min(p6_y, p7_y, p9_y) - 1.0
max_jump_y = max(p10_y, p12_y, p13_y) + 1.0
for j_x in [134.5, 136.0, 137.5]:
    gx, _ = router.to_grid(j_x, 50.0)
    for yy in range(int(round(min_jump_y / 0.254)), int(round(max_jump_y / 0.254)) + 1):
        _, gy = router.to_grid(50.0, yy * 0.254)
        for bx in [-1, 0, 1]:
            for by in [-1, 0, 1]:
                nx, ny = gx + bx, gy + by
                if 0 <= nx < router.nx and 0 <= ny < router.ny:
                    router.grid[nx][ny][1] = 9999

# ==============================================================================
# 5. ROUTE ALL OTHER NETS VIA A* PATHFINDER
# ==============================================================================
nets_to_route = [
    ("/BAT_RAW_POS", 0.5),
    ("/+12V_MAIN", 0.5),
    ("/+12V_MOT", 0.5),
    ("/+5V", 0.4),
    ("/PV_POS", 0.5),
    
    # Motor Phases
    ("/M1_1A", 0.4), ("/M1_1B", 0.4), ("/M1_2A", 0.4), ("/M1_2B", 0.4),
    ("/M2_1A", 0.4), ("/M2_1B", 0.4), ("/M2_2A", 0.4), ("/M2_2B", 0.4),
    
    # Motor Control
    ("/M1_STEP", 0.25), ("/M1_DIR", 0.25),
    ("/M2_STEP", 0.25), ("/M2_DIR", 0.25),
    ("/TMC_EN", 0.25),
    
    # SPI Bus to Display (left-side of J_TFT)
    ("/SPI_MOSI", 0.25), ("/SPI_MISO", 0.25), ("/SPI_SCK", 0.25),
    ("/TFT_CS", 0.25), ("/TOUCH_CS", 0.25), ("/TFT_RST", 0.25), ("/TFT_DC", 0.25), ("/TFT_BL", 0.25),
    
    # I2C Bus
    ("/I2C_SDA", 0.25), ("/I2C_SCL", 0.25),
    
    # Sensors AO & Peripheral
    ("/LDR_TL", 0.25), ("/LDR_TR", 0.25), ("/LDR_BL", 0.25), ("/LDR_BR", 0.25),
    ("/BTN_RESTART", 0.25), ("/DHT_DATA", 0.25),
    
    # 3.3V Power Rail
    ("/+3V3", 0.35),
]

def build_mst_edges(nodes, net_name):
    filtered = []
    for r, p in nodes:
        if net_name == "/SPI_MOSI" and r == "J_TFT" and p == "12": continue
        if net_name == "/SPI_SCK"  and r == "J_TFT" and p == "10": continue
        if net_name == "/SPI_MISO" and r == "J_TFT" and p == "13": continue
        filtered.append((r, p))
        
    coords = [get_pad_pos(r, p) for r, p in filtered]
    connected = [0]
    unconnected = list(range(1, len(filtered)))
    edges = []
    
    while unconnected:
        best_dist = 1e9
        best_edge = None
        for u in connected:
            for v in unconnected:
                d = math.hypot(coords[u][0] - coords[v][0], coords[u][1] - coords[v][1])
                if d < best_dist:
                    best_dist = d
                    best_edge = (u, v)
        u, v = best_edge
        edges.append((filtered[u], filtered[v]))
        connected.append(v)
        unconnected.remove(v)
    return edges

routed_count = 0
failed_count = 0

for net_name, track_w in nets_to_route:
    if net_name not in net_connections or net_name not in net_dict:
        continue
    nodes = net_connections[net_name]
    if len(nodes) < 2:
        continue
    
    net_id = net_name_to_id[net_name]
    net_item = net_dict[net_name]
    
    edges = build_mst_edges(nodes, net_name)
    
    for (r1, p1), (r2, p2) in edges:
        x1, y1 = get_pad_pos(r1, p1)
        x2, y2 = get_pad_pos(r2, p2)
        
        path = router.route(x1, y1, x2, y2, net_id, track_w)
        if not path:
            print(f"  WARNING: Route failed for {net_name} ({r1}:{p1} to {r2}:{p2})")
            failed_count += 1
            continue
            
        commit_path(path, net_item, track_w)
        routed_count += 1

print(f"Router Summary: {routed_count} succeeded, {failed_count} failed.")

# ==============================================================================
# 6. BOARD OUTLINE & MOUNTING HOLES
# ==============================================================================
outline_box = [
    (10.0, 5.0), (145.0, 5.0), (145.0, 105.0), (10.0, 105.0), (10.0, 5.0)
]
for k in range(len(outline_box) - 1):
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(outline_box[k][0]), pcbnew.FromMM(outline_box[k][1])))
    seg.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(outline_box[k+1][0]), pcbnew.FromMM(outline_box[k+1][1])))
    seg.SetWidth(pcbnew.FromMM(0.15))
    seg.SetLayer(pcbnew.Edge_Cuts)
    board.Add(seg)

for idx, (hx, hy) in enumerate(m_holes):
    fp_h = pcbnew.FOOTPRINT(board)
    fp_h.SetReference(f"H{idx+1}")
    fp_h.SetValue("MountingHole_3.2mm")
    pad_h = pcbnew.PAD(fp_h)
    pad_h.SetNumber("1")
    pad_h.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    pad_h.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad_h.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(3.2), pcbnew.FromMM(3.2)))
    pad_h.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(3.2), pcbnew.FromMM(3.2)))
    pad_h.SetPosition(pcbnew.VECTOR2I(0, 0))
    pad_h.SetLayerSet(pad_h.PTHMask())
    fp_h.Add(pad_h)
    fp_h.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(hx), pcbnew.FromMM(hy)))
    board.Add(fp_h)

# ==============================================================================
# 7. SILKSCREEN TEXT (CLEAR OF PADS)
# ==============================================================================
def add_silk_text(text_str, x, y, size_mm=1.5):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text_str)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size_mm), pcbnew.FromMM(size_mm)))
    t.SetLayer(pcbnew.F_SilkS)
    board.Add(t)

add_silk_text("SOLAR TRACKER ESP32 DUAL-AXIS", 45.0, 8.5, 2.0)
add_silk_text("BATTERY 12V", 25.0, 31.0, 1.2)
add_silk_text("MAIN SW", 42.0, 31.0, 1.2)
add_silk_text("LM2596 BUCK", 25.0, 52.0, 1.2)
add_silk_text("MOT SW", 42.0, 52.0, 1.2)
add_silk_text("PV PANEL 20W", 25.0, 71.0, 1.2)
add_silk_text("INA_PV", 25.0, 93.0, 1.2)
add_silk_text("INA_BAT", 42.0, 93.0, 1.2)
add_silk_text("MOTOR1_AZ", 68.0, 7.5, 1.2)
add_silk_text("MOTOR2_EL", 104.0, 7.5, 1.2)
add_silk_text("LDR_TL", 60.0, 103.5, 1.2)
add_silk_text("LDR_TR", 76.0, 103.5, 1.2)
add_silk_text("LDR_BL", 92.0, 103.5, 1.2)
add_silk_text("LDR_BR", 108.0, 103.5, 1.2)
add_silk_text("ILI9341 & TOUCH", 131.0, 70.0, 1.2)
add_silk_text("SAFE RESTART", 120.0, 81.5, 1.2)
add_silk_text("DHT11", 120.0, 98.0, 1.2)

# ==============================================================================
# 8. SOLID GROUND PLANE (GND COPPER POUR ZONES)
# ==============================================================================
if "/GND" in net_dict:
    gnd_net = net_dict["/GND"]
    
    zone_b = pcbnew.ZONE(board)
    zone_b.SetLayer(pcbnew.B_Cu)
    zone_b.SetNet(gnd_net)
    zone_b.SetLocalClearance(pcbnew.FromMM(0.25))
    zone_b.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    zone_b.SetThermalReliefGap(pcbnew.FromMM(0.25))
    zone_b.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.35))
    
    b_outline = pcbnew.SHAPE_LINE_CHAIN()
    b_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(6.0))
    b_outline.Append(pcbnew.FromMM(144.0), pcbnew.FromMM(6.0))
    b_outline.Append(pcbnew.FromMM(144.0), pcbnew.FromMM(104.0))
    b_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(104.0))
    b_outline.SetClosed(True)
    zone_b.AddPolygon(b_outline)
    board.Add(zone_b)
    
    zone_f = pcbnew.ZONE(board)
    zone_f.SetLayer(pcbnew.F_Cu)
    zone_f.SetNet(gnd_net)
    zone_f.SetLocalClearance(pcbnew.FromMM(0.25))
    zone_f.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    zone_f.SetThermalReliefGap(pcbnew.FromMM(0.25))
    zone_f.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.35))
    
    f_outline = pcbnew.SHAPE_LINE_CHAIN()
    f_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(6.0))
    f_outline.Append(pcbnew.FromMM(144.0), pcbnew.FromMM(6.0))
    f_outline.Append(pcbnew.FromMM(144.0), pcbnew.FromMM(104.0))
    f_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(104.0))
    f_outline.SetClosed(True)
    zone_f.AddPolygon(f_outline)
    board.Add(zone_f)
    print("Added GND Copper Pour Zones on Top and Bottom layers.")

board.Save(pcb_file)
print("SUCCESS: Saved clean routed PCB to:", pcb_file)
