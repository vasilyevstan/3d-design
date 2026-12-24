"""N10 G3 T-STANCE (ruling §2) and G-GND (§3.2) on the deposited gear (G1 round dir, default gear/g1/r6/d).

Deposits: every layer outline (all tools) of each bogie half and nose wheel, segmentised 0.05, at the layer top and bottom,
mapped print -> body by parts.json maps ('table' for bogie halves, 'fixed' for the nose wheels). Tyre ids: the points of
each half are grouped to the nearest axle station of the half's charcoal STL components.
Bogie kinematics: rigid rotation about the pin axis +Y through (Xpin, *, 3.50) (alpha > 0 = aft end up = towards the hang stop),
plus the deposited journal seat: loaded from the ground the axle bears on the TOP of the eye, so the bogie sits +c higher
than the centred CAD (c = centred-seat.json seat_c, ~0.143) -> the body is c lower there.
Quasi-static lowering from the hanging state (bogies on their deposited stops, G-STOP):
  1. each loaded bogie rotates from the stop towards level while the support moment exceeds the journal friction
     (mu_j 0.40 x r_dep); it stops at the first alpha (descending from the stop) where the pin height above the plane
     H(alpha) = -min_i z_i(alpha) has a local minimum (2 contacts bracketing the pin) or where a single contact's lever
     about the pin is <= mu_j r_dep (friction lock) -> alpha*, H*;
  2. body: rigid, small angles; minimise the CG height subject to every gear's support point >= its H (LP);
     the active set carries the load (tripod), inactive gears get a gap g;
  3. an unloaded main bogie (gap g > 0) is released: from alpha* it rotates towards its stop under its own weight (G-R bias)
     until a tyre touches the plane, or reaches the stop;
  4. per-tyre gap = lowest deposited point of that tyre above the plane.
PASS: all 22 tyres <= 0.05; |pitch|, |roll| <= 0.10 deg; every bogie >= 2.0 deg off its stop; nose shares f=0/0.5/1 >= 2.0 %.
Control: WR bogie locked at its deposited hang stop -> must FAIL.
G-GND: at the first front-tyre contact (bogie on the deposited stop, body level), L = horizontal toe arm pin -> contact,
H = pin height above the contact; L - 0.60 H - 0.40 r_dep >= 2.0. Control: pivot +4.0 above the axle line -> must FAIL.
r9/c (B14c §1) copy of r7/work/t_stance_r7.py (d359df17): the B control is the pin moved 6.0 forward along the beam (fallback +0.5 to 8.0);
the B12 §1 pivot-rise curve is INFO only. W control (+4.0 pivot rise) and the 2.0 threshold unchanged.
usage: t_stance_r9c.py GEAR_ROUND_DIR OUT_DIR"""
import sys, json, pickle, math, time
from pathlib import Path
import numpy as np, shapely as sh, trimesh
from scipy.optimize import linprog

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10")
GD = Path(sys.argv[1]) if len(sys.argv) > 1 else R / "gear/g1/r7/d"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else GD.parent / "tstance"   # r7 copy: never writes air/g3
OUT.mkdir(parents=True, exist_ok=True)
J = json.loads((GD / "parts.json").read_text()); P = {r["name"]: r for r in J["parts"]}
D = pickle.loads((GD / "deposits.pkl").read_bytes()); LAY = {}
for d in D.values(): LAY.update(d["layers"])
GG = json.loads((GD / "g1-gates.json").read_text())
SEAT = json.loads((GD / "centred-seat.json").read_text())
PIN = {"W": 169.975, "B": 186.355}; PZ = 3.50; MUJ = 0.40
LINES = []; BAD = []


def log(s): LINES.append(s); print(s, flush=True)


def gate(n, ok, m): log("GATE %s %s %s" % (n, "PASS" if ok else "FAIL", m)); (None if ok else BAD.append(n))


def control(n, failed, m): log("CONTROL %s %s %s" % (n, "NEGATIVE CONTROL OK (gate fails)" if failed else "CONTROL BROKEN (gate passes)", m)); (None if failed else BAD.append("ctl " + n))


def dep_pts(n, pose):
    M = np.asarray(P[n]["maps"][pose], float); out = []
    for (z, h), g in LAY[n].items():
        if g.is_empty: continue
        q = sh.get_coordinates(sh.segmentize(g.boundary, 0.05))
        for zz in (z, z - h): out.append(np.c_[q, np.full(len(q), zz)])
    p = np.vstack(out); return p @ M[:3, :3].T + M[:3, 3]


