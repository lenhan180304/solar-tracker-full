# -*- coding: utf-8 -*-
"""Xuat vien_man_hinh_v3.SLDPRT ra STL de in 3D, roi kiem tra kich thuoc trong file STL."""
import os, struct, sys
import pythoncom
import win32com.client as w

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "vien_man_hinh_v3.SLDPRT")
OUT = os.path.join(HERE, "vien_man_hinh_v3.stl")

doc = None
rot = pythoncom.GetRunningObjectTable(); ctx = pythoncom.CreateBindCtx(0)
for mk in rot.EnumRunning():
    if mk.GetDisplayName(ctx, None).startswith("SolidWorks_PID"):
        sw = w.Dispatch(rot.GetObject(mk).QueryInterface(pythoncom.IID_IDispatch))
        d = sw.GetOpenDocumentByName(SRC)
        if d is not None:
            doc = d; break
if doc is None:
    sys.exit("Khong tim thay vien_man_hinh_v3.SLDPRT dang mo trong SolidWorks.")
rc = doc.SaveAs3(OUT, 0, 1 + 2)       # 1 = silent, 2 = xuat ban sao (khong doi ten tai lieu dang mo)
print("SaveAs3 ma tra ve", rc, "| file:", os.path.exists(OUT))

data = open(OUT, "rb").read()
if data[:5] == b"solid" and b"facet" in data[:300]:
    import re
    v = [tuple(map(float, m)) for m in re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)]
    kind = "ASCII"
else:
    n = struct.unpack("<I", data[80:84])[0]; v = []
    for i in range(n):
        o = 84 + i * 50
        f = struct.unpack("<12f", data[o:o + 48]); v += [f[3:6], f[6:9], f[9:12]]
    kind = "nhi phan"
xs, ys, zs = zip(*v)
ext = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
print("STL %s, %d tam giac, hop bao: %.3f x %.3f x %.3f" % (kind, len(v) // 3, *ext))
