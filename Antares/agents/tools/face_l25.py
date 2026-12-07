"""c2 L2.5 rows of face.py (lead final ruling r18/c2/l25, items 1, 2, 3, 4 and 6).

Every row reads exact sections of the evaluated, world-space triangles the face worker keeps (`keep_*.npy`) or the worker's
own ray hits; nothing is rounded before the gate. A section, hit or part that should exist and does not is a FAIL.

- G-optic (item 1): (a) headlamp front x(y) at z 19.00/19.75/20.50/21.25 against an LSQ cubic spline with knots every 2.5,
  (b) indicator front x(z) at |y| 23.0/24.5/26.0 against an LSQ cubic, (c) the dome's sagitta at |y| 15/18, (d) the wall.
- Inner end (item 2): the frozen circle band z 18.20-19.90 (35 stations), the floor below z 19.50, the material-aware trim
  row (black first hits below / inboard of the photo lamp polygon, R), the chin interface.
- Lens top (item 3): centring median(z - T) over [y_c, 19.4]; GAP (lip bottom - lens top) normal to the lip.
- grille_layout (item 4): 57 vertical sections y -7..7: two bars, centres, heights, openings to the floor, pocket (vs the bar front line, L2.5-c), attachment.
- IoU rows on frozen domains and the indicator hold (item 6), against the L2.4 freeze `ref/frozen_l24.npz/.json`.
"""
import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np

import compare as C

A_SITE = (2 * 0.0277) ** 2            # mm^2 per 2-px photo-front site at the nose
CIRCLE = (13.367, 18.242, 4.0)        # the frozen bilateral inner-end circle (y_c, z_c, r), finished mm
# DISPUTE L2.5-a ruling D-a3: the lens rows read the frozen ruled read, never the candidate's lamp re-read (recorded only):
# T0 = the L2.4 base read (p7/lamp/lamp_read.json), the ruled y_c, the frozen circle, 23 fixed inner-end stations.
T0 = (21.536796043389256, 0.05286857245796261)
YC0 = 13.368
CIRCLE_ZS = np.round(19.95 + 0.10 * np.arange(23), 3)


def frozen_read(rd):
    """The lamp read with T, y_c and z_c replaced by the frozen ruled values; the re-read itself kept under "read"."""
    return dict(rd, T=dict(rd["T"], a=T0[0], b=T0[1]), y_c=YC0, z_c=CIRCLE[1], circle=CIRCLE,
                circle_zs=CIRCLE_ZS.tolist(), read=rd)
KEEP_RX = [r"^[RL] (headlamp|indicator|lamp surround|lamp chin|headlamp top landing|indicator top landing)$",
           r"^Grille( bar(\.\d+)?)?$"]
BAR_RX = re.compile(r"^Grille bar(\.\d+)?$")
GL_YS = np.round(np.arange(-7.0, 7.0 + 1e-9, 0.25), 3)          # 57 grille stations
GL_ZS = np.round(np.arange(19.90, 16.40 - 1e-9, -0.005), 4)     # grille floor / pocket rays, top down
ATT_YS = (0.0, 4.0, -4.0, 7.0, -7.0, 8.448, -8.448)
CH_AY = np.round(np.arange(9.6, 26.0 + 1e-9, 0.4), 3)           # chin interface ray stations (|y|)
CH_ZS = np.round(np.arange(17.60, 19.40 + 1e-9, 0.005), 4)
U_LENS_R = (-69.238, 12.4, 20.0)     # u <= its projection: the scoped R lens domain (|y| >= 12.4)
U_GRILLE = None                      # u < projection of (X_E, 0, 18.5): the near grille half
FROZEN = Path(__file__).resolve().parent.parent / "ref" / "frozen_l24"
# DISPUTE L2.5-a ruling D-a1: the indicator keep-mask XOR reads against ref-1 = L2.4 with only `ind_in = lens_in` (the
# ruled flute removal); bbox, divider and surround-behind stay against L2.4.
FROZEN_REF1 = Path(__file__).resolve().parent.parent / "ref" / "frozen_ind_ref1"
# ruling D-a2: the scoped R lens IoU domain starts at the photo polygon's outer end (min u of lamp_opening_R), frozen
U_PHOTO_END_R = 1624.0
IOU_R_MIN = 0.9075
nan = float("nan")


# ------------------------------------------------------------------------------------------------------------ geometry
def segs(T, axis, val):
    """(M, 2, 3) segments where the triangles T cross the plane axis = val."""
    if T is None or not len(T):
        return np.zeros((0, 2, 3))
    d = T[:, :, axis] - val
    d = np.where(d == 0, 1e-12, d)   # a vertex on the plane counts as just above it: an in-plane edge is cut once (L2.5-c §1)
    P = np.full((len(T), 3, 3), np.nan)
    for e, (a, b) in enumerate(((0, 1), (1, 2), (2, 0))):
        m = (d[:, a] * d[:, b] < 0) | ((d[:, a] == 0) & (d[:, b] != 0))
        s = d[m, a] / (d[m, a] - d[m, b])
        P[m, e] = T[m, a] + (T[m, b] - T[m, a]) * s[:, None]
    Q = P[(~np.isnan(P[:, :, 0])).sum(1) == 2]
    return Q[~np.isnan(Q[:, :, 0])].reshape(-1, 2, 3)


def pts(T, axis, val):
    return segs(T, axis, val).reshape(-1, 3)


def cut(T, ax1, v1, ax2, v2):
    """Sorted distinct values of the third coordinate where the surface meets the line ax1 = v1, ax2 = v2."""
    g = segs(T, ax1, v1)
    if not len(g):
        return np.zeros(0)
    a, b = g[:, 0, ax2] - v2, g[:, 1, ax2] - v2
    m = (a * b <= 0) & (a != b)
    t = a[m] / (a[m] - b[m])
    k = 3 - ax1 - ax2
    v = g[m, 0, k] + (g[m, 1, k] - g[m, 0, k]) * t
    return np.unique(np.round(v, 7))


