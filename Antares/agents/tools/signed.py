"""Signed separation E3 (L2.4 ruling D9; c2 L2.5 item 3): bonnet-skin underside minus lamp-part top.

  Blender -b <blend> --factory-startup --python-exit-code 1 -P signed.py -- <out.json> [--ref <e3 ref.json>]
          [--freeze <e3 ref.json>] [--sites <sites.npz>] [--mutate <json>] [--cov-basis <basis.npz>]
          [--freeze-cov <basis.npz> --build-py <build.py>]

Parts: every `^[RL] (headlamp|indicator|lamp surround|lamp chin|headlamp top landing|indicator top landing)$` present
(a part named in the ref but missing = FAIL). Grid: vertical rays every 0.03 (x) x 0.035 (y), anchored at the part's L2.4
bbox min from the ref (own bbox min when the ref has no such part), covering the union of the ref and candidate bboxes.
At a site where the part has a hit (its top = first hit from above) and the skin has >= 2 hits: sep = skin underside (second
hit from above) - part top; every sep must be >= +0.20. A part hit under exactly 1 skin hit = FAIL (ambiguous). A part
with no such site is recorded "disjoint". BVHTree.overlap(part, Bonnet skin) must be 0 pairs. Coverage: each top landing
keeps >= 90 % of its own L2.4 sites (from the ref) on that frozen grid; with --cov-basis (L2.5-b P3) the basis is, per
landing in the npz, the L2.4 sites the accepted item-2 build still covered (the ref's sites otherwise).
--freeze-cov writes that basis from this blend (run it on the accepted item-2 build, with --ref): per top landing the ref's
sites it covers, plus the blend's and --build-py's sha256.
--freeze writes the ref (bbox mins and the top landings' sites) from this blend (run it on the L2.4 base).
--mutate {"ops": [{"op": "delete", "regex": ...}, {"op": "delete_faces", "regex": ..., "abs_y_gt": ...}]} deletes matching
objects, or their faces whose world centroid has |y| above the bound, first (controls).
Exit 0 = tool health; RESULT: PASS / FAIL is the gate.
"""
import bpy, sys, json, re, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]
out = a[0]
opt = {k: a[a.index(k) + 1] for k in ("--ref", "--freeze", "--sites", "--mutate", "--cov-basis", "--freeze-cov", "--build-py") if k in a}
PART = re.compile(r"^[RL] (headlamp|indicator|lamp surround|lamp chin|headlamp top landing|indicator top landing)$")
LAND = re.compile(r"top landing$")
DX, DY, SEP, COV = 0.03, 0.035, 0.20, 0.90
if "--mutate" in opt:
    for op in json.loads(opt["--mutate"])["ops"]:
        if op["op"] == "delete":
            for o in [o for o in bpy.data.objects if re.match(op["regex"], o.name)]:
                bpy.data.objects.remove(o)
        elif op["op"] == "delete_faces":
            import bmesh
            for o in [o for o in bpy.data.objects if re.match(op["regex"], o.name)]:
                bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
                dead = [f for f in bm.faces if abs((M @ f.calc_center_median()).y) > op["abs_y_gt"]]
                print("MUTATE delete_faces", o.name, len(dead), "of", len(bm.faces))
                bmesh.ops.delete(bm, geom=dead, context="FACES"); bm.to_mesh(o.data); bm.free(); o.data.update()
dg = bpy.context.evaluated_depsgraph_get()
def bvh(o):
    me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]
    return BVHTree.FromPolygons([tuple(p) for p in V], [tuple(f.vertices) for f in me.polygons]), np.array([tuple(v) for v in V])
skin, _ = bvh(bpy.data.objects["Bonnet skin"])
def hits(t, x, y):
    zs = []; z = 60.0
    while True:
        h = t.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)))
        if h[0] is None: return zs
        zs.append(h[0].z); z = h[0].z - 1e-5
