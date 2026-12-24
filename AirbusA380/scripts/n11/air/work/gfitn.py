"""B14j G-FIT-N: seated CAD clearance per side between the socket-N void (FORE_DIR/socket-N-void.stl) and the r9e N-leg tenon
(white + alloy body STLs) on horizontal sections Z 20.05..min(roof, tenon top)-0.05 step 0.05 (above the land). Per side, per z:
X+ = void maxX - tenon maxX, X- = tenon minX - void minX, +Y = void maxY - tenon maxY, -Y = tenon minY - void minY (section bounds
of the void polygon containing the tenon). PASS: min over z of X+, +Y, -Y in [0.07, 0.13] and their max also <= 0.13; X- <= 0.16 (exempt).
usage: gfitn.py FORE_DIR LEG_WHITE,LEG_ALLOY LABEL"""
import sys, numpy as np, trimesh
from shapely.ops import unary_union
from shapely.geometry import Polygon
d, legs, lab = sys.argv[1:4]
V = trimesh.load(f"{d}/socket-N-void.stl"); L = trimesh.util.concatenate([trimesh.load(p) for p in legs.split(",")])
def sec(m, z):
    s = m.section([0, 0, 1], [0, 0, z])
    if s is None: return None
    p, _ = s.to_2D(to_2D=np.eye(4)); g = [q.buffer(0) for q in p.polygons_full]
    return unary_union(g) if g else None
top = min(V.bounds[1][2], L.bounds[1][2]) - 0.05; rows = []
for z in np.arange(20.05, top + 1e-9, 0.05):
    vs, ls = sec(V, z), sec(L, z)
    if vs is None or ls is None: continue
    tn = ls.intersection(vs.buffer(0.5))
    vx = [g for g in getattr(vs, "geoms", [vs]) if g.buffer(0.3).intersects(ls)]; vv = unary_union(vx)
    a, b = vv.bounds, tn.bounds
    rows.append((round(z, 3), a[2]-b[2], b[0]-a[0], a[3]-b[3], b[1]-a[1], vv.exterior.distance(tn) if hasattr(vv, "exterior") else float("nan")))
R = np.array(rows); names = ["X+", "X-", "+Y", "-Y"]; out = {}
for i, n in enumerate(names):
    c = R[:, i+1]; j, k = int(np.argmin(c)), int(np.argmax(c)); out[n] = (float(c[j]), float(R[j, 0]), float(c[k]), float(R[k, 0]))
ok = all(0.07 - 1e-9 <= out[n][0] and out[n][2] <= 0.13 + 1e-9 for n in ("X+", "+Y", "-Y")) and out["X-"][2] <= 0.16 + 1e-9
print("GATE G-FIT-N %s %s: seated CAD clearance, %d sections Z %.2f..%.2f: " % ("PASS" if ok else "FAIL", lab, len(R), R[0, 0], R[-1, 0]) +
      "; ".join("%s min %.4f @z%.2f max %.4f @z%.2f" % (n, *out[n]) for n in names) + " (X+/+-Y in [0.07, 0.13]; X- <= 0.16 exempt); min polygon distance %.4f" % np.nanmin(R[:, 5]))
sys.exit(0 if ok else 1)
