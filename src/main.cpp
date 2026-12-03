/*
  ================================================================
  SOLAR TRACKER - ESP32 38 PIN
  TFT 2.8" ILI9341 320x240 + XPT2046 TOUCH
  INA219 x2:
    - INA219 #1 (0x40): đo PV
    - INA219 #2 (0x41): đo ắc quy
  Motor driver: M1 dùng TMC2208 (Hộp số 1:51), M2 dùng TMC2208/A4988 (NEMA 17 42x48mm, Nhông 20T:60T tỉ số 3:1, Hãm phanh mềm)
  Wi-Fi AP + WebSocket + Web Dashboard
  4 MODULE CẢM BIẾN QUANG TRỞ LM393 4 CHÂN (ADC1 - CHÂN AO):
    - TL (Trên Trái) = GPIO 36 (SENSOR_VP)
    - TR (Trên Phải) = GPIO 39 (SENSOR_VN)
    - BL (Dưới Trái) = GPIO 32
    - BR (Dưới Phải) = GPIO 33
  ================================================================

  GIAO DIỆN TFT:
    SCREEN_HOME     = Trang chủ
    SCREEN_MEASURE  = Đo PV + ắc quy
    SCREEN_TRACKING = Điều khiển & Giám sát bám hướng (LDR + Motor)
    SCREEN_SETTING  = Thông tin hệ thống & Cấu hình chân

  LƯU Ý KẾT NỐI:
    - TFT: CS=5, DC=2, RST=16, MOSI=23, MISO=19, SCK=18, BL=27
    - TOUCH: CS=17, XPT2046 giao tiếp SPI polling (không cần chân IRQ phần cứng)
    - I2C: SDA=21, SCL=22
    - DRIVER: M1 TMC2208 (STEP=25, DIR=14, Hộp số 1:51); M2 (STEP=26, DIR=15, Nhông 20T:60T tỉ số 3:1 có phanh mềm); EN chung=4
    - LM393 4P (AO): TL=36, TR=39, BL=32, BR=33 (Tất cả thuộc ADC1, chân DO để trống, an toàn tuyệt đối khi bật Wi-Fi)
*/

#include <Arduino.h>
#include <WiFi.h>
#include "esp_wifi.h"
#include "soc/soc.h"
#include "soc/rtc_cntl_reg.h"

#include <WebServer.h>
#include <WebSocketsServer.h>
#include <WiFiUdp.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <SPI.h>
#include <Preferences.h>
#include <HTTPClient.h>
#include <WiFiClientSecure.h>
#include <time.h>
#include <qrcode.h>   // ricmoo/QRCode: tao ma QR ngay tren ESP32
#include <Adafruit_GFX.h>
#include <Adafruit_ILI9341.h>
#include <XPT2046_Touchscreen.h>
#include <Adafruit_INA219.h>
#include "soc/soc.h"
#include "soc/rtc_cntl_reg.h"

// ================================================================
// 1. WIFI
// ================================================================
const char* AP_SSID = "SOLAR_TRACKER";
const char* AP_PASS = "CHANGE_ME";

WebServer server(80);
WebSocketsServer ws(81);

// ================================================================
// 2. PIN CONFIGURATION
// ================================================================
#define PIN_I2C_SDA 21
#define PIN_I2C_SCL 22

#define TFT_CS   5
#define TFT_DC   2
#define TFT_RST  16
#define TFT_MOSI 23
#define TFT_MISO 19
#define TFT_SCK  18
#define TFT_BL   27

#define TOUCH_CS  17
#define TOUCH_IRQ 255 // Không dùng IRQ vật lý, XPT2046 dùng SPI polling

#define M1_STEP 25
#define M1_DIR  14
#define M2_STEP 26
#define M2_DIR  15
#define TMC_EN  4

// 4 MODULE CẢM BIẾN QUANG TRỞ LM393 4 CHÂN (DÙNG CHÂN AO NỐI ADC1 - CHÂN DO ĐỂ TRỐNG - AN TOÀN KHI BẬT WI-FI)
#define PIN_LDR_TL 36 // SENSOR_VP / SP - Module LM393 4P Trên Trái (Top-Left) - Chân AO
#define PIN_LDR_TR 39 // SENSOR_VN / SN - Module LM393 4P Trên Phải (Top-Right) - Chân AO
#define PIN_LDR_BL 32 // GPIO 32 (D32)   - Module LM393 4P Dưới Trái (Bottom-Left) - Chân AO
#define PIN_LDR_BR 33 // GPIO 33 (D33)   - Module LM393 4P Dưới Phải (Bottom-Right) - Chân AO

// CẢM BIẾN NHIỆT ĐỘ & ĐỘ ẨM DHT11
#define PIN_DHT11  13 // GPIO 13 - Chân dữ liệu DATA của DHT11

// NÚT NHẤN VẬT LÝ RỜI, RELAY QUẠT & ĐÈN BÁO NGUỒN
#define PIN_BTN_RESTART 35 // GPIO 35 (INPUT ONLY, cần trở kéo ngoài 10k lên 3.3V) - Nút khởi động lại mềm (Soft Reset)
#define PIN_ESTOP       34 // GPIO 34 (INPUT ONLY, cần trở kéo ngoài 10k lên 3.3V) - Nút dừng khẩn cấp (Emergency Stop)
#define ESTOP_NC        true // true: E-STOP dùng tiếp điểm THƯỜNG ĐÓNG (NC) GPIO34-GND: nhấn HOẶC đứt dây -> HIGH -> DỪNG (an toàn khi hỏng)
                             // false: tiếp điểm THƯỜNG HỞ (NO) như cũ: nhấn -> LOW -> DỪNG
#define PIN_RELAY_FAN   12 // GPIO 12 - Điều khiển Module Relay 1 kênh 5VDC bật quạt làm mát 12V
#define PIN_LED_POWER   0  // GPIO 0  - Đèn báo nguồn (Active-LOW: Anode nối 3.3V, kéo LOW để SÁNG -> chống kẹt Bootloader)

#define RELAY_FAN_ON    HIGH
#define RELAY_FAN_OFF   LOW
#define LED_POWER_ON    LOW
#define LED_POWER_OFF   HIGH

// ================================================================
// 3. THIẾT BỊ NGOẠI VI & BỘ NHỚ LƯU TRỮ
// ================================================================
Adafruit_ILI9341 tft(TFT_CS, TFT_DC, TFT_RST);
XPT2046_Touchscreen touch(TOUCH_CS);

// INA219 #1 = PV, mặc định 0x40
Adafruit_INA219 inaPV(0x40);

// INA219 #2 = Battery, đặt A0=1 => 0x41
Adafruit_INA219 inaBattery(0x41);

// Preferences (NVS Flash) để lưu góc motor, điện năng và hiệu chuẩn khi mất điện
Preferences prefs;
unsigned long lastPrefSave = 0;
float lastSavedM1 = 90.0f;
float lastSavedM2 = 60.0f;

// Forward declarations
void stopMotors();
void disableDrivers();
void manualStepM1(float deltaDeg);
void manualStepM2(float deltaDeg);
void startManualHoldM1(bool right);
void startManualHoldM2(bool up);
extern bool screenNeedsRedraw;
extern volatile float motor1Angle;
extern volatile float motor2Angle;
extern float solarEnergyWh;
extern float batteryEnergyWh;

// Biến đọc nút bấm vật lý rời khởi động lại an toàn
unsigned long lastRestartBtnPress = 0;
unsigned long lastBootBtnPress = 0;
bool btnRestartReady = false; // Chỉ kích hoạt khi GPIO 35 đã ở mức HIGH (đã gắn trở kéo 10k lên 3.3V)

void restartSystemSafely() {
  Serial.println(F("[BUTTON] Phat hien nhan nut KHOI DONG LAI! Dang luu du lieu & Reset ESP32..."));
  stopMotors();
  disableDrivers();
  // Lưu tọa độ góc hiện tại và điện năng tích lũy vào Flash NVS trước khi khởi động lại
  prefs.putFloat("m1Angle", motor1Angle);
  prefs.putFloat("m2Angle", motor2Angle);
  prefs.putFloat("pvWh", solarEnergyWh);
  prefs.putFloat("batWh", batteryEnergyWh);
  delay(100);
  ESP.restart(); // Khởi động lại vi điều khiển an toàn (giữ nguyên toàn bộ dữ liệu cấu hình trong NVS)
}

// Biến đọc nút dừng khẩn cấp E-Stop và khởi động lại
bool btnEstopReady = false;
bool isEmergencyStop = false;
bool systemPowerLed = true;

// Quản lý Relay Quạt 12V
float fanTempThreshold = 38.0f; // Ngưỡng nhiệt độ bật quạt (°C)
bool fanRelayState = false;     // Trạng thái Relay quạt: false = Tắt, true = Bật
uint8_t fanMode = 0;            // Chế độ quạt: 0 = TỰ ĐỘNG theo nhiệt độ, 1 = BẬT tay, 2 = TẮT tay (mặc định TỰ ĐỘNG mỗi lần khởi động)

void checkPhysicalButtons() {
  // 1. Kiểm tra trạng thái chân GPIO 35 (Nút Soft Restart rời ngoài):
  if (digitalRead(PIN_BTN_RESTART) == HIGH) {
    btnRestartReady = true;
  }

  // Khi chân đã có trở kéo (HIGH), nếu nhấn nút nối xuống GND -> đọc được LOW
  if (btnRestartReady && digitalRead(PIN_BTN_RESTART) == LOW) {
    if (lastRestartBtnPress == 0) {
      lastRestartBtnPress = millis();
    } else if (millis() - lastRestartBtnPress >= 1500) { // Giữ nút 1.5 giây để kích hoạt
      restartSystemSafely();
    }
  } else {
    lastRestartBtnPress = 0;
  }

  // 2. Nút Dừng Khẩn Cấp (E-Stop - GPIO 34, input-only, trở kéo ngoài 10k lên 3.3V)
  //    NC (ESTOP_NC = true): bình thường tiếp điểm đóng -> LOW; nhấn nút hoặc đứt dây -> HIGH -> DỪNG.
  //    NO (ESTOP_NC = false): nhấn -> LOW -> DỪNG (chỉ kích hoạt sau khi đã đọc thấy HIGH một lần, chống chân thả nổi lúc khởi động).
  //    Lọc nhiễu: mức phải giữ ổn định 30 ms mới được chấp nhận (nhiễu từ dây motor không gây dừng giả).
  static bool estopRaw = false, estopStable = false, estopByHw = false;
  static unsigned long estopChangeMs = 0;
  bool level = digitalRead(PIN_ESTOP) == HIGH;
  if (!ESTOP_NC && level) btnEstopReady = true;
  bool pressedNow = ESTOP_NC ? level : (btnEstopReady && !level);
  if (pressedNow != estopRaw) { estopRaw = pressedNow; estopChangeMs = millis(); }
  if (estopRaw != estopStable && millis() - estopChangeMs >= 30) estopStable = estopRaw;

  if (estopStable) {                       // nút đang nhấn (hoặc đứt dây ở chế độ NC): luôn giữ E-STOP, lệnh web không gỡ được
    if (!estopByHw) Serial.println(F("[ESTOP] !!! KÍCH HOẠT DỪNG KHẨN CẤP PHẦN CỨNG (E-STOP) !!!"));
    estopByHw = true;
    if (!isEmergencyStop) {
      isEmergencyStop = true;
      stopMotors();
      disableDrivers();
      digitalWrite(PIN_RELAY_FAN, RELAY_FAN_OFF);
      fanRelayState = false;
      systemPowerLed = false;
      screenNeedsRedraw = true;
    }
  } else if (estopByHw) {                  // vừa nhả nút: chỉ gỡ E-STOP do CHÍNH NÚT gây ra (E-STOP bật từ web vẫn giữ nguyên)
    estopByHw = false;
    if (isEmergencyStop) {
      isEmergencyStop = false;
      digitalWrite(PIN_LED_POWER, LED_POWER_ON);
      systemPowerLed = true;
      Serial.println(F("[ESTOP] Đã giải phóng E-Stop. Hệ thống sẵn sàng hoạt động trở lại."));
      screenNeedsRedraw = true;
    }
  }
}

// Dữ liệu đọc từ DHT11
float dhtTemperature = 0.0f;
float dhtHumidity = 0.0f;
bool dhtOK = false;
unsigned long lastDHTRead = 0;
int dhtFailCount = 0;
uint16_t dhtLowUs[41], dhtHighUs[41]; int dhtLastBit = -1;   // chan doan: do rong xung cua lan doc gan nhat
uint8_t dhtRaw[5]; uint32_t dhtS1us = 0, dhtS2us = 0;
uint32_t dhtErr[6] = {0,0,0,0,0,0}, dhtOkCnt = 0;   // chan doan: 0 khong tra loi,1 LOW dau,2 HIGH dau,3 mat xung LOW bit,4 mat xung HIGH bit,5 checksum/ngoai dai
const int DHT_FAIL_LIMIT = 12;   // chi bao LOI sau 12 lan doc hong lien tiep (~15 s), giu gia tri tot gan nhat de khong chap chon

// Độ lệch bù sai số quang trở LDR (Calibration Offsets)
int calOffsetTL = 0;
int calOffsetTR = 0;
int calOffsetBL = 0;
int calOffsetBR = 0;
float calGain[4] = {1.0f, 1.0f, 1.0f, 1.0f};   // hệ số NHÂN cân bằng sáng cho TL, TR, BL, BR (đúng ở mọi mức sáng, khác với offset cộng)
int ldrRawIn[4] = {0, 0, 0, 0};                // ADC thô đã đảo chiều (0-4095), trước hiệu chuẩn: dùng để phát hiện bão hòa
bool ldrSat = false;                           // true nếu có cảm biến chạm trần ADC (>= 4000)
String calMsg = "";                            // kết quả lần cân bằng sáng gần nhất

// ================================================================
// 4. KÍCH THƯỚC MÀN HÌNH
// ================================================================
#define SCREEN_W 320
#define SCREEN_H 240

// ================================================================
// 5. TOUCH CALIBRATION
// ================================================================
#define TOUCH_X_MIN 200
#define TOUCH_X_MAX 3900
#define TOUCH_Y_MIN 200
#define TOUCH_Y_MAX 3900

const unsigned long TOUCH_DEBOUNCE_MS = 180;
unsigned long lastTouch = 0;

// Trạng thái nhấn giữ (Press & Hold) trên màn hình cảm ứng TFT
enum TouchHoldTarget {
  HOLD_NONE = 0,
  HOLD_M1_LEFT,
  HOLD_M1_RIGHT,
  HOLD_M2_LEFT,
  HOLD_M2_RIGHT
};
TouchHoldTarget currentHoldTarget = HOLD_NONE;
unsigned long touchStartTime = 0;
bool isHoldingFast = false;

// ================================================================
// 6. MOTOR & BÁM HƯỚNG MẶT TRỜI
// ================================================================
// Thông số động cơ NEMA 17 (1.8 deg = 200 bước/vòng)
// M1 dùng TMC2208 (1/8 vi bước = 1600 bước/vòng qua hộp số 1:51)
// M2 dùng TMC2208/A4988 (1/8 vi bước = 1600 bước/vòng, qua nhông 20T:60T tỉ số giảm tốc 3:1 có Phanh mềm)
const float MOTOR_STEP_DEG = 1.8f;
const int MICROSTEPS_M1 = 8; // Driver M1 chạy 1/8 vi bước (1600 bước/vòng)
const int MICROSTEPS_M2 = 8; // Driver M2 chạy 1/8 vi bước (1600 bước/vòng chuẩn socket PCB)

// Tỉ số truyền cơ cấu giảm tốc
const float GEAR_RATIO_M1 = 51.0f;   // Động cơ trục X (M1) gắn hộp số giảm tốc 1:51
const float GEAR_RATIO_M2 = 3.682f;  // Động cơ trục Y (M2): Tỉ lệ truyền Puly đai GT2 có bù chuẩn xác 180°

// Số bước thực tế trên mỗi độ quay của trục ra khung pin
const float STEPS_PER_DEG_M1 = (360.0f / MOTOR_STEP_DEG * MICROSTEPS_M1) / 360.0f * GEAR_RATIO_M1; // 4.4444 * 51    = 226.6667 bước/độ
const float STEPS_PER_DEG_M2 = (360.0f / MOTOR_STEP_DEG * MICROSTEPS_M2) / 360.0f * GEAR_RATIO_M2; // 4.4444 * 3.682 = 16.3636 bước/độ (2945 bước / 180 độ)

// Chu kỳ phát xung bước cơ sở (us) chuẩn hóa cho MS1=LOW, MS2=LOW (1/8 vi bước = 1600 bước/vòng)
const uint32_t BASE_STEP_INTERVAL_M1 = 265;  // 265us cho M1 (~6.6 độ/giây, tăng 20% tốc độ cơ sở)
const uint32_t BASE_STEP_INTERVAL_M2 = 1000; // 1000us cho M2 (~22 độ/giây, tăng 20% tốc độ cơ sở) // 1200us cho M2 (~18.3 độ/giây, vượt qua dải cộng hưởng rung, chạy siêu êm và mượt)
const uint32_t STEP_PULSE_US = 10;

// Tùy chỉnh tốc độ động cơ (5 mức: 1=50%, 2=75%, 3=100%, 4=150%, 5=200%)
int motorSpeedLevel = 3; // Mặc định mức 3 (Tối ưu độ êm ái và mô-men xoắn cao)
uint32_t stepIntervalM1 = BASE_STEP_INTERVAL_M1;
uint32_t stepIntervalM2 = BASE_STEP_INTERVAL_M2;

// Biến quản lý gia tốc mềm (Soft Acceleration) cho Motor 1
volatile uint32_t currentIntervalM1 = 320;
volatile uint32_t targetIntervalM1 = 320;
volatile uint32_t rampStepCountM1 = 0;

// Biến quản lý gia tốc mềm (Soft Acceleration) và hãm phanh mềm (Soft Deceleration) cho Motor 2
volatile uint32_t currentIntervalM2 = 1600;
volatile uint32_t targetIntervalM2 = 1200;
volatile uint32_t rampStepCountM2 = 0;
volatile bool m2DecelStopping = false; // Cờ báo hiệu đang hãm phanh mềm mượt mà
volatile int m2DecelSteps = 0;         // Số bước phanh mềm còn lại

// Biến quản lý điều khiển thủ công theo nấc (10 độ) và nhấn giữ (Hold tăng tốc)
volatile long targetStepsRemainingM1 = 0;
volatile long targetStepsRemainingM2 = 0;
volatile bool manContinuousHoldM1 = false;
volatile bool manContinuousHoldM2 = false;

const char* getSpeedText() {
  switch (motorSpeedLevel) {
    case 1: return "50% (SLOW)";
    case 2: return "75% (MED-)";
    case 3: return "100% (NORM)";
    case 4: return "150% (FAST)";
    case 5: return "200% (TURBO)";
    default: return "50% (SLOW)";
  }
}

const char* getSpeedShortText() {
  switch (motorSpeedLevel) {
    case 1: return "50%";
    case 2: return "75%";
    case 3: return "100%";
    case 4: return "150%";
    case 5: return "200%";
    default: return "50%";
  }
}

int getSpeedPercent() {
  switch (motorSpeedLevel) {
    case 1: return 50;
    case 2: return 75;
    case 3: return 100;
    case 4: return 150;
    case 5: return 200;
    default: return 50;
  }
}

void applySpeedLevel(int level) {
  motorSpeedLevel = constrain(level, 1, 5);
  prefs.putInt("spdLevel", motorSpeedLevel);

  // Chu kỳ xung tối ưu triệt tiêu rung giật & cộng hưởng cơ khí trên MS1=LOW, MS2=LOW (+20% tốc độ cơ sở)
  switch (motorSpeedLevel) {
    case 1: stepIntervalM1 = 375; stepIntervalM2 = 1250; break; // Mức 1 (+20% tốc độ)
    case 2: stepIntervalM1 = 315; stepIntervalM2 = 1125; break; // Mức 2 (+20% tốc độ)
    case 3: stepIntervalM1 = 265; stepIntervalM2 = 1000; break; // Mức 3 (Chuẩn +20%: chạy rất êm, khỏe, không mất bước)
    case 4: stepIntervalM1 = 200; stepIntervalM2 = 790;  break; // Mức 4 (+20% tốc độ)
    case 5: stepIntervalM1 = 150; stepIntervalM2 = 625;  break; // Mức 5 (Turbo +20%)
    default: stepIntervalM1 = 265; stepIntervalM2 = 1000; break;
  }
  if (!manContinuousHoldM1) {
    targetIntervalM1 = stepIntervalM1;
  }
  if (!manContinuousHoldM2) {
    targetIntervalM2 = stepIntervalM2;
  }
}

void increaseSpeedLevel() {
  applySpeedLevel(motorSpeedLevel + 1);
}

void decreaseSpeedLevel() {
  applySpeedLevel(motorSpeedLevel - 1);
}

void cycleSpeedLevel() {
  int nextLvl = motorSpeedLevel + 1;
  if (nextLvl > 5) nextLvl = 1;
  applySpeedLevel(nextLvl);
}

// FreeRTOS Task riêng biệt trên Core 0 cho động cơ (100% không ảnh hưởng màn hình/WiFi/Web)
TaskHandle_t motorTaskHandle = NULL;

const float MIN_ANGLE = 0.0f;
const float MAX_ANGLE = 180.0f;

volatile long motor1Steps = 0;
volatile long motor2Steps = 0;

volatile float motor1Angle = 90.0f; // Trục X (Motor 1)
volatile float motor2Angle = 90.0f; // Trục Y (Motor 2)

enum MotorState {
  STOPPED,
  MOVING_LEFT,
  MOVING_RIGHT,
  MOVING_Y_LEFT,
  MOVING_Y_RIGHT
};

volatile MotorState m1State = STOPPED;
volatile MotorState m2State = STOPPED;

volatile bool m1Running = false;
volatile bool m2Running = false;
volatile bool m1DirRight = true;
volatile bool m2DirRight = true;
bool autoMode = true; // Mặc định bật chế độ tự động bám theo ánh sáng

// ===== CHẾ ĐỘ MÔ PHỎNG (liên kết MATLAB) =====
// simMode = true: tắt AUTO bám nắng thật, MATLAB gửi góc đích qua m1_goto/m2_goto (chỉ nhận khi đang MÔ PHỎNG).
// Chỉ bật/tắt được tại chỗ (TFT hoặc web nội bộ). Thuật toán bám nắng/MPPT KHÔNG đổi.
// Watchdog: 10 s không có sim_ping / goto / gói UDP "P" từ MATLAB -> tự về chế độ THẬT.
bool simMode = false;
bool simPrevAuto = true;
unsigned long simLastMs = 0;
const unsigned long SIM_TIMEOUT_MS = 10000;
unsigned long udpHelloMs = 0;       // lần cuối MATLAB gửi gói UDP (dùng cho chấm xanh/đỏ trên TFT)
String i2cFoundStr = "?";           // kết quả quét I2C gần nhất, ví dụ "0x40,0x41"

// Quản lý tiết kiệm điện và chống nóng Motor/Driver (Auto-Sleep / Idle Power Cut ngay sau 0.8 giây đứng yên)
volatile bool driversEnabled = false;
volatile unsigned long lastMotorActiveTime = 0;
const unsigned long DRIVER_AUTO_SLEEP_MS = 800; // Tự động ngắt điện driver (TMC_EN=HIGH) sau 0.8 giây đứng yên để Motor 2 mát lạnh 100%
// KHÓA CỨNG TRỤC MOTOR 2: true = driver luôn cấp dòng giữ (không Auto-Sleep, không ngắt khi dừng),
// gió/tác động ngoài không xoay được trục. Nhả khi E-STOP, khởi động lại, hoặc ban đêm đã về 0° (NIGHT_HOLD).
// Lưu ý: TMC_EN dùng chung -> Motor 1 cũng được giữ. Đặt false để quay lại chế độ Auto-Sleep cũ.
const bool MOTOR2_HARD_LOCK = true;

// ================================================================
// 7. CẤU HÌNH TẬP TRUNG THUẬT TOÁN HYBRID TRACKING 2 GIAI ĐOẠN
// ================================================================

// 1. Cấu hình hiệu chuẩn riêng 4 cảm biến LDR (AO): mốc tối/sáng theo ADC thô 0–4095, đầu ra chuẩn hoá 0–1000
const bool LM393_INVERT_ANALOG = true;

struct LDRCalibration {
  int adcDark;   // Giá trị ADC khi tối hoàn toàn
  int adcBright; // Giá trị ADC khi sáng mạnh
};

// Cấu hình ADC dark & bright cho từng cảm biến (trên thang inverted 0-4095: tối ~ 150, sáng ~ 3950)
LDRCalibration calLDR[4] = {
  { 150, 4090 }, // TL: Trên Trái (GPIO 36)
  { 150, 4090 }, // TR: Trên Phải (GPIO 39)
  { 150, 4090 }, // BL: Dưới Trái (GPIO 32)
  { 150, 4090 }  // BR: Dưới Phải (GPIO 33)
};

float LDR_EMA_ALPHA = 0.20f; // Hệ số lọc EMA (alpha = 0.20)
static float ldrFiltered[4] = { 0, 0, 0, 0 };
static bool ldrFilterInit = false;

int ldrTL = 0;
int ldrTR = 0;
int ldrBL = 0;
int ldrBR = 0;

int avgTop = 0;
int avgBottom = 0;
int avgLeft = 0;
int avgRight = 0;
int avgLight = 0;

// 2. Giá trị ánh sáng 4 hướng & sai lệch điều khiển (%):
// dL = (TL + BL) / 2
// dR = (TR + BR) / 2
// dT = (TL + TR) / 2
// dB = (BL + BR) / 2
float dL = 0.0f;
float dR = 0.0f;
float dT = 0.0f;
float dB = 0.0f;

float errM2 = 0.0f; // Sai lệch Trái/Phải điều khiển Motor 2 (%)
float errM1 = 0.0f; // Sai lệch Trên/Dưới điều khiển Motor 1 (%)

// Biến hiển thị tương thích Web Dashboard & Màn hình TFT
float diffHorizontal = 0.0f;   // sai lệch trái-phải (%), = errM2, gửi lên web
float diffVertical = 0.0f;     // sai lệch trên-dưới (%), = errM1

// 3. Cấu hình đảo chiều động cơ theo cơ cấu cơ khí thực tế
#define MOTOR1_INVERT_DIR true   // true: Đảo chiều Motor 1 (Trục Đứng) theo chiều lắp đặt cơ khí thực tế
#define MOTOR2_INVERT_DIR false  // false: Giữ nguyên chiều Motor 2 (Trục Ngang)

// Cấu hình góc HOME và giới hạn hành trình vật lý an toàn cho Motor 1 (Trục Đứng)
// M1 chỉ quay trong 20°–160° (tổng 140°): bớt 20° ở mỗi đầu so với 0°–180° cũ để tránh va cơ khí.
// Vị trí ban đêm của M1 = 20° (đầu dưới mới, trước đây là 0°).
float MOTOR1_HOME_ANGLE = 20.0f;
float MOTOR1_MIN_ANGLE  = 20.0f;
float MOTOR1_MAX_ANGLE  = 160.0f;
float MOTOR1_SLOW_ZONE  = 10.0f; // Vùng giảm tốc độ khi tiến gần giới hạn hành trình (10 độ)

// Cấu hình góc HOME và giới hạn hành trình an toàn cho Motor 2 (Trục Ngang)
float MOTOR2_HOME_ANGLE = 0.0f;
float MOTOR2_MIN_ANGLE  = 0.0f;
float MOTOR2_MAX_ANGLE  = 180.0f;
float MOTOR2_SLOW_ZONE  = 10.0f;

// Giới hạn an toàn trong chế độ tự động bám nắng ban ngày (AUTO):
// Chặn trước các vùng lật quá cơ khí (0°–50° và 140°–180°)
const float AUTO_MIN_M1 = 20.0f;  // = MOTOR1_MIN_ANGLE (trước đây 15° khi giới hạn cứng là 0°)
const float AUTO_MAX_M1 = 160.0f; // = MOTOR1_MAX_ANGLE (trước đây 165° khi giới hạn cứng là 180°)

// ================================================================
// CÔNG TẮC HÀNH TRÌNH M2 QUA PCF8574T (I2C 0x20) + DÒ GỐC M2 KHI KHỞI ĐỘNG
//   CT1 (P0) ở 0°, CT2 (P1) ở 180°. Tiếp điểm NC nối GND: chưa chạm = LOW, chạm = HIGH.
//   Đứt dây / rút giắc cũng đọc HIGH = "đang chạm" -> motor dừng (an toàn).
//   Mất nguồn thì góc M2 đếm bước không còn tin được -> MỖI LẦN CẤP NGUỒN tự dò gốc:
//   quay về CT1 (nhanh) -> lùi ra -> chạm lại chậm -> đặt 0° -> quay tới CT2 -> đo hành trình ~180° -> về 90° -> AUTO.
// ================================================================
#define PCF_ADDR     0x20
#define PCF_BIT_CT1  0
#define PCF_BIT_CT2  1
bool pcfOK = false;                 // PCF8574T trả lời trên bus I2C
volatile bool ct1Hit = false;       // CT1 đang chạm (hoặc đứt dây)
volatile bool ct2Hit = false;       // CT2 đang chạm (hoặc đứt dây)
enum M2HomeState : uint8_t { HM_IDLE, HM_WAIT, HM_SEEK0_FAST, HM_SEEK180, HM_GOTO90, HM_DONE, HM_FAIL };   // chỉ chạm 1 công tắc (gần nhất theo góc đã lưu)
volatile uint8_t m2HomeState = HM_IDLE;
volatile bool m2Homing = false;     // đang dò gốc: chặn mọi lệnh M2 khác, bỏ qua giới hạn mềm 0–180°
bool m2Homed = false;               // góc M2 đã khớp công tắc (dò gốc đạt)
float m2HomeSpan = NAN;             // góc gốc lấy từ công tắc vừa chạm (0 = CT1, 180 = CT2)
char m2HomeMsg[72] = "CHUA DO GOC";
// Khởi động: CHỈ dò gốc khi thật sự mất nguồn, và chờ 30 s cho nguồn ổn định rồi mới quay (chống vòng lặp reset -> dò gốc -> reset)
const unsigned long HOME_BOOT_HOLD_MS = 30000UL;   // chờ sau khi bật nguồn
const uint32_t HOME_SHORT_OFF_S = 30;              // mất nguồn ngắn hơn 30 s (biết nhờ giờ NTP) thì bỏ qua dò gốc
const uint32_t HOME_MAX_BOOT_TRIES = 2;            // tự dò gốc tối đa 2 lần liền mà không xong thì ngừng, chờ người bấm nút
bool homeBootPending = false;
unsigned long homeBootHoldUntil = 0;
uint8_t bootReason = 0;
uint32_t bootCountTotal = 0;
const float HOME_MAX_TRAVEL  = 200.0f;  // quay quá 200° vẫn không chạm công tắc -> lỗi
const float HOME_FAST_HZ     = 150.0f;  // ~9°/s
const unsigned long HOME_TIMEOUT_MS = 120000UL;
const float AUTO_MIN_M2 = 0.0f;   // M2 (trục xoay) quay tự động trọn 0°..180° (chỉ M1 bị giới hạn 20°..160°)
const float AUTO_MAX_M2 = 180.0f;

