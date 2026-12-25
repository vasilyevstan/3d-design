"""C31b: regenerate the lead's FINAL-D control polygons (review/lead/finald/polys.json, deleted with the C31 scratch folder).

Usage: PY c31finald_polys.py [OUT.json]      (default Boeing747/data/finald_polys.json)

The lead's original script (conductor events, review/lead/finald, FINAL-D) verbatim in its geometry: wing unit frame, 53.0 deg,
leg dw 0.35. Keys used by c31gstop.py: 'xbar' (G-LEAF control: full-width crossbar) and 'pfr_2.60' (G-T1m control: full-corridor
PFR block); 'pfr_3.02' / 'pfr_2.78' are written for completeness (same loop in the original).
"""
import json
import math
import os
import sys

from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient


def polys():
    c, s = math.cos(math.radians(53.0)), math.sin(math.radians(53.0))

    def P(u, w, dw=0.35):
        return (c * u + s * (w + dw), -s * u + c * (w + dw))
    out = {}
    for wb in (3.02, 2.78, 2.60):
        g = Polygon([P(1.0, -3.0), P(1.0, wb), P(9.0, wb), P(9.0, -3.0)]).intersection(box(1.80, 0.80 - 2.49375, 4.6, 2.50625))
        out["pfr_%.2f" % wb] = list(orient(g).exterior.coords)[:-1]
    xb = Polygon([P(1.15, 4.36 - 0.35), P(1.15, 4.86 - 0.35), P(1.95, 4.86 - 0.35), P(1.95, 4.36 - 0.35)])
    out["xbar"] = list(orient(xb).exterior.coords)[:-1]
    return out


if __name__ == "__main__":
    dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data",
                                                             "finald_polys.json")
    out = polys()
    json.dump(out, open(dst, "w"), indent=1)
    print("finald polys ->", os.path.normpath(dst), {k: len(v) for k, v in out.items()})
