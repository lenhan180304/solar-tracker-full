"""
Script tu dong ve mo hinh 3D tren SolidWorks:
1. Nhom_Dinh_Hinh_20x20.sldprt (dai 300mm)
2. Nhom_Dinh_Hinh_2040.sldprt (dai 400mm)
3. Khop_Noi_V_Nhom_Dinh_Hinh.sldprt (ke goc vuong chu V 90 do 20x20x20mm)
"""

import sys
import os
import time

# Dam bao output khong bi buffer
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(line_buffering=True)

sys.path.insert(0, r"C:\Users\Admin\Downloads\Solidworks-MCP")
from solidworks_mcp.automation import SolidWorksAutomation
import win32com.client
import pythoncom

OUT_DIR_PRIMARY = r"C:\Users\Admin\Downloads\khung3d"
OUT_DIR_WORKSPACE = r"c:\Users\Admin\Downloads\solar_tracker_wifi\solar_dashboard_demo\khung3d"

os.makedirs(OUT_DIR_PRIMARY, exist_ok=True)
os.makedirs(OUT_DIR_WORKSPACE, exist_ok=True)

def draw_polygon(sw, points):
    """Ve duong da giac khep kin tu danh sach toa do (x, y)"""
    for i in range(len(points)):
        p1 = points[i]
        p2 = points[(i + 1) % len(points)]
        sw.draw_line(p1[0], p1[1], p2[0], p2[1])

def create_nhom_2020(sw, length=300.0):
    print(f"\n==========================================")
    print(f"1. TAO NHOM DINH HINH 20x20 (Chieu dai: {length}mm)")
    print(f"==========================================")
    
    r = sw.create_new_part()
    if not r["success"]:
        print("Loi tao part moi:", r)
        return False
    print("-> Da tao file part moi")
    
    # 1. Extrude khoi hop 20x20mm
    sw.create_sketch("Front")
    sw.draw_rectangle(-10.0, -10.0, 10.0, 10.0)
    r = sw.extrude_sketch(length)
    print(f"-> Extrude khoi 20x20x{length}mm: {r.get('message')}")
    
    # 2. Cat lo tam phi 5mm (cho ren M5)
    sw.create_sketch("Front")
    sw.draw_circle(0.0, 0.0, 2.5)
    r = sw.cut_extrude(through_all=True)
    print(f"-> Cat lo tam phi 5mm: {r.get('message')}")
    
    # 3. Cat 4 ranh T-Slot (Slot 6mm standard)
    slots = [
        ("Tren (Top)", [(-3.0, 10.5), (-3.0, 8.5), (-5.5, 8.5), (-5.5, 5.8), (5.5, 5.8), (5.5, 8.5), (3.0, 8.5), (3.0, 10.5)]),
        ("Duoi (Bottom)", [(-3.0, -10.5), (-3.0, -8.5), (-5.5, -8.5), (-5.5, -5.8), (5.5, -5.8), (5.5, -8.5), (3.0, -8.5), (3.0, -10.5)]),
        ("Phai (Right)", [(10.5, -3.0), (8.5, -3.0), (8.5, -5.5), (5.8, -5.5), (5.8, 5.5), (8.5, 5.5), (8.5, 3.0), (10.5, 3.0)]),
        ("Trai (Left)", [(-10.5, -3.0), (-8.5, -3.0), (-8.5, -5.5), (-5.8, -5.5), (-5.8, 5.5), (-8.5, 5.5), (-8.5, 3.0), (-10.5, 3.0)])
    ]
    
    for name, pts in slots:
        sw.create_sketch("Front")
        draw_polygon(sw, pts)
        r = sw.cut_extrude(through_all=True)
        print(f"-> Cat ranh T {name}: {r.get('message')}")
    
    # Chinh goc nhin Isometric & Zoom to fit
    try:
        doc = sw.app.ActiveDoc
        doc.ShowNamedView2("*Isometric", 7)
        doc.ViewZoomtofit2()
    except:
        pass
    
    # Luu file
    p1 = os.path.join(OUT_DIR_PRIMARY, "Nhom_Dinh_Hinh_20x20.sldprt")
    p2 = os.path.join(OUT_DIR_WORKSPACE, "Nhom_Dinh_Hinh_20x20.sldprt")
    sw.save_document(p1)
    sw.save_document(p2)
    print(f"-> DA LUU THANH CONG:\n   {p1}\n   {p2}")
    return True

