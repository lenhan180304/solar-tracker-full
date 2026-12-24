% FILE: so_sanh_ca_ngay.m  -  SO SANH 3 CACH DIEU KHIEN trong CA NGAY (mo hinh Simulink)
%
%   Chay mo hinh SolarTracker_RealTime 3 lan voi mat troi chay ca ngay (tua nhanh): tam pin CO DINH, CHI LDR
%   (giai doan 1), LDR + MPPT (nhu firmware). Ve do thi cong suat, goc lech va bang nang luong, so lan motor chay.
%
%   Duoc dung boi: mo hinh SolarTracker_RealTime.slx (nut "CA NGAY: SO SANH 3 CACH")
% ============================================================================
function KQ = so_sanh_ca_ngay()
mdl = 'SolarTracker_RealTime';
if ~bdIsLoaded(mdl), load_system(mdl); end
if ~strcmp(get_param(mdl, 'SimulationStatus'), 'stopped')
    warndlg('Mô hình đang chạy. Bấm DỪNG trước.', 'Solar Tracker'); KQ = table(); return
end
ten = {'Cố định (Nam, nghiêng 10,8°)', 'Chỉ LDR (giai đoạn 1)', 'LDR + MPPT (như firmware)'};
mau = [0.55 0.55 0.55; 0.15 0.45 0.85; 0.90 0.35 0.05];
assignin('base', 'NGUON', 1);
assignin('base', 'DANG_SO_SANH', true); assignin('base', 'DUNG_SO_SANH', false);
donDep = onCleanup(@() ket_thuc());          % luôn trả lại trạng thái thường (cả khi lỗi / bấm DỪNG)
set_param(mdl, 'StopTime', 'TP.tStop');

R = cell(1, 3);
for c = 1:3
    dat_trang_thai(sprintf('Đang chạy CẢ NGÀY %d/3: %s ...', c, ten{c}), '[1.00 0.85 0.45]');
    assignin('base', 'CACH_DK', c);
    evalin('base', 'TP = tracker_config(NGUON, CACH_DK);');
    out = sim(mdl, 'ReturnWorkspaceOutputs', 'on');
    if evalin('base', 'DUNG_SO_SANH'), KQ = table(); return, end
    R{c} = doc_log(out.get('du_lieu'));
end
TP = evalin('base', 'TP');

% ---- Chỉ tiêu ----
n = 3;
[E, Elt, tyLe, hon, lechTB, nKD, tMotor] = deal(zeros(n, 1));
k = TP.logDt*TP.tua/3600;                     % mỗi mẫu = logDt giây mô phỏng = logDt*tua giây thật
for c = 1:n
    r = R{c};
    E(c) = sum(r.ppv)*k;  Elt(c) = sum(r.pLt)*k;
    tyLe(c) = 100*E(c)/Elt(c);
    sang = r.pLt > 0.05*TP.pmax;              % chỉ tính lúc có nắng
    lechTB(c) = mean(r.lech(sang));
    chay = any(abs(diff(r.goc)) > 1e-3, 2);   % motor đang quay giữa 2 mẫu
    nKD(c) = sum(diff([0; chay]) == 1);
    tMotor(c) = sum(chay)*TP.logDt;            % bộ điều khiển và motor chạy đúng tốc độ thật
end
for c = 1:n, hon(c) = 100*(E(c)/E(1) - 1); end
r2 = @(x) round(x, 2);
KQ = table(ten', r2(E), r2(tyLe), r2(hon), r2(lechTB), nKD, r2(tMotor), 'VariableNames', ...
    {'Cach_dieu_khien', 'Nang_luong_Wh', 'So_ly_tuong_pct', 'Hon_co_dinh_pct', 'Goc_lech_TB_deg', 'So_lan_motor_khoi_dong', 'Thoi_gian_motor_chay_s'});
