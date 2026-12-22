"""C30 X4: surface colour-band edges near the seam (CAD), per side, by outward rays (first hit body = surface colour)."""
import json, sys
from pathlib import Path
import numpy as np, trimesh
sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G

def load(run, grp):
    geo = json.loads((Path(run) / "geometry.json").read_text())
    return {p["stl"]: trimesh.load(Path(run) / "stl" / p["stl"]) for p in geo["parts"][grp]}

def colour(stl, full=False):
    if full: return stl[:-4]
    return stl.rsplit("_", 1)[1][:-4]

def edges(bodies, x, side, z0=0, z1=60, dz=0.005, full=False):
    zs = np.arange(z0, z1, dz)
    o = np.c_[np.full_like(zs, x), np.full_like(zs, side * 60.0), zs]
    d = np.tile([0, -side, 0.0], (len(zs), 1))
    best = np.full(len(zs), np.inf); lab = np.array([""] * len(zs), dtype=object)
    for k, m in bodies.items():
        loc, ri, _ = m.ray.intersects_location(o, d, multiple_hits=True)
        if not len(loc): continue
        t = side * 60.0 - side * loc[:, 1] if side > 0 else loc[:, 1] + 60.0
        t = np.abs(60.0 - side * loc[:, 1])
        for r in np.unique(ri):
            tt = t[ri == r].min()
            if tt < best[r]: best[r] = tt; lab[r] = colour(k, full)
    out = []
    for i in range(1, len(zs)):
        if lab[i] != lab[i - 1] and lab[i] and lab[i - 1]:
            out.append((round(float(zs[i] - dz / 2), 4), lab[i - 1], lab[i]))
    return out

if __name__ == "__main__":
    run = sys.argv[1]
    F, A = load(run, "Fuselage_Fore"), load(run, "Fuselage_Aft")
    res = {}
    for side in (1, -1):
        for dx in (-2.0, -1.0, -0.65, -0.45, 0.45, 0.65, 1.0, 2.0):
            b = F if dx < 0 else A
            res[f"{side:+d} {dx:+.2f}"] = edges(b, G.X_CUT + dx, side)
    for k, v in res.items(): print(k, v)
    if len(sys.argv) > 2: Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
