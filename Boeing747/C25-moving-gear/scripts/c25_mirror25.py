"""§25.16b mirror gate: each R object (E and L) must be the exact mirror of the frozen w06 L object.
usage: c25_mirror25.py LDIR RDIR  (pilot slice/ dirs hold <leg>[_E]-1.stl in the bed frame as sent to Bambu)
Gate per object pair: |dV| <= .001 mm^3; after mirror (x or y, best) + centroid alignment + rigid ICP, the surface
distance p99 and max over 20k samples (both directions) <= .005. Control: unmirrored L placed at the R station must FAIL."""
import sys, numpy as np, trimesh as tm
from pathlib import Path
from scipy.spatial import cKDTree
L, R = Path(sys.argv[1]), Path(sys.argv[2])

def load(p):
    m = tm.load(p, force="mesh"); m.merge_vertices(); return m

def dist(a, b, n=20000, seed=1):
    np.random.seed(seed); pa = a.sample(n); pb = b.sample(n)
    ca, _, _ = tm.proximity.closest_point(b, pa); cb, _, _ = tm.proximity.closest_point(a, pb)
    d = np.r_[np.linalg.norm(pa - ca, axis=1), np.linalg.norm(pb - cb, axis=1)]
    return float(np.percentile(d, 99)), float(d.max())

def fit1(a, b, mirror, qz):
    a = a.copy()
    if mirror is not None:
        S = np.eye(4); S[mirror, mirror] = -1; a.apply_transform(S); a.invert()
    a.apply_transform(tm.transformations.rotation_matrix(np.radians(qz), [0, 0, 1], a.center_mass))
    a.apply_translation(b.center_mass - a.center_mass)
    M, _, cost = tm.registration.icp(a.sample(6000), b, max_iterations=60, reflection=False, scale=False)
    a.apply_transform(M)
    return a, M, cost

def fit(a, b, mirror):
    # §25.17b: R Wing may be turned by a multiple of 90 deg about the vertical (bore) axis; seed ICP with each
    best = None
    for qz in (0, 90, 180, 270):
        am, M, c = fit1(a, b, mirror, qz)
        if best is None or c < best[2]: best = (am, M, c)
    return best[0], best[1]

ok_all = True; ctl_fail = True
for fam in ("Wing", "Body"):
    legctl = []
    for suf in ("_E", ""):
        a = load(L / f"Leg_L_{fam}{suf}-1.stl"); b = load(R / f"Leg_R_{fam}{suf}-1.stl")
        dV = abs(abs(a.volume) - abs(b.volume))
        best = None
        for mi in (0, 1):
            am, M = fit(a, b, mi); p99, mx = dist(am, b)
            if best is None or p99 < best[1]: best = (mi, p99, mx, np.linalg.norm(M[:3, 3]))
        ok = dV <= .001 and best[1] <= .005 and best[2] <= .005
        ok_all &= ok
        print(f"MIRROR {'PASS' if ok else 'FAIL'} Leg_R_{fam}{suf or '_L'} |dV| {dV:.6f} (<=.001) mirror axis {'xy'[best[0]]} ICP p99 {best[1]:.5f} max {best[2]:.5f} (<=.005) residual shift {best[3]:.4f}")
        au, _ = fit(a, b, None); p99, mx = dist(au, b)
        legctl.append((suf or "_L", p99, mx, not (p99 <= .005 and mx <= .005)))
    cf = any(c[3] for c in legctl); ctl_fail &= cf
    print(f"  {'NEGATIVE CONTROL OK' if cf else 'CONTROL DID NOT FAIL'} unmirrored Leg_L_{fam} (E+L pair) at the R station: " +
          "; ".join(f"{o} ICP p99 {a:.4f} max {b:.4f} -> {'FAIL' if c else 'pass (axisymmetric E)'}" for o, a, b, c in legctl) +
          f" -> leg {'FAIL' if cf else 'PASS'}")
print("MIRROR25", "PASS" if ok_all else "FAIL", "| controls", "OK" if ctl_fail else "BROKEN")
sys.exit(0 if ok_all and ctl_fail else 1)
