; ================================================================
; AUTOLISP SCRIPT: DỰNG HÌNH 3D TỦ ĐIỆN ĐIỀU KHIỂN SOLAR TRACKER
; DỰ ÁN: SOLAR TRACKER ESP32 - 2 TRỤC (AZIMUTH + ELEVATION)
; FILE: tudien.dwg
; ================================================================

(vl-load-com)

(defun c:DUNG_TUDIEN_3D ( / *error* acadApp doc mspace oldEcho oldOsm)
  (defun *error* (msg)
    (if oldEcho (setvar "CMDECHO" oldEcho))
    (if oldOsm (setvar "OSMODE" oldOsm))
    (princ (strcat "\n[ERROR] " msg))
    (princ)
  )

  (setq oldEcho (getvar "CMDECHO"))
  (setq oldOsm (getvar "OSMODE"))
  (setvar "CMDECHO" 0)
  (setvar "OSMODE" 0)

  (setq acadApp (vlax-get-acad-object))
  (setq doc (vla-get-ActiveDocument acadApp))
  (setq mspace (vla-get-ModelSpace doc))

  ; 1. Xóa toàn bộ đối tượng cũ trong bản vẽ
  (setq ssOld (ssget "X"))
  (if ssOld (command "._ERASE" ssOld ""))

  ; 2. Tạo hệ thống Layer màu sắc tiêu chuẩn công nghiệp
  (defun make-layer (name color)
    (if (not (tblsearch "LAYER" name))
      (command "._LAYER" "_M" name "_C" color "" "")
    )
  )

  (make-layer "TU_VO" 252)         ; Vỏ tủ điện sơn tĩnh điện (Xám nhạt RAL 7035)
  (make-layer "TU_CANH" 253)       ; Cánh cửa tủ điện
  (make-layer "TAM_GA" 30)         ; Tấm panel gá thiết bị (Tôn mạ kẽm / Cam kỹ thuật)
  (make-layer "RAY_NHOM" 9)        ; Ray nhôm DIN Rail 35mm (Trắng bạc)
  (make-layer "MANG_CAP" 8)        ; Máng luồn cáp nhựa PVC (Xám ghi)
  (make-layer "THIET_BI_BAOVE" 7)  ; Aptomat DC, Chống sét DC SPD, Cầu chì
  (make-layer "BO_SAC_SOLAR" 5)    ; Bộ sạc năng lượng mặt trời MPPT
  (make-layer "BO_MACH_CHINH" 3)   ; Bo mạch chủ PCB xanh lá, ESP32, TMC2208, INA219
  (make-layer "AC_QUY" 250)        ; Bình Ắc quy lưu trữ 12V (Đen than)
  (make-layer "DOMINO_DAU_DAY" 7)  ; Cầu đấu dây Domino DIN Rail
  (make-layer "THIET_BI_CANH" 1)   ; Màn hình TFT 2.8", Nút E-Stop, Nút Reset, Đèn báo
  (make-layer "OC_SIET_CAP" 8)     ; Ốc siết cáp chống nước PG9/PG11

  ; Helper function: Tạo Box 3D
  (defun add-box (p1 p2 layerName colorNum / ent)
    (setvar "CLAYER" layerName)
    (command "._BOX" p1 p2)
    (setq ent (entlast))
    (if colorNum (command "._CHPROP" ent "" "_C" colorNum ""))
    ent
  )

  ; Helper function: Tạo Cylinder 3D theo trục Z
  (defun add-cyl-z (cen rad h layerName colorNum / ent)
    (setvar "CLAYER" layerName)
    (command "._CYLINDER" cen rad h)
    (setq ent (entlast))
    (if colorNum (command "._CHPROP" ent "" "_C" colorNum ""))
    ent
  )

  ; Helper function: Tạo Cylinder 3D vươn theo trục Y (vuông góc mặt cánh tủ)
  (defun add-cyl-y (cen rad len layerName colorNum / ent p2)
    (setvar "CLAYER" layerName)
    (setq p2 (list (car cen) (+ (cadr cen) len) (caddr cen)))
    (command "._CYLINDER" cen rad "_A" p2)
    (setq ent (entlast))
    (if colorNum (command "._CHPROP" ent "" "_C" colorNum ""))
    ent
  )

  (princ "\n--- Đang dựng vỏ tủ điện công nghiệp 400x200x500mm ---")

  ; ================================================================
  ; 3. VỎ TỦ ĐIỆN CHÍNH (ENCLOSURE: W=400, D=200, H=500, Dày 2mm)
  ; ================================================================
  ; Đáy tủ
  (add-box '(0.0 0.0 0.0) '(400.0 200.0 2.0) "TU_VO" 252)
  ; Nắp trên đỉnh tủ
  (add-box '(0.0 0.0 498.0) '(400.0 200.0 500.0) "TU_VO" 252)
  ; Vách lưng
  (add-box '(0.0 0.0 0.0) '(400.0 2.0 500.0) "TU_VO" 252)
  ; Vách hông phải (X=0)
  (add-box '(0.0 0.0 0.0) '(2.0 200.0 500.0) "TU_VO" 252)
  ; Vách hông trái bản lề (X=400)
  (add-box '(398.0 0.0 0.0) '(400.0 200.0 500.0) "TU_VO" 252)
  ; Mái vát che mưa đỉnh tủ (Canopy)
  (add-box '(-5.0 -5.0 500.0) '(405.0 215.0 504.0) "TU_VO" 253)

  ; ================================================================
  ; 4. TẤM GÁ THIẾT BỊ (BACKPLATE PANEL: 370x470mm)
  ; ================================================================
  (add-box '(15.0 6.0 15.0) '(385.0 8.0 485.0) "TAM_GA" 30)
  ; 4 Ốc bắt tấm gá ở 4 góc
  (add-cyl-y '(25.0 8.0 25.0) 4.0 2.0 "TAM_GA" 9)
  (add-cyl-y '(375.0 8.0 25.0) 4.0 2.0 "TAM_GA" 9)
  (add-cyl-y '(25.0 8.0 475.0) 4.0 2.0 "TAM_GA" 9)
  (add-cyl-y '(375.0 8.0 475.0) 4.0 2.0 "TAM_GA" 9)

  ; ================================================================
  ; 5. HỆ THỐNG MÁNG CÁP NHỰA PVC (SLOTTED WIRING DUCTS 30x40mm)
  ; ================================================================
  ; Máng dọc phải (X=20..50)
  (add-box '(20.0 8.0 25.0) '(50.0 48.0 475.0) "MANG_CAP" 8)
  ; Máng dọc trái (X=350..380)
  (add-box '(350.0 8.0 25.0) '(380.0 48.0 475.0) "MANG_CAP" 8)
  ; Máng ngang tầng trên (ngăn cách khối bảo vệ và bộ điều khiển)
  (add-box '(50.0 8.0 340.0) '(350.0 48.0 370.0) "MANG_CAP" 8)
  ; Máng ngang tầng giữa (ngăn cách bộ điều khiển và khối ắc quy)
  (add-box '(50.0 8.0 170.0) '(350.0 48.0 200.0) "MANG_CAP" 8)

  ; ================================================================
  ; 6. THANH RAY NHÔM DIN RAIL 35mm
  ; ================================================================
  ; Ray 1 (Tầng 1 - Trên cùng cho thiết bị đóng cắt bảo vệ)
  (add-box '(50.0 8.0 410.0) '(350.0 15.0 445.0) "RAY_NHOM" 9)
  ; Ray 2 (Tầng 3 - Dưới cùng cho hàng kẹp Domino)
  (add-box '(225.0 8.0 75.0) '(350.0 15.0 110.0) "RAY_NHOM" 9)

  ; ================================================================
  ; 7. TẦNG TRÊN: KHỐI THIẾT BỊ BẢO VỆ & ĐÓNG CẮT (DIN RAIL 1)
  ; ================================================================
  ; --- A. DC MCB 2P #1: Aptomat Pin Mặt Trời (PV Solar) ---
  (add-box '(75.0 15.0 385.0) '(111.0 85.0 465.0) "THIET_BI_BAOVE" 254) ; Thân trắng
  (add-box '(80.0 65.0 415.0) '(106.0 85.0 435.0) "THIET_BI_BAOVE" 250) ; Hốc gạt
  (add-box '(88.0 85.0 418.0) '(98.0 95.0 432.0) "THIET_BI_BAOVE" 1)    ; Cần gạt ĐỎ
  ; Vít kẹp cực PV+, PV-
  (add-cyl-z '(84.0 50.0 465.0) 2.5 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(102.0 50.0 465.0) 2.5 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(84.0 50.0 381.0) 2.5 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(102.0 50.0 381.0) 2.5 4.0 "RAY_NHOM" 9)

  ; --- B. DC MCB 2P #2: Aptomat Ắc Quy (Battery) ---
  (add-box '(121.0 15.0 385.0) '(157.0 85.0 465.0) "THIET_BI_BAOVE" 254)
  (add-box '(126.0 65.0 415.0) '(152.0 85.0 435.0) "THIET_BI_BAOVE" 250)
  (add-box '(134.0 85.0 418.0) '(144.0 95.0 432.0) "THIET_BI_BAOVE" 250) ; Cần gạt ĐEN
  (add-cyl-z '(130.0 50.0 465.0) 2.5 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(148.0 50.0 465.0) 2.5 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(130.0 50.0 381.0) 2.5 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(148.0 50.0 381.0) 2.5 4.0 "RAY_NHOM" 9)

  ; --- C. CHỐNG SÉT LAN TRUYỀN DC (DC SPD 2P) ---
  (add-box '(167.0 15.0 385.0) '(203.0 85.0 465.0) "THIET_BI_BAOVE" 30)  ; Thân màu Cam SPD
  (add-box '(171.0 65.0 405.0) '(199.0 85.0 445.0) "THIET_BI_BAOVE" 253) ; Cartridge rút
  (add-box '(175.0 85.0 420.0) '(183.0 86.0 430.0) "THIET_BI_BAOVE" 3)   ; Cửa sổ chỉ thị XANH LÁ
  (add-box '(187.0 85.0 420.0) '(195.0 86.0 430.0) "THIET_BI_BAOVE" 3)

  ; --- D. CẦU CHÌ BẢO VỆ DC (DC FUSE HOLDER 1P) ---
  (add-box '(213.0 15.0 385.0) '(231.0 85.0 465.0) "THIET_BI_BAOVE" 254)
  (add-box '(216.0 65.0 410.0) '(228.0 85.0 440.0) "THIET_BI_BAOVE" 8)

  ; ================================================================
  ; 8. TẦNG GIỮA: BỘ SẠC MPPT & BO MẠCH ĐIỀU KHIỂN TRUNG TÂM
  ; ================================================================
  ; --- A. BỘ SẠC PIN MẶT TRỜI (SOLAR CHARGE CONTROLLER MPPT) ---
  (add-box '(65.0 8.0 210.0) '(195.0 53.0 330.0) "BO_SAC_SOLAR" 5)       ; Thân nhôm Xanh biển
  (add-box '(95.0 53.0 270.0) '(165.0 54.0 310.0) "BO_SAC_SOLAR" 3)     ; Kính LCD màu xanh lá
  (add-cyl-y '(115.0 53.0 250.0) 4.0 3.0 "BO_SAC_SOLAR" 7)
  (add-cyl-y '(145.0 53.0 250.0) 4.0 3.0 "BO_SAC_SOLAR" 7)
  (add-box '(80.0 15.0 205.0) '(180.0 40.0 215.0) "BO_SAC_SOLAR" 250)
  (add-cyl-z '(90.0 25.0 205.0) 3.0 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(110.0 25.0 205.0) 3.0 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(130.0 25.0 205.0) 3.0 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(150.0 25.0 205.0) 3.0 4.0 "RAY_NHOM" 9)
  (add-cyl-z '(170.0 25.0 205.0) 3.0 4.0 "RAY_NHOM" 9)

  ; --- B. BO MẠCH ĐIỀU KHIỂN CHÍNH (MAIN PCB 130x130mm) ---
  ; 4 Cọc đồng Standoff nâng bo mạch
  (add-cyl-y '(215.0 8.0 210.0) 3.0 6.0 "RAY_NHOM" 40)
  (add-cyl-y '(335.0 8.0 210.0) 3.0 6.0 "RAY_NHOM" 40)
  (add-cyl-y '(215.0 8.0 330.0) 3.0 6.0 "RAY_NHOM" 40)
  (add-cyl-y '(335.0 8.0 330.0) 3.0 6.0 "RAY_NHOM" 40)

  ; Tấm Bo mạch PCB sợi thủy tinh màu xanh lá FR-4
  (add-box '(210.0 14.0 205.0) '(340.0 16.0 335.0) "BO_MACH_CHINH" 3)

  ; 1. Module ESP32 38-Pin DevKit
  (add-box '(220.0 16.0 270.0) '(275.0 20.0 325.0) "BO_MACH_CHINH" 250)
  (add-box '(235.0 20.0 290.0) '(265.0 23.0 320.0) "BO_MACH_CHINH" 254) ; Shield kim loại bạc
  (add-box '(220.0 16.0 270.0) '(224.0 22.0 325.0) "BO_MACH_CHINH" 8)
  (add-box '(271.0 16.0 270.0) '(275.0 22.0 325.0) "BO_MACH_CHINH" 8)

  ; 2. Module Driver Động Cơ TMC2208 #1 (Trục Ngang M1 - Azimuth)
  (add-box '(285.0 16.0 280.0) '(305.0 20.0 305.0) "BO_MACH_CHINH" 1)
  (add-box '(287.0 20.0 282.0) '(303.0 34.0 303.0) "BO_MACH_CHINH" 4)   ; Tản nhiệt nhôm xanh có khía

  ; 3. Module Driver Động Cơ TMC2208 #2 (Trục Dọc M2 - Elevation)
  (add-box '(315.0 16.0 280.0) '(335.0 20.0 305.0) "BO_MACH_CHINH" 1)
  (add-box '(317.0 20.0 282.0) '(333.0 34.0 303.0) "BO_MACH_CHINH" 4)

  ; 4. Cảm biến dòng/áp INA219 #1 (Đo Pin PV - 0x40)
  (add-box '(220.0 16.0 220.0) '(245.0 20.0 250.0) "BO_MACH_CHINH" 5)
  (add-box '(228.0 20.0 230.0) '(237.0 23.0 240.0) "BO_MACH_CHINH" 250)

  ; 5. Cảm biến dòng/áp INA219 #2 (Đo Ắc Quy - 0x41)
  (add-box '(250.0 16.0 220.0) '(275.0 20.0 250.0) "BO_MACH_CHINH" 5)
  (add-box '(258.0 20.0 230.0) '(267.0 23.0 240.0) "BO_MACH_CHINH" 250)

  ; 6. Mạch hạ áp Buck DC-DC LM2596 (12V xuống 5V cấp ESP32)
  (add-box '(285.0 16.0 215.0) '(335.0 20.0 255.0) "BO_MACH_CHINH" 5)
  (add-cyl-y '(300.0 20.0 235.0) 7.0 8.0 "BO_MACH_CHINH" 250)
  (add-cyl-y '(320.0 20.0 225.0) 4.0 12.0 "RAY_NHOM" 254)
  (add-cyl-y '(320.0 20.0 245.0) 4.0 12.0 "RAY_NHOM" 254)

  ; 7. Quạt tản nhiệt DC Mini 40x40mm làm mát cụm driver
  (add-box '(285.0 38.0 270.0) '(335.0 48.0 320.0) "BO_MACH_CHINH" 250)
  (add-cyl-y '(310.0 38.0 295.0) 18.0 10.0 "BO_MACH_CHINH" 8)

  ; ================================================================
  ; 9. TẦNG DƯỚI: NGUỒN ẮC QUY 12V & CẦU ĐẤU DÂY DOMINO
  ; ================================================================
  ; --- A. BÌNH ẮC QUY LƯU TRỮ 12V (BATTERY 151x65x95mm) ---
  (add-box '(60.0 25.0 20.0) '(211.0 90.0 115.0) "AC_QUY" 250)
  (add-box '(60.0 25.0 115.0) '(211.0 90.0 120.0) "AC_QUY" 8)
  (add-cyl-z '(75.0 57.0 120.0) 6.0 10.0 "AC_QUY" 1)    ; Cọc ĐỎ (+)
  (add-cyl-z '(196.0 57.0 120.0) 6.0 10.0 "AC_QUY" 250) ; Cọc ĐEN (-)

  ; --- B. CẦU ĐẤU DÂY DOMINO (TERMINAL BLOCKS - 11 TÉP TRÊN RAY 2) ---
  (setq domX 235.0)
  (add-box (list domX 15.0 65.0) (list (+ domX 18.0) 55.0 115.0) "DOMINO_DAU_DAY" 30) ; 2 Tép PV Cam
  (setq domX (+ domX 18.0))
  (add-box (list domX 15.0 65.0) (list (+ domX 18.0) 55.0 115.0) "DOMINO_DAU_DAY" 5)  ; 2 Tép Bat Lam
  (setq domX (+ domX 18.0))
  (add-box (list domX 15.0 65.0) (list (+ domX 36.0) 55.0 115.0) "DOMINO_DAU_DAY" 8)  ; 4 Tép Motor Xám
  (setq domX (+ domX 36.0))
  (add-box (list domX 15.0 65.0) (list (+ domX 28.0) 55.0 115.0) "DOMINO_DAU_DAY" 3)  ; 3 Tép LDR Xanh lá
  (add-box '(228.0 15.0 65.0) '(234.0 55.0 115.0) "RAY_NHOM" 9)
  (add-box '(336.0 15.0 65.0) '(342.0 55.0 115.0) "RAY_NHOM" 9)

  ; --- C. ỐC SIẾT CÁP CHỐNG NƯỚC (CABLE GLANDS ĐÁY TỦ) ---
  (add-cyl-z '(80.0 100.0 -12.0) 10.0 15.0 "OC_SIET_CAP" 8)
  (add-cyl-z '(140.0 100.0 -12.0) 10.0 15.0 "OC_SIET_CAP" 8)
  (add-cyl-z '(260.0 100.0 -12.0) 10.0 15.0 "OC_SIET_CAP" 8)
  (add-cyl-z '(320.0 100.0 -12.0) 10.0 15.0 "OC_SIET_CAP" 8)

  ; ================================================================
  ; 10. CÁNH CỬA TỦ ĐIỆN VÀ THIẾT BỊ MẶT TỦ (BẢN LỀ TẠI X=400, MỞ -115 ĐỘ)
  ; ================================================================
  (princ "\n--- Đang dựng cánh cửa tủ điện và màn hình TFT, nút bấm ---")

  (setq ssDoor (ssadd))

  ; Tấm tôn cánh tủ (400x500x2mm) vẽ ở mặt trước Y=200
  (setq eDoor (add-box '(0.0 200.0 0.0) '(400.0 202.0 500.0) "TU_CANH" 253))
  (ssadd eDoor ssDoor)

  ; Khung viền màn hình TFT LCD 2.8" ILI9341 khoét trên mặt cánh tủ
  (setq eTftFrame (add-box '(140.0 202.0 320.0) '(260.0 206.0 420.0) "THIET_BI_CANH" 250))
  (ssadd eTftFrame ssDoor)
  ; Mặt kính hiển thị TFT (Đang phát sáng giao diện đồ họa Solar Tracker)
  (setq eTftGlass (add-box '(148.0 206.0 330.0) '(252.0 207.0 410.0) "THIET_BI_CANH" 4))
  (ssadd eTftGlass ssDoor)

  ; Nút dừng khẩn cấp Emergency Stop (E-Stop): Vành vàng, nấm đỏ xoay nhả vươn theo trục Y
  (setq eEstopBase (add-cyl-y '(320.0 202.0 240.0) 18.0 6.0 "THIET_BI_CANH" 40)) ; Vành vàng
  (ssadd eEstopBase ssDoor)
  (setq eEstopHead (add-cyl-y '(320.0 208.0 240.0) 22.0 20.0 "THIET_BI_CANH" 1)) ; Nấm đỏ
  (ssadd eEstopHead ssDoor)

  ; Nút nhấn mềm Soft Reset (GPIO 35): Nút tròn Inox mặt xanh lá
  (setq eBtnReset (add-cyl-y '(240.0 202.0 240.0) 12.0 8.0 "THIET_BI_CANH" 3))
  (ssadd eBtnReset ssDoor)

  ; Đèn báo nguồn Power Pilot Lamp: Đèn vòm xanh lá
  (setq eLamp (add-cyl-y '(160.0 202.0 240.0) 12.0 10.0 "THIET_BI_CANH" 3))
  (ssadd eLamp ssDoor)

  ; Khóa tủ dạng gạt tay nắm (Industrial Cam Lock)
  (setq eLock (add-cyl-y '(30.0 202.0 250.0) 14.0 8.0 "RAY_NHOM" 9))
  (ssadd eLock ssDoor)

  ; --- THIẾT BỊ PHÍA SAU CÁNH CỬA TỦ (INNER DOOR ASSEMBLY & WIRING) ---
  ; 1. Mặt sau bo mạch TFT LCD 2.8" (PCB đế xanh + hàng chân cắm SPI 14 chân)
  (setq eTftBackPcb (add-box '(135.0 194.0 315.0) '(265.0 200.0 425.0) "BO_SAC_SOLAR" 5))
  (ssadd eTftBackPcb ssDoor)
  (setq eTftHeader (add-box '(140.0 186.0 318.0) '(260.0 194.0 326.0) "BO_MACH_CHINH" 250))
  (ssadd eTftHeader ssDoor)

  ; 2. Cụm tiếp điểm phía sau Nút E-Stop (Khối công tắc NO/NC màu vàng công nghiệp)
  (setq eEstopBlock (add-box '(306.0 178.0 226.0) '(334.0 200.0 254.0) "THIET_BI_CANH" 40))
  (ssadd eEstopBlock ssDoor)
  (setq eEstopTerm1 (add-cyl-y '(312.0 172.0 240.0) 2.5 6.0 "RAY_NHOM" 9))
  (ssadd eEstopTerm1 ssDoor)
  (setq eEstopTerm2 (add-cyl-y '(328.0 172.0 240.0) 2.5 6.0 "RAY_NHOM" 9))
  (ssadd eEstopTerm2 ssDoor)

  ; 3. Thân ống ren inox phía sau nút Reset
  (setq eResetBody (add-cyl-y '(240.0 185.0 240.0) 10.0 15.0 "RAY_NHOM" 9))
  (ssadd eResetBody ssDoor)

  ; 4. Đui đèn và chân cắm phía sau Đèn báo nguồn
  (setq eLampBody (add-cyl-y '(160.0 180.0 240.0) 11.0 20.0 "BO_MACH_CHINH" 250))
  (ssadd eLampBody ssDoor)

  ; 5. Lưỡi gà thép gài khóa tủ (Locking cam tongue)
  (setq eLockTongue (add-box '(26.0 192.0 215.0) '(34.0 200.0 265.0) "RAY_NHOM" 9))
  (ssadd eLockTongue ssDoor)

  ; 6. Máng nẹp đi dây cánh cửa tủ (Door wiring duct)
  (setq eDoorDuct (add-box '(130.0 190.0 270.0) '(365.0 200.0 295.0) "MANG_CAP" 8))
  (ssadd eDoorDuct ssDoor)

  ; 7. Ống ruột gà luồn dây uốn lượn sang thân tủ (Flexible conduit sleeve)
  (setq eDoorHarness (add-box '(365.0 190.0 275.0) '(395.0 198.0 290.0) "BO_MACH_CHINH" 250))
  (ssadd eDoorHarness ssDoor)

  ; 2 Bản lề cơ khí inox bên sườn trái (ở X=400, Y=200)
  (add-cyl-z '(400.0 198.0 100.0) 5.0 30.0 "RAY_NHOM" 9)
  (add-cyl-z '(400.0 198.0 370.0) 5.0 30.0 "RAY_NHOM" 9)

  ; Xoay cánh cửa và toàn bộ thiết bị mặt tủ mở góc -115 độ quanh trục bản lề (400, 200, 0)
  (command "._ROTATE" ssDoor "" '(400.0 200.0 0.0) -115.0)

  ; ================================================================
  ; 11. THIẾT LẬP GÓC NHÌN 3D VÀ LƯU CÁC NAMED VIEWS
  ; ================================================================
  (command "._VSCURRENT" "_Conceptual")

  ; Lưu góc nhìn 1: Nhìn trực diện bên ngoài cánh tủ (Màn hình TFT + Nút điều khiển)
  (command "._VPOINT" (list 1.5 1.2 0.8))
  (command "._ZOOM" "._E")
  (command "._VIEW" "_S" "CANH_TUDIEN_NGOAI")

  ; Lưu góc nhìn 2: Nhìn toàn cảnh nội thất bên trong tủ điện (Đầy đủ linh kiện)
  (command "._VPOINT" (list -0.9 1.7 0.9))
  (command "._ZOOM" "._E")
  (command "._VIEW" "_S" "NOI_THAT_TUDIEN")

  ; Lưu file bản vẽ tudien.dwg
  (command "._QSAVE")

  (setvar "CMDECHO" oldEcho)
  (setvar "OSMODE" oldOsm)

  (princ "\n[THÀNH CÔNG] Đã dựng hoàn tất mô hình 3D tủ điện Solar Tracker!")
  (princ "\nFile bản vẽ tudien.dwg đã được cập nhật và lưu thành công!")
  (princ)
)

; Tự động chạy lệnh khi file được load
(c:DUNG_TUDIEN_3D)
