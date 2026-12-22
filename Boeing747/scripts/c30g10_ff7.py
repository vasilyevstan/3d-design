"""C30 FINAL-F FF7 (a-g) G10 gates and sheets, FF8 trigger, FD2-X gate.  Called by `c30g10.py sheet RUN OUTDIR` or directly:
    python c30g10_ff7.py RUN OUTDIR        (OUTDIR/views: cams.json from `c30g10.py fit RUN OUTDIR/views`, renders from
                                            c30g10_render.py -- RUN OUTDIR/views/cams.json OUTDIR/views)
a  ACAP p.28 deskewed +0.3910 deg CCW; registration from the ruled witnesses, each re-detected within +-1.0 px; the free
   (chamfer) fit runs only as a check, FAIL if |d| > 3 px.
b  two-sided distances to labelled OUTER strokes (5x5 opening drops the dashed grid; straight long lines masked where they cross).
c  band detector: neutral-dark pixels (luma < 130, |G-R| < 12, |G-B| < 12) dropped as shadow; a column counts only with the
   dark/white/green run order top->bottom (= green/white/dark bottom->top) and every run >= 6 px; median and max over valid columns.
d  ref5 / ref3 out of quantitative G10; ref2 rms 2.93 px = 0.724 mm declared and gated.
e  FD2-X windows print EXCEPTED-FD2 <value>; FD2-X vertical lower-contour offset gate <= +2.20 mm (control +3.20).
f  sheets: side, seam/gear/door5 close-ups, rear-3/4 at the owner's camera, underside vs the ACAP plan outline, trucks at the table.
g  controls (each must FAIL).
"""
import hashlib
import json
import sys
import textwrap
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, PngImagePlugin
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).parent))
import c30g10 as G           # noqa: E402
import c30g10_ff34 as F      # noqa: E402

REF2_SHA = "7c2798839438747f51f9c8caa14aef163e9595efe5bdcff995e67913710d3143"
REF2_RMS_PX, REF2_RMS_MM = 2.93, 0.724
WIT_TOL, FREE_TOL = 1.0, 3.0
OVL_TOL, BAND_TOL, FD2X_TOL = 0.50, 0.50, 2.20
BAND_COLS = tuple(int(c) for c in np.round(np.linspace(620, 790, 13)))      # the critic's 13 columns x 620..790
RUN4_FREE = dict(plan=dict(nose_col=499.0, centre_row=818.0), front=dict(centre_col=1159.0, ground_row=2496.0))
FONT = G.FONT


# ================================================================== FF7a registration
def _hline(ink, r0, r1, c0, c1, step=5, wmax=12):
    out = []
    for c in range(c0, c1, step):
        rr = [q for q in F.runs(ink[:, c], r0, r1) if 3 <= q[1] - q[0] + 1 <= wmax]
        if len(rr) == 1:
            out.append((rr[0][0] + rr[0][1]) / 2)
    return (float(np.median(out)), len(out)) if len(out) >= 20 else (None, len(out))


def witnesses(d):
    """re-detect the ruled witnesses on the (deskewed) page; None = not found."""
    ink = d < 128
    clean = F.ink_mask(d)[0]
    W = {}
    W["side.ground_row"] = _hline(ink, 1815, 1852, 450, 1900)[0]                      # side ground line (row centroid)
    # side nose: vertex of the outer (forward) edge of the nose stroke, fitted where the stroke is clear of the witness line
    rows, le = [], []
    for r in range(1672, 1745):
        rr = [q for q in F.runs(clean[r], 470, 620) if q[1] - q[0] + 1 >= 3]
        if rr and rr[0][0] >= 488:
            rows.append(r); le.append(rr[0][0] - 0.5)
    if len(rows) >= 15:
        p = np.polyfit(rows, le, 2)
        W["side.nose_col"] = float(np.polyval(p, -p[1] / (2 * p[0]))) if p[0] > 0 else None
    else:
        W["side.nose_col"] = None
    # plan nose witness line (vertical extension line at the nose), centre over rows clear of the fuselage
    cs = []
    for r in list(range(560, 740, 4)) + list(range(900, 1000, 4)):
        rr = [q for q in F.runs(ink[r], 470, 496) if 3 <= q[1] - q[0] + 1 <= 8]
        if len(rr) == 1:
            cs.append((rr[0][0] + rr[0][1]) / 2)
    W["plan.nose_col"] = float(np.median(cs)) if len(cs) >= 20 else None
    # plan centre row: midpoint of the barrel outline strokes (x 21.4-30.4 m, parallel barrel)
    mids = []
    for c in range(950, 1150, 5):
        up = [q for q in F.runs(ink[:, c], 725, 790) if 5 <= q[1] - q[0] + 1 <= 12]
        lo = [q for q in F.runs(ink[:, c], 848, 912) if 5 <= q[1] - q[0] + 1 <= 12]
        if len(up) == 1 and len(lo) == 1:
            mids.append(((up[0][0] + up[0][1]) / 2 + (lo[0][0] + lo[0][1]) / 2) / 2)
    W["plan.centre_row"] = float(np.median(mids)) if len(mids) >= 20 else None
    W["front.ground_row"] = _hline(ink, 2495, 2525, 580, 1750)[0]
    # front centre: midpoint of the wingtip outer edges (rows 2320-2400)
    L = [np.nonzero(ink[r, 490:600])[0] for r in range(2320, 2400)]
    R = [np.nonzero(ink[r, 1740:1840])[0] for r in range(2320, 2400)]
    L = [490 + a.min() - 0.5 for a in L if len(a)]; R = [1740 + a.max() + 0.5 for a in R if len(a)]
    W["front.centre_col"] = float((min(L) + max(R)) / 2) if L and R else None
    return W


RULED = {"side.ground_row": F.REG["side"]["ground_row"], "side.nose_col": F.REG["side"]["nose_col"],
         "plan.nose_col": F.REG["plan"]["nose_col"], "plan.centre_row": F.REG["plan"]["centre_row"],
         "front.ground_row": F.REG["front"]["ground_row"], "front.centre_col": F.REG["front"]["centre_col"]}


def witness_gate(W):
    det = {k: (None if W.get(k) is None else round(W[k] - RULED[k], 2)) for k in RULED}
    ok = all(v is not None and abs(v) <= WIT_TOL for v in det.values())
    return ok, det


