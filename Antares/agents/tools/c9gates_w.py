"""c9 gate worker (Blender): per-object hashes, topology (check_mesh rules) and self-intersections for named objects,
length, and first-hit ray tasks at a camera. Variants mutate world vertices in memory before the BVH is built (the
negative controls): hide objects, shift x by a named field, replace an object's mesh by the same object of another blend.
usage: blender -b <blend> -P c9gates_w.py -- <job.json> <out.npz>"""
import bpy, sys, json, hashlib, re
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as cmp  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]; job = json.loads(Path(a[0]).read_text()); out = Path(a[1])
EXCL = r"(?i)shadow floor|not for print|glass$"
hx = lambda b: hashlib.sha256(b).hexdigest()[:16]
sc = bpy.context.scene


def evaluated(objs):
    dg = bpy.context.evaluated_depsgraph_get(); res = {}
    for o in objs:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        vi = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", vi)
        tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get("vertices", tri)
        M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
        res[o.name] = (co, vi, tri.reshape(-1, 3), W)
        e.to_mesh_clear()
    return res


for spec in job.get("mutate", []):      # regression control: move a named object's mesh vertices before hashing
    me = bpy.data.objects[spec["name"]].data
    for v in me.vertices: v.co += Vector(spec["d"])
    me.update()
H, MESH = {}, {}
EV = evaluated(list(sc.objects))
for o in sc.objects:
    h = {"transform": hx(repr([round(x, 6) for r in o.matrix_world for x in r]).encode()),
         "materials": hx(repr([(sl.material.name, [round(c, 5) for c in sl.material.diffuse_color]) if sl.material
                               else None for sl in o.material_slots]).encode()),
         "visibility": hx(repr((bool(o.hide_render), bool(o.hide_viewport), sorted(c.name for c in o.users_collection))).encode()),
         "modifiers": hx(repr([(m.type, m.name) for m in getattr(o, "modifiers", [])]).encode())}
    if o.name in EV:
        co, vi, tri, W = EV[o.name]
        h["mesh"] = hx(np.round(co, 5).tobytes() + vi.tobytes()); h["tris"] = int(len(tri))
        h["material"] = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else None
        vis = not o.hide_render and not re.search(EXCL, o.name) and not any(re.search(EXCL, c.name) for c in o.users_collection) \
            and not any(c.hide_render for c in o.users_collection)
        MESH[o.name] = [W, tri, vis, h["material"]]
    H[o.name] = h


def topo(W, T):
    """check_mesh.py rules on the float32 world triangles: weld 1e-4; open, multi, flipped edges; collapsed; tiny (<1e-10 mm^2)."""
    P = W.astype(np.float32).astype(float); ids = {}; directed = {}; collapsed = 0
    key = np.round(P / 1e-4).astype(np.int64)
    vid = [ids.setdefault(tuple(k), len(ids)) for k in key]
    for t in T:
        a_, b_, c_ = vid[t[0]], vid[t[1]], vid[t[2]]
        if a_ == b_ or b_ == c_ or a_ == c_:
            collapsed += 1; continue
        for e in ((a_, b_), (b_, c_), (c_, a_)):
            directed[e] = directed.get(e, 0) + 1
    op = mu = fl = 0
    for (p, q), f in directed.items():
        b = directed.get((q, p), 0)
        if p > q and b:
            continue
        tot = f + b
        if tot == 1: op += 1
        elif tot > 2: mu += 1
        elif f == 2 or b == 2: fl += 1
    area = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) / 2
    bvh = BVHTree.FromPolygons([Vector(p) for p in W], [tuple(int(i) for i in t) for t in T], epsilon=0.0)
    si = sum(1 for i, j in bvh.overlap(bvh) if i < j and not (set(vid[k] for k in T[i]) & set(vid[k] for k in T[j])))
    return {"tris": int(len(T)), "open": op, "multi": mu, "flipped": fl, "collapsed": collapsed,
            "tiny": int(np.sum(area < 1e-10)), "self_intersections": int(si)}


