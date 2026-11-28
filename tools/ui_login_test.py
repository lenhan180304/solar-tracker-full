# -*- coding: utf-8 -*-
"""Kiểm thử trang đăng nhập Cloud (Chrome headless): bố cục, hiện/ẩn mật khẩu, quên mật khẩu, ghi nhớ, đăng nhập sai/đúng, mobile."""
import sys
src = open(__file__.replace('ui_login_test.py', 'ui_pages_shots.py'), encoding='utf-8').read()
exec(src[:src.index("call('Runtime.enable')")])
call('Runtime.enable'); call('Page.enable'); call('Network.enable')
call('Emulation.setDeviceMetricsOverride', width=1672, height=941, deviceScaleFactor=1, mobile=False)
call('Page.navigate', url=BASE + '/'); pump(3); shot('lg_desktop')
txt = ev("document.getElementById('login').innerText")
for s in ['Tài khoản', 'Mật khẩu', 'Ghi nhớ đăng nhập', 'Quên mật khẩu?', 'Đăng nhập', 'Solar Tracker', 'Smart Energy • Greener Future', 'Clean Energy. Sustainable Tomorrow.', 'Hệ thống giám sát', 'và điều khiển Pin năng lượng mặt trời', 'Bám nắng thông minh', 'Đăng nhập hệ thống', 'Vui lòng nhập thông tin để tiếp tục']:
    check('có chữ: ' + s, s in txt or s in ev("[...document.querySelectorAll('#login input')].map(i=>i.placeholder).join('|')"))
for s in ['Solar Tracker v1.0.0', 'Powered by ESP32', 'Hệ thống đang hoạt động']:
    check('đã xóa: ' + s, s not in ev("document.documentElement.innerText"))
check('ảnh nền tải được', ev("(async()=>{const r=await fetch('/img/login-bg.jpg');return r.ok&&(r.headers.get('content-type')||'').includes('image')})()"))
ev("document.getElementById('lgEye').click()"); check('hiện mật khẩu', ev("document.getElementById('lgPass').type")=='text')
ev("document.getElementById('lgEye').click()"); check('ẩn mật khẩu', ev("document.getElementById('lgPass').type")=='password')
ev("document.getElementById('lgForgot').click()"); pump(0.3)
check('quên mật khẩu: hiện hướng dẫn', 'quản trị viên' in ev("document.getElementById('loginErr').textContent"))
ev("document.getElementById('lgUser').value='admin';document.getElementById('lgPass').value='sai-mat-khau';document.querySelector('#login form').requestSubmit()"); pump(2)
check('đăng nhập sai báo lỗi', 'Sai' in ev("document.getElementById('loginErr').textContent"), ev("document.getElementById('loginErr').textContent"))
shot('lg_error')
ev("document.getElementById('lgPass').value='admin-pass-12345';document.getElementById('lgRemember').checked=false;document.querySelector('#login form').requestSubmit()"); pump(4)
check('đăng nhập đúng vào bảng điều khiển', not ev("document.getElementById('login').classList.contains('show')"))
ck = call('Network.getCookies', urls=[BASE + '/'])['cookies']
s = [c for c in ck if c['name'] == 'st_sess']
check('không ghi nhớ -> cookie phiên', bool(s) and s[0].get('session') is True, s and s[0].get('expires'))
ev("logout()"); pump(2)
ev("document.getElementById('lgUser').value='admin';document.getElementById('lgPass').value='admin-pass-12345';document.getElementById('lgRemember').checked=true;document.querySelector('#login form').requestSubmit()"); pump(4)
ck = call('Network.getCookies', urls=[BASE + '/'])['cookies']; s = [c for c in ck if c['name'] == 'st_sess']
check('ghi nhớ -> cookie có hạn', bool(s) and s[0].get('session') is False, s and s[0].get('expires'))
ev("logout()"); pump(2)
call('Emulation.setDeviceMetricsOverride', width=1180, height=820, deviceScaleFactor=1, mobile=False); pump(1); shot('lg_tablet')
call('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=2, mobile=True); pump(1); shot('lg_mobile')
check('mobile: khung nằm trong màn hình', ev("(()=>{const r=document.querySelector('.lg-card').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth})()"))
check('không có lỗi JavaScript', not errors, errors[:3])
ws.close(); proc.terminate()
print(f'TỔNG KẾT: {sum(res)}/{len(res)} đạt'); sys.exit(0 if all(res) else 1)
