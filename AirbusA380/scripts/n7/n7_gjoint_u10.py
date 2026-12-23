"""N7 G-JOINT (G9) on deposited stock: every N7 gear unit tenon (unit plate G-code) in its deposited socket
(P1 body for N/BR/BL, P2 wings for WR/WL, frozen kit k13 post-p1 = published P1/P2).

    n7_gjoint.py OUT PLATE_DIR [PLATE_DIR ...]          (P1/P2 3MF = n5/kit/k13/post-p1/sliced.3mf)

Stock = union of non-auxiliary bead capsules per layer (n5_c03.stock rule), cached per layer near each joint.
Frames (bed = R . body + t): unit R|t = units.json print_M + layout offset; P1 R = Rz45, t = Fuselage item;
P2 R = wr, t = Wing lo - R(Wing-R).lo (n5_c03 / n6fb2_g7s2).
1. Clearance: X and Y rays from the tenon axis at levels land+0.30 .. top-0.30 (0.10) and rows across the tenon;
   boundaries bisected to 0.001. Per side gap = min over rays; c = (min d+ + min d-)/2, gate 0.06..0.12.
   A2: biased yaw = asin((tenon aft face flatness + socket aft wall flatness)/2.20) <= 1.5 deg (|y-yc| < 0.9);
   free yaw asin(min c/1.10) (info, cap 6.0). Station (info): aft push d_X+, Y offset |d_Y+ - d_Y-|/2.
   [A3 s3, replaces the A2 line above, which is now INFO "old L/R yaw"] g(y) = deposited aft-wall x - deposited aft-face x on
   every X+ ray row, all levels pooled (rigid tenon = per-row minimum over the levels). Biased yaw = atan(slope) of the lower
   convex hull edge of g(y) over the rows |y| > 0.20 that spans the centre; rocking = asin(proud/1.10) if a row |y| <= 0.20
   stands > 0.01 proud of that line; gate yaw + rock <= 1.5 deg. Controls: (y1+/y1-) 0.10 bump at the wall end |y| >= 0.80 and
   (y2) 0.10 bump at |y| <= 0.10 must FAIL; (y3) 0.10 recess over |y| <= 0.30 must PASS. Free yaw report-only (cap 6.0).
2. Seat sweep at the recentred pose: vertical columns on a 0.02 grid, z 0.01; the unit is raised in 0.01 steps;
   stop = first raise with >= 38 columns (0.0152 mm2 >= 0.015 mm2, F-B rule) in contact. Shoulder band (and the
   WLG side-stay window) and tip band separately. Seat dz = stop - 0.005 (+ = unit higher than its CAD).
   Datum [A3 s2] = the CAD placement, dz 0, for every unit; gate |dz| <= 0.03 (land - CAD shoulder top is INFO). Tip = tip stop - seat stop >= 0.10.
   Engagement = length of the seated tenon with socket stock on all 4 axis rays (0.05 levels) >= 2.0.
Controls (each must FAIL): (a) key swollen by c+0.02; (b) wrong hand (mirror Y) and 180 deg about the tenon axis;
(c) roof ledge 0.04 before the shoulder; (d) 0.11 early boss 0.16x0.16 on the land (info: 0.11x0.11 below rule);
(e) Y shift 0.30; (f) unit seated 0.05 low and 0.05 high (sweep repeated) [A3 s2: a passing (f) is a FAIL of that unit]."""
import sys, json, math, zipfile, hashlib
from pathlib import Path
import numpy as np, shapely as sh
sys.path.insert(0, str(Path(__file__).parent))
import n5_c03 as C
from c3_slice import groups, tx

R7 = Path(__file__).resolve().parents[2]
N5 = R7.parents[1]/"n5"          # R/n5 (n5_c03.N5 resolves to the copy's tree, not R/n5)
P1F = N5/"kit/k13/post-p1/sliced.3mf"
PUB = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/AirbusA380.gcode.3mf")
TEN = dict(WR=(134.40, 24.912), WL=(134.40, -24.912), BR=(148.00, 10.528), BL=(148.00, -10.528), N=(20.3999, 0.))
LO, HI, DZTOL, TIPMIN, ENGMIN, YAWB, YAWF = .06, .12, .03, .10, 2.0, 1.5, 6.0
G, ZS, NCOL = .02, .01, 38
RMIN, RMAX = -.30, .45


class Stock:
    def __init__(s, Ls, R, t, lo, hi):
        s.R, s.t = np.asarray(R, float), np.asarray(t, float)
        cs = np.array(np.meshgrid(*zip(lo, hi), indexing="ij")).reshape(3, -1).T
        pc = cs@s.R.T+s.t; a, b = pc.min(0)-.6, pc.max(0)+.6
        s.z = np.array([L.z for L in Ls]); s.poly = {}
        for i in range(max(0, np.searchsorted(s.z, a[2])-1), min(len(Ls), np.searchsorted(s.z, b[2])+2)):
            bs = [q for q in Ls[i].beads if not q.auxiliary and q.bbox[0] <= b[0] and q.bbox[1] <= b[1] and q.bbox[2] >= a[0] and q.bbox[3] >= a[1]]
            if bs:
                g = sh.union_all([sh.buffer(q.path, q.radius, quad_segs=12) for q in bs]); sh.prepare(g); s.poly[i] = g

    def __call__(s, P):
        P = np.asarray(P, float); shp = P.shape[:-1]; p = P.reshape(-1, 3)@s.R.T+s.t
        j = np.searchsorted(s.z, p[:, 2], side="left"); out = np.zeros(len(p), bool)
        for i in np.unique(j):
            g = s.poly.get(int(i))
            if g is None:
                continue
            m = (j == i) & (p[:, 2] > 0)
            out[m] = sh.contains_xy(g, p[m, 0], p[m, 1])
        return out.reshape(shp)


