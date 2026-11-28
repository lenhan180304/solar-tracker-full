# -*- coding: utf-8 -*-
"""
Giả lập API LOCAL của ESP32 để thử giao diện trên máy tính (không cần nạp firmware).
  GET /            -> web/index.html
  GET /legacy      -> original_dashboard.html (giao diện cũ, để so sánh)
  GET /api/data    -> JSON giống firmware
  GET /cmd?c=..    -> ghi log lệnh, trả "OK"
  GET /api/netcfg, POST /api/wifi, POST /api/cloud, GET /api/wifi/scan
  GET /__log       -> danh sách lệnh đã nhận (phục vụ test tự động)
Chạy: python tools/mock_esp32.py [port]   rồi mở http://localhost:8099
"""
import json
import math
import socket
import threading
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8099
LOG = []
S = {"autoMode": True, "speedLevel": 1, "fanThresh": 38.0, "eStop": False, "m1": 90.0, "m2": 60.0,
     "m1t": 90.0, "m2t": 60.0, "t": time.time(),
     "sim": False, "inaPV": True, "inaBat": True, "fanMode": 0, "nightForce": False, "nightMode": 0, "simPrev": True, "simLast": 0.0, "ownerT": 0.0, "calMsg": "", "homing": False}
UDP = {"client": None, "hello": 0.0}
LIM = {"m1": (20.0, 160.0), "m2": (0.0, 180.0)}  # giong firmware: M1 20..160 (tong 140 do), M2 0..180
RATE = {"m1": 14.8, "m2": 40.0}  # do/giay (giong toc do toi da firmware: M1 ~14.8, M2 ~62)


def sim_exit():
    S["sim"] = False
    S["autoMode"] = S["simPrev"]
    S["m1t"], S["m2t"] = S["m1"], S["m2"]


def advance():
    """Mo phong motor chay toi goc dich (lenh *_goto) voi toc do huu han."""
    now = time.time()
    if S["sim"] and (S["eStop"] or now - S["simLast"] > 10.0):   # watchdog 10 s hoac E-STOP -> ve che do THAT
        sim_exit()
    dt = now - S["t"]
    S["t"] = now
    for k in ("m1", "m2"):
        d = S[k + "t"] - S[k]
        step = RATE[k] * dt
        S[k] = S[k + "t"] if abs(d) <= step else S[k] + (step if d > 0 else -step)
    if S["homing"] and abs(S["m2"] - 90.0) < 0.01:
        S["homing"] = False


def running(k):
    return abs(S[k + "t"] - S[k]) > 0.05

SAVED = []   # mang Wi-Fi da luu (gia lap)
NET = {"staSsid": "", "staHasPass": False, "cloudEnabled": False, "mqttHost": "", "mqttPort": 8883,
       "deviceId": "", "mqttUser": "", "mqttHasPass": False, "dashUrl": ""}
SPEED = {1: "50% - THAP", 2: "75%", 3: "100% - CHUAN", 4: "150%", 5: "200% - NHANH"}


