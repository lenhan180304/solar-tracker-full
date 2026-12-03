% FILE: tracker_init.m  -  TRANG THAI BAN DAU cua bo dieu khien
%
%   Tao struct S (goc, tan so STEP, bo loc LDR, bien MPPT...) giong cac bien toan cuc trong firmware.
%
%   Duoc dung boi: SolarTrackerSim, run_headless_test, compare_mppt
% ============================================================================
function S = tracker_init(~, m1, m2)
% Trang thai ban dau cua bo dieu khien (giong cac bien toan cuc trong firmware)
S.m1 = m1; S.m2 = m2;
S.f1 = 0; S.f2 = 0; S.tf1 = 0; S.tf2 = 0;            % tan so STEP hien tai / muc tieu (Hz)
S.dir1 = false; S.dir2 = false; S.want1 = false; S.want2 = false;
S.run1 = false; S.run2 = false;
S.stg1 = 0; S.stg2 = 0;                               % 0 HOLD, 1 FINE, 2 COARSE
S.ldrF = zeros(1,4); S.ldrInit = false; S.ldr = zeros(1,4);
S.night = false; S.lowT = -1; S.brightT = -1; S.nightState = 0;
S.t = 0; S.stage2on = false; S.holdChecks = 0; S.drift = 0;
S.mpptPrev = 0; S.mpptDir1 = true; S.mpptDir2 = true; S.mpptAxis = 0; S.mpptLast = -1; S.mpptStable = 0;
S.forceNight = false; S.mpptMoves = 0; S.mp = struct('phase',0,'t0',0,'P0',0,'axis',2,'dir',[1 1],'lastProbe',0,'anchor',[0 0],'climb',0,'refP',0,'lowCnt',0,'chk',0);
S.status = 'STANDBY'; S.err1 = 0; S.err2 = 0; S.avgLight = 0; S.pv = 0; S.incDeg = NaN; S.energyWh = 0;
end
