"""c15 gates R1 / R2 / R4 on the evaluated meshes (photo-side camera, first-hit rays through a BVH of every rendered mesh,
glass and the shadow floor excluded; the c13ret.py ray model):
 R1 roof/upper-header outline: per column the topmost model hit (0.5 px scan + 14 bisections) against the traced `roof`
    line; residual mm = (v_model - v_photo) * mm/px at the hit depth (+ = model low). Gate: two-sided max |r| <= 0.50 over
    u1540-1660 (every 2 px); rear u1950-2380 (every 5 px) must be no worse than the control file's rear max and <= 0.50.
 R2 named bright ridge: at u1255...1610 the first-visible `L front frame trim` band (0.25 px scan) against the photo ridge
    v 921/896/869/842/816/796/766/741/727/721; exactly one band per column (no missing column, no second branch).
    Gate: two-sided p95 <= 0.50 and max <= 0.65 mm.
 R4 sill EXCESS: per column in x [-1, 3] and [24, 28] the lowest non-wheel hit (0.5 px scan + 14 bisections) against the
    traced `outline`: excess = distance to the nearest densified outline sample when that sample lies inside the model
    silhouette, mm at the hit depth. Gate: max < 0.10 mm in both spans.
  blender -b <blend> --python c15gates.py -- <out.json> [control.json]"""
import bpy, sys, json
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = Path(__file__).resolve().parent; sys.path.insert(0, str(T0)); import compare as C
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; ctl = json.load(open(a[1])) if len(a) > 1 else None
cam = json.load(open(T0.parent / "ref/cameras/photo-side.json"))
LN = json.load(open(T0.parent / "ref/lines/photo-side.json"))["lines"]
WHEEL = ("tyre", "rim lip", "lug floors", "wheel nuts", "brake disc", "disc hat", "wheel well", "wheel face", "Long rim", "wheel •")
dg = bpy.context.evaluated_depsgraph_get()
def bvh(skip=()):
    V, F, own = [], [], []
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.hide_render or "shadow floor" in o.name.lower() or o.name.lower().endswith("glass"): continue
        if any(s in o.name for s in skip): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
        b = len(V); V += [M @ v.co for v in me.vertices]; F += [tuple(i + b for i in t.vertices) for t in me.loop_triangles]
        own += [o.name] * len(me.loop_triangles); e.to_mesh_clear()
    return BVHTree.FromPolygons(V, F, epsilon=0.0), own
B_ALL, OWN = bvh(); B_NW, OWN_NW = bvh(WHEEL)
def hit(B, own, u, v):
    o, d = C.cam_ray(cam, (u, v)); h = B.ray_cast(Vector(o), Vector(d))
    return (own[h[2]], np.array(h[0])) if h[0] is not None else None
def mmpp(p): return float(C.project(cam, np.array([p]))[1][0]) / C.px_scale(cam)
def edge(B, own, u, v0, v1, step):
    """first v (scanning v0 -> v1) that hits, refined by bisection; returns (v, hit)"""
    prev = v0; vs = np.arange(v0, v1 + step * .5, step)
    for v in vs:
        h = hit(B, own, u, v)
        if h is not None:
            lo, hi = prev, v
            for _ in range(14):
                m = .5 * (lo + hi)
                if hit(B, own, u, m) is not None: hi = m
                else: lo = m
            return float(hi), hit(B, own, u, hi)
        prev = v
    return None, None
def interp(line, u):
    P = np.array(LN[line]["pts"]); P = P[np.argsort(P[:, 0])]; return float(np.interp(u, P[:, 0], P[:, 1]))
R = {}
# ---- R1
def r1(us):
    rows = []
    for u in us:
        v, h = edge(B_ALL, OWN, u, 600., 780., .5)
        if v is None: rows.append([u, None, None, None, None]); continue
        r = (v - interp("roof", u)) * mmpp(h[1]); rows.append([u, round(v, 3), round(r, 4), h[0], [round(c, 3) for c in h[1]]])
    return rows
front = r1(range(1540, 1661, 2)); rear = r1(range(1950, 2381, 5))
fmax = max(abs(r[2]) for r in front if r[2] is not None); rmax = max(abs(r[2]) for r in rear if r[2] is not None)
fmiss = sum(r[2] is None for r in front + rear)
rlim = min(.50, ctl["R1"]["rear_max"] + 1e-3) if ctl else .50
R["R1"] = {"front": front, "rear": rear, "front_max": fmax, "rear_max": rmax, "missing": fmiss,
           "pass": fmax <= .50 and rmax <= rlim and not fmiss, "rear_limit": rlim}
