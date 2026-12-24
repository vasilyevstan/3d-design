"""N11 G-STAND-SWAN per-clause controls (lead ruling S3/N11-lead-stand-swan.md). Vertex transforms of s3a/build/stand-world.stl,
no rebuild. usage: swan_ctl.py [--double]"""
import sys, hashlib, numpy as np, trimesh, shapely
from pathlib import Path
from shapely.geometry import Polygon
import os
H = Path(os.environ.get("SWAN_OUT", Path(__file__).resolve().parent)); S3A = Path(__file__).resolve().parent.parent
BD = Path(os.environ.get("SWAN_BUILD", S3A / "build")); LAB = os.environ.get("SWAN_LAB", "s3a"); H.mkdir(parents=True, exist_ok=True)
sys.argv = ["g2", str(BD), "--zk", "1.15982", "--zb", "2.70"]
src = open(S3A.parent / "src/g2_gate_swan.py").read().split("\nr, prof = measure(")[0]
g = {}; exec(compile(src, "g2_gate_swan.py", "exec"), g); measure = g["measure"]
D = "--double" in sys.argv[0:] or "--double" in __import__("os").environ.get("SWAN_ARGS", "")
base = trimesh.load(BD / "stand-world.stl", force="mesh")
def xc_at(z):
    s = base.section([0, 0, 1], [0, 0, z]); gg = shapely.union_all([Polygon(p).buffer(0) for p in s.discrete])
    return max(getattr(gg, "geoms", [gg]), key=lambda q: q.area).centroid.x
def scale_band(V, z0, z1, f):
    V = V.copy(); zs = np.round(V[:, 2], 5); k = (zs >= z0) & (zs <= z1)
    for z in np.unique(zs[k]):
        j = k & (zs == z); zz = min(max(z, base.bounds[0, 2] + 1e-4), base.bounds[1, 2] - 1e-4)
        try: c = xc_at(zz)
        except Exception: c = V[j, 0].mean()
        V[j, 0] = c + f * (V[j, 0] - c)
    return V
mag = dict(KINK=0.6, LEAN=-0.20, HEAD=0.86, BULGE=1.08)
dbl = dict(KINK=1.2, LEAN=-0.40, HEAD=0.75, BULGE=1.16)
M = dbl if D else mag
V0 = np.asarray(base.vertices)
T = {}
V = V0.copy(); V[:, 0] += M["KINK"] * np.clip((V[:, 2] - 29.0) / 2.0, 0, 1); T["KINK"] = ("b", V)
V = V0.copy(); V[:, 0] += M["LEAN"] * (np.clip(V[:, 2], 6.527, 54.08) - 6.527); T["LEAN"] = ("c", V)
T["HEAD"] = ("d1", scale_band(V0, 45.961, 1e9, M["HEAD"]))
T["BULGE"] = ("d2", scale_band(V0, 20.0, 30.0, M["BULGE"]))
r, _ = measure(str(BD / "stand-world.stl"))
for k in "abcd": print("GATE G-STAND-SWAN (%s) %s: %s -> %s" % (k, LAB, r[k][1], "PASS" if r[k][0] else "FAIL"))
print("GATE G-STAND-SWAN %s -> %s" % (LAB, "PASS" if all(v[0] for v in r.values()) else "FAIL"))
import re
for name, (cl, V) in T.items():
    o = H / ("K-%s%s" % (name, "-x2" if D else "")); o.mkdir(exist_ok=True)
    m = trimesh.Trimesh(V, base.faces, process=False); p = o / "stand-world.stl"; m.export(p)
    sha = hashlib.sha256(open(p, "rb").read()).hexdigest()
    rc, prof = measure(str(p)); txt = rc["d"][1] if cl.startswith("d") else rc[cl][1]
    if cl == "d1":
        lo, hi = map(float, re.search(r"dX on [\d.]+\.\.[\d.]+ ([\d.]+)\.\.([\d.]+)", txt).groups()); own = 9.0 <= lo and hi <= 10.5
        rd = "head chord %.2f..%.2f (in [9.0, 10.5])" % (lo, hi)
    elif cl == "d2":
        rise = float(re.search(r"max rise on \S+ (-?[\d.]+)", txt).group(1)); own = rise <= 0.0; rd = "max rise %.4f (<= 0)" % rise
    else: own = rc[cl][0]; rd = txt
    allp = all(v[0] for v in rc.values())
    print("CONTROL G-STAND-SWAN (%s) K-%s%s [%s %s]: %s -> %s; overall -> %s; %s" % (cl, name, "-x2" if D else "", "mag", M[name], rd,
          "FAIL" if not own else "PASS", "FAIL" if not allp else "PASS",
          "NEGATIVE CONTROL OK" if (not own and not allp) else "NEGATIVE CONTROL BROKEN"))
    print("   sha256 %s  other clauses: %s" % (sha, " ".join("%s=%s" % (k, "P" if v[0] else "F") for k, v in rc.items())))