// 4. Ngưỡng điều khiển quang học Giai đoạn 1 & Vùng trễ (Hysteresis)
const float COARSE_THRESH     = 20.0f; // |E| > 20%: Coarse Tracking (di chuyển nhanh)
const float FINE_THRESH       = 5.0f;  // 5% <= |E| <= 20%: Fine Tracking (di chuyển chậm)
const float HOLD_THRESH       = 3.0f;  // |E| <= 3%: Hold Position (dừng động cơ)

const float HYST_COARSE_ENTER = 22.0f; // Ngưỡng vào Coarse (> 22%)
const float HYST_COARSE_EXIT  = 18.0f; // Ngưỡng hạ về Fine (< 18%)
const float HYST_FINE_ENTER   = 5.0f;  // Ngưỡng thức dậy từ Hold sang Fine (> 5%)
const float HYST_HOLD_ENTER   = 3.0f;  // Ngưỡng dừng vào Hold (<= 3%)

enum TrackingStage {
  STAGE_HOLD = 0,
  STAGE_FINE = 1,
  STAGE_COARSE = 2
};
TrackingStage stageM1 = STAGE_HOLD;
TrackingStage stageM2 = STAGE_HOLD;

// 5. Cấu hình hệ số chống giật động cơ (Anti-Jerk Speed & Acceleration Ramp) - TĂNG 20% TỐC ĐỘ
// Motor 1 - Trục Đứng (Gearbox 1:51 -> 226.67 bước/độ):
float K_SPEED_M1 = 42.0f;   // Hz / % sai lệch (gốc 35.0 * 1.2 = 42.0f)
float F_MIN_M1   = 300.0f;  // Hz (tần số thấp nhất khi chạy, giữ nguyên cho Fine Tracking chính xác)
float F_MAX_M1   = 3360.0f; // Hz (tần số cao nhất ở Coarse, gốc 2800.0 * 1.2 = 3360.0f)
float A_MAX_M1   = 2400.0f; // Hz/s (giới hạn gia tốc / giảm tốc, gốc 2000.0 * 1.2 = 2400.0f)

// Motor 2 - Trục Ngang (Puly GT2 3.682:1 -> 16.36 bước/độ):
float K_SPEED_M2 = 14.4f;   // Hz / % sai lệch (gốc 12.0 * 1.2 = 14.4f)
float F_MIN_M2   = 150.0f;  // Hz (tần số thấp nhất khi chạy, giữ nguyên để chống rung cơ khí puly)
float F_MAX_M2   = 1020.0f; // Hz (tần số cao nhất ở Coarse, gốc 850.0 * 1.2 = 1020.0f)
float A_MAX_M2   = 840.0f;  // Hz/s (giới hạn gia tốc / giảm tốc, gốc 700.0 * 1.2 = 840.0f)

volatile float currentFreqM1 = 0.0f;    // Tần số STEP thực tế hiện tại M1 (Hz)
volatile float targetFreqM1  = 0.0f;    // Tần số STEP mục tiêu M1 (Hz)
volatile uint32_t stepIntervalM1Us = 0; // Chu kỳ phát xung us M1

volatile float currentFreqM2 = 0.0f;    // Tần số STEP thực tế hiện tại M2 (Hz)
volatile float targetFreqM2  = 0.0f;    // Tần số STEP mục tiêu M2 (Hz)
volatile uint32_t stepIntervalM2Us = 0; // Chu kỳ phát xung us M2

// Hướng di chuyển mong muốn (desired direction)
bool desiredDirRightM1 = false; // true = Up (tăng góc), false = Down (giảm góc)
bool desiredDirRightM2 = false; // true = Right (tăng góc), false = Left (giảm góc)

// 6. Giai đoạn 2: Tối ưu công suất INA219 (MPPT P&O)
bool isStage2Active = false;         // Cờ kích hoạt Giai đoạn 2
int consecutiveHoldChecks = 0;       // Đếm số lần liên tiếp cả 2 trục cân bằng <= 3%
int opticalDriftCount = 0;           // Đếm số lần lệch quang học > 5% trong Giai đoạn 2

const float MPPT_STEP_DEG      = 0.5f;  // Bước góc vi phân 0.5 độ
const float MPPT_P_MIN         = 0.10f; // Công suất tối thiểu để kích hoạt P&O (0.10 W)
const float MPPT_P_DEADBAND    = 0.02f; // Vùng trễ công suất chống dao động quanh đỉnh Pmax (0.02 W)
const unsigned long MPPT_INTERVAL_MS = 350; // Chu kỳ 1 bước thử nghiệm (350 ms)

float mpptPrevPower = 0.0f;
bool mpptDirM2 = true; // Chiều thử nghiệm Trục Ngang (Motor 2)
bool mpptDirM1 = true; // Chiều thử nghiệm Trục Đứng (Motor 1)
int mpptAxis = 0;      // 0 = Trục Ngang (M2), 1 = Trục Đứng (M1)
unsigned long lastMpptStep = 0;
int mpptStableCount = 0;

// 7. Bảo vệ ban đêm (Night Mode) - Tự động đưa hai động cơ về vị trí 0°
int NIGHT_ENTER_THRESH = 328; // avgLight < 328: Ngưỡng ánh sáng thấp
int NIGHT_EXIT_THRESH  = 532; // avgLight > 532: Thoát chế độ ban đêm

const unsigned long NIGHT_CONFIRM_MS = 5000; // Phải duy trì tối liên tục 5s để xác nhận ban đêm (tránh bóng mây)
const unsigned long DAY_CONFIRM_MS   = 3000; // Phải duy trì sáng liên tục 3s để thoát ban đêm
bool isNightMode = false;
uint8_t nightMode = 2;                  // MẶC ĐỊNH TẮT (mỗi lần khởi động). 0 = TỰ ĐỘNG (PV < 5 V và sau hoàng hôn), 1 = ÉP VÀO NIGHT, 2 = ÉP TẮT NIGHT (luôn ban ngày)
const float NIGHT_PV_V = 5.0f;           // Điện áp PV dưới ngưỡng này (và sau giờ mặt trời lặn) -> vào NIGHT
float locLat = 10.8f, locLon = 106.7f;   // Vị trí lấy thời tiết / giờ mặt trời lặn (mặc định TP.HCM, đổi trên web)
float outTemp = 0.0f, outHumi = 0.0f;    // Nhiệt độ / độ ẩm ngoài trời (Open-Meteo)
bool wxOK = false;
int sunriseMin = -1, sunsetMin = -1;     // Giờ mọc / lặn (phút trong ngày, giờ địa phương), -1 = chưa biết
char wxMsg[40] = "CHUA LAY";
unsigned long wxLastOkMs = 0;
volatile bool wxForce = false;           // yêu cầu lấy lại thời tiết ngay
uint16_t tftSleepMin = 5;                // Tự tắt màn hình TFT sau N phút không chạm (0 = không bao giờ) - đặt trên web
bool tftAsleep = false, tftWakeSwallow = false;
unsigned long lastActivityMs = 0;

int localMinutes() {                     // phút trong ngày theo giờ địa phương, -1 nếu chưa có giờ NTP
  time_t t = time(nullptr);
  if (t < 1700000000) return -1;
  struct tm tmv; localtime_r(&t, &tmv);
  return tmv.tm_hour * 60 + tmv.tm_min;
}

enum NightHomingState {
  NIGHT_IDLE = 0,
  NIGHT_HOMING,    // Đang điều khiển đồng thời cả 2 động cơ về vị trí ban đêm (M1 20°, M2 0°) với Ramp
  NIGHT_HOLD       // Đã về 0° hoàn tất, dừng động cơ và giữ vị trí
};
NightHomingState nightState = NIGHT_IDLE;

String trackingStatus = "STANDBY";
unsigned long lastTrackUpdate = 0;
const unsigned long TRACK_INTERVAL_MS = 50; // Chu kỳ đánh giá bám hướng (ms) - 20 lần/giây


// ================================================================
// 8. ĐO LƯỜNG NĂNG LƯỢNG (INA219)
// ================================================================
bool inaPVOK = false;
bool inaBatteryOK = false;

float solarVoltage = 0.0f;
float solarCurrent = 0.0f;
float solarPower = 0.0f;
float solarEnergyWh = 0.0f;

float batteryVoltage = 0.0f;
float batteryCurrent = 0.0f;
float batteryPower = 0.0f;
float batteryEnergyWh = 0.0f;

unsigned long lastEnergyCalc = 0;

// % dung lượng (SOC) cho ắc quy chì-axit kín khí VRLA/AGM 12 V (Pinaco PA 12-7.2, 12 V – 7,2 Ah).
// Điện áp chì-axit không giảm tuyến tính theo dung lượng -> dùng bảng điện áp nghỉ (OCV), nội suy giữa các điểm.
static const float SOC_TABLE_V[] = { 11.80f, 12.00f, 12.20f, 12.40f, 12.60f, 12.80f };
static const int   SOC_TABLE_P[] = {   0,     20,     40,     60,     80,    100   };
static const int   SOC_TABLE_N   = sizeof(SOC_TABLE_V) / sizeof(SOC_TABLE_V[0]);

// Điện áp chỉ phản ánh đúng dung lượng khi ắc quy "nghỉ". Khi đang sạc (áp lên 13,5–14,5 V) hoặc
// động cơ đang kéo dòng (áp sụt), giữ nguyên % đo được lần nghỉ gần nhất để số không nhảy sai.
const float SOC_REST_CURRENT_A = 0.30f; // |dòng ắc quy| dưới mức này xem như đang nghỉ

int socFromRestVoltage(float v) {
  if (v <= SOC_TABLE_V[0]) return 0;
  if (v >= SOC_TABLE_V[SOC_TABLE_N - 1]) return 100;
  for (int i = 1; i < SOC_TABLE_N; i++) {
    if (v <= SOC_TABLE_V[i]) {
      float t = (v - SOC_TABLE_V[i - 1]) / (SOC_TABLE_V[i] - SOC_TABLE_V[i - 1]);
      return (int)(SOC_TABLE_P[i - 1] + t * (SOC_TABLE_P[i] - SOC_TABLE_P[i - 1]) + 0.5f);
    }
  }
  return 100;
}

int calculateBatterySOC(float v) {
  static int lastRestSoc = -1;               // -1 = chưa có lần đo lúc nghỉ nào
  if (v < 6.0f) return 0;                    // không có ắc quy / INA219 lỗi
  if (fabs(batteryCurrent) < SOC_REST_CURRENT_A || lastRestSoc < 0) {
    lastRestSoc = socFromRestVoltage(v);
  }
  return lastRestSoc;
}

// Chế độ hiển thị đồ thị (Kênh: PV, Battery, hoặc cả hai)
enum GraphMode {
  GRAPH_PV = 0,
  GRAPH_BAT,
  GRAPH_BOTH
};
GraphMode tftGraphMode = GRAPH_BOTH;

// Đại lượng đo hiển thị trên đồ thị (Công suất W, Điện áp V, Dòng điện A)
enum GraphMetric {
  METRIC_POWER = 0, // Công suất (W)
  METRIC_VOLT,      // Điện áp (V)
  METRIC_CURR       // Dòng điện (A)
};
GraphMetric tftGraphMetric = METRIC_POWER;

const int GRAPH_SAMPLES = 45;
// Lưu trữ 6 mảng dữ liệu lịch sử thời gian thực cho cả Pin PV và Ắc quy
float histPV_P[GRAPH_SAMPLES] = {0};
float histPV_V[GRAPH_SAMPLES] = {0};
float histPV_I[GRAPH_SAMPLES] = {0};

float histBat_P[GRAPH_SAMPLES] = {0};
float histBat_V[GRAPH_SAMPLES] = {0};
float histBat_I[GRAPH_SAMPLES] = {0};

int graphHistoryCount = 0;
unsigned long lastGraphSample = 0;

// ================================================================
// 9. SCREEN / PAGE
// ================================================================
enum ScreenPage {
  SCREEN_HOME = 0,
  SCREEN_MEASURE,
  SCREEN_GRAPH,
  SCREEN_TRACKING,
  SCREEN_SETTING,
  SCREEN_QR            // toan man hinh: ma QR link Cloud
};

ScreenPage currentScreen = SCREEN_HOME;
ScreenPage previousScreen = SCREEN_HOME;

bool screenNeedsRedraw = true;

unsigned long lastTelemetry = 0;
unsigned long lastTftUpdate = 0;

// ================================================================
// 10. MÀU SẮC GIAO DIỆN (MODERN DARK THEME)
// ================================================================
#define C_BG          0x0000 // Deep Black
#define C_CARD_BG     0x10A2 // Dark Slate Panel (#181c24)
#define C_CARD_BORDER 0x2965 // Subtle Border (#2d3748)
#define C_HEADER_BG   0x1127 // Elegant Navy Header (#101a35)
#define C_WHITE       0xFFFF
#define C_TEXT_MUTED  0x9CD3 // Subtle Gray (#9ca3af)
#define C_CYAN        0x067F // Neon Cyan (#00c8ff)
#define C_AMBER       0xFD00 // Solar Amber (#ffaa00)
#define C_YELLOW      0xFFE0 // Bright Sun Yellow
#define C_EMERALD     0x074A // Clean Emerald Green (#10b981)
#define C_GREEN       0x07E0 // Bright Green
#define C_RED         0xF986 // Coral Red (#f87171)
#define C_BLUE        0x3B3F // Soft Accent Blue (#3b82f6)
#define C_GREY        0x4A69 // Mid Grey (#4b5563)
#define C_DARK_GREY   0x2124 // Dark Divider (#262626)
#define C_ORANGE      0xFA60 // Vivid Orange (#f97316)
#define C_DGREEN      0x0446 // Dark Forest Green (#065f46)
#define C_HEADER      C_HEADER_BG

// ================================================================
// 11. ĐIỀU KHIỂN MOTOR
// ================================================================
String motorStateText(MotorState state) {
  switch (state) {
    case MOVING_LEFT:    return "TRÁI";
    case MOVING_RIGHT:   return "PHẢI";
    case MOVING_Y_LEFT:  return "TRÁI";
    case MOVING_Y_RIGHT: return "PHẢI";
    default:             return driversEnabled ? "IDLE" : "SLEEP";
  }
}

// Cách A: chỉ khóa cứng trục khi cần (ban ngày / đang bám nắng / điều khiển tay).
// Ban đêm khi tấm pin đã về 0° (NIGHT_HOLD) hoặc khi E-STOP -> cho driver ngủ để mát & tiết kiệm ắc quy.
bool hardLockWanted() {
  if (!MOTOR2_HARD_LOCK || isEmergencyStop) return false;
  if (isNightMode && nightState == NIGHT_HOLD) return false;
  return true;
}

void enableDrivers() {
  lastMotorActiveTime = millis();
  if (!driversEnabled) {
    digitalWrite(TMC_EN, LOW); // LOW = Kích hoạt driver TMC2208
    driversEnabled = true;
    delay(10);                 // Đợi đủ 10ms để tụ Charge Pump TMC2208 nạp đầy và khóa từ trường rotor trước xung đầu tiên (không mất bước)
  }
}

void disableDrivers() {
  digitalWrite(TMC_EN, HIGH); // HIGH = Cắt dòng giữ cuộn dây -> Driver và động cơ mát lạnh hoàn toàn
  driversEnabled = false;
  m1Running = false;
  m2Running = false;
  m1State = STOPPED;
  m2State = STOPPED;
}

void stopMotor1() {
  if (m1Running) {
    lastMotorActiveTime = millis();
  }
  m1Running = false;
  currentFreqM1 = 0.0f;
  targetFreqM1 = 0.0f;
  stepIntervalM1Us = 0;
  m1State = STOPPED;
  targetStepsRemainingM1 = 0;
  manContinuousHoldM1 = false;
}

void stopMotor2() {
  if (m2Running) {
    lastMotorActiveTime = millis();
  }
  m2Running = false;
  currentFreqM2 = 0.0f;
  targetFreqM2 = 0.0f;
  stepIntervalM2Us = 0;
  m2State = STOPPED;
  targetStepsRemainingM2 = 0;
  manContinuousHoldM2 = false;
}

void stopMotors() {
  stopMotor1();
  stopMotor2();
  if (!hardLockWanted()) disableDrivers(); // Khóa cứng: dừng phát xung nhưng vẫn giữ dòng -> trục bị khóa
}

void startMotor1(bool right) {
  if (right && motor1Angle >= MOTOR1_MAX_ANGLE) return;
  if (!right && motor1Angle <= MOTOR1_MIN_ANGLE) return;

  enableDrivers();
  digitalWrite(M1_DIR, (right ^ MOTOR1_INVERT_DIR) ? HIGH : LOW);
  Serial.printf("[M1_DIR] GPIO 14 -> %s (%s) | Angle: %.1f deg\n", 
                right ? "HIGH (3.3V)" : "LOW (0V)", 
                right ? "QUAY LÊN / TĂNG GÓC" : "QUAY XUỐNG / GIẢM GÓC", 
                motor1Angle);

  m1DirRight = right;
  m1Running = true;
  m1State = right ? MOVING_RIGHT : MOVING_LEFT;
}

void startMotor2(bool right) {
  if (m2Homing) return;
  if (pcfOK && ((right && ct2Hit) || (!right && ct1Hit))) return;   // công tắc hành trình đang chạm ở phía đó
  if (right && motor2Angle >= MOTOR2_MAX_ANGLE) return;
  if (!right && motor2Angle <= MOTOR2_MIN_ANGLE) return;

  enableDrivers();
  digitalWrite(M2_DIR, (right ^ MOTOR2_INVERT_DIR) ? HIGH : LOW);
  Serial.printf("[M2_DIR] GPIO 15 -> %s (%s) | Angle: %.1f deg\n", 
                right ? "HIGH (3.3V)" : "LOW (0V)", 
                right ? "TRỤC Y: PHẢI / TĂNG" : "TRỤC Y: TRÁI / GIẢM", 
                motor2Angle);

  m2DirRight = right;
  m2Running = true;
  m2State = right ? MOVING_Y_RIGHT : MOVING_Y_LEFT;
}

// Điều khiển thủ công theo nấc (1 lần nhấn = thay đổi deltaDeg, mặc định ±10 độ)
void manualStepM1(float deltaDeg) {
  autoMode = false;
  float targetAngle = constrain(motor1Angle + deltaDeg, MOTOR1_MIN_ANGLE, MOTOR1_MAX_ANGLE);
  float actualDelta = targetAngle - motor1Angle;
  if (fabs(actualDelta) < 0.05f) return;
  bool right = (actualDelta > 0);
  manContinuousHoldM1 = false;
  targetStepsRemainingM1 = (long)(fabs(actualDelta) * STEPS_PER_DEG_M1);
  m1DirRight = right;
  digitalWrite(M1_DIR, (right ^ MOTOR1_INVERT_DIR) ? HIGH : LOW);
  enableDrivers();
  currentFreqM1 = F_MIN_M1;
  targetFreqM1 = constrain((float)(1000000.0f / stepIntervalM1), F_MIN_M1, F_MAX_M1);
  stepIntervalM1Us = (uint32_t)(1000000.0f / currentFreqM1);
  m1Running = true;
  m1State = right ? MOVING_RIGHT : MOVING_LEFT;
}

void manualStepM2(float deltaDeg) {
  if (m2Homing) return;
  if (pcfOK && ((deltaDeg > 0 && ct2Hit) || (deltaDeg < 0 && ct1Hit))) return;
  autoMode = false;
  float targetAngle = constrain(motor2Angle + deltaDeg, MOTOR2_MIN_ANGLE, MOTOR2_MAX_ANGLE);
  float actualDelta = targetAngle - motor2Angle;
  if (fabs(actualDelta) < 0.05f) {
    Serial.printf("[MOTOR 2 - TRỤC Y] Da cham gioi han bien: %.1f do\n", motor2Angle);
    return;
  }
  bool right = (actualDelta > 0);
  manContinuousHoldM2 = false;
  targetStepsRemainingM2 = (long)(fabs(actualDelta) * STEPS_PER_DEG_M2);
  Serial.printf("[MOTOR 2 - TRỤC Y] Kich hoat M2: delta=%.1f deg -> target=%.1f deg (So buoc: %ld steps)\n", 
                actualDelta, targetAngle, targetStepsRemainingM2);
  m2DirRight = right;
  digitalWrite(M2_DIR, (right ^ MOTOR2_INVERT_DIR) ? HIGH : LOW);
  enableDrivers();
  currentFreqM2 = F_MIN_M2;
  targetFreqM2 = constrain((float)(1000000.0f / stepIntervalM2), F_MIN_M2, F_MAX_M2);
  stepIntervalM2Us = (uint32_t)(1000000.0f / currentFreqM2);
  m2Running = true;
  m2State = right ? MOVING_Y_RIGHT : MOVING_Y_LEFT;
}

// Quay đến góc đích tuyệt đối (dùng cho liên kết MATLAB mô phỏng -> hệ thật).
// Dùng lại manualStepM1/M2 (tự tắt AUTO, đúng số bước theo STEPS_PER_DEG, đảo chiều an toàn).
// Từ chối khi E-STOP, hoặc motor đang chạy (tránh ghi đè lệnh dở). Chỉ cho LOCAL, Cloud không có lệnh này.
void gotoAngleM1(float target) {
  if (!simMode) return;                       // chỉ chạy khi đang ở chế độ MÔ PHỎNG
  simLastMs = millis();
  if (isEmergencyStop || m1Running || manContinuousHoldM1) return;
  target = constrain(target, MOTOR1_MIN_ANGLE, MOTOR1_MAX_ANGLE);
  manualStepM1(target - motor1Angle);
}

void gotoAngleM2(float target) {
  if (!simMode || m2Homing) return;
  simLastMs = millis();
  if (isEmergencyStop || m2Running || manContinuousHoldM2) return;
  target = constrain(target, MOTOR2_MIN_ANGLE, MOTOR2_MAX_ANGLE);
  manualStepM2(target - motor2Angle);
}

// ---------------- PCF8574T + DÒ GỐC M2 ----------------
bool pcfInit() {
  Wire.beginTransmission(PCF_ADDR);
  Wire.write(0xFF);                                   // mọi chân là ngõ vào (kéo lên yếu)
  pcfOK = (Wire.endTransmission() == 0);
  return pcfOK;
}

// Đọc 2 công tắc. Trả false nếu PCF không trả lời (khi đó coi như cả 2 đang chạm -> an toàn).
bool pcfRead() {
  uint8_t n = Wire.requestFrom((uint8_t)PCF_ADDR, (uint8_t)1);
  if (n != 1 || !Wire.available()) {
    if (pcfOK) Serial.println(F("[CT] PCF8574T 0x20 KHONG TRA LOI"));
    pcfOK = false; ct1Hit = true; ct2Hit = true;
    return false;
  }
  uint8_t v = Wire.read();
  pcfOK = true;
  ct1Hit = (v >> PCF_BIT_CT1) & 1;                    // NC: HIGH = đang chạm / đứt dây
  ct2Hit = (v >> PCF_BIT_CT2) & 1;
  return true;
}

static bool homePrevAuto = true;
static float homeRef = 0.0f;                          // góc lúc bắt đầu bước hiện tại (đo quãng đã quay)
static unsigned long homeT0 = 0;
static float homeTargetDeg = 90.0f;                   // góc về sau khi chạm công tắc (90° ban ngày, 2° ban đêm)
static bool homeIsPark = false;                       // đang dò gốc để đỗ ban đêm (chạm CT1 rồi bật ra 2°)
bool nightM2Parked = false;                           // ban đêm: M2 đã chạm CT1 và bật ra 2°
bool m2RehomePending = false;                         // vừa hết NIGHT -> phải chạm lại CT1 để đo lại góc
const float NIGHT_PARK_DEG = 2.0f;                    // bật ra khỏi CT1 2° để công tắc không bị đè cả đêm
static uint8_t homeSide = 0;                          // công tắc đã chạm lần dò gần nhất (1/2)

// Quay M2 liên tục theo 1 chiều với tốc độ cố định (bỏ qua giới hạn mềm vì góc chưa biết)
static void homeRun(bool right, float hz) {
  manContinuousHoldM2 = true;
  targetStepsRemainingM2 = 0;
  enableDrivers();
  digitalWrite(M2_DIR, (right ^ MOTOR2_INVERT_DIR) ? HIGH : LOW);
  m2DirRight = right;
  currentFreqM2 = hz; targetFreqM2 = hz;
  stepIntervalM2Us = (uint32_t)(1000000.0f / hz);
  m2Running = true;
  m2State = right ? MOVING_Y_RIGHT : MOVING_Y_LEFT;
  homeRef = motor2Angle;
}

static void homeFail(const char* why) {
  stopMotor2();
  m2Homing = false; m2Homed = false;
  m2HomeState = HM_FAIL;
  autoMode = false;                                   // không tự bám nắng khi chưa chắc gốc M2
  snprintf(m2HomeMsg, sizeof(m2HomeMsg), "LOI: %s", why);
  Serial.printf("[DO GOC M2] %s -> TAT AUTO, cho nguoi dung kiem tra\n", m2HomeMsg);
  screenNeedsRedraw = true;
}

// Vừa chạm công tắc: đặt góc theo công tắc (CT1 = 0°, CT2 = 180°) rồi về 90°. Không cần chạm công tắc còn lại.
static void homeAtSwitch(bool atCt2) {
  stopMotor2();
  homeSide = atCt2 ? 2 : 1;
  m2HomeSpan = atCt2 ? MOTOR2_MAX_ANGLE : MOTOR2_MIN_ANGLE;
  motor2Angle = m2HomeSpan;
  motor2Steps = atCt2 ? lroundf(MOTOR2_MAX_ANGLE * STEPS_PER_DEG_M2) : 0;
  Serial.printf("[DO GOC M2] Cham CT%d -> dat M2 = %.0f do, ve %.0f do\n", homeSide, motor2Angle, homeTargetDeg);
  m2HomeState = HM_GOTO90;
  m2Homing = false;                               // cho manualStepM2 chạy về góc đích
  manualStepM2(homeTargetDeg - motor2Angle);
  m2Homing = true;
  snprintf(m2HomeMsg, sizeof(m2HomeMsg), "DANG DO GOC: DA CHAM CT%d, VE %.0f DO", homeSide, homeTargetDeg);
  screenNeedsRedraw = true;
}

// Bắt đầu dò gốc (khởi động hoặc nút "Dò gốc M2"). Từ chối khi E-STOP / đang mô phỏng.
// forceCt1: luôn chạm CT1 (ban đêm / hết đêm). park: chạm CT1 rồi chỉ bật ra 2° (đỗ ban đêm), không về 90°.
bool m2HomeStart(const char* who, bool forceCt1 = false, bool park = false) {
  if (m2Homing) return false;
  if (isEmergencyStop) { snprintf(m2HomeMsg, sizeof(m2HomeMsg), "CHO NHA E-STOP DE DO GOC"); m2HomeState = HM_WAIT; return false; }
  if (simMode) return false;
  if (!pcfRead()) {                                   // chưa lắp / mất PCF: giữ cách chạy cũ (góc đã lưu), chỉ cảnh báo
    m2HomeState = HM_FAIL; m2Homed = false;
    snprintf(m2HomeMsg, sizeof(m2HomeMsg), "KHONG THAY PCF8574T 0x20 - M2 DUNG GOC DA LUU");
    Serial.printf("[DO GOC M2] %s\n", m2HomeMsg);
    return false;
  }
  if (m2HomeState != HM_FAIL && m2HomeState != HM_WAIT) homePrevAuto = autoMode;   // khởi động: mặc định AUTO
  if (ct1Hit && ct2Hit) {                             // M2 không thể chạm 2 đầu cùng lúc -> lỗi dây, không quay
    Serial.printf("[DO GOC M2] Bat dau (%s). CT1=1 CT2=1\n", who);
    homeFail("CT1 VA CT2 CUNG BAO CHAM (CHUA NOI/DUT DAY/DAU NO?)");
    return false;
  }
  stopMotor2();
  m2Homing = true; m2Homed = false; m2HomeSpan = NAN;
  homeT0 = millis();
  prefs.putBool("m2HomeOk", false);                   // đang dò: nếu reset giữa chừng thì lần khởi động sau biết chưa xong
  if (!strcmp(who, "khoi dong")) prefs.putUInt("homeTry", prefs.getUInt("homeTry", 0) + 1);
  homeIsPark = park;
  homeTargetDeg = park ? NIGHT_PARK_DEG : 90.0f;
  Serial.printf("[DO GOC M2] Bat dau (%s). Goc da luu %.1f, CT1=%d CT2=%d\n", who, motor2Angle, ct1Hit, ct2Hit);
  if (ct1Hit)      { homeAtSwitch(false); }       // đang nằm sẵn trên CT1
  else if (ct2Hit && !forceCt1) { homeAtSwitch(true); }   // đang nằm sẵn trên CT2
  else if (!forceCt1 && motor2Angle > 90.5f) {                 // > 90°: gần CT2 hơn -> chạm CT2 (đúng 90° hoặc lệch đếm nhỏ -> CT1)
    m2HomeState = HM_SEEK180; homeRun(true, HOME_FAST_HZ);
    snprintf(m2HomeMsg, sizeof(m2HomeMsg), "DANG DO GOC: TIM CT2 (180 DO)");
  } else {                                        // <= 90°: chạm CT1
    m2HomeState = HM_SEEK0_FAST; homeRun(false, HOME_FAST_HZ);
    snprintf(m2HomeMsg, sizeof(m2HomeMsg), "DANG DO GOC: TIM CT1 (0 DO)");
  }
  screenNeedsRedraw = true;
  return true;
}

