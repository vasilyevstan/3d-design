"""B6 viewport/camera clip fix, no geometry change.
Blender -b --factory-startup --python-exit-code 1 <in.blend> -P apply_clip.py -- <out.blend>
- every SpaceView3D in every screen: clip_start 1.0 mm, clip_end 2000 mm (BU via the unit scale, float32-rounded);
  views whose saved eye has geometry of the window scene closer than 1 mm + 5 mm or behind it are re-framed (display only):
  view_location = bbox centre of the window scene's meshes, view_distance = 2.5 x bounding radius, rotation kept.
- every camera: clip_start 1.0 mm, clip_end 2000 mm exactly. An ORTHO camera whose in-frame geometry (all mesh vertices
  inside the frame rectangle, either side of the camera) is not >= 5 mm inside 1..2000 is dollied along its own view axis
  so the in-frame depth range is centred at 1000 mm (an ortho image is independent of distance; display only).
  A perspective camera out of range is not moved and is reported (G-CLIP (ii) then fails)."""
import bpy, sys, math
import numpy as np
from mathutils import Vector
OUT = sys.argv[sys.argv.index("--") + 1]
sl = {round(s.unit_settings.scale_length, 9) for s in bpy.data.scenes}
assert len(sl) == 1, "scenes disagree on unit scale %s" % sl
MM = 0.001 / sl.pop()
CS, CE = 1.0 * MM, 2000.0 * MM
wsc = [w.scene for wm in bpy.data.window_managers for w in wm.windows][0]
P = np.array([tuple(o.matrix_world @ Vector(c)) for o in wsc.objects if o.type == "MESH" for c in o.bound_box])
cen = (P.min(0) + P.max(0)) / 2; rad = float(np.linalg.norm(P - cen, axis=1).max())
nv = nf = 0
for scr in bpy.data.screens:
    for a in scr.areas:
        for sp in a.spaces:
            if sp.type != "VIEW_3D":
                continue
            sp.clip_start, sp.clip_end = CS, CE; nv += 1
            r3 = sp.region_3d
            fwd = np.array(r3.view_rotation @ Vector((0, 0, -1)))
            eye = np.array(r3.view_location) - fwd * r3.view_distance
            d = (P - eye) @ fwd
            if r3.view_perspective != "ORTHO" and (d.min() < CS + 5 * MM or d.max() > CE - 5 * MM):
                r3.view_location = Vector(cen); r3.view_distance = 2.5 * rad; nf += 1
cams = []


def verts(sc):
    out = []
    for x in sc.objects:
        if x.type != "MESH" or len(x.data.vertices) == 0:
            continue
        co = np.empty(len(x.data.vertices) * 3); x.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3); M = np.array(x.matrix_world)
        out.append(co @ M[:3, :3].T + M[:3, 3])
    return np.vstack(out)


def in_frame(o, sc, Q):
    """camera-space points Q (N,3); returns (mask in the camera's frame, depth)"""
    c = o.data; fr = c.view_frame(scene=sc); z = -Q[:, 2]
    if c.type == "ORTHO":
        xs = [v.x for v in fr]; ys = [v.y for v in fr]
        return (Q[:, 0] >= min(xs)) & (Q[:, 0] <= max(xs)) & (Q[:, 1] >= min(ys)) & (Q[:, 1] <= max(ys)), z
    xs = [v.x / -v.z for v in fr]; ys = [v.y / -v.z for v in fr]; f = z > 0; zz = np.where(f, z, 1)
    u, w = Q[:, 0] / zz, Q[:, 1] / zz
    return f & (u >= min(xs)) & (u <= max(xs)) & (w >= min(ys)) & (w <= max(ys)), z


for sc in bpy.data.scenes:
    for vl in sc.view_layers:   # matrix_world of a non-window scene is stale until its depsgraph is evaluated
        vl.update()
    V = verts(sc)
    for o in sc.objects:
        if o.type != "CAMERA":
            continue
        o.data.clip_start, o.data.clip_end = CS, CE
        Mi = np.array(o.matrix_world.inverted_safe()); Q = V @ Mi[:3, :3].T + Mi[:3, 3]
        m, z = in_frame(o, sc, Q)
        note = ""
        if m.any() and (z[m].min() < CS + 5 * MM or z[m].max() > CE - 5 * MM):
            if o.data.type == "ORTHO":   # dolly along the view axis: an ortho image does not change with distance
                sh = (z[m].min() + z[m].max()) / 2 - CE / 2
                ax = np.array(o.matrix_world.to_3x3().normalized() @ Vector((0, 0, -1)))
                o.location = o.location + Vector(ax * sh)
                note = " ortho dolly %+.1f mm" % (sh / MM)
            else:
                note = " PERSPECTIVE OUT OF RANGE (not moved)"
        cams.append("%s %g/%g (in-frame depth %.0f..%.0f%s)" % (o.name, CS, CE, z[m].min() if m.any() else -1, z[m].max() if m.any() else -1, note))
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, relative_remap=True)
print("APPLY-CLIP views %d (re-framed %d, centre %s radius %.1f) cameras: %s -> %s" % (nv, nf, cen.round(1).tolist(), rad, "; ".join(cams), OUT))
