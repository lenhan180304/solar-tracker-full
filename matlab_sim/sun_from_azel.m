% FILE: sun_from_azel.m  -  DOI Az/El -> vector don vi mat troi [Dong Bac Len]
%
%   Dung khi dat mat troi bang tay (thanh truot Az/El hoac bam chuot).
%
%   Duoc dung boi: SolarTrackerSim
% ============================================================================
function s = sun_from_azel(az, el)
s = [sind(az)*cosd(el), cosd(az)*cosd(el), sind(el)];
end
