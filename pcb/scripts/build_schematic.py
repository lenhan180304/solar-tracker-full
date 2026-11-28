# -*- coding: utf-8 -*-
"""
Python script to build the complete, robust AutoLISP code for the ESP32 38-Pin Solar Tracker schematic.
Uses entmake for 100% reliable, lightning-fast rendering of text, lines, plines, circles, rectangles and layers.
"""

def generate_schematic():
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

(defun draw-poly2 (p1 p2 lay / )
  (draw-wire (car p1) (cadr p1) (car p2) (cadr p2) lay)
)

(defun draw-poly3 (p1 p2 p3 lay / )
  (entmake
    (list
      '(0 . "LWPOLYLINE")
      '(100 . "AcDbEntity")
      '(100 . "AcDbPolyline")
      (cons 8 lay)
      '(90 . 3)
      '(70 . 0)
      (cons 10 p1)
      (cons 10 p2)
      (cons 10 p3)
    )
  )
)

(defun draw-poly4 (p1 p2 p3 p4 lay / )
  (entmake
    (list
      '(0 . "LWPOLYLINE")
      '(100 . "AcDbEntity")
      '(100 . "AcDbPolyline")
      (cons 8 lay)
      '(90 . 4)
      '(70 . 0)
      (cons 10 p1)
      (cons 10 p2)
      (cons 10 p3)
      (cons 10 p4)
    )
  )
)

(defun draw-poly5 (p1 p2 p3 p4 p5 lay / )
  (entmake
    (list
      '(0 . "LWPOLYLINE")
      '(100 . "AcDbEntity")
      '(100 . "AcDbPolyline")
      (cons 8 lay)
      '(90 . 5)
      '(70 . 0)
      (cons 10 p1)
      (cons 10 p2)
      (cons 10 p3)
      (cons 10 p4)
      (cons 10 p5)
    )
  )
)

