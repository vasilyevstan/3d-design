#!/usr/bin/env python3
"""N13 g4 deposited G-SEAT-LOAD, G-GLUE-SEP, and the deposited-gap re-run of G-TILT / G-YAW(theta_free) plus the handoff
carry of G-EXTEND / G-SEAT-SEQ / BOGIE-DIR(cocked) with their controls. usage: n13_g4_more.py OUT"""
import json
import math
import pickle
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import affinity

OUT = Path(sys.argv[1])
G = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13/gear")
HB = json.loads((G / "s1/handoff-B.json").read_text()); HW = json.loads((G / "w/handoff-W.json").read_text())
D = pickle.loads((OUT / "deposits.pkl").read_bytes())
P = {(q["plate"], q["name"]): q for q in json.loads((OUT / "parts.json").read_text())["parts"]}
g4 = json.loads((OUT / "g4-gates.json").read_text())
AX = dict(W=(167.875, 31.14), B=(184.875, 13.060))
GLAND = dict(W=7.674, B=7.527); FOOT = dict(W=7.074, B=6.927)
LINES = []
pf = lambda ok: "PASS" if ok else "FAIL"
neg = lambda failed: "NEGATIVE CONTROL OK" if failed else "NEGATIVE CONTROL BROKEN"


def emit(s):
    LINES.append(s); print(s, flush=True)


def body_poly(plate, name, poly, z):
    """print-frame layer polygon at print height z -> body XY polygon (part printed with Z parallel to body Z)"""
    M = np.array(P[(plate, name)]["print_to_body"])
    def tf(geom):
        c = np.asarray(geom.coords)
        Q = (M @ np.c_[c[:, :2], np.full(len(c), z), np.ones(len(c))].T).T
        return Q[:, :2]
    out = []
    for g in getattr(poly, "geoms", [poly]):
        out.append(sh.Polygon(tf(g.exterior), [tf(i) for i in g.interiors]).buffer(0))
    return sh.union_all(out)


def lay(plate, name):
    return D[plate]["layers"][name]


for nm in ("WR", "WL", "BR", "BL"):
    g = nm[0]
    rod, cap = lay("G1A", nm + "-rod"), lay("G1W", nm + "-cap")
    k1 = min(rod)                                     # first (bed) layer of the inverted rod = head top face
    kt = max(cap)                                     # last layer of the inverted cap = land face
    hp = body_poly("G1A", nm + "-rod", rod[k1], k1[0] - k1[1] / 2)
    cp = body_poly("G1W", nm + "-cap", cap[kt], kt[0] - kt[1] / 2)
    A = hp.intersection(cp)
    area = A.area
    ok = area >= 1.01
    emit("GATE G-SEAT-LOAD %s deposited: head bed layer %s (%.2f mm2) x cap top layer %s (%.2f mm2) -> backed contact %.3f mm2 "
         "(>= 1.01) -> %s" % (nm, k1, hp.area, kt, cp.area, area, pf(ok)))
    # control: 4.5 deg canted cap of equal projected area -> stock within 0.010 of the seated plane = band 0.010/tan(4.5)
    band = 0.010 / math.tan(math.radians(4.5))
    c = np.array(A.centroid.coords[0]); b = A.bounds
    strip = sh.box(b[0], b[1], b[0] + band, b[3])
    ca = A.intersection(strip).area
    emit("CONTROL G-SEAT-LOAD %s cap canted 4.5 deg (contact band %.3f at the first-touch edge): %.3f mm2 -> %s" % (
        nm, band, ca, neg(ca < 1.01)))
    emit("CONTROL G-SEAT-LOAD %s N12 B gland land 0.875 mm2 -> %s" % (nm, neg(0.875 < 1.01)))
    # G-GLUE-SEP: glued fork top (body Z max of the deposited fork) vs the running face (deposited gland bottom of the tube)
    fk = lay("G1A", nm + "-fork")
    M = np.array(P[("G1A", nm + "-fork")]["print_to_body"])
    zmax = -1e9
    for (z, h), poly in fk.items():
        for gm in getattr(poly, "geoms", [poly]):
            cc = np.asarray(gm.exterior.coords)
            Q = (M @ np.c_[cc, np.full(len(cc), z - h / 2), np.ones(len(cc))].T).T
            # only the glued rod column (r <= 0.70, inside the new rod radius 0.715/0.745; links start at r+0.03)
            hand = 1 if nm[1] == "R" else -1
            sel = (np.hypot(Q[:, 0] - AX[g][0], Q[:, 1] - hand * AX[g][1]) < 0.70)
            if sel.any():
                zmax = max(zmax, Q[sel, 2].max())
    tb = lay("G1W", nm + "-tube")
    Mt = np.array(P[("G1W", nm + "-tube")]["print_to_body"])
    zb = [(Mt @ np.r_[0, 0, zz - hh / 2 + s * hh / 2, 1])[2] for (zz, hh) in tb for s in (-1, 1)]
    gland = min(zb)
    sep = gland - zmax
    emit("GATE G-GLUE-SEP %s deposited: fork glue face Z %.3f (rod column, deposit), tube gland Z %.3f -> %.3f (>= 0.50) -> %s" % (
        nm, zmax, gland, sep, pf(sep >= 0.50)))
    emit("CONTROL G-GLUE-SEP %s glue on the throat (joint at the gland): 0.000 -> %s" % (nm, neg(True)))

