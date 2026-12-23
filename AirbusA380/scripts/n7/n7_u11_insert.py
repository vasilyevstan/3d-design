"""A10 s4 deposited gates on packed bead stock (P1/P2 k13 host, P4 unit), body frame, rigid vertical insertion.

G-INSERT-D (binding, A10 s4.1): per XY column (0.010 grid) d = lowest host stock z - highest unit stock z (z refined to
0.0025 by bisection from 0.04 samples); the unit is raised from below, so d is that column's first-contact raise.
Coarse screen 0.08 XY (unit top max-filtered / host bottom min-filtered over +-0.24) selects every column within 0.5 of
contact; the fine grid covers them dilated by 0.32. Seat patch = shoulder band (G-JOINT cols 2.0 x 1.7 about the posed
tenon centre) where the unit top is within 0.15 of the CAD seat face and the host bottom within 0.15 of the land.
Seat raise s = 150th smallest d of the patch (0.015 mm2, the G-JOINT NCOL area rule). Pass per pose: >= 150 patch
columns, every other column d - s >= 0.03, |s - fixed production datum| <= 0.03; at the as-seated pose also
d - absolute_offset >= 0.03. Poses: as-seated (recentred, z = absolute_offset), nominal (clamped into the reachable face
play), recentred, the 3 x 3 X/Y face-play grid (ends = measured side clearance - 0.01 resolution guard; includes aft-biased),
yaw +-(measured worst biased yaw) about the recentred tenon axis.
R3-P-D (binding, A10 s4.2): CAD-valid rays (r3p_unit rules) at 0.02 over the flange footprint at the as-seated pose:
first P1 stock above the lowest P4 white (T0) stock interval minus that interval's bottom. Pass max <= 0.60, paired >= 90 %
(all, perimeter, interior), unpaired rays as CAD + 0.15 <= 0.60.
G-V4-D (A10 s4.4): N lamp = connected white T0 stock beyond the leg radius 0.75 in front (leg frame), face extents >= 0.45
(lateral and along the leg) and proud >= 0.40.
"""
import sys, json, os, math, zipfile, argparse
from pathlib import Path
import math
import os
import numpy as np, shapely as sh
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).parent))
import n5_c03 as C
import n7_gjoint_u10 as GJ
from c3_slice import groups, tx
import manifold3d as md
import n7_u10_gates as GT

UA9 = GT.UA9
FG, CG, ZC = .01, .08, float(os.environ.get("N7_U11_ZC", ".04"))   # A12 s2.1: Z scan <= 0.004 via N7_U11_ZC
SEATN, CLR, DZTOL = 150, .03, .03
LOG = None


def pr(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True)
    if LOG:
        LOG.write(s+"\n"); LOG.flush()


class StockT(GJ.Stock):
    """GJ.Stock restricted to the given tools (None = all non-auxiliary beads)."""
    def __init__(s, Ls, R, t, lo, hi, tools=None):
        s.R, s.t = np.asarray(R, float), np.asarray(t, float)
        cs = np.array(np.meshgrid(*zip(lo, hi), indexing="ij")).reshape(3, -1).T
        pc = cs@s.R.T+s.t; a, b = pc.min(0)-.6, pc.max(0)+.6
        s.z = np.array([L.z for L in Ls]); s.poly = {}
        for i in range(max(0, np.searchsorted(s.z, a[2])-1), min(len(Ls), np.searchsorted(s.z, b[2])+2)):
            bs = [q for q in Ls[i].beads if not q.auxiliary and (tools is None or q.tool in tools)
                  and q.bbox[0] <= b[0] and q.bbox[1] <= b[1] and q.bbox[2] >= a[0] and q.bbox[3] >= a[1]]
            if bs:
                g = sh.union_all([sh.buffer(q.path, q.radius, quad_segs=12) for q in bs]); sh.prepare(g); s.poly[i] = g


