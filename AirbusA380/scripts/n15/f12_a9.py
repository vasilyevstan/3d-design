#!/usr/bin/env python3
"""N15 F12 reader, Amendment 9 (rulings/N15-lead-final.md A9.2 R5, R6 and Table B; A9.4 controls).
f12_audit.py thresholds unchanged (THIN opening r 0.225 / area 0.02 / reach 0.20; PLATE 4 courses / area 0.05; ENGRAVE
closing r 0.15 / area 0.01 / long 0.20; CHEEK <= 0.785). The only reader changes are:
  R5  ENGRAVE: the residue N = closing(C, 0.15) - C is opened at r 0.005 before the per-component test (N = opening(N,
      0.005); split and test as before). Disclosure: every ENGRAVE item of the unopened reader that disappears, with its
      max thickness overall and outside 0.20 of a concave vertex of C; each must be <= 0.010 there, or the change is
      void (gate F12-R5-DATUM). Concave vertex (builder definition, disclosed): a vertex of C's boundary (oriented with
      material on the left) whose turn is to the right by >= 30 deg (a reflex corner of >= 210 deg interior angle).
  R6  CHEEK: stations with |u - u_stub| <= AXLE_R + 0.10 (0.70) on courses with |z - z_axle| <= 0.70 are skipped. At the
      skipped stations: no material at |v| 1.84-2.03 outside the axle circle (u - u_stub)^2 + (z - z_axle)^2 <= 0.62^2
      (gate F12-CHEEK-AXLE). u_stub from build.json rims (stub=True): W 2.15, B -2.10; z_axle = build meta axle_z
      (ZP 3.50, the stub axle centre, cyl_v(ua, ZP, AXLE_R)).
Classification (Table B): a finding is
  ruled air  - it matches an entry of the closed list scripts/n15/a9-air.json (same unit and kind, |dz| <= 0.005, every
               bound within 0.03, area within 5 %);
  N12-frozen - it has a parity twin: the same A9 reader run on the kit-n12 STL of the unit placed in the print frame
               (W: -Xpin, -Ys, +DROP, courses from body 13.30 up = print z >= 15.10; B: -Xpin, -Ys, +DROP + e, courses
               >= zc + 0.12 where zc = Zg + 0.40 = print 10.427) gives a finding of the same kind on the same course
               (+-0.005), each bound +-0.03, area +-5 %;
  N15-new    - anything else. F12 PASS = no N15-new finding.
Item gates (A9.2): F12-R1 no THIN in u -3.85..-3.10, z 4.25-6.90 on WR/WL; F12-R2 no N item at print z 8.9-10.1;
F12-R3 no N item at print z 12.6-20.3, u -0.3..2.5; F12-R4 no W item at print z 12.0-13.6.
Controls (must FAIL): C-A9-BEFORE (--before: the reader on the run_b layout lists exactly R1 (WR/WL z 5.54-6.38), R2,
R3, R4 as N15-new and nothing else), C-F12-CHEEK0.80 (0.80 +- 0.005 at a non-axle station), C-F12-CHEEK-AXLE,
C-F12-ENG0.02, C-PARITY, C-F12-OFFLIST, C-F12-FIN0.40, C-F12-PLATE0.36, C-F12-GROOVE0.20, C-F12-LIST.
usage: f12_a9.py LAYOUT RUN --log F [--before] [--no-controls] [--no-list] [--forbid-lay L --forbid-run R]"""
import sys, re, json, argparse, hashlib, math
from pathlib import Path
import numpy as np
import trimesh
import shapely
from shapely.geometry import box, Polygon, Point, LineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union, polylabel
sys.path.insert(0, str(Path(__file__).resolve().parent))
import f12_audit as F  # noqa: E402
from common_a380 import gate, ctl, info, LOGF  # noqa: E402

