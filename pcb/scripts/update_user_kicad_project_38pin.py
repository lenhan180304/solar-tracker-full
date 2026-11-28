import os
import re
import uuid
import json
import subprocess

target_dir = r"C:\Users\Admin\Downloads\vemachpcb\machpcb"
sch_file = os.path.join(target_dir, "machpcb.kicad_sch")
pro_file = os.path.join(target_dir, "machpcb.kicad_pro")
sym_dir = r"D:\kicad\share\kicad\symbols"

def new_uuid():
    return str(uuid.uuid4())

def extract_full_symbol(lib_name, sym_name):
    path = os.path.join(sym_dir, lib_name + ".kicad_sym")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    pattern = r'(\t|\s{2})\(symbol "' + re.escape(sym_name) + r'(_\d+_\d+)?"[\s\S]*?\n\1\)'
    matches = re.finditer(pattern, content)
    result = []
    for m in matches:
        body = m.group(0).strip()
        body = re.sub(r'\(symbol "' + re.escape(sym_name) + r'(_\d+_\d+)?"',
                      lambda match: f'(symbol "{lib_name}:{sym_name}' + (match.group(1) if match.group(1) else "") + '"',
                      body, count=1)
        result.append(body)
    return "\n\n".join(result)

required_symbols = [
    ("Connector_Generic", "Conn_01x02"),
    ("Connector_Generic", "Conn_01x03"),
    ("Connector_Generic", "Conn_01x04"),
    ("Connector_Generic", "Conn_01x06"),
    ("Connector_Generic", "Conn_01x08"),
    ("Connector_Generic", "Conn_01x14"),
    ("Device", "R"),
    ("Device", "C_Polarized"),
    ("Switch", "SW_Push"),
    ("power", "+12V"),
    ("power", "+5V"),
    ("power", "+3V3"),
    ("power", "GND"),
]

lib_symbols_list = [extract_full_symbol(lib, sym) for lib, sym in required_symbols]

# Define Custom 38-Pin ESP32 Symbol
esp32_left_pins = [
    (1, "3V3", "power_out", "+3V3"),
    (2, "EN", "input", "NC"),
    (3, "SENSOR_VP/IO36", "input", "LDR_TL"),
    (4, "SENSOR_VN/IO39", "input", "LDR_TR"),
    (5, "IO34", "input", "NC"),
    (6, "IO35", "input", "BTN_RESTART"),
    (7, "IO32", "bidirectional", "LDR_BL"),
    (8, "IO33", "bidirectional", "LDR_BR"),
    (9, "IO25", "bidirectional", "M1_STEP"),
    (10, "IO26", "bidirectional", "M2_STEP"),
    (11, "IO27", "bidirectional", "TFT_BL"),
    (12, "IO14", "bidirectional", "M1_DIR"),
    (13, "IO12", "bidirectional", "NC"),
    (14, "GND", "power_in", "GND"),
    (15, "IO13", "bidirectional", "DHT_DATA"),
    (16, "SD2/IO9", "bidirectional", "NC"),
    (17, "SD3/IO10", "bidirectional", "NC"),
    (18, "CMD/IO11", "bidirectional", "NC"),
    (19, "5V/VIN", "power_in", "+5V"),
]

esp32_right_pins = [
    (20, "GND", "power_in", "GND"),
    (21, "IO23/MOSI", "bidirectional", "SPI_MOSI"),
    (22, "IO22/SCL", "bidirectional", "I2C_SCL"),
    (23, "TX0/IO1", "output", "NC"),
    (24, "RX0/IO3", "input", "NC"),
    (25, "IO21/SDA", "bidirectional", "I2C_SDA"),
    (26, "GND", "power_in", "GND"),
    (27, "IO19/MISO", "bidirectional", "SPI_MISO"),
    (28, "IO18/SCK", "bidirectional", "SPI_SCK"),
    (29, "IO5/CS", "bidirectional", "TFT_CS"),
    (30, "IO17/T_CS", "bidirectional", "TOUCH_CS"),
    (31, "IO16/RST", "bidirectional", "TFT_RST"),
    (32, "IO4/EN", "bidirectional", "TMC_EN"),
    (33, "IO0", "bidirectional", "NC"),
    (34, "IO2/DC", "bidirectional", "TFT_DC"),
    (35, "IO15/DIR", "bidirectional", "M2_DIR"),
    (36, "SD1/IO8", "bidirectional", "NC"),
    (37, "SD0/IO7", "bidirectional", "NC"),
    (38, "CLK/IO6", "bidirectional", "NC"),
]

