"""C31 Z6 G-T1 / G-T1m on the DEPOSITED PJ-T31 roads (c31pjt.py slice), with the ruled controls.

usage: c31pjtg.py OUT --pjt=RUN [--ctl=RUN] [--p5=P5RUN]   (P5RUN/design = the kit P5 slice, c31p5.py)
  RUN = a c31pjt.py output folder: pjt/C31_PJT31.gcode.3mf + pjt/pjt_info.json (design), pjtctl/... (controls, `c31pjt.py RUN ctl`).

Gate (Z6, c31-ruling l.1047): moving CG of the sliced truck model roads (support, wipe, prime and skirt excluded; mass = E x pi 0.875^2
  x 1.24e-3 g at the road midpoint, z = ztop - h/2, mapped to the unit frame through the plate info) plus the 4.24 pin (0.0261 g)
  at the pivot. L = min over wing world 0-53 and 15-68, body 0-25 (C31b), sampled at 0.25 deg (<= 0.5). PASS: L >= 1.30 (F1) and
  L >= 1.41 (G-T1m). The gate also requires: sampling that covers every labelled range at <= 0.5 deg, the pin in the mass
  (m_total - m_roads = pin mass), shipped bytes (project SHA = pjt_info), and registration (the 3MF CAD of the same object mapped
  through the same unit transform reproduces the live c31geo CAD lever of the shipped truck (c31p5.truck_set design, committed
  stops, cup fill) within 0.002, and the deposit bbox centre sits within 0.05 of the CAD bbox centre in u and v).
Controls (must FAIL): run9 balanced truck30 x1.25 (sliced, wing + body); the design wing truck evaluated at 15 deg only and
  labelled 15-68; the CG without the pin (differs by ~0.07); brake omitted (sliced design wing truck, brake_full False).
INFO: T3 R_cg, free-hang equilibrium, delta_max = asin(L/5 / R_cg); deposit / CAD mass.

FINAL-J J-1 G-T4C (balanced T4 control truck, role "ctl", from the packed bytes): deposited roads + pin at the pivot:
  |e| <= 0.025 and |w| <= 0.025 (R <= 0.0354); CAD: cheek wall >= 0.80 above and below the O1.05 hole, one white body (truck +
  tyre union), a G-ASM path (c31gstop.asm_search, theta_a 0 / 25 / climb, s -0.45..+0.45), free rotation -10..+10 deg (0.5 deg)
  with every truck-leg gap >= 0.05 at the final seat (DW_FINAL). Controls (must FAIL): (a) the archive run44pjt control truck
  (--arch=RUN, R 0.877); (b) the solved control with u_p + 0.10 (the same deposit re-evaluated about a pivot 0.10 forward).
FINAL-J J-2 PJT-ROADS (J1, J2, J3, the angle card, the T4 control truck, the kappa -1.00 leg; c30paths.unbacked_runs, width-true
  bite >= 0.03): wall-class roads (Outer / Inner / Overhang wall): contiguous unbacked run <= 4.0 and anchored at both ends;
  every class: 0 floating runs and 0 end tips; Bridge runs: INFO census. Controls (must FAIL): (a) the archive run44pjt J1
  (--arch=RUN: 11.40 Overhang-wall roads at Z 19.72); (b) J1 roof chamfers 2.0 (--roof2=RUN, a c31pjt.py slice with C31_J1_ROOF 2.0).
FINAL-J2 scope (c31-ruling l.2817-2867; replaces the J-2 "every class" clause): K1 strict objects (J1, J2, J3, card, kappa leg): wall
  class <= 4.0 anchored both ends; top / bottom / solid / bridge classes 0 floats and 0 tips; Sparse infill floats <= 2.0 per float and
  tips <= 0.10 are INFO, beyond = FAIL.  K2 truck_ctl: both-end-anchored walls <= 6.0 and floats <= 0.50 are INFO, beyond = FAIL.
  Effect gate E-T4: G-T4C recomputed with the flagged truck_ctl roads removed and again lowered 0.16, both within +-0.025.
  DATUM-FLAT (builder definition D-C31-J2-1) and CLEAR_J1 >= 1.0 re-run on the same bytes.
  Controls (must FAIL): S-c1 the J1 sparse float stretched to 2.10; S-c2 the same road relabelled solid; archive 11.46 and roof-2.0
  7.52 J1 slices; E-T4-c wall stretched to 6.10, float stretched to 0.60, front bar removed.
FINAL-J J-5 G-T1e (deposited, F1 floor): L >= 1.30 at every admitted endpoint (wing 69.5 / 70.27 deg world, body 0 deg release);
  G-T1m >= 1.41 stays on the ruled nominal ranges; control: L evaluated without the pin must differ (as Z6).
usage add-ons: [--arch=RUN44] [--roof2=RUN]
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

import c31p5g as Q            # noqa: I001  road loader (OUT = first non-dash arg)
import c31geo as C
import c30paths as CP

OUT, opt, out, r4 = Q.OUT, Q.opt, Q.out, Q.r4
FA, RHO = Q.FA, 1.24e-3
PIN_G = C.PIN_MASS[C.PIN_LEN]
STEP = 0.25
RANGES = C.LEVER_RANGES                                  # C31b: body 0-25 (was 0-22)


def cad_ref(fam):
    """live c31geo CAD lever of the shipped design truck (the object PJ-T31 slices)."""
    _sv = sys.argv
    sys.argv = [_sv[0], str(OUT / "_p5ref")]
    import c31p5 as P5
    sys.argv = _sv
    b, _, _, _ = P5.truck_set(fam, "design")
    mg, cg = C.mass_props(b)
    return lever(mg, cg, rng_of(fam))["L"]

LINES = Q.LINES
RES = {}


def samples(a0, a1, step=STEP):
    n = int(round((a1 - a0) / step))
    return [a0 + (a1 - a0) * i / n for i in range(n + 1)]


def deposit(R, o):
    m = Q.om(R, o)
    mass = R["E"][m] * FA * RHO
    x = (R["x0"][m] + R["x1"][m]) / 2
    y = (R["y0"][m] + R["y1"][m]) / 2
    z = R["ztop"][m] - R["h"][m] / 2
    u, v, w = o.unit(x, y, z)
    P = np.c_[u, v, w]
    mt = float(mass.sum())
    return mt, (P * mass[:, None]).sum(0) / mt, P


def lever(m_roads, cg, rng, pin=True, samp=None):
    """rng: {label: (a0, a1)}; samp: {label: [angles]} (default = full range at STEP)."""
    pm = PIN_G if pin else 0.0
    mt = m_roads + pm
    e = -cg[0] * m_roads / mt
    w = cg[2] * m_roads / mt
    L, cov = {}, {}
    for lab, (a0, a1) in rng.items():
        s = samp[lab] if samp and lab in samp else samples(a0, a1)
        L[lab] = min(e * math.cos(math.radians(a)) + w * math.sin(math.radians(a)) for a in s)
        gaps = np.diff([a0] + sorted(s) + [a1])
        cov[lab] = dict(n=len(s), lo=min(s), hi=max(s), max_step=r4(gaps.max()),
                        ok=bool(min(s) <= a0 + 1e-9 and max(s) >= a1 - 1e-9 and gaps.max() <= 0.5 + 1e-9))
    return dict(m_roads=r4(m_roads), m_total=r4(mt), pin_g=pm, e=r4(e), w=r4(w), L={k: r4(v) for k, v in L.items()},
                cov=cov, Lmin=r4(min(L.values())))


def judge(lv):
    ck = {"coverage<=0.5deg": all(c["ok"] for c in lv["cov"].values()),
          "pin in mass": abs(lv["m_total"] - lv["m_roads"] - PIN_G) <= 1e-4,
          "L>=1.30 (F1)": lv["Lmin"] >= 1.30, "L>=1.41 (G-T1m)": lv["Lmin"] >= 1.41}
    return all(ck.values()), ck


def line(lv, ck):
    return (f"m_roads {lv['m_roads']} g + pin {lv['pin_g']} = {lv['m_total']} g, e {lv['e']} w {lv['w']}, L {lv['L']} "
            f"(min {lv['Lmin']}), sampling {[(k, c['n'], c['max_step']) for k, c in lv['cov'].items()]} -> "
            + " ".join(f"{k}:{'ok' if v else 'FAIL'}" for k, v in ck.items()))


def rng_of(fam):
    return {f"{a:g}-{b:g}": (a, b) for a, b in RANGES[fam]}


def load_plate(run, sub, proj, info_name):
    w = Path(run) / sub
    inf = json.loads((w / info_name).read_text())
    prj = w / proj
    sha = hashlib.sha256(prj.read_bytes()).hexdigest()
    objs_info = {k: v for k, v in inf["objects"].items() if v["kind"] == "truck"}
    R, objs = Q.load(prj, 1, objs_info)
    return R, objs, inf, prj, sha


def cad_lever(prj, o, fam):
    import trimesh
    parts = Q.cad_parts(prj, 1)[o.name]
    V = np.vstack([v for v, _ in parts])
    F, off = [], 0
    for v, f in parts:
        F.append(f + off)
        off += len(v)
    u, vv, w = o.unit(V[:, 0], V[:, 1], V[:, 2])
    t = trimesh.Trimesh(np.c_[u, vv, w], np.vstack(F), process=False)
    mg = float(abs(t.volume)) * RHO
    lv = lever(mg, np.asarray(t.center_mass, float), rng_of(fam))
    bb = (np.c_[u, vv, w].min(0), np.c_[u, vv, w].max(0))
    return lv, mg, bb


# ------------------------------------------------------------------ FINAL-J J-1 G-T4C
T4_LIM = 0.025
T4_WALL = 0.80
T4_GAP = 0.05
WALL_FEATS = ("Outer wall", "Inner wall", "Overhang wall")
ROAD_OBJS = ("J1_deck_jig", "J2_stand15", "J3_coin_ring", "angle_card", "truck_ctl", "leg_kappa")


def cheek_wall(body, r=C.CHEEK_HOLE_D / 2):
    """min vertical material run from the hole surface up / down in the cheek slabs (|v| CHEEK_V0..CHEEK_V1), u over the hole."""
    import shapely as sh
    rot = body.rotate((90.0, 0.0, 0.0))                  # z' = y (v), section coords (x, -z) = (u, -w)
    up, dn = [], []
    for vv in np.r_[np.linspace(C.CHEEK_V0 + 0.02, C.CHEEK_V1 - 0.02, 7), -np.linspace(C.CHEEK_V0 + 0.02, C.CHEEK_V1 - 0.02, 7)]:
        cs = rot.slice(float(vv))
        poly = sh.Polygon()
        for ring_ in cs.to_polygons():
            if len(ring_) >= 3:
                poly = poly.symmetric_difference(sh.Polygon(np.c_[np.asarray(ring_)[:, 0], -np.asarray(ring_)[:, 1]]))
        for uu in np.linspace(-0.95 * r, 0.95 * r, 11):
            h = math.sqrt(r * r - uu * uu)
            for sgn, lst in ((1, up), (-1, dn)):
                ln = sh.LineString([(uu, sgn * (h - 0.005)), (uu, sgn * 20.0)])
                seg = ln.intersection(poly)
                gs = [g for g in getattr(seg, "geoms", [seg]) if not g.is_empty and g.length > 0]
                first = None
                for g in gs:
                    ys = np.asarray(g.coords)[:, 1]
                    if abs(min(abs(ys)) - h) <= 0.02:
                        first = float(max(abs(ys)) - h)
                lst.append(0.0 if first is None else first)
    return r4(min(up)), r4(min(dn))


def t4_cad(ti):
    import c31gstop as S
    up, v = float(ti["u_p"]), float(ti["v"])
    body, tyre, _ = C.truck31("wing", u_p=up, v=v, cups=False, ms3=False, brake_full=False, keep_parts=True, stopset=None)
    leg, _ = C.leg31("Gear_L_Wing", truck=body, stopset=None)
    wa, wb = cheek_wall(body)
    nb = len((body + tyre).decompose())
    Pq = S.Pair("wing", stopset=None, truck=body, leg=leg, label="T4ctl")
    s_list = [round(-0.45 + 0.05 * i, 2) for i in range(19)]
    paths = S.asm_search(Pq, [0.0, 25.0, C.CLIMB["wing"]], s_list, verbose=False)
    st = (0.0, 0.0, S.DW_FINAL["wing"])
    gaps = [(th, Pq.pose(th, st).min_gap(body, 0.5)) for th in np.arange(-10.0, 10.0001, 0.5)]
    gmin = min(gaps, key=lambda x: x[1])
    return dict(u_p=up, v=v, wall_above=wa, wall_below=wb, white_bodies=nb, asm_paths=paths,
                rot_gap_min=r4(gmin[1]), rot_gap_at=float(gmin[0]))


def t4_verdict(lv, cad):
    R_ = math.hypot(lv["e"], lv["w"])
    ck = {"|e|<=0.025": abs(lv["e"]) <= T4_LIM, "|w|<=0.025": abs(lv["w"]) <= T4_LIM}
    if cad is not None:
        ck.update({"cheek wall>=0.80 above": cad["wall_above"] >= T4_WALL, "below": cad["wall_below"] >= T4_WALL,
                   "1 white body": cad["white_bodies"] == 1, "G-ASM path": bool(cad["asm_paths"]),
                   "rot -10..+10 gap>=0.05": cad["rot_gap_min"] >= T4_GAP})
    txt = (f"deposit m {lv['m_roads']} + pin {lv['pin_g']} g: e {lv['e']} w {lv['w']} R {r4(R_)}"
           + ("" if cad is None else f"; CAD u_p {cad['u_p']} v {cad['v']}: cheek wall above {cad['wall_above']} below "
              f"{cad['wall_below']}, white bodies {cad['white_bodies']}, G-ASM {cad['asm_paths']}, rotation gap min "
              f"{cad['rot_gap_min']} at {cad['rot_gap_at']} deg") + " -> " + " ".join(f"{k}:{'ok' if v else 'FAIL'}" for k, v in ck.items()))
    return all(ck.values()), txt, R_


def g_t4c(R, objs, inf):
    nm = next(n for n in objs if inf["objects"][n].get("role") == "ctl")
    o = objs[nm]
    mr, cg, _ = deposit(R, o)
    lv = lever(mr, cg, rng_of("wing"))
    cad = t4_cad(inf["objects"][nm]["ti"])
    ok, txt, R_ = t4_verdict(lv, cad)
    Q.gate("G-T4C (J-1) balanced T4 control truck, packed bytes", ok, txt)
    RES["t4c"] = dict(lever=lv, cad=cad, R=r4(R_))
    # control (b): the same deposit about a pivot 0.10 forward (u_p + 0.10)
    cgb = np.asarray(cg, float) - np.array([0.10, 0.0, 0.0])
    lvb = lever(mr, cgb, rng_of("wing"))
    okb, txtb, _ = t4_verdict(lvb, None)
    Q.control("G-T4C-c (b) solved control with u_p + 0.10 (deposit about the shifted pivot)", okb, txtb)
    return o, mr, cg


def g_t4c_arch(run):
    Ra, oa, ia, pa, sa = load_plate(run, "pjt", "C31_PJT31.gcode.3mf", "pjt_info.json")
    nm = next(n for n in oa if ia["objects"][n].get("role") == "ctl")
    mr, cg, _ = deposit(Ra, oa[nm])
    lv = lever(mr, cg, rng_of("wing"))
    ok, txt, _ = t4_verdict(lv, None)
    Q.control(f"G-T4C-c (a) archive control truck {pa.parent.parent.name} ({sa[:12]})", ok, txt)


# ------------------------------------------------------------------ FINAL-J J-2 PJT-ROADS, scope FINAL-J2 K1 / K2
CLOSING = ("Top surface", "Bottom surface", "Internal solid infill")
SPARSE = "Sparse infill"
SPARSE_FLOAT_MAX, SPARSE_TIP_MAX = 2.0, 0.10          # FINAL-J2 K1(ii)
CTL_WALL_MAX, CTL_FLOAT_MAX = 6.0, 0.50               # FINAL-J2 K2 (control specimen truck_ctl)


def classify(runs, nm):
    """FINAL-J2 scope. Strict objects (J1, J2, J3, card, kappa leg): wall class <= 4.0 anchored both ends; every class except
    Sparse infill: 0 floats, 0 tips (Bridge anchored runs = INFO census); Sparse infill floats <= 2.0 and tips <= 0.10 = INFO,
    beyond = FAIL.  truck_ctl (K2): anchored wall runs <= 6.0 and floats / tips <= 0.50 (any class) = INFO, beyond = FAIL."""
    fail, info_ = [], []
    for r in runs:
        wall, flt = r["feat"] in WALL_FEATS, not r["anchored_both"]
        if nm == "truck_ctl":
            if flt:
                (fail if r["run"] > CTL_FLOAT_MAX + 1e-9 else info_).append(dict(r, why="float"))
            elif wall and r["run"] > 4.0 + 1e-9:
                (fail if r["run"] > CTL_WALL_MAX + 1e-9 else info_).append(dict(r, why="wall"))
            continue
        if wall:
            if flt or r["run"] > 4.0 + 1e-9:
                fail.append(dict(r, why="wall"))
        elif r["feat"] == SPARSE:
            if flt:
                lim = SPARSE_TIP_MAX if r.get("end_tip") else SPARSE_FLOAT_MAX
                (fail if r["run"] > lim + 1e-9 else info_).append(dict(r, why="sparse tip" if r.get("end_tip") else "sparse float"))
        elif flt:
            fail.append(dict(r, why="tip" if r.get("end_tip") else "float"))
    return fail, info_


def plate_roads(prj, names=ROAD_OBJS, R=None):
    R = CP.load(str(prj), 1) if R is None else R
    res = {}
    for nm in names:
        oids = [k for k, v in R["names"].items() if v == nm]
        if not oids:
            res[nm] = None
            continue
        runs = CP.unbacked_runs(R, np.isin(R["obj"], oids) & ~CP.feat_mask(R, CP.SKIP_TEST))
        wall = [r for r in runs if r["feat"] in WALL_FEATS]
        br = [r for r in runs if r["feat"] == "Bridge"]
        fail, info_ = classify(runs, nm)
        slim = lambda L: [dict(z=r["z"], feat=r["feat"], run=r["run"], anchored_both=r["anchored_both"],  # noqa: E731
                               end_tip=r.get("end_tip"), xy=r["xy"], why=r.get("why")) for r in sorted(L, key=lambda r: -r["run"])]
        res[nm] = dict(n_runs=len(runs), wall_worst=r4(max([r["run"] for r in wall], default=0.0)), n_fail=len(fail),
                       n_info=len(info_), bridge_n=len(br), bridge_worst=r4(max([r["run"] for r in br], default=0.0)),
                       ok=not fail, fail=slim(fail)[:8], info=slim(info_)[:12], _runs=runs)
    return res


def roads_line(res):
    return "; ".join(f"{k}: " + ("MISSING" if v is None else
                                f"wall worst {v['wall_worst']} FAIL {v['n_fail']} INFO {v['n_info']} (Bridge {v['bridge_n']} worst "
                                f"{v['bridge_worst']})"
                                + (f" fail {[(r['why'], r['feat'], r['run'], r['z']) for r in v['fail'][:3]]}" if v["fail"] else "")
                                + (f" info {[(r['why'], r['feat'], r['run'], r['z']) for r in v['info'][:8]]}" if v["info"] else ""))
                     for k, v in res.items())


def g_roads(prj, tag="PJ-T31", names=ROAD_OBJS, control=False, R=None):
    res = plate_roads(prj, names, R=R)
    ok = all(v is not None and v["ok"] for v in res.values())
    (Q.control if control else Q.gate)(f"PJT-ROADS (J-2, scope FINAL-J2) {tag}", ok, roads_line(res))
    RES.setdefault("roads", {})[tag] = {k: (None if v is None else {kk: vv for kk, vv in v.items() if kk != "_runs"})
                                        for k, v in res.items()}
    return res


# ------------------------------------------------------------------ FINAL-J2 gcode fixtures
def _rowkeys(R):
    n = len(R["x0"])
    return [k for k, v in R.items() if isinstance(v, np.ndarray) and v.shape[:1] == (n,)]


def _copyR(R):
    return {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in R.items()}


def _segd(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L2 = np.maximum(dx * dx + dy * dy, 1e-12)
    t = np.clip(((px - x0) * dx + (py - y0) * dy) / L2, 0, 1)
    return np.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


def run_rows(R, run, oids, tol=0.003, zkey="ztop"):
    """rows of the object at the run's course whose segment carries the run's samples."""
    m = np.isin(R["obj"], oids) & (np.abs(R[zkey] - run["z"]) < 1e-3)
    m &= np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5
    idx = np.flatnonzero(m)
    P = np.asarray(run["pts"], float)
    hit = [i for i in idx if _segd(P[:, 0], P[:, 1], R["x0"][i], R["y0"][i], R["x1"][i], R["y1"][i]).min() <= tol]
    return sorted(hit)


def _measure(R, oids, z, feat, near):
    m = np.isin(R["obj"], oids) & (np.round(R["ztop"], 4) == round(z, 4)) & ~CP.feat_mask(R, CP.SKIP_TEST)
    rr = [r for r in CP.unbacked_runs(R, m) if r["feat"] == feat]
    if not rr:
        return None
    return min(rr, key=lambda r: min(math.hypot(p[0] - near[0], p[1] - near[1]) for p in r["pts"]))


def stretch_float(R0, run, oids, target):
    """S-c1 / T-c2: extend the float's free-end road along its own direction until the measured run reads target."""
    rows = run_rows(R0, run, oids)
    P = np.asarray(run["pts"], float)
    a, b = rows[0], rows[-1]
    st = np.array([R0["x0"][a], R0["y0"][a]]); en = np.array([R0["x1"][b], R0["y1"][b]])
    at_start = np.hypot(*(P[0] - st)) <= 0.01
    d = target - run["run"]
    best = None
    for _ in range(4):
        R = _copyR(R0)
        if at_start:
            v = st - np.array([R["x1"][a], R["y1"][a]]); v /= np.linalg.norm(v)
            R["x0"][a], R["y0"][a] = st + v * d
        else:
            v = en - np.array([R["x0"][b], R["y0"][b]]); v /= np.linalg.norm(v)
            R["x1"][b], R["y1"][b] = en + v * d
        r = _measure(R, oids, run["z"], run["feat"], run["xy"])
        best = (R, r)
        if r is None:
            break
        if abs(r["run"] - target) <= 0.005:
            break
        d += target - r["run"]
    return best


