"""G-FIN-TILE (FINAL-H H1), STL gate on the exported fin colour volumes.

At every 0.24 fin layer mid-z 27.86 ... 54.18 (aircraft frame):
  * the union of the Fuselage volume sections equals the outer fin section (its hole-filled exterior):
    deficit <= 0.02 mm2 per layer;
  * no gap between neighbouring colour volumes: any two non-white section parts (different colour volumes, or
    separate islands of one volume) are either abutting (distance < 0.01) or >= 0.70 apart (B3: every colour
    segment and white separator >= 0.70 along the chord). A distance 0.01 <= d < 0.70 is a white sliver the
    slicer drops (run3: 0.10 at z 31.70 Fuselage_19/18, 0.03 at z 30.26 Fuselage_20/18).
Usage: python gtile_c29.py <stl dir> [--control]   (--control: expect FAIL, used on the run3 STLs)
"""
import sys, glob, os, warnings, json
import numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
warnings.filterwarnings("ignore")

DEF_MAX, GAP_LO, GAP_HI = 0.02, 0.01, 0.70


def section(m, z):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None:
        return Polygon()
    p, _ = s.to_planar(to_2D=trimesh.transformations.translation_matrix([0, 0, -z]), check=False)
    polys = list(p.polygons_full)
    return unary_union(polys) if polys else Polygon()


def parts(g):
    if g.is_empty:
        return []
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def run(stl_dir, label=""):
    files = sorted(glob.glob(os.path.join(stl_dir, "Fuselage_*.stl")))
    ms = {}
    for f in files:
        m = trimesh.load(f)
        if m.bounds[1][2] > 27.8 and m.bounds[1][0] > 140:
            ms[os.path.basename(f)[:-4]] = m
    white = [k for k in ms if k.endswith("Porcelain")]
    zs = [round(27.86 + .24 * k, 4) for k in range(200) if 27.86 + .24 * k <= 54.18 + 1e-6] + [54.18]
    fails, worst_def, worst_gap = [], 0., None
    for z in zs:
        secs = {k: section(m, z) for k, m in ms.items()}
        secs = {k: v for k, v in secs.items() if not v.is_empty and v.area > 1e-6}
        if not secs:
            fails.append((z, "empty layer")); continue
        U = unary_union(list(secs.values()))
        outer = unary_union([Polygon(q.exterior) for q in parts(U)])
        deficit = outer.area - U.area
        worst_def = max(worst_def, deficit)
        if deficit > DEF_MAX:
            fails.append((z, f"deficit {deficit:.4f} mm2"))
        col = [(k, i, q) for k, v in secs.items() if k not in white for i, q in enumerate(parts(v))]
        for a in range(len(col)):
            for b in range(a + 1, len(col)):
                d = col[a][2].distance(col[b][2])
                if GAP_LO <= d < GAP_HI:
                    fails.append((z, f"gap {d:.3f} {col[a][0]}/{col[b][0]}"))
                    if worst_gap is None or d > worst_gap[0]:
                        worst_gap = (d, z, col[a][0], col[b][0])
    print(f"G-FIN-TILE{label}: {len(zs)} layers z {zs[0]}-{zs[-1]}, volumes {sorted(ms)}; max deficit {worst_def:.4f} mm2 "
          f"(<= {DEF_MAX}); gap layers {len({f[0] for f in fails if f[1].startswith('gap')})}; failures {len(fails)}"
          + (f"; first {fails[:4]}" if fails else ""))
    return fails


if __name__ == "__main__":
    d = sys.argv[1]
    if "--control" in sys.argv:
        f = run(d, " CONTROL (run3 STLs)")
        need = {31.70: "Fuselage_19", 30.26: "Fuselage_20"}
        zf = {z for z, _ in f}
        ok = all(any(abs(z - zc) < .13 and "gap" in m and "Fuselage_18" in m for z, m in f) for zc in need)
        hits = [(z, m) for z, m in f if any(abs(z - zc) < .13 for zc in need)]
        print(f"G-FIN-TILE control hits near z 31.70/30.26: {hits}")
        if not ok:
            print("G-FIN-TILE NEGATIVE CONTROL BROKEN: run3 does not fail at z 31.70 and 30.26"); sys.exit(1)
        print("NEGATIVE CONTROL OK: G-FIN-TILE run3 STLs fail at z 31.70 (Fuselage_19/18) and z 30.26 (Fuselage_20/18)")
    else:
        f = run(d)
        print("G-FIN-TILE: " + ("PASS" if not f else "FAIL"))
        sys.exit(1 if f else 0)
