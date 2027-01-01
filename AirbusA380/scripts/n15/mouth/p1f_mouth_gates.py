"""F8 gates on a sliced P1F stream: G-MOUTH and G-SPAR-CLEAR, with the 8 ruled controls (+ reader positive control).

usage: p1f_mouth_gates.py CAND.gcode.3mf OUTDIR [--controls]

Readers
- sag: scripts/n15/mouth/sag_capsules (challenger C++ reader, verbatim source) in C34 bridge + first-bed-only mode
  (`.46 .006 0 -1 0 0 0 1 1`); N12 calibration: 4 FAIL + 3 EXEMPT in the crops (the 7.682 / 0.127 bridge among them),
  13 flags / 3 courses on the whole plate.
- fits: the challenger's measure_n12 tag-capsule and E-width readers (registration verbatim, host stream swapped) and the
  defender's spar_deposited bead-prism reader (verbatim transforms, host stream swapped).
- pad roads = roads with both ends inside the CAD pad section of their course (mouth_lib.pad_pred); the outer-channel support
  tower is removed first only when its straight +-Y path is verified (support_removal); the residue = every other road.
"""
import sys, os, json, math, importlib.util, argparse, time
from pathlib import Path
from collections import defaultdict
import numpy as np, shapely
from shapely.geometry import box, LineString
from shapely.affinity import translate
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mouth_lib as M

ap = argparse.ArgumentParser(); ap.add_argument("cand"); ap.add_argument("out"); ap.add_argument("--controls", action="store_true")
A = ap.parse_args(); A.cand = str(Path(A.cand).resolve()); OUT = Path(A.out).resolve(); OUT.mkdir(parents=True, exist_ok=True)
LOG = open(OUT / "mouth-gates.log", "w"); RES = {}
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

CAND = M.read_plate(A.cand); N12 = M.read_plate(M.KIT_N12); P3 = M.read_plate(M.KIT_N12, 3)
log("INFO cand %s sha %s; N12 kit sha %s; spars from N12 kit plate 3 (P2 unchanged in N15)" % (A.cand, M.sha(A.cand)[:12], M.sha(M.KIT_N12)[:12]))
CROPS = {"R": box(119.2, 16.3, 127.8, 18.7), "L": box(119.2, -18.7, 127.8, -16.3)}

# ---------------------------------------------------------------- G-MOUTH
FREE_MAX, BOW_MAX, FOOT_MIN, BITE_MIN = 12.60, 0.15, 0.40, 0.030
ROOF_TH, ROOF_FRAC, HOLE_NOISE = 0.450, 0.95, 0.010
_n12rows = None
def n12_rows():
    global _n12rows
    if _n12rows is None: _n12rows = M.run_sag(N12)
    return _n12rows

def witness():
    """fixed N12 witness footprint: tag-width capsules of the N12 roads the sag reader FAILS inside each crop at the first
    roof course (the 4 Overhang-wall witnesses, 2 per side; R8 'L/R witnesses return'), clipped to the crop. The 3 N12
    EXEMPT bridges are not witnesses (they qualified in N12)."""
    L = N12.splitlines(); want = defaultdict(list)
    for d in n12_rows():
        if d["crop"] and d["status"] == "FAIL":
            a, b = [int(v) for v in d["lines"].split(",")]; want[d["crop"]] += list(range(a, b + 1))
    need = set(i for v in want.values() for i in v); x = y = 0.; w = .42; seg = {}
    for i, s in enumerate(L, 1):
        if s.startswith("; LINE_WIDTH:"): w = float(s[13:])
        elif s.startswith(("G1 ", "G0 ")):
            q = dict(M.NUM.findall(s.split(";")[0])); nx, ny = float(q.get("X", x)), float(q.get("Y", y))
            if i in need: seg[i] = (M.to_body([[x, y], [nx, ny]]), w)
            x, y = nx, ny
    return {sd: unary_union([LineString(seg[i][0]).buffer(seg[i][1] / 2, resolution=8) for i in want[sd]]).intersection(CROPS[sd]) for sd in "RL"}

