"""Gia do cong tac hanh trinh V-153-1C25 tren thanh nhom 2020. Chay: python tao_gia_cong_tac.py
Xuat: gia_cong_tac_2020.stl (tu the lap) + gia_cong_tac_2020_in.stl (tu the in: nam nghieng, khong support)
      + gia_cong_tac_2020_PETG_0.4.3mf (co thong so in).

He toa do lap: thanh 2020 chay doc truc Y, Z huong len, mat tren thanh o z = 0.
  - De 24 x 36 x 5 mm, go 5.8 x 1.5 mm duoi de khop ranh 2020 (chong xoay), 2 lo M5 (vit + dai oc T).
  - Tam dung day 6 mm, nam NGANG thanh (mat phang XZ); cong tac bat o mat truoc (+Y), dung doc, can gat chia len.
  - 2 lo M3 dang ranh truot +-4 mm (chinh diem tac dong) + ranh giu dai oc M3 o mat sau.
  - 2 gan chong sau tam dung.
Lo cong tac (V-15 / V-153): 2 lo O3.1 nam CHEO: cach 22.2 mm theo chieu dai than, 10.3 mm theo chieu ngang
(nhin tu mat truoc: lo tren o ben PHAI, lo duoi o ben TRAI - nhu anh). DO LAI truoc khi in, sua HOLE_DX / HOLE_DZ.
"""
import os
import numpy as np
import manifold3d as mf
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = 64

# ---------------- thong so (mm) ----------------
BASE_X, BASE_Y, BASE_T = 24.0, 36.0, 5.0
KEY_W, KEY_H = 5.8, 1.5                  # go khop ranh 2020 (ranh rong ~6.2)
M5_D, M5_Y = 5.5, 12.0                   # 2 lo M5 o y = +-12
WALL_T, WALL_X = 6.0, 24.0
SW_W, SW_L = 15.9, 27.8                  # than cong tac: rong x dai (dung doc)
SW_LIFT = 10.0                           # day cong tac cach mat de (cho chan cam)
HOLE_DZ, HOLE_DX = 22.2, 10.3            # khoang cach 2 lo: theo chieu dai, theo chieu ngang (CHEO)
SLOT = 4.0                               # ranh truot +- mm
M3_D = 3.4
NUT_AF, NUT_T = 5.7, 2.6                 # ranh dai oc M3 (5.5 AF + du), sau 2.6
GUSSET_T, GUSSET_D, GUSSET_H = 3.0, 12.0, 18.0

SW_Z0 = BASE_T + SW_LIFT                 # day than cong tac
SW_ZC = SW_Z0 + SW_L / 2                 # tam than cong tac
NUT_R = NUT_AF / 2 / 0.8660254          # ban kinh dinh luc giac dai oc
# dinh tam dung: phu het than cong tac VA bao kin ranh truot + ranh dai oc cua lo tren (con 2.5 mm nhua o tren)
WALL_H = max(SW_Z0 + SW_L + 2.0, SW_ZC + HOLE_DZ / 2 + SLOT + NUT_R + 2.5)
Y_FRONT, Y_BACK = WALL_T / 2, -WALL_T / 2


def box(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def slot_y(xc, zc, d, depth_y0, depth_y1, half_len):
    """Ranh tron dai theo Z, xuyen theo truc Y (tu y0 den y1)."""
    c = mf.Manifold.cylinder(depth_y1 - depth_y0, d / 2, d / 2, SEG).rotate([-90, 0, 0]).translate([xc, depth_y0, 0])
    return mf.Manifold.batch_hull([c.translate([0, 0, zc - half_len]), c.translate([0, 0, zc + half_len])])


def nut_slot(xc, zc, y0, y1, half_len):
    """Ranh luc giac (dai oc M3) dai theo Z, dat dai oc truot len xuong, khong xoay."""
    r = NUT_AF / 2 / np.cos(np.pi / 6)
    hexcs = mf.CrossSection.circle(r, 6).rotate(30)          # 2 canh phang nam ngang -> dai oc khong xoay trong ranh
    h = mf.Manifold.extrude(hexcs, y1 - y0).rotate([-90, 0, 0]).translate([xc, y0, 0])
    return mf.Manifold.batch_hull([h.translate([0, 0, zc - half_len]), h.translate([0, 0, zc + half_len])])


def build():
    base = box(-BASE_X / 2, BASE_X / 2, -BASE_Y / 2, BASE_Y / 2, 0, BASE_T)
    key = box(-KEY_W / 2, KEY_W / 2, -BASE_Y / 2, BASE_Y / 2, -KEY_H, 0.01)
    wall = box(-WALL_X / 2, WALL_X / 2, Y_BACK, Y_FRONT, BASE_T - 0.01, WALL_H)
    body = base + key + wall
    # gan chong phia sau (tam giac trong mat phang YZ), sat 2 mep X.
    # Mat trong cua gan vat 45 do (tam giac trong thu nho ve goc) -> khi in nam nghieng, gan phia tren khong treo -> khong support
    for sx in (-1, 1):
        x1 = sx * WALL_X / 2
        x0 = x1 - sx * GUSSET_T
        k = GUSSET_T                                         # thu vao 3 mm o mat trong = vat 45 do
        outer = [[x1, Y_BACK + 0.01, BASE_T - 0.01], [x1, Y_BACK - GUSSET_D, BASE_T - 0.01], [x1, Y_BACK + 0.01, BASE_T + GUSSET_H]]
        inner = [[x0, Y_BACK + 0.01, BASE_T - 0.01], [x0, Y_BACK - GUSSET_D + k, BASE_T - 0.01], [x0, Y_BACK + 0.01, BASE_T + GUSSET_H - k]]
        body = body + mf.Manifold.hull_points(np.array(outer + inner, dtype=np.float32))
    # lo M5 (xuyen de + go)
    for sy in (-1, 1):
        body = body - mf.Manifold.cylinder(BASE_T + KEY_H + 2, M5_D / 2, M5_D / 2, SEG).translate([0, sy * M5_Y, -KEY_H - 1])
    # 2 lo cong tac (cheo): nhin tu mat truoc (+Y) -> ben phai nguoi nhin la -X
    holes = [(-HOLE_DX / 2, SW_ZC + HOLE_DZ / 2), (HOLE_DX / 2, SW_ZC - HOLE_DZ / 2)]
    for x, z in holes:
        body = body - slot_y(x, z, M3_D, Y_BACK - 1, Y_FRONT + 1, SLOT)
        body = body - nut_slot(x, z, Y_BACK - 1, Y_BACK + NUT_T, SLOT)
    return body


def to_tm(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)


def main():
    tm = to_tm(build())
    tm.export(os.path.join(HERE, 'gia_cong_tac_2020.stl'))
    # tu the in: nam nghieng tren mat X = -12 (mat ben phang: de + tam dung + gan cung mat phang) -> khong support
    lay = tm.copy()
    lay.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [0, 1, 0]))   # -X -> -Z (xuong ban)
    lay.apply_translation([-lay.bounds[:, 0].mean(), -lay.bounds[:, 1].mean(), -lay.bounds[0, 2]])
    lay.export(os.path.join(HERE, 'gia_cong_tac_2020_in.stl'))
    print('watertight', tm.is_watertight, '| the tich %.1f cm3 | lap %.1f x %.1f x %.1f | in %.1f x %.1f x %.1f mm'
          % (tm.volume / 1000, *(tm.bounds[1] - tm.bounds[0]), *(lay.bounds[1] - lay.bounds[0])))
    return tm, lay


if __name__ == '__main__':
    main()
