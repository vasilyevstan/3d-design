"""c19 gate GS (ruling c19 A2; c18 dispute item 2) on the built mesh. Per side, rays in +x at the rubbing strip's mid
height (its world bbox mid z) every 0.1 design of |y| over 0-24.5: for |y| >= 8.2 the first hit of every rendered mesh,
the side's rubbing strip alone (its own line: the plate frame covers it at |y| 8.2-8.5); behind the plate (|y| < 8.2) the `Front bumper` alone. X(y) is that hit's design x.
Over 0.5 steps: dx = X(y+.5)-X(y), d2 = X(y+1)-2X(y+.5)+X(y).
Gate (strip line |y| 8.2-24.5, both sides): dx >= 0, d2 >= -0.01, |d2| <= 0.10. The plate step (full-line |d2| max at the
8.2 junction) is reported for the separate 0.469 +- 0.02 check.
  blender -b <blend> --python c19gs.py -- <out.json>"""
import sys, json, re
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S_BAKE, X_BAKE = 1.0200238725679893, -1.5017904043197632
out = sys.argv[sys.argv.index("--") + 1]
dg = bpy.context.evaluated_depsgraph_get()
def tree(pred):
    V, F, OWN = [], [], []
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.hide_render or "shadow floor" in o.name.lower() or o.name.lower().endswith("glass") or not pred(o.name): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
        b = len(V); V += [M @ v.co for v in me.vertices]; F += [tuple(i + b for i in t.vertices) for t in me.loop_triangles]
        OWN += [o.name] * len(me.loop_triangles); e.to_mesh_clear()
    return BVHTree.FromPolygons(V, F, epsilon=0.0), OWN
FBT, OWNB = tree(lambda n: n == "Front bumper")
STRIP = re.compile(r"^[LR] front bumper rubbing strip$")
R = {}
for side, s in (("L", 1), ("R", -1)):
    so = [o for o in bpy.data.objects if STRIP.match(o.name) and all(s * (o.matrix_world @ v.co).y > 0 for v in o.data.vertices)][0]
    ST, OWNS = tree(lambda n, nm=so.name: n == nm)
    zs = [(so.matrix_world @ v.co).z for v in so.data.vertices]; zm = (min(zs) + max(zs)) / 2
    X, bad = [], []
    for i in range(246):
        y = i * .1; yw = s * y * S_BAKE
        T, OWN = (ST, OWNS) if y >= 8.2 - 1e-9 else (FBT, OWNB)
        h = T.ray_cast(Vector((-200.0, yw, zm)), Vector((1, 0, 0)))
        if h[0] is None: X.append(None); bad.append((round(y, 1), "miss")); continue
        if y >= 8.2 - 1e-9 and OWN[h[2]] != so.name: bad.append((round(y, 1), OWN[h[2]]))
        X.append((h[0].x - X_BAKE) / S_BAKE)
    st = 5
    d1 = [X[i + st] - X[i] for i in range(len(X) - st)]
    d2 = [X[i + 2 * st] - 2 * X[i + st] + X[i] for i in range(len(X) - 2 * st)]
    k = 82; d1s, d2s = d1[k:], d2[k:]
    jog = max(range(len(d2)), key=lambda i: abs(d2[i]))
    r = dict(z_mid_design=zm / S_BAKE, dx_min=min(d1s), d2_min=min(d2s), d2_abs_max=max(abs(v) for v in d2s),
             d2_abs_at=round((k + max(range(len(d2s)), key=lambda i: abs(d2s[i]))) * .1 + .5, 1),
             d2_min_at=round((k + min(range(len(d2s)), key=lambda i: d2s[i])) * .1 + .5, 1), dx_min_at=round(k * .1 + min(range(len(d1s)), key=lambda i: d1s[i]) * .1, 1),
             full_jog=abs(d2[jog]), full_jog_at=round(jog * .1 + .5, 1), first_hit_not_strip=bad[:10], n_bad=len(bad),
             X={round(i * .1, 1): X[i] for i in range(0, 246)})
    r["PASS"] = bool(r["dx_min"] >= 0 and r["d2_min"] >= -.01 and r["d2_abs_max"] <= .10 and not bad)
    r["strip"] = so.name; R[side] = r
    print("C19GS %s: strip z mid %.3f design; strip line 8.2-24.5: dx min %.4f (|y| %.1f), d2 min %.4f (|y| %.1f), |d2| max %.4f at |y| %.1f; full-line plate step |d2| %.4f at |y| %.1f; first hits not the strip %d %s -> %s"
          % (side, r["z_mid_design"], r["dx_min"], r["dx_min_at"], r["d2_min"], r["d2_min_at"], r["d2_abs_max"], r["d2_abs_at"], r["full_jog"], r["full_jog_at"], len(bad), bad[:4], "PASS" if r["PASS"] else "FAIL"))
R["PASS"] = all(R[k]["PASS"] for k in ("L", "R"))
print("C19GSRESULT", "PASS" if R["PASS"] else "FAIL")
json.dump(R, open(out, "w"), indent=1)
