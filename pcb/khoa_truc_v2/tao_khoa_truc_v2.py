"""Khoa truc 8 mm - thanh nhom 2040, ban 2 (gia cuong). Chay: python tao_khoa_truc_v2.py
Xuat khoa_truc_8mm_2040_v2.stl (tu the lap, z = 0 la mat ap vao thanh 2040) va ban nam de in.

Giu nguyen de lap vua: lo truc 8.2, tong cao 60, lo insert M4 = 5.6, 2 hang lo M5 cach 20 mm (2 ranh cua 2040).
Mat bich KEO DAI doc thanh 2040: 70 x 40 mm, 4 lo M5 doi ra (+-27, +-10) (dai oc T truot trong ranh).
Gia cuong (ban cu gay o chan ong):
  - mat bich 12 mm (cu 10), lo bat M5 co hoc ma 2 mm -> chieu dai kep van 10 mm, dung lai vit cu
  - than ong VUONG 24 mm, bo goc R2 (cu tron O18): thanh mong nhat 7.9 mm (cu 4.9)
  - 8 gan day 5.4 mm (= 12 soi 0.45 -> dac hoan toan): 4 gan giua 4 mat ong + 4 gan o 4 goc,
    cao 22 mm len than ong, chan gan loe 9 mm; cot vit M5 de trong de dua luc giac vao
  - 4 lo vit kep truc thay 6: 2 hang, moi hang 2 lo doi dien, 2 hang xoay 90 do:
    phia gan dai (+-X) o 40 mm, phia gan ngan (+-Y) o 28 mm tren mat bich; 2 gan dai cao 28 mm, gan khac 22 mm
    -> khong gan nao che lo insert
  - Xuat them ban NAM DE IN (truc ong nam ngang): lop in chay doc theo ong, chiu uon tot nhat
"""
import math
import os
import numpy as np
import manifold3d as mf
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = 96

# ---------------- thong so (mm) ----------------
FL_X, FL_Y, FL_T, FL_R = 70.0, 40.0, 12.0, 3.0     # mat bich: dai (doc thanh 2040) x rong x day, bo goc
H_TOTAL = 60.0
BORE = 8.2                                        # lo truc 8 mm (+0.2 dung sai in)
TUBE_D = 24.0                                     # canh ong vuong
TUBE_R = 2.0                                      # bo goc ong vuong
M5_D, M5_POS = 5.6, [(27, 10), (27, -10), (-27, 10), (-27, -10)]
CB_D, CB_DEPTH = 9.6, 2.0                         # hoc ma dau vit M5 (dau luc giac O8.5)
INS_D = 5.6                                       # lo insert dong M4 (nhu ban cu)
# (cao z, goc hang lo): hang phia GAN DAI (+-X) o tren 40 mm; hang phia gan ngan (+-Y) o 28 mm
INS_ROWS = [(FL_T + 40.0, 0.0), (FL_T + 28.0, 90.0)]
RIB_T, RIB_ROOT_T, RIB_H, RIB_ROOT_H = 5.4, 9.0, 22.0, 3.0
RIB_H_LONG = 28.0                                  # 2 gan dai (+-X, doc mat bich 70) keo cao toi vi tri lo cu (28 mm)
LONG_RIBS = (0, 180)
RIB_ANGLES = [0, 45, 90, 135, 180, 225, 270, 315]  # giua 4 mat + 4 goc ong vuong (cot vit o +-20.3 do, xa gan)
EDGE_MARGIN = 1.0


def rounded_rect(w, h, r):
    cs = mf.CrossSection.square([w - 2 * r, h - 2 * r], center=True)
    return cs.offset(r, mf.JoinType.Round, circular_segments=SEG)


def cyl(d, h, z0=0.0):
    return mf.Manifold.cylinder(h, d / 2, d / 2, SEG).translate([0, 0, z0])


