#!/usr/bin/env python3
"""N15 P1F A7.2 closed disposition list (N15-lead-final.md Amendment 7) for G-DRIFT-INT and G-SUP.

G-DRIFT-INT and G-SUP keep their A6 text (FAIL as written). Every failing row is mapped to exactly one item of the closed
list by course z and body location (+-0.25) and must meet that item's measured condition; a row that maps to no item, or
misses its condition, FAILs (-> DISPUTE). Items (locations and conditions verbatim from A7.2):
  D1  bridge count/match on z 10.16, 11.00, 11.72 at body X < 38.0: each unmatched bridge passes A7.1 (no twin: both feet
      >= 0.40) or is D2; per course the longest is <= N12's longest + 0.25 (read on the unmatched bridges and, INFO-strict,
      on every kept bridge of the zone).
  D2  z 11.00 (23.49, +4.89) L 2.543 (A7.1 untwinned): F9 (3) at 0.05 sampling of its chain against the z 10.88 model
      roads (backed = centreline within 0.25): exactly one unbacked run on the bridge, a free tail reaching <= 1.20 and
      <= 2.00 long (F9 (2)/(3)), bridge backed fraction >= 0.70.
  D3  INT flow rows on z 10.16/11.00/11.72/12.08 at body X <= 40 and FVS rows on z 41.60-42.56: the E of the internal
      (INT-class, outside the masks) roads of the same course inside a disc of radius 1.00 about the road midpoint (each
      road clipped to the disc, E prorated by length) within +-2 % of N12's; far density bins PASS.
  D4  G-SUP (2) bin X 160-180: N12 bin < 5.0 mm and |N15 - N12| <= 0.20 mm; no listed run in the bin.
  D5  the 5 listed G-SUP (2) runs: on the run's chain, A6 datum (interface on the top-z-gap course within 0.30, prior model
      within 0.25), samples every 0.10: (i) every unsupported-and-unbacked stretch overlapping the run +-5 mm (arc) is
      anchored at both ends (bounded by supported or backed samples; a chain end is no anchor, F9); (ii) the longest is
      <= N12's in the same window + 0.30, or <= N12's plate envelope of unsupported-and-unbacked Overhang-wall stretches
      on courses within +-0.72 of the run (courses with a Support interface on their gap course); (iii) chain supported
      length >= 0.90 x N12.
  D6  G-SUP (4) support roads with matched-sample |dE/mm| > 0.0004: every one a Support or Support interface role, max
      <= 0.0025, support E total within +-2 % and every material bin passing; role, z and body logged per road.
Controls (A7): C-A7-OFFLIST, C-D2, C-D3, C-D5 (run in the drift_a6 full read; also previewed here).

Light record read (standalone): python3 a7_dispo.py N15.gcode.3mf:1 N12.gcode.3mf:1 --n15-proj fore.3mf --a6-json
drift-a6.json --log a7-dispo.log --json a7-dispo.json  (the A6 rows; streams both plates; recomputes A7.1 on the A6
anchoring rows and the support flow rows for D6)."""
import sys, json, math, argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
import shapely
from shapely import STRtree
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "mouth"))
import drift_a6 as D  # noqa: E402
from common_a380 import gate, ctl, info, emit, LOGF  # noqa: E402
P, M = D.P, D.M

TOL = 0.25
D1_Z, D1_X = (10.16, 11.00, 11.72), 38.0
D2_SITE = (11.00, 23.49, 4.89)
D3_NEAR_Z, D3_NEAR_X, D3_FAR = (10.16, 11.00, 11.72, 12.08), 40.0, (41.60, 42.56)
D4_BIN = 160
D5_RUNS = [(2.36, 206.24, 10.16), (3.08, 233.16, 2.20), (3.20, 235.47, 1.01), (3.80, 123.52, 18.56), (3.92, 32.82, -2.16)]
C_D3_SITE = (42.56, 244.27, -7.81)
ENV_ZMAX = 6.0


def zeq(a, b): return abs(a - b) < 1e-3


def at(b, x, y, tol=TOL): return abs(b[0] - x) <= tol and abs(b[1] - y) <= tol


def find_road(R, body, L, role=None, tol=0.03):
    """index of the kept road of R whose body midpoint is within tol of body and span within 0.003 of L (role filter)"""
    m = R["keep"].copy()
    if role is not None: m &= R["ro"] == role
    q = np.where(m)[0]
    if not len(q): return None
    bm = D.body_mid(R["A"][q]); d = np.hypot(bm[:, 0] - body[0], bm[:, 1] - body[1]) + 10 * np.abs(R["L"][q] - L)
    k = int(np.argmin(d))
    return int(q[k]) if d[k] <= tol + 0.03 else None


def chain_seq(R, i):
    ch = R["ch"]; a = i; b = i
    while a > 0 and ch[a - 1] == ch[i]: a -= 1
    while b < len(ch) - 1 and ch[b + 1] == ch[i]: b += 1
    return np.arange(a, b + 1)


def chain_samples(R, seq, step):
    """samples of the chain roads seq every <= step (shared road ends once); per-sample weight L/n of its road (G-SUP)"""
    S = R["A"][seq]; own, t, Pp, L, n = D.samp(S, step)
    kd = np.r_[True, ~((own[1:] != own[:-1]) & (t[1:] == 0.0))]
    own, t, Pp = own[kd], t[kd], Pp[kd]
    sarc = np.concatenate([[0.0], np.cumsum(L)])[:-1][own] + t * L[own]
    w = (L / np.maximum(n - 1, 1))[own]
    return Pp, own, sarc, w, float(L.sum())


def dist_model(prev, Pp, drop=None):
    im = np.where(prev["cls"] != 2)[0]
    if drop is not None and len(drop): im = np.setdiff1d(im, drop)
    if not len(im): return np.full(len(Pp), 1e9)
    tr = STRtree(D.lines(prev["A"][im]))
    (ii, _), d = tr.query_nearest(shapely.points(Pp), return_distance=True, all_matches=False)
    dd = np.full(len(Pp), 1e9); dd[ii] = d
    return dd


def runs_bool(m):
    """maximal runs of True: list of (i0, i1 inclusive)"""
    out = []; i = 0; n = len(m)
    while i < n:
        if not m[i]: i += 1; continue
        j = i
        while j + 1 < n and m[j + 1]: j += 1
        out.append((i, j)); i = j + 1
    return out


# ------------------------------------------------------------------------------------------------ D2 (F9 (3) on the bridge)
def d2_check(R, prev, i, drop=None):
    seq = chain_seq(R, i)
    Pp, own, sarc, w, Lc = chain_samples(R, seq, 0.05)
    d = dist_model(prev, Pp, drop); bk = d <= 0.25
    me = own == int(np.where(seq == i)[0][0])
    n = len(Pp); step = np.r_[0.0, np.hypot(*np.diff(Pp, axis=0).T)]
    runs = []
    for i0, i1 in runs_bool(~bk):
        if not me[i0:i1 + 1].any(): continue
        a0, a1 = i0 > 0, i1 < n - 1
        ln = float(step[max(i0, 1):min(i1 + 2, n)].sum())
        k = i0 + int(np.argmax(d[i0:i1 + 1]))
        runs.append(dict(ends="both" if (a0 and a1) else ("start" if a0 else ("end" if a1 else "none")), reach=round(float(d[k]), 3), length=round(ln, 3),
                         at=[round(float(v), 2) for v in M.to_body(Pp[[k]])[0]]))
    island = not bk.any()
    frac = float(bk[me].mean()) if me.any() else 0.0
    bad = [r for r in runs if (r["reach"] > 1.20 and r["ends"] != "both") or (r["ends"] in ("start", "end") and (r["reach"] > 1.20 or r["length"] > 2.00)) or r["ends"] == "none"]
    ok = (len(runs) == 1) and not bad and not island and frac >= 0.70
    return dict(chain_roads=len(seq), chain_len=round(Lc, 3), nruns=len(runs), runs=runs, backed=round(frac, 4), island=island, ok=bool(ok))


def d2_ctl_drop(R, prev, i):
    """C-D2: the prior-course model roads within 0.25 of the first 1.00 of the bridge (print direction)"""
    a = R["A"][i]; L = R["L"][i]; u = (a[2:4] - a[:2]) / max(L, 1e-12)
    s = np.linspace(0.0, min(1.0, L), 41)[:, None]; Pp = a[:2] + s * u
    im = np.where(prev["cls"] != 2)[0]
    tr = STRtree(D.lines(prev["A"][im]))
    hit = np.unique(tr.query(shapely.points(Pp), predicate="dwithin", distance=0.25)[1])
    return im[hit]


# ------------------------------------------------------------------------------------------------ D3 (disc E)
def clip_frac(A, c, r):
    p0 = A[:, :2] - c; d = A[:, 2:4] - A[:, :2]
    a = (d * d).sum(1); b = 2 * (p0 * d).sum(1); cc = (p0 * p0).sum(1) - r * r
    disc = b * b - 4 * a * cc
    out = np.zeros(len(A))
    ok = (disc > 0) & (a > 1e-18)
    sq = np.sqrt(np.where(ok, disc, 0.0))
    t1 = (-b - sq) / np.where(ok, 2 * a, 1.0); t2 = (-b + sq) / np.where(ok, 2 * a, 1.0)
    lo = np.maximum(0.0, t1); hi = np.minimum(1.0, t2)
    out[ok] = np.maximum(0.0, hi - lo)[ok]
    return out


def disc_e(R, c, r=1.0, kept=True, fac=None):
    key = "dtree_k" if kept else "dtree_a"
    if key not in R:
        m = (R["cls"] == 1) & (R["keep"] if kept else True)
        ii = np.where(m)[0]; R[key] = (ii, STRtree(D.lines(R["A"][ii])) if len(ii) else None)
    ii, tr = R[key]
    if tr is None: return 0.0
    cand = ii[tr.query(shapely.points([c])[0], predicate="dwithin", distance=r)]
    if not len(cand): return 0.0
    f = clip_frac(R["A"][cand], np.asarray(c, float), r)
    e = R["A"][cand, 4] * (fac[cand] if fac is not None else 1.0)
    return float((e * f).sum())


def d3_disc(R15, R12, side, i, fac15=None):
    """disc test for flow row road i of the side's record (midpoint); returns dict with N15 / N12 disc E and the ratio"""
    R = R15 if side == "N15" else R12
    c = 0.5 * (R["A"][i, :2] + R["A"][i, 2:4])
    e15 = disc_e(R15, c, fac=fac15); e12 = disc_e(R12, c)
    a15 = disc_e(R15, c, kept=False, fac=fac15); a12 = disc_e(R12, c, kept=False)
    rel = (e15 - e12) / e12 if e12 else 9.9
    return dict(e15=round(e15, 5), e12=round(e12, 5), rel=round(100 * rel, 3), all_rel=round(100 * ((a15 - a12) / a12 if a12 else 9.9), 3), ok=bool(abs(rel) <= 0.02 + 1e-12))


