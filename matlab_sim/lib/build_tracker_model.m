% FILE: build_tracker_model.m  -  DUNG LAI file SolarTracker_RealTime.slx
%
%   Script/ham tao mo hinh Simulink tu dau bang code (chi can chay khi muon tao lai file .slx).
%
%   Duoc dung boi: khong ai (chay tay)
% ============================================================================
function build_tracker_model()
% Dựng lại file SolarTracker_RealTime.slx từ đầu (chỉ cần chạy khi muốn tạo lại mô hình).
% Mô hình: đọc số liệu thật từ ESP32 -> bộ điều khiển bám nắng -> góc 2 motor, có hiển thị và ghi dữ liệu.

mdl  = 'SolarTracker_RealTime';
root = fileparts(fileparts(mfilename('fullpath')));      % thư mục matlab_sim (cha của lib/)
file = fullfile(root, [mdl '.slx']);
if bdIsLoaded(mdl), close_system(mdl, 0); end
if exist(file, 'file'), delete(file); end

% Lệnh chạy khi mở / bắt đầu mô hình: thêm lib/ vào path, nạp thông số TP, đặt IP mặc định (auto)
init = ['p = fileparts(which(''' mdl '.slx'')); if isempty(p), p = pwd; end; addpath(fullfile(p, ''lib'')); clear p; ' ...
        'TP = tracker_config(); if ~exist(''ESP32_IP'', ''var'') || strcmp(ESP32_IP, ''192.168.4.1''), ESP32_IP = ''auto''; end'];   % auto = tu tim ESP32 (Wi-Fi nha hoac SOLAR_TRACKER)
evalin('base', init);

% ---- Tạo mô hình, bước tính cố định 0.05 s, chạy đến khi bấm Stop ----
new_system(mdl); load_system('simulink');
set_param(mdl, 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', 'TP.dt', 'StopTime', 'inf', ...
    'PreLoadFcn', init, ...
    'InitFcn', [init '; clear esp32_read'], ...          % reset bộ đếm thời gian thực mỗi lần Run
    'StopFcn', 'save_log_csv(du_lieu);', ...             % bấm Stop thì ghi file CSV
    'ReturnWorkspaceOutputs', 'off', 'SaveTime', 'off', 'SaveOutput', 'off');

note(mdl, 'SOLAR TRACKER – ĐỌC DỮ LIỆU THẬT TỪ ESP32 → GÓC QUAY MOTOR', [20 15], 15, true);
note(mdl, sprintf(['Địa chỉ ESP32: biến ESP32_IP (mặc định ''auto'' = tự tìm trong mạng Wi-Fi nhà hoặc SOLAR_TRACKER). Chạy theo thời gian thực, bấm Stop để dừng.\n' ...
    'Dữ liệu lưu vào workspace (du_lieu) và file du_lieu_solar_tracker.csv khi dừng. NaN = mất kết nối hoặc ESP32 không có cảm biến INA219.']), [20 42], 10, false);

% =====================================================================
% VÙNG 1: đọc ESP32 -> bộ điều khiển -> motor
% =====================================================================
zone(mdl, '1. ĐỌC ESP32 → BỘ ĐIỀU KHIỂN → MOTOR', [20 100 1290 345]);

% Khối đọc ESP32 (mỗi 0.5 s)
mfn(mdl, 'Đọc dữ liệu ESP32 (Wi-Fi)', [40 170 220 250], ...
  {'function du_lieu = f(TP)', ...
   '% Đọc ESP32 qua Wi-Fi mỗi 0.5 s.', ...
   '% du_lieu = [V_pv; V_acquy; LDR_TL; LDR_TR; LDR_BL; LDR_BR; ket_noi; P_pv; P_acquy]   (LDR đã hiệu chuẩn 0..1000)', ...
   'coder.extrinsic(''esp32_read'');   % hàm MATLAB thường (dùng webread), chạy ngoài Simulink', ...
   'du_lieu = zeros(9, 1);            % khai báo kích thước đầu ra', ...
   'du_lieu = esp32_read(TP.readDt);'}, 'TP.readDt', ...
  'Đọc điện áp tấm pin, ắc quy và 4 LDR từ ESP32 (HTTP /api/data).');

