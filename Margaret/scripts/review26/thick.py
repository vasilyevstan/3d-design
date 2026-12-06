# Measure the upper hull's shell thickness: rays from every exterior face inward along -normal, counting solid
# entries/exits across all colour parts so internal colour interfaces cancel.
import bpy, bmesh, json, os, sys, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B = os.environ.get("MARGARET_OUT", "yacht-build/v7t")
NAMES = ["Upper_white", "Upper_ink", "Window_ink", "Upper_teak"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bms = []
for n in NAMES:
    bpy.ops.wm.stl_import(filepath=os.path.join(B, n+".stl"))
    o = bpy.context.selected_objects[0]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bms.append((n, bm))
trees = []
for n, bm in bms:
    bm.normal_update(); trees.append(BVHTree.FromBMesh(bm))
big = bmesh.new()
for n, bm in bms:
    tmp = bpy.data.meshes.new("t"); bm.to_mesh(tmp); big.from_mesh(tmp)
big.faces.ensure_lookup_table(); big.normal_update()
EPS = 1e-4
def intervals(tree, o, d, maxd=12.0):
    hs = []; p = o.copy(); trav = 0.0
    while trav < maxd:
        loc, n, i, dist = tree.ray_cast(p, d, maxd-trav)
        if loc is None: break
        trav += dist; hs.append((trav, n.dot(d) > 0)); p = loc+d*EPS; trav += EPS
    iv = []; start = 0.0 if (hs and hs[0][1]) else None
    for t, exiting in hs:
        if exiting and start is not None: iv.append((start, t)); start = None
        elif not exiting and start is None: start = t
    return iv
def thickness(c, nrm):
    for tr in trees:                       # interface face: another part's solid just outside it
        for a, b in intervals(tr, c+nrm*0.05, -nrm, 0.1):
            if a < 0.04: return None
    d = -nrm; o = c+nrm*0.001
    iv = sorted(v for tr in trees for v in intervals(tr, o, d))
    if not iv or iv[0][0] > 0.01: return None
    end = iv[0][1]
    for a, b in iv[1:]:
        if a <= end+0.02: end = max(end, b)
        else: break
    return end-0.001
SEAM = json.load(open(os.path.join(B, "stats.json"))).get("seam", 0.0) if os.path.exists(os.path.join(B, "stats.json")) else 0.0
res = []
for f in big.faces:
    a = f.calc_area()
    if a < 1e-4: continue
    c = f.calc_center_median(); nrm = f.normal.copy()
    t = thickness(c, nrm)
    if t is None: continue
    res.append((c.x, c.y, c.z, nrm.z, a, t))
def zone(r):
    x, y, z, nz, a, t = r
    return "deck/roof (nz>0.6)" if nz > 0.6 else ("topsides/vertical" if abs(nz) <= 0.6 else "downward")
out = {}
for zn in ("deck/roof (nz>0.6)", "topsides/vertical", "downward"):
    rs = [r for r in res if zone(r) == zn]
    if not rs: continue
    A = sum(r[4] for r in rs)
    def frac(lo): return round(100*sum(r[4] for r in rs if r[5] < lo)/A, 1)
    ts = sorted(rs, key=lambda r: r[5])
    # area-weighted percentiles
    acc = 0; p = {}
    for r in ts:
        acc += r[4]
        for q in (5, 25, 50, 75):
            if str(q) not in p and acc >= A*q/100: p[str(q)] = round(r[5], 3)
    out[zn] = {"area_mm2": round(A), "pct_area_below_0.75": frac(0.75), "below_0.85": frac(0.85), "below_1.0": frac(1.0),
               "below_1.2": frac(1.2), "percentiles": p,
               "thinnest": [[round(v, 2) for v in r[:3]]+[round(r[5], 3)] for r in ts[:8]]}
# deck thin map by region: bin thin deck faces by x
thin = [r for r in res if zone(r) == "deck/roof (nz>0.6)" and r[5] < 1.0]
bins = {}
for r in thin:
    k = int(math.floor(r[0]/20.0))*20; bins[k] = bins.get(k, 0)+r[4]
out["deck_area_below_1.0_by_x20"] = {str(k): round(v) for k, v in sorted(bins.items())}
json.dump(out, open(os.path.join(os.path.dirname(__file__) if "__file__" in dir() else ".", "thick_%s.json" % os.path.basename(B) + ""), "w"), indent=1)
print("THICK", json.dumps(out, indent=1))
