"""C30 FINAL-F FF0: G9a audit datum and depth definition (deposited), plus the FF1c G9b cargo-corner gate (CAD).

G9a (FF0 a-d, FF10 'no 5 % allowance'):
  a. Sample transform build frame -> print frame = FD1 fin warp (c30kit.zmap, k and z_root from geometry.json c30.fin_trim; applied to
     every Fuselage_Aft sample above z_root, exactly as the shipped mesh was warped) -> layout rot/offset -> + the plate's MEASURED object
     lift (first model course bottom z of that object in the G-code minus the CAD bottom of the transformed STLs).
  b. Depth: the true 3-D skin normal n* (mean face normal of the CAD STL at the four lip points q +-0.40 v +-0.15 t, sign of the logged
     normal) is intersected with the E-derived bead volume of that object (all model extrusions; Support/Raft/Skirt/Prime excluded):
       prism   bead = 2-D capsule of width area/h (= w_E - h (1 - pi/4)) extruded over the course [ztop - h, ztop];
       rounded bead = stadium section of the same area: half-width (w_E - h)/2 + sqrt(h^2/4 - zeta^2), zeta from the course mid.
     Each bead is convex, so the line q + a v + s n* meets it in one interval; the deposited surface s_dep(a) is the maximum upper root
     over all beads (golden-section minimum + bisection, tolerance < 1e-6), s in [-1.2, +0.8].  The lip line is a least-squares fit of
     s_dep over a = +-0.30..0.46 (0.02 step, both sides); depth(a) = lip(a) - s_dep(a) over the centre band a = -0.05..+0.05 (0.01 step).
     The gate value is the MINIMUM over the band (every point of the centre band must be >= 0.300), in BOTH models, never rounded before
     the compare.  The band maximum and the a = 0 value are reported as well.
  c. Densifier: ceil(L / 0.25) steps per edge, closed loops ("outline" polylines whose closing gap <= 1.5 x their longest edge) carry
     closed = True and their closing edge is sampled; every sample must be classified (lip >= 5/9 hits per side and all 11 centre
     offsets hit): 0 unclassified samples or the gate FAILS.
  d. Full failure list by feature with continuous start/end extents (arc length and installed-frame points), the named sites, and phi
     (P3 print frame: phi = lip z - highest G-code slicing midplane <= lip z) for every failing top-facing wing sample (|n_z| >= 0.90).
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import shapely as sh
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30paths as P  # noqa: E402

S = 1.766575
X_CUT29 = 119.5
NOT_MODEL = ("Custom", "Prime tower", "Skirt", "Brim", "Wipe", "Support", "Support interface", "Support transition", "Raft")
STEP = 0.25
LIP = np.round(np.arange(0.30, 0.46001, 0.02), 4)          # 9 per side
CEN = np.round(np.arange(-0.05, 0.05001, 0.01), 4)         # 11
AOFF = np.concatenate([-LIP[::-1], CEN, LIP])               # 29 offsets
S_LO, S_HI = -1.2, 0.8
THR = 0.300
LIP_MIN = 5
GOLD = (math.sqrt(5) - 1) / 2

NAMED = {
    "fore door": [45.555, -14.198, 34.148],
    "rudder": [315.302, -1.758, 50.821],
    "cargo corner": [234.27, -16.05, 26.46],
    "lower aft door": [245.837, 10.784, 18.384],
    "Wing_L fixed LE a": [175.448, -91.420, 29.096],
    "Wing_L fixed LE b": [174.722, -90.537, 29.017],
    "Wing_L CS": [164.984, -45.931, 24.339],
    "Wing_L 141": [141.086, -50.347, 26.495],
}
NAMED_VERTEX = {"cargo point 4": ("Cargo door outline", 4), "cargo point 12": ("Cargo door outline", 12)}


def unit(a):
    a = np.asarray(a, float)
    return a / max(np.linalg.norm(a), 1e-12)


# ------------------------------------------------------------------ polylines / densifier
def polylines(geo):
    out = []
    for gi, g in enumerate(geo["grooves"]):
        a = np.array(g["points"], float)
        p = a[:, :3] * S
        n = a[:, 3:6] / np.linalg.norm(a[:, 3:6], axis=1)[:, None]
        d = a[:, 6] * S
        seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
        gap = float(np.linalg.norm(p[0] - p[-1]))
        closed = "outline" in g["feature"].lower() and gap <= 1.5 * float(seg.max())
        out.append(dict(g=gi, feature=g["feature"], group=g["group"], p=p, n=n, d=d, closed=closed, gap=gap))
    return out


def densify(pl, step=STEP):
    """samples every <= step: ceil(L/step) per edge incl. the closing edge of a closed loop."""
    p, n, d = pl["p"], pl["n"], pl["d"]
    m = len(p)
    edges = [(i, i + 1) for i in range(m - 1)] + ([(m - 1, 0)] if pl["closed"] else [])
    dirs = [unit(p[j] - p[i]) for i, j in edges]
    rows = []
    arc = 0.0
    for ei, (i, j) in enumerate(edges):
        a, b = p[i], p[j]
        L = float(np.linalg.norm(b - a))
        k = max(1, math.ceil(L / step - 1e-9))
        for q in range(k):
            t = q / k
            if q == 0:
                prev = dirs[ei - 1] if (ei > 0 or pl["closed"]) else None
                tg = dirs[ei] if prev is None else unit(dirs[ei] + prev)
                vtx = i
            else:
                tg, vtx = dirs[ei], None
            nn = unit(n[i] * (1 - t) + n[j] * t)
            rows.append(dict(g=pl["g"], feature=pl["feature"], group=pl["group"], p=a + t * (b - a), n=nn, t=tg,
                             d=float(d[i] * (1 - t) + d[j] * t), s=arc + t * L, edge=ei, vertex=vtx,
                             closing=bool(pl["closed"] and ei == len(edges) - 1)))
        arc += L
    if not pl["closed"]:
        rows.append(dict(g=pl["g"], feature=pl["feature"], group=pl["group"], p=p[-1].copy(), n=n[-1].copy(), t=dirs[-1],
                         d=float(d[-1]), s=arc, edge=len(edges) - 1, vertex=m - 1, closing=False))
    for r in rows:
        r["t"] = unit(r["t"] - r["n"] * float(r["t"] @ r["n"]))
    return rows, arc


def max_spacing(rows, closed, length):
    s = np.array([r["s"] for r in rows])
    gaps = np.diff(s)
    if closed:
        gaps = np.append(gaps, length - s[-1] + s[0])
    return float(gaps.max())


def part_of(p, group):
    if group == "Fuselage":
        return "Fuselage_Fore" if p[0] < X_CUT29 * S else "Fuselage_Aft"
    return group


def warp(p, n, t, part, zr, k):
    """FD1 fin warp (c30kit.zmap) of a build-frame sample: z' = zr + k (z - zr) above zr on Fuselage_Aft."""
    if part != "Fuselage_Aft" or p[2] <= zr:
        return p, n, t
    p = p.copy(); p[2] = zr + k * (p[2] - zr)
    n = unit(np.array([n[0], n[1], n[2] / k]))
    t = unit(np.array([t[0], t[1], t[2] * k]))
    return p, n, t