def relabel(R0, run, oids, label="Internal solid infill"):
    R = _copyR(R0)
    if label not in R["feats"]:
        R["feats"] = list(R["feats"]) + [label]
    R["feat"][run_rows(R, run, oids)] = R["feats"].index(label)
    return R


def stretch_wall(R0, run, oids, target):
    """T-c1: the control specimen made longer along the wall's own direction: every truck_ctl road (all courses) and every support
    road inside the truck bbox has each endpoint beyond the run's mid-plane moved by d along the run direction (roads crossing the
    plane are stretched), so the backed / unbacked pattern is kept and the unbacked span through the mid-plane grows by d;
    iterated to the target."""
    P = np.asarray(run["pts"], float)
    u = P[-1] - P[0]; u = u / np.linalg.norm(u)
    mid = (P[0] + P[-1]) / 2
    mo = np.isin(R0["obj"], oids)
    xb0, xb1 = min(R0["x0"][mo].min(), R0["x1"][mo].min()), max(R0["x0"][mo].max(), R0["x1"][mo].max())
    yb0, yb1 = min(R0["y0"][mo].min(), R0["y1"][mo].min()), max(R0["y0"][mo].max(), R0["y1"][mo].max())
    sup = CP.feat_mask(R0, CP.SUPPORT_FEATS) & (np.minimum(R0["x0"], R0["x1"]) >= xb0 - 1) & \
        (np.maximum(R0["x0"], R0["x1"]) <= xb1 + 1) & (np.minimum(R0["y0"], R0["y1"]) >= yb0 - 1) & \
        (np.maximum(R0["y0"], R0["y1"]) <= yb1 + 1)
    sel = mo | sup
    d = target - run["run"]
    best = None
    for _ in range(4):
        R = _copyR(R0)
        for a, b_ in (("x0", "y0"), ("x1", "y1")):
            sp = (R0[a] - mid[0]) * u[0] + (R0[b_] - mid[1]) * u[1]
            mv = sel & (sp > 0)
            R[a][mv] += d * u[0]; R[b_][mv] += d * u[1]
        r = _measure(R, oids, run["z"], run["feat"], run["xy"])
        best = (R, r, dict(d=round(float(d), 4), dir=[round(float(v), 4) for v in u], mid=[round(float(v), 3) for v in mid]))
        if r is None or abs(r["run"] - target) <= 0.005:
            break
        d += target - r["run"]
    return best