def create_nhom_2040(sw, length=400.0):
    print(f"\n==========================================")
    print(f"2. TAO NHOM DINH HINH 20x40 (Chieu dai: {length}mm)")
    print(f"==========================================")
    
    r = sw.create_new_part()
    if not r["success"]:
        print("Loi tao part moi:", r)
        return False
    print("-> Da tao file part moi")
    
    # 1. Extrude khoi hop 20x40mm (rong 20, cao 40)
    sw.create_sketch("Front")
    sw.draw_rectangle(-10.0, -20.0, 10.0, 20.0)
    r = sw.extrude_sketch(length)
    print(f"-> Extrude khoi 20x40x{length}mm: {r.get('message')}")
    
    # 2. Cat 2 lo tam phi 5mm tai Y = +10 va Y = -10
    sw.create_sketch("Front")
    sw.draw_circle(0.0, 10.0, 2.5)
    r1 = sw.cut_extrude(through_all=True)
    sw.create_sketch("Front")
    sw.draw_circle(0.0, -10.0, 2.5)
    r2 = sw.cut_extrude(through_all=True)
    print(f"-> Cat 2 lo tam phi 5mm: {r1.get('message')}, {r2.get('message')}")
    
    # 3. Cat 6 ranh T-Slot (Slot 6mm)
    slots = [
        ("Dinh Tren (Top)", [(-3.0, 20.5), (-3.0, 18.5), (-5.5, 18.5), (-5.5, 15.8), (5.5, 15.8), (5.5, 18.5), (3.0, 18.5), (3.0, 20.5)]),
        ("Day Duoi (Bottom)", [(-3.0, -20.5), (-3.0, -18.5), (-5.5, -18.5), (-5.5, -15.8), (5.5, -15.8), (5.5, -18.5), (3.0, -18.5), (3.0, -20.5)]),
        ("Phai Tren (Right-Top)", [(10.5, 7.0), (8.5, 7.0), (8.5, 4.5), (5.8, 4.5), (5.8, 15.5), (8.5, 15.5), (8.5, 13.0), (10.5, 13.0)]),
        ("Phai Duoi (Right-Bottom)", [(10.5, -13.0), (8.5, -13.0), (8.5, -15.5), (5.8, -15.5), (5.8, -4.5), (8.5, -4.5), (8.5, -7.0), (10.5, -7.0)]),
        ("Trai Tren (Left-Top)", [(-10.5, 7.0), (-8.5, 7.0), (-8.5, 4.5), (-5.8, 4.5), (-5.8, 15.5), (-8.5, 15.5), (-8.5, 13.0), (-10.5, 13.0)]),
        ("Trai Duoi (Left-Bottom)", [(-10.5, -13.0), (-8.5, -13.0), (-8.5, -15.5), (-5.8, -15.5), (-5.8, -4.5), (-8.5, -4.5), (-8.5, -7.0), (-10.5, -7.0)])
    ]
    
    for name, pts in slots:
        sw.create_sketch("Front")
        draw_polygon(sw, pts)
        r = sw.cut_extrude(through_all=True)
        print(f"-> Cat ranh T {name}: {r.get('message')}")
    
    # Chinh goc nhin Isometric & Zoom to fit
    try:
        doc = sw.app.ActiveDoc
        doc.ShowNamedView2("*Isometric", 7)
        doc.ViewZoomtofit2()
    except:
        pass
    
    # Luu file
    p1 = os.path.join(OUT_DIR_PRIMARY, "Nhom_Dinh_Hinh_2040.sldprt")
    p2 = os.path.join(OUT_DIR_WORKSPACE, "Nhom_Dinh_Hinh_2040.sldprt")
    sw.save_document(p1)
    sw.save_document(p2)
    print(f"-> DA LUU THANH CONG:\n   {p1}\n   {p2}")
    return True

