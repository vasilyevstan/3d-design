"""W-SKIN step 1 (S3/N11-lead-fixes.md C05-WSKIN): take the N10 pack staging 3MF and substitute ONLY the given objects' meshes from the
N11 candidate staging, re-expressed in the N10 object's local frame (world-bed identical: local' = local_N11 + T_N11 - T_N10, from the build
item translations). Everything else (ids, order, transforms, model/project settings, filament maps) is N10 bytes; mesh_stat face_count is
updated to the substituted mesh (mesh-derived).  usage: swap_mesh.py N10.3mf N11.3mf OUT.3mf objid[,objid...]"""
import sys, zipfile, re, numpy as np
src, cand, out, ids = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
SNAP = float(sys.argv[sys.argv.index("--snap") + 1]) if "--snap" in sys.argv else 0.0   # W-SKIN cause fix: candidate vertices within SNAP of an N10 vertex take the N10 vertex text verbatim (the re-export/shift ULP noise)
from scipy.spatial import cKDTree
ZA, ZB = zipfile.ZipFile(src), zipfile.ZipFile(cand)
def build_T(z):
    s = z.read("3D/3dmodel.model").decode(); T = {}
    for m in re.finditer(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', s): T[m.group(1)] = np.array(m.group(2).split(), float)
    comp = {}
    for m in re.finditer(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', s, re.S):
        for c in re.finditer(r'p:path="([^"]+)" objectid="(\d+)"', m.group(2)): comp[(c.group(1).lstrip("/"), c.group(2))] = m.group(1)
    return T, comp
TA, CA = build_T(ZA); TB, CB = build_T(ZB)
def objre(oid): return re.compile(r'(<object id="%s"[^>]*>\s*<mesh>\s*<vertices>)(.*?)(</vertices>\s*<triangles>)(.*?)(</triangles>)' % oid, re.S)
files = {}; fc = {}
for oid in ids:
    part = [k for k in CA if k[1] == oid]; assert len(part) == 1, (oid, part); part = part[0]
    pa, pb = CA[part], CB.get(part); assert pb is not None, ("candidate lacks", part)
    ta, tb = TA[pa], TB[pb]; assert np.allclose(ta[:9], tb[:9]), "rotation differs"
    sh = tb[9:] - ta[9:]
    sa = files.get(part[0]) or ZA.read(part[0]).decode(); sb = ZB.read(part[0]).decode()
    mb = objre(oid).search(sb); V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', mb.group(2)), float) + sh
    VT = ['     <vertex x="%.6f" y="%.6f" z="%.6f"/>\n' % tuple(v) for v in V]
    if SNAP > 0:
        ma = objre(oid).search(sa); TXA = re.findall(r'(<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>)', ma.group(2)); VA = np.array([t[1:] for t in TXA], float)
        dd, ii = cKDTree(VA).query(V); k = dd <= SNAP
        for j in np.nonzero(k)[0]: VT[j] = "     " + TXA[ii[j]][0] + "\n"
        print("  snap %s: %d/%d candidate verts -> N10 text (max moved %.2e); unsnapped nearest N10 min %.4f" % (oid, k.sum(), len(V), dd[k].max() if k.any() else 0, dd[~k].min() if (~k).any() else -1))
    vtxt = "\n" + "".join(VT) + "    "
    sa, n = objre(oid).subn(lambda m: m.group(1) + vtxt + m.group(3) + mb.group(4) + m.group(5), sa); assert n == 1
    files[part[0]] = sa; fc[oid] = mb.group(4).count("<triangle ")
    print("swap object %s (build %s): %d verts, %d tris, shift %s" % (oid, pa, len(V), fc[oid], sh.round(6).tolist()))
ms = ZA.read("Metadata/model_settings.config").decode()
for oid, n in fc.items():   # part id == mesh object id in Bambu model_settings
    ms, k = re.subn(r'(<part id="%s"[^>]*>(?:(?!</part>).)*?<mesh_stat face_count=")\d+' % oid, r"\g<1>%d" % n, ms, flags=re.S); assert k == 1, oid
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as Z:
    for i in ZA.infolist():
        d = files[i.filename].encode() if i.filename in files else (ms.encode() if i.filename == "Metadata/model_settings.config" else ZA.read(i.filename))
        Z.writestr(i, d)
print("wrote", out)