sym_pins = []
for num, name, ptype, _ in esp32_left_pins:
    y = 22.86 - (num - 1) * 2.54
    sym_pins.append(f"""\t\t\t(pin {ptype} line (at -15.24 {y:.2f} 0) (length 5.08)
\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))
\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27))))
\t\t\t)""")

for num, name, ptype, _ in esp32_right_pins:
    y = 22.86 - (num - 20) * 2.54
    sym_pins.append(f"""\t\t\t(pin {ptype} line (at 15.24 {y:.2f} 180) (length 5.08)
\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))
\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27))))
\t\t\t)""")

pins_str = "\n".join(sym_pins)

esp32_38p_symbol_def = f"""\t\t(symbol "ESP32_NodeMCU_38P"
\t\t\t(pin_names (offset 1.016))
\t\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes)
\t\t\t(property "Reference" "U" (at 0 27.94 0) (effects (font (size 1.5 1.5) (bold yes))))
\t\t\t(property "Value" "ESP32_NodeMCU_38P" (at 0 -27.94 0) (effects (font (size 1.27 1.27))))
\t\t\t(property "Footprint" "Module:ESP32_NodeMCU_38P" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))
\t\t\t(symbol "ESP32_NodeMCU_38P_0_1"
\t\t\t\t(rectangle (start -10.16 26.67) (end 10.16 -26.67)
\t\t\t\t\t(stroke (width 0.254) (type default))
\t\t\t\t\t(fill (type background))
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "ESP32_NodeMCU_38P_1_1"
{pins_str}
\t\t\t)
\t\t)"""

lib_symbols_list.append(esp32_38p_symbol_def)
lib_symbols_str = "\n".join(lib_symbols_list)

def make_symbol_instance(lib_id, ref, val, footprint, x, y, pins_count=2, rot=0):
    pin_items = "\n".join([f'\t\t(pin "{i+1}" (uuid "{new_uuid()}"))' for i in range(pins_count)])
    return f"""\t(symbol
\t\t(lib_id "{lib_id}")
\t\t(at {x:.2f} {y:.2f} {rot})
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{new_uuid()}")
\t\t(property "Reference" "{ref}"
\t\t\t(at {x:.2f} {y-5.08:.2f} 0)
\t\t\t(effects (font (size 1.27 1.27) (bold yes)))
\t\t)
\t\t(property "Value" "{val}"
\t\t\t(at {x:.2f} {y+5.08:.2f} 0)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Footprint" "{footprint}"
\t\t\t(at {x:.2f} {y:.2f} 0)
\t\t\t(hide yes)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
{pin_items}
\t)"""

def make_wire(x1, y1, x2, y2):
    return f"""\t(wire
\t\t(pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))
\t\t(stroke (width 0) (type default))
\t\t(uuid "{new_uuid()}")
\t)"""

def make_label(name, x, y, rot=0):
    return f"""\t(label "{name}"
\t\t(at {x:.2f} {y:.2f} {rot})
\t\t(effects
\t\t\t(font (size 1.27 1.27) (bold yes))
\t\t\t(justify left)
\t\t)
\t\t(uuid "{new_uuid()}")
\t)"""