def create_khop_noi_v(sw):
    print(f"\n==========================================")
    print(f"3. TAO KHOP NOI V NHOM DINH HINH (Ke goc vuong 90 do)")
    print(f"==========================================")
    
    r = sw.create_new_part()
    if not r["success"]:
        print("Loi tao part moi:", r)
        return False
    print("-> Da tao file part moi")
    
    # 1. Sketch profile chu V tren Front plane:
    # Chan ngang 20mm, chan dung 20mm, day 4mm, gan tang cung vat cheo 45 do
    sw.create_sketch("Front")
    draw_polygon(sw, [
        (0.0, 0.0),
        (20.0, 0.0),
        (20.0, 4.0),
        (4.0, 20.0),
        (0.0, 20.0)
    ])
    # Extrude MidPlane 20mm (doi xung hai ben mat Front de de dang dinh vi lo)
    r = sw.extrude_sketch(20.0, both_directions=True)
    print(f"-> Extrude khoi ke goc V 20x20x20mm: {r.get('message')}")
    
    # 2. Cat lo bat oc M5 chan ngang (Top plane: X=10, Z=0)
    sw.create_sketch("Top")
    sw.draw_circle(10.0, 0.0, 2.65)  # R=2.65mm (phi 5.3mm cho oc M5)
    r = sw.cut_extrude(through_all=True, both_directions=True)
    print(f"-> Khoet lo oc M5 chan ngang: {r.get('message')}")
    
    # 3. Cat lo bat oc M5 chan dung (Right plane: Z=0, Y=10)
    sw.create_sketch("Right")
    sw.draw_circle(0.0, 10.0, 2.65)  # R=2.65mm (phi 5.3mm cho oc M5)
    r = sw.cut_extrude(through_all=True, both_directions=True)
    print(f"-> Khoet lo oc M5 chan dung: {r.get('message')}")
    
    # Chinh goc nhin Isometric & Zoom to fit
    try:
        doc = sw.app.ActiveDoc
        doc.ShowNamedView2("*Isometric", 7)
        doc.ViewZoomtofit2()
    except:
        pass
    
    # Luu file
    p1 = os.path.join(OUT_DIR_PRIMARY, "Khop_Noi_V_Nhom_Dinh_Hinh.sldprt")
    p2 = os.path.join(OUT_DIR_WORKSPACE, "Khop_Noi_V_Nhom_Dinh_Hinh.sldprt")
    sw.save_document(p1)
    sw.save_document(p2)
    print(f"-> DA LUU THANH CONG:\n   {p1}\n   {p2}")
    return True

def main():
    print("=" * 60)
    print("BAT DAU TAO CAC MO HINH 3D KHUNG NHOM VA KHOP NOI V...")
    print("=" * 60)
    
    sw = SolidWorksAutomation()
    r = sw.connect()
    if not r["success"]:
        print("Khong the ket noi SolidWorks:", r)
        return
    print(f"Ket noi SolidWorks thanh cong (Version: {r['data'].get('version')})")
    
    t0 = time.time()
    # 1. Nhom dinh hinh 20x20
    create_nhom_2020(sw, length=300.0)
    
    # 2. Nhom dinh hinh 2040
    create_nhom_2040(sw, length=400.0)
    
    # 3. Khop noi V
    create_khop_noi_v(sw)
    
    print("\n" + "=" * 60)
    print(f"DA HOAN TAT TAT CA TRONG {time.time() - t0:.1f} GIAY!")
    print(f"Thu muc 1: {OUT_DIR_PRIMARY}")
    print(f"Thu muc 2: {OUT_DIR_WORKSPACE}")
    print("=" * 60)

if __name__ == "__main__":
    main()