def roof(text, W, z0=12.44, nmax=6):
    """per 0.02 cell of the witness: contiguous deposited (non-support, non-pad) courses from the first roof course up;
    thickness = n * 0.12 above the roof underside; continuity = no through-hole (cell with no course) component > HOLE_NOISE"""
    out = {}
    for sd, wit in W.items():
        b = wit.bounds; win = (b[0] - .6, b[2] + .6, b[1] - .6, b[3] + .6)
        R = M.roads(text, z0, z0 + (nmax - 1) * .12 + 1e-6, win)
        xs = np.arange(b[0], b[2], .02) + .01; ys = np.arange(b[1], b[3], .02) + .01
        X, Y = np.meshgrid(xs, ys); P = shapely.points(X.ravel(), Y.ravel()); inw = shapely.contains(wit, P); P = P[inw]; xy = np.c_[X.ravel()[inw], Y.ravel()[inw]]
        n = np.zeros(len(P), int); alive = np.ones(len(P), bool); anyc = np.zeros(len(P), bool)
        for k in range(nmax):
            z = round(z0 + .12 * k, 5); Lr = [r for r in R.get(z, []) if not r[0].startswith("Support")]
            if Lr:
                segs = np.array([M.to_body([a, c]) for _, a, c, *_ in Lr]); g = shapely.union_all(shapely.buffer(shapely.linestrings(segs), np.array([r[3] / 2 for r in Lr])))
                cov = shapely.contains(g, P)
            else: cov = np.zeros(len(P), bool)
            if k == 0: anyc |= cov
            alive &= cov; n += alive
        th = n * .12; frac = float((th >= ROOF_TH - 1e-9).mean())
        # through-holes in the first (roof) course over the witness: connected cell components
        hole = ~anyc; comp = 0.
        if hole.any():
            from scipy.ndimage import label
            G = np.zeros(X.shape, bool); G.ravel()[np.flatnonzero(inw)[hole]] = True
            lab, k = label(G); comp = max((lab == i).sum() for i in range(1, k + 1)) * 4e-4
        out[sd] = dict(witness_mm2=round(wit.area, 4), cells=int(len(P)), frac_ge=round(frac, 4), min_th=round(float(th.min()), 3),
                       largest_hole_mm2=round(float(comp), 4), ok=bool(frac >= ROOF_FRAC and comp <= HOLE_NOISE))
    return out

def same_flag(d, rows):
    return any(e["status"] == "FAIL" and abs(e["z"] - d["z"]) < 1e-6 and e["kind"] == d["kind"] and math.dist(e["xy"], d["xy"]) <= .10 for e in rows)

def g_mouth(text, W, tag, quiet=False):
    rows = M.run_sag(text); base = n12_rows()
    crop_fail = {sd: [d for d in rows if d["crop"] == sd and d["status"] == "FAIL"] for sd in "RL"}
    bad_ex = []
    for d in rows:
        if d["crop"] and d["status"] == "EXEMPT":
            ok = d["kind"] == "Bridge" and d["free"] <= FREE_MAX and d["chord_bow"] <= BOW_MAX and min(d["bite"]) >= BITE_MIN and min(d["bite_run"]) >= FOOT_MIN
            if not ok: bad_ex.append(d)
    new = [d for d in rows if d["status"] == "FAIL" and not d["crop"] and not same_flag(d, base)]
    rf = roof(text, W)
    ok = all(len(v) == 0 for v in crop_fail.values()) and not bad_ex and not new and all(v["ok"] for v in rf.values())
    msg = ("G-MOUTH[%s]: crop non-exempt runs R %d L %d (need 0); crop exempt bridges %d, non-conforming %d (free<=%.2f bow<=%.2f foot>=%.2f bite>=%.3f); "
           "new flags elsewhere vs N12 %d (cand total FAIL %d, N12 %d); roof >=%.3f thick over witness R %.4f L %.4f (>= %.2f), largest through-hole R %.4f L %.4f mm2 (<= %.3f)"
           % (tag, len(crop_fail["R"]), len(crop_fail["L"]), sum(1 for d in rows if d["crop"] and d["status"] == "EXEMPT"), len(bad_ex), FREE_MAX, BOW_MAX, FOOT_MIN, BITE_MIN,
              len(new), sum(1 for d in rows if d["status"] == "FAIL"), sum(1 for d in base if d["status"] == "FAIL"), ROOF_TH,
              rf["R"]["frac_ge"], rf["L"]["frac_ge"], ROOF_FRAC, rf["R"]["largest_hole_mm2"], rf["L"]["largest_hole_mm2"], HOLE_NOISE))
    return ok, msg, dict(rows=[{k: v for k, v in d.items()} for d in rows if d["crop"] or (d["status"] == "FAIL")], roof=rf, new=new, bad_exempt=bad_ex)

