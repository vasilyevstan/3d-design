"""D-C31b-KEY1W-BR: the receiver relief-ceiling bridge row G5-RELIEF-BRIDGE (P2 Fuselage_Aft, P7 PJS_aft) and its controls.

The KEY1W key has a 12.0 flat top; the receiver's top relief (y +-6.15, z KEY_Z + b - 0.2 .. b + 0.6, b = KEY_H/2 + REC_GAP) is closed
by a ~12.3 mm Bridge-role course.  G5 key unbacked <= 4.0 stays for every road of the seam zone EXCEPT the Bridge-role roads of the
course(s) that close the top relief; those roads are judged here, all clauses must hold:
  (i)   every unbacked run > 4.0 in the seam zone lies on Bridge-role roads of a relief-closing course, |y - KEY_Y| <= 6.45 and
        z >= KEY_Z + 8.5 (the closing course is found: >= 1 road; the run detector equals c30paths.unbacked_runs on those courses)
  (ii)  each unbacked run on those roads <= 12.6
  (iii) both ends of each such run land on deposited material of the course below over >= 0.4 (contiguous backed strand length
        along the extrusion chain, width-true bite c30paths.BITE)
  (iv)  the bridge course underside (road z - layer h) is >= 0.5 above the deposited male's top (KEY_Z frame)
  (v)   no Bridge-role road anywhere else in the seam zone
D-C31b-KEY1W-BR-1 adds to the governed set the relief-closing course's butt-face perimeter (mouth) runs: unbacked runs on Outer /
Inner / Overhang wall roads at x <= X_CUT + 1.5 whose unbacked samples lie within |y - KEY_Y| <= 6.45; they satisfy (i), are held to
(ii)-(iv) and leave the <= 4.0 row; cap: at most 4 such runs per plate.
Frame: rows already rotated into the aircraft / key frame by c31kitseam.to_aircraft (y - KEY_Y), z_air = ztop - zs - d[2].
"""
import math

import numpy as np
import shapely as sh

import c30geo as G
import c30paths as P

RB_HW, RB_ZMIN, RB_SPAN, RB_ANCH, RB_CLR = 6.45, 8.5, 12.6, 0.4, 0.5
RB_MOUTH_DX, RB_MOUTH_CAP = 1.5, 4           # D-C31b-KEY1W-BR-1: butt-face perimeter (mouth) runs x <= X_CUT + 1.5, at most 4 per plate
MOUTH_FEATS = ("Outer wall", "Inner wall", "Overhang wall")
RB_ALLOW = 1.5      # anchor allowance of the E footprint (run60 deposited: anchor legs to |y| 7.34 = 6.15 + 1.19, x to X + 20.82)
LAYER = 0.24
RB_TOP = G.KEY_H / 2 + G.REC_GAP + G.REC_RELIEF          # relief top above KEY_Z (9.30 at K 1.25)
SEAM_DZ = G.KEY_H / 2 + 2.6


SEAM_XW, SEAM_YW = 22.0, 10.5               # the seam window in plan: x < X_CUT + 22, |y| < 10.5


def cond_aft(ax, ay, az):
    """the c31kitseam aft (receiver) seam zone of the G5 key unbacked row."""
    return (ax < G.X_CUT + SEAM_XW) & (np.abs(ay) < SEAM_YW) & (np.abs(az - G.KEY_Z) < SEAM_DZ)


