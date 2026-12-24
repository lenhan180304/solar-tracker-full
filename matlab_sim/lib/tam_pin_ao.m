% FILE: tam_pin_ao.m  -  TAM PIN AO (doi tuong dieu khien) cho Simulink
%
%   Tu goc 2 motor va huong nguon sang tinh 4 LDR (thang 0-1000, co nhieu, loc EMA nhu ESP32) va cong suat tam pin.
%   Hinh hoc giong panel_axes.m / tracker_step.m cua mo phong MATLAB. Tra ve vector cung dang voi esp32_read.
%
%   Duoc dung boi: mo hinh SolarTracker_RealTime.slx (khoi "Tam pin ao", qua build_tracker_model)
% ============================================================================
function [du_lieu, danh_gia] = tam_pin_ao(goc, mat_troi, TP)
% goc      = [M1; M2] (độ)
% mat_troi = [Az; El; G]
% du_lieu  = [V_pv; V_acquy; LDR_TL; LDR_TR; LDR_BL; LDR_BR; ket_noi; P_pv; P_acquy; M1_that; M2_that]
% danh_gia = [góc lệch giữa tia sáng và pháp tuyến tấm pin (°); công suất lý tưởng khi tấm thẳng hướng sáng (W)]
persistent ldrF
az = mat_troi(1); el = mat_troi(2); G = mat_troi(3);
sun = [sind(az)*cosd(el), cosd(az)*cosd(el), sind(el)];        % hướng sáng [Đông Bắc Lên]

% Trục tấm pin (như panel_axes.m)
psi = (TP.az0 + TP.m2Sign*goc(2))*pi/180;
h  = [sin(psi) cos(psi) 0];                                     % hướng ngang tấm đang nghiêng về
th = (TP.m1Zero - goc(1))*pi/180;
n  = sin(th)*h + cos(th)*[0 0 1];                               % pháp tuyến
uT = -(cos(th)*h - sin(th)*[0 0 1]);                            % hướng "trên" của tấm
uR = TP.m2Sign*[cos(psi) -sin(psi) 0];                          % hướng "phải" của tấm

% 4 LDR ở 4 góc (TL TR BL BR), mỗi cảm biến nghiêng ra ngoài TP.sensorTilt
sx = [-1 1 -1 1]; sy = [1 1 -1 -1];
b = TP.sensorTilt*pi/180;
raw = zeros(4, 1);
for i = 1:4
    ns = cos(b)*n + sin(b)*(sx(i)*uR + sy(i)*uT)/sqrt(2);
    raw(i) = 1000*G*max(0, dot(ns, sun)) + TP.ldrNoise*randn;
end
raw = min(max(raw, 0), 1000);
if isempty(ldrF), ldrF = raw; else, ldrF = TP.ldrEma*raw + (1 - TP.ldrEma)*ldrF; end   % ESP32 lọc EMA

% Công suất tấm pin: P = Pmax.G.cos(góc tới)
c = dot(n, sun);
ppv = max(0, TP.pmax*G*max(0, c) + TP.pNoise*randn);
vpv = 18*double(G > 0);                    % có nắng: điện áp tấm pin ~ Vmp (để bộ điều khiển nhận là ban ngày)
du_lieu = [vpv; 12.6; ldrF; 1; ppv; 0.9*ppv; NaN; NaN];
danh_gia = [acosd(min(1, max(-1, c))); TP.pmax*G];
if TP.nguon == 2, danh_gia = [NaN; NaN]; end   % đang đọc ESP32 thật: nguồn sáng ảo không có ý nghĩa
end
