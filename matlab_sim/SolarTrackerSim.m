    % FILE: SolarTrackerSim.m  -  CHUONG TRINH CHINH cua mo phong MATLAB
%
%   Giao dien 3D + do thi mo phong he thong bam nang 2 truc: mat troi ao (theo ngay / Az-El / chuot),
%   bo dieu khien tam pin giong firmware, va (tuy chon) lien ket voi he thong THAT qua Wi-Fi.
%   Chay:  SolarTrackerSim   (xem them README_SolarTrackerSim.md)
%
%   Duoc dung boi: tracker_params, tracker_init, tracker_step, sun_position, sun_from_azel, panel_axes, ideal_angles, ESP32Link
% ============================================================================
function SolarTrackerSim(varargin)
% SolarTrackerSim - Mo phong 3D he thong Solar Tracker 2 truc (ESP32) tren MATLAB, dong bo voi he thong that.
%   Che do MAT TROI: theo ngay (tu chay) | Az/El (thanh truot) | CHUOT (bam/keo trong hinh 3D).
%   Bo dieu khien cua tam pin AO giong firmware: 4 LDR -> sai lech % -> COARSE/FINE/HOLD -> ramp STEP -> goc (51:1 va 3.682:1).
%
%   Ket noi he thong that (Wi-Fi noi bo, UDP): nhap IP roi bam KET NOI.
%     - Thiet bi o che do THAT (AUTO, cam bien that): MATLAB CHI GIAM SAT - ve them "mo hinh that" ban trong suot.
%     - Thiet bi o che do MO PHONG (bat bang nut SIM tren man hinh TFT / cong tac tren web, MATLAB khong tu bat duoc):
%       mo hinh that chay theo mo hinh ao; che do chuot cho phep lenh moi chi khi mo hinh THAT da toi dich.
%   SolarTrackerSim                     mo giao dien
%   SolarTrackerSim('Snapshot','a.png','AutoFrames',150,'Hour',9)   chay khong hien cua so, luu anh
P = tracker_params();
ip = inputParser;
addParameter(ip,'Scale',60); addParameter(ip,'AutoFrames',0);
addParameter(ip,'Snapshot',''); addParameter(ip,'Hour',9); addParameter(ip,'Speed',5); addParameter(ip,'TestModes',false); addParameter(ip,'Profile',false); addParameter(ip,'Shot','');
addParameter(ip,'AutoLink',''); addParameter(ip,'TestLink',false); addParameter(ip,'TestReset',false); addParameter(ip,'Mode',2);
parse(ip,varargin{:}); o = ip.Results;
headless = ~isempty(o.Snapshot);

% ---------------- trang thai ----------------
playSpeed = o.Speed; mode = o.Mode; running = true; cloud = 0;   % mode 1 = theo ngay, 2 = Az/El, 3 = CHUOT
speedList = [1 10 60 300 600]; speedIdx = find(speedList == o.Scale,1); if isempty(speedIdx), speedIdx = 3; end
hMin = 5.0; hMax = 19.0; hour = o.Hour;
[manAz,manEl] = sun_position(P.lat,P.doy,o.Hour); if manEl < 10, manEl = 40; end   % vi tri mat troi ban dau
S = []; sunAz = manAz; sunEl = manEl; sun = sun_from_azel(sunAz,sunEl); G = 0;
HN = 8000; Hh = nan(HN,8); hc = 0; stepCount = 0;
appliedAz = manAz; appliedEl = manEl; idleT = 10; ignoredCnt = 0; lockOn = true; progSet = false; hGhost = []; dragging = false;
lastLim = [0 1]; frames = 0;
rotating = false; rotStart = [0 0]; viewStart = [-38 24];   % xoay goc nhin 3D bang chuot
% lien ket he thong that
link = ESP32Link(); linked = false; devAlive = false; devSim = false; wasSim = false; realA = [NaN NaN]; isRun = [false false];
tLost = []; tRetry = tic;   % tu noi lai khi mat lien lac
devOwner = 'NONE'; devEs = false; devAuto = true; devSt = ''; devLdr = [0 0 0 0]; devRaw = [0 0 0 0]; devSat = false; devNight = false; lastSat = false; lnkTgt = [NaN NaN];
tGoto = tic; tPing = tic; alt = false; lnkMsg = 'Chua ket noi (chi mo phong)';
nightBtn = []; netPop = []; ipEdit = []; lnkBtn = []; lnkTxt = []; hSl = []; aSl = []; eSl = []; modePop = [];
hYaw = []; hTilt = []; hSun = []; hRay = []; hSens = gobjects(1,4); zYaw = 0.12; R0 = 0.85;   % R0: ban kinh ve mat troi (m)
hYawR = []; hTiltR = [];
if mode == 1, [appliedAz,appliedEl] = sun_position(P.lat,P.doy,hour); appliedEl = max(appliedEl,-5); end
resetSim();

% ---------------- giao dien ----------------
fig = figure('Name','Solar Tracker Sim','NumberTitle','off','Color','w','Position',[40 40 1500 900], ...
    'Visible',onoff(~headless),'CloseRequestFcn',@(~,~)closeReq());
set(fig,'GraphicsSmoothing','off');
ax = axes('Parent',fig,'Position',[0.02 0.375 0.52 0.565],'SortMethod','childorder','Clipping','off'); hold(ax,'on'); daspect(ax,[1 1 1]); grid(ax,'on');
zlabel(ax,'Len'); view(ax,[-38 24]);   % bo nhan truc Dong/Bac: da co nhan la ban N/E/S/W tren mat dat
xlim(ax,[-0.9 0.9]); ylim(ax,[-0.9 0.9]); zlim(ax,[0 1.2]);
title(ax,{'Solar Tracker - mo hinh AO (dac) va mo hinh THAT (ban trong suot, cam)', ...
    'Keo chuot: xoay 3D (che do CHUOT: chuot phai) | Cuon: phong to | Nhap dup: dat lai'},'FontSize',9);
drawScene();

