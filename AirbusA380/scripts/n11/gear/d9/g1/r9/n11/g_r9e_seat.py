#!/usr/bin/env python3
"""r9/d (challenger r2, gear items 1, 3, 4) on the sliced deposits of three plates.
1 G-GLAND-DEP: two-sided deposited stock overlap, plate 1 upper x plate 2 lower (0.005 mm section quadrature), <= 0.001 mm3
  per leg. Control: the r9/c/prod flush cap (OLD round) must FAIL.
3 G-SEAT: the loaded pin/bore seat is solved in the deposited bore BEFORE the stop contact (largest non-penetrating radial
  throw along the stop resultant at the contact angle, iterated with the stop sweep), then G-STOP v2 is read at that seat:
  body +4.0 +-1.0 and world -12..-9 at the b10 S-AXIS pitch 14.88. Gate: pin/bore deposited overlap at the used seat = 0
  (every slab pair <= 1e-6 mm2). Control: the old oversized seat vector (seat_c along the resultant at the old hang) must FAIL.
4 G-REARLOW-TYRE: front vs aft deposited tyre lowest points in the world frame at the solved stop and pitch 14.88 (no axle
  datum): aft lower, tyre-bottom slope 9..12 deg (= rear-low world -12..-9). Control: the K3 pad seats must FAIL.
Writes the seat-solved shadow round (symlinks + solved g1-gates.json / gates.log / centred-seat.json) for the G-REARLOW,
C02 and T-STANCE re-runs.  Deposit readers: the challenger's r2 modules, frozen copies in r9/d/val (not independent of them).
usage: g_r9d.py ROUND OLDROUND K3ROUND SHADOW OUT.json"""
import sys, json, math, re, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "val"))
import numpy as np
import shapely as sh
from shapely import affinity as af
from n10_val_r2_gear import src
from n10_val_r2_asm import tube_joint
from n10_val_gear3d import first, shift, slabs
from n10_val_bearing import solid
from n10_val_stance import HANDS, PINX, tyre_index, low, rot

RD, OLD, K3, SH, OUT = map(Path, sys.argv[1:6])
PITCH, RULED, TOL, WBAND = 14.88, 4.0, 1.0, (-12.0, -9.0)
GLAND_MAX, PEN_AREA = 0.001, 1e-6
LINES = []


def out(s):
    print(s, flush=True); LINES.append(s)


def gland(p, G):
    o = {}
    for k in HANDS:
        leg = slabs(G, p, k + "-leg-lower"); med = np.array(p[k + "-leg-upper"]["maps"]["fixed"])[:3, 3]
        U = [(z + med[2], h, af.translate(g, *med[:2])) for (z, h), g in solid(G[k + "-leg-upper"]).items() if not g.is_empty]
        o[k] = tube_joint(U, leg)
    return o


def pairedT(a, b, eps=.002):
    return [(g, gg, min(h, hh) - max(l, ll)) for l, h, g, z in a for ll, hh, gg, zz in b if min(h, hh) - max(l, ll) > eps]


def clips(q, region):
    return [(l, h, g.intersection(region), z) for l, h, g, z in q if g.intersects(region)]


class Hand:
    def __init__(s, p, G, piv, k):
        s.k = k; s.C = (PINX[k[0]], 3.50); C = s.C
        leg = slabs(G, p, k + "-leg-lower"); both = slabs(G, p, k + "-bogie-A") + slabs(G, p, k + "-bogie-B")
        pin = sh.box(C[0] - 2.75, C[1] - 2.75, C[0] + 2.75, C[1] + 2.75)
        rear = sh.box(C[0] + 3., C[1] - 2., C[0] + 11., C[1] + 3.)
        s.P = pairedT(clips(leg, pin), clips(both, pin))
        a, b = clips(leg, rear), clips(both, rear)
        s.S = [(g, gg, (max(l, ll) + min(h, hh)) / 2, z, zz) for l, h, g, z in a for ll, hh, gg, zz in b if min(h, hh) - max(l, ll) > .002]
        s.st = piv[k]["stop"]; s.phi = s.st["resultant_deg"]
        s.seen = list({id(r[1]): r[1] for r in s.P}.values()); ix = {id(g): i for i, g in enumerate(s.seen)}
        s.idx = [ix[id(r[1])] for r in s.P]; s.legs = np.array([r[0] for r in s.P], object); s.t = np.array([r[2] for r in s.P])

    def dirv(s, deg):
        return np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])

    def pen(s, theta, v):
        q = [af.translate(shift(g, theta, *s.C, [0., 0.]), *v) for g in s.seen]
        A = sh.area(sh.intersection(np.array(q, object)[s.idx], s.legs))
        return float(A.max(initial=0.)), float((A * s.t).sum())

    def maxplay(s, theta, d):
        a, b = 0., .21
        for _ in range(14):
            m = (a + b) / 2
            if s.pen(theta, m * d)[0] > PEN_AREA: b = m
            else: a = m
        return a

    def solve(s, deg=None):
        d = s.dirv(s.phi if deg is None else deg); ang = s.st["hang"]; it = []
        for _ in range(8):
            r = s.maxplay(ang, d); h = first(s.S, s.C, r * d, 0., 7.)
            it.append((round(ang, 4), round(r, 5), None if h is None else round(h["angle"], 4)))
            if h is None: return None
            done = abs(h["angle"] - ang) < 0.002; ang = h["angle"]
            if done: break
        mx, vol = s.pen(ang, r * d)
        return dict(angle=ang, r=r, pen_area=mx, pen_vol=vol, it=it, contact=h)


