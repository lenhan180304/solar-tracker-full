import pcbnew
import os
import math

footprints_base = r"D:\kicad\share\kicad\footprints"

components_placement = [
    # 1. 4 DOMINOES (Left column at X = 25.0, Rotated 270 deg)
    ("J_BUCK_OUT", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BUCK_5V_OUT", 25.0, 18.0, 270),
    ("J_BUCK_IN",  "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BUCK_12V_IN", 25.0, 35.0, 270),
    ("J_BAT",      "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "BAT_12V_IN", 25.0, 52.0, 270),
    ("J_PV",       "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "PV_20W_IN", 25.0, 69.0, 270),

    # 2. 2x INA219 HEADERS (HORIZONTAL: rot=90)
    ("J_INA1", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_PV",  25.0, 80.0, 90),
    ("J_INA2", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", "INA219_BAT", 46.0, 80.0, 90),

    # 3. MOTOR DRIVERS & JST-XH 4-PIN CONNECTORS
    ("DRV1_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_L", 56.0, 20.0, 0),
    ("DRV1_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M1_R", 71.24, 20.0, 0),
    ("C1",     "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_50V", 78.0, 12.0, 90),
    ("J_MOT1", "Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "MOTOR1_AZ_XH4P", 60.0, 12.0, 0),

    ("DRV2_L", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_L", 94.0, 20.0, 0),
    ("DRV2_R", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "TMC2208_M2_R", 109.24, 20.0, 0),
    ("C2",     "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "100uF_50V", 116.0, 12.0, 90),
    ("J_MOT2", "Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "MOTOR2_EL_XH4P", 98.0, 12.0, 0),

    # 4. BOTTOM 4 LM393 LDR HEADERS + DHT11
    ("J_LDR_TL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TL", 67.0, 98.5, 90),
    ("J_LDR_TR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_TR", 83.0, 98.5, 90),
    ("J_LDR_BL", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BL", 99.0, 98.5, 90),
    ("J_LDR_BR", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "LDR_BR", 115.0, 98.5, 90),
    ("J_DHT11",  "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "DHT11", 129.5, 92.0, 0),
    ("R_DHT",    "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "4.7k", 136.0, 84.0, 90),

    # 5. RIGHT SIDE PERIPHERALS:
    ("SW_RST",  "Button_Switch_THT", "SW_PUSH_6mm", "SAFE_RST", 125.0, 18.0, 0),
    ("J_TFT",   "Connector_PinHeader_2.54mm", "PinHeader_1x14_P2.54mm_Vertical", "ILI9341_TOUCH", 131.0, 48.0, 0),
    ("R_RST",   "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "10k", 136.0, 71.0, 90),

    # 6. NEW RELAY MODULE, 12V FAN, E-STOP & POWER LED
    ("J_RELAY_OUT", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", "RELAY_12V_OUT", 46.0, 25.0, 270),
    ("J_FAN",       "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "FAN_12V_OUT", 46.0, 45.0, 270),
    ("J_RELAY_IN",  "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "RELAY_5V_IN", 46.0, 62.0, 90),

    ("J_ESTOP",     "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "ESTOP_BTN", 125.0, 32.0, 0),
    ("R_ESTOP",     "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "10k", 118.0, 32.0, 90),

    ("R_PWR",       "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "330", 118.0, 71.0, 90),
    ("J_LED_PWR",   "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "POWER_LED", 125.0, 71.0, 0),
]

board = pcbnew.BOARD()
loaded = []
for ref, lib, fp_name, val, px, py, rot in components_placement:
    pretty = os.path.join(footprints_base, lib + ".pretty")
    fp = pcbnew.FootprintLoad(pretty, fp_name)
    if not fp:
        print(f"FAILED to load {ref}: {lib}/{fp_name}")
    else:
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        loaded.append((ref, fp))

print(f"Successfully loaded and placed {len(loaded)} footprints!")
