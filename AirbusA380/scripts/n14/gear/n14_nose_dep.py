"""N14 integration: nose deposited gates on the gear slice (try-2 verdict §3.2, amend3 item 2).
Reads OUT/deposits.pkl (n14_s4_gates read_round) + OUT/parts.json print_to_body; nose CAD params from R14/nose/nlg1/parts.json.
Gates (same thresholds as the nose CAD gates, n14_nlg.py): G-NLG-CHROME [3.70, 4.25] extended; G-NLG-DROP [3.00, 3.50];
G-NLG-RAKE straight sum (deposited guide cock + rib linear 0.635) <= 2.0; G-WALL-S nose rod/bore radial gap >= 0.12;
NLG-WALLS deposited >= 0.45 (lamp relief band Z 7.30-8.00 excluded as in CAD); collar wall >= 0.45; head/chamber gap >= 0.12;
cap land plug fit (plug <= chamber). Each with a planted control that must FAIL.  usage: n14_nose_dep.py OUT"""
import json, math, pickle, sys
from pathlib import Path
import numpy as np, shapely as sh
from shapely.geometry import Point, Polygon

OUT = Path(sys.argv[1]).resolve()
NOSE = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14/nose/nlg1")
N = json.loads((NOSE / "parts.json").read_text())["params"]
dep = pickle.load(open(OUT / "deposits.pkl", "rb"))
part = {q["name"]: q for q in json.loads((OUT / "parts.json").read_text())["parts"]}
RIB_LIN = 0.635          # A7.1 rib tilt, linear sum (n14_nlg.py INFO line; lead try-2 verdict item 8)
LINES = []; nf = [0, 0]


def emit(s): LINES.append(s); print(s, flush=True)


def gate(n, ok, t):
    emit("GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", t)); nf[0] += (not ok); return ok


def ctl(n, passed, t):
    emit("CONTROL %s %s: %s" % (n, "FAIL (as required) NEGATIVE CONTROL OK" if not passed else "PASS -> NEGATIVE CONTROL BROKEN", t))
    nf[1] += passed


def secs(name):
    """[(zb_lo, zb_hi, polygon in body XY)] per deposited layer"""
    q = part[name]; M = np.array(q["print_to_body"]); pl = q["plate"]
    out = []
    for (z, h), poly in sorted(dep[pl]["layers"][name].items()):
        a = (M @ np.r_[0, 0, z - h, 1.0])[2]; b = (M @ np.r_[0, 0, z, 1.0])[2]
        A = M[:2, :2]; t = M[:2, 3]
        pb = sh.transform(poly, lambda xy: xy @ A.T + t)
        out.append((min(a, b), max(a, b), pb))
    return out


AXP = Point(N["X"], N["Y"])


def hole(pb, pt=AXP):
    for gm in getattr(pb, "geoms", [pb]):
        for ir in gm.interiors:
            hp = Polygon(ir)
            if hp.contains(pt): return gm, hp
    return None, None


def min_wall(gm, hp):
    pts = [hp.exterior.interpolate(d) for d in np.arange(0, hp.exterior.length, 0.02)]
    return min(gm.exterior.distance(p) for p in pts)


def rect(p):
    c = np.array(p.minimum_rotated_rectangle.exterior.coords)
    e = sorted(np.linalg.norm(c[1:5] - c[0:4], axis=1)); return e[0], e[-1]


T, C, Rd, Y = secs("N-tube"), secs("N-cap"), secs("N-rod"), secs("N-yoke")
gland = min(s[0] for s in T)
# barrel (round bore) and chamber (keyed) sections of the tube
bore_d, bwall, chx, chy, cwall = [], [], [], [], []
floor = None
for lo, hi, pb in T:
    zm = 0.5 * (lo + hi)
    gm, hp = hole(pb)
    if hp is None: continue
    if N["LAMP_Z"] - 0.12 <= zm <= N["LAMP_Z"] + 0.70 + 0.12: continue   # lamp relief band (CAD gate excludes it)
    w, l = rect(hp)
    if zm < N["LOFT0"]:
        b = hp.bounds; bore_d.append(min(b[2] - b[0], b[3] - b[1])); bwall.append((zm, min_wall(gm, hp)))
    if l > N["BORE"] + 0.4 and floor is None: floor = lo
    if l > N["BORE"] + 0.4 and zm > N["FLOOR"] + 0.15:
        chx.append(w); chy.append(l); cwall.append((zm, min_wall(gm, hp)))
