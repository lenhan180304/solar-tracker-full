# Giá công tắc hành trình V-153-1C25 trên thanh 2020 – BẢN 3: công tắc KHÔNG CẦN ỐC, chỉnh được chiều cao

Đế bắt vào thanh nhôm bằng **2 vít M5 + đai ốc T** (bạn có sẵn); công tắc giữ bằng khay rãnh trượt – **không cần vít M3**.

**In:** mở `gia_cong_tac_v3_PETG_0.4.3mf` (Anycubic Slicer Next) – 2 chi tiết, đã đặt sẵn tư thế, **không cần support**.
PETG · đầu 0,4 · lớp 0,2 · 6 vòng thành · infill 100 % · đầu phun 240–245 °C · bàn 80 °C · quạt 20–30 %. Tổng ≈ 16 g.

## 2 chi tiết
1. **Đế + cột răng** (xám, in đứng): đế 24 × 47 × 5 mm, 2 lỗ M5 Ø5,5 ở phía sau cột (cách nhau 10 mm),
   khoét trống phía trước cho chân công tắc + dây thả xuống rãnh. Cột cao 40 mm, thanh răng dài 20 mm (9 răng, bước 2,5 mm).
2. **Con trượt + khay** (xanh): lồng vào cột, **lẫy lò xo** bập vào răng; khay giữ công tắc kiểu **rãnh trượt**.

## Lắp
1. **Đế lên thanh:** thả 2 đai ốc T M5 vào rãnh trên, đặt đế, bắt 2 vít **M5 × 8–10**. Nới vít để trượt đế dọc thanh khi cần.
2. **Công tắc vào khay:** luồn công tắc **ngang từ phía cần gạt** vào rãnh (đáy tì lên 2 dải sàn, mặt trước nằm sau
   2 mí), đẩy tới khi chạm chặn đầu bên kia. Chân cắm thả xuống khe giữa 2 dải sàn.
   Lực gạt cần đẩy công tắc ép vào chặn, không làm tuột ra.
3. **Con trượt vào cột:** luồn con trượt từ đỉnh cột xuống (đỉnh cột có vát để dễ luồn).
4. **Chỉnh chiều cao:** **bóp tai lẫy** (vấu nhô ra ở hông con trượt) rồi kéo lên / ấn xuống; thả tay là lẫy bập
   vào răng gần nhất. 9 nấc × 2,5 mm (hành trình 20 mm). Ấn mạnh cũng nhảy được từng nấc không cần bóp.

## Lưu ý
- Độ khít con trượt – cột (khe 0,25 mm mỗi bên) và độ cứng lẫy tùy máy in: lỏng/chặt quá thì báo để chỉnh `SL_CL`, `FIN_T`.
- Khay dựng theo thân công tắc chuẩn 27,8 × 15,9 × 10,3 mm (không phụ thuộc vị trí 2 lỗ vít).
- Sửa kích thước: đổi số trong `tao_gia_cong_tac_v3.py`, chạy `python tao_gia_cong_tac_v3.py` rồi `python dong_goi_v3.py`.