def runs_detail(R, test_mask, zsel, step=0.005, pad=1.0):
    """c30paths.unbacked_runs (same courses, chains, width-true predicate) on the courses in zsel only, plus per run: the road
    indices under its unbacked samples, the end roads and which end, and the contiguous backed strand length before / after it."""
    z = np.round(R["ztop"], 4)
    sup = P.feat_mask(R, P.SUPPORT_FEATS)
    extr = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
    courses = np.unique(z[(z > 0) & extr & ~sup])
    out = []
    first = courses[0] if len(courses) else 0
    for ci, zc in enumerate(courses):
        if float(zc) not in zsel:
            continue
        t = np.where(test_mask & extr & (z == zc))[0]
        if not len(t) or zc == first:
            continue
        h = float(np.median(R["h"][t]))
        zp = courses[ci - 1]
        xs = np.r_[R["x0"][t], R["x1"][t]]; ys = np.r_[R["y0"][t], R["y1"][t]]
        bx0, bx1, by0, by1 = xs.min() - pad, xs.max() + pad, ys.min() - pad, ys.max() + pad
        inb = (np.maximum(R["x0"], R["x1"]) >= bx0) & (np.minimum(R["x0"], R["x1"]) <= bx1) & \
              (np.maximum(R["y0"], R["y1"]) >= by0) & (np.minimum(R["y0"], R["y1"]) <= by1) & extr
        back = inb & ((z == zp) | (sup & (z < zc - 1e-4) & (z >= zc - h - P.sup_back(h) - 1e-4)))
        fp = P.capsule_union(R, back)
        wt = np.clip(np.where(np.isfinite(R["w"][t]), R["w"][t], .42), .05, 1.2)
        wlo, whi = float(wt.min()), float(wt.max())
        if not fp.is_empty:
            fp_lo = fp.buffer(wlo / 2 - P.BITE, quad_segs=6); fp_hi = fp.buffer(whi / 2 - P.BITE, quad_segs=6)
            sh.prepare(fp_lo); sh.prepare(fp_hi); sh.prepare(fp)
        chains, cur = [], [t[0]]
        for a, b in zip(t[:-1], t[1:]):
            if b == a + 1 and R["obj"][a] == R["obj"][b] and math.hypot(R["x0"][b] - R["x1"][a], R["y0"][b] - R["y1"][a]) <= 0.01:
                cur.append(b)
            elif R["obj"][a] == R["obj"][b] and math.hypot(R["x0"][b] - R["x1"][a], R["y0"][b] - R["y1"][a]) <= 0.01 \
                    and np.all(~extr[a + 1:b] | (z[a + 1:b] != zc)) and b - a < 4:
                cur.append(b)
            else:
                chains.append(cur); cur = [b]
        chains.append(cur)
        for ch in chains:
            pts, ws, rid = [], [], []
            for k_, i in enumerate(ch):
                L = math.hypot(R["x1"][i] - R["x0"][i], R["y1"][i] - R["y0"][i])
                n = max(2, int(math.ceil(L / step)) + 1)
                s = np.linspace(0, 1, n)
                p = np.column_stack([R["x0"][i] + s * (R["x1"][i] - R["x0"][i]), R["y0"][i] + s * (R["y1"][i] - R["y0"][i])])
                p = p if not pts else p[1:]
                pts.append(p); rid.append(np.full(len(p), k_))
                wi = R["w"][i]
                ws.append(np.full(len(p), min(max(wi if np.isfinite(wi) else .42, .05), 1.2)))
            Pp = np.vstack(pts); Wd = np.concatenate(ws); RID = np.concatenate(rid)
            if fp.is_empty:
                ok = np.zeros(len(Pp), bool)
            else:
                ok = sh.contains_xy(fp_lo, Pp[:, 0], Pp[:, 1])
                und = ~ok & sh.contains_xy(fp_hi, Pp[:, 0], Pp[:, 1])
                if und.any():
                    dd = sh.distance(fp, sh.points(Pp[und]))
                    ok[und] = dd <= Wd[und] / 2 - P.BITE + 1e-9
            if ok.all():
                continue
            seg = np.r_[0, np.cumsum(np.hypot(*np.diff(Pp, axis=0).T))]
            closed = len(Pp) > 2 and math.hypot(*(Pp[0] - Pp[-1])) <= 0.01
            bad = ~ok
            if closed and ok.any():
                k = int(np.argmax(ok))
                Pp = np.r_[Pp[k:], Pp[1:k + 1]]; bad = ~np.r_[ok[k:], ok[1:k + 1]]; RID = np.r_[RID[k:], RID[1:k + 1]]
                seg = np.r_[0, np.cumsum(np.hypot(*np.diff(Pp, axis=0).T))]
            N = len(Pp)
            idx = np.flatnonzero(np.diff(np.r_[0, bad.astype(int), 0]))
            st, en = idx[::2], idx[1::2]
            wrap = closed and ok.any()
            for j, (s0, s1) in enumerate(zip(st, en)):
                a0, a1 = max(s0 - 1, 0), min(s1, N - 1)
                run = seg[a1] - seg[a0]
                anchored = (s0 > 0) and (s1 < N)
                pb = en[j - 1] if j > 0 else 0
                ab = st[j + 1] if j + 1 < len(st) else N
                anc0 = float(seg[s0 - 1] - seg[pb]) if s0 > 0 else 0.0
                anc1 = float(seg[ab - 1] - seg[s1]) if s1 < N else 0.0
                if wrap and j == 0 and en[-1] < N:
                    anc0 += float(seg[-1] - seg[en[-1]])
                if wrap and j == len(st) - 1 and st[0] > 0:
                    anc1 += float(seg[st[0] - 1] - seg[0])
                kk = np.unique(np.r_[np.arange(a0, a1 + 1, 10), a1])
                roads = sorted({int(ch[int(r_)]) for r_ in RID[s0:s1]})
                i0, i1 = int(ch[int(RID[s0])]), int(ch[int(RID[s1 - 1])])
                # own-road backed overlap at each end: the run's end road from its own start (end) to the last backed sample
                own0 = float(math.hypot(Pp[s0 - 1, 0] - R["x0"][i0], Pp[s0 - 1, 1] - R["y0"][i0])) \
                    if s0 > 0 and RID[s0 - 1] == RID[s0] else 0.0
                own1 = float(math.hypot(R["x1"][i1] - Pp[s1, 0], R["y1"][i1] - Pp[s1, 1])) \
                    if s1 < N and RID[s1] == RID[s1 - 1] else 0.0
                U = Pp[s0:s1]
                out.append(dict(z=float(zc), obj=int(R["obj"][ch[0]]), run=round(float(run), 4), anchored_both=bool(anchored),
                                anc0=round(anc0, 4), anc1=round(anc1, 4), roads=roads, chain=(int(ch[0]), int(ch[-1])),
                                own0=round(own0, 4), own1=round(own1, 4),
                                ux=(round(float(U[:, 0].min()), 4), round(float(U[:, 0].max()), 4)),
                                uy=(round(float(U[:, 1].min()), 4), round(float(U[:, 1].max()), 4)),
                                end0=(i0, "start"), end1=(i1, "end"),
                                xy=[round(float(Pp[s0, 0]), 3), round(float(Pp[s0, 1]), 3)],
                                pts=np.round(Pp[kk], 3).tolist()))
    return out