# rod: head (print z <= 0.6 -> body top) and shaft
rod_top = max(s[1] for s in Rd); rod_bot = min(s[0] for s in Rd)
head = [s for s in Rd if s[2].area > 1.6]
head_h = max(s[1] for s in head) - min(s[0] for s in head) if head else float("nan")
head_poly = max(head, key=lambda s: s[2].area)[2]; hw, hl = rect(head_poly)
shaft = [s for s in Rd if s[2].area <= 1.6 and s[0] > rod_bot + 0.3 and s[1] < rod_top - head_h - 0.3]
rod_dmax = max(max(s[2].bounds[2] - s[2].bounds[0], s[2].bounds[3] - s[2].bounds[1]) for s in shaft)
rod_dmin = min(min(s[2].bounds[2] - s[2].bounds[0], s[2].bounds[3] - s[2].bounds[1]) for s in shaft)
# cap: land = lowest body Z of the cap; plug section
land = min(s[0] for s in C)
plug = [s for s in C if s[1] <= N["RIM"] - 0.01]   # plug layers only (flange starts at the rim)
pw, pl_ = (min(rect(s[2])[0] for s in plug), min(rect(s[2])[1] for s in plug)) if plug else (float("nan"),) * 2
pwmax, plmax = (max(rect(s[2])[0] for s in plug), max(rect(s[2])[1] for s in plug)) if plug else (float("nan"),) * 2
# yoke: collar wall around the socket, socket bottom, top
ytop = max(s[1] for s in Y)
yc = [(s[0], s[1]) + hole(s[2]) for s in Y]
yc = [c for c in yc if c[3] is not None and min(c[3].bounds[2] - c[3].bounds[0], c[3].bounds[3] - c[3].bounds[1]) >= 0.8 * N["SOCK"]]   # socket layers (not infill gaps)
sock_bot = min(c[0] for c in yc) if yc else float("nan")
cwall_y = min(min_wall(c[2], c[3]) for c in yc) if yc else float("nan")
sock_d = min(min(c[3].bounds[2] - c[3].bounds[0], c[3].bounds[3] - c[3].bounds[1]) for c in yc) if yc else float("nan")
# assembly
travel = land - (floor + head_h)
dz_y = rod_bot - sock_bot                       # yoke seated with its socket bottom on the rod end
ytop_a = ytop + dz_y
static = gland - ytop_a; chrome = static + travel
L = floor - gland
gap_r = (min(bore_d) - rod_dmax) / 2
cock = math.degrees(math.atan((max(bore_d) - rod_dmin) / L))
rake = cock + RIB_LIN
cock_med = math.degrees(math.atan((float(np.median(bore_d)) - float(np.median([min(s[2].bounds[2] - s[2].bounds[0], s[2].bounds[3] - s[2].bounds[1]) for s in shaft]))) / L))
bw = min(w for _, w in bwall); cw = min(w for _, w in cwall)
hgx, hgy = (min(chx) - hw) / 2, (min(chy) - hl) / 2
emit("# N14 nose deposited gates, run %s (G1W N-tube/N-cap, G1A N-rod/N-yoke)" % OUT.name)
emit("VALUES gland %.3f, floor %.3f (CAD %.2f), head h %.3f (CAD %.2f), land %.3f (CAD %.2f), rod %.3f..%.3f, yoke top %.3f socket bottom %.3f "
     "-> yoke shift %+.3f" % (gland, floor, N["FLOOR"], head_h, N["HEAD"][2], land, N["LAND"], rod_bot, rod_top, ytop, sock_bot, dz_y))
emit("VALUES bore deposited Ø %.3f..%.3f (CAD %.2f), rod Ø %.3f..%.3f (CAD %.2f), chamber %.3f x %.3f (CAD %s), head %.3f x %.3f (CAD %s), "
     "plug %.3f..%.3f x %.3f..%.3f, socket Ø %.3f (CAD %.2f)" % (min(bore_d), max(bore_d), N["BORE"], rod_dmin, rod_dmax, N["DROD"],
     min(chx), min(chy), N["CH"], hw, hl, N["HEAD"][:2], pw, pwmax, pl_, plmax, sock_d, N["SOCK"]))
