"""dispute6 Blender worker (c7 T4): clamp equality, self-crossings, local closed sections at the door corner,
union stock at named sites, certified door sweep and wheel rotation with endplay.
  Blender -b <blend> -P c7d6probe.py -- <job.json> <outdir>
job: {"tasks": [...], ...task specs}. Units: world = finished mm."""
import bpy, bmesh, sys, json, math, re
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.geometry import intersect_ray_tri

a = sys.argv[sys.argv.index("--") + 1:]
job = json.load(open(a[0])); OUT = a[1]; tasks = job["tasks"]; RES = {}
deps = bpy.context.evaluated_depsgraph_get()


def evm(n, fresh=False):
    o = bpy.data.objects.get(n)
    if o is None or o.type != "MESH":
        return None
    dg = bpy.context.evaluated_depsgraph_get() if fresh else deps
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world
    me.calc_loop_triangles()
    V = np.array([tuple(M @ v.co) for v in me.vertices], float)
    T = np.array([tuple(t.vertices) for t in me.loop_triangles], np.int64).reshape(-1, 3)
    ev.to_mesh_clear()
    return {"V": V, "T": T}


def bvh(V, T):
    return BVHTree.FromPolygons([Vector(p) for p in V], [tuple(map(int, t)) for t in T])


# ------------------------------------------------------------------ self / pair crossings (edge-triangle test)
def seg_tri(p, q, A, B, C):
    d = q - p; L = d.length
    if L < 1e-12:
        return False
    h = intersect_ray_tri(A, B, C, d / L, p, True)
    if h is None:
        return False
    t = (h - p).length
    return 1e-7 < t < L - 1e-7


def crossings(V, T, zmax=None, V2=None, T2=None):
    """non-adjacent triangle pairs where an edge of one pierces the other (vertex welding 1e-6 for adjacency)."""
    key = np.round(V / 1e-6).astype(np.int64)
    _, wid = np.unique(key, axis=0, return_inverse=True); W = wid.reshape(-1)[T]
    selfm = V2 is None
    if selfm:
        V2, T2, W2 = V, T, W
    else:
        k2 = np.round(V2 / 1e-6).astype(np.int64)
        allk = np.concatenate([key, k2]); _, w_ = np.unique(allk, axis=0, return_inverse=True); w_ = w_.reshape(-1)
        W = w_[:len(V)][T]; W2 = w_[len(V):][T2]
    t1, t2 = bvh(V, T), bvh(V2, T2)
    hits = []
    for i, j in t1.overlap(t2):
        if selfm and i >= j:
            continue
        if set(W[i]) & set(W2[j]):
            continue
        a_ = [Vector(V[k]) for k in T[i]]; b_ = [Vector(V2[k]) for k in T2[j]]
        if zmax is not None and min((sum(a_, Vector()) / 3).z, (sum(b_, Vector()) / 3).z) >= zmax:
            continue
        x = any(seg_tri(a_[e], a_[(e + 1) % 3], *b_) for e in range(3)) or any(seg_tri(b_[e], b_[(e + 1) % 3], *a_) for e in range(3))
        if x:
            hits.append([int(i), int(j), list((sum(a_, Vector()) / 3))])
    return hits


def inject_cross(V, T, z, xhint=None):
    """one triangle piercing the skin triangle nearest z (and x hint), no shared vertices."""
    C = V[T].mean(1)
    d = np.abs(C[:, 2] - z) + (0 if xhint is None else 0.1 * np.abs(C[:, 0] - xhint))
    i = int(np.argmin(d)); A, B, Cc = V[T[i]]
    n = np.cross(B - A, Cc - A); n /= np.linalg.norm(n); c = (A + B + Cc) / 3
    u = (B - A) / np.linalg.norm(B - A)
    P = np.array([c + n * 0.1, c - n * 0.1, c + u * 0.5])
    k = len(V)
    return np.vstack([V, P]), np.vstack([T, [[k, k + 1, k + 2]]]), c.tolist()