def j2_fixtures(prj, res):
    """FINAL-J2 controls on the pjt3 bytes: (S-c1) the J1 z 7.08 sparse float extended to 2.10; (S-c2) the same road relabelled
    Internal solid infill; (T-c1) one anchored truck_ctl wall extended to 6.10; (T-c2) the 0.2044 truck_ctl float extended to 0.60."""
    R0 = CP.load(str(prj), 1)
    oid = {nm: [k for k, v in R0["names"].items() if v == nm] for nm in ("J1_deck_jig", "truck_ctl")}
    fl = [r for r in res["J1_deck_jig"]["_runs"] if r["feat"] == SPARSE and not r["anchored_both"] and not r.get("end_tip")]
    sf = max(fl, key=lambda r: r["run"])
    Rs, ms = stretch_float(R0, sf, oid["J1_deck_jig"], 2.10)
    g_roads(prj, tag=f"S-c1 fixture: J1 z {sf['z']} sparse float {sf['run']} extended along its road to "
                     f"{None if ms is None else ms['run']} (target 2.10)", names=("J1_deck_jig",), control=True, R=Rs)
    Rl = relabel(R0, sf, oid["J1_deck_jig"])
    g_roads(prj, tag=f"S-c2 fixture: J1 z {sf['z']} sparse float {sf['run']} relabelled Internal solid infill",
            names=("J1_deck_jig",), control=True, R=Rl)
    cr = res["truck_ctl"]["_runs"]
    wl = max([r for r in cr if r["feat"] in WALL_FEATS and r["anchored_both"]], key=lambda r: r["run"])
    Rw, mw, zi = stretch_wall(R0, wl, oid["truck_ctl"], 6.10)
    oth = [(r["feat"], r["run"], r["z"]) for r in plate_roads(prj, ("truck_ctl",), R=Rw)["truck_ctl"]["_runs"] if r["run"] > 4.0]
    g_roads(prj, tag=f"T-c1 fixture: truck_ctl z {wl['z']} anchored {wl['feat']} {wl['run']} extended to "
                     f"{None if mw is None else (mw['run'], 'anchored' if mw['anchored_both'] else 'float')} (target 6.10; stretch {zi}; all runs > 4.0 after the stretch {oth})",
            names=("truck_ctl",), control=True, R=Rw)
    ff = max([r for r in cr if not r["anchored_both"]], key=lambda r: r["run"])
    Rf, mf = stretch_float(R0, ff, oid["truck_ctl"], 0.60)
    g_roads(prj, tag=f"T-c2 fixture: truck_ctl z {ff['z']} {ff['feat']} float {ff['run']} extended along its road to "
                     f"{None if mf is None else mf['run']} (target 0.60)", names=("truck_ctl",), control=True, R=Rf)
    RES["j2_fixtures"] = dict(S_c1=ms and ms["run"], T_c1=mw and mw["run"], T_c1_zone=zi, T_c2=mf and mf["run"])