def xray(parts, y, z):
    """First hit of a +x ray at (y, z) over named triangle sets: (name, x) or (None, nan)."""
    best = (None, math.inf)
    for n, T in parts.items():
        if T is None or not len(T):
            continue
        A, B, Cc = T[:, 0], T[:, 1], T[:, 2]
        d = (B[:, 1] - A[:, 1]) * (Cc[:, 2] - A[:, 2]) - (Cc[:, 1] - A[:, 1]) * (B[:, 2] - A[:, 2])
        ok = np.abs(d) > 1e-14
        with np.errstate(divide="ignore", invalid="ignore"):
            u = ((y - A[:, 1]) * (Cc[:, 2] - A[:, 2]) - (Cc[:, 1] - A[:, 1]) * (z - A[:, 2])) / d
            v = ((B[:, 1] - A[:, 1]) * (z - A[:, 2]) - (y - A[:, 1]) * (B[:, 2] - A[:, 2])) / d
        m = ok & (u >= 0) & (v >= 0) & (u + v <= 1)
        if m.any():
            x = (A[m, 0] + u[m] * (B[m, 0] - A[m, 0]) + v[m] * (Cc[m, 0] - A[m, 0])).min()
            if x < best[1]:
                best = (n, float(x))
    return best[0], (best[1] if best[0] else nan)


def row(name, value, gate, ok):
    return (name, float(value) if value is not None else nan, gate, ok)


# --------------------------------------------------------------------------------------------------------- item 1
def optic_rows(K):
    from scipy.interpolate import LSQUnivariateSpline
    rows, rec = [], {}
    for s, sg in (("R", 1), ("L", -1)):
        H, I = K.get(f"{s} headlamp"), K.get(f"{s} indicator")
        walls, wmiss = [], 0
        for z in (19.00, 19.75, 20.50, 21.25):
            nm = f"optic (a) {s} headlamp z {z:.2f}: max |x - LSQ cubic spline(y)|, knots 2.5"
            P = pts(H, 2, z)
            P = P[sg * P[:, 1] > 0]
            if not len(P):
                rows.append(row(nm + " (no section)", nan, "<= 0.04", False)); continue
            y0 = max(11.0, float(np.abs(P[:, 1]).min()) + 0.20)
            ys = np.round(np.arange(y0, 21.30 + 1e-9, 0.05), 5)
            xf, miss = [], 0
            for y in ys:
                xs = cut(H, 2, z, 1, sg * y)
                if not len(xs):
                    miss += 1; xf.append(nan); continue
                xf.append(xs[0])
                if len(xs) >= 2:
                    walls.append(xs[1] - xs[0])
                else:
                    wmiss += 1
            xf = np.array(xf)
            if miss or len(ys) < 12:
                rows.append(row(nm + f" ({miss} stations empty)", nan, "<= 0.04", False)); continue
            kn = np.arange(ys[0] + 2.5, ys[-1] - 1e-6, 2.5)
            res = xf - LSQUnivariateSpline(ys, xf, kn, k=3)(ys)
            v = float(np.abs(res).max())
            rec[f"{s}_a_{z:.2f}"] = {"y": ys.tolist(), "res": res.round(5).tolist()}
            rows.append(row(nm, v, "<= 0.04", v <= 0.04))
        for ay in (23.0, 24.5, 26.0):
            nm = f"optic (b) {s} indicator |y| {ay:.1f}: max |x - LSQ cubic(z)|"
            P = pts(I, 1, sg * ay)
            if not len(P):
                rows.append(row(nm + " (no section)", nan, "<= 0.05", False)); continue
            zs = np.round(np.arange(P[:, 2].min() + 0.4, P[:, 2].max() - 0.4 + 1e-9, 0.05), 5)
            xf, miss = [], 0
            for z in zs:
                xs = cut(I, 1, sg * ay, 2, z)
                if not len(xs):
                    miss += 1; continue
                xf.append(xs[0])
                if len(xs) >= 2:
                    walls.append(xs[1] - xs[0])
                else:
                    wmiss += 1
            if miss or len(zs) < 5:
                rows.append(row(nm + f" ({miss} stations empty, {len(zs)} stations)", nan, "<= 0.05", False)); continue
            xf = np.array(xf)
            res = xf - np.polyval(np.polyfit(zs, xf, 3), zs)
            v = float(np.abs(res).max())
            rec[f"{s}_b_{ay:.1f}"] = {"z": zs.tolist(), "res": res.round(5).tolist()}
            rows.append(row(nm, v, "<= 0.05", v <= 0.05))
        for ay in (15.0, 18.0):
            nm = f"optic (c) {s} headlamp |y| {ay:.1f}: dome sagitta ahead of the top-bottom chord"
            P = pts(H, 1, sg * ay)
            if not len(P):
                rows.append(row(nm + " (no section)", nan, "in [0.20, 0.40]", False)); continue
            zs = np.linspace(P[:, 2].min() + 0.02, P[:, 2].max() - 0.02, 201)
            xf = np.array([(lambda q: q[0] if len(q) else nan)(cut(H, 1, sg * ay, 2, z)) for z in zs])
            if np.isnan(xf).any():
                rows.append(row(nm + " (gaps)", nan, "in [0.20, 0.40]", False)); continue
            ch = xf[0] + (xf[-1] - xf[0]) * (zs - zs[0]) / (zs[-1] - zs[0])
            v = float((ch - xf).max())
            rows.append(row(nm, v, "in [0.20, 0.40]", 0.20 <= v <= 0.40))
        w = float(min(walls)) if walls else nan
        rows.append(row(f"optic (d) {s}: min lens wall (x) at the (a)/(b) stations" + (f" ({wmiss} one-sided)" if wmiss else ""),
                        w, ">= 0.45", bool(walls) and not wmiss and w >= 0.45))
    return rows, rec


