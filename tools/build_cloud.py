# -*- coding: utf-8 -*-
"""
Build giao diện CLOUD (bản thiết kế riêng) – gọi từ tools/build_web.py.

  cloud/public/index.html = <head> mới + web/cloud/app.html (bố cục mới) + <script> GỐC lấy nguyên từ web/index.html
  cloud/public/app.css    = web/cloud/app.css (design system)
  cloud/public/cloud-fx.js= web/cloud/cloud-fx.js (số liệu chạy êm)

JS dùng chung KHÔNG bị sửa logic (chỉ đổi vài chuỗi chữ HOA hiển thị). Trước khi ghi, kiểm tra
mọi id và mọi lệnh gắn nút của giao diện gốc đều có trong bố cục mới -> thiếu là dừng build.
"""
import os
import re
import shutil
from collections import Counter


def build(html, root, out_cloud):
    cdir = os.path.join(root, "web", "cloud")
    rd = lambda n: open(os.path.join(cdir, n), encoding="utf-8").read()
    body_old = html[html.index("<body"):html.index("<script>")]
    js = html[html.index("<script>"):html.rindex("</script>") + len("</script>")]
    body = rd("app.html")

    # ---- kiểm tra tương thích với JS gốc ----
    old_ids = set(re.findall(r'id="([^"]+)"', body_old))
    new_ids = Counter(re.findall(r'id="([^"]+)"', body))
    missing = sorted(old_ids - set(new_ids))
    dups = sorted(k for k, v in new_ids.items() if v > 1)
    h_old = set(re.findall(r'on(?:click|submit)="([^"]+)"', body_old))
    h_new = set(re.findall(r'on(?:click|submit)="([^"]+)"', body))
    lost = sorted(h_old - h_new)
    if missing or dups or lost:
        raise SystemExit("[BUILD CLOUD] THIẾU/TRÙNG: id thiếu=%s id trùng=%s lệnh thiếu=%s" % (missing, dups, lost))

    # chữ HOA gõ cứng trong JS -> chữ thường đầu câu (chỉ hiển thị, không đổi logic)
    for old, new in [
        ("'CÔNG SUẤT' : ((chartMetric === 'volt') ? 'ĐIỆN ÁP' : 'DÒNG ĐIỆN')", "'Công suất' : ((chartMetric === 'volt') ? 'Điện áp' : 'Dòng điện')"),
        ("'THỜI GIAN THỰC' : ('LỊCH SỬ ' + chartRange.toUpperCase())", "'thời gian thực' : ('lịch sử ' + chartRange)"),
        ("'GIÁM SÁT ' + mName + ' ' + when + ' (' + unit + ')'", "mName + ' ' + when + ' (' + unit + ')'"),
        ("'ĐANG TẠO BÁO CÁO...'", "'Đang tạo báo cáo...'"),
        ("m.content=t==='dark'?'#111827':'#F7F9FC'", "m.content=t==='dark'?'#15181D':'#FFFFFF'"),
        ("'⚠ ĐANG E-STOP (BẤM ĐỂ MỞ)':'DỪNG KHẨN CẤP (E-STOP)'", "'Đang dừng khẩn cấp · bấm để nhả':'Dừng khẩn cấp'"),
        ("toast('✓ ESP32 đã xác nhận: '+c", "toast('ESP32 đã xác nhận: '+c"),
        ("toast('✗ '+c+': '", "toast(c+': '"),
        ("body:JSON.stringify({username:$('lgUser').value,password:$('lgPass').value})", "body:JSON.stringify({username:$('lgUser').value,password:$('lgPass').value,remember:!!($('lgRemember')&&$('lgRemember').checked)})"),
        # Tổng quan (Cloud): tấm pin định mức 20 W
        ("const pct=Math.round(Math.min(100,pp/30*100));", "const pct=Math.round(Math.min(100,pp/20*100));"),
        # Tổng quan (Cloud): biểu đồ nhỏ có trục thời gian + đơn vị W, bật/tắt từng đường (cloud-dash.js)
        ("{pv:true,bat:true,unit:'W',dec:0,defMax:24,tip:false,axis:false,hover:null,H:170,empty:'Đang chờ dữ liệu...'}",
         "{pv:window.miniPV!==false,bat:window.miniBat!==false,unit:'W',dec:0,defMax:24,tip:false,axis:true,tmode:'hms',hover:null,H:260,empty:'Đang chờ dữ liệu...'}"),
        # Thiết bị: nhãn trục đúng theo firmware (M1 = nghiêng, M2 = xoay); bản gốc ghi ngược
        ("setText('drv1D','Trục đứng. '+drvNote); setText('drv2D','Trục ngang. '+drvNote);",
         "setText('drv1D','Motor 1 (trục nghiêng) · suy ra từ chân ENABLE, driver không gửi phản hồi'); setText('drv2D','Motor 2 (trục xoay) · suy ra từ chân ENABLE, driver không gửi phản hồi');"),
        # Báo cáo: xem trước thêm cao nhất / thấp nhất (máy chủ đã trả min/max trong /api/report/voltage/preview)
        ("setText('rptPv',j.pv.n?j.pv.avg.toFixed(2)+' V':'--'); setText('rptBat',j.bat.n?j.bat.avg.toFixed(2)+' V':'--');",
         "setText('rptPv',j.pv.n?j.pv.avg.toFixed(2)+' V':'--'); setText('rptBat',j.bat.n?j.bat.avg.toFixed(2)+' V':'--');"
         "setText('rptPvMax',j.pv.n?j.pv.max.toFixed(2)+' V':'--'); setText('rptPvMin',j.pv.n?j.pv.min.toFixed(2)+' V':'--');"
         "setText('rptBatMax',j.bat.n?j.bat.max.toFixed(2)+' V':'--'); setText('rptBatMin',j.bat.n?j.bat.min.toFixed(2)+' V':'--');"),
    ]:
        if js.count(old) < 1:
            raise SystemExit("[BUILD CLOUD] không tìm thấy chuỗi JS: " + old)
        js = js.replace(old, new)

    head = (
        '<!doctype html>\n<html lang="vi">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
        '<meta name="st-env" content="cloud">\n<meta name="theme-color" content="#FFFFFF">\n'
        '<meta name="color-scheme" content="light dark">\n'
        '<title>Solar Tracker Cloud</title>\n<link rel="stylesheet" href="/app.css">\n</head>\n'
    )
    out = head + body + "\n" + js + '\n<script src="/cloud-fx.js"></script>\n<script src="/cloud-login.js"></script>\n<script src="/cloud-glass.js"></script>\n<script src="/cloud-dash.js"></script>\n<script src="/cloud-pages.js"></script>\n<script src="/tracker3d.js"></script>\n</body>\n</html>\n'
    pub = os.path.dirname(out_cloud)
    os.makedirs(pub, exist_ok=True)
    with open(out_cloud, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    shutil.copyfile(os.path.join(cdir, "app.css"), os.path.join(pub, "app.css"))
    shutil.copyfile(os.path.join(cdir, "cloud-fx.js"), os.path.join(pub, "cloud-fx.js"))
    shutil.copyfile(os.path.join(cdir, "cloud-login.js"), os.path.join(pub, "cloud-login.js"))
    # mô hình 3D trang Tổng quan (đóng gói sẵn từ web/cloud/tracker3d/src, xem README.md trong đó)
    shutil.copyfile(os.path.join(cdir, "tracker3d.js"), os.path.join(pub, "tracker3d.js"))
    os.makedirs(os.path.join(pub, "models"), exist_ok=True)
    for stl in ("khoa_truc_8mm_2040_v2.stl", "gia_ct_v3_de.stl", "gia_ct_v3_khay.stl"):
        shutil.copyfile(os.path.join(cdir, "tracker3d", "models", stl), os.path.join(pub, "models", stl))
    shutil.copyfile(os.path.join(cdir, "cloud-glass.js"), os.path.join(pub, "cloud-glass.js"))
    shutil.copyfile(os.path.join(cdir, "cloud-dash.js"), os.path.join(pub, "cloud-dash.js"))
    shutil.copyfile(os.path.join(cdir, "cloud-pages.js"), os.path.join(pub, "cloud-pages.js"))
    os.makedirs(os.path.join(pub, "img"), exist_ok=True)
    # nền video các trang bên trong (đã xoá chữ "Veo", bỏ tiếng) + ảnh hiện trong lúc tải
    for n in ("bg-night.mp4", "bg-night.jpg"):
        shutil.copyfile(os.path.join(cdir, n), os.path.join(pub, "img", n))
    shutil.copyfile(os.path.join(cdir, "login-bg.jpg"), os.path.join(pub, "img", "login-bg.jpg"))
    shutil.copyfile(os.path.join(cdir, "login-clouds.webp"), os.path.join(pub, "img", "login-clouds.webp"))
    # dọn file của các bản thử trước (3D, lớp phủ CSS cũ)
    for stale in ("cloud-ui.css", "cloud3d.js", "hero3d.js"):
        p = os.path.join(pub, stale)
        if os.path.exists(p):
            os.remove(p)
    vend = os.path.join(pub, "vendor")
    if os.path.isdir(vend):
        shutil.rmtree(vend)
    print("[BUILD CLOUD] %d id khớp JS gốc, %d lệnh; index.html + app.css + cloud-fx.js" % (len(old_ids), len(h_old)))
