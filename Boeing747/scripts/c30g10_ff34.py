"""C30 FINAL-F FF3c / FF4d likeness gates, fast STL-only mode (no Blender, no render).

usage:  python c30g10_ff34.py STL_DIR_OR_RUN OUT_JSON [--no-controls] [--sheet PNG]

Measures on the deskewed ACAP p.28 page (+0.3910 deg CCW, FF7a witness registration, ruled numbers):
  FF3c  plan tailplane LE and TE, |y| 16-55 mm, both halves: two-sided distance median <= 0.50 and p90 <= 0.90 (each edge)
        side tailplane (exposed outline vs the ACAP tailplane loop):           two-sided median <= 0.50
  FF4d  side fin LE and TE (h 10.6-19.0 m):                                   two-sided median <= 0.45 and p90 <= 0.80
        ref2 same-camera fin LE at image rows 150/175/200/225/250:              |model - photo| <= 4 px each
Controls (each must FAIL): FF3 TAIL_DX -2.30 and +0.70 (absolute; the tailplane is translated by (t - TAIL_DX_now) x S);
                           FF4 the run4 fin rows (build/run4 fin), fin chord +9.0 (TE +9.0 mm).
Model edges are exact plane sections of the STL triangles (silhouette extent of the projection); ACAP edges are the
stroke centres of the labelled OUTER strokes (forward-most = LE, aft-most = TE) after grid masking (5x5 opening removes the
dashed grid; long straight vertical/horizontal dimension/grid lines are masked) and robust tracking (labelled curve fit,
3 px outlier rejection). Distances are two-sided point-to-polyline distances in model mm at 1:200.
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.spatial.transform import Rotation as Rot

ROOT = CP.C30_ROOT
PAGE = ROOT / "ref/pages/p028_0.png"
REFD = Path("/Users/stanvasilyev/.copilot/session-state/4f1c09cc-558f-47e7-9537-aceb94ff9c82/files/c19-ref")
RUN4 = ROOT / "build/run4"
CAM_SIDE = RUN4 / "views/cams.json"          # ref2 fitted pinhole (rms 2.93 px = 0.724 mm, declared), fixed input
K = 0.2                                       # model mm -> full-size m
S29 = 1.766575                                # C29 unit -> 1:200 mm
DESKEW = 0.3910                               # deg CCW (PIL rotate, about the page centre)
# FF7a witness registration on the deskewed page (ruled numbers)
REG = dict(side=dict(nose_col=485.0, ground_row=1833.94, s=21.892),
           plan=dict(nose_col=482.5, centre_row=818.5, s=22.0825),
           front=dict(ground_row=2509.23, centre_col=1164.0, s=21.8142))
TAIL_DX_RUN4, TIP_TE_RUN4 = -2.30, 349.2524   # run4 tailplane tip TE x (installed frame) at TAIL_DX -2.30
TOL = dict(tp_med=0.50, tp_p90=0.90, tps_med=0.50, fin_med=0.45, fin_p90=0.80, ref2_px=4.0, cover=0.90)
REF2_ROWS = (150, 175, 200, 225, 250)


# ------------------------------------------------------------------ page
_PAGE = {}


def deskewed(mirror=False):
    key = ("m" if mirror else "n")
    if key not in _PAGE:
        im = Image.open(PAGE).convert("L")
        if mirror:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        d = np.asarray(im.rotate(DESKEW, resample=Image.BICUBIC, fillcolor=255), float)
        _PAGE[key] = d
    return _PAGE[key]


def ink_mask(d):
    """ink < 128, 5x5 opening drops the dashed grid (1-3 px); long straight vertical / horizontal lines (grid, dimension and
    extension lines, >= 140 px straight) are masked."""
    a = d < 128
    o = nd.binary_opening(a, structure=np.ones((5, 5)))
    # straight vertical lines: an opening with a 1 x 140 vertical bar survives only on straight vertical lines
    v = nd.binary_opening(a, structure=np.ones((140, 1)))
    h = nd.binary_opening(a, structure=np.ones((1, 140)))
    lines = nd.binary_dilation(v | h, structure=np.ones((3, 3)))
    return o & ~lines, o, lines


def runs(row, c0, c1):
    seg = row[c0:c1].astype(np.int8)
    dif = np.diff(np.r_[0, seg, 0])
    st = np.nonzero(dif == 1)[0]; en = np.nonzero(dif == -1)[0]
    return [(c0 + s, c0 + e - 1) for s, e in zip(st, en)]


def robust_track(rows, cols, deg=2, tol=3.0):
    rows = np.asarray(rows, float); cols = np.asarray(cols, float)
    ok = np.isfinite(cols)
    if ok.sum() < deg + 3:
        return np.zeros(len(rows), bool)
    for _ in range(6):
        p = np.polyfit(rows[ok], cols[ok], deg)
        res = np.abs(np.polyval(p, rows) - cols)
        ok2 = np.isfinite(cols) & (res <= tol)
        if (ok2 == ok).all():
            break
        ok = ok2
    return ok


def acap_edges(mask, rows, c0, c1, maxw=22, minw=4):
    """per page row: forward-most (LE) and aft-most (TE) stroke centre inside [c0, c1]; rows on a horizontal stroke
    (run wider than maxw) carry no edge; labelled by robust tracking."""
    le = np.full(len(rows), np.nan); te = np.full(len(rows), np.nan); wle = np.full(len(rows), np.nan); wte = wle.copy()
    for i, r in enumerate(rows):
        rr = [q for q in runs(mask[int(r)], c0, c1) if q[1] - q[0] + 1 >= minw]
        if len(rr) < 2:
            continue
        a, b = rr[0], rr[-1]
        if a[1] - a[0] + 1 <= maxw:
            le[i] = (a[0] + a[1]) / 2; wle[i] = a[1] - a[0] + 1
        if b[1] - b[0] + 1 <= maxw:
            te[i] = (b[0] + b[1]) / 2; wte[i] = b[1] - b[0] + 1
    kl, kt = robust_track(rows, le), robust_track(rows, te)
    le[~kl] = np.nan; te[~kt] = np.nan
    return le, te, dict(le_stroke_px=float(np.nanmedian(wle)) if np.isfinite(wle).any() else None,
                        te_stroke_px=float(np.nanmedian(wte)) if np.isfinite(wte).any() else None)


# ------------------------------------------------------------------ model
def load(src, hide=("Stand",)):
    p = Path(src)
    d = p / "stl" if (p / "stl").is_dir() else p
    ms = {}
    for f in sorted(d.glob("*.stl")):
        if f.stem.startswith(hide):
            continue
        ms[f.stem] = trimesh.load(f, process=False)
    return ms, d


def tris(ms, pred):
    T = [m.vertices[m.faces] for k, m in ms.items() if pred(k, m)]
    return np.concatenate(T) if T else np.zeros((0, 3, 3))


def section_extent(T, ax, vals, ox=0, keep=None):
    """exact plane sections T (n,3,3) at coordinate ax = v for v in vals: min/max of coordinate ox over the section points
    (= silhouette extent of the projection along the third axis).  keep(points)->bool mask filters section points."""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    a, b = E[:, 0], E[:, 1]
    lo = np.minimum(a[:, ax], b[:, ax]); hi = np.maximum(a[:, ax], b[:, ax])
    order = np.argsort(lo); lo_s = lo[order]
    mn = np.full(len(vals), np.nan); mx = np.full(len(vals), np.nan)
    for i, v in enumerate(vals):
        j = order[:np.searchsorted(lo_s, v, "right")]
        j = j[(hi[j] >= v) & (hi[j] > lo[j])]
        if not len(j):
            continue
        t = (v - a[j, ax]) / (b[j, ax] - a[j, ax])
        P = a[j] + t[:, None] * (b[j] - a[j])
        if keep is not None:
            P = P[keep(P)]
        if len(P):
            mn[i] = P[:, ox].min(); mx[i] = P[:, ox].max()
    return mn, mx


def frame(ms):
    v = np.vstack([m.vertices for m in ms.values()])
    return float(v[:, 0].min()), float(v[:, 2].min())          # nose x, table z (tyre contact)


def is_tailplane(k, m):
    return k.startswith("Fuselage_Aft") and np.ptp(m.vertices[:, 1]) > 60.0


def tail_dx_now(ms):
    T = tris(ms, is_tailplane)
    return TAIL_DX_RUN4 + (float(T[..., 0].max()) - TIP_TE_RUN4) / S29, float(T[..., 0].max())


# ------------------------------------------------------------------ distances
def seg_dist(P, Q):
    """distance of each point P (n,2) to the polyline Q (m,2)."""
    if len(Q) < 2 or not len(P):
        return np.full(len(P), np.inf)
    A, B = Q[:-1], Q[1:]
    AB = B - A; L2 = (AB ** 2).sum(1); L2[L2 == 0] = 1e-12
    t = np.clip(((P[:, None, :] - A[None]) * AB[None]).sum(2) / L2[None], 0, 1)
    C = A[None] + t[..., None] * AB[None]
    return np.sqrt(((P[:, None, :] - C) ** 2).sum(2)).min(1)


def two_sided(M, A):
    """M, A: (n,2) ordered polylines sampled on the same rows/columns (NaN rows dropped).  Each side is restricted to the
    other side's sampled range, so an edge that is simply longer is not counted as distance (coverage is gated separately)."""
    fm, fa = np.isfinite(M).all(1), np.isfinite(A).all(1)
    if fm.sum() < 3 or fa.sum() < 3:
        return np.array([np.inf])
    im, ia = np.nonzero(fm)[0], np.nonzero(fa)[0]
    Mc = M[fm & (np.arange(len(M)) >= ia.min()) & (np.arange(len(M)) <= ia.max())]
    Ac = A[fa & (np.arange(len(A)) >= im.min()) & (np.arange(len(A)) <= im.max())]
    if len(Mc) < 3 or len(Ac) < 3:
        return np.array([np.inf])
    return np.r_[seg_dist(Mc, Ac), seg_dist(Ac, Mc)]


