"""C31 Z3 / Z4 / Z5 CAD gates (FINAL - C31): G-T2-truck (+ CAD G-T1m lever), G-T2-leg (CAD part), nose31 Z3.

Usage: PY c31gt2.py OUT [--base RUN]   (env C31_K=1.25, C31_BASE_GEO=<run4base>/geometry.json)

All lengths in installed mm, unit frame (pivot origin, u forward, v outboard, w up; c31geo). Every gate prints its measured
values; every negative control must FAIL and prints NEGATIVE CONTROL OK. The stop geometry is HELD (FINAL-D pending): trucks
and legs here are the no-stop build; the deposited parts of G-T2-leg and G-T1 live in c31gates.py (P5 / PJ-T31 roads).

G-T2-truck (Z4): cheek bottom >= 0.80 above the table (and no non-tyre material below 0.80); eye-to-hub >= 0.20 (3-D minimum
  from the leg eye over the swept range, play and slot travel, to the axles, hub cores and tyres); stack (cheek pair width at
  the pivot) <= 2 YIN - 0.60 (3.845); pin insertion line (r 0.5 along v through the pivot) >= +0.05 clear of both front tyres;
  CAD G-T1m: L >= 1.41 (and the F1 floor 1.30) over wing 0-53 / 15-68 and body 0-25 (C31b; C31 0-22).
  Controls (ruled): run9 x1.25 balanced truck; MS1 + MS3 only (u 0, no full-width brake); brake omitted (u 0.45, no full brake);
  u 0.70 without a notch. Per-check controls (builder): cheek R 1.95; cheek 1.12 thick (stack 4.04); pivot u 2.60 with a solid
  front axle (eye into the axle).
G-T2-leg (Z5, CAD part): wing eye floor >= 0.60 nominal / >= 0.35 worst (T 0.66, g 0.052); body >= 0.70 worst (c 0.155);
  CAD eye wall >= 0.90 (v 0 section, lower half and sides); eye net (two side ligaments at the bore centre) >= 2.0 mm2;
  bore within design +-0.02 on both axes; lower oleo: area-equivalent O >= 2.24 (ruled number; see the FLAT note),
  u-caliper >= 2.24, u-centroid within 0.05 of the axis; wing door leaf >= 0.185 from the truck over -14.5..climb+2, all dw.
  Controls (ruled): pivot v 1.20; eye O3.6; slot kappa 0 (wing); one-road eye; waist -0.60; bore oval +0.05; eccentric tip
  (lower 1.0 of the piston shifted 0.15 forward); flat spot (0.20 chord cut, 1.0 long, forward face); unslotted door (wing).
Nose Z3: track 5.715 +- 0.15 (tyre bodies); shoulder - KEY_M >= 0.40 both axes; exposed shoulder beyond the oleo <= 0.60 per
  side against the run base skin (quadratic fit of the outer bottom skin around the socket, ray cast on the base Fore STLs);
  tyre-only: non-tyre material >= 0.20 above the table, tyre flats on the table +-0.02.
  Controls (ruled): track 8.254; shoulder KEY_M + 0.30; unrecessed collar; white 0.30 foot.
"""
import glob
import json
import math
import os
import sys

os.environ.setdefault("C31_K", "1.25")
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from shapely.geometry import LineString, Polygon  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

import c30geo as G  # noqa: E402
import c31geo as C  # noqa: E402
from c30geo import M, _cyl_y, box, union  # noqa: E402

OUT = sys.argv[1]
BASE = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else None
# --shipped: the DESIGN rows use the committed stop sets (C.final_stopset; FINAL-D E6 / FINAL-G1 commit); controls unchanged
SHIPPED = "--shipped" in sys.argv


def ss_of(fam):
    return C.final_stopset(fam) if SHIPPED else None
os.makedirs(OUT, exist_ok=True)
RES = {"truck": {}, "leg": {}, "nose": {}, "controls": {}}
FAILS = []
CTRL_BAD = []

TUBE = {k: [tuple(r) for r in v] for k, v in C.LEVER_RANGES.items()}   # C31b: body 0-25 (was 0-22)
T_MAX_W, G_MIN_W = 0.66, 0.052          # ruled worst wing stance (F4 packaging)


def r4(x):
    return None if x is None else round(float(x), 4)


def gap(a, b, s=3.0):
    """3-D minimum distance (0 when touching or intersecting; negative = -(overlap volume) as an interference flag)."""
    x = a ^ b
    if not x.is_empty() and x.volume() > 1e-6:
        return -x.volume()
    return a.min_gap(b, s)


# ================================================================== G-T2-truck
def eye_piece(fam, eye_od=C.EYE_OD):
    eye, _, _ = C.eye_outline(fam, od=eye_od)
    return G.prism_y(C._poly(eye), -C.LUG_W / 2, C.LUG_W / 2)