# ------------------------------------------------------------------ FINAL-J2 K2 effect gate E-T4
def flagged_ctl_runs(res):
    return [r for r in res["truck_ctl"]["_runs"] if not r["anchored_both"] or
            (r["feat"] in WALL_FEATS and r["run"] > 4.0 + 1e-9)]


def deposit_mod(R, o, drop=None, dz=None):
    m = Q.om(R, o)
    z = R["ztop"] - R["h"] / 2
    if dz is not None:
        z = z.copy(); z[dz] -= 0.16
    if drop is not None:
        m = m.copy(); m[drop] = False
    mass = R["E"][m] * FA * RHO
    u, v, w = o.unit((R["x0"][m] + R["x1"][m]) / 2, (R["y0"][m] + R["y1"][m]) / 2, z[m])
    mt = float(mass.sum())
    return mt, (np.c_[u, v, w] * mass[:, None]).sum(0) / mt


def e_t4(R, objs, inf, res):
    nm = next(n for n in objs if inf["objects"][n].get("role") == "ctl")
    o = objs[nm]
    runs = flagged_ctl_runs(res)
    rows = sorted({i for r in runs for i in run_rows(R, r, o.oids)} & set(np.flatnonzero(Q.om(R, o))))
    out_ = {}
    for lab, kw in (("(a) flagged roads removed", dict(drop=rows)), ("(b) flagged roads lowered 0.16", dict(dz=rows))):
        mr, cg = deposit_mod(R, o, **kw)
        lv = lever(mr, cg, rng_of("wing"))
        ok = abs(lv["e"]) <= T4_LIM and abs(lv["w"]) <= T4_LIM
        out_[lab] = dict(e=lv["e"], w=lv["w"], m=lv["m_roads"], ok=ok)
    ok = all(v["ok"] for v in out_.values())
    Q.gate(f"E-T4 (FINAL-J2 K2) G-T4C with the {len(runs)} flagged truck_ctl runs ({len(rows)} roads) removed / lowered 0.16: "
           f"|e|, |w| <= {T4_LIM}", ok, "; ".join(f"{k}: m {v['m']} e {v['e']} w {v['w']}" for k, v in out_.items()))
    m = Q.om(R, o)
    u, _, _ = o.unit((R["x0"] + R["x1"]) / 2, (R["y0"] + R["y1"]) / 2, R["ztop"] - R["h"] / 2)
    front = np.flatnonzero(m & (u > 2.0))
    mr, cg = deposit_mod(R, o, drop=front)
    lv = lever(mr, cg, rng_of("wing"))
    Q.control("E-T4-c (T-c3) every truck_ctl road at u > +2.0 removed (front bar and its tyres)",
              abs(lv["e"]) <= T4_LIM and abs(lv["w"]) <= T4_LIM, f"{len(front)} roads removed: m {lv['m_roads']} e {lv['e']} w {lv['w']}")
    RES["e_t4"] = dict(runs=len(runs), rows=len(rows), res=out_, ctl=dict(n=len(front), e=lv["e"], w=lv["w"]))