def state():
    advance()
    t = time.time()
    pv = 17.5 + math.sin(t / 7) * 1.5
    pi = 0.9 + math.sin(t / 5) * 0.3
    return {
        "solarVoltage": pv, "solarCurrent": pi, "solarPower": pv * pi,
        "batteryVoltage": 12.7, "batteryCurrent": 0.45, "batteryPower": 5.7,
        "motor1Angle": S["m1"], "motor2Angle": S["m2"], "motor1State": "STOP", "motor2State": "STOP",
        "motor1Running": running("m1"), "motor2Running": running("m2"), "driversEnabled": False, "driverStatus": "SLEEP (COOL)",
        "autoMode": S["autoMode"], "ldrTL": 2100, "ldrTR": 2300, "ldrBL": 1900, "ldrBR": 2050,
        "avgTop": 2200, "avgBottom": 1975, "avgLeft": 2000, "avgRight": 2175, "avgLight": 2087,
        "diffH": 175, "diffV": 225, "errorH": 0.04, "errorV": 0.05, "trackStatus": "LDR LOCKED",
        "inaPV": S["inaPV"], "inaBattery": S["inaBat"], "solarEnergy": 12.34, "batteryEnergy": 3.21, "batterySOC": 82,
        "temp": 33.4, "humi": 61.0, "dhtOK": True, "offTL": 0, "offTR": -12, "offBL": 5, "offBR": 0,
        "speedLevel": S["speedLevel"], "speedText": SPEED[S["speedLevel"]], "speedPercent": 50, "speedShort": "50%",
        "fanState": False, "fanThresh": S["fanThresh"], "eStop": S["eStop"], "powerLed": not S["eStop"],
        "pcfOK": True, "ct1": S["m2"] <= 0.2, "ct2": S["m2"] >= 179.8, "m2Homing": S["homing"], "m2Homed": not S["homing"],
        "m2HomeMsg": "DANG DO GOC (gia lap)" if S["homing"] else "OK: CT1->CT2 = 180.3 DO (LECH +0.3)", "m2HomeSpan": 180.3,
        "ip": "192.168.4.1",
        "staConnected": bool(NET["staSsid"]), "staSsid": NET["staSsid"], "staIp": "192.168.1.50" if NET["staSsid"] else "",
        "rssi": -61, "internet": bool(NET["staSsid"]), "cloudEnabled": NET["cloudEnabled"],
        "cloudConnected": NET["cloudEnabled"] and bool(NET["staSsid"]), "controlOwner": "LOCAL" if time.time() - S["ownerT"] < 30 else "NONE",
        "ldrRawTL": 2100, "ldrRawTR": 2300, "ldrRawBL": 1900, "ldrRawBR": 2050, "ldrSat": False, "calMsg": S["calMsg"],
        "gainTL": 1.0, "gainTR": 1.0, "gainBL": 1.0, "gainBR": 1.0,
        "simMode": S["sim"], "simAgeMs": int((time.time() - S["simLast"]) * 1000) if S["sim"] else 0, "i2cFound": "0x40,0x41",
        "dashUrl": NET["dashUrl"], "deviceId": NET["deviceId"],
        "fanMode": S["fanMode"], "nightForce": S["nightMode"] == 1, "nightMode": S["nightMode"], "isNight": S["nightMode"] == 1, "pvNightV": 5.0,
        "outTemp": 27.3, "outHumi": 82.0, "wxOK": True, "wxMsg": "OK", "sunrise": "05:49", "sunset": "17:26", "clock": "12:30",
        "lat": 10.8, "lon": 106.7, "tftSleep": 5, "wxAge": 42,
    }


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path in ("/", "/index.html"):
            with open(os.path.join(ROOT, "web", "index.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if u.path == "/legacy":
            # trích nguyên văn giao diện cũ đang nằm trong firmware (route /legacy của main.cpp)
            with open(os.path.join(ROOT, "src", "main.cpp"), encoding="utf-8") as f:
                src = f.read()
            a = src.index('R"rawliteral(', src.index('server.on("/legacy"')) + len('R"rawliteral(')
            return self._send(200, src[a:src.index(')rawliteral"', a)], "text/html; charset=utf-8")
        if u.path == "/api/data":
            return self._send(200, json.dumps(state()))
        if u.path == "/cmd":
            advance()
            c = q.get("c", "")
            LOG.append({"c": c, "val": q.get("val")})
            if c not in ("m1_goto", "m2_goto", "sim_ping", "sim_on", "sim_off"):
                S["ownerT"] = time.time()          # lenh cua nguoi (khong tinh lenh tu dong cua MATLAB)
            if c == "cal_zero":
                S["calMsg"] = "OK: he so TL/TR/BL/BR = 1.000 / 0.913 / 1.105 / 1.024"
            elif c == "reset_cal":
                S["calMsg"] = "DA XOA CAN BANG (he so = 1)"
            if c == "sim_on":
                if not S["sim"] and not S["eStop"]:
                    S["simPrev"] = S["autoMode"]; S["autoMode"] = False
                    S["m1t"], S["m2t"] = S["m1"], S["m2"]
                    S["sim"] = True; S["simLast"] = time.time()
            elif c == "sim_off":
                if S["sim"]:
                    sim_exit()
            elif c == "sim_ping":
                if S["sim"]:
                    S["simLast"] = time.time()
            elif c in ("m1_goto", "m2_goto"):
                k = c[:2]
                if S["sim"]:
                    S["simLast"] = time.time()
                # giong firmware: chi chay khi MO PHONG; tu choi khi E-STOP hoac motor dang chay; kep ve gioi han (M1 20..160, M2 0..180)
                if S["sim"] and q.get("val") is not None and not S["eStop"] and not running(k):
                    try:
                        S[k + "t"] = max(LIM[k][0], min(LIM[k][1], float(q["val"])))
                        S["autoMode"] = False
                    except ValueError:
                        pass
            elif c == "auto_on":
                if not S["sim"]:
                    S["autoMode"] = True
            elif c == "auto_off":
                S["autoMode"] = False
                S["m1t"], S["m2t"] = S["m1"], S["m2"]
            elif c == "auto_toggle":
                if not S["sim"]:
                    S["autoMode"] = not S["autoMode"]
            elif c == "stop":
                S["autoMode"] = False
                S["m1t"], S["m2t"] = S["m1"], S["m2"]
            elif c == "speed_set" and q.get("val", "").isdigit():
                S["speedLevel"] = max(1, min(5, int(q["val"])))
            elif c == "speed_up":
                S["speedLevel"] = min(5, S["speedLevel"] + 1)
            elif c == "speed_down":
                S["speedLevel"] = max(1, S["speedLevel"] - 1)
            elif c == "fan_thresh_up":
                S["fanThresh"] = min(60.0, S["fanThresh"] + 1)
            elif c == "fan_thresh_down":
                S["fanThresh"] = max(25.0, S["fanThresh"] - 1)
            elif c in ("fan_on", "fan_off", "fan_auto"):
                S["fanMode"] = {"fan_on": 1, "fan_off": 2, "fan_auto": 0}[c]
            elif c in ("night_on", "night_off", "night_auto"):
                S["nightMode"] = {"night_auto": 0, "night_on": 1, "night_off": 2}[c]
            elif c == "home_m2":   # gia lap do goc: ve 90 do (khong mo phong tung buoc cong tac)
                S["homing"] = True
                S["m2t"] = 90.0
            elif c == "estop_toggle":
                S["eStop"] = not S["eStop"]
            elif c.startswith("m1_"):
                S["m1t"] = max(LIM["m1"][0], min(LIM["m1"][1], S["m1"] + (10 if "right" in c else -10)))
            elif c.startswith("m2_"):
                S["m2t"] = max(LIM["m2"][0], min(LIM["m2"][1], S["m2"] + (10 if ("right" in c or "up" in c) else -10)))
            return self._send(200, "OK", "text/plain")
        if u.path == "/api/i2c":
            return self._send(200, json.dumps({"found": "0x40,0x41", "ina_pv": True, "ina_bat": True, "ack40": True,
                                               "err40": 0, "ack41": True, "err41": 0, "sda": 21, "scl": 22}))
        if u.path == "/api/netcfg":
            d = dict(NET); d["saved"] = SAVED; d["staConnected"] = bool(NET["staSsid"]); d["staRssi"] = -58 if NET["staSsid"] else 0
            d["staTrying"] = False; d["lastFailSsid"] = "PhoneHotspot" if any(w["ssid"] == "PhoneHotspot" for w in SAVED) else ""
            d["lastReason"] = 15 if d["lastFailSsid"] else 0; d["lastReasonText"] = "Sai mat khau (hoac diem phat chi dung WPA3)" if d["lastFailSsid"] else ""
            return self._send(200, json.dumps(d))
        if u.path == "/api/wifi/scan":
            return self._send(200, json.dumps({"running": False, "networks": [{"ssid": "HomeWiFi", "rssi": -55}]}))
        if u.path == "/__ina":                       # chuyen dung test: /__ina?pv=0&bat=1
            q = parse_qs(u.query)
            if "pv" in q: S["inaPV"] = q["pv"][0] == "1"
            if "bat" in q: S["inaBat"] = q["bat"][0] == "1"
            return self._send(200, "{}")
        if u.path == "/__log":
            return self._send(200, json.dumps(LOG))
        if u.path == "/__reset":
            LOG.clear()
            return self._send(200, "[]")
        return self._send(404, "Not Found", "text/plain")

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length", 0))
        f = {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode("utf-8")).items()}
        if u.path == "/api/wifi":
            if f.get("clear") == "1":
                SAVED.clear(); NET.update(staSsid="", staHasPass=False)
            elif "forget" in f:
                SAVED[:] = [w for w in SAVED if w["ssid"] != f["forget"]]
                if NET["staSsid"] == f["forget"]: NET.update(staSsid=SAVED[0]["ssid"] if SAVED else "")
            else:
                old = [w for w in SAVED if w["ssid"] == f.get("ssid", "")]
                SAVED[:] = [{"ssid": f.get("ssid", ""), "hasPass": bool(f.get("pass")) or bool(old and old[0]["hasPass"])}] + [w for w in SAVED if w["ssid"] != f.get("ssid", "")]
                del SAVED[6:]
                if not NET["staSsid"]: NET.update(staSsid=f.get("ssid", ""))
            return self._send(200, "OK", "text/plain")
        if u.path == "/api/cloud":
            NET.update(cloudEnabled=f.get("en") == "1", mqttHost=f.get("host", ""), mqttPort=int(f.get("port", 8883)),
                       deviceId=f.get("dev", ""), mqttUser=f.get("user", ""), dashUrl=f.get("url", ""),
                       mqttHasPass=bool(f.get("pass")) or NET["mqttHasPass"])
            return self._send(200, "OK", "text/plain")
        return self._send(404, "Not Found", "text/plain")


def udp_loop():
    """Giong firmware: nhan goi UDP tu MATLAB (dang ky + nhip tim 'P'), day telemetry ~10 lan/giay."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 4210)); sock.settimeout(0.05)
    last = 0.0
    while True:
        try:
            data, addr = sock.recvfrom(64); advance()
            UDP["client"] = addr; UDP["hello"] = time.time()
            if S["sim"]:
                c0 = data[:1]
                if c0 == b"P":
                    S["simLast"] = time.time()
                elif c0 == b"G" and data[1:2] in (b"1", b"2"):
                    k = "m" + data[1:2].decode()
                    S["simLast"] = time.time()
                    if not S["eStop"] and not running(k):
                        try:
                            S[k + "t"] = max(LIM[k][0], min(LIM[k][1], float(data[2:].decode().strip())))
                        except ValueError:
                            pass
                elif c0 == b"S":
                    S["simLast"] = time.time(); S["m1t"], S["m2t"] = S["m1"], S["m2"]
                elif c0 == b"X":
                    sim_exit()
        except (socket.timeout, ConnectionResetError, OSError):   # Windows bao loi khi may khach da dong cong UDP: bo qua
            pass
        now = time.time()
        if UDP["client"] and now - UDP["hello"] < 5 and now - last >= 0.1:
            last = now
            d = state()
            msg = {"t": int(now * 1000) % 4294967295, "m1": round(d["motor1Angle"], 2), "m2": round(d["motor2Angle"], 2),
                   "r1": int(d["motor1Running"]), "r2": int(d["motor2Running"]), "au": int(d["autoMode"]), "sim": int(d["simMode"]),
                   "own": d["controlOwner"], "es": int(d["eStop"]), "l": [d["ldrTL"], d["ldrTR"], d["ldrBL"], d["ldrBR"]],
                   "rw": [d["ldrRawTL"], d["ldrRawTR"], d["ldrRawBL"], d["ldrRawBR"]], "sat": int(d["ldrSat"]), "pw": round(d["solarPower"], 2), "st": d["trackStatus"]}
            try:
                sock.sendto(json.dumps(msg).encode(), UDP["client"])
            except OSError:
                pass


if __name__ == "__main__":
    threading.Thread(target=udp_loop, daemon=True).start()
    print("Mock ESP32: http://localhost:%d  (giao dien cu: /legacy)" % PORT)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