def stat(d, n_rows, n_both, tol_med, tol_p90=None, cover=TOL["cover"]):
    d = np.asarray(d, float)
    med = float(np.median(d)); p90 = float(np.percentile(d, 90)); cov = n_both / max(n_rows, 1)
    ok = med <= tol_med and (tol_p90 is None or p90 <= tol_p90) and cov >= cover and np.isfinite(med)
    return dict(ok=bool(ok), median_mm=round(med, 3), p90_mm=round(p90, 3), n=int(len(d)), coverage=round(cov, 3))


# ------------------------------------------------------------------ FF3 plan tailplane
def plan_tailplane(ms, mask, dx=0.0, drop=False):
    reg = REG["plan"]; s = K * reg["s"]
    nose, _ = frame(ms)
    T = tris(ms, is_tailplane)
    if drop:
        T = T[:0]
    T = T + np.array([dx, 0, 0])
    out = {}; pts = {}
    for half, sg in (("stbd(+y, page up)", 1), ("port(-y, page down)", -1)):
        r_a, r_b = reg["centre_row"] - sg * 16.0 * s, reg["centre_row"] - sg * 55.0 * s
        rows = np.arange(int(np.ceil(min(r_a, r_b))), int(np.floor(max(r_a, r_b))) + 1)
        y = (reg["centre_row"] - rows) / s
        le_c, te_c, sw = acap_edges(mask, rows, 1700, 2080)
        if len(T):
            mn, mx = section_extent(T, 1, y, 0, keep=lambda P: P[:, 0] > 255.0)
        else:
            mn = mx = np.full(len(y), np.nan)
        xa_le = (le_c - reg["nose_col"]) / s + nose; xa_te = (te_c - reg["nose_col"]) / s + nose
        for edge, xa, xm in (("LE", xa_le, mn), ("TE", xa_te, mx)):
            A = np.c_[xa, np.abs(y)]; M = np.c_[xm, np.abs(y)]
            both = np.isfinite(xa) & np.isfinite(xm)
            d = two_sided(M, A) if both.any() else np.array([np.inf])
            # coverage = rows where the ACAP edge is labelled AND the model has an edge
            out[f"{half} {edge}"] = dict(d=d, n_rows=int(np.isfinite(xa).sum()), n_both=int(both.sum()),
                                         dx_signed_median=round(float(np.nanmedian(xm - xa)), 3) if both.any() else None,
                                         acap_rows=int(np.isfinite(xa).sum()), rows=len(rows), stroke=sw)
            pts[f"{half} {edge}"] = (rows, xa, xm, y)
    res = {}
    for edge in ("LE", "TE"):
        d = np.r_[out[f"stbd(+y, page up) {edge}"]["d"], out[f"port(-y, page down) {edge}"]["d"]]
        nr = sum(out[k]["n_rows"] for k in out if k.endswith(edge)); nb = sum(out[k]["n_both"] for k in out if k.endswith(edge))
        res[edge] = stat(d, nr, nb, TOL["tp_med"], TOL["tp_p90"])
        res[edge]["signed_dx_model_minus_acap_mm"] = {k.split(" ")[0]: out[k]["dx_signed_median"] for k in out if k.endswith(edge)}
        res[edge]["acap_rows_labelled"] = {k.split(" ")[0]: f"{out[k]['acap_rows']}/{out[k]['rows']}" for k in out if k.endswith(edge)}
        res[edge]["stroke_px"] = {k.split(" ")[0]: out[k]["stroke"] for k in out if k.endswith(edge)}
    return res, pts


