/*
  ================================================================
  CLOUD LINK – HYBRID LOCAL + CLOUD (bổ sung, KHÔNG thay đổi logic cũ)
  ================================================================
  - Wi-Fi AP "SOLAR_TRACKER" giữ nguyên. STA (Router) chỉ bật khi đã cấu hình
    SSID qua trang Setting (lưu NVS namespace "net").
  - MQTT over TLS chạy trong task riêng (Core 1, ưu tiên 1) -> không chạm Core 0
    (motorTask phát xung STEP). Mất mạng/Cloud không làm dừng tracking.
  - Lệnh Cloud được đưa qua hàng đợi vào loop() rồi gọi processCommand() có sẵn
    -> cùng một đường xử lý lệnh như WebSocket/Serial, không viết lại logic.
  - An toàn:
      * Cloud chỉ được bấm từng bước (lệnh *_hold bị từ chối: HOLD_DISABLED).
      * LOCAL ưu tiên: trong 30 s sau thao tác tại chỗ (web LAN/AP, TFT, Serial),
        lệnh Cloud bị từ chối (BUSY_LOCAL) – trừ "stop" và bật E-STOP.
      * Mở E-STOP từ Cloud bị từ chối khi LOCAL đang giữ quyền (ESTOP_LOCAL).
      * Chống lặp: nhớ 16 id lệnh gần nhất, lệnh trùng chỉ gửi lại ACK cũ.
      * Lệnh quá hạn (> 10 s theo đồng hồ NTP) bị bỏ (EXPIRED).
  Topic:  st/<deviceId>/state  (ESP32 -> Cloud, 2 s, retained)
          st/<deviceId>/status (LWT online/offline, retained)
          st/<deviceId>/cmd    (Cloud -> ESP32, QoS1)
          st/<deviceId>/ack    (ESP32 -> Cloud)
  ================================================================
*/
#pragma once
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <WebServer.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include <time.h>
#include "root_ca.h"
#include "cloud_defaults.h"

// ---- Hàm có sẵn trong main.cpp ----
void processCommand(const String& message);
void buildStateJson(String& out);
extern bool isEmergencyStop;

// ================================================================
// CẤU HÌNH (NVS "net") – mật khẩu KHÔNG bao giờ gửi ra web
// ================================================================
struct NetConfig {
  char staSsid[33] = "";
  char staPass[65] = "";
  bool cloudEnabled = false;
  char mqttHost[97] = "";
  uint16_t mqttPort = 8883;
  char deviceId[33] = "";
  char mqttUser[65] = "";
  char mqttPass[97] = "";
  char dashUrl[121] = "";
};

static NetConfig netCfg;
static Preferences netPrefs;
static SemaphoreHandle_t netCfgMutex = nullptr;
static SemaphoreHandle_t stateMutex = nullptr;

// Trạng thái (đọc bởi buildStateJson)
static volatile bool netStaConnected = false;
static volatile bool netInternet = false;
static volatile bool cloudConnected = false;
static volatile bool staReconfigure = false;   // loop(): áp dụng lại cấu hình STA
static volatile bool cloudReconfigure = false; // cloud task: kết nối lại MQTT
static volatile bool cloudStateDirty = true;

// ---- Nhiều mạng Wi-Fi đã lưu: ESP32 tự quét và kết nối mạng đã lưu có sóng mạnh nhất ----
#define NET_MAX_SAVED 6
struct SavedNet { char ssid[33]; char pass[65]; };
static SavedNet savedNets[NET_MAX_SAVED];
static uint8_t savedCount = 0;
static volatile uint8_t staLastReason = 0;      // mã lý do rớt/lỗi kết nối gần nhất (WIFI_REASON_*)
static char staLastFailSsid[33] = "";
static volatile bool netAutoScan = false;       // đang tự quét -> route /api/wifi/scan không được xóa kết quả

// Quyền điều khiển
static const uint32_t CONTROL_LEASE_MS = 30000;
static volatile uint32_t lastLocalCmdMs = 0;
static volatile uint32_t lastCloudCmdMs = 0;

inline void markLocalControl() { lastLocalCmdMs = millis() | 1; }
inline bool localOwnerActive() { return lastLocalCmdMs && (millis() - lastLocalCmdMs < CONTROL_LEASE_MS); }
inline bool cloudOwnerActive() { return lastCloudCmdMs && (millis() - lastCloudCmdMs < CONTROL_LEASE_MS); }
inline const char* controlOwnerText() {
  if (localOwnerActive()) return "LOCAL";
  if (cloudOwnerActive()) return "CLOUD";
  return "NONE";
}

// ================================================================
// HÀNG ĐỢI LỆNH / ACK giữa cloud task <-> loop()
// ================================================================
struct CloudCmd {
  char id[25];
  char c[24];
  uint8_t valType;   // 0 = không có, 1 = số, 2 = bool
  float num;
  bool b;
  double ts;         // epoch ms do Backend gắn (0 = không có)
};
struct CloudAck {
  char id[25];
  bool ok;
  char reason[16];
};
static QueueHandle_t cloudCmdQueue = nullptr;
static QueueHandle_t cloudAckQueue = nullptr;

