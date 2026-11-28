#pragma once
#include <Arduino.h>
#include <WebServer.h>
#include <ArduinoJson.h>

extern WebServer server;
void sendState(uint8_t client);

void setupWebServerRoutes() {
server.on("/", HTTP_GET, []() {

    const char* html = R"rawliteral(

<!doctype html>

<html lang="vi">

<head>

<meta charset="utf-8">

<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">

<title>Solar Tracker - ESP32 IoT MPPT</title>

<style>

:root{

  --bg:#fbfaf8;--panel:#ffffff;--panel2:#f8f6f1;--line:#eae6df;--line-sub:#f2efe9;

  --orange:#f95738;--amber:#fca311;--green:#10b981;--blue:#2563eb;--red:#dc2626;

  --muted:#7c828d;--text:#1c2026;--shadow:0 4px 18px rgba(35,30,20,0.04);

}

*{box-sizing:border-box}

html,body{margin:0;min-height:100%;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;background:var(--bg);color:var(--text)}

body{overflow-x:hidden}

.wrap{max-width:1220px;margin:auto;padding:0 24px 42px}

header{height:68px;margin:0 -24px 0;padding:0 24px;display:flex;align-items:center;gap:14px;background:var(--panel);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:10;box-shadow:0 2px 10px rgba(0,0,0,0.02)}

.logo{width:38px;height:38px;border-radius:10px;display:grid;place-items:center;background:#fff3eb;color:var(--orange);font-size:22px}

.brand{font-weight:800;letter-spacing:1px;font-size:18px;color:var(--text)}

.subbrand{font-size:10px;letter-spacing:1px;color:var(--muted);margin-top:2px;font-weight:600}

.live{margin-left:auto;display:flex;align-items:center;gap:8px;font-size:11px;color:var(--green);font-weight:700;letter-spacing:.5px;background:#ecfdf5;padding:5px 12px;border-radius:20px;border:1px solid #d1fae5}

.dot{width:8px;height:8px;border-radius:50%;background:var(--green);box-shadow:0 0 0 3px rgba(16,185,129,.2)}

.hero{position:relative;padding:34px 0 22px}

.eyebrow{font-size:11px;letter-spacing:2px;color:var(--orange);font-weight:700;margin-bottom:8px}

.hero h1{font-size:32px;line-height:1.15;margin:0;letter-spacing:-.5px;color:var(--text);font-weight:800}

.sun{position:absolute;right:10px;top:20px;width:105px;height:105px;border-radius:50%;background:radial-gradient(circle,#fed7aa 0,#fff7ed 60%,rgba(255,255,255,0) 70%);display:grid;place-items:center;font-size:46px;color:var(--orange)}

.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:14px}

.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow)}

.metric{padding:18px 20px;min-height:140px;position:relative}

.label{font-size:11px;letter-spacing:.5px;color:var(--muted);font-weight:700;text-transform:uppercase}

.metric .value{font-size:28px;font-weight:800;margin-top:12px;letter-spacing:-.5px;color:var(--text)}

.unit{font-size:14px;color:var(--muted);font-weight:600}

.bar{height:5px;background:var(--line-sub);border-radius:6px;margin-top:16px;overflow:hidden}

.bar i{display:block;height:100%;border-radius:6px;background:var(--blue);width:0%;transition:width .3s}

.bar.yellow i{background:var(--amber)}

.bar.orange i{background:var(--orange)}

.bar.green i{background:var(--green)}

.ring{position:absolute;right:18px;bottom:18px;width:44px;height:44px;border-radius:50%;border:2px solid #fed7aa;background:#fffaf5;display:grid;place-items:center;color:var(--orange);font-size:11px;font-weight:800}

.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}

.section{padding:20px}

.section-title{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:800;letter-spacing:.5px;color:var(--text)}

.icon{color:var(--orange);font-size:16px}

.rows{margin-top:14px}

.row{display:flex;justify-content:space-between;align-items:center;padding:10px 0;border-bottom:1px solid var(--line-sub);font-size:13px;color:var(--muted);font-weight:600}

.row:last-child{border-bottom:0}

.status-ok{color:var(--green);font-weight:800;font-size:11px}

.status-warn{color:var(--amber);font-weight:800;font-size:11px}

.stat-num{font-weight:800;color:var(--orange);font-size:14px}

.axes{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:18px}

.axis{text-align:center;position:relative}

.axis-name{font-size:11px;color:var(--muted);font-weight:700;letter-spacing:.5px}

.angle{font-size:32px;font-weight:800;margin:6px 0;color:var(--text);letter-spacing:-.5px}

.angle small{font-size:16px;color:var(--muted);font-weight:600}

.trackbar{height:4px;background:var(--line-sub);position:relative;border-radius:6px;margin:12px 10px 0}

.ldr-grid{display:grid;grid-template-columns:1.1fr 0.9fr;gap:20px;margin-top:16px;align-items:center}

.ldr-compass{position:relative;height:185px;background:var(--panel2);border-radius:12px;border:1px solid var(--line);display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;overflow:hidden}

.cross-line{position:absolute;background:var(--line);z-index:1}

.cross-line.h{top:50%;left:0;right:0;height:1px}

.cross-line.v{left:50%;top:0;bottom:0;width:1px}

.ldr-quad{padding:10px 14px;display:flex;flex-direction:column;justify-content:center;position:relative;z-index:2}

.ldr-tag{font-size:10px;color:var(--orange);font-weight:700}

.ldr-val{font-size:18px;font-weight:800;color:var(--text);margin:2px 0}

.ldr-bar{height:4px;background:var(--line-sub);border-radius:4px;overflow:hidden}

.ldr-bar i{display:block;height:100%;background:linear-gradient(90deg,var(--amber),var(--orange));width:0%;transition:width .2s}

.sun-center{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:32px;height:32px;border-radius:50%;background:#ffffff;border:2px solid var(--orange);color:var(--orange);display:grid;place-items:center;font-size:15px;z-index:3;box-shadow:0 2px 8px rgba(249,87,56,.25)}

.badge-btn{border:none;padding:5px 12px;border-radius:20px;font-size:11px;font-weight:800;cursor:pointer;background:#ecfdf5;color:var(--green);border:1px solid #a7f3d0;transition:.15s}

.badge-btn.manual{background:#fffbeb;color:var(--amber);border-color:#fde68a}

.control{margin-top:14px;padding:20px}

.controls{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:14px}

.motor h3{font-size:11px;color:var(--muted);letter-spacing:.5px;font-weight:700;display:flex;justify-content:space-between;margin:0 0 10px}

.motor-state{color:var(--green);font-weight:800}

.buttons{display:flex;justify-content:center;gap:10px}

.btn{height:44px;min-width:68px;padding:0 16px;border-radius:10px;border:1px solid var(--line);background:#ffffff;color:var(--text);font-size:16px;font-weight:700;cursor:pointer;transition:.15s;box-shadow:0 1px 4px rgba(0,0,0,.03)}

.btn:hover{background:var(--panel2);border-color:#d5d0c8}

.btn:active{transform:scale(.97)}

.btn.stop{font-size:12px;color:var(--red);background:#fef2f2;border-color:#fecaca}

.btn.primary{color:var(--orange)}

.bottom{display:grid;grid-template-columns:1.35fr .65fr;gap:14px;margin-top:14px}

.chart{padding:20px}

.chart-top{display:flex;justify-content:space-between;align-items:center}

.chart-pills{display:flex;gap:5px;background:var(--panel2);padding:3px;border-radius:8px;border:1px solid var(--line)}

.cpill{padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;border:none;background:transparent;color:var(--muted);cursor:pointer;transition:.15s}

.cpill.active{background:#ffffff;color:var(--text);box-shadow:0 1px 4px rgba(0,0,0,.05)}

.chart canvas{width:100%;height:180px;display:block;margin-top:10px}

.legend{display:flex;gap:18px;font-size:11px;font-weight:700;color:var(--muted);margin-top:8px}

.legend span{display:flex;align-items:center;gap:6px}

.legend span:before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--orange)}

.legend .batDot:before{background:var(--green)}

.info{padding:20px}

.info .big{font-size:28px;font-weight:800;margin:12px 0;color:var(--text);letter-spacing:-.5px}

@media(max-width:880px){.metrics{grid-template-columns:repeat(2,1fr)}.sun{display:none}.bottom,.grid2,.controls,.ldr-grid{grid-template-columns:1fr}}

@media(max-width:520px){.metrics{grid-template-columns:1fr 1fr;gap:8px}.wrap{padding-left:12px;padding-right:12px}header{margin-left:-12px;margin-right:-12px;padding-left:12px;padding-right:12px}}

</style>

</head>

<body>

<div class="wrap">

<header>

  <div class="logo">☀</div>

  <div>

    <div class="brand">SOLAR TRACKER</div>

    <div class="subbrand">HỆ THỐNG ĐIỆN MẶT TRỜI THÔNG MINH</div>

  </div>

  <div class="live" style="margin-left:auto"><i class="dot"></i> ESP32 ONLINE</div>

  <button class="badge-btn" id="btnEstopHeader" onclick="cmd('estop_toggle')" style="background:#fee2e2;color:#dc2626;border-color:#fca5a5;padding:6px 14px;font-weight:800;font-size:11px">DỪNG KHẨN CẤP (E-STOP)</button>

</header>



<section class="hero">

  <div class="eyebrow">REAL-TIME ENERGY &amp; SOLAR TRACKING</div>

  <h1>Giám sát &amp; điều khiển<br>hệ thống bám hướng mặt trời</h1>

  <div class="sun">☀</div>

</section>



<div id="estopAlert" style="display:none;background:#fef2f2;border:2px solid #ef4444;color:#991b1b;padding:14px 20px;border-radius:12px;font-weight:800;font-size:14px;margin-bottom:16px;text-align:center">

  ⚠️ CẢNH BÁO: HỆ THỐNG ĐANG DỪNG KHẨN CẤP (EMERGENCY STOP)! TOÀN BỘ ĐỘNG CƠ VÀ THIẾT BỊ ĐÃ ĐƯỢC NGẮT AN TOÀN!

</div>



<section class="metrics">

  <div class="card metric">

    <div class="label">Điện áp pin mặt trời</div>

    <div class="value" id="pvV">-- <span class="unit">V</span></div>

    <div class="bar"><i id="pvVbar"></i></div>

  </div>

  <div class="card metric">

    <div class="label">Dòng điện</div>

    <div class="value" id="pvI">-- <span class="unit">A</span></div>

    <div class="bar yellow"><i id="pvIbar"></i></div>

  </div>

  <div class="card metric power">

    <div class="label">Công suất</div>

    <div class="value" id="pvP">-- <span class="unit">W</span></div>

    <div class="ring" id="powerRing">--%</div>

  </div>

  <div class="card metric">

    <div class="label">Ắc quy</div>

    <div class="value" id="batV">-- <span class="unit">V</span></div>

    <div class="bar green"><i id="batVbar"></i></div>

  </div>

</section>



<!-- CARD CẢM BIẾN ÁNH SÁNG 4 HƯỚNG MODULE LM393 -->

<section class="card section" style="margin-top:14px">

<div class="section-title"><span class="icon">☀</span> CẢM BIẾN ÁNH SÁNG 4 HƯỚNG (MODULE LM393 3 CHÂN) &amp; BÁM HƯỚNG MẶT TRỜI</div>

<div class="ldr-grid">

  <div class="ldr-compass">

    <div class="cross-line h"></div>

    <div class="cross-line v"></div>

    <div class="ldr-quad tl">

      <div class="ldr-tag">TL (GPIO 36)</div>

      <div class="ldr-val" id="ldrTL">--</div>

      <div class="ldr-bar"><i id="bTL"></i></div>

    </div>

    <div class="ldr-quad tr">

      <div class="ldr-tag">TR (GPIO 39)</div>

      <div class="ldr-val" id="ldrTR">--</div>

      <div class="ldr-bar"><i id="bTR"></i></div>

    </div>

    <div class="ldr-quad bl">

      <div class="ldr-tag">BL (GPIO 32)</div>

      <div class="ldr-val" id="ldrBL">--</div>

      <div class="ldr-bar"><i id="bBL"></i></div>

    </div>

    <div class="ldr-quad br">

      <div class="ldr-tag">BR (GPIO 33)</div>

      <div class="ldr-val" id="ldrBR">--</div>

      <div class="ldr-bar"><i id="bBR"></i></div>

    </div>

    <div class="sun-center" id="sunCenter">☀</div>

  </div>

  <div class="ldr-analysis">

    <div class="row"><span>Chế độ bám hướng</span><button class="badge-btn" id="modeBtn" onclick="toggleAuto()">AUTO TRACKING</button></div>

    <div class="row"><span>Trạng thái bám</span><span class="status-ok" id="trackStat">ĐANG THEO DÕI</span></div>

    <div class="row"><span>Sai lệch Trục X (EH)</span><span class="stat-num" id="dH">0</span></div>

    <div class="row"><span>Sai lệch Trục Y (EV)</span><span class="stat-num" id="dV">0</span></div>

    <div class="row"><span>Cường độ sáng TB</span><span class="stat-num" id="avgL">--</span></div>

    <div class="row"><span>Vùng trễ (Hysteresis)</span><span class="status-warn">&plusmn;0.03 ~ 0.05</span></div>

    <div class="row"><span>Hiệu chuẩn LDR (Cân bằng)</span><button class="badge-btn" onclick="cmd('cal_zero')" style="background:#fff7ed;color:var(--orange);border-color:#fed7aa">⚖ CALIBRATE ZERO</button></div>

    <div class="row"><span>Gốc cơ khí (Đặt 90°)</span><button class="badge-btn manual" onclick="cmd('set_home')">⌂ SET HOME (90°)</button></div>

  </div>

</div>

</section>



<section class="grid2">

<div class="card section">

  <div class="section-title"><span class="icon">◉</span> TRẠNG THÁI HỆ THỐNG</div>

  <div class="rows">

    <div class="row"><span>ESP32</span><span class="status-ok" id="espStatus">ONLINE</span></div>

    <div class="row"><span>DRIVER MOTOR</span><span class="status-ok" id="drvStatus" style="font-weight:700">TMC2208 & A4988 (SLEEP)</span></div>

    <div class="row"><span>INA219 PV</span><span id="pvStatus" class="status-ok">CONNECTED</span></div>

    <div class="row"><span>INA219 BATTERY</span><span id="batStatus" class="status-warn">NOT FOUND</span></div>

    <div class="row"><span>CHẾ ĐỘ HỆ THỐNG</span><button class="badge-btn" id="modeBtnTop" onclick="toggleAuto()">AUTO</button></div>

    <div class="row"><span>PIN MẶT TRỜI</span><span class="status-ok" id="solarState">ĐANG GIÁM SÁT</span></div>

  </div>

</div>

<div class="card section">

  <div class="section-title"><span class="icon">◇</span> VỊ TRÍ CƠ CẤU HAI TRỤC</div>

  <div class="axes">

    <div class="axis"><div class="axis-name">MOTOR 1 (TRỤC X)</div><div class="angle"><span id="a1">--</span><small>°</small></div><div class="trackbar"></div></div>

    <div class="axis"><div class="axis-name">MOTOR 2 (TRỤC Y)</div><div class="angle"><span id="a2">--</span><small>°</small></div><div class="trackbar"></div></div>

  </div>

</div>

</section>



<section class="card control">

  <div class="section-title"><span class="icon">⌁</span> ĐIỀU KHIỂN CƠ CẤU THỦ CÔNG</div>

  <div class="controls">

    <div class="motor">

      <h3>MOTOR 1 (TRỤC X) <span class="motor-state" id="m1">STOP</span></h3>

      <div class="buttons">

        <button class="btn primary" id="btnM1L" title="Nhấn 1 lần: -10° | Giữ: Quay nhanh liên tục">◀ 10°</button>

        <button class="btn stop" onclick="cmd('stop')">STOP</button>

        <button class="btn primary" id="btnM1R" title="Nhấn 1 lần: +10° | Giữ: Quay nhanh liên tục">10° ▶</button>

      </div>

    </div>

    <div class="motor">
      <h3>MOTOR 2 (TRỤC Y) <span class="motor-state" id="m2">STOP</span></h3>
      <div class="buttons">
        <button class="btn primary" id="btnM2L" title="Nhấn 1 lần: -10° | Giữ: Quay nhanh liên tục">◀ 10°</button>
        <button class="btn stop" onclick="cmd('stop')">STOP</button>
        <button class="btn primary" id="btnM2R" title="Nhấn 1 lần: +10° | Giữ: Quay nhanh liên tục">10° ▶</button>
      </div>
    </div>

  </div>

  <div style="margin-top:16px;padding:12px 16px;background:var(--panel2);border-radius:10px;border:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px">

    <div style="display:flex;align-items:center;gap:8px">

      <span class="icon" style="font-size:16px">⚡</span>

      <span style="font-size:12px;font-weight:700;color:var(--text)">TỐC ĐỘ XOAY ĐỘNG CƠ:</span>

      <span id="speedBadge" style="font-size:11px;font-weight:800;color:var(--orange);background:#fff7ed;padding:3px 10px;border-radius:12px;border:1px solid #fed7aa">MỨC 3 (100% - CHUẨN)</span>

    </div>

    <div style="display:flex;align-items:center;gap:6px">

      <button class="btn" style="min-width:36px;height:34px;font-size:14px;padding:0 10px" onclick="cmd('speed_down')" title="Giảm tốc độ">◀ -</button>

      <div style="display:flex;gap:4px">

        <button class="badge-btn" id="spdBtn1" onclick="setSpeed(1)" style="padding:4px 8px">50%</button>

        <button class="badge-btn" id="spdBtn2" onclick="setSpeed(2)" style="padding:4px 8px">75%</button>

        <button class="badge-btn" id="spdBtn3" onclick="setSpeed(3)" style="padding:4px 8px">100%</button>

        <button class="badge-btn" id="spdBtn4" onclick="setSpeed(4)" style="padding:4px 8px">150%</button>

        <button class="badge-btn" id="spdBtn5" onclick="setSpeed(5)" style="padding:4px 8px">200%</button>

      </div>

      <button class="btn" style="min-width:36px;height:34px;font-size:14px;padding:0 10px" onclick="cmd('speed_up')" title="Tăng tốc độ">+ ▶</button>

    </div>

  </div>

  <div style="margin-top:14px;padding-top:14px;border-top:1px solid var(--line-sub);display:flex;gap:12px;flex-wrap:wrap;justify-content:center">

    <button class="btn" style="color:var(--blue);font-size:12px;display:flex;align-items:center;gap:6px" onclick="cmd('set_home')">⌖ ĐẶT GỐC (SET HOME 90°)</button>

    <button class="btn" style="color:var(--orange);font-size:12px;display:flex;align-items:center;gap:6px" onclick="cmd('cal_zero')">⚖ HIỆU CHUẨN CÂN BẰNG (CAL ZERO)</button>

    <button class="btn" style="color:var(--text-sub);font-size:12px;display:flex;align-items:center;gap:6px" onclick="cmd('reset_cal')">↺ XÓA CALIB VỀ 0</button>

  </div>

</section>



<section class="bottom">

  <div class="card chart">

    <div class="chart-top" style="flex-wrap:wrap;gap:10px">

      <div class="section-title"><span class="icon">⌁</span> <span id="chartTitle">GIÁM SÁT CÔNG SUẤT THỜI GIAN THỰC (W)</span></div>

      <div style="display:flex;gap:8px;flex-wrap:wrap">

        <div class="chart-pills">

          <button class="cpill active" id="mpillP" onclick="setChartMetric('power')">Công suất (W)</button>

          <button class="cpill" id="mpillV" onclick="setChartMetric('volt')">Điện áp (V)</button>

          <button class="cpill" id="mpillI" onclick="setChartMetric('curr')">Dòng điện (A)</button>

        </div>

        <div class="chart-pills">

          <button class="cpill" id="cpillPV" onclick="setChartChannel('pv')">Pin PV</button>

          <button class="cpill" id="cpillBat" onclick="setChartChannel('bat')">Ắc quy</button>

          <button class="cpill active" id="cpillBoth" onclick="setChartChannel('both')">Cả hai</button>

        </div>

      </div>

    </div>

    <div class="legend">

      <span id="legPV">Công suất PV (W)</span>

      <span id="legBat" class="batDot">Công suất Ắc quy (W)</span>

    </div>

    <canvas id="chart"></canvas>

  </div>

  <div class="card info">

    <div class="section-title"><span class="icon">◇</span> THÔNG TIN KẾT NỐI &amp; MÔI TRƯỜNG</div>

    <div class="big" id="ip">192.168.4.1</div>

    <div class="row"><span>Wi-Fi AP</span><span class="status-ok">SOLAR_TRACKER</span></div>

    <div class="row"><span>Nhiệt độ (DHT11)</span><span class="status-ok" id="dhtT">-- °C</span></div>

    <div class="row"><span>Độ ẩm (DHT11)</span><span class="status-ok" id="dhtH">-- %</span></div>

    <div class="row"><span>Quạt Tản Nhiệt (Relay 5V)</span><span class="status-ok" id="fanStatus">TẮT</span></div>

    <div class="row"><span>Ngưỡng Bật Quạt</span><span style="display:flex;align-items:center;gap:6px"><button class="btn" style="padding:2px 8px;font-size:12px;cursor:pointer" onclick="cmd('fan_thresh_down')">-</button><b id="fanThreshVal" style="color:var(--orange);min-width:55px;text-align:center">38.0 °C</b><button class="btn" style="padding:2px 8px;font-size:12px;cursor:pointer" onclick="cmd('fan_thresh_up')">+</button></span></div>

    <div class="row"><span>PV Energy (Wh)</span><span class="status-ok" id="pvWh">-- Wh</span></div>

    <div class="row"><span>Battery SOC</span><span class="status-ok" id="batSOC">-- %</span></div>

  </div>

</section>



</div>



<script>

let chartMetric = 'power';

let chartChannel = 'both';

const histPV_P = [], histPV_V = [], histPV_I = [];

const histBat_P = [], histBat_V = [], histBat_I = [];

function f(x,n){return Number(x||0).toFixed(n)}

function bar(id,v,max){const el=document.getElementById(id);if(el)el.style.width=Math.max(2,Math.min(100,Number(v||0)/max*100))+'%'}



function setChartMetric(m) {

  chartMetric = m;

  document.getElementById('mpillP').className = 'cpill' + (m === 'power' ? ' active' : '');

  document.getElementById('mpillV').className = 'cpill' + (m === 'volt' ? ' active' : '');

  document.getElementById('mpillI').className = 'cpill' + (m === 'curr' ? ' active' : '');

  updateChartHeaders();

  drawChart();

}



function setChartChannel(c) {

  chartChannel = c;

  document.getElementById('cpillPV').className = 'cpill' + (c === 'pv' ? ' active' : '');

  document.getElementById('cpillBat').className = 'cpill' + (c === 'bat' ? ' active' : '');

  document.getElementById('cpillBoth').className = 'cpill' + (c === 'both' ? ' active' : '');

  updateChartHeaders();

  drawChart();

}



function updateChartHeaders() {

  const mName = (chartMetric === 'power') ? 'CÔNG SUẤT' : ((chartMetric === 'volt') ? 'ĐIỆN ÁP' : 'DÒNG ĐIỆN');

  const unit = (chartMetric === 'power') ? 'W' : ((chartMetric === 'volt') ? 'V' : 'A');

  document.getElementById('chartTitle').textContent = 'GIÁM SÁT ' + mName + ' THỜI GIAN THỰC (' + unit + ')';

  document.getElementById('legPV').textContent = mName + ' PV (' + unit + ')';

  document.getElementById('legBat').textContent = mName + ' Ắc quy (' + unit + ')';

  document.getElementById('legPV').style.display = (chartChannel === 'bat') ? 'none' : 'flex';

  document.getElementById('legBat').style.display = (chartChannel === 'pv') ? 'none' : 'flex';

}



function drawChart(){

  const c=document.getElementById('chart');

  if(!c)return;

  const r=c.getBoundingClientRect(),d=devicePixelRatio||1;

  c.width=r.width*d;c.height=180*d;

  const x=c.getContext('2d');

  x.scale(d,d);

  const w=r.width,h=180;

  x.clearRect(0,0,w,h);



  const arrPV = (chartMetric === 'power') ? histPV_P : ((chartMetric === 'volt') ? histPV_V : histPV_I);

  const arrBat = (chartMetric === 'power') ? histBat_P : ((chartMetric === 'volt') ? histBat_V : histBat_I);

  const unit = (chartMetric === 'power') ? 'W' : ((chartMetric === 'volt') ? 'V' : 'A');



  let defaultMax = (chartMetric === 'power') ? 25 : ((chartMetric === 'volt') ? 24 : 3.0);

  let maxVal = defaultMax;

  if (chartChannel !== 'bat') arrPV.forEach(v => { if (v > maxVal) maxVal = v; });

  if (chartChannel !== 'pv') arrBat.forEach(v => { if (v > maxVal) maxVal = v; });

  maxVal = Math.ceil(maxVal * 1.15 * 10) / 10;



  // Lưới ngang và nhãn trục Y

  x.strokeStyle='#eae6df';

  x.lineWidth=1;

  x.fillStyle='#94a3b8';

  x.font='10px -apple-system,BlinkMacSystemFont,sans-serif';

  for(let i=0;i<4;i++){

    let y=15 + i*(h-35)/3;

    let val=maxVal - i*(maxVal/3);

    x.beginPath();x.moveTo(42,y);x.lineTo(w,y);x.stroke();

    x.fillText(f(val, chartMetric === 'curr' ? 1 : 0) + unit, 2, y + 3);

  }



  function line(a,col){

    if(a.length<2)return;

    x.strokeStyle=col;

    x.lineWidth=2.4;

    x.beginPath();

    a.forEach((v,i)=>{

      let xx=42 + i*(w-52)/(59);

      let yy=(h-20)-(Math.min(maxVal,Math.max(0,v))/maxVal)*(h-35);

      i?x.lineTo(xx,yy):x.moveTo(xx,yy);

    });

    x.stroke();

  }



  if (chartChannel === 'pv' || chartChannel === 'both') {

    line(arrPV, '#f95738');

  }

  if (chartChannel === 'bat' || chartChannel === 'both') {

    line(arrBat, '#10b981');

  }

}



async function load(){

  try{

    let r=await fetch('/api/data',{cache:'no-store'}),d=await r.json();

    let pv=Number(d.solarVoltage)||0,pi=Number(d.solarCurrent)||0,pp=Number(d.solarPower)||0,bv=Number(d.batteryVoltage)||0,bi=Number(d.batteryCurrent)||0,bp=Number(d.batteryPower)||0;

    let se=Number(d.solarEnergy)||0,bsoc=Number(d.batterySOC)||0;



    document.getElementById('pvV').innerHTML=f(pv,2)+' <span class="unit">V</span>';

    document.getElementById('pvI').innerHTML=f(pi,2)+' <span class="unit">A</span>';

    document.getElementById('pvP').innerHTML=f(pp,2)+' <span class="unit">W</span>';

    document.getElementById('batV').innerHTML=f(bv,2)+' <span class="unit">V</span>';



    let pwe=document.getElementById('pvWh');if(pwe)pwe.textContent=f(se,2)+' Wh';

    let bse=document.getElementById('batSOC');if(bse)bse.textContent=bsoc+' %';

    let dt=document.getElementById('dhtT');if(dt)dt.textContent=(d.dhtOK?f(d.temp,1)+' °C':'--.- °C');

    let dh=document.getElementById('dhtH');if(dh)dh.textContent=(d.dhtOK?f(d.humi,1)+' %':'--.- %');

    document.getElementById('a1').textContent=f(d.motor1Angle,1);

    document.getElementById('a2').textContent=f(d.motor2Angle,1);

    document.getElementById('m1').textContent=d.motor1State;

    document.getElementById('m2').textContent=d.motor2State;

    document.getElementById('ip').textContent=d.ip;



    document.getElementById('pvStatus').textContent=d.inaPV?'CONNECTED':'NOT FOUND';

    document.getElementById('pvStatus').className=d.inaPV?'status-ok':'status-warn';

    document.getElementById('batStatus').textContent=d.inaBattery?'CONNECTED':'NOT FOUND';

    document.getElementById('batStatus').className=d.inaBattery?'status-ok':'status-warn';



    let ds=document.getElementById('drvStatus');

    if(ds){

      if(d.driversEnabled){

        if(d.motor1Running || d.motor2Running){

          ds.textContent='HOẠT ĐỘNG (ACTIVE)';

          ds.className='status-warn';

        } else {

          ds.textContent='SẴN SÀNG (HOLD)';

          ds.className='status-ok';

        }

      } else {

        ds.textContent='SLEEP (MÁT LẠNH)';

        ds.className='status-ok';

      }

    }



    bar('pvVbar',pv,24);bar('pvIbar',pi,2);bar('batVbar',bv,14);

    let pct=Math.round(Math.min(100,pp/30*100));

    document.getElementById('powerRing').textContent=pct+'%';



    // 4 Cảm biến LDR

    document.getElementById('ldrTL').textContent=d.ldrTL;

    document.getElementById('ldrTR').textContent=d.ldrTR;

    document.getElementById('ldrBL').textContent=d.ldrBL;

    document.getElementById('ldrBR').textContent=d.ldrBR;

    bar('bTL',d.ldrTL,4095);bar('bTR',d.ldrTR,4095);bar('bBL',d.ldrBL,4095);bar('bBR',d.ldrBR,4095);

    let elH=document.getElementById('dH');if(elH)elH.textContent=(d.errorH!==undefined)?((d.errorH>0?'+':'')+d.errorH.toFixed(2)):((d.diffH>0?'+':'')+d.diffH+'%');
    let elV=document.getElementById('dV');if(elV)elV.textContent=(d.errorV!==undefined)?((d.errorV>0?'+':'')+d.errorV.toFixed(2)):((d.diffV>0?'+':'')+d.diffV+'%');

    document.getElementById('avgL').textContent=d.avgLight;



    // Nút chế độ

    let mb=document.getElementById('modeBtn'),mbt=document.getElementById('modeBtnTop');

    if(d.autoMode){

      if(mb){mb.textContent='AUTO TRACKING';mb.className='badge-btn';}

      if(mbt){mbt.textContent='AUTO';mbt.className='badge-btn';}

    }else{

      if(mb){mb.textContent='MANUAL MODE';mb.className='badge-btn manual';}

      if(mbt){mbt.textContent='MANUAL';mbt.className='badge-btn manual';}

    }



    // Trạng thái bám

    let ts=document.getElementById('trackStat');

    if(d.trackStatus.includes('Pmax') || d.trackStatus==='LOCKED' || d.trackStatus==='MPPT LOCKED'){

      ts.textContent='ĐÃ BÁM ĐỈNH P_MAX (MPPT)';

      ts.className='status-ok';

    } else if(d.trackStatus.includes('P&O')){

      ts.textContent='MPPT ĐANG DÒ CÔNG SUẤT';

      ts.className='status-warn';

    } else if(d.trackStatus.includes('COARSE') || d.trackStatus==='TRACKING'){

      ts.textContent='LDR ĐỊNH HƯỚNG QUANG HỌC';

      ts.className='status-warn';

    } else if(d.trackStatus==='LDR LOCKED' || d.trackStatus==='LDR ALIGNED'){

      ts.textContent='ĐÃ CÂN BẰNG QUANG HỌC LDR';

      ts.className='status-ok';

    } else if(d.trackStatus.includes('RETURNING') || d.trackStatus.includes('0°')){

      ts.textContent='ĐANG TRỞ VỀ 0° (BAN ĐÊM)';

      ts.className='status-warn';

    } else if(d.trackStatus==='NIGHT'){

      ts.textContent='TRỜI TỐI (NGHỈ)';

      ts.className='status-warn';

    } else {

      ts.textContent=d.trackStatus;

      ts.className='status-ok';

    }



    // Cập nhật giao diện tốc độ động cơ

    let sb=document.getElementById('speedBadge');

    if(sb && d.speedText) sb.textContent='MỨC '+d.speedLevel+' ('+d.speedText+')';

    for(let i=1;i<=5;i++){

      let b=document.getElementById('spdBtn'+i);

      if(b){

        if(d.speedLevel===i){

          b.style.background='#f95738';

          b.style.color='#ffffff';

          b.style.borderColor='#ea580c';

        } else {

          b.style.background='#ffffff';

          b.style.color='var(--text)';

          b.style.borderColor='var(--line)';

        }

      }

    }

    // Cập nhật trạng thái Quạt tản nhiệt & Ngưỡng nhiệt độ

    let fst = document.getElementById('fanStatus');

    if(fst) {

      fst.textContent = d.fanState ? 'BẬT (ĐANG CHẠY)' : 'TẮT (NGẮT)';

      fst.className = d.fanState ? 'status-warn' : 'status-ok';

    }

    let fth = document.getElementById('fanThreshVal');

    if(fth) fth.textContent = Number(d.fanThresh||38).toFixed(1) + ' °C';



    // Cập nhật cảnh báo dừng khẩn cấp (E-Stop)

    let esAlert = document.getElementById('estopAlert');

    if(esAlert) esAlert.style.display = d.eStop ? 'block' : 'none';



    let btnEs = document.getElementById('btnEstopHeader');

    if(btnEs) {

      if(d.eStop){

        btnEs.textContent = '⚠️ ĐANG E-STOP (BẤM ĐỂ MỞ)';

        btnEs.style.background = '#dc2626';

        btnEs.style.color = '#ffffff';

      } else {

        btnEs.textContent = 'DỪNG KHẨN CẤP (E-STOP)';

        btnEs.style.background = '#fee2e2';

        btnEs.style.color = '#dc2626';

      }

    }



    histPV_P.push(pp); histPV_V.push(pv); histPV_I.push(pi);

    histBat_P.push(bp); histBat_V.push(bv); histBat_I.push(bi);

    if(histPV_P.length>60){

      histPV_P.shift(); histPV_V.shift(); histPV_I.shift();

      histBat_P.shift(); histBat_V.shift(); histBat_I.shift();

    }

    drawChart();

  }catch(e){

    document.getElementById('espStatus').textContent='OFFLINE';

    document.getElementById('espStatus').className='status-warn';

  }

}



function cmd(c){fetch('/cmd?c='+encodeURIComponent(c),{cache:'no-store'}).then(load).catch(()=>{})}

function setSpeed(v){fetch('/cmd?c=speed_set&val='+v,{cache:'no-store'}).then(load).catch(()=>{})}

function toggleAuto(){fetch('/cmd?c=auto_toggle',{cache:'no-store'}).then(load).catch(()=>{})}



function bindMotorBtn(id, cmdStep, cmdHold) {

  const el = document.getElementById(id);

  if (!el) return;

  let timer = null, isHolding = false;



  const onDown = (e) => {

    e.preventDefault();

    isHolding = false;

    timer = setTimeout(() => {

      isHolding = true;

      cmd(cmdHold);

    }, 350);

  };



  const onUp = (e) => {

    e.preventDefault();

    clearTimeout(timer);

    if (isHolding) {

      isHolding = false;

      cmd('stop');

    } else {

      cmd(cmdStep);

    }

  };



  el.addEventListener('mousedown', onDown);

  el.addEventListener('mouseup', onUp);

  el.addEventListener('mouseleave', () => {

    if (timer) clearTimeout(timer);

    if (isHolding) {

      isHolding = false;

      cmd('stop');

    }

  });

  el.addEventListener('touchstart', onDown, {passive:false});

  el.addEventListener('touchend', onUp, {passive:false});

  el.addEventListener('touchcancel', onUp, {passive:false});

}



bindMotorBtn('btnM1L', 'm1_left', 'm1_left_hold');

bindMotorBtn('btnM1R', 'm1_right', 'm1_right_hold');

bindMotorBtn('btnM2L', 'm2_left', 'm2_left_hold');
bindMotorBtn('btnM2R', 'm2_right', 'm2_right_hold');
bindMotorBtn('btnM2U', 'm2_right', 'm2_right_hold');
bindMotorBtn('btnM2D', 'm2_left', 'm2_left_hold');



window.addEventListener('resize',drawChart);

load();

setInterval(load,1000);

</script>

</body></html>)rawliteral";

    server.send(200, "text/html; charset=utf-8", html);

  });



  server.on("/api/data", HTTP_GET, []() {

    JsonDocument doc;

    doc["solarVoltage"] = solarVoltage;

    doc["solarCurrent"] = solarCurrent;

    doc["solarPower"] = solarPower;



    doc["batteryVoltage"] = batteryVoltage;

    doc["batteryCurrent"] = batteryCurrent;

    doc["batteryPower"] = batteryPower;



    doc["motor1Angle"] = motor1Angle;

    doc["motor2Angle"] = motor2Angle;



    doc["motor1State"] = motorStateText(m1State);

    doc["motor2State"] = motorStateText(m2State);



    doc["motor1Running"] = m1Running;

    doc["motor2Running"] = m2Running;

    doc["driversEnabled"] = driversEnabled;

    doc["driverStatus"] = driversEnabled ? (m1Running || m2Running ? "ACTIVE" : "HOLD (IDLE)") : "SLEEP (COOL)";

    doc["autoMode"] = autoMode;



    doc["ldrTL"] = ldrTL;

    doc["ldrTR"] = ldrTR;

    doc["ldrBL"] = ldrBL;

    doc["ldrBR"] = ldrBR;

    doc["avgTop"] = avgTop;

    doc["avgBottom"] = avgBottom;

    doc["avgLeft"] = avgLeft;

    doc["avgRight"] = avgRight;

    doc["avgLight"] = avgLight;

    doc["diffH"] = diffHorizontal;

    doc["diffV"] = diffVertical;

    doc["trackStatus"] = trackingStatus;



    doc["inaPV"] = inaPVOK;

    doc["inaBattery"] = inaBatteryOK;

    doc["solarEnergy"] = solarEnergyWh;

    doc["batteryEnergy"] = batteryEnergyWh;

    doc["batterySOC"] = calculateBatterySOC(batteryVoltage);



    // Nhiệt độ, độ ẩm DHT11 và độ lệch bù quang trở

    doc["temp"] = dhtTemperature;

    doc["humi"] = dhtHumidity;

    doc["dhtOK"] = dhtOK;

    doc["offTL"] = calOffsetTL;

    doc["offTR"] = calOffsetTR;

    doc["offBL"] = calOffsetBL;

    doc["offBR"] = calOffsetBR;



    // Cài đặt tốc độ động cơ

    doc["speedLevel"] = motorSpeedLevel;

    doc["speedText"] = getSpeedText();

    doc["speedPercent"] = getSpeedPercent();

    doc["speedShort"] = getSpeedShortText();



    // Quản lý Quạt 12V (Relay), Dừng khẩn cấp E-Stop & Đèn báo nguồn

    doc["fanState"] = fanRelayState;

    doc["fanThresh"] = fanTempThreshold;

    doc["eStop"] = isEmergencyStop;

    doc["powerLed"] = systemPowerLed;



    doc["ip"] = WiFi.softAPIP().toString();



    String out;

    serializeJson(doc, out);

    server.send(200, "application/json", out);

  });



  server.on("/cmd", HTTP_GET, []() {

    String c = server.arg("c");

    if (c == "m1_left") {

      manualStepM1(-10.0f);

    }

    else if (c == "m1_right") {

      manualStepM1(10.0f);

    }

    else if (c == "m1_left_hold") {

      startManualHoldM1(false);

    }

    else if (c == "m1_right_hold") {

      startManualHoldM1(true);

    }

    else if (c == "m2_up") {

      manualStepM2(5.0f);

    }

    else if (c == "m2_down") {

      manualStepM2(-5.0f);

    }

    else if (c == "m2_up_hold") {

      startManualHoldM2(true);

    }

    else if (c == "m2_down_hold") {

      startManualHoldM2(false);

    }

    else if (c == "stop") {

      autoMode = false;

      stopMotors();

    }

    else if (c == "auto_toggle") {

      autoMode = !autoMode;

      if (!autoMode) stopMotors();

    }

    else if (c == "auto_on") {

      autoMode = true;

    }

    else if (c == "auto_off") {

      autoMode = false;

      stopMotors();

    }

    else if (c == "cal_zero") {

      calibrateLDRZero();

    }

    else if (c == "reset_cal") {

      resetLDRCalibration();

    }

    else if (c == "set_home") {

      setHomePosition();

    }

    else if (c == "speed_up") {

      increaseSpeedLevel();

    }

    else if (c == "speed_down") {

      decreaseSpeedLevel();

    }

    else if (c == "speed_set") {

      int val = server.arg("val").toInt();

      if (val >= 1 && val <= 5) applySpeedLevel(val);

    }

    else if (c == "fan_thresh_up") {

      fanTempThreshold = min(60.0f, fanTempThreshold + 1.0f);

      prefs.putFloat("fanThresh", fanTempThreshold);

      screenNeedsRedraw = true;

    }

    else if (c == "fan_thresh_down") {

      fanTempThreshold = max(25.0f, fanTempThreshold - 1.0f);

      prefs.putFloat("fanThresh", fanTempThreshold);

      screenNeedsRedraw = true;

    }

    else if (c == "fan_thresh_set") {

      float val = server.arg("val").toFloat();

            if (val >= 20.0f && val <= 70.0f) {
        fanTempThreshold = val;
        prefs.putFloat("fanThresh", fanTempThreshold);
        screenNeedsRedraw = true;
      }
    }
    else if (c == "sys_led_toggle") {
      if (PIN_LED_POWER >= 0) {
        systemPowerLed = !systemPowerLed;
        digitalWrite(PIN_LED_POWER, systemPowerLed ? LED_POWER_ON : LED_POWER_OFF);
      }
    }
    else if (c == "sys_led_on") {
      if (PIN_LED_POWER >= 0) {
        digitalWrite(PIN_LED_POWER, LED_POWER_ON);
        systemPowerLed = true;
      }
      screenNeedsRedraw = true;
    }
    else if (c == "sys_led_off") {
      if (PIN_LED_POWER >= 0) {
        digitalWrite(PIN_LED_POWER, LED_POWER_OFF);
        systemPowerLed = false;
      }
      screenNeedsRedraw = true;
    }

    sendState();
    server.send(200, "text/plain", "OK");
  });

  server.onNotFound([]() {
    server.send(404, "text/plain", "Not Found");
  });
}