# ------------------------------------------------------------------ FF4 side fin
def side_fin(ms, mask, te_extra=0.0, fin_ms=None):
    reg = REG["side"]; s = K * reg["s"]
    nose, table = frame(ms)
    src = fin_ms if fin_ms is not None else ms
    T = tris(src, lambda k, m: k.startswith("Fuselage_Aft"))
    rows = np.arange(int(np.ceil(reg["ground_row"] - 19.0 / K * s)), int(np.floor(reg["ground_row"] - 10.6 / K * s)) + 1)
    zrel = (reg["ground_row"] - rows) / s
    le_c, te_c, sw = acap_edges(mask, rows, 1640, 2060)
    mn, mx = section_extent(T, 2, zrel + table, 0, keep=lambda P: np.abs(P[:, 1]) < 6.0)
    mx = mx + te_extra
    res = {}; pts = {}
    for edge, cc, xm in (("LE", le_c, mn), ("TE", te_c, mx)):
        xa = (cc - reg["nose_col"]) / s + nose
        both = np.isfinite(xa) & np.isfinite(xm)
        d = two_sided(np.c_[xm, zrel], np.c_[xa, zrel])
        res[edge] = stat(d, int(np.isfinite(xa).sum()), int(both.sum()), TOL["fin_med"], TOL["fin_p90"])
        res[edge]["signed_dx_model_minus_acap_mm"] = round(float(np.nanmedian(xm - xa)), 3) if both.any() else None
        hh = np.array([12.0, 15.0, 18.0]); idx = [int(np.argmin(np.abs(zrel * K - h))) for h in hh]
        res[edge]["dx_at_h_12_15_18m"] = [round(float(xm[i] - xa[i]), 3) if np.isfinite(xm[i] - xa[i]) else None for i in idx]
        res[edge]["acap_rows_labelled"] = f"{int(np.isfinite(xa).sum())}/{len(rows)}"
        res[edge]["stroke_px"] = sw[f"{edge.lower()}_stroke_px"]
        pts[edge] = (rows, xa, xm, zrel)
    return res, pts