def male_top(Rf, fore_mask, d, zs):
    """deposited male key top (KEY_Z frame, aircraft z): highest model road of the fore object aft of the butt face (X_CUT + 0.5 ..
    + 19.5, |y| < 7.6, |z - KEY_Z| < 10), support excluded."""
    za = Rf["ztop"] - zs - d[2]
    X = G.X_CUT
    w = fore_mask & ~P.feat_mask(Rf, P.SUPPORT_FEATS) & (np.minimum(Rf["x0"], Rf["x1"]) > X + 0.5) & \
        (np.maximum(Rf["x0"], Rf["x1"]) < X + 19.5) & (np.abs(Rf["y0"]) < 7.6) & (np.abs(Rf["y1"]) < 7.6) & (np.abs(za - G.KEY_Z) < 10)
    return float(za[w].max()), int(w.sum())


def _box_t(x0, y0, dx, dy, xmin, xmax, ymin, ymax):
    """Liang-Barsky: the parameter interval (t0, t1) of P0 + t (dx, dy), t in [0, 1], inside the open box (vectorised)."""
    t0, t1 = np.zeros_like(x0), np.ones_like(x0)
    for p, q in ((-dx, x0 - xmin), (dx, xmax - x0), (-dy, y0 - ymin), (dy, ymax - y0)):
        par = p == 0
        r = np.where(par, 0.0, q / np.where(par, 1.0, p))
        t0 = np.where(~par & (p < 0), np.maximum(t0, r), t0)
        t1 = np.where(~par & (p > 0), np.minimum(t1, r), t1)
        t1 = np.where(par & (q <= 0), -1.0, t1)
    return t0, t1


def _disk_t(x0, y0, dx, dy, cx, cy, r):
    """the parameter interval of P0 + t (dx, dy), t in [0, 1], inside the open disk (cx, cy, r) (vectorised)."""
    ex, ey = x0 - cx, y0 - cy
    a, b, c = dx * dx + dy * dy, 2 * (dx * ex + dy * ey), ex * ex + ey * ey - r * r
    disc = b * b - 4 * a * c
    sq = np.sqrt(np.maximum(disc, 0.0))
    deg = a == 0
    aa = np.where(deg, 1.0, a)
    t0 = np.where(deg, np.where(c < 0, 0.0, 1.0), np.maximum((-b - sq) / (2 * aa), 0.0))
    t1 = np.where(deg, np.where(c < 0, 1.0, -1.0), np.where(disc > 0, np.minimum((-b + sq) / (2 * aa), 1.0), -1.0))
    return t0, t1


def seam_clip(Ro):
    """D-C31b-KEY1W-COV BR.1: each road's capsule (centreline +- half-width w/2, round ends) clipped analytically against the seam
    window in plan (x < X_CUT + 22, |y| < 10.5): the centreline is clipped against the window grown by w/2 (two boxes and the two
    corner disks; the union is one interval); returns the clipped centreline length (0 where it misses) and the touch mask
    (clipped length > 0; a zero-length road touches when its point lies inside)."""
    X = G.X_CUT
    x0, y0 = Ro["x0"].astype(float), Ro["y0"].astype(float)
    dx, dy = Ro["x1"] - x0, Ro["y1"] - y0
    w = np.asarray(Ro["w"], float) if "w" in Ro else np.full(len(x0), 0.42)
    r = np.clip(np.where(np.isfinite(w), w, 0.42), 0.0, 1.2) / 2
    XW, YW, FAR = X + SEAM_XW, SEAM_YW, X - 1e4
    ivs = [_box_t(x0, y0, dx, dy, FAR, XW + r, -YW, YW), _box_t(x0, y0, dx, dy, FAR, XW, -YW - r, YW + r),
           _disk_t(x0, y0, dx, dy, XW, YW, r), _disk_t(x0, y0, dx, dy, XW, -YW, r)]
    ne = [t1 > t0 for t0, t1 in ivs]
    pt = [t1 >= t0 for t0, t1 in ivs]
    lo = np.min([np.where(n, t0, np.inf) for (t0, _), n in zip(ivs, pt)], axis=0)
    hi = np.max([np.where(n, t1, -np.inf) for (_, t1), n in zip(ivs, pt)], axis=0)
    L = np.hypot(dx, dy)
    clip = np.where(np.isfinite(lo) & (hi > lo), (hi - lo) * L, 0.0)
    touch = (clip > 0) | ((L == 0) & np.any(pt, axis=0))
    return clip, touch


