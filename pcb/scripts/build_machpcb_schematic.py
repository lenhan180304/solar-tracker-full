import os
import re
import uuid
import json

kicad_dir = r"c:\Users\Admin\Downloads\solar_tracker_wifi\solar_tracker_kicad"
os.makedirs(kicad_dir, exist_ok=True)
sch_file = os.path.join(kicad_dir, "machpcb.kicad_sch")
pro_file = os.path.join(kicad_dir, "machpcb.kicad_pro")
sym_dir = r"D:\kicad\share\kicad\symbols"

def new_uuid():
    return str(uuid.uuid4())

# -------------------------------------------------------------
# 1. EXTRACT REAL KICAD 10 SYMBOLS WITH EMBEDDED PINS
# -------------------------------------------------------------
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

# -------------------------------------------------------------
# 2. SCHEMATIC GENERATOR HELPERS
# -------------------------------------------------------------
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
\t\t\t(at {x:.2f} {y-2.54:.2f} 0)
\t\t\t(effects (font (size 1.1 1.1)))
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
\t\t(effects (font (size 1.27 1.27)))
\t\t(uuid "{new_uuid()}")
\t)"""

def make_box_frame(x1, y1, x2, y2, title, desc=""):
    lines = [
        f"""\t(polyline
\t\t(pts (xy {x1} {y1}) (xy {x2} {y1}))
\t\t(stroke (width 0.3) (type dash))
\t\t(uuid "{new_uuid()}")
\t)""",
        f"""\t(polyline
\t\t(pts (xy {x2} {y1}) (xy {x2} {y2}))
\t\t(stroke (width 0.3) (type dash))
\t\t(uuid "{new_uuid()}")
\t)""",
        f"""\t(polyline
\t\t(pts (xy {x2} {y2}) (xy {x1} {y2}))
\t\t(stroke (width 0.3) (type dash))
\t\t(uuid "{new_uuid()}")
\t)""",
        f"""\t(polyline
\t\t(pts (xy {x1} {y2}) (xy {x1} {y1}))
\t\t(stroke (width 0.3) (type dash))
\t\t(uuid "{new_uuid()}")
\t)""",
        f"""\t(text "{title}\\n{desc}"
\t\t(exclude_from_sim no)
\t\t(at {x1+3} {y1+7} 0)
\t\t(effects (font (size 2.2 2.2) (bold yes)) (justify left bottom))
\t\t(uuid "{new_uuid()}")
\t)"""
    ]
    return "\n".join(lines)

elements = []

# =============================================================
# KHỐI 1: NGUỒN 12V ẮC QUY & 2 CÔNG TẮC (TOP-LEFT: X=20..140, Y=25..120)
# =============================================================
elements.append(make_box_frame(20, 25, 140, 120, "1. KHỐI NGUỒN CHÍNH & 2 CÔNG TẮC VẬT LÝ (ON/OFF)", "Ắc quy 12V -> SW1 (Tổng) -> Buck LM2596 (5V) -> ESP32 VIN; SW2 (Motor) -> VMOT 12V"))

# J_BAT (Conn_01x02) at (45, 60)
# Pin 1: (45 - 5.08, 60 - 0) = (39.92, 60.0)
# Pin 2: (45 - 5.08, 60 + 2.54) = (39.92, 62.54)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "J_BAT", "12V_BAT_IN", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 45, 60, 2))
elements.append(make_wire(39.92, 60.0, 28, 60.0))
elements.append(make_label("+12V_BAT", 28, 60.0, 180))
elements.append(make_wire(39.92, 62.54, 28, 62.54))
elements.append(make_label("GND", 28, 62.54, 180))

# SW1: Main Switch (Conn_01x02) at (75, 60)
# Pin 1: (75 - 5.08, 60 - 0) = (69.92, 60.0)
# Pin 2: (75 - 5.08, 60 + 2.54) = (69.92, 62.54)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "SW1", "SW_MAIN_ON_OFF", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", 75, 60, 2))
elements.append(make_wire(69.92, 60.0, 58, 60.0))
elements.append(make_label("+12V_BAT", 58, 60.0, 180))
elements.append(make_wire(69.92, 62.54, 85, 62.54))
elements.append(make_label("+12V_SYS", 85, 62.54, 0))

# U_BUCK: Buck 12V -> 5V (Conn_01x04) at (115, 60)
# Pin 1 (IN+):  (115 - 5.08, 60 - 2.54) = (109.92, 57.46)
# Pin 2 (IN-):  (115 - 5.08, 60)        = (109.92, 60.0)
# Pin 3 (OUT+): (115 - 5.08, 60 + 2.54) = (109.92, 62.54)
# Pin 4 (OUT-): (115 - 5.08, 60 + 5.08) = (109.92, 65.08)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", "U_BUCK", "BUCK_LM2596_5V", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 115, 60, 4))
elements.append(make_wire(109.92, 57.46, 98, 57.46))
elements.append(make_label("+12V_SYS", 98, 57.46, 180))
elements.append(make_wire(109.92, 60.0, 98, 60.0))
elements.append(make_label("GND", 98, 60.0, 180))
elements.append(make_wire(109.92, 62.54, 128, 62.54))
elements.append(make_label("+5V", 128, 62.54, 0))
elements.append(make_wire(109.92, 65.08, 128, 65.08))
elements.append(make_label("GND", 128, 65.08, 0))

# SW2: Motor Switch (Conn_01x02) at (75, 95)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "SW2", "SW_MOTOR_VMOT", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", 75, 95, 2))
elements.append(make_wire(69.92, 95.0, 58, 95.0))
elements.append(make_label("+12V_SYS", 58, 95.0, 180))
elements.append(make_wire(69.92, 97.54, 88, 97.54))
elements.append(make_label("+12V_MOT", 88, 97.54, 0))

# =============================================================
# KHỐI 2: ĐO NĂNG LƯỢNG INA219 (I2C) & PIN PV (TOP-MID: X=148..265, Y=25..120)
# =============================================================
elements.append(make_box_frame(148, 25, 265, 120, "2. KHỐI ĐO DÒNG ÁP INA219 (I2C) & TẤM PIN PV", "INA219 #1 (PV - 0x40) đo tấm pin | INA219 #2 (BAT - 0x41) đo ắc quy"))

# J_PV (Conn_01x02) at (175, 60)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x02", "J_PV", "SOLAR_PV_IN", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 175, 60, 2))
elements.append(make_wire(169.92, 60.0, 156, 60.0))
elements.append(make_label("PV_POS", 156, 60.0, 180))
elements.append(make_wire(169.92, 62.54, 156, 62.54))
elements.append(make_label("GND", 156, 62.54, 180))

# J_INA1: INA219 PV (Conn_01x06) at (205, 65)
# Pins 1..6 offset Y: 65 - (5.08 - (i-1)*2.54)
ina_pins = ["+3V3", "GND", "I2C_SCL", "I2C_SDA", "PV_POS", "+12V_SYS"]
elements.append(make_symbol_instance("Connector_Generic:Conn_01x06", "J_INA1", "INA219_PV_0x40", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", 205, 65, 6))
for i, net in enumerate(ina_pins):
    py = 65.0 - 5.08 + i * 2.54
    elements.append(make_wire(199.92, py, 188, py))
    elements.append(make_label(net, 188, py, 180))

# J_INA2: INA219 BAT (Conn_01x06) at (240, 65)
ina2_pins = ["+3V3", "GND", "I2C_SCL", "I2C_SDA", "+12V_BAT", "+12V_SYS"]
elements.append(make_symbol_instance("Connector_Generic:Conn_01x06", "J_INA2", "INA219_BAT_0x41", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", 240, 65, 6))
for i, net in enumerate(ina2_pins):
    py = 65.0 - 5.08 + i * 2.54
    elements.append(make_wire(234.92, py, 222, py))
    elements.append(make_label(net, 222, py, 180))

# =============================================================
# KHỐI 3: 2 DRIVER ĐỘNG CƠ BƯỚC TMC2208 (TOP-RIGHT: X=272..410, Y=25..120)
# =============================================================
elements.append(make_box_frame(272, 25, 410, 120, "3. KHỐI DRIVER ĐỘNG CƠ BƯỚC TMC2208 (2 TRỤC)", "Motor 1: Ngang (Azimuth 1:51) | Motor 2: Dọc (Elevation 1:1) | EN chung D4"))

# DRV1: Motor 1 (Conn_01x08 Left & Right) at (295, 60) and (325, 60)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV1_L", "TMC2208_M1_CTRL", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 295, 60, 8))
# Pin 1 = EN, Pin 7 = STEP, Pin 8 = DIR
elements.append(make_wire(289.92, 51.11, 278, 51.11))
elements.append(make_label("TMC_EN", 278, 51.11, 180))
elements.append(make_wire(289.92, 66.35, 278, 66.35))
elements.append(make_label("M1_STEP", 278, 66.35, 180))
elements.append(make_wire(289.92, 68.89, 278, 68.89))
elements.append(make_label("M1_DIR", 278, 68.89, 180))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV1_R", "TMC2208_M1_PWR", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 325, 60, 8))
# Pin 1: GND, Pin 2: 3V3, Pin 3..6: 1B 1A 2A 2B, Pin 7: GND, Pin 8: VMOT
m1_pwr = ["GND", "+3V3", "M1_1B", "M1_1A", "M1_2A", "M1_2B", "GND", "+12V_MOT"]
for i, net in enumerate(m1_pwr):
    py = 60.0 - 7.62 + i * 2.54
    side = 338 if "M1_" in net else 312
    rot = 0 if "M1_" in net else 180
    elements.append(make_wire(319.92, py, side, py))
    elements.append(make_label(net, side, py, rot))

# C1: 100uF/35V at (345, 48)
elements.append(make_symbol_instance("Device:C_Polarized", "C1", "100uF/35V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", 345, 48, 2))
elements.append(make_wire(345, 44.19, 345, 40))
elements.append(make_label("+12V_MOT", 345, 40, 90))
elements.append(make_wire(345, 51.81, 345, 55))
elements.append(make_label("GND", 345, 55, 270))

# J_MOT1: Motor 1 Terminal (Conn_01x04) at (380, 60)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", "J_MOT1", "MOTOR1_AZIMUTH", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal", 380, 60, 4))
for i, net in enumerate(["M1_1B", "M1_1A", "M1_2A", "M1_2B"]):
    py = 60.0 - 2.54 + i * 2.54
    elements.append(make_wire(374.92, py, 362, py))
    elements.append(make_label(net, 362, py, 180))

# DRV2: Motor 2 (Conn_01x08 Left & Right) at (295, 95) and (325, 95)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV2_L", "TMC2208_M2_CTRL", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 295, 95, 8))
elements.append(make_wire(289.92, 86.11, 278, 86.11))
elements.append(make_label("TMC_EN", 278, 86.11, 180))
elements.append(make_wire(289.92, 101.35, 278, 101.35))
elements.append(make_label("M2_STEP", 278, 101.35, 180))
elements.append(make_wire(289.92, 103.89, 278, 103.89))
elements.append(make_label("M2_DIR", 278, 103.89, 180))

elements.append(make_symbol_instance("Connector_Generic:Conn_01x08", "DRV2_R", "TMC2208_M2_PWR", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", 325, 95, 8))
m2_pwr = ["GND", "+3V3", "M2_1B", "M2_1A", "M2_2A", "M2_2B", "GND", "+12V_MOT"]
for i, net in enumerate(m2_pwr):
    py = 95.0 - 7.62 + i * 2.54
    side = 338 if "M2_" in net else 312
    rot = 0 if "M2_" in net else 180
    elements.append(make_wire(319.92, py, side, py))
    elements.append(make_label(net, side, py, rot))

# C2: 100uF/35V at (345, 83)
elements.append(make_symbol_instance("Device:C_Polarized", "C2", "100uF/35V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", 345, 83, 2))
elements.append(make_wire(345, 79.19, 345, 75))
elements.append(make_label("+12V_MOT", 345, 75, 90))
elements.append(make_wire(345, 86.81, 345, 90))
elements.append(make_label("GND", 345, 90, 270))

# J_MOT2: Motor 2 Terminal (Conn_01x04) at (380, 95)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", "J_MOT2", "MOTOR2_ELEVATION", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal", 380, 95, 4))
for i, net in enumerate(["M2_1B", "M2_1A", "M2_2A", "M2_2B"]):
    py = 95.0 - 2.54 + i * 2.54
    elements.append(make_wire(374.92, py, 362, py))
    elements.append(make_label(net, 362, py, 180))

# =============================================================
# KHỐI 4: 4 CẢM BIẾN QUANG TRỞ LM393 (4 CHÂN) (BOT-LEFT: X=20..130, Y=130..275)
# =============================================================
elements.append(make_box_frame(20, 130, 130, 275, "4. KHỐI CẢM BIẾN QUANG TRỞ LM393 (4 CHÂN - VCC, GND, DO, AO)", "Chân AO nối vào ADC1 (12-bit) của ESP32 | Chân DO để trống (NC) | VCC nối 3.3V"))

ldr_data = [
    ("J_LDR_TL", "LM393_TL (Trên-Trái)", "LDR_TL (GPIO 36 / VP)", "LDR_TL", 48, 155),
    ("J_LDR_TR", "LM393_TR (Trên-Phải)", "LDR_TR (GPIO 39 / VN)", "LDR_TR", 48, 185),
    ("J_LDR_BL", "LM393_BL (Dưới-Trái)", "LDR_BL (GPIO 32)",      "LDR_BL", 48, 215),
    ("J_LDR_BR", "LM393_BR (Dưới-Phải)", "LDR_BR (GPIO 33)",      "LDR_BR", 48, 245),
]

for ref, val, title_sub, ao_net, x, y in ldr_data:
    elements.append(make_symbol_instance("Connector_Generic:Conn_01x04", ref, val, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", x, y, 4))
    # Pin 1: VCC, Pin 2: GND, Pin 3: DO (NC), Pin 4: AO
    elements.append(make_wire(x - 5.08, y - 2.54, x - 18, y - 2.54))
    elements.append(make_label("+3V3", x - 18, y - 2.54, 180))
    elements.append(make_wire(x - 5.08, y, x - 18, y))
    elements.append(make_label("GND", x - 18, y, 180))
    elements.append(make_wire(x - 5.08, y + 2.54, x - 14, y + 2.54))
    elements.append(make_label("NC", x - 14, y + 2.54, 180))
    elements.append(make_wire(x - 5.08, y + 5.08, x - 18, y + 5.08))
    elements.append(make_label(ao_net, x - 18, y + 5.08, 180))

# =============================================================
# KHỐI 5: VI ĐIỀU KHIỂN TRUNG TÂM ESP32 & NÚT RESTART (BOT-MID: X=138..272, Y=130..275)
# =============================================================
elements.append(make_box_frame(138, 130, 272, 275, "5. VI ĐIỀU KHIỂN TRUNG TÂM ESP32 DevKit V1 (30 CHÂN)", "Wi-Fi AP Dashboard + Thuật toán Hybrid MPPT P&O + Nút Safe Restart (GPIO 35)"))

# ESP32 Row 1 (Left 15P) at (168, 205)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x15", "U1_L", "ESP32_PIN1_15", "Connector_PinHeader_2.54mm:PinHeader_1x15_P2.54mm_Vertical", 168, 205, 15))
esp32_left = [
    (1, "+3V3"), (2, "EN"), (3, "LDR_TL"), (4, "LDR_TR"), (5, "NC"),
    (6, "BTN_RESTART"), (7, "LDR_BL"), (8, "LDR_BR"), (9, "M1_STEP"),
    (10, "M2_STEP"), (11, "TFT_BL"), (12, "M1_DIR"), (13, "NC"), (14, "DHT_DATA"), (15, "GND")
]
for pin_num, net in esp32_left:
    py = 205.0 - 17.78 + (pin_num - 1) * 2.54
    elements.append(make_wire(162.92, py, 148, py))
    elements.append(make_label(net, 148, py, 180))

# ESP32 Row 2 (Right 15P) at (215, 205)
elements.append(make_symbol_instance("Connector_Generic:Conn_01x15", "U1_R", "ESP32_PIN16_30", "Connector_PinHeader_2.54mm:PinHeader_1x15_P2.54mm_Vertical", 215, 205, 15))
esp32_right = [
    (1, "+5V"), (2, "GND"), (3, "M2_DIR"), (4, "TFT_DC"), (5, "TMC_EN"),
    (6, "TFT_RST"), (7, "TOUCH_CS"), (8, "TFT_CS"), (9, "SPI_SCK"),
    (10, "SPI_MISO"), (11, "I2C_SDA"), (12, "NC"), (13, "NC"), (14, "I2C_SCL"), (15, "SPI_MOSI")
]
for pin_num, net in esp32_right:
    py = 205.0 - 17.78 + (pin_num - 1) * 2.54
    elements.append(make_wire(209.92, py, 228, py))
    elements.append(make_label(net, 228, py, 0))

# Nút Safe Restart SW_RST & R_RST at (252, 160)
elements.append(make_symbol_instance("Switch:SW_Push", "SW_RST", "BTN_RESTART_GPIO35", "Button_Switch_THT:SW_PUSH_6mm", 252, 160, 2))
elements.append(make_wire(252, 156.19, 252, 150))
elements.append(make_label("BTN_RESTART", 252, 150, 90))
elements.append(make_wire(252, 163.81, 252, 170))
elements.append(make_label("GND", 252, 170, 270))

# R_RST: 10k Pull-up at (252, 185)
elements.append(make_symbol_instance("Device:R", "R_RST", "10k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 252, 185, 2))
elements.append(make_wire(252, 181.19, 252, 177))
elements.append(make_label("+3V3", 252, 177, 90))
elements.append(make_wire(252, 188.81, 252, 193))
elements.append(make_label("BTN_RESTART", 252, 193, 270))

# J_DHT11 (Conn_01x03) & R_DHT at (252, 220)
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
    (1, "+3V3", "1: VCC (3.3V)"),
    (2, "GND", "2: GND"),
    (3, "TFT_CS", "3: CS (GPIO 5)"),
    (4, "TFT_RST", "4: RESET (GPIO 16)"),
    (5, "TFT_DC", "5: DC (GPIO 2)"),
    (6, "SPI_MOSI", "6: SDI/MOSI (GPIO 23)"),
    (7, "SPI_SCK", "7: SCK (GPIO 18)"),
    (8, "TFT_BL", "8: LED/BL (GPIO 27)"),
    (9, "SPI_MISO", "9: SDO/MISO (GPIO 19)"),
    (10, "SPI_SCK", "10: T_CLK (GPIO 18)"),
    (11, "TOUCH_CS", "11: T_CS (GPIO 17)"),
    (12, "SPI_MOSI", "12: T_DIN (GPIO 23)"),
    (13, "SPI_MISO", "13: T_DO (GPIO 19)"),
    (14, "NC", "14: T_IRQ (NC)")
]

for pin_num, net, comment in tft_pin_nets:
    py = 205.0 - 15.24 + (pin_num - 1) * 2.54
    elements.append(make_wire(344.92, py, 320, py))
    elements.append(make_label(net, 320, py, 180))

full_elements_str = "\n".join(elements)

# Final Schematic Content
sch_content = f"""(kicad_sch
\t(version 20260101)
\t(generator "eeschema")
\t(generator_version "10.0")
\t(uuid "{new_uuid()}")
\t(paper "A3")
\t(title_block
\t\t(title "SƠ ĐỒ NGUYÊN LÝ HỆ THỐNG SOLAR TRACKER ESP32 DUAL-AXIS")
\t\t(date "2026-10-21")
\t\t(rev "v3.0 - OFFICIAL")
\t\t(company "SOLAR TRACKER AUTOMATION")
\t\t(comment 1 "ESP32 DevKit V1 + 2x TMC2208 Stepper Motor Drivers")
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

print("SUCCESS: Generated machpcb.kicad_sch at:", sch_file)

# -------------------------------------------------------------
# 3. CREATE machpcb.kicad_pro (Project File)
# -------------------------------------------------------------
pro_data = {
    "board": {
        "design_settings": {
            "defaults": {
                "board_outline_line_width": 0.15,
                "copper_line_width": 0.25,
                "copper_text_size_h": 1.5,
                "copper_text_size_v": 1.5,
                "copper_text_thickness": 0.3,
                "silk_line_width": 0.15,
                "silk_text_size_h": 1.0,
                "silk_text_size_v": 1.0
            }
        }
    },
    "meta": {
        "filename": "machpcb.kicad_pro",
        "version": 1
    },
    "sheets": [
        ["machpcb.kicad_sch", ""]
    ]
}

with open(pro_file, "w", encoding="utf-8") as f:
    json.dump(pro_data, f, indent=2)

print("SUCCESS: Generated machpcb.kicad_pro at:", pro_file)
