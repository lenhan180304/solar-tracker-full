# Solar Tracker 2 trục – toàn bộ đồ án (riêng tư)

Bản đồng bộ từ thư mục làm việc `solar_dashboard_demo` bằng `tools/sync_full_repo.py`.

| Thư mục | Nội dung |
|---|---|
| `src/` | Firmware ESP32 (PlatformIO): `main.cpp`, `cloud_link.h` (MQTT/Cloud), `web_ui.h` (web LOCAL, sinh từ `web/index.html`) |
| `web/` | Giao diện web LOCAL (`index.html`) và Cloud (`web/cloud/`, mô hình 3D `tracker3d/`) |
| `cloud/` | Server Cloud Node.js (triển khai trên Render, repo riêng `solar-tracker`) |
| `tools/` | Build web (`build_web.py`, `build_cloud.py`), ESP32 giả lập (`mock_esp32.py`), kiểm thử giao diện |
| `matlab_sim/`, `mppt_v2.slx` | Mô phỏng MATLAB/Simulink bám nắng và MPPT |
| `pcb/`, `cad/`, `khung3d/` | Mạch in KiCad, chi tiết in 3D (khóa trục, giá công tắc…), khung nhôm |
| `wiring_diagram/` | Sơ đồ đấu dây |

## Build firmware
1. Chép `src/cloud_defaults.example.h` thành `src/cloud_defaults.h` và điền thông tin MQTT thật
   (file này bị `.gitignore` chặn, KHÔNG đưa lên Git).
2. `pio run` (nạp: `pio run -t upload`).

## Cập nhật repo này từ máy làm việc
```
cd solar_dashboard_demo
python tools/sync_full_repo.py
cd ../solar-tracker-full
git add -A && git commit -m "Cap nhat" && git push
```
