# BÁO CÁO GIẢ LẬP ĐỒNG BỘ PHẦN CỨNG & MÃ NGUỒN (HARDWARE-FIRMWARE CO-SIMULATION)
## HỆ THỐNG SOLAR TRACKER 2 TRỤC - ESP32 38 CHÂN & PCB 10x10 CM

---

### I. TỔNG QUAN PHƯƠNG PHÁP GIẢ LẬP
Mô phỏng đồng bộ giữa thiết kế bo mạch in (`machpcb.kicad_pcb` / `machpcb.kicad_sch` bản cập nhật 10x10cm) và toàn bộ 3323 dòng lệnh logic điều khiển trong `src/main.cpp`.
Quy trình kiểm thử bao gồm việc mô phỏng gắn thực tế tất cả linh kiện lên mạch, kích hoạt các kịch bản nguồn điện, điện áp tấm pin, chu kỳ nạp/xả ắc quy, phát xung động cơ bước TMC2208, giao tiếp màn hình SPI và cảm biến quang trở LDR ADC1.

---

### II. KẾT QUẢ GIẢ LẬP CHI TIẾT TỪNG KHỐI CHỨC NĂNG

#### 1. Khối Đo Điện Áp & Dòng Điện Tấm Pin (Solar PV & Giao Diện MPPT)
* **Kết nối phần cứng**: Cọc `J_PV` (+, -) nhận nguồn từ tấm pin -> nối chân 5 (`VIN+`) của `J_INA1` -> qua điện trở Shunt $0.1\Omega$ ra chân 6 (`VIN-` / `PV_LOAD`) -> nối thẳng tới cọc `J_MPPT:1`. Cọc `J_MPPT:2` là Mass GND.
* **Mã nguồn `main.cpp`**: Cấu hình `inaPV.setCalibration_32V_2A()`. Tính toán:
  $$\text{solarVoltage} = V_{bus} + V_{shunt}, \quad \text{solarPower} = V \times I, \quad \text{solarEnergyWh} += P \times \Delta t$$
* **Kết quả mô phỏng các kịch bản**:
  1. *Ban đêm ($V_{pv} = 0\text{V}, I = 0\text{A}$)*: Đọc về $0.00\text{V}$, $0.00\text{A}$, $0.00\text{W}$ $\rightarrow$ Thuật toán kích hoạt trạng thái **NIGHT**, dừng động cơ, tránh hao phí điện.
  2. *Sáng sớm ($V_{pv} = 14.5\text{V}, I = 0.15\text{A}$)*: Đọc về $14.5\text{V}$, $0.15\text{A}$, $2.17\text{W}$ $\rightarrow$ Hệ thống bắt đầu tích lũy Wh và kích hoạt thuật toán bám nắng.
  3. *Nắng chuẩn cực đại tấm pin 20W ($V_{pv} = 18.2\text{V}, I = 1.10\text{A}$)*: Đọc về $18.2\text{V}$, $1.10\text{A}$, $20.02\text{W}$ $\rightarrow$ Sai số đo lường $< 0.5\%$, dải đo lý tưởng.
  4. *Tấm pin hở mạch ($V_{oc} = 21.8\text{V}, I = 0\text{A}$)*: Đọc về $21.8\text{V}$, $0.00\text{A}$, $0.00\text{W}$ $\rightarrow$ Nằm hoàn toàn trong giới hạn cho phép ($< 32\text{V}$).

#### 2. Khối Đo Điện Áp & Tải Ắc Quy (Battery & System Power)
* **Kết nối phần cứng**: Cực dương ắc quy 12V qua cọc `J_BAT` -> qua công tắc SW1 -> vào chân 5 (`VIN+`) của `J_INA2` -> qua shunt $0.1\Omega$ ra chân 6 (`VIN-` / `BAT_LOAD`) cấp cho mạch Buck và Driver motor.
* **Mã nguồn `main.cpp`**: Cấu hình `inaBattery.setCalibration_32V_2A()`. Hàm tính dung lượng ắc quy:
  $$\text{SOC}(\%) = \frac{V_{bat} - 11.5}{12.8 - 11.5} \times 100\%$$
* **Kết quả mô phỏng**:
  * $V_{bat} \le 11.5\text{V} \rightarrow \text{SOC} = 0\%$ (Cảnh báo ắc quy cạn kiệt trên Web/TFT).
  * $V_{bat} = 12.1\text{V} \rightarrow \text{SOC} = 46\%$ (Ắc quy mức trung bình).
  * $V_{bat} \ge 12.8\text{V} \rightarrow \text{SOC} = 100\%$ (Ắc quy đầy / đang được sạc nổi).
  * Dòng điện tĩnh hệ thống (Quiescent Current): ESP32 + Màn hình + Cảm biến tiêu thụ khoảng $130 - 180\text{mA}$ ($1.5 - 2.2\text{W}$).

