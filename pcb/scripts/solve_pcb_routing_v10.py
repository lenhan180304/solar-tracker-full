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

# Set KiCad Board Design Settings
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = pcbnew.FromMM(0.25)
ds.m_ViasMinSize = pcbnew.FromMM(0.8)
ds.m_ViasMinDrill = pcbnew.FromMM(0.4)

# ==============================================================================
# 1. PARSE NETLIST (KiCad 10 format)
# ==============================================================================
with open(netlist_file, "r", encoding="utf-8") as f:
    net_content = f.read()

net_section_start = net_content.find('(nets')
nets_text = net_content[net_section_start:]
net_matches = re.finditer(r'\(net\s+\(code "(\d+)"\)\s+\(name "([^"]+)"\)([\s\S]*?)(?=\n\s*\(net|\n\s*\)\s*\Z)', nets_text)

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
        
    # Silkscreen outline
    outline_pts = [(-10.5, -24.0), (10.5, -24.0), (10.5, 24.0), (-10.5, 24.0), (-10.5, -24.0)]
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
# 4 Dominoes arranged in a straight vertical line from bottom to top (Y: 86 -> 66 -> 46 -> 26)
components_placement = [
    # 1. 4 DOMINOES (Left edge at X = 25.0)
    # Bottom: J_PV -> J_BAT -> J_BUCK_IN -> J_BUCK_OUT (Top)
    # Rotated 90 deg: Pin 1 (positive) is at bottom (Y), Pin 2 (GND) is at top (Y-5.08)
    ("J_BUCK_OUT", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BUCK_5V_OUT", 25.0, 26.0, 90),
    ("J_BUCK_IN",  "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BUCK_12V_IN", 25.0, 46.0, 90),
    ("J_BAT",      "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BAT_12V_IN", 25.0, 66.0, 90),
    ("J_PV",       "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "PV_20W_IN", 25.0, 86.0, 90),

    # 2. 2x INA219 HEADERS (HORIZONTAL: rot=90 -> Pin 1 to 6 from left to right: VIN+, VIN-, SDA, SCL, GND, VCC)
    ("J_INA2", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_BAT", 38.0, 66.0, 90),
    ("J_INA1", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_PV",  38.0, 86.0, 90),

    # 3. MOTOR DRIVERS & JST-XH 4-PIN CONNECTORS (Top Section, Y=20.0)
    ("DRV1_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_L", 56.0, 20.0, 0),
    ("DRV1_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_R", 71.24, 20.0, 0),
    ("C1",     "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_50V", 78.0, 12.0, 90),
    ("J_MOT1", "Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "MOTOR1_AZ_XH4P", 60.0, 12.0, 0),

    ("DRV2_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_L", 94.0, 20.0, 0),
    ("DRV2_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_R", 109.24, 20.0, 0),
    ("C2",     "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_50V", 116.0, 12.0, 90),
    ("J_MOT2", "Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "MOTOR2_EL_XH4P", 98.0, 12.0, 0),

    # 4. BOTTOM 4 LM393 LDR HEADERS (Y=98.0)
    ("J_LDR_TL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TL", 60.0, 98.0, 90),
    ("J_LDR_TR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TR", 76.0, 98.0, 90),
    ("J_LDR_BL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BL", 92.0, 98.0, 90),
    ("J_LDR_BR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BR", 108.0, 98.0, 90),

    # 5. RIGHT SIDE PERIPHERALS: TFT at X=131, SW_RST at X=120, DHT11 at X=120 (NO R_DHT!)
    ("J_TFT",   "Connector_PinHeader_2.54mm", "PinHeader_1x14_P2.54mm_Vertical", "ILI9341_TOUCH", 131.0, 48.0, 0),
    ("SW_RST",  "Button_Switch_THT", "SW_PUSH_6mm", "SAFE_RST", 120.0, 75.0, 0),
    ("R_RST",   "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "10k", 136.0, 75.0, 90),
    ("J_DHT11", "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "DHT11", 120.0, 92.0, 0),
]

placed_fps = {}

for ref, lib, fp_name, val, px, py, rot in components_placement:
    fp = load_fp(lib, fp_name, ref, val)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    placed_fps[ref] = fp

u1_fp = create_esp32_38pin_fp()
u1_fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(80.0), pcbnew.FromMM(66.0)))
board.Add(u1_fp)
placed_fps["U1"] = u1_fp

# Assign nets to pads
for ref, fp in placed_fps.items():
    for pad in fp.Pads():
        p_num = pad.GetNumber()
        net = find_net_for_pin(ref, p_num)
        if net:
            pad.SetNet(net)
            if net.GetNetname() == "/GND" and ref == "U1":
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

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
        self.power_restricted = [[ False for _ in range(self.ny) ] for _ in range(self.nx)]
        
    def to_grid(self, x, y):
        gx = int(round((x - self.x_min) / self.res))
        gy = int(round((y - self.y_min) / self.res))
        return max(0, min(self.nx - 1, gx)), max(0, min(self.ny - 1, gy))
        
    def to_coord(self, gx, gy):
        return self.x_min + gx * self.res, self.y_min + gy * self.res

    def block_pad(self, x, y, keepout_radius, net_id, power_radius=None):
        max_r = max(keepout_radius, power_radius if power_radius else 0)
        gx, gy = self.to_grid(x, y)
        gr = int(math.ceil((max_r + self.res) / self.res))
        
        for dx in range(-gr, gr + 1):
            for dy in range(-gr, gr + 1):
                nx, ny = gx + dx, gy + dy
                if 0 <= nx < self.nx and 0 <= ny < self.ny:
                    cx, cy = self.to_coord(nx, ny)
                    dist = math.hypot(cx - x, cy - y)
                    if dist <= keepout_radius:
                        if dist < 0.20:
                            self.grid[nx][ny][0] = net_id
                            self.grid[nx][ny][1] = net_id
                        else:
                            self.grid[nx][ny][0] = -net_id
                            self.grid[nx][ny][1] = -net_id
                    elif power_radius and dist <= power_radius:
                        self.power_restricted[nx][ny] = True

    def route(self, x1, y1, x2, y2, net_id, width_mm=0.25, preferred_layer=0):
        sx, sy = self.to_grid(x1, y1)
        tx, ty = self.to_grid(x2, y2)
        
        is_power = (width_mm >= 0.40)
        
        # Priority Queue: (f_score, cost, gx, gy, layer, path)
        open_set = []
        h_start = math.hypot(sx - tx, sy - ty)
        heapq.heappush(open_set, (h_start, 0.0, sx, sy, preferred_layer, [(sx, sy, preferred_layer)]))
        
        g_score = {}
        g_score[(sx, sy, preferred_layer)] = 0.0
        
        target_cells = set()
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                nx, ny = tx + dx, ty + dy
                if 0 <= nx < self.nx and 0 <= ny < self.ny:
                    cell_val = self.grid[nx][ny][0]
                    if abs(cell_val) == net_id:
                        target_cells.add((nx, ny))
        target_cells.add((tx, ty))

        max_iter = 150000
        iters = 0
        best_path = None
        
        while open_set and iters < max_iter:
            iters += 1
            f, cost, cx, cy, clayer, path = heapq.heappop(open_set)
            
            if (cx, cy) in target_cells:
                best_path = path
                break
                
            state = (cx, cy, clayer)
            if cost > g_score.get(state, 1e9):
                continue
                
            # Try 4 directions on same layer
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < self.nx and 0 <= ny < self.ny:
                    occ = self.grid[nx][ny][clayer]
                    
                    if is_power and self.power_restricted[nx][ny] and abs(occ) != net_id:
                        continue
                        
                    if occ != 0 and abs(occ) != net_id:
                        continue
                        
                    move_cost = 1.0
                    if clayer != preferred_layer:
                        move_cost += 0.2
                    if len(path) >= 2:
                        p_dx = cx - path[-2][0]
                        p_dy = cy - path[-2][1]
                        if (dx, dy) != (p_dx, p_dy):
                            move_cost += 0.4
                            
                    new_g = cost + move_cost
                    next_state = (nx, ny, clayer)
                    if new_g < g_score.get(next_state, 1e9):
                        g_score[next_state] = new_g
                        h = math.hypot(nx - tx, ny - ty)
                        heapq.heappush(open_set, (new_g + h, new_g, nx, ny, clayer, path + [(nx, ny, clayer)]))
                        
            # Try Layer Switch (Via)
            nlayer = 1 - clayer
            occ_other = self.grid[cx][cy][nlayer]
            can_via = (occ_other == 0 or abs(occ_other) == net_id)
            if can_via and is_power and self.power_restricted[cx][cy] and abs(occ_other) != net_id:
                can_via = False
                
            if can_via and (cx, cy) not in target_cells and (cx, cy) != (sx, sy):
                via_cost = 8.0
                new_g = cost + via_cost
                next_state = (cx, cy, nlayer)
                if new_g < g_score.get(next_state, 1e9):
                    g_score[next_state] = new_g
                    h = math.hypot(cx - tx, cy - ty)
                    heapq.heappush(open_set, (new_g + h, new_g, cx, cy, nlayer, path + [(cx, cy, nlayer)]))

        if not best_path:
            return None
            
        # Commit route to grid
        via_coords = []
        for i in range(1, len(best_path)):
            if best_path[i][2] != best_path[i-1][2]:
                via_coords.append((best_path[i][0], best_path[i][1]))
                
        for gx, gy, l in best_path:
            is_endpoint = (gx, gy) in target_cells or math.hypot(gx - sx, gy - sy) < 2
            clearance_cells = 1 if is_endpoint else (2 if is_power else 1)
            for dx in range(-clearance_cells, clearance_cells + 1):
                for dy in range(-clearance_cells, clearance_cells + 1):
                    nx, ny = gx + dx, gy + dy
                    if 0 <= nx < self.nx and 0 <= ny < self.ny:
                        if self.grid[nx][ny][l] == 0:
                            self.grid[nx][ny][l] = net_id
                            
        # Via safety margin: mark both layers as blocked
        for vx, vy in via_coords:
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    nx, ny = vx + dx, vy + dy
                    if 0 <= nx < self.nx and 0 <= ny < self.ny:
                        self.grid[nx][ny][0] = net_id
                        self.grid[nx][ny][1] = net_id
                        
        return best_path

router = FastRouter(10.0, 5.0, 145.0, 105.0, 0.254)

# Block all component pads
for ref, fp in placed_fps.items():
    for pad in fp.Pads():
        p_num = pad.GetNumber()
        net = find_net_for_pin(ref, p_num)
        net_id = net_name_to_id[net.GetNetname()] if net else 9999
        pos = pad.GetPosition()
        px = pos.x / 1e6
        py = pos.y / 1e6
        
        is_rect = (pad.GetShape() == pcbnew.PAD_SHAPE_RECT)
        
        if ref in ["J_BAT", "J_PV", "J_BUCK_IN", "J_BUCK_OUT"]:
            pad_radius = 2.65
            p_radius = 2.80
        elif ref in ["C1", "C2"]:
            pad_radius = 1.55
            p_radius = 1.70
        elif ref in ["SW_RST"]:
            pad_radius = 1.80
            p_radius = 1.95
        elif ref in ["R_RST"]:
            pad_radius = 1.35
            p_radius = 1.50
        elif ref in ["J_MOT1", "J_MOT2"]: # JST-XH 4P
            pad_radius = 1.55
            p_radius = 1.70
        else: # Standard 1.70mm headers & ESP32
            if is_rect:
                pad_radius = 1.65
                p_radius = 1.80
            else:
                pad_radius = 1.22
                p_radius = 1.35
            
        router.block_pad(px, py, pad_radius, net_id, power_radius=p_radius)

# Block mounting holes (3.2mm drill -> 2.6mm keepout)
m_holes = [(16.0, 11.0), (139.0, 11.0), (16.0, 99.0), (139.0, 99.0)]
for hx, hy in m_holes:
    router.block_pad(hx, hy, 2.6, 9999)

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
# 4. ROUTE ALL NETS
# ==============================================================================
nets_to_route = [
    # Power Nets
    ("/+12V_BAT", 0.5),
    ("/BAT_LOAD", 0.5),
    ("/+5V", 0.4),
    ("/PV_POS", 0.5),
    
    # Motor Phases (JST-XH 4P)
    ("/M1_1A", 0.4), ("/M1_1B", 0.4), ("/M1_2A", 0.4), ("/M1_2B", 0.4),
    ("/M2_1A", 0.4), ("/M2_1B", 0.4), ("/M2_2A", 0.4), ("/M2_2B", 0.4),
    
    # Motor Control
    ("/M1_STEP", 0.25), ("/M1_DIR", 0.25),
    ("/M2_STEP", 0.25), ("/M2_DIR", 0.25),
    ("/TMC_EN", 0.25),
    
    # SPI Bus to Display
    ("/SPI_MOSI", 0.25), ("/SPI_MISO", 0.25), ("/SPI_SCK", 0.25),
    ("/TFT_CS", 0.25), ("/TOUCH_CS", 0.25), ("/TFT_RST", 0.25), ("/TFT_DC", 0.25), ("/TFT_BL", 0.25),
    
    # I2C Bus to Horizontal INA219 headers
    ("/I2C_SDA", 0.25), ("/I2C_SCL", 0.25),
    
    # Sensors AO & Peripheral
    ("/LDR_TL", 0.25), ("/LDR_TR", 0.25), ("/LDR_BL", 0.25), ("/LDR_BR", 0.25),
    ("/BTN_RESTART", 0.25), ("/DHT_DATA", 0.25),
    
    # 3.3V Power Rail
    ("/+3V3", 0.35),
]

def build_mst_edges(nodes, net_name):
    coords = [get_pad_pos(r, p) for r, p in nodes]
    connected = [0]
    unconnected = list(range(1, len(nodes)))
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
        edges.append((nodes[u], nodes[v]))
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
# 5. BOARD OUTLINE & MOUNTING HOLES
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
    fp_h.Reference().SetVisible(False)
    fp_h.Value().SetVisible(False)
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
# 6. SILKSCREEN TEXT (PLACED IN CLEAR OPEN AREAS)
# ==============================================================================
def add_silk_text(text_str, x, y, size_mm=1.2):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text_str)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size_mm), pcbnew.FromMM(size_mm)))
    t.SetLayer(pcbnew.F_SilkS)
    board.Add(t)

add_silk_text("SOLAR TRACKER ESP32 DUAL-AXIS", 42.0, 7.5, 1.6)
add_silk_text("BUCK_5V", 13.0, 26.0, 1.0)
add_silk_text("BUCK_12V", 13.0, 46.0, 1.0)
add_silk_text("BAT_12V", 13.0, 66.0, 1.0)
add_silk_text("PV_20W", 14.0, 86.0, 1.0)
add_silk_text("INA_BAT", 40.0, 71.0, 1.0)
add_silk_text("INA_PV", 40.0, 91.0, 1.0)
add_silk_text("M1_AZ_XH4P", 60.0, 6.5, 1.0)
add_silk_text("M2_EL_XH4P", 98.0, 6.5, 1.0)
add_silk_text("LDR_TL", 60.0, 103.0, 1.0)
add_silk_text("LDR_TR", 76.0, 103.0, 1.0)
add_silk_text("LDR_BL", 92.0, 103.0, 1.0)
add_silk_text("LDR_BR", 108.0, 103.0, 1.0)
add_silk_text("ILI9341_TFT", 130.0, 38.0, 1.0)
add_silk_text("SAFE_RST", 112.0, 75.0, 1.0)
add_silk_text("DHT11", 113.0, 92.0, 1.0)

# ==============================================================================
# 7. SOLID GROUND PLANE (GND COPPER POUR ZONES)
# ==============================================================================
if "/GND" in net_dict:
    gnd_net = net_dict["/GND"]
    
    zone_b = pcbnew.ZONE(board)
    zone_b.SetLayer(pcbnew.B_Cu)
    zone_b.SetNet(gnd_net)
    zone_b.SetLocalClearance(pcbnew.FromMM(0.20))
    zone_b.SetMinThickness(pcbnew.FromMM(0.20))
    zone_b.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    zone_b.SetThermalReliefGap(pcbnew.FromMM(0.25))
    zone_b.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.30))
    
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
    zone_f.SetLocalClearance(pcbnew.FromMM(0.20))
    zone_f.SetMinThickness(pcbnew.FromMM(0.20))
    zone_f.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    zone_f.SetThermalReliefGap(pcbnew.FromMM(0.25))
    zone_f.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.30))
    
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