valid = {n: topo(MESH[n][0], MESH[n][1]) for n in job.get("valid", []) if n in MESH}
body = [n for n, m in MESH.items() if m[2]]
xs = np.concatenate([MESH[n][0][:, 0] for n in body]); length = float(xs.max() - xs.min())
names = sorted(body); NID = {n: i + 1 for i, n in enumerate(names)}
R = {"hashes": H, "valid": valid, "length": length, "xmin": float(xs.min()), "xmax": float(xs.max()), "names": names,
     "mat": {n: MESH[n][3] for n in names}, "scale": sc.get("antares_scale"), "shift_x": sc.get("antares_shift_x"),
     "blend": bpy.data.filepath, "bounds": {n: [MESH[n][0].min(0).tolist(), MESH[n][0].max(0).tolist()] for n in names}}


# ---------------------------------------------------------------------------------------------------- mutations
def pchip(xk, yk, x):
    xk, yk = np.asarray(xk, float), np.asarray(yk, float); h = np.diff(xk); d = np.diff(yk) / h; n = len(xk)
    m = np.zeros(n)
    for k in range(1, n - 1):
        if d[k - 1] * d[k] > 0:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]; m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    def end(h0, h1, d0, d1):
        v = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
        if np.sign(v) != np.sign(d0): return 0.0
        if np.sign(d0) != np.sign(d1) and abs(v) > abs(3 * d0): return 3 * d0
        return v
    m[0] = end(h[0], h[1], d[0], d[1]); m[-1] = end(h[-1], h[-2], d[-1], d[-2])
    x = np.clip(np.asarray(x, float), xk[0], xk[-1]); k = np.clip(np.searchsorted(xk, x) - 1, 0, n - 2)
    t = (x - xk[k]) / h[k]; h00 = 2 * t**3 - 3 * t**2 + 1; h10 = t**3 - 2 * t**2 + t; h01 = -2 * t**3 + 3 * t**2; h11 = t**3 - t**2
    return h00 * yk[k] + h10 * h[k] * m[k] + h01 * yk[k + 1] + h11 * h[k] * m[k + 1]


def bulge(W, spec):
    """+dx (finished) on the vertices in the |y| window with x > x_min: a smooth bump (sin^2 over the window)."""
    y = np.abs(W[:, 1]); y0, y1 = spec["y"]; sel = (y >= y0) & (y <= y1) & (W[:, 0] > spec.get("x_min", 60))
    t = (y[sel] - y0) / (y1 - y0); W[sel, 0] += spec["dx"] * np.sin(np.pi * t) ** 2 if spec.get("smooth") else spec["dx"]
    return W


def apply_variant(var):
    M = {n: [m[0].copy(), m[1]] for n, m in MESH.items() if m[2]}
    for n in list(M):
        if any(re.search(r, n) for r in var.get("hide", [])):
            del M[n]
    for spec in var.get("bulge", []):
        for n in M:
            if re.search(spec["names"], n):
                M[n][0] = bulge(M[n][0], spec)
    for spec in var.get("inject", []):     # replace object `name` by the same-named object of another blend (world verts, tris)
        d = np.load(spec["npz"]); M[spec["name"]] = [d["W"], d["T"]]
    for spec in var.get("translate", []):
        for n in M:
            if re.search(spec["names"], n):
                M[n][0] = M[n][0] + np.array(spec["d"])
    if "core" in var:                       # keep only triangles of the named objects whose three corners satisfy |y| <= core
        c = var["core"]; keep = {}
        for n in M:
            if re.search(c["names"], n):
                W, T = M[n]; ok = np.all(np.abs(W[T, 1]) <= c["y"], axis=1); keep[n] = [W, T[ok]]
        M = keep
    return M


def build(M):
    V, F, owner = [], [], []
    for n, (W, T) in M.items():
        if len(T) == 0:
            continue
        b = len(V); V += [Vector(p) for p in W]; F += [tuple(int(i) + b for i in t) for t in T]; owner += [n] * len(T)
    for n in M:
        NID.setdefault(n, len(NID) + 1)
    return BVHTree.FromPolygons(V, F, epsilon=0.0), owner


arrs = {}


def hit(bvh, cam, uv):
    o, d = cmp.cam_ray(cam, uv); return bvh.ray_cast(Vector(o), Vector(d))


