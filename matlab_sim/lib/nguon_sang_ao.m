% FILE: nguon_sang_ao.m  -  NGUON SANG AO (kich ban) cho Simulink
%
%   Tra ve huong mat troi [Az; El; G] trong ca ngay (ngay TP.ngay, tu TP.gioDau den TP.gioCuoi, tua nhanh TP.tua lan).
%
%   Duoc dung boi: mo hinh SolarTracker_RealTime.slx (khoi "Nguon sang ao", qua build_tracker_model)
% ============================================================================
function mat_troi = nguon_sang_ao(TP)
% mat_troi = [phương vị Az (°, la bàn: 0 Bắc, 90 Đông); độ cao El (°); cường độ tương đối G (0..1)]
persistent t
if isempty(t), t = -TP.dt; end
t = t + TP.dt;
gio = TP.gioDau + t*TP.tua/3600;        % giờ trong ngày (tua nhanh TP.tua lần)
[az, el] = vi_tri_mat_troi(TP.lat, TP.ngay, gio);
G = max(0, sind(el))^0.35;              % cường độ tương đối (giống chương trình MATLAB)
mat_troi = [az; el; G];
end

function [az, el] = vi_tri_mat_troi(lat, ngay, gio)
% Giống sun_position.m: phương vị la bàn (0 Bắc, 90 Đông) và độ cao (°)
d = 23.45*sind(360/365*(284 + ngay));
H = 15*(gio - 12);
sinE = sind(lat)*sind(d) + cosd(lat)*cosd(d)*cosd(H);
xe = -cosd(d)*sind(H);
yn = sind(d)*cosd(lat) - cosd(d)*sind(lat)*cosd(H);
el = asind(sinE); az = mod(atan2d(xe, yn), 360);
end
