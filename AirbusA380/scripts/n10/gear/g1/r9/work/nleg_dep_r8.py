#!/usr/bin/env python3
"""r8 B13 s1 deposited N-leg clauses, read from the round's sliced.3mf (G1W plate 1) with the challenger's reader.
G-NLG-DIA dep (circle fit Z 9.5 / 10.5, 1.62-1.76), G-NLG-TLINK dep (>= 1 alloy bead at n >= 0.60 on every layer Z 5.2-7.0),
G-NLG-BRACE dep (a) Y width on the line >= 0.75, (b) end gap >= 0.10, (c) >= 0.30 to the airframe walls (b12b fore mesh).
usage: nleg_dep_r8.py ROUND --label r8/d [--npz ...]   (labels not starting with r8 print CONTROL lines)"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
import shapely as sh
import trimesh
from shapely import affinity as af
from shapely.geometry import LineString, Point, box

S = Path("/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N10")
sys.path.insert(0, str(S))
from n10_val_deposit import gear_plate     # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("round")
ap.add_argument("--label", default="r8")
ap.add_argument("--npz", default="/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air/a2/b12b/n10v6.npz")
a = ap.parse_args()
RD = Path(a.round)
A = np.array([24.70, 0.0, 3.175]); RK = math.radians(8.5)
u = np.array([math.sin(RK), 0.0, math.cos(RK)])
FAIL = []
PROD = a.label.startswith(("r8", "r9"))   # r9: production labels r8* and r9*


def out(name, ok, txt):
    if PROD:
        print("GATE %s %s %s: %s" % (name, a.label, "PASS" if ok else "FAIL", txt), flush=True)
        if not ok:
            FAIL.append(name)
    else:
        print("CONTROL %s %s %s: %s" % (name, a.label, "CONTROL DID NOT FAIL" if ok else "NEGATIVE CONTROL OK (fails as required)", txt),
              flush=True)
        if ok:
            FAIL.append(name)


parts = json.loads((RD / "parts.json").read_text())["parts"]
P = {r["name"]: r for r in parts if r["plate"] == "G1W"}
sha, L, sup, mass = gear_plate(RD / "sliced.3mf", 1, P)
pose = np.asarray(P["N-leg"]["maps"]["fixed"])
NL = L["N-leg"]
tools = sorted({k[2] for k in NL})
tarea = {t: sum(sh.union_all(v if isinstance(v, list) else [v]).area for k, v in NL.items() if k[2] == t) for t in tools}
alloy_t = [t for t in tools if t != min(tools, key=lambda t: -tarea[t])]
print("N-leg tools %s, summed layer area %s; white = T%s, alloy = %s" % (tools, {t: round(v, 1) for t, v in tarea.items()},
                                                                          max(tarea, key=tarea.get), ["T%s" % t for t in alloy_t]))
LAY = {}
for (z, h, t), g in NL.items():
    g = sh.union_all(g) if isinstance(g, list) else g
    g = af.translate(g, pose[0, 3], pose[1, 3])
    d = LAY.setdefault((round(z + pose[2, 3], 4), h), {"all": [], "alloy": []})
    d["all"].append(g)
    if t in alloy_t:
        d["alloy"].append(g)
LAY = {k: {kk: sh.union_all(vv) if vv else sh.Polygon() for kk, vv in v.items()} for k, v in sorted(LAY.items())}


def pa(Zb):
    return A + (Zb - A[2]) / u[2] * u


# DIA
dd = []
for Zt in (9.5, 10.5):
    k = [k for k in LAY if k[0] - k[1] <= Zt < k[0]]
    if not k:
        dd.append((Zt, None, 0)); continue
    zt, h = k[0]
    p0 = pa(zt - h / 2)
    g = [q for q in sh.get_parts(LAY[k[0]]["all"]) if q.geom_type == "Polygon" and sh.Polygon(q.exterior).buffer(0.05).contains(Point(p0[0], p0[1]))]
    if not g:
        dd.append((Zt, 0.0, 0)); continue
    Pt = np.asarray(g[0].exterior.coords)[:-1]
    Am = np.c_[2 * Pt, np.ones(len(Pt))]; bb = (Pt ** 2).sum(1)
    (cx, cy, cc), *_ = np.linalg.lstsq(Am, bb, rcond=None)
    r = math.sqrt(cc + cx ** 2 + cy ** 2)
    dd.append((round(zt - h / 2, 3), round(2 * r, 4), len(Pt)))
okd = all(x[1] is not None and 1.62 <= x[1] <= 1.76 for x in dd)
out("G-NLG-DIA (deposited)", okd, "circle fit to the deposited strut outline (layer mid Z, dia, points) %s (1.62-1.76)" % dd)

# TLINK deposited
rows = []
for (zt, h), d in LAY.items():
    Zb = zt - h / 2
    if not (5.2 <= Zb <= 7.0):
        continue
    p0 = pa(Zb)
    hp = box(p0[0] + 0.60 / math.cos(RK), -3, p0[0] + 5, 3)
    ar = d["alloy"].intersection(hp).area if not d["alloy"].is_empty else 0.0
    rows.append((round(Zb, 3), round(ar, 4)))
okt = bool(rows) and all(r[1] >= 0.01 for r in rows) and rows[0][0] <= 5.2 + 0.2 and rows[-1][0] >= 7.0 - 0.2
mn = min(rows, key=lambda r: r[1]) if rows else (None, 0)
out("G-NLG-TLINK (deposited)", okt, "%d layers Z %.3f..%.3f: alloy stock at n >= 0.60 (aft of the axis) min %.4f mm2 at Z %s (>= 1 bead, area >= 0.01 "
    "on every layer)" % (len(rows), rows[0][0] if rows else 0, rows[-1][0] if rows else 0, mn[1], mn[0]))

# BRACE deposited
bi = P["N-leg"].get("info", {}).get("brace")
root = np.array(bi["root"]) if bi else pa(A[2] + 8.0 * u[2])
dv = np.array(bi["dir"]) if bi else np.array([-math.sin(math.radians(38)), 0, math.cos(math.radians(38))])
zend = bi["end_plane"][2] if bi else 19.685
hitz = bi["hit"][2] if bi else 19.875
d6 = np.load(a.npz)
F1 = d6["Fuselage-1"]
cz = F1.mean(axis=1)
kk = (cz[:, 0] > 12) & (cz[:, 0] < 32) & (np.abs(cz[:, 1]) < 6) & (cz[:, 2] > 8) & (cz[:, 2] < 23)
fus = trimesh.Trimesh(F1[kk].reshape(-1, 3), np.arange(kk.sum() * 3).reshape(-1, 3), process=True)
wa, ztop, ca = [], None, []
for (zt, h), d in LAY.items():
    Zb = zt - h / 2
    if Zb < root[2] + 0.8 or Zb > hitz:
        continue
    t = (Zb - root[2]) / dv[2]
    pl = root + t * dv
    p0 = pa(Zb)
    strut = Point(p0[0], p0[1]).buffer(1.0)
    bs = d["all"].difference(strut).intersection(Point(pl[0], pl[1]).buffer(0.9))
    if bs.is_empty or bs.area < 1e-4:
        wa.append((round(Zb, 3), 0.0)); continue
    ztop = zt
    seg = LineString([(pl[0], -2), (pl[0], 2)]).intersection(bs)
    w = max([s.length for s in sh.get_parts(seg) if s.distance(Point(pl[0], pl[1])) < 1e-6] or [0.0])
    wa.append((round(Zb, 3), round(w, 4)))
    if Zb < zend - 0.02:
        segs = trimesh.intersections.mesh_plane(fus, [0, 0, 1], [0, 0, Zb])
        ml = sh.MultiLineString([s[:, :2].tolist() for s in segs]) if len(segs) else None
        if ml is not None:
            ca.append((round(Zb, 3), round(bs.distance(ml), 4)))
body = [x for x in wa if x[0] < zend - 0.15 and x[0] >= root[2] + 1.9 * dv[2]]    # t >= 1.9 on the line: clear of the strut wall (CAD (a) samples t 2..10)
mw = min(body, key=lambda r: r[1]) if body else (None, 0.0)
out("G-NLG-BRACE (a) deposited", bool(body) and mw[1] >= 0.75, "white Y width through the brace line on %d layers Z %.2f..%.2f (line t >= 1.9 from the root, the "
    "top 0.15 excluded): min %.4f at Z %s (>= 0.75)" % (len(body), body[0][0] if body else 0, body[-1][0] if body else 0, mw[1], mw[0]))
if bi:
    gap = hitz - ztop if ztop else 9.0
    out("G-NLG-BRACE (b) deposited", gap >= 0.10, "top of the deposited brace Z %.3f vs the first surface (roof) Z %.3f: gap %.4f (>= 0.10)" % (
        ztop or 0, hitz, gap))
    mc = min(ca, key=lambda r: r[1]) if ca else (None, 9.0)
    out("G-NLG-BRACE (c) deposited", mc[1] >= 0.30, "deposited brace to the b12b fore airframe section (walls, lip, closure) on %d layers: min %.4f "
        "at Z %s (>= 0.30)" % (len(ca), mc[1], mc[0]))
print("deposit sha %s; N-leg layers %d" % (sha[:16] if isinstance(sha, str) else sha, len(LAY)))
sys.exit(1 if FAIL else 0)
