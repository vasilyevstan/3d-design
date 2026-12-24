"""G-NOTCH deposited (N11 s4): side silhouette TE notch. T2 (P1A, Z 87.0): >= 0.35 (Z) x 0.45 (X); T6 (P2, |Y| 43.5 = bed z): >= 0.35 x 0.35.
TE baseline = linear fit of the per-layer max-X of the deposits on the layers 0.25-1.2 outside the notch band; depth = baseline - layer TE.
usage: g_notch.py P1A_GCODE P2_GCODE P2_3MF LABEL [--expect-fail]"""
import sys, zipfile, math, re, numpy as np, json, collections
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
from dep_read import moves, is_aux
c = math.sqrt(.5); OFF = np.array([-86.51286869302052, -86.51284171903748, -16.090604782104492])
g1, g2, p3, lab = sys.argv[1:5]
def te_profile(raw, frame, box, zband):
    T = collections.defaultdict(lambda: -1e9); H = {}
    for i, obj, z, h, role, tool, w, e, path in moves(raw):
        if is_aux(role): continue
        Q = frame(path); zc = frame.z(z - h/2)
        if not (zband[0] <= zc <= zband[1]): continue
        s = (Q[:, 0] >= box[0]) & (Q[:, 0] <= box[1]) & (Q[:, 1] >= box[2]) & (Q[:, 1] <= box[3])
        if not s.any(): continue
        T[round(zc, 4)] = max(T[round(zc, 4)], float(Q[s, 0].max()) + w/2); H[round(zc, 4)] = h
    return T, H
def notch(T, H, zn, wz):
    zs = np.array(sorted(T)); te = np.array([T[z] for z in zs])
    out = (np.abs(zs - zn) >= wz/2 + 0.25) & (np.abs(zs - zn) <= wz/2 + 1.2)
    k = np.polyfit(zs[out], te[out], 1); d = np.polyval(k, zs) - te
    ins = np.abs(zs - zn) <= wz/2 + 0.25
    if RESTORE:   # C03 in-domain control: the TE of the named layers restored to the fitted unnotched edge (depth 0)
        for i, z in enumerate(zs):
            if any(abs(z - r) < 0.005 for r in RESTORE): d[i] = 0.0
    rows = [(round(z, 3), round(float(dd), 3), H[z]) for z, dd in zip(zs[ins], d[ins])]
    return rows, k
class F1:
    def __call__(s, P): m = P - OFF[:2]; return np.c_[c*(m[:, 0]+m[:, 1]), c*(m[:, 1]-m[:, 0])]
    def z(s, z): return z - OFF[2]
import hashlib
for _f in (g1, sys.argv[2]): print("INPUT %s plate_1.gcode sha256 %s" % (_f, hashlib.sha256(zipfile.ZipFile(_f).read("Metadata/plate_1.gcode")).hexdigest()))
res = {}
RESTORE = [float(v) for v in sys.argv[sys.argv.index("--ctl-restore") + 1].split(",")] if "--ctl-restore" in sys.argv else []
# T2: P1A fin TE at Z 87 (|Y| <= 1.5, X 340-352)
T, H = te_profile(zipfile.ZipFile(g1).read("Metadata/plate_1.gcode"), F1(), (340, 352, -1.5, 1.5), (85.0, 89.0))
print("T2 TE layers", len(T)); rows, k = notch(T, H, 87.0, 0.43); res["T2"] = (rows, 0.45, 0.35)
# T6: P2, each stabiliser; bed frame (body x -> bed x, body |Y| 43.5 -> bed z 32.59)
z = zipfile.ZipFile(p3); top = z.read("3D/3dmodel.model").decode(); om = z.read("3D/Objects/object_1.model").decode()
names = [n for n in re.findall(r'key="name" value="([^"]*)"', z.read("Metadata/model_settings.config").decode()) if not n.startswith("P2-")]
items = re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]*)"', top); B = {}
for (oid, tr), (mid, body), nm in zip(items, re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', om, re.S), names):
    V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), float)+np.array(tr.split(), float)[9:]; B[nm] = (V.min(0), V.max(0))
class F2:
    def __call__(s, P): return P
    def z(s, z): return z
raw2 = zipfile.ZipFile(g2).read("Metadata/plate_1.gcode")
for nm in ("Stabilizer-L", "Stabilizer-R"):
    lo, hi = B[nm]; xt = 351.208 + json.load(open(sys.argv[5]))["tail_detail"][nm]["t"][0]; T, H = te_profile(raw2, F2(), (xt-4, xt+1.0, lo[1]-0.6, hi[1]+0.6), (31.0, 34.2))
    print(nm, "TE layers", len(T)); rows, k = notch(T, H, 32.591, 0.43); res["T6 " + nm] = (rows, 0.35, 0.35)
ok = True
for key, (rows, need_x, need_z) in res.items():
    # C03 (challenger N11-chal-air): longest CONTIGUOUS run of qualifying deposited layer slabs (consecutive layers, each depth >= need),
    # height = union of their slabs (sum of layer heights of the run), not the overall span of the deepest layers
    best, cur = [], []
    for z, d, h in rows:
        cur = cur + [(z, h)] if d >= need_x else []
        if sum(hh for _, hh in cur) > sum(hh for _, hh in best): best = cur
    hz = sum(hh for _, hh in best); dmax = max([d for z, d, h in rows], default=0)
    rows = [(z, d) for z, d, h in rows]
    p = hz >= need_z and dmax >= need_x
    if key.startswith("T6") and "--t6-dropped" in sys.argv:   # ruling s6 T6 fallback (2): groove only, notch dropped -> reported, not gated
        print("  %s: DROPPED (T6 fallback (2) groove only); deposited TE depth %.3f INFO" % (key, dmax)); continue
    ok &= p
    print("  %s: max depth %.3f (need >= %.2f), longest contiguous run with depth >= %.2f: %.3f over Z %s (need >= %.2f), rows %s -> %s" % (key, dmax, need_x, need_x, hz, [z for z, _ in best], need_z, rows, "ok" if p else "FAIL"))
tag = "CONTROL" if "--expect-fail" in sys.argv else "GATE"
print("%s G-NOTCH %s -> %s" % (tag, lab, "PASS" if ok else "FAIL"))
if tag == "CONTROL": print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
