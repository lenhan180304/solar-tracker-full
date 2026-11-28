import re

netlist_file = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.net"
with open(netlist_file, "r", encoding="utf-8") as f:
    content = f.read()

# Net matches
net_matches = re.finditer(r'\(net\s+\(code "(\d+)"\)\s+\(name "([^"]+)"\)([\s\S]*?)\n\t\t\)', content)

u1_net = {}
all_nets = {}

for m in net_matches:
    code = m.group(1)
    name = m.group(2)
    body = m.group(3)
    nodes = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', body)
    all_nets[name] = nodes
    for ref, pin in nodes:
        if ref == "U1":
            u1_net[int(pin)] = name

# Parse schematic for U1 pin names/functions
sch_file = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_sch"
with open(sch_file, "r", encoding="utf-8") as f:
    sch = f.read()

# Standard ESP32 38-pin DevKit (NodeMCU-32S / ESP32-WROOM-32) pin map
esp32_38p_names = {
    1: "3V3",
    2: "EN",
    3: "SENSOR_VP / GPIO36",
    4: "SENSOR_VN / GPIO39",
    5: "IO34 / GPIO34",
    6: "IO35 / GPIO35",
    7: "IO32 / GPIO32",
    8: "IO33 / GPIO33",
    9: "IO25 / GPIO25",
    10: "IO26 / GPIO26",
    11: "IO27 / GPIO27",
    12: "IO14 / GPIO14",
    13: "IO12 / GPIO12",
    14: "GND",
    15: "IO13 / GPIO13",
    16: "SD2 / IO9",
    17: "SD3 / IO10",
    18: "CMD / IO11",
    19: "5V / VIN",
    20: "GND",
    21: "IO23 / GPIO23",
    22: "IO22 / GPIO22",
    23: "TX0 / IO1",
    24: "RX0 / IO3",
    25: "IO21 / GPIO21",
    26: "GND",
    27: "IO19 / GPIO19",
    28: "IO18 / GPIO18",
    29: "IO5 / GPIO5",
    30: "IO17 / GPIO17",
    31: "IO16 / GPIO16",
    32: "IO4 / GPIO4",
    33: "IO0 / GPIO0",
    34: "IO2 / GPIO2",
    35: "IO15 / GPIO15",
    36: "SD1 / IO8",
    37: "SD0 / IO7",
    38: "CLK / IO6",
}

print("================================================================================")
print("             SO SÁNH CHÂN THỰC TẾ TRÊN MẠCH VỚI GHICHUCHAN.TXT")
print("================================================================================")

# List of all requirements from ghichuchan.txt
requirements = [
    # 1. Quang trở LM393
    ("LM393 TL AO", "GPIO 36 (SENSOR_VP)", 3, "/LDR_TL", "J_LDR_TL:4 (AO)"),
    ("LM393 TR AO", "GPIO 39 (SENSOR_VN)", 4, "/LDR_TR", "J_LDR_TR:4 (AO)"),
    ("LM393 BL AO", "GPIO 32", 7, "/LDR_BL", "J_LDR_BL:4 (AO)"),
    ("LM393 BR AO", "GPIO 33", 8, "/LDR_BR", "J_LDR_BR:4 (AO)"),
    
    # 2. Động cơ bước TMC2208
    ("Motor 1 (Azimuth) STEP", "GPIO 25", 9, "/M1_STEP", "DRV1_L:7 (STEP)"),
    ("Motor 1 (Azimuth) DIR",  "GPIO 14", 12, "/M1_DIR",  "DRV1_L:8 (DIR)"),
    ("Motor 2 (Elevation) STEP", "GPIO 26", 10, "/M2_STEP", "DRV2_L:7 (STEP)"),
    ("Motor 2 (Elevation) DIR",  "GPIO 15", 35, "/M2_DIR",  "DRV2_L:8 (DIR)"),
    ("TMC ENABLE (Chung)", "GPIO 4", 32, "/TMC_EN", "DRV1_L:1 & DRV2_L:1 (EN)"),
    
    # 3. Cảm biến dòng áp INA219 (I2C)
    ("INA219 SDA", "GPIO 21", 25, "/I2C_SDA", "J_INA1:4 & J_INA2:4 (SDA)"),
    ("INA219 SCL", "GPIO 22", 22, "/I2C_SCL", "J_INA1:3 & J_INA2:3 (SCL)"),
    
    # 4. Màn hình TFT ILI9341 & Cảm ứng XPT2046 (SPI)
    ("TFT CS",    "GPIO 5",  29, "/TFT_CS",    "J_TFT:3 (CS)"),
    ("TFT DC",    "GPIO 2",  34, "/TFT_DC",    "J_TFT:5 (DC)"),
    ("TFT RST",   "GPIO 16", 31, "/TFT_RST",   "J_TFT:4 (RST)"),
    ("SPI MOSI (T_DIN)", "GPIO 23", 21, "/SPI_MOSI", "J_TFT:6 (MOSI) & J_TFT:12 (T_DIN)"),
    ("SPI MISO (T_DO)",  "GPIO 19", 27, "/SPI_MISO", "J_TFT:9 (MISO) & J_TFT:13 (T_DO)"),
    ("SPI SCK (T_CLK)",  "GPIO 18", 28, "/SPI_SCK",  "J_TFT:7 (SCK)  & J_TFT:10 (T_CLK)"),
    ("TFT BL (LED)",     "GPIO 27", 11, "/TFT_BL",   "J_TFT:8 (LED)"),
    ("TOUCH CS (T_CS)",  "GPIO 17", 30, "/TOUCH_CS", "J_TFT:11 (T_CS)"),
    
    # 5. Cảm biến DHT11
    ("DHT11 DATA", "GPIO 13", 15, "/DHT_DATA", "J_DHT11:2 & R_DHT:2"),
    
    # 6. Nút Safe Restart
    ("Safe Restart Button", "GPIO 35", 6, "/BTN_RESTART", "SW_RST:1 & R_RST:1"),
    
    # 7. Nguồn
    ("ESP32 VIN (5V)", "5V / VIN", 19, "/+5V", "U_BUCK:3 (5V OUT)"),
    ("ESP32 3V3",      "3V3",      1,  "/+3V3", "Cấp nguồn LM393, INA219, TFT, trở kéo"),
]

all_ok = True
for func, req_gpio, u1_pin, exp_net, target in requirements:
    actual_net = u1_net.get(u1_pin, "UNCONNECTED")
    pin_name = esp32_38p_names.get(u1_pin, "")
    is_ok = (actual_net == exp_net)
    if not is_ok:
        all_ok = False
    status = "OK" if is_ok else "SAI"
    print(f"[{status:3s}] {func:26s} | Ghichu: {req_gpio:20s} -> Chân U1:{u1_pin:2d} ({pin_name:18s}) | Net: {actual_net:14s} | Đến: {target}")

print("================================================================================")
if all_ok:
    print(">>> KẾT LUẬN: 100% TẤT CẢ CÁC CHÂN ĐỀU KHỚP HOÀN TOÀN VỚI GHICHUCHAN.TXT! <<<")
else:
    print(">>> CÓ CHÂN CHƯA KHỚP! CẦN ĐIỀU CHỈNH! <<<")
