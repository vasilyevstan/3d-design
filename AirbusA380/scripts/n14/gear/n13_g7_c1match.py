#!/usr/bin/env python3
"""N13 g7 C1-MATCH (amend5 C10 + C13): fork OUTER surface in body Z <= 5.30 vs the N12 lower, <= 1e-4 mm both ways, C13 exclusion:
all points with r <= r_bore(hand) + 0.005 about the eye axis (any normal, full eye length incl. both side-face mouths). Surface
sampled (200k pts per mesh + all vertices). Controls (must FAIL): 0.05 X shift; 0.03 outward bump (outer points within 0.30 of
a chosen outer point pushed 0.03 along their normal); C13 0.03 bump on the eye side face r 1.42-1.50. usage: n13_g6_c1match.py OUT"""
import json, os, sys
from pathlib import Path
import numpy as np
import trimesh
OUT = Path(sys.argv[1])
E1 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/gear/e1/prod")
EYE = dict(W=(169.975, 3.50), B=(186.355, 3.50)); R0 = 1.38
DR = dict(WR=0.0, WL=0.0, BR=0.0, BL=0.020)
for k in DR:
    DR[k] = float(os.environ.get("N13_EYE_DR_%s" % k, DR[k]))
L = []
def emit(s): L.append(s); print(s, flush=True)
def outer_pts(m, nm, seed):
    p, fi = trimesh.sample.sample_surface(m, 200000, seed=seed)
    n = m.face_normals[fi]
    p = np.vstack([p, m.vertices]); n = np.vstack([n, m.vertex_normals])
    ex, ez = EYE[nm[0]]
    r = np.hypot(p[:, 0] - ex, p[:, 2] - ez)
    bore = r <= R0 + DR[nm] + 0.005
    keep = (p[:, 2] <= 5.30) & ~bore
    return p[keep], n[keep], int(bore.sum())
def d(pts, mesh):
    _, dd, _ = trimesh.proximity.closest_point(mesh, pts); return dd
res = {}
for nm in ("WR", "WL", "BR", "BL"):
    f = trimesh.load(OUT / ("stl/body/%s-fork@n12__body.stl" % nm))
    r = trimesh.load(E1 / ("stl/body/%s-leg-lower__fixed__alloy.stl" % nm))
    pf, nf, bf = outer_pts(f, nm, 1); pr, nr, br = outer_pts(r, nm, 2)
    a = float(d(pf, r).max()); b = float(d(pr, f).max())
    ok = max(a, b) <= 1e-4
    emit("GATE C1-MATCH v2(C13) %s fork outer surface (r <= %.3f excluded: %d / %d pts) vs N12 lower, body Z <= 5.30: %.3e / %.3e mm "
         "(<= 1e-4) -> %s" % (nm, R0 + DR[nm] + 0.005, bf, br, a, b, "PASS" if ok else "FAIL"))
    c = max(float(d(pf + [0.05, 0, 0], r).max()), float(d(pr - [0.05, 0, 0], f).max()))
    emit("CONTROL C1-MATCH %s fork shifted 0.05: %.3e -> %s" % (nm, c, "NEGATIVE CONTROL OK" if c > 1e-4 else "NEGATIVE CONTROL BROKEN"))
    i0 = int(np.argmin(pf[:, 2] + 10 * (np.abs(nf[:, 0]) < 0.9)))       # a low point on an X-facing outer face
    sel = np.linalg.norm(pf - pf[i0], axis=1) <= 0.30
    pb = pf.copy(); pb[sel] += 0.03 * nf[sel]
    cb = float(d(pb, r).max())
    emit("CONTROL C1-MATCH %s 0.03 outward bump on the fork outer surface (%d pts around %s): %.3e -> %s" % (
        nm, int(sel.sum()), np.round(pf[i0], 2).tolist(), cb, "NEGATIVE CONTROL OK" if cb > 1e-4 else "NEGATIVE CONTROL BROKEN"))
    ex, ez = EYE[nm[0]]; rr = np.hypot(pf[:, 0] - ex, pf[:, 2] - ez)
    side = (np.abs(nf[:, 1]) > 0.9) & (rr >= 1.42) & (rr <= 1.50)
    ps = pf.copy(); ps[side] += 0.03 * nf[side]
    cs = float(d(ps, r).max())
    emit("CONTROL C1-MATCH %s C13 0.03 bump on the eye side face r 1.42-1.50 (%d pts): %.3e -> %s" % (
        nm, int(side.sum()), cs, "NEGATIVE CONTROL OK" if cs > 1e-4 and side.sum() > 0 else "NEGATIVE CONTROL BROKEN"))
    res[nm] = dict(fwd=a, back=b, ok=bool(ok), shift=c, bump=cb, side_bump=cs)
(OUT / "gate-lines-c1match-g7.txt").write_text("\n".join(L) + "\n")
(OUT / "c1match-g7.json").write_text(json.dumps(res, indent=1))