# ------------------------------------------------------------------ FF3 side tailplane
SIDE_TP_WIN = (1770, 1950, 1600, 1675)          # deskewed page cols/rows: ACAP side tailplane loop from the exposed root LE to the start of the TE rise (beyond col 1950 the loop merges with the tail-cone contour and datum strokes, so stroke labels are ambiguous; tip x is gated by the plan view)


def side_tailplane(ms, mask, dx=0.0, drop=False):
    """exposed tailplane outline in the side view vs the ACAP tailplane loop (labelled per page column):
      lower outer stroke = root chord bottom + TE rising to the tip TE  (lowest stroke in the window);
      upper outer stroke = LE from the root LE to the tip                 (next stroke above it, within 30 px, straight-line track).
    Model: min / max z of the tailplane section at each x, for |y| > 9 (outside the tail-cone body)."""
    reg = REG["side"]; s = K * reg["s"]
    nose, table = frame(ms)
    T = tris(ms, is_tailplane) + np.array([dx, 0, 0])
    if drop:
        T = T[:0]
    c0, c1, r0, r1 = SIDE_TP_WIN
    cols = np.arange(c0, c1 + 1)
    x = (cols - reg["nose_col"]) / s + nose
    lo = np.full(len(cols), np.nan); up = lo.copy()
    for i, c in enumerate(cols):
        rr = [q for q in runs(mask[r0:r1, c], 0, r1 - r0) if q[1] - q[0] + 1 >= 4]
        if rr and rr[-1][1] - rr[-1][0] + 1 <= 22:
            lo[i] = r0 + (rr[-1][0] + rr[-1][1]) / 2
            if len(rr) >= 2 and rr[-2][1] - rr[-2][0] + 1 <= 22 and lo[i] - (r0 + (rr[-2][0] + rr[-2][1]) / 2) <= 30:
                up[i] = r0 + (rr[-2][0] + rr[-2][1]) / 2
    ok = robust_track(cols, lo, deg=2, tol=3.0); lo[~ok] = np.nan
    ok = robust_track(cols, up, deg=1, tol=3.0); up[~ok] = np.nan
    if len(T):
        zmn, zmx = section_extent(T, 0, x, 2, keep=lambda P: np.abs(P[:, 1]) > 9.0)
    else:
        zmn = zmx = np.full(len(x), np.nan)
    res = {}; d_all = []; nr = nb = 0
    for nm, acap, zmod in (("lower", lo, zmn - table), ("upper", up, zmx - table)):
        za = (reg["ground_row"] - acap) / s
        both = np.isfinite(za) & np.isfinite(zmod)
        d = two_sided(np.c_[x, zmod], np.c_[x, za])
        d_all.append(d); nr += int(np.isfinite(za).sum()); nb += int(both.sum())
        res[nm] = dict(median_mm=round(float(np.median(d)), 3), signed_dz=round(float(np.nanmedian(zmod - za)), 3) if both.any() else None,
                       acap_cols_labelled=f"{int(np.isfinite(za).sum())}/{len(cols)}")
    r = stat(np.concatenate(d_all), nr, nb, TOL["tps_med"], None)
    r["signed_dz_model_minus_acap_mm"] = {k: v["signed_dz"] for k, v in res.items()}
    r["strokes"] = res
    return r, (cols, lo, up, zmn - table, zmx - table)