a1 = axes('Parent',fig,'Position',[0.60 0.82 0.37 0.15]); hold(a1,'on'); grid(a1,'on');
l1 = plot(a1,nan,nan,'r-','LineWidth',1.6); l2 = plot(a1,nan,nan,'b-','LineWidth',1.6);
l1i = plot(a1,nan,nan,'r:','LineWidth',1.2); l2i = plot(a1,nan,nan,'b:','LineWidth',1.2);
ylabel(a1,'Goc (do)'); ylim(a1,[0 180]); title(a1,'Goc: M1 nghieng (do) | M2 ngang (xanh) | net dut = ly tuong','FontSize',8);
a2 = axes('Parent',fig,'Position',[0.60 0.63 0.37 0.15]); hold(a2,'on'); grid(a2,'on');
l3 = plot(a2,nan,nan,'r-','LineWidth',1.4); l4 = plot(a2,nan,nan,'b-','LineWidth',1.4);
yline(a2,[3 -3],'k:'); yline(a2,[5 -5],'m:'); ylabel(a2,'Sai lech LDR (%)'); ylim(a2,[-60 60]);
title(a2,'Sai lech LDR: tren-duoi (do) | trai-phai (xanh); nguong 3% / 5%','FontSize',8);
a3 = axes('Parent',fig,'Position',[0.60 0.44 0.37 0.15]); hold(a3,'on'); grid(a3,'on');
l5 = plot(a3,nan,nan,'Color',[0 .6 0],'LineWidth',1.6); ylabel(a3,'Cong suat PV (W)'); ylim(a3,[0 22]);
a4 = axes('Parent',fig,'Position',[0.635 0.17 0.10 0.20]);
bars = bar(a4,[0 0 0 0],'FaceColor','flat','CData',repmat([.95 .7 .1],4,1)); set(a4,'XTickLabel',{'TL','TR','BL','BR'}); ylim(a4,[0 1050]); hold(a4,'on'); yline(a4,977,'r--'); title(a4,'LDR (0-1000, tran ADC ~ 977)','FontSize',8);
txt = uicontrol(fig,'Style','text','Units','normalized','Position',[0.76 0.14 0.23 0.28],'HorizontalAlignment','left', ...
    'FontName','Consolas','FontSize',9,'BackgroundColor','w');

% ---------------- dieu khien mat troi (bo cuc theo tung HANG, khong chong len nhau) ----------------
pn = uipanel(fig,'Units','normalized','Position',[0.01 0.005 0.575 0.325],'Title','Dieu khien mat troi');
uic('text',[0.01 0.87 0.09 0.10],'Che do:');
modePop = uic('popupmenu',[0.10 0.87 0.27 0.11],{'Mat troi theo ngay (tu chay)','Huong mat troi (Az/El)','CHUOT: bam/keo trong hinh 3D'},@(s,~)setMode(s.Value),mode);
uic('text',[0.39 0.87 0.08 0.10],'Toc do:');
uic('popupmenu',[0.47 0.87 0.13 0.11],{'x1','x10','x60','x300','x600'},@(s,~)setSpeed(s.Value),speedIdx);
uic('checkbox',[0.62 0.87 0.37 0.11],'Khoa: bo qua lenh moi khi chua xong',@(s,~)lockCb(s),1);
[~,hSl] = slider(0.73,'Gio trong ngay (h)',hMin,hMax,hour,@(v)setHour(v),'%.1f h');
[~,aSl] = slider(0.59,'Huong Az (do la ban)',0,360,manAz,@(v)setAz(v),'%.0f deg');
[~,eSl] = slider(0.45,'Do cao El (do)',-5,90,manEl,@(v)setEl(v),'%.0f deg');
[~,cSl] = slider(0.31,'May che (0-1)',0,1,0,@(v)setCloud(v),'%.2f');
nightBtn = uic('togglebutton',[0.01 0.05 0.19 0.18],'NIGHT (mo phong)',@(s,~)toggleNight(s));
uic('pushbutton',[0.22 0.05 0.17 0.18],'Dung/Chay',@(~,~)toggleRun());
uic('pushbutton',[0.41 0.05 0.17 0.18],'Reset',@(~,~)resetAll());
uic('pushbutton',[0.60 0.05 0.29 0.18],'Nguon sang ngau nhien',@(~,~)randomSun());
% ---------------- ket noi he thong THAT ----------------
lp = uipanel(fig,'Units','normalized','Position',[0.60 0.01 0.39 0.125],'Title','Ket noi he thong that (Wi-Fi, khong cap)');
netPop = uicontrol(lp,'Style','popupmenu','Units','normalized','Position',[0.02 0.52 0.29 0.38],'String',{'Tu tim ESP32 (Wi-Fi nha / SOLAR_TRACKER)','SOLAR_TRACKER (IP co dinh)','Nhap IP thu cong'},'FontSize',8,'Callback',@(~,~)netChoose());
ipEdit = uicontrol(lp,'Style','edit','Units','normalized','Position',[0.32 0.52 0.17 0.38],'String','tu dong','FontSize',8,'Enable','off');
lnkBtn = uicontrol(lp,'Style','togglebutton','Units','normalized','Position',[0.50 0.52 0.48 0.38],'String','KET NOI','FontSize',9,'FontWeight','bold','Callback',@(s,~)toggleLink(s));
uicontrol(lp,'Style','pushbutton','Units','normalized','Position',[0.02 0.05 0.22 0.38],'String','DUNG MOTOR','FontSize',8,'FontWeight','bold','ForegroundColor',[.8 0 0],'Callback',@(~,~)emergencyStop());
uicontrol(lp,'Style','pushbutton','Units','normalized','Position',[0.26 0.05 0.24 0.38],'String','CAN BANG SANG','FontSize',8,'FontWeight','bold','Callback',@(~,~)calBalance());
lnkTxt = uicontrol(lp,'Style','text','Units','normalized','Position',[0.52 0.02 0.47 0.42],'String',lnkMsg,'HorizontalAlignment','left','FontSize',8);
if ~isempty(o.AutoLink)
    if strcmpi(o.AutoLink,'auto'), set(netPop,'Value',1); else, set(ipEdit,'String',o.AutoLink); set(netPop,'Value',3); set(ipEdit,'Enable','on'); end
    if doLink(true), set(lnkBtn,'Value',1); end
end
set(fig,'WindowButtonDownFcn',@(~,~)mouseDown(),'WindowButtonMotionFcn',@(~,~)mouseMove(),'WindowButtonUpFcn',@(~,~)mouseUp(), ...
    'WindowScrollWheelFcn',@(~,e)zoomWheel(e));

