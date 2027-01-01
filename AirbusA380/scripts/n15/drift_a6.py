#!/usr/bin/env python3
"""N15 P1F G-DRIFT per N15-lead-final Amendment 6 (A6.1-A6.4); replaces the A5 drift() in paths_a380.py for A11.

Read: the packed kit P1F plate against the N12 kit P1F plate, course by course (376 equal course heights), every road
outside the nose box and m1/m2/m3 (a road is masked when it touches a box whose Z range holds the course; prime tower,
flush and wipe counted per course, not matched). Role classes: SKIN = Outer/Inner/Overhang wall, Top/Bottom surface, Gap
infill, Brim; INT = Sparse infill, Internal solid infill, Floating vertical shell, Bridge; SUP = Support* (removed).

A6.1  H: point-sampled two-way Hausdorff (samples every 0.05 incl. both ends, nearest same-course centreline of any role).
      dE per sample: samples every 0.10; each matched to the nearest same-course road of the same role (feature type) within 0.050
      (ties at equal distance: the most parallel road);
      |dE/mm| = |E_x/L_x - E_y/L_y| on matched samples, summed over the road's matched length (weight L/n per sample).
A6.3a G-DRIFT-SKIN: every SKIN road both ways H <= 0.050 and dE-sum <= 0.002. No band, no new mask.
A6.3b G-DRIFT-INT: identity read (H > 0.050 or dE-sum > 0.002) listed in full; accepted only if
      (1) bridges: equal Bridge-road count per course (outside the masks); each N15 bridge has an N12 bridge (and each N12
          an N15 bridge) with segment Hausdorff <= 0.25 and span within +-0.10; every N15 bridge anchored at both ends: a
          connected foot >= 0.40 of samples with bite >= 0.030 on the immediately prior course (F8 rule; bite = (w + w_prior)/2
          - centreline distance, w from E), walked along its chain from the outermost unbacked sample of the bridge;
          A7.1 (Amendment 7, replaces that bullet only): an N15 bridge with an N12 twin (same course, segment Hausdorff
          <= 0.25, span +-0.10; the nearest by Hausdorff) passes iff min foot >= min(0.40, twin min foot) - 0.03 and
          max foot >= min(0.40, twin max foot) - 0.03; an N15 bridge without a twin keeps the A6 rule (both feet >= 0.40);
          the A6 absolute list is kept as INFO (banchA6), N12 absolute failures INFO (banch12);
      (2) INT E per 20 mm body-X bin within +-1 % of N12 in every bin wholly > 7.5 from the boxes in X (bins overlapping
          X < 38.0 or 111.7-135.3 reported only);
      (3) matched-sample |dE/mm| <= 0.0004 on every INT road >= 1.0 long and dE-sum <= 0.002 on every INT road, both ways;
      (4) every failing INT road lies inside the innermost inner-wall loop of its course: point-in-loop (crossing number)
          on the closed wall chains of the course, c_out odd and c_in == (wall_loops - 1) * c_out at every 0.10 sample.
A6.2  G-SUP (outside the masks, against N12): (1) settings: every support key of the effective P1F process (project process
      + object override, the two source projects) and of both G-code config blocks equal; (2) coverage: a model sample
      (every 0.10) on course k is supported when no model road of k-1 is within 0.25 (F9 backing distance) and a Support
      interface road on the top-z-gap course (z_k - h_k - support_top_z_distance, +-0.03) is within 0.30; per 20 mm body-X
      bin N15 >= 0.98 x N12; every N12-supported contiguous run (along its chain) >= 2.0 is >= 90 % supported in N15;
      (3) a foot is a support sample (every 0.10) with a model road of k-1 within 0.25; no N15 foot on a Top-surface or
      Outer-wall road unless an N12 foot lies within 2.0 (3D); N15 foot area per bin <= 1.05 x N12; (4) support E total
      within +-2 %, per bin within +-10 % or +-0.02 g (larger), matched-sample support |dE/mm| <= 0.0004.
A6.4  G-DRIFT = SKIN and INT and SUP and raft 0/0, tower courses equal, gap fill counted. All-roads numbers INFO.
Controls (A6.1-A6.3, all in one pass): C-DRIFT-T0.10, C-SKIN-0.06, C-DE-3 (+ on the N12 self pair), S-DRIFT-SELF (must
read 0), C-SPLIT (must PASS), C-SUP-COV, C-SUP-SCAR, C-SUP-MAT, C-SUP-SET, C-INT-DENS, C-BR-ANCHOR, C-BR-SHIFT, C-INT-OUT.
A7 (Amendment 7): A7.1 anchoring datum above; C-BR-ANCHOR judged against its twin by A7.1; C-BR-TWIN-MAX (new); the A7.2
closed disposition list D1-D6 is measured in the same pass by a7_dispo.py (rows, conditions, C-A7-OFFLIST, C-D2, C-D3,
C-D5); support rows with matched-sample |dE/mm| > 0.0004 logged with role, z and body (D6).
usage: drift_a6.py N15.gcode.3mf:1 N12.gcode.3mf:1 --n15-proj fore.3mf --n12-proj fore.3mf --log F [--json F] [--zmax Z]"""
import sys, json, math, argparse, zipfile
from pathlib import Path
from collections import defaultdict
import xml.etree.ElementTree as ET
import numpy as np
import shapely
from shapely import STRtree
from scipy.spatial import cKDTree
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "mouth"))
import paths_a380 as P  # noqa: E402
from common_a380 import gate, ctl, info, emit, LOGF  # noqa: E402
M = P.M

SKIN_R = ("Outer wall", "Inner wall", "Overhang wall", "Top surface", "Bottom surface", "Gap infill", "Brim")
INT_R = ("Sparse infill", "Internal solid infill", "Floating vertical shell", "Bridge")
WALL_R = ("Outer wall", "Inner wall", "Overhang wall")
AFIL = math.pi * 1.75 ** 2 / 4.0
H_LIM, DE_LIM, PS_LIM = 0.050, 0.002, 0.0004
NEAR = [(-1e9, 38.0), (111.7, 135.3)]
UNKNOWN = set()
D_SHA = __import__("hashlib").sha256(Path(__file__).read_bytes()).hexdigest()[:16]
A7_SHA = __import__("hashlib").sha256((Path(__file__).resolve().parent / "a7_dispo.py").read_bytes()).hexdigest()[:16]


def cls_of(roles):
    u, inv = np.unique(roles, return_inverse=True)
    m = []
    for r in u:
        if r.startswith("Support"): m.append(2)
        elif r in INT_R: m.append(1)
        else:
            if r not in SKIN_R: UNKNOWN.add(r)
            m.append(0)
    return np.array(m, int)[inv] if len(u) else np.zeros(0, int)


def body_mid(A):
    return M.to_body(np.c_[0.5 * (A[:, 0] + A[:, 2]), 0.5 * (A[:, 1] + A[:, 3])]) if len(A) else np.zeros((0, 2))


def mkrec(z, h, rows):
    rows = [r for r in rows if not r[5].startswith(P.SKIPM)]
    A = np.array([r[:5] for r in rows], float).reshape(-1, 5)
    ro = np.array([r[5] for r in rows], dtype=object)
    ch = np.array([r[6] for r in rows], np.int64)
    return finish(dict(z=z, h=h, A=A, ro=ro, ch=ch))


def finish(R):
    A = R["A"]
    R["L"] = np.hypot(A[:, 2] - A[:, 0], A[:, 3] - A[:, 1])
    R["cls"] = cls_of(R["ro"]) if len(A) else np.zeros(0, int)
    R["keep"] = ~P.masked(A[:, :4], R["z"]) if len(A) else np.zeros(0, bool)
    R["bx"] = body_mid(A)[:, 0] if len(A) else np.zeros(0)
    for k in ("tree", "ctree", "loops", "mtree", "itree", "btree"): R.pop(k, None)
    return R


def lines(A):
    return shapely.linestrings(A[:, :4].reshape(-1, 2, 2))


def tree_all(R):
    if "tree" not in R: R["tree"] = STRtree(lines(R["A"])) if len(R["A"]) else None
    return R["tree"]


def tree_role(R, r):
    R.setdefault("ctree", {})
    if r not in R["ctree"]:
        iy = np.where(R["ro"] == r)[0]
        R["ctree"][r] = (iy, STRtree(lines(R["A"][iy])) if len(iy) else None)
    return R["ctree"][r]


def tree_model(R):
    """model (permanent) roads of the course, any role, masked or not"""
    if "mtree" not in R:
        im = np.where(R["cls"] != 2)[0]
        R["mtree"] = (im, STRtree(lines(R["A"][im])) if len(im) else None)
    return R["mtree"]


def tree_itf(R):
    if "itree" not in R:
        ii = np.where(R["ro"] == "Support interface")[0]
        R["itree"] = (ii, STRtree(lines(R["A"][ii])) if len(ii) else None)
    return R["itree"]


def samp_mid(X, step):
    """A6.1 dE samples: centres of ceil(L/step) equal sub-intervals (spacing <= step); a road end is shared with the next
    road of its chain and would tie at distance 0 with a different road, so ends are not dE samples"""
    L = np.hypot(X[:, 2] - X[:, 0], X[:, 3] - X[:, 1])
    n = np.maximum(1, np.ceil(L / step).astype(np.int64))
    own = np.repeat(np.arange(len(X)), n)
    st = np.cumsum(n) - n
    t = (np.arange(int(n.sum())) - np.repeat(st, n) + 0.5) / np.repeat(n, n)
    Pp = np.c_[X[own, 0] + t * (X[own, 2] - X[own, 0]), X[own, 1] + t * (X[own, 3] - X[own, 1])]
    return own, t, Pp, L, n


def nearest_tb(tr, Pp, dirs, Yseg, maxd):
    """nearest road within maxd per sample; exact-distance ties (1e-9) broken by the most parallel road"""
    (si, yi), d = tr.query_nearest(shapely.points(Pp), max_distance=maxd, all_matches=True, return_distance=True)
    if not len(si): return si, yi
    dy = Yseg[yi, 2:4] - Yseg[yi, :2]; ly = np.maximum(np.hypot(dy[:, 0], dy[:, 1]), 1e-12)
    cs = np.abs((dirs[si] * dy).sum(1)) / ly
    o = np.lexsort((-cs, d, si))
    si, yi = si[o], yi[o]
    first = np.r_[True, si[1:] != si[:-1]]
    return si[first], yi[first]


def samp(X, step):
    L = np.hypot(X[:, 2] - X[:, 0], X[:, 3] - X[:, 1])
    n = np.maximum(2, np.ceil(L / step).astype(np.int64) + 1)
    own = np.repeat(np.arange(len(X)), n)
    st = np.cumsum(n) - n
    t = (np.arange(int(n.sum())) - np.repeat(st, n)) / np.repeat(n - 1, n)
    Pp = np.c_[X[own, 0] + t * (X[own, 2] - X[own, 0]), X[own, 1] + t * (X[own, 3] - X[own, 1])]
    return own, t, Pp, L, n


def hdir(X, Y):
    """per-road directed point-sampled Hausdorff (every <= 0.05 incl. ends) to the course road set Y (any role)"""
    if not len(X): return np.zeros(0)
    tr = tree_all(Y)
    if tr is None: return np.full(len(X), 1e9)
    own, t, Pp, L, n = samp(X, 0.05)
    ii, d = tr.query_nearest(shapely.points(Pp), return_distance=True, all_matches=False)
    dd = np.full(len(Pp), 1e9); dd[ii[0]] = d
    h = np.zeros(len(X)); np.maximum.at(h, own, dd)
    return h


