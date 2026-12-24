% FILE: tracker_params.m  -  TOAN BO THONG SO cua mo phong
%
%   Vi do, kich thuoc co khi, quy uoc goc, ty so truyen, gioi han hanh trinh M1/M2, nguong COARSE/FINE/HOLD, MPPT,
%   thong so noi voi he thong that. Sua thong so mo phong o DAY (giu khop voi firmware src/main.cpp).
%
%   Duoc dung boi: SolarTrackerSim, tracker_step, run_headless_test, compare_mppt
% ============================================================================
function P = tracker_params()
% Thong so he thong Solar Tracker (lay tu firmware src/main.cpp + do thuc te).
% ---- Vi tri / thoi gian ----
P.lat   = 10.8;     % vi do (do) - TP.HCM. Sua theo noi dat he thong
P.doy   = 80;       % ngay trong nam (80 = 21/3)
% ---- Co khi (met) ----
P.baseSize   = 0.50;   % khung de co dinh 50 x 50 cm
P.uBar       = 0.50;   % thanh ngang khung xoay (khung chu U) 50 cm
P.uUpright   = 0.25;   % 2 thanh dung 25 cm (truc nghieng nam tren dinh)
P.panelAxle  = 0.45;   % canh DAI tam pin 45 cm // truc M1 (theo anh thuc te: tam nam ngang kieu "landscape")
P.panelLen   = 0.35;   % canh ngan 35 cm vuong goc truc M1 (tam pin 45 x 35 cm)
% ---- Quy uoc goc (GIA THIET - sua neu lap dat khac) ----
% M2 = xoay ngang (yaw): huong ngang cua tam = az0 + m2Sign*M2  (la ban, theo chieu kim dong ho tu Bac)
% M1 = nghieng: 0 = tam dung thang dung (huong ngang), 90 = nam ngang huong len troi, 180 = dung thang huong nguoc lai
P.az0    = 90;      % M2=0 -> tam huong Dong (huong mat troi moc)
P.m2Sign = -1;      % -1: M2 tang = xoay NGUOC chieu kim dong ho (nhin tu tren); 4 cam bien trai/phai doi cho nhau so voi truoc
% ---- 4 cam bien LDR o 4 goc tam pin ----
P.sensorTiltDeg = 30;  % moi cam bien nghieng ra ngoai goc nay so voi mat tam (tao chenh lech sang). THONG SO GIA DINH
P.ldrNoise      = 20;  % nhieu cam bien (thang 0-4095)
P.ldrAlpha      = 0.20;
% ---- Tam pin 20 W ----
P.pmax = 20;  P.vmp = 18;
% ---- Truyen dong (firmware) ----
P.stepDeg = 1.8; P.micro = 8;
P.gear1 = 51.0;  P.gear2 = 3.682;
P.spd1 = (360/P.stepDeg*P.micro)/360*P.gear1;   % 226.67 buoc/do
P.spd2 = (360/P.stepDeg*P.micro)/360*P.gear2;   % 16.36 buoc/do
% ---- Gioi han hanh trinh ----
% M1: 20..160 do (tong 140 do, bot 20 do moi dau so voi 0..180 cu) - giong firmware MOTOR1_MIN/MAX_ANGLE
P.min1 = 20; P.max1 = 160; P.min2 = 0; P.max2 = 180;
P.autoMin1 = 20; P.autoMax1 = 160; P.autoMin2 = 0; P.autoMax2 = 180;   % M2 (xoay) chay tu dong tron 0..180 do; chi M1 gioi han 20..160
P.slow1 = 10; P.slow2 = 10;
% ---- Nguong dieu khien (giu nguyen firmware) ----
P.hystCoarseEnter = 22; P.hystCoarseExit = 18; P.hystFineEnter = 5; P.hystHoldEnter = 3; P.holdThresh = 3;
P.k1 = 42.0; P.fmin1 = 300; P.fmax1 = 3360; P.a1 = 2400;
P.k2 = 14.4; P.fmin2 = 150; P.fmax2 = 1020; P.a2 = 840;
P.mpptStep = 0.5; P.mpptPmin = 0.10; P.mpptDead = 0.02; P.mpptInterval = 0.35;
% ---- MPPT: 'classic' = P&O cu cua firmware (0.5 do moi 0.35 s, khong bao gio dung) | 'probe' = do thua, giu lau, xoay em ----
P.mpptMode = 'probe';
P.probeDeg = 1.0;          % do - moi lan do thu 1 truc +-1 do
P.probeEvery = 30;         % giay - chu ky do thu khi cong suat dang on dinh
P.probeSettle = 1.5;       % giay - cho cong suat on dinh sau khi xoay roi moi do
P.probeGain = 0.01;        % cai thien >= 1 % moi giu vi tri moi
P.probeDrop = 0.04;        % cong suat tut >= 4 % so voi tham chieu thi do lai som
P.probeMaxExc = 3.0;       % do - khong lech qua +-3 do so voi vi tri LDR luc vao giai doan 2
P.nightEnter = 328; P.nightExit = 532; P.nightConfirm = 5; P.dayConfirm = 3;
P.dt = 0.05;   % chu ky bam huong 50 ms
% ---- Lien ket voi he thong that (SolarTrackerSim -> ESP32): goc that = offset + sign * goc mo phong ----
% Doi chieu bang lenh nho truoc: neu he that quay nguoc chieu thi doi sign = -1 (khi do nen dat offset phu hop)
% Vi tri RESET / khoi dong cua he that: ca 2 motor o 90 do (ESP32 bao M1 = M2 = 90 luc khoi dong)
P.home1 = 90; P.home2 = 90;
P.nightHome1 = 20; P.nightHome2 = 0;   % (khong con dung trong mo phong) tu the dem/don nang sang chon theo mua trong night_home.m:
                                        % mat troi trua o phia Nam -> M1 160, M2 180; o phia Bac (mua he) -> M1 20, M2 0
% QUY UOC GOC THAT: M1 = 90 do la tam pin NAM NGANG; M1 > 90 nghieng ve huong dang quay toi, M1 < 90 nghieng nguoc lai (+-75 do khi AUTO).
P.m1Zero = 90;    % goc M1 ung voi tam pin nam ngang; M2 = 90 la giua hanh trinh xoay (Dong - Nam - Tay)
P.real.m1Offset = 0; P.real.m1Sign = +1;
P.real.m2Offset = 0; P.real.m2Sign = +1;
P.real.deadband = 1.0;      % do - chenh lech nho hon nguong nay khong gui lenh (chong rung)
P.real.arriveTol = 1.5;     % do - he that coi la "da toi dich" khi |that - dich| nho hon nguong va motor dung
P.real.pollEvery = 0.33;    % giay - chu ky gui lenh goto (toi da ~3 lenh/giay)
end
