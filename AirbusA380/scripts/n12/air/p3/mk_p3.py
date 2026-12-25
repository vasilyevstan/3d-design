"""N12 R4: switch only the detached exposed starter (white slot 1 -> charcoal slot 2) in the N11 P3 editable 3MF.
Geometry unchanged: the white nacelle mesh part "-1" of each engine is split into its connected components; the component
within r 0.75 of the starter axis with z in [0, 2.600] becomes a new part (same object, extruder 2). Everything else is
byte-for-byte the N11 project (same object settings, same process settings).
usage: mk_p3.py IN.3mf OUT.3mf [--revert ENGINE]   (--revert: control, leave that engine's starter white but still split)
"""
import sys, re, zipfile, uuid, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

src, dst = sys.argv[1], sys.argv[2]
revert = sys.argv[sys.argv.index("--revert") + 1] if "--revert" in sys.argv else None
z = zipfile.ZipFile(src)
files = {n: z.read(n) for n in z.namelist()}
obj = files["3D/Objects/object_1.model"].decode()
top = files["3D/3dmodel.model"].decode()
cfg = files["Metadata/model_settings.config"].decode()

ENG = {}  # engine name -> (top object id, white mesh objectid)
for m in re.finditer(r'<object id="(\d+)">\s*<metadata key="name" value="(GP7270-[A-Za-z]+)"/>(.*?)</object>', cfg, re.S):
    oid, nm, body = m.groups()
    for p in re.finditer(r'<part id="(\d+)" subtype="normal_part">\s*<metadata key="name" value="([^"]+)"/>', body):
        if p.group(2).endswith("-1_1"): ENG[nm] = (oid, int(p.group(1)))
assert len(ENG) == 4, ENG

next_id = max(int(i) for i in re.findall(r'<object id="(\d+)"', obj)) + 1
rec = {}
for nm, (oid, mid) in sorted(ENG.items()):
    m = re.search(r'(<object id="%d" p:UUID="[^"]+" type="model">\s*<mesh>\s*<vertices>)(.*?)(</vertices>\s*<triangles>)(.*?)(</triangles>\s*</mesh>\s*</object>)' % mid, obj, re.S)
    V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', m.group(2)), float)
    T = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"[^/]*/>', m.group(4)), int)
    tri_lines = re.findall(r'<triangle [^/]*/>', m.group(4))
    assert len(tri_lines) == len(T)
    n = len(V); e = np.r_[T[:, [0, 1]], T[:, [1, 2]]]
    nc, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    cand = []
    for c in range(nc):
        vv = V[lab == c]
        if vv[:, 2].min() > -1e-3 and vv[:, 2].max() < 2.6 + 1e-3:
            cx, cy = vv[:, 0].mean(), vv[:, 1].mean(); r = np.hypot(vv[:, 0] - cx, vv[:, 1] - cy).max()
            if r < 0.75: cand.append((c, r, vv[:, 2].min(), vv[:, 2].max(), cx, cy))
    assert len(cand) == 1, (nm, nc, cand)
    c = cand[0][0]
    tl = lab[T[:, 0]]
    keepT, stT = T[tl != c], T[tl == c]
    def mesh(Tsub):
        used = np.unique(Tsub); remap = -np.ones(n, int); remap[used] = np.arange(len(used))
        vx = "".join('\n     <vertex x="%s" y="%s" z="%s"/>' % tuple(s) for s in np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', m.group(2)))[used])
        tx = "".join('\n     <triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in remap[Tsub])
        return vx + "\n    ", tx + "\n    "
    vr, tr = mesh(keepT); vs, ts = mesh(stT)
    obj = obj.replace(m.group(0), m.group(1) + vr + m.group(3) + tr + m.group(5))
    sid = next_id; next_id += 1
    new = '  <object id="%d" p:UUID="%s" type="model">\n   <mesh>\n    <vertices>%s</vertices>\n    <triangles>%s</triangles>\n   </mesh>\n  </object>\n' % (sid, uuid.uuid4(), vs, ts)
    obj = obj.replace(" </resources>", new + " </resources>", 1)
    # top-level component
    tm = re.search(r'(<object id="%s" p:UUID="[^"]+" type="model">\s*<components>.*?)(\s*</components>)' % oid, top, re.S)
    comp = '\n    <component p:path="/3D/Objects/object_1.model" objectid="%d" p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>' % (sid, uuid.uuid4())
    top = top.replace(tm.group(0), tm.group(1) + comp + tm.group(2))
    ext = "1" if nm.endswith(revert or "@@") else "2"
    cm = re.search(r'(<object id="%s">.*?)(\n  </object>)' % oid, cfg, re.S)
    part = ('\n    <part id="%d" subtype="normal_part">\n      <metadata key="name" value="P3-%s-starter"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
            '      <metadata key="source_file" value="P3-%s-starter.stl"/>\n      <metadata key="source_object_id" value="0"/>\n      <metadata key="source_volume_id" value="0"/>\n'
            '      <metadata key="extruder" value="%s"/>\n      <mesh_stat face_count="%d" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>') % (sid, nm, nm, ext, len(stT))
    cfg = cfg.replace(cm.group(0), cm.group(1) + part + cm.group(2))
    rec[nm] = dict(object=oid, white_mesh=mid, starter_mesh=sid, extruder=int(ext), components=int(nc), starter_tris=int(len(stT)), rest_tris=int(len(keepT)),
                   r=round(cand[0][1], 4), z=[round(cand[0][2], 4), round(cand[0][3], 4)], centre_local=[round(cand[0][4], 4), round(cand[0][5], 4)])
    print("STARTER %s: object %s mesh %d -> starter part %d (extruder %s), %d/%d tris, r %.4f z %.3f..%.3f" % (nm, oid, mid, sid, ext, len(stT), len(T), cand[0][1], cand[0][2], cand[0][3]))

files["3D/Objects/object_1.model"] = obj.encode(); files["3D/3dmodel.model"] = top.encode(); files["Metadata/model_settings.config"] = cfg.encode()
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as o:
    for nme in z.namelist(): o.writestr(nme, files[nme])
json.dump(rec, open(dst + ".starter.json", "w"), indent=1)