# ------------------------------------------------------------------ FF4 ref2 same-camera fin LE
def _proj(c, X):
    p = np.r_[c["f"], Rot.from_matrix(np.array(c["R"])).as_rotvec(), c["t"]]
    R = Rot.from_rotvec(p[1:4]).as_matrix(); C = X @ R.T + p[4:7]
    return np.c_[p[0] * C[:, 0] / C[:, 2] + c["W"] / 2, p[0] * C[:, 1] / C[:, 2] + c["H"] / 2]


def photo_fin_le(rows=REF2_ROWS):
    """ref2: white fin -> sky step, strongest negative luminance gradient within +-12 px of the labelled LE line
    (c = 166 + 0.70 (r - 150)), parabolic sub-pixel; pixel-index frame (as the camera landmarks)."""
    a = np.asarray(Image.open(REFD / "ref2.png").convert("RGB"), float)
    L = a @ np.array([0.299, 0.587, 0.114])
    out = {}
    for r in rows:
        g0 = 166 + 0.70 * (r - 150)
        ln = L[r - 1:r + 2].mean(0)
        g = np.r_[0, ln[2:] - ln[:-2], 0] / 2
        c = np.arange(int(g0 - 12), int(g0 + 13))
        k = c[np.argmin(g[c])]
        y0, y1, y2 = g[k - 1], g[k], g[k + 1]
        den = y0 - 2 * y1 + y2
        out[r] = float(k + (0.5 * (y0 - y2) / den if den != 0 else 0.0))
    return out


