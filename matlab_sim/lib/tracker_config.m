% FILE: tracker_config.m  -  THONG SO cua mo hinh Simulink
%
%   Toc do, gia toc, gioi han goc, nguong sai lech, MPPT, nguong ngay/dem (theo firmware) va kich ban mo phong
%   cua mo hinh SolarTracker_RealTime.
%   Luu y: TRUNG LAP voi tracker_params.m (thong so cua mo phong MATLAB) - khi doi thong so phai sua ca hai.
%
%   Duoc dung boi: lib/tracker_controller.m, lib/nguon_sang_ao.m, lib/tam_pin_ao.m, mo hinh SolarTracker_RealTime.slx
% ============================================================================
function TP = tracker_config(nguon, cachDK)
% Thông số của mô hình SolarTracker_RealTime (lấy theo firmware ESP32 src/main.cpp).
% Mỗi thông số có 2 giá trị thì giá trị 1 cho motor M1 (nghiêng), giá trị 2 cho motor M2 (xoay ngang).
%   nguon : 1 = MÔ PHỎNG (nguồn sáng ảo + tấm pin ảo, vòng kín), 2 = ESP32 THẬT (đọc số liệu qua Wi-Fi)
%   cachDK: cách điều khiển 1 = tấm pin CỐ ĐỊNH, 2 = CHỈ LDR (giai đoạn 1), 3 = LDR + MPPT (như firmware)
if nargin < 1 || isempty(nguon), nguon = 1; end
if nargin < 2 || isempty(cachDK), cachDK = 3; end
TP.nguon = nguon; TP.cachDK = cachDK;

% ---- Thời gian ----
TP.dt     = 0.05;   % chu kỳ bộ điều khiển và motor (s) - như firmware 50 ms
TP.readDt = 0.5;    % chu kỳ đọc dữ liệu ESP32 qua Wi-Fi (s)
if nguon == 1
    TP.tStop = 720;  TP.logDt = 0.5;    % mô phỏng cả ngày 6h-18h tua nhanh 60 lần = 720 s, ghi mỗi 0,5 s (= 30 s thật)
else
    TP.tStop = inf;  TP.logDt = 0.5;    % thiết bị thật: chạy theo thời gian thực tới khi bấm Stop
end

% ---- Truyền động: motor bước 1.8 độ, vi bước 1/8, hộp số 51:1 (M1) và 3.682:1 (M2) ----
buocMoiVong  = 360/1.8*8;                         % 1600 bước cho 1 vòng trục motor
TP.stepsPerDeg = buocMoiVong/360*[51.0; 3.682];  % số bước để trục ra quay 1 độ: [226.67; 16.36]

% ---- Giới hạn góc (độ) ----
TP.angleStart = [90; 90];    % góc lúc bắt đầu (ESP32 khởi động ở 90, 90; tấm pin nằm ngang)
TP.angleMin   = [0; 0];      % giới hạn cơ khí
TP.angleMax   = [180; 180];
TP.autoMin    = [20; 0];     % giới hạn khi bám nắng tự động: M1 20°..160°, M2 0°..180° (giống firmware)
TP.autoMax    = [160; 180];
TP.slowZone   = [10; 10];    % cách giới hạn tự động bao nhiêu độ thì chạy chậm lại

% ---- Tốc độ motor (tần số xung STEP, Hz = bước/giây) ----
TP.k       = [42.0; 14.4];   % tần số = k x sai lệch (%)
TP.fMin    = [300; 150];     % tần số nhỏ nhất
TP.fMax    = [3360; 1020];   % tần số lớn nhất
TP.accel   = [2400; 840];    % gia tốc: mỗi giây tăng/giảm tối đa bao nhiêu Hz
TP.revFreq = [20; 15];       % phải chậm hơn mức này mới được đảo chiều

% ---- Giai đoạn 1: ngưỡng sai lệch ánh sáng (%) để chọn mức bám ----
TP.coarseEnter = 22;   % lệch > 22 %: bám THÔ (nhanh)
TP.coarseExit  = 18;   % lệch < 18 %: thoát bám thô
TP.fineEnter   = 5;    % lệch > 5 %: bám TINH (chậm)
TP.holdEnter   = 3;    % lệch <= 3 %: GIỮ YÊN

% ---- Chuyển giai đoạn (như firmware) ----
TP.stage2Enter  = 3;   % cả 2 trục HOLD và |E1|, |E2| <= 3 % ...
TP.stage2Checks = 3;   % ... đủ 3 lần kiểm tra liên tiếp -> vào giai đoạn 2 (MPPT)
TP.stage2Exit   = 5;   % |E1| hoặc |E2| > 5 % ...
TP.exitChecks   = 2;   % ... đủ 2 lần liên tiếp -> quay về giai đoạn 1