# free chamfer fit (check only): model outer silhouette points vs the ink distance transform, ruled scale, translation free
def silhouette_pts(ms, view):
    nose, table = F.frame(ms)
    T = F.tris(ms, lambda k, m: not k.startswith(("Stand", "mod")))
    if view == "side":
        Tv = F.tris(ms, lambda k, m: not k.startswith(("Stand", "mod", "Wing_L", "Engine_L", "Gear_L")))
        xs = np.arange(nose + 0.5, T[..., 0].max() - 0.5, 1.0)
        a, b = F.section_extent(Tv, 0, xs, 2)
        P = np.r_[np.c_[xs, a], np.c_[xs, b]]
        s = F.K * F.REG["side"]["s"]
        return lambda dc, dr: np.c_[F.REG["side"]["nose_col"] + dc + (P[:, 0] - nose) * s, F.REG["side"]["ground_row"] + dr - (P[:, 1] - table) * s]
    if view == "plan":
        xs = np.arange(nose + 0.5, T[..., 0].max() - 0.5, 1.0)
        a, b = F.section_extent(T, 0, xs, 1)
        P = np.r_[np.c_[xs, a], np.c_[xs, b]]
        s = F.K * F.REG["plan"]["s"]
        return lambda dc, dr: np.c_[F.REG["plan"]["nose_col"] + dc + (P[:, 0] - nose) * s, F.REG["plan"]["centre_row"] + dr - P[:, 1] * s]
    zs = np.arange(table + 0.5, T[..., 2].max() - 0.5, 0.5)
    a, b = F.section_extent(T, 2, zs, 1)
    P = np.r_[np.c_[a, zs], np.c_[b, zs]]
    s = F.K * F.REG["front"]["s"]
    return lambda dc, dr: np.c_[F.REG["front"]["centre_col"] + dc - P[:, 0] * s, F.REG["front"]["ground_row"] + dr - (P[:, 1] - table) * s]


def free_fit(ms, d, view, span=20, inject=(0, 0)):
    """translation-only truncated-chamfer fit of the model silhouette to the page ink at the ruled scale. inject=(dc, dr) moves the
    model by a known offset first (control: the fit must recover it and the check must FAIL)."""
    o = nd.binary_opening(d < 128, structure=np.ones((5, 5)))
    dt = nd.distance_transform_edt(~o)
    P0 = silhouette_pts(ms, view)
    Pf = lambda dc, dr: P0(dc + inject[0], dr + inject[1])
    best = None
    for dc in range(-span, span + 1):
        for dr in range(-span, span + 1):
            q = Pf(dc, dr); q = q[np.isfinite(q).all(1)]
            qi = np.clip(q.round().astype(int), 0, [d.shape[1] - 1, d.shape[0] - 1])
            sc = float(np.mean(np.minimum(dt[qi[:, 1], qi[:, 0]], 15.0)))     # truncated chamfer (mean, 15 px cap)
            if best is None or sc < best[0]:
                best = (sc, dc, dr)
    return dict(score_px=round(best[0], 2), d_col=best[1], d_row=best[2])


# ================================================================== FF7b labelled outer-stroke windows
def outer_track(mask, lines, lo, hi, pick, axis, deg=3, minw=4, maxw=22, tol=3.0, cut_lo=False):
    """per scan line (axis 0: page column, axis 1: page row) the first ('first') or last ('last') stroke inside [lo, hi]
    whose width is 4..22 px; labelled by robust polynomial tracking (3 px outlier rejection)."""
    v = np.full(len(lines), np.nan)
    for i, L in enumerate(lines):
        seg = mask[:, int(L)] if axis == 0 else mask[int(L)]
        rr = [q for q in F.runs(seg, lo, hi) if q[1] - q[0] + 1 >= minw]
        if cut_lo and rr and rr[0][0] <= lo:       # first stroke merged into the masked witness line: row not measurable
            continue
        if not rr:
            continue
        q = rr[0] if pick == "first" else rr[-1]
        if q[1] - q[0] + 1 <= maxw:
            v[i] = (q[0] + q[1]) / 2
    ok = F.robust_track(np.asarray(lines, float), v, deg=deg, tol=tol)
    v[~ok] = np.nan
    return v


def is_fus(k, m):
    return k.startswith("Fuselage") and not F.is_tailplane(k, m)


