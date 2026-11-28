"""Dong goi gia cong tac: 3MF (thong so in PETG, dau 0.4, khong support), anh xem truoc, trang xem 3D.
Chay sau tao_gia_cong_tac.py:  python dong_goi.py
"""
import base64
import os
import sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'khoa_truc_v2'))
import tao_3mf as T  # dung lai bo ghi 3MF cua khoa truc

STL_IN = os.path.join(HERE, 'gia_cong_tac_2020_v2_in.stl')
T.STL = STL_IN
T.OUT = os.path.join(HERE, 'gia_cong_tac_2020_v2_PETG_0.4.3mf')
T.NAME = 'gia_cong_tac_2020_v2'
T.OBJ_SETTINGS = dict(T.OBJ_SETTINGS)
T.OBJ_SETTINGS.update({
    'enable_support': '0',          # nam nghieng tren mat ben phang: chi con tran lo nho (cau noi <= 6 mm)
    'brim_type': 'no_brim',
    'brim_width': '0',
})
for k in ('support_type', 'support_on_build_plate_only', 'support_threshold_angle'):
    T.OBJ_SETTINGS.pop(k, None)
T.main()

lay = trimesh.load(STL_IN)
asm = trimesh.load(os.path.join(HERE, 'gia_cong_tac_2020_v2.stl'))

# anh xem truoc: tu the lap tren thanh 2020 + tu the in
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
L = np.array([0.4, -0.5, 0.8]); L /= np.linalg.norm(L)


def shade(ax, m, rgb):
    sh = np.clip(m.face_normals @ L, 0, 1) * 0.7 + 0.3
    ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=np.c_[sh * rgb[0], sh * rgb[1], sh * rgb[2]], edgecolor='none', zorder=3))


fig = plt.figure(figsize=(12, 6))
ax = fig.add_subplot(1, 2, 1, projection='3d', computed_zorder=False)
rail = trimesh.creation.box(extents=[20, 90, 20]); rail.apply_translation([0, 0, -10])
shade(ax, rail, (0.62, 0.65, 0.7)); shade(ax, asm, (0.22, 0.26, 0.32))
sw = trimesh.creation.box(extents=[15.9, 10.3, 27.8]); sw.apply_translation([0, 3 + 5.15, 2 + 13.9])
shade(ax, sw, (0.55, 0.1, 0.1))
ax.set_xlim(-30, 30); ax.set_ylim(-45, 45); ax.set_zlim(-20, 50); ax.set_box_aspect((60, 90, 70)); ax.view_init(22, -55); ax.set_axis_off()
ax.set_title('Lap tren thanh 2020 (do = cong tac)')
ax = fig.add_subplot(1, 2, 2, projection='3d', computed_zorder=False)
shade(ax, lay, (0.22, 0.26, 0.32))
ax.set_xlim(-30, 30); ax.set_ylim(-30, 30); ax.set_zlim(0, 30); ax.set_box_aspect((60, 60, 30)); ax.view_init(28, -50); ax.set_axis_off()
ax.set_title('Tu the in: nam nghieng, khong support')
plt.tight_layout(); plt.savefig(os.path.join(HERE, 'xem_truoc.png'), dpi=105)

# trang xem 3D (tu the lap)
tpl = open(os.path.join(HERE, '..', 'khoa_truc_v2', 'xem_3d.html'), encoding='utf-8').read()
import re
b64 = base64.b64encode(open(os.path.join(HERE, 'gia_cong_tac_2020_v2.stl'), 'rb').read()).decode()
tpl = re.sub(r'const B64="[^"]*";', 'const B64="' + b64 + '";', tpl)
tpl = re.sub(r'<div id="info">.*?</div>', '<div id="info"><b>Giá công tắc hành trình V-153 trên thanh 2020 – BẢN 2 (hạ thấp)</b><br>'
             'Công tắc ngang qua rãnh, đáy cách mặt thanh 2 mm, chân thả vào rãnh · đế + 2 lỗ M5 phía sau · lỗ M3 dưới tròn, trên rãnh ±2 mm<br>'
             'Kéo chuột trái: xoay · cuộn: phóng to · chuột phải: dời</div>', tpl, flags=re.S)
tpl = tpl.replace('<title>Khoa truc v2 - xem 3D</title>', '<title>Gia cong tac 2020 v2 - xem 3D</title>')
tpl = tpl.replace('o.target.set(0,0,20)', 'o.target.set(0,0,16)')
open(os.path.join(HERE, 'xem_3d.html'), 'w', encoding='utf-8').write(tpl)
print('xong: 3MF, xem_truoc.png, xem_3d.html')
