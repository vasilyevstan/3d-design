"""N14 amend3 Q4 G-LIP-OVERLAP: direct overlap gate on the stand deposit (stand/s1 sliced.3mf 251b56c5), lip band Z 60.0-61.5.
For every extrusion on layer n (G1/G2/G3 with E>0, centreline sampled every 0.02 mm), the deposited outline of layer n-1 is the union
of its beads (each segment buffered by its LINE_WIDTH/2, round caps + round joins (a bead end is round; flat caps open a false notch at every seam)) with interior holes filled (infill gaps are
not an outline). Centreline reach c = distance outside that outline
(0 inside). Gate: every centreline point inside layer n-1's deposit, i.e. bead-edge reach r = c + w/2 beyond the n-1 deposit edge
<= half bead (0.183): reported as max over points of (w/2 + signed distance to the n-1 outline boundary), clamped >= 0, and the
gate is max r <= 0.183. The 45-deg S-PRINT proxy is INFO.
Control (must FAIL): plant a 0.50 x 0.50 tab extending 0.30 outward from the layer-n bead at Z 60.68 (centreline 0.30 beyond the
layer below's outermost bead at the worst spot) -> reach > 0.183.
usage: python n14_stand_lip.py SLICED.3mf [PLATE]"""
import sys, re, zipfile, hashlib, math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely import prepared
F = sys.argv[1]; PL = int(sys.argv[2]) if len(sys.argv) > 2 else 1
ZLO, ZHI, LIM, STEP = 60.0, 61.5, 0.183, 0.02
raw = zipfile.ZipFile(F).read("Metadata/plate_%d.gcode" % PL)
print("INPUT %s sha256 %s plate_%d gcode sha256 %s" % (F, hashlib.sha256(open(F, "rb").read()).hexdigest()[:16], PL, hashlib.sha256(raw).hexdigest()[:16]))
L = {}; z = None; x = y = 0.0; w = 0.42; feat = ""
for ln in raw.decode(errors="ignore").splitlines():
    if ln.startswith("; Z_HEIGHT:"): z = round(float(ln.split(":")[1]), 3); continue
    if ln.startswith("; LINE_WIDTH:"): w = float(ln.split(":")[1]); continue
    if ln.startswith("; FEATURE:"): feat = ln.split(":", 1)[1].strip(); continue
    m = re.match(r"G([0-3])\b(.*)", ln)
    if not m: continue
    a = dict((k, float(v)) for k, v in re.findall(r"([XYZEIJ])(-?[\d.]+)", m.group(2).split(";")[0]))
    nx, ny = a.get("X", x), a.get("Y", y)
    if a.get("E", 0) > 0 and z is not None and m.group(1) != "0":
        if m.group(1) in ("2", "3") and ("I" in a or "J" in a):
            cx, cy = x + a.get("I", 0), y + a.get("J", 0); r0 = math.hypot(x - cx, y - cy)
            t0, t1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
            if m.group(1) == "2":
                while t1 >= t0: t1 -= 2 * math.pi
            else:
                while t1 <= t0: t1 += 2 * math.pi
            n = max(2, int(abs(t1 - t0) * r0 / 0.05) + 1); ts = np.linspace(t0, t1, n)
            pts = [(cx + r0 * math.cos(t), cy + r0 * math.sin(t)) for t in ts]
        else:
            pts = [(x, y), (nx, ny)]
        L.setdefault(z, []).append((pts, w, feat))
    x, y = nx, ny
Z = sorted(L)
def deposit(segs):
    """deposited OUTLINE of a layer: union of its beads with interior holes (sparse-infill gaps) filled."""
    u = unary_union([LineString(p).buffer(w / 2, cap_style=1, join_style=1) if LineString(p).length > 1e-6 else Point(p[0]).buffer(w / 2) for p, w, _ in segs])
    gs = list(u.geoms) if hasattr(u, "geoms") else [u]
    return unary_union([Polygon(g.exterior) for g in gs if g.geom_type == "Polygon"])
