// Kiểm thử giao diện CLOUD end-to-end bằng Chrome headless:
//   đăng nhập -> WSS nhận dữ liệu -> gửi lệnh có ACK -> "giữ" bị tắt -> lịch sử 7/30 ngày -> xuất Excel -> ảnh sáng/tối/điện thoại
// Yêu cầu: máy chủ cloud (PORT 8123) + broker giả (cloudtest/fake_broker.js, điều khiển ở :18831).
// Chạy:  node tools/cloud_ui_test.mjs <chrome.exe> <thư_mục_ảnh>
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';

const BROWSER = process.argv[2] || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const SHOTS = process.argv[3] || '';
const BASE = 'http://127.0.0.1:8123', CTRL = 'http://127.0.0.1:18831', PORT = 9444;
const sleep = ms => new Promise(r => setTimeout(r, ms));
const proc = spawn(BROWSER, ['--headless=new', `--remote-debugging-port=${PORT}`, '--no-first-run', '--disable-gpu',
  `--user-data-dir=${process.env.TEMP || '/tmp'}/st_cdp_profile_cloud`, 'about:blank'], { stdio: 'ignore' });

let ws, seq = 0; const waiters = new Map(); const jsErrors = [];
async function connect() {
  for (let i = 0; i < 40; i++) {
    try { const l = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); const p = l.find(x => x.type === 'page'); if (p) { ws = new WebSocket(p.webSocketDebuggerUrl); break; } } catch {}
    await sleep(250);
  }
  await new Promise(r => ws.addEventListener('open', r));
  ws.addEventListener('message', e => {
    const m = JSON.parse(e.data);
    if (m.method === 'Runtime.exceptionThrown') jsErrors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    if (m.id && waiters.has(m.id)) { waiters.get(m.id)(m); waiters.delete(m.id); }
  });
}
const cdp = (method, params = {}) => new Promise(r => { const id = ++seq; waiters.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
const js = async (expr) => { const r = await cdp('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result.exceptionDetails) throw new Error(r.result.exceptionDetails.text + ' :: ' + expr); return r.result.result.value; };
const cmds = async () => (await fetch(CTRL + '/')).json();
const reset = () => fetch(CTRL + '/reset');
let fail = 0;
const check = (name, ok, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'ĐẠT ' : 'LỖI '} ${name}${extra ? ' — ' + extra : ''}`); };
const press = async (id, ms) => {
  await js(`document.getElementById('${id}').dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}))`);
  await sleep(ms);
  await js(`document.getElementById('${id}').dispatchEvent(new MouseEvent('mouseup',{bubbles:true,cancelable:true}))`);
};
const shot = async (name, vp) => {
  if (!SHOTS) return; mkdirSync(SHOTS, { recursive: true });
  await cdp('Emulation.setDeviceMetricsOverride', { width: vp.w, height: vp.h, deviceScaleFactor: vp.m ? 2 : 1, mobile: vp.m });
  await sleep(600);
  const hgt = Math.min(await js('document.documentElement.scrollHeight'), 2600);
  const s = await cdp('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width: vp.w, height: hgt, scale: 1 } });
  writeFileSync(`${SHOTS}/${name}.png`, Buffer.from(s.result.data, 'base64'));
};

await connect(); await cdp('Page.enable'); await cdp('Runtime.enable');
await cdp('Emulation.setDeviceMetricsOverride', { width: 1366, height: 900, deviceScaleFactor: 1, mobile: false });
await cdp('Page.navigate', { url: BASE + '/' }); await sleep(1800);

check('Hiện màn hình đăng nhập khi chưa đăng nhập', await js(`document.getElementById('login').classList.contains('show')`));
await js(`document.getElementById('lgUser').value='admin';document.getElementById('lgPass').value='SaiMatKhau';doLogin(new Event('submit'))`); await sleep(1500);
check('Sai mật khẩu bị từ chối', (await js(`document.getElementById('loginErr').textContent`)).length > 0, await js(`document.getElementById('loginErr').textContent`));
await js(`document.getElementById('lgPass').value='TestPass12345';doLogin(new Event('submit'))`); await sleep(4500);

check('Đăng nhập thành công, ẩn màn hình login', !(await js(`document.getElementById('login').classList.contains('show')`)));
check('Chip ESP32 ONLINE', (await js(`document.getElementById('chipEsp').textContent`)).includes('ESP32 ONLINE'));
check('Nhận dữ liệu qua WSS (PV Voltage không còn N/A)', (await js(`document.getElementById('pvV').textContent`)) !== 'N/A', await js(`document.getElementById('pvV').textContent`) + ' V');
check('Ô chọn nguồn: CLOUD đang chọn', await js(`document.getElementById('cloudLink').classList.contains('on')`));
check('Tài khoản hiển thị', (await js(`document.getElementById('userName').textContent`)).includes('admin'));
check('Nút Excel/Range chỉ hiện ở Cloud', await js(`getComputedStyle(document.querySelector('.exportbar')).display!=='none'`));

// ---- lệnh có xác nhận
await reset(); await press('btnM1R', 80); await sleep(1500);
let c = await cmds(); check('Bấm nhẹ Motor1 ▶ -> ESP32 nhận m1_right', c.length === 1 && c[0] === 'm1_right', JSON.stringify(c));
const toastTxt = await js(`[...document.querySelectorAll('#toasts .toast')].map(t=>t.textContent).join(' | ')`);
check('Hiện thông báo ESP32 đã xác nhận', toastTxt.includes('xác nhận'), toastTxt.slice(0, 70));
await reset(); await sleep(400); await press('btnM1R', 800); await sleep(1500);
c = await cmds(); check('Giữ nút qua Cloud: KHÔNG gửi *_hold, chỉ 1 bước', c.length === 1 && c[0] === 'm1_right', JSON.stringify(c));
await reset(); await sleep(400); await js(`document.getElementById('btnEstopHeader').click()`); await sleep(1500);
c = await cmds(); check('E-STOP qua Cloud', c.includes('estop_toggle'), JSON.stringify(c));
check('Banner E-STOP hiện sau khi ESP32 xác nhận', (await js(`document.getElementById('estopAlert').style.display`)) === 'block');
await js(`document.getElementById('btnEstopHeader').click()`); await sleep(1500);
await reset(); await sleep(400); await js(`setSpeed(4)`); await sleep(1500);
c = await cmds(); check('Tốc độ 150% -> speed_set=4', c.includes('speed_set=4'), JSON.stringify(c));

// ---- lịch sử + Excel
await js(`showTab('graph')`); await sleep(500);
for (const r of ['1h', '6h', '24h', '7d', '30d']) {
  await js(`setChartRange('${r}')`); await sleep(1300);
  const n = await js(`(histData||[]).length`);
  check(`Lịch sử ${r}`, n > 0, n + ' điểm');
}
const xl = await js(`fetch('/api/export.xlsx?device=tracker01&days=7').then(r=>r.status+' '+r.headers.get('content-type').slice(0,20))`);
check('Tải Excel 7 ngày', xl.startsWith('200'), xl);
await shot('cloud_graph_30d', { w: 1366, h: 900 });

// ---- ảnh: dashboard sáng/tối + điện thoại
await js(`setChartRange('live');showTab('dash')`); await sleep(800);
await shot('cloud_dash_light', { w: 1366, h: 900 });
await js(`applyTheme('dark')`); await sleep(500);
await shot('cloud_dash_dark', { w: 1366, h: 900 });
await js(`showTab('graph');setChartRange('7d')`); await sleep(1300);
await shot('cloud_graph_dark', { w: 1366, h: 900 });
await js(`applyTheme('light');showTab('dash')`); await sleep(400);
await shot('cloud_dash_mobile', { w: 390, h: 844, m: true });
await js(`document.getElementById('menuBtn').click()`); await sleep(500);
await shot('cloud_menu_mobile', { w: 390, h: 844, m: true });
await js(`showTab('setting')`); await sleep(1200);
await shot('cloud_setting', { w: 1366, h: 900 });
check('Không có lỗi JavaScript', jsErrors.length === 0, jsErrors.join(' | '));
console.log(`\nKẾT QUẢ: ${fail === 0 ? 'ĐẠT toàn bộ' : fail + ' mục LỖI'}`);
ws.close(); proc.kill(); process.exit(fail ? 1 : 0);
