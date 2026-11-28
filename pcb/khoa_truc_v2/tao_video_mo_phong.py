"""Video MO PHONG (minh hoa) qua trinh in khoa truc v2 o tu the nam: chi tiet moc dan tung lop,
cot support duoi cac cho nho ra, lop dang in to mau cam, cuoi video xoay quanh va go support.
KHONG phai duong chay dau phun that tu G-code. Chay: python tao_video_mo_phong.py -> mo_phong_in.mp4
"""
import os
import shutil
import subprocess
import tempfile
import numpy as np
import manifold3d as mf
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection
import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, 'khoa_truc_8mm_2040_v2_nam_in.stl')
OUT = os.path.join(HERE, 'mo_phong_in.mp4')
FPS, N_BUILD, N_SPIN, N_REMOVE = 24, 150, 72, 30
LIGHT = np.array([0.35, -0.55, 0.75]); LIGHT /= np.linalg.norm(LIGHT)

tm = trimesh.load(STL)
H = float(tm.bounds[1, 2])
M = mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def supports():
    """Cot support thang dung duoi cac mat nho ra (mat huong xuong, khong cham ban)."""
    over = (tm.face_normals[:, 2] < -0.6) & (tm.triangles_center[:, 2] > 0.6)
    tri = tm.triangles[over]
    cols = []
    for x in np.arange(tm.bounds[0, 0] + 1.5, tm.bounds[1, 0], 3.0):
        for y in np.arange(tm.bounds[0, 1] + 1.5, tm.bounds[1, 1], 3.0):
            a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
            v0, v1 = c[:, :2] - a[:, :2], b[:, :2] - a[:, :2]
            v2 = np.array([x, y]) - a[:, :2]
            d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
            d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
            den = d00 * d11 - d01 * d01 + 1e-12
            u, v = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
            inside = (u >= 0) & (v >= 0) & (u + v <= 1)
            if not inside.any():
                continue
            z = (a[:, 2] + u * (c[:, 2] - a[:, 2]) + v * (b[:, 2] - a[:, 2]))[inside].min()
            if z > 1.0:
                cols.append((x, y, z - 0.25))
    return cols


SUP = supports()


def clipped(h):
    if h >= H:
        return tm
    box = mf.Manifold.cube([400, 400, h]).translate([-200, -200, 0])
    m = (M ^ box).to_mesh()
    return trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)


def layer_poly(h):
    cs = M.slice(min(h, H - 0.01))
    return [np.asarray(p) for p in cs.to_polygons()]


def draw(ax, mesh, h, sup_alpha, hot=True, nozzle_t=None):
    if len(mesh.faces):
        sh = np.clip(mesh.face_normals @ LIGHT, 0, 1) * 0.7 + 0.3
        col = np.c_[sh * 0.22, sh * 0.27, sh * 0.34, np.ones_like(sh)]
        ax.add_collection3d(Poly3DCollection(mesh.triangles, facecolors=col, edgecolor='none', zorder=3))
    if sup_alpha > 0:
        segs = [[(x, y, 0), (x, y, min(z, h))] for x, y, z in SUP]
        ax.add_collection3d(Line3DCollection(segs, colors=[(0.95, 0.75, 0.3, sup_alpha)], linewidths=1.2, zorder=2))
    if hot and h < H:
        polys = layer_poly(h)
        for p in polys:
            q = np.c_[np.vstack([p, p[:1]]), np.full(len(p) + 1, h)]
            ax.plot(q[:, 0], q[:, 1], q[:, 2], color='#ff7a1a', lw=1.8, zorder=4)
        if polys and nozzle_t is not None:
            p = max(polys, key=len)
            x, y = p[int(nozzle_t * len(p)) % len(p)]
            ax.plot([x, x], [y, y], [h + 0.3, h + 9], color='#c9ced6', lw=5, solid_capstyle='round', zorder=5)
            ax.scatter([x], [y], [h + 0.3], color='#ff7a1a', s=18, zorder=6)


def frame(path, h, az, sup_alpha=1.0, hot=True, nozzle_t=None, caption=''):
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor='#151b24')
    ax = fig.add_axes([0, 0.03, 1, 0.9], projection='3d', facecolor='#151b24', computed_zorder=False)
    # ban in ve TRUOC (zorder thap) -> khong che chi tiet
    ax.add_collection3d(Poly3DCollection([[(-46, -46, 0), (46, -46, 0), (46, 46, 0), (-46, 46, 0)]],
                                         facecolors=[(0.30, 0.33, 0.38, 1)], edgecolor='none', zorder=0))
    g = [[(v, -46, 0.01), (v, 46, 0.01)] for v in range(-45, 46, 10)] + [[(-46, v, 0.01), (46, v, 0.01)] for v in range(-45, 46, 10)]
    ax.add_collection3d(Line3DCollection(g, colors=[(0.45, 0.49, 0.55, 1)], linewidths=0.6, zorder=1))
    draw(ax, clipped(h), h, sup_alpha, hot, nozzle_t)
    ax.set_xlim(-38, 38); ax.set_ylim(-38, 38); ax.set_zlim(0, 42)
    ax.set_box_aspect((76, 76, 42)); ax.view_init(24, az); ax.set_axis_off()
    fig.text(0.03, 0.94, 'MÔ PHỎNG minh hoạ – Khoá trục 8 mm v2 · in nằm · PETG · đầu 0,4 · in đặc 100 % · support cây',
             color='#e6ebf2', fontsize=14, family='DejaVu Sans')
    fig.text(0.03, 0.04, caption, color='#ffb066', fontsize=15, family='DejaVu Sans', weight='bold')
    fig.savefig(path, facecolor=fig.get_facecolor()); plt.close(fig)


def main():
    tmp = tempfile.mkdtemp(prefix='khoa_truc_vid_')
    n = 0
    total_layers = int(round(H / 0.2))
    for i in range(1, N_BUILD + 1):
        h = H * i / N_BUILD
        layer = min(total_layers, int(round(h / 0.2)))
        frame(os.path.join(tmp, f'{n:04d}.png'), h, -60 + 25 * i / N_BUILD, nozzle_t=(i * 0.37) % 1,
              caption=f'Lớp {layer}/{total_layers} · z = {h:4.1f} mm · {100 * i / N_BUILD:3.0f} %')
        n += 1
    for i in range(N_SPIN):
        frame(os.path.join(tmp, f'{n:04d}.png'), H, -35 + 360 * i / N_SPIN, hot=False,
              caption='In xong – xoay xem chi tiết cùng support')
        n += 1
    for i in range(N_REMOVE):
        frame(os.path.join(tmp, f'{n:04d}.png'), H, -35, sup_alpha=max(0, 1 - i / (N_REMOVE * 0.6)), hot=False,
              caption='Gỡ support → doa lại lỗ trục Ø8 bằng mũi khoan 8 mm')
        n += 1
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(tmp, '%04d.png'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '22', '-movflags', '+faststart', OUT], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print('VIDEO:', OUT, '| %d khung, %.1f s | %d cot support' % (n, n / FPS, len(SUP)))


if __name__ == '__main__':
    main()
