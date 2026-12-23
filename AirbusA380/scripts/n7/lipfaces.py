import sys, json, numpy as np
from pathlib import Path
R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1")
J = json.loads((R/"u11b/gates/tclip.json").read_text())
for k in ("lip BR-stand", "lip BL-stand"):
    v = J.get(k, {})
    print(k, {kk: v.get(kk) for kk in ("faces_u10", "faces_u11", "faces_common", "vol_u10", "vol_u11", "ok")})
# raw vertex-level comparison of the BL lip zone (|Y| < 9.999, CAD z band) u10 vs u11b
for nm in ("BR-stand", "BL-stand"):
    sgn = -1. if nm[1] == "L" else 1.
    a = np.load(R/"u10/units/parts"/f"{nm}-white.npz"); b = np.load(R/"u11b/units/parts"/f"{nm}-white.npz")
    def tris(d):
        v, f = np.asarray(d["v"], float), np.asarray(d["f"], int); return v[f]
    ta, tb = tris(a), tris(b)
    za = np.concatenate([ta[:, :, 2].ravel(), tb[:, :, 2].ravel()])
    def zone(t, dz):
        return (sgn*t[:, :, 1].max(1) < 9.999) & (t[:, :, 2].min(1) >= 7.80-dz) & (t[:, :, 2].max(1) <= 8.40-dz)
    for dz in (-0.075,):
        A, B = ta[zone(ta, dz)], tb[zone(tb, dz)]
        key = lambda t: tuple(sorted(tuple(np.round(p, 6)) for p in t))
        sa, sb = {key(t): t for t in A}, {key(t): t for t in B}
        onlya = [sa[k] for k in sa if k not in sb]; onlyb = [sb[k] for k in sb if k not in sa]
        print(nm, "dz", dz, "zone faces u10", len(A), "u11b", len(B), "only-u10", len(onlya), "only-u11b", len(onlyb))
        if onlya:
            Ca = np.array([t.mean(0) for t in onlya]); Cb = np.array([t.mean(0) for t in onlyb]) if onlyb else None
            print("  only-u10 centroids", np.round(Ca, 4).tolist()[:12])
            if Cb is not None:
                print("  only-u11b centroids", np.round(Cb, 4).tolist()[:12])
            # vertex coordinate differences: nearest u11b vertex to each u10-only vertex
            VB = B.reshape(-1, 3)
            for t in onlya[:12]:
                d = [float(np.min(np.linalg.norm(VB-p, axis=1))) for p in t]
                print("  u10-only tri max nearest-vertex dist %.2e" % max(d))
