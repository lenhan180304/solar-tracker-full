classdef ESP32Link < handle
% ESP32Link - lien ket MATLAB <-> ESP32 qua Wi-Fi noi bo (UDP, khong chan giao dien, khong cap USB)
%   l = ESP32Link();  l.connect('192.168.1.10');     % hoac '127.0.0.1:8099' (tools/mock_esp32.py)
%   l.poll();  s = l.state();  l.alive()              % doc ban tin UDP ~10 lan/giay do ESP32 day ve
%   l.gotoAxis(1, 45)   l.ping()   l.stopMotors()   l.exitSim()   l.close()
% Giao thuc UDP (cong 4210): MATLAB gui goi bat ky = "hello" (dang ky, giu lien ket); ESP32 day JSON
%   {t,m1,m2,r1,r2,au,sim,own,es,l:[TL TR BL BR 0-4095],rw:[ADC tho 0-4095],sat,pw,st}.  Lenh: P (nhip tim), G1 <do>, G2 <do>, S (dung motor), X (thoat mo phong).
% G*/S chi co tac dung khi thiet bi DANG o che do MO PHONG (bat tai cho: nut SIM tren TFT / cong tac tren web).
    properties
        host = ''
        httpPort = 80
        udpPort = 4210
        base = ''
        udp = []
        tel = []            % ban tin moi nhat (struct)
        telTic = []         % tic luc nhan ban tin
        helloTic = []
        connected = false
    end
    methods
        function ok = connect(obj, hostport)
            parts = strsplit(strtrim(hostport), ':');
            obj.host = parts{1};
            obj.httpPort = 80; if numel(parts) > 1, obj.httpPort = str2double(parts{2}); end
            obj.base = sprintf('http://%s:%d', obj.host, obj.httpPort);
            ok = false; obj.tel = []; obj.telTic = []; obj.connected = false;
            try
                s = jsondecode(webread([obj.base '/api/data'], weboptions('Timeout',1.5,'ContentType','text')));
            catch
                return
            end
            if isempty(obj.udp), obj.udp = udpport('datagram','IPV4'); end
            try, flush(obj.udp); catch, end
            obj.tel = ESP32Link.fromHttp(s); obj.telTic = tic;
            obj.hello(); obj.connected = true; ok = true;
        end
        function poll(obj)
            if isempty(obj.udp) || ~obj.connected, return; end
            n = obj.udp.NumDatagramsAvailable;
            if n > 0
                d = read(obj.udp, n, "string");
                try
                    obj.tel = jsondecode(char(d(end).Data)); obj.telTic = tic;
                catch
                end
            end
            if isempty(obj.helloTic) || toc(obj.helloTic) > 1.0, obj.hello(); end
        end
        function a = alive(obj)
            a = obj.connected && ~isempty(obj.telTic) && toc(obj.telTic) < 1.5;
        end
        function s = state(obj)
            s = struct('m1',NaN,'m2',NaN,'r1',false,'r2',false,'au',false,'sim',false,'own','NONE','es',false,'l',[0 0 0 0],'rw',[0 0 0 0],'sat',false,'ni',false,'pw',0,'st','');
            t = obj.tel;
            if isempty(t), return; end
            f = fieldnames(s);
            for i = 1:numel(f)
                if isfield(t,f{i}), s.(f{i}) = t.(f{i}); end
            end
            s.r1 = logical(s.r1); s.r2 = logical(s.r2); s.au = logical(s.au); s.sim = logical(s.sim); s.es = logical(s.es);
            s.sat = logical(s.sat); s.ni = logical(s.ni);
            s.l = double(s.l(:)'); s.rw = double(s.rw(:)');
        end
        function hello(obj),  obj.send('H'); obj.helloTic = tic; end
        function ping(obj),   obj.send('P'); end
        function gotoAxis(obj, axisNo, deg), obj.send(sprintf('G%d %.2f', axisNo, deg)); end
        function stopMotors(obj), obj.send('S'); end
        function exitSim(obj),  obj.send('X'); end
        function msg = calibrate(obj)
            % Can bang sang cua thiet bi that (lenh cal_zero): thiet bi se TU CHOI neu cam bien bao hoa hoac qua toi.
            msg = 'Khong gui duoc lenh can bang sang';
            try
                webread([obj.base '/cmd?c=cal_zero'], weboptions('Timeout',2,'ContentType','text'));
                pause(0.6);
                d = jsondecode(webread([obj.base '/api/data'], weboptions('Timeout',2,'ContentType','text')));
                if isfield(d,'calMsg') && ~isempty(d.calMsg), msg = d.calMsg; else, msg = 'Da gui lenh can bang sang'; end
            catch
            end
        end
        function stopHttp(obj)
            % dung khan cap qua HTTP (co tac dung ca khi khong o mo phong). Chan toi da 0.8 s.
            try, webread([obj.base '/cmd?c=stop'], weboptions('Timeout',0.8,'ContentType','text')); catch, end
        end
        function close(obj)
            if obj.connected
                for i = 1:3, obj.exitSim(); end      % dong MATLAB = tra thiet bi ve che do THAT ngay
            end
            obj.connected = false; obj.tel = []; obj.telTic = [];
            if ~isempty(obj.udp), delete(obj.udp); obj.udp = []; end
        end
    end
    methods (Access = private)
        function send(obj, msg)
            if isempty(obj.udp), return; end
            try, write(obj.udp, uint8(msg), "uint8", obj.host, obj.udpPort); catch, end
        end
    end
    methods (Static, Access = private)
        function t = fromHttp(s)
            g = @(f,d) ESP32Link.getf(s,f,d);
            t = struct('m1',g('motor1Angle',NaN),'m2',g('motor2Angle',NaN),'r1',g('motor1Running',0),'r2',g('motor2Running',0), ...
                'au',g('autoMode',0),'sim',g('simMode',0),'own',g('controlOwner','NONE'),'es',g('eStop',0), ...
                'l',[g('ldrTL',0) g('ldrTR',0) g('ldrBL',0) g('ldrBR',0)], ...
                'rw',[g('ldrRawTL',0) g('ldrRawTR',0) g('ldrRawBL',0) g('ldrRawBR',0)],'sat',g('ldrSat',0),'ni',g('isNight',0),'pw',g('solarPower',0),'st',g('trackStatus',''));
        end
        function v = getf(s, f, d)
            if isfield(s, f), v = s.(f); else, v = d; end
        end
    end
end