# ------------------------------------------------------------------ deposit (beads)
class Beads:
    def __init__(self, R, obj_name):
        oid = [k for k, v in R["names"].items() if v == obj_name]
        if not oid and len(R["names"]) == 1:      # single-object plate (P1/P2): G-code carries no object label
            oid = list(R["names"])
        assert oid, (obj_name, R["names"])
        extr = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
        m = extr & ~P.feat_mask(R, NOT_MODEL) & np.isin(R["obj"], oid)
        self.x0, self.y0, self.x1, self.y1 = (R[k][m].astype(float) for k in ("x0", "y0", "x1", "y1"))
        self.h = R["h"][m].astype(float)
        self.zt = R["ztop"][m].astype(float)
        self.zb = self.zt - self.h
        self.wr = np.clip(R["w"][m].astype(float), 0.05, 2.0)                  # rounded (E-derived) width
        self.wp = np.maximum(self.wr - self.h * (1 - math.pi / 4), 0.02)       # prism width = area / h
        hw = self.wr / 2
        self.box = (np.minimum(self.x0, self.x1) - hw, np.minimum(self.y0, self.y1) - hw,
                    np.maximum(self.x0, self.x1) + hw, np.maximum(self.y0, self.y1) + hw)
        self.tree = sh.STRtree(sh.box(*self.box))
        self.zfirst = float(self.zb.min())
        cz = np.unique(np.round(self.zt, 4))
        self.mid = np.array(sorted({round(float(z - np.median(self.h[np.round(self.zt, 4) == z]) / 2), 5) for z in cz}))
        self.n = int(m.sum())
        self.fills = []          # control fills: (c, T, V, N, ht, hv, nlo, nhi) oriented boxes of deposited material

    def candidates(self, pts, pad=0.0):
        lo = pts.min(0) - pad; hi = pts.max(0) + pad
        idx = self.tree.query(sh.box(lo[0], lo[1], hi[0], hi[1]))
        idx = idx[(self.zt[idx] >= lo[2]) & (self.zb[idx] <= hi[2])]
        return idx


def _g(model, s, P0, D, z0, nz, ax, ay, bx, by, zm, h, w):
    x = P0[:, 0] + s * D[:, 0]; y = P0[:, 1] + s * D[:, 1]
    ex, ey = bx - ax, by - ay
    L2 = np.maximum(ex * ex + ey * ey, 1e-12)
    u = np.clip(((x - ax) * ex + (y - ay) * ey) / L2, 0, 1)
    dist = np.hypot(x - ax - u * ex, y - ay - u * ey)
    if model == "prism":
        return dist - w / 2
    zeta = z0 + s * nz - zm
    return dist - ((w - h) / 2 + np.sqrt(np.maximum(h * h / 4 - zeta * zeta, 0.0)))


def surface(B, q, n, v, aoff=AOFF, model="prism", lo=S_LO, hi=S_HI):
    """outermost deposit point s along q + a v + s n for each a (nan where no bead is met in [lo, hi])."""
    starts = q[None, :] + aoff[:, None] * v[None, :]
    ends = np.vstack([starts + lo * n, starts + hi * n])
    cand = B.candidates(ends, pad=0.02)
    out = np.full(len(aoff), np.nan)
    if len(cand):
        na, nc = len(aoff), len(cand)
        ia = np.repeat(np.arange(na), nc); ic = np.tile(cand, na)
        P0 = starts[ia, :2]; D = np.repeat(n[None, :2], len(ia), 0)
        z0 = starts[ia, 2]; nz = n[2]
        zb, zt, h = B.zb[ic], B.zt[ic], B.h[ic]
        zm = zt - h / 2
        if abs(nz) < 1e-9:
            ok = (z0 >= zb) & (z0 <= zt)
            sa = np.full(len(ia), lo); sb = np.full(len(ia), hi)
        else:
            s1 = (zb - z0) / nz; s2 = (zt - z0) / nz
            sa = np.maximum(np.minimum(s1, s2), lo); sb = np.minimum(np.maximum(s1, s2), hi)
            ok = sa < sb
        if ok.any():
            sel = np.flatnonzero(ok)
            args = (P0[sel], D[sel], z0[sel], nz, B.x0[ic[sel]], B.y0[ic[sel]], B.x1[ic[sel]], B.y1[ic[sel]], zm[sel], h[sel],
                    (B.wp if model == "prism" else B.wr)[ic[sel]])
            a_, b_ = sa[sel].copy(), sb[sel].copy()
            # golden-section minimum of the convex g on [a_, b_]
            c_ = b_ - GOLD * (b_ - a_); d_ = a_ + GOLD * (b_ - a_)
            gc = _g(model, c_, *args); gd = _g(model, d_, *args)
            for _ in range(40):
                left = gc < gd
                b_ = np.where(left, d_, b_); a_ = np.where(left, a_, c_)
                c2 = b_ - GOLD * (b_ - a_); d2 = a_ + GOLD * (b_ - a_)
                c_, d_ = c2, d2
                gc = _g(model, c_, *args); gd = _g(model, d_, *args)
            smin = (a_ + b_) / 2
            hit = _g(model, smin, *args) <= 0
            if hit.any():
                hs = np.flatnonzero(hit)
                lo_ = smin[hs]; hi_ = sb[sel][hs]
                ghi = _g(model, hi_, *(x[hs] if isinstance(x, np.ndarray) else x for x in args))
                root = hi_.copy()
                need = ghi > 0
                if need.any():
                    l2, h2 = lo_[need], hi_[need]
                    ar = tuple(x[hs][need] if isinstance(x, np.ndarray) else x for x in args)
                    for _ in range(32):
                        mid = (l2 + h2) / 2
                        inside = _g(model, mid, *ar) <= 0
                        l2 = np.where(inside, mid, l2); h2 = np.where(inside, h2, mid)
                    root[need] = l2
                ia_h = ia[sel][hs]
                np.fmax.at(out, ia_h, root)
    for (c, T, V, N, ht, hv, nlo, nhi) in B.fills:         # control fill boxes (oriented) = extra deposited material
        for i, a in enumerate(aoff):
            o = starts[i]
            lo_s, hi_s = lo, hi
            okb = True
            for ax, half in ((T, ht), (V, hv), (N, None)):
                dn = float(n @ ax); po = float((o - c) @ ax)
                l_, h_ = (-half, half) if half is not None else (nlo, nhi)
                if abs(dn) < 1e-12:
                    if not (l_ <= po <= h_):
                        okb = False
                        break
                    continue
                s1, s2 = (l_ - po) / dn, (h_ - po) / dn
                lo_s, hi_s = max(lo_s, min(s1, s2)), min(hi_s, max(s1, s2))
            if okb and lo_s <= hi_s:
                out[i] = hi_s if np.isnan(out[i]) else max(out[i], hi_s)
    return out