# ------------------------------------------------------------------ J-2 / FINAL-J2 datum flatness (builder definition D-C31-J2-1)
FLAT_AT, FLAT_COV = 0.98, 0.98          # builder definition D-C31-J2-1 (J-2 named the gate, no metric was ruled)


def _heightmap(R, oids, poly, z_sel, top, step=0.1, inset=0.25):
    import shapely as sh
    pin = poly.buffer(-inset)
    if pin.is_empty:
        return None
    x0, y0, x1, y1 = pin.bounds
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1e-9, step), np.arange(y0, y1 + 1e-9, step))
    G_ = np.c_[gx.ravel(), gy.ravel()]
    G_ = G_[sh.contains_xy(pin, G_[:, 0], G_[:, 1])]
    m = np.isin(R["obj"], oids) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0) & z_sel
    m &= (np.maximum(R["x0"], R["x1"]) >= x0 - 1) & (np.minimum(R["x0"], R["x1"]) <= x1 + 1) & \
         (np.maximum(R["y0"], R["y1"]) >= y0 - 1) & (np.minimum(R["y0"], R["y1"]) <= y1 + 1)
    idx = np.flatnonzero(m)
    H = np.full(len(G_), -np.inf if top else np.inf)
    for i in idx:
        wi = R["w"][i] if np.isfinite(R["w"][i]) else .42
        d = _segd(G_[:, 0], G_[:, 1], R["x0"][i], R["y0"][i], R["x1"][i], R["y1"][i])
        hit = d <= wi / 2
        H[hit] = np.maximum(H[hit], R["ztop"][i]) if top else np.minimum(H[hit], R["ztop"][i])
    cov = np.isfinite(H)
    if not cov.any():
        return dict(n=len(G_), cov=0.0, at=0.0, pv=None, z=None, zd=None)
    zd = float(H[cov].max() if top else H[cov].min())
    at = np.abs(H - zd) <= 0.005
    return dict(n=len(G_), cov=r4(cov.mean()), at=r4(at.mean()), zd=r4(zd), pv=r4(float(H[cov].max() - H[cov].min())),
                z=[r4(float(H[cov].min())), r4(float(H[cov].max()))])


