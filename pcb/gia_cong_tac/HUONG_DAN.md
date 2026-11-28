# Giá công tắc hành trình V-153-1C25 trên thanh nhôm 2020

**In:** mở `gia_cong_tac_2020_PETG_0.4.3mf` (Anycubic Slicer Next) – đã đặt nằm nghiêng, **không cần support**.
PETG · đầu 0,4 · lớp 0,2 · 6 vòng thành · infill 100 % · đầu phun 240–245 °C · bàn 80 °C · quạt 20–30 %. ≈ 14 g.

## Kích thước
- Đế 24 × 36 × 5 mm, gờ 5,8 × 1,5 mm dưới đế khớp rãnh 2020 (giá không xoay).
- 2 lỗ **M5** Ø5,5 cách nhau 24 mm (bắt vít M5 + đai ốc T vào rãnh trên).
- Tấm đứng dày 6 mm, cao 49,8 mm trên mặt thanh, nằm ngang thanh; công tắc đứng dọc, đáy công tắc cao hơn đế 10 mm (chỗ cho đầu cốt). Rãnh lỗ trên được bao kín, còn 2,5 mm nhựa phía trên.
- 2 **rãnh M3** Ø3,4 dài ±4 mm để chỉnh điểm tác động + rãnh giữ đai ốc M3 ở mặt sau.
- 2 gân chống mặt sau (vát 45° để in không support).

## Kiểm tra trước khi in
Lỗ công tắc dựng theo kiểu **chéo**: cách 22,2 mm theo chiều dài thân và 10,3 mm theo chiều ngang
(nhìn mặt công tắc: lỗ trên bên phải, lỗ dưới bên trái – như ảnh). Dùng thước kẹp đo khoảng cách **ngang**
giữa tâm 2 lỗ; khác 10,3 mm thì sửa `HOLE_DX` trong `tao_gia_cong_tac.py`, chạy lại `python tao_gia_cong_tac.py`
rồi `python dong_goi.py`. Chiều dọc lệch vài mm thì rãnh trượt tự bù.

## Lắp
1. Thả 2 đai ốc T M5 vào rãnh trên của thanh, đặt giá (gờ vào rãnh), bắt 2 vít M5 × 10.
2. Thả 2 đai ốc M3 vào rãnh sau tấm đứng, bắt công tắc bằng 2 vít M3 × 16 từ mặt trước.
3. Trượt giá dọc thanh + trượt công tắc trong rãnh tới khi cần gạt tác động đúng điểm, rồi siết chặt.