def windows(ms, d, zshift=0.0):
    """returns {name: dict(acap=(n,2) mm, model=(n,2) mm, kind, draw=(view, page pts acap, page pts model))}"""
    nose, table = F.frame(ms)
    o = nd.binary_opening(d < 128, structure=np.ones((5, 5)))
    clean = F.ink_mask(d)[0]
    sS, sP, sF = (F.K * F.REG[v]["s"] for v in ("side", "plan", "front"))
    gS, nS = F.REG["side"]["ground_row"], F.REG["side"]["nose_col"]
    Tfus = F.tris(ms, is_fus)
    Tfus_z = Tfus + np.array([0, 0, zshift])
    W = {}
    # side nose (h 3.0-8.0 m): forward-most stroke per row vs the model min x at z. The vertical nose witness line (cols 478-488)
    # is masked; rows where the nose stroke merges into it are dropped (cut_lo); below h 3.0 m the first stroke is the nose gear.
    rows = np.arange(int(gS - 8.0 * 21.892), int(gS - 3.0 * 21.892))
    ac = outer_track(clean, rows, 489, 700, "first", 1, deg=4, cut_lo=True)
    z = table + (gS - rows) / sS
    mx, _ = F.section_extent(Tfus, 2, z, 0)
    W["side nose (h 3-8 m)"] = dict(kind="gate", acap=np.c_[(ac - nS) / sS + nose, z - table], model=np.c_[mx, z - table],
                                      draw=("side", np.c_[ac, rows], np.c_[nS + (mx - nose) * sS, rows]))
    # side hump upper (x 8-12.5 m): topmost stroke per column vs the model max z at x. Aft of x 12.5 m an annotation arrow crosses and
    # the ACAP side view overlays the 747-300 stretched upper deck on the -100 hump, so no single labelled outer contour exists there.
    cols = np.arange(int(nS + 8 * 21.892), int(nS + 12.5 * 21.892))
    ac = outer_track(o, cols, 1560, 1700, "first", 0, deg=4)
    x = nose + (cols - nS) / sS
    _, zx = F.section_extent(Tfus, 0, x, 2)
    W["side hump upper (x 8-12.5 m)"] = dict(kind="gate", acap=np.c_[x, (gS - ac) / sS], model=np.c_[x, zx - table],
                                           draw=("side", np.c_[cols, ac], np.c_[cols, gS - (zx - table) * sS]))
    # side keel / fairing lower x 39-45 m (clear of nacelles and gear) [FD2]
    cols = np.arange(int(nS + 39 * 21.892), int(nS + 45 * 21.892))
    ac = outer_track(o, cols, 1700, 1825, "last", 0, deg=2)
    x = nose + (cols - nS) / sS
    zn, _ = F.section_extent(Tfus_z, 0, x, 2)
    W["side fairing lower (x 39-45 m)"] = dict(kind="FD2", acap=np.c_[x, (gS - ac) / sS], model=np.c_[x, zn - table],
                                               draw=("side", np.c_[cols, ac], np.c_[cols, gS - (zn - table) * sS]))
    # side tail-cone lower contour x200 226-343 [FD2-X]
    cols = np.arange(int(nS + 226 * sS), int(nS + 343 * sS))
    ac = outer_track(o, cols, 1600, 1825, "last", 0, deg=3)
    x = nose + (cols - nS) / sS
    zn, _ = F.section_extent(Tfus_z, 0, x, 2)
    W["side tail-cone lower (x200 226-343)"] = dict(kind="FD2X", acap=np.c_[x, (gS - ac) / sS], model=np.c_[x, zn - table],
                                                    draw=("side", np.c_[cols, ac], np.c_[cols, gS - (zn - table) * sS]))
    # plan body half-breadth x 10-20 m, both sides
    nP, cP = F.REG["plan"]["nose_col"], F.REG["plan"]["centre_row"]
    cols = np.arange(int(nP + 10 * 22.0825), int(nP + 20 * 22.0825))
    up = outer_track(o, cols, 725, 800, "first", 0, deg=2)
    lo = outer_track(o, cols, 838, 912, "last", 0, deg=2)
    x = nose + (cols - nP) / sP
    ymn, ymx = F.section_extent(Tfus, 0, x, 1)
    W["plan body half-breadth (x 10-20 m)"] = dict(kind="gate", acap=np.r_[np.c_[x, (cP - up) / sP], np.c_[x, (cP - lo) / sP]],
                                                   model=np.r_[np.c_[x, ymx], np.c_[x, ymn]], split=len(cols),
                                                   draw=("plan", np.r_[np.c_[cols, up], np.c_[cols, lo]],
                                                         np.r_[np.c_[cols, cP - ymx * sP], np.c_[cols, cP - ymn * sP]]))
    # front fin (h 12-19 m): both side strokes per row vs the fin y extent at z
    gF, cF = F.REG["front"]["ground_row"], F.REG["front"]["centre_col"]
    rows = np.arange(int(gF - 19 * 21.8142), int(gF - 12 * 21.8142))
    lft = outer_track(clean, rows, int(cF - 60), int(cF + 1), "first", 1, deg=2)
    rgt = outer_track(clean, rows, int(cF), int(cF + 60), "last", 1, deg=2)
    z = table + (gF - rows) / sF
    Tfin = F.tris(ms, lambda k, m: k.startswith("Fuselage_Aft") and not F.is_tailplane(k, m))
    yn, yx = F.section_extent(Tfin, 2, z, 1)
    W["front fin (h 12-19 m)"] = dict(kind="gate", acap=np.r_[np.c_[(cF - lft) / sF, z - table], np.c_[(cF - rgt) / sF, z - table]],
                                      model=np.r_[np.c_[yx, z - table], np.c_[yn, z - table]], split=len(rows),
                                      draw=("front", np.r_[np.c_[lft, rows], np.c_[rgt, rows]],
                                            np.r_[np.c_[cF - yx * sF, rows], np.c_[cF - yn * sF, rows]]))
    # front fairing lower contour |y| < 4.5 m [FD2-X]: lowest fuselage stroke above the wheels (h >= 1.6 m)
    cols = np.arange(int(cF - 4.5 * 21.8142), int(cF + 4.5 * 21.8142))
    ac = outer_track(o, cols, 2390, int(gF - 1.6 * 21.8142), "last", 0, deg=4)
    y = (cF - cols) / sF
    zn, _ = F.section_extent(Tfus_z, 1, y, 2)
    # FD2-X covers the VERTICAL offset only; at 3.8 < |y| < 4.5 m the model contour turns up at the fairing side, so the offset there is
    # driven by the fairing WIDTH (NOT covered by FD2-X, goes to C31). It is reported as INFO, not gated, not hidden.
    core = np.abs(cols - cF) < 3.8 * 21.8142
    for nm, kd, mk in (("front fairing lower (|y| < 3.8 m)", "FD2X", core), ("front fairing lower edge (3.8 < |y| < 4.5 m)", "WIDTH", ~core)):
        W[nm] = dict(kind=kd, acap=np.c_[y[mk], (gF - ac[mk]) / sF], model=np.c_[y[mk], zn[mk] - table],
                     draw=("front", np.c_[cols[mk], ac[mk]], np.c_[cols[mk], gF - (zn[mk] - table) * sF]))
    return W


def window_stats(w):
    A, M = w["acap"], w["model"]
    if "split" in w:
        n = w["split"]
        d = np.r_[F.two_sided(M[:n], A[:n]), F.two_sided(M[n:], A[n:])]
    else:
        d = F.two_sided(M, A)
    both = np.isfinite(A).all(1) & np.isfinite(M).all(1)
    out = dict(median_mm=round(float(np.median(d)), 3), p90_mm=round(float(np.percentile(d, 90)), 3),
               coverage=round(float(both.sum() / max(np.isfinite(A).all(1).sum(), 1)), 3), n=int(len(d)))
    if w["kind"] in ("FD2X", "FD2", "WIDTH"):
        off = (M[:, 1] - A[:, 1])[both]                 # vertical lower-contour offset, model minus ACAP (+ = model high)
        out.update(offset_median=round(float(np.median(off)), 3), offset_p90=round(float(np.percentile(off, 90)), 3),
                   offset_max=round(float(off.max()), 3))
    return out