def truck_meas(fam, body, tyre, info, *, hp, ranges=None, step_eye=2.0, eye_od=C.EYE_OD, label=""):
    wt = -hp
    struct = body - tyre
    bb = struct.bounding_box()
    nontyre_min = bb[2] - wt
    zone = struct ^ box(-C.CHEEK_R - 0.05, C.CHEEK_R + 0.05, -C.BOSS_V1 - 0.01, C.BOSS_V1 + 0.01, -5, 5)
    zone = zone - box(-5, 5, -C.CHEEK_V0 + 1e-3, C.CHEEK_V0 - 1e-3, -5, 5)
    cheek_bottom = zone.bounding_box()[2] - wt if not zone.is_empty() else None
    ann = (_cyl_y(C.CHEEK_R + 0.01, 0, 0, -6, 6, 96) - _cyl_y(C.BOSS_R + 0.02, 0, 0, -7, 7, 64)) ^ box(-5, 0.95, -6, 6, -5, 5)
    st = struct ^ ann
    sb = st.bounding_box()
    stack = 2 * max(abs(sb[1]), abs(sb[4]))
    lim_stack = 2 * C.YIN - 0.60
    # eye-to-hub: axles + hub cores + tyres vs the eye over the swept range, slot travel and radial play
    hubs = union([tyre, _axles(body, info)])
    eye = eye_piece(fam, eye_od)
    dlo, dhi = C.DW[fam]
    lo, hi = C.SWEEP_LO, C.CLIMB[fam] + C.VIRTUAL
    e2h = 1e9
    n = int(math.ceil((hi - lo) / step_eye))
    for i in range(n + 1):
        th = lo + (hi - lo) * i / n
        for dw in (dlo, dhi):
            for du in (-C.C_MAX, C.C_MAX):
                p = C.rot_leg(eye.translate((du, 0, dw)), th)
                e2h = min(e2h, gap(p, hubs))
    # pin insertion line vs the front tyres
    pin = _cyl_y(C.PIN_D / 2, 0, 0, -8.0, 8.0, 64)
    ftyre = tyre ^ box(0.0, 30, -30, 30, -30, 30)
    ins = gap(pin, ftyre, 2.0)
    # CAD lever
    m_g, cg = C.mass_props(body)
    lv = C.lever(m_g, cg, ranges=tuple(ranges or TUBE[fam]))
    L = min(lv["L"].values())
    checks = {
        "cheek_bottom>=0.80": cheek_bottom is not None and cheek_bottom >= 0.80 - 1e-4,
        "nontyre_min>=0.80": nontyre_min >= 0.80 - 1e-4,
        "eye_to_hub>=0.20": e2h >= 0.20,
        f"stack<={lim_stack:.3f}": stack <= lim_stack + 1e-6,
        "insertion>=0.05": ins >= 0.05,
        "L>=1.30 (F1)": L >= 1.30,
        "L>=1.41 (G-T1m)": L >= 1.41,
    }
    r = dict(label=label, fam=fam, cheek_bottom=r4(cheek_bottom), nontyre_min=r4(nontyre_min), stack=r4(stack),
             stack_limit=r4(lim_stack), boss_half=r4(C.BOSS_V1), boss_to_tyre_face=r4(C.YIN - C.BOSS_V1),
             eye_to_hub=r4(e2h), insertion=r4(ins), mass_g=r4(m_g), cg=[r4(c) for c in cg], lever=lv, L_min=r4(L),
             checks=checks, passed=all(checks.values()))
    return r


def _axles(body, info):
    """Axle cylinders + hub cores (unit frame, from the info axle stations), clipped by the truck body (corridor etc.)."""
    au = info.get("axles_u", [C.A, -C.A])
    aw = info["axle_w"]
    a = [_cyl_y(C.AR + 0.001, u, aw, -(C.DUAL + C.TW / 2 + 0.1), C.DUAL + C.TW / 2 + 0.1, G.Q) for u in au]
    a += [_cyl_y(C.HUB_R, u, aw, -(C.DUAL + C.TW / 2 + 0.1), C.DUAL + C.TW / 2 + 0.1, 64) for u in au]
    return union(a) ^ body


def line_truck(r):
    ck = " ".join(f"{k}:{'ok' if v else 'FAIL'}" for k, v in r["checks"].items())
    return (f"cheek_bottom {r['cheek_bottom']} nontyre_min {r['nontyre_min']} eye_to_hub {r['eye_to_hub']} stack {r['stack']} "
            f"(<= {r['stack_limit']}) insertion {r['insertion']} m {r['mass_g']} g cg {r['cg']} L {r['lever']['L']} -> {ck}")


