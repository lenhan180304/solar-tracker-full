import os
import re
import uuid

kicad_dir = r"c:\Users\Admin\Downloads\solar_tracker_wifi\solar_tracker_kicad"
os.makedirs(kicad_dir, exist_ok=True)
sch_file = os.path.join(kicad_dir, "solar_tracker.kicad_sch")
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

# Symbols to embed
required_symbols = [
    ("Connector_Generic", "Conn_01x02"),
    ("Connector_Generic", "Conn_01x03"),
    ("Connector_Generic", "Conn_01x04"),
    ("Connector_Generic", "Conn_01x06"),
    ("Connector_Generic", "Conn_01x08"),
    ("Connector_Generic", "Conn_01x14"),
    ("Connector_Generic", "Conn_01x15"),
    ("Device", "R"),
    ("Device", "C_Polarized"),
    ("Switch", "SW_Push"),
    ("power", "+12V"),
    ("power", "+5V"),
    ("power", "+3V3"),
    ("power", "GND"),
]

lib_symbols_str = "\n".join([extract_full_symbol(lib, sym) for lib, sym in required_symbols])

# Helper for schematic symbol instance
def make_symbol_instance(lib_id, ref, val, footprint, x, y, pins_count=2, rot=0):
    pin_items = "\n".join([f'\t\t(pin "{i+1}" (uuid "{new_uuid()}"))' for i in range(pins_count)])
    return f"""\t(symbol
\t\t(lib_id "{lib_id}")
\t\t(at {x} {y} {rot})
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{new_uuid()}")
\t\t(property "Reference" "{ref}"
\t\t\t(at {x} {y-6} 0)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Value" "{val}"
\t\t\t(at {x} {y-3.5} 0)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Footprint" "{footprint}"
\t\t\t(at {x} {y} 0)
\t\t\t(hide yes)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
{pin_items}
\t)"""

def make_power_symbol(lib_id, val, x, y):
    return f"""\t(symbol
\t\t(lib_id "{lib_id}")
\t\t(at {x} {y} 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom no)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{new_uuid()}")
\t\t(property "Reference" "#PWR"
\t\t\t(at {x} {y+3} 0)
\t\t\t(hide yes)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Value" "{val}"
\t\t\t(at {x} {y-3} 0)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(pin "1" (uuid "{new_uuid()}"))
\t)"""

def make_wire(x1, y1, x2, y2):
    return f"""\t(wire
\t\t(pts (xy {x1} {y1}) (xy {x2} {y2}))
\t\t(stroke (width 0) (type default))
\t\t(uuid "{new_uuid()}")
\t)"""

def make_label(name, x, y, rot=0):
    return f"""\t(label "{name}"
\t\t(at {x} {y} {rot})
\t\t(effects (font (size 1.27 1.27)))
\t\t(uuid "{new_uuid()}")
\t)"""

def make_box_title(title, x, y, desc=""):
    return f"""\t(text "{title}\\n{desc}"
\t\t(exclude_from_sim no)
\t\t(at {x} {y} 0)
\t\t(effects (font (size 2.0 2.0) (bold yes)) (justify left bottom))
\t\t(uuid "{new_uuid()}")
\t)"""

elements = []

# =============================================================
# BLOCK 1: KHỐI NGUỒN 12V & 2 CÔNG TẮC NGUỒN (TOP-LEFT)
# =============================================================
elements.append(make_box_title("1. KHỐI NGUỒN CHÍNH & 2 CÔNG TẮC NGUỒN VẬT LÝ", 25, 30, "Ắc quy 12V -> SW1 (Tổng) -> Buck LM2596 (5V) -> ESP32 VIN; SW2 (Motor) -> VMOT 12V"))

# J_BAT (Conn_01x02) at (40, 50)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "J_BAT", "12V_BAT_IN", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 40, 50, 2))
elements.append(make_wire(34.92, 48.73, 25, 48.73))
elements.append(make_label("+12V_BAT", 25, 48.73, 180))
elements.append(make_wire(34.92, 51.27, 25, 51.27))
elements.append(make_label("GND", 25, 51.27, 180))