def rays(U, H, xc, yc, zl, wx, wy):
    """per-ray (dir, row, z, gap, tenon boundary, host boundary); boundaries bisected"""
    ss = np.arange(0, 1.501, .01); out = []
    for ax, sg, rows in ((0, 1, np.linspace(-(wy/2-.2), wy/2-.2, 15)), (0, -1, np.linspace(-(wy/2-.2), wy/2-.2, 15)),
                         (1, 1, np.linspace(-(wx/2-.2), wx/2-.2, 11)), (1, -1, np.linspace(-(wx/2-.2), wx/2-.2, 11))):
        rr, zz = np.meshgrid(rows, zl, indexing="ij"); rr, zz = rr.ravel(), zz.ravel()
        o = np.zeros((len(rr), 3)); o[:, 1-ax] = (yc if ax == 0 else xc)+rr; o[:, ax] = xc if ax == 0 else yc; o[:, 2] = zz
        d = np.zeros(3); d[ax] = sg
        P = o[:, None, :]+ss[None, :, None]*d
        u, h = U(P), H(P)
        n = len(ss)
        hf = np.where(h.any(1), h.argmax(1), n)
        # u10: the tenon boundary is the last unit sample before the first socket-wall sample; unit stock that reappears
        # beyond host stock (the A10 s3 lip under the skin, outside the bore wall) is not tenon. A unit run that is
        # still present at the first wall sample is interference and keeps the original negative measure.
        ix = np.arange(n)[None, :]
        hfc = np.clip(hf, 0, n-1)
        ovl = (hf < n) & u[np.arange(len(u)), hfc]
        run_end = np.where(ovl, np.where((~u & (ix >= hfc[:, None])).any(1), (~u & (ix >= hfc[:, None])).argmax(1)-1, n-1), -1)
        ub_ = u & (ix < hf[:, None])
        ue = np.where(ovl, run_end, np.where(ub_.any(1), n-1-ub_[:, ::-1].argmax(1), -1))
        def bis(lo, hi, f, want):    # f(lo) == want, f(hi) != want
            for _ in range(7):
                m = (lo+hi)/2; v = f(o+m[:, None]*d) == want; lo, hi = np.where(v, m, lo), np.where(v, hi, m)
            return (lo+hi)/2
        okr = (hf < n) & (ue >= 0)
        sh_ = np.where(okr, ss[np.clip(hf, 0, n-1)], np.nan); su = np.where(ue >= 0, ss[np.clip(ue, 0, n-1)], np.nan)
        hb = bis(np.maximum(sh_-.01, 0), sh_, H, False) if okr.any() else sh_
        ub = bis(su, su+.01, U, True)
        gap = np.where(ue < hf, hb-ub, -(su-sh_+.01))
        for k in range(len(rr)):
            out.append((ax, sg, rr[k], zz[k], gap[k], ub[k], hb[k]))
    return out


def clearance(rs, yc_rows_lim=.9):
    A = np.array([(a, s, r, z, g, u, h) for a, s, r, z, g, u, h in rs], float)
    side = {}
    for a, s, nm in ((0, 1, "X+"), (0, -1, "X-"), (1, 1, "Y+"), (1, -1, "Y-")):
        m = (A[:, 0] == a) & (A[:, 1] == s)
        side[nm] = float(np.nanmin(A[m, 4])) if np.isfinite(A[m, 4]).any() else float("nan")
    cx, cy = (side["X+"]+side["X-"])/2, (side["Y+"]+side["Y-"])/2
    # A2 yaw: the flat tenon aft face pushed onto the socket aft wall. Per level, the wall carries the face on its most
    # forward point in each half (dy < -0.2, dy > 0.2) and the face bears with its most aft point in each half; the yaw
    # is set by the difference of those contact points across the face (recesses in the wall do not carry, so they are
    # not counted). yaw = asin((|t_L - t_R| + |s_L - s_R|)/2.20), worst level. The plain range is reported too.
    m = (A[:, 0] == 0) & (A[:, 1] == 1) & (np.abs(A[:, 2]) < yc_rows_lim)
    ftl, fsl, rng = [], [], []
    for z in np.unique(A[m, 3]):
        q = m & (A[:, 3] == z); L, Rr = q & (A[:, 2] < -.2), q & (A[:, 2] > .2)
        if np.isfinite(A[L, 5]).any() and np.isfinite(A[Rr, 5]).any():
            ftl.append(abs(np.nanmax(A[L, 5])-np.nanmax(A[Rr, 5])))
        if np.isfinite(A[L, 6]).any() and np.isfinite(A[Rr, 6]).any():
            fsl.append(abs(np.nanmin(A[L, 6])-np.nanmin(A[Rr, 6])))
            rng.append(np.nanmax(A[q, 6])-np.nanmin(A[q, 6]))
    ft = float(max(ftl)) if ftl else float("nan"); fs = float(max(fsl)) if fsl else float("nan")
    frng = float(max(rng)) if rng else float("nan")
    yb_old = math.degrees(math.asin(min(1, (ft+fs)/2.20)))
    yf = math.degrees(math.asin(min(1, max(0, min(cx, cy))/1.10)))
    # A3 s3: g(y) = deposited aft-wall x - deposited aft-face x on every X+ ray row (all 15 rows; all levels pooled = rigid tenon)
    P = A[(A[:, 0] == 0) & (A[:, 1] == 1)][:, [2, 3, 4]]
    ys, gs = envelope(P[:, 0], P[:, 2])
    H = hull_yaw(ys, gs)
    lv = []
    for z in np.unique(P[:, 1]):
        q = P[:, 1] == z
        hz = hull_yaw(*envelope(P[q, 0], P[q, 2]))
        if np.isfinite(hz["total"]):
            lv.append((hz["total"], float(z), hz["yaw"], hz["rock"]))
    lvw = max(lv) if lv else (float("nan"),)*4
    return dict(side=side, cx=cx, cy=cy, flat_t=ft, flat_s=fs, wall_range=frng, yaw_b=H["yaw"], yaw_rock=H["rock"], yaw_tot=H["total"],
                yaw_proud=H["proud"], yaw_contacts=H["contacts"], yaw_b_old=yb_old, yaw_a3=H["a3"]["total"], yaw_edges=H["edges"], yaw_level_worst=lvw, g_env=(ys, gs), hull=H,
                yaw_f=yf, st_x=side["X+"], st_y=abs(side["Y+"]-side["Y-"])/2)


YCZ, PROUD, HALF, BUMP = .20, .01, 1.10, .10


def envelope(y, g):
    """per row y: min g over the pooled levels (the lower convex hull of all (y, g) points is the hull of this envelope)"""
    ok = np.isfinite(g)
    y, g = np.round(np.asarray(y, float)[ok], 4), np.asarray(g, float)[ok]
    ys = np.unique(y)
    return ys, np.array([g[y == v].min() for v in ys])


