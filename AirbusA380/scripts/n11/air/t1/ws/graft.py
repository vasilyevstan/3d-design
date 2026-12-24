"""W-SKIN v7 fallback F-a (S3/N11-lead-fixes.md C05-WSKIN-2): stab graft.  Start from the N10 pack stabiliser meshes (n10re P2 staging,
objects 5 / 7), cut ONLY the T5/T6 cutters (tail_detail.stab_lines, recomputed on the N10 mesh in the body frame via the run8 ICP pose),
and write the result into the N10 staging.  Every N10 triangle that the boolean does not touch keeps its N10 vertex text verbatim
(output vertices within SNAP of an N10 vertex take the N10 text).  Reports the verbatim share of N10 triangles outside the T5/T6 zones
(ZM 1.0 = farther than 1.0 mm from the cutter).
usage: graft.py N10P2.3mf plates-spec.json OUT.3mf [--notch-w W] [--snap 2e-4]"""
import sys, os, re, json, zipfile, numpy as np, trimesh, manifold3d as M
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../work"))
import tail_detail as TD
from scipy.spatial import cKDTree
src, specf, out = sys.argv[1:4]
SNAP = float(sys.argv[sys.argv.index("--snap") + 1]) if "--snap" in sys.argv else 2e-4
if "--notch-w" in sys.argv: TD.T6_NOTCH_W = float(sys.argv[sys.argv.index("--notch-w") + 1])
spec = json.load(open(specf))["tail_detail"]
T5_SHORT = float(sys.argv[sys.argv.index("--t5-short") + 1]) if "--t5-short" in sys.argv else 0.0   # fallback F-b: T5 ends T5_SHORT mm (path arc) before its tip end
if T5_SHORT > 0:
    _g = TD.groove
    def _groove(name, mesh, pts, ax, wdir, d_nom, d_min, out=0.8, lead=None):
        if not name.startswith("T5"): return _g(name, mesh, pts, ax, wdir, d_nom, d_min, out, lead)
        n0 = len(TD.LINES); _g(name, mesh, pts, ax, wdir, d_nom, d_min, out, lead); del TD.LINES[n0:]
        end = np.array(TD.INFO[name]["+"]["end"]); assert TD.INFO[name]["+"]["end"] == TD.INFO[name]["-"]["end"]
        P = np.asarray(pts, float); ie = int(np.argmin(np.linalg.norm(P[:, :2] - end[:2], axis=1)))
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:ie + 1, :2], axis=0), axis=1))]; arc = arc[-1] - arc   # arc from the original end
        k = int(np.nonzero(arc >= T5_SHORT)[0].max())
        print("F-b %s: original end %s (station %d), shortened end %s (station %d, arc %.3f)" % (name, end.tolist(), ie, P[k].round(3).tolist(), k, arc[k]))
        return _g(name, mesh, P[:k + 1], ax, wdir, d_nom, d_min, out, lead)
    TD.groove = _groove
