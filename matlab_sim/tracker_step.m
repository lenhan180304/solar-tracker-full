% FILE: tracker_step.m  -  BO DIEU KHIEN BAM NANG (chuyen the tu firmware sang MATLAB)
%
%   Mot chu ky 50 ms: doc 4 LDR (loc EMA) -> sai lech % -> COARSE/FINE/HOLD -> doc tan so STEP -> goc M1/M2;
%   chi do ban dem va MPPT (giai doan 2). Tuong ung updateAutoTracking() trong firmware.
%
%   Duoc dung boi: SolarTrackerSim, run_headless_test, compare_mppt
% ============================================================================
function S = tracker_step(S, P, sun, G)
% Mot chu ky bam huong 50 ms - chuyen the tu firmware (updateAutoTracking) sang MATLAB.
%   sun : vector don vi huong mat troi [Dong Bac Len]
%   G   : cuong do buc xa tuong doi 0..1 (da gom khi quyen + may). 0 = ban dem
dt = P.dt; S.t = S.t + dt;
[n,uR,uT] = panel_axes(S.m1, S.m2, P);

% ---------- 1. 4 cam bien LDR (TL TR BL BR) o 4 goc, nghieng ra ngoai ----------
sx = [-1 1 -1 1]; sy = [1 1 -1 -1];
b = deg2rad(P.sensorTiltDeg); raw = zeros(1,4);
for i = 1:4
    ns = cos(b)*n + sin(b)*(sx(i)*uR + sy(i)*uT)/sqrt(2);
    raw(i) = 4095*G*max(0, dot(ns, sun)) + P.ldrNoise*randn;
end
raw = min(max(raw,0),4095);
if ~S.ldrInit
    S.ldrF = raw; S.ldrInit = true;
else
    S.ldrF = P.ldrAlpha*raw + (1-P.ldrAlpha)*S.ldrF;
end
S.ldr = floor(S.ldrF + 0.5);

% ---------- 2. Sai lech & ban dem (calculateTrackingErrors) ----------
dL = (S.ldr(1)+S.ldr(3))/2; dR = (S.ldr(2)+S.ldr(4))/2;
dT = (S.ldr(1)+S.ldr(2))/2; dB = (S.ldr(3)+S.ldr(4))/2;
S.avgLight = floor((dL+dR)/2 + 0.5);
if S.avgLight < P.nightEnter
    S.brightT = -1;
    if S.lowT < 0
        S.lowT = S.t;
    elseif S.t - S.lowT >= P.nightConfirm && ~S.night
        S.night = true; S.nightState = 1;
    end
elseif S.avgLight > P.nightExit
    S.lowT = -1;
    if S.brightT < 0
        S.brightT = S.t;
    elseif S.t - S.brightT >= P.dayConfirm && S.night
        S.night = false; S.nightState = 0;
    end
else
    S.lowT = -1; S.brightT = -1;
end
if S.forceNight                                      % nut NIGHT (mo phong): ep vao che do ban dem nhu thiet bi that
    S.lowT = -1; S.brightT = -1;
    if ~S.night, S.night = true; S.nightState = 1; end
end
if S.night
    S.err1 = 0; S.err2 = 0;
else
    S.err2 = 100*(dL-dR)/max(dL+dR,1);     % Trai/Phai -> Motor 2
    S.err1 = 100*(dT-dB)/max(dT+dB,1);     % Tren/Duoi -> Motor 1
end

% ---------- 3. Cong suat tam pin ----------
S.incDeg = acosd(min(1,max(-1,dot(n,sun))));
S.pv = max(0, P.pmax*G*max(0,dot(n,sun)));
S.energyWh = S.energyWh + S.pv*dt/3600;

