"""Video MO PHONG (minh hoa) gia cong tac hanh trinh tren thanh 2020:
  1) lap rap: gia ha xuong khop ranh thanh 2020, cong tac truot vao mat truoc
  2) xoay quanh cum da lap
  3) tac dong: canh tay quay (tuong trung khung xoay cua tracker) day can gat -> cong tac TAC DONG roi nha
Chay: python tao_video_cong_tac.py -> mo_phong_cong_tac.mp4
"""
import os
import shutil
import subprocess
import tempfile
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection
import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'mo_phong_cong_tac_v2.mp4')
FPS = 24
LIGHT = np.array([0.45, 0.35, 0.82]); LIGHT /= np.linalg.norm(LIGHT)

BRACKET = trimesh.load(os.path.join(HERE, 'gia_cong_tac_2020_v2.stl'))
# thanh 2020 (than + 4 ranh ve bang khoi toi o giua moi mat cho de nhin)
RAIL = trimesh.creation.box(extents=[20, 100, 20]); RAIL.apply_translation([0, 0, -10])
SLOT_TOP = trimesh.creation.box(extents=[6.2, 100.2, 0.4]); SLOT_TOP.apply_translation([0, 0, 0.05])
# cong tac: than 15.9 (X) x 10.3 (Y) x 27.8 (Z), mat sau ap mat truoc tam dung (y = 3)
SW_Y0, SW_Z0 = 3.0, 2.0
BODY = trimesh.creation.box(extents=[15.9, 10.3, 27.8]); BODY.apply_translation([0, SW_Y0 + 5.15, SW_Z0 + 13.9])
STRIPE = trimesh.creation.box(extents=[15.95, 3.0, 2.0]); STRIPE.apply_translation([0, SW_Y0 + 10.3 - 1.4, SW_Z0 + 27.8 - 1.2])
TERMS = []
for x in (-5.0, 0.5, 5.5):
    t = trimesh.creation.box(extents=[0.8, 4.8, 7.0]); t.apply_translation([x, SW_Y0 + 5.15, SW_Z0 - 3.4]); TERMS.append(t)
PIVOT = np.array([8.3, SW_Y0 + 5.15, SW_Z0 + 24.5])   # chot can gat: canh +X, gan dinh (nhu anh)
LEVER_LEN = 52.0
LEVER_REST = np.radians(8.0)                          # can nghieng ra ngoai 8 do khi nha
ARM_HUB = np.array([70.0, SW_Y0 + 5.15, 0.0]); ARM_LEN = 62.0; ARM_Z = PIVOT[2] + 38.0


def lever_pts(theta):
    d = np.array([np.sin(theta), 0, np.cos(theta)])
    return PIVOT, PIVOT + LEVER_LEN * d


def arm_box(phi):
    a = trimesh.creation.box(extents=[ARM_LEN, 6, 6]); a.apply_translation([ARM_LEN / 2, 0, 0])
    a.apply_transform(trimesh.transformations.rotation_matrix(phi, [0, 0, 1]))
    a.apply_translation([ARM_HUB[0], ARM_HUB[1], ARM_Z]); return a


HUB = trimesh.creation.cylinder(radius=7, height=10); HUB.apply_translation([ARM_HUB[0], ARM_HUB[1], ARM_Z])
POST = trimesh.creation.cylinder(radius=3, height=ARM_Z + 20); POST.apply_translation([ARM_HUB[0], ARM_HUB[1], (ARM_Z + 20) / 2 - 20])


def add(ax, m, rgb, z, alpha=1.0, off=(0, 0, 0)):
    tri = m.triangles + np.array(off)
    sh = np.clip(m.face_normals @ LIGHT, 0, 1) * 0.65 + 0.35
    ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[sh * rgb[0], sh * rgb[1], sh * rgb[2], np.full_like(sh, alpha)],
                                         edgecolor='none', zorder=z))


