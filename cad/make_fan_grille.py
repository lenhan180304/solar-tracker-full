# -*- coding: utf-8 -*-
"""Nap che quat tan nhiet (in 3D) trong SolidWorks bang API COM. Luu .SLDPRT + .STL vao Downloads.
Mat truoc (ngoai tu) la mat z = 0. Lo M4 cach nhau 60 mm (vuong). Doi thong so roi chay lai."""
import math, os, sys, time
import pythoncom
import win32com.client as w
from shapely.geometry import Point, box, Polygon
from shapely.affinity import rotate
from shapely.ops import unary_union

# ----------------------------- THONG SO (mm) -----------------------------
PITCH = 50.0                 # khoang cach tam lo M4 (vuong 50 x 50) - quat 60 x 60
PLATE = 70.0                 # tam vuong ngoai
PLATE_R = 7.0                # bo goc
THICK = 4.0                  # do day nap
HOLE_D = 4.3                 # lo M4 (khe nho)
CB_D, CB_DEPTH = 8.5, 2.0    # lo loe chim dau vit (dau vit khong nhu ra ngoai)
OPEN_R = 27.0                # lo thoang gio tron D54 (cat lo tren tu >= D54)
GRILLE_T = 3.0               # day vanh/nan chan (lom vao 1 mm so voi mat sau = dep + khong vuong)
HUB_R = 7.0
RINGS = [(12.0, 14.0), (18.0, 20.0), (24.0, 26.0)]    # (ban kinh trong, ban kinh ngoai)
SPOKE_W = 2.4                # nan toa tam: 3 thanh dai xuyen tam = 6 nan
HOME = os.path.join(os.path.expanduser("~"), "Downloads")
OUT = os.path.join(HOME, "nap_che_quat_60x60.SLDPRT")
OUT_STL = os.path.join(HOME, "nap_che_quat_60x60.STL")
M = 1e-3
NOARG = w.VARIANT(pythoncom.VT_DISPATCH, None)

PTS = [(sx * PITCH / 2, sy * PITCH / 2) for sx in (1, -1) for sy in (1, -1)]


def spokes_poly():
    base = box(-(OPEN_R + 1), -SPOKE_W / 2, OPEN_R + 1, SPOKE_W / 2)
    return unary_union([rotate(base, a, origin=(0, 0)) for a in (0, 60, 120)])


def expected_volume():
    rr = box(-PLATE / 2 + PLATE_R, -PLATE / 2 + PLATE_R, PLATE / 2 - PLATE_R, PLATE / 2 - PLATE_R).buffer(PLATE_R, quad_segs=64)
    holes = unary_union([Point(p).buffer(HOLE_D / 2, quad_segs=64) for p in PTS])
    cbs = unary_union([Point(p).buffer(CB_D / 2, quad_segs=64) for p in PTS])
    opening = Point(0, 0).buffer(OPEN_R, quad_segs=128)
    plate = rr.difference(holes).difference(opening)
    rings = unary_union([Point(0, 0).buffer(HUB_R, quad_segs=128)] +
                        [Point(0, 0).buffer(ro, quad_segs=128).difference(Point(0, 0).buffer(ri, quad_segs=128)) for ri, ro in RINGS])
    grille = unary_union([rings, spokes_poly()]).intersection(opening)
    cb_area = cbs.difference(holes).area
    return plate.area * THICK - cb_area * CB_DEPTH + grille.area * GRILLE_T


def start_solidworks():
    rot = pythoncom.GetRunningObjectTable(); ctx = pythoncom.CreateBindCtx(0)
    for mk in rot.EnumRunning():
        if mk.GetDisplayName(ctx, None).startswith("SolidWorks_PID"):
            return w.Dispatch(rot.GetObject(mk).QueryInterface(pythoncom.IID_IDispatch))
    print("Dang khoi dong SolidWorks (co the mat 1-2 phut)...")
    sw = w.Dispatch("SldWorks.Application")
    sw.Visible = True
    for _ in range(120):
        try:
            if sw.GetUserPreferenceStringValue(8):
                return sw
        except Exception:
            pass
        time.sleep(2)
    return sw


def circle(sm, x, y, r):
    sm.CreateCircleByRadius(x * M, y * M, 0, r * M)


def rounded_rect(sm, W, H, R):
    a, b = W / 2.0, H / 2.0
    x0, x1, y0, y1 = -a, a, -b, b
    L = lambda p, q: sm.CreateLine(p[0] * M, p[1] * M, 0, q[0] * M, q[1] * M, 0)
    A = lambda c, s, e: sm.CreateArc(c[0] * M, c[1] * M, 0, s[0] * M, s[1] * M, 0, e[0] * M, e[1] * M, 0, 1)
    L((x1, y0 + R), (x1, y1 - R)); L((x1 - R, y1), (x0 + R, y1))
    L((x0, y1 - R), (x0, y0 + R)); L((x0 + R, y0), (x1 - R, y0))
    A((x1 - R, y1 - R), (x1, y1 - R), (x1 - R, y1))
    A((x0 + R, y1 - R), (x0 + R, y1), (x0, y1 - R))
    A((x0 + R, y0 + R), (x0, y0 + R), (x0 + R, y0))
    A((x1 - R, y0 + R), (x1 - R, y0), (x1, y0 + R))


def polygon(sm, poly):
    pts = list(poly.exterior.coords)
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        sm.CreateLine(x0 * M, y0 * M, 0, x1 * M, y1 * M, 0)


