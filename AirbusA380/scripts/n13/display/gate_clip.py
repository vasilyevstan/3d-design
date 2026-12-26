"""B6 G-CLIP (i)+(ii). Blender -b --factory-startup --python-exit-code 1 -P gate_clip.py -- <blend> <out.json>
Opens <blend> with Load UI ON (wm.open_mainfile load_ui=True), then:
 (i)  every SpaceView3D in every screen and every camera reads clip_start 1.0 mm / clip_end 2000 mm (BU via unit scale, tol 1e-6)
 (ii) views: every world-bbox corner of every MESH object of every scene lies inside the view's clip range
      (perspective: depth in [clip_start, clip_end]; ortho: |depth| <= clip_end);
      cameras: geometry in the camera's frame (all mesh vertices inside the frame; perspective: in front of the camera;
      ortho: either side, since the ortho frame is a box) is >= 5 mm clear of both clips; a camera seeing nothing fails.
 (iii) is the flicker reader (render_b5m.py + blob_b6.py)."""
import bpy, sys, json
import numpy as np
A = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=A[0], load_ui=True)
OUTJ = A[1]
sl = {round(s.unit_settings.scale_length, 9) for s in bpy.data.scenes}; MM = 0.001 / sl.pop()
CS, CE = 1.0 * MM, 2000.0 * MM
R = dict(file=bpy.data.filepath, views=[], cameras=[], i_fail=[], ii_fail=[])
P = []
for sc in [w.scene for wm in bpy.data.window_managers for w in wm.windows][:1]:
    for o in sc.objects:
        if o.type == "MESH":
            P += [o.matrix_world @ __import__("mathutils").Vector(c) for c in o.bound_box]
P = np.array([tuple(p) for p in P]); PH = np.c_[P, np.ones(len(P))]
for scr in bpy.data.screens:
    for a in scr.areas:
        for sp in a.spaces:
            if sp.type != "VIEW_3D":
                continue
            r3 = sp.region_3d  # view_matrix is only refreshed on redraw: derive the eye from the saved view fields
            from mathutils import Vector
            fwd = np.array(r3.view_rotation @ Vector((0, 0, -1)))
            eye = np.array(r3.view_location) - fwd * r3.view_distance
            d = (P - eye) @ fwd
            v = dict(screen=scr.name, clip_start=sp.clip_start, clip_end=sp.clip_end, persp=r3.view_perspective,
                     depth_min=float(d.min()), depth_max=float(d.max()))
            R["views"].append(v)
            if abs(sp.clip_start - CS) > 1e-6 * CS or abs(sp.clip_end - CE) > 1e-6 * CE:
                R["i_fail"].append("view %s %g/%g" % (scr.name, sp.clip_start, sp.clip_end))
            ok = (d.min() >= sp.clip_start and d.max() <= sp.clip_end) if r3.view_perspective != "ORTHO" else np.abs(d).max() <= sp.clip_end
            if not ok:
                R["ii_fail"].append("view %s depth %.1f..%.1f outside %g..%g" % (scr.name, d.min(), d.max(), sp.clip_start, sp.clip_end))
def verts(sc):
    out = []
    for x in sc.objects:
        if x.type != "MESH" or len(x.data.vertices) == 0:
            continue
        co = np.empty(len(x.data.vertices) * 3); x.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3); M = np.array(x.matrix_world)
        out.append(co @ M[:3, :3].T + M[:3, 3])
    return np.vstack(out)


for sc in bpy.data.scenes:
    for vl in sc.view_layers:   # matrix_world of a non-window scene is stale until its depsgraph is evaluated
        vl.update()
    V = verts(sc)
    for o in sc.objects:
        if o.type != "CAMERA":
            continue
        c = o.data
        Mi = np.array(o.matrix_world.inverted_safe()); Q = V @ Mi[:3, :3].T + Mi[:3, 3]; z = -Q[:, 2]
        fr = c.view_frame(scene=sc)
        if c.type == "ORTHO":   # ortho frame is a box: geometry on either side of the camera counts
            xs = [v.x for v in fr]; ys = [v.y for v in fr]; u, w = Q[:, 0], Q[:, 1]; front = np.ones(len(z), bool)
        else:
            xs = [v.x / -v.z for v in fr]; ys = [v.y / -v.z for v in fr]; front = z > 0; zz = np.where(front, z, 1)
            u, w = Q[:, 0] / zz, Q[:, 1] / zz
        inside = front & (u >= min(xs)) & (u <= max(xs)) & (w >= min(ys)) & (w <= max(ys))
        zi = z[inside]
        e = dict(scene=sc.name, camera=o.name, type=c.type, clip_start=c.clip_start, clip_end=c.clip_end, n_in_view=int(inside.sum()),
                 near=float(zi.min()) if len(zi) else None, far=float(zi.max()) if len(zi) else None)
        R["cameras"].append(e)
        if abs(c.clip_start - CS) > 1e-6 * CS or abs(c.clip_end - CE) > 1e-6 * CE:
            R["i_fail"].append("camera %s %g/%g" % (o.name, c.clip_start, c.clip_end))
        if not len(zi):
            R["ii_fail"].append("camera %s sees no geometry" % o.name)
        elif not (zi.min() >= c.clip_start + 5 * MM and zi.max() <= c.clip_end - 5 * MM):
            R["ii_fail"].append("camera %s geometry %.1f..%.1f not 5 mm inside %g..%g" % (o.name, zi.min(), zi.max(), c.clip_start, c.clip_end))
R["i"] = "PASS" if not R["i_fail"] else "FAIL"
R["ii"] = "PASS" if not R["ii_fail"] else "FAIL"
json.dump(R, open(OUTJ, "w"), indent=1)
print("G-CLIP (i) %s: %d views, %d cameras%s" % (R["i"], len(R["views"]), len(R["cameras"]), (" | " + "; ".join(R["i_fail"][:4])) if R["i_fail"] else ""))
print("G-CLIP (ii) %s%s" % (R["ii"], (" | " + "; ".join(R["ii_fail"][:4])) if R["ii_fail"] else ""))
for v in R["views"]:
    print("   view %-14s %g/%g %s depth %.1f..%.1f" % (v["screen"], v["clip_start"], v["clip_end"], v["persp"], v["depth_min"], v["depth_max"]))
for c in R["cameras"]:
    print("   cam %-24s %g/%g in-view vertices corners %d near %s far %s" % (c["camera"], c["clip_start"], c["clip_end"], c["n_in_view"],
          None if c["near"] is None else round(c["near"], 1), None if c["far"] is None else round(c["far"], 1)))