% Đổi tốc độ lấy mẫu 0.5 s -> 0.05 s (giữ giá trị cũ giữa 2 lần đọc)
blk(mdl, 'simulink/Signal Attributes/Rate Transition', 'Giữ mẫu', [250 195 290 225]);
ln(mdl, 'Đọc dữ liệu ESP32 (Wi-Fi)/1', 'Giữ mẫu/1');
gotoB(mdl, 'du_lieu', [340 160 420 180]);

% Bộ điều khiển (mỗi 0.05 s)
mfn(mdl, 'Bộ điều khiển bám nắng', [480 180 680 300], ...
  {'function [che_do, lenh, sai_lech] = f(du_lieu, goc, TP)', ...
   '% Như firmware: ban ngày bám theo 4 LDR; ban đêm (V_pv < 5 V) về góc 0 rồi giữ yên.', ...
   '% che_do : 0 mất dữ liệu, 1 bám nắng, 3 đêm - về góc 0, 4 đêm - giữ yên', ...
   '% lenh   : [tần số M1; tần số M2; chiều M1; chiều M2]', ...
   '% sai_lech: [trên - dưới; trái - phải] (%)', ...
   '[che_do, lenh, sai_lech] = tracker_controller(du_lieu, goc, TP);   % code trong lib/tracker_controller.m'}, 'TP.dt', ...
  'Tính lệnh tốc độ và chiều quay cho 2 motor từ sai lệch ánh sáng 4 LDR.');
ln(mdl, 'Giữ mẫu/1', 'Bộ điều khiển bám nắng/1');
ln(mdl, 'Giữ mẫu/1', 'du_lieu_goto/1');

% Phản hồi góc: góc của chu kỳ trước đưa lại bộ điều khiển
fromB(mdl, 'goc', 'goc_phan_hoi', [270 260 360 280]);
blk(mdl, 'simulink/Discrete/Unit Delay', 'Trễ 1 chu kỳ', [390 255 430 285], ...
    'InitialCondition', 'TP.angleStart', 'ShowName', 'off');
ln(mdl, 'goc_phan_hoi/1', 'Trễ 1 chu kỳ/1');
ln(mdl, 'Trễ 1 chu kỳ/1', 'Bộ điều khiển bám nắng/2');
gotoB(mdl, 'che_do', [715 190 795 210]);
gotoB(mdl, 'sai_lech', [715 270 805 290]);
ln(mdl, 'Bộ điều khiển bám nắng/1', 'che_do_goto/1');
ln(mdl, 'Bộ điều khiển bám nắng/3', 'sai_lech_goto/1');

% Mô phỏng 2 motor bước
mfn(mdl, 'Motor M1 (nghiêng), M2 (xoay ngang)', [830 200 1010 280], motor_code(), 'TP.dt', ...
  'Mô phỏng 2 motor bước: tăng/giảm tốc dần, đổi tần số bước ra góc quay.');
ln(mdl, 'Bộ điều khiển bám nắng/2', 'Motor M1 (nghiêng), M2 (xoay ngang)/1', 'lenh');
gotoB(mdl, 'goc', [1070 230 1130 250]);
ln(mdl, 'Motor M1 (nghiêng), M2 (xoay ngang)/1', 'goc_goto/1', 'goc');
blk(mdl, 'simulink/Sinks/Display', 'Góc M1, M2 (°)', [1170 170 1270 210]);
ln(mdl, 'Motor M1 (nghiêng), M2 (xoay ngang)/1', 'Góc M1, M2 (°)/1');

