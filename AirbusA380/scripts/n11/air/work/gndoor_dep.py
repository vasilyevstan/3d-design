"""B11 fallback deposited checks on the closed belly: support in/under the nose-bay window, closure deposit, clearance of the deposited
beads (half width) to the B8 straight strut (8.5 deg, X 27.196 at Z 19.875, r 1.075) and the r6 leg-side doors (a 0-2.2, |Y| 0.975-1.625)."""
import sys, json, math, numpy as np
sys.path.insert(0, "work"); from a0_parse import parse, wid, is_aux
d, lab = sys.argv[1], sys.argv[2]
a, sha, tr, spec = parse(d, "fore", (25.5, 30.5))
T8 = math.tan(math.radians(8.5)); u = np.array([T8, 0, 1.0]); u /= np.linalg.norm(u); A0 = np.array([27.196, 0, 19.875]); RS = 1.075
P = []
for r, ww in zip(a, wid(a)):
    n = max(2, int(math.hypot(r["x1"]-r["x0"], r["y1"]-r["y0"])/0.05)+1)
    for t in np.linspace(0, 1, n): P.append((r["x0"]+t*(r["x1"]-r["x0"]), r["y0"]+t*(r["y1"]-r["y0"]), r["z"]-r["h"]/2, ww/2, r["role"]))
x = np.array([p[0] for p in P]); y = np.array([p[1] for p in P]); z = np.array([p[2] for p in P]); hw = np.array([p[3] for p in P]); role = np.array([p[4] for p in P])
aux = np.array([any(k in s.lower() for k in ("support", "brim", "skirt", "tower", "purge", "raft")) for s in role])
win = (x > 26.5) & (x < 29.3) & (np.abs(y) < 4.6)
res = dict(label=lab, sha=sha[:12])
res["support_samples_in_bay_window"] = int((win & aux).sum())
res["support_samples_bay_window_z"] = [float(z[win & aux].min()), float(z[win & aux].max())] if (win & aux).any() else None
m = win & ~aux & (z > 11.5) & (z < 14.5)
pts = np.c_[x[m], y[m], z[m]]; rel = pts - A0; s = rel @ u; perp = rel - np.outer(s, u)
dist = np.linalg.norm(perp, axis=1) - RS - hw[m]
res["dep_clear_strut_min"] = float(dist.min()) if len(dist) else None
aa = perp @ np.array([u[2], 0, -u[0]]); yy = np.abs(pts[:, 1])
da = np.maximum(np.maximum(-aa, aa - 2.2), 0); dy = np.maximum(np.maximum(0.975 - yy, yy - 1.625), 0)
dl = np.hypot(da, dy) - hw[m]; res["dep_clear_legdoor_min"] = float(dl.min()) if len(dl) else None
i = np.argmin(dl) if len(dl) else None
if i is not None: res["dep_clear_legdoor_at"] = [round(float(v), 3) for v in pts[i]]
cl = m & (x > 27.9) & (x < 29.1) & (np.abs(y) < 4.0); res["closure_samples"] = int(cl.sum())
res["closure_z"] = [float(z[cl].min()), float(z[cl].max())] if cl.any() else None
json.dump(res, open("a2/b11/gndoor-dep-%s.json" % lab, "w"), indent=1); print("G-NDOOR-DEP", json.dumps(res))
