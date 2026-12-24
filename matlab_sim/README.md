# Mô hình Simulink Solar Tracker (MATLAB R2022b)

`SolarTracker_RealTime.slx` có **hai chế độ**, chọn bằng **nút bấm ngay trên sơ đồ** (không cần gõ lệnh):

| Nút | Chế độ | Mô hình làm gì |
|---|---|---|
| ▶ MÔ PHỎNG CẢ NGÀY: SO SÁNH 3 CÁCH | **MÔ PHỎNG vòng kín** | Mặt trời ngày 21/3 tại TP.HCM, từ 6h đến 18h, tua nhanh 60 lần: 1 s mô phỏng = 1 phút, còn bộ điều khiển và motor vẫn chạy đúng tốc độ thật. Tấm pin ảo tính 4 LDR và công suất từ góc motor. Chạy lần lượt 3 cách: tấm pin **cố định** (hướng Nam, nghiêng 10,8°), **chỉ LDR** (giai đoạn 1), **LDR + MPPT** (như firmware). Mỗi lần 720 s mô phỏng, cả 3 lần mất khoảng 20 s. |
| ▶ ESP32 THẬT | **ESP32 THẬT** | Đọc số liệu thật qua Wi-Fi (điện áp, công suất, 4 LDR, góc 2 motor thật) theo thời gian thực, bấm DỪNG để kết thúc. Mô hình **không** gửi lệnh xuống motor thật. |

Bộ điều khiển giống firmware:
- **Giai đoạn 1:** bám theo 4 LDR (COARSE / FINE / HOLD).
- **Giai đoạn 2:** khi cân bằng (|sai lệch| ≤ 3 % đủ 3 lần) thì chuyển sang MPPT P&O, dò thưa ±1°.
- Khi lệch > 5 % đủ 2 lần thì quay về giai đoạn 1.
- Ban đêm về tư thế đêm theo mùa.

## Cách chạy
1. Mở thư mục `matlab_sim` trong MATLAB, mở `SolarTracker_RealTime.slx`.
2. Bấm nút trên đầu sơ đồ:
   - **▶ MÔ PHỎNG CẢ NGÀY: SO SÁNH 3 CÁCH**: chạy xong hiện cửa sổ gồm:
     - Đồ thị công suất và góc lệch trong ngày của 3 cách.
     - Bảng: năng lượng (Wh), tỷ lệ so với lý tưởng, phần trăm hơn tấm cố định, góc lệch trung bình, số lần motor khởi động, thời gian motor chạy.
     - Kết quả lưu vào `so_sanh_ca_ngay.csv` và `so_sanh_ca_ngay.png` (biến `ket_qua_ngay`).
   - **▶ ESP32 THẬT**: máy tính phải cùng mạng với ESP32 (Wi-Fi nhà hoặc `SOLAR_TRACKER`), ESP32 được tự tìm.
     Muốn cố định IP thì gõ `ESP32_IP = '192.168.1.5';` trước khi chạy.
   - **■ DỪNG**: dừng lần chạy hiện tại.

   Dòng "Đang chọn" cho biết chế độ hiện tại. Nút Run trên thanh công cụ chạy **một lần** với chế độ đó (mô phỏng: LDR + MPPT).
3. Sơ đồ chính chỉ gồm luồng: nguồn dữ liệu → công tắc → bộ điều khiển → motor. **Nháy đúp** vào khối để xem bên trong:
   - "Đối tượng ảo": mặt trời + tấm pin.
   - "ESP32 thật".
   - "Bảng số liệu": các ô Display.
   - "Đồ thị và ghi dữ liệu".
4. Các cửa sổ đồ thị tự mở khi chạy:
   - Điện áp.
   - Công suất (kèm lý tưởng).
   - 4 LDR.
   - Góc M1/M2 (mô hình và thật).
   - Sai lệch LDR với ngưỡng ±3 % / ±5 %.
   - Giai đoạn và mức bám.
   - Góc lệch tia nắng – pháp tuyến.
5. Khi chạy một lần, dữ liệu lưu vào file `du_lieu_solar_tracker.csv` (và biến `du_lieu`):
   - Mỗi 0,5 s một hàng.
   - Các cột: `V_pv V_acquy LDR×4 | góc M1 M2 | chế độ, mức M1 M2 | sai lệch ×2 | góc lệch tia nắng, P lý tưởng | P_pv, góc M1 M2 thật`.

Ngày, giờ, hệ số tua nhanh và tư thế tấm cố định sửa trong `lib/tracker_config.m`: `TP.ngay`, `TP.gioDau`, `TP.gioCuoi`, `TP.tua`, `TP.gocCoDinh`.

**Giả thiết của mô phỏng:**
- Trời quang, chỉ có nắng trực xạ, cường độ `sin(độ cao)^0.35`.
- Tấm pin lý tưởng 20 W, chưa trừ điện năng motor tiêu thụ.
- 4 LDR giống nhau.

Vì vậy số năng lượng là ước tính so sánh giữa các cách, không phải số đo.

`NaN` nghĩa là không có giá trị:
- Ở chế độ ESP32: mất kết nối hoặc thiếu INA219.
- Góc thật khi mô phỏng.
- Góc lệch tia nắng khi đọc ESP32.

Khi không đo được điện áp tấm pin, bộ điều khiển dùng độ sáng LDR để phân biệt ngày và đêm.

## Thư mục
| File | Vai trò |
|---|---|
| `SolarTracker_RealTime.slx` | Mô hình Simulink |
| `lib/tracker_config.m` | Thông số (tốc độ, ngưỡng, giai đoạn 2 MPPT, hình học tấm pin, ngày mô phỏng), lấy theo firmware |
| `lib/nguon_sang_ao.m` | Mặt trời ảo: vị trí theo vĩ độ, ngày, giờ (tua nhanh) |
| `lib/tam_pin_ao.m` | Tấm pin ảo: 4 LDR (nhiễu, lọc như ESP32) và công suất P = Pmax·G·cos(góc tới) |
| `lib/esp32_read.m` | Đọc `/api/data` của ESP32 theo thời gian thực (chỉ ở chế độ ESP32 thật) |
| `lib/tracker_controller.m` | Bộ điều khiển: giai đoạn 1 LDR → giai đoạn 2 MPPT, ngày/đêm, lệnh motor; chế độ so sánh cố định / chỉ LDR |
| `lib/so_sanh_ca_ngay.m` | Chạy 3 cách điều khiển trong cả ngày và vẽ so sánh |
| `lib/save_log_csv.m` | Ghi file CSV khi dừng |
| `lib/chon_nguon.m`, `lib/dat_trang_thai.m` | Xử lý nút chọn chế độ và dòng trạng thái trên sơ đồ |
| `lib/build_tracker_model.m` | Dựng lại file `.slx` từ đầu (chỉ khi cần) |
| `SolarTrackerSim.m` + `tracker_*.m`, `sun_*.m`, `ESP32Link.m`... | Chương trình mô phỏng MATLAB (mặt trời theo ngày, mô hình 3D), xem `README_SolarTrackerSim.md` |

Thư mục `slprj/` và file `.slxc` do MATLAB tự tạo khi chạy, xoá được.

## Thử chế độ ESP32 không cần thiết bị
Chạy ESP32 giả lập: `python tools/mock_esp32.py 8099`, rồi trong MATLAB gõ `ESP32_IP = '127.0.0.1:8099';` rồi bấm **ESP32 THẬT**.
