"""
Script generate AutoCAD LISP for drawing ESP32 38-Pin Solar Tracker Schematic Diagram.
"""
import json

def generate_lisp():
    lisp_lines = []
    
    # Utility functions in LISP
    lisp_lines.append("""
(setvar "CMDECHO" 0)
(setvar "OSMODE" 0)

;; Helper to create layer with color
(defun make-layer (name col / )
  (if (null (tblsearch "LAYER" name))
    (command "-LAYER" "M" name "C" col name "")
    (command "-LAYER" "S" name "")
  )
)

;; Helper to draw box
(defun draw-box (x1 y1 x2 y2 lay / )
  (command "-LAYER" "S" lay "")
  (command "_RECTANG" (list x1 y1) (list x2 y2))
)

;; Helper to draw line
(defun draw-wire (x1 y1 x2 y2 lay / )
  (command "-LAYER" "S" lay "")
  (command "_LINE" (list x1 y1) (list x2 y2) "")
)

;; Helper to draw polyline wire
(defun draw-poly (pts lay / )
  (command "-LAYER" "S" lay "")
  (command "_PLINE")
  (foreach pt pts
    (command pt)
  )
  (command "")
)

;; Helper to add text
;; (draw-txt text x y height rot just lay)
(defun draw-txt (txt x y h rot just lay / )
  (command "-LAYER" "S" lay "")
  (if (= just "ML")
    (command "_TEXT" "J" "ML" (list x y) h rot txt)
    (if (= just "MR")
      (command "_TEXT" "J" "MR" (list x y) h rot txt)
      (if (= just "MC")
        (command "_TEXT" "J" "MC" (list x y) h rot txt)
        (command "_TEXT" (list x y) h rot txt)
      )
    )
  )
)

;; Helper to draw terminal pin circle
(defun draw-pin (x y lay / )
  (command "-LAYER" "S" lay "")
  (command "_CIRCLE" (list x y) 0.8)
)
""")

    # 1. Setup Layers
    # Colors:
    # 1: Red (PWR_3V3)
    # 2: Yellow (PWR_5V, MOTOR_STEP_DIR)
    # 3: Green (GND)
    # 4: Cyan (ADC_LDR)
    # 5: Blue (SPI_BUS)
    # 6: Magenta (I2C_BUS)
    # 7: White (DHT_DATA, COMPONENT, BORDER)
    # 8: Dark Grey (PIN, AUX)
    # 30: Orange (MOTOR)
    lisp_lines.append("""
;; Create Layers
(make-layer "SCH_BORDER" 7)
(make-layer "SCH_TITLE" 2)
(make-layer "SCH_COMPONENT" 7)
(make-layer "SCH_TEXT" 7)
(make-layer "SCH_PIN" 8)

(make-layer "NET_PWR_3V3" 1)
(make-layer "NET_PWR_5V" 20)
(make-layer "NET_GND" 3)
(make-layer "NET_LDR_ADC" 4)
(make-layer "NET_MOTOR" 30)
(make-layer "NET_I2C" 6)
(make-layer "NET_SPI" 5)
(make-layer "NET_DHT" 2)
""")

    # We will assemble all the shapes, components and routing
    # Coordinates layout:
    # Origin (0,0) bottom-left of sheet, sheet size 500 x 360
    # ESP32 center: X: 220 to 300, Y: 80 to 280 (Width 80, Height 200)
    # Left modules: LDR Matrix (Top-Left), INA219 #1 & #2 (Mid-Left), DHT11 (Bottom-Left)
    # Right modules: ILI9341 & XPT2046 (Top-Right), TMC2208 Motor 1 & Motor 2 (Mid/Bottom-Right)
    # Power rails: VCC 3.3V (Top horizontal or side), GND bus lines

    # Let's write the complete CAD drawing steps in AutoLISP.
    return "\n".join(lisp_lines)

if __name__ == '__main__':
    print("Generator initialized")
