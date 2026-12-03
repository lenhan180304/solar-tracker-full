% FILE: compare_mppt.m  -  SO SANH 2 PHUONG AN MPPT
%
%   Script chay tay: P&O lien tuc (classic) va P&O do thua (probe) trong 20 phut; in so lan xoay, quang duong xoay,
%   dien nang, do lech. Chay:  compare_mppt
%
%   Duoc dung boi: khong ai (chay tay)
% ============================================================================
function compare_mppt()
% So sanh MPPT cu (classic: 0.5 do moi 0.35 s) va MPPT moi (probe: do thua, giu lau) o THOI GIAN THUC (mat troi dich 15 do/gio).
% Bat dau o gan huong mat troi luc 10:30, chay 20 phut, do: so lan xoay, quang duong xoay, dien nang, do lech trung binh.
P = tracker_params(); dur = 1200;
for m = {'classic','probe'}
    P.mpptMode = m{1}; rng(3);
    [az,el,~] = sun_position(P.lat,P.doy,10.5); [i1,i2] = ideal_angles(az,el,P);
    S = tracker_init(P,i1+8,i2+3); S.night = false; S.nightState = 0;
    N = round(dur/P.dt); path = 0; moves = 0; E = 0; dev = zeros(N,1); st2 = -1; prev = [S.m1 S.m2];
    for k = 1:N
        hour = 10.5 + (k-1)*P.dt/3600;
        [~,e,sun] = sun_position(P.lat,P.doy,hour); G = max(0,sind(e))^0.35;
        S = tracker_step(S,P,sun,G);
        d = [S.m1 S.m2] - prev; path = path + sum(abs(d)); prev = [S.m1 S.m2];
        if S.stage2on && st2 < 0, st2 = S.t; end
        E = E + S.pv*P.dt/3600; dev(k) = S.incDeg;
    end
    fprintf('%-8s | vao giai doan 2 luc %.0f s | so lan MPPT xoay: %3d | tong goc da xoay: %5.1f do | dien nang %.3f Wh | lech TB %.2f do\n', ...
        m{1}, st2, S.mpptMoves, path, E, mean(dev));
end
end
