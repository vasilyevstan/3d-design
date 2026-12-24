"""B8 §1 N-STOCK (deposited) v3: per walled layer (Z 19.9 .. roof-0.06) rasterise the deposited beads (grid 0.025; a cell is material if it
lies within a bead's half-width + 0.05 of its centreline: inter-bead seams <= 0.05 fuse). The socket = the air component holding the
socket axis; stock = distance from the socket air to the nearest OTHER air cell (skin outside, any cavity, sparse-infill pockets count
as air too = conservative). PASS: >= 1.20 on every layer.  Raster window: axis +-6.
usage: nstock2.py SLICE_DIR LABEL [--hole X Y R]  (control: deletes beads within R of body XY on the mid layer -> must FAIL)"""
import sys, json, numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab = sys.argv[1:3]; S = json.load(open("a2/b8/sockets_v3/sockets.json"))["sockets"]["N"]; ROOF = S["roof_z"]
AX = np.array(S["axis_point_at_enclosed_z"][:2]); DR = float(__import__("os").environ.get("NSTOCK_DR", "0.0314"))   # wall drift X per mm Z (v2 0.0314; B14h f137: tan 8.5 = 0.149451)
a, sha, tr, spec = parse(d, "fore", (15, 40))
a = a[np.isin(a["role"], [r for r in set(a["role"]) if not any(k in r.lower() for k in ("support", "brim", "skirt", "tower", "purge", "flush", "travel"))])]
W = wid(a); zs = np.unique(a["z"]); mid = zs[np.argmin(np.abs(zs-22.0))]
HOLE = [float(x) for x in sys.argv[sys.argv.index("--hole")+1:sys.argv.index("--hole")+4]] if "--hole" in sys.argv else None
h = .025; gx = np.arange(AX[0]-6, AX[0]+6, h); gy = np.arange(AX[1]-6, AX[1]+6, h); GX, GY = np.meshgrid(gx, gy, indexing="ij"); G = np.c_[GX.ravel(), GY.ravel()]
rows = []
for z in zs:
    if not (19.9 <= z <= ROOF-0.06): continue
    m = a["z"] == z; b = a[m]; ww = W[m]; P, E = [], []
    for r, wi in zip(b, ww):
        L = np.hypot(r["x1"]-r["x0"], r["y1"]-r["y0"]); t = np.linspace(0, 1, max(2, int(L/.01)+1))
        P.append(np.c_[r["x0"]+t*(r["x1"]-r["x0"]), r["y0"]+t*(r["y1"]-r["y0"])]); E.append(np.full(len(t), wi/2))
    P = np.concatenate(P); E = np.concatenate(E)
    if HOLE and z == mid:
        k = np.hypot(P[:, 0]-HOLE[0], P[:, 1]-HOLE[1]) > HOLE[2]; P, E = P[k], E[k]
    dd, ii = cKDTree(P).query(G, distance_upper_bound=1.0); mat = np.zeros(len(G), bool); ok_ = np.isfinite(dd); mat[ok_] = dd[ok_] <= E[ii[ok_]]+0.05
    air = ~mat.reshape(GX.shape); lab_, nl = ndimage.label(air)
    c = AX+[DR*(z-19.9), 0]; ci = (int(round((c[0]-gx[0])/h)), int(round((c[1]-gy[0])/h)))
    hid = lab_[ci]; assert hid > 0, ("socket axis not in air", z)
    other = air & (lab_ != hid); dist = ndimage.distance_transform_edt(lab_ != hid)*h     # distance to the socket air
    st = float(dist[other].min()) if other.any() else 99.
    where = np.argwhere(other & (dist <= st+1e-9))[0]
    rows.append(dict(z=float(z), stock=round(st, 3), at=[round(float(gx[where[0]]), 2), round(float(gy[where[1]]), 2)], socket_area=round(float((lab_ == hid).sum()*h*h), 3)))
mn = min(rows, key=lambda r: r["stock"]); ok = mn["stock"] >= 1.20 and len(rows) > 0
line = "N-STOCK %s: moved N socket (axis X %.3f) deposited stock (socket air to any other air, sparse pockets count as air) on %d walled layers: min %.3f at z %.3f %s (>= 1.20) -> %s" % (
    lab, S["axis_point_at_enclosed_z"][0], len(rows), mn["stock"], mn["z"], mn["at"], "PASS" if ok else "FAIL")
print(line)
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK N-STOCK %s" % lab) if not ok else "NEGATIVE CONTROL BROKEN N-STOCK %s" % lab)
json.dump(dict(line=line, slice_sha256=sha, layers=rows), open(f"a2/b8/nstock-{lab}.json", "w"), indent=0)