def model_fin_le_ref2(ms, rows=REF2_ROWS, fin_ms=None):
    cam = next(c for c in json.loads(CAM_SIDE.read_text()) if c["name"] == "side")
    src = fin_ms if fin_ms is not None else ms
    T = tris(src, lambda k, m: k.startswith("Fuselage_Aft"))
    T = T[T[..., 2].max(1) > 47.0]                       # fin + dorsal (anything that can reach image rows 140-260)
    U = _proj(cam, T.reshape(-1, 3)).reshape(-1, 3, 2)
    E = np.concatenate([U[:, [0, 1]], U[:, [1, 2]], U[:, [2, 0]]])
    a, b = E[:, 0], E[:, 1]
    out = {}
    for r in rows:
        v = float(r)
        m = ((a[:, 1] - v) * (b[:, 1] - v) <= 0) & (a[:, 1] != b[:, 1])
        t = (v - a[m, 1]) / (b[m, 1] - a[m, 1]); u = a[m, 0] + t * (b[m, 0] - a[m, 0])
        u = u[u < 450]
        out[r] = float(u.max()) if len(u) else float("nan")
    return out


def ref2_fin(ms, fin_ms=None):
    ph = photo_fin_le(); md = model_fin_le_ref2(ms, fin_ms=fin_ms)
    dd = {r: round(md[r] - ph[r], 2) for r in REF2_ROWS}
    ok = all(np.isfinite(v) and abs(v) <= TOL["ref2_px"] for v in dd.values())
    return dict(ok=bool(ok), delta_px=dd, model_u={r: round(md[r], 2) for r in REF2_ROWS}, photo_u={r: round(ph[r], 2) for r in REF2_ROWS},
                max_abs_px=round(float(np.nanmax(np.abs(list(dd.values())))), 2))


# ------------------------------------------------------------------ evaluation
def evaluate(ms, mask, *, tp_dx=0.0, tp_drop=False, te_extra=0.0, fin_ms=None):
    pt, ppts = plan_tailplane(ms, mask, dx=tp_dx, drop=tp_drop)
    st, spts = side_tailplane(ms, mask, dx=tp_dx, drop=tp_drop)
    sf, fpts = side_fin(ms, mask, te_extra=te_extra, fin_ms=fin_ms)
    rf = ref2_fin(ms, fin_ms=fin_ms) if te_extra == 0.0 else None
    return dict(plan_tailplane=pt, side_tailplane=st, side_fin=sf, ref2_fin_le=rf), (ppts, spts, fpts)


def gate_lines(R, tag=""):
    L = []
    pt, st, sf, rf = R["plan_tailplane"], R["side_tailplane"], R["side_fin"], R["ref2_fin_le"]
    for e in ("LE", "TE"):
        v = pt[e]
        L.append((f"FF3c plan tailplane {e} |y| 16-55 (deskewed ACAP, two-sided) median <= 0.50, p90 <= 0.90{tag}", v["ok"],
                  f"median {v['median_mm']} p90 {v['p90_mm']} cover {v['coverage']} n {v['n']} signed dx {v['signed_dx_model_minus_acap_mm']}"))
    L.append((f"FF3c side tailplane (deskewed ACAP, two-sided) median <= 0.50{tag}", st["ok"],
              f"median {st['median_mm']} p90 {st['p90_mm']} cover {st['coverage']} signed dz {st['signed_dz_model_minus_acap_mm']}"))
    for e in ("LE", "TE"):
        v = sf[e]
        L.append((f"FF4d side fin {e} h 10.6-19.0 m (deskewed ACAP, two-sided) median <= 0.45, p90 <= 0.80{tag}", v["ok"],
                  f"median {v['median_mm']} p90 {v['p90_mm']} cover {v['coverage']} signed dx {v['signed_dx_model_minus_acap_mm']} at 12/15/18 m {v['dx_at_h_12_15_18m']}"))
    if rf is not None:
        L.append((f"FF4d ref2 same-camera fin LE rows 150/175/200/225/250 |d| <= 4 px{tag}", rf["ok"], f"d px {rf['delta_px']}"))
    return L


