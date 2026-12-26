#!/usr/bin/env python3
"""N13 g8 C15: G-JOINT-VIS (3D + owner-camera px), G-STOP with the joint angle, W BOGIE-DIR WLG band, G-PIN press-fit
interference, controls K-C15a/b (and K-C15c for W). Angle/offset = g7 C12 read (coax-g7.json), worst sign.
usage: n13_g8_joint.py OUT G8DIR"""
import json, math, pickle, re, sys
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import LineString
OUT, G8 = Path(sys.argv[1]), Path(sys.argv[2])
R13 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13")
CAM = json.loads((R13 / "critic/owner_n13_cam.json").read_text()); LM = json.loads((R13 / "critic/lm3d_stand_exact.json").read_text())
C = np.array(CAM["C"]); Mc = np.array(CAM["cam_world_matrix"]); FWD = -Mc[:3, 2]; F = CAM["f_px"]
X7 = json.loads((OUT / "coax-g7.json").read_text())
D = pickle.loads((OUT / "deposits.pkl").read_bytes())
P = {(q["plate"], q["name"]): q for q in json.loads((OUT / "parts.json").read_text())["parts"]}
AX = dict(W=(167.875, 31.14), B=(184.875, 13.060)); FOOT = dict(W=7.074, B=6.927); EYE = dict(W=(169.975, 3.50), B=(186.355, 3.50))
STOP = dict(W=18.5, B=12.0)
piv = (OUT / "pivot/pivot12.out").read_text()
L = []
def emit(s): L.append(s); print(s, flush=True)
def neg(f): return "NEGATIVE CONTROL OK" if f else "NEGATIVE CONTROL BROKEN"
def px_of(nm, d):
    hubs = [k for k in LM if k.startswith(("wl_" if nm[0] == "W" else "bl_")) and k.endswith("hub")]
    out = []
    for k in hubs:
        p = np.array(LM[k]); p[1] = abs(p[1]) * (1 if nm[1] == "R" else -1)
        out.append(F * d / float((p - C) @ FWD))
    return max(out)
def tf(M, xy, z): return (M @ np.c_[xy, np.full(len(xy), z), np.ones(len(xy))].T).T[:, :3]
def pin_fit(nm):
    g = nm[0]; xs = AX[g][0]; sgn = 1 if nm[1] == "R" else -1; ys = AX[g][1] * sgn; foot = FOOT[g]
    Mf = np.array(P[("G1A", nm + "-fork")]["print_to_body"]); lay = []
    for (z, h), poly in sorted(D["G1A"]["layers"][nm + "-fork"].items()):
        U = sh.union_all([sh.Polygon(tf(Mf, np.asarray(gm.exterior.coords)[:, :2], z - h / 2)[:, [0, 2]],
                                     [tf(Mf, np.asarray(i.coords)[:, :2], z - h / 2)[:, [0, 2]] for i in gm.interiors]).buffer(0)
                          for gm in getattr(poly, "geoms", [poly])])
        y0 = tf(Mf, np.array([[0.0, 0.0]]), z - h)[0, 1]; y1 = tf(Mf, np.array([[0.0, 0.0]]), z)[0, 1]
        lay.append((min(y0, y1), max(y0, y1), U))
    ybed = lay[0][0] if sgn > 0 else lay[0][1]
    regs = []
    for zz in np.linspace(foot - 0.75, foot - 0.05, 8):
        mat = []
        for (ya, yb_, U) in lay:
            m = U.intersection(LineString([(xs - 1.2, zz), (xs + 1.2, zz)]))
            mat += [sh.box(q.bounds[0], ya, q.bounds[2], yb_) for q in sh.get_parts(m) if not q.is_empty and q.length > 1e-6]
        win = sh.box(xs - 1.2, min(ybed, ybed + 1.4 * sgn), xs + 1.2, max(ybed, ybed + 1.4 * sgn))
        air = sh.box(xs - 1.2, ybed - 1.4, xs + 1.2, ybed) if sgn > 0 else sh.box(xs - 1.2, ybed, xs + 1.2, ybed + 1.4)
        regs.append(win.difference(sh.union_all(mat)).union(air))
    def fits(r):
        inter = None
        for reg in regs:
            u = sh.union_all([q for q in sh.get_parts(reg.buffer(-r, quad_segs=32)) if q.distance(sh.Point(xs, ys)) < 0.25] or [sh.Polygon()])
            inter = u if inter is None else inter.intersection(u)
        return inter is not None and not inter.is_empty
    lo, hi = 0.0, 0.5
    for _ in range(22):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if fits(mid) else (lo, mid)
    return lo
