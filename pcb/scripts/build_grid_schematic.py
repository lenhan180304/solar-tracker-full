# -*- coding: utf-8 -*-
"""
Generator script to build a modular, grid-based AutoCAD schematic for the Solar Tracker System.
Matches the layout style, compartment partition boxes, and title block from the reference image.
Format: Standard Sheet with Compartments (A1..D5 style grid),
Title block at bottom right matching Truong Bach Khoa - DHCT style.
"""

def generate_grid_schematic():
    out = []
    out.append('(setvar "CMDECHO" 0)')
    out.append('(setvar "OSMODE" 0)')
    out.append('(command "_ERASE" "ALL" "")')

    # Utility AutoLISP functions using entmake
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
      (cons 40 1.2)
    )
  )
)

(defun draw-circle (x y r lay / )
  (entmake
    (list
      '(0 . "CIRCLE")
      '(100 . "AcDbEntity")
      '(100 . "AcDbCircle")
      (cons 8 lay)
      (cons 10 (list x y 0.0))
      (cons 40 r)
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
      (cons 40 0.8)
    )
  )
)

;; GND symbol (standard 3 lines)
(defun draw-gnd (x y lay / )
  (draw-wire x y x (- y 4.0) lay)
  (draw-wire (- x 5.0) (- y 4.0) (+ x 5.0) (- y 4.0) lay)
  (draw-wire (- x 3.0) (- y 6.0) (+ x 3.0) (- y 6.0) lay)
  (draw-wire (- x 1.2) (- y 8.0) (+ x 1.2) (- y 8.0) lay)
  (draw-txt "GND" x (- y 12.0) 2.6 0 "MC" lay)
)

;; VCC Arrow/Bar symbol (point up)
(defun draw-pwr-bar (x y label lay / )
  (draw-wire x y x (+ y 5.0) lay)
  (draw-wire (- x 4.0) (+ y 5.0) (+ x 4.0) (+ y 5.0) lay)
  (draw-txt label x (+ y 8.5) 2.6 0 "MC" lay)
)

;; Resistor symbol (IEEE Box)
(defun draw-resistor-box (x y w h val ref lay / )
  (draw-box (- x (/ w 2.0)) (- y (/ h 2.0)) (+ x (/ w 2.0)) (+ y (/ h 2.0)) lay)
  (if (/= ref "") (draw-txt ref x (+ y (/ h 2.0) 3.5) 2.5 0 "MC" "COMP_LABEL"))
  (if (/= val "") (draw-txt val x y 2.3 0 "MC" "COMP_LABEL"))
)

;; Capacitor polarized symbol
(defun draw-cap (x y val ref lay / )
  (draw-wire (- x 4.5) (+ y 2.0) (+ x 4.5) (+ y 2.0) lay)
  (draw-wire (- x 4.5) (- y 2.0) (+ x 4.5) (- y 2.0) lay)
  (draw-txt "+" (+ x 6.0) (+ y 3.5) 2.4 0 "MC" lay)
  (draw-txt ref (+ x 7.0) y 2.3 0 "ML" "COMP_LABEL")
  (draw-txt val (+ x 7.0) (- y 4.0) 2.1 0 "ML" "COMP_LABEL")
)
""")

    # Layer Definitions (matching schematic aesthetic)
    out.append("""