for var in job["variants"]:
    M = apply_variant(var); bvh, owner = build(M); tag = var["name"]
    for spec in var.get("dump", []):        # save an object's world mesh for an inject control in another blend
        np.savez(spec["npz"], W=M[spec["name"]][0], T=M[spec["name"]][1])
    for task in var["tasks"]:
        cam = json.loads(Path(task["camera"]).read_text()); key = f"{tag}|{task['key']}"
        if task["kind"] == "points":
            UV = np.array(task["uv"], float); ids = np.zeros(len(UV), np.int32); P = np.full((len(UV), 3), np.nan)
            for k, uv in enumerate(UV):
                h = hit(bvh, cam, uv)
                if h[0] is not None:
                    ids[k] = NID[owner[h[2]]]; P[k] = tuple(h[0])
            arrs[key + "|ids"] = ids; arrs[key + "|P"] = P
        elif task["kind"] == "rowmax":      # per image row: the largest u with a hit (march 1 px from u1 down, 14 bisections)
            vs = np.array(task["v"], float); u0, u1 = task["u"]; sign = task.get("dir", 1)
            ub = np.full(len(vs), np.nan); idb = np.zeros(len(vs), np.int32); Pb = np.full((len(vs), 3), np.nan)
            for k, v in enumerate(vs):
                first = None
                us = np.arange(u1, u0 - 1e-9, -1.0) if sign > 0 else np.arange(u0, u1 + 1e-9, 1.0)
                for u in us:
                    h = hit(bvh, cam, (u, v))
                    if h[0] is not None:
                        first = (u, h); break
                if first is None:
                    continue
                lo, hi_, hb = first[0], first[0] + sign, first[1]
                for _ in range(14):
                    m = 0.5 * (lo + hi_); h = hit(bvh, cam, (m, v))
                    if h[0] is not None: lo, hb = m, h
                    else: hi_ = m
                ub[k] = lo; idb[k] = NID[owner[hb[2]]]; Pb[k] = tuple(hb[0])
            arrs[key + "|u"] = ub; arrs[key + "|ids"] = idb; arrs[key + "|P"] = Pb
        elif task["kind"] == "ownedge":     # per row: the largest u whose FIRST hit is owned by `owner` (0.5 px scan, 14 bisections)
            vs = np.array(task["v"], float); u0, u1 = task["u"]; tgt = task["owner"]
            ub = np.full(len(vs), np.nan); nxt = np.zeros(len(vs), np.int32)
            own = lambda h: h[0] is not None and owner[h[2]] == tgt
            for k, v in enumerate(vs):
                us = np.arange(u0, u1 + 1e-9, 0.5); last = None
                for u in us:
                    if own(hit(bvh, cam, (u, v))): last = u
                if last is None:
                    continue
                lo, hi_ = last, last + 0.5
                for _ in range(14):
                    m = 0.5 * (lo + hi_)
                    if own(hit(bvh, cam, (m, v))): lo = m
                    else: hi_ = m
                ub[k] = lo; h = hit(bvh, cam, (hi_ + 0.01, v)); nxt[k] = NID[owner[h[2]]] if h[0] is not None else 0
            arrs[key + "|u"] = ub; arrs[key + "|next"] = nxt
        elif task["kind"] == "radial":      # silhouette along rays from an interior point: last hit before the first miss
            c = np.array(task["c"], float); th = np.radians(np.array(task["deg"], float)); rmax = task["r"]
            UV = np.full((len(th), 2), np.nan); idr = np.zeros(len(th), np.int32); Pr = np.full((len(th), 3), np.nan)
            for k, t in enumerate(th):
                dvec = np.array([np.cos(t), -np.sin(t)]); r = 0.0; hb = hit(bvh, cam, c)
                if hb[0] is None:
                    continue
                while r < rmax:
                    h = hit(bvh, cam, c + (r + .5) * dvec)
                    if h[0] is None: break
                    r += .5; hb = h
                lo, hi_ = r, r + .5
                for _ in range(14):
                    m = .5 * (lo + hi_); h = hit(bvh, cam, c + m * dvec)
                    if h[0] is not None: lo, hb = m, h
                    else: hi_ = m
                UV[k] = c + lo * dvec; idr[k] = NID[owner[hb[2]]]; Pr[k] = tuple(hb[0])
            arrs[key + "|uv"] = UV; arrs[key + "|ids"] = idr; arrs[key + "|P"] = Pr
R["names_all"] = sorted(NID, key=lambda n: NID[n])
np.savez_compressed(out, **arrs)
out.with_suffix(".json").write_text(json.dumps(R))
print("done", len(arrs))