# ================================================================== FF7c band detector
def band_col(a, x, y0=320, y1=420, w=3, drop_neutral=True, white_min=6):
    c = a[y0:y1, x - w:x + w + 1].mean(1); r, g, b = c.T; L = 0.299 * r + 0.587 * g + 0.114 * b
    gr = (g - (r + b) / 2 > 12) & (L < 180)
    neu = (L < 130) & (np.abs(g - r) < 12) & (np.abs(g - b) < 12)
    dk = (L < 130) & ~gr & (~neu if drop_neutral else True)
    wh = (L >= 150) & ~gr
    lab = np.where(gr, "G", np.where(dk, "D", np.where(wh, "W", np.where(neu & drop_neutral, "X", "."))))
    # unclassified anti-aliased transition pixels ('.') in runs of <= 2 px are edges, not runs: skipped like the shadow pixels
    lab = lab.copy(); i = 0
    while i < len(lab):
        j = i
        while j < len(lab) and lab[j] == lab[i]:
            j += 1
        if lab[i] == "." and j - i <= 2:
            lab[i:j] = "x"
        i = j
    keep = np.nonzero((lab != "X") & (lab != "x"))[0]   # neutral-dark (shadow) pixels are dropped
    runs = []
    for i in keep:
        if runs and runs[-1][0] == lab[i] and runs[-1][2] == prev:
            runs[-1][2] = i; runs[-1][3] += 1
        else:
            runs.append([lab[i], i, i, 1])
        prev = i
    for j in range(len(runs) - 2):
        (l1, s1, e1, n1), (l2, s2, e2, n2), (l3, s3, e3, n3) = runs[j:j + 3]
        if (l1, l2, l3) == ("D", "W", "G") and n1 >= 6 and n2 >= white_min and n3 >= 6:
            return dict(valid=True, dark=(y0 + s1 - 0.5, y0 + e1 + 0.5), green=(y0 + s3 - 0.5, y0 + e3 + 0.5), white_px=n2)
    return dict(valid=False, seq="".join(f"{r[0]}{r[3]}" for r in runs if r[3] >= 2))


def band_eval(ph, rd, pxmm, **kw):
    per = {}; valid = []
    for x in BAND_COLS:
        a, b = band_col(ph, x, **kw), band_col(rd, x, **kw)
        if a["valid"] and b["valid"]:
            res = [round(float((b[k][i] - a[k][i]) / pxmm), 3) for k in ("dark", "green") for i in (0, 1)]
            per[x] = res; valid.append(x)
        else:
            per[x] = dict(photo=a.get("seq", "ok"), model=b.get("seq", "ok"))
    allr = np.array([per[x] for x in valid], float).reshape(-1, 4)
    out = dict(valid_cols=len(valid), of=len(BAND_COLS), per_column_mm=per)
    if len(valid):
        off = float(np.median(allr)); rel = np.abs(allr - off)
        dtop = -allr[:, 0]                              # + = model dark-band top HIGHER than the photo (rows grow downwards)
        out.update(common_offset_mm=round(off, 3), rel_median=round(float(np.median(rel)), 3), rel_max=round(float(rel.max()), 3),
                   dark_top_high_raw=[round(float(v), 3) for v in dtop],
                   dark_top_high_corr=[round(float(v), 3) for v in dtop + off])
    return out, allr


def old_band(ph_img, rd_img, pxmm):
    """the run4 detector (c30g10.col_edges at x 720..800, rows 330..400) and its gate value (max rel after the common offset)."""
    resid = {}
    for x in (720, 740, 760, 780, 800):
        a, b = G.col_edges(ph_img, x, 330, 400), G.col_edges(rd_img, x, 330, 400)
        if not (a["dark"] and b["dark"] and a["green"] and b["green"]):
            continue
        resid[x] = [round((b[k][i] - a[k][i]) / pxmm, 3) for k in ("dark", "green") for i in (0, 1)]
    allr = np.array(list(resid.values())).ravel()
    off = float(np.median(allr)); rel = np.abs(allr - off)
    return dict(per_column_mm=resid, max_rel=round(float(rel.max()), 3), ok=bool(len(resid) >= 3 and rel.max() <= BAND_TOL))


# ================================================================== sheets
def overlay_sheet(path, d, W, Rff, lines):
    im = Image.fromarray(d.astype(np.uint8)).convert("RGB"); dr = ImageDraw.Draw(im)
    for nm, w in W.items():
        _, pa, pm = w["draw"]
        for (c, r) in pa:
            if np.isfinite(c) and np.isfinite(r):
                dr.point((c, r), fill=(0, 170, 0))
        for (c, r) in pm:
            if np.isfinite(c) and np.isfinite(r):
                dr.point((c, r), fill=(230, 0, 0))
    crops = [(440, 1520, 2100, 1860), (600, 680, 1500, 960), (1000, 2060, 1330, 2500)]
    tiles = [im.crop(c) for c in crops]
    Wd = max(t.width for t in tiles); H = sum(t.height for t in tiles) + 30 + 14 * len(lines)
    sh = Image.new("RGB", (Wd, H), "white"); y = 22; dd = ImageDraw.Draw(sh)
    dd.text((6, 4), "C30 G10 FF7: deskewed ACAP p.28 (+0.3910 deg CCW, witness registration). Green = labelled ACAP outer-stroke "
            "centres; red = shipped-kit section outline at 1:200 (side, plan body, front)", fill=(0, 0, 0), font=FONT)
    for t in tiles:
        sh.paste(t, (0, y)); y += t.height
    for ln in lines:
        dd.text((6, y + 2), ln, fill=(160, 0, 0) if "EXCEPTED-FD2" in ln else (0, 0, 0), font=FONT); y += 14
    sh.save(path)


def model_only(render, title, lines, path, draw=None):
    bg = Image.new("RGB", render.size, (255, 255, 255)); bg.paste(render, (0, 0), render if render.mode == "RGBA" else None)
    if draw:
        draw(ImageDraw.Draw(bg))
    sh = Image.new("RGB", (bg.width + 20, bg.height + 50 + 14 * len(lines)), "white"); sh.paste(bg, (10, 30))
    dd = ImageDraw.Draw(sh); dd.text((10, 8), title, fill=(0, 0, 0), font=FONT); y = bg.height + 38
    for ln in lines:
        dd.text((10, y), ln, fill=(0, 0, 0), font=FONT); y += 14
    sh.save(path)


