# Mo phong Solar Tracker tren MATLAB (R2022b)

Chay: trong MATLAB `cd matlab_sim` roi go `SolarTrackerSim`.
Chay thu ca ngay khong can giao dien: `run_headless_test` (hoac `run_headless_test(az0, scale)`).

| File | Vai tro |
|---|---|
| `tracker_params.m` | Moi thong so: ty so 51:1 / 3.682:1, vi do, quy uoc goc, goc nghieng LDR, kich thuoc co khi |
| `tracker_step.m` | Bo dieu khien chuyen the tu `src/main.cpp` (LDR EMA, sai lech %, COARSE/FINE/HOLD, ramp STEP, ban dem, MPPT P&O) |
| `sun_position.m`, `sun_from_azel.m` | Gia lap mat troi theo gio/ngay/vi do hoac Az/El thu cong |
| `panel_axes.m`, `ideal_angles.m` | Hinh hoc: phap tuyen tam pin tu (M1, M2); goc ly tuong de so sanh |
| `SolarTrackerSim.m` | Giao dien 3D + do thi |
| `ESP32Link.m` | Lien ket MATLAB <-> ESP32 qua Wi-Fi: tu tim thiet bi, doc telemetry, gui lenh quay, tu noi lai |
| `tracker_init.m` | Trang thai ban dau cua bo dieu khien |
| `run_headless_test.m` | Chay thu ca ngay khong giao dien (script chay tay) |
| `compare_mppt.m` | So sanh P&O lien tuc va P&O do thua (script chay tay) |

## Gia thiet can doi chieu voi he thong that (sua trong `tracker_params.m`)
1. `az0 = 90`: khi M2 = 0 tam pin huong **Dong**; M2 tang = quay theo chieu kim dong ho. Dat lai theo huong thuc te cua khung.
2. M1 = 0 la tam NAM NGANG (HOME, giong thuc te), 90 la dung thang; M1 = 90 - do cao mat troi.
3. `sensorTiltDeg = 30`: 4 LDR nghieng ra ngoai 30 do so voi mat tam. Neu 4 cam bien nam phang tren mat tam thi khong co chenh lech sang va bo dieu khien khong the bam huong; gia tri nay quyet dinh do nhay (vung chet ~ +-4 do).
4. Kich thuoc tam pin 0.53 x 0.65 m (theo nhan 650x530 mm), chi anh huong hinh ve.

## Lien ket voi he thong that (nguon sang gia lap -> motor that quay theo)
1. Nap firmware moi (co lenh `m1_goto` / `m2_goto`, chi LOCAL; Cloud van chi duoc +-10 do).
2. May tinh cung mang voi ESP32: **Wi-Fi nha (router)** hoac Wi-Fi `SOLAR_TRACKER`. May tinh co the vua vao Internet vua noi ESP32, khong can doi sang mang `SOLAR_TRACKER`.
3. Trong `SolarTrackerSim`, khung "Ket noi he thong that" de san che do **Tu tim ESP32**: bam **KET NOI**, MATLAB phat goi UDP broadcast (cong 4210) va lay dia chi ESP32 tra loi (khoang 1-2 s, khong can biet IP). Doi sang noi khac / doi router thi bam KET NOI lai. Co the chon `SOLAR_TRACKER (IP co dinh)` hoac `Nhap IP thu cong`.
   - Mat lien lac > 3 s (Wi-Fi rot goi, doi IP): MATLAB tu noi lai moi 4 s (thu IP cu, roi tim lai trong mang). ESP32 van tu ve che do THAT neu mat lien lac > 10 s (an toan), khi do bat lai MO PHONG tren TFT / web.
   - Neu khong tim thay: kiem tra router khong bat "co lap thiet bi" (AP isolation), tuong lua cho phep UDP 4210.
   - Tu dong tat AUTO cua ESP32 (neu khong, LDR that se chong lai lenh tu MATLAB).
   - Goc mo phong duoc dong bo bang goc that luc ket noi (khong nhay dot ngot).
   - Motor that chi nhan lenh khi dang dung yen va lech > 2 do; toi da ~ 3 lenh/giay.
4. Tat nut hoac dong cua so: gui `stop` va tra AUTO ve trang thai truoc do. Nut **DUNG MOTOR** gui `stop` ngay.
5. Quy uoc goc that co the khac gia dinh: chinh `P.real.m1Offset/m1Sign/m2Offset/m2Sign` trong `tracker_params.m`.
   Thu lenh nho truoc va quan sat chieu quay.
Kiem thu khong can phan cung: `python tools/mock_esp32.py 8099` roi nhap IP `127.0.0.1:8099`.

