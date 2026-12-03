/**
 * Cấu hình mô hình 3D trên trang Tổng quan (Cloud) — chỉnh cho khớp phần cứng thật.
 *
 * Quy ước góc của máy thật (firmware, 0–180°):
 *   M1 = trục NGANG (nghiêng tấm pin): 90° = tấm pin nằm ngang mặt ngửa lên, 0° / 180° = ngả hẳn về hai phía.
 *   M2 = trục ĐỨNG (xoay cả khung).
 * Trong mô hình: elevation = M1 (90 = nằm ngang), azimuth = M2.
 */
export const CONFIG = {
  /** Giới hạn góc (độ) của mô hình = giới hạn firmware */
  azimuthMin: 0,
  azimuthMax: 180,
  /** M1 chỉ quay 20°–160° (tổng 140°), giống MOTOR1_MIN/MAX_ANGLE của firmware */
  elevationMin: 20,
  elevationMax: 160,
  /** ESP32 khởi động ở M1 = 90, M2 = 90 */
  home: { azimuth: 90, elevation: 90 },
  /** Đảo chiều hiển thị nếu mô hình quay ngược với máy thật (+1 hoặc -1) */
  azimuthSign: -1, // M2 quay nguoc mo hinh goc (da kiem tra tren may that 24/11/2026)
  elevationSign: 1,
  /** Hướng phần quay so với la bàn: 180 = khi M2 = 0° motor 1 (trục nghiêng) nằm phía Nam (S) (người dùng xác nhận 26/11/2026) */
  azimuthOffsetDeg: 180,
  /** Hướng đặt máy thật: xoay hướng Bắc của mô hình (độ). 0 = chữ E/S/W/N trên nền trùng hướng thật */
  northOffsetDeg: 0,
  /** Truyền động trục đứng: puly GT2 20T trên motor, 60T trên trục (chỉ để vẽ puly quay) */
  azimuthDrive: { motorTeeth: 20, shaftTeeth: 60, centreDistanceM: 0.075 },
  /** File STL khoá trục in 3D (đường dẫn trên Cloud) */
  models: {
    shaftClampStl: '/models/khoa_truc_8mm_2040_v2.stl',
    /** Gia cong tac hanh trinh ban 3 (pcb/gia_cong_tac_v3): de + cot rang, con truot + khay */
    switchBaseStl: '/models/gia_ct_v3_de.stl',
    switchTrayStl: '/models/gia_ct_v3_khay.stl',
  },
  /** Tốc độ quay tối đa trên mô hình (độ/giây) ≈ tốc độ motor thật: M1 ~15°/s, M2 ~60°/s */
  slewElevationDegPerSec: 15,
  slewAzimuthDegPerSec: 60,

  /** Tấm pin 18 V – 20 W, 45 × 35 cm; widthM chạy dọc trục nghiêng. Cell cắt nửa: 18 cột × 2. */
  panel: { widthM: 0.45, heightM: 0.35, cellsX: 18, cellsY: 2, ratedW: 20, vmp: 18, voc: 21.6 },
};