// Người dùng bấm DỪNG trong lúc dò gốc
void m2HomeAbort(const char* why) {
  if (m2Homing) homeFail(why);
}

// Gọi mỗi vòng loop(). Đọc công tắc, điều khiển các bước dò gốc và bảo vệ hành trình khi chạy bình thường.
void m2HomeTick() {
  static unsigned long lastPoll = 0, lastRetry = 0;
  // Hết NIGHT (tự động theo trời sáng, đổi NIGHT: TẮT/TỰ ĐỘNG, hay tắt AUTO giữa đêm): driver đã ngủ cả đêm nên
  // góc M2 không còn chắc -> chạm lại CT1 để đo lại góc rồi về 90°.
  static bool prevNightActive = false;
  if (!m2Homing) {
    bool na = isNightMode && autoMode && !simMode;
    if (prevNightActive && !na && m2HomeState != HM_FAIL) {
      m2RehomePending = true;
      Serial.println(F("[DO GOC M2] Het che do NIGHT -> se cham lai CT1 de do lai goc"));
    }
    if (!na) nightM2Parked = false;
    prevNightActive = na;
  }
  if (m2RehomePending && !m2Homing && !isEmergencyStop && !simMode && m2HomeState != HM_WAIT) {
    m2RehomePending = false;
    m2HomeStart("het che do dem", true, false);
    return;
  }
  if (homeBootPending && !m2Homing) {                                      // vừa bật nguồn: chờ nguồn ổn định rồi mới quyết định
    time_t nowS = time(nullptr);
    if (nowS > 1700000000) {                                               // đã có giờ NTP: biết mất nguồn bao lâu
      uint32_t last = prefs.getUInt("lastAlive", 0);
      long off = (long)nowS - (long)last - (long)(millis() / 1000);
      if (last > 1700000000 && off >= 0 && off < (long)HOME_SHORT_OFF_S && prefs.getBool("m2HomeOk", false)) {
        homeBootPending = false;
        m2Homed = true; m2HomeState = HM_IDLE;
        snprintf(m2HomeMsg, sizeof(m2HomeMsg), "BO QUA DO GOC (MAT NGUON %ld GIAY < 30)", off);
        Serial.printf("[DO GOC M2] %s -> dung goc da luu %.1f\n", m2HomeMsg, motor2Angle);
        screenNeedsRedraw = true;
        return;
      }
    }
    if (millis() >= homeBootHoldUntil && !isEmergencyStop) {
      homeBootPending = false;
      m2HomeState = HM_WAIT;
      Serial.println(F("[DO GOC M2] Het 30 s cho nguon on dinh -> bat dau do goc"));
    } else {
      long left = (long)(homeBootHoldUntil - millis()) / 1000;
      if (left < 0) left = 0;
      snprintf(m2HomeMsg, sizeof(m2HomeMsg), "CHO %ld GIAY ROI DO GOC", left);
      return;
    }
  }
  if (m2HomeState == HM_WAIT && !isEmergencyStop && !m2Homing) {          // khởi động / vừa nhả E-STOP
    if (!pcfOK && millis() - lastRetry < 1000) return;
    lastRetry = millis();
    m2HomeStart("khoi dong");
    return;
  }
  if (!m2Homing) {
    // Chạy bình thường: đọc công tắc 50 lần/giây làm giới hạn cứng
    if (millis() - lastPoll < 20) return;
    lastPoll = millis();
    if (!pcfOK) {                                       // thử nhận lại PCF mỗi 5 s (không tự dò gốc lại)
      if (millis() - lastRetry >= 5000) { lastRetry = millis(); if (pcfInit()) Serial.println(F("[CT] PCF8574T 0x20: DA NHAN LAI")); }
      return;
    }
    if (!pcfRead()) return;
    if (m2Running && !m2DirRight && ct1Hit) {
      stopMotor2();
      Serial.printf("[CT] CT1 cham khi M2 = %.2f -> dung, dat lai 0 do\n", motor2Angle);
      motor2Angle = 0.0f; motor2Steps = 0;
    } else if (m2Running && m2DirRight && ct2Hit) {
      stopMotor2();
      Serial.printf("[CT] CT2 cham khi M2 = %.2f -> dung (ky vong 180)\n", motor2Angle);
    }
    return;
  }

  // ---- đang dò gốc ----
  if (isEmergencyStop) { homeFail("DUNG KHAN CAP KHI DANG DO GOC"); m2HomeState = HM_WAIT; snprintf(m2HomeMsg, sizeof(m2HomeMsg), "CHO NHA E-STOP DE DO GOC"); return; }
  if (millis() - homeT0 > HOME_TIMEOUT_MS) { homeFail("QUA 120 GIAY CHUA XONG"); return; }
  if (!pcfRead()) { homeFail("MAT KET NOI PCF8574T"); return; }
  float trav = fabs(motor2Angle - homeRef);
  // lệnh dừng chung (stopMotors) từ nơi khác làm M2 đứng: quay tiếp bước đang dở
  bool moving = m2Running;

  switch (m2HomeState) {
    case HM_SEEK0_FAST:                                 // quay về phía 0° tìm CT1
      if (ct1Hit) { homeAtSwitch(false); break; }
      if (ct2Hit && trav > 5.0f) { homeFail("CT2 BAO CHAM KHI QUAY VE CT1 (DAO DAY CT1/CT2?)"); break; }
      if (trav > HOME_MAX_TRAVEL) { homeFail("QUAY 200 DO KHONG CHAM CT1"); break; }
      if (!moving) { float r = homeRef; homeRun(false, HOME_FAST_HZ); homeRef = r; }
      break;
    case HM_SEEK180:                                    // quay về phía 180° tìm CT2
      if (ct2Hit) { homeAtSwitch(true); break; }
      if (ct1Hit && trav > 5.0f) { homeFail("CT1 BAO CHAM KHI QUAY VE CT2 (DAO DAY CT1/CT2?)"); break; }
      if (trav > HOME_MAX_TRAVEL) { homeFail("QUAY 200 DO KHONG CHAM CT2"); break; }
      if (!moving) { float r = homeRef; homeRun(true, HOME_FAST_HZ); homeRef = r; }
      break;
    case HM_GOTO90:
      if (!m2Running) {
        if (fabs(motor2Angle - homeTargetDeg) > 0.5f) { m2Homing = false; manualStepM2(homeTargetDeg - motor2Angle); m2Homing = true; break; }
        m2Homing = false; m2Homed = true; m2HomeState = HM_DONE;
        autoMode = homePrevAuto;
        prefs.putFloat("m2Angle", motor2Angle);
        prefs.putBool("m2HomeOk", true); prefs.putUInt("homeTry", 0);
        if (homeIsPark) {
          nightM2Parked = true;
          snprintf(m2HomeMsg, sizeof(m2HomeMsg), "OK DEM: CHAM CT1 -> BAT RA M2 = %.0f DO", homeTargetDeg);
        } else {
          snprintf(m2HomeMsg, sizeof(m2HomeMsg), "OK: CHAM CT%d (%s DO) -> M2 = 90 DO", homeSide, homeSide == 2 ? "180" : "0");
        }
        homeIsPark = false;
        Serial.printf("[DO GOC M2] XONG: %s. AUTO = %d\n", m2HomeMsg, autoMode);
        screenNeedsRedraw = true;
      }
      break;
    default: break;
  }
}

// Vào / thoát chế độ MÔ PHỎNG. Vào: nhớ AUTO, dừng motor, tắt AUTO. Thoát: dừng motor, trả AUTO như trước.
void simEnter() {
  if (simMode || isEmergencyStop) return;
  simPrevAuto = autoMode;
  autoMode = false;
  stopMotors();
  simMode = true;
  simLastMs = millis();
  trackingStatus = "SIMULATION";
  screenNeedsRedraw = true;
  Serial.println(F("[SIM] VAO CHE DO MO PHONG (AUTO tat, cho lenh goto tu MATLAB)"));
}

void simExit(const char* why) {
  if (!simMode) return;
  stopMotors();
  simMode = false;
  autoMode = simPrevAuto;
  trackingStatus = autoMode ? "STANDBY" : "MANUAL";
  screenNeedsRedraw = true;
  Serial.printf("[SIM] THOAT CHE DO MO PHONG (%s) -> %s\n", why, autoMode ? "AUTO" : "MAN");
}

// Nhấn giữ (Hold): quay liên tục với tốc độ nhanh hơn
void startManualHoldM1(bool right) {
  if (right && motor1Angle >= MOTOR1_MAX_ANGLE) return;
  if (!right && motor1Angle <= MOTOR1_MIN_ANGLE) return;

  autoMode = false;
  manContinuousHoldM1 = true;
  targetStepsRemainingM1 = 0;

  enableDrivers();
  digitalWrite(M1_DIR, (right ^ MOTOR1_INVERT_DIR) ? HIGH : LOW);
  m1DirRight = right;
  currentFreqM1 = F_MIN_M1;
  targetFreqM1 = F_MAX_M1;
  stepIntervalM1Us = (uint32_t)(1000000.0f / currentFreqM1);
  m1Running = true;
  m1State = right ? MOVING_RIGHT : MOVING_LEFT;
}

void startManualHoldM2(bool right) {
  if (m2Homing) return;
  if (pcfOK && ((right && ct2Hit) || (!right && ct1Hit))) return;
  if (right && motor2Angle >= MOTOR2_MAX_ANGLE) return;
  if (!right && motor2Angle <= MOTOR2_MIN_ANGLE) return;

  autoMode = false;
  manContinuousHoldM2 = true;
  targetStepsRemainingM2 = 0;

  enableDrivers();
  digitalWrite(M2_DIR, (right ^ MOTOR2_INVERT_DIR) ? HIGH : LOW);
  m2DirRight = right;
  currentFreqM2 = F_MIN_M2;
  targetFreqM2 = F_MAX_M2;
  stepIntervalM2Us = (uint32_t)(1000000.0f / currentFreqM2);
  m2Running = true;
  m2State = right ? MOVING_Y_RIGHT : MOVING_Y_LEFT;
}

// FreeRTOS Task chạy ngầm trên Core 0: phát xung độc lập vi giây không chặn nhau, bảo đảm siêu êm và mượt mà
void motorTask(void* pvParameters) {
  uint32_t lastStepM1Us = micros();
  uint32_t lastStepM2Us = micros();
  uint32_t lastYieldUs = micros();

  while (true) {
    uint32_t nowUs = micros();

    // 1. Điều khiển phát xung Motor 1 (Trục Đứng - Elevation)
    if (m1Running && stepIntervalM1Us > 0) {
      if ((int32_t)(nowUs - lastStepM1Us) >= (int32_t)stepIntervalM1Us) {
        lastStepM1Us = nowUs;
        lastMotorActiveTime = millis();

        // Chặn tuyệt đối giới hạn hành trình vật lý an toàn
        if (m1DirRight && motor1Angle >= MOTOR1_MAX_ANGLE) {
          m1Running = false;
          currentFreqM1 = 0.0f;
          targetFreqM1 = 0.0f;
          stepIntervalM1Us = 0;
          m1State = STOPPED;
          targetStepsRemainingM1 = 0;
          manContinuousHoldM1 = false;
        } else if (!m1DirRight && motor1Angle <= MOTOR1_MIN_ANGLE) {
          m1Running = false;
          currentFreqM1 = 0.0f;
          targetFreqM1 = 0.0f;
          stepIntervalM1Us = 0;
          m1State = STOPPED;
          targetStepsRemainingM1 = 0;
          manContinuousHoldM1 = false;
          // chỉ làm tròn sai số của bước cuối; không kéo góc ước lượng khi máy đang thật sự ở dưới 20° (ví dụ sau khi nâng cấp từ bản cũ)
          if (motor1Angle > MOTOR1_MIN_ANGLE - 0.5f) motor1Angle = MOTOR1_MIN_ANGLE;
        } else {
          digitalWrite(M1_STEP, HIGH);
          delayMicroseconds(STEP_PULSE_US);
          digitalWrite(M1_STEP, LOW);

          float delta = 1.0f / STEPS_PER_DEG_M1;
          if (m1DirRight) {
            motor1Angle += delta;
            motor1Steps++;
          } else {
            motor1Angle -= delta;
            motor1Steps--;
          }

          if (!manContinuousHoldM1 && targetStepsRemainingM1 > 0) {
            targetStepsRemainingM1--;
            if (targetStepsRemainingM1 <= 30 && currentFreqM1 > F_MIN_M1) {
              currentFreqM1 -= 25.0f;
              if (currentFreqM1 < F_MIN_M1) currentFreqM1 = F_MIN_M1;
              stepIntervalM1Us = (uint32_t)(1000000.0f / currentFreqM1);
            }
            if (targetStepsRemainingM1 == 0) {
              m1Running = false;
              currentFreqM1 = 0.0f;
              targetFreqM1 = 0.0f;
              stepIntervalM1Us = 0;
              m1State = STOPPED;
            }
          }
        }
      }
    }

    // 2. Điều khiển phát xung Motor 2 (Trục Ngang - Azimuth)
    if (m2Running && stepIntervalM2Us > 0) {
      if ((int32_t)(nowUs - lastStepM2Us) >= (int32_t)stepIntervalM2Us) {
        lastStepM2Us = nowUs;
        lastMotorActiveTime = millis();

        // Chặn tuyệt đối giới hạn hành trình vật lý an toàn
        if (!m2Homing && m2DirRight && motor2Angle >= MOTOR2_MAX_ANGLE) {
          m2Running = false;
          currentFreqM2 = 0.0f;
          targetFreqM2 = 0.0f;
          stepIntervalM2Us = 0;
          m2State = STOPPED;
          targetStepsRemainingM2 = 0;
          manContinuousHoldM2 = false;
        } else if (!m2Homing && !m2DirRight && motor2Angle <= MOTOR2_MIN_ANGLE) {
          m2Running = false;
          currentFreqM2 = 0.0f;
          targetFreqM2 = 0.0f;
          stepIntervalM2Us = 0;
          m2State = STOPPED;
          targetStepsRemainingM2 = 0;
          manContinuousHoldM2 = false;
          motor2Angle = MOTOR2_MIN_ANGLE;
        } else {
          digitalWrite(M2_STEP, HIGH);
          delayMicroseconds(STEP_PULSE_US);
          digitalWrite(M2_STEP, LOW);

          float delta = 1.0f / STEPS_PER_DEG_M2;
          if (m2DirRight) {
            motor2Angle += delta;
            motor2Steps++;
          } else {
            motor2Angle -= delta;
            motor2Steps--;
          }

          if (!manContinuousHoldM2 && targetStepsRemainingM2 > 0) {
            targetStepsRemainingM2--;
            if (targetStepsRemainingM2 <= 10 && currentFreqM2 > F_MIN_M2) {
              currentFreqM2 -= 15.0f;
              if (currentFreqM2 < F_MIN_M2) currentFreqM2 = F_MIN_M2;
              stepIntervalM2Us = (uint32_t)(1000000.0f / currentFreqM2);
            }
            if (targetStepsRemainingM2 == 0) {
              m2Running = false;
              currentFreqM2 = 0.0f;
              targetFreqM2 = 0.0f;
              stepIntervalM2Us = 0;
              m2State = STOPPED;
            }
          }
        }
      }
    }

    // 3. Quản lý CPU Core 0 & Watchdog FreeRTOS
    if (!m1Running && !m2Running) {
      vTaskDelay(pdMS_TO_TICKS(5));
      lastStepM1Us = micros();
      lastStepM2Us = micros();
      lastYieldUs = micros();
    } else {
      if ((int32_t)(nowUs - lastYieldUs) >= 4000) {
        vTaskDelay(1);
        lastYieldUs = micros();
      } else {
        delayMicroseconds(25);
      }
    }
  }
}

void updateMotor1() {
  // Kẹp theo hành trình tuyệt đối 0–180°. KHÔNG kẹp về 20–160° vì sẽ làm sai góc ước lượng khi máy đang ở ngoài
  // (vd. nằm 0° từ bản firmware cũ). Giới hạn 20–160° do các hàm điều khiển chặn chiều quay ra ngoài.
  motor1Angle = constrain(motor1Angle, MIN_ANGLE, MAX_ANGLE);
}

void updateMotor2() {
  if (m2Homing) return;                 // đang dò gốc: góc tạm thời có thể ngoài 0–180°
  motor2Angle = constrain(motor2Angle, MOTOR2_MIN_ANGLE, MOTOR2_MAX_ANGLE);
}

// Hàm bước dịch góc vi phân P&O (khoảng 0.5 độ)
void stepMotor1Deg(float deg, bool right) {
  if (right && motor1Angle >= MOTOR1_MAX_ANGLE) return;
  if (!right && motor1Angle <= MOTOR1_MIN_ANGLE) return;

  enableDrivers();
  digitalWrite(M1_DIR, (right ^ MOTOR1_INVERT_DIR) ? HIGH : LOW);
  m1DirRight = right;
  int steps = (int)(deg * STEPS_PER_DEG_M1);
  if (steps < 1) steps = 1;
  for (int i = 0; i < steps; i++) {
    digitalWrite(M1_STEP, HIGH);
    delayMicroseconds(STEP_PULSE_US);
    digitalWrite(M1_STEP, LOW);
    delayMicroseconds(stepIntervalM1);
    if (right) { motor1Angle += 1.0f / STEPS_PER_DEG_M1; motor1Steps++; }
    else { motor1Angle -= 1.0f / STEPS_PER_DEG_M1; motor1Steps--; }
  }
  motor1Angle = constrain(motor1Angle, MIN_ANGLE, MAX_ANGLE);
  m1Running = false;
  m1State = STOPPED;
  lastMotorActiveTime = millis();
}

void stepMotor2Deg(float deg, bool right) {
  if (m2Homing) return;
  if (pcfOK && ((right && ct2Hit) || (!right && ct1Hit))) return;
  if (right && motor2Angle >= MOTOR2_MAX_ANGLE) return;
  if (!right && motor2Angle <= MOTOR2_MIN_ANGLE) return;

  enableDrivers();
  digitalWrite(M2_DIR, (right ^ MOTOR2_INVERT_DIR) ? HIGH : LOW);
  m2DirRight = right;
  int steps = (int)(deg * STEPS_PER_DEG_M2);
  if (steps < 1) steps = 1;
  for (int i = 0; i < steps; i++) {
    digitalWrite(M2_STEP, HIGH);
    delayMicroseconds(STEP_PULSE_US);
    digitalWrite(M2_STEP, LOW);
    delayMicroseconds(stepIntervalM2);
    if (right) { motor2Angle += 1.0f / STEPS_PER_DEG_M2; motor2Steps++; }
    else { motor2Angle -= 1.0f / STEPS_PER_DEG_M2; motor2Steps--; }
  }
  motor2Angle = constrain(motor2Angle, MOTOR2_MIN_ANGLE, MOTOR2_MAX_ANGLE);
  m2Running = false;
  m2State = STOPPED;
  lastMotorActiveTime = millis();
}

// ================================================================
// 12. CẢM BIẾN DHT11 & HIỆU CHUẨN LDR / HOME
// ================================================================
static bool readDHT11Raw() {
  // Khi motor đang bước xung, tạm hoãn đọc để tránh gián đoạn vi bước
  if (m1Running || m2Running) {
    return dhtOK; // Giữ nguyên trạng thái tốt trước đó, không báo lỗi chập chờn
  }

  uint8_t data[5] = {0, 0, 0, 0, 0};

  // 1. Kéo chân LOW 20 ms (tín hiệu Start), rồi NHẢ đường DATA bằng lệnh GPIO trực tiếp (nhanh ~1 us).
  //    pinMode() trên ESP32 mất cỡ trăm us -> cảm biến đã qua phần phản hồi 80+80 us, đọc lệch mất bit đầu tiên.
  pinMode(PIN_DHT11, INPUT_PULLUP);          // bật trở kéo lên nội một lần
  pinMode(PIN_DHT11, OUTPUT);
  digitalWrite(PIN_DHT11, LOW);
  delay(20);
  noInterrupts();
  gpio_pullup_en((gpio_num_t)PIN_DHT11);                          // bật lại trở kéo lên nội (pinMode(OUTPUT) đã tắt) làm dự phòng cho trở ngoài
  gpio_set_direction((gpio_num_t)PIN_DHT11, GPIO_MODE_INPUT);   // nhả DATA: trở kéo lên (ngoài) đưa đường lên cao
  { uint32_t tr = micros(); while (digitalRead(PIN_DHT11) == LOW && micros() - tr < 15) {} }   // chờ trở kéo lên đưa DATA lên cao (<15 us) rồi mới nghe phản hồi

  // 2. Toàn bộ quá trình handshake & đọc 40 bit đã khóa ngắt để Wi-Fi/Timer không làm lệch micro-giây
  // Chờ DHT11 kéo LOW (20-40us)
  uint32_t t = micros();
  while (digitalRead(PIN_DHT11) == HIGH) {
    if (micros() - t > 150) {
      interrupts();
      dhtFailCount++; dhtErr[0]++;
      if (dhtFailCount >= DHT_FAIL_LIMIT) dhtOK = false;
      return false;
    }
  }

  // DHT11 phản hồi 80us LOW
  dhtS1us = micros() - t;
  t = micros();
  while (digitalRead(PIN_DHT11) == LOW) {
    if (micros() - t > 150) {
      { uint32_t t2 = micros(); while (digitalRead(PIN_DHT11) == LOW && micros() - t2 < 5000) {} dhtS2us = micros() - t; }
      interrupts();
      dhtFailCount++; dhtErr[1]++;
      if (dhtFailCount >= DHT_FAIL_LIMIT) dhtOK = false;
      return false;
    }
  }

  // DHT11 kéo 80us HIGH chuẩn bị phát dữ liệu
  t = micros();
  while (digitalRead(PIN_DHT11) == HIGH) {
    if (micros() - t > 150) {
      interrupts();
      dhtFailCount++; dhtErr[2]++;
      if (dhtFailCount >= DHT_FAIL_LIMIT) dhtOK = false;
      return false;
    }
  }

  // 3. Đọc chính xác 40 bit (5 byte: Humi_int, Humi_dec, Temp_int, Temp_dec, Checksum)
  for (int i = 0; i < 40; i++) {
    // Chờ hết xung khởi đầu 50us LOW của mỗi bit
    t = micros();
    while (digitalRead(PIN_DHT11) == LOW) {
      if (micros() - t > 120) {
        dhtLastBit = i; dhtLowUs[i] = 999;
        interrupts();
        dhtFailCount++; dhtErr[3]++;
        if (dhtFailCount >= DHT_FAIL_LIMIT) dhtOK = false;
        return false;
      }
    }

    // Đo độ rộng xung HIGH (26-28us = bit 0, ~70us = bit 1)
    uint32_t tStart = micros();
    dhtLowUs[i] = (uint16_t)(tStart - t);
    while (digitalRead(PIN_DHT11) == HIGH) {
      if (micros() - tStart > 150) {
        if (i == 39) break;   // bit cuoi: mot so DHT11 tha DATA len cao ngay (khong keo LOW 50 us) -> khong do duoc canh xuong, suy ra tu checksum
        dhtLastBit = i; dhtHighUs[i] = 999;
        interrupts();
        dhtFailCount++; dhtErr[4]++;
        if (dhtFailCount >= DHT_FAIL_LIMIT) dhtOK = false;
        return false;
      }
    }

    uint32_t pulseLen = micros() - tStart;
    dhtHighUs[i] = (uint16_t)pulseLen; dhtLastBit = i;
    if (pulseLen > 42) { // Ngưỡng phân định giữa 28us (bit 0) và 70us (bit 1)
      data[i / 8] |= (1 << (7 - (i % 8)));
    }
  }

  interrupts();

  // 4. Kiểm tra checksum và tính hợp lệ của dữ liệu
  for (int k = 0; k < 5; k++) dhtRaw[k] = data[k];
  uint8_t sum = (data[0] + data[1] + data[2] + data[3]) & 0xFF;
  if (dhtHighUs[39] >= 150) data[4] = (data[4] & 0xFE) | (sum & 0x01);   // bit cuoi (LSB checksum) khong do duoc: lay theo tong, 7 bit con lai van duoc kiem
  if (data[4] == sum && (data[0] != 0 || data[2] != 0)) {
    float newHumi = (float)data[0] + (float)data[1] * 0.1f;
    float newTemp = (float)data[2] + (float)data[3] * 0.1f;

    // Lọc giá trị hợp lý (Nhiệt độ 0..65°C, Độ ẩm 5..100%)
    if (newTemp >= 0.0f && newTemp <= 65.0f && newHumi >= 5.0f && newHumi <= 100.0f) {
      dhtTemperature = newTemp;
      dhtHumidity = newHumi;
      dhtOK = true;
      dhtFailCount = 0; dhtOkCnt++;
      return true;
    }
  }

  dhtFailCount++; dhtErr[5]++;
  if (dhtFailCount >= DHT_FAIL_LIMIT) {
    dhtOK = false;
  }
  return false;
}

// Trả đường DATA về trạng thái nghỉ (HIGH) sau lần đọc hỏng: DHT11 hay "kẹt" giữa giao dịch (giữ DATA ở LOW) nếu bị ngắt/nhiễu,
// và khi đó chỉ reset ESP32 mới đọc lại được. Kéo HIGH đủ lâu (dài hơn khi hỏng liên tiếp) để cảm biến thoát trạng thái kẹt.
static void dhtBusRecover() {
  pinMode(PIN_DHT11, OUTPUT);
  digitalWrite(PIN_DHT11, HIGH);
  delay(dhtFailCount >= 3 ? 120 : 20);
  pinMode(PIN_DHT11, INPUT_PULLUP);
}

bool readDHT11() {
  if (m1Running || m2Running) return dhtOK;                 // motor đang quay: hoãn
  if (millis() - lastMotorActiveTime < 1500) return dhtOK;  // vừa dừng motor: chờ nhiễu driver lắng xuống
  bool ok = readDHT11Raw();
  if (!ok) dhtBusRecover();
  return ok;
}

void resetLDRCalibration() {
  calOffsetTL = 0;
  calOffsetTR = 0;
  calOffsetBL = 0;
  calOffsetBR = 0;
  prefs.putInt("offTL", 0);
  prefs.putInt("offTR", 0);
  prefs.putInt("offBL", 0);
  prefs.putInt("offBR", 0);
  for (int i = 0; i < 4; i++) calGain[i] = 1.0f;
  prefs.putFloat("gTL", 1.0f); prefs.putFloat("gTR", 1.0f); prefs.putFloat("gBL", 1.0f); prefs.putFloat("gBR", 1.0f);
  calMsg = "DA XOA CAN BANG (he so = 1)";
  Serial.println(F("[CALIB] Da xoa toan bo Offset va he so LDR ve mac dinh!"));
}

void calibrateLDRZero() {
  // Cân bằng sáng bằng HỆ SỐ NHÂN: để 4 cảm biến bằng nhau ở mức sáng hiện tại và đúng ở mọi mức sáng khác.
  // Từ chối khi cảm biến đang bão hòa (không còn thông tin để cân bằng) hoặc quá tối.
  long sum[4] = {0, 0, 0, 0};
  const int SAMPLES = 16;
  for (int n = 0; n < SAMPLES; n++) {
    sum[0] += analogRead(PIN_LDR_TL);
    sum[1] += analogRead(PIN_LDR_TR);
    sum[2] += analogRead(PIN_LDR_BL);
    sum[3] += analogRead(PIN_LDR_BR);
    delay(5);
  }
  int rawv[4];
  int mx = 0, avg = 0;
  for (int i = 0; i < 4; i++) {
    rawv[i] = (int)(sum[i] / SAMPLES);
    if (LM393_INVERT_ANALOG) rawv[i] = 4095 - rawv[i];
    if (rawv[i] > mx) mx = rawv[i];
    avg += rawv[i];
  }
  avg /= 4;

  if (mx >= 3900) {
    calMsg = "QUA SANG: cam bien bao hoa (ADC>=3900). Che bot anh sang cho 4 cam bien roi can bang lai";
    Serial.printf("[CALIB] TU CHOI: %s | ADC tho: %d %d %d %d\n", calMsg.c_str(), rawv[0], rawv[1], rawv[2], rawv[3]);
    return;
  }
  if (avg < 300) {
    calMsg = "QUA TOI: anh sang qua yeu de can bang (ADC trung binh < 300)";
    Serial.printf("[CALIB] TU CHOI: %s | ADC tho: %d %d %d %d\n", calMsg.c_str(), rawv[0], rawv[1], rawv[2], rawv[3]);
    return;
  }

  const char* keys[4] = {"gTL", "gTR", "gBL", "gBR"};
  for (int i = 0; i < 4; i++) {
    float g = (rawv[i] > 0) ? (float)avg / (float)rawv[i] : 1.0f;
    calGain[i] = constrain(g, 0.5f, 2.0f);
    prefs.putFloat(keys[i], calGain[i]);
  }
  // Hệ số nhân thay thế độ lệch cộng cũ: đưa offset về 0 để hai cách không cộng dồn
  calOffsetTL = calOffsetTR = calOffsetBL = calOffsetBR = 0;
  prefs.putInt("offTL", 0); prefs.putInt("offTR", 0); prefs.putInt("offBL", 0); prefs.putInt("offBR", 0);
  calMsg = "OK: he so TL/TR/BL/BR = " + String(calGain[0], 3) + " / " + String(calGain[1], 3) + " / " + String(calGain[2], 3) + " / " + String(calGain[3], 3);
  Serial.printf("[CALIB] Da can bang sang thanh cong: ADC tho %d %d %d %d (TB %d) -> he so %.3f %.3f %.3f %.3f\n",
                rawv[0], rawv[1], rawv[2], rawv[3], avg, calGain[0], calGain[1], calGain[2], calGain[3]);
}

