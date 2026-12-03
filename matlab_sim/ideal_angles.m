% FILE: ideal_angles.m  -  GOC LY TUONG M1, M2
%
%   Goc de phap tuyen tam pin huong dung mat troi (da kep trong gioi han hanh trinh); dung de ve duong net dut va so sanh.
%
%   Duoc dung boi: SolarTrackerSim, run_headless_test, compare_mppt
% ============================================================================
function [t1,t2] = ideal_angles(az, el, P)
% Goc M1,M2 ly tuong de phap tuyen tam trung huong mat troi.
% M1 = do cao mat troi (90 = tam phang khi mat troi o thien dinh); M2 = huong mat troi - az0 (Dong 0, Nam 90, Tay 180).
t2 = mod(P.m2Sign*(az - P.az0), 360);
if t2 <= 180
    t1 = el;                            % tam nghieng ve phia mat troi (90 - el) do: M1 = do cao mat troi
else
    t2 = t2 - 180;
    t1 = 180 - el;                      % mat troi o phia doi dien (vd. phia Bac): nghieng nguoc huong h
end
t1 = min(max(t1, P.min1), P.max1);   % M1 chi quay 20..160 do
end
