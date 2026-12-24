#!/usr/bin/env python3
"""B13 C03 gate G-BTA v2 on deposited G-code.

  BTA-to-bogie clearance >= 0.30 deposited on all four gears over both seat branches: centred seat and the upward
  radial loaded seat, along the level paths 0..stop (challenger n10_val_gear3d.bta method; 'reachable' reported).
  Controls (must fail): +0.07 same-side tip stock on the WR BTA (centred stays >= 0.30, loaded < 0.30);
  kept: CTL-bta-W (+0.40).
usage: $PY gate_c03_bta.py ROUND [--json OUT]        exit 0 PASS, 1 FAIL
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import affinity as af

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mg_b13 as MG                                    # noqa: E402

sys.path.insert(0, MG.os.environ.get("N10_VAL", "/Users/stanvasilyev/.copilot/session-state/"
                                     "12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N10"))
from n10_val_deposit import gear_plate                 # noqa: E402
from n10_val_gear3d import slabs, bta                  # noqa: E402
from n10_val_stance import HANDS, PINX                 # noqa: E402

GATE = 0.30


def tip_ext(P, name, prod="WR-leg-lower"):
    """BTA extension below the r6 tip (body z 1.85): production lowers record info.bta.tip; control lowers record only
    their kw, applied on top of the production geometry (mg_b13 wrapper), so ext = production ext + kw.bta_ext"""
    i = P[name]["info"]
    if "bta" in i:
        return 1.85 - i["bta"]["tip"][1]
    return tip_ext(P, prod) + i.get("kw", {}).get("bta_ext", 0.0)


def tip_stock(S0, C, ext, d=0.07, n=MG.BTA_N):
    """+d stock on the bogie side of the deposited BTA tip (print z <= 0.70 slabs only)"""
    tip = sh.Point(C[0] - 4.60, C[1] + 1.85 - ext).buffer(0.60)
    out = []
    for l, h, g, z in S0:
        if z <= .700001 and g.intersects(tip):
            q = g.intersection(tip)
            g = sh.union_all([g] + [af.translate(q, -n[0] * s, -n[1] * s) for s in np.linspace(0.01, d, 7)])
        out.append((l, h, g, z))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    rd = Path(a.round)
    P = MG.parts(rd)
    G, shas = {}, {}
    for pl, no in (("G1A", 2), ("C1", 3)):
        sub = {k: v for k, v in P.items() if v["plate"] == pl}
        shas[pl], Lp, _, _ = gear_plate(rd / "sliced.3mf", no, sub)
        G.update(Lp)
    piv = json.loads((rd / "g1-gates.json").read_text())["pivot"]
    out, fails = {}, 0
    for k in HANDS:
        C = (PINX[k[0]], 3.50)
        S0 = slabs(G, P, k + "-leg-lower")
        Sb = slabs(G, P, k + "-bogie-A") + slabs(G, P, k + "-bogie-B")
        st = piv[k]["stop"]
        ext = tip_ext(P, k + "-leg-lower")
        r = bta(S0, Sb, C, ext, st["hang"], st["seat_c"], st["resultant_deg"])
        ok = r["centre"]["gap"] >= GATE and r["loaded"]["gap"] >= GATE
        fails += not ok
        out[k] = r
        print("G-BTA v2 %s: centred %.4f (theta %.2f), loaded %.4f (theta %.2f, BTA %s bogie %s), reachable %.4f -> %s" % (
            k, r["centre"]["gap"], r["centre"]["theta"], r["loaded"]["gap"], r["loaded"]["theta"],
            np.round(r["loaded"]["leg_xyz"], 4).tolist(), np.round(r["loaded"]["bogie_xyz"], 4).tolist(),
            r["reachable"]["gap"], "PASS" if ok else "FAIL"), flush=True)
        if k == "WR":
            rc = bta(tip_stock(S0, C, ext), Sb, C, ext, st["hang"], st["seat_c"], st["resultant_deg"])
            okc = rc["centre"]["gap"] >= GATE and rc["loaded"]["gap"] >= GATE
            out["ctl_tip_007"] = rc
            print("CTL +0.07 same-side tip stock WR: centred %.4f, loaded %.4f -> %s" % (
                rc["centre"]["gap"], rc["loaded"]["gap"],
                "NEGATIVE CONTROL OK (fails as required)" if not okc else "CONTROL DID NOT FAIL"), flush=True)
            fails += okc
            Sc = slabs(G, P, "CTL-bta-W")
            rc = bta(Sc, Sb, C, tip_ext(P, "CTL-bta-W"), st["hang"], st["seat_c"], st["resultant_deg"])
            okc = rc["centre"]["gap"] >= GATE and rc["loaded"]["gap"] >= GATE
            out["ctl_bta_W"] = rc
            print("CTL-bta-W (+0.40): centred %.4f, loaded %.4f -> %s" % (
                rc["centre"]["gap"], rc["loaded"]["gap"],
                "NEGATIVE CONTROL OK (fails as required)" if not okc else "CONTROL DID NOT FAIL"), flush=True)
            fails += okc
    out["sha"] = shas
    print("G-BTA v2: %d failure(s)" % fails)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, default=float))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
