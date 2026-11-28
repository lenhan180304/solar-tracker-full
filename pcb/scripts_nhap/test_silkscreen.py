import pcbnew
import subprocess
import json
import os

PCB_PATH = "machpcb.kicad_pcb"
board = pcbnew.LoadBoard(PCB_PATH)

# Remove all existing user PCB_TEXT on F_SilkS
drawings_to_remove = []
for d in board.GetDrawings():
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() == pcbnew.F_SilkS:
        drawings_to_remove.append(d)

print(f"Removing {len(drawings_to_remove)} existing silkscreen text objects...")
for d in drawings_to_remove:
    board.Remove(d)

def add_silk(text, x, y, size_mm=0.80, rot_deg=0, h_align=pcbnew.GR_TEXT_H_ALIGN_CENTER):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size_mm), pcbnew.FromMM(size_mm)))
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextAngle(pcbnew.EDA_ANGLE(rot_deg, pcbnew.DEGREES_T))
    t.SetHorizJustify(h_align)
    board.Add(t)

# -------------------------------------------------------------
# 1. BOARD TITLES (Well within borders)
# -------------------------------------------------------------
add_silk("SOLAR TRACKER 100x100 - ESP32", 36.0, 12.0, 0.90)
add_silk("REV v3.4 - IPC FINAL", 35.0, 107.0, 0.85)

# -------------------------------------------------------------
# 2. POWER DOMINO TERMINALS (Left Column, rot 270)
# Terminals are at X = 20.0, rear outline at X = 25.32
# Left wire entry at X = 15.28, board edge at X = 10.0
# -------------------------------------------------------------
# Vertical labels on wire entry side (X = 12.5, rot 90):
add_silk("5V OUT",  12.5, 22.5, 0.80, rot_deg=90)
add_silk("12V IN",  12.5, 35.5, 0.80, rot_deg=90)
add_silk("BAT 12V", 12.5, 48.5, 0.80, rot_deg=90)
add_silk("PV 20W",  12.5, 61.5, 0.80, rot_deg=90)

# Pin labels on the rear side of terminals (X = 27.5, perfectly visible & clear):
add_silk("+5V", 27.5, 20.0, 0.80)
add_silk("GND", 27.5, 25.1, 0.80)

add_silk("+12V", 27.5, 33.0, 0.80)
add_silk("GND",  27.5, 38.1, 0.80)

add_silk("BAT+", 27.5, 46.0, 0.80)
add_silk("GND",  27.5, 51.1, 0.80)

add_silk("PV+", 27.5, 59.0, 0.80)
add_silk("PV-", 27.5, 64.1, 0.80)

# -------------------------------------------------------------
# 3. RELAY & MPPT DOMINOES (X = 35.0, rot 270, rear at 40.73)
# -------------------------------------------------------------
add_silk("RELAY 5V", 35.0, 18.0, 0.80)
add_silk("5V",  42.5, 23.0, 0.80)
add_silk("GND", 42.5, 28.1, 0.80)
add_silk("IN",  35.0, 38.0, 0.80) # Below relay pin 3, far from R_FAN_PD

add_silk("TO MPPT", 35.0, 43.0, 0.80)
add_silk("IN+", 43.0, 48.0, 0.80)
add_silk("IN-", 43.0, 53.1, 0.80)

# -------------------------------------------------------------
# 4. INA219 CURRENT/VOLTAGE SENSORS
# J_INA1 at (20.0, 83.0), J_INA2 at (51.0, 83.0)
# Module bodies face right, so notes on LEFT are 100% uncovered!
# -------------------------------------------------------------
# INA1 (PV)
add_silk("INA1 (PV)", 14.5, 67.5, 0.80)
add_silk("3V3", 14.5, 83.0, 0.80)
add_silk("GND", 14.5, 80.5, 0.80)
add_silk("SCL", 14.5, 77.9, 0.80)
add_silk("SDA", 14.5, 75.4, 0.80)
add_silk("V+",  14.5, 72.8, 0.80)
add_silk("V-",  14.5, 70.3, 0.80)

# INA2 (BAT 0x41)
add_silk("INA2(BAT 0x41)", 44.0, 67.5, 0.80)
add_silk("3V3", 45.0, 83.0, 0.80)
add_silk("GND", 45.0, 80.5, 0.80)
add_silk("SCL", 45.0, 77.9, 0.80)
add_silk("SDA", 45.0, 75.4, 0.80)
add_silk("V+",  45.0, 72.8, 0.80)
add_silk("V-",  45.0, 70.3, 0.80)

# -------------------------------------------------------------
# 5. 4x LM393 LDR LIGHT SENSORS
# Headers at (22, 94), (40, 94), (22, 103), (40, 103)
# -------------------------------------------------------------
add_silk("TL (GPIO 36)", 22.0, 91.0, 0.80)
add_silk("TR (GPIO 39)", 40.0, 91.0, 0.80)
add_silk("BL (GPIO 32)", 22.0, 100.0, 0.80)
add_silk("BR (GPIO 33)", 40.0, 100.0, 0.80)