# --------------------------------------------------------------------------------------------------------- item 2
def band_rows(K):
    yc, zc, r = CIRCLE
    rows, rec = [], {}
    zs = np.round(np.arange(18.20, 19.90 + 1e-9, 0.05), 3)
    for s, sg in (("R", 1), ("L", -1)):
        H = K.get(f"{s} headlamp")
        d, miss, yi_ = [], 0, []
        for z in zs:
            P = pts(H, 2, z)
            P = P[sg * P[:, 1] > 0]
            if not len(P):
                miss += 1; yi_.append(None); continue
            yi = float(np.abs(P[:, 1]).min()); yi_.append(yi)
            d.append(abs(yi - (yc - math.sqrt(r * r - (z - zc) ** 2))))
        v = float(max(d)) if d else nan
        rec[s] = {"z": zs.tolist(), "y_in": yi_}
        rows.append(row(f"circle band {s}: max |y_in(z) - y_circle(z)| over z 18.20-19.90 (35)"
                        + (f" ({miss} stations empty)" if miss else ""), v, "<= 0.20", bool(d) and not miss and v <= 0.20))
        V = H.reshape(-1, 3) if H is not None and len(H) else np.zeros((0, 3))
        V = V[(V[:, 2] <= 19.50) & (sg * V[:, 1] > 0)]
        P = pts(H, 2, 19.50)
        P = P[sg * P[:, 1] > 0]
        Q = np.concatenate([V, P])
        f = float(np.abs(Q[:, 1]).min()) if len(Q) else nan
        rows.append(row(f"inner floor {s}: min |y| of the headlamp at z <= 19.50", f, ">= 9.10", bool(len(Q)) and f >= 9.10))
    return rows, rec


def grid_slices(grids, edge_n):
    out, a = {}, edge_n
    for n, g in grids.items():
        out[n] = (a, a + len(g["uv"]))
        a += len(g["uv"])
    return out


def trim_rows(ctx):
    g = ctx["grids"]["lamp_opening_R"]
    a, b = ctx["slices"]["lamp_opening_R"]
    sh = g["shape"]
    names, mtab = ctx["names"], ctx["mtab"]
    o, mt = ctx["obj"][a:b].reshape(sh), ctx["mat"][a:b].reshape(sh)
    ph = ctx["inside_poly"](g["uv"], g["poly"]).reshape(sh)
    U, V = g["uv"][:, 0].reshape(sh), g["uv"][:, 1].reshape(sh)
    rx = re.compile(r"^R (lamp surround|lamp chin|headlamp top landing|indicator top landing|headlamp|indicator)$")
    ids = [i for i, n in enumerate(names) if rx.search(n)]
    black = np.array([C.palette_category(n) == "black" for n in mtab] + [False])
    trim = np.isin(o, ids) & black[np.where(mt >= 0, mt, len(mtab))] & ~ph
    top, bot = np.full(sh[1], np.nan), np.full(sh[1], np.nan)
    for j in range(sh[1]):
        r_ = np.flatnonzero(ph[:, j])
        if len(r_):
            top[j], bot[j] = V[r_[0], j], V[r_[-1], j]
    incol = ~np.isnan(top)
    lu = U[0][incol]
    umin, umax = lu.min(), lu.max()
    with np.errstate(invalid="ignore"):
        below = trim & incol[None] & (V > bot[None])
        above = trim & incol[None] & (V < top[None])
    inboard = trim & ~incol[None] & (U > umax)
    outboard = trim & ~incol[None] & (U < umin)
    tot = float((below.sum() + inboard.sum()) * A_SITE)
    rec = {"below": float(below.sum() * A_SITE), "inboard": float(inboard.sum() * A_SITE),
           "above (GAP band)": float(above.sum() * A_SITE), "outboard": float(outboard.sum() * A_SITE)}
    rows = [row("trim R: black first hits below the photo lamp polygon and inboard of it (mm^2)", tot, "<= 2.0", tot <= 2.0),
            row("trim R: black first hits above the photo lamp polygon (GAP band, recorded, mm^2)", rec["above (GAP band)"],
                "recorded", None),
            row("trim R: black first hits outboard of the photo lamp polygon (recorded, mm^2)", rec["outboard"], "recorded", None)]
    return rows, rec


