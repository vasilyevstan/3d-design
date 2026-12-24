"""B12b G-FLANGE (deposited): the B10 N-shoulder flange footprint = deposited N mouth (socket air component on the first walled
layer above the land, raster as nstock2) + 0.30. Every deposited model bead whose layer lies in Z 17.7-19.875 (below the land) must keep
its edge >= 0.15 outside that footprint (stock-free >= 0.15). Supports reported apart.  usage: flange_dep.py SLICE_DIR LABEL"""
import sys, json, numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab = sys.argv[1:3]; LAND = 19.875; Z0 = 17.7
S = json.load(open("a2/b8/sockets_v3/sockets.json"))["sockets"]["N"]; AX = np.array(S["axis_point_at_enclosed_z"][:2])
a, sha, tr, spec = parse(d, "fore", (15, 40)); W = wid(a)
aux = np.array([any(k in r.lower() for k in ("support", "brim", "skirt", "tower", "purge", "flush", "travel")) for r in a["role"]])
h = .025; gx = np.arange(AX[0]-6, AX[0]+6, h); gy = np.arange(AX[1]-6, AX[1]+6, h); GX, GY = np.meshgrid(gx, gy, indexing="ij"); G = np.c_[GX.ravel(), GY.ravel()]
def pts(b, ww):
    P, E = [], []
    for r, wi in zip(b, ww):
        L = np.hypot(r["x1"]-r["x0"], r["y1"]-r["y0"]); t = np.linspace(0, 1, max(2, int(L/.01)+1))
        P.append(np.c_[r["x0"]+t*(r["x1"]-r["x0"]), r["y0"]+t*(r["y1"]-r["y0"])]); E.append(np.full(len(t), wi/2))
    return np.concatenate(P), np.concatenate(E)
zs = np.unique(a["z"]); zm = zs[zs >= 19.9].min()
m = (a["z"] == zm) & ~aux; P, E = pts(a[m], W[m])
dd, ii = cKDTree(P).query(G, distance_upper_bound=1.0); mat = np.zeros(len(G), bool); ok_ = np.isfinite(dd); mat[ok_] = dd[ok_] <= E[ii[ok_]]+0.05
air = ~mat.reshape(GX.shape); L_, _ = ndimage.label(air); hid = L_[int(round((AX[0]-gx[0])/h)), int(round((AX[1]-gy[0])/h))]; assert hid > 0
mouth = L_ == hid; fp = ndimage.distance_transform_edt(~mouth)*h <= 0.30
FP = G[fp.ravel()]; tree = cKDTree(FP)
mx = GX[mouth]; my = GY[mouth]
res = dict(label=lab, sha=sha[:12], mouth_layer_z=float(zm), mouth_bounds=[round(float(mx.min()), 3), round(float(my.min()), 3), round(float(mx.max()), 3), round(float(my.max()), 3)],
           mouth_area=round(float(mouth.sum()*h*h), 3))
for nm, sel in (("model", ~aux), ("support", aux)):
    zc = a["z"] - a["h"]/2
    k = sel & (a["z"] - a["h"] < LAND - 1e-3) & (a["z"] > Z0)        # layer overlaps Z 17.7 .. land (below the land)
    if not k.any(): res[nm+"_min"] = None; continue
    best = (9e9, None)
    for z in np.unique(a["z"][k]):
        mm = k & (a["z"] == z); Q, EQ = pts(a[mm], W[mm])
        win = (np.abs(Q[:, 0]-AX[0]) < 5) & (np.abs(Q[:, 1]-AX[1]) < 5); Q, EQ = Q[win], EQ[win]
        if not len(Q): continue
        dq, _ = tree.query(Q); inside = fp.ravel()[np.clip(((Q[:, 0]-gx[0])/h).round().astype(int), 0, len(gx)-1)*len(gy) + np.clip(((Q[:, 1]-gy[0])/h).round().astype(int), 0, len(gy)-1)]
        cl = np.where(inside, -dq, dq) - EQ
        i = int(np.argmin(cl))
        if cl[i] < best[0]: best = (float(cl[i]), [round(float(Q[i, 0]), 3), round(float(Q[i, 1]), 3), round(float(z), 3)])
    res[nm+"_min"] = round(best[0], 3); res[nm+"_at"] = best[1]
ok = res["model_min"] is None or res["model_min"] >= 0.15
res["gate"] = "PASS" if ok else "FAIL"
line = "G-FLANGE %s: deposited N mouth (layer z %.3f, bounds %s, %.3f mm2) +0.30 footprint, Z %.1f-%.3f below the land: model bead edge clearance min %s at %s (>= 0.15); supports min %s -> %s" % (
    lab, zm, res["mouth_bounds"], res["mouth_area"], Z0, LAND, res["model_min"], res.get("model_at"), res.get("support_min"), res["gate"])
print(line)
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK G-FLANGE %s" % lab) if not ok else "NEGATIVE CONTROL BROKEN G-FLANGE %s" % lab)
json.dump(dict(res, line=line), open("a2/b12b/flange-%s.json" % lab, "w"), indent=1)
