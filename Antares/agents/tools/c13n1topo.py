"""c13 N1 record: topology + self-intersections (c13ret.py topo, c9 r2d_si algorithm) of the 7 N1 objects; compare c12 vs c13.
  blender -b <blend> --python c13n1topo.py -- <out.json>"""
import bpy, sys, json
import numpy as np
from mathutils.bvhtree import BVHTree
out = sys.argv[sys.argv.index("--") + 1]; dg = bpy.context.evaluated_depsgraph_get(); MESH = {}
N1 = ["Front intake slot", "Front lower bumper", "Front spoiler lip", "L fog lamp", "L fog lamp frame", "R fog lamp", "R fog lamp frame"]
for n in N1:
    o = bpy.data.objects[n]; e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
    MESH[n] = ([M @ v.co for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles]); e.to_mesh_clear()
def topo(W, T):
    if not T: return {"tris": 0, "open": 0, "multi": 0, "flipped": 0, "collapsed": 0, "tiny": 0, "self_intersections": 0, "si_at": [], "empty": 1}
    P = np.array([tuple(p) for p in W], np.float32).astype(float); key = np.round(P / 1e-4).astype(np.int64); ids = {}
    vid = [ids.setdefault(tuple(k), len(ids)) for k in key]; directed = {}; col = 0
    for t in T:
        a, b, c = vid[t[0]], vid[t[1]], vid[t[2]]
        if a == b or b == c or a == c: col += 1; continue
        for ed in ((a, b), (b, c), (c, a)): directed[ed] = directed.get(ed, 0) + 1
    op = mu = fl = 0
    for (p, q), f in directed.items():
        bb = directed.get((q, p), 0)
        if p > q and bb: continue
        tot = f + bb
        if tot == 1: op += 1
        elif tot > 2: mu += 1
        elif f == 2 or bb == 2: fl += 1
    Ta = np.array(T); area = np.linalg.norm(np.cross(P[Ta[:, 1]] - P[Ta[:, 0]], P[Ta[:, 2]] - P[Ta[:, 0]]), axis=1) / 2
    bv = BVHTree.FromPolygons(W, T, epsilon=0.0)
    pairs = [(i, j) for i, j in bv.overlap(bv) if i < j and not ({vid[k] for k in T[i]} & {vid[k] for k in T[j]})]
    cen = lambda t: [round(sum(W[k][a] for k in T[t]) / 3, 3) for a in range(3)]
    return {"tris": len(T), "open": op, "multi": mu, "flipped": fl, "collapsed": col, "tiny": int(np.sum(area < 1e-10)),
            "self_intersections": len(pairs), "si_at": [cen(i) + cen(j) for i, j in pairs], "empty": 0}
R = {n: topo(*MESH[n]) for n in N1}; json.dump(R, open(out, "w"))
for n in N1: print("N1TOPO", n, {k: v for k, v in R[n].items() if k != "si_at"})
