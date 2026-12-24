"""N11 G-BYTE / G-COLOUR-XOR (ruling section 4): outside the item boxes the N11 objects equal N10 to <= 1e-6.
usage: g_byte.py N10_DIR N11_DIR LABEL [--nudge 0.01]   (dirs hold aft-body-1..4.stl + tail-lines-p1a.json, or P2: a1 dirs)
P1A: per colour object, triangle-set match (exact float32), the unmatched triangles outside the boxes are sampled (50 pts/mm^2, min 3)
and their distance to the other mesh must be <= 1e-6 (both directions).  P2: every non-stabiliser object byte-equal (vertices + tris),
stabilisers as P1A in the body frame.  COLOUR-XOR: pairwise intersection volume of the colour objects N11 <= N10 + 1e-6 mm^3.
--nudge D: control, the N11 red fin moved +D in X outside the boxes (must FAIL)."""
import sys, json, numpy as np, trimesh, zipfile, re
from scipy.spatial import cKDTree
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
import tail_detail as TD, manifold3d as M
A = sys.argv; N10, N11, LAB = A[1], A[2], A[3]
NUDGE = float(A[A.index("--nudge") + 1]) if "--nudge" in A else 0.0
TOL = 1e-6
lines = json.load(open(N11 + "/tail-lines-p1a.json"))
info = json.load(open(N11 + "/a0-spec.json"))["info"]["tail_detail"]


def in_boxes(P):
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]; m = np.zeros(len(P), bool)
    for L in lines:
        if L["item"] == "M5": continue
        q = np.array(L["pts"]); ax = L["depth_axis"]; keep = [i for i in range(3) if i != ax]
        d, _ = cKDTree(q[:, keep]).query(P[:, keep]); m |= d <= 0.65
    m |= (X >= 336.5) & (np.abs(Z - 87.0) <= 0.6)                         # T2 notch
    m |= (X >= 349.5) & (np.abs(Y) <= 4.0) & (Z >= 35.4) & (Z <= 46.6)      # T7
    m |= (X >= 340.3) & (X <= 345.2) & (np.abs(Y) >= 2.4) & (Z >= 41.3) & (Z <= 44.7)   # M5
    return m


def tkey(t): return [tuple(x) for x in np.sort(np.asarray(t, np.float32).reshape(-1, 9).view("V36").reshape(-1, 1), axis=0)]


def check(k):
    a = trimesh.load("%s/aft-body-%d.stl" % (N10, k)); b = trimesh.load("%s/aft-body-%d.stl" % (N11, k))
    if NUDGE and k == 4:
        v = b.vertices.copy(); w = ~in_boxes(v); v[w, 0] += NUDGE; b = trimesh.Trimesh(v, b.faces, process=False)
    ta, tb = a.triangles.astype(np.float32), b.triangles.astype(np.float32)
    def keys(t):   # vertex-order independent triangle keys
        s = np.sort(t.reshape(-1, 3, 3).view(np.dtype((np.void, 12))).reshape(-1, 3), axis=1); return s.view(np.dtype((np.void, 36))).ravel()
    ka, kb = keys(ta), keys(tb)
    ua = ~np.isin(ka, kb); ub = ~np.isin(kb, ka)
    worst = 0.0; nout = [0, 0]
    for j, (src, dst, un) in enumerate(((a, b, ua), (b, a, ub))):
        T = src.triangles[un]
        if not len(T): continue
        sub = trimesh.Trimesh(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), process=False)
        n = int(max(3 * len(T), sub.area * 50)); P, _ = trimesh.sample.sample_surface(sub, n, seed=1)
        P = np.vstack([P, T.reshape(-1, 3)]); P = P[~in_boxes(P)]; nout[j] = len(P)
        if len(P):
            _, d, _ = trimesh.proximity.closest_point(dst, P); worst = max(worst, float(d.max()))
    return dict(obj=k, tri_n10=len(ta), tri_n11=len(tb), unmatched=[int(ua.sum()), int(ub.sum())], sampled_outside=nout, worst=worst)


res = [check(k) for k in (1, 2, 3, 4)]
for r in res: print(LAB, "obj", r)
worst = max(r["worst"] for r in res)


def man(d, k):
    m = trimesh.load("%s/aft-body-%d.stl" % (d, k)); return TD.to_man(m.triangles)


xor = {}
for i in (1, 2, 3, 4):
    for j in range(i + 1, 5):
        v0 = (man(N10, i) ^ man(N10, j)).volume(); v1 = (man(N11, i) ^ man(N11, j)).volume(); xor["%d-%d" % (i, j)] = (round(v0, 7), round(v1, 7))
xbad = [k for k, (v0, v1) in xor.items() if v1 > v0 + 1e-6]
print(LAB, "COLOUR-XOR pairwise intersection mm3 (N10, N11):", xor)
ok = worst <= TOL and not xbad
print("%s %s G-BYTE(P1A): worst distance outside the item boxes %.3g mm (tol %.0e); COLOUR-XOR over N10: %s -> %s"
      % ("CONTROL" if NUDGE else "GATE", LAB, worst, TOL, xbad or "none", "PASS" if ok else "FAIL"))
if NUDGE: print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
sys.exit(0 if (ok != bool(NUDGE)) else 1)
