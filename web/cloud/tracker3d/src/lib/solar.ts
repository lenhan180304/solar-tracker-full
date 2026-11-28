import { CONFIG } from '../config';

export const DEG = Math.PI / 180;
export const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

/**
 * Simplified sun path used for visualisation and DEMO mode.
 * Hour 6 → sunrise in the East (az 0°), 12 → South-high (az 90°), 18 → sunset in the West (az 180°).
 * Elevation is negative at night.
 */
export function sunPosition(hour: number): { azimuth: number; elevation: number } {
  const f = (hour - 6) / 12; // 0..1 during the day
  const azimuth = f * 180;
  const elevation = 78 * Math.sin(Math.PI * f);
  return { azimuth, elevation };
}

/** Unit vector in scene coordinates: +X East, +Y Up, +Z South. Azimuth 0° = East, 90° = South, 180° = West. */
export function dirFromAngles(azimuthDeg: number, elevationDeg: number): [number, number, number] {
  const a = azimuthDeg * DEG;
  const e = elevationDeg * DEG;
  return [Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e)];
}

export function clampTracker(az: number, el: number) {
  return {
    azimuth: clamp(az, CONFIG.azimuthMin, CONFIG.azimuthMax),
    elevation: clamp(el, CONFIG.elevationMin, CONFIG.elevationMax),
  };
}

export function formatHour(h: number) {
  const hh = Math.floor(((h % 24) + 24) % 24);
  const mm = Math.floor((h - Math.floor(h)) * 60);
  return `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`;
}

/**
 * Real sun position (NOAA / Astronomical Almanac low-precision formula, error < 0.5°) for a UTC instant.
 * Returns azimuth measured from true North, clockwise (90 = East, 180 = South), and elevation above the horizon.
 */
export function solarPosition(date: Date, latDeg: number, lonDeg: number): { azimuth: number; elevation: number } {
  const n = date.getTime() / 86400000 + 2440587.5 - 2451545.0; // days since J2000.0
  const wrap = (x: number) => ((x % 360) + 360) % 360;
  const L = wrap(280.46 + 0.9856474 * n);
  const g = wrap(357.528 + 0.9856003 * n) * DEG;
  const lambda = (L + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * DEG;
  const eps = (23.439 - 0.0000004 * n) * DEG;
  const ra = Math.atan2(Math.cos(eps) * Math.sin(lambda), Math.cos(lambda));
  const dec = Math.asin(Math.sin(eps) * Math.sin(lambda));
  const gmstDeg = wrap(280.46061837 + 360.98564736629 * n);
  const H = (gmstDeg + lonDeg) * DEG - ra; // local hour angle
  const phi = latDeg * DEG;
  const el = Math.asin(Math.sin(phi) * Math.sin(dec) + Math.cos(phi) * Math.cos(dec) * Math.cos(H));
  const azS = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(phi) - Math.tan(dec) * Math.cos(phi)); // from South, +West
  return { azimuth: wrap(azS / DEG + 180), elevation: el / DEG };
}

/** True azimuth (from North, clockwise) -> scene azimuth (0 = East, 90 = South), turned by the frame orientation. */
export function sceneAzimuth(trueAz: number) {
  return trueAz - 90 + CONFIG.northOffsetDeg;
}
