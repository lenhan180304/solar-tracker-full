# -*- coding: utf-8 -*-
"""
Python script to build the complete, professional, comprehensive AutoLISP schematic for the Solar Tracker System.
Covers:
- PV Solar Panel (20W Mono, Voc 21.6V, Vmp 18V-18.8V, Imp 1.11A)
- INA219 #1 (PV Current/Voltage Sensing: Vin+, Vin-)
- MPPT Buck Charger Module (Vin 6-36V, Vout 1.25-32V tuned to 12V-14.4V Battery charge, 5A Max)
- 12V Battery Bank
- INA219 #2 (Battery/System Output Sensing)
- LM2596 Buck Converter (12V -> 5V Main Logic Power)
- ESP32-WROOM-32 (38 Pins DevKit) with VIN 5V input, 3.3V LDO out, GND
- 4x LDR 5528 Light Sensors with 10k divider to ADC1
- DHT11 Temperature & Humidity Sensor
- 2.8" TFT ILI9341 & XPT2046 Touch Screen (SPI Bus)
- 2x Stepper Drivers TMC2208 (VMOT 12V, VIO/5V, GND, STEP, DIR, EN, 1A, 1B, 2A, 2B)
- 2x NEMA Stepper Motors (Azimuth X-Axis & Elevation Y-Axis) connected to 1A, 1B, 2A, 2B
- Explicit 5V, 3.3V, GND, 12V DC power distribution rails.
"""

def generate_full_system():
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
      (cons 40 1.0)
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
      (cons 40 0.6)
    )
  )
)
""")

    # 1. Setup Layers
    out.append("""
