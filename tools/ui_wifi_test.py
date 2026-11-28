# -*- coding: utf-8 -*-
"""Kiểm thử giao diện LOCAL: danh sách nhiều mạng Wi-Fi đã lưu (với tools/mock_esp32.py chạy ở cổng 8099)."""
import sys
src = open(__file__.replace('ui_wifi_test.py', 'ui_pages_shots.py'), encoding='utf-8').read()
sys.argv = [sys.argv[0], '8099'] + sys.argv[1:]
exec(src[:src.index("call('Runtime.enable')")])
call('Runtime.enable'); call('Page.enable')
call('Emulation.setDeviceMetricsOverride', width=1366, height=900, deviceScaleFactor=1, mobile=False)
call('Page.navigate', url=BASE + '/'); pump(3)
ev("window.confirm=()=>true")
ev("document.querySelector('.tab[data-tab=\"setting\"]').click()"); pump(1.5)
check('có khung mạng đã lưu', ev("!!document.getElementById('wSaved')"))
check('chưa có mạng -> báo chưa có', 'Chưa có' in ev("document.getElementById('wSaved').textContent"))
for ssid, pw in [('HomeWiFi', 'matkhau123'), ('PhoneHotspot', 'abcdefgh12')]:
    ev(f"document.getElementById('wSsid').value='{ssid}';document.getElementById('wPass').value='{pw}';document.getElementById('wifiForm').requestSubmit()"); pump(1.5)
t = ev("document.getElementById('wSaved').textContent")
check('lưu được 2 mạng', 'HomeWiFi' in t and 'PhoneHotspot' in t, t)
check('mạng mới nhất ở đầu', t.index('PhoneHotspot') < t.index('HomeWiFi'), t)
check('hiện đang dùng + RSSI', 'Đang dùng' in t, t)
check('hiện lỗi kết nối gần nhất', 'Sai mat khau' in ev("document.getElementById('wErr').textContent"), ev("document.getElementById('wErr').textContent"))
ev("document.getElementById('wSaved').scrollIntoView()"); pump(0.5); shot('wifi_list')
ev("document.querySelector('[data-forget=\"PhoneHotspot\"]').click()"); pump(1.5)
t = ev("document.getElementById('wSaved').textContent")
check('quên 1 mạng', 'PhoneHotspot' not in t and 'HomeWiFi' in t, t)
check('không có lỗi JavaScript', not errors, errors[:3])
ws.close(); proc.terminate()
print(f'TỔNG KẾT: {sum(res)}/{len(res)} đạt'); sys.exit(0 if all(res) else 1)
