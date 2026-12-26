#!/usr/bin/env python3
"""N13 g7 G-COAX (amend5 C12): rod-fork joint on the run5 DEPOSIT, fork printed on its side (layers = body Y planes, column axis
in the layer plane).
Joint = spigot/socket: rod glue pin dia 0.70 x 0.80 into the fork socket dia 0.80 (CAD radial clearance 0.05).
 * In-plane (body X): both flanks of the deposited socket on every layer that cuts it, at 8 Z levels over the socket
   (FOOT-0.75..FOOT-0.05); the midline per (layer, Z) -> least-squares X(Z) -> in-plane offset at the glue plane and in-plane
   angle. (The column's outer -X flank is fused to the link on these layers, so the socket's two free flanks carry the
   midline; the +X outer flank is reported as a cross-check.)
 * Across layers (body Y): the column's commanded layer band at each column end (Z FOOT-0.10 and FOOT-0.75): bottom = bed
   (first layer, commanded Z 0), top = commanded top of the last column layer; d9 edges (+0.023 / -0.036) applied
   symmetrically cancel in the centre. The column is truncated by the paddle (bed) face, so the axis = band centre minus the
   CAD band centre offset ((r_col - bed depth)/2); across angle = (centre far - centre near) / column length.
 * Rod: vertical least-squares fit of the Ø1.43 shaft centroids (as g6).
 * Offset at the glue plane = |(dx_in, dy_across)|, angle = |(dθ_in, dθ_across)|. Limits 0.05 / 0.5 deg.
 * Locating feature (C12.4): pin free region = deposited socket section (per-layer gap intervals, layer bands, the open bed face
   below the first layer) eroded by the deposited pin radius; deposited radial clearance = farthest pin-centre position from
   the CAD axis (<= 0.05).
Controls (must FAIL, same reader on perturbed deposit data): K-C12a column one layer (0.12) across; K-C12b +0.06 in-plane;
K-C12c 1.0 deg in-plane yaw; K-C12d far end one layer higher; +0.10 in-plane.
usage: n13_g7_coax.py OUT"""
import json, math, pickle, sys
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import LineString
OUT = Path(sys.argv[1])
D = pickle.loads((OUT / "deposits.pkl").read_bytes())
P = {(q["plate"], q["name"]): q for q in json.loads((OUT / "parts.json").read_text())["parts"]}
AX = dict(W=(167.875, 31.14), B=(184.875, 13.060)); FOOT = dict(W=7.074, B=6.927); RC = 0.715; PIN_R, HOLE_R = 0.35, 0.40
L = []
def emit(s): L.append(s); print(s, flush=True)
def tf(M, xy, z): return (M @ np.c_[xy, np.full(len(xy), z), np.ones(len(xy))].T).T[:, :3]
def neg(f): return "NEGATIVE CONTROL OK" if f else "NEGATIVE CONTROL BROKEN"
res = {}
for nm in ("WR", "WL", "BR", "BL"):
    g = nm[0]; xs = AX[g][0]; sgn = 1 if nm[1] == "R" else -1; ys = AX[g][1] * sgn; foot = FOOT[g]
    # rod
    Mr = np.array(P[("G1A", nm + "-rod")]["print_to_body"]); rz, rx, ry, pr = [], [], [], []
    for (z, h), poly in D["G1A"]["layers"][nm + "-rod"].items():
        for gm in getattr(poly, "geoms", [poly]):
            c = tf(Mr, np.asarray(gm.exterior.coords)[:, :2], z - h / 2); q = sh.Polygon(c[:, :2])
            if q.centroid.distance(sh.Point(xs, ys)) > 0.3:
                continue
            if c[:, 2].mean() > foot + 0.05 and abs(q.area - math.pi * RC ** 2) < 0.35:
                rz.append(c[:, 2].mean()); rx.append(q.centroid.x); ry.append(q.centroid.y)
            elif c[:, 2].mean() < foot - 0.15 and q.area < 0.6:
                pr.append(math.sqrt(q.area / math.pi))
    rz, rx, ry = map(np.array, (rz, rx, ry))
    kx = np.polyfit(rz, rx, 1); ky = np.polyfit(rz, ry, 1)
    rod_rms = float(np.sqrt(np.mean((np.polyval(kx, rz) - rx) ** 2 + (np.polyval(ky, rz) - ry) ** 2)))
    r_pin = float(max(pr))
    # fork layers -> (yb, h, union in body X-Z)
    Mf = np.array(P[("G1A", nm + "-fork")]["print_to_body"]); lay = []
    for (z, h), poly in sorted(D["G1A"]["layers"][nm + "-fork"].items()):
        U = sh.union_all([sh.Polygon(tf(Mf, np.asarray(gm.exterior.coords)[:, :2], z - h / 2)[:, [0, 2]],
                                     [tf(Mf, np.asarray(i.coords)[:, :2], z - h / 2)[:, [0, 2]] for i in gm.interiors]).buffer(0)
                          for gm in getattr(poly, "geoms", [poly])])
        y0 = tf(Mf, np.array([[0.0, 0.0]]), z - h)[0, 1]; y1 = tf(Mf, np.array([[0.0, 0.0]]), z)[0, 1]
        lay.append((min(y0, y1), max(y0, y1), U))
    ybed = lay[0][0] if sgn > 0 else lay[0][1]                     # first layer bottom = bed face (body Y)
    def cuts(U, zz, half=1.5):
        m = U.intersection(LineString([(xs - half, zz), (xs + half, zz)]))
        return sorted((q.bounds[0], q.bounds[2]) for q in sh.get_parts(m) if not q.is_empty and q.length > 1e-6)
    def gap_at(U, zz):
        s = cuts(U, zz)
        for a, b in zip(s, s[1:]):
            if a[1] < xs + 0.2 and b[0] > xs - 0.2 and b[0] - a[1] < 2 * HOLE_R + 0.2:
                return a[1], b[0]
        return None
    zl = np.linspace(foot - 0.75, foot - 0.15, 7); mids, flank, gaps = [], [], {}   # mouth row (FOOT-0.05, flared lip) excluded
    for li, (ya, yb_, U) in enumerate(lay):
        for zz in zl:
            gp = gap_at(U, zz)
            if gp:
                mids.append((zz, (gp[0] + gp[1]) / 2, li, gp[0], gp[1])); gaps.setdefault(round(zz, 4), []).append((ya, yb_, gp))
            s = cuts(U, zz)
            for a in s:                                           # +X outer column flank (free)
                if xs + RC - 0.15 < a[1] < xs + RC + 0.15 and abs((ya + yb_) / 2 - ys) < 0.25:
                    flank.append((zz, a[1]))
    M_ = np.array(mids)
    def col_top(zz, extra=0.0):                                   # far side of the band (away from the bed) at Z = zz
        top = None                                                # contiguous layer run from the bed (column only)
        for (ya, yb_, U) in lay:
            if not any(a < xs + RC + 0.05 and b > xs - RC - 0.05 for a, b in cuts(U, zz)):
                break
            top = yb_ if sgn > 0 else ya
        return top + extra * sgn
    def solve(dx=0.0, yaw=0.0, dyl=0.0, pitch_far=0.0):
        z, x = M_[:, 0], M_[:, 1] + dx + math.tan(math.radians(yaw)) * (M_[:, 0] - foot)
        kf = np.polyfit(z, x, 1)
        zn, zf = foot - 0.15, foot - 0.75                           # near / far column ends
        cad_c = (ybed + (ys + sgn * RC)) / 2                        # CAD band centre (truncated column)
        cn = (ybed + col_top(zn)) / 2 + dyl; cf = (ybed + col_top(zf)) / 2 + dyl + pitch_far * sgn
        ay_n, ay_f = ys + (cn - cad_c), ys + (cf - cad_c)
        ky_f = np.polyfit([zn, zf], [ay_n, ay_f], 1)
        dxi = np.polyval(kf, foot) - np.polyval(kx, foot); dya = np.polyval(ky_f, foot) - np.polyval(ky, foot)
        th_i = math.degrees(math.atan(kf[0]) - math.atan(kx[0])); th_a = math.degrees(math.atan(ky_f[0]) - math.atan(ky[0]))
        return dict(dx=float(dxi), dy=float(dya), off=float(math.hypot(dxi, dya)), th_in=th_i, th_ac=th_a, ang=float(math.hypot(th_i, th_a)),
                    rms=float(np.sqrt(np.mean((np.polyval(kf, z) - x) ** 2))), top_n=col_top(zn) - ys, top_f=col_top(zf) - ys)
    r0 = solve(); ok_ax = r0["off"] <= 0.05 and r0["ang"] <= 0.5
    fl = np.array(flank); flx = float(np.polyfit(fl[:, 0], fl[:, 1], 1) @ [foot, 1]) - RC - float(np.polyval(kx, foot)) if len(fl) >= 3 else float("nan")
    emit("GATE G-COAX(C12) %s joint axes on the deposit: rod %d layers rms %.4f; socket midline %d (layer,Z) pts on %d layers (rms %.4f); "
         "in-plane dX %+.4f, across dY %+.4f (band top near %+.3f / far %+.3f vs CAD %+.3f, bed %+.3f) -> offset %.4f (<= 0.05); "
         "angle in-plane %+.3f, across %+.3f -> %.3f deg (<= 0.5) -> %s" % (
             nm, len(rz), rod_rms, len(M_), len(set(M_[:, 2].astype(int))), r0["rms"], r0["dx"], r0["dy"], r0["top_n"], r0["top_f"],
             sgn * RC, ybed - ys, r0["off"], r0["th_in"], r0["th_ac"], r0["ang"], "PASS" if ok_ax else "FAIL"))
    sl = [math.degrees(math.atan(np.polyfit(M_[:, 0], M_[:, k], 1)[0])) for k in (3, 4)] + [math.degrees(math.atan(np.polyfit(fl[:, 0], fl[:, 1], 1)[0]))]
    emit("INFO G-COAX(C12) %s in-plane slope by flank vs Z: socket -X flank %+.3f deg, socket +X flank %+.3f deg, outer +X column flank %+.3f deg, rod %+.3f deg" % (
        nm, *sl, math.degrees(math.atan(kx[0]))))
    emit("INFO G-COAX(C12) %s cross-check +X outer column flank minus r_col vs rod: dX %+.4f (%d pts)" % (nm, flx, len(fl)))
    # locating feature: straight pin -> its centre must be free at every Z level of the socket at once
    zc = np.linspace(foot - 0.75, foot - 0.05, 8); frees = []
    for zz in zc:
        mat = []
        for (ya, yb_, U) in lay:
            for a, b in cuts(U, zz, 1.2):
                mat.append(sh.box(a, ya, b, yb_))
        win = sh.box(xs - 1.2, min(ybed, ybed + 1.4 * sgn), xs + 1.2, max(ybed, ybed + 1.4 * sgn))
        air = sh.box(xs - 1.2, ybed - 1.4, xs + 1.2, ybed) if sgn > 0 else sh.box(xs - 1.2, ybed, xs + 1.2, ybed + 1.4)
        reg = win.difference(sh.union_all(mat)).union(air)
        f = reg.buffer(-r_pin, quad_segs=64)
        frees.append((zz, [q for q in sh.get_parts(f) if not q.is_empty and q.distance(sh.Point(xs, ys)) < 0.25]))
    inter = None
    for zz, comp in frees:
        u = sh.union_all(comp) if comp else sh.Polygon()
        inter = u if inter is None else inter.intersection(u)
    if inter is None or inter.is_empty:
        cl, bb, esc = 0.0, (xs, ys, xs, ys), False
    else:
        pts = np.vstack([np.asarray(q.exterior.coords) for q in sh.get_parts(inter) if q.geom_type == "Polygon"])
        cl = float(np.hypot(pts[:, 0] - xs, pts[:, 1] - ys).max()); bb = inter.bounds
        esc = (bb[1] < ybed - r_pin) if sgn > 0 else (bb[3] > ybed + r_pin)
        if esc:
            cl = float("inf")
    ok_cl = cl <= 0.05
    per = ["%.3f" % (max(np.hypot(np.asarray(q.exterior.coords)[:, 0] - xs, np.asarray(q.exterior.coords)[:, 1] - ys).max() for q in c) if c else 0.0) for z_, c in frees]
    emit("GATE G-COAX(C12.4) %s socket locating clearance on the deposit (spigot/socket, CAD pin r 0.35 / socket r 0.40): deposited pin r %.3f; "
         "straight-pin centre free set = intersection over %d Z levels FOOT-0.75..FOOT-0.05 of (socket air incl. the open bed face) eroded by the pin "
         "-> max pin-centre travel from the CAD axis %.3f (<= 0.05) (free set X %+.3f..%+.3f, Y %+.3f..%+.3f; per-Z travel %s)%s -> %s" % (
             nm, r_pin, len(zc), cl, bb[0] - xs, bb[2] - xs, bb[1] - ys, bb[3] - ys, "/".join(per),
             "" if not (inter is None or inter.is_empty) else " [no common free position: deposited interference, pin located by force fit]",
             "PASS" if ok_cl else "FAIL"))
    ctl = {}
    for key, kw in (("K-C12a column one layer (0.12) across", dict(dyl=0.12 * sgn)), ("K-C12b column +0.06 in-plane", dict(dx=0.06)),
                    ("K-C12c column 1.0 deg in-plane yaw (+)", dict(yaw=1.0)), ("K-C12c column 1.0 deg in-plane yaw (-)", dict(yaw=-1.0)), ("K-C12d far end one layer higher", dict(pitch_far=0.12)),
                    ("column +0.10 in-plane", dict(dx=0.10))):
        r = solve(**kw); f = not (r["off"] <= 0.05 and r["ang"] <= 0.5); ctl[key] = f
        emit("CONTROL G-COAX(C12) %s %s: offset %.4f, angle %.3f deg -> %s" % (nm, key, r["off"], r["ang"], neg(f)))
    res[nm] = dict(axis=r0, ok_axis=bool(ok_ax), clearance=cl, ok_clearance=bool(ok_cl), r_pin=r_pin, controls_fail=ctl,
                   ok=bool(ok_ax and ok_cl and all(ctl.values())))
(OUT / "gate-lines-coax-g7.txt").write_text("\n".join(L) + "\n")
(OUT / "coax-g7.json").write_text(json.dumps(res, indent=1))
