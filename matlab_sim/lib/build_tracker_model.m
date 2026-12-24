% FILE: build_tracker_model.m  -  DUNG LAI file SolarTracker_RealTime.slx
%
%   Script/ham tao mo hinh Simulink tu dau bang code (chi can chay khi muon tao lai file .slx).
%   Mo hinh co 2 nguon du lieu: 1 = MO PHONG (nguon sang ao + tam pin ao, vong kin), 2 = ESP32 THAT (doc qua Wi-Fi).
%
%   Duoc dung boi: khong ai (chay tay)
% ============================================================================
function build_tracker_model()
% Dựng lại file SolarTracker_RealTime.slx từ đầu (chỉ cần chạy khi muốn tạo lại mô hình).

mdl  = 'SolarTracker_RealTime';
root = fileparts(fileparts(mfilename('fullpath')));      % thư mục matlab_sim (cha của lib/)
file = fullfile(root, [mdl '.slx']);
if bdIsLoaded(mdl), close_system(mdl, 0); end
if exist(file, 'file'), delete(file); end

% Lệnh chạy khi mở / bắt đầu mô hình: thêm lib/ vào path, chọn nguồn (NGUON), nạp thông số TP, đặt IP mặc định (auto)
init = ['p = fileparts(which(''' mdl '.slx'')); if isempty(p), try, p = fileparts(get_param(''' mdl ''', ''FileName'')); catch, p = pwd; end, end; ' ...
        'if exist(fullfile(p, ''lib''), ''dir''), addpath(fullfile(p, ''lib'')); end; clear p; ' ...
        'if ~exist(''NGUON'', ''var''), NGUON = 1; end; ' ...
        'if ~exist(''CACH_DK'', ''var''), CACH_DK = 3; end; TP = tracker_config(NGUON, CACH_DK); ' ...       % 1 = mô phỏng, 2 = ESP32 thật
        'if ~exist(''ESP32_IP'', ''var'') || strcmp(ESP32_IP, ''192.168.4.1''), ESP32_IP = ''auto''; end'];
evalin('base', init);

% ---- Tạo mô hình, bước tính cố định 0.05 s ----
new_system(mdl); load_system('simulink');
set_param(mdl, 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', 'TP.dt', 'StopTime', 'TP.tStop', ...
    'PreLoadFcn', init, ...
    'InitFcn', [init '; clear esp32_read nguon_sang_ao tam_pin_ao tracker_controller'], ...   % reset trạng thái mỗi lần Run
    'StopFcn', 'if ~(exist(''DANG_SO_SANH'', ''var'') && DANG_SO_SANH), save_log_csv(du_lieu); end', ...
    'PostLoadFcn', 'chon_nguon(NGUON, false);', ...
    'ReturnWorkspaceOutputs', 'off', 'SaveTime', 'off', 'SaveOutput', 'off');

dy(0);
note(mdl, 'SOLAR TRACKER – MÔ PHỎNG VÒNG KÍN VÀ GIÁM SÁT ESP32 THẬT', [20 15], 15, true);
% Nút bấm ngay trên sơ đồ: chọn nguồn và chạy (không cần gõ lệnh)
nut(mdl, ' ▶ MÔ PHỎNG CẢ NGÀY: SO SÁNH 3 CÁCH ', [20 42], 'so_sanh_ca_ngay;', '[1.00 0.85 0.45]');
nut(mdl, ' ▶ ESP32 THẬT ', [370 42], 'chon_nguon(2, true);', '[0.60 0.78 1.00]');
nut(mdl, ' ■ DỪNG ', [520 42], 'assignin(''base'', ''DUNG_SO_SANH'', true); set_param(''SolarTracker_RealTime'', ''SimulationCommand'', ''stop'');', '[1.00 0.60 0.60]');
a = Simulink.Annotation([mdl '/trang_thai']);
a.Text = 'Nguồn đang chọn: MÔ PHỎNG'; a.Position = [630 46]; a.FontSize = 11; a.FontWeight = 'bold';
a.HorizontalAlignment = 'left'; a.Tag = 'nguon_tt';
note(mdl, sprintf(['MÔ PHỎNG CẢ NGÀY: mặt trời 21/3 tại TP.HCM từ 6h đến 18h, tua nhanh 60 lần (720 s), chạy lần lượt tấm pin CỐ ĐỊNH, CHỈ LDR, LDR + MPPT ' ...
    '-> đồ thị và bảng so sánh năng lượng.\nESP32 THẬT: đọc số liệu qua Wi-Fi, không gửi lệnh xuống motor. ' ...
    'Dữ liệu lưu vào du_lieu_solar_tracker.csv.']), [20 72], 10, false);

% =====================================================================
% VÙNG 1: nguồn dữ liệu (mô phỏng / ESP32) -> bộ điều khiển -> motor, vòng kín
% =====================================================================


% --- Nhánh MÔ PHỎNG ---
mfn(mdl, 'Nguồn sáng ảo (kịch bản)', [40 185 190 235], ...
  {'function mat_troi = f(TP)', ...
   '% Hướng mặt trời [Az; El; G] trong cả ngày (tua nhanh TP.tua lần)', ...
   'mat_troi = nguon_sang_ao(TP);   % code trong lib/nguon_sang_ao.m'}, 'TP.dt', ...
  'Nguồn sáng ảo: phương vị, độ cao, cường độ theo kịch bản.');
mfn(mdl, 'Tấm pin ảo (4 LDR + công suất)', [230 130 400 230], ...
  {'function [du_lieu, danh_gia] = f(goc, mat_troi, TP)', ...
   '% Từ góc 2 motor và hướng sáng: 4 LDR (0-1000, có nhiễu, lọc như ESP32) và công suất P = Pmax.cos(góc tới)', ...
   '[du_lieu, danh_gia] = tam_pin_ao(goc, mat_troi, TP);   % code trong lib/tam_pin_ao.m'}, 'TP.dt', ...
  'Đối tượng điều khiển ảo: tấm pin 20 W với 4 cảm biến LDR ở 4 góc.');
ln(mdl, 'Nguồn sáng ảo (kịch bản)/1', 'Tấm pin ảo (4 LDR + công suất)/2', 'mat_troi');
gotoB(mdl, 'danh_gia', [430 230 510 250]);
ln(mdl, 'Tấm pin ảo (4 LDR + công suất)/2', 'danh_gia_goto/1');
% góc của chu kỳ trước đưa vào tấm pin ảo (khép vòng, tránh vòng đại số)
fromB(mdl, 'goc', 'goc_tam_pin', [40 130 100 150]);
blk(mdl, 'simulink/Discrete/Unit Delay', 'Trễ 1 chu kỳ (tấm pin)', [140 125 180 155], 'InitialCondition', 'TP.angleStart', 'ShowName', 'off');
ln(mdl, 'goc_tam_pin/1', 'Trễ 1 chu kỳ (tấm pin)/1');
ln(mdl, 'Trễ 1 chu kỳ (tấm pin)/1', 'Tấm pin ảo (4 LDR + công suất)/1', 'goc');

% --- Nhánh ESP32 THẬT (mỗi 0.5 s) ---
mfn(mdl, 'Đọc dữ liệu ESP32 thật (Wi-Fi)', [40 310 220 370], ...
  {'function du_lieu = f(TP)', ...
   '% Đọc ESP32 qua Wi-Fi mỗi 0.5 s (chỉ khi NGUON = 2).', ...
   '% du_lieu = [V_pv; V_acquy; LDR_TL..BR; ket_noi; P_pv; P_acquy; M1 thật; M2 thật]   (LDR đã hiệu chuẩn 0..1000)', ...
   'coder.extrinsic(''esp32_read'');   % hàm MATLAB thường (dùng webread), chạy ngoài Simulink', ...
   'du_lieu = zeros(11, 1);           % khai báo kích thước đầu ra', ...
   'du_lieu = esp32_read(TP.readDt, TP.nguon);'}, 'TP.readDt', ...
  'Đọc điện áp, công suất, 4 LDR và góc 2 motor thật từ ESP32 (HTTP /api/data).');
blk(mdl, 'simulink/Signal Attributes/Rate Transition', 'Giữ mẫu', [250 325 290 355]);
ln(mdl, 'Đọc dữ liệu ESP32 thật (Wi-Fi)/1', 'Giữ mẫu/1');

% --- Công tắc chọn nguồn ---
blk(mdl, 'simulink/Sources/Constant', 'Chọn nguồn (NGUON)', [440 265 480 285], 'Value', 'double(TP.nguon == 1)');   % 1 = mô phỏng
blk(mdl, 'simulink/Signal Routing/Switch', 'Công tắc nguồn', [540 170 580 360], 'Criteria', 'u2 > Threshold', 'Threshold', '0.5');   % NGUON 1 -> cổng 1 (mô phỏng), 2 -> cổng 3 (ESP32)
ln(mdl, 'Giữ mẫu/1', 'Công tắc nguồn/3');
ln(mdl, 'Chọn nguồn (NGUON)/1', 'Công tắc nguồn/2');
ln(mdl, 'Tấm pin ảo (4 LDR + công suất)/1', 'Công tắc nguồn/1');
gotoB(mdl, 'du_lieu', [600 175 680 195]);
ln(mdl, 'Công tắc nguồn/1', 'du_lieu_goto/1');

% --- Bộ điều khiển (mỗi 0.05 s) ---
mfn(mdl, 'Bộ điều khiển bám nắng (GĐ1 LDR → GĐ2 MPPT)', [660 230 860 370], ...
  {'function [che_do, lenh, sai_lech, muc] = f(du_lieu, goc, TP)', ...
   '% Như firmware: giai đoạn 1 bám theo 4 LDR (COARSE/FINE/HOLD); cân bằng (|E| <= 3 % đủ 3 lần) -> giai đoạn 2 MPPT P&O', ...
   '% dò thưa ±1°; lệch > 5 % đủ 2 lần -> về giai đoạn 1. Ban đêm về tư thế đêm theo mùa.', ...
   '% che_do : 0 mất dữ liệu, 1 giai đoạn 1, 2 giai đoạn 2 (MPPT), 3 đêm - về tư thế đêm, 4 đêm - giữ yên', ...
   '% lenh   : [tần số M1; tần số M2; chiều M1; chiều M2];  sai_lech: [trên-dưới; trái-phải] (%);  muc: 0 HOLD, 1 FINE, 2 COARSE', ...
   '[che_do, lenh, sai_lech, muc] = tracker_controller(du_lieu, goc, TP);   % code trong lib/tracker_controller.m'}, 'TP.dt', ...
  'Tính lệnh tốc độ và chiều quay cho 2 motor: giai đoạn 1 theo LDR, giai đoạn 2 MPPT theo công suất.');
ln(mdl, 'Công tắc nguồn/1', 'Bộ điều khiển bám nắng (GĐ1 LDR → GĐ2 MPPT)/1');

% Phản hồi góc: góc của chu kỳ trước đưa lại bộ điều khiển
fromB(mdl, 'goc', 'goc_phan_hoi', [510 390 570 410]);
blk(mdl, 'simulink/Discrete/Unit Delay', 'Trễ 1 chu kỳ', [600 385 640 415], 'InitialCondition', 'TP.angleStart', 'ShowName', 'off');
ln(mdl, 'goc_phan_hoi/1', 'Trễ 1 chu kỳ/1');
ln(mdl, 'Trễ 1 chu kỳ/1', 'Bộ điều khiển bám nắng (GĐ1 LDR → GĐ2 MPPT)/2');
gotoB(mdl, 'che_do', [900 240 980 260]);
gotoB(mdl, 'sai_lech', [900 380 980 400]);
gotoB(mdl, 'muc', [900 420 980 440]);
ln(mdl, 'Bộ điều khiển bám nắng (GĐ1 LDR → GĐ2 MPPT)/1', 'che_do_goto/1');
ln(mdl, 'Bộ điều khiển bám nắng (GĐ1 LDR → GĐ2 MPPT)/3', 'sai_lech_goto/1');
ln(mdl, 'Bộ điều khiển bám nắng (GĐ1 LDR → GĐ2 MPPT)/4', 'muc_goto/1');

% Mô phỏng 2 motor bước
mfn(mdl, 'Motor M1 (nghiêng), M2 (xoay ngang)', [920 280 1100 350], motor_code(), 'TP.dt', ...
  'Mô phỏng 2 motor bước: tăng/giảm tốc dần, đổi tần số bước ra góc quay.');
ln(mdl, 'Bộ điều khiển bám nắng (GĐ1 LDR → GĐ2 MPPT)/2', 'Motor M1 (nghiêng), M2 (xoay ngang)/1', 'lenh');
gotoB(mdl, 'goc', [1150 330 1210 350]);
ln(mdl, 'Motor M1 (nghiêng), M2 (xoay ngang)/1', 'goc_goto/1', 'goc');
blk(mdl, 'simulink/Sinks/Display', 'Góc M1, M2 (°)', [1170 250 1270 290]);
ln(mdl, 'Motor M1 (nghiêng), M2 (xoay ngang)/1', 'Góc M1, M2 (°)/1');

% =====================================================================
% VÙNG 2: hiển thị số
% =====================================================================
dy(130);
b0 = khoi(mdl);
fromB(mdl, 'du_lieu', 'du_lieu_hien_thi', [40 580 100 600]);
% Tách vector 11 phần tử: V_pv | V_acquy | 4 LDR | kết nối | P_pv | P_acquy | 2 góc thật
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách 1', [140 420 145 790], 'Outputs', '[1 1 4 1 1 1 2]', 'ShowName', 'off');
ln(mdl, 'du_lieu_hien_thi/1', 'Tách 1/1');
blk(mdl, 'simulink/Sinks/Display', 'Điện áp tấm pin (V)', [220 425 330 455]);
blk(mdl, 'simulink/Sinks/Display', 'Điện áp ắc quy (V)', [220 490 330 520]);
blk(mdl, 'simulink/Sinks/Display', 'LDR TL, TR, BL, BR (0-1000)', [220 550 330 650]);
blk(mdl, 'simulink/Sinks/Display', 'Kết nối (1 = có dữ liệu)', [220 680 330 710]);
blk(mdl, 'simulink/Sinks/Display', 'Công suất tấm pin (W)', [220 735 330 765]);
ln(mdl, 'Tách 1/1', 'Điện áp tấm pin (V)/1');
ln(mdl, 'Tách 1/2', 'Điện áp ắc quy (V)/1');
ln(mdl, 'Tách 1/3', 'LDR TL, TR, BL, BR (0-1000)/1');
ln(mdl, 'Tách 1/4', 'Kết nối (1 = có dữ liệu)/1');
ln(mdl, 'Tách 1/5', 'Công suất tấm pin (W)/1');
blk(mdl, 'simulink/Sinks/Terminator', 'Bỏ qua 1', [230 780 250 800], 'ShowName', 'off'); ln(mdl, 'Tách 1/6', 'Bỏ qua 1/1');
blk(mdl, 'simulink/Sinks/Terminator', 'Bỏ qua 2', [260 780 280 800], 'ShowName', 'off'); ln(mdl, 'Tách 1/7', 'Bỏ qua 2/1');
fromB(mdl, 'che_do', 'che_do_hien_thi', [40 830 100 850]);
blk(mdl, 'simulink/Sinks/Display', 'Chế độ (1 GĐ1 LDR, 2 GĐ2 MPPT, 3 về đêm, 4 đêm)', [220 825 330 855]);
ln(mdl, 'che_do_hien_thi/1', 'Chế độ (1 GĐ1 LDR, 2 GĐ2 MPPT, 3 về đêm, 4 đêm)/1');
fromB(mdl, 'sai_lech', 'sai_lech_hien_thi', [40 900 100 920]);
blk(mdl, 'simulink/Sinks/Display', 'Sai lệch trên-dưới, trái-phải (%)', [220 890 330 930]);
ln(mdl, 'sai_lech_hien_thi/1', 'Sai lệch trên-dưới, trái-phải (%)/1');

% =====================================================================
% VÙNG 3: đồ thị và ghi dữ liệu
% =====================================================================
b1 = khoi(mdl);
fromB(mdl, 'du_lieu', 'du_lieu_do_thi', [480 580 540 600]);
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách 2', [580 420 585 790], 'Outputs', '[1 1 4 1 1 1 2]', 'ShowName', 'off');
ln(mdl, 'du_lieu_do_thi/1', 'Tách 2/1');

scopeB(mdl, 'Đồ thị điện áp PV và ắc quy (V)', [900 410 980 460], 2, 'Điện áp: tấm pin (V_pv) và ắc quy (V_acquy)', [0 25]);
ln(mdl, 'Tách 2/1', 'Đồ thị điện áp PV và ắc quy (V)/1', 'V_pv');
ln(mdl, 'Tách 2/2', 'Đồ thị điện áp PV và ắc quy (V)/2', 'V_acquy');
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách LDR', [740 480 745 590], 'Outputs', '4', 'ShowName', 'off');
ln(mdl, 'Tách 2/3', 'Tách LDR/1');
scopeB(mdl, 'Đồ thị 4 cảm biến LDR (0-1000)', [900 490 980 590], 4, '4 cảm biến LDR đã hiệu chuẩn (thang 0-1000)', [0 1000]);
ln(mdl, 'Tách LDR/1', 'Đồ thị 4 cảm biến LDR (0-1000)/1', 'LDR_TL');
ln(mdl, 'Tách LDR/2', 'Đồ thị 4 cảm biến LDR (0-1000)/2', 'LDR_TR');
ln(mdl, 'Tách LDR/3', 'Đồ thị 4 cảm biến LDR (0-1000)/3', 'LDR_BL');
ln(mdl, 'Tách LDR/4', 'Đồ thị 4 cảm biến LDR (0-1000)/4', 'LDR_BR');

% góc: mô hình (M1, M2) và góc thật đọc từ ESP32 (chỉ có khi NGUON = 2)
fromB(mdl, 'goc', 'goc_do_thi', [640 640 700 660]);
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách góc', [740 620 745 680], 'Outputs', '2', 'ShowName', 'off');
ln(mdl, 'goc_do_thi/1', 'Tách góc/1');
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách góc thật', [740 700 745 740], 'Outputs', '2', 'ShowName', 'off');
ln(mdl, 'Tách 2/7', 'Tách góc thật/1');
scopeB(mdl, 'Đồ thị góc 2 động cơ (độ)', [900 620 980 720], 4, 'Góc động cơ (độ): M1, M2 của mô hình; M1, M2 thật (khi đọc ESP32)', [0 180]);
ln(mdl, 'Tách góc/1', 'Đồ thị góc 2 động cơ (độ)/1', 'Goc_M1');
ln(mdl, 'Tách góc/2', 'Đồ thị góc 2 động cơ (độ)/2', 'Goc_M2');
ln(mdl, 'Tách góc thật/1', 'Đồ thị góc 2 động cơ (độ)/3', 'Goc_M1_that');
ln(mdl, 'Tách góc thật/2', 'Đồ thị góc 2 động cơ (độ)/4', 'Goc_M2_that');

fromB(mdl, 'sai_lech', 'sai_lech_do_thi', [640 760 700 780]);
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách sai lệch', [740 750 745 800], 'Outputs', '2', 'ShowName', 'off');
ln(mdl, 'sai_lech_do_thi/1', 'Tách sai lệch/1');
scopeB(mdl, 'Đồ thị sai lệch LDR (%)', [1030 750 1110 850], 6, 'Sai lệch LDR (%): trên-dưới (M1), trái-phải (M2); ngưỡng giữ yên ±3 %, bám tinh ±5 %', [-60 60]);
ln(mdl, 'Tách sai lệch/1', 'Đồ thị sai lệch LDR (%)/1', 'Lech_tren_duoi');
ln(mdl, 'Tách sai lệch/2', 'Đồ thị sai lệch LDR (%)/2', 'Lech_trai_phai');
ngv = [3 -3 5 -5]; ngt = {'Nguong_+3%', 'Nguong_-3%', 'Nguong_+5%', 'Nguong_-5%'};
for q = 1:4          % 4 đường ngưỡng nằm ngang (khối Constant)
    cn = ['Hằng ' ngt{q}];
    blk(mdl, 'simulink/Sources/Constant', cn, [900 755+q*20 920 767+q*20], 'Value', num2str(ngv(q)), 'ShowName', 'off');
    ln(mdl, [cn '/1'], ['Đồ thị sai lệch LDR (%)/' num2str(2+q)], ngt{q});
end

fromB(mdl, 'danh_gia', 'danh_gia_do_thi', [1030 640 1090 660]);
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách đánh giá', [1110 635 1115 675], 'Outputs', '2', 'ShowName', 'off');
ln(mdl, 'danh_gia_do_thi/1', 'Tách đánh giá/1');
scopeB(mdl, 'Đồ thị công suất PV (W)', [1150 410 1230 470], 3, 'Công suất (W): tấm pin P_pv, ắc quy P_acquy, lý tưởng (tấm thẳng hướng sáng, khi mô phỏng)', [0 25]);
ln(mdl, 'Tách 2/5', 'Đồ thị công suất PV (W)/1', 'P_pv');
ln(mdl, 'Tách 2/6', 'Đồ thị công suất PV (W)/2', 'P_acquy');
ln(mdl, 'Tách đánh giá/2', 'Đồ thị công suất PV (W)/3', 'P_ly_tuong');
blk(mdl, 'simulink/Sinks/Terminator', 'Bỏ qua', [640 800 660 820], 'ShowName', 'off');   % tín hiệu kết nối không vẽ
ln(mdl, 'Tách 2/4', 'Bỏ qua/1');

% giai đoạn + mức bám, góc lệch tia sáng - pháp tuyến
fromB(mdl, 'che_do', 'che_do_do_thi', [1030 520 1090 540]);
fromB(mdl, 'muc', 'muc_do_thi', [1030 560 1090 580]);
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách mức', [1110 550 1115 590], 'Outputs', '2', 'ShowName', 'off');
ln(mdl, 'muc_do_thi/1', 'Tách mức/1');
scopeB(mdl, 'Đồ thị giai đoạn và mức bám', [1160 510 1240 600], 3, 'Chế độ (1 = GĐ1 LDR, 2 = GĐ2 MPPT) và mức bám mỗi trục (0 HOLD, 1 FINE, 2 COARSE)', [-0.2 4.2]);
ln(mdl, 'che_do_do_thi/1', 'Đồ thị giai đoạn và mức bám/1', 'Giai_doan');
ln(mdl, 'Tách mức/1', 'Đồ thị giai đoạn và mức bám/2', 'Muc_M1');
ln(mdl, 'Tách mức/2', 'Đồ thị giai đoạn và mức bám/3', 'Muc_M2');
scopeB(mdl, 'Đồ thị góc lệch tia sáng - pháp tuyến (°)', [1160 630 1240 690], 1, 'Góc lệch giữa tia sáng và pháp tuyến tấm pin (°) - chỉ khi mô phỏng', [0 40]);
ln(mdl, 'Tách đánh giá/1', 'Đồ thị góc lệch tia sáng - pháp tuyến (°)/1', 'Goc_lech');

% Ghi dữ liệu: [V_pv V_acquy TL TR BL BR | M1 M2 | che_do muc1 muc2 | E1 E2 | góc lệch P_lý_tưởng | P_pv M1 M2 thật]
fromB(mdl, 'du_lieu', 'du_lieu_ghi', [480 880 540 900]);
blk(mdl, 'simulink/Signal Routing/Selector', 'Lấy 6 số đo', [580 875 640 905], 'IndexMode', 'One-based', ...
    'IndexOptions', 'Index vector (dialog)', 'Indices', '[1 2 3 4 5 6]', 'InputPortWidth', '11', 'ShowName', 'off');
ln(mdl, 'du_lieu_ghi/1', 'Lấy 6 số đo/1');
blk(mdl, 'simulink/Signal Routing/Selector', 'Lấy P và góc thật', [580 1005 640 1035], 'IndexMode', 'One-based', ...
    'IndexOptions', 'Index vector (dialog)', 'Indices', '[8 10 11]', 'InputPortWidth', '11', 'ShowName', 'off');
fromB(mdl, 'du_lieu', 'du_lieu_ghi2', [480 1010 540 1030]);
ln(mdl, 'du_lieu_ghi2/1', 'Lấy P và góc thật/1');
fromB(mdl, 'goc', 'goc_ghi', [660 896 720 916]);
fromB(mdl, 'che_do', 'che_do_ghi', [660 920 720 940]);
fromB(mdl, 'muc', 'muc_ghi', [660 945 720 965]);
fromB(mdl, 'sai_lech', 'sai_lech_ghi', [660 969 720 989]);
fromB(mdl, 'danh_gia', 'danh_gia_ghi', [660 993 720 1013]);
blk(mdl, 'simulink/Signal Routing/Mux', 'Gom', [780 870 785 1040], 'Inputs', '7', 'ShowName', 'off');
ln(mdl, 'Lấy 6 số đo/1', 'Gom/1'); ln(mdl, 'goc_ghi/1', 'Gom/2'); ln(mdl, 'che_do_ghi/1', 'Gom/3');
ln(mdl, 'muc_ghi/1', 'Gom/4'); ln(mdl, 'sai_lech_ghi/1', 'Gom/5'); ln(mdl, 'danh_gia_ghi/1', 'Gom/6');
ln(mdl, 'Lấy P và góc thật/1', 'Gom/7');
blk(mdl, 'simulink/Sinks/To Workspace', 'Ghi dữ liệu (du_lieu → CSV)', [840 940 960 970], ...
    'VariableName', 'du_lieu', 'SaveFormat', 'Structure With Time', 'SampleTime', 'TP.logDt');
ln(mdl, 'Gom/1', 'Ghi dữ liệu (du_lieu → CSV)/1');

b2 = khoi(mdl);

% ---- LÀM GỌN: gom từng nhóm khối vào subsystem, mặt chính chỉ còn luồng điều khiển ----
gom(mdl, setdiff(b1, b0), 'Bảng số liệu (mở để xem)', [60 470 240 530]);
gom(mdl, setdiff(b2, b1), 'Đồ thị và ghi dữ liệu (7 đồ thị tự mở khi chạy)', [300 470 520 530]);
gom(mdl, ten2h(mdl, {'goc_tam_pin', 'Trễ 1 chu kỳ (tấm pin)', 'Nguồn sáng ảo (kịch bản)', ...
    'Tấm pin ảo (4 LDR + công suất)', 'danh_gia_goto'}), 'Đối tượng ảo: nguồn sáng + tấm pin', [60 150 250 210]);
gom(mdl, ten2h(mdl, {'Đọc dữ liệu ESP32 thật (Wi-Fi)', 'Giữ mẫu'}), 'ESP32 thật (đọc Wi-Fi)', [60 290 250 350]);
dat(mdl, 'Chọn nguồn (NGUON)', [300 240 330 260]);
dat(mdl, 'Công tắc nguồn', [380 160 410 340]);
dat(mdl, 'du_lieu_goto', [450 120 520 140]);
dat(mdl, 'Bộ điều khiển bám nắng (GĐ1 LDR → GĐ2 MPPT)', [480 190 660 310]);
dat(mdl, 'goc_phan_hoi', [330 370 390 390]);
dat(mdl, 'Trễ 1 chu kỳ', [420 365 450 395]);
dat(mdl, 'Motor M1 (nghiêng), M2 (xoay ngang)', [740 215 900 265]);
dat(mdl, 'che_do_goto', [700 140 770 160]);
dat(mdl, 'sai_lech_goto', [700 300 770 320]);
dat(mdl, 'muc_goto', [700 340 770 360]);
dat(mdl, 'goc_goto', [960 280 1020 300]);
dat(mdl, 'Góc M1, M2 (°)', [960 190 1060 230]);
noi_lai(mdl);
note(mdl, 'Nháy đúp vào khối để xem bên trong. Các nhãn hình mũi tên (goc, du_lieu, che_do...) là tín hiệu gửi theo tên (Goto/From), dùng được ở mọi khối.', [60 430], 9, false);
set_param(mdl, 'ZoomFactor', 'FitSystem');
save_system(mdl, file);
fprintf('[BUILD] %s\n', file);
end

% =====================================================================
% Code của khối motor (viết thẳng trong khối Simulink)
% =====================================================================
function c = motor_code()
c = {'function goc = f(lenh, TP)', ...
 '% Mô phỏng 2 motor bước (driver TMC2208, vi bước 1/8), tăng/giảm tốc giống firmware.', ...
 '% lenh = [tần số M1; tần số M2; chiều M1; chiều M2]   (Hz = bước/giây; chiều 1 = tăng góc)', ...
 '% goc  = [M1; M2] (độ)', ...
 'persistent A F D                 % A: góc, F: tần số đang chạy, D: chiều đang quay (giữ giữa các chu kỳ)', ...
 'if isempty(A)', ...
 '    A = TP.angleStart; F = [0; 0]; D = [false; false];', ...
 'end', ...
 'for i = 1:2', ...
 '    [F(i), D(i)] = tang_giam_toc(lenh(i), lenh(2+i) > 0.5, F(i), D(i), A(i), i, TP);', ...
 '    if F(i) > 0', ...
 '        huong = 2*D(i) - 1;                              % +1 tăng góc, -1 giảm góc', ...
 '        A(i) = A(i) + huong*F(i)*TP.dt/TP.stepsPerDeg(i);  % số bước trong 1 chu kỳ / số bước mỗi độ', ...
 '        A(i) = min(max(A(i), TP.angleMin(i)), TP.angleMax(i));   % không vượt giới hạn cơ khí', ...
 '    end', ...
 'end', ...
 'goc = A;', ...
 'end', ...
 '', ...
 'function [f, chieu] = tang_giam_toc(fMuon, chieuMuon, f, chieu, goc, i, TP)', ...
 '% Đưa tần số f dần về fMuon (giới hạn gia tốc), đảo chiều an toàn - như updateMotorSpeedRamp() của firmware', ...
 'if (chieuMuon && goc >= TP.angleMax(i)) || (~chieuMuon && goc <= TP.angleMin(i))', ...
 '    fMuon = 0;                                  % chạm giới hạn: không quay tiếp theo hướng đó', ...
 'end', ...
 'if fMuon > 0 && f > 0 && chieuMuon ~= chieu', ...
 '    fMuon = 0;                                  % muốn đảo chiều: giảm tốc trước', ...
 '    if f <= TP.revFreq(i), chieu = chieuMuon; end', ...
 'elseif fMuon > 0 && f <= 0', ...
 '    chieu = chieuMuon;                          % đang đứng yên: đặt chiều mới ngay', ...
 'end', ...
 'buocMax = TP.accel(i)*TP.dt;                    % tần số thay đổi tối đa trong 1 chu kỳ', ...
 'f = f + min(max(fMuon - f, -buocMax), buocMax);', ...
 'if fMuon == 0 && f < 0.4*TP.fMin(i), f = 0; end   % gần dừng thì dừng hẳn', ...
 'end'};
end

% =====================================================================
% Các hàm phụ để thêm khối / dây
% =====================================================================
function v = dy(newV)
% Độ dời theo chiều dọc cho các khối thêm sau (vùng 2, 3 nằm dưới vùng 1)
persistent off
if isempty(off), off = 0; end
if nargin > 0, off = newV; end
v = off;
end

function p = sh(pos)
p = pos + [0 dy() 0 dy()];
end

function h = blk(sys, lib, name, pos, varargin)
% Thêm 1 khối từ thư viện Simulink tại vị trí pos = [trái trên phải dưới]
h = add_block(lib, [sys '/' name], 'Position', sh(pos));
if ~isempty(varargin), set_param(h, varargin{:}); end
end

function gotoB(sys, tag, pos)
% Khối Goto: "gửi" tín hiệu đi theo tên tag (đỡ phải kéo dây dài)
blk(sys, 'simulink/Signal Routing/Goto', [tag '_goto'], pos, 'GotoTag', tag, 'TagVisibility', 'global', 'ShowName', 'off');
end

function fromB(sys, tag, name, pos)
% Khối From: "nhận" tín hiệu có cùng tag
blk(sys, 'simulink/Signal Routing/From', name, pos, 'GotoTag', tag, 'ShowName', 'off');
end

function h = scopeB(sys, name, pos, nIn, tieuDe, yLim)
% Thêm 1 Scope có nIn đường vẽ trên CÙNG 1 khung, có chú thích, cố định thang trục Y và hiện 720 s gần nhất
h = blk(sys, 'simulink/Sinks/Scope', name, pos, 'NumInputPorts', num2str(nIn));
cfg = get_param(h, 'ScopeConfiguration');
% đặt từng thuộc tính riêng: thuộc tính nào lỗi thì bỏ qua, không làm hỏng cả khối
prop(cfg, 'LayoutDimensions', [1 1]);
prop(cfg, 'TimeSpan', '720');                   % hiện 720 s gần nhất (đủ cả ngày mô phỏng)
prop(cfg, 'YLimits', yLim);
prop(cfg, 'ShowLegend', true);
prop(cfg, 'ShowGrid', true);
prop(cfg, 'Title', tieuDe);
prop(cfg, 'OpenAtSimulationStart', true);       % Run là hiện sẵn cửa sổ đồ thị
end

function prop(cfg, ten, giaTri)
try, cfg.(ten) = giaTri; catch e, warning('Scope: không đặt được %s (%s)', ten, e.message); end
end

function h = ln(sys, a, b, name)
% Nối dây từ cổng a sang cổng b (tự đi dây vuông góc), có thể đặt tên tín hiệu
h = add_line(sys, a, b, 'autorouting', 'on');
if nargin > 3 && ~isempty(name), set_param(h, 'Name', name); end
end

function mfn(sys, name, pos, code, ts, mota)
% Thêm khối MATLAB Function với code, chu kỳ lấy mẫu ts và mô tả (hiện khi rê chuột)
p = [sys '/' name];
add_block('simulink/User-Defined Functions/MATLAB Function', p, 'Position', sh(pos), 'Description', mota);
ch = find(sfroot, '-isa', 'Stateflow.EMChart', 'Path', p);
ch.Script = strjoin(code, newline);
d = ch.find('-isa', 'Stateflow.Data', 'Name', 'TP');   % TP lấy từ workspace, không phải cổng vào
d.Scope = 'Parameter'; d.Tunable = false;
set_param(p, 'SystemSampleTime', ts);   % chu kỳ lấy mẫu (ch.SampleTime không có tác dụng ở R2022b)
end

function zone(sys, txt, pos)
% Vùng nền màu để nhóm các khối
add_block('built-in/Area', [sys '/' txt], 'Position', sh(pos));
end

function nut(sys, txt, xy, cb, mau)
% Nút bấm (annotation có ClickFcn)
a = Simulink.Annotation([sys '/nut']);
a.Text = txt; a.Position = [xy(1) xy(2)]; a.FontSize = 12; a.FontWeight = 'bold'; a.HorizontalAlignment = 'left';
a.ClickFcn = cb; a.BackgroundColor = mau; a.DropShadow = 'on';
end

function h = khoi(sys)
% Tất cả khối ở mức trên cùng
h = find_system(sys, 'SearchDepth', 1, 'FindAll', 'on', 'Type', 'block');
h = h(h ~= get_param(sys, 'Handle'));
end

function h = ten2h(sys, ten)
h = cellfun(@(t) get_param([sys '/' t], 'Handle'), ten);
end

function gom(sys, h, ten, pos)
% Gom các khối h vào một subsystem, đặt tên và vị trí
h = h(:)';
Simulink.BlockDiagram.createSubsystem(h);
ss = get_param(get_param(h(1), 'Parent'), 'Handle');
set_param(ss, 'Name', ten, 'Position', pos, 'BackgroundColor', '[0.86 0.93 1.0]', 'ContentPreviewEnabled', 'off');
op = find_system(ss, 'SearchDepth', 1, 'BlockType', 'Outport');
for i = 1:numel(op), set_param(op(i), 'Name', 'du_lieu'); end   % chỉ nhóm nguồn dữ liệu có cổng ra
end

function dat(sys, ten, pos)
set_param([sys '/' ten], 'Position', pos);
end

function noi_lai(sys)
% Xoá các dây ở mức trên cùng rồi nối lại theo vị trí mới (tự đi dây gọn)
L = find_system(sys, 'SearchDepth', 1, 'FindAll', 'on', 'Type', 'line');
ds = {};
for i = 1:numel(L)
    if ~ishandle(L(i)), continue, end
    src = get_param(L(i), 'SrcPortHandle'); dst = get_param(L(i), 'DstPortHandle');
    for d = dst(:)'
        if src > 0 && d > 0, ds(end+1, :) = {src, d}; end %#ok<AGROW>
    end
end
for i = 1:numel(L)
    if ishandle(L(i)), delete_line(L(i)); end
end
ds = unique(cell2mat(ds), 'rows');
for i = 1:size(ds, 1)
    if get_param(ds(i, 2), 'Line') == -1
        add_line(sys, ds(i, 1), ds(i, 2), 'autorouting', 'smart');
    end
end
end

function note(sys, txt, xy, fs, bold)
% Dòng chữ ghi chú trên sơ đồ
a = Simulink.Annotation([sys '/ghi_chu']);
a.Text = txt; a.Position = [xy(1) xy(2)]; a.FontSize = fs; a.HorizontalAlignment = 'left';
if bold, a.FontWeight = 'bold'; end
end
