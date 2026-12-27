"""N14 S1 PREP: D2/D3 pose dump. Blender -b <display blend> -P n14_pose_reader.py -- OUT.npz
Dumps, per scene (Stand, Table) and per main hand, the world-frame tyre (bogie charcoal) mesh of the display set plus the airframe
(fore-white) world matrix, so n14_pose_post.py can read axle centres (D2 drop, D3 axle-vector attitude) with numpy/trimesh.
Display objects only ('(display)' suffix, the published clip set)."""
import sys
import bpy
import numpy as np

OUT = sys.argv[sys.argv.index("--") + 1]
D = {}
for sc in bpy.data.scenes:
    dg = bpy.context.evaluated_depsgraph_get()
    disp = [o for o in sc.objects if o.type == "MESH" and o.name.endswith("(display)")]
    if not disp:
        disp = [o for o in sc.objects if o.type == "MESH"]
    fw = [o for o in disp if o.name.startswith("fore-white")][0]
    D["%s|airframe_M" % sc.name] = np.array(fw.matrix_world)
    for h in ("WR", "WL", "BR", "BL"):
        for part in ("A", "B"):
            ob = [o for o in disp if o.name.startswith("%s-bogie-%s-charcoal" % (h, part))]
            if not ob:
                continue
            o = ob[0]
            M = np.array(o.matrix_world)
            v = np.array([x.co[:] for x in o.data.vertices])
            o.data.calc_loop_triangles()
            f = np.array([t.vertices[:] for t in o.data.loop_triangles])
            D["%s|%s|%s|v" % (sc.name, h, part)] = (np.c_[v, np.ones(len(v))] @ M.T)[:, :3]
            D["%s|%s|%s|f" % (sc.name, h, part)] = f
np.savez_compressed(OUT, **D)
print("POSE DUMP", OUT, len(D))