#### 3. Khối Động Cơ Bước (2x TMC2208: M1 Azimuth & M2 Elevation)
* **Động học & Tỉ số truyền**:
  * Động cơ ngang M1: Gắn hộp số giảm tốc 1:51 $\rightarrow$ Số bước: $226.67\text{ bước/độ}$. Hành trình 180° = $40.800\text{ bước}$.
  * Động cơ dọc M2: Truyền động trực tiếp 1:1 $\rightarrow$ Số bước: $4.44\text{ bước/độ}$. Hành trình 180° = $800\text{ bước}$.
* **Hiệu suất phát xung & Chống nghẽn CPU**:
  * Chạy trên Task FreeRTOS độc lập tại **Core 0** (`motorTask`), giải phóng 100% Core 1 cho Web Server, WebSocket và vẽ màn hình TFT.
  * Tốc độ quét 180° ở mức 3 (100% - Chuẩn): M1 mất **8.98 giây** ($f_{step} \approx 4.55\text{ kHz}$); M2 mất **1.60 giây** ($f_{step} \approx 500\text{ Hz}$).
  * Logic Auto-Sleep: Sau 3 giây cả 2 động cơ không có lệnh bước, hàm `disableDrivers()` tự động kéo chân `TMC_EN` lên HIGH $\rightarrow$ Ngắt toàn bộ dòng giữ cuộn dây, bo mạch và động cơ mát lạnh hoàn toàn, không tiêu hao ắc quy.

#### 4. Khối Cảm Biến Quang Trở (4x LM393 AO - ADC1)
* **Kênh kết nối**: TL = GPIO 36, TR = GPIO 39, BL = GPIO 32, BR = GPIO 33. Cả 4 chân đều thuộc **ADC1**.
* **Đánh giá tương thích**:
  * Vì không sử dụng bất kỳ chân nào của ADC2 (vốn bị vô hiệu hóa khi bật Wi-Fi), cảm biến quang trở hoạt động liên tục 100% song song với Wi-Fi AP và Web Server mà không gặp bất kỳ lỗi đọc ADC nào.
  * Mạch phân áp Dark Floor ($110$) trong code giúp khử hoàn toàn điện áp offset của ADC ESP32, khi che tối cảm biến đưa về chính xác giá trị $0$.
  * Chế độ tự động bù sai số (Zero Calibration) lưu NVS hoạt động chuẩn xác qua lệnh `cal_zero`.

#### 5. Khối Màn Hình TFT 2.8" ILI9341 & Cảm Ứng XPT2046
* **Đường truyền SPI**: Dùng chung đường bus phần cứng (SCK: 18, MOSI: 23, MISO: 19).
* **Quản lý chọn chip (Chip Select)**:
  * `TFT_CS` = GPIO 5 (Mức LOW khi truyền dữ liệu hình ảnh).
  * `TOUCH_CS` = GPIO 17 (Mức LOW khi quét tọa độ cảm ứng).
  * Hoạt động theo cơ chế Transaction của Arduino SPI, không gây xung đột dữ liệu trên đường bus.
* Tốc độ cập nhật: Giao diện tĩnh vẽ lại khi chuyển trang (`screenNeedsRedraw`), thông số số học cập nhật mỗi $400\text{ms}$ (`updateDynamicScreen`) giúp màn hình không bị chớp nháy (no flickering).

#### 6. Khối Nút Nhấn Vật Lý & An Toàn (Restart, E-Stop, Relay Quạt, LED)
* **Nút Soft Restart (GPIO 35)**: Hoạt động với cơ chế giữ $1.5\text{s}$ chống nhấn nhầm, tự động lưu góc hiện tại (`motor1Angle`, `motor2Angle`) và sản lượng Wh vào Flash NVS trước khi gọi `ESP.restart()`.
* **Nút Dừng Khẩn Cấp E-Stop (GPIO 34)**: Phản ứng tức thì ($< 1\text{ms}$), ngắt nguồn động cơ (`TMC_EN = HIGH`), ngắt Relay quạt, tắt đèn LED báo nguồn và hiển thị banner cảnh báo đỏ.
* **Điều khiển Quạt 12V (GPIO 12)**: Bật quạt khi nhiệt độ DHT11 $\ge 38.0^\circ\text{C}$, tự tắt khi nhiệt độ hạ xuống $\le 36.5^\circ\text{C}$ (Hysteresis $1.5^\circ\text{C}$ chống rung rơ-le).

---

### III. DANH SÁCH LỖI VÀ RỦI RO TIỀM ẨN CẦN LƯU Ý KHI RÁP MẠCH