def classify(Ro, test, d, zs):
    """Bridge-role roads of the seam zone.  Relief-closing course = a course whose Bridge-role roads cross the relief band
    |y| <= 6.45 with the underside in KEY_Z + 8.5 .. relief top + one layer.  E = that course's Bridge-role roads inside the relief top
    footprint grown by the anchor allowance RB_ALLOW (x X_CUT - 0.05 .. + REC_DEPTH, |y| <= REC_TOP_RELIEF_HW, both + RB_ALLOW: the
    zig-zag's own anchor legs and edge connectors); other = every other Bridge-role road touching the seam zone ((v)).
    Touching (D-C31b-KEY1W-COV BR.1): the road's course is in the zone's z band and its capsule's analytic clip against the
    window in plan is > 0 (seam_clip) - not an endpoint / midpoint sample.  The closing-course exception is decided by the governed
    footprint: a closing-course Bridge road whose whole centreline lies in it is E, any other is (v)."""
    za = Ro["ztop"] - zs - d[2]
    und = za - Ro["h"]
    br = test & P.feat_mask(Ro, ("Bridge",))
    _, touch = seam_clip(Ro)
    zone = touch & (np.abs(za - G.KEY_Z) < SEAM_DZ)
    brz = br & zone
    cross = (np.minimum(Ro["y0"], Ro["y1"]) <= RB_HW) & (np.maximum(Ro["y0"], Ro["y1"]) >= -RB_HW)
    zr = np.round(Ro["ztop"], 4)
    zclose = np.unique(zr[brz & cross & (und >= G.KEY_Z + RB_ZMIN - 1e-6) & (und <= G.KEY_Z + RB_TOP + LAYER + 1e-6)])
    X = G.X_CUT
    fx0, fx1, fy = X - 0.05 - RB_ALLOW, X + G.REC_DEPTH + RB_ALLOW, G.REC_TOP_RELIEF_HW + RB_ALLOW
    foot = (np.minimum(Ro["x0"], Ro["x1"]) >= fx0) & (np.maximum(Ro["x0"], Ro["x1"]) <= fx1) & \
        (np.abs(Ro["y0"]) <= fy) & (np.abs(Ro["y1"]) <= fy)
    E = brz & foot & np.isin(zr, zclose)
    return E, brz & ~E, zclose, za, und


def is_mouth(Ro, r, zclose):
    """a butt-face perimeter (mouth) run of a relief-closing course (D-C31b-KEY1W-BR-1)."""
    if not r["roads"] or round(r["z"], 4) not in {round(float(v), 4) for v in zclose}:
        return False
    rr = np.array(r["roads"])
    feats_ok = all(Ro["feats"][Ro["feat"][i]] in MOUTH_FEATS for i in rr)
    xr = bool(np.all(np.maximum(Ro["x0"][rr], Ro["x1"][rr]) <= G.X_CUT + RB_MOUTH_DX))
    return feats_ok and xr and r["ux"][1] <= G.X_CUT + RB_MOUTH_DX and max(abs(r["uy"][0]), abs(r["uy"][1])) <= RB_HW


def mouth_split(Ro, mask, d, zs, zclose, runs):
    """split c30paths.unbacked_runs output `runs` (same rows / mask) into (kept, mouth): the mouth runs are identified on the
    closing course(s) with runs_detail on the same mask and matched by (z, start xy, run); returns also whether every detail mouth
    run was matched exactly once."""
    det = [r for r in runs_detail(Ro, mask, {float(v) for v in zclose}) if P.run_in(r, cond_aft, d, zs) and is_mouth(Ro, r, zclose)]
    key = lambda r: (round(r["z"], 4), round(r["xy"][0], 3), round(r["xy"][1], 3), round(r["run"], 3))
    mk = {}
    for r in det:
        mk[key(r)] = mk.get(key(r), 0) + 1
    kept, mouth = [], []
    for r in runs:
        k_ = key(r)
        if mk.get(k_, 0) > 0:
            mk[k_] -= 1; mouth.append(r)
        else:
            kept.append(r)
    return kept, mouth, len(mouth) == len(det) and not any(mk.values())


