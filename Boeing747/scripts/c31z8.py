"""C31 Z8 R10 / R11 tail and fin likeness gates at 1:160, with the FINAL-J J-9a / J-9b amendments (c31-ruling.txt).

Measurement engine: c30g10_ff34 (deskewed ACAP p.28, +0.391 deg, FF7a registration, ref2 fitted pinhole). The C31 kit is
brought into the C30 1:200 page frame by the exact inverse of the C31 factor (x 1 / K about the C29 origin, K = 1.25); every
distance is reported back in 1:160 model mm (x K) against the C31 limits.

ONE pinned frame (J-9a): the FF34 true-ground frame = (nose x, TABLE_Z = lowest tyre point of the installed gear), used by the
tailplane (FF3c) and the fin (FF4d); the gate asserts one transform hash for both.
  Control: a tail-only frame offset of +0.69 (D4 p.28 keel bias) must FAIL the hash check.
R10 tailplane:
  - side (FF3c side), per hand and per edge (upper / lower), signed and two-sided, root and tip thirds; root-z registration
    searched in [-0.80, +1.80] (1:160, step 0.05); gate per edge: median <= 0.5625, p90 <= 1.125.
  - plan (FF3c plan), PORT MASTER: both model hands against the port ACAP half; LE and TE median <= 0.5625, p90 <= 1.125.
  - exact Y-mirror: model tailplane (|y| > 9.5) vs its own y-mirror, two-sided vertex-to-SURFACE Hausdorff <= 0.02.
  - port fingerprints: >= 3 stations where the ACAP halves differ by >= 0.10 and the model follows port (per-edge split INFO).
  - Controls (must FAIL): starboard master (a tailplane built to the starboard ACAP half -> port fingerprint); root z -1.20; a
    removed edge (tailplane deleted); a 0.10 asymmetric perturbation (mirror); run4a tail unchanged (kit A, J-9a); the frame
    hash (+0.69).
  - Fallbacks (ordered, J-9a): (1) dihedral correction dG = atan((e_tip - e_root) / b_semi), |dG| <= 1.5 deg, only when the
    tip-vs-root split of the per-edge error is >= 0.50; (2) the numbered residual R10-S with per-edge numbers.
R11 fin:
  - FF4d side fin LE / TE (h 10.6-19.0 m) median <= 0.5625, p90 <= 1.00 (1:160); tip chord 26.50 +- 0.375.
  - ref2 re-registered to the UPPER fuselage (J-9b): rigid (dx, dz) so that the crown line over the fin-root station span and the
    fin-root LE coincide with run4 (the camera's fit frame). Gate rows 150-175 <= 4.0 px; rows 200-250 ladder (1) <= 4.0 px PASS,
    (2) lower-fin LE forward shear, (3) the named residual R11-L row by row.
  - Controls (must FAIL): no ramp (run56ctl_noramp); apex clipped (top -4.0: tip chord, FF4d, rows); wrong chord (TE + 9.0); a
    sheet missing row 250 (5-row count).
  - Ladders are evaluated in-script (no geometry change): R10 (1) dG -1.5..+1.5 deg about the root chord line; R11 rows 150-175
    ramp 0.70 / 1.30; rows 200-250 J-9b (2) lower-fin shear d 0.50 and d = row-250 excess x 0.309, in the ruled (forward) and
    the reverse (aft) sense.
  - D-C31-J9-1: ref2 x registration stays on the pinned nose frame (dz from the crown fit); an x fit on the fin-root LE would
    cancel the step (2) shear and is reported as INFO.
FINAL-J4 (supersedes the J3-2 +0.50 and the R11 +1.00 ramp): the tip-exact fin (C31_FIN_DX 0.64 = +0.80 installed, ramp -0.80).
  Expectations (+-0.03 / +-0.10 px of the J4 probe): FF4d LE 0.124/0.350, TE 0.418/0.830, signed LE -0.057 / TE +0.043; rows
  3.94/4.74/4.99/5.70/8.55; R11-U row 175 <= 4.99; R11-L <= 5.24/5.95/8.80; tip chord 26.538 +- 0.02. Controls (must FAIL): no
  ramp (C30 fin), run70case kit row 150, fin +1.25 on the J4 fin (= dx +2.05 / ramp -0.80, G-SC L), shear d 0.50 on the J4 fin
  (d 1.00 if neither row 225 nor 250 fails), registration re-read, apex clipped, wrong chord, missing row 250.
Usage: PY c31z8.py KIT OUT [--noramp KIT_NORAMP] [--run4a KIT_A] [--built KIT_RUN70CASE] [--sheet]
"""
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import c30g10_ff34 as FF  # noqa: E402

KC = 1.25                               # C31 factor (1:200 -> 1:160)
LIM = dict(tp_med=0.5625, tp_p90=1.125, fin_med=0.5625, fin_p90=1.00, ref2_px=4.0, mirror=0.02, fp_diff=0.10, fp_n=3,
           split=0.50, dG_max=1.5)
RZ_WIN = (-0.80, 1.80, 0.05)            # J-9a root-z search window (1:160)
TAIL_OFFSET_CTL = 0.69                  # J-9a hash control
LINES, BAD = [], [0, 0]


def out(s):
    print(s)
    LINES.append(s)


def gate(name, ok, d):
    out(f"GATE {name}: {'PASS' if ok else 'FAIL'} {d}")
    BAD[0] += 0 if ok else 1
    return bool(ok)


def control(name, gate_passed, d):
    out(f"CONTROL {name}: {'PASS -> NEGATIVE CONTROL BAD' if gate_passed else 'FAIL -> NEGATIVE CONTROL OK'} {d}")
    BAD[1] += 1 if gate_passed else 0


def info(name, d):
    out(f"INFO {name}: {d}")


def load_scaled(kit):
    ms, d = FF.load(kit)
    for k in ms:
        ms[k] = ms[k].copy()
        ms[k].vertices = np.asarray(ms[k].vertices) / KC
    return ms, d