def dedir(X, rX, Y, sx=None, sy=None):
    """A6.1 per-sample dE of the roads X (classes cX) against course record Y: (dsum, pmax, mlen[, vsum, vpmax]).
    sx / sy: per-road E factors for a variant (control) on X / on Y's roads; None = no variant."""
    n_ = len(X); dsum = np.zeros(n_); pmax = np.zeros(n_); mlen = np.zeros(n_)
    var = sx is not None or sy is not None
    vsum = np.zeros(n_); vpmax = np.zeros(n_)
    Lx = np.hypot(X[:, 2] - X[:, 0], X[:, 3] - X[:, 1])
    for c in np.unique(rX):
        ix = np.where(rX == c)[0]
        if not len(ix): continue
        iy, tr = tree_role(Y, c)
        if tr is None: continue
        own, t, Pp, L, n = samp_mid(X[ix], 0.10)
        dX = (X[ix, 2:4] - X[ix, :2]) / np.maximum(L, 1e-12)[:, None]
        s, jj = nearest_tb(tr, Pp, dX[own], Y["A"][iy], 0.05)
        j = iy[jj]; r = ix[own[s]]
        ex = X[r, 4] / np.maximum(Lx[r], 1e-9); ey = Y["A"][j, 4] / np.maximum(Y["L"][j], 1e-9)
        w = (L / n)[own[s]]
        dl = np.abs(ex - ey)
        np.add.at(dsum, r, dl * w); np.maximum.at(pmax, r, dl); np.add.at(mlen, r, w)
        if var:
            fx = sx[r] if sx is not None else 1.0; fy = sy[j] if sy is not None else 1.0
            dv = np.abs(ex * fx - ey * fy)
            np.add.at(vsum, r, dv * w); np.maximum.at(vpmax, r, dv)
    return (dsum, pmax, mlen, vsum, vpmax) if var else (dsum, pmax, mlen, None, None)


# ---------------------------------------------------------------------------------------------- bridges / containment
def seg_haus(a, b):
    """two-way Hausdorff between segments a, b (4,): attained at endpoints"""
    la, lb = shapely.linestrings([a.reshape(2, 2), b.reshape(2, 2)])
    pa = shapely.points(a.reshape(2, 2)); pb = shapely.points(b.reshape(2, 2))
    return max(float(shapely.distance(pa, lb).max()), float(shapely.distance(pb, la).max()))


def bridge_match(RX, RY):
    """each kept Bridge road of RX: has a kept Bridge road of RY with segment Hausdorff <= 0.25 and |dL| <= 0.10"""
    ix = np.where(RX["keep"] & (RX["ro"] == "Bridge"))[0]; iy = np.where(RY["keep"] & (RY["ro"] == "Bridge"))[0]
    bad = []
    if not len(ix): return ix, bad
    if not len(iy): return ix, list(ix)
    tr = STRtree(lines(RY["A"][iy]))
    pairs = tr.query(lines(RX["A"][ix]), predicate="dwithin", distance=0.25)
    cand = defaultdict(list)
    for a, b in zip(*pairs): cand[a].append(b)
    for q, i in enumerate(ix):
        ok = False
        for b in cand.get(q, []):
            j = iy[b]
            if abs(RX["L"][i] - RY["L"][j]) <= 0.10 and seg_haus(RX["A"][i, :4], RY["A"][j, :4]) <= 0.25: ok = True; break
        if not ok: bad.append(i)
    return ix, bad


def width(e, L, h):
    return e * AFIL / np.maximum(L, 1e-9) / h + (1 - math.pi / 4) * h


def bridge_feet(R, prev, i, drop_prev=None, maxwalk=40.0, after=False):
    """F8 anchoring of bridge road i of course record R on the prior course record prev (the gear_a2 rule1 reading):
    sample the bridge's chain (roads of the same chain within maxwalk of it) every 0.025; backed = bite >= 0.030
    (bite = (w + w_prior)/2 - centreline distance, w from E) on the prior course; the unbacked stretch of the chain that
    holds the bridge's unbacked samples must be anchored on each side by a contiguous backed foot >= 0.40 (a chain end is
    no foot). Returns (foot_before, foot_after, fully_backed, foot samples before[, foot samples after when after=True]).
    drop_prev: prior roads deleted."""
    A, ch = R["A"], R["ch"]
    seq = [i]; acc = 0.0; j = i - 1
    while j >= 0 and ch[j] == ch[i] and acc < maxwalk: seq.insert(0, j); acc += R["L"][j]; j -= 1
    acc = 0.0; j = i + 1
    while j < len(A) and ch[j] == ch[i] and acc < maxwalk: seq.append(j); acc += R["L"][j]; j += 1
    seq = np.array(seq)
    S = A[seq]; own, t, Pp, L, n = samp(S, 0.025)
    keepd = np.r_[True, ~((own[1:] != own[:-1]) & (t[1:] == 0.0))]   # drop the duplicate shared endpoint
    own, t, Pp = own[keepd], t[keepd], Pp[keepd]
    sarc = np.concatenate([[0.0], np.cumsum(L)])[:-1][own] + t * L[own]
    ws = width(S[own, 4], L[own], R["h"])
    keepP = np.ones(len(prev["A"]), bool)
    if drop_prev is not None: keepP[drop_prev] = False
    pidx = np.where(keepP)[0]
    bite = np.full(len(Pp), -1.0)
    if len(pidx):
        tr = STRtree(lines(prev["A"][pidx]))
        a, b = tr.query(shapely.points(Pp), predicate="dwithin", distance=0.6)
        if len(a):
            pj = pidx[b]
            d = shapely.distance(shapely.points(Pp[a]), lines(prev["A"][pj]))
            wp = width(prev["A"][pj, 4], prev["L"][pj], prev["h"])
            np.maximum.at(bite, a, (ws[a] + wp) / 2.0 - d)
    backed = bite >= 0.030 - 1e-12
    me = own == int(np.where(seq == i)[0][0])
    ub = np.where(me & ~backed)[0]
    if not len(ub): return (9.9, 9.9, True, Pp[me], Pp[me]) if after else (9.9, 9.9, True, Pp[me])
    u0, u1 = ub.min(), ub.max()
    while u0 > 0 and not backed[u0 - 1]: u0 -= 1
    while u1 < len(Pp) - 1 and not backed[u1 + 1]: u1 += 1
    k = u0 - 1
    while k >= 0 and backed[k]: k -= 1
    k0 = k
    f0 = sarc[u0 - 1] - sarc[k + 1] if u0 - 1 >= k + 1 else 0.0
    k = u1 + 1
    while k < len(Pp) and backed[k]: k += 1
    f1 = sarc[k - 1] - sarc[u1 + 1] if k - 1 >= u1 + 1 else 0.0
    if after: return float(f0), float(f1), False, Pp[k0 + 1:u0], Pp[u1 + 1:k]
    return float(f0), float(f1), False, Pp[k0 + 1:u0]


def twin_of(RX, i, RY):
    """A7.1 twin of bridge road i of RX in RY: a kept Bridge road of the same course with segment Hausdorff <= 0.25 and span
    within +-0.10 (the bridge_match criteria); the nearest by segment Hausdorff. Returns (j, hausdorff) or (None, None)."""
    if "btree" not in RY:
        iy = np.where(RY["keep"] & (RY["ro"] == "Bridge"))[0]
        RY["btree"] = (iy, STRtree(lines(RY["A"][iy])) if len(iy) else None)
    iy, tr = RY["btree"]
    if tr is None: return None, None
    cand = tr.query(lines(RX["A"][i:i + 1])[0], predicate="dwithin", distance=0.25)
    best = (None, None)
    for b in cand:
        j = iy[b]
        if abs(RX["L"][i] - RY["L"][j]) > 0.10: continue
        hs = seg_haus(RX["A"][i, :4], RY["A"][j, :4])
        if hs <= 0.25 and (best[1] is None or hs < best[1]): best = (int(j), hs)
    return best


def a71_ok(f0, f1, t0, t1):
    """A7.1: min foot >= min(0.40, twin min) - 0.03 and max foot >= min(0.40, twin max) - 0.03"""
    return (min(f0, f1) >= min(0.40, min(t0, t1)) - 0.03 - 1e-12) and (max(f0, f1) >= min(0.40, max(t0, t1)) - 0.03 - 1e-12)


def body_of(A, i):
    return [round(float(v), 2) for v in M.to_body([[0.5 * (A[i, 0] + A[i, 2]), 0.5 * (A[i, 1] + A[i, 3])]])[0]]


def wall_loops(R):
    """closed wall loops of the course: wall chains (Outer/Inner/Overhang wall, chain = probe rule) closed within 1.0;
    a loop printed as several chains (a retraction inside the loop) is stitched end-to-start at <= 0.10 (adjacent loops
    are >= 0.4 apart). Roles are not used to classify loops (a whole loop can be Overhang wall): see contained()."""
    if "loops" in R: return R["loops"]
    A, ro, ch = R["A"], R["ro"], R["ch"]
    iw = np.where(np.isin(ro, WALL_R))[0]
    out, inn, skipped = [], [], [0, 0]
    pieces = []
    if len(iw):
        brk = np.where((np.diff(iw) != 1) | (np.diff(ch[iw]) != 0))[0] + 1
        for g in np.split(iw, brk):
            pts = np.vstack([A[g[0], :2], A[g, 2:4]])
            lo = R["L"][g][ro[g] == "Outer wall"].sum(); li = R["L"][g][ro[g] == "Inner wall"].sum()
            pieces.append([pts, lo, li])
    closed, opn = [], []
    for p_ in pieces:
        (closed if len(p_[0]) >= 4 and math.hypot(*(p_[0][0] - p_[0][-1])) <= 1.0 else opn).append(p_)
    used = [False] * len(opn)
    for a_ in range(len(opn)):
        if used[a_]: continue
        used[a_] = True; cur = opn[a_]; grown = True
        while grown and math.hypot(*(cur[0][0] - cur[0][-1])) > 1.0:
            grown = False
            for b_ in range(len(opn)):
                if used[b_]: continue
                if math.hypot(*(opn[b_][0][0] - cur[0][-1])) <= 0.10:
                    cur = [np.vstack([cur[0], opn[b_][0][1:]]), cur[1] + opn[b_][1], cur[2] + opn[b_][2]]; used[b_] = True; grown = True; break
        if len(cur[0]) >= 4 and math.hypot(*(cur[0][0] - cur[0][-1])) <= 1.0: closed.append(cur)
        else: skipped[0] += 1
    for pts, lo, li in closed:
        (out if lo >= li else inn).append(pts)
    R["loops"] = (out, inn, skipped)
    return R["loops"]


def inside_count(Pp, loops):
    c = np.zeros(len(Pp), int)
    for poly in loops:
        x0, y0 = poly[:-1, 0], poly[:-1, 1]; x1, y1 = poly[1:, 0], poly[1:, 1]
        x0 = np.r_[x0, poly[-1, 0]]; y0 = np.r_[y0, poly[-1, 1]]; x1 = np.r_[x1, poly[0, 0]]; y1 = np.r_[y1, poly[0, 1]]
        bb = (Pp[:, 0] >= poly[:, 0].min()) & (Pp[:, 0] <= poly[:, 0].max()) & (Pp[:, 1] >= poly[:, 1].min()) & (Pp[:, 1] <= poly[:, 1].max())
        q = np.where(bb)[0]
        if not len(q): continue
        px = Pp[q, 0][:, None]; py = Pp[q, 1][:, None]
        cond = (y0[None, :] > py) != (y1[None, :] > py)
        xi = x0[None, :] + (py - y0[None, :]) * (x1 - x0)[None, :] / np.where(y1 - y0 == 0, 1e-12, y1 - y0)[None, :]
        cr = (cond & (px < xi)).sum(1) % 2
        c[q] += cr
    return c


