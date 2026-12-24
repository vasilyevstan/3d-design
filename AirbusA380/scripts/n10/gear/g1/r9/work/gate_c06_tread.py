#!/usr/bin/env python3
"""B13 C06 gate L-TYRE v2 on deposited G-code (all-round tread flat).

  Every tyre (main bogie halves + N wheels, G1A), every charcoal tread layer, every 1 deg: the deposited outer radius is
  compared with the DESIGNED radius of the same layer (the round's CAD charcoal STL sliced at the layer mid-height), so
  the designed shoulder taper is not a flat:  e(th) = r_dep(th) - r_cad(th);  flat = median(e) - min(e) <= 0.050.
  Controls (must fail): 0.125 chords at 0 deg and 18.5 deg on WR-bogie-A axle 0, mid tread layer.
usage: $PY gate_c06_tread.py ROUND [--json OUT]        exit 0 PASS, 1 FAIL
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mg_b13 as MG                                    # noqa: E402

sys.path.insert(0, MG.os.environ.get("N10_VAL", "/Users/stanvasilyev/.copilot/session-state/"
                                     "12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N10"))
from n10_val_deposit import gear_plate                 # noqa: E402
from n10_val_skin import radial                        # noqa: E402
from n10_val_stance import CENTERS                     # noqa: E402

GATE = 0.050
CHARCOAL_TOOL = 1


def radius(g, c, dirs):
    p = sh.get_coordinates(g.exterior)
    return radial(np.stack((p[:-1], p[1:]), axis=1), c, dirs)


def trim(g, c, u, r):
    v = np.array([-u[1], u[0]])
    box = sh.Polygon([c + r * u - 12 * v, c + r * u + 12 * v, c + 12 * u + 12 * v, c + 12 * u - 12 * v])
    return g.difference(box)


def biggest(g, c, R, frac=.60):
    q = g.intersection(sh.Point(c).buffer(R + .37, quad_segs=48))
    qq = [v for v in sh.get_parts(q) if v.geom_type == "Polygon" and v.area > .1]
    if not qq:
        return None
    pp = max(qq, key=lambda v: sh.Polygon(v.exterior).area)
    return pp if sh.Polygon(pp.exterior).area >= frac * np.pi * R ** 2 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    rd = Path(a.round)
    P = MG.parts(rd)
    sub = {k: v for k, v in P.items() if v["plate"] == "G1A"}
    sha, L, _, _ = gear_plate(rd / "sliced.3mf", 2, sub)
    out, fails, worst = {}, 0, (0.0, None)
    ctl = {}
    for k, g in sorted(L.items()):
        if "-bogie-" not in k and "N-wheel-" not in k:
            continue
        isN = k.startswith("N-")
        M = np.asarray(P[k]["maps"]["fixed" if isN else "table"])
        inv = np.linalg.inv(M)
        floor = (inv[:3, :3] @ np.array([0, 0, -1]))[:2]
        f = np.arctan2(floor[1], floor[0])
        ax, R = (3.175, 3.175) if isN else (3.5, 3.50)
        xs = [24.70] if isN else CENTERS[k[0]]
        cad, _ = MG.stl_manifold(rd / "stl" / Path(P[k]["vols"]["charcoal"]["stl"]).name)
        sig = f + np.deg2rad(np.arange(360))
        dirs = np.c_[np.cos(sig), np.sin(sig)]
        for i, x in enumerate(xs):
            c = (inv[:3, :3] @ np.array([x, 0., ax]) + inv[:3, 3])[:2]
            rows = []
            for (z, h, t), gg in sorted(g.items()):
                if t != CHARCOAL_TOOL or z > (2.31 if isN else 2.67):
                    continue
                pp = biggest(gg, c, R)
                if pp is None:
                    continue
                cs = sh.union_all([sh.Polygon(q) for q in cad.slice(z - h / 2).to_polygons() if len(q) > 2])
                pc = biggest(cs.buffer(0), c, R, frac=.30) if not cs.is_empty else None
                if pc is None:
                    continue
                rr, rc = radius(pp, c, dirs), radius(pc, c, dirs)
                if np.any(~np.isfinite(rr)) or np.any(~np.isfinite(rc)):
                    continue
                e = rr - rc
                fl = float(np.median(e) - e.min())
                rows.append(dict(z=z, flat=fl, at_deg=int(np.argmin(e)), median_dev=float(np.median(e)),
                                 design_r=float(np.median(rc)), dep_r=float(np.median(rr))))
                if k == "WR-bogie-A" and i == 0:
                    ctl.setdefault("layers", []).append((z, pp, rc))
            key = "%s/%d" % (k, i)
            if not rows:
                out[key] = dict(ok=False, why="no tread layers")
                fails += 1
                print("L-TYRE v2 %s: no tread layers -> FAIL" % key)
                continue
            w = max(rows, key=lambda r: r["flat"])
            ok = w["flat"] <= GATE
            fails += not ok
            out[key] = dict(ok=ok, worst=w, layers=len(rows), z=[rows[0]["z"], rows[-1]["z"]],
                            design_r=[min(r["design_r"] for r in rows), max(r["design_r"] for r in rows)])
            if w["flat"] > worst[0]:
                worst = (w["flat"], key)
            print("L-TYRE v2 %s: %d tread layers z %.2f-%.2f (design r %.3f-%.3f), worst flat %.4f at z %.3f %d deg "
                  "-> %s" % (key, len(rows), rows[0]["z"], rows[-1]["z"], out[key]["design_r"][0], out[key]["design_r"][1],
                             w["flat"], w["z"], w["at_deg"], "PASS" if ok else "FAIL"), flush=True)
    # controls: 0.125 chords on the mid tread layer of WR-bogie-A axle 0
    k = "WR-bogie-A"
    M = np.asarray(P[k]["maps"]["table"]); inv = np.linalg.inv(M)
    floor = (inv[:3, :3] @ np.array([0, 0, -1]))[:2]; f = np.arctan2(floor[1], floor[0])
    sig = f + np.deg2rad(np.arange(360)); dirs = np.c_[np.cos(sig), np.sin(sig)]
    c = (inv[:3, :3] @ np.array([CENTERS["W"][0], 0., 3.5]) + inv[:3, 3])[:2]
    lay = ctl["layers"]
    z, pp, rc = lay[len(lay) // 2]
    for deg in (0.0, 18.5):
        u = np.array([np.cos(f + np.deg2rad(deg)), np.sin(f + np.deg2rad(deg))])
        rr0 = radius(pp, c, dirs)
        q = trim(sh.Polygon(pp.exterior), c, u, np.median(rr0) - .125)
        e = radius(q, c, dirs) - rc
        fl = float(np.median(e) - e.min())
        okc = fl <= GATE
        fails += okc
        out["ctl_chord_%s" % deg] = dict(z=z, flat=fl)
        print("CTL 0.125 chord at %.1f deg WR-bogie-A/0 z %.3f: flat %.4f -> %s" % (
            deg, z, fl, "NEGATIVE CONTROL OK (fails as required)" if not okc else "CONTROL DID NOT FAIL"), flush=True)
    out["sha"] = sha
    print("L-TYRE v2: worst %.4f (%s); %d failure(s)" % (worst[0], worst[1], fails))
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, default=float))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
