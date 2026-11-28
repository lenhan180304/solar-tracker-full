import pcbnew
import os
import math
import subprocess

target_dir = r"C:\Users\Admin\Downloads\vemachpcb\machpcb"
pcb_file = os.path.join(target_dir, "machpcb.kicad_pcb")
netlist_file = os.path.join(target_dir, "machpcb.net")
footprints_base = r"D:\kicad\share\kicad\footprints"

board = pcbnew.BOARD()

# ==============================================================================
# 1. LOAD NETLIST AND CREATE NETS
# ==============================================================================
import re
with open(netlist_file, "r", encoding="utf-8") as f:
    net_content = f.read()

net_section_start = net_content.find('(nets')
nets_text = net_content[net_section_start:]
net_matches = re.finditer(r'\t\t\(net\s+\(code "(\d+)"\)\s+\(name "([^"]+)"\)([\s\S]*?)\n\t\t\)', nets_text)

net_dict = {}
net_connections = {}

for m in net_matches:
    code = int(m.group(1))
    name = m.group(2)
    body = m.group(3)
    nodes = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', body)
    
    net_item = pcbnew.NETINFO_ITEM(board, name)
    board.Add(net_item)
    net_dict[name] = net_item
    net_connections[name] = nodes

print(f"Loaded {len(net_dict)} nets into PCB board.")

# Helper to find net for a component pin
def find_net_for_pin(ref, pin_str):
    for net_name, nodes in net_connections.items():
        if (ref, pin_str) in nodes:
            return net_dict[net_name]
    return None

# ==============================================================================
# 2. FOOTPRINT LOADER HELPER
# ==============================================================================
def load_fp(lib_name, fp_name, ref, val):
    pretty_dir = os.path.join(footprints_base, lib_name + ".pretty")
    fp = pcbnew.FootprintLoad(pretty_dir, fp_name)
    if not fp:
        raise RuntimeError(f"Could not load footprint {lib_name}:{fp_name}")
    fp.SetReference(ref)
    fp.SetValue(val)
    return fp

# ==============================================================================
# 3. CREATE ESP32 38-PIN FOOTPRINT PROGRAMMATICALLY
# ==============================================================================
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
    outline_pts = [
        (-14.0, -25.4), (14.0, -25.4), (14.0, 25.4), (-14.0, 25.4), (-14.0, -25.4)
    ]
    for k in range(len(outline_pts) - 1):
        line = pcbnew.PCB_SHAPE(fp)
        line.SetShape(pcbnew.SHAPE_T_SEGMENT)
        line.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(outline_pts[k][0]), pcbnew.FromMM(outline_pts[k][1])))
        line.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(outline_pts[k+1][0]), pcbnew.FromMM(outline_pts[k+1][1])))
        line.SetWidth(pcbnew.FromMM(0.15))
        line.SetLayer(pcbnew.F_SilkS)
        fp.Add(line)
        
    return fp

