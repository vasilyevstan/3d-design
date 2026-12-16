"""c8 gate worker (Blender): per-object hashes and validity, length, and first-hit ray samples for the Item 1 (A-foot bead)
and Item 2 (bottom edge) gates at photo-side, plus the owner-side sweep mask. Variants hide objects or move roster bottoms
in memory before the BVH is built. usage: blender -b <blend> -P c8gates_w.py -- <job.json> <out.npz>"""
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
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
H, MESH = {}, {}
for o in sc.objects:
    h = {"transform": hx(repr([round(x, 6) for r in o.matrix_world for x in r]).encode()),
         "materials": hx(repr([(sl.material.name, [round(c, 5) for c in sl.material.diffuse_color]) if sl.material
                               else None for sl in o.material_slots]).encode()),
         "visibility": hx(repr((bool(o.hide_render), bool(o.hide_viewport), sorted(c.name for c in o.users_collection))).encode()),
         "modifiers": len(getattr(o, "modifiers", []))}
    if o.type == "MESH":
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        vi = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", vi)
        tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get("vertices", tri)
        ev = np.empty(len(me.edges) * 2, dtype=np.int32); me.edges.foreach_get("vertices", ev)
        h["mesh"] = hx(np.round(co, 5).tobytes() + vi.tobytes())
        h["material"] = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else None
        h["tris"] = int(len(me.loop_triangles))
        M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
        vis = not o.hide_render and not re.search(EXCL, o.name) and not any(re.search(EXCL, c.name) for c in o.users_collection) \
            and not any(c.hide_render for c in o.users_collection)
        MESH[o.name] = (W, tri.reshape(-1, 3), ev.reshape(-1, 2), vis, h["material"])
        e.to_mesh_clear()
    H[o.name] = h

# validity on the requested objects: open/non-manifold edges and self-intersecting non-adjacent triangle pairs
valid = {}
for n in job.get("valid", []):
    if n not in MESH:
        continue
    W, T, E, _, _ = MESH[n]
    cnt = {}
    for t in T:
        for i, j in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            k = (min(i, j), max(i, j)); cnt[k] = cnt.get(k, 0) + 1
    nm = sum(1 for c in cnt.values() if c != 2)
    bvh = BVHTree.FromPolygons([Vector(p) for p in W], [tuple(int(i) for i in t) for t in T], epsilon=0.0)
    si = sum(1 for i, j in bvh.overlap(bvh) if i < j and not (set(T[i]) & set(T[j])))
    deg = int(np.sum(np.linalg.norm(np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]]), axis=1) < 1e-10))
    valid[n] = {"tris": int(len(T)), "nonmanifold_edges": int(nm), "self_intersections": int(si), "degenerate": deg}

body = [n for n, m in MESH.items() if m[3]]
xs = np.concatenate([MESH[n][0][:, 0] for n in body]); length = float(xs.max() - xs.min())


def build(var):
    V, F, owner = [], [], []
    for n in body:
        if any(re.search(r, n) for r in var.get("hide", [])):
            continue
        W, T = MESH[n][0].copy(), MESH[n][1]
        mv = var.get("bottom")
        if mv and any(re.search(r, n) for r in mv["names"]):
            sel = (W[:, 2] <= mv["z_from"]) & (W[:, 0] >= mv["x"][0]) & (W[:, 0] <= mv["x"][1])
            if "dz" in mv:
                W[sel, 2] += mv["dz"]
            else:
                W[sel, 2] = mv["z_to"]
        b = len(V); V += [Vector(p) for p in W]; F += [tuple(int(i) + b for i in t) for t in T]; owner += [n] * len(T)
    return BVHTree.FromPolygons(V, F, epsilon=0.0), owner


names = sorted(body); NID = {n: i + 1 for i, n in enumerate(names)}
R = {"hashes": H, "valid": valid, "length": length, "names": names,
     "mat": {n: MESH[n][4] for n in names}, "bounds": {n: [MESH[n][0].min(0).tolist(), MESH[n][0].max(0).tolist()]
                                                        for n in names if len(MESH[n][0])}}
