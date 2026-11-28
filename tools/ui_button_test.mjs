// Kiểm thử bảo toàn nút bấm: chạy CÙNG một kịch bản trên giao diện CŨ (/legacy) và MỚI (/)
// rồi so sánh chuỗi lệnh mà "ESP32" (mock_esp32.py) nhận được.
// Chạy:  python tools/mock_esp32.py 8099   (cửa sổ khác)
//        node tools/ui_button_test.mjs [đường_dẫn_chrome] [thư_mục_ảnh]
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';

const BROWSER = process.argv[2] || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const SHOTS = process.argv[3] || '';
const BASE = 'http://127.0.0.1:8099';
const PORT = 9333;
const sleep = ms => new Promise(r => setTimeout(r, ms));

const proc = spawn(BROWSER, ['--headless=new', `--remote-debugging-port=${PORT}`, '--no-first-run', '--disable-gpu',
  `--user-data-dir=${process.env.TEMP || '/tmp'}/st_cdp_profile`, 'about:blank'], { stdio: 'ignore' });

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
const log = async () => (await fetch(BASE + '/__log')).json();
const reset = () => fetch(BASE + '/__reset');

// Mỗi bước: [tên, biểu thức chọn phần tử, thao tác: click | tap | hold]
const SEL = (q, i = 0) => `document.querySelectorAll(${JSON.stringify(q)})[${i}]`;
const STEPS = [
  ['1  E-STOP (header)', SEL('#btnEstopHeader'), 'click'],
  ['1b E-STOP mở lại', SEL('#btnEstopHeader'), 'click'],
  ['2  AUTO/MANUAL (LDR)', SEL('#modeBtn'), 'click'],
  ['3  CALIBRATE ZERO (LDR)', SEL(`.badge-btn[onclick="cmd('cal_zero')"]`), 'click'],
  ['4  SET HOME (LDR)', SEL(`.badge-btn[onclick="cmd('set_home')"]`), 'click'],
  ['5  AUTO/MANUAL (trạng thái)', SEL('#modeBtnTop'), 'click'],
  ['6  M1 ◀ nhấn', SEL('#btnM1L'), 'tap'],
  ['6b M1 ◀ giữ', SEL('#btnM1L'), 'hold'],
  ['7  STOP motor 1', SEL(`.btn.stop[onclick="cmd('stop')"]`, 0), 'click'],
  ['8  M1 ▶ nhấn', SEL('#btnM1R'), 'tap'],
  ['8b M1 ▶ giữ', SEL('#btnM1R'), 'hold'],
  ['9  M2 ◀ nhấn', SEL('#btnM2L'), 'tap'],
  ['9b M2 ◀ giữ', SEL('#btnM2L'), 'hold'],
  ['10 STOP motor 2', SEL(`.btn.stop[onclick="cmd('stop')"]`, 1), 'click'],
  ['11 M2 ▶ nhấn', SEL('#btnM2R'), 'tap'],
  ['11b M2 ▶ giữ', SEL('#btnM2R'), 'hold'],
  ['12 Tốc độ ◀ -', SEL(`[onclick="cmd('speed_down')"]`), 'click'],
  ['13 Tốc độ 50%', SEL('#spdBtn1'), 'click'],
  ['14 Tốc độ 75%', SEL('#spdBtn2'), 'click'],
  ['15 Tốc độ 100%', SEL('#spdBtn3'), 'click'],
  ['16 Tốc độ 150%', SEL('#spdBtn4'), 'click'],
  ['17 Tốc độ 200%', SEL('#spdBtn5'), 'click'],
  ['18 Tốc độ + ▶', SEL(`[onclick="cmd('speed_up')"]`), 'click'],
  ['19 ĐẶT GỐC (SET HOME 90°)', SEL(`.btn[onclick="cmd('set_home')"]`), 'click'],
  ['20 HIỆU CHUẨN (CAL ZERO)', SEL(`.btn[onclick="cmd('cal_zero')"]`), 'click'],
  ['21 XÓA CALIB VỀ 0', SEL(`[onclick="cmd('reset_cal')"]`), 'click'],
  ['22 Biểu đồ: Điện áp', SEL('#mpillV'), 'click'],
  ['23 Biểu đồ: Dòng điện', SEL('#mpillI'), 'click'],
  ['24 Biểu đồ: Công suất', SEL('#mpillP'), 'click'],
  ['25 Biểu đồ: Pin PV', SEL('#cpillPV'), 'click'],
  ['26 Biểu đồ: Ắc quy', SEL('#cpillBat'), 'click'],
  ['27 Biểu đồ: Cả hai', SEL('#cpillBoth'), 'click'],
  ['28 Ngưỡng quạt -', SEL(`[onclick="cmd('fan_thresh_down')"]`), 'click'],
  ['29 Ngưỡng quạt +', SEL(`[onclick="cmd('fan_thresh_up')"]`), 'click'],
];

