% FILE: tracker_config.m  -  THONG SO cua mo hinh Simulink
%
%   Toc do, gia toc, gioi han goc, nguong sai lech, nguong ngay/dem cua mo hinh SolarTracker_RealTime (theo firmware).
%   Luu y: TRUNG LAP voi tracker_params.m (thong so cua mo phong MATLAB) - khi doi thong so phai sua ca hai.
%
%   Duoc dung boi: lib/tracker_controller.m, mo hinh SolarTracker_RealTime.slx
% ============================================================================
function TP = tracker_config()
% Thông số của mô hình SolarTracker_RealTime (lấy theo firmware ESP32 src/main.cpp).
% Mỗi thông số có 2 giá trị thì giá trị 1 cho motor M1 (nghiêng), giá trị 2 cho motor M2 (xoay ngang).

% ---- Thời gian ----
TP.dt     = 0.05;   % chu kỳ bộ điều khiển và motor (s) - như firmware 50 ms
TP.readDt = 0.5;    % chu kỳ đọc dữ liệu ESP32 qua Wi-Fi (s)

% ---- Truyền động: motor bước 1.8 độ, vi bước 1/8, hộp số 51:1 (M1) và 3.682:1 (M2) ----
buocMoiVong  = 360/1.8*8;                         % 1600 bước cho 1 vòng trục motor
TP.stepsPerDeg = buocMoiVong/360*[51.0; 3.682];  % số bước để trục ra quay 1 độ: [226.67; 16.36]

% ---- Giới hạn góc (độ) ----
TP.angleStart = [90; 90];    % góc lúc bắt đầu (ESP32 khởi động ở 90, 90)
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

% ---- Ngưỡng sai lệch ánh sáng (%) để chọn mức bám ----
TP.coarseEnter = 22;   % lệch > 22 %: bám THÔ (nhanh)
TP.coarseExit  = 18;   % lệch < 18 %: thoát bám thô
TP.fineEnter   = 5;    % lệch > 5 %: bám TINH (chậm)
TP.holdEnter   = 3;    % lệch <= 3 %: GIỮ YÊN

% ---- Cảm biến quang LDR ----
TP.ldrAlpha = 1.0;     % hệ số lọc (0..1): LDR nhận từ ESP32 đã được lọc EMA (alpha 0.2) nên ở đây không lọc thêm (1 = giữ nguyên)

% ---- Phát hiện ngày / đêm ----
TP.pvNight = 5;        % điện áp tấm pin < 5 V là tối
TP.pvDay   = 6;        % điện áp tấm pin >= 6 V là sáng
TP.ldrNight = 328;     % khi không đo được điện áp: LDR trung bình < 328 là tối
TP.ldrDay   = 532;     % ... > 532 là sáng
TP.nightConfirm = 5;   % tối liên tục 5 s mới coi là đêm
TP.dayConfirm   = 3;   % sáng liên tục 3 s mới coi là ngày
end
