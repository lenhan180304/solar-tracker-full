"""Gan model 3D thuc te vao machpcb.kicad_pcb (CHI doi model 3D, khong doi footprint / pad / duong mach).
Chay: python gan_model_3d.py   (doc va ghi lai chinh machpcb.kicad_pcb, giu nguyen moi chinh sua; chay lai nhieu lan van dung)
Truoc khi ghi, ban hien tai duoc sao luu thanh machpcb_truoc_gan_3d.kicad_pcb. Dong trinh sua PCB trong KiCad truoc khi chay.
Offset model tinh bang mm trong he 3D cua KiCad (Y huong len tren = nguoc truc Y cua PCB).
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
# mac dinh: machpcb.kicad_pcb canh thu muc 3d; co the truyen duong dan file PCB khac
SRC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, '..', 'machpcb.kicad_pcb')
BAK = os.path.join(os.path.dirname(SRC), 'machpcb_truoc_gan_3d.kicad_pcb')
DST = SRC
LIB = '${KICAD10_3DMODEL_DIR}'
PRJ = '${KIPRJMOD}/3d'


def sock(n):
    return '%s/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x%02d_P2.54mm_Vertical.step' % (LIB, n)


XH_H = LIB + '/Connector_JST.3dshapes/JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal.step'   # motor: XH cong
XH_V = LIB + '/Connector_JST.3dshapes/JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical.step'     # LDR: XH thang
XH_ROT_MOT = (0, 0, 180)      # chinh theo anh render: lo cam huong ra mep tren mach
XH_OFF_MOT = (7.5, 0, 0)
XH_ROT_LDR = (0, 0, 90)       # chan theo hang pad cua footprint (xoay 90)
XH_OFF_LDR = (0, 0, 0)
KF_ROT = (0, 0, 0)           # lo luon day huong ra mep trai mach

# ref -> danh sach (duong dan, offset xyz, rotate xyz)
CFG = {
    'U1': [(sock(19), (-12.7, 22.86, 0), (0, 0, 0)), (sock(19), (12.7, 22.86, 0), (0, 0, 0)),
           (PRJ + '/esp32_devkit_38p.wrl', (0, 0, 0), (0, 0, 0))],
    'DRV1_L': [(sock(8), (0, 0, 0), (0, 0, 0)), (PRJ + '/tmc2208_heatsink.wrl', (6.62, -8.89, 0), (0, 0, 0))],
    'DRV1_R': [(sock(8), (0, 0, 0), (0, 0, 0))],
    'DRV2_L': [(sock(8), (0, 0, 0), (0, 0, 0)), (PRJ + '/tmc2208_heatsink.wrl', (6.62, -8.89, 0), (0, 0, 0))],
    'DRV2_R': [(sock(8), (0, 0, 0), (0, 0, 0))],
    'J_INA1': [(sock(6), (0, 0, 0), (0, 0, 0)), (PRJ + '/ina219_module.wrl', (0, 0, 0), (0, 0, 0))],
    'J_INA2': [(sock(6), (0, 0, 0), (0, 0, 0)), (PRJ + '/ina219_module.wrl', (0, 0, 0), (0, 0, 0))],
    'J_DHT11': [(sock(3), (0, 0, 0), (0, 0, 0)), (PRJ + '/dht11_module.wrl', (0, 0, 0), (0, 0, 0))],
    'J_TFT': [(sock(14), (0, 0, 0), (0, 0, 0))],
    'J_LED_PWR': [(PRJ + '/led_5mm_xanh.wrl', (0, 0, 0), (0, 0, 0))],
    'J_MOT1': [(XH_H, XH_OFF_MOT, XH_ROT_MOT)],
    'J_MOT2': [(XH_H, XH_OFF_MOT, XH_ROT_MOT)],
    'J_LDR_TL': [(XH_V, XH_OFF_LDR, XH_ROT_LDR)],
    'J_LDR_TR': [(XH_V, XH_OFF_LDR, XH_ROT_LDR)],
    'J_LDR_BL': [(XH_V, XH_OFF_LDR, XH_ROT_LDR)],
    'J_LDR_BR': [(XH_V, XH_OFF_LDR, XH_ROT_LDR)],
    'J_MPPT': [(PRJ + '/kf508_2p_plugin.wrl', (0, 0, 0), KF_ROT)],
    'J_RELAY': [(PRJ + '/kf508_3p_plugin.wrl', (0, 0, 0), KF_ROT)],
}


def model_txt(path, off, rot):
    f = lambda v: ' '.join(('%g' % x) for x in v)
    return ('\t\t(model "%s"\n\t\t\t(offset\n\t\t\t\t(xyz %s)\n\t\t\t)\n\t\t\t(scale\n\t\t\t\t(xyz 1 1 1)\n\t\t\t)\n'
            '\t\t\t(rotate\n\t\t\t\t(xyz %s)\n\t\t\t)\n\t\t)\n') % (path, f(off), f(rot))


def main():
    s = open(SRC, encoding='utf-8', newline='').read().replace('\r\n', '\n')
    open(BAK, 'w', encoding='utf-8', newline='\r\n').write(s)
    starts = [m.start() for m in re.finditer(r'\n\t\(footprint ', s)]
    out, last, done = [], 0, set()
    for i, a in enumerate(starts):
        b = starts[i + 1] if i + 1 < len(starts) else None
        if b is None:                      # footprint cuoi: ket thuc o dong "\n\t)" dau tien sau no
            b = s.index('\n\t)', a) + 3
        blk = s[a:b]
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
        if ref in CFG:
            blk = re.sub(r'\t\t\(model "[^"]*"\n.*?\n\t\t\)\n', '', blk, flags=re.S)
            end = blk.rstrip().rfind('\n\t)')
            blk = blk[:end + 1] + ''.join(model_txt(*m) for m in CFG[ref]) + blk[end + 1:]
            done.add(ref)
        out.append(s[last:a]); out.append(blk); last = b
    out.append(s[last:])
    missing = set(CFG) - done
    if missing:
        raise SystemExit('khong tim thay: %s' % missing)
    open(DST, 'w', encoding='utf-8', newline='\r\n').write(''.join(out))   # giu kieu xuong dong CRLF nhu file goc
    print('da gan model 3D cho %d linh kien' % len(done))


if __name__ == '__main__':
    main()
