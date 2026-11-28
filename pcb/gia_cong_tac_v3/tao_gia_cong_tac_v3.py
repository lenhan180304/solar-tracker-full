"""Gia cong tac hanh trinh V-153-1C25 tren thanh 2020 - BAN 3: cong tac KHONG CAN OC VIT, chinh duoc chieu cao.
(De bat vao thanh bang 2 vit M5 + dai oc T; cong tac giu bang khay ranh truot, khong can vit M3.)
Chay: python tao_gia_cong_tac_v3.py

2 chi tiet in rieng:
  1) DE + COT RANG: de bat 2 vit M5 + dai oc T vao ranh tren (sau cot); cot dung co rang V buoc 2.5 mm o mat +X,
     gan chong o chan cot. In dung tren mat day phang.
  2) CON TRUOT + KHAY: ong long om cot, LAY LO XO (ngon tay dan hoi o thanh +X) bap vao rang -> boc tai lay, keo
     len / an xuong tung nac 2.5 mm. Khay giu cong tac THEO THAN (27.8 x 15.9 x 10.3), khong dung lo vit:
     2 go chan + 2 mi o day, mi ben, MOC LAY o mep tren (nghieng cong tac, dut day vao duoi mi roi an dau tren cho moc bap).

He toa do lap: thanh 2020 doc truc Y, Z len, mat tren thanh z = 0, tam thanh x = 0.
Nhin tu mat truoc cong tac (+Y): ben phai nguoi nhin la -X. Can gat (chot) o canh +X phia tren (nhu anh).
"""
import os
import numpy as np
import manifold3d as mf
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = 48

# ---------------- thanh 2020 + kep ----------------
RAIL = 20.0
CL = 0.15                          # khe ho moi ben giua kep va thanh
KW_T = 2.2                         # day thanh ben kep (dan hoi)
KTOP_T = 5.0                       # day de: 5 mm de nac thap nhat van cach thanh >= 8 mm (chan cong tac ~6.5 mm khong cham thanh)
K_Y0, K_Y1 = -12.0, 12.0           # chieu dai kep doc thanh
K_ZBOT = -14.0                     # thanh ben kep xuong toi
TAB_IN, TAB_Z0, TAB_Z1, TAB_RAMP = 1.2, -12.4, -8.0, 2.2   # ngam: nho vao 1.2, nam trong mieng ranh ben (z -13.1..-6.9)
# ---------------- cot rang ----------------
POST_X, POST_Y0, POST_Y1 = 6.0, -12.0, -6.0   # cot: x +-6, y -12..-6 (mat sau bang mat dau kep -> in nam khong support)
TRAVEL = 20.0                      # hanh trinh chinh = chieu dai thanh rang (20 mm = 9 nac x 2.5)
GAP0 = 0.2                         # nac 0: day con truot cach mat de 0.2 mm (khong ket)
POST_H = 40.0                      # cao cot tren de: nac cao nhat con truot van om cot >= 20 mm
PITCH, TOOTH_D = 2.5, 1.0          # rang V 90 do
# ---------------- con truot ----------------
SL_CL = 0.25                       # khe ho ong long - cot
SL_T = 2.2                         # day thanh ong long
FIN_W, FIN_Z0, FIN_Z1, FIN_GAP, FIN_T = 5.0, 3.0, 20.0, 0.8, 1.4   # ngon tay lay dai 17 mm (o thanh +X)
TRAY_T = 3.0                       # tam lung khay (phia truoc ong long)
SW_W, SW_L, SW_T = 15.9, 27.8, 10.3
SW_Z0 = 3.0                        # day cong tac tren day con truot (go chan day 3 mm)
LIP = 1.5                          # mi om mat truoc cong tac
HOOK_T = 1.4                       # canh tay moc lay

KTOP_Z1 = KTOP_T                   # mat tren kep z = 3
IN_X = RAIL / 2 + CL               # mat trong thanh ben kep


