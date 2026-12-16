"""c7 C1 packet Blender worker (run by c7packet.py): one blend + mutation ops -> probe JSON / npz.

  Blender -b --factory-startup <blend> --python-exit-code 1 -P c7probe.py -- <job.json>

job = {"out": dir, "muts": [ops], "axle": design x of the rear axle for the c7 probes, "tasks": [...],
       "base_npz": optional c6 dump for the cmp task, "cams": {name: camera dict}, "tw": [names for two-way]}
Mutations act on base mesh data (world coordinates) before evaluation; they are the packet's control fixtures.
"""
import bpy, bmesh, sys, json, math, re
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

F = 1.0200238725679893
XO = -1.5017904043197632
ARC_Z, AR = 9.35, 11.6
job = json.loads(open(sys.argv[sys.argv.index("--") + 1]).read())
OUT = job["out"]
RES = {"muts": job.get("muts", [])}


def objs(spec):
    if isinstance(spec, list):
        return [bpy.data.objects[n] for n in spec if n in bpy.data.objects]
    rx = re.compile(spec)
    return [o for o in bpy.data.objects if rx.fullmatch(o.name)]


def sel(o, w):
    """vertex selector on world coordinates: w = {x:[lo,hi], y:[..], z:[..], absy:[..], r:[cx,cz,lo,hi], idx:[...]}"""
    M = o.matrix_world
    out = []
    for v in o.data.vertices:
        p = M @ v.co
        ok = True
        for k, ax in (("x", 0), ("y", 1), ("z", 2)):
            if k in w and not (w[k][0] <= p[ax] <= w[k][1]):
                ok = False
        if "absy" in w and not (w["absy"][0] <= abs(p.y) <= w["absy"][1]):
            ok = False
        if "r" in w:
            cx, cz, lo, hi = w["r"]
            if not (lo <= math.hypot(p.x - cx, p.z - cz) <= hi):
                ok = False
        if "idx" in w and v.index not in w["idx"]:
            ok = False
        if ok:
            out.append(v)
    return out