# ------------------------------------------------------------------------------------------------ A11 (Amendment 11): D3 / D5 restated
# Ported from the lead's reference code rulings/a11/{field_a11,d3r_a11,seg_a11,spot_a11}.py (A11.5 "port rather than
# re-derive"). D3-B = field_a11.field (chained field, no E/mm filter, >= 3 roads, median gap); D3-F = d3r_a11.disc_geo
# (r 5.00, INT roads clipped geometrically to the disc minus the active mask boxes); D3-Z = seg_a11.zone_sum.
D3_R, D3_TOL, D3Z_TOL = 5.00, 0.02, 0.01
D3B_PAR_DEG, D3B_GAP, D3B_OV, D3B_MINF = 3.0, (0.15, 0.60), 0.20, 3
D3B_MERGE, D3B_REF_L, D3_ZONE_X = 0.02, 1.00, 38.0
D5_LOST_MAX, D5_ALT_S12, D5_PAD, D5_ALT_STEP, D5_MATCH = 2.00, 20.0, 0.30, 0.05, 0.06
D5_CUT_MARGIN = 0.01   # A11.4 plant correction (once): the clip region reaches 0.01 past the 0.30 interface reach, so no clipped remnant sits on the reach boundary of an island end sample
_BOXES = []


def d3_masks_at(z):
    """mask boxes (body XY) active at the course's body Z (z + DZ - 0.06), as d3r_a11.region"""
    if not _BOXES: _BOXES.extend((shapely.box(m["x"][0], m["y"][0], m["x"][1], m["y"][1]), m["z"]) for m in P.MASKS)
    bz = z + M.DZ - 0.06
    return [bx for bx, zr in _BOXES if zr[0] <= bz <= zr[1]]


def d3_region(z, base):
    reg = base
    for bx in d3_masks_at(z): reg = reg.difference(bx)
    return reg


def d3_int(R):
    """INT-class roads of the course (cls 1, masked or not) as body-frame lines + tree (cached on the record)"""
    if "d3int" not in R:
        ii = np.where(R["cls"] == 1)[0]
        L = shapely.linestrings(np.stack([M.to_body(R["A"][ii, 0:2]), M.to_body(R["A"][ii, 2:4])], 1)) if len(ii) else np.zeros(0, object)
        R["d3int"] = (ii, L, STRtree(L) if len(ii) else None)
    return R["d3int"]


def d3_clip_sum(R, reg, fac=None, extra=None):
    ii, L, tr = d3_int(R); s = 0.0
    if tr is not None:
        c = tr.query(reg, predicate="intersects")
        if len(c):
            f = shapely.length(shapely.intersection(L[c], reg)) / np.maximum(shapely.length(L[c]), 1e-12)
            s = float((R["A"][ii[c], 4] * (fac[ii[c]] if fac is not None else 1.0) * f).sum())
    for (p, q, E) in extra or []:
        l = shapely.linestrings([[p, q]])[0]; s += E * shapely.length(shapely.intersection(l, reg)) / max(shapely.length(l), 1e-12)
    return s


def d3_disc_geo(R, z, cb, r=D3_R, fac=None, extra=None):
    """D3-F datum: E of the course's INT roads clipped to (disc r about cb) minus the active masks, E x clipped fraction"""
    return d3_clip_sum(R, d3_region(z, shapely.Point(*cb).buffer(r, 256)), fac, extra)


def d3_zone(R, z, fac=None):
    """D3-Z datum: E of the course's INT roads at body X < 38 clipped outside the active masks (seg_a11.zone_sum)"""
    return d3_clip_sum(R, d3_region(z, shapely.box(-1e3, -1e3, D3_ZONE_X, 1e3)), fac)


def d3_bridge_epa(R, i, epm=None):
    """D3-B datum (field_a11.field verbatim): field = Bridge roads parallel within 3 deg, projection overlap >= 0.20 (or the
    row itself), offsets merged within 0.02 and chained outward from the row by consecutive gaps 0.15-0.60; >= 3 roads else
    None (FAIL, no disc fallback). EPA = row E/mm / median consecutive gap. Returns (EPA, field roads, spacing)."""
    epm = R["A"][:, 4] / np.maximum(R["L"], 1e-9) if epm is None else epm
    a = R["A"][i, :2]; b = R["A"][i, 2:4]; L = float(np.hypot(*(b - a))); u = (b - a) / max(L, 1e-9); n = np.array([-u[1], u[0]])
    q = np.where(R["ro"] == "Bridge")[0]
    A2 = R["A"][q]; d2 = A2[:, 2:4] - A2[:, :2]; L2 = np.hypot(d2[:, 0], d2[:, 1]); u2 = d2 / np.maximum(L2, 1e-9)[:, None]
    par = (np.abs(u2 @ u) >= math.cos(math.radians(D3B_PAR_DEG))) & (L2 > 0.05)
    off = (0.5 * (A2[:, :2] + A2[:, 2:4]) - a) @ n
    t0 = (A2[:, :2] - a) @ u; t1 = (A2[:, 2:4] - a) @ u
    ov = np.minimum(np.maximum(t0, t1), L) - np.maximum(np.minimum(t0, t1), 0.0)
    m = par & ((ov >= D3B_OV) | (q == i))
    offs = np.sort(off[m]); offs = offs[np.r_[True, np.diff(offs) > D3B_MERGE]]
    j = int(np.argmin(np.abs(offs)))
    lo = j
    while lo > 0 and D3B_GAP[0] <= offs[lo] - offs[lo - 1] <= D3B_GAP[1]: lo -= 1
    hi = j
    while hi < len(offs) - 1 and D3B_GAP[0] <= offs[hi + 1] - offs[hi] <= D3B_GAP[1]: hi += 1
    g = np.diff(offs[lo:hi + 1])
    if len(g) + 1 < D3B_MINF: return None, len(g) + 1, None
    sp = float(np.median(g))
    return float(epm[i] / sp), len(g) + 1, sp


def d3_course_ref(R):
    """median EPA of every Bridge road >= 1.00 long at body X < 38 on the course (roads with no field excluded, as the lead)"""
    if "d3ref" not in R:
        k = np.where((R["ro"] == "Bridge") & (R["bx"] < D3_ZONE_X) & (R["L"] >= D3B_REF_L))[0]
        v = [d3_bridge_epa(R, int(i))[0] for i in k]; ev = [x for x in v if x is not None]
        R["d3ref"] = (float(np.median(ev)) if ev else None, len(ev), len(v) - len(ev))
    return R["d3ref"]


def d5_islands(bp, w, msk):
    """maximal True runs of msk as (i0, i1, length, body start, body end)"""
    return [(a, b, float(w[a:b + 1].sum()), bp[a], bp[b]) for a, b in runs_bool(msk)]