def rib(angle_deg, rib_h=RIB_H):
    """Gan tam giac trong mat phang huong kinh: chan rong (loe) o mat bich, nhon dan len than ong."""
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    r0 = TUBE_D / 2 - 0.5                         # an nhe vao ong de dinh lien
    # ban kinh toi da theo huong nay (khong ra ngoai mat bich)
    lim = min((FL_X / 2) / max(abs(c), 1e-9), (FL_Y / 2) / max(abs(s), 1e-9)) - EDGE_MARGIN
    r1 = lim
    z0, z1 = FL_T, FL_T + rib_h
    pts = []
    for r, t, z in [(r0, RIB_ROOT_T, z0), (r1, RIB_ROOT_T, z0),
                    (r0, RIB_T, z0 + RIB_ROOT_H), (r1 - (r1 - r0) * RIB_ROOT_H / rib_h, RIB_T, z0 + RIB_ROOT_H),
                    (r0, RIB_T, z1)]:
        for side in (-1, 1):
            px, py = r * c - side * t / 2 * s, r * s + side * t / 2 * c
            pts.append([px, py, z])
    return mf.Manifold.hull_points(np.array(pts, dtype=np.float32))


def build():
    flange = mf.Manifold.extrude(rounded_rect(FL_X, FL_Y, FL_R), FL_T)
    tube = mf.Manifold.extrude(rounded_rect(TUBE_D, TUBE_D, TUBE_R), H_TOTAL - FL_T + 0.01).translate([0, 0, FL_T - 0.01])
    body = flange + tube
    # de vuong chan ong: lap khe giua chan gan, vat chuyen tiep ong - mat bich
    collar = mf.Manifold.extrude(rounded_rect(TUBE_D + 4, TUBE_D + 4, TUBE_R + 1), 2.5).translate([0, 0, FL_T - 0.01])
    collar = collar + mf.Manifold.extrude(rounded_rect(TUBE_D + 4, TUBE_D + 4, TUBE_R + 1), 1.5,
                                          scale_top=(TUBE_D / (TUBE_D + 4), TUBE_D / (TUBE_D + 4))).translate([0, 0, FL_T + 2.49])
    body = body + collar
    for ang in RIB_ANGLES:
        body = body + rib(ang, RIB_H_LONG if ang in LONG_RIBS else RIB_H)
    # gan khong duoc lo ra ngoai duong vien mat bich
    body = body ^ mf.Manifold.extrude(rounded_rect(FL_X, FL_Y, FL_R), H_TOTAL)
    # cat: lo truc, lo M5 + hoc ma, lo insert
    body = body - cyl(BORE, H_TOTAL + 2, -1)
    for x, y in M5_POS:
        body = body - cyl(M5_D, FL_T + 2, -1).translate([x, y, 0])
        body = body - cyl(CB_D, 40, FL_T - CB_DEPTH).translate([x, y, 0])   # hoc ma + cot trong de dua luc giac
    for z, ang in INS_ROWS:
        hole = mf.Manifold.cylinder(TUBE_D + 4, INS_D / 2, INS_D / 2, SEG, center=True).rotate([0, 90, 0])
        body = body - hole.rotate([0, 0, ang]).translate([0, 0, z])
    # vat mep lo truc o day (chong "chan voi" lam hep lo)
    body = body - mf.Manifold.cylinder(0.8, BORE / 2 + 0.6, BORE / 2, SEG).translate([0, 0, -0.001])
    return body


def main():
    m = build()
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)
    out = os.path.join(HERE, 'khoa_truc_8mm_2040_v2.stl')
    tm.export(out)
    print('STL:', out)
    # ban nam de in: truc ong (z cu) -> X, y cu -> Z (dung), x cu -> Y. Mat bich dung, mep dai 70 mm nam tren ban; mat duoi ong vuong nam ngang.
    lay = tm.copy()
    lay.apply_transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=float))
    lay.apply_translation([-lay.bounds[:, 0].mean(), -lay.bounds[:, 1].mean(), -lay.bounds[0, 2]])
    out2 = os.path.join(HERE, 'khoa_truc_8mm_2040_v2_nam_in.stl')
    lay.export(out2)
    print('STL nam de in:', out2, '| khoi %.1f x %.1f x %.1f mm' % tuple(lay.bounds[1] - lay.bounds[0]))
    print('kin nuoc (watertight):', tm.is_watertight, '| the tich %.1f cm3 | khoi %.1f x %.1f x %.1f mm'
          % (tm.volume / 1000, *(tm.bounds[1] - tm.bounds[0])))
    return tm


if __name__ == '__main__':
    main()
