"""c13 report sections: plane cuts of the nose meshes (finished mm) -> JSON segments per object.
  blender -b <blend> --python c13sect.py -- <out.json>"""
import bpy, sys, json, re
import numpy as np
out = sys.argv[sys.argv.index("--") + 1]; dg = bpy.context.evaluated_depsgraph_get()
PL = {"y0": (1, 0.0), "y-12": (1, -12.0), "y-20": (1, -20.0), "y-26": (1, -26.0), "x-60": (0, -60.0), "x-58": (0, -58.0)}
R = {k: {} for k in PL}
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or re.search(r"(?i)shadow floor|glass$", o.name): continue
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = np.array(o.matrix_world)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); W = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    T = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get("vertices", T); e.to_mesh_clear()
    if not len(T) or W[:, 0].min() > -50: continue
    P = W[T.reshape(-1, 3)]
    for k, (ax, c) in PL.items():
        d = P[:, :, ax] - c; m = (d.min(1) < 0) & (d.max(1) > 0)
        if not m.any(): continue
        segs = []
        for tri, dd in zip(P[m], d[m]):
            pts = []
            for i in range(3):
                a, b = tri[i], tri[(i + 1) % 3]; da, db = dd[i], dd[(i + 1) % 3]
                if (da < 0) != (db < 0): pts.append((a + (b - a) * (da / (da - db))).tolist())
            if len(pts) == 2: segs.append(pts)
        R[k][o.name] = segs
json.dump(R, open(out, "w"))
print("SECT", {k: len(v) for k, v in R.items()})
