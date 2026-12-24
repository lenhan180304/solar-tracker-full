% FILE: esp32_read.m  -  DOC SO LIEU THAT tu ESP32 cho Simulink
%
%   Ham dung trong khoi MATLAB Function cua mo hinh: HTTP GET /api/data (tu tim ESP32 neu ESP32_IP = auto), tra ve
%   [V_pv; V_acquy; LDR TL,TR,BL,BR; ket noi; P_pv; P_acquy; goc M1, M2 that]. Chay theo thoi gian thuc (chi khi nguon = 2).
%
%   Duoc dung boi: mo hinh SolarTracker_RealTime.slx (qua build_tracker_model)
% ============================================================================
function y = esp32_read(dt, nguon)
% Đọc số liệu THẬT từ ESP32 qua Wi-Fi (HTTP GET http://<ESP32_IP>/api/data).
%   dt: chu kỳ gọi hàm (s);  nguon: 2 = đọc ESP32 thật, khác 2 = không đọc (mô hình đang chạy MÔ PHỎNG)
%   y = [điện áp tấm pin; điện áp ắc quy; LDR_TL; LDR_TR; LDR_BL; LDR_BR; kết nối; công suất PV (W); công suất ắc quy (W);
%        góc M1 thật; góc M2 thật]
%   LDR là giá trị ĐÃ HIỆU CHUẨN về thang 0..1000 (do ESP32 tính: bù lệch + cân bằng 4 cảm biến + lọc EMA).
%   Không đọc được thì giá trị = NaN và kết nối = 0.
%   Địa chỉ lấy từ biến ESP32_IP trong workspace. Không đặt (hoặc 'auto') thì TỰ TÌM ESP32 trong mạng (Wi-Fi nhà hoặc SOLAR_TRACKER).

persistent tWall tSim tFail ipAuto   % biến giữ giá trị giữa các lần gọi
y = [NaN; NaN; NaN; NaN; NaN; NaN; 0; NaN; NaN; NaN; NaN];
if nargin > 1 && nguon ~= 2, return, end   % đang mô phỏng: không đọc, không chờ thời gian thực

% 1. Chạy theo thời gian thực: 1 s mô phỏng = 1 s đồng hồ (chờ nếu mô phỏng chạy nhanh hơn)
if isempty(tWall), tWall = tic; tSim = 0; end
tSim = tSim + dt;
cho = tSim - toc(tWall);
if cho > 0.002, pause(cho); end

% 2. Vừa lỗi kết nối thì chờ 2 s mới thử lại (để mô phỏng không bị chậm)
if ~isempty(tFail) && toc(tFail) < 2, return, end

% 3. Gửi yêu cầu tới ESP32
ip = 'auto';
try, ip = evalin('base', 'ESP32_IP'); catch, end
autoIp = isempty(ip) || strcmpi(ip, 'auto');
if autoIp
    if isempty(ipAuto)
        found = ESP32Link.discover(1.2);
        if isempty(found), ipAuto = '192.168.4.1'; else, ipAuto = found{1}; end
    end
    ip = ipAuto;
end
try
    d = webread(['http://' ip '/api/data'], weboptions('Timeout', 0.8, 'ContentType', 'json'));
catch
    if autoIp, ipAuto = []; end          % lần sau tìm lại (router có thể đã cấp IP mới)
    tFail = tic; return                % không kết nối được
end
tFail = [];

% 4. Lấy các giá trị cần dùng
vpv  = lay(d, 'solarVoltage');
vbat = lay(d, 'batteryVoltage');
if isfield(d, 'inaPV') && ~d.inaPV, vpv = NaN; end           % không có cảm biến INA219 thì không dùng số 0 giả
if isfield(d, 'inaBattery') && ~d.inaBattery, vbat = NaN; end
ppv  = lay(d, 'solarPower');   pbat = lay(d, 'batteryPower');
if isnan(vpv), ppv = NaN; end
if isnan(vbat), pbat = NaN; end
y = [vpv; vbat; lay(d, 'ldrTL'); lay(d, 'ldrTR'); lay(d, 'ldrBL'); lay(d, 'ldrBR'); 1; ppv; pbat; lay(d, 'motor1Angle'); lay(d, 'motor2Angle')];
end

function v = lay(d, ten)
% Lấy trường "ten" trong dữ liệu JSON, không có thì trả NaN
if isfield(d, ten) && ~isempty(d.(ten)), v = double(d.(ten)); else, v = NaN; end
end
