"""c12 G6 length witness (Blender): overall x length of the visible print meshes (c9gates_w.py's rule), base and with the
Rear bumper rubbing strip moved by a uniform dx (the D2 control). PASS: 150.000 +- 0.005.
  blender -b <blend> -P c12len.py -- [control dx, default -0.34]"""
import bpy, sys, re
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; DX = float(a[0]) if a else -.34
EXCL = r"(?i)shadow floor|not for print|glass$"; dg = bpy.context.evaluated_depsgraph_get(); lo, hi, lo2, hi2 = [], [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or re.search(EXCL, o.name) or any(re.search(EXCL, c.name) or c.hide_render for c in o.users_collection):
        continue
    e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    M = np.array(o.matrix_world); W = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear()
    if not len(W): continue
    x = W[:, 0] + (DX if o.name == "Rear bumper rubbing strip" else 0)
    lo.append((W[:, 0].min(), o.name)); hi.append((W[:, 0].max(), o.name)); lo2.append(x.min()); hi2.append(x.max())
L = max(hi)[0] - min(lo)[0]; L2 = max(hi2) - min(lo2)
for lab, v in (("base", L), (f"control strip dx {DX:+.2f}", L2)):
    print(f"LEN {lab}: {v:.4f} -> {'PASS' if abs(v - 150) <= .005 else 'FAIL'}")
print(f"LEN extremes: aft {max(hi)[0]:.4f} {max(hi)[1]}; fore {min(lo)[0]:.4f} {min(lo)[1]}")