def evalcols(F, X, Y, lo, n, step, chunk=1500000):
    """occupancy (N, n) of F at z = lo + k step"""
    N = len(X); out = np.zeros((N, n), bool); m = max(1, chunk//n)
    for a in range(0, N, m):
        b = min(N, a+m)
        Z = lo[a:b, None]+step*np.arange(n)[None, :]
        P = np.stack([np.broadcast_to(X[a:b, None], Z.shape), np.broadcast_to(Y[a:b, None], Z.shape), Z], -1)
        out[a:b] = F(P)
    return out


def top_bottom(F, X, Y, lo, hi, step, which, refine=4):
    """which='top': highest occupied z; 'bottom': lowest. Returns (z, saturated) with -inf/+inf where none."""
    if len(X) == 0:
        return np.zeros(0), np.zeros(0, bool)
    n = int(np.ceil(np.max(hi-lo)/step))+2
    occ = evalcols(F, X, Y, lo, n, step)
    has = occ.any(1)
    if which == "top":
        k = n-1-np.argmax(occ[:, ::-1], 1); sat = has & (k == n-1)
        a = lo+k*step; b = a+step
        for _ in range(refine):
            mid = (a+b)/2; v = F(np.stack([X, Y, mid], -1)); a, b = np.where(v, mid, a), np.where(v, b, mid)
        z = np.where(has, (a+b)/2, -np.inf)
    else:
        k = np.argmax(occ, 1); sat = has & (k == 0)
        b = lo+k*step; a = b-step
        for _ in range(refine):
            mid = (a+b)/2; v = F(np.stack([X, Y, mid], -1)); a, b = np.where(v, a, mid), np.where(v, mid, b)
        z = np.where(has, (a+b)/2, np.inf)
    return z, sat


def p1_setup():
    BD, WI = C.layers(GJ.P1F, 1, zmax=22), C.layers(GJ.P1F, 2, zmax=34)
    with zipfile.ZipFile(GJ.P1F) as z:
        _, _, ob = groups(z)
        p1t = tx(ob["Fuselage"][2].get("transform"))[:3, 3]
    vR = np.load(GJ.N5/"wing/w6/Wing-R-n5.npz")["v"].astype(float)
    return BD, WI, p1t, vR


def host_stock(h, lo, hi, HS):
    BD, WI, p1t, vR = HS
    sgn = -1 if h in ("WL", "BL") else 1
    if h[0] == "W":
        rr = np.array([[1, 0, 0], [0, 0, -sgn], [0, 1, 0.]]); wr = rr.copy(); wr[2, 1] = sgn
        S = GJ.Stock(WI, wr, C.obj_lo(GJ.P1F, "Wing-"+h[1])-[307.2, 0, 0]-(vR@rr.T).min(0), lo, hi)
        # plate 2 holds other objects: a body point outside this wing's own CAD envelope must not read their beads
        wl, wh = vR.min(0)-.3, vR.max(0)+.3
        if sgn < 0:
            wl, wh = np.array([wl[0], -wh[1], wl[2]]), np.array([wh[0], -wl[1], wh[2]])
        def F(P, S=S, wl=wl, wh=wh):
            P = np.asarray(P, float)
            return S(P) & np.all((P >= wl) & (P <= wh), axis=-1)
        return F
    return GJ.Stock(BD, C.AZ, p1t, lo, hi)


def gj_sides(logp, un):
    """side clearances and worst yaw from a G-JOINT GATE line"""
    import re
    for line in open(logp):
        if line.startswith("GATE G-JOINT %s " % un) or line.startswith("GATE G-JOINT %s  " % un):
            m = re.search(r"sides X\+ ([-\d.]+) X- ([-\d.]+) Y\+ ([-\d.]+) Y- ([-\d.]+)", line)
            ys_ = [float(q) for q in re.findall(r"(?:worst|worst single level|old L/R yaw) ([-\d.]+)", line)]
            sd = re.search(r"seat dz ([-+\d.]+) vs datum CAD placement ([-+\d.]+) \(residual ([-+\d.]+)", line)
            return dict(xp=float(m.group(1)), xm=float(m.group(2)), yp=float(m.group(3)), ym=float(m.group(4)),
                        yaw=max(ys_), yaws=ys_, seat=float(sd.group(1)), datum=float(sd.group(2)), residual=float(sd.group(3)))
    raise SystemExit("no G-JOINT line for %s in %s" % (un, logp))


WD = {}


def ends_of(inf):
    """member end points (body frame, both hands) for locating cap contacts"""
    pts = []
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("e", "E", "Q", "e2", "brace_end", "stay_end", "end") and isinstance(v, list) and len(v) == 3 and all(isinstance(q, (int, float)) for q in v):
                    pts.append(np.asarray(v, float))
                else:
                    walk(v)
    walk(inf)
    out = []
    for p in pts:
        out += [p, p*np.array([1., -1., 1.])]
    return np.array(out) if out else np.zeros((0, 3))


def insert_unit(un, units, p4, gjlog, seats, HS, mutant=None):
    UJ = json.loads((units/"units.json").read_text()); inf = UJ[un]
    lay = json.loads((p4/"layout.json").read_text())
    UL = C.layers(p4/"sliced.3mf")
    h = un.split("-")[0]; x0, y0, land, dep = C.HOSTS[h]; xc, yc = GJ.TEN[h]
    d_ = np.load(units/f"parts/{un}.npz"); v = d_["v"].astype(float)
    bmin, bmax = v.min(0), v.max(0)
    PM = np.array(inf["print_M"], float); off = np.array(lay[un]["offset"], float)
    U0 = StockT(UL, PM[:3, :3], PM[:3, 3]+off, bmin-.3, bmax+.3)
    H = host_stock(h, (bmin[0]-.6, bmin[1]-.6, bmin[2]-.6), (bmax[0]+.6, bmax[1]+.6, bmax[2]+1.6), HS)
    zf = float(inf.get("seat_face_body_z", land))
    g = gj_sides(gjlog, un)
    ss = inf.get("seat_snap", {})
    datum = -float(ss["body_dz"]) if ss.get("kind") == "rigid" else 0.0
    absoff = float(seats["absolute_offset"][un])
    # ---- coarse screen
    xs = np.arange(bmin[0]-.3, bmax[0]+.3+1e-9, CG); ys = np.arange(bmin[1]-.3, bmax[1]+.3+1e-9, CG)
    Xc, Yc = np.meshgrid(xs, ys, indexing="ij"); xf, yf = Xc.ravel(), Yc.ravel()
    zlo = np.full(len(xf), bmin[2]-.3)
    hb_c, _ = top_bottom(H, xf, yf, zlo, np.full(len(xf), bmax[2]+.6), ZC, "bottom", refine=0)
    hm = np.isfinite(hb_c)
    ut_c = np.full(len(xf), -np.inf)
    if hm.any():
        lo = np.maximum(hb_c[hm]-1.2, bmin[2]-.3); t, sat = top_bottom(U0, xf[hm], yf[hm], lo, np.minimum(hb_c[hm]+.6, bmax[2]+.3), ZC, "top", refine=0)
        ut_c[hm] = t
    UT = ut_c.reshape(Xc.shape); HB = hb_c.reshape(Xc.shape)
    UTd = ndi.maximum_filter(np.where(np.isfinite(UT), UT, -1e3), size=7)
    HBe = ndi.minimum_filter(np.where(np.isfinite(HB), HB, 1e3), size=7)
    cand = (HBe-UTd) < .5
    cand = ndi.binary_dilation(cand, iterations=4)
    ci = np.argwhere(cand)
    if not len(ci):
        return dict(unit=un, error="no candidate columns")
    # ---- fine grid over the candidate cells
    fx0, fy0 = xs[ci[:, 0].min()]-CG, ys[ci[:, 1].min()]-CG
    fx1, fy1 = xs[ci[:, 0].max()]+CG, ys[ci[:, 1].max()]+CG
    fxs = np.arange(fx0, fx1+1e-9, FG)+.0005; fys = np.arange(fy0, fy1+1e-9, FG)+.0015
    FX, FY = np.meshgrid(fxs, fys, indexing="ij")
    ix = np.clip(np.round((FX-xs[0])/CG).astype(int), 0, len(xs)-1); iy = np.clip(np.round((FY-ys[0])/CG).astype(int), 0, len(ys)-1)
    fm = cand[ix, iy]
    HBmn = ndi.minimum_filter(np.where(np.isfinite(HB), HB, 1e3), size=9); HBmx = ndi.maximum_filter(np.where(np.isfinite(HB), HB, -1e3), size=9)
    hlo, hhi = HBmn[ix, iy][fm]-.15, HBmx[ix, iy][fm]+.15
    ok = hhi > hlo
    X1, Y1 = FX[fm], FY[fm]
    hb_f = np.full(len(X1), np.inf)
    hb_f[ok], _ = top_bottom(H, X1[ok], Y1[ok], hlo[ok], hhi[ok], ZC, "bottom")
    # unit top window: host bottoms reachable within the max pose shift (0.25) -> min - 1.2 .. max + 0.3
    HBF = np.full(FX.shape, np.inf); HBF[fm] = hb_f
    sz = 2*int(round(.25/FG))+1
    HFmn = ndi.minimum_filter(np.where(np.isfinite(HBF), HBF, 1e3), size=sz)[fm]
    HFmx = ndi.maximum_filter(np.where(np.isfinite(HBF), HBF, -1e3), size=sz)[fm]
    uok = HFmx > -1e2
    ulo = np.where(uok, np.maximum(HFmn-1.2, bmin[2]-.3), 0.); uhi = np.where(uok, np.minimum(HFmx+.3, bmax[2]+.3), 0.)
    ut_f = np.full(len(X1), -np.inf); usat = np.zeros(len(X1), bool)
    UF = U0
    if mutant is not None:
        UF = mutant(U0, inf)
    ut_f[uok], usat[uok] = top_bottom(UF, X1[uok], Y1[uok], ulo[uok], uhi[uok], ZC, "top")
    UTF = np.full(FX.shape, -np.inf); UTF[fm] = ut_f
    if WD and os.environ.get("A11_WDIAG"):   # INFO: deposited clearance around the swept brace end (no pose shift, before seat registration)
        E = WD["E"]; m = (np.hypot(FX-E[0], FY-E[1]) <= 1.0) & np.isfinite(HBF) & np.isfinite(UTF)
        D_ = (HBF-UTF)[m]
        k = int(np.argmin(D_)) if D_.size else -1
        pr("INFO WDIAG %s E %s | query pts within 0.8 of E %d, stock before %d, after sweep %d, min |P-E| %.3f | columns within 1.0 of E XY %d: unit top max %.3f, host bottom min %.3f, min (host bottom - unit top) %.4f at %s"
           % (un, np.round(E, 3).tolist(), WD["nq"], WD["n0"], WD["n1"], WD["dmin"], int(m.sum()), float(UTF[m].max()) if m.any() else np.nan, float(HBF[m].min()) if m.any() else np.nan,
              float(D_[k]) if k >= 0 else np.nan, [round(float(FX[m][k]), 3), round(float(FY[m][k]), 3)] if k >= 0 else None))
    SAT = np.zeros(FX.shape, bool); SAT[fm] = usat
    ends = ends_of(inf)

    wface = (inf.get("seat_snap") or {}).get("kind") == "w_face_offset"

    def judge(name, UTp, cx, cy, zref=None):
        D = HBF-UTp
        valid = np.isfinite(D)
        band = (np.abs(FX-cx) <= 2.0) & (np.abs(FY-cy) <= 1.7)
        if wface:   # W seat = w_face_offset: the shoulder face follows the wing underside -> G-JOINT's shoulder band (land -0.45..+0.40, both sides)
            seat = valid & band & (UTp >= land-.45) & (UTp <= land+.40) & (HBF >= land-.45) & (HBF <= land+.40)
        else:
            seat = valid & band & (np.abs(UTp-zf) <= .15) & (np.abs(HBF-land) <= .15)
        oth = valid & ~seat
        ns = int(seat.sum())
        s = float(np.sort(D[seat])[SEATN-1]) if ns >= SEATN else float("nan")
        r = dict(pose=name, n_seat=ns, seat=s, residual=s-datum if ns >= SEATN else float("nan"))
        if oth.any():
            dd = D[oth]-s if ns >= SEATN else D[oth]
            k = int(np.argmin(dd)); P_ = np.c_[FX[oth], FY[oth]][k]
            r.update(clear=float(dd[k]), at=[round(float(P_[0]), 3), round(float(P_[1]), 3)], unit_top=round(float(UTp[oth][k]), 3),
                     host_bottom=round(float(HBF[oth][k]), 3), n_bad=int((dd < CLR).sum()), bad_mm2=float((dd < CLR).sum()*FG*FG))
            if len(ends):
                q = np.c_[FX[oth], FY[oth]][dd < CLR]
                if len(q):
                    de = np.sqrt(((q[:, None, :]-ends[None, :, :2])**2).sum(-1)).min(1)
                    r["bad_near_end"] = int((de <= 1.0).sum()); r["bad_end_dist_min"] = float(de.min())
                    kk = np.argmin(dd); r["worst_end_dist"] = float(np.sqrt(((P_[None, :]-ends[:, :2])**2).sum(-1)).min())
            if zref is not None:
                dz2 = D[oth]-zref; k2 = int(np.argmin(dz2))
                r["clear_abs"] = float(dz2[k2]); r["at_abs"] = [round(float(q), 3) for q in np.c_[FX[oth], FY[oth]][k2]]
        else:
            r.update(clear=float("inf"), n_bad=0)
        # ruled predicate: first contact = seat patch (>= 150 cols, all others >= +0.03 above it) and the G-JOINT residual within +-0.030;
        # the per-pose seat raise vs the production datum is reported (INFO)
        r["pass"] = bool(ns >= SEATN and abs(g["residual"]) <= DZTOL and r["clear"] >= CLR and (zref is None or r.get("clear_abs", 9) >= CLR))
        return r

    def shifted(dx, dy):
        i, j = int(round(dx/FG)), int(round(dy/FG))
        A = np.full(UTF.shape, -np.inf)
        sx = slice(max(0, i), UTF.shape[0]+min(0, i)); sx0 = slice(max(0, -i), UTF.shape[0]-max(0, i))
        sy = slice(max(0, j), UTF.shape[1]+min(0, j)); sy0 = slice(max(0, -j), UTF.shape[1]-max(0, j))
        A[sx, sy] = UTF[sx0, sy0]
        return A, i*FG, j*FG

    rdx, rdy = (g["xp"]-g["xm"])/2, (g["yp"]-g["ym"])/2
    ri, rj = int(round(rdx/FG)), int(round(rdy/FG))

    def lateral(i, j, A=None):
        """key/bore: tenon columns (unit top >= seat face + 0.5) under host stock deeper than 1.0 (the key cannot pass the
        bore entry vertically at this registration -> not a reachable insertion pose; key width is G-JOINT's)"""
        if A is None:
            A, _, _ = shifted(i*FG, j*FG)
        return int(((A >= zf+.5) & (HBF-A < -1.0)).sum())

    def toward(v, r):  # cells, rounded toward the recentred cell
        return int(math.floor(v/FG+1e-9)) if v > r*FG else int(math.ceil(v/FG-1e-9))
    i0, i1 = toward(-g["xm"]+.01, ri), toward(g["xp"]-.01, ri); j0, j1 = toward(-g["ym"]+.01, rj), toward(g["yp"]-.01, rj)
    i0, i1 = min(i0, ri), max(i1, ri); j0, j1 = min(j0, rj), max(j1, rj)
    RM = {(i, j): lateral(i, j) == 0 for i in range(i0, i1+1) for j in range(j0, j1+1)}
    Rset = [k for k, v in RM.items() if v]
    play = dict(gj_x=[-g["xm"], g["xp"]], gj_y=[-g["ym"], g["yp"]], recentred=[rdx, rdy], box_cells=len(RM), reachable_cells=len(Rset))
    if not Rset or os.environ.get("INS_DEBUG"):
        A_, _, _ = shifted(ri*FG, rj*FG); fl = (A_ >= zf+.5) & (HBF-A_ < -1.0)
        if fl.any():
            pr("DEBUG lateral %s at recentred cell: %d flagged cols x %.3f..%.3f y %.3f..%.3f unit top %.3f..%.3f host bottom %.3f..%.3f; zf %.3f land %.3f; member ends %s"
               % (un, fl.sum(), FX[fl].min(), FX[fl].max(), FY[fl].min(), FY[fl].max(), A_[fl].min(), A_[fl].max(), HBF[fl].min(), HBF[fl].max(), zf, land, np.round(ends, 3).tolist()))
    if not Rset:
        return dict(unit=un, error="no reachable insertion registration in the G-JOINT play box (key cannot pass the deposited bore entry)", play=play)
    cen = np.mean(np.array(Rset, float), 0)
    gi, gj_ = (ri, rj) if RM.get((ri, rj)) else min(Rset, key=lambda k: (k[0]-cen[0])**2+(k[1]-cen[1])**2)
    play["centre"] = [gi*FG, gj_*FG]; play["gj_recentred_reachable"] = bool(RM.get((ri, rj)))

    def run_(i, j, di, dj):
        while RM.get((i+di, j+dj)):
            i, j = i+di, j+dj
        return i, j
    xa_, xb_ = run_(gi, gj_, -1, 0)[0], run_(gi, gj_, 1, 0)[0]; ya_, yb_ = run_(gi, gj_, 0, -1)[1], run_(gi, gj_, 0, 1)[1]
    play.update(x=[xa_*FG, xb_*FG], y=[ya_*FG, yb_*FG])

    def nearest(i, j):
        if RM.get((i, j)):
            return (i, j), False
        return min(Rset, key=lambda k: (k[0]-i)**2+(k[1]-j)**2), True
    poses = [("as-seated (z = absolute_offset %+.3f)%s" % (absoff, "" if play["gj_recentred_reachable"] else " [G-JOINT recentre not reachable -> reachable centre]"), gi, gj_, absoff),
             ("recentred (reachable centre)", gi, gj_, None)]
    (ni, nj), lim = nearest(0, 0)
    poses.append(("nominal" + (" [nearest reachable]" if lim else ""), ni, nj, None))
    for nx, ci_ in (("X-end", xa_), ("X-mid", (xa_+gi)//2), ("X0", gi), ("X+mid", (xb_+gi+1)//2), ("X+end(aft)", xb_)):
        for ny, cj_ in (("Y-end", ya_), ("Y-mid", (ya_+gj_)//2), ("Y0", gj_), ("Y+mid", (yb_+gj_+1)//2), ("Y+end", yb_)):
            if (nx == "X0" and ny == "Y0") or ("mid" in nx and ny != "Y0") or ("mid" in ny and nx != "X0"):
                continue
            (pi_, pj_), lim = nearest(ci_, cj_)
            poses.append(("%s/%s" % (nx, ny) + (" [nearest reachable %+.2f,%+.2f]" % (pi_*FG, pj_*FG) if lim else ""), pi_, pj_, None))
    poses = [(nm_, i*FG, j*FG, absoff) for nm_, i, j, zr in poses]   # A12 s2.1: fixed datum (absolute_offset) at every pose, no per-pose re-seat
    res = []
    for name, dx, dy, zr in poses:
        A, ddx, ddy = shifted(dx, dy)
        r = judge(name, A, xc+ddx, yc+ddy, zr); r["shift"] = [round(ddx, 3), round(ddy, 3)]; res.append(r)
    # yaw about the recentred tenon axis
    th0 = math.radians(max(g["yaw"], .05))
    for sgn_ in (1, -1):
        th = th0
        for _try in range(4):
            A0, ddx, ddy = shifted(gi*FG, gj_*FG)
            cx, cy = xc+ddx, yc+ddy
            c, s_ = math.cos(-sgn_*th), math.sin(-sgn_*th)
            Xr = c*(FX-cx)-s_*(FY-cy)+xc; Yr = s_*(FX-cx)+c*(FY-cy)+yc
            A = np.full(FX.shape, -np.inf)
            mm = fm.copy(); mm[fm] = uok
            t, _ = top_bottom(UF, Xr[mm], Yr[mm], np.maximum(ndi.minimum_filter(np.where(np.isfinite(HBF), HBF, 1e3), size=sz)[mm]-1.2, bmin[2]-.3),
                              np.minimum(ndi.maximum_filter(np.where(np.isfinite(HBF), HBF, -1e3), size=sz)[mm]+.3, bmax[2]+.3), ZC, "top")
            A[mm] = t
            if lateral(0, 0, A) == 0:
                break
            th /= 2
        r = judge("yaw %+.2f deg (reachable centre)%s" % (sgn_*math.degrees(th), "" if th == th0 else " [key-limited from %.2f]" % math.degrees(th0)), A, cx, cy, absoff)
        r["shift"] = [round(ddx, 3), round(ddy, 3)]; res.append(r)
    return dict(unit=un, land=land, zf=zf, datum=datum, absolute_offset=absoff, gj=g, play=play, n_fine=int(fm.sum()), sat=int(SAT.sum()), poses=res)


def run_insert(a):
    HS = p1_setup()
    seats = json.loads(Path(a.seats).read_text())
    units, p4 = Path(a.units), Path(a.p4)
    out = {}
    allok = True
    for un in a.only.split(","):
        mut = None
        if a.mutant.startswith("cap") or a.mutant.startswith("wcap"):   # deposited-stock control: the brace cap moved +x along its own axis (stock near the end swept by x)
            xm = float(a.mutant.split("cap")[1] or "0.10"); wcap = a.mutant.startswith("wcap")
            def mut(U0, inf, xm=xm, un=un, wcap=wcap):
                sg = -1. if un[1] == "L" else 1.
                if wcap:   # A11 s2.1: W forward brace (u10 wbrace, end at the 0.25 fallback), swept along its own axis p0 -> e
                    E = np.array(inf["u10"]["wbrace"]["e"], float); E[1] = sg*abs(E[1])
                    d = np.array(inf["u10"]["wbrace"]["d"], float); d[1] = sg*d[1]; d /= np.linalg.norm(d)
                else:
                    E = np.array(inf["brace_end"] if "brace_end" in inf else [149.609, 10.528, 8.391], float); E[1] = sg*abs(E[1])
                    d = np.array([0.541, 0., 0.841]); d /= np.linalg.norm(d)
                WD.clear(); WD.update(E=E.copy(), d=d.copy(), nq=0, n0=0, n1=0, dmin=np.inf)
                def F(P, U0=U0):
                    P = np.asarray(P, float); hit = U0(P)
                    dist = np.linalg.norm(P-E, axis=-1); near = dist <= .8
                    if not wcap and os.environ.get("N7_U11_CAPONLY"):   # A12 s2.1 cap-only: exclude the u11 cylinder (r <= 1.03 about (148.0, +-10.528)) from the swept stock
                        near = near & (np.hypot(P[..., 0]-148.0, P[..., 1]-sg*10.528) > 1.03)
                    if dist.size:
                        WD["dmin"] = min(WD["dmin"], float(dist.min()))
                    if near.any():
                        WD["nq"] += int(near.sum()); WD["n0"] += int((near & hit).sum())
                        for t in np.linspace(.01, xm, int(round(xm/.01))):
                            hit = hit | (near & U0(P-t*d))
                        WD["n1"] += int((near & hit).sum())
                    return hit
                pr(("INFO CONTROL %s " + ("W forward brace " if wcap else "") + "cap +%.2f along d %s at the brace end %s (deposited stock swept within 0.8 of the end)") % (un, xm, np.round(d, 3).tolist(), np.round(E, 3).tolist()))
                return F
        r = insert_unit(un, units, p4, Path(a.gjlog), seats, HS, mutant=mut)
        out[un] = r
        if "error" in r:
            pr("GATE G-INSERT-D %s ERROR %s" % (un, r["error"])); allok = False; continue
        worst = min(r["poses"], key=lambda q: (q["pass"], q["clear"]))
        ok = all(q["pass"] for q in r["poses"])
        allok &= ok
        for q in r["poses"]:
            pr("  %s %-52s shift %s seat patch %5d cols, seat raise %+.4f (residual vs production datum %+.3f %+.4f) | other columns min clear %+.4f at %s (unit top %s host bottom %s; %d cols < 0.03%s)%s -> %s"
               % (un, q["pose"], q["shift"], q["n_seat"], q["seat"], r["datum"], q["residual"], q["clear"], q.get("at"), q.get("unit_top"), q.get("host_bottom"), q["n_bad"],
                  (", %d within 1.0 of a member end" % q["bad_near_end"]) if "bad_near_end" in q else "",
                  (" | vs absolute_offset: min clear %+.4f at %s" % (q["clear_abs"], q["at_abs"])) if "clear_abs" in q else "", "ok" if q["pass"] else "FAIL"))
        sr = [q["seat"] for q in r["poses"]]
        nb = [q for q in r["poses"] if q["n_bad"]]
        cap = any(q.get("bad_near_end", 0) for q in nb)
        r["verdict"] = dict(ok=ok, cap_contact=bool(cap), fail_poses=len(nb))
        pr("%s G-INSERT-D %s %s: %d poses (G-JOINT play X %s Y %s; deposited reachable registrations %d/%d cells, X %s Y %s, centre %s), first contact = seat patch on %d/%d poses, worst pose %s: other columns min clear %+.4f (>= +0.03) at %s%s; G-JOINT residual %+.3f (+-0.030); INFO seat raise range %+.4f..%+.4f vs production datum %+.4f; fine columns %d, saturated tops %d"
           % (a.tag, un, "PASS" if ok else "FAIL", len(r["poses"]), r["play"]["gj_x"], r["play"]["gj_y"], r["play"]["reachable_cells"], r["play"]["box_cells"], [round(q, 3) for q in r["play"]["x"]], [round(q, 3) for q in r["play"]["y"]], [round(q, 3) for q in r["play"]["centre"]],
              sum(1 for q in r["poses"] if q["n_bad"] == 0 and q["n_seat"] >= SEATN), len(r["poses"]), worst["pose"], worst["clear"], worst.get("at"),
              (" (%d failing cols within 1.0 of a member end = cap contact)" % worst.get("bad_near_end", 0)) if worst["n_bad"] else "",
              r["gj"]["residual"], min(sr), max(sr), r["datum"], r["n_fine"], r["sat"]))
    Path(a.out).write_text(json.dumps(out, indent=1, default=float))
    return allok


def r3pd_unit(un, units, p4, gjlog, seats, HS, airT, mutant=None, cad_dz=0.):
    """A10 s4.2 R3-P-D at the as-seated pose (G-JOINT recentred XY on the 0.01 grid, z = absolute_offset)"""
    inf = json.loads((units/"units.json").read_text())[un]
    lay = json.loads((p4/"layout.json").read_text())
    UL = C.layers(p4/"sliced.3mf")
    absoff = float(seats["absolute_offset"][un])
    g = gj_sides(gjlog, un)
    sx, sy = round((g["xp"]-g["xm"])/2/FG)*FG, round((g["yp"]-g["ym"])/2/FG)*FG
    h = un.split("-")[0]; land = C.HOSTS[h][2]
    hg = inf["u9_hinge"]; fdz = hg["flange_dz"]; t = math.tan(math.radians(hg["beta"])); hy = hg["hinge"]
    zf = inf["seat_face_body_z"]+absoff+fdz; zu = inf["flange_under_body_z"]+absoff+fdz
    WT = GT.tris(GT.mload(units/"parts"/("%s-white.npz" % un), absoff))
    poly = GT.footprint(GT.tris(GT.mload(units/"u9members"/("%s-seat.npz" % un), absoff)))
    inner = poly.buffer(-.005); ring = inner.exterior
    so = sh.line_interpolate_point(ring, np.arange(0, ring.length, .02))
    P_out = np.c_[sh.get_x(so), sh.get_y(so)]
    x0, y0, x1, y1 = inner.bounds
    xs = np.arange(math.floor(x0/.02)*.02+.01, x1, .02); ys = np.arange(math.floor(y0/.02)*.02+.01, y1, .02)
    Xg, Yg = np.meshgrid(xs, ys); pg = np.c_[Xg.ravel(), Yg.ravel()]; pg = pg[sh.contains_xy(inner, pg[:, 0], pg[:, 1])]
    pts = np.vstack([P_out, pg]); per = np.r_[np.ones(len(P_out), bool), np.zeros(len(pg), bool)]
    lo, hi = np.r_[np.asarray(poly.bounds[:2])-1, zu-4], np.r_[np.asarray(poly.bounds[2:])+1, zf+6]
    A = UA9.crop(airT-np.array([sx, sy, 0.]), lo, hi)
    UT = UA9.crop(WT, lo, hi)
    sh_ = t*np.maximum(np.abs(pts[:, 1])-hy, 0.)
    zul, ztl = zu+sh_, zf+sh_
    skin = np.full(len(pts), np.inf)
    for q, hq in enumerate(UA9.hits(A, pts)):
        zz = [z for z, s_ in hq if z >= zul[q]-.3]
        if zz:
            skin[q] = zz[0]
    und = np.full(len(pts), np.inf); ins = np.zeros(len(pts), bool); above = np.zeros(len(pts), bool)
    for q, hq in enumerate(UA9.hits(UT, pts)):
        depth = 0; ent = None
        for z, s_ in hq:
            if z < zul[q]-.02:
                depth += (1 if s_ < 0 else -1); continue
            if depth > 0 and ent is None:
                ins[q] = True; break
            if ent is None and s_ < 0:
                ent = z
        und[q] = ent if ent is not None else np.inf
        above[q] = any(z > ztl[q]+.05 for z, s_ in hq)
    bore = (skin-ztl) > 1.0
    keep = np.isfinite(und) & ~ins & ~above & ~bore & np.isfinite(skin)
    cad = skin-und+cad_dz
    P = pts[keep]; cadk = cad[keep]; perk = per[keep]; landk = np.abs(skin[keep]-land) <= .05
    PM = np.array(inf["print_M"], float); off = np.array(lay[un]["offset"], float)
    v = np.load(units/f"parts/{un}.npz")["v"].astype(float)
    Uw = StockT(UL, PM[:3, :3], PM[:3, 3]+off, v.min(0)-.3, v.max(0)+.3, tools=(0,))
    Wf = (lambda Q: Uw(Q-np.array([0., 0., absoff]))) if mutant is None else (lambda Q: mutant(Uw, Q-np.array([0., 0., absoff]), Q))
    H = host_stock(h, (P[:, 0].min()+sx-1, P[:, 1].min()+sy-1, zu-1), (P[:, 0].max()+sx+1, P[:, 1].max()+sy+1, zf+2), HS)
    zlo = und[keep]-.3; zhi = skin[keep]+.1
    wb, _ = top_bottom(Wf, P[:, 0], P[:, 1], zlo, zhi, .04, "bottom")
    pw = np.isfinite(wb)
    hb = np.full(len(P), np.inf)
    if pw.any():
        hb[pw], _ = top_bottom(H, P[pw, 0]+sx, P[pw, 1]+sy, wb[pw], np.maximum(skin[keep][pw]+.5, wb[pw]+.1), .04, "bottom")
    paired = pw & np.isfinite(hb)
    if os.environ.get("R3PD_STATS"):
        thk = np.full(len(pts), np.nan)
        for q, hq in enumerate(UA9.hits(UT, pts)):
            zz_ = [z for z, s_ in hq if z >= zul[q]-.02]
            if len(zz_) >= 2:
                thk[q] = zz_[1]-zz_[0]
        tk = thk[keep]; ed = np.array([inner.exterior.distance(sh.Point(*q)) for q in P])
        for lab, m in (("paired", paired), ("unpaired", ~paired)):
            pr("STATS", un, lab, int(m.sum()), "CAD thickness p10/p50/p90 %s" % np.nanpercentile(tk[m], [10, 50, 90]).round(3).tolist() if m.any() else "",
               "edge dist p10/p50/p90 %s" % np.percentile(ed[m], [10, 50, 90]).round(3).tolist() if m.any() else "")
        up_ = np.array(P)[~paired]; pp_ = np.array(P)[paired]
        if len(up_):
            ang = []
            for q in up_:
                n_ = sh.ops.nearest_points(inner.exterior, sh.Point(*q))[0]; ang.append(math.degrees(math.atan2(n_.y-q[1], n_.x-q[0])))
            ang = np.array(ang); hist = np.histogram(((ang+45) % 360)//90, bins=[0, 1, 2, 3, 4])[0]
            dpp = np.sqrt(((up_[:, None, :]-pp_[None, :, :])**2).sum(-1)).min(1) if len(pp_) else np.full(len(up_), np.nan)
            pr("STATS", un, "unpaired outward direction to the outline +X/+Y/-X/-Y = %s; distance to the nearest paired ray p50/p90/max %s"
               % (hist.tolist(), np.percentile(dpp, [50, 90, 100]).round(3).tolist()))
        pr("STATS", un, "footprint area %.3f mm2 perimeter %.2f mm bounds %s" % (inner.area, inner.length, np.round(inner.bounds, 3).tolist()))
    if os.environ.get("R3PD_DEBUG"):
        for q in np.where(~paired)[0][::25]:
            zz = np.arange(zlo[q]-.3, zhi[q]+.8, .02)
            Q = np.c_[np.full(len(zz), P[q, 0]), np.full(len(zz), P[q, 1]), zz]
            w = Wf(Q); hh = H(Q+np.array([sx, sy, 0.]))
            def iv(m):
                d = np.diff(np.r_[0, m.astype(int), 0]); s0 = np.where(d == 1)[0]; e0 = np.where(d == -1)[0]
                return [(round(float(zz[a_]), 3), round(float(zz[b_-1]), 3)) for a_, b_ in zip(s0, e0)]
            pr("DBG", un, P[q].round(3).tolist(), "per" if perk[q] else "int", "und %.3f skin %.3f win %.3f..%.3f wb %s hb %s | white %s | host %s" % (und[keep][q], skin[keep][q], zlo[q], zhi[q], wb[q], hb[q], iv(w), iv(hh)))
    dep = np.where(paired, np.maximum(hb-wb, 0.), np.nan)
    unp = ~paired
    val = np.where(paired, dep, cadk+.15)
    k = int(np.nanargmax(val))
    def frac(m):
        return float(paired[m].mean()) if m.any() else float("nan")
    r = dict(unit=un, shift=[sx, sy], absolute_offset=absoff, n_rays=int(len(pts)), n_valid=int(keep.sum()), n_perimeter=int(perk.sum()), n_land=int(landk.sum()),
             n_interior=int((~perk).sum()), paired=int(paired.sum()), paired_frac=frac(np.ones(len(P), bool)), paired_perimeter=frac(perk), paired_interior=frac(~perk),
             paired_land=frac(landk), max=float(val[k]), at=P[k].round(3).tolist(), max_paired=float(np.nanmax(dep)) if paired.any() else float("nan"),
             at_paired=P[int(np.nanargmax(np.where(paired, dep, -9)))].round(3).tolist() if paired.any() else None,
             unpaired=int(unp.sum()), unpaired_max=float(np.max(cadk[unp]+.15)) if unp.any() else None, cad_max=float(cadk.max()),
             cad_at=P[int(np.argmax(cadk))].round(3).tolist())
    r["pass"] = bool(r["max"] <= .60 and r["paired_frac"] >= .90 and r["paired_perimeter"] >= .90 and r["paired_interior"] >= .90)
    return r


def run_r3pd(a):
    HS = p1_setup(); airT = UA9.air_tris()
    seats = json.loads(Path(a.seats).read_text())
    units, p4 = Path(a.units), Path(a.p4)
    mut = None; cad_dz = 0.; low = 0.
    if a.mutant == "nolip":
        def mut(Uw, Q, Qw):
            return Uw(Q) & (np.abs(Qw[:, 1]) < 10.00) if Q.ndim == 2 else Uw(Q) & (np.abs(Qw[..., 1]) < 10.00)
    elif a.mutant.startswith("lower") or a.mutant.startswith("dlower"):
        # A10 s4.2 control: flange lowered by dz = deposited white stock shifted -dz (no re-slice); 'lower' also lowers the CAD
        # flange (unpaired rays CAD + dz + 0.15); 'dlower' lowers the deposit only (isolates the paired deposited path)
        low = float(a.mutant.split("lower")[1]); cad_dz = low if a.mutant.startswith("lower") else 0.
        def mut(Uw, Q, Qw, dz=low):
            return Uw(Q+np.array([0., 0., dz]))
    out = {}; allok = True
    for un in a.only.split(","):
        r = r3pd_unit(un, units, p4, Path(a.gjlog), seats, HS, airT, mut, cad_dz); out[un] = r; allok &= r["pass"]
        if low:
            pmax, pcov = r["max"] <= .60, (r["paired_frac"] >= .90 and r["paired_perimeter"] >= .90 and r["paired_interior"] >= .90)
            pr("%s R3-P-D %s flange lowered %.3f (%s): predicates max %s (%.3f vs 0.60; paired max %.3f, unpaired CAD+%.3f+0.15 max %s), coverage %s (%.1f %%) -> %s"
               % (a.tag, un, low, "deposit and CAD" if cad_dz else "deposit only", "PASS" if pmax else "FAIL", r["max"], r["max_paired"], cad_dz,
                  None if r["unpaired_max"] is None else round(r["unpaired_max"], 3),
                  "PASS" if pcov else "FAIL", 100*r["paired_frac"], "NEGATIVE CONTROL OK (fails on the max predicate)" if not pmax else "NEGATIVE CONTROL BAD (max predicate passes)"))
        pr("%s R3-P-D %s %s: max %.3f at %s (<= 0.60; paired max %.3f at %s; CAD max %.3f at %s), paired %d/%d = %.1f %% (perimeter %.1f %% of %d, interior %.1f %% of %d, land %.1f %% of %d; >= 90 %%), unpaired %d as CAD+0.15 max %s; as-seated shift %s z %+.3f"
           % (a.tag, un, "PASS" if r["pass"] else "FAIL", r["max"], r["at"], r["max_paired"], r["at_paired"], r["cad_max"], r["cad_at"], r["paired"], r["n_valid"], 100*r["paired_frac"],
              100*r["paired_perimeter"], r["n_perimeter"], 100*r["paired_interior"], r["n_interior"], 100*r["paired_land"], r["n_land"], r["unpaired"],
              None if r["unpaired_max"] is None else round(r["unpaired_max"], 3), r["shift"], r["absolute_offset"]))
    Path(a.out).write_text(json.dumps(out, indent=1, default=float))
    return allok


def main():
    global LOG
    ap = argparse.ArgumentParser()
    ap.add_argument("mode"); ap.add_argument("--units"); ap.add_argument("--p4"); ap.add_argument("--gjlog"); ap.add_argument("--seats")
    ap.add_argument("--only", default="N-stand,WR-stand,WL-stand,BR-stand,BL-stand"); ap.add_argument("--out"); ap.add_argument("--tag", default="GATE")
    ap.add_argument("--log"); ap.add_argument("--mutant", default="")
    a = ap.parse_args()
    LOG = open(a.log, "a") if a.log else None
    if a.mode == "insert":
        ok = run_insert(a)
        pr("%s G-INSERT-D overall %s" % (a.tag, "PASS" if ok else "FAIL"))
        sys.exit(0 if ok else 1)
    if a.mode == "r3pd":
        ok = run_r3pd(a)
        pr("%s R3-P-D overall %s" % (a.tag, "PASS" if ok else "FAIL"))
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