% ---------------- vong lap ----------------
frames = 0; tm = zeros(0,3);
tLast = tic; acc = 0; tTest = tic; testStage = 0; testLog = {}; tAccept = []; acceptedAfterWait = false;
while isvalid(fig)
    tA = tic;
    % mo phong chay theo DONG HO THAT: giat/lag khi ve hinh khong lam cham mo phong
    ps = playSpeed; if linked && devSim, ps = 1; end      % noi he that: mo hinh ao chay DUNG thoi gian that de motor ao = motor that
    acc = acc + min(toc(tLast),0.25)*ps; tLast = tic;
    nSteps = min(floor(acc/P.dt),40); acc = acc - nSteps*P.dt;
    if running
        for k = 1:nSteps, advance(); end
    end
    if linked, linkTick(); end
    t1 = toc(tA); tB = tic;
    updateView();
    t2 = toc(tB);
    frames = frames + 1;
    if o.TestLink, runLinkTest(); end
    if o.TestReset, runResetTest(); end
    if headless || o.AutoFrames > 0
        if frames >= max(o.AutoFrames,1)
            if o.Profile, reportProfile(tm); end
            if o.TestLink, printLinkTest(); end
            if o.TestReset, fprintf('--- KIEM THU RESET ---\n'); fprintf('%s\n',testLog{:}); end
            if linked, link.close(); linked = false; end
            if ~isempty(o.Shot), drawnow; pause(0.5); imwrite(getframe(fig).cdata,o.Shot); end   % chup ca thanh dieu khien
            if headless, exportgraphics(fig,o.Snapshot,'Resolution',110); end
            if isvalid(fig), delete(fig); end
            return
        end
    end
    if o.TestModes     % kiem thu tu dong: doi che do, nhan lenh khi dang ban
        if frames == 20, set(modePop,'Value',3); feval(get(modePop,'Callback'),modePop,[]); end
        if frames == 25, requestSun(250,30); end            % lenh dau: chap nhan
        if frames == 28, requestSun(120,60); end            % lenh moi khi dang ban: phai bi bo qua
        if frames == 80, set(modePop,'Value',1); feval(get(modePop,'Callback'),modePop,[]); end
        if frames == 100, set(modePop,'Value',2); feval(get(modePop,'Callback'),modePop,[]); end
        if frames == 110, set(aSl,'Value',200); end          % thanh truot Az: phai di qua requestSun
        if frames == 120, randomSun(); end
        if frames == 135, idleT = 10; pickSun(); end         % thu ham chuot (tia tu CurrentPoint cua truc)
        if frames == 150, fprintf('TestModes: bo qua %d lenh; applied Az=%.0f El=%.0f; busy=%d\n',ignoredCnt,appliedAz,appliedEl,busy()); end
    end
    tC = tic; drawnow limitrate; pause(0.005); tm(end+1,:) = [t1 t2 toc(tC)];
end