if "cross" in tasks:
    cr = {}
    for spec in job["cross"]:
        n = spec["obj"]; m = evm(n)
        V, T = m["V"], m["T"]; inj = None
        if spec.get("inject_z") is not None:
            V, T, inj = inject_cross(V, T, spec["inject_z"], spec.get("inject_x"))
        h = crossings(V, T, spec.get("zmax"))
        cr[spec["key"]] = {"n": len(h), "first": h[:6], "inject": inj, "tris": int(len(T))}
    for spec in job.get("cross_pair", []):
        A_, B_ = evm(spec["a"]), evm(spec["b"])
        h = crossings(A_["V"], A_["T"], spec.get("zmax"), B_["V"], B_["T"])
        cr[spec["key"]] = {"n": len(h), "first": h[:6]}
    RES["cross"] = cr

# ------------------------------------------------------------------ clamp equality on the door skin's Bevel
if "clamp" in tasks:
    cl = {}
    for L in "LR":
        n = f"{L} rear door skin"; o = bpy.data.objects[n]
        bv = [m for m in o.modifiers if m.type == "BEVEL"]
        rec = {"bevels": [{"name": m.name, "width": m.width, "limit": m.limit_method, "clamp": m.use_clamp_overlap,
                           "segments": m.segments} for m in bv]}
        A_ = evm(n, True)
        for m in bv:
            m.use_clamp_overlap = not m.use_clamp_overlap
        bpy.context.view_layer.update()
        B_ = evm(n, True)
        for m in bv:
            m.use_clamp_overlap = not m.use_clamp_overlap
        bpy.context.view_layer.update()
        same_topo = A_["V"].shape == B_["V"].shape and np.array_equal(A_["T"], B_["T"])
        rec["same_topology"] = bool(same_topo)
        rec["max_vertex_diff"] = float(np.abs(A_["V"] - B_["V"]).max()) if same_topo else None
        rec["verts"] = [len(A_["V"]), len(B_["V"])]
        rec["cross_as_built"] = len(crossings(A_["V"], A_["T"]))
        rec["cross_toggled"] = len(crossings(B_["V"], B_["T"]))
        cl[L] = rec
    RES["clamp"] = cl


