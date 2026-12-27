"""N10 G1 r7 tyre-shoulder check on all 22 tyres (8 WLG, 12 BLG, 2 NLG): CAD mesh and deposited paths.

usage: m7_tyres.py ROUND [--json OUT.json] [--label L] [--expect-round]
Mesh: each tyre is a component of the print-frame charcoal STL (outer face on the bed, axis vertical). The revolved
profile rings (r > hub) give the outer radius (max r), the width (z extent) and both shoulder radii (circle fit to the
arc rings of each shoulder; square shoulder -> no arc rings -> radius 0).
Deposits: each layer (all tools, ROUND/deposits.pkl, part print frame) clipped to a 3.9 disc about the tyre centre;
median exterior radius over 72 rays; tread radius = median over the tread layers; shoulder radius = least-squares fit
of the round-shoulder section r(zs) = Rt - p + sqrt(p^2 - (p - d)^2) (d = depth from the face, zs = layer mid) to the
shoulder layers, with the CAD width; deposited width = top of the last tyre layer (0.2 + 0.12 k layer grid).
Spec (r7 brief): shoulder radius 0.6-0.8 on every tyre, outer radius and width unchanged (main R 3.50 W 2.65,
nose R 3.175 W 2.275). With --expect-round exit 1 unless all 22 meet it; without, just report.
"""
import json
import math
import pickle
import sys
from pathlib import Path

import numpy as np
import shapely as sh
import trimesh
from shapely.geometry import LineString, Point

out = Path(sys.argv[1]).resolve()
args = sys.argv[2:]
jout = Path(args[args.index("--json") + 1]) if "--json" in args else None
label = args[args.index("--label") + 1] if "--label" in args else out.name
expect = "--expect-round" in args
NOM = {"main": dict(R=3.50, W=2.65), "nose": dict(R=3.175, W=2.275)}
PARTS = ["%s-bogie-%s" % (g, h) for g in ("WR", "WL", "BR", "BL") for h in ("A", "B")] + ["N-wheel-L", "N-wheel-R"]
D = pickle.loads((out / "deposits.pkl").read_bytes())
layers = {}
for d in D.values():
    layers.update(d["layers"])


def fit_circle(p):
    x, y = p[:, 0], p[:, 1]
    c, *_ = np.linalg.lstsq(np.c_[2 * x, 2 * y, np.ones(len(x))], x ** 2 + y ** 2, rcond=None)
    r = math.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
    return float(c[0]), float(c[1]), r, float(np.abs(np.hypot(x - c[0], y - c[1]) - r).max())


def mesh_tyre(comp, kind):
    b = comp.bounds
    c = (b[:, 0].mean(), b[:, 1].mean())
    v = comp.vertices
    r = np.hypot(v[:, 0] - c[0], v[:, 1] - c[1]); z = v[:, 2] - b[0, 2]
    W = float(b[1, 2] - b[0, 2]); Rm = float(r.max())
    prof = np.unique(np.round(np.c_[r, z][r > 2.0], 4), axis=0)
    res = dict(centre=[float(c[0]), float(c[1])], R=Rm, W=W)
    for side, sel in (("lo", prof[:, 1] < W / 2), ("hi", prof[:, 1] > W / 2)):
        q = prof[sel]
        q = q[q[:, 0] < Rm - 1e-3] if len(q) else q          # drop the tread ring(s) at r = R; keep the arc rings
        arc = np.vstack([q, prof[sel][np.argmax(prof[sel][:, 0])][None, :]]) if len(q) else q
        if len(arc) >= 4:
            xc, yc, rho, dev = fit_circle(arc)
            res[side] = dict(rho=rho, centre=[xc, yc], dev=dev, rings=int(len(arc)))
        else:
            res[side] = dict(rho=0.0, rings=int(len(arc)))
    return res


def dep_rows(n, c, Wn):
    rows, byz = [], {}
    for (z, h), g in layers[n].items():                     # entries sharing a print Z (e.g. a 0.4 alloy layer) merge
        zk = round(z, 4)
        h0, gs = byz.get(zk, (h, []))
        byz[zk] = (min(h0, h), gs + [g])
    for z, (h, gs) in sorted(byz.items()):
        g = sh.union_all(gs)
        zs = z - h / 2
        if zs >= Wn - 0.001:                                 # above the tyre face: bogie cheek / nothing
            continue
        q = g.intersection(Point(c).buffer(3.9, quad_segs=64))
        if q.is_empty:
            continue
        polys = [x for x in sh.get_parts(q) if x.geom_type == "Polygon"]
        if not polys or max(sh.Polygon(x.exterior.coords).area for x in polys) < 0.5 * math.pi * 2.5 ** 2:
            continue
        # outer envelope: the outermost deposited edge on each ray over every bead piece in the disc (a layer whose
        # union is split into touching pieces must not read the inner piece)
        ext = sh.union_all([LineString(x.exterior.coords) for x in polys]); rs = []
        for phi in np.arange(0, 360, 5.0):
            u = (math.cos(math.radians(phi)), math.sin(math.radians(phi)))
            ix = ext.intersection(LineString([c, (c[0] + 6 * u[0], c[1] + 6 * u[1])]))
            pts = [np.array(p.coords[0]) for p in sh.get_parts(ix)] if not ix.is_empty else []
            if pts:
                rs.append(max(np.linalg.norm(p - np.array(c)) for p in pts))
        rows.append((round(z, 3), round(h, 3), round(zs, 3), float(np.median(rs))))
    return rows