fw = max(front, key=lambda r: abs(r[2]) if r[2] is not None else 9)
print("C15R1 front u1540-1660 max |r| %.3f mm at u%d (v %.2f, %s); rear u1950-2380 max %.3f (limit %.3f); missing %d  %s"
      % (fmax, fw[0], fw[1], fw[3], rmax, rlim, fmiss, "PASS" if R["R1"]["pass"] else "FAIL"))
for u in (1540, 1570, 1600, 1624, 1660, 1950, 2140, 2250, 2380):
    rr = [r for r in front + rear if r[0] == u]
    if rr: print("C15R1   u%d r %+.3f mm  v %.2f  %s at %s" % (u, rr[0][2], rr[0][1], rr[0][3], rr[0][4]))
# ---- R2
# c15 dispute ruling 1: u1255/u1290 are dropped (the L mirror covers the photo targets v921/896 wherever the trim goes);
# the limits and the one-named-band-per-column rule stay on the eight visible columns.
ST = [1330, 1370, 1408, 1440, 1490, 1540, 1580, 1610]; PV = [869, 842, 816, 796, 766, 741, 727, 721]
rows, ok_cols = [], True
for u, pv in zip(ST, PV):
    runs, cur = [], None
    for v in np.arange(680., 1010., .25):
        h = hit(B_ALL, OWN, u, v); on = h is not None and h[0] == "L front frame trim"
        if on and cur is None: cur = [v, v, h[1]]
        elif on: cur[1] = v
        elif cur is not None: runs.append(cur); cur = None
    if cur is not None: runs.append(cur)
    if len(runs) != 1: ok_cols = False
    if not runs: rows.append({"u": u, "runs": 0}); continue
    s, e, p = runs[0]; mid = .5 * (s + e); h = hit(B_ALL, OWN, u, mid)
    pm = h[1] if h else p; r = (pv - mid) * mmpp(pm)
    rows.append({"u": u, "runs": len(runs), "band": [s, e], "mid": mid, "photo": pv, "r_mm": round(r, 4),
                 "xyz": [round(c, 3) for c in pm], "all_runs": [[x[0], x[1]] for x in runs]})
res = [abs(r["r_mm"]) for r in rows if "r_mm" in r]
p95 = float(np.percentile(res, 95)) if res else 9; mx = max(res) if res else 9
R["R2"] = {"rows": rows, "p95": p95, "max": mx, "one_band_each": ok_cols, "pass": ok_cols and len(res) == len(ST) and p95 <= .50 and mx <= .65}
for r in rows: print("C15R2   u%d" % r["u"], {k: v for k, v in r.items() if k != "u"})
print("C15R2 ridge p95 %.3f max %.3f mm, one band per column %s  %s" % (p95, mx, ok_cols, "PASS" if R["R2"]["pass"] else "FAIL"))
# ---- R4
OL = np.array(LN["outline"]["pts"]); Dn = C.densify(OL, .5, True)
def ucol(x): return float(C.project(cam, np.array([[x, -24.6, 6.6]]))[0][0][0])
R["R4"] = {}
for nm, (x0, x1) in (("x-1..3", (-1., 3.)), ("x24..28", (24., 28.))):
    u0, u1 = sorted((ucol(x0), ucol(x1))); rows = []
    for u in np.arange(np.floor(u0), np.ceil(u1) + .1, 1.):
        v, h = edge(B_NW, OWN_NW, u, 1500., 1300., -.5)
        if v is None: continue
        if not (x0 <= h[1][0] <= x1): continue
        d = np.hypot(Dn[:, 0] - u, Dn[:, 1] - v); j = int(np.argmin(d)); tv = Dn[j]
        inside = hit(B_NW, OWN_NW, tv[0], tv[1]) is not None and tv[1] < v
        ex = float(d[j]) * mmpp(h[1]) if inside else 0.
        rows.append([float(u), round(v, 3), round(ex, 4), h[0], [round(c, 3) for c in h[1]]])
    m = max(rows, key=lambda r: r[2]) if rows else None
    R["R4"][nm] = {"u": [u0, u1], "rows": rows, "max": m[2] if m else None, "worst": m}
    print("C15R4 %s u%.0f-%.0f: %d columns, max excess %.3f mm at %s" % (nm, u0, u1, len(rows), m[2], m))
R["R4"]["pass"] = all(R["R4"][k]["max"] is not None and R["R4"][k]["max"] < .10 for k in ("x-1..3", "x24..28"))
print("C15R4 sill EXCESS max %.3f / %.3f mm  %s" % (R["R4"]["x-1..3"]["max"], R["R4"]["x24..28"]["max"], "PASS" if R["R4"]["pass"] else "FAIL"))
json.dump(R, open(out, "w"), default=float)
