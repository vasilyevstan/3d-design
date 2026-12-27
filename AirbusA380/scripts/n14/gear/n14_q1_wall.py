#!/usr/bin/env python3
"""N14 amend3 Q1 reader (frozen with the integration readers): G-WALL-S continuous boundary. Per deposited layer of each main-gear tube
(all tube layers), the exact polygon-to-polygon minimum distance between the deposited bore ring (the interior ring containing the
bore axis) and the outer boundary of the same deposited polygon; no resampling (shapely LineString.distance). Limit >= 0.45.
Controls: (a) CONTROL_RUN (run2) WL must read ~0.434 and FAIL; (b) a planted local bore bulge (bore ring pushed 0.08 radially
outward over a 0.50 arc centred on the minimum's bore endpoint, one layer, on the new deposit) must read <= 0.42.
usage: n14_q1_wall.py OUT [CONTROL_RUN_OUT]"""
import json, pickle, sys
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points

AX = dict(W=(167.875, 31.14), B=(184.875, 13.060))
LIM = 0.45


def read(out, names=("WR", "WL", "BR", "BL"), plate="G1W"):
    out = Path(out)
    dep = pickle.load(open(out / "deposits.pkl", "rb"))
    part = {(q["plate"], q["name"]): q for q in json.loads((out / "parts.json").read_text())["parts"]}
    res = {}
    for nm in names:
        q = part[(plate, nm + "-tube")]
        M = np.array(q["print_to_body"]); Mi = np.linalg.inv(M)
        hand = 1 if nm[1] == "R" else -1
        axp = (Mi @ np.array([AX[nm[0]][0], hand * AX[nm[0]][1], 10.0, 1.0]))[:2]
        best = None; n = 0
        for (z, h), poly in dep[plate]["layers"][nm + "-tube"].items():
            zb = (M @ np.r_[axp, z - h / 2, 1.0])[2]
            for gm in getattr(poly, "geoms", [poly]):
                for ir in gm.interiors:
                    if not sh.Polygon(ir).contains(Point(axp)):
                        continue
                    n += 1
                    d = LineString(ir.coords).distance(LineString(gm.exterior.coords))
                    if best is None or d < best[0]:
                        pa, pb = nearest_points(LineString(ir.coords), LineString(gm.exterior.coords))
                        best = (d, z, zb, (pa.x, pa.y), (pb.x, pb.y), gm, ir, axp)
        res[nm] = dict(min=best[0], z_top=best[1], z_body=best[2], bore_pt=best[3], outer_pt=best[4], layers=n,
                       _gm=best[5], _ir=best[6], _ax=best[7])
    return res


def bulge(gm, ir, ax, centre, push=0.08, arc=0.50):
    """bore ring densified at 0.005 and pushed radially outward by `push` over an arc length `arc` centred on `centre`"""
    ring = LineString(ir.coords)
    L = ring.length
    s0 = ring.project(Point(centre))
    pts = []
    for s in np.arange(0, L, 0.005):
        p = np.array(ring.interpolate(s).coords[0])
        ds = min(abs(s - s0), L - abs(s - s0))
        if ds <= arc / 2:
            v = p - ax; p = p + push * v / np.linalg.norm(v)
        pts.append(p)
    holes = [h for h in gm.interiors if not h.equals(ir)] + [sh.LinearRing(pts)]
    return sh.Polygon(gm.exterior, holes), sh.LinearRing(pts)


if __name__ == "__main__":
    out = sys.argv[1]
    r = read(out)
    ok = True
    for nm, v in r.items():
        p = v["min"] >= LIM
        ok &= p
        print("GATE G-WALL-S-CONT %s continuous bore-to-outer min %.5f at bed layer top %.3f / body Z %.3f, bore pt (%.5f, %.5f) -> outer "
              "(%.5f, %.5f), %d layers (>= %.2f) -> %s" % (nm, v["min"], v["z_top"], v["z_body"], *v["bore_pt"], *v["outer_pt"],
                                                           v["layers"], LIM, "PASS" if p else "FAIL"))
    for nm in ("WL", "WR"):
        v = r[nm]
        gm2, ir2 = bulge(v["_gm"], v["_ir"], v["_ax"], v["bore_pt"])
        d = LineString(ir2.coords).distance(LineString(gm2.exterior.coords))
        print("CONTROL G-WALL-S-CONT %s planted 0.08 bore bulge over a 0.50 arc at the minimum (layer %.3f): %.5f -> %s" % (
            nm, v["z_top"], d, "FAIL (as required) NEGATIVE CONTROL OK" if d <= 0.42 else "PASS -> CONTROL BROKEN"))
    if len(sys.argv) > 2:
        c = read(sys.argv[2], names=("WL",))["WL"]
        print("CONTROL G-WALL-S-CONT run2 WL deposit (%s): %.5f at bed layer top %.3f / body Z %.3f -> %s" % (
            sys.argv[2], c["min"], c["z_top"], c["z_body"], "FAIL (as required) NEGATIVE CONTROL OK" if c["min"] < LIM and abs(c["min"] - 0.434) < 0.002
            else "CONTROL BROKEN"))
    print("Q1 %s" % ("PASS" if ok else "FAIL"))
