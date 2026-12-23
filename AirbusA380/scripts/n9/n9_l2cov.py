"""diagnostic: where do the L2' (c) differing host-coverage columns sit (N7 vs candidate)"""
import sys, inspect, json
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N9")
import l2_probe as L
src = inspect.getsource(L.shoulder_probe).replace("    return grid", "    d=projected&(np.isfinite(za)^np.isfinite(zb)); grid['diff_cols']=[[*xy[i].tolist(), None if np.isnan(za[i]) else float(za[i]), None if np.isnan(zb[i]) else float(zb[i]), float(zh[i])] for i in np.flatnonzero(d)]\n    return grid")
exec(src, L.__dict__)
n7, cand, u11b = map(Path, sys.argv[1:4])
A, ls, *_ = L.read(n7); B, *_ = L.read(cand); p4 = L.p4stock(n7, u11b)
G = L.gears(A, B, ls, p4)
for s, v in G.items():
    w = v["frozen_p4_shoulder"]; print(s, "cols", w["bilateral_projected_cols"], "diff", w["differing_host_coverage"])
    for c in w["diff_cols"]: print("   xy %.3f %.3f  N7 land z %s  cand %s  shoulder z %.3f" % (c[0], c[1], c[2], c[3], c[4]))