% =====================================================================
% VÙNG 2: hiển thị số
% =====================================================================
zone(mdl, '2. HIỂN THỊ SỐ LIỆU', [20 370 420 950]);
fromB(mdl, 'du_lieu', 'du_lieu_hien_thi', [40 580 100 600]);
% Tách vector 7 phần tử thành: V_pv | V_acquy | 4 LDR | kết nối
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách 1', [140 390 145 790], 'Outputs', '[1 1 4 1 1 1]', 'ShowName', 'off');
ln(mdl, 'du_lieu_hien_thi/1', 'Tách 1/1');
blk(mdl, 'simulink/Sinks/Display', 'Điện áp tấm pin (V)', [220 425 330 455]);
blk(mdl, 'simulink/Sinks/Display', 'Điện áp ắc quy (V)', [220 525 330 555]);
blk(mdl, 'simulink/Sinks/Display', 'LDR TL, TR, BL, BR (hiệu chuẩn 0-1000)', [220 590 330 690]);
blk(mdl, 'simulink/Sinks/Display', 'Kết nối ESP32 (1 = OK)', [220 725 330 755]);
ln(mdl, 'Tách 1/1', 'Điện áp tấm pin (V)/1');
ln(mdl, 'Tách 1/2', 'Điện áp ắc quy (V)/1');
ln(mdl, 'Tách 1/3', 'LDR TL, TR, BL, BR (hiệu chuẩn 0-1000)/1');
ln(mdl, 'Tách 1/4', 'Kết nối ESP32 (1 = OK)/1');
blk(mdl, 'simulink/Sinks/Terminator', 'Bỏ qua 1', [230 770 250 790], 'ShowName', 'off'); ln(mdl, 'Tách 1/5', 'Bỏ qua 1/1');   % công suất chỉ vẽ ở vùng 3
blk(mdl, 'simulink/Sinks/Terminator', 'Bỏ qua 2', [260 770 280 790], 'ShowName', 'off'); ln(mdl, 'Tách 1/6', 'Bỏ qua 2/1');
fromB(mdl, 'che_do', 'che_do_hien_thi', [40 815 100 835]);
blk(mdl, 'simulink/Sinks/Display', 'Chế độ (1 bám nắng, 3 về gốc, 4 đêm)', [220 810 330 840]);
ln(mdl, 'che_do_hien_thi/1', 'Chế độ (1 bám nắng, 3 về gốc, 4 đêm)/1');
fromB(mdl, 'sai_lech', 'sai_lech_hien_thi', [40 880 100 900]);
blk(mdl, 'simulink/Sinks/Display', 'Sai lệch trên-dưới, trái-phải (%)', [220 870 330 910]);
ln(mdl, 'sai_lech_hien_thi/1', 'Sai lệch trên-dưới, trái-phải (%)/1');

