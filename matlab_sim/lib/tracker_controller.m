% FILE: tracker_controller.m  -  BO DIEU KHIEN BAM NANG cho Simulink
%
%   Chuyen tu firmware ESP32 (giong tracker_step.m): loc LDR, sai lech %, ngay/dem, giai doan 1 bam theo LDR
%   (COARSE/FINE/HOLD), giai doan 2 MPPT P&O do thua theo goc, tu the dem theo mua. Chay moi 50 ms.
%
%   Duoc dung boi: mo hinh SolarTracker_RealTime.slx (qua build_tracker_model)
% ============================================================================
function [che_do, lenh, sai_lech, muc_out] = tracker_controller(du_lieu, goc, TP)
% Vào:  du_lieu = [V_pv; V_acquy; LDR_TL; LDR_TR; LDR_BL; LDR_BR; ket_noi; P_pv; P_acquy; ...]
%       goc     = góc hiện tại [M1; M2] (độ)
% Ra:   che_do   0 = mất dữ liệu (đứng yên), 1 = giai đoạn 1 (bám LDR), 2 = giai đoạn 2 (MPPT),
%                3 = đêm: về tư thế đêm, 4 = đêm: giữ yên
%       lenh     = [tần số M1; tần số M2; chiều M1; chiều M2]   (Hz; chiều 1 = tăng góc)
%       sai_lech = [trên - dưới; trái - phải] (%)
%       muc_out  = mức bám mỗi trục [M1; M2]: 0 giữ (HOLD), 1 tinh (FINE), 2 thô (COARSE)

persistent mode t tToi tSang loc daLoc muc nHold nDrift mp
if isempty(mode)
    mode = 0; t = 0; tToi = -1; tSang = -1;
    loc = zeros(4, 1); daLoc = false;     % giá trị LDR sau lọc
    muc = [0; 0];                         % mức bám mỗi trục: 0 giữ, 1 tinh, 2 thô
    nHold = 0; nDrift = 0;                % đếm lần kiểm tra liên tiếp để chuyển giai đoạn
    mp = mppt_moi(0, [90; 90]);
end
t = t + TP.dt;
lenh = zeros(4, 1);
sai_lech = [0; 0];

vpv = du_lieu(1);
raw = du_lieu(3:6);
ppv = du_lieu(8);
coDuLieu = du_lieu(7) > 0.5 && all(~isnan(raw));

if ~coDuLieu                              % mất kết nối: dừng motor
    mode = 0; che_do = mode; muc_out = muc; return
end
if TP.nguon == 1 && TP.cachDK == 1       % so sánh: tấm pin CỐ ĐỊNH, không bám
    che_do = 0; muc_out = [0; 0]; return
end

% ---------- 1. Lọc 4 LDR và tính sai lệch ánh sáng ----------
r = min(max(raw, 0), 1000);             % LDR đã hiệu chuẩn 0..1000
if ~daLoc, loc = r; daLoc = true; else, loc = TP.ldrAlpha*r + (1 - TP.ldrAlpha)*loc; end
tren = (loc(1) + loc(2))/2;  duoi = (loc(3) + loc(4))/2;      % TL TR | BL BR
trai = (loc(1) + loc(3))/2;  phai = (loc(2) + loc(4))/2;      % TL BL | TR BR
sai_lech = [100*(tren - duoi)/max(tren + duoi, 1);            % lệch trên-dưới -> M1
            100*(trai - phai)/max(trai + phai, 1)];           % lệch trái-phải -> M2

% ---------- 2. Phát hiện ngày / đêm ----------
if isnan(vpv)          % không đo được điện áp tấm pin: dùng độ sáng LDR
    tbLdr = mean(loc);
    toi = tbLdr < TP.ldrNight;  sang = tbLdr > TP.ldrDay;
else                   % dùng điện áp tấm pin (như firmware)
    toi = vpv < TP.pvNight;     sang = vpv >= TP.pvDay;
end
tToi  = bam_gio(toi, tToi, t);            % thời điểm bắt đầu tối (-1 = đang không tối)
tSang = bam_gio(sang, tSang, t);
laDem  = tToi  >= 0 && t - tToi  >= TP.nightConfirm;
laNgay = tSang >= 0 && t - tSang >= TP.dayConfirm;

