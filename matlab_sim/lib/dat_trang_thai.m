% FILE: dat_trang_thai.m  -  DOI DONG TRANG THAI tren so do Simulink
%
%   Duoc dung boi: lib/chon_nguon.m, lib/so_sanh_ca_ngay.m
% ============================================================================
function dat_trang_thai(txt, mau)
mdl = 'SolarTracker_RealTime';
if ~bdIsLoaded(mdl), return, end
a = find_system(mdl, 'FindAll', 'on', 'Type', 'annotation', 'Tag', 'nguon_tt');
daBan = strcmp(get_param(mdl, 'Dirty'), 'on');
for i = 1:numel(a), set_param(a(i), 'Text', txt, 'BackgroundColor', mau); end
if ~daBan, set_param(mdl, 'Dirty', 'off'); end      % chỉ đổi chữ trạng thái: không bắt lưu lại file
drawnow;
end
