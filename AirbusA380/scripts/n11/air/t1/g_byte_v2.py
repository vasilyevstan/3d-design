"""N11 G-BYTE v2 (S3/N11-lead-gbyte.md, BINDING).
  literal branch : every object that does not pass through the boolean is SHA-256 equal (P1F fore bodies; every P2 object except the
                   stabilizers; P3 objects).  Mesh SHA = sha256 of the parsed float64 vertex array + int triangle array.
  ULP branch     : aft colour objects 1-4 and Stabilizer-L/R: triangles not bit-matched are sampled in both directions outside the item
                   boxes; each sample's distance to the other mesh <= 2 x ULP_f32(max |coord| of the sample).
  COLOUR-XOR     : pairwise intersection volume of the aft colour objects N11 <= N10 + 1e-5 mm3.
usage: g_byte_v2.py N10_P1A N11_P1A N10_P2_3MF N11_A1_DIR LABEL [--ctl K1|K2|K3|K4|K5]"""
import sys, json, hashlib, zipfile, re, numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
import tail_detail as TD, manifold3d as M
A = sys.argv; N10, N11, P2O, A1N, LAB = A[1:6]
CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
L1 = json.load(open(N11 + "/tail-lines-p1a.json")); L2 = json.load(open(A1N + "/tail-lines-p2.json"))
SPEC2 = json.load(open(A1N + "/plates-spec.json"))


def ulp2(P): return 2.0 * np.spacing(np.abs(P).max(1).astype(np.float32)).astype(np.float64)


def in_boxes_p1a(P):
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]; m = np.zeros(len(P), bool)
    for L in L1:
        if L["item"] == "M5": continue
        q = np.array(L["pts"]); ax = L["depth_axis"]; keep = [i for i in range(3) if i != ax]
        m |= cKDTree(q[:, keep]).query(P[:, keep])[0] <= 0.65
    m |= (X >= 336.5) & (np.abs(Z - 87.0) <= 0.6)                                         # T2 notch
    m |= (X >= 348.0) & (np.abs(Y) <= 4.0) & (Z >= 35.4) & (Z <= 46.6)                     # T7 (incl. the fallback-2 floor X 348.74)
    m |= (X >= 340.3) & (X <= 345.2) & (np.abs(Y) >= 2.4) & (Z >= 41.3) & (Z <= 44.7)      # M5
    return m


def t1_dist(P):
    q = np.array([l for l in L1 if l["item"] == "T1"][0]["pts"]); return cKDTree(q[:, [0, 2]]).query(P[:, [0, 2]])[0]


def in_boxes_p2(Pb, nm):
    R_ = np.array(SPEC2["tail_detail"][nm]["R"]); t_ = np.array(SPEC2["tail_detail"][nm]["t"]); P = (Pb - t_) @ R_.T
    m = np.zeros(len(P), bool); sg = "R" if nm.endswith("R") else "L"
    for L in L2:
        if not L["item"].startswith(("T5" + sg, "T6" + sg)): continue
        q = np.array(L["pts"]); m |= cKDTree(q[:, :2]).query(P[:, :2])[0] <= 0.65
    for k, v in SPEC2["tail_info"].items():
        if k == "T6%s-notch" % sg:
            m |= (P[:, 0] >= v["x"][0] - 0.2) & (np.abs(P[:, 1] - np.mean(v["y"])) <= 0.5)
    return m


def keys(t):
    s = np.sort(np.ascontiguousarray(t, np.float32).reshape(-1, 3, 3).view(np.dtype((np.void, 12))).reshape(-1, 3), axis=1)
    return np.ascontiguousarray(s).view(np.dtype((np.void, 36))).ravel()


def compare(a, b, inbox):
    ka, kb = keys(a.triangles), keys(b.triangles); ua = ~np.isin(ka, kb); ub = ~np.isin(kb, ka)
    worst = 0.0; nb1 = 0; nbad = 0; nsamp = 0
    for src, dst, un in ((a, b, ua), (b, a, ub)):
        T = src.triangles[un]
        if not len(T): continue
        sub = trimesh.Trimesh(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), process=False)
        P, _ = trimesh.sample.sample_surface(sub, int(max(3 * len(T), sub.area * 50)), seed=1)
        P = np.vstack([P, T.reshape(-1, 3)]); P = P[~inbox(P)]; nsamp += len(P)
        if not len(P): continue
        _, d, _ = trimesh.proximity.closest_point(dst, P); u2 = ulp2(P); r = d / (u2 / 2)
        worst = max(worst, float(r.max())); nb1 += int((r > 1).sum()); nbad += int((d > u2).sum())
    return dict(unmatched=[int(ua.sum()), int(ub.sum())], samples=nsamp, worst_ulp=round(worst, 3), n_over_1ulp=nb1, n_over_2ulp=nbad)


def tm(d, k): return trimesh.load("%s/aft-body-%d.stl" % (d, k))


def p2objs(path):
    z = zipfile.ZipFile(path); top = z.read("3D/3dmodel.model").decode(); om = z.read("3D/Objects/object_1.model").decode()
    names = [n for n in re.findall(r'key="name" value="([^"]*)"', z.read("Metadata/model_settings.config").decode()) if not n.startswith("P2-") and not n.startswith("P3-")]
    items = re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]*)"', top); out = {}
    for (oid, tr), (mid, body), nm in zip(items, re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', om, re.S), names):
        V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), float) + np.array(tr.split(), float)[9:]
        T = np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), int); out[nm] = (V, T)
    return out