def mutate(m):
    op = m["op"]
    if op == "delete_obj":
        for o in objs(m["obj"]):
            bpy.data.objects.remove(o, do_unlink=True)
        return
    if op == "empty_x":   # move an empty (pivot) to a world x
        for o in objs(m["obj"]):
            o.matrix_world.translation.x = m["x"]
        return
    if op == "add_box":   # a free box (control fixture): centre c, size d, name
        me = bpy.data.meshes.new(m["name"]); cx, cy, cz = m["c"]; dx, dy, dz = (v / 2 for v in m["d"])
        vs = [(cx + sx * dx, cy + sy * dy, cz + sz * dz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        me.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        ob = bpy.data.objects.new(m["name"], me); bpy.context.scene.collection.objects.link(ob)
        return
    for o in objs(m["obj"]):
        if o.type != "MESH":
            continue
        if o.data.users > 1:
            o.data = o.data.copy()
        M, Mi = o.matrix_world, o.matrix_world.inverted()
        vsel = sel(o, m.get("where", {}))
        if m.get("limit"):
            vsel = vsel[:m["limit"]]
        if op == "move":   # translate selected vertices (world)
            d = Vector(m["d"])
            for v in vsel:
                v.co = Mi @ (M @ v.co + d)
        elif op == "out":   # push selected vertices outboard (sign of y) by d
            for v in vsel:
                p = M @ v.co
                p.y += math.copysign(m["d"], p.y)
                v.co = Mi @ p
        elif op == "radial":   # scale distances in xz about a centre (wheel shape change)
            cx, cz, s = m["c"][0], m["c"][1], m["s"]
            for v in vsel:
                p = M @ v.co
                p.x, p.z = cx + (p.x - cx) * s, cz + (p.z - cz) * s
                v.co = Mi @ p
        elif op == "radial_add":   # add d to the xz distance from centre c for selected vertices inside angles a (deg)
            cx, cz = m["c"]; a0, a1 = m["a"]
            for v in vsel:
                p = M @ v.co; t = math.degrees(math.atan2(p.z - cz, p.x - cx)) % 360
                if a0 <= t <= a1:
                    r = math.hypot(p.x - cx, p.z - cz); u = ((p.x - cx) / r, (p.z - cz) / r)
                    p.x += m["d"] * u[0]; p.z += m["d"] * u[1]; v.co = Mi @ p
        elif op == "radial_idx":   # flange rows of n: set the xz radius of profile indices k to r (about c)
            cx, cz = m["c"]; n = m["n"]
            for v in o.data.vertices:
                if v.index % n in m["k"]:
                    p = M @ v.co; r = math.hypot(p.x - cx, p.z - cz)
                    p.x = cx + (p.x - cx) * m["r"] / r; p.z = cz + (p.z - cz) * m["r"] / r; v.co = Mi @ p
        elif op == "affine":   # world affine X -> A X + b on every vertex
            A = Matrix(m["A"]); b = Vector(m["b"])
            for v in o.data.vertices:
                v.co = Mi @ (A @ (M @ v.co) + b)
        elif op == "set_absy":   # set |y| of selected vertices (keeps the sign)
            for v in vsel:
                p = M @ v.co
                p.y = math.copysign(m["v"], p.y)
                v.co = Mi @ p
        elif op == "absy_delta_idx":   # flange rows of 7: shift |y| of ring-profile indices k by d
            n = m["n"]
            for v in o.data.vertices:
                if v.index % n in m["k"]:
                    p = M @ v.co
                    p.y += math.copysign(m["d"], p.y)
                    v.co = Mi @ p
        elif op == "absy_to_idx":   # flange rows: set |y| of profile index k to |y| of profile index j minus d
            n = m["n"]
            V = o.data.vertices
            for base in range(0, len(V) - n + 1, n):
                ref = abs((M @ V[base + m["j"]].co).y)
                for k in m["k"]:
                    p = M @ V[base + k].co
                    p.y = math.copysign(ref - m["d"], p.y)
                    V[base + k].co = Mi @ p
        elif op in ("collapse_tri", "tiny_tri", "multi_edge", "retri", "subdivide", "disconnect"):
            bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
            tgt = Vector(m.get("at", (0, 0, 0)))
            if op != "subdivide" and op != "disconnect":
                f = min(bm.faces, key=lambda f: ((M @ f.calc_center_median()) - tgt).length)
            if op == "collapse_tri":   # one extra degenerate triangle on the face nearest 'at' (two coincident corners)
                a, b = f.verts[0], f.verts[1]
                c = bm.verts.new(b.co.copy())
                bm.faces.new((a, b, c))
            elif op == "tiny_tri":   # a triangle of area < 1e-10 next to the face
                a = f.verts[0]
                b = bm.verts.new(a.co + Vector((1e-6, 0, 0))); c = bm.verts.new(a.co + Vector((0, 0, 1e-6)))
                bm.faces.new((a, b, c))
            elif op == "multi_edge":   # a fin: third face on one edge
                a, b = f.verts[0], f.verts[1]
                c = bm.verts.new((a.co + b.co) / 2 + Vector((0, 0.5, 0)))
                bm.faces.new((a, b, c))
            elif op == "retri":   # retriangulate the protected face along its other diagonal
                if len(f.verts) == 4:
                    vs = list(f.verts); bm.faces.remove(f)
                    bm.faces.new((vs[0], vs[1], vs[3])); bm.faces.new((vs[1], vs[2], vs[3]))
                else:
                    bmesh.ops.triangulate(bm, faces=[f])
            elif op == "subdivide":
                bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=m.get("cuts", 2), use_grid_fill=True)
            elif op == "disconnect":   # a re-seated copy of the solid moved off its seat (disconnected)
                g = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
                bmesh.ops.translate(bm, verts=[e for e in g["geom"] if isinstance(e, bmesh.types.BMVert)],
                                    vec=Mi.to_3x3() @ Vector(m.get("d", (0, 0, 5))))
            bm.to_mesh(o.data); bm.free()
        o.data.update()


for m in job.get("muts", []):
    mutate(m)
bpy.context.view_layer.update()
if job.get("save"):
    bpy.ops.wm.save_as_mainfile(filepath=job["save"], copy=True)
deps = bpy.context.evaluated_depsgraph_get()
sc = bpy.context.scene
_cache = {}


def evm(n):
    """evaluated world mesh: V (N,3), T (M,3), polys, BVH."""
    if n in _cache:
        return _cache[n]
    o = bpy.data.objects.get(n)
    if o is None or o.type != "MESH":
        _cache[n] = None
        return None
    ev = o.evaluated_get(deps); me = ev.to_mesh(); me.calc_loop_triangles()
    M = ev.matrix_world
    V = [M @ v.co for v in me.vertices]
    T = [tuple(t.vertices) for t in me.loop_triangles]
    P = [tuple(p.vertices) for p in me.polygons]
    PN = [(M.to_3x3() @ p.normal).normalized() for p in me.polygons]
    PA = [p.area for p in me.polygons]
    PC = [M @ p.center for p in me.polygons]
    ev.to_mesh_clear()
    r = {"V": V, "T": T, "P": P, "PN": PN, "PA": PA, "PC": PC, "bvh": BVHTree.FromPolygons(V, T) if T else None}
    _cache[n] = r
    return r


def npv(n):
    m = evm(n)
    return np.array([tuple(v) for v in m["V"]]) if m and m["V"] else np.zeros((0, 3))


def tri_area(m):
    V = np.array([tuple(v) for v in m["V"]]); T = np.array(m["T"])
    return 0.5 * np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)


tasks = job.get("tasks", [])

# ------------------------------------------------------------------ axle
if "ax" in tasks:
    ax = {}
    for side in "LR":
        d = {}
        for part in ("tyre", "rim lip"):
            V = npv(f"{side} rear {part}")
            c = (V.min(0) + V.max(0)) / 2
            d[part] = {"bbox_centre": c.tolist(), "n": len(V)}
        V = npv(f"{side} rear rim lip")
        c = V.mean(0); U, S, Wt = np.linalg.svd(V - c)
        axis = Wt[2] * np.sign(Wt[2][1] or 1)
        # circle fit of the rim lip in xz (algebraic) -> eccentricity against the tyre bbox centre
        x, z = V[:, 0], V[:, 2]
        A = np.column_stack([x, z, np.ones_like(x)]); b = x * x + z * z
        sol = np.linalg.lstsq(A, b, rcond=None)[0]
        cx, cz = sol[0] / 2, sol[1] / 2
        Vt = npv(f"{side} rear tyre")
        xt, zt = Vt[:, 0], Vt[:, 2]
        At = np.column_stack([xt, zt, np.ones_like(xt)]); solt = np.linalg.lstsq(At, xt * xt + zt * zt, rcond=None)[0]
        d["axis"] = axis.tolist()
        d["rim_circle_xz"] = [float(cx), float(cz)]
        d["tyre_circle_xz"] = [float(solt[0] / 2), float(solt[1] / 2)]
        d["ecc"] = float(math.hypot(cx - solt[0] / 2, cz - solt[1] / 2))   # rim-lip circle against the tyre circle (xz)
        d["tyre_r"] = float(math.sqrt(solt[2] + (solt[0] / 2) ** 2 + (solt[1] / 2) ** 2))
        piv = bpy.data.objects.get(f"{side} rear wheel • pivot")
        d["pivot"] = list(piv.matrix_world.translation) if piv else None
        fr = npv(f"{side} front tyre")
        d["front_centre"] = ((fr.min(0) + fr.max(0)) / 2).tolist() if len(fr) else None
        if len(fr):
            Af = np.column_stack([fr[:, 0], fr[:, 2], np.ones(len(fr))]); sf = np.linalg.lstsq(Af, fr[:, 0] ** 2 + fr[:, 2] ** 2, rcond=None)[0]
            d["front_tyre_circle_xz"] = [float(sf[0] / 2), float(sf[1] / 2)]
        d["tyre_y_centre"] = float((Vt[:, 1].min() + Vt[:, 1].max()) / 2)
        ax[side] = d
    RES["ax"] = ax