% ====================== ham long ======================
    function reportProfile(tm)
        tot = sum(tm,2); [~,ix] = sort(tot,'descend');
        fprintf('Khung hinh: trung binh %.1f ms (step %.1f | view %.1f | draw %.1f), p95 %.1f ms, max %.1f ms\n', 1e3*mean(tot),1e3*mean(tm(:,1)),1e3*mean(tm(:,2)),1e3*mean(tm(:,3)),1e3*prctile(tot,95),1e3*max(tot));
        big = find(tot > 0.05); fprintf('Khung > 50 ms tai: '); fprintf('%d ',big); fprintf('\n');
        fprintf('5 khung cham nhat: '); fprintf('#%d=%.0fms ',[ix(1:min(5,numel(ix)))'; 1e3*tot(ix(1:min(5,numel(ix))))']); fprintf('\n');
    end
    function toggleNight(h)
        S.forceNight = logical(get(h,'Value'));          % bat: mo hinh ao vao NIGHT (ve 0 deg, he that theo neu dang MO PHONG); tat: tu nhan ban ngay theo anh sang
        if ~S.forceNight, S.lowT = -1; S.brightT = -1; end
    end
    function resetSim()
        S = tracker_init(P,P.home1,P.home2); S.night = true; S.nightState = 2; S.lowT = 0;     % dat lai: 2 motor 90 do (nhu he that khi khoi dong)
        if appliedEl > 5, S.night = false; S.nightState = 0; end
        Hh(:) = nan; hc = 0; stepCount = 0; idleT = 10;
        if ~isempty(nightBtn), set(nightBtn,'Value',0); end
    end
    function sc = effScale()
        sc = speedList(speedIdx);
        if linked && devSim, sc = min(sc,600); end         % x600 = mat troi 2.5 do/s: motor that van theo kip (M1 ~6 do/s, M2 ~22 do/s)
    end
    function advance()
        if mode == 1                                       % mat troi tu chay theo ngay
            hour = hour + P.dt*effScale()/3600; if hour > hMax, hour = hMin; Hh(:) = nan; hc = 0; end
            [appliedAz,appliedEl] = sun_position(P.lat,P.doy,hour); appliedEl = max(appliedEl,-5);
        end
        sunAz = appliedAz; sunEl = appliedEl; sun = sun_from_azel(sunAz,sunEl);
        G = max(0,sind(sunEl))^0.35*(1-0.85*cloud);
        S = tracker_step(S,P,sun,G);
        % theo doi viec thuc thi: dong co dang chay (hoac dang duoc lenh chay) = dang BAN.
        % Dung o gioi han hanh trinh (tan so muc tieu = 0) thi KHONG tinh la ban, tranh ket vinh vien.
        if S.run1 || S.run2 || S.tf1 > 0 || S.tf2 > 0 || S.night && S.nightState == 1
            idleT = 0;
        else
            idleT = idleT + P.dt;
        end
        stepCount = stepCount + 1;
        if mod(stepCount,4) == 0
            hc = hc + 1; if hc > HN, Hh(1:end-1,:) = Hh(2:end,:); hc = HN; end
            [i1,i2] = ideal_angles(sunAz,sunEl,P);
            Hh(hc,:) = [S.t S.m1 S.m2 i1 i2 S.err1 S.err2 S.pv];
        end
    end
    function updateView()
        if isempty(sun) || all(sun == 0), return; end
        % khung xoay (yaw) theo M2, truc nghieng theo M1
        [~,~,~,h,t] = panel_axes(S.m1,S.m2,P);
        set(hYaw,'Matrix',[t(:) h(:) [0;0;1] [0;0;zYaw]; 0 0 0 1] );
        set(hTilt,'Matrix',makehgtform('translate',[0 0 P.uUpright])*makehgtform('xrotate',deg2rad(90-(P.m1Zero-S.m1))));
        % mo hinh THAT (ban trong suot): chi hien khi dang nhan ban tin tu thiet bi
        if linked && devAlive && all(isfinite(realA))
            r1 = (realA(1)-P.real.m1Offset)/P.real.m1Sign; r2 = (realA(2)-P.real.m2Offset)/P.real.m2Sign;
            [~,~,~,h2,t2v] = panel_axes(r1,r2,P);
            set(hYawR,'Visible','on','Matrix',[t2v(:) h2(:) [0;0;1] [0;0;zYaw]; 0 0 0 1]);
            set(hTiltR,'Matrix',makehgtform('translate',[0 0 P.uUpright])*makehgtform('xrotate',deg2rad(90-(P.m1Zero-r1))));
        else
            set(hYawR,'Visible','off');
        end
        c0 = [0 0 zYaw+P.uUpright]; sp = c0 + R0*sun;
        set(hSun,'XData',sp(1),'YData',sp(2),'ZData',sp(3));
        set(hRay,'XData',[c0(1) sp(1)],'YData',[c0(2) sp(2)],'ZData',[c0(3) sp(3)]);
        if sunEl < 0, set(hSun,'Visible','off'); set(hRay,'Visible','off'); else, set(hSun,'Visible','on'); set(hRay,'Visible','on'); end
        if mod(frames,3) ~= 0, return; end      % phan nang (do thi, chu) chi cap nhat 1/3 so khung hinh cho muot
        if mode == 1                            % o che do theo ngay, cac thanh truot chay theo mat troi
            progSet = true; set(hSl,'Value',min(hMax,max(hMin,hour))); progSet = false; syncSliders();
        end
        for q = 1:4
            v = S.ldr(q)/4095; set(hSens(q),'MarkerFaceColor',[min(1,0.15+v) min(1,0.15+0.85*v) 0.1]);
        end
        x = Hh(1:hc,1);
        if hc > 1
            set(l1,'XData',x,'YData',Hh(1:hc,2)); set(l2,'XData',x,'YData',Hh(1:hc,3));
            set(l1i,'XData',x,'YData',Hh(1:hc,4)); set(l2i,'XData',x,'YData',Hh(1:hc,5));
            set(l3,'XData',x,'YData',Hh(1:hc,6)); set(l4,'XData',x,'YData',Hh(1:hc,7)); set(l5,'XData',x,'YData',Hh(1:hc,8));
            lim = [max(0,x(end)-60) max(60,x(end))];          % cua so 60 s truot theo thoi gian
            if any(lim ~= lastLim), set([a1 a2 a3],'XLim',lim); lastLim = lim; end
        end
        if linked
            if ~devAlive
                set(lnkTxt,'String','MAT TIN HIEU tu thiet bi (kiem tra Wi-Fi)');
            elseif devSim
                set(lnkTxt,'String',sprintf('MO PHONG | THAT M1 %.1f M2 %.1f | dich %.1f / %.1f | lech %.1f / %.1f deg',realA(1),realA(2),lnkTgt(1),lnkTgt(2),lnkTgt(1)-realA(1),lnkTgt(2)-realA(2)));
            else
                set(lnkTxt,'String',sprintf('THAT (chi giam sat) | M1 %.1f M2 %.1f | %s%s',realA(1),realA(2),devSt,iff(devNight,'  [DANG O CHE DO NIGHT]','')));
            end
        end
        if linked && devAlive && ~devSim, set(bars,'YData',devLdr); else, set(bars,'YData',S.ldr); end   % o che do THAT hien LDR that (thang 0-1000)
        satNow = linked && devAlive && devSat;                 % cam bien that chay tran ADC (>= 4000): to do thanh va canh bao
        cd = repmat([.95 .7 .1],4,1);
        if linked && devAlive, hit = devRaw >= 4000; cd(hit,:) = repmat([.85 .1 .1],nnz(hit),1); end
        set(bars,'CData',cd);
        if satNow ~= lastSat, lastSat = satNow; set(a4,'XColor',iff(satNow,[.85 .1 .1],[.15 .15 .15])); title(a4,iff(satNow,'LDR THAT: CHAM TRAN ADC!','LDR (0-1000, tran ADC ~ 977)'),'FontSize',8,'Color',iff(satNow,[.85 .1 .1],[0 0 0])); end
        stg = {'HOLD','FINE','COARSE'};
        if ~linked, devTxt = 'chua ket noi';
        elseif ~devAlive, devTxt = 'MAT TIN HIEU';
        elseif devSim, devTxt = iff(strcmp(devOwner,'LOCAL'),'MO PHONG (dang dieu khien tay)','MO PHONG (MATLAB dieu khien)');
        else, devTxt = sprintf('THAT %s | %s%s',iff(devAuto,'AUTO','MAN'),devSt,iff(devNight,' | NIGHT','')); end
        if linked && devAlive, rawTxt = sprintf('%d %d %d %d %s',devRaw(1),devRaw(2),devRaw(3),devRaw(4),iff(devSat,'<< BAO HOA',''));
        else, rawTxt = '--'; end
        set(txt,'String',sprintf(['Thoi gian     : %.0f s\nMat troi     : Az %.1f  El %.1f\nTam pin AO   : M1 %.1f deg   M2 %.1f deg\n' ...
            'Tan so STEP  : M1 %.0f Hz  M2 %.0f Hz\nGiai doan    : M1 %s / M2 %s%s\nTrang thai   : %s\nLech tam-mat troi: %.1f deg\n' ...
            'Cong suat PV : %.2f W    Nang luong %.1f Wh\nLenh: %s - bo qua %d\nThiet bi that: %s\nADC tho that : %s'], ...
            S.t,sunAz,sunEl,S.m1,S.m2,S.f1,S.f2,stg{S.stg1+1},stg{S.stg2+1},iff(S.stage2on,' (MPPT)',''), ...
            S.status,S.incDeg,S.pv,S.energyWh,iff(busy(),'DANG BAN (bo qua lenh moi)','san sang'),ignoredCnt,devTxt,rawTxt));
    end
    function [hy,ht,sens] = buildArm(ghost)
        % khung xoay (yaw) + tam pin; ghost = true: ban trong suot mau cam (mo hinh THAT), khong ve cam bien
        zl = 0.12; a = 1; cA = [.65 .7 .75]; cM = [.3 .3 .35]; cP = [.08 .12 .3]; edge = [.25 .25 .25];
        if ghost, a = 0.35; cA = [1 .6 .2]; cM = [1 .5 .1]; cP = [1 .55 .15]; edge = [.8 .4 .0]; end
        hy = hgtransform('Parent',ax);
        w = 0.03; hu = max(P.uBar/2, P.panelAxle/2 + 0.02);
        cube(hy,[0 0 0],[2*hu+w w w],cA,a,edge);                            % thanh ngang duoi, noi lien 2 thanh dung
        cube(hy,[-hu 0 P.uUpright/2],[w w P.uUpright],cA,a,edge);           % 2 thanh dung 25 cm
        cube(hy,[hu 0 P.uUpright/2],[w w P.uUpright],cA,a,edge);
        cube(hy,[hu+0.06 0 P.uUpright],[0.08 0.05 0.05],cM,a,edge);         % motor M1 (ty so 51:1)
        plot3(hy,[-hu-0.04 hu+0.03],[0 0],[P.uUpright P.uUpright],'-','Color',iff(ghost,[1 .6 .2],[.5 .5 .55]),'LineWidth',3);
        ht = hgtransform('Parent',hy);
        px = P.panelAxle/2; pz = P.panelLen/2;
        patch(ht,[-px px px -px],[0 0 0 0],[-pz -pz pz pz],cP,'FaceAlpha',a,'EdgeColor',iff(ghost,[1 .5 0],[.8 .8 .85]),'LineWidth',1.2);
        sens = gobjects(1,4);
        if ghost, return; end
        gx = []; gy = []; gz = [];      % luoi o pin: gop thanh 1 duong de ve nhanh
        for kk = 1:9, gx = [gx -px px NaN]; gy = [gy 0 0 NaN]; gz = [gz pz*[-1 -1]+2*pz*kk/10 NaN]; end
        for kk = 1:12, gx = [gx px*[-1 -1]+2*px*kk/13 NaN]; gy = [gy 0 0 NaN]; gz = [gz -pz pz NaN]; end
        plot3(ht,gx,gy,gz,'-','Color',[.35 .4 .55]);
        plot3(ht,[0 0],[0 0.35],[0 0],'-','Color',[0 .7 0],'LineWidth',2.5);   % phap tuyen tam pin
        cs = [-1 1; 1 1; -1 -1; 1 -1]; cs(:,1) = cs(:,1)*P.m2Sign; lb = {'TL','TR','BL','BR'};
        for q = 1:4
            sens(q) = plot3(ht,cs(q,1)*px,0.01,cs(q,2)*pz,'o','MarkerSize',9,'MarkerEdgeColor','k','MarkerFaceColor',[.9 .9 .1]);
            text(ht,cs(q,1)*px*1.1,0.03,cs(q,2)*pz*1.1,lb{q},'FontSize',7);
        end
    end
    function drawScene()
        zYaw = 0.12;
        % de co dinh 50x50 cm
        patch(ax,[-.9 .9 .9 -.9],[-.9 -.9 .9 .9],[0 0 0 0],[.93 .93 .9],'EdgeColor','none');
        bs = P.baseSize/2; w = 0.03;
        cube(ax,[0 bs 0.07],[P.baseSize w w],[.75 .75 .78]); cube(ax,[0 -bs 0.07],[P.baseSize w w],[.75 .75 .78]);
        cube(ax,[bs 0 0.07],[w P.baseSize w],[.75 .75 .78]); cube(ax,[-bs 0 0.07],[w P.baseSize w],[.75 .75 .78]);
        cube(ax,[0 0 0.07],[w P.baseSize w],[.75 .75 .78]); cube(ax,[0 0 0.07],[P.baseSize w w],[.75 .75 .78]);
        cube(ax,[0 0 0.055],[0.07 0.07 0.07],[.35 .35 .4]);                      % motor M2 (ty so 3.682:1)
        text(ax,0,0.8,0.02,'N (Bac)','FontWeight','bold','HorizontalAlignment','center'); text(ax,0.8,0,0.02,'E (Dong)','FontWeight','bold','HorizontalAlignment','center');
        text(ax,0,-0.8,0.02,'S (Nam)','FontWeight','bold','HorizontalAlignment','center'); text(ax,-0.8,0,0.02,'W (Tay)','FontWeight','bold','HorizontalAlignment','center');
        % duong chan troi (vong tron ban kinh R0 = noi nguon sang di chuyen)
        th = linspace(0,2*pi,120);
        plot3(ax,R0*cos(th),R0*sin(th),0.002+0*th,'--','Color',[.85 .65 .2]);
        % quy dao mat troi trong ngay (net dut) + moc gio: tinh theo vi do / ngay trong nam cua mo phong
        c0 = [0 0 zYaw+P.uUpright]; hh = 4:0.05:20; pth = nan(numel(hh),3);
        for kp = 1:numel(hh)
            [aK,eK] = sun_position(P.lat,P.doy,hh(kp));
            if eK >= 0, pth(kp,:) = c0 + R0*sun_from_azel(aK,eK); end
        end
        plot3(ax,pth(:,1),pth(:,2),pth(:,3),'--','Color',[.95 .55 0],'LineWidth',1.4);
        for hk = 6:2:18
            [aK,eK] = sun_position(P.lat,P.doy,hk);
            if eK < 0, continue; end
            q = c0 + R0*sun_from_azel(aK,eK);
            plot3(ax,q(1),q(2),q(3),'.','Color',[.9 .45 0],'MarkerSize',12);
            text(ax,q(1),q(2),q(3)+0.04,sprintf('%dh',hk),'Color',[.75 .35 0],'FontSize',8,'HorizontalAlignment','center');
        end
        [hYaw,hTilt,hSens] = buildArm(false);
        [hYawR,hTiltR] = buildArm(true);  set(hYawR,'Visible','off');
        hSun = plot3(ax,0,0,1,'o','MarkerSize',18,'MarkerFaceColor',[1 .85 0],'MarkerEdgeColor',[.9 .5 0]);
        hRay = plot3(ax,[0 0],[0 0],[0 1],'-','Color',[1 .75 0],'LineWidth',1);
        hGhost = plot3(ax,0,0,0,'o','MarkerSize',20,'MarkerEdgeColor',[.9 0 0],'LineWidth',2.5,'Visible','off');   % vi tri lenh bi bo qua
    end
    function cube(parent,c,s,col,alpha,edge)
        if nargin < 5, alpha = 1; end
        if nargin < 6, edge = [.25 .25 .25]; end
        [X,Y] = deal([-1 1 1 -1 -1 1 1 -1]/2,[-1 -1 1 1 -1 -1 1 1]/2); Z = [-1 -1 -1 -1 1 1 1 1]/2;
        V = [X(:)*s(1)+c(1) Y(:)*s(2)+c(2) Z(:)*s(3)+c(3)];
        F = [1 2 3 4;5 6 7 8;1 2 6 5;2 3 7 6;3 4 8 7;4 1 5 8];
        patch('Parent',parent,'Faces',F,'Vertices',V,'FaceColor',col,'FaceAlpha',alpha,'EdgeColor',edge);
    end
    function h = uic(style,pos,str,cb,val)
        h = uicontrol(pn,'Style',style,'Units','normalized','Position',pos,'String',str,'FontSize',8);
        if strcmp(style,'text'), set(h,'HorizontalAlignment','left'); end
        if nargin > 3 && ~isempty(cb), set(h,'Callback',cb); end
        if nargin > 4, set(h,'Value',val); end
    end
    function [lab,sl] = slider(y,name,mn,mx,v,cb,fmt)
        % 1 hang: nhan (0.01-0.21) | thanh truot (0.22-0.87) | so (0.89-0.99)
        lab = uicontrol(pn,'Style','text','Units','normalized','Position',[0.01 y 0.20 0.12],'String',name,'HorizontalAlignment','left','FontSize',8);
        sl  = uicontrol(pn,'Style','slider','Units','normalized','Position',[0.22 y+0.01 0.65 0.10],'Min',mn,'Max',mx,'Value',v);
        vt  = uicontrol(pn,'Style','text','Units','normalized','Position',[0.89 y 0.10 0.12],'String',sprintf(fmt,v),'HorizontalAlignment','left','FontSize',8,'FontWeight','bold');
        addlistener(sl,'Value','PostSet',@(~,~)updateSlider(sl,vt,fmt,cb));
    end
    function updateSlider(sl,vt,fmt,cb)
        set(vt,'String',sprintf(fmt,sl.Value)); cb(sl.Value);
    end
    function setMode(v)
        mode = v; dragging = false;       % doi che do chi doi cach chon vi tri; mat troi va do thi giu nguyen
        set(hGhost,'Visible','off');
    end
    function setSpeed(v), speedIdx = v; end
    function setHour(v), if ~progSet && mode == 1, hour = v; end, end
    function randomSun()
        % dat nguon sang o vi tri ngau nhien tren bau troi (chuyen sang che do Az/El neu dang tu chay theo ngay)
        if mode == 1, mode = 2; set(modePop,'Value',2); end
        requestSun(360*rand, 10+75*rand);
    end
    function ok = arrived()
        % mo hinh THAT da toi dich chua (khi dang dieu khien mo hinh that): |that - dich| nho va motor dung
        ok = true;
        if linked && devSim
            ok = devAlive && all(isfinite(realA)) && all(isfinite(lnkTgt)) && all(abs(lnkTgt - realA) < P.real.arriveTol) && ~any(isRun);
        end
    end
    function b = busy()
        % chua dung yen >= 1.5 s (mo hinh ao) HOAC mo hinh THAT chua toi dich => lenh truoc chua xong
        b = idleT < 1.5 || ~arrived();
    end
    function requestSun(az,el)
        % MOI lenh doi vi tri nguon sang: neu lenh truoc chua thuc thi xong thi BO QUA lenh moi
        if mode == 1, return; end
        az = mod(az,360); el = min(max(el,-5),90);
        if lockOn && busy()
            ignoredCnt = ignoredCnt + 1;
            g = 1.05*R0*sun_from_azel(az,el) + [0 0 zYaw+P.uUpright];
            set(hGhost,'XData',g(1),'YData',g(2),'ZData',g(3),'Visible','on');
            syncSliders(); return
        end
        appliedAz = az; appliedEl = el; idleT = 0; set(hGhost,'Visible','off'); syncSliders();
    end
    function syncSliders()
        progSet = true; set(aSl,'Value',appliedAz); set(eSl,'Value',max(-5,min(90,appliedEl))); progSet = false;
    end
    function lockCb(s), lockOn = logical(s.Value); end
    function inAx = overAxes()
        fp = get(fig,'CurrentPoint'); ap = getpixelposition(ax,true);
        inAx = fp(1) >= ap(1) && fp(1) <= ap(1)+ap(3) && fp(2) >= ap(2) && fp(2) <= ap(2)+ap(4);
    end
    function mouseDown()
        if ~overAxes(), return; end
        st = get(fig,'SelectionType');
        if strcmp(st,'open')                                   % nhap dup: dat lai goc nhin va do phong to
            rotating = false; view(ax,[-38 24]); set(ax,'CameraViewAngleMode','auto'); return
        end
        if mode == 3 && strcmp(st,'normal')                    % che do CHUOT: chuot trai dat mat troi
            dragging = true; pickSun(); return
        end
        if any(strcmp(st,{'normal','alt'}))                    % keo chuot (trai, hoac phai o che do CHUOT): xoay 3D
            rotating = true; rotStart = get(fig,'CurrentPoint'); [va,ve] = view(ax); viewStart = [va ve];
        end
    end
    function mouseMove()
        if dragging, pickSun(); return; end
        if rotating
            d = get(fig,'CurrentPoint') - rotStart;            % do dich con tro (pixel)
            view(ax, viewStart(1) - 0.4*d(1), min(max(viewStart(2) - 0.4*d(2), -5), 90));
        end
    end
    function mouseUp()
        dragging = false; rotating = false;
    end
    function zoomWheel(e)
        if ~overAxes(), return; end
        camzoom(ax, 1.12^(-e.VerticalScrollCount));            % cuon len: phong to, cuon xuong: thu nho
    end
    function pickSun()
        % tia tu con tro chuot cat mat cau ban kinh R0 quanh tam tam pin -> huong mat troi
        cp = get(ax,'CurrentPoint'); r0 = cp(1,:); rd = cp(2,:)-cp(1,:); rd = rd/norm(rd);
        c0 = [0 0 zYaw+P.uUpright]; m = r0 - c0; b = dot(m,rd); disc = b^2 - (dot(m,m) - R0^2);
        if disc >= 0
            q = r0 + rd*(-b - sqrt(disc));              % giao diem phia gan camera
            if q(3) < c0(3), q = r0 + rd*(-b + sqrt(disc)); end
        else
            q = r0 + rd*(-b);                           % khong trung: lay diem gan nhat tren tia
        end
        v = q - c0; v = v/norm(v);
        requestSun(mod(atan2d(v(1),v(2)),360), asind(v(3)));
    end
    function setAz(v), if ~progSet, requestSun(v,appliedEl); end, end
    function setEl(v), if ~progSet, requestSun(appliedAz,v); end, end
    function setCloud(v), cloud = v; end
    function toggleRun(), running = ~running; end
    function resetAll()
        % RESET: ca 2 motor ve 90 do va DUNG YEN (tam dung mo phong). He that (MO PHONG) duoc gui goto 90/90.
        % Bam "Dung/Chay" de chay tiep (bam nang / ban dem tu 90/90).
        resetSim(); running = false;
        S.status = 'RESET 90/90 - DUNG (bam Dung/Chay de chay tiep)';
    end
    % ---------------- ket noi he thong that ----------------
    function toggleLink(s)
        if s.Value
            if ~doLink(true), set(s,'Value',0); end
        else
            doLink(false);
        end
    end
    function netChoose()
        switch get(netPop,'Value')
            case 1, set(ipEdit,'String','tu dong','Enable','off');          % tu tim bang UDP broadcast: khong can biet IP
            case 2, set(ipEdit,'String','192.168.4.1','Enable','off');      % AP cua thiet bi: IP luon co dinh
            otherwise, set(ipEdit,'Enable','on'); if strcmp(get(ipEdit,'String'),'tu dong'), set(ipEdit,'String',getpref('SolarTracker','lastIp','192.168.1.10')); end
        end
    end
    function ok = doLink(on)
        ok = false;
        if ~on
            link.close(); linked = false; devAlive = false; devSim = false; wasSim = false;
            setLnk('Da ngat lien ket. Neu thiet bi dang o MO PHONG thi da duoc tra ve che do THAT.'); return
        end
        cand = {};
        if get(netPop,'Value') == 1
            setLnk('Dang tim ESP32 trong mang (UDP broadcast)...'); drawnow;
            cand = ESP32Link.discover(1.5);
            cand = [cand, {getpref('SolarTracker','lastIp','')}, {'192.168.4.1'}];
            cand = cand(~cellfun(@isempty,cand));
        else
            cand = {get(ipEdit,'String')};
        end
        okc = false;
        for ci = 1:numel(cand)
            if link.connect(cand{ci}), okc = true; set(ipEdit,'String',cand{ci}); setpref('SolarTracker','lastIp',cand{ci}); break; end
        end
        if ~okc
            setLnk('KHONG tim thay ESP32. Kiem tra: may tinh va ESP32 cung Wi-Fi (router khong bat co lap thiet bi), hoac chon Nhap IP / noi mang SOLAR_TRACKER');
            return
        end
        linked = true; devAlive = true; wasSim = false; tGoto = tic; tPing = tic;
        setLnk('Da ket noi. Thiet bi dang o che do THAT (chi giam sat). Bat MO PHONG bang nut SIM tren TFT hoac cong tac tren web.');
        ok = true;
    end
    function linkTick()
        link.poll();
        devAlive = link.alive();
        if ~devAlive                                          % mat lien lac (Wi-Fi nha rot goi / doi IP): tu noi lai, khong can bam lai KET NOI
            wasSim = false;
            if isempty(tLost), tLost = tic; end
            if toc(tLost) > 3 && toc(tRetry) > 4
                tRetry = tic; setLnk(sprintf('Mat lien lac %.0f s - dang tu noi lai...', toc(tLost))); drawnow limitrate;
                if link.reconnect()
                    tLost = []; setLnk('Da noi lai. Thiet bi dang o che do THAT; neu da tu thoat MO PHONG thi bat lai bang nut SIM tren TFT / web.');
                end
            end
            return
        end
        tLost = [];
        dv = link.state();
        realA = [dv.m1 dv.m2]; isRun = [dv.r1 dv.r2]; devOwner = dv.own; devEs = dv.es; devAuto = dv.au; devSt = dv.st; devLdr = dv.l; devRaw = dv.rw; devSat = dv.sat; devNight = dv.ni; devSim = dv.sim;
        tg = [P.real.m1Offset + P.real.m1Sign*S.m1, P.real.m2Offset + P.real.m2Sign*S.m2];
        lnkTgt = [min(max(tg(1),P.min1),P.max1), min(max(tg(2),P.min2),P.max2)];
        if devSim && ~wasSim                                 % thiet bi vua vao MO PHONG: dong bo mo hinh ao = goc that (khong nhay dot ngot)
            S.m1 = (realA(1)-P.real.m1Offset)/P.real.m1Sign; S.m2 = (realA(2)-P.real.m2Offset)/P.real.m2Sign;
            S.f1 = 0; S.f2 = 0; S.tf1 = 0; S.tf2 = 0; S.stage2on = false; idleT = 0;
        end
        wasSim = devSim;
        if ~devSim || devEs, return; end                     % che do THAT hoac E-STOP: chi giam sat, khong gui lenh
        if toc(tPing) >= 1.0, link.ping(); tPing = tic; end   % nhip tim giu che do MO PHONG
        if strcmp(devOwner,'LOCAL'), return; end              % co nguoi dang bam tay: tam dung goto
        if toc(tGoto) < P.real.pollEvery, return; end
        tGoto = tic;
        for q2 = 1:2                                         % gui dich moi cho ca 2 truc, ke ca khi motor that DANG CHAY:
            if abs(lnkTgt(q2)-realA(q2)) > P.real.deadband   % firmware noi dai quang duong neu cung chieu (chay lien tuc, khong dung giat)
                link.gotoAxis(q2, lnkTgt(q2));
            end
        end
    end
    function emergencyStop()
        if ~isempty(link.base), link.stopMotors(); link.stopHttp(); end
        setLnk('DA GUI LENH DUNG MOTOR (thiet bi giu nguyen che do hien tai)');
    end
    function calBalance()
        if ~linked || ~link.connected, setLnk('Hay KET NOI he thong that truoc khi can bang sang'); return; end
        setLnk('Dang can bang sang (cam bien phai KHONG bao hoa, tam pin huong thang nguon sang)...');
        drawnow; setLnk(['Can bang sang: ' link.calibrate()]);
    end
    function setLnk(msg)
        lnkMsg = msg; set(lnkTxt,'String',msg);
    end
    function closeReq()
        if linked, link.close(); linked = false; end
        delete(fig);
    end
    % ---------------- kiem thu tu dong voi ESP32 gia lap (tools/mock_esp32.py) ----------------
    function runLinkTest()
        tt = toc(tTest);
        if testStage == 0 && tt > 1.0                         % gia lap nguoi bam nut SIM tren thiet bi
            webread([link.base '/cmd?c=sim_on'],weboptions('Timeout',1,'ContentType','text')); testStage = 1; tTest = tic;
        elseif testStage == 1 && tt > 2.2
            testLog{end+1} = sprintf('sau sim_on: thiet bi simMode=%d (mong doi 1), mo hinh ao dong bo goc that M1=%.1f',devSim,S.m1);
            requestSun(250,30); testStage = 2; tTest = tic;    % lenh dau: chap nhan
        elseif testStage == 2 && tt > 0.4
            n0 = ignoredCnt; requestSun(120,60);               % lenh thu hai khi mo hinh that chua toi dich: phai bi bo qua
            testLog{end+1} = sprintf('lenh thu hai ngay sau lenh dau: bo qua=%d (mong doi 1)',ignoredCnt-n0);
            testStage = 3; tTest = tic;
        elseif testStage == 3 && ~busy()                      % cho mo hinh THAT toi dich roi moi nhan lenh moi
            n0 = ignoredCnt; requestSun(120,60); acceptedAfterWait = (ignoredCnt == n0);
            testLog{end+1} = sprintf('sau khi toi dich (%.1f s): lenh moi duoc nhan=%d (mong doi 1), that M1=%.1f M2=%.1f',toc(tTest),acceptedAfterWait,realA(1),realA(2));
            testStage = 4; tTest = tic;
        elseif testStage == 4 && tt > 6.0
            webread([link.base '/cmd?c=sim_off'],weboptions('Timeout',1,'ContentType','text')); testStage = 5; tTest = tic;
        elseif testStage == 5 && tt > 1.0
            testLog{end+1} = sprintf('sau sim_off: simMode=%d (mong doi 0), autoMode that=%d (mong doi 1)',devSim,devAuto);
            testStage = 6;
        end
    end
    function runResetTest()
        tt = toc(tTest);
        if testStage == 0 && tt > 1.0
            webread([link.base '/cmd?c=sim_on'],weboptions('Timeout',1,'ContentType','text')); testStage = 1; tTest = tic;
        elseif testStage == 1 && tt > 6.0
            testLog{end+1} = sprintf('truoc Reset : ao M1=%5.1f M2=%5.1f | that M1=%5.1f M2=%5.1f | sim=%d',S.m1,S.m2,realA(1),realA(2),devSim);
            resetAll(); testStage = 2; tTest = tic;
        elseif testStage == 2 && any(abs(tt-[0.5 2 4]) < 0.03)
            testLog{end+1} = sprintf('Reset +%.1f s: ao M1=%5.1f M2=%5.1f | that M1=%5.1f M2=%5.1f',tt,S.m1,S.m2,realA(1),realA(2)); pause(0.06);
        elseif testStage == 2 && tt > 10.0
            testLog{end+1} = sprintf('Reset +10 s: ao M1=%5.1f M2=%5.1f | that M1=%5.1f M2=%5.1f | dang chay=%d | %s',S.m1,S.m2,realA(1),realA(2),running,S.status);
            if ~running, toggleRun(); end, testStage = 3; tTest = tic;
        elseif testStage == 3 && tt > 4.0
            testLog{end+1} = sprintf('bam Dung/Chay +4 s: ao M1=%5.1f M2=%5.1f | that M1=%5.1f M2=%5.1f | %s',S.m1,S.m2,realA(1),realA(2),S.status);
            webread([link.base '/cmd?c=sim_off'],weboptions('Timeout',1,'ContentType','text'));
            testStage = 4; o.AutoFrames = frames;
        end
    end
    function printLinkTest()
        fprintf('--- KET QUA KIEM THU LIEN KET ---\n'); fprintf('%s\n',testLog{:});
        fprintf('Giai doan cuoi: %d (6 = chay het kich ban) | tong lenh bi bo qua: %d\n',testStage,ignoredCnt);
        fprintf('[chan doan] idleT=%.2f arrived=%d busy=%d | ao M1=%.1f M2=%.1f stg=%d/%d tf=%.0f/%.0f run=%d/%d | dich=%.1f/%.1f that=%.1f/%.1f isRun=%d/%d sim=%d\n', ...
            idleT,arrived(),busy(),S.m1,S.m2,S.stg1,S.stg2,S.tf1,S.tf2,S.run1,S.run2,lnkTgt(1),lnkTgt(2),realA(1),realA(2),isRun(1),isRun(2),devSim);
    end
    function r = onoff(b), if b, r = 'on'; else, r = 'off'; end, end
    function r = iff(c,a,b), if c, r = a; else, r = b; end, end
end