def sha(V, T): return hashlib.sha256(np.ascontiguousarray(V, np.float64).tobytes() + np.ascontiguousarray(T, np.int64).tobytes()).hexdigest()[:16]


ok = True; rep = {}
# ---- literal branch
lit = {}
for f in ("fore-body-1.stl", "fore-body-2.stl", "fore-body-3.stl"):
    a = hashlib.sha256(open(N10 + "/" + f, "rb").read()).hexdigest()[:16]; b = hashlib.sha256(open(N11 + "/" + f, "rb").read()).hexdigest()[:16]
    lit["P1F " + f] = (a, b)
o2, n2 = p2objs(P2O), p2objs(A1N + "/P2/P2.3mf")
for nm in o2:
    if nm.startswith("Stabilizer"): continue
    V, T = n2[nm]
    if CTL == "K5" and nm == "Wing-L": V = V.copy(); V[0, 0] += 1e-6
    lit["P2 " + nm] = (sha(*o2[nm]), sha(V, T))
P3O = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/a1/P3/P3.3mf"
o3, n3 = p2objs(P3O), p2objs(A1N + "/P3/P3.3mf")
for nm in o3: lit["P3 " + nm] = (sha(*o3[nm]), sha(*n3[nm]))
for nm, (a, b) in lit.items(): print(LAB, "LITERAL", nm, a, b, "same" if a == b else "DIFF")
lit_ok = all(a == b for a, b in lit.values()); ok &= lit_ok
# ---- ULP branch: aft colour objects
mod = {}
for k in (1, 2, 3, 4):
    a, b = tm(N10, k), tm(N11, k)
    if CTL in ("K1", "K2", "K3") :
        v = b.vertices.copy(); vn = b.vertex_normals.copy()
        if CTL == "K1" and k == 4: w = ~in_boxes_p1a(v); v[w, 0] += 0.01
        if CTL == "K2" and k == 1: w = (v[:, 0] >= 300) & (v[:, 0] <= 310) & (v[:, 2] <= 30); v[w] += 1e-4 * vn[w]; print(LAB, "K2 moved", int(w.sum()))
        if CTL == "K3" and k == 4:
            w = (~in_boxes_p1a(v)) & (t1_dist(v) <= 0.65 + 1.0) & (v[:, 2] > 90.5) & (v[:, 2] < 118.5); v[w] += 1e-4 * vn[w]; print(LAB, "K3 moved", int(w.sum()))
        b = trimesh.Trimesh(v, b.faces, process=False)
    mod[k] = b
    r = compare(a, b, in_boxes_p1a); rep["aft-%d" % k] = r; print(LAB, "ULP aft obj", k, r, flush=True)
for nm in ("Stabilizer-L", "Stabilizer-R"):
    a = trimesh.Trimesh(*o2[nm], process=False); b = trimesh.Trimesh(*n2[nm], process=False)
    r = compare(a, b, lambda P, nm=nm: in_boxes_p2(P, nm)); rep[nm] = r; print(LAB, "ULP", nm, r, flush=True)
ulp_ok = all(r["n_over_2ulp"] == 0 for r in rep.values()); ok &= ulp_ok
# ---- COLOUR-XOR
def man(tri): return TD.to_man(tri)
mm = {k: man(mod[k].triangles) for k in (1, 2, 3, 4)}
if CTL == "K4":
    cube = M.Manifold.cube([0.05, 0.05, 0.05]).translate([320.0 - 0.025, -0.025, 70.0 - 0.025]); mm[1] = mm[1] + cube
    print(LAB, "K4 cube inside red:", bool(mod[4].contains([[320.0, 0.0, 70.0]])[0]), "added", round(cube.volume(), 7))
xor = {}
for i in (1, 2, 3, 4):
    for j in range(i + 1, 5):
        v0 = (man(tm(N10, i).triangles) ^ man(tm(N10, j).triangles)).volume(); v1 = (mm[i] ^ mm[j]).volume(); xor["%d-%d" % (i, j)] = (v0, v1, v1 - v0)
xbad = {k: v for k, v in xor.items() if v[2] > 1e-5}
print(LAB, "COLOUR-XOR (N10, N11, delta) mm3:", {k: tuple("%.3g" % x for x in v) for k, v in xor.items()})
ok &= not xbad
worst = max(r["worst_ulp"] for r in rep.values()); n1 = sum(r["n_over_1ulp"] for r in rep.values())
txt = ("G-BYTE v2 %s: literal %d objects %s; ULP branch worst %.3f ULP (cap 2), samples > 1 ULP %d, > 2 ULP %d; COLOUR-XOR max delta %.3g mm3 (cap 1e-5) %s"
       % (LAB, len(lit), "all SHA-equal" if lit_ok else "SHA DIFF", worst, n1, sum(r["n_over_2ulp"] for r in rep.values()), max(v[2] for v in xor.values()), "ok" if not xbad else "OVER"))
if CTL:
    print("CONTROL %s %s -> %s" % (CTL, txt, "PASS" if ok else "FAIL")); print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN"); sys.exit(0 if not ok else 1)
print("GATE %s -> %s" % (txt, "PASS" if ok else "FAIL")); sys.exit(0 if ok else 1)