# ------------------------------------------------------------------ dump (base + evaluated)
if job.get("dump"):
    D = {}
    drx = re.compile(job.get("dump_names", ".*"))
    for o in bpy.data.objects:
        if o.type != "MESH" or not drx.fullmatch(o.name):
            continue
        M = np.array(o.matrix_world)
        bv = np.array([tuple(v.co) for v in o.data.vertices]) if len(o.data.vertices) else np.zeros((0, 3))
        if len(bv):
            bv = bv @ M[:3, :3].T + M[:3, 3]
        D[o.name + "|BV"] = bv
        D[o.name + "|BL"] = np.array([v for p in o.data.polygons for v in p.vertices], dtype=np.int64)
        D[o.name + "|BC"] = np.array([p.loop_total for p in o.data.polygons], dtype=np.int64)
        D[o.name + "|BM"] = np.array([p.material_index for p in o.data.polygons], dtype=np.int64)
        D[o.name + "|MN"] = np.array([s.material.name if s.material else "" for s in o.material_slots])
        m = evm(o.name)
        D[o.name + "|V"] = np.array([tuple(v) for v in m["V"]]) if m["V"] else np.zeros((0, 3))
        D[o.name + "|T"] = np.array(m["T"], dtype=np.int64) if m["T"] else np.zeros((0, 3), dtype=np.int64)
    np.savez_compressed(job["dump"], **D)
    RES["dump"] = job["dump"]

# ------------------------------------------------------------------ cmp against a base dump (two-way surface distance)
if job.get("base_npz") and "tw" in job:
    B = np.load(job["base_npz"], allow_pickle=False)
    tw = {}
    for spec in job["tw"]:
        n, shift, box = spec["name"], np.array(spec.get("shift", [0, 0, 0])), spec.get("box")
        m = evm(n)
        if m is None or n + "|V" not in B.files:
            tw[spec.get("key", n)] = None
            continue
        bV = B[n + "|V"] + shift; bT = B[n + "|T"]
        bt = BVHTree.FromPolygons([Vector(v) for v in bV], [tuple(t) for t in bT])

        def inbox(p):
            if not box:
                return True
            return all(box[k][0] <= p[i] <= box[k][1] for k, i in (("x", 0), ("y", 1), ("z", 2)) if k in box) and \
                ("absy" not in box or box["absy"][0] <= abs(p[1]) <= box["absy"][1])
        d1 = [bt.find_nearest(v)[3] for v in m["V"] if inbox(v)]
        d2 = [m["bvh"].find_nearest(Vector(v))[3] for v in bV if inbox(v)]
        tw[spec.get("key", n)] = {"a_to_b": max(d1, default=0.0), "b_to_a": max(d2, default=0.0), "n": [len(d1), len(d2)],
                                   "area": float(tri_area(m).sum()),
                                   "area_base": float(0.5 * np.linalg.norm(np.cross(bV[bT[:, 1]] - bV[bT[:, 0]], bV[bT[:, 2]] - bV[bT[:, 0]]), axis=1).sum())}
    RES["tw"] = tw

# ------------------------------------------------------------------ c7 probes (follow / shut / vis)
axd = job.get("axle", 39.08623266232655)
axf, azf = axd * F + XO, ARC_Z * F
if "follow" in tasks:
    res = {}
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        m = evm(o.name); ni = nl = 0
        for p in m["V"]:
            x = (p.x - XO) / F; y = p.y / F; z = p.z / F
            if z < 5.9 or abs(y) < 17.85:
                continue
            r = math.hypot(x - axd, z - ARC_Z)
            if r < AR + .33:
                ni += 1
            elif r < AR + .63:
                nl += 1
        res[o.name] = [ni, nl]
    RES["follow"] = res

if "shut" in tasks:
    out = {}
    for L in "LR":
        sm, fm = evm(f"{L} rear shut flange"), evm(f"{L} rear arch flange")
        band = []
        for p in sm["V"]:
            x = (p.x - XO) / F; z = p.z / F; r = math.hypot(x - axd, z - ARC_Z)
            if r < AR + .63 and abs(p.y / F) >= 17.85 and z >= 5.9:
                band.append((p, r))
        inside = 0
        for p, r in band:
            hits = 0; o = p.copy(); d = Vector((0, 0, 1))
            while True:
                h = fm["bvh"].ray_cast(o, d)
                if h[0] is None:
                    break
                hits += 1; o = h[0] + d * 1e-5
            inside += hits % 2
        out[L] = {"band": len(band), "clear": (min(r for p, r in band) - (AR + .33)) if band else None,
                  "inside_flange": inside}
    RES["shut"] = out