assignin('base', 'ket_qua_ngay', KQ);
fprintf('\n===== SO SÁNH CẢ NGÀY (ngày %d, %g h - %g h, năng lượng lý tưởng %.2f Wh) =====\n', TP.ngay, TP.gioDau, TP.gioCuoi, Elt(1));
disp(KQ);
thu = fileparts(fileparts(mfilename('fullpath')));
writetable(KQ, fullfile(thu, 'so_sanh_ca_ngay.csv'), 'Encoding', 'UTF-8');

% ---- Đồ thị + bảng ----
f = findall(0, 'Type', 'figure', 'Tag', 'so_sanh_ca_ngay');
if isempty(f)
    f = figure('Tag', 'so_sanh_ca_ngay', 'Name', 'So sánh cả ngày: cố định / chỉ LDR / LDR + MPPT', 'NumberTitle', 'off', ...
        'Color', 'w', 'Position', [80 60 1100 760]);
else
    clf(f); figure(f);
end
a1 = axes(f, 'Position', [0.07 0.62 0.90 0.33]); hold(a1, 'on'); grid(a1, 'on'); box(a1, 'on');
plot(a1, R{1}.gio, R{1}.pLt, 'k--', 'LineWidth', 1, 'DisplayName', 'Lý tưởng (luôn thẳng hướng nắng)');
for c = 1:n, plot(a1, R{c}.gio, R{c}.ppv, 'Color', mau(c, :), 'LineWidth', 1.4, 'DisplayName', ten{c}); end
ylabel(a1, 'Công suất (W)'); xlim(a1, [TP.gioDau TP.gioCuoi]); ylim(a1, [0 TP.pmax*1.1]);
title(a1, sprintf('Công suất tấm pin trong ngày %s (vĩ độ %.1f°)', datestr(datetime(2026, 1, 1) + TP.ngay - 1, 'dd/mm'), TP.lat));
legend(a1, 'Location', 'south', 'NumColumns', 2);
a2 = axes(f, 'Position', [0.07 0.30 0.90 0.24]); hold(a2, 'on'); grid(a2, 'on'); box(a2, 'on');
for c = 1:n, plot(a2, R{c}.gio, R{c}.lech, 'Color', mau(c, :), 'LineWidth', 1.2); end
xlabel(a2, 'Giờ trong ngày'); ylabel(a2, 'Góc lệch (°)'); xlim(a2, [TP.gioDau TP.gioCuoi]); ylim(a2, [0 90]);
title(a2, 'Góc lệch giữa tia nắng và pháp tuyến tấm pin');
cot = {'Cách điều khiển', 'Năng lượng (Wh)', 'So lý tưởng (%)', 'Hơn cố định (%)', 'Góc lệch TB (°)', 'Số lần motor khởi động', 'Motor chạy (s)'};
uitable(f, 'Data', table2cell(KQ), 'ColumnName', cot, 'RowName', [], 'Units', 'normalized', ...
    'Position', [0.07 0.04 0.90 0.17], 'FontSize', 11, 'ColumnWidth', {230 110 110 110 110 150 110});
exportgraphics(f, fullfile(thu, 'so_sanh_ca_ngay.png'), 'Resolution', 120);
end

% ===================================================================
function r = doc_log(d)
% Lấy các cột cần dùng từ dữ liệu đã ghi (xem save_log_csv.m)
v = squeeze(d.signals.values); t = d.time(:);
if size(v, 1) ~= numel(t), v = v.'; end
TP = evalin('base', 'TP');
r.gio = TP.gioDau + t*TP.tua/3600;
r.goc = v(:, 7:8); r.lech = v(:, 14); r.pLt = v(:, 15); r.ppv = v(:, 16);
end

function ket_thuc()
assignin('base', 'DANG_SO_SANH', false); assignin('base', 'CACH_DK', 3);
evalin('base', 'TP = tracker_config(NGUON, CACH_DK);');
dat_trang_thai('Đang chọn: MÔ PHỎNG cả ngày (LDR + MPPT)', '[1.00 0.85 0.45]');
end
