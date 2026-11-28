# -*- coding: utf-8 -*-
"""Ve ban ve kich thuoc cua vien man hinh (SVG -> PNG qua Chrome). Doi so cho khop make_bezel.py."""
import os, subprocess

HOLE_W, HOLE_H = 72.0, 50.0
SIDE, TB = 16.0, 10.0
OUT_W, OUT_H = HOLE_W + 2 * SIDE, HOLE_H + 2 * TB
OUT_R, WIN_R, T = 4.0, 3.0, 3.0

S = 8.0                          # ty le: 1 mm = 8 px
ox, oy = 150, 120                # goc tren-trai cua vien ngoai
W, H = OUT_W * S, OUT_H * S
ix, iy = ox + SIDE * S, oy + TB * S
iw, ih = HOLE_W * S, HOLE_H * S
e = []


def line(x1, y1, x2, y2, c="#0b3d91", w=1.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    e.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{d}/>')


def txt(x, y, s, size=18, anchor="middle", weight="700", fill="#0b3d91", rot=None):
    r = f' transform="rotate({rot} {x} {y})"' if rot else ""
    e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}"{r}>{s}</text>')


def arrow(x1, y1, x2, y2):
    line(x1, y1, x2, y2)
    for (a, b, c, d) in ((x1, y1, x2, y2), (x2, y2, x1, y1)):
        dx, dy = c - a, d - b; n = (dx * dx + dy * dy) ** .5; ux, uy = dx / n, dy / n
        px, py = -uy, ux
        e.append(f'<polygon points="{a},{b} {a + ux * 12 + px * 4},{b + uy * 12 + py * 4} {a + ux * 12 - px * 4},{b + uy * 12 - py * 4}" fill="#0b3d91"/>')


def hdim(x1, x2, y, label, ext_from, off=0):
    line(x1, ext_from, x1, y + 8 * (1 if y > ext_from else -1), "#6b7fa8", 1)
    line(x2, ext_from, x2, y + 8 * (1 if y > ext_from else -1), "#6b7fa8", 1)
    arrow(x1, y, x2, y)
    txt((x1 + x2) / 2, y - 8 if y < ext_from else y + 22, label)


def vdim(y1, y2, x, label, ext_from):
    s = 1 if x > ext_from else -1
    line(ext_from, y1, x + 8 * s, y1, "#6b7fa8", 1)
    line(ext_from, y2, x + 8 * s, y2, "#6b7fa8", 1)
    arrow(x, y1, x, y2)
    txt(x + (-10 if s < 0 else 24), (y1 + y2) / 2, label, rot=-90)


# vien ngoai + cua so
e.append(f'<rect x="{ox}" y="{oy}" width="{W}" height="{H}" rx="{OUT_R * S}" fill="#dfe3ec" stroke="#222" stroke-width="2.5"/>')
e.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="{WIN_R * S}" fill="#ffffff" stroke="#222" stroke-width="2.5"/>')
txt(ix + iw / 2, iy + ih / 2 - 4, "CỬA SỔ (lỗ trong)", 20, fill="#444")
txt(ix + iw / 2, iy + ih / 2 + 22, "72 × 50 mm", 22, fill="#c92a2a")
# kich thuoc ngang (tren)
hdim(ox, ox + W, oy - 60, f"{OUT_W:g} mm (viền ngoài)", oy)
hdim(ox, ix, oy - 24, f"{SIDE:g}", oy)
hdim(ix, ix + iw, oy - 24, f"{HOLE_W:g}", iy)
hdim(ix + iw, ox + W, oy - 24, f"{SIDE:g}", oy)
# kich thuoc doc (trai / phai)
vdim(oy, oy + H, ox - 70, f"{OUT_H:g} mm (viền ngoài)", ox)
vdim(oy, iy, ox - 30, f"{TB:g}", ox)
vdim(iy, iy + ih, ox - 30, f"{HOLE_H:g}", ix)
vdim(iy + ih, oy + H, ox - 30, f"{TB:g}", ox)
# ban kinh bo goc
txt(ox + W + 14, oy + 18, f"R{OUT_R:g} (góc ngoài)", 15, "start", "700", "#444")
txt(ix + iw + 14, iy + 18, f"R{WIN_R:g} (góc cửa sổ)", 15, "start", "700", "#444")
# nhin ben (do day)
sx, sy = ox + W + 190, oy + 20
e.append(f'<rect x="{sx}" y="{sy}" width="{T * S}" height="{H - 40}" fill="#dfe3ec" stroke="#222" stroke-width="2.5"/>')
txt(sx + T * S / 2, sy - 12, "Nhìn ngang", 15, fill="#444")
vdim(sy, sy + H - 40, sx + T * S + 44, "", sx + T * S)
txt(sx + T * S / 2, sy + H - 40 + 28, f"dày {T:g} mm", 18)
# bang tom tat
tx, ty = ox, oy + H + 70
rows = [("Viền ngoài", f"{OUT_W:g} × {OUT_H:g} mm, dày {T:g} mm, góc bo R{OUT_R:g}"),
        ("Cửa sổ", f"{HOLE_W:g} × {HOLE_H:g} mm, đặt chính giữa, góc bo R{WIN_R:g}"),
        ("Dải viền trái = phải", f"{SIDE:g} mm"),
        ("Dải viền trên = dưới", f"{TB:g} mm"),
        ("Lắp đặt", "dán keo mặt sau, không lỗ vít")]
for i, (a, b) in enumerate(rows):
    txt(tx, ty + i * 30, a + ":", 18, "start", "700", "#222"); txt(tx + 230, ty + i * 30, b, 18, "start", "400", "#222")
Wc, Hc = 1280, int(ty + 5 * 30 + 20)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wc} {Hc}" width="{Wc}" height="{Hc}" font-family="Segoe UI, Arial">'
       f'<rect width="{Wc}" height="{Hc}" fill="#fff"/>' + "".join(e) + "</svg>")
here = os.path.dirname(os.path.abspath(__file__))
html = os.path.join(here, "kich_thuoc.html")
open(html, "w", encoding="utf-8").write(f'<!doctype html><meta charset="utf-8"><body style="margin:0">{svg}</body>')
png = os.path.join(here, "kich_thuoc.png")
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                f"--window-size={Wc},{Hc}", f"--screenshot={png}", "file:///" + html.replace("\\", "/")], capture_output=True)
print("ok", png)
