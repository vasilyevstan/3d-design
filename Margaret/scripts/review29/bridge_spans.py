"""Rev 29: unsupported bridge spans and mass by feature/height for one object in a sliced plate.
usage: python3 bridge_spans.py <plate_N.gcode> <offset z> [min_z_model]
For every 'Bridge' move, sample it every 0.2 mm; a sample is anchored when the centreline of any extrusion of the previous
layer (any feature, supports included) passes within 0.6 mm (exact point-to-segment distance). Reports the longest unanchored run per bridge move."""
import math, re, sys
from collections import defaultdict

g, oz = sys.argv[1], float(sys.argv[2])
zmin = float(sys.argv[3]) if len(sys.argv) > 3 else -99.0
A, RHO = math.pi*(1.75/2)**2/1000.0, 1.26
layers = []          # [(z, [(feat, x0, y0, x1, y1, e)])]
cur = None; feat = None; x = y = 0.0
er = re.compile(r"E(-?[\d.]+)"); xr = re.compile(r"X(-?[\d.]+)"); yr = re.compile(r"Y(-?[\d.]+)")
for ln in open(g):
    if ln.startswith("; Z_HEIGHT:"):
        cur = (float(ln.split(":")[1]), []); layers.append(cur); continue
    if ln.startswith("; FEATURE:"):
        feat = ln.split(":", 1)[1].strip(); continue
    if cur is not None and ln[:3] in ("G1 ", "G0 "):
        c = ln.split(";")[0]
        mx, my, me = xr.search(c), yr.search(c), er.search(c)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if me and (mx or my) and float(me.group(1)) > 0:
            cur[1].append((feat, x, y, nx, ny, float(me.group(1))))
        x, y = nx, ny
mass = defaultdict(float)
for z, segs in layers:
    for f, *_, e in segs:
        if not (f or "").startswith(("Support", "Prime")):
            mass[(f, int((z-oz)//4)*4)] += e*A*RHO
CELL, R = 0.6, 0.6


def grid(segs):
    """previous-layer beads indexed by the grid cells they pass through (r2 review: exact distance, not cell adjacency)"""
    G = defaultdict(list)
    for f, x0, y0, x1, y1, e in segs:
        L = math.hypot(x1-x0, y1-y0); n = max(1, int(L/0.3))
        for c in {(int((x0+(x1-x0)*k/n)//CELL), int((y0+(y1-y0)*k/n)//CELL)) for k in range(n+1)}:
            G[c].append((x0, y0, x1, y1))
    return G


def near(G, px, py):
    """True when a previous-layer bead centreline passes within R of (px, py)"""
    i, j = int(px//CELL), int(py//CELL)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for x0, y0, x1, y1 in G.get((i+a, j+b), ()):
                dx, dy = x1-x0, y1-y0; l2 = dx*dx+dy*dy
                t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px-x0)*dx+(py-y0)*dy)/l2))
                if (px-x0-t*dx)**2+(py-y0-t*dy)**2 <= R*R:
                    return True
    return False


worst = []
for li in range(1, len(layers)):
    z, segs = layers[li]
    br = [s for s in segs if s[0] == "Bridge"]
    if not br or z-oz < zmin:
        continue
    G = grid(layers[li-1][1])
    for f, x0, y0, x1, y1, e in br:
        L = math.hypot(x1-x0, y1-y0); n = max(1, int(L/0.2)); run = best = 0.0
        for k in range(n+1):
            if near(G, x0+(x1-x0)*k/n, y0+(y1-y0)*k/n):
                run = 0.0
            else:
                run += L/n; best = max(best, run)
        worst.append((round(best, 2), round(L, 2), round(z-oz, 2), round((x0+x1)/2, 1), round((y0+y1)/2, 1)))
worst.sort(reverse=True)
# floating extrusions: non-bridge features (walls, solid infill, sparse infill) with no previous-layer bead under them
flo = []
for li in range(1, len(layers)):
    z, segs = layers[li]
    if z-oz < zmin:
        continue
    G = None
    for f, x0, y0, x1, y1, e in segs:
        if f in ("Bridge",) or (f or "").startswith(("Support", "Prime", "Brim")):
            continue
        if G is None:
            G = grid(layers[li-1][1])
        L = math.hypot(x1-x0, y1-y0); n = max(1, int(L/0.2)); run = best = 0.0
        for k in range(n+1):
            if near(G, x0+(x1-x0)*k/n, y0+(y1-y0)*k/n):
                run = 0.0
            else:
                run += L/n; best = max(best, run)
        if best > 1.0:
            flo.append((round(best, 2), f, round(z-oz, 2), round((x0+x1)/2, 1), round((y0+y1)/2, 1)))
flo.sort(reverse=True)
print("FLOATING non-bridge runs > 1 mm:", len(flo), "; > 3 mm:", sum(1 for f in flo if f[0] > 3), "worst:", flo[:12])
spans = [w[0] for w in worst]
print("BRIDGE moves", len(worst), "unanchored run max %.2f mm; >12: %d, >20: %d, >30: %d" % (
    spans[0] if spans else 0, sum(s > 12 for s in spans), sum(s > 20 for s in spans), sum(s > 30 for s in spans)))
print("worst (run, move length, z model, x bed, y bed):", worst[:10])
tot = defaultdict(float)
for (f, zb), m in mass.items():
    tot[f] += m
print("mass by feature:", {k: round(v, 2) for k, v in sorted(tot.items(), key=lambda kv: -kv[1])})
for f in ("Sparse infill", "Bridge", "Internal solid infill"):
    print(f, "by model z band:", {zb: round(m, 2) for (ff, zb), m in sorted(mass.items()) if ff == f and m > 0.05})