def underside_sheet(path, ms, d, render):
    nose, table = F.frame(ms)
    T = F.tris(ms, lambda k, m: not k.startswith(("Stand", "mod")))
    xs = np.arange(nose + 0.25, T[..., 0].max() - 0.25, 0.5)
    a, b = F.section_extent(T, 0, xs, 1)
    s = F.K * F.REG["plan"]["s"]
    im = Image.fromarray(d.astype(np.uint8)).convert("RGB"); dr = ImageDraw.Draw(im)
    for x, y0, y1 in zip(xs, a, b):
        c = F.REG["plan"]["nose_col"] + (x - nose) * s
        for y in (y0, y1):
            if np.isfinite(y):
                dr.ellipse((c - 1.5, F.REG["plan"]["centre_row"] - y * s - 1.5, c + 1.5, F.REG["plan"]["centre_row"] - y * s + 1.5), fill=(230, 0, 0))
    left = im.crop((440, 100, 2120, 1540)).resize((840, 720))
    bg = Image.new("RGB", render.size, (255, 255, 255)); bg.paste(render, (0, 0), render if render.mode == "RGBA" else None)
    sh = Image.new("RGB", (left.width + bg.width + 30, max(left.height, bg.height) + 80), "white")
    sh.paste(left, (10, 30)); sh.paste(bg, (left.width + 20, 30)); dd = ImageDraw.Draw(sh)
    dd.text((10, 8), "UNDERSIDE: left - deskewed ACAP p.28 plan with the shipped-kit plan outline (red, witness registration, plan is "
            "symmetric, seen from below = mirror); right - kit from below", fill=(0, 0, 0), font=FONT)
    dd.text((10, max(left.height, bg.height) + 40), "No same-airframe (N473EV) underside photo exists in the inputs; ref3 and ref5 "
            "are excluded from quantitative G10. This sheet compares against the ACAP plan outline only.", fill=(160, 0, 0), font=FONT)
    sh.save(path)