# ------------------------------------------------------------------ local closed sections (plane y = const)
def section(n, y):
    o = bpy.data.objects.get(n)
    if o is None:
        return np.zeros((0, 4))
    ev = o.evaluated_get(deps); me = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(ev.matrix_world); ev.to_mesh_clear()
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0), dist=1e-7)
    S = [(e.verts[0].co.x, e.verts[0].co.z, e.verts[1].co.x, e.verts[1].co.z) for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    bm.free()
    return np.array(S, float).reshape(-1, 4)


if "sect" in tasks:
    sp = job["sect"]; out = {}
    for L, s in (("L", -1), ("R", 1)):
        sk = evm(f"{L} rear door skin")["V"]; bx = sp["face_box"]
        m = (sk[:, 0] >= bx[0]) & (sk[:, 0] <= bx[1]) & (sk[:, 2] >= bx[2]) & (sk[:, 2] <= bx[3])
        yo = float(np.abs(sk[m, 1]).max())
        out[f"{L}_y_outer"] = yo
        for dy in sp["depths"]:
            y = s * (yo - dy)
            for n in sp["names"]:
                out[f"{L}|{dy}|{n}"] = section(n.replace("{L}", L), y).tolist()
    RES["sect"] = out


# ------------------------------------------------------------------ union stock (section-normal) at sites
def _par(t, p, d):
    """crossings of a ray from p along d; a re-hit of the same face (BVH epsilon after a 1e-6 step) is not counted again."""
    hits = 0; o = Vector(p); last = -1
    for _ in range(400):
        h = t.ray_cast(o, d)
        if h[0] is None:
            break
        if h[2] != last:
            hits += 1
        last = h[2]; o = h[0] + d * 1e-5
    return hits % 2


def inside(t, p):
    return _par(t, p, Vector((0.0123, 0.0071, 1)).normalized()) == 1


DIRS7 = [Vector(d).normalized() for d in ((0.0123, 0.0071, 1), (1, 0.013, 0.007), (0.011, 1, 0.017), (-0.6, 0.5, -0.62),
                                           (0.58, -0.57, 0.6), (-0.7, -0.71, 0.05), (0.03, -0.7, -0.71))]


def vote_inside(t, p):
    """7-direction parity vote (majority), robust to a ray grazing an edge or an open seam."""
    return sum(_par(t, p, d) for d in DIRS7) >= 4


def union_thick(names, box, closed=False):
    """closed=True: closed local section over the group (colour precedence: all members are the body colour). All crossings
    along the inward normal are collected; each segment between consecutive crossings is classified at its midpoint by a
    7-ray parity vote per member (away from any surface); the stock is the distance to the first crossing after which the
    segment lies outside every member. Coincident crossings (< 2e-5 apart) are not classified."""
    ms = [evm(n) for n in names]; ms = [m for m in ms if m is not None]
    for m in ms:
        m["bvh"] = bvh(m["V"], m["T"])
    V = np.vstack([m["V"] for m in ms]); off = np.cumsum([0] + [len(m["V"]) for m in ms])
    T = np.vstack([m["T"] + off[k] for k, m in enumerate(ms)]); own = np.concatenate([[k] * len(m["T"]) for k, m in enumerate(ms)])
    U = bvh(V, T); th = []; edge = []
    for k, m in enumerate(ms):
        for t in m["T"]:
            A, B, C = (Vector(m["V"][i]) for i in t)
            pn = (B - A).cross(C - A)
            if pn.length < 1e-12:
                continue
            pn.normalize(); pc = (A + B + C) / 3
            if not (box["x"][0] <= pc.x <= box["x"][1] and box["z"][0] <= pc.z <= box["z"][1] and box["absy"][0] <= abs(pc.y) <= box["absy"][1]):
                continue
            if "rc" in box:   # annulus about (cx, cz) in xz: r in [r0, r1], angle in [a0, a1] deg
                cx_, cz_, r0, r1, a0, a1 = box["rc"]
                rr = math.hypot(pc.x - cx_, pc.z - cz_); aa = math.degrees(math.atan2(pc.z - cz_, pc.x - cx_)) % 360
                if not (r0 <= rr <= r1 and a0 <= aa <= a1):
                    continue
            o = pc - pn * 2e-4
            par = [(vote_inside if closed else inside)(mm["bvh"], o) for mm in ms]
            if not par[k]:
                continue
            d = -pn; p = o; dist = 2e-4; ok = ed = False; last = -1
            if closed:
                hs = []; q = o; lt = -1
                for _ in range(64):
                    h = U.ray_cast(q, d)
                    if h[0] is None:
                        break
                    if h[2] != lt:
                        hs.append(((h[0] - o).length, h))
                    lt = h[2]; q = h[0] + d * 1e-5
                for i, (t0, h) in enumerate(hs):
                    t1 = hs[i + 1][0] if i + 1 < len(hs) else t0 + 0.05
                    if t1 - t0 < 2e-5:
                        continue
                    mid = o + d * ((t0 + t1) / 2)
                    if not any(vote_inside(mm["bvh"], mid) for mm in ms):
                        ok = h[1].normalized().dot(d) >= 0.5; ed = not ok; dist = t0 + 2e-4; break
                (th if ok else edge if ed else []).append((dist, list(pc), names[k]))
                continue
            for _ in range(64):
                h = U.ray_cast(p, d)
                if h[0] is None:
                    break
                dist += (h[0] - p).length
                if h[2] == last:
                    p = h[0] + d * 1e-4; dist += 1e-4; continue
                last = h[2]; p = h[0] + d * 1e-5; dist += 1e-5
                par[own[h[2]]] = not par[own[h[2]]]
                if not any(par):
                    ok = h[1].normalized().dot(d) >= 0.5; ed = not ok; break
            (th if ok else edge if ed else []).append((dist, list(pc), names[k]))
    th.sort(key=lambda q: q[0]); edge.sort(key=lambda q: q[0])
    return th, edge


if "thick" in tasks:
    tk = {}
    for spec in job["thick"]:
        for L in "LR":
            th, ed = union_thick([n.replace("{L}", L) for n in spec["names"]], spec["box"], spec.get("closed", False))
            tk[f"{L} {spec['key']}"] = {"min": th[0][0] if th else None, "at": th[0][1] if th else None, "obj": th[0][2] if th else None,
                                       "n": len(th), "low": th[:8], "edge_n": len(ed), "edge": ed[:8],
                                       "edge_lt045": [e for e in ed if e[0] < 0.45]}
    RES["thick"] = tk

if "point" in tasks:   # where a named point lies: nearest face / normal per object, inside parity
    pt = {}
    for spec in job["point"]:
        p = Vector(spec["p"]); rec = {}
        for n in spec["names"]:
            m = evm(n); t = bvh(m["V"], m["T"]); loc, nr, idx, d = t.find_nearest(p)
            rec[n] = {"dist": d, "normal": list(nr), "loc": list(loc), "inside": inside(t, p), "inside_vote7": vote_inside(t, p)}
        pt[spec["key"]] = rec
    RES["point"] = pt


# ------------------------------------------------------------------ exact polyhedral distance (vertex/face both ways + edge/edge)
def edges_of(T):
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e.sort(1)
    return np.unique(e, axis=0)


def segseg(P0, P1, Q0, Q1):
    """vectorised closest distance between segment arrays (n,3)."""
    d1, d2, r = P1 - P0, Q1 - Q0, P0 - Q0
    a = (d1 * d1).sum(1); e = (d2 * d2).sum(1); f = (d2 * r).sum(1); c = (d1 * r).sum(1); b = (d1 * d2).sum(1)
    den = a * e - b * b
    s = np.where(den > 1e-14, np.clip((b * f - c * e) / np.where(den > 1e-14, den, 1), 0, 1), 0.0)
    t = (b * s + f) / np.where(e > 1e-14, e, 1)
    t0 = t < 0; t1 = t > 1
    t = np.clip(t, 0, 1)
    s = np.where(t0, np.clip(-c / np.where(a > 1e-14, a, 1), 0, 1), np.where(t1, np.clip((b - c) / np.where(a > 1e-14, a, 1), 0, 1), s))
    return np.linalg.norm(P0 + d1 * s[:, None] - (Q0 + d2 * t[:, None]), axis=1)


class Fixed:
    def __init__(s, V, T):
        s.V, s.T = V, T; s.t = bvh(V, T); s.E = edges_of(T)
        s.kd = KDTree(len(s.E)); M = (V[s.E[:, 0]] + V[s.E[:, 1]]) / 2
        for i, p in enumerate(M):
            s.kd.insert(Vector(p), i)
        s.kd.balance(); s.half = float(np.linalg.norm(V[s.E[:, 0]] - V[s.E[:, 1]], axis=1).max()) / 2


def exact_min(Vm, Tm, Em, Fx, cap=3.0):
    tm = bvh(Vm, Tm)
    if tm.overlap(Fx.t):
        return 0.0, None
    best, at = cap, None
    for p in Vm:
        h = Fx.t.find_nearest(Vector(p), best)
        if h[0] is not None and h[3] < best:
            best, at = h[3], list(p)
    for p in Fx.V:
        h = tm.find_nearest(Vector(p), best)
        if h[0] is not None and h[3] < best:
            best, at = h[3], list(p)
    if best >= cap:
        return best, None
    # edge/edge near the current minimum
    M = (Vm[Em[:, 0]] + Vm[Em[:, 1]]) / 2; hm = np.linalg.norm(Vm[Em[:, 0]] - Vm[Em[:, 1]], axis=1) / 2
    near = []
    for i in range(len(Em)):
        h = Fx.t.find_nearest(Vector(M[i]), best + hm[i])
        if h[0] is None:
            continue
        for _, j, _ in Fx.kd.find_range(Vector(M[i]), best + hm[i] + Fx.half):
            near.append((i, j))
    if near:
        I = np.array(near)
        d = segseg(Vm[Em[I[:, 0], 0]], Vm[Em[I[:, 0], 1]], Fx.V[Fx.E[I[:, 1], 0]], Fx.V[Fx.E[I[:, 1], 1]])
        k = int(np.argmin(d))
        if d[k] < best:
            best, at = float(d[k]), list(Vm[Em[I[k, 0], 0]])
    return float(best), at


def certify(f, seeds, r, bound, mind=1e-4):
    """f(theta deg) -> distance. Interval [a,b] certified if min(f(a), f(b)) - r*dtheta/2 >= bound; else bisect.
    Stops (FAIL) when a sample is < bound or the interval is below mind (radians)."""
    cache = {}
    def F(t):
        if t not in cache:
            cache[t] = f(t)
        return cache[t]
    stack = [(seeds[i], seeds[i + 1]) for i in range(len(seeds) - 1)]
    worst_lb = (9e9, None); fail = None
    while stack:
        a_, b_ = stack.pop()
        da, db = F(a_), F(b_)
        if min(da, db) < bound:
            fail = ("sample", a_ if da < db else b_, min(da, db)); break
        lb = min(da, db) - r * math.radians(b_ - a_) / 2
        if lb >= bound:
            if lb < worst_lb[0]:
                worst_lb = (lb, [a_, b_])
            continue
        if math.radians(b_ - a_) < mind:
            fail = ("resolution", a_, lb); break
        m = (a_ + b_) / 2; stack += [(a_, m), (m, b_)]
    smin = min(cache.items(), key=lambda kv: kv[1])
    return {"cert_lb": worst_lb[0], "lb_interval": worst_lb[1], "sampled_min": smin[1], "at_deg": smin[0], "evals": len(cache),
            "fail": fail, "ok": fail is None}


def rotz(V, P0, deg):
    t = math.radians(deg); c, s_ = math.cos(t), math.sin(t); X = V - P0
    return np.column_stack([X[:, 0] * c - X[:, 1] * s_, X[:, 0] * s_ + X[:, 1] * c, X[:, 2]]) + P0


def box_mesh(c, d):
    c = np.asarray(c, float); h = np.asarray(d, float) / 2
    V = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float) * h + c
    T = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    return {"V": V, "T": T}