# ---------------------------------------------------------------- deposited tyres
TY = {}      # tyre id -> dict(gear, pts body table pose)
BOG = {}     # bogie -> list of tyre ids
r_dep = {}; seat_c = {}
for gh in ("WR", "WL", "BR", "BL"):
    r_dep[gh] = float(GG["pivot"][gh]["fit"]["eye_r_max"]); seat_c[gh] = float(SEAT[gh]["seat_c"])
    BOG[gh] = []
    for half in ("A", "B"):
        n = "%s-bogie-%s" % (gh, half)
        pts = dep_pts(n, "table")
        comps = sorted(trimesh.load(GD / "stl/body" / ("%s__table__charcoal.stl" % n)).split(only_watertight=False), key=lambda m: m.bounds[0][0])
        cx = np.array([c.bounds.mean(0)[0] for c in comps]); cz = np.array([c.bounds.mean(0)[2] for c in comps])
        k = np.argmin(np.abs(pts[:, 0][:, None] - cx[None]), 1)
        near = np.hypot(pts[:, 0] - cx[k], pts[:, 2] - cz[k]) <= 3.9
        for i in range(len(cx)):
            q = pts[(k == i) & near]; q = q[q[:, 2] < cz[i] - 2.0]          # lower tread arc only (+-55 deg about the ground ray; bogie sweep <= 20 deg)
            tid = "%s-%s%d" % (gh, half, i); TY[tid] = dict(gear=gh, pts=q, x=float(cx[i]), z=float(cz[i])); BOG[gh].append(tid)
for n in ("N-wheel-L", "N-wheel-R"):
    TY[n] = dict(gear="N", pts=dep_pts(n, "fixed"), x=24.70)
assert len(TY) == 22, len(TY)
STOP = {}   # deposited hang seats (G-STOP, body deg)
for l in (GD / "gates.log").read_text().splitlines():
    if l.startswith("GATE G-STOP ") and "hang seat" in l:
        gh = l.split()[2]; STOP[gh] = float(l.split("hang seat ")[1].split()[0])
assert len(STOP) == 4, STOP
YM = {gh: float(np.median(np.vstack([TY[t]["pts"] for t in BOG[gh]])[:, 1])) for gh in BOG}
log("INFO deposited inputs %s: tyres %d (%s); hang seats (G-STOP, body deg) %s; r_dep %s; seat_c %s" % (
    GD.name, len(TY), ", ".join("%s r_bottom %.3f" % (t, PZ - TY[t]["pts"][:, 2].min()) for t in list(TY)[:1]), STOP,
    {k: round(v, 3) for k, v in r_dep.items()}, {k: round(v, 3) for k, v in seat_c.items()}))


def rot(p, xpin, a, pz=PZ):
    a = math.radians(a); c, s = math.cos(a), math.sin(a); dx, dz = p[:, 0] - xpin, p[:, 2] - pz
    q = p.copy(); q[:, 0] = xpin + dx * c - dz * s; q[:, 2] = pz + dx * s + dz * c; return q


def tyre_low(gh, a, pz=PZ):
    """per tyre: lowest point (z relative to the pin) and its x, bogie at alpha a"""
    xp = PIN[gh[0]]; out = {}
    for t in BOG[gh]:
        q = rot(TY[t]["pts"], xp, a, pz); i = np.argmin(q[:, 2]); out[t] = (q[i, 2] - pz, q[i, 0] - xp)
    return out


def settle(gh, a_start, lock=None):
    """loaded bogie lowered from a_start (its stop): descend alpha in 0.01 deg steps while the support is a single contact whose lever
    about the pin exceeds mu_j r_dep and alpha decreases H; return alpha*, H* (pin height above the plane, before the seat shift)"""
    if lock is not None:
        lo = tyre_low(gh, lock); return lock, -min(v[0] for v in lo.values()), "locked"
    a = a_start; mu_r = MUJ * r_dep[gh]
    while True:
        lo = tyre_low(gh, a); H = -min(v[0] for v in lo.values())
        zmin = min(v[0] for v in lo.values()); cont = [t for t, v in lo.items() if v[0] - zmin <= 1e-4]
        levers = [lo[t][1] for t in cont]
        if min(levers) < -mu_r and max(levers) > mu_r: return a, H, "2-contact %s" % cont
        if all(abs(l) <= mu_r for l in levers): return a, H, "friction lock %s" % cont
        # single side contact: moment rotates the bogie; front contact (lever < 0) drives alpha down
        step = -0.01 if min(levers) < -mu_r else 0.002
        lo2 = tyre_low(gh, a + step); H2 = -min(v[0] for v in lo2.values())
        if H2 > H + 1e-9: return a, H, "local min %s" % cont
        a += step
        if a < -15 or a > 40: return a, H, "runaway"


