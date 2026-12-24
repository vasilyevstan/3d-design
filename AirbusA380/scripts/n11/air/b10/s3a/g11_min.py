"""N11 B15-STAND G11 G-STAND-MIN: XZ-projected stand area above the base top (union of the projected triangles of stand-world.stl,
clipped to z >= TB) vs N10 s2c, same reader; cap 1.22x. Control: the s3a silhouette X-scaled 1.10 about the neck centreline
(build.json neck.centreline, interpolated in z; constant above/below) must FAIL.  usage: g11_min.py S3A_DIR S2C_DIR"""
import sys, json, numpy as np, trimesh, shapely
from shapely.geometry import Polygon, box


def area(d, sx=1.0):
    m = trimesh.load(d + "/stand-world.stl", force="mesh"); B = json.load(open(d + "/build.json")); TB = B["base"]["thickness"]
    T = m.triangles[:, :, [0, 2]].copy()
    if sx != 1.0:
        cl = np.array(B["neck"]["centreline"]); cl = cl[np.argsort(cl[:, 1])]
        xc = np.interp(T[:, :, 1], cl[:, 1], cl[:, 0]); T[:, :, 0] = xc + (T[:, :, 0] - xc) * sx
    keep = T[:, :, 1].max(1) > TB
    polys = [Polygon(t) for t in T[keep]]; polys = [p.buffer(1e-4) for p in polys if p.area > 1e-12]
    u = shapely.union_all(polys) & box(-1e3, TB, 1e3, 1e3)
    return u.area


a3, a2 = area(sys.argv[1]), area(sys.argv[2]); ac = area(sys.argv[1], 1.10)
print("GATE G-STAND-MIN: XZ-projected area above the base top: s3a %.1f mm2 / s2c %.1f mm2 = %.3f (<= 1.22) -> %s" % (a3, a2, a3 / a2, "PASS" if a3 / a2 <= 1.22 else "FAIL"))
print("CONTROL G-STAND-MIN-x1.10: s3a X-scaled 1.10 about the neck centreline %.1f mm2 = %.3f -> %s" % (ac, ac / a2, "FAIL (as required) NEGATIVE CONTROL OK" if ac / a2 > 1.22 else "PASS -> NEGATIVE CONTROL BROKEN"))
