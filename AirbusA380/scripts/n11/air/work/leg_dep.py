"""B12 G-NLG-CLEAR: deposited fore beads (half width; supports excluded and reported separately) vs the r6/b N-leg (white+alloy, body
frame) below the land Z 19.875. Gate: min clearance >= 0.30 - 0.05 (deposited bead tolerance = one 0.05 sample step) on model beads;
CAD clearance (fore STL vs leg) reported. Region X 23.4-29.6, |Y| < 3.5, Z 2.5-19.875."""
import sys, json, math, numpy as np, trimesh
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab = sys.argv[1], sys.argv[2]; LAND = 19.875
L = trimesh.util.concatenate([trimesh.load(__import__("os").environ.get("LEG_DIR", "a2/b12") + "/N-leg__fixed__%s.stl" % c) for c in ("white", "alloy")])
a, sha, tr, spec = parse(d, "fore", (23.4, 29.6))
P = []
for r, ww in zip(a, wid(a)):
    zc = r["z"] - r["h"]/2
    if zc > LAND - 0.01: continue
    n = max(2, int(math.hypot(r["x1"]-r["x0"], r["y1"]-r["y0"])/0.05)+1)
    for t in np.linspace(0, 1, n):
        yy = r["y0"]+t*(r["y1"]-r["y0"])
        if abs(yy) < 3.5: P.append((r["x0"]+t*(r["x1"]-r["x0"]), yy, zc, ww/2, any(k in r["role"].lower() for k in ("support","brim","skirt","tower","purge","raft"))))
A = np.array([p[:4] for p in P]); aux = np.array([p[4] for p in P])
pq = trimesh.proximity.ProximityQuery(L)
sd = pq.signed_distance(A[:, :3])          # >0 inside leg
cl = -sd - A[:, 3]
res = dict(label=lab, sha=sha[:12], n=int(len(A)))
for nm, m in (("model", ~aux), ("support", aux)):
    if m.any():
        i = np.argmin(np.where(m, cl, 9e9)); res[nm+"_min"] = round(float(cl[i]), 3); res[nm+"_at"] = [round(float(v), 3) for v in A[i, :3]]
        res[nm+"_n_lt_0.30"] = int((m & (cl < 0.30)).sum()); res[nm+"_n_lt_0"] = int((m & (cl < 0)).sum())
# CAD
F = trimesh.util.concatenate([trimesh.load("%s/fore-body-%d.stl" % (d, i)) for i in (1, 2, 3)])
box = trimesh.creation.box(bounds=[[23.4, -3.5, 2.5], [29.6, 3.5, LAND]])
Fv = F.slice_plane([0, 0, LAND], [0, 0, -1])
smp, _ = trimesh.sample.sample_surface_even(Fv, 400000) if False else (None, None)
v = Fv.vertices; m = (v[:, 0] > 23.4) & (v[:, 0] < 29.6) & (np.abs(v[:, 1]) < 3.5)
pts = trimesh.sample.sample_surface(Fv, 300000, seed=1)[0]; mm = (pts[:, 0] > 23.4) & (pts[:, 0] < 29.6) & (np.abs(pts[:, 1]) < 3.5)
c2 = -pq.signed_distance(pts[mm]); res["cad_min"] = round(float(c2.min()), 3); res["cad_at"] = [round(float(q), 3) for q in pts[mm][np.argmin(c2)]]
ok = res["model_min"] >= 0.30 and res["cad_min"] >= 0.30 - 0.01
res["gate"] = "PASS" if ok else "FAIL"
json.dump(res, open(__import__("os").environ.get("LEG_DIR", "a2/b12") + "/legdep-%s.json" % lab, "w"), indent=1); print("G-NLG-CLEAR", res["gate"], json.dumps(res))