% =====================================================================
% VÙNG 3: đồ thị và ghi dữ liệu
% =====================================================================
zone(mdl, '3. ĐỒ THỊ VÀ GHI DỮ LIỆU', [450 370 1290 950]);
fromB(mdl, 'du_lieu', 'du_lieu_do_thi', [480 580 540 600]);
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách 2', [580 390 585 790], 'Outputs', '[1 1 4 1 1 1]', 'ShowName', 'off');
ln(mdl, 'du_lieu_do_thi/1', 'Tách 2/1');
% 4 đồ thị riêng, mỗi đồ thị 1 khung, thời gian hiện 60 s (chạy hết thì vẽ đè từ đầu)
scopeB(mdl, 'Đồ thị điện áp PV và ắc quy (V)', [900 390 980 450], 2, 'Điện áp: tấm pin (V_pv) và ắc quy (V_acquy)', [0 25]);
ln(mdl, 'Tách 2/1', 'Đồ thị điện áp PV và ắc quy (V)/1', 'V_pv');
ln(mdl, 'Tách 2/2', 'Đồ thị điện áp PV và ắc quy (V)/2', 'V_acquy');
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách LDR', [740 480 745 590], 'Outputs', '4', 'ShowName', 'off');
ln(mdl, 'Tách 2/3', 'Tách LDR/1');
scopeB(mdl, 'Đồ thị 4 cảm biến LDR (0-1000)', [900 480 980 590], 4, '4 cảm biến LDR đã hiệu chuẩn (thang 0-1000)', [0 1000]);
ln(mdl, 'Tách LDR/1', 'Đồ thị 4 cảm biến LDR (0-1000)/1', 'LDR_TL');
ln(mdl, 'Tách LDR/2', 'Đồ thị 4 cảm biến LDR (0-1000)/2', 'LDR_TR');
ln(mdl, 'Tách LDR/3', 'Đồ thị 4 cảm biến LDR (0-1000)/3', 'LDR_BL');
ln(mdl, 'Tách LDR/4', 'Đồ thị 4 cảm biến LDR (0-1000)/4', 'LDR_BR');
fromB(mdl, 'goc', 'goc_do_thi', [640 640 700 660]);
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách góc', [740 620 745 680], 'Outputs', '2', 'ShowName', 'off');
ln(mdl, 'goc_do_thi/1', 'Tách góc/1');
scopeB(mdl, 'Đồ thị góc 2 động cơ (độ)', [900 620 980 680], 2, 'Góc động cơ: M1 (nghiêng) và M2 (xoay ngang) (độ)', [0 180]);
ln(mdl, 'Tách góc/1', 'Đồ thị góc 2 động cơ (độ)/1', 'Goc_M1');
ln(mdl, 'Tách góc/2', 'Đồ thị góc 2 động cơ (độ)/2', 'Goc_M2');
fromB(mdl, 'sai_lech', 'sai_lech_do_thi', [640 730 700 750]);
blk(mdl, 'simulink/Signal Routing/Demux', 'Tách sai lệch', [740 710 745 770], 'Outputs', '2', 'ShowName', 'off');
ln(mdl, 'sai_lech_do_thi/1', 'Tách sai lệch/1');
scopeB(mdl, 'Đồ thị sai lệch LDR (%)', [1030 700 1110 800], 6, 'Sai lệch LDR (%): trên-dưới (M1), trái-phải (M2); ngưỡng giữ yên ±3 %, bám tinh ±5 %', [-60 60]);
ln(mdl, 'Tách sai lệch/1', 'Đồ thị sai lệch LDR (%)/1', 'Lech_tren_duoi');
ln(mdl, 'Tách sai lệch/2', 'Đồ thị sai lệch LDR (%)/2', 'Lech_trai_phai');
ngv = [3 -3 5 -5]; ngt = {'Nguong_+3%', 'Nguong_-3%', 'Nguong_+5%', 'Nguong_-5%'};
for q = 1:4          % 4 đường ngưỡng nằm ngang (khối Constant)
    cn = ['Hằng ' ngt{q}];
    blk(mdl, 'simulink/Sources/Constant', cn, [900 705+q*20 920 717+q*20], 'Value', num2str(ngv(q)), 'ShowName', 'off');
    ln(mdl, [cn '/1'], ['Đồ thị sai lệch LDR (%)/' num2str(2+q)], ngt{q});
end
scopeB(mdl, 'Đồ thị công suất PV và ắc quy (W)', [1150 390 1230 450], 2, 'Công suất: tấm pin (P_pv) và ắc quy (P_acquy) (W)', [0 25]);
ln(mdl, 'Tách 2/5', 'Đồ thị công suất PV và ắc quy (W)/1', 'P_pv');
ln(mdl, 'Tách 2/6', 'Đồ thị công suất PV và ắc quy (W)/2', 'P_acquy');
blk(mdl, 'simulink/Sinks/Terminator', 'Bỏ qua', [640 790 660 810], 'ShowName', 'off');   % tín hiệu kết nối không vẽ
ln(mdl, 'Tách 2/4', 'Bỏ qua/1');

