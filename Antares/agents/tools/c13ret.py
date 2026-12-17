"""c13 gate N2-RETURN on the evaluated meshes (photo-side camera, first-hit rays):
 (i) the L indicator's aft edge at v1130/1140/1150 (largest u whose first hit is `L indicator`, 0.25 px scan + 14 bisections)
     within +-10 px of 478.0/485.2/491.8;  (ii) slant u1150-u1130 = 13.8 +- 5 px;
 (iii) topology (open/multi/flipped/collapsed/tiny) and self-intersecting triangle pairs (BVH overlap, no shared 1e-4 welded
     vertex: c9 r2d_si/topo algorithm) of the 10 N2 objects, with crossing centroids. The per-side SI limit is compared in
     c13retcmp.py against the c12 reading of this same script.
  blender -b <blend> --python c13ret.py -- <out.json>"""
import bpy, sys, json
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = Path(__file__).resolve().parent; sys.path.insert(0, str(T0)); import compare as C
out = sys.argv[sys.argv.index("--") + 1]
cam = json.load(open(T0.parent / "ref/cameras/photo-side.json"))
dg = bpy.context.evaluated_depsgraph_get(); V, F, own = [], [], []; MESH = {}
for o in bpy.context.scene.objects:
    if o.type != "MESH": continue
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
    W = [M @ v.co for v in me.vertices]; T = [tuple(t.vertices) for t in me.loop_triangles]; e.to_mesh_clear()
    MESH[o.name] = (W, T)
    if o.hide_render or "shadow floor" in o.name.lower() or o.name.lower().endswith("glass"): continue
    b = len(V); V += W; F += [tuple(i + b for i in t) for t in T]; own += [o.name] * len(T)
bvh = BVHTree.FromPolygons(V, F, epsilon=0.0)
def first(u, v):
    o, d = C.cam_ray(cam, (u, v)); h = bvh.ray_cast(Vector(o), Vector(d)); return own[h[2]] if h[0] is not None else None
R = {"edge": {}, "next": {}}
for v in (1130, 1140, 1150):
    last = None
    for u in np.arange(300, 700 + 1e-9, .25):
        if first(u, v) == "L indicator": last = u
    if last is None: R["edge"][v] = None; continue
    lo, hi = last, last + .25
    for _ in range(14):
        m = .5 * (lo + hi)
        if first(m, v) == "L indicator": lo = m
        else: hi = m
    R["edge"][v] = float(lo); R["next"][v] = first(hi + .01, v)
PH = {1130: 478.0, 1140: 485.2, 1150: 491.8}
E = R["edge"]; ok_i = all(E[v] is not None and abs(E[v] - PH[v]) <= 10 for v in PH)
sl = E[1150] - E[1130] if E[1150] is not None and E[1130] is not None else float("nan"); ok_ii = abs(sl - 13.8) <= 5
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
N2 = [f"{s} {n}" for s in "LR" for n in ("indicator", "indicator top landing", "lamp surround", "lamp chin", "wing front top")]
R["valid"] = {n: topo(*MESH[n]) for n in N2}
R["slant"] = sl; R["i"] = ok_i; R["ii"] = ok_ii
json.dump(R, open(out, "w"))
print("N2RET edge", {v: None if E[v] is None else round(E[v], 2) for v in PH}, "err", {v: None if E[v] is None else round(E[v] - PH[v], 2) for v in PH},
      "next", R["next"], "(i)", "PASS" if ok_i else "FAIL")
print("N2RET slant %.2f px (ii) %s" % (sl, "PASS" if ok_ii else "FAIL"))
for n in N2: print("N2RET topo", n, {k: v for k, v in R["valid"][n].items() if k != "si_at"})
