"""N15 A19: re-locate the challenger's C06 nose-yoke INFO (lay_c G1 plate line 70227, T2, Z 2.72: 2.380 mm whole-width air)
on another G1 slice. For every N-unit alloy (T2) road on the course, sample at 0.004 and mark a sample 'air' when no road of
the course below (any tool, any object) lies within w/2 (whole width unbacked); report the longest contiguous air run per road.
Same reader on both slices (not the challenger's reader: it reads the whole 2.576 road at line 70227 on lay_c as unbacked,
where C06 quoted 2.380); the point is the A19 slice reads identically at its own line number.  usage: yoke_air.py LAYOUT [Z=2.72]"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths_gear as PG
import shapely as sh
from shapely import STRtree
lay = Path(sys.argv[1]); Z = float(sys.argv[2]) if len(sys.argv) > 2 else 2.72
R = PG.load_stream(lay / "G1/G1.gcode.3mf")
m = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0) & (R["E"] > 0)
U = {u["unit"]: u for u in json.loads((lay / "layout.json").read_text())["units"]}
kN = PG.obj_of(R, U["N"]["index"]); z = np.round(R["ztop"], 4)
zs = np.unique(z[m]); zb = zs[zs < Z - 1e-6].max()
ib = np.where(m & (z == zb))[0]
tr = STRtree(sh.linestrings(np.stack([np.c_[R["x0"][ib], R["y0"][ib]], np.c_[R["x1"][ib], R["y1"][ib]]], 1)))
rows = []
for i in np.where(m & (z == Z) & (R["obj"] == kN) & (R["tool"] == 2))[0]:
    L = float(np.hypot(R["x1"][i] - R["x0"][i], R["y1"][i] - R["y0"][i])); n = max(2, int(np.ceil(L / 0.004)) + 1)
    t = np.linspace(0, 1, n); P = np.c_[R["x0"][i] + t * (R["x1"][i] - R["x0"][i]), R["y0"][i] + t * (R["y1"][i] - R["y0"][i])]
    _, d = tr.query_nearest(sh.points(P), return_distance=True, all_matches=False)
    air = d > R["w"][i] / 2; best = cur = 0
    for a in air: cur = cur + 1 if a else 0; best = max(best, cur)
    rows.append((best * L / (n - 1), int(R["line"][i]), round(L, 3), round(float(R["w"][i]), 3)))
rows.sort(reverse=True)
print("YOKE %s G1 N T2 course %.2f (below %.2f): top air runs (mm, line, road length, w): %s" % (lay, Z, zb, rows[:5]))