def gate_truck():
    print(f"== G-T2-truck (Z4, CAD; design rows {'SHIPPED with committed stops ' + str(C.COMMITTED_STOPS) if SHIPPED else 'no-stop'})")
    for fam in ("wing", "body"):
        hp = C.h_p(fam)
        b, t, i = C.truck31(fam, keep_parts=True, stopset=ss_of(fam))
        r = truck_meas(fam, b, t, i, hp=hp, label="design")
        RES["truck"][fam] = r
        st = "PASS" if r["passed"] else "FAIL"
        if not r["passed"]:
            FAILS.append(f"G-T2-truck {fam}")
        print(f"G-T2-truck {fam} {st}: {line_truck(r)}")
    # ---- controls (each must FAIL the composite gate)
    ctl = []
    for fam in ("wing", "body"):
        hp = C.h_p(fam)
        # run9 x1.25 balanced truck (c30geo.truck30 at K 1.25, its own unit frame; pivot at mid-tandem, 0.10 above the axle)
        b, t, i = G.truck30(fam, keep_parts=True)
        hp9 = -i["table_w"]
        i9 = dict(i, climb=C.CLIMB[fam])
        ctl.append((fam, "run9 x1.25 balanced truck", truck_meas(fam, b, t, i9, hp=hp9, label="run9")))
        b, t, i = C.truck31(fam, u_p=0.0, brake_full=False, keep_parts=True)
        ctl.append((fam, "MS1 + MS3 only (u 0, no full brake)", truck_meas(fam, b, t, i, hp=hp)))
        b, t, i = C.truck31(fam, brake_full=False, keep_parts=True)
        if fam == "wing":                         # ruled control: "brake omitted (L 1.351 must fail G-T1m)" is the wing 15-68 number
            ctl.append((fam, "brake omitted", truck_meas(fam, b, t, i, hp=hp)))
        else:                                     # body 0-25 (C31: 0-22): the brake pack is not G-T1m-critical -> INFO, reported to the lead
            r = truck_meas(fam, b, t, i, hp=hp)
            RES["truck"]["body_brake_omitted_info"] = r
            print(f"INFO G-T2-truck body brake omitted (not a ruled control; the ruled 1.351 is the wing 15-68 lever): "
                  f"{line_truck(r)}")
        b, t, i = C.truck31(fam, u_p=0.70, keep_parts=True)
        ctl.append((fam, "u 0.70 without a notch", truck_meas(fam, b, t, i, hp=hp)))
        # builder per-check controls
        old = C.CHEEK_R
        C.CHEEK_R = 1.95
        b, t, i = C.truck31(fam, keep_parts=True)
        C.CHEEK_R = old
        ctl.append((fam, "cheek R 1.95 (cheek bottom)", truck_meas(fam, b, t, i, hp=hp)))
        old1 = C.CHEEK_V1
        C.CHEEK_V1 = C.CHEEK_V0 + 1.22
        b, t, i = C.truck31(fam, keep_parts=True)
        r = truck_meas(fam, b, t, i, hp=hp)
        C.CHEEK_V1 = old1
        ctl.append((fam, "cheek 1.22 thick (stack)", r))
        b, t, i = C.truck31(fam, u_p=2.60, solid_front_axle=True, keep_parts=True)
        ctl.append((fam, "pivot u 2.60 + solid front axle (eye-to-hub)", truck_meas(fam, b, t, i, hp=hp)))
    for fam, name, r in ctl:
        bad = [k for k, v in r["checks"].items() if not v]
        ok = not r["passed"]
        key = f"truck {fam} {name}"
        RES["controls"][key] = dict(r, fails_on=bad)
        print(f"CONTROL G-T2-truck {fam} {name}: {line_truck(r)} -> "
              f"{'FAIL on ' + ', '.join(bad) + ' -> NEGATIVE CONTROL OK' if ok else 'PASS -> NEGATIVE CONTROL BROKEN'}")
        if not ok:
            CTRL_BAD.append(key)


# ================================================================== G-T2-leg (CAD)
def cs_poly(cs):
    """manifold CrossSection -> shapely (outer loops CCW, holes CW)."""
    pos, neg = [], []
    for lp in cs.to_polygons():
        lp = np.asarray(lp, float)
        if len(lp) < 3:
            continue
        a = 0.5 * float(np.sum(lp[:, 0] * np.roll(lp[:, 1], -1) - np.roll(lp[:, 0], -1) * lp[:, 1]))
        (pos if a > 0 else neg).append(Polygon(lp))
    P = unary_union(pos) if pos else Polygon()
    return P.difference(unary_union(neg)) if neg else P


def v0_section(leg, v0=0.0):
    """(u, w) section of a unit-frame part at v = v0."""
    t = leg.transform(((1., 0., 0., 0.), (0., 0., 1., 0.), (0., -1., 0., v0)))
    return cs_poly(t.slice(0.0))


def w_section(m, w):
    return cs_poly(m.slice(w))


Z_MIN_FLOOR = 0.710        # FINAL-E F1: CAD O2.24 D-section with the v -0.64 bed flat
A11_M3 = 15.78             # N mm, A11 3x service moment (3 x 5.26)
SIG_LIM = 22.2             # MPa, 0.63 x 35 MPa (PLA Basic X-Y tensile)


