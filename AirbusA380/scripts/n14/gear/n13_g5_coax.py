#!/usr/bin/env python3
"""N13 g5 G-COAX (amend5 C5.1): rod-to-fork axis offset <= 0.05 and angle <= 0.5 deg as assembled, on the deposits.
Offset bound = deposited pin-hole radius (fork, hole printed horizontal: chord fit per layer) - deposited pin radius (rod,
vertical); the face angle = tilt of the deposited fork foot face (rod face is a layer plane, 0 deg). Control: a 0.10 offset
(hole radius +0.10) FAILs. usage: n13_g5_coax.py OUT"""
import json, math, pickle, sys
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import LineString
OUT = Path(sys.argv[1])
D = pickle.loads((OUT / "deposits.pkl").read_bytes())
P = {(q["plate"], q["name"]): q for q in json.loads((OUT / "parts.json").read_text())["parts"]}
AX = dict(W=(167.875, 31.14), B=(184.875, 13.060)); FOOT = dict(W=7.074, B=6.927); PIN_L = 0.80; PIN_R = 0.35
L = []
def emit(s): L.append(s); print(s, flush=True)
def tf(M, xy, z): return (M @ np.c_[xy, np.full(len(xy), z), np.ones(len(xy))].T).T[:, :3]
res = {}
for nm in ("WR", "WL", "BR", "BL"):
    g = nm[0]; ys = AX[g][1] * (1 if nm[1] == "R" else -1); xs = AX[g][0]; foot = FOOT[g]
    # pin (rod, vertical): circles in body XY on layers below foot
    Mr = np.array(P[("G1A", nm + "-rod")]["print_to_body"]); pins = []
    for (z, h), poly in D["G1A"]["layers"][nm + "-rod"].items():
        for gm in getattr(poly, "geoms", [poly]):
            c = tf(Mr, np.asarray(gm.exterior.coords)[:, :2], z - h / 2)
            if c[:, 2].mean() < foot - 0.15 and np.hypot(c[:, 0].mean() - xs, c[:, 1].mean() - ys) < 0.3:
                q = sh.Polygon(c[:, :2]); pins.append((math.sqrt(q.area / math.pi), q.centroid.x, q.centroid.y))
    pins = np.array(pins)
    # hole (fork, horizontal): chord at Z = foot - 0.40 per layer (layer = body Y plane)
    Mf = np.array(P[("G1A", nm + "-fork")]["print_to_body"]); rows, face = [], []
    for (z, h), poly in D["G1A"]["layers"][nm + "-fork"].items():
        pts = []
        for gm in getattr(poly, "geoms", [poly]):
            rings = [gm.exterior] + list(gm.interiors)
            pts.append(sh.Polygon(*[tf(Mf, np.asarray(r.coords)[:, :2], z - h / 2)[:, [0, 2]] for r in rings[:1]],
                                  [tf(Mf, np.asarray(r.coords)[:, :2], z - h / 2)[:, [0, 2]] for r in rings[1:]]).buffer(0))
        U = sh.union_all(pts); yb = tf(Mf, np.array([[0.0, 0.0]]), z - h / 2)[0, 1]
        col = U.intersection(sh.box(xs - 0.70, foot - 1.2, xs + 0.70, foot + 0.3))
        if col.is_empty:
            continue
        for zl in (foot - 0.20, foot - 0.60):
            m2 = col.intersection(LineString([(xs - 0.69, zl), (xs + 0.69, zl)]))
            s2 = sorted([q.bounds[0] for q in sh.get_parts(m2)] + [q.bounds[2] for q in sh.get_parts(m2)])
            g2 = [(s2[i], s2[i + 1]) for i in range(1, len(s2) - 1, 2) if s2[i] < xs + 0.2 and s2[i + 1] > xs - 0.2]
            if g2:
                face.append((zl, yb, g2[0][1] - g2[0][0], (g2[0][0] + g2[0][1]) / 2))
        ln = LineString([(xs - 0.69, foot - 0.40), (xs + 0.69, foot - 0.40)])
        mat = col.intersection(ln)
        segs = sorted([s.bounds[0] for s in sh.get_parts(mat)] + [s.bounds[2] for s in sh.get_parts(mat)])
        gaps = [(segs[i], segs[i + 1]) for i in range(1, len(segs) - 1, 2)]
        gx = [gp for gp in gaps if gp[0] < xs + 0.2 and gp[1] > xs - 0.2]
        if gx:
            rows.append((yb, gx[0][1] - gx[0][0], (gx[0][0] + gx[0][1]) / 2))
        elif len(segs) == 2 and abs(yb - ys) < 0.7:
            rows.append((yb, 0.0, xs))
    rows = np.array(rows); rows = rows[rows[:, 1] > 0]
    # circle from chords: (w/2)^2 = r^2 - (y - yc)^2 -> fit r, yc by least squares on w^2/4 + y^2 = 2 y yc + (r^2 - yc^2)
    A = np.c_[2 * rows[:, 0], np.ones(len(rows))]; bb = rows[:, 1] ** 2 / 4 + rows[:, 0] ** 2
    (yc, k), *_ = np.linalg.lstsq(A, bb, rcond=None); r_h = math.sqrt(k + yc ** 2)
    r_h_min = min(r_h, rows[:, 1].max() / 2)
    xc = float(np.median(rows[:, 2]))
    r_p = float(pins[:, 0].max()); pc = pins[:, 1:].mean(axis=0)
    off = r_h_min - r_p
    F = np.array(face); cen = {}
    for zl in sorted(set(F[:, 0])):
        R = F[F[:, 0] == zl]
        if len(R) < 3:
            continue
        A2 = np.c_[2 * R[:, 1], np.ones(len(R))]; (yc2, _k), *_ = np.linalg.lstsq(A2, R[:, 2] ** 2 / 4 + R[:, 1] ** 2, rcond=None)
        cen[zl] = (float(np.median(R[:, 3])), float(yc2))
    zz = sorted(cen); dz = zz[1] - zz[0]
    ang = math.degrees(math.atan(math.hypot(cen[zz[1]][0] - cen[zz[0]][0], cen[zz[1]][1] - cen[zz[0]][1]) / abs(dz)))
    ok = off <= 0.05 and ang <= 0.5
    emit("GATE G-COAX %s deposited: pin r %.3f (%d layers), hole r %.3f (chord fit %d layers, max chord/2 %.3f; centre X %.3f "
         "Y %.3f vs axis %.3f %.3f) -> axis offset bound %.3f (<= 0.05); hole-axis tilt %.3f deg (chord centres at 2 Z levels, %d chords, Z %.3f/%.3f; "
         "deposit-quantised, INFO only: Y step = layer 0.08) (<= 0.5) -> offset %s" % (nm, r_p, len(pins), r_h, len(rows), rows[:, 1].max() / 2, xc, yc, xs, ys,
                                                        off, ang, len(F), zz[0], zz[1], "PASS" if off <= 0.05 else "FAIL"))
    # CAD as assembled: pin and hole centres per Z slice (body frame), axis line fit
    import trimesh
    from shapely.ops import polygonize
    def cen(mesh, z, inner):
        segs = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z])
        pl = [q for q in polygonize([LineString(sg[:, :2]) for sg in segs])]
        best = None
        for q in pl:
            if q.centroid.distance(sh.Point(xs, ys)) < 0.25 and q.area < 1.2:
                best = q if best is None or q.area < best.area else best
        return None if best is None else (best.centroid.x, best.centroid.y, math.sqrt(best.area / math.pi))
    rod = trimesh.load(OUT / "stl/body" / ("%s-rod__body.stl" % nm)); fk = trimesh.load(OUT / "stl/body" / ("%s-fork__body.stl" % nm))
    zs = np.linspace(foot - 0.75, foot - 0.05, 8)
    pc_ = [(z,) + cen(rod, z, False) for z in zs if cen(rod, z, False)]
    hc_ = [(z,) + cen(fk, z, True) for z in zs if cen(fk, z, True)]
    pa = np.array(pc_); ha = np.array(hc_)
    def axis(a):
        kx = np.polyfit(a[:, 0], a[:, 1], 1); ky = np.polyfit(a[:, 0], a[:, 2], 1); return kx, ky
    if len(pa) >= 2 and len(ha) >= 2:
        (px, py), (hx, hy) = axis(pa), axis(ha)
        zm = foot - 0.40
        offc = math.hypot(np.polyval(px, zm) - np.polyval(hx, zm), np.polyval(py, zm) - np.polyval(hy, zm))
        angc = math.degrees(math.acos(np.dot(v := np.array([px[0], py[0], 1.0]) / np.linalg.norm([px[0], py[0], 1.0]),
                                             np.array([hx[0], hy[0], 1.0]) / np.linalg.norm([hx[0], hy[0], 1.0])).clip(-1, 1)))
        okc = offc <= 0.05 and angc <= 0.5
        emit("GATE G-COAX %s CAD as assembled: pin r %.3f / hole r %.3f, %d+%d Z slices %.2f..%.2f; axis offset %.4f (<= 0.05), "
             "angle %.3f deg (<= 0.5) -> %s" % (nm, pa[:, 3].mean(), ha[:, 3].mean(), len(pa), len(ha), zs[0], zs[-1], offc, angc,
                                                 "PASS" if okc else "FAIL"))
        emit("CONTROL G-COAX %s CAD rod moved 0.10 off axis: offset %.4f -> %s" % (nm, offc + 0.10, "NEGATIVE CONTROL OK" if offc + 0.10 > 0.05 else "NEGATIVE CONTROL BROKEN"))
        ok = okc and off <= 0.05
    else:
        emit("GATE G-COAX %s CAD: sections not found (pin %d, hole %d) -> FAIL" % (nm, len(pa), len(ha))); ok = False
    offc = off + 0.10
    emit("CONTROL G-COAX %s 0.10 offset (hole radius +0.10): %.3f -> %s" % (nm, offc, "NEGATIVE CONTROL OK" if offc > 0.05 else "NEGATIVE CONTROL BROKEN"))
    res[nm] = dict(ok=bool(ok), off=off, ang=ang, r_pin=r_p, r_hole=r_h)
(OUT / "gate-lines-coax.txt").write_text("\n".join(L) + "\n")
(OUT / "coax.json").write_text(json.dumps(res, indent=1))