def d5_iii_alt(RA, RB, pA, pB, gA, gB, pts, role, s12, n12_longest, alt_itf=None):
    """A11.3 (iii) alternative leg. 0.05 sampling of the run's chain on both sides, A6 datum (interface within 0.30 on the
    gap course, prior model within 0.25). lost = N15 free (unsupported and unbacked) samples whose N12 sample (nearest,
    <= 0.06, body frame) is supported. (a) S12 < 20.0; (b) lost <= 2.00; (c) every N15 free stretch holding lost samples is
    anchored at both ends (chain ends are no anchor) and <= N12's longest free stretch in the +-5 window (A7 (ii) datum) + 0.30."""
    S = {}
    for side, R, pv, gp, ai in (("N15", RA, pA, gA, alt_itf), ("N12", RB, pB, gB, None)):
        i = nearest_model_road(R, pts[len(pts) // 2], role); seq = chain_seq(R, i)
        Pp, own, sarc, w, Lc = chain_samples(R, seq, D5_ALT_STEP)
        near, over = near_over(Pp, pv, gp, ai)
        S[side] = dict(Pp=Pp, bp=M.to_body(Pp), w=w, sup=near & ~over, free=~near & ~over, Lc=Lc)
    a, b = S["N15"], S["N12"]
    d, j = cKD(b["bp"]).query(a["bp"])
    lost = a["free"] & b["sup"][j] & (d <= D5_MATCH)
    gained = a["sup"] & b["free"][j] & (d <= D5_MATCH)
    n = len(a["w"]); st = []
    for i0, i1 in runs_bool(a["free"]):
        if not lost[i0:i1 + 1].any(): continue
        st.append(dict(len=round(float(a["w"][i0:i1 + 1].sum()), 3), anchored=bool(i0 > 0 and i1 < n - 1), lost=round(float(a["w"][i0:i1 + 1][lost[i0:i1 + 1]].sum()), 3),
                       at=[[round(float(v), 2) for v in a["bp"][i0]], [round(float(v), 2) for v in a["bp"][i1]]]))
    L = float(a["w"][lost].sum()); cap = n12_longest + D5_PAD
    la, lb, lc = s12 < D5_ALT_S12, L <= D5_LOST_MAX + 1e-9, all(s["anchored"] and s["len"] <= cap + 1e-9 for s in st)
    return dict(a=bool(la), b=bool(lb), c=bool(lc), ok=bool(la and lb and lc), s12=round(s12, 3), lost=round(L, 3), gained=round(float(a["w"][gained].sum()), 3),
                cap=round(cap, 3), st=st, chain=(round(a["Lc"], 2), round(b["Lc"], 2)), match_max=round(float(d.max()), 4),
                sup15=round(float(a["w"][a["sup"]].sum()), 3), sup12=round(float(b["w"][b["sup"]].sum()), 3),
                isl15=[(round(x[2], 3), [round(float(v), 2) for v in x[3]], [round(float(v), 2) for v in x[4]]) for x in d5_islands(a["bp"], a["w"], a["sup"])],
                _isl=[(x[0], x[1], x[2], x[3], x[4], a["Pp"][x[0]:x[1] + 1]) for x in d5_islands(a["bp"], a["w"], a["sup"])])


def island_region(alt, b0, b1):
    """the N15 supported island (0.05 samples of the alt read) whose body ends match b0 / b1 (either order); region = the
    island's plate polyline buffered by the S6 interface reach 0.30 (every interface piece that supports an island sample)"""
    best = None
    for (i0, i1, L, e0, e1, Pp) in alt["_isl"]:
        dd = min(math.hypot(*(e0 - b0)) + math.hypot(*(e1 - b1)), math.hypot(*(e0 - b1)) + math.hypot(*(e1 - b0)))
        if best is None or dd < best[0]: best = (dd, L, e0, e1, Pp)
    if best is None: return None
    g = shapely.linestrings(best[4]) if len(best[4]) > 1 else shapely.points(best[4][0])
    return dict(region=shapely.buffer(g, 0.30 + D5_CUT_MARGIN, quad_segs=64), Pp=best[4], L=round(best[1], 3), at=[[round(float(v), 2) for v in best[2]], [round(float(v), 2) for v in best[3]]],
                dist=round(best[0], 3))


def cut_itf(gap, region):
    """plant: the gap course's Support interface roads with the pieces inside region deleted. Returns an alt_itf (ii, tree)
    and the deleted length."""
    ii, _ = D.tree_itf(gap)
    L = D.lines(gap["A"][ii]); C = shapely.difference(L, region); C = C[~shapely.is_empty(C)]
    return (np.arange(len(C)), STRtree(C) if len(C) else None), round(float(shapely.length(L).sum() - shapely.length(C).sum()), 3)


# ------------------------------------------------------------------------------------------------ D5 (runs)
def near_over(Pp, prev, gap, alt_itf=None):
    near = np.zeros(len(Pp), bool); over = np.zeros(len(Pp), bool)
    if gap is not None:
        ii, itr = D.tree_itf(gap) if alt_itf is None else alt_itf
        if itr is not None:
            a, _ = itr.query(shapely.points(Pp), predicate="dwithin", distance=0.30); near[a] = True
    if prev is not None:
        im, mtr = D.tree_model(prev)
        if mtr is not None:
            a, _ = mtr.query(shapely.points(Pp), predicate="dwithin", distance=0.25); over[a] = True
    return near, over


def nearest_model_road(R, pt, role=None):
    m = R["cls"] != 2
    if role is not None and (m & (R["ro"] == role)).any(): m &= R["ro"] == role
    q = np.where(m)[0]
    d = shapely.distance(shapely.points([pt])[0], D.lines(R["A"][q]))
    return int(q[int(np.argmin(d))])


def d5_side(R, prev, gap, run_pts, role=None, alt_itf=None, split_at=None, win=5.0):
    """chain read of one run on one side. run_pts: (k,2) plate points of the N12 run samples. split_at: arc length on the
    chain where a travel is inserted (C-D5)."""
    mid = run_pts[len(run_pts) // 2]
    i = nearest_model_road(R, mid, role); seq = chain_seq(R, i)
    Pp, own, sarc, w, Lc = chain_samples(R, seq, 0.10)
    near, over = near_over(Pp, prev, gap, alt_itf)
    sup = near & ~over; free = ~near & ~over
    brk = np.zeros(len(Pp), bool)   # a travel before sample k
    if split_at is not None: brk[int(np.searchsorted(sarc, split_at))] = True
    tr = cKD(Pp)
    _, ia = tr.query(run_pts[0]); _, ib = tr.query(run_pts[-1])
    lo, hi = sorted((float(sarc[ia]), float(sarc[ib])))
    inwin = (sarc >= lo - win) & (sarc <= hi + win)
    st = []
    for i0, i1 in runs_bool(free):
        segs = [(i0, i1)]
        cut = [k for k in range(i0 + 1, i1 + 1) if brk[k]]
        if cut:
            segs = []; s0 = i0
            for k in cut: segs.append((s0, k - 1)); s0 = k
            segs.append((s0, i1))
        for a, b in segs:
            anc0 = a > 0 and not brk[a]; anc1 = b < len(Pp) - 1 and not brk[b + 1]
            st.append(dict(i0=a, i1=b, len=float(w[a:b + 1].sum()), anchored=bool(anc0 and anc1), win=bool(inwin[a:b + 1].any()),
                           at=[[round(float(v), 2) for v in M.to_body(Pp[[a]])[0]], [round(float(v), 2) for v in M.to_body(Pp[[b]])[0]]]))
    sw = [s for s in st if s["win"]]
    closed = math.hypot(*(Pp[0] - Pp[-1])) <= 1.0
    return dict(chain_roads=len(seq), chain_len=round(Lc, 2), closed=bool(closed), window=[round(lo - win, 2), round(hi + win, 2)], nst=len(sw),
                longest=round(max([s["len"] for s in sw] or [0.0]), 3), all_anchored=all(s["anchored"] for s in sw),
                st=[dict(len=round(s["len"], 3), anchored=s["anchored"], at=s["at"]) for s in sorted(sw, key=lambda s: -s["len"])[:6]],
                sup_len=round(float(w[sup].sum()), 3), seq0=int(seq[0]), sarc=None, _st=sw, _sarc=sarc)


def cKD(Pp):
    from scipy.spatial import cKDTree
    return cKDTree(Pp)


def envelope(R, prev, gap):
    """unsupported-and-unbacked Overhang-wall stretches of course R (contiguous Overhang-wall roads of one chain), on a
    course whose gap course holds Support interface roads: (lengths >= 10 of variant A [free], max A, max B [not
    supported, i.e. backed samples counted as unsupported, INFO])"""
    if gap is None: return None
    ii, itr = D.tree_itf(gap)
    if itr is None: return None
    io = np.where(R["ro"] == "Overhang wall")[0]
    if not len(io): return dict(n10=0, maxA=0.0, maxB=0.0, at=None)
    brk = np.where((np.diff(io) != 1) | (np.diff(R["ch"][io]) != 0))[0] + 1
    mA = mB = 0.0; n10 = 0; atA = None
    for g in np.split(io, brk):
        Pp, own, sarc, w, Lc = chain_samples(R, g, 0.10)
        near, over = near_over(Pp, prev, gap)
        for msk, tag in ((~near & ~over, "A"), (~(near & ~over), "B")):
            for a, b in runs_bool(msk):
                L_ = float(w[a:b + 1].sum())
                if tag == "A":
                    if L_ >= 10.0: n10 += 1
                    if L_ > mA: mA = L_; atA = [round(float(v), 2) for v in M.to_body(Pp[[a]])[0]]
                elif L_ > mB: mB = L_
    return dict(n10=n10, maxA=round(mA, 3), maxB=round(mB, 3), at=atA)


# ------------------------------------------------------------------------------------------------ the record
class Dispo:
    def __init__(self):
        self.d1 = {}; self.bunf = []; self.d2 = []; self.disc = []; self.d5 = []; self.env = {"N15": {}, "N12": {}}; self.C = {}
        self.a11 = None   # A11 record: dict(d3={key: row}, zone={z: row}); set by the A11 read -> classify applies A11.2 / A11.3

    def on_course(self, z, RA, RB, pA, pB, gA, gB, bun=None, banch=None, flow=None, rbad=None, ctl=True):
        # D1 per-course stats and the feet of every unmatched bridge
        if any(zeq(z, q) for q in D1_Z):
            st = {}
            for side, R_ in (("N15", RA), ("N12", RB)):
                q = np.where(R_["keep"] & (R_["ro"] == "Bridge"))[0]
                bx = D.body_mid(R_["A"][q])[:, 0] if len(q) else np.zeros(0)
                st[side] = dict(n=int(len(q)), longest_zone=round(float(R_["L"][q][bx < D1_X].max()) if (bx < D1_X).any() else 0.0, 3))
            self.d1[round(z, 2)] = st
        for side, rows in (bun or {}).items():
            R_, pv = (RA, pA) if side == "N15" else (RB, pB)
            for r in rows:
                i = find_road(R_, r["body"], r["L"], "Bridge")
                f = D.bridge_feet(R_, pv, i)[:2] if (i is not None and pv is not None) else (None, None)
                self.bunf.append(dict(side=side, z=z, body=r["body"][:2], L=r["L"], found=i is not None, feet=[round(v, 3) if v is not None else None for v in f],
                                      absok=bool(f[0] is not None and f[0] >= 0.40 and f[1] >= 0.40)))
        # D2 (and C-D2)
        for r in banch or []:
            if not (zeq(z, D2_SITE[0]) and at(r["body"], D2_SITE[1], D2_SITE[2])): continue
            i = find_road(RA, r["body"], r["L"], "Bridge")
            if i is None or pA is None: self.d2.append(dict(z=z, body=r["body"], found=False, ok=False)); continue
            res = d2_check(RA, pA, i); res.update(z=z, body=r["body"][:2], L=r["L"], prior_z=pA["z"], found=True); self.d2.append(res)
            if ctl and "C-D2" not in self.C:
                drop = d2_ctl_drop(RA, pA, i); rc = d2_check(RA, pA, i, drop=drop)
                self.C["C-D2"] = dict(z=z, body=r["body"][:2], ndrop=int(len(drop)), base=res, ctl=rc)
        # D3 disc
        for r in flow or []:
            R_ = RA if r["side"] == "N15" else RB
            i = find_road(R_, r["body"], r["L"], r["role"])
            if i is None: self.disc.append(dict(side=r["side"], z=z, role=r["role"], body=r["body"][:2], L=r["L"], found=False, ok=False)); continue
            res = d3_disc(RA, RB, r["side"], i); res.update(side=r["side"], z=z, role=r["role"], body=r["body"][:2], L=r["L"], found=True); self.disc.append(res)
        if ctl and "C-D3" not in self.C and zeq(z, C_D3_SITE[0]):
            q = np.where(RA["keep"] & (RA["ro"] == "Floating vertical shell"))[0]
            if len(q):
                bm = D.body_mid(RA["A"][q]); k = int(np.argmin(np.hypot(bm[:, 0] - C_D3_SITE[1], bm[:, 1] - C_D3_SITE[2])))
                i = int(q[k]); fac = np.ones(len(RA["A"])); fac[i] = 1.05
                b0 = d3_disc(RA, RB, "N15", i); b1 = d3_disc(RA, RB, "N15", i, fac15=fac)
                self.C["C-D3"] = dict(z=z, body=[round(float(v), 2) for v in bm[k]], L=round(float(RA["L"][i]), 3), E=round(float(RA["A"][i, 4]), 5),
                                      dist=round(float(np.hypot(bm[k, 0] - C_D3_SITE[1], bm[k, 1] - C_D3_SITE[2])), 3), base=b0, ctl=b1)
        # D5 runs (and C-D5 on run 1)
        for r in rbad or []:
            self.d5.append(self.d5_row(z, r, RA, RB, pA, pB, gA, gB, ctl=ctl))
        # envelope courses
        if z <= ENV_ZMAX + 1e-6:
            for side, R_, pv, gp in (("N15", RA, pA, gA), ("N12", RB, pB, gB)):
                e = envelope(R_, pv, gp)
                if e is not None: self.env[side][round(z, 2)] = e

    def d5_row(self, z, r, RA, RB, pA, pB, gA, gB, ctl=True, alt_itf=None, tag=None):
        covB, sB_ = D.coverage(RB, pB, gB)
        hit = None
        for rr, Lr in D.runs_of(RB, sB_):
            c0 = M.to_body(sB_["Pp"][rr[[0]]])[0]
            if abs(c0[0] - r["body"][0]) <= 0.02 and abs(c0[1] - r["body"][1]) <= 0.02 and abs(Lr - r["L"]) <= 0.002: hit = rr; break
        if hit is None: return dict(z=z, body=r["body"][:2], L=r["L"], found=False, ok=False, tag=tag)
        pts = sB_["Pp"][hit]
        role = RB["ro"][sB_["km"][sB_["own"][hit[len(hit) // 2]]]]
        a = d5_side(RA, pA, gA, pts, role, alt_itf=alt_itf); b = d5_side(RB, pB, gB, pts, role)
        res = dict(z=z, body=r["body"][:2], L=r["L"], frac=r.get("frac"), role=role, found=True, tag=tag,
                   N15={k: v for k, v in a.items() if not k.startswith("_")}, N12={k: v for k, v in b.items() if not k.startswith("_")})
        res["i"] = a["all_anchored"]
        res["ii_local"] = a["longest"] <= b["longest"] + 0.30 + 1e-9
        res["iii_ratio"] = round(a["sup_len"] / b["sup_len"], 4) if b["sup_len"] > 0 else None
        res["iii"] = bool(b["sup_len"] > 0 and a["sup_len"] >= 0.90 * b["sup_len"] - 1e-9)
        if self.a11 is not None:   # A11.3 (iii) alternative leg (recorded for every run; used only where the ratio leg misses)
            alt = d5_iii_alt(RA, RB, pA, pB, gA, gB, pts, role, b["sup_len"], b["longest"], alt_itf=alt_itf)
            res["_alt"] = alt; res["iii_alt"] = {k: v for k, v in alt.items() if not k.startswith("_")}
        if ctl and "C-D5" not in self.C and tag is None and zeq(z, D5_RUNS[0][0]) and at(r["body"], D5_RUNS[0][1], D5_RUNS[0][2]):
            sw = a["_st"]
            if sw:
                s = max(sw, key=lambda s: s["len"]); mid = 0.5 * (a["_sarc"][s["i0"]] + a["_sarc"][s["i1"]])
                c = d5_side(RA, pA, gA, pts, role, split_at=mid)
                self.C["C-D5"] = dict(z=z, body=r["body"][:2], stretch=round(s["len"], 3), split_arc=round(float(mid), 2),
                                      base=dict(all_anchored=a["all_anchored"], longest=a["longest"]), ctl={k: v for k, v in c.items() if not k.startswith("_")})
        return res

    # -------------------------------------------------------------------------------------------- mapping
    def env_for(self, z, side="N12"):
        vals = [(zz, e["maxA"], e["at"]) for zz, e in self.env[side].items() if abs(zz - z) <= 0.72 + 1e-6]
        if not vals: return None
        zz, m, a = max(vals, key=lambda v: v[1])
        return dict(max=m, z=zz, at=a, courses=len(vals))

    def classify(self, rows, part):
        """rows: dict kind -> list; part: dict of the A6 verdict parts (density ok, material ok/bins, cov rows).
        Returns (ok, table, offlist, items)"""
        items = {k: dict(rows=0, bad=[]) for k in ("D1", "D2", "D3", "D4", "D5", "D6")}
        off = []

        def put(item, row, ok, why=""):
            items[item]["rows"] += 1
            if not ok: items[item]["bad"].append(dict(row=row, why=why))
        # D1 longest per course
        d1long = {}
        for z, st in self.d1.items():
            u15 = [b["L"] for b in self.bunf if b["side"] == "N15" and zeq(b["z"], z)]; u12 = [b["L"] for b in self.bunf if b["side"] == "N12" and zeq(b["z"], z)]
            d1long[z] = dict(unmatched=(max(u15 or [0]), max(u12 or [0])), zone=(st["N15"]["longest_zone"], st["N12"]["longest_zone"]), n=(st["N15"]["n"], st["N12"]["n"]))
            d1long[z]["ok"] = d1long[z]["unmatched"][0] <= d1long[z]["unmatched"][1] + 0.25 + 1e-9 and d1long[z]["zone"][0] <= d1long[z]["zone"][1] + 0.25 + 1e-9
        for r in rows.get("bcount", []):
            z = r[0]
            if any(zeq(z, q) for q in D1_Z): put("D1", ("bcount",) + tuple(r), d1long.get(round(z, 2), {}).get("ok", False), "longest per course")
            else: off.append(("bcount",) + tuple(r))
        for side in ("N15", "N12"):
            for r in rows.get("bun", {}).get(side, []):
                if any(zeq(r["z"], q) for q in D1_Z) and r["body"][0] < D1_X + TOL:
                    f = [b for b in self.bunf if b["side"] == side and zeq(b["z"], r["z"]) and at(b["body"], *r["body"][:2], tol=0.02) and abs(b["L"] - r["L"]) < 0.002]
                    isd2 = side == "N15" and zeq(r["z"], D2_SITE[0]) and at(r["body"], D2_SITE[1], D2_SITE[2])
                    ok = bool(f) and (f[0]["absok"] or isd2) and d1long.get(round(r["z"], 2), {}).get("ok", False)
                    put("D1", ("bun", side, r["z"], r["body"][:2], r["L"], f[0]["feet"] if f else None, "D2" if isd2 else ""), ok, "feet / longest")
                else: off.append(("bun", side, r["z"], r["body"], r["L"]))
        for r in rows.get("banch", []):
            if zeq(r["z"], D2_SITE[0]) and at(r["body"], D2_SITE[1], D2_SITE[2]):
                d = [x for x in self.d2 if zeq(x["z"], r["z"]) and at(x["body"], *r["body"][:2], tol=0.02)]
                put("D2", ("banch", r["z"], r["body"][:2], r["L"], r["feet"]), bool(d) and d[0]["ok"], "F9 (3)")
            else: off.append(("banch", r["z"], r["body"], r["L"], r["feet"], r.get("twin")))
        for r in rows.get("flow", []):
            near = any(zeq(r["z"], q) for q in D3_NEAR_Z) and r["body"][0] <= D3_NEAR_X + TOL
            far = r["role"] == "Floating vertical shell" and D3_FAR[0] - 1e-3 <= r["z"] <= D3_FAR[1] + 1e-3
            if (near or far) and self.a11 is not None:   # A11.2: D3-B (Bridge) or D3-F (other INT), and D3-Z (body X < 38) or the far density bins
                x = self.a11["d3"].get(d3_key(r))
                if x is None: put("D3", ("flow", r["side"], r["z"], r["role"], r["body"][:2], r["L"], None), False, "no A11 record"); continue
                c1 = x["b_ok"] if r["role"] == "Bridge" else x["f_ok"]
                zr = self.a11["zone"].get(round(r["z"], 2)) if r["body"][0] < D3_ZONE_X else None
                c2 = (zr is not None and zr["ok"]) if r["body"][0] < D3_ZONE_X else part["dens"]
                put("D3", ("flow", r["side"], r["z"], r["role"], r["body"][:2], r["L"], x.get("epa_rel") if r["role"] == "Bridge" else x["r5"], zr["rel"] if zr else "dens"), bool(c1 and c2),
                    "%s %s / %s %s" % ("D3-B" if r["role"] == "Bridge" else "D3-F", c1, "D3-Z" if r["body"][0] < D3_ZONE_X else "far bins", c2))
            elif near or far:
                d = [x for x in self.disc if x["side"] == r["side"] and zeq(x["z"], r["z"]) and at(x["body"], *r["body"][:2], tol=0.02) and abs(x["L"] - r["L"]) < 0.002]
                put("D3", ("flow", r["side"], r["z"], r["role"], r["body"][:2], r["L"], d[0]["rel"] if d else None), bool(d) and d[0]["ok"] and part["dens"], "disc / density")
            else: off.append(("flow", r["side"], r["z"], r["role"], r["body"], r["L"]))
        for r in rows.get("dens", []): off.append(("dens",) + tuple(r))
        for r in rows.get("cont", []): off.append(("cont",) + tuple(r))
        runs = rows.get("rbad", [])
        for r in rows.get("cov", []):
            if r[0] == D4_BIN:
                inbin = [q for q in runs if D4_BIN <= q["body"][0] < D4_BIN + 20]
                ok = r[2] < 5.0 and abs(r[1] - r[2]) <= 0.20 + 1e-9 and not inbin
                put("D4", ("cov",) + tuple(r), ok, "N12 < 5.0, |d| <= 0.20, no listed run")
            else: off.append(("cov",) + tuple(r))
        for r in runs:
            if any(zeq(r["z"], q[0]) and at(r["body"], q[1], q[2]) for q in D5_RUNS):
                d = [x for x in self.d5 if x.get("tag") is None and zeq(x["z"], r["z"]) and at(x["body"], *r["body"][:2], tol=0.02)]
                ok = False; why = "no record"
                if d and d[0]["found"]:
                    x = d[0]; env = self.env_for(r["z"]); x["env"] = env
                    x["ii"] = x["ii_local"] or (env is not None and x["N15"]["longest"] <= env["max"] + 1e-9)
                    iii = x["iii"] or (self.a11 is not None and bool(x.get("iii_alt", {}).get("ok", False)))
                    ok = x["i"] and x["ii"] and iii
                    why = "(i) %s (ii) %s (iii) %s%s" % (x["i"], x["ii"], x["iii"], " / A11.3 alt %s (a %s b %s c %s)" % (x["iii_alt"]["ok"], x["iii_alt"]["a"], x["iii_alt"]["b"], x["iii_alt"]["c"]) if x.get("iii_alt") else "")
                put("D5", ("run", r["z"], r["body"][:2], r["L"], r["frac"]), ok, why)
            else: off.append(("run", r["z"], r["body"], r["L"], r["frac"]))
        for r in rows.get("feet", []): off.append(("feet",) + tuple(r))
        for r in rows.get("settings", []): off.append(("settings",) + tuple(r))
        mat_ok = part["mat_ok"]
        for r in rows.get("sflow", []):
            ok = r["role"] in ("Support", "Support interface") and r["pmax"] <= 0.0025 and mat_ok
            put("D6", ("sflow", r["side"], r["z"], r["role"], r["body"][:2], r["pmax"]), ok, "role / max / material")
        for r in rows.get("mat", []): off.append(("mat",) + tuple(r))
        ok = not off and all(not v["bad"] for v in items.values())
        return ok, items, off, d1long


def d3_key(r):
    return (r["side"], round(float(r["z"]), 2), round(float(r["body"][0]), 2), round(float(r["body"][1]), 2), round(float(r["L"]), 3))


def a6_rows_from_json(J):
    flow = [r for r in J["int_rows"] if r["flow"]]
    cont = [r for r in J["int_rows"] if not r["contained"]]
    return flow, cont


# ------------------------------------------------------------------------------------------------ light record read
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("n15"); ap.add_argument("n12"); ap.add_argument("--n15-proj", required=True); ap.add_argument("--a6-json", required=True)
    ap.add_argument("--log", required=True); ap.add_argument("--json"); ap.add_argument("--no-d6", action="store_true"); ap.add_argument("--zmax", type=float)
    a = ap.parse_args()
    LOGF[0] = a.log; open(a.log, "w").close()
    J = json.loads(Path(a.a6_json).read_text())
    flow, cont = a6_rows_from_json(J)
    info("A7.2 light record read (a7_dispo.py): N15 %s vs N12 %s; A6 rows from %s: anchoring %d, unmatched %d / %d, count %s, flow rows %d (N15 %d, N12 %d), runs %d, coverage FAIL bins %s" % (
        a.n15, a.n12, a.a6_json, len(J["banch"]), len(J["bun"]["N15"]), len(J["bun"]["N12"]), J["bcount"], len(flow), sum(1 for r in flow if r["side"] == "N15"),
        sum(1 for r in flow if r["side"] == "N12"), len(J["sup"]["rbad"]), [c for c in J["sup"]["cov"] if c[-1] != "ok"]))
    e15, _ = D.proj_settings(a.n15_proj); TOPZ = float(e15.get("support_top_z_distance"))
    byz = lambda L_: (lambda d: [d[round(r["z"], 2)].append(r) for r in L_] and d)(defaultdict(list))
    bun15, bun12, banchA6, flz, rbz = byz(J["bun"]["N15"]), byz(J["bun"]["N12"]), byz(J["banch"]), byz(flow), byz(J["sup"]["rbad"])
    DP = Dispo(); a71 = []; sflow = []; nsup = [0, 0]
    fa, fb = P.open_plate(a.n15), P.open_plate(a.n12)
    ga, gb = P.courses(fa, zmax=a.zmax), P.courses(fb, zmax=a.zmax)
    histA, histB = [], []; zprev = 0.0; nc = 0
    while True:
        x = next(ga, None); y = next(gb, None)
        if x is None or y is None: break
        za, rowsA = x; zb, rowsB = y
        assert abs(za - zb) < 1e-4
        nc += 1; h = round(za - zprev, 4); zprev = za; zk = round(za, 2)
        RA, RB = D.mkrec(za, h, rowsA), D.mkrec(za, h, rowsB)
        pA = histA[-1] if histA else None; pB = histB[-1] if histB else None
        gA = D.gap_of(histA, za, h, TOPZ); gB = D.gap_of(histB, za, h, TOPZ)
        # A7.1 on the A6 anchoring rows
        banch = []
        for r in banchA6.get(zk, []):
            i = find_road(RA, r["body"], r["L"], "Bridge")
            if i is None: a71.append(dict(r, found=False)); banch.append(r); continue
            f0, f1, _, _ = D.bridge_feet(RA, pA, i)
            j, hs = D.twin_of(RA, i, RB)
            if j is None: row = dict(z=za, body=r["body"], L=r["L"], feet=[round(f0, 3), round(f1, 3)], rule="A6 absolute (no N12 twin)", twin=None, ok=f0 >= 0.40 and f1 >= 0.40)
            else:
                t0, t1, _, _ = D.bridge_feet(RB, pB, j)
                row = dict(z=za, body=r["body"], L=r["L"], feet=[round(f0, 3), round(f1, 3)], rule="A7.1 twin",
                           twin=dict(body=D.body_of(RB["A"], j), L=round(float(RB["L"][j]), 3), haus=round(hs, 4), feet=[round(t0, 3), round(t1, 3)]), ok=D.a71_ok(f0, f1, t0, t1))
            a71.append(row)
            if not row["ok"]: banch.append(row)
        DP.on_course(za, RA, RB, pA, pB, gA, gB, bun={"N15": bun15.get(zk, []), "N12": bun12.get(zk, [])}, banch=banch, flow=flz.get(zk, []), rbad=rbz.get(zk, []))
        if not a.no_d6:   # support rows with matched-sample |dE/mm| > 0.0004, both ways (the A6.1 read restricted to support)
            for X, Y, side in ((RA, RB, "N15"), (RB, RA, "N12")):
                k = np.where(X["keep"] & (X["cls"] == 2))[0]
                if not len(k): continue
                nsup[0 if side == "N15" else 1] += len(k)
                dsum, pmax, mlen, _, _ = D.dedir(X["A"][k], X["ro"][k], Y)
                for q in np.where((mlen > 0) & (pmax > D.PS_LIM))[0]:
                    sflow.append(dict(side=side, z=za, role=X["ro"][k[q]], body=D.body_of(X["A"][k], q) + [round(za + M.DZ - 0.06, 2)], L=round(float(X["L"][k[q]]), 3), pmax=round(float(pmax[q]), 6)))
        histA.append(RA); histB.append(RB); histA = histA[-6:]; histB = histB[-6:]
        for R_ in (histA[:-1] + histB[:-1]):
            for kk in ("ctree", "tree", "dtree_k", "dtree_a"): R_.pop(kk, None)
        if nc % 50 == 0: emit("PROGRESS course %d z %.2f" % (nc, za))
    fa.close(); fb.close()
    J["banch_a7"] = [r for r in a71 if not r.get("ok", False)]
    report(DP, J, a71, sflow, nsup, flow, cont, a.json, light=True)
    ctl_lines(DP, None, preview=True)


def ctl_lines(DP, offl, preview=False):
    """C-D2, C-D3, C-D5 (and C-A7-OFFLIST when offl is given); preview = INFO lines (the record read), else CONTROL lines"""
    out = {}

    def put(name, passed, text):
        if preview: info("preview %s %s: %s" % (name, "would PASS (BROKEN)" if passed else "fails as required", text))
        else: ctl(name, passed, text)
        out[name] = not passed
    c = DP.C.get("C-D2")
    put("C-D2", c is None or c["ctl"]["ok"], "delete the z %s model roads within 0.25 of the first 1.00 of the D2 bridge: %s" % (
        c["base"]["prior_z"] if c else "10.88", "z %.2f body %s: %d prior roads deleted; unbacked runs %d -> %d %s, backed %.4f -> %.4f; D2 %s -> %s" % (
            c["z"], c["body"], c["ndrop"], c["base"]["nruns"], c["ctl"]["nruns"], c["ctl"]["runs"], c["base"]["backed"], c["ctl"]["backed"],
            "MEETS" if c["base"]["ok"] else "MISSES", "MEETS" if c["ctl"]["ok"] else "MISSES") if c else "NO SITE"))
    c = DP.C.get("C-D3")
    put("C-D3", c is None or c["ctl"]["ok"], "+5 %% E on one flagged z 42.56 FVS road (uncompensated): %s" % (
        "body %s (%.3f from 244.27, -7.81) L %.3f E %.5f: disc E N15 %.5f / N12 %.5f (%.3f %%) -> %.5f (%.3f %%); need within +-2 %%" % (
            c["body"], c["dist"], c["L"], c["E"], c["base"]["e15"], c["base"]["e12"], c["base"]["rel"], c["ctl"]["e15"], c["ctl"]["rel"]) if c else "NO SITE"))
    c = DP.C.get("C-D5")
    put("C-D5", c is None or c["ctl"]["all_anchored"], "insert a travel at the midpoint of run 1's longest unsupported stretch: %s" % (
        "z %.2f body %s: stretch %.3f split at arc %.2f; (i) all anchored %s -> %s; stretches %s" % (
            c["z"], c["body"], c["stretch"], c["split_arc"], c["base"]["all_anchored"], c["ctl"]["all_anchored"], c["ctl"]["st"][:3]) if c else "NO SITE"))
    if offl is not None:
        put("C-A7-OFFLIST", offl["ok"], offl["text"])
    return out


def report(DP, J, a71, sflow, nsup, flow, cont, jpath, light=False, ctl_rows=None):
    """emit the A7.1 / D1-D6 record lines and the mapping verdict; J holds the A6-format rows of the read"""
    if a71 is not None:
        fails = [r for r in a71 if not r.get("ok", False)]
        tw = [r for r in a71 if r.get("twin")]
        info("A7.1 anchoring on the A6 absolute rows (%d): twinned %d (identical feet in print order %d, identical as (min, max) %d, max |dfoot| as (min, max) %.3f; reversed print direction %s), untwinned %d; A7.1 failures %d %s" % (
            len(a71), len(tw), sum(1 for r in tw if r["twin"]["feet"] == r["feet"]), sum(1 for r in tw if sorted(r["twin"]["feet"]) == sorted(r["feet"])),
            max([max(abs(a_ - b_) for a_, b_ in zip(sorted(r["feet"]), sorted(r["twin"]["feet"]))) for r in tw] or [0.0]),
            [(r["z"], r["body"][:2], r["feet"], r["twin"]["feet"]) for r in tw if r["twin"]["feet"] != r["feet"]],
            sum(1 for r in a71 if r.get("twin") is None), len(fails), [(r["z"], r["body"][:2], r["L"], r["feet"], r.get("rule")) for r in fails]))
    banch = J["banch_a7"]
    for z, s in sorted(DP.d1.items()):
        info("D1 z %.2f: kept bridges N15 %d / N12 %d; longest at body X < 38.0 N15 %.3f / N12 %.3f; unmatched feet %s" % (
            z, s["N15"]["n"], s["N12"]["n"], s["N15"]["longest_zone"], s["N12"]["longest_zone"],
            [(b["side"], b["body"], b["L"], b["feet"], "ok" if b["absok"] else "no") for b in DP.bunf if zeq(b["z"], z) and not b["absok"]]))
    for d in DP.d2:
        info("D2 z %.2f body %s L %s (prior course z %s, chain %s roads %s long): unbacked runs on the bridge %d %s; bridge backed fraction %.4f (need >= 0.70); %s" % (
            d["z"], d["body"], d.get("L"), d.get("prior_z"), d.get("chain_roads"), d.get("chain_len"), d.get("nruns", -1), d.get("runs"), d.get("backed", 0), "MEETS" if d["ok"] else "MISSES"))
    nd = len(DP.disc); bad = [d for d in DP.disc if not d["ok"]]
    info("D3 disc (radius 1.00, INT roads outside the masks, clipped): %d rows (N15 %d, N12 %d), max |dE| %.3f %% (all-roads INFO max %.3f %%), outside +-2 %%: %d %s" % (
        nd, sum(1 for d in DP.disc if d["side"] == "N15"), sum(1 for d in DP.disc if d["side"] == "N12"), max([abs(d["rel"]) for d in DP.disc if d["found"]] or [0]),
        max([abs(d["all_rel"]) for d in DP.disc if d["found"]] or [0]), len(bad), [(d["side"], d["z"], d["body"], d.get("e15"), d.get("e12"), d.get("rel")) for d in bad[:8]]))
    for d in DP.d5:
        if not d["found"]: info("D5 run z %.2f body %s: NOT FOUND" % (d["z"], d["body"])); continue
        env = DP.env_for(d["z"]); d["env"] = env
        info("D5 run z %.2f body %s L %.3f (%s): N15 chain %s (closed %s), window %s: stretches %d, longest %.3f, all anchored %s, chain supported %.3f | N12 chain %s, stretches %d, longest %.3f, all anchored %s, supported %.3f | (i) %s, (ii) local %s / envelope %s, (iii) %s; longest N15 %s" % (
            d["z"], d["body"], d["L"], d["role"], d["N15"]["chain_len"], d["N15"]["closed"], d["N15"]["window"], d["N15"]["nst"], d["N15"]["longest"], d["N15"]["all_anchored"], d["N15"]["sup_len"],
            d["N12"]["chain_len"], d["N12"]["nst"], d["N12"]["longest"], d["N12"]["all_anchored"], d["N12"]["sup_len"], d["i"], d["ii_local"],
            "%.3f (z %.2f at %s, %d courses)" % (env["max"], env["z"], env["at"], env["courses"]) if env else None, "%s (%.4f)" % (d["iii"], d["iii_ratio"] or 0), d["N15"]["st"][:2]))
    e12 = DP.env["N12"]; e15 = DP.env["N15"]
    info("D5 envelope: unsupported-and-unbacked Overhang-wall stretches >= 10 on courses z <= %.2f with an interface below: N12 %d (max %.3f), N15 %d (max %.3f); max within z 1.64-3.08: N12 %.3f; variant (not supported) max N12 %.3f / N15 %.3f" % (
        ENV_ZMAX, sum(e["n10"] for e in e12.values()), max([e["maxA"] for e in e12.values()] or [0]), sum(e["n10"] for e in e15.values()), max([e["maxA"] for e in e15.values()] or [0]),
        max([e["maxA"] for z, e in e12.items() if 1.64 - 1e-6 <= z <= 3.08 + 1e-6] or [0]), max([e["maxB"] for e in e12.values()] or [0]), max([e["maxB"] for e in e15.values()] or [0])))
    if sflow is not None:
        roles = defaultdict(int)
        for r in sflow: roles[r["role"]] += 1
        info("D6 support rows with matched-sample |dE/mm| > 0.0004: %d (N15 %d, N12 %d of %s support roads read), roles %s, max %.6f; every row (side, z, role, body, pmax) in the JSON; first %s" % (
            len(sflow), sum(1 for r in sflow if r["side"] == "N15"), sum(1 for r in sflow if r["side"] == "N12"), nsup, dict(roles), max([r["pmax"] for r in sflow] or [0]),
            [(r["side"], r["z"], r["role"], r["body"], r["pmax"]) for r in sflow[:4]]))
    mat_ok = all(r[3] == "ok" for r in J["sup"]["matbins"]) and abs(J["sup"]["tot"][2]) <= 2.0
    dens_ok = all(r[5] != "FAIL" for r in J["dens"])
    rows = dict(bcount=J["bcount"], bun=J["bun"], banch=banch, flow=flow, cont=cont, dens=[r for r in J["dens"] if r[5] == "FAIL"],
                cov=[c for c in J["sup"]["cov"] if c[-1] != "ok"], rbad=J["sup"]["rbad"], sflow=sflow or [], feet=J.get("feet_bad", []), mat=[] if mat_ok else [("material", J["sup"]["tot"])],
                settings=J.get("settings_diff", []))
    ok, items, off, d1long = DP.classify(rows, dict(dens=dens_ok, mat_ok=mat_ok))
    for k, v in items.items():
        info("A7.2 %s: %d rows, %d miss the condition %s" % (k, v["rows"], len(v["bad"]), v["bad"][:4]))
    info("A7.2 D1 longest per course (unmatched N15 / N12; zone N15 / N12): %s" % {z: (v["unmatched"], v["zone"], v["ok"]) for z, v in d1long.items()})
    emit("CHECK A7.2-DISPO %s: every failing G-DRIFT-INT / G-SUP row of the %s read mapped to one item D1-D6 by course z and body (+-0.25) and meeting its condition: rows %d, off-list %d %s, missing a condition %d" % (
        "PASS" if ok else "FAIL", "A6 (record)" if light else "full", sum(v["rows"] for v in items.values()), len(off), off[:6], sum(len(v["bad"]) for v in items.values())))
    out = dict(ok=ok, items=items, off=[list(map(str, o)) for o in off], d1=DP.d1, d1long={str(k): v for k, v in d1long.items()}, bunf=DP.bunf, d2=DP.d2, disc=DP.disc, d5=DP.d5,
               env={s: {str(z): e for z, e in v.items()} for s, v in DP.env.items()}, a71=a71, sflow=sflow, controls=DP.C)
    if jpath: Path(jpath).write_text(json.dumps(out, default=str))
    return ok, items, off


# ------------------------------------------------------------------------------------------------ A11 disposition read
def a11_main(argv):
    """A11.5 Order 2: the disposition read on the existing P1F (no re-slice) with the A11.2 / A11.3 conditions and the A11.4
    controls. Rows = the A7 full read's failing G-DRIFT-INT / G-SUP rows (drift_a6.py unchanged; --full-json). Streams both
    plates to z 42.62 once; D1 / D2 / D4 / D6 conditions re-measured exactly as in A7 (D6 rows from the full read)."""
    import hashlib, zipfile, time
    ap = argparse.ArgumentParser(prog="a7_dispo.py --a11"); ap.add_argument("n15"); ap.add_argument("n12"); ap.add_argument("--n15-proj", required=True)
    ap.add_argument("--full-json", required=True); ap.add_argument("--full-log", required=True); ap.add_argument("--log", required=True); ap.add_argument("--json", required=True)
    ap.add_argument("--zmax", type=float, default=42.62)
    a = ap.parse_args(argv); t0 = time.time()
    LOGF[0] = a.log; open(a.log, "w").close()
    me = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

    def gsha(spec):
        p_, _, k = spec.partition(":"); return hashlib.sha256(zipfile.ZipFile(p_).read("Metadata/plate_%d.gcode" % int(k or 1))).hexdigest()
    J = json.loads(Path(a.full_json).read_text()); FL = Path(a.full_log).read_text()
    flow, cont = a6_rows_from_json(J)
    near = lambda r: any(zeq(r["z"], q) for q in D3_NEAR_Z) and r["body"][0] <= D3_NEAR_X + TOL
    far = lambda r: r["role"] == "Floating vertical shell" and D3_FAR[0] - 1e-3 <= r["z"] <= D3_FAR[1] + 1e-3
    d3rows = [r for r in flow if near(r) or far(r)]
    d3z = sorted(set(round(r["z"], 2) for r in d3rows)); zz = sorted(set(round(r["z"], 2) for r in d3rows if r["body"][0] < D3_ZONE_X))
    info("A11 disposition read (a7_dispo.py sha %s; drift_a6.py sha %s unchanged; no re-slice): N15 %s (plate G-code sha %s) vs N12 %s (plate G-code sha %s); rows from the A7 full read %s: flow rows %d of which D3 rows %d (N15 %d, N12 %d; Bridge %d, other %d) on courses %s; D3-Z courses %s; runs %d" % (
        me[:16], D.D_SHA, a.n15, gsha(a.n15)[:16], a.n12, gsha(a.n12)[:16], a.full_json, len(flow), len(d3rows), sum(1 for r in d3rows if r["side"] == "N15"), sum(1 for r in d3rows if r["side"] == "N12"),
        sum(1 for r in d3rows if r["role"] == "Bridge"), sum(1 for r in d3rows if r["role"] != "Bridge"), d3z, zz, len(J["sup"]["rbad"])))
    info("A11 constants: D3_R %.2f, D3_TOL %.2f, D3Z_TOL %.2f, D3B_PAR_DEG %.1f, D3B_GAP %s, D3B_OV %.2f, D3B_MINF %d, D5_LOST_MAX %.2f, D5_ALT_S12 %.1f, D5_PAD %.2f; (iii) alt sampling %.2f, N12 sample match <= %.2f; ported from rulings/a11/ field_a11.field, d3r_a11.disc_geo / region, seg_a11.zone_sum, spot_a11.d5_detail (lost)" % (
        D3_R, D3_TOL, D3Z_TOL, D3B_PAR_DEG, D3B_GAP, D3B_OV, D3B_MINF, D5_LOST_MAX, D5_ALT_S12, D5_PAD, D5_ALT_STEP, D5_MATCH))
    e15, _ = D.proj_settings(a.n15_proj); TOPZ = float(e15.get("support_top_z_distance"))
    byz = lambda L_: (lambda d: [d[round(r["z"], 2)].append(r) for r in L_] and d)(defaultdict(list))
    bun15, bun12, banch, flz, rbz = byz(J["bun"]["N15"]), byz(J["bun"]["N12"]), byz(J["banch"]), byz(flow), byz(J["sup"]["rbad"])
    d3byz = byz(d3rows)
    DP = Dispo(); DP.a11 = dict(d3={}, zone={}); SELF = dict(d3=[], zone={}, d5={}); C = {}; ctl_store = {}
    fa, fb = P.open_plate(a.n15), P.open_plate(a.n12)
    ga, gb = P.courses(fa, zmax=a.zmax), P.courses(fb, zmax=a.zmax)
    histA, histB = [], []; zprev = 0.0; nc = 0
    while True:
        x = next(ga, None); y = next(gb, None)
        if x is None or y is None: break
        za, rowsA = x; zb, rowsB = y
        assert abs(za - zb) < 1e-4
        nc += 1; h = round(za - zprev, 4); zprev = za; zk = round(za, 2)
        RA, RB = D.mkrec(za, h, rowsA), D.mkrec(za, h, rowsB)
        pA = histA[-1] if histA else None; pB = histB[-1] if histB else None
        gA = D.gap_of(histA, za, h, TOPZ); gB = D.gap_of(histB, za, h, TOPZ)
        DP.on_course(za, RA, RB, pA, pB, gA, gB, bun={"N15": bun15.get(zk, []), "N12": bun12.get(zk, [])}, banch=banch.get(zk, []), flow=flz.get(zk, []), rbad=rbz.get(zk, []))
        if zk in d3byz or zk in zz:
            RB2 = D.mkrec(za, h, rowsB)   # an independently parsed N12 record (S-D3-SELF)
            refs = {"N15": d3_course_ref(RA), "N12": d3_course_ref(RB)}; ref2 = d3_course_ref(RB2)
            for r in d3byz.get(zk, []):
                X = RA if r["side"] == "N15" else RB
                i = find_road(X, r["body"], r["L"], r["role"])
                row = dict(side=r["side"], z=r["z"], role=r["role"], body=r["body"][:2], L=r["L"], found=i is not None)
                if i is None:
                    row.update(b_ok=False, f_ok=False, r5=None); DP.a11["d3"][d3_key(r)] = row; continue
                cb = D.body_mid(X["A"][[i]])[0]
                e15, e12 = d3_disc_geo(RA, za, cb), d3_disc_geo(RB, za, cb)
                rel = (e15 / e12 - 1) if e12 else 9.9
                row.update(cb=[round(float(v), 3) for v in cb], e5=(round(e15, 5), round(e12, 5)), r5=round(100 * rel, 3), f_ok=bool(abs(rel) <= D3_TOL + 1e-12))
                s15, s12 = d3_disc_geo(RB2, za, cb), d3_disc_geo(RB, za, cb)
                srow = dict(side=r["side"], z=r["z"], body=r["body"][:2], role=r["role"], r5=round(100 * ((s15 / s12 - 1) if s12 else 9.9), 6))
                if r["role"] == "Bridge":
                    ep, nf, sp = d3_bridge_epa(X, i); ref = refs["N12" if r["side"] == "N15" else "N15"][0]
                    erel = (ep / ref - 1) if (ep is not None and ref) else None
                    row.update(epa=round(ep, 6) if ep is not None else None, nfield=nf, spacing=round(sp, 4) if sp else None, ref=round(ref, 6) if ref else None,
                               epa_rel=round(100 * erel, 3) if erel is not None else None, b_ok=bool(erel is not None and abs(erel) <= D3_TOL + 1e-12))
                    j2 = find_road(RB2, r["body"], r["L"], r["role"]) if r["side"] == "N12" else None
                    ep2 = d3_bridge_epa(RB2, j2)[0] if j2 is not None else None
                    ep1 = d3_bridge_epa(RB, j2)[0] if j2 is not None else None
                    srow.update(ref_diff=round(100 * (ref2[0] / refs["N12"][0] - 1), 6) if (ref2[0] and refs["N12"][0]) else None,
                                epa_diff=round(100 * (ep2 / ep1 - 1), 6) if (ep1 and ep2) else None)
                else: row.update(b_ok=False)
                DP.a11["d3"][d3_key(r)] = row; SELF["d3"].append(srow)
            if zk in zz:
                s15, s12 = d3_zone(RA, za), d3_zone(RB, za); rel = s15 / s12 - 1
                DP.a11["zone"][zk] = dict(e=(round(s15, 4), round(s12, 4)), rel=round(100 * rel, 3), ok=bool(abs(rel) <= D3Z_TOL + 1e-12))
                SELF["zone"][zk] = round(100 * (d3_zone(RB2, za) / s12 - 1), 6)
            # ---- controls (A11.4)
            if zk == 10.16 and "C-D3-B" not in C:
                k = np.where((RA["ro"] == "Bridge") & (RA["bx"] < D3_ZONE_X) & (RA["L"] >= D3B_REF_L))[0]; bm = D.body_mid(RA["A"][k])
                kk = int(k[int(np.argmin(np.hypot(bm[:, 0] - 17.83, bm[:, 1] - 3.35)))]); epm = RA["A"][:, 4] / np.maximum(RA["L"], 1e-9); e2 = epm.copy(); e2[kk] *= 1.05
                b0, b1, ref = d3_bridge_epa(RA, kk)[0], d3_bridge_epa(RA, kk, e2)[0], refs["N12"][0]
                C["C-D3-B"] = dict(road=D.body_of(RA["A"], kk), L=round(float(RA["L"][kk]), 3), base=b0, ctl=b1, ref=ref, base_rel=100 * (b0 / ref - 1), rel=100 * (b1 / ref - 1),
                                   passed=bool(b1 is not None and abs(b1 / ref - 1) <= D3_TOL + 1e-12))
            if zk == 11.72 and "C-D3-Z" not in C:
                fac = np.ones(len(RA["A"])); m = (RA["cls"] == 1) & RA["keep"] & (RA["bx"] < D3_ZONE_X); fac[m] = 1.02
                s0, s1, s12 = d3_zone(RA, za), d3_zone(RA, za, fac), d3_zone(RB, za)
                C["C-D3-Z"] = dict(n=int(m.sum()), base=100 * (s0 / s12 - 1), rel=100 * (s1 / s12 - 1), passed=bool(abs(s1 / s12 - 1) <= D3Z_TOL + 1e-12))
            if zk == 42.56 and "C-D3-F-AREA" not in C:
                q = np.where(RA["keep"] & (RA["ro"] == "Floating vertical shell"))[0]; bm = D.body_mid(RA["A"][q])
                k = int(q[int(np.argmin(np.hypot(bm[:, 0] - 244.27, bm[:, 1] + 7.81)))]); cb = D.body_mid(RA["A"][[k]])[0]
                p_, q_ = M.to_body(RA["A"][[k], 0:2])[0], M.to_body(RA["A"][[k], 2:4])[0]; u = (q_ - p_) / np.hypot(*(q_ - p_)); epmk = RA["A"][k, 4] / RA["L"][k]
                e12 = d3_disc_geo(RB, za, cb); e0 = d3_disc_geo(RA, za, cb)
                ii, Ls, _ = d3_int(RA); inside = shapely.intersects(Ls, shapely.Point(*cb).buffer(D3_R, 256))
                fac = np.ones(len(RA["A"])); fac[ii[inside]] = 1.05; e5 = d3_disc_geo(RA, za, cb, fac=fac)
                seg = {L_: d3_disc_geo(RA, za, cb, extra=[(cb - u * L_ / 2, cb + u * L_ / 2, epmk * L_)]) for L_ in (0.5, 1.0)}
                base = dict(road=[round(float(v), 2) for v in cb], L=round(float(RA["L"][k]), 3), E=round(float(RA["A"][k, 4]), 5), base=100 * (e0 / e12 - 1))
                C["C-D3-F-AREA"] = dict(base, n=int(inside.sum()), rel=100 * (e5 / e12 - 1), passed=bool(abs(e5 / e12 - 1) <= D3_TOL + 1e-12))
                C["C-D3-F-SEG"] = dict(base, Eseg=round(float(epmk), 5), rel=100 * (seg[1.0] / e12 - 1), passed=bool(abs(seg[1.0] / e12 - 1) <= D3_TOL + 1e-12))
                C["RES-0.50"] = dict(base, Eseg=round(float(epmk * 0.5), 5), rel=100 * (seg[0.5] / e12 - 1))
        if zk == 3.20:
            r3 = [r for r in rbz.get(zk, []) if at(r["body"], 235.47, 1.01)]
            base = [x for x in DP.d5 if x.get("tag") is None and zeq(x["z"], za) and x["found"] and at(x["body"], 235.47, 1.01, tol=0.02)]
            if r3 and base and gA is not None:
                for name, b0, b1 in (("C-D5-III-B", (44.58, -1.25), (43.23, -0.75)), ("C-D5-III-C", (235.40, 1.08), (235.60, 0.86))):
                    isl = island_region(base[0]["_alt"], np.array(b0), np.array(b1))
                    alt_itf, cut = cut_itf(gA, isl["region"])
                    x = DP.d5_row(za, r3[0], RA, RB, pA, pB, gA, gB, ctl=False, alt_itf=alt_itf, tag=name)
                    nr0, _ = near_over(isl["Pp"], pA, gA); nr1, _ = near_over(isl["Pp"], pA, gA, alt_itf)   # literal-plant check
                    ctl_store[name] = dict(island=dict(L=isl["L"], at=isl["at"], dist=isl["dist"], n=len(isl["Pp"]), sup0=int(nr0.sum()), sup1=int(nr1.sum())), cut=cut, x=x)
        if zk in (3.20, 3.92) and rbz.get(zk):   # S-D3-SELF on (iii): N12 against N12 (second parse) on runs 3 and 5
            for x in [x for x in DP.d5 if x.get("tag") is None and zeq(x["z"], za) and x["found"]]:
                covB, sB_ = D.coverage(RB, pB, gB); hit = None
                for rr, Lr in D.runs_of(RB, sB_):
                    c0 = M.to_body(sB_["Pp"][rr[[0]]])[0]
                    if abs(c0[0] - x["body"][0]) <= 0.02 and abs(c0[1] - x["body"][1]) <= 0.02 and abs(Lr - x["L"]) <= 0.002: hit = rr; break
                if hit is not None:
                    pts = sB_["Pp"][hit]; RB2 = D.mkrec(za, h, rowsB)
                    sa = d5_side(RB2, pB, gB, pts, x["role"]); sb = d5_side(RB, pB, gB, pts, x["role"])
                    alt = d5_iii_alt(RB2, RB, pB, pB, gB, gB, pts, x["role"], sb["sup_len"], sb["longest"])
                    SELF["d5"][zk] = dict(ratio=round(sa["sup_len"] / sb["sup_len"], 6) if sb["sup_len"] else None, lost=alt["lost"], gained=alt["gained"])
        histA.append(RA); histB.append(RB); histA = histA[-6:]; histB = histB[-6:]
        for R_ in (histA[:-1] + histB[:-1]):
            for kk in ("ctree", "tree", "dtree_k", "dtree_a", "d3int", "d3ref"): R_.pop(kk, None)
        if nc % 50 == 0: emit("PROGRESS course %d z %.2f (%.0f s)" % (nc, za, time.time() - t0))
    fa.close(); fb.close()
    a11_report(DP, J, FL, flow, cont, d3rows, zz, C, ctl_store, SELF, a, me, t0)


def a11_report(DP, J, FL, flow, cont, d3rows, zz, C, ctl_store, SELF, a, me, t0):
    import time
    R3 = DP.a11["d3"]; rows = [R3.get(d3_key(r)) for r in d3rows]
    br = [x for x in rows if x and x["role"] == "Bridge"]; ot = [x for x in rows if x and x["role"] != "Bridge"]
    nearf = [x for x in ot if x["body"][0] < D3_ZONE_X]; farf = [x for x in ot if x["body"][0] >= D3_ZONE_X]
    for z in sorted(set(x["z"] for x in br)):
        b = [x for x in br if zeq(x["z"], z)]
        info("D3-B z %.2f: Bridge rows %d (N15 %d, N12 %d): field roads %s, spacing %s..%s; EPA rel to the other kit's course median max |%%| %.3f; misses %s" % (
            z, len(b), sum(1 for x in b if x["side"] == "N15"), sum(1 for x in b if x["side"] == "N12"), sorted(set(x.get("nfield") for x in b)),
            min([x["spacing"] for x in b if x.get("spacing")] or [0]), max([x["spacing"] for x in b if x.get("spacing")] or [0]),
            max([abs(x["epa_rel"]) for x in b if x.get("epa_rel") is not None] or [9e9]), [(x["side"], x["body"], x.get("epa"), x.get("ref"), x.get("epa_rel"), x.get("nfield")) for x in b if not x["b_ok"]]))
    info("D3-B: %d Bridge rows, pass %d, max |EPA/ref - 1| %.3f %% (need <= 2.0 %%); no field (< 3 roads, FAIL) %d; INFO r 5.00 disc on the Bridge rows max |%%| %.3f" % (
        len(br), sum(1 for x in br if x["b_ok"]), max([abs(x["epa_rel"]) for x in br if x.get("epa_rel") is not None] or [9e9]), sum(1 for x in br if x.get("epa") is None),
        max([abs(x["r5"]) for x in br if x.get("r5") is not None] or [0])))
    info("D3-F (r %.2f disc, INT roads clipped to disc minus active masks): %d rows (near X < 38: %d, far: %d), pass %d; max |%%| near %.3f at %s, far %.3f at %s; misses %s" % (
        D3_R, len(ot), len(nearf), len(farf), sum(1 for x in ot if x["f_ok"]),
        max([abs(x["r5"]) for x in nearf] or [0]), max(nearf, key=lambda x: abs(x["r5"]))["body"] if nearf else None,
        max([abs(x["r5"]) for x in farf] or [0]), (lambda q: (q["side"], q["z"], q["body"]))(max(farf, key=lambda x: abs(x["r5"]))) if farf else None,
        [(x["side"], x["z"], x["body"], x["r5"]) for x in ot if not x["f_ok"]]))
    for z, v in sorted(DP.a11["zone"].items()):
        info("D3-Z z %.2f: INT E at body X < 38 clipped outside the active masks N15 %.4f / N12 %.4f = %+.3f %% (need within +-1.0 %%) %s" % (z, v["e"][0], v["e"][1], v["rel"], "MEETS" if v["ok"] else "MISSES"))
    for d in DP.d5:
        if not d.get("found") or d.get("tag"): continue
        al = d.get("iii_alt") or {}
        info("D5 run z %.2f body %s: (iii) ratio %.4f (%s); A11.3 alt: (a) S12 %.3f < 20.0 %s, (b) lost %.3f <= 2.00 %s (gained %.3f; N15/N12 supported at 0.05: %.3f / %.3f; chain %s; match max %.4f), (c) stretches holding lost samples %s <= cap %.3f (N12 window longest %.3f + 0.30), anchored: %s -> alt %s" % (
            d["z"], d["body"], d["iii_ratio"] or 0, "MEETS" if d["iii"] else "misses", al.get("s12", 0), al.get("a"), al.get("lost", 0), al.get("b"), al.get("gained", 0), al.get("sup15", 0), al.get("sup12", 0),
            al.get("chain"), al.get("match_max", 0), [(s["len"], s["lost"], s["at"]) for s in al.get("st", [])], al.get("cap", 0), d["N12"]["longest"], al.get("c"), "MEETS" if al.get("ok") else "misses"))
    # classify with the full read's rows
    feetbins = [r for r in J["sup"]["feetbins"] if r[3] != "ok"]
    nv = "N15 on Top surface / Outer wall 0, without an N12 foot within 2.0: 0" in FL; sd_empty = "; diff empty" in FL
    mat_ok = all(r[3] == "ok" for r in J["sup"]["matbins"]) and abs(J["sup"]["tot"][2]) <= 2.0
    dens_ok = all(r[5] != "FAIL" for r in J["dens"])
    rws = dict(bcount=J["bcount"], bun=J["bun"], banch=J["banch"], flow=flow, cont=cont, dens=[r for r in J["dens"] if r[5] == "FAIL"],
               cov=[c for c in J["sup"]["cov"] if c[-1] != "ok"], rbad=J["sup"]["rbad"], sflow=J["sflow"], feet=feetbins + ([] if nv else [("new visible feet", "see full log")]),
               mat=[] if mat_ok else [("material", J["sup"]["tot"])], settings=[] if sd_empty else [("settings", "diff not empty in the full log")])
    ok, items, off, d1long = DP.classify(rws, dict(dens=dens_ok, mat_ok=mat_ok))
    info("rows from the full read: feet bins not ok %d, new visible feet 0 (full log) %s, settings diff empty (full log) %s, material ok %s (tot %s), far density bins ok %s" % (len(feetbins), nv, sd_empty, mat_ok, J["sup"]["tot"], dens_ok))
    for k, v in items.items():
        info("A7.2/A11 %s: %d rows, %d miss the condition %s" % (k, v["rows"], len(v["bad"]), v["bad"][:6]))
    emit("CHECK A7.2-DISPO-A11 %s: every failing G-DRIFT-INT / G-SUP row of the A7 full read mapped to one item D1-D6 by course z and body (+-0.25) and meeting its condition (D3 per A11.2, D5 per A11.3): rows %d, off-list %d %s, missing a condition %d %s" % (
        "PASS" if ok else "FAIL", sum(v["rows"] for v in items.values()), len(off), off[:6], sum(len(v["bad"]) for v in items.values()), [b for v in items.values() for b in v["bad"]][:6]))
    # ---- controls
    res = {}

    def put(name, passed, text): ctl(name, passed, text); res[name] = not passed
    c = C.get("C-D3-B")
    put("C-D3-B", c is None or c["passed"], "+5 %% E on the N15 z 10.16 (17.83, 3.35) Bridge road, uncompensated: %s" % (
        "road %s L %.3f: EPA %.5f -> %.5f against the N12 course median %.5f: %+.3f %% -> %+.3f %% (need within +-2.0 %%)" % (c["road"], c["L"], c["base"], c["ctl"], c["ref"], c["base_rel"], c["rel"]) if c else "NO SITE"))
    c = C.get("C-D3-F-AREA")
    put("C-D3-F-AREA", c is None or c["passed"], "+5 %% E on every INT road intersecting the r 5.00 disc of the z 42.56 (244.27, -7.81) FVS road: %s" % (
        "road %s L %.3f E %.5f, %d roads: disc %+.3f %% -> %+.3f %% (need within +-2.0 %%)" % (c["road"], c["L"], c["E"], c["n"], c["base"], c["rel"]) if c else "NO SITE"))
    c = C.get("C-D3-F-SEG")
    put("C-D3-F-SEG", c is None or c["passed"], "duplicate a 1.00 piece of that road centred on its midpoint: %s" % (
        "E/mm %.5f (piece E %.5f): disc %+.3f %% -> %+.3f %% (need within +-2.0 %%)" % (c["Eseg"], c["Eseg"], c["base"], c["rel"]) if c else "NO SITE"))
    c = C.get("RES-0.50")
    if c: info("D3-F resolution (A11.4, INFO, not a control): a duplicated 0.50 piece (E %.5f) reads %+.3f %%" % (c["Eseg"], c["rel"]))
    c = C.get("C-D3-Z")
    put("C-D3-Z", c is None or c["passed"], "+2 %% E on every N15 INT road at body X < 38 outside the masks on z 11.72: %s" % (
        "%d roads: zone sum %+.3f %% -> %+.3f %% (need within +-1.0 %%)" % (c["n"], c["base"], c["rel"]) if c else "NO SITE"))
    for name, want in (("C-D5-III-B", "iii"), ("C-D5-III-C", "c")):
        s_ = ctl_store.get(name)
        if not s_ or not s_["x"].get("found"): put(name, True, "NO SITE"); continue
        x = s_["x"]; env = DP.env_for(x["z"]); al = x["iii_alt"]
        ii_ = x["ii_local"] or (env is not None and x["N15"]["longest"] <= env["max"] + 1e-9)
        iii_ = x["iii"] or al["ok"]; okp = x["i"] and ii_ and iii_
        reason = (want == "iii" and x["i"] and not iii_) or (want == "c" and x["i"] and ii_ and al["a"] and al["b"] and not x["iii"] and not al["c"])
        put(name, okp or not reason, "delete the support interface (gap course z %s) under run 3's island %s (found %.3f at %s, end match %.3f; %.3f of interface deleted, clip reach 0.30 + %.2f; island 0.05 samples supported %d / %d -> %d): (i) %s, (ii) %s (local %s, envelope %s), (iii) ratio %.4f %s, alt (a) %s (b) lost %.3f %s (c) %s stretches %s cap %.3f [A7 (ii) datum 0.10 window stretches %s] -> D5 %s; %s" % (
            "3.20 - 0.36", "(44.58, -1.25)->(43.23, -0.75)" if want == "iii" else "(235.40, 1.08)->(235.60, 0.86)", s_["island"]["L"], s_["island"]["at"], s_["island"]["dist"], s_["cut"], D5_CUT_MARGIN, s_["island"]["sup0"], s_["island"]["n"], s_["island"]["sup1"],
            x["i"], ii_, x["ii_local"], env["max"] if env else None, x["iii_ratio"] or 0, x["iii"], al["a"], al["lost"], al["b"], al["c"], [(q["len"], q["anchored"]) for q in al["st"]], al["cap"], [(q["len"], q["anchored"]) for q in x["N15"].get("st", [])[:3]],
            "MEETS" if okp else "FAILS", "fails on the stated leg" if reason else "NOT on the stated leg (%s)" % ("(iii)" if want == "iii" else "(c) alone")))
    # unchanged A7 controls re-run here (C-D2, C-D5) and the retired C-D3
    c = DP.C.get("C-D2")
    put("C-D2", c is None or c["ctl"]["ok"], "(A7, unchanged) delete the z 10.88 model roads within 0.25 of the first 1.00 of the D2 bridge: %s" % (
        "%d prior roads deleted; unbacked runs %d -> %d, backed %.4f -> %.4f; D2 %s -> %s" % (c["ndrop"], c["base"]["nruns"], c["ctl"]["nruns"], c["base"]["backed"], c["ctl"]["backed"],
                                                                                          "MEETS" if c["base"]["ok"] else "MISSES", "MEETS" if c["ctl"]["ok"] else "MISSES") if c else "NO SITE"))
    c = DP.C.get("C-D5")
    put("C-D5", c is None or c["ctl"]["all_anchored"], "(A7, unchanged) insert a travel at the midpoint of run 1's longest unsupported stretch: %s" % (
        "stretch %.3f split at arc %.2f; (i) all anchored %s -> %s" % (c["stretch"], c["split_arc"], c["base"]["all_anchored"], c["ctl"]["all_anchored"]) if c else "NO SITE"))
    c = DP.C.get("C-D3")
    if c: info("C-D3 RETIRED (A11.4; not counted): +5 %% on one road at r 1 reads %.3f %% -> %.3f %% (below resolution)" % (c["base"]["rel"], c["ctl"]["rel"]))
    ol = [l for l in FL.splitlines() if l.startswith("CONTROL C-A7-OFFLIST")]
    info("C-A7-OFFLIST (A7, unchanged; the off-list row is a G-SUP run at z 0.68, not a D3 / D5 row, so A11 cannot map it): full read %s: %s" % (a.full_log, ol[0][:160] if ol else "NOT FOUND"))
    # ---- S-D3-SELF
    sd = SELF["d3"]; mx = max([abs(q["r5"]) for q in sd] or [9e9])
    mb = max([abs(q.get("ref_diff") or 0) for q in sd if q["role"] == "Bridge"] + [abs(q.get("epa_diff") or 0) for q in sd if q["role"] == "Bridge"] or [0])
    nb_ok = sum(1 for q in sd if q["role"] == "Bridge" and q.get("ref_diff") is not None)
    mz = max([abs(v) for v in SELF["zone"].values()] or [9e9]); m5 = SELF["d5"]
    sok = len(sd) == len(d3rows) and mx < 5e-7 and mb < 5e-7 and mz < 5e-7 and all(abs((v["ratio"] or 0) - 1) < 1e-9 and v["lost"] == 0 for v in m5.values()) and len(m5) == 2
    emit("CHECK S-D3-SELF %s: N12 against N12 (second parse), must read 0: D3-F r 5.00 disc on all %d / %d D3 rows max |%%| %.6f; D3-B course-median and row-EPA kit difference max |%%| %.6f (%d Bridge rows with a reference); D3-Z %s; (iii) runs z 3.20 / 3.92 ratio / lost %s" % (
        "PASS" if sok else "FAIL", len(sd), len(d3rows), mx, mb, nb_ok, {k: v for k, v in SELF["zone"].items()}, {k: (v["ratio"], v["lost"]) for k, v in m5.items()}))
    # ---- R-D3-LEAD
    g = lambda side, z, bx, by, role=None: next((x for x in rows if x and x["side"] == side and zeq(x["z"], z) and at(x["body"], bx, by, tol=0.02) and (role is None or x["role"] == role)), None)
    r1 = g("N15", 12.08, 21.49, 0.29); r2 = g("N15", 10.16, 17.83, 3.35, "Bridge")
    fmax = max([abs(x["r5"]) for x in ot] or [0]); d3r = next((d for d in DP.d5 if d.get("found") and not d.get("tag") and zeq(d["z"], 3.20)), None)
    lost3 = d3r["iii_alt"]["lost"] if d3r and d3r.get("iii_alt") else None
    chk = [("z 12.08 (21.49, 0.29) r 5", r1["r5"] if r1 else None, 0.876, 0.02), ("z 10.16 (17.83, 3.35) EPA", r2.get("epa_rel") if r2 else None, 0.01, 0.05),
           ("D3-F max", fmax, 0.932, 0.02), ("run 3 lost", lost3, 1.343, 0.05)]
    rok = all(v is not None and abs(v - w) <= t + 1e-9 for _, v, w, t in chk)
    emit("CHECK R-D3-LEAD %s: reproduction of the lead's numbers: %s" % ("PASS" if rok else "FAIL", "; ".join("%s %s (lead %.3f +- %.2f)" % (n, "%.3f" % v if v is not None else None, w, t) for n, v, w, t in chk)))
    allc = all(res.values())
    info("A11 drift cell: G-DRIFT-INT and G-SUP FAIL as written (A6; drift_a6.py sha %s unchanged, full read %s); disposition by A7.2 as amended by A11: %s; controls %s; S-D3-SELF %s; R-D3-LEAD %s; %.0f s" % (
        D.D_SHA, a.full_log, "every row mapped and every condition met" if ok else "NOT every row dispositioned (stop rule 9: disclosed FAIL)", "all NEGATIVE CONTROL OK" if allc else "NOT all OK %s" % [k for k, v in res.items() if not v],
        "PASS" if sok else "FAIL", "PASS" if rok else "FAIL", time.time() - t0))
    out = dict(sha=me, ok=ok, items=items, off=[list(map(str, o)) for o in off], d3=[x for x in rows], zone={str(k): v for k, v in DP.a11["zone"].items()},
               d5=[{k: v for k, v in d.items() if not k.startswith("_")} for d in DP.d5], d1=DP.d1, d2=DP.d2, env={s: {str(z): e for z, e in v.items()} for s, v in DP.env.items()},
               controls={k: v for k, v in C.items()}, ctl_d5={k: dict(island=v["island"], cut=v["cut"], x={kk: vv for kk, vv in v["x"].items() if not kk.startswith("_")}) for k, v in ctl_store.items()},
               self=SELF, ctl_ok=res, s_self=sok, r_lead=dict(ok=rok, rows=chk))
    Path(a.json).write_text(json.dumps(out, default=str, indent=0))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--a11": a11_main(sys.argv[2:])
    else: main()
