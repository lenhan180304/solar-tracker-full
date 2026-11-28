function s = sun_from_azel(az, el)
s = [sind(az)*cosd(el), cosd(az)*cosd(el), sind(el)];
end
