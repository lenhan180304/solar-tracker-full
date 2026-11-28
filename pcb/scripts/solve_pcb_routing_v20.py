import pcbnew
import os
import math
import heapq
import re
import shutil

target_dirs = [
    r"c:\Users\Admin\Downloads\solar_tracker_wifi\solar_dashboard_demo",
    r"C:\Users\Admin\Downloads\vemachpcb\machpcb"
]

primary_dir = target_dirs[0]
pcb_file = os.path.join(primary_dir, "machpcb.kicad_pcb")
netlist_file = os.path.join(primary_dir, "machpcb.net")
footprints_base = r"D:\kicad\share\kicad\footprints"

board = pcbnew.BOARD()

# KiCad 10 Design Rules & Settings
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = pcbnew.FromMM(0.25)
ds.m_ViasMinSize = pcbnew.FromMM(0.8)

# ==============================================================================
# 1. PARSE NETLIST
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
# 2. FOOTPRINT CREATION & PLACEMENT (100x100 mm BOARD)
# ==============================================================================
def load_fp(lib_name, fp_name, ref, val):
    pretty_dir = os.path.join(footprints_base, lib_name + ".pretty")
    fp = pcbnew.FootprintLoad(pretty_dir, fp_name)
    if not fp:
        raise RuntimeError(f"Could not load footprint {lib_name}:{fp_name}")
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.Value().SetVisible(False)
    fp.Reference().SetVisible(False)
    return fp

def create_esp32_38pin_fp():
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference("U1")
    fp.SetValue("ESP32_NodeMCU_38P")
    fp.Value().SetVisible(False)
    fp.Reference().SetVisible(False)
    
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
        
    outline_pts = [(-10.5, -22.0), (10.5, -22.0), (10.5, 22.0), (-10.5, 22.0), (-10.5, -22.0)]
    for k in range(len(outline_pts) - 1):
        line = pcbnew.PCB_SHAPE(fp)
        line.SetShape(pcbnew.SHAPE_T_SEGMENT)
        line.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(outline_pts[k][0]), pcbnew.FromMM(outline_pts[k][1])))
        line.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(outline_pts[k+1][0]), pcbnew.FromMM(outline_pts[k+1][1])))
        line.SetWidth(pcbnew.FromMM(0.15))
        line.SetLayer(pcbnew.F_SilkS)
        fp.Add(line)
        
    return fp

