"""b15 C07 (conductor 19:45): with the bay support blocked, do the N land ring and the socket-void roof print unsupported, and is the land flat
for seating?  Deposited, on the packed fore slice.
For the land layer (first layer above Z 19.875 over the bay) and the socket roof layer (first layer above the void roof):
  - model bead samples (0.02) in the region; a sample is SUPPORTED if the layer below has model material within its half width + 0.05
    (support beads are reported apart, they must be 0 in the bay);
  - for unsupported samples: in-layer distance to the nearest supported sample = cantilever reach; a bead whose both ends are supported
    is a BRIDGE (span = its length over air);
  - seat coverage: fraction of the B10 flange footprint (deposited mouth +0.30 ring, here the r8 N-leg section at Z 19.80 minus the
    deposited mouth) covered by land-layer beads (within half width + 0.05).
LAND-SEAT gate: seat coverage >= 98 %, every unsupported land sample is on a bridge anchored at both ends with span <= 5.0 or within
0.80 of an anchor (short overhang), no support bead under the land in the bay; ROOF: same rule.  Land sag (deposited): the land-layer
bead heights from flow (ew -> h) are reported; deposited land Z = layer top - h; flatness = max-min of that bottom over the seat.
usage: land_roof.py FORE_DIR LABEL LEG_WHITE [--drop-land-beads R]  (control: delete land beads within R of the seat centre -> FAIL)"""
import sys, json, math, numpy as np, trimesh, shapely
from scipy.spatial import cKDTree
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab, legw = sys.argv[1:4]
DROP = float(sys.argv[sys.argv.index("--drop-land-beads")+1]) if "--drop-land-beads" in sys.argv else None
LAND = 19.875; ROOF = 24.41
a, sha, tr, spec = parse(d, "fore", (20.0, 33.0)); W = wid(a)
aux = np.array([any(k in r.lower() for k in ("support", "brim", "skirt", "tower", "purge", "flush", "custom")) for r in a["role"]])
issup = np.array(["support" in r.lower() for r in a["role"]])
def samples(rows, ww):
    P, E, I = [], [], []
    for i, (r, wi) in enumerate(zip(rows, ww)):
        L = math.hypot(r["x1"]-r["x0"], r["y1"]-r["y0"]); t = np.linspace(0, 1, max(2, int(L/.02)+1))
        P.append(np.c_[r["x0"]+t*(r["x1"]-r["x0"]), r["y0"]+t*(r["y1"]-r["y0"])]); E.append(np.full(len(t), wi/2)); I.append(np.full(len(t), i))
    return (np.concatenate(P), np.concatenate(E), np.concatenate(I)) if P else (np.zeros((0, 2)), np.zeros(0), np.zeros(0, int))
zs = np.unique(a["z"])
leg = trimesh.load(legw); sec = leg.section([0, 0, 1], [0, 0, LAND-0.075])
foot = shapely.union_all([shapely.Polygon(p) for p in sec.discrete]) if sec is not None else None
def layer(zt, box):
    m = (np.abs(a["z"]-zt) < 1e-4) & ~aux & (a["x0"] > box[0]) & (a["x0"] < box[1]) & (np.abs(a["y0"]) < box[2])
    return a[m], W[m]
