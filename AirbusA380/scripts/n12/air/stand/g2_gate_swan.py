"""G-STAND-SWAN (shape critic r2 section 3.2.5) on stand-world.stl, with s1 as the negative control.
Sections every 0.5 on Z 4..48 (largest polygon of the section). Xc = area centroid X, dX = X chord (max-min).
lean(Z) = atan(dXc/dZ) (central difference; negative = the neck goes forward (-X) going up).
(a) lean in [-40.0, -0.5] for every Z in 8..45 and min(lean) <= -30.0
(b) max |d lean / dZ| <= 8.0 deg/mm on Z 6..47
(c) front (xmin) and aft (xmax) wall angles atan(dx/dZ) within +-45.0 of vertical on Z 6..47
(d) dX(4) in [20, 27]; dX non-increasing on 6..38 (each 0.5 step: no rise > 0.02 tessellation tolerance... none: strict <= 0) and
    dX(6) - dX(38) >= 6.0; dX in [9.0, 10.5] on Z 40..45 (conductor band: critic 7.5-11.0 narrowed by lead >= 9.0 and conductor <= 10.5)
usage: g2_gate_swan.py RUN [--ctl CTLRUN]"""
import sys, math, numpy as np, trimesh, shapely
from shapely.geometry import Polygon
run = sys.argv[1]
ZB = float(sys.argv[sys.argv.index("--zb") + 1]) if "--zb" in sys.argv else 2.70     # N11 B15: band edges map zb + (Z - zb) * zk
ZK = float(sys.argv[sys.argv.index("--zk") + 1]) if "--zk" in sys.argv else 1.0
mz = (lambda v: v) if ZK == 1.0 else (lambda v: np.round(ZB + (v - ZB) * ZK, 3))
ctl = sys.argv[sys.argv.index("--ctl") + 1] if "--ctl" in sys.argv else None


def measure(stl):
    m = trimesh.load(stl, force="mesh")
    Z = np.round(np.arange(4.0, 48.0 + 1e-9, 0.5), 3); Z = mz(Z); xc, xmin, xmax = [], [], []
    for z in Z:
        s = m.section([0, 0, 1], [0, 0, z])
        polys = [Polygon(p) for p in s.discrete] if s is not None else []
        # union of all closed rings (outer ring and holes) -> keep the largest connected solid
        g = shapely.union_all([p.buffer(0) for p in polys])
        g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
        xc.append(g.centroid.x); b = g.bounds; xmin.append(b[0]); xmax.append(b[2])
    xc, xmin, xmax = map(np.array, (xc, xmin, xmax)); dX = xmax - xmin
    lean = np.degrees(np.arctan(np.gradient(xc, Z)))
    dlean = np.abs(np.diff(lean) / np.diff(Z)); zm = 0.5 * (Z[1:] + Z[:-1])
    wf = np.degrees(np.arctan(np.diff(xmin) / np.diff(Z))); wa = np.degrees(np.arctan(np.diff(xmax) / np.diff(Z)))
    r = {}
    k = (Z >= mz(8.0) - 1e-9) & (Z <= mz(45.0) + 1e-9)
    r["a"] = (bool(lean[k].max() <= -0.5 and lean[k].min() >= -40.0 and lean[k].min() <= -30.0),
              "lean on Z %g..%g:" % (mz(8.0), mz(45.0)) + " min %.2f at z %.1f, max %.2f at z %.1f (in [-40, -0.5], min <= -30)" % (lean[k].min(), Z[k][np.argmin(lean[k])], lean[k].max(), Z[k][np.argmax(lean[k])]))
    kb = (zm >= mz(6.0)) & (zm <= mz(47.0))
    r["b"] = (bool(dlean[kb].max() <= 8.0), "max |dlean/dZ| on Z %g..%g:" % (mz(6.0), mz(47.0)) + " %.2f deg/mm at z %.2f (<= 8.0)" % (dlean[kb].max(), zm[kb][np.argmax(dlean[kb])]))
    wmax = np.maximum(np.abs(wf), np.abs(wa))
    r["c"] = (bool(wmax[kb].max() <= 45.0), "wall angles on Z %g..%g:" % (mz(6.0), mz(47.0)) + " front %.2f..%.2f, aft %.2f..%.2f; max |angle| %.2f at z %.2f (<= 45)" % (
        wf[kb].min(), wf[kb].max(), wa[kb].min(), wa[kb].max(), wmax[kb].max(), zm[kb][np.argmax(wmax[kb])]))
    i4, i6, i38 = [int(np.argmin(np.abs(Z - v))) for v in (mz(4.0), mz(6.0), mz(38.0))]
    seg = dX[i6:i38 + 1]; rise = float(np.diff(seg).max())
    kd = (Z >= mz(40.0) - 1e-9) & (Z <= mz(45.0) + 1e-9)
    r["d"] = (bool(20.0 <= dX[i4] <= 27.0 and rise <= 0.0 and dX[i6] - dX[i38] >= 6.0 and dX[kd].min() >= 9.0 and dX[kd].max() <= 10.5),
              ("dX(%g) %%.2f in [20,27]; max rise on %g..%g %%.4f (<= 0); dX(%g)-dX(%g) %%.2f (>= 6); dX on %g..%g %%.2f..%%.2f (in [9.0, 10.5])" % (mz(4.0), mz(6.0), mz(38.0), mz(6.0), mz(38.0), mz(40.0), mz(45.0))) % (
                  dX[i4], rise, dX[i6] - dX[i38], dX[kd].min(), dX[kd].max()))
    return r, dict(Z=Z.tolist(), lean=lean.round(3).tolist(), dX=dX.round(3).tolist())


r, prof = measure(run + "/stand-world.stl")
for k in "abcd": print("GATE G-STAND-SWAN (%s) %s: %s -> %s" % (k, run, r[k][1], "PASS" if r[k][0] else "FAIL"))
print("GATE G-STAND-SWAN %s -> %s" % (run, "PASS" if all(v[0] for v in r.values()) else "FAIL"))
if ctl:
    rc, _ = measure(ctl + "/stand-world.stl")
    for k in "abcd":
        print("CONTROL G-STAND-SWAN (%s) %s: %s -> %s" % (k, ctl, rc[k][1], "FAIL (as required) NEGATIVE CONTROL OK" if not rc[k][0] else "PASS -> NEGATIVE CONTROL BROKEN"))
import json; json.dump(dict(gate={k: v for k, v in r.items()}, profile=prof), open(run + "/../gates-%s-swan.json" % run.rstrip("/").split("/")[-1], "w"), indent=1)