def relief_bridge(Ro, nm_mask, d, zs, mtop, check=False):
    """G5-RELIEF-BRIDGE verdict on the aft (receiver) object rows Ro; returns (ok, info, E)."""
    test = nm_mask & ~P.feat_mask(Ro, ("Sparse infill",))
    E, other, zclose, za, und = classify(Ro, test, d, zs)
    zr = np.round(Ro["ztop"], 4)
    zsel = {float(v) for v in np.unique(zr[test & (np.abs(za - G.KEY_Z) < SEAM_DZ + 0.5)])}
    det_all = runs_detail(Ro, test, zsel)
    det = [r for r in det_all if P.run_in(r, cond_aft, d, zs)]
    Es = set(np.flatnonzero(E).tolist())
    longr = [r for r in det if r["run"] > 4.0]
    def on_relief(r):          # (i): the run lies on E roads, its samples within |y| <= 6.45, its course underside >= KEY_Z + 8.5
        p = np.array(r["pts"], float)
        hz = float(np.median(Ro["h"][r["roads"]])) if r["roads"] else LAYER
        return bool(r["roads"]) and set(r["roads"]) <= Es and bool(np.all(np.abs(p[:, 1]) <= RB_HW)) and \
            (r["z"] - zs - d[2] - hz >= G.KEY_Z + RB_ZMIN - 1e-6)
    mouth = [r for r in det if is_mouth(Ro, r, zclose)]
    unc = [r for r in longr if not on_relief(r) and not is_mouth(Ro, r, zclose)]
    onE = [r for r in det if set(r["roads"]) & Es]
    gov = onE + mouth
    c1 = bool(E.any()) and not unc
    c2 = all(r["run"] <= RB_SPAN for r in gov)
    c3 = all(r["anchored_both"] and min(r["anc0"], r["anc1"]) >= RB_ANCH for r in gov)
    GR = E.copy()
    for r in mouth:
        GR[r["roads"]] = True
    und_min = float(und[GR].min()) if E.any() else float("nan")
    clr = und_min - mtop if E.any() else float("nan")
    c4 = bool(E.any()) and clr >= RB_CLR - 1e-9
    c5 = not other.any()
    ccap = len(mouth) <= RB_MOUTH_CAP
    info = dict(n_E=int(E.sum()), closing_courses_air=[round(float(v - zs - d[2] - G.KEY_Z), 4) for v in zclose],
                underside_air=round(und_min - G.KEY_Z, 4) if E.any() else None, male_top_air=round(mtop - G.KEY_Z, 4),
                clearance=round(clr, 4) if E.any() else None, n_runs_on_E=len(onE),
                max_span=round(max([r["run"] for r in onE], default=0.0), 4),
                min_anchor=round(min([min(r["anc0"], r["anc1"]) for r in onE], default=0.0), 4),
                min_own=round(min([min(r["own0"], r["own1"]) for r in onE], default=0.0), 4),
                n_mouth=len(mouth), mouth=[dict(run=r["run"], anc=[r["anc0"], r["anc1"]], x=round(r["ux"][1] - G.X_CUT, 3),
                                                 feats=sorted({Ro["feats"][Ro["feat"][i]] for i in r["roads"]})) for r in mouth[:6]],
                mouth_max_span=round(max([r["run"] for r in mouth], default=0.0), 4),
                mouth_min_anchor=round(min([min(r["anc0"], r["anc1"]) for r in mouth], default=0.0), 4),
                n_long=len(longr), n_long_not_E=len(unc),
                long_not_E=[dict(z=round(r["z"] - zs - d[2] - G.KEY_Z, 4), run=r["run"], at=[round(r["xy"][0] - G.X_CUT, 3), r["xy"][1]],
                                 feats=sorted({Ro["feats"][Ro["feat"][i]] for i in r["roads"]})) for r in unc[:4]],
                n_other_bridge=int(other.sum()),
                other_bridge=[dict(z=round(float(za[i] - G.KEY_Z), 4), x0=round(float(Ro["x0"][i] - G.X_CUT), 3), y0=round(float(Ro["y0"][i]), 3),
                                   L=round(float(np.hypot(Ro["x1"][i] - Ro["x0"][i], Ro["y1"][i] - Ro["y0"][i])), 3),
                                   in_window=round(float(seam_clip({k_: Ro[k_][i:i + 1] for k_ in ("x0", "y0", "x1", "y1", "w")})[0][0]), 4))
                              for i in np.flatnonzero(other)[:4]],
                clauses={"i": c1, "ii": c2, "iii": c3, "iv": c4, "v": c5, "cap": ccap})
    if check:     # the detail detector equals the gate's own c30paths.unbacked_runs on the same courses
        ref = P.unbacked_runs(Ro, test & np.isin(zr, sorted(zsel)))
        a = sorted((round(r["z"], 4), round(r["run"], 3), r["anchored_both"]) for r in ref)
        b = sorted((round(r["z"], 4), round(r["run"], 3), r["anchored_both"]) for r in det_all)
        info["detector_equal"] = a == b
        info["detector_runs"] = len(a)
        info["clauses"]["i"] = info["clauses"]["i"] and a == b
    ok = all(info["clauses"].values())
    return ok, info, E