def chin_rows(ctx):
    K, rows, rec = ctx["K"], [], {}
    xo, xp, meta = ctx["xobj"], ctx["xpt"], ctx["xmeta"]["chin"]
    for s, sg in (("R", 1), ("L", -1)):
        Ch, Su = K.get(f"{s} lamp chin"), K.get(f"{s} lamp surround")
        if Ch is None or not len(Ch) or Su is None or not len(Su):
            rows.append(row(f"chin {s}: part present (lamp chin and lamp surround)", 0, "present", False)); continue
        dz, dx, miss = [], [], 0
        for ay in (12.0, 16.0, 20.0):
            Pc, Ps = pts(Ch, 1, sg * ay), pts(Su, 1, sg * ay)
            if not len(Pc) or not len(Ps):
                miss += 1; continue
            # The section corners themselves: the chin's top (points within 0.02 of its highest) and the surround's bottom
            # under the chin's x span, each read at its front (least x) and back (most x). The faces lean ~0.55 over the
            # chin's height, so a split at the median x put the chin's front-top corner in the "back" half.
            ct = Pc[Pc[:, 2] >= Pc[:, 2].max() - 0.02]
            Sw = Ps[(Ps[:, 0] >= Pc[:, 0].min() - 0.05) & (Ps[:, 0] <= Pc[:, 0].max() + 0.05)]
            if not len(Sw):
                miss += 1; continue
            sb = Sw[Sw[:, 2] <= Sw[:, 2].min() + 0.02]
            ctf, ctb = ct[np.argmin(ct[:, 0])], ct[np.argmax(ct[:, 0])]
            sbf, sbb = sb[np.argmin(sb[:, 0])], sb[np.argmax(sb[:, 0])]
            dz += [abs(ctf[2] - sbf[2]), abs(ctb[2] - sbb[2])]
            dx.append(abs(ctf[0] - sbf[0]))
            rec[f"{s}_{ay}"] = {"chin_top_front": ctf.round(5).tolist(), "surround_bottom_front": sbf.round(5).tolist(),
                                "chin_top_back": ctb.round(5).tolist(), "surround_bottom_back": sbb.round(5).tolist()}
        v = max(dz) if dz else nan
        rows.append(row(f"chin {s}: |chin top - surround bottom| at front and back, |y| 12/16/20"
                        + (f" ({miss} sections empty)" if miss else ""), v, "<= 0.001", bool(dz) and not miss and v <= 0.001))
        v = max(dx) if dx else nan
        rows.append(row(f"chin {s}: |front x chin - surround| at lamp_lo, |y| 12/16/20", v, "<= 0.001",
                        bool(dx) and not miss and v <= 0.001))
        none, n, skip = 0, 0, 0
        for ay in CH_AY:
            Pc = pts(Ch, 1, sg * ay)
            if not len(Pc):
                skip += 1; continue
            xm = float(np.median(Pc[:, 0]))
            cf = Pc[Pc[:, 0] <= xm]
            zl = float(cf[:, 2].max())
            for dzz in (-0.02, 0.02):
                j = int(np.argmin(np.abs(CH_ZS - (zl + dzz))))
                i = meta["index"][(s, float(ay))] + j
                n += 1
                none += int(xo[i] < 0)
        rec[f"{s}_rays"] = {"rays": n, "none": none, "stations_without_chin": skip}
        rows.append(row(f"chin {s}: rays at lamp_lo +-0.02 hitting none ({n} rays)", none, "== 0", n > 0 and none == 0))
    return rows, rec


def unsplit_rows(ctx, ref_dir):
    """Chin item 2: the same-stage unsplit build's surround keep mask vs this candidate's surround + chin."""
    rows = []
    w = Path(ref_dir)
    names_r = json.loads((w / "result.json").read_text())["names"]
    o_r, p_r = np.load(w / "obj.npy"), np.load(w / "pt.npy")
    for s in "RL":
        a, b = ctx["slices"][f"lamp_opening_{s}"]
        if len(o_r) != len(ctx["obj"]):
            rows.append(row(f"chin {s}: unsplit control mask (site count differs)", nan, "<= 0.5 %", False)); continue
        ids_r = [i for i, n in enumerate(names_r) if n == f"{s} lamp surround"]
        ids_c = [i for i, n in enumerate(ctx["names"]) if n in (f"{s} lamp surround", f"{s} lamp chin")]
        mr, mc = np.isin(o_r[a:b], ids_r), np.isin(ctx["obj"][a:b], ids_c)
        x = float((mr ^ mc).sum() / max(mr.sum(), 1) * 100)
        both = mr & mc
        d = float(np.abs(p_r[a:b][both, 0] - ctx["pt"][a:b][both, 0]).max()) if both.any() else nan
        rows.append(row(f"chin {s}: keep-mask XOR vs the unsplit build (% of its sites)", x, "<= 0.5", x <= 0.5))
        rows.append(row(f"chin {s}: |dx| where both hit vs the unsplit build", d, "<= 0.005", both.any() and d <= 0.005))
    return rows


# --------------------------------------------------------------------------------------------------------- item 3
def lip_bottom(skin, y):
    P = pts(skin, 1, y)
    if not len(P):
        return None
    xf = P[:, 0].min()
    return float(P[P[:, 0] <= xf + 1.0, 2].min())


def gap_rows(ctx):
    meas, rd, T_of, skin, K = ctx["meas"], ctx["rd"], ctx["T_of"], ctx["skin"], ctx["K"]
    rows, rec = [], {}
    for s, sg in (("R", 1), ("L", -1)):
        m = meas[s]
        d = [z - float(T_of(rd, y)) for y, z in zip(m["top_y"], m["top_z"]) if z is not None and y <= 19.4 + 1e-9]
        empty = sum(1 for y, z in zip(m["top_y"], m["top_z"]) if z is None and y <= 19.4 + 1e-9)
        med = float(np.median(d)) if d else nan
        rows.append(row(f"lens top {s}: centring median(z - T) over [y_c, 19.4]" + (f" ({empty} empty)" if empty else ""),
                        med, "in [-0.12, -0.02]", bool(d) and not empty and -0.12 <= med <= -0.02))
        g, miss, per = [], 0, []
        for y, z in zip(m["top_y"], m["top_z"]):
            lb = [lip_bottom(skin, sg * (y + k)) for k in (-0.25, 0.0, 0.25)]
            if z is None or None in lb:
                miss += 1; continue
            sl = (lb[2] - lb[0]) / 0.5
            v = (lb[1] - z) / math.sqrt(1 + sl * sl)
            g.append(v); per.append([y, round(v, 4)])
        v = float(min(g)) if g else nan
        rec[f"GAP_{s}"] = per
        rows.append(row(f"GAP {s}: min (lip bottom - lens top)/sqrt(1+s^2) over [y_c, 22.0]"
                        + (f" ({miss} stations empty)" if miss else ""), v, ">= 0.45", bool(g) and not miss and v >= 0.45))
        H = K.get(f"{s} headlamp")
        cres = []
        for y in np.round(np.arange(9.50, 13.25 + 1e-9, 0.25), 3):
            P = pts(H, 1, sg * y)
            lb = lip_bottom(skin, sg * y)
            cres.append([float(y), None if (lb is None or not len(P)) else round(lb - float(P[:, 2].max()), 4)])
        rec[f"crescent_{s}"] = cres
        cv = [c for _, c in cres if c is not None]
        rows.append(row(f"crescent {s}: min (lip bottom - lens top) over |y| 9.50-13.25 (recorded)", min(cv) if cv else nan,
                        "recorded", None))
    return rows, rec