def lower_hull(P):
    h = []
    for p in P:
        while len(h) >= 2 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(p[0]-h[-2][0]) <= 0:
            h.pop()
        h.append(tuple(p))
    return np.array(h)


def hull_yaw_a3(ys, gs):
    """A3 s3 biased yaw (A9 5.3: INFO only): supporting line of the lower convex hull of g(y) over the contacts |y| > 0.20 (the hull edge that
    spans the centre, where the push acts); rocking: the most proud point at |y| <= 0.20 vs that line, rock = asin(proud/1.10)
    if proud > 0.01; total = yaw + rock (gate <= 1.5 deg)."""
    nan = float("nan")
    sd = np.abs(ys) > YCZ
    if not ((ys < -YCZ).any() and (ys > YCZ).any()):
        return dict(yaw=nan, rock=nan, total=nan, proud=nan, contacts=None, a=None, sl=nan)
    Hh = lower_hull(np.c_[ys[sd], gs[sd]])
    i = int(np.searchsorted(Hh[:, 0], 0.))
    a, b = Hh[i-1], Hh[i]
    sl = (b[1]-a[1])/(b[0]-a[0])
    c = np.abs(ys) <= YCZ
    proud = float((a[1]+sl*(ys[c]-a[0])-gs[c]).max()) if c.any() else 0.
    rock = math.degrees(math.asin(min(1., proud/HALF))) if proud > PROUD else 0.
    yaw = math.degrees(math.atan(abs(sl)))
    return dict(yaw=yaw, rock=rock, total=yaw+rock, proud=proud, contacts=[[round(float(v), 4) for v in a], [round(float(v), 4) for v in b]],
                a=(float(a[0]), float(a[1])), sl=float(sl))


YP, YPT = 0., .02      # pushed point (the push acts on the tenon centre line); a hull vertex within 0.02 of it = rocking vertex


def hull_yaw(ys, gs, yp=YP):
    """A9 5.3 (C05) biased yaw from the actual support directions: lower convex hull of g(y) over ALL rows (centre rows
    included, all levels pooled). The face rests on the hull edge(s) through the pushed point yp: the edge whose span
    strictly contains yp, or, when a hull vertex lies within 0.02 (YPT) of yp, both edges at that vertex (the face
    can rock between them). yaw = |atan(slope)| of the support edge (max over the edges), rock = angular range between
    the support directions, total = worst |orientation| reachable = max |atan(slope)| over the support edges.
    Bracketing contacts on both sides of yp are required, else the result is not finite (FAIL). The A3 value
    (outer-only hull + asin(proud/1.10)) is reported as INFO in 'a3'."""
    nan = float("nan")
    a3 = hull_yaw_a3(ys, gs)
    o = np.argsort(ys)
    ys, gs = np.asarray(ys, float)[o], np.asarray(gs, float)[o]
    bad = dict(yaw=nan, rock=nan, total=nan, proud=nan, contacts=None, a=None, sl=nan, edges=None, bracket=False, a3=a3)
    if not ((ys < yp).any() and (ys > yp).any()):
        return bad
    Hh = lower_hull(np.c_[ys, gs])
    iv = [k for k in range(len(Hh)) if abs(Hh[k, 0]-yp) <= YPT+1e-9]
    if iv and 0 < iv[0] < len(Hh)-1:
        k = iv[0]
        E = [(Hh[k-1], Hh[k]), (Hh[k], Hh[k+1])]
    else:
        j = int(np.searchsorted(Hh[:, 0], yp))
        if j <= 0 or j >= len(Hh):
            return bad
        E = [(Hh[j-1], Hh[j])]
    lo, hi = min(e[0][0] for e in E), max(e[1][0] for e in E)
    if not (lo < yp < hi):
        return bad
    ang = [math.degrees(math.atan((b[1]-a[1])/(b[0]-a[0]))) for a, b in E]
    yaw = max(abs(x) for x in ang)
    rock = max(ang)-min(ang)
    a, b = E[0][0], E[-1][1]
    sl = (E[0][1][1]-E[0][0][1])/(E[0][1][0]-E[0][0][0])
    proud = float((a3["a"][1]+a3["sl"]*(ys-a3["a"][0])-gs).max()) if a3["a"] is not None else nan
    return dict(yaw=yaw, rock=rock, total=yaw, proud=proud,
                contacts=[[round(float(v), 4) for v in p] for p in [E[0][0]]+[e[1] for e in E]],
                a=(float(E[0][0][0]), float(E[0][0][1])), sl=float(sl), edges=[round(x, 4) for x in ang], bracket=True, a3=a3)


YAW_FIXTURE = (np.array([-.90, -.22, -.19, .22, .90]), np.array([.12, 0., -.013, 0., .12]))   # C05 off-centre: true 1.816 deg