gate("G-NLG-DROP dep", 3.00 <= travel <= 3.50, "deposited stop-to-stop travel land %.3f - (floor %.3f + head %.3f) = %.3f in [3.00, 3.50]" % (land, floor, head_h, travel))
ctl("G-NLG-DROP dep stroke 0", 3.00 <= 0.0 <= 3.50, "land planted on the head top in the floor pose -> travel 0.000")
gate("G-NLG-CHROME dep", 3.70 <= chrome <= 4.25, "extended chrome = gland %.3f - yoke top %.3f + travel %.3f = %.3f in [3.70, 4.25] (static %.3f)" % (gland, ytop_a, travel, chrome, static))
ctl("G-NLG-CHROME dep stroke 0", 3.70 <= static <= 4.25, "travel 0 -> chrome %.3f" % static)
gate("G-NLG-RAKE dep", rake <= 2.0, "straight sum: deposited guide cock atan((bore max %.3f - rod min %.3f) / L %.3f) = %.3f + rib linear %.3f = %.3f <= 2.0"
     % (max(bore_d), rod_dmin, L, cock, RIB_LIN, rake))
emit("INFO G-NLG-RAKE dep median bore/rod: cock %.3f + rib %.3f = %.3f (straight); CAD straight sum 2.101 (try-2 verdict item 8: EDGE)" % (cock_med, RIB_LIN, cock_med + RIB_LIN))
ck55 = math.degrees(math.atan((max(bore_d) - rod_dmin) / 5.5)) + RIB_LIN
ctl("G-NLG-RAKE dep guide L 5.5", ck55 <= 2.0, "L 5.5 -> %.3f" % ck55)
gate("G-WALL-S nose dep", gap_r >= 0.12, "rod/bore radial running gap (bore min %.3f - rod max %.3f) / 2 = %.3f >= 0.12" % (min(bore_d), rod_dmax, gap_r))
ctl("G-WALL-S nose dep 0.10 nib", gap_r - 0.10 >= 0.12, "nib 0.10 -> %.3f" % (gap_r - 0.10))
gate("G-WALL-S nose head dep", min(hgx, hgy) >= 0.12, "head/chamber gaps X %.3f Y %.3f >= 0.12" % (hgx, hgy))
ctl("G-WALL-S nose head dep +0.15 head", min(hgx, hgy) - 0.075 >= 0.12, "head +0.15 -> %.3f" % (min(hgx, hgy) - 0.075))
zbw = min(bwall, key=lambda t: t[1])[0]; zcw = min(cwall, key=lambda t: t[1])[0]
gate("NLG-WALLS dep", min(bw, cw) >= 0.45, "deposited barrel wall min %.3f (Z %.2f), chamber wall min %.3f (Z %.2f) >= 0.45 (G-WALL-S deposit limit; lamp band "
     "Z %.2f-%.2f excluded as in CAD)" % (bw, zbw, cw, zcw, N["LAMP_Z"], N["LAMP_Z"] + 0.70))
ctl("NLG-WALLS dep 0.10 groove", min(bw, cw) - 0.10 >= 0.45, "groove 0.10 -> %.3f" % (min(bw, cw) - 0.10))
gate("NLG-COLLAR dep", cwall_y >= 0.45, "deposited yoke collar wall %.3f >= 0.45 (CAD ruled 0.50)" % cwall_y)
ctl("NLG-COLLAR dep 0.10 groove", cwall_y - 0.10 >= 0.45, "-> %.3f" % (cwall_y - 0.10))
fit = (pwmax <= min(chx) + 1e-6) and (plmax <= min(chy) + 1e-6)
gate("NLG-CAP-FIT dep", fit, "cap plug max %.3f x %.3f fits the chamber min %.3f x %.3f (clear %.3f / %.3f per side)" % (
    pwmax, plmax, min(chx), min(chy), (min(chx) - pwmax) / 2, (min(chy) - plmax) / 2))
ctl("NLG-CAP-FIT dep plug +0.20", (pwmax + 0.2 <= min(chx)) and (plmax + 0.2 <= min(chy)), "plug +0.20")
emit("SUMMARY nose deposited: gates FAIL %d, controls broken %d" % tuple(nf))
(OUT / "nose-dep.log").write_text("\n".join(LINES) + "\n")