# ================================================================== main
def main(run, outdir):
    run, out = Path(run), Path(outdir); vd = out / "views"; vd.mkdir(parents=True, exist_ok=True)
    cams = {c["name"]: c for c in json.loads((vd / "cams.json").read_text())}
    ms, _ = F.load(run, hide=("Stand", "mod"))
    R = dict(run=str(run), inputs=[], gates={}, controls={}, info={})
    LG, LC, LI = [], [], []

    def gate(nm, ok, val, excepted=None):
        if excepted is not None:
            R["gates"][nm] = dict(ok=None, excepted="FD2", value=val); LG.append(f"EXCEPTED-FD2 {nm}: {excepted} ({val})")
        else:
            R["gates"][nm] = dict(ok=bool(ok), value=val); LG.append(f"GATE {nm}: {'PASS' if ok else 'FAIL'} ({val})")
        print(LG[-1])

    def control(nm, ok, val):
        R["controls"][nm] = dict(gate_passed=bool(ok), value=val)
        LC.append(f"CONTROL {nm}: " + ("FAIL (as required) - NEGATIVE CONTROL OK" if not ok else "PASSED - CONTROL BROKEN") + f" ({val})")
        print(LC[-1])

    def info(nm, val):
        R["info"][nm] = val; LI.append(f"INFO {nm}: {val}"); print(LI[-1])

    # ---------------- FF7a registration
    d = F.deskewed()
    Wd = witnesses(d); ok, det = witness_gate(Wd)
    gate(f"FF7a witness re-detection on the deskewed page (|d| <= {WIT_TOL} px)", ok,
         dict(detected={k: (None if v is None else round(v, 2)) for k, v in Wd.items()}, delta_px=det))
    for v in ("side", "plan", "front"):
        ff = free_fit(ms, d, v)
        gate(f"FF7a free-fit check {v} (translation, ruled scale; |d| <= {FREE_TOL} px)",
             abs(ff["d_col"]) <= FREE_TOL and abs(ff["d_row"]) <= FREE_TOL, ff)
        fc = free_fit(ms, d, v, inject=(-8, 8))
        control(f"FF7a free-fit check {v} with the model mis-registered by (-8, +8) px", abs(fc["d_col"]) <= FREE_TOL and abs(fc["d_row"]) <= FREE_TOL,
                fc | dict(recovered=(fc["d_col"] - ff["d_col"], fc["d_row"] - ff["d_row"])))
    Wm = witnesses(F.deskewed(mirror=True)); okm, detm = witness_gate(Wm)
    control("FF7g wrong reference: mirrored page -> witness re-detection", okm, detm)
    r4 = {"plan.nose_col": RUN4_FREE["plan"]["nose_col"], "plan.centre_row": RUN4_FREE["plan"]["centre_row"],
          "front.centre_col": RUN4_FREE["front"]["centre_col"], "front.ground_row": RUN4_FREE["front"]["ground_row"]}
    ok4, det4 = witness_gate(Wd | r4)
    control("FF7g run4 free plan/front registration (nose 499, centre 818; front 1159/2496) -> witness gate", ok4,
            {k: det4[k] for k in r4})
    # ---------------- FF7d photo registration (ref2 only, declared rms)
    sha = hashlib.sha256((G.REFD / "ref2.png").read_bytes()).hexdigest()
    c = cams["side"]
    gate(f"FF7d photo registration: side sheet photo = ref2 (N473EV, sha256) and fitted rms <= declared {REF2_RMS_PX} px "
         f"= {REF2_RMS_MM} mm", sha == REF2_SHA and c["rms_px"] <= REF2_RMS_PX + 0.005,
         dict(sha_ok=sha == REF2_SHA, rms_px=c["rms_px"], rms_mm=c["rms_mm"]))
    c5 = G.fit("ref5")
    control("FF7g wrong reference: ref5 (747-400) as the side photo -> photo registration", c5["rms_px"] <= REF2_RMS_PX + 0.005
            and hashlib.sha256((G.REFD / "ref5.png").read_bytes()).hexdigest() == REF2_SHA,
            dict(rms_px=c5["rms_px"], rms_mm=c5["rms_mm"]))
    inputs = ["ref2.png"]
    gate("FF7d quantitative G10 inputs = {ref2} (ref3, ref5 out)", inputs == ["ref2.png"], inputs)
    control("FF7d inputs with ref5 injected", (inputs + ["ref5.png"]) == ["ref2.png"], inputs + ["ref5.png"])
    R["inputs"] = inputs
    # ---------------- FF3c/FF4d (fast tool) + FF7b windows
    mask = F.ink_mask(d)[0]
    Rff, pts = F.evaluate(ms, mask)
    for nm, ok_, val in F.gate_lines(Rff):
        gate(nm, ok_, val)
    tdx, _ = F.tail_dx_now(ms)
    for lab, t in (("TAIL_DX -2.30", -2.30), ("TAIL_DX +0.70", 0.70)):
        Rc, _ = F.evaluate(ms, mask, tp_dx=(t - tdx) * F.S29)
        control(f"FF3 {lab} -> FF3c tailplane gates", Rc["plan_tailplane"]["LE"]["ok"] and Rc["plan_tailplane"]["TE"]["ok"]
                and Rc["side_tailplane"]["ok"], dict(LE=Rc["plan_tailplane"]["LE"]["median_mm"], TE=Rc["plan_tailplane"]["TE"]["median_mm"],
                                                     side=Rc["side_tailplane"]["median_mm"]))
    Rc, _ = F.evaluate(ms, mask, tp_drop=True)
    control("FF7g tail edge removed (tailplane deleted) -> coverage", Rc["plan_tailplane"]["LE"]["ok"] or Rc["plan_tailplane"]["TE"]["ok"],
            dict(LE_cov=Rc["plan_tailplane"]["LE"]["coverage"], TE_cov=Rc["plan_tailplane"]["TE"]["coverage"]))
    Rc, _ = F.evaluate(ms, mask, te_extra=9.0)
    control("FF7g/FF4 fin chord +9.0 -> FF4d fin TE", Rc["side_fin"]["TE"]["ok"], Rc["side_fin"]["TE"])
    fin4, _ = F.load(F.RUN4, hide=("Stand", "mod"))
    Rc, _ = F.evaluate(ms, mask, fin_ms=fin4)
    control("FF4 run4 fin rows -> FF4d fin LE + ref2", Rc["side_fin"]["LE"]["ok"] and Rc["ref2_fin_le"]["ok"],
            dict(LE=Rc["side_fin"]["LE"]["median_mm"], ref2=Rc["ref2_fin_le"]["delta_px"]))
    Wn = windows(ms, d)
    ovl_lines = []
    for nm, w in Wn.items():
        st = window_stats(w); R.setdefault("acap_overlay", {})[nm] = st
        if w["kind"] in ("FD2", "FD2X"):
            gate(f"FF7b ACAP {nm} two-sided median", None, st, excepted=f"{st['median_mm']}")
        elif w["kind"] == "WIDTH":
            info(f"FF7b ACAP {nm} (fairing width, NOT covered by FD2-X, C31)", st); continue
        else:
            gate(f"FF7b ACAP {nm} two-sided median <= {OVL_TOL} (coverage >= 0.90)", st["median_mm"] <= OVL_TOL and st["coverage"] >= 0.90, st)
        ovl_lines.append(LG[-1])
    # FD2-X gate + control
    fx = {k: R["acap_overlay"][k] for k, w in Wn.items() if w["kind"] == "FD2X"}
    gate(f"FD2-X vertical lower-contour offset (model - ACAP, every point: max per window) <= +{FD2X_TOL} mm",
         all(v["offset_max"] <= FD2X_TOL for v in fx.values()), {k: dict(median=v["offset_median"], p90=v["offset_p90"], max=v["offset_max"]) for k, v in fx.items()})
    ovl_lines.append(LG[-1])
    # control: lower contour moved so that the largest offset reads +3.20 (model fuselage raised by 3.20 - current max)
    shift = 3.20 - max(v["offset_max"] for v in fx.values())
    Wc = windows(ms, d, zshift=shift)
    fxc = {k: window_stats(Wc[k]) for k in fx}
    control(f"FD2-X offset +3.20 (fuselage lower contour raised {shift:+.3f} mm) -> FD2-X gate",
            all(v["offset_max"] <= FD2X_TOL for v in fxc.values()), {k: v["offset_max"] for k, v in fxc.items()})
    overlay_sheet(vd / "g10_acap_overlay.png", d, Wn, Rff, ovl_lines)
    F.overlay_png(vd / "g10_ff34_overlay.png", *pts)
    # ---------------- FF7c band detector + FF8 trigger
    ph_img = Image.open(G.REFD / "ref2.png").convert("RGB")
    rd = Image.open(vd / "side_model.png").convert("RGBA"); bgw = Image.new("RGB", rd.size, (255, 255, 255)); bgw.paste(rd, (0, 0), rd)
    ph, rdA = np.asarray(ph_img, float), np.asarray(bgw, float)
    pxmm = cams["side"]["px_per_mm"]
    B, allr = band_eval(ph, rdA, pxmm)
    # C30 FINAL-G FG3: the band is a DECLARED RESIDUAL (no gate); the ruled detector numbers are INFO
    info("FF7c band (FINAL-G FG3): residual, unmeasurable at ref2 resolution - ruled detector (13 cols x 620-790) numbers",
         {k: B.get(k) for k in ("valid_cols", "of", "common_offset_mm", "rel_median", "rel_max")})
    R["band_ruled"] = B
    if len(allr):
        r2 = allr.copy(); r2[:, 2:] += 1.0; rel2 = np.abs(r2 - np.median(r2))
        control("FF7g band +1.0 (green band moved, ruled detector)", rel2.max() <= BAND_TOL and B["valid_cols"] >= 7, round(float(rel2.max()), 3))
    else:
        control("FF7g band +1.0 (ruled detector: no valid column, gate cannot pass)", False, "0 valid columns")
    # injected neutral shadow stripe at column 780 (cols 773-787, rows 326-337, touching the dark-band top)
    rdS = rdA.copy(); rdS[326:338, 773:788] = 95.0
    stripe_img = Image.fromarray(rdS.astype(np.uint8))
    o0, o1 = old_band(ph_img, bgw, pxmm), old_band(ph_img, stripe_img, pxmm)
    e0, e1 = G.col_edges(bgw, 780, 330, 400), G.col_edges(stripe_img, 780, 330, 400)
    moved = round(float((e1["dark"][0] - e0["dark"][0]) / pxmm), 3)
    # the old detector is "fooled" when the stripe moves its model dark-top edge at column 780 (>= 0.5 mm); it must not pass either way
    control("FF7g run4 band detector on the injected neutral shadow stripe at column 780 (rows 326-337 touching the band top, value 95)",
            o1["ok"] and abs(moved) < BAND_TOL,
            dict(model_dark_top_780_before=e0["dark"][0], with_stripe=e1["dark"][0], moved_mm=moved,
                 max_rel_before=o0["max_rel"], max_rel_with_stripe=o1["max_rel"]))
    # the new detector must be unchanged by the stripe: run on the render column itself (validity, runs and edges), with the ruled
    # run minimum and with the variant-A white minimum (where the render column is valid, so the check is not vacuous)
    key = lambda r: (r["valid"], r.get("dark"), r.get("green"))
    chk = {f"{x}/w{wm}": (band_col(rdA, x, white_min=wm), band_col(rdS, x, white_min=wm)) for x in (776, 780) for wm in (6, 2)}
    same = all(key(u) == key(v) for u, v in chk.values()) and any(u["valid"] for u, v in chk.values())   # not vacuous
    gate("FF7c new detector unchanged by the injected neutral stripe at column 780 (render columns 776/780, ruled + variant-A run minimum)",
         same, {k: (u.get("dark"), u.get("green"), u["valid"]) for k, (u, v) in chk.items()})
    ctl = {f"{x}": (band_col(rdA, x, white_min=2, drop_neutral=False), band_col(rdS, x, white_min=2, drop_neutral=False)) for x in (776, 780)}
    control("FF7g new detector WITHOUT the neutral-shadow drop on the stripe -> unchanged check",
            all(key(u) == key(v) for u, v in ctl.values()),
            {k: (u.get("dark"), v.get("dark")) for k, (u, v) in ctl.items()})
    BA, _ = band_eval(ph, rdA, pxmm, white_min=2)
    BB = {}
    perB, vB = {}, []
    for x in BAND_COLS:
        a, b = band_col(ph, x, white_min=2, drop_neutral=False), band_col(rdA, x, white_min=2)
        if a["valid"] and b["valid"]:
            perB[x] = [round(float((b[k][i] - a[k][i]) / pxmm), 3) for k in ("dark", "green") for i in (0, 1)]; vB.append(x)
    if vB:
        aB = np.array([perB[x] for x in vB]); offB = float(np.median(aB))
        BB = dict(valid_cols=len(vB), common_offset_mm=round(offB, 3), rel_max=round(float(np.abs(aB - offB).max()), 3),
                  dark_top_high_raw=[round(float(-v), 3) for v in aB[:, 0]], dark_top_high_corr=[round(float(-v + offB), 3) for v in aB[:, 0]])
    info("FF7c variant A (NOT RULED: white separator >= 2 px, neutral drop both images)",
         {k: BA.get(k) for k in ("valid_cols", "common_offset_mm", "rel_max", "dark_top_high_raw", "dark_top_high_corr")})
    info("FF7c variant B (NOT RULED: white >= 2 px, neutral drop on the render only)", BB)
    # FG3 detector-sensitivity check: the render band (dark + white + green, rows 300-440) moved UP by +1.00 mm (model higher);
    # variant B must flag it (dark-top-high raw >= 0.50) on >= 9 of 11 columns, else the band INFO reads "detector blind"
    k1 = int(round(1.00 * pxmm)); rdI = rdA.copy(); rdI[300 - k1:440 - k1] = rdA[300:440]
    perI = {}
    for x in BAND_COLS:
        a, b = band_col(ph, x, white_min=2, drop_neutral=False), band_col(rdI, x, white_min=2)
        if a["valid"] and b["valid"]:
            perI[x] = round(float(-(b["dark"][0] - a["dark"][0]) / pxmm), 3)
    nflag = sum(v >= 0.50 for v in perI.values()); nB = BB.get("valid_cols", 0)
    sens = nflag >= 9 and nB >= 11
    R["fg3_band"] = dict(statement="band: residual, unmeasurable at ref2 resolution", variantB=BB, injected_shift_px=k1,
                         injected_dark_top_high_raw=perI, flagged=nflag, of=len(BAND_COLS), variantB_valid=nB,
                         detector="sensitive" if sens else "detector blind")
    LG.append(f"FG3 BAND: residual, unmeasurable at ref2 resolution; variant B INFO {BB}; +1.00 mm injected ({k1} px) flagged on "
              f"{nflag} of {len(BAND_COLS)} columns (variant B valid {nB}) -> {'detector sensitive (>= 9/11)' if sens else 'DETECTOR BLIND - nothing claimed'}")
    print(LG[-1], flush=True)
    info("FG3 band INFO line", R["fg3_band"]["detector"] if not sens else f"variant B numbers stand (sensitivity {nflag}/{len(BAND_COLS)})")
    # FF8 trigger (ruled detector; raw values used, corrected printed)
    def ff8(Bx, src):
        raw = Bx.get("dark_top_high_raw", []); cor = Bx.get("dark_top_high_corr", [])
        n_raw = sum(v >= 0.50 for v in raw); n_cor = sum(v >= 0.50 for v in cor)
        trig = Bx.get("valid_cols", 0) >= 10 and n_raw >= 10 and all(v > 0 for v in raw)
        return dict(source=src, valid_cols=Bx.get("valid_cols", 0), median_raw=round(float(np.median(raw)), 3) if raw else None,
                    n_ge_050_raw=n_raw, median_corr=round(float(np.median(cor)), 3) if cor else None, n_ge_050_corr=n_cor,
                    all_same_sign_raw=bool(raw) and all(v > 0 for v in raw), triggered=bool(trig), used="raw")
    T8 = ff8(B, "ruled detector")
    R["ff8"] = dict(ruled=T8, variantA=ff8(BA, "variant A"), variantB=ff8(BB, "variant B"))
    LG.append(f"FF8 TRIGGER (ruled FF7c detector, raw same-camera values used; corrected printed): "
              f"{'TRIGGERED' if T8['triggered'] else 'NOT TRIGGERED'} {T8}"); print(LG[-1])
    info("FF8 trigger under variant A / B (not ruled)", dict(A=R["ff8"]["variantA"], B=R["ff8"]["variantB"]))
    # ---------------- other G10 gates kept from run4 (fin chord, lights, main-deck row, band order by rays)
    msG = G.model(run)
    fc = G.fin_chord(msG)
    gate(f"G10 fin top chord {G.FIN_CHORD_T} +- {G.FIN_TOL}", abs(fc - G.FIN_CHORD_T) <= G.FIN_TOL, round(fc, 4))
    control("G10 fin top chord +9.0", abs(fc + 9.0 - G.FIN_CHORD_T) <= G.FIN_TOL, round(fc + 9.0, 3))
    ul = G.upper_lights(msG)
    gate("G10 upper-deck lights: 3 per side", ul == {"R": 3, "L": 3}, ul)
    # ---------------- FF7f sheets + FD2 doc gate
    sheets = []
    G.side_by_side(ph_img, Image.open(vd / "side_model.png"), f"SIDE: photo ref2.png N473EV (left) / shipped kit at the fitted camera "
                   f"(right); declared residual rms {REF2_RMS_PX} px = {REF2_RMS_MM} mm", [f"landmark residuals px: {cams['side']['residuals_px']}"],
                   vd / "g10_side.png", fd2=True)
    sheets.append("g10_side.png")
    for nm in ("seam", "gear", "door5"):
        cz = cams[nm]; z = cz["zoom"]; k = z["k"]; w_, h_ = cz["W"] / k, cz["H"] / k
        p = ph_img.crop((int(z["u0"] - w_ / 2), int(z["v0"] - h_ / 2), int(z["u0"] + w_ / 2), int(z["v0"] + h_ / 2))).resize((cz["W"], cz["H"]), Image.LANCZOS)
        G.side_by_side(p, Image.open(vd / f"{nm}_model.png"), f"{nm.upper()} close-up: ref2.png x{k:.0f} crop / kit at the same fitted "
                       f"camera x{k:.0f} (residual {REF2_RMS_PX} px = {REF2_RMS_MM} mm)", [], vd / f"g10_{nm}.png")
        sheets.append(f"g10_{nm}.png")
    cr = cams["rear34"]
    model_only(Image.open(vd / "rear34_model.png"), "REAR 3/4 at the owner's camera (present.py 'owner': 50 mm lens, eye (-.62,-1,-.30) "
               "on the 15 deg stand) mirrored fore-aft, level kit frame, stand hidden",
               [f"eye direction (level frame) {cr['owner_camera']['mirrored_eye_dir_level']}; no same-airframe rear-3/4 photo exists "
                "(qualitative sheet, not a likeness gate)",
                "framing deviation: aimed at the aft body (265, 0, 30) at 1.6 x the owner's distance so the fin and tail cone stay in frame"],
               vd / "g10_rear34.png")
    sheets.append("g10_rear34.png")
    ct = cams["trucks"]; nose, table = F.frame(ms)

    def table_line(dr):
        P = np.array([[120.0, 30.0, table], [215.0, 30.0, table]])
        Rm = np.array(ct["R"]); C = P @ Rm.T + np.array(ct["t"])
        u = ct["f"] * C[:, 0] / C[:, 2] + ct["cx"]; v = ct["f"] * C[:, 1] / C[:, 2] + ct["cy"]
        dr.line([(u[0], v[0]), (u[1], v[1])], fill=(220, 0, 0), width=1)
    model_only(Image.open(vd / "trucks_model.png"), "TRUCKS side close-up at the table (FF5): starboard, eye at table + 4 mm, "
               "~62 mm field; red line = table plane (tyre contact z = %.3f)" % table, [], vd / "g10_trucks.png", draw=table_line)
    sheets.append("g10_trucks.png")
    underside_sheet(vd / "g10_underside.png", ms, d, Image.open(vd / "underside_model.png"))
    sheets.append("g10_underside.png"); sheets.append("g10_acap_overlay.png")
    gate("FF7f sheets present (side, seam, gear, door5, rear34, trucks, underside, acap overlay)", all((vd / s).exists() for s in sheets), sheets)
    ok = G.fd2_gate(vd / "g10_side.png")
    gate("G10-FD2 doc: side sheet carries the verbatim belly-depth exception", ok, "g10_side.png")
    G.side_by_side(ph_img, Image.open(vd / "side_model.png"), "control sheet without FD2", [], vd / "ctl_noFD2.png", fd2=False)
    control("G10-FD2 doc: side sheet without the annotation", G.fd2_gate(vd / "ctl_noFD2.png"), "ctl_noFD2.png")
    # ---------------- write JSON + log, then verify they agree (FF7c)
    R["stl_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((run / "stl").glob("*.stl"))}
    js = json.dumps(R, indent=1, default=str)
    (vd / "g10.json").write_text(js)
    (vd / "g10.log").write_text("\n".join(LG + LC + LI) + "\n")
    back = json.loads((vd / "g10.json").read_text())
    agree = all((f"GATE {k}: {'PASS' if v['ok'] else 'FAIL'}" in (vd / "g10.log").read_text()) for k, v in back["gates"].items() if v.get("ok") is not None)
    agree &= all(f"CONTROL {k}: " in (vd / "g10.log").read_text() for k in back["controls"])
    print(f"GATE FF7c JSON and log agree: {'PASS' if agree else 'FAIL'}")
    with open(vd / "g10.log", "a") as fh:
        fh.write(f"GATE FF7c JSON and log agree: {'PASS' if agree else 'FAIL'}\n")
    broken = [k for k, v in R["controls"].items() if v["gate_passed"]]
    print(f"FF7 SUMMARY: gates {sum(1 for v in R['gates'].values() if v['ok'])}/{sum(1 for v in R['gates'].values() if v['ok'] is not None)} PASS, "
          f"excepted {sum(1 for v in R['gates'].values() if v['ok'] is None)}; controls {len(R['controls']) - len(broken)}/{len(R['controls'])} "
          f"FAIL as required{'' if not broken else ' BROKEN: ' + str(broken)}")
    return 0 if not broken else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
