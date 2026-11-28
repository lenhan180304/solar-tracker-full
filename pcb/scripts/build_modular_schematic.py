# -*- coding: utf-8 -*-
"""
Python script to build the complete, perfectly aligned AutoCAD schematic with a DEDICATED 12V BATTERY BLOCK.
Layout: 5 Columns in Row 1 (exactly like reference image with clean separated power stages):
- Row 1 (Top, Y: 195 to 289):
    * Block 1.1: X: 8 to 85   -> Nguồn Pin PV & INA219 #1 (20W Mono, Voc 21.6V -> INA219 #1)
    * Block 1.2: X: 85 to 168  -> Sạc MPPT Buck (Vin 6-36V -> Vout 14.4V, 5A)
    * Block 1.3: X: 168 to 248 -> Khối Ắc Quy 12V & INA219 #2 (Ắc quy lưu trữ 12V, đo dòng sạc/xả qua INA219 #2)
    * Block 1.4: X: 248 to 328 -> Hạ Áp 5V Hệ Thống (LM2596 Buck Module)
    * Block 1.5: X: 328 to 412 -> Màn Hình TFT 2.8" SPI (ILI9341 & XPT2046)

- Row 2 (Middle, Y: 95 to 195):
    * Block 2.1: X: 8 to 125   -> Cảm Biến Ánh Sáng LDR 5528 (4 kênh TL, TR, BL, BR chuẩn phân áp)
    * Block 2.2: X: 125 to 295 -> Bộ Xử Lý Trung Tâm ESP32-WROOM-32 (38 Chân)
    * Block 2.3: X: 295 to 412 -> Cảm Biến Nhiệt Ẩm DHT11

- Row 3 (Bottom, Y: 8 to 95):
    * Block 3.1: X: 8 to 135   -> Động Cơ 1 (Azimuth - Driver TMC2208 #1 + NEMA 17 M1)
    * Block 3.2: X: 135 to 260 -> Động Cơ 2 (Elevation - Driver TMC2208 #2 + NEMA 17 M2)
    * Block 3.3: X: 260 to 412 -> Khung Tên Bản Vẽ Đồ Án Chuẩn
"""