if "sweep" in tasks:
    sp = job["sweep"]; out = {}
    for L, s in (("L", -1), ("R", 1)):
        if L not in sp.get("sides", "LR"):
            continue
        P0 = np.array(bpy.data.objects[f"{L} rear door • pivot"].matrix_world.translation)
        fixed = {}
        for n, b in sp["fixed"]:
            m = evm(n.replace("{L}", L))
            if m is not None:
                fixed[n.replace("{L}", L)] = (Fixed(m["V"], m["T"]), b)
        for bx in sp.get("boxes", []):
            if bx["side"] == L:
                m = box_mesh(bx["c"], bx["d"]); fixed[bx["name"]] = (Fixed(m["V"], m["T"]), bx["bound"])
        for dn in sp["door"]:
            dm = evm(dn.replace("{L}", L))
            if dm is None:
                continue
            r = float(np.linalg.norm((dm["V"] - P0)[:, :2], axis=1).max()); Em = edges_of(dm["T"])
            for fn, (Fx, bnd) in fixed.items():
                f = lambda deg: exact_min(rotz(dm["V"], P0, s * deg), dm["T"], Em, Fx, bnd + r * math.radians(sp["seeds"][-1]))[0]
                rec = certify(f, sp["seeds"], r, bnd)
                rec.update({"bound": bnd, "r_max": r})
                out[f"{dn.replace('{L}', L)} x {fn}"] = rec
                print("SWEEP", dn.replace("{L}", L), fn, rec["ok"], round(rec["sampled_min"], 4), rec["evals"], flush=True)
        out[f"{L} pivot"] = P0.tolist()
    RES["sweep"] = out

