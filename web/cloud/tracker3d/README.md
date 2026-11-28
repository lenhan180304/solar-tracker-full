# Mô hình 3D trang Tổng quan (Cloud)

Nguồn: `solar-tracker-3d.zip` (Three.js 0.169.0). Mô hình quay theo góc motor THẬT do ESP32 gửi lên Cloud (2 s/bản tin):

| Dữ liệu ESP32 | Trục | Mô hình |
|---|---|---|
| `motor1Angle` (M1) | trục ngang, nghiêng tấm pin; 90° = nằm ngang; chỉ quay 20°–160° (tổng 140°) | `elevation` |
| `motor2Angle` (M2) | trục đứng, xoay cả khung | `azimuth` |

Tốc độ quay trên mô hình ≈ motor thật (M1 15°/s, M2 60°/s), theo đồng hồ thật kể cả khi máy yếu, ít khung hình.
Lần đầu nhận dữ liệu thì đặt thẳng vào góc thật. Nếu mô hình quay ngược chiều máy thật: đổi `azimuthSign` / `elevationSign` = -1 trong `src/config.ts`.

## Khung trên mô hình (theo khung thật, 27/11/2026)
- Thanh ngang dưới 2040 nằm dẹt dọc trục, khóa trục 8 mm **bản 2** (`models/khoa_truc_8mm_2040_v2.stl`: mặt bích 70 × 40 × 12, ống vuông 24, cao 60) bắt dưới thanh.
- 2 thanh đứng **2040 dài 20 cm** (trước là 2020 dài 25 cm), mặt 40 ngang trục (trùng bề rộng 40 của thanh ngang dưới), dày 20 dọc trục, đứng ngoài 2 đầu thanh ngang; chân nối bằng **2 ke góc chìm** (mỗi bên 1), đỉnh nối với thanh 2060 15 cm bằng **2 ke góc đúc** đặt cạnh nhau ở mặt 40 phía ngoài.

## Dựng lại `web/cloud/tracker3d.js` sau khi sửa `src/`
```
cd web/cloud/tracker3d
npm install
npm run build
cd ../../.. && python tools/build_web.py      # chép tracker3d.js + models/*.stl vào cloud/public
```
`src/cloud.ts` bọc hàm `render(d)` của giao diện gốc (không đổi logic gốc). Gỡ lỗi trong Console: `tracker3d.getCurrent()`.
