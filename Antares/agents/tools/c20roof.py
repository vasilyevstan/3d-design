"""c20 I2 G2 photo-front roof (built on c15gates R1): per column the topmost model hit against the traced photo-front `roof`
line, residual mm = (v_model - v_photo) * mm/px (+ = model low). Gate: max |r| <= 0.85 at u1460/1659 (ruling c20 I2).
The c15 gates docstring follows for the shared ray model.
c15 gates R1 / R2 / R4 on the evaluated meshes (photo-side camera, first-hit rays through a BVH of every rendered mesh,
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
  blender -b <blend> --python c15gates.py -- <out.json>"""
import bpy, sys, json
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = Path(__file__).resolve().parent; sys.path.insert(0, str(T0)); import compare as C
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; ctl = json.load(open(a[1])) if len(a) > 1 else None
cam = json.load(open(T0.parent / "ref/cameras/photo-front.json"))
LN = json.load(open(T0.parent / "ref/lines/photo-front.json"))["lines"]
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
rows = []
for u in (1460, 1500, 1560, 1620, 1659):
    v, h = edge(B_ALL, OWN, u, 250., 480., .5)
    if v is None: rows.append([u, None, None, None]); continue
    r = (v - interp("roof", u)) * mmpp(h[1]); rows.append([u, round(v, 3), round(r, 4), h[0]])
    print("C20ROOF   u%d r %+.3f mm  v %.2f  %s" % (u, r, v, h[0]))
g = [r for r in rows if r[0] in (1460, 1659)]
mx = max(abs(r[2]) if r[2] is not None else 9 for r in g)
R["front_roof"] = {"rows": rows, "max": mx, "pass": mx <= .85}
print("C20ROOF photo-front roof u1460/1659 max |r| %.3f mm  %s" % (mx, "PASS" if mx <= .85 else "FAIL"))
json.dump(R, open(out, "w"), indent=1)
