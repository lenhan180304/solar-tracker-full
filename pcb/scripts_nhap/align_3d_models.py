import pcbnew
import os

test_pcb = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\scratch_3d_test2.kicad_pcb"
board = pcbnew.LoadBoard(r"C:\Users\Admin\Downloads\vemachpcb\machpcb\machpcb.kicad_pcb")
models_dir = r"C:\Users\Admin\Downloads\vemachpcb\machpcb\3d_models"

def set_model(fp, filename, offset=(0,0,0), scale=(1,1,1), rotate=(0,0,0)):
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = filename
    m.m_Offset = pcbnew.VECTOR3D(offset[0], offset[1], offset[2])
    m.m_Scale = pcbnew.VECTOR3D(scale[0], scale[1], scale[2])
    m.m_Rotation = pcbnew.VECTOR3D(rotate[0], rotate[1], rotate[2])
    fp.Models().clear()
    fp.Models().push_back(m)

# 1. ESP32 on U1
u1 = board.FindFootprintByReference("U1")
if u1:
    esp_path = os.path.join(models_dir, "ESP32-38pin.step")
    # ESP32 center is (80.0, 66.0).
    # Model before rotation: length 51mm along X, width 28mm along Y.
    # When rotated Z=90, length is along Y, width along X.
    # Row spacing was 22.86mm along Y (now along X). Scale X by 25.4/22.86 = 1.1111
    # Offset Z = 3.5mm so pins go into the PCB holes.
    set_model(u1, esp_path, offset=(0, 0, 3.5), scale=(1.1111, 1.0, 1.0), rotate=(0, 0, 90))

# 2. INA219 on J_INA1 and J_INA2
ina_path = os.path.join(models_dir, "INA219.step")
for ref in ["J_INA1", "J_INA2"]:
    fp = board.FindFootprintByReference(ref)
    if fp:
        # Header is horizontal at Y=80. Module extends upwards towards Y=60.
        # Let's test offset and rotation
        set_model(fp, ina_path, offset=(6.35, -10.0, 3.0), scale=(1, 1, 1), rotate=(0, 0, 0))

# 3. TMC2208 on DRV1_L and DRV2_L
tmc_path = os.path.join(models_dir, "TMC2208.step")
for ref, r_pair in [("DRV1_L", "DRV1_R"), ("DRV2_L", "DRV2_R")]:
    fp = board.FindFootprintByReference(ref)
    if fp:
        # Center of driver is between L and R headers: (10.16 / 2 = 5.08mm to the right in X, and midway in Y)
        # Pitch is 2.54mm, 8 pins = 17.78mm length.
        set_model(fp, tmc_path, offset=(7.62, 8.89, 3.5), scale=(1, 1, 1), rotate=(0, 0, 90))

# 4. DHT11 on J_DHT11
dht_step = r"D:\kicad\share\kicad\3dmodels\Sensor.3dshapes\Aosong_DHT11_5.5x12.0_P2.54mm.step"
j_dht = board.FindFootprintByReference("J_DHT11")
if j_dht and os.path.exists(dht_step):
    set_model(j_dht, dht_step, offset=(0, 0, 0), scale=(1, 1, 1), rotate=(0, 0, 0))

board.Save(test_pcb)
print("Saved scratch_3d_test2.kicad_pcb")