def datum_faces(run):
    """print-frame datum polygons from the shipped jig STLs (pjt_J1.stl use frame -> rotate 180 about x + bed offset; pjt_J2.stl
    + bed offset): J1 deck (bed face), J1 prop land (top), J1 crossbar face (use z 6.00, top), J2 base (bed face)."""
    import shapely as sh
    import trimesh
    inf = json.loads((Path(run) / "pjt" / "pjt_info.json").read_text())
    geo = json.loads((Path(run) / "pjt_geom.json").read_text())
    lay, Jg = geo["layout"], geo["J"]
    J1 = trimesh.load(Path(run) / "pjt_J1.stl")
    J2 = trimesh.load(Path(run) / "pjt_J2.stl")
    o1, o2 = inf["objects"]["J1_deck_jig"]["bed_offset"], inf["objects"]["J2_stand15"]["bed_offset"]
    p1 = J1.copy(); p1.vertices = np.c_[J1.vertices[:, 0] + o1[0], -J1.vertices[:, 1] + o1[1], -J1.vertices[:, 2] + o1[2]]
    p2 = J2.copy(); p2.vertices = J2.vertices + np.asarray(o2)

    def sec(m, z, xr=None):
        s = m.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
        pl, _ = s.to_planar(to_2D=np.eye(4))
        poly = sh.union_all([sh.Polygon(p.exterior.coords, [h.coords for h in p.interiors]) for p in pl.polygons_full])
        if xr is not None:
            poly = poly.intersection(sh.box(xr[0], -1e3, xr[1], 1e3))
        return poly
    ztop1 = float(p1.bounds[1][2])
    z_bar = o1[2] - Jg["aft_z0"]
    xa = lay["x_a"] + o1[0]
    return dict(
        J1_deck=dict(oid="J1_deck_jig", poly=sec(p1, 0.05), top=False, z_exp=None, inset=0.25),
        J1_prop_land=dict(oid="J1_deck_jig", poly=sec(p1, ztop1 - 0.05), top=True, z_exp=ztop1, inset=0.10),
        J1_crossbar=dict(oid="J1_deck_jig", poly=sec(p1, z_bar - 0.05, (xa - Jg["aft_t"], xa)), top=True, z_exp=z_bar, inset=0.25),
        J2_base=dict(oid="J2_stand15", poly=sec(p2, 0.05), top=False, z_exp=None, inset=0.25))


def g_datum(prj, run, tag="pjt3", fixture=None, control=False):
    R = CP.load(str(prj), 1)
    faces = datum_faces(run)
    res = {}
    for nm, f in faces.items():
        oids = [k for k, v in R["names"].items() if v == f["oid"]]
        if fixture and nm == fixture[0]:
            R = fixture[1](R, oids, f)
        if f["top"]:
            zsel = R["ztop"] >= f["z_exp"] - 1.0
        else:
            zsel = R["ztop"] <= 1.0
        res[nm] = _heightmap(R, oids, f["poly"], zsel, f["top"], inset=f["inset"])
        res[nm]["area"] = r4(f["poly"].area)
        if f["z_exp"] is not None:
            res[nm]["z_cad"] = r4(f["z_exp"])
    ok = all(v and v["cov"] >= FLAT_COV and v["at"] >= FLAT_AT for v in res.values())
    sep = None
    if res["J1_prop_land"]["zd"] is not None and res["J1_crossbar"]["zd"] is not None:
        sep = (r4(res["J1_prop_land"]["zd"] - res["J1_crossbar"]["zd"]), r4(res["J1_prop_land"]["z_cad"] - res["J1_crossbar"]["z_cad"]))
    (Q.control if control else Q.gate)(
        f"DATUM-FLAT (J-2 / FINAL-J2; D-C31-J2-1) {tag}: deposited height map over each datum face (0.1 grid, inset), covered >= "
        f"{FLAT_COV} and >= {FLAT_AT} of the face at its datum course", ok,
        "; ".join(f"{k}: covered {v['cov']} at datum course {v['at']} (z {v['zd']}, CAD {v.get('z_cad')}; INFO P-V {v['pv']}, "
                  f"area {v['area']}, n {v['n']})" for k, v in res.items())
        + f"; INFO J1 prop land - crossbar face deposited {sep[0] if sep else None} vs CAD {sep[1] if sep else None}")
    RES.setdefault("datum", {})[tag] = res
    return ok


