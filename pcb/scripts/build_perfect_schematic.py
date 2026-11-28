# -*- coding: utf-8 -*-
"""
Python script to build the complete, clean, professional AutoCAD schematic.
Fully connects all VCC and GND lines into continuous buses,
draws the exact LDR voltage divider schematic (3.3V -> Pin 1 LDR -> Pin 2 LDR / GPIO -> 10k -> GND),
and keeps all wires strictly inside the drawing boundary without touching legend/title blocks.
"""

def generate_perfect_schematic():
    out = []
    out.append('(setvar "CMDECHO" 0)')
    out.append('(setvar "OSMODE" 0)')
    out.append('(command "_ERASE" "ALL" "")')

    # Utility functions using entmake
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

(defun draw-pin (x y lay / )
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

(defun draw-resistor (x y / )
  (draw-box (- x 3.0) (- y 4.0) (+ x 3.0) (+ y 4.0) "COMP_BODY")
  (draw-txt "10k" x y 1.6 0 "MC" "COMP_LABEL")
)

(defun draw-ldr-symbol (x y / )
  (draw-box (- x 4.0) (- y 4.0) (+ x 4.0) (+ y 4.0) "COMP_BODY")
  (draw-txt "LDR" x y 1.6 0 "MC" "COMP_LABEL")
  ;; 2 small arrows indicating light
  (draw-wire (- x 6.0) (+ y 6.0) (- x 3.0) (+ y 3.0) "NET_LDR_ADC")
  (draw-wire (- x 4.0) (+ y 8.0) (- x 1.0) (+ y 5.0) "NET_LDR_ADC")
)
""")

    # 1. Setup Layers
    out.append("""
(make-layer "0_BORDER" 7)
(make-layer "0_TITLE" 2)
(make-layer "COMP_BODY" 7)
(make-layer "COMP_PIN" 8)
(make-layer "COMP_LABEL" 7)
(make-layer "NET_PWR_12V" 40)   ; Brown/Orange 12V-18V
(make-layer "NET_PWR_5V" 2)     ; Yellow 5V Main Power
(make-layer "NET_PWR_3V3" 1)    ; Red 3.3V Logic Power
(make-layer "NET_GND" 3)        ; Green Common GND
(make-layer "NET_LDR_ADC" 4)    ; Cyan LDR Sensor Signals
(make-layer "NET_MOTOR_SIG" 30) ; Orange Step/Dir/Enable
(make-layer "NET_MOTOR_COIL" 21); Gold/Coil Phase Wires 1A 1B 2A 2B
(make-layer "NET_I2C" 6)        ; Magenta I2C Bus
(make-layer "NET_SPI" 5)        ; Blue SPI Bus
(make-layer "NET_DHT" 210)      ; Purple DHT Data
(make-layer "NET_JUNCTION" 7)   ; White Junction Dots
""")

    # 2. Sheet Boundary: (0, 0) to (820, 560)
    out.append('(draw-box 0 0 820 560 "0_BORDER")')
    out.append('(draw-box 6 6 814 554 "0_BORDER")')

    # Title Block (Bottom-Right: 560 to 808, Y: 12 to 62)
    out.append('(draw-box 560 12 808 62 "0_BORDER")')
    out.append('(draw-wire 560 45 808 45 "0_BORDER")')
    out.append('(draw-wire 560 28 808 28 "0_BORDER")')
    out.append('(draw-wire 690 12 690 45 "0_BORDER")')
    out.append('(draw-txt "HE THONG SOLAR TRACKER ESP32 DUAL-AXIS + MPPT" 684 52 3.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "SO DO NGUYEN LY HE THONG DAU NOI CHUAN" 684 35 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "MCU: ESP32-WROOM-32 (38 PINS)" 625 18 1.9 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "PIN MONO 20W | MPPT BUCK | TMC2208" 749 18 1.8 0 "MC" "COMP_LABEL")')

    # Legend Block (Bottom-Left: 12 to 340, Y: 12 to 70) - cleanly separated from wires!
    out.append('(draw-box 12 12 340 70 "0_BORDER")')
    out.append('(draw-txt "CHU THICH LAYER & MAU SAC DAU NOI:" 18 61 2.0 0 "ML" "0_TITLE")')
    out.append('(draw-wire 18 51 38 51 "NET_PWR_12V")')
    out.append('(draw-txt "NET_PWR_12V (Nau)  : Nguon 12V-18V Pin & Binh" 42 51 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 180 51 200 51 "NET_PWR_5V")')
    out.append('(draw-txt "NET_PWR_5V  (Vang) : Nguon 5V LM2596 -> VIN" 204 51 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 18 39 38 39 "NET_PWR_3V3")')
    out.append('(draw-txt "NET_PWR_3V3 (Do)   : Nguon 3.3V tu ESP32" 42 39 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 180 39 200 39 "NET_GND")')
    out.append('(draw-txt "NET_GND     (Xanh La) : Mass chung GND" 204 39 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 18 27 38 27 "NET_LDR_ADC")')
    out.append('(draw-txt "NET_LDR_ADC (Cyan) : 4 Kenh ADC LDR 5528" 42 27 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 180 27 200 27 "NET_I2C")')
    out.append('(draw-txt "NET_I2C     (Magenta) : Bus I2C INA219" 204 27 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 18 16 38 16 "NET_SPI")')
    out.append('(draw-txt "NET_SPI     (Xanh) : Bus SPI TFT & Touch" 42 16 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 180 16 200 16 "NET_MOTOR_COIL")')
    out.append('(draw-txt "NET_COIL    (Vang Cam) : Cuon day 1A 1B 2A 2B" 204 16 1.6 0 "ML" "COMP_LABEL")')

    # =========================================================================
    # 3. POWER GENERATION & STORAGE (TOP ROW: Y: 430 to 545)
    # =========================================================================

    # MODULE 1: SOLAR PANEL 20W MONOCRYSTALLINE
    out.append('(draw-box 15 435 90 545 "COMP_BODY")')
    out.append('(draw-txt "TAM PIN MAT TROI (PV)" 52.5 536 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Cell: Monocrystalline" 52.5 528 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Pmax: 20W | Voc: 21.6V" 52.5 520 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Vmp: 18.0V - 18.8V" 52.5 512 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Imp: 1.11A" 52.5 504 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-box 22 445 83 495 "COMP_PIN")')
    out.append('(draw-wire 42 445 42 495 "COMP_PIN")')
    out.append('(draw-wire 63 445 63 495 "COMP_PIN")')
    out.append('(draw-wire 22 470 83 470 "COMP_PIN")')
    out.append('(draw-pin 90 480 "COMP_PIN")')
    out.append('(draw-txt "PV+ (+18V)" 87 483 1.5 0 "MR" "NET_PWR_12V")')
    out.append('(draw-pin 90 455 "COMP_PIN")')
    out.append('(draw-txt "PV- (GND)" 87 458 1.5 0 "MR" "NET_GND")')

    # MODULE 2: INA219 #1 (PV MONITORING - 0x40)
    out.append('(draw-box 125 440 195 545 "COMP_BODY")')
    out.append('(draw-txt "INA219 #1 (PV)" 160 536 2.0 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Addr: 0x40" 160 527 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Shunt 0.1 Ohm" 160 519 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 125 480 "COMP_PIN")')
    out.append('(draw-txt "VIN+" 128 480 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 195 480 "COMP_PIN")')
    out.append('(draw-txt "VIN-" 192 480 1.6 0 "MR" "COMP_LABEL")')
    ina1_logic = [("VCC", 135), ("GND", 152), ("SCL", 168), ("SDA", 185)]
    for p, x in ina1_logic:
        out.append(f'(draw-wire {x} 435 {x} 440 "COMP_PIN")')
        out.append(f'(draw-pin {x} 435 "COMP_PIN")')
        out.append(f'(draw-txt "{p}" {x} 442 1.4 90 "ML" "COMP_LABEL")')

    # Wire PV+ to INA1 VIN+
    out.append('(draw-wire 90 480 125 480 "NET_PWR_12V")')

    # MODULE 3: MPPT BUCK CHARGER CONVERTER
    out.append('(draw-box 230 435 320 545 "COMP_BODY")')
    out.append('(draw-txt "MACH SAC MPPT BUCK" 275 536 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Buck Solar Controller" 275 527 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Vin: 6V - 36V DC" 275 518 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Vout: 12V - 14.4V (Bat)" 275 509 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Iout Max: 5A | LED Status" 275 500 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 230 480 "COMP_PIN")')
    out.append('(draw-txt "IN+" 233 480 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 230 455 "COMP_PIN")')
    out.append('(draw-txt "IN-" 233 455 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 320 480 "COMP_PIN")')
    out.append('(draw-txt "OUT+" 317 480 1.6 0 "MR" "COMP_LABEL")')
    out.append('(draw-pin 320 455 "COMP_PIN")')
    out.append('(draw-txt "OUT-" 317 455 1.6 0 "MR" "COMP_LABEL")')

    out.append('(draw-wire 195 480 230 480 "NET_PWR_12V")')
    out.append('(draw-wire 90 455 230 455 "NET_GND")')

    # MODULE 4: INA219 #2 (BATTERY MONITORING - 0x41)
    out.append('(draw-box 355 440 425 545 "COMP_BODY")')
    out.append('(draw-txt "INA219 #2 (AC QUY)" 390 536 2.0 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Addr: 0x41 (A0->VCC)" 390 527 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Shunt 0.1 Ohm" 390 519 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 355 480 "COMP_PIN")')
    out.append('(draw-txt "VIN+" 358 480 1.6 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 425 480 "COMP_PIN")')
    out.append('(draw-txt "VIN-" 422 480 1.6 0 "MR" "COMP_LABEL")')
    ina2_logic = [("VCC", 365), ("GND", 382), ("SCL", 398), ("SDA", 415)]
    for p, x in ina2_logic:
        out.append(f'(draw-wire {x} 435 {x} 440 "COMP_PIN")')
        out.append(f'(draw-pin {x} 435 "COMP_PIN")')
        out.append(f'(draw-txt "{p}" {x} 442 1.4 90 "ML" "COMP_LABEL")')

    out.append('(draw-wire 320 480 355 480 "NET_PWR_12V")')

    # MODULE 5: 12V BATTERY (ẮC QUY 12V)
    out.append('(draw-box 460 445 535 530 "COMP_BODY")')
    out.append('(draw-txt "BINH AC QUY 12V" 497.5 520 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "12V Lead-Acid / LiFePO4" 497.5 511 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Buffer & Luu tru dien" 497.5 503 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 460 480 "COMP_PIN")')
    out.append('(draw-txt "BAT+" 463 480 1.6 0 "ML" "NET_PWR_12V")')
    out.append('(draw-pin 460 455 "COMP_PIN")')
    out.append('(draw-txt "BAT-" 463 455 1.6 0 "ML" "NET_GND")')

    out.append('(draw-wire 425 480 460 480 "NET_PWR_12V")')
    out.append('(draw-dot 445 480 "NET_JUNCTION")')

    out.append('(draw-wire 320 455 460 455 "NET_GND")')
    out.append('(draw-dot 445 455 "NET_JUNCTION")')

    # =========================================================================
    # 4. LM2596 BUCK CONVERTER (12V -> 5V)
    # =========================================================================
    out.append('(draw-box 15 330 90 410 "COMP_BODY")')
    out.append('(draw-txt "HA AP LM2596" 52.5 401 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Buck 12V -> 5V DC" 52.5 392 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Nguon chinh he thong" 52.5 384 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 15 375 "COMP_PIN")')
    out.append('(draw-txt "IN+ (12V)" 18 375 1.5 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 15 350 "COMP_PIN")')
    out.append('(draw-txt "IN- (GND)" 18 350 1.5 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 90 375 98 375 "NET_PWR_5V")')
    out.append('(draw-pin 98 375 "COMP_PIN")')
    out.append('(draw-txt "OUT+ (+5V)" 87 375 1.5 0 "MR" "NET_PWR_5V")')
    out.append('(draw-wire 90 350 98 350 "NET_GND")')
    out.append('(draw-pin 98 350 "COMP_PIN")')
    out.append('(draw-txt "OUT- (GND)" 87 350 1.5 0 "MR" "NET_GND")')

    out.append('(draw-poly (list (list 445 480) (list 445 422) (list 10 422) (list 10 375) (list 15 375)) "NET_PWR_12V")')
    out.append('(draw-poly (list (list 445 455) (list 445 417) (list 6 417) (list 6 350) (list 15 350)) "NET_GND")')

    out.append('(draw-wire 445 480 550 480 "NET_PWR_12V")')
    out.append('(draw-txt "12V VMOT MOTOR POWER BUS" 465 485 1.7 0 "ML" "NET_PWR_12V")')

    # =========================================================================
    # 5. SENSORS SECTION (BOTTOM-LEFT)
    # =========================================================================
    # 4x LDR 5528
    out.append('(draw-box 15 145 110 315 "COMP_BODY")')
    out.append('(draw-txt "CAM BIEN QUANG LDR 5528" 62.5 307 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Mach Cau Phan Ap Chuan (3.3V -> LDR -> ADC -> 10k -> GND)" 62.5 298 1.3 0 "MC" "COMP_LABEL")')

    ldr_quad = [
        ("TL (Top-Left)", 275, "GPIO36"),
        ("TR (Top-Right)", 235, "GPIO39"),
        ("BL (Bottom-Left)", 195, "GPIO32"),
        ("BR (Bottom-Right)", 155, "GPIO33")
    ]

    out.append('(draw-wire 25 148 25 290 "NET_PWR_3V3")')
    out.append('(draw-pin 25 290 "COMP_PIN")')
    out.append('(draw-txt "+3.3V" 25 293 1.4 0 "MC" "NET_PWR_3V3")')

    out.append('(draw-wire 45 148 45 290 "NET_GND")')
    out.append('(draw-pin 45 290 "COMP_PIN")')
    out.append('(draw-txt "GND" 45 293 1.4 0 "MC" "NET_GND")')

    for label, y, gpio in ldr_quad:
        out.append(f'(draw-ldr-symbol 60 {y+7})')
        out.append(f'(draw-resistor 60 {y-7})')

        # Chân 1 LDR nối vào 3.3V Rail (X=25)
        out.append(f'(draw-wire 25 {y+7} 56 {y+7} "NET_PWR_3V3")')
        out.append(f'(draw-dot 25 {y+7} "NET_JUNCTION")')
        out.append(f'(draw-txt "Pin 1" 50 {y+9} 1.2 0 "MC" "COMP_LABEL")')

        # Chân 2 LDR nối Chân 1 Điện trở 10k tại điểm giữa Y=y
        out.append(f'(draw-wire 60 {y+3} 60 {y-3} "NET_LDR_ADC")')
        out.append(f'(draw-dot 60 {y} "NET_JUNCTION")')
        out.append(f'(draw-txt "Pin 2" 52 {y+1} 1.2 0 "MC" "COMP_LABEL")')

        # Chân 2 LDR / 10k nối ra Terminal Output (X=110)
        out.append(f'(draw-wire 60 {y} 110 {y} "NET_LDR_ADC")')
        out.append(f'(draw-pin 110 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{label} ({gpio})" 107 {y+2} 1.4 0 "MR" "NET_LDR_ADC")')

        # Chân 2 Điện trở 10k nối xuống GND Rail (X=45)
        out.append(f'(draw-poly (list (list 60 {y-11}) (list 45 {y-11})) "NET_GND")')
        out.append(f'(draw-dot 45 {y-11} "NET_JUNCTION")')

    # MODULE: DHT11 SENSOR (X: 15 to 90, Y: 85 to 135)
    out.append('(draw-box 15 85 90 135 "COMP_BODY")')
    out.append('(draw-txt "CAM BIEN DHT11" 52.5 127 2.0 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Nhiet Do & Do Am" 52.5 119 1.4 0 "MC" "COMP_LABEL")')
    dht_pins = [("VCC (3.3V)", 110, "NET_PWR_3V3"), ("DATA (GPIO13)", 100, "NET_DHT"), ("GND", 90, "NET_GND")]
    for p, y, lay in dht_pins:
        out.append(f'(draw-wire 82 {y} 90 {y} "{lay}")')
        out.append(f'(draw-pin 90 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 80 {y} 1.4 0 "MR" "COMP_LABEL")')

    # =========================================================================
    # 6. ESP32-WROOM-32 CENTER SECTION (X: 195 to 275, Y: 75 to 355)
    # =========================================================================
    out.append('(draw-box 195 75 275 355 "COMP_BODY")')
    out.append('(draw-box 210 342 260 353 "COMP_BODY")')
    out.append('(draw-txt "ESP32-WROOM-32" 235 327 3.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "(38 PINS DEVKIT V1)" 235 317 2.0 0 "MC" "COMP_LABEL")')

    left_pins = [
        ("3V3 (OUT)", 340, "1"),
        ("EN", 327, "2"),
        ("VP (GPIO36)", 314, "3"),
        ("VN (GPIO39)", 301, "4"),
        ("GPIO34", 288, "5"),
        ("GPIO35", 275, "6"),
        ("GPIO32", 262, "7"),
        ("GPIO33", 249, "8"),
        ("GPIO25 (STEP1)", 236, "9"),
        ("GPIO26 (STEP2)", 223, "10"),
        ("GPIO27 (TFT_BL)", 210, "11"),
        ("GPIO14 (DIR1)", 197, "12"),
        ("GPIO12", 184, "13"),
        ("GND", 171, "14"),
        ("GPIO13 (DHT)", 158, "15"),
        ("GPIO9", 145, "16"),
        ("GPIO10", 132, "17"),
        ("GPIO11", 119, "18"),
        ("VIN (+5V IN)", 106, "19")
    ]

    right_pins = [
        ("GND", 340, "38"),
        ("GPIO23 (MOSI)", 327, "37"),
        ("GPIO22 (SCL)", 314, "36"),
        ("TX0 / GPIO1", 301, "35"),
        ("RX0 / GPIO3", 288, "34"),
        ("GPIO21 (SDA)", 275, "33"),
        ("GND", 262, "32"),
        ("GPIO19 (MISO)", 249, "31"),
        ("GPIO18 (SCK)", 236, "30"),
        ("GPIO5 (TFT_CS)", 223, "29"),
        ("GPIO17 (T_CS)", 210, "28"),
        ("GPIO16 (TFT_RST)", 197, "27"),
        ("GPIO4 (M_ENABLE)", 184, "26"),
        ("GPIO0", 171, "25"),
        ("GPIO2 (TFT_DC)", 158, "24"),
        ("GPIO15 (DIR2)", 145, "23"),
        ("GPIO8", 132, "22"),
        ("GPIO7", 119, "21"),
        ("GPIO6", 106, "20")
    ]

    for name, y, num in left_pins:
        out.append(f'(draw-wire 187 {y} 195 {y} "COMP_PIN")')
        out.append(f'(draw-pin 187 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{num}" 191 {y+1.2} 1.4 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-txt "{name}" 198 {y} 1.8 0 "ML" "COMP_LABEL")')

    for name, y, num in right_pins:
        out.append(f'(draw-wire 275 {y} 283 {y} "COMP_PIN")')
        out.append(f'(draw-pin 283 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{num}" 279 {y+1.2} 1.4 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-txt "{name}" 272 {y} 1.8 0 "MR" "COMP_LABEL")')

    # =========================================================================
    # 7. CONTINUOUS VCC (3.3V, 5V) AND GND BUSSES - SAFELY ABOVE LEGEND!
    # =========================================================================

    # 1. 5V MAIN BUS:
    # LM2596 OUT+ (98, 375) -> ESP32 VIN (187, 106)
    out.append('(draw-poly (list (list 98 375) (list 120 375) (list 120 106) (list 187 106)) "NET_PWR_5V")')
    out.append('(draw-dot 120 106 "NET_JUNCTION")')
    # 5V runs horizontally safely ABOVE legend block at Y=78 over to Stepper Drivers
    out.append('(draw-poly (list (list 120 106) (list 120 78) (list 560 78) (list 560 135) (list 580 135)) "NET_PWR_5V")')
    out.append('(draw-dot 560 135 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 560 135) (list 560 285) (list 580 285)) "NET_PWR_5V")')
    out.append('(draw-txt "5V LOGIC BUS (LM2596 -> ESP32 VIN & DRIVER VIO)" 440 81 1.6 0 "MC" "NET_PWR_5V")')

    # 2. 3.3V LOGIC BUS:
    # ESP32 Pin 1 3V3 (187, 340)
    out.append('(draw-wire 187 340 145 340 "NET_PWR_3V3")')
    out.append('(draw-dot 145 340 "NET_JUNCTION")')

    # 3.3V up to INA1 VCC (135, 435) and INA2 VCC (365, 435) via Y=375
    out.append('(draw-poly (list (list 145 340) (list 145 375) (list 135 375) (list 135 435)) "NET_PWR_3V3")')
    out.append('(draw-dot 145 375 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 145 375) (list 365 375) (list 365 435)) "NET_PWR_3V3")')

    # 3.3V left to LDR Module 3.3V rail (25, 290)
    out.append('(draw-poly (list (list 145 340) (list 145 320) (list 25 320) (list 25 290)) "NET_PWR_3V3")')

    # 3.3V down to DHT11 VCC (90, 110)
    out.append('(draw-poly (list (list 145 320) (list 145 110) (list 90 110)) "NET_PWR_3V3")')
    out.append('(draw-dot 145 320 "NET_JUNCTION")')

    # 3.3V to TFT VCC (355, 315)
    out.append('(draw-poly (list (list 365 375) (list 365 315) (list 355 315)) "NET_PWR_3V3")')
    out.append('(draw-dot 365 375 "NET_JUNCTION")')
    out.append('(draw-txt "3.3V LOGIC POWER BUS" 220 378 1.6 0 "MC" "NET_PWR_3V3")')

    # 3. COMMON GND BUS:
    out.append('(draw-poly (list (list 98 350) (list 130 350) (list 130 171) (list 187 171)) "NET_GND")')
    out.append('(draw-dot 130 171 "NET_JUNCTION")')

    # GND up to INA1 GND (152, 435) & INA2 GND (382, 435) via Y=385
    out.append('(draw-poly (list (list 130 350) (list 130 385) (list 152 385) (list 152 435)) "NET_GND")')
    out.append('(draw-dot 130 385 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 130 385) (list 382 385) (list 382 435)) "NET_GND")')

    # GND to LDR GND Rail (45, 290)
    out.append('(draw-poly (list (list 130 385) (list 130 325) (list 45 325) (list 45 290)) "NET_GND")')
    out.append('(draw-dot 130 325 "NET_JUNCTION")')

    # GND to DHT11 GND (90, 90)
    out.append('(draw-poly (list (list 130 171) (list 130 90) (list 90 90)) "NET_GND")')

    # GND to TFT GND (355, 300)
    out.append('(draw-poly (list (list 382 385) (list 382 300) (list 355 300)) "NET_GND")')
    out.append('(draw-dot 382 385 "NET_JUNCTION")')

    # GND safely across bottom at Y=74 to TMC2208 Drivers GND:
    out.append('(draw-poly (list (list 130 90) (list 130 74) (list 550 74) (list 550 120) (list 580 120)) "NET_GND")')
    out.append('(draw-dot 550 120 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 550 120) (list 550 150) (list 580 150)) "NET_GND")')
    out.append('(draw-poly (list (list 550 150) (list 550 270) (list 580 270)) "NET_GND")')
    out.append('(draw-poly (list (list 550 270) (list 550 300) (list 580 300)) "NET_GND")')
    out.append('(draw-txt "COMMON SYSTEM GND BUS" 440 70 1.6 0 "MC" "NET_GND")')

    # =========================================================================
    # 8. SENSOR SIGNALS & SPI / I2C BUS ROUTING
    # =========================================================================
    # 4 LDR Signals to ESP32 ADC1:
    out.append('(draw-poly (list (list 110 275) (list 160 275) (list 160 314) (list 187 314)) "NET_LDR_ADC")')
    out.append('(draw-poly (list (list 110 235) (list 165 235) (list 165 301) (list 187 301)) "NET_LDR_ADC")')
    out.append('(draw-poly (list (list 110 195) (list 170 195) (list 170 262) (list 187 262)) "NET_LDR_ADC")')
    out.append('(draw-poly (list (list 110 155) (list 175 155) (list 175 249) (list 187 249)) "NET_LDR_ADC")')

    # DHT11 Data (90, 100) -> GPIO13 (187, 158)
    out.append('(draw-poly (list (list 90 100) (list 150 100) (list 150 158) (list 187 158)) "NET_DHT")')

    # I2C Bus: INA1 & INA2 to ESP32 Pin 36 SCL (283, 314) & Pin 33 SDA (283, 275)
    out.append('(draw-poly (list (list 168 435) (list 168 365) (list 398 365) (list 398 435)) "NET_I2C")')
    out.append('(draw-dot 168 365 "NET_JUNCTION")')
    out.append('(draw-dot 398 365 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 295 365) (list 295 314) (list 283 314)) "NET_I2C")')
    out.append('(draw-dot 295 365 "NET_JUNCTION")')
    out.append('(draw-txt "I2C SCL (GPIO22)" 297 316 1.4 0 "ML" "NET_I2C")')

    out.append('(draw-poly (list (list 185 435) (list 185 360) (list 415 360) (list 415 435)) "NET_I2C")')
    out.append('(draw-dot 185 360 "NET_JUNCTION")')
    out.append('(draw-dot 415 360 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 300 360) (list 300 275) (list 283 275)) "NET_I2C")')
    out.append('(draw-dot 300 360 "NET_JUNCTION")')
    out.append('(draw-txt "I2C SDA (GPIO21)" 302 277 1.4 0 "ML" "NET_I2C")')

    # MODULE: TFT ILI9341 & XPT2046 TOUCH SCREEN
    out.append('(draw-box 365 150 465 355 "COMP_BODY")')
    out.append('(draw-txt "MAN HINH TFT 2.8\\" + TOUCH" 415 347 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "ILI9341 SPI & XPT2046" 415 338 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Do phan giai 240x320" 415 330 1.4 0 "MC" "COMP_LABEL")')

    tft_pins = [
        ("VCC (3.3V)", 315, "NET_PWR_3V3"),
        ("GND", 300, "NET_GND"),
        ("CS (GPIO5)", 285, "NET_SPI"),
        ("RESET (GPIO16)", 270, "NET_SPI"),
        ("DC / RS (GPIO2)", 255, "NET_SPI"),
        ("MOSI (GPIO23)", 240, "NET_SPI"),
        ("SCK (GPIO18)", 225, "NET_SPI"),
        ("LED_BL (GPIO27)", 210, "NET_SPI"),
        ("MISO (GPIO19)", 195, "NET_SPI"),
        ("T_CS (GPIO17)", 180, "NET_SPI"),
        ("T_IRQ (N.C)", 165, "COMP_LABEL")
    ]
    for p, y, lay in tft_pins:
        out.append(f'(draw-wire 355 {y} 365 {y} "{lay}")')
        out.append(f'(draw-pin 355 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 368 {y} 1.5 0 "ML" "COMP_LABEL")')

    # SPI Lines routing from ESP32 to TFT
    out.append('(draw-poly (list (list 283 327) (list 310 327) (list 310 240) (list 355 240)) "NET_SPI")')
    out.append('(draw-poly (list (list 283 236) (list 315 236) (list 315 225) (list 355 225)) "NET_SPI")')
    out.append('(draw-poly (list (list 283 249) (list 320 249) (list 320 195) (list 355 195)) "NET_SPI")')
    out.append('(draw-poly (list (list 283 223) (list 325 223) (list 325 285) (list 355 285)) "NET_SPI")')
    out.append('(draw-poly (list (list 283 210) (list 330 210) (list 330 180) (list 355 180)) "NET_SPI")')
    out.append('(draw-poly (list (list 283 197) (list 335 197) (list 335 270) (list 355 270)) "NET_SPI")')
    out.append('(draw-poly (list (list 283 158) (list 340 158) (list 340 255) (list 355 255)) "NET_SPI")')
    # Backlight (GPIO27): runs safely at Y=84
    out.append('(draw-poly (list (list 187 210) (list 180 210) (list 180 84) (list 345 84) (list 345 210) (list 355 210)) "NET_SPI")')

    # =========================================================================
    # 9. TMC2208 DRIVERS & STEPPER MOTORS (RIGHT SECTION)
    # =========================================================================
    # DRIVER 1: TMC2208 (AZIMUTH)
    out.append('(draw-box 590 220 670 355 "COMP_BODY")')
    out.append('(draw-txt "DRIVER TMC2208 #1" 630 347 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Truc Ngang Azimuth" 630 338 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Che do StealthChop2" 630 330 1.4 0 "MC" "COMP_LABEL")')

    tmc1_left = [
        ("VMOT (12V)", 315, "NET_PWR_12V"),
        ("GND (Power)", 300, "NET_GND"),
        ("VIO / 5V", 285, "NET_PWR_5V"),
        ("GND (Logic)", 270, "NET_GND"),
        ("EN (GPIO4)", 255, "NET_MOTOR_SIG"),
        ("STEP (GPIO25)", 240, "NET_MOTOR_SIG"),
        ("DIR (GPIO14)", 225, "NET_MOTOR_SIG")
    ]
    for p, y, lay in tmc1_left:
        out.append(f'(draw-wire 580 {y} 590 {y} "{lay}")')
        out.append(f'(draw-pin 580 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 593 {y} 1.5 0 "ML" "COMP_LABEL")')

    tmc1_right = [
        ("1A (Coil A+)", 300, "NET_MOTOR_COIL"),
        ("1B (Coil A-)", 280, "NET_MOTOR_COIL"),
        ("2A (Coil B+)", 260, "NET_MOTOR_COIL"),
        ("2B (Coil B-)", 240, "NET_MOTOR_COIL")
    ]
    for p, y, lay in tmc1_right:
        out.append(f'(draw-wire 670 {y} 680 {y} "{lay}")')
        out.append(f'(draw-pin 680 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 667 {y} 1.5 0 "MR" "COMP_LABEL")')

    # MOTOR 1: AZIMUTH STEPPER MOTOR
    out.append('(draw-box 715 220 795 330 "COMP_BODY")')
    out.append('(draw-txt "DONG CO BUOC M1" 755 320 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Trục Ngang (Azimuth)" 755 311 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "NEMA 17 / 1.8 deg" 755 303 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-dot 745 270 "COMP_PIN")')
    out.append('(draw-dot 765 270 "COMP_PIN")')
    out.append('(draw-txt "A+/A-" 745 255 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "B+/B-" 765 255 1.4 0 "MC" "COMP_LABEL")')
    for p, y in [("1A", 300), ("1B", 280), ("2A", 260), ("2B", 240)]:
        out.append(f'(draw-wire 680 {y} 715 {y} "NET_MOTOR_COIL")')
        out.append(f'(draw-pin 715 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 718 {y} 1.5 0 "ML" "COMP_LABEL")')

    # DRIVER 2: TMC2208 (ELEVATION)
    out.append('(draw-box 590 75 670 205 "COMP_BODY")')
    out.append('(draw-txt "DRIVER TMC2208 #2" 630 197 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Truc Doc Elevation" 630 188 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Che do StealthChop2" 630 180 1.4 0 "MC" "COMP_LABEL")')

    tmc2_left = [
        ("VMOT (12V)", 165, "NET_PWR_12V"),
        ("GND (Power)", 150, "NET_GND"),
        ("VIO / 5V", 135, "NET_PWR_5V"),
        ("GND (Logic)", 120, "NET_GND"),
        ("EN (GPIO4)", 105, "NET_MOTOR_SIG"),
        ("STEP (GPIO26)", 90, "NET_MOTOR_SIG"),
        ("DIR (GPIO15)", 75, "NET_MOTOR_SIG")
    ]
    for p, y, lay in tmc2_left:
        out.append(f'(draw-wire 580 {y} 590 {y} "{lay}")')
        out.append(f'(draw-pin 580 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 593 {y} 1.5 0 "ML" "COMP_LABEL")')

    tmc2_right = [
        ("1A (Coil A+)", 155, "NET_MOTOR_COIL"),
        ("1B (Coil A-)", 135, "NET_MOTOR_COIL"),
        ("2A (Coil B+)", 115, "NET_MOTOR_COIL"),
        ("2B (Coil B-)", 95, "NET_MOTOR_COIL")
    ]
    for p, y, lay in tmc2_right:
        out.append(f'(draw-wire 670 {y} 680 {y} "{lay}")')
        out.append(f'(draw-pin 680 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 667 {y} 1.5 0 "MR" "COMP_LABEL")')

    # MOTOR 2: ELEVATION STEPPER MOTOR
    out.append('(draw-box 715 75 795 185 "COMP_BODY")')
    out.append('(draw-txt "DONG CO BUOC M2" 755 175 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Trục Dọc (Elevation)" 755 166 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "NEMA 17 / 1.8 deg" 755 158 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-dot 745 125 "COMP_PIN")')
    out.append('(draw-dot 765 125 "COMP_PIN")')
    out.append('(draw-txt "A+/A-" 745 110 1.4 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "B+/B-" 765 110 1.4 0 "MC" "COMP_LABEL")')
    for p, y in [("1A", 155), ("1B", 135), ("2A", 115), ("2B", 95)]:
        out.append(f'(draw-wire 680 {y} 715 {y} "NET_MOTOR_COIL")')
        out.append(f'(draw-pin 715 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 718 {y} 1.5 0 "ML" "COMP_LABEL")')

    # VMOT 12V Bus to Driver 1 & Driver 2:
    out.append('(draw-poly (list (list 550 480) (list 570 480) (list 570 315) (list 580 315)) "NET_PWR_12V")')
    out.append('(draw-dot 570 315 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 570 315) (list 570 165) (list 580 165)) "NET_PWR_12V")')

    # Common Motor Enable (GPIO4):
    out.append('(draw-poly (list (list 283 184) (list 480 184) (list 480 255) (list 580 255)) "NET_MOTOR_SIG")')
    out.append('(draw-dot 480 184 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 480 184) (list 480 105) (list 580 105)) "NET_MOTOR_SIG")')
    out.append('(draw-txt "COMMON ENABLE (GPIO4)" 482 186 1.4 0 "ML" "NET_MOTOR_SIG")')

    # Motor 1 STEP (GPIO25): runs safely at Y=88
    out.append('(draw-poly (list (list 187 236) (list 175 236) (list 175 88) (list 485 88) (list 485 240) (list 580 240)) "NET_MOTOR_SIG")')

    # Motor 1 DIR (GPIO14): runs safely at Y=92
    out.append('(draw-poly (list (list 187 197) (list 170 197) (list 170 92) (list 490 92) (list 490 225) (list 580 225)) "NET_MOTOR_SIG")')

    # Motor 2 STEP (GPIO26): runs safely at Y=96
    out.append('(draw-poly (list (list 187 223) (list 165 223) (list 165 96) (list 495 96) (list 495 90) (list 580 90)) "NET_MOTOR_SIG")')

    # Motor 2 DIR (GPIO15)
    out.append('(draw-poly (list (list 283 145) (list 475 145) (list 475 75) (list 580 75)) "NET_MOTOR_SIG")')

    # Final Zoom Extents
    out.append('(command "_ZOOM" "_E")')
    return "\n".join(out)

if __name__ == '__main__':
    content = generate_perfect_schematic()
    with open('solar_perfect_schematic.lsp', 'w', encoding='utf-8') as f:
        f.write(content)
    print("solar_perfect_schematic.lsp created successfully!")
