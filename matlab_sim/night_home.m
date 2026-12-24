% FILE: night_home.m  -  TU THE BAN DEM / DON NANG BUOI SANG (chon theo mua)
%
%   Truc M2 chi quay nua Dong -> Bac -> Tay. Mat troi o Viet Nam (vi do ~10.8 Bac) phan lon thoi gian trong nam di qua
%   NUA PHIA NAM: khi do tam pin phai NGA RA SAU (M1 > 90) va M2 giam dan trong ngay (sang ~180 -> trua ~90 -> chieu ~0).
%   Vi vay tu the don nang buoi sang:
%     - mat troi giua trua o phia NAM (do xich vi < vi do, khoang thang 8 -> thang 4): M2 = 180, M1 = 160 (mat tam huong Dong)
%     - mat troi giua trua o phia BAC (mua he, khoang thang 5 -> thang 7):            M2 = 0,   M1 = 20  (mat tam huong Dong)
%
%   Duoc dung boi: tracker_step (che do ban dem)
function [h1, h2, ngaSau] = night_home(P)
dec = 23.45*sind(360/365*(284 + P.doy));     % do xich vi mat troi trong ngay (do)
ngaSau = dec < P.lat;                          % true: mat troi giua trua o phia Nam
if ngaSau
    h1 = P.max1; h2 = P.max2;                  % 160 / 180
else
    h1 = P.min1; h2 = P.min2;                  % 20 / 0
end
end
