// Kiểm thử công tắc THẬT | MÔ PHỎNG, dải cảnh báo, chip MATLAB và nút QUÉT I2C trên giao diện web (LOCAL).
// Chạy:  python tools/mock_esp32.py 8099   (cửa sổ khác)
//        node tools/sim_ui_test.mjs [đường_dẫn_chrome] [thư_mục_ảnh]
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';

const BROWSER = process.argv[2] || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const SHOTS = process.argv[3] || '';
const BASE = 'http://127.0.0.1:8099', PORT = 9555;
const sleep = ms => new Promise(r => setTimeout(r, ms));
const proc = spawn(BROWSER, ['--headless=new', `--remote-debugging-port=${PORT}`, '--no-first-run', '--disable-gpu',
  `--user-data-dir=${process.env.TEMP || '/tmp'}/st_cdp_profile_sim`, 'about:blank'], { stdio: 'ignore' });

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
const mock = async () => (await fetch(BASE + '/api/data')).json();
let fail = 0;
const check = (name, ok, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'ĐẠT ' : 'LỖI '} ${name}${extra ? ' — ' + extra : ''}`); };
const shot = async (name, vp) => {
  if (!SHOTS) return; mkdirSync(SHOTS, { recursive: true });
  await cdp('Emulation.setDeviceMetricsOverride', { width: vp.w, height: vp.h, deviceScaleFactor: 1, mobile: !!vp.m });
  await sleep(500);
  const s = await cdp('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: vp.w, height: vp.h, scale: 1 } });
  writeFileSync(`${SHOTS}/${name}.png`, Buffer.from(s.result.data, 'base64'));
};

await connect(); await cdp('Page.enable'); await cdp('Runtime.enable');
await cdp('Emulation.setDeviceMetricsOverride', { width: 1366, height: 800, deviceScaleFactor: 1, mobile: false });
await fetch(BASE + '/cmd?c=sim_off'); await fetch(BASE + '/cmd?c=auto_on');   // điều kiện đầu: THẬT + AUTO
await cdp('Page.navigate', { url: BASE + '/' }); await sleep(2500);
await js(`window.confirm=()=>true`);   // hộp xác nhận tự đồng ý

check('Có công tắc THẬT | MÔ PHỎNG', await js(`!!document.getElementById('simSeg')&&!!document.getElementById('btnSimOn')&&!!document.getElementById('btnSimReal')`));
check('Ban đầu: THẬT đang chọn, dải cảnh báo ẩn', await js(`document.getElementById('btnSimReal').className==='on'&&getComputedStyle(document.getElementById('simAlert')).display==='none'`));

await js(`document.getElementById('btnSimOn').click()`); await sleep(1800);
let m = await mock();
check('Bấm MÔ PHỎNG -> thiết bị vào simMode, tắt AUTO', m.simMode === true && m.autoMode === false, `simMode=${m.simMode} autoMode=${m.autoMode}`);
check('Hiện dải cảnh báo cam', await js(`getComputedStyle(document.getElementById('simAlert')).display==='block'`));
check('Nút MÔ PHỎNG đang chọn (cam)', await js(`document.getElementById('btnSimOn').className==='on sim'`));
check('Hiện chip trạng thái MATLAB', await js(`getComputedStyle(document.getElementById('chipSim')).display!=='none'`), await js(`document.querySelector('#chipSim b').textContent`));
await shot('sim_on_desktop', { w: 1366, h: 800 });

await fetch(BASE + '/cmd?c=auto_toggle'); await sleep(200);
m = await mock(); check('Đang mô phỏng: lệnh AUTO bị bỏ qua', m.autoMode === false);

await js(`document.getElementById('btnSimReal').click()`); await sleep(1800);
m = await mock();
check('Bấm THẬT -> thoát mô phỏng, AUTO trả về như cũ', m.simMode === false && m.autoMode === true, `simMode=${m.simMode} autoMode=${m.autoMode}`);
check('Dải cảnh báo ẩn lại', await js(`getComputedStyle(document.getElementById('simAlert')).display==='none'`));

await js(`document.getElementById('btnI2cScan').click()`); await sleep(900);
check('Nút QUÉT I2C hiện địa chỉ tìm thấy', (await js(`document.getElementById('i2cFound').textContent`)).includes('0x40'), await js(`document.getElementById('i2cFound').textContent`));

await js(`document.getElementById('btnSimOn').click()`); await sleep(1500);
await shot('sim_on_mobile', { w: 390, h: 844, m: true });
await fetch(BASE + '/cmd?c=sim_off');
check('Không có lỗi JavaScript', jsErrors.length === 0, jsErrors.join(' | '));
console.log(`\nKẾT QUẢ: ${fail === 0 ? 'ĐẠT toàn bộ' : fail + ' mục LỖI'}`);
ws.close(); proc.kill(); process.exit(fail ? 1 : 0);
