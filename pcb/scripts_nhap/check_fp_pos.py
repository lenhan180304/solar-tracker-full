import pcbnew
import os

board = pcbnew.LoadBoard(r"C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_pcb")
models_dir = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\3d_models"

esp_step = os.path.join(models_dir, "ESP32-38pin.step")
ina_step = os.path.join(models_dir, "INA219.step")
tft_step = os.path.join(models_dir, "TFT_ILI9341.step")
tmc_step = os.path.join(models_dir, "TMC2208.step")

for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref == "U1":
        print(f"U1 pos: {fp.GetPosition().x/1e6}, {fp.GetPosition().y/1e6}")
    elif ref in ["J_INA1", "J_INA2"]:
        print(f"{ref} pos: {fp.GetPosition().x/1e6}, {fp.GetPosition().y/1e6}")
