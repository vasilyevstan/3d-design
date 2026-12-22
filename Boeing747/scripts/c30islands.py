"""G9 floating-island check (Part Z6 / G9): per plate, per object, per course, every connected deposited region (capsule union of
all model extrusion roads of that object; tower/skirt/wipe excluded) must overlap the preceding footprint (all roads of the previous
course incl. support/raft/interface, + support roads within h + 0.21 below) by >= 0.03 mm^2.  The first course is bed-backed.
CLI: c30islands.py PROJECT PLATE[,PLATE...] [OUT_JSON]
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).parent))
import c30paths as P  # noqa: E402

MIN_OV = 0.03
NOT_MODEL = ("Custom", "Prime tower", "Skirt", "Brim", "Wipe")


def islands(R, min_ov=MIN_OV, objs=None):
    z = np.round(R["ztop"], 4)
    extr = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
    model = extr & ~P.feat_mask(R, NOT_MODEL)
    sup = P.feat_mask(R, P.SUPPORT_FEATS)
    courses = np.unique(z[model & (z > 0)])
    bad, n = [], 0
    prev_fp = None
    for ci, zc in enumerate(courses):
        cur = model & (z == zc)
        if ci == 0:
            continue
        zp = courses[ci - 1]
        h = float(np.median(R["h"][cur]))
        back = model & ((z == zp) | (sup & (z < zc - 1e-4) & (z >= zc - h - 0.21 - 1e-4)))
        fp = P.capsule_union(R, back)
        for o in np.unique(R["obj"][cur]):
            if objs is not None and int(o) not in objs:
                continue
            reg = P.capsule_union(R, cur & ~sup & (R["obj"] == o))
            if reg.is_empty:
                continue
            for g in getattr(reg, "geoms", [reg]):
                n += 1
                ov = g.intersection(fp).area if not fp.is_empty else 0.0
                if ov < min_ov:
                    c = g.centroid
                    bad.append(dict(z=float(zc), obj=int(o), name=R["names"].get(int(o)), area=round(g.area, 4), overlap=round(ov, 4),
                                    xy=[round(c.x, 3), round(c.y, 3)]))
    return bad, n


def main():
    proj = sys.argv[1]
    plates = [int(p) for p in sys.argv[2].split(",")]
    res = {}
    for pl in plates:
        R = P.load(proj, pl)
        bad, n = islands(R)
        res[pl] = dict(regions=n, floating=bad)
        print(f"plate {pl}: {n} regions, {len(bad)} floating (overlap < {MIN_OV} mm^2) {sorted(bad, key=lambda b: -b['area'])[:6]}")
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