if "wheel" in tasks:
    sp = job["wheel"]; out = {}
    for L, s in (("L", -1), ("R", 1)):
        c = np.array(sp["centre"][L], float)
        fixed = {n.replace("{L}", L): Fixed(m["V"], m["T"]) for n in sp["fixed"] if (m := evm(n.replace("{L}", L))) is not None}
        for part in sp["parts"]:
            pm = evm(part.replace("{L}", L)); Em = edges_of(pm["T"])
            r = float(np.linalg.norm((pm["V"] - c)[:, [0, 2]], axis=1).max())
            for ey in sp["endplay"]:
                for fn, Fx in fixed.items():
                    def f(deg, pm=pm, Fx=Fx, ey=ey):
                        t = math.radians(deg); ca, sa = math.cos(t), math.sin(t); X = pm["V"] - c
                        Xr = np.column_stack([X[:, 0] * ca - X[:, 2] * sa, X[:, 1] + ey, X[:, 0] * sa + X[:, 2] * ca]) + c
                        return exact_min(Xr, pm["T"], Em, Fx, sp["bound"] + r * math.radians(15))[0]
                    rec = certify(f, [15.0 * k for k in range(25)], r, sp["bound"])
                    rec.update({"bound": sp["bound"], "r_max": r, "endplay_y": ey})
                    out[f"{part.replace('{L}', L)} y{ey:+.2f} x {fn}"] = rec
        print("WHEEL", L, flush=True)
    RES["wheel"] = out

json.dump(RES, open(f"{OUT}/d6.json", "w"), default=float)
print("D6 DONE", OUT)