def make_no_connect(x, y):
    return f"""\t(no_connect
\t\t(at {x:.2f} {y:.2f})
\t\t(uuid "{new_uuid()}")
\t)"""

def make_box_frame(x1, y1, x2, y2, title, subtitle):
    pts = f"(xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}) (xy {x1:.2f} {y2:.2f}) (xy {x1:.2f} {y1:.2f})"
    return f"""\t(polyline
\t\t(pts {pts})
\t\t(stroke (width 0.3) (type dash))
\t\t(uuid "{new_uuid()}")
\t)
\t(text "{title}"
\t\t(at {x1+3:.2f} {y1+4:.2f} 0)
\t\t(effects (font (size 2.0 2.0) (bold yes)) (justify left))
\t\t(uuid "{new_uuid()}")
\t)
\t(text "{subtitle}"
\t\t(at {x1+3:.2f} {y1+9:.2f} 0)
\t\t(effects (font (size 1.2 1.2) (italic yes)) (justify left))
\t\t(uuid "{new_uuid()}")
\t)"""

elements = []

# =============================================================
# KHỐI 1: NGUỒN 12V VÀ CÔNG TẮC (TOP-LEFT: X=10..130, Y=10..120)
# =============================================================
elements.append(make_box_frame(10, 10, 130, 120, "1. KHỐI NGUỒN 12V VÀ CÔNG TẮC BẬT/TẮT", "ẮC QUY 12V | CÔNG TẮC TỔNG (SW1) | HẠ ÁP LM2596 (12V->5V) | CÔNG TẮC MOTOR (SW2)"))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "J_BAT", "BATTERY_12V_IN", "TerminalBlock:TerminalBlock_bornier-2_P5.08mm", 30, 45, 2))
elements.append(make_wire(24.92, 45.0, 18, 45.0))
elements.append(make_label("BAT_RAW_POS", 18, 45.0, 180))
elements.append(make_wire(24.92, 47.54, 18, 47.54))
elements.append(make_label("GND", 18, 47.54, 180))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "SW1", "MAIN_SW_ON_OFF", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", 65, 45, 2))
elements.append(make_wire(59.92, 45.0, 50, 45.0))
elements.append(make_label("BAT_RAW_POS", 50, 45.0, 180))
elements.append(make_wire(59.92, 47.54, 75, 47.54))
elements.append(make_label("+12V_MAIN", 75, 47.54, 0))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", "U_BUCK", "LM2596_BUCK_12V_5V", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 105, 45, 4))
elements.append(make_wire(99.92, 42.46, 90, 42.46))
elements.append(make_label("+12V_MAIN", 90, 42.46, 180))
elements.append(make_wire(99.92, 45.0, 90, 45.0))
elements.append(make_label("GND", 90, 45.0, 180))
elements.append(make_wire(99.92, 47.54, 115, 47.54))
elements.append(make_label("+5V", 115, 47.54, 0))
elements.append(make_wire(99.92, 50.08, 115, 50.08))
elements.append(make_label("GND", 115, 50.08, 0))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "SW2", "MOTOR_SW_ON_OFF", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", 65, 90, 2))
elements.append(make_wire(59.92, 90.0, 50, 90.0))
elements.append(make_label("+12V_MAIN", 50, 90.0, 180))
elements.append(make_wire(59.92, 92.54, 80, 92.54))
elements.append(make_label("+12V_MOT", 80, 92.54, 0))