(make-layer "0_BORDER" 1)      ; Red border outer / grid lines
(make-layer "0_GRID_DIV" 7)    ; White / Dark grey inner module boundaries
(make-layer "0_TITLE" 4)       ; Cyan / Blue Title text
(make-layer "COMP_BODY" 7)     ; Component outline
(make-layer "COMP_PIN" 8)      ; Pin lines / Circles
(make-layer "COMP_LABEL" 7)    ; Net and pin text labels
(make-layer "MOD_TITLE" 1)     ; Big Red Module Category Title (e.g., 'Nguon 12V', 'Ha ap 5V')
(make-layer "NET_PWR" 4)       ; Blue / Cyan Power Nets (+12V, +5V, 3V3)
(make-layer "NET_GND" 3)       ; Green GND lines
(make-layer "NET_SIG" 7)       ; Signal wires
(make-layer "NET_MOTOR" 30)    ; Motor lines
(make-layer "NET_SPI" 5)       ; SPI bus
(make-layer "NET_I2C" 6)       ; I2C bus
(make-layer "NET_JUNCTION" 7)  ; Solder nodes
""")

    # Outer Sheet Boundary: (0,0) to (840, 594)
    # Inner Border: (8, 8) to (832, 586)
    out.append('(draw-box 0 0 840 594 "0_BORDER")')
    out.append('(draw-box 8 8 832 586 "0_BORDER")')

    # Grid references on border: 1, 2, 3, 4, 5 (Top/Bottom) and A, B, C, D (Left/Right)
    cols_x = [8 + i * 164.8 for i in range(6)]
    rows_y = [8 + i * 144.5 for i in range(5)]

    # Numbers 1 to 5 at top & bottom
    for i in range(5):
        cx = (cols_x[i] + cols_x[i+1]) / 2.0
        out.append(f'(draw-txt "{i+1}" {cx} 589 4.0 0 "MC" "0_BORDER")')
        out.append(f'(draw-txt "{i+1}" {cx} 4 4.0 0 "MC" "0_BORDER")')
        out.append(f'(draw-wire {cols_x[i+1]} 586 {cols_x[i+1]} 594 "0_BORDER")')
        out.append(f'(draw-wire {cols_x[i+1]} 0 {cols_x[i+1]} 8 "0_BORDER")')

    # Letters A to D at left & right
    labels_row = ["D", "C", "B", "A"] # from bottom to top
    for i in range(4):
        cy = (rows_y[i] + rows_y[i+1]) / 2.0
        out.append(f'(draw-txt "{labels_row[i]}" 4 {cy} 4.0 0 "MC" "0_BORDER")')
        out.append(f'(draw-txt "{labels_row[i]}" 836 {cy} 4.0 0 "MC" "0_BORDER")')
        out.append(f'(draw-wire 0 {rows_y[i+1]} 8 {rows_y[i+1]} "0_BORDER")')
        out.append(f'(draw-wire 832 {rows_y[i+1]} 840 {rows_y[i+1]} "0_BORDER")')

    # =========================================================================
    # Compartment Division Lines (Inner module dividers)
    # Row 1 divider: Y = 445 (Row A)
    out.append('(draw-wire 8 445 832 445 "0_GRID_DIV")')
    # Row 2 divider: Y = 220 (Row B / C divider)
    out.append('(draw-wire 8 220 832 220 "0_GRID_DIV")')

    # Column dividers in Row A (Y: 445 to 586):
    out.append('(draw-wire 170 445 170 586 "0_GRID_DIV")')
    out.append('(draw-wire 475 445 475 586 "0_GRID_DIV")')
    out.append('(draw-wire 645 445 645 586 "0_GRID_DIV")')

    # Column dividers in Row B (Y: 220 to 445):
    out.append('(draw-wire 170 220 170 445 "0_GRID_DIV")')
    out.append('(draw-wire 315 220 315 445 "0_GRID_DIV")')
    out.append('(draw-wire 605 220 605 445 "0_GRID_DIV")')

    # Column divider in Row C & D (Y: 8 to 220):
    out.append('(draw-wire 215 8 215 220 "0_GRID_DIV")')
    out.append('(draw-wire 605 8 605 220 "0_GRID_DIV")')

    # =========================================================================
    # TITLE BLOCK (Khung tên y như ảnh mẫu - Góc dưới bên phải: X: 510 to 832, Y: 8 to 90)
    # =========================================================================
    tb_x1, tb_y1, tb_x2, tb_y2 = 510, 8, 832, 90
    out.append(f'(draw-box {tb_x1} {tb_y1} {tb_x2} {tb_y2} "0_BORDER")')
    out.append(f'(draw-wire {tb_x1} 50 {tb_x2} 50 "0_BORDER")')
    out.append(f'(draw-wire 740 {tb_y1} 740 {tb_y2} "0_BORDER")')
    out.append(f'(draw-wire {tb_x1} 30 740 30 "0_BORDER")')
    out.append(f'(draw-wire 580 50 580 {tb_y2} "0_BORDER")')
    out.append(f'(draw-wire 580 {tb_y1} 580 50 "0_BORDER")')

    # Title texts
    out.append('(draw-txt "TITLE:" 515 78 3.0 0 "ML" "0_BORDER")')
    out.append('(draw-txt "Schematic_Solar_Tracker_IOT" 660 70 4.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "REV:  1.0" 785 70 3.2 0 "MC" "0_BORDER")')

    out.append('(draw-txt "Company:" 585 40 2.8 0 "ML" "0_BORDER")')
    out.append('(draw-txt "Truong Bach Khoa - DHCT" 660 40 3.4 0 "ML" "0_TITLE")')
    out.append('(draw-txt "Sheet:  1/1" 785 40 3.0 0 "MC" "0_BORDER")')

    out.append('(draw-txt "Date: 10/2026" 585 18 2.8 0 "ML" "0_BORDER")')
    out.append('(draw-txt "Drawn By: Antigravity & K49" 660 18 3.0 0 "ML" "0_BORDER")')

    # Logo diamond symbol in title box (X=545, Y=29)
    out.append('(draw-poly (list (list 545 42) (list 558 29) (list 545 16) (list 532 29) (list 545 42)) "0_TITLE")')
    out.append('(draw-dot 545 29 "0_TITLE")')

    # Watermark project title below schematic
    out.append('(draw-txt "DO AN TOT NGHIEP: SOLAR TRACKER DUAL-AXIS IOT" 360 40 6.5 0 "MC" "MOD_TITLE")')

    # =========================================================================
    # ROW A (Top Row):
    # Cell A1: NGUỒN 12V (PIN QUANG ĐIỆN & ẮC QUY) (X: 8 to 170, Y: 445 to 586)
    # =========================================================================
    out.append('(draw-txt "Nguon 12V" 89 458 5.0 0 "MC" "MOD_TITLE")')

    # DC Jack / Battery terminal DC1
    out.append('(draw-txt "DC1" 48 550 3.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-box 32 505 60 540 "COMP_BODY")')
    out.append('(draw-wire 32 530 20 530 "COMP_PIN")')
    out.append('(draw-wire 32 514 20 514 "COMP_PIN")')
    out.append('(draw-wire 60 530 100 530 "NET_PWR")')
    out.append('(draw-txt "1" 64 534 2.2 0 "ML" "COMP_LABEL")')
    out.append('(draw-txt "2" 64 518 2.2 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 60 514 70 514 "NET_GND")')
    out.append('(draw-wire 70 514 70 488 "NET_GND")')
    out.append('(draw-gnd 70 488 "NET_GND")')

    # Capacitor C3 1000uF/25V
    out.append('(draw-wire 100 530 125 530 "NET_PWR")')
    out.append('(draw-dot 100 530 "NET_JUNCTION")')
    out.append('(draw-pwr-bar 125 530 "+12V" "NET_PWR")')

    out.append('(draw-wire 100 530 100 514 "NET_PWR")')
    out.append('(draw-cap 100 508 "1000uF/25V" "C3" "COMP_BODY")')
    out.append('(draw-wire 100 500 100 488 "NET_GND")')
    out.append('(draw-gnd 100 488 "NET_GND")')

    # =========================================================================
    # Cell A2: HẠ ÁP LM2596 (12V -> 5V) (X: 170 to 475, Y: 445 to 586)
    # =========================================================================
    out.append('(draw-txt "Ha ap 5V" 322.5 458 5.0 0 "MC" "MOD_TITLE")')
    out.append('(draw-txt "VR2" 300 565 3.2 0 "MC" "COMP_LABEL")')
    out.append('(draw-box 250 495 350 558 "COMP_BODY")')
    out.append('(draw-txt "LM2596_5V" 300 538 3.2 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "LM2596 Module" 300 505 3.0 0 "MC" "0_TITLE")')

    # Vin Pin 1
    out.append('(draw-wire 210 538 250 538 "NET_PWR")')
    out.append('(draw-txt "1" 244 542 2.4 0 "MR" "COMP_LABEL")')
    out.append('(draw-txt "Vin" 254 538 2.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-txt "+12V" 205 538 2.8 0 "MR" "NET_PWR")')

    # GND Pin 2
    out.append('(draw-wire 210 512 250 512 "NET_GND")')
    out.append('(draw-txt "2" 244 516 2.4 0 "MR" "COMP_LABEL")')
    out.append('(draw-txt "GND" 254 512 2.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-txt "GND_P" 205 512 2.6 0 "MR" "NET_GND")')

    # Vout Pin 4 (+5V)
    out.append('(draw-wire 350 538 385 538 "NET_PWR")')
    out.append('(draw-txt "4" 356 542 2.4 0 "ML" "COMP_LABEL")')
    out.append('(draw-txt "Vout" 346 538 2.6 0 "MR" "COMP_LABEL")')
    out.append('(draw-dot 385 538 "NET_JUNCTION")')
    out.append('(draw-pwr-bar 385 538 "+5V" "NET_PWR")')

    # GND Pin 3
    out.append('(draw-wire 350 512 385 512 "NET_GND")')
    out.append('(draw-txt "3" 356 516 2.4 0 "ML" "COMP_LABEL")')
    out.append('(draw-txt "GND" 346 512 2.6 0 "MR" "COMP_LABEL")')
    out.append('(draw-wire 385 512 385 488 "NET_GND")')
    out.append('(draw-gnd 385 488 "NET_GND")')

    # Filter Cap C2 & LED4 Power Indicator
    out.append('(draw-wire 385 538 412 538 "NET_PWR")')
    out.append('(draw-dot 412 538 "NET_JUNCTION")')
    out.append('(draw-wire 412 538 412 524 "NET_PWR")')
    out.append('(draw-cap 412 516 "100uF/16V" "C2" "COMP_BODY")')
    out.append('(draw-wire 412 508 412 495 "NET_GND")')
    out.append('(draw-wire 385 495 412 495 "NET_GND")')
    out.append('(draw-dot 385 495 "NET_JUNCTION")')

    # Resistor R10 330 ohm + LED4
    out.append('(draw-wire 412 538 424 538 "NET_PWR")')
    out.append('(draw-resistor-box 436 538 16 6 "330ohm" "R10" "COMP_BODY")')
    out.append('(draw-wire 444 538 456 538 "NET_PWR")')
    # LED4
    out.append('(draw-poly (list (list 456 543) (list 466 538) (list 456 533) (list 456 543)) "COMP_BODY")')
    out.append('(draw-wire 466 543 466 533 "COMP_BODY")')
    out.append('(draw-wire 466 538 472 538 "NET_GND")')
    out.append('(draw-wire 472 538 472 495 "NET_GND")')
    out.append('(draw-wire 412 495 472 495 "NET_GND")')
    out.append('(draw-dot 412 495 "NET_JUNCTION")')
    out.append('(draw-txt "LED4" 461 547 2.4 0 "MC" "COMP_LABEL")')

    # =========================================================================
    # Cell A3: MÀN HÌNH TFT 2.8" SPI & CẢM BIẾN DÒNG INA219 (X: 475 to 645, Y: 445 to 586)
    # =========================================================================
    out.append('(draw-txt "Hien thi LCD / TFT" 560 458 5.0 0 "MC" "MOD_TITLE")')
    out.append('(draw-txt "P2" 560 565 3.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "TFT 2.8\\" SPI & INA219" 560 555 2.6 0 "MC" "0_TITLE")')
    out.append('(draw-box 520 480 565 548 "COMP_BODY")')
    tft_preview_pins = [("1", "VCC", "+5V"), ("2", "GND", "GND"), ("3", "SDA/MOSI", "IO23"), ("4", "SCL/SCK", "IO18"), ("5", "CS", "IO5")]
    for i, (pnum, pname, netn) in enumerate(tft_preview_pins):
        py = 540 - i * 14
        out.append(f'(draw-txt "{pnum}" 525 {py} 2.3 0 "ML" "COMP_LABEL")')
        out.append(f'(draw-wire 565 {py} 595 {py} "NET_SIG")')
        out.append(f'(draw-pin 595 {py} "COMP_PIN")')
        out.append(f'(draw-txt "{pname}" 561 {py} 2.1 0 "MR" "COMP_LABEL")')
        out.append(f'(draw-txt "{netn}" 599 {py} 2.4 0 "ML" "NET_PWR")')

    # =========================================================================
    # Cell A4: HIỂN THỊ ĐÈN BÁO TRẠNG THÁI (LED ĐƠN) (X: 645 to 832, Y: 445 to 586)
    # =========================================================================
    out.append('(draw-txt "Hien thi Led don" 738 458 5.0 0 "MC" "MOD_TITLE")')
    led_configs = [("IO27", "R7", "LED1", 685), ("IO26", "R8", "LED2", 740), ("IO25", "R9", "LED3", 795)]
    for sig, rname, lname, lx in led_configs:
        out.append(f'(draw-pwr-bar {lx} 548 "{sig}" "NET_PWR")')
        out.append(f'(draw-resistor-box {lx} 528 8 16 "150ohm" "{rname}" "COMP_BODY")')
        out.append(f'(draw-wire {lx} 548 {lx} 536 "NET_PWR")')
        out.append(f'(draw-wire {lx} 520 {lx} 508 "NET_PWR")')
        # LED triangle
        out.append(f'(draw-poly (list (list {lx-5} 508) (list {lx+5} 508) (list {lx} 496) (list {lx-5} 508)) "COMP_BODY")')
        out.append(f'(draw-wire {lx-5} 496 {lx+5} 496 "COMP_BODY")')
        out.append(f'(draw-txt "{lname}" {lx+8} 502 2.5 0 "ML" "COMP_LABEL")')
        out.append(f'(draw-wire {lx} 496 {lx} 485 "NET_GND")')

    # Common GND line for LEDs
    out.append('(draw-wire 685 485 795 485 "NET_GND")')
    out.append('(draw-dot 685 485 "NET_JUNCTION")')
    out.append('(draw-dot 740 485 "NET_JUNCTION")')
    out.append('(draw-dot 795 485 "NET_JUNCTION")')
    out.append('(draw-gnd 740 485 "NET_GND")')

    # =========================================================================
    # ROW B (Middle Row):
    # Cell B1: CẢM BIẾN NHIỆT ẨM DHT11 & KHÍ (X: 8 to 170, Y: 220 to 445)
    # =========================================================================
    out.append('(draw-txt "Cam bien DHT11" 89 235 5.0 0 "MC" "MOD_TITLE")')
    out.append('(draw-txt "S1" 89 422 3.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "DHT11 Module" 89 412 2.8 0 "MC" "0_TITLE")')
    out.append('(draw-box 55 330 105 400 "COMP_BODY")')
    dht_display = [("1", "VCC", "3V3"), ("2", "DATA", "IO13"), ("3", "NC", ""), ("4", "GND", "GND")]
    for i, (pn, pnam, nlbl) in enumerate(dht_display):
        py = 390 - i * 16
        out.append(f'(draw-txt "{pn}" 60 {py} 2.3 0 "ML" "COMP_LABEL")')
        out.append(f'(draw-txt "{pnam}" 100 {py} 2.2 0 "MR" "COMP_LABEL")')
        out.append(f'(draw-wire 105 {py} 135 {py} "NET_SIG")')
        out.append(f'(draw-pin 135 {py} "COMP_PIN")')
        if nlbl != "":
            out.append(f'(draw-txt "{nlbl}" 138 {py} 2.5 0 "ML" "NET_PWR")')

    # =========================================================================
    # Cell B2: CẢM BIẾN QUANG ÁNH SÁNG LDR 5528 (X: 170 to 315, Y: 220 to 445)
    # =========================================================================
    out.append('(draw-txt "Cam bien anh sang" 242.5 235 5.0 0 "MC" "MOD_TITLE")')
    out.append('(draw-txt "S2 - 4x LDR" 242.5 422 3.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Cau phan ap 10k" 242.5 412 2.6 0 "MC" "0_TITLE")')
    out.append('(draw-box 205 330 260 400 "COMP_BODY")')
    ldr_display = [("1", "TL", "GPIO36"), ("2", "TR", "GPIO39"), ("3", "BL", "GPIO32"), ("4", "BR", "GPIO33")]
    for i, (pn, pnam, nlbl) in enumerate(ldr_display):
        py = 390 - i * 16
        out.append(f'(draw-txt "{pn}" 210 {py} 2.3 0 "ML" "COMP_LABEL")')
        out.append(f'(draw-txt "{pnam}" 255 {py} 2.2 0 "MR" "COMP_LABEL")')
        out.append(f'(draw-wire 260 {py} 290 {py} "NET_SIG")')
        out.append(f'(draw-pin 290 {py} "COMP_PIN")')
        out.append(f'(draw-txt "{nlbl}" 293 {py} 2.5 0 "ML" "NET_PWR")')

    # =========================================================================
    # Cell B3 & C3: BỘ XỬ LÝ TRUNG TÂM ESP32-WROOM-32 (X: 315 to 605, Y: 220 to 445)
    # =========================================================================
    out.append('(draw-txt "Bo xu ly trung tam" 460 235 5.2 0 "MC" "MOD_TITLE")')
    out.append('(draw-txt "U2" 460 434 3.2 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "DEVKIT V1_ESP32-WROOM-32" 460 424 3.0 0 "MC" "0_TITLE")')

    # MCU Body Box: X: 390 to 530, Y: 255 to 415 (Height 160)
    mcu_x1, mcu_y1, mcu_x2, mcu_y2 = 390, 255, 530, 415
    out.append(f'(draw-box {mcu_x1} {mcu_y1} {mcu_x2} {mcu_y2} "COMP_BODY")')

    # 19 Pins on Left, 19 Pins on Right
    mcu_left = [
        ("3V3", "1", "3V3"),
        ("EN", "2", ""),
        ("SENSOR_VP", "3", "GPIO36"),
        ("SENSOR_VN", "4", "GPIO39"),
        ("IO34", "5", ""),
        ("IO35", "6", ""),
        ("IO32", "7", "GPIO32"),
        ("IO33", "8", "GPIO33"),
        ("IO25", "9", "IO25"),
        ("IO26", "10", "IO26"),
        ("IO27", "11", "IO27"),
        ("IO14", "12", "DIR1"),
        ("IO12", "13", ""),
        ("GND", "14", "GND"),
        ("IO13", "15", "IO13"),
        ("IO9", "16", ""),
        ("IO10", "17", ""),
        ("IO11", "18", ""),
        ("EXT_5V", "19", "+5V")
    ]

    mcu_right = [
        ("GND3", "38", "GND"),
        ("IO23", "37", "MOSI"),
        ("IO22", "36", "SCL"),
        ("TXD0", "35", ""),
        ("RXD0", "34", ""),
        ("IO21", "33", "SDA"),
        ("GND2", "32", "GND"),
        ("IO19", "31", "MISO"),
        ("IO18", "30", "SCK"),
        ("IO5", "29", "TFT_CS"),
        ("IO17", "28", "T_CS"),
        ("IO16", "27", "TFT_RST"),
        ("IO4", "26", "M_EN"),
        ("IO0", "25", ""),
        ("IO2", "24", "TFT_DC"),
        ("IO15", "23", "DIR2"),
        ("IO8", "22", ""),
        ("IO7", "21", ""),
        ("IO6", "20", "")
    ]

    pin_step = (mcu_y2 - mcu_y1 - 10) / 18.0

    for idx, (pname, pnum, netlabel) in enumerate(mcu_left):
        py = (mcu_y2 - 5) - idx * pin_step
        out.append(f'(draw-txt "{pname}" {mcu_x1 + 3} {py} 2.1 0 "ML" "COMP_LABEL")')
        out.append(f'(draw-txt "{pnum}" {mcu_x1 - 3} {py} 1.8 0 "MR" "COMP_PIN")')
        out.append(f'(draw-wire {mcu_x1} {py} {mcu_x1 - 8} {py} "COMP_PIN")')
        out.append(f'(draw-pin {mcu_x1 - 8} {py} "COMP_PIN")')
        if netlabel != "":
            out.append(f'(draw-txt "{netlabel}" {mcu_x1 - 11} {py} 2.2 0 "MR" "NET_PWR")')

    for idx, (pname, pnum, netlabel) in enumerate(mcu_right):
        py = (mcu_y2 - 5) - idx * pin_step
        out.append(f'(draw-txt "{pname}" {mcu_x2 - 3} {py} 2.1 0 "MR" "COMP_LABEL")')
        out.append(f'(draw-txt "{pnum}" {mcu_x2 + 3} {py} 1.8 0 "ML" "COMP_PIN")')
        out.append(f'(draw-wire {mcu_x2} {py} {mcu_x2 + 8} {py} "COMP_PIN")')
        out.append(f'(draw-pin {mcu_x2 + 8} {py} "COMP_PIN")')
        if netlabel != "":
            out.append(f'(draw-txt "{netlabel}" {mcu_x2 + 11} {py} 2.2 0 "ML" "NET_PWR")')

    # =========================================================================
    # Cell B4: NÚT NHẤN ĐIỀU KHIỂN & CẤU HÌNH (X: 605 to 832, Y: 220 to 445)
    # =========================================================================
    out.append('(draw-txt "Nut nhan" 718 235 5.0 0 "MC" "MOD_TITLE")')

    sw_configs = [("IO17", "R12", "SW_Home / Set", 665), ("IO16", "R11", "SW_Calib / Zero", 765)]
    for sig, rname, swname, sx in sw_configs:
        out.append(f'(draw-pwr-bar {sx} 415 "3V3" "NET_PWR")')
        out.append(f'(draw-resistor-box {sx} 390 8 16 "10k" "{rname}" "COMP_BODY")')
        out.append(f'(draw-wire {sx} 415 {sx} 398 "NET_PWR")')
        out.append(f'(draw-wire {sx} 382 {sx} 360 "NET_PWR")')
        out.append(f'(draw-dot {sx} 360 "NET_JUNCTION")')
        out.append(f'(draw-wire {sx} 360 {sx-18} 360 "NET_SIG")')
        out.append(f'(draw-txt "{sig}" {sx-21} 360 2.4 0 "MR" "NET_PWR")')

        # Switch symbol
        out.append(f'(draw-txt "1" {sx-5} 364 2.0 0 "MR" "COMP_LABEL")')
        out.append(f'(draw-pin {sx} 360 "COMP_PIN")')
        out.append(f'(draw-wire {sx} 360 {sx+5} 340 "COMP_BODY")') # tilted lever
        out.append(f'(draw-pin {sx} 335 "COMP_PIN")')
        out.append(f'(draw-txt "2" {sx-5} 335 2.0 0 "MR" "COMP_LABEL")')
        out.append(f'(draw-txt "{swname}" {sx+10} 348 2.6 0 "ML" "0_TITLE")')

        out.append(f'(draw-wire {sx} 335 {sx} 320 "NET_GND")')
        out.append(f'(draw-gnd {sx} 320 "NET_GND")')

    # =========================================================================
    # ROW C (Bottom Row):
    # Cell C1: CÒI BUZZER BÁO ĐỘNG (X: 8 to 215, Y: 8 to 220)
    # =========================================================================
    out.append('(draw-txt "Coi bao dong" 111 25 4.8 0 "MC" "MOD_TITLE")')
    bx, by = 100, 140
    out.append(f'(draw-pwr-bar {bx} {by+40} "+5V" "NET_PWR")')
    out.append(f'(draw-wire {bx} {by+40} {bx} {by+18} "NET_PWR")')
    out.append(f'(draw-dot {bx} {by+18} "NET_JUNCTION")')

    # Buzzer symbol
    out.append(f'(draw-box {bx+10} {by+8} {bx+38} {by+28} "COMP_BODY")')
    out.append(f'(draw-poly (list (list {bx+38} {by+28}) (list {bx+55} {by+38}) (list {bx+55} {-2+by}) (list {bx+38} {by+8})) "COMP_BODY")')
    out.append(f'(draw-txt "BUZZER 5V" {bx+35} {by-8} 2.4 0 "MC" "COMP_LABEL")')
    out.append(f'(draw-wire {bx} {by+18} {bx+10} {by+18} "NET_PWR")')
    out.append(f'(draw-wire {bx+10} {by+10} {bx} {by+10} "NET_SIG")')

    # Flyback Diode D2 across buzzer
    out.append(f'(draw-wire {bx} {by+18} {bx-16} {by+18} "NET_PWR")')
    out.append(f'(draw-wire {bx} {by+10} {bx-16} {by+10} "NET_SIG")')
    out.append(f'(draw-poly (list (list {bx-20} {by+10}) (list {bx-12} {by+10}) (list {bx-16} {by+18}) (list {bx-20} {by+10})) "COMP_BODY")')
    out.append(f'(draw-wire {bx-20} {by+18} {bx-12} {by+18} "COMP_BODY")')
    out.append(f'(draw-txt "D2 1N4007" {bx-23} {by+14} 2.0 0 "MR" "COMP_LABEL")')

    # NPN Transistor Q2
    out.append(f'(draw-wire {bx} {by+10} {bx} {by-6} "NET_SIG")')
    out.append(f'(draw-circle {bx} {by-18} 12 "COMP_BODY")')
    out.append(f'(draw-wire {bx} {by-6} {bx} {by-14} "COMP_BODY")')
    out.append(f'(draw-wire {bx} {by-22} {bx} {by-30} "NET_GND")')
    out.append(f'(draw-gnd {bx} {by-30} "NET_GND")')
    out.append(f'(draw-txt "Q2 2N2222" {bx+15} {by-18} 2.4 0 "ML" "COMP_LABEL")')

    # Base resistor R6
    out.append(f'(draw-wire {bx} {by-18} {bx-14} {by-18} "NET_SIG")')
    out.append(f'(draw-resistor-box {bx-26} {by-18} 16 6 "1k" "R6" "COMP_BODY")')
    out.append(f'(draw-wire {bx-34} {by-18} {bx-50} {by-18} "NET_SIG")')
    out.append(f'(draw-pwr-bar {bx-50} {by-18} "IO18" "NET_PWR")')

    # =========================================================================
    # Cell C2: DRIVER ĐỘNG CƠ TMC2208 & STEPPER MOTORS (X: 215 to 605, Y: 8 to 220)
    # Trục Ngang Azimuth & Trục Dọc Elevation
    # =========================================================================
    out.append('(draw-txt "Dong co buoc TMC2208 (Dual-Axis)" 410 25 5.0 0 "MC" "MOD_TITLE")')

    # Driver #1 (Azimuth)
    out.append('(draw-txt "DRIVER TMC2208 #1 (Azimuth)" 295 198 3.0 0 "MC" "0_TITLE")')
    out.append('(draw-box 240 75 350 190 "COMP_BODY")')
    d1_pins = [
        ("VMOT (12V)", 175), ("GND (Pwr)", 155), ("VIO (5V)", 135),
        ("STEP (IO25)", 115), ("DIR (IO14)", 95)
    ]
    for p, y in d1_pins:
        out.append(f'(draw-txt "{p}" 244 {y} 2.1 0 "ML" "COMP_LABEL")')
        out.append(f'(draw-wire 228 {y} 240 {y} "NET_SIG")')
        out.append(f'(draw-pin 228 {y} "COMP_PIN")')

    out.append('(draw-wire 350 165 375 165 "NET_MOTOR")')
    out.append('(draw-wire 350 145 375 145 "NET_MOTOR")')
    out.append('(draw-wire 350 125 375 125 "NET_MOTOR")')
    out.append('(draw-wire 350 105 375 105 "NET_MOTOR")')
    out.append('(draw-txt "1A 1B 2A 2B" 354 180 2.2 0 "ML" "NET_MOTOR")')
    out.append('(draw-txt "-> Motor Azimuth" 378 135 2.4 0 "ML" "NET_MOTOR")')

    # Driver #2 (Elevation)
    out.append('(draw-txt "DRIVER TMC2208 #2 (Elevation)" 505 198 3.0 0 "MC" "0_TITLE")')
    out.append('(draw-box 450 75 560 190 "COMP_BODY")')
    d2_pins = [
        ("VMOT (12V)", 175), ("GND (Pwr)", 155), ("VIO (5V)", 135),
        ("STEP (IO26)", 115), ("DIR (IO15)", 95)
    ]
    for p, y in d2_pins:
        out.append(f'(draw-txt "{p}" 454 {y} 2.1 0 "ML" "COMP_LABEL")')
        out.append(f'(draw-wire 438 {y} 450 {y} "NET_SIG")')
        out.append(f'(draw-pin 438 {y} "COMP_PIN")')

    out.append('(draw-wire 560 165 585 165 "NET_MOTOR")')
    out.append('(draw-wire 560 145 585 145 "NET_MOTOR")')
    out.append('(draw-wire 560 125 585 125 "NET_MOTOR")')
    out.append('(draw-wire 560 105 585 105 "NET_MOTOR")')
    out.append('(draw-txt "1A 1B 2A 2B" 564 180 2.2 0 "ML" "NET_MOTOR")')
    out.append('(draw-txt "-> Motor Elevation" 588 135 2.4 0 "ML" "NET_MOTOR")')

    # Zoom extents to fit window
    out.append('(command "_ZOOM" "_E")')
    return "\n".join(out)

if __name__ == '__main__':
    content = generate_grid_schematic()
    with open('solar_grid_schematic.lsp', 'w', encoding='utf-8') as f:
        f.write(content)
    print("solar_grid_schematic.lsp successfully generated!")
