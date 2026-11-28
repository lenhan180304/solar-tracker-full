SOLAR TRACKER - ESP32 LOCAL WI-FI

1. Mở project bằng VS Code + PlatformIO.
2. Upload firmware.
3. PlatformIO -> Upload Filesystem Image để nạp thư mục data.
4. Mở Serial Monitor 115200.
5. Điện thoại kết nối Wi-Fi: SOLAR_TRACKER
6. Mật khẩu: 12345678
7. Mở http://192.168.4.1

Không MQTT, không cloud, không router.
ESP32 chạy Web Server + WebSocket trực tiếp.
INA219 đọc điện áp/dòng/công suất thật.
Driver NEMA17 chưa được khai báo chân vì cần biết driver cụ thể.
batteryVoltage hiện là giá trị mẫu.

SOLAR TRACKER ESP32 - EMBEDDED WEB

This version does NOT use LittleFS or data/index.html.
The web page is embedded directly in main.cpp.

Upload main.cpp to the ESP32.
No LittleFS upload is required.

Wi-Fi:
SSID: SOLAR_TRACKER
Password: 12345678
Web: http://192.168.4.1

Required Arduino libraries:
- Adafruit GFX Library
- Adafruit ILI9341
- XPT2046_Touchscreen
- Adafruit INA219
- ArduinoJson
- WebSockets