def tyre_delta(ty, k, body):
    aa = body - PITCH; lo = low(ty, k, aa)
    x0 = min(x["xyz"][0] for x in lo); x1 = max(x["xyz"][0] for x in lo)
    fr = max((x for x in lo if x["xyz"][0] < x0 + 3.), key=lambda x: x["H"])
    af_ = max((x for x in lo if x["xyz"][0] > x1 - 3.), key=lambda x: x["H"])
    dz = af_["H"] - fr["H"]; dx = af_["L"] - fr["L"]
    return dict(world=aa, front=fr, aft=af_, delta=dz, dx=dx, slope=math.degrees(math.atan2(dz, -dx)))


def gstop_seats(gd):
    S = {}
    for l in (gd / "gates.log").read_text().splitlines():
        if l.startswith("GATE G-STOP ") and "hang seat" in l:
            S[l.split()[2]] = float(l.split("hang seat ")[1].split()[0])
    return S


# ---------------------------------------------------------------- read
p, G, M, shas = src(RD)
po, Go, Mo, shas_o = src(OLD)
out("INFO r9/e deposits %s plates P1/P2/P3 sha256 %s; control round %s %s" % (RD.name, "/".join(x[:12] for x in shas), OLD, "/".join(x[:12] for x in shas_o)))
pl = "P1 %s P2 %s" % (shas[0][:12], shas[1][:12]); plo = "P1 %s P2 %s" % (shas_o[0][:12], shas_o[1][:12])
J = dict(shas=shas, shas_old=shas_o)

# ---------------------------------------------------------------- 1 gland
gn, go_ = gland(p, G), gland(po, Go)
J["gland"] = gn; J["gland_old"] = go_
for k in HANDS:
    v = gn[k]["V"]; w = gn[k]["witness"]
    out("GATE G-GLAND-DEP %s %s two-sided deposited stock overlap lower^upper %.5f mm3 (<= %.3f; plate 1 upper x plate 2 lower, 0.005 mm quadrature) peak %s [%s]" % (
        k, "PASS" if v <= GLAND_MAX else "FAIL", v, GLAND_MAX, np.round(w, 3).tolist() if w else "-", pl))
for k in HANDS:
    v = go_[k]["V"]
    out("CONTROL G-GLAND-DEP %s old cap (r9/c/prod flush cut) %.5f mm3 vs <= %.3f -> %s [%s]" % (
        k, v, GLAND_MAX, "NEGATIVE CONTROL OK (gate fails)" if v > GLAND_MAX else "CONTROL BROKEN (gate passes)", plo))

# ---------------------------------------------------------------- 3 seat
piv = json.loads((RD / "g1-gates.json").read_text())["pivot"]
cs = json.loads((RD / "centred-seat.json").read_text())
SOL = {}
for k in HANDS:
    h = Hand(p, G, piv, k)
    s = h.solve()
    up = h.maxplay(0., np.array([0., 1.]))
    sec = []
    for dd in range(-30, 31, 10):
        q = h.solve(h.phi + dd); sec.append(None if q is None else q["angle"])
    old = h.pen(h.st["hang"], h.st["seat_c"] * h.dirv(h.phi))
    SOL[k] = dict(s, up=up, sector=sec, old=dict(seat_c=h.st["seat_c"], hang=h.st["hang"], pen_area=old[0], pen_vol=old[1]))
    a = s["angle"]; okb = abs(a - RULED) <= TOL; okw = WBAND[0] <= a - PITCH <= WBAND[1]
    out("GATE G-SEAT %s %s pin/bore deposited overlap at the used seat %.2e mm2 max slab (<= %.0e), %.5f mm3: loaded throw %.5f mm along %.1f deg solved in the bore before the stop (iterations %s) [%s]" % (
        k, "PASS" if s["pen_area"] <= PEN_AREA else "FAIL", s["pen_area"], PEN_AREA, s["pen_vol"], s["r"], h.phi, s["it"], pl))
    out("GATE G-STOP v2 seat-solved %s %s hang seat %.3f deg body (4.0 +-1.0), world %+.3f at S-AXIS pitch %.2f (-12..-9); seat throw %.5f (old %.5f), upward throw %.5f; sector -30..+30 hang %.3f..%.3f; contact %s [%s]" % (
        k, "PASS" if okb and okw else "FAIL", a, a - PITCH, PITCH, s["r"], h.st["seat_c"], up,
        min(x for x in sec if x is not None), max(x for x in sec if x is not None),
        np.round([s["contact"].get("y", 0)] + list(s["contact"].get("xz", [])), 3).tolist(), pl))
