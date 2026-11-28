# -*- coding: utf-8 -*-
"""Kiểm thử giao diện mới bằng Chrome headless (CDP) với mock_esp32.py.
Chạy:  python tools/mock_esp32.py 8099   (cửa sổ khác)   rồi   python tools/ui_redesign_test.py [thư_mục_ảnh]
Kiểm tra: lỗi JS, dữ liệu hiển thị, đổi theme không tải lại trang, System mode, các lệnh gửi tới ESP32 (mock),
trạng thái INA219 không có (không hiện số 0), mất kết nối / khôi phục, responsive (không tràn ngang)."""
import json, os, subprocess, sys, tempfile, time, urllib.request
import websocket

CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
BASE = 'http://127.0.0.1:8099'
PORT = 9444
SHOTS = sys.argv[1] if len(sys.argv) > 1 else ''
if SHOTS: os.makedirs(SHOTS, exist_ok=True)
prof = tempfile.mkdtemp(prefix='st_cdp_')
proc = subprocess.Popen([CHROME, '--headless=new', f'--remote-debugging-port={PORT}', '--no-first-run', '--disable-gpu',
                         f'--user-data-dir={prof}', '--hide-scrollbars', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ws = None
for _ in range(60):
    try:
        pages = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json/list', timeout=1))
        pg = [p for p in pages if p['type'] == 'page'][0]
        ws = websocket.create_connection(pg['webSocketDebuggerUrl'], timeout=15)
        break
    except Exception:
        time.sleep(0.3)
assert ws, 'không kết nối được Chrome'
_id = 0
errors = []

def call(method, **params):
    global _id
    _id += 1; mid = _id
    ws.send(json.dumps({'id': mid, 'method': method, 'params': params}))
    while True:
        m = json.loads(ws.recv())
        if m.get('id') == mid:
            if 'error' in m: raise RuntimeError(method + ': ' + json.dumps(m['error']))
            return m.get('result', {})
        if m.get('method') == 'Runtime.exceptionThrown':
            errors.append(m['params']['exceptionDetails'].get('exception', {}).get('description') or m['params']['exceptionDetails'].get('text'))
        elif m.get('method') == 'Runtime.consoleAPICalled' and m['params']['type'] == 'error':
            errors.append('console.error: ' + ' '.join(str(a.get('value', a.get('description', ''))) for a in m['params']['args']))

def ev(js):
    r = call('Runtime.evaluate', expression=js, returnByValue=True, awaitPromise=True)
    if 'exceptionDetails' in r: errors.append('eval: ' + json.dumps(r['exceptionDetails'])[:200])
    return r.get('result', {}).get('value')

def pump(sec):
    end = time.time() + sec
    ws.settimeout(0.3)
    while time.time() < end:
        try:
            m = json.loads(ws.recv())
            if m.get('method') == 'Runtime.exceptionThrown':
                errors.append(m['params']['exceptionDetails'].get('exception', {}).get('description') or m['params']['exceptionDetails'].get('text'))
            elif m.get('method') == 'Runtime.consoleAPICalled' and m['params']['type'] == 'error':
                errors.append('console.error: ' + ' '.join(str(a.get('value', a.get('description', ''))) for a in m['params']['args']))
        except Exception:
            pass
    ws.settimeout(15)

def shot(name):
    if not SHOTS: return
    r = call('Page.captureScreenshot', format='png', captureBeyondViewport=False)
    import base64
    open(os.path.join(SHOTS, name + '.png'), 'wb').write(base64.b64decode(r['data']))

def viewport(w, h, mobile=False):
    call('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=mobile)

def http(path):
    return urllib.request.urlopen(BASE + path, timeout=3).read().decode()

results = []
def check(name, ok, info=''):
    results.append((name, bool(ok), info))
    print(('  [OK]   ' if ok else '  [LỖI]  ') + name + (('  -> ' + str(info)) if info and not ok else ''))

call('Runtime.enable'); call('Page.enable'); call('Log.enable')
http('/__reset'); http('/__ina?pv=1&bat=1')
viewport(1366, 800)
call('Page.navigate', url=BASE + '/')
pump(3.5)

ev("localStorage.setItem('st_theme','light')")
call('Page.navigate', url=BASE + '/'); pump(3)
print('1) Tải trang & dữ liệu')
check('không có lỗi JavaScript', not errors, errors[:3])
check('PV Voltage hiển thị số', ev("/^\\d+\\.\\d+$/.test(document.getElementById('pvV').textContent)"), ev("document.getElementById('pvV').textContent"))
check('trạng thái ESP32 = ONLINE', ev("document.getElementById('ovEspV').textContent.includes('ONLINE')"))
check('tiêu đề trang tiếng Việt', ev("document.getElementById('pageTitle').textContent")=='Tổng quan')
check('4 LDR có giá trị', ev("['ldrTL','ldrTR','ldrBL','ldrBR'].every(i=>/^\\d+$/.test(document.getElementById(i).textContent))"))
check('thời tiết hiển thị', ev("document.getElementById('wxT').textContent")=='27.3')
check('banner mất kết nối đang ẩn', not ev("document.getElementById('connBanner').classList.contains('show')"))

print('2) Duyệt 6 trang (sáng) + ảnh')
for t in ['dash', 'measure', 'graph', 'tracking', 'device', 'setting']:
    ev(f"document.querySelector('.tab[data-tab=\"{t}\"]').click()"); pump(0.8)
    check(f'trang {t} hiển thị', ev(f"document.getElementById('page-{t}').classList.contains('active')"))
    check(f'trang {t}: không tràn ngang', ev("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"), ev("[document.documentElement.scrollWidth,document.documentElement.clientWidth]"))
    shot(f'light_{t}')

print('3) Đổi theme không tải lại trang')
ev("window.__marker=12345; window.__polls=0; const of=window.fetch; window.fetch=function(){window.__polls++;return of.apply(this,arguments)}")
ev("document.getElementById('thDark').click()"); pump(1.2)
check('Dark: data-theme=dark', ev("document.documentElement.dataset.theme")=='dark')
check('Dark: trang không tải lại', ev("window.__marker")==12345)
check('Dark: tiếp tục nhận dữ liệu (poll)', ev("window.__polls")>=1, ev("window.__polls"))
check('Dark: lưu localStorage', ev("localStorage.getItem('st_theme')")=='dark')
for t in ['dash', 'tracking', 'device', 'setting', 'graph', 'measure']:
    ev(f"document.querySelector('.tab[data-tab=\"{t}\"]').click()"); pump(0.6)
    shot(f'dark_{t}')
call('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'dark'}])
ev("document.getElementById('thSys').click()"); pump(0.6)
check('System + OS tối -> dark', ev("document.documentElement.dataset.theme")=='dark')
call('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'light'}]); pump(0.6)
check('System + OS sáng -> light (tự theo dõi)', ev("document.documentElement.dataset.theme")=='light')
ev("document.getElementById('thLight').click()"); pump(0.3)
check('Light thủ công', ev("document.documentElement.dataset.theme")=='light')
ev("(()=>{const s=document.getElementById('optTheme');s.value='dark';s.dispatchEvent(new Event('change'))})()"); pump(0.3)
check('Cài đặt > Giao diện chọn Tối', ev("document.documentElement.dataset.theme")=='dark')
ev("document.getElementById('thLight').click()")

print('4) Gửi lệnh tới ESP32 (mock)')
http('/__reset')
ev("document.querySelector('.tab[data-tab=\"setting\"]').click()"); pump(0.4)
for js in ["document.querySelector('.fanmode[data-m=\"1\"]').click()", "document.querySelector('.fanmode[data-m=\"2\"]').click()", "document.querySelector('.fanmode[data-m=\"0\"]').click()",
           "document.querySelector('.nightmode[data-m=\"1\"]').click()", "document.querySelector('.nightmode[data-m=\"0\"]').click()",
           "document.querySelector('button[onclick*=\"set_home\"]').click()", "document.querySelector('button[onclick*=\"cal_zero\"]').click()",
           "document.querySelector('button[onclick*=\"fan_thresh_up\"]').click()"]:
    ev(js); pump(0.35)
ev("document.querySelector('.tab[data-tab=\"tracking\"]').click()"); pump(0.4)
for js in ["document.getElementById('modeBtn').click()", "document.getElementById('spdBtn4').click()", "document.querySelector('.motor button.stop').click()"]:
    ev(js); pump(0.35)
ev("document.getElementById('btnEstopHeader').click()"); pump(0.5)
check('E-STOP: banner đỏ + nút đổi trạng thái', ev("document.getElementById('estopAlert').style.display")=='block' and 'active' in ev("document.getElementById('btnEstopHeader').className"))
ev("document.getElementById('btnEstopHeader').click()"); pump(0.5)
log = [x['c'] for x in json.loads(http('/__log'))]
for need in ['fan_on', 'fan_off', 'fan_auto', 'night_on', 'night_auto', 'set_home', 'cal_zero', 'fan_thresh_up', 'auto_toggle', 'speed_set', 'stop', 'estop_toggle']:
    check('ESP32 nhận lệnh ' + need, need in log, log)
check('E-STOP mở lại được', not ev("document.getElementById('estopAlert').style.display=='block'"))

print('5) INA219 không có -> không hiện số 0 giả')
http('/__ina?pv=0&bat=0'); pump(2.6)
ev("document.querySelector('.tab[data-tab=\"dash\"]').click()"); pump(0.5)
check('PV V = "—"', ev("document.getElementById('pvV').textContent")=='—', ev("document.getElementById('pvV').textContent"))
check('Battery V = "—"', ev("document.getElementById('batV').textContent")=='—')
check('MPPT báo không khả dụng', 'KHÔNG KHẢ DỤNG' in ev("document.getElementById('ovMpptV').textContent"))
check('Ắc quy báo không khả dụng', 'KHÔNG KHẢ DỤNG' in ev("document.getElementById('ovBatV').textContent"))
ev("document.querySelector('.tab[data-tab=\"device\"]').click()"); pump(0.4)
check('Thiết bị: INA219 PV = KHÔNG TÌM THẤY', 'KHÔNG TÌM THẤY' in ev("document.getElementById('pvStatus').textContent"))
check('Sơ đồ năng lượng nói rõ không có dữ liệu PV', 'Không có dữ liệu PV' in ev("document.getElementById('pfCap').textContent"))
shot('light_device_noINA')
http('/__ina?pv=1&bat=1'); pump(2.6)
check('INA219 trở lại -> hiện số', ev("/^\\d/.test(document.getElementById('pvV').textContent)"))

print('6) Responsive')
for w, h, mob, name in [(1920, 1080, False, '1920'), (768, 1024, True, 'tablet'), (390, 844, True, 'phone')]:
    viewport(w, h, mob); pump(0.6)
    for t in ['dash', 'tracking', 'setting']:
        ev(f"document.querySelector('.tab[data-tab=\"{t}\"]').click()"); pump(0.4)
        check(f'{name}/{t}: không tràn ngang', ev("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"), ev("[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>document.documentElement.clientWidth+1&&e.offsetParent).slice(0,6).map(e=>e.tagName+'#'+e.id+'.'+String(e.className).slice(0,30)+':'+Math.round(e.getBoundingClientRect().right))"))
        shot(f'{name}_{t}')
viewport(1366, 800)

print('7) Mất kết nối và khôi phục')
ev("document.querySelector('.tab[data-tab=\"dash\"]').click()")
# chặn /api/data bằng cách đổi fetch -> lỗi (mô phỏng mất mạng, không dừng mock)
ev("window.__of=window.fetch; window.fetch=function(u){ if(String(u).indexOf('/api/data')>=0) return Promise.reject(new Error('net')); return window.__of.apply(this,arguments)}")
pump(12.5)
check('Banner mất kết nối hiện', ev("document.getElementById('connBanner').classList.contains('show')"), ev("document.getElementById('connBannerText').textContent"))
check('Banner ghi thời điểm dữ liệu cuối', 'Dữ liệu nhận lần cuối' in ev("document.getElementById('connBannerText').textContent"))
check('ESP32 hiển thị OFFLINE', 'OFFLINE' in ev("document.getElementById('ovEspV').textContent"))
check('Header cảnh báo dữ liệu cũ', 'DỮ LIỆU CŨ' in ev("document.getElementById('lastUpdS').textContent"))
shot('disconnected')
ev("window.fetch=window.__of"); pump(3)
check('Khôi phục: banner ẩn', not ev("document.getElementById('connBanner').classList.contains('show')"))
check('Khôi phục: ESP32 ONLINE', 'ONLINE' in ev("document.getElementById('ovEspV').textContent"))

check('không có lỗi JavaScript trong suốt quá trình', not errors, errors[:5])
ws.close(); proc.terminate()
bad = [r for r in results if not r[1]]
print(f'\nTỔNG KẾT: {len(results)-len(bad)}/{len(results)} đạt')
sys.exit(1 if bad else 0)