# ---------------------------------------------------------------- G-SPAR-CLEAR
spec = importlib.util.spec_from_file_location("measure_n12", M.RR / "n15/reviews/challenger-work/measure_n12.py")
_cwd = os.getcwd(); os.chdir(M.REPO); MN = importlib.util.module_from_spec(spec); spec.loader.exec_module(MN)
class FakeZ:
    def __init__(self, host): self.host = host
    def read(self, name):
        if name == "Metadata/plate_1.gcode": return self.host.encode()
        if name == "Metadata/plate_3.gcode": return P3.encode()
        raise KeyError(name)
SPARSE = None

def host_slabs(text, wid):
    host = None
    MN.G = FakeZ(text); host = MN.parse(1, (80., 162., 80., 162.), (9., 12.6))
    return {z: (MN.unions(L, lambda q: not q[1].startswith("Support"), MN.fore_xy, wid), MN.unions(L, lambda q: q[1].startswith("Support"), MN.fore_xy, wid)) for z, L in host.items()}

_rods = None
def spar_slabs(wid):
    global _rods, SPARSE
    if SPARSE is None:
        os.chdir(M.REPO); MN.maps(); SPARSE = MN.sparse
    if _rods is None:
        MN.G = FakeZ(""); _rods = MN.parse(3, (84., 211., 181., 192.), (.2, 3.20))
    res = {}
    for name, obj in (("Forward-spar", 500), ("Aft-spar", 501)):
        m, c, v = SPARSE[name]; off = c[2] - m[2]; bb = []
        for z, rs in sorted(_rods.items()):
            part = MN.unions(rs, lambda q: q[0] == obj and not q[1].startswith("Support"), lambda a: MN.align_spar(name, a), wid)
            if part.is_empty: continue
            h = .20 if abs(z - .20) < 1e-6 else .12
            bb.append((z - h + off, z + off, part))
        res[name] = bb
    return res

def zr(z): return z - .12 - M.TB[2], z - M.TB[2]

def spar_clear(text, tag, extra=None):
    """extra: list of (zlo, zhi, polygon) residue planted in body frame (controls / stub allowance)"""
    out = {}
    for wid, label in ((6, "tag"), (7, "E")):
        hs = host_slabs(text, wid); sp = spar_slabs(wid)
        hz = [(zr(z)[0], zr(z)[1], b, s) for z, (b, s) in hs.items()]
        if extra: hz += [(a, b, p, shapely.Polygon()) for a, b, p in extra]
        for name, bb in sp.items():
            bins = ([("R mouth", (16.3, 18.7)), ("L mouth", (-18.7, -16.3))] if name == "Forward-spar" else [("R mouth", (15.8, 19.5)), ("L mouth", (-19.5, -15.8))])
            for loc, (y0, y1) in bins:
                clip = box(110, y0, 151, y1); rows = []
                for lb, ub, ps in bb:
                    p = ps.intersection(clip)
                    if p.is_empty: continue
                    for Lb, Ub, b, s in hz:
                        if min(ub, Ub) <= max(lb, Lb) + 1e-7: continue
                        rows.append((p.distance(b), p.intersection(b).area, p.intersection(s).area))
                out[(name, label, loc)] = dict(min_gap=min(r[0] for r in rows), model_overlap=max(r[1] for r in rows), support_overlap=max(r[2] for r in rows))
            clip = box(110, -21.825, 151, 21.825)
            for dy in (-51., 51.):
                mov = []
                for lb, ub, p in bb:
                    a = shapely.union_all([shapely.union_all([q, translate(q, yoff=dy)]).convex_hull for q in shapely.get_parts(p)]).intersection(clip)
                    for Lb, Ub, b, s in hz:
                        if min(ub, Ub) <= max(lb, Lb) + 1e-7: continue
                        mov.append((a.distance(b), a.intersection(b).area, a.intersection(s).area, Lb, Ub))
                sup = [r for r in mov if r[2] > 0]
                out[(name, label, "insert%+d" % dy)] = dict(min_gap=min(r[0] for r in mov), model_overlap=max(r[1] for r in mov), support_overlap=max(r[2] for r in mov),
                                                         support_slabs=sorted(set((round(r[3], 4), round(r[4], 4)) for r in sup)))
        if label == "tag":
            top = sp["Forward-spar"][-1][1]; out["roofZ"] = 12.44 - .12 - M.TB[2] - top
            if extra:
                for a, b, p in extra:
                    if p.intersects(box(110, -21.825, 151, 21.825)) and a >= top - 1e-9: out["roofZ"] = min(out["roofZ"], a - top)
    return out