% ---------- 3. Chọn chế độ ----------
if mode == 0, if laDem, mode = 3; else, mode = 1; end, end   % vừa có dữ liệu
if mode <= 2 && laDem, mode = 3; end                         % trời tối: về tư thế đêm
if mode >= 3 && laNgay, mode = 1; nHold = 0; end             % trời sáng lại: bắt đầu từ giai đoạn 1
if mode == 3 && all(abs(goc - TP.nightHome) <= 0.2), mode = 4; end % đã về tư thế đêm: giữ yên

% ---------- 4. Chuyển giai đoạn 1 <-> 2 (như firmware) ----------
if mode == 2                              % đang MPPT: lệch sáng lớn 2 lần liên tiếp -> về giai đoạn 1
    if any(abs(sai_lech) > TP.stage2Exit), nDrift = nDrift + 1; else, nDrift = 0; end
    if nDrift >= TP.exitChecks, mode = 1; nHold = 0; nDrift = 0; muc = [0; 0]; end
end

% ---------- 5. Tính lệnh cho 2 motor ----------
if mode == 1                              % GIAI ĐOẠN 1: bám theo LDR
    for i = 1:2
        a = abs(sai_lech(i));
        muc(i) = chon_muc(muc(i), a, TP);
        if muc(i) == 0, continue, end     % lệch nhỏ: giữ yên
        if i == 1, tang = sai_lech(1) > 0; else, tang = xor(sai_lech(2) < 0, goc(1) > 90); end   % M1 > 90 (tấm ngả ra sau): chiều sửa của M2 đảo ngược
        f = min(max(TP.k(i)*a, TP.fMin(i)), TP.fMax(i));     % lệch càng nhiều quay càng nhanh
        if tang                                              % gần giới hạn thì chậm, tới giới hạn thì dừng
            if goc(i) >= TP.autoMax(i), f = 0; elseif goc(i) >= TP.autoMax(i) - TP.slowZone(i), f = TP.fMin(i); end
        else
            if goc(i) <= TP.autoMin(i), f = 0; elseif goc(i) <= TP.autoMin(i) + TP.slowZone(i), f = TP.fMin(i); end
        end
        lenh(i) = f; lenh(2 + i) = double(tang);
    end
    % cả 2 trục HOLD và |E| <= 3 % đủ 3 lần liên tiếp -> giai đoạn 2, ghi góc neo
    if all(muc == 0) && all(abs(sai_lech) <= TP.stage2Enter), nHold = nHold + 1; else, nHold = 0; end
    if nHold >= TP.stage2Checks && ~(TP.nguon == 1 && TP.cachDK == 2)   % so sánh 'chỉ LDR': không vào giai đoạn 2
        mode = 2; nHold = 0; nDrift = 0; mp = mppt_moi(t, goc);
    end
elseif mode == 2                          % GIAI ĐOẠN 2: MPPT P&O dò thưa theo góc
    muc = [0; 0];
    [mp, lenh] = mppt_do_thua(mp, t, goc, ppv, TP);
elseif mode == 3                          % ĐÊM: về tư thế đón nắng sáng (theo mùa: 160/180 hoặc 20/0), như firmware
    muc = [0; 0];
    for i = 1:2
        e = TP.nightHome(i) - goc(i);
        if abs(e) <= 0.2, continue, end
        if abs(e) <= TP.slowZone(i)
            f = TP.fMin(i);                                  % gần tới nơi: chạy chậm
        else
            f = min(TP.fMin(i) + (0.5*TP.fMax(i) - TP.fMin(i))*abs(e)/90, 0.6*TP.fMax(i));
        end
        lenh(i) = f; lenh(2 + i) = double(e > 0);
    end
else                                      % ĐÊM: giữ yên
    muc = [0; 0];
end
che_do = mode;
muc_out = muc;
end

% ===================================================================
function mp = mppt_moi(t, goc)
% Trạng thái MPPT khi vừa vào giai đoạn 2: góc hiện tại là góc neo, lần dò đầu sau TP.probeFirst giây
mp.pha = 0;                 % 0 giữ yên, 1 đang dò (quay + chờ), 2 đang trả về (quay + chờ)
mp.neo = goc;               % góc neo
mp.dich = goc;              % góc đích hiện tại của 2 trục
mp.lanDo = t;               % thời điểm dò gần nhất (dùng cùng TP.probeFirst)
mp.dau = true;              % chưa dò lần nào
mp.tKiem = t;               % lần đo công suất mỗi giây gần nhất
mp.pRef = -1; mp.p0 = 0; mp.tToi = -1;
mp.truc = 2; mp.chieu = [1; 1]; mp.leo = 0; mp.thap = 0;
end