def frame(path, azim, elev, br_dz=0.0, sw_dy=0.0, theta=LEVER_REST, phi=None, on=False, caption='', show_sw=True):
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor='#151b24')
    ax = fig.add_axes([0, 0.02, 1, 0.9], projection='3d', facecolor='#151b24', computed_zorder=False)
    add(ax, RAIL, (0.66, 0.69, 0.73), 1); add(ax, SLOT_TOP, (0.25, 0.27, 0.3), 2)
    add(ax, BRACKET, (0.2, 0.24, 0.3), 3, off=(0, 0, br_dz))
    if show_sw:
        off = (0, sw_dy, 0)
        for t in TERMS:
            add(ax, t, (0.85, 0.72, 0.35), 4, off=off)
        add(ax, BODY, (0.08, 0.08, 0.09), 5, off=off); add(ax, STRIPE, (0.75, 0.1, 0.1), 6, off=off)
        p0, p1 = lever_pts(theta)
        ax.add_collection3d(Line3DCollection([[p0 + off, p1 + off]], colors=['#e8ecf1'], linewidths=3.5, zorder=7))
        led = (0.2, 1.0, 0.35) if on else (0.25, 0.3, 0.27)
        ax.scatter([-4.0], [SW_Y0 + 10.4 + sw_dy], [SW_Z0 + 22], s=110, color=[led], zorder=8, depthshade=False)
    if phi is not None:
        add(ax, POST, (0.5, 0.53, 0.58), 2); add(ax, HUB, (0.55, 0.58, 0.63), 8); add(ax, arm_box(phi), (0.85, 0.55, 0.15), 9)
    ax.set_xlim(-28, 72); ax.set_ylim(-50, 50); ax.set_zlim(-12, 88)
    ax.set_box_aspect((100, 100, 100), zoom=1.55); ax.view_init(elev, azim); ax.set_axis_off()
    fig.text(0.03, 0.94, 'MÔ PHỎNG minh hoạ – Giá công tắc hành trình V-153 trên thanh nhôm 2020 – bản 2 (hạ thấp, chân thả vào rãnh)',
             color='#e6ebf2', fontsize=15, family='DejaVu Sans')
    col = '#3ddc84' if on else '#ffb066'
    fig.text(0.03, 0.04, caption, color=col, fontsize=16, family='DejaVu Sans', weight='bold')
    fig.savefig(path, facecolor=fig.get_facecolor()); plt.close(fig)


def ease(t):
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(t, 0, 1))


def main():
    tmp = tempfile.mkdtemp(prefix='ct_vid_'); n = [0]

    def f(**kw):
        frame(os.path.join(tmp, f'{n[0]:04d}.png'), **kw); n[0] += 1

    az, el = 35, 16                                    # camera phia truoc cong tac (+Y), lech phai
    # 1) lap rap
    for i in range(36):
        f(azim=az, elev=el, br_dz=60 * (1 - ease(i / 35)), show_sw=False, caption='1. Đặt giá lên thanh 2020 – gờ khớp rãnh, 2 vít M5 + đai ốc T ở phía sau')
    for i in range(36):
        f(azim=az, elev=el, sw_dy=45 * (1 - ease(i / 35)), caption='2. Bắt công tắc vào mặt trước bằng 2 vít M3 – chân cắm thả xuống lòng rãnh')
    # 2) xoay quanh
    for i in range(72):
        f(azim=az + 360 * i / 72, elev=el + 8 * np.sin(2 * np.pi * i / 72), caption='3. Cụm đã lắp')
    # 3) tac dong: canh tay quay tu 140 do -> 180 do (dau tay toi can gat), roi quay ve
    tip_x = lambda ph: ARM_HUB[0] + ARM_LEN * np.cos(ph)
    contact_x = lambda th: PIVOT[0] + (ARM_Z - PIVOT[2]) * np.tan(th)       # vi tri can gat o do cao canh tay
    seq = [ease(i / 47) for i in range(48)] + [1.0] * 18 + [1 - ease(i / 47) for i in range(48)] + [0.0] * 12
    for s in seq:
        phi = np.radians(140 + 40 * s)
        tx = tip_x(phi)
        th = LEVER_REST
        if tx < contact_x(LEVER_REST):                  # dau tay da day vao can gat
            th = np.arctan((tx - PIVOT[0]) / (ARM_Z - PIVOT[2]))
        on = th < np.radians(2.0)                       # can ep vao than -> cong tac tac dong
        f(azim=az + 10, elev=el, theta=th, phi=phi, on=on,
          caption='4. ĐÃ TÁC ĐỘNG → ESP32 nhận tín hiệu, dừng motor' if on else '4. Khung xoay tới gần – công tắc đang NHẢ')
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(tmp, '%04d.png'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '22', '-movflags', '+faststart', OUT], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print('VIDEO:', OUT, '| %d khung, %.1f s' % (n[0], n[0] / FPS))


if __name__ == '__main__':
    main()