# SW1: Main Switch at (65, 50)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "SW1", "SW_MAIN_ON_OFF", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", 65, 50, 2))
elements.append(make_wire(59.92, 48.73, 50, 48.73))
elements.append(make_label("+12V_BAT", 50, 48.73, 180))
elements.append(make_wire(59.92, 51.27, 75, 51.27))
elements.append(make_label("+12V_SYS", 75, 51.27, 0))

# U_BUCK: Buck Converter 12V -> 5V at (95, 50)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", "U_BUCK", "BUCK_12V_TO_5V", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 95, 50, 4))
elements.append(make_wire(89.92, 46.19, 82, 46.19))
elements.append(make_label("+12V_SYS", 82, 46.19, 180))
elements.append(make_wire(89.92, 48.73, 82, 48.73))
elements.append(make_label("GND", 82, 48.73, 180))
elements.append(make_wire(89.92, 51.27, 108, 51.27))
elements.append(make_label("+5V", 108, 51.27, 0))
elements.append(make_wire(89.92, 53.81, 108, 53.81))
elements.append(make_label("GND", 108, 53.81, 0))

# SW2: Motor Switch at (125, 50)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "SW2", "SW_MOTOR_VMOT", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", 125, 50, 2))
elements.append(make_wire(119.92, 48.73, 114, 48.73))
elements.append(make_label("+12V_SYS", 114, 48.73, 180))
elements.append(make_wire(119.92, 51.27, 135, 51.27))
elements.append(make_label("+12V_MOT", 135, 51.27, 0))

# =============================================================
# BLOCK 2: KHỐI ĐO NĂNG LƯỢNG INA219 & TẤM PIN MẶT TRỜI PV (TOP-MID)
# =============================================================
elements.append(make_box_title("2. KHỐI ĐO DÒNG ÁP INA219 (I2C) & PIN PV", 155, 30, "INA219 #1 (PV, 0x40) đo tấm pin | INA219 #2 (BAT, 0x41) đo ắc quy"))

# J_PV: Solar Panel Input at (170, 50)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "J_PV", "SOLAR_PV_IN", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 170, 50, 2))
elements.append(make_wire(164.92, 48.73, 155, 48.73))
elements.append(make_label("PV_POS", 155, 48.73, 180))
elements.append(make_wire(164.92, 51.27, 155, 51.27))
elements.append(make_label("GND", 155, 51.27, 180))

# J_INA1: INA219 PV (Header 1x06) at (195, 55)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x06", "J_INA1", "INA219_PV_0x40", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", 195, 55, 6))
elements.append(make_wire(189.92, 48.73, 180, 48.73))
elements.append(make_label("+3V3", 180, 48.73, 180))
elements.append(make_wire(189.92, 51.27, 180, 51.27))
elements.append(make_label("GND", 180, 51.27, 180))
elements.append(make_wire(189.92, 53.81, 180, 53.81))
elements.append(make_label("I2C_SCL", 180, 53.81, 180))
elements.append(make_wire(189.92, 56.35, 180, 56.35))
elements.append(make_label("I2C_SDA", 180, 56.35, 180))
elements.append(make_wire(189.92, 58.89, 180, 58.89))
elements.append(make_label("PV_POS", 180, 58.89, 180))
elements.append(make_wire(189.92, 61.43, 180, 61.43))
elements.append(make_label("+12V_SYS", 180, 61.43, 180))

# J_INA2: INA219 BAT (Header 1x06) at (225, 55)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x06", "J_INA2", "INA219_BAT_0x41", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", 225, 55, 6))
elements.append(make_wire(219.92, 48.73, 210, 48.73))
elements.append(make_label("+3V3", 210, 48.73, 180))
elements.append(make_wire(219.92, 51.27, 210, 51.27))
elements.append(make_label("GND", 210, 51.27, 180))
elements.append(make_wire(219.92, 53.81, 210, 53.81))
elements.append(make_label("I2C_SCL", 210, 53.81, 180))
elements.append(make_wire(219.92, 56.35, 210, 56.35))
elements.append(make_label("I2C_SDA", 210, 56.35, 180))
elements.append(make_wire(219.92, 58.89, 210, 58.89))
elements.append(make_label("+12V_BAT", 210, 58.89, 180))
elements.append(make_wire(219.92, 61.43, 210, 61.43))
elements.append(make_label("+12V_SYS", 210, 61.43, 180))

