"""N10 G1 L-TYRE on the main-gear tyres (deposited): tread flat = median radius - radius along the ground ray.

usage: n10_g1_ltyre_main.py ROUND   (appends GATE lines to ROUND/gates-ltyre-main.log; exit 1 on any FAIL)
Wheel centres from the body-frame charcoal (tyre) STLs at the table pose, mapped to the print frame by the inverse
table map; each deposited layer (all tools) is clipped to a 3.9 disc about the centre; only full tyre sections
(filled-exterior area >= 0.9 pi 3.5^2; r5) are measured. Same ray reader as the N-wheel L-TYRE and its N7 0.125-flat control.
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
J = json.loads((out / "parts.json").read_text())
P = {r["name"]: r for r in J["parts"]}
D = pickle.loads((out / "deposits.pkl").read_bytes())
layers = {}
for d in D.values():
    layers.update(d["layers"])
lines, fails = [], 0


def flat_at(L, c, gdir):
    rows = []
    for (z, h), g in L.items():
        q = g.intersection(Point(c).buffer(3.9, quad_segs=64))
        if q.is_empty:
            continue
        comp = max(sh.get_parts(q), key=lambda x: x.area)
        # r5: the full-section test uses the filled exterior (the tread outline); the hub well makes the mid-tread
        # layers annuli, and with the r5 shoulder round the old net-area test + 0.3 trim left no layers at all
        if sh.Polygon(comp.exterior.coords).area < 0.9 * math.pi * 3.5 ** 2:
            continue
        ext = LineString(comp.exterior.coords)
        rs = []
        for phi in np.arange(0, 360, 5.0):
            u = np.array([math.cos(math.radians(phi)), math.sin(math.radians(phi))])
            ix = ext.intersection(LineString([c, (c[0] + 6 * u[0], c[1] + 6 * u[1])]))
            pts = [np.array(p.coords[0]) for p in sh.get_parts(ix)] if not ix.is_empty else []
            if pts:
                rs.append(max(np.linalg.norm(p - c) for p in pts))
        ix = ext.intersection(LineString([c, (c[0] + 6 * gdir[0], c[1] + 6 * gdir[1])]))
        rg = max(np.linalg.norm(np.array(p.coords[0]) - c) for p in sh.get_parts(ix))
        rows.append((z, float(np.median(rs)), float(rg)))
    if len(rows) > 4:
        zs = [r[0] for r in rows]
        rows = [r for r in rows if min(zs) + 0.3 <= r[0] <= max(zs) - 0.3]
    return rows


for gh in ("WR", "WL", "BR", "BL"):
    for half in ("A", "B"):
        n = "%s-bogie-%s" % (gh, half)
        M = np.asarray(P[n]["maps"]["table"], float)
        Mi = np.linalg.inv(M)
        stl = out / "stl" / "body" / ("%s__table__charcoal.stl" % n)
        mesh = trimesh.load(stl)
        gd = Mi[:3, :3] @ np.array([0.0, 0.0, -1.0])
        gdir = gd[:2] / np.linalg.norm(gd[:2])
        for k, comp in enumerate(sorted(mesh.split(only_watertight=False), key=lambda m: m.bounds[0][0])):
            cb = comp.bounds.mean(axis=0)
            cp = Mi[:3, :3] @ cb + Mi[:3, 3]
            rows = flat_at(layers[n], (cp[0], cp[1]), gdir)
            if not rows:
                lines.append("GATE L-TYRE %s wheel %d FAIL no full tyre layers found" % (n, k)); fails += 1
                continue
            fl = max(r[1] - r[2] for r in rows)
            ok = fl <= 0.05
            fails += 0 if ok else 1
            lines.append("GATE L-TYRE %s wheel %d (body X %.2f Z %.2f) %s tread flat %.3f (<= 0.05), r median %.3f, %d layers" % (
                n, k, cb[0], cb[2], "PASS" if ok else "FAIL", fl, float(np.median([r[1] for r in rows])), len(rows)))
# CONTROL: same reader on WR-bogie-A wheel 0 deposits cut by the N7 0.125 flat along the ground ray (must FAIL)
from shapely.geometry import Polygon
n = "WR-bogie-A"
M = np.asarray(P[n]["maps"]["table"], float); Mi = np.linalg.inv(M)
mesh = trimesh.load(out / "stl" / "body" / ("%s__table__charcoal.stl" % n))
comp = sorted(mesh.split(only_watertight=False), key=lambda m: m.bounds[0][0])[0]
cp = Mi[:3, :3] @ comp.bounds.mean(axis=0) + Mi[:3, 3]
c = np.array(cp[:2])
gd = Mi[:3, :3] @ np.array([0.0, 0.0, -1.0]); g2 = gd[:2] / np.linalg.norm(gd[:2]); t2 = np.array([-g2[1], g2[0]])
d0 = 3.487 - 0.125
hp = Polygon([c + g2 * d0 + t2 * 9, c + g2 * d0 - t2 * 9, c - g2 * 9 - t2 * 9, c - g2 * 9 + t2 * 9])
cut = {k: g.intersection(hp.union(Point(c).buffer(9).difference(Point(c).buffer(3.9)))) for k, g in layers[n].items()}
rows = flat_at(cut, tuple(c), g2)
fl = max(r[1] - r[2] for r in rows) if rows else 0.0
cok = rows and fl > 0.05
fails += 0 if cok else 1
lines.append("CONTROL L-TYRE main reader on WR-bogie-A wheel 0 deposits cut by the N7 0.125 flat: %s flat %.3f (<= 0.05 must FAIL), %d layers" % (
    "NEGATIVE CONTROL OK (gate fails)" if cok else "CONTROL BROKEN (gate passes)", fl, len(rows)))
txt = "\n".join(lines)
(out / "gates-ltyre-main.log").write_text(txt + "\nexit %d\n" % (1 if fails else 0))
print(txt)
sys.exit(1 if fails else 0)