B = F.B
KIT12 = B.parents[1] / "n12/gear/kitrows/kit-n12"
AIRF = Path(__file__).resolve().parent / "a9-air.json"
TZ, TB, TA = 0.005, 0.03, 0.05
R5_R, R5_T, R5_CV, R5_ANG = 0.005, 0.010, 0.20, 30.0
AX_SKIP, AX_RING, AX_BAND = 0.70, 0.62, (1.84, 2.03)
UNITS = ("WR", "WL", "BR", "BL", "N")
WIN = dict(R1=dict(units=("WR", "WL"), kinds=("thin",), u=(-3.85, -3.10), z=(4.25, 6.90)),
           R2=dict(units=("N",), kinds=("thin", "plate", "eng"), u=None, z=(8.9, 10.1)),
           R3=dict(units=("N",), kinds=("thin", "plate", "eng"), u=(-0.3, 2.5), z=(12.6, 20.3)),
           R4=dict(units=("WR", "WL"), kinds=("thin", "plate", "eng"), u=None, z=(12.0, 13.6)))


def longside(q):
    mr = q.minimum_rotated_rectangle
    if mr.geom_type != "Polygon": return 0.0
    xy = np.asarray(mr.exterior.coords)[:4]
    return float(max(np.hypot(*(xy[1] - xy[0])), np.hypot(*(xy[2] - xy[1]))))


def rec(z, q, **kw):
    return dict(z=round(float(z), 3), area=round(q.area, 4), bounds=[round(b, 3) for b in q.bounds], **kw)


def concave_pts(C):
    C = orient(C, 1.0); out = []
    for ring in [C.exterior] + list(C.interiors):
        P = np.asarray(ring.coords)[:-1]
        if len(P) < 3: continue
        P = P[np.r_[True, np.hypot(*np.diff(P, axis=0).T) > 1e-9]]
        if len(P) < 3: continue
        d1 = P - np.roll(P, 1, axis=0); d2 = np.roll(P, -1, axis=0) - P
        a = np.degrees(np.arctan2(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0], (d1 * d2).sum(1)))
        out += [tuple(P[i]) for i in np.where(a <= -R5_ANG)[0]]
    return out


def thick(g):
    """max inscribed-circle diameter: bisection on the inward offset to 2e-6 in r (quad_segs 32). Same quantity as the
    first reader's polylabel(tolerance 1e-5) diameter (agreement <= 1e-5, scripts/n15/thick_equiv.py); polylabel took
    14 s on one 3 mm residue channel, and the first lay_b read did not finish WR in 17 min."""
    t = 0.0
    for p in F.polys(g):
        if p.area < 1e-12: continue
        lo, hi = 0.0, 0.5 * min(p.bounds[2] - p.bounds[0], p.bounds[3] - p.bounds[1]) + 1e-6
        while hi - lo > 2e-6:
            mid = 0.5 * (lo + hi)
            if p.buffer(-mid, quad_segs=32).is_empty: hi = mid
            else: lo = mid
        t = max(t, lo + hi)
    return t


def engrave9(S, zs):
    """R5: ENGRAVE with the residue opened at r 0.005; also the disclosure of items the opening removes"""
    eng, gone = [], []
    for k, s in enumerate(S):
        for C in F.polys(s):
            N0 = C.buffer(0.15, quad_segs=8).buffer(-0.15, quad_segs=8).difference(C)
            if N0.is_empty: continue
            N = F.opening(N0, R5_R)
            for q in F.polys(N):
                if q.area < 0.01: continue
                L = longside(q)
                if L >= 0.20: eng.append(rec(zs[k], q, long=round(L, 3)))
            cv = None; pts = []
            for q0 in F.polys(N0):
                if q0.area < 0.01 or longside(q0) < 0.20: continue
                if any(q.area >= 0.01 and longside(q) >= 0.20 for q in F.polys(N.intersection(q0))): continue
                if cv is None:
                    pts = concave_pts(C)
                    cv = unary_union([Point(p).buffer(R5_CV, quad_segs=16) for p in pts]) if pts else Polygon()
                rest = q0.difference(cv) if not cv.is_empty else q0
                gone.append(rec(zs[k], q0, long=round(longside(q0), 3), t_max=round(thick(q0), 4), t_out=round(thick(rest), 4),
                                concave_near=[(round(p[0], 3), round(p[1], 3)) for p in pts if Point(p).distance(q0) <= R5_CV][:4]))
    return eng, gone