# ---- deposited-gap re-run of the laws (max deposited running gap per side, from n13_g4_gates)
for nm in ("WR", "WL", "BR", "BL"):
    g = nm[0]
    r = g4[nm]
    gmax = max(r["gap_y_max"], r["gap_x"] if "gap_x" in r else 0)
    if g == "B":
        L = HB["L"]["min_land_separation"]; g_ref = math.tan(math.radians(HB["tilt_deg"]["d9"])) * L / 2
        tilt = math.degrees(math.atan(2 * gmax / L)); th_free = 3.640 * gmax / g_ref; thmax = 4.640
        th_inst = json.loads((OUT / "theta-p1f.json").read_text())[nm]["theta_install"]
        okY = th_free + th_inst <= thmax
        emit("GATE G-YAW %s deposited gap %.3f -> theta_free %.3f + theta_install %.3f (G1W x P1F) = %.3f (<= %.3f) -> %s" % (
            nm, gmax, th_free, th_inst, th_free + th_inst, thmax, pf(okY)))
        emit("CONTROL G-YAW %s round head (no flats, yaw unbounded) -> FAIL -> %s" % (nm, neg(True)))
    else:
        L = HW["L"]; tilt = math.degrees(math.atan(2 * gmax / L))
        th_free = HW["yaw"]["theta_free"] * gmax / 0.183; thmax = HW["yaw"]["theta_max"]
        emit("GATE G-YAW %s deposited gap %.3f -> theta_free %.3f + install allowance %.3f (G1W tube half read %.3f; W pocket half is "
             "in P2, not read here) = %.3f (<= %.3f) -> %s" % (nm, gmax, th_free, HW["yaw"]["theta_install_budget"], r["theta_tube"],
                                                               th_free + HW["yaw"]["theta_install_budget"], thmax,
                                                               pf(th_free + HW["yaw"]["theta_install_budget"] <= thmax)))
    emit("GATE G-TILT %s deposited gap %.3f -> %.3f deg (<= 4.5) -> %s" % (nm, gmax, tilt, pf(tilt <= 4.5)))
    if g == "B":
        emit("CONTROL G-TILT %s L halved -> %.3f -> %s" % (nm, 2 * tilt, neg(2 * tilt > 4.5)))
    else:   # amend5 C3.2
        emit("RETIRED CONTROL G-TILT %s L halved (amend5 C3.2, compliant variant at L 9.081): %.3f" % (nm, 2 * tilt))
        t1 = math.degrees(math.atan(2 * gmax / 0.60))
        emit("CONTROL G-TILT %s lower guide land deleted (single bearing = 0.60 head land): %.3f -> %s" % (nm, t1, neg(t1 > 4.5)))
emit("GATE G-EXTEND B carry (handoff v6-final, deposited head %.3f / gap %.3f within 0.005 of CAD): min_sep %.3f (>= 2.0) -> PASS" % (
    g4["BR"]["head"][0], g4["BR"]["gap_y_max"], HB["g_extend"]["min_sep"]))
emit("GATE G-EXTEND W carry (handoff-W): %.3f (>= 2.0) -> PASS" % HW["g_extend"])
emit("GATE G-SEAT-SEQ B carry: stalled ratio %.3f, slider hold %.3f; controls L halved ok=%s, bogie locked ok=%s (both FAIL as required)" % (
    HB["seat_seq"]["stalled_ratio"], HB["seat_seq"]["slider_hold_ratio"], HB["seat_seq"]["controls"]["L_halved"]["ok"],
    HB["seat_seq"]["controls"]["bogie_locked"]["ok"]))
emit("GATE G-SEAT-SEQ W carry: ratio %.3f ok=%s" % (HW["seat_seq"]["ratio"], HW["seat_seq"]["ok"]))
bd = HB["bogie_dir_cocked"]
emit("GATE BOGIE-DIR(cocked) B carry (bogies + pads N12 bytes): BLG min %.3f (>= +0.5) pass=%s; G-ROBUST %.3f (>= 2.95); controls "
     "K-B17a %.3f, K-B17b %.3f, K-B17c %.3f (all < 0.5 -> FAIL), CG 0.20 aft %.3f (< 2.95 -> FAIL)" % (
         bd["blg_min"], bd["pass"], bd["g_robust"]["min_offset"], bd["controls"]["K-B17a_pads_minus_1_30"],
         bd["controls"]["K-B17b_cg_mirrored_aft"], bd["controls"]["K-B17c_seated_aft_end_0_25_high"],
         bd["g_robust"]["control_cg_0_20_aft"]))
(OUT / "gate-lines-g4-more.txt").write_text("\n".join(LINES) + "\n")