if "vis" in tasks:
    for o in bpy.data.objects:
        if o.type == "MESH" and ("glass" in o.name.lower() or "pane" in o.name.lower()):
            o.hide_set(True)
    bpy.context.view_layer.update(); dv = bpy.context.evaluated_depsgraph_get()
    xf, zf = axf, azf
    views = {"side": (xf, -200, zf), "q34": (70, -95, 4), "lowfront": (xf - 40, -60, 2), "lowrear": (xf + 50, -60, 2), "under": (xf, -45, -5)}
    vis = {}
    for s, L in ((1, "R"), (-1, "L")):
        for vn, (vx, vy, vz) in views.items():
            o = Vector((vx, (vy if s == -1 else -vy), vz)); n = 0
            for i in range(200):
                for j in range(170):
                    t = Vector((xf - 16 + 32 * i / 199, s * 24.5, -1 + 28 * j / 169))
                    d = (t - o).normalized(); hit, loc, nr, idx, ob, mm = sc.ray_cast(dv, o, d)
                    if hit and "shut flange" in ob.name:
                        n += 1
            vis[f"{L} {vn}"] = n
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_set(False)
    bpy.context.view_layer.update()
    RES["vis"] = vis


# ------------------------------------------------------------------ BVH pair distances / overlaps
def pair(a, b):
    A, Bm = evm(a), evm(b)
    if A is None or Bm is None:
        return None
    ov = len(A["bvh"].overlap(Bm["bvh"]))
    d = min(min((Bm["bvh"].find_nearest(v)[3] for v in A["V"]), default=9),
            min((A["bvh"].find_nearest(v)[3] for v in Bm["V"]), default=9))
    return {"overlap": ov, "min": d}


if "fit" in tasks:
    fit = {}
    for L in "LR":
        names = [f"{L} rear door card", f"{L} rear door skin", f"{L} rear arch flange", f"{L} rear rolled arch lip",
                 f"{L} rear wheel tub", f"{L} rear inner arch liner"]
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                fit[f"{a} x {b}"] = pair(a, b)
        wheel = [f"{L} rear tyre", f"{L} rear rim lip", f"{L} rear perforated wheel face"]
        fixed = [f"{L} rear arch flange", f"{L} rear rolled arch lip", f"{L} quarter sliver", f"{L} rear quarter",
                 f"{L} rear wheel tub", f"{L} rear inner arch liner", f"{L} rocker", f"{L} rear door skin",
                 f"{L} rear door card", "Rear bumper cover", "Rear floor pan", "Cabin floor", f"{L} rear wheel well",
                 f"{L} rear wheelhouse web", f"{L} rear shut flange"]
        for a in wheel:
            for b in fixed:
                fit[f"{a} x {b}"] = pair(a, b)
    RES["fit"] = fit

if "rockwheel" in tasks:   # wheel-to-rocker clearance at 24 wheel angles (rotated tyre / rim about the axle)
    rw = {}
    for L in "LR":
        rk = evm(f"{L} rocker")
        tc = np.array(RES.get("ax", {}).get(L, {}).get("tyre", {}).get("bbox_centre") or
                      ((npv(f"{L} rear tyre").min(0) + npv(f"{L} rear tyre").max(0)) / 2))
        best = 9
        for part in ("tyre", "rim lip", "perforated wheel face"):
            V = npv(f"{L} rear {part}")
            for k in range(24):
                a = math.radians(15 * k); ca, sa = math.cos(a), math.sin(a)
                X = V - tc
                Xr = np.column_stack([X[:, 0] * ca - X[:, 2] * sa, X[:, 1], X[:, 0] * sa + X[:, 2] * ca]) + tc
                best = min(best, min(rk["bvh"].find_nearest(Vector(p))[3] for p in Xr))
        rw[L] = best
    RES["rockwheel"] = rw

# ------------------------------------------------------------------ seats (contact area)
def inside(bvh, p):
    hits = 0; o = p.copy(); d = Vector((0.0123, 0.0071, 1)).normalized()
    while True:
        h = bvh.ray_cast(o, d)
        if h[0] is None:
            return hits % 2 == 1
        hits += 1; o = h[0] + d * 1e-6


def contact_area(a, b, tol=0.005):
    """seat area: A's triangle area whose corners and centroid all lie on (<= tol) or inside B (a printable seat);
    tris = number of such triangles (reported, not judged: triangle counts inflate with retriangulation)"""
    A, Bm = evm(a), evm(b)
    if A is None or Bm is None:
        return None
    area = 0.0; ntri = 0
    for t in A["T"]:
        ps = [A["V"][i] for i in t] 
        ps.append(sum(ps, Vector()) / 3)
        if all(Bm["bvh"].find_nearest(p)[3] <= tol or inside(Bm["bvh"], p) for p in ps):
            area += (ps[1] - ps[0]).cross(ps[2] - ps[0]).length / 2; ntri += 1
    return {"area": area, "tris": ntri}


def joint_area(a, b, tol=0.005):
    """fused-joint area: A's surface area lying on (<= tol) or inside B, sampled at 3 corners, 3 edge midpoints and the
    centroid of each triangle (area x fraction); 0 when A and B only touch at points or are apart"""
    A, Bm = evm(a), evm(b)
    if A is None or Bm is None:
        return None
    area = 0.0
    for t in A["T"]:
        c = [A["V"][i] for i in t]
        ps = c + [(c[0] + c[1]) / 2, (c[1] + c[2]) / 2, (c[2] + c[0]) / 2, (c[0] + c[1] + c[2]) / 3]
        k = sum(1 for p in ps if Bm["bvh"].find_nearest(p)[3] <= tol or inside(Bm["bvh"], p))
        if k:
            area += (c[1] - c[0]).cross(c[2] - c[0]).length / 2 * k / len(ps)
    return {"area": area}


