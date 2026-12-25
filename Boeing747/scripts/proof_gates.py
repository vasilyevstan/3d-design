"""C30 proof-job gates (B10 / Z10) from the sliced G-code, each with its negative control:
  PJ-S : G5 (key fit, engagement/spare, support only under the bottom flat, unbacked runs), G12-key (deposited Sx/Sy per 0.5 slab)
  PJ-G : G5-gear (unbacked), G6 (stack, slot, lug bore, lug wall + 2 roads, cheek bore common axis, visibility), G12-gear (lug net
         section, oleo section >= 85 % CAD + >= 4 roads)
usage: proof_gates.py PROOF_DIR [S] [G] [FB] [--out DIR]  -> (DIR or PROOF_DIR)/proof_gates_<which>.json, prints GATE / CONTROL lines
FF6 (C30 FINAL-F): G5-sup = exact capsule support contact (48 segs/quadrant) over the key window; FF10 C07 width-true anchors, full
972-side clearance inventory; C08 FB5 seam merge only by the path's own end-caps, with before/after counts.
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, MultiLineString, box as sbox
from shapely.ops import polylabel, unary_union

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30paths as P  # noqa: E402

D = Path(sys.argv[1])
CHAL = CP.c30("challenger")
RES, LINES = {}, []


def line(kind, name, ok, msg):
    s = f"{kind} {name}: {'PASS' if ok else 'FAIL'} {msg}"
    LINES.append(s); print(s, flush=True)
    return ok


def gate(name, ok, msg):
    return line("GATE", name, ok, msg)


def control(name, failed, msg):
    s = f"CONTROL {name}: {'NEGATIVE CONTROL OK (gate FAILS)' if failed else 'CONTROL DID NOT FAIL'} {msg}"
    LINES.append(s); print(s, flush=True)
    return failed


def courses(R, m):
    z = np.round(R["ztop"][m], 4)
    return np.unique(z)


def model_mask(R, obj_name):
    o = [k for k, v in R["names"].items() if v == obj_name]
    if not o and set(R["names"].values()) == {None}:
        o = [0]                                   # single-object job: the slicer emits no object labels
    return (R["obj"] == o[0]) & ~P.feat_mask(R, P.SKIP_TEST) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5)


def zshift(R):
    m = ~P.feat_mask(R, P.SKIP_TEST) & (R["obj"] > 0)
    z = R["ztop"][m]
    return float(z.min() - np.median(R["h"][m][z == z.min()]))


def chord(poly, p0, p1, inside_pt):
    """Interval along the line p0->p1 (param in mm from p0) of `poly` piece containing / void containing inside_pt."""
    ln = LineString([p0, p1])
    x = ln.intersection(poly)
    segs = []
    for g in getattr(x, "geoms", [x]):
        if g.is_empty or g.geom_type != "LineString":
            continue
        a = ln.project(Point(g.coords[0])); b = ln.project(Point(g.coords[-1]))
        segs.append((min(a, b), max(a, b)))
    return sorted(segs)


def solid_at(segs, t):
    for a, b in segs:
        if a - 1e-6 <= t <= b + 1e-6:
            return a, b
    return None


def void_at(segs, t, L):
    lo, hi = 0.0, L
    for a, b in segs:
        if b <= t:
            lo = max(lo, b)
        elif a >= t:
            hi = min(hi, a)
        else:
            return None
    return lo, hi


def sect_props(rects):
    """rects [(y0, y1, z0, z1)] disjoint -> Sx (about horizontal centroid axis), Sy, area."""
    if not rects:
        return 0, 0, 0
    r = np.array(rects)
    b = r[:, 1] - r[:, 0]; h = r[:, 3] - r[:, 2]; A = b * h
    yc = (r[:, 0] + r[:, 1]) / 2; zc = (r[:, 2] + r[:, 3]) / 2
    At = A.sum(); yb = (A * yc).sum() / At; zb = (A * zc).sum() / At
    Ix = (b * h ** 3 / 12 + A * (zc - zb) ** 2).sum(); Iy = (h * b ** 3 / 12 + A * (yc - yb) ** 2).sum()
    cz = max(r[:, 3].max() - zb, zb - r[:, 2].min()); cy = max(r[:, 1].max() - yb, yb - r[:, 0].min())
    return Ix / cz, Iy / cy, At


SUP_FEATS = ("Support", "Support interface", "Support transition")
QSEG = 48                                             # FF6: exact capsules, 48 segments per quadrant
KEY_XLEN = 18.8                                       # key window X_CUT .. X_CUT + 18.8 (engagement + lead)
KEY_YWIN = 8.0                                        # key window |y| < 8
BIN = 2.0                                             # FF6 longitudinal backing bin
# FF6 butt-face clearance region (aircraft frame): the strip in front of the fore butt face that the key enforcer leaves clear
# (G.key_enforcer starts at X_CUT + 0.30), over the receiver-sleeve envelope that mates on that face: |y| <= KEY_W/2 + REC_GAP +
# SLEEVE_OFF (8.6), z from the sleeve bottom kb - REC_GAP - SLEEVE_OFF (kb - 1.60) to the key top + the same envelope (both below
# and above kb). Any support area inside it FAILS.
BUTT_DX = 0.30
BUTT_ENV = G.REC_GAP + G.SLEEVE_OFF


def _caps(rows, i, qs=QSEG):
    a, b, c, e, w = rows["x0"][i], rows["y0"][i], rows["x1"][i], rows["y1"][i], rows["w"][i]
    if abs(a - c) + abs(b - e) > 1e-9:
        return LineString(((a, b), (c, e))).buffer(w / 2, quad_segs=qs)
    return Point(a, b).buffer(w / 2, quad_segs=qs)


def _air_rows(R, m, d, zs):
    """Roads under mask m in the aircraft frame (x, y, top z, h, w)."""
    return dict(x0=R["x0"][m] - d[0], y0=R["y0"][m] - d[1], x1=R["x1"][m] - d[0], y1=R["y1"][m] - d[1],
                z=np.round(R["ztop"][m] - zs - d[2], 4), h=R["h"][m],
                w=np.clip(np.where(np.isfinite(R["w"][m]), R["w"][m], .42), .05, 1.2))


def _bbox_hit(rows, box4):
    """FF6 expanded bounding-box cull: road bbox grown by half-width + 0.01 intersects box4 (xlo, ylo, xhi, yhi)."""
    e = rows["w"] / 2 + 0.01
    return ((np.maximum(rows["x0"], rows["x1"]) + e >= box4[0]) & (np.minimum(rows["x0"], rows["x1"]) - e <= box4[2]) &
            (np.maximum(rows["y0"], rows["y1"]) + e >= box4[1]) & (np.minimum(rows["y0"], rows["y1"]) - e <= box4[3]))


def support_contact(R, m_male, d, zs, win=0.25, drop_support=False, xlen=KEY_XLEN, cut=None, extra=None):
    """FINAL-F FF6 G5-sup (replaces the FE1 midpoint filters). Every support / interface / transition road whose expanded bbox
    (hw + 0.01) touches the key window, the butt-face clearance region or the old 'near' window is taken as an exact capsule
    (48 segments / quadrant):
      contact  = (capsule clipped to the key window X_CUT..+18.8, |y| < 8) intersect (capsules of male deposits whose bottom lies
                 0.00..win above that support road's top); half-width = max |y| over ALL clipped contact; area; per-road X extent
                 -> 2.0 mm bins over 0..18.8 (each must hold >= 1 contacting road) and the largest X gap (sliding 2.0 check);
      overlap  = support capsule area inside male deposits of overlapping z (same space), key window + butt region;
      butt     = support capsule area inside the butt-face clearance region (X_CUT..X_CUT+0.30, |y| <= 8.6, kb-1.60..top);
      above    = roads with top > kb - 0.15 whose capsule meets X_CUT-0.5..+19.5, |y| < 9.
    cut   : aircraft-x intervals [(x_lo, x_hi)] removed from the support geometry (control);
    extra : synthetic support roads in the aircraft frame dict(x0, y0, x1, y1, z, h, w) appended (control)."""
    X = G.X_CUT
    kb = G.KEY_Z - G.KEY_H / 2
    ktop = G.KEY_Z + G.KEY_H / 2
    W = sbox(X, -KEY_YWIN, X + xlen, KEY_YWIN)
    yb = G.KEY_W / 2 + BUTT_ENV
    BF = sbox(X, -yb, X + BUTT_DX, yb); bz0, bz1 = kb - BUTT_ENV, ktop + BUTT_ENV
    NEAR = sbox(X - 0.5, -9, X + 19.5, 9)
    sup_m = P.feat_mask(R, SUP_FEATS) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5)
    S = _air_rows(R, sup_m, d, zs)
    if extra:
        for k in S:
            S[k] = np.r_[S[k], np.array([e[k] for e in extra], float)]
        S["z"] = np.round(S["z"], 4)
    if drop_support:
        S = {k: v[:0] for k, v in S.items()}
    M = _air_rows(R, m_male & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5), d, zs)
    mb = np.round(M["z"] - M["h"], 4)
    cutg = unary_union([sbox(a, -50, b, 50) for a, b in cut]) if cut else None
    hit_w = _bbox_hit(S, W.bounds); hit_b = _bbox_hit(S, BF.bounds) & (S["z"] > bz0) & (S["z"] - S["h"] < bz1)
    hit_n = _bbox_hit(S, NEAR.bounds) & (S["z"] > kb - 0.15)
    mwin = _bbox_hit(M, (X - 0.6, -yb - 0.5, X + xlen + 0.5, yb + 0.5))
    # contact partner = MALE KEY deposits: fore roads whose centreline enters X > X_CUT (key, enforcer).  The fuselage butt-face
    # wall beads (centreline X_CUT - w/2) graze the plane by <= 0.002 and touch the fuselage-cavity support at kb - 7.2: not key
    # contact.  Overlap (same-space) still uses every fore deposit.
    mkey = mwin & (np.maximum(M["x0"], M["x1"]) > X + 1e-6)
    cache = {}

    def cap(i):
        if i not in cache:
            g = _caps(S, i)
            cache[i] = g.difference(cutg) if cutg is not None else g
        return cache[i]

    hw, area, foot, overlap, butt, above = 0.0, 0.0, 0.0, 0.0, 0.0, 0
    xs, butt_roads, ex = [], 0, []
    mcache = {}

    def male_union(sel):
        key = tuple(np.flatnonzero(sel))
        if key not in mcache:
            mcache[key] = sh.union_all([_caps(M, j) for j in key]) if key else sh.Polygon()
        return mcache[key]

    for i in np.flatnonzero(hit_n):                                   # above the bottom flat
        if not cap(i).intersection(NEAR).is_empty:
            above += 1
    for i in np.flatnonzero(hit_b):                                   # butt-face clearance region
        a = cap(i).intersection(BF).area
        if a > 0:
            butt += a; butt_roads += 1
            ex.append(dict(kind="butt", x=[round(float(S["x0"][i] - X), 3), round(float(S["x1"][i] - X), 3)],
                           y=round(float(S["y0"][i]), 3), z_kb=round(float(S["z"][i] - kb), 4), area=round(a, 5)))
    for zt in np.unique(S["z"][hit_w | hit_b]):                       # same-space overlap with male deposits
        sel = (hit_w | hit_b) & (S["z"] == zt)
        hs = float(np.max(S["h"][sel]))
        mo = mwin & (np.minimum(M["z"], zt) - np.maximum(mb, zt - hs) > 1e-4)
        if not mo.any():
            continue
        MU = male_union(mo)
        for i in np.flatnonzero(sel):
            a = cap(i).intersection(MU).area
            if a > 1e-9:
                overlap += a
                ex.append(dict(kind="overlap", z_kb=round(float(zt - kb), 4), area=round(a, 6)))
    for zt in np.unique(S["z"][hit_w]):                               # contact (clipped to the key window)
        sel = hit_w & (S["z"] == zt)
        mm = mkey & (mb >= zt - 1e-4) & (mb <= zt + win + 1e-4)
        if not mm.any():
            continue
        MU = male_union(mm)
        U, IU = [], []
        for i in np.flatnonzero(sel):
            c = cap(i).intersection(W)
            if c.is_empty:
                continue
            U.append(c)
            I = c.intersection(MU)
            if I.is_empty or I.area <= 0:
                continue
            b = I.bounds
            hw = max(hw, abs(b[1]), abs(b[3])); IU.append(I)
            for g in getattr(I, "geoms", [I]):
                if g.area > 0:
                    xs.append((g.bounds[0] - X, g.bounds[2] - X))
        if IU:
            area += sh.union_all(IU).area                             # contact area = union per support course (no double count)
        if U:
            fb = sh.union_all(U).bounds; foot = max(foot, abs(fb[1]), abs(fb[3]))
    edges = list(np.arange(0.0, xlen, BIN)) + [xlen]
    bins = [any(a < e1 and b > e0 for a, b in xs) for e0, e1 in zip(edges[:-1], edges[1:])]
    cov, gap = 0.0, 0.0                                              # largest uncovered X stretch over 0..xlen (sliding bins)
    for a, b in sorted(xs):
        if a > cov:
            gap = max(gap, a - cov)
        cov = max(cov, b)
    gap = max(gap, xlen - cov)
    return dict(support_contact_hw=round(float(hw), 4), support_contact_area=round(float(area), 4),
                support_footprint_info=round(float(foot), 4), support_overlap_male=round(float(overlap), 5),
                support_butt_area=round(float(butt), 5), support_on_butt=int(butt_roads), support_above_bottom=int(above),
                support_bins=[int(b) for b in bins], support_bins_min=int(min(bins)) if bins else 0,
                support_maxgap=round(float(gap), 4), support_examples=ex[:8])


def support_contact_hw(R, m_male, d, zs, win=0.25, drop_support=False, xlen=KEY_XLEN, **kw):
    """Back-compatible tuple (contact half-width, contact area, top-support footprint [info]) of the FF6 measurement."""
    s = support_contact(R, m_male, d, zs, win=win, drop_support=drop_support, xlen=xlen, **kw)
    return s["support_contact_hw"], s["support_contact_area"], s["support_footprint_info"]


def anchor_control_lines(prefix):
    """FF10 C07 lineal anchor controls (synthetic deposits through the production run checker)."""
    res = {}
    for nm, must_fail, v in P.anchor_controls():
        msg = f"worst run {v['worst_run']} floating {v['n_floating']} long {v['n_long']}"
        if must_fail:
            res[nm] = control(f"{prefix} {nm}", not v["ok"], msg)
        else:
            res[nm] = line("INFO", f"{prefix} {nm}", v["ok"], msg)
    return res


# ============================================================ PJ-S
def key_measure(R, fore=None, aft=None, d_f=None, d_a=None):
    """Aircraft-frame deposits: male (fore obj) sections per 0.5 slab, clearance stations, engagement, pocket depth, support."""
    zs = zshift(R)
    out = {}
    X = G.X_CUT
    if fore:
        m = model_mask(R, fore)
        cs = courses(R, m)
        slabs = {(k, j): [] for k in range(36) for j in range(5)}
        male_w = {}
        for zc in cs:
            mm = m & (np.round(R["ztop"], 4) == zc)
            h = float(np.median(R["h"][mm]))
            za = zc - zs - d_f[2]                                  # aircraft z of course top
            if za < G.KEY_Z - G.KEY_H / 2 - 0.3 or za - h > G.KEY_Z + G.KEY_H / 2 + 0.3:
                continue
            out.setdefault("male_courses", []).append(round(za - h / 2, 4))     # FF10 C07 inventory (every course, found or not)
            U = P.capsule_union(R, mm)
            for k in range(36):
                for j, xs in enumerate(np.linspace(X + k * 0.5 + 0.02, X + k * 0.5 + 0.48, 5)):
                    bx = xs + d_f[0]
                    for a, b in chord(U, (bx, d_f[1] - 12), (bx, d_f[1] + 12), None):
                        a, b = max(a - 12, -7.6), min(b - 12, 7.6)
                        if b > a:
                            slabs[(k, j)].append((a, b, za - h, za))   # cutting plane x = xs; voids stay excluded
            for xs in (X + 1, X + 4, X + 8, X + 12, X + 16, X + 17.5):
                bx = xs + d_f[0]
                segs = [(a - 12, b - 12) for a, b in chord(U, (bx, d_f[1] - 12), (bx, d_f[1] + 12), None)
                        if b - 12 > -8.5 and a - 12 < 8.5]
                if segs:                                    # male flank faces = outermost deposit edges (interior voids ignored)
                    male_w[(round(xs - X, 2), round(za - h / 2, 4))] = (min(a for a, b in segs), max(b for a, b in segs))
            if abs(za - h / 2 - G.KEY_Z) < 0.2:
                bx0 = d_f[0] + X
                def tip(yy):
                    segs = chord(U, (bx0 - 1, d_f[1] + yy), (bx0 + 25, d_f[1] + yy), None)
                    return max((b for a, b in segs if a < 25), default=1.0) - 1.0     # farthest deposit along the key axis
                out["male_len"] = round(tip(0.0), 4)
                ful = []
                for yy in (-6.3, 6.3):                      # full-section length (vertical flats at 7.0): farthest continuous deposit
                    segs = chord(U, (bx0 - 1, d_f[1] + yy), (bx0 + 25, d_f[1] + yy), None)
                    e, run = 1.0, True
                    for a, b in segs:
                        if b <= 1.0:
                            continue
                        if a - e > 0.30:                    # a real gap (> 0.30) ends the full section
                            break
                        e = max(e, b)
                    ful.append(e - 1.0)
                out["engagement"] = round(min(ful), 4)
        pp = {kj: sect_props(v) for kj, v in slabs.items()}
        props = {k: min((pp[(k, j)] for j in range(5)), key=lambda t: min(t[0], t[1])) for k in range(36)}   # weakest plane per slab
        out["slabs"] = {k: [round(a, 2) for a in v] for k, v in props.items()}
        out["min_Sx"] = round(min(v[0] for v in props.values()), 2)
        out["min_Sy"] = round(min(v[1] for v in props.values()), 2)
        out["male_w"] = male_w
        # FF6: support near the key measured on exact capsules (no midpoint filters)
        out.update(support_contact(R, m, d_f, zs))
        out["_ctx"] = (m, d_f, zs)
    if aft:
        m = model_mask(R, aft)
        cs = courses(R, m)
        rec = {}
        for zc in cs:
            mm = m & (np.round(R["ztop"], 4) == zc)
            h = float(np.median(R["h"][mm]))
            za = zc - zs - d_a[2]
            if za < G.KEY_Z - G.KEY_H / 2 - 1.0 or za - h > G.KEY_Z + G.KEY_H / 2 + 1.0:
                continue
            out.setdefault("rec_courses", []).append(round(za - h / 2, 4))      # FF10 C07 inventory (every course, void or not)
            U = P.capsule_union(R, mm)
            for xs in (X + 1, X + 4, X + 8, X + 12, X + 16, X + 17.5):
                bx = xs + d_a[0]
                v = void_at(chord(U, (bx, d_a[1] - 12), (bx, d_a[1] + 12), None), 12.0, 24.0)
                if v:
                    rec[(round(xs - X, 2), round(za - h / 2, 4))] = (v[0] - 12, v[1] - 12)
            if abs(za - h / 2 - G.KEY_Z) < 0.2:
                bx0 = d_a[0] + X
                segs = chord(U, (bx0 - 1, d_a[1]), (bx0 + 25, d_a[1]), None)
                v = void_at(segs, 1.0 + 5.0, 26.0)
                out["pocket_depth"] = round(v[1] - 1.0, 4) if v else 0.0
        out["rec"] = rec
    return out


CE2_INFO_WIN = None                                   # C31 (D-C31-F8-3): the one-layer window reported as INFO
CE2_LABEL = "support one layer closer, top Z 0.00"
CE2_WIN = 0.45                                        # C-E2 window = 0.25 + one layer (C30 0.20 grid; C31 sets 0.49, D-C31-F8-3)
SUP_LIMIT = 0.55                                      # FINAL-E FE1: the receiver relief y +-0.55


def sup_ok(k):
    return (k["support_above_bottom"] == 0 and k["support_butt_area"] == 0 and k["support_overlap_male"] == 0
            and k["support_contact_area"] > 0 and k["support_contact_hw"] <= SUP_LIMIT
            and k["support_bins_min"] >= 1 and k["support_maxgap"] < BIN)


def sup_msg(k):
    return (f"contact half-width {k['support_contact_hw']} area {k['support_contact_area']} overlap {k['support_overlap_male']} mm2 "
            f"butt {k['support_butt_area']} mm2 ({k['support_on_butt']} roads) above-bottom {k['support_above_bottom']} "
            f"2.0-bins {sum(k['support_bins'])}/{len(k['support_bins'])} max X gap {k['support_maxgap']} "
            f"(info: top-layer footprint {k['support_footprint_info']})")


def gate_sup(prefix, k):
    return gate(f"{prefix} FF6 support contact (exact capsules): half-width <= {SUP_LIMIT} over all clipped contact, 0 mm2 "
                f"support-to-male overlap, 0 mm2 in the butt-face clearance region, none above the bottom flat, >= 1 contacting "
                f"road in every {BIN} mm bin over {KEY_XLEN}", sup_ok(k), sup_msg(k))


def ff6_controls(prefix, R, k):
    """FF6 negative controls on the same bytes (each must FAIL): C-E2 window 0.45, C-E3 support deleted, road A, road B, a 3 mm
    support bin deleted (aligned and unaligned to the 2.0 bins)."""
    m_, d_, z_ = k["_ctx"]
    X = G.X_CUT
    kb = G.KEY_Z - G.KEY_H / 2
    S = _air_rows(R, P.feat_mask(R, SUP_FEATS), d_, z_)
    zs_all = sorted(np.unique(S["z"][_bbox_hit(S, (X, -KEY_YWIN, X + KEY_XLEN, KEY_YWIN))]))   # support courses in the key window
    ztop = max(e for e in zs_all if e < kb)
    plain = [z for z in zs_all if z < kb - 0.6 and z >= kb - BUTT_ENV]     # the low (non-interface) support course(s) under the key
    zlow = max(plain) if plain else ztop - 0.6
    res = {}
    if CE2_INFO_WIN:
        c = dict(k, **support_contact(R, m_, d_, z_, win=CE2_INFO_WIN))
        line("INFO", f"{prefix} C-E2 one-layer window {CE2_INFO_WIN} (support one C31 layer closer, top Z 0.00; premise check)", sup_ok(c),
             sup_msg(c))
    c = dict(k, **support_contact(R, m_, d_, z_, win=CE2_WIN))
    res["C-E2"] = control(f"{prefix} C-E2 G5-sup contact window {CE2_WIN} ({CE2_LABEL})", not sup_ok(c), sup_msg(c))
    c = dict(k, **support_contact(R, m_, d_, z_, drop_support=True))
    res["C-E3"] = control(f"{prefix} C-E3 G5-sup key-window support roads deleted", not sup_ok(c), sup_msg(c))
    rA = dict(x0=X + 13, y0=0.64, x1=X + 27, y1=0.64, z=ztop + 0.20, h=0.20, w=0.42)
    c = dict(k, **support_contact(R, m_, d_, z_, extra=[rA]))
    res["road A"] = control(f"{prefix} FF6 road A 0.42 X_CUT+13..+27 y+0.64 top +0.20 (z-kb {ztop + 0.20 - kb:.4f})", not sup_ok(c),
                            sup_msg(c))
    rB = dict(x0=X - 0.90, y0=0.0, x1=X - 0.12, y1=0.0, z=zlow, h=0.20, w=0.42)
    c = dict(k, **support_contact(R, m_, d_, z_, extra=[rB]))
    res["road B"] = control(f"{prefix} FF6 road B 0.42 y0 X_CUT-0.90..-0.12 low course (z-kb {zlow - kb:.4f})", not sup_ok(c),
                            sup_msg(c))
    for a in (8.0, 8.5):
        c = dict(k, **support_contact(R, m_, d_, z_, cut=[(X + a, X + a + 3.0)]))
        res[f"bin{a}"] = control(f"{prefix} FF6 3 mm support bin deleted X_CUT+{a}..+{a + 3.0}", not sup_ok(c), sup_msg(c))
    return res


KEY_STATIONS = (1.0, 4.0, 8.0, 12.0, 16.0, 17.5)
KEY_INV = (6, 81)                                     # FF10 C07: 6 stations x 81 working courses = 972 sides (ruled inventory)


def clearance_verdict(k, lo=0.08, hi=0.15):
    """FF10 C07 G5 clearance on the FULL station/course inventory: every one of the 6 stations x every male working course (from the
    male course list, not from what was found) must yield both sides; the receiver must have a void on every one of its courses
    spanning the working band at every station (no intermediate filled strip); 6 x 81 = 972 sides; then 0.08-0.15/side."""
    cl = clearance(k["male_w"], k["rec"])
    got = {(st, z): (a, b) for st, z, a, b in cl}
    band = G.KEY_H / 2 - 0.5
    mc = sorted({z for z in k.get("male_courses", []) if abs(z - G.KEY_Z) <= band})
    missing = [(st, z) for st in KEY_STATIONS for z in mc if (st, round(z, 3)) not in got]
    rc = sorted(set(k.get("rec_courses", [])))
    rgap = []
    for st in KEY_STATIONS:
        have = {z for (s_, z) in k["rec"] if s_ == st}
        if not mc:
            break
        span = [z for z in rc if mc[0] - 0.35 <= z <= mc[-1] + 0.35]   # receiver courses bracketing the working band
        rgap += [(st, z) for z in span if z not in have]
    vals = [c for r in cl for c in r[2:]]
    n_exp = KEY_INV[0] * KEY_INV[1] * 2
    ok = (len(mc) == KEY_INV[1] and not missing and not rgap and len(vals) == n_exp and len(got) == len(cl)
          and min(vals, default=0) >= lo and max(vals, default=9) <= hi)
    return dict(ok=ok, n=len(vals), n_exp=n_exp, courses=len(mc), missing=len(missing), rec_gaps=len(rgap),
                min=round(min(vals), 4) if vals else None, max=round(max(vals), 4) if vals else None,
                missing_ex=missing[:4], rec_gap_ex=rgap[:4], cl=cl)


def clearance_msg(v):
    return (f"n={v['n']} of {v['n_exp']} sides ({v['courses']} courses x 6 stations), missing pairs {v['missing']}, receiver filled "
            f"courses {v['rec_gaps']}, min {v['min']} max {v['max']}")


def clearance_controls(prefix, k, k0=None):
    """FF10 C07 controls (each must FAIL): a single-pair input (x+1, z 27.21: two 0.1000 numbers), a deleted station (X+8), an
    intermediate filled receiver strip (3 courses at X+8), and (k0) the 0.00/side receiver."""
    res = {}
    single = dict(male_w={(1.0, 27.21): (-7.0, 7.0)}, rec={(1.0, 27.11): (-7.1, 7.1), (1.0, 27.31): (-7.1, 7.1)},
                  male_courses=[27.21], rec_courses=[27.11, 27.31])
    v = clearance_verdict(single)
    res["single"] = control(f"{prefix} C07 clearance single-pair input (x+1, z 27.21)", not v["ok"], clearance_msg(v))
    v = clearance_verdict(dict(k, male_w={a: b for a, b in k["male_w"].items() if a[0] != 8.0}))
    res["station"] = control(f"{prefix} C07 clearance station X+8 deleted", not v["ok"], clearance_msg(v))
    rz = sorted(z for (s_, z) in k["rec"] if s_ == 8.0)
    mid = rz[len(rz) // 2 - 1: len(rz) // 2 + 2]
    v = clearance_verdict(dict(k, rec={a: b for a, b in k["rec"].items() if not (a[0] == 8.0 and a[1] in mid)}))
    res["strip"] = control(f"{prefix} C07 clearance intermediate filled strip (X+8, 3 receiver courses {mid[0]}-{mid[-1]})",
                           not v["ok"], clearance_msg(v))
    if k0 is not None:
        v = clearance_verdict(k0)
        res["gap0"] = control(f"{prefix} G5 0.00/side receiver", not v["ok"], clearance_msg(v))
    return res


def clearance(male_w, rec):
    """Normal clearance per side on every working course/station (flank faces: horizontal / sqrt 2)."""
    # D-C31b-KEY1W: the vertical flats run z -2.0 .. +7.6 about KEY_Z on the asymmetric key (symmetric -2.0 .. +2.0 for C30 / C31)
    vlo, vhi = G.hex_vflat()
    res = []
    by_st = {}
    for (st, z), v in rec.items():
        by_st.setdefault(st, []).append((z, v))
    for (st, z), (ml, mh) in male_w.items():
        if abs(z - G.KEY_Z) > G.KEY_H / 2 - 0.5 or st not in by_st:
            continue                                        # within 0.5 of the vertex flats (reliefs / datum-free)
        rz = sorted(by_st[st])
        zz = np.array([a for a, _ in rz]); lo = np.array([b[0] for _, b in rz]); hi = np.array([b[1] for _, b in rz])
        if z < zz.min() or z > zz.max():
            continue
        rl, rh = np.interp(z, zz, lo), np.interp(z, zz, hi)
        f = 1.0 if vlo - 1e-9 <= z - G.KEY_Z <= vhi + 1e-9 else 1 / math.sqrt(2)
        res.append((st, round(z, 3), round((ml - rl) * f, 4), round((rh - mh) * f, 4)))
    return res


def pjs():
    info = json.loads((D / "PJ-S/pjs_info.json").read_text())
    R = P.load(D / "PJ-S/C30_PJ-S_seam.gcode.3mf")
    k = key_measure(R, "PJS_fore", "PJS_aft", info["fore_bed_offset"], info["aft_bed_offset"])
    cv = clearance_verdict(k)
    RES["PJ-S"] = dict(key={a: b for a, b in k.items() if a not in ("male_w", "rec", "_ctx")}, clearance=cv.pop("cl"),
                       clearance_inventory=cv)
    gate("G5 key clearance 0.08-0.15/side, full 6 x 81 station/course inventory (972 sides)", cv["ok"], clearance_msg(cv))
    spare = k["pocket_depth"] - k["male_len"]
    gate("G5 engagement >= 18.0, pocket spare >= 0.60", k["engagement"] >= 18.0 and spare >= 0.60,
         f"engagement {k['engagement']:.3f} male {k['male_len']:.3f} pocket {k['pocket_depth']:.3f} spare {spare:.3f}")
    gate_sup("G5-sup", k)
    # unbacked runs: male region (fore) + receiver region (aft)
    zs = zshift(R)
    out = {}
    for nm, d, cond in (("PJS_fore", info["fore_bed_offset"], lambda ax, ay, az: (ax > G.X_CUT - 2.5) & (np.abs(ay) < 10.5) &
                         (np.abs(az - G.KEY_Z) < G.KEY_H / 2 + 2.6)),          # key window = male + 2.0 root + boss (same y/z window as aft)
                        ("PJS_aft", info["aft_bed_offset"], lambda ax, ay, az: (np.abs(ay) < 10.5) &
                         (np.abs(az - G.KEY_Z) < G.KEY_H / 2 + 2.6))):
        m = model_mask(R, nm)
        ax = (R["x0"] + R["x1"]) / 2 - d[0]; ay = (R["y0"] + R["y1"]) / 2 - d[1]; az = R["ztop"] - zs - d[2]
        # chains are traced on the whole coupon (so a wall loop is not cut open at the region edge, which made false
        # "floating" starts at x = X_CUT-0.5); a run belongs to the region if ANY of its samples lies in the region (FF10 C07)
        allr = P.unbacked_runs(R, m & ~P.feat_mask(R, ("Sparse infill",)))   # sparse infill: crossing pattern by design
        runs = [r for r in allr if P.run_in(r, cond, d, zs)]          # FF10 C07: any sample of the run in the region
        out[nm] = P.run_verdict(runs)
        whole = P.run_verdict(P.unbacked_runs(R, m))
        out[nm + "_whole_coupon_info"] = {a: whole[a] for a in ("worst_run", "n_long", "n_floating", "worst_floating")}
    RES["PJ-S"]["unbacked"] = out
    ok = all(out[n]["ok"] for n in ("PJS_fore", "PJS_aft"))
    gate("G5 key unbacked run <= 4.0, both anchors >= 0.03 (width-true bite)", ok,
         "; ".join(f"{n} worst {out[n]['worst_run']} floating {out[n]['n_floating']} long {out[n]['n_long']}" for n in ("PJS_fore", "PJS_aft")))
    gate("G12-key deposited Sx, Sy >= 210 every 0.5 slab 0-18.0", k["min_Sx"] >= 210 and k["min_Sy"] >= 210,
         f"min Sx {k['min_Sx']} min Sy {k['min_Sy']}")
    # ---- controls
    anchor_control_lines("PJ-S")
    R2 = P.load(CHAL / "pc-hex/sliced.3mf")
    v = P.run_verdict(P.unbacked_runs(R2, ~P.feat_mask(R2, P.SKIP_TEST)))
    control("G5 E2 no-support hex (pc-hex)", not v["ok"], f"worst run {v['worst_run']} floating {v['n_floating']}")
    ci = json.loads((D / "PJ-S-ctl/pjs_ctl_info.json").read_text())
    RC = P.load(D / "PJ-S-ctl/C30_PJ-S_controls.gcode.3mf")
    a0 = key_measure(RC, "PJS_fore" if False else None, "ctl_aft_gap0", None, ci["ctl_aft_gap0"]["bed_offset"])
    RES["PJ-S"]["clearance_controls"] = clearance_controls("PJ-S", k, dict(k, rec=a0["rec"], rec_courses=a0["rec_courses"]))
    a19 = key_measure(RC, None, "ctl_aft_d19", None, ci["ctl_aft_d19"]["bed_offset"])
    sp = a19["pocket_depth"] - k["male_len"]
    control("G5 19.0 pocket (0.2 spare)", not (sp >= 0.60), f"pocket {a19['pocket_depth']:.3f} spare {sp:.3f}")
    kw = key_measure(RC, "ctl_fore_wide", None, ci["ctl_fore_wide"]["bed_offset"], None)
    control("C-E1 G5-sup support on the flanks (PJ-S-ctl ctl_fore_wide, blocker hole +-3.0)", not sup_ok(kw), sup_msg(kw))
    RES["PJ-S"]["ff6_controls"] = ff6_controls("PJ-S", R, k)
    for nm, lab in (("ctl_fore_b3", "G12-key 14x16 ruled key"), ("ctl_fore_neck", "G12-key 1.0 neck at X+15")):
        kk = key_measure(RC, nm, None, ci[nm]["bed_offset"], None)
        mid = kk["slabs"][18]
        control(lab, not (kk["min_Sx"] >= 210 and kk["min_Sy"] >= 210),
                f"min Sx {kk['min_Sx']} min Sy {kk['min_Sy']} (midspan slab Sx {mid[0]} Sy {mid[1]})")


# ============================================================ PJ-G
MERGE_LOG = []


def _w(v):
    v = float(v)
    return min(max(v if np.isfinite(v) else 0.0, 0.0), 1.2)


def paths_of(R, mm):
    """G-code paths of one course = one continuous extrusion: index-consecutive segments of the same object, tool and feature with
    endpoint gap <= 0.01 (FF10 C08: object + tool identity).  Each path keeps its end-cap widths (first / last segment, never above
    the path median, so a noisy short seam segment cannot widen its own cap)."""
    idx = np.flatnonzero(mm & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-6))
    out, cur = [], []
    for i in idx:
        if cur and i == cur[-1] + 1 and R["feat"][i] == R["feat"][cur[-1]] and R["obj"][i] == R["obj"][cur[-1]] and \
                R["tool"][i] == R["tool"][cur[-1]] and \
                math.hypot(R["x0"][i] - R["x1"][cur[-1]], R["y0"][i] - R["y1"][cur[-1]]) <= 0.01:
            cur.append(i)
        else:
            if cur:
                out.append(cur)
            cur = [i]
    if cur:
        out.append(cur)
    paths = []
    for ch in out:
        pts = [(R["x0"][ch[0]], R["y0"][ch[0]])] + [(R["x1"][i], R["y1"][i]) for i in ch]
        wm = float(np.median(np.clip(np.nan_to_num(R["w"][ch], nan=0.0), 0, 1.2)))
        paths.append(dict(pts=np.array(pts, float), feat=R["feats"][R["feat"][ch[0]]], obj=int(R["obj"][ch[0]]),
                          tool=int(R["tool"][ch[0]]), w0=min(_w(R["w"][ch[0]]), wm), w1=min(_w(R["w"][ch[-1]]), wm), line0=int(ch[0])))
    return paths


SEAM_ZONE = 0.25      # arclength from either path end inside which a crossing is a seam-end crossing (0.10 overlap + bead radius)
COUNT_LOG = []        # per-ray before / after counts (FF10 C08)
COLLAPSE = {"seam-end": 0, "same-wall (conservative)": 0}


def count_roads_old(paths, seg, U=None):
    """Pre-FF10 counter (kept only to log the before count): course-union closure credit, all <= 0.10 same-loop crossings collapsed."""
    n = 0
    for p in paths:
        pts = p["pts"]
        wall = "wall" in p["feat"].lower()
        gap = float(np.hypot(*(pts[0] - pts[-1])))
        xs = []
        if len(pts) > 1:
            x = seg.intersection(LineString(pts))
            for g in getattr(x, "geoms", [x]):
                if not g.is_empty:
                    xs.append(seg.project(g.centroid if g.geom_type != "Point" else g))
        if wall and 0.01 < gap <= 0.10:
            sx = seg.intersection(LineString([pts[-1], pts[0]]))
            if not sx.is_empty:
                pt = sx if sx.geom_type == "Point" else sx.centroid
                if U is not None and U.buffer(1e-6).covers(pt):
                    xs.append(seg.project(pt))
        xs.sort()
        if wall and gap <= 0.10:
            ded = []
            for t in xs:
                if not ded or t - ded[-1] > 0.10:
                    ded.append(t)
            xs = ded
        n += len(xs)
    return n


def count_roads(paths, seg, U=None, tag=""):
    """FB5 road counter (FF10 C08).  Every crossing of the probe by a continuous extrusion (path) counts once, except:
    (1) seam closure: a WALL path whose two ends are 0.01-0.10 apart is credited across its seam chord ONLY when that path's own two
        end-caps cover the chord (gap <= w0/2 + w1/2) - other material (the course union U) is never used;
    (2) seam-end duplicates of the SAME path (both crossings within SEAM_ZONE arclength of opposite path ends, or one of them the
        credited closure) <= 0.10 apart along the probe count once;
    (3) conservative: other crossings of the same WALL path <= 0.10 apart along the probe also count once (can only lower a count).
    U is accepted for call compatibility and only used for the logged 'before' count."""
    n = 0
    merges = []
    for p in paths:
        pts = p["pts"]
        wall = "wall" in p["feat"].lower()
        gap = float(np.hypot(*(pts[0] - pts[-1])))
        ln = LineString(pts) if len(pts) > 1 else None
        L = ln.length if ln is not None else 0.0
        xs = []                                   # (probe position, kind) kind: 's' start zone, 'e' end zone, 'm' middle, 'c' closure
        if ln is not None:
            x = seg.intersection(ln)
            for g in getattr(x, "geoms", [x]):
                if g.is_empty:
                    continue
                q = g.centroid if g.geom_type != "Point" else g
                a = ln.project(q)
                k = "s" if a <= SEAM_ZONE else ("e" if a >= L - SEAM_ZONE else "m")
                xs.append((seg.project(q), k))
        if wall and 0.01 < gap <= 0.10:
            sx = seg.intersection(LineString([pts[-1], pts[0]]))
            if not sx.is_empty:
                pt = sx if sx.geom_type == "Point" else sx.centroid
                r0, r1 = p.get("w0", 0.0) / 2, p.get("w1", 0.0) / 2
                cov = gap <= r0 + r1 + 1e-9 and (pt.distance(Point(pts[0])) <= r0 + 1e-9 or pt.distance(Point(pts[-1])) <= r1 + 1e-9)
                if cov:
                    xs.append((seg.project(pt), "c"))
                    merges.append(dict(tag=tag, gap=round(gap, 4), caps=[round(2 * r0, 4), round(2 * r1, 4)],
                                       at=[round(pt.x, 3), round(pt.y, 3)]))
                else:
                    merges.append(dict(tag=tag, gap=round(gap, 4), caps=[round(2 * r0, 4), round(2 * r1, 4)], refused="end-caps do not cover"))
        xs.sort()
        ded = []
        for t, k in xs:
            if wall and ded and t - ded[-1][0] <= 0.10:      # open infill / non-wall paths never merge
                k0 = ded[-1][1]
                COLLAPSE["seam-end" if ({k0, k} == {"s", "e"} or "c" in (k0, k)) else "same-wall (conservative)"] += 1
                ded[-1] = (ded[-1][0], k0 if k0 != "m" else k)
                continue
            ded.append((t, k))
        n += len(ded)
    if merges:
        MERGE_LOG.extend(merges)
    if tag is not None:
        COUNT_LOG.append((tag, count_roads_old(paths, seg, U), n))
    return n, merges


def road_cross(seg, R, mm, U=None, tag=""):
    return count_roads(paths_of(R, mm), seg, U, tag)


def leg_eye(R, nm, inf):
    m = model_mask(R, nm)
    dx, dy = inf["bed_offset"][0], inf["bed_offset"][1]
    er = inf["eye_od"] / 2
    res = []
    for zc in courses(R, m):
        if zc > 2 * G.LUG_HALF + 1e-3:
            break
        mm = m & (np.round(R["ztop"], 4) == zc)
        h = float(np.median(R["h"][mm]))
        U = P.capsule_union(R, mm) & Point(dx, dy).buffer(er + 0.6, quad_segs=32)
        holes = [Polygon(r) for g in getattr(U, "geoms", [U]) for r in g.interiors]
        hole = [p for p in holes if p.contains(Point(dx, dy))]
        if not hole:
            res.append(dict(z=float(zc), h=h, bore=0.0, wall=0.0, roads=0, net_len=0.0)); continue
        hole = hole[0]
        c = polylabel(hole, 0.0005)
        bore = 2 * hole.exterior.distance(c)
        cl = MultiLineString([((a, b), (cc, d)) for a, b, cc, d in zip(R["x0"][mm], R["y0"][mm], R["x1"][mm], R["y1"][mm])])
        walls, roads, merged = [], [], []
        paths = paths_of(R, mm)
        for t in np.linspace(0, math.pi, 361):          # outward semicircle (away from the neck), E1 method
            p1 = (c.x + (er + 0.4) * math.cos(t), c.y + (er + 0.4) * math.sin(t))
            segs = chord(U, (c.x, c.y), p1, None)
            first = [s for s in segs if s[0] > 1e-6]
            if not first:
                walls.append(0.0); roads.append(0); continue
            a, b = first[0]
            walls.append(b - a)
            seg = LineString([(c.x + a * math.cos(t), c.y + a * math.sin(t)), (c.x + b * math.cos(t), c.y + b * math.sin(t))])
            nr, mg = count_roads(paths, seg, U, f"{nm} z{zc} t{math.degrees(t):.1f}")
            roads.append(nr); merged.append(bool(mg))
        # deposited net section: min over cut directions through the centre of (ligament length within r <= er) x h
        nets = []
        for t in np.radians(np.arange(0, 180, 2)):
            segs = chord(U, (c.x - er * math.cos(t), c.y - er * math.sin(t)), (c.x + er * math.cos(t), c.y + er * math.sin(t)), None)
            nets.append(sum(b - a for a, b in segs))
        res.append(dict(z=float(zc), h=h, bore=round(bore, 4), wall=round(min(walls), 4), roads=int(min(roads)),
                        merge_dependent=any(m_ and r_ == 2 for m_, r_ in zip(merged, roads)),
                        net_len=round(min(nets), 4), off=[round(c.x - dx, 4), round(c.y - dy, 4)]))
    return res


def count_summary(prefix="FB5"):
    """FF10 C08 before (pre-FF10 union-credit counter) / after (end-cap-only) road counts over every logged ray."""
    rays = [r for r in COUNT_LOG if r[0] and not str(r[0]).startswith("C-b")]
    up = [r for r in rays if r[2] > r[1]]; dn = [r for r in rays if r[2] < r[1]]
    real = [m_ for m_ in MERGE_LOG if m_.get("tag") and not str(m_["tag"]).startswith("C-b")]       # controls excluded
    credited = sum(1 for m_ in real if "at" in m_); refused = sum(1 for m_ in real if m_.get("refused"))
    sm = dict(rays=len(rays), same=len(rays) - len(up) - len(dn), lower_after=len(dn), higher_after=len(up),
              min_before=min((r[1] for r in rays), default=None), min_after=min((r[2] for r in rays), default=None),
              closures_credited=credited, closures_refused=refused, collapses=dict(COLLAPSE),
              lower_ex=[list(r) for r in dn[:12]], higher_ex=[list(r) for r in up[:12]])
    line("INFO", f"{prefix} counter before/after (FF10 C08)", not up,
         f"{sm['rays']} rays: same {sm['same']}, lower after {sm['lower_after']}, higher after {sm['higher_after']}; min "
         f"{sm['min_before']} -> {sm['min_after']}; seam closures credited {credited} refused {refused}; collapses {dict(COLLAPSE)}")
    return sm


def eye_verdict(res):
    bores = [r["bore"] for r in res]; walls = [r["wall"] for r in res]; roads = [r["roads"] for r in res]
    net = sum(r["net_len"] * r.get("h", 0.12) for r in res)
    return dict(bore_min=min(bores), bore_max=max(bores), wall_min=min(walls), roads_min=min(roads), net=round(net, 4),
                ok_bore=1.95 <= min(bores) and max(bores) <= 2.15, ok_wall=min(walls) >= 0.90 and min(roads) >= 2,
                ok_net=net >= 2.0)


def truck_meas(R, nm, inf):
    m = model_mask(R, nm)
    dx, dy = inf["bed_offset"][0], inf["bed_offset"][1]
    tw = inf["table_w"]
    stack, slot = 0.0, 9.0
    bores = {}
    for zc in courses(R, m):
        mm = m & (np.round(R["ztop"], 4) == zc)
        h = float(np.median(R["h"][mm]))
        w = zc - h / 2 + tw
        U = P.capsule_union(R, mm)
        if -2.4 <= w <= 1.85:
            c = U & sbox(dx - 0.6, dy - 2.6, dx + 0.6, dy + 2.6)
            if not c.is_empty:
                stack = max(stack, c.bounds[3] - c.bounds[1])
        if -1.2 <= w <= 1.6 and inf["kind"] != "comb":
            v = void_at(chord(U, (dx, dy - 3), (dx, dy + 3), None), 3.0, 6.0)
            slot = min(slot, (v[1] - v[0]) if v else 0.0)
        if -1.1 <= w <= 1.4:
            for vy in [s * a for s in (-1, 1) for a in np.arange(0.90, 1.61, 0.1)]:
                v = void_at(chord(U, (dx - 3, dy + vy), (dx + 3, dy + vy), None), 3.0, 6.0)
                if v and v[1] - v[0] < 2.6:
                    bores.setdefault(round(vy, 2), []).append((v[0] - 3, v[1] - 3, w - h / 2, w + h / 2))
    polys = {}
    for vy, rr in bores.items():
        polys[vy] = unary_union([sbox(a, c - 1e-4, b, d + 1e-4) for a, b, c, d in rr]).buffer(0)
    insc = {}
    for vy, p in polys.items():
        p = max(getattr(p, "geoms", [p]), key=lambda g: g.area)
        c = polylabel(p, 0.0005); insc[vy] = round(2 * p.exterior.distance(c), 4)
    common = None
    for p in polys.values():
        common = p if common is None else common & p
    cb = 0.0
    if common is not None and not common.is_empty:
        cp = max(getattr(common, "geoms", [common]), key=lambda g: g.area)
        c = polylabel(cp, 0.0005); cb = round(2 * cp.exterior.distance(c), 4)
    return dict(stack=round(stack, 4), slot=round(slot, 4) if inf["kind"] != "comb" else None, cheek_common=cb,
                cheek_min=min(insc.values()) if insc else 0, cheek_max=max(insc.values()) if insc else 0)


def oleo_meas(R, nm, inf):
    """G12-gear oleo: deposited section >= 85 % of CAD (after the inboard flat for side-down legs) and >= 4 roads across."""
    m = model_mask(R, nm)
    dx, dy = inf["bed_offset"][0], inf["bed_offset"][1]
    out = []
    if inf["kind"] == "leg":
        lo, up = inf["oleo"]
        stations = [(inf["z_os"] + 0.45, lo), ((inf["z_os"] + inf["z_split"]) / 2, lo), (inf["z_split"] + 0.4, up),
                    ((inf["z_split"] + inf["z_sh"]) / 2, up)]
        for w, d in stations:
            r = d / 2
            by = dy - w
            rects, roads, mrg = [], [], []
            for zc in courses(R, m):
                mm = m & (np.round(R["ztop"], 4) == zc)
                h = float(np.median(R["h"][mm])); v = zc - h / 2 - G.LUG_HALF
                if v > r + 0.2:
                    break
                U = P.capsule_union(R, mm)
                segs = [(max(a - 4, -r - 0.05), min(b - 4, r + 0.05)) for a, b in chord(U, (dx - 4, by), (dx + 4, by), None)]
                segs = [(a, b) for a, b in segs if b > a]
                for a, b in segs:
                    rects.append((a, b, zc - h, zc))
                if abs(v) < 0.07:
                    cl = MultiLineString([((x0, y0), (x1, y1)) for x0, y0, x1, y1 in
                                          zip(R["x0"][mm], R["y0"][mm], R["x1"][mm], R["y1"][mm])])
                    nr, mg = road_cross(LineString([(dx - r, by), (dx + r, by)]), R, mm, U, f"{nm} w{w:.2f} z{zc}")
                    roads.append(nr); mrg.append(len(mg))
            area = sum((b - a) * (d1 - d0) for a, b, d0, d1 in rects)
            cad = Point(0, 0).buffer(r, quad_segs=64).intersection(sbox(-5, -G.LUG_HALF, 5, 5)).area
            out.append(dict(w=round(w, 3), d=d, area=round(area, 4), cad=round(cad, 4), ratio=round(area / cad, 4),
                            roads=min(roads) if roads else 0, merges=sum(mrg)))
    else:   # nose upright: section per course
        lo, up = inf["oleo"]
        for w, d in ((-G.AXLE_H + 3.2, lo), (inf["z_sh"] * 0.2, lo), (inf["z_sh"] * 0.7, up)):
            zc_t = w + G.AXLE_H
            cs = courses(R, m); zc = cs[np.argmin(np.abs(cs - 0.06 - zc_t))]
            mm = m & (np.round(R["ztop"], 4) == zc)
            U = P.capsule_union(R, mm) & Point(dx, dy).buffer(d / 2 + 0.05, quad_segs=64)
            cad = math.pi * d * d / 4
            cl = MultiLineString([((x0, y0), (x1, y1)) for x0, y0, x1, y1 in zip(R["x0"][mm], R["y0"][mm], R["x1"][mm], R["y1"][mm])])
            out.append(dict(w=round(w, 3), d=d, area=round(U.area, 4), cad=round(cad, 4), ratio=round(U.area / cad, 4),
                            roads=road_cross(LineString([(dx - d / 2, dy), (dx + d / 2, dy)]), R, mm, P.capsule_union(R, mm), f"{nm} w{w:.2f}")[0]))
    return out


def visibility(eye_od):
    er = eye_od / 2
    eye = Point(0, 0).buffer(er, quad_segs=128).difference(sbox(-9, -9, 9, -(G.AXLE_H + G.PIVOT_ABOVE_AXLE) + 0.80))
    tyres = unary_union([Point(s * G.TANDEM, -G.PIVOT_ABOVE_AXLE).buffer(G.TYRE_R, quad_segs=128) for s in (-1, 1)])
    ex = eye.difference(tyres)
    ch = 0.0
    for w in np.linspace(-er, er, 801):
        x = LineString([(-9, w), (9, w)]).intersection(ex)
        ch = max(ch, x.length)
    bottom = (-(G.AXLE_H + G.PIVOT_ABOVE_AXLE) + 0.80) + G.AXLE_H + G.PIVOT_ABOVE_AXLE
    return dict(offset=G.PIVOT_ABOVE_AXLE, chord=round(ch, 4), area=round(ex.area, 4), bottom=round(bottom, 4))


def pjg():
    info = json.loads((D / "PJ-G/pjg_info.json").read_text())
    R = P.load(D / "PJ-G/C30_PJ-G_gear.gcode.3mf")
    out = {}
    # ---- G5-gear
    ub = {}
    for nm in info:
        ub[nm] = P.run_verdict(P.unbacked_runs(R, model_mask(R, nm)))
    out["unbacked"] = ub
    gate("G5-gear unbacked run <= 4.0, both anchors, every PJ-G part (width-true bite)", all(v["ok"] for v in ub.values()),
         "; ".join(f"{n} {v['worst_run']}/{v['n_floating']}" for n, v in ub.items()))
    anchor_control_lines("PJ-G")
    R1 = P.load(CHAL / "pc-gear/sliced.3mf")
    v = P.run_verdict(P.unbacked_runs(R1, ~P.feat_mask(R1, P.SKIP_TEST)))
    control("G5-gear E1b side-down truck (pc-gear)", not v["ok"], f"worst run {v['worst_run']} floating {v['n_floating']}")
    # ---- G6 / G12 legs
    eyes = {}
    for nm, inf in info.items():
        if inf["kind"] == "leg":
            res = leg_eye(R, nm, inf)
            eyes[nm] = dict(eye_verdict(res), courses=res)
    out["eyes"] = eyes
    choice = {}
    for fam in ("body", "wing"):
        for eye in ("e400", "e415"):
            nm = f"leg_{fam}_{eye}_slim"
            e = eyes[nm]
            ok = e["ok_bore"] and e["ok_wall"]
            gate(f"G6 lug {nm}: bore 1.95-2.15, wall >= 0.90 with 2 roads (361 rays x every course)", ok,
                 f"bore {e['bore_min']:.4f}-{e['bore_max']:.4f} wall {e['wall_min']:.4f} roads {e['roads_min']}")
            if ok and fam not in choice:
                choice[fam] = eye
    out["eye_choice"] = choice
    for nm, e in eyes.items():
        gate(f"G12-gear lug net section {nm} >= 2.0 mm2 (deposited, actual heights)", e["ok_net"], f"{e['net']:.4f} mm2")
    # ---- trucks / comb
    tm = {nm: truck_meas(R, nm, inf) for nm, inf in info.items() if inf["kind"] in ("truck", "comb")}
    out["trucks"] = tm
    for nm in ("truck_body", "truck_wing"):
        t = tm[nm]
        gate(f"G6 {nm} stack <= 3.456 / slot >= 1.40", t["stack"] <= 3.456 and t["slot"] >= 1.40,
             f"stack {t['stack']:.4f} slot {t['slot']:.4f}")
    combs = {nm: tm[nm] for nm in tm if nm.startswith("comb_")}
    pick = [nm for nm, t in combs.items() if 1.68 <= t["cheek_common"] <= 1.74 and t["cheek_min"] >= 1.68 and t["cheek_max"] <= 1.74]
    for nm, t in combs.items():
        line("INFO", f"G6 cheek comb {nm}", nm in pick, f"common {t['cheek_common']:.4f} per-slice {t['cheek_min']:.4f}-{t['cheek_max']:.4f}")
    out["cheek_pick"] = pick
    for nm in ("truck_body", "truck_wing"):
        t = tm[nm]
        gate(f"G6 {nm} cheek bore 1.68-1.74 common axis + every slice (CAD 1.78)",
             1.68 <= t["cheek_common"] <= 1.74 and t["cheek_min"] >= 1.68 and t["cheek_max"] <= 1.74,
             f"common {t['cheek_common']:.4f} per-slice {t['cheek_min']:.4f}-{t['cheek_max']:.4f}")
    for eye in ("e400", "e415"):
        vis = visibility(G.EYES[eye][0])
        gate(f"G6 visibility {eye}: concentric +-0.10, chord <= 2.60, eye bottom >= 0.80",
             vis["offset"] <= 0.10 + 1e-9 and vis["chord"] <= 2.60 and vis["bottom"] >= 0.80 - 1e-9,
             f"offset {vis['offset']} chord {vis['chord']} area {vis['area']} bottom {vis['bottom']}")
    vis = visibility(5.4)
    control("G6 visibility Ø5.40 eye", not (vis["chord"] <= 2.60), f"chord {vis['chord']}")
    # ---- oleo
    ol = {nm: oleo_meas(R, nm, inf) for nm, inf in info.items() if inf["kind"] in ("leg", "nose")}
    out["oleo"] = ol
    for nm, rows in ol.items():
        gate(f"G12-gear oleo {nm} deposited >= 85 % CAD and >= 4 roads", all(r["ratio"] >= 0.85 and r["roads"] >= 4 for r in rows),
             " ".join(f"Ø{r['d']}:{r['ratio']:.3f}/{r['roads']}" for r in rows))
    # ---- controls
    ci = json.loads((D / "PJ-G-ctl/pjg_info.json").read_text())
    RC = P.load(D / "PJ-G-ctl/C30_PJ-G_controls.gcode.3mf")
    for nm, lab in (("ctl_eye390", "G6 Ø3.90/2.15 eye"), ("ctl_oneroad", "G6 one-road eye")):
        inf = dict(ci[nm]); inf["eye_od"] = inf.get("eye_od", 3.90)
        e = eye_verdict(leg_eye(RC, nm, inf))
        control(lab, not (e["ok_bore"] and e["ok_wall"]),
                f"bore {e['bore_min']:.4f}-{e['bore_max']:.4f} wall {e['wall_min']:.4f} roads {e['roads_min']}")
        if nm == "ctl_oneroad":
            control("G12-gear one-road eye net section", not e["ok_net"], f"{e['net']:.4f} mm2 (min-direction)")
            out["ctl_oneroad"] = e
    t = truck_meas(RC, "ctl_comb_1.85", ci["ctl_comb_1.85"])
    control("G6 cheek CAD 1.85", not (1.68 <= t["cheek_common"] <= 1.74 and t["cheek_min"] >= 1.68 and t["cheek_max"] <= 1.74),
            f"common {t['cheek_common']:.4f} per-slice {t['cheek_min']:.4f}-{t['cheek_max']:.4f}")
    t = truck_meas(RC, "ctl_filled", ci["ctl_filled"])
    control("G6 filled slot", not (t["slot"] >= 1.40), f"slot {t['slot']:.4f}")
    t = truck_meas(RC, "ctl_lug2", ci["ctl_lug2"])
    control("G6 2.0 lug (stack 4.20)", not (t["stack"] <= 3.456), f"stack {t['stack']:.4f}")
    RES["PJ-G"] = out


# ============================================================ FINAL-B (FB1-FB5)
def classic_objects(project):
    import zipfile, re
    cfg = zipfile.ZipFile(project).read("Metadata/model_settings.config").decode()
    res = {}
    for blk in re.findall(r"<object id=\"\d+\">(.*?)</object>", cfg, re.S):
        nm = re.search(r'key="name" value="([^"]+)"', blk).group(1)
        wg = re.search(r'key="wall_generator" value="([^"]+)"', blk)
        res[nm] = wg.group(1) if wg else "(process default)"
    return res


def slot_meas(R, nm, inf, shift=0.0):
    """G12-slot: every course over the tongue height, w in [dz0, z_split - 0.20]: void between piston and tongue deposits."""
    m = model_mask(R, nm)
    dx, dy = inf["bed_offset"][0], inf["bed_offset"][1]
    r = inf["oleo"][0] / 2
    t0 = r + 0.50 if inf.get("leaf") != "FB1-0.70" else r + 0.70
    mid = (r + t0) / 2
    R2 = R
    if shift:
        R2 = dict(R); R2["x0"] = R["x0"].copy(); R2["x1"] = R["x1"].copy()
        um = (np.minimum(R["x0"], R["x1"]) - dx > mid) & m
        R2["x0"][um] += shift; R2["x1"][um] += shift
    ws = np.arange(inf["dz0"], inf["z_split"] - 0.20 + 1e-9, 0.10)
    rows, worst, fill = [], 9.0, 0
    for zc in courses(R2, m):
        mm = m & (np.round(R2["ztop"], 4) == zc)
        h = float(np.median(R2["h"][mm]))
        if zc - h / 2 > 0.80:                                  # tongue occupies printer z 0 .. 0.80
            break
        U = P.capsule_union(R2, mm)
        for w in ws:
            segs = chord(U, (dx - 0.05, dy - w), (dx + 4.0, dy - w), None)   # from just behind the piston axis outward
            pis = [sg for sg in segs if sg[0] <= 0.10]
            if not pis:
                g = 0.0
            else:
                pe = max(b for a, b in segs if a < r)          # piston deposit = every piece starting inside the CAD piston radius
                nxt = [sg for sg in segs if sg[0] >= r and sg[0] > pe + 1e-6]
                g = (nxt[0][0] - pe) if nxt else 9.0               # piston deposit edge -> tongue deposit edge
            
            worst = min(worst, g)
        # gap fill / bridge lines in the slot
        fm = mm & P.feat_mask(R2, ("Gap infill", "Bridge"))
        ux = (R2["x0"] + R2["x1"]) / 2 - dx; wy = dy - (R2["y0"] + R2["y1"]) / 2
        fill += int((fm & (ux > r + 0.02) & (ux < t0 - 0.02) & (wy >= inf["dz0"]) & (wy <= inf["z_split"])).sum())
        rows.append(dict(z=float(zc), worst=round(worst, 4)))
    return dict(gap_min=round(worst, 4), fill=fill, courses=len(rows))


FB5_LAB = {k: "NEGATIVE CONTROL OK (gate FAILS on the count) " for k in ("C-b1", "C-b5", "C-b6")}
FB5_LAB.update({k: "NEGATIVE CONTROL OK (expected count; a wrong merge/split changes it) " for k in ("C-b2", "C-b3", "C-b4")})


def fb5_controls(R, nm, inf):
    """Synthetic road-counter controls (FINAL-B FB5)."""
    from shapely.geometry import box as sbox
    # C-b1: inject a 0.30 break at a counted wall loop's crossing on a 4-road station
    dx, dy = inf["bed_offset"][0], inf["bed_offset"][1]
    r = inf["oleo"][0] / 2
    m = model_mask(R, nm)
    target = None
    for w in ((inf["z_os"] + inf["z_split"]) / 2, inf["z_os"] + 0.45):
        by = dy - w
        for zc in courses(R, m):
            mm = m & (np.round(R["ztop"], 4) == zc)
            h = float(np.median(R["h"][mm])); v = zc - h / 2 - G.LUG_HALF
            if abs(v) < 0.07:
                seg = LineString([(dx - r, by), (dx + r, by)])
                paths = paths_of(R, mm); U = P.capsule_union(R, mm)
                n, _ = count_roads(paths, seg, U)
                if n == 4:
                    target = (seg, paths, U, w); break
        if target:
            break
    res = {}
    if target is None:
        res["C-b1"] = dict(ok=False, msg="no 4-road station found")
    else:
        seg, paths, U, w = target
        hit = None
        for i, p in enumerate(paths):
            if "wall" in p["feat"].lower() and not seg.intersection(LineString(p["pts"])).is_empty:
                hit = i; break
        p = paths[hit]; ln = LineString(p["pts"]); x = seg.intersection(ln)
        pt = x if x.geom_type == "Point" else list(getattr(x, "geoms", [x]))[0].centroid
        cut = ln.difference(pt.buffer(0.15, quad_segs=16))
        pieces = list(getattr(cut, "geoms", [cut]))
        if len(pieces) == 2 and np.hypot(*(np.array(pieces[0].coords[0]) - np.array(pieces[1].coords[-1]))) < 0.01:
            pts = np.vstack([np.array(pieces[1].coords), np.array(pieces[0].coords)[1:]])
            newp = [dict(p, pts=pts)]
        else:
            newp = [dict(p, pts=np.array(q.coords)) for q in pieces]
        mod = paths[:hit] + newp + paths[hit + 1:]
        n1, mg = count_roads(mod, seg, U, "C-b1")
        res["C-b1"] = dict(ok=n1 < 4, msg=f"{nm} station w{w:.2f}: 4 -> {n1} with a 0.30 seam break (merges {len(mg)})")
    # C-b2: open infill path whose ends are 0.09 apart on the chord -> no merge, 0 crossings there
    Ub = sbox(-3, -3, 3, 3)
    p2 = dict(pts=np.array([(0.045, 0), (1, 0), (1, 2), (-1, 2), (-1, 0), (-0.045, 0)]), feat="Sparse infill", w0=.42, w1=.42)
    n2, mg2 = count_roads([p2], LineString([(0, -0.5), (0, 0.5)]), Ub, "C-b2")
    res["C-b2"] = dict(ok=n2 == 0 and not mg2, msg=f"open infill 0.09 break: {n2} crossings, {'open - no merge' if not mg2 else 'MERGED'}")
    # C-b3: two distinct closed loops, ends 0.08 apart -> 2 roads at the pair (4 total on the chord)
    a = dict(pts=np.array([(-2, -1), (-0.04, -1), (-0.04, 1), (-2, 1), (-2, -1)]), feat="Inner wall", w0=.42, w1=.42)
    b = dict(pts=np.array([(0.04, -1), (2, -1), (2, 1), (0.04, 1), (0.04, -1)]), feat="Inner wall", w0=.42, w1=.42)
    n3, _ = count_roads([a, b], LineString([(-0.5, 0), (0.5, 0)]), Ub, "C-b3")
    res["C-b3"] = dict(ok=n3 == 2, msg=f"two loops 0.08 apart: {n3} roads")
    # C-b4: seam overlap 0.10 (end past start) -> 1 road
    c = dict(pts=np.array([(-0.05, 1), (2, 1), (2, -1), (-2, -1), (-2, 1), (0.05, 1)]), feat="Outer wall", w0=.42, w1=.42)
    n4, _ = count_roads([c], LineString([(0, 0.5), (0, 1.5)]), Ub, "C-b4")
    res["C-b4"] = dict(ok=n4 == 1, msg=f"seam overlap 0.10: {n4} road(s)")
    # C-b5 (FF10 C08): wall hairpin, ends 0.08 apart, end-caps 0.055 wide (0.025 bare chord), one real wall loop crossing, and a
    # foreign infill bead lying over the hairpin's chord (not crossing the probe).  A 2-road gate must FAIL (count 1); the
    # pre-FF10 union-credit counter read 2.
    hp = dict(pts=np.array([(0.04, 0), (1, 0), (1, 1), (-1, 1), (-1, 0), (-0.04, 0)]), feat="Inner wall", w0=.055, w1=.055)
    lp = dict(pts=np.array([(-0.5, -0.3), (0.5, -0.3), (0.5, -0.45), (-0.5, -0.45), (-0.5, -0.3)]), feat="Outer wall", w0=.42, w1=.42)
    fb = dict(pts=np.array([(0.15, -0.1), (0.15, 0.1)]), feat="Sparse infill", w0=.42, w1=.42)
    U5 = unary_union([LineString(hp["pts"]).buffer(.0275, quad_segs=16), LineString(lp["pts"]).buffer(.21, quad_segs=16),
                      LineString(fb["pts"]).buffer(.21, quad_segs=16)])
    pr = LineString([(0, -0.35), (0, 0.5)])
    n5, mg5 = count_roads([hp, lp, fb], pr, U5, "C-b5")
    o5 = count_roads_old([hp, lp, fb], pr, U5)
    o5n = count_roads_old([hp, lp], pr, unary_union([LineString(hp["pts"]).buffer(.0275), LineString(lp["pts"]).buffer(.21)]))
    res["C-b5"] = dict(ok=n5 < 2, msg=f"hairpin 0.08/caps 0.055 + foreign bead: {n5} road(s) (pre-FF10 counter {o5}, without the "
                                     f"bead {o5n}; closure {'refused' if mg5 and mg5[0].get('refused') else 'CREDITED'})")
    # C-b6 (FF10 C08): real two-into-one deletion - a 2-road lug ray of this plate with one of its two wall paths deleted (course
    # union / wall dimension unchanged) must count 1.
    rr = eye_ray2(R, nm, inf)
    if rr is None:
        res["C-b6"] = dict(ok=False, msg="no 2-road lug ray found")
    else:
        seg, paths, U, k, wall_len, tag = rr
        hitp = [i for i, q in enumerate(paths) if "wall" in q["feat"].lower() and not seg.intersection(LineString(q["pts"])).is_empty]
        mod = [q for i, q in enumerate(paths) if i != hitp[0]]
        n6, _ = count_roads(mod, seg, U, "C-b6")
        res["C-b6"] = dict(ok=n6 < 2, msg=f"{tag}: 2 -> {n6} road(s) with one wall path deleted (wall {wall_len:.4f} unchanged)")
    return res


def eye_ray2(R, nm, inf):
    """First outward lug-eye ray (leg_eye method) that counts exactly 2 roads: (seg, paths, U, n, wall, tag)."""
    m = model_mask(R, nm)
    dx, dy = inf["bed_offset"][0], inf["bed_offset"][1]
    er = inf["eye_od"] / 2
    for zc in courses(R, m):
        if zc > 2 * G.LUG_HALF + 1e-3:
            break
        mm = m & (np.round(R["ztop"], 4) == zc)
        U = P.capsule_union(R, mm) & Point(dx, dy).buffer(er + 0.6, quad_segs=32)
        holes = [Polygon(r) for g in getattr(U, "geoms", [U]) for r in g.interiors]
        hole = [p for p in holes if p.contains(Point(dx, dy))]
        if not hole:
            continue
        c = polylabel(hole[0], 0.0005)
        paths = paths_of(R, mm)
        for t in np.linspace(0, math.pi, 361):
            p1 = (c.x + (er + 0.4) * math.cos(t), c.y + (er + 0.4) * math.sin(t))
            first = [s_ for s_ in chord(U, (c.x, c.y), p1, None) if s_[0] > 1e-6]
            if not first:
                continue
            a, b = first[0]
            seg = LineString([(c.x + a * math.cos(t), c.y + a * math.sin(t)), (c.x + b * math.cos(t), c.y + b * math.sin(t))])
            n, mg = count_roads(paths, seg, U, None)
            if n == 2 and not mg:
                return seg, paths, U, n, b - a, f"{nm} z{zc} t{math.degrees(t):.1f}"
    return None


def pjg_fb():
    """FINAL-B: shipped legs = mains thick e400 (body from PJ-G, wing FB1 from PJ-G2), nose slim."""
    out = {}
    info = json.loads((D / "PJ-G/pjg_info.json").read_text())
    i2 = json.loads((D / "PJ-G2/pjg_info.json").read_text())
    R = P.load(D / "PJ-G/C30_PJ-G_gear.gcode.3mf")
    R2 = P.load(D / "PJ-G2/C30_PJ-G2_wingleg.gcode.3mf")
    ship = [(R, "leg_body_e400_thick", info["leg_body_e400_thick"]), (R2, "leg_wing_e400_thick", i2["leg_wing_e400_thick"]),
            (R, "nose_slim", info["nose_slim"])]
    # FB4 classic gate
    for proj in (D / "PJ-G/C30_PJ-G_gear.gcode.3mf", D / "PJ-G2/C30_PJ-G2_wingleg.gcode.3mf"):
        co = classic_objects(proj)
        legs = {k: v for k, v in co.items() if k.startswith("leg")}
        gate(f"FB4 every leg object wall_generator = classic ({proj.name})", bool(legs) and all(v == "classic" for v in legs.values()),
             ", ".join(f"{k}:{v}" for k, v in legs.items()))
    ar = D.parent / "proof/PJ-G/C30_PJ-G_gear.gcode.3mf"
    co = classic_objects(ar)
    legs = {k: v for k, v in co.items() if k.startswith("leg")}
    RA = P.load(ar); ia = json.loads((D.parent / "proof/PJ-G/pjg_info.json").read_text())
    ea = eye_verdict(leg_eye(RA, "leg_body_e400_slim", ia["leg_body_e400_slim"]))
    control("FB4 Arachne e400 slice (proof/PJ-G)", not (all(v == "classic" for v in legs.values()) and ea["ok_wall"]),
            f"generator {set(legs.values())}; G6 wall {ea['wall_min']:.4f} roads {ea['roads_min']}")
    # shipped G5-gear / G6 lug / G12 net / oleo
    for RR, nm, inf in ship:
        v = P.run_verdict(P.unbacked_runs(RR, model_mask(RR, nm)))
        gate(f"G5-gear shipped {nm}", v["ok"], f"worst {v['worst_run']} floating {v['n_floating']}")
        if inf["kind"] == "leg":
            e = eye_verdict(leg_eye(RR, nm, inf))
            md = any(c.get("merge_dependent") for c in leg_eye(RR, nm, inf))
            gate(f"G6 lug shipped {nm}: bore 1.95-2.15, wall >= 0.90 with 2 roads", e["ok_bore"] and e["ok_wall"],
                 f"bore {e['bore_min']:.4f}-{e['bore_max']:.4f} wall {e['wall_min']:.4f} roads {e['roads_min']} merge-dependent {md}")
            gate(f"G12-gear lug net section shipped {nm} >= 2.0 mm2", e["ok_net"], f"{e['net']:.4f} mm2")
        rows = oleo_meas(RR, nm, inf)
        out[nm] = rows
        dep = [r for r in rows if r.get("merges") and r["roads"] == 4]
        gate(f"G12-gear oleo shipped {nm} (X8b, 4 stations) >= 85 % CAD and >= 4 roads",
             all(r["ratio"] >= 0.85 and r["roads"] >= 4 for r in rows),
             " ".join(f"Ø{r['d']}:{r['ratio']:.3f}/{r['roads']}" + (f"(m{r['merges']})" if r.get("merges") else "") for r in rows)
             + f"; merge-dependent stations {len(dep)}")
    # G12-slot
    wi = i2["leg_wing_e400_thick"]
    sm = slot_meas(R2, "leg_wing_e400_thick", wi)
    out["slot"] = sm
    gate("G12-slot wing tongue: deposited gap >= 0.30 every course over [dz0, z_split-0.20], no gap fill/bridge in the slot",
         sm["gap_min"] >= 0.30 and sm["fill"] == 0, f"gap min {sm['gap_min']} fill/bridge roads {sm['fill']} courses {sm['courses']}")
    # controls (i) LEAF-FUSED = proof3 wing thick as sliced
    R3 = P.load(D.parent / "proof3/PJ-G/C30_PJ-G_gear.gcode.3mf")
    i3 = json.loads((D.parent / "proof3/PJ-G/pjg_info.json").read_text())["leg_wing_e400_thick"]
    i3 = dict(i3, dz0=wi["dz0"], leaf="LEAF-FUSED")
    rows3 = oleo_meas(R3, "leg_wing_e400_thick", i3)
    sm3 = slot_meas(R3, "leg_wing_e400_thick", i3)
    control("FB2(i) LEAF-FUSED G12 oleo", not all(r["ratio"] >= 0.85 and r["roads"] >= 4 for r in rows3),
            " ".join(f"Ø{r['d']}:{r['ratio']:.3f}/{r['roads']}" for r in rows3))
    control("FB2(i) LEAF-FUSED G12-slot", not (sm3["gap_min"] >= 0.30 and sm3["fill"] == 0), f"gap min {sm3['gap_min']} fill {sm3['fill']}")
    sm4 = slot_meas(R2, "leg_wing_e400_thick", wi, shift=-0.35)
    control("FB2(ii) tongue deposits shifted -0.35", not (sm4["gap_min"] >= 0.30 and sm4["fill"] == 0), f"gap min {sm4['gap_min']}")
    # FB5 counter controls
    out["FB5_counts"] = count_summary("PJ-G FB5")
    fc = fb5_controls(R, "leg_body_e400_thick", info["leg_body_e400_thick"])
    for k, v in fc.items():
        line("CONTROL", f"FB5 {k}", v["ok"], (FB5_LAB[k] if v["ok"] else "CONTROL GAVE WRONG COUNT ") + v["msg"])
    out["fb5"] = fc
    out["merges"] = MERGE_LOG[:200]
    RES["PJ-G-FB"] = out


if __name__ == "__main__":
    av = sys.argv[2:]
    outd = D
    if "--out" in av:
        i = av.index("--out"); outd = Path(av[i + 1]); av = av[:i] + av[i + 2:]
        outd.mkdir(parents=True, exist_ok=True)
    which = av or ["S", "G"]
    if "S" in which:
        pjs()
    if "G" in which:
        pjg()
    if "FB" in which:
        pjg_fb()
    if COUNT_LOG:
        RES["FB5_counts"] = count_summary()
    p = outd / f"proof_gates_{''.join(which)}.json"
    p.write_text(json.dumps(dict(results=RES, lines=LINES), indent=1, default=str))
    sys.exit(0 if all(not s_.startswith("GATE") or ": PASS" in s_ for s_ in LINES)
             and all(not s_.startswith("CONTROL") or "NEGATIVE CONTROL OK" in s_ or "PASS (positive" in s_ for s_ in LINES) else 1)