res = dict(label=lab, sha=sha[:12])
for name, z0, box in (("land", LAND, (24.5, 30.5, 3.6)), ("roof", ROOF, (25.8, 29.2, 2.2))):
    zt = min(z for z in zs if z-0.12 >= z0-0.005); zp = max(z for z in zs if z < zt-1e-6); zb = round(zt-0.12, 3)
    cur, cw = layer(zt, box); below, bw = layer(zp, (box[0]-1, box[1]+1, box[2]+1))
    sb = issup & (np.abs(a["z"]-zp) < 1e-6) & (a["x0"] > box[0]) & (a["x0"] < box[1]) & (np.abs(a["y0"]) < box[2])
    P, E, I = samples(cur, cw)
    if DROP is not None and name == "land":
        k = np.hypot(P[:, 0]-27.49, P[:, 1]) > DROP; P, E, I = P[k], E[k], I[k]
    Q, F, _ = samples(below, bw)
    dd, ii = cKDTree(Q).query(P) if len(Q) else (np.full(len(P), 9.), None)
    sup_ = dd <= (F[ii] if len(Q) else 0)+0.05
    reach = np.zeros(len(P))
    wide, ww_ = layer(zt, (15.0, 34.0, 6.0)); PW, EW, _ = samples(wide, ww_); QW, FW, _ = samples(*layer(zp, (14.0, 35.0, 7.0)))
    dW, iW = cKDTree(QW).query(PW); anc = PW[dW <= FW[iW]+0.05]   # anchors = supported samples anywhere on the layer (not only in the box)
    if (~sup_).any() and len(anc):
        reach[~sup_] = cKDTree(anc).query(P[~sup_])[0]
    elif (~sup_).any(): reach[~sup_] = 9.
    # per bead: bridge if both ends supported; span = unsupported length
    beads = []
    for i in np.unique(I[~sup_]):
        k = I == i; s = sup_[k]; L = math.hypot(cur[i]["x1"]-cur[i]["x0"], cur[i]["y1"]-cur[i]["y0"])
        beads.append(dict(role=str(cur[i]["role"]), both_ends=bool(s[0] and s[-1]), span=round(L*(1-s.mean()), 3), reach=round(float(reach[k].max()), 3),
                          at=[round(float(cur[i]["x0"]), 2), round(float(cur[i]["y0"]), 2)]))
    bad = [b for b in beads if not ((b["both_ends"] and b["span"] <= 5.0) or b["reach"] <= 0.80)]
    r = dict(layer_top=round(float(zt), 3), layer_bottom=zb, n_samples=int(len(P)), n_unsupported=int((~sup_).sum()),
             max_reach=round(float(reach.max()), 3) if len(P) else None, roles_unsupported=sorted({b["role"] for b in beads}),
             max_bridge_span=max([b["span"] for b in beads if b["both_ends"]], default=0.0), n_bad=len(bad), bad=bad[:6],
             support_beads_below=int(sb.sum()))
    if name == "land" and foot is not None:
        G = []
        x0, y0, x1, y1 = foot.bounds; X, Y = np.meshgrid(np.arange(x0, x1, .025), np.arange(y0, y1, .025)); g = np.c_[X.ravel(), Y.ravel()]
        g = g[shapely.contains_xy(foot, g[:, 0], g[:, 1])]
        # seat = flange footprint minus the deposited mouth (air on the land layer inside the socket section)
        dg, ig = cKDTree(P).query(g); cov = dg <= E[ig]+0.05
        mouth = shapely.Polygon(json.load(open("a2/b8/sockets_v3/sockets.json"))["sockets"]["N"]["profile_xy"]).buffer(0.30)
        seat = ~shapely.contains_xy(mouth, g[:, 0], g[:, 1])
        r["seat_cells"] = int(seat.sum()); r["seat_coverage"] = round(float(cov[seat].mean()), 4) if seat.any() else None
        hh = cur["h"]; r["land_bottom_dep"] = [round(float((cur["z"]-hh).min()), 3), round(float((cur["z"]-hh).max()), 3)]
        r["land_flatness"] = round(float((cur["z"]-hh).max()-(cur["z"]-hh).min()), 3)
        r["unsupported_in_seat_frac"] = round(float((~sup_[np.array([shapely.contains_xy(foot, p[0], p[1]) and not shapely.contains_xy(mouth, p[0], p[1]) for p in P])]).mean()), 3) if len(P) else None
    r["gate"] = "PASS" if (r["n_bad"] == 0 and r["support_beads_below"] == 0 and (name != "land" or (r.get("seat_coverage") or 0) >= 0.98)) else "FAIL"
    res[name] = r
json.dump(res, open(f"a2/b15/gates/landroof-{lab}.json", "w"), indent=1)
for n in ("land", "roof"):
    r = res[n]
    print(("G-LAND-SEAT" if n == "land" else "G-NROOF") + f" {lab}: layer {r['layer_bottom']}-{r['layer_top']}: {r['n_unsupported']}/{r['n_samples']} samples over air"
          f" (roles {r['roles_unsupported']}), max bridge span {r['max_bridge_span']} (<= 5.0 anchored both ends), max cantilever reach {r['max_reach']},"
          f" bad {r['n_bad']} (== 0), support beads under {r['support_beads_below']} (== 0)"
          + (f", seat coverage {r.get('seat_coverage')} (>= 0.98), deposited land bottom {r.get('land_bottom_dep')} flatness {r.get('land_flatness')}" if n == "land" else "")
          + f" -> {r['gate']}")
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK %s" % lab) if res["land"]["gate"] == "FAIL" else "NEGATIVE CONTROL BROKEN %s" % lab)
