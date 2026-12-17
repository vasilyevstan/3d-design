"""c15 R3 locate report: the self-intersecting triangle pairs of `L/R wing front top` (the c13ret.py pair rule: BVH
overlap, no shared 1e-4 welded vertex) with each triangle's polygon index, its `wing_source_face` tag and the grid row
that tag names, binned by finished (x 0.5, z 1).
Grid of the joined mesh (closed_return, printed C15LOC by the probe): sheet 1 = `top` 75 rows x 11 columns (rows 0-38
closed_return seal-edge rows t=0, 39-56 closed_return fade rows ending on n2_join's join, 57-74 the brow rows old[k:]);
sheet 2 = `tops` 19 rows x 33 columns (n2_join: tip -> station J); then the perimeter walls; negative tags = the `front
wing` slab (wing_wrap sections out[J:]); 0 = faces added by stitch/extend at the port.
  blender -b <blend> --python c15loc.py -- <out.json> [R1 C1 R2 C2 T0 PR]   (grid sizes, default Build A 75 11 19 33 39 57; c14 67 11 19 33 29 47)"""
import bpy, sys, json
import numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]
R1, C1, R2, C2, T0, PR = map(int, a[1:7]) if len(a) >= 7 else (75, 11, 19, 33, 39, 57)   # T0 seal rows, PR params rows
N1 = 2 * (R1 - 1) * (C1 - 1); N2 = 2 * (R2 - 1) * (C2 - 1)
def label(tag):
    if tag == 0: return ("port", None, None)
    if tag < 0: return ("front wing slab (wing_wrap out[J:])", -tag - 1, None)
    f = tag - 1
    if f < N1:
        q = f // 2; i, j = divmod(q, C1 - 1); side = "skin" if f % 2 == 0 else "lining"
        own = "closed_return seal-edge row" if i < T0 else ("closed_return fade row (n2_join join)" if i < PR else "brow row old[k:] (wing_wrap/brow_grid)")
        return (own + " " + side, i, j)
    f -= N1
    if f < N2:
        q = f // 2; i, j = divmod(q, C2 - 1); side = "skin" if f % 2 == 0 else "lining"
        return ("n2_join tops " + side, i, j)
    return ("perimeter wall", f - N2, None)
R = {}
for L in "LR":
    o = bpy.data.objects[L + " wing front top"]; me = o.data; me.calc_loop_triangles(); M = o.matrix_world
    W = [M @ v.co for v in me.vertices]; T = [tuple(t.vertices) for t in me.loop_triangles]; P = [t.polygon_index for t in me.loop_triangles]
    tags = [d.value for d in me.attributes["wing_source_face"].data] if "wing_source_face" in me.attributes else [0] * len(me.polygons)
    key = np.round(np.array([tuple(p) for p in W]) / 1e-4).astype(np.int64); ids = {}
    vid = [ids.setdefault(tuple(k), len(ids)) for k in key]
    bv = BVHTree.FromPolygons(W, T, epsilon=0.0)
    pairs = [(i, j) for i, j in bv.overlap(bv) if i < j and not ({vid[k] for k in T[i]} & {vid[k] for k in T[j]})]
    cen = lambda t: [round(sum(W[k][c] for k in T[t]) / 3, 4) for c in range(3)]
    rows = []
    for i, j in pairs:
        ci, cj = cen(i), cen(j); c = [(x + y) / 2 for x, y in zip(ci, cj)]
        rows.append({"tri": [i, j], "poly": [P[i], P[j]], "tag": [tags[P[i]], tags[P[j]]], "label": [label(tags[P[i]]), label(tags[P[j]])],
                     "c": [round(v, 4) for v in c], "bin": [round(ci[0] * 2) / 2, round(ci[2])]})
    R[L] = rows
    print("C15LOC %s wing front top: %d self-intersecting pairs" % (L, len(rows)))
json.dump(R, open(out, "w"))
