"""Dong goi khoa_truc_8mm_2040_v2.stl thanh file 3MF (dinh dang OrcaSlicer / Anycubic Slicer Next)
co san thong so in rieng cho chi tiet (per-object): PETG, dau 0.4, in dac, 6 vong thanh.
Chi tiet dat NAM (truc ong song song ban in) de lop in chay doc theo ong.
Chay: python tao_3mf.py   -> khoa_truc_8mm_2040_v2_PETG_0.4.3mf
"""
import os
import zipfile
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, 'khoa_truc_8mm_2040_v2_nam_in.stl')   # ban NAM DE IN
OUT = os.path.join(HERE, 'khoa_truc_8mm_2040_v2_PETG_0.4.3mf')
NAME = 'khoa_truc_8mm_2040_v2'

# Thong so in gan vao chi tiet (ten khoa cua OrcaSlicer / Anycubic Slicer Next)
OBJ_SETTINGS = {
    'layer_height': '0.2',
    'wall_loops': '6',                    # 6 vong thanh x 0.45 = 2.7 mm moi ben -> gan 5.4 mm dac kin
    'top_shell_layers': '6',
    'bottom_shell_layers': '6',
    'sparse_infill_density': '100%',      # in dac
    'sparse_infill_pattern': 'gyroid',
    'line_width': '0.45',
    'outer_wall_line_width': '0.45',
    'inner_wall_line_width': '0.45',
    'sparse_infill_line_width': '0.45',
    'internal_solid_infill_line_width': '0.45',
    'top_surface_line_width': '0.42',
    'outer_wall_speed': '45',
    'inner_wall_speed': '60',
    'sparse_infill_speed': '80',
    'internal_solid_infill_speed': '80',
    'wall_sequence': 'inner wall/outer wall',
    'enable_support': '1',                # in nam: ong cach ban ~8 mm -> can support cay, chi bam tu ban in
    'support_type': 'tree(auto)',
    'support_on_build_plate_only': '1',
    'support_threshold_angle': '40',
    'brim_type': 'outer_only',
    'brim_width': '6',                     # chan tua chi la mep mat bich 44 x 12 mm -> brim rong chong do
    'seam_position': 'back',
}


def model_xml(tm):
    v = '\n'.join('     <vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(p) for p in tm.vertices)
    t = '\n'.join('     <triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in tm.faces)
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">
 <metadata name="Application">OrcaSlicer-2.5.0</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Title">Khoa truc 8mm 2040 v2 (PETG, dau 0.4)</metadata>
 <resources>
  <object id="1" type="model">
   <mesh>
    <vertices>
{v}
    </vertices>
    <triangles>
{t}
    </triangles>
   </mesh>
  </object>
 </resources>
 <build>
  <item objectid="1" transform="1 0 0 0 1 0 0 0 1 110 110 0" printable="1"/>
 </build>
</model>
'''


def settings_xml(nfaces):
    meta = '\n'.join(f'    <metadata key="{k}" value="{v}"/>' for k, v in OBJ_SETTINGS.items())
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="1">
    <metadata key="name" value="{NAME}"/>
    <metadata key="extruder" value="1"/>
{meta}
    <part id="1" subtype="normal_part">
      <metadata key="name" value="{NAME}"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{nfaces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
</config>
'''


CT = '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="config" ContentType="text/xml"/>
</Types>
'''
RELS = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
'''


def main():
    tm = trimesh.load(STL)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', CT)
        z.writestr('_rels/.rels', RELS)
        z.writestr('3D/3dmodel.model', model_xml(tm))
        z.writestr('Metadata/model_settings.config', settings_xml(len(tm.faces)))
    print('3MF:', OUT)


if __name__ == '__main__':
    main()