def audit9(S, zs):
    thin, plate, _ = F.audit(S, zs)
    eng, gone = engrave9(S, zs)
    return dict(thin=thin, plate=plate, eng=eng), gone


def cheek9(S, zs, stubs, z_ax):
    worst = (0.0, None); ax = []; nskip = 0
    for k, z in enumerate(zs):
        if not (F.BEAM_Z[0] + 0.06 <= z <= F.BEAM_Z[1] - 0.06): continue
        for u in np.arange(-F.SLOT_U + 0.10, F.SLOT_U - 0.10 + 1e-9, 0.05):
            us = [s for s in stubs if abs(u - s) <= AX_SKIP + 1e-9]
            skip = bool(us) and abs(z - z_ax) <= AX_SKIP + 1e-9
            for sg in (1, -1):
                if skip:
                    nskip += 1
                    if any((u - s) ** 2 + (z - z_ax) ** 2 <= AX_RING ** 2 for s in us): continue
                    g = S[k].intersection(LineString([(u, sg * AX_BAND[0]), (u, sg * AX_BAND[1])]))
                    if g.length > 1e-6: ax.append((round(g.length, 3), round(float(u), 2), sg, round(float(z), 3)))
                    continue
                ln = LineString([(u, sg * (F.CHEEK[0] - 0.02)), (u, sg * 2.6)])
                g = S[k].intersection(ln)
                for seg in [q for q in getattr(g, "geoms", [g]) if q.geom_type == "LineString" and q.length > 1e-6]:
                    vv = sorted(abs(c[1]) for c in seg.coords)
                    if vv[0] <= F.CHEEK[0] + 0.02:
                        t = vv[-1] - max(vv[0], F.CHEEK[0])
                        if t > worst[0]: worst = (t, (round(float(u), 2), sg, round(float(z), 3), round(vv[0], 3), round(vv[-1], 3)))
    return worst, ax, nskip


def same(a, b):
    return (abs(a["z"] - b["z"]) <= TZ + 1e-9 and all(abs(x - y) <= TB + 1e-9 for x, y in zip(a["bounds"], b["bounds"]))
            and abs(a["area"] - b["area"]) <= TA * a["area"] + 1e-9)


class Ctx:
    def __init__(s, lay, run):
        s.lay, s.run = lay, run
        s.bj = json.loads((run / "build.json").read_text())
        s.air = json.loads(AIRF.read_text())
        s.n12 = {}

    def meta(s, unit): return s.bj["units"][unit]

    def par_floor(s, unit):
        m, a = s.meta(unit), s.bj["args"]
        if unit[0] == "W": return m["upper"]["z_keep"] + a["drop"]
        zg = m["upper"]["gland"] - a["gland_b"]          # Zg (upright G) = meta gland - dgl
        return zg + 0.40 + a["drop"] + m["e"] + 0.12

    def n12_find(s, unit):
        if unit in s.n12: return s.n12[unit]
        if unit == "N": s.n12[unit] = None; return None
        m_, a = s.meta(unit), s.bj["args"]
        m = trimesh.load(KIT12 / ("%s-leg-upper__fixed__white.stl" % unit), force="mesh")
        m.apply_translation([-m_["Xpin"], -m_["Ys"], a["drop"] + (m_["e"] if unit[0] == "B" else 0.0)])
        z0 = max(0.14, math.floor((m.bounds[0][2] - 0.14) / F.DZ) * F.DZ + 0.14 - F.DZ)
        zs = np.round(np.arange(z0, m.bounds[1][2], F.DZ), 3)
        S = F.sections([m], zs)
        fd, _ = audit9(S, zs)
        s.n12[unit] = dict(find=fd, floor=s.par_floor(unit), n=len(zs))
        info("PARITY-SRC %s: kit-n12 %s-leg-upper__fixed__white.stl in print frame (-Xpin %.3f, -Ys %.3f, +%.2f); %d courses; "
             "N12 thin %d plate %d eng %d; parity courses z >= %.3f" % (unit, unit, m_["Xpin"], m_["Ys"], a["drop"] + (m_["e"] if unit[0] == "B" else 0.0),
                                                                     len(zs), len(fd["thin"]), len(fd["plate"]), len(fd["eng"]), s.n12[unit]["floor"]))
        return s.n12[unit]

    def classify(s, unit, fd):
        out = dict(air=[], parity=[], new=[])
        airs = [x for x in s.air["items"] if x["unit"] == unit]
        tw = None
        for kind in ("thin", "plate", "eng"):
            for x in fd[kind]:
                if any(a["kind"] == kind and same(x, a) for a in airs): out["air"].append((kind, x)); continue
                if unit != "N":
                    if tw is None: tw = s.n12_find(unit)
                    if x["z"] >= tw["floor"] - 1e-6 and any(same(x, y) for y in tw["find"][kind]): out["parity"].append((kind, x)); continue
                out["new"].append((kind, x))
        return out


