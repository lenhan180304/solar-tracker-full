"""Chép đồ án sang thư mục repo riêng tư solar-tracker-full (github.com/lenhan180304/solar-tracker-full).

Chạy từ thư mục đồ án:  python tools/sync_full_repo.py
Sau đó:                 cd ../solar-tracker-full && git add -A && git commit -m "..." && git push

Chỉ chép 3 nhóm đã chọn (firmware + web + công cụ, Cloud server, phần cứng + mô phỏng).
KHÔNG BAO GIỜ chép: src/cloud_defaults.h (mật khẩu MQTT), cloud/.env, bản sao bộ nhớ ESP32 (*.bin),
.pio/, node_modules/, .git/ của cloud/, sao lưu cũ, log.
"""
import io
import os
import re
import shutil
import sys

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(os.path.dirname(SRC), 'solar-tracker-full')

FILES = [
    'platformio.ini', 'HANDOFF_HIVEMQ.md', 'HARDWARE_FIRMWARE_AUDIT_REPORT.md', 'HYBRID_CLOUD.md',
    'README_WIFI.txt', 'ghichuchan.txt', 'mppt_v2.slx', 'matlab_monitor.m',
    'src/main.cpp', 'src/cloud_link.h', 'src/web_ui.h', 'src/web_routes.h', 'src/root_ca.h',
]
DIRS = ['web', 'tools', 'cloud', 'pcb', 'cad', 'khung3d', 'wiring_diagram', 'matlab_sim']

SKIP_DIRS = {'.git', 'node_modules', '__pycache__', '.pio', 'slprj', '.vscode'}
SKIP_NAMES = {'.env', 'cloud_defaults.h', '.mcp.json'}
SKIP_EXT = ('.bin', '.log', '.bak', '.tmp', '.asv')


def skip(name):
    return name in SKIP_NAMES or name.startswith('~$') or name.lower().endswith(SKIP_EXT) or \
        (name.startswith('.env') and name != '.env.example')


def main():
    os.makedirs(DST, exist_ok=True)
    # xoá nội dung cũ do script chép (giữ .git, README.md, .gitignore, CLAUDE.md và mẫu cấu hình của repo mới)
    keep = {'.git', 'README.md', '.gitignore', 'CLAUDE.md'}
    for n in os.listdir(DST):
        if n in keep:
            continue
        p = os.path.join(DST, n)
        if n == 'src':
            for m in os.listdir(p):
                if m != 'cloud_defaults.example.h':
                    os.remove(os.path.join(p, m))
            continue
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)

    n_files = 0
    for f in FILES:
        s = os.path.join(SRC, f)
        if not os.path.exists(s):
            print('  (thiếu)', f)
            continue
        d = os.path.join(DST, f)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(s, d)
        n_files += 1
    for top in DIRS:
        for root, dirs, files in os.walk(os.path.join(SRC, top)):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            rel = os.path.relpath(root, SRC)
            for f in files:
                if skip(f):
                    continue
                d = os.path.join(DST, rel, f)
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copy2(os.path.join(root, f), d)
                n_files += 1
    # repo công khai: không để lộ mật khẩu Wi-Fi phát ra của ESP32 (máy làm việc và ESP32 giữ mật khẩu thật)
    mp = os.path.join(DST, 'src', 'main.cpp')
    t = io.open(mp, encoding='utf-8', newline='').read()
    t2 = re.sub(r'(const char\* AP_PASS = )"[^"]*"', r'\1"CHANGE_ME"', t)
    assert t2 != t or '"CHANGE_ME"' in t, 'khong tim thay AP_PASS de an'
    io.open(mp, 'w', encoding='utf-8', newline='').write(t2)
    # chốt an toàn: không được có file bí mật trong thư mục repo
    for root, dirs, files in os.walk(DST):
        dirs[:] = [x for x in dirs if x != '.git']
        for f in files:
            if f in ('cloud_defaults.h', '.env') or f.lower().endswith('.bin'):
                sys.exit('LOI: lot file bi mat ' + os.path.join(root, f))
    print('Da chep %d file vao %s' % (n_files, DST))


if __name__ == '__main__':
    main()
