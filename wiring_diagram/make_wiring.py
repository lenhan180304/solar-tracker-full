# -*- coding: utf-8 -*-
"""Sinh so do dau day cho Solar Tracker: wiring.html (SVG, anh nhung san) + tu kiem tra day noi.
Chay:  python make_wiring.py      roi mo wiring.html, hoac chup PNG bang Chrome headless.
Anh linh kien nam trong thu muc img/ (PNG nen trong suot). Thay anh: ghi de file cung ten."""
import base64, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXL, EXR, TW = 1040, 1540, 128   # vi tri ESP32 (mep ngoai nhan trai / phai, be rong nhan)
TXB = EXR + 434                  # mep trai man hinh TFT (moc cho nua ben phai)
W, H = TXB + 455 + 55, 1790
out, wires, dots, WL = [], [], [], []
P = {}

C = dict(pv="#e8590c", v12="#d62828", gnd="#1b1b1b", v33="#e0489b", v5="#f08c00",
         scl="#c9a400", sda="#1c7ed6", spi="#0b8a6a", spi2="#12b886", spi3="#5c940d",
         step="#7048e8", ldr="#2f9e44", btn="#8d5524", dht="#0c8599", rly="#c2255c", bl="#868e96", ct="#b35c00")


def img(name, x, y, w, h):
    b = base64.b64encode(open(os.path.join(HERE, "img", name + ".png"), "rb").read()).decode()
    out.append(f'<image href="data:image/png;base64,{b}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet"/>')


def text(x, y, s, size=15, anchor="start", weight="400", fill="#222"):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>')


def title(x, y, s, sub=""):
    text(x, y, s, 17, "middle", "700", "#0b3d91")
    if sub:
        text(x, y + 18, sub, 13, "middle", "400", "#555")


def pin(name, x, y, side, label, color="#fff", L=46):
    """Nhan chan gan vao canh linh kien tai (x,y); tra ve diem noi day o dau ngoai."""
    T = 20
    if side == "L":
        rx, ry, rw, rh, a = x - L, y - T / 2, L, T, (x - L, y)
    elif side == "R":
        rx, ry, rw, rh, a = x, y - T / 2, L, T, (x + L, y)
    elif side == "T":
        rx, ry, rw, rh, a = x - L / 2, y - T, L, T, (x, y - T)
    else:
        rx, ry, rw, rh, a = x - L / 2, y, L, T, (x, y + T)
    out.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="4" fill="{color}" stroke="#333" stroke-width="1.2"/>')
    text(rx + rw / 2, ry + rh / 2 + 4.5, label, 12, "middle", "700")
    P[name] = a
    return a