// Bộ nhớ chống lặp
struct SeenCmd { char id[25]; bool ok; char reason[16]; };
static SeenCmd seenCmds[16];
static uint8_t seenIdx = 0;

// Bộ đệm JSON trạng thái cho Cloud
static char cloudStateBuf[3072];
static size_t cloudStateLen = 0;

// ================================================================
// NVS
// ================================================================
static void netSavedLoad();
static void netLoadConfig() {
  netPrefs.begin("net", true);
  netPrefs.getString("ssid", netCfg.staSsid, sizeof(netCfg.staSsid));
  netPrefs.getString("spass", netCfg.staPass, sizeof(netCfg.staPass));
  netCfg.cloudEnabled = netPrefs.getBool("cen", false);
  netPrefs.getString("host", netCfg.mqttHost, sizeof(netCfg.mqttHost));
  netCfg.mqttPort = netPrefs.getUShort("port", 8883);
  netPrefs.getString("dev", netCfg.deviceId, sizeof(netCfg.deviceId));
  netPrefs.getString("muser", netCfg.mqttUser, sizeof(netCfg.mqttUser));
  netPrefs.getString("mpass", netCfg.mqttPass, sizeof(netCfg.mqttPass));
  netPrefs.getString("url", netCfg.dashUrl, sizeof(netCfg.dashUrl));
  netPrefs.end();
  netSavedLoad();
}

static void netSavedPersist() {
  netPrefs.begin("net", false);
  netPrefs.putUChar("wn", savedCount);
  for (uint8_t i = 0; i < NET_MAX_SAVED; i++) {
    char k[6];
    snprintf(k, sizeof(k), "w%us", i);
    if (i < savedCount) netPrefs.putString(k, savedNets[i].ssid); else netPrefs.remove(k);
    snprintf(k, sizeof(k), "w%up", i);
    if (i < savedCount) netPrefs.putString(k, savedNets[i].pass); else netPrefs.remove(k);
  }
  netPrefs.end();
}

static void netSavedLoad() {
  netPrefs.begin("net", true);
  bool has = netPrefs.isKey("wn");
  savedCount = has ? netPrefs.getUChar("wn", 0) : 0;
  if (savedCount > NET_MAX_SAVED) savedCount = NET_MAX_SAVED;
  for (uint8_t i = 0; i < savedCount; i++) {
    char k[6];
    snprintf(k, sizeof(k), "w%us", i); netPrefs.getString(k, savedNets[i].ssid, sizeof(savedNets[i].ssid));
    snprintf(k, sizeof(k), "w%up", i); netPrefs.getString(k, savedNets[i].pass, sizeof(savedNets[i].pass));
  }
  netPrefs.end();
  if (!has && netCfg.staSsid[0]) {          // nâng cấp từ bản chỉ nhớ 1 mạng: giữ mạng cũ
    strlcpy(savedNets[0].ssid, netCfg.staSsid, sizeof(savedNets[0].ssid));
    strlcpy(savedNets[0].pass, netCfg.staPass, sizeof(savedNets[0].pass));
    savedCount = 1;
    netSavedPersist();
  }
}

static int netSavedFind(const char* ssid) {
  for (uint8_t i = 0; i < savedCount; i++) if (!strcmp(savedNets[i].ssid, ssid)) return i;
  return -1;
}

// Thêm / cập nhật mạng, đưa lên đầu danh sách. pass rỗng + mạng đã có = giữ mật khẩu cũ. Đầy thì bỏ mạng cũ nhất.
static void netSavedAdd(const char* ssid, const char* pass) {
  SavedNet n;
  strlcpy(n.ssid, ssid, sizeof(n.ssid));
  int at = netSavedFind(ssid);
  if (at >= 0 && !pass[0]) strlcpy(n.pass, savedNets[at].pass, sizeof(n.pass)); else strlcpy(n.pass, pass, sizeof(n.pass));
  if (at < 0) at = (savedCount < NET_MAX_SAVED) ? savedCount++ : NET_MAX_SAVED - 1;
  for (int i = at; i > 0; i--) savedNets[i] = savedNets[i - 1];
  savedNets[0] = n;
}

static void netSavedRemove(const char* ssid) {
  int at = netSavedFind(ssid);
  if (at < 0) return;
  for (uint8_t i = at; i + 1 < savedCount; i++) savedNets[i] = savedNets[i + 1];
  savedCount--;
}

static const char* netReasonText(uint8_t r) {
  switch (r) {
    case 0: return "Khong phan hoi (het thoi gian)";
    case 2: case 15: case 202: case 204: return "Sai mat khau (hoac diem phat chi dung WPA3)";
    case 201: return "Khong thay mang (sai ten, chi phat 5 GHz, hoac qua xa)";
    case 200: return "Mat song (beacon timeout)";
    case 203: return "Diem phat tu choi ket noi";
    case 8: return "ESP32 tu ngat";
    default: return "Loi ket noi";
  }
}