void setHomePosition() {
  if (m2Homing) return;
  stopMotors();
  motor1Angle = 90.0f;
  motor1Steps = 0;
  if (!m2Homed) { motor2Angle = 90.0f; motor2Steps = 0; }   // M2 đã có gốc từ công tắc hành trình thì giữ nguyên
  prefs.putFloat("m1Angle", motor1Angle);
  prefs.putFloat("m2Angle", motor2Angle);
  lastSavedM1 = 90.0f;
  lastSavedM2 = motor2Angle;
}

void readLDRSensors() {
  // Lấy trung bình 8 mẫu kết hợp delay 25us giữa các kênh để triệt tiêu crosstalk và nhiễu ADC
  long sTL = 0, sTR = 0, sBL = 0, sBR = 0;
  const int SAMPLES = 8;
  for (int i = 0; i < SAMPLES; i++) {
    sTL += analogRead(PIN_LDR_TL);
    delayMicroseconds(25);
    sTR += analogRead(PIN_LDR_TR);
    delayMicroseconds(25);
    sBL += analogRead(PIN_LDR_BL);
    delayMicroseconds(25);
    sBR += analogRead(PIN_LDR_BR);
    delayMicroseconds(25);
  }

  int raw[4] = {
    (int)(sTL / SAMPLES),
    (int)(sTR / SAMPLES),
    (int)(sBL / SAMPLES),
    (int)(sBR / SAMPLES)
  };

  // Đảo giá trị nếu module LM393 kéo AO xuống LOW khi trời sáng
  if (LM393_INVERT_ANALOG) {
    for (int i = 0; i < 4; i++) {
      raw[i] = 4095 - raw[i];
    }
  }

  // Lưu ADC thô (đã đảo chiều) để hiển thị và phát hiện bão hòa
  ldrSat = false;
  for (int i = 0; i < 4; i++) {
    ldrRawIn[i] = raw[i];
    if (raw[i] >= 4000) ldrSat = true;
  }

  // Khử sai số lệch quang trở: offset cộng (cũ, mặc định 0) rồi hệ số nhân cân bằng sáng
  int calOffsets[4] = { calOffsetTL, calOffsetTR, calOffsetBL, calOffsetBR };
  for (int i = 0; i < 4; i++) {
    raw[i] = constrain((int)((raw[i] - calOffsets[i]) * calGain[i]), 0, 4095);
  }

  // Hiệu chuẩn riêng từng cảm biến để đưa giá trị ánh sáng về cùng thang đo 0–1000
  // S = 1000 * (ADC - ADC_dark) / (ADC_bright - ADC_dark)   (ADC thô vẫn là 0–4095)
  // Đảm bảo giá trị càng lớn tương ứng cường độ sáng càng cao, kiểm tra tránh chia cho 0
  float sNew[4];
  for (int i = 0; i < 4; i++) {
    int range = calLDR[i].adcBright - calLDR[i].adcDark;
    if (range <= 0) range = 1; // Chống chia cho 0
    float s = 1000.0f * (float)(raw[i] - calLDR[i].adcDark) / (float)range;
    sNew[i] = constrain(s, 0.0f, 1000.0f);
  }

  // Bộ lọc thông thấp Exponential Moving Average (EMA) với hệ số alpha (khởi tạo 0.20)
  // S_filtered = alpha * S_new + (1 - alpha) * S_previous
  if (!ldrFilterInit) {
    for (int i = 0; i < 4; i++) {
      ldrFiltered[i] = sNew[i];
    }
    ldrFilterInit = true;
  } else {
    for (int i = 0; i < 4; i++) {
      ldrFiltered[i] = LDR_EMA_ALPHA * sNew[i] + (1.0f - LDR_EMA_ALPHA) * ldrFiltered[i];
    }
  }

  // Cập nhật giá trị đã lọc, thang 0–1000 (dùng cho thuật toán bám hướng và hiển thị)
  ldrTL = (int)(ldrFiltered[0] + 0.5f);
  ldrTR = (int)(ldrFiltered[1] + 0.5f);
  ldrBL = (int)(ldrFiltered[2] + 0.5f);
  ldrBR = (int)(ldrFiltered[3] + 0.5f);
}

void calculateTrackingErrors() {
  dL = (float)(ldrTL + ldrBL) / 2.0f;
  dR = (float)(ldrTR + ldrBR) / 2.0f;
  dT = (float)(ldrTL + ldrTR) / 2.0f;
  dB = (float)(ldrBL + ldrBR) / 2.0f;

  avgTop = (int)(dT + 0.5f);
  avgBottom = (int)(dB + 0.5f);
  avgLeft = (int)(dL + 0.5f);
  avgRight = (int)(dR + 0.5f);
  avgLight = (int)((dL + dR) / 2.0f + 0.5f);

  // Quản lý xác nhận BAN ĐÊM (NIGHT) với độ trễ liên tục (chống bóng mây / nhiễu cảm biến)
  static unsigned long lowLightStart = 0;
  static unsigned long brightLightStart = 0;

  int nowMin = localMinutes();
  bool timeKnown = (nowMin >= 0 && sunriseMin >= 0 && sunsetMin >= 0);
  if (nightMode == 2) {                               // CHỦ ĐỘNG TẮT: luôn ban ngày, bám nắng bình thường
    lowLightStart = 0; brightLightStart = 0;
    if (isNightMode) {
      isNightMode = false; nightState = NIGHT_IDLE;
      Serial.println(F("[NIGHT MODE] TAT NIGHT CHU DONG -> BAM NANG."));
    }
  } else if (nightMode == 1) {                        // CHỦ ĐỘNG BẬT: ép vào NIGHT ngay
    lowLightStart = 0; brightLightStart = 0;
    if (!isNightMode) {
      isNightMode = true; nightState = NIGHT_HOMING;
      Serial.println(F("[NIGHT MODE] Vao NIGHT CHU DONG (nguoi dung bam)."));
    }
  } else if (timeKnown) {                             // TỰ ĐỘNG: sau hoàng hôn (đến bình minh) và PV < 5 V
    bool afterSunset = (nowMin >= sunsetMin || nowMin < sunriseMin);
    if (afterSunset && solarVoltage < NIGHT_PV_V) {
      brightLightStart = 0;
      if (lowLightStart == 0) {
        lowLightStart = millis();
      } else if (millis() - lowLightStart >= NIGHT_CONFIRM_MS && !isNightMode) {
        isNightMode = true; nightState = NIGHT_HOMING;
        Serial.printf("[NIGHT MODE] Sau hoang hon (%02d:%02d) va PV=%.1fV < 5V -> VAO NIGHT, VE VI TRI BAN DEM (M1 20, M2 0).\n", sunsetMin / 60, sunsetMin % 60, solarVoltage);
      }
    } else if (!afterSunset || solarVoltage >= NIGHT_PV_V + 1.0f) {   // trễ 1 V chống nhấp nháy
      lowLightStart = 0;
      if (brightLightStart == 0) {
        brightLightStart = millis();
      } else if (millis() - brightLightStart >= DAY_CONFIRM_MS && isNightMode) {
        isNightMode = false; nightState = NIGHT_IDLE;
        Serial.println(F("[NIGHT MODE] Het dem (sang hoac PV >= 6V) -> THOAT NIGHT, BAM NANG."));
      }
    } else { lowLightStart = 0; brightLightStart = 0; }
  } else {                                            // Chưa có giờ/thời tiết (không Internet): dùng cảm biến ánh sáng như cũ
  if (avgLight < NIGHT_ENTER_THRESH) {
    brightLightStart = 0;
    if (lowLightStart == 0) {
      lowLightStart = millis();
    } else if (millis() - lowLightStart >= NIGHT_CONFIRM_MS) {
      if (!isNightMode) {
        isNightMode = true;
        nightState = NIGHT_HOMING;
        Serial.println(F("[NIGHT MODE] Anh sang thap duy tri lien tuc 5 giay -> XAC NHAN BAN DEM, VE VI TRI BAN DEM (M1 20, M2 0)."));
      }
    }
  } else if (avgLight > NIGHT_EXIT_THRESH) {
    lowLightStart = 0;
    if (brightLightStart == 0) {
      brightLightStart = millis();
    } else if (millis() - brightLightStart >= DAY_CONFIRM_MS) {
      if (isNightMode) {
        isNightMode = false;
        nightState = NIGHT_IDLE;
        Serial.println(F("[NIGHT MODE] Troi sang ro duy tri lien tuc 3 giay -> THOAT BAN DEM, BAT DAU BAM NANG."));
      }
    }
  } else {
    lowLightStart = 0;
    brightLightStart = 0;
  }
  }

  if (isNightMode) {
    errM2 = 0.0f;
    errM1 = 0.0f;
    diffHorizontal = 0.0f;
    diffVertical = 0.0f;
    return;
  }

  // Tính sai lệch điều khiển theo %:
  // E_M2 = 100 * (dL - dR) / max(dL + dR, 1)
  // E_M1 = 100 * (dT - dB) / max(dT + dB, 1)
  float sumLR = max(dL + dR, 1.0f);
  float sumTB = max(dT + dB, 1.0f);

  errM2 = 100.0f * (dL - dR) / sumLR; // Sai lệch Trái/Phải điều khiển Motor 2 (%)
  errM1 = 100.0f * (dT - dB) / sumTB; // Sai lệch Trên/Dưới điều khiển Motor 1 (%)

  // Đồng bộ với biến hiển thị TFT & Web Dashboard
  diffHorizontal = errM2;
  diffVertical   = errM1;
}

void updateMotorSpeedRamp(float dt) {
  if (dt <= 0.001f) dt = 0.05f;

  // ==================== XỬ LÝ ĐỘNG CƠ 1 (TRỤC ĐỨNG) ====================
  bool reqRunM1 = (targetFreqM1 > 0.0f) && !isEmergencyStop;

  // Kiểm tra giới hạn cứng:
  if (reqRunM1) {
    if (desiredDirRightM1 && motor1Angle >= MOTOR1_MAX_ANGLE) reqRunM1 = false;
    if (!desiredDirRightM1 && motor1Angle <= MOTOR1_MIN_ANGLE) reqRunM1 = false;
  }

  // ĐẢO CHIỀU AN TOÀN: Khi đang chạy mà cần đổi chiều, giảm tốc về 0 trước rồi mới đổi chân DIR!
  if (reqRunM1 && m1Running && (desiredDirRightM1 != m1DirRight)) {
    targetFreqM1 = 0.0f; // Ép đích về 0 để hãm mềm
    if (currentFreqM1 <= 20.0f) {
      m1DirRight = desiredDirRightM1;
      digitalWrite(M1_DIR, (m1DirRight ^ MOTOR1_INVERT_DIR) ? HIGH : LOW);
    }
  } else if (reqRunM1) {
    if (!m1Running && currentFreqM1 <= 0.0f) {
      m1DirRight = desiredDirRightM1;
      digitalWrite(M1_DIR, (m1DirRight ^ MOTOR1_INVERT_DIR) ? HIGH : LOW);
    }
  } else {
    targetFreqM1 = 0.0f;
  }

  // Acceleration Ramp Motor 1:
  // F_current mới = F_current cũ + clamp(F_target - F_current cũ, -A_max * dt, A_max * dt)
  float maxStepDeltaF1 = A_MAX_M1 * dt;
  float deltaF1 = constrain(targetFreqM1 - currentFreqM1, -maxStepDeltaF1, maxStepDeltaF1);
  currentFreqM1 += deltaF1;

  if (targetFreqM1 == 0.0f && currentFreqM1 < (F_MIN_M1 * 0.4f)) {
    currentFreqM1 = 0.0f;
  }

  if (currentFreqM1 > 0.0f) {
    m1Running = true;
    m1State = m1DirRight ? MOVING_RIGHT : MOVING_LEFT;
    stepIntervalM1Us = (uint32_t)(1000000.0f / currentFreqM1);
    enableDrivers();
  } else {
    m1Running = false;
    m1State = STOPPED;
    stepIntervalM1Us = 0;
  }

  // ==================== XỬ LÝ ĐỘNG CƠ 2 (TRỤC NGANG) ====================
  bool reqRunM2 = (targetFreqM2 > 0.0f) && !isEmergencyStop;

  if (reqRunM2) {
    if (desiredDirRightM2 && motor2Angle >= MOTOR2_MAX_ANGLE) reqRunM2 = false;
    if (!desiredDirRightM2 && motor2Angle <= MOTOR2_MIN_ANGLE) reqRunM2 = false;
    if (pcfOK && desiredDirRightM2 && ct2Hit) reqRunM2 = false;     // công tắc hành trình M2 đang chạm
    if (pcfOK && !desiredDirRightM2 && ct1Hit) reqRunM2 = false;
  }

  if (reqRunM2 && m2Running && (desiredDirRightM2 != m2DirRight)) {
    targetFreqM2 = 0.0f;
    if (currentFreqM2 <= 15.0f) {
      m2DirRight = desiredDirRightM2;
      digitalWrite(M2_DIR, (m2DirRight ^ MOTOR2_INVERT_DIR) ? HIGH : LOW);
    }
  } else if (reqRunM2) {
    if (!m2Running && currentFreqM2 <= 0.0f) {
      m2DirRight = desiredDirRightM2;
      digitalWrite(M2_DIR, (m2DirRight ^ MOTOR2_INVERT_DIR) ? HIGH : LOW);
    }
  } else {
    targetFreqM2 = 0.0f;
  }

  // Acceleration Ramp Motor 2:
  float maxStepDeltaF2 = A_MAX_M2 * dt;
  float deltaF2 = constrain(targetFreqM2 - currentFreqM2, -maxStepDeltaF2, maxStepDeltaF2);
  currentFreqM2 += deltaF2;

  if (targetFreqM2 == 0.0f && currentFreqM2 < (F_MIN_M2 * 0.4f)) {
    currentFreqM2 = 0.0f;
  }

  if (currentFreqM2 > 0.0f) {
    m2Running = true;
    m2State = m2DirRight ? MOVING_Y_RIGHT : MOVING_Y_LEFT;
    stepIntervalM2Us = (uint32_t)(1000000.0f / currentFreqM2);
    enableDrivers();
  } else {
    m2Running = false;
    m2State = STOPPED;
    stepIntervalM2Us = 0;
  }
}

void updateCoarseFineTracking() {
  float absErr1 = fabs(errM1);
  float absErr2 = fabs(errM2);

  // 1. Quản lý trạng thái 3 cấp độ (Coarse / Fine / Hold) & Vùng trễ (Hysteresis)
  // Trục Đứng (Motor 1):
  if (stageM1 == STAGE_HOLD) {
    if (absErr1 > HYST_COARSE_ENTER) stageM1 = STAGE_COARSE;
    else if (absErr1 > HYST_FINE_ENTER) stageM1 = STAGE_FINE;
  } else if (stageM1 == STAGE_FINE) {
    if (absErr1 > HYST_COARSE_ENTER) stageM1 = STAGE_COARSE;
    else if (absErr1 <= HYST_HOLD_ENTER) stageM1 = STAGE_HOLD;
  } else if (stageM1 == STAGE_COARSE) {
    if (absErr1 < HYST_COARSE_EXIT) {
      if (absErr1 <= HYST_HOLD_ENTER) stageM1 = STAGE_HOLD;
      else stageM1 = STAGE_FINE;
    }
  }

  // Trục Ngang (Motor 2):
  if (stageM2 == STAGE_HOLD) {
    if (absErr2 > HYST_COARSE_ENTER) stageM2 = STAGE_COARSE;
    else if (absErr2 > HYST_FINE_ENTER) stageM2 = STAGE_FINE;
  } else if (stageM2 == STAGE_FINE) {
    if (absErr2 > HYST_COARSE_ENTER) stageM2 = STAGE_COARSE;
    else if (absErr2 <= HYST_HOLD_ENTER) stageM2 = STAGE_HOLD;
  } else if (stageM2 == STAGE_COARSE) {
    if (absErr2 < HYST_COARSE_EXIT) {
      if (absErr2 <= HYST_HOLD_ENTER) stageM2 = STAGE_HOLD;
      else stageM2 = STAGE_FINE;
    }
  }

  // 2. Nhãn trạng thái hiển thị
  if (stageM1 == STAGE_COARSE || stageM2 == STAGE_COARSE) {
    trackingStatus = "COARSE TRACKING";
  } else if (stageM1 == STAGE_FINE || stageM2 == STAGE_FINE) {
    trackingStatus = "FINE TRACKING";
  } else {
    trackingStatus = "HOLD POSITION";
  }

  // 3. Quy tắc xác định hướng quay và tốc độ theo sai lệch (Định hướng chuẩn xác 100%, không đảo chiều ngẫu nhiên)
  // ĐỘNG CƠ 1 (TRỤC ĐỨNG):
  // dT > dB (errM1 > 0): Phía Trên sáng hơn -> Quay LÊN (desiredDirRightM1 = true)
  // dB > dT (errM1 < 0): Phía Dưới sáng hơn -> Quay XUỐNG (desiredDirRightM1 = false)
  if (stageM1 != STAGE_HOLD) {
    desiredDirRightM1 = (errM1 > 0);
    float fCalc1 = K_SPEED_M1 * absErr1;
    targetFreqM1 = constrain(fCalc1, F_MIN_M1, F_MAX_M1);

    // Kiểm tra giới hạn hành trình và Slow Zone cho Motor 1 (AUTO trong 20°–160°):
    if (desiredDirRightM1) {
      // Đang quay LÊN (hướng về 180°):
      if (motor1Angle >= AUTO_MAX_M1) {
        // Đã chạm giới hạn trên (160°) -> KHÓA CHIỀU LÊN!
        targetFreqM1 = 0.0f;
      } else if (motor1Angle >= (AUTO_MAX_M1 - MOTOR1_SLOW_ZONE)) {
        // Tiến gần giới hạn trên (150° - 160°) -> Giảm tốc độ an toàn
        targetFreqM1 = F_MIN_M1;
      }
    } else {
      // Đang quay XUỐNG (hướng về 0°):
      if (motor1Angle <= AUTO_MIN_M1) {
        // Đã chạm giới hạn dưới (20°) -> KHÓA CHIỀU XUỐNG!
        targetFreqM1 = 0.0f;
      } else if (motor1Angle <= (AUTO_MIN_M1 + MOTOR1_SLOW_ZONE)) {
        // Tiến gần giới hạn dưới (20° - 30°) -> Giảm tốc độ an toàn
        targetFreqM1 = F_MIN_M1;
      }
    }
  } else {
    targetFreqM1 = 0.0f;
  }

  // ĐỘNG CƠ 2 (TRỤC NGANG):
  // dL > dR (errM2 > 0): Phía Trái sáng hơn -> Quay TRÁI (desiredDirRightM2 = false)
  // dR > dL (errM2 < 0): Phía Phải sáng hơn -> Quay PHẢI (desiredDirRightM2 = true)
  if (stageM2 != STAGE_HOLD) {
    desiredDirRightM2 = (errM2 < 0);
    float fCalc2 = K_SPEED_M2 * absErr2;
    targetFreqM2 = constrain(fCalc2, F_MIN_M2, F_MAX_M2);

    // Kiểm tra giới hạn hành trình cho Motor 2:
    if (desiredDirRightM2) {
      if (motor2Angle >= AUTO_MAX_M2) {
        targetFreqM2 = 0.0f;
      } else if (motor2Angle >= (AUTO_MAX_M2 - MOTOR2_SLOW_ZONE)) {
        targetFreqM2 = F_MIN_M2;
      }
    } else {
      if (motor2Angle <= AUTO_MIN_M2) {
        targetFreqM2 = 0.0f;
      } else if (motor2Angle <= (AUTO_MIN_M2 + MOTOR2_SLOW_ZONE)) {
        targetFreqM2 = F_MIN_M2;
      }
    }
  } else {
    targetFreqM2 = 0.0f;
  }
}

void readINA219(); // Khai báo trước để updateMpptTracking có thể đọc dữ liệu điện tức thời

// ================================================================
// MPPT MOI: DO THUA - GIU LAU - XOAY EM (thay P&O 0.5 do moi 0.35 s xoay giat o toc do toi da va khong bao gio dung)
//  - Phan lon thoi gian tam pin DUNG YEN (giu vi tri LDR). Moi MPPT_PROBE_EVERY_MS thu +-MPPT_PROBE_DEG mot truc (luan phien).
//  - Xoay KHONG CHAN: dat so buoc + tan so dich, updateMotorSpeedRamp tang toc em, motorTask phat xung.
//  - Cho MPPT_SETTLE_MS cho cong suat on dinh roi do lai: tot hon >= 1% thi giu, nguoc lai tra ve va doi chieu.
//  - Cong suat tut >= 4% hai lan lien tiep -> do lai som. Khong lech qua MPPT_MAX_EXC_DEG so voi vi tri luc vao giai doan 2.
//  - Lech quang hoc > 5% hai lan lien tiep -> ve giai doan 1 (nhu cu).
// ================================================================
const float MPPT_PROBE_DEG = 1.0f;
const unsigned long MPPT_PROBE_EVERY_MS = 30000;
const unsigned long MPPT_SETTLE_MS = 1500;
const float MPPT_GAIN = 0.01f;
const float MPPT_DROP = 0.04f;
const float MPPT_MAX_EXC_DEG = 3.0f;
const float MPPT_FREQ_M1 = 500.0f;   // Hz: M1 (hop so 51:1)
const float MPPT_FREQ_M2 = 200.0f;   // Hz: M2 (puly)
enum MpptPhase { MPP_HOLD = 0, MPP_MOVING, MPP_SETTLE, MPP_REV_MOVING, MPP_REV_SETTLE };
MpptPhase mpptPhase = MPP_HOLD;
unsigned long mpptT0 = 0, mpptLastProbe = 0, mpptChk = 0;
float mpptP0 = 0.0f, mpptRefP = 0.0f;
int mpptAxisNext = 2;                    // truc do lan toi: 1 = M1, 2 = M2
int mpptAxisCur = 2;
int mpptDirSign[3] = {0, 1, 1};          // chieu do hien tai cua truc 1, 2
float mpptAnchor[3] = {0.0f, 0.0f, 0.0f};
int mpptLowCnt = 0, mpptClimb = 0;

float mpptMeasurePower() {               // trung binh 8 mau de khu nhieu INA219
  if (!inaPVOK) return 0.0f;
  float sum = 0.0f;
  for (int i = 0; i < 8; i++) {
    sum += (inaPV.getBusVoltage_V() + inaPV.getShuntVoltage_mV() / 1000.0f) * (inaPV.getCurrent_mA() / 1000.0f);
    delay(3);
  }
  float p = sum / 8.0f;
  return p < 0.0f ? 0.0f : p;
}

bool mpptAxisMoving(int axis) {
  return axis == 1 ? (m1Running || targetStepsRemainingM1 > 0) : (m2Running || targetStepsRemainingM2 > 0);
}

// Bat dau xoay em deg do (dau = chieu) tren truc axis, khong chan loop()
void mpptStartMove(int axis, float deg) {
  bool right = deg > 0.0f;
  if (axis == 1) {
    if ((right && motor1Angle >= MOTOR1_MAX_ANGLE) || (!right && motor1Angle <= MOTOR1_MIN_ANGLE)) return;
    long steps = (long)(fabs(deg) * STEPS_PER_DEG_M1); if (steps < 1) steps = 1;
    manContinuousHoldM1 = false;
    targetStepsRemainingM1 = steps;
    desiredDirRightM1 = right;
    targetFreqM1 = MPPT_FREQ_M1;
  } else {
    if ((right && motor2Angle >= MOTOR2_MAX_ANGLE) || (!right && motor2Angle <= MOTOR2_MIN_ANGLE)) return;
    long steps = (long)(fabs(deg) * STEPS_PER_DEG_M2); if (steps < 1) steps = 1;
    manContinuousHoldM2 = false;
    targetStepsRemainingM2 = steps;
    desiredDirRightM2 = right;
    targetFreqM2 = MPPT_FREQ_M2;
  }
}

// Goi khi vua vao giai doan 2
void mpptEnter() {
  mpptPhase = MPP_HOLD;
  mpptAnchor[1] = motor1Angle; mpptAnchor[2] = motor2Angle;
  mpptLastProbe = millis() - (MPPT_PROBE_EVERY_MS - 3000);   // do lan dau sau ~3 s
  mpptChk = millis(); mpptLowCnt = 0; mpptClimb = 0; mpptRefP = 0.0f;
}

void updateMpptTracking() {
  // Lech quang hoc > 5% hai lan lien tiep -> quay ve giai doan 1 de dinh huong lai
  if (fabs(errM1) > 5.0f || fabs(errM2) > 5.0f) {
    opticalDriftCount++;
    if (opticalDriftCount >= 2) {
      isStage2Active = false;
      consecutiveHoldChecks = 0;
      mpptStableCount = 0;
      opticalDriftCount = 0;
      mpptPhase = MPP_HOLD;
      targetStepsRemainingM1 = 0; targetStepsRemainingM2 = 0;
      Serial.println(F("[HYBRID TRACKING] Sai lech quang hoc > 5% -> QUAY VE GIAI DOAN 1!"));
      return;
    }
  } else {
    opticalDriftCount = 0;
  }

  readINA219();
  if (mpptPhase == MPP_HOLD && solarPower < MPPT_P_MIN) {   // troi toi / cong suat qua nho: khoa theo tam quang hoc
    trackingStatus = "HOLD POSITION";
    mpptStableCount = 0;
    return;
  }

  unsigned long now = millis();
  switch (mpptPhase) {
    case MPP_HOLD: {
      trackingStatus = "MPPT Pmax";
      if (now - mpptChk >= 1000) {
        mpptChk = now;
        float pnow = mpptMeasurePower();
        if (mpptRefP <= 0.0f) mpptRefP = pnow;
        if (pnow < mpptRefP * (1.0f - MPPT_DROP)) mpptLowCnt++; else mpptLowCnt = 0;
        if (pnow > mpptRefP) mpptRefP = pnow;
        bool early = (mpptLowCnt >= 2);
        if (early || now - mpptLastProbe >= MPPT_PROBE_EVERY_MS) {
          mpptP0 = pnow; mpptLowCnt = 0;
          mpptAxisNext = 3 - mpptAxisNext;                    // luan phien 2 truc
          int ax = mpptAxisNext;
          float ang = (ax == 1) ? motor1Angle : motor2Angle;
          int d = mpptDirSign[ax];
          if (fabs(ang + d * MPPT_PROBE_DEG - mpptAnchor[ax]) > MPPT_MAX_EXC_DEG) { d = -d; mpptDirSign[ax] = d; }
          if (fabs(ang + d * MPPT_PROBE_DEG - mpptAnchor[ax]) > MPPT_MAX_EXC_DEG) { mpptLastProbe = now; break; }
          mpptAxisCur = ax;
          mpptStartMove(ax, d * MPPT_PROBE_DEG);
          mpptT0 = now; mpptPhase = MPP_MOVING;
          trackingStatus = "MPPT P&O";
        }
      }
      break;
    }
    case MPP_MOVING:
      trackingStatus = "MPPT P&O";
      if (now - mpptT0 > 300 && !mpptAxisMoving(mpptAxisCur)) { mpptT0 = now; mpptPhase = MPP_SETTLE; }
      break;
    case MPP_SETTLE: {
      trackingStatus = "MPPT P&O";
      if (now - mpptT0 >= MPPT_SETTLE_MS) {
        float p1 = mpptMeasurePower();
        int ax = mpptAxisCur, d = mpptDirSign[ax];
        if (p1 >= mpptP0 * (1.0f + MPPT_GAIN)) {              // tot hon: giu vi tri moi, thu tiep cung chieu (toi da 5 lan)
          mpptRefP = p1; mpptClimb++;
          mpptLastProbe = now - (MPPT_PROBE_EVERY_MS - 2500);
          if (mpptClimb >= 5) { mpptClimb = 0; mpptLastProbe = now; }
          mpptAxisNext = 3 - mpptAxisCur;                     // lan toi do lai chinh truc nay
          mpptPhase = MPP_HOLD; mpptChk = now;
          Serial.printf("[MPPT] Giu vi tri moi M%d (P %.2f -> %.2f W)\n", ax, mpptP0, p1);
        } else {                                              // khong tot hon: tra ve, doi chieu
          mpptStartMove(ax, -d * MPPT_PROBE_DEG);
          mpptDirSign[ax] = -d; mpptClimb = 0;
          mpptT0 = now; mpptPhase = MPP_REV_MOVING;
        }
      }
      break;
    }
    case MPP_REV_MOVING:
      trackingStatus = "MPPT P&O";
      if (now - mpptT0 > 300 && !mpptAxisMoving(mpptAxisCur)) { mpptT0 = now; mpptPhase = MPP_REV_SETTLE; }
      break;
    case MPP_REV_SETTLE:
      if (now - mpptT0 >= MPPT_SETTLE_MS) {
        mpptRefP = mpptMeasurePower();
        mpptLastProbe = now; mpptPhase = MPP_HOLD; mpptChk = now;
      }
      break;
  }
}

