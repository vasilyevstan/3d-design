"""C31 Z2 belly gates: FINAL F5 (R9 split: -1.70 lobe / -1.00 stance / +0.75 fin) with the FINAL-B B3 station rules.

usage: c31belly.py BASE REF PROF KIT RUN9 [OUT_JSON]
  BASE  C31 base build (geometry.json c31_belly loft export; stl/Fuselage_*.stl in C29 units)
  REF   the same build with C31_BELLY=0 C31_FAIR=0 (no-belly reference: crown / half-breadth / waterline / keel)
  PROF  the same build with C31_BELLY_MODE=profile (control: Delta applied to profile())
  KIT   C31 kit stage A of BASE (stl/Fuselage_*.stl installed mm, x = x160; geometry.json; RUN.log FD1 fin_trim)
  RUN9  C30 run9 kit (1:200 installed mm), scaled x1.25 for the run9 control

Gates (installed mm at 1:160; table z from c30geo TABLE_Z incl. C31_STANCE; every gate prints its value):
  HW     constant-barrel loft H/W 1.055 +- 0.012 at x160 160, 170 ... 250; a station with blend w != 1 is a gate error;
         loft = mesh cross-check (kit section at the clean x160 255 / 260 / 265: |H/W loft - mesh| <= 0.003)
  E      kit min z of the section at x160 256.25 / 263.74 over |y| < 0.875, minus the table: 11.75 - 13.00
  FAIR   min fuselage z over C29 x 52 - 138 (x160 114.8 - 304.7) minus the table >= 11.75 (shipped kit AND base skin)
  L      tailplane tip (mean z of the tip-face vertices, |y| >= y_max - 0.05) minus the table <= 58.44 (ACAP 51.44 - 58.44)
  K      fin top minus the table 120.81 +- 0.375 (kit, after the FD1 trim)
  CROWN  crown change vs REF <= 0.10: loft crown every 2.5 mm and mesh y = 0 top every 1 mm
  HB     half-breadth change <= 0.05 and its waterline change <= 0.10 vs REF (loft; mesh half-breadth cross-check outside the
         wing-root / fairing span x160 125 - 255)
  SLOPE  blend slope <= 0.113 mm/mm: analytic (0.1 mm grid), loft finite difference, mesh keel difference (5 mm baseline)
  MONO   tail upsweep monotone: loft bottom and mesh keel (y = 0) non-decreasing for x160 >= 270 (mesh tolerance 0.005 mm/mm)
  FRONT  (J-9d) the C31 barrel section (kit, x160 255/260/265) projected onto the deskewed ACAP p.28 front sheet (FF34 REG
         front) and H/W measured on the sheet: 1.055 +- 0.012; the sheet PNG is emitted.  Control: the C30 section (run9).
  SIDE   deskewed (+0.391 deg) ACAP p.28 side keel, CROWN-registered, in the FD2 window x 39 - 45 m (keel = last stroke rows
         1700-1825 as c30g10_ff7; crown = first stroke at h 8.5-9.8 m; robust deg-2 tracks): per column
         (model keel - model crown) - (ACAP keel - ACAP crown), |median| <= 0.625 mm (the F5 table row 'vs side 43.54':
         ruled -0.33, -2.70 lobe-only +0.67); plus the loft barrel H vs 43.538: |dH| <= 0.625. The ground-registered keel
         (model keel - table - ACAP keel) is printed as INFO: it carries the stance, and at the E stations the drawn p.28 keel
         (13.69) lies above E max 13.00, so with E gated it cannot read <= 0.625 (deviation D4, sent to the lead).
Controls (each must FAIL a gate above): run9 (E 15.68), -2.70 lobe-only (H/W 1.0884, fairing 11.48), overdeep -3.15
  (E 11.53), premature aft fade 270 -> 290 (slope 0.1335), Delta on profile() (PROF build: waterline moves 0.85),
  fin restore omitted (K 120.085), and the SIDE controls run9 / no belly / overdeep.
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import glob
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

BASE, REF, PROF, KIT, RUN9 = (Path(a) for a in sys.argv[1:6])
OUTJ = Path(sys.argv[6]) if len(sys.argv) > 6 else KIT / "c31_belly.json"
S = 1.766575 * 1.25                    # C29 unit -> 1:160 mm
DELTA = 1.70                           # ruled lower-lobe drop (mm)
STANCE = 1.00                          # ruled stance drop (mm)
FAIR = 1.15                            # ruled fairing zlo drop (mm)
FIN = 0.75                             # ruled fin stretch at the tip (mm)
HW_LO, HW_HI = 1.055 - 0.012, 1.055 + 0.012
E_LO, E_HI = 11.75, 13.00
FAIR_MIN = 11.75
L_MAX, L_MIN = 58.44, 51.44
K_NOM, K_TOL = 120.81, 0.375
CROWN_MAX, HB_MAX, WL_MAX, SLOPE_MAX = 0.10, 0.05, 0.10, 0.113
SIDE_MAX, SIDE_H = 0.625, 43.538
PAGE = str(CP.c30("ref/pages/p028_0.png"))
NS, GS, SPX = 485.0, 1833.94, 21.892   # REG side: nose col, ground row, px per m (deskewed page)
MMPM = 1000.0 / 160.0                  # mm per m at 1:160
R = {"gates": {}, "controls": {}, "info": {}}
FAILS = []


def gate(name, ok, val):
    R["gates"][name] = dict(ok=bool(ok), value=val)
    print(f"GATE {name}: {'PASS' if ok else 'FAIL'} {val}")
    if not ok:
        FAILS.append(name)


def control(name, gate_ok, val):
    R["controls"][name] = dict(gate_fails=not gate_ok, value=val)
    print(f"CONTROL {name}: {'NEGATIVE CONTROL OK (gate FAILS)' if not gate_ok else 'CONTROL DID NOT FAIL'} {val}")
    if gate_ok:
        FAILS.append("control " + name)


def info(name, val):
    R["info"][name] = val
    print(f"INFO {name}: {val}")


# ------------------------------------------------------------------ mesh helpers
def load_stl(f):
    b = open(f, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(float)


def tris(run, scale, pred=lambda T: True):
    out = []
    for f in sorted(glob.glob(str(run / "stl" / "Fuselage*.stl"))):
        T = load_stl(f) * scale
        if pred(T):
            out.append(T)
    return np.concatenate(out)


def is_tailplane(T):
    # installed mm (kit, or base x S, or run9 x 1.25): the only Fuselage body wider than 60 mm that lies wholly above z 30
    return np.ptp(T[..., 1]) > 60.0 and T[..., 2].min() > 30.0


def line_z(T, x, y):
    v0, v1, v2 = T[:, 0], T[:, 1], T[:, 2]
    d = (v1[:, 1] - v2[:, 1]) * (v0[:, 0] - v2[:, 0]) + (v2[:, 0] - v1[:, 0]) * (v0[:, 1] - v2[:, 1])
    m = np.abs(d) > 1e-12
    dd = np.where(m, d, 1)
    a = ((v1[:, 1] - v2[:, 1]) * (x - v2[:, 0]) + (v2[:, 0] - v1[:, 0]) * (y - v2[:, 1])) / dd
    b = ((v2[:, 1] - v0[:, 1]) * (x - v2[:, 0]) + (v0[:, 0] - v2[:, 0]) * (y - v2[:, 1])) / dd
    c = 1 - a - b
    k = m & (a >= 0) & (b >= 0) & (c >= 0)
    return a[k] * v0[k, 2] + b[k] * v1[k, 2] + c[k] * v2[k, 2]


def keel_crown(T, xs, y=0.013):
    """centreline min / max z per x (two line casts at +-y)."""
    lo, hi = np.full(len(xs), np.nan), np.full(len(xs), np.nan)
    sel = lambda x: T[(T[..., 0].min(1) <= x) & (T[..., 0].max(1) >= x)]
    for i, x in enumerate(xs):
        Tx = sel(x)
        z = np.r_[line_z(Tx, x, y), line_z(Tx, x, -y)]
        if len(z):
            lo[i], hi[i] = z.min(), z.max()
    return lo, hi


def plane_pts(T, x0):
    d = T[..., 0] - x0
    s = (d.min(1) < 0) & (d.max(1) > 0)
    T, d = T[s], d[s]
    pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = d[:, i], d[:, j]
        k = a * b < 0
        t = a[k] / (a[k] - b[k])
        pts.append(T[k, i] + t[:, None] * (T[k, j] - T[k, i]))
    return np.concatenate(pts)


# table plane z (installed mm): c30geo TABLE_Z = C30 -1.9432325 x K - C31_STANCE; C31 1:160 -1.42904, C30 run9 -1.9432325
TABLE_C31 = -1.9432325 * 1.25 + STANCE
TABLE_C30 = -1.9432325


def fd1_base_diff(run, base):
    """aft-body STLs of RUN that are not byte-identical to BASE (the fin rides on the aft bodies); [] = identical"""
    import hashlib
    aft = sorted((Path(run) / "stl").glob("Fuselage_Aft_*.stl"))
    if not aft:
        return ["no aft bodies"]
    return [q.name for q in aft if not (Path(base) / "stl" / q.name).exists()
            or hashlib.sha256(q.read_bytes()).digest() != hashlib.sha256((Path(base) / "stl" / q.name).read_bytes()).digest()]


def fin_trim(run):
    """FD1 fin_trim from the kit build log RUN.log (quoted INFO in the K detail; K itself is measured on the mesh).
    F8-LIFT D-C31-F8-4: the stand post-stage kit run78kitS has no RUN.log; --fd1-log BASE.log (run76kit.log) is read instead
    only when the fin-carrying aft bodies are byte-identical to the base kit next to that log (BASE = the log path minus .log)."""
    p = Path(str(run) + ".log")
    if not p.exists() and "--fd1-log" in sys.argv:
        p = Path(sys.argv[sys.argv.index("--fd1-log") + 1])
        diff = fd1_base_diff(run, Path(str(p)[:-4]))
        if diff:
            raise SystemExit(f"--fd1-log {p.name}: aft bodies differ from {p.name[:-4]} {diff[:3]}")
    for ln in open(p):
        if ln.startswith("FD1 fin_trim"):
            return json.loads(ln.split("fin_trim", 1)[1])
    raise SystemExit(f"no FD1 fin_trim in {p}")


def rings(run):
    b = json.loads((run / "geometry.json").read_text())["c31_belly"]
    a = np.array(b["rings"], float)
    return b, {c: a[:, i] for i, c in enumerate(b["cols"])}


def wfun(u, st):
    a, b, c, d = st
    u = np.asarray(u, float)
    w = np.where(u < b, (1 - np.cos(np.pi * (u - a) / (b - a))) / 2, np.where(u <= c, 1.0, (1 + np.cos(np.pi * (u - c) / (d - c))) / 2))
    return np.where((u <= a) | (u >= d), 0.0, w)


# ------------------------------------------------------------------ ACAP side contour (FD2 window)
def _track(o, cols, r0, r1, pick):
    v = np.full(len(cols), np.nan)
    for i, c in enumerate(cols):
        seg = o[r0:r1 + 1, c].astype(np.int8)
        dif = np.diff(np.r_[0, seg, 0])
        st, en = np.nonzero(dif == 1)[0], np.nonzero(dif == -1)[0] - 1
        rr = [(r0 + a, r0 + b) for a, b in zip(st, en) if b - a + 1 >= 4]
        q = rr[-1] if (rr and pick == "last") else (rr[0] if rr else None)
        if q and q[1] - q[0] + 1 <= 22:
            v[i] = sum(q) / 2
    ok = np.isfinite(v)
    for _ in range(6):                       # robust deg-2 track, 3 px rejection (c30g10_ff7 outer_track)
        p = np.polyfit(cols[ok], v[ok], 2)
        ok2 = np.isfinite(v) & (np.abs(np.polyval(p, cols) - v) <= 3.0)
        if (ok2 == ok).all():
            break
        ok = ok2
    v[~ok] = np.nan
    return v


def acap_side():
    """FD2 window x 39-45 m: keel = LAST stroke rows 1700-1825 (c30g10_ff7 FD2), crown = FIRST stroke at h 8.5-9.8 m.
    Returns x_m, keel h (m), crown h (m) on columns where both are tracked."""
    im = Image.open(PAGE).convert("L")
    d = np.asarray(im.rotate(0.3910, resample=Image.BICUBIC, fillcolor=255), float)
    o = nd.binary_opening(d < 128, structure=np.ones((5, 5)))
    cols = np.arange(int(NS + 39 * SPX), int(NS + 45 * SPX))
    kl = _track(o, cols, 1700, 1825, "last")
    cr = _track(o, cols, int(GS - 9.8 * SPX), int(GS - 8.5 * SPX), "first")
    ok = np.isfinite(kl) & np.isfinite(cr)
    return (cols[ok] - NS) / SPX, (GS - kl[ok]) / SPX, (GS - cr[ok]) / SPX


def side_offset(T, table, x_m, k_m, c_m, dz=lambda x160: 0.0):
    """per ACAP column: the model's lowest / highest fuselage z at x (any y).
    keel_cr: crown-registered keel = (model keel - model crown) - (ACAP keel - ACAP crown) = side-depth error with sign
             (- = model deeper); this is the F5 'vs side 43.54' quantity, per column.
    keel_gr: ground-registered keel = (model keel - table) - ACAP keel (INFO; carries the stance)."""
    cr_, gr_, dep = [], [], []
    for xm, kh, ch in zip(x_m, k_m, c_m):
        x160 = xm * MMPM
        P = plane_pts(T[(T[..., 0].min(1) <= x160) & (T[..., 0].max(1) >= x160)], x160)
        if len(P):
            k, c = P[:, 2].min() + dz(x160), P[:, 2].max()
            cr_.append((k - c) - (kh - ch) * MMPM)
            gr_.append(k - table - kh * MMPM)
            dep.append((ch - kh) * MMPM)
    cr_, gr_ = np.array(cr_), np.array(gr_)
    f = lambda a: dict(median=round(float(np.median(a)), 3), p90=round(float(np.percentile(np.abs(a), 90)), 3),
                       min=round(float(a.min()), 3), max=round(float(a.max()), 3))
    return dict(keel_cr=f(-cr_), keel_gr=f(gr_), acap_depth_median=round(float(np.median(dep)), 3), n=int(len(cr_)))


# J-9d F5 front overlay: deskewed ACAP p.28 front view (FF34 REG front, deskew +0.391 deg) with the model barrel section.
FRONT = dict(ground_row=2509.23, centre_col=1164.0, s=21.8142)   # px per m (deskewed page)
FRONT_X = (255.0, 260.0, 265.0)                                   # clean barrel stations x160 (as HW-X)


def front_sheet(T, table, png, label, colour=(220, 0, 0)):
    """projects the model section at FRONT_X onto the deskewed front view (col = centre - y s, row = ground - (z - table) s,
    s = px per 1:160 mm) and measures H/W ON THE SHEET from the projected outline (float page coordinates, so the measure is
    not quantised to pixels).  Writes the sheet with the outline drawn and returns per-station H/W."""
    from PIL import ImageDraw
    sp = FRONT["s"] / MMPM
    im = Image.open(PAGE).convert("L").rotate(0.3910, resample=Image.BICUBIC, fillcolor=255).convert("RGB")
    dr = ImageDraw.Draw(im)
    out = []
    for xs in FRONT_X:
        P = plane_pts(T[(T[..., 0].min(1) <= xs) & (T[..., 0].max(1) >= xs)], xs)
        c = FRONT["centre_col"] - P[:, 1] * sp
        r = FRONT["ground_row"] - (P[:, 2] - table) * sp
        hw = float((r.max() - r.min()) / (c.max() - c.min()))
        out.append(dict(x160=xs, sheet_hw=round(hw, 4), sheet_H_px=round(float(r.max() - r.min()), 2),
                        sheet_W_px=round(float(c.max() - c.min()), 2)))
        if xs == 260.0:
            for cc, rr in zip(c.tolist(), r.tolist()):
                dr.ellipse((cc - 1.2, rr - 1.2, cc + 1.2, rr + 1.2), fill=colour)
            # INFO: ACAP front silhouette width at the model's widest row (first dark stroke outward of 0.85 x the model
            # half-width on each side; the wing-root strokes can bias it, so it is INFO only)
            ink = np.asarray(im.convert("L"), float) < 128
            rw = int(round(r[np.argmax(np.abs(c - FRONT["centre_col"]))]))
            hw_px = float(c.max() - c.min()) / 2
            edges = []
            for sgn in (-1, 1):
                e = None
                for k in range(int(0.85 * hw_px), int(1.4 * hw_px)):
                    if ink[rw, int(FRONT["centre_col"] + sgn * k)]:
                        e = k; break
                edges.append(e)
            out[-1]["acap_front_W_px_info"] = (sum(edges) if None not in edges else None)
            out[-1]["acap_front_W_mm_info"] = (round(sum(edges) / sp, 3) if None not in edges else None)
    cy = int(FRONT["ground_row"] - 30 * FRONT["s"]); cx = int(FRONT["centre_col"])
    box = (max(cx - 700, 0), max(cy - 200, 0), min(cx + 700, im.width), min(int(FRONT["ground_row"]) + 60, im.height))
    sheet = im.crop(box)
    ImageDraw.Draw(sheet).text((10, 10), f"{label}: x160 260 section on deskewed ACAP p.28 front; H/W {out[1]['sheet_hw']}",
                               fill=colour)
    sheet.save(png)
    return out


def _ztop(T, y):
    """front-silhouette upper z of mesh T at the plane y (max z over triangle-edge crossings; the tailplane mesh is low-poly)."""
    zs = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = T[:, i], T[:, j]
        d = b[:, 1] - a[:, 1]
        m = (np.minimum(a[:, 1], b[:, 1]) <= y) & (np.maximum(a[:, 1], b[:, 1]) >= y) & (np.abs(d) > 1e-12)
        zs.append(a[m, 2] + (y - a[m, 1]) / d[m] * (b[m, 2] - a[m, 2]))
    z = np.concatenate(zs)
    return float(z.max()) if len(z) else float("nan")


def _runs(ci):
    r = np.nonzero(ci)[0]
    out, i = [], 0
    while i < len(r):
        j = i
        while j + 1 < len(r) and r[j + 1] == r[j] + 1:
            j += 1
        out.append((int(r[i]), int(r[j]))); i = j + 1
    return out


def tp_front(TP, table, png):
    """FINAL-J3 J3-1 F5-TP (INFO for C32, no gate): tailplane tip upper z on the deskewed ACAP p.28 FRONT sheet (orthographic:
    independent of x and of frame pitch) vs the model, above the table (1:160 mm).
    Model: front-silhouette upper edge (triangle-edge slices; the mesh is low-poly), line fit over |y| 38-68.
    ACAP: the page carries a dashed grid; a horizontal grid line (rows ~2305-2311, z ~57.4-57.9) overlies the upper stroke over
    |y| ~54-64 and a vertical one the tip (col ~1403), so the upper-stroke centre is read only in sheet columns where the upper and
    lower outline strokes are separately resolved (two runs >= 3 px within -7/+4 mm of the model edge), not on a grid column
    (page ink fraction > 0.15 +-1 px) and not touching a grid row; per side a line fit, its front-view dihedral, the in-band
    offset (model - ACAP, median) and the extrapolation to the model tip y.  The port/stbd mean cancels residual sheet roll.
    The extrapolation spans ~15-30 mm beyond the read band: an INFO estimate only."""
    from PIL import ImageDraw
    sp = FRONT["s"] / MMPM
    im = Image.open(PAGE).convert("L").rotate(0.3910, resample=Image.BICUBIC, fillcolor=255)
    ink = np.asarray(im, float) < 128
    rf, cf = ink.mean(1), ink.mean(0)
    grow = np.convolve(rf > 0.15, np.ones(3), "same") > 0
    gcol = np.convolve(cf > 0.15, np.ones(3), "same") > 0
    ym = float(np.abs(TP[..., 1]).max())
    res = dict(y_tip=round(ym, 3), model_tip_upper_vertex=round(float(TP[..., 2].max() - table), 3))
    acc = []
    for side, sg in (("port", 1), ("stbd", -1)):           # sheet col = centre - y s: +y (port) -> left of centre
        my = np.arange(38.0, 68.01, 0.5)
        mz = np.array([_ztop(TP, sg * y) - table for y in my])
        pm = np.polyfit(my, mz, 1)
        ys, zs = [], []
        for col in range(int(round(FRONT["centre_col"] - sg * 38.0 * sp)), int(round(FRONT["centre_col"] - sg * 68.0 * sp)), -sg):
            if gcol[col]:
                continue
            ymm = abs(col - FRONT["centre_col"]) / sp
            zc = float(np.polyval(pm, ymm))
            rt, rb = int(FRONT["ground_row"] - (zc + 4.0) * sp), int(FRONT["ground_row"] - (zc - 7.0) * sp)
            R = [(a, b) for a, b in _runs(ink[rt:rb, col]) if b - a + 1 >= 3]
            if len(R) < 2:
                continue
            a, b = R[0]
            if grow[rt + a - 1:rt + b + 2].any():
                continue
            ys.append(ymm); zs.append((FRONT["ground_row"] - (rt + (a + b) / 2.0)) / sp)
        if len(ys) < 10:
            res[side] = dict(n_cols=len(ys), acap_upper_at_tip=None); continue
        ys, zs = np.array(ys), np.array(zs)
        pa = np.polyfit(ys, zs, 1)
        za, zm = float(np.polyval(pa, ym)), float(np.polyval(pm, ym))
        off = float(np.median(np.polyval(pm, ys) - zs))
        acc.append((za, zm, off))
        res[side] = dict(acap_read_y=[round(float(ys.min()), 1), round(float(ys.max()), 1)], n_cols=int(len(ys)),
                         fit_sd_mm=round(float(np.std(zs - np.polyval(pa, ys))), 3), in_band_offset_model_minus_acap=round(off, 3),
                         acap_front_dihedral_deg=round(math.degrees(math.atan(pa[0])), 2),
                         model_front_dihedral_deg=round(math.degrees(math.atan(pm[0])), 2),
                         acap_upper_at_tip_extrap=round(za, 3), model_upper_at_tip=round(zm, 3), d_tip_extrap=round(zm - za, 3))
    if len(acc) == 2:
        res["mean_ps"] = dict(in_band_offset=round(sum(a[2] for a in acc) / 2, 3),
                              d_tip_extrap=round(sum(a[1] - a[0] for a in acc) / 2, 3))
    rgb = im.convert("RGB"); dr = ImageDraw.Draw(rgb)
    V = TP.reshape(-1, 3)
    c = FRONT["centre_col"] - V[:, 1] * sp; r = FRONT["ground_row"] - (V[:, 2] - table) * sp
    for cc, rr in zip(c[::5].tolist(), r[::5].tolist()):
        dr.point((cc, rr), fill=(220, 0, 0))
    r_hi, r_lo = int(FRONT["ground_row"] - 72.0 * sp), int(FRONT["ground_row"] - 40.0 * sp)
    cx = int(FRONT["centre_col"]); box = (max(cx - int(ym * sp * 1.25), 0), r_hi, min(cx + int(ym * sp * 1.25), rgb.width), r_lo)
    sh = rgb.crop(box)
    ImageDraw.Draw(sh).text((10, 10), f"F5-TP (INFO): model tailplane (red) on deskewed ACAP p.28 front; {res.get('mean_ps')}",
                            fill=(220, 0, 0))
    sh.save(png)
    res["sheet"] = str(png)
    return res


def main():
    gb, G = rings(BASE)
    _, G0 = rings(REF)
    gp, GP = rings(PROF)
    st = tuple(gb["stations_x160"])
    x = G["x160"]
    assert np.allclose(x, G0["x160"]) and np.allclose(x, GP["x160"])
    tab = TABLE_C31
    # kit table-plane sanity: G2_meas 'table' = TABLE_Z / S x (L / 200) uses the bbox length as the scale; since the C28 ramp /
    # J3-2 fin move the fin top TE sets L, so the table is recovered with the recorded build scale (geometry.json 'scale' = S):
    # TABLE_Z = table x 200 S / L (FINAL-J3 deviation D-C31-J3-4; same 6e-4 tolerance)
    _gk = json.loads((KIT / 'geometry.json').read_text())
    _tk = _gk['c30']['G2_meas']['table'] * 200.0 * _gk['scale'] / _gk['c30']['G2_meas']['L']
    assert abs(_tk - tab) < 6e-4, ('kit table plane', _tk, tab)
    TK = tris(KIT, 1.0)
    TKf = tris(KIT, 1.0, lambda T: not is_tailplane(T))
    TB = tris(BASE, S)
    TR = tris(REF, S)
    info("inputs", dict(base=str(BASE), ref=str(REF), prof=str(PROF), kit=str(KIT), run9=str(RUN9), stations=st,
                        delta=gb["delta"], fair=gb["fair"], table=tab))

    # ---- HW
    hs = np.arange(160.0, 251.0, 10.0)
    idx = [int(np.argmin(np.abs(x - h))) for h in hs]
    wst = [float(G["w"][i]) for i in idx]
    hw = [float(G["H"][i] / G["W"][i]) for i in idx]
    hw_ok = all(abs(w - 1) < 1e-9 for w in wst) and all(HW_LO <= v <= HW_HI for v in hw)
    gate(f"HW constant-barrel loft H/W {HW_LO:.3f}-{HW_HI:.3f} at x160 160..250 (blend w = 1 at every station)", hw_ok,
         dict(hw=[round(v, 4) for v in hw], w=wst, H=round(float(G["H"][idx[0]]), 4), W=round(float(G["W"][idx[0]]), 4)))
    xc = []
    for xs in (255.0, 260.0, 265.0):
        P = plane_pts(TKf[(TKf[..., 0].min(1) <= xs) & (TKf[..., 0].max(1) >= xs)], xs)
        Wm, Hm = 2 * np.abs(P[:, 1]).max(), P[:, 2].max() - P[:, 2].min()
        i = int(np.argmin(np.abs(x - xs)))
        xc.append(dict(x160=xs, mesh_hw=round(float(Hm / Wm), 4), loft_hw=round(float(G["H"][i] / G["W"][i]), 4),
                       mesh_W=round(float(Wm), 3), mesh_H=round(float(Hm), 3), keel=round(float(P[:, 2].min()), 3),
                       loft_bottom=round(float(G["bottom"][i]), 3)))
    gate("HW-X loft = mesh at the clean x160 255/260/265 (|H/W| <= 0.003, |keel - loft bottom| <= 0.02)",
         all(abs(c["mesh_hw"] - c["loft_hw"]) <= 0.003 and abs(c["keel"] - c["loft_bottom"]) <= 0.02 for c in xc), xc)

    # ---- E
    def e_at(T, xs, sc=1.0, t=tab):
        P = plane_pts(T[(T[..., 0].min(1) <= xs) & (T[..., 0].max(1) >= xs)], xs)
        P = P[np.abs(P[:, 1]) < 0.875 * sc]
        return float(P[:, 2].min() - t)
    E = [e_at(TKf, xs) for xs in (256.25, 263.74)]
    e_ok = all(E_LO <= v <= E_HI for v in E)
    gate(f"E seated centre band |y| < 0.875 at x160 256.25 / 263.74: {E_LO}-{E_HI}", e_ok, [round(v, 3) for v in E])

    # ---- FAIR
    lo, hi = 52 * S, 138 * S
    def zmin_range(T):
        k = (T[..., 0].max(1) >= lo) & (T[..., 0].min(1) <= hi)
        V = T[k].reshape(-1, 3)
        V = V[(V[:, 0] >= lo) & (V[:, 0] <= hi)]
        i = int(np.argmin(V[:, 2]))
        return float(V[i, 2]), V[i].round(3).tolist()
    fk, pk = zmin_range(TKf)
    fb, pb = zmin_range(TB)
    fair = min(fk, fb) - tab
    gate(f"FAIR min fuselage z over x160 {lo:.1f}-{hi:.1f} minus the table >= {FAIR_MIN}", fair >= FAIR_MIN,
         dict(kit=round(fk - tab, 3), kit_at=pk, base_skin=round(fb - tab, 3), base_at=pb, gated=round(fair, 3)))

    # ---- L
    TP = tris(KIT, 1.0, is_tailplane)
    V = TP.reshape(-1, 3)
    ym = np.abs(V[:, 1]).max()
    tip = V[np.abs(V[:, 1]) >= ym - 0.05]
    Lv = float(tip[:, 2].mean() - tab)
    gate(f"L tailplane tip (tip-face vertex mean z) minus the table <= {L_MAX} (ACAP {L_MIN}-{L_MAX})", L_MIN <= Lv <= L_MAX,
         dict(L=round(Lv, 3), tip_z=[round(float(tip[:, 2].min() - tab), 3), round(float(tip[:, 2].max() - tab), 3)],
              n=int(len(tip)), y_tip=round(float(ym), 3)))

    # ---- K
    ft = fin_trim(KIT)
    K = float(TKf[..., 2].max() - tab)
    gate(f"K fin top minus the table {K_NOM} +- {K_TOL}", abs(K - K_NOM) <= K_TOL,
         dict(K=round(K, 3), fin_top=round(float(TKf[..., 2].max()), 4), fd1=ft["fin_top_after"]))

    # ---- CROWN
    dcl = float(np.abs(G["crown"] - G0["crown"]).max())
    xm_ = np.arange(5.0, 440.0, 1.0)
    kb, cb = keel_crown(TB, xm_)
    kr, cr = keel_crown(TR, xm_)
    ok_ = np.isfinite(cb) & np.isfinite(cr)
    dcm = float(np.abs(cb[ok_] - cr[ok_]).max())
    gate(f"CROWN change vs no-belly <= {CROWN_MAX} (loft every 2.5 mm; mesh y = 0 every 1 mm)", max(dcl, dcm) <= CROWN_MAX,
         dict(loft=round(dcl, 5), mesh=round(dcm, 5), n_mesh=int(ok_.sum())))

    # ---- HB
    dhb = float(np.abs(G["W"] - G0["W"]).max() / 2)
    dwl = float(np.abs(G["wl"] - G0["wl"]).max())
    mesh_hb = []
    for xs in np.r_[np.arange(20.0, 125.0, 5.0), np.arange(255.0, 435.0, 5.0)]:
        Pb = plane_pts(TB[(TB[..., 0].min(1) <= xs) & (TB[..., 0].max(1) >= xs)], xs)
        Pr = plane_pts(TR[(TR[..., 0].min(1) <= xs) & (TR[..., 0].max(1) >= xs)], xs)
        if len(Pb) and len(Pr):
            ib, ir = int(np.argmax(np.abs(Pb[:, 1]))), int(np.argmax(np.abs(Pr[:, 1])))
            mesh_hb.append((xs, abs(abs(Pb[ib, 1]) - abs(Pr[ir, 1]))))
    dhm = max(v for _, v in mesh_hb)
    gate(f"HB half-breadth change <= {HB_MAX} and its waterline change <= {WL_MAX} (loft); mesh half-breadth outside x160 125-255",
         dhb <= HB_MAX and dwl <= WL_MAX and dhm <= HB_MAX, dict(loft_hb=round(dhb, 5), loft_wl=round(dwl, 5),
                                                                mesh_hb=round(dhm, 5), n_mesh=len(mesh_hb)))

    # ---- SLOPE
    u = np.arange(0.0, 445.0, 0.1)
    def an_slope(stx, dlt=DELTA, part=None):
        g = np.abs(np.diff(dlt * wfun(u, stx))) / 0.1
        um = (u[1:] + u[:-1]) / 2
        if part == "fwd":
            g = g[um < stx[1]]
        elif part == "aft":
            g = g[um > stx[2]]
        return float(g.max())
    sa = an_slope(st)
    sf, sa_aft = an_slope(st, part="fwd"), an_slope(st, part="aft")
    db = G["bottom"] - G0["bottom"]
    sl = float(np.abs(np.diff(db) / np.diff(x)).max())
    xs5 = np.arange(5.0, 440.0, 1.0)
    dk = kb - kr
    okk = np.isfinite(dk) & ((xs5 <= 125.0) | (xs5 >= 255.0))
    smesh = []
    for i in range(len(xs5) - 5):
        if okk[i] and okk[i + 5]:
            smesh.append(abs(dk[i + 5] - dk[i]) / 5.0)
    sm = float(max(smesh))
    gate(f"SLOPE blend slope <= {SLOPE_MAX} mm/mm (analytic, loft FD, mesh keel difference outside x160 125-255)",
         max(sa, sl, sm) <= SLOPE_MAX, dict(analytic=round(sa, 4), fwd_blend=round(sf, 4), aft_blend=round(sa_aft, 4),
                                            loft=round(sl, 4), mesh=round(sm, 4)))

    # ---- MONO
    ka = x >= 270.0
    bl = G["bottom"][ka]
    loft_mono = float(np.diff(bl).min())
    km = xs5 >= 270.0
    kz = kb[km]
    kz = kz[np.isfinite(kz)]
    mesh_mono = float(np.diff(kz).min())
    gate("MONO tail upsweep: loft bottom and mesh keel (y = 0) non-decreasing for x160 >= 270 (mesh tol 0.005 mm per 1 mm)",
         loft_mono >= -1e-9 and mesh_mono >= -0.005, dict(loft_min_step=round(loft_mono, 5), mesh_min_step=round(mesh_mono, 5),
                                                          x_end=float(xs5[km][np.isfinite(kb[km])][-1])))

    # ---- SIDE
    x_m, k_m, c_m = acap_side()
    so = side_offset(TKf, tab, x_m, k_m, c_m)
    i260 = int(np.argmin(np.abs(x - 260.0)))
    Hb = float(G["H"][i260])
    gate(f"SIDE deskewed p.28 side keel, crown-registered (FD2 window x 39-45 m; keel_cr = model depth - ACAP depth per column, "
         f"+ = model keel low): |median| <= {SIDE_MAX} mm; loft barrel H vs p.28 side {SIDE_H}: |dH| <= {SIDE_MAX}",
         abs(so["keel_cr"]["median"]) <= SIDE_MAX and abs(Hb - SIDE_H) <= SIDE_MAX,
         dict(keel_cr=so["keel_cr"], acap_depth=so["acap_depth_median"], n=so["n"], H=round(Hb, 3), dH=round(Hb - SIDE_H, 3)))
    info("SIDE ground-registered keel (model keel - table - ACAP keel; carries the -1.00 stance; NOT the F5 'vs side 43.54' row)",
         dict(so["keel_gr"], acap_keel_mm=round(float(np.median(k_m)) * MMPM, 3), E_max=E_HI))
    # ---- FRONT (J-9d)
    fs = front_sheet(TKf, tab, OUTJ.parent / "c31_front_sheet.png", "C31 kit")
    gate(f"FRONT J-9d deskewed ACAP p.28 front sheet, C31 barrel section H/W measured on the sheet {HW_LO:.3f}-{HW_HI:.3f} "
         f"(x160 {'/'.join(str(int(v)) for v in FRONT_X)})", all(HW_LO <= f["sheet_hw"] <= HW_HI for f in fs),
         dict(stations=fs, sheet=str(OUTJ.parent / "c31_front_sheet.png")))
    info("F5-TP (FINAL-J3 J3-1, C32 INFO, no gate): tailplane tip upper z on the deskewed ACAP p.28 front sheet vs the model "
         "(above the table, 1:160 mm)", tp_front(TP, tab, OUTJ.parent / "c31_f5tp_sheet.png"))
    # ================================================================ controls
    # run9 (C30, 1:200) x1.25
    t9 = TABLE_C30
    T9 = tris(RUN9, 1.25, lambda T: not is_tailplane(T))
    fs9 = front_sheet(T9, t9 * 1.25, OUTJ.parent / "c31_front_sheet_ctl_c30.png", "C30 run9 x1.25 (control)", (0, 0, 220))
    control("FRONT J-9d the C30 section (run9 x1.25)", all(HW_LO <= f["sheet_hw"] <= HW_HI for f in fs9), fs9)
    E9 = [e_at(T9, xs, 1.0, t9 * 1.25) for xs in (256.25, 263.74)]
    control("E run9 x1.25 (C30 belly, no C31 drop)", all(E_LO <= v <= E_HI for v in E9), [round(v, 3) for v in E9])
    so9 = side_offset(T9, t9 * 1.25, x_m, k_m, c_m)
    control("SIDE run9 x1.25 (crown-registered keel)", abs(so9["keel_cr"]["median"]) <= SIDE_MAX, so9["keel_cr"])
    # -2.70 lobe-only (stance 0, fairing piggy-backed -2.70): H + 1.00, keel unchanged, fairing measured + 1.15 + 1.00 - 2.70
    hw27 = [float((G["H"][i] + (2.70 - DELTA)) / G["W"][i]) for i in idx]
    f27 = fair + FAIR + STANCE - 2.70
    control("HW -2.70 lobe-only", all(HW_LO <= v <= HW_HI for v in hw27), [round(v, 4) for v in hw27[:1]] + ["x10"])
    control("FAIR -2.70 lobe-only", f27 >= FAIR_MIN, round(f27, 3))
    # overdeep -3.15 lobe (stance -1.00): keel and H move 1.45 more
    Eo = [v - (3.15 - DELTA) for v in E]
    hwo = [float((G["H"][i] + (3.15 - DELTA)) / G["W"][i]) for i in idx]
    control("E overdeep -3.15", all(E_LO <= v <= E_HI for v in Eo), [round(v, 3) for v in Eo])
    control("HW overdeep -3.15", all(HW_LO <= v <= HW_HI for v in hwo), [round(v, 4) for v in hwo[:1]] + ["x10"])
    soo = side_offset(TKf, tab, x_m, k_m, c_m, lambda x160: -(3.15 - DELTA) * float(wfun(x160, st)))
    control("SIDE overdeep -3.15 (crown-registered keel)", abs(soo["keel_cr"]["median"]) <= SIDE_MAX, soo["keel_cr"])
    so27 = side_offset(TKf, tab, x_m, k_m, c_m, lambda x160: -(2.70 - DELTA) * float(wfun(x160, st)))
    control("SIDE -2.70 lobe-only (crown-registered keel; F5 table +0.67)", abs(so27["keel_cr"]["median"]) <= SIDE_MAX,
            so27["keel_cr"])
    sob = side_offset(TKf, tab, x_m, k_m, c_m, lambda x160: DELTA * float(wfun(x160, st)))
    control("SIDE no belly (crown-registered keel)", abs(sob["keel_cr"]["median"]) <= SIDE_MAX, sob["keel_cr"])
    # premature aft fade 270 -> 290
    sp = an_slope((st[0], st[1], 270.0, 290.0))
    control("SLOPE premature aft fade 270 -> 290", sp <= SLOPE_MAX, dict(analytic=round(sp, 4)))
    # Delta on profile() (real build PROF)
    dwp = float(np.abs(GP["wl"] - G0["wl"]).max())
    dhp = float(np.abs(GP["W"] - G0["W"]).max() / 2)
    control("HB Delta applied to profile() (build PROF)", dhp <= HB_MAX and dwp <= WL_MAX,
            dict(wl=round(dwp, 4), hb=round(dhp, 5), mode=gp["mode"]))
    # fin restore omitted: the FD1 trim takes the full 1.00 x 1.25 (stretch 0)
    Kc = K - FIN
    control("K fin restore omitted (C31_FIN_STRETCH 0)", abs(Kc - K_NOM) <= K_TOL, round(Kc, 3))
    # F8-LIFT D-C31-F8-4: the FD1 source check must refuse a base kit whose aft (fin) bodies differ (--fd1-ctl, run65kit: ramp +1.00)
    if "--fd1-ctl" in sys.argv:
        cb = Path(sys.argv[sys.argv.index("--fd1-ctl") + 1])
        dc = fd1_base_diff(KIT, cb)
        control(f"FD1 source: --fd1-log {cb.name}.log (aft bodies differ)", not dc, dict(differ=len(dc), first=dc[:2]))

    OUTJ.write_text(json.dumps(R, indent=1, default=float))
    print(f"C31 BELLY RESULT: {'PASS' if not FAILS else 'FAIL ' + str(FAILS)} -> {OUTJ}")
    sys.exit(0 if not FAILS else 1)


if __name__ == "__main__":
    main()