ref = json.load(open(opt["--ref"])) if "--ref" in opt else {"parts": {}}
CB = np.load(opt["--cov-basis"]) if "--cov-basis" in opt else None
key = lambda nm: nm.replace(" ", "_")
fcov = {}
names = sorted(o.name for o in bpy.data.objects if o.type == "MESH" and PART.match(o.name))
res, fails, sites_out, frz = {}, [], {}, {"parts": {}}
for nm in sorted(set(names) | set(ref["parts"])):
    o = bpy.data.objects.get(nm)
    if o is None:
        res[nm] = {"present": False}; fails.append(f"{nm}: missing")
        if LAND.search(nm):   # a missing top landing keeps none of its basis
            res[nm]["coverage"] = 0.0; fails.append(f"{nm}: coverage 0.0000 < {COV}")
        continue
    t, V = bvh(o)
    lo, hi = V.min(0), V.max(0)
    r = ref["parts"].get(nm)
    x0, y0 = (r["min"][0], r["min"][1]) if r else (float(lo[0]), float(lo[1]))
    xe, ye = max(hi[0], r["max"][0]) if r else hi[0], max(hi[1], r["max"][1]) if r else hi[1]
    i0, j0 = int(np.floor((lo[0] - x0) / DX)), int(np.floor((lo[1] - y0) / DY))
    i1, j1 = int(np.ceil((xe - x0) / DX)), int(np.ceil((ye - y0) / DY))
    S, amb, own = [], 0, []
    for i in range(min(i0, 0), i1 + 1):
        x = x0 + i * DX
        for j in range(min(j0, 0), j1 + 1):
            y = y0 + j * DY
            lh = hits(t, x, y)
            if not lh: continue
            sh = hits(skin, x, y)
            if len(sh) == 1: amb += 1; continue
            if len(sh) < 2: continue
            S.append((x, y, lh[0], sh[1] - lh[0])); own.append((i, j))
    ov = len(t.overlap(skin))
    e = {"present": True, "n": len(S), "ambiguous": amb, "overlap_pairs": ov}
    if S:
        A = np.array(S); k = int(A[:, 3].argmin())
        e.update({"min": round(float(A[k, 3]), 4), "at": [round(float(v), 3) for v in A[k, :3]],
                  "neg": int((A[:, 3] < 0).sum()), "below": int((A[:, 3] < SEP).sum()), "p5": round(float(np.percentile(A[:, 3], 5)), 4)})
        sites_out[nm] = A
        if e["min"] < SEP: fails.append(f"{nm}: min sep {e['min']} < {SEP} ({e['below']} sites)")
    else:
        e["disjoint"] = True
    if amb: fails.append(f"{nm}: {amb} ambiguous sites (1 skin hit)")
    if ov: fails.append(f"{nm}: {ov} overlap pairs with Bonnet skin")
    if LAND.search(nm) and r and "sites" in r:
        rs = set(map(tuple, r["sites"]))
        if CB is not None and key(nm) in CB.files:
            rs = set(map(tuple, CB[key(nm)].tolist())); e["coverage_basis"] = "cov-basis"
        c = len(rs & set(own)) / len(rs) if rs else 1.0   # no basis sites: nothing to keep
        e["coverage"] = round(c, 4); e["basis_n"] = len(rs)
        fcov[key(nm)] = np.array(sorted(set(map(tuple, r["sites"])) & set(own)), dtype=np.int64).reshape(-1, 2)
        if c < COV: fails.append(f"{nm}: coverage {c:.4f} < {COV}")
    frz["parts"][nm] = {"min": [float(lo[0]), float(lo[1])], "max": [float(hi[0]), float(hi[1])]}
    if LAND.search(nm): frz["parts"][nm]["sites"] = own
    res[nm] = e
    print("SIGNED", nm, e)
for nm in ref["parts"]:
    if LAND.search(nm) and nm in res and res[nm].get("present") and "coverage" not in res[nm]:
        fails.append(f"{nm}: no coverage reading")
if "--freeze" in opt: json.dump(frz, open(opt["--freeze"], "w"))
if "--freeze-cov" in opt:
    import hashlib
    sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
    np.savez_compressed(opt["--freeze-cov"], **fcov, blend_sha256=np.array(sha(bpy.data.filepath)),
                        build_py_sha256=np.array(sha(opt["--build-py"]) if "--build-py" in opt else ""))
    print("FROZE coverage basis", {k: len(v) for k, v in fcov.items()})
if "--sites" in opt: np.savez_compressed(opt["--sites"], **{k.replace(" ", "_"): v for k, v in sites_out.items()})
json.dump({"parts": res, "failing": fails, "result": "FAIL" if fails else "PASS"}, open(out, "w"), indent=1)
for f in fails: print("E3 FAIL", f)
print("RESULT:", "FAIL" if fails else "PASS")
