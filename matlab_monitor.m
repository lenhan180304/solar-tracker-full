%% =========================================================================
% CHƯƠNG TRÌNH MATLAB THU THẬP & MÔ PHỎNG DỮ LIỆU REAL-TIME SOLAR TRACKER ESP32
% Cổng kết nối: COM7 | Tốc độ Baud: 115200 bps | Chu kỳ lấy mẫu: 100ms (10Hz)
% =========================================================================

clear; clc; close all;

portName = 'COM7';      % Cổng COM nạp ESP32
baudRate = 115200;

fprintf('Đang mở kết nối với ESP32 tại cổng %s...\n', portName);

try
    s = serialport(portName, baudRate);
    configureTerminator(s, "LF");
    flush(s);
    fprintf('Kết nối thành công! Đang đọc luồng dữ liệu thời gian thực...\n');
catch e
    error('Không thể mở cổng %s. Vui lòng kiểm tra lại cáp USB hoặc tắt Serial Monitor đang mở!', portName);
end

% Khởi tạo cửa sổ đồ thị giao diện MATLAB
fig = figure('Name', 'ESP32 Solar Tracker - Real-time Data Acquisition (MATLAB)', ...
             'Color', [0.95 0.95 0.97], 'Position', [100 100 1100 650]);

% Subplot 1: Công suất & Điện áp Pin mặt trời
ax1 = subplot(3, 1, 1);
grid(ax1, 'on'); hold(ax1, 'on');
hPowerPV = plot(ax1, 0, 0, 'r-', 'LineWidth', 1.8, 'DisplayName', 'Công suất PV (W)');
hVoltPV  = plot(ax1, 0, 0, 'b--', 'LineWidth', 1.2, 'DisplayName', 'Điện áp PV (V)');
title(ax1, 'PIN NĂNG LƯỢNG MẶT TRỜI (PV) & MPPT', 'FontWeight', 'bold');
ylabel(ax1, 'Giá trị');
legend(ax1, 'Location', 'northeast');

% Subplot 2: Vị trí góc 2 Motor (Ngang & Dọc)
ax2 = subplot(3, 1, 2);
grid(ax2, 'on'); hold(ax2, 'on');
hMotor1 = plot(ax2, 0, 0, 'Color', [0 0.5 0], 'LineWidth', 1.8, 'DisplayName', 'Motor 1 (Ngang - Azimuth)');
hMotor2 = plot(ax2, 0, 0, 'Color', [0.85 0.33 0.1], 'LineWidth', 1.8, 'DisplayName', 'Motor 2 (Dọc - Elevation)');
title(ax2, 'VỊ TRÍ GÓC 2 TRỤC ĐỘNG CƠ (ĐỘ)', 'FontWeight', 'bold');
ylabel(ax2, 'Góc (độ)');
ylim(ax2, [0 180]);
legend(ax2, 'Location', 'northeast');

% Subplot 3: 4 Cảm biến ánh sáng LM393
ax3 = subplot(3, 1, 3);
grid(ax3, 'on'); hold(ax3, 'on');
hTL = plot(ax3, 0, 0, 'm-', 'DisplayName', 'TL (Trên Trái)');
hTR = plot(ax3, 0, 0, 'c-', 'DisplayName', 'TR (Trên Phải)');
hBL = plot(ax3, 0, 0, 'y-', 'DisplayName', 'BL (Dưới Trái)');
hBR = plot(ax3, 0, 0, 'k-', 'DisplayName', 'BR (Dưới Phải)');
title(ax3, '4 CẢM BIẾN QUANG TRỞ LM393 (ADC 12-BIT)', 'FontWeight', 'bold');
ylabel(ax3, 'ADC (0-4095)');
xlabel(ax3, 'Mẫu thời gian (100ms/mẫu)');
legend(ax3, 'Location', 'northeast');

% Bộ nhớ đệm dữ liệu (Lưu tối đa 150 mẫu ~ 15 giây liên tục)
maxSamples = 150;
timeIdx = [];
pvP = []; pvV = [];
m1A = []; m2A = [];
ldr1 = []; ldr2 = []; ldr3 = []; ldr4 = [];

count = 0;
cleanupObj = onCleanup(@() delete(s)); % Tự động đóng cổng COM khi dừng

while ishandle(fig)
    try
        lineStr = readline(s);
        vals = sscanf(lineStr, '%f,%f,%f,%f,%f,%f,%f,%f,%f,%f,%f,%f,%f,%f');
        
        % Kiểm tra gói tin chuẩn đủ 14 trường dữ liệu
        if length(vals) == 14
            count = count + 1;
            
            % Gán dữ liệu từ chuỗi CSV
            v_pv   = vals(1); i_pv   = vals(2); p_pv   = vals(3);
            v_bat  = vals(4); i_bat  = vals(5); p_bat  = vals(6);
            m1_deg = vals(7); m2_deg = vals(8);
            l_tl   = vals(9); l_tr   = vals(10); l_bl  = vals(11); l_br = vals(12);
            temp   = vals(13); humi  = vals(14);
            
            % Cập nhật buffer
            timeIdx = [timeIdx, count];
            pvP = [pvP, p_pv];
            pvV = [pvV, v_pv];
            m1A = [m1A, m1_deg];
            m2A = [m2A, m2_deg];
            ldr1 = [ldr1, l_tl];
            ldr2 = [ldr2, l_tr];
            ldr3 = [ldr3, l_bl];
            ldr4 = [ldr4, l_br];
            
            if length(timeIdx) > maxSamples
                timeIdx(1) = [];
                pvP(1) = []; pvV(1) = [];
                m1A(1) = []; m2A(1) = [];
                ldr1(1) = []; ldr2(1) = []; ldr3(1) = []; ldr4(1) = [];
            end
            
            % Vẽ live lên đồ thị MATLAB
            set(hPowerPV, 'XData', timeIdx, 'YData', pvP);
            set(hVoltPV,  'XData', timeIdx, 'YData', pvV);
            set(hMotor1,  'XData', timeIdx, 'YData', m1A);
            set(hMotor2,  'XData', timeIdx, 'YData', m2A);
            set(hTL,      'XData', timeIdx, 'YData', ldr1);
            set(hTR,      'XData', timeIdx, 'YData', ldr2);
            set(hBL,      'XData', timeIdx, 'YData', ldr3);
            set(hBR,      'XData', timeIdx, 'YData', ldr4);
            
            xlim(ax1, [min(timeIdx) max(timeIdx)+1]);
            xlim(ax2, [min(timeIdx) max(timeIdx)+1]);
            xlim(ax3, [min(timeIdx) max(timeIdx)+1]);
            
            drawnow limitrate;
        end
    catch
        % Bỏ qua các dòng nhiễu khi vừa khởi động
        continue;
    end
end

fprintf('Đã ngắt kết nối an toàn với ESP32.\n');
