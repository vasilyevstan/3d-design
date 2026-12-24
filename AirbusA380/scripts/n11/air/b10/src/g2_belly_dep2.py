"""N11 C01 G-LIFT v3 belly refinement (owner/conductor: refine the conservative bound, keep it conservative).
Same reader as n10 g2_belly_dep.py (bottom of the lowest deposited layer covering each body (x, y); bead capsules, flow-derived widths),
on the PUBLISHED P1F slice (n10 a2/b15/f139c, inner G-code 669ed9a8; the n10 file was read from b6/c88 c674185d), with:
  - grid step 0.05 (was 0.20);
  - SIDE samples: the boundary of every layer's covered union U_z (z <= 10, window X 155..193, |Y| <= 8), every 0.05 along the boundary,
    at heights z-h, z-h+0.05, ..., z (the slab side faces, so the staircase risers are sampled, not only the treads).
Cover radius (every point of the union-of-slabs surface in the window lies within R of a sample):
  tread point: nearest grid node of the same tread <= 0.05/sqrt2 = 0.0354, or, if its cell straddles the tread edge, the edge is <= 0.0707
  away in XY and that edge is sampled every 0.05 along and 0.05 in height -> <= sqrt(0.0707^2 + 0.025^2 + 0.025^2) = 0.0791;
  riser point: <= sqrt(0.025^2 + 0.025^2) = 0.0354.  R = 0.080.
usage: g2_belly_dep2.py OUT.npz [VARIANT_DIR] [STEP]"""
import sys, json
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import LineString
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air/work")
import a0_parse as P
out = Path(sys.argv[1])
d = sys.argv[2] if len(sys.argv) > 2 else "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air/a2/b15/f139c"
ST = float(sys.argv[3]) if len(sys.argv) > 3 else 0.05
a, gsha, tr, spec = P.parse(d, "fore", (150.0, 196.0))
aux = P.is_aux(a); W = P.wid(a)
GX = np.arange(156.0, 192.0001, ST); GY = np.arange(-7.0, 7.0001, ST)
X, Y = np.meshgrid(GX, GY, indexing="ij"); zb = np.full(X.size, np.nan)
zs = sorted(set(np.round(a["z"], 3))); used = []; side = []
for z in zs:
    if z > 10.0: break
    k = (np.round(a["z"], 3) == z) & ~aux
    if not k.any(): continue
    h = float(np.median(a["h"][k]))
    caps = [LineString([(x0, y0), (x1, y1)]).buffer(w / 2, quad_segs=8)
            for x0, y0, x1, y1, w in zip(a["x0"][k], a["y0"][k], a["x1"][k], a["y1"][k], W[k])
            if abs(x0 - x1) + abs(y0 - y1) > 1e-6 and min(x0, x1) < 193 and max(x0, x1) > 155 and min(abs(y0), abs(y1)) < 8]
    if not caps: continue
    U = sh.union_all(caps)
    cov = sh.contains_xy(U, X.ravel(), Y.ravel()); new = cov & np.isnan(zb); zb[new] = z - h
    used.append((float(z), h, int(new.sum())))
    hs = np.unique(np.r_[np.arange(z - h, z, 0.05), z])
    for ln in getattr(U.boundary, "geoms", [U.boundary]):
        L = ln.length; n = max(int(np.ceil(L / 0.05)), 1); pp = np.array([ln.interpolate(s).coords[0] for s in np.linspace(0, L, n + 1)])
        pp = pp[(pp[:, 0] >= 155.0) & (pp[:, 0] <= 193.0) & (np.abs(pp[:, 1]) <= 8.0)]
        if len(pp): side.append(np.c_[np.repeat(pp, len(hs), 0), np.tile(hs, len(pp))])
side = np.vstack(side) if side else np.zeros((0, 3))
np.savez_compressed(out, GX=GX, GY=GY, zb=zb.reshape(X.shape), gsha=gsha, side=side, R=0.080, step=ST)
json.dump(dict(gcode_sha=gsha, variant=d, step=ST, R=0.080, n_side=len(side), layers=used, transforms=tr), open(out.with_suffix(".json"), "w"), indent=1)
print("belly dep2: step %.3f grid nan %d of %d, side samples %d, layers %d, sha %s" % (ST, int(np.isnan(zb).sum()), zb.size, len(side), len(used), gsha[:16]))