# ------------------------------------------------------------------ pinned frame
def pinned_frame(ms):
    nose, table = FF.frame(ms)
    fr = dict(nose_x=round(nose, 6), table_z=round(table, 6), scale=1 / KC)
    return fr, hashlib.sha256(json.dumps(fr, sort_keys=True).encode()).hexdigest()


class Pin:
    """FF.frame replacement: returns the pinned frame (optionally offset for one consumer) and logs the transform hash used."""
    def __init__(self, fr):
        self.fr, self.used, self.off = fr, {}, {}

    def use(self, who):
        def f(_ms):
            fr = dict(self.fr)
            fr["table_z"] = round(fr["table_z"] + self.off.get(who, 0.0), 6)
            self.used[who] = hashlib.sha256(json.dumps(fr, sort_keys=True).encode()).hexdigest()
            return fr["nose_x"], fr["table_z"]
        FF.frame = f


# ------------------------------------------------------------------ R10 side tailplane, per hand / edge
def acap_side_loop(mask):
    reg = FF.REG["side"]; s = FF.K * reg["s"]
    c0, c1, r0, r1 = FF.SIDE_TP_WIN
    cols = np.arange(c0, c1 + 1)
    lo = np.full(len(cols), np.nan); up = lo.copy()
    for i, c in enumerate(cols):
        rr = [q for q in FF.runs(mask[r0:r1, c], 0, r1 - r0) if q[1] - q[0] + 1 >= 4]
        if rr and rr[-1][1] - rr[-1][0] + 1 <= 22:
            lo[i] = r0 + (rr[-1][0] + rr[-1][1]) / 2
            if len(rr) >= 2 and rr[-2][1] - rr[-2][0] + 1 <= 22 and lo[i] - (r0 + (rr[-2][0] + rr[-2][1]) / 2) <= 30:
                up[i] = r0 + (rr[-2][0] + rr[-2][1]) / 2
    ok = FF.robust_track(cols, lo, deg=2, tol=3.0); lo[~ok] = np.nan
    ok = FF.robust_track(cols, up, deg=1, tol=3.0); up[~ok] = np.nan
    return cols, (reg["ground_row"] - lo) / s, (reg["ground_row"] - up) / s


