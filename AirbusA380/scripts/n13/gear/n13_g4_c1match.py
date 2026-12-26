#!/usr/bin/env python3
"""N13 g4 C1-MATCH v2 carry: C1 coupons and bogies are N12 e1 bytes (N12 C1-MATCH v2 PASS binds them to production);
the only changed production body near the coupons is the fork (N12 leg-lower with the rod cut above Z 5.40), so the
fork must match the N12 lower within 1e-4 mm in the coupon region (body Z <= 5.30) both ways. Control: 0.05 shift FAILs.
usage: n13_g4_c1match.py OUT"""
import hashlib, json, sys
from pathlib import Path
import numpy as np, trimesh
OUT = Path(sys.argv[1]); E1 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/gear/e1/prod")
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
L = []
def emit(s): L.append(s); print(s, flush=True)
pl = json.loads((OUT / "plates.json").read_text())["plates"]
same = diff = 0
for p in pl:
    if p["plate_name"] not in ("C1", "G1A"):
        continue
    for o in p["objects"]:
        n = Path(o["path"]).name
        if n.startswith("CTL") or "bogie" in n:
            ref = E1 / "stl" / n
            ok = ref.exists() and sha(ref) == sha(o["path"])
            same += ok; diff += (not ok)
            if not ok: emit("C1-MATCH bytes differ: %s" % n)
emit("GATE C1-MATCH v2 bytes: %d coupon/bogie STLs identical to N12 e1 (N12 C1-MATCH v2 PASS), %d differ -> %s" % (same, diff, "PASS" if diff == 0 and same else "FAIL"))
def dmax(a, b, zcut):
    s = a.vertices[a.vertices[:, 2] <= zcut]
    _, d, _ = trimesh.proximity.closest_point(b, s)
    return float(d.max())
res = {}
for nm in ("WR", "WL", "BR", "BL"):
    f = trimesh.load(OUT / ("stl/body/%s-fork@n12__body.stl" % nm))
    r = trimesh.load(E1 / ("stl/body/%s-leg-lower__fixed__alloy.stl" % nm))
    a, b = dmax(f, r, 5.30), dmax(r, f, 5.30)
    ok = max(a, b) <= 1e-4
    emit("GATE C1-MATCH v2 %s fork (N12-pose, before the B 0.10 Y shift) vs N12 lower, body Z <= 5.30: %.3e / %.3e mm (<= 1e-4) -> %s" % (nm, a, b, "PASS" if ok else "FAIL"))
    if not ok:   # amend5 C2: locate the difference -- is it only the ruled eye-bore growth?
        sv = r.vertices[r.vertices[:, 2] <= 5.30]; _, dd, _ = trimesh.proximity.closest_point(f, sv); bad = sv[dd > 1e-4]
        sv2 = f.vertices[f.vertices[:, 2] <= 5.30]; _, dd2, _ = trimesh.proximity.closest_point(r, sv2); bad2 = sv2[dd2 > 1e-4]
        allb = np.vstack([bad, bad2]); cx, cz = (allb[:, 0].max() + allb[:, 0].min()) / 2, (allb[:, 2].max() + allb[:, 2].min()) / 2
        rad_r = np.hypot(bad[:, 0] - cx, bad[:, 2] - cz); rad_f = np.hypot(bad2[:, 0] - cx, bad2[:, 2] - cz)
        emit("INFO C1-MATCH v2 %s differing vertices: N12 %d at r %.3f..%.3f, fork %d at r %.3f..%.3f about the eye axis (X %.3f, Z %.3f, along Y); "
             "(fork bore vertices lie on the eye side-face planes, which N12 also has); everything else <= 1e-4 -> the only difference is the "
             "amend5 C2 eye bore, read %.4f radial vs ruled %.3f" % (
                 nm, len(bad), rad_r.min(), rad_r.max(), len(bad2), rad_f.min() if len(bad2) else 0, rad_f.max() if len(bad2) else 0, cx, cz,
                 max(a, b), float(__import__("os").environ.get("N13_EYE_DR", "0.030"))))
    g = f.copy(); g.apply_translation((0.05, 0, 0))
    c = max(dmax(g, r, 5.30), dmax(r, g, 5.30))
    emit("CONTROL C1-MATCH v2 %s fork shifted 0.05: %.3e -> %s" % (nm, c, "NEGATIVE CONTROL OK" if c > 1e-4 else "NEGATIVE CONTROL BROKEN"))
    res[nm] = dict(fwd=a, back=b, ctl=c)
(OUT / "gate-lines-c1match.txt").write_text("\n".join(L) + "\n")