static void netSaveConfig() {
  netPrefs.begin("net", false);
  netPrefs.putString("ssid", netCfg.staSsid);
  netPrefs.putString("spass", netCfg.staPass);
  netPrefs.putBool("cen", netCfg.cloudEnabled);
  netPrefs.putString("host", netCfg.mqttHost);
  netPrefs.putUShort("port", netCfg.mqttPort);
  netPrefs.putString("dev", netCfg.deviceId);
  netPrefs.putString("muser", netCfg.mqttUser);
  netPrefs.putString("mpass", netCfg.mqttPass);
  netPrefs.putString("url", netCfg.dashUrl);
  netPrefs.end();
}

// Nạp cấu hình Cloud nhúng sẵn (src/cloud_defaults.h) vào NVS khi chạy lần đầu hoặc khi CLOUD_DEF_VERSION tăng.
// Không đụng tới cấu hình Wi-Fi Router do người dùng nhập.
static void netApplyCloudDefaults() {
  netPrefs.begin("net", true);
  uint8_t v = netPrefs.getUChar("cdef", 0);
  netPrefs.end();
  if (v >= CLOUD_DEF_VERSION) return;
  netCfg.cloudEnabled = CLOUD_DEF_ENABLED;
  strlcpy(netCfg.mqttHost, CLOUD_DEF_HOST, sizeof(netCfg.mqttHost));
  netCfg.mqttPort = CLOUD_DEF_PORT;
  strlcpy(netCfg.deviceId, CLOUD_DEF_DEVICE, sizeof(netCfg.deviceId));
  strlcpy(netCfg.mqttUser, CLOUD_DEF_USER, sizeof(netCfg.mqttUser));
  strlcpy(netCfg.mqttPass, CLOUD_DEF_PASS, sizeof(netCfg.mqttPass));
  strlcpy(netCfg.dashUrl, CLOUD_DEF_URL, sizeof(netCfg.dashUrl));
  netSaveConfig();
  netPrefs.begin("net", false);
  netPrefs.putUChar("cdef", CLOUD_DEF_VERSION);
  netPrefs.end();
  Serial.println("[NET] Da nap cau hinh Cloud mac dinh (cloud_defaults.h)");
}

static bool validDeviceId(const String& s) {
  if (s.length() < 1 || s.length() > 32) return false;
  for (size_t i = 0; i < s.length(); i++) {
    char ch = s[i];
    if (!(isalnum((unsigned char)ch) || ch == '_' || ch == '-')) return false;
  }
  return true;
}

// ================================================================
// TRƯỜNG MỚI TRONG JSON TRẠNG THÁI (thêm vào, không đổi trường cũ)
// ================================================================
static void addNetFields(JsonDocument& doc) {
  bool sta = (WiFi.getMode() & WIFI_MODE_STA) && WiFi.status() == WL_CONNECTED;
  doc["staConnected"] = sta;
  doc["staSsid"] = netCfg.staSsid;
  doc["staIp"] = sta ? WiFi.localIP().toString() : String("");
  doc["rssi"] = sta ? WiFi.RSSI() : 0;
  doc["internet"] = sta && (bool)netInternet;
  doc["cloudEnabled"] = netCfg.cloudEnabled;
  doc["cloudConnected"] = (bool)cloudConnected;
  doc["controlOwner"] = controlOwnerText();
  doc["dashUrl"] = netCfg.dashUrl;
  doc["deviceId"] = netCfg.deviceId;
}

// ================================================================
// QUẢN LÝ STA (gọi trong loop(), không chặn)
// ================================================================
static uint32_t staLastBegin = 0;
static bool staStarted = false;
static bool ntpStarted = false;

// Máy trạng thái STA: quét -> thử lần lượt các mạng đã lưu đang có sóng (mạnh nhất trước) -> mất kết nối thì thử lại / quét lại.
enum StaPhase : uint8_t { STA_IDLE, STA_SCAN, STA_TRY, STA_UP, STA_WAIT };
static StaPhase staPhase = STA_IDLE;
static uint8_t staOrder[NET_MAX_SAVED], staOrderN = 0, staTryI = 0;
static uint32_t staPhaseMs = 0;
static bool staEventHooked = false;

static void staBeginTry() {
  const SavedNet& n = savedNets[staOrder[staTryI]];
  WiFi.disconnect(false, false);
  staLastReason = 0;
  WiFi.begin(n.ssid, n.pass);
  xSemaphoreTake(netCfgMutex, portMAX_DELAY);
  strlcpy(netCfg.staSsid, n.ssid, sizeof(netCfg.staSsid));     // mạng đang thử / đang dùng (hiển thị trạng thái)
  strlcpy(netCfg.staPass, n.pass, sizeof(netCfg.staPass));
  xSemaphoreGive(netCfgMutex);
  staPhase = STA_TRY; staPhaseMs = millis();
  Serial.printf("[NET] STA thu ket noi '%s' (%u/%u)\n", n.ssid, staTryI + 1, staOrderN);
}