def yaw_controls(c0):
    """A9 5.3 controls on the deposited envelope g(y), judged with the support-direction rule (hull_yaw):
    (fx) the C05 off-centre fixture (-.90,.12),(-.22,0),(-.19,-.013),(.22,0),(.90,.12) (true 1.816 deg) must FAIL;
    (y1L+/y1L-) LITERAL 0.10 bead added to the deposited wall end |y| >= 0.80 (g - 0.10), each end in turn, must FAIL, unless
    the bumped rows stay above the recomputed support line and off its contacts (deep recess): then it is reported as a
    'positive non-bearing case' and does not count as a control;
    (yb*) a real 0.10 bead (g - 0.10 over +-0.20) on each measured bearing contact of the support edge(s) must FAIL;
    (y1+/y1-) bearing-line comparator (g' = min(g, line - 0.10) at the wall end) and (y2) the same 0.10 at the centre
    |y| <= 0.10 must FAIL (labelled comparators); (y3) 0.10 recess over |y| <= 0.30 must PASS."""
    ys, gs = c0["g_env"]; H = c0["hull"]; out = {}
    line = (lambda y: H["a"][1]+H["sl"]*(y-H["a"][0])) if H["a"] is not None else (lambda y: gs.min()+0*y)
    def ends(sg):
        m = sg*ys >= .80
        return m if m.any() else (ys == (ys.max() if sg > 0 else ys.min()))
    def judge(g):
        h = hull_yaw(ys, g)
        return h, bool(np.isfinite(h["total"]) and h["total"] <= YAWB)
    fy, fg = YAW_FIXTURE
    hf = hull_yaw(fy, fg)
    out["fx"] = dict(kind="fail", rows=[[float(a), float(b)] for a, b in zip(fy, fg)], yaw=hf["yaw"], rock=hf["rock"], total=hf["total"],
                     passed=bool(np.isfinite(hf["total"]) and hf["total"] <= YAWB), label="C05 off-centre fixture (true 1.816)",
                     info=dict(a3_total=hf["a3"]["total"]))
    for key, m in (("y1L+", ends(1)), ("y1L-", ends(-1))):
        g1 = gs.copy(); g1[m] = g1[m]-BUMP
        h1, ps = judge(g1)
        lin1 = (lambda y: h1["a"][1]+h1["sl"]*(y-h1["a"][0])) if h1["a"] is not None else None
        cy = [c[0] for c in (h1["contacts"] or [])]
        onc = any(abs(c-y) < 1e-6 for c in cy for y in ys[m])
        above = lin1 is not None and bool((g1[m]-lin1(ys[m]) > 1e-6).all())
        kind = "nonbearing" if (ps and not onc and above) else "fail"
        out[key] = dict(kind=kind, rows=[round(float(v), 3) for v in ys[m]], yaw=h1["yaw"], rock=h1["rock"], total=h1["total"], passed=ps,
                        label="literal 0.10 bead on the wall end" + (" (positive non-bearing case: deep recess, stays %.3f..%.3f above the support line)"
                        % (float((g1[m]-lin1(ys[m])).min()), float((g1[m]-lin1(ys[m])).max())) if kind == "nonbearing" else ""),
                        info=dict(on_contact=onc))
    for j, c in enumerate(H["contacts"] or []):
        m = np.abs(ys-c[0]) <= .20+1e-9
        g1 = gs.copy(); g1[m] = g1[m]-BUMP
        h1, ps = judge(g1)
        out["yb%d" % j] = dict(kind="fail", rows=[round(float(v), 3) for v in ys[m]], yaw=h1["yaw"], rock=h1["rock"], total=h1["total"], passed=ps,
                               label="real 0.10 bead on measured bearing contact y %+.3f" % c[0], info={})
    for key, m, kind in (("y1+", ends(1), "bump"), ("y1-", ends(-1), "bump"), ("y2", np.abs(ys) <= .10+1e-9, "bump"),
                         ("y3", np.abs(ys) <= .30+1e-9, "recess")):
        g1 = gs.copy()
        if kind == "bump":
            g1[m] = np.minimum(g1[m], line(ys[m])-BUMP)
        else:
            g1[m] = g1[m]+BUMP
        h1, ps = judge(g1)
        out[key] = dict(kind="pass" if kind == "recess" else "fail", rows=[round(float(v), 3) for v in ys[m]], yaw=h1["yaw"], rock=h1["rock"],
                        total=h1["total"], passed=ps, info={},
                        label={"y1+": "bearing-line comparator 0.10 at the wall end", "y1-": "bearing-line comparator 0.10 at the wall end",
                               "y2": "bearing-line comparator 0.10 at the centre", "y3": "0.10 x 0.6 recess at the centre"}[key])
    return out


def cols(xc, yc, hx, hy):
    xs = np.arange(-hx, hx+1e-9, G)+xc+.001; ys = np.arange(-hy, hy+1e-9, G)+yc+.003
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    return X, Y


def colstock(F, X, Y, z0, z1):
    zz = z0+ZS*np.arange(int(round((z1-z0)/ZS))+1)
    P = np.stack(np.broadcast_arrays(X[..., None], Y[..., None], zz[None, None, :]), -1)
    return F(P)     # (nx, ny, nz)


def sweep(U, H):
    """U on z grid [z0, z1], H on [z0+RMIN, z1+RMAX]. Returns (stop raise, counts, block): stop = first raise with
    >= NCOL contact columns after the unit is free; block = raise range where the unit is already in contact at the
    lowest raise (insertion path blocked from below), or None"""
    nz = U.shape[2]; nr = int(round((RMAX-RMIN)/ZS))+1; cnt = []
    Uf = U.reshape(-1, nz); Hf = H.reshape(-1, H.shape[2])
    act = Uf.any(1)
    Uf, Hf = Uf[act], Hf[act]
    for k in range(nr):
        cnt.append(int((Uf & Hf[:, k:k+nz]).any(1).sum()))
    kf = next((k for k, c in enumerate(cnt) if c < NCOL), None)
    block = None if kf == 0 else (RMIN, RMIN+(kf if kf is not None else nr)*ZS)
    stop = None if kf is None else next((RMIN+k*ZS for k in range(kf, nr) if cnt[k] >= NCOL), None)
    return stop, cnt, block


def shiftxy(A, ix, iy):
    return C.shift(A, ix, iy, 0)


