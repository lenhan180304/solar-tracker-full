# Solar Tracker – Hybrid Local + Cloud

```
Điện thoại/PC ──(Wi-Fi SOLAR_TRACKER hoặc LAN nhà)──► ESP32  http://192.168.4.1  (không cần Internet)
                                                        │ MQTT over TLS :8883
                                                        ▼
                                               HiveMQ Cloud (broker)
                                                        │ MQTT over TLS
                                                        ▼
Điện thoại/PC ──(Internet, HTTPS/WSS)──► Cloud Backend (Render) ──► PostgreSQL (Neon)
```

## Các file

| File | Vai trò |
|---|---|
| `web/index.html` | **Giao diện duy nhất** cho cả LOCAL và CLOUD (sửa giao diện tại đây) |
| `tools/build_web.py` | Kiểm tra bảo toàn nút → sinh `src/web_ui.h` (gzip) + `cloud/public/index.html` |
| `src/cloud_link.h` | Wi-Fi Router (STA), MQTT/TLS, ACK, phân xử quyền điều khiển |
| `src/root_ca.h` | Chứng chỉ gốc ISRG Root X1 + DigiCert Global Root G2 |
| `src/main.cpp` | Chỉ thêm: route `/` mới, `/legacy` (giao diện cũ nguyên vẹn), `buildStateJson()`, `markLocalControl()` |
| `cloud/` | Backend Node.js (đăng nhập, phân quyền, lịch sử, nhật ký lệnh) |
| `tools/mock_esp32.py`, `tools/ui_button_test.mjs` | Giả lập ESP32 + kiểm thử tự động 29 nút (cũ vs mới) |
| `backup_before_cloud_*/` | Bản sao lưu trước khi nâng cấp |

**Sửa giao diện →** `python tools/build_web.py` → nạp firmware và deploy lại Cloud.

## Quy tắc an toàn đã cài đặt

| Quy tắc | Nơi thực thi |
|---|---|
| Cloud chỉ bấm từng bước ±10° (không có "giữ để quay") | Web + Backend + Firmware (3 lớp) |
| LOCAL ưu tiên: 30 s sau thao tác tại chỗ (web AP/LAN, TFT, Serial) lệnh Cloud bị từ chối `BUSY_LOCAL` | Firmware |
| `stop` và **bật** E-STOP luôn được chấp nhận từ mọi nguồn | Firmware + Backend |
| **Mở** E-STOP từ Cloud bị từ chối khi LOCAL đang giữ quyền | Firmware |
| Chỉ báo thành công khi ESP32 gửi ACK; quá 5 s → `TIMEOUT` | Backend + Web |
| Chống lặp: id lệnh duy nhất, ESP32 nhớ 16 id gần nhất | Backend + Firmware |
| Lệnh cũ hơn 10 s (theo NTP) bị bỏ `EXPIRED` | Firmware |
| Mỗi thiết bị chỉ 1 lệnh thường chờ ACK; 5 lệnh / 3 s / phiên | Backend |
| Quyền: `viewer` chỉ xem · `operator` điều khiển · `admin` + quản lý người dùng | Backend (kiểm tra lại từ DB mỗi lệnh) |
| Mọi lệnh Cloud (kể cả bị từ chối) được ghi nhật ký: thời gian, người, lệnh, kết quả, độ trễ, IP | Backend |
| Mất Internet/Cloud: thuật toán bám nắng và web LOCAL vẫn chạy | Task MQTT riêng trên Core 1, không chặn `loop()` |

## Triển khai (gói miễn phí)

### 1. HiveMQ Cloud (MQTT broker)
1. Đăng ký <https://console.hivemq.cloud> → tạo cluster **Serverless (Free)**.
2. Ghi lại *Cluster URL* (dạng `xxxx.s1.eu.hivemq.cloud`), cổng TLS **8883**.
3. *Access Management* → tạo 2 credential **khác nhau**:
   - `tracker01` (cho ESP32), mật khẩu mạnh.
   - `backend` (cho Backend), mật khẩu mạnh.

### 2. Neon (PostgreSQL)
Đăng ký <https://neon.tech> → tạo project → sao chép *connection string* (`postgresql://...?sslmode=require`).

### 3. Render (Backend + Website công khai)
1. Đưa thư mục dự án lên GitHub (repo **private**). `cloud/.gitignore` đã loại `.env`, `node_modules`.
2. <https://render.com> → **New → Web Service** → chọn repo.
   - Root Directory: `cloud` · Runtime: Node · Build: `npm install` · Start: `npm start` · Instance: **Free**.
3. *Environment* → khai báo các biến trong `cloud/.env.example` (JWT_SECRET, MQTT_URL, MQTT_USER=backend, MQTT_PASS, DEVICES, DATABASE_URL, ADMIN_USER, ADMIN_PASS).
4. Deploy → URL công khai dạng `https://<ten>.onrender.com`. Mở `/healthz` phải thấy `"mqtt":true,"db":"postgres"`.
5. Đăng nhập bằng ADMIN_USER/ADMIN_PASS → tab **Setting** → tạo tài khoản `operator`/`viewer`. Sau đó có thể xoá biến ADMIN_PASS.

> Render Free "ngủ" sau 15 phút không có truy cập (lần mở đầu chờ ~30–50 s, trong lúc ngủ không ghi lịch sử). Muốn chạy liên tục: tạo monitor miễn phí (UptimeRobot) gọi `https://<ten>.onrender.com/healthz` mỗi 5 phút.

