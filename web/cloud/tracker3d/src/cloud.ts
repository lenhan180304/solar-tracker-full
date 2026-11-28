/**
 * Mô hình 3D trên trang Tổng quan (bản CLOUD). Quay theo góc motor THẬT gửi từ ESP32:
 *   motor1Angle (M1, trục ngang, 90 = tấm pin nằm ngang) -> elevation
 *   motor2Angle (M2, trục đứng)                          -> azimuth
 * Nút "Mặt trời": bật = mặt trời thật theo dữ liệu thời tiết (Open-Meteo qua ESP32: vĩ độ/kinh độ, giờ mọc/lặn);
 *   ngoài giờ mọc–lặn thì trời tối và không có mặt trời. Tắt = không có mặt trời, ánh sáng đều.
 * Bọc hàm render(d) có sẵn của giao diện gốc (không đổi logic gốc). Dựng lại: xem README.md.
 */
import { TrackerScene } from './three/TrackerScene';
import { sceneAzimuth, solarPosition } from './lib/solar';

type Data = {
  motor1Angle?: unknown; motor2Angle?: unknown;
  lat?: unknown; lon?: unknown; sunrise?: unknown; sunset?: unknown; wxOK?: unknown;
};

const TZ_MIN = 7 * 60; // firmware lấy giờ mọc/lặn theo Asia/Bangkok (UTC+7)
const LS_KEY = 'st3dSun';
const DIRS = ['Bắc', 'Đông Bắc', 'Đông', 'Đông Nam', 'Nam', 'Tây Nam', 'Tây', 'Tây Bắc'];

const host = document.getElementById('dash3d');
const sub = document.getElementById('d3Sub');
const sunBtn = document.getElementById('d3Sun');
const sunInfo = document.getElementById('d3SunInfo');

if (host) {
  let scene: TrackerScene | null = null;
  let failed = false;
  let first = true;
  let sunOn = true;
  try { sunOn = localStorage.getItem(LS_KEY) !== '0'; } catch { /* trình duyệt chặn bộ nhớ: mặc định bật */ }
  const wx = { lat: 10.8, lon: 106.7, sr: -1, ss: -1, ok: false };
  let pathKey = '';

  const hhmm = (v: unknown) => {
    const r = /^(\d{1,2}):(\d{2})$/.exec(String(v ?? ''));
    return r ? +r[1] * 60 + +r[2] : -1;
  };
  const fmt = (m: number) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
  const localMin = (ms: number) => (((Math.floor(ms / 60000) + TZ_MIN) % 1440) + 1440) % 1440;

  const paintButton = () => {
    if (!sunBtn) return;
    sunBtn.setAttribute('aria-pressed', String(sunOn));
    sunBtn.textContent = sunOn ? 'Mặt trời: bật' : 'Mặt trời: tắt';
  };

  /** Đặt mặt trời theo giờ hiện tại + dữ liệu thời tiết. Gọi khi có bản tin mới và mỗi 20 s. */
  const applySun = () => {
    paintButton();
    if (!scene) return;
    if (!sunOn) {
      scene.setSunEnabled(false);
      host.classList.remove('night');
      if (sunInfo) sunInfo.textContent = 'Mặt trời đang tắt';
      return;
    }
    const now = Date.now();
    const p = solarPosition(new Date(now), wx.lat, wx.lon);
    const nowMin = localMin(now);
    const known = wx.sr >= 0 && wx.ss > wx.sr;
    const day = known ? nowMin >= wx.sr && nowMin < wx.ss : p.elevation > 0;
    const el = day ? Math.max(p.elevation, 0.5) : Math.min(p.elevation, -6); // giờ mọc/lặn của API quyết định ngày/đêm
    scene.setSunEnabled(true);
    scene.setSun(sceneAzimuth(p.azimuth), el);
    host.classList.toggle('night', !day);

    // quỹ đạo nét đứt = đường đi thật của mặt trời hôm nay (tính lại khi sang ngày mới hoặc đổi vị trí)
    const dayStart = now - nowMin * 60000;
    const key = `${Math.round(dayStart / 86400000)}|${wx.lat}|${wx.lon}`;
    if (key !== pathKey) {
      pathKey = key;
      const pts = [];
      for (let m = 0; m <= 1440; m += 10) {
        const q = solarPosition(new Date(dayStart + m * 60000), wx.lat, wx.lon);
        pts.push({ azimuth: sceneAzimuth(q.azimuth), elevation: q.elevation });
      }
      scene.setSunPath(pts);
    }

    if (sunInfo) {
      const rs = known ? ` · mọc ${fmt(wx.sr)} · lặn ${fmt(wx.ss)}` : ' · chưa có dữ liệu thời tiết, tính theo vị trí';
      sunInfo.textContent = day
        ? `Mặt trời cao ${el.toFixed(0)}°, hướng ${DIRS[Math.round(p.azimuth / 45) % 8]} (${p.azimuth.toFixed(0)}°)${rs}`
        : `Ban đêm${rs}`;
    }
  };

  const ensure = (): TrackerScene | null => {
    if (scene || failed) return scene;
    try {
      scene = new TrackerScene(host);
      scene.setOptions({ grid: true, axes: false, lighting: true });
      host.classList.add('ready');
      (window as unknown as { tracker3d: TrackerScene }).tracker3d = scene; // để kiểm thử / gỡ lỗi: tracker3d.getCurrent()
      applySun();
    } catch (e) {
      failed = true; // máy không hỗ trợ WebGL: giữ dòng chữ thay cho mô hình
      host.classList.add('nogl');
      console.warn('3D model disabled:', e);
    }
    return scene;
  };

  const show = (d: Data) => {
    const lat = Number(d.lat), lon = Number(d.lon);
    if (Number.isFinite(lat) && Number.isFinite(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180) { wx.lat = lat; wx.lon = lon; }
    if (d.sunrise !== undefined) wx.sr = hhmm(d.sunrise);
    if (d.sunset !== undefined) wx.ss = hhmm(d.sunset);
    wx.ok = !!d.wxOK;

    const m1 = Number(d.motor1Angle);
    const m2 = Number(d.motor2Angle);
    if (!Number.isFinite(m1) || !Number.isFinite(m2)) return;
    if (sub) sub.textContent = `M1 nghiêng ${m1.toFixed(1)}° · M2 xoay ${m2.toFixed(1)}°`;
    const s = ensure();
    if (!s) return;
    if (first) {
      s.snapTo(m2, m1); // lần đầu: đặt thẳng vào góc thật, không quay từ vị trí 90/90
      first = false;
    } else {
      s.setTarget(m2, m1);
    }
    applySun();
  };

  sunBtn?.addEventListener('click', () => {
    sunOn = !sunOn;
    try { localStorage.setItem(LS_KEY, sunOn ? '1' : '0'); } catch { /* bỏ qua */ }
    applySun();
  });
  paintButton();
  setInterval(applySun, 20000);

  const w = window as unknown as { render?: (...a: unknown[]) => unknown };
  const prev = w.render;
  if (typeof prev === 'function') {
    w.render = function (this: unknown, ...args: unknown[]) {
      const r = prev.apply(this, args);
      try {
        if (args[0]) show(args[0] as Data);
      } catch {
        /* lỗi mô hình không được làm hỏng giao diện chính */
      }
      return r;
    };
  }
}
