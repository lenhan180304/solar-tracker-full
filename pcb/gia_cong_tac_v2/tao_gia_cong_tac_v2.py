"""Gia cong tac hanh trinh V-153-1C25 tren thanh 2020 - BAN 2 (ha thap, dung ngay tren ranh).
Chay: python tao_gia_cong_tac_v2.py -> gia_cong_tac_2020_v2.stl (tu the lap) + gia_cong_tac_2020_v2_in.stl (tu the in)

He toa do lap: thanh 2020 chay doc Y, Z len, mat tren thanh z = 0, ranh tren o giua (x = +-3.1).
  - Cong tac NGANG qua ranh (mat cong tac vuong goc thanh), can gat chia len, DAY CONG TAC CACH MAT THANH 2 mm,
    chan cam o day tha xuong long ranh. Phia truoc tam dung KHONG co de (de trong cho chan cam + day).
  - Tam dung day 6 mm dung truc tiep tren mat thanh; de + 2 lo M5 (vit + dai oc T, cung ranh) nam PHIA SAU tam dung.
  - Lo cong tac cheo 22.2 (doc than) x 10.3 (ngang than): lo duoi tron, lo tren ranh +-2 mm bu sai so; ranh dai oc M3 o mat sau.
  - Go khop ranh duoi de + duoi tam dung (khong lan sang phia truoc cho chan cam).
  - Hoc tren de ngay sau lo duoi: tha dai oc M3 + dua vit (lo duoi thap ngang tam de).
In: nam nghieng tren mat ben phang X = -12 -> khong can support.
"""
import os
import sys
import numpy as np
import manifold3d as mf
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'gia_cong_tac'))
import tao_gia_cong_tac as V1   # dung lai ham box / slot_y / nut_slot / to_tm cua ban 1

# ---------------- thong so (mm) ----------------
W = 24.0                      # be rong (ngang thanh)
BASE_T = 5.0
BASE_Y0, BASE_Y1 = -33.0, 3.0 # de chi o phia sau (Y < 3); tam dung y -3..3
KEY_W, KEY_H = 5.8, 1.5
M5_D, M5_Y = 5.5, (-17.0, -28.0)
NOTCH = (3.8, 8.0)            # hoc tren de sau lo duoi: nua rong X, sau Y (de tha dai oc M3 + dua vit)
WALL_T = 6.0
Y_BACK, Y_FRONT = -WALL_T / 2, WALL_T / 2
SW_L = 27.8
SW_LIFT = 2.0                 # day cong tac cach mat thanh
HOLE_DZ, HOLE_DX = 22.2, 10.3
M3_D = 3.4
SLOT_TOP = 2.0                # lo tren: ranh +-2 mm; lo duoi: tron
GUSSET_T, GUSSET_D, GUSSET_H = 3.0, 14.0, 14.0

SW_ZC = SW_LIFT + SW_L / 2
Z_UP, Z_LO = SW_ZC + HOLE_DZ / 2, SW_ZC - HOLE_DZ / 2
NUT_R = V1.NUT_AF / 2 / 0.8660254
WALL_H = max(SW_LIFT + SW_L + 2.0, Z_UP + SLOT_TOP + NUT_R + 2.5)


def build():
    base = V1.box(-W / 2, W / 2, BASE_Y0, Y_BACK + 0.01, 0, BASE_T)
    wall = V1.box(-W / 2, W / 2, Y_BACK, Y_FRONT, 0, WALL_H)
    key = V1.box(-KEY_W / 2, KEY_W / 2, BASE_Y0, Y_FRONT, -KEY_H, 0.01)
    body = base + wall + key
    for sx in (-1, 1):                                          # gan sau, mat trong vat 45 do (in khong support)
        x1 = sx * W / 2; x0 = x1 - sx * GUSSET_T; k = GUSSET_T
        outer = [[x1, Y_BACK + 0.01, BASE_T - 0.01], [x1, Y_BACK - GUSSET_D, BASE_T - 0.01], [x1, Y_BACK + 0.01, BASE_T + GUSSET_H]]
        inner = [[x0, Y_BACK + 0.01, BASE_T - 0.01], [x0, Y_BACK - GUSSET_D + k, BASE_T - 0.01], [x0, Y_BACK + 0.01, BASE_T + GUSSET_H - k]]
        body = body + mf.Manifold.hull_points(np.array(outer + inner, dtype=np.float32))
    for y in M5_Y:
        body = body - mf.Manifold.cylinder(BASE_T + KEY_H + 2, M5_D / 2, M5_D / 2, V1.SEG).translate([0, y, -KEY_H - 1])
    # lo cong tac (nhin tu mat truoc +Y: lo tren ben phai = -X, lo duoi ben trai = +X)
    body = body - V1.slot_y(-HOLE_DX / 2, Z_UP, M3_D, Y_BACK - 1, Y_FRONT + 1, SLOT_TOP)
    body = body - V1.nut_slot(-HOLE_DX / 2, Z_UP, Y_BACK - 1, Y_BACK + V1.NUT_T, SLOT_TOP)
    body = body - V1.slot_y(HOLE_DX / 2, Z_LO, M3_D, Y_BACK - 1, Y_FRONT + 1, 0.001)
    body = body - V1.nut_slot(HOLE_DX / 2, Z_LO, Y_BACK - 1, Y_BACK + V1.NUT_T, 0.001)
    # lo duoi nam thap (ngang de) -> khoet hoc tren de ngay sau lo de thả dai oc M3 va dua vit vao
    nx, nd = NOTCH
    body = body - V1.box(HOLE_DX / 2 - nx, HOLE_DX / 2 + nx, Y_BACK - nd, Y_BACK + 0.01, -0.01, BASE_T + 2)
    return body


def main():
    tm = V1.to_tm(build())
    tm.export(os.path.join(HERE, 'gia_cong_tac_2020_v2.stl'))
    lay = tm.copy()
    lay.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [0, 1, 0]))
    lay.apply_translation([-lay.bounds[:, 0].mean(), -lay.bounds[:, 1].mean(), -lay.bounds[0, 2]])
    lay.export(os.path.join(HERE, 'gia_cong_tac_2020_v2_in.stl'))
    print('watertight', tm.is_watertight, '| %.1f cm3 | lap %.1f x %.1f x %.1f | in %.1f x %.1f x %.1f mm | tam dung cao %.1f, lo duoi z=%.1f, lo tren z=%.1f'
          % (tm.volume / 1000, *(tm.bounds[1] - tm.bounds[0]), *(lay.bounds[1] - lay.bounds[0]), WALL_H, Z_LO, Z_UP))


if __name__ == '__main__':
    main()