def release(gh, a0, hpin):
    """unloaded bogie: pin at hpin above the plane; rotate from a0 towards the stop until a tyre touches the plane"""
    a = a0
    while a < STOP[gh]:
        lo = tyre_low(gh, a)
        if hpin + min(v[0] for v in lo.values()) <= 1e-4: return a, "touch"
        a += 0.01
    return STOP[gh], "stop"


def stance(xcg, lock=None, label=""):
    sup = {}
    for gh in BOG:
        a, H, why = settle(gh, STOP[gh], STOP[gh]) if (lock and gh == "WR") else settle(gh, STOP[gh])
        sup[gh] = dict(a=a, H=H - seat_c[gh], why=why, x=PIN[gh[0]], y=YM[gh])   # seat: bogie +c up vs the body -> pin c lower
    nz = min(TY[n]["pts"][:, 2].min() for n in ("N-wheel-L", "N-wheel-R"))
    sup["N"] = dict(a=0.0, H=-nz, why="fixed", x=24.70, y=0.0)                     # body point z 0 must be >= -nz -> nose tyre on plane
    # LP: vars z0 (body point (xcg, 0, 0) height), th (nose-up rad), ph (roll rad, +Y side up); support pin body z = PZ (mains) or 0 (nose ref)
    names = list(sup); A, b = [], []
    for k in names:
        s = sup[k]; pz = PZ if k != "N" else 0.0
        A.append([-1.0, -(xcg - s["x"]), -s["y"]]); b.append(-(s["H"] - pz))
    res = linprog([1.0, 0, 0], A_ub=A, b_ub=b, bounds=[(None, None), (-0.05, 0.05), (-0.05, 0.05)], method="highs")
    z0, th, ph = res.x
    lam = -np.asarray(res.ineqlin.marginals); lam = lam / lam.sum() if lam.sum() > 0 else lam
    gap = {k: z0 + (PZ if k != "N" else 0.0) + th * (xcg - sup[k]["x"]) + ph * sup[k]["y"] - sup[k]["H"] for k in names}
    rows = {}
    for k in names:
        if k == "N":
            for n in ("N-wheel-L", "N-wheel-R"):
                rows[n] = (z0 + th * (xcg - 24.70) + ph * float(np.median(TY[n]["pts"][:, 1])) + TY[n]["pts"][:, 2].min() - 0.0 + 0.0, 0.0)
            continue
        s = sup[k]; a = s["a"]; hp = z0 + PZ + th * (xcg - s["x"]) + ph * s["y"] + seat_c[k]   # bogie frame pin height incl. seat
        if gap[k] > 1e-6 and not (lock and k == "WR"):
            a, why = release(k, a, hp); s["a_rel"] = a; s["why"] += "; unloaded gap %.4f -> released %s" % (gap[k], why)
        lo = tyre_low(k, a); s["a_final"] = a
        for t, v in lo.items(): rows[t] = (hp + v[0], a)
    # nose-wheel heights: pts are body table pose; the body point moves by z0 + th (xcg - x) + ph y relative to its table pose
    for n in ("N-wheel-L", "N-wheel-R"):
        q = TY[n]["pts"]; zz = q[:, 2] + z0 + th * (xcg - q[:, 0]) + ph * q[:, 1]; rows[n] = (float(zz.min()), 0.0)
    pitch, roll = math.degrees(th), math.degrees(ph)
    tmax = max(v[0] for v in rows.values()); tmin = min(v[0] for v in rows.values())
    offstop = {k: STOP[k] - sup[k]["a_final"] for k in BOG}
    # shares (ruling §1 formula, as N-CG) + the solved LP load split
    XW = 169.975 - 0.40 * 1.38; XB = 186.355 - 0.40 * 1.38; XN = 24.85
    shf = {f: ((1 - f) * XW + f * XB - xcg) / ((1 - f) * XW + f * XB - XN) for f in (0, 0.5, 1)}
    ok = tmax <= 0.05 and tmin >= -0.002 and abs(pitch) <= 0.10 and abs(roll) <= 0.10 and min(offstop.values()) >= 2.0   # tmin: 0.01 deg alpha step x ~8 lever resolution
    detail = dict(label=label, xcg=xcg, z0=z0, pitch_deg=pitch, roll_deg=roll, tyre_gap=rows, bogie={k: dict(alpha_final=sup[k]["a_final"], stop=STOP[k], off_stop=offstop[k], why=sup[k]["why"], H=sup[k]["H"], gap=gap[k]) for k in BOG},
                  nose_gap=gap["N"], load_split={k: float(v) for k, v in zip(names, lam)}, shares=shf, ok=ok)
    return detail