if "seat" in tasks:
    st = {}
    for L in "LR":
        for a_, b_ in (("rear inner arch liner", "rear axle carrier"), ("rear axle carrier", "rear inner arch liner"),
                       ("rear inner arch liner", "rear wheelhouse web"), ("rear wheelhouse web", "rear wheel tub"),
                       ("rear wheel tub", "rear wheelhouse web"), ("rear axle carrier", "rear wheelhouse web")):
            st[f"{L} {a_} >> {b_}"] = joint_area(f"{L} {a_}", f"{L} {b_}")
        st[f"{L} rear axle carrier >> Rear floor pan"] = joint_area(f"{L} rear axle carrier", "Rear floor pan")
        st[f"{L} liner>tub"] = contact_area(f"{L} rear inner arch liner", f"{L} rear wheel tub")
        st[f"{L} roll>flange"] = contact_area(f"{L} rear rolled arch lip", f"{L} rear arch flange")
        st[f"{L} flange>roll"] = contact_area(f"{L} rear arch flange", f"{L} rear rolled arch lip")
        st[f"{L} roll>quarter"] = contact_area(f"{L} rear rolled arch lip", f"{L} rear quarter")
        st[f"{L} carrier>tub"] = contact_area(f"{L} rear axle carrier", f"{L} rear wheel tub")
        st[f"{L} web>tub"] = contact_area(f"{L} rear wheelhouse web", f"{L} rear wheel tub")
        st[f"{L} card>skin"] = contact_area(f"{L} rear door card", f"{L} rear door skin")
        st[f"{L} sliver>quarter"] = contact_area(f"{L} quarter sliver", f"{L} rear quarter")
    RES["seat"] = st

# ------------------------------------------------------------------ union section thickness (stock)
def in_box(bx, q):
    return bx is None or (all(bx[k][0] <= q[i] <= bx[k][1] for k, i in (("x", 0), ("z", 2)) if k in bx)
                          and ("absy" not in bx or bx["absy"][0] <= abs(q[1]) <= bx["absy"][1]))


EDGE = []   # reads that leave the union through a face at > 60 deg to the march (a free end / edge face): recorded, not stock


def union_thick(names, box=None):
    """section-normal stock of the union of solids: from every face centre, march inward along -n through the union
    (per-object parity) to the point where the union is left; returns the sorted thicknesses with locations."""
    ms = [evm(n) for n in names]
    ms = [m for m in ms if m]
    V, T, own = [], [], []
    for k, m in enumerate(ms):
        b = len(V); V += m["V"]; T += [(a + b, c + b, d + b) for a, c, d in m["T"]]; own += [k] * len(m["T"])
    U = BVHTree.FromPolygons(V, T)
    th = []
    for k, m in enumerate(ms):
        for t in m["T"]:
            a, b, c = (m["V"][i] for i in t)
            pn = (b - a).cross(c - a)
            if pn.length < 1e-12:
                continue
            pn.normalize(); pc = (a + b + c) / 3
            if not in_box(box, pc):
                continue
            o = pc - pn * 2e-4
            par = [inside(mm["bvh"], o) for mm in ms]
            if not par[k]:
                continue   # face normal not outward here (or a parity-ambiguous start): no section read
            d = -pn; p = o; dist = 2e-4; ok = edge = False; last = -1
            for _ in range(64):
                h = U.ray_cast(p, d)
                if h[0] is None:
                    break
                dist += (h[0] - p).length
                if h[2] == last:   # re-hit of the face just crossed (step below its float precision): advance, no parity flip
                    p = h[0] + d * 1e-4; dist += 1e-4; continue
                last = h[2]; par[own[h[2]]] = not par[own[h[2]]]; p = h[0] + d * 1e-5; dist += 1e-5
                if not any(par):
                    ok = h[1].normalized().dot(d) >= 0.5; edge = not ok; break
            if ok:
                th.append((dist, pc))
            elif edge:
                EDGE.append((dist, pc))
    th.sort(key=lambda t: t[0])
    return th


if "stock" in tasks:
    sk = {}
    for L in "LR":
        th = union_thick([f"{L} rear rolled arch lip", f"{L} rear arch flange"])
        sk[f"{L} roll+flange"] = {"min_thick": th[0][0] if th else None, "at": list(th[0][1]) if th else None,
                                  "p01": float(np.percentile([t[0] for t in th], 1)) if th else None, "n": len(th)}
        for n in (f"{L} rear rolled arch lip", f"{L} rear arch flange"):
            m = evm(n)
            par = list(range(len(m["V"])))

            def f(i):
                while par[i] != i:
                    par[i] = par[par[i]]; i = par[i]
                return i
            for t in m["T"]:
                a = f(t[0]); par[f(t[1])] = a; par[f(t[2])] = a
            sk[n] = {"components": len({f(i) for i in range(len(m["V"]))}), "area": float(tri_area(m).sum())}
        for a, b in ((f"{L} rear rolled arch lip", f"{L} rear arch flange"), (f"{L} rear arch flange", f"{L} rear quarter"),
                     (f"{L} rear arch flange", f"{L} rear wheel tub"), (f"{L} rear arch flange", f"{L} quarter sliver")):
            sk[f"{a} > {b}"] = contact_area(a, b)
    RES["stock"] = sk

if "pairs" in tasks:   # generic BVH pair overlap / min distance
    RES["pairs"] = {f"{a} x {b}": pair(a, b) for a, b in job["pairs"]}