for k in HANDS:
    o = SOL[k]["old"]
    out("CONTROL G-SEAT %s old oversized seat vector (seat_c %.5f along the resultant at hang %.3f) pin/bore overlap %.2e mm2 max slab, %.5f mm3 -> %s [%s]" % (
        k, o["seat_c"], o["hang"], o["pen_area"], o["pen_vol"], "NEGATIVE CONTROL OK (gate fails)" if o["pen_area"] > PEN_AREA else "CONTROL BROKEN (gate passes)", pl))
J["seat"] = SOL

# ---------------------------------------------------------------- 4 tyre-bottom delta
ty = tyre_index(G, p)
K3S = gstop_seats(K3)
TD = {}
for k in HANDS:
    t = tyre_delta(ty, k, SOL[k]["angle"]); TD[k] = t
    ok = t["delta"] > 0 and -WBAND[1] <= t["slope"] <= -WBAND[0]
    out("GATE G-REARLOW-TYRE %s %s aft tyre lowest point %.4f mm below the front (world frame, no axle datum) over %.3f mm -> tyre-bottom slope %.3f deg (9..12 = rear-low world -12..-9); body %.3f world %+.3f; front %s z-layer %.2f, aft %s z-layer %.2f [%s]" % (
        k, "PASS" if ok else "FAIL", t["delta"], -t["dx"], t["slope"], SOL[k]["angle"], t["world"], t["front"]["tyre"], t["front"]["layer"], t["aft"]["tyre"], t["aft"]["layer"], pl))
for k in HANDS:
    t = tyre_delta(ty, k, K3S[k]); ok = t["delta"] > 0 and -WBAND[1] <= t["slope"] <= -WBAND[0]
    out("CONTROL G-REARLOW-TYRE %s K3 pad seat %.2f body (k3pad gates.log) on these tyres: delta %.4f mm slope %.3f deg -> %s" % (
        k, K3S[k], t["delta"], t["slope"], "CONTROL BROKEN (gate passes)" if ok else "NEGATIVE CONTROL OK (gate fails)"))
J["tyre_delta"] = TD; J["k3"] = K3S

# ---------------------------------------------------------------- shadow round (seat-solved inputs)
SH.mkdir(exist_ok=True)
for f in RD.iterdir():
    if f.name in ("g1-gates.json", "gates.log", "centred-seat.json", "g-rearlow.json", "tstance", "gate_c02_v3b.json", "gate_c02.json"):
        continue
    t = SH / f.name
    if not t.exists(): t.symlink_to(f)
gg = json.loads((RD / "g1-gates.json").read_text())
for k in HANDS:
    gg["pivot"][k]["stop"]["hang"] = SOL[k]["angle"]; gg["pivot"][k]["stop"]["seat_c"] = SOL[k]["r"]
    gg["pivot"][k]["stop"]["seat_solved_r9d"] = dict(r=SOL[k]["r"], up=SOL[k]["up"], old_seat_c=SOL[k]["old"]["seat_c"])
(SH / "g1-gates.json").write_text(json.dumps(gg, indent=1))
cc = json.loads((RD / "centred-seat.json").read_text())
for k in HANDS:
    cc[k]["seat_c_old"] = cc[k]["seat_c"]; cc[k]["seat_c"] = SOL[k]["up"]
(SH / "centred-seat.json").write_text(json.dumps(cc, indent=1))
L = []
for l in (RD / "gates.log").read_text().splitlines():
    m = re.search(r"(GATE G-STOP (\w\w) )(PASS|FAIL)( hang seat )([-\d.]+)( deg body .*?seat play )([\d.]+)(.*)", l)
    if m:
        k = m.group(2); a = SOL[k]["angle"]; sec = [x for x in SOL[k]["sector"] if x is not None]
        tail = re.sub(r"sector -30..\+30 hang [-\d.]+\.\.[-\d.]+", "sector -30..+30 hang %.2f..%.2f" % (min(sec), max(sec)), m.group(8))
        mid = re.sub(r"world [-+\d.]+ at pitch ([\d.]+)", lambda q: "world %+.2f at pitch %s" % (a - float(q.group(1)), q.group(1)), m.group(6))
        l = l[:m.start()] + "%s%s%s%.2f%s%.3f%s (r9/d seat-solved: pin/bore non-penetrating throw; contact arm as on file)" % (
            m.group(1), "PASS" if abs(a - RULED) <= TOL else "FAIL", m.group(4), a, mid, SOL[k]["r"], tail)
    L.append(l)
(SH / "gates.log").write_text("\n".join(L) + "\n")
out("INFO r9/e seat-solved shadow round %s: G-STOP hang seats -> %s; loaded throws %s; upward throws %s (T-STANCE seat_c)" % (
    SH, {k: round(SOL[k]["angle"], 3) for k in HANDS}, {k: round(SOL[k]["r"], 5) for k in HANDS}, {k: round(SOL[k]["up"], 5) for k in HANDS}))
J["lines"] = LINES
OUT.write_text(json.dumps(J, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
bad = [l for l in LINES if l.startswith("GATE") and " FAIL " in l] + [l for l in LINES if l.startswith("CONTROL") and "BROKEN" in l]
sys.exit(1 if bad else 0)
