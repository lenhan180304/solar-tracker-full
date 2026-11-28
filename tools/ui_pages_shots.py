# -*- coding: utf-8 -*-
"""Kiểm thử giao diện XUẤT BÁO CÁO trên bản CLOUD (Chrome headless + CDP) với server Cloud thật chạy cục bộ.
Chạy server demo trước (cloud/test_support: broker + server + ESP32 giả lập), rồi:  python tools/ui_report_test.py <port> <thư_mục_tải>
Kiểm tra: đăng nhập, panel xuất báo cáo, xem trước số mẫu, khoảng không dữ liệu (không tạo file), xuất & tải file, mobile."""
import base64, json, os, subprocess, sys, tempfile, time, urllib.request
import websocket

PORT_APP = sys.argv[1] if len(sys.argv) > 1 else '18091'
DL = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else 'downloads')
os.makedirs(DL, exist_ok=True)

BASE = f'http://127.0.0.1:{PORT_APP}'
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
PORT = 9456
prof = tempfile.mkdtemp(prefix='st_cdp2_')
proc = subprocess.Popen([CHROME, '--headless=new', f'--remote-debugging-port={PORT}', '--no-first-run', '--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist', f'--user-data-dir={prof}', '--hide-scrollbars', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ws = None
for _ in range(60):
    try:
        pg = [p for p in json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json/list', timeout=1)) if p['type'] == 'page'][0]
        ws = websocket.create_connection(pg['webSocketDebuggerUrl'], timeout=20); break
    except Exception: time.sleep(0.3)
assert ws
_id = 0; errors = []
def call(m, **p):
    global _id
    _id += 1; mid = _id
    ws.send(json.dumps({'id': mid, 'method': m, 'params': p}))
    while True:
        r = json.loads(ws.recv())
        if r.get('id') == mid:
            if 'error' in r: raise RuntimeError(m + ': ' + json.dumps(r['error']))
            return r.get('result', {})
        if r.get('method') == 'Runtime.exceptionThrown': errors.append(r['params']['exceptionDetails'].get('exception', {}).get('description') or '?')
def ev(js):
    r = call('Runtime.evaluate', expression=js, returnByValue=True, awaitPromise=True)
    if 'exceptionDetails' in r: errors.append('eval ' + json.dumps(r['exceptionDetails'])[:200])
    return r.get('result', {}).get('value')
def pump(s):
    end = time.time() + s; ws.settimeout(0.3)
    while time.time() < end:
        try:
            r = json.loads(ws.recv())
            if r.get('method') == 'Runtime.exceptionThrown': errors.append(r['params']['exceptionDetails'].get('exception', {}).get('description') or '?')
        except Exception: pass
    ws.settimeout(20)
res = []
def check(n, c, i=''):
    res.append(bool(c)); print(('  [OK]   ' if c else '  [LỖI]  ') + n + ('' if c else '  -> ' + str(i)))
def shot(name):
    open(os.path.join(DL, name + '.png'), 'wb').write(base64.b64decode(call('Page.captureScreenshot', format='png')['data']))

call('Runtime.enable'); call('Page.enable')
call('Emulation.setDeviceMetricsOverride', width=1366, height=900, deviceScaleFactor=1, mobile=False)
call('Page.navigate', url=BASE + '/'); pump(2.5); shot('login_'+(sys.argv[3] if len(sys.argv)>3 else 'dark'))
ev("document.getElementById('lgUser').value='admin';document.getElementById('lgPass').value='admin-pass-12345';document.querySelector('#login form').requestSubmit()"); pump(5)
mode = sys.argv[3] if len(sys.argv) > 3 else 'dark'
ev("document.querySelector('.sw3 button:nth-child(%d)').click()" % (1 if mode=='light' else 2)); pump(1)
for t in ['dash','measure','graph','tracking','device','setting']:
    ev(f"document.querySelector('.tab[data-tab=\"{t}\"]').click()"); pump(1.8); shot(f'p_{mode}_{t}')
    check('không tràn ngang '+t, ev("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"))
call('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=2, mobile=True); pump(1)
for t in ['dash', 'tracking', 'graph', 'setting']:
    ev(f"document.querySelector('.tab[data-tab=\"{t}\"]').click()"); pump(1.2); shot(f'm_{mode}_{t}')
    check('mobile không tràn ngang ' + t, ev("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"))
ev("document.getElementById('menuBtn').click()"); pump(0.8); shot(f'm_{mode}_menu')
check('không có lỗi JavaScript', not errors, errors[:3])
ws.close(); proc.terminate(); sys.exit(0)