def bead_prism(text, extra=None):
    """defender's spar_deposited reader (racetrack E widths, all slab pairs incl. non-overlapping within 0.5)"""
    C = math.sqrt(.5); F_OFF = np.array([29.60060490659889, 29.60062218680679]); MALE_OFF = np.array([114.57626, 63.22989, 17.45520])
    SKIP = ("Support", "Prime", "Skirt", "Brim", "Custom", "Flush", "Wipe")
    def paths(raw, kind):
        x = y = 0.; h, w, z, role = .12, .42, None, ""; layers = defaultdict(list)
        win = (94, 94, 140, 140) if kind == "host" else (85.6, 182.5, 143.6, 191.2)
        for line in raw.splitlines():
            if line.startswith("; Z_HEIGHT:"):
                z = float(line.split(":")[1])
                if kind == "host" and z > 12.8: break
                if kind == "male" and z > 3.: break
            elif line.startswith("; LAYER_HEIGHT:"): h = float(line.split(":")[1])
            elif line.startswith("; LINE_WIDTH:"): w = float(line.split(":")[1])
            elif line.startswith("; FEATURE:"): role = line.split(":", 1)[1].strip()
            elif line.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
                q = {k: float(v) for k, v in M.NUM.findall(line.split(";")[0])}
                xx, yy = q.get("X", x), q.get("Y", y); length = math.hypot(xx - x, yy - y)
                if z is not None and q.get("E", 0) > 0 and length > 1e-7:
                    meets = max(x, xx) >= win[0] and min(x, xx) <= win[2] and max(y, yy) >= win[1] and min(y, yy) <= win[3]
                    if meets and (kind == "male" or z >= 8.6) and not any(role.startswith(r) for r in SKIP):
                        bw = float(np.clip(q["E"] * (math.pi * 1.75 ** 2 / 4) / length / h + (1 - math.pi / 4) * h, .6 * w, 1.35 * w))
                        a = np.array([[x, y], [xx, yy]])
                        if kind == "host":
                            v = a - F_OFF; a = np.c_[C * (v[:, 0] + v[:, 1]), C * (-v[:, 0] + v[:, 1])]; zz = z + 8.27520751953125
                        else:
                            a = np.c_[a[:, 1] - MALE_OFF[1], MALE_OFF[0] - a[:, 0]]; zz = z + MALE_OFF[2]
                        layers[(round(zz, 6), h)].append(LineString(a).buffer(bw / 2, resolution=8))
                x, y = xx, yy
        return {k: unary_union(v) for k, v in layers.items()}
    host = paths(text, "host"); male = paths(P3, "male")
    if extra:
        for a, b, p in extra: host[(round(b, 6), b - a)] = p
    domain = box(118.5, -21.8191, 128.8, 21.8191); best = (9, None); intr = 0.; mxy = 9
    for (zh, hh), a in host.items():
        aa = a.intersection(domain)
        if aa.is_empty: continue
        for (zm, hm), b in male.items():
            bb = b.intersection(domain)
            if bb.is_empty: continue
            zsep = max(0., zh - hh - zm, zm - hm - zh)
            if zsep < .5:
                g = math.hypot(zsep, aa.distance(bb))
                if g < best[0]: best = (g, dict(host_top=zh, male_top=zm, z_gap=zsep))
            if min(zh, zm) - max(zh - hh, zm - hm) > 1e-5:
                intr = max(intr, aa.intersection(bb).area); mxy = min(mxy, aa.distance(bb))
    return dict(prism=best[0], governing=best[1], xy_overlapping=mxy, intrusion=intr)