def contained(R, idx, wl):
    """road indices idx of R: every 0.10 sample inside the innermost (inner-wall) loop of its region. With wall_loops wl,
    a region's loops nest at depths 0..wl-1 and a hole's loops at wl..2wl-1 (its innermost wall at the hole edge), so a
    point lies in the infill area iff the number of closed wall loops holding it is == wl (mod 2 wl)"""
    out, inn, _ = wall_loops(R)
    res = []
    for i in idx:
        own, t, Pp, L, n = samp(R["A"][i:i + 1], 0.10)
        c = inside_count(Pp, out + inn)
        ok = (c % (2 * wl)) == wl
        res.append((i, bool(ok.all()), float((~ok).mean())))
    return res


# ---------------------------------------------------------------------------------------------- G-SUP per course
def coverage(R, prev, gap, alt_itf=None):
    """supported model samples of course R: (bins dict bin->length, sample arrays for runs)"""
    km = np.where(R["keep"] & (R["cls"] != 2))[0]
    if not len(km) or gap is None: return {}, None
    ii, itr = tree_itf(gap) if alt_itf is None else alt_itf
    if itr is None: return {}, None
    X = R["A"][km]; own, t, Pp, L, n = samp(X, 0.10); w = (L / n)[own]
    pts = shapely.points(Pp)
    a, _ = itr.query(pts, predicate="dwithin", distance=0.30)
    near = np.zeros(len(Pp), bool); near[a] = True
    sup = near.copy()
    if prev is not None and near.any():
        im, mtr = tree_model(prev)
        if mtr is not None:
            q = np.where(near)[0]
            a2, _ = mtr.query(pts[q], predicate="dwithin", distance=0.25)
            over = np.zeros(len(q), bool); over[a2] = True
            sup[q[over]] = False
    bx = M.to_body(Pp)[:, 0]; b = np.floor(bx / 20.0).astype(int)
    bins = defaultdict(float)
    if sup.any():
        np_b = b[sup]; np_w = w[sup]
        for k_ in np.unique(np_b): bins[int(k_)] += float(np_w[np_b == k_].sum())
    return dict(bins), dict(km=km, own=own, Pp=Pp, w=w, sup=sup)


def runs_of(R, cov, minlen=2.0):
    """contiguous supported runs along chains: list of (sample index array, length)"""
    if cov is None or not cov["sup"].any(): return []
    km, own, sup, w = cov["km"], cov["own"], cov["sup"], cov["w"]
    ridx = km[own]
    brk = np.ones(len(sup), bool); brk[0] = True
    same = (ridx[1:] == ridx[:-1]) | ((ridx[1:] == ridx[:-1] + 1) & (R["ch"][ridx[1:]] == R["ch"][ridx[:-1]]))
    brk[1:] = ~same
    out = []; cur = []
    for k in range(len(sup)):
        if brk[k] or not sup[k]:
            if cur: out.append(np.array(cur)); cur = []
        if sup[k]: cur.append(k)
    if cur: out.append(np.array(cur))
    return [(r, float(w[r].sum())) for r in out if w[r].sum() >= minlen]


def frac_supported(Pp, w, gap, alt_itf=None):
    if gap is None: return 0.0
    ii, itr = tree_itf(gap) if alt_itf is None else alt_itf
    if itr is None: return 0.0
    a, _ = itr.query(shapely.points(Pp), predicate="dwithin", distance=0.30)
    s = np.zeros(len(Pp), bool); s[a] = True
    return float(w[s].sum() / max(w.sum(), 1e-12))


def feet(R, prev, extra=None):
    """foot samples of the support roads of course R over the model of prev: array (bx, by, bz, visible, area)"""
    A = R["A"]; ks = np.where(R["keep"] & (R["cls"] == 2))[0]
    X = A[ks]; Lx = R["L"][ks]
    if extra is not None: X = np.vstack([X, extra]); Lx = np.r_[Lx, np.hypot(extra[:, 2] - extra[:, 0], extra[:, 3] - extra[:, 1])]
    if not len(X) or prev is None: return np.zeros((0, 5))
    im, mtr = tree_model(prev)
    if mtr is None: return np.zeros((0, 5))
    own, t, Pp, L, n = samp(X, 0.10)
    nn = mtr.query_nearest(shapely.points(Pp), max_distance=0.25, all_matches=False)
    s = nn[0]
    if not len(s): return np.zeros((0, 5))
    role = prev["ro"][im[nn[1]]]
    vis = np.isin(role, ("Top surface", "Outer wall")).astype(float)
    wd = width(X[own[s], 4], Lx[own[s]], R["h"]); area = wd * (L / n)[own[s]]
    b = M.to_body(Pp[s]); bz = np.full(len(s), R["z"] + M.DZ - 0.06)
    return np.c_[b, bz, vis, area]


# ---------------------------------------------------------------------------------------------- per-course analysis
def new_acc():
    return dict(skin={s: dict(n=0, bh=0, be=0, h=0.0, e=0.0, ex=[]) for s in ("N15", "N12")},
                intr={s: dict(n=0, idf=[], ps=0, sm=0, psmax=0.0, smmax=0.0, vps=0) for s in ("N15", "N12")},
                sup={s: dict(n=0, bh=0, h=0.0, fps=0, fpmax=0.0, vfps=0, vfpmax=0.0, fps140=0, vfps140=0, frows=[]) for s in ("N15", "N12")},
                dens={"N15": defaultdict(float), "N12": defaultdict(float), "V": defaultdict(float)},
                mat={"N15": defaultdict(float), "N12": defaultdict(float), "V": defaultdict(float)},
                cov={"N15": defaultdict(float), "N12": defaultdict(float)}, runs=[], feet={"N15": [], "N12": []},
                bcount=[], bun={"N15": [], "N12": []}, banch=[], banch12=[], banchA6=[], cont={"N15": [], "N12": []}, loopskip=[0, 0],
                flowfail=[])


def analyze(acc, RA, RB, prevA, prevB, gapA, gapB, mode, sA=None, wl=3):
    """mode 'full' (all reads) or 'skin' (G-DRIFT-SKIN only). sA: E factors on RA (variant for E-only controls)."""
    z = RA["z"]; bz = z + M.DZ - 0.06
    for X, Y, side, sx, sy in ((RA, RB, "N15", sA, None), (RB, RA, "N12", None, sA)):
        k = np.where(X["keep"])[0]
        if mode == "skin": k = k[X["cls"][k] == 0]
        if not len(k): continue
        Xk = X["A"][k]; ck = X["cls"][k]
        h = hdir(Xk, Y)
        dsum, pmax, mlen, vsum, vpmax = dedir(Xk, X["ro"][k], Y, sx[k] if sx is not None else None, sy)
        # skin
        m = ck == 0; S = acc["skin"][side]
        if m.any():
            S["n"] += int(m.sum()); bh = h[m] > H_LIM; be = dsum[m] > DE_LIM
            S["bh"] += int(bh.sum()); S["be"] += int((be & ~bh).sum()); S["h"] = max(S["h"], float(h[m].max())); S["e"] = max(S["e"], float(dsum[m].max()))
            for q in np.where(m)[0][bh | be][:max(0, 8 - len(S["ex"]))]:
                S["ex"].append(dict(z=z, role=X["ro"][k[q]], body=[round(float(v), 2) for v in M.to_body([[0.5 * (Xk[q, 0] + Xk[q, 2]), 0.5 * (Xk[q, 1] + Xk[q, 3])]])[0]] + [round(bz, 2)], h=round(float(h[q]), 4), dE=round(float(dsum[q]), 5)))
        if mode == "skin": continue
        # interior
        m = ck == 1; I = acc["intr"][side]
        if m.any():
            I["n"] += int(m.sum())
            q = np.where(m)[0]; Lq = X["L"][k[q]]
            idf = (h[q] > H_LIM) | (dsum[q] > DE_LIM)
            psf = (Lq >= 1.0) & (pmax[q] > PS_LIM); smf = dsum[q] > DE_LIM
            I["ps"] += int(psf.sum()); I["sm"] += int(smf.sum())
            if (Lq >= 1.0).any(): I["psmax"] = max(I["psmax"], float(pmax[q][Lq >= 1.0].max()))
            I["smmax"] = max(I["smmax"], float(dsum[q].max()))
            if vpmax is not None: I["vps"] += int(((Lq >= 1.0) & (vpmax[q] > PS_LIM)).sum())
            bad = q[idf | psf]
            if len(bad):
                bm = M.to_body(np.c_[0.5 * (Xk[bad, 0] + Xk[bad, 2]), 0.5 * (Xk[bad, 1] + Xk[bad, 3])])
                cres = {i: (ok, fr) for i, ok, fr in contained(X, k[bad], wl)}
                for n_, qq in enumerate(bad):
                    ok, fr = cres[k[qq]]
                    row = dict(side=side, z=z, role=X["ro"][k[qq]], body=[round(float(bm[n_, 0]), 2), round(float(bm[n_, 1]), 2), round(bz, 2)],
                               L=round(float(X["L"][k[qq]]), 3), h=round(float(h[qq]), 4), dE=round(float(dsum[qq]), 5), pmax=round(float(pmax[qq]), 6),
                               mlen=round(float(mlen[qq]), 3), ident=bool(idf[np.searchsorted(q, qq)]), flow=bool(psf[np.searchsorted(q, qq)] or smf[np.searchsorted(q, qq)]),
                               contained=ok, out_frac=round(fr, 3))
                    I["idf"].append(row)
                    acc["cont"][side].append(ok)
        # support identity INFO and support flow
        m = ck == 2; U = acc["sup"][side]
        if m.any():
            U["n"] += int(m.sum()); U["bh"] += int((h[m] > H_LIM).sum()); U["h"] = max(U["h"], float(h[m].max()))
            mm = m & (mlen > 0)
            U["fps"] += int((pmax[mm] > PS_LIM).sum()); U["fpmax"] = max(U["fpmax"], float(pmax[mm].max()) if mm.any() else 0.0)
            for q in np.where(mm & (pmax > PS_LIM))[0]:   # D6 log: role, z, body of every flagged support road
                U["frows"].append(dict(side=side, z=z, role=X["ro"][k[q]], body=body_of(Xk, q) + [round(bz, 2)], L=round(float(X["L"][k[q]]), 3), pmax=round(float(pmax[q]), 6)))
            b140 = mm & (X["bx"][k] >= 140.0) & (X["bx"][k] < 160.0)
            U["fps140"] += int((pmax[b140] > PS_LIM).sum())
            if vpmax is not None:
                U["vfps"] += int((vpmax[mm] > PS_LIM).sum()); U["vfpmax"] = max(U["vfpmax"], float(vpmax[mm].max()) if mm.any() else 0.0)
                U["vfps140"] += int((vpmax[b140] > PS_LIM).sum())
        # density / material (by road midpoint body X)
        b = np.floor(X["bx"][k] / 20.0).astype(int); e = Xk[:, 4]
        for c_, key in ((1, "dens"), (2, "mat")):
            mm = ck == c_
            for bb in np.unique(b[mm]):
                acc[key][side][int(bb)] += float(e[mm & (b == bb)].sum())
                if side == "N15" and sx is not None:
                    acc[key]["V"][int(bb)] += float((e * sx[k])[mm & (b == bb)].sum())
    if mode == "skin": return
    # bridges
    ixA, badA = bridge_match(RA, RB); ixB, badB = bridge_match(RB, RA)
    if len(ixA) != len(ixB): acc["bcount"].append((z, len(ixA), len(ixB)))
    for side, R_, bad in (("N15", RA, badA), ("N12", RB, badB)):
        for i in bad:
            acc["bun"][side].append(dict(z=z, body=[round(float(v), 2) for v in M.to_body([[0.5 * (R_["A"][i, 0] + R_["A"][i, 2]), 0.5 * (R_["A"][i, 1] + R_["A"][i, 3])]])[0]], L=round(float(R_["L"][i]), 3)))
    # anchoring: N15 by A7.1 (twin-relative; untwinned: A6 absolute); N12 absolute (INFO); A6 absolute N15 list kept (INFO)
    for side, R_, pv in (("N15", RA, prevA), ("N12", RB, prevB)):
        if pv is None: continue
        for i in np.where(R_["keep"] & (R_["ro"] == "Bridge"))[0]:
            f0, f1, full, _ = bridge_feet(R_, pv, i)
            if f0 >= 0.40 and f1 >= 0.40: continue
            row = dict(z=z, body=body_of(R_["A"], i), L=round(float(R_["L"][i]), 3), feet=[round(f0, 3), round(f1, 3)])
            if side == "N12": acc["banch12"].append(row); continue
            acc["banchA6"].append(row)
            j, hs = twin_of(RA, i, RB) if prevB is not None else (None, None)
            if j is None:
                row.update(rule="A6 absolute (no N12 twin)", twin=None); acc["banch"].append(dict(row)); continue
            t0, t1, tfull, _ = bridge_feet(RB, prevB, j)
            row.update(rule="A7.1 twin", twin=dict(body=body_of(RB["A"], j), L=round(float(RB["L"][j]), 3), haus=round(hs, 4), feet=[round(t0, 3), round(t1, 3)]))
            acc["banchA6"][-1] = row
            if not a71_ok(f0, f1, t0, t1): acc["banch"].append(dict(row))
    # G-SUP coverage, runs, feet
    covA, sA_ = coverage(RA, prevA, gapA); covB, sB_ = coverage(RB, prevB, gapB)
    for kk, v in covA.items(): acc["cov"]["N15"][kk] += v
    for kk, v in covB.items(): acc["cov"]["N12"][kk] += v
    for r, Lr in runs_of(RB, sB_):
        fr = frac_supported(sB_["Pp"][r], sB_["w"][r], gapA)
        c0 = M.to_body(sB_["Pp"][r[[0]]])[0]
        acc["runs"].append(dict(z=z, body=[round(float(c0[0]), 2), round(float(c0[1]), 2), round(bz, 2)], L=round(Lr, 3), frac=round(fr, 4)))
    acc["feet"]["N15"].append(feet(RA, prevA)); acc["feet"]["N12"].append(feet(RB, prevB))