# Board Size: 100 mm x 100 mm (X: 10..110, Y: 10..110)
components_placement = [
    # 1. 4 POWER DOMINOES (Left column at X = 20.0, Rotated 270 deg)
    ("J_BUCK_OUT", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BUCK_5V_OUT", 20.0, 20.0, 270),
    ("J_BUCK_IN",  "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BUCK_12V_IN", 20.0, 33.0, 270),
    ("J_BAT",      "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BAT_12V_IN",  20.0, 46.0, 270),
    ("J_PV",       "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "PV_20W_IN",   20.0, 59.0, 270),

    # 2. 3-PIN RELAY DOMINO & 2-PIN MPPT DOMINO (Column at X = 35.0, Rotated 270 deg)
    ("J_RELAY", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", "RELAY_5V_IN", 35.0, 23.0, 270),
    ("J_MPPT",  "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "TO_MPPT_IN",  35.0, 48.0, 270),

    # 3. 2x INA219 HEADERS (Rotated 180 deg, Distance 31.0 mm = 10mm increased!)
    ("J_INA1", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_PV",  20.0, 83.0, 180),
    ("J_INA2", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_BAT", 51.0, 83.0, 180),

    # 4. 4 LM393 LDR HEADERS (Moved away from under ESP32 to Bottom-Left 2x2 grid!)
    ("J_LDR_TL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TL", 22.0, 94.0, 90),
    ("J_LDR_TR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TR", 40.0, 94.0, 90),
    ("J_LDR_BL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BL", 22.0, 103.0, 90),
    ("J_LDR_BR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BR", 40.0, 103.0, 90),

    # 5. MOTOR DRIVERS & CONNECTORS (Row spacing reduced by 2.0 mm: 15.24 - 2.0 = 13.24 mm!)
    ("DRV1_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_L", 48.0, 22.0, 0),
    ("DRV1_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_R", 61.24, 22.0, 0),
    ("J_MOT1", "Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "MOTOR1_AZ_XH4P", 54.6, 13.5, 0),
    ("C1",     "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_50V", 68.5, 15.5, 90),

    ("DRV2_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_L", 74.0, 22.0, 0),
    ("DRV2_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_R", 87.24, 22.0, 0),
    ("J_MOT2", "Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "MOTOR2_EL_XH4P", 80.6, 13.5, 0),
    ("C2",     "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_50V", 94.5, 15.5, 90),

    # 6. RIGHT SIDE PERIPHERALS & RESISTOR COLUMN (X = 94.0 & 101.0):
    ("SW_RST",    "Button_Switch_THT", "SW_PUSH_6mm", "SAFE_RST", 101.0, 22.0, 0),
    ("J_ESTOP",   "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "ESTOP_BTN", 101.0, 31.0, 0),
    ("R_ESTOP",   "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "10k", 94.0, 31.0, 90),

    ("J_TFT",     "Connector_PinHeader_2.54mm", "PinHeader_1x14_P2.54mm_Vertical", "ILI9341_TOUCH", 103.5, 45.0, 0),

    # GPIO 12 Pull-down Resistor (10k) near J_RELAY to prevent flash voltage bootloop:
    ("R_FAN_PD",  "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "10k", 44.5, 37.0, 90),

    ("R_RST",     "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "10k", 94.0, 76.0, 90),

    # Active-LOW Power LED Circuit:
    ("J_LED_PWR", "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "POWER_LED", 101.0, 83.0, 0),
    ("R_PWR",     "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "330", 94.0, 89.0, 90),

    ("J_DHT11",   "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "DHT11", 101.0, 96.0, 0),
    ("R_DHT",     "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "4.7k", 94.0, 102.0, 90),
]

placed_fps = {}

for ref, lib, fp_name, val, px, py, rot in components_placement:
    fp = load_fp(lib, fp_name, ref, val)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    placed_fps[ref] = fp

# ESP32 at (77.0, 72.0) -> Generous 9.4mm gap to DRV stepper drivers, eliminates any physical collision!
u1_fp = create_esp32_38pin_fp()
u1_fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(77.0), pcbnew.FromMM(72.0)))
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
    def __init__(self, x_min=10.0, y_min=10.0, x_max=110.0, y_max=110.0, res=0.254):
        self.res = res
        self.x_min = x_min
        self.y_min = y_min
        self.nx = int(math.ceil((x_max - x_min) / res)) + 1
        self.ny = int(math.ceil((y_max - y_min) / res)) + 1
        self.grid = [[[0, 0] for _ in range(self.ny)] for _ in range(self.nx)]
        self.power_restricted = [[False for _ in range(self.ny)] for _ in range(self.nx)]
        self.existing_vias = set()
        
    def to_grid(self, x, y):
        gx = int(round((x - self.x_min) / self.res))
        gy = int(round((y - self.y_min) / self.res))
        return max(0, min(self.nx - 1, gx)), max(0, min(self.ny - 1, gy))
        
    def to_coord(self, gx, gy):
        return self.x_min + gx * self.res, self.y_min + gy * self.res
        
    def block_pad(self, x, y, radius_mm, net_id, power_radius=None):
        gx, gy = self.to_grid(x, y)
        r_cells = int(math.ceil(radius_mm / self.res))
        p_cells = int(math.ceil(power_radius / self.res)) if power_radius else r_cells + 1
        
        for dx in range(-p_cells, p_cells + 1):
            for dy in range(-p_cells, p_cells + 1):
                nx, ny = gx + dx, gy + dy
                if 0 <= nx < self.nx and 0 <= ny < self.ny:
                    dist = math.hypot(dx, dy) * self.res
                    if dist <= radius_mm:
                        self.grid[nx][ny][0] = -net_id
                        self.grid[nx][ny][1] = -net_id
                    elif dist <= (power_radius or radius_mm):
                        self.power_restricted[nx][ny] = True
                        
    def route(self, x1, y1, x2, y2, net_id, width_mm=0.254, preferred_layer=0):
        start_gx, start_gy = self.to_grid(x1, y1)
        end_gx, end_gy = self.to_grid(x2, y2)
        
        if (start_gx, start_gy) == (end_gx, end_gy):
            return [(start_gx, start_gy, preferred_layer)]
            
        open_set = []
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
        max_iter = 500000
        count = 0
        
        is_power = (width_mm >= 0.50)
        
        while open_set and count < max_iter:
            count += 1
            f, g, gx, gy, layer = heapq.heappop(open_set)
            
            if (gx, gy) == (end_gx, end_gy):
                found_end = (gx, gy, layer)
                break
                
            if g > best_g.get((gx, gy, layer), 1e9):
                continue
                
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                nx, ny = gx + dx, gy + dy
                if 0 <= nx < self.nx and 0 <= ny < self.ny:
                    if is_power and self.power_restricted[nx][ny] and abs(self.grid[nx][ny][layer]) != net_id and (nx, ny) != (end_gx, end_gy):
                        continue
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
                            
            # Via transition
            other_layer = 1 - layer
            is_endpoint = ((gx, gy) == (start_gx, start_gy) or (gx, gy) == (end_gx, end_gy))
            can_via = False
            if is_endpoint:
                can_via = True
            else:
                can_via = True
                for evx, evy in self.existing_vias:
                    if abs(gx - evx) <= 3 and abs(gy - evy) <= 3:
                        can_via = False
                        break
                        
                if can_via:
                    for chk_layer in [0, 1]:
                        for vdx in range(-3, 4):
                            for vdy in range(-3, 4):
                                vx, vy = gx + vdx, gy + vdy
                                if 0 <= vx < self.nx and 0 <= vy < self.ny:
                                    v_cell = self.grid[vx][vy][chk_layer]
                                    if v_cell != 0 and abs(v_cell) != net_id:
                                        can_via = False
                                        break
                            if not can_via:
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
        
        # Buffer tracks: 4 for heavy power rails (>1.0 mm clearance), 2 for >= 0.30mm, 1 for signals
        if width_mm >= 0.70:
            track_buf = 4
        elif width_mm >= 0.30:
            track_buf = 2
        else:
            track_buf = 1
        
        for idx, (px, py, pl) in enumerate(path):
            is_via = (idx > 0 and pl != path[idx-1][2]) or (idx < len(path)-1 and pl != path[idx+1][2])
            
            if is_via:
                self.existing_vias.add((px, py))
                for mark_l in [0, 1]:
                    for bx in range(-3, 4):
                        for by in range(-3, 4):
                            nx, ny = px + bx, py + by
                            if 0 <= nx < self.nx and 0 <= ny < self.ny:
                                if self.grid[nx][ny][mark_l] == 0 or abs(self.grid[nx][ny][mark_l]) == net_id:
                                    self.grid[nx][ny][mark_l] = net_id
            else:
                for bx in range(-track_buf, track_buf + 1):
                    for by in range(-track_buf, track_buf + 1):
                        nx, ny = px + bx, py + by
                        if 0 <= nx < self.nx and 0 <= ny < self.ny:
                            if self.grid[nx][ny][pl] == 0 or abs(self.grid[nx][ny][pl]) == net_id:
                                self.grid[nx][ny][pl] = net_id
                                
        return path

router = FastRouter(x_min=10.0, y_min=10.0, x_max=110.0, y_max=110.0, res=0.254)

# Block pads on router grid with exact Euclidean DRC keepouts
for ref, fp in placed_fps.items():
    for pad in fp.Pads():
        p_num = pad.GetNumber()
        net = find_net_for_pin(ref, p_num)
        net_id = net_name_to_id[net.GetNetname()] if net else 9999
        pos = pad.GetPosition()
        px, py = pos.x / 1e6, pos.y / 1e6
        
        is_rect = (pad.GetShape() == pcbnew.PAD_SHAPE_RECT)
        
        if ref in ["J_BAT", "J_PV", "J_BUCK_IN", "J_BUCK_OUT", "J_RELAY", "J_MPPT"]:
            pad_radius = 2.65
            p_radius = 2.80
        elif ref in ["C1", "C2"]:
            pad_radius = 1.55
            p_radius = 1.70
        elif ref in ["SW_RST"]:
            pad_radius = 1.80
            p_radius = 1.95
        elif ref in ["R_RST", "R_DHT", "R_ESTOP", "R_PWR", "R_FAN_PD"]:
            pad_radius = 1.40
            p_radius = 1.55
        elif ref in ["J_MOT1", "J_MOT2"]:
            pad_radius = 1.55
            p_radius = 1.70
        else:
            pad_radius = 1.65 if is_rect else 1.45
            p_radius = 1.80 if is_rect else 1.55
            
        router.block_pad(px, py, pad_radius, net_id, power_radius=p_radius)

# Block mounting holes (H1..H4)
m_holes = [(15.0, 15.0), (105.0, 15.0), (15.0, 105.0), (105.0, 105.0)]
for hx, hy in m_holes:
    router.block_pad(hx, hy, 2.60, 9998)

# ==============================================================================
# 4. IPC-2221 MITER CORNER SMOOTHING (45° CHAMFER ALGORITHM)
# ==============================================================================
def miter_polyline(pts, max_chamfer=0.25):
    if len(pts) < 3:
        return pts
        
    new_pts = [pts[0]]
    for i in range(1, len(pts) - 1):
        p_prev = new_pts[-1]
        p_curr = pts[i]
        p_next = pts[i + 1]
        
        dx1, dy1 = p_curr[0] - p_prev[0], p_curr[1] - p_prev[1]
        dx2, dy2 = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
        
        len1 = math.hypot(dx1, dy1)
        len2 = math.hypot(dx2, dy2)
        
        dot = dx1 * dx2 + dy1 * dy2
        is_orthogonal = abs(dot) < 1e-4 and len1 > 0.35 and len2 > 0.35
        
        if is_orthogonal:
            d = min(max_chamfer, len1 * 0.40, len2 * 0.40)
            if d >= 0.18:
                u1x, u1y = dx1 / len1, dy1 / len1
                u2x, u2y = dx2 / len2, dy2 / len2
                
                pa = (p_curr[0] - u1x * d, p_curr[1] - u1y * d)
                pb = (p_curr[0] + u2x * d, p_curr[1] + u2y * d)
                
                new_pts.append(pa)
                new_pts.append(pb)
                continue
                
        new_pts.append(p_curr)
        
    new_pts.append(pts[-1])
    return new_pts

def commit_path(path, net_item, track_w):
    if not path:
        return
    
    subpaths = []
    current_sub = [path[0]]
    
    for idx in range(1, len(path)):
        prev = path[idx - 1]
        curr = path[idx]
        if curr[2] != prev[2]:
            subpaths.append(current_sub)
            if prev[:2] != path[0][:2] and prev[:2] != path[-1][:2]:
                vx, vy = router.to_coord(prev[0], prev[1])
                via = pcbnew.PCB_VIA(board)
                via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(vx), pcbnew.FromMM(vy)))
                via.SetWidth(pcbnew.FromMM(0.8))
                via.SetDrill(pcbnew.FromMM(0.4))
                via.SetNet(net_item)
                board.Add(via)
            current_sub = [curr]
        else:
            current_sub.append(curr)
    subpaths.append(current_sub)
    
    is_heavy_power = net_item.GetNetname() in ["/BAT_RAW_POS", "/BAT_LOAD", "/PV_POS", "/PV_LOAD", "/PV_NEG", "/+5V"]
    
    for sub in subpaths:
        if len(sub) < 2:
            continue
        layer_idx = sub[0][2]
        layer = pcbnew.F_Cu if layer_idx == 0 else pcbnew.B_Cu
        
        coords = [router.to_coord(p[0], p[1]) for p in sub]
        simplified = [coords[0]]
        for i in range(1, len(coords) - 1):
            p_prev = simplified[-1]
            p_curr = coords[i]
            p_next = coords[i + 1]
            dx1, dy1 = p_curr[0] - p_prev[0], p_curr[1] - p_prev[1]
            dx2, dy2 = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
            if (dx1 == 0 and dx2 == 0) or (dy1 == 0 and dy2 == 0):
                continue
            simplified.append(p_curr)
        simplified.append(coords[-1])
        
        # Chamfer 45-degree bends
        mitered = miter_polyline(simplified, max_chamfer=0.25)
        
        for k in range(len(mitered) - 1):
            p1 = mitered[k]
            p2 = mitered[k + 1]
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(p1[0]), pcbnew.FromMM(p1[1])))
            t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(p2[0]), pcbnew.FromMM(p2[1])))
            t.SetWidth(pcbnew.FromMM(track_w))
            t.SetLayer(layer)
            t.SetNet(net_item)
            board.Add(t)
            
            # Solder Mask Opening on B.Mask for heavy power traces (segments >= 2.0 mm)
            if is_heavy_power and layer == pcbnew.B_Cu:
                seg_len = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
                if seg_len >= 2.0:
                    mask_shape = pcbnew.PCB_SHAPE(board)
                    mask_shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
                    mask_shape.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(p1[0]), pcbnew.FromMM(p1[1])))
                    mask_shape.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(p2[0]), pcbnew.FromMM(p2[1])))
                    mask_shape.SetWidth(pcbnew.FromMM(max(0.40, track_w - 0.20)))
                    mask_shape.SetLayer(pcbnew.B_Mask)
                    board.Add(mask_shape)

# ==============================================================================
# 5. ROUTE ALL NETS (OPTIMAL ORDER: SIGNALS FIRST, POWER NETS, THEN GND)
# ==============================================================================
nets_to_route = [
    # Motor Phases (JST-XH 4P to Driver: 0.40 mm)
    ("/M1_1A", 0.40), ("/M1_1B", 0.40), ("/M1_2A", 0.40), ("/M1_2B", 0.40),
    ("/M2_1A", 0.40), ("/M2_1B", 0.40), ("/M2_2A", 0.40), ("/M2_2B", 0.40),

    # Motor Control (10 mil = 0.254 mm)
    ("/M1_STEP", 0.254), ("/M1_DIR", 0.254),
    ("/M2_STEP", 0.254), ("/M2_DIR", 0.254),
    ("/TMC_EN", 0.254),
    
    # High-Speed SPI Bus to Display (10 mil = 0.254 mm)
    ("/SPI_MOSI", 0.254), ("/SPI_MISO", 0.254), ("/SPI_SCK", 0.254),
    ("/TFT_CS", 0.254), ("/TOUCH_CS", 0.254), ("/TFT_RST", 0.254), ("/TFT_DC", 0.254), ("/TFT_BL", 0.254),
    
    # I2C Bus to INA219 headers (10 mil = 0.254 mm)
    ("/I2C_SDA", 0.254), ("/I2C_SCL", 0.254),
    
    # Sensors AO & Peripheral (ADC1 10 mil = 0.254 mm)
    ("/LDR_TL", 0.254), ("/LDR_TR", 0.254), ("/LDR_BL", 0.254), ("/LDR_BR", 0.254),
    ("/BTN_RESTART", 0.254), ("/DHT_DATA", 0.254),
    
    # Relay Module Control with 10k Pull-down, E-Stop & Active-LOW Power LED
    ("/RELAY_FAN_IN", 0.254),
    ("/BTN_ESTOP", 0.254),
    ("/LED_POWER", 0.254),
    ("/LED_CATHODE", 0.254),

    # 3.3V Power Rail (10 mil = 0.254 mm)
    ("/+3V3", 0.254),

    # Heavy Power Rails (Upgraded widths: 12V Battery 0.75mm, PV_POS 0.70mm, PV_LOAD 0.70mm, PV_NEG 0.70mm, +5V 0.65mm)
    ("/BAT_RAW_POS", 0.75),
    ("/BAT_LOAD", 0.75),
    ("/PV_POS", 0.70),
    ("/PV_LOAD", 0.70),
    ("/PV_NEG", 0.70),
    ("/+5V", 0.65),

    # Ground Net (Explicit backbone skeleton, 0.30 mm ensures > 0.20 mm clearance with 0.254 mm grid)
    ("/GND", 0.30),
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

# Connect internal switch pads of SW_RST
sw_rst = placed_fps["SW_RST"]
p1_pads = [p.GetPosition() for p in sw_rst.Pads() if p.GetNumber() == "1"]
if len(p1_pads) >= 2:
    btn_net = net_dict["/BTN_RESTART"]
    t_rst = pcbnew.PCB_TRACK(board)
    t_rst.SetStart(p1_pads[0])
    t_rst.SetEnd(p1_pads[1])
    t_rst.SetWidth(pcbnew.FromMM(0.4))
    t_rst.SetLayer(pcbnew.F_Cu)
    t_rst.SetNet(btn_net)
    board.Add(t_rst)

p2_pads = [p.GetPosition() for p in sw_rst.Pads() if p.GetNumber() == "2"]
if len(p2_pads) >= 2:
    gnd_net = net_dict["/GND"]
    t_rst2 = pcbnew.PCB_TRACK(board)
    t_rst2.SetStart(p2_pads[0])
    t_rst2.SetEnd(p2_pads[1])
    t_rst2.SetWidth(pcbnew.FromMM(0.4))
    t_rst2.SetLayer(pcbnew.F_Cu)
    t_rst2.SetNet(gnd_net)
    board.Add(t_rst2)

# ==============================================================================
# 6. BOARD OUTLINE (100x100 mm) & MOUNTING HOLES (3.2 mm)
# ==============================================================================
outline_box = [
    (10.0, 10.0),
    (110.0, 10.0),
    (110.0, 110.0),
    (10.0, 110.0),
    (10.0, 10.0)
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
# 7. HIGHLY DETAILED, NON-OBSCURED PIN SILKSCREEN LABELS
# ==============================================================================
def add_silk_text(text_str, x, y, size_mm=0.80, rot_deg=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text_str)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size_mm), pcbnew.FromMM(size_mm)))
    t.SetLayer(pcbnew.F_SilkS)
    if rot_deg != 0:
        t.SetTextAngle(pcbnew.EDA_ANGLE(rot_deg, pcbnew.DEGREES_T))
    board.Add(t)

# -------------------------------------------------------------
# 1. BOARD TITLES (Well within borders)
# -------------------------------------------------------------
add_silk_text("SOLAR TRACKER 100x100 - ESP32", 36.0, 12.0, 0.90)
add_silk_text("REV v3.4 - IPC FINAL", 35.0, 107.0, 0.85)

# -------------------------------------------------------------
# 2. POWER DOMINO TERMINALS (Left Column, rot 270)
# Terminals are at X = 20.0, rear outline at X = 25.32
# Left wire entry at X = 15.28, board edge at X = 10.0
# -------------------------------------------------------------
# Vertical labels on wire entry side (X = 12.5, rot 90):
add_silk_text("5V OUT",  12.5, 22.5, 0.80, rot_deg=90)
add_silk_text("12V IN",  12.5, 35.5, 0.80, rot_deg=90)
add_silk_text("BAT 12V", 12.5, 48.5, 0.80, rot_deg=90)
add_silk_text("PV 20W",  12.5, 61.5, 0.80, rot_deg=90)

# Pin labels on the rear side of terminals (X = 27.5, perfectly visible & clear):
add_silk_text("+5V", 27.5, 20.0, 0.80)
add_silk_text("GND", 27.5, 25.1, 0.80)

add_silk_text("+12V", 27.5, 33.0, 0.80)
add_silk_text("GND",  27.5, 38.1, 0.80)

add_silk_text("BAT+", 27.5, 46.0, 0.80)
add_silk_text("GND",  27.5, 51.1, 0.80)

add_silk_text("PV+", 27.5, 59.0, 0.80)
add_silk_text("PV-", 27.5, 64.1, 0.80)

# -------------------------------------------------------------
# 3. RELAY & MPPT DOMINOES (X = 35.0, rot 270, rear at 40.73)
# -------------------------------------------------------------
add_silk_text("RELAY 5V", 35.0, 18.0, 0.80)
add_silk_text("5V",  42.5, 23.0, 0.80)
add_silk_text("GND", 42.5, 28.1, 0.80)
add_silk_text("IN",  35.0, 38.0, 0.80)

add_silk_text("TO MPPT", 35.0, 43.0, 0.80)
add_silk_text("IN+", 43.0, 48.0, 0.80)
add_silk_text("IN-", 43.0, 53.1, 0.80)

# -------------------------------------------------------------
# 4. INA219 CURRENT/VOLTAGE SENSORS
# J_INA1 at (20.0, 83.0), J_INA2 at (51.0, 83.0)
# Module bodies face right, so notes on LEFT are 100% uncovered!
# -------------------------------------------------------------
# INA1 (PV)
add_silk_text("INA1 (PV)", 14.5, 67.5, 0.80)
add_silk_text("3V3", 14.5, 83.0, 0.80)
add_silk_text("GND", 14.5, 80.5, 0.80)
add_silk_text("SCL", 14.5, 77.9, 0.80)
add_silk_text("SDA", 14.5, 75.4, 0.80)
add_silk_text("V-",  14.5, 72.8, 0.80) # Pin 5 is Vin-
add_silk_text("V+",  14.5, 70.3, 0.80) # Pin 6 is Vin+

# INA2 (BAT 0x41)
add_silk_text("INA2(BAT 0x41)", 44.0, 67.5, 0.80)
add_silk_text("3V3", 45.0, 83.0, 0.80)
add_silk_text("GND", 45.0, 80.5, 0.80)
add_silk_text("SCL", 45.0, 77.9, 0.80)
add_silk_text("SDA", 45.0, 75.4, 0.80)
add_silk_text("V-",  45.0, 72.8, 0.80) # Pin 5 is Vin-
add_silk_text("V+",  45.0, 70.3, 0.80) # Pin 6 is Vin+

# -------------------------------------------------------------
# 5. 4x LM393 LDR LIGHT SENSORS
# Headers at (22, 94), (40, 94), (22, 103), (40, 103)
# -------------------------------------------------------------
add_silk_text("TL (GPIO 36)", 22.0, 91.0, 0.80)
add_silk_text("TR (GPIO 39)", 40.0, 91.0, 0.80)
add_silk_text("BL (GPIO 32)", 22.0, 100.0, 0.80)
add_silk_text("BR (GPIO 33)", 40.0, 100.0, 0.80)

add_silk_text("VCC GND NC AO", 22.0, 97.0, 0.80)
add_silk_text("VCC GND NC AO", 40.0, 97.0, 0.80)

# -------------------------------------------------------------
# 6. MOTORS & STEPPER DRIVERS
# J_MOT1 at (54.6, 13.5), J_MOT2 at (80.6, 13.5)
# Labels placed to the LEFT of headers, completely clear & readable!
# -------------------------------------------------------------
add_silk_text("M1 (AZIMUTH)", 46.0, 13.5, 0.80)
add_silk_text("1B 1A 2A 2B",  46.0, 16.0, 0.80)

add_silk_text("M2 MOTOR",     73.8, 14.5, 0.80, rot_deg=90)
add_silk_text("1B 1A 2A 2B",  75.8, 14.5, 0.80, rot_deg=90)

add_silk_text("DRV1 (M1 AZ)", 54.6, 32.0, 0.80)
add_silk_text("DRV2 (M2 EL)", 80.6, 32.0, 0.80)

# -------------------------------------------------------------
# 7. ESP32 PIN LABELS & WIRING REFERENCE (U1 at Y = 72.0)
# Left row at X = 64.30. Open corridor at X = 58.5 (from Y = 52 to 95)
# -------------------------------------------------------------
add_silk_text("3V3",   64.3, 46.5, 0.80) # Above pin 1
add_silk_text("TL:36", 58.5, 54.2, 0.80)
add_silk_text("TR:39", 58.5, 56.8, 0.80)
add_silk_text("ESTOP", 58.0, 59.3, 0.80)
add_silk_text("RST",   58.5, 61.8, 0.80)
add_silk_text("BL:32", 58.5, 64.4, 0.80)
add_silk_text("BR:33", 58.5, 66.9, 0.80)
add_silk_text("M1_STP",57.5, 69.5, 0.80)
add_silk_text("M2_STP",57.5, 72.0, 0.80)
add_silk_text("BL_EN", 58.5, 74.5, 0.80)
add_silk_text("M1_DIR",57.5, 77.1, 0.80)
add_silk_text("FAN:12",58.0, 79.6, 0.80)
add_silk_text("GND",   58.5, 82.2, 0.80)
add_silk_text("DHT:13",58.0, 84.7, 0.80)
add_silk_text("VIN:5V",58.0, 94.9, 0.80)

# Clearance indicator in the 9.4mm gap between DRV and ESP32:
add_silk_text("SAFETY AIR GAP", 77.0, 44.5, 0.80)

# Inside socket reference:
add_silk_text("ESP32-WROOM-32", 77.0, 56.0, 0.85)
add_silk_text("NODE-MCU 38P", 77.0, 60.0, 0.85)

# -------------------------------------------------------------
# 8. TFT 2.8\" SPI CONNECTOR (J_TFT at 103.5, 45.0 .. 78.0)
# Channel between ESP32 and TFT at X = 98.6
# -------------------------------------------------------------
add_silk_text("TFT 2.8\" SPI", 98.6, 41.5, 0.80)
add_silk_text("VCC",  98.6, 45.0, 0.80)
add_silk_text("GND",  98.6, 47.5, 0.80)
add_silk_text("CS",   98.6, 50.1, 0.80)
add_silk_text("RST",  98.6, 52.6, 0.80)
add_silk_text("DC",   98.6, 55.2, 0.80)
add_silk_text("MOSI", 98.6, 57.7, 0.80)
add_silk_text("SCK",  98.6, 60.2, 0.80)
add_silk_text("LED",  98.6, 62.8, 0.80)
add_silk_text("MISO", 98.6, 65.3, 0.80)
add_silk_text("T_CLK",98.6, 67.9, 0.80)
add_silk_text("T_CS", 98.6, 70.4, 0.80)
add_silk_text("T_DIN",98.6, 72.9, 0.80)
add_silk_text("T_DO", 98.6, 75.5, 0.80)
add_silk_text("T_IRQ",98.6, 78.0, 0.80)

# -------------------------------------------------------------
# 9. BUTTONS & PERIPHERALS (Far Right)
# -------------------------------------------------------------
add_silk_text("SAFE RST", 101.0, 18.0, 0.80)
add_silk_text("E-STOP",   105.5, 31.0, 0.80)
add_silk_text("PWR LED",  105.5, 83.0, 0.80)
add_silk_text("DHT11",    105.5, 96.0, 0.80)

# -------------------------------------------------------------
# 10. UNBLOCKED PINOUT MAPPING TABLE (In the open USB-C corridor)
# X: 60..94, Y: 98..108 -> 100% UNCOVERED EVEN WHEN ESP32 IS MOUNTED!
# -------------------------------------------------------------
add_silk_text("=== SYSTEM PINOUT MAP ===", 77.0, 99.0, 0.80)
add_silk_text("IO36:TL  IO39:TR  IO32:BL  IO33:BR", 77.0, 101.5, 0.80)
add_silk_text("M1:25,27(STP,DIR)  M2:26,14(STP,DIR)", 77.0, 104.0, 0.80)
add_silk_text("FAN:12  DHT:13  TMC:17  USB-C ACCESS", 77.0, 106.5, 0.80)

# ==============================================================================
# 8. SOLID GROUND PLANE (GND COPPER POUR ZONES WITH THERMAL RELIEF)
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
    b_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(11.0))
    b_outline.Append(pcbnew.FromMM(109.0), pcbnew.FromMM(11.0))
    b_outline.Append(pcbnew.FromMM(109.0), pcbnew.FromMM(109.0))
    b_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(109.0))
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
    f_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(11.0))
    f_outline.Append(pcbnew.FromMM(109.0), pcbnew.FromMM(11.0))
    f_outline.Append(pcbnew.FromMM(109.0), pcbnew.FromMM(109.0))
    f_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(109.0))
    f_outline.SetClosed(True)
    zone_f.AddPolygon(f_outline)
    board.Add(zone_f)
    print("Added IPC Compliant GND Copper Pour Zones on Top and Bottom layers.")

board.Save(pcb_file)
print("SUCCESS: Saved routed v20 PCB to:", pcb_file)

if os.path.exists(target_dirs[1]):
    target_pcb = os.path.join(target_dirs[1], "machpcb.kicad_pcb")
    shutil.copy2(pcb_file, target_pcb)
    print("Copied routed PCB to:", target_pcb)