function [mp, lenh] = mppt_do_thua(mp, t, goc, p, TP)
% MPPT P&O dò thưa (như firmware / tracker_step.m mppt_probe): giữ lâu, mỗi 30 s dò ±1° một trục, luân phiên.
lenh = zeros(4, 1);
for i = 1:2                                % quay về góc đích (dò hoặc trả về) với tần số dò cố định
    e = mp.dich(i) - goc(i);
    if abs(e) > 0.2, lenh(i) = TP.fMppt(i); lenh(2 + i) = double(e > 0); end   % sai số 0,2° (motor còn trôi vài bước khi hãm)
end
dangQuay = any(lenh(1:2) > 0);
if ~dangQuay && mp.tToi < 0 && mp.pha > 0, mp.tToi = t; end   % vừa tới đích: bắt đầu chờ ổn định
if p < TP.mpptPmin, mp.pha = 0; return, end
switch mp.pha
    case 0   % giữ yên, đo công suất mỗi giây
        if t - mp.tKiem >= 1.0
            mp.tKiem = t;
            if mp.pRef <= 0, mp.pRef = p; end
            if p < mp.pRef*(1 - TP.probeDrop), mp.thap = mp.thap + 1; else, mp.thap = 0; end
            if p > mp.pRef, mp.pRef = p; end
            cho = TP.probeEvery; if mp.dau, cho = TP.probeFirst; end
            if mp.thap >= 2 || t - mp.lanDo >= cho
                mp.dau = false; mp.p0 = p; mp.truc = 3 - mp.truc; mp.thap = 0;
                ax = mp.truc; d = mp.chieu(ax);
                tgt = goc(ax) + d*TP.probeDeg;
                if abs(tgt - mp.neo(ax)) > TP.probeMaxExc, d = -d; mp.chieu(ax) = d; tgt = goc(ax) + d*TP.probeDeg; end
                if abs(tgt - mp.neo(ax)) > TP.probeMaxExc, mp.lanDo = t; return, end
                mp.dich(ax) = min(max(tgt, TP.autoMin(ax)), TP.autoMax(ax));
                mp.pha = 1; mp.tToi = -1;
            end
        end
    case 1   % đã quay ±1°: tới đích, chờ ổn định rồi so sánh công suất
        if mp.tToi >= 0 && t - mp.tToi >= TP.probeSettle
            ax = mp.truc; d = mp.chieu(ax);
            if p >= mp.p0*(1 + TP.probeGain)          % tốt hơn >= 1 %: giữ, dò tiếp cùng trục cùng chiều
                mp.pRef = p; mp.leo = mp.leo + 1; mp.pha = 0; mp.tKiem = t;
                mp.lanDo = t - TP.probeEvery + 2.5; mp.truc = 3 - mp.truc;
                if mp.leo >= TP.probeClimb, mp.leo = 0; mp.lanDo = t; end
            else                                       % không tốt hơn: trả về vị trí cũ, đổi chiều trục này
                mp.dich(ax) = mp.dich(ax) - d*TP.probeDeg; mp.chieu(ax) = -d; mp.leo = 0;
                mp.pha = 2; mp.tToi = -1;
            end
        end
    otherwise   % đã trả về: chờ ổn định rồi giữ yên
        if mp.tToi >= 0 && t - mp.tToi >= TP.probeSettle
            mp.pRef = p; mp.lanDo = t; mp.pha = 0; mp.tKiem = t;
        end
end
end

function tBatDau = bam_gio(dieuKien, tBatDau, t)
% Ghi lại thời điểm điều kiện bắt đầu đúng; điều kiện sai thì về -1
if dieuKien
    if tBatDau < 0, tBatDau = t; end
else
    tBatDau = -1;
end
end

function m = chon_muc(m, a, TP)
% Chọn mức bám theo sai lệch a (%), có trễ để không nhảy qua lại: 0 giữ, 1 tinh, 2 thô
if m == 0                                 % đang giữ yên
    if a > TP.coarseEnter, m = 2; elseif a > TP.fineEnter, m = 1; end
elseif m == 1                             % đang bám tinh
    if a > TP.coarseEnter, m = 2; elseif a <= TP.holdEnter, m = 0; end
elseif a < TP.coarseExit                  % đang bám thô, lệch đã giảm
    if a <= TP.holdEnter, m = 0; else, m = 1; end
end
end
