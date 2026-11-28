"""Dong goi ban 3 (khong oc vit): 3MF 2 chi tiet (PETG, dau 0.4, khong support), anh xem truoc, trang xem 3D
co thanh keo chinh chieu cao theo nac. Chay sau tao_gia_cong_tac_v3.py:  python dong_goi_v3.py
"""
import base64
import os
import zipfile
import numpy as np
import trimesh
import tao_gia_cong_tac_v3 as G

HERE = os.path.dirname(os.path.abspath(__file__))
SET = {
    'layer_height': '0.2', 'wall_loops': '6', 'top_shell_layers': '6', 'bottom_shell_layers': '6',
    'sparse_infill_density': '100%', 'sparse_infill_pattern': 'gyroid', 'line_width': '0.45',
    'outer_wall_line_width': '0.45', 'inner_wall_line_width': '0.45', 'outer_wall_speed': '45',
    'enable_support': '0', 'brim_type': 'outer_only', 'brim_width': '3', 'seam_position': 'back',
}
PARTS = [('de_cot_rang', 'de_cot_rang_in.stl', (85, 110)), ('con_truot_khay', 'con_truot_khay_in.stl', (140, 110))]


def write_3mf(out):
    objs, items, cfg = [], [], []
    for i, (name, f, (x, y)) in enumerate(PARTS, start=1):
        tm = trimesh.load(os.path.join(HERE, f))
        v = '\n'.join('     <vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(p) for p in tm.vertices)
        t = '\n'.join('     <triangle v1="%d" v2="%d" v3="%d"/>' % tuple(q) for q in tm.faces)
        objs.append(f'  <object id="{i}" type="model">\n   <mesh>\n    <vertices>\n{v}\n    </vertices>\n    <triangles>\n{t}\n    </triangles>\n   </mesh>\n  </object>')
        items.append(f'  <item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0" printable="1"/>')
        meta = '\n'.join(f'    <metadata key="{k}" value="{v}"/>' for k, v in SET.items())
        cfg.append(f'  <object id="{i}">\n    <metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="1"/>\n{meta}\n'
                   f'    <part id="1" subtype="normal_part">\n      <metadata key="name" value="{name}"/>\n'
                   f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n    </part>\n  </object>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">\n'
             ' <metadata name="Application">OrcaSlicer-2.5.0</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
             ' <resources>\n' + '\n'.join(objs) + '\n </resources>\n <build>\n' + '\n'.join(items) + '\n </build>\n</model>\n')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
          ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
          ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
          ' <Default Extension="config" ContentType="text/xml"/>\n</Types>\n')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct); z.writestr('_rels/.rels', rels)
        z.writestr('3D/3dmodel.model', model)
        z.writestr('Metadata/model_settings.config', '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + '\n'.join(cfg) + '\n</config>\n')
    print('3MF:', out)


def switch_mesh():
    sw = trimesh.creation.box(extents=[G.SW_W, G.SW_T, G.SW_L])
    sw.apply_translation([0, (G.SW_Y0 + G.SW_Y1) / 2, G.SW_Z0 + G.SW_L / 2])
    return sw


def main():
    write_3mf(os.path.join(HERE, 'gia_cong_tac_v3_PETG_0.4.3mf'))
    clip = trimesh.load(os.path.join(HERE, 'de_cot_rang_lap.stl'))
    slider = trimesh.load(os.path.join(HERE, 'con_truot_khay_lap.stl'))
    rail = trimesh.creation.box(extents=[20, 80, 20]); rail.apply_translation([0, 0, -10])
    sw = switch_mesh()
    # ---- anh xem truoc ----
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    L = np.array([0.45, 0.35, 0.82]); L /= np.linalg.norm(L)

    def add(ax, m, rgb, z, off=(0, 0, 0)):
        sh = np.clip(m.face_normals @ L, 0, 1) * 0.65 + 0.35
        ax.add_collection3d(Poly3DCollection(m.triangles + np.array(off), facecolors=np.c_[sh * rgb[0], sh * rgb[1], sh * rgb[2]], edgecolor='none', zorder=z))
    fig = plt.figure(figsize=(14, 6))
    for k, h in enumerate((0.0, 20.0)):
        ax = fig.add_subplot(1, 3, k + 1, projection='3d', computed_zorder=False)
        dz = G.KTOP_T + h
        add(ax, rail, (0.66, 0.69, 0.73), 1); add(ax, clip, (0.22, 0.26, 0.32), 2)
        add(ax, slider, (0.16, 0.36, 0.62), 3, (0, 0, dz)); add(ax, sw, (0.08, 0.08, 0.09), 4, (0, 0, dz))
        ax.set_xlim(-35, 35); ax.set_ylim(-35, 35); ax.set_zlim(-20, 75); ax.set_box_aspect((70, 70, 95), zoom=1.2)
        ax.view_init(18, 40); ax.set_axis_off(); ax.set_title('Lap: nang %d mm' % h)
    ax = fig.add_subplot(1, 3, 3, projection='3d', computed_zorder=False)
    a = trimesh.load(os.path.join(HERE, 'de_cot_rang_in.stl')); b = trimesh.load(os.path.join(HERE, 'con_truot_khay_in.stl'))
    add(ax, a, (0.22, 0.26, 0.32), 1, (-25, 0, 0)); add(ax, b, (0.16, 0.36, 0.62), 2, (35, 0, 0))
    ax.set_xlim(-70, 60); ax.set_ylim(-65, 65); ax.set_zlim(0, 40); ax.set_box_aspect((130, 130, 40), zoom=1.3)
    ax.view_init(35, -60); ax.set_axis_off(); ax.set_title('Tu the in (khong support)')
    plt.tight_layout(); plt.savefig(os.path.join(HERE, 'xem_truoc.png'), dpi=100)
    # ---- trang xem 3D co thanh chinh chieu cao ----
    def b64(m):
        return base64.b64encode(trimesh.exchange.stl.export_stl(m)).decode()
    steps = int(round(G.TRAVEL / G.PITCH))
    html = HTML.replace('__RAIL__', b64(rail)).replace('__CLIP__', b64(clip)).replace('__SLIDER__', b64(slider)) \
        .replace('__SW__', b64(sw)).replace('__KTOP__', str(G.KTOP_T + G.GAP0)).replace('__PITCH__', str(G.PITCH)).replace('__STEPS__', str(steps))
    open(os.path.join(HERE, 'xem_3d.html'), 'w', encoding='utf-8').write(html)
    print('xong: xem_truoc.png, xem_3d.html | so nac:', steps + 1)


HTML = '''<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gia cong tac v3 - xem 3D</title>
<style>html,body{margin:0;height:100%;background:#1b2230;color:#e6ebf2;font:14px system-ui,sans-serif;overflow:hidden}
#info{position:fixed;left:16px;top:12px;line-height:1.55;background:rgba(0,0,0,.4);padding:10px 14px;border-radius:8px;max-width:min(560px,calc(100vw - 60px))}
#info b{font-size:15px} input[type=range]{width:220px;vertical-align:middle} .k{color:#9fb3cc}</style>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
</head><body><div id="info"><b>Giá công tắc hành trình – bản 3: công tắc KHÔNG CẦN ỐC, chỉnh chiều cao</b><br>
<span class="k">Xám:</span> đế (2 vít M5 + đai ốc T) + cột răng · <span class="k">Xanh:</span> con trượt + khay · <span class="k">Đen:</span> công tắc<br>
Chiều cao: <input id="h" type="range" min="0" max="__STEPS__" step="1" value="4"> <span id="hv"></span><br>
<span class="k">Kéo chuột trái: xoay · cuộn: phóng to · chuột phải: dời</span></div>
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
const r=new THREE.WebGLRenderer({antialias:true}); r.setPixelRatio(devicePixelRatio); r.setSize(innerWidth,innerHeight); document.body.appendChild(r.domElement);
const s=new THREE.Scene(); s.background=new THREE.Color(0x1b2230);
const c=new THREE.PerspectiveCamera(38,innerWidth/innerHeight,1,2000); c.position.set(95,120,85); c.up.set(0,0,1);
const o=new OrbitControls(c,r.domElement); o.target.set(0,0,22); o.update();
s.add(new THREE.HemisphereLight(0xffffff,0x334455,1.1)); const d=new THREE.DirectionalLight(0xffffff,1.5); d.position.set(80,100,140); s.add(d);
const L=new STLLoader(); const mk=(b,col,rough=.55,met=.05)=>{const g=L.parse(Uint8Array.from(atob(b),ch=>ch.charCodeAt(0)).buffer); g.computeVertexNormals(); const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:col,roughness:rough,metalness:met})); s.add(m); return m;};
mk("__RAIL__",0xb8bec7,.35,.7); mk("__CLIP__",0x3a3f47);
const slider=mk("__SLIDER__",0x2f6fb5); const sw=mk("__SW__",0x141416);
const KTOP=__KTOP__, P=__PITCH__, hv=document.getElementById('hv'), hi=document.getElementById('h');
const set=()=>{const z=KTOP+P*(+hi.value); slider.position.z=z; sw.position.z=z; hv.textContent='nấc '+hi.value+' – nâng '+(P*hi.value).toFixed(1)+' mm';};
hi.addEventListener('input',set); set();
addEventListener('resize',()=>{c.aspect=innerWidth/innerHeight;c.updateProjectionMatrix();r.setSize(innerWidth,innerHeight)});
(function loop(){requestAnimationFrame(loop);o.update();r.render(s,c)})();
</script></body></html>'''

if __name__ == '__main__':
    main()