Z = zipfile.ZipFile(src); top = Z.read("3D/3dmodel.model").decode()
T = {m.group(1): np.array(m.group(2).split(), float) for m in re.finditer(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', top)}
comp = {}
for m in re.finditer(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', top, re.S):
    for c in re.finditer(r'objectid="(\d+)"[^>]*transform="([^"]+)"', m.group(2)):
        ct = np.array(c.group(2).split(), float); assert np.allclose(ct, [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]); comp[c.group(1)] = m.group(1)
PATH = "3D/Objects/object_1.model"; s = Z.read(PATH).decode()
def objre(oid): return re.compile(r'(<object id="%s"[^>]*>\s*<mesh>\s*<vertices>)(.*?)(</vertices>\s*<triangles>)(.*?)(</triangles>)' % oid, re.S)
fc = {}; rep = {}
for oid in ("5", "7"):
    it = T[comp[oid]]; assert np.allclose(it[:9], [1, 0, 0, 0, 1, 0, 0, 0, 1]); tr = it[9:]
    mo = objre(oid).search(s)
    TXA = re.findall(r'(<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>)', mo.group(2)); VA = np.array([t[1:] for t in TXA], float)
    FA = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', mo.group(4)), int)
    W = VA + tr                                                         # world bed
    sgn = None
    for name in ("Stabilizer-L", "Stabilizer-R"):
        R = np.array(spec[name]["R"]); t = np.array(spec[name]["t"])
        b = (W - t) @ R.T
        if (b[:, 1].mean() > 0) == (name.endswith("R")) and abs(b[:, 2].mean() - 42) < 15: sgn = 1 if name.endswith("R") else -1; break
    assert sgn is not None, oid
    bm = trimesh.Trimesh(b, FA, process=False); bm.merge_vertices(digits_vertex=5)
    TD.LINES.clear(); C = TD.stab_lines(bm, sgn)
    # body -> local: local = body @ R + t - tr
    A = np.c_[R.T, t - tr]; Cl = C.transform(A)
    m0 = M.Manifold(M.Mesh(vert_properties=VA.astype(np.float32), tri_verts=FA.astype(np.uint32))); assert m0.status() == M.Error.NoError
    v0 = m0.volume(); m = m0 - Cl
    mm = m.to_mesh(); V = np.asarray(mm.vert_properties)[:, :3].astype(np.float64); F = np.asarray(mm.tri_verts).astype(int)
    dd, ii = cKDTree(VA).query(V); k = dd <= SNAP
    VT = ['     <vertex x="%.6f" y="%.6f" z="%.6f"/>\n' % tuple(v) for v in V]
    for j in np.nonzero(k)[0]: VT[j] = "     " + TXA[ii[j]][0] + "\n"
    # verbatim check: N10 triangles outside the zones (> 1.0 from the cutter) present with identical vertex text
    keyN = {tuple(sorted(TXA[i][0] for i in f)) for f in FA}
    VTs = [x.strip() for x in VT]; keyO = {tuple(sorted(VTs[i] for i in f)) for f in F}
    cm = Cl.to_mesh(); ctm = trimesh.Trimesh(np.asarray(cm.vert_properties)[:, :3], np.asarray(cm.tri_verts), process=False)
    import igl
    cen = VA[FA].mean(1); dz = np.sqrt(igl.point_mesh_squared_distance(cen, ctm.vertices, ctm.faces.astype(np.int64))[0])
    rad = np.linalg.norm(VA[FA] - cen[:, None], axis=2).max(1)
    outside = dz - rad > 1.0
    keep = np.array([tuple(sorted(TXA[i][0] for i in f)) in keyO for f in FA])
    info = {k_: v for k_, v in TD.INFO.items() if k_.startswith(("T5", "T6"))}
    rep[oid] = dict(sgn=sgn, n10_tris=len(FA), out_tris=len(F), vol_delta=round(m.volume() - v0, 4), genus=m.genus(), snapped=int(k.sum()), verts=len(V),
                    outside_zone=int(outside.sum()), outside_verbatim=int((keep & outside).sum()), inside_zone=int((~outside).sum()), inside_verbatim=int((keep & ~outside).sum()),
                    lines={L["item"] + L["side"]: [L["pts"][0], L["pts"][-1], len(L["pts"])] for L in TD.LINES})
    print("GRAFT obj %s (%s): N10 %d tris -> %d; vol delta %.4f genus %d; snapped %d/%d verts; N10 tris outside T5/T6 zones (ZM 1.0) %d, verbatim %d; inside %d (verbatim %d)" % (
        oid, "R" if sgn > 0 else "L", len(FA), len(F), m.volume() - v0, m.genus(), k.sum(), len(V), outside.sum(), (keep & outside).sum(), (~outside).sum(), (keep & ~outside).sum()))
    TF = ['     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(f) for f in F]
    vtxt = "\n" + "".join(VT) + "    "; ttxt = "\n" + "".join(TF) + "    "
    s, n = objre(oid).subn(lambda q: q.group(1) + vtxt + q.group(3) + ttxt + q.group(5), s); assert n == 1
    fc[oid] = len(F)
ms = Z.read("Metadata/model_settings.config").decode()
for oid, n in fc.items():
    ms, k_ = re.subn(r'(<part id="%s"[^>]*>(?:(?!</part>).)*?<mesh_stat face_count=")\d+' % oid, r"\g<1>%d" % n, ms, flags=re.S); assert k_ == 1, oid
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as O:
    for i in Z.infolist():
        d = s.encode() if i.filename == PATH else (ms.encode() if i.filename == "Metadata/model_settings.config" else Z.read(i.filename))
        O.writestr(i, d)
json.dump(rep, open(out + ".graft.json", "w"), indent=1); print("wrote", out)
