"""c19 visual gate no-slot / no-ledge (ruling c19): between the bonnet lip and the lens top over |y| 9-27, no background
and no body-colour first hit. First-hit rays through a BVH of every rendered mesh (glass and shadow floor excluded; the
c15gates ray model), per 1 px column, v step 0.25. Per column: the lens top = topmost first hit on a headlamp/indicator
lens; scanning down from 160 px above it, the lip = the last body-colour (material '01') sample of the topmost body run;
every sample between the lip and the lens top must be a black part (material '02'). Background or body there = slot.
Columns with no body above the lens (lens on the silhouette, no lip) are skipped.
Columns are kept where the lens-top hit has |y| 9-27 fin/S_BAKE (design). Cameras: photo-front, owner-front34-high.
Also writes, per photo-front column, the black band (lip to lens top) in px and finished mm (px per mm of z at the lens top).
  blender -b <blend> --python c19slot.py -- <out.json> [hide-name-substring ...]   (hide = negative control)"""
import bpy, sys, json
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = Path(__file__).resolve().parent; sys.path.insert(0, str(T0)); import compare as C
REF = T0.parent / "ref"; S_BAKE = 1.0200239
a = sys.argv[sys.argv.index("--") + 1:]; out, hide = a[0], a[1:]
dg = bpy.context.evaluated_depsgraph_get(); V, F, OWN, MAT = [], [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or "shadow floor" in o.name.lower() or o.name.lower().endswith("glass"): continue
    if any(h in o.name for h in hide): continue
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
    mats = [s.material.name[:2] if s.material else "" for s in o.material_slots]
    b = len(V); V += [M @ v.co for v in me.vertices]; F += [tuple(i + b for i in t.vertices) for t in me.loop_triangles]
    OWN += [o.name] * len(me.loop_triangles); MAT += [mats[t.material_index] if mats else "" for t in me.loop_triangles]; e.to_mesh_clear()
B = BVHTree.FromPolygons(V, F, epsilon=0.0)
LENS = ("L headlamp", "R headlamp", "L indicator", "R indicator")
def hit(cam, u, v):
    o, d = C.cam_ray(cam, (u + .5, v)); h = B.ray_cast(Vector(o), Vector(d))
    return (None, None, None) if h[0] is None else (OWN[h[2]], MAT[h[2]], h[0])
def pxmm(cam, p):
    q = np.array(p, float); dq = np.array([0, 0, .05]); a_ = C.project(cam, np.array([q - dq, q + dq]))[0]
    return float(np.linalg.norm(a_[1] - a_[0]) / .1)
R = {}
for view in ("photo-front", "owner-front34-high"):
    cam = json.load(open(REF / "cameras" / (view + ".json"))); W, H = cam["width"], cam["height"]
    # lens columns: coarse grid
    cand = sorted({u for u in range(0, W, 4) for v in range(0, H, 4) if hit(cam, u, v)[0] in LENS})
    us = sorted({x for u in cand for x in range(u - 4, u + 5) if 0 <= x < W})
    cols, slots = [], []
    for u in us:
        vs = np.arange(0, H, .25); top = None
        for v in np.arange(0, H, 2.0):
            if hit(cam, u, v)[0] in LENS: top = v; break
        if top is None: continue
        v = top
        while v > 0 and hit(cam, u, v - .25)[0] in LENS: v -= .25
        n, m, p = hit(cam, u, v)
        if not (9.0 <= abs(p[1]) / S_BAKE <= 27.0): continue
        seq = [(vv,) + hit(cam, u, vv)[:2] for vv in np.arange(max(0, v - 160), v, .25)]
        bi = [i for i, s in enumerate(seq) if s[2] == "01"]
        if not bi: continue   # no body above the lens in this column (the lens is on the silhouette): no lip, nothing between
        else:
            k = bi[0]
            while k + 1 < len(seq) and seq[k + 1][2] == "01": k += 1
            lip = k + 1
        gap = seq[lip:]
        bad = [(float(s[0]), s[1]) for s in gap if s[1] is None or s[2] == "01"]
        c = {"u": u, "lens_top_v": float(v), "lens": n, "y_design": abs(p[1]) / S_BAKE, "lip_v": float(seq[lip][0]) if lip < len(seq) else float(v),
             "band_px": float(v - (seq[lip][0] if lip < len(seq) else v)), "bad": len(bad), "bad_first": bad[:3],
             "band_objs": sorted({s[1] for s in gap if s[1]})}
        c["band_mm"] = c["band_px"] / pxmm(cam, p); cols.append(c)
        if bad: slots.append(u)
    R[view] = {"columns": len(cols), "slot_columns": slots, "PASS": not slots, "cols": cols}
    print("C19SLOT %s: %d lens columns |y| 9-27, slot columns %d %s -> %s" % (view, len(cols), len(slots), slots[:12], "PASS" if not slots else "FAIL"))
R["hidden"] = hide; R["PASS"] = all(R[v]["PASS"] for v in ("photo-front", "owner-front34-high"))
json.dump(R, open(out, "w"), default=float)
print("C19SLOTRESULT", "PASS" if R["PASS"] else "FAIL", "hidden:", hide)