void updateAutoTracking() {
  if (m2Homing) { trackingStatus = "M2 HOMING"; return; }
  if (!autoMode) {
    trackingStatus = "MANUAL";
    return;
  }

  // 1. Tính toán sai lệch 4 hướng & xác nhận ban đêm
  calculateTrackingErrors();

  // 2. XỬ LÝ CHẾ ĐỘ BAN ĐÊM (NIGHT MODE) - ĐƯA HAI ĐỘNG CƠ ĐỒNG THỜI VỀ 0.0° VỚI RAMP
  if (isNightMode) {
    stageM1 = STAGE_HOLD;
    stageM2 = STAGE_HOLD;
    isStage2Active = false;
    consecutiveHoldChecks = 0;
    opticalDriftCount = 0;

    // Kiểm tra xem cả hai động cơ đã về vị trí ban đêm chưa (M1 = MOTOR1_HOME_ANGLE = 20°, M2 = 0°)
    bool m1AtHome = (motor1Angle <= MOTOR1_HOME_ANGLE + 0.2f);
    // Có PCF: M2 phải chạm CT1 rồi bật ra 2° (nightM2Parked). Không có PCF: về 0° theo góc đếm như cũ.
    bool m2AtHome = pcfOK ? nightM2Parked : (motor2Angle <= MOTOR2_HOME_ANGLE + 0.2f);
    if (pcfOK && m1AtHome && !m1Running && !nightM2Parked && m2HomeState != HM_FAIL) {
      targetFreqM2 = 0.0f;
      trackingStatus = "NIGHT: M2 CHAM CT1";
      m2HomeStart("ban dem", true, true);           // chạm CT1 -> bật ra 2° (m2HomeTick làm tiếp)
      return;
    }

    if (m1AtHome && m2AtHome) {
      if (nightState != NIGHT_HOLD) {
        nightState = NIGHT_HOLD;
        trackingStatus = "NIGHT_HOLD";
        Serial.printf("[NIGHT MODE] Ca 2 dong co da ve vi tri ban dem (M1=%.1f°, M2=%.1f°)! Chuyen sang NIGHT_HOLD.\n", 
                      motor1Angle, motor2Angle);
      }
      targetFreqM1 = 0.0f;
      targetFreqM2 = 0.0f;
    } else {
      nightState = NIGHT_HOMING;
      trackingStatus = pcfOK ? "NIGHT HOMING (M1 20°, sau do M2 CT1)" : "NIGHT HOMING (20°/0°)";

      // Điều khiển Motor 1 về MOTOR1_HOME_ANGLE (20°)
      if (!m1AtHome) {
        desiredDirRightM1 = false; // moveDown về 20°
        float errAngle1 = motor1Angle - MOTOR1_HOME_ANGLE;
        if (errAngle1 <= MOTOR1_SLOW_ZONE) {
          targetFreqM1 = F_MIN_M1; // Giảm tốc độ mềm khi tiến gần 20°
        } else {
          float fHome1 = F_MIN_M1 + (F_MAX_M1 * 0.5f - F_MIN_M1) * (errAngle1 / 90.0f);
          targetFreqM1 = constrain(fHome1, F_MIN_M1, F_MAX_M1 * 0.6f);
        }
      } else {
        targetFreqM1 = 0.0f;
      }

      // Điều khiển Motor 2 về 0.0° (chỉ khi không có PCF; có PCF thì chờ M1 xong rồi chạm CT1)
      if (!m2AtHome && !pcfOK) {
        desiredDirRightM2 = false; // moveLeft về 0°
        float errAngle2 = motor2Angle - MOTOR2_HOME_ANGLE;
        if (errAngle2 <= MOTOR2_SLOW_ZONE) {
          targetFreqM2 = F_MIN_M2; // Giảm tốc độ mềm khi tiến gần 0°
        } else {
          float fHome2 = F_MIN_M2 + (F_MAX_M2 * 0.5f - F_MIN_M2) * (errAngle2 / 90.0f);
          targetFreqM2 = constrain(fHome2, F_MIN_M2, F_MAX_M2 * 0.6f);
        }
      } else {
        targetFreqM2 = 0.0f;
      }
    }

    // Cập nhật Acceleration Ramp chống giật cho cả 2 động cơ khi về HOME
    static unsigned long lastNightRampMs = 0;
    unsigned long now = millis();
    float dt = (lastNightRampMs == 0) ? 0.05f : (float)(now - lastNightRampMs) / 1000.0f;
    lastNightRampMs = now;
    updateMotorSpeedRamp(dt);
    return;
  }

  // 3. CHẾ ĐỘ BAN NGÀY - QUẢN LÝ GIAI ĐOẠN 1 (LDR) VÀ GIAI ĐOẠN 2 (MPPT P&O)
  if (!isStage2Active) {
    updateCoarseFineTracking();

    // Điều kiện chuyển sang Giai đoạn 2:
    // Cả 2 trục đạt sai lệch <= 3% duy trì liên tục ít nhất 3 lần kiểm tra và ánh sáng đạt ngưỡng
    bool bothInHold = (stageM1 == STAGE_HOLD && stageM2 == STAGE_HOLD && fabs(errM1) <= HOLD_THRESH && fabs(errM2) <= HOLD_THRESH);
    if (bothInHold) {
      consecutiveHoldChecks++;
      if (consecutiveHoldChecks >= 3) {
        isStage2Active = true;
        mpptEnter();
        mpptPrevPower = solarPower;
        mpptStableCount = 0;
        opticalDriftCount = 0;
        Serial.println(F("[HYBRID TRACKING] Can bang 3 lan lien tiep -> CHUYEN SANG GIAI DOAN 2 (MPPT P&O)!"));
      }
    } else {
      consecutiveHoldChecks = 0;
    }
  } else {
    updateMpptTracking();
  }

  // 4. Cập nhật bộ điều khiển tốc độ & gia tốc Ramp chống giật ban ngày
  static unsigned long lastDayRampMs = 0;
  unsigned long now = millis();
  float dt = (lastDayRampMs == 0) ? 0.05f : (float)(now - lastDayRampMs) / 1000.0f;
  lastDayRampMs = now;
  updateMotorSpeedRamp(dt);
}

// ================================================================
// 13. ĐO LƯỜNG INA219
// ================================================================
void readINA219() {
  unsigned long now = millis();
  float dt_hours = (lastEnergyCalc == 0) ? 0.0f : (float)(now - lastEnergyCalc) / 3600000.0f;
  lastEnergyCalc = now;

  if (inaPVOK) {
    float bus = inaPV.getBusVoltage_V();
    float shunt = inaPV.getShuntVoltage_mV() / 1000.0f;

    solarVoltage = bus + shunt;
    solarCurrent = inaPV.getCurrent_mA() / 1000.0f;
    if (fabs(solarCurrent) < 0.01f) solarCurrent = 0.0f;
    solarPower = solarVoltage * solarCurrent;
    if (fabs(solarPower) < 0.05f) solarPower = 0.0f;
    else solarEnergyWh += solarPower * dt_hours;
  }

  if (inaBatteryOK) {
    float bus = inaBattery.getBusVoltage_V();
    float shunt = inaBattery.getShuntVoltage_mV() / 1000.0f;

    batteryVoltage = bus + shunt;
    batteryCurrent = inaBattery.getCurrent_mA() / 1000.0f;
    if (fabs(batteryCurrent) < 0.01f) batteryCurrent = 0.0f;
    batteryPower = batteryVoltage * batteryCurrent;
    if (fabs(batteryPower) < 0.05f) batteryPower = 0.0f;
    else batteryEnergyWh += batteryPower * dt_hours;
  }
}

// ================================================================
// 14. TOUCH BUTTON GIAO DIỆN TFT
// ================================================================
void drawButton(int x, int y, int w, int h,
                const char* text, uint16_t color,
                uint8_t textSize = 1,
                uint16_t textColor = C_WHITE,
                uint16_t borderColor = C_WHITE) {
  tft.fillRoundRect(x, y, w, h, 5, color);
  tft.drawRoundRect(x, y, w, h, 5, borderColor);

  tft.setTextColor(textColor);
  tft.setTextSize(textSize);

  int textWidth = strlen(text) * 6 * textSize;
  int textHeight = 8 * textSize;

  int tx = x + (w - textWidth) / 2;
  int ty = y + (h - textHeight) / 2;

  if (tx < x + 2) tx = x + 2;
  if (ty < y + 2) ty = y + 2;

  tft.setCursor(tx, ty);
  tft.print(text);
}

void drawPageNav() {
  int y = 202;
  int h = 36;

  uint16_t colHome  = (currentScreen == SCREEN_HOME)     ? C_AMBER   : C_CARD_BG;
  uint16_t colMeas  = (currentScreen == SCREEN_MEASURE)  ? C_EMERALD : C_CARD_BG;
  uint16_t colGraph = (currentScreen == SCREEN_GRAPH)    ? C_CYAN    : C_CARD_BG;
  uint16_t colTrack = (currentScreen == SCREEN_TRACKING) ? C_ORANGE  : C_CARD_BG;
  uint16_t colSet   = (currentScreen == SCREEN_SETTING)  ? C_BLUE    : C_CARD_BG;

  uint16_t borHome  = (currentScreen == SCREEN_HOME)     ? C_WHITE   : C_CARD_BORDER;
  uint16_t borMeas  = (currentScreen == SCREEN_MEASURE)  ? C_WHITE   : C_CARD_BORDER;
  uint16_t borGraph = (currentScreen == SCREEN_GRAPH)    ? C_WHITE   : C_CARD_BORDER;
  uint16_t borTrack = (currentScreen == SCREEN_TRACKING) ? C_WHITE   : C_CARD_BORDER;
  uint16_t borSet   = (currentScreen == SCREEN_SETTING)  ? C_WHITE   : C_CARD_BORDER;

  uint16_t txtHome  = (currentScreen == SCREEN_HOME)     ? C_BG      : C_TEXT_MUTED;
  uint16_t txtMeas  = (currentScreen == SCREEN_MEASURE)  ? C_BG      : C_TEXT_MUTED;
  uint16_t txtGraph = (currentScreen == SCREEN_GRAPH)    ? C_BG      : C_TEXT_MUTED;
  uint16_t txtTrack = (currentScreen == SCREEN_TRACKING) ? C_BG      : C_TEXT_MUTED;
  uint16_t txtSet   = (currentScreen == SCREEN_SETTING)  ? C_WHITE   : C_TEXT_MUTED;

  drawButton(2,   y, 60, h, "HOME",  colHome,  1, txtHome,  borHome);
  drawButton(65,  y, 60, h, "MEAS",  colMeas,  1, txtMeas,  borMeas);
  drawButton(128, y, 60, h, "GRAPH", colGraph, 1, txtGraph, borGraph);
  drawButton(191, y, 60, h, "TRACK", colTrack, 1, txtTrack, borTrack);
  drawButton(254, y, 64, h, "SET",   colSet,   1, txtSet,   borSet);
}

// Chấm báo MATLAB còn nối (xanh) / mất (đỏ) khi đang MÔ PHỎNG - nằm bên trái hai nút chế độ
void drawSimLinkDot() {
  if (!simMode || isEmergencyStop) return;
  bool alive = udpHelloMs && (millis() - udpHelloMs < 5000);
  tft.fillCircle(163, 14, 5, alive ? C_EMERALD : C_RED);
  tft.drawCircle(163, 14, 5, C_WHITE);
}

// Hai nút liền nhau ở thanh tiêu đề trang Home: [REAL AUTO|MAN] [SIM]. Nút đang chọn tô đặc.
// Chạm REAL = thoát mô phỏng ngay; nhấn giữ 1 s vào SIM = vào mô phỏng (tránh bấm nhầm).
const int MODE_BTN_Y = 4, MODE_BTN_H = 20, REAL_BTN_X = 172, REAL_BTN_W = 70, SIM_BTN_X = 246, SIM_BTN_W = 70;

void drawModeButtons() {
  tft.setTextSize(1);
  // nút REAL
  uint16_t realFill = simMode ? C_DARK_GREY : C_EMERALD;
  tft.fillRoundRect(REAL_BTN_X, MODE_BTN_Y, REAL_BTN_W, MODE_BTN_H, 4, realFill);
  tft.setTextColor(simMode ? C_TEXT_MUTED : C_WHITE);
  const char* realTxt = autoMode ? "REAL AUTO" : "REAL MAN";
  tft.setCursor(REAL_BTN_X + (REAL_BTN_W - (int)strlen(realTxt) * 6) / 2, MODE_BTN_Y + 6);
  tft.print(realTxt);
  // nút SIM
  uint16_t simFill = simMode ? C_WHITE : C_CARD_BG;
  tft.fillRoundRect(SIM_BTN_X, MODE_BTN_Y, SIM_BTN_W, MODE_BTN_H, 4, simFill);
  tft.drawRoundRect(SIM_BTN_X, MODE_BTN_Y, SIM_BTN_W, MODE_BTN_H, 4, simMode ? C_ORANGE : C_CARD_BORDER);
  tft.setTextColor(simMode ? C_ORANGE : C_TEXT_MUTED);
  tft.setCursor(SIM_BTN_X + (SIM_BTN_W - 18) / 2, MODE_BTN_Y + 6);
  tft.print("SIM");
}

void drawHeader(const char* title, const char* badge = nullptr, uint16_t badgeCol = C_EMERALD, bool modeButtons = false) {
  uint16_t headBg = isEmergencyStop ? C_RED : (simMode ? C_ORANGE : C_HEADER_BG);   // MÔ PHỎNG: cả thanh tiêu đề màu cam trên mọi trang
  tft.fillRect(0, 0, SCREEN_W, 28, headBg);
  tft.drawFastHLine(0, 28, SCREEN_W, isEmergencyStop ? C_YELLOW : C_CARD_BORDER);

  tft.setTextColor(C_WHITE);
  tft.setTextSize(2);
  tft.setCursor(8, 6);
  if (isEmergencyStop) {
    tft.print("EMERGENCY STOP!");
  } else if (simMode && modeButtons) {
    tft.print("SIMULATION");
  } else {
    tft.print(title);
  }

  if (isEmergencyStop) {
    int bw = 54;
    int bx = SCREEN_W - bw - 6;
    tft.fillRoundRect(bx, 4, bw, 20, 4, C_YELLOW);
    tft.setTextColor(C_RED);
    tft.setTextSize(1);
    tft.setCursor(bx + 8, 10);
    tft.print("E-STOP");
  } else if (modeButtons) {
    drawModeButtons();
    drawSimLinkDot();
  } else if (badge != nullptr) {
    int bw = strlen(badge) * 6 + 12;
    int bx = SCREEN_W - bw - 6;
    tft.fillRoundRect(bx, 4, bw, 20, 4, simMode ? C_WHITE : badgeCol);
    tft.setTextColor(simMode ? C_ORANGE : C_WHITE);
    tft.setTextSize(1);
    tft.setCursor(bx + 6, 10);
    tft.print(badge);
  }
}

void updateDynamicScreen();

// ================================================================
// 15. SCREEN HOME (EXECUTIVE STATUS DASHBOARD)
// ================================================================
void drawHome() {
  drawHeader("SOLAR TRACKER", autoMode ? "AUTO" : "MAN", autoMode ? C_EMERALD : C_ORANGE, true);

  // Card 1: PV Solar Power (Top-Left, x=3, y=32, w=154, h=80)
  tft.fillRoundRect(3, 32, 154, 80, 5, C_CARD_BG);
  tft.drawRoundRect(3, 32, 154, 80, 5, C_CARD_BORDER);
  tft.setTextColor(C_AMBER);
  tft.setTextSize(1);
  tft.setCursor(10, 39);
  tft.print("PV SOLAR");
  tft.setCursor(120, 39);
  tft.setTextColor(inaPVOK ? C_EMERALD : C_RED);
  tft.print(inaPVOK ? "OK" : "ERR");

  // Card 2: Battery Storage (Top-Right, x=163, y=32, w=154, h=80)
  tft.fillRoundRect(163, 32, 154, 80, 5, C_CARD_BG);
  tft.drawRoundRect(163, 32, 154, 80, 5, C_CARD_BORDER);
  tft.setTextColor(C_EMERALD);
  tft.setTextSize(1);
  tft.setCursor(170, 39);
  tft.print("BATTERY");
  tft.setCursor(280, 39);
  tft.setTextColor(inaBatteryOK ? C_EMERALD : C_RED);
  tft.print(inaBatteryOK ? "OK" : "ERR");

  // Card 3: Orientation (Bottom-Left, x=3, y=116, w=154, h=82)
  tft.fillRoundRect(3, 116, 154, 82, 5, C_CARD_BG);
  tft.drawRoundRect(3, 116, 154, 82, 5, C_CARD_BORDER);
  tft.setTextColor(C_CYAN);
  tft.setTextSize(1);
  tft.setCursor(10, 122);
  tft.print("ORIENTATION");

  // Card 4: System & Env (Bottom-Right, x=163, y=116, w=154, h=82)
  tft.fillRoundRect(163, 116, 154, 82, 5, C_CARD_BG);
  tft.drawRoundRect(163, 116, 154, 82, 5, C_CARD_BORDER);
  tft.setTextColor(C_YELLOW);
  tft.setTextSize(1);
  tft.setCursor(170, 122);
  tft.print("SYSTEM & ENV");

  updateDynamicScreen();
  drawPageNav();
}

// ================================================================
// 16. SCREEN MEASUREMENT (DUAL ELECTRICAL MONITOR)
// ================================================================
void drawMeasurement() {
  drawHeader("MEASUREMENT", "INA219 DUAL", C_BLUE);

  // Left Card: PV Solar (x=3, y=32, w=154, h=166)
  tft.fillRoundRect(3, 32, 154, 166, 5, C_CARD_BG);
  tft.drawRoundRect(3, 32, 154, 166, 5, C_CARD_BORDER);
  tft.setTextColor(C_AMBER);
  tft.setTextSize(1);
  tft.setCursor(10, 40);
  tft.print("PV SOLAR (0x40)");
  tft.setCursor(125, 40);
  tft.setTextColor(inaPVOK ? C_EMERALD : C_RED);
  tft.print(inaPVOK ? "OK" : "ERR");
  tft.drawFastHLine(7, 52, 146, C_DARK_GREY);

  tft.setTextSize(1);
  tft.setTextColor(C_TEXT_MUTED);
  tft.setCursor(10, 58);  tft.print("VOLTAGE");
  tft.setCursor(10, 93);  tft.print("CURRENT");
  tft.setCursor(10, 128); tft.print("POWER");
  tft.setCursor(10, 163); tft.print("ENERGY");

  // Right Card: Battery (x=163, y=32, w=154, h=166)
  tft.fillRoundRect(163, 32, 154, 166, 5, C_CARD_BG);
  tft.drawRoundRect(163, 32, 154, 166, 5, C_CARD_BORDER);
  tft.setTextColor(C_EMERALD);
  tft.setTextSize(1);
  tft.setCursor(170, 40);
  tft.print("BATTERY (0x41)");
  tft.setCursor(285, 40);
  tft.setTextColor(inaBatteryOK ? C_EMERALD : C_RED);
  tft.print(inaBatteryOK ? "OK" : "ERR");
  tft.drawFastHLine(167, 52, 146, C_DARK_GREY);

  tft.setTextSize(1);
  tft.setTextColor(C_TEXT_MUTED);
  tft.setCursor(170, 58);  tft.print("VOLTAGE");
  tft.setCursor(170, 93);  tft.print("CURRENT");
  tft.setCursor(170, 128); tft.print("POWER");
  tft.setCursor(170, 163); tft.print("SOC LEVEL");

  updateDynamicScreen();
  drawPageNav();
}

// ================================================================
// 17. SCREEN GRAPH (MULTI-METRIC REAL-TIME MONITOR)
// ================================================================
void drawGraph() {
  drawHeader("REAL-TIME GRAPH", (tftGraphMetric == METRIC_POWER) ? "POWER (W)" : ((tftGraphMetric == METRIC_VOLT) ? "VOLT (V)" : "CURR (A)"), C_CYAN);

  // Row 1: Channel selection tabs (y=32, h=22)
  drawButton(3,   32, 102, 22, "PV SOLAR", (tftGraphMode == GRAPH_PV)   ? C_AMBER   : C_CARD_BG, 1, (tftGraphMode == GRAPH_PV)   ? C_BG : C_TEXT_MUTED, (tftGraphMode == GRAPH_PV)   ? C_WHITE : C_CARD_BORDER);
  drawButton(109, 32, 102, 22, "BATTERY",  (tftGraphMode == GRAPH_BAT)  ? C_EMERALD : C_CARD_BG, 1, (tftGraphMode == GRAPH_BAT)  ? C_BG : C_TEXT_MUTED, (tftGraphMode == GRAPH_BAT)  ? C_WHITE : C_CARD_BORDER);
  drawButton(215, 32, 102, 22, "BOTH",     (tftGraphMode == GRAPH_BOTH) ? C_CYAN    : C_CARD_BG, 1, (tftGraphMode == GRAPH_BOTH) ? C_BG : C_TEXT_MUTED, (tftGraphMode == GRAPH_BOTH) ? C_WHITE : C_CARD_BORDER);

  // Row 2: Metric selection tabs (y=57, h=22)
  drawButton(3,   57, 102, 22, "W (POWER)",   (tftGraphMetric == METRIC_POWER) ? C_AMBER   : C_CARD_BG, 1, (tftGraphMetric == METRIC_POWER) ? C_BG : C_TEXT_MUTED, (tftGraphMetric == METRIC_POWER) ? C_WHITE : C_CARD_BORDER);
  drawButton(109, 57, 102, 22, "V (VOLT)",    (tftGraphMetric == METRIC_VOLT)  ? C_CYAN    : C_CARD_BG, 1, (tftGraphMetric == METRIC_VOLT)  ? C_BG : C_TEXT_MUTED, (tftGraphMetric == METRIC_VOLT)  ? C_WHITE : C_CARD_BORDER);
  drawButton(215, 57, 102, 22, "A (CURRENT)", (tftGraphMetric == METRIC_CURR)  ? C_EMERALD : C_CARD_BG, 1, (tftGraphMetric == METRIC_CURR)  ? C_BG : C_TEXT_MUTED, (tftGraphMetric == METRIC_CURR)  ? C_WHITE : C_CARD_BORDER);

  // Canvas background and border (x=34, y=82, w=283, h=96)
  tft.drawRect(34, 82, 283, 96, C_CARD_BORDER);
  tft.fillRect(35, 83, 281, 94, C_BG);

  // Grid lines
  for (int i = 1; i <= 3; i++) {
    int gy = 82 + i * 24;
    tft.drawFastHLine(35, gy, 281, C_DARK_GREY);
  }

  // Calculate scaling & labels
  float maxScale = 1.0f;
  char labelTop[8], labelMid2[8], labelMid1[8], labelBot[8];

  if (tftGraphMetric == METRIC_POWER) {
    maxScale = 30.0f;
    if (solarPower > maxScale) maxScale = solarPower;
    if (batteryPower > maxScale) maxScale = batteryPower;
    for (int i = 0; i < graphHistoryCount; i++) {
      if (histPV_P[i] > maxScale) maxScale = histPV_P[i];
      if (histBat_P[i] > maxScale) maxScale = histBat_P[i];
    }
    snprintf(labelTop,  sizeof(labelTop),  "%2.0fW", maxScale);
    snprintf(labelMid2, sizeof(labelMid2), "%2.0fW", maxScale * 0.67f);
    snprintf(labelMid1, sizeof(labelMid1), "%2.0fW", maxScale * 0.33f);
    snprintf(labelBot,  sizeof(labelBot),  " 0W");
  } else if (tftGraphMetric == METRIC_VOLT) {
    maxScale = 24.0f;
    if (solarVoltage > maxScale) maxScale = solarVoltage;
    if (batteryVoltage > maxScale) maxScale = batteryVoltage;
    for (int i = 0; i < graphHistoryCount; i++) {
      if (histPV_V[i] > maxScale) maxScale = histPV_V[i];
      if (histBat_V[i] > maxScale) maxScale = histBat_V[i];
    }
    snprintf(labelTop,  sizeof(labelTop),  "%2.0fV", maxScale);
    snprintf(labelMid2, sizeof(labelMid2), "%2.0fV", maxScale * 0.67f);
    snprintf(labelMid1, sizeof(labelMid1), "%2.0fV", maxScale * 0.33f);
    snprintf(labelBot,  sizeof(labelBot),  " 0V");
  } else { // METRIC_CURR
    maxScale = 3.0f;
    if (solarCurrent > maxScale) maxScale = solarCurrent;
    if (batteryCurrent > maxScale) maxScale = batteryCurrent;
    for (int i = 0; i < graphHistoryCount; i++) {
      if (histPV_I[i] > maxScale) maxScale = histPV_I[i];
      if (histBat_I[i] > maxScale) maxScale = histBat_I[i];
    }
    snprintf(labelTop,  sizeof(labelTop),  "%3.1f", maxScale);
    snprintf(labelMid2, sizeof(labelMid2), "%3.1f", maxScale * 0.67f);
    snprintf(labelMid1, sizeof(labelMid1), "%3.1f", maxScale * 0.33f);
    snprintf(labelBot,  sizeof(labelBot),  "0.0");
  }

  // Print Y-axis labels
  tft.fillRect(2, 82, 31, 96, C_BG);
  tft.setTextColor(C_TEXT_MUTED, C_BG);
  tft.setTextSize(1);
  tft.setCursor(4, 83);  tft.print(labelTop);
  tft.setCursor(4, 107); tft.print(labelMid2);
  tft.setCursor(4, 131); tft.print(labelMid1);
  tft.setCursor(4, 170); tft.print(labelBot);

  // Draw plot lines
  if (graphHistoryCount > 1) {
    for (int i = 1; i < graphHistoryCount; i++) {
      int x1 = 35 + (i - 1) * 279 / (GRAPH_SAMPLES - 1);
      int x2 = 35 + i * 279 / (GRAPH_SAMPLES - 1);

      float valPV1 = (tftGraphMetric == METRIC_POWER) ? histPV_P[i-1] : ((tftGraphMetric == METRIC_VOLT) ? histPV_V[i-1] : histPV_I[i-1]);
      float valPV2 = (tftGraphMetric == METRIC_POWER) ? histPV_P[i]   : ((tftGraphMetric == METRIC_VOLT) ? histPV_V[i]   : histPV_I[i]);

      float valBat1 = (tftGraphMetric == METRIC_POWER) ? histBat_P[i-1] : ((tftGraphMetric == METRIC_VOLT) ? histBat_V[i-1] : histBat_I[i-1]);
      float valBat2 = (tftGraphMetric == METRIC_POWER) ? histBat_P[i]   : ((tftGraphMetric == METRIC_VOLT) ? histBat_V[i]   : histBat_I[i]);

      if (tftGraphMode == GRAPH_PV || tftGraphMode == GRAPH_BOTH) {
        int y1 = 176 - (int)constrain((valPV1 / maxScale) * 92.0f, 0.0f, 92.0f);
        int y2 = 176 - (int)constrain((valPV2 / maxScale) * 92.0f, 0.0f, 92.0f);
        tft.drawLine(x1, y1, x2, y2, C_AMBER);
      }

      if (tftGraphMode == GRAPH_BAT || tftGraphMode == GRAPH_BOTH) {
        int y1 = 176 - (int)constrain((valBat1 / maxScale) * 92.0f, 0.0f, 92.0f);
        int y2 = 176 - (int)constrain((valBat2 / maxScale) * 92.0f, 0.0f, 92.0f);
        tft.drawLine(x1, y1, x2, y2, C_EMERALD);
      }
    }
  }

  // Footer real-time readings
  tft.fillRect(34, 182, 283, 16, C_BG);
  tft.setTextSize(1);
  tft.setCursor(34, 184);
  tft.setTextColor(C_AMBER, C_BG);
  if (tftGraphMetric == METRIC_POWER) tft.printf("PV: %4.1f W", solarPower);
  else if (tftGraphMetric == METRIC_VOLT) tft.printf("PV: %4.1f V", solarVoltage);
  else tft.printf("PV: %4.2f A", solarCurrent);

  tft.setCursor(140, 184);
  tft.setTextColor(C_EMERALD, C_BG);
  if (tftGraphMetric == METRIC_POWER) tft.printf("BAT: %4.1f W", batteryPower);
  else if (tftGraphMetric == METRIC_VOLT) tft.printf("BAT: %4.1f V", batteryVoltage);
  else tft.printf("BAT: %4.2f A", batteryCurrent);

  tft.setCursor(252, 184);
  tft.setTextColor(C_CYAN, C_BG);
  tft.print((tftGraphMode == GRAPH_PV) ? "[PV]" : (tftGraphMode == GRAPH_BAT ? "[BAT]" : "[ALL]"));

  drawPageNav();
}

// ================================================================
// 18. SCREEN TRACKING (MOTOR CONTROL & OPTICAL QUADRANT)
// ================================================================
void drawTracking() {
  drawHeader("ORIENTATION", driversEnabled ? "DRV ACTIVE" : "DRV SLEEP", driversEnabled ? C_AMBER : C_EMERALD);

  // Top Section: Motor cards (y=32 to 78, h=46)
  // M1 (Azimuth / Axis X)
  tft.fillRoundRect(3, 32, 154, 46, 5, C_CARD_BG);
  tft.drawRoundRect(3, 32, 154, 46, 5, C_CARD_BORDER);
  tft.setTextColor(C_CYAN);
  tft.setTextSize(1);
  tft.setCursor(10, 37);
  tft.print("M1: TRUC X (TR/PHAI)");

  // M2 (Elevation / Axis Y)
  tft.fillRoundRect(163, 32, 154, 46, 5, C_CARD_BG);
  tft.drawRoundRect(163, 32, 154, 46, 5, C_CARD_BORDER);
  tft.setTextColor(C_CYAN);
  tft.setTextSize(1);
  tft.setCursor(170, 37);
  tft.print("M2: TRUC Y (TR/PHAI)");

  // Middle Section: LDR Quadrant & Status (y=82 to 138, h=56)
  // Left: LDR Quadrant
  tft.fillRoundRect(3, 82, 154, 56, 5, C_CARD_BG);
  tft.drawRoundRect(3, 82, 154, 56, 5, C_CARD_BORDER);
  tft.setTextColor(C_YELLOW);
  tft.setTextSize(1);
  tft.setCursor(10, 87);
  tft.print("LDR OPTICAL SENSORS");

  // Right: Tracking Status & Speed
  tft.fillRoundRect(163, 82, 154, 56, 5, C_CARD_BG);
  tft.drawRoundRect(163, 82, 154, 56, 5, C_CARD_BORDER);
  tft.setTextColor(C_AMBER);
  tft.setTextSize(1);
  tft.setCursor(170, 87);
  tft.print("TRACKING & SPEED");

  // Bottom Section: Ergonomic Control Pad (y=142 to 196, h=54)
  drawButton(3,   142, 60, 54, autoMode ? "AUTO" : "MAN", autoMode ? C_EMERALD : C_ORANGE, 1, C_WHITE, autoMode ? C_EMERALD : C_ORANGE);
  drawButton(67,  142, 48, 54, "X <", C_HEADER_BG, 1, C_WHITE, C_CARD_BORDER);
  drawButton(119, 142, 48, 54, "X >", C_HEADER_BG, 1, C_WHITE, C_CARD_BORDER);
  drawButton(171, 142, 48, 54, "Y <", C_CARD_BG,   1, C_CYAN,  C_CARD_BORDER);
  drawButton(223, 142, 48, 54, "Y >", C_CARD_BG,   1, C_CYAN,  C_CARD_BORDER);
  drawButton(275, 142, 42, 54, getSpeedShortText(), C_AMBER, 1, C_BG, C_WHITE);

  updateDynamicScreen();
  drawPageNav();
}

