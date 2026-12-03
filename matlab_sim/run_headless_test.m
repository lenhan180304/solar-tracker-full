% FILE: run_headless_test.m  -  KIEM THU CA NGAY KHONG GIAO DIEN
%
%   Script chay tay: mo phong 5h-19h, in so lan xoay MPPT, do lech trung binh, dien nang / ly tuong; tra ve struct R.
%   Chay:  R = run_headless_test;
%
%   Duoc dung boi: khong ai (chay tay)
% ============================================================================
function R = run_headless_test(az0, scale, verbose, mpptMode)
% Chay thu ca ngay khong can giao dien: kiem tra bo bam huong tren MATLAB.
%   az0   : huong la ban khi M2 = 0 (mac dinh theo tracker_params)
%   scale : 1 s thoi gian bo dieu khien = scale s thoi gian mat troi (mac dinh 300)
rng(1); P = tracker_params();
if nargin >= 1 && ~isempty(az0), P.az0 = az0; end
if nargin < 2 || isempty(scale), scale = 300; end
if nargin < 3, verbose = true; end
if nargin >= 4 && ~isempty(mpptMode), P.mpptMode = mpptMode; end
h0 = 5.0; h1 = 19.0;
S = tracker_init(P,P.home1,P.home2); S.night = true; S.nightState = 2; S.lowT = 0;   % da o che do ban dem tu dem truoc
N = ceil((h1-h0)*3600/scale/P.dt);
H = nan(N,9);
for k = 1:N
    hour = h0 + (k-1)*P.dt*scale/3600;
    [az,el,sun] = sun_position(P.lat,P.doy,hour);
    G = max(0,sind(el))^0.35;
    S = tracker_step(S,P,sun,G);
    [i1,i2] = ideal_angles(az,el,P);
    H(k,:) = [hour el az S.m1 S.m2 i1 i2 S.incDeg S.pv];
end
dtH = P.dt*scale/3600;
Eact = sum(H(:,9))*dtH;
Gs = max(0,sind(H(:,2))).^0.35;
Eidl = sum(P.pmax*Gs)*dtH;                      % tam luon huong thang mat troi
ok = H(:,2) > 15;
R.moves = S.mpptMoves; R.meanErr = mean(H(ok,8),'omitnan'); R.maxErr = max(H(ok,8)); R.Eact = Eact; R.Eideal = Eidl; R.eff = Eact/Eidl;
if verbose
    fprintf('MPPT %s | so lan xoay MPPT: %d (%.0f lan/gio mat troi) | ',P.mpptMode,S.mpptMoves,S.mpptMoves/(h1-h0));
    fprintf('az0 = %g | lech trung binh %.2f do, lon nhat %.2f do (khi el>15)\n', P.az0, R.meanErr, R.maxErr);
    fprintf('Nang luong: %.1f Wh / ly tuong %.1f Wh = %.1f %% | cuoi ngay M1=%.1f M2=%.1f %s\n', Eact, Eidl, 100*R.eff, S.m1, S.m2, S.status);
    for hh = [6.5 7.5 9 12 15 17 18]
        [~,j] = min(abs(H(:,1)-hh));
        fprintf('  %5.1fh  el=%5.1f az=%6.1f | M1=%6.1f (ly tuong %6.1f)  M2=%6.1f (ly tuong %6.1f) | lech %5.2f\n', hh,H(j,2),H(j,3),H(j,4),H(j,6),H(j,5),H(j,7),H(j,8));
    end
end
end