# =============================================================
# BLOCK 3: KHỐI DRIVER ĐỘNG CƠ BƯỚC TMC2208 (TOP-RIGHT)
# =============================================================
elements.append(make_box_title("3. KHỐI DRIVER ĐỘNG CƠ BƯỚC TMC2208 (2 TRỤC)", 255, 30, "Driver 1: Ngang (Azimuth 1:51) | Driver 2: Dọc (Elevation 1:1) | EN chung D4"))

# DRV1: Driver Motor 1 (Left 8P at 270, 55, Right 8P at 290, 55)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV1_L", "TMC2208_M1_CTRL", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 270, 55, 8))
elements.append(make_wire(264.92, 46.19, 255, 46.19))
elements.append(make_label("TMC_EN", 255, 46.19, 180))
elements.append(make_wire(264.92, 61.43, 255, 61.43))
elements.append(make_label("M1_STEP", 255, 61.43, 180))
elements.append(make_wire(264.92, 63.97, 255, 63.97))
elements.append(make_label("M1_DIR", 255, 63.97, 180))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV1_R", "TMC2208_M1_PWR", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 295, 55, 8))
elements.append(make_wire(289.92, 46.19, 280, 46.19))
elements.append(make_label("GND", 280, 46.19, 180))
elements.append(make_wire(289.92, 48.73, 280, 48.73))
elements.append(make_label("+3V3", 280, 48.73, 180))
elements.append(make_wire(289.92, 51.27, 305, 51.27))
elements.append(make_label("M1_1B", 305, 51.27, 0))
elements.append(make_wire(289.92, 53.81, 305, 53.81))
elements.append(make_label("M1_1A", 305, 53.81, 0))
elements.append(make_wire(289.92, 56.35, 305, 56.35))
elements.append(make_label("M1_2A", 305, 56.35, 0))
elements.append(make_wire(289.92, 58.89, 305, 58.89))
elements.append(make_label("M1_2B", 305, 58.89, 0))
elements.append(make_wire(289.92, 61.43, 280, 61.43))
elements.append(make_label("GND", 280, 61.43, 180))
elements.append(make_wire(289.92, 63.97, 280, 63.97))
elements.append(make_label("+12V_MOT", 280, 63.97, 180))

# C1: Tụ lọc 100uF/35V at (315, 45)
elements.append(make_symbol_instance("Device:C_Polarized", "C1", "100uF/35V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", 315, 45, 2))
elements.append(make_wire(315, 41.19, 315, 38))
elements.append(make_label("+12V_MOT", 315, 38, 90))
elements.append(make_wire(315, 48.81, 315, 52))
elements.append(make_label("GND", 315, 52, 270))

# J_MOT1: Motor 1 Terminal (4P) at (335, 55)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", "J_MOT1", "MOTOR1_AZIMUTH", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal", 335, 55, 4))
elements.append(make_wire(329.92, 51.27, 320, 51.27))
elements.append(make_label("M1_1B", 320, 51.27, 180))
elements.append(make_wire(329.92, 53.81, 320, 53.81))
elements.append(make_label("M1_1A", 320, 53.81, 180))
elements.append(make_wire(329.92, 56.35, 320, 56.35))
elements.append(make_label("M1_2A", 320, 56.35, 180))
elements.append(make_wire(329.92, 58.89, 320, 58.89))
elements.append(make_label("M1_2B", 320, 58.89, 180))