def _ring_m(xy):
    x, y = xy[:, 0], xy[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cr = x * y1 - x1 * y
    return np.array([cr.sum() / 2, ((x + x1) * cr).sum() / 6, ((y + y1) * cr).sum() / 6,
                     ((x * x + x * x1 + x1 * x1) * cr).sum() / 12, ((y * y + y * y1 + y1 * y1) * cr).sum() / 12,
                     ((x * y1 + 2 * x * y + 2 * x1 * y1 + x1 * y) * cr).sum() / 24])


def zsec(pl, ndir=36):
    """Exact elastic section modulus of a shapely (multi)polygon: min over ndir bending directions (180/ndir deg steps) of
    I_n / c_max about the area centroid. Returns (Z_min, area, centroid, list)."""
    from shapely.geometry.polygon import orient
    if pl.is_empty:
        return 0.0, 0.0, (0.0, 0.0), [0.0]
    M, pts = np.zeros(6), []
    for p in (pl.geoms if hasattr(pl, "geoms") else [pl]):
        p = orient(p, 1.0)
        for ring in [p.exterior] + list(p.interiors):
            xy = np.asarray(ring.coords)[:-1]
            M += _ring_m(xy)
            pts.append(xy)
    A, Sx, Sy, Ixx, Iyy, Ixy = M
    cx, cy = Sx / A, Sy / A
    J = np.array([[Ixx - A * cx * cx, Ixy - A * cx * cy], [Ixy - A * cx * cy, Iyy - A * cy * cy]])
    P = np.vstack(pts) - [cx, cy]
    zs = []
    for k in range(ndir):
        a = math.pi * k / ndir
        n = np.array([math.cos(a), math.sin(a)])
        zs.append(float(n @ J @ n) / float(np.abs(P @ n).max()))
    return min(zs), A, (cx, cy), zs


def leg_meas(g, leg, li, *, hp, truck=None, label="", bore_design=None):
    fam = li["fam"]
    bb = leg.bounding_box()
    eye_bot = bb[2]
    nominal = hp + eye_bot
    if fam == "wing":
        worst = nominal - ((T_MAX_W - G_MIN_W) - 0.35)
        f_ok = nominal >= 0.60 and worst >= 0.35
        floor_txt = f"eye floor nominal {nominal:.4f} (>= 0.60) worst {worst:.4f} (>= 0.35)"
    else:
        c_cad = C.BORE_D / 2 - C.PIN_D / 2
        worst = nominal - 2 * (C.C_MAX - c_cad)
        f_ok = worst >= 0.70
        floor_txt = f"eye floor CAD {nominal:.4f} worst(c 0.155) {worst:.4f} (>= 0.70)"
    sec = v0_section(leg)
    cw = li["eye_centre_w"]
    # bore = the interior ring containing the pin centre region
    from shapely.geometry import Point
    bore = None
    for p in (sec.geoms if hasattr(sec, "geoms") else [sec]):
        for h in p.interiors:
            hp_ = Polygon(h)
            if hp_.contains(Point(0.0, cw)):
                bore = hp_
    if bore is None:
        raise RuntimeError("bore not found in the v 0 section")
    bx0, bz0, bx1, bz1 = bore.bounds
    bw, bh = bx1 - bx0, bz1 - bz0
    dw_, dh_ = (bore_design if bore_design else ((C.BORE_D, C.BORE_D) if fam == "body" else C.SLOT_WH))
    bore_ok = abs(bw - dw_) <= 0.02 and abs(bh - dh_) <= 0.02
    outer = max([Polygon(p.exterior) for p in sec.geoms], key=lambda q: q.area) if hasattr(sec, "geoms") else \
        Polygon(sec.exterior)
    # eye wall: bore boundary points at w <= bore centre (sides + lower half) to the outer boundary
    bc = np.asarray(bore.exterior.coords)
    bmid = 0.5 * (bz0 + bz1)
    pts = bc[bc[:, 1] <= bmid + 1e-6]
    ext = outer.exterior
    wall = min(ext.distance(Point(p)) for p in pts)
    # eye net: material along w = bore centre - 0.02 within the eye width (two side ligaments) x lug thickness
    wl = bmid - 0.02
    ln = LineString([(-li["eye_od"] / 2 - 0.3, wl), (li["eye_od"] / 2 + 0.3, wl)])
    mat = ln.intersection(sec)
    net = mat.length * C.LUG_W
    # lower oleo sections (w Z_OS+0.40 .. z_trans-0.10), within r lo_r + 0.10 of the axis
    lo_r = C.OLEO_MAIN[0] / 2
    zs = np.arange(C.Z_OS + 0.40, li["z_trans"] - 0.10 + 1e-9, 0.10)
    m_eq = leg ^ G.cyl_z(lo_r + 0.02, 0, 0, C.Z_OS, li["z_trans"], 192)       # oleo only (leaf / torque link outside)
    # FINAL-E F1: section modulus Z_min over 36 bending directions (5 deg steps over 180) about the section centroid, at every
    # station w 3.28..5.20 (0.04 step, 0.02 in from the ends); clip r lo_r + 0.004 keeps the leaf / torque link outside
    m_z = leg ^ G.cyl_z(lo_r + 0.004, 0, 0, C.Z_OS - 0.01, li["z_trans"] + 0.01, 192)
    zz = np.arange(C.Z_OS + 0.02, C.Z_TRANS - 0.02 + 1e-9, 0.04)
    zmins = [zsec(w_section(m_z, float(z)))[0] for z in zz]
    j_min = int(np.argmin(zmins))
    zmin = float(zmins[j_min])
    sig = A11_M3 / zmin
    m_cu = leg ^ G.cyl_z(lo_r + 0.35, 0, 0, C.Z_OS, li["z_trans"], 192) ^ box(-5, 5, -0.09, 5, C.Z_OS, li["z_trans"])
    eqs, cals, cus = [], [], []
    for z in zs:
        pl = w_section(m_eq, float(z))
        eqs.append(2 * math.sqrt(pl.area / math.pi))
        x0, _, x1, _ = pl.bounds if not pl.is_empty else (0, 0, 0, 0)
        cals.append(x1 - x0)
        pc = w_section(m_cu, float(z))
        cus.append(abs(pc.centroid.x) if not pc.is_empty else 9.9)
    i_min = int(np.argmin(eqs))
    eq_min, cal_min, cu_max = min(eqs), min(cals), max(cus)
    full_round = C.OLEO_MAIN[0] - 2 * (lo_r - (lo_r))       # informational: Oeq of the untrimmed CAD circle = 2.30
    d_ok = None
    if fam == "wing" and truck is not None and li.get("leaf"):
        d_ok = door_gap(leg, li, truck)
    checks = {
        "eye_floor": f_ok,
        "eye_wall>=0.90": wall >= 0.90 - 1e-4,
        "eye_net>=2.0": net >= 2.0,
        "bore=design+-0.02": bore_ok,
        "oleo_Zmin>=0.710": zmin >= Z_MIN_FLOOR,                 # FINAL-E F1 (replaces Oeq(area) >= 2.24; area-eq / caliper INFO)
        "sigma3x<=22.2": sig <= SIG_LIM,
        "oleo_u_centroid<=0.05": cu_max <= 0.05,
    }
    col = None
    if d_ok is not None:
        checks["door_gap>=0.185"] = d_ok >= 0.185
        # FINAL-E F2: the leaf_floor function's own clearance: leaf bottom minus the highest truck point inside the
        # G7-expanded leaf column over the full sweep (dz0 3.58 is the Z_OS + 0.30 clamp; collision floor zmax + 0.195)
        col = li["door_w0"] - C.leaf_zmax(truck, fam)
        checks["leaf_column_clear>=0.185"] = col >= 0.185
    r = dict(label=label, fam=fam, eye_bottom_w=r4(eye_bot), floor_nominal=r4(nominal), floor_worst=r4(worst),
             floor_txt=floor_txt, eye_wall=r4(wall), eye_net=r4(net), bore=[r4(bw), r4(bh)], bore_design=[dw_, dh_],
             oleo_Oeq_min=r4(eq_min), oleo_Oeq_at_w=r4(zs[i_min]), oleo_caliper_min=r4(cal_min), oleo_u_centroid_max=r4(cu_max),
             oleo_Zmin=r4(zmin), oleo_Zmin_at_w=r4(zz[j_min]), sigma3x=round(sig, 2),
             oleo_round_cad=full_round, door_gap=r4(d_ok), leaf_col=r4(col), leaf_floor=li.get("leaf_floor"), door_w0=li.get("door_w0"),
             checks=checks, passed=all(checks.values()))
    return r


def door_gap(leg, li, truck, step=0.5):
    """Wing door leaf (the solid box from leaf_floor) vs the truck over SWEEP_LO .. climb + 2, both slot ends."""
    hv = C.LUG_W / 2
    door = leg ^ box(0.02, C.LEAF_U + 0.5, -hv - 0.01, -hv + C.LEAF_T + 0.001, li["door_w0"] - 0.01, li["z_sh"] - 0.4 * C.K)
    # exclude the oleo itself, stepped like the leg (lower r below z_trans, upper r above); was the upper r everywhere,
    # which hid the leaf between r 1.17 and 1.445 below z_trans from the measurement
    door = door - G.cyl_z(li["oleo"][0] / 2 + 0.02, 0, 0, -5, li["z_trans"], 96) - \
        G.cyl_z(C.OLEO_MAIN[1] / 2 + 0.02, 0, 0, li["z_trans"] - 0.001, 60, 96)
    g = 1e9
    th0, th1 = C.SWEEP_LO, C.CLIMB["wing"] + C.VIRTUAL
    n = int(math.ceil((th1 - th0) / step))
    for dw in C.DW["wing"]:
        for i in range(n + 1):
            t = C.rot(truck, th0 + (th1 - th0) * i / n).translate((0, 0, -dw))
            g = min(g, gap(door, t, 1.0))
    return g


def leg_variant(g, **kw):
    return C.leg31(g, **kw)


def eccentric_tip(leg, li, d=0.15, L=1.0):
    lo_r = C.OLEO_MAIN[0] / 2
    z0 = C.Z_OS + 0.30
    cyl = G.cyl_z(lo_r + 0.02, 0, 0, z0, z0 + L, 96)
    tip = leg ^ cyl
    return (leg - cyl) + tip.translate((d, 0, 0))


def flat_spot(leg, li, depth=0.20, L=1.0):
    lo_r = C.OLEO_MAIN[0] / 2
    z0 = C.Z_OS + 0.80
    return leg - box(lo_r - depth, lo_r + 1.0, -3, 3, z0, z0 + L)


def flat_spot_v(leg, li, depth=0.20, L=1.0):
    lo_r = C.OLEO_MAIN[0] / 2
    z0 = C.Z_OS + 0.80
    return leg - box(-3, 3, lo_r - depth, lo_r + 1.0, z0, z0 + L)


def line_leg(r):
    ck = " ".join(f"{k}:{'ok' if v else 'FAIL'}" for k, v in r["checks"].items())
    return (f"{r['floor_txt']}; eye wall {r['eye_wall']} net {r['eye_net']} mm2 bore {r['bore']} (design {r['bore_design']}); "
            f"lower oleo Z_min {r['oleo_Zmin']} mm3 @w {r['oleo_Zmin_at_w']} (>= {Z_MIN_FLOOR}) sigma(3x) {r['sigma3x']} MPa "
            f"(<= {SIG_LIM}); INFO Oeq(area) {r['oleo_Oeq_min']} u-caliper {r['oleo_caliper_min']} "
            f"u-centroid max {r['oleo_u_centroid_max']}; door gap {r['door_gap']} leaf column clearance {r['leaf_col']} (leaf floor dz0 {r['leaf_floor']}, leaf from {r['door_w0']}) -> {ck}")


def gate_leg():
    print("== G-T2-leg (Z5, CAD part; the deposited roads gate is c31gates.py on P5 / PJ-T31)")
    trucks = {f: C.truck31(f, stopset=ss_of(f))[0] for f in ("wing", "body")}
    for g in ("Gear_L_Wing", "Gear_L_Body"):
        fam = C.unit_info(g)["fam"]
        leg, li = C.leg31(g, truck=trucks[fam], stopset=ss_of(fam))
        r = leg_meas(g, leg, li, hp=C.h_p(fam), truck=trucks[fam])
        RES["leg"][fam] = dict(r, info=li)
        if not r["passed"]:
            FAILS.append(f"G-T2-leg {fam}: " + ", ".join(k for k, v in r["checks"].items() if not v))
        print(f"G-T2-leg {fam} {'PASS' if r['passed'] else 'FAIL'}: {line_leg(r)}")
    ctl = []
    for g in ("Gear_L_Wing", "Gear_L_Body"):
        fam = C.unit_info(g)["fam"]
        tr = trucks[fam]
        dsg = (C.BORE_D, C.BORE_D) if fam == "body" else C.SLOT_WH
        leg, li = C.leg31(g, v=1.20, truck=tr)
        ctl.append((fam, "pivot v 1.20", leg_meas(g, leg, li, hp=C.AH - 1.20, truck=tr)))
        leg, li = C.leg31(g, eye_od=3.6, truck=tr)
        ctl.append((fam, "eye O3.6", leg_meas(g, leg, li, hp=C.h_p(fam), truck=tr)))
        if fam == "wing":
            leg, li = C.leg31(g, kappa=0.0, truck=tr)
            ctl.append((fam, "slot kappa 0 (wing loaded)", leg_meas(g, leg, li, hp=C.h_p(fam), truck=tr)))
        leg, li = C.leg31(g, one_road=True, truck=tr)
        ctl.append((fam, "one-road eye", leg_meas(g, leg, li, hp=C.h_p(fam), truck=tr)))
        leg, li = C.leg31(g, waist=0.60, truck=tr)
        ctl.append((fam, "waist -0.60", leg_meas(g, leg, li, hp=C.h_p(fam), truck=tr), "oleo_Zmin>=0.710"))
        leg, li = C.leg31(g, bore_oval=0.05, truck=tr)
        ctl.append((fam, "bore oval +0.05", leg_meas(g, leg, li, hp=C.h_p(fam), truck=tr, bore_design=dsg)))
        leg, li = C.leg31(g, truck=tr)
        ctl.append((fam, "eccentric tip (0.15)", leg_meas(g, eccentric_tip(leg, li), li, hp=C.h_p(fam), truck=tr)))
        ctl.append((fam, "flat spot 0.20 deep +u", leg_meas(g, flat_spot(leg, li), li, hp=C.h_p(fam), truck=tr),
                    "oleo_Zmin>=0.710"))
        ctl.append((fam, "flat spot 0.20 deep +v", leg_meas(g, flat_spot_v(leg, li), li, hp=C.h_p(fam), truck=tr),
                    "oleo_Zmin>=0.710"))
        leg, li = C.leg31(g, oleo=(2.20, C.OLEO_MAIN[1]), truck=tr)
        ctl.append((fam, "oleo O2.20 with the bed flat", leg_meas(g, leg, li, hp=C.h_p(fam), truck=tr), "oleo_Zmin>=0.710"))
        if fam == "wing":
            leg, li = C.leg31(g, leaf="unslotted", truck=tr)
            ctl.append((fam, "unslotted door collision", leg_meas(g, leg, li, hp=C.h_p(fam), truck=tr), "door_gap>=0.185"))
            leg, li = C.leg31(g, leaf_drop=0.10, truck=tr)
            ctl.append((fam, "leaf floor dz0 - 0.10 (F2 threshold)", leg_meas(g, leg, li, hp=C.h_p(fam), truck=tr),
                        "leaf_column_clear>=0.185"))
    base = {f: RES["leg"][f]["checks"] for f in RES["leg"]}
    for c_ in ctl:
        fam, name, r = c_[:3]
        must = c_[3] if len(c_) > 3 else None                      # the check this control is ruled to fail
        bad = [k for k, v in r["checks"].items() if not v]
        new_bad = [k for k in bad if base[fam].get(k, True)]     # a control must fail a check the design PASSES
        ok = bool(new_bad) and (must is None or must in new_bad)
        key = f"leg {fam} {name}"
        RES["controls"][key] = dict(r, fails_on=bad, new_fails=new_bad)
        print(f"CONTROL G-T2-leg {fam} {name}: {line_leg(r)} -> "
              f"{'FAIL on ' + ', '.join(new_bad) + ' -> NEGATIVE CONTROL OK' if ok else 'no new failure -> NEGATIVE CONTROL BROKEN'}")
        if not ok:
            CTRL_BAD.append(key)


# ================================================================== nose Z3
def skin_model(base):
    """Quadratic fit z(dx, dy) of the outer bottom skin around the nose socket (annulus 3.6..6.5 from the gear axis), from
    upward ray casts on the base build's Fuselage_Fore STLs."""
    u = C.unit_info("Gear_Nose")
    X, Y = u["X"], u["Y"]
    ms = []
    for p in sorted(glob.glob(os.path.join(base, "stl", "Fuselage_Fore_*.stl"))):
        t = trimesh.load(p, process=False)
        c = t.triangles_center
        k = (np.abs(c[:, 0] - X) < 9) & (np.abs(c[:, 1] - Y) < 9)
        if k.any():
            ms.append(t.submesh([np.nonzero(k)[0]], append=True))
    tm = trimesh.util.concatenate(ms)
    pts = []
    for r in np.arange(4.0, 9.01, 0.25):
        for a in np.radians(np.arange(0, 360, 10)):
            pts.append((X + r * math.cos(a), Y + r * math.sin(a)))
    pts = np.asarray(pts)
    org = np.column_stack([pts, np.full(len(pts), -100.0)])
    loc, ri, _ = tm.ray.intersects_location(org, np.tile([0, 0, 1.0], (len(pts), 1)), multiple_hits=True)
    z = np.full(len(pts), np.inf)
    for p, i in zip(loc, ri):
        z[i] = min(z[i], p[2])
    # robust fit: the base (C30) nose socket opening and seat lie inside the annulus; rays through the opening hit the seat
    # (17.0) or the cabin floor (27.16). Iteratively reject |residual| > 0.15 (5 passes) and require inlier rms <= 0.10.
    k0 = np.isfinite(z)
    dxa, dya = pts[:, 0] - X, pts[:, 1] - Y
    Aa = np.column_stack([np.ones(len(pts)), dxa, dya, dxa * dxa, dya * dya, dxa * dya])
    k = k0 & (z < np.median(z[k0]) + 1.0)
    for _ in range(6):
        coef = np.linalg.lstsq(Aa[k], z[k], rcond=None)[0]
        res = np.where(k0, z - Aa @ coef, np.inf)
        k = k0 & (np.abs(res) < 0.15)
    coef = np.linalg.lstsq(Aa[k], z[k], rcond=None)[0]
    rms = float(np.sqrt(np.mean((Aa[k] @ coef - z[k]) ** 2)))
    assert rms <= 0.10 and k.sum() >= 0.6 * len(pts), f"skin fit unusable: rms {rms:.3f} inliers {int(k.sum())}/{len(pts)}"
    return coef, rms, int(k.sum()), (X, Y)


def nose_meas(m, tyre, ni, skin, label=""):
    u = C.unit_info("Gear_Nose")
    parts = tyre.decompose()
    vc = sorted([0.5 * (p.bounding_box()[1] + p.bounding_box()[4]) for p in parts])
    track = vc[-1] - vc[0] if len(vc) >= 2 else 0.0
    sx, sy = ni["shoulder"]
    slab = m ^ box(-10, 10, -10, 10, ni["shoulder_bottom_w"] + 0.05, ni["bearing_w"] - 0.05)
    sb = slab.bounding_box()
    sh_half = (0.5 * (sb[3] - sb[0]), 0.5 * (sb[4] - sb[1]))
    wall = (sh_half[0] - G.KEY_M[0], sh_half[1] - G.KEY_M[1])
    # exposed: nose material above the tyre tops and below the skin, beyond the upper oleo radius
    coef, rms, nray, (X, Y) = skin
    tyre_top = ni["table_w"] + 2 * C.TR
    up_r = C.OLEO_NOSE[1] / 2
    pc = G.to_aircraft(m ^ box(-20, 20, -20, 20, tyre_top + 0.05 - C.AH + C.AH, 60), u["X"], u["Y"], u["Z0"], u["o"])
    v, f = G.mesh_arrays(pc)
    tm = trimesh.Trimesh(v, f, process=False)
    s, _ = trimesh.sample.sample_surface_even(tm, 60000, radius=0.02)
    s = np.vstack([s, v])
    dx, dy = s[:, 0] - X, s[:, 1] - Y
    zs = coef[0] + coef[1] * dx + coef[2] * dy + coef[3] * dx * dx + coef[4] * dy * dy + coef[5] * dx * dy
    ex = s[:, 2] < zs - 1e-3
    exu = float(np.abs(dx[ex]).max()) - up_r if ex.any() else -up_r
    exv = float(np.abs(dy[ex]).max()) - up_r if ex.any() else -up_r
    # tyre-only
    struct = m - tyre
    nt_min = struct.bounding_box()[2] - ni["table_w"]
    ty_min = tyre.bounding_box()[2] - ni["table_w"]
    checks = {
        "track 5.715+-0.15": abs(track - C.NOSE_TRACK) <= 0.15,
        "shoulder-KEY_M>=0.40": min(wall) >= 0.40 - 1e-4,
        "exposed<=0.60/side": max(exu, exv) <= 0.60,
        "nontyre>=0.20 above table": nt_min >= 0.20,
        "tyre flats on table +-0.02": abs(ty_min) <= 0.02,
    }
    r = dict(label=label, track=r4(track), tyre_v_centres=[r4(c) for c in vc], shoulder_half=[r4(c) for c in sh_half],
             shoulder_wall=[r4(c) for c in wall], exposed_u=r4(exu), exposed_v=r4(exv), skin_rms=r4(rms), skin_rays=nray,
             nontyre_min=r4(nt_min), tyre_min=r4(ty_min), checks=checks, passed=all(checks.values()), info=ni)
    return r


def line_nose(r):
    ck = " ".join(f"{k}:{'ok' if v else 'FAIL'}" for k, v in r["checks"].items())
    return (f"track {r['track']} shoulder wall {r['shoulder_wall']} exposed u/v {r['exposed_u']}/{r['exposed_v']} "
            f"(skin fit rms {r['skin_rms']}, {r['skin_rays']} rays) non-tyre min {r['nontyre_min']} tyre min {r['tyre_min']} -> {ck}")


def gate_nose():
    print("== Z3 nose31 (installed frame; the >= 0.45 surrounding-solid check runs on the C31 airframe socket in build.py)")
    if BASE is None:
        raise SystemExit("--base RUN (base build with stl/Fuselage_Fore_*.stl) is required for the skin model")
    skin = skin_model(BASE)
    m, t, ni = C.nose31()
    r = nose_meas(m, t, ni, skin, "design")
    RES["nose"] = r
    if not r["passed"]:
        FAILS.append("Z3 nose: " + ", ".join(k for k, v in r["checks"].items() if not v))
    print(f"Z3 nose {'PASS' if r['passed'] else 'FAIL'}: {line_nose(r)}")
    ctl = [("track 8.254", C.nose31(track=8.254)),
           ("shoulder KEY_M + 0.30", C.nose31(shoulder=(G.KEY_M[0] + 0.30, G.KEY_M[1] + 0.30))),
           ("unrecessed collar", C.nose31(recessed=False)),
           ("white 0.30 foot", C.nose31(foot=0.30))]
    for name, (m, t, ni) in ctl:
        rc = nose_meas(m, t, ni, skin, name)
        bad = [k for k, v in rc["checks"].items() if not v]
        ok = not rc["passed"]
        RES["controls"][f"nose {name}"] = dict(rc, fails_on=bad)
        print(f"CONTROL Z3 nose {name}: {line_nose(rc)} -> "
              f"{'FAIL on ' + ', '.join(bad) + ' -> NEGATIVE CONTROL OK' if ok else 'PASS -> NEGATIVE CONTROL BROKEN'}")
        if not ok:
            CTRL_BAD.append(f"nose {name}")


def _js(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (tuple, set)):
        return list(o)
    return str(o)


class _Tee:
    def __init__(self, *fs):
        self.fs = fs

    def write(self, x):
        for f in self.fs:
            f.write(x)
            f.flush()

    def flush(self):
        for f in self.fs:
            f.flush()


def main():
    which = [a for a in sys.argv[2:] if a in ("truck", "leg", "nose")] or ["truck", "leg", "nose"]
    sys.stdout = _Tee(sys.__stdout__, open(os.path.join(OUT, "c31gt2_" + "_".join(which) + ".log"), "w"))
    if "truck" in which:
        gate_truck()
    if "leg" in which:
        gate_leg()
    if "nose" in which:
        gate_nose()
    RES["fails"] = FAILS
    RES["controls_broken"] = CTRL_BAD
    with open(os.path.join(OUT, "c31gt2_" + "_".join(which) + ".json"), "w") as fh:
        json.dump(RES, fh, indent=1, default=_js)
    print(f"SUMMARY c31gt2 {which}: gate fails {FAILS or 'none'}; broken controls {CTRL_BAD or 'none'}")
    return 1 if (FAILS or CTRL_BAD) else 0


if __name__ == "__main__":
    sys.exit(main())