def overlay_png(path, ppts, spts, fpts):
    d = deskewed(); im = Image.fromarray(d.astype(np.uint8)).convert("RGB")
    dr = ImageDraw.Draw(im)
    s = K * REG["plan"]["s"]
    for k, (rows, xa, xm, y) in ppts.items():
        for r, a, m in zip(rows, xa, xm):
            if np.isfinite(a):
                c = (a - 0) * s + REG["plan"]["nose_col"]; dr.point((c, r), fill=(0, 160, 0))
            if np.isfinite(m):
                c = m * s + REG["plan"]["nose_col"]; dr.point((c, r), fill=(220, 0, 0))
    s2 = K * REG["side"]["s"]
    for k, (rows, xa, xm, z) in fpts.items():
        for r, a, m in zip(rows, xa, xm):
            if np.isfinite(a):
                dr.point((a * s2 + REG["side"]["nose_col"], r), fill=(0, 160, 0))
            if np.isfinite(m):
                dr.point((m * s2 + REG["side"]["nose_col"], r), fill=(220, 0, 0))
    cols, lo, up, zlo, zhi = spts
    for c, a, b, m, n in zip(cols, lo, up, zlo, zhi):
        for q in (a, b):
            if np.isfinite(q):
                dr.point((c, q), fill=(0, 160, 0))
        for q in (m, n):
            if np.isfinite(q):
                dr.point((c, REG["side"]["ground_row"] - q * s2), fill=(220, 0, 0))
    tiles = [im.crop((1700, 520, 2100, 1120)), im.crop((1600, 1380, 2100, 1700))]
    W = sum(t.width for t in tiles); H = max(t.height for t in tiles)
    sh = Image.new("RGB", (W, H + 16), "white"); x0 = 0
    for t in tiles:
        sh.paste(t, (x0, 16)); x0 += t.width
    ImageDraw.Draw(sh).text((4, 2), "FF3/FF4: deskewed ACAP p.28 (grey), labelled ACAP outer-stroke centres (green), model section edges (red)",
                            fill=(0, 0, 0))
    sh.save(path)


