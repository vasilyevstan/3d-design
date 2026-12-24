"""N11 lead fixes F1 gate 3: G-PORT-CLEAN (CAD). The variant's aft surfaces (aft-body-1..4, body frame) inside the port box
X 340.4-344.4, Y -4.8..-2.4, Z 41.5-44.3 against the N10 aft surfaces (a2/ncg), both ways: every variant surface sample in the box
to the nearest N10 surface, and every N10 surface sample in the box to the nearest variant surface (a pocket removes N10 skin, so
the reverse direction catches it as well). Samples: all vertices plus area samples at >= 400 per mm2. Pass: max |d| <= 2 ULP_f32 of
the sample coordinate (the G-BYTE v2 rule). usage: g_port_clean.py VAR_DIR LABEL [--expect-fail]"""
import sys, hashlib, numpy as np, trimesh
AIR = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/"
V, LAB = sys.argv[1], sys.argv[2]; EXPF = "--expect-fail" in sys.argv
LO, HI = np.array([340.4, -4.8, 41.5]), np.array([344.4, -2.4, 44.3])
def load(d):
    ms = [trimesh.load(f"{d}/aft-body-{k}.stl") for k in (1, 2, 3, 4)]
    for k in (1, 2, 3, 4): print(LAB, "INPUT", f"{d}/aft-body-{k}.stl".replace(AIR, ""), hashlib.sha256(open(f"{d}/aft-body-{k}.stl", "rb").read()).hexdigest()[:16])
    return trimesh.util.concatenate(ms)
def inbox(P): return np.all((P >= LO) & (P <= HI), 1)
def samples(m):
    c = m.triangles_center; sel = np.all((c >= LO - 1) & (c <= HI + 1), 1); sub = m.submesh([np.where(sel)[0]], append=True)
    P = np.r_[sub.vertices, trimesh.sample.sample_surface(sub, max(1000, int(sub.area * 400)), seed=3)[0]] if len(sub.faces) else np.zeros((0, 3))
    return P[inbox(P)]
def ulp2(P): return 2 * np.spacing(np.abs(P).max(1).astype(np.float32)).astype(np.float64)
A = load(V); N = load(AIR + "a2/ncg")
res = []
for nm, src, dst in (("variant->N10", A, N), ("N10->variant", N, A)):
    P = samples(src); d = np.abs(trimesh.proximity.closest_point(dst, P)[1]) if len(P) else np.zeros(0); u = ulp2(P) if len(P) else np.zeros(0)
    j = int(np.argmax(d)) if len(d) else 0; res.append((nm, len(P), float(d.max()) if len(d) else 0.0, int((d > u).sum()), P[j].round(3).tolist() if len(P) else None))
    print(LAB, "  %s: %d samples in box, max |d| %.3g mm at %s, over 2 ULP %d" % (nm, res[-1][1], res[-1][2], res[-1][4], res[-1][3]))
ok = all(r[3] == 0 for r in res) and all(r[1] > 0 for r in res)
mx = max(r[2] for r in res)
print("%s G-PORT-CLEAN %s: port box X 340.4-344.4 Y -4.8..-2.4 Z 41.5-44.3, variant vs N10 aft surfaces both ways: max |d| %.4g mm (<= 2 ULP_f32 ~6.1e-5), samples over 2 ULP %d -> %s"
      % ("CONTROL" if EXPF else "GATE", LAB, mx, sum(r[3] for r in res), "PASS" if ok else "FAIL"))
if EXPF: print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