def reach(zn, segs, below):
    out = below.exterior if below.geom_type == "Polygon" else None
    bd = below.boundary; pb = prepared.prep(below); worst = (-1, None)
    for p, w, f in segs:
        ls = LineString(p); n = max(2, int(ls.length / STEP) + 1)
        for d in np.linspace(0, ls.length, n):
            q = ls.interpolate(d); dist = bd.distance(q); sd = -dist if pb.contains(q) else dist
            r = max(0.0, w / 2 + sd); c = max(0.0, sd)
            if r > worst[0]: worst = (r, (round(q.x, 3), round(q.y, 3)), round(c, 4), round(w, 4), f)
    return worst
band = [k for k in Z if ZLO - 1e-6 <= k <= ZHI + 1e-6]
rows = []; WR = None
for zn in band:
    i = Z.index(zn)
    if i == 0: continue
    below = deposit(L[Z[i - 1]]); r = reach(zn, L[zn], below); rows.append((zn, Z[i - 1], r))
    print("  layer z %.3f (below %.3f): %d paths; max bead-edge reach %.4f at %s (centreline outside %.4f, w %.4f, %s)" % (zn, Z[i - 1], len(L[zn]), r[0], r[1], r[2], r[3], r[4]))
    if WR is None or r[0] > WR[2][0]: WR = (zn, Z[i - 1], r)
cmax = max(r[2][2] for r in rows)
ok = WR[2][0] <= LIM and cmax <= 1e-9
print("INFO S-PRINT 45-deg proxy 46.26 at (60.68, 0.376) (s1 world log) -> INFO per amend3 Q4")
print("GATE G-LIP-OVERLAP: stand deposit Z %.1f-%.1f, %d layers: max bead-edge reach beyond layer n-1 deposit %.4f at z %.3f %s (centreline outside max %.4f; w %.4f, %s) (<= %.3f half bead; chal 0.167) -> %s" % (
    ZLO, ZHI, len(rows), WR[2][0], WR[0], WR[2][1], cmax, WR[2][3], WR[2][4], LIM, "PASS" if ok else "FAIL"))
# control: 0.50 x 0.50 tab at Z 60.68 extending 0.30 outward beyond the layer-below deposit at the worst point of that layer
zc = min(band, key=lambda k: abs(k - 60.68)); i = Z.index(zc); below = deposit(L[Z[i - 1]])
segs = L[zc]; r0 = reach(zc, segs, below); px, py = r0[1]
nb = below.boundary.interpolate(below.boundary.project(Point(px, py))); v = np.array([px - nb.x, py - nb.y])
if np.linalg.norm(v) < 1e-6:
    c = below.centroid; v = np.array([px - c.x, py - c.y])
v = v / np.linalg.norm(v); t = np.array([-v[1], v[0]]); base = np.array([nb.x, nb.y])
tip = base + v * 0.30; a0, a1 = tip - t * 0.25, tip + t * 0.25          # tab outer centreline 0.30 beyond the n-1 edge, 0.50 long
tab = [([tuple(base - t * 0.25 + v * s), tuple(base + t * 0.25 + v * s)], 0.42, "CTL tab") for s in np.linspace(-0.20, 0.30, 6)]
rc = reach(zc, segs + tab, below)
print("CONTROL G-LIP-OVERLAP-tab0.30: 0.50 x 0.50 tab planted at z %.3f, outer centreline 0.30 beyond the layer-below deposit at (%.3f, %.3f): reach %.4f (centreline outside %.4f) -> %s" % (
    zc, tip[0], tip[1], rc[0], rc[2], "FAIL (as required) NEGATIVE CONTROL OK" if rc[0] > LIM else "PASS -> NEGATIVE CONTROL BROKEN"))
sys.exit(0 if ok and rc[0] > LIM else 1)