def _fx_band(dz):
    """fixture: the face-course roads crossing a 3.0 band across the long axis of the face (at its centroid): top face -> lowered dz;
    bed face -> removed (the next course becomes the lowest)."""
    def f(R, oids, face):
        R = _copyR(R)
        c = face["poly"].centroid
        bx0, by0, bx1, by1 = face["poly"].bounds
        ax = 0 if bx1 - bx0 >= by1 - by0 else 1                 # band across the long axis of the face
        a0, a1 = (R["x0"], R["x1"]) if ax == 0 else (R["y0"], R["y1"])
        cc = c.x if ax == 0 else c.y
        m = np.isin(R["obj"], oids) & (np.maximum(a0, a1) >= cc - 1.5) & (np.minimum(a0, a1) <= cc + 1.5)   # roads crossing the band
        m &= (R["ztop"] >= face["z_exp"] - 0.05) if face["top"] else (R["ztop"] <= 0.5)
        if face["top"]:
            R["ztop"][m] -= dz
        else:
            R["feat"][m] = -1                    # bed face: first-course roads of the band removed (next course is the lowest)
        return R
    return f


_REF = {}


def eval_plate(R, objs, inf, prj, tag):
    dep = {}
    for nm, o in objs.items():
        fam, role = o.fam, inf["objects"][nm].get("role") or nm
        mr, cg, Pts = deposit(R, o)
        lv = lever(mr, cg, rng_of(fam))
        clv, cmg, cbb = cad_lever(prj, o, fam)
        dbb = (Pts.min(0), Pts.max(0))
        dc = [r4((dbb[0][i] + dbb[1][i]) / 2 - (cbb[0][i] + cbb[1][i]) / 2) for i in range(2)]
        dep[role] = dict(fam=fam, name=nm, lever=lv, cg=[r4(c) for c in cg], cad_lever=clv, cad_mass=r4(cmg),
                         mass_ratio=r4(mr / cmg), bbox_centre_d_uv=dc)
        out(f"INFO Z6 {tag} {role} ({nm}): deposited CG (u, v, w) {dep[role]['cg']} m {r4(mr)} g = {r4(mr / cmg)} x CAD "
            f"{r4(cmg)} g; CAD (3MF via unit map) L {clv['L']}; deposit-vs-CAD bbox centre d(u, v) {dc}")
        if role in ("wing", "body") or nm.startswith("truck_Gear_"):
            if fam not in _REF:
                _REF[fam] = cad_ref(fam)
            ref = _REF[fam]
            regd = max(abs(clv["L"][k] - ref[k]) for k in ref)
            Q.gate(f"Z6-REG {tag} {role}: 3MF CAD lever through the unit map = live c31geo CAD within 0.002, bbox centre "
                   f"within 0.05", regd <= 0.002 and max(abs(d) for d in dc) <= 0.05,
                   f"3MF CAD L {clv['L']} vs c31geo {ref} (max d {r4(regd)}); bbox centre d(u, v) {dc}")
            dep[role]["cad_ref"] = ref
            ok, ck = judge(lv)
            Q.gate(f"Z6 G-T1/G-T1m {tag} {role} deposited (L >= 1.30 and >= 1.41 over {list(rng_of(fam))})", ok, line(lv, ck))
            dep[role]["t1e"] = g_t1e(mr, cg, fam, f"{tag} {role}")
    return dep


# ------------------------------------------------------------------ FINAL-J J-5 G-T1e (deposited, F1 floor at admitted endpoints)
ENDPOINTS = {"wing": (69.5, 70.27), "body": (0.0,)}      # world deg: wing measured climb ends, body 0 deg release
T1E_MIN = 1.30


def lever_at(m_roads, cg, ang, pin=True):
    pm = PIN_G if pin else 0.0
    mt = m_roads + pm
    e, w = -cg[0] * m_roads / mt, cg[2] * m_roads / mt
    return {f"{a:g}": r4(e * math.cos(math.radians(a)) + w * math.sin(math.radians(a))) for a in ang}, r4(mt), pm


def t1e_judge(L, mt, mr, pm):
    ck = {"pin in mass": abs(mt - mr - PIN_G) <= 1e-4 and pm == PIN_G,
          f"L>={T1E_MIN} (F1) at every endpoint": min(L.values()) >= T1E_MIN}
    return all(ck.values()), ck


def g_t1e(mr, cg, fam, tag, control=False, pin=True):
    L, mt, pm = lever_at(mr, cg, ENDPOINTS[fam], pin=pin)
    ok, ck = t1e_judge(L, mt, r4(mr), pm)
    txt = (f"m_roads {r4(mr)} + pin {pm} = {mt} g; L at {list(L)} deg world = {list(L.values())} (min {min(L.values())}) -> "
           + " ".join(f"{k}:{'ok' if v else 'FAIL'}" for k, v in ck.items()))
    (Q.control if control else Q.gate)(f"G-T1e (J-5) {tag} deposited lever at the admitted endpoints", ok, txt)
    return dict(L=L, m_total=mt, ok=ok)


