"""N12 G-START deposit clauses (lead R4, chal C04) on a P3 G-code.
Per starter centre (bed), structural E>0 paths (arcs expanded; support/prime tower/brim/custom excluded) as capsules of
width LINE_WIDTH, union per layer and tool, clipped to the disc r 0.75.
  landing  : deposited area at the first layer (Z 0.20) inside r 0.75, any tool   >= 1.30 mm2
  overlap  : at the first layer where the FAN charcoal starts above the starter (first charcoal layer with Z > 2.60),
             area(this layer, charcoal) & area(previous layer, any tool) inside r 0.75   >= 0.70 mm2
             plus every starter layer (Z 0.32..2.60) overlaps its previous layer by >= 0.70 (continuity, reported)
  white    : white (slot 1 = T0) deposit inside r 0.75 at Z <= 2.60 (info; the pixel clause is the gate)
usage: g_start.py GCODE_3MF [--plate N] [--label L] [--plant-trim]
"""
import sys, re, zipfile, math, argparse
import numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

ap = argparse.ArgumentParser(); ap.add_argument("g3mf"); ap.add_argument("--plate", type=int, default=1); ap.add_argument("--label", default="cand")
ap.add_argument("--plant-trim", action="store_true", help="control: delete every deposit inside r 0.75 at Z <= 2.60 (bare trim)")
a = ap.parse_args()
C = [(70.454, 128.0), (104.375, 128.0), (138.8672, 128.0), (172.7882, 128.0)]
R = 0.75; DISC = [Point(c).buffer(R, 256) for c in C]
EXCL = ("support", "prime tower", "brim", "custom", "wipe", "skirt")
g = zipfile.ZipFile(a.g3mf).read("Metadata/plate_%d.gcode" % a.plate).decode(errors="ignore")
lay = {}  # (z) -> {tool: [LineString buffers]} per starter
xy = np.zeros(2); z = 0.0; w = 0.42; keep = False; tool = 0
for l in g.splitlines():
    if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); continue
    if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
    if l.startswith("; FEATURE:"): f = l.split(":", 1)[1].strip().lower(); keep = not any(e in f for e in EXCL); continue
    if re.match(r"^T(\d+)\s*$", l): t = int(l[1:]); tool = t if t < 16 else tool; continue
    if not l[:3] in ("G1 ", "G0 ", "G2 ", "G3 "): continue
    v = dict(re.findall(r"([XYEIJ])([-\d.]+)", l.split(";")[0]))
    n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
    if keep and "E" in v and float(v["E"]) > 0 and np.linalg.norm(n - xy) > 1e-9:
        if min(min(np.hypot(*(xy - c)), np.hypot(*(n - c))) for c in C) < 6:
            if l[:2] in ("G2", "G3"):
                c = xy + np.array([float(v.get("I", 0)), float(v.get("J", 0))]); r = np.linalg.norm(xy - c); cw = l.startswith("G2")
                a0 = math.atan2(*(xy - c)[::-1]); a1 = math.atan2(*(n - c)[::-1]); da = (a1 - a0) % (2 * math.pi); da = da - 2 * math.pi if cw else da
                kk = max(2, int(abs(da) * r / 0.02) + 1); ang = a0 + da * np.linspace(0, 1, kk); pts = c + r * np.c_[np.cos(ang), np.sin(ang)]
            else:
                pts = np.r_[[xy], [n]]
            for i, c in enumerate(C):
                if np.hypot(*(pts - c).T).min() < R + w + 0.5 or LineString(pts).distance(Point(c)) < R + w:
                    if a.plant_trim and z <= 2.60 + 1e-6: continue
                    lay.setdefault(z, {}).setdefault(i, {}).setdefault(tool, []).append(LineString(pts).buffer(w / 2, 16))
    xy = n
Z = sorted(lay)
area = lambda gs, i: unary_union(gs).intersection(DISC[i]) if gs else Point(0, 0).buffer(0)
NAMES = ["s%d@%.1f" % (i, C[i][0]) for i in range(4)]
ok = True; rows = []
for i in range(4):
    zs = [zz for zz in Z if i in lay[zz]]
    geo = {zz: {t: area(gs, i) for t, gs in lay[zz][i].items()} for zz in zs}
    allg = {zz: unary_union(list(geo[zz].values())) for zz in zs}
    land = allg[0.2].area if 0.2 in allg else 0.0
    # first charcoal (T1) layer above the starter top
    fan = [zz for zz in zs if zz > 2.60 + 1e-6 and 1 in geo[zz] and geo[zz][1].area > 1e-4]
    zf = fan[0] if fan else None
    prev = max([zz for zz in Z if zz < zf], default=None) if zf else None
    ov = geo[zf][1].intersection(allg[prev]).area if (zf and prev in allg) else 0.0
    cont = [(zz, allg[zz].intersection(allg[pz]).area) for pz, zz in zip(zs, zs[1:]) if zz <= 2.60 + 1e-6]
    cmin = min(cont, key=lambda t: t[1]) if cont else (None, 0.0)
    white = sum(geo[zz][0].area for zz in zs if zz <= 2.60 + 1e-6 and 0 in geo[zz])
    char_starter = sum(geo[zz][1].area for zz in zs if zz <= 2.60 + 1e-6 and 1 in geo[zz])
    nst = len([zz for zz in zs if zz <= 2.60 + 1e-6 and allg[zz].area > 1e-3])
    p = land >= 1.30 and ov >= 0.70
    ok &= p
    rows.append((i, land, zf, prev, ov, cmin, white, char_starter, nst))
    print("START %s %s: landing Z0.20 %.4f mm2 | starter layers %d | first fan charcoal Z %s on prev Z %s overlap %.4f mm2 | starter continuity min %.4f at Z %s | starter white %.3f / charcoal %.3f mm2-layers -> %s" % (
        a.label, NAMES[i], land, nst, zf, prev, ov, cmin[1], cmin[0], white, char_starter, "PASS" if p else "FAIL"))
print("GATE G-START-DEP %s: landing min %.4f (>= 1.30), fan overlap min %.4f (>= 0.70), continuity min %.4f -> %s" % (
    a.label, min(r[1] for r in rows), min(r[4] for r in rows), min(r[5][1] for r in rows), "PASS" if ok else "FAIL"))
