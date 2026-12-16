"""dispute7 §2 P-A Blender worker: classify closed-section exit sites as fin or bevel chord, by thickness measured normal to
the local surface over a tangent patch (colour precedence: every member is the body colour, so the section is the members'
union).  Blender -b <blend> -P c7d7probe.py -- <job.json> <out.json>
job: {"groups": [{"key", "names", "sites": [[x,y,z,member], ...], "fin": null | {"min": [..], "max": [..]}}], "bevel": w,
      "pitch": 0.025, "half": 4, "win": 4, "thin": 0.45}
A site is a FIN if a square window of (win+1)x(win+1) samples (win*pitch = 0.10 mm) containing the site has every sample
exposed (on the union boundary, not inside another member) and thin (closed-union exit along the local inward normal < thin).
Otherwise BEVEL CHORD if the site's own exit is oblique and the site lies within 2 x bevel of a feature edge (dihedral >= 15 deg);
anything else is reported UNCLASSIFIED."""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:]
job = json.load(open(a[0])); OUT = a[1]
deps = bpy.context.evaluated_depsgraph_get()


def evm(n):
    o = bpy.data.objects.get(n)
    if o is None or o.type != "MESH":
        return None
    ev = o.evaluated_get(deps); me = ev.to_mesh(); M = ev.matrix_world
    me.calc_loop_triangles()
    V = np.array([tuple(M @ v.co) for v in me.vertices], float)
    T = np.array([tuple(t.vertices) for t in me.loop_triangles], np.int64).reshape(-1, 3)
    ev.to_mesh_clear()
    return {"V": V, "T": T, "name": n}


def box_mesh(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    V = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    Q = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    T = np.array([t for q in Q for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))], np.int64)
    return {"V": V, "T": T, "name": "synthetic fin"}


def bvh(V, T):
    return BVHTree.FromPolygons([Vector(p) for p in V], [tuple(map(int, t)) for t in T])


def _par(t, p, d):
    hits = 0; o = Vector(p); last = -1
    for _ in range(400):
        h = t.ray_cast(o, d)
        if h[0] is None:
            break
        if h[2] != last:
            hits += 1
        last = h[2]; o = h[0] + d * 1e-5
    return hits % 2


DIRS7 = [Vector(d).normalized() for d in ((0.0123, 0.0071, 1), (1, 0.013, 0.007), (0.011, 1, 0.017), (-0.6, 0.5, -0.62),
                                           (0.58, -0.57, 0.6), (-0.7, -0.71, 0.05), (0.03, -0.7, -0.71))]


def vote_inside(t, p):
    return sum(_par(t, p, d) for d in DIRS7) >= 4


def closed_exit(U, ms, o, d):
    """first crossing along d after which the segment lies outside every member (as c7d6probe union_thick closed)."""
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
            return t0 + 2e-4, bool(h[1].normalized().dot(d) >= 0.5)
    return None, None


def feature_edges(m, ang=15.0):
    V, T = m["V"], m["T"]
    key = np.round(V / 1e-6).astype(np.int64); _, w = np.unique(key, axis=0, return_inverse=True); W = w.reshape(-1)[T]
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); l = np.linalg.norm(n, axis=1); ok = l > 1e-14
    n = n / np.where(l > 0, l, 1)[:, None]
    E = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); F = np.tile(np.arange(len(T)), 3)
    E.sort(1); o = np.lexsort((E[:, 1], E[:, 0])); E, F = E[o], F[o]
    same = np.all(E[1:] == E[:-1], 1)
    out = []
    rep = np.zeros(w.max() + 1, np.int64); rep[w.reshape(-1)] = np.arange(len(V))
    for i in np.flatnonzero(same):
        f0, f1 = F[i], F[i + 1]
        if not (ok[f0] and ok[f1]):
            continue
        if math.degrees(math.acos(max(-1.0, min(1.0, float(n[f0] @ n[f1]))))) >= ang:
            out.append((V[rep[E[i, 0]]], V[rep[E[i, 1]]]))
    # boundary (open) edges are feature edges too
    cnt = np.ones(len(E), bool); cnt[1:] &= ~same; cnt[:-1] &= ~same
    for i in np.flatnonzero(cnt):
        out.append((V[rep[E[i, 0]]], V[rep[E[i, 1]]]))
    if not out:
        return np.zeros((0, 3)), np.zeros((0, 3))
    A = np.array([e[0] for e in out]); B = np.array([e[1] for e in out])
    return A, B


def seg_dist(p, A, B):
    if not len(A):
        return float("inf")
    e = B - A; ee = (e * e).sum(1); ee[ee == 0] = 1e-30
    u = np.clip(((p - A) * e).sum(1) / ee, 0, 1)
    return float(np.linalg.norm(p - (A + u[:, None] * e), axis=1).min())