% ---------- 4. Ban dem: ve tu the don nang sang hom sau (chon theo mua, xem night_home.m) ----------
if S.night
    S.stg1 = 0; S.stg2 = 0; S.stage2on = false; S.holdChecks = 0; S.drift = 0;
    [h1, h2] = night_home(P);
    e1 = h1 - S.m1; e2 = h2 - S.m2;
    at1 = abs(e1) <= 0.2; at2 = abs(e2) <= 0.2;
    if at1 && at2
        S.nightState = 2; S.status = 'NIGHT_HOLD'; S.tf1 = 0; S.tf2 = 0;
    else
        S.nightState = 1; S.status = sprintf('NIGHT HOMING (%g/%g)', h1, h2);
        if ~at1
            S.want1 = e1 > 0;                          % quay ve phia tu the dem (len hoac xuong)
            if abs(e1) <= P.slow1
                S.tf1 = P.fmin1;
            else
                S.tf1 = min(max(P.fmin1 + (P.fmax1*0.5-P.fmin1)*(abs(e1)/90), P.fmin1), P.fmax1*0.6);
            end
        else
            S.tf1 = 0;
        end
        if ~at2
            S.want2 = e2 > 0;
            if abs(e2) <= P.slow2
                S.tf2 = P.fmin2;
            else
                S.tf2 = min(max(P.fmin2 + (P.fmax2*0.5-P.fmin2)*(abs(e2)/90), P.fmin2), P.fmax2*0.6);
            end
        else
            S.tf2 = 0;
        end
    end
    S = ramp_and_move(S, P);
    return
end

% ---------- 5. Ban ngay: Giai doan 1 (LDR) / Giai doan 2 (MPPT) ----------
if ~S.stage2on
    S = coarse_fine(S, P);
    if S.stg1 == 0 && S.stg2 == 0 && abs(S.err1) <= P.holdThresh && abs(S.err2) <= P.holdThresh
        S.holdChecks = S.holdChecks + 1;
        if S.holdChecks >= 3
            S.stage2on = true; S.mpptPrev = S.pv; S.mpptStable = 0; S.drift = 0;
            S.mp.phase = 0; S.mp.anchor = [S.m1 S.m2]; S.mp.lastProbe = S.t - P.probeEvery + 3; S.mp.climb = 0; S.mp.lowCnt = 0; S.mp.chk = S.t;
        end
    else
        S.holdChecks = 0;
    end
else
    if strcmp(P.mpptMode,'probe'), S = mppt_probe(S, P, G, n, sun); else, S = mppt_step(S, P, G, n, sun); end
end
S = ramp_and_move(S, P);
end

% ======================================================================
function S = coarse_fine(S, P)
a1 = abs(S.err1); a2 = abs(S.err2);
S.stg1 = next_stage(S.stg1, a1, P);
S.stg2 = next_stage(S.stg2, a2, P);
if S.stg1 == 2 || S.stg2 == 2
    S.status = 'COARSE TRACKING';
elseif S.stg1 == 1 || S.stg2 == 1
    S.status = 'FINE TRACKING';
else
    S.status = 'HOLD POSITION';
end
% Motor 1 (nghieng)
if S.stg1 ~= 0
    S.want1 = S.err1 > 0;
    S.tf1 = min(max(P.k1*a1, P.fmin1), P.fmax1);
    if S.want1
        if S.m1 >= P.autoMax1
            S.tf1 = 0;
        elseif S.m1 >= P.autoMax1 - P.slow1
            S.tf1 = P.fmin1;
        end
    else
        if S.m1 <= P.autoMin1
            S.tf1 = 0;
        elseif S.m1 <= P.autoMin1 + P.slow1
            S.tf1 = P.fmin1;
        end
    end
else
    S.tf1 = 0;
end
% Motor 2 (xoay ngang)
if S.stg2 ~= 0
    % Tam pin nga ra SAU (M1 > 90: phap tuyen nghieng ve phia nguoc huong h) thi chieu sua cua M2 dao nguoc:
    % mat troi o Dong Nam / Tay Nam chi toi duoc bang cach nga ra sau, neu khong dao chieu M2 se chay nguoc ra gioi han 0/180.
    S.want2 = xor(S.err2 < 0, S.m1 > P.m1Zero);
    S.tf2 = min(max(P.k2*a2, P.fmin2), P.fmax2);
    if S.want2
        if S.m2 >= P.autoMax2
            S.tf2 = 0;
        elseif S.m2 >= P.autoMax2 - P.slow2
            S.tf2 = P.fmin2;
        end
    else
        if S.m2 <= P.autoMin2
            S.tf2 = 0;
        elseif S.m2 <= P.autoMin2 + P.slow2
            S.tf2 = P.fmin2;
        end
    end
