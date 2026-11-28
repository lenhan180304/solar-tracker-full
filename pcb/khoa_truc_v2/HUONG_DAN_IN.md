# Khóa trục 8 mm – thanh 2040, bản 2 (gia cường)

| File | Dùng để |
|---|---|
| `khoa_truc_8mm_2040_v2_PETG_0.4.3mf` | **Mở file này** trong Anycubic Slicer Next / OrcaSlicer: đã gắn sẵn thông số in |
| `khoa_truc_8mm_2040_v2_nam_in.stl` | Hình dạng ở **tư thế in nằm** (cho phần mềm khác, ví dụ Cura) |
| `khoa_truc_8mm_2040_v2.stl` | Hình dạng ở tư thế lắp (đứng), để xem / chỉnh |
| `xem_3d.html` | Mở bằng trình duyệt để xoay xem 3D |
| `tao_khoa_truc_v2.py`, `tao_3mf.py` | Dựng lại STL / 3MF khi đổi kích thước |
| `xem_truoc.png` | Ảnh xem trước |

## Kích thước (lắp vừa như bản cũ)
- Mặt bích **70 × 40 mm** (cũ 44 × 40) kéo dài dọc thanh 2040, dày **12 mm** (cũ 10). 4 lỗ M5 Ø5,6 ở (±27, ±10):
  vẫn 2 hàng cách 20 mm trùng 2 rãnh 2040, chỉ cần trượt đai ốc T ra xa. Hốc mũ sâu 2 mm → **dùng lại vít M5 cũ**.
- Lỗ trục Ø8,2 xuyên suốt, tổng cao 60 mm.
- Thân ống **vuông 24 mm**, bo góc R2 (cũ tròn Ø18), thành mỏng nhất **7,9 mm** (cũ 4,9); lỗ insert khoan vào giữa mặt phẳng.
- **8 gân** dày 5,4 mm (4 giữa mặt ống + 4 ở góc), chân loe 9 mm; **2 gân dài** (dọc mặt bích 70 mm) cao **28 mm**, 6 gân còn lại cao 22 mm; cột vít M5 để trống cho lục giác.
- **4 lỗ insert M4 Ø5,6**: 2 hàng, mỗi hàng 2 lỗ đối diện, 2 hàng xoay 90°: **phía gân dài cao 40 mm**, **phía gân ngắn cao 28 mm** trên mặt bích (không gân nào che lỗ).

## Thông số in (đã có trong file 3MF, gắn cho chi tiết)
Độ dày lớp 0,2 · 6 vòng thành · 6 lớp đặc trên/dưới · infill 100 % Gyroid · sợi 0,45 mm ·
thành ngoài 45 mm/s · **support cây, chỉ bám từ bàn in** · brim 6 mm.

**In NẰM** (trục ống song song bàn in, mép dài 70 mm của mặt bích tựa xuống bàn): lớp in chạy dọc theo ống
nên chỗ nối ống – mặt bích chịu uốn tốt nhất (bản cũ in đứng nên gãy tách lớp đúng chỗ này).
Ống cách bàn ~8 mm nên cần support; lỗ trục Ø8,2 nằm ngang có thể hơi xệ ở đỉnh – doa lại bằng mũi khoan 8 mm.

## Phải tự chọn khi mở file (thuộc cấu hình máy / nhựa, không gắn theo chi tiết được)
1. **Máy in**: chọn đúng máy Anycubic của bạn, đầu **0,4 mm**.
2. **Nhựa**: PETG – đầu phun **240–245 °C**, bàn **80 °C**, quạt **20–30 %** (tắt 3 lớp đầu).
3. **Giữ nguyên tư thế nằm** như trong file (đã đặt sẵn giữa bàn in); không bấm "tự xoay hướng" (auto-orient).
4. Sấy PETG 65 °C 4–6 h nếu cuộn đã mở lâu; in chỗ kín gió.

Khối lượng ≈ **82 g PETG** (64,8 cm³, in đặc) + support.
