"""c19 G3 split by lens object (ruling c19: G3 'over the headlamp's outer two-thirds', witness 'the indicator top trace').
Same rays, traces, u range (1650-2068, bottom to u2000) and px->mm as c17gates.py G3, but per column the topmost and
bottommost first hit on each lens object separately. Headlamp columns: the column's lens hits are all R headlamp (no
indicator or headlamp/indicator divider in it), from where both edges run continuous (< 1.5 px per column). Indicator witness: columns whose top lens hit is R indicator.
  blender -b <blend> --python c19g3.py -- <out.json>"""
import sys, json
from pathlib import Path
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = Path(__file__).resolve().parent; sys.path.insert(0, str(T0)); import compare as C
REF = T0.parent / "ref"; pf = json.load(open(REF / "cameras/photo-front.json"))
def pxmm(p):
    q = np.array(p, float); dq = np.array([0, 0, .05]); a = C.project(pf, np.array([q - dq, q + dq]))[0]
    return float(np.linalg.norm(a[1] - a[0]) / .1)
out = sys.argv[sys.argv.index("--") + 1]; dg = bpy.context.evaluated_depsgraph_get(); V, F, OWN = [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or "shadow floor" in o.name.lower() or o.name.lower().endswith("glass"): continue
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
    b = len(V); V += [M @ v.co for v in me.vertices]; F += [tuple(i + b for i in t.vertices) for t in me.loop_triangles]
    OWN += [o.name] * len(me.loop_triangles); e.to_mesh_clear()
B = BVHTree.FromPolygons(V, F, epsilon=0.0)
TL = np.array(json.load(open(REF / "lines/photo-front.json"))["lines"]["lamp_opening_R"]["pts"], float)
top_run, bot_run = TL[0:7], TL[10:17][::-1]
def tv(r, u): r = r[np.argsort(r[:, 0])]; return float(np.interp(u, r[:, 0], r[:, 1]))
OUT0, OUT1 = 1650, 1624 + 2 / 3 * (2290 - 1624); H, I = [], []
for u in range(OUT0, int(OUT1) + 1):
    vv = np.arange(1240, 1530, .25); hs = []
    for v in vv:
        o, d = C.cam_ray(pf, (u + .5, v)); h = B.ray_cast(Vector(o), Vector(d)); hs.append((OWN[h[2]], h[0]) if h[0] is not None else (None, None))
    li = [i for i, h in enumerate(hs) if h[0] in ("R headlamp", "R indicator")]
    if not li: continue
    t, b = li[0], li[-1]
    if hs[t][0] == "R indicator":
        I.append((u, (vv[t] - tv(top_run, u)) / pxmm(hs[t][1])))
    if all(hs[i][0] == "R headlamp" for i in range(t, b + 1) if hs[i][0] not in ("R headlamp",) and False) and \
       all(h[0] != "R indicator" for h in hs) and all(hs[i][0] in ("R headlamp",) for i in li):
        # no divider inside the lens run: every hit between top and bottom is the headlamp
        if any(hs[i][0] != "R headlamp" for i in range(t, b + 1)): continue
        H.append((u, (vv[t] - tv(top_run, u)) / pxmm(hs[t][1]), (vv[b] - tv(bot_run, u)) / pxmm(hs[b][1]) if u < 2000 else None, vv[t], vv[b]))
# the headlamp/indicator divider (black surround, slanted) cuts the lens run in the first headlamp columns: start where the
# top and bottom edges are continuous (< 1.5 px step to the next column) for 3 columns in a row
k = 0
while k + 3 < len(H) and not all(abs(H[k + j][3] - H[k + j + 1][3]) < 1.5 and abs(H[k + j][4] - H[k + j + 1][4]) < 1.5 for j in range(3)): k += 1
H = [h[:3] for h in H[k:]]
mt = max(abs(r[1]) for r in H); mb = max(abs(r[2]) for r in H if r[2] is not None)
wt = max(H, key=lambda r: abs(r[1])); wb = max((r for r in H if r[2] is not None), key=lambda r: abs(r[2]))
wi = max(I, key=lambda r: abs(r[1])) if I else (None, 0)
R = {"headlamp_cols": [H[0][0], H[-1][0], len(H)], "top_max": mt, "top_worst": [wt[0], wt[1]], "bot_max": mb, "bot_worst": [wb[0], wb[2]],
     "PASS": max(mt, mb) <= .50, "indicator_top_cols": [I[0][0], I[-1][0], len(I)] if I else None, "indicator_top_max": abs(wi[1]),
     "indicator_top_worst": list(wi), "indicator_top_mean": float(np.mean([r[1] for r in I])) if I else None,
     "profile": {u: [round(a, 3), None if b is None else round(b, 3)] for u, a, b in H if u % 20 == 0}}
json.dump(R, open(out, "w"), indent=1, default=float)
print("C19G3 photo-front headlamp-only u%d-%d (%d cols): top max |dz| %.3f (u%d %+.3f), bottom max |dz| %.3f (u%d %+.3f) -> %s; "
      "indicator top witness u%s-%s: max |dz| %.3f (u%s %+.3f), mean %+.3f"
      % (H[0][0], H[-1][0], len(H), mt, wt[0], wt[1], mb, wb[0], wb[2], "PASS" if R["PASS"] else "FAIL",
         I[0][0] if I else "-", I[-1][0] if I else "-", abs(wi[1]), wi[0] or 0, wi[1], R["indicator_top_mean"] or 0))