# --------------------------------------------------------------------------------------------------------- item 4
def bar_intervals(K, y):
    iv = []
    for n, T in K.items():
        if not BAR_RX.match(n):
            continue
        P = pts(T, 1, y)
        if len(P):
            iv.append([float(P[:, 2].min()), float(P[:, 2].max()), float(P[:, 0].min()), float(P[:, 0].max())])
    iv.sort()
    out = []
    for q in iv:
        if out and q[0] <= out[-1][1] + 0.01:
            o = out[-1]
            out[-1] = [o[0], max(o[1], q[1]), min(o[2], q[2]), max(o[3], q[3])]
        else:
            out.append(q)
    return out[::-1]   # top first


def bar_front(K, y, z):
    """Front (min) x of the `Grille bar*` surfaces on the line (y, z); nan if none."""
    xs = [cut(T, 1, y, 2, z) for n, T in K.items() if BAR_RX.match(n)]
    xs = np.concatenate(xs) if xs else np.zeros(0)
    return float(xs.min()) if len(xs) else nan


def grille_rows(ctx):
    K, names, xo, xp, meta = ctx["K"], ctx["names"], ctx["xobj"], ctx["xpt"], ctx["xmeta"]["grille"]
    rows, rec = [], {"stations": []}
    gi = names.index("Grille") if "Grille" in names else -2
    G = K.get("Grille")
    bad_count, cen_t, cen_m, low_c, hts, up, lo_, pocket, centre_dep = [], [], [], [], [], [], [], [], []
    for k, y in enumerate(GL_YS):
        iv = bar_intervals(K, float(y))
        st = {"y": float(y), "bars": [[round(v, 4) for v in q] for q in iv]}
        if len(iv) != 2:
            bad_count.append(float(y))
        low_c += [(q[0] + q[1]) / 2 for q in iv]
        hts += [q[1] - q[0] for q in iv]
        if len(iv) >= 2:
            t_, m_ = iv[0], iv[1]
            cen_t.append((t_[0] + t_[1]) / 2); cen_m.append((m_[0] + m_[1]) / 2)
            up.append(t_[0] - m_[1])
            base = meta["start"] + k * len(GL_ZS)
            o, p = xo[base: base + len(GL_ZS)], xp[base: base + len(GL_ZS)]
            fl = None
            for j, z in enumerate(GL_ZS):
                if z < m_[0] - 1e-9 and o[j] != gi:
                    fl = float(z); break
            lo_.append(m_[0] - fl if fl is not None else nan)
            st["floor"] = fl
            st["pocket"] = []
            for zm, bar in (((t_[0] + m_[1]) / 2, t_), (None if fl is None else (m_[0] + fl) / 2, m_)):
                if zm is None:
                    pocket.append(nan); continue
                j = int(np.argmin(np.abs(GL_ZS - zm)))
                # L2.5-c §2: the bar's front line through its front at bar_lo + 0.15 and bar_hi - 0.15 (clear of the
                # bevels), extrapolated to the opening's mid z; the Grille first hit there must be >= 0.40 behind it
                z1, z2 = bar[0] + 0.15, bar[1] - 0.15
                f1, f2, fc = bar_front(K, float(y), z1), bar_front(K, float(y), z2), bar_front(K, float(y), (bar[0] + bar[1]) / 2)
                xb = f1 + (f2 - f1) * (zm - z1) / (z2 - z1)
                dep = float(p[j, 0] - xb) if o[j] == gi else -math.inf
                pocket.append(dep)
                gc = cut(G, 1, float(y), 2, (bar[0] + bar[1]) / 2) if G is not None else np.zeros(0)
                cdep = float(gc.min() - fc) if len(gc) else nan
                centre_dep.append(cdep)
                st["pocket"].append({"zm": round(float(zm), 4), "grille_x": round(float(p[j, 0]), 4) if o[j] == gi else None,
                                     "bar_line_x": round(float(xb), 4), "depth": round(dep, 4), "centre_depth": round(cdep, 4)})
        rec["stations"].append(st)
    n = len(GL_YS)
    rows.append(row(f"grille_layout: stations without exactly 2 bars (of {n})", len(bad_count), "== 0", not bad_count))
    v = float(np.median(cen_t)) if cen_t else nan
    rows.append(row("grille_layout: top bar centre z (median)", v, "19.40 +- 0.10", bool(cen_t) and abs(v - 19.40) <= 0.10))
    v = float(np.median(cen_m)) if cen_m else nan
    rows.append(row("grille_layout: mid bar centre z (median)", v, "18.125 +- 0.10", bool(cen_m) and abs(v - 18.125) <= 0.10))
    v = float(min(low_c)) if low_c else nan
    rows.append(row("grille_layout: lowest bar centre z", v, ">= 17.80", bool(low_c) and v >= 17.80))
    v = float(min(hts)) if hts else nan
    rows.append(row("grille_layout: min bar height", v, ">= 0.450", bool(hts) and v >= 0.450))
    v = float(min(up)) if up else nan
    rows.append(row("grille_layout: min upper opening", v, ">= 0.450", bool(up) and v >= 0.450))
    v = float(np.min(lo_)) if lo_ else nan
    rows.append(row("grille_layout: min lower opening (to the first non-Grille floor)", v, ">= 0.450",
                    bool(lo_) and not np.isnan(lo_).any() and v >= 0.450))
    v = float(np.min(pocket)) if pocket else nan
    rows.append(row("grille_layout: min pocket depth behind the bar front (first hit Grille)", v, ">= 0.40",
                    bool(pocket) and not np.isnan(pocket).any() and v >= 0.40))
    v = float(np.nanmin(centre_dep)) if centre_dep and not np.isnan(centre_dep).all() else nan
    rows.append(row("grille_layout: min bar-centre depth, Grille front behind the bar front at the bar's centre z (recorded)",
                    v, "recorded", None))
    att, amiss = [], 0
    for y in ATT_YS:
        for q in bar_intervals(K, y):
            P = pts(G, 1, y)
            P = P[(P[:, 2] >= q[0]) & (P[:, 2] <= q[1])] if len(P) else P
            if not len(P):
                amiss += 1; continue
            att.append(q[3] - float(P[:, 0].min()))
    v = float(min(att)) if att else nan
    rows.append(row("grille_layout: attachment min (bar back x - Grille front x) at y 0, +-4, +-7, +-8.448"
                    + (f" ({amiss} empty)" if amiss else ""), v, ">= -0.01", bool(att) and not amiss and v >= -0.01))
    return rows, rec


