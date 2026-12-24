"""B8 §1 socket stock (deposited) - v2: band measured from each layer's deposited hole (sock_dep rows); the stock beyond 1.20 to skin/cavities is CAD (nlg_cad_stock).\nv1 text: around the moved N socket, every layer of the walled range (Z 19.9..roof 24.425) the band from the
profile +0.15 (wall-drift allowance, 1.8 deg x 4.5 = 0.14) to +1.35 (= 1.20 stock beyond it) is fully covered by deposited beads
(grid 0.05, covered = within bead half-width of a centreline); above the roof, layers to roof+1.20 cover the whole footprint +1.35.
usage: nstock.py SLICE_DIR LABEL [--hole X Y R]  (control: deletes all beads within R of body XY (X,Y) on the mid layer -> must FAIL)"""
import sys, json, numpy as np, shapely
from scipy.spatial import cKDTree
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab = sys.argv[1:3]; S = json.load(open("a2/b8/sockets_v3/sockets.json"))["sockets"]["N"]
PR = shapely.Polygon(np.array(S["profile_xy"])); ROOF = S["roof_z"]
a, sha, tr, spec = parse(d, "fore", (15, 40))
a = a[np.isin(a["role"], [r for r in set(a["role"]) if not any(k in r.lower() for k in ("support", "brim", "skirt", "tower", "purge", "flush", "travel"))])]
W = wid(a); zs = np.unique(a["z"]); mid = zs[np.argmin(np.abs(zs-22.0))]
HOLE = [float(x) for x in sys.argv[sys.argv.index("--hole")+1:sys.argv.index("--hole")+4]] if "--hole" in sys.argv else None
DEP = {round(r["z"], 3): r for r in json.load(open("a2/b8/dep_v3/deposited-fore.json"))["N"]["layers"]}
x0_, y0_, x1_, y1_ = S["profile_bounds"]; CX, CY = (x0_+x1_)/2, (y0_+y1_)/2
def band(z):   # deposited hole on this layer = profile moved to the measured hole centre; band 0.03..1.20 beyond its edge
    r = DEP.get(round(float(z), 3))
    if r is None or None in (r["xp"], r["xn"], r["yp"], r["yn"]): return None
    sh = shapely.affinity.translate(PR, (r["xp"]-r["xn"])/2, (r["yp"]-r["yn"])/2)
    return sh.buffer(1.20).difference(sh.buffer(0.03, join_style="mitre"))
import shapely.affinity
def grid(poly):
    x0, y0, x1, y1 = poly.bounds; X, Y = np.meshgrid(np.arange(x0, x1, .05), np.arange(y0, y1, .05)); g = np.c_[X.ravel(), Y.ravel()]
    return g[shapely.contains_xy(poly, g[:, 0], g[:, 1])]
worst = []; n = 0
for z in zs:
    if not (19.9 <= z <= ROOF-0.06): continue
    bz = band(z)
    if bz is None: continue
    m = a["z"] == z; b = a[m]; ww = W[m]
    P, E = [], []
    for r, wi in zip(b, ww):
        L = np.hypot(r["x1"]-r["x0"], r["y1"]-r["y0"]); t = np.linspace(0, 1, max(2, int(L/.02)+1))
        P.append(np.c_[r["x0"]+t*(r["x1"]-r["x0"]), r["y0"]+t*(r["y1"]-r["y0"])]); E.append(np.full(len(t), wi/2))
    P = np.concatenate(P); E = np.concatenate(E)
    if HOLE and z == mid:
        k = np.hypot(P[:, 0]-HOLE[0], P[:, 1]-HOLE[1]) > HOLE[2]; P, E = P[k], E[k]
    G = grid(bz)
    dd, ii = cKDTree(P).query(G); gap = dd-E[ii]; unc = gap > 0.05; n += 1   # air = a grid point > 0.05 beyond every bead edge (inter-bead seams <= 0.05 fuse)
    worst.append((int(unc.sum()), round(float(z), 3), G[unc][:3].round(2).tolist(), round(float(gap.max()), 3)))
bad = [w for w in worst if w[0] > 0]
ok = len(bad) == 0 and n > 0
line = "N-STOCK %s: moved N socket (axis X %.3f) deposited stock >= 1.20 (contiguous deposited material 0.03..1.20 beyond the deposited hole edge, every walled layer): %d layers checked, layers with air (> 0.05 beyond every bead) in the band %d %s; max gap %.3f -> %s" % (
    lab, S["axis_point_at_enclosed_z"][0], n, len(bad), (bad[:3] if bad else ""), max(w[3] for w in worst) if worst else -1, "PASS" if ok else "FAIL")
print(line)
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK N-STOCK %s" % lab) if not ok else "NEGATIVE CONTROL BROKEN N-STOCK %s" % lab)
json.dump(dict(line=line, slice_sha256=sha, layers=worst), open(f"a2/b8/nstock-{lab}.json", "w"), indent=0)