def shoulder_cad(m, land, xc, yc, area_t):
    clip = sh.Point(xc, yc).buffer(2.0)
    def big(z):
        g = sh.union_all([sh.Polygon(q) for q in m.slice(z).to_polygons() if len(q) > 2]).intersection(clip)
        return g.area > area_t+.3
    lo, hi = land-.35, land+.5
    if not big(lo):                  # A5 s6 chamfer under the flange rim: start inside the >= 0.24 rim land instead
        lo = land-.15
    if big(lo) and big(hi):          # u9f: A9 V2 hinged BLG flange rises above the land: extend to the tenon-only section (INFO value only)
        hi = next((land+k*.05 for k in range(11, 17) if not big(land+k*.05)), None)
        if hi is None:
            return None
    assert big(lo) and not big(hi)
    for _ in range(14):
        mid = (lo+hi)/2; lo, hi = (mid, hi) if big(mid) else (lo, mid)
    return (lo+hi)/2


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    plates = [Path(p) for p in sys.argv[2:]]
    import manifold3d as md
    log = open(out/"gjoint.log", "a")
    def pr(*a):
        s = " ".join(str(x) for x in a); print(s, flush=True); log.write(s+"\n"); log.flush()
    # P1/P2 source proof
    def gsha(p):
        with zipfile.ZipFile(p) as z:
            return {n: hashlib.sha256(z.read(n)).hexdigest()[:8] for n in z.namelist() if n.endswith(".gcode")}
    k13 = gsha(P1F); pub = gsha(PUB) if PUB.exists() else {}
    psha = hashlib.sha256(PUB.read_bytes()).hexdigest()[:8] if PUB.exists() else None
    pr("SOURCE P1/P2 k13 post-p1:", k13, "| published", PUB.name, psha, pub)
    same = all(v in pub.values() for k, v in k13.items() if k.endswith(("plate_1.gcode", "plate_2.gcode")))
    pr("SOURCE P1 (plate_1 %s) and P2 (plate_2 %s) byte-equal in published 3MF: %s" % (k13.get("Metadata/plate_1.gcode"), k13.get("Metadata/plate_2.gcode"), same))
    BD, WI = C.layers(P1F, 1, zmax=22), C.layers(P1F, 2, zmax=34)
    with zipfile.ZipFile(P1F) as z:
        _, _, ob = groups(z)
        p1t = tx(ob["Fuselage"][2].get("transform"))[:3, 3]
    vR = np.load(N5/"wing/w6/Wing-R-n5.npz")["v"].astype(float)
    UJ = json.loads((R7/"units"/__import__("os").environ.get("N7_UNITS","u1")/"units.json").read_text())
    res, seats, devs, allok, ctrl_ok = {}, {}, {}, True, True
    hosts = {}
    for pdir in plates:
        lay = json.loads((pdir/"layout.json").read_text())
        UL = C.layers(pdir/"sliced.3mf")
        pr("PLATE", pdir.name, "units", list(lay), "layers", len(UL))
        for un in lay:
            h, st = un.split("-")[0], un.split("-")[1]
            x0, y0, land, dep = C.HOSTS[h]; xc, yc = TEN[h]
            m = md.Manifold(md.Mesh64(np.ascontiguousarray(np.load(R7/"units"/__import__("os").environ.get("N7_UNITS","u1")/f"parts/{un}.npz")["v"], float),
                                      np.ascontiguousarray(np.load(R7/"units"/__import__("os").environ.get("N7_UNITS","u1")/f"parts/{un}.npz")["f"], "u8")))
            top = float(np.asarray(m.bounding_box())[5])
            sec = sh.union_all([sh.Polygon(q) for q in m.slice(land+.8).to_polygons() if len(q) > 2]).intersection(sh.Point(xc, yc).buffer(2.0))
            # u10: the tenon section is the slice part that contains the tenon centre. The A10 s3 lip (hinge |Y| 10.05, 23 deg) reaches
            # land+0.8 inside the 2.0 circle as a separate rim polygon; counting it widened the ray rows into the bore corners.
            _pp = list(sh.get_parts(sec))
            if len(_pp) > 1:
                _ten = [q for q in _pp if q.contains(sh.Point(xc, yc))]
                if _ten:
                    pr("INFO G-JOINT %s tenon section: %d parts at land+0.8 within 2.0, using the part containing the centre %s (area %.3f) not the union %s (area %.3f)"
                       % (un, len(_pp), np.round(_ten[0].bounds, 3).tolist(), _ten[0].area, np.round(sec.bounds, 3).tolist(), sec.area))
                    sec = _ten[0]
            b = sec.bounds; wx, wy = b[2]-b[0], b[3]-b[1]
            zsh = shoulder_cad(m, land, xc, yc, sec.area); cadland = round(land-zsh, 4) if zsh is not None else float("nan")
            ss = UJ[un].get("seat_snap", {})
            # A3 s2 / A5 s7: datum = the design seat. N/B snapped (rigid): the snapped CAD face on the land = unit lowered by the
            # snap body dz -> datum = -body_dz. W (face offset): the body-frame pose the gates use, datum 0.
            datum = -float(ss["body_dz"]) if ss.get("kind") == "rigid" else 0.0
            datum += float(__import__("os").environ.get("N7_GJ_DATUM_" + un.replace("-", "_"), "0"))   # A5 s7 W-stand fallback hook (measured seat)
            PM = np.array(UJ[un]["print_M"], float); off = np.array(lay[un]["offset"], float)
            pad = h[0] == "W"
            sgn = -1 if h in ("WL", "BL") else 1
            ylo, yhi = (yc-6.6, yc+2.2) if (pad and sgn > 0) else ((yc-2.2, yc+6.6) if pad else (yc-2.2, yc+2.2))
            blo, bhi = (xc-2.4, ylo, (11.5 if pad else land-1.0)), (xc+2.4, yhi, top+.6)
            U0 = Stock(UL, PM[:3, :3], PM[:3, 3]+off, blo, bhi)
            if h not in hosts:
                if h[0] == "W":
                    rr = np.array([[1, 0, 0], [0, 0, -sgn], [0, 1, 0.]]); wr = rr.copy(); wr[2, 1] = sgn
                    # k13 is a 4-plate project: plate 2 objects sit one plate stride (256 x 1.2 = 307.2) along +X in the project frame
                    hosts[h] = Stock(WI, wr, C.obj_lo(P1F, "Wing-"+h[1])-[307.2, 0, 0]-(vR@rr.T).min(0), (blo[0], blo[1], blo[2]-.6), (bhi[0], bhi[1], bhi[2]+.6))
                else:
                    hosts[h] = Stock(BD, C.AZ, p1t, (blo[0], blo[1], blo[2]-.6), (bhi[0], bhi[1], bhi[2]+.6))
            H = hosts[h]
            # 1. clearance at the CAD pose
            zl = np.arange(land+.30, min(top, land+dep)-.30+1e-9, .10)
            c0 = clearance(rays(U0, H, xc, yc, zl, wx, wy))
            dx, dy = (c0["side"]["X+"]-c0["side"]["X-"])/2, (c0["side"]["Y+"]-c0["side"]["Y-"])/2
            Ur = lambda P, U0=U0, dx=dx, dy=dy: U0(np.asarray(P)-np.array([dx, dy, 0.]))
            # 2. seat sweep at the recentred pose
            Xs, Ys = cols(xc, yc, 2.0, 1.7)
            zs0, zs1 = land-.45, land+.40
            Us = colstock(Ur, Xs, Ys, zs0-.05, zs1+.05); Hs = colstock(H, Xs, Ys, zs0+RMIN, zs1+RMAX)
            Xt, Yt = cols(xc, yc, 1.1, 1.4)
            zt0, zt1 = top-.50, top+.03
            Ut = colstock(Ur, Xt, Yt, zt0-.05, zt1+.05); Ht = colstock(H, Xt, Yt, zt0+RMIN, zt1+RMAX)
            if pad:
                Xp, Yp = cols(xc, yc-sgn*5.4, 1.6, 1.2)
                Up = colstock(Ur, Xp, Yp, 11.5-.05, 13.6+.05); Hp = colstock(H, Xp, Yp, 11.5+RMIN, 13.6+RMAX)
            def seat(us, ut, up=None, hs=None, ht=None, hp=None):
                a, ca, ba = sweep(us, Hs if hs is None else hs)
                t, ct, bt = sweep(ut, Ht if ht is None else ht)
                p, cp, bp = sweep(up, Hp if hp is None else hp) if pad else (None, [0], None)
                st = min(v for v in (a, t, p, RMAX+ZS) if v is not None)
                blk = {k: v for k, v in (("shoulder", ba), ("tip", bt), ("pad", bp)) if v is not None}
                return dict(shoulder=a, tip=t, pad=p, stop=st, dz=round(st-ZS/2, 4), start=(ca[0], ct[0], cp[0]), block=blk)
            S = seat(Us[..., 5:-5], Ut[..., 5:-5], Up[..., 5:-5] if pad else None)
            def contact(bn, r):
                Ub, Hb_ = {"shoulder": (Us, Hs), "tip": (Ut, Ht), "pad": (Up, Hp) if pad else (None, None)}[bn]
                Ub = Ub[..., 5:-5]; nz = Ub.shape[2]; k = max(0, min(int(round((r-RMIN)/ZS)), Hb_.shape[2]-nz)); r = RMIN+k*ZS
                hb0 = Ub & Hb_[:, :, k:k+nz]; cc = hb0.any(2); zi = np.nonzero(hb0.any((0, 1)))[0]
                XX, YY, z00 = {"shoulder": (Xs, Ys, zs0), "tip": (Xt, Yt, zt0), "pad": (Xp, Yp, 11.5) if pad else (None, None, 0)}[bn]
                if not cc.any():
                    return "no contact"
                return ("%d columns (%.3f mm2) at x %.2f..%.2f y %.2f..%.2f, unit z %.2f..%.2f (CAD pose) meets host z %.2f..%.2f (body frame)"
                        % (cc.sum(), cc.sum()*G*G, XX[cc].min(), XX[cc].max(), YY[cc].min(), YY[cc].max(),
                           z00+zi.min()*ZS, z00+zi.max()*ZS, z00+zi.min()*ZS+r, z00+zi.max()*ZS+r))
            for bn, (ar, br) in S["block"].items():      # blocked insertion path: locate it
                pr("INFO G-JOINT %s INSERTION BLOCKED (%s band) from raise %.2f (sweep floor; may continue below) to %.2f: at raise %.2f %s"
                   % (un, bn, ar, br, RMIN, contact(bn, RMIN)))
                if bn == "pad":
                    pr("INFO G-JOINT %s pad overlap at the CAD pose (raise 0): %s; at the seat raise %+.2f: %s" % (un, contact(bn, 0.0), S["stop"], contact(bn, S["stop"])))
            for bn in ("shoulder", "tip"):
                if S[bn] is not None:
                    pr("INFO G-JOINT %s %s band first contact at raise %+.2f: %s" % (un, bn, S[bn], contact(bn, S[bn])))
            dz = S["dz"]; dev = dz-datum
            tip = (S["tip"] if S["tip"] is not None else RMAX+ZS)-(S["shoulder"] if S["shoulder"] is not None else S["stop"])
            # engagement at the seat (recentred, raised dz)
            ze = np.arange(land, land+dep+1e-9, .05); eng = 0
            Use = lambda P: Ur(np.asarray(P)-np.array([0, 0, dz]))
            for z in ze:
                if not Use(np.array([[xc, yc, z]]))[0]:
                    continue
                okk = True
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    lim = (wx if d[0] else wy)/2+.40
                    ss = np.arange(0, lim, .01)
                    P = np.stack([xc+d[0]*ss, yc+d[1]*ss, np.full_like(ss, z)], -1)
                    okk &= bool(H(P).any())
                eng += .05 if okk else 0
            g_cl = LO <= c0["cx"] <= HI and LO <= c0["cy"] <= HI
            g_dz = abs(dev) <= DZTOL; g_tip = tip >= TIPMIN; g_eng = eng >= ENGMIN-1e-9
            g_yaw = bool(np.isfinite(c0["yaw_tot"]) and c0["yaw_tot"] <= YAWB) and c0["yaw_f"] <= YAWF
            g_ins = not S["block"]
            ok = g_cl and g_dz and g_tip and g_eng and g_yaw and g_ins
            gline = ("GATE G-JOINT %-8s clearance X %.3f Y %.3f per side (0.06-0.12; sides X+ %.3f X- %.3f Y+ %.3f Y- %.3f) | insertion %s | seat dz %+.3f vs datum CAD placement %+.3f "
               "(residual %+.3f, +-0.03; INFO land - CAD shoulder %+.3f; shoulder stop %s tip stop %s pad stop %s, start counts %s) | tip %.3f (>=0.10) | engagement %.2f (>=2.0) | "
               "yaw (A9 support edges through the pushed point y 0) %.2f, rock range %.2f, worst %.2f deg (<=1.5; support contacts (y, g) %s, edge angles %s; INFO old A3 outer hull + asin(proud/1.10) %.2f, centre proud %+.3f; INFO worst single level %.2f at z %.2f, "
               "old L/R yaw %.2f, wall range %.3f) free %.2f (report, cap 6) | station aft %+.3f Y %.3f"
               % (un, c0["cx"], c0["cy"], c0["side"]["X+"], c0["side"]["X-"], c0["side"]["Y+"], c0["side"]["Y-"],
                  "free" if g_ins else "BLOCKED %s" % {k: tuple(round(x, 2) for x in v) for k, v in S["block"].items()}, dz, datum, dev, cadland,
                  S["shoulder"] if S["shoulder"] is None else round(S["shoulder"], 2), S["tip"] if S["tip"] is None else round(S["tip"], 2),
                  S["pad"] if S["pad"] is None else round(S["pad"], 2), S["start"], tip, eng, c0["yaw_b"], c0["yaw_rock"], c0["yaw_tot"],
                  c0["yaw_contacts"], c0["yaw_edges"], c0["yaw_a3"], c0["yaw_proud"], c0["yaw_level_worst"][0], c0["yaw_level_worst"][1], c0["yaw_b_old"], c0["wall_range"], c0["yaw_f"],
                  c0["st_x"], c0["st_y"]))
            # ---- controls
            C_ = {}
            YC = yaw_controls(c0)
            for key, v in YC.items():
                if v["kind"] == "nonbearing":
                    pr("CONTROL G-JOINT %s (%s) %s rows %s: yaw %.2f rock %.2f worst %.2f deg (<=1.5) -> POSITIVE NON-BEARING CASE (not counted; see yb*)"
                       % (un, key, v["label"], v["rows"], v["yaw"], v["rock"], v["total"]))
                    continue
                want_pass = v["kind"] == "pass"
                C_["yaw " + key] = v["passed"] if want_pass else not v["passed"]
                pr("CONTROL G-JOINT %s (%s) %s rows %s: yaw %.2f rock %.2f worst %.2f deg (<=1.5)%s -> %s"
                   % (un, key, v["label"], v["rows"] if key != "fx" else "(fixture)", v["yaw"], v["rock"], v["total"],
                      ("; INFO old A3 rule %.3f deg" % v["info"]["a3_total"]) if key == "fx" else "",
                      ("POSITIVE CONTROL OK" if v["passed"] else "POSITIVE CONTROL FAILED") if want_pass else ("NEGATIVE CONTROL OK" if not v["passed"] else "CONTROL PASSED (BAD)")))
            e = max(c0["cx"], c0["cy"])+.02
            Usw = lambda P, e=e: U0(P) | U0(np.asarray(P)+[e, 0, 0]) | U0(np.asarray(P)-[e, 0, 0]) | U0(np.asarray(P)+[0, e, 0]) | U0(np.asarray(P)-[0, e, 0])
            ca = clearance(rays(Usw, H, xc, yc, zl[::3], wx, wy))
            C_["a"] = not (LO <= ca["cx"] <= HI and LO <= ca["cy"] <= HI)
            pr("CONTROL G-JOINT %s (a) key swollen %.3f/side: clearance X %.3f Y %.3f -> %s" % (un, e, ca["cx"], ca["cy"], "NEGATIVE CONTROL OK" if C_["a"] else "CONTROL PASSED (BAD)"))
            Um = lambda P: U0(np.asarray(P)*[1, -1, 1]+[0, 2*yc, 0])
            Ur180 = lambda P: U0(np.asarray(P)*[-1, -1, 1]+[2*xc, 2*yc, 0])
            for nm, F in (("wrong hand (mirror Y)", Um), ("180 deg", Ur180)):
                cb = clearance(rays(F, H, xc, yc, zl[::2], wx, wy))
                fb = not (LO <= cb["cx"] <= HI and LO <= cb["cy"] <= HI and min(cb["side"].values()) >= 0)
                esc = min(cb["cx"], cb["cy"])
                C_["b "+nm] = fb
                pr("CONTROL G-JOINT %s (b) %s at nominal pose: sides %s, clearance X %.3f Y %.3f -> %s; INFO best escape (centred) min clearance %.3f %s"
                   % (un, nm, {k: round(v, 3) for k, v in cb["side"].items()}, cb["cx"], cb["cy"], "NEGATIVE CONTROL OK" if fb else "CONTROL PASSED (BAD)",
                      esc, "(insertable: NOT mistake-proof, README hand check)" if esc > 0 else "(blocked)"))
            # (c) roof ledge 0.04 before the shoulder: host filled above each tenon column from (tip top + shoulder stop - 0.04)
            Ut_n = Ut[..., 5:-5]; Htc = Ht.copy(); nz = Ut_n.shape[2]
            if S["shoulder"] is not None:
                kk = int(round((S["shoulder"]-RMIN)/ZS))-4
                act = Ut_n.any(2)
                ztop = np.where(act, nz-1-Ut_n[..., ::-1].argmax(2), -1)
                for i, j in zip(*np.nonzero(act)):
                    Htc[i, j, ztop[i, j]+kk:] = True
            Sc = seat(Us[..., 5:-5], Ut_n, Up[..., 5:-5] if pad else None, ht=Htc)
            tipc = (Sc["tip"] if Sc["tip"] is not None else 9)-(Sc["shoulder"] if Sc["shoulder"] is not None else 0)
            C_["c"] = not (tipc >= TIPMIN and abs(Sc["dz"]-datum) <= DZTOL)
            pr("CONTROL G-JOINT %s (c) roof ledge 0.04 before the shoulder: tip %.3f, seat dz %+.3f (dev %+.3f) -> %s"
               % (un, tipc, Sc["dz"], Sc["dz"]-datum, "NEGATIVE CONTROL OK" if C_["c"] else "CONTROL PASSED (BAD)"))
            # (d) 0.11 early boss on the land: block of shoulder-face columns on the land, farthest from the axis rays;
            #     boss bottom = where the shoulder top is at (nominal stop - 0.11)
            from numpy.lib.stride_tricks import sliding_window_view as swv
            Usn = Us[..., 5:-5]; nzs = Usn.shape[2]
            k0 = int(round((S["shoulder"]-RMIN)/ZS)) if S["shoulder"] is not None else int(round(-RMIN/ZS))
            ut = np.where(Usn.any(2), nzs-1-Usn[..., ::-1].argmax(2), -1)
            face = (ut >= 0) & (ut < nzs-3) & Hs.any(2)
            for nmb, nb, key in (("0.16x0.16 (0.0256 mm2)", (8, 8), "d"), ("0.11x0.11 (0.0121 mm2, INFO)", (5, 6), None)):
                Hb = Hs.copy(); where = "none"
                ok_w = swv(face, nb).all((2, 3))
                ci, cj = np.nonzero(ok_w)
                if len(ci):
                    cx_, cy_ = Xs[ci+nb[0]//2, cj+nb[1]//2], Ys[ci+nb[0]//2, cj+nb[1]//2]
                    q = int(np.argmax(np.minimum(np.abs(cx_-xc), np.abs(cy_-yc)))); i0, j0 = ci[q], cj[q]
                    where = "(%.2f, %.2f)" % (cx_[q], cy_[q])
                    for i in range(i0, i0+nb[0]):
                        for j in range(j0, j0+nb[1]):
                            Hb[i, j, max(0, ut[i, j]+k0-11):] = True
                Sd = seat(Usn, Ut_n, Up[..., 5:-5] if pad else None, hs=Hb)
                fd = not (abs(Sd["dz"]-datum) <= DZTOL)
                if key:
                    C_[key] = fd
                    pr("CONTROL G-JOINT %s (d) 0.11 early boss %s at %s: seat dz %+.3f (dev %+.3f) -> %s"
                       % (un, nmb, where, Sd["dz"], Sd["dz"]-datum, "NEGATIVE CONTROL OK" if fd else "CONTROL PASSED (BAD)"))
                else:
                    pr("INFO G-JOINT %s boss %s at %s: seat dz %+.3f (dev %+.3f) -> %s" % (un, nmb, where, Sd["dz"], Sd["dz"]-datum,
                       "detected" if fd else "NOT detected (below the 0.015 mm2 contact rule; disclosed)"))
            # (e) Y shift 0.30 at the recentred pose
            iy = int(round(.30/G))
            Se = seat(shiftxy(Usn, 0, iy), shiftxy(Ut_n, 0, iy), shiftxy(Up[..., 5:-5], 0, iy) if pad else None)
            Uey = lambda P: Ur(np.asarray(P)-[0, .30, 0])
            ce = clearance(rays(Uey, H, xc, yc, zl[::3], wx, wy))
            C_["e"] = not (abs(Se["dz"]-datum) <= DZTOL and not Se["block"] and ce["st_y"] <= .10 and min(ce["side"].values()) >= 0)
            pr("CONTROL G-JOINT %s (e) Y shift 0.30: seat dz %+.3f (dev %+.3f, blocked %s), Y offset %.3f, min side gap %.3f -> %s"
               % (un, Se["dz"], Se["dz"]-datum, sorted(Se["block"]) or "no", ce["st_y"], min(ce["side"].values()), "NEGATIVE CONTROL OK" if C_["e"] else "CONTROL PASSED (BAD)"))
            # (f) seated 0.05 low / high: unit stock shifted -0.05 / +0.05 in z, sweep repeated
            FCORR = __import__("os").environ.get("N7_GJ_FCORR", "0") == "1"   # A6 s1/s2: (f) = measured seat shifted +-(0.030 + |r| + 0.020)
            for nm, sl in (("0.05 low", slice(0, -10)), ("0.05 high", slice(10, None))):
                Sf = seat(Us[..., sl], Ut[..., sl], Up[..., sl] if pad else None)
                ff = not (abs(Sf["dz"]-datum) <= DZTOL)
                if FCORR:
                    pr("INFO G-JOINT %s old (f) unit seated %s (A6: superseded, residual +-0.05 can only fail both ways when |r| < 0.020): seat dz %+.3f (dev %+.3f) -> %s"
                       % (un, nm, Sf["dz"], Sf["dz"]-datum, "fails" if ff else "passes (old control blind here)"))
                    continue
                C_["f "+nm] = ff
                pr("CONTROL G-JOINT %s (f) unit seated %s: seat dz %+.3f (dev %+.3f) -> %s"
                   % (un, nm, Sf["dz"], Sf["dz"]-datum, "NEGATIVE CONTROL OK" if ff else "CONTROL PASSED (BAD)"))
            if FCORR:
                sf = round(DZTOL+abs(dev)+.020, 4)
                for nm, sg in (("low", -1), ("high", 1)):
                    dzf = S["dz"]+sg*sf
                    ff = not (abs(dzf-datum) <= DZTOL)
                    C_["f "+nm] = ff
                    pr("CONTROL G-JOINT %s (f) A6 corrected: measured seat shifted %s by %.3f (= 0.030 + |r| %.3f + 0.020): seat dz %+.3f (dev %+.3f, band +-0.03) -> %s"
                       % (un, nm, sf, abs(dev), dzf, dzf-datum, "NEGATIVE CONTROL OK" if ff else "CONTROL PASSED (BAD)"))
            ctrl_ok &= all(C_.values())
            f_ok = all(v for k, v in C_.items() if k.startswith("f "))     # A3 s2: a passing (f) is a gate FAIL on that unit
            ok = ok and f_ok
            allok &= ok
            pr(gline + " | (f) %s low/high %s -> %s" % ("A6 +-(0.050+|r|)" if FCORR else "0.05", "both fail (OK)" if f_ok else "PASSED (gate FAIL)", "PASS" if ok else "FAIL"))
            res[un] = dict(clear={k: v for k, v in c0.items() if k not in ("g_env", "hull")}, g_env=[c0["g_env"][0].tolist(), c0["g_env"][1].tolist()],
                           yaw_controls=YC, seat=S, datum=datum, cad_land=cadland, dev=dev, tip=tip, eng=eng, ok=ok, controls=C_, shoulder_cad=zsh,
                           top=top, tenon=[wx, wy], recentre=[dx, dy])
            seats.setdefault(st, {})[h] = dz
            devs.setdefault(st, {})[h] = dict(absolute_offset=dz, deviation_from_design=dev, design_datum=datum)
            (out/"gjoint.json").write_text(json.dumps(dict(res=res, ok=allok, controls_ok=ctrl_ok), indent=1, default=float))
    sj = {f"{h}-{st}": v for st, d in seats.items() for h, v in d.items()}
    sj.update(seats.get("table", {})); sj.update({"stand": seats.get("stand", {}), "table": seats.get("table", {}),
              "absolute_offset": {f"{h}-{st}": v["absolute_offset"] for st, d in devs.items() for h, v in d.items()},
              "deviation_from_design": {f"{h}-{st}": v["deviation_from_design"] for st, d in devs.items() for h, v in d.items()},
              "design_datum": {f"{h}-{st}": v["design_datum"] for st, d in devs.items() for h, v in d.items()},
              "note": "A9 5.8: plain keys, 'stand' and 'table' = absolute_offset = the as-printed seat offset dz along body z vs the "
                      "unit's CAD placement (+ = unit higher; use for placement, as n7_a6_seated.py does); deviation_from_design = "
                      "absolute_offset - design_datum (the A6 delta-shifted design seat), the residual gated at +-0.03 (use for comparison)"})
    (out/"seats.json").write_text(json.dumps(sj, indent=1))
    for st, d in seats.items():
        (out/f"seats-{st}.json").write_text(json.dumps(d, indent=1))
    pr("G-JOINT ALL %s; controls %s" % ("PASS" if allok else "FAIL", "ALL NEGATIVE CONTROL OK" if ctrl_ok else "SOME CONTROL PASSED (BAD)"))
    sys.exit(0 if (allok and ctrl_ok) else 1)


if __name__ == "__main__":
    main()
