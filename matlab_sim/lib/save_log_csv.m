% FILE: save_log_csv.m  -  GHI DU LIEU RA CSV
%
%   Luu bien du_lieu cua khoi "Ghi du lieu" ra file du_lieu_solar_tracker.csv khi bam Stop trong Simulink.
%
%   Duoc dung boi: mo hinh SolarTracker_RealTime.slx (qua build_tracker_model)
% ============================================================================
function save_log_csv(du_lieu)
% Lưu dữ liệu đã ghi ra file du_lieu_solar_tracker.csv (tự gọi khi bấm Stop).
%   du_lieu: biến do khối "Ghi dữ liệu" tạo ra (Structure With Time)
if isempty(du_lieu) || ~isfield(du_lieu, 'signals') || isempty(du_lieu.time), return, end

% Mỗi hàng là một lần lấy mẫu (0.5 s)
v = squeeze(du_lieu.signals.values);
if size(v, 1) ~= numel(du_lieu.time), v = v.'; end
T = array2table([du_lieu.time v], 'VariableNames', ...
    {'thoi_gian_s', 'V_pv', 'V_acquy', 'LDR_TL', 'LDR_TR', 'LDR_BL', 'LDR_BR', 'goc_M1', 'goc_M2'});

% Ghi file cạnh file mô hình (thư mục cha của lib/)
f = fullfile(fileparts(fileparts(mfilename('fullpath'))), 'du_lieu_solar_tracker.csv');
writetable(T, f);
fprintf('Đã lưu %d mẫu vào %s\n', height(T), f);
end