else
    S.tf2 = 0;
end
end

function st = next_stage(st, a, P)
if st == 0
    if a > P.hystCoarseEnter
        st = 2;
    elseif a > P.hystFineEnter
        st = 1;
    end
elseif st == 1
    if a > P.hystCoarseEnter
        st = 2;
    elseif a <= P.hystHoldEnter
        st = 0;
    end
else
    if a < P.hystCoarseExit
        if a <= P.hystHoldEnter
            st = 0;
        else
            st = 1;
        end
    end
end
end

function S = mppt_step(S, P, G, n, sun)
if abs(S.err1) > 5 || abs(S.err2) > 5
    S.drift = S.drift + 1;
    if S.drift >= 2
        S.stage2on = false; S.holdChecks = 0; S.mpptStable = 0; S.drift = 0;
        return
    end
else
    S.drift = 0;
end
if S.pv >= P.mpptPmin
    if S.mpptLast < 0 || S.t - S.mpptLast >= P.mpptInterval
        S.mpptLast = S.t;
        pm = P.pmax*G*max(0,dot(n,sun));
        currP = max(0, mean(pm + 0.01*randn(1,5)));      % trung binh 5 mau, nhieu INA219 ~10 mW
        dP = currP - S.mpptPrev;
        if abs(dP) <= P.mpptDead
            S.mpptStable = S.mpptStable + 1;
            if S.mpptStable >= 3
                S.status = 'MPPT Pmax';
            else
                S.status = 'MPPT P&O';
            end
        else
            S.mpptStable = 0; S.status = 'MPPT P&O';
        end
        if dP < -P.mpptDead
            if S.mpptAxis == 0
                S.mpptDir2 = ~S.mpptDir2;
            else
                S.mpptDir1 = ~S.mpptDir1;
            end
        end
        if S.mpptAxis == 0
            S.m2 = min(max(S.m2 + P.mpptStep*(2*S.mpptDir2-1), P.min2), P.max2); S.mpptAxis = 1;
        else
            S.m1 = min(max(S.m1 + P.mpptStep*(2*S.mpptDir1-1), P.min1), P.max1); S.mpptAxis = 0;
        end
        S.mpptPrev = currP; S.mpptMoves = S.mpptMoves + 1;
    end
else
    S.status = 'HOLD POSITION'; S.mpptStable = 0; S.mpptPrev = S.pv;
end
end

function pm = meas_power(P, G, n, sun)
% trung binh 16 mau cong suat (nhieu INA219 ~10 mW moi mau) - o firmware doc 16 mau cach 5 ms
pm = max(0, mean(P.pmax*G*max(0,dot(n,sun)) + 0.01*randn(1,16)));
end

function S = mppt_probe(S, P, G, n, sun)
% MPPT moi: DO THUA - GIU LAU - XOAY EM. Phan lon thoi gian tam pin dung yen; moi probeEvery giay thu +-probeDeg
% mot truc (luan phien), doi on dinh roi so voi cong suat truoc khi xoay: tot hon >= 1 % thi giu (va thu tiep cung chieu),
% con lai thi tra ve. Khong bao gio lech qua probeMaxExc so voi vi tri LDR.
if abs(S.err1) > 5 || abs(S.err2) > 5            % lech quang hoc -> ve giai doan 1 (nhu ban cu)
    S.drift = S.drift + 1;
    if S.drift >= 2, S.stage2on = false; S.holdChecks = 0; S.drift = 0; S.mp.phase = 0; return, end
else
    S.drift = 0;