if "wheelfit" in tasks:   # wheel parts rotated about the axle (24 angles) against fixed / door parts
    wf = {}
    for L in "LR":
        tc = np.array(RES["ax"][L]["tyre_circle_xz"]) if "ax" in RES else None
        Vt = npv(f"{L} rear tyre"); cy = (Vt[:, 1].min() + Vt[:, 1].max()) / 2
        c = np.array([tc[0], cy, tc[1]])
        fixed = [n.replace("{L}", L) for n in job["wheelfit"]]
        for part in ("tyre", "rim lip", "perforated wheel face"):
            V = npv(f"{L} rear {part}")
            for fn in fixed:
                fm = evm(fn)
                if fm is None:
                    continue
                best = 9.0; ov = 0
                for k in range(24):
                    a = math.radians(15 * k); ca, sa = math.cos(a), math.sin(a)
                    X = V - c
                    Xr = np.column_stack([X[:, 0] * ca - X[:, 2] * sa, X[:, 1], X[:, 0] * sa + X[:, 2] * ca]) + c
                    best = min(best, min(fm["bvh"].find_nearest(Vector(p))[3] for p in Xr))
                    if k % 6 == 0:
                        wm = evm(f"{L} rear {part}")
                        bt = BVHTree.FromPolygons([Vector(p) for p in Xr], wm["T"])
                        ov = max(ov, len(bt.overlap(fm["bvh"])))
                wf[f"{L} rear {part} x {fn}"] = {"min": best, "overlap": ov}
    RES["wheelfit"] = wf

if "sweep" in tasks:   # door parts rotated about the rear-door hinge 0..34 deg against fixed parts
    sw = {}
    for L, s in (("L", -1), ("R", 1)):
        piv = bpy.data.objects.get(f"{L} rear door • pivot")
        P0 = np.array(piv.matrix_world.translation) if piv else None
        door = [n.replace("{L}", L) for n in job["sweep"]["door"]]
        fixed = [n.replace("{L}", L) for n in job["sweep"]["fixed"]]
        res = {"pivot": P0.tolist() if P0 is not None else None, "angles": {}}
        for ang in job["sweep"]["angles"]:
            a = math.radians(ang * s); ca, sa = math.cos(a), math.sin(a)
            rec = {}
            for dn in door:
                dm = evm(dn)
                if dm is None:
                    continue
                V = np.array([tuple(v) for v in dm["V"]]) - P0
                Vr = np.column_stack([V[:, 0] * ca - V[:, 1] * sa, V[:, 0] * sa + V[:, 1] * ca, V[:, 2]]) + P0
                bt = BVHTree.FromPolygons([Vector(p) for p in Vr], dm["T"])
                for fn in fixed:
                    fm = evm(fn)
                    if fm is None:
                        continue
                    ov = len(bt.overlap(fm["bvh"]))
                    d = min(min(fm["bvh"].find_nearest(Vector(p))[3] for p in Vr),
                            min(bt.find_nearest(v)[3] for v in fm["V"]))
                    rec[f"{dn} x {fn}"] = {"overlap": ov, "min": d}
            res["angles"][str(ang)] = rec
        sw[L] = res
    RES["sweep"] = sw

if "tris" in tasks:   # evaluated world triangles (float32, as the STL export) for the topology rows
    D = {}
    for n in job["tris"]:
        m = evm(n)
        if m is None:
            continue
        V = np.array([tuple(v) for v in m["V"]], np.float32); T = np.array(m["T"], np.int64)
        D[n] = V[T]
    np.savez_compressed(f"{OUT}/tris.npz", **D)
    RES["tris"] = list(D)

if "thick" in tasks:   # per-object ray thickness (section-normal stock) inside a box
    th = {}
    for spec in job["thick"]:
        EDGE.clear()
        t = union_thick(spec["names"], spec.get("box"))
        eg = sorted(EDGE, key=lambda q: q[0])
        th[spec["key"]] = {"edge_exit": {"n": len(eg), "min": eg[0][0] if eg else None, "at": list(eg[0][1]) if eg else None},"min": t[0][0] if t else None, "at": list(t[0][1]) if t else None, "n": len(t),
                           "low": [[q[0], list(q[1])] for q in t[:12]],
                           "p01": float(np.percentile([q[0] for q in t], 1)) if t else None}
    RES["thick"] = th