def classify(g):
    ms = [evm(n) for n in g["names"]]; ms = [m for m in ms if m is not None]
    if g.get("fin"):
        ms.append(box_mesh(g["fin"]["min"], g["fin"]["max"]))
    for m in ms:
        m["bvh"] = bvh(m["V"], m["T"]); m["fe"] = feature_edges(m)
    V = np.vstack([m["V"] for m in ms]); off = np.cumsum([0] + [len(m["V"]) for m in ms])
    T = np.vstack([m["T"] + off[k] for k, m in enumerate(ms)]); own = np.concatenate([[k] * len(m["T"]) for k, m in enumerate(ms)])
    U = bvh(V, T)
    FA = np.vstack([m["fe"][0] for m in ms]); FB = np.vstack([m["fe"][1] for m in ms])
    pitch, half, win, thin, bev = job["pitch"], job["half"], job["win"], job["thin"], job["bevel"]
    sites = list(g["sites"])
    if g.get("fin"):   # the fin's two large faces (normal +-x) and its tip face
        lo, hi = np.array(g["fin"]["min"]), np.array(g["fin"]["max"]); c = (lo + hi) / 2
        sites += [[float(hi[0]), float(c[1]), float(c[2]), "synthetic fin"], [float(lo[0]), float(c[1]), float(c[2]), "synthetic fin"]]
    recs = []
    for sid, s in enumerate(sites):
        p = Vector(s[:3]); mk = [m["name"] for m in ms].index(s[3]) if s[3] in [m["name"] for m in ms] else None
        loc, nr, idx, dd = (ms[mk]["bvh"] if mk is not None else U).find_nearest(p)
        n = nr.normalized()
        site_d, site_ok = closed_exit(U, ms, loc - n * 2e-4, -n)
        exposed = not any(vote_inside(mm["bvh"], loc + n * 2e-4) for mm in ms)
        ed = seg_dist(np.array(loc), FA, FB)
        u = n.orthogonal().normalized(); v = n.cross(u).normalized()
        N = 2 * half + 1; TH = np.full((N, N), np.nan); EX = np.zeros((N, N), bool); OB = np.zeros((N, N), bool)
        for i in range(N):
            for j in range(N):
                q0 = loc + u * ((i - half) * pitch) + v * ((j - half) * pitch)
                q, nq, fi, dq = U.find_nearest(q0)
                if q is None or dq > 0.5 * pitch * half:
                    continue
                nq = nq.normalized()
                EX[i, j] = not any(vote_inside(mm["bvh"], q + nq * 2e-4) for mm in ms)
                t, okk = closed_exit(U, ms, q - nq * 2e-4, -nq)
                TH[i, j] = t if t is not None else np.nan; OB[i, j] = okk is False
        thin_m = EX & np.isfinite(TH) & (TH < thin)
        fin = False; best = 0
        for k in range(1, N):   # largest all-thin square (k+1 samples a side) containing the centre
            for i0 in range(max(0, half - k), min(half, N - 1 - k) + 1):
                for j0 in range(max(0, half - k), min(half, N - 1 - k) + 1):
                    if thin_m[i0:i0 + k + 1, j0:j0 + k + 1].all():
                        best = max(best, k); fin = fin or k >= win
        cw = slice(half - win // 2, half + win // 2 + 1)
        ex_c = EX[cw, cw] & np.isfinite(TH[cw, cw])
        nt = TH[cw, cw][ex_c & ~OB[cw, cw]]
        if fin:
            cls = "FIN"
        elif site_ok is False and ed <= 2 * bev:
            cls = "BEVEL CHORD"
        else:
            cls = "NOT FIN, NOT BEVEL CHORD"
        recs.append({"id": sid, "site": [round(float(x), 4) for x in s[:3]], "member": s[3], "on_surface": list(loc), "normal": list(n),
                     "site_exit": site_d, "site_exit_oblique": site_ok is False, "site_exposed": bool(exposed), "edge_dist": ed,
                     "normal_thickness_min": float(nt.min()) if len(nt) else None,
                     "normal_thickness_median": float(np.median(nt)) if len(nt) else None,
                     "centre_window_exposed": int(ex_c.sum()), "centre_window_n": int(ex_c.size),
                     "thin_exposed_samples": int(thin_m.sum()), "thin_square_mm": round(best * pitch, 4),
                     "class": cls})
    return recs


R = {}
for g in job["groups"]:
    R[g["key"]] = classify(g)
json.dump(R, open(OUT, "w"), indent=1)
print("done", {k: len(v) for k, v in R.items()})