def fmt(d):
    g = d["tyre_gap"]
    return ("X_CG %.3f: pitch %+.4f deg roll %+.4f deg (|.| <= 0.10); tyre gaps max %.4f (<= 0.05, min %.4f); bogie alpha (off stop >= 2.0): %s; "
            "solved load split %s; nose share (stance) %.2f%%; f=0/0.5/1 shares %.2f/%.2f/%.2f%% (>= 2.0)") % (
        d["xcg"], d["pitch_deg"], d["roll_deg"], max(v[0] for v in g.values()), min(v[0] for v in g.values()),
        ", ".join("%s %.3f (stop %.2f, off %.2f)" % (k, v["alpha_final"], v["stop"], v["off_stop"]) for k, v in d["bogie"].items()),
        {k: round(v, 3) for k, v in d["load_split"].items()}, 100 * d["load_split"].get("N", 0), *(100 * d["shares"][f] for f in (0, 0.5, 1)))


RES = {}
for x in (161.797, 166.775):
    d = stance(x, label="cg %.3f" % x); RES["cg%.3f" % x] = d
    gate("T-STANCE", d["ok"], fmt(d))
    if x < 166.0:
        gate("N-SHARE X_CG %.3f" % x, min(d["shares"].values()) >= 0.02, "f=0/0.5/1 nose shares %.2f/%.2f/%.2f%% (each >= 2.0; ruling §1 formula as N-CG); solved stance share %.2f%%" % (
            *(100 * d["shares"][f] for f in (0, 0.5, 1)), 100 * d["load_split"].get("N", 0)))
    else:   # B12 §2: stress CG -> T-STANCE plus f=0 share > 0; the shares are INFO
        gate("N-SHARE-STRESS X_CG %.3f" % x, d["shares"][0] > 0, "f=0 nose share %.2f%% (> 0, B12 §2; no tail-sit at any split)" % (100 * d["shares"][0]))
        log("INFO N-SHARE X_CG %.3f f=0/0.5/1 nose shares %.2f/%.2f/%.2f%% (B12 §2: INFO at the stress CG); solved stance share %.2f%%" % (
            x, *(100 * d["shares"][f] for f in (0, 0.5, 1)), 100 * d["load_split"].get("N", 0)))
    log("INFO T-STANCE tyre table X_CG %.3f (gap above the plane, bogie alpha): %s" % (x, "; ".join("%s %.4f" % (t, v[0]) for t, v in sorted(d["tyre_gap"].items()))))
log("INFO load split (B12 §3): the rigid LP split is indeterminate, INFO only; the pose is fixed by the contact geometry")
XW0 = 169.975 - 0.40 * 1.38; XN0 = 24.85; s176 = (XW0 - 176.4) / (XW0 - XN0)
control("N-SHARE-STRESS no-modifier kit X_CG 176.4 (B12 §2)", not (s176 > 0), "f=0 nose share %.2f%% (> 0 must FAIL)" % (100 * s176))
c = stance(161.797, lock=True, label="ctl WR locked"); RES["ctl"] = c
control("T-STANCE WR locked at its hang stop %.2f" % STOP["WR"], not c["ok"], fmt(c))

# B12 §4 r7 control: one WR tyre's deposited tread radius reduced by 0.08 (radial about its axle, XZ) -> T-STANCE must FAIL with that tyre's gap > 0.05
CT = "WR-A0"; ty0 = TY[CT]["pts"].copy(); c0 = np.array([TY[CT]["x"], TY[CT]["z"]])
dd = ty0[:, [0, 2]] - c0; rr = np.hypot(dd[:, 0], dd[:, 1]); q = ty0.copy(); q[:, [0, 2]] = c0 + dd * ((rr - 0.08) / rr)[:, None]
log("INFO r7 control tyre %s: deposited lower-tread radius about its axle (%.3f, %.3f) median %.4f -> %.4f" % (CT, c0[0], c0[1], float(np.median(rr)), float(np.median(np.hypot(*(q[:, [0, 2]] - c0).T)))))
TY[CT]["pts"] = q
for x in (161.797, 166.775):
    c = stance(x, label="ctl %s r -0.08" % CT); RES["ctl_r7_%.3f" % x] = c; g = c["tyre_gap"][CT][0]
    control("T-STANCE r7 %s tread radius -0.08 X_CG %.3f (B12 §4)" % (CT, x), (not c["ok"]) and g > 0.05, "%s gap %.4f (> 0.05 required); %s" % (CT, g, fmt(c)))