def xing(poly, v):
    g = LineString([(poly.bounds[0] - 1, v), (poly.bounds[2] + 1, v)]).intersection(poly)
    return [c for q in getattr(g, "geoms", [g]) if q.geom_type == "LineString" for c in q.coords]


def win_of(unit, kind, x):
    for r, w in WIN.items():
        if unit not in w["units"] or kind not in w["kinds"]: continue
        if not (w["z"][0] - 1e-6 <= x["z"] <= w["z"][1] + 1e-6): continue
        if w["u"] is not None and (x["bounds"][2] < w["u"][0] or x["bounds"][0] > w["u"][1]): continue
        return r
    return None


def item_gates(allf, emit=True):
    res = {}
    for r, w in WIN.items():
        hit = [(u, k, x) for u, fd in allf.items() for k in w["kinds"] for x in fd[k] if u in w["units"] and win_of(u, k, x) == r]
        res[r] = hit
        if emit:
            gate("F12-%s" % r, not hit, "%s %s items in %s z %.2f-%.2f%s: %d %s" % ("/".join(w["units"]), "/".join(w["kinds"]), r, w["z"][0], w["z"][1],
                                                                                ", u %.2f..%.2f" % w["u"] if w["u"] else "", len(hit),
                                                                                [(u, k, x["z"], x["bounds"]) for u, k, x in hit[:4]]))
    return res


A10_Z = (11.6, 13.6)


def a10_items(allf):
    """A10.1(4): every W finding (thin / plate / engrave, any classification) in print z 11.6-13.6."""
    return [(u, k, x["z"], x["bounds"]) for u in ("WR", "WL") if u in allf for k in ("thin", "plate", "eng") for x in allf[u][k]
            if A10_Z[0] - 1e-6 <= x["z"] <= A10_Z[1] + 1e-6]


def load(lay, unit):
    ms, T = F.load_unit(lay, unit)
    zmax = max(m.bounds[1][2] for m in ms)
    zs = np.round(np.arange(0.14, zmax, F.DZ), 3)
    return ms, zs, F.sections(ms, zs)


def read_all(cx, lay):
    allf, cls, gone_all, keep = {}, {}, [], {}
    cheeks, axles = [], []
    for unit in UNITS:
        ms, zs, S = load(lay, unit)
        fd, gone = audit9(S, zs)
        allf[unit] = fd; gone_all += [(unit, g) for g in gone]
        cls[unit] = cx.classify(unit, fd)
        info("%s: %d courses; thin %d, plate %d, engrave %d (R5 opened); ruled air %d, parity-matched %d, N15-new %d %s" % (
            unit, len(zs), len(fd["thin"]), len(fd["plate"]), len(fd["eng"]), len(cls[unit]["air"]), len(cls[unit]["parity"]), len(cls[unit]["new"]),
            [(k, x["z"], x["bounds"]) for k, x in cls[unit]["new"][:3]]))
        if unit != "N":
            m = cx.meta(unit)
            stubs = sorted({r["u"] for r in m["rims"] if r["stub"]}); zax = m.get("axle_z", 3.50)
            w, ax, nsk = cheek9(S, zs, stubs, zax)
            cheeks.append((unit, w, stubs, zax, nsk)); axles.append((unit, ax))
        keep[unit] = (ms, zs, S)
    return allf, cls, gone_all, keep, cheeks, axles