async function run(path) {
  await cdp('Page.navigate', { url: BASE + path }); await sleep(1800);
  const out = [];
  for (const [name, sel, act] of STEPS) {
    await reset();
    const exists = await js(`!!(${sel})`);
    if (!exists) { out.push([name, 'KHÔNG TÌM THẤY NÚT', '']); continue; }
    if (act === 'click') await js(`${sel}.click()`);
    else {
      await js(`${sel}.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}))`);
      await sleep(act === 'hold' ? 700 : 80);
      await js(`${sel}.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,cancelable:true}))`);
    }
    await sleep(350);
    const cmds = (await log()).map(x => x.c + (x.val ? '=' + x.val : '')).join(', ') || '(không gửi lệnh)';
    const cls = name.includes('Biểu đồ') ? await js(`${sel}.className`) : '';
    out.push([name, cmds, cls]);
  }
  return out;
}

await connect();
await cdp('Page.enable'); await cdp('Runtime.enable');
await cdp('Emulation.setDeviceMetricsOverride', { width: 1366, height: 900, deviceScaleFactor: 1, mobile: false });
const oldR = await run('/legacy');
const newR = await run('/');

let fail = 0;
console.log('\n# | Nút | Giao diện CŨ gửi | Giao diện MỚI gửi | Kết quả');
for (let i = 0; i < STEPS.length; i++) {
  const same = oldR[i][1] === newR[i][1] && oldR[i][2] === newR[i][2];
  if (!same) fail++;
  console.log(`${STEPS[i][0]} | ${oldR[i][1]}${oldR[i][2] ? ' [' + oldR[i][2] + ']' : ''} | ${newR[i][1]}${newR[i][2] ? ' [' + newR[i][2] + ']' : ''} | ${same ? 'GIỐNG' : '*** KHÁC ***'}`);
}

// Kiểm tra tab, lỗi JS, ảnh chụp
const tabs = ['dash', 'measure', 'graph', 'tracking', 'device', 'setting'];
const tabRes = [];
for (const vp of [{ n: 'desktop', w: 1366, h: 900, m: false }, { n: 'mobile', w: 390, h: 844, m: true }]) {
  await cdp('Emulation.setDeviceMetricsOverride', { width: vp.w, height: vp.h, deviceScaleFactor: vp.m ? 2 : 1, mobile: vp.m });
  await cdp('Page.navigate', { url: BASE + '/' }); await sleep(2200);
  for (const t of tabs) {
    await js(`document.querySelector('.tab[data-tab="${t}"]').click()`); await sleep(500);
    const vis = await js(`document.getElementById('page-${t}').offsetParent!==null`);
    const hscroll = await js(`document.documentElement.scrollWidth>window.innerWidth+1`);
    tabRes.push(`${vp.n}/${t}: ${vis ? 'hiển thị' : 'ẨN!'}${hscroll ? ' – CÓ CUỘN NGANG!' : ''}`);
    if (!vis || hscroll) fail++;
    if (SHOTS) {
      mkdirSync(SHOTS, { recursive: true });
      const s = await cdp('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width: vp.w, height: Math.min(await js('document.documentElement.scrollHeight'), 2600), scale: 1 } });
      writeFileSync(`${SHOTS}/${vp.n}_${t}.png`, Buffer.from(s.result.data, 'base64'));
    }
  }
}
console.log('\nTAB / RESPONSIVE:\n  ' + tabRes.join('\n  '));
console.log('\nLỖI JAVASCRIPT: ' + (jsErrors.length ? jsErrors.join(' | ') : 'không có'));
fail += jsErrors.length;
console.log(`\nKẾT QUẢ: ${fail === 0 ? 'ĐẠT – mọi nút gửi đúng lệnh như giao diện cũ' : fail + ' mục KHÔNG ĐẠT'}`);
ws.close(); proc.kill(); process.exit(fail ? 1 : 0);