def gap_of(hist, z, h, topz):
    tgt = z - h - topz
    best = None
    for R in hist:
        if abs(R["z"] - tgt) <= 0.03 and (best is None or abs(R["z"] - tgt) < abs(best["z"] - tgt)): best = R
    return best


# ---------------------------------------------------------------------------------------------- settings
SUPKEYS = lambda k: k.startswith(("support_", "tree_support_")) or k in ("enable_support", "raft_layers", "independent_support_layer_height")


def proj_settings(p):
    z = zipfile.ZipFile(p); ps = json.loads(z.read("Metadata/project_settings.config"))
    eff = {k: (v if isinstance(v, str) else json.dumps(v)) for k, v in ps.items() if SUPKEYS(k)}
    r = ET.fromstring(z.read("Metadata/model_settings.config")); objs = []
    for o in r.findall("object"):
        md = {m.get("key"): m.get("value") for m in o.findall("metadata")}
        objs.append(md.get("name"))
        for k, v in md.items():
            if SUPKEYS(k): eff[k] = v
        for pt in o.findall("part"):
            for m in pt.findall("metadata"):
                if SUPKEYS(m.get("key")): eff["part:%s:%s" % (pt.get("id"), m.get("key"))] = m.get("value")
    return eff, objs


def gcode_settings(spec):
    fh = P.open_plate(spec); cfg = {}; inb = False
    for raw in fh:
        s = raw.decode("ascii", "ignore").rstrip("\n")
        if "CONFIG_BLOCK_START" in s: inb = True; continue
        if "CONFIG_BLOCK_END" in s: break
        if inb and s.startswith("; ") and " = " in s:
            k, v = s[2:].split(" = ", 1)
            if SUPKEYS(k): cfg[k] = v
    fh.close(); return cfg


def diff(a, b):
    return sorted((k, a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k))


# ---------------------------------------------------------------------------------------------- verdicts
def bins_ok_dens(acc, key="N15"):
    rows = []; ok = True
    for b in sorted(set(acc["dens"]["N15"]) | set(acc["dens"]["N12"])):
        x0, x1 = 20 * b, 20 * b + 20
        near = any(not (x1 <= lo or x0 >= hi) for lo, hi in NEAR)
        e15 = acc["dens"][key].get(b, 0.0); e12 = acc["dens"]["N12"].get(b, 0.0)
        r = (e15 - e12) / e12 if e12 else (0.0 if not e15 else 9.9)
        g = (not near) and abs(r) > 0.01
        ok &= not g
        rows.append((x0, x1, round(e15, 3), round(e12, 3), round(100 * r, 3), "report" if near else ("FAIL" if g else "ok")))
    return ok, rows


def sup_verdict(acc, sets_diff, matkey="N15", runs_override=None, feet15_extra=None):
    out = {}
    out["settings"] = not sets_diff
    cv = []; okc = True
    for b in sorted(set(acc["cov"]["N15"]) | set(acc["cov"]["N12"])):
        a, c = acc["cov"]["N15"].get(b, 0.0), acc["cov"]["N12"].get(b, 0.0)
        g = a >= 0.98 * c; okc &= g
        cv.append((20 * b, round(a, 2), round(c, 2), round(a / c, 4) if c else None, "ok" if g else "FAIL"))
    runs = runs_override if runs_override is not None else acc["runs"]
    rbad = [r for r in runs if r["frac"] < 0.90]
    out["coverage"] = okc and not rbad
    F15 = np.vstack(acc["feet"]["N15"] + ([feet15_extra] if feet15_extra is not None else [])) if acc["feet"]["N15"] else np.zeros((0, 5))
    F12 = np.vstack(acc["feet"]["N12"]) if acc["feet"]["N12"] else np.zeros((0, 5))
    vis = F15[F15[:, 3] > 0] if len(F15) else F15
    if len(vis):
        if len(F12): d, _ = cKDTree(F12[:, :3]).query(vis[:, :3]); newvis = vis[d > 2.0]
        else: newvis = vis
    else: newvis = np.zeros((0, 5))
    fa = {}; okf = len(newvis) == 0
    for side, F in (("N15", F15), ("N12", F12)):
        for b in np.unique(np.floor(F[:, 0] / 20).astype(int)) if len(F) else []:
            fa.setdefault(int(b), [0.0, 0.0])[0 if side == "N15" else 1] += float(F[np.floor(F[:, 0] / 20).astype(int) == b, 4].sum())
    frows = []
    for b, (a, c) in sorted(fa.items()):
        g = a <= 1.05 * c + 1e-12; okf &= g; frows.append((20 * b, round(a, 4), round(c, 4), "ok" if g else "FAIL"))
    out["feet"] = okf
    gpe = AFIL * 1.26 / 1000.0
    t15 = sum(acc["mat"][matkey].values()); t12 = sum(acc["mat"]["N12"].values())
    mrows = []; okm = abs(t15 - t12) <= 0.02 * t12
    for b in sorted(set(acc["mat"][matkey]) | set(acc["mat"]["N12"])):
        a, c = acc["mat"][matkey].get(b, 0.0), acc["mat"]["N12"].get(b, 0.0)
        tol = max(0.10 * c, 0.02 / gpe); g = abs(a - c) <= tol; okm &= g
        mrows.append((20 * b, round(a * gpe, 4), round(c * gpe, 4), "ok" if g else "FAIL"))
    U15, U12 = acc["sup"]["N15"], acc["sup"]["N12"]
    if matkey == "V": fl = U15["vfps"] + U12["vfps"]; flm = max(U15["vfpmax"], U12["vfpmax"])
    else: fl = U15["fps"] + U12["fps"]; flm = max(U15["fpmax"], U12["fpmax"])
    out["material"] = okm and fl == 0
    out["detail"] = dict(cov=cv, rbad=rbad, nruns=len(runs), newvis=len(newvis), newvis_ex=[[round(float(v), 2) for v in r[:3]] for r in newvis[:6]], nfeet=(len(F15), len(F12)), nvis=len(vis), feetbins=frows,
                         tot=(round(t15 * gpe, 4), round(t12 * gpe, 4), round(100 * (t15 - t12) / t12, 3) if t12 else None), matbins=mrows, flow=(fl, flm))
    out["ok"] = out["settings"] and out["coverage"] and out["feet"] and out["material"]
    return out


def int_verdict(acc, denskey="N15", flowvar=False):
    I15, I12 = acc["intr"]["N15"], acc["intr"]["N12"]
    br = not acc["bcount"] and not acc["bun"]["N15"] and not acc["bun"]["N12"] and not acc["banch"]
    dok, drows = bins_ok_dens(acc, denskey)
    if flowvar: fl = I15["vps"] + I12["vps"] + I15["sm"] + I12["sm"]
    else: fl = I15["ps"] + I12["ps"] + I15["sm"] + I12["sm"]
    cont = all(acc["cont"]["N15"]) and all(acc["cont"]["N12"])
    return dict(ok=br and dok and fl == 0 and cont, bridges=br, dens=dok, drows=drows, flow=fl == 0, nflow=fl, cont=cont)


def skin_ok(acc):
    return all(acc["skin"][s]["bh"] == 0 and acc["skin"][s]["be"] == 0 for s in ("N15", "N12"))