def main():
    run = opt("pjt")
    R, objs, inf, prj, sha = load_plate(run, "pjt", "C31_PJT31.gcode.3mf", "pjt_info.json")
    out(f"== Z6 deposited lever: {prj} sha {sha[:12]} (info {inf['sha256'][:12]}), {len(R['x0'])} rows, pin {C.PIN_LEN} {PIN_G} g")
    Q.gate("Z6-HASH shipped bytes", sha == inf["sha256"], f"project {sha[:12]} info {inf['sha256'][:12]}")
    dep = eval_plate(R, objs, inf, prj, "PJ-T31")
    RES["design"] = dep
    if opt("p5"):
        Rk, ok_, ik, pk, shk = load_plate(opt("p5"), "design", "C31_P5_gear.gcode.3mf", "p5_info.json")
        out(f"== Z6 kit P5: {pk} sha {shk[:12]} (info {ik['sha256'][:12]})")
        Q.gate("Z6-HASH kit P5 shipped bytes", shk == ik["sha256"], f"project {shk[:12]} info {ik['sha256'][:12]}")
        RES["p5"] = eval_plate(Rk, ok_, ik, pk, "P5")
    # ---- FINAL-J J-1 G-T4C and J-2 PJT-ROADS on the shipped bytes
    if dep.get("ctl"):
        g_t4c(R, objs, inf)
    if opt("arch"):
        g_t4c_arch(opt("arch"))
    rres = g_roads(prj)
    if dep.get("ctl"):
        e_t4(R, objs, inf, rres)
    j2_fixtures(prj, rres)
    if opt("arch"):
        g_roads(Path(opt("arch")) / "pjt" / "C31_PJT31.gcode.3mf", tag="S-c3 (a) archive run44pjt J1", names=("J1_deck_jig",),
                control=True)
    if opt("roof2"):
        g_roads(Path(opt("roof2")) / "pjt" / "C31_PJT31.gcode.3mf", tag="S-c3 (b) J1 roof chamfers 2.0", names=("J1_deck_jig",),
                control=True)
    g_datum(prj, run)
    g_datum(prj, run, tag="DF-c1 fixture: J1 crossbar face course, 3.0 band lowered one course (0.16)",
            fixture=("J1_crossbar", _fx_band(0.16)), control=True)
    g_datum(prj, run, tag="DF-c2 fixture: J2 base first course removed over a 3.0 band",
            fixture=("J2_base", _fx_band(0.16)), control=True)
    for role in ("wing", "body"):
        lv = dep[role]["lever"]
        Rcg = math.hypot(lv["e"], lv["w"])
        phi = math.degrees(math.atan2(lv["w"], lv["e"]))
        dmax = math.degrees(math.asin(min(1.0, lv["Lmin"] / 5.0 / Rcg)))
        out(f"INFO Z6 T3 {role}: R_cg {r4(Rcg)} free-hang equilibrium {r4(phi + 90.0)} deg world; PASS limit rho <= L/5 = "
            f"{r4(lv['Lmin'] / 5)} -> delta_max {r4(dmax)} deg (hysteresis 2 delta {r4(2 * dmax)})")
        RES.setdefault("t3", {})[role] = dict(R_cg=r4(Rcg), eq=r4(phi + 90), delta_max=r4(dmax))
    # ---- controls
    b = bytearray(prj.read_bytes())
    b[len(b) // 2] ^= 0x01
    shb = hashlib.sha256(bytes(b)).hexdigest()
    Q.control("Z6-HASH-c one-byte change of the shipped project", shb == inf["sha256"], f"{shb[:12]} vs info {inf['sha256'][:12]}")
    o_w = next(o for nm, o in objs.items() if inf["objects"][nm].get("role") == "wing")
    o_w.ox += 0.10
    clv, _, _ = cad_lever(prj, o_w, "wing")
    o_w.ox -= 0.10
    ref = dep["wing"]["cad_ref"]
    regd = max(abs(clv["L"][k] - ref[k]) for k in ref)
    Q.control("Z6-REG-c wing unit map shifted 0.10 in u", regd <= 0.002, f"3MF CAD L {clv['L']} vs c31geo {ref} (max d {r4(regd)})")
    mr, cg, _ = deposit(R, o_w)
    rw = rng_of("wing")
    lv15 = lever(mr, cg, rw, samp={"15-68": [15.0], "0-53": [15.0]})
    ok, ck = judge(lv15)
    Q.control("Z6-c 15 deg-only evaluation labelled as the ranges (design wing)", ok, line(lv15, ck))
    lvn = lever(mr, cg, rw, pin=False)
    ok, ck = judge(lvn)
    dL = r4(lvn["Lmin"] - dep["wing"]["lever"]["Lmin"])
    Q.control(f"Z6-c CG without the pin (design wing; L differs by {dL}, ruled ~0.073)", ok, line(lvn, ck))
    RES["controls"] = dict(only15=lv15, nopin=dict(lvn, dL=dL))
    for role in ("wing", "body"):
        o_r = next(o for nm, o in objs.items() if inf["objects"][nm].get("role") == role)
        mr, cg, _ = deposit(R, o_r)
        t = g_t1e(mr, cg, o_r.fam, f"PJ-T31 {role} CG without the pin", control=True, pin=False)
        dLe = {k: r4(t["L"][k] - dep[role]["t1e"]["L"][k]) for k in t["L"]}
        out(f"INFO G-T1e-c {role} no-pin L minus design L per endpoint {dLe} (differs: {any(abs(v) > 1e-4 for v in dLe.values())})")
        RES["controls"][f"t1e_nopin_{role}"] = dict(t, dL=dLe)
    ctl = opt("ctl")
    if ctl:
        Rc, oc, ic, pc, shc = load_plate(ctl, "pjtctl", "C31_PJT31_Z6ctl.gcode.3mf", "pjtctl_info.json")
        out(f"== Z6 control plate {pc} sha {shc[:12]} (info {ic['sha256'][:12]})")
        for nm, o in oc.items():
            mr, cg, _ = deposit(Rc, o)
            lv = lever(mr, cg, rng_of(o.fam))
            ok, ck = judge(lv)
            Q.control(f"Z6-c {ic['objects'][nm]['role']} {o.fam} ({nm}) deposited", ok or shc != ic["sha256"], line(lv, ck))
            RES["controls"][nm] = lv
    gates = [s for s in LINES if s.startswith("GATE")]
    ctls = [s for s in LINES if s.startswith("CONTROL")]
    gf = [s.split(":")[0] for s in gates if ": FAIL" in s]
    cb = [s.split(":")[0] for s in ctls if "NEGATIVE CONTROL BAD" in s]
    out(f"SUMMARY c31pjtg: gates {len(gates)} (FAIL {len(gf)}: {gf}); controls {len(ctls)} (passing = BAD {len(cb)}: {cb})")
    (OUT / "c31pjtg.json").write_text(json.dumps(dict(lines=LINES, res=RES), indent=1, default=Q._jdef))
    (OUT / "c31pjtg.txt").write_text("\n".join(LINES) + "\n")
    return 1 if (gf or cb) else 0


if __name__ == "__main__":
    sys.exit(main())