def wire(color, pts, w=2.6):
    pts = [(float(x), float(y)) for x, y in pts]
    WL.append(pts)
    d = " ".join(f"{x},{y}" for x, y in pts)
    wires.append(f'<polyline points="{d}" fill="none" stroke="#fff" stroke-width="{w + 3}" stroke-linejoin="round" stroke-linecap="round"/>'
                 f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')


def dot(x, y, color):
    dots.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{color}" stroke="#fff" stroke-width="1.5"/>')


def box(x, y, w, h, fill="#f8f9fa", stroke="#adb5bd", rx=10):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')


# ======================= NEN + TIEU DE =======================
out.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(W / 2, 38, "SƠ ĐỒ ĐẤU DÂY HỆ THỐNG SOLAR TRACKER 2 TRỤC (ESP32)", 26, "middle", "700", "#0b3d91")

# ======================= HANG NGUON (tren cung) =======================
px, py, pw, ph = 40, 80, 250, 220
out.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="6" fill="#dee2e6" stroke="#868e96" stroke-width="3"/>')
for i in range(6):
    for j in range(5):
        out.append(f'<rect x="{px + 10 + i * 39}" y="{py + 10 + j * 41}" width="35" height="37" fill="#14213d" stroke="#3a4a6b" stroke-width="1"/>')
title(px + pw / 2, 322, "TẤM PIN 20 W", "Vmp 18 V · Imp 1,1 A")
pin("pv+", px + pw, 150, "R", "+", "#ffd8a8"); pin("pv-", px + pw, 250, "R", "−", "#ced4da")
# CB1
img("mcb", 420, 72, 140, 262)
title(490, 354, "CB1 – 2P 10A (tấm pin)")
pin("cb1i+", 426, 150, "L", "+vào"); pin("cb1i-", 426, 250, "L", "−vào")
pin("cb1o+", 554, 150, "R", "+ra"); pin("cb1o-", 554, 250, "R", "−ra")
# INA219 #1
img("ina219", 660, 76, 190, 166)
title(755, 66, "INA219 #1 – đo tấm pin (0x40)")
pin("i1vp", 663, 150, "L", "Vin+", "#ffd8a8"); pin("i1vm", 847, 150, "R", "Vin−", "#ffd8a8")
pin("i1vcc", 685, 244, "B", "VCC", "#fcc2d7"); pin("i1gnd", 735, 244, "B", "GND", "#ced4da")
pin("i1sda", 785, 244, "B", "SDA", "#a5d8ff"); pin("i1scl", 835, 244, "B", "SCL", "#ffec99")
# MPPT
img("mppt", 962, 96, 296, 190)
title(1110, 84, "MẠCH SẠC MPPT 5A")
text(1110, 304, "IN− và OUT− chung GND (trong mạch MPPT)", 12, "middle", "700", "#444")
pin("mi+", 962, 150, "L", "IN+", "#ffd8a8"); pin("mi-", 962, 250, "L", "IN−", "#ced4da")
pin("mo+", 1258, 150, "R", "OUT+", "#ffc9c9"); pin("mo-", 1258, 250, "R", "OUT−", "#ced4da")
# INA219 #2
ix = 1450
img("ina219", ix, 76, 190, 166)
title(ix + 95, 66, "INA219 #2 – đo ắc quy (0x41)")
pin("i2vm", ix + 3, 150, "L", "Vin−", "#ffc9c9"); pin("i2vp", ix + 187, 150, "R", "Vin+", "#ffc9c9")
pin("i2scl", ix + 25, 244, "B", "SCL", "#ffec99"); pin("i2sda", ix + 75, 244, "B", "SDA", "#a5d8ff")
pin("i2vcc", ix + 125, 244, "B", "VCC", "#fcc2d7"); pin("i2gnd", ix + 175, 244, "B", "GND", "#ced4da")
# CB2
cx2 = ix + 290
img("mcb", cx2, 72, 140, 262)
title(cx2 + 70, 354, "CB2 – 2P 10A (ắc quy)")
pin("cb2o+", cx2 + 6, 150, "L", "+ra"); pin("cb2o-", cx2 + 6, 250, "L", "−ra")
pin("cb2i+", cx2 + 134, 150, "R", "+vào"); pin("cb2i-", cx2 + 134, 250, "R", "−vào")
# Ac quy
bx0 = cx2 + 240
img("battery", bx0, 85, 260, 228)
title(bx0 + 130, 334, "ẮC QUY 12 V")
pin("b+", bx0, 150, "L", "+", "#ffc9c9"); pin("b-", bx0, 250, "L", "−", "#ced4da")

# ======================= THANH CAI =======================
R12, RG, R33, R5 = 400, 440, 480, 520
BR33, BRG, BR12 = 1706, 1728, 1750
TG, T33 = 20, 38
T12, T5 = TXB + 455, TXB + 425
SCLY, SDAY, PVNY = 338, 358, 312
TX = TXB                    # mep trai anh TFT (nhan chan nam ben trai mep nay)
XV, XGt = TX - 60, TX - 74        # lan day VCC / GND cua TFT
XG = TXB + 395              # truc GND cua relay + quat
d2x = XG - 30 - 585; d1x = d2x - 640; dy = 1500   # day duoi: nhom LDR (trai) va driver+motor (phai) can doi 2 le


def label(x, y, s, color):
    text(x, y, s, 13, "start", "700", color)


wire(C["v12"], [(110, R12), (T12, R12), (T12, BR12), (d1x + 130, BR12)], 5); label(150, R12 - 7, "+12 V (sau INA219 #2)", C["v12"])
wire(C["gnd"], [(XGt, RG), (TG, RG), (TG, BRG), (XG, BRG)], 5); label(430, RG - 7, "GND chung", C["gnd"])
wire(C["v33"], [(XV, R33), (T33, R33), (T33, BR33), (d2x + 30, BR33)], 5); label(230, R33 - 7, "3,3 V (từ ESP32)", C["v33"])
wire(C["v5"], [(382, R5), (T5, R5)], 5); label(960, R5 - 7, "5 V (từ LM2596)", C["v5"])
label(60, BR33 - 7, "3,3 V", C["v33"]); label(1420, BRG - 7, "GND", C["gnd"]); label(T12 - 330, BR12 - 7, "+12 V", C["v12"])

# day nguon hang tren
wire(C["pv"], [P["pv+"], P["cb1i+"]], 5)
wire(C["pv"], [P["cb1o+"], P["i1vp"]], 5)
wire(C["pv"], [P["i1vm"], P["mi+"]], 5)
wire(C["gnd"], [P["pv-"], P["cb1i-"]], 5)
wire(C["gnd"], [P["cb1o-"], (630, 250), (630, PVNY), (900, PVNY), (900, 250), P["mi-"]], 5)
text(640, PVNY - 6, "PV−", 12, "start", "700", "#444")
wire(C["v12"], [P["mo+"], (1360, 150), (1360, R12)], 5); dot(1360, R12, C["v12"])
wire(C["v12"], [(1360, 150), P["i2vm"]], 5); dot(1360, 150, C["v12"])
wire(C["gnd"], [P["mo-"], (1330, 250), (1330, RG)], 5); dot(1330, RG, C["gnd"])
wire(C["v12"], [P["i2vp"], P["cb2o+"]], 5)
wire(C["v12"], [P["cb2i+"], P["b+"]], 5)
wire(C["gnd"], [P["b-"], P["cb2i-"]], 5)
wire(C["gnd"], [P["cb2o-"], (cx2 - 64, 250), (cx2 - 64, RG)], 5); dot(cx2 - 64, RG, C["gnd"])
for n, col, y in (("i1vcc", "v33", R33), ("i1gnd", "gnd", RG), ("i2vcc", "v33", R33), ("i2gnd", "gnd", RG)):
    x, y0 = P[n]; wire(C[col], [(x, y0), (x, y)], 3); dot(x, y, C[col])
LAN = EXR + 24                    # lan I2C xuong ESP32 (cung vi tri LA ben duoi)
wire(C["sda"], [P["i1sda"], (785, SDAY), (LAN + 44, SDAY)])
wire(C["sda"], [P["i2sda"], (P["i2sda"][0], SDAY)]); dot(P["i2sda"][0], SDAY, C["sda"])
wire(C["scl"], [P["i1scl"], (835, SCLY), (LAN + 22, SCLY)])
wire(C["scl"], [P["i2scl"], (P["i2scl"][0], SCLY)]); dot(P["i2scl"][0], SCLY, C["scl"])
text(1000, SCLY - 5, "I2C SCL", 12, "start", "700", C["scl"]); text(1000, SDAY + 15, "I2C SDA", 12, "start", "700", C["sda"])

# ======================= ESP32 (anh that + nhan chan 2 ben) =======================
# (EXL, EXR, TW khai bao o dau file)
LP = [("3V3", "3,3 V"), ("EN", ""), ("36", "VP · LDR trên-trái"), ("39", "VN · LDR trên-phải"), ("34", "Nút dừng khẩn"), ("35", "Nút reset"),
      ("32", "LDR dưới-trái"), ("33", "LDR dưới-phải"), ("25", "M1 STEP"), ("26", "M2 STEP"), ("27", "TFT LED"), ("14", "M1 DIR"),
      ("12", "Relay IN"), ("GND", ""), ("13", "DHT11 DATA"), ("D2", ""), ("D3", ""), ("CMD", ""), ("5V", "5 V vào")]
RP = [("GND", "GND chung"), ("23", "MOSI"), ("22", "I2C SCL"), ("TX", ""), ("RX", ""), ("21", "I2C SDA"), ("GND", ""), ("19", "MISO"),
      ("18", "SCK"), ("5", "TFT CS"), ("17", "T_CS cảm ứng"), ("16", "TFT RESET"), ("4", "EN 2 driver"), ("0", ""), ("2", "TFT DC"),
      ("15", "M2 DIR"), ("D1", ""), ("D0", ""), ("CLK", "")]


def ey(i):
    return 620 + i * 40


img("esp32", EXL + TW + 6, 747, EXR - EXL - 2 * TW - 12, 466)
title((EXL + EXR) / 2, 592, "ESP32 DevKit 38 chân")
for side, lst in (("L", LP), ("R", RP)):
    seen = set()
    for i, (p, f) in enumerate(lst):
        y = ey(i); used = bool(f)
        rx = EXL if side == "L" else EXR - TW
        out.append(f'<rect x="{rx}" y="{y - 14}" width="{TW}" height="28" rx="4" fill="{"#fff3bf" if used else "#f1f3f5"}" stroke="{"#7a5c00" if used else "#adb5bd"}" stroke-width="1.2"/>')
        if side == "L":
            text(rx + 6, y + 4.5, p, 12.5, "start", "700", "#111" if used else "#868e96"); text(rx + 36, y + 4.5, f, 10.5, "start", "400", "#333")
        else:
            text(rx + TW - 6, y + 4.5, p, 12.5, "end", "700", "#111" if used else "#868e96"); text(rx + TW - 36, y + 4.5, f, 10.5, "end", "400", "#333")
        if used and p not in seen:
            seen.add(p); P["e" + side + p] = (EXL if side == "L" else EXR, y)

LA = EXR + 24                 # lan GND / DIR2
wire(C["v33"], [P["eL3V3"], (EXL - 22, ey(0)), (EXL - 22, R33)], 3); dot(EXL - 22, R33, C["v33"])
wire(C["gnd"], [P["eRGND"], (LA, ey(0)), (LA, RG)], 3); dot(LA, RG, C["gnd"])
wire(C["v5"], [(EXL - 225, R5), (EXL - 225, ey(18)), P["eL5V"]], 4); dot(EXL - 225, R5, C["v5"])
wire(C["scl"], [(LA + 22, SCLY), (LA + 22, ey(2)), P["eR22"]]); dot(LA + 22, SCLY, C["scl"])
wire(C["sda"], [(LA + 44, SDAY), (LA + 44, ey(5)), P["eR21"]]); dot(LA + 44, SDAY, C["sda"])

# ======================= COT TRAI: LM2596, nut, DHT11 =======================
img("lm2596", 60, 555, 260, 138)
title(190, 712, "LM2596 – hạ áp 12 V → 5 V")
pin("lin+", 110, 555, "T", "IN+", "#ffc9c9"); pin("lin-", 170, 555, "T", "IN−", "#ced4da")
pin("lout+", 320, 590, "R", "OUT+", "#ffe8a8"); pin("lout-", 320, 650, "R", "OUT−", "#ced4da")
wire(C["v12"], [P["lin+"], (110, R12)], 4); dot(110, R12, C["v12"])
wire(C["gnd"], [P["lin-"], (170, RG)], 4); dot(170, RG, C["gnd"])
wire(C["v5"], [P["lout+"], (382, 590), (382, R5)], 4)
wire(C["gnd"], [P["lout-"], (400, 650), (400, RG)], 4); dot(400, RG, C["gnd"])


def resistor(name, x, y):
    out.append(f'<rect x="{x}" y="{y - 9}" width="56" height="18" rx="3" fill="#f3d9a4" stroke="#7a5c00" stroke-width="1.5"/>')
    text(x + 28, y + 4.5, "10 kΩ", 11.5, "middle", "700")
    P[name + "a"] = (x, y); P[name + "b"] = (x + 56, y)


# Nut dung khan cap: tiep diem THUONG DONG (NC) GPIO34-GND. Nhan nut HOAC dut day -> GPIO34 len HIGH (tro keo 10k) -> DUNG
img("estop", 100, 736, 100, 168)
title(150, 922, "NÚT DỪNG KHẨN CẤP", "tiếp điểm thường đóng (NC): nhấn hoặc đứt dây = dừng")
pin("es1", 196, 780, "R", "NC", "#ffd43b"); pin("es2", 104, 830, "L", "NC", "#ffd43b")
wire(C["btn"], [P["es1"], P["eL34"]])
wire(C["gnd"], [P["es2"], (TG, 830)], 3); dot(TG, 830, C["gnd"])
resistor("r1", 130, 958)
wire(C["v33"], [(T33, 958), P["r1a"]]); dot(T33, 958, C["v33"])
wire(C["btn"], [P["r1b"], (300, 958), (300, 780)]); dot(300, 780, C["btn"])
# Nut reset xanh
img("button", 95, 975, 110, 160)
title(150, 1152, "NÚT RESET (xanh dương)", "dùng tiếp điểm thường hở (NO)")
pin("rs1", 200, 1050, "R", "NO"); pin("rs2", 100, 1050, "L", "NO", "#ced4da")
wire(C["btn"], [P["rs1"], (420, 1050), (420, ey(5)), P["eL35"]])
wire(C["gnd"], [P["rs2"], (TG, 1050)], 3); dot(TG, 1050, C["gnd"])
resistor("r2", 190, 1188)
wire(C["v33"], [(T33, 1188), P["r2a"]]); dot(T33, 1188, C["v33"])
wire(C["btn"], [P["r2b"], (330, 1188), (330, 1050)]); dot(330, 1050, C["btn"])
# DHT11
img("dht11", 128, 1222, 64, 178)
title(160, 1420, "DHT11 (nhiệt độ, độ ẩm)")
pin("dvcc", 130, 1270, "L", "VCC", "#fcc2d7"); pin("dgnd", 130, 1320, "L", "GND", "#ced4da"); pin("ddat", 190, 1240, "R", "DATA")
wire(C["v33"], [P["dvcc"], (T33, 1270)], 3); dot(T33, 1270, C["v33"])
wire(C["gnd"], [P["dgnd"], (TG, 1320)], 3); dot(TG, 1320, C["gnd"])
wire(C["dht"], [P["ddat"], (440, 1240), (440, ey(14)), P["eL13"]])

# ======================= 4 LDR (ve) =======================
names = [("TL", "TRÊN-TRÁI", "36"), ("TR", "TRÊN-PHẢI", "39"), ("BL", "DƯỚI-TRÁI", "32"), ("BR", "DƯỚI-PHẢI", "33")]
lane = {"TL": EXL - 190, "TR": EXL - 168, "BL": EXL - 146, "BR": EXL - 124}
turn = {"TL": 1462, "TR": 1472, "BL": 1482, "BR": 1492}
for k, (n, vn, gp) in enumerate(names):
    x = 70 + k * 228; y = 1530
    img("ldr", x, y, 190, 112)
    text(x, y - 8, f"LDR {vn}", 12, "start", "700", "#0b3d91")
    pin("la" + n, x + 142, y, "T", "AO", "#b2f2bb")
    pin("lv" + n, x + 60, y + 112, "B", "VCC", "#fcc2d7"); pin("lg" + n, x + 130, y + 112, "B", "GND", "#ced4da")
    wire(C["v33"], [P["lv" + n], (x + 60, BR33)], 3); dot(x + 60, BR33, C["v33"])
    wire(C["gnd"], [P["lg" + n], (x + 130, BRG)], 3); dot(x + 130, BRG, C["gnd"])
    ax, ay = P["la" + n]
    wire(C["ldr"], [(ax, ay), (ax, turn[n]), (lane[n], turn[n]), (lane[n], P["eL" + gp][1]), P["eL" + gp]])

# ======================= 2 DRIVER + 2 MOTOR =======================
for tag, x in (("1", d1x), ("2", d2x)):
    img("tmc", x + 20, dy + 2, 126, 148)
    pin("den" + tag, x + 30, dy, "T", "EN", "#d0bfff"); pin("dst" + tag, x + 80, dy, "T", "STEP", "#d0bfff"); pin("ddr" + tag, x + 130, dy, "T", "DIR", "#d0bfff")
    pin("dvio" + tag, x + 30, dy + 150, "B", "VIO", "#fcc2d7"); pin("dg" + tag, x + 80, dy + 150, "B", "GND", "#ced4da"); pin("dvm" + tag, x + 130, dy + 150, "B", "VM", "#ffc9c9")
    wire(C["v33"], [P["dvio" + tag], (x + 30, BR33)], 3); dot(x + 30, BR33, C["v33"])
    wire(C["gnd"], [P["dg" + tag], (x + 80, BRG)], 3); dot(x + 80, BRG, C["gnd"])
    wire(C["v12"], [P["dvm" + tag], (x + 130, BR12)], 4); dot(x + 130, BR12, C["v12"])
    img("nema17", x + 280, dy - 5, 230, 150)
    for j, (lab, col) in enumerate((("1B", "#212529"), ("1A", "#2f9e44"), ("2A", "#d62828"), ("2B", "#1c7ed6"))):
        yy = dy + 30 + j * 28
        pin(f"m{tag}{lab}", x + 170, yy, "R", lab)
        P[f"mot{tag}{lab}"] = (x + 300, yy)
        wire(col, [P[f"m{tag}{lab}"], P[f"mot{tag}{lab}"]], 3)
    text(x + 300, dy + 196 - 30, "", 12)
text(d1x + 395, dy + 162, "DRIVER TMC2208 + MOTOR 1 – NEMA17 hộp số 51:1", 13.5, "middle", "700", "#0b3d91")
text(d2x + 395, dy + 162, "DRIVER TMC2208 + MOTOR 2 – NEMA17 puly đai 3:1", 13.5, "middle", "700", "#0b3d91")
lx = {"12": EXL - 22, "14": EXL - 44, "27": EXL - 66, "26": EXL - 88, "25": EXL - 110}
ty = {"12": 1385, "14": 1403, "27": 1421, "26": 1439, "25": 1457}
wire(C["step"], [P["eL25"], (lx["25"], ey(8)), (lx["25"], ty["25"]), (P["dst1"][0], ty["25"]), P["dst1"]])
wire(C["step"], [P["eL14"], (lx["14"], ey(11)), (lx["14"], ty["14"]), (P["ddr1"][0], ty["14"]), P["ddr1"]])
wire("#9c36b5", [P["eL26"], (lx["26"], ey(9)), (lx["26"], ty["26"]), (P["dst2"][0], ty["26"]), P["dst2"]])
wire("#9c36b5", [P["eR15"], (LA, ey(15)), (LA, 1467), (P["ddr2"][0], 1467), P["ddr2"]])
XE = LA + 66
wire("#495057", [P["eR4"], (XE, ey(12)), (XE, 1478), (P["den2"][0], 1478), P["den2"]])
wire("#495057", [(XE, 1478), (P["den1"][0], 1478), P["den1"]]); dot(XE, 1478, "#495057")

# ======================= TFT (anh that, xoay 180 de hang chan nam ben trai) =======================
img("tft", TX + 4, 660, 480, 271)
title(TX + 244, 632, "MÀN HÌNH TFT 2.8\" ILI9341 CẢM ỨNG (SPI)")
TP = ["VCC", "GND", "CS", "RESET", "DC", "MOSI", "SCK", "LED", "MISO", "T_CLK", "T_CS", "T_DIN", "T_DO", "T_IRQ"]
for i, n in enumerate(TP):
    pin("t" + n, TX, 626 + i * 26, "L", n, "#fff" if n != "T_IRQ" else "#e9ecef")


def tyv(n):
    return P["t" + n][1]


TA = TX - 46                     # dau ngoai cua nhan chan TFT
wire(C["v33"], [P["tVCC"], (XV, tyv("VCC")), (XV, R33)], 3)
wire(C["gnd"], [P["tGND"], (XGt, tyv("GND")), (XGt, RG)], 3)
tl = [("23", "MOSI", EXR + 112, C["spi"]), ("19", "MISO", EXR + 140, C["spi3"]), ("18", "SCK", EXR + 168, C["spi2"]), ("5", "CS", EXR + 196, "#e67700"),
      ("17", "T_CS", EXR + 224, "#a61e4d"), ("16", "RESET", EXR + 252, "#5f3dc4"), ("2", "DC", EXR + 280, "#087f5b")]
for gp, n, xx, col in tl:
    a = P["eR" + gp]
    wire(col, [a, (xx, a[1]), (xx, tyv(n)), P["t" + n]])
# cau noi cam ung dung chung SPI: T_CLK=SCK, T_DIN=MOSI, T_DO=MISO
for a, b, xx, col in (("SCK", "T_CLK", TX - 88, C["spi2"]), ("MOSI", "T_DIN", TX - 102, C["spi"]), ("MISO", "T_DO", TX - 116, C["spi3"])):
    wire(col, [(xx, tyv(a)), (xx, tyv(b)), P["t" + b]], 2.4); dot(xx, tyv(a), col)
XB = TX - 134
wire(C["bl"], [P["eL27"], (lx["27"], ey(10)), (lx["27"], ty["27"]), (XB, ty["27"]), (XB, tyv("LED")), P["tLED"]])

# ======================= RELAY + QUAT =======================
rx0, ry0, rcx = TX + 30, 1090, TX + 90
img("relay", rx0, ry0, 120, 226)
title(rcx, 1000, "RELAY 5 V – 1 kênh (bật quạt)")
pin("rin", rcx - 48, ry0, "T", "IN", "#fcc2d7"); pin("rdc-", rcx, ry0, "T", "DC−", "#ced4da"); pin("rdc+", rcx + 48, ry0, "T", "DC+", "#ffe8a8")
pin("rno", rcx - 48, ry0 + 226, "B", "NO", "#ffc9c9"); pin("rcom", rcx, ry0 + 226, "B", "COM", "#ffc9c9"); pin("rnc", rcx + 48, ry0 + 226, "B", "NC", "#e9ecef")
fx = TX + 220
img("fan", fx, 1150, 150, 150)
title(fx + 75, 1138, "QUẠT 12 V – 0,18 A")
pin("f+", fx + 40, 1300, "B", "+ đỏ", "#ffc9c9"); pin("f-", fx + 110, 1300, "B", "− đen", "#ced4da")
wire(C["rly"], [P["eL12"], (lx["12"], ey(12)), (lx["12"], ty["12"]), (TX - 4, ty["12"]), (TX - 4, 1052), (rcx - 48, 1052), P["rin"]])
wire(C["v5"], [P["rdc+"], (rcx + 48, 1040), (T5, 1040), (T5, R5)], 3)
wire(C["gnd"], [P["rdc-"], (rcx, 1020), (XG, 1020), (XG, BRG)], 3)
wire(C["v12"], [P["rno"], (rcx - 48, 1350), (fx + 40, 1350), P["f+"]], 4)
wire(C["v12"], [P["rcom"], (rcx, 1368), (T12, 1368)], 4); dot(T12, 1368, C["v12"])
wire(C["gnd"], [P["f-"], (fx + 110, 1400), (XG, 1400)], 3); dot(XG, 1400, C["gnd"])

# ======================= PCF8574T + 2 CONG TAC HANH TRINH M2 =======================
# Dat trong vung trong ben trai duong 5 V doc (x 815); 4 chan tren noi thang len cac thanh cai 3,3 V / GND / I2C.
img("pcf8574", 660, 606, 140, 50)
text(730, 682, "PCF8574T · I2C 0x20", 14, "middle", "700", "#0b3d91")
text(730, 698, "song song bus I2C với 2 INA219", 11.5, "middle", "400", "#555")
pin("pVCC", 675, 606, "T", "VCC", "#fcc2d7", 34); pin("pGND", 710, 606, "T", "GND", "#ced4da", 34)
pin("pSCL", 745, 606, "T", "SCL", "#ffec99", 34); pin("pSDA", 780, 606, "T", "SDA", "#a5d8ff", 34)
pin("pP0", 660, 618, "L", "P0", "#ffd8a8", 40); pin("pP1", 660, 648, "L", "P1", "#ffd8a8", 40)
wire(C["v33"], [P["pVCC"], (675, R33)], 3); dot(675, R33, C["v33"])
wire(C["gnd"], [P["pGND"], (710, RG)], 3); dot(710, RG, C["gnd"])
wire(C["scl"], [P["pSCL"], (745, SCLY), (835, SCLY)], 3); dot(835, SCLY, C["scl"])
wire(C["sda"], [P["pSDA"], (780, SDAY), (785, SDAY)], 3); dot(785, SDAY, C["sda"])


def kw_switch(name, x, y, lab):
    """Cong tac hanh trinh KW can gat dai (ve vector): COM ben trai, NC + NO ben phai (NO de trong)."""
    out.append(f'<line x1="{x + 6}" y1="{y + 3}" x2="{x + 74}" y2="{y - 12}" stroke="#adb5bd" stroke-width="4" stroke-linecap="round"/>')
    out.append(f'<rect x="{x}" y="{y}" width="80" height="22" rx="3" fill="#d8302a" stroke="#7a1612" stroke-width="1.2"/>')
    out.append(f'<rect x="{x}" y="{y + 22}" width="80" height="16" rx="3" fill="#1b1d21"/>')
    text(x + 40, y + 16, lab, 12.5, "middle", "700", "#fff")
    pin(name + "com", x, y + 20, "L", "COM", "#ced4da", 40)
    pin(name + "nc", x + 80, y + 10, "R", "NC", "#ffd8a8", 40)
    pin(name + "no", x + 80, y + 30, "R", "NO", "#f1f3f5", 40)
    P.pop(name + "no")                       # chan NO de trong (khong noi), chi ve de nhan biet


kw_switch("ct1", 486, 602, "CT1 · 0°")
kw_switch("ct2", 486, 656, "CT2 · 180°")
text(526, 716, "KW cần gạt dài · dùng COM–NC (NO để trống)", 11.5, "middle", "400", "#555")
wire(C["ct"], [P["ct1nc"], (613, 612), (613, 618), P["pP0"]], 3)
wire(C["ct"], [P["ct2nc"], (613, 666), (613, 648), P["pP1"]], 3)
wire(C["gnd"], [P["ct1com"], (432, 622), (432, RG)], 3); dot(432, RG, C["gnd"])
wire(C["gnd"], [P["ct2com"], (432, 676), (432, 622)], 3); dot(432, 622, C["gnd"])

# ======================= BANG MAU DAY =======================
LGY = 1236
box(440, LGY, 365, 200)
text(456, LGY + 24, "MÀU DÂY", 15, "start", "700", "#0b3d91")
leg = [("pv", "PV+ (tấm pin → MPPT)"), ("v12", "+12 V ắc quy / tải"), ("gnd", "GND / cực âm"), ("v5", "5 V"), ("v33", "3,3 V"),
       ("scl", "I2C SCL"), ("sda", "I2C SDA"), ("spi", "SPI màn hình"), ("step", "STEP / DIR motor"), ("ldr", "LDR (AO)"), ("btn", "Nút nhấn"), ("rly", "Relay IN"), ("ct", "CT hành trình → PCF")]
for i, (k, s) in enumerate(leg):
    xx = 456 + (i % 2) * 175; yy = LGY + 46 + (i // 2) * 23
    out.append(f'<line x1="{xx}" y1="{yy}" x2="{xx + 34}" y2="{yy}" stroke="{C[k]}" stroke-width="5" stroke-linecap="round"/>')
    text(xx + 42, yy + 5, s, 12.5)

# ======================= TU KIEM TRA DAY NOI =======================
NETS = {
    "PV+ pin→CB1": ["pv+", "cb1i+"], "PV+ CB1→INA1": ["cb1o+", "i1vp"], "PV+ INA1→MPPT": ["i1vm", "mi+"],
    "PV− pin→CB1": ["pv-", "cb1i-"], "PV− CB1→MPPT": ["cb1o-", "mi-"],
    "+12V": ["mo+", "i2vm", "lin+", "dvm1", "dvm2", "rcom"],
    "BAT+ INA2→CB2": ["i2vp", "cb2o+"], "BAT+ CB2→acquy": ["cb2i+", "b+"], "BAT− acquy→CB2": ["b-", "cb2i-"],
    "GND": ["cb2o-", "mo-", "i1gnd", "i2gnd", "lin-", "lout-", "eRGND", "es2", "rs2", "dgnd", "lgTL", "lgTR", "lgBL", "lgBR", "dg1", "dg2", "tGND", "rdc-", "f-", "pGND", "ct1com", "ct2com"],
    "3V3": ["eL3V3", "i1vcc", "i2vcc", "r1a", "r2a", "dvcc", "lvTL", "lvTR", "lvBL", "lvBR", "dvio1", "dvio2", "tVCC", "pVCC"],
    "5V": ["lout+", "eL5V", "rdc+"],
    "SCL GPIO22": ["i1scl", "i2scl", "eR22", "pSCL"], "SDA GPIO21": ["i1sda", "i2sda", "eR21", "pSDA"],
    "CT1 -> P0": ["ct1nc", "pP0"], "CT2 -> P1": ["ct2nc", "pP1"],
    "MOSI GPIO23": ["eR23", "tMOSI", "tT_DIN"], "MISO GPIO19": ["eR19", "tMISO", "tT_DO"], "SCK GPIO18": ["eR18", "tSCK", "tT_CLK"],
    "TFT CS GPIO5": ["eR5", "tCS"], "T_CS GPIO17": ["eR17", "tT_CS"], "TFT RST GPIO16": ["eR16", "tRESET"], "TFT DC GPIO2": ["eR2", "tDC"],
    "TFT LED GPIO27": ["eL27", "tLED"],
    "ESTOP GPIO34": ["es1", "eL34", "r1b"], "RESET GPIO35": ["rs1", "eL35", "r2b"], "DHT GPIO13": ["ddat", "eL13"],
    "LDR TL GPIO36": ["laTL", "eL36"], "LDR TR GPIO39": ["laTR", "eL39"], "LDR BL GPIO32": ["laBL", "eL32"], "LDR BR GPIO33": ["laBR", "eL33"],
    "M1 STEP GPIO25": ["eL25", "dst1"], "M1 DIR GPIO14": ["eL14", "ddr1"], "M2 STEP GPIO26": ["eL26", "dst2"], "M2 DIR GPIO15": ["eR15", "ddr2"],
    "EN GPIO4": ["eR4", "den1", "den2"], "RELAY IN GPIO12": ["eL12", "rin"], "QUAT+": ["rno", "f+"],
}
for t in "12":
    for c in ("1B", "1A", "2A", "2B"):
        NETS[f"motor{t} {c}"] = [f"m{t}{c}", f"mot{t}{c}"]
UNCONNECTED = {"tT_IRQ", "rnc"}


def on_seg(p, a, b, tol=0.6):
    (px_, py_), (ax, ay), (bx, by) = p, a, b
    if abs(ax - bx) < tol:
        return abs(px_ - ax) < tol and min(ay, by) - tol <= py_ <= max(ay, by) + tol
    if abs(ay - by) < tol:
        return abs(py_ - ay) < tol and min(ax, bx) - tol <= px_ <= max(ax, bx) + tol
    return False


def on_wire(p, w):
    return any(on_seg(p, w[i], w[i + 1]) for i in range(len(w) - 1))


errs = []
par = list(range(len(WL)))


def find(i):
    while par[i] != i:
        par[i] = par[par[i]]; i = par[i]
    return i


pinpts = {k: (float(v[0]), float(v[1])) for k, v in P.items()}
for i, w in enumerate(WL):
    for a, b in zip(w, w[1:]):
        if abs(a[0] - b[0]) > 0.6 and abs(a[1] - b[1]) > 0.6:
            errs.append(f"day {i} co doan cheo {a}->{b}")
    for end in (w[0], w[-1]):
        hit = any(abs(end[0] - q[0]) < 0.6 and abs(end[1] - q[1]) < 0.6 for q in pinpts.values())
        for j, w2 in enumerate(WL):
            if j != i and on_wire(end, w2):
                par[find(i)] = find(j); hit = True
        if not hit:
            errs.append(f"day {i}: dau day lo lung tai {end}")
pin_net = {}
for k, q in pinpts.items():
    ws = [i for i, w in enumerate(WL) if any(abs(q[0] - e[0]) < 0.6 and abs(q[1] - e[1]) < 0.6 for e in (w[0], w[-1]))]
    if k in UNCONNECTED:
        if ws:
            errs.append(f"chan {k} phai de trong nhung co day")
        continue
    if not ws:
        errs.append(f"chan {k} khong co day noi")
        continue
    for i in ws[1:]:
        par[find(i)] = find(ws[0])
for k, q in pinpts.items():
    ws = [i for i, w in enumerate(WL) if any(abs(q[0] - e[0]) < 0.6 and abs(q[1] - e[1]) < 0.6 for e in (w[0], w[-1]))]
    if ws:
        pin_net[k] = find(ws[0])
expected = {p: n for n, ps in NETS.items() for p in ps}
for k in pinpts:
    if k not in expected and k not in UNCONNECTED:
        errs.append(f"chan {k} khong nam trong bang ket noi chuan")
root_name = {}
for n, ps in NETS.items():
    roots = {pin_net.get(p) for p in ps if p in pinpts}
    miss = [p for p in ps if p not in pinpts]
    if miss:
        errs.append(f"net {n}: thieu chan {miss}")
    if len(roots) != 1 or None in roots:
        errs.append(f"net {n}: cac chan khong noi lien nhau {ps}")
        continue
    r = roots.pop()
    if r in root_name:
        errs.append(f"NOI NHAM: net '{n}' bi cham voi net '{root_name[r]}'")
    root_name[r] = n
used_roots = set(root_name)
for i in range(len(WL)):
    if find(i) not in used_roots:
        errs.append(f"day thua (khong thuoc net nao): {WL[i][0]} -> {WL[i][-1]}")
print(f"Kiem tra: {len(WL)} day, {len(pinpts)} chan, {len(NETS)} net -> {len(errs)} loi")
for e in errs:
    print("  LOI:", e)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       f'font-family="Segoe UI, Arial, sans-serif">' + "".join(out[:1]) + "".join(wires) + "".join(out[1:]) + "".join(dots) + "</svg>")
html = ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Sơ đồ đấu dây Solar Tracker</title>'
        '<style>html,body{margin:0;background:#fff}svg{display:block;width:100%;height:auto;max-width:2820px}</style></head><body>' + svg + "</body></html>")
open(os.path.join(HERE, "wiring.html"), "w", encoding="utf-8").write(html)
print("ok", len(html) // 1024, "KB", f"{W}x{H}")
sys.exit(1 if errs else 0)
