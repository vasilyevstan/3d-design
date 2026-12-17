"""c21 G4, A-pillar surround outer trim (ruling-c21 item 4), two views.
Front: photo-front rows v550..800, the model's outer trim edge = the largest u in 900..1100 (0.1 px steps) whose first hit is a
silver-material object; target = the frozen dlo_R trace (last 4 points, interpolated in v), as in the defender's probe; gap mm =
(target - model) * depth / f.  PASS front: max |gap| <= 0.50 mm.
Side (C4 ceiling): photo-side columns u1220/1230/1240/1260/1360/1400/1450, the median integer row v of first hits on
'L A-foot trim sweep' / 'L front belt trim' in v900..1060 vs the photo bright-run centre; mm = (photo v - model v) * depth / f.
PASS side: every column no worse than the c20 reference (json) by more than 0.05 mm (and a hit must exist).
  blender -b <blend> --factory-startup --python c21g4.py -- <out.json> [<c20 ref json>]"""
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
EXC = re.compile(C.EXCLUDE_DEFAULT)
dg = bpy.context.evaluated_depsgraph_get()
objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get() and not o.hide_render and not EXC.search(o.name)]
V, F, own, mats = [], [], [], []
for k, o in enumerate(objs):
    e = o.evaluated_get(dg); me = e.to_mesh(); me.transform(o.matrix_world); me.calc_loop_triangles(); n0 = len(V)
    V.extend(v.co.copy() for v in me.vertices)
    ms = [s.material.name if s.material else "" for s in o.material_slots]
    for t in me.loop_triangles:
        F.append([n0 + i for i in t.vertices]); own.append(k); mats.append(ms[t.material_index] if t.material_index < len(ms) else "")
    e.to_mesh_clear()
T = BVHTree.FromPolygons(V, F)
SILVER = re.compile(r"alumin|silver|chrome", re.I)


def first(cam, u, v):
    o, d = C.cam_ray(cam, [u, v]); h = T.ray_cast(Vector(o), Vector(d))
    return (None, None, None) if h[0] is None else (h[0], objs[own[h[2]]].name, mats[h[2]])


res = {"front": {}, "side": {}}
cf = json.loads((REFD / "cameras/photo-front.json").read_text()); ff = C.px_scale(cf)
tr = np.asarray(json.loads((REFD / "lines/photo-front.json").read_text())["lines"]["dlo_R"]["pts"][-4:], float)
for v in (550, 600, 650, 700, 750, 800):
    tu = float(np.interp(v, tr[:, 1], tr[:, 0])); best = None
    for u in np.arange(1100, 900, -0.1):
        P, n, m = first(cf, u + .05, v + .5)
        if P is not None and SILVER.search(m): best = (u + .05, P, n); break
    u, P, n = best; depth = float(C.project(cf, [tuple(P)])[1][0]); g = (tu - u) * depth / ff
    res["front"][v] = {"target_u": round(tu, 2), "model_u": round(float(u), 2), "gap_mm": round(float(g), 3), "object": n, "point": [round(c, 3) for c in P]}
    print(f"G4 front v{v}: target u {tu:.2f} model u {u:.2f} gap {g:+.3f} mm  {n} ({P.x:.2f}, {P.y:.2f}, {P.z:.2f})")
cs = json.loads((REFD / "cameras/photo-side.json").read_text()); fs = C.px_scale(cs)
PV = {1220: 988, 1230: 989, 1240: 989, 1260: 989.5, 1360: 986.5, 1400: 985, 1450: 984}
NAMES = ("L A-foot trim sweep", "L front belt trim")
for u, pv in PV.items():
    vs, Ps = [], []
    for v in range(900, 1061):
        P, n, m = first(cs, u + .5, v + .5)
        if n in NAMES: vs.append(v); Ps.append(P)
    if not vs:
        res["side"][u] = {"photo_v": pv, "model_v": None, "err_mm": None}; print(f"G4 side u{u}: no trim hit"); continue
    mv = float(np.median(vs)); P = Ps[int(np.argmin([abs(x - mv) for x in vs]))]
    depth = float(C.project(cs, [tuple(P)])[1][0]); e = (pv - mv) * depth / fs
    res["side"][u] = {"photo_v": pv, "model_v": mv, "err_mm": round(e, 3), "n": len(vs)}
    print(f"G4 side u{u}: photo v {pv} model v {mv:.1f} err {e:+.3f} mm ({len(vs)} rows)")
fmax = max(abs(r["gap_mm"]) for r in res["front"].values())
ok_f = bool(fmax <= 0.50); fmax = float(fmax); worse = {}; ok_s = REF is not None
if REF:
    for u in PV:
        r, c20 = res["side"][u], REF["side"][str(u)]
        if r["err_mm"] is None: ok_s = False; worse[u] = None; continue
        d = abs(r["err_mm"]) - abs(c20["err_mm"]); worse[u] = round(float(d), 3); ok_s = bool(ok_s and d <= 0.05)
res.update(front_max_mm=round(fmax, 3), front_ok=ok_f, side_worse_than_c20=worse, side_ok=ok_s, verdict="PASS" if ok_f and ok_s else "FAIL")
print(f"G4 front max {fmax:.3f} mm ({'ok' if ok_f else 'FAIL'}); side worse-than-c20 {worse} -> {res['verdict']}")
OUT.write_text(json.dumps(res, indent=1))