% ---- Giai đoạn 2: MPPT P&O dò thưa theo góc (như firmware) ----
TP.probeDeg    = 1.0;          % mỗi lần dò thử 1 trục ±1°
TP.probeEvery  = 30;           % chu kỳ dò khi công suất ổn định (s)
TP.probeFirst  = 3;            % lần dò đầu tiên sau khi vào giai đoạn 2 (s)
TP.probeSettle = 1.5;          % chờ ổn định sau khi quay rồi mới đo (s)
TP.probeGain   = 0.01;         % công suất tăng >= 1 % thì giữ vị trí mới
TP.probeDrop   = 0.04;         % công suất giảm >= 4 % thì dò lại sớm
TP.probeMaxExc = 3.0;          % không lệch quá ±3° so với góc neo
TP.probeClimb  = 5;            % dò tiếp cùng chiều tối đa 5 lần
TP.mpptPmin    = 0.10;         % công suất < 0,10 W thì chỉ giữ vị trí
TP.fMppt       = [500; 200];   % tần số quay khi dò (Hz)

% ---- Cảm biến quang LDR ----
TP.ldrAlpha = 1.0;     % hệ số lọc trong bộ điều khiển: LDR (ESP32 thật hoặc tấm pin ảo) đã được lọc EMA nên không lọc thêm

% ---- Phát hiện ngày / đêm ----
TP.pvNight = 5;        % điện áp tấm pin < 5 V là tối
TP.pvDay   = 6;        % điện áp tấm pin >= 6 V là sáng
TP.ldrNight = 328;     % khi không đo được điện áp: LDR trung bình < 328 là tối
TP.ldrDay   = 532;     % ... > 532 là sáng
TP.nightConfirm = 5;   % tối liên tục 5 s mới coi là đêm
TP.dayConfirm   = 3;   % sáng liên tục 3 s mới coi là ngày

% ---- Tư thế đêm / đón nắng sáng: chọn theo mùa giống firmware (nightFacesSouth) ----
TP.lat = 10.8;                                          % vĩ độ (TP.HCM)
doy = day(datetime('now'), 'dayofyear');
if nguon == 1, doy = 80; end                                % mô phỏng: ngày 21/3 (TP.ngay bên dưới)
TP.nightSouth = 23.45*sind(360/365*(284 + doy)) < TP.lat;   % mặt trời trưa ở phía Nam
if TP.nightSouth, TP.nightHome = [160; 180]; else, TP.nightHome = [20; 0]; end

% ---- MÔ PHỎNG: hình học khung + tấm pin ảo (giống tracker_params.m / panel_axes.m) ----
TP.az0        = 90;    % M2 = 0 -> tấm hướng Đông
TP.m2Sign     = -1;    % M2 tăng = xoay ngược chiều kim đồng hồ (nhìn từ trên): Đông -> Bắc -> Tây
TP.m1Zero     = 90;    % M1 = 90: tấm pin nằm ngang
TP.sensorTilt = 30;    % mỗi LDR nghiêng ra ngoài 30° so với mặt tấm
TP.ldrNoise   = 5;     % nhiễu LDR (thang 0-1000)
TP.ldrEma     = 0.2;   % ESP32 lọc EMA alpha = 0.2 -> tấm pin ảo lọc giống vậy
TP.pmax       = 20;    % công suất tấm pin 20 W (450 x 350 mm)
TP.pNoise     = 0.01;  % nhiễu đo công suất INA219 (W)

% ---- MÔ PHỎNG CẢ NGÀY: mặt trời theo quỹ đạo thật, tua nhanh ----
TP.ngay    = 80;      % ngày trong năm (80 = 21/3, xuân phân)
TP.gioDau  = 6;       % 6:00 ...
TP.gioCuoi = 18;      % ... đến 18:00
TP.tua     = 60;      % tua nhanh 60 lần: 1 s mô phỏng = 1 phút thật (bộ điều khiển, motor vẫn chạy đúng tốc độ thật)
TP.gocCoDinh = [90 + TP.lat; 90];   % tấm pin cố định: hướng Nam, nghiêng bằng vĩ độ (cách lắp cố định thông thường)
if nguon == 1
    TP.tStop = (TP.gioCuoi - TP.gioDau)*3600/TP.tua;                      % 720 s mô phỏng
    TP.angleStart = TP.nightHome;                                         % sáng sớm: tấm ở tư thế đón nắng
    if cachDK == 1, TP.angleStart = TP.gocCoDinh; end
end
end