# existing support conflict (F8 default): the outer-channel support tower leaves first, straight along +Y (R) / -Y (L),
# swept per slab (a pure Y translation keeps every slab in its slab) against every non-support road incl. the pad,
# 0 -> 6.00 and then 6.00 -> 60 (free to the outside). Verified -> it is not residue; not verified -> it stays residue.
SUP_SEED = {"R": box(119.2, 18.7, 127.8, 24.0), "L": box(119.2, -24.0, 127.8, -18.7)}
def capu(rs):
    return shapely.union_all(shapely.buffer(shapely.linestrings(np.array([M.to_body([r[1], r[2]]) for r in rs])), np.array([r[3] / 2 for r in rs]))) if rs else shapely.Polygon()
def sweep(p, dy0, dy1):
    return shapely.union_all([shapely.union_all([translate(c, yoff=dy0), translate(c, yoff=dy1)]).convex_hull for c in shapely.get_parts(p)])
def support_removal(text, obstacle=None):
    R = M.roads(text, 0.0, 12.6, (100, 146, -36, 36)); zs = sorted(R)
    S = {z: capu([r for r in R[z] if r[0].startswith("Support")]) for z in zs}
    H = {z: capu([r for r in R[z] if not r[0].startswith("Support")]) for z in zs}
    if obstacle:
        for a, b, poly in obstacle:
            for z in zs:
                if a < z + M.DZ <= b + 1e-9: H[z] = shapely.union_all([H[z], poly])
    out = {}
    for sd, s in (("R", 1), ("L", -1)):
        comp = {z: [q for q in shapely.get_parts(S[z]) if q.intersects(SUP_SEED[sd])] for z in zs}
        changed = True
        while changed:
            changed = False
            for i, z in enumerate(zs):
                for j in (i - 1, i + 1):
                    if not 0 <= j < len(zs) or not comp[zs[j]]: continue
                    U = shapely.union_all(comp[zs[j]])
                    for q in shapely.get_parts(S[z]):
                        if q.intersects(U) and not any(q.equals(c) for c in comp[z]):
                            comp[z].append(q); changed = True
        comp = {z: shapely.union_all(v) for z, v in comp.items() if v}
        c6 = c60 = 0.; bb = None
        for z, P in comp.items():
            c6 = max(c6, sweep(P, 0., s * 6.0).intersection(H[z]).area); c60 = max(c60, sweep(P, s * 6.0, s * 60.0).intersection(H[z]).area)
            b = P.bounds; bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
        zz = sorted(comp)
        out[sd] = dict(comp=comp, courses=len(zz), z=(zz[0], zz[-1]) if zz else None, bounds=bb, coll_6=c6, coll_6_60=c60, ok=bool(zz) and c6 == 0. and c60 == 0.)
    return out

def strip_support(text, sr):
    """strip the verified-removable support component (support roads whose capsule midpoint lies in it)"""
    keep = {}
    for sd, v in sr.items():
        if not v["ok"]: continue
        for z, P in v["comp"].items(): keep.setdefault(round(z, 5), []).append(P.buffer(1e-3))
    keep = {z: shapely.union_all(v) for z, v in keep.items()}
    def pred(px, py, nx, ny, z, role):
        if not role.startswith("Support"): return False
        P = keep.get(round(z, 5))
        return P is not None and P.contains(shapely.Point(*M.to_body([[(px + nx) / 2, (py + ny) / 2]])[0]))
    return M.edit_roads(text, pred, z_lo=0.0, z_hi=12.6)[0] if keep else text

