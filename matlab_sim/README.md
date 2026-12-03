# Mô hình Simulink Solar Tracker (MATLAB R2022b)

`SolarTracker_RealTime.slx` đọc số liệu **thật** từ ESP32 qua Wi-Fi (điện áp tấm pin, điện áp ắc quy, 4 cảm biến quang LDR),
chạy bộ điều khiển bám nắng giống firmware và tính ra góc quay của motor M1 (nghiêng) và M2 (xoay ngang).
Góc motor là góc do mô hình tính, mô hình **không** gửi lệnh xuống motor thật.

## Cách chạy
1. Cho máy tính cùng mạng với ESP32: Wi-Fi nhà (router) hoặc Wi-Fi `SOLAR_TRACKER`. Máy tính vẫn vào Internet bình thường; ESP32 được **tự tìm**, không cần biết IP.
2. Trong MATLAB mở thư mục `matlab_sim`. Mặc định tự tìm; muốn cố định IP thì gõ: `ESP32_IP = '192.168.1.5';` (hoặc `'auto'` để tự tìm lại).
3. Mở `SolarTracker_RealTime.slx`, bấm **Run**. Xem số trên các ô Display và đồ thị Scope.
   Khi Run, 5 cửa sổ đồ thị tự mở (hiện 60 s gần nhất): **điện áp PV và ắc quy**, **công suất PV và ắc quy (W)**, **4 cảm biến LDR (thang 0–1000, đã hiệu chuẩn bởi ESP32)**, **góc 2 động cơ M1/M2**, **sai lệch LDR (%)** kèm 4 đường ngưỡng ±3 % (giữ yên) và ±5 % (bám tinh).
4. Bấm **Stop**: dữ liệu nằm trong biến `du_lieu` và file `du_lieu_solar_tracker.csv` (mỗi 0,5 s một hàng).

`NaN` nghĩa là mất kết nối hoặc ESP32 không có cảm biến INA219. Khi không đo được điện áp tấm pin,
bộ điều khiển dùng độ sáng LDR để phân biệt ngày và đêm.

## Thư mục
| File | Vai trò |
|---|---|
| `SolarTracker_RealTime.slx` | Mô hình Simulink |
| `lib/tracker_config.m` | Thông số (tốc độ, gia tốc, giới hạn góc, ngưỡng sai lệch, ngày/đêm), lấy theo firmware |
| `lib/esp32_read.m` | Đọc `/api/data` của ESP32, chạy theo thời gian thực |
| `lib/tracker_controller.m` | Bộ điều khiển bám nắng: lọc LDR, tính sai lệch, chọn chế độ ngày/đêm, tính lệnh motor |
| `lib/save_log_csv.m` | Ghi file CSV khi bấm Stop |
| `lib/build_tracker_model.m` | Dựng lại file `.slx` từ đầu (chỉ khi cần) |
| `SolarTrackerSim.m` + `tracker_*.m`, `sun_*.m`, `ESP32Link.m`... | Chương trình mô phỏng MATLAB (mặt trời ảo, mô hình 3D), xem `README_SolarTrackerSim.md` |

Thư mục `slprj/` và file `.slxc` do MATLAB tự tạo khi chạy, xoá được.

## Thử không cần ESP32
Chạy ESP32 giả lập: `python tools/mock_esp32.py 8099`, rồi trong MATLAB gõ `ESP32_IP = '127.0.0.1:8099';` và bấm Run.