# =============================================================
# KHỐI 2: ĐO NĂNG LƯỢNG INA219 (I2C) & PIN PV (BOT-LEFT: X=10..130, Y=130..275)
# =============================================================
elements.append(make_box_frame(10, 130, 130, 275, "2. KHỐI ĐO NĂNG LƯỢNG INA219 (I2C) & PIN PV", "ĐO ĐIỆN ÁP & DÒNG ĐIỆN PV (0x40) VÀ ẮC QUY (0x41) CHO THUẬT TOÁN MPPT"))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "J_PV", "PV_PANEL_20W_IN", "TerminalBlock:TerminalBlock_bornier-2_P5.08mm", 30, 160, 2))
elements.append(make_wire(24.92, 160.0, 18, 160.0))
elements.append(make_label("PV_POS", 18, 160.0, 180))
elements.append(make_wire(24.92, 162.54, 18, 162.54))
elements.append(make_label("GND", 18, 162.54, 180))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x06", "J_INA1", "INA219_PV_0x40", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", 85, 165, 6))
ina1_pin_nets = [(1, "+3V3"), (2, "GND"), (3, "I2C_SCL"), (4, "I2C_SDA"), (5, "PV_POS"), (6, "PV_LOAD")]
for pin_num, net in ina1_pin_nets:
    py = 165.0 - 5.08 + (pin_num - 1) * 2.54
    elements.append(make_wire(79.92, py, 68, py))
    elements.append(make_label(net, 68, py, 180))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x06", "J_INA2", "INA219_BAT_0x41", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", 85, 230, 6))
ina2_pin_nets = [(1, "+3V3"), (2, "GND"), (3, "I2C_SCL"), (4, "I2C_SDA"), (5, "BAT_RAW_POS"), (6, "BAT_LOAD")]
for pin_num, net in ina2_pin_nets:
    py = 230.0 - 5.08 + (pin_num - 1) * 2.54
    elements.append(make_wire(79.92, py, 68, py))
    elements.append(make_label(net, 68, py, 180))

# =============================================================
# KHỐI 3: DRIVER TMC2208 & ĐỘNG CƠ BƯỚC (TOP-MID: X=138..272, Y=10..120)
# =============================================================
elements.append(make_box_frame(138, 10, 272, 120, "3. KHỐI DRIVER TMC2208 & ĐỘNG CƠ BƯỚC", "M1 (TRỤC NGANG AZIMUTH - HỘP SỐ 1:51) | M2 (TRỤC DỌC ELEVATION 1:1)"))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV1_L", "TMC2208_M1_L", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 160, 45, 8))
drv1_l_nets = [(1, "TMC_EN"), (2, "NC"), (3, "NC"), (4, "NC"), (5, "NC"), (6, "NC"), (7, "M1_STEP"), (8, "M1_DIR")]
for pin_num, net in drv1_l_nets:
    py = 45.0 - 7.62 + (pin_num - 1) * 2.54
    if net == "NC":
        elements.append(make_no_connect(154.92, py))
    else:
        elements.append(make_wire(154.92, py, 145, py))
        elements.append(make_label(net, 145, py, 180))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV1_R", "TMC2208_M1_R", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 185, 45, 8))
drv1_r_nets = [(1, "+12V_MOT"), (2, "GND"), (3, "M1_2B"), (4, "M1_2A"), (5, "M1_1A"), (6, "M1_1B"), (7, "+3V3"), (8, "GND")]
for pin_num, net in drv1_r_nets:
    py = 45.0 - 7.62 + (pin_num - 1) * 2.54
    elements.append(make_wire(179.92, py, 195, py))
    elements.append(make_label(net, 195, py, 0))