# pad removal (after the support): pad roads swept along their declared direction (R +Y, L -Y) 6.00, vs the residue
def pad_removal(text):
    P = M.roads(text, 8.5, 12.2, (119, 128.2, -19, 19)); res = M.roads(M.edit_roads(text, M.pad_pred(), z_lo=8.5, z_hi=12.2)[0], 8.5, 12.2, (115, 132, -26, 26))
    worst = 0.; mind = 9.; n = 0; pp = M.pad_pred()
    for z, L in P.items():
        Lp = [r for r in L if pp(r[1][0], r[1][1], r[2][0], r[2][1], z, r[0])]
        if not Lp: continue
        g = capu(res.get(z, []))
        for sd, s in (("R", 1), ("L", -1)):
            q = [r for r in Lp if (M.to_body([r[1]])[0][1] > 0) == (s > 0)]
            if not q: continue
            sw = sweep(capu(q), 0., s * 6.0)
            worst = max(worst, sw.intersection(g).area); mind = min(mind, sw.distance(g)); n += 1
    return dict(slab_sides=n, max_collision_mm2=worst, min_clear=mind)

def g_spar(text, tag, extra=None, stub=0.050):
    resid = M.edit_roads(text, M.pad_pred(), z_lo=8.5, z_hi=12.2)[0]
    # stub allowance: a 0.050 remnant on the floor course at each rail footprint (cut flush nominally; worst allowed residue)
    stubs = []
    for sd, s in (("R", 1), ("L", -1)):
        for xa, xb in ((119.9027, 120.3527), (126.8, 127.25)):
            stubs.append((17.128, 17.128 + stub, box(xa, min(16.3 * s, 18.6 * s), xb, max(16.3 * s, 18.6 * s))))
    ex = stubs + (extra or [])
    sc = spar_clear(resid, tag, ex); bp = bead_prism(resid, ex)
    fwd = {k: v for k, v in sc.items() if k != "roofZ"}
    overlap_model = max(v["model_overlap"] for v in fwd.values()); overlap_sup = max(v["support_overlap"] for v in fwd.values())
    ins_gap = min(v["min_gap"] for k, v in fwd.items() if k[2].startswith("insert"))
    tagm = min(sc[("Forward-spar", "tag", b)]["min_gap"] for b in ("R mouth", "L mouth")); Em = min(sc[("Forward-spar", "E", b)]["min_gap"] for b in ("R mouth", "L mouth"))
    air = min(ins_gap, sc["roofZ"], bp["prism"])
    fits = dict(tag=(tagm, .327), E=(Em, .3348), prism=(bp["prism"], .2460), roofZ=(sc["roofZ"], .300))
    fit_ok = all(abs(a - b) <= .020 + 1e-9 for a, b in fits.values())
    return dict(sc=sc, bp=bp, overlap_model=overlap_model, overlap_support=overlap_sup, insertion_gap=ins_gap, air=air, fits=fits, fit_ok=fit_ok)

# ---------------------------------------------------------------- run
t0 = time.time(); W = witness()
log("INFO witness footprint (N12 FAIL roof roads in the crops): R %.3f mm2, L %.3f mm2" % (W["R"].area, W["L"].area))
ok, msg, info = g_mouth(CAND, W, "cand"); RES["G-MOUTH"] = dict(ok=ok, roof=info["roof"], new=info["new"], bad=info["bad_exempt"])
log("GATE " + msg + " -> " + ("PASS" if ok else "FAIL"))
sr = support_removal(CAND); RES["support_removal"] = {k: {kk: vv for kk, vv in v.items() if kk != "comp"} for k, v in sr.items()}
for sd in "RL":
    v = sr[sd]; log("INFO support removal %s (outer-channel tower, %d courses, plate z %s, body XY bounds %s): swept %s6.00 collision %.6f mm2, 6.00->60 collision %.6f mm2 -> %s"
        % (sd, v["courses"], v["z"], [round(t, 3) for t in v["bounds"]] if v["bounds"] else None, "+" if sd == "R" else "-", v["coll_6"], v["coll_6_60"], "removed first" if v["ok"] else "NOT removable: stays residue"))