# --------------------------------------------------------------------------------------------------------- item 6
def iou_rows(ctx, frozen, relabel=0):
    grids, names, o_all, cam, t = ctx["grids"], ctx["names"], ctx["obj"], ctx["cam"], ctx["t"]
    ins, iou = ctx["inside_poly"], ctx["iou"]
    rows, rec = [], {}

    def ids(rx):
        r_ = re.compile(rx)
        return [i for i, n in enumerate(names) if r_.search(n)]
    uR = float(C.project(cam, np.array([U_LENS_R]))[0][0][0])
    uG = float(C.project(cam, np.array([[t["X_E"], 0.0, 18.5]]))[0][0][0])
    rec["u_cut_R"], rec["u_grille"] = uR, uG
    for s in "RL":
        n = f"lamp_opening_{s}"
        g = grids[n]; a, b = ctx["slices"][n]
        o = o_all[a:b]; ph = ins(g["uv"], g["poly"]); U = g["uv"][:, 0]
        lens = np.isin(o, ids(rf"^{s} (headlamp|indicator|headlamp wiper)$"))   # c3 Item 4 (receipt r18/c3/i5): the wiper blade counts with the lens; `<s> headlamp wiper arm` (arm + pivot) does not (ruling-i4c §3)
        if s == "R":
            dom = (U >= U_PHOTO_END_R) & (U <= uR)
            v = iou(lens & dom, ph & dom)
            rows.append(row(f"IoU lens R scoped ({U_PHOTO_END_R} <= u <= {uR:.1f})", v, f">= {IOU_R_MIN}", v >= IOU_R_MIN))
            old = U <= uR
            rows.append(row(f"IoU lens R scoped, old domain u <= {uR:.1f} (recorded)", iou(lens & old, ph & old), "recorded", None))
            rows.append(row(f"R lens sites at u < {U_PHOTO_END_R} (overshoot, recorded)", float((lens & (U < U_PHOTO_END_R)).sum()),
                            "recorded", None))
            rows.append(row("IoU lens R whole (recorded)", iou(lens, ph), "recorded", None))
        else:
            pu = g["poly"][:, 0]
            dom = (U >= pu.min()) & (U <= pu.max())
            v = iou(lens & dom, ph & dom)
            rows.append(row("IoU lens L photo-u", v, ">= 0.80", v >= 0.80))
    n = "grille_opening"
    g = grids[n]; a, b = ctx["slices"][n]
    o = o_all[a:b]; ph = ins(g["uv"], g["poly"]); U = g["uv"][:, 0]
    full = np.isin(o, ids(ctx["groups"][n]))
    if frozen is None or "bump" not in frozen:
        rows.append(row("IoU grille near (frozen L2.4 bumper mask missing)", nan, ">= 0.88", False))
        return rows, rec
    bump = frozen["bump"]
    if bump.shape != o.shape:
        rows.append(row("IoU grille near (frozen mask shape differs)", nan, ">= 0.88", False))
        return rows, rec
    dom = (U < uG) & ~bump
    if relabel:
        good = np.flatnonzero(full & ph & dom)
        pick = good[np.linspace(0, len(good) - 1, min(relabel, len(good))).astype(int)]
        full = full.copy(); full[pick] = False
        rec["relabelled"] = int(len(pick))
    v = iou(full & dom, ph & dom)
    rows.append(row(f"IoU grille near (u < {uG:.2f}, frozen L2.4 bumper mask out)", v, ">= 0.88", v >= 0.88))
    return rows, rec