(defun draw-poly6 (p1 p2 p3 p4 p5 p6 lay / )
  (entmake
    (list
      '(0 . "LWPOLYLINE")
      '(100 . "AcDbEntity")
      '(100 . "AcDbPolyline")
      (cons 8 lay)
      '(90 . 6)
      '(70 . 0)
      (cons 10 p1)
      (cons 10 p2)
      (cons 10 p3)
      (cons 10 p4)
      (cons 10 p5)
      (cons 10 p6)
    )
  )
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
      (cons 40 0.9)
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

    # Layers setup
    out.append("""
(make-layer "0_BORDER" 7)
(make-layer "0_TITLE" 2)
(make-layer "COMP_BODY" 7)
(make-layer "COMP_PIN" 8)
(make-layer "COMP_LABEL" 7)
(make-layer "NET_PWR_3V3" 1)
(make-layer "NET_PWR_5V" 20)
(make-layer "NET_GND" 3)
(make-layer "NET_LDR_ADC" 4)
(make-layer "NET_MOTOR" 30)
(make-layer "NET_I2C" 6)
(make-layer "NET_SPI" 5)
(make-layer "NET_DHT" 210)
(make-layer "NET_JUNCTION" 7)
""")

    # Border & Title block
    out.append('(draw-box 0 0 520 360 "0_BORDER")')
    out.append('(draw-box 5 5 515 355 "0_BORDER")')
    
    out.append('(draw-box 310 10 510 55 "0_BORDER")')
    out.append('(draw-wire 310 40 510 40 "0_BORDER")')
    out.append('(draw-wire 310 25 510 25 "0_BORDER")')
    out.append('(draw-wire 430 10 430 40 "0_BORDER")')
    out.append('(draw-txt "HE THONG SOLAR TRACKER ESP32 DUAL-AXIS" 410 47 3.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "SO DO NGUYEN LY HE THONG DAU NOI CHUAN" 410 32 2.3 0 "MC" "0_TITLE")')
    out.append('(draw-txt "MCU: ESP32-WROOM-32 (38 PINS)" 370 17 2.0 0 "MC" "COMP_LABEL")')
    out.append('(draw-txt "DESIGNED VIA AUTOCAD MCP" 470 17 1.8 0 "MC" "COMP_LABEL")')

    # Legend / Bảng màu dây tín hiệu
    out.append('(draw-box 15 10 230 55 "0_BORDER")')
    out.append('(draw-txt "CHU THICH MAU DAY / LAYER PHAN LOAI TIN HIEU:" 20 48 2.2 0 "ML" "0_TITLE")')
    
    out.append('(draw-wire 20 38 35 38 "NET_PWR_3V3")')
    out.append('(draw-txt "NET_PWR_3V3 (Mau Do) : Nguon 3.3V DC" 40 38 1.8 0 "ML" "COMP_LABEL")')
    
    out.append('(draw-wire 20 30 35 30 "NET_PWR_5V")')
    out.append('(draw-txt "NET_PWR_5V  (Mau Vang) : Nguon 5V / VIN" 40 30 1.8 0 "ML" "COMP_LABEL")')

    out.append('(draw-wire 20 22 35 22 "NET_GND")')
    out.append('(draw-txt "NET_GND     (Mau Xanh La) : Mass chung GND" 40 22 1.8 0 "ML" "COMP_LABEL")')

    out.append('(draw-wire 20 14 35 14 "NET_LDR_ADC")')
    out.append('(draw-txt "NET_LDR_ADC (Mau Cyan) : Tin hieu 4 LDR 5528" 40 14 1.8 0 "ML" "COMP_LABEL")')

    out.append('(draw-wire 135 38 150 38 "NET_MOTOR")')
    out.append('(draw-txt "NET_MOTOR (Cam) : STEP/DIR TMC2208" 155 38 1.8 0 "ML" "COMP_LABEL")')

    out.append('(draw-wire 135 30 150 30 "NET_I2C")')
    out.append('(draw-txt "NET_I2C   (Magenta) : Bus I2C INA219" 155 30 1.8 0 "ML" "COMP_LABEL")')

    out.append('(draw-wire 135 22 150 22 "NET_SPI")')
    out.append('(draw-txt "NET_SPI   (Xanh Duong) : Bus SPI TFT/Touch" 155 22 1.8 0 "ML" "COMP_LABEL")')

    out.append('(draw-wire 135 14 150 14 "NET_DHT")')
    out.append('(draw-txt "NET_DHT   (Tim) : Data DHT11 Nhiet Am" 155 14 1.8 0 "ML" "COMP_LABEL")')

    # ESP32 Box
    out.append('(draw-box 220 75 300 335 "COMP_BODY")')
    out.append('(draw-box 235 320 285 333 "COMP_BODY")')
    out.append('(draw-txt "ESP32-WROOM-32" 260 305 3.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "(38 PINS DEVKIT V1)" 260 295 2.0 0 "MC" "COMP_LABEL")')

    left_pins = [
        ("3V3", 320, "1"),
        ("EN", 307, "2"),
        ("VP (GPIO36)", 294, "3"),
        ("VN (GPIO39)", 281, "4"),
        ("GPIO34", 268, "5"),
        ("GPIO35", 255, "6"),
        ("GPIO32", 242, "7"),
        ("GPIO33", 229, "8"),
        ("GPIO25", 216, "9"),
        ("GPIO26", 203, "10"),
        ("GPIO27", 190, "11"),
        ("GPIO14", 177, "12"),
        ("GPIO12", 164, "13"),
        ("GND", 151, "14"),
        ("GPIO13", 138, "15"),
        ("GPIO9", 125, "16"),
        ("GPIO10", 112, "17"),
        ("GPIO11", 99, "18"),
        ("5V / VIN", 86, "19")
    ]

    right_pins = [
        ("GND", 320, "38"),
        ("GPIO23 (MOSI)", 307, "37"),
        ("GPIO22 (SCL)", 294, "36"),
        ("TX0 / GPIO1", 281, "35"),
        ("RX0 / GPIO3", 268, "34"),
        ("GPIO21 (SDA)", 255, "33"),
        ("GND", 242, "32"),
        ("GPIO19 (MISO)", 229, "31"),
        ("GPIO18 (SCK)", 216, "30"),
        ("GPIO5 (CS)", 203, "29"),
        ("GPIO17 (T_CS)", 190, "28"),
        ("GPIO16 (RST)", 177, "27"),
        ("GPIO4 (M_EN)", 164, "26"),
        ("GPIO0", 151, "25"),
        ("GPIO2 (DC)", 138, "24"),
        ("GPIO15 (M2_DIR)", 125, "23"),
        ("GPIO8", 112, "22"),
        ("GPIO7", 99, "21"),
        ("GPIO6", 86, "20")
    ]

    for name, y, num in left_pins:
        out.append(f'(draw-wire 212 {y} 220 {y} "COMP_PIN")')
        out.append(f'(draw-pin 212 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{num}" 216 {y+1.2} 1.4 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-txt "{name}" 223 {y} 2.0 0 "ML" "COMP_LABEL")')

    for name, y, num in right_pins:
        out.append(f'(draw-wire 300 {y} 308 {y} "COMP_PIN")')
        out.append(f'(draw-pin 308 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{num}" 304 {y+1.2} 1.4 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-txt "{name}" 297 {y} 2.0 0 "MR" "COMP_LABEL")')

    # Module LDR 5528
    out.append('(draw-box 20 220 110 345 "COMP_BODY")')
    out.append('(draw-txt "CAM BIEN QUANG LDR 5528" 65 338 2.2 0 "MC" "0_TITLE")')
    out.append('(draw-txt "(4 KENH PHAN AP 10k -> ADC1)" 65 331 1.7 0 "MC" "COMP_LABEL")')
    
    ldr_configs = [
        ("TL_OUT (GPIO36)", 310, "NET_LDR_ADC"),
        ("TR_OUT (GPIO39)", 285, "NET_LDR_ADC"),
        ("BL_OUT (GPIO32)", 260, "NET_LDR_ADC"),
        ("BR_OUT (GPIO33)", 235, "NET_LDR_ADC")
    ]
    for label, y, lay in ldr_configs:
        out.append(f'(draw-box 25 {y-8} 60 {y+8} "COMP_BODY")')
        out.append(f'(draw-txt "LDR" 42.5 {y+2} 2.0 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-txt "10k" 42.5 {y-4} 1.8 0 "MC" "COMP_LABEL")')
        out.append(f'(draw-wire 60 {y} 110 {y} "{lay}")')
        out.append(f'(draw-pin 110 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{label}" 106 {y+2} 1.6 0 "MR" "{lay}")')
        out.append(f'(draw-wire 25 {y+4} 20 {y+4} "NET_PWR_3V3")')
        out.append(f'(draw-wire 25 {y-4} 20 {y-4} "NET_GND")')
    
    out.append('(draw-txt "+3.3V" 18 314 1.5 0 "MR" "NET_PWR_3V3")')
    out.append('(draw-txt "GND" 18 231 1.5 0 "MR" "NET_GND")')

    # INA219 #1
    out.append('(draw-box 20 145 110 205 "COMP_BODY")')
    out.append('(draw-txt "INA219 #1 (PIN QUANG DIEN PV)" 65 198 2.0 0 "MC" "0_TITLE")')
    out.append('(draw-txt "I2C Addr: 0x40" 65 191 1.7 0 "MC" "COMP_LABEL")')
    ina1_pins = [("VCC", 182, "NET_PWR_3V3"), ("GND", 174, "NET_GND"), ("SCL", 163, "NET_I2C"), ("SDA", 153, "NET_I2C")]
    for p, y, lay in ina1_pins:
        out.append(f'(draw-wire 100 {y} 110 {y} "{lay}")')
        out.append(f'(draw-pin 110 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 98 {y} 1.8 0 "MR" "COMP_LABEL")')

    # INA219 #2
    out.append('(draw-box 20 75 110 135 "COMP_BODY")')
    out.append('(draw-txt "INA219 #2 (AC QUY BATTERY)" 65 128 2.0 0 "MC" "0_TITLE")')
    out.append('(draw-txt "I2C Addr: 0x41 (A0 -> VCC)" 65 121 1.7 0 "MC" "COMP_LABEL")')
    ina2_pins = [("VCC", 112, "NET_PWR_3V3"), ("GND", 104, "NET_GND"), ("SCL", 93, "NET_I2C"), ("SDA", 83, "NET_I2C")]
    for p, y, lay in ina2_pins:
        out.append(f'(draw-wire 100 {y} 110 {y} "{lay}")')
        out.append(f'(draw-pin 110 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 98 {y} 1.8 0 "MR" "COMP_LABEL")')

    # DHT11
    out.append('(draw-box 130 85 185 145 "COMP_BODY")')
    out.append('(draw-txt "DHT11 SENSOR" 157.5 137 2.0 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Nhiet Do & Do Am" 157.5 130 1.6 0 "MC" "COMP_LABEL")')
    dht_pins = [("VCC", 120, "NET_PWR_3V3"), ("DATA", 108, "NET_DHT"), ("GND", 95, "NET_GND")]
    for p, y, lay in dht_pins:
        out.append(f'(draw-wire 175 {y} 185 {y} "{lay}")')
        out.append(f'(draw-pin 185 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 173 {y} 1.8 0 "MR" "COMP_LABEL")')

    # TFT ILI9341 & XPT2046
    out.append('(draw-box 410 180 505 345 "COMP_BODY")')
    out.append('(draw-txt "TFT 2.8\\" ILI9341 + XPT2046" 457.5 337 2.1 0 "MC" "0_TITLE")')
    out.append('(draw-txt "(SPI INTERFACE BUS)" 457.5 330 1.7 0 "MC" "COMP_LABEL")')
    tft_pins = [
        ("VCC (3.3V)", 318, "NET_PWR_3V3"),
        ("GND", 308, "NET_GND"),
        ("CS (GPIO5)", 295, "NET_SPI"),
        ("RESET (GPIO16)", 282, "NET_SPI"),
        ("DC / RS (GPIO2)", 269, "NET_SPI"),
        ("MOSI / SDI (GPIO23)", 256, "NET_SPI"),
        ("SCK / CLK (GPIO18)", 243, "NET_SPI"),
        ("LED / BL (GPIO27)", 230, "NET_SPI"),
        ("MISO / SDO (GPIO19)", 217, "NET_SPI"),
        ("T_CS (GPIO17)", 204, "NET_SPI"),
        ("T_IRQ (N.C)", 191, "COMP_LABEL")
    ]
    for p, y, lay in tft_pins:
        out.append(f'(draw-wire 400 {y} 410 {y} "{lay}")')
        out.append(f'(draw-pin 400 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 413 {y} 1.6 0 "ML" "COMP_LABEL")')

    # TMC2208 #1 Azimuth
    out.append('(draw-box 410 115 505 170 "COMP_BODY")')
    out.append('(draw-txt "DRIVER TMC2208 #1 (AZIMUTH)" 457.5 162 2.0 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Truc Ngang X-Axis" 457.5 155 1.6 0 "MC" "COMP_LABEL")')
    tmc1_pins = [("EN (GPIO4)", 144, "NET_MOTOR"), ("STEP (GPIO25)", 132, "NET_MOTOR"), ("DIR (GPIO14)", 122, "NET_MOTOR")]
    for p, y, lay in tmc1_pins:
        out.append(f'(draw-wire 400 {y} 410 {y} "{lay}")')
        out.append(f'(draw-pin 400 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 413 {y} 1.7 0 "ML" "COMP_LABEL")')

    # TMC2208 #2 Elevation
    out.append('(draw-box 410 55 505 110 "COMP_BODY")')
    out.append('(draw-txt "DRIVER TMC2208 #2 (ELEVATION)" 457.5 102 2.0 0 "MC" "0_TITLE")')
    out.append('(draw-txt "Truc Doc Y-Axis" 457.5 95 1.6 0 "MC" "COMP_LABEL")')
    tmc2_pins = [("EN (GPIO4 Chung)", 86, "NET_MOTOR"), ("STEP (GPIO26)", 74, "NET_MOTOR"), ("DIR (GPIO15)", 62, "NET_MOTOR")]
    for p, y, lay in tmc2_pins:
        out.append(f'(draw-wire 400 {y} 410 {y} "{lay}")')
        out.append(f'(draw-pin 400 {y} "COMP_PIN")')
        out.append(f'(draw-txt "{p}" 413 {y} 1.7 0 "ML" "COMP_LABEL")')

    # Routing Wires
    # LDR 5528
    out.append('(draw-poly4 (list 110 310) (list 160 310) (list 160 294) (list 212 294) "NET_LDR_ADC")')
    out.append('(draw-poly4 (list 110 285) (list 170 285) (list 170 281) (list 212 281) "NET_LDR_ADC")')
    out.append('(draw-poly4 (list 110 260) (list 175 260) (list 175 242) (list 212 242) "NET_LDR_ADC")')
    out.append('(draw-poly4 (list 110 235) (list 180 235) (list 180 229) (list 212 229) "NET_LDR_ADC")')

    # I2C Bus
    out.append('(draw-wire 110 163 195 163 "NET_I2C")')
    out.append('(draw-wire 110 93 195 93 "NET_I2C")')
    out.append('(draw-dot 195 163 "NET_JUNCTION")')
    out.append('(draw-dot 195 93 "NET_JUNCTION")')
    out.append('(draw-poly5 (list 195 93) (list 195 348) (list 335 348) (list 335 294) (list 308 294) "NET_I2C")')
    out.append('(draw-txt "I2C SCL (GPIO22)" 260 350 1.8 0 "MC" "NET_I2C")')

    out.append('(draw-wire 110 153 190 153 "NET_I2C")')
    out.append('(draw-wire 110 83 190 83 "NET_I2C")')
    out.append('(draw-dot 190 153 "NET_JUNCTION")')
    out.append('(draw-dot 190 83 "NET_JUNCTION")')
    out.append('(draw-poly5 (list 190 83) (list 190 344) (list 340 344) (list 340 255) (list 308 255) "NET_I2C")')
    out.append('(draw-txt "I2C SDA (GPIO21)" 260 341 1.8 0 "MC" "NET_I2C")')

    # DHT11 Data
    out.append('(draw-poly4 (list 185 108) (list 200 108) (list 200 138) (list 212 138) "NET_DHT")')
    out.append('(draw-txt "DATA (GPIO13)" 188 125 1.5 0 "ML" "NET_DHT")')

    # SPI Lines
    out.append('(draw-poly4 (list 400 295) (list 370 295) (list 370 203) (list 308 203) "NET_SPI")')
    out.append('(draw-poly4 (list 400 282) (list 365 282) (list 365 177) (list 308 177) "NET_SPI")')
    out.append('(draw-poly4 (list 400 269) (list 360 269) (list 360 138) (list 308 138) "NET_SPI")')
    out.append('(draw-poly4 (list 400 256) (list 380 256) (list 380 307) (list 308 307) "NET_SPI")')
    out.append('(draw-poly4 (list 400 243) (list 375 243) (list 375 216) (list 308 216) "NET_SPI")')
    out.append('(draw-poly4 (list 400 217) (list 355 217) (list 355 229) (list 308 229) "NET_SPI")')
    out.append('(draw-poly4 (list 400 204) (list 350 204) (list 350 190) (list 308 190) "NET_SPI")')
    out.append('(draw-poly5 (list 400 230) (list 385 230) (list 385 68) (list 205 68) (list 205 190) "NET_SPI")')
    out.append('(draw-wire 205 190 212 190 "NET_SPI")')

    # Stepper Motor Lines
    out.append('(draw-poly4 (list 308 164) (list 330 164) (list 330 144) (list 400 144) "NET_MOTOR")')
    out.append('(draw-dot 330 144 "NET_JUNCTION")')
    out.append('(draw-poly3 (list 330 144) (list 330 86) (list 400 86) "NET_MOTOR")')
    out.append('(draw-txt "M_ENABLE (GPIO4)" 335 166 1.6 0 "ML" "NET_MOTOR")')

    out.append('(draw-poly5 (list 400 132) (list 390 132) (list 390 64) (list 200 64) (list 200 216) "NET_MOTOR")')
    out.append('(draw-wire 200 216 212 216 "NET_MOTOR")')

    out.append('(draw-poly5 (list 400 122) (list 395 122) (list 395 60) (list 195 60) (list 195 177) "NET_MOTOR")')
    out.append('(draw-wire 195 177 212 177 "NET_MOTOR")')

    out.append('(draw-poly5 (list 400 74) (list 385 74) (list 385 56) (list 185 56) (list 185 203) "NET_MOTOR")')
    out.append('(draw-wire 185 203 212 203 "NET_MOTOR")')

    out.append('(draw-poly4 (list 400 62) (list 325 62) (list 325 125) (list 308 125) "NET_MOTOR")')

    # Power & GND
    out.append('(draw-wire 212 320 185 320 "NET_PWR_3V3")')
    out.append('(draw-txt "3.3V VCC BUS" 190 322 1.6 0 "ML" "NET_PWR_3V3")')

    out.append('(draw-wire 212 151 185 151 "NET_GND")')
    out.append('(draw-txt "COMMON GND" 186 153 1.6 0 "MR" "NET_GND")')

    out.append('(command "_ZOOM" "_E")')
    return "\n".join(out)

if __name__ == '__main__':
    content = generate_schematic()
    with open('solar_schematic.lsp', 'w', encoding='utf-8') as f:
        f.write(content)
    print('solar_schematic.lsp built successfully with entmake!')
