"""N14 A4: TIP >= 18.0 on the deposited STAND first-layer hull (same reader as g2_gates_b10_world.py, both CGs) and the A4 control:
the same reader with the base first-layer footprint scaled 0.60 about the column axis must read <= 16.0 deg.
Column axis = centroid of the deposited stand layer 1.0 mm above the base top (world XY).
usage: n14_tip_a4.py RUN --out DIR --gear DIR"""
import sys, math
from pathlib import Path
import numpy as np
from shapely import affinity
SD = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/scripts/n12/air/stand")
fn = SD / "g2_gates_b10_world.py"; s = fn.read_text(); mk = 'control("TIP-front-cut"'
i = s.index(mk)
g = {"__name__": "tip_a4", "__file__": str(fn)}; sys.argv = [str(fn)] + sys.argv[1:] + ["--tip-min", "18", "--mass-g", "30"]
exec(compile(s[:i], str(fn), "exec"), g)
SL, hull, tip, CGX, base_top = g["SL"], g["hull"], g["tip"], g["CGX"], g["base_top"]
lay = min(SL, key=lambda L: abs(L[0] - (base_top + 1.0)))
ax = lay[2].centroid
TP = {k: tip(hull, x)[0][0] for k, x in CGX.items()}
ok = min(TP.values()) >= 18.0
print("GATE TIP-A4: deposited first-layer hull %.1f x %.1f, both CGs %s; min %.2f deg (>= 18.0; 22.52 s4a INFO) -> %s" % (
    hull.bounds[2] - hull.bounds[0], hull.bounds[3] - hull.bounds[1], {k: round(v, 2) for k, v in TP.items()}, min(TP.values()), "PASS" if ok else "FAIL"))
h6 = affinity.scale(hull, 0.60, 0.60, origin=ax)
TC = {k: tip(h6, x)[0][0] for k, x in CGX.items()}
cf = min(TC.values()) <= 16.0
print("CONTROL TIP-A4-footprint0.60: hull scaled 0.60 about the column axis (layer z %.2f centroid [%.2f, %.2f]): %s; min %.2f deg (must read <= 16.0; margin %.2f) -> %s" % (
    lay[0], ax.x, ax.y, {k: round(v, 2) for k, v in TC.items()}, min(TC.values()), 16.0 - min(TC.values()), "FAIL (as required) NEGATIVE CONTROL OK" if cf else "MISSED"))
sys.exit(0 if ok and cf else 1)