def msg(v):
    c = v["clauses"]
    return (f"(i) {'ok' if c['i'] else 'FAIL'} closing course z-KZ {v['closing_courses_air']} Bridge roads {v['n_E']}, runs > 4.0 "
            f"{v['n_long']} of which off the relief bridge {v['n_long_not_E']} {v['long_not_E']}"
            + (f", detector = unbacked_runs {v.get('detector_equal')} ({v.get('detector_runs')} runs)" if "detector_equal" in v else "")
            + f"; mouth runs {v['n_mouth']} {v['mouth']}"
            + f"; (ii) {'ok' if c['ii'] else 'FAIL'} max span bridge {v['max_span']} mouth {v['mouth_max_span']} <= {RB_SPAN} "
            f"({v['n_runs_on_E']} bridge runs); "
            f"(iii) {'ok' if c['iii'] else 'FAIL'} min anchor bridge {v['min_anchor']} (own-road {v['min_own']}) mouth "
            f"{v['mouth_min_anchor']} >= {RB_ANCH}; "
            f"(iv) {'ok' if c['iv'] else 'FAIL'} underside z-KZ {v['underside_air']} - male top {v['male_top_air']} = "
            f"{v['clearance']} >= {RB_CLR}; (v) {'ok' if c['v'] else 'FAIL'} other Bridge roads in the seam zone "
            f"{v['n_other_bridge']} {v['other_bridge']}; cap {'ok' if c['cap'] else 'FAIL'} mouth runs {v['n_mouth']} <= {RB_MOUTH_CAP}")


def failed_clause(v, cl):
    return not v["clauses"][cl]


def _copy(R):
    return {a: (b.copy() if isinstance(b, np.ndarray) else (list(b) if isinstance(b, list) else b)) for a, b in R.items()}


def inject(R, obj_id, feat_label, zbed, h, x0, y0, x1, y1, w=0.42):
    R = _copy(R)
    if feat_label not in R["feats"]:
        R["feats"].append(feat_label)
    f = R["feats"].index(feat_label)
    n = len(R["x0"])
    add = dict(obj=obj_id, feat=f, tool=0, ztop=zbed, h=h, x0=x0, y0=y0, x1=x1, y1=y1, E=0.02 * math.hypot(x1 - x0, y1 - y0),
               w=w, wtag=w, line=10 ** 9)
    for k_, v in list(R.items()):
        if isinstance(v, np.ndarray) and v.shape[:1] == (n,):
            R[k_] = np.r_[v, np.array([add.get(k_, 0)], dtype=v.dtype)]
    return R


def dup_rows(R, lo, hi):
    """append a copy of rows lo..hi (one extrusion chain with its in-chain travels) after the last row."""
    R = _copy(R)
    n = len(R["x0"])
    for k_, v in list(R.items()):
        if isinstance(v, np.ndarray) and v.shape[:1] == (n,):
            R[k_] = np.r_[v, v[lo:hi + 1]]
    return R


def ub_row(R, test_mask, d, zs, zband=SEAM_DZ + 0.5, zclose=()):
    """the G5 key unbacked <= 4.0 row measure (c30paths.unbacked_runs, run_in the aft seam zone) on the seam-zone courses, the
    closing course's mouth runs excluded as in c31kitseam (test_mask already excludes the relief-bridge roads)."""
    za = R["ztop"] - zs - d[2]
    runs = [r for r in P.unbacked_runs(R, test_mask & (np.abs(za - G.KEY_Z) < zband)) if P.run_in(r, cond_aft, d, zs)]
    kept, mouth, _ = mouth_split(R, test_mask, d, zs, zclose, runs) if len(zclose) else (runs, [], True)
    return P.run_verdict(kept), len(mouth)