add_silk("VCC GND NC AO", 22.0, 97.0, 0.80)
add_silk("VCC GND NC AO", 40.0, 97.0, 0.80)

# -------------------------------------------------------------
# 6. MOTORS & STEPPER DRIVERS
# J_MOT1 at (54.6, 13.5), J_MOT2 at (80.6, 13.5)
# Labels placed to the LEFT of headers, completely clear & readable!
# -------------------------------------------------------------
add_silk("M1 (AZIMUTH)", 46.0, 13.5, 0.80)
add_silk("1B 1A 2A 2B",  46.0, 16.0, 0.80)

add_silk("M2 MOTOR",     73.8, 14.5, 0.80, rot_deg=90)
add_silk("1B 1A 2A 2B",  75.8, 14.5, 0.80, rot_deg=90)

add_silk("DRV1 (M1 AZ)", 54.6, 32.0, 0.80)
add_silk("DRV2 (M2 EL)", 80.6, 32.0, 0.80)

# -------------------------------------------------------------
# 7. ESP32 PIN LABELS & WIRING REFERENCE
# Left row at X = 64.30. Open corridor at X = 58.5 (from Y = 44 to 87)
# -------------------------------------------------------------
add_silk("3V3",   64.3, 39.0, 0.80) # Above pin 1
add_silk("TL:36", 58.5, 46.2, 0.80)
add_silk("TR:39", 58.5, 48.8, 0.80)
add_silk("ESTOP", 58.0, 51.3, 0.80)
add_silk("RST",   58.5, 53.9, 0.80)
add_silk("BL:32", 58.5, 56.4, 0.80)
add_silk("BR:33", 58.5, 59.0, 0.80)
add_silk("M1_STP",57.5, 61.5, 0.80)
add_silk("M2_STP",57.5, 64.0, 0.80)
add_silk("BL_EN", 58.5, 66.6, 0.80)
add_silk("M1_DIR",57.5, 69.1, 0.80)
add_silk("FAN:12",58.0, 71.7, 0.80)
add_silk("GND",   58.5, 74.2, 0.80)
add_silk("DHT:13",58.0, 76.7, 0.80)
add_silk("VIN:5V",58.0, 86.9, 0.80)

# Inside socket reference:
add_silk("ESP32-WROOM-32", 77.0, 48.0, 0.85)
add_silk("NODE-MCU 38P", 77.0, 52.0, 0.85)

# -------------------------------------------------------------
# 8. TFT 2.8\" SPI CONNECTOR (J_TFT at 103.5, 45.0 .. 78.0)
# Channel between ESP32 and TFT at X = 98.6
# -------------------------------------------------------------
add_silk("TFT 2.8\" SPI", 98.6, 41.5, 0.80)
add_silk("VCC",  98.6, 45.0, 0.80)
add_silk("GND",  98.6, 47.5, 0.80)
add_silk("CS",   98.6, 50.1, 0.80)
add_silk("RST",  98.6, 52.6, 0.80)
add_silk("DC",   98.6, 55.2, 0.80)
add_silk("MOSI", 98.6, 57.7, 0.80)
add_silk("SCK",  98.6, 60.2, 0.80)
add_silk("LED",  98.6, 62.8, 0.80)
add_silk("MISO", 98.6, 65.3, 0.80)
add_silk("T_CLK",98.6, 67.9, 0.80)
add_silk("T_CS", 98.6, 70.4, 0.80)
add_silk("T_DIN",98.6, 72.9, 0.80)
add_silk("T_DO", 98.6, 75.5, 0.80)
add_silk("T_IRQ",98.6, 78.0, 0.80)

# -------------------------------------------------------------
# 9. BUTTONS & PERIPHERALS (Far Right)
# -------------------------------------------------------------
add_silk("SAFE RST", 101.0, 18.0, 0.80)
add_silk("E-STOP",   105.5, 31.0, 0.80)
add_silk("PWR LED",  105.5, 83.0, 0.80)
add_silk("DHT11",    105.5, 96.0, 0.80)

# -------------------------------------------------------------
# 10. UNBLOCKED PINOUT MAPPING TABLE (In the open USB-C corridor)
# X: 60..94, Y: 92..106 -> 100% UNCOVERED EVEN WHEN ESP32 IS MOUNTED!
# -------------------------------------------------------------
add_silk("=== SYSTEM PINOUT MAP ===", 77.0, 91.5, 0.80)
add_silk("IO36:TL  IO39:TR  IO32:BL  IO33:BR", 77.0, 94.5, 0.80)
add_silk("IO25:M1_STP  IO26:M2_STP", 77.0, 97.5, 0.80)
add_silk("IO27:M1_DIR  IO14:M2_DIR", 77.0, 100.5, 0.80)
add_silk("IO12:FAN     IO13:DHT    IO17:TMC_EN", 77.0, 103.5, 0.80)
add_silk("ESP32 USB-C ACCESS", 77.0, 106.5, 0.80)

board.Save(PCB_PATH)
print("Updated silkscreen in machpcb.kicad_pcb")
