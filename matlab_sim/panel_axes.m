% FILE: panel_axes.m  -  HINH HOC tam pin
%
%   Tu goc (M1, M2) tinh phap tuyen va cac truc cua tam pin trong he toa do the gioi (x=Dong, y=Bac, z=Len).
%
%   Duoc dung boi: SolarTrackerSim, tracker_step
% ============================================================================
function [n,uR,uT,h,t] = panel_axes(m1, m2, P)
% Truc cua tam pin trong he toa do the gioi (x=Dong, y=Bac, z=Len).
% M1: P.m1Zero (=90) = tam nam ngang; M1 = 0 = dung thang huong ve huong h; M1 = 180 = dung thang huong nguoc lai.
% (M1 ~ do cao mat troi khi mat troi o phia nua huong h; HOME 0,0 cua firmware = dung thang huong ve phia Dong, huong mat troi moc)
% M2 = xoay ngang quanh truc dung: huong nghieng = az0 + m2Sign*M2 (la ban).
psi = deg2rad(P.az0 + P.m2Sign*m2);
h  = [sin(psi) cos(psi) 0];      % huong ngang tam dang nghieng ve phia do
t  = [cos(psi) -sin(psi) 0];     % huong "phai" (truc nghieng M1 song song t)
th = deg2rad(P.m1Zero - m1);   % do nghieng so voi mat ngang ve huong h: M1 = 90 phang, M1 giam -> nghieng ve huong h
n  = sin(th)*h + cos(th)*[0 0 1];            % phap tuyen tam pin
uT = -(cos(th)*h - sin(th)*[0 0 1]);         % huong "tren" cua tam pin: M1 tang -> phap tuyen quay ve phia nay
uR = P.m2Sign*t;                              % huong "phai" cua tam = huong M2 tang
end
