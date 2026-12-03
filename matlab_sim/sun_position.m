% FILE: sun_position.m  -  VI TRI MAT TROI theo vi do, ngay, gio
%
%   Cong thuc xap xi: tra ve phuong vi (la ban), do cao va vector don vi [Dong Bac Len].
%
%   Duoc dung boi: SolarTrackerSim, run_headless_test, compare_mppt
% ============================================================================
function [az,el,sun] = sun_position(latDeg, doy, hour)
% Vi tri mat troi (cong thuc xap xi). az: la ban (do, tu Bac theo chieu kim dong ho), el: do cao (do)
% sun: vector don vi [Dong Bac Len]
d = deg2rad(23.45*sind(360/365*(284+doy)));
phi = deg2rad(latDeg); H = deg2rad(15*(hour-12));
sinE = sin(phi)*sin(d) + cos(phi)*cos(d)*cos(H);
xe = -cos(d)*sin(H);
yn = sin(d)*cos(phi) - cos(d)*sin(phi)*cos(H);
el = asind(sinE); az = mod(atan2d(xe,yn),360);
sun = [xe yn sinE]; sun = sun/norm(sun);
end