def new_list(cls):
    return [(u, k, x, win_of(u, k, x)) for u in UNITS for k, x in cls[u]["new"]]


def forbid9(lay_rel, run_rel):
    out = []
    for what, f, rx in F.FORBID:
        f = f.replace("gear/run5/lay_a3/", lay_rel + "/").replace("gear/run5/run_a3/", run_rel + "/")
        out.append((what, f, rx))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("layout"); ap.add_argument("run"); ap.add_argument("--log")
    ap.add_argument("--before", action="store_true", help="C-A9-BEFORE: read the run_b layout; must list exactly R1-R4")
    ap.add_argument("--no-controls", action="store_true"); ap.add_argument("--no-list", action="store_true")
    ap.add_argument("--forbid-lay", default=None); ap.add_argument("--forbid-run", default=None)
    a = ap.parse_args(); lay = Path(a.layout).resolve(); run = Path(a.run).resolve()
    if a.log: LOGF[0] = a.log; open(a.log, "w").close()
    me = Path(__file__).resolve()
    info("f12_a9.py sha256 %s; f12_audit.py %s; a9-air.json %s (%d items); layout %s; run %s" % (
        hashlib.sha256(me.read_bytes()).hexdigest()[:16], hashlib.sha256((me.parent / "f12_audit.py").read_bytes()).hexdigest()[:16],
        hashlib.sha256(AIRF.read_bytes()).hexdigest()[:16], len(json.loads(AIRF.read_text())["items"]), lay, run))
    cx = Ctx(lay, run)
    allf, cls, gone_all, keep, cheeks, axles = read_all(cx, lay)
    NEW = new_list(cls)
    if a.before:
        info("C-A9-BEFORE N15-new list (%d): %s" % (len(NEW), [(u, k, x["z"], x["bounds"], r) for u, k, x, r in NEW]))
        by = {}
        for u, k, x, r in NEW: by.setdefault(r, []).append((u, x["z"]))
        r1 = by.get("R1", [])
        r1u = {u for u, z in r1}; r1z = [z for u, z in r1]
        ok = (not by.get(None) and {"WR", "WL"} <= r1u and r1z and min(r1z) >= 5.54 - 1e-6 and max(r1z) <= 6.38 + 1e-6
              and all(by.get(r) for r in ("R2", "R3", "R4")))
        cw = max(c[1][0] for c in cheeks); axn = sum(len(x) for _, x in axles)
        ctl("C-A9-BEFORE", not ok,
            "A9 reader on %s (run_b STLs): F12 %s; N15-new by item: R1 %d (units %s, z %.2f-%.2f), R2 %d, R3 %d, R4 %d, unattributed %d %s; "
            "CHEEK max %.3f, CHEEK-AXLE items %d; R5 removed %d" % (
                lay.name, "FAIL" if NEW else "PASS", len(r1), sorted(r1u), min(r1z) if r1z else 0, max(r1z) if r1z else 0,
                len(by.get("R2", [])), len(by.get("R3", [])), len(by.get("R4", [])), len(by.get(None, [])), by.get(None, [])[:4], cw, axn, len(gone_all)))
        for u, g in gone_all: info("  R5 removed (run_b) %s %s" % (u, g))
        sys.exit(0)
    # ------------------------------------------------------------------ gates
    tot = {k: sum(len(allf[u][k]) for u in UNITS) for k in ("thin", "plate", "eng")}
    na = sum(len(cls[u]["air"]) for u in UNITS); npar = sum(len(cls[u]["parity"]) for u in UNITS)
    info("F12 raw findings (A9 reader): thin %d, plate %d, engrave %d; ruled air %d (a9-air.json), parity-matched %d (N12-frozen), N15-new %d" % (
        tot["thin"], tot["plate"], tot["eng"], na, npar, len(NEW)))
    for u in UNITS:
        for k, x in cls[u]["parity"]: info("  N12-frozen %s %s %s" % (u, k, x))
    for kind, nm in (("thin", "F12-THIN"), ("plate", "F12-PLATE"), ("eng", "F12-ENGRAVE")):
        L = [(u, x["z"], x["bounds"], x["area"]) for u, k, x, r in NEW if k == kind]
        gate(nm, not L, "%s findings outside the ruled-air list and the N12 parity-matched set (A9 Table B): %d %s" % (kind, len(L), L[:4]))
    item_gates(allf)
    a10 = a10_items(allf)
    gate("F12-A10", not a10, "A10.1(4) W items (thin/plate/engrave, any classification) in print z %.2f-%.2f: %d %s" % (A10_Z[0], A10_Z[1], len(a10), a10[:4]))
    bad = [(u, g) for u, g in gone_all if g["t_out"] > R5_T + 1e-9]
    gate("F12-R5-DATUM", not bad, "ENGRAVE items removed by the r 0.005 opening: %d; each <= 0.010 thick outside 0.20 of a concave vertex (reflex turn >= 30 deg): "
         "%s; violations %d %s" % (len(gone_all), [(u, g["z"], g["bounds"], g["t_max"], g["t_out"]) for u, g in gone_all][:6], len(bad), bad[:3]))
    for u, g in gone_all: info("  R5 removed %s %s" % (u, g))
    cw = max(c[1][0] for c in cheeks)
    gate("F12-CHEEK", cw <= 0.785, "max cheek run from the slot face, axle stations skipped (R6): %s" % ", ".join(
        "%s %.3f at %s (stub u %s, z_axle %.2f, %d skipped station-sides)" % (u, w[0], w[1], st, za, nk) for u, w, st, za, nk in cheeks))
    axn = [(u, x) for u, xs in axles for x in xs]
    gate("F12-CHEEK-AXLE", not axn, "skipped stations: material at |v| 1.84-2.03 outside the axle circle r 0.62: %d %s" % (len(axn), axn[:4]))
    if not a.no_list:
        tools = set()
        for l in (B / "kit/budget-n15.log").read_text().splitlines():
            m = re.search(r"^GATE F13-G1 PASS: .*tools (\[[0-9, ]+\])", l)
            if m: tools = set(json.loads(m.group(1)))
        kl = [l for l in (B / "kit/budget-n15.log").read_text().splitlines() if l.startswith("GATE F13-KIT PASS") and "slots [1, 2, 3, 4]" in l]
        gate("F12-SLOTS", tools == {0, 1, 2} and bool(kl), "G1 tools %s (white/charcoal/alloy, stock rides on charcoal), kit %s" % (sorted(tools), kl[0][14:120] if kl else "no F13-KIT PASS line"))
        F.FORBID[:] = forbid9(a.forbid_lay or str(lay.relative_to(B)), a.forbid_run or str(run.relative_to(B)))
        badl = F.forbid_list()
        gate("F12-LIST", not badl, "%d forbid-list items each tied to a PASS gate line (%s, %s); missing %s" % (len(F.FORBID), a.forbid_lay or lay.relative_to(B), a.forbid_run or run.relative_to(B), badl))
    gate("F12", not NEW and cw <= 0.785 and not axn and not bad, "A9: no finding outside the parity-matched set and the closed air list; CHEEK, CHEEK-AXLE, R5 datum%s" % ("" if a.no_list else ", SLOTS, LIST (own lines)"))
    if a.no_controls: sys.exit(0)

    # ------------------------------------------------------------------ controls
    def f12_pass(unit, S, zs):
        fd, _ = audit9(S, zs); c = cx.classify(unit, fd)
        return not c["new"], c["new"]

    ms, zs, S = keep["WR"]
    m = cx.meta("WR"); stubs = sorted({r["u"] for r in m["rims"] if r["stub"]}); zax = m.get("axle_z", 3.50)
    # existing three (judged with the A9 classification)
    leg = max(F.polys(S[int(len(zs) * 0.8)]), key=lambda g: g.area)
    cx_, cy = leg.centroid.x, leg.centroid.y; x1 = leg.bounds[2]
    kk = [k for k, z in enumerate(zs) if zs[int(len(zs) * 0.8)] - 0.6 <= z <= zs[int(len(zs) * 0.8)] + 0.6]
    S1 = list(S)
    for k in kk: S1[k] = S[k].union(box(x1 - 0.05, cy - 0.20, x1 + 1.00, cy + 0.20))
    p, nw = f12_pass("WR", S1, zs)
    ctl("C-F12-FIN0.40", p, "a 0.40 x 1.00 x %.2f fin off the WR leg at u %.2f, z %.2f: N15-new %d %s" % (len(kk) * F.DZ, x1, zs[int(len(zs) * 0.8)], len(nw), [(k, x["z"], x["bounds"]) for k, x in nw[:2]]))
    k0 = int(len(zs) * 0.8); S2 = list(S)
    for k in (k0, k0 + 1, k0 + 2): S2[k] = S[k].union(box(x1 - 0.05, cy - 0.60, x1 + 1.20, cy + 0.60))
    p, nw = f12_pass("WR", S2, zs)
    ctl("C-F12-PLATE0.36", p, "a 1.2 x 1.2 x 0.36 plate cantilevered off the WR leg at z %.2f: N15-new %d %s" % (zs[k0], len(nw), [(k, x["z"], x["bounds"]) for k, x in nw[:2]]))
    S3 = list(S)
    for k in kk: S3[k] = S[k].difference(box(cx_ - 0.10, cy - 0.10, x1 + 0.01, cy + 0.10))
    p, nw = f12_pass("WR", S3, zs)
    ctl("C-F12-GROOVE0.20", p, "a 0.20 wide slot cut into the WR leg to its face: N15-new %d %s" % (len(nw), [(k, x["z"], x["bounds"]) for k, x in nw[:2]]))
    # C-F12-CHEEK0.80 (re-planted, R6 reader)
    S4 = list(S)
    for k, z in enumerate(zs):
        if F.BEAM_Z[0] <= z <= F.BEAM_Z[1]: S4[k] = S[k].union(box(-F.SLOT_U + 0.2, F.CHEEK[1] - 0.10, F.SLOT_U - 0.2, F.CHEEK[1] + 0.02))
    w4, ax4, _ = cheek9(S4, zs, stubs, zax)
    st = w4[1]; nonaxle = st is not None and not (any(abs(st[0] - s) <= AX_SKIP for s in stubs) and abs(st[2] - zax) <= AX_SKIP)
    req = w4[0] > 0.785 and abs(w4[0] - 0.80) <= 0.005 and nonaxle
    ctl("C-F12-CHEEK0.80", not req, "WR +v cheek outer face +0.02 (to |v| 1.84) over the slot: max cheek %.3f at %s (non-axle station %s; required 0.80 +- 0.005 at a non-axle station)" % (w4[0], st, nonaxle))
    # C-F12-CHEEK-AXLE: ring r 0.62-0.90 round the W stub, |v| 1.84-2.03
    S5 = list(S); us = stubs[0]
    for k, z in enumerate(zs):
        dz = z - zax
        if abs(dz) > 0.90: continue
        ro = math.sqrt(0.90 ** 2 - dz ** 2); ri = math.sqrt(max(0.0, 0.62 ** 2 - dz ** 2))
        for sg in (1, -1):
            v0, v1 = sorted((sg * AX_BAND[0], sg * AX_BAND[1]))
            ring = box(us - ro, v0, us + ro, v1)
            if ri > 0: ring = ring.difference(box(us - ri, v0 - 0.01, us + ri, v1 + 0.01))
            S5[k] = S5[k].union(ring)
    w5, ax5, _ = cheek9(S5, zs, stubs, zax)
    ctl("C-F12-CHEEK-AXLE", not ax5, "ring r 0.62-0.90 round the WR stub (u %.2f, z %.2f) at |v| 1.84-2.03: CHEEK-AXLE items %d %s" % (us, zax, len(ax5), ax5[:3]))
    # C-F12-ENG0.02: a 0.02 wide, 0.60 long slit cut into the WR leg face at print z 9
    S6 = list(S); hit = []
    for k, z in enumerate(zs):
        if abs(z - 9.0) > 0.10: continue
        legs = [g for g in F.polys(S[k]) if g.distance(Point(m["us"], 0.0)) < 1e-6]
        lg = legs[0] if legs else max(F.polys(S[k]), key=lambda g: g.area)
        xf = max(c[0] for c in xing(lg, 0.0))
        slit = box(xf - 0.60, -0.01, xf + 0.05, 0.01)
        S6[k] = S[k].difference(slit); hit.append((z, round(xf, 3), round(S[k].area - S6[k].area, 4)))
    p, nw = f12_pass("WR", S6, zs)
    ctl("C-F12-ENG0.02", p, "0.02 x 0.60 slit into the WR leg face (u, z, removed area) %s: N15-new %d %s" % (hit, len(nw), [(k, x["z"], x["bounds"], x["area"]) for k, x in nw[:3]]))
    # C-PARITY: a 0.30 x 0.60 x 0.36 fin on the W upper at print z 16.5 (G1 STL only)
    S7 = list(S); kk7 = [k for k, z in enumerate(zs) if 16.5 - 0.18 < z < 16.5 + 0.18]; fin = None
    for k in kk7:
        up = max(F.polys(S[k]), key=lambda g: g.area); cyy = up.centroid.y
        xr = max(c[0] for c in xing(up, cyy))
        fin = (round(xr, 3), round(cyy, 3)); S7[k] = S[k].union(box(xr - 0.05, cyy - 0.15, xr + 0.60, cyy + 0.15))
    p, nw = f12_pass("WR", S7, zs)
    ctl("C-PARITY", p, "0.30 x 0.60 x %.2f fin on the WR upper at u %s, courses %s (G1 only): N15-new (unmatched) %d %s" % (
        len(kk7) * F.DZ, fin, [zs[k] for k in kk7], len(nw), [(k, x["z"], x["bounds"]) for k, x in nw[:3]]))
    # C-F12-OFFLIST: a 0.20 x 0.60 groove 0.50 from a ruled-air item (WR z 3.50 cheek-to-tyre air, aft end u -3.213)
    ai = [x for x in cx.air["items"] if x["unit"] == "WR" and abs(x["z"] - 3.50) < 1e-6 and x["bounds"][1] > 0 and x["bounds"][0] < -5][0]
    ua = ai["bounds"][2] + 0.50
    S8 = list(S); cut = []
    for k, z in enumerate(zs):
        if abs(z - 3.50) > 0.13: continue
        S8[k] = S[k].difference(box(ua, F.CHEEK[1] - 0.60, ua + 0.20, F.CHEEK[1] + 0.01)); cut.append((z, round(S[k].area - S8[k].area, 4)))
    p, nw = f12_pass("WR", S8, zs)
    ctl("C-F12-OFFLIST", p, "0.20 x 0.60 groove at u %.3f..%.3f, |v| 1.22-1.82, 0.50 from air item %s (z, removed) %s: N15-new %d %s" % (
        ua, ua + 0.20, ai["bounds"], cut, len(nw), [(k, x["z"], x["bounds"]) for k, x in nw[:3]]))
    # C-F12-A10: the C-F12-PLATE0.36 plant moved into the A10 window (3 courses from print z 12.36), read by the F12-A10 rule
    kA = [k for k, z in enumerate(zs) if z >= 12.36 - 1e-6][:3]
    legA = max(F.polys(S[kA[0]]), key=lambda g: g.area); xa, ya = legA.bounds[2], legA.centroid.y
    SA = list(S)
    for k in kA: SA[k] = S[k].union(box(xa - 0.05, ya - 0.60, xa + 1.20, ya + 0.60))
    fdA, _ = audit9(SA, zs); hA = a10_items({"WR": fdA})
    ctl("C-F12-A10", not hA, "a 1.2 x 1.2 x 0.36 plate cantilevered off the WR web/strut at u %.2f, z %s: F12-A10 items %d %s" % (
        xa, [float(zs[k]) for k in kA], len(hA), hA[:3]))
    if not a.no_list:
        badl = F.forbid_list(flip=10)
        ctl("C-F12-LIST", not badl, "BYTE-ID line removed: missing %s" % badl)