# ==============================================================================
# 4. PLACE COMPONENTS ON BOARD
# ==============================================================================
components_placement = [
    # Ref, Lib, FpName, Value, X, Y, Rot_deg
    ("J_BAT", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BATTERY_12V_IN", 25.0, 25.0, 0),
    ("SW1", "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "MAIN_SW_ON_OFF", 42.0, 25.0, 0),
    ("U_BUCK", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LM2596_BUCK", 25.0, 42.0, 0),
    ("SW2", "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "MOTOR_SW_ON_OFF", 42.0, 42.0, 0),
    ("J_PV", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "PV_PANEL_20W_IN", 25.0, 60.0, 0),
    ("J_INA1", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_PV_0x40", 25.0, 80.0, 0),
    ("J_INA2", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_BAT_0x41", 42.0, 80.0, 0),
    
    # Motor Drivers
    ("DRV1_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_L", 60.0, 25.0, 0),
    ("DRV1_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_R", 75.24, 25.0, 0),
    ("C1", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_35V", 82.0, 18.0, 0),
    ("J_MOT1", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "MOTOR1_AZIMUTH", 68.0, 14.0, 90),
    
    ("DRV2_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_L", 96.0, 25.0, 0),
    ("DRV2_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_R", 111.24, 25.0, 0),
    ("C2", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_35V", 118.0, 18.0, 0),
    ("J_MOT2", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "MOTOR2_ELEVATION", 104.0, 14.0, 90),
    
    # 4 LDR Light Sensors
    ("J_LDR_TL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TL", 60.0, 98.0, 90),
    ("J_LDR_TR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TR", 76.0, 98.0, 90),
    ("J_LDR_BL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BL", 92.0, 98.0, 90),
    ("J_LDR_BR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BR", 108.0, 98.0, 90),
    
    # Display & Controls
    ("J_TFT", "Connector_PinHeader_2.54mm", "PinHeader_1x14_P2.54mm_Vertical", "ILI9341_TOUCH", 136.0, 48.0, 0),
    ("SW_RST", "Button_Switch_THT", "SW_PUSH_6mm", "BTN_RESTART", 124.0, 75.0, 0),
    ("R_RST", "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "10k", 134.0, 75.0, 90),
    ("J_DHT11", "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "DHT11", 124.0, 92.0, 0),
    ("R_DHT", "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "4.7k", 134.0, 92.0, 90),
]

placed_fps = {}

for ref, lib, fp_name, val, px, py, rot in components_placement:
    fp = load_fp(lib, fp_name, ref, val)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    placed_fps[ref] = fp

# Add ESP32
u1_fp = create_esp32_38pin_fp()
u1_fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(80.0), pcbnew.FromMM(60.0)))
board.Add(u1_fp)
placed_fps["U1"] = u1_fp

# ==============================================================================
# 5. ASSIGN NETS TO ALL PADS
# ==============================================================================
for ref, fp in placed_fps.items():
    for pad in fp.Pads():
        p_num = pad.GetNumber()
        net = find_net_for_pin(ref, p_num)
        if net:
            pad.SetNet(net)

print("Assigned nets to all component pads.")

# ==============================================================================
# 6. ROUTE CLEAN ORTHOGONAL TRACKS & VIAS
# ==============================================================================
def add_track(x1, y1, x2, y2, layer, width_mm, net_name):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
    t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
    t.SetWidth(pcbnew.FromMM(width_mm))
    t.SetLayer(layer)
    if net_name in net_dict:
        t.SetNet(net_dict[net_name])
    board.Add(t)

def add_via(x, y, net_name):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    v.SetWidth(pcbnew.FromMM(0.8))
    v.SetDrill(pcbnew.FromMM(0.4))
    if net_name in net_dict:
        v.SetNet(net_dict[net_name])
    board.Add(v)

def route_manhattan(x1, y1, x2, y2, layer, width_mm, net_name):
    # Route via corner (x2, y1)
    add_track(x1, y1, x2, y1, layer, width_mm, net_name)
    add_track(x2, y1, x2, y2, layer, width_mm, net_name)

def get_pad_pos(ref, pin_str):
    fp = placed_fps[ref]
    for p in fp.Pads():
        if p.GetNumber() == pin_str:
            pos = p.GetPosition()
            return pos.x / 1e6, pos.y / 1e6
    raise ValueError(f"Pin {pin_str} not found on {ref}")

# Route Power Inputs
p1_x, p1_y = get_pad_pos("J_BAT", "1")
p2_x, p2_y = get_pad_pos("SW1", "1")
route_manhattan(p1_x, p1_y, p2_x, p2_y, pcbnew.F_Cu, 0.6, "/BAT_RAW_POS")

p1_x, p1_y = get_pad_pos("SW1", "2")
p2_x, p2_y = get_pad_pos("U_BUCK", "1")
route_manhattan(p1_x, p1_y, p2_x, p2_y, pcbnew.F_Cu, 0.6, "/+12V_MAIN")

p1_x, p1_y = get_pad_pos("SW1", "2")
p2_x, p2_y = get_pad_pos("SW2", "1")
route_manhattan(p1_x, p1_y, p2_x, p2_y, pcbnew.F_Cu, 0.6, "/+12V_MAIN")

p1_x, p1_y = get_pad_pos("SW2", "2")
p2_x, p2_y = get_pad_pos("DRV1_R", "1")
route_manhattan(p1_x, p1_y, p2_x, p2_y, pcbnew.F_Cu, 0.6, "/+12V_MOT")

p1_x, p1_y = get_pad_pos("DRV1_R", "1")
p2_x, p2_y = get_pad_pos("C1", "1")
route_manhattan(p1_x, p1_y, p2_x, p2_y, pcbnew.F_Cu, 0.6, "/+12V_MOT")

p1_x, p1_y = get_pad_pos("DRV1_R", "1")
p2_x, p2_y = get_pad_pos("DRV2_R", "1")
route_manhattan(p1_x, p1_y, p2_x, p2_y, pcbnew.F_Cu, 0.6, "/+12V_MOT")

p1_x, p1_y = get_pad_pos("DRV2_R", "1")
p2_x, p2_y = get_pad_pos("C2", "1")
route_manhattan(p1_x, p1_y, p2_x, p2_y, pcbnew.F_Cu, 0.6, "/+12V_MOT")

# Route 5V Power from Buck to ESP32 Pin 19
p1_x, p1_y = get_pad_pos("U_BUCK", "3")
p2_x, p2_y = get_pad_pos("U1", "19")
route_manhattan(p1_x, p1_y, p2_x, p2_y, pcbnew.F_Cu, 0.5, "/+5V")

# Route Motor 1 Phases
m1_pairs = [("DRV1_R", "3", "J_MOT1", "1", "/M1_2B"),
            ("DRV1_R", "4", "J_MOT1", "2", "/M1_2A"),
            ("DRV1_R", "5", "J_MOT1", "3", "/M1_1A"),
            ("DRV1_R", "6", "J_MOT1", "4", "/M1_1B")]
for r1, p1, r2, p2, net in m1_pairs:
    x1, y1 = get_pad_pos(r1, p1)
    x2, y2 = get_pad_pos(r2, p2)
    route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.5, net)

# Route Motor 2 Phases
m2_pairs = [("DRV2_R", "3", "J_MOT2", "1", "/M2_2B"),
            ("DRV2_R", "4", "J_MOT2", "2", "/M2_2A"),
            ("DRV2_R", "5", "J_MOT2", "3", "/M2_1A"),
            ("DRV2_R", "6", "J_MOT2", "4", "/M2_1B")]
for r1, p1, r2, p2, net in m2_pairs:
    x1, y1 = get_pad_pos(r1, p1)
    x2, y2 = get_pad_pos(r2, p2)
    route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.5, net)

# Route Motor Control: Step, Dir, Enable
drv_ctrl = [("U1", "9", "DRV1_L", "7", "/M1_STEP"),
            ("U1", "12", "DRV1_L", "8", "/M1_DIR"),
            ("U1", "10", "DRV2_L", "7", "/M2_STEP"),
            ("U1", "35", "DRV2_L", "8", "/M2_DIR"),
            ("U1", "32", "DRV1_L", "1", "/TMC_EN"),
            ("DRV1_L", "1", "DRV2_L", "1", "/TMC_EN")]
for r1, p1, r2, p2, net in drv_ctrl:
    x1, y1 = get_pad_pos(r1, p1)
    x2, y2 = get_pad_pos(r2, p2)
    route_manhattan(x1, y1, x2, y2, pcbnew.B_Cu, 0.3, net)

# Route 4 LDR Light Sensors
ldr_routes = [("U1", "3", "J_LDR_TL", "4", "/LDR_TL"),
              ("U1", "4", "J_LDR_TR", "4", "/LDR_TR"),
              ("U1", "7", "J_LDR_BL", "4", "/LDR_BL"),
              ("U1", "8", "J_LDR_BR", "4", "/LDR_BR")]
for r1, p1, r2, p2, net in ldr_routes:
    x1, y1 = get_pad_pos(r1, p1)
    x2, y2 = get_pad_pos(r2, p2)
    route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.3, net)

# Route TFT Display (SPI Bus + Controls)
tft_routes = [("U1", "21", "J_TFT", "6", "/SPI_MOSI"),
              ("J_TFT", "6", "J_TFT", "12", "/SPI_MOSI"),
              ("U1", "27", "J_TFT", "9", "/SPI_MISO"),
              ("J_TFT", "9", "J_TFT", "13", "/SPI_MISO"),
              ("U1", "28", "J_TFT", "7", "/SPI_SCK"),
              ("J_TFT", "7", "J_TFT", "10", "/SPI_SCK"),
              ("U1", "29", "J_TFT", "3", "/TFT_CS"),
              ("U1", "30", "J_TFT", "11", "/TOUCH_CS"),
              ("U1", "31", "J_TFT", "4", "/TFT_RST"),
              ("U1", "34", "J_TFT", "5", "/TFT_DC"),
              ("U1", "11", "J_TFT", "8", "/TFT_BL")]
for r1, p1, r2, p2, net in tft_routes:
    x1, y1 = get_pad_pos(r1, p1)
    x2, y2 = get_pad_pos(r2, p2)
    route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.3, net)

# Route I2C Bus to INA219 Modules
i2c_routes = [("U1", "22", "J_INA1", "3", "/I2C_SCL"),
              ("J_INA1", "3", "J_INA2", "3", "/I2C_SCL"),
              ("U1", "25", "J_INA1", "4", "/I2C_SDA"),
              ("J_INA1", "4", "J_INA2", "4", "/I2C_SDA")]
for r1, p1, r2, p2, net in i2c_routes:
    x1, y1 = get_pad_pos(r1, p1)
    x2, y2 = get_pad_pos(r2, p2)
    route_manhattan(x1, y1, x2, y2, pcbnew.B_Cu, 0.3, net)

# Route Button Safe Restart & Pull-up
x1, y1 = get_pad_pos("U1", "6")
x2, y2 = get_pad_pos("SW_RST", "1")
route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.3, "/BTN_RESTART")

x1, y1 = get_pad_pos("SW_RST", "1")
x2, y2 = get_pad_pos("R_RST", "2")
route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.3, "/BTN_RESTART")

# Route DHT11 & Pull-up
x1, y1 = get_pad_pos("U1", "15")
x2, y2 = get_pad_pos("J_DHT11", "2")
route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.3, "/DHT_DATA")

x1, y1 = get_pad_pos("J_DHT11", "2")
x2, y2 = get_pad_pos("R_DHT", "2")
route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.3, "/DHT_DATA")

# Route PV Input to INA1
x1, y1 = get_pad_pos("J_PV", "1")
x2, y2 = get_pad_pos("J_INA1", "5")
route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.6, "/PV_POS")