res = {}
for nm in ("WR", "WL", "BR", "BL"):
    g = nm[0]; r7 = X7[nm]; th = abs(r7["axis"]["th_in"]) if abs(r7["axis"]["th_in"]) >= abs(r7["axis"]["ang"]) else r7["axis"]["ang"]
    th = max(abs(r7["axis"]["ang"]), th); off = r7["axis"]["off"]
    de = FOOT[g] - EYE[g][1]; lever = math.hypot(EYE[g][0] - AX[g][0], de)
    d3 = de * math.sin(math.radians(th)) + off; px = px_of(nm, d3)
    ok_vis = d3 <= 0.10 and px <= 0.5
    emit("GATE G-JOINT-VIS %s: theta %.3f deg (g7 C12, worst sign), offset %.4f, d_eye %.3f (glue plane -> eye axis; 3D lever %.3f INFO) -> "
         "axle move %.4f mm (<= 0.10), owner camera %.3f px (<= 0.5; f %.0f px, nearest hub depth) -> %s" % (
             nm, th, off, de, lever, d3, px, F, "PASS" if ok_vis else "FAIL"))
    tc = math.degrees(math.asin(0.20 / de)); dA = de * math.sin(math.radians(tc)) + off
    emit("CONTROL G-JOINT-VIS %s K-C15a theta asin(0.20/d_eye) = %.3f deg: %.4f mm, %.3f px -> %s" % (nm, tc, dA, px_of(nm, dA), neg(not (dA <= 0.10 and px_of(nm, dA) <= 0.5))))
    dB = de * math.sin(math.radians(th)) + 0.15
    emit("CONTROL G-JOINT-VIS %s K-C15b 0.15 lateral offset: %.4f mm, %.3f px -> %s" % (nm, dB, px_of(nm, dB), neg(not (dB <= 0.10 and px_of(nm, dB) <= 0.5))))
    m = re.search(r"GATE G-STOP %s PASS hang seat ([\d.]+) deg body.*?sector -30\.\.\+30 hang ([\d.]+)\.\.([\d.]+)" % nm, piv)
    hs, s0, s1 = map(float, m.groups()); lo_, hi_ = STOP[g] - 1.0, STOP[g] + 1.0
    w = (hs - th, hs + th); ok_stop = lo_ <= w[0] and w[1] <= hi_
    emit("GATE G-JOINT-FN G-STOP %s: deposited hang seat %.2f (sector %.2f..%.2f) with the fork %+-.3f deg in the hang plane (stop pads ride on the "
         "fork) -> %.2f..%.2f (ruled %.1f +-1.0 = %.1f..%.1f) -> %s" % (nm, hs, s0, s1, th, *w, STOP[g], lo_, hi_, "PASS" if ok_stop else "FAIL"))
    if g == "W":
        c3 = (hs - 3.0, hs + 3.0)
        emit("CONTROL G-JOINT-FN G-STOP %s K-C15c fork pitched 3.0 deg: %.2f..%.2f -> %s" % (nm, *c3, neg(not (lo_ <= c3[0] and c3[1] <= hi_))))
    rp = pin_fit(nm); rpin = r7["r_pin"]; itf = rpin - rp
    ok_pin = itf <= 0.03
    emit("GATE G-PIN %s: deposited pin r %.3f (rod vertical layer fit) vs largest straight pin through the socket's narrowest deposited "
         "section over 8 Z levels r %.3f -> radial %s %.3f (interference <= 0.03) -> %s" % (
             nm, rpin, rp, "interference" if itf > 0 else "clearance", abs(itf), "PASS" if ok_pin else "FAIL"))
    emit("CONTROL G-PIN %s pin r +0.05: interference %.3f -> %s" % (nm, itf + 0.05, neg(itf + 0.05 > 0.03)))
    res[nm] = dict(theta=th, off=off, d_eye=de, axle=d3, px=px, vis=ok_vis, stop=w, stop_ok=ok_stop, pin_r=rpin, sock_r=rp, interf=itf, pin_ok=ok_pin)
(G8 / "gate-lines-g8.txt").write_text("\n".join(L) + "\n"); (G8 / "g8.json").write_text(json.dumps(res, indent=1, default=float))