def depth_profile(B, q, n, v, model):
    s = surface(B, q, n, v, AOFF, model)
    nl = len(LIP)
    left, cen, right = s[:nl], s[nl:nl + len(CEN)], s[nl + len(CEN):]
    al, ar = -LIP[::-1], LIP
    okl, okr = np.isfinite(left), np.isfinite(right)
    res = dict(lip_hits=(int(okl.sum()), int(okr.sum())), cen_hits=int(np.isfinite(cen).sum()))
    if okl.sum() < LIP_MIN or okr.sum() < LIP_MIN or not np.isfinite(cen).all():
        res["ok"] = None
        return res
    A = np.concatenate([al[okl], ar[okr]]); Y = np.concatenate([left[okl], right[okr]])
    c1, c0 = np.polyfit(A, Y, 1)
    dep = (c0 + c1 * CEN) - cen
    res.update(ok=True, dmin=float(dep.min()), dmax=float(dep.max()), d0=float(dep[len(CEN) // 2]), lip=float(c0),
               slope=float(c1), lip_rms=float(np.sqrt(np.mean((c0 + c1 * A - Y) ** 2))))
    return res


# ------------------------------------------------------------------ CAD normals
class Skin:
    def __init__(self, run, geo, part):
        ms = [trimesh.load(run / "stl" / p["stl"], process=True) for p in geo["parts"][part]]
        self.meshes = ms
        self.m = trimesh.util.concatenate(ms)

    def normal(self, q, n, t, v, r=0.40):
        pts = np.array([q + a * v + b * t for a in (-r, r) for b in (-0.15, 0.15)])
        _, dist, fi = trimesh.proximity.closest_point(self.m, pts)
        fn = self.m.face_normals[fi]
        fn = fn * np.sign(fn @ n)[:, None]
        good = dist < 0.15
        if good.sum() < 2:
            return n, False, float(np.max(dist))
        return unit(fn[good].mean(0)), True, float(np.max(dist[good]))


# ------------------------------------------------------------------ per-part evaluation (worker)
def part_frame(run, geo, lay, part, B):
    L = lay[part]
    Rm = np.array(L["rot"], float); off = np.array(L["offset"], float)
    zb = min(float((np.asarray(trimesh.load(run / "stl" / p["stl"]).vertices, float) @ Rm[2] + off[2]).min()) for p in geo["parts"][part])
    return Rm, off, zb, B.zfirst - zb


def eval_part(job):
    run, project, sj, part, samples, opts = job
    run = Path(run)
    t0 = time.time()
    geo = json.loads((run / "geometry.json").read_text())
    lay = json.loads(Path(sj).read_text())["layout"]
    R = P.load(project, lay[part]["plate"])
    B = Beads(R, part)
    Rm, off, zb, lift = part_frame(run, geo, lay, part, B)
    if opts.get("lift") is not None:
        lift_used = float(opts["lift"])
    else:
        lift_used = lift
    B.fills = [tuple(np.asarray(x, float) if isinstance(x, (list, tuple)) else float(x) for x in fb) for fb in opts.get("fills", [])]
    sk = Skin(run, geo, part)
    out = []
    for s in samples:
        p, n, t = s["pw"], s["nw"], s["tw"]
        v0 = unit(np.cross(n, t))
        ns, okn, dn = sk.normal(p, n, t, v0)
        tt = unit(t - ns * float(t @ ns)); vv = unit(np.cross(ns, tt))
        q = Rm @ p + off + np.array([0, 0, lift_used])
        nq, tq, vq = Rm @ ns, Rm @ tt, Rm @ vv
        r = dict(key=s["key"], q=q.tolist(), nq=nq.tolist(), tq=tq.tolist(), vq=vq.tolist(), nz=float(nq[2]),
                 ang=float(np.degrees(np.arccos(np.clip(ns @ n, -1, 1)))), cad_normal=okn, ns=ns.tolist(), vs=vv.tolist(), ts=tt.tolist())
        for model in ("prism", "rounded"):
            r[model] = depth_profile(B, q, nq, vq, model)
        out.append(r)
    info = dict(part=part, plate=lay[part]["plate"], first_course_bottom=B.zfirst, cad_bottom=zb, lift=lift, lift_used=lift_used,
                beads=B.n, mid=B.mid.tolist(), seconds=round(time.time() - t0, 1))
    return info, out


def verdict(r):
    a, b = r["prism"], r["rounded"]
    if a.get("ok") is None or b.get("ok") is None:
        return None
    return a["dmin"] >= THR and b["dmin"] >= THR


# ------------------------------------------------------------------ driver
def build_samples(geo):
    fin = geo["c30"]["fin_trim"]
    zr, k = float(fin["z_root"]), float(fin["k"])
    pls = polylines(geo)
    samp, meta = [], {}
    for pl in pls:
        rows, length = densify(pl)
        part = part_of(pl["p"][0], pl["group"])
        meta[pl["g"]] = dict(feature=pl["feature"], group=pl["group"], part=part, closed=pl["closed"], gap=round(pl["gap"], 4),
                             length=length, n=len(rows), max_spacing=max_spacing(rows, pl["closed"], length),
                             closing_samples=sum(r["closing"] for r in rows))
        for i, r in enumerate(rows):
            pw, nw, tw = warp(r["p"], r["n"], r["t"], part, zr, k)
            r.update(key=(pl["g"], i), part=part, pw=pw, nw=nw, tw=tw)
            samp.append(r)
    return pls, samp, meta, (zr, k)


def named_samples(pls, samp, zrk):
    zr, k = zrk
    out = {}
    for name, X in NAMED.items():
        X = np.array(X, float)
        best = None
        for pl in pls:
            part = part_of(pl["p"][0], pl["group"])
            p = pl["p"]; m = len(p)
            edges = [(i, i + 1) for i in range(m - 1)] + ([(m - 1, 0)] if pl["closed"] else [])
            for i, j in edges:
                a = warp(p[i], pl["n"][i], np.array([1.0, 0, 0]), part, zr, k)[0]
                b = warp(p[j], pl["n"][j], np.array([1.0, 0, 0]), part, zr, k)[0]
                e = b - a; L2 = float(e @ e)
                u = float(np.clip((X - a) @ e / max(L2, 1e-12), 0, 1))
                c = a + u * e
                dd = float(np.linalg.norm(X - c))
                if best is None or dd < best[0]:
                    best = (dd, pl, i, j, u, part)
        dd, pl, i, j, u, part = best
        p = pl["p"][i] * (1 - u) + pl["p"][j] * u
        n = unit(pl["n"][i] * (1 - u) + pl["n"][j] * u)
        t = unit(pl["p"][j] - pl["p"][i]); t = unit(t - n * (t @ n))
        pw, nw, tw = warp(p, n, t, part, zr, k)
        out[name] = dict(key=("named", name), g=pl["g"], feature=pl["feature"], group=pl["group"], part=part, p=p, n=n, t=t,
                         d=float(pl["d"][i]), pw=pw, nw=nw, tw=tw, site=X.tolist(), dist=dd, edge=i, u=u)
    for name, (feat, vi) in NAMED_VERTEX.items():
        r = next(s for s in samp if s["feature"] == feat and s["vertex"] == vi)
        out[name] = dict(r, key=("named", name), site=r["pw"].tolist(), dist=0.0)
    return out


def run_parts(run, project, sj, jobs_samples, opts=None, procs=4):
    """jobs_samples: {part: [samples]} -> ({part: info}, {key: result})."""
    import multiprocessing as mp
    jobs = []
    for part, ss in jobs_samples.items():
        if not ss:
            continue
        lite = [dict(key=s["key"], pw=np.asarray(s["pw"]), nw=np.asarray(s["nw"]), tw=np.asarray(s["tw"])) for s in ss]
        # split big parts into chunks (each chunk reloads its plate; P2 load dominates)
        nchunk = 1 if len(lite) < 800 else 2
        for c in range(nchunk):
            jobs.append((str(run), str(project), str(sj), part, lite[c::nchunk], dict(opts or {})))
    ctx = mp.get_context("fork")
    with ctx.Pool(min(procs, len(jobs))) as pool:
        res = pool.map(eval_part, jobs)
    info, out = {}, {}
    for inf, rows in res:
        info[inf["part"]] = inf
        for r in rows:
            out[tuple(r["key"])] = r
    return info, out


def intervals(meta, samp, res):
    """continuous non-passing extents per groove (status 'fail' or 'unclassified'), closed loops wrap."""
    by = {}
    for s in samp:
        by.setdefault(s["g"], []).append(s)
    ivs = []
    for g, ss in by.items():
        ss = sorted(ss, key=lambda s: s["s"])
        st = []
        for s in ss:
            v = verdict(res[s["key"]])
            st.append("unclassified" if v is None else ("pass" if v else "fail"))
        n = len(ss)
        runs = []
        i = 0
        while i < n:
            if st[i] == "pass":
                i += 1
                continue
            j = i
            while j + 1 < n and st[j + 1] == st[i]:
                j += 1
            runs.append([i, j, st[i]])
            i = j + 1
        if meta[g]["closed"] and len(runs) > 1 and runs[0][0] == 0 and runs[-1][1] == n - 1 and runs[0][2] == runs[-1][2]:
            runs[0] = [runs[-1][0], runs[0][1] + n, runs[0][2]]
            runs.pop()
        for a, b, kind in runs:
            idx = [x % n for x in range(a, b + 1)]
            L = meta[g]["length"]
            s0, s1 = ss[idx[0]]["s"], ss[idx[-1]]["s"]
            prev = ss[(a - 1) % n]["s"] if (a > 0 or meta[g]["closed"]) else s0
            nxt = ss[(b + 1) % n]["s"] if (b + 1 < n or meta[g]["closed"]) else s1
            ext = (s1 - s0) % L if meta[g]["closed"] else s1 - s0
            rr = [res[ss[x]["key"]] for x in idx]
            mins = {m: [r[m]["dmin"] for r in rr if r[m].get("ok")] for m in ("prism", "rounded")}
            ivs.append(dict(feature=meta[g]["feature"], g=g, part=meta[g]["part"], kind=kind, n=len(idx), s_start=round(s0, 4),
                            s_end=round(s1, 4), extent=round(ext, 4), bracket=[round(prev, 4), round(nxt, 4)],
                            start=np.round(ss[idx[0]]["pw"], 3).tolist(), end=np.round(ss[idx[-1]]["pw"], 3).tolist(),
                            min_prism=min(mins["prism"]) if mins["prism"] else None,
                            min_rounded=min(mins["rounded"]) if mins["rounded"] else None,
                            max_abs_nz=max(abs(r["nz"]) for r in rr)))
    return ivs


def phi_of(z, mids):
    below = [m for m in mids if m <= z + 1e-9]
    return (z - max(below)) if below else None, (max(below) if below else None)


def _old_stations(L):
    k = max(1, int(L / STEP))
    return [j / k * L for j in range(k)]


def _sres(r):
    f = lambda d: {k: (v if not isinstance(v, float) else v) for k, v in d.items()}
    return dict(prism=f(r["prism"]), rounded=f(r["rounded"]), nz=r["nz"], ang=r["ang"], q=r["q"])


def _fill_box(c, T, V, N, ht, hv, nlo, nhi):
    return [list(map(float, c)), list(map(float, T)), list(map(float, V)), list(map(float, N)), float(ht), float(hv), float(nlo), float(nhi)]


def _status(r):
    v = verdict(r)
    return "unclassified" if v is None else ("pass" if v else "fail")


def _window(samp, g, s0, s1):
    return [x for x in samp if x["g"] == g and s0 - 1e-9 <= x["s"] <= s1 + 1e-9]


def _run_extent(ws, res):
    st = [(x["s"], _status(res[x["key"]])) for x in sorted(ws, key=lambda x: x["s"])]
    bad = [s for s, k in st if k != "pass"]
    if not bad:
        return dict(n_fail=0)
    s0, s1 = min(bad), max(bad)
    before = [s for s, k in st if k == "pass" and s < s0]; after = [s for s, k in st if k == "pass" and s > s1]
    return dict(n_fail=len(bad), first_fail=round(s0, 4), last_fail=round(s1, 4), bracket=[round(max(before), 4) if before else None,
                round(min(after), 4) if after else None])


def g9a_ff0(run, project, sj, OUT, gate, control, procs=4):
    run = Path(run)
    geo = json.loads((run / "geometry.json").read_text())
    pls, samp, meta, zrk = build_samples(geo)
    named = named_samples(pls, samp, zrk)
    jobs = {}
    for s in list(samp) + list(named.values()):
        jobs.setdefault(s["part"], []).append(s)
    t0 = time.time()
    info, res = run_parts(run, project, sj, jobs, procs=procs)
    print(f"G9a-FF0 evaluated {len(samp)} samples + {len(named)} named sites in {time.time() - t0:.0f} s", flush=True)
    lifts = {p: dict(plate=i["plate"], first_course_bottom=round(i["first_course_bottom"], 4), cad_bottom=round(i["cad_bottom"], 4),
                     lift=round(i["lift"], 4)) for p, i in info.items()}
    # P5 (no grooves): first model course bottom, reported only
    try:
        lay = json.loads(Path(sj).read_text())["layout"]
        R5 = P.load(project, 5)
        extr = (np.hypot(R5["x1"] - R5["x0"], R5["y1"] - R5["y0"]) > 1e-5) & (R5["feat"] >= 0) & ~P.feat_mask(R5, NOT_MODEL) & (R5["obj"] > 0)
        lifts["P5 (gear, no grooves)"] = dict(plate=5, first_course_bottom=round(float((R5["ztop"] - R5["h"])[extr].min()), 4),
                                              first_h=round(float(R5["h"][extr][np.argmin((R5["ztop"] - R5["h"])[extr])]), 4),
                                              cad_bottom="layout bed 0 (split truck/leg STLs are not in the run)")
    except Exception as e:  # noqa: BLE001
        lifts["P5 (gear, no grooves)"] = dict(error=str(e))
    print("G9a-FF0 measured lifts " + json.dumps(lifts), flush=True)
    st = {s["key"]: _status(res[s["key"]]) for s in samp}
    n_un = sum(v == "unclassified" for v in st.values()); n_f = sum(v == "fail" for v in st.values())
    closed_ok = all(m["closing_samples"] > 0 for m in meta.values() if m["closed"])
    sp_ok = max(m["max_spacing"] for m in meta.values()) <= STEP + 1e-9
    # alternative readings, information only
    alt0 = sum(1 for s in samp if res[s["key"]]["prism"].get("ok") and res[s["key"]]["rounded"].get("ok")
               and min(res[s["key"]]["prism"]["d0"], res[s["key"]]["rounded"]["d0"]) < THR)
    altmax = sum(1 for s in samp if res[s["key"]]["prism"].get("ok") and res[s["key"]]["rounded"].get("ok")
                 and min(res[s["key"]]["prism"]["dmax"], res[s["key"]]["rounded"]["dmax"]) < THR)
    byf = {}
    for s in samp:
        r = res[s["key"]]
        b = byf.setdefault(s["feature"], dict(n=0, fail=0, unclassified=0, min_prism=9.0, min_rounded=9.0, fail_prism=0, fail_rounded=0))
        b["n"] += 1
        k = st[s["key"]]
        b["fail"] += k == "fail"; b["unclassified"] += k == "unclassified"
        if r["prism"].get("ok"):
            b["min_prism"] = min(b["min_prism"], r["prism"]["dmin"]); b["fail_prism"] += r["prism"]["dmin"] < THR
        if r["rounded"].get("ok"):
            b["min_rounded"] = min(b["min_rounded"], r["rounded"]["dmin"]); b["fail_rounded"] += r["rounded"]["dmin"] < THR
    ivs = intervals(meta, samp, res)
    # phi for failing top-facing wing samples (P3 print frame)
    mids = {p: info[p]["mid"] for p in info}
    phis = []
    for s in samp:
        r = res[s["key"]]
        if st[s["key"]] == "fail" and s["part"].startswith("Wing") and abs(r["nz"]) >= 0.90:
            lipz = float(r["q"][2])
            ph, mz = phi_of(lipz, mids[s["part"]])
            phis.append(dict(part=s["part"], feature=s["feature"], g=s["g"], s=round(s["s"], 4), installed=np.round(s["pw"], 3).tolist(),
                             nz=round(r["nz"], 4), lip_z=lipz, midplane=mz, phi=ph, cad_depth=s["d"],
                             dmin_prism=r["prism"]["dmin"], dmin_rounded=r["rounded"]["dmin"]))
    for iv in ivs:
        if iv["part"].startswith("Wing") and iv["kind"] == "fail":
            ph = [x["phi"] for x in phis if x["g"] == iv["g"] and iv["s_start"] - 1e-6 <= x["s"] <= iv["s_end"] + 1e-6] if iv["s_start"] <= iv["s_end"] else \
                 [x["phi"] for x in phis if x["g"] == iv["g"] and (x["s"] >= iv["s_start"] - 1e-6 or x["s"] <= iv["s_end"] + 1e-6)]
            iv["phi_range"] = [round(min(ph), 4), round(max(ph), 4)] if ph else None
    nam = {}
    for name, ns in named.items():
        r = res[ns["key"]]
        row = dict(feature=ns["feature"], part=ns["part"], site=ns["site"], dist_to_centreline=round(ns["dist"], 4), status=_status(r),
                   nz=round(r["nz"], 4), normal_vs_log_deg=round(r["ang"], 2),
                   prism=dict((k, r["prism"].get(k)) for k in ("dmin", "d0", "dmax", "lip_rms")),
                   rounded=dict((k, r["rounded"].get(k)) for k in ("dmin", "d0", "dmax", "lip_rms")))
        if ns["part"].startswith("Wing"):
            row["lip_z_P3"] = float(r["q"][2]); row["phi"], row["midplane"] = phi_of(float(r["q"][2]), mids[ns["part"]])
        nam[name] = row
        print(f"G9a-FF0 site {name:18s} {ns['feature']:20s} {row['status']:12s} prism min/c/max "
              f"{row['prism']['dmin']:.4f}/{row['prism']['d0']:.4f}/{row['prism']['dmax']:.4f}  rounded "
              f"{row['rounded']['dmin']:.4f}/{row['rounded']['d0']:.4f}/{row['rounded']['dmax']:.4f}  nz {row['nz']:+.3f}"
              + (f"  lip z {row['lip_z_P3']:.4f} phi {row['phi']:.4f}" if 'phi' in row else ""), flush=True)
    OUT["g9a"] = dict(definition=__doc__, n=len(samp), unclassified=n_un, fails=n_f, lifts=lifts, fin_warp=dict(z_root=zrk[0], k=zrk[1]),
                      max_spacing=max(m["max_spacing"] for m in meta.values()), closed_loops=sum(m["closed"] for m in meta.values()),
                      closing_samples=sum(m["closing_samples"] for m in meta.values()),
                      normal_vs_log_deg=dict(median=float(np.median([res[s["key"]]["ang"] for s in samp])),
                                             max=float(max(res[s["key"]]["ang"] for s in samp)),
                                             cad_normal_fallbacks=sum(not res[s["key"]]["cad_normal"] for s in samp)),
                      info_alt_readings=dict(fail_at_centre_a0=alt0, fail_band_max=altmax),
                      by_feature=byf, intervals=ivs, phi_top_facing_wing=phis, named=nam,
                      samples=[dict(g=s["g"], feature=s["feature"], part=s["part"], s=round(s["s"], 4), installed=np.round(s["pw"], 3).tolist(),
                                    status=st[s["key"]], prism=res[s["key"]]["prism"].get("dmin"), rounded=res[s["key"]]["rounded"].get("dmin"),
                                    d0=[res[s["key"]]["prism"].get("d0"), res[s["key"]]["rounded"].get("d0")], nz=round(res[s["key"]]["nz"], 4))
                               for s in samp])
    for f, b in byf.items():
        print(f"G9a-FF0 feature {f:26s} n {b['n']:5d} fail {b['fail']:4d} (prism {b['fail_prism']}, rounded {b['fail_rounded']}) "
              f"unclassified {b['unclassified']} min prism {b['min_prism']:.4f} rounded {b['min_rounded']:.4f}", flush=True)
    for iv in ivs:
        print(f"G9a-FF0 interval {iv['feature']:24s} g{iv['g']:<2d} {iv['kind']:12s} n {iv['n']:3d} s {iv['s_start']:.3f}->{iv['s_end']:.3f} "
              f"extent {iv['extent']:.3f} bracket {iv['bracket']} {iv['start']}->{iv['end']} min P/R {iv['min_prism']}/{iv['min_rounded']}"
              + (f" phi {iv.get('phi_range')}" if iv.get('phi_range') is not None else ""), flush=True)
    ok = n_un == 0 and n_f == 0 and closed_ok and sp_ok
    gate("G9a deposited groove depth (FF0: measured lift, FD1 warp, 3-D normal x E-bead volume, centre band +-0.05 min >= 0.300 in "
         "prism AND rounded, ceil(L/0.25) incl. closing edges, 0 unclassified)", ok,
         f"{len(samp)} samples, {n_f} fail, {n_un} unclassified (allowance 0), {len(ivs)} non-passing intervals; max spacing "
         f"{max(m['max_spacing'] for m in meta.values()):.4f}; closing edges sampled {closed_ok}; info: a=0 reading {alt0} fail, band-max reading {altmax} fail")

    # ---------------------------------------------------------------- controls
    def old_stations_g(g):
        p = next(x for x in pls if x["g"] == g)["p"]
        out, arc = [], 0.0
        for i in range(len(p) - 1):
            L = float(np.linalg.norm(p[i + 1] - p[i]))
            k = max(1, int(L / STEP))
            out += [arc + j / k * L for j in range(k)]
            arc += L
        return out + [arc]

    def passing_window(pred, length=1.0, margin=0.75, wpred=lambda ws: True):
        """a 1.0 mm interval starting midway between two consecutive OLD (int(L/0.25)) stations, inside a run of passing samples with
        >= margin of passing samples on both sides."""
        for g in sorted(meta):
            if not pred(meta[g]):
                continue
            ss = sorted((x for x in samp if x["g"] == g), key=lambda x: x["s"])
            old = old_stations_g(g)
            i = 0
            while i < len(ss):
                if st[ss[i]["key"]] != "pass":
                    i += 1
                    continue
                j = i
                while j + 1 < len(ss) and st[ss[j + 1]["key"]] == "pass":
                    j += 1
                r0, r1 = ss[i]["s"], ss[j]["s"]
                for o1, o2 in zip(old, old[1:]):
                    sa = (o1 + o2) / 2
                    if sa - margin >= r0 and sa + length + margin <= r1:
                        ws = [x for x in ss if sa - margin <= x["s"] <= sa + length + margin]
                        inner = [x for x in ws if sa <= x["s"] <= sa + length]
                        tq = [np.array(res[x["key"]]["tq"]) for x in inner]
                        straight = min(float(a_ @ tq[0]) for a_ in tq) > 0.995
                        if straight and wpred(ws):
                            return dict(g=g, feature=meta[g]["feature"], part=meta[g]["part"], sa=sa, old=(o1, o2), ws=ws,
                                        run=(r0, r1))
                i = j + 1
        return None

    def fill_at(W, nlo, nhi_fn):
        mid_s = W["sa"] + 0.5
        cen = min(W["ws"], key=lambda x: abs(x["s"] - mid_s))
        rc = res[cen["key"]]
        T = np.array(rc["tq"]); N = np.array(rc["nq"]); V = np.array(rc["vq"])
        c = np.array(rc["q"]) + T * (mid_s - cen["s"])
        return _fill_box(c, T, V, N, 0.5, 0.25, nlo, nhi_fn(rc)), rc

    # C1 deposit-filled 1.0 mm interval between old stations on a known-passing segment (body door outline preferred)
    W = passing_window(lambda m: m["feature"] == "Door outline") or passing_window(lambda m: m["part"].startswith("Fuselage")) or \
        passing_window(lambda m: True)
    fill, rc = fill_at(W, -1.0, lambda r: 0.0)
    _, rr = run_parts(run, project, sj, {W["part"]: W["ws"]}, opts=dict(fills=[fill]), procs=2)
    ext = _run_extent(W["ws"], rr)
    rows = [(round(x["s"], 3), _status(rr[x["key"]]), round(rr[x["key"]]["prism"].get("dmin", float("nan")), 3)) for x in W["ws"]]
    OUT.setdefault("g9a_controls", {})["fill_1mm"] = dict(feature=W["feature"], g=W["g"], old_stations=W["old"], fill=[W["sa"], W["sa"] + 1.0],
                                                         passing_run=W["run"], extent=ext, rows=rows)
    control("G9a deposit-filled 1.0 mm interval on a passing segment, between old stations", ext["n_fail"] > 0,
            f"{W['feature']} g{W['g']} {W['part']}: old stations {W['old'][0]:.3f}/{W['old'][1]:.3f}, fill s {W['sa']:.3f}->{W['sa'] + 1.0:.3f} "
            f"(passing run {W['run'][0]:.3f}->{W['run'][1]:.3f}); detected fail {ext.get('first_fail')}->{ext.get('last_fail')} (n {ext['n_fail']}), "
            f"boundary bracket {ext.get('bracket')}")
    # C2 one-course 0.20 interval on a passing top-facing wing segment (floor = deposited lip - 0.20)
    top = lambda ws: all(abs(res[x["key"]]["nz"]) >= 0.90 for x in ws)
    W2 = passing_window(lambda m: m["part"] == "Wing_L" and m["feature"] == "Fixed LE line", wpred=top) or \
        passing_window(lambda m: m["part"].startswith("Wing"), wpred=top)
    fill2, r2 = fill_at(W2, -1.0, lambda r: r["prism"]["lip"] - 0.20)
    _, rr2 = run_parts(run, project, sj, {W2["part"]: W2["ws"]}, opts=dict(fills=[fill2]), procs=2)
    ext2 = _run_extent(W2["ws"], rr2)
    dd2 = [min(rr2[x["key"]]["prism"]["dmin"], rr2[x["key"]]["rounded"]["dmin"]) for x in W2["ws"] if W2["sa"] <= x["s"] <= W2["sa"] + 1.0]
    OUT["g9a_controls"]["one_course_0.20"] = dict(feature=W2["feature"], g=W2["g"], fill=[W2["sa"], W2["sa"] + 1.0], extent=ext2, depths=dd2,
                                                  nz=r2["nz"])
    control("G9a 0.20 one-course interval (wing top-facing, floor = deposited lip - 0.20)", ext2["n_fail"] > 0,
            f"{W2['feature']} {W2['part']} g{W2['g']} nz {r2['nz']:.3f}; base depth {min(r2['prism']['dmin'], r2['rounded']['dmin']):.4f}; "
            f"in-interval depth {min(dd2):.4f}-{max(dd2):.4f}; fail {ext2.get('first_fail')}->{ext2.get('last_fail')} bracket {ext2.get('bracket')}")
    pl2 = next(x for x in pls if x["g"] == W2["g"]); sa2 = W2["sa"]
    # C3 known-good body interval evaluated at lift 0.000 instead of the measured lift (reproduces the run4 false fail)
    W3 = passing_window(lambda m: m["part"] == "Fuselage_Fore" and m["feature"] == "Door outline", length=2.0) or \
        passing_window(lambda m: m["part"].startswith("Fuselage"), length=2.0)
    _, rr3 = run_parts(run, project, sj, {W3["part"]: W3["ws"]}, opts=dict(lift=0.0), procs=2)
    nf3 = sum(_status(rr3[x["key"]]) != "pass" for x in W3["ws"])
    d3 = [min(rr3[x["key"]]["prism"].get("dmin", 9), rr3[x["key"]]["rounded"].get("dmin", 9)) for x in W3["ws"]]
    OUT["g9a_controls"]["lift0"] = dict(feature=W3["feature"], g=W3["g"], part=W3["part"], s=[W3["ws"][0]["s"], W3["ws"][-1]["s"]],
                                        n=len(W3["ws"]), fail_lift0=nf3, measured_lift=lifts[W3["part"]]["lift"], depth_lift0=d3)
    control(f"G9a known-good body interval at lift 0.000 (measured {lifts[W3['part']]['lift']:.3f})", nf3 > 0,
            f"{W3['feature']} g{W3['g']} {W3['part']} s {W3['ws'][0]['s']:.3f}->{W3['ws'][-1]['s']:.3f}: {len(W3['ws'])} samples all PASS at the "
            f"measured lift; at 0.000 {nf3} fail/unclassified, depth {min(d3):.4f}..{max(d3):.4f} (run4 stock gate at the fore door: -0.15)")
    # C4 CAD 0.20-deep groove (CAD-mode estimator on a boolean-filled Wing STL)
    try:
        c4 = cad_020_control(run, geo, samp, pl2, sa2)
        OUT["g9a_controls"]["cad_0.20"] = c4
        control("G9a CAD 0.20-deep groove (CAD-mode normal estimator, Wing STL floor raised by boolean)",
                c4["min_mod"] < THR and c4["min_base"] >= THR,
                f"{c4['feature']} s {c4['fill'][0]:.3f}->{c4['fill'][1]:.3f}: CAD depth base {c4['min_base']:.4f} -> filled {c4['min_mod']:.4f}")
    except Exception as e:  # noqa: BLE001
        control("G9a CAD 0.20-deep groove", False, f"ERROR {e!r}")
    return OUT["g9a"]


# ------------------------------------------------------------------ CAD-mode estimator + boolean helpers
def _mf():
    import manifold3d as mf
    return mf


def to_manifold(tm):
    mf = _mf()
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def from_manifold(M):
    m = M.to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)


def obox(c, T, V, N, lt, lv, nlo, nhi):
    """manifold oriented box: along T [-lt/2, lt/2], V [-lv/2, lv/2], N [nlo, nhi] about c."""
    mf = _mf()
    b = mf.Manifold.cube([lt, lv, nhi - nlo], True)
    M = np.column_stack([T, V, N, np.asarray(c) + np.asarray(N) * (nlo + nhi) / 2])
    return b.transform(M.astype(float).tolist())


def cad_surface(mesh, q, n, v, aoff=AOFF, up=1.5):
    org = q[None, :] + aoff[:, None] * v[None, :] + n[None, :] * up
    loc, ir, _ = mesh.ray.intersects_location(org, np.repeat(-n[None, :], len(aoff), 0), multiple_hits=True)
    s = np.full(len(aoff), np.nan)
    for L_, i_ in zip(loc, ir):
        s[i_] = np.fmax(s[i_], up - float(np.dot(L_ - org[i_], -n)))
    return s


def cad_depth(mesh, q, n, v):
    s = cad_surface(mesh, q, n, v)
    nl = len(LIP)
    left, cen, right = s[:nl], s[nl:nl + len(CEN)], s[nl + len(CEN):]
    A = np.concatenate([-LIP[::-1], LIP]); Y = np.concatenate([left, right]); ok = np.isfinite(Y)
    if ok.sum() < 2 * LIP_MIN or not np.isfinite(cen).all():
        return None
    c1, c0 = np.polyfit(A[ok], Y[ok], 1)
    return float(((c0 + c1 * CEN) - cen).min())


def cad_020_control(run, geo, samp, pl, sa):
    part = part_of(pl["p"][0], pl["group"])
    ms = [trimesh.load(run / "stl" / p["stl"], process=True) for p in geo["parts"][part]]
    base = trimesh.util.concatenate(ms)
    sk = Skin(run, geo, part)
    ws = _window(samp, pl["g"], sa, sa + 1.0)
    mid = min(ws, key=lambda x: abs(x["s"] - (sa + 0.5)))
    n0 = mid["nw"]; t0 = mid["tw"]
    ns, _, _ = sk.normal(mid["pw"], n0, t0, unit(np.cross(n0, t0)))
    tt = unit(t0 - ns * (t0 @ ns)); vv = unit(np.cross(ns, tt))
    c = mid["pw"] + tt * ((sa + 0.5) - mid["s"])
    M = to_manifold(base) if len(ms) == 1 else to_manifold(ms[0])
    for m in ms[1:]:
        M = M + to_manifold(m)
    mod = from_manifold(M + obox(c, tt, vv, ns, 1.0, 0.52, -0.60, -0.20))
    bm = from_manifold(M)
    db, dm = [], []
    for x in ws:
        n_, t_ = x["nw"], x["tw"]
        nn, _, _ = sk.normal(x["pw"], n_, t_, unit(np.cross(n_, t_)))
        t2 = unit(t_ - nn * (t_ @ nn)); v2 = unit(np.cross(nn, t2))
        db.append(cad_depth(bm, x["pw"], nn, v2)); dm.append(cad_depth(mod, x["pw"], nn, v2))
    db = [d for d in db if d is not None]; dm = [d for d in dm if d is not None]
    return dict(feature=pl["feature"], part=part, g=pl["g"], fill=[sa, sa + 1.0], n=len(ws), min_base=min(db), min_mod=min(dm),
                base=db, mod=dm)


# ------------------------------------------------------------------ G9b cargo corner (FF1c)
CORNER = np.array([234.27, -16.05, 26.46])


def corner_profiles(mesh, stations, span=0.8, da=0.002):
    ts = np.round(np.arange(-span, span + da / 2, da), 6)
    out = []
    for x in stations:
        n, tg = x["n"], x["t"]
        v = unit(np.cross(n, tg))
        org = x["pw"][None, :] + ts[:, None] * v[None, :] + n * 2.0
        loc, ir, _ = mesh.ray.intersects_location(org, np.repeat(-n[None, :], len(ts), 0), multiple_hits=True)
        h = np.full(len(ts), np.nan)
        for L_, i_ in zip(loc, ir):
            d_ = float(np.dot(L_ - org[i_], -n))
            if np.isnan(h[i_]) or d_ < h[i_]:
                h[i_] = d_
        surf = 2.0 - h
        if np.isnan(surf[0]) or np.isnan(surf[-1]) or np.isnan(surf[len(ts) // 2]):
            out.append(dict(s=x["s"], width=None))
            continue
        line = surf[0] + (surf[-1] - surf[0]) * (ts - ts[0]) / (ts[-1] - ts[0])
        dep = line - surf
        c0 = len(ts) // 2
        rng = int(round(0.30 / da))
        cand = [i for i in range(c0 - rng, c0 + rng + 1) if dep[i] > 0.05]
        if not cand:
            out.append(dict(s=x["s"], width=0.0, depth=0.0, residual=None))
            continue
        i0 = min(cand, key=lambda i: abs(i - c0))
        a = i0
        while a > 0 and dep[a - 1] > 0.05:
            a -= 1
        b = i0
        while b < len(ts) - 1 and dep[b + 1] > 0.05:
            b += 1
        # sub-step width: linear interpolation of the 0.05 crossings at both ends
        def cross(i, j):
            return ts[i] + (0.05 - dep[i]) * (ts[j] - ts[i]) / (dep[j] - dep[i]) if dep[j] != dep[i] else ts[i]
        wa = cross(a - 1, a) if a > 0 else ts[a]
        wb = cross(b, b + 1) if b < len(ts) - 1 else ts[b]
        im = int(a + np.nanargmax(dep[a:b + 1]))
        o = x["pw"] + v * ts[im] + n * (surf[im] - 0.002)
        l2, _, _ = mesh.ray.intersects_location([o], [-n], multiple_hits=True)
        dd = sorted(float(np.dot(p_ - o, -n)) for p_ in l2)
        dd = [d for d in dd if d > 1e-4]
        out.append(dict(s=x["s"], width=(b - a + 1) * da, width_interp=float(wb - wa), depth=float(np.nanmax(dep[a:b + 1])),
                        residual=dd[0] + 0.002 if dd else None, floor_s=float(surf[im]), a_floor=float(ts[im]),
                        pt=np.round(x["pw"], 4).tolist()))
    return out


def g9b_corner(run, OUT, gate, control, corner=CORNER, radius=1.5, station=0.02):
    run = Path(run)
    geo = json.loads((run / "geometry.json").read_text())
    pls = polylines(geo)
    pl = next(p for p in pls if p["feature"] == "Cargo door outline")
    rows, _ = densify(pl, station)
    for r in rows:
        r["pw"] = r["p"]
    st = [r for r in rows if np.linalg.norm(r["p"] - corner) <= radius]
    part = part_of(pl["p"][0], pl["group"])
    ms = [trimesh.load(run / "stl" / p["stl"], process=True) for p in geo["parts"][part]]
    M = to_manifold(ms[0])
    for m in ms[1:]:
        M = M + to_manifold(m)
    base = from_manifold(M)

    def judge(prof):
        W = [p["width"] for p in prof if p.get("width") is not None]
        Rr = [p["residual"] for p in prof if p.get("residual") is not None]
        miss = sum(p.get("width") is None or p.get("residual") is None for p in prof)
        ok = bool(W) and max(W) <= 0.45 and min(Rr) >= 0.60 and miss == 0
        return ok, (max(W) if W else None), (min(W) if W else None), (min(Rr) if Rr else None), miss

    prof = corner_profiles(base, st)
    ok, wmax, wmin, rmin, miss = judge(prof)
    worst = max((p for p in prof if p.get("width") is not None), key=lambda p: p["width"])
    OUT["g9b_corner"] = dict(corner=corner.tolist(), radius=radius, station=station, across=0.002, n=len(prof), width_max=wmax, width_min=wmin,
                             residual_min=rmin, unmeasured=miss, worst=worst, profiles=prof)
    gate("G9b cargo corner: max groove width <= 0.45 and residual >= 0.60 within 1.5 mm of [234.27, -16.05, 26.46] (CAD, profiles "
         "0.002 across, stations 0.02)", ok, f"{len(prof)} profiles, width {wmin:.4f}-{wmax:.4f} (worst at {worst['pt']}, s {worst['s']:.3f}), "
         f"residual min {rmin:.4f}, unmeasured {miss}")
    # controls (boolean on the STL union, same code path)
    good = [p for p in prof if p.get("width") is not None and p["width"] <= 0.45]
    ref = min(good, key=lambda p: abs(np.linalg.norm(np.array(p["pt"]) - corner) - 0.9)) if good else prof[len(prof) // 2]
    x = next(r for r in st if abs(r["s"] - ref["s"]) < 1e-9)
    n, tg = x["n"], x["t"]; v = unit(np.cross(n, tg))
    cut = obox(x["p"], tg, v, n, 0.60, 0.48, -0.35, 0.60)
    prof_c = corner_profiles(from_manifold(M - cut), st)
    okc, wc, _, rc, _ = judge(prof_c)
    control("G9b cargo corner: localized 0.48 cutter (0.60 long, depth 0.35)", not okc, f"at s {x['s']:.3f} {np.round(x['p'], 3).tolist()}: width max {wc:.4f}, residual min {rc:.4f}")
    fl = ref["floor_s"]
    pocket = obox(x["p"] + v * ref["a_floor"], tg, v, n, 0.60, 0.60, fl - 0.59 - 2.0, fl - 0.59)
    prof_r = corner_profiles(from_manifold(M - pocket), st)
    okr, wr, _, rr_, _ = judge(prof_r)
    control("G9b cargo corner: residual wall thinned to 0.59", not okr, f"at s {x['s']:.3f}: width max {wr:.4f}, residual min {rr_:.4f}")
    OUT["g9b_corner"]["controls"] = dict(cutter048=dict(width_max=wc, residual_min=rc), wall059=dict(width_max=wr, residual_min=rr_))
    return ok
