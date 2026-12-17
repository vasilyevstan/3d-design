"""c17 G2 scoped (dispute ruling item 3): photo-side rows v1200 / v1220. Per row, rays at 0.25 px over u250-700 (the u300-700 window, widened so a model edge forward of u300 is not clipped); of the first hits
named `Front bumper` or `* front bumper rubbing strip` with |y| in 10.2-21.5, the frontmost (smallest u) is compared with the
traced outline's front crossing of the same row. |du| px -> finished mm by the local px per mm along x. Limit max <= 0.50.
  blender -b <blend> --python c17g2s.py -- <out.json>"""
import sys, json, re
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = Path(__file__).resolve().parent; sys.path.insert(0, str(T0)); import compare as C
REF = T0.parent / "ref"
ps = json.load(open(REF / "cameras/photo-side.json"))
out = sys.argv[sys.argv.index("--") + 1]
NAME = re.compile(r"^(Front bumper|[LR] front bumper rubbing strip)$")
dg = bpy.context.evaluated_depsgraph_get(); V, F, OWN = [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or "shadow floor" in o.name.lower() or o.name.lower().endswith("glass"): continue
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
    b = len(V); V += [M @ v.co for v in me.vertices]; F += [tuple(i + b for i in t.vertices) for t in me.loop_triangles]
    OWN += [o.name] * len(me.loop_triangles); e.to_mesh_clear()
B = BVHTree.FromPolygons(V, F, epsilon=0.0)
T = np.array(json.load(open(REF / "lines/photo-side.json"))["lines"]["outline"]["pts"], float)
def pxmm_x(p):
    q = np.array(p, float); dq = np.array([.05, 0, 0])
    a = C.project(ps, np.array([q - dq, q + dq]))[0]; return float(np.linalg.norm(a[1] - a[0]) / .1)
R = {"rows": {}}
for v in (1200, 1220):
    cr = [a[0] + (v - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in zip(T, np.roll(T, -1, 0)) if (a[1] - v) * (b[1] - v) < 0]
    ut = min(c for c in cr if 300 <= c <= 700)
    row = None; first_any = None
    for u in np.arange(250, 700, .25):
        o, d = C.cam_ray(ps, (u, v)); h = B.ray_cast(Vector(o), Vector(d))
        if h[0] is None: continue
        if first_any is None: first_any = (float(u), OWN[h[2]], [round(c, 3) for c in h[0]])
        if NAME.match(OWN[h[2]]) and 10.2 <= abs(h[0][1]) <= 21.5: row = (float(u), OWN[h[2]], [round(c, 3) for c in h[0]]); break
    if row is None: R["rows"][v] = {"trace_u": ut, "hit": None}; continue
    mm = abs(row[0] - ut) / pxmm_x(row[2])
    R["rows"][v] = {"trace_u": round(float(ut), 2), "model_u": row[0], "obj": row[1], "xyz": row[2], "mm": round(float(mm), 3),
                    "first_hit_any": first_any}
R["max_mm"] = max(r.get("mm", 99) for r in R["rows"].values()); R["max_mm"] = float(R["max_mm"]); R["PASS"] = bool(R["max_mm"] <= .50)
json.dump(R, open(out, "w"), indent=1)
for v, r in R["rows"].items(): print("C17 G2s v%d:" % v, r)
print("C17 G2s scoped max %.3f mm -> %s" % (R["max_mm"], "PASS" if R["PASS"] else "FAIL"))