class Builder:
    def __init__(self, doc):
        self.doc = doc; self.n = 0

    def sketch(self, draw):
        d = self.doc
        d.ClearSelection2(True)
        if not d.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, NOARG, 0):
            sys.exit("Khong chon duoc Front Plane")
        sm = d.SketchManager
        sm.InsertSketch(True); sm.AddToDB = True
        draw(sm)
        sm.AddToDB = False; sm.InsertSketch(True)
        self.n += 1
        d.ClearSelection2(True)
        if not d.Extension.SelectByID2("Sketch%d" % self.n, "SKETCH", 0, 0, 0, False, 0, NOARG, 0):
            sys.exit("Khong chon duoc Sketch%d" % self.n)

    def boss(self, depth, name, start=0.0):
        f = self.doc.FeatureManager.FeatureExtrusion3(
            True, False, False, 0, 0, depth * M, 0.0, False, False, False, False, 0.0, 0.0,
            False, False, False, False, True, True, True, (3 if start else 0), start * M, False)
        if f is None: sys.exit("Dun that bai: " + name)
        f.Name = name; return f

    def cut(self, depth, name):
        f = self.doc.FeatureManager.FeatureCut4(
            True, False, False, 0, 0, depth * M, 0.0, False, False, False, False, 0.0, 0.0,
            False, False, False, False, False, True, True, True, True, False, 0, 0.0, False, False)
        if f is None: sys.exit("Cat that bai: " + name)
        f.Name = name; return f


def main():
    sw = start_solidworks()
    global SW_TITLE
    SW_TITLE = None
    tmpl = sw.GetUserPreferenceStringValue(8)
    if not tmpl or not os.path.exists(tmpl):
        sys.exit("Khong tim thay mau Part mac dinh: %r" % tmpl)
    doc = sw.NewDocument(tmpl, 0, 0, 0)
    if doc is None: sys.exit("Khong tao duoc Part moi")
    title = doc.GetTitle; print("Da tao:", title)
    b0 = None
    b = Builder(doc)

    # 1) lop mat truoc (z 0..CB_DEPTH): lo loe D8.5 cho dau vit + lo thoang gio
    def s1(sm):
        rounded_rect(sm, PLATE, PLATE, PLATE_R)
        for p in PTS: circle(sm, p[0], p[1], CB_D / 2)
        circle(sm, 0, 0, OPEN_R)
    b.sketch(s1); b.boss(CB_DEPTH, "LopTruoc_LoeDauVit")

    # 2) lop sau (z CB_DEPTH..THICK): lo M4 khe nho D4.3 (xuat phat cach mat truoc CB_DEPTH)
    def s2(sm):
        rounded_rect(sm, PLATE, PLATE, PLATE_R)
        for p in PTS: circle(sm, p[0], p[1], HOLE_D / 2)
        circle(sm, 0, 0, OPEN_R)
    b.sketch(s2); b.boss(THICK - CB_DEPTH, "LopSau_LoM4", start=CB_DEPTH)

    # 3) than tam + tung vanh dong tam (moi vanh 1 feature, day 3 mm, phang mat truoc)
    b.sketch(lambda sm: circle(sm, 0, 0, HUB_R)); b.boss(GRILLE_T, "ThanTam")
    for k, (ri, ro) in enumerate(RINGS):
        b.sketch(lambda sm, ri=ri, ro=ro: (circle(sm, 0, 0, ro), circle(sm, 0, 0, ri))); b.boss(GRILLE_T, "Vanh%d" % (k + 1))

    # 4) nan toa tam
    sp = spokes_poly().intersection(Point(0, 0).buffer(OPEN_R + 1, quad_segs=8))
    # tru phan dai thua vao hub/vanh da co: nan la 1 da giac sao dai tu tam toi R+1 (dun chong len tam nen la hop nhat)
    b.sketch(lambda sm: polygon(sm, Polygon(sp.exterior.coords))); b.boss(GRILLE_T, "NanToaTam")

    doc.ForceRebuild3(False); doc.ViewZoomtofit2

    # ----------------------------- KIEM CHUNG -----------------------------
    body = doc.GetBodies2(0, False)[0]
    box_ = body.GetBodyBox()
    dims = [abs(box_[3] - box_[0]) / M, abs(box_[4] - box_[1]) / M, abs(box_[5] - box_[2]) / M]
    vol = doc.Extension.CreateMassProperty.Volume / (M ** 3)
    want = expected_volume()
    nb = len(doc.GetBodies2(0, False))
    print("Hop bao (mm): %.2f x %.2f x %.2f (mong doi %.1f x %.1f x %.1f) | so khoi: %d" % (dims[0], dims[1], dims[2], PLATE, PLATE, THICK, nb))
    print("The tich: %.1f mm3 (mong doi %.1f, lech %.2f%%)" % (vol, want, 100 * abs(vol - want) / want))
    good = (abs(dims[0] - PLATE) < 0.05 and abs(dims[1] - PLATE) < 0.05 and abs(dims[2] - THICK) < 0.05
            and abs(vol - want) / want < 0.01 and nb == 1)
    if not good:
        sys.exit("KIEM CHUNG KHONG DAT - khong luu file (tai lieu '%s' van mo de kiem tra)." % title)
    rc = doc.SaveAs3(OUT, 0, 1)
    print("Luu SLDPRT:", OUT, "ma", rc)
    rc2 = doc.SaveAs3(OUT_STL, 0, 1 + 2)       # 2 = xuat ban sao STL
    print("Xuat STL:", OUT_STL, "ma", rc2, os.path.exists(OUT_STL))
    print("KET QUA: DAT")


if __name__ == "__main__":
    main()
