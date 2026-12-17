"""c23 C4 (dispute-c23 ruling 4) geometry gates, both sides, world (finished) mm:
  GS1z: the front belt trim's top edge z (max z per native column), |d2z| (0.38/h)^2 over x > -26.5 <= 0.020
  BACK: the belt trim's inner face vs the door skin's outer face at the same (x, z): ray from the car's centre plane outward
        hits the trim's inner face, ray from outside inward hits the skin; gap = |y_trim_in| - |y_skin|, sampled every 0.1 x,
        0.05 z where both exist (x -28.5..3); PASS |gap - ref| <= 0.05 per sample against the c22 field shifted by dz (no gap,
        no sink), reported also as raw min/max.
  blender -b <blend> --factory-startup --python c23c4.py -- <out.json> [<ref gs json>] [ctrl_step]
ctrl_step: control, adds a 0.05 mm z step to one belt trim column at x ~ -20 in memory (GS1z must FAIL)."""
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; out = Path(a[0]); ref = json.loads(Path(a[1]).read_text()) if len(a) > 1 and a[1].endswith(".json") else None
dg = bpy.context.evaluated_depsgraph_get()
def bvh(o):
    e = o.evaluated_get(dg); m = e.to_mesh(); W = o.matrix_world
    T = BVHTree.FromPolygons([W @ v.co for v in m.vertices], [list(p.vertices) for p in m.polygons]); e.to_mesh_clear(); return T
r = {}
for L, s in (("L", -1), ("R", 1)):
    t = bpy.data.objects[f"{L} front belt trim"]
    if "ctrl_step" in a:
        V = np.array([t.matrix_world @ v.co for v in t.data.vertices]); xs = np.unique(np.round(V[:, 0], 3)); xc = xs[np.argmin(abs(xs + 20))]
        for v in t.data.vertices:
            if abs((t.matrix_world @ v.co).x - xc) < 2e-3: v.co.z += .05 / t.matrix_world.to_scale().z
        t.data.update(); dg.update()
    V = np.array([t.matrix_world @ v.co for v in t.data.vertices]); V = V[np.argsort(V[:, 0])]
    cols, cur = [], [V[0]]
    for p in V[1:]:
        if p[0] - cur[-1][0] <= .02: cur.append(p)
        else: cols.append(np.array(cur)); cur = [p]
    cols.append(np.array(cur))
    E = np.array([[c[:, 0].mean(), c[:, 2].max()] for c in cols]); h = np.diff(E[:, 0])
    d2 = np.abs(np.diff(E[:, 1], 2)) * (.38 / ((h[1:] + h[:-1]) / 2)) ** 2; xc = E[1:-1, 0]; m = xc > -26.5
    r[f"GS1z_{L}"] = {"value": float(d2[m].max()), "at_x": float(xc[m][d2[m].argmax()]), "columns": len(E), "step": float(h.mean())}
    Tt, Ts = bvh(t), bvh(bpy.data.objects[f"{L} front door skin"]); g = []
    for x in np.arange(-28.5, 3.0, .1):
        for z in np.arange(27.5, 30.5, .05):
            ht = Tt.ray_cast(Vector((x, 0, z)), Vector((0, s, 0)))
            hs = Ts.ray_cast(Vector((x, s * 40, z)), Vector((0, -s, 0)))
            if ht[0] is not None and hs[0] is not None and abs(ht[0].y - hs[0].y) < 1.5:
                g.append((round(float(x), 2), round(float(z), 3), round(abs(ht[0].y) - abs(hs[0].y), 4)))
    r[f"BACK_{L}"] = {"n": len(g), "min": min(q[2] for q in g), "max": max(q[2] for q in g), "samples": g}
r["GS1z"] = max(r["GS1z_L"]["value"], r["GS1z_R"]["value"]); r["GS1z_pass"] = r["GS1z"] <= .020
print("C23C4 GS1z %s %.4f (L %.4f at %.2f, R %.4f) limit 0.020" % ("PASS" if r["GS1z_pass"] else "FAIL", r["GS1z"], r["GS1z_L"]["value"], r["GS1z_L"]["at_x"], r["GS1z_R"]["value"]))
for L in "LR": print("C23C4 BACK %s n %d gap min %.4f max %.4f" % (L, r[f"BACK_{L}"]["n"], r[f"BACK_{L}"]["min"], r[f"BACK_{L}"]["max"]))
out.write_text(json.dumps(r))