x1, y1 = get_pad_pos("J_BAT", "1")
x2, y2 = get_pad_pos("J_INA2", "5")
route_manhattan(x1, y1, x2, y2, pcbnew.F_Cu, 0.6, "/BAT_RAW_POS")

# Route 3.3V Power Distribution Rail
v33_nodes = [("U1", "1"), ("R_RST", "1"), ("R_DHT", "1"), ("J_DHT11", "1"),
             ("J_TFT", "1"), ("DRV1_R", "7"), ("DRV2_R", "7"), ("J_INA1", "1"),
             ("J_INA2", "1"), ("J_LDR_TL", "1"), ("J_LDR_TR", "1"),
             ("J_LDR_BL", "1"), ("J_LDR_BR", "1")]
for k in range(len(v33_nodes) - 1):
    x1, y1 = get_pad_pos(v33_nodes[k][0], v33_nodes[k][1])
    x2, y2 = get_pad_pos(v33_nodes[k+1][0], v33_nodes[k+1][1])
    route_manhattan(x1, y1, x2, y2, pcbnew.B_Cu, 0.4, "/+3V3")

print("Routing completed.")

# ==============================================================================
# 7. ADD BOARD OUTLINE (Edge.Cuts) & MOUNTING HOLES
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

# 4 Corner Mounting Holes (M3, 3.2mm drill)
m_holes = [(16.0, 11.0), (139.0, 11.0), (16.0, 99.0), (139.0, 99.0)]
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
# 8. SILKSCREEN LABELS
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
add_silk_text("LM2596 BUCK", 25.0, 48.0, 1.2)
add_silk_text("MOT SW", 42.0, 48.0, 1.2)
add_silk_text("PV PANEL 20W", 25.0, 66.0, 1.2)
add_silk_text("INA_PV", 25.0, 88.0, 1.2)
add_silk_text("INA_BAT", 42.0, 88.0, 1.2)
add_silk_text("MOTOR1_AZ", 68.0, 20.0, 1.2)
add_silk_text("MOTOR2_EL", 104.0, 20.0, 1.2)
add_silk_text("LDR_TL", 60.0, 103.0, 1.2)
add_silk_text("LDR_TR", 76.0, 103.0, 1.2)
add_silk_text("LDR_BL", 92.0, 103.0, 1.2)
add_silk_text("LDR_BR", 108.0, 103.0, 1.2)
add_silk_text("ILI9341 & TOUCH", 136.0, 67.0, 1.2)
add_silk_text("SAFE RESTART", 124.0, 81.0, 1.2)
add_silk_text("DHT11", 124.0, 97.0, 1.2)