// ================================================================
// 19. SCREEN SETTING (SYSTEM DIAGNOSTICS & CALIBRATION)
// ================================================================
// ================================================================
// QUẠT: ép theo chế độ thủ công (BẬT/TẮT); chế độ TỰ ĐỘNG do khối đọc DHT11 trong loop() điều khiển
// ================================================================
void fanApply() {
  bool want;
  if (isEmergencyStop) want = false;
  else if (fanMode == 1) want = true;
  else if (fanMode == 2) want = false;
  else return;
  if (want != fanRelayState) {
    fanRelayState = want;
    digitalWrite(PIN_RELAY_FAN, want ? RELAY_FAN_ON : RELAY_FAN_OFF);
    screenNeedsRedraw = true;
  }
}

// Bố cục trang SET (y 30..196): [HARDWARE | QUẠT TẢN NHIỆT] / 3 nút chế độ quạt / 3 nút thao tác
const int SET_FAN_BTN_Y = 86, SET_FAN_BTN_H = 18, SET_FAN_MINUS_X = 167, SET_FAN_PLUS_X = 243, SET_FAN_BTN_W = 70;
const int SET_MODE_Y = 112, SET_MODE_H = 34, SET_ACT_Y = 152, SET_ACT_H = 42;

void drawSystemValues() {   // phần giá trị thay đổi (cũng được updateDynamicScreen vẽ lại, nền thẻ CARD_BG)
  char buf[36];
  tft.setTextSize(1);
  tft.setTextColor(C_WHITE, C_CARD_BG);
  tft.setCursor(10, 52);
  if (dhtOK) snprintf(buf, sizeof(buf), "DHT: %4.1fC | %4.1f%%   ", dhtTemperature, dhtHumidity);
  else snprintf(buf, sizeof(buf), "DHT: NOT FOUND       ");
  tft.print(buf);
  tft.setCursor(10, 66);
  snprintf(buf, sizeof(buf), "INA: PV=%s BAT=%s  ", inaPVOK ? "OK" : "ERR", inaBatteryOK ? "OK" : "ERR");
  tft.print(buf);
  tft.setCursor(10, 80);
  tft.setTextColor(isNightMode ? C_CYAN : C_TEXT_MUTED, C_CARD_BG);
  tft.print(isNightMode ? "NIGHT: DANG BAT   " : "NIGHT: BAN NGAY   ");
  tft.setCursor(10, 94);
  tft.setTextColor(m2HomeState == HM_FAIL || !pcfOK ? C_RED : (m2Homed ? C_EMERALD : C_AMBER), C_CARD_BG);
  snprintf(buf, sizeof(buf), "GOC M2: %-7s CT%c%c ", !pcfOK ? "NO PCF" : (m2Homing ? "DANG DO" : (m2Homed ? "OK" : (m2HomeState == HM_FAIL ? "LOI" : "CHUA"))),
           ct1Hit ? '1' : '-', ct2Hit ? '2' : '-');
  tft.print(buf);
  // thẻ quạt
  tft.setCursor(170, 52);
  tft.setTextColor(fanRelayState ? C_EMERALD : C_TEXT_MUTED, C_CARD_BG);
  tft.print(fanRelayState ? "QUAT: DANG CHAY  " : "QUAT: DANG TAT   ");
  tft.setCursor(170, 64);
  tft.setTextColor(C_AMBER, C_CARD_BG);
  tft.print(fanMode == 0 ? "CHE DO: TU DONG    " : (fanMode == 1 ? "CHE DO: BAT TAY    " : "CHE DO: TAT TAY    "));
  tft.setCursor(170, 75);
  tft.setTextColor(C_WHITE, C_CARD_BG);
  snprintf(buf, sizeof(buf), "NGUONG >= %4.1fC ", fanTempThreshold);
  tft.print(buf);
}

void drawSystem() {
  drawHeader("SYSTEM", "ESP32", C_BLUE);

  // Thẻ trái: phần cứng
  tft.fillRoundRect(3, 32, 154, 76, 5, C_CARD_BG);
  tft.drawRoundRect(3, 32, 154, 76, 5, C_CARD_BORDER);
  tft.setTextColor(C_CYAN); tft.setTextSize(1);
  tft.setCursor(10, 38); tft.print("HARDWARE");
  // Thẻ phải: quạt tản nhiệt (+ nút chỉnh ngưỡng)
  tft.fillRoundRect(163, 32, 154, 76, 5, C_CARD_BG);
  tft.drawRoundRect(163, 32, 154, 76, 5, C_CARD_BORDER);
  tft.setTextColor(C_YELLOW);
  tft.setCursor(170, 38); tft.print("QUAT TAN NHIET");
  drawSystemValues();
  drawButton(SET_FAN_MINUS_X, SET_FAN_BTN_Y, SET_FAN_BTN_W, SET_FAN_BTN_H, "NGUONG -", C_ORANGE,  1, C_WHITE, C_WHITE);
  drawButton(SET_FAN_PLUS_X,  SET_FAN_BTN_Y, SET_FAN_BTN_W, SET_FAN_BTN_H, "NGUONG +", C_EMERALD, 1, C_BG,    C_WHITE);

  // Hàng 2: bật/tắt quạt chủ động (nút đang chọn tô đặc)
  drawButton(3,   SET_MODE_Y, 102, SET_MODE_H, "QUAT: TU DONG", fanMode == 0 ? C_EMERALD : C_CARD_BG, 1, fanMode == 0 ? C_BG : C_TEXT_MUTED, fanMode == 0 ? C_WHITE : C_CARD_BORDER);
  drawButton(109, SET_MODE_Y, 102, SET_MODE_H, "QUAT: BAT",    fanMode == 1 ? C_ORANGE  : C_CARD_BG, 1, fanMode == 1 ? C_BG : C_TEXT_MUTED, fanMode == 1 ? C_WHITE : C_CARD_BORDER);
  drawButton(215, SET_MODE_Y, 102, SET_MODE_H, "QUAT: TAT",    fanMode == 2 ? C_RED     : C_CARD_BG, 1, fanMode == 2 ? C_BG : C_TEXT_MUTED, fanMode == 2 ? C_WHITE : C_CARD_BORDER);

  // Hàng 3: thao tác hệ thống (hiệu chuẩn LDR chi tiết chỉ xem trên web)
  drawButton(3,   SET_ACT_Y, 50, SET_ACT_H, "HOME 90", C_BLUE,  1, C_WHITE, C_WHITE);
  drawButton(55,  SET_ACT_Y, 50, SET_ACT_H, m2Homing ? "DANG DO" : "DO GOC", m2Homing ? C_ORANGE : C_EMERALD, 1, m2Homing ? C_WHITE : C_BG, C_WHITE);
  drawButton(109, SET_ACT_Y, 102, SET_ACT_H, nightMode == 1 ? "NIGHT: BAT" : (nightMode == 2 ? "NIGHT: TAT" : "NIGHT: TU DONG"), nightMode == 1 ? C_BLUE : (nightMode == 2 ? C_RED : C_CARD_BG), 1, nightMode ? C_WHITE : C_TEXT_MUTED, nightMode ? C_WHITE : C_CARD_BORDER);
  drawButton(215, SET_ACT_Y, 102, SET_ACT_H, "QR CLOUD",    C_CYAN,  1, C_BG,    C_WHITE);

  drawPageNav();
}

// ================================================================
// MAN HINH QR TOAN MAN HINH: ma QR tro toi link web Cloud (netCfg.dashUrl)
// ================================================================
const char* qrCloudUrl();   // dinh nghia sau khi include cloud_link.h
const int QR_BACK_X = 244, QR_BACK_Y = 190, QR_BACK_W = 70, QR_BACK_H = 44;
void drawQrScreen() {
  tft.fillScreen(0xFFFF);                              // nen trang toan man hinh (de may quet doc tot)
  const char* url = qrCloudUrl();
  bool ok = false;
  if (url[0]) {
    QRCode qr;
    // Thu vien khong tu kiem tra dung luong -> tu chon phien ban nho nhat du chua (ECC_LOW, che do byte)
    static const uint16_t QR_CAP[13] = {0, 17, 32, 53, 78, 106, 134, 154, 192, 230, 271, 321, 367};
    size_t ulen = strlen(url);
    for (uint8_t ver = 1; ver <= 12 && !ok; ver++) {
      if (ulen > QR_CAP[ver]) continue;
      uint8_t* buf = (uint8_t*)malloc(qrcode_getBufferSize(ver));
      if (!buf) break;
      if (qrcode_initText(&qr, buf, ver, ECC_LOW, url) == 0) {
        int scale = 240 / (qr.size + 6);               // chua vien trang ~3 module moi ben
        if (scale < 2) scale = 2;
        int px = qr.size * scale;
        int ox = (240 - px) / 2, oy = (240 - px) / 2;
        for (int y = 0; y < qr.size; y++)
          for (int x = 0; x < qr.size; x++)
            if (qrcode_getModule(&qr, x, y)) tft.fillRect(ox + x * scale, oy + y * scale, scale, scale, 0x0000);
        ok = true;
      }
      free(buf);
    }
  }
  if (!ok) {
    tft.setTextColor(0x0000); tft.setTextSize(2);
    tft.setCursor(20, 100); tft.print(url[0] ? "LINK QUA DAI" : "CHUA CO LINK CLOUD");
  }
  tft.drawFastVLine(240, 0, 240, 0x7BEF);
  tft.setTextColor(0x0000); tft.setTextSize(1);
  tft.setCursor(250, 20);  tft.print("QUET MA");
  tft.setCursor(250, 34);  tft.print("MO WEB");
  tft.setCursor(250, 48);  tft.print("CLOUD");
  drawButton(QR_BACK_X, QR_BACK_Y, QR_BACK_W, QR_BACK_H, "< BACK", C_BLUE, 2, C_WHITE, C_BG);
}

// ================================================================
// 20. VẼ TRANG HIỆN TẠI
// ================================================================
void drawCurrentScreen() {
  tft.fillScreen(C_BG);

  switch (currentScreen) {
    case SCREEN_HOME:     drawHome(); break;
    case SCREEN_MEASURE:  drawMeasurement(); break;
    case SCREEN_GRAPH:    drawGraph(); break;
    case SCREEN_TRACKING: drawTracking(); break;
    case SCREEN_SETTING:  drawSystem(); break;
    case SCREEN_QR:       drawQrScreen(); break;
  }

  previousScreen = currentScreen;
  screenNeedsRedraw = false;
}

