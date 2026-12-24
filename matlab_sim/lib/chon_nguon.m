% FILE: chon_nguon.m  -  CHON NGUON DU LIEU (nut bam tren so do Simulink)
%
%   Dat NGUON (1 = mo phong, 2 = ESP32 that), nap lai thong so TP, cap nhat dong trang thai tren so do va (tuy chon) bat dau chay.
%
%   Duoc dung boi: mo hinh SolarTracker_RealTime.slx (nut "CHAY MO PHONG", "CHAY ESP32 THAT", PostLoadFcn)
% ============================================================================
function chon_nguon(n, chay)
mdl = 'SolarTracker_RealTime';
if nargin < 2, chay = false; end
if ~bdIsLoaded(mdl), return, end
if ~strcmp(get_param(mdl, 'SimulationStatus'), 'stopped')
    if chay, warndlg('Mô hình đang chạy. Bấm DỪNG trước rồi chọn lại.', 'Solar Tracker'); end
    return
end
if evalin('base', 'exist(''DANG_SO_SANH'', ''var'') && DANG_SO_SANH')
    if chay, warndlg('Đang chạy so sánh cả ngày. Bấm DỪNG trước.', 'Solar Tracker'); end
    return
end
if ~(isequal(n, 1) || isequal(n, 2)), n = 1; end
assignin('base', 'NGUON', n); assignin('base', 'CACH_DK', 3);
evalin('base', 'TP = tracker_config(NGUON, CACH_DK);');

% Dòng trạng thái trên sơ đồ
ten = {'MÔ PHỎNG cả ngày (LDR + MPPT)', 'ESP32 THẬT (bấm DỪNG để kết thúc)'};
mau = {'[0.75 0.92 0.75]', '[0.70 0.85 1.00]'};
dat_trang_thai(['Đang chọn: ' ten{n}], mau{n});

if chay
    set_param(mdl, 'StopTime', 'TP.tStop');
    set_param(mdl, 'SimulationCommand', 'start');
end
end