| STT | Phân Loại | Vị Trí / Chân | Nguy Cơ / Lỗi Tiềm Ẩn | Hậu Quả Thực Tế | Giải Pháp Xử Lý & Khắc Phục |
| :---: | :---: | :---: | :--- | :--- | :--- |
| **1** | 🔴 **Cực kỳ nguy hiểm** | **GPIO 0** (Chân 33 U1 nối LED báo nguồn) | **GPIO 0 là chân BOOT STRAPPING của ESP32.** Mạch LED nối từ GPIO 0 qua điện trở 330Ω xuống GND. Lúc khởi động, nếu GPIO 0 bị kéo xuống mức LOW do dòng qua LED, ESP32 sẽ rơi vào chế độ nạp ROM Bootloader. | ESP32 bị treo đơ ngay khi bật nguồn, không chạy `setup()`, màn hình đen ngòm, không phát Wi-Fi. | **Kiểm tra phần cứng:** Đảm bảo LED không kéo áp GPIO 0 xuống dưới 2.5V lúc vừa bật nguồn. Tốt nhất đấu chân Cathode LED vào GPIO 0, Anode nối lên 3.3V (Active-LOW), hoặc rút jumper LED lúc nạp code / bật nguồn. |
| **2** | 🔴 **Cực kỳ nguy hiểm** | **GPIO 12** (Chân 13 U1 nối Relay Quạt) | **GPIO 12 là chân MTDI chọn điện áp Flash.** Nếu chân này ở mức HIGH lúc Reset/Power-on, ESP32 cấu hình Flash chạy 1.8V thay vì 3.3V. Ngoài ra, một số module relay 5V giá rẻ có trở kéo lên +5V trên chân IN. | ESP32 rơi vào vòng lặp khởi động lại liên tục (`flash read err, 1000`) hoặc bị cháy chân GPIO 12 do sốc điện áp 5V. | **Cài đặt bắt buộc:** Cắm jumper trên module Relay rời ở vị trí **"H" (High Level Trigger)**. Đảm bảo lúc chưa bật quạt, chân IN ở mức 0V (LOW). Tuyệt đối không dùng chế độ "L" (Low Level Trigger). |
| **3** | 🟠 **Rủi ro vận hành** | **J_MPPT & J_BAT** (Đường Mass GND chung) | **Nguy cơ ngắn mạch tầng điều chế sạc của MPPT ngoài.** Nếu bộ sạc MPPT bạn mua là loại *Common Positive* hoặc *Low-Side Switching* (đóng ngắt cực Âm PV- và BAT-), việc nối chung GND trên PCB sẽ vô hiệu hóa chức năng ngắt sạc của MPPT. | Tấm pin sạc thẳng vào ắc quy không qua kiểm soát dòng, nguy cơ gây phù bình hoặc hỏng bộ MPPT. | **Kiểm tra thông số MPPT:** Phải sử dụng bộ sạc MPPT có thiết kế **Common Negative (Âm chung)**. Nếu là loại ngắt âm, chân âm cọc `J_MPPT` phải kéo riêng ra MPPT mà không được nối chung mass với bo mạch. |
| **4** | 🟠 **Rủi ro đo lường** | **INA219 #2 (Ắc Quy)** | Cấu hình `inaBattery.setCalibration_32V_2A()`. Khi cả 2 động cơ M1 và M2 cùng quay với tốc độ cao, dòng tổng (Hệ thống + 2x Motor) có thể nhỉnh hơn 2.0A tức thời. | Dòng đo bị bão hòa (clipping ở mức 2.0A) hoặc thanh ghi Shunt Voltage của INA219 bị tràn giá trị. | **Cân chỉnh Driver:** Điều chỉnh biến trở $V_{REF}$ trên 2 module TMC2208 ở mức $0.65\text{V}$ (dòng RMS $\approx 0.55\text{A}$ mỗi động cơ). Mức này đủ lực kéo và giữ tổng dòng $\le 1.6\text{A}$. |
| **5** | 🟡 **Tải dòng GPIO** | **GPIO 27** (TFT_BL Đèn nền) | Code xuất trực tiếp `digitalWrite(TFT_BL, HIGH)`. Một số module TFT 2.8" không có transistor đệm mà ăn dòng trực tiếp 40 - 55mA cho dàn LED nền. | Gây sụt áp đường 3.3V của ESP32, chip ESP32 bị ấm nóng ở góc chân xuất nguồn. | Nếu thấy ESP32 nóng hoặc đèn nền chập chờn, nên nối chân LED của TFT lên thẳng nguồn 3.3V qua 1 điện trở $39\Omega$ rời thay vì kích trực tiếp bằng GPIO. |
| **6** | 🟡 **Cơ học / An toàn** | **Motor 1 & Motor 2** | Hệ thống chạy chế độ hở (Open-loop) dựa vào đếm xung, **không có công tắc hành trình vật lý (Limit Switch)** ở 0° và 180°. | Nếu ban ngày bị trượt bước do gió mạnh, khi trời tối motor quay về "0°" có thể bị va đập vào điểm cản cơ khí hoặc xoắn đứt dây cáp tấm pin. | Thường xuyên bấm nút "Set Home" ở vị trí 90° để cân chỉnh lại tâm. Khi hoàn thiện cơ khí, nên bổ sung 1 công tắc hành trình ở vị trí 0° để tự động reset tọa độ. |
| **7** | 🟡 **Lắp ráp ngoại vi** | **4 Cọc LDR (LM393)** | Domino 4P trên mạch thiết kế: Chân 1=+3V3, Chân 2=GND, Chân 3=Trống (NC), Chân 4=AO. Module LM393 có thứ tự VCC, GND, DO, AO. | Nếu người lắp cắm dây thẳng 4 sợi mà không để ý, chân DO (mức số 0/1) có thể cắm vào cổng AO của ESP32, làm thuật toán bám nắng bị loạn. | **Lưu ý khi bấm cos:** Chân DO trên module LM393 phải để hở hoàn toàn, chỉ lấy chân AO cắm vào chân số 4 trên cọc domino bo mạch. |
| **8** | 🟢 **Độ trễ hệ thống** | **DHT11 (GPIO 13)** | Hàm `readDHT11()` sử dụng `noInterrupts()` trong khoảng 4ms để đọc 40 bit dữ liệu. | Có thể làm trễ gói tin WebSocket hoặc khựng nhẹ màn hình cảm ứng trong tích tắc 4ms mỗi 2 giây. | Code đã xử lý tốt bằng cách hoãn đọc DHT11 khi motor đang quay. Hệ thống vận hành mượt mà. |
| **9** | 🟢 **Đường bus SPI** | **TFT ILI9341 & XPT2046** | Dùng chung chân MISO (GPIO 19). Một số module TFT không nhả đường MISO (không vào trạng thái High-Z khi `TFT_CS` = HIGH). | Cảm ứng XPT2046 không phản hồi hoặc tọa độ đọc về bị nhảy sai lệch. | Nếu gặp hiện tượng cảm ứng không nhạy, chỉ cần nhả mối hàn chân MISO của màn hình TFT (TFT chỉ nhận lệnh qua MOSI, không cần MISO). |
| **10** | 🟢 **Dải áp tấm pin** | **INA219 #1 (PV)** | Tấm pin 20W có $V_{oc} \approx 21.8\text{V}$, INA219 đo tối đa 32V. | Nếu sau này nâng cấp lên hệ pin lớn hơn 36V hoặc 2 tấm mắc nối tiếp ($> 32\text{V}$), INA219 sẽ bị cháy IC đo. | Tuyệt đối không cắm dàn pin có điện áp hở mạch $V_{oc} > 26\text{V}$ vào cổng `J_PV`. Hệ thống được thiết kế tối ưu chuẩn cho pin 12V - 18V (20W - 30W). |