// ================================================================
// 21. CẬP NHẬT DỮ LIỆU ĐỘNG TRÊN TFT (CHỐNG NHÁY MÀN HÌNH)
// ================================================================
void updateDynamicScreen() {
  if (currentScreen == SCREEN_QR) return;
  if (simMode) drawSimLinkDot();
  if (currentScreen == SCREEN_HOME) {
    char buf[32];

    // Card 1: PV Solar Power
    tft.setTextSize(2);
    tft.setCursor(10, 52);
    tft.setTextColor(C_WHITE, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%5.1f W", solarPower);
    tft.print(buf);

    tft.setTextSize(1);
    tft.setCursor(10, 72);
    tft.setTextColor(C_TEXT_MUTED, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%4.1fV %4.2fA  ", solarVoltage, solarCurrent);
    tft.print(buf);

    tft.setCursor(10, 86);
    tft.setTextColor(C_EMERALD, C_CARD_BG);
    snprintf(buf, sizeof(buf), "Engy: %5.1f Wh  ", solarEnergyWh);
    tft.print(buf);

    // Card 2: Battery Storage
    int soc = calculateBatterySOC(batteryVoltage);
    tft.setTextSize(2);
    tft.setCursor(170, 52);
    tft.setTextColor(soc > 50 ? C_EMERALD : (soc > 20 ? C_AMBER : C_RED), C_CARD_BG);
    snprintf(buf, sizeof(buf), "%3d%% SOC", soc);
    tft.print(buf);

    tft.setTextSize(1);
    tft.setCursor(170, 72);
    tft.setTextColor(C_TEXT_MUTED, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%4.1fV %4.1fW  ", batteryVoltage, batteryPower);
    tft.print(buf);

    // Battery bar
    int barW = map(soc, 0, 100, 0, 138);
    barW = constrain(barW, 0, 138);
    uint16_t barCol = (soc > 50) ? C_EMERALD : ((soc > 20) ? C_AMBER : C_RED);
    if (barW > 0) tft.fillRect(171, 88, barW, 6, barCol);
    if (138 - barW > 0) tft.fillRect(171 + barW, 88, 138 - barW, 6, C_CARD_BG);

    // Card 3: Orientation
    tft.setTextSize(1);
    tft.setTextColor(C_WHITE, C_CARD_BG);
    tft.setCursor(10, 136);
    snprintf(buf, sizeof(buf), "M1 (Truc X): %5.1f* ", motor1Angle);
    tft.print(buf);

    tft.setCursor(10, 150);
    snprintf(buf, sizeof(buf), "M2 (Truc Y): %5.1f* ", motor2Angle);
    tft.print(buf);

    tft.setCursor(10, 164);
    tft.setTextColor(C_TEXT_MUTED, C_CARD_BG);
    tft.print("DRV: ");
    tft.setTextColor(driversEnabled ? C_AMBER : C_EMERALD, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%-11s", driversEnabled ? "ACTIVE     " : "SLEEP (COOL)");
    tft.print(buf);

    tft.setCursor(10, 178);
    tft.setTextColor(C_TEXT_MUTED, C_CARD_BG);
    tft.print("STATUS: ");
    if (ldrSat) {                                       // cảm biến ánh sáng chạm trần ADC: cảnh báo đỏ thay trạng thái
      tft.setTextColor(C_RED, C_CARD_BG);
      snprintf(buf, sizeof(buf), "%-9s", "LDR SAT!");
    } else {
      tft.setTextColor(C_CYAN, C_CARD_BG);
      snprintf(buf, sizeof(buf), "%-9s", trackingStatus.c_str());
    }
    tft.print(buf);

    // Card 4: System & Env
    tft.setTextColor(C_WHITE, C_CARD_BG);
    tft.setCursor(170, 136);
    if (dhtOK) snprintf(buf, sizeof(buf), "DHT: %4.1fC | %4.1f%% ", dhtTemperature, dhtHumidity);
    else snprintf(buf, sizeof(buf), "DHT: --.-C | --.-%% ");
    tft.print(buf);

    tft.setCursor(170, 150);
    tft.setTextColor(C_TEXT_MUTED, C_CARD_BG);
    snprintf(buf, sizeof(buf), "SPEED: %-11s", getSpeedShortText());
    tft.print(buf);

    tft.setCursor(170, 164);
    snprintf(buf, sizeof(buf), "BAT E: %5.1f Wh  ", batteryEnergyWh);
    tft.print(buf);

    tft.setCursor(170, 178);
    tft.setTextColor(C_CYAN, C_CARD_BG);
    tft.print("IP: 192.168.4.1   ");
  }
  else if (currentScreen == SCREEN_MEASURE) {
    char buf[16];
    tft.setTextSize(2);

    // PV Voltage
    tft.setCursor(10, 70);
    tft.setTextColor(C_WHITE, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%5.2f V", solarVoltage);
    tft.print(buf);

    // PV Current
    tft.setCursor(10, 105);
    tft.setTextColor(C_CYAN, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%5.2f A", solarCurrent);
    tft.print(buf);

    // PV Power
    tft.setCursor(10, 140);
    tft.setTextColor(C_AMBER, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%5.2f W", solarPower);
    tft.print(buf);

    // PV Energy (Wh)
    tft.setTextSize(1);
    tft.setCursor(10, 175);
    tft.setTextColor(C_EMERALD, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%6.2f Wh", solarEnergyWh);
    tft.print(buf);

    // Battery Voltage
    tft.setTextSize(2);
    tft.setCursor(170, 70);
    tft.setTextColor(C_WHITE, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%5.2f V", batteryVoltage);
    tft.print(buf);

    // Battery Current
    tft.setCursor(170, 105);
    tft.setTextColor(C_CYAN, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%5.2f A", batteryCurrent);
    tft.print(buf);

    // Battery Power
    tft.setCursor(170, 140);
    tft.setTextColor(C_EMERALD, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%5.2f W", batteryPower);
    tft.print(buf);

    // Battery SOC & Bar
    int soc = calculateBatterySOC(batteryVoltage);
    tft.setTextSize(1);
    tft.setCursor(170, 175);
    tft.setTextColor(soc > 50 ? C_EMERALD : (soc > 20 ? C_AMBER : C_RED), C_CARD_BG);
    snprintf(buf, sizeof(buf), "%3d%%", soc);
    tft.print(buf);

    int barW = map(soc, 0, 100, 0, 96);
    barW = constrain(barW, 0, 96);
    uint16_t barCol = (soc > 50) ? C_EMERALD : ((soc > 20) ? C_AMBER : C_RED);
    if (barW > 0) tft.fillRect(212, 175, barW, 8, barCol);
    if (96 - barW > 0) tft.fillRect(212 + barW, 175, 96 - barW, 8, C_CARD_BG);
  }
  else if (currentScreen == SCREEN_TRACKING) {
    char buf[32];
    tft.setTextSize(2);

    // Motor 1 Angle
    tft.setCursor(10, 50);
    tft.setTextColor(C_WHITE, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%5.1f*", motor1Angle);
    tft.print(buf);

    tft.setTextSize(1);
    tft.setCursor(95, 54);
    if (!driversEnabled && m1State == STOPPED) tft.setTextColor(C_EMERALD, C_CARD_BG);
    else tft.setTextColor(C_CYAN, C_CARD_BG);
    snprintf(buf, sizeof(buf), "[%-5s]", motorStateText(m1State).c_str());
    tft.print(buf);

    // Motor 2 Angle
    tft.setTextSize(2);
    tft.setCursor(170, 50);
    tft.setTextColor(C_WHITE, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%5.1f*", motor2Angle);
    tft.print(buf);

    tft.setTextSize(1);
    tft.setCursor(255, 54);
    if (!driversEnabled && m2State == STOPPED) tft.setTextColor(C_EMERALD, C_CARD_BG);
    else tft.setTextColor(C_CYAN, C_CARD_BG);
    snprintf(buf, sizeof(buf), "[%-5s]", motorStateText(m2State).c_str());
    tft.print(buf);

    // LDR Quadrant
    tft.setTextSize(1);
    const char* ldrName[4] = {"TL:", " TR:", "BL:", " BR:"};
    const int ldrVal[4] = {ldrTL, ldrTR, ldrBL, ldrBR};
    for (int row = 0; row < 2; row++) {
      tft.setCursor(10, 100 + row * 12);
      for (int c = 0; c < 2; c++) {
        int i = row * 2 + c;
        bool sat = ldrRawIn[i] >= 4000;                  // chạm trần ADC: màu ĐỎ + dấu !
        tft.setTextColor(C_WHITE, C_CARD_BG);
        tft.print(ldrName[i]);
        tft.setTextColor(sat ? C_RED : C_WHITE, C_CARD_BG);
        snprintf(buf, sizeof(buf), "%-4d%c", ldrVal[i], sat ? '!' : ' ');
        tft.print(buf);
      }
    }

    // Tracking Status & Driver
    tft.setCursor(170, 100);
    tft.setTextColor(C_TEXT_MUTED, C_CARD_BG);
    tft.print("STAT: ");
    tft.setTextColor(C_CYAN, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%-9s", trackingStatus.c_str());
    tft.print(buf);

    tft.setCursor(170, 112);
    tft.setTextColor(C_TEXT_MUTED, C_CARD_BG);
    tft.print("DRV : ");
    tft.setTextColor(driversEnabled ? C_AMBER : C_EMERALD, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%-10s", driversEnabled ? "ACTIVE    " : "SLEEP COOL");
    tft.print(buf);

    tft.setCursor(170, 124);
    tft.setTextColor(C_TEXT_MUTED, C_CARD_BG);
    tft.print("SPD : ");
    tft.setTextColor(C_YELLOW, C_CARD_BG);
    snprintf(buf, sizeof(buf), "%-10s", getSpeedText());
    tft.print(buf);
  }
  else if (currentScreen == SCREEN_GRAPH) {
    // Dynamic updates for footer readouts
    tft.setTextSize(1);
    tft.setCursor(34, 184);
    tft.setTextColor(C_AMBER, C_BG);
    if (tftGraphMetric == METRIC_POWER) tft.printf("PV: %4.1f W ", solarPower);
    else if (tftGraphMetric == METRIC_VOLT) tft.printf("PV: %4.1f V ", solarVoltage);
    else tft.printf("PV: %4.2f A ", solarCurrent);

    tft.setCursor(140, 184);
    tft.setTextColor(C_EMERALD, C_BG);
    if (tftGraphMetric == METRIC_POWER) tft.printf("BAT: %4.1f W ", batteryPower);
    else if (tftGraphMetric == METRIC_VOLT) tft.printf("BAT: %4.1f V ", batteryVoltage);
    else tft.printf("BAT: %4.2f A ", batteryCurrent);
  }
  else if (currentScreen == SCREEN_SETTING) {
    drawSystemValues();
  }
}

// ================================================================
// 22. XỬ LÝ CẢM ỨNG TFT TOUCH
// ================================================================
int16_t touchRaw[5] = {0, 0, 0, 0, 0};   // lần đọc gần nhất: x, y, z, x2, y2
uint32_t touchStuckCount = 0;
uint32_t touchLogCount = 0, touchRejectCount = 0;   // chẩn đoán cảm ứng (đưa vào /api/data)
bool readTouch(int &x, int &y) {
  if (!touch.touched()) return false;

  // Đọc 3 lần cách nhau 4 ms (thư viện trả lại kết quả cũ nếu đọc lại trong < 3 ms).
  // Dây T_DO/T_CLK tiếp xúc kém làm hỏng bit SPI: 1 lần đọc rơi giữa màn hình (z ~1024) -> trang HOME tự nhảy sang thẻ khác.
  // Chỉ nhận khi cả 3 lần cùng đang chạm và gần nhau; còn lại bỏ.
  TS_Point s3[3];
  bool allDown = true;
  for (int i = 0; i < 3; i++) {
    if (i) delay(4);
    if (!touch.touched()) { allDown = false; break; }
    s3[i] = touch.getPoint();
  }
  if (!allDown) return false;
  TS_Point p = s3[0];
  int spreadX = max(max(s3[0].x, s3[1].x), s3[2].x) - min(min(s3[0].x, s3[1].x), s3[2].x);
  int spreadY = max(max(s3[0].y, s3[1].y), s3[2].y) - min(min(s3[0].y, s3[1].y), s3[2].y);
  bool stuck = p.x <= 20 || p.x >= 4075 || p.y <= 20 || p.y >= 4075;   // hở/chập dây: 0 hoặc 4095 cố định
  bool jumpy = spreadX > 150 || spreadY > 150;
  touchRaw[0] = p.x; touchRaw[1] = p.y; touchRaw[2] = p.z; touchRaw[3] = spreadX; touchRaw[4] = spreadY;
  if (stuck) touchStuckCount++;
  if (jumpy) touchRejectCount++;
  static unsigned long lastTouchLog = 0;
  if (millis() - lastTouchLog >= 300) {
    lastTouchLog = millis();
    touchLogCount++;
    Serial.printf("[TOUCH] x=%d/%d/%d y=%d/%d/%d z=%d%s\n", s3[0].x, s3[1].x, s3[2].x, s3[0].y, s3[1].y, s3[2].y, p.z,
                  stuck ? "  -> BO (KET 0/4095: KIEM TRA DAY T_DO/T_CLK/T_CS)" : (jumpy ? "  -> BO (3 LAN DOC LECH: NHIEU DAY)" : ""));
  }
  if (stuck || jumpy) return false;
  p.x = (s3[0].x + s3[1].x + s3[2].x) / 3;
  p.y = (s3[0].y + s3[1].y + s3[2].y) / 3;

  int rawX = map(p.x, TOUCH_X_MIN, TOUCH_X_MAX, 0, SCREEN_W - 1);
  int rawY = map(p.y, TOUCH_Y_MIN, TOUCH_Y_MAX, 0, SCREEN_H - 1);

  x = SCREEN_W - 1 - rawX;
  y = SCREEN_H - 1 - rawY;

  x = constrain(x, 0, SCREEN_W - 1);
  y = constrain(y, 0, SCREEN_H - 1);

  return true;
}

bool touchInside(int x, int y, int bx, int by, int bw, int bh) {
  return x >= bx && x <= bx + bw &&
         y >= by && y <= by + bh;
}

bool touchWaitRelease = false;   // chuyển trang bằng chạm -> bỏ các lần đọc tiếp theo đến khi nhả tay
void goToScreen(ScreenPage page) {
  touchWaitRelease = true;
  if (page == currentScreen) return;
  previousScreen = currentScreen;
  currentScreen = page;
  screenNeedsRedraw = true;
}

void goBackScreen() {
  ScreenPage temp = currentScreen;
  currentScreen = previousScreen;
  previousScreen = temp;
  screenNeedsRedraw = true;
}

// ---- HYBRID LOCAL + CLOUD (module bổ sung) ----
#include "cloud_link.h"
#include "web_ui.h"
const char* qrCloudUrl() { return netCfg.dashUrl; }

// ================================================================
// THỜI TIẾT (Open-Meteo, không cần API key): nhiệt độ/độ ẩm ngoài trời + giờ mặt trời mọc/lặn. Cần Wi-Fi Router + Internet.
// ================================================================
static int parseHHMM(const char* iso) {              // "2026-11-17T17:32" -> phút trong ngày
  if (!iso || strlen(iso) < 16) return -1;
  int h = atoi(iso + 11), m = atoi(iso + 14);
  return (h >= 0 && h < 24 && m >= 0 && m < 60) ? h * 60 + m : -1;
}

static bool wxFetch() {
  WiFiClientSecure cli;
  cli.setInsecure();
  HTTPClient http;
  char url[280];
  snprintf(url, sizeof(url),
           "https://api.open-meteo.com/v1/forecast?latitude=%.4f&longitude=%.4f"
           "&current=temperature_2m,relative_humidity_2m&daily=sunrise,sunset&timezone=Asia%%2FBangkok&forecast_days=1",
           locLat, locLon);
  http.setTimeout(8000);
  if (!http.begin(cli, url)) { strlcpy(wxMsg, "LOI KET NOI", sizeof(wxMsg)); return false; }
  int code = http.GET();
  if (code != 200) { snprintf(wxMsg, sizeof(wxMsg), "HTTP %d", code); http.end(); return false; }
  String body = http.getString();
  http.end();
  JsonDocument d;
  if (deserializeJson(d, body)) { strlcpy(wxMsg, "LOI JSON", sizeof(wxMsg)); return false; }
  float t = d["current"]["temperature_2m"] | NAN;
  float h = d["current"]["relative_humidity_2m"] | NAN;
  int sr = parseHHMM(d["daily"]["sunrise"][0] | "");
  int ss = parseHHMM(d["daily"]["sunset"][0] | "");
  if (isnan(t) || isnan(h) || sr < 0 || ss < 0) { strlcpy(wxMsg, "DU LIEU THIEU", sizeof(wxMsg)); return false; }
  outTemp = t; outHumi = h; sunriseMin = sr; sunsetMin = ss;
  wxOK = true; wxLastOkMs = millis(); strlcpy(wxMsg, "OK", sizeof(wxMsg));
  Serial.printf("[WX] Ngoai troi %.1fC %.0f%% | mat troi moc %02d:%02d lan %02d:%02d\n", t, h, sr / 60, sr % 60, ss / 60, ss % 60);
  return true;
}

static void weatherTask(void*) {
  vTaskDelay(pdMS_TO_TICKS(20000));
  for (;;) {
    bool conn = (WiFi.status() == WL_CONNECTED) && (WiFi.getMode() & WIFI_MODE_STA);
    unsigned long waitMs = 30000;
    if (!conn) strlcpy(wxMsg, "CHUA NOI INTERNET", sizeof(wxMsg));
    else if (time(nullptr) < 1700000000) strlcpy(wxMsg, "CHO GIO NTP", sizeof(wxMsg));
    else waitMs = wxFetch() ? 15UL * 60UL * 1000UL : 60000UL;   // Open-Meteo cập nhật dữ liệu "current" mỗi 15 phút
    wxForce = false;
    for (unsigned long w = 0; w < waitMs && !wxForce; w += 1000) vTaskDelay(pdMS_TO_TICKS(1000));
  }
}

// Màn hình TFT ngủ / thức (đèn nền GPIO 27)
void tftWake() {
  tftAsleep = false;
  lastActivityMs = millis();
  digitalWrite(TFT_BL, HIGH);
  screenNeedsRedraw = true;
}
static const char* hhmm(int m, char* b) { if (m < 0) strcpy(b, "--:--"); else sprintf(b, "%02d:%02d", m / 60, m % 60); return b; }

static unsigned long simHoldStart = 0;   // thời điểm bắt đầu nhấn giữ nút SIM (0 = không nhấn)

void handleTFTTouch() {
  int x, y;
  bool isTouched = readTouch(x, y);
  if (isTouched) {
    lastActivityMs = millis();
    if (tftAsleep) { tftWake(); tftWakeSwallow = true; return; }   // chạm đầu tiên chỉ để đánh thức, không bấm nhầm nút
    if (tftWakeSwallow) return;                                      // chờ nhả tay
    if (touchWaitRelease) return;                                    // vừa chuyển trang: chờ nhả tay
  } else {
    tftWakeSwallow = false;
    touchWaitRelease = false;
  }

  if (!isTouched) {
    if (simHoldStart) {                    // thả tay giữa chừng: xoá thanh tiến trình
      simHoldStart = 0;
      screenNeedsRedraw = true;
    }
    // Khi thả ngón tay khỏi màn hình:
    if (currentHoldTarget != HOLD_NONE) {
      if (isHoldingFast) {
        if (currentHoldTarget == HOLD_M1_LEFT || currentHoldTarget == HOLD_M1_RIGHT) stopMotor1();
        if (currentHoldTarget == HOLD_M2_LEFT || currentHoldTarget == HOLD_M2_RIGHT) stopMotor2();
      }
      currentHoldTarget = HOLD_NONE;
      isHoldingFast = false;
      touchStartTime = 0;
    }
    return;
  }
  // Đang nhấn giữ một nút hướng:
  if (currentHoldTarget != HOLD_NONE) {
    markLocalControl(); // đang giữ nút motor trên TFT -> LOCAL giữ quyền điều khiển
    if (!isHoldingFast && (millis() - touchStartTime >= 350)) {
      isHoldingFast = true;
      if (currentHoldTarget == HOLD_M1_LEFT) startManualHoldM1(false);
      else if (currentHoldTarget == HOLD_M1_RIGHT) startManualHoldM1(true);
      else if (currentHoldTarget == HOLD_M2_LEFT) startManualHoldM2(false);
      else if (currentHoldTarget == HOLD_M2_RIGHT) startManualHoldM2(true);
      screenNeedsRedraw = true;
    }
    return;
  }

  // Chạm mới trên màn hình:
  if (millis() - lastTouch < TOUCH_DEBOUNCE_MS) return;
  lastTouch = millis();
  touchStartTime = millis();
  isHoldingFast = false;

  // ================ QR TOÀN MÀN HÌNH: chỉ có nút BACK ================
  if (currentScreen == SCREEN_QR) {
    if (touchInside(x, y, QR_BACK_X - 4, QR_BACK_Y - 4, QR_BACK_W + 8, QR_BACK_H + 8)) goToScreen(SCREEN_SETTING);
    return;
  }

  // ================ 0. HAI NÚT CHẾ ĐỘ Ở THANH TIÊU ĐỀ TRANG HOME (y < 28) ================
  if (y < 28) {
    if (currentScreen == SCREEN_HOME && !isEmergencyStop) {
      if (x >= REAL_BTN_X && x < REAL_BTN_X + REAL_BTN_W) {          // chạm REAL = thoát mô phỏng ngay
        if (simMode) simExit("TFT");
      } else if (x >= SIM_BTN_X && x < SIM_BTN_X + SIM_BTN_W && !simMode) {   // giữ 1 s vào SIM
        if (!simHoldStart) simHoldStart = millis() | 1;
        unsigned long held = millis() - simHoldStart;
        int w = (int)(min(held, 1000UL) * (SIM_BTN_W - 8) / 1000UL);
        tft.fillRect(SIM_BTN_X + 4, MODE_BTN_Y + MODE_BTN_H - 5, SIM_BTN_W - 8, 3, C_CARD_BORDER);
        tft.fillRect(SIM_BTN_X + 4, MODE_BTN_Y + MODE_BTN_H - 5, w, 3, C_ORANGE);
        if (held >= 1000) { simHoldStart = 0; simEnter(); }
      }
    }
    return;
  }

  // ================ 1. UNIFIED BOTTOM NAVIGATION (y >= 198) ================
  if (y >= 198) {
    if (x < 63)        goToScreen(SCREEN_HOME);
    else if (x < 126)  goToScreen(SCREEN_MEASURE);
    else if (x < 189)  goToScreen(SCREEN_GRAPH);
    else if (x < 252)  goToScreen(SCREEN_TRACKING);
    else               goToScreen(SCREEN_SETTING);
    return;
  }

  // ================ 2. SCREEN HOME CARD TOUCH SHORTCUTS ================
  if (currentScreen == SCREEN_HOME) {
    if (y >= 32 && y < 114) {
      goToScreen(SCREEN_MEASURE);
      return;
    }
    if (y >= 114 && x < 160) {
      goToScreen(SCREEN_TRACKING);
      return;
    }
    if (y >= 114 && x >= 160) {
      goToScreen(SCREEN_SETTING);
      return;
    }
    return;
  }

  // ================ 3. GRAPH SCREEN TOUCH ================
  if (currentScreen == SCREEN_GRAPH) {
    // Row 1: Channel Tabs (y: 30..56)
    if (y >= 30 && y <= 56) {
      if (x < 106)       tftGraphMode = GRAPH_PV;
      else if (x < 212)  tftGraphMode = GRAPH_BAT;
      else               tftGraphMode = GRAPH_BOTH;
      screenNeedsRedraw = true;
      return;
    }
    // Row 2: Metric Tabs (y: 57..80)
    if (y >= 57 && y <= 80) {
      if (x < 106)       tftGraphMetric = METRIC_POWER;
      else if (x < 212)  tftGraphMetric = METRIC_VOLT;
      else               tftGraphMetric = METRIC_CURR;
      screenNeedsRedraw = true;
      return;
    }
    return;
  }

  // ================ 4. TRACKING SCREEN TOUCH ================
  if (currentScreen == SCREEN_TRACKING) {
    // Control cluster (y: 140..196)
    if (y >= 140 && y <= 196) {
      markLocalControl(); // thao tác điều khiển thật trên TFT (chuyển trang/xem biểu đồ KHÔNG tính)
      // Button 1: AUTO / MAN (x: 3..63)
      if (x < 65) {
        autoMode = !autoMode;
        if (!autoMode) stopMotors();
        screenNeedsRedraw = true;
        return;
      }
      // Button 2: M1 < (-10°) (x: 65..117)
      if (x < 117) {
        currentHoldTarget = HOLD_M1_LEFT;
        manualStepM1(-10.0f);
        screenNeedsRedraw = true;
        return;
      }
      // Button 3: M1 > (+10°) (x: 117..169)
      if (x < 169) {
        currentHoldTarget = HOLD_M1_RIGHT;
        manualStepM1(10.0f);
        screenNeedsRedraw = true;
        return;
      }
      // Button 4: Y < (-10°) (x: 169..221)
      if (x < 221) {
        currentHoldTarget = HOLD_M2_LEFT;
        manualStepM2(-10.0f);
        screenNeedsRedraw = true;
        return;
      }
      // Button 5: Y > (+10°) (x: 221..273)
      if (x < 273) {
        currentHoldTarget = HOLD_M2_RIGHT;
        manualStepM2(10.0f);
        screenNeedsRedraw = true;
        return;
      }
      // Button 6: SPD cycle (x: 273..320)
      cycleSpeedLevel();
      screenNeedsRedraw = true;
      return;
    }
    return;
  }

  // ================ 5. SETTING SCREEN TOUCH ================
  if (currentScreen == SCREEN_SETTING) {
    markLocalControl();
    if (y >= SET_FAN_BTN_Y - 2 && y < SET_FAN_BTN_Y + SET_FAN_BTN_H + 4 && x >= 160) {      // chỉnh ngưỡng quạt
      if (x < 240) fanTempThreshold = max(25.0f, fanTempThreshold - 1.0f);
      else         fanTempThreshold = min(60.0f, fanTempThreshold + 1.0f);
      prefs.putFloat("fanThresh", fanTempThreshold);
      screenNeedsRedraw = true;
    } else if (y >= SET_MODE_Y && y < SET_MODE_Y + SET_MODE_H + 2) {                         // chế độ quạt
      fanMode = (x < 107) ? 0 : (x < 213 ? 1 : 2);
      fanApply();
      screenNeedsRedraw = true;
    } else if (y >= SET_ACT_Y && y < 198) {                                                   // SET HOME / CAL ZERO / QR
      if (x < 54)       { setHomePosition(); screenNeedsRedraw = true; }
      else if (x < 107) { if (m2Homing) m2HomeAbort("DA HUY TREN TFT"); else m2HomeStart("TFT"); screenNeedsRedraw = true; }
      else if (x < 213) { nightMode = (nightMode + 1) % 3; screenNeedsRedraw = true; }
      else              { goToScreen(SCREEN_QR); }
    }
    return;
  }
}

// ================================================================
// 23. WEB STATE (JSON / WEBSOCKET)
// ================================================================
RTC_NOINIT_ATTR uint32_t wifiBootGuard;
bool wifiOnline = true;
void sendState(uint8_t client = 255) {
  if (!wifiOnline) return;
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

  // Dữ liệu cảm biến quang trở LM393
  doc["ldrTL"] = ldrTL;
  doc["ldrTR"] = ldrTR;
  doc["ldrBL"] = ldrBL;
  doc["ldrBR"] = ldrBR;
  doc["avgTop"] = avgTop;
  doc["avgBottom"] = avgBottom;
  doc["avgLeft"] = avgLeft;
  doc["avgRight"] = avgRight;
  doc["avgLight"] = avgLight;
  doc["diffH"] = roundf(diffHorizontal * 10.0f) / 10.0f;
  doc["diffV"] = roundf(diffVertical * 10.0f) / 10.0f;
  doc["trackStatus"] = trackingStatus;

  doc["inaPV"] = inaPVOK;
  doc["inaBattery"] = inaBatteryOK;

  doc["solarEnergy"] = solarEnergyWh;
  doc["batteryEnergy"] = batteryEnergyWh;
  doc["batterySOC"] = calculateBatterySOC(batteryVoltage);

  // Dữ liệu nhiệt độ độ ẩm DHT11 & Offset hiệu chuẩn
  doc["temp"] = dhtTemperature;
  doc["humi"] = dhtHumidity;
  doc["dhtOK"] = dhtOK;
  doc["offTL"] = calOffsetTL;
  doc["offTR"] = calOffsetTR;
  doc["offBL"] = calOffsetBL;
  doc["offBR"] = calOffsetBR;

  // Dữ liệu cài đặt tốc độ động cơ
  doc["speedLevel"] = motorSpeedLevel;
  doc["speedText"] = getSpeedText();
  doc["speedPercent"] = getSpeedPercent();
  doc["speedShort"] = getSpeedShortText();

  // Quản lý Quạt 12V (Relay), Dừng khẩn cấp E-Stop & Đèn báo nguồn
  doc["fanState"] = fanRelayState;
  doc["fanMode"] = fanMode;
  doc["nightForce"] = (nightMode == 1); doc["nightMode"] = nightMode; doc["isNight"] = isNightMode;
  doc["touchN"] = touchLogCount; doc["touchBad"] = touchRejectCount; { JsonArray tr = doc["touchRaw"].to<JsonArray>(); for (int i = 0; i < 5; i++) tr.add(touchRaw[i]); } doc["touchStuck"] = touchStuckCount; doc["rstWhy"] = bootReason; doc["bootN"] = bootCountTotal; doc["pcfOK"] = pcfOK; doc["ct1"] = (bool)ct1Hit; doc["ct2"] = (bool)ct2Hit; doc["m2Homing"] = (bool)m2Homing; doc["m2Homed"] = m2Homed; doc["m2HomeMsg"] = m2HomeMsg;
  if (!isnan(m2HomeSpan)) doc["m2HomeSpan"] = roundf(m2HomeSpan * 10.0f) / 10.0f;
  doc["outTemp"] = outTemp; doc["outHumi"] = outHumi; doc["wxOK"] = wxOK; doc["wxMsg"] = wxMsg;
  { char b1[8], b2[8]; doc["sunrise"] = hhmm(sunriseMin, b1); doc["sunset"] = hhmm(sunsetMin, b2); }
  doc["lat"] = locLat; doc["lon"] = locLon; doc["tftSleep"] = tftSleepMin; doc["pvNightV"] = NIGHT_PV_V; { char b3[8]; doc["clock"] = hhmm(localMinutes(), b3); } doc["wxAge"] = wxLastOkMs ? (int)((millis() - wxLastOkMs) / 1000UL) : -1;
  doc["fanThresh"] = fanTempThreshold;
  doc["eStop"] = isEmergencyStop;
  doc["powerLed"] = systemPowerLed;

  doc["wifiMode"] = "AP";
  doc["ip"] = WiFi.softAPIP().toString();

  String output;
  serializeJson(doc, output);

  if (client == 255)
    ws.broadcastTXT(output);
  else
    ws.sendTXT(client, output);
}

// ================================================================
// 23b. JSON TRẠNG THÁI DÙNG CHUNG (/api/data + Cloud) – các trường giữ nguyên
// ================================================================
void buildStateJson(String& out) {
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
    doc["diffH"] = roundf(diffHorizontal * 10.0f) / 10.0f;
  doc["diffV"] = roundf(diffVertical * 10.0f) / 10.0f;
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
    doc["ldrRawTL"] = ldrRawIn[0]; doc["ldrRawTR"] = ldrRawIn[1]; doc["ldrRawBL"] = ldrRawIn[2]; doc["ldrRawBR"] = ldrRawIn[3];
    doc["ldrSat"] = ldrSat;
    doc["calMsg"] = calMsg;
    doc["gainTL"] = calGain[0]; doc["gainTR"] = calGain[1]; doc["gainBL"] = calGain[2]; doc["gainBR"] = calGain[3];

    // Cài đặt tốc độ động cơ
    doc["speedLevel"] = motorSpeedLevel;
    doc["speedText"] = getSpeedText();
    doc["speedPercent"] = getSpeedPercent();
    doc["speedShort"] = getSpeedShortText();

    // Quản lý Quạt 12V (Relay), Dừng khẩn cấp E-Stop & Đèn báo nguồn
    doc["fanState"] = fanRelayState;
    doc["fanMode"] = fanMode;
    doc["nightForce"] = (nightMode == 1); doc["nightMode"] = nightMode; doc["isNight"] = isNightMode;
    doc["touchN"] = touchLogCount; doc["touchBad"] = touchRejectCount; { JsonArray tr = doc["touchRaw"].to<JsonArray>(); for (int i = 0; i < 5; i++) tr.add(touchRaw[i]); } doc["touchStuck"] = touchStuckCount; doc["rstWhy"] = bootReason; doc["bootN"] = bootCountTotal; doc["pcfOK"] = pcfOK; doc["ct1"] = (bool)ct1Hit; doc["ct2"] = (bool)ct2Hit; doc["m2Homing"] = (bool)m2Homing; doc["m2Homed"] = m2Homed; doc["m2HomeMsg"] = m2HomeMsg;
    if (!isnan(m2HomeSpan)) doc["m2HomeSpan"] = roundf(m2HomeSpan * 10.0f) / 10.0f;
    doc["outTemp"] = outTemp; doc["outHumi"] = outHumi; doc["wxOK"] = wxOK; doc["wxMsg"] = wxMsg;
    { char b1[8], b2[8]; doc["sunrise"] = hhmm(sunriseMin, b1); doc["sunset"] = hhmm(sunsetMin, b2); }
    doc["lat"] = locLat; doc["lon"] = locLon; doc["tftSleep"] = tftSleepMin; doc["pvNightV"] = NIGHT_PV_V; { char b3[8]; doc["clock"] = hhmm(localMinutes(), b3); } doc["wxAge"] = wxLastOkMs ? (int)((millis() - wxLastOkMs) / 1000UL) : -1;
    doc["fanThresh"] = fanTempThreshold;
    doc["eStop"] = isEmergencyStop;
    doc["powerLed"] = systemPowerLed;
    doc["simMode"] = simMode;
    doc["simAgeMs"] = simMode ? (long)(millis() - simLastMs) : 0L;
    doc["i2cFound"] = i2cFoundStr;

    doc["ip"] = WiFi.softAPIP().toString();


    addNetFields(doc); // trường bổ sung: staConnected, internet, cloudConnected, controlOwner...
    serializeJson(doc, out);
}

// ================================================================
// 24. XỬ LÝ LỆNH ĐIỀU KHIỂN TỪ WEB
// ================================================================
void processCommand(const String& message) {
  JsonDocument doc;

  if (deserializeJson(doc, message))
    return;

  const char* cmd = doc["cmd"] | "";

  if (!strcmp(cmd, "m1_left")) {
    manualStepM1(-10.0f);
  }
  else if (!strcmp(cmd, "m1_right")) {
    manualStepM1(10.0f);
  }
  else if (!strcmp(cmd, "m1_left_hold")) {
    startManualHoldM1(false);
  }
  else if (!strcmp(cmd, "m1_right_hold")) {
    startManualHoldM1(true);
  }
  else if (!strcmp(cmd, "m2_left") || !strcmp(cmd, "m2_down")) {
    manualStepM2(-10.0f);
  }
  else if (!strcmp(cmd, "m2_right") || !strcmp(cmd, "m2_up")) {
    manualStepM2(10.0f);
  }
  else if (!strcmp(cmd, "m2_left_hold") || !strcmp(cmd, "m2_down_hold")) {
    startManualHoldM2(false);
  }
  else if (!strcmp(cmd, "m2_right_hold") || !strcmp(cmd, "m2_up_hold")) {
    startManualHoldM2(true);
  }
  else if (!strcmp(cmd, "m1_goto") && !doc["value"].isNull()) {
    gotoAngleM1(doc["value"].as<float>());
  }
  else if (!strcmp(cmd, "m2_goto") && !doc["value"].isNull()) {
    gotoAngleM2(doc["value"].as<float>());
  }
  else if (!strcmp(cmd, "sim_on")) {
    simEnter();
  }
  else if (!strcmp(cmd, "sim_off")) {
    simExit("lenh");
  }
  else if (!strcmp(cmd, "sim_ping")) {
    if (simMode) simLastMs = millis();
  }
  else if (!strcmp(cmd, "stop")) {
    m2HomeAbort("DA HUY BANG LENH DUNG");
    autoMode = false;
    stopMotors();
  }
  else if (!strcmp(cmd, "home_m2")) {     // chỉ LOCAL (không có trong cloudCmdAllowed)
    m2HomeStart("lenh home_m2");
  }
  else if (!strcmp(cmd, "auto") && !simMode) {
    autoMode = doc["value"] | false;
    if (!autoMode) stopMotors();
  }
  else if (!strcmp(cmd, "auto_toggle") && !simMode) {
    autoMode = !autoMode;
    if (!autoMode) stopMotors();
  }
  else if (!strcmp(cmd, "cal_zero")) {
    calibrateLDRZero();
  }
  else if (!strcmp(cmd, "reset_cal")) {
    resetLDRCalibration();
  }
  else if (!strcmp(cmd, "set_home")) {
    setHomePosition();
  }
  else if (!strcmp(cmd, "speed_up")) {
    increaseSpeedLevel();
  }
  else if (!strcmp(cmd, "speed_down")) {
    decreaseSpeedLevel();
  }
  else if (!strcmp(cmd, "speed_set")) {
    int val = doc["value"] | 3;
    if (val >= 1 && val <= 5) applySpeedLevel(val);
  }
  else if (!strcmp(cmd, "wx_refresh")) { wxForce = true; }
  else if (!strcmp(cmd, "night_on"))   { nightMode = 1; screenNeedsRedraw = true; }
  else if (!strcmp(cmd, "night_off"))  { nightMode = 2; screenNeedsRedraw = true; }
  else if (!strcmp(cmd, "night_auto")) { nightMode = 0; screenNeedsRedraw = true; }
  else if (!strcmp(cmd, "tft_sleep_set")) {
    int v = doc["value"] | 5;
    if (v >= 0 && v <= 240) { tftSleepMin = v; prefs.putUShort("tftSleep", tftSleepMin); lastActivityMs = millis(); }
  }
  else if (!strcmp(cmd, "loc_lat")) { float v = doc["value"] | locLat; if (v >= -90 && v <= 90)   { locLat = v; prefs.putFloat("lat", v); sunriseMin = sunsetMin = -1; wxOK = false; wxForce = true; } }
  else if (!strcmp(cmd, "loc_lon")) { float v = doc["value"] | locLon; if (v >= -180 && v <= 180) { locLon = v; prefs.putFloat("lon", v); sunriseMin = sunsetMin = -1; wxOK = false; wxForce = true; } }
  else if (!strcmp(cmd, "fan_on"))   { fanMode = 1; fanApply(); screenNeedsRedraw = true; }
  else if (!strcmp(cmd, "fan_off"))  { fanMode = 2; fanApply(); screenNeedsRedraw = true; }
  else if (!strcmp(cmd, "fan_auto")) { fanMode = 0; screenNeedsRedraw = true; }
  else if (!strcmp(cmd, "fan_thresh_up")) {
    fanTempThreshold = min(60.0f, fanTempThreshold + 1.0f);
    prefs.putFloat("fanThresh", fanTempThreshold);
    screenNeedsRedraw = true;
  }
  else if (!strcmp(cmd, "fan_thresh_down")) {
    fanTempThreshold = max(25.0f, fanTempThreshold - 1.0f);
    prefs.putFloat("fanThresh", fanTempThreshold);
    screenNeedsRedraw = true;
  }
  else if (!strcmp(cmd, "fan_thresh_set")) {
    float val = doc["value"] | 38.0f;
    if (val >= 20.0f && val <= 70.0f) {
      fanTempThreshold = val;
      prefs.putFloat("fanThresh", fanTempThreshold);
      screenNeedsRedraw = true;
    }
  }
  else if (!strcmp(cmd, "estop_toggle")) {
    isEmergencyStop = !isEmergencyStop;
    if (isEmergencyStop) {
      stopMotors();
      disableDrivers();
      digitalWrite(PIN_RELAY_FAN, RELAY_FAN_OFF);
      fanRelayState = false;
      digitalWrite(PIN_LED_POWER, LED_POWER_OFF);
      systemPowerLed = false;
    } else {
      digitalWrite(PIN_LED_POWER, LED_POWER_ON);
      systemPowerLed = true;
    }
    screenNeedsRedraw = true;
  }

  sendState();
}

void webSocketEvent(
  uint8_t client,
  WStype_t type,
  uint8_t* payload,
  size_t length
) {
  if (type == WStype_CONNECTED) {
    sendState(client);
  }
  else if (type == WStype_TEXT) {
    String message;
    for (size_t i = 0; i < length; i++)
      message += (char)payload[i];

    markLocalControl();
    processCommand(message);
  }
  else if (type == WStype_DISCONNECTED) {
    stopMotors();
  }
}

// ================================================================
// 25. SETUP
// ================================================================
extern "C" void esp_brownout_disable(void);
// ================================================================
// CHẨN ĐOÁN I2C & TỰ DÒ LẠI INA219 (không đổi thuật toán đo)
// ================================================================
// Quét địa chỉ 0x08..0x77. Trả về chuỗi "0x40,0x41" hoặc "none". Dùng khi khởi động, định kỳ khi INA lỗi và route /api/i2c.
String i2cScan() {
  String r;
  for (uint8_t a = 0x08; a <= 0x77; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      char b[8]; snprintf(b, sizeof(b), "0x%02X", a);
      if (r.length()) r += ",";
      r += b;
    }
  }
  if (!r.length()) r = "none";
  i2cFoundStr = r;
  return r;
}

static bool i2cProbe(uint8_t addr, int* err = nullptr) {
  Wire.beginTransmission(addr);
  int e = Wire.endTransmission();
  if (err) *err = e;
  return e == 0;
}

// Mỗi 5 s nếu INA219 chưa nhận được thì thử lại (chỉ gọi begin() khi chip đã trả lời ACK, tránh tốn bộ nhớ/khởi tạo lại bus)
void inaRetryTick() {
  static unsigned long lastTry = 0;
  if (millis() - lastTry < 5000) return;
  lastTry = millis();
  if (!inaPVOK && i2cProbe(0x40) && inaPV.begin()) {
    inaPV.setCalibration_32V_2A(); inaPVOK = true;
    Serial.println(F("[I2C] INA219 PV 0x40: DA NHAN DUOC (do lai thanh cong)"));
    screenNeedsRedraw = true;
  }
  if (!inaBatteryOK && i2cProbe(0x41) && inaBattery.begin()) {
    inaBattery.setCalibration_32V_2A(); inaBatteryOK = true;
    Serial.println(F("[I2C] INA219 BATTERY 0x41: DA NHAN DUOC (do lai thanh cong)"));
    screenNeedsRedraw = true;
  }
}

// ================================================================
// UDP TELEMETRY CHO MATLAB (đẩy ~10 lần/giây tới máy vừa gửi gói UDP tới cổng 4210)
// Gói nhận: bất kỳ gói nào = "hello" (đăng ký/giữ liên kết); gói bắt đầu bằng 'P' = nhịp tim giữ chế độ MÔ PHỎNG.
// ================================================================
WiFiUDP simUdp;
IPAddress udpClientIp;
uint16_t udpClientPort = 0;
const uint16_t UDP_PORT = 4210;

void udpTick() {
  int n = simUdp.parsePacket();
  while (n > 0) {
    char buf[16] = {0};
    int len = simUdp.read(buf, sizeof(buf) - 1);
    udpClientIp = simUdp.remoteIP();
    udpClientPort = simUdp.remotePort();
    udpHelloMs = millis() | 1;
    // Lệnh UDP từ MATLAB (không chặn, lặp lại được): P = nhịp tim | G1 <độ> / G2 <độ> = đến góc | S = dừng motor | X = thoát mô phỏng
    // goto/dừng chỉ có tác dụng khi đang ở chế độ MÔ PHỎNG (gotoAngleM*), và không tính là người đang bấm điều khiển.
    if (len > 0 && simMode) {
      if (buf[0] == 'P') simLastMs = millis();
      else if (buf[0] == 'G' && len > 2 && buf[1] == '1') gotoAngleM1(atof(buf + 2));
      else if (buf[0] == 'G' && len > 2 && buf[1] == '2') gotoAngleM2(atof(buf + 2));
      else if (buf[0] == 'S') { simLastMs = millis(); stopMotors(); }
      else if (buf[0] == 'X') simExit("MATLAB dong lien ket");
    }
    n = simUdp.parsePacket();
  }
  static unsigned long lastPush = 0;
  if (udpHelloMs && millis() - udpHelloMs < 5000 && millis() - lastPush >= 100) {
    lastPush = millis();
    char out[440];
    snprintf(out, sizeof(out),
             "{\"t\":%lu,\"m1\":%.2f,\"m2\":%.2f,\"r1\":%d,\"r2\":%d,\"au\":%d,\"sim\":%d,\"own\":\"%s\",\"es\":%d,"
             "\"l\":[%d,%d,%d,%d],\"rw\":[%d,%d,%d,%d],\"sat\":%d,\"pw\":%.2f,\"ni\":%d,\"st\":\"%s\"}",
             millis(), motor1Angle, motor2Angle, m1Running ? 1 : 0, m2Running ? 1 : 0, autoMode ? 1 : 0, simMode ? 1 : 0,
             controlOwnerText(), isEmergencyStop ? 1 : 0, ldrTL, ldrTR, ldrBL, ldrBR,
             ldrRawIn[0], ldrRawIn[1], ldrRawIn[2], ldrRawIn[3], ldrSat ? 1 : 0, solarPower, isNightMode ? 1 : 0, trackingStatus.c_str());
    simUdp.beginPacket(udpClientIp, udpClientPort);
    simUdp.write((const uint8_t*)out, strlen(out));
    simUdp.endPacket();
  }
}

void setup() {
  // Vo hieu hoa Brownout detector de tranh reset khi bat RF WiFi
  WRITE_PERI_REG(RTC_CNTL_BROWN_OUT_REG, 0);
  esp_brownout_disable();

  Serial.begin(115200);
  Serial.println("\r\n>>> [BOOT] ENTERED SETUP() OK!");
  Serial.flush();
  delay(100);

  // 1. Bật đèn LED nguồn và ngắt tải nặng để ổn định điện áp
  Serial.println(">>> [BOOT] HE THONG KHOI DONG - ON DINH TOAN BO PHAN CUNG TRUOC"); Serial.flush();

  // KHOI DONG WIFI ACCESS POINT (SOLAR_TRACKER)
  Serial.println(">>> [BOOT] DANG KHOI DONG WIFI ACCESS POINT..."); Serial.flush();
  WiFi.persistent(false);
  WiFi.disconnect(true);
  delay(100);
  WiFi.mode(WIFI_AP);
  esp_wifi_set_max_tx_power(8); // Giam cong suat phat RF (~2dBm) de tranh sut ap
  WiFi.softAPConfig(IPAddress(192, 168, 4, 1), IPAddress(192, 168, 4, 1), IPAddress(255, 255, 255, 0));
  bool apOk = WiFi.softAP(AP_SSID, AP_PASS, 1, 0, 4);
  WiFi.setTxPower(WIFI_POWER_2dBm);
  wifiOnline = apOk;
  if (wifiOnline) {
    Serial.printf(">>> [BOOT] WIFI AP ONLINE: SSID=%s | IP=%s\r\n", AP_SSID, WiFi.softAPIP().toString().c_str());
  } else {
    Serial.println(">>> [BOOT] WIFI AP THAT BAI!");
  }
  Serial.flush();

  // Khởi tạo Preferences (NVS Flash) để nạp lại góc và bù sai số đã lưu
  prefs.begin("solar", false);
  motor1Angle = prefs.getFloat("m1Angle", 90.0f);
  motor2Angle = prefs.getFloat("m2Angle", 90.0f);
  // Khôi phục vị trí góc đã lưu trong bộ nhớ NVS (cho phép góc từ 0° đến 180°, bảo toàn vị trí 0° khi về HOME)
  // M1: chấp nhận 0–180° (góc thật). Nếu đang ngoài 20–160° (vd. 0° từ vị trí ban đêm của bản cũ) thì giữ nguyên;
  // firmware chỉ cho quay vào trong khoảng 20–160°, không quay ra xa hơn. Đặt 90° ở đây sẽ làm lệch góc ước lượng.
  if (isnan(motor1Angle) || motor1Angle < MIN_ANGLE || motor1Angle > MAX_ANGLE) {
    motor1Angle = 90.0f;
    prefs.putFloat("m1Angle", 90.0f);
  } else if (motor1Angle < MOTOR1_MIN_ANGLE || motor1Angle > MOTOR1_MAX_ANGLE) {
    Serial.printf("[M1] Goc da luu %.1f nam ngoai gioi han moi %.0f-%.0f: giu nguyen, chi cho quay vao trong.\n",
                  motor1Angle, MOTOR1_MIN_ANGLE, MOTOR1_MAX_ANGLE);
  }
  if (isnan(motor2Angle) || motor2Angle < MOTOR2_MIN_ANGLE || motor2Angle > MOTOR2_MAX_ANGLE) {
    motor2Angle = 90.0f;
    prefs.putFloat("m2Angle", 90.0f);
  }
  calOffsetTL = prefs.getInt("offTL", 0);
  calOffsetTR = prefs.getInt("offTR", 0);
  calOffsetBL = prefs.getInt("offBL", 0);
  calOffsetBR = prefs.getInt("offBR", 0);
  calGain[0] = prefs.getFloat("gTL", 1.0f); calGain[1] = prefs.getFloat("gTR", 1.0f);
  calGain[2] = prefs.getFloat("gBL", 1.0f); calGain[3] = prefs.getFloat("gBR", 1.0f);
  solarEnergyWh = prefs.getFloat("pvWh", 0.0f);
  batteryEnergyWh = prefs.getFloat("batWh", 0.0f);
  lastSavedM1 = motor1Angle;
  lastSavedM2 = motor2Angle;

  // Khởi tạo mặc định mức tốc độ 1 (50% - Tốc độ thấp êm ái, lực kéo cực đại cho MS1=LOW, MS2=LOW)
  motorSpeedLevel = 1;
  applySpeedLevel(motorSpeedLevel);

  // Nạp ngưỡng nhiệt độ bật quạt làm mát từ NVS (mặc định 38.0°C)
  fanTempThreshold = prefs.getFloat("fanThresh", 38.0f);
  locLat = prefs.getFloat("lat", 10.8f); locLon = prefs.getFloat("lon", 106.7f);
  tftSleepMin = prefs.getUShort("tftSleep", 5);
  lastActivityMs = millis();
  xTaskCreatePinnedToCore(weatherTask, "wx", 12288, NULL, 1, NULL, 0);

  // Cấu hình chân Motor TMC2208
  pinMode(M1_STEP, OUTPUT);
  pinMode(M1_DIR, OUTPUT);
  pinMode(M2_STEP, OUTPUT);
  pinMode(M2_DIR, OUTPUT);
  pinMode(TMC_EN, OUTPUT);

  digitalWrite(M1_STEP, LOW);
  digitalWrite(M2_STEP, LOW);
  digitalWrite(M1_DIR, LOW);
  digitalWrite(M2_DIR, LOW);

  disableDrivers();

  // Cấu hình 4 chân đọc cảm biến ánh sáng module LM393 4 chân (chân AO - ADC1)
  pinMode(PIN_LDR_TL, INPUT);
  pinMode(PIN_LDR_TR, INPUT);
  pinMode(PIN_LDR_BL, INPUT);
  pinMode(PIN_LDR_BR, INPUT);
  analogReadResolution(12); // ESP32 ADC 12-bit (0 - 4095)

  // Cấu hình nút nhấn vật lý rời (Restart & E-Stop)
  pinMode(PIN_BTN_RESTART, INPUT);
  pinMode(PIN_ESTOP, INPUT);

  // Cấu hình chân điều khiển Module Relay 1 kênh 5VDC (Quạt 12V)
  pinMode(PIN_RELAY_FAN, OUTPUT);
  digitalWrite(PIN_RELAY_FAN, RELAY_FAN_OFF);
  fanRelayState = false;

  // Cấu hình chân Đèn báo nguồn hoạt động (Active-LOW)
  pinMode(PIN_LED_POWER, OUTPUT);
  digitalWrite(PIN_LED_POWER, LED_POWER_ON);
  systemPowerLed = true;

  // Cấu hình chân DHT11 và đọc dữ liệu ban đầu
  pinMode(PIN_DHT11, INPUT_PULLUP);   // không đọc ngay lúc khởi động: DHT11 cần >= 1-2 s sau khi cấp nguồn (vòng loop() đọc lần đầu sau 2 s)

  // I2C
  // I2C
  Serial.println(">>> [BOOT] STEP 2: I2C & INA219"); Serial.flush();
  // Khôi phục bus I2C (9 xung SCL) phòng trường hợp ESP32 vừa reset giữa chừng giao dịch I2C
  pinMode(PIN_I2C_SDA, INPUT_PULLUP);
  pinMode(PIN_I2C_SCL, OUTPUT);
  for (int i = 0; i < 9; i++) {
    digitalWrite(PIN_I2C_SCL, LOW);
    delayMicroseconds(5);
    digitalWrite(PIN_I2C_SCL, HIGH);
    delayMicroseconds(5);
  }
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Serial.printf(">>> [I2C] Quet bus (SDA=%d, SCL=%d): %s\r\n", PIN_I2C_SDA, PIN_I2C_SCL, i2cScan().c_str());
  // Công tắc hành trình M2: mỗi lần cấp nguồn đều phải dò gốc lại (góc lưu trong NVS không tin được sau mất điện)
  if (pcfInit()) {
    pcfRead();
    Serial.printf(">>> [CT] PCF8574T 0x20 OK: CT1=%d CT2=%d -> se DO GOC M2 khi vao loop\r\n", ct1Hit, ct2Hit);
  } else {
    Serial.println(F(">>> [CT] PCF8574T 0x20 KHONG TIM THAY -> khong do goc duoc, M2 dung goc da luu"));
  }
  {   // Lý do reset + chính sách dò gốc lúc khởi động
    esp_reset_reason_t rr = esp_reset_reason();
    bootReason = (uint8_t)rr;
    const char* rn = rr == ESP_RST_POWERON ? "MAT NGUON (POWERON)" : rr == ESP_RST_EXT ? "CHAN EN (NHIEU/NUT RESET)" : rr == ESP_RST_SW ? "RESET MEM" :
                     rr == ESP_RST_PANIC ? "LOI CHUONG TRINH (PANIC)" : rr == ESP_RST_INT_WDT ? "WATCHDOG NGAT" : rr == ESP_RST_TASK_WDT ? "WATCHDOG TASK" :
                     rr == ESP_RST_WDT ? "WATCHDOG" : rr == ESP_RST_BROWNOUT ? "SUT AP (BROWNOUT)" : rr == ESP_RST_DEEPSLEEP ? "DEEP SLEEP" : "KHAC";
    bootCountTotal = prefs.getUInt("bootN", 0) + 1;
    prefs.putUInt("bootN", bootCountTotal);
    prefs.putUChar("rstWhy", (uint8_t)rr);
    bool homedOk = prefs.getBool("m2HomeOk", false);
    uint32_t tries = prefs.getUInt("homeTry", 0);
    Serial.printf(">>> [BOOT] Lan khoi dong thu %lu, ly do: %s (ma %d), m2HomeOk=%d, so lan tu do goc lien tiep=%lu\r\n", (unsigned long)bootCountTotal, rn, (int)rr, homedOk, (unsigned long)tries);
    if (rr == ESP_RST_POWERON || !homedOk) {
      if (tries >= HOME_MAX_BOOT_TRIES) {
        m2HomeState = HM_FAIL; m2Homed = false;
        snprintf(m2HomeMsg, sizeof(m2HomeMsg), "DA TU DO GOC %lu LAN KHONG XONG - BAM DO GOC", (unsigned long)tries);
        Serial.printf(">>> [BOOT] %s\r\n", m2HomeMsg);
      } else {
        homeBootPending = true;
        homeBootHoldUntil = millis() + HOME_BOOT_HOLD_MS;
        m2HomeState = HM_IDLE;
        snprintf(m2HomeMsg, sizeof(m2HomeMsg), "CHO 30 GIAY ROI DO GOC");
        Serial.println(F(">>> [BOOT] Mat nguon -> cho 30 s cho nguon on dinh roi do goc M2"));
      }
    } else {                                              // reset do nhiễu / watchdog / nút reset: góc đã lưu (cập nhật mỗi 5 s) vẫn đúng
      m2HomeState = HM_IDLE; m2Homed = true;
      snprintf(m2HomeMsg, sizeof(m2HomeMsg), "BO QUA DO GOC (%s)", rn);
      Serial.printf(">>> [BOOT] %s -> giu goc da luu M2 = %.1f\r\n", m2HomeMsg, motor2Angle);
    }
  }

  // INA219 #1 PV
  inaPVOK = inaPV.begin();
  if (inaPVOK) {
    inaPV.setCalibration_32V_2A();
  }

  // INA219 #2 Battery
  inaBatteryOK = inaBattery.begin();
  if (inaBatteryOK) {
    inaBattery.setCalibration_32V_2A();
  }

  // TFT Display
  Serial.printf(">>> [DIAG] INA_PV(0x40)=%s | INA_BAT(0x41)=%s\r\n", inaPVOK ? "OK" : "FAIL", inaBatteryOK ? "OK" : "FAIL");
  if (inaBatteryOK) {
    Serial.printf(">>> [DIAG] BAT Bus=%.2fV | Cur=%.1fmA\r\n", inaBattery.getBusVoltage_V(), inaBattery.getCurrent_mA());
  }
  if (inaPVOK) {
    Serial.printf(">>> [DIAG] PV  Bus=%.2fV | Cur=%.1fmA\r\n", inaPV.getBusVoltage_V(), inaPV.getCurrent_mA());
  }
  Serial.println(">>> [BOOT] STEP 3A: TFT_BL HIGH"); Serial.flush();
  if (true) {
  pinMode(TFT_BL, OUTPUT);
  }
  digitalWrite(TFT_BL, HIGH);
  digitalWrite(PIN_LED_POWER, LED_POWER_ON);
  // cpu at default 240MHz

  SPI.begin(TFT_SCK, TFT_MISO, TFT_MOSI);

  Serial.println(">>> [BOOT] STEP 3B: TFT.BEGIN()"); Serial.flush();
  tft.begin();
  Serial.println(">>> [BOOT] STEP 3C: TFT.BEGIN DONE"); Serial.flush();
  tft.setRotation(1);

  // XPT2046 Touch qua SPI polling (giải phóng GPIO 34 cho LDR)
  touch.begin();
  touch.setRotation(1);
  currentScreen = SCREEN_HOME;
  drawCurrentScreen();
  delay(100);

  // Wi-Fi AP da khoi dong xong o STEP 1
  digitalWrite(TFT_BL, HIGH);
  Serial.println(">>> [BOOT] STEP 4: TFT_BL HIGH DONE!"); Serial.flush();

  // Giao diện Web nội bộ ESP32
  // Giao diện mới (web/index.html -> tools/build_web.py -> web_ui.h, gzip)
  server.on("/", HTTP_GET, []() {
    server.sendHeader("Content-Encoding", "gzip");
    server.sendHeader("Cache-Control", "no-cache");
    server.send_P(200, "text/html; charset=utf-8", (const char*)WEB_UI_GZ, WEB_UI_GZ_LEN);
  });

  // Giao diện CŨ giữ nguyên 100% tại /legacy (dự phòng khôi phục)
  server.on("/legacy", HTTP_GET, []() {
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
    <div class="row"><span>Chênh lệch Ngang (&Delta;H = R - L)</span><span class="stat-num" id="dH">0</span></div>
    <div class="row"><span>Chênh lệch Dọc (&Delta;V = T - B)</span><span class="stat-num" id="dV">0</span></div>
    <div class="row"><span>Cường độ sáng TB</span><span class="stat-num" id="avgL">--</span></div>
    <div class="row"><span>Vùng chết sai số (Tolerance)</span><span class="status-warn">&plusmn;80</span></div>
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
    document.getElementById('dH').textContent=(d.diffH>0?'+':'')+d.diffH;
    document.getElementById('dV').textContent=(d.diffV>0?'+':'')+d.diffV;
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
      ts.textContent='ĐANG VỀ VỊ TRÍ BAN ĐÊM';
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
    String out;
    buildStateJson(out); // cùng các trường như trước + trường mạng/Cloud mới
    server.send(200, "application/json", out);
  });

  // Chẩn đoán I2C: quét lại bus và báo từng chip INA219 (0x40 PV, 0x41 ắc quy). Mã lỗi: 0 ok, 2 không ACK địa chỉ, 3 không ACK dữ liệu, 4 lỗi khác, 5 timeout
  server.on("/api/i2c", HTTP_GET, []() {
    String found = i2cScan();
    int e40 = -1, e41 = -1;
    bool p40 = i2cProbe(0x40, &e40), p41 = i2cProbe(0x41, &e41);
    String out = "{\"found\":\"" + found + "\",\"ina_pv\":" + (inaPVOK ? "true" : "false") + ",\"ina_bat\":" + (inaBatteryOK ? "true" : "false") +
                 ",\"ack40\":" + (p40 ? "true" : "false") + ",\"err40\":" + String(e40) +
                 ",\"ack41\":" + (p41 ? "true" : "false") + ",\"err41\":" + String(e41) +
                 ",\"sda\":" + String(PIN_I2C_SDA) + ",\"scl\":" + String(PIN_I2C_SCL) + "}";
    server.send(200, "application/json", out);
  });

  server.on("/cmd", HTTP_GET, []() {
    String c = server.arg("c");
    // lệnh từ web LOCAL (AP/LAN) -> LOCAL giữ quyền điều khiển 30 s; RIÊNG lệnh tự động của MATLAB (goto, ping) thì không tính là người bấm
    if (c != "m1_goto" && c != "m2_goto" && c != "sim_ping" && c != "sim_on" && c != "sim_off") markLocalControl();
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
    else if (c == "m2_left" || c == "m2_down") {
      manualStepM2(-10.0f);
    }
    else if (c == "m2_right" || c == "m2_up") {
      manualStepM2(10.0f);
    }
    else if (c == "m2_left_hold" || c == "m2_down_hold") {
      startManualHoldM2(false);
    }
    else if (c == "m2_right_hold" || c == "m2_up_hold") {
      startManualHoldM2(true);
    }
    else if (c == "m1_goto" && server.hasArg("val")) {
      gotoAngleM1(server.arg("val").toFloat());
    }
    else if (c == "m2_goto" && server.hasArg("val")) {
      gotoAngleM2(server.arg("val").toFloat());
    }
    else if (c == "sim_on") {
      simEnter();
    }
    else if (c == "sim_off") {
      simExit("web/lenh");
    }
    else if (c == "sim_ping") {
      if (simMode) simLastMs = millis();
    }
    else if (c == "stop") {
      m2HomeAbort("DA HUY BANG LENH DUNG");
      autoMode = false;
      stopMotors();
    }
    else if (c == "home_m2") {
      m2HomeStart("web LOCAL");
    }
    else if (c == "auto_toggle" && !simMode) {
      autoMode = !autoMode;
      if (!autoMode) stopMotors();
    }
    else if (c == "auto_on" && !simMode) {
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
    else if (c == "wx_refresh") { wxForce = true; }
    else if (c == "night_on")   { nightMode = 1; screenNeedsRedraw = true; }
    else if (c == "night_off")  { nightMode = 2; screenNeedsRedraw = true; }
    else if (c == "night_auto") { nightMode = 0; screenNeedsRedraw = true; }
    else if (c == "tft_sleep_set") {
      int v = server.arg("val").toInt();
      if (v >= 0 && v <= 240) { tftSleepMin = v; prefs.putUShort("tftSleep", tftSleepMin); lastActivityMs = millis(); }
    }
    else if (c == "loc_lat") { float v = server.arg("val").toFloat(); if (v >= -90 && v <= 90)   { locLat = v; prefs.putFloat("lat", v); sunriseMin = sunsetMin = -1; wxOK = false; wxForce = true; } }
    else if (c == "loc_lon") { float v = server.arg("val").toFloat(); if (v >= -180 && v <= 180) { locLon = v; prefs.putFloat("lon", v); sunriseMin = sunsetMin = -1; wxOK = false; wxForce = true; } }
    else if (c == "fan_on")   { fanMode = 1; fanApply(); screenNeedsRedraw = true; }
    else if (c == "fan_off")  { fanMode = 2; fanApply(); screenNeedsRedraw = true; }
    else if (c == "fan_auto") { fanMode = 0; screenNeedsRedraw = true; }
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
    else if (c == "estop_toggle") {
      isEmergencyStop = !isEmergencyStop;
      if (isEmergencyStop) {
        stopMotors();
        disableDrivers();
        digitalWrite(PIN_RELAY_FAN, RELAY_FAN_OFF);
        fanRelayState = false;
        digitalWrite(PIN_LED_POWER, LED_POWER_OFF);
        systemPowerLed = false;
      } else {
        digitalWrite(PIN_LED_POWER, LED_POWER_ON);
        systemPowerLed = true;
      }
      screenNeedsRedraw = true;
    }

    sendState();
    server.send(200, "text/plain", "OK");
  });

  server.onNotFound([]() {
    server.send(404, "text/plain", "Not Found");
  });

  // Hybrid Cloud: route cấu hình Wi-Fi Router/Cloud + task MQTT/TLS (Core 1)
  if (wifiOnline) cloudSetup(server);

  if (wifiOnline) { server.begin(); simUdp.begin(UDP_PORT); }

  // WebSocket
  if (wifiOnline) { ws.begin(); ws.onEvent(webSocketEvent); }
  // WebSocket handled above

  // Màn hình khởi động
  currentScreen = SCREEN_HOME;
  screenNeedsRedraw = true;

  Serial.println();
  Serial.println("======================================");
  Serial.println("       SOLAR TRACKER ESP32");
  Serial.println("======================================");
  Serial.print("WiFi SSID : ");
  Serial.println(AP_SSID);
  Serial.print("Password  : ");
  Serial.println(AP_PASS);
  Serial.print("Web       : http://");
  if (wifiOnline) Serial.println(WiFi.softAPIP()); else Serial.println("OFFLINE (TFT+LOCAL MODE)");

  Serial.println("--------------------------------------");
  Serial.print("INA219 PV      0x40: ");
  Serial.println(inaPVOK ? "OK" : "NOT FOUND");

  Serial.print("INA219 BATTERY 0x41: ");
  Serial.println(inaBatteryOK ? "OK" : "NOT FOUND");

  Serial.println("--------------------------------------");
  Serial.println("TFT ILI9341 320x240");
  Serial.println("SCK=18 MISO=19 MOSI=23 CS=5 DC=2 RST=16");

  Serial.println("--------------------------------------");
  Serial.println("TOUCH XPT2046 CS=17 (SPI Polling)");

  Serial.println("--------------------------------------");
  Serial.println("LM393 4-PIN SENSOR PINS (ADC1 - AO):");
  Serial.println("TL(SP)=36  TR(SN)=39  BL=32  BR=33");

  Serial.println("--------------------------------------");
  Serial.println("MOTOR DRIVERS:");
  Serial.println("M1(Ngang): TMC2208 | STEP=25 DIR=14 (Hop so 1:51 -> 226.67 step/deg)");
  Serial.println("M2(Doc):   TMC2208/A4988 | STEP=26 DIR=15 (Banh rang 20T:60T ti so 3:1 -> 13.33 step/deg, Soft Decel)");
  Serial.println("EN chung : GPIO 4");

  // 1. Vô hiệu hóa bộ ngắt sụt áp Brownout (chống sụt áp tức thời làm reset ESP32 khi motor khởi động)
  // Brownout disabled after WiFi init

  // 2. Khởi tạo FreeRTOS Task chạy độc lập trên Core 0 cho động cơ (Core 1 dành riêng cho Web & TFT)
  esp_brownout_disable();
  xTaskCreatePinnedToCore(
    motorTask,
    "motorTask",
    4096,
    NULL,
    2,
    &motorTaskHandle,
    0 // Core 0
  );

  Serial.println("MOTOR TASK: Initialized on Core 0 (No Brownout Reset, Zero Jitter)");
  Serial.println("======================================");
}

// ================================================================
// 26. LOOP
// ================================================================
void loop() {
  // Web Server & WebSocket
  if (wifiOnline) { server.handleClient(); ws.loop(); }
  // ws.loop() handled above

  // Hybrid Cloud: quản lý STA + thực thi lệnh Cloud đã xác thực + chuẩn bị dữ liệu (không chặn)
  if (wifiOnline) cloudLoopTick();
  if (wifiOnline) udpTick();

  // Watchdog chế độ MÔ PHỎNG: mất MATLAB > 10 s hoặc E-STOP -> tự về THẬT (AUTO)
  if (simMode) {
    if (isEmergencyStop) simExit("E-STOP");
    else if (millis() - simLastMs > SIM_TIMEOUT_MS) simExit("mat lien ket MATLAB 10 s");
  }
  inaRetryTick();
  m2HomeTick();

  // Tự động ngắt Driver khi cả 2 motor đứng yên quá 10 giây (Auto-Sleep / Idle Power Cut)
  // Khóa cứng Motor 2: luôn bật driver (khi khởi động, sau khi nhả E-STOP...) để giữ chặt trục
  // Cách A: ban ngày khóa cứng, ban đêm (NIGHT_HOLD) cho ngủ
  bool lockNow = hardLockWanted();
  if (lockNow && !driversEnabled) {
    enableDrivers();
    screenNeedsRedraw = true;
    Serial.println(F("[POWER] Motor 2 HARD LOCK: Driver bat (TMC_EN = LOW), truc dang bi khoa cung"));
  }
  if (!lockNow && driversEnabled && !m1Running && !m2Running) {
    if (millis() - lastMotorActiveTime >= DRIVER_AUTO_SLEEP_MS) {
      disableDrivers();
      screenNeedsRedraw = true; // Cập nhật lại màn hình TFT hiển thị SLEEP COOL ngay lập tức
      Serial.println(F("[POWER] Motor Driver Auto-Sleep: Da ngat dong Driver (TMC_EN = HIGH) - NIGHT_HOLD/khong khoa, bo mach mat lanh!"));
    }
  }

  // Đọc 4 cảm biến LDR và tính toán thuật toán bám hướng (Chỉ chạy khi không dừng khẩn cấp)
  if (!isEmergencyStop && (millis() - lastTrackUpdate >= TRACK_INTERVAL_MS)) {
    lastTrackUpdate = millis();
    readLDRSensors();
    updateAutoTracking();
  }

  // Cập nhật xung bước stepper không chặn (non-blocking)
  if (!isEmergencyStop) {
    updateMotor1();
    updateMotor2();
  }

  // Đọc cảm biến DHT11 định kỳ mỗi 2 giây & điều khiển Quạt làm mát 12V qua Relay 1 kênh 5VDC
  if (millis() - lastDHTRead >= (dhtFailCount > 0 ? 1200UL : 2000UL)) {   // vua loi thi thu lai som (DHT11 can >= 1 s giua 2 lan doc)
    lastDHTRead = millis();
    readDHT11();
    static unsigned long lastDhtDiag = 0;
    if (millis() - lastDhtDiag >= 10000) {
      lastDhtDiag = millis();
      Serial.printf("[DHT] OK=%lu | khong_tra_loi=%lu LOW1=%lu HIGH1=%lu bitLOW=%lu bitHIGH=%lu checksum=%lu | chan13=%d motor=%d\r\n",
                    (unsigned long)dhtOkCnt, (unsigned long)dhtErr[0], (unsigned long)dhtErr[1], (unsigned long)dhtErr[2],
                    (unsigned long)dhtErr[3], (unsigned long)dhtErr[4], (unsigned long)dhtErr[5], digitalRead(PIN_DHT11), (int)(m1Running || m2Running));
      Serial.printf("[DHT] bit_cuoi=%d | LOW:", dhtLastBit);
      for (int k = 0; k <= dhtLastBit && k < 14; k++) Serial.printf(" %u", (unsigned)dhtLowUs[k]);
      Serial.print(" | HIGH:");
      for (int k = 0; k <= dhtLastBit && k < 14; k++) Serial.printf(" %u", (unsigned)dhtHighUs[k]);
      Serial.printf("[DHT] stage1_cho=%lu us, LOW_phan_hoi_dai=%lu us", (unsigned long)dhtS1us, (unsigned long)dhtS2us);
      Serial.println();
      Serial.print("[DHT] bits(HIGH>42=1):");
      for (int k = 0; k < 40; k++) { if (k % 8 == 0) Serial.print(" "); Serial.print(dhtHighUs[k] >= 150 ? "?" : (dhtHighUs[k] > 42 ? "1" : "0")); }
      Serial.printf(" | raw=%02X %02X %02X %02X %02X", dhtRaw[0], dhtRaw[1], dhtRaw[2], dhtRaw[3], dhtRaw[4]);
      Serial.println();
    }

    fanApply();
    if (fanMode == 0 && dhtOK && !isEmergencyStop) {
      if (dhtTemperature >= fanTempThreshold) {
        if (!fanRelayState) {
          fanRelayState = true;
          digitalWrite(PIN_RELAY_FAN, RELAY_FAN_ON);
          Serial.printf("[FAN] Nhiet do: %.1f°C >= Nguong %.1f°C -> BAT QUAT 12V!\n", dhtTemperature, fanTempThreshold);
          screenNeedsRedraw = true;
        }
      } else if (dhtTemperature <= (fanTempThreshold - 1.5f)) { // Hysteresis 1.5°C chống dao động bật/tắt liên tục
        if (fanRelayState) {
          fanRelayState = false;
          digitalWrite(PIN_RELAY_FAN, RELAY_FAN_OFF);
          Serial.printf("[FAN] Nhiet do ha xuong: %.1f°C <= %.1f°C -> TAT QUAT 12V!\n", dhtTemperature, fanTempThreshold - 1.5f);
          screenNeedsRedraw = true;
        }
      }
    }
  }

  // Định kỳ lưu góc motor và sản lượng Wh vào Flash Preferences (mỗi 5s nếu có thay đổi)
  if (millis() - lastPrefSave >= 5000) {
    lastPrefSave = millis();
    if (fabs(motor1Angle - lastSavedM1) >= 0.5f || fabs(motor2Angle - lastSavedM2) >= 0.5f) {
      prefs.putFloat("m1Angle", motor1Angle);
      prefs.putFloat("m2Angle", motor2Angle);
      lastSavedM1 = motor1Angle;
      lastSavedM2 = motor2Angle;
    }
    prefs.putFloat("pvWh", solarEnergyWh);
    prefs.putFloat("batWh", batteryEnergyWh);
    { time_t ts = time(nullptr); if (ts > 1700000000) prefs.putUInt("lastAlive", (uint32_t)ts); }   // mốc "còn sống" để biết lần mất nguồn dài bao lâu
  }

  // Đọc cảm biến INA219 và gửi WebSocket
  if (millis() - lastTelemetry >= 500) {
    lastTelemetry = millis();
    readINA219();
    sendState();
  }

  // Nhận lệnh điều khiển JSON qua Serial (cầu nối máy tính - pc_bridge.py)
  static String serialCmdBuf;
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (serialCmdBuf.length() > 0 && serialCmdBuf[0] == '{') { markLocalControl(); processCommand(serialCmdBuf); }
      serialCmdBuf = "";
    } else if (serialCmdBuf.length() < 200) {
      serialCmdBuf += c;
    }
  }

  // Xuất luồng dữ liệu thời gian thực (CSV 14 kênh) cho MATLAB / Simulink (chu kỳ 100ms - 10Hz)
  static unsigned long lastMatlabSerial = 0;
  if (millis() - lastMatlabSerial >= 100) {
    lastMatlabSerial = millis();
    Serial.printf("%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.1f,%.1f,%d,%d,%d,%d,%.1f,%.1f\n",
                  solarVoltage, solarCurrent, solarPower,
                  batteryVoltage, batteryCurrent, batteryPower,
                  motor1Angle, motor2Angle,
                  ldrTL, ldrTR, ldrBL, ldrBR,
                  dhtTemperature, dhtHumidity);
  }

  // Lấy mẫu dữ liệu đồ thị TFT mỗi 1 giây (Công suất W, Điện áp V, Dòng điện A)
  if (millis() - lastGraphSample >= 1000) {
    lastGraphSample = millis();
    if (graphHistoryCount < GRAPH_SAMPLES) {
      histPV_P[graphHistoryCount] = solarPower;
      histPV_V[graphHistoryCount] = solarVoltage;
      histPV_I[graphHistoryCount] = solarCurrent;
      histBat_P[graphHistoryCount] = batteryPower;
      histBat_V[graphHistoryCount] = batteryVoltage;
      histBat_I[graphHistoryCount] = batteryCurrent;
      graphHistoryCount++;
    } else {
      for (int i = 0; i < GRAPH_SAMPLES - 1; i++) {
        histPV_P[i] = histPV_P[i + 1];
        histPV_V[i] = histPV_V[i + 1];
        histPV_I[i] = histPV_I[i + 1];
        histBat_P[i] = histBat_P[i + 1];
        histBat_V[i] = histBat_V[i + 1];
        histBat_I[i] = histBat_I[i + 1];
      }
      histPV_P[GRAPH_SAMPLES - 1] = solarPower;
      histPV_V[GRAPH_SAMPLES - 1] = solarVoltage;
      histPV_I[GRAPH_SAMPLES - 1] = solarCurrent;
      histBat_P[GRAPH_SAMPLES - 1] = batteryPower;
      histBat_V[GRAPH_SAMPLES - 1] = batteryVoltage;
      histBat_I[GRAPH_SAMPLES - 1] = batteryCurrent;
    }

    if (currentScreen == SCREEN_GRAPH) {
      drawGraph();
    }
  }

  // Kiểm tra nút bấm vật lý rời (Restart)
  checkPhysicalButtons();

  // Ngủ màn hình TFT khi không thao tác (thời gian đặt trên web); chạm màn hình để thức
  if (isEmergencyStop && tftAsleep) tftWake();
  if (!tftAsleep && tftSleepMin > 0 && millis() - lastActivityMs > (unsigned long)tftSleepMin * 60000UL) {
    tftAsleep = true;
    digitalWrite(TFT_BL, LOW);
  }

  // Vẽ page mới hoặc cập nhật động giao diện TFT (bỏ qua khi đang ngủ)
  if (!tftAsleep) {
    if (screenNeedsRedraw) {
      drawCurrentScreen();
    }

    if (millis() - lastTftUpdate >= 400) {
      lastTftUpdate = millis();
      updateDynamicScreen();
    }
  }

  // Xử lý cảm ứng
  handleTFTTouch();
}
