"""N9 publish: SRC is argv[3] (the repo editable 3MF); only plate 1 G-code/md5 dropped, other members kept. Replace P1 Fuselage-1..4 meshes in the published N6 project (k13 reopened.3mf) and keep every setting.
usage: n8_3mf.py STLDIR OUT.3mf [--no-blocker]   (N8: adds P1-Blocker-APU support blocker, body box X 281.20-282.70 |Y|<=1.50 Z 31.30-34.60)   (STLs in bed coordinates, same as repo stl/Fuselage-*.stl)"""
import sys, re, zipfile, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from t1_common import read_stl
SRC = Path(sys.argv[3])
stl, out = Path(sys.argv[1]), Path(sys.argv[2]); BLOCK = "--no-blocker" not in sys.argv
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/scripts")
from t1_common import RZ
zi = zipfile.ZipFile(SRC)
top = zi.read("3D/3dmodel.model").decode()
tr = {}
for m in re.finditer(r'<component p:path="/3D/Objects/object_1.model" objectid="(\d)"[^>]*transform="([^"]*)"', top):
    tr[int(m.group(1))] = np.array(m.group(2).split()[9:12], float)
obj = zi.read("3D/Objects/object_1.model").decode()
cfg = zi.read("Metadata/model_settings.config").decode()
def mesh_xml(tri, t):
    v, inv = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True); f = inv.reshape(-1, 3)
    v = v.astype(np.float64)-t
    vs = "".join('     <vertex x="%.9g" y="%.9g" z="%.9g"/>\n' % tuple(p) for p in v)
    fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(q) for q in f)
    return "   <mesh>\n    <vertices>\n"+vs+"    </vertices>\n    <triangles>\n"+fs+"    </triangles>\n   </mesh>\n", len(f)
counts = {}
for i in (1, 2, 3, 4):
    tri = read_stl(stl/("Fuselage-%d.stl" % i))
    xml, nf = mesh_xml(tri, tr[i]); counts[i] = nf
    pat = re.compile(r'(<object id="%d" [^>]*>\n)   <mesh>.*?</mesh>\n' % i, re.S)
    obj, n = pat.subn(lambda m: m.group(1)+xml, obj, count=1); assert n == 1, i
for i in (1, 2, 3, 4):
    cfg, n = re.subn(r'(<metadata key="source_file" value="P1-Fuselage-%d.stl"/>.*?<mesh_stat face_count=")\d+' % i,
                     lambda m: m.group(1)+str(counts[i]), cfg, count=1, flags=re.S); assert n == 1
old = re.search(r'<object id="8">.*?<metadata face_count="(\d+)"/>', cfg, re.S)
tot = int(old.group(1))-sum(int(x) for x in re.findall(r'P1-Fuselage-\d.stl"/>.*?<mesh_stat face_count="(\d+)"', zi.read("Metadata/model_settings.config").decode(), re.S)[:4])+sum(counts.values())
cfg = cfg[:old.start(1)]+str(tot)+cfg[old.end(1):]
if BLOCK:
    import itertools
    c = np.array(list(itertools.product((281.20, 282.70), (-1.50, 1.50), (31.30, 34.60))))@RZ      # body -> bed
    t = c.mean(0); v = c-t
    # 12 triangles, outward (verified by signed volume below)
    F = [[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]
    vol = sum(np.dot(v[a], np.cross(v[b], v[cc])) for a, b, cc in F)/6
    if vol < 0: F = [[a, cc, b] for a, b, cc in F]
    vs = "".join('     <vertex x="%.9g" y="%.9g" z="%.9g"/>\n' % tuple(p) for p in v)
    fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(q) for q in F)
    obj = obj.replace("</resources>", '  <object id="99" p:UUID="00010063-81cb-4c03-9d28-80fed5dfa1dc" type="other">\n   <mesh>\n    <vertices>\n'+vs+"    </vertices>\n    <triangles>\n"+fs+"    </triangles>\n   </mesh>\n  </object>\n </resources>", 1)
    assert 'id="99"' in obj
    tt = "%.9g %.9g %.9g" % tuple(t)
    top = top.replace('objectid="7" p:UUID="00010006-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 14.3938666 14.3938666 17.4130001"/>',
        'objectid="7" p:UUID="00010006-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 14.3938666 14.3938666 17.4130001"/>\n    <component p:path="/3D/Objects/object_1.model" objectid="99" p:UUID="00010063-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 '+tt+'"/>', 1)
    assert 'objectid="99"' in top
    part = ('    <part id="99" subtype="support_blocker" uuid="5d1b8a0e-8e1f-4c55-9a3e-2b7f0a380c99">\n      <metadata key="name" value="P1-Blocker-APU"/>\n'
            '      <metadata key="matrix" value="1 0 0 %.9g 0 1 0 %.9g 0 0 1 %.9g 0 0 0 1"/>\n' % tuple(3*t) +
            '      <metadata key="source_file" value="P1-Blocker-APU.stl"/>\n      <metadata key="source_object_id" value="99"/>\n      <metadata key="source_volume_id" value="0"/>\n'
            '      <metadata key="source_offset_x" value="%.9g"/>\n      <metadata key="source_offset_y" value="%.9g"/>\n      <metadata key="source_offset_z" value="%.9g"/>\n' % tuple(t) +
            '      <metadata key="extruder" value="1"/>\n      <mesh_stat face_count="12" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n')
    i = cfg.index('<metadata key="name" value="P1-Blocker-N_1"/>'); j = cfg.index("</part>", i)+len("</part>\n")
    cfg = cfg[:j]+part+cfg[j:]
    print("APU blocker bed centre", np.round(t, 4), "vol", round(abs(vol), 4))
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        n = it.filename
        if n == "Metadata/plate_1.gcode.md5" or n == "Metadata/plate_1.gcode": continue
        data = top.encode() if n == "3D/3dmodel.model" else obj.encode() if n == "3D/Objects/object_1.model" else cfg.encode() if n == "Metadata/model_settings.config" else zi.read(n)
        zo.writestr(it, data)
print("3MF", out, "faces", counts, "object total", tot)