arrs = {}


def cast(bvh, owner, cam, UV):
    ids = np.zeros(len(UV), np.int32); P = np.full((len(UV), 3), np.nan)
    for k, uv in enumerate(UV):
        o, d = cmp.cam_ray(cam, uv); h = bvh.ray_cast(Vector(o), Vector(d))
        if h[0] is not None:
            ids[k] = NID[owner[h[2]]]; P[k] = tuple(h[0])
    return ids, P


for var in job["variants"]:
    bvh, owner = build(var); tag = var["name"]
    for task in var["tasks"]:
        cam = json.loads(Path(task["camera"]).read_text())
        if task["kind"] == "points":     # arbitrary uv list
            UV = np.array(task["uv"], float)
            ids, P = cast(bvh, owner, cam, UV)
            arrs[f"{tag}|{task['key']}|ids"] = ids; arrs[f"{tag}|{task['key']}|P"] = P
        elif task["kind"] == "grid":
            if "objects" in task:    # box = projected union bounds of the named objects + margin px
                B = np.array([R["bounds"][n] for n in task["objects"] if n in R["bounds"]])
                lo, hi = B[:, 0].min(0), B[:, 1].max(0)
                C8 = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
                uv = cmp.project(cam, C8)[0]; m = task["margin"]
                task["box"] = [float(np.floor(uv[:, 0].min() - m)), float(np.ceil(uv[:, 0].max() + m)),
                               float(np.floor(uv[:, 1].min() - m)), float(np.ceil(uv[:, 1].max() + m)), task["step"]]
                R.setdefault("boxes", {})[f"{tag}|{task['key']}"] = task["box"]
            u0, u1, v0, v1, st = task["box"]
            uu, vv = np.meshgrid(np.arange(u0, u1, st), np.arange(v0, v1, st))
            UV = np.column_stack([uu.ravel(), vv.ravel()])
            ids, P = cast(bvh, owner, cam, UV)
            arrs[f"{tag}|{task['key']}|ids"] = ids.reshape(uu.shape); arrs[f"{tag}|{task['key']}|P"] = P.reshape(uu.shape + (3,))
        elif task["kind"] == "bottom":   # per column: lowest body hit, 1 px march then 12 bisections
            us = np.arange(task["u"][0], task["u"][1] + 1e-9, 1.0); v0, v1 = task["v"]
            vb = np.full(len(us), np.nan); idb = np.zeros(len(us), np.int32); Pb = np.full((len(us), 3), np.nan)
            for k, u in enumerate(us):
                hit = None
                for v in np.arange(v1, v0 - 1e-9, -1.0):
                    o, d = cmp.cam_ray(cam, (u, v)); h = bvh.ray_cast(Vector(o), Vector(d))
                    if h[0] is not None:
                        hit = (v, h); break
                if hit is None:
                    continue
                lo, hi, hb = hit[0], hit[0] + 1.0, hit[1]   # lo hits, hi misses
                for _ in range(12):
                    m = 0.5 * (lo + hi); o, d = cmp.cam_ray(cam, (u, m)); h = bvh.ray_cast(Vector(o), Vector(d))
                    if h[0] is not None:
                        lo, hb = m, h
                    else:
                        hi = m
                vb[k] = lo; idb[k] = NID[owner[hb[2]]]; Pb[k] = tuple(hb[0])
            arrs[f"{tag}|{task['key']}|u"] = us; arrs[f"{tag}|{task['key']}|v"] = vb
            arrs[f"{tag}|{task['key']}|ids"] = idb; arrs[f"{tag}|{task['key']}|P"] = Pb
np.savez_compressed(out, **arrs)
out.with_suffix(".json").write_text(json.dumps(R))
print("done", len(arrs))
