"""c14 nose evidence from a built blend (evaluated meshes, finished mm):
  blender -b <blend> --factory-startup --python c14dump.py -- <out.pkl> <out.json>
out.pkl: {object: (V, T)} for every mesh ahead of x -55 (the lead's dump.py set), for the z-buffer gates (c14zb.py).
out.json: the front rays at y 0 (first-hit object per 0.01 z) for C14-2's visible lip height, and the fog/intake set's
z-spans (design) and facing offsets (insert x minus the lower bumper's x on the same ray)."""
import bpy, sys, json, pickle, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
FIN = 1.02002
pkl, js = sys.argv[sys.argv.index("--") + 1:][:2]
dg = bpy.context.evaluated_depsgraph_get(); out = {}; trees = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles()
    if len(m.vertices) == 0: e.to_mesh_clear(); continue
    V = np.array([o.matrix_world @ v.co for v in m.vertices])
    if V[:, 0].min() > -55: e.to_mesh_clear(); continue
    T = np.array([t.vertices[:] for t in m.loop_triangles]); e.to_mesh_clear()
    out[o.name] = (V, T)
    trees[o.name] = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(t) for t in T])
pickle.dump(out, open(pkl, 'wb'))
def first(o, d, names=None):
    best = None
    for n, t in trees.items():
        if names and n not in names: continue
        h = t.ray_cast(Vector(o), Vector(d))
        if h[0] is not None and (best is None or h[3] < best[1]): best = (n, h[3], h[0])
    return best
rays = []
for i in range(0, 801):
    z = 3.0 + .01 * i; h = first((-100, 0, z), (1, 0, 0))
    rays.append((round(z, 2), h[0] if h else None))
lip = [z for z, n in rays if n == "Front spoiler lip"]
res = {"front_rays_y0": rays, "lip_visible_y0": (round(len(lip) * .01, 3), min(lip) if lip else None, max(lip) if lip else None)}
spans = {}
for n in ("L fog lamp", "R fog lamp", "L fog lamp frame", "R fog lamp frame", "Front intake slot", "Front lower bumper", "Front spoiler lip"):
    if n in out: V = out[n][0]; spans[n] = [round(V[:, 2].min() / FIN, 4), round(V[:, 2].max() / FIN, 4), round(V[:, 0].min(), 4), round(V[:, 0].max(), 4)]
res["spans_design_z_fin_x"] = spans
off = {}
for n, y in (("L fog lamp", -16.4), ("R fog lamp", 16.4), ("L fog lamp frame", -13.95), ("R fog lamp frame", 13.95), ("Front intake slot", 5.0)):
    if n not in out: continue
    V = out[n][0]; zc = (V[:, 2].min() + V[:, 2].max()) / 2
    a = first((-100, y, zc), (1, 0, 0), {n}); b = first((-100, y, zc), (1, 0, 0), {"Front lower bumper"})
    off[n] = {"y": y, "z": round(zc, 3), "insert_x": round(a[2].x, 4) if a else None, "dam_x": round(b[2].x, 4) if b else None,
              "insert_minus_dam": round(a[2].x - b[2].x, 4) if a and b else None}
res["facing"] = off
json.dump(res, open(js, 'w'), indent=1, default=float)
print("C14DUMP", len(out), "objects; lip visible y0", res["lip_visible_y0"]); print("C14DUMP spans", spans); print("C14DUMP facing", off)