# ---------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("n15"); ap.add_argument("n12"); ap.add_argument("--n15-proj", required=True); ap.add_argument("--n12-proj", required=True)
    ap.add_argument("--log", required=True); ap.add_argument("--json"); ap.add_argument("--zmax", type=float); ap.add_argument("--zmin", type=float, default=-1.0); ap.add_argument("--no-self", action="store_true")
    ap.add_argument("--dispo-log"); ap.add_argument("--dispo-json")
    a = ap.parse_args()
    LOGF[0] = a.log; open(a.log, "w").close()
    info("A6 drift reader (drift_a6.py): N15 %s vs N12 %s; projects %s / %s; masks (body) %s%s" % (a.n15, a.n12, a.n15_proj, a.n12_proj, P.MASKS, "; zmax %.2f (PARTIAL TEST)" % a.zmax if a.zmax else ""))
    # settings
    e15, o15 = proj_settings(a.n15_proj); e12, o12 = proj_settings(a.n12_proj)
    g15, g12 = gcode_settings(a.n15), gcode_settings(a.n12)
    sd = diff(e15, e12) + [("gcode:" + k, x, y) for k, x, y in diff(g15, g12)]
    TOPZ = float(e15.get("support_top_z_distance")); WL = 3
    info("G-SUP settings: effective P1F support keys %d (project process + object override; objects N15 %s / N12 %s) + G-code config support keys %d; support_type %s, top z %s, build-plate-only %s, threshold %s; diff %s" % (
        len(e15), o15, o12, len(g15), e15.get("support_type"), e15.get("support_top_z_distance"), e15.get("support_on_build_plate_only"), e15.get("support_threshold_angle"), sd or "empty"))
    e15c = dict(e15); e15c["support_top_z_distance"] = "0.20"
    sdc = diff(e15c, e12)
    ACC, SELF, SPL, T10 = new_acc(), new_acc(), new_acc(), new_acc()
    import a7_dispo as A7
    DP = A7.Dispo()
    fa, fb = P.open_plate(a.n15), P.open_plate(a.n12)
    ga, gb = P.courses(fa, zmax=a.zmax), P.courses(fb, zmax=a.zmax)
    histA, histB = [], []; zprev = 0.0; ncourse = 0; tcz = [0, 0]; tower = []; gapc = [0, 0]; un = []
    C = {}   # control state
    while True:
        x = next(ga, None); y = next(gb, None)
        if x is None or y is None:
            if (x is None) != (y is None): un.append(("course count differs",))
            break
        za, rowsA = x; zb, rowsB = y
        if abs(za - zb) > 1e-4: un.append(("course z", za, zb)); break
        ncourse += 1
        ta = sum(1 for r in rowsA if r[5].startswith("Prime tower")); tb = sum(1 for r in rowsB if r[5].startswith("Prime tower"))
        tcz[0] += ta > 0; tcz[1] += tb > 0
        if ta != tb: tower.append((za, ta, tb))
        gapc[0] += sum(1 for r in rowsA if r[5].startswith("Gap")); gapc[1] += sum(1 for r in rowsB if r[5].startswith("Gap"))
        h = round(za - zprev, 4); zprev = za
        RA, RB = mkrec(za, h, rowsA), mkrec(za, h, rowsB)
        pA = histA[-1] if histA else None; pB = histB[-1] if histB else None
        gA = gap_of(histA, za, h, TOPZ); gB = gap_of(histB, za, h, TOPZ)
        if za < a.zmin - 1e-6:   # partial test only: history kept, no read
            histA.append(RA); histB.append(RB); histA = histA[-6:]; histB = histB[-6:]; continue
        # E-only variants (C-INT-DENS sparse +2 %, C-SUP-MAT support +10 %, bin X 140-160)
        inb = (RA["bx"] >= 140.0) & (RA["bx"] < 160.0)
        sA = np.ones(len(RA["A"])); sA[inb & (RA["ro"] == "Sparse infill")] = 1.02; sA[inb & (RA["cls"] == 2)] = 1.10
        nb = (len(ACC["bun"]["N15"]), len(ACC["bun"]["N12"]), len(ACC["banch"]), len(ACC["intr"]["N15"]["idf"]), len(ACC["intr"]["N12"]["idf"]), len(ACC["runs"]))
        analyze(ACC, RA, RB, pA, pB, gA, gB, "full", sA=sA, wl=WL)
        # A7.2 record of this course's new failing rows (D1-D5 conditions; C-D2 / C-D3 / C-D5 constructed on their sites)
        DP.on_course(za, RA, RB, pA, pB, gA, gB, bun={"N15": ACC["bun"]["N15"][nb[0]:], "N12": ACC["bun"]["N12"][nb[1]:]}, banch=ACC["banch"][nb[2]:],
                     flow=[r for r in ACC["intr"]["N15"]["idf"][nb[3]:] + ACC["intr"]["N12"]["idf"][nb[4]:] if r["flow"]], rbad=[r for r in ACC["runs"][nb[5]:] if r["frac"] < 0.90])
        if not a.no_self:
            analyze(SELF, RB, RB, pB, pB, gB, gB, "full", wl=WL)
        # C-SPLIT: every N15 Outer-wall road split at its midpoint
        ow = RA["ro"] == "Outer wall"
        if ow.any():
            Aw = RA["A"][ow]; mid = 0.5 * (Aw[:, :2] + Aw[:, 2:4])
            S1 = np.c_[Aw[:, :2], mid, Aw[:, 4] / 2]; S2 = np.c_[mid, Aw[:, 2:4], Aw[:, 4] / 2]
            RS = finish(dict(z=za, h=h, A=np.vstack([RA["A"][~ow], S1, S2]), ro=np.r_[RA["ro"][~ow], RA["ro"][ow], RA["ro"][ow]], ch=np.r_[RA["ch"][~ow], RA["ch"][ow], RA["ch"][ow]]))
        else: RS = RA
        analyze(SPL, RS, RB, None, None, None, None, "skin")
        RT = finish(dict(z=za, h=h, A=RA["A"] + np.array([0.10, 0, 0.10, 0, 0]), ro=RA["ro"], ch=RA["ch"]))
        analyze(T10, RT, RB, None, None, None, None, "skin")
        # ---- local controls
        if "skin006" not in C and za >= 30.0:
            q = np.where(RA["keep"] & (RA["ro"] == "Outer wall") & (RA["bx"] >= 140) & (RA["bx"] <= 200))[0]
            if len(q):
                i = q[np.argmax(RA["L"][q])]; d = RA["A"][i, 2:4] - RA["A"][i, :2]; nrm = np.array([-d[1], d[0]]) / np.hypot(*d)
                A2 = RA["A"].copy(); A2[i, :2] += 0.06 * nrm; A2[i, 2:4] += 0.06 * nrm
                R2 = finish(dict(z=za, h=h, A=A2, ro=RA["ro"], ch=RA["ch"])); acc2 = new_acc(); base = new_acc()
                analyze(acc2, R2, RB, None, None, None, None, "skin"); analyze(base, RA, RB, None, None, None, None, "skin")
                hi = hdir(A2[i:i + 1], RB)[0]
                C["skin006"] = dict(z=za, body=[round(float(v), 2) for v in M.to_body([0.5 * (RA["A"][i, :2] + RA["A"][i, 2:4])])[0]], L=round(float(RA["L"][i]), 3), h=round(float(hi), 4),
                                    base=(base["skin"]["N15"]["bh"] + base["skin"]["N12"]["bh"] + base["skin"]["N15"]["be"] + base["skin"]["N12"]["be"]),
                                    ctl=(acc2["skin"]["N15"]["bh"] + acc2["skin"]["N12"]["bh"] + acc2["skin"]["N15"]["be"] + acc2["skin"]["N12"]["be"]))
        if "de3" not in C and abs(za - 42.56) < 1e-3:
            for tag, RX, RY in (("pair", RA, RB), ("self", RB, RB)):
                q = np.where(RX["keep"] & (RX["ro"] == "Floating vertical shell"))[0]
                if not len(q): continue
                bm = M.to_body(np.c_[0.5 * (RX["A"][q, 0] + RX["A"][q, 2]), 0.5 * (RX["A"][q, 1] + RX["A"][q, 3])])
                i = q[np.argmin(np.hypot(bm[:, 0] - 244.27, bm[:, 1] + 7.81))]
                s = np.ones(len(RX["A"])); s[i] = 1.03
                X1 = RX["A"][i:i + 1]; c1 = RX["ro"][i:i + 1]
                d0 = dedir(X1, c1, RY); d1 = dedir(X1, c1, RY, sx=s[i:i + 1])
                # reverse direction: RY roads near the road, against RX with the factor
                near = RY["tree"].query(lines(X1), predicate="dwithin", distance=0.10)[1] if tree_all(RY) is not None else []
                rv0 = dedir(RY["A"][near], RY["ro"][near], RX); rv1 = dedir(RY["A"][near], RY["ro"][near], RX, sy=s)
                C.setdefault("de3", {})[tag] = dict(z=za, body=[round(float(v), 2) for v in M.to_body([0.5 * (RX["A"][i, :2] + RX["A"][i, 2:4])])[0]], L=round(float(RX["L"][i]), 3), E=round(float(RX["A"][i, 4]), 5),
                                                     base=(round(float(d0[0][0]), 5), round(float(d0[1][0]), 6)), ctl=(round(float(d1[3][0]), 5), round(float(d1[4][0]), 6)),
                                                     rev=(round(float(rv0[0].max()) if len(near) else 0, 5), round(float(rv1[3].max()) if len(near) else 0, 5)))
        if "banch" not in C and abs(za - 11.72) < 1e-3 and pA is not None:
            q = np.where(RA["keep"] & (RA["ro"] == "Bridge"))[0]
            if len(q):
                bm = M.to_body(np.c_[0.5 * (RA["A"][q, 0] + RA["A"][q, 2]), 0.5 * (RA["A"][q, 1] + RA["A"][q, 3])])
                i = q[np.argmin(np.hypot(bm[:, 0] - 21.27, bm[:, 1] - 0.0) + 10 * np.abs(RA["L"][q] - 5.904))]
                f0, f1, full, footP = bridge_feet(RA, pA, i)
                # control construction (fixed after the full read: deleting the roads under the first foot only let the
                # chain walk find the next backed stretch as the anchor, 4.176 -> 3.554, BROKEN): delete the prior-course
                # roads under each start-side foot the walk finds, until that end has no foot >= 0.40 (at most 25 rounds)
                drop = np.zeros(0, int); tr = STRtree(lines(pA["A"])); g0, g1, gfull, gP = f0, f1, full, footP; nit = 0
                while g0 >= 0.40 and len(gP) and nit < 25:
                    drop = np.unique(np.r_[drop, tr.query(shapely.points(gP), predicate="dwithin", distance=0.60)[1]])
                    g0, g1, gfull, gP = bridge_feet(RA, pA, i, drop_prev=drop); nit += 1
                j, hs = twin_of(RA, i, RB) if pB is not None else (None, None)
                tw = (bridge_feet(RB, pB, j)[:2] + (body_of(RB["A"], j), round(hs, 4))) if j is not None else None
                C["banch"] = dict(z=za, body=[round(float(v), 2) for v in M.to_body([0.5 * (RA["A"][i, :2] + RA["A"][i, 2:4])])[0]], L=round(float(RA["L"][i]), 3),
                                  base=(round(f0, 3), round(f1, 3), full), ctl=(round(g0, 3), round(g1, 3), gfull), ndrop=int(len(drop)), nit=nit,
                                  twin=(round(tw[0], 3), round(tw[1], 3), tw[2], tw[3]) if tw else None)
        if "btmax" not in C and abs(za - 2.48) < 1e-3 and pA is not None:
            # C-BR-TWIN-MAX (A7): the z 2.48 (100.12, 0.63) L 2.8 bridge, feet [0.0, 12.667], twin min foot 0.0: delete the prior
            # course roads under its max-foot end (within 0.60 of the foot samples the chain walk finds) until max foot < 0.37
            q = np.where(RA["keep"] & (RA["ro"] == "Bridge"))[0]
            if len(q):
                bm = M.to_body(np.c_[0.5 * (RA["A"][q, 0] + RA["A"][q, 2]), 0.5 * (RA["A"][q, 1] + RA["A"][q, 3])])
                dd = np.hypot(bm[:, 0] - 100.12, bm[:, 1] - 0.63) + 10 * np.abs(RA["L"][q] - 2.8); k_ = int(np.argmin(dd)); i = int(q[k_])
                if dd[k_] <= 0.30:
                    g = bridge_feet(RA, pA, i, after=True); f0, f1 = g[0], g[1]; sd_ = 1 if f1 >= f0 else 0
                    j, hs = twin_of(RA, i, RB) if pB is not None else (None, None)
                    tw = bridge_feet(RB, pB, j)[:2] if j is not None else None
                    drop = np.zeros(0, int); tr = STRtree(lines(pA["A"])); nit = 0
                    while max(g[0], g[1]) >= 0.37 and len(g[3 + sd_]) and nit < 25:
                        drop = np.unique(np.r_[drop, tr.query(shapely.points(g[3 + sd_]), predicate="dwithin", distance=0.60)[1]])
                        g = bridge_feet(RA, pA, i, drop_prev=drop, after=True); nit += 1
                    C["btmax"] = dict(z=za, body=body_of(RA["A"], i), L=round(float(RA["L"][i]), 3), base=(round(f0, 3), round(f1, 3)), ctl=(round(g[0], 3), round(g[1], 3)),
                                      twin=(round(tw[0], 3), round(tw[1], 3), body_of(RB["A"], j), round(hs, 4)) if tw else None, ndrop=int(len(drop)), nit=nit, end="after" if sd_ else "before")
        if "bshift" not in C:
            q = np.where(RA["keep"] & (RA["ro"] == "Bridge") & (RA["bx"] > 40.0) & (RA["L"] >= 2.0))[0]
            if len(q):
                hq = hdir(RA["A"][q], RB); q = q[hq <= 0.001]
            if len(q):
                i = q[np.argmax(RA["L"][q])]
                ixA, bad0 = bridge_match(RA, RB)
                d = RA["A"][i, 2:4] - RA["A"][i, :2]; u = d / np.hypot(*d)
                A2 = RA["A"].copy(); A2[i, :2] += 0.30 * u; A2[i, 2:4] += 0.30 * u
                R2 = finish(dict(z=za, h=h, A=A2, ro=RA["ro"], ch=RA["ch"]))
                ixB, bad1 = bridge_match(R2, RB); jx, bad2 = bridge_match(RB, R2)
                C["bshift"] = dict(z=za, body=[round(float(v), 2) for v in M.to_body([0.5 * (RA["A"][i, :2] + RA["A"][i, 2:4])])[0]], L=round(float(RA["L"][i]), 3),
                                   base=(i in bad0), ctl=(i in bad1), n12un=len(bad2))
        if "intout" not in C and za >= 30.0:
            q = np.where(RA["keep"] & (RA["ro"] == "Sparse infill") & (RA["bx"] >= 140) & (RA["bx"] < 160) & (RA["L"] >= 0.8))[0]
            wo = np.where(RA["ro"] == "Outer wall")[0]
            if len(q) and len(wo):
                trw = STRtree(lines(RA["A"][wo]))
                for i in q:
                    mp = shapely.points(0.5 * (RA["A"][i, :2] + RA["A"][i, 2:4]))
                    j = wo[trw.query_nearest(shapely.points([0.5 * (RA["A"][i, :2] + RA["A"][i, 2:4])]), all_matches=False)[1][0]]
                    dw = RA["A"][j, 2:4] - RA["A"][j, :2]; dr = RA["A"][i, 2:4] - RA["A"][i, :2]
                    ang = math.degrees(math.acos(min(1.0, abs(np.dot(dw, dr)) / (np.hypot(*dw) * np.hypot(*dr) + 1e-12))))
                    if ang < 30: continue
                    tp = shapely.line_interpolate_point(lines(RA["A"][j:j + 1])[0], shapely.line_locate_point(lines(RA["A"][j:j + 1])[0], mp))
                    off = np.array([shapely.get_x(tp), shapely.get_y(tp)]) - 0.5 * (RA["A"][i, :2] + RA["A"][i, 2:4])
                    A2 = RA["A"].copy(); A2[i, :2] += off; A2[i, 2:4] += off
                    R2 = finish(dict(z=za, h=h, A=A2, ro=RA["ro"], ch=RA["ch"]))
                    hi = float(hdir(A2[i:i + 1], RB)[0]); ok = contained(R2, [i], WL)[0]
                    ok0 = contained(RA, [i], WL)[0]
                    C["intout"] = dict(z=za, body=[round(float(v), 2) for v in M.to_body([0.5 * (A2[i, :2] + A2[i, 2:4])])[0]], L=round(float(RA["L"][i]), 3), ang=round(ang, 1), h=round(hi, 4),
                                       base_contained=ok0[1], ctl_contained=ok[1], out_frac=round(ok[2], 3))
                    break
        q = np.where(RA["keep"] & (RA["ro"] == "Top surface") & (np.abs(RA["bx"] - 150.0) <= 2.0) & (RA["L"] >= 1.0))[0]
        if len(q): C["scar_prev"] = RA   # latest course with a Top-surface road at body X 150 +- 2 (P1F: z 45.20, the last course)
        if "cov" not in C and ACC["runs"]:
            cand = [r for r in ACC["runs"] if r["z"] == za and r["body"][0] >= 40 and r["frac"] >= 0.90]
            if cand and gA is not None:
                covB, sB_ = coverage(RB, pB, gB)
                for r_, Lr in runs_of(RB, sB_):
                    c0 = M.to_body(sB_["Pp"][r_[[0]]])[0]
                    if c0[0] < 40: continue
                    Pp = sB_["Pp"][r_]; w = sB_["w"][r_]
                    f0 = frac_supported(Pp, w, gA)
                    if f0 < 0.90: continue
                    ii, itr = tree_itf(gA)
                    hit = np.unique(itr.query(shapely.points(Pp), predicate="dwithin", distance=0.40)[1])
                    keepi = np.setdiff1d(np.arange(len(ii)), hit); ii2 = ii[keepi]
                    alt = (ii2, STRtree(lines(gA["A"][ii2])) if len(ii2) else None)
                    f1 = frac_supported(Pp, w, gA, alt_itf=alt)
                    d5c = DP.d5_row(za, dict(z=za, body=[round(float(c0[0]), 2), round(float(c0[1]), 2)], L=round(Lr, 3), frac=round(f1, 4)), RA, RB, pA, pB, gA, gB, ctl=False, alt_itf=alt, tag="offlist")
                    C["cov_d5"] = d5c
                    C["cov"] = dict(z=za, gapz=gA["z"], body=[round(float(c0[0]), 2), round(float(c0[1]), 2)], L=round(Lr, 3), base=round(f0, 4), ctl=round(f1, 4), ndel=int(len(hit)),
                                    runs=[dict(rr) for rr in ACC["runs"]])
                    for rr in C["cov"]["runs"]:
                        if rr["z"] == za and abs(rr["L"] - round(Lr, 3)) < 1e-6 and abs(rr["body"][0] - round(float(c0[0]), 2)) < 1e-6: rr["frac"] = round(f1, 4)
                    break
        RA["prev_keep"] = None
        histA.append(RA); histB.append(RB); histA = histA[-6:]; histB = histB[-6:]
        for R_ in (histA[:-1] + histB[:-1]):
            for kk in ("ctree", "tree", "dtree_k", "dtree_a", "btree"): R_.pop(kk, None)
        if ncourse % 25 == 0:
            emit("PROGRESS course %d z %.2f: skin N15 bad %d/%d; int idf %d; sup runs %d" % (ncourse, za, ACC["skin"]["N15"]["bh"], ACC["skin"]["N15"]["be"], len(ACC["intr"]["N15"]["idf"]), len(ACC["runs"])))
    fa.close(); fb.close()
    # C-SUP-SCAR: a 1.0 support road planted on the course above the Top-surface road at X 150 (a synthetic course record
    # holding only that road when the Top surface is on the last course)
    pT = C.pop("scar_prev", None)
    if pT is not None:
        q = np.where(pT["keep"] & (pT["ro"] == "Top surface") & (np.abs(pT["bx"] - 150.0) <= 2.0) & (pT["L"] >= 1.0))[0]
        i = q[np.argmin(np.abs(pT["bx"][q] - 150.0))]; d = pT["A"][i, 2:4] - pT["A"][i, :2]; u = d / np.hypot(*d); m0 = 0.5 * (pT["A"][i, :2] + pT["A"][i, 2:4])
        hS = 0.12; e = (0.42 - (1 - math.pi / 4) * hS) * hS * 1.0 / AFIL
        road = np.array([[*(m0 - 0.5 * u), *(m0 + 0.5 * u), e]])
        RS_ = finish(dict(z=round(pT["z"] + hS, 4), h=hS, A=np.zeros((0, 5)), ro=np.array([], dtype=object), ch=np.zeros(0, np.int64)))
        F = feet(RS_, pT, extra=road)
        C["scar"] = dict(z=RS_["z"], below=pT["z"], body=[round(float(v), 2) for v in M.to_body([m0])[0]], nfoot=len(F), F=F)
    raft = [P.cfg(a.n15, "raft_layers"), P.cfg(a.n12, "raft_layers")]
    struct = raft[0] == raft[1] == "0" and tcz[0] == tcz[1] and not tower and not un
    if UNKNOWN: info("roles not in the A6 class lists, read as SKIN: %s" % sorted(UNKNOWN))
    # ---------------- G-DRIFT-SKIN
    sk = skin_ok(ACC); S15, S12 = ACC["skin"]["N15"], ACC["skin"]["N12"]
    gate("G-DRIFT-SKIN", sk, "A6.3(a) Outer/Inner/Overhang wall, Top/Bottom surface, Gap infill, Brim outside the masks, both ways: N15 %d roads (H > 0.050: %d, dE-sum > 0.002: %d; max H %.4f, max dE %.5f), N12 %d roads (%d, %d; %.4f, %.5f); no band, no new mask; e.g. %s" % (
        S15["n"], S15["bh"], S15["be"], S15["h"], S15["e"], S12["n"], S12["bh"], S12["be"], S12["h"], S12["e"], (S15["ex"] + S12["ex"])[:4]))
    # ---------------- G-DRIFT-INT
    iv = int_verdict(ACC); I15, I12 = ACC["intr"]["N15"], ACC["intr"]["N12"]
    idf = I15["idf"] + I12["idf"]
    nid = [sum(1 for r in L_ if r["ident"]) for L_ in (I15["idf"], I12["idf"])]
    info("G-DRIFT-INT identity read (A6.3b, listed in full in the JSON): N15 %d of %d INT roads (H > 0.050 or dE-sum > 0.002), N12 %d of %d; by role N15 %s" % (
        nid[0], I15["n"], nid[1], I12["n"], dict(sorted(((r, sum(1 for x in I15["idf"] if x["ident"] and x["role"] == r)) for r in INT_R)))))
    for r in ACC["banchA6"]:
        r["n12_twin_unanchored"] = any(abs(q["z"] - r["z"]) < 1e-4 and abs(q["body"][0] - r["body"][0]) <= 0.02 and abs(q["body"][1] - r["body"][1]) <= 0.02 and abs(q["L"] - r["L"]) <= 0.01 for q in ACC["banch12"])
    ntw = sum(1 for r in ACC["banchA6"] if r["n12_twin_unanchored"])
    tw_ = [r for r in ACC["banchA6"] if r.get("twin")]
    info("A7.1 anchoring datum (drift_a6.py sha %s): A6 absolute N15 failures %d (INFO), of which with an N12 twin %d (feet identical as (min, max) %d, max |dfoot| %.3f; reversed print direction %d) and N12 absolute twin also flagged %d; untwinned %d; A7.1 failures %d %s" % (
        D_SHA, len(ACC["banchA6"]), len(tw_), sum(1 for r in tw_ if sorted(r["feet"]) == sorted(r["twin"]["feet"])),
        max([max(abs(a_ - b_) for a_, b_ in zip(sorted(r["feet"]), sorted(r["twin"]["feet"]))) for r in tw_] or [0.0]), sum(1 for r in tw_ if r["feet"] != r["twin"]["feet"]),
        ntw, len(ACC["banchA6"]) - len(tw_), len(ACC["banch"]), [(r["z"], r["body"], r["L"], r["feet"], r["rule"], r.get("twin")) for r in ACC["banch"]]))
    info("G-DRIFT-INT (1) bridges: per-course count differences (z, N15, N12) %s; N15 unmatched %d %s; N12 unmatched %d %s; N15 bridges not anchored at both ends (chain foot >= 0.40 at bite >= 0.030 on the prior course) %d, of which %d have an N12 twin (same z, body XY within 0.02, L within 0.01) also not anchored; e.g. %s; N12 not anchored (INFO) %d" % (
        ACC["bcount"] or "none", len(ACC["bun"]["N15"]), ACC["bun"]["N15"][:4], len(ACC["bun"]["N12"]), ACC["bun"]["N12"][:4], len(ACC["banch"]), ntw, ACC["banch"][:6], len(ACC["banch12"])))
    info("G-DRIFT-INT (2) INT E per 20 mm body-X bin (x0, x1, N15 E, N12 E, %%, verdict): %s" % iv["drows"])
    fl15 = sorted([r for r in I15["idf"] if r["flow"]], key=lambda r: -r["pmax"])
    info("G-DRIFT-INT (3) flow: INT roads >= 1.0 with matched-sample |dE/mm| > 0.0004: N15 %d (max %.6f), N12 %d (max %.6f); dE-sum > 0.002: N15 %d (max %.5f), N12 %d (max %.5f); worst N15 %s" % (
        I15["ps"], I15["psmax"], I12["ps"], I12["psmax"], I15["sm"], I15["smmax"], I12["sm"], I12["smmax"], [(r["role"], r["z"], r["body"], r["L"], r["pmax"], r["dE"]) for r in fl15[:6]]))
    nc = [sum(1 for v in ACC["cont"][s] if not v) for s in ("N15", "N12")]
    info("G-DRIFT-INT (4) containment (every 0.10 sample held by == wall_loops (mod 2 x wall_loops) closed wall loops, crossing number; wall_loops %d): failing INT roads tested N15 %d / N12 %d, outside N15 %d / N12 %d %s" % (
        WL, len(ACC["cont"]["N15"]), len(ACC["cont"]["N12"]), nc[0], nc[1], [(r["side"], r["role"], r["z"], r["body"], r["out_frac"]) for r in idf if not r["contained"]][:6]))
    gate("G-DRIFT-INT", iv["ok"], "A6.3(b): (1) bridges %s, (2) density %s, (3) flow %s (%d roads), (4) containment %s; identity read N15 %d / N12 %d roads" % (
        *["PASS" if v else "FAIL" for v in (iv["bridges"], iv["dens"])], "PASS" if iv["flow"] else "FAIL", iv["nflow"], "PASS" if iv["cont"] else "FAIL", nid[0], nid[1]))
    # ---------------- G-SUP
    sv = sup_verdict(ACC, sd); dt = sv["detail"]
    info("G-SUP (2) coverage per bin (x0, N15 mm, N12 mm, ratio): %s; N12-supported runs >= 2.0: %d, < 90 %% in N15: %d %s" % (dt["cov"], dt["nruns"], len(dt["rbad"]), dt["rbad"][:4]))
    info("G-SUP (3) feet: N15 %d / N12 %d foot samples; N15 on Top surface / Outer wall %d, without an N12 foot within 2.0: %d %s; area per bin (x0, N15, N12 mm2): %s" % (
        dt["nfeet"][0], dt["nfeet"][1], dt["nvis"], dt["newvis"], dt["newvis_ex"], dt["feetbins"]))
    info("G-SUP (4) material: support total N15 %.4f g / N12 %.4f g (%s %%); per bin (x0, N15 g, N12 g): %s; matched-sample |dE/mm| > 0.0004: %d roads (max %.6f)" % (
        dt["tot"][0], dt["tot"][1], dt["tot"][2], dt["matbins"], dt["flow"][0], dt["flow"][1]))
    gate("G-SUP", sv["ok"], "A6.2 (P1F outside the masks vs N12): (1) settings %s, (2) coverage %s, (3) no new scars %s, (4) material %s; all-roads support Hausdorff INFO: N15 %d roads, > 0.050 %d (max %.3f)" % (
        *["PASS" if sv[k] else "FAIL" for k in ("settings", "coverage", "feet", "material")], ACC["sup"]["N15"]["n"], ACC["sup"]["N15"]["bh"], ACC["sup"]["N15"]["h"]))
    ok = sk and iv["ok"] and sv["ok"] and struct
    gate("G-DRIFT", ok, "A6.4 P1F: G-DRIFT-SKIN %s, G-DRIFT-INT %s, G-SUP %s; %d courses, raft_layers %s / %s, tower courses %d / %d (road counts differ on %d), gap fill roads N15 %d / N12 %d, structural %s (P1A, P2, P3, STAND byte-identical: BYTE-ID)" % (
        *["PASS" if v else "FAIL" for v in (sk, iv["ok"], sv["ok"])], ncourse, raft[0], raft[1], tcz[0], tcz[1], len(tower), gapc[0], gapc[1], un or "equal"))
    # ---------------- controls
    t = T10["skin"]
    ctl("C-DRIFT-T0.10", skin_ok(T10), "F11.3: every N15 road +0.10 plate X (skin read): G-DRIFT-SKIN failing roads 0 -> N15 %d + N12 %d of %d (max H %.4f -> %.4f)" % (
        t["N15"]["bh"] + t["N15"]["be"], t["N12"]["bh"] + t["N12"]["be"], t["N15"]["n"] + t["N12"]["n"], max(S15["h"], S12["h"]), max(t["N15"]["h"], t["N12"]["h"])))
    c = C.get("skin006")
    ctl("C-SKIN-0.06", (c is None) or c["ctl"] == c["base"] or c["h"] <= H_LIM, "one Outer-wall road outside the masks moved 0.06 along its normal: %s" % (
        "z %.2f body %s L %.3f: road H %.4f; course skin failing %d -> %d" % (c["z"], c["body"], c["L"], c["h"], c["base"], c["ctl"]) if c else "NO SITE"))
    c = C.get("de3", {})
    for tag in ("pair", "self"):
        d = c.get(tag)
        det = d is not None and (d["ctl"][0] > DE_LIM or d["ctl"][1] > PS_LIM) and abs(d["ctl"][0] - d["base"][0]) > 0.5 * 0.03 * d["E"]
        ctl("C-DE-3" + ("" if tag == "pair" else "-SELF"), not det, "+3 %% E/mm on one FVS road near body (244.27, -7.81, 50.78)%s: %s" % (
            " (N15 vs N12; the base road already reads above both limits: a real E swap with its N12 neighbour, DISPUTE-8; the +3 % moves its dE-sum by 3 % of E; the discriminating read is C-DE-3-SELF)" if tag == "pair" else " on the N12 self pair (base reads 0)",
            "z %.2f body %s L %.3f E %.5f: dE-sum %.5f -> %.5f, max sample |dE/mm| %.6f -> %.6f (limits 0.002 / 0.0004); reverse max %.5f -> %.5f" % (
                d["z"], d["body"], d["L"], d["E"], d["base"][0], d["ctl"][0], d["base"][1], d["ctl"][1], d["rev"][0], d["rev"][1]) if d else "NO SITE"))
    if not a.no_self:
        siv = int_verdict(SELF); ssv = sup_verdict(SELF, diff(e12, e12))
        z0 = (sum(SELF["skin"][s]["bh"] + SELF["skin"][s]["be"] for s in ("N15", "N12")) + sum(len(SELF["intr"][s]["idf"]) for s in ("N15", "N12")) + SELF["sup"]["N15"]["bh"] + SELF["sup"]["N12"]["bh"])
        emit("CHECK S-DRIFT-SELF %s: N12 P1F against itself (must read 0): skin failing %d, INT identity/flow rows %d, support H > 0.050 %d, max H %.4f, max dE-sum %.5f; INT %s, G-SUP %s (coverage ratio min %s, feet %s, material %s %%)" % (
            "PASS" if (z0 == 0 and siv["ok"] and ssv["ok"]) else "FAIL", sum(SELF["skin"][s]["bh"] + SELF["skin"][s]["be"] for s in ("N15", "N12")), sum(len(SELF["intr"][s]["idf"]) for s in ("N15", "N12")),
            SELF["sup"]["N15"]["bh"] + SELF["sup"]["N12"]["bh"], max(SELF["skin"]["N15"]["h"], SELF["intr"]["N15"]["smmax"]), max(SELF["skin"]["N15"]["e"], SELF["intr"]["N15"]["smmax"]),
            "PASS" if siv["ok"] else "FAIL", "PASS" if ssv["ok"] else "FAIL", min([r[3] for r in ssv["detail"]["cov"] if r[3] is not None] or [None]), ssv["detail"]["newvis"], ssv["detail"]["tot"][2]))
    sp = SPL["skin"]
    # split-invariant: same verdict, same failing counts, max H unchanged (<= 0.001); a half road carries half its dE-sum
    same = all(sp[s]["bh"] == ACC["skin"][s]["bh"] and sp[s]["be"] == ACC["skin"][s]["be"] and abs(sp[s]["h"] - ACC["skin"][s]["h"]) <= 0.001 for s in ("N15", "N12"))
    emit("CHECK C-SPLIT %s: every N15 Outer-wall road split at its midpoint (must PASS: same verdict and failing counts, max H unchanged within 0.001; the dE-sum of a half road is half by construction): G-DRIFT-SKIN %s; N15 %d roads (H > 0.050 %d, dE %d, max H %.4f, max dE %.5f) vs unsplit N15 %d (%d, %d, %.4f, %.5f); N12 side max H %.4f vs %.4f" % (
        "PASS" if (skin_ok(SPL) and same) else "FAIL", "PASS" if skin_ok(SPL) else "FAIL", sp["N15"]["n"], sp["N15"]["bh"], sp["N15"]["be"], sp["N15"]["h"], sp["N15"]["e"],
        S15["n"], S15["bh"], S15["be"], S15["h"], S15["e"], sp["N12"]["h"], S12["h"]))
    c = C.get("cov")
    if c:
        sv2 = sup_verdict(ACC, sd, runs_override=c["runs"])
    ctl("C-SUP-COV", (c is None) or c["ctl"] >= 0.90 or sv2["coverage"], "delete the N15 Support-interface roads within 0.40 of one N12-supported run >= 2.0: %s" % (
        "z %.2f (gap course %.2f) body %s L %.3f: N15 supported %.4f -> %.4f (need >= 0.90; %d interface roads deleted); G-SUP coverage %s" % (c["z"], c["gapz"], c["body"], c["L"], c["base"], c["ctl"], c["ndel"], "PASS" if sv2["coverage"] else "FAIL") if c else "NO SITE"))
    c = C.get("scar")
    if c is not None and len(c["F"]):
        sv3 = sup_verdict(ACC, sd, feet15_extra=c["F"])
    ctl("C-SUP-SCAR", (c is None) or not len(c["F"]) or sv3["feet"], "plant a 1.0 support road on a Top-surface road at body X 150: %s" % (
        "planted course z %.2f over the Top surface of z %.2f at body %s: %d foot samples (%d on Top surface / Outer wall); new visible feet without an N12 foot within 2.0: %d -> %d; G-SUP (3) %s" % (c["z"], c["below"], c["body"], c["nfoot"], int((c["F"][:, 3] > 0).sum()), dt["newvis"], sv3["detail"]["newvis"], "PASS" if sv3["feet"] else "FAIL") if c is not None and len(c["F"]) else "NO SITE"))
    sv4 = sup_verdict(ACC, sd, matkey="V")
    mb = [r for r in sv4["detail"]["matbins"] if r[0] == 140]; mb0 = [r for r in dt["matbins"] if r[0] == 140]
    f140 = (ACC["sup"]["N15"]["fps140"] + ACC["sup"]["N12"]["fps140"], ACC["sup"]["N15"]["vfps140"] + ACC["sup"]["N12"]["vfps140"])
    det = (mb and mb[0][3] == "FAIL" and not (mb0 and mb0[0][3] == "FAIL")) or (f140[1] > f140[0])
    ctl("C-SUP-MAT", not det, "+10 %% support E in body bin X 140-160 (the planted bin must be detected by G-SUP (4)): bin %s (base %s), total %s %% (base %s %%), support roads in the bin with matched-sample |dE/mm| > 0.0004: %d -> %d; plate %d -> %d (max %.6f); G-SUP (4) %s" % (
        mb, mb0, sv4["detail"]["tot"][2], dt["tot"][2], f140[0], f140[1], dt["flow"][0], sv4["detail"]["flow"][0], sv4["detail"]["flow"][1], "PASS" if sv4["material"] else "FAIL"))
    ctl("C-SUP-SET", not sdc, "support_top_z_distance 0.24 -> 0.20 in a copy of the N15 effective process (the ruling's 0.20 -> 0.24 is not applicable: the object override is already 0.24): diff %s" % (sdc or "empty"))
    ivd = int_verdict(ACC, denskey="V", flowvar=True)
    ctl("C-INT-DENS", ivd["dens"], "+2 %% Sparse-infill E in body bin X 140-160: G-DRIFT-INT (2) %s: %s (base %s); (3) flow roads %d (base %d)" % (
        "PASS" if ivd["dens"] else "FAIL", [r for r in ivd["drows"] if r[0] == 140], [r for r in iv["drows"] if r[0] == 140], ivd["nflow"], iv["nflow"]))
    c = C.get("banch")
    if c is not None:
        tw = c.get("twin")
        okA = (lambda f: a71_ok(f[0], f[1], tw[0], tw[1])) if tw else (lambda f: f[0] >= 0.40 and f[1] >= 0.40)
        c["base_ok"] = bool(c["base"][2] or okA(c["base"])); c["ctl_ok"] = bool(c["ctl"][2] or okA(c["ctl"]))
    ctl("C-BR-ANCHOR", (c is None) or (not c["base_ok"]) or c["ctl_ok"], "delete the anchor roads under the start end of the 5.90 bridge (prior-course roads within 0.60 of each start-side foot the chain walk finds, until that end has no foot), judged by A7.1 against its twin: %s" % (
        "z %.2f body %s L %.3f: feet %s -> %s after %d rounds (%d prior roads deleted); twin %s feet %s (Hausdorff %s): need min >= %.3f and max >= %.3f; A7.1 %s -> %s" % (
            c["z"], c["body"], c["L"], c["base"][:2], c["ctl"][:2], c.get("nit", 1), c["ndrop"], tw[2] if tw else "none (A6 absolute)", tw[:2] if tw else None, tw[3] if tw else None,
            min(0.40, min(tw[:2])) - 0.03 if tw else 0.40, min(0.40, max(tw[:2])) - 0.03 if tw else 0.40, "PASS" if c["base_ok"] else "FAIL", "PASS" if c["ctl_ok"] else "FAIL") if c else "NO SITE"))
    c = C.get("btmax")
    if c is not None:
        tw = c["twin"]
        okB = (lambda f: a71_ok(f[0], f[1], tw[0], tw[1])) if tw else (lambda f: f[0] >= 0.40 and f[1] >= 0.40)
        c["base_ok"] = bool(okB(c["base"])); c["ctl_ok"] = bool(okB(c["ctl"]))
    ctl("C-BR-TWIN-MAX", (c is None) or (not c["base_ok"]) or c["ctl_ok"], "delete the z 2.36 prior-course roads under the max-foot end of the z 2.48 (100.12, 0.63) bridge (within 0.60 of the foot samples the walk finds, until max foot < 0.37): %s" % (
        "z %.2f body %s L %.3f: feet %s -> %s (%s end, %d rounds, %d prior roads deleted); twin %s feet %s: need min >= %.3f and max >= %.3f; A7.1 %s -> %s" % (
            c["z"], c["body"], c["L"], c["base"], c["ctl"], c["end"], c["nit"], c["ndrop"], tw[2] if tw else "none", tw[:2] if tw else None,
            min(0.40, min(tw[:2])) - 0.03 if tw else 0.40, min(0.40, max(tw[:2])) - 0.03 if tw else 0.40, "PASS" if c["base_ok"] else "FAIL", "PASS" if c["ctl_ok"] else "FAIL") if c else "NO SITE"))
    # ---------------- A7.2 closed disposition list (record of this read) and its controls
    if a.dispo_log: LOGF[0] = a.dispo_log; open(a.dispo_log, "w").close()
    flow = [r for r in idf if r["flow"]]; cont = [r for r in idf if not r["contained"]]
    sflow = ACC["sup"]["N15"]["frows"] + ACC["sup"]["N12"]["frows"]
    feet_bad = ([("new visible feet", dt["newvis"], dt["newvis_ex"])] if dt["newvis"] else []) + [r for r in dt["feetbins"] if r[3] != "ok"]
    JL = dict(banch_a7=ACC["banch"], bcount=ACC["bcount"], bun=ACC["bun"], dens=iv["drows"], sup=dict(cov=dt["cov"], rbad=dt["rbad"], matbins=dt["matbins"], tot=dt["tot"]),
              feet_bad=feet_bad, settings_diff=sd)
    info("A7.2 record of the full read (drift_a6.py sha %s, a7_dispo.py sha %s)" % (D_SHA, A7_SHA))
    dok, ditems, doff = A7.report(DP, JL, None, sflow, [ACC["sup"]["N15"]["n"], ACC["sup"]["N12"]["n"]], flow, cont, a.dispo_json, light=False)
    offl = None; c = C.get("cov"); d5c = C.get("cov_d5")
    if c is not None:
        rb2 = [r for r in c["runs"] if r["frac"] < 0.90]
        DP.d5.append(d5c) if d5c is not None else None
        JL2 = dict(JL); JL2["sup"] = dict(JL["sup"]); JL2["sup"]["rbad"] = rb2
        rows2 = dict(bcount=JL2["bcount"], bun=JL2["bun"], banch=JL2["banch_a7"], flow=flow, cont=cont, dens=[r for r in iv["drows"] if r[5] == "FAIL"],
                     cov=[q for q in dt["cov"] if q[-1] != "ok"], rbad=rb2, sflow=sflow, feet=feet_bad, mat=[], settings=sd)
        mat_ok = all(r[3] == "ok" for r in dt["matbins"]) and abs(dt["tot"][2]) <= 2.0
        ok2, it2, off2, _ = DP.classify(rows2, dict(dens=all(r[5] != "FAIL" for r in iv["drows"]), mat_ok=mat_ok))
        hitoff = [o for o in off2 if o[0] == "run" and abs(o[1] - c["z"]) < 1e-3 and abs(o[2][0] - c["body"][0]) <= 0.25 and abs(o[2][1] - c["body"][1]) <= 0.25]
        env = DP.env_for(c["z"])
        offl = dict(ok=bool(ok2 or not hitoff), text="the C-SUP-COV deletion (z %.2f body %s L %.3f, N15 supported %.4f -> %.4f): mapped to an item %s; off-list rows %s; its chain read: longest unsupported stretch %s, (i) %s, (iii) %s; N12 envelope within +-0.72 %s (admits it: %s); A7.2 disposition %s" % (
            c["z"], c["body"], c["L"], c["base"], c["ctl"], not hitoff, hitoff, d5c["N15"]["longest"] if d5c and d5c.get("found") else None, d5c.get("i") if d5c else None, d5c.get("iii") if d5c else None,
            env, bool(env and d5c and d5c.get("found") and d5c["N15"]["longest"] <= env["max"]), "PASS" if ok2 else "FAIL"))
    LOGF[0] = a.log
    cres = A7.ctl_lines(DP, offl)
    if a.dispo_log:
        LOGF[0] = a.dispo_log; A7.ctl_lines(DP, offl); LOGF[0] = a.log
    emit("CHECK A7.2-DISPO %s (full read; record in %s): rows %d, off-list %d, missing a condition %d" % ("PASS" if dok else "FAIL", a.dispo_log, sum(v["rows"] for v in ditems.values()), len(doff), sum(len(v["bad"]) for v in ditems.values())))
    info("A11 drift cell (A7): byte-identical P1A, P2, P3, STAND (BYTE-ID); G-DRIFT-SKIN %s at <= 0.050 / 0.002, no band; G-DRIFT-INT and G-SUP: FAIL as written (A6); %s; anchoring by A7.1; raft %s / %s, towers %d / %d" % (
        "PASS" if sk else "FAIL", "every failing row dispositioned by A7.2 D1-D6" if dok else "NOT every failing row dispositioned by A7.2 D1-D6 (DISPUTE)", raft[0], raft[1], tcz[0], tcz[1]))
    c = C.get("bshift")
    ctl("C-BR-SHIFT", (c is None) or not c["ctl"], "shift one unchanged bridge 0.30 along its axis: %s" % (
        "z %.2f body %s L %.3f: matched %s -> unmatched %s (segment Hausdorff <= 0.25, span +-0.10); N12 bridges then unmatched %d" % (c["z"], c["body"], c["L"], not c["base"], c["ctl"], c["n12un"]) if c else "NO SITE"))
    c = C.get("intout")
    ctl("C-INT-OUT", (c is None) or c["ctl_contained"] or c["h"] <= H_LIM, "move one Sparse road onto the outer wall (outside the innermost inner-wall loop): %s" % (
        "z %.2f body %s L %.3f at %.1f deg to the wall: H %.4f, contained %s -> %s (samples outside %.3f)" % (c["z"], c["body"], c["L"], c["ang"], c["h"], c["base_contained"], c["ctl_contained"], c["out_frac"]) if c else "NO SITE"))
    if a.json:
        Path(a.json).write_text(json.dumps(dict(int_rows=idf, bun=ACC["bun"], banch=ACC["banch"], banchA6=ACC["banchA6"], sflow=ACC["sup"]["N15"]["frows"] + ACC["sup"]["N12"]["frows"], banch12=ACC["banch12"], bcount=ACC["bcount"], dens=iv["drows"], sup=dict(cov=dt["cov"], rbad=dt["rbad"], feetbins=dt["feetbins"], matbins=dt["matbins"], tot=dt["tot"]),
                                             skin_ex=S15["ex"] + S12["ex"], controls={k: {kk: vv for kk, vv in v.items() if kk not in ("F", "runs")} if isinstance(v, dict) else v for k, v in C.items()}), default=str))


if __name__ == "__main__":
    main()