# DRV2: Driver Motor 2 (Left 8P at 270, 85, Right 8P at 295, 85)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV2_L", "TMC2208_M2_CTRL", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 270, 85, 8))
elements.append(make_wire(264.92, 76.19, 255, 76.19))
elements.append(make_label("TMC_EN", 255, 76.19, 180))
elements.append(make_wire(264.92, 91.43, 255, 91.43))
elements.append(make_label("M2_STEP", 255, 91.43, 180))
elements.append(make_wire(264.92, 93.97, 255, 93.97))
elements.append(make_label("M2_DIR", 255, 93.97, 180))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV2_R", "TMC2208_M2_PWR", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 295, 85, 8))
elements.append(make_wire(289.92, 76.19, 280, 76.19))
elements.append(make_label("GND", 280, 76.19, 180))
elements.append(make_wire(289.92, 78.73, 280, 78.73))
elements.append(make_label("+3V3", 280, 78.73, 180))
elements.append(make_wire(289.92, 81.27, 305, 81.27))
elements.append(make_label("M2_1B", 305, 81.27, 0))
elements.append(make_wire(289.92, 83.81, 305, 83.81))
elements.append(make_label("M2_1A", 305, 83.81, 0))
elements.append(make_wire(289.92, 86.35, 305, 86.35))
elements.append(make_label("M2_2A", 305, 86.35, 0))
elements.append(make_wire(289.92, 88.89, 305, 88.89))
elements.append(make_label("M2_2B", 305, 88.89, 0))
elements.append(make_wire(289.92, 91.43, 280, 91.43))
elements.append(make_label("GND", 280, 91.43, 180))
elements.append(make_wire(289.92, 93.97, 280, 93.97))
elements.append(make_label("+12V_MOT", 280, 93.97, 180))

# C2: Tụ lọc 100uF/35V at (315, 75)
elements.append(make_symbol_instance("Device:C_Polarized", "C2", "100uF/35V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", 315, 75, 2))
elements.append(make_wire(315, 71.19, 315, 68))
elements.append(make_label("+12V_MOT", 315, 68, 90))
elements.append(make_wire(315, 78.81, 315, 82))
elements.append(make_label("GND", 315, 82, 270))

# J_MOT2: Motor 2 Terminal (4P) at (335, 85)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", "J_MOT2", "MOTOR2_ELEVATION", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal", 335, 85, 4))
elements.append(make_wire(329.92, 81.27, 320, 81.27))
elements.append(make_label("M2_1B", 320, 81.27, 180))
elements.append(make_wire(329.92, 83.81, 320, 83.81))
elements.append(make_label("M2_1A", 320, 83.81, 180))
elements.append(make_wire(329.92, 86.35, 320, 86.35))
elements.append(make_label("M2_2A", 320, 86.35, 180))
elements.append(make_wire(329.92, 88.89, 320, 88.89))
elements.append(make_label("M2_2B", 320, 88.89, 180))

# =============================================================
# BLOCK 4: KHỐI CẢM BIẾN QUANG TRỞ LM393 (4 CHÂN) (BOT-LEFT)
# =============================================================
elements.append(make_box_title("4. KHỐI CẢM BIẾN QUANG TRỞ LM393 (4 CHÂN - VCC, GND, DO, AO)", 25, 115, "Chân AO nối trực tiếp vào ADC1 của ESP32 (12-bit), chân DO để trống, VCC nối 3.3V"))

ldrs = [
    ("J_LDR_TL", "LM393_TL (Top-Left)", "LDR_TL", 40, 135),
    ("J_LDR_TR", "LM393_TR (Top-Right)", "LDR_TR", 40, 160),
    ("J_LDR_BL", "LM393_BL (Bottom-Left)", "LDR_BL", 40, 185),
    ("J_LDR_BR", "LM393_BR (Bottom-Right)", "LDR_BR", 40, 210)
]

