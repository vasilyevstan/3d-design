"""c10 construction-check dump (Blender): base and evaluated world meshes of named objects, side-view top lines, lid-shut
section probes and the tail sections of the bumper tracks, for c10checks.py to compare against c9.
usage: blender -b <blend> -P c10dump.py -- <out.npz> [x-offset for the shut sections, finished mm]"""
import bpy, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; sdx = float(a[1]) if len(a) > 1 else 0.0
dg = bpy.context.evaluated_depsgraph_get()
NAMES = ["Rear bumper cover", "Rear bumper rubber moulding", "Rear bumper rubbing strip", "Tail panel inner corner",
         "Tail panel inner corner.001", "L rear bumper pad", "R rear bumper pad", "Tailpipe", "Tailpipe core", "Tail panel inner",
         "Boot lid tail panel", "Tail lamp bridge", "Tail shut strip", "Tail shut web", "Lid side shut web", "Lid side shut web.001",
         "Rear plate bezel", "Rear plate bezel.001", "Rear plate bezel.002", "Rear plate bezel.003", "Rear plate blank",
         "Plate mounting pad", "Boot lock", "L quarter shut backer low", "R quarter shut backer low", "L rear door rubbing strip"] + \
        [s + " " + n for s in "LR" for n in ("smoked lamp lens", "upper optic", "upper optic.001", "lower optic", "lower optic.001",
                                             "rolled rear quarter", "tail corner under lid", "boot lid side rail", "boot gutter web",
                                             "boot gutter landing")]
arr = {}
EVT = {}
for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None:
        continue
    M = np.array(o.matrix_world)
    co = np.array([v.co[:] for v in o.data.vertices]); arr["base|" + n] = co @ M[:3, :3].T + M[:3, 3]
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
    W = np.array([(e.matrix_world @ v.co)[:] for v in me.vertices]); T = np.array([t.vertices[:] for t in me.loop_triangles])
    arr["evW|" + n] = W; arr["evT|" + n] = T; EVT[n] = (W, T); e.to_mesh_clear()


def bvh_of(names):
    V, F = [], []
    for n in names:
        if n not in EVT: continue
        W, T = EVT[n]; b = len(V); V += [Vector(p) for p in W]; F += [tuple(int(i) + b for i in t) for t in T]
    return BVHTree.FromPolygons(V, F, epsilon=0.0)


# bumper tracks: outer contour of each part at its mid height, by rays aimed at (40, 0) from outside, every 0.02 deg
for n, z in (("Rear bumper cover", None), ("Rear bumper rubber moulding", None), ("Rear bumper rubbing strip", None)):
    if n not in EVT: continue
    W, _ = EVT[n]; t = bvh_of([n])
    zs = [np.percentile(W[:, 2], q) for q in (25, 50, 75)]
    for zi, zz in enumerate(zs):
        pts = []
        for th in np.arange(-60, 60.0001, .01):
            r = np.radians(th); d = Vector((-np.cos(r), -np.sin(r), 0)); o = Vector((40, 0, zz)) - d * 60
            h = t.ray_cast(o, d)
            pts.append(h[0][:] if h[0] is not None else (np.nan,) * 3)
        arr[f"track|{n}|{zi}"] = np.array(pts)
# side-view top line (max z over y) of the rolled quarter and the lid, x 58..70 every 0.02
for n in ("L rolled rear quarter", "R rolled rear quarter", "Boot lid tail panel"):
    if n not in EVT: continue
    t = bvh_of([n]); W, _ = EVT[n]; ys = np.arange(W[:, 1].min(), W[:, 1].max() + 1e-9, .05); top = []
    for x in np.arange(58, 70.0001, .02):
        best = np.nan
        for y in ys:
            h = t.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))
            if h[0] is not None and not (best >= h[0].z): best = h[0].z
        top.append((x, best))
    arr["top|" + n] = np.array(top)
# lid-shut sections at x (c9 frame) 67.6 / 67.85 / 68.1 plus sdx: vertical and lateral first-hit depths over the shut
allb = bvh_of(list(EVT))
for xs in (67.6, 67.85, 68.1):
    x = xs + sdx; v, l = [], []
    for y in np.arange(-30, 30.0001, .02):
        h = allb.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1))); v.append((y, h[0].z if h[0] is not None else -99))
    for z in np.arange(14, 32.0001, .02):
        for s in (-1, 1):
            h = allb.ray_cast(Vector((x, s * 60, z)), Vector((0, -s, 0))); l.append((s, z, abs(h[0].y) if h[0] is not None else -99))
    arr[f"secv|{xs}"] = np.array(v); arr[f"secl|{xs}"] = np.array(l)
np.savez_compressed(out, **arr)
print("c10dump done", len(arr))