def model(zs, Rt, rho, Wc):
    d = np.minimum(zs, Wc - zs)
    return np.where(d < rho, Rt - rho + np.sqrt(np.clip(rho ** 2 - (rho - d) ** 2, 0, None)), Rt)


def dep_tyre(n, c, kind, rho_nom):
    Wn = NOM[kind]["W"]
    rows = dep_rows(n, c, Wn)
    if not rows:
        return dict(rows=[], R=float("nan"), W=float("nan"), lo=dict(rho=float("nan")), hi=dict(rho=float("nan")))
    zs = np.array([r[2] for r in rows]); rr = np.array([r[3] for r in rows])
    tread = (zs >= 0.9) & (zs <= Wn - 0.9)                  # tread layers for any shoulder radius <= 0.9
    Rt = float(np.median(rr[tread])) if tread.any() else float(rr.max())
    res = dict(R=Rt, W=float(max(r[0] for r in rows)), layers=len(rows), rows=rows)
    grid = np.arange(0.0, 1.2001, 0.005)
    for side, sel in (("lo", (zs < Wn / 2) & ~tread), ("hi", (zs > Wn / 2) & ~tread)):
        zz, rv = zs[sel], rr[sel]
        if side == "lo":                                    # first layer: elephant-foot compensation, not shape
            keep = zz > 0.15
            zz, rv = zz[keep], rv[keep]
        sse = [float(np.sum((model(zz, Rt, g, Wn) - rv) ** 2)) for g in grid]
        k = int(np.argmin(sse))
        res[side] = dict(rho=float(grid[k]), rms=math.sqrt(sse[k] / max(1, len(zz))), n=int(len(zz)),
                         drop=[round(float(Rt - v), 3) for v in rv])
    return res


rec, lines, nt, ok_all = [], [], 0, True
for n in PARTS:
    kind = "nose" if n.startswith("N-") else "main"
    mesh = trimesh.load(out / "stl" / ("%s__charcoal.stl" % n))
    comps = sorted(mesh.split(only_watertight=False), key=lambda m: m.bounds[0][0])
    for k, comp in enumerate(comps):
        m = mesh_tyre(comp, kind)
        dp = dep_tyre(n, tuple(m["centre"]), kind, 0.7 if kind == "main" else 0.6)
        nt += 1
        Rn, Wn = NOM[kind]["R"], NOM[kind]["W"]
        okm = all(0.6 - 0.005 <= m[s]["rho"] <= 0.8 + 0.005 for s in ("lo", "hi")) and abs(m["R"] - Rn) <= 0.005 \
            and abs(m["W"] - Wn) <= 0.005
        okd = all(0.5 <= dp[s]["rho"] <= 0.9 for s in ("lo", "hi")) and abs(dp["R"] - Rn) <= 0.05
        ok_all &= okm and okd
        rec.append(dict(part=n, wheel=k, kind=kind, mesh=m, dep={kk: v for kk, v in dp.items() if kk != "rows"},
                        dep_rows=dp["rows"], ok_mesh=okm, ok_dep=okd))
        lines.append("TYRE %-10s w%d %s mesh R %.3f W %.3f shoulder r %.3f/%.3f (fit dev %.4f/%.4f, %d/%d rings) | "
                     "deposited R %.3f top %.2f shoulder r %.3f/%.3f (rms %.3f/%.3f, %d/%d layers, drop lo %s hi %s) %s" % (
                         n, k, kind, m["R"], m["W"], m["lo"]["rho"], m["hi"]["rho"], m["lo"].get("dev", float("nan")),
                         m["hi"].get("dev", float("nan")), m["lo"]["rings"], m["hi"]["rings"], dp["R"], dp["W"],
                         dp["lo"]["rho"], dp["hi"]["rho"], dp["lo"].get("rms", float("nan")),
                         dp["hi"].get("rms", float("nan")), dp["lo"].get("n", 0), dp["hi"].get("n", 0),
                         dp["lo"].get("drop"), dp["hi"].get("drop"), "IN SPEC" if okm and okd else "OUT OF SPEC"))
lines.append("TYRES %s: %d tyres, %s (mesh shoulder 0.6-0.8 both sides, R/W = nominal +-0.005; deposited shoulder fit "
             "0.5-0.9, R +-0.05)" % (label, nt, "ALL IN SPEC" if ok_all and nt == 22 else "NOT ALL IN SPEC"))
print("\n".join(lines))
if jout:
    jout.write_text(json.dumps(dict(round=str(out), label=label, tyres=rec, all_in_spec=bool(ok_all and nt == 22)),
                               indent=1, default=float))
sys.exit(0 if (not expect or (ok_all and nt == 22)) else 1)