def controls(prefix, Ro, nm_mask, d, zs, mtop, E, info, control):
    """the D-C31b-KEY1W-BR (c1-c4) and -BR-1 (c5, c6) must-FAIL controls on copies of the aft rows; `control` = proof_gates.control."""
    out = {}
    X = G.X_CUT
    obj_id = int(Ro["obj"][np.flatnonzero(nm_mask)[0]])
    # BR-c1 (iii) (D-C31b-KEY1W-BR-1): the longest relief-bridge run's end road shortened at the end with the smaller own-road
    # overlap so that its own-road overlap becomes 0.20 (shortened by overlap - 0.20)
    test = nm_mask & ~P.feat_mask(Ro, ("Sparse infill",))
    Es = set(np.flatnonzero(E).tolist())
    zr = np.round(Ro["ztop"], 4)
    zsel = {float(v) for v in np.unique(zr[E])}
    det = [r for r in runs_detail(Ro, test, zsel) if set(r["roads"]) & Es]
    if not det:
        out["BR-c1"] = control(f"{prefix} BR-c1 G5-RELIEF-BRIDGE (iii): one relief-bridge road shortened to a 0.20 own-road overlap",
                               False, "no relief-bridge run found to construct the control")
        return out
    r0 = max(det, key=lambda r: r["run"])
    (i, end), own = (r0["end0"], r0["own0"]) if r0["own0"] <= r0["own1"] else (r0["end1"], r0["own1"])
    cut = own - 0.20
    Rm = _copy(Ro)
    ux, uy = Rm["x1"][i] - Rm["x0"][i], Rm["y1"][i] - Rm["y0"][i]
    L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
    if end == "start":
        Rm["x0"][i] += cut * ux; Rm["y0"][i] += cut * uy
    else:
        Rm["x1"][i] -= cut * ux; Rm["y1"][i] -= cut * uy
    ok, v, _ = relief_bridge(Rm, nm_mask, d, zs, mtop)
    out["BR-c1"] = control(f"{prefix} BR-c1 G5-RELIEF-BRIDGE (iii): one relief-bridge road shortened {cut:.3f} at its {end} to a 0.20 "
                           f"own-road overlap (run {r0['run']}, own overlaps {r0['own0']}/{r0['own1']}, chain anchors "
                           f"{r0['anc0']}/{r0['anc1']}, road {L:.3f} long)", failed_clause(v, "iii"),
                           f"row {'PASS' if ok else 'FAIL'}; " + msg(v))
    # BR-c2 (iv): top relief 0 -> the closing course's Bridge roads lowered to underside = deposited male top + 0.10
    Rm = _copy(Ro)
    und = Rm["ztop"] - zs - d[2] - Rm["h"]
    dz = float(und[E].min() - (mtop + 0.10))
    Rm["ztop"] = np.where(E, Rm["ztop"] - dz, Rm["ztop"])
    ok, v, _ = relief_bridge(Rm, nm_mask, d, zs, mtop)
    out["BR-c2"] = control(f"{prefix} BR-c2 G5-RELIEF-BRIDGE (iv): top relief 0, bridge course lowered {dz:.3f} to the male top + 0.10",
                           failed_clause(v, "iv"), f"row {'PASS' if ok else 'FAIL'}; " + msg(v))
    # floor course: the aft object's highest course top at or below the bottom-relief floor KEY_Z - RB_TOP
    za = Ro["ztop"] - zs - d[2]
    cz = np.unique(np.round(za[nm_mask & ~P.feat_mask(Ro, P.SUPPORT_FEATS)], 4))
    zf_i = int(np.searchsorted(cz, G.KEY_Z - RB_TOP + 0.005, side="right")) - 1
    zf = float(cz[zf_i])
    # BR-c3 (v): a 5 mm Bridge road at the pocket floor
    Rm = inject(Ro, obj_id, "Bridge", zf + zs + d[2], LAYER, X + 5.0, 0.0, X + 10.0, 0.0)
    nm_m = np.r_[nm_mask, True]
    ok, v, _ = relief_bridge(Rm, nm_m, d, zs, mtop)
    out["BR-c3"] = control(f"{prefix} BR-c3 G5-RELIEF-BRIDGE (v): 5 mm Bridge road injected at the pocket floor (z-KZ {zf - G.KEY_Z:.4f}, "
                           f"X+5..+10, y 0)", failed_clause(v, "v"), f"row {'PASS' if ok else 'FAIL'}; " + msg(v))
    # BR-c4 (<= 4.0 row): a 5 mm floating non-Bridge road two courses above the floor course, over the void
    z2 = float(cz[zf_i + 2])
    Rm = inject(Ro, obj_id, "Internal solid infill", z2 + zs + d[2], LAYER, X + 5.0, 0.0, X + 10.0, 0.0)
    E2 = np.r_[E, False]
    vu, nmo = ub_row(Rm, nm_m & ~P.feat_mask(Rm, ("Sparse infill",)) & ~E2, d, zs, zclose=np.unique(zr[E]))
    out["BR-c4"] = control(f"{prefix} BR-c4 G5 key unbacked <= 4.0: 5 mm floating Internal solid infill road injected at the pocket floor "
                           f"(z-KZ {z2 - G.KEY_Z:.4f}, two courses above the floor course, X+5..+10, y 0)", not vu["ok"],
                           f"worst {vu['worst_run']} floating {vu['n_floating']} long {vu['n_long']} (relief bridge and {nmo} mouth runs "
                           f"excluded as in the row)")
    # BR-c5 (i) (D-C31b-KEY1W-BR-1): a non-Bridge 5 mm floating wall road in the closing course at x X+10, y 0 (along y)
    zc = float(np.max(np.unique(zr[E])))
    Rm = inject(Ro, obj_id, "Inner wall", zc, LAYER, X + 10.0, -2.5, X + 10.0, 2.5)
    ok, v, _ = relief_bridge(Rm, np.r_[nm_mask, True], d, zs, mtop)
    out["BR-c5"] = control(f"{prefix} BR-c5 G5-RELIEF-BRIDGE (i): 5 mm floating Inner wall road injected in the closing course "
                           f"(z-KZ {zc - zs - d[2] - G.KEY_Z:.4f}, x X+10, y -2.5..+2.5)", failed_clause(v, "i"),
                           f"row {'PASS' if ok else 'FAIL'}; " + msg(v))
    # BR-c6 (cap): two real mouth-run chains duplicated -> 5 mouth runs (each still meets (ii)-(iv))
    zcl = np.unique(zr[E])
    mouth = [r for r in runs_detail(Ro, test, {float(v_) for v_ in zcl}) if P.run_in(r, cond_aft, d, zs) and is_mouth(Ro, r, zcl)]
    Rm, mm = Ro, nm_mask
    need = RB_MOUTH_CAP + 1 - len(mouth)
    for r in sorted(mouth, key=lambda r: -r["run"])[:max(need, 0)]:
        lo, hi = r["chain"]
        Rm = dup_rows(Rm, lo, hi); mm = np.r_[mm, mm[lo:hi + 1]]
    ok, v, _ = relief_bridge(Rm, mm, d, zs, mtop)
    out["BR-c6"] = control(f"{prefix} BR-c6 G5-RELIEF-BRIDGE cap: {max(need, 0)} real mouth-run chain(s) duplicated ({len(mouth)} -> "
                           f"{RB_MOUTH_CAP + 1} mouth runs > cap {RB_MOUTH_CAP})", failed_clause(v, "cap") and need > 0,
                           f"row {'PASS' if ok else 'FAIL'}; mouth runs {v['n_mouth']}; " + msg(v))
    # BR-c7 (v) (D-C31b-KEY1W-COV BR.1): a Bridge road (x-X, y) (21.0, 11.0) -> (23.2, 8.8) at the pocket-floor course, outside the
    # closing course: both endpoints and the midpoint miss the window, its centreline crosses the window's corner for 0.7071
    # D-C31b-KEY1W-COV2: backed - a co-linear 0.42 non-Bridge backing road (same xy) on the plate's course one below, 0.24 under
    # the injected Bridge, so the Bridge has no unbacked run and the row fails on (v) only
    a7, b7 = (X + 21.0, 11.0), (X + 23.2, 8.8)
    zb7 = zf + zs + d[2]
    zpl = np.unique(np.round(Ro["ztop"][(Ro["ztop"] > 0) & (Ro["feat"] >= 0) & ~P.feat_mask(Ro, P.SUPPORT_FEATS)
                                       & (np.hypot(Ro["x1"] - Ro["x0"], Ro["y1"] - Ro["y0"]) > 1e-5)], 4))
    zpb = float(zpl[zpl < round(zb7, 4) - 1e-4].max())
    Rm = inject(Ro, obj_id, "Internal solid infill", zb7 - LAYER, LAYER, *a7, *b7, 0.42)
    Rm = inject(Rm, obj_id, "Bridge", zb7, LAYER, *a7, *b7, 0.42)
    m7 = np.r_[nm_mask, True, True]
    ok, v, _ = relief_bridge(Rm, m7, d, zs, mtop)
    j = len(Rm["x0"]) - 1
    only_j = np.zeros(len(Rm["x0"]), bool); only_j[j] = True
    ub7 = runs_detail(Rm, only_j, {float(round(Rm["ztop"][j], 4))})
    sub7 = abs((zb7 - LAYER) - zpb) < 1e-3
    only_v = (not v["clauses"]["v"]) and all(c_ for k_, c_ in v["clauses"].items() if k_ != "v")
    zz = np.array([zf])
    samp = bool(cond_aft(np.array([a7[0], b7[0], (a7[0] + b7[0]) / 2]), np.array([a7[1], b7[1], (a7[1] + b7[1]) / 2]),
                         np.repeat(zz, 3)).any())
    cl0 = float(seam_clip({k_: np.array([v_]) for k_, v_ in (("x0", a7[0]), ("y0", a7[1]), ("x1", b7[0]), ("y1", b7[1]), ("w", 0.0))})[0][0])
    cl = float(seam_clip({k_: Rm[k_][j:j + 1] for k_ in ("x0", "y0", "x1", "y1", "w")})[0][0])
    E7, oth7 = classify(Rm, m7 & ~P.feat_mask(Rm, ("Sparse infill",)), d, zs)[:2]
    out["BR-c7"] = control(f"{prefix} BR-c7 G5-RELIEF-BRIDGE (v) only: 0.42 Bridge road injected at the pocket-floor course (z-KZ "
                           f"{zf - G.KEY_Z:.4f}, outside the closing course) from (x-X, y) (21.0, 11.0) to (23.2, 8.8), backed by a "
                           f"co-linear 0.42 Internal solid infill road {LAYER} below (the plate's course below at z-KZ "
                           f"{zpb - zs - d[2] - G.KEY_Z:.4f}: {sub7}): endpoints and midpoint outside the seam window (sampled "
                           f"membership {samp}), centreline in the window {cl0:.5f}, capsule clip {cl:.4f}; injected Bridge unbacked "
                           f"runs {len(ub7)}",
                           only_v and bool(oth7[j]) and not E7[j] and not samp and not ub7 and sub7,
                           f"row {'PASS' if ok else 'FAIL'}; failing clauses {[k_ for k_, c_ in v['clauses'].items() if not c_]}; " + msg(v))
    return out
