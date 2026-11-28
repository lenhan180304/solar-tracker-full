import pcbnew
import math
import heapq
import re
import os

target_dir = r"C:\Users\Admin\Downloads\vemachpcb\machpcb"
netlist_file = os.path.join(target_dir, "machpcb.net")
footprints_base = r"D:\kicad\share\kicad\footprints"

board = pcbnew.BOARD()

# Read netlist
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

def load_fp(lib_name, fp_name, ref, val):
    pretty_dir = os.path.join(footprints_base, lib_name + ".pretty")
    fp = pcbnew.FootprintLoad(pretty_dir, fp_name)
    fp.SetReference(ref)
    fp.SetValue(val)
    return fp

def create_esp32_38pin_fp():
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference("U1")
    fp.SetValue("ESP32_NodeMCU_38P")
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
    return fp

components_placement = [
    ("J_BAT", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BATTERY_12V_IN", 25.0, 25.0, 0),
    ("SW1", "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "MAIN_SW", 42.0, 25.0, 0),
    ("U_BUCK", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LM2596_BUCK", 25.0, 44.0, 0),
    ("SW2", "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "MOTOR_SW", 42.0, 44.0, 0),
    ("J_PV", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "PV_PANEL_20W", 25.0, 64.0, 0),
    ("J_INA1", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_PV", 25.0, 84.0, 0),
    ("J_INA2", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_BAT", 42.0, 84.0, 0),
    ("DRV1_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_L", 60.0, 25.0, 0),
    ("DRV1_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_R", 75.24, 25.0, 0),
    ("C1", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_35V", 83.0, 16.0, 90),
    ("J_MOT1", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "MOTOR1_AZ", 68.0, 12.0, 90),
    ("DRV2_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_L", 96.0, 25.0, 0),
    ("DRV2_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_R", 111.24, 25.0, 0),
    ("C2", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_35V", 119.0, 16.0, 90),
    ("J_MOT2", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "MOTOR2_EL", 104.0, 12.0, 90),
    ("J_LDR_TL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TL", 60.0, 98.0, 90),
    ("J_LDR_TR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TR", 76.0, 98.0, 90),
    ("J_LDR_BL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BL", 92.0, 98.0, 90),
    ("J_LDR_BR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BR", 108.0, 98.0, 90),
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

print("=== CHECK FAILED PINS ===")
failed_tests = [
    ("/+5V", "U1", "19", "U_BUCK", "3"),
    ("/I2C_SDA", "J_INA2", "4", "U1", "25"),
    ("/I2C_SCL", "J_INA2", "3", "U1", "22"),
    ("/LDR_BL", "J_LDR_BL", "4", "U1", "7"),
    ("/LDR_BR", "J_LDR_BR", "4", "U1", "8"),
    ("/BTN_RESTART", "SW_RST", "1", "U1", "6"),
    ("/DHT_DATA", "J_DHT11", "2", "U1", "15"),
]

for net, r1, p1, r2, p2 in failed_tests:
    p1_pos = get_pad_pos(r1, p1)
    p2_pos = get_pad_pos(r2, p2)
    p1_net = find_net_for_pin(r1, p1)
    p2_net = find_net_for_pin(r2, p2)
    print(f"{net}: {r1}:{p1} ({p1_pos[0]:.2f}, {p1_pos[1]:.2f}) [Net: {p1_net.GetNetname() if p1_net else None}] -> {r2}:{p2} ({p2_pos[0]:.2f}, {p2_pos[1]:.2f}) [Net: {p2_net.GetNetname() if p2_net else None}]")