elements.append(make_symbol_instance("Device:C_Polarized", "C1", "100uF_35V", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", 205, 30, 2))
elements.append(make_wire(205, 26.19, 205, 22))
elements.append(make_label("+12V_MOT", 205, 22, 90))
elements.append(make_wire(205, 33.81, 205, 38))
elements.append(make_label("GND", 205, 38, 270))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", "J_MOT1", "MOTOR1_AZIMUTH", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 215, 55, 4))
m1_motor_nets = [(1, "M1_2B"), (2, "M1_2A"), (3, "M1_1A"), (4, "M1_1B")]
for pin_num, net in m1_motor_nets:
    py = 55.0 - 2.54 + (pin_num - 1) * 2.54
    elements.append(make_wire(209.92, py, 225, py))
    elements.append(make_label(net, 225, py, 0))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV2_L", "TMC2208_M2_L", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 160, 95, 8))
drv2_l_nets = [(1, "TMC_EN"), (2, "NC"), (3, "NC"), (4, "NC"), (5, "NC"), (6, "NC"), (7, "M2_STEP"), (8, "M2_DIR")]
for pin_num, net in drv2_l_nets:
    py = 95.0 - 7.62 + (pin_num - 1) * 2.54
    if net == "NC":
        elements.append(make_no_connect(154.92, py))
    else:
        elements.append(make_wire(154.92, py, 145, py))
        elements.append(make_label(net, 145, py, 180))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV2_R", "TMC2208_M2_R", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 185, 95, 8))
drv2_r_nets = [(1, "+12V_MOT"), (2, "GND"), (3, "M2_2B"), (4, "M2_2A"), (5, "M2_1A"), (6, "M2_1B"), (7, "+3V3"), (8, "GND")]
for pin_num, net in drv2_r_nets:
    py = 95.0 - 7.62 + (pin_num - 1) * 2.54
    elements.append(make_wire(179.92, py, 195, py))
    elements.append(make_label(net, 195, py, 0))

elements.append(make_symbol_instance("Device:C_Polarized", "C2", "100uF_35V", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", 205, 80, 2))
elements.append(make_wire(205, 76.19, 205, 72))
elements.append(make_label("+12V_MOT", 205, 72, 90))
elements.append(make_wire(205, 83.81, 205, 88))
elements.append(make_label("GND", 205, 88, 270))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", "J_MOT2", "MOTOR2_ELEVATION", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 215, 105, 4))
m2_motor_nets = [(1, "M2_2B"), (2, "M2_2A"), (3, "M2_1A"), (4, "M2_1B")]
for pin_num, net in m2_motor_nets:
    py = 105.0 - 2.54 + (pin_num - 1) * 2.54
    elements.append(make_wire(209.92, py, 225, py))
    elements.append(make_label(net, 225, py, 0))

# =============================================================
# KHỐI 4: 4 CẢM BIẾN ÁNH SÁNG LM393 (4 CHÂN) (TOP-RIGHT: X=280..410, Y=10..120)
# =============================================================
elements.append(make_box_frame(280, 10, 410, 120, "4. KHỐI 4 CẢM BIẾN QUANG LM393 (4 CHÂN)", "ĐỌC TÍN HIỆU ANALOG (AO) VÀO NHÓM ADC1 (KHÔNG BỊ ẢNH HƯỞNG BỞI WI-FI) | VCC=3.3V AN TOÀN"))

ldr_configs = [
    ("J_LDR_TL", "LM393_TL_TOP_LEFT", "LDR_TL", 310, 42),
    ("J_LDR_TR", "LM393_TR_TOP_RIGHT", "LDR_TR", 375, 42),
    ("J_LDR_BL", "LM393_BL_BOT_LEFT", "LDR_BL", 310, 92),
    ("J_LDR_BR", "LM393_BR_BOT_RIGHT", "LDR_BR", 375, 92),
]

for ref, val, ao_net, cx, cy in ldr_configs:
    elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", ref, val, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", cx, cy, 4))
    elements.append(make_wire(cx-5.08, cy-2.54, cx-16, cy-2.54))
    elements.append(make_label("+3V3", cx-16, cy-2.54, 180))
    elements.append(make_wire(cx-5.08, cy, cx-16, cy))
    elements.append(make_label("GND", cx-16, cy, 180))
    elements.append(make_no_connect(cx-5.08, cy+2.54))
    elements.append(make_wire(cx-5.08, cy+5.08, cx+14, cy+5.08))
    elements.append(make_label(ao_net, cx+14, cy+5.08, 0))

# =============================================================
# KHỐI 5: VI ĐIỀU KHIỂN TRUNG TÂM ESP32 DEVKIT V1 (38 CHÂN) (BOT-MID: X=138..272, Y=130..275)
# =============================================================
elements.append(make_box_frame(138, 130, 272, 275, "5. VI ĐIỀU KHIỂN TRUNG TÂM ESP32 DEVKIT V1 (38 CHÂN)", "Wi-Fi AP Dashboard + Thuật toán Hybrid MPPT P&O + Nút Safe Restart (GPIO 35)"))

# Instance U1 (ESP32_NodeMCU_38P) at (190, 202.5)
esp32_pin_instances = "\n".join([f'\t\t(pin "{i+1}" (uuid "{new_uuid()}"))' for i in range(38)])
u1_instance = f"""\t(symbol
\t\t(lib_id "ESP32_NodeMCU_38P")
\t\t(at 190.00 202.50 0)
\t\t(unit 1)
\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)
\t\t(uuid "{new_uuid()}")
\t\t(property "Reference" "U1" (at 190.00 172.00 0) (effects (font (size 1.5 1.5) (bold yes))))
\t\t(property "Value" "ESP32_NodeMCU_38P" (at 190.00 233.00 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "Module:ESP32_NodeMCU_38P" (at 190.00 202.50 0) (hide yes) (effects (font (size 1.27 1.27))))
{esp32_pin_instances}
\t)"""
elements.append(u1_instance)

# Left pins: tip at X = 190 - 15.24 = 174.76
for num, name, ptype, net in esp32_left_pins:
    py = 202.5 - 22.86 + (num - 1) * 2.54
    if net == "NC":
        elements.append(make_no_connect(174.76, py))
    else:
        elements.append(make_wire(174.76, py, 158.0, py))
        elements.append(make_label(net, 158.0, py, 180))

# Right pins: tip at X = 190 + 15.24 = 205.24
for num, name, ptype, net in esp32_right_pins:
    py = 202.5 - 22.86 + (num - 20) * 2.54
    if net == "NC":
        elements.append(make_no_connect(205.24, py))
    else:
        elements.append(make_wire(205.24, py, 222.0, py))
        elements.append(make_label(net, 222.0, py, 0))

# Nút Safe Restart SW_RST & R_RST at (252, 160)
elements.append(make_symbol_instance("Switch:SW_Push", "SW_RST", "BTN_RESTART_GPIO35", "Button_Switch_THT:SW_PUSH_6mm", 252, 160, 2))
elements.append(make_wire(246.92, 160.0, 238, 160.0))
elements.append(make_label("BTN_RESTART", 238, 160.0, 180))
elements.append(make_wire(257.08, 160.0, 266, 160.0))
elements.append(make_label("GND", 266, 160.0, 0))

# R_RST 10k Pull-up
elements.append(make_symbol_instance("Device:R", "R_RST", "10k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 252, 185, 2))
elements.append(make_wire(252, 181.19, 252, 177))
elements.append(make_label("+3V3", 252, 177, 90))
elements.append(make_wire(252, 188.81, 252, 193))
elements.append(make_label("BTN_RESTART", 252, 193, 270))

# J_DHT11 & R_DHT at (252, 220)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x03", "J_DHT11", "DHT11_DATA", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", 252, 220, 3))
elements.append(make_wire(246.92, 217.46, 238, 217.46))
elements.append(make_label("+3V3", 238, 217.46, 180))
elements.append(make_wire(246.92, 220.0, 238, 220.0))
elements.append(make_label("DHT_DATA", 238, 220.0, 180))
elements.append(make_wire(246.92, 222.54, 238, 222.54))
elements.append(make_label("GND", 238, 222.54, 180))

elements.append(make_symbol_instance("Device:R", "R_DHT", "4.7k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 252, 245, 2))
elements.append(make_wire(252, 241.19, 252, 237))
elements.append(make_label("+3V3", 252, 237, 90))
elements.append(make_wire(252, 248.81, 252, 253))
elements.append(make_label("DHT_DATA", 252, 253, 270))

# =============================================================
# KHỐI 6: MÀN HÌNH TFT ILI9341 + TOUCH XPT2046 (1x14 CHÂN) (BOT-RIGHT: X=280..410, Y=130..275)
# =============================================================
elements.append(make_box_frame(280, 130, 410, 275, "6. KHỐI MÀN HÌNH TFT ILI9341 & CẢM ỨNG XPT2046", "HÀNG RÀO HEADER 1x14 CHÂN TIÊU CHUẨN | DÙNG CHUNG BUS SPI PHẦN CỨNG"))

# J_TFT (Conn_01x14) at (350, 205)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x14", "J_TFT", "ILI9341_TOUCH_1x14", "Connector_PinHeader_2.54mm:PinHeader_1x14_P2.54mm_Vertical", 350, 205, 14))

tft_pin_nets = [
    (1, "+3V3"), (2, "GND"), (3, "TFT_CS"), (4, "TFT_RST"), (5, "TFT_DC"),
    (6, "SPI_MOSI"), (7, "SPI_SCK"), (8, "TFT_BL"), (9, "SPI_MISO"),
    (10, "SPI_SCK"), (11, "TOUCH_CS"), (12, "SPI_MOSI"), (13, "SPI_MISO"), (14, "NC")
]

for pin_num, net in tft_pin_nets:
    py = 205.0 - 15.24 + (pin_num - 1) * 2.54
    if net == "NC":
        elements.append(make_no_connect(344.92, py))
    else:
        elements.append(make_wire(344.92, py, 320, py))
        elements.append(make_label(net, 320, py, 180))

full_elements_str = "\n".join(elements)

sch_content = f"""(kicad_sch
\t(version 20260306)
\t(generator "eeschema")
\t(generator_version "10.0")
\t(uuid 51ff4b35-c339-4f08-9f0b-58ac5557d6e2)
\t(paper "A3")
\t(title_block
\t\t(title "SƠ ĐỒ NGUYÊN LÝ HỆ THỐNG SOLAR TRACKER ESP32 DUAL-AXIS")
\t\t(date "2026-10-21")
\t\t(rev "v3.1 - OFFICIAL 38-PIN ESP32")
\t\t(company "SOLAR TRACKER AUTOMATION")
\t\t(comment 1 "ESP32 DevKit V1 (38-Pin) + 2x TMC2208 Stepper Motor Drivers")
\t\t(comment 2 "TFT ILI9341 2.8\\" + Cảm ứng XPT2046 (Header 1x14 chân)")
\t\t(comment 3 "4x Module LM393 (4 Chân: VCC, GND, DO=NC, AO=ADC1) + 2x INA219")
\t\t(comment 4 "Nguồn 12V Ắc quy + 2 Công tắc ON/OFF + Nút Safe Restart GPIO 35")
\t)
\t(lib_symbols
{lib_symbols_str}
\t)
{full_elements_str}
\t(sheet_instances
\t\t(path "/"
\t\t\t(page "1")
\t\t)
\t)
)
"""

with open(sch_file, "w", encoding="utf-8") as f:
    f.write(sch_content)

print("SUCCESS: Updated user's machpcb.kicad_sch with 38-pin ESP32 at:", sch_file)

# Export PDF and SVG to verify
cmd_pdf = [r"D:\kicad\bin\kicad-cli.exe", "sch", "export", "pdf", "--output", os.path.join(target_dir, "machpcb_schematic.pdf"), sch_file]
res = subprocess.run(cmd_pdf, capture_output=True, text=True)
print("PDF export exit code:", res.returncode)

cmd_svg = [r"D:\kicad\bin\kicad-cli.exe", "sch", "export", "svg", "--output", os.path.join(target_dir, "machpcb_schematic.svg"), sch_file]
res_svg = subprocess.run(cmd_svg, capture_output=True, text=True)
print("SVG export exit code:", res_svg.returncode)
