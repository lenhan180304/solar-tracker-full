"""Tao model 3D (VRML 2.0) cho cac module thuc te tren mach machpcb.
Toa do viet bang mm, he truc 3D cua KiCad: X sang phai, Y huong len tren mach (nguoc truc Y cua PCB), Z huong len.
Z = 0 la mat tren PCB chinh. Cac module cam tren hang rao cai cao 8.5 mm + nhua chan duc 2.5 mm -> day module o Z = 11.
Chay: python tao_model_3d.py  (ghi cac file .wrl vao cung thu muc)
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SOCK = 8.5          # chieu cao hang rao cai 2.54 mm
SPACER = 2.5        # nhua chan duc cua module
ZB = SOCK + SPACER  # day PCB module


def mat(c, spec=0.25, shin=0.3, tr=0.0):
    return ('Appearance { material Material { diffuseColor %.3f %.3f %.3f specularColor %.2f %.2f %.2f '
            'shininess %.2f transparency %.2f } }' % (c[0], c[1], c[2], spec, spec, spec, shin, tr))


class M:
    """Moi khoi ve bang IndexedFaceSet (KiCad chi doc chac chan dang luoi nay). Toa do mm -> don vi VRML cua KiCad (0.1 inch)."""
    def __init__(self):
        self.s = []

    def _shape(self, pts, faces, c, **k):
        u = 1 / 2.54
        co = ', '.join('%.4f %.4f %.4f' % (x * u, y * u, z * u) for x, y, z in pts)
        ix = ', '.join(', '.join(str(i) for i in f) + ', -1' for f in faces)
        self.s.append('Shape { appearance %s geometry IndexedFaceSet { solid FALSE creaseAngle 0.5 coord Coordinate { point [ %s ] } coordIndex [ %s ] } }'
                      % (mat(c, **k), co, ix))

    def box(self, x0, x1, y0, y1, z0, z1, c, **k):
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
        p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self._shape(p, f, c, **k)

    def _tube(self, ring0, ring1, c, **k):
        n = len(ring0); p = ring0 + ring1 + [tuple(sum(v[i] for v in ring0) / n for i in range(3)), tuple(sum(v[i] for v in ring1) / n for i in range(3))]
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        f += [(2 * n, (i + 1) % n, i) for i in range(n)] + [(2 * n + 1, n + i, n + (i + 1) % n) for i in range(n)]
        self._shape(p, f, c, **k)

    def cyl(self, x, y, z0, z1, r, c, n=20, **k):      # tru dung (truc Z)
        a = [2 * math.pi * i / n for i in range(n)]
        self._tube([(x + r * math.cos(t), y + r * math.sin(t), z0) for t in a], [(x + r * math.cos(t), y + r * math.sin(t), z1) for t in a], c, **k)

    def cylx(self, x0, x1, y, z, r, c, n=12, **k):     # tru theo truc X
        a = [2 * math.pi * i / n for i in range(n)]
        self._tube([(x0, y + r * math.cos(t), z + r * math.sin(t)) for t in a], [(x1, y + r * math.cos(t), z + r * math.sin(t)) for t in a], c, **k)

    def sph(self, x, y, z, r, c, n=16, **k):           # nua cau tren (dau LED)
        p, f = [], []
        rows = 6
        for j in range(rows + 1):
            ph = (math.pi / 2) * j / rows
            for i in range(n):
                t = 2 * math.pi * i / n
                p.append((x + r * math.cos(ph) * math.cos(t), y + r * math.cos(ph) * math.sin(t), z + r * math.sin(ph)))
        for j in range(rows):
            for i in range(n):
                a0, a1 = j * n + i, j * n + (i + 1) % n
                f.append((a0, a1, a1 + n, a0 + n))
        self._shape(p, f, c, **k)

    def save(self, name):
        txt = '#VRML V2.0 utf8\n# solar tracker - model 3D tu tao (tao bang tao_model_3d.py)\n' + '\n'.join(self.s) + '\n'
        with open(os.path.join(HERE, name), 'w', encoding='utf-8') as f:
            f.write(txt)
        print('ghi', name, len(self.s), 'khoi')


BLACK = (0.06, 0.06, 0.07)
PCBK = (0.08, 0.08, 0.09)
SILVER = (0.78, 0.78, 0.80)
GOLD = (0.85, 0.68, 0.25)
WHITE = (0.92, 0.92, 0.90)
DARK = (0.18, 0.18, 0.20)
BLUE_HS = (0.10, 0.25, 0.85)
BLUE_PCB = (0.05, 0.30, 0.70)


def headers_under(m, xs, y0, y1):
    """Nhua chan duc cua module (nam tren hang rao cai)."""
    for x in xs:
        m.box(x - 1.27, x + 1.27, y0, y1, SOCK, ZB, BLACK)


# ---------------- ESP32 DevKit 38 chan (NodeMCU-32S 38P), goc toa do = tam footprint U1 ----------------
def esp32():
    m = M()
    L2, W2 = 27.4, 14.1                       # nua dai, nua rong board
    headers_under(m, [-12.7, 12.7], -24.13, 24.13)
    z1 = ZB + 1.6
    m.box(-W2, W2, -L2, L2, ZB, z1, PCBK, spec=0.1)
    # hang lo chan tren mat board (vang)
    for sx in (-12.7, 12.7):
        for k in range(19):
            m.cyl(sx, -22.86 + 2.54 * k, z1, z1 + 0.05, 0.75, GOLD, spec=0.6, shin=0.6)
    # module ESP32-WROOM-32: PCB den 18 x 25.5, anten o phia tren (+Y)
    wy0, wy1 = L2 - 25.5, L2
    m.box(-9, 9, wy0, wy1, z1, z1 + 0.8, (0.1, 0.1, 0.12))
    m.box(-8, 8, wy0 + 0.6, wy0 + 0.6 + 17.6, z1 + 0.8, z1 + 3.2, SILVER, spec=0.7, shin=0.7)   # vo kim loai
    m.box(-6.5, 6.5, wy0 + 5, wy0 + 13, z1 + 3.2, z1 + 3.22, (0.62, 0.62, 0.64))                # nhan
    za = z1 + 0.82                                                                               # anten zigzag
    ay = wy1 - 1.2
    m.box(-7.5, 7.5, ay - 0.35, ay, za - 0.01, za, GOLD, spec=0.6)
    for i in range(8):
        x = -7.5 + i * 2.0
        m.box(x, x + 0.35, ay - 4.2, ay, za - 0.01, za, GOLD, spec=0.6)
        m.box(x, x + 2.35 if i < 7 else x + 0.35, ay - 4.2 if i % 2 == 0 else ay - 0.35, ay - 3.85 if i % 2 == 0 else ay, za - 0.01, za, GOLD, spec=0.6)
    # USB-C o canh duoi (-Y)
    m.box(-4.5, 4.5, -L2 - 0.8, -L2 + 6.6, z1, z1 + 3.2, SILVER, spec=0.8, shin=0.8)
    m.box(-3.3, 3.3, -L2 - 0.85, -L2 - 0.6, z1 + 0.9, z1 + 2.3, BLACK)
    # 2 nut EN / BOOT
    for x in (-10.2, 10.2):
        m.box(x - 1.9, x + 1.9, -L2 + 1.5, -L2 + 7.5, z1, z1 + 1.5, SILVER, spec=0.7)
        m.box(x - 1.1, x + 1.1, -L2 + 3.3, -L2 + 5.7, z1 + 1.5, z1 + 2.3, BLACK)
    # chip USB-UART, on ap, tu, LED
    m.box(-2.5, 2.5, -15.5, -10.5, z1, z1 + 0.9, BLACK)
    m.box(-7.8, -1.8, -6.5, -3.0, z1, z1 + 1.6, BLACK)
    m.box(-7.8, -1.8, -3.0, -2.2, z1, z1 + 0.3, SILVER)
    for (x, y) in ((4, -6), (6, -6), (4, -3), (6.5, -3), (-6, -12), (6, -13), (-9.5, -9)):
        m.box(x - 0.8, x + 0.8, y - 0.4, y + 0.4, z1, z1 + 0.5, (0.65, 0.55, 0.35))
    m.box(8.5, 9.5, -20.5, -19.5, z1, z1 + 0.5, (0.95, 0.2, 0.2))
    m.box(8.5, 9.5, -18.5, -17.5, z1, z1 + 0.5, (0.2, 0.4, 0.95))
    m.save('esp32_devkit_38p.wrl')


# ---------------- Driver TMC2208 (StepStick) + tan nhiet xanh, goc = tam giua 2 hang chan ----------------
def tmc2208(half):
    m = M()
    headers_under(m, [-half, half], -10.16, 10.16)
    z1 = ZB + 1.6
    m.box(-7.62, 7.62, -10.16, 10.16, ZB, z1, PCBK, spec=0.1)
    for sx in (-half, half):
        for k in range(8):
            m.cyl(sx, -8.89 + 2.54 * k, z1, z1 + 0.05, 0.7, GOLD, spec=0.6)
    # bien tro chinh dong (phia tren)
    m.box(-1.7, 1.7, 5.6, 9.0, z1, z1 + 1.4, (0.9, 0.9, 0.85))
    m.cyl(0, 7.3, z1 + 1.4, z1 + 2.2, 1.3, GOLD, spec=0.6)
    m.box(-1.0, 1.0, 7.15, 7.45, z1 + 2.2, z1 + 2.3, DARK)
    m.box(-0.15, 0.15, 6.3, 8.3, z1 + 2.2, z1 + 2.3, DARK)
    # tan nhiet nhom xanh
    hz0 = z1 + 1.0
    m.box(-6.5, 6.5, -9.6, 3.6, z1, hz0, (0.75, 0.75, 0.7))           # mieng dan tan nhiet
    m.box(-6.5, 6.5, -9.6, 3.6, hz0, hz0 + 1.6, BLUE_HS, spec=0.6, shin=0.5)
    for i in range(7):
        x = -6.5 + i * (13 - 1.0) / 6
        m.box(x, x + 1.0, -9.6, 3.6, hz0 + 1.6, hz0 + 9.0, BLUE_HS, spec=0.6, shin=0.5)
    m.save('tmc2208_heatsink.wrl')


# ---------------- Module INA219 (xanh duong), goc = chan 1, 6 chan theo -Y, than module ve phia +X ----------------
def ina219():
    m = M()
    yc = -6.35
    headers_under(m, [0], -13.97, 1.27)
    z1 = ZB + 1.6
    x0, x1, y0, y1 = -2.4, 23.0, yc - 11.45, yc + 11.45
    m.box(x0, x1, y0, y1, ZB, z1, BLUE_PCB, spec=0.2)
    for k in range(6):
        m.cyl(0, -2.54 * k, z1, z1 + 0.05, 0.75, GOLD, spec=0.6)
    for (x, y) in ((x0 + 2.6, y0 + 2.6), (x0 + 2.6, y1 - 2.6), (x1 - 2.6, y0 + 2.6), (x1 - 2.6, y1 - 2.6)):
        m.cyl(x, y, z1, z1 + 0.06, 1.6, (0.85, 0.85, 0.85), spec=0.5)
        m.cyl(x, y, z1, z1 + 0.08, 1.1, DARK)
    for k in range(2):                                               # lo terminal Vin (khong han)
        m.cyl(x1 - 3.5, yc - 2.5 + 5.0 * k, z1, z1 + 0.06, 1.2, GOLD, spec=0.6)
        m.cyl(x1 - 3.5, yc - 2.5 + 5.0 * k, z1, z1 + 0.08, 0.6, DARK)
    m.box(9.5, 15.8, yc + 3.6, yc + 6.8, z1, z1 + 0.6, BLACK)          # dien tro shunt R100
    m.box(10.8, 14.5, yc + 4.2, yc + 6.2, z1 + 0.6, z1 + 0.62, WHITE)
    m.box(6.0, 10.0, yc - 5.5, yc - 0.5, z1, z1 + 1.5, BLACK)          # chip INA219 SOIC-8
    for k in range(4):
        for sx in (5.5, 10.0):
            m.box(sx, sx + 0.5, yc - 5.0 + 1.27 * k, yc - 4.6 + 1.27 * k, z1, z1 + 0.6, SILVER)
    for (x, y) in ((14, yc - 3), (16, yc - 3), (14, yc - 6), (3.5, yc + 7), (3.5, yc - 8)):
        m.box(x - 0.8, x + 0.8, y - 0.4, y + 0.4, z1, z1 + 0.5, (0.65, 0.55, 0.35))
    m.save('ina219_module.wrl')


# ---------------- DHT11 tren tam mach nho (cam dung), goc = chan 1 ----------------
def dht11():
    m = M()
    yc = -2.54
    m.box(-1.27, 1.27, -6.35, 1.27, SOCK, SOCK + 2.5, BLACK)           # nhua chan
    m.box(1.3, 2.9, yc - 7.5, yc + 7.5, SOCK, SOCK + 19.0, (0.12, 0.45, 0.20), spec=0.2)   # tam mach dung
    for i in range(5):
        for j in range(7):
            m.cylx(2.9, 2.95, yc - 6 + 2.0 * j, SOCK + 3 + 3.2 * i, 0.5, GOLD, spec=0.5)
    bz0, bz1 = SOCK + 3.0, SOCK + 18.5
    m.box(-4.2, 1.3, yc - 6.0, yc + 6.0, bz0, bz1, (0.30, 0.72, 0.80), spec=0.2)          # than DHT11 xanh
    for i in range(6):                                                   # luoi thong gio mat truoc (-X)
        z = bz0 + 3.0 + i * 2.1
        m.box(-4.3, -4.15, yc - 4.5, yc + 4.5, z, z + 1.1, (0.10, 0.30, 0.35))
    m.save('dht11_module.wrl')


# ---------------- LED xanh la 5 mm, goc = chan 1, chan 2 o Y = -2.54 ----------------
def led_green():
    m = M()
    yc = -1.27
    for y in (0, -2.54):
        m.box(-0.25, 0.25, y - 0.25, y + 0.25, -3.0, 3.0, SILVER, spec=0.7)
    m.cyl(0, yc, 3.0, 4.0, 2.9, (0.25, 0.85, 0.30), spec=0.5, shin=0.6, tr=0.25)
    m.cyl(0, yc, 4.0, 8.6, 2.5, (0.25, 0.85, 0.30), spec=0.5, shin=0.6, tr=0.25)
    m.sph(0, yc, 8.6, 2.5, (0.25, 0.85, 0.30), spec=0.5, shin=0.6, tr=0.25)
    m.save('led_5mm_xanh.wrl')


# ---------------- Terminal KF-5.08 cam rut (de chan thang + dau cam co vit), goc = chan 1, cac chan theo +X ----------------
def kf508(n):
    m = M()
    GR = (0.12, 0.62, 0.30)
    GRD = (0.08, 0.48, 0.22)
    xa, xb = -2.54 - 0.4, (n - 1) * 5.08 + 2.54 + 0.4
    for k in range(n):                                                   # chan han
        m.box(k * 5.08 - 0.5, k * 5.08 + 0.5, -0.5, 0.5, -3.0, 0.5, SILVER, spec=0.7)
    m.box(xa, xb, -4.2, 4.2, 0, 9.0, GRD, spec=0.2)                      # de (header)
    # dau cam: mat co lo luon day huong -Y, vit tren dinh
    m.box(xa + 0.2, xb - 0.2, -5.2, 4.0, 9.0, 19.5, GR, spec=0.2)
    m.box(xa + 0.2, xb - 0.2, -6.2, -5.2, 9.0, 11.0, GR, spec=0.2)          # go keo tay
    for k in range(n):
        x = k * 5.08
        m.cyl(x, 0.6, 19.0, 19.52, 2.0, DARK)                            # lo vit
        m.cyl(x, 0.6, 19.0, 19.62, 1.6, SILVER, spec=0.8, shin=0.8)      # dau vit
        m.box(x - 1.4, x + 1.4, 0.35, 0.85, 19.62, 19.68, DARK)          # ranh vit
        m.box(x - 1.8, x + 1.8, -5.25, -5.15, 12.0, 15.6, BLACK)         # lo luon day
        m.box(x - 1.2, x + 1.2, -4.6, -3.0, 19.5, 19.55, BLACK)          # lo thu dien
    m.save('kf508_%dp_plugin.wrl' % n)


if __name__ == '__main__':
    esp32()
    tmc2208(6.62)          # 2 hang chan driver tren PCB cach nhau 13.24 mm
    ina219()
    dht11()
    led_green()
    kf508(2)
    kf508(3)