end
if S.pv < P.mpptPmin, S.status = 'HOLD POSITION'; S.mp.phase = 0; return, end
mp = S.mp; moving = S.run1 || S.run2;
switch mp.phase
    case 0   % HOLD: dung yen
        S.status = 'MPPT Pmax';
        if S.t - mp.chk >= 1.0
            mp.chk = S.t; pnow = meas_power(P,G,n,sun);
            if mp.refP <= 0, mp.refP = pnow; end
            if pnow < mp.refP*(1-P.probeDrop), mp.lowCnt = mp.lowCnt + 1; else, mp.lowCnt = 0; end
            if pnow > mp.refP, mp.refP = pnow; end
            early = mp.lowCnt >= 2;                  % cong suat tut >= 4 % hai lan lien tiep -> do lai ngay
            if early || S.t - mp.lastProbe >= P.probeEvery
                mp.P0 = pnow; mp.axis = 3 - mp.axis; mp.lowCnt = 0;   % luan phien 2 truc
                ang = [S.m1 S.m2]; ax = mp.axis; d = mp.dir(ax);
                tgt = ang(ax) + d*P.probeDeg;
                if abs(tgt - mp.anchor(ax)) > P.probeMaxExc, mp.dir(ax) = -d; d = -d; tgt = ang(ax) + d*P.probeDeg; end
                if abs(tgt - mp.anchor(ax)) > P.probeMaxExc, mp.lastProbe = S.t; S.mp = mp; return, end
                if ax == 1, S.m1 = min(max(tgt,P.min1),P.max1); else, S.m2 = min(max(tgt,P.min2),P.max2); end
                S.mpptMoves = S.mpptMoves + 1; mp.t0 = S.t; mp.phase = 1; S.status = 'MPPT P&O';
            end
        end
    case 1   % cho on dinh roi do so sanh
        S.status = 'MPPT P&O';
        if S.t - mp.t0 >= P.probeSettle
            p1 = meas_power(P,G,n,sun); ax = mp.axis; d = mp.dir(ax);
            if p1 >= mp.P0*(1+P.probeGain)           % tot hon: giu, thu tiep cung chieu (toi da 5 lan)
                mp.refP = p1; mp.climb = mp.climb + 1;
                mp.lastProbe = S.t - P.probeEvery + 2.5; mp.phase = 0; mp.chk = S.t;
                if mp.climb >= 5, mp.climb = 0; mp.lastProbe = S.t; end
                mp.axis = 3 - mp.axis;                % giu nguyen truc: do thu lai chinh truc nay lan sau
            else                                      % khong tot hon: tra ve, doi chieu truc nay
                if ax == 1, S.m1 = min(max(S.m1 - d*P.probeDeg,P.min1),P.max1); else, S.m2 = min(max(S.m2 - d*P.probeDeg,P.min2),P.max2); end
                S.mpptMoves = S.mpptMoves + 1; mp.dir(ax) = -d; mp.climb = 0;
                mp.t0 = S.t; mp.phase = 2;
            end
        end
    case 2   % da tra ve: cho on dinh roi quay lai giu
        if S.t - mp.t0 >= P.probeSettle
            mp.refP = meas_power(P,G,n,sun); mp.lastProbe = S.t; mp.phase = 0; mp.chk = S.t;
        end
end
S.mp = mp;
end

function S = ramp_and_move(S, P)
dt = P.dt;
[S.tf1,S.f1,S.dir1,S.run1] = ramp_axis(S.tf1,S.f1,S.dir1,S.want1,S.run1,S.m1,P.min1,P.max1,P.fmin1,P.a1,20,dt);
[S.tf2,S.f2,S.dir2,S.run2] = ramp_axis(S.tf2,S.f2,S.dir2,S.want2,S.run2,S.m2,P.min2,P.max2,P.fmin2,P.a2,15,dt);
% tich phan goc: so xung = f*dt, moi xung = 1/(buoc/do) do
if S.run1, S.m1 = min(max(S.m1 + (2*S.dir1-1)*S.f1*dt/P.spd1, P.min1), P.max1); end
if S.run2, S.m2 = min(max(S.m2 + (2*S.dir2-1)*S.f2*dt/P.spd2, P.min2), P.max2); end
end

function [tf,f,dir,run] = ramp_axis(tf,f,dir,want,run,ang,amin,amax,fmin,accMax,revFreq,dt)
% updateMotorSpeedRamp() cua firmware: dao chieu an toan + gia toc gioi han
req = tf > 0;
if req
    if want && ang >= amax, req = false; end
    if ~want && ang <= amin, req = false; end
end
if req && run && (want ~= dir)
    tf = 0;
    if f <= revFreq, dir = want; end
elseif req
    if ~run && f <= 0, dir = want; end
else
    tf = 0;
end
f = f + min(max(tf - f, -accMax*dt), accMax*dt);
if tf == 0 && f < fmin*0.4, f = 0; end
run = f > 0;
end