if "layers" in tasks:   # z sections (bisect) of named objects: segments per layer for the island screen
    lj = job["layers"]; segs = {}
    for n in lj["names"]:
        o = bpy.data.objects.get(n)
        if o is None or o.type != "MESH":
            continue
        ev = o.evaluated_get(deps); me = ev.to_mesh(); base_bm = bmesh.new(); base_bm.from_mesh(me); base_bm.transform(ev.matrix_world)
        ev.to_mesh_clear()
        for zi, z in enumerate(lj["z"]):
            bm = base_bm.copy()
            r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-7)
            S_ = [(e.verts[0].co.x, e.verts[0].co.y, e.verts[1].co.x, e.verts[1].co.y) for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if S_:
                segs[f"{n}|{zi}"] = np.array(S_, np.float64)
            bm.free()
        base_bm.free()
    np.savez_compressed(f"{OUT}/layers.npz", **segs)
    RES["layers"] = {"z": lj["z"], "names": lj["names"]}

if "open" in tasks:   # opening lane: spindle / race circle fits and the running / seat pairs
    op_ = {}
    for L in "LR":
        d = {}
        for part in ("wheel spindle", "wheel race"):
            V = npv(f"{L}_rear_wheel {part}")
            if not len(V):
                d[part] = None; continue
            A_ = np.column_stack([V[:, 0], V[:, 2], np.ones(len(V))]); s_ = np.linalg.lstsq(A_, V[:, 0] ** 2 + V[:, 2] ** 2, rcond=None)[0]
            d[part] = {"centre_xz": [float(s_[0] / 2), float(s_[1] / 2)], "y": [float(V[:, 1].min()), float(V[:, 1].max())]}
        d["spindle x race"] = pair(f"{L}_rear_wheel wheel spindle", f"{L}_rear_wheel wheel race")
        d["spindle>carrier"] = contact_area(f"{L}_rear_wheel wheel spindle", f"{L} rear axle carrier")
        d["stem>race"] = contact_area(f"{L}_rear_wheel snip-off wheel print stem", f"{L}_rear_wheel wheel race")
        d["stem x spindle"] = pair(f"{L}_rear_wheel snip-off wheel print stem", f"{L}_rear_wheel wheel spindle")
        d["race x hub plate"] = pair(f"{L}_rear_wheel wheel race", f"{L} rear hub plate")
        d["race x carrier"] = pair(f"{L}_rear_wheel wheel race", f"{L} rear axle carrier")
        piv = bpy.data.objects.get(f"{L} rear wheel • pivot")
        d["pivot"] = list(piv.matrix_world.translation) if piv else None
        op_[L] = d
    RES["open"] = op_

# ------------------------------------------------------------------ ext: rocker / floor / pan / strip ends
if "ext" in tasks:
    ex = {}
    for n in ("L rocker", "R rocker", "Cabin floor", "Rear floor pan", "L rear door rubbing strip", "R rear door rubbing strip",
              "L rear door strip chrome", "R rear door strip chrome", "L rear door skin", "R rear door skin"):
        V = npv(n)
        if len(V):
            ex[n] = {"xmin": float(V[:, 0].min()), "xmax": float(V[:, 0].max())}
    # cabin floor end at z 7.9 design (max x of floor verts near that height) and rocker end-cap vertices
    for n in ("L rocker", "R rocker"):
        V = npv(n); xm = V[:, 0].max()
        ex[n]["cap"] = V[V[:, 0] > xm - 0.6].tolist()
    RES["ext"] = ex

# ------------------------------------------------------------------ ortho side ID map (ring / kerf)
names_idx = {}


def oid(ob):
    n = ob.name if ob else ""
    if n not in names_idx:
        names_idx[n] = len(names_idx)
    return names_idx[n]


if "idmap" in tasks:
    pitch = job.get("pitch", 0.04)
    x0, x1 = axf - 15.5, axf + 15.5
    z0, z1 = -0.5, azf + 16.5
    xs = np.arange(x0, x1, pitch); zs = np.arange(z0, z1, pitch)
    for L, s in (("L", -1), ("R", 1)):
        ID = np.zeros((len(zs), len(xs)), np.int32); Y = np.full((len(zs), len(xs)), np.nan, np.float32)
        d = Vector((0, -s, 0))
        for j, z in enumerate(zs):
            for i, x in enumerate(xs):
                hit, loc, nr, idx, ob, mm = sc.ray_cast(deps, Vector((x, s * 60.0, z)), d)
                if hit:
                    ID[j, i] = oid(ob); Y[j, i] = abs(loc.y)
                else:
                    ID[j, i] = oid(None)
        np.savez_compressed(f"{OUT}/idmap_{L}.npz", ID=ID, Y=Y, xs=xs, zs=zs)
    RES["idmap"] = {"pitch": pitch, "x": [x0, x1], "z": [z0, z1]}


# ------------------------------------------------------------------ camera ID maps (audited / legacy photo-side)
def cam_rays(cam, us, vs):
    """world ray origins/directions of pixel centres (compare.project convention)"""
    q = cam["rotation_quat_wxyz"]
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                  [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                  [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
    W, H = cam["width"], cam["height"]
    vf = W if (cam.get("sensor_fit") or "AUTO").upper() != "VERTICAL" else H
    k = float(cam["lens_mm"]) / float(cam.get("sensor_width_mm", 36.0)) * vf
    xs = (us - W / 2 + cam.get("shift_x", 0.0) * vf) / k
    ys = (H / 2 - vs + cam.get("shift_y", 0.0) * vf) / k
    Dc = np.stack([xs, ys, -np.ones_like(xs)], -1)
    Dw = Dc @ R.T
    Dw /= np.linalg.norm(Dw, axis=-1, keepdims=True)
    return np.asarray(cam["location"], float), Dw


if "ring" in tasks:   # radial ray samples about the arch centre (finished): first-hit object and |y| per (angle, r)
    rg = job["ring"]; cx, cz = rg["c"]
    A = np.radians(np.asarray(rg["angles"], float)); Rr = np.arange(*rg["r"])
    for L, s in (("L", -1), ("R", 1)):
        ID = np.zeros((len(A), len(Rr)), np.int32); Y = np.full((len(A), len(Rr)), np.nan, np.float32)
        d = Vector((0, -s, 0))
        for i, a in enumerate(A):
            ca, sa = math.cos(a), math.sin(a)
            for j, r in enumerate(Rr):
                hit, loc, nr, idx, ob, mm = sc.ray_cast(deps, Vector((cx + r * ca, s * 60.0, cz + r * sa)), d)
                ID[i, j] = oid(ob if hit else None)
                if hit:
                    Y[i, j] = abs(loc.y)
        np.savez_compressed(f"{OUT}/ring_{L}.npz", ID=ID, Y=Y, A=np.degrees(A), R=Rr)
    RES["ring"] = rg

if "camid" in tasks:
    for o in bpy.data.objects:
        if o.type == "MESH" and "shadow floor" in o.name.lower():
            o.hide_set(True)
    bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
    ci = {}
    for cname, spec in job["camid"].items():
        cam = spec["cam"]; u0, u1, v0, v1, st = spec["box"]
        us, vs = np.meshgrid(np.arange(u0, u1, st) + 0.5, np.arange(v0, v1, st) + 0.5)
        O, Dw = cam_rays(cam, us, vs)
        ID = np.zeros(us.shape, np.int32); Z = np.full(us.shape, np.nan, np.float32); X = np.full(us.shape, np.nan, np.float32)
        Ov = Vector(O)
        for j in range(us.shape[0]):
            for i in range(us.shape[1]):
                hit, loc, nr, idx, ob, mm = sc.ray_cast(deps, Ov, Vector(Dw[j, i]))
                ID[j, i] = oid(ob if hit else None)
                if hit:
                    Z[j, i] = loc.z; X[j, i] = loc.x
        np.savez_compressed(f"{OUT}/camid_{cname}.npz", ID=ID, Z=Z, X=X, box=np.array(spec["box"]))
        ci[cname] = spec["box"]
    RES["camid"] = ci

# ------------------------------------------------------------------ c6 1h.shade-line renders (50 % Workbench studio MATERIAL) + ownership
if "shade" in tasks:   # job["shade"] = {"exclude": regex, "cams": {name: {"cam": cam, "uv": [[u, v], ...] full-res pixel coords}}}
    from mathutils import Quaternion
    sp = job["shade"]; sc_ = bpy.context.scene
    hid = []
    for o in bpy.data.objects:
        if o.type == "MESH" and re.search(sp["exclude"], o.name) and not o.hide_render:
            o.hide_render = True; hid.append(o)
    co = bpy.data.objects.new("shade cam", bpy.data.cameras.new("shade cam")); sc_.collection.objects.link(co); sc_.camera = co
    r = sc_.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_percentage = 50
    s_ = sc_.display.shading; s_.light = "STUDIO"; s_.color_type = "MATERIAL"; s_.show_specular_highlight = True; s_.show_cavity = False
    sc_.display.render_aa = "8"; sc_.view_settings.view_transform = "Standard"
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "8"
    for nm_, spec in sp["cams"].items():
        cam = spec["cam"]; d_ = co.data
        co.rotation_mode = "QUATERNION"; co.rotation_quaternion = Quaternion(cam["rotation_quat_wxyz"]); co.location = Vector(cam["location"])
        d_.type = cam["type"]; d_.sensor_fit = (cam.get("sensor_fit") or "AUTO").upper()
        d_.sensor_width = float(cam.get("sensor_width_mm", 36.0)); d_.sensor_height = float(cam.get("sensor_height_mm", 24.0))
        d_.lens = float(cam.get("lens_mm") or 50.0); d_.shift_x, d_.shift_y = float(cam.get("shift_x", 0.0)), float(cam.get("shift_y", 0.0))
        d_.clip_start, d_.clip_end = 1.0, 5000.0
        r.resolution_x, r.resolution_y = int(cam["width"]), int(cam["height"]); r.pixel_aspect_x = r.pixel_aspect_y = 1.0
        bpy.context.view_layer.update()
        r.filepath = f"{OUT}/mat_{nm_}.png"; bpy.ops.render.render(write_still=True)
        deps = bpy.context.evaluated_depsgraph_get()
        uv = np.asarray(spec["uv"], float)
        O, Dw = cam_rays(cam, uv[:, 0], uv[:, 1]); Ov = Vector(O)
        ID = np.zeros(len(uv), np.int32); X = np.full((len(uv), 3), np.nan, np.float32)
        for i in range(len(uv)):
            hit, loc, nr, idx, ob, mm = sc_.ray_cast(deps, Ov, Vector(Dw[i]))
            ID[i] = oid(ob if hit else None)
            if hit:
                X[i] = loc
        np.savez_compressed(f"{OUT}/shade_{nm_}.npz", ID=ID, X=X, uv=uv)
    for o in hid:
        o.hide_render = False
    RES["shade"] = list(sp["cams"])

# ------------------------------------------------------------------ see-through at the no-glass companion camera
if "nog" in tasks:
    for o in bpy.data.objects:
        if o.type == "MESH" and ("glass" in o.name.lower() or "pane" in o.name.lower() or "shadow floor" in o.name.lower()):
            o.hide_set(True)
    bpy.context.view_layer.update(); dv = bpy.context.evaluated_depsgraph_get()
    res = {}
    for L, s in (("L", -1), ("R", 1)):
        loc = Vector((26, s * 60, 70)); tgt = Vector((26, s * 8, 8))
        q = (tgt - loc).to_track_quat('-Z', 'Y'); Rm = q.to_matrix()
        lens, W, H = 60.0, 1400, 900; k = lens / 36.0 * W
        bg = 0; through = 0
        for j in range(0, H, 2):
            for i in range(0, W, 2):
                dcam = Vector(((i + .5 - W / 2) / k, (H / 2 - j - .5) / k, -1)); d = (Rm @ dcam).normalized()
                # only rays that cross the cabin floor footprint (x 14..34, |y| <= 21, at z 6.5 finished)
                if abs(d.z) < 1e-9:
                    continue
                t = (6.5 - loc.z) / d.z
                p = loc + d * t
                if not (14 <= p.x <= 34 and abs(p.y) <= 21):
                    continue
                through += 1
                hit, hl, nr, idx, ob, mm = sc.ray_cast(dv, loc, d)
                if not hit or hl.z < -3:
                    bg += 1
        res[L] = {"background": bg, "rays": through}
    RES["nog"] = res

RES["names_idx"] = names_idx
json.dump(RES, open(f"{OUT}/probe.json", "w"), default=lambda o: list(o) if hasattr(o, "__iter__") else float(o))
print("PROBE DONE", OUT)