(make-layer "0_BORDER" 7)
(make-layer "0_TITLE" 2)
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

    # 2. Sheet Boundary A1/A2 Size: (0, 0) to (740, 520)
    out.append('(draw-box 0 0 740 520 "0_BORDER")')
    out.append('(draw-box 6 6 734 514 "0_BORDER")')

    # Title Block (Bottom-Right: 480 to 730, Y: 12 to 65)
    out.append('(draw-box 480 12 730 65 "0_BORDER")')
    out.append('(draw-wire 480 47 730 47 "0_BORDER")')
    out.append('(draw-wire 480 30 730 30 "0_BORDER")')
    out.append('(draw-wire 605 12 605 47 "0_BORDER")')
    out.append('(draw-txt "HE THONG SOLAR TRACKER ESP32 DUAL-AXIS + MPPT" 605 54 3.5 0 "MC" "0_TITLE")')
    out.append('(draw-txt "SO DO NGUYEN LY TOAN DIEN (DONG LUC & DIEU KHIEN)" 605 37 2.4 0 "MC" "0_TITLE")')
    out.append('(draw-txt "MCU: ESP32-WROOM-32 (38 PINS)" 542 20 2.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "PIN MONO 20W | MPPT BUCK | TMC2208" 667 20 1.9 0 "MC" "COMP_LABEL")')

    # Legend Block (Bottom-Left: 12 to 340, Y: 12 to 65)
    out.append('(draw-box 12 12 340 65 "0_BORDER")')
    out.append('(draw-txt "CHU THICH LAYER & MAU SAC HE THONG DAU NOI:" 18 57 2.2 0 "ML" "0_TITLE")')
    # Row 1
    out.append('(draw-wire 18 47 38 47 "NET_PWR_12V")')
    out.append('(draw-txt "NET_PWR_12V (Nau)  : Nguon 12V-18V Pin & Binh" 42 47 1.8 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 175 47 195 47 "NET_PWR_5V")')
    out.append('(draw-txt "NET_PWR_5V  (Vang) : Nguon 5V LM2596 -> VIN" 199 47 1.8 0 "ML" "COMP_LABEL")')
    # Row 2
    out.append('(draw-wire 18 37 38 37 "NET_PWR_3V3")')
    out.append('(draw-txt "NET_PWR_3V3 (Do)   : 3.3V Logic ESP32 cap" 42 37 1.8 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 175 37 195 37 "NET_GND")')
    out.append('(draw-txt "NET_GND     (Xanh La) : Mass chung GND" 199 37 1.8 0 "ML" "COMP_LABEL")')
    # Row 3
    out.append('(draw-wire 18 27 38 27 "NET_LDR_ADC")')
    out.append('(draw-txt "NET_LDR_ADC (Cyan) : 4 Kenh ADC LDR 5528" 42 27 1.8 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 175 27 195 27 "NET_I2C")')
    out.append('(draw-txt "NET_I2C     (Magenta) : Bus I2C INA219" 199 27 1.8 0 "ML" "COMP_LABEL")')
    # Row 4
    out.append('(draw-wire 18 17 38 17 "NET_SPI")')
    out.append('(draw-txt "NET_SPI     (Xanh) : Bus SPI TFT & Touch" 42 17 1.8 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 175 17 195 17 "NET_MOTOR_COIL")')
    out.append('(draw-txt "NET_COIL    (Vang Cam) : Cuon day 1A 1B 2A 2B" 199 17 1.8 0 "ML" "COMP_LABEL")')

    # =========================================================================
    # 3. POWER GENERATION & STORAGE SECTION (TOP & MID-LEFT)
    # =========================================================================

    # MODULE 1: SOLAR PANEL MONOCRYSTALLINE 20W
    out.append('(draw-box 15 395 95 505 "COMP_BODY")')
    out.append('(draw-txt "TAM PIN MAT TROI (PV)" 55 496 2.3 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Loai Cell: Monocrystalline" 55 487 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Pmax: 20W | Voc: 21.6V" 55 478 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Vmp: 18.0V - 18.8V" 55 469 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Imp: 1.11A" 55 460 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-box 22 405 88 450 "COMP_PIN")')
    out.append('(draw-wire 44 405 44 450 "COMP_PIN")')
    out.append('(draw-wire 66 405 66 450 "COMP_PIN")')
    out.append('(draw-wire 22 427 88 427 "COMP_PIN")')
    # Output pins: PV+ (X=95, Y=445), PV- (X=95, Y=415)
    out.append('(draw-wire 88 445 95 445 "NET_PWR_12V")')
    out.append('(draw-pin 95 445 "COMP_PIN")')
    out.append('(draw-txt "PV+ (+18V)" 92 449 1.7 0 "MR" "NET_PWR_12V")')
    out.append('(draw-wire 88 415 95 415 "NET_GND")')
    out.append('(draw-pin 95 415 "COMP_PIN")')
    out.append('(draw-txt "PV- (GND)" 92 419 1.7 0 "MR" "NET_GND")')

    # MODULE 2: INA219 #1 (PV MONITORING - 0x40)
    out.append('(draw-box 125 410 190 505 "COMP_BODY")')
    out.append('(draw-txt "INA219 #1 (PV)" 157.5 496 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Addr: 0x40" 157.5 487 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Shunt 0.1 Ohm" 157.5 479 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 125 445 "COMP_PIN")')
    out.append('(draw-txt "VIN+" 128 445 1.7 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 190 445 "COMP_PIN")')
    out.append('(draw-txt "VIN-" 187 445 1.7 0 "MR" "COMP_LABEL")')
    
    ina1_logic = [("VCC", 135, "NET_PWR_3V3"), ("GND", 150, "NET_GND"), ("SCL", 165, "NET_I2C"), ("SDA", 180, "NET_I2C")]
    for p, x, lay in ina1_logic:
        out.append(f'(draw-wire {x} 405 {x} 410 "{lay}")')
        out.append(f'(draw-pin {x} 405 "COMP_PIN")')
        out.append(f'(draw-txt "{p}" {x} 413 1.5 90 "ML" "COMP_LABEL")')

    # Wire PV+ to INA1 VIN+
    out.append('(draw-wire 95 445 125 445 "NET_PWR_12V")')

    # MODULE 3: MPPT BUCK CHARGER CONVERTER
    out.append('(draw-box 220 395 305 505 "COMP_BODY")')
    out.append('(draw-txt "MACH SAC MPPT BUCK" 262.5 496 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Buck Solar Controller" 262.5 487 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Vin: 6V - 36V DC" 262.5 478 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Vout: 12V - 14.4V (Bat)" 262.5 469 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Iout Max: 5A | LED Status" 262.5 460 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 220 445 "COMP_PIN")')
    out.append('(draw-txt "IN+" 223 445 1.7 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 220 415 "COMP_PIN")')
    out.append('(draw-txt "IN-" 223 415 1.7 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 305 445 "COMP_PIN")')
    out.append('(draw-txt "OUT+" 302 445 1.7 0 "MR" "COMP_LABEL")')
    out.append('(draw-pin 305 415 "COMP_PIN")')
    out.append('(draw-txt "OUT-" 302 415 1.7 0 "MR" "COMP_LABEL")')

    # Connect INA1 VIN- to MPPT IN+
    out.append('(draw-wire 190 445 220 445 "NET_PWR_12V")')
    # Connect PV- to MPPT IN-
    out.append('(draw-wire 95 415 220 415 "NET_GND")')

    # MODULE 4: INA219 #2 (BATTERY / OUTPUT MONITORING - 0x41)
    out.append('(draw-box 335 410 400 505 "COMP_BODY")')
    out.append('(draw-txt "INA219 #2 (AC QUY)" 367.5 496 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Addr: 0x41 (A0->VCC)" 367.5 487 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Shunt 0.1 Ohm" 367.5 479 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 335 445 "COMP_PIN")')
    out.append('(draw-txt "VIN+" 338 445 1.7 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 400 445 "COMP_PIN")')
    out.append('(draw-txt "VIN-" 397 445 1.7 0 "MR" "COMP_LABEL")')
    
    ina2_logic = [("VCC", 345, "NET_PWR_3V3"), ("GND", 360, "NET_GND"), ("SCL", 375, "NET_I2C"), ("SDA", 390, "NET_I2C")]
    for p, x, lay in ina2_logic:
        out.append(f'(draw-wire {x} 405 {x} 410 "{lay}")')
        out.append(f'(draw-pin {x} 405 "COMP_PIN")')
        out.append(f'(draw-txt "{p}" {x} 413 1.5 90 "ML" "COMP_LABEL")')

    # Connect MPPT OUT+ to INA2 VIN+
    out.append('(draw-wire 305 445 335 445 "NET_PWR_12V")')

    # MODULE 5: 12V BATTERY BANK (ẮC QUY 12V)
    out.append('(draw-box 430 415 495 490 "COMP_BODY")')
    out.append('(draw-txt "BINH AC QUY 12V" 462.5 480 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "12V Lead-Acid / LiFePO4" 462.5 471 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Buffer & Luu tru dien" 462.5 463 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 430 445 "COMP_PIN")')
    out.append('(draw-txt "BAT+" 433 445 1.7 0 "ML" "NET_PWR_12V")')
    out.append('(draw-pin 430 425 "COMP_PIN")')
    out.append('(draw-txt "BAT-" 433 425 1.7 0 "ML" "NET_GND")')

    # Main 12V Node after INA2 (Vin-): At (415, 445)
    out.append('(draw-wire 400 445 430 445 "NET_PWR_12V")')
    out.append('(draw-dot 415 445 "NET_JUNCTION")')

    # Main GND return line
    out.append('(draw-wire 305 415 430 415 "NET_GND")')
    out.append('(draw-wire 430 415 430 425 "NET_GND")')
    out.append('(draw-dot 415 415 "NET_JUNCTION")')

    # MODULE 6: LM2596 BUCK STEP-DOWN CONVERTER (12V -> 5V)
    out.append('(draw-box 15 290 95 370 "COMP_BODY")')
    out.append('(draw-txt "MACH HA AP LM2596" 55 362 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Step-Down 12V -> 5V" 55 353 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Cap nguon logic he thong" 55 345 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-pin 15 340 "COMP_PIN")')
    out.append('(draw-txt "IN+ (12V)" 18 340 1.7 0 "ML" "COMP_LABEL")')
    out.append('(draw-pin 15 310 "COMP_PIN")')
    out.append('(draw-txt "IN- (GND)" 18 310 1.7 0 "ML" "COMP_LABEL")')
    out.append('(draw-wire 95 340 105 340 "NET_PWR_5V")')
    out.append('(draw-pin 105 340 "COMP_PIN")')
    out.append('(draw-txt "OUT+ (+5V)" 92 340 1.7 0 "MR" "NET_PWR_5V")')
    out.append('(draw-wire 95 310 105 310 "NET_GND")')
    out.append('(draw-pin 105 310 "COMP_PIN")')
    out.append('(draw-txt "OUT- (GND)" 92 310 1.7 0 "MR" "NET_GND")')

    # Wire 12V from Node (415, 445) down and left to LM2596 IN+ (15, 340)
    out.append('(draw-poly (list (list 415 445) (list 415 385) (list 10 385) (list 10 340) (list 15 340)) "NET_PWR_12V")')
    # Wire GND to LM2596 IN-
    out.append('(draw-poly (list (list 415 415) (list 415 380) (list 6 380) (list 6 310) (list 15 310)) "NET_GND")')

    # 12V Bus continuing to the right for VMOT of Stepper Drivers:
    out.append('(draw-wire 415 445 525 445 "NET_PWR_12V")')
    out.append('(draw-txt "12V POWER BUS (VMOT MOTORS)" 475 450 1.8 0 "ML" "NET_PWR_12V")')

    # =========================================================================
    # 4. SENSORS SECTION (MID & BOTTOM-LEFT)
    # =========================================================================

    # MODULE 7: 4x LDR 5528 LIGHT SENSOR MATRIX
    out.append('(draw-box 15 140 95 275 "COMP_BODY")')
    out.append('(draw-txt "CAM BIEN QUANG LDR 5528" 55 268 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "(4 Kenh Cau Phan Ap 10k)" 55 260 1.6 0 "MC" "COMP_LABEL")')
    
    ldr_configs = [
        ("TL (Top-Left)", 235, "GPIO36"),
        ("TR (Top-Right)", 210, "GPIO39"),
        ("BL (Bottom-Left)", 185, "GPIO32"),
        ("BR (Bottom-Right)", 160, "GPIO33")
    ]
    for label, y, gpio in ldr_configs:
        out.append(f'(draw-box 20 {y-8} 50 {y+8} "COMP_BODY")')
        out.append(f'(draw-txt "LDR" 35 {y+2} 1.8 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-txt "10k" 35 {y-4} 1.6 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-wire 50 {y} 95 {y} "NET_LDR_ADC")')
        out.append(f'(draw-pin 95 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{label}" 92 {y+2} 1.5 0 "MR" "NET_LDR_ADC")')
        out.append(f'(draw-wire 20 {y+4} 15 {y+4} "NET_PWR_3V3")')
        out.append(f'(draw-wire 20 {y-4} 15 {y-4} "NET_GND")')
    
    out.append('(draw-txt "3.3V" 12 239 1.4 0 "MR" "NET_PWR_3V3")')
    out.append('(draw-txt "GND" 12 156 1.4 0 "MR" "NET_GND")')

    # MODULE 8: DHT11 SENSOR (TEMPERATURE & HUMIDITY)
    out.append('(draw-box 15 75 95 125 "COMP_BODY")')
    out.append('(draw-txt "CAM BIEN DHT11" 55 117 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Nhiet Do & Do Am" 55 109 1.5 0 "MC" "COMP_LABEL")')
    dht_pins = [("VCC (3.3V/5V)", 100, "NET_PWR_3V3"), ("DATA (GPIO13)", 90, "NET_DHT"), ("GND", 80, "NET_GND")]
    for p, y, lay in dht_pins:
        out.append(f'(draw-wire 85 {y} 95 {y} "{lay}")')
        out.append(f'(draw-pin 95 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 83 {y} 1.6 0 "MR" "COMP_LABEL")')

    # =========================================================================
    # 5. MCU CENTER SECTION: ESP32-WROOM-32 (38 PINS)
    # =========================================================================
    out.append('(draw-box 180 75 260 355 "COMP_BODY")')
    out.append('(draw-box 195 342 245 353 "COMP_BODY")')
    out.append('(draw-txt "ESP32-WROOM-32" 220 327 3.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "(38 PINS DEVKIT V1)" 220 317 2.0 0 "MC" "COMP_LABEL")')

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
        out.append(f'(draw-wire 172 {y} 180 {y} "COMP_PIN")')
        out.append(f'(draw-pin 172 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{num}" 176 {y+1.2} 1.4 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-txt "{name}" 183 {y} 2.0 0 "ML" "COMP_LABEL")')

    for name, y, num in right_pins:
        out.append(f'(draw-wire 260 {y} 268 {y} "COMP_PIN")')
        out.append(f'(draw-pin 268 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{num}" 264 {y+1.2} 1.4 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-txt "{name}" 257 {y} 2.0 0 "MR" "COMP_LABEL")')

    # 5V Supply from LM2596 (105, 340) to ESP32 Pin 19 VIN (172, 106)
    out.append('(draw-poly (list (list 105 340) (list 120 340) (list 120 106) (list 172 106)) "NET_PWR_5V")')
    out.append('(draw-txt "5V MAIN SUPPLY" 122 108 1.6 0 "ML" "NET_PWR_5V")')

    # GND from LM2596 (105, 310) to ESP32 Pin 14 GND (172, 171)
    out.append('(draw-poly (list (list 105 310) (list 125 310) (list 125 171) (list 172 171)) "NET_GND")')
    out.append('(draw-txt "COMMON SYSTEM GND" 127 173 1.6 0 "ML" "NET_GND")')

    # ESP32 3.3V Output Bus
    out.append('(draw-wire 172 340 145 340 "NET_PWR_3V3")')
    out.append('(draw-txt "ESP32 3.3V REGULATED OUT" 146 342 1.6 0 "MR" "NET_PWR_3V3")')

    # =========================================================================
    # 6. SENSORS ROUTING TO ESP32
    # =========================================================================
    # LDR to ESP32 ADC1
    out.append('(draw-poly (list (list 95 235) (list 135 235) (list 135 314) (list 172 314)) "NET_LDR_ADC")')
    out.append('(draw-poly (list (list 95 210) (list 140 210) (list 140 301) (list 172 301)) "NET_LDR_ADC")')
    out.append('(draw-poly (list (list 95 185) (list 145 185) (list 145 262) (list 172 262)) "NET_LDR_ADC")')
    out.append('(draw-poly (list (list 95 160) (list 150 160) (list 150 249) (list 172 249)) "NET_LDR_ADC")')

    # DHT11 Data (95, 90) -> GPIO13 (172, 158)
    out.append('(draw-poly (list (list 95 90) (list 130 90) (list 130 158) (list 172 158)) "NET_DHT")')

    # I2C Bus from INA1 & INA2 down to ESP32 Right Pins
    out.append('(draw-poly (list (list 165 405) (list 165 375) (list 375 375) (list 375 405)) "NET_I2C")')
    out.append('(draw-dot 165 375 "NET_JUNCTION")')
    out.append('(draw-dot 375 375 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 275 375) (list 275 314) (list 268 314)) "NET_I2C")')
    out.append('(draw-dot 275 375 "NET_JUNCTION")')
    out.append('(draw-txt "I2C SCL (GPIO22)" 277 316 1.5 0 "ML" "NET_I2C")')

    out.append('(draw-poly (list (list 180 405) (list 180 370) (list 390 370) (list 390 405)) "NET_I2C")')
    out.append('(draw-dot 180 370 "NET_JUNCTION")')
    out.append('(draw-dot 390 370 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 280 370) (list 280 275) (list 268 275)) "NET_I2C")')
    out.append('(draw-dot 280 370 "NET_JUNCTION")')
    out.append('(draw-txt "I2C SDA (GPIO21)" 282 277 1.5 0 "ML" "NET_I2C")')

    # =========================================================================
    # 7. OUTPUT MODULE: TFT ILI9341 & XPT2046 TOUCH SCREEN (TOP-RIGHT)
    # =========================================================================
    out.append('(draw-box 350 150 450 355 "COMP_BODY")')
    out.append('(draw-txt "MAN HINH TFT 2.8\\" + TOUCH" 400 347 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "ILI9341 SPI & XPT2046" 400 338 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Do phan giai 240x320" 400 330 1.5 0 "MC" "COMP_LABEL")')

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
        out.append(f'(draw-wire 340 {y} 350 {y} "{lay}")')
        out.append(f'(draw-pin 340 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 353 {y} 1.6 0 "ML" "COMP_LABEL")')

    # SPI Lines routing from ESP32 to TFT
    out.append('(draw-poly (list (list 268 327) (list 295 327) (list 295 240) (list 340 240)) "NET_SPI")')
    out.append('(draw-poly (list (list 268 236) (list 300 236) (list 300 225) (list 340 225)) "NET_SPI")')
    out.append('(draw-poly (list (list 268 249) (list 305 249) (list 305 195) (list 340 195)) "NET_SPI")')
    out.append('(draw-poly (list (list 268 223) (list 310 223) (list 310 285) (list 340 285)) "NET_SPI")')
    out.append('(draw-poly (list (list 268 210) (list 315 210) (list 315 180) (list 340 180)) "NET_SPI")')
    out.append('(draw-poly (list (list 268 197) (list 320 197) (list 320 270) (list 340 270)) "NET_SPI")')
    out.append('(draw-poly (list (list 268 158) (list 325 158) (list 325 255) (list 340 255)) "NET_SPI")')
    out.append('(draw-poly (list (list 172 210) (list 165 210) (list 165 65) (list 330 65) (list 330 210) (list 340 210)) "NET_SPI")')

    # =========================================================================
    # 8. MOTOR ACTUATOR SYSTEM: 2x TMC2208 DRIVERS & 2x STEPPER MOTORS
    # =========================================================================
    # TMC2208 Driver #1 (Azimuth)
    out.append('(draw-box 520 220 600 355 "COMP_BODY")')
    out.append('(draw-txt "DRIVER TMC2208 #1" 560 347 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Truc Ngang Azimuth" 560 338 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Che do StealthChop2" 560 330 1.5 0 "MC" "COMP_LABEL")')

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
        out.append(f'(draw-wire 510 {y} 520 {y} "{lay}")')
        out.append(f'(draw-pin 510 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 523 {y} 1.6 0 "ML" "COMP_LABEL")')

    tmc1_right = [
        ("1A (Coil A+)", 300, "NET_MOTOR_COIL"),
        ("1B (Coil A-)", 280, "NET_MOTOR_COIL"),
        ("2A (Coil B+)", 260, "NET_MOTOR_COIL"),
        ("2B (Coil B-)", 240, "NET_MOTOR_COIL")
    ]
    for p, y, lay in tmc1_right:
        out.append(f'(draw-wire 600 {y} 610 {y} "{lay}")')
        out.append(f'(draw-pin 610 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 597 {y} 1.6 0 "MR" "COMP_LABEL")')

    # MOTOR 1: AZIMUTH STEPPER MOTOR
    out.append('(draw-box 645 220 725 330 "COMP_BODY")')
    out.append('(draw-txt "DONG CO BUOC M1" 685 320 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Trục Ngang (Azimuth)" 685 311 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "NEMA 17 / 1.8 deg" 685 303 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-dot 675 270 "COMP_PIN")')
    out.append('(draw-dot 695 270 "COMP_PIN")')
    out.append('(draw-txt "A+/A-" 675 255 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "B+/B-" 695 255 1.5 0 "MC" "COMP_LABEL")')
    m1_pins = [("1A", 300), ("1B", 280), ("2A", 260), ("2B", 240)]
    for p, y in m1_pins:
        out.append(f'(draw-wire 610 {y} 645 {y} "NET_MOTOR_COIL")')
        out.append(f'(draw-pin 645 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 648 {y} 1.6 0 "ML" "COMP_LABEL")')

    # TMC2208 Driver #2 (Elevation)
    out.append('(draw-box 520 75 600 205 "COMP_BODY")')
    out.append('(draw-txt "DRIVER TMC2208 #2" 560 197 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Truc Doc Elevation" 560 188 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "Che do StealthChop2" 560 180 1.5 0 "MC" "COMP_LABEL")')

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
        out.append(f'(draw-wire 510 {y} 520 {y} "{lay}")')
        out.append(f'(draw-pin 510 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 523 {y} 1.6 0 "ML" "COMP_LABEL")')

    tmc2_right = [
        ("1A (Coil A+)", 155, "NET_MOTOR_COIL"),
        ("1B (Coil A-)", 135, "NET_MOTOR_COIL"),
        ("2A (Coil B+)", 115, "NET_MOTOR_COIL"),
        ("2B (Coil B-)", 95, "NET_MOTOR_COIL")
    ]
    for p, y, lay in tmc2_right:
        out.append(f'(draw-wire 600 {y} 610 {y} "{lay}")')
        out.append(f'(draw-pin 610 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 597 {y} 1.6 0 "MR" "COMP_LABEL")')

    # MOTOR 2: ELEVATION STEPPER MOTOR
    out.append('(draw-box 645 75 725 185 "COMP_BODY")')
    out.append('(draw-txt "DONG CO BUOC M2" 685 175 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Trục Dọc (Elevation)" 685 166 1.6 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "NEMA 17 / 1.8 deg" 685 158 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-dot 675 125 "COMP_PIN")')
    out.append('(draw-dot 695 125 "COMP_PIN")')
    out.append('(draw-txt "A+/A-" 675 110 1.5 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "B+/B-" 695 110 1.5 0 "MC" "COMP_LABEL")')
    m2_pins = [("1A", 155), ("1B", 135), ("2A", 115), ("2B", 95)]
    for p, y in m2_pins:
        out.append(f'(draw-wire 610 {y} 645 {y} "NET_MOTOR_COIL")')
        out.append(f'(draw-pin 645 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 648 {y} 1.6 0 "ML" "COMP_LABEL")')

    # =========================================================================
    # 9. POWER RAILS & MOTOR CONTROL BUS ROUTING
    # =========================================================================
    # VMOT 12V Bus
    out.append('(draw-poly (list (list 525 445) (list 500 445) (list 500 315) (list 510 315)) "NET_PWR_12V")')
    out.append('(draw-dot 500 315 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 500 315) (list 500 165) (list 510 165)) "NET_PWR_12V")')
    out.append('(draw-txt "VMOT 12V MOTOR POWER" 497 240 1.6 90 "MC" "NET_PWR_12V")')

    # 5V VIO Bus to Driver 1 & 2
    out.append('(draw-poly (list (list 172 106) (list 172 60) (list 485 60) (list 485 285) (list 510 285)) "NET_PWR_5V")')
    out.append('(draw-dot 485 135 "NET_JUNCTION")')
    out.append('(draw-wire 485 135 510 135 "NET_PWR_5V")')
    out.append('(draw-txt "5V LOGIC BUS (VIO)" 482 200 1.6 90 "MC" "NET_PWR_5V")')

    # Common Motor Enable (GPIO4)
    out.append('(draw-poly (list (list 268 184) (list 465 184) (list 465 255) (list 510 255)) "NET_MOTOR_SIG")')
    out.append('(draw-dot 465 184 "NET_JUNCTION")')
    out.append('(draw-poly (list (list 465 184) (list 465 105) (list 510 105)) "NET_MOTOR_SIG")')
    out.append('(draw-txt "COMMON ENABLE (GPIO4)" 463 190 1.5 90 "MC" "NET_MOTOR_SIG")')

    # Motor 1 STEP (GPIO25)
    out.append('(draw-poly (list (list 172 236) (list 160 236) (list 160 55) (list 470 55) (list 470 240) (list 510 240)) "NET_MOTOR_SIG")')

    # Motor 1 DIR (GPIO14)
    out.append('(draw-poly (list (list 172 197) (list 155 197) (list 155 50) (list 475 50) (list 475 225) (list 510 225)) "NET_MOTOR_SIG")')

    # Motor 2 STEP (GPIO26)
    out.append('(draw-poly (list (list 172 223) (list 150 223) (list 150 45) (list 480 45) (list 480 90) (list 510 90)) "NET_MOTOR_SIG")')

    # Motor 2 DIR (GPIO15)
    out.append('(draw-poly (list (list 268 145) (list 460 145) (list 460 75) (list 510 75)) "NET_MOTOR_SIG")')

    # Final Zoom Extents
    out.append('(command "_ZOOM" "_E")')
    return "\n".join(out)

if __name__ == '__main__':
    content = generate_full_system()
    with open('solar_full_system.lsp', 'w', encoding='utf-8') as f:
        f.write(content)
    print("solar_full_system.lsp created successfully!")