def hold_rows(ctx, frozen):
    K, names = ctx["K"], ctx["names"]
    rows, rec = [], {}
    if frozen is None:
        return [row("indicator hold (frozen L2.4 reference missing)", nan, "present", False)], rec
    J = frozen["json"]
    for s, sg in (("R", 1), ("L", -1)):
        I, H = K.get(f"{s} indicator"), K.get(f"{s} headlamp")
        if I is None or not len(I):
            rows.append(row(f"indicator hold {s}: part present", 0, "present", False)); continue
        V = I.reshape(-1, 3)
        lo, hi = V.min(0), V.max(0)
        f = J["indicator_bbox"][s]
        dev = max(abs(lo[1] - f[0][1]), abs(lo[2] - f[0][2]), abs(hi[1] - f[1][1]), abs(hi[2] - f[1][2]), abs(lo[0] - f[0][0]))
        rows.append(row(f"indicator hold {s}: max |bbox delta| (y, z bounds, min x) vs L2.4", dev, "<= 0.01", dev <= 0.01))
        rows.append(row(f"indicator hold {s}: max x delta vs L2.4 (recorded)", hi[0] - f[1][0], "recorded", None))
        n = f"lamp_opening_{s}"; a, b = ctx["slices"][n]
        m = np.isin(ctx["obj"][a:b], [i for i, q in enumerate(names) if q == f"{s} indicator"])
        fm = frozen.get("ref1", {}).get(f"ind_{s}")
        x = float((m ^ fm).sum() / max(fm.sum(), 1) * 100) if fm is not None and fm.shape == m.shape else nan
        rows.append(row(f"indicator hold {s}: keep-mask XOR vs ref-1 (L2.4, flute removed) (% of its sites)"
                        + ("" if fm is not None else " (ref-1 missing)"), x, "<= 1.0", x <= 1.0))
        fl = frozen[f"ind_{s}"]
        rows.append(row(f"indicator hold {s}: keep-mask XOR vs L2.4 (recorded)",
                        float((m ^ fl).sum() / max(fl.sum(), 1) * 100) if fl.shape == m.shape else nan, "recorded", None))
        dd, behind, miss = [], [], 0
        parts = {q: K.get(f"{s} {q}") for q in ("headlamp", "indicator", "lamp surround", "lamp chin")}
        for z in (19.0, 20.0, 21.0):
            Ph, Pi = pts(H, 2, z), pts(I, 2, z)
            Ph, Pi = Ph[sg * Ph[:, 1] > 0], Pi[sg * Pi[:, 1] > 0]
            if not len(Ph) or not len(Pi):
                miss += 1; continue
            hm, im = float(np.abs(Ph[:, 1]).max()), float(np.abs(Pi[:, 1]).min())
            dd.append(abs((im - hm) - J["divider"][s][f"{z:.0f}"]))
            hit, _ = xray(parts, sg * (hm + im) / 2, z)
            behind.append(hit == "lamp surround")
            rec[f"{s}_div_{z:.0f}"] = {"divider": im - hm, "first_hit": hit}
        v = max(dd) if dd else nan
        rows.append(row(f"indicator hold {s}: divider at z 19/20/21 vs L2.4" + (f" ({miss} empty)" if miss else ""), v,
                        "<= 0.01", bool(dd) and not miss and v <= 0.01))
        rows.append(row(f"indicator hold {s}: surround behind the divider at z 19/20/21 (count)", sum(behind), "== 3",
                        sum(behind) == 3))
    return rows, rec


def freeze(ctx, blend):
    """Write the L2.4 references (run once, on the L2.4 base): the grille-grid `Front bumper` first-hit mask, the indicator
    keep masks, bboxes and dividers."""
    K, names, grids = ctx["K"], ctx["names"], ctx["grids"]
    FROZEN.parent.mkdir(parents=True, exist_ok=True)
    arr, J = {}, {"blend": str(blend), "blend_sha256": hashlib.sha256(Path(blend).read_bytes()).hexdigest(),
                  "indicator_bbox": {}, "divider": {}}
    a, b = ctx["slices"]["grille_opening"]
    arr["bump"] = np.isin(ctx["obj"][a:b], [i for i, n in enumerate(names) if re.search(r"^Front bumper", n)])
    for s, sg in (("R", 1), ("L", -1)):
        V = K[f"{s} indicator"].reshape(-1, 3)
        J["indicator_bbox"][s] = [V.min(0).tolist(), V.max(0).tolist()]
        a, b = ctx["slices"][f"lamp_opening_{s}"]
        arr[f"ind_{s}"] = np.isin(ctx["obj"][a:b], [i for i, n in enumerate(names) if n == f"{s} indicator"])
        J["divider"][s] = {}
        for z in (19.0, 20.0, 21.0):
            Ph, Pi = pts(K[f"{s} headlamp"], 2, z), pts(K[f"{s} indicator"], 2, z)
            Ph, Pi = Ph[sg * Ph[:, 1] > 0], Pi[sg * Pi[:, 1] > 0]
            J["divider"][s][f"{z:.0f}"] = float(np.abs(Pi[:, 1]).min() - np.abs(Ph[:, 1]).max())
        G = K.get(f"{s} indicator top landing")
        if G is not None and len(G):  # the shell gasket: ray origins just behind (+x) and below (-z) it, frozen here
            V = G.reshape(-1, 3); e = np.linspace(V[:, 1].min(), V[:, 1].max(), 6)
            back, below = [], []
            for y0, y1 in zip(e[:-1], e[1:]):  # per y bin: the rearmost and the lowest gasket vertex
                B = V[(V[:, 1] >= y0) & (V[:, 1] <= y1)]
                if not len(B): continue
                p, q = B[B[:, 0].argmax()], B[B[:, 2].argmin()]
                back.append([float(p[0]) + 0.005, float(p[1]), float(p[2]), 1.0, 0.0, 0.0])
                below.append([float(q[0]), float(q[1]), float(q[2]) - 0.005, 0.0, 0.0, -1.0])
            J.setdefault("gasket_rays", {})[s] = {"behind": back, "below": below}
    J["sites"] = {k: int(v.sum()) for k, v in arr.items()}
    np.savez_compressed(str(FROZEN) + ".npz", **arr)
    Path(str(FROZEN) + ".json").write_text(json.dumps(J, indent=1))
    return J