CAND_S = strip_support(CAND, sr)
pr = pad_removal(CAND_S); RES["pad_removal"] = pr
gs = g_spar(CAND_S, "cand"); RES["G-SPAR-CLEAR"] = {k: (v if k not in ("sc",) else {"|".join(kk) if isinstance(kk, tuple) else kk: vv for kk, vv in v.items()}) for k, v in gs.items()}
sp_ok = all(v["ok"] for v in sr.values()) and pr["max_collision_mm2"] == 0.0 and gs["overlap_model"] == 0.0 and gs["overlap_support"] == 0.0 and gs["air"] >= .200 and gs["fit_ok"]
log("GATE G-SPAR-CLEAR[cand]: support tower removed first R %s L %s; pad removal swept 6.00 along +Y (R) / -Y (L) over %d slab-sides: collision %.6f mm2 (need 0), clear %.3f; residue (+0.050 rail stubs) vs forward/aft spar "
    "envelopes, seated + straight +-51 insertion: model overlap %.6f, support overlap %.6f mm2 (need 0.000000, no rounding); running air %.4f (>= 0.200); fits tag %.4f (0.327), "
    "E %.4f (0.3348), bead-prism %.4f (0.2460), roof Z %.4f (0.300) each +-0.020 -> %s"
    % (sr["R"]["ok"], sr["L"]["ok"], pr["slab_sides"], pr["max_collision_mm2"], pr["min_clear"], gs["overlap_model"], gs["overlap_support"], gs["air"], gs["fits"]["tag"][0], gs["fits"]["E"][0], gs["fits"]["prism"][0],
       gs["fits"]["roofZ"][0], "PASS" if sp_ok else "FAIL"))
if gs["overlap_support"] > 0:
    log("INFO support slabs overlapping the insertion: %s" % {"|".join(k): v.get("support_slabs") for k, v in gs["sc"].items() if k != "roofZ" and v["support_overlap"] > 0})