for ref, val, ao_net, x, y in ldrs:
    elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", ref, val, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", x, y, 4))
    elements.append(make_wire(x - 5.08, y - 3.81, x - 15, y - 3.81))
    elements.append(make_label("+3V3", x - 15, y - 3.81, 180))
    elements.append(make_wire(x - 5.08, y - 1.27, x - 15, y - 1.27))
    elements.append(make_label("GND", x - 15, y - 1.27, 180))
    elements.append(make_wire(x - 5.08, y + 1.27, x - 12, y + 1.27))
    elements.append(make_label("NC", x - 12, y + 1.27, 180))
    elements.append(make_wire(x - 5.08, y + 3.81, x - 15, y + 3.81))
    elements.append(make_label(ao_net, x - 15, y + 3.81, 180))

# =============================================================
# BLOCK 5: VI ĐIỀU KHIỂN ESP32 DevKit V1 (30 CHÂN) (BOT-MID)
# =============================================================
elements.append(make_box_title("5. VI ĐIỀU KHIỂN ESP32 DevKit V1 (30 CHÂN) & NÚT RESTART", 130, 115, "Wi-Fi AP Dashboard + Nút nhấn vật lý rời Safe Restart GPIO 35 (trở kéo 10k lên 3.3V)"))

# ESP32 Row 1 (Left 15P) at (150, 180)
# 1:3V3, 2:EN, 3:VP(36), 4:VN(39), 5:D34, 6:D35, 7:D32, 8:D33, 9:D25, 10:D26, 11:D27, 12:D14, 13:D12, 14:D13, 15:GND
elements.append(make_symbol_instance("Connector_Generic:Conn_01x15", "U1_L", "ESP32_PIN1_15", "Connector_PinHeader_2.54mm:PinHeader_1x15_P2.54mm_Vertical", 150, 180, 15))
left_nets = [
    (1, "+3V3"), (2, "EN"), (3, "LDR_TL"), (4, "LDR_TR"), (5, "NC"),
    (6, "BTN_RESTART"), (7, "LDR_BL"), (8, "LDR_BR"), (9, "M1_STEP"),
    (10, "M2_STEP"), (11, "TFT_BL"), (12, "M1_DIR"), (13, "NC"), (14, "DHT_DATA"), (15, "GND")
]
for pin_num, net in left_nets:
    py = 180 - 17.78 + (pin_num - 1) * 2.54
    elements.append(make_wire(144.92, py, 132, py))
    elements.append(make_label(net, 132, py, 180))

# ESP32 Row 2 (Right 15P) at (200, 180)
# 1:VIN, 2:GND, 3:D15, 4:D2, 5:D4, 6:D16, 7:D17, 8:D5, 9:D18, 10:D19, 11:D21, 12:RX0, 13:TX0, 14:D22, 15:D23
elements.append(make_symbol_instance("Connector_Generic:Conn_01x15", "U1_R", "ESP32_PIN16_30", "Connector_PinHeader_2.54mm:PinHeader_1x15_P2.54mm_Vertical", 200, 180, 15))
right_nets = [
    (1, "+5V"), (2, "GND"), (3, "M2_DIR"), (4, "TFT_DC"), (5, "TMC_EN"),
    (6, "TFT_RST"), (7, "TOUCH_CS"), (8, "TFT_CS"), (9, "SPI_SCK"),
    (10, "SPI_MISO"), (11, "I2C_SDA"), (12, "NC"), (13, "NC"), (14, "I2C_SCL"), (15, "SPI_MOSI")
]
for pin_num, net in right_nets:
    py = 180 - 17.78 + (pin_num - 1) * 2.54
    elements.append(make_wire(194.92, py, 215, py))
    elements.append(make_label(net, 215, py, 0))

# Nút Safe Restart SW_RST & R_RST at (105, 175)
elements.append(make_symbol_instance("Switch:SW_Push", "SW_RST", "BTN_RESTART", "Button_Switch_THT:SW_PUSH_6mm", 105, 175, 2))
elements.append(make_wire(105, 171.19, 105, 165))
elements.append(make_label("BTN_RESTART", 105, 165, 90))
elements.append(make_wire(105, 178.81, 105, 185))
elements.append(make_label("GND", 105, 185, 270))