# ==============================================================================
# 9. SOLID GROUND PLANE (GND COPPER POUR ZONES)
# ==============================================================================
if "/GND" in net_dict:
    gnd_net = net_dict["/GND"]
    
    # Bottom layer GND Zone
    zone_b = pcbnew.ZONE(board)
    zone_b.SetLayer(pcbnew.B_Cu)
    zone_b.SetNet(gnd_net)
    zone_b.SetLocalClearance(pcbnew.FromMM(0.35))
    zone_b.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    zone_b.SetThermalReliefGap(pcbnew.FromMM(0.3))
    zone_b.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
    
    b_outline = pcbnew.SHAPE_LINE_CHAIN()
    b_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(6.0))
    b_outline.Append(pcbnew.FromMM(144.0), pcbnew.FromMM(6.0))
    b_outline.Append(pcbnew.FromMM(144.0), pcbnew.FromMM(104.0))
    b_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(104.0))
    b_outline.SetClosed(True)
    zone_b.AddPolygon(b_outline)
    board.Add(zone_b)
    
    # Top layer GND Zone
    zone_f = pcbnew.ZONE(board)
    zone_f.SetLayer(pcbnew.F_Cu)
    zone_f.SetNet(gnd_net)
    zone_f.SetLocalClearance(pcbnew.FromMM(0.35))
    zone_f.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    zone_f.SetThermalReliefGap(pcbnew.FromMM(0.3))
    zone_f.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
    
    f_outline = pcbnew.SHAPE_LINE_CHAIN()
    f_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(6.0))
    f_outline.Append(pcbnew.FromMM(144.0), pcbnew.FromMM(6.0))
    f_outline.Append(pcbnew.FromMM(144.0), pcbnew.FromMM(104.0))
    f_outline.Append(pcbnew.FromMM(11.0), pcbnew.FromMM(104.0))
    f_outline.SetClosed(True)
    zone_f.AddPolygon(f_outline)
    board.Add(zone_f)
    print("Added GND Copper Pour Zones on Top and Bottom layers.")

# ==============================================================================
# 10. SAVE BOARD TO USER PROJECT
# ==============================================================================
board.Save(pcb_file)
print("SUCCESS: Generated and saved PCB to:", pcb_file)