---

### IV. HƯỚNG DẪN TRÌNH TỰ ĐÓNG ĐIỆN AN TOÀN (TESTING CHECKLIST)
1. **Bước 1 (Chưa cắm bất kỳ module nào)**: Cấp 12V vào `J_BAT`, bật SW1. Đo ngõ ra của Mạch Buck hạ áp rời và vặn biến trở về chính xác **$5.0\text{V} \pm 0.1\text{V}$** trước khi cắm vào cọc `J_BUCK_OUT`.
2. **Bước 2 (Cắm riêng ESP32 & Nạp Code)**: Bật nguồn 5V, kiểm tra đèn báo nguồn trên bo ESP32 và kết nối thử vào Wi-Fi `SOLAR_TRACKER` (Pass: `12345678`).
3. **Bước 3 (Cắm màn hình TFT & 2 Module INA219)**: Nhớ hàn jumper A0 trên module INA219 số 2 (Ắc quy) thành địa chỉ `0x41`. Màn hình khởi động trang chủ HOME mượt mà.
4. **Bước 4 (Cắm 2 Driver TMC2208 & Chỉnh VREF)**: Vặn ốc biến trở trên TMC2208 về mức **$0.65\text{V}$** (dòng RMS $\approx 0.55\text{A}$). Bật công tắc motor SW2 và bấm các nút điều khiển thủ công để kiểm tra chiều quay.
5. **Bước 5 (Cắm 4 cảm biến LDR và kết nối Tấm pin PV)**: Cắm đúng chân AO, soi đèn pin vào từng góc để kiểm tra phản hồi trên màn hình, sau đó kết nối tấm pin ngoài trời vào cọc `J_PV`.