def generate_schematic():
    out = []
    out.append('(setvar "CMDECHO" 0)')
    out.append('(setvar "OSMODE" 0)')
    out.append('(command "_ERASE" "ALL" "")')

    # Utility LISP functions using entmake
    out.append("""
(defun make-layer (name col / )
  (if (null (tblsearch "LAYER" name))
    (entmake
      (list
        '(0 . "LAYER")
        '(100 . "AcDbSymbolTableRecord")
        '(100 . "AcDbLayerTableRecord")
        (cons 2 name)
        '(70 . 0)
        (cons 62 col)
        '(6 . "Continuous")
      )
    )
  )
)

(defun draw-box (x1 y1 x2 y2 lay / )
  (entmake
    (list
      '(0 . "LWPOLYLINE")
      '(100 . "AcDbEntity")
      '(100 . "AcDbPolyline")
      (cons 8 lay)
      '(90 . 4)
      '(70 . 1)
      (cons 10 (list x1 y1))
      (cons 10 (list x2 y1))
      (cons 10 (list x2 y2))
      (cons 10 (list x1 y2))
    )
  )
)

(defun draw-wire (x1 y1 x2 y2 lay / )
  (entmake
    (list
      '(0 . "LINE")
      '(100 . "AcDbEntity")
      '(100 . "AcDbLine")
      (cons 8 lay)
      (cons 10 (list x1 y1 0.0))
      (cons 11 (list x2 y2 0.0))
    )
  )
)

(defun draw-poly (pts lay / el)
  (setq el (list '(0 . "LWPOLYLINE") '(100 . "AcDbEntity") '(100 . "AcDbPolyline") (cons 8 lay) (cons 90 (length pts)) '(70 . 0)))
  (foreach p pts
    (setq el (append el (list (cons 10 p))))
  )
  (entmake el)
)

(defun draw-txt (txt x y h rot just lay / pt h72 h73)
  (setq pt (list x y 0.0))
  (setq h72 (cond ((= just "MR") 2) ((= just "MC") 1) ((= just "BC") 1) ((= just "TC") 1) (t 0)))
  (setq h73 (cond ((or (= just "ML") (= just "MR") (= just "MC")) 2) ((= just "BC") 1) ((= just "TC") 3) (t 0)))
  (entmake
    (list
      '(0 . "TEXT")
      '(100 . "AcDbEntity")
      '(100 . "AcDbText")
      (cons 8 lay)
      (cons 10 pt)
      (cons 11 pt)
      (cons 40 h)
      (cons 50 (* rot (/ pi 180.0)))
      (cons 1 txt)
      (cons 72 h72)
      (cons 73 h73)
    )
  )
)

(defun draw-dot (x y lay / )
  (entmake
    (list
      '(0 . "CIRCLE")
      '(100 . "AcDbEntity")
      '(100 . "AcDbCircle")
      (cons 8 lay)
      (cons 10 (list x y 0.0))
      (cons 40 0.7)
    )
  )
)

(defun draw-pin (x y lay / )
  (entmake
    (list
      '(0 . "CIRCLE")
      '(100 . "AcDbEntity")
      '(100 . "AcDbCircle")
      (cons 8 lay)
      (cons 10 (list x y 0.0))
      (cons 40 0.4)
    )
  )
)

;; GND Symbol
(defun draw-gnd (x y lay / )
  (draw-wire x y x (- y 2.5) lay)
  (draw-wire (- x 2.2) (- y 2.5) (+ x 2.2) (- y 2.5) lay)
  (draw-wire (- x 1.4) (- y 3.5) (+ x 1.4) (- y 3.5) lay)
  (draw-wire (- x 0.7) (- y 4.5) (+ x 0.7) (- y 4.5) lay)
  (draw-txt "GND" x (- y 6.2) 1.0 0 "MC" "COMP_LABEL")
)

;; Power VCC Arrow/Label Symbol
(defun draw-vcc (x y txt lay / )
  (draw-wire x y x (+ y 2.2) lay)
  (draw-wire (- x 1.8) (+ y 2.2) (+ x 1.8) (+ y 2.2) lay)
  (draw-wire (- x 1.8) (+ y 2.2) x (+ y 3.8) lay)
  (draw-wire (+ x 1.8) (+ y 2.2) x (+ y 3.8) lay)
  (draw-txt txt x (+ y 5.2) 1.1 0 "MC" lay)
)

;; Net Label Flag / Port
(defun draw-net-port (x y txt dir lay / )
  (if (= dir "L")
    (progn
      (draw-poly (list (list x y) (list (- x 2.0) (+ y 1.3)) (list (- x 12.0) (+ y 1.3)) (list (- x 12.0) (- y 1.3)) (list (- x 2.0) (- y 1.3)) (list x y)) lay)
      (draw-txt txt (- x 7.0) y 1.0 0 "MC" lay)
    )
    (progn
      (draw-poly (list (list x y) (list (+ x 2.0) (+ y 1.3)) (list (+ x 12.0) (+ y 1.3)) (list (+ x 12.0) (- y 1.3)) (list (+ x 2.0) (- y 1.3)) (list x y)) lay)
      (draw-txt txt (+ x 7.0) y 1.0 0 "MC" lay)
    )
  )
)

(defun draw-resistor (x y h lay / )
  (draw-box (- x 1.8) (- y (/ h 2.0)) (+ x 1.8) (+ y (/ h 2.0)) lay)
)
""")

    # Setup Layers
    out.append("""
(make-layer "0_BORDER" 7)
(make-layer "0_DIVIDER" 8)
(make-layer "0_BLOCK_TITLE" 1)
(make-layer "COMP_BODY" 7)
(make-layer "COMP_PIN" 8)
(make-layer "COMP_LABEL" 7)
(make-layer "NET_PWR_12V" 40)
(make-layer "NET_PWR_5V" 2)
(make-layer "NET_PWR_3V3" 1)
(make-layer "NET_GND" 3)
(make-layer "NET_LDR_ADC" 4)
(make-layer "NET_MOTOR_SIG" 30)
(make-layer "NET_MOTOR_COIL" 21)
(make-layer "NET_I2C" 6)
(make-layer "NET_SPI" 5)
(make-layer "NET_DHT" 210)
(make-layer "NET_JUNCTION" 7)
""")

    # Canvas & Outer Frame: 420 x 297 mm
    out.append('(draw-box 0 0 420 297 "0_BORDER")')
    out.append('(draw-box 8 8 412 289 "0_BORDER")')

    # Coordinate Reference Markings
    for idx, x in enumerate([75, 145, 215, 285, 355], start=1):
        out.append(f'(draw-txt "{idx}" {x} 293 1.8 0 "MC" "0_BORDER")')
        out.append(f'(draw-txt "{idx}" {x} 4 1.8 0 "MC" "0_BORDER")')
    for char, y in [("A", 245), ("B", 145), ("C", 55)]:
        out.append(f'(draw-txt "{char}" 4 {y} 1.8 0 "MC" "0_BORDER")')
        out.append(f'(draw-txt "{char}" 416 {y} 1.8 0 "MC" "0_BORDER")')

    # =========================================================================
    # SECTION DIVIDERS (Grid Layout)
    # =========================================================================
    # Horizontal Dividers:
    out.append('(draw-wire 8 195 412 195 "0_DIVIDER")') # Div Row 1 / Row 2
    out.append('(draw-wire 8 95 412 95 "0_DIVIDER")')   # Div Row 2 / Row 3

    # Vertical Dividers in Row 1 (5 Blocks: X: 8..85, 85..168, 168..248, 248..328, 328..412):
    out.append('(draw-wire 85 195 85 289 "0_DIVIDER")')
    out.append('(draw-wire 168 195 168 289 "0_DIVIDER")')
    out.append('(draw-wire 248 195 248 289 "0_DIVIDER")')
    out.append('(draw-wire 328 195 328 289 "0_DIVIDER")')

    # Vertical Dividers in Row 2 (3 Blocks: X: 8..125, 125..295, 295..412):
    out.append('(draw-wire 125 95 125 195 "0_DIVIDER")')
    out.append('(draw-wire 295 95 295 195 "0_DIVIDER")')

    # Vertical Dividers in Row 3 (3 Blocks: X: 8..135, 135..260, 260..412):
    out.append('(draw-wire 135 8 135 95 "0_DIVIDER")')
    out.append('(draw-wire 260 8 260 95 "0_DIVIDER")')

    # =========================================================================
    # ROW 1 - BLOCK 1.1: PIN QUANG ĐIỆN & INA219 #1 (X: 8 to 85, Y: 195 to 289)
    # Title at Y = 202
    # =========================================================================
    out.append('(draw-txt "Nguồn Pin PV" 46.5 202 2.1 0 "MC" "0_BLOCK_TITLE")')

    # Solar Panel Box: X: 12 to 42, Y: 228 to 278
    out.append('(draw-box 12 228 42 278 "COMP_BODY")')
    out.append('(draw-txt "PIN PV 20W" 27 272 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Mono 18V" 27 266 1.1 0 "MC" "COMP_LABEL")')
    out.append('(draw-box 15 232 39 260 "COMP_PIN")')
    out.append('(draw-wire 27 232 27 260 "COMP_PIN")')
    out.append('(draw-wire 15 246 39 246 "COMP_PIN")')
    # Outputs
    out.append('(draw-wire 42 262 48 262 "NET_PWR_12V")')
    out.append('(draw-txt "+18V" 45 265 0.9 0 "MC" "NET_PWR_12V")')
    out.append('(draw-wire 42 236 46 236 "NET_GND")')
    out.append('(draw-gnd 46 236 "NET_GND")')

    # INA219 #1 Box: X: 48 to 76, Y: 220 to 278
    out.append('(draw-box 48 220 76 278 "COMP_BODY")')
    out.append('(draw-txt "INA219 #1" 62 272 1.3 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "0x40 (PV)" 62 266 1.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "VIN+" 51 262 1.0 0 "ML" "COMP_LABEL")')
    out.append('(draw-txt "VIN-" 73 262 1.0 0 "MR" "COMP_LABEL")')
    # Output to MPPT
    out.append('(draw-wire 76 262 77 262 "NET_PWR_12V")')
    out.append('(draw-net-port 77 262 "PV_IN+" "R" "NET_PWR_12V")')

    # INA1 logic bottom pins
    out.append('(draw-wire 53 220 53 216 "NET_PWR_3V3")')
    out.append('(draw-vcc 53 216 "3V3" "NET_PWR_3V3")')
    out.append('(draw-wire 59 220 59 216 "NET_GND")')
    out.append('(draw-gnd 59 216 "NET_GND")')
    out.append('(draw-wire 65 220 65 215 "NET_I2C")')
    out.append('(draw-net-port 65 215 "SCL" "L" "NET_I2C")')
    out.append('(draw-wire 71 220 71 215 "NET_I2C")')
    out.append('(draw-net-port 71 215 "SDA" "R" "NET_I2C")')

    # =========================================================================
    # ROW 1 - BLOCK 1.2: MẠCH SẠC MPPT BUCK (X: 85 to 168, Y: 195 to 289)
    # Title at Y = 202
    # =========================================================================
    out.append('(draw-txt "Sạc MPPT Buck" 126.5 202 2.1 0 "MC" "0_BLOCK_TITLE")')

    # MPPT Box: X: 97 to 153, Y: 222 to 278
    out.append('(draw-box 97 222 153 278 "COMP_BODY")')
    out.append('(draw-txt "MPPT BUCK CONVERTER" 125 272 1.3 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Chuyên dụng Pin MT" 125 266 1.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Vin: 6V - 36V DC" 125 260 1.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Vout: 14.4V (Chuẩn Sạc)" 125 254 1.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Iout Max: 5A | LED Status" 125 248 1.0 0 "MC" "COMP_LABEL")')

    # MPPT Inputs
    out.append('(draw-net-port 97 262 "PV_IN+" "L" "NET_PWR_12V")')
    out.append('(draw-txt "IN+" 100 262 1.0 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 97 236 93 236 "NET_GND")')
    out.append('(draw-gnd 93 236 "NET_GND")')
    out.append('(draw-txt "IN-" 100 236 1.0 0 "ML" "COMP_LABEL")')

    # MPPT Outputs
    out.append('(draw-txt "OUT+" 150 262 1.0 0 "MR" "COMP_LABEL")')
    out.append('(draw-wire 153 262 157 262 "NET_PWR_12V")')
    out.append('(draw-net-port 157 262 "CHG_OUT" "R" "NET_PWR_12V")')

    out.append('(draw-txt "OUT-" 150 236 1.0 0 "MR" "COMP_LABEL")')
    out.append('(draw-wire 153 236 158 236 "NET_GND")')
    out.append('(draw-gnd 158 236 "NET_GND")')

    # =========================================================================
    # ROW 1 - BLOCK 1.3: DEDICATED ẮC QUY 12V & INA219 #2 (X: 168 to 248, Y: 195 to 289)
    # Title at Y = 202
    # =========================================================================
    out.append('(draw-txt "Ắc Quy 12V & Đo INA219" 208 202 2.1 0 "MC" "0_BLOCK_TITLE")')

    # INA219 #2 Box: X: 173 to 201, Y: 220 to 278
    out.append('(draw-box 173 220 201 278 "COMP_BODY")')
    out.append('(draw-txt "INA219 #2" 187 272 1.3 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "0x41 (Bat)" 187 266 1.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "VIN+" 176 262 1.0 0 "ML" "COMP_LABEL")')
    out.append('(draw-txt "VIN-" 198 262 1.0 0 "MR" "COMP_LABEL")')

    # Input to INA219 #2 from MPPT Charger
    out.append('(draw-net-port 173 262 "CHG_OUT" "L" "NET_PWR_12V")')

    # Wire from VIN- to Battery & +12V System Port
    out.append('(draw-wire 201 262 208 262 "NET_PWR_12V")')
    out.append('(draw-dot 205 262 "NET_JUNCTION")')
    out.append('(draw-wire 205 262 214 262 "NET_PWR_12V")')

    # DEDICATED BATTERY BOX: X: 214 to 242, Y: 228 to 278
    out.append('(draw-box 214 228 242 278 "COMP_BODY")')
    out.append('(draw-txt "BÌNH ẮC QUY" 228 272 1.3 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "12V / 14.4V" 228 266 1.1 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Lead-Acid" 228 260 0.9 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "LiFePO4" 228 255 0.9 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "BAT+" 217 262 1.0 0 "ML" "COMP_LABEL")')
    out.append('(draw-txt "BAT-" 217 236 1.0 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 214 236 210 236 "NET_GND")')
    out.append('(draw-gnd 210 236 "NET_GND")')

    # Battery Terminal Graphic inside box
    out.append('(draw-wire 223 246 233 246 "NET_PWR_12V")')
    out.append('(draw-wire 225 243 231 243 "NET_GND")')
    out.append('(draw-wire 223 240 233 240 "NET_PWR_12V")')
    out.append('(draw-wire 225 237 231 237 "NET_GND")')

    # Output +12V System Power Port (goes down to LM2596 & Motor Drivers)
    out.append('(draw-wire 205 262 205 250 "NET_PWR_12V")')
    out.append('(draw-net-port 205 250 "+12V" "R" "NET_PWR_12V")')

    # INA2 logic bottom pins
    out.append('(draw-wire 178 220 178 216 "NET_PWR_3V3")')
    out.append('(draw-vcc 178 216 "3V3" "NET_PWR_3V3")')
    out.append('(draw-wire 184 220 184 216 "NET_GND")')
    out.append('(draw-gnd 184 216 "NET_GND")')
    out.append('(draw-wire 190 220 190 215 "NET_I2C")')
    out.append('(draw-net-port 190 215 "SCL" "L" "NET_I2C")')
    out.append('(draw-wire 196 220 196 215 "NET_I2C")')
    out.append('(draw-net-port 196 215 "SDA" "R" "NET_I2C")')

    # =========================================================================
    # ROW 1 - BLOCK 1.4: HẠ ÁP 5V LM2596 (X: 248 to 328, Y: 195 to 289)
    # Title at Y = 202
    # =========================================================================
    out.append('(draw-txt "Hạ Áp 5V Hệ Thống" 288 202 2.1 0 "MC" "0_BLOCK_TITLE")')

    # LM2596 Box: X: 260 to 316, Y: 226 to 278
    out.append('(draw-box 260 226 316 278 "COMP_BODY")')
    out.append('(draw-txt "VR1: LM2596" 288 272 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Buck 12V -> 5V (3A)" 288 266 1.1 0 "MC" "COMP_LABEL")')

    # Input 12V & GND
    out.append('(draw-net-port 260 260 "+12V" "L" "NET_PWR_12V")')
    out.append('(draw-txt "VIN" 263 260 1.1 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 260 240 255 240 "NET_GND")')
    out.append('(draw-gnd 255 240 "NET_GND")')
    out.append('(draw-txt "GND" 263 240 1.1 0 "ML" "COMP_LABEL")')

    # Output 5V & GND
    out.append('(draw-txt "VOUT" 313 260 1.1 0 "MR" "COMP_LABEL")')
    out.append('(draw-wire 316 260 322 260 "NET_PWR_5V")')
    out.append('(draw-dot 320 260 "NET_JUNCTION")')
    out.append('(draw-vcc 320 260 "+5V" "NET_PWR_5V")')

    out.append('(draw-txt "GND" 313 240 1.1 0 "MR" "COMP_LABEL")')
    out.append('(draw-wire 316 240 322 240 "NET_GND")')
    out.append('(draw-gnd 322 240 "NET_GND")')

    # Filter capacitor C1
    out.append('(draw-wire 320 260 320 252 "NET_PWR_5V")')
    out.append('(draw-wire 317 252 323 252 "NET_PWR_5V")')
    out.append('(draw-wire 318 249 322 249 "NET_GND")')
    out.append('(draw-wire 320 249 320 240 "NET_GND")')
    out.append('(draw-dot 320 240 "NET_JUNCTION")')
    out.append('(draw-txt "100uF" 324 250 0.9 0 "ML" "COMP_LABEL")')

    # =========================================================================
    # ROW 1 - BLOCK 1.5: MÀN HÌNH TFT 2.8" SPI (X: 328 to 412, Y: 195 to 289)
    # Title at Y = 202
    # =========================================================================
    out.append('(draw-txt "Màn Hình TFT 2.8\\" SPI" 370 202 2.1 0 "MC" "0_BLOCK_TITLE")')

    # TFT Box: X: 352 to 398, Y: 212 to 282
    out.append('(draw-box 352 212 398 282 "COMP_BODY")')
    out.append('(draw-txt "ILI9341 + TOUCH" 375 278 1.3 0 "MC" "COMP_LABEL")')

    tft_header_pins = [
        ("VCC", "3V3", "NET_PWR_3V3"),
        ("GND", "GND", "NET_GND"),
        ("CS", "TFT_CS", "NET_SPI"),
        ("RST", "TFT_RST", "NET_SPI"),
        ("DC", "TFT_DC", "NET_SPI"),
        ("MOSI", "MOSI", "NET_SPI"),
        ("SCK", "SCK", "NET_SPI"),
        ("LED", "TFT_BL", "NET_SPI"),
        ("MISO", "MISO", "NET_SPI"),
        ("T_CS", "T_CS", "NET_SPI")
    ]
    for idx, (pname, netname, lay) in enumerate(tft_header_pins):
        py = 272 - (idx * 6.0)
        out.append(f'(draw-wire 342 {py} 352 {py} "{lay}")')
        out.append(f'(draw-txt "{pname}" 354 {py} 1.0 0 "ML" "COMP_LABEL")')
        out.append(f'(draw-txt "{idx+1}" 348 {py+0.8} 0.8 0 "MC" "COMP_PIN")')
        if pname == "VCC":
            out.append(f'(draw-vcc 342 {py} "3V3" "{lay}")')
        elif pname == "GND":
            out.append(f'(draw-gnd 342 {py} "{lay}")')
        else:
            out.append(f'(draw-net-port 342 {py} "{netname}" "L" "{lay}")')

    # =========================================================================
    # ROW 2 - BLOCK 2.1: CẢM BIẾN ÁNH SÁNG LDR 5528 (X: 8 to 125, Y: 95 to 195)
    # Title at Y = 100
    # =========================================================================
    out.append('(draw-txt "Cảm Biến Ánh Sáng LDR 5528" 66.5 100 2.2 0 "MC" "0_BLOCK_TITLE")')

    ldr_grid = [
        ("TL", 32, 168, "LDR_TL"),
        ("TR", 86, 168, "LDR_TR"),
        ("BL", 32, 130, "LDR_BL"),
        ("BR", 86, 130, "LDR_BR")
    ]
    for name, cx, cy, port in ldr_grid:
        out.append(f'(draw-vcc {cx} {cy+13} "3V3" "NET_PWR_3V3")')
        out.append(f'(draw-wire {cx} {cy+13} {cx} {cy+10} "NET_PWR_3V3")')
        out.append(f'(draw-txt "Pin 1" {cx-2} {cy+11} 0.9 0 "MR" "COMP_LABEL")')

        # LDR Box
        out.append(f'(draw-box {cx-3.5} {cy+3.5} {cx+3.5} {cy+10.5} "COMP_BODY")')
        out.append(f'(draw-txt "LDR" {cx} {cy+7} 1.2 0 "MC" "COMP_LABEL")')
        # Light arrows
        out.append(f'(draw-wire {cx-5} {cy+12} {cx-2.5} {cy+9.5} "NET_LDR_ADC")')
        out.append(f'(draw-wire {cx-3.5} {cy+13.5} {cx-1} {cy+11} "NET_LDR_ADC")')

        # Midpoint
        out.append(f'(draw-wire {cx} {cy+3.5} {cx} {cy-3.5} "NET_LDR_ADC")')
        out.append(f'(draw-dot {cx} {cy} "NET_JUNCTION")')
        out.append(f'(draw-txt "Pin 2" {cx-2} {cy+1.5} 0.9 0 "MR" "COMP_LABEL")')

        # 10k Resistor
        out.append(f'(draw-resistor {cx} {cy-7} 7.0 "COMP_BODY")')
        out.append(f'(draw-txt "10k" {cx} {cy-7} 1.1 0 "MC" "COMP_LABEL")')

        # GND
        out.append(f'(draw-wire {cx} {cy-10.5} {cx} {cy-13} "NET_GND")')
        out.append(f'(draw-gnd {cx} {cy-13} "NET_GND")')

        # Output port
        out.append(f'(draw-wire {cx} {cy} {cx+14} {cy} "NET_LDR_ADC")')
        out.append(f'(draw-net-port {cx+14} {cy} "{port}" "R" "NET_LDR_ADC")')
        out.append(f'(draw-txt "{name}" {cx} {cy-19} 1.3 0 "MC" "0_BLOCK_TITLE")')

    # =========================================================================
    # ROW 2 - BLOCK 2.2: BỘ XỬ LÝ TRUNG TÂM ESP32 (X: 125 to 295, Y: 95 to 195)
    # Title at Y = 100
    # =========================================================================
    out.append('(draw-txt "Bộ Xử Lý Trung Tâm" 210 100 2.2 0 "MC" "0_BLOCK_TITLE")')

    # ESP32 Box: X: 172 to 248, Y: 106 to 186
    out.append('(draw-box 172 106 248 186 "COMP_BODY")')
    out.append('(draw-box 195 180 225 185 "COMP_BODY")') # Antenna
    out.append('(draw-txt "U2: ESP32-WROOM-32" 210 174 1.5 0 "MC" "0_TITLE")')
    out.append('(draw-txt "(38 PINS DEVKIT)" 210 169 1.1 0 "MC" "COMP_LABEL")')

    left_esp_pins = [
        (1, "3V3", 163, "NET_PWR_3V3", "3V3"),
        (2, "EN", 159, "COMP_LABEL", "EN"),
        (3, "VP (36)", 155, "NET_LDR_ADC", "LDR_TL"),
        (4, "VN (39)", 151, "NET_LDR_ADC", "LDR_TR"),
        (7, "IO32", 147, "NET_LDR_ADC", "LDR_BL"),
        (8, "IO33", 143, "NET_LDR_ADC", "LDR_BR"),
        (9, "IO25", 139, "NET_MOTOR_SIG", "M1_STEP"),
        (10, "IO26", 135, "NET_MOTOR_SIG", "M2_STEP"),
        (11, "IO27", 131, "NET_SPI", "TFT_BL"),
        (12, "IO14", 127, "NET_MOTOR_SIG", "M1_DIR"),
        (14, "GND", 123, "NET_GND", "GND"),
        (15, "IO13", 119, "NET_DHT", "DHT_DATA"),
        (19, "VIN", 113, "NET_PWR_5V", "+5V")
    ]
    for pin_num, pname, py, lay, port in left_esp_pins:
        out.append(f'(draw-wire 162 {py} 172 {py} "COMP_PIN")')
        out.append(f'(draw-txt "{pname}" 174 {py} 1.1 0 "ML" "COMP_LABEL")')
        out.append(f'(draw-txt "{pin_num}" 168 {py+0.8} 0.9 0 "MC" "COMP_PIN")')
        if pname == "3V3":
            out.append(f'(draw-vcc 162 {py} "3V3" "{lay}")')
        elif pname == "GND":
            out.append(f'(draw-gnd 162 {py} "{lay}")')
        elif pname == "VIN":
            out.append(f'(draw-vcc 162 {py} "+5V" "{lay}")')
        elif pname == "EN":
            pass
        else:
            out.append(f'(draw-net-port 162 {py} "{port}" "L" "{lay}")')

    right_esp_pins = [
        (38, "GND", 163, "NET_GND", "GND"),
        (37, "IO23", 159, "NET_SPI", "MOSI"),
        (36, "IO22", 155, "NET_I2C", "SCL"),
        (33, "IO21", 151, "NET_I2C", "SDA"),
        (31, "IO19", 147, "NET_SPI", "MISO"),
        (30, "IO18", 143, "NET_SPI", "SCK"),
        (29, "IO5", 139, "NET_SPI", "TFT_CS"),
        (28, "IO17", 135, "NET_SPI", "T_CS"),
        (27, "IO16", 131, "NET_SPI", "TFT_RST"),
        (26, "IO4", 127, "NET_MOTOR_SIG", "M_EN"),
        (24, "IO2", 123, "NET_SPI", "TFT_DC"),
        (23, "IO15", 119, "NET_MOTOR_SIG", "M2_DIR")
    ]
    for pin_num, pname, py, lay, port in right_esp_pins:
        out.append(f'(draw-wire 248 {py} 258 {py} "COMP_PIN")')
        out.append(f'(draw-txt "{pname}" 246 {py} 1.1 0 "MR" "COMP_LABEL")')
        out.append(f'(draw-txt "{pin_num}" 252 {py+0.8} 0.9 0 "MC" "COMP_PIN")')
        if pname == "GND":
            out.append(f'(draw-gnd 258 {py} "{lay}")')
        else:
            out.append(f'(draw-net-port 258 {py} "{port}" "R" "{lay}")')

    # =========================================================================
    # ROW 2 - BLOCK 2.3: CẢM BIẾN NHIỆT ẨM DHT11 (X: 295 to 412, Y: 95 to 195)
    # Title at Y = 100
    # =========================================================================
    out.append('(draw-txt "Cảm Biến Nhiệt Ẩm DHT11" 353.5 100 2.2 0 "MC" "0_BLOCK_TITLE")')

    # DHT11 Box: X: 338 to 382, Y: 118 to 178
    out.append('(draw-box 338 118 382 178 "COMP_BODY")')
    out.append('(draw-txt "DHT11" 360 172 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Temp & Humi" 360 165 1.1 0 "MC" "COMP_LABEL")')

    # Pin 1: VCC
    out.append('(draw-wire 326 156 338 156 "NET_PWR_3V3")')
    out.append('(draw-txt "VCC" 341 156 1.2 0 "ML" "COMP_LABEL")')
    out.append('(draw-vcc 326 156 "3V3" "NET_PWR_3V3")')

    # Pin 2: DATA
    out.append('(draw-wire 326 142 338 142 "NET_DHT")')
    out.append('(draw-txt "DATA" 341 142 1.2 0 "ML" "COMP_LABEL")')
    out.append('(draw-net-port 326 142 "DHT_DATA" "L" "NET_DHT")')

    # Pullup resistor 4.7k
    out.append('(draw-dot 332 156 "NET_JUNCTION")')
    out.append('(draw-wire 332 156 332 152 "NET_PWR_3V3")')
    out.append('(draw-resistor 332 149 5.5 "COMP_BODY")')
    out.append('(draw-txt "4.7k" 327 149 1.0 0 "MR" "COMP_LABEL")')
    out.append('(draw-wire 332 146 332 142 "NET_DHT")')
    out.append('(draw-dot 332 142 "NET_JUNCTION")')

    # Pin 4: GND
    out.append('(draw-wire 326 128 338 128 "NET_GND")')
    out.append('(draw-txt "GND" 341 128 1.2 0 "ML" "COMP_LABEL")')
    out.append('(draw-gnd 326 128 "NET_GND")')

    # =========================================================================
    # ROW 3 - BLOCK 3.1: ĐỘNG CƠ 1 (AZIMUTH) (X: 8 to 135, Y: 8 to 95)
    # Title at Y = 13
    # =========================================================================
    out.append('(draw-txt "Động Cơ 1 (Trục Ngang Azimuth)" 71.5 13 2.2 0 "MC" "0_BLOCK_TITLE")')

    # Driver TMC2208 #1 Box: X: 26 to 66, Y: 24 to 88
    out.append('(draw-box 26 24 66 88 "COMP_BODY")')
    out.append('(draw-txt "TMC2208 #1" 46 83 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Azimuth" 46 78 1.1 0 "MC" "COMP_LABEL")')

    tmc1_left = [
        ("VMOT", "+12V", 72, "NET_PWR_12V"),
        ("GND", "GND", 64, "NET_GND"),
        ("VIO", "+5V", 56, "NET_PWR_5V"),
        ("EN", "M_EN", 48, "NET_MOTOR_SIG"),
        ("STEP", "M1_STEP", 40, "NET_MOTOR_SIG"),
        ("DIR", "M1_DIR", 32, "NET_MOTOR_SIG")
    ]
    for pname, port, py, lay in tmc1_left:
        out.append(f'(draw-wire 18 {py} 26 {py} "{lay}")')
        out.append(f'(draw-txt "{pname}" 28 {py} 1.1 0 "ML" "COMP_LABEL")')
        if pname == "VMOT":
            out.append(f'(draw-net-port 18 {py} "+12V" "L" "{lay}")')
        elif pname == "GND":
            out.append(f'(draw-gnd 18 {py} "{lay}")')
        elif pname == "VIO":
            out.append(f'(draw-vcc 18 {py} "+5V" "{lay}")')
        else:
            out.append(f'(draw-net-port 18 {py} "{port}" "L" "{lay}")')

    # Motor M1 Box: X: 94 to 128, Y: 28 to 82
    out.append('(draw-box 94 28 128 82 "COMP_BODY")')
    out.append('(draw-txt "MOTOR M1" 111 76 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "NEMA 17" 111 70 1.1 0 "MC" "COMP_LABEL")')
    out.append('(draw-dot 105 50 "COMP_PIN")')
    out.append('(draw-dot 117 50 "COMP_PIN")')
    out.append('(draw-txt "Coils" 111 38 1.1 0 "MC" "COMP_LABEL")')

    coils = [("1A", 66), ("1B", 56), ("2A", 46), ("2B", 36)]
    for cname, cy in coils:
        out.append(f'(draw-wire 66 {cy} 94 {cy} "NET_MOTOR_COIL")')
        out.append(f'(draw-txt "{cname}" 64 {cy} 1.1 0 "MR" "COMP_LABEL")')
        out.append(f'(draw-txt "{cname}" 96 {cy} 1.1 0 "ML" "COMP_LABEL")')

    # =========================================================================
    # ROW 3 - BLOCK 3.2: ĐỘNG CƠ 2 (ELEVATION) (X: 135 to 260, Y: 8 to 95)
    # Title at Y = 13
    # =========================================================================
    out.append('(draw-txt "Động Cơ 2 (Trục Dọc Elevation)" 197.5 13 2.2 0 "MC" "0_BLOCK_TITLE")')

    # Driver TMC2208 #2 Box: X: 151 to 191, Y: 24 to 88
    out.append('(draw-box 151 24 191 88 "COMP_BODY")')
    out.append('(draw-txt "TMC2208 #2" 171 83 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Elevation" 171 78 1.1 0 "MC" "COMP_LABEL")')

    tmc2_left = [
        ("VMOT", "+12V", 72, "NET_PWR_12V"),
        ("GND", "GND", 64, "NET_GND"),
        ("VIO", "+5V", 56, "NET_PWR_5V"),
        ("EN", "M_EN", 48, "NET_MOTOR_SIG"),
        ("STEP", "M2_STEP", 40, "NET_MOTOR_SIG"),
        ("DIR", "M2_DIR", 32, "NET_MOTOR_SIG")
    ]
    for pname, port, py, lay in tmc2_left:
        out.append(f'(draw-wire 143 {py} 151 {py} "{lay}")')
        out.append(f'(draw-txt "{pname}" 153 {py} 1.1 0 "ML" "COMP_LABEL")')
        if pname == "VMOT":
            out.append(f'(draw-net-port 143 {py} "+12V" "L" "{lay}")')
        elif pname == "GND":
            out.append(f'(draw-gnd 143 {py} "{lay}")')
        elif pname == "VIO":
            out.append(f'(draw-vcc 143 {py} "+5V" "{lay}")')
        else:
            out.append(f'(draw-net-port 143 {py} "{port}" "L" "{lay}")')

    # Motor M2 Box: X: 219 to 253, Y: 28 to 82
    out.append('(draw-box 219 28 253 82 "COMP_BODY")')
    out.append('(draw-txt "MOTOR M2" 236 76 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "NEMA 17" 236 70 1.1 0 "MC" "COMP_LABEL")')
    out.append('(draw-dot 230 50 "COMP_PIN")')
    out.append('(draw-dot 242 50 "COMP_PIN")')
    out.append('(draw-txt "Coils" 236 38 1.1 0 "MC" "COMP_LABEL")')

    for cname, cy in coils:
        out.append(f'(draw-wire 191 {cy} 219 {cy} "NET_MOTOR_COIL")')
        out.append(f'(draw-txt "{cname}" 189 {cy} 1.1 0 "MR" "COMP_LABEL")')
        out.append(f'(draw-txt "{cname}" 221 {cy} 1.1 0 "ML" "COMP_LABEL")')

    # =========================================================================
    # ROW 3 - BLOCK 3.3: KHUNG TÊN BẢN VẼ CHUẨN ĐỒ ÁN (X: 260 to 412, Y: 8 to 95)
    # =========================================================================
    out.append('(draw-txt "Mạch: Đồ Án Solar Tracker Dual-Axis" 336 82 3.0 0 "MC" "0_BLOCK_TITLE")')

    # Title Block Box: X: 266 to 408, Y: 14 to 74
    out.append('(draw-box 266 14 408 74 "0_BORDER")')
    out.append('(draw-wire 266 54 408 54 "0_BORDER")')
    out.append('(draw-wire 266 34 408 34 "0_BORDER")')
    out.append('(draw-wire 344 54 344 74 "0_BORDER")')
    out.append('(draw-wire 344 14 344 34 "0_BORDER")')

    out.append('(draw-txt "DỰ ÁN: SOLAR TRACKER ESP32 & MPPT" 270 63 1.8 0 "ML" "0_TITLE")')
    out.append('(draw-txt "REV: 1.0" 376 63 1.8 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "SƠ ĐỒ NGUYÊN LÝ TOÀN DIỆN CHUẨN ĐỒ ÁN" 337 43 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "ĐƠN VỊ: ĐỒ ÁN TỐT NGHIỆP / NCKH" 270 24 1.5 0 "ML" "COMP_LABEL")')
    out.append('(draw-txt "Sheet: 1/1" 376 24 1.5 0 "MC" "COMP_LABEL")')

    # Final Zoom Extents
    out.append('(command "_ZOOM" "_E")')
    return "\n".join(out)

if __name__ == '__main__':
    content = generate_schematic()
    with open('solar_modular_schematic.lsp', 'w', encoding='utf-8') as f:
        f.write(content)
    print("solar_modular_schematic.lsp created with dedicated 12V Battery block!")
