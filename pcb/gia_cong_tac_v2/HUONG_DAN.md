# Giá công tắc hành trình V-153-1C25 trên thanh 2020 – BẢN 2 (hạ thấp, đứng ngay trên rãnh)

**In:** mở `gia_cong_tac_2020_v2_PETG_0.4.3mf` (Anycubic Slicer Next) – đã đặt nằm nghiêng, **không cần support**.
PETG · đầu 0,4 · lớp 0,2 · 6 vòng thành · infill 100 % · đầu phun 240–245 °C · bàn 80 °C. ≈ 11 g.

## Khác bản 1
| | Bản 1 | Bản 2 |
|---|---|---|
| Đáy công tắc cách mặt thanh | 15 mm | **2 mm** – chân cắm thả xuống lòng rãnh |
| Chiều cao giá | 46 mm | **36 mm** |
| Đế + 2 vít M5 | dưới công tắc, 2 bên tấm đứng | **phía sau** tấm đứng (phía trước để trống cho chân cắm, dây) |
| Lỗ M3 | 2 rãnh ±4 mm | lỗ dưới tròn, lỗ trên rãnh ±2 mm (bù sai số) |
| Chỉnh điểm tác động | trượt công tắc trong rãnh | **trượt cả giá dọc thanh** (đai ốc T) |

## Kích thước
- Rộng 24 mm (ngang thanh), dài 36 mm (dọc thanh), tấm đứng dày 6 mm cao 34,8 mm trên mặt thanh.
- 2 lỗ **M5** Ø5,5 phía sau, cách tấm đứng 14 và 25 mm; gờ 5,8 × 1,5 mm khớp rãnh.
- Lỗ công tắc chéo 22,2 mm (dọc thân) × 10,3 mm (ngang thân); hốc trên đế ngay sau lỗ dưới để thả đai ốc M3.

## Lắp
1. Thả 2 đai ốc T M5 vào rãnh trên, đặt giá (gờ vào rãnh), bắt 2 vít **M5 × 10** ở phía sau.
2. Hàn / cắm dây vào chân công tắc, cho chân + dây đi xuống lòng rãnh.
3. Thả đai ốc M3 vào rãnh sau lỗ trên và hốc sau lỗ dưới; bắt công tắc bằng 2 vít **M3 × 16** từ mặt trước.
4. Nới vít M5, trượt cả giá dọc thanh tới đúng điểm tác động rồi siết.

**Đo trước khi in:** khoảng cách **ngang** giữa tâm 2 lỗ công tắc (đang dựng 10,3 mm). Khác thì sửa `HOLE_DX`
trong `tao_gia_cong_tac_v2.py`, chạy lại `python tao_gia_cong_tac_v2.py` rồi `python dong_goi_v2.py`.