def side_tail(ms, mask, dz160=0.0, drop=False, T=None):
    """per hand (port y<0, stbd y>0) and edge: signed (model - ACAP) and two-sided distances in 1:160 mm."""
    reg = FF.REG["side"]; s = FF.K * reg["s"]
    nose, table = FF.frame(ms)
    cols, za_lo, za_up = acap_side_loop(mask)
    x = (cols - reg["nose_col"]) / s + nose
    T = FF.tris(ms, FF.is_tailplane) if T is None else T
    if drop:
        T = T[:0]
    res = {}
    for hand, sg in (("port", -1), ("stbd", 1)):
        if len(T):
            zmn, zmx = FF.section_extent(T, 0, x, 2, keep=lambda P: sg * P[:, 1] > 9.0)
        else:
            zmn = zmx = np.full(len(x), np.nan)
        for edge, za, zm in (("lower", za_lo, zmn), ("upper", za_up, zmx)):
            zmod = zm - table + dz160 / KC
            both = np.isfinite(za) & np.isfinite(zmod)
            d = FF.two_sided(np.c_[x, zmod], np.c_[x, za]) * KC
            sgn = (zmod - za) * KC
            idx = np.nonzero(both)[0]
            n3 = max(len(idx) // 3, 1)
            e_root = float(np.median(sgn[idx[:n3]])) if len(idx) else float("nan")
            e_tip = float(np.median(sgn[idx[-n3:]])) if len(idx) else float("nan")
            cov = both.sum() / max(np.isfinite(za).sum(), 1)
            res[f"{hand} {edge}"] = dict(median=round(float(np.median(d)), 3), p90=round(float(np.percentile(d, 90)), 3),
                                         signed=round(float(np.nanmedian(sgn[both])), 3) if both.any() else None,
                                         e_root=round(e_root, 3), e_tip=round(e_tip, 3), split=round(e_tip - e_root, 3),
                                         coverage=round(float(cov), 3), n=int(both.sum()))
    ok = all(v["median"] <= LIM["tp_med"] and v["p90"] <= LIM["tp_p90"] and v["coverage"] >= FF.TOL["cover"] for v in res.values())
    return ok, res


def side_search(ms, mask, T=None):
    best = None
    for dz in np.arange(RZ_WIN[0], RZ_WIN[1] + 1e-9, RZ_WIN[2]):
        ok, r = side_tail(ms, mask, dz, T=T)
        score = float(np.median([v["median"] for v in r.values()]))
        if best is None or score < best[0] - 1e-9:
            best = (score, round(float(dz), 2), ok, r)
    return best


# ------------------------------------------------------------------ R10 plan tailplane, port master
def plan_edges(ms, mask, T=None):
    """ACAP plan LE/TE per half (x at |y|) and model LE/TE per hand at the same |y| (1:200 frame)."""
    reg = FF.REG["plan"]; s = FF.K * reg["s"]
    nose, _ = FF.frame(ms)
    T = FF.tris(ms, FF.is_tailplane) if T is None else T
    ay = np.arange(16.0, 55.0 + 1e-9, 0.25)
    acap, model = {}, {}
    for half, sg in (("stbd", 1), ("port", -1)):
        rows = reg["centre_row"] - sg * ay * s
        r_i = np.round(rows).astype(int)
        le_c, te_c, _ = FF.acap_edges(mask, r_i, 1700, 2080)
        acap[half] = dict(LE=(le_c - reg["nose_col"]) / s + nose, TE=(te_c - reg["nose_col"]) / s + nose,
                          y=(reg["centre_row"] - r_i) / s * sg)
        if len(T):
            mn, mx = FF.section_extent(T, 1, sg * acap[half]["y"], 0, keep=lambda P: P[:, 0] > 255.0)
        else:
            mn = mx = np.full(len(ay), np.nan)
        model[half] = dict(LE=mn, TE=mx)
    return acap, model


def plan_gate(acap, model, master="port"):
    res = {}
    for hand in ("port", "stbd"):
        for e in ("LE", "TE"):
            xa, xm, y = acap[master][e], model[hand][e], acap[master]["y"]
            both = np.isfinite(xa) & np.isfinite(xm)
            d = FF.two_sided(np.c_[xm, y], np.c_[xa, y]) * KC
            res[f"{hand} {e}"] = dict(median=round(float(np.median(d)), 3), p90=round(float(np.percentile(d, 90)), 3),
                                      signed=round(float(np.nanmedian((xm - xa)[both])) * KC, 3) if both.any() else None,
                                      coverage=round(float(both.sum() / max(np.isfinite(xa).sum(), 1)), 3))
    ok = all(v["median"] <= LIM["tp_med"] and v["p90"] <= LIM["tp_p90"] and v["coverage"] >= FF.TOL["cover"] for v in res.values())
    return ok, res


def fingerprints(acap, model, master="port"):
    """stations (every 1.0 |y|) where the ACAP halves differ by >= 0.10 (1:160) on LE or TE; the model (mean of hands) must be
    closer to the master half than to the other half."""
    other = "stbd" if master == "port" else "port"
    rows = []
    for e in ("LE", "TE"):
        a_m, a_o = acap[master][e], acap[other][e]
        m = np.nanmean(np.c_[model["port"][e], model["stbd"][e]], 1)
        y = np.abs(acap[master]["y"])
        for k in range(0, len(y), 4):
            if not (np.isfinite(a_m[k]) and np.isfinite(a_o[k]) and np.isfinite(m[k])):
                continue
            diff = abs(a_m[k] - a_o[k]) * KC
            if diff >= LIM["fp_diff"]:
                rows.append(dict(edge=e, y=round(float(y[k]) * KC, 2), hand_diff=round(diff, 3),
                                 to_master=round(abs(m[k] - a_m[k]) * KC, 3), to_other=round(abs(m[k] - a_o[k]) * KC, 3)))
    follows = [r for r in rows if r["to_master"] < r["to_other"]]
    return len(follows) >= LIM["fp_n"], rows, len(follows)


def rot_tail(T, dg, y_root=9.0):
    """evaluation-only dihedral change dg (deg, + = tip up) of the exposed tailplane (|y| > y_root), pivot on the root chord line
    at |y| = y_root (z = median z of the |y| 9-10 band); the side gate's root-z search absorbs any uniform z offset."""
    T = T.copy(); a = math.radians(dg)
    ay = np.abs(T[..., 1]); sg = np.sign(T[..., 1]); z = T[..., 2]
    z0 = float(np.median(T[(ay > y_root) & (ay < y_root + 1.0)][..., 2]))
    dy, dz = ay - y_root, z - z0
    ny = y_root + dy * math.cos(a) - dz * math.sin(a); nz = z0 + dz * math.cos(a) + dy * math.sin(a)
    sel = ay > y_root
    T[..., 1] = np.where(sel, sg * ny, T[..., 1]); T[..., 2] = np.where(sel, nz, z)
    return T


def mirror_hausdorff(T, y_min=9.5):
    """exact Y-mirror of the tailplane (triangles with every |y| > y_min, outside the tail-cone body): two-sided
    vertex-to-SURFACE Hausdorff between the tailplane and its own y-mirror (1:160 mm).  Vertex-to-vertex is not used: the two
    hands are triangulated independently by the booleans, so equal surfaces need not share vertices."""
    import trimesh
    T = T[(np.abs(T[..., 1]) > y_min).all(1)]
    V = T.reshape(-1, 3); F = np.arange(len(V)).reshape(-1, 3)
    m = trimesh.Trimesh(V, F, process=False)
    W = V * np.array([1, -1, 1])
    mw = trimesh.Trimesh(W, F[:, ::-1], process=False)
    from trimesh.proximity import closest_point
    d1 = closest_point(m, W[::3])[1]; d2 = closest_point(mw, V[::3])[1]
    return float(max(d1.max(), d2.max())) * KC


# ------------------------------------------------------------------ R11 fin
CROWN_BAND = (5.0, 6.0)      # |y| band of the upper fuselage beside the fin (1:200 frame): outside the fin root + fillet
                             # (fin half-width 3.54 at 0.7 above the crown), clean on run4 from the fin root LE to x 320
FIN_ROOT_H = 1.50            # fin-root LE station: height above the centreline crown just ahead of the fin (1:200)
CROWN_AHEAD = (245.0, 255.0) # centreline crown reference span ahead of the fin (run4 x, 1:200)


def crown_line(ms, xs):
    T = FF.tris(ms, lambda k, m: k.startswith("Fuselage_Aft"))
    _, zmx = FF.section_extent(T, 0, xs, 2, keep=lambda P: (np.abs(P[:, 1]) >= CROWN_BAND[0]) & (np.abs(P[:, 1]) <= CROWN_BAND[1]))
    return zmx


def centre_crown(ms, xs):
    T = FF.tris(ms, lambda k, m: k.startswith("Fuselage_Aft"))
    _, zmx = FF.section_extent(T, 0, xs, 2, keep=lambda P: np.abs(P[:, 1]) < 0.5)
    return float(np.nanmedian(zmx))


def fin_root_le(ms, z):
    T = FF.tris(ms, lambda k, m: k.startswith("Fuselage_Aft"))
    mn, _ = FF.section_extent(T, 2, np.array([z]), 0, keep=lambda P: (np.abs(P[:, 1]) < 1.0) & (P[:, 0] > 240.0))
    return float(mn[0])


_R4 = {}


def run4_ms():
    if not _R4:
        _R4["ms"] = FF.load(FF.RUN4)[0]
    return _R4["ms"]


def crown_registration(ms):
    """J-9b: rigid registration (1:200 frame) of the C31 UPPER fuselage onto run4 (the ref2 camera's fit frame):
    dz = median crown-line difference over the fin-root station span (|y| 5-6 band, run4 fin-root LE .. +40, the fin-root
    station read at FIN_ROOT_H above the centreline crown); dx = 0 (pinned nose frame); the fin-root-LE x fit is INFO."""
    r4 = run4_ms()
    xa = np.linspace(*CROWN_AHEAD, 11)
    zc4 = centre_crown(r4, xa)
    le4 = fin_root_le(r4, zc4 + FIN_ROOT_H)
    xs4 = np.linspace(le4, le4 + 40.0, 21)
    c4 = crown_line(r4, xs4)
    dx, dz = 0.0, zc4 - centre_crown(ms, xa)
    for _ in range(6):
        le5 = fin_root_le(ms, zc4 + FIN_ROOT_H - dz)
        dx = le4 - le5
        c5 = crown_line(ms, xs4 - dx)
        dz = float(np.nanmedian(c4 - c5))
    res = c4 - crown_line(ms, xs4 - dx) - dz
    # x stays on the pinned frame (nose, the camera's own x fit): an x fit on the fin-root LE would cancel the J-9b step (2)
    # lower-fin shear (which moves exactly that LE) and the C30 FINAL-F lower-fin LE move; it is reported as INFO
    # (deviation D-C31-J9-1).  dz is the crown-line fit over the fin-root station span.
    return dict(dx=0.0, dz=round(dz, 4), dx_finroot_le_info=round(dx, 4), fin_root_le_run4=round(le4, 3), crown_run4=round(zc4, 3),
                fin_root_station_span=[round(float(xs4[0]), 2), round(float(xs4[-1]), 2)],
                crown_resid_p90=round(float(np.nanpercentile(np.abs(res), 90)), 4), crown_n=int(np.isfinite(res).sum()))


# FINAL-J3 J3-2 datum fix: the ref2 crown registration is PINNED to its run70case values (run4 x-span of the fin-root station,
# crown z, dz; dx stays 0 on the pinned nose frame) - the fuselage did not change, so its registration must not follow the moved
# fin root.  Stored in the case manifest (c31case code constants, M6) and hashed (reg_hash).  Control: a re-read at the moved
# fin root (crown_registration) must change the hash.
Z8_CROWN_REG = {"dx": 0.0, "dz": 0.0318, "dx_finroot_le_info": -1.3986, "fin_root_le_run4": 266.111, "crown_run4": 43.791, "fin_root_station_span": [266.11, 306.11]}
# FINAL-J4 residuals and expectations (1:160; ref2 px). J4-2 (c) replaces the J3-2 ones: the tip-exact fin (C31_FIN_DX 0.64 =
# +0.80 installed, C31_FIN_RAMP -0.80), probe on run65kit with this script's own FF4d / ref2 / tip-chord code (finalj4/j4probe).
R10S_REC = {"lower": (2.134, 3.99), "upper": (0.67, 1.429)}     # J3-1 R10-S as built (root-z 0), both hands
R10S_TOL = 0.05
R11U_MAX = 4.99                                                 # J4-2 (c) R11-U: row 175 4.74 px, guard <= 4.99
R11L_REC = {200: 4.99, 225: 5.70, 250: 8.55}                    # J4-2 (c) R11-L recorded at the tip-exact fin
R11L_TOL = 0.25                                                 # guards 5.24 / 5.95 / 8.80
J4_FF4D = {"LE": (0.124, 0.350), "TE": (0.418, 0.830)}          # J4 probe (median, p90), each +-0.03
J4_SIGNED = {"LE": -0.057, "TE": 0.043}                          # J4 probe signed model - ACAP, each +-0.03
J4_FF4D_TOL = 0.03
J4_ROWS = {150: 3.94, 175: 4.74, 200: 4.99, 225: 5.70, 250: 8.55}   # J4 probe rows, each +-0.10 px
J4_ROWS_TOL = 0.10
J4_TIP_CHORD = (26.538, 0.02)                                   # J4-2 (c) tip chord expectation
FIN_CTL_DX = 1.25                                               # J4-3: J3-2 'fin +1.25' re-based to dx +2.05 / ramp -0.80
GSC_L = (441.6, 0.5)                                            # G-SC R1 length (c31sc), evaluated in-script for that control
REG_KEYS = ("dx", "dz", "fin_root_le_run4", "crown_run4", "fin_root_station_span", "dx_finroot_le_info")


def reg_hash(reg):
    return hashlib.sha256(json.dumps({k: reg[k] for k in REG_KEYS}, sort_keys=True).encode()).hexdigest()


def pinned_registration(ms):
    """J3-2: the pinned registration; dz re-measured over the PINNED model-frame span (run4 span - dx_info) is INFO only."""
    reg = dict(Z8_CROWN_REG)
    r4 = run4_ms()
    xs4 = np.linspace(*reg["fin_root_station_span"], 21)
    c4 = crown_line(r4, xs4)
    c5 = crown_line(ms, xs4 - reg["dx_finroot_le_info"])
    reg["dz_remeasured_on_pinned_span_info"] = round(float(np.nanmedian(c4 - c5)), 4)
    reg["sha256"] = reg_hash(reg)
    return reg


def r10s_guard(r):
    """J3-1: every per-hand / per-edge median and p90 <= the recorded R10-S value + 0.05."""
    bad = [k for k, v in r.items() if v["median"] > R10S_REC[k.split()[1]][0] + R10S_TOL or v["p90"] > R10S_REC[k.split()[1]][1] + R10S_TOL]
    return not bad, bad


def r11_checks(dd, rf):
    """J4-2 (c) row and FF4d checks on one evaluated fin; returns dict of booleans + detail."""
    need = (150, 175, 200, 225, 250)
    miss = [r for r in need if r not in dd or not np.isfinite(dd[r])]
    c = dict(missing=miss)
    c["row150"] = not miss and abs(dd[150]) <= LIM["ref2_px"]
    c["r11u"] = not miss and dd[175] <= R11U_MAX
    c["r11l"] = not miss and all(dd[r] <= R11L_REC[r] + R11L_TOL for r in (200, 225, 250))
    c["rows_expect"] = not miss and all(abs(dd[r] - J4_ROWS[r]) <= J4_ROWS_TOL for r in need)
    c["ff4d_expect"] = all(abs(rf[e]["median"] - J4_FF4D[e][0]) <= J4_FF4D_TOL and abs(rf[e]["p90"] - J4_FF4D[e][1]) <= J4_FF4D_TOL
                           and rf[e]["signed"] is not None and abs(rf[e]["signed"] - J4_SIGNED[e]) <= J4_FF4D_TOL for e in ("LE", "TE"))
    c["r11l_rows"] = {r: (not miss) and dd[r] <= R11L_REC[r] + R11L_TOL for r in (200, 225, 250)}
    return c


def ref2_rows(ms, reg, rows=(150, 175, 200, 225, 250), clip_apex=None):
    shifted = {}
    for k, m in ms.items():
        if k.startswith("Fuselage_Aft"):
            mm = m.copy()
            v = np.asarray(mm.vertices) + np.array([reg["dx"], 0.0, reg["dz"]])
            if clip_apex is not None:
                v[:, 2] = np.minimum(v[:, 2], clip_apex)
            mm.vertices = v
            shifted[k] = mm
    ph = FF.photo_fin_le(rows); md = FF.model_fin_le_ref2(shifted, rows=rows, fin_ms=shifted)
    return {r: round(md[r] - ph[r], 2) for r in rows}


def fin_side(ms, mask, te_extra=0.0, fin_ms=None):
    sf, _ = FF.side_fin(ms, mask, te_extra=te_extra / KC, fin_ms=fin_ms)
    res = {}
    for e in ("LE", "TE"):
        d = sf[e]
        res[e] = dict(median=round(d["median_mm"] * KC, 3), p90=round(d["p90_mm"] * KC, 3), coverage=d["coverage"],
                      signed=None if d["signed_dx_model_minus_acap_mm"] is None else round(d["signed_dx_model_minus_acap_mm"] * KC, 3))
    ok = all(v["median"] <= LIM["fin_med"] and v["p90"] <= LIM["fin_p90"] and v["coverage"] >= FF.TOL["cover"] for v in res.values())
    return ok, res


RAMP_ZS = 90.81            # c30kit C31_FIN_RAMP_ZS (installed 1:160)
PX_MM = 0.309             # ruling px -> mm convention (J-9b, 1:160)


def _fin_xform(ms, fn):
    out = {}
    for k, m in ms.items():
        if not k.startswith("Fuselage_Aft"):
            out[k] = m
            continue
        mm = m.copy(); v = np.asarray(mm.vertices).copy()
        sel = (v[:, 0] > 255.0) & (np.abs(v[:, 1]) < 6.0)
        v[sel, 0] += fn(v[sel, 2])
        mm.vertices = v; out[k] = mm
    return out


def ramp_delta(ms, da):
    """evaluation-only: add da (1:160) to the fin ramp (0 at z_s, da at the fin top), as c30kit's linear ramp."""
    zs = RAMP_ZS / KC
    top = max(float(m.vertices[:, 2].max()) for k, m in ms.items() if k.startswith("Fuselage_Aft"))
    return _fin_xform(ms, lambda z: np.where(z > zs, da / KC * (z - zs) / (top - zs), 0.0))


def lower_shear(ms, d, zroot):
    """evaluation-only J-9b (2): lower-fin shear, 0 at z_s to d at the fin root (d < 0 = forward, as ruled; d > 0 = aft)."""
    zs = RAMP_ZS / KC
    return _fin_xform(ms, lambda z: np.where((z > zroot) & (z < zs), d / KC * (zs - z) / (zs - zroot), 0.0))


TIP_CHORD = (26.50, 0.375)   # Z8 R11 fin tip chord (1:160)


def clip_fin(ms, depth200):
    top = max(float(m.vertices[:, 2].max()) for k, m in ms.items() if k.startswith("Fuselage_Aft"))
    out = {}
    for k, m in ms.items():
        if k.startswith("Fuselage_Aft"):
            mm = m.copy(); v = np.asarray(mm.vertices).copy(); v[:, 2] = np.minimum(v[:, 2], top - depth200); mm.vertices = v
            out[k] = mm
        else:
            out[k] = m
    return out


def tip_chord(ms):
    """fin chord at top - 0.05 (1:160), |y| < 3.0 (1:160), as c30kit fin_geom."""
    T = FF.tris(ms, lambda k, m: k.startswith("Fuselage_Aft"))
    top = float(T[..., 2].max())
    mn, mx = FF.section_extent(T, 2, np.array([top - 0.05 / KC]), 0, keep=lambda P: np.abs(P[:, 1]) < 3.0 / KC)
    return round(float(mx[0] - mn[0]) * KC, 4)


def row_verdict(dd, need=(150, 175, 200, 225, 250)):
    if any(r not in dd or not np.isfinite(dd[r]) for r in need):
        return False, False, "missing rows " + str([r for r in need if r not in dd or not np.isfinite(dd[r])])
    a = all(abs(dd[r]) <= LIM["ref2_px"] for r in (150, 175))
    b = all(abs(dd[r]) <= LIM["ref2_px"] for r in (200, 225, 250))
    return a, b, ""


def main():
    kit, od = Path(sys.argv[1]), Path(sys.argv[2])
    od.mkdir(parents=True, exist_ok=True)
    arg = lambda k: Path(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else None  # noqa: E731
    R = {"gate": "Z8 R10/R11 (J-9a/b)", "kit": str(kit), "limits": LIM, "manifest_sha256": os.environ.get("C31_CASE_SHA")}
    ms, sdir = load_scaled(kit)
    mask = FF.ink_mask(FF.deskewed())[0]
    fr, fh = pinned_frame(ms)
    pin = Pin(fr)
    R["frame"] = dict(fr, sha256=fh)
    # ---- R10 side (pinned frame, tail consumer)
    pin.use("tail")
    sc, dz_best, ok_side, rside = side_search(ms, mask)
    ok0, r0 = side_tail(ms, mask, 0.0)
    R["side_best"] = dict(dz=dz_best, res=rside); R["side_dz0"] = r0
    acap, model = plan_edges(ms, mask)
    ok_plan, rplan = plan_gate(acap, model, "port")
    ok_fp, fprows, nfol = fingerprints(acap, model, "port")
    Ttp = FF.tris(ms, FF.is_tailplane)
    hd = mirror_hausdorff(Ttp)
    tail_hash = pin.used["tail"]
    # ---- R11 fin (pinned frame, fin consumer)
    pin.use("fin")
    ok_fin, rfin = fin_side(ms, mask)
    fin_hash = pin.used["fin"]
    reg = pinned_registration(ms)                       # J3-2: pinned to run70case (manifest), not re-read
    reg_read = crown_registration(ms)                   # re-read at the (moved) fin root: control / INFO only
    dd = ref2_rows(ms, reg)
    chk = r11_checks(dd, rfin)
    R.update(plan=rplan, fingerprints=fprows, mirror_hausdorff=hd, fin=rfin, crown_reg=reg, crown_reg_reread_info=reg_read,
             crown_reg_sha256=reg["sha256"], ref2_delta_px=dd, r11_checks=chk)
    gate("Z8-FRAME one pinned FF34 true-ground frame for FF3c and FF4d (J-9a)", tail_hash == fin_hash == fh,
         f"frame {fr} sha {fh[:12]}; tail {tail_hash[:12]} fin {fin_hash[:12]}")
    sb = "; ".join(f"{k} med {v['median']} p90 {v['p90']} signed {v['signed']} root {v['e_root']} tip {v['e_tip']} split {v['split']} cov {v['coverage']}"
                   for k, v in rside.items())
    info(f"Z8-R10 root-z EVALUATION (J3-1: a geometry move evaluated in-script, NOT a registration; window {RZ_WIN[:2]}): "
         f"best dz {dz_best:+.2f}, FF3c limits median <= {LIM['tp_med']} / p90 <= {LIM['tp_p90']} pass {ok_side}", sb)
    ok_r10s, bad_r10s = r10s_guard(r0)
    gate(f"Z8-R10 side: RESIDUAL R10-S (as built, root-z 0, dihedral 7.0; guard each per-hand / edge median and p90 <= recorded "
         f"{R10S_REC} + {R10S_TOL})", ok_r10s,
         "; ".join(f"{k} med {v['median']} p90 {v['p90']} signed {v['signed']} cov {v['coverage']}" for k, v in r0.items())
         + (f"; over guard {bad_r10s}" if bad_r10s else ""))
    gate(f"Z8-R10 FF3c plan tailplane, PORT master, both hands: median <= {LIM['tp_med']}, p90 <= {LIM['tp_p90']}", ok_plan,
         "; ".join(f"{k} med {v['median']} p90 {v['p90']} signed {v['signed']} cov {v['coverage']}" for k, v in rplan.items()))
    gate(f"Z8-R10 exact Y-mirror (vertex Hausdorff <= {LIM['mirror']})", hd <= LIM["mirror"], f"{hd:.4f}")
    gate(f"Z8-R10 port fingerprints (>= {LIM['fp_n']} stations with hand diff >= {LIM['fp_diff']}, model follows port)", ok_fp,
         f"{nfol}/{len(fprows)} follow port")
    for e in ("LE", "TE"):
        rr = [r for r in fprows if r["edge"] == e]
        npf = sum(r["to_master"] < r["to_other"] for r in rr)
        info(f"Z8-R10 fingerprints {e} (per-edge fingerprints are a C32 item, J3-1)",
             f"follow port {npf}/{len(rr)}, follow stbd {len(rr) - npf}/{len(rr)}; "
             f"stbd-following |y| {[r['y'] for r in rr if not r['to_master'] < r['to_other']]}")
    gate(f"Z8-R11 FF4d side fin LE/TE median <= {LIM['fin_med']}, p90 <= {LIM['fin_p90']}", ok_fin,
         "; ".join(f"{e} med {v['median']} p90 {v['p90']} signed {v['signed']} cov {v['coverage']}" for e, v in rfin.items()))
    gate(f"Z8-R11 FF4d at the tip-exact fin (dx +0.80 / ramp -0.80) vs the J4 probe (LE {J4_FF4D['LE']}, TE {J4_FF4D['TE']}, signed "
         f"{J4_SIGNED}, each +-{J4_FF4D_TOL})", chk["ff4d_expect"],
         "; ".join(f"{e} med {v['median']} p90 {v['p90']} signed {v['signed']}" for e, v in rfin.items()))
    gate(f"Z8-REG ref2 crown registration PINNED to run70case (manifest; J3-2)", reg_hash(Z8_CROWN_REG) == reg["sha256"],
         f"sha {reg['sha256'][:12]}; {Z8_CROWN_REG}; dz re-measured on the pinned span (INFO) {reg['dz_remeasured_on_pinned_span_info']}")
    gate(f"Z8-R11 ref2 fin LE row 150 <= {LIM['ref2_px']} px (pinned crown registration; J3-2)", chk["row150"],
         f"d px {dd}{(' missing ' + str(chk['missing'])) if chk['missing'] else ''}")
    gate(f"Z8-R11 ref2 rows within +-{J4_ROWS_TOL} px of the J4 probe {J4_ROWS}", chk["rows_expect"],
         f"{ {r: dd.get(r) for r in J4_ROWS} }")
    gate(f"Z8-R11 RESIDUAL R11-U (ACAP p.28 wins, J-9b (3); J4: row 175 recorded 4.74): row 175 <= {R11U_MAX} px", chk["r11u"],
         f"row 175 {dd.get(175)} px = {round(dd.get(175, float('nan')) / 1.72, 2)} mm fin-x (1.72 px/mm)")
    gate(f"Z8-R11 RESIDUAL R11-L (no shear, J3-3; J4 record): rows 200/225/250 <= recorded {R11L_REC} + {R11L_TOL} px", chk["r11l"],
         f"rows {[dd.get(r) for r in (200, 225, 250)]} px = {[round(dd.get(r, float('nan')) / 1.72, 2) for r in (200, 225, 250)]} mm "
         f"fin-x (1.72 px/mm) = {[round(dd.get(r, float('nan')) * PX_MM, 2) for r in (200, 225, 250)]} mm image (0.309 mm/px)")
    tc = tip_chord(ms)
    R["tip_chord"] = tc
    gate(f"Z8-R11 fin tip chord {TIP_CHORD[0]} +- {TIP_CHORD[1]} (top - 0.05, |y| < 3.0)", abs(tc - TIP_CHORD[0]) <= TIP_CHORD[1], f"{tc}")
    gate(f"Z8-R11 fin tip chord = the J4 probe {J4_TIP_CHORD[0]} +- {J4_TIP_CHORD[1]} (tip-exact: chord and height unchanged)",
         abs(tc - J4_TIP_CHORD[0]) <= J4_TIP_CHORD[1], f"{tc}")
    zroot = float(Z8_CROWN_REG["crown_run4"]) - Z8_CROWN_REG["dz"]
    # ---- R10 fallback analysis (J-9a)
    if not ok_side:
        b_semi = float(np.abs(Ttp[..., 1]).max()) * KC
        splits = {k: v["split"] for k, v in rside.items()}
        smax = max(abs(v) for v in splits.values())
        dG = {k: round(math.degrees(math.atan(v / b_semi)), 3) for k, v in splits.items()}
        tri = {}
        if smax >= LIM["split"]:
            cand = sorted({round(-v, 3) for v in dG.values() if abs(v) <= LIM["dG_max"]} | {-1.5, -1.0, -0.5, 0.5, 1.0, 1.5})
            for g in cand:
                Tr = rot_tail(Ttp, g)
                _, dzr, oks, rs = side_search(ms, mask, T=Tr)
                okp_, _ = plan_gate(*plan_edges(ms, mask, T=Tr))
                tri[g] = dict(side_ok=oks, plan_ok=okp_, dz=dzr, worst_p90=max(v["p90"] for v in rs.values()),
                              worst_med=max(v["median"] for v in rs.values()))
                info(f"Z8-R10 ladder (1) dG {g:+.3f} deg (root pivot)", f"best root-z {dzr:+.2f}; side pass {oks} (worst median "
                     f"{tri[g]['worst_med']}, worst p90 {tri[g]['worst_p90']}); plan pass {okp_}")
        passing = [g for g, v in tri.items() if v["side_ok"] and v["plan_ok"]]
        R["fallback_R10"] = dict(b_semi=round(b_semi, 3), splits=splits, dG_deg=dG, split_max=smax, trials=tri,
                                 step=("(1) dihedral correction %+.3f" % min(passing, key=abs)) if passing else "(2) residual R10-S")
        info("Z8-R10 fallback ladder (J-9a)", f"b_semi {b_semi:.3f}; tip-vs-root split per edge {splits} (max |split| {smax:.3f} vs "
             f"{LIM['split']}); dG {dG} -> {R['fallback_R10']['step']}")
    # ---- controls
    pin.off["tail"] = TAIL_OFFSET_CTL / KC
    pin.use("tail"); side_tail(ms, mask, 0.0); th = pin.used["tail"]
    pin.off.pop("tail")
    control("Z8-FRAME-c tail-only frame offset +0.69 (J-9a)", th == fin_hash, f"tail {th[:12]} vs fin {fin_hash[:12]}")
    pin.use("tail")
    okc, rc = side_tail(ms, mask, -1.20)
    okg, badg = r10s_guard(rc)
    control("Z8-R10-c root z -1.20 (R10-S guard; J3-1)", okg, "; ".join(f"{k} med {v['median']} p90 {v['p90']}" for k, v in rc.items())
            + f"; over guard {badg}")
    okc, rc = side_tail(ms, mask, 0.0, drop=True)
    okp, _ = plan_gate(*plan_edges(ms, mask, T=Ttp[:0]))
    control("Z8-R10-c removed edge (tailplane deleted)", okc or okp, f"side coverage {[v['coverage'] for v in rc.values()]}")
    mst = {"port": dict(LE=acap["stbd"]["LE"].copy(), TE=acap["stbd"]["TE"].copy()),
           "stbd": dict(LE=acap["stbd"]["LE"].copy(), TE=acap["stbd"]["TE"].copy())}
    okf, frs, nf = fingerprints(acap, mst, "port")
    control("Z8-R10-c starboard master (a tailplane built to the starboard ACAP half; port fingerprint)", okf,
            f"{nf}/{len(frs)} fingerprint stations follow port")
    Tp = Ttp.copy(); Tp[Tp[..., 1] > 9.0, 0] += 0.10 / KC
    control("Z8-R10-c 0.10 asymmetric perturbation (stbd +0.10 x)", mirror_hausdorff(Tp) <= LIM["mirror"], f"{mirror_hausdorff(Tp):.4f}")
    if arg("--run4a"):
        ma, _ = load_scaled(arg("--run4a"))
        pa = Pin(pinned_frame(ma)[0]); pa.use("tail")
        oka, ra = side_tail(ma, mask, 0.0)
        acA, moA = plan_edges(ma, mask)
        okpa, rpa = plan_gate(acA, moA, "port")
        # J3-1: the FF3c side gate became the R10-S residual guard (its control is root-z -1.20); the J-9a run4a control is
        # retired with it and reported as the identity of the unchanged tail (run4a reads the R10-S record).
        info("Z8-R10 run4a tail (kit A) vs the R10-S record (identity; J-9a control retired with the FF3c side gate, J3-1)",
             f"R10-S guard {r10s_guard(ra)[0]}; FF3c limits {oka}; side {[(k, v['median'], v['p90']) for k, v in ra.items()]}; "
             f"plan pass {okpa} {[(k, v['p90']) for k, v in rpa.items()]}")
        pin.use("fin")
    pin.use("fin")
    if arg("--noramp"):
        mn_, _ = load_scaled(arg("--noramp"))
        ddn = ref2_rows(mn_, reg)
        okfn, rfn = fin_side(mn_, mask)
        control("Z8-R11-c no ramp (run56ctl_noramp): FF4d + row 150 (pinned registration)", okfn and r11_checks(ddn, rfn)["row150"],
                f"rows {ddn}; FF4d {[(e, v['median'], v['p90']) for e, v in rfn.items()]}")
    built = arg("--built")
    if built:
        mb, _ = load_scaled(built)
        pb = Pin(pinned_frame(mb)[0]); pb.use("fin")
        rb_read = crown_registration(mb)
        gate("Z8-REG validity: a re-read on the BUILT fin (C31_FIN_DX 0) reproduces the pinned registration (hash)",
             reg_hash(rb_read) == reg["sha256"], f"{ {k: rb_read[k] for k in REG_KEYS} }")
        ddb = ref2_rows(mb, reg); okfb, rfb = fin_side(mb, mask)
        control("Z8-R11-c run70case kit (ramp +1.00, dx 0): row 150 <= 4.0 (expect 4.38)", r11_checks(ddb, rfb)["row150"],
                f"rows {ddb}; FF4d {[(e, v['median'], v['p90'], v['signed']) for e, v in rfb.items()]}")
        pin.use("fin")
    else:
        gate("Z8-R11 controls on the built fin need --built KIT (J3-2/J3-3)", False, "missing --built")
    # J4-3: the J3-2 'fin +1.25' control re-based to dx +2.05 / ramp -0.80 = the J4 fin + 1.25 above the root; judged on G-SC L
    # (441.6 +- 0.5, evaluated in-script on the same STL set) and FF4d; the built-kit twin (run75ctl_k_dx205) runs in c31sc.
    def _L(m):
        return (max(float(x.vertices[:, 0].max()) for x in m.values()) - min(float(x.vertices[:, 0].min()) for x in m.values())) * KC
    mt = _fin_xform(ms, lambda z: np.where(z > zroot, FIN_CTL_DX / KC, 0.0))
    okft, rft = fin_side(mt, mask)
    Lt = _L(mt)
    control(f"Z8-R11-c fin +{FIN_CTL_DX} on the J4 fin (= dx +2.05 / ramp -0.80; expect L 442.894): G-SC L {GSC_L[0]} +- {GSC_L[1]} "
            f"+ FF4d", abs(Lt - GSC_L[0]) <= GSC_L[1] and okft,
            f"L {Lt:.3f} (J4 kit {_L(ms):.3f}); FF4d {[(e, v['median'], v['p90'], v['signed']) for e, v in rft.items()]}; rows {ref2_rows(mt, reg)}")
    # J4-3: the J3-3 forward-shear d 0.50 control on the J4 fin (predicted 5.20 / 6.12 / 9.17 vs guards 5.24 / 5.95 / 8.80: rows 225
    # and 250 fail); if neither 225 nor 250 fails, the control is d 1.00, which must fail all three.
    msh = lower_shear(ms, -0.50, zroot)
    ddsh = ref2_rows(msh, reg)
    csh = r11_checks(ddsh, rfin)
    if (not csh["r11l_rows"][225]) or (not csh["r11l_rows"][250]):
        control("Z8-R11-c ruled-forward shear d 0.50 on the J4 fin: R11-L guard (predicted 5.20 / 6.12 / 9.17; rows 225 / 250 fail)",
                csh["r11l"], f"rows {ddsh}; per-row within guard {csh['r11l_rows']}")
    else:
        msh1 = lower_shear(ms, -1.00, zroot)
        ddsh1 = ref2_rows(msh1, reg)
        c1 = r11_checks(ddsh1, rfin)
        info("Z8-R11-c shear d 0.50 on the J4 fin: neither row 225 nor 250 fails -> J4-3 control d 1.00", f"d 0.50 rows {ddsh}")
        control("Z8-R11-c ruled-forward shear d 1.00 on the J4 fin: R11-L guard (must fail all three rows)",
                any(c1["r11l_rows"].values()), f"rows {ddsh1}; per-row within guard {c1['r11l_rows']}")
    pin.use("fin")
    control("Z8-R11-c registration re-read at the moved fin root instead of the pinned span: manifest hash must change",
            reg_hash(reg_read) == reg["sha256"],
            f"re-read sha {reg_hash(reg_read)[:12]} vs pinned {reg['sha256'][:12]}; re-read {({k: reg_read[k] for k in REG_KEYS})}; "
            f"rows at the re-read {ref2_rows(ms, reg_read)}")
    mc = clip_fin(ms, 4.0 / KC)
    tcc = tip_chord(mc); okcf, rcf = fin_side(mc, mask); ddc = ref2_rows(mc, reg)
    control("Z8-R11-c apex clipped (fin top -4.0): tip chord + FF4d + ref2 row 150", abs(tcc - TIP_CHORD[0]) <= TIP_CHORD[1] and okcf
            and r11_checks(ddc, rcf)["row150"], f"tip chord {tcc}; FF4d {[(e, v['median'], v['p90'], v['coverage']) for e, v in rcf.items()]}; rows {ddc}")
    okw, rw = fin_side(ms, mask, te_extra=9.0)
    control("Z8-R11-c wrong chord (TE + 9.0)", okw, f"{[(e, v['median'], v['p90']) for e, v in rw.items()]}")
    dm = {r: v for r, v in dd.items() if r != 250}
    cm = r11_checks(dm, rfin)
    control("Z8-R11-c sheet missing row 250 (5-row count; R11-L guard)", not cm["missing"] and cm["r11l"], f"missing rows {cm['missing']}")
    out(f"SUMMARY c31z8: gate fails {BAD[0]}, controls passing (BAD) {BAD[1]}")
    R["lines"] = LINES
    (od / "c31z8.json").write_text(json.dumps(R, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    sys.exit(1 if BAD[0] or BAD[1] else 0)


if __name__ == "__main__":
    main()
