# -*- coding: utf-8 -*-
"""
Build giao diện web dùng chung cho LOCAL (ESP32) và CLOUD.

  web/index.html  --(gzip)-->  src/web_ui.h            (nhúng firmware, phục vụ tại GET /)
                  --(copy)-->  cloud/public/index.html (st-env = cloud)

Trước khi build, script KIỂM TRA BẢO TOÀN: mọi nút / id / lệnh của giao diện cũ
phải còn tồn tại. Thiếu bất kỳ mục nào -> dừng build (exit 1).

Chạy:  python tools/build_web.py
"""
import gzip
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "web", "index.html")
OUT_H = os.path.join(ROOT, "src", "web_ui.h")
OUT_CLOUD = os.path.join(ROOT, "cloud", "public", "index.html")

# ---- Danh sách bảo toàn lấy từ giao diện cũ (main.cpp, rawliteral) ----
REQUIRED_IDS = [
    # nút
    "btnEstopHeader", "modeBtn", "modeBtnTop", "btnM1L", "btnM1R", "btnM2L", "btnM2R",
    "spdBtn1", "spdBtn2", "spdBtn3", "spdBtn4", "spdBtn5",
    "mpillP", "mpillV", "mpillI", "cpillPV", "cpillBat", "cpillBoth",
    # hiển thị
    "estopAlert", "pvV", "pvI", "pvP", "batV", "pvVbar", "pvIbar", "batVbar", "powerRing",
    "ldrTL", "ldrTR", "ldrBL", "ldrBR", "bTL", "bTR", "bBL", "bBR", "sunCenter",
    "trackStat", "dH", "dV", "avgL", "espStatus", "drvStatus", "pvStatus", "batStatus",
    "solarState", "a1", "a2", "m1", "m2", "speedBadge", "chartTitle", "legPV", "legBat",
    "chart", "ip", "dhtT", "dhtH", "fanStatus", "fanThreshVal", "pvWh", "batSOC",
]
# (chuỗi phải xuất hiện, số lần tối thiểu) – lệnh gắn với nút
REQUIRED_SNIPPETS = [
    ("cmd('estop_toggle')", 1),
    ("toggleAuto()", 2),            # modeBtn + modeBtnTop
    ("cmd('cal_zero')", 2),         # badge LDR + nút Setting
    ("cmd('set_home')", 2),         # badge LDR + nút Setting
    ("cmd('reset_cal')", 1),
    ("cmd('stop')", 2),             # STOP motor 1 + motor 2
    ("cmd('speed_down')", 1),
    ("cmd('speed_up')", 1),
    ("setSpeed(1)", 1), ("setSpeed(2)", 1), ("setSpeed(3)", 1), ("setSpeed(4)", 1), ("setSpeed(5)", 1),
    ("cmd('fan_thresh_down')", 1),
    ("cmd('fan_thresh_up')", 1),
    ("setChartMetric('power')", 1), ("setChartMetric('volt')", 1), ("setChartMetric('curr')", 1),
    ("setChartChannel('pv')", 1), ("setChartChannel('bat')", 1), ("setChartChannel('both')", 1),
    ("bindMotorBtn('btnM1L', 'm1_left', 'm1_left_hold')", 1),
    ("bindMotorBtn('btnM1R', 'm1_right', 'm1_right_hold')", 1),
    ("bindMotorBtn('btnM2L', 'm2_left', 'm2_left_hold')", 1),
    ("bindMotorBtn('btnM2R', 'm2_right', 'm2_right_hold')", 1),
    ("'/cmd?c='", 1),
    ("'/api/data'", 1),
]


def check(html: str) -> list:
    errs = []
    for i in REQUIRED_IDS:
        n = len(re.findall(r'id="%s"' % re.escape(i), html))
        if n != 1:
            errs.append("id=\"%s\" xuất hiện %d lần (cần đúng 1)" % (i, n))
    for s, need in REQUIRED_SNIPPETS:
        n = html.count(s)
        if n < need:
            errs.append("%s: %d lần (cần >= %d)" % (s, n, need))
    if '<meta name="st-env" content="esp32">' not in html:
        errs.append('thiếu <meta name="st-env" content="esp32">')
    return errs


def main():
    with open(SRC, "r", encoding="utf-8") as f:
        html = f.read()

    errs = check(html)
    if errs:
        print("[BUILD WEB] KIỂM TRA BẢO TOÀN THẤT BẠI:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    print("[BUILD WEB] Kiểm tra bảo toàn: OK (%d id, %d lệnh)" % (len(REQUIRED_IDS), len(REQUIRED_SNIPPETS)))

    raw = html.encode("utf-8")
    gz = gzip.compress(raw, compresslevel=9, mtime=0)

    lines = []
    for i in range(0, len(gz), 20):
        lines.append("  " + ",".join("0x%02x" % b for b in gz[i:i + 20]) + ",")
    header = (
        "// TỰ ĐỘNG SINH bởi tools/build_web.py từ web/index.html – KHÔNG SỬA TAY\n"
        "#pragma once\n#include <Arduino.h>\n\n"
        "static const size_t WEB_UI_GZ_LEN = %d; // raw %d bytes\n"
        "static const uint8_t WEB_UI_GZ[] PROGMEM = {\n%s\n};\n" % (len(gz), len(raw), "\n".join(lines))
    )
    with open(OUT_H, "w", encoding="utf-8", newline="\n") as f:
        f.write(header)
    print("[BUILD WEB] %s  (%d B -> gzip %d B)" % (os.path.relpath(OUT_H, ROOT), len(raw), len(gz)))

    # ---- BẢN CLOUD: bố cục + design system riêng (web/cloud/), dùng nguyên JS gốc. Bản ESP32 không bị ảnh hưởng ----
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_cloud
    build_cloud.build(html, ROOT, OUT_CLOUD)
    print("[BUILD WEB] %s" % os.path.relpath(OUT_CLOUD, ROOT))


if __name__ == "__main__":
    main()