if A.controls:
    nOK = 0
    def ctl(name, failed, detail):
        global nOK
        log("CONTROL %s: %s -> %s" % (name, detail, "FAIL (as required) NEGATIVE CONTROL OK" if failed else "PASSED: CONTROL BROKEN")); nOK += failed
    for sd in "RL":
        t, n = M.edit_roads(CAND, M.pad_pred(sd), z_lo=8.5, z_hi=12.2)
        rows = M.run_sag(t); k = sum(1 for d in rows if d["crop"] == sd and d["status"] == "FAIL")
        ctl("C-delete-%s-backing" % sd, k > 0, "strip %d %s pad roads: %s crop non-exempt runs %d (need 0)" % (n, sd, sd, k))
    # synthetic bridge-exemption controls through the same binary/mode (challenger controls.py cases, rebuilt here)
    def tagz(z): return "; CHANGE_LAYER\n; Z_HEIGHT: %s\n; LAYER_HEIGHT: 0.12\nG1 Z%s\n; OBJECT_ID: 500\n" % (z, z)
    def road(x, y, u, v, kind="Outer wall"): return "; FEATURE: %s\n; LINE_WIDTH: 0.42\nG1 X%s Y%s\nG1 X%s Y%s E.1\n" % (kind, x, y, u, v)
    start = "G90\nM83\n; layer_height = 0.12\n; support_top_z_distance = 0.24\n"; bed = tagz(.20) + road(1, 2, 2, 2)
    test = tagz(.80) + road(10, 10, 22, 10, "Bridge"); banks = lambda y: road(10, y, 12, y) + road(20, y, 22, y)
    import subprocess
    def syn(body):
        r = subprocess.run([str(M.SAG), ".46", ".006", "0", "-1", "0", "0", "0", "1", "1"], input=(start + body).encode(), capture_output=True, check=True).stdout.decode()
        return [s.split()[0] for s in r.splitlines() if s.startswith(("FAIL", "EXEMPT"))]
    pos = syn(bed + tagz(.68) + banks(10) + test)
    log("INFO reader positive control (true both feet): %s (need EXEMPT) -> %s" % (pos, "OK" if pos == ["EXEMPT"] else "READER BROKEN"))
    for nm, body, why in (("C-clip-bridge-foot", bed + tagz(.68) + road(10, 10, 12, 10) + test, "one foot removed"),
                          ("C-backing-0.015-air", bed + tagz(.68) + banks(10.435) + test, "both feet 0.015 air from the bridge road"),
                          ("C-backing-two-courses-old", bed + tagz(.56) + banks(10) + tagz(.68) + road(1, 2, 2, 2) + test, "feet only two courses down")):
        r = syn(body); ctl(nm, "FAIL" in r and "EXEMPT" not in r, "%s: reader %s (exemption must not hold)" % (why, r))
    # 0.60 x 2.00 through-strip in each roof (all roof courses over the witness), roof continuity must fail
    def strip_pred(px, py, nx, ny, z, role):
        b = M.to_body([[(px + nx) / 2, (py + ny) / 2], [px, py], [nx, ny]])
        rect = [box(122.9, 16.6, 123.5, 18.6), box(122.9, -18.6, 123.5, -16.6)]
        return any(r.intersects(LineString(b[1:])) for r in rect)
    t, n = M.edit_roads(CAND, strip_pred, z_lo=12.44, z_hi=12.44 + .12 * 5)
    rf = roof(t, W); ctl("C-roof-strip-0.60x2.00", not (rf["R"]["ok"] and rf["L"]["ok"]), "%d roads cut in X 122.9-123.5, |Y| 16.6-18.6, roof courses 12.44..13.04: frac R %.4f L %.4f, through-hole R %.3f L %.3f mm2"
        % (n, rf["R"]["frac_ge"], rf["L"]["frac_ge"], rf["R"]["largest_hole_mm2"], rf["L"]["largest_hole_mm2"]))
    # 0.15 remnant at the roof (planted under both mouth roofs over the spar corridor)
    rem = [(20.595 - .15, 20.595, box(119.3, 16.3, 127.9, 21.8)), (20.595 - .15, 20.595, box(119.3, -21.8, 127.9, -16.3))]
    g2 = g_spar(CAND, "ctl-remnant", rem)
    ctl("C-roof-remnant-0.15", g2["air"] < .200, "running air %.4f (>= 0.200), roof Z %.4f" % (g2["air"], g2["fits"]["roofZ"][0]))
    g3 = g_spar(N12, "ctl-N12")
    ctl("C-N12-stream", g3["overlap_support"] > 0 or g3["overlap_model"] > 0, "N12 P1F stream as shipped (no declared support removal): support overlap %.3f mm2, model overlap %.6f (need 0)" % (g3["overlap_support"], g3["overlap_model"]))
    # support-exit obstacle: a 0.45 x 9.0 host strip planted across the R exit at Y 23.0-23.45 (outside the skin), all tower courses
    obs = [(-9., 30., box(119.0, 23.0, 128.0, 23.45))]
    sr2 = support_removal(CAND, obs)
    g4 = g_spar(strip_support(CAND, sr2), "ctl-obstacle") if not all(v["ok"] for v in sr2.values()) else None
    ctl("C-support-exit-blocked", (not sr2["R"]["ok"]) and g4 is not None and g4["overlap_support"] > 0,
        "obstacle across the R support exit: support removal R %s (6.00 coll %.3f, 6->60 coll %.3f mm2); residue support overlap %.3f mm2 (need 0)"
        % (sr2["R"]["ok"], sr2["R"]["coll_6"], sr2["R"]["coll_6_60"], g4["overlap_support"] if g4 else -1))
    log("CONTROLS %d/9 NEGATIVE CONTROL OK" % nOK)
json.dump(RES, open(OUT / "mouth-gates.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
log("INFO done in %.0f s" % (time.time() - t0))
