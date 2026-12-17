"""c21 G3, rear lower cover outline (ruling-c21 item 3): photo-side rear silhouette edge of the model vs the frozen photo
`outline` on rows v1200..1330. Model edge = the rightmost u whose camera ray hits a body object (bisection to 0.02 px);
error mm = (photo u - model u) * depth / f at the silhouette point (+ = model forward of the photo).
PASS: |err| <= 0.50 at v1300 and v1330 (hit object must be 'Rear bumper cover'), and every upper row v1200..1290 no worse than
the c20 reference (json) by more than 0.05 mm.
  blender -b <blend> --factory-startup --python c21g3.py -- <out.json> [<c20 ref json>]"""
import bpy, sys, json, re
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare as C
a = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(a[0]).resolve(); REF = json.loads(Path(a[1]).read_text()) if len(a) > 1 else None
REFD = HERE.parent / "ref"
cam = json.loads((REFD / "cameras/photo-side.json").read_text())
_ol = json.loads((REFD / "lines/photo-side.json").read_text())["lines"]["outline"]
line = np.asarray(_ol["pts"], float)[:, :2]
if _ol.get("closed"): line = np.vstack([line, line[:1]])
ROWS = [1200, 1210, 1220, 1230, 1240, 1250, 1260, 1270, 1280, 1290, 1300, 1330]
EXC = re.compile(C.EXCLUDE_DEFAULT)
dg = bpy.context.evaluated_depsgraph_get()
objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get() and not o.hide_render and not EXC.search(o.name)]
V, F, own = [], [], []
for k, o in enumerate(objs):
    e = o.evaluated_get(dg); me = e.to_mesh(); me.transform(o.matrix_world); me.calc_loop_triangles(); n0 = len(V)
    V.extend(v.co.copy() for v in me.vertices)
    for t in me.loop_triangles: F.append([n0 + i for i in t.vertices]); own.append(k)
    e.to_mesh_clear()
T = BVHTree.FromPolygons(V, F)


def hit(u, v):
    o, d = C.cam_ray(cam, [u, v]); h = T.ray_cast(Vector(o), Vector(d)); return h


def photo_u(v):   # rightmost crossing of the outline polyline with row v
    us = []
    for p, q in zip(line[:-1], line[1:]):
        if (p[1] - v) * (q[1] - v) <= 0 and p[1] != q[1]:
            us.append(p[0] + (v - p[1]) * (q[0] - p[0]) / (q[1] - p[1]))
    return max(us) if us else None


f = C.px_scale(cam); res = {"rows": {}}
for v in ROWS:
    pu = photo_u(v)
    lo = pu - 120; hi = pu + 120
    assert hit(lo, v)[0] is not None and hit(hi, v)[0] is None, ("bracket", v)
    while hi - lo > 0.02:
        m = (lo + hi) / 2
        if hit(m, v)[0] is not None: lo = m
        else: hi = m
    h = hit(lo, v); P = h[0]; depth = float(C.project(cam, [tuple(P)])[1][0])
    err = (pu - lo) * depth / f
    res["rows"][v] = {"photo_u": round(pu, 2), "model_u": round(lo, 2), "err_mm": round(err, 3), "object": objs[own[h[2]]].name,
                      "point": [round(c, 3) for c in P]}
    print(f"G3 v{v}: photo u {pu:.2f} model u {lo:.2f} err {err:+.3f} mm  hit {objs[own[h[2]]].name} at ({P.x:.2f}, {P.y:.2f}, {P.z:.2f})")
low = [res["rows"][v] for v in (1300, 1330)]
ok_low = all(abs(r["err_mm"]) <= 0.50 and r["object"] == "Rear bumper cover" for r in low)
ok_up = True; worse = {}
if REF:
    for v in ROWS[:-2]:
        d = abs(res["rows"][v]["err_mm"]) - abs(REF["rows"][str(v)]["err_mm"]); worse[v] = round(d, 3)
        if d > 0.05: ok_up = False
res.update(low_ok=bool(ok_low), upper_ok=bool(ok_up), upper_worse_than_c20=worse, verdict="PASS" if ok_low and ok_up and REF else "FAIL")
print(f"G3 v1300 {low[0]['err_mm']:+.3f} v1330 {low[1]['err_mm']:+.3f} mm; upper worse-than-c20 max "
      f"{max(worse.values()) if worse else float('nan'):+.3f} -> {res['verdict']}")
OUT.write_text(json.dumps(res, indent=1))