### 4. Cấu hình ESP32 (qua trang LOCAL)
1. Nạp firmware (`pio run -t upload`). Kết nối Wi-Fi `SOLAR_TRACKER` → mở `http://192.168.4.1` → tab **SETTING**.
2. **Wi-Fi Router**: QUÉT → chọn SSID → mật khẩu → *LƯU & KẾT NỐI*. Chip `INTERNET CONNECTED` phải sáng xanh.
3. **Cloud**: KHÔNG cần nhập. Cấu hình (broker EMQX, Device ID, tài khoản MQTT, địa chỉ web) nhúng sẵn trong `src/cloud_defaults.h` (file chứa mật khẩu, không đưa lên GitHub). Sau khi vào Wi-Fi nhà, chip `CLOUD CONNECTED` tự sáng xanh sau ~20–30 s. Đổi cấu hình: sửa file đó, tăng `CLOUD_DEF_VERSION`, nạp lại firmware.
4. Quyền điều khiển LOCAL chỉ tính khi có thao tác **điều khiển thật** (web LOCAL `/cmd`, TFT: motor/AUTO/tốc độ/Home/hiệu chuẩn/quạt, Serial). Chuyển trang hay xem biểu đồ trên TFT không chặn lệnh Cloud.
4. Giao diện cũ vẫn mở được tại `http://192.168.4.1/legacy`.

## Lưu ý phần cứng (quan trọng)
- Firmware giữ công suất phát **2 dBm** như cũ (chống brownout). Ở mức này ESP32 phải ở **gần router** (vài mét). Nếu `rssi` < −80 dBm hoặc kết nối chập chờn: cải thiện nguồn 3V3 (tụ 470–1000 µF sát ESP32, LDO ≥ 800 mA) rồi mới tăng công suất — firmware **không** tự tăng.
- Khi ESP32 vào router, AP `SOLAR_TRACKER` chuyển sang cùng kênh với router → thiết bị đang nối AP có thể rớt 1–2 s rồi tự nối lại.
- Ở chế độ STA, web LOCAL (kể cả `/cmd`) cũng truy cập được từ **mạng LAN nhà** tại `http://<staIp>` (đúng yêu cầu "hoạt động trong LAN"). **Không** mở port-forward cổng 80 ra Internet.

## Kiểm thử

### Tự động (đã chạy, ĐẠT)
```
python tools/mock_esp32.py 8099
node tools/ui_button_test.mjs            # hoặc Code.exe với ELECTRON_RUN_AS_NODE=1
```
So sánh chuỗi lệnh của 29 nút (34 thao tác nhấn/giữ) giữa `/legacy` và `/`, kiểm tra 5 tab trên desktop 1366 px và mobile 390 px, lỗi JS, cuộn ngang.

### Trên phần cứng (cần thực hiện)
| # | Kịch bản | Kỳ vọng |
|---|---|---|
| 1 | Chỉ AP, không cấu hình Router | Mọi nút như trước; chip INTERNET/CLOUD xám |
| 2 | Bấm/giữ 4 nút motor trên web LOCAL | Nhấn ±10°, giữ quay liên tục, nhả dừng |
| 3 | Cấu hình Router + Cloud | Chip xanh; Serial in `[CLOUD] MQTT connected` |
| 4 | Cloud: bấm M1 ▶ | Toast "ESP32 đã xác nhận", góc +10°, nhật ký ghi OK |
| 5 | Thao tác TFT rồi bấm lệnh trên Cloud trong 30 s | Bị từ chối `BUSY_LOCAL`; STOP vẫn chạy |
| 6 | Cloud bật E-STOP; thử mở khi LOCAL vừa thao tác | Bật được; mở bị từ chối `ESTOP_LOCAL` |
| 7 | Rút dây WAN router khi AUTO | Tracking tiếp tục; web LOCAL bình thường; Cloud báo ESP32 OFFLINE ≤ 15 s |
| 8 | Tắt nguồn ESP32 khi đang bấm Cloud | Lệnh báo `OFFLINE`/`TIMEOUT`, không báo thành công |
| 9 | Cắm lại WAN / bật lại ESP32 | Tự kết nối lại (backoff 2 → 60 s), không cần reset |
| 10 | Tài khoản viewer | Mọi nút điều khiển bị khoá, vẫn xem dữ liệu |
| 11 | Đo xung STEP (oscilloscope/logic analyzer) khi MQTT kết nối | Không tăng jitter so với trước |
| 12 | Chạy liên tục 24 h | Không reset (Serial không có `rst:`), heap ổn định |

## Chế độ THẬT / MÔ PHỎNG (liên kết MATLAB)
- **THẬT** (mặc định): AUTO bám nắng bằng 4 LDR thật. **MÔ PHỎNG**: AUTO tắt, ESP32 nhận góc đích từ MATLAB (`m1_goto`/`m2_goto`).
- Chỉ bật/tắt tại thiết bị: TFT trang Home (nút `REAL` / `SIM`: chạm REAL = thoát ngay, **giữ 1 s** vào SIM) hoặc công tắc
  THẬT | MÔ PHỎNG trên web LOCAL. Cloud chỉ xem cờ `simMode`; lệnh `sim_*` và `*_goto` không có trong danh sách lệnh Cloud.
- Thanh tiêu đề TFT đổi sang cam ("SIMULATION") ở mọi trang khi đang mô phỏng. Watchdog: 10 s không có nhịp tim/goto từ MATLAB
  hoặc bật E-STOP thì tự về THẬT (AUTO như trước khi vào mô phỏng).
- MATLAB nối qua UDP cổng 4210 (telemetry ~10 lần/giây, lệnh `P`, `G1 <độ>`, `G2 <độ>`, `S`, `X`); xem `matlab_sim/ESP32Link.m`.
- Chẩn đoán I2C: `GET /api/i2c` (hoặc nút QUÉT I2C ở trang Thiết bị) quét 0x08–0x77, báo ACK của 0x40/0x41; firmware tự dò lại
  INA219 mỗi 5 s nếu chưa nhận được.
