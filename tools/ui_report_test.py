# -*- coding: utf-8 -*-
"""Kiểm thử giao diện XUẤT BÁO CÁO trên bản CLOUD (Chrome headless + CDP) với server Cloud thật chạy cục bộ.
Chạy server demo trước (cloud/test_support: broker + server + ESP32 giả lập), rồi:  python tools/ui_report_test.py <port> <thư_mục_tải>
Kiểm tra: đăng nhập, panel xuất báo cáo, xem trước số mẫu, khoảng không dữ liệu (không tạo file), xuất & tải file, mobile."""
import base64, json, os, subprocess, sys, tempfile, time, urllib.request
import websocket

PORT_APP = sys.argv[1] if len(sys.argv) > 1 else '18091'
DL = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else 'downloads')
os.makedirs(DL, exist_ok=True)
for f in os.listdir(DL): os.remove(os.path.join(DL, f))
BASE = f'http://127.0.0.1:{PORT_APP}'
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
PORT = 9455
prof = tempfile.mkdtemp(prefix='st_cdp2_')
proc = subprocess.Popen([CHROME, '--headless=new', f'--remote-debugging-port={PORT}', '--no-first-run', '--disable-gpu', f'--user-data-dir={prof}', '--hide-scrollbars', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
call('Browser.setDownloadBehavior', behavior='allow', downloadPath=DL)
call('Emulation.setDeviceMetricsOverride', width=1366, height=900, deviceScaleFactor=1, mobile=False)
call('Page.navigate', url=BASE + '/'); pump(2)
print('1) Đăng nhập Cloud')
check('hiện form đăng nhập', ev("document.getElementById('login').classList.contains('show')"))
ev("document.getElementById('lgUser').value='admin';document.getElementById('lgPass').value='admin-pass-12345';document.querySelector('#login form').requestSubmit()"); pump(4)
check('đăng nhập thành công, có dữ liệu realtime', not ev("document.getElementById('login').classList.contains('show')") and ev("/^\\d/.test(document.getElementById('pvV').textContent)"), ev("document.getElementById('pvV').textContent"))
print('2) Panel xuất báo cáo điện áp')
ev("document.querySelector('.tab[data-tab=\"graph\"]').click()"); pump(2.5)
check('có panel xuất báo cáo', ev("!!document.getElementById('rptCard')&&document.getElementById('rptCard').offsetParent!==null"))
check('có đúng 4 lựa chọn 7 ngày/1 tháng/6 tháng/1 năm', ev("[...document.querySelectorAll('#rptRanges .cpill')].map(b=>b.textContent).join('|')")=='7 ngày|1 tháng|6 tháng|1 năm')
check('mặc định chọn 7 ngày', ev("document.querySelector('#rptRanges .cpill.active').dataset.r")=='7d')
pump(1.5)
check('hiển thị ngày bắt đầu/kết thúc', ev("/\d\d\/\d\d\/\d{4}/.test(document.getElementById('rptFrom').textContent)&&/\d\d\/\d\d\/\d{4}/.test(document.getElementById('rptTo').textContent)"), ev("document.getElementById('rptFrom').textContent"))
check('hiển thị số mẫu, PV TB, ắc quy TB', ev("/\d/.test(document.getElementById('rptN').textContent)&&/V$/.test(document.getElementById('rptPv').textContent)&&/V$/.test(document.getElementById('rptBat').textContent)"), ev("[rptN.textContent,rptPv.textContent,rptBat.textContent]"))
check('nút xuất bật khi có dữ liệu', not ev("document.getElementById('btnExport').disabled"), ev("document.getElementById('rptSt').textContent"))
shot('cloud_report_panel')
print('3) Chọn khoảng dài (dùng trung bình theo giờ)')
ev("rptPick('1y')"); pump(2)
check('chọn 1 năm: báo dùng trung bình theo giờ hoặc không có dữ liệu', ev("/theo giờ|Không có dữ liệu/.test(document.getElementById('rptSt').textContent)"), ev("document.getElementById('rptSt').textContent"))
shot('cloud_report_1y')
print('4) Xuất báo cáo và tải file')
for r in ['7d', '1y']:
    ev(f"rptPick('{r}')"); pump(2)
    if ev("document.getElementById('btnExport').disabled"): print('  (bỏ qua tải', r, '- không có dữ liệu)'); continue
    before = set(os.listdir(DL))
    ev("document.getElementById('btnExport').click()")
    for _ in range(60):
        pump(0.5); new = [f for f in os.listdir(DL) if f not in before and f.endswith('.xlsx')]
        if new: break
    check(f'tải được file .xlsx ({r})', bool(new), os.listdir(DL))
    if new:
        check('tên file đúng định dạng Solar_Report_<khoảng>_YYYY-MM-DD.xlsx', bool(__import__('re').match(r'Solar_Report_(7_Days|1_Month|6_Months|1_Year)_\d{4}-\d{2}-\d{2}( \(\d+\))?\.xlsx$', new[0])), new[0])
        os.rename(os.path.join(DL, new[0]), os.path.join(DL, f'ui_{r}.xlsx'))
    time.sleep(3.2)           # server giới hạn 1 lần / 3 s
print('5) Mobile')
call('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=True); pump(1)
check('mobile: panel không tràn ngang', ev("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"), ev("[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>document.documentElement.clientWidth+1&&e.offsetParent&&!e.closest('#chips')).slice(0,5).map(e=>e.tagName+'#'+e.id+'.'+String(e.className).slice(0,25)+':'+Math.round(e.getBoundingClientRect().right))"))
ev("document.getElementById('rptCard').scrollIntoView()"); pump(0.5); shot('cloud_report_mobile')
check('không có lỗi JavaScript', not errors, errors[:3])
ws.close(); proc.terminate()
print(f'\nTỔNG KẾT: {sum(res)}/{len(res)} đạt'); sys.exit(0 if all(res) else 1)
