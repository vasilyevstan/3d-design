#!/usr/bin/env python3
"""N13 g6 G-COAX reader (amend5 C9): least-squares axes on the DEPOSIT.
Rod (printed axis-vertical): perimeter centroid of the Ø1.43 shaft section on every rod layer from the glue plane up (exposed
section) -> 3D line fit. Fork (printed on its side, layers = body Y planes): on every layer that cuts the Ø1.43 rod column
(Z FOOT-1.10..FOOT-0.05), the column's outer edges at 8 Z levels -> X centre per Z (midline) and Y centre per Z by a
least-squares circle-chord fit across layers ((w/2)^2 = r^2 - (y-yc)^2) -> 3D line fit. >= 10 layers per part required.
Offset = distance between the two lines at the glue plane (Z = FOOT); angle between them. Limits 0.05 / 0.5 deg.
Plants (must FAIL): fork axis +0.10 and +0.06 offset, rod axis tilted 1.0 deg about its glue-plane point.
usage: n13_g6_coax.py OUT"""
import json, math, pickle, sys
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import LineString
OUT = Path(sys.argv[1])
D = pickle.loads((OUT / "deposits.pkl").read_bytes())
P = {(q["plate"], q["name"]): q for q in json.loads((OUT / "parts.json").read_text())["parts"]}
AX = dict(W=(167.875, 31.14), B=(184.875, 13.060)); FOOT = dict(W=7.074, B=6.927); RC = 0.715
L = []
def emit(s): L.append(s); print(s, flush=True)
def tf(M, xy, z): return (M @ np.c_[xy, np.full(len(xy), z), np.ones(len(xy))].T).T[:, :3]
def neg(f): return "NEGATIVE CONTROL OK" if f else "NEGATIVE CONTROL BROKEN"
def line_fit(z, x, y):
    kx = np.polyfit(z, x, 1); ky = np.polyfit(z, y, 1)
    return kx, ky, float(np.sqrt(np.mean((np.polyval(kx, z) - x) ** 2 + (np.polyval(ky, z) - y) ** 2)))
def at(k, z): return np.array([np.polyval(k[0], z), np.polyval(k[1], z)])
def dirv(k): v = np.array([k[0][0], k[1][0], 1.0]); return v / np.linalg.norm(v)
def judge(kr, kf, foot):
    off = float(np.linalg.norm(at(kr, foot) - at(kf, foot)))
    ang = math.degrees(math.acos(float(np.clip(np.dot(dirv(kr), dirv(kf)), -1, 1))))
    return off, ang