def main(argv):
    src, outp = argv[0], Path(argv[1])
    controls = "--no-controls" not in argv
    sheet = argv[argv.index("--sheet") + 1] if "--sheet" in argv else None
    ms, sdir = load(src)
    mask = ink_mask(deskewed())[0]
    tdx, tip = tail_dx_now(ms)
    R, pts = evaluate(ms, mask)
    lines = []
    for nm, ok, val in gate_lines(R):
        lines.append(f"GATE {nm}: {'PASS' if ok else 'FAIL'} ({val})")
    C = {}
    if controls:
        def ctl(nm, ok, val):
            lines.append(f"CONTROL {nm}: " + ("FAIL (as required) - NEGATIVE CONTROL OK" if not ok else "PASSED - CONTROL BROKEN") + f" ({val})")
            C[nm] = dict(gate_passed=bool(ok), value=val)
        for t in (-2.30, 0.70):
            sh = (t - tdx) * S29
            Rc, _ = evaluate(ms, mask, tp_dx=sh)
            ptc, stc = Rc["plan_tailplane"], Rc["side_tailplane"]
            ok = ptc["LE"]["ok"] and ptc["TE"]["ok"] and stc["ok"]
            ctl(f"FF3 TAIL_DX {t:+.2f} (tailplane x {sh:+.3f} mm) -> FF3c plan LE/TE + side tailplane", ok,
                f"plan LE {ptc['LE']['median_mm']}/{ptc['LE']['p90_mm']} TE {ptc['TE']['median_mm']}/{ptc['TE']['p90_mm']} side {stc['median_mm']}")
        Rc, _ = evaluate(ms, mask, tp_drop=True)
        ptc = Rc["plan_tailplane"]
        ctl("FF7g tail edge removed (tailplane deleted) -> FF3c coverage", ptc["LE"]["ok"] and ptc["TE"]["ok"],
            f"coverage LE {ptc['LE']['coverage']} TE {ptc['TE']['coverage']}")
        r4, _ = load(RUN4)
        Rc, _ = evaluate(ms, mask, fin_ms=r4)
        sfc, rfc = Rc["side_fin"], Rc["ref2_fin_le"]
        ctl("FF4 run4 fin rows -> FF4d side fin LE/TE", sfc["LE"]["ok"] and sfc["TE"]["ok"],
            f"LE {sfc['LE']['median_mm']}/{sfc['LE']['p90_mm']} TE {sfc['TE']['median_mm']}/{sfc['TE']['p90_mm']}")
        ctl("FF4 run4 fin rows -> FF4d ref2 fin LE", rfc["ok"], f"d px {rfc['delta_px']}")
        Rc, _ = evaluate(ms, mask, te_extra=9.0)
        sfc = Rc["side_fin"]
        ctl("FF4/FF7g fin chord +9.0 (TE +9.0 mm) -> FF4d side fin LE/TE", sfc["LE"]["ok"] and sfc["TE"]["ok"],
            f"LE {sfc['LE']['median_mm']}/{sfc['LE']['p90_mm']} TE {sfc['TE']['median_mm']}/{sfc['TE']['p90_mm']}")
    Ri, _ = evaluate(ms, mask, tp_dx=(-0.80 - tdx) * S29)
    lines.append(f"INFO FF3 tailplane translated to TAIL_DX -0.80 (x {(-0.80 - tdx) * S29:+.3f} mm, tip z unchanged): plan LE "
                 f"{Ri['plan_tailplane']['LE']['median_mm']}/{Ri['plan_tailplane']['LE']['p90_mm']} TE {Ri['plan_tailplane']['TE']['median_mm']}/"
                 f"{Ri['plan_tailplane']['TE']['p90_mm']} side {Ri['side_tailplane']['median_mm']} (info only, not a gate)")
    for ln in lines:
        print(ln)
    gates_ok = all(ok for _, ok, _ in gate_lines(R))
    ctl_ok = all(not v["gate_passed"] for v in C.values())
    out = dict(src=str(sdir), tail_dx_estimated=round(tdx, 4), tailplane_tip_te_x=round(tip, 4),
               registration=REG, deskew_deg_ccw=DESKEW, tolerances=TOL,
               stl_sha256={k: hashlib.sha256(Path(sdir / (k + ".stl")).read_bytes()).hexdigest() for k in ms if k.startswith("Fuselage_Aft")},
               results=json.loads(json.dumps(R, default=lambda o: None if isinstance(o, np.ndarray) else str(o))),
               controls=C, lines=lines, all_gates_pass=bool(gates_ok), all_controls_fail=bool(ctl_ok))
    for k in ("plan_tailplane",):
        for e in ("LE", "TE"):
            out["results"][k][e].pop("d", None)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(out, indent=1, default=str))
    if sheet:
        overlay_png(sheet, *pts)
    print(f"FF34 SUMMARY: gates {'ALL PASS' if gates_ok else 'FAIL'}; controls {'ALL FAIL (NEGATIVE CONTROL OK)' if ctl_ok else 'BROKEN'}; "
          f"TAIL_DX est {tdx:+.3f} (tip TE {tip:.3f}); json {outp}")
    return 0 if gates_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