static void staStartScan() {
  WiFi.scanDelete();
  netAutoScan = true;
  WiFi.scanNetworks(true, false);
  staPhase = STA_SCAN; staPhaseMs = millis();
}

static void netStaTick() {
  // Đợi hệ thống ổn định 5 s sau khởi động rồi mới bật STA (tránh sụt áp lúc boot)
  if (millis() < 5000) return;
  if (!staEventHooked) {
    staEventHooked = true;
    WiFi.onEvent([](WiFiEvent_t, WiFiEventInfo_t info) { staLastReason = info.wifi_sta_disconnected.reason; },
                 ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  }

  if (staReconfigure) {                    // danh sách mạng vừa thay đổi -> bắt đầu lại từ đầu
    staReconfigure = false;
    if (staStarted) { WiFi.disconnect(false, false); staStarted = false; }
    netAutoScan = false; staPhase = STA_IDLE;
    netStaConnected = false;
  }
  if (!savedCount) {
    if (staStarted || WiFi.getMode() != WIFI_AP) { WiFi.disconnect(false, false); WiFi.mode(WIFI_AP); staStarted = false; }  // giữ AP, tắt STA
    netStaConnected = false; staPhase = STA_IDLE;
    return;
  }

  if (!staStarted) {
    if (WiFi.getMode() != WIFI_AP_STA) WiFi.mode(WIFI_AP_STA); // AP vẫn chạy song song
    WiFi.setTxPower(WIFI_POWER_2dBm); // giữ nguyên mức công suất RF như setup() (chống sụt áp)
    WiFi.setAutoReconnect(false);     // tự quản lý kết nối lại (tránh quét liên tục làm rớt AP)
    staStarted = true;
    staStartScan();
    return;
  }

  bool conn = WiFi.status() == WL_CONNECTED;
  switch (staPhase) {
    case STA_SCAN: {
      int n = WiFi.scanComplete();
      if (n == WIFI_SCAN_RUNNING && millis() - staPhaseMs < 12000) return;
      // các mạng đã lưu đang có sóng, sắp theo RSSI giảm dần; không thấy mạng nào thì thử hết (có thể là mạng ẩn)
      int best[NET_MAX_SAVED];
      staOrderN = 0;
      for (uint8_t k = 0; k < savedCount; k++) {
        int rssi = -1000;
        for (int i = 0; i < n; i++) if (WiFi.SSID(i) == savedNets[k].ssid && WiFi.RSSI(i) > rssi) rssi = WiFi.RSSI(i);
        if (rssi > -1000) { best[staOrderN] = rssi; staOrder[staOrderN++] = k; }
      }
      for (uint8_t a = 0; a < staOrderN; a++)
        for (uint8_t b = a + 1; b < staOrderN; b++)
          if (best[b] > best[a]) { int t = best[a]; best[a] = best[b]; best[b] = t; uint8_t u = staOrder[a]; staOrder[a] = staOrder[b]; staOrder[b] = u; }
      if (!staOrderN) { for (uint8_t k = 0; k < savedCount; k++) staOrder[k] = k; staOrderN = savedCount; }
      Serial.printf("[NET] Quet xong: %d mang thay duoc, se thu %u mang da luu\n", n < 0 ? 0 : n, staOrderN);
      WiFi.scanDelete(); netAutoScan = false;
      staTryI = 0; staBeginTry();
      return;
    }
    case STA_TRY:
      if (conn) {
        staPhase = STA_UP; staLastFailSsid[0] = 0; staLastReason = 0;
        Serial.printf("[NET] STA connected '%s': IP=%s RSSI=%d\n", WiFi.SSID().c_str(), WiFi.localIP().toString().c_str(), WiFi.RSSI());
        if (!ntpStarted) { configTime(7 * 3600, 0, "pool.ntp.org", "time.google.com"); ntpStarted = true; }
        cloudStateDirty = true;
      } else if (millis() - staPhaseMs > 15000) {
        strlcpy(staLastFailSsid, savedNets[staOrder[staTryI]].ssid, sizeof(staLastFailSsid));
        Serial.printf("[NET] Khong ket noi duoc '%s' (ly do %u: %s)\n", staLastFailSsid, staLastReason, netReasonText(staLastReason));
        if (++staTryI < staOrderN) staBeginTry();
        else { WiFi.disconnect(false, false); staPhase = STA_WAIT; staPhaseMs = millis(); }   // hết mạng: nghỉ 30 s rồi quét lại
      }
      break;
    case STA_UP:
      if (!conn) {                     // mất kết nối: thử lại chính mạng này; không được thì vòng thử sẽ chuyển mạng khác / quét lại
        Serial.printf("[NET] Mat ket noi '%s' (ly do %u)\n", netCfg.staSsid, staLastReason);
        staBeginTry();
      }
      break;
    case STA_WAIT:
      if (millis() - staPhaseMs > 30000) staStartScan();
      break;
    default:
      staStartScan();
      break;
  }
  netStaConnected = conn;
}

// ================================================================
// THỰC THI LỆNH CLOUD (gọi trong loop() – cùng luồng với WebServer/WS)
// ================================================================
static bool cloudCmdAllowed(const char* c) {
  static const char* const ALLOWED[] = {
    "m1_left", "m1_right", "m2_left", "m2_right", "m2_up", "m2_down",
    "stop", "auto", "auto_toggle", "cal_zero", "reset_cal", "set_home",
    "speed_up", "speed_down", "speed_set",
    "fan_thresh_up", "fan_thresh_down", "fan_thresh_set", "fan_on", "fan_off", "fan_auto", "night_on", "night_off", "night_auto", "tft_sleep_set", "loc_lat", "loc_lon", "wx_refresh", "estop_toggle"
  };
  for (const char* a : ALLOWED) if (!strcmp(a, c)) return true;
  return false;
}

static void cloudPushAck(const char* id, bool ok, const char* reason) {
  CloudAck a;
  strlcpy(a.id, id, sizeof(a.id));
  a.ok = ok;
  strlcpy(a.reason, reason ? reason : "", sizeof(a.reason));
  if (cloudAckQueue) xQueueSend(cloudAckQueue, &a, 0);
  // ghi nhớ chống lặp
  SeenCmd& s = seenCmds[seenIdx];
  strlcpy(s.id, id, sizeof(s.id)); s.ok = ok; strlcpy(s.reason, a.reason, sizeof(s.reason));
  seenIdx = (seenIdx + 1) % 16;
}

static void cloudExecute(const CloudCmd& k) {
  // 1) Chống lặp (MQTT QoS1 có thể gửi lại) -> gửi lại đúng ACK cũ, KHÔNG thực thi lần 2
  for (auto& s : seenCmds) {
    if (s.id[0] && !strcmp(s.id, k.id)) {
      CloudAck a; strlcpy(a.id, s.id, sizeof(a.id)); a.ok = s.ok; strlcpy(a.reason, s.reason, sizeof(a.reason));
      if (cloudAckQueue) xQueueSend(cloudAckQueue, &a, 0);
      return;
    }
  }
  // 2) Lệnh quá hạn
  time_t nowS = time(nullptr);
  if (k.ts > 0 && nowS > 1700000000) {
    double age = (double)nowS * 1000.0 - k.ts;
    if (age > 10000.0 || age < -10000.0) { cloudPushAck(k.id, false, "EXPIRED"); return; }
  }
  // 3) Chỉ cho phép bấm từng bước qua Cloud
  size_t L = strlen(k.c);
  if (L > 5 && !strcmp(k.c + L - 5, "_hold")) { cloudPushAck(k.id, false, "HOLD_DISABLED"); return; }
  if (!cloudCmdAllowed(k.c)) { cloudPushAck(k.id, false, "UNKNOWN_CMD"); return; }

  // 4) Phân xử quyền điều khiển (LOCAL ưu tiên)
  bool isStop = !strcmp(k.c, "stop");
  bool isEstop = !strcmp(k.c, "estop_toggle");
  bool safety = isStop || (isEstop && !isEmergencyStop); // dừng / bật E-STOP luôn được phép
  if (isEstop && isEmergencyStop && localOwnerActive()) { cloudPushAck(k.id, false, "ESTOP_LOCAL"); return; }
  if (!safety && localOwnerActive()) { cloudPushAck(k.id, false, "BUSY_LOCAL"); return; }

  // 5) Kiểm tra giá trị
  JsonDocument d;
  d["cmd"] = k.c;
  if (!strcmp(k.c, "speed_set")) {
    int v = (int)k.num;
    if (k.valType != 1 || v < 1 || v > 5) { cloudPushAck(k.id, false, "BAD_VALUE"); return; }
    d["value"] = v;
  } else if (!strcmp(k.c, "fan_thresh_set")) {
    if (k.valType != 1 || k.num < 20.0f || k.num > 70.0f) { cloudPushAck(k.id, false, "BAD_VALUE"); return; }
    d["value"] = k.num;
  } else if (!strcmp(k.c, "auto")) {
    if (k.valType != 2) { cloudPushAck(k.id, false, "BAD_VALUE"); return; }
    d["value"] = k.b;
  }

  // 6) Thực thi qua ĐÚNG hàm xử lý lệnh có sẵn
  String js;
  serializeJson(d, js);
  lastCloudCmdMs = millis() | 1;
  processCommand(js);
  Serial.printf("[CLOUD] CMD %s id=%s -> OK\n", k.c, k.id);
  cloudPushAck(k.id, true, "");
  cloudStateDirty = true;
}

// ================================================================
// loop() tick: STA + thực thi lệnh + chuẩn bị JSON trạng thái
// ================================================================
static uint32_t cloudLastStateBuild = 0;

static void cloudLoopTick() {
  netStaTick();

  if (cloudCmdQueue) {
    CloudCmd k;
    int n = 0;
    while (n++ < 4 && xQueueReceive(cloudCmdQueue, &k, 0) == pdTRUE) cloudExecute(k);
  }

  if (cloudConnected && (cloudStateDirty || millis() - cloudLastStateBuild >= 2000)) {
    cloudLastStateBuild = millis();
    String s;
    buildStateJson(s);
    if (s.length() < sizeof(cloudStateBuf) && xSemaphoreTake(stateMutex, pdMS_TO_TICKS(5)) == pdTRUE) {
      memcpy(cloudStateBuf, s.c_str(), s.length() + 1);
      cloudStateLen = s.length();
      xSemaphoreGive(stateMutex);
    }
  }
}

// ================================================================
// CLOUD TASK (MQTT over TLS) – Core 1, ưu tiên 1
// ================================================================
static WiFiClientSecure cloudTls;
static PubSubClient mqtt(cloudTls);
static char topicState[64], topicStatus[64], topicCmd[64], topicAck[64];
static char cHost[97], cDev[33], cUser[65], cPass[97];
static uint16_t cPort = 8883;

static void mqttOnMessage(char* topic, byte* payload, unsigned int len) {
  if (strcmp(topic, topicCmd) != 0 || len > 512) return;
  JsonDocument d;
  if (deserializeJson(d, payload, len)) return;
  CloudCmd k;
  memset(&k, 0, sizeof(k));
  strlcpy(k.id, d["id"] | "", sizeof(k.id));
  strlcpy(k.c, d["c"] | "", sizeof(k.c));
  if (!k.id[0] || !k.c[0]) return;
  JsonVariant v = d["v"];
  if (v.is<bool>()) { k.valType = 2; k.b = v.as<bool>(); }
  else if (v.is<float>() || v.is<int>()) { k.valType = 1; k.num = v.as<float>(); }
  k.ts = d["ts"] | 0.0;
  if (cloudCmdQueue && xQueueSend(cloudCmdQueue, &k, 0) != pdTRUE) {
    // hàng đợi đầy -> báo bận, không thực thi
    CloudAck a; strlcpy(a.id, k.id, sizeof(a.id)); a.ok = false; strlcpy(a.reason, "QUEUE_FULL", sizeof(a.reason));
    xQueueSend(cloudAckQueue, &a, 0);
  }
}

static void cloudTask(void*) {
  uint32_t nextTry = 0, backoff = 2000, lastPub = 0, lastNetCheck = 0;
  static char pubBuf[sizeof(cloudStateBuf)];

  for (;;) {
    bool sta = WiFi.status() == WL_CONNECTED && (WiFi.getMode() & WIFI_MODE_STA);
    if (!sta) {
      if (mqtt.connected()) mqtt.disconnect();
      cloudConnected = false; netInternet = false;
      vTaskDelay(pdMS_TO_TICKS(1000));
      continue;
    }

    if (cloudReconfigure) {
      cloudReconfigure = false;
      if (mqtt.connected()) mqtt.disconnect();
      cloudTls.stop();
      cloudConnected = false; nextTry = 0; backoff = 2000;
    }

    bool enabled;
    xSemaphoreTake(netCfgMutex, portMAX_DELAY);
    enabled = netCfg.cloudEnabled && netCfg.mqttHost[0] && netCfg.deviceId[0];
    strlcpy(cHost, netCfg.mqttHost, sizeof(cHost));
    strlcpy(cDev, netCfg.deviceId, sizeof(cDev));
    strlcpy(cUser, netCfg.mqttUser, sizeof(cUser));
    strlcpy(cPass, netCfg.mqttPass, sizeof(cPass));
    cPort = netCfg.mqttPort;
    xSemaphoreGive(netCfgMutex);

    if (!enabled) {
      cloudConnected = false;
      if (millis() - lastNetCheck > 30000 || lastNetCheck == 0) { // kiểm tra Internet bằng DNS
        lastNetCheck = millis();
        IPAddress ip;
        netInternet = WiFi.hostByName("pool.ntp.org", ip) == 1;
      }
      vTaskDelay(pdMS_TO_TICKS(1000));
      continue;
    }

    if (!mqtt.connected()) {
      cloudConnected = false;
      if ((int32_t)(millis() - nextTry) < 0) { vTaskDelay(pdMS_TO_TICKS(200)); continue; }

      IPAddress ip;
      netInternet = WiFi.hostByName(cHost, ip) == 1;
      if (!netInternet) { nextTry = millis() + backoff; backoff = min<uint32_t>(backoff * 2, 60000); continue; }
      if (time(nullptr) < 1700000000) { nextTry = millis() + 2000; continue; } // chờ NTP (cần cho kiểm tra chứng chỉ)

      snprintf(topicState, sizeof(topicState), "st/%s/state", cDev);
      snprintf(topicStatus, sizeof(topicStatus), "st/%s/status", cDev);
      snprintf(topicCmd, sizeof(topicCmd), "st/%s/cmd", cDev);
      snprintf(topicAck, sizeof(topicAck), "st/%s/ack", cDev);

      cloudTls.setCACert(CLOUD_ROOT_CA);
      cloudTls.setHandshakeTimeout(15);
      cloudTls.setTimeout(10);
      mqtt.setServer(cHost, cPort);
      mqtt.setBufferSize(sizeof(cloudStateBuf) + 128);
      mqtt.setKeepAlive(30);
      mqtt.setSocketTimeout(10);
      mqtt.setCallback(mqttOnMessage);

      char clientId[48];
      snprintf(clientId, sizeof(clientId), "st-%s", cDev);
      Serial.printf("[CLOUD] MQTT/TLS connecting %s:%u ...\n", cHost, cPort);
      bool ok = mqtt.connect(clientId, cUser, cPass, topicStatus, 1, true, "{\"online\":false}", true);
      if (ok) {
        mqtt.publish(topicStatus, "{\"online\":true}", true);
        mqtt.subscribe(topicCmd, 1);
        cloudConnected = true;
        cloudStateDirty = true;
        backoff = 2000;
        Serial.println("[CLOUD] MQTT connected");
      } else {
        Serial.printf("[CLOUD] MQTT connect failed, state=%d\n", mqtt.state());
        cloudTls.stop();
        nextTry = millis() + backoff;
        backoff = min<uint32_t>(backoff * 2, 60000);
      }
      vTaskDelay(pdMS_TO_TICKS(50));
      continue;
    }

    // ---- Đã kết nối ----
    netInternet = true;
    mqtt.loop();

    CloudAck a;
    while (xQueueReceive(cloudAckQueue, &a, 0) == pdTRUE) {
      char buf[96];
      snprintf(buf, sizeof(buf), "{\"id\":\"%s\",\"ok\":%s,\"reason\":\"%s\"}", a.id, a.ok ? "true" : "false", a.reason);
      mqtt.publish(topicAck, buf);
    }

    if ((cloudStateDirty || millis() - lastPub >= 2000) && cloudStateLen > 0) {
      size_t n = 0;
      if (xSemaphoreTake(stateMutex, pdMS_TO_TICKS(5)) == pdTRUE) {
        n = cloudStateLen;
        memcpy(pubBuf, cloudStateBuf, n + 1);
        xSemaphoreGive(stateMutex);
      }
      if (n) {
        mqtt.publish(topicState, (const uint8_t*)pubBuf, n, true);
        lastPub = millis();
        cloudStateDirty = false;
      }
    }
    vTaskDelay(pdMS_TO_TICKS(20));
  }
}

// ================================================================
// HTTP ROUTES cấu hình (chỉ trên web LOCAL của ESP32)
// ================================================================
static void netRegisterRoutes(WebServer& srv) {
  // Đọc cấu hình (KHÔNG trả mật khẩu)
  srv.on("/api/netcfg", HTTP_GET, [&srv]() {
    JsonDocument d;
    xSemaphoreTake(netCfgMutex, portMAX_DELAY);
    d["staSsid"] = netCfg.staSsid;
    d["staHasPass"] = netCfg.staPass[0] != 0;
    d["cloudEnabled"] = netCfg.cloudEnabled;
    d["mqttHost"] = netCfg.mqttHost;
    d["mqttPort"] = netCfg.mqttPort;
    d["deviceId"] = netCfg.deviceId;
    d["mqttUser"] = netCfg.mqttUser;
    d["mqttHasPass"] = netCfg.mqttPass[0] != 0;
    d["dashUrl"] = netCfg.dashUrl;
    JsonArray sv = d["saved"].to<JsonArray>();
    for (uint8_t i = 0; i < savedCount; i++) { JsonObject o = sv.add<JsonObject>(); o["ssid"] = savedNets[i].ssid; o["hasPass"] = savedNets[i].pass[0] != 0; }
    bool up = WiFi.status() == WL_CONNECTED;
    d["staConnected"] = up;
    d["staRssi"] = up ? WiFi.RSSI() : 0;
    d["staTrying"] = staPhase == STA_TRY || staPhase == STA_SCAN;
    d["lastFailSsid"] = staLastFailSsid;
    d["lastReason"] = staLastReason;
    d["lastReasonText"] = staLastFailSsid[0] ? netReasonText(staLastReason) : "";
    xSemaphoreGive(netCfgMutex);
    String out; serializeJson(d, out);
    srv.sendHeader("Cache-Control", "no-store");
    srv.send(200, "application/json", out);
  });

  // Thêm mạng (ssid, pass), quên một mạng (forget=<ssid>) hoặc xóa toàn bộ (clear=1). Mật khẩu không bao giờ gửi ra web.
  srv.on("/api/wifi", HTTP_POST, [&srv]() {
    xSemaphoreTake(netCfgMutex, portMAX_DELAY);
    if (srv.arg("clear") == "1") {
      savedCount = 0; netCfg.staSsid[0] = 0; netCfg.staPass[0] = 0;
    } else if (srv.hasArg("forget")) {
      String f = srv.arg("forget");
      netSavedRemove(f.c_str());
      if (f == netCfg.staSsid) { netCfg.staSsid[0] = 0; netCfg.staPass[0] = 0; }
    } else {
      String ssid = srv.arg("ssid"), pass = srv.arg("pass");
      if (ssid.length() < 1 || ssid.length() > 32 || pass.length() > 63 || (pass.length() > 0 && pass.length() < 8)) {
        xSemaphoreGive(netCfgMutex);
        srv.send(400, "text/plain", "SSID 1-32 ky tu, mat khau 8-63 ky tu (hoac de trong)");
        return;
      }
      netSavedAdd(ssid.c_str(), pass.c_str());
    }
    netSavedPersist();
    netSaveConfig();
    xSemaphoreGive(netCfgMutex);
    staReconfigure = true;
    cloudReconfigure = true;
    srv.send(200, "text/plain", "OK");
  });

  // Quét Wi-Fi bất đồng bộ (không chặn loop)
  srv.on("/api/wifi/scan", HTTP_GET, [&srv]() {
    if (netAutoScan) { srv.send(200, "application/json", "{\"running\":true}"); return; }   // ESP32 đang tự quét để kết nối
    int n = WiFi.scanComplete();
    if (n == WIFI_SCAN_FAILED) { WiFi.scanNetworks(true, false); srv.send(200, "application/json", "{\"running\":true}"); return; }
    if (n == WIFI_SCAN_RUNNING) { srv.send(200, "application/json", "{\"running\":true}"); return; }
    JsonDocument d;
    d["running"] = false;
    JsonArray arr = d["networks"].to<JsonArray>();
    for (int i = 0; i < n && i < 20; i++) {
      if (WiFi.SSID(i).length() == 0) continue;
      JsonObject o = arr.add<JsonObject>();
      o["ssid"] = WiFi.SSID(i);
      o["rssi"] = WiFi.RSSI(i);
    }
    WiFi.scanDelete();
    String out; serializeJson(d, out);
    srv.send(200, "application/json", out);
  });

  srv.on("/api/cloud", HTTP_POST, [&srv]() {
    String host = srv.arg("host"), dev = srv.arg("dev"), user = srv.arg("user"), pass = srv.arg("pass"), url = srv.arg("url");
    long port = srv.arg("port").toInt();
    bool en = srv.arg("en") == "1";
    if (host.length() > 96 || user.length() > 64 || pass.length() > 96 || url.length() > 120 || port < 1 || port > 65535 ||
        (dev.length() > 0 && !validDeviceId(dev)) || (en && (host.length() == 0 || dev.length() == 0))) {
      srv.send(400, "text/plain", "Cau hinh Cloud khong hop le (can host, device id [A-Za-z0-9_-])");
      return;
    }
    if (url.length() > 0 && !url.startsWith("https://")) { srv.send(400, "text/plain", "URL Dashboard phai bat dau bang https://"); return; }
    xSemaphoreTake(netCfgMutex, portMAX_DELAY);
    netCfg.cloudEnabled = en;
    strlcpy(netCfg.mqttHost, host.c_str(), sizeof(netCfg.mqttHost));
    netCfg.mqttPort = (uint16_t)port;
    strlcpy(netCfg.deviceId, dev.c_str(), sizeof(netCfg.deviceId));
    strlcpy(netCfg.mqttUser, user.c_str(), sizeof(netCfg.mqttUser));
    if (pass.length() > 0) strlcpy(netCfg.mqttPass, pass.c_str(), sizeof(netCfg.mqttPass));
    strlcpy(netCfg.dashUrl, url.c_str(), sizeof(netCfg.dashUrl));
    netSaveConfig();
    xSemaphoreGive(netCfgMutex);
    cloudReconfigure = true;
    srv.send(200, "text/plain", "OK");
  });
}

// ================================================================
// KHỞI TẠO (gọi cuối setup(), sau khi AP + WebServer đã chạy)
// ================================================================
static void cloudSetup(WebServer& srv) {
  netCfgMutex = xSemaphoreCreateMutex();
  stateMutex = xSemaphoreCreateMutex();
  cloudCmdQueue = xQueueCreate(8, sizeof(CloudCmd));
  cloudAckQueue = xQueueCreate(8, sizeof(CloudAck));
  memset(seenCmds, 0, sizeof(seenCmds));
  netLoadConfig();
  netApplyCloudDefaults();
  netRegisterRoutes(srv);
  // Task Cloud: Core 1 (cùng loop/TFT), ưu tiên 1 -> KHÔNG dùng Core 0 của motorTask
  xTaskCreatePinnedToCore(cloudTask, "cloudTask", 10240, NULL, 1, NULL, 1);
  Serial.printf("[NET] Router SSID: %s | Cloud: %s (%s)\n",
                netCfg.staSsid[0] ? netCfg.staSsid : "(chua cau hinh)",
                netCfg.cloudEnabled ? "ON" : "OFF", netCfg.mqttHost);
}
