#!/usr/bin/env python3
"""r8 B13a: challenger-method N mouth coverage profile (n10_val_nmouth.py only_mouth/projected_coverage, verbatim maths).
usage: mouth_m.py KIT FSPEC OUT.json [label=gear_dir:archive:plate ...]
Writes the keyed opening M (P1F beads at body Z LAND+0.06, comp about the socket axis) as WKT and, per gear deposit,
the signed margin of every mouth-perimeter point to the projected shoulder (last 0.75 below the land, holes filled)."""
import json, sys, zipfile
from pathlib import Path
import numpy as np
import shapely as sh
from shapely import affinity as af

S = Path("/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N10")
sys.path.insert(0, str(S))
from n10_val_bearing import solid            # noqa: E402
from n10_val_deposit import gear_plate, is_aux, moves   # noqa: E402
from n10_val_skin import bounds              # noqa: E402
from n10_val_socket import comp              # noqa: E402

LAND = 19.875


def mouth(kit, spec):
    rb, off = bounds(spec, "fore")
    C = []
    zbo = LAND + .06
    with zipfile.ZipFile(kit) as f:
        raw = f.read("Metadata/plate_1.gcode")
    for _, _, z, h, role, tool, w, e, pts in moves(raw):
        if not (z - h - off[2] <= zbo < z - off[2]) or is_aux(role):
            continue
        x = (pts - off[:2]) @ rb[:2, :2].T
        if np.any(x.min(0) > [31., 3.5]) or np.any(x.max(0) < [24., -3.5]):
            continue
        C.append(sh.buffer(sh.LineString(x), w / 2, quad_segs=32))
    M = comp(sh.union_all(C), [27.49, 0.], 3.1)
    assert 4 < M.area < 8., M.area
    return M


def legs_of(gear, archive, plate):
    p = {r["name"]: r for r in json.loads((Path(gear) / "parts.json").read_text())["parts"] if r["plate"] == "G1W"}
    P = gear_plate(Path(archive), int(plate), p)[1]
    pose = np.asarray(p["N-leg"]["maps"]["fixed"])
    return {(z - h, z): af.translate(g, *pose[:2, 3]) for (z, h), g in solid(P["N-leg"]).items()}, pose


def footprint(legs, pose):
    S_ = [(hp, g) for (lp, hp), g in legs.items() if LAND - .75 + 1e-6 < hp + pose[2, 3] <= LAND + .01]
    crop = sh.union_all([g for _, g in S_])
    fp = sh.union_all([sh.Polygon(x.exterior) for x in sh.get_parts(crop) if x.geom_type == "Polygon"])
    return fp, [round(z, 4) for z, _ in S_]


def profile(M, G):
    pp = sh.points(sh.get_coordinates(sh.segmentize(M.exterior, .005)))
    D = sh.distance(pp, G.boundary) * np.where(sh.covers(G, pp), 1., -1.)
    xy = sh.get_coordinates(pp)
    return xy, D


if __name__ == "__main__":
    kit, spec, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    M = mouth(kit, spec)
    res = dict(kit=str(kit), spec=str(spec), mouth_wkt=M.wkt, mouth_area=M.area, gears={})
    for arg in sys.argv[4:]:
        lab, gear, arch, plate = arg.split(":", 3) if arg.count(":") == 3 else (None,) * 4
        legs, pose = legs_of(gear, arch, plate)
        fp, zs = footprint(legs, pose)
        xy, D = profile(M, fp)
        i = int(np.argmin(D))
        res["gears"][lab] = dict(gear=gear, archive=arch, plate=plate, print_layers=zs, fp_wkt=fp.wkt, fp_area=fp.area,
                                 min_margin=float(D[i]), xy=xy[i].tolist(), uncovered_area=M.difference(fp).area,
                                 profile=[[round(float(a), 4), round(float(b), 4), round(float(d), 4)]
                                          for (a, b), d in zip(xy[::10], D[::10])])
        print("%s: min margin %.4f at (%.3f, %.3f); uncovered %.6f mm2; fp area %.4f; layers %s" % (
            lab, D[i], xy[i][0], xy[i][1], M.difference(fp).area, fp.area, zs))
    out.write_text(json.dumps(res, indent=1))
    print("mouth area %.5f bounds %s" % (M.area, [round(v, 4) for v in M.bounds]))