res = {}
for plate in ("G1A", "P0A"):
    for nm in ("WR", "WL", "BR", "BL"):
        if (plate, nm + "-rod") not in P and (plate, nm + "-fork") not in P:
            continue
        g = nm[0]; xs = AX[g][0]; ys = AX[g][1] * (1 if nm[1] == "R" else -1); foot = FOOT[g]
        rodk = (plate, nm + "-rod") if (plate, nm + "-rod") in P else ("G1A", nm + "-rod")
        Mr = np.array(P[rodk]["print_to_body"]); rz, rx, ry = [], [], []
        for (z, h), poly in D[rodk[0]]["layers"][nm + "-rod"].items():
            for gm in getattr(poly, "geoms", [poly]):
                c = tf(Mr, np.asarray(gm.exterior.coords)[:, :2], z - h / 2)
                q = sh.Polygon(c[:, :2])
                if c[:, 2].mean() > foot + 0.05 and abs(q.area - math.pi * RC ** 2) < 0.35 and q.centroid.distance(sh.Point(xs, ys)) < 0.3:
                    rz.append(c[:, 2].mean()); rx.append(q.centroid.x); ry.append(q.centroid.y)
        rz, rx, ry = map(np.array, (rz, rx, ry))
        kr = line_fit(rz, rx, ry)
        fk = (plate, nm + "-fork") if (plate, nm + "-fork") in P else ("G1A", nm + "-fork")
        Mf = np.array(P[fk]["print_to_body"]); zl = np.linspace(foot - 1.10, foot - 0.05, 8); rows = {z: [] for z in zl}; nl = 0
        for (z, h), poly in D[fk[0]]["layers"][nm + "-fork"].items():
            pts = []
            for gm in getattr(poly, "geoms", [poly]):
                ext = tf(Mf, np.asarray(gm.exterior.coords)[:, :2], z - h / 2)
                pts.append(sh.Polygon(ext[:, [0, 2]]).buffer(0))
            U = sh.union_all(pts); yb = tf(Mf, np.array([[0.0, 0.0]]), z - h / 2)[0, 1]
            if abs(yb - ys) > RC + 0.1:
                continue
            col = U.intersection(sh.box(xs - RC - 0.15, foot - 1.2, xs + RC + 0.15, foot))
            hit = False
            lo_w, hi_w = xs - RC - 0.15, xs + RC + 0.15
            for zz in zl:
                m = col.intersection(LineString([(lo_w, zz), (hi_w, zz)]))
                if m.is_empty:
                    continue
                b = m.bounds
                for xe in (b[0], b[2]):              # free column edges only (an edge at the window bound is fused to a link)
                    if lo_w + 0.02 < xe < hi_w - 0.02:
                        rows[zz].append((xe, yb)); hit = True
            nl += hit
        if __import__("os").environ.get("DBG"): print(nm, plate, {round(k, 2): len(v) for k, v in rows.items()}, nl)
        fz, fx, fy, nlay = [], [], [], []
        for zz, R in rows.items():                      # Kasa least-squares circle through the free edge points of all layers
            R = np.array(R)
            if len(R) < 5 or len(set(np.round(R[:, 1], 3))) < 4:
                continue
            A = np.c_[2 * R[:, 0], 2 * R[:, 1], np.ones(len(R))]
            (cx, cy, c0), *_ = np.linalg.lstsq(A, (R ** 2).sum(1), rcond=None)
            fz.append(zz); fx.append(float(cx)); fy.append(float(cy)); nlay.append(len(set(np.round(R[:, 1], 3))))
        fz, fx, fy = map(np.array, (fz, fx, fy))
        kf = line_fit(fz, fx, fy)
        nr, nf = len(rz), min(nlay) if nlay else 0
        rr_ = [math.sqrt(max(0.0, 0.0)) for _ in fz]
        enough = nr >= 10 and nf >= 10
        off, ang = judge(kr[:2], kf[:2], foot)
        cb = json.loads((OUT / "coax.json").read_text())[nm]["off"] if not enough else None   # n13_g5_coax.py chord bound
        ok = (off <= 0.05 and ang <= 0.5) if enough else (cb <= 0.05)
        emit("GATE G-COAX %s %s deposited LSQ axes: rod %d layers (Z %.2f..%.2f, rms %.4f), fork column %d layers (min per Z) x %d Z levels, Kasa circle on free edges "
             "(rms %.4f); at glue plane Z %.3f rod (%.4f, %.4f) fork (%.4f, %.4f) -> offset %.4f (<= 0.05), angle %.3f deg (<= 0.5)%s -> %s" % (
                 plate, nm, nr, rz.min(), rz.max(), kr[2], nf, len(fz), kf[2], foot, *at(kr, foot), *at(kf, foot), off, ang,
                 "" if enough else " [fork column < 10 layers (C9): LSQ values INFO; gate = chord bound %.3f (<= 0.05)]" % cb, "PASS" if ok else "FAIL"))
        for d in (0.10, 0.06):
            kfp = (np.array(kf[0]) + np.array([0, d]), kf[1])
            o2, a2 = judge(kr[:2], kfp, foot)
            emit("CONTROL G-COAX %s %s fork axis planted +%.2f offset: %.4f / %.3f deg -> %s" % (plate, nm, d, o2, a2, neg(not (o2 <= 0.05 and a2 <= 0.5))))
        t = math.tan(math.radians(1.0)); p0 = at(kr, foot)
        krt = (np.array([kr[0][0] + t, p0[0] - (kr[0][0] + t) * foot]), kr[1])
        o3, a3 = judge(krt, kf[:2], foot)
        emit("CONTROL G-COAX %s %s rod axis planted 1.0 deg tilt about its glue-plane point: %.4f / %.3f deg -> %s" % (plate, nm, o3, a3, neg(not (o3 <= 0.05 and a3 <= 0.5))))
        res["%s:%s" % (plate, nm)] = dict(ok=bool(ok), chord_bound=cb, off=off, ang=ang, rod_layers=nr, fork_layers=nf)
(OUT / "gate-lines-coax-g6.txt").write_text("\n".join(L) + "\n")
(OUT / "coax-g6.json").write_text(json.dumps(res, indent=1))
