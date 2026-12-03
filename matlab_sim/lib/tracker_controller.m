% FILE: tracker_controller.m  -  BO DIEU KHIEN BAM NANG cho Simulink
%
%   Ban rut gon cua tracker_step.m dung trong khoi MATLAB Function cua SolarTracker_RealTime: loc LDR, sai lech %,
%   chon che do ngay/dem, tinh lenh motor (chay moi 50 ms).
%
%   Duoc dung boi: mo hinh SolarTracker_RealTime.slx (qua build_tracker_model)
% ============================================================================
function [che_do, lenh, sai_lech] = tracker_controller(du_lieu, goc, TP)
% Bộ điều khiển bám nắng (chuyển từ firmware ESP32), chạy mỗi 50 ms.
% Vào:  du_lieu = [V_pv; V_acquy; LDR_TL; LDR_TR; LDR_BL; LDR_BR; ket_noi]
%       goc     = góc hiện tại [M1; M2] (độ)
%       LDR là giá trị đã hiệu chuẩn thang 0..1000 (ESP32 đã bù lệch, cân bằng và lọc).
% Ra:   che_do   0 = mất dữ liệu (đứng yên), 1 = bám nắng, 3 = đêm: về góc 0, 4 = đêm: giữ yên
%       lenh     = [tần số M1; tần số M2; chiều M1; chiều M2]   (Hz; chiều 1 = tăng góc)
%       sai_lech = [trên - dưới; trái - phải] (%)

persistent mode t tToi tSang loc daLoc muc
if isempty(mode)
    mode = 0; t = 0; tToi = -1; tSang = -1;
    loc = zeros(4, 1); daLoc = false;     % giá trị LDR sau lọc
    muc = [0; 0];                         % mức bám mỗi trục: 0 giữ, 1 tinh, 2 thô
end
t = t + TP.dt;
lenh = zeros(4, 1);
sai_lech = [0; 0];

vpv = du_lieu(1);
raw = du_lieu(3:6);
coDuLieu = du_lieu(7) > 0.5 && all(~isnan(raw));

if ~coDuLieu                              % mất kết nối: dừng motor
    mode = 0; che_do = mode; return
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
if mode == 1 && laDem, mode = 3; end                         % trời tối: về góc 0
if mode >= 3 && laNgay, mode = 1; end                        % trời sáng lại: bám nắng
if mode == 3 && goc(1) <= 0.2 && goc(2) <= 0.2, mode = 4; end % đã về góc 0: giữ yên

% ---------- 4. Tính lệnh cho 2 motor ----------
if mode == 1                              % BÁM NẮNG theo LDR
    for i = 1:2
        a = abs(sai_lech(i));
        muc(i) = chon_muc(muc(i), a, TP);
        if muc(i) == 0, continue, end     % lệch nhỏ: giữ yên
        if i == 1, tang = sai_lech(1) > 0; else, tang = sai_lech(2) < 0; end   % chiều cần quay
        f = min(max(TP.k(i)*a, TP.fMin(i)), TP.fMax(i));     % lệch càng nhiều quay càng nhanh
        if tang                                              % gần giới hạn thì chậm, tới giới hạn thì dừng
            if goc(i) >= TP.autoMax(i), f = 0; elseif goc(i) >= TP.autoMax(i) - TP.slowZone(i), f = TP.fMin(i); end
        else
            if goc(i) <= TP.autoMin(i), f = 0; elseif goc(i) <= TP.autoMin(i) + TP.slowZone(i), f = TP.fMin(i); end
        end
        lenh(i) = f; lenh(2 + i) = double(tang);
    end
elseif mode == 3                          % ĐÊM: quay về góc 0 (chiều giảm góc)
    muc = [0; 0];
    for i = 1:2
        if goc(i) <= 0.2, continue, end
        if goc(i) <= TP.slowZone(i)
            f = TP.fMin(i);                                  % gần tới 0: chạy chậm
        else
            f = min(TP.fMin(i) + (0.5*TP.fMax(i) - TP.fMin(i))*goc(i)/90, 0.6*TP.fMax(i));
        end
        lenh(i) = f; lenh(2 + i) = 0;
    end
else                                      % ĐÊM: giữ yên
    muc = [0; 0];
end
che_do = mode;
end

% ===================================================================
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