def box(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def prism_xz(pts_xz, y0, y1):
    """Lang tru: da giac loi trong mat XZ, keo dai doc Y."""
    pts = [[x, y, z] for x, z in pts_xz for y in (y0, y1)]
    return mf.Manifold.hull_points(np.array(pts, dtype=np.float32))


def prism_yz(pts_yz, x0, x1):
    pts = [[x, y, z] for y, z in pts_yz for x in (x0, x1)]
    return mf.Manifold.hull_points(np.array(pts, dtype=np.float32))


# ======================= CHI TIET 1: DE + COT RANG (bat 2 vit M5 + dai oc T vao ranh tren) =======================
BASE_W = 24.0
BASE_Y0, BASE_Y1 = -35.0, 12.0
M5_D, M5_Y = 5.5, (-19.5, -29.5)          # sau cot, dau vit khong vuong con truot khi ha thap nhat


def part_base():
    body = box(-BASE_W / 2, BASE_W / 2, BASE_Y0, BASE_Y1, 0, KTOP_T)
    body = body - box(-9.0, 9.0, -4.0, BASE_Y1 + 1, -1, KTOP_T + 1)          # khoet truoc: chan cong tac + day tha xuong ranh
    for y in M5_Y:
        body = body - mf.Manifold.cylinder(KTOP_T + 2, M5_D / 2, M5_D / 2, SEG).translate([0, y, -1])
    post = box(-POST_X, POST_X, POST_Y0, POST_Y1, KTOP_T - 0.01, KTOP_T + POST_H)
    z = KTOP_T + GAP0 + 4.0
    while z <= KTOP_T + GAP0 + 4.0 + TRAVEL + 0.01:        # rang chi dai TRAVEL (9 rang)
        post = post - prism_xz([(POST_X + 0.01, z - TOOTH_D), (POST_X - TOOTH_D, z), (POST_X + 0.01, z + TOOTH_D)], POST_Y0 - 1, POST_Y1 + 1)
        z += PITCH
    post = post - prism_yz([(POST_Y0 - 1, KTOP_T + POST_H - 1.2), (POST_Y0 - 1, KTOP_T + POST_H + 1), (POST_Y1 + 1, KTOP_T + POST_H + 1),
                            (POST_Y1 + 1, KTOP_T + POST_H - 1.2)], -POST_X - 1, -POST_X + 1.0)
    # KHONG them gan chong chan cot: con truot ha toi sat de (nac 0) nen moi chi tiet them ben canh cot deu bi vuong.
    return body + post


# ======================= CHI TIET 2: CON TRUOT + KHAY (toa do lap, day con truot z = 0) =======================
# Khoi lien rong 20 (x +-10), cot luon xuyen tu duoi len tren -> in NAM NGUA tren lung phang, khong support.
# Giu cong tac kieu RANH TRUOT: san 2 dai + mi truoc o day, thanh chan + mi truoc o dinh (nua -X), chan dau o -X.
# Cong tac luon NGANG tu phia +X (phia can gat) vao, cham chan -X. Luc gat can day cong tac ve -X -> ep vao chan.
SLI_X = POST_X + SL_CL                      # mat trong ong long theo X
SLI_Y0, SLI_Y1 = POST_Y0 - SL_CL, POST_Y1 + SL_CL
SLO_X = 10.0
SLO_Y0 = SLI_Y0 - SL_T                      # lung
TRAY_Y1 = SLI_Y1 + TRAY_T                   # mat truoc khay (lung cong tac ap vao)
SW_Y0, SW_Y1 = TRAY_Y1, TRAY_Y1 + SW_T
SW_X = SW_W / 2
SW_TOP = SW_Z0 + SW_L                       # dinh than cong tac
BAR_T = 1.6                                 # thanh chan dinh
SL_H = SW_TOP + 0.2 + BAR_T                 # cao con truot
FLOOR_W = 1.8                               # be rong moi dai san; khe giua 2 dai = 10.3 - 3.6 = 6.7 mm cho chan cam (tab 4.8 hoac 6.3 mm deu lot)
LIP_H = 2.5                                 # chieu cao mi truoc (day + dinh)


def part_slider():
    body = box(-SLO_X, SLO_X, SLO_Y0, TRAY_Y1, 0, SL_H)
    body = body - box(-SLI_X, SLI_X, SLI_Y0, SLI_Y1, -1, SL_H + 1)             # lo luon cot
    # ngon tay lay o thanh +X: cat chu U xuyen thanh, goc o tren (FIN_Z1); ngon tay mong FIN_T phia trong
    fy0 = (SLI_Y0 + SLI_Y1) / 2 - FIN_W / 2
    fy1 = fy0 + FIN_W
    g = FIN_GAP
    body = body - box(SLI_X - 0.5, SLO_X + 1, fy0 - g, fy0, FIN_Z0 - g, FIN_Z1)
    body = body - box(SLI_X - 0.5, SLO_X + 1, fy1, fy1 + g, FIN_Z0 - g, FIN_Z1)
    body = body - box(SLI_X - 0.5, SLO_X + 1, fy0 - g, fy1 + g, FIN_Z0 - g, FIN_Z0)
    body = body - box(SLI_X + FIN_T, SLO_X + 1, fy0 - 0.01, fy1 + 0.01, FIN_Z0 + 2.6, FIN_Z1 - 1.5)
    tip = FIN_Z0 + 1.0                       # tam rang lay = tam ranh rang tren cot (nac chinh xac)
    body = body + prism_xz([(SLI_X + 0.4, tip - TOOTH_D), (SLI_X - 0.8, tip), (SLI_X + 0.4, tip + TOOTH_D)], fy0, fy1)   # rang lay
    body = body + box(SLI_X, SLO_X + 2.5, fy0, fy1, FIN_Z0, FIN_Z0 + 2.6)                                              # tai boc
    # ---- ranh giu cong tac ----
    front = SW_Y1 + LIP
    body = body + box(-SLO_X, SLO_X, TRAY_Y1 - 0.01, TRAY_Y1 + FLOOR_W, 0, SW_Z0)          # san dai sau
    body = body + box(-SLO_X, SLO_X, SW_Y1 - FLOOR_W, front, 0, SW_Z0)                     # san dai truoc
    body = body + box(-SLO_X, SLO_X, SW_Y1, front, SW_Z0 - 0.01, SW_Z0 + LIP_H)            # mi truoc day
    body = body + box(-SLO_X, -SW_X - 0.1, TRAY_Y1 - 0.01, front, 0, SW_Z0 + 6.0)          # chan dau -X (thap: tranh chan ben)
    zb = SW_TOP + 0.2
    body = body + box(-SLO_X, 0.0, TRAY_Y1 - 0.01, front, zb, zb + BAR_T)                  # thanh chan dinh (nua -X)
    body = body + box(-SLO_X, 0.0, SW_Y1, front, zb - LIP_H, zb + 0.01)                    # mi truoc dinh
    return body


def to_tm(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)


def lay_flat(tm, axis_down):
    """Xoay sao cho mat co phap tuyen axis_down (-X / -Y ...) nam xuong ban, roi dat giua."""
    t = tm.copy()
    target = np.array([0, 0, -1.0])
    a = np.array(axis_down, float)
    if not np.allclose(a, target):
        R = trimesh.geometry.align_vectors(a, target)
        t.apply_transform(R)
    t.apply_translation([-t.bounds[:, 0].mean(), -t.bounds[:, 1].mean(), -t.bounds[0, 2]])
    return t


def main(height=10.0):
    clip = to_tm(part_base())
    slider = to_tm(part_slider())
    clip.export(os.path.join(HERE, 'de_cot_rang_lap.stl'))
    slider.export(os.path.join(HERE, 'con_truot_khay_lap.stl'))
    # tu the in: de nam tren mat day (in dung), con truot nam tren lung (y nho nhat)
    clip_p = lay_flat(clip, [0, 0, -1]); clip_p.export(os.path.join(HERE, 'de_cot_rang_in.stl'))
    sl_p = lay_flat(slider, [0, -1, 0]); sl_p.export(os.path.join(HERE, 'con_truot_khay_in.stl'))
    for n, t in (('de + cot', clip), ('con truot + khay', slider)):
        print('%-16s watertight %s | %.1f cm3 | %.1f x %.1f x %.1f mm | khoi %d'
              % (n, t.is_watertight, t.volume / 1000, *(t.bounds[1] - t.bounds[0]), len(t.split(only_watertight=False))))
    for n, t in (('in de', clip_p), ('in con truot', sl_p)):
        bot = (t.triangles_center[:, 2] < 0.01) & (t.face_normals[:, 2] < -0.99)
        ov = (t.face_normals[:, 2] < -0.71) & (t.triangles_center[:, 2] > 0.3)
        print('%-14s tiep xuc ban %.0f mm2 | mat treo >45 do %.0f mm2 | %.1f x %.1f x %.1f'
              % (n, t.area_faces[bot].sum(), t.area_faces[ov].sum(), *(t.bounds[1] - t.bounds[0])))
    return clip, slider


if __name__ == '__main__':
    main()
