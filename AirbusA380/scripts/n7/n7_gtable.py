"""N7 G-TABLE (N7 lead ruling R6): table stance of the five whole N7 table units glued in the unchanged P1/P2 sockets.

usage (stand-env python, under memguard):
  n7_gtable.py OUT [--units DIR] [--seat SEAT_JSON] [--p5 SLICED_3MF [--layout LAYOUT_JSON]]

Stock
  CAD (no --p5): one contact per tyre = the lowest vertex band (<= 0.002 above the minimum) of each tyre of
    parts/<u>-table-charcoal.npz (body frame); non-tyre = the vertices of parts/<u>-table-{white,alloy}.npz.
  Deposited (--p5): sliced P5 plate, objects <u>-table, bed = print_M . body + layout offset. Per tyre the first layer
    whose object-bead footprint (bead radius - error, auxiliary and support excluded) inside the tyre window (CAD contact
    +-1.40 along the wheel plane, +-0.80 across) reaches 0.30 mm2 gives the deposited tread bottom (layer z - h) and the
    contact xy (footprint centroid). All 22 must be on the first layer. Non-tyre = the path vertices of beads on any tool
    other than the tread (charcoal) tool, at their layer bottom. Everything is mapped to the body frame by inv(print_M).
Seat: per-unit offset dz in the body frame (+ = the unit sits higher than its CAD pose) from SEAT_JSON {"N": dz, ...}
  (G-JOINT seated offsets on deposited stock when available); default 0 = the CAD pose (shoulder on its datum).
Gate, at CG X 133.42 and 140.52 (CG Y, Z of N5 G7): resting facet carrying the CG over the 22 treads
  (c3_gear_pose.rest_facet, as N5/N6); 22 treads; tyre gap max <= 0.05; nose gap <= 0.02; guaranteed nose load (LP
  minimum share over all admissible contact forces on the facet) >= 5 % and > 0; |pitch|, |roll| <= 0.10 deg; non-tyre
  clearance to the resting plane >= 0.30; CG >= 10 inside the tread polygon (hull of all treads, N6 semantics; the hull
  of the loaded contacts is reported).
Negative controls (each must FAIL): (a) a stand unit on the table: each of the five stand units in turn
  (parts/<u>-stand*.npz, CAD), and the whole stand set; (b') [A1 b4] single-tread blob WR1i -0.05, and its mirror
  WL1i -0.05 (that tread 0.05 lower); (c) BR axle lifted 0.10: each BR axle in turn; (d) nose 0.15 short (N treads
  +0.15); (e') [A1 b4] each unit in turn seated one print layer (0.12) short (unit dz -0.12) at N, WR, WL, BR, BL.
G-TABLE-TOL [A1 b3]: each of the 5 table units independently at {-0.03, 0, +0.03} from its (deposited) seat, 3^5 = 243
  seat vectors x 2 CGs = 486 stances; every stance: LP-minimum nose load >= 2 % and > 0, CG >= 10 inside, tyre gap
  <= 0.10, |pitch| and |roll| <= 0.20 deg; the worst stance per criterion is logged with its seat vector.
  Controls [A1 b5]: the box widened to +-0.12 must FAIL; a box of 243 zero vectors must reproduce the nominal gate
  exactly (identity). If TOL fails, the per-unit axle z shifts (<= +-0.05, treads only) that maximise the worst-stance
  margin are searched and REPORTED only (A1 b6; not applied: the unit geometry is not changed here).
Positive control: N6 fb4 table data through the same footprint and stance code: the fb4 P4 plate
  (n6/k16/fb4/bogies/sliced.3mf; print frame = N5 G7 body frame + layout offset, the N-wheels registered by bbox as in
  n6_g7t16), seats = fb4 offsets dL + dS (n5_g7l.offsets of n6/k16/g7t-fb4/g7t-measure.json), non-tyre = deposited
  non-tread beads + the G7 leg minimum (N-leg 1.60) at each of its tread stations. Must PASS.
[A3, N7-lead-amendment-A3 s1] Nominal: nose and BLG treads gap <= 0.05 (nose gap <= 0.02, nose load >= 5 %), every WLG
  tread gap 0.050 +- 0.005 (designed hang) at both CGs; pitch/roll <= 0.10, non-tyre >= 0.30, CG >= 10 unchanged. The N6
  positive control keeps the legacy all-tread 0.05 rule (N6 WLG were load-bearing). TOL box {-0.030, 0, +0.015} per unit
  from the as-seated pose (seats from G-JOINT --seat), criteria unchanged. TOL controls (must FAIL): t1 u1 WLG (deposited
  u5 WLG treads + CAD u1-u5 tread z, uniform 0.10 flat removed; nose failures required), t2 WLG axles +0.060 from u1 (gap
  failures required), t3 +-0.12 box, t4 both WLG seated 0.05 long (nose failures required). Zero box = nominal; sign check
  (WR -0.030 stance moves the WR treads 0.030 down); the A1 symmetric +-0.03 box is report-only. No A1 b6 search (A3 1.2.8).
"""
import argparse
import itertools
import json
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from c3_gear_pose import rest_facet          # noqa: E402  (the N5/N6 resting-facet solver)
from coupon_paths import parse_gcode         # noqa: E402

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
UNITS = ("N", "WR", "WL", "BR", "BL")
NT = dict(N=2, WR=4, WL=4, BR=6, BL=6)
CGS = (133.42, 140.52)
LIM = dict(gap=.05, nose_gap=.02, nose=.05, att=.10, non_tyre=.30, inside=10.)
WLG_BAND = (.045, .055)                                        # A3 1.2.3: WLG treads 0.050 +- 0.005 (designed hang)
TOL_LIM = dict(nose=.02, inside=10., gap=.10, att=.20)        # A1 b3
TOL_BOX, TOL_WIDE, TOL_ZERO = (-.030, 0., .015), (-.12, 0., .12), (0., 0., 0.)     # A3 1.2.1 box; t3 +-0.12 kept
TOL_SYM = (-.03, 0., .03)                                      # A1 symmetric box, A3 1.2.6: report-only
RULE = "a3"                                                    # nominal rule: "a3" (A3 1.2.3) or "legacy" (all treads <= 0.05; N6 positive)
SHIFT_MAX = .05                                                # A1 b6 per-unit axle z shift bound
AREA, WIN = .30, (1.40, .80)
TYRE = dict(M=(2.80, 1.06), N=(2.54, .91))      # R3 tyres: main 5.60 x 2.12, nose 5.08 x 1.82 (radius, half width)
G7 = json.loads((R/"n5/gear/g7/gearkit.json").read_text())["G7"]
CG_YZ = tuple(G7["cg"][1:])
N6REF = json.loads(Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/data/n6-k16-fb4-g7t-A4.json").read_text())
LOG = None


def log(s):
    print(s, flush=True)
    if LOG is not None:
        with LOG.open("a") as f:
            f.write(s+"\n")


# ---------------------------------------------------------------- stance gate (one code path for every input)
def gate(T, nontyre, cgx):
    """T: {tread name: (x, y, z)} body frame; nontyre: (n, 3) body-frame non-tyre points."""
    names = list(T)
    pts = np.array([T[n] for n in names], float)
    cg = np.array([cgx, *CG_YZ])
    r = dict(cg=cgx, n=len(names))
    best = rest_facet(pts, cg)
    if best is None:
        r.update(ok=False, why="CG outside every facet", fails=["facet"])
        return r
    nrm, p0, gaps = best
    pitch = float(np.degrees(np.arctan2(-nrm[0], nrm[2])))
    roll = float(np.degrees(np.arctan2(nrm[1], nrm[2])))
    on = np.flatnonzero(gaps < 1e-6)
    A = np.vstack([np.ones(len(on)), pts[on, 0], pts[on, 1]])
    lp = linprog(np.array([1. if names[i][0] == "N" else 0. for i in on]), A_eq=A, b_eq=np.array([1., cg[0], cg[1]]),
                 bounds=[(0, None)]*len(on), method="highs")
    share = float(lp.fun) if lp.status == 0 else -1.
    nose = [i for i, n in enumerate(names) if n[0] == "N"]
    ng = float(max(gaps[nose])) if nose else 9.
    non = float(((np.asarray(nontyre, float)-p0)@nrm).min()) if len(nontyre) else 9.
    P = sh.Point(cg[0], cg[1])
    hull = sh.MultiPoint([tuple(p[:2]) for p in pts]).convex_hull
    inside = hull.exterior.distance(P)*(1 if hull.contains(P) else -1)
    ch = sh.MultiPoint([tuple(pts[i, :2]) for i in on]).convex_hull
    inside_c = ch.exterior.distance(P)*(1 if ch.contains(P) else -1) if ch.geom_type == "Polygon" else -ch.distance(P)
    gi = int(np.argmax(gaps))
    nb = [i for i, n in enumerate(names) if n[0] in "NB"]
    wl = [i for i, n in enumerate(names) if n[0] == "W"]
    gnb = float(gaps[nb].max()) if nb else 0.
    gw = (float(gaps[wl].min()), float(gaps[wl].max())) if wl else (0., 0.)
    if RULE == "legacy":
        gcrit = dict(gap=gaps.max() <= LIM["gap"])
    else:
        gcrit = dict(gap_nose_blg=gnb <= LIM["gap"], wlg_band=bool(wl) and WLG_BAND[0]-1e-9 <= gw[0] and gw[1] <= WLG_BAND[1]+1e-9)
    crit = dict(n22=len(names) == 22, **gcrit, nose_gap=ng <= LIM["nose_gap"],
                nose=share > 1e-9 and share >= LIM["nose"], pitch=abs(pitch) <= LIM["att"], roll=abs(roll) <= LIM["att"],
                non_tyre=non >= LIM["non_tyre"], inside=inside >= LIM["inside"])
    r.update(gap_max=float(gaps.max()), gap_worst=names[gi], gap_nb=gnb, gap_wlg=gw, nose_gap=ng, nose_share=share, pitch=pitch, roll=roll,
             non_tyre=non, cg_inside=float(inside), cg_inside_loaded=float(inside_c), contacts=[names[i] for i in on],
             gaps={n: round(float(g), 4) for n, g in zip(names, gaps)}, fails=[k for k, v in crit.items() if not v],
             ok=bool(all(crit.values())))
    return r


def fmt(r):
    if "gap_max" not in r:
        return "CG %.2f %s" % (r["cg"], r.get("why"))
    return ("CG %.2f treads %d gap max %.4f (%s) N/BLG gap max %.4f WLG gaps %.4f..%.4f nose gap %.4f nose load %.2f %% pitch %+.4f roll %+.4f non-tyre %.3f "
            "CG inside %.2f (loaded contacts %.2f)%s") % (
        r["cg"], r["n"], r["gap_max"], r["gap_worst"], r["gap_nb"], r["gap_wlg"][0], r["gap_wlg"][1], r["nose_gap"], 100*r["nose_share"], r["pitch"], r["roll"],
        r["non_tyre"], r["cg_inside"], r["cg_inside_loaded"], "" if r["ok"] else " FAILS " + ",".join(r["fails"]))


LAST_T = {}


def run(base, tread_dz=None, unit_dz=None, swap=None):
    """base: {unit: (T, nontyre)}; tread_dz {tread: dz}; unit_dz {unit: dz} (treads + non-tyre); swap {unit: (T, nt)}."""
    T, NTp = {}, []
    for u in UNITS:
        t, nt = (swap or {}).get(u, base[u])
        dz = (unit_dz or {}).get(u, 0.)
        for k, p in t.items():
            T[k] = (p[0], p[1], p[2]+dz+(tread_dz or {}).get(k, 0.))
        NTp.append(np.asarray(nt, float)+[0, 0, dz])
    NTp = np.concatenate(NTp)
    LAST_T.clear(); LAST_T.update(T)
    rs = [gate(T, NTp, c) for c in CGS]
    return rs, all(x["ok"] for x in rs)


# ---------------------------------------------------------------- G-TABLE-TOL (A1 b3, b5, b6)
TOL_KEYS = (("nose", lambda r: r["nose_share"], -1), ("inside", lambda r: r["cg_inside"], -1),
            ("gap", lambda r: r["gap_max"], 1), ("pitch", lambda r: abs(r["pitch"]), 1), ("roll", lambda r: abs(r["roll"]), 1))


def tol_crit(r):
    if "gap_max" not in r:
        return dict(facet=False)
    return dict(nose=r["nose_share"] > 1e-9 and r["nose_share"] >= TOL_LIM["nose"], inside=r["cg_inside"] >= TOL_LIM["inside"],
                gap=r["gap_max"] <= TOL_LIM["gap"], pitch=abs(r["pitch"]) <= TOL_LIM["att"],
                roll=abs(r["roll"]) <= TOL_LIM["att"])


def shift_tdz(base, shift):
    """per-unit axle z shift (A1 b6) = the unit's treads only (the non-tyre points stay)."""
    return {k: shift.get(u, 0.) for u in UNITS for k in base[u][0]} if shift else None


def tol_sweep(base, box, shift=None, vecs=None):
    """Every seat vector of box^5 over UNITS (unit dz: treads + non-tyre, on top of the seats in base) x CGS.
    -> (summary, stances [(vec, r, crit, ok)])"""
    tdz = shift_tdz(base, shift)
    st, worst, nf, fby = [], {}, 0, {}
    for vec in (vecs or itertools.product(box, repeat=len(UNITS))):
        rs, _ = run(base, tread_dz=tdz, unit_dz=dict(zip(UNITS, vec)))
        for r in rs:
            c = tol_crit(r)
            ok = all(c.values())
            nf += not ok
            for k, v in c.items():
                fby[k] = fby.get(k, 0)+(not v)
            st.append((vec, r, c, ok))
            if "gap_max" not in r:
                continue
            for k, f, sg in TOL_KEYS:
                v = f(r)
                if k not in worst or sg*v > sg*worst[k]["value"]:
                    worst[k] = dict(value=float(v), seat=dict(zip(UNITS, vec)), cg=r["cg"],
                                    tread=r["gap_worst"] if k == "gap" else None, contacts=r["contacts"])
    return dict(box=list(box), shift=shift, n=len(st), fails=nf, fail_by=fby, worst=worst, ok=nf == 0), st


def vstr(seat):
    return "(" + " ".join("%s %+.3f" % (u, seat[u]) for u in UNITS) + ")"


def tol_log(tag, s, verdict):
    lim = dict(nose="nose load %.2f %% (limit >= 2 %%, > 0)", inside="CG inside %.2f (limit >= 10)",
               gap="tyre gap %.4f (limit <= 0.10)", pitch="|pitch| %.4f deg (limit <= 0.20)",
               roll="|roll| %.4f deg (limit <= 0.20)")
    for k, _, _ in TOL_KEYS:
        w = s["worst"].get(k)
        if w is None:
            continue
        v = 100*w["value"] if k == "nose" else w["value"]
        log("%s worst %s at seat vector %s CG %.2f%s; failing stances on this criterion %d" % (
            tag, lim[k] % v, vstr(w["seat"]), w["cg"], " tread %s" % w["tread"] if w["tread"] else "",
            s["fail_by"].get(k, 0)))
    log("%s box {%s} (3^5 = 243 seat vectors x 2 CGs = %d stances)%s: failing stances %d / %d (%s) -> %s" % (
        tag, ", ".join("%+.2f" % b for b in s["box"]), s["n"],
        " with axle shifts %s" % vstr(s["shift"]) if s["shift"] else "", s["fails"], s["n"],
        ", ".join("%s %d" % (k, v) for k, v in s["fail_by"].items()), verdict))


def tol_margin(st):
    """(nose margin, other margin, nose fail count): worst normalised margins over the stances (>= 0: met)."""
    mn, mo, nn = 9., 9., 0
    for vec, r, c, ok in st:
        if "gap_max" not in r:
            return -9., -9., len(st)
        nm = (r["nose_share"]-TOL_LIM["nose"])/TOL_LIM["nose"]
        om = min((TOL_LIM["gap"]-r["gap_max"])/TOL_LIM["gap"], (TOL_LIM["att"]-abs(r["pitch"]))/TOL_LIM["att"],
                 (TOL_LIM["att"]-abs(r["roll"]))/TOL_LIM["att"], (r["cg_inside"]-TOL_LIM["inside"])/TOL_LIM["inside"])
        mn, mo, nn = min(mn, nm), min(mo, om), nn+(not c.get("nose", False))
    return mn, mo, nn


def tol_key(m):
    mn, mo, nn = m
    return (min(mn, 0.), -nn, min(mn, mo))


def to_abs(a, b):
    """relative WLG / BLG shifts (against N) -> absolute per-unit shifts centred in +-SHIFT_MAX, or None."""
    lo, hi = min(0., a, b), max(0., a, b)
    if hi-lo > 2*SHIFT_MAX+1e-12:
        return None
    sn = round(-(hi+lo)/2, 4)
    return dict(N=sn, WR=round(sn+a, 4), WL=round(sn+a, 4), BR=round(sn+b, 4), BL=round(sn+b, 4))


def suggest_shift(base):
    """A1 b6 search (REPORT ONLY): symmetric per-unit axle z shifts WR = WL, BR = BL, N, each within +-0.05. The stance
    is invariant to a common shift, so the search runs over the WLG and BLG shifts relative to N: a 0.02 grid on the
    32 box corners x 2 CGs, a 0.005 refinement, then the 3 best on the full 486-stance box. Objective
    (lexicographic): nose >= 2 % at every stance first (A1 b6: non-negotiable), fewest nose failures, then the worst
    normalised margin over every TOL criterion."""
    t0 = time.time()
    corners = list(itertools.product((TOL_BOX[0], TOL_BOX[2]), repeat=len(UNITS)))
    seen = {}

    def ev(a, b):
        k = (round(a, 4), round(b, 4))
        if k not in seen:
            sh_ = to_abs(*k)
            if sh_ is None:
                seen[k] = None
            else:
                ku = tol_key(tol_margin(tol_sweep(base, TOL_BOX, sh_, corners)[1]))
                nom_ok = run(base, tread_dz=shift_tdz(base, sh_))[1]
                seen[k] = ((bool(nom_ok),)+ku, ku, sh_)
        return seen[k]

    g = np.round(np.arange(-.10, .1001, .02), 4)
    for a in g:
        for b in g:
            ev(a, b)
    best = sorted((v[0], k) for k, v in seen.items() if v is not None)[-1][1]
    for da in np.arange(-.01, .0101, .005):
        for db in np.arange(-.01, .0101, .005):
            ev(best[0]+da, best[1]+db)
    top = [k for _, k in sorted((v[0], k) for k, v in seen.items() if v is not None)[-3:]]
    full = []
    for k in top:
        s, st = tol_sweep(base, TOL_BOX, seen[k][2])
        full.append(((seen[k][0][0],)+tol_key(tol_margin(st)), k, s))
    full.sort(key=lambda q: q[0])
    key, k, s = full[-1]
    log("TOL axle-shift search (A1 b6, REPORT ONLY, not applied): %d candidates on the 64 corner stances + 3 on the full "
        "box in %.0f s; pick = nominal G-TABLE still PASS, then nose >= 2 %% everywhere, fewest nose failures, best worst "
        "normalised margin: relative WLG %+.3f BLG %+.3f vs N -> per-unit axle z shifts %s (+ = axle higher); nominal "
        "%s, worst nose margin %.3f, worst overall margin %.3f (normalised, >= 0 meets), nose failures %d" % (
            len(seen), time.time()-t0, k[0], k[1], vstr(s["shift"]), "PASS" if key[0] else "FAIL",
            key[1], key[3], -key[2]))
    # the best shift if the nominal gate is ignored (information: what nose >= 2 % everywhere would cost)
    ku_best = sorted((v[1], kk) for kk, v in seen.items() if v is not None)[-1][1]
    su, stu = tol_sweep(base, TOL_BOX, seen[ku_best][2])
    log("TOL axle-shift search, nominal ignored (information): relative WLG %+.3f BLG %+.3f -> shifts %s; nominal %s; "
        "TOL failing stances %d / %d (%s)" % (ku_best[0], ku_best[1], vstr(su["shift"]),
                                              "PASS" if seen[ku_best][0][0] else "FAIL", su["fails"], su["n"],
                                              ", ".join("%s %d" % (q, w) for q, w in su["fail_by"].items())))
    return s, su, dict(relative=dict(WLG=k[0], BLG=k[1]), shift=s["shift"], key=list(key),
                       nominal_ignored=dict(relative=list(ku_best), shift=su["shift"], summary=su),
                       grid=[dict(rel=list(kk), shift=v[2], key=list(v[0])) for kk, v in seen.items() if v is not None])


# ---------------------------------------------------------------- N7 CAD stock
def label(unit, v, axles, yc):
    ax = np.array(sorted(axles, key=lambda a: a[0]), float)
    ia = (((v[:, None, :]-ax[None, :, :])[..., [0, 2]])**2).sum(-1).argmin(1)
    lab = np.empty(len(v), object)
    for i in range(len(ax)):
        for s in (1, -1):
            m = (ia == i) & (np.sign(v[:, 1]-yc) == s)
            lab[m] = ("NR" if s > 0 else "NL") if unit == "N" else "%s%d%s" % (unit, i+1, "o" if s == np.sign(yc) else "i")
    return lab


def cad_unit(udir, U, unit, state="table", dz=0.):
    info = U[f"{unit}-{state}"]
    v = np.load(udir/"parts"/f"{unit}-{state}-charcoal.npz")["v"].astype(float)
    nt = np.concatenate([np.load(udir/"parts"/f"{unit}-{state}-{c}.npz")["v"] for c in ("white", "alloy")]).astype(float)
    lab = label(unit, v, info["axles"], info["P"][1])
    T = {}
    for nm in sorted(set(lab)):
        m = lab == nm
        z0 = v[m, 2].min()
        b = m & (v[:, 2] <= z0+.002)
        T[nm] = (float(v[b, 0].mean()), float(v[b, 1].mean()), float(z0+dz))
    if len(T) != NT[unit]:
        raise SystemExit("unit %s-%s: %d tyres found, %d expected" % (unit, state, len(T), NT[unit]))
    return T, nt+[0, 0, dz]


# ---------------------------------------------------------------- deposited stock
def plate_layers(p3, zmax=3.2):
    with zipfile.ZipFile(p3) as z:
        raw = z.read("Metadata/plate_1.gcode").decode()
    out = []
    for line in raw.splitlines(True):
        if line.startswith("; Z_HEIGHT:") and float(line.split(":")[1]) > zmax:
            break
        out.append(line)
    return parse_gcode(out)[0]


def deposited(Ls, objs):
    """objs {obj: dict(unit, M (4x4 body->bed), cad {tread: body xyz}, bbox (x0, y0, x1, y1) bed)}.
    -> {obj: dict(T {tread: body xyz}, first {tread: layer idx}, area, tool, nt (n, 3) body)}"""
    res = {}
    for o, d in objs.items():
        Mi = np.linalg.inv(d["M"])
        wins = {}
        for k, p in d["cad"].items():
            c = (d["M"]@np.r_[p, 1.])[:3]
            wins[k] = sh.box(c[0]-WIN[0], c[1]-WIN[1], c[0]+WIN[0], c[1]+WIN[1])
        hit = {}
        for li, L in enumerate(Ls):
            bs = [q for q in L.beads if not q.auxiliary and q.path.length > 0]
            for k, w in wins.items():
                if k in hit:
                    continue
                x0, y0, x1, y1 = w.bounds
                cand = [q for q in bs if q.bbox[0] <= x1 and q.bbox[1] <= y1 and q.bbox[2] >= x0 and q.bbox[3] >= y0]
                if not cand:
                    continue
                fp = sh.union_all(sh.buffer([q.path for q in cand], [max(q.radius-q.error, 1e-3) for q in cand], quad_segs=12)) & w
                if fp.area >= AREA:
                    tools = {}
                    for q in cand:
                        a = (sh.buffer(q.path, max(q.radius-q.error, 1e-3)) & w).area
                        tools[q.tool] = tools.get(q.tool, 0.)+a
                    cx, cy = fp.centroid.coords[0]
                    hit[k] = (li, L.z-L.h, fp.area, max(tools, key=tools.get), (cx, cy))
            if len(hit) == len(wins):
                break
        tool = max(set(h[3] for h in hit.values()), key=[h[3] for h in hit.values()].count) if hit else None
        T = {}
        for k, (li, zb, a, t, (cx, cy)) in hit.items():
            T[k] = tuple((Mi@np.array([cx, cy, zb, 1.]))[:3])
        x0, y0, x1, y1 = d["bbox"]
        pts, tt = [], []
        for L in Ls:
            for q in L.beads:
                if q.auxiliary or q.path.length == 0:
                    continue
                if not (q.bbox[0] <= x1 and q.bbox[1] <= y1 and q.bbox[2] >= x0 and q.bbox[3] >= y0):
                    continue
                for cx, cy in np.asarray(q.path.coords):
                    pts.append((cx, cy, L.z-L.h))
                    tt.append(q.tool == tool)
        nt = (np.c_[np.array(pts).reshape(-1, 3), np.ones(len(pts))]@Mi.T)[:, :3] if pts else np.zeros((0, 3))
        # non-tyre = any bead on another tool, or a tread-tool bead outside every tyre envelope (axle along body Y:
        # radius <= R + 0.08 from the axle in XZ and |y - wheel y| <= W/2 + 0.08)
        tt = np.array(tt, bool)
        inside = np.zeros(len(nt), bool)
        for (ax, ay, az), rr, hw in d["tyres"]:
            inside |= (np.hypot(nt[:, 0]-ax, nt[:, 2]-az) <= rr+.08) & (np.abs(nt[:, 1]-ay) <= hw+.08)
        nt = nt[~tt | ~inside]
        res[o] = dict(T=T, first={k: h[0] for k, h in hit.items()}, area={k: round(h[2], 3) for k, h in hit.items()},
                      tool=tool, nt=nt, zmax=Ls[-1].z)
    return res


def dep_report(tag, dep, units_of):
    on_bed = 0
    for o, d in dep.items():
        u = units_of[o]
        f1 = sum(1 for k, li in d["first"].items() if li == 0)
        on_bed += min(f1, NT[u])
        late = {k: li for k, li in d["first"].items() if li != 0}
        miss = NT[u]-len(d["T"])
        log("%s deposited %s: %d / %d treads on the first layer, areas %s mm2, tread tool T%s, non-tyre points %d (lowest "
            "body z %.3f)%s%s" % (tag, o, f1, NT[u], sorted(d["area"].values()), d["tool"], len(d["nt"]),
                                  d["nt"][:, 2].min() if len(d["nt"]) else float("nan"),
                                  " LATE %s" % late if late else "", " MISSING %d" % miss if miss else ""))
    return on_bed


# ---------------------------------------------------------------- N6 fb4 positive control
def n6_positive():
    import n5_gear as G
    import n5_nose as N
    import n5_g7l as L
    P4 = R/"n6/k16/fb4/bogies/sliced.3mf"
    lay = json.loads((P4.parent/"layout.json").read_text())
    m = json.loads((R/"n6/k16/g7t-fb4/g7t-measure.json").read_text())
    off = L.offsets(m)
    log("POSITIVE N6 fb4: seats dL+dS (n5_g7l.offsets of g7t-fb4/g7t-measure.json) %s; reference %s" % (
        {k: round(v, 4) for k, v in off.items()}, {k: round(v, 4) for k, v in N6REF["offsets"].items()}))
    objs, units_of = {}, {}
    for h, sg in (("WR", 1), ("WL", -1), ("BR", 1), ("BL", -1)):
        S = G.SPEC[h[0]+"R"]
        cad = {}
        for i, x in enumerate(S["axles"]):
            for io, s in (("o", 1), ("i", -1)):
                cad["%s%d%s" % (h, i+1, io)] = (x, sg*S["strut"][1]+s*sg*S["off"][i], G7["tread"]["%s%d%s" % (h, i+1, io)])
        M = np.eye(4)
        M[:3, 3] = lay[h+"-bogie"]["offset"]
        b = lay[h+"-bogie"]["bbox"]
        objs[h+"-bogie"] = dict(unit=h, M=M, cad=cad, bbox=(b[0][0]-.3, b[0][1]-.3, b[1][0]+.3, b[1][1]+.3),
                                tyres=[((p[0], p[1], G.ZP+G.AXZ), G.TYRE_R, G.TYRE_W/2) for p in cad.values()])
        units_of[h+"-bogie"] = h
    w7 = np.load(R/"n5/gear/g7/parts/N-wheels.npz")["v"].astype(float).min(0)
    M = np.eye(4)
    M[:3, 3] = np.array(lay["N-wheels"]["bbox"][0])-w7          # print -> G7 frame by bbox (as n6_g7t16)
    b = lay["N-wheels"]["bbox"]
    objs["N-wheels"] = dict(unit="N", M=M, cad={nm: (N.AX[0], s*N.TYRE_Y, G7["tread"][nm]) for s, nm in ((1, "NR"), (-1, "NL"))},
                            bbox=(b[0][0]-.3, b[0][1]-.3, b[1][0]+.3, b[1][1]+.3),
                            tyres=[((N.AX[0], s*N.TYRE_Y, N.AX[1]), N.TYRE_D/2, N.TYRE_W/2) for s in (1, -1)])
    units_of["N-wheels"] = "N"
    t0 = time.time()
    Ls = plate_layers(P4)
    dep = deposited(Ls, objs)
    log("POSITIVE N6 fb4 P4 %s: %d layers to z %.2f parsed in %.0f s" % (P4, len(Ls), Ls[-1].z, time.time()-t0))
    nb = dep_report("POSITIVE N6 fb4", dep, units_of)
    base = {}
    lnt = G7["lowest_non_tyre"]
    for o, d in dep.items():
        u = units_of[o]
        legz = lnt["N-leg"] if u == "N" else None
        nt = d["nt"]
        if legz is not None:
            nt = np.r_[nt, [(p[0], p[1], legz) for p in d["T"].values()]]
        base[u] = (d["T"], nt+[0, 0, off[u]])
    for u in UNITS:
        base[u] = ({k: (p[0], p[1], p[2]+off[u]) for k, p in base[u][0].items()}, base[u][1])
    rs, ok = run(base)
    for r in rs:
        ref = next(x for x in N6REF["gate"] if abs(x["cg"]-r["cg"]) < 1e-6)
        log("POSITIVE N6 fb4 %s | N6 reference: gap max %.4f nose share %.2f %% pitch %.4f CG inside %.2f" % (
            fmt(r), ref["gap_max"], 100*ref["nose_share"], ref["pitch"], ref["cg_inside"]))
    pos = ok and nb == 22
    log("POSITIVE N6 fb4: %d / 22 treads on the first layer; gate %s -> %s" % (
        nb, "PASS" if ok else "FAIL", "POSITIVE CONTROL OK" if pos else "POSITIVE CONTROL FAILED"))
    return pos, dict(offsets=off, deposited_on_bed=nb, gate=rs)


# ---------------------------------------------------------------- main
def main():
    global LOG
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--units", default=str(R/"n7/r1/units/u1"))
    ap.add_argument("--seat", default=None)
    ap.add_argument("--p5", default=None)
    ap.add_argument("--layout", default=None)
    ap.add_argument("--t1-wseat", default=None, help="A5 s8: seats json of the snapped units WITHOUT the W face offset dW "
                                                    "(pre-fix W seats); t1 = new nominal with WR/WL at those seats")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    LOG = out/"gtable.log"
    udir = Path(a.units).resolve()
    U = json.loads((udir/"units.json").read_text())
    seat = {u: 0. for u in UNITS}
    if a.seat:
        sj = json.loads(Path(a.seat).read_text())
        sj = sj.get("seats", sj)
        for u in UNITS:
            v = sj.get(u, sj.get(u+"-table"))
            if v is None:
                raise SystemExit("seat json lacks unit %s" % u)
            seat[u] = float(v["dz"] if isinstance(v, dict) else v)
    stock = "deposited P5 %s" % a.p5 if a.p5 else "CAD stock %s" % udir
    log("G-TABLE %s | seats %s (%s)" % (stock, seat, a.seat or "no G-JOINT seat file yet: seats 0 = CAD pose, shoulder "
                                                               "on its datum"))
    res = dict(stock=stock, seat=seat)
    base = {}
    on_bed = None
    if a.p5:
        p5 = Path(a.p5).resolve()
        lay = json.loads(Path(a.layout or p5.parent/"layout.json").read_text())
        objs, units_of = {}, {}
        for u in UNITS:
            o = u+"-table"
            if o not in lay:
                raise SystemExit("layout lacks %s" % o)
            if any(abs(x) > 1e-9 for x in lay[o].get("rot", [0, 0, 0])):
                raise SystemExit("layout %s rot %s: only translated objects are supported" % (o, lay[o]["rot"]))
            M = np.array(U[o]["print_M"], float)
            M[:3, 3] += lay[o]["offset"]
            T, _ = cad_unit(udir, U, u)
            pb = U[o]["print_bbox"]
            ox = lay[o]["offset"]
            ax = sorted(U[o]["axles"], key=lambda q: q[0])
            rr, hw = (TYRE["N"] if u == "N" else TYRE["M"])
            objs[o] = dict(unit=u, M=M, cad=T, bbox=(pb[0]+ox[0]-.3, pb[1]+ox[1]-.3, pb[3]+ox[0]+.3, pb[4]+ox[1]+.3),
                           tyres=[((ax[0 if u == "N" else int(k[2])-1][0], p[1], ax[0 if u == "N" else int(k[2])-1][2]), rr, hw)
                                  for k, p in T.items()])
            units_of[o] = u
        t0 = time.time()
        Ls = plate_layers(p5)
        log("P5 %s: %d layers to z %.2f parsed in %.0f s" % (p5, len(Ls), Ls[-1].z, time.time()-t0))
        dep = deposited(Ls, objs)
        on_bed = dep_report("P5", dep, units_of)
        for o, d in dep.items():
            u = units_of[o]
            base[u] = ({k: (p[0], p[1], p[2]+seat[u]) for k, p in d["T"].items()}, d["nt"]+[0, 0, seat[u]])
        res["deposited"] = {o: dict(first=d["first"], area=d["area"], tool=d["tool"]) for o, d in dep.items()}
    else:
        for u in UNITS:
            base[u] = cad_unit(udir, U, u, dz=seat[u])
    for u in UNITS:
        log("treads %s: %s" % (u, {k: tuple(round(float(c), 4) for c in p) for k, p in base[u][0].items()}))
    rs, ok = run(base)
    n_ok = (on_bed == 22) if on_bed is not None else sum(len(base[u][0]) for u in UNITS) == 22
    for r in rs:
        log("GATE G-TABLE %s -> %s" % (fmt(r), "PASS" if r["ok"] else "FAIL"))
    if on_bed is not None:
        log("GATE G-TABLE deposited treads on the bed: %d / 22 -> %s" % (on_bed, "PASS" if on_bed == 22 else "FAIL"))
    ok = ok and n_ok
    res["gate"] = rs
    # ---------------- G-TABLE-TOL (A1 b3)
    t0 = time.time()
    tol, tol_st = tol_sweep(base, TOL_BOX)
    tol_log("GATE G-TABLE-TOL", tol, "PASS" if tol["ok"] else "FAIL")
    log("GATE G-TABLE-TOL %d stances in %.0f s" % (tol["n"], time.time()-t0))
    res["tol"] = dict(tol, stances=[dict(seat=list(v), cg=r["cg"], ok=k, gap=r.get("gap_max"), nose=r.get("nose_share"),
                                         pitch=r.get("pitch"), roll=r.get("roll"), inside=r.get("cg_inside"),
                                         contacts=r.get("contacts"), fails=[q for q, w in c.items() if not w])
                                    for v, r, c, k in tol_st])
    # ---------------- negative controls
    ctl = {}

    def control(key, text, rs_):
        bad = all(x["ok"] for x in rs_)
        log("CONTROL G-TABLE (%s) %s: %s -> %s" % (key, text, "; ".join(fmt(x) for x in rs_),
                                                   "CONTROL PASSED (BAD)" if bad else "NEGATIVE CONTROL OK"))
        ctl.setdefault(key, []).append(dict(text=text, failed=not bad, gate=rs_))
        return not bad

    c_ok = True
    stand = {u: cad_unit(udir, U, u, "stand", dz=seat[u]) for u in UNITS}
    for u in UNITS:
        c_ok &= control("a", "stand unit %s-stand on the table (CAD, seated as %s-table)" % (u, u), run(base, swap={u: stand[u]})[0])
    c_ok &= control("a", "whole stand set on the table", run(base, swap=stand)[0])
    for t in ("WR1i", "WL1i"):                                       # A1 b4 (b'), replaces (b)
        c_ok &= control("b'", "single-tread blob %s -0.05 (that tread 0.05 lower)" % t, run(base, tread_dz={t: -.05})[0])
    for i in (1, 2, 3):
        c_ok &= control("c", "BR axle %d lifted 0.10" % i, run(base, tread_dz={k: .10 for k in base["BR"][0] if k[2] == str(i)})[0])
    c_ok &= control("d", "nose 0.15 short (N treads +0.15)", run(base, tread_dz={k: .15 for k in base["N"][0]})[0])
    for u in UNITS:                                                  # A1 b4 (e'), replaces (e)
        c_ok &= control("e'", "%s seated one layer (0.12) short (unit -0.12)" % u, run(base, unit_dz={u: -.12})[0])
    # ---------------- G-TABLE-TOL controls (A1 b5)
    wide, wide_st = tol_sweep(base, TOL_WIDE)
    tol_log("CONTROL G-TABLE-TOL (+-0.12 box)", wide, "CONTROL PASSED (BAD)" if wide["ok"] else "NEGATIVE CONTROL OK")
    c_ok &= not wide["ok"]
    ctl["tol_wide"] = [dict(text="TOL box widened to +-0.12", failed=not wide["ok"], summary=wide)]
    zero, zero_st = tol_sweep(base, TOL_ZERO)
    nom = {r["cg"]: r for r in rs}
    same = sum(1 for v, r, c, k in zero_st if r == nom[r["cg"]])
    ident = same == len(zero_st) == 486
    log("CONTROL G-TABLE-TOL (zero box: 243 all-zero seat vectors x 2 CGs): %d / %d stances identical to the nominal "
        "gate (every field, exact float equality) -> %s" % (same, len(zero_st), "POSITIVE CONTROL OK" if ident else
                                                           "POSITIVE CONTROL FAILED"))
    res["controls"] = ctl
    res["tol_identity"] = dict(identical=same, n=len(zero_st), ok=bool(ident))
    # ---------------- A3 1.2.5 TOL controls (each must FAIL on the A3 box), 1.2.6 sign check and symmetric box (report-only)
    def tshift(b, tdz):
        return {u: ({k: (p[0], p[1], p[2]+tdz.get(k, 0.)) for k, p in b[u][0].items()}, b[u][1]) for u in UNITS}
    u1dir = R/"n7/r1/units/u1"
    U1 = json.loads((u1dir/"units.json").read_text())
    dl = {}
    for u in UNITS:
        a1_, b1_ = cad_unit(u1dir, U1, u)[0], cad_unit(udir, U, u)[0]
        dl[u] = {k: a1_[k][2]-b1_[k][2] for k in b1_}
    flat = float(np.median([v for u in ("N", "BR", "BL") for v in dl[u].values()]))
    d1 = {k: v-flat for u in ("WR", "WL") for k, v in dl[u].items()}
    log("TOL t1 source: CAD tread z u1 - %s per tread (body z): %s; uniform part (median of N/BLG, the 0.10 tread flat) %+.4f; "
        "u1 WLG = deposited %s WLG treads + (delta - uniform): %s" % (udir.name, {u: {k: round(v, 4) for k, v in d.items()} for u, d in dl.items()},
                                                                       flat, udir.name, {k: round(v, 4) for k, v in d1.items()}))
    tctl = {}

    def tolctl(key, text, b, box, need):
        s, _ = tol_sweep(b, box)
        failed = s["fails"] > 0 and all(s["fail_by"].get(q, 0) > 0 for q in need)
        tol_log("CONTROL G-TABLE-TOL (%s) %s" % (key, text), s, "NEGATIVE CONTROL OK" if failed else "CONTROL PASSED (BAD)")
        for r in run(b)[0]:
            log("CONTROL G-TABLE-TOL (%s) nominal of that geometry: %s" % (key, fmt(r)))
        tctl[key] = dict(text=text, failed=bool(failed), need=list(need), summary=s)
        return failed

    if a.t1_wseat:                                                   # A5 s8: t1 = snapped units without dW (W at the pre-fix seat)
        sp = json.loads(Path(a.t1_wseat).read_text()); sp = sp.get("seats", sp)
        w1 = {u: float((lambda v: v["dz"] if isinstance(v, dict) else v)(sp.get(u, sp.get(u+"-table"))))-seat[u] for u in ("WR", "WL")}
        log("TOL t1 source (A5 s8): W seats without dW from %s; unit dz vs the new nominal %s" % (a.t1_wseat, {u: round(v, 4) for u, v in w1.items()}))
        b1 = {u: (({k: (p[0], p[1], p[2]+w1[u]) for k, p in base[u][0].items()}, base[u][1]+[0, 0, w1[u]]) if u in w1 else base[u]) for u in UNITS}
        c_ok &= tolctl("t1", "snapped units without dW (WR/WL at the pre-fix seats, unit dz %s); nose float (nose < 2 %% or = 0) must be seen"
                       % {u: round(v, 4) for u, v in w1.items()}, b1, TOL_BOX, ("nose",))
    else:
        c_ok &= tolctl("t1", "u1 WLG (no A3 axle adjustment) on the A3 box; nose float (nose < 2 %) must be seen", tshift(base, d1), TOL_BOX, ("nose",))
    d2 = {k: v+.060 for k, v in d1.items()}
    c_ok &= tolctl("t2", "WLG overshoot: both WLG axles raised +0.060 from u1 (tread dz vs %s %s); gap > 0.10 must be seen" % (
        udir.name, {k: round(v, 4) for k, v in d2.items()}), tshift(base, d2), TOL_BOX, ("gap",))
    c_ok &= tolctl("t3", "box widened to +-0.12 (kept)", base, TOL_WIDE, ())
    b4 = {u: (({k: (p[0], p[1], p[2]-.05) for k, p in base[u][0].items()}, base[u][1]+[0, 0, -.05]) if u in ("WR", "WL") else base[u]) for u in UNITS}
    c_ok &= tolctl("t4", "both WLG units seated 0.05 long (unit dz -0.05 from the new nominal); nose unload (nose < 2 % or = 0) must be seen", b4, TOL_BOX, ("nose",))
    res["tol_controls"] = tctl
    run(base); Tn = dict(LAST_T); rn = run(base)[0]
    rs_sg = run(base, unit_dz={"WR": -.030})[0]; Ts = dict(LAST_T)
    dzs = {k: round(Ts[k][2]-Tn[k][2], 4) for k in Tn if k.startswith("WR")}
    dgs = {k: round(rs_sg[1]["gaps"][k]-rn[1]["gaps"][k], 4) for k in Tn if k.startswith("WR")}
    oth = max(abs(Ts[k][2]-Tn[k][2]) for k in Tn if not k.startswith("WR"))
    sign_ok = all(abs(v+.030) < 1e-9 for v in dzs.values()) and oth == 0
    log("SIGN CHECK WR -0.030 stance: WR tread body z change %s (others max |dz| %.4f); WR gap change at CG %.2f %s -> %s" % (
        dzs, oth, CGS[1], dgs, "OK (WR treads 0.030 lower)" if sign_ok else "SIGN CHECK FAILED"))
    sym, _ = tol_sweep(base, TOL_SYM)
    tol_log("REPORT-ONLY G-TABLE-TOL (A1 symmetric +-0.03 box)", sym, "report-only: %s" % ("would PASS" if sym["ok"] else "would FAIL"))
    res["tol_sym_report_only"] = sym
    res["sign_check"] = dict(wr_dz=dzs, wr_dgap=dgs, ok=bool(sign_ok))
    # ---------------- A3 1.2.8: no second adjustment (the A1 b6 search is not run)
    if not tol["ok"]:
        log("GATE G-TABLE-TOL FAIL: A3 1.2.8 allows no second adjustment; the N7 table set does not ship (N6 fb4 P5 stays). "
            "The A1 b6 axle-shift search is not run.")
    global RULE
    RULE = "legacy"
    pos, res["positive"] = n6_positive()
    RULE = "a3"
    ok_all = ok and tol["ok"] and c_ok and pos and ident and sign_ok
    log("GATE G-TABLE %s -> %s | GATE G-TABLE-TOL -> %s | %s | %s | %s | %s" % (
        stock, "PASS" if ok else "FAIL", "PASS" if tol["ok"] else "FAIL",
        "NEGATIVE CONTROL OK (all)" if c_ok else "NEGATIVE CONTROL FAILED",
        "POSITIVE CONTROL OK (N6 fb4, legacy all-tread 0.05 rule)" if pos else "POSITIVE CONTROL FAILED (N6 fb4)",
        "POSITIVE CONTROL OK (TOL identity)" if ident else "POSITIVE CONTROL FAILED (TOL identity)",
        "SIGN CHECK OK" if sign_ok else "SIGN CHECK FAILED"))
    res.update(ok=bool(ok), tol_ok=bool(tol["ok"]), controls_ok=bool(c_ok), positive_ok=bool(pos), identity_ok=bool(ident))
    (out/"gtable.json").write_text(json.dumps(res, indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else float(x)))
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
