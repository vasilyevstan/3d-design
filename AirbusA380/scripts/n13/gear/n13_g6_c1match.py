#!/usr/bin/env python3
"""N13 g6 C1-MATCH (amend5 C10): fork OUTER surface in body Z <= 5.30 vs the N12 lower, <= 1e-4 mm both ways, eye-bore surface
excluded (faces with |n_y| < 0.5 within r <= 1.38 + dr + 0.01 of the eye axis; the side faces of the eye stay in). Surface
sampled (200k pts per mesh + all vertices). Controls (must FAIL): 0.05 X shift; 0.03 outward bump (outer points within 0.30 of
a chosen outer point pushed 0.03 along their normal). usage: n13_g6_c1match.py OUT"""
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
    bore = (r <= R0 + DR[nm] + 0.01) & (np.abs(n[:, 1]) < 0.5)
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
    emit("GATE C1-MATCH v2(C10) %s fork outer surface (bore dr %.3f excluded: %d / %d pts) vs N12 lower, body Z <= 5.30: %.3e / %.3e mm "
         "(<= 1e-4) -> %s" % (nm, DR[nm], bf, br, a, b, "PASS" if ok else "FAIL"))
    if not ok:
        dr_ = d(pr, f); badp = pr[dr_ > 1e-4]; ex, ez = EYE[nm[0]]
        rb = np.hypot(badp[:, 0] - ex, badp[:, 2] - ez)
        mouth = np.hypot(pr[:, 0] - ex, pr[:, 2] - ez) <= R0 + DR[nm] + 0.01
        b2 = float(dr_[~mouth].max()); a2 = float(d(pf[np.hypot(pf[:, 0] - ex, pf[:, 2] - ez) > R0 + DR[nm] + 0.01], r).max())
        emit("INFO C1-MATCH %s differing N12 points: %d, all at r %.4f..%.4f about the eye axis (side-face annulus of the eye mouth "
             "removed by the ruled +%.3f bore); with the whole r <= %.3f eye region excluded (all normals): %.3e / %.3e -> %s" % (
                 nm, len(badp), rb.min(), rb.max(), DR[nm], R0 + DR[nm] + 0.01, a2, b2, "PASS" if max(a2, b2) <= 1e-4 else "FAIL"))
    c = max(float(d(pf + [0.05, 0, 0], r).max()), float(d(pr - [0.05, 0, 0], f).max()))
    emit("CONTROL C1-MATCH %s fork shifted 0.05: %.3e -> %s" % (nm, c, "NEGATIVE CONTROL OK" if c > 1e-4 else "NEGATIVE CONTROL BROKEN"))
    i0 = int(np.argmin(pf[:, 2] + 10 * (np.abs(nf[:, 0]) < 0.9)))       # a low point on an X-facing outer face
    sel = np.linalg.norm(pf - pf[i0], axis=1) <= 0.30
    pb = pf.copy(); pb[sel] += 0.03 * nf[sel]
    cb = float(d(pb, r).max())
    emit("CONTROL C1-MATCH %s 0.03 outward bump on the fork outer surface (%d pts around %s): %.3e -> %s" % (
        nm, int(sel.sum()), np.round(pf[i0], 2).tolist(), cb, "NEGATIVE CONTROL OK" if cb > 1e-4 else "NEGATIVE CONTROL BROKEN"))
    res[nm] = dict(fwd=a, back=b, ok=bool(ok), shift=c, bump=cb)
(OUT / "gate-lines-c1match-g6.txt").write_text("\n".join(L) + "\n")
(OUT / "c1match-g6.json").write_text(json.dumps(res, indent=1))