# R_RST 10k Pull-up
elements.append(make_symbol_instance("Device:R", "R_RST", "10k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 105, 150, 2))
elements.append(make_wire(105, 146.19, 105, 140))
elements.append(make_label("+3V3", 105, 140, 90))
elements.append(make_wire(105, 153.81, 105, 160))
elements.append(make_label("BTN_RESTART", 105, 160, 270))

# J_DHT11 & R_DHT at (105, 215)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x03", "J_DHT11", "DHT11", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", 105, 215, 3))
elements.append(make_wire(99.92, 212.46, 92, 212.46))
elements.append(make_label("+3V3", 92, 212.46, 180))
elements.append(make_wire(99.92, 215, 92, 215))
elements.append(make_label("DHT_DATA", 92, 215, 180))
elements.append(make_wire(99.92, 217.54, 92, 217.54))
elements.append(make_label("GND", 92, 217.54, 180))

elements.append(make_symbol_instance("Device:R", "R_DHT", "4.7k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 105, 235, 2))
elements.append(make_wire(105, 231.19, 105, 226))
elements.append(make_label("+3V3", 105, 226, 90))
elements.append(make_wire(105, 238.81, 105, 243))
elements.append(make_label("DHT_DATA", 105, 243, 270))

# =============================================================
# BLOCK 6: MÀN HÌNH TFT ILI9341 2.8" & TOUCH XPT2046 (BOT-RIGHT)
# =============================================================
elements.append(make_box_title("6. KHỐI MÀN HÌNH TFT ILI9341 & CẢM ỨNG XPT2046 (HEADER 1x14 CHÂN)", 250, 115, "Dùng chung bus SPI phần cứng ESP32 (SCK=D18, MOSI=D23, MISO=D19); CS riêng biệt"))

# J_TFT (Conn_01x14) at (295, 180)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x14", "J_TFT", "ILI9341_TOUCH_1x14", "Connector_PinHeader_2.54mm:PinHeader_1x14_P2.54mm_Vertical", 295, 180, 14))

tft_nets = [
    (1, "+3V3"), (2, "GND"), (3, "TFT_CS"), (4, "TFT_RST"), (5, "TFT_DC"),
    (6, "SPI_MOSI"), (7, "SPI_SCK"), (8, "TFT_BL"), (9, "SPI_MISO"),
    (10, "SPI_SCK"), (11, "TOUCH_CS"), (12, "SPI_MOSI"), (13, "SPI_MISO"), (14, "NC")
]

for pin_num, net in tft_nets:
    py = 180 - 16.51 + (pin_num - 1) * 2.54
    elements.append(make_wire(289.92, py, 275, py))
    elements.append(make_label(net, 275, py, 180))

# Power symbols for visual completeness
elements.append(make_power_symbol("power:+12V", "+12V_SYS", 370, 50))
elements.append(make_power_symbol("power:+5V", "+5V", 370, 70))
elements.append(make_power_symbol("power:+3V3", "+3V3", 370, 90))
elements.append(make_power_symbol("power:GND", "GND", 370, 110))

# Assemble schematic
full_elements_str = "\n".join(elements)

sch_content = f"""(kicad_sch
\t(version 20260101)
\t(generator "eeschema")
\t(generator_version "10.0")
\t(uuid "{new_uuid()}")
\t(paper "A3")
\t(title_block
\t\t(title "HE THONG DIEU KHIEN SOLAR TRACKER DUAL-AXIS ESP32")
\t\t(date "2026-10-21")
\t\t(rev "v2.0")
\t\t(company "SOLAR TRACKER PROJECT")
\t\t(comment 1 "ESP32 DevKit V1 + 2x TMC2208 Stepper Drivers + 2x INA219")
\t\t(comment 2 "TFT ILI9341 2.8\\" + XPT2046 Touch (Header 1x14 Chân)")
\t\t(comment 3 "4x Module LM393 (4 Chân: VCC, GND, DO=NC, AO=ADC1)")
\t\t(comment 4 "Nguon 12V Ac Quy + 2 Cong tac ON/OFF (Tong & Motor) + Nut Safe Restart GPIO 35")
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

print("SUCCESS: Generated complete KiCad 10 schematic at:", sch_file)
