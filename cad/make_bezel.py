# -*- coding: utf-8 -*-
"""Dung vien che man hinh TFT (SolidWorks 2022) bang API COM.
Cach dung:  python make_bezel.py            (tu tim phien SolidWorks, tao Part moi, luu .SLDPRT)
Moi kich thuoc o ben duoi tinh bang mm. Doi so roi chay lai de dung lai vien."""
import math, os, sys
import pythoncom
import win32com.client as w

# ----------------------------- THONG SO (mm) -----------------------------
HOLE_W, HOLE_H = 67.0, 50.0        # lo khoet tren tu (tham chieu)
SIDE_BAND, TB_BAND = 16.0, 10.0    # be rong dai vien: 2 ben (trai = phai) rong hon dai tren/duoi
OUT_W, OUT_H, OUT_R = 104.0, HOLE_H + 2 * TB_BAND, 4.0   # vien ngoai giu nguyen 104 x 70 (de khong doi vi tri lo bat vit)
WIN_W, WIN_H, WIN_R = 67.0, 50.0, 3.0     # cua so = dung kich thuoc lo, dat chinh giua
WIN_DX, WIN_DY = 0.0, 0.0          # khong lech: dai trai = dai phai
THICK = 3.0                         # do day
OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vien_man_hinh_v3.SLDPRT")
M = 1e-3                            # API SolidWorks dung met

NOARG = w.VARIANT(pythoncom.VT_DISPATCH, None)


def find_solidworks():
    """Tra ve (ten, doi tuong SldWorks) cua phien SolidWorks dau tien trong Running Object Table."""
    rot = pythoncom.GetRunningObjectTable(); ctx = pythoncom.CreateBindCtx(0)
    found = []
    for mk in rot.EnumRunning():
        n = mk.GetDisplayName(ctx, None)
        if n.startswith("SolidWorks_PID"):
            sw = w.Dispatch(rot.GetObject(mk).QueryInterface(pythoncom.IID_IDispatch))
            found.append((n, sw))
    return found


def rounded_rect(sm, cx, cy, W, H, R):
    a, b = W / 2.0, H / 2.0
    x0, x1, y0, y1 = cx - a, cx + a, cy - b, cy + b
    L = lambda p, q: sm.CreateLine(p[0] * M, p[1] * M, 0, q[0] * M, q[1] * M, 0)
    A = lambda c, s, e: sm.CreateArc(c[0] * M, c[1] * M, 0, s[0] * M, s[1] * M, 0, e[0] * M, e[1] * M, 0, 1)
    L((x1, y0 + R), (x1, y1 - R)); L((x1 - R, y1), (x0 + R, y1))
    L((x0, y1 - R), (x0, y0 + R)); L((x0 + R, y0), (x1 - R, y0))
    A((x1 - R, y1 - R), (x1, y1 - R), (x1 - R, y1))
    A((x0 + R, y1 - R), (x0 + R, y1), (x0, y1 - R))
    A((x0 + R, y0 + R), (x0, y0 + R), (x0 + R, y0))
    A((x1 - R, y0 + R), (x1 - R, y0), (x1, y0 + R))


def main():
    found = find_solidworks()
    if not found:
        sys.exit("Khong thay phien SolidWorks nao dang chay. Hay mo SolidWorks roi chay lai.")
    print("Phien SolidWorks:", [(n, sw.GetDocumentCount) for n, sw in found])
    # uu tien phien dang co tai lieu Part dang mo (neu co), neu khong lay phien dau tien
    name, sw = next(((n, s) for n, s in found if s.GetDocumentCount == 0), found[0])   # uu tien phien chua mo file nao
    existing = sw.ActiveDoc
    if existing is not None:
        print("Co tai lieu dang mo:", existing.GetTitle, "- se tao Part MOI, khong sua tai lieu do.")
    tmpl = sw.GetUserPreferenceStringValue(8)           # swDefaultTemplatePart
    if not tmpl or not os.path.exists(tmpl):
        sys.exit("Khong tim thay mau Part mac dinh cua SolidWorks: %r" % tmpl)
    doc = sw.NewDocument(tmpl, 0, 0, 0)
    if doc is None:
        sys.exit("SolidWorks khong tao duoc Part moi (co the dang co hop thoai mo).")
    title = doc.GetTitle
    print("Da tao:", title)

    ok = doc.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, NOARG, 0)
    if not ok:
        sys.exit("Khong chon duoc 'Front Plane' (ten mat phang khac?).")
    sm = doc.SketchManager
    sm.InsertSketch(True)
    sm.AddToDB = True                                   # khong tu dong bat diem / them rang buoc khi ve
    rounded_rect(sm, 0, 0, OUT_W, OUT_H, OUT_R)
    rounded_rect(sm, WIN_DX, WIN_DY, WIN_W, WIN_H, WIN_R)
    sm.AddToDB = False
    sm.InsertSketch(True)                               # thoat sketch

    doc.ClearSelection2(True)
    if not doc.Extension.SelectByID2("Sketch1", "SKETCH", 0, 0, 0, False, 0, NOARG, 0):
        sys.exit("Khong chon duoc Sketch1 de dun.")
    feat = doc.FeatureManager.FeatureExtrusion3(
        True, False, False, 0, 0, THICK * M, 0.0, False, False, False, False, 0.0, 0.0,
        False, False, False, False, True, True, True, 0, 0.0, False)
    if feat is None:
        sys.exit("Dun that bai (FeatureExtrusion3 tra ve rong).")
    feat.Name = "VienManHinh_3mm"
    doc.ForceRebuild3(False)
    doc.ViewZoomtofit2

    # ----------------------------- KIEM CHUNG -----------------------------
    body = doc.GetBodies2(0, False)[0]
    box = body.GetBodyBox()
    dims = [abs(box[3] - box[0]) / M, abs(box[4] - box[1]) / M, abs(box[5] - box[2]) / M]
    vol_mm3 = doc.Extension.CreateMassProperty.Volume / (M ** 3)
    outer = OUT_W * OUT_H - (4 - math.pi) * OUT_R ** 2
    window = WIN_W * WIN_H - (4 - math.pi) * WIN_R ** 2
    want = (outer - window) * THICK
    print("Hop bao (mm): %.2f x %.2f x %.2f  (mong doi %.1f x %.1f x %.1f)" % (dims[0], dims[1], dims[2], OUT_W, OUT_H, THICK))
    print("The tich: %.1f mm3 (mong doi %.1f, lech %.2f%%)" % (vol_mm3, want, 100 * abs(vol_mm3 - want) / want))
    err = feat.GetErrorCode2 if hasattr(feat, "GetErrorCode2") else 0
    print("Ma loi feature:", err)
    good = (abs(dims[0] - OUT_W) < 0.05 and abs(dims[1] - OUT_H) < 0.05 and abs(dims[2] - THICK) < 0.05
            and abs(vol_mm3 - want) / want < 0.005)
    if not good:
        sys.exit("KIEM CHUNG KHONG DAT - khong luu file.")
    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    rc = doc.SaveAs3(OUT_FILE, 0, 1)
    print("Luu:", OUT_FILE, "ma tra ve", rc)
    try:
        png = OUT_FILE.replace(".SLDPRT", ".png")
        doc.Extension.SaveAs(png, 0, 1, None, 0, 0) if False else doc.SaveAs3(png, 0, 1)
    except Exception as e:
        print("Khong xuat duoc anh PNG:", e)
    sw.CloseDoc(title)
    print("KET QUA: DAT")


if __name__ == "__main__":
    main()