% Ghi dữ liệu: [V_pv V_acquy TL TR BL BR M1 M2], mỗi 0.5 s một hàng
fromB(mdl, 'du_lieu', 'du_lieu_ghi', [480 840 540 860]);
blk(mdl, 'simulink/Signal Routing/Selector', 'Lấy 6 số đo', [580 835 640 865], 'IndexMode', 'One-based', ...
    'IndexOptions', 'Index vector (dialog)', 'Indices', '[1 2 3 4 5 6]', 'InputPortWidth', '9', 'ShowName', 'off');
ln(mdl, 'du_lieu_ghi/1', 'Lấy 6 số đo/1');
fromB(mdl, 'goc', 'goc_ghi', [600 870 660 890]);
blk(mdl, 'simulink/Signal Routing/Mux', 'Gom', [700 835 705 895], 'Inputs', '2', 'ShowName', 'off');
ln(mdl, 'Lấy 6 số đo/1', 'Gom/1'); ln(mdl, 'goc_ghi/1', 'Gom/2');
blk(mdl, 'simulink/Sinks/To Workspace', 'Ghi dữ liệu (du_lieu → CSV)', [780 850 880 880], ...
    'VariableName', 'du_lieu', 'SaveFormat', 'Structure With Time', 'SampleTime', 'TP.readDt');
ln(mdl, 'Gom/1', 'Ghi dữ liệu (du_lieu → CSV)/1');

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
function h = blk(sys, lib, name, pos, varargin)
% Thêm 1 khối từ thư viện Simulink tại vị trí pos = [trái trên phải dưới]
h = add_block(lib, [sys '/' name], 'Position', pos);
if ~isempty(varargin), set_param(h, varargin{:}); end
end

function gotoB(sys, tag, pos)
% Khối Goto: "gửi" tín hiệu đi theo tên tag (đỡ phải kéo dây dài)
blk(sys, 'simulink/Signal Routing/Goto', [tag '_goto'], pos, 'GotoTag', tag, 'TagVisibility', 'local', 'ShowName', 'off');
end

function fromB(sys, tag, name, pos)
% Khối From: "nhận" tín hiệu có cùng tag
blk(sys, 'simulink/Signal Routing/From', name, pos, 'GotoTag', tag, 'ShowName', 'off');
end

function h = scopeB(sys, name, pos, nIn, tieuDe, yLim)
% Thêm 1 Scope có nIn đường vẽ trên CÙNG 1 khung, có chú thích, cố định thang trục Y và hiện 60 s gần nhất
h = blk(sys, 'simulink/Sinks/Scope', name, pos, 'NumInputPorts', num2str(nIn));
cfg = get_param(h, 'ScopeConfiguration');
% đặt từng thuộc tính riêng: thuộc tính nào lỗi thì bỏ qua, không làm hỏng cả khối
prop(cfg, 'LayoutDimensions', [1 1]);
prop(cfg, 'TimeSpan', '60');                    % hiện 60 s gần nhất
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
add_block('simulink/User-Defined Functions/MATLAB Function', p, 'Position', pos, 'Description', mota);
ch = find(sfroot, '-isa', 'Stateflow.EMChart', 'Path', p);
ch.Script = strjoin(code, newline);
d = ch.find('-isa', 'Stateflow.Data', 'Name', 'TP');   % TP lấy từ workspace, không phải cổng vào
d.Scope = 'Parameter'; d.Tunable = false;
ch.SampleTime = ts;
end

function zone(sys, txt, pos)
% Vùng nền màu để nhóm các khối
add_block('built-in/Area', [sys '/' txt], 'Position', pos);
end

function note(sys, txt, xy, fs, bold)
% Dòng chữ ghi chú trên sơ đồ
a = Simulink.Annotation([sys '/ghi_chu']);
a.Text = txt; a.Position = [xy(1) xy(2)]; a.FontSize = fs; a.HorizontalAlignment = 'left';
if bold, a.FontWeight = 'bold'; end
end