def load_frozen():
    p, q = Path(str(FROZEN) + ".npz"), Path(str(FROZEN) + ".json")
    if not (p.exists() and q.exists()):
        return None
    z = np.load(p)
    d = {k: z[k] for k in z.files}
    d["json"] = json.loads(q.read_text())
    p1, q1 = Path(str(FROZEN_REF1) + ".npz"), Path(str(FROZEN_REF1) + ".json")
    if p1.exists() and q1.exists():
        z1 = np.load(p1)
        d["ref1"] = {k: z1[k] for k in z1.files}
    return d


def freeze_ref1(ctx, blend, build_py):
    """D-a1: write ref-1's indicator keep masks (photo-front lamp_opening_R/L grids) from the ref-1 blend, once."""
    names, arr = ctx["names"], {}
    for s in "RL":
        a, b = ctx["slices"][f"lamp_opening_{s}"]
        arr[f"ind_{s}"] = np.isin(ctx["obj"][a:b], [i for i, n in enumerate(names) if n == f"{s} indicator"])
    sha = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    J = {"what": "ref-1: L2.4 with only ind_in = lens_in (DISPUTE L2.5-a ruling D-a1)", "blend": str(blend),
         "blend_sha256": sha(blend), "build_py": str(build_py), "build_py_sha256": sha(build_py) if build_py else None,
         "sites": {k: int(v.sum()) for k, v in arr.items()}, "shape": {k: list(v.shape) for k, v in arr.items()}}
    np.savez_compressed(str(FROZEN_REF1) + ".npz", **arr)
    Path(str(FROZEN_REF1) + ".json").write_text(json.dumps(J, indent=1))


# --------------------------------------------------------------------------------------------------------- rays
def xrays():
    """Fixed extra +x ray sets: the grille stations (top down) and the chin stations (both sides)."""
    R, meta = [], {"grille": {"start": 0}, "chin": {"index": {}}}
    for y in GL_YS:
        for z in GL_ZS:
            R.append([-120.0, y, z, 1.0, 0.0, 0.0])
    for s, sg in (("R", 1), ("L", -1)):
        for ay in CH_AY:
            meta["chin"]["index"][(s, float(ay))] = len(R)
            for z in CH_ZS:
                R.append([-120.0, sg * ay, z, 1.0, 0.0, 0.0])
    J = load_frozen()
    for s, d in ((J or {}).get("json", {}).get("gasket_rays") or {}).items():
        for k, rs in d.items():
            meta.setdefault("gasket", {})[(s, k)] = (len(R), len(rs))
            R += rs
    return np.array(R, float), meta


def contour_records(ctx):
    """Recorded only (item 6): unclipped per-optic first-hit extents vs the photo polygon, and the photo-side indicator
    outer end (px and mm at the hits' depth)."""
    names, o_all, pt_all, cam = ctx["names"], ctx["obj"], ctx["pt"], ctx["cam"]
    rec = {}
    for s in "RL":
        n = f"lamp_opening_{s}"
        g = ctx["grids"][n]; a, b = ctx["slices"][n]
        o, P, U, V = o_all[a:b], pt_all[a:b], g["uv"][:, 0], g["uv"][:, 1]
        pu, pv = g["poly"][:, 0], g["poly"][:, 1]
        r_ = {"photo": {"u": [float(pu.min()), float(pu.max())], "v": [float(pv.min()), float(pv.max())]}}
        for q in ("headlamp", "indicator"):
            m = np.isin(o, [i for i, x in enumerate(names) if x == f"{s} {q}"])
            r_[q] = {"sites": int(m.sum())} | ({"u": [float(U[m].min()), float(U[m].max())],
                                                 "v": [float(V[m].min()), float(V[m].max())]} if m.any() else {})
            if q == "indicator" and m.any():
                uc = float(np.mean(pu))
                far = (lambda x: x.min()) if U[m].mean() < uc else (lambda x: x.max())
                du = float(far(U[m]) - far(pu))
                mm = C.mm_per_px(cam, float(np.nanmedian(C.project(cam, P[m])[1])))
                r_["indicator outer end (model - photo)"] = {"px": du, "mm": du * mm}
        rec[s] = r_
    return rec


def gasket_records(ctx):
    """Provenance (item 6): the first hit behind (+x) and below (-z) the shell gasket, from the frozen L2.4 origins."""
    rec, names = {}, ctx["names"]
    for (s, k), (i0, n) in (ctx["xmeta"].get("gasket") or {}).items():
        o, P, M = ctx["xobj"][i0:i0 + n], ctx["xpt"][i0:i0 + n], ctx["xmat"][i0:i0 + n]
        rec[f"{s} {k}"] = [{"first_hit": names[j] if j >= 0 else None, "material": ctx["mtab"][m] if m >= 0 else None,
                            "point": None if j < 0 else [round(float(c), 3) for c in p]}
                           for j, p, m in zip(o.tolist(), P, M.tolist())]
    return rec or {"note": "no shell gasket in the frozen base"}


def evaluate_l25(ctx, frozen=None, relabel=0, unsplit_ref=None):
    rows, rec = [], {}
    for fn in (optic_rows, band_rows):
        r_, q = fn(ctx["K"]); rows += r_; rec[fn.__name__] = q
    for fn in (trim_rows, chin_rows, gap_rows, grille_rows):
        r_, q = fn(ctx); rows += r_; rec[fn.__name__] = q
    if unsplit_ref:
        rows += unsplit_rows(ctx, unsplit_ref)
    r_, q = iou_rows(ctx, frozen, relabel); rows += r_; rec["iou_rows"] = q
    r_, q = hold_rows(ctx, frozen); rows += r_; rec["hold_rows"] = q
    rec["contours"] = contour_records(ctx)
    rec["gasket_backing"] = gasket_records(ctx)
    for n in ctx.get("missing", []):
        rows.append(row(f"missing part {n}", 0, "present", False))
    return rows, rec