TY[CT]["pts"] = ty0

# ---------------------------------------------------------------- G-GND
def ggnd(gh, dz_piv=0.0, dx_fwd=0.0):
    # B14c §1: dx_fwd moves the pin forward along the bogie beam axis (table frame: -X at the pin height); the bogie rotates to the
    # same deposited stop about the moved pin, so L drops by dx cos(stop) and H by dx sin(stop) against the real pin
    xp = PIN[gh[0]] - dx_fwd; pz = PZ + dz_piv; a = STOP[gh]
    # bogie geometry fixed to the axle line; the control raises only the pivot (points rotate about the raised pivot, stop angle unchanged)
    best = None
    for t in BOG[gh]:
        q = rot(TY[t]["pts"], xp, a, pz); i = np.argmin(q[:, 2])
        if best is None or q[i, 2] < best[0]: best = (q[i, 2], q[i, 0], t)
    L = xp - best[1]; H = pz - best[0]; v = L - 0.60 * H - 0.40 * r_dep[gh]
    return v, L, H, best[2]


for gt in ("WR", "BR"):
    v, L, H, t = ggnd(gt); gate("G-GND %s" % gt[0], v >= 2.0, "%s first front-tyre contact %s at the deposited stop %.2f deg: L %.3f H %.3f r_dep %.3f -> L - 0.60 H - 0.40 r = %.3f (>= 2.0)" % (gt, t, STOP[gt], L, H, r_dep[gt], v))
    if gt == "WR":
        v2, L2, H2, t2 = ggnd(gt, 4.0); control("G-GND %s pivot +4.0 above the axle line" % gt[0], v2 < 2.0, "first contact %s: L %.3f H %.3f -> %.3f (>= 2.0 must FAIL)" % (t2, L2, H2, v2))
        continue
    curve = []   # B12 §1 pivot-rise curve: INFO only since B14c §1 (out of domain: the wing skin is ~+6.4 above the BR pin)
    for dz in np.arange(6.5, 8.0001, 0.5):
        v2, L2, H2, t2 = ggnd(gt, float(dz)); curve.append("+%.1f -> %.3f (L %.3f H %.3f %s)" % (dz, v2, L2, H2, t2))
    log("INFO G-GND B pivot-rise curve (B12 §1; retired as the control by B14c §1, out of domain: wing skin ~+6.4 above the BR pin): %s" % "; ".join(curve))
    # B14c §1 control G-GND-B: pin 6.0 forward along the beam (X 186.355 -> ~180.4 at table); fallback +0.5 steps to 8.0; first failing value
    ax = sorted({round(TY[t]["x"], 2) for t in BOG[gt]})
    pcurve = []
    for dx in np.arange(6.0, 8.0001, 0.5):
        v2, L2, H2, t2 = ggnd(gt, 0.0, float(dx)); pcurve.append("%.1f -> %.3f (L %.3f H %.3f %s)" % (dx, v2, L2, H2, t2))
        if v2 < 2.0: break
    log("INFO G-GND-B pin-forward curve (B14c §1; lead estimate 6.0 -> ~1.65): %s" % "; ".join(pcurve))
    control("G-GND-B pin %.1f forward along the beam (B14c §1; pin X %.3f -> %.3f at table, on the beam between the axle stations %s; stop %.2f deg, r_dep %.3f)" % (
        dx, PIN[gt[0]], PIN[gt[0]] - dx, ax, STOP[gt], r_dep[gt]), v2 < 2.0,
        "first contact %s: L %.3f H %.3f -> L - 0.60 H - 0.40 r = %.3f (>= 2.0 must FAIL)" % (t2, L2, H2, v2))
for gt in ("WL", "BL"):
    v, L, H, t = ggnd(gt); log("INFO G-GND %s %s: L %.3f H %.3f -> %.3f" % (gt, t, L, H, v))

(OUT / "t-stance.json").write_text(json.dumps(RES, indent=1, default=float))
(OUT / "t-stance-lines.txt").write_text("\n".join(LINES) + "\nEXIT %d (%s)\n" % (1 if BAD else 0, ", ".join(BAD) or "all gates PASS, all controls FAIL"))
sys.exit(1 if BAD else 0)
