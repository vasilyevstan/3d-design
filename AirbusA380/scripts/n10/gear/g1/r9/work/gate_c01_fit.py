#!/usr/bin/env python3
"""B13 C01 gate G-FIT v2 on deposited G-code (every closed-eye layer, terminal layer included).

  radial >= 0.080 (conservative: eye inscribed radius - pin outer radius) and <= 0.20 (eye outer - pin inner; the production
  G-FIT 'radial cons..upper (0.08-0.20)' definition, n10_g0_screen.fit) on EVERY
  deposited eye layer, paired over the full axial play (s = 0, play/2, play; challenger n10_val_bearing.fit method);
  axial side play 0.08-0.25 (unchanged).
  Controls (must fail): top-layer-only -0.08 radial annulus on the BL eye; the CTL-fit-W d2.50 eye (C1) with the WR bogie.
usage: $PY gate_c01_fit.py ROUND [--json OUT]        exit 0 PASS, 1 FAIL
"""
import argparse
import json
import sys
from pathlib import Path

import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mg_b13 as MG                                    # noqa: E402

sys.path.insert(0, MG.os.environ.get("N10_VAL", "/Users/stanvasilyev/.copilot/session-state/"
                                     "12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N10"))
from n10_val_bearing import fit, solid, hole           # noqa: E402
from n10_val_deposit import gear_plate                 # noqa: E402

HANDS = ("WR", "WL", "BR", "BL")
LO, HI, AX = 0.080, 0.20, (0.08, 0.25)


def evaluate(L, P, Pn, A, B):
    r = fit(L, P, Pn, A, B, 0.0, None)
    rows = [(s, x) for s, xs in r["bands"].items() for x in xs]
    if not rows:
        return dict(ok=False, why="no paired eye/pin layers"), r
    lo = min(rows, key=lambda q: q[1]["radial_cons"])
    hi = max(rows, key=lambda q: q[1]["radial_upper"])
    zt = max(x["z"] for _, x in rows)
    term = min((x["radial_cons"] for _, x in rows if abs(x["z"] - zt) < 1e-6), default=None)
    term_up = max((x["radial_upper"] for _, x in rows if abs(x["z"] - zt) < 1e-6), default=None)
    ax = r["axial_side"]
    ok = lo[1]["radial_cons"] >= LO and hi[1]["radial_upper"] <= HI and AX[0] <= ax <= AX[1]
    why = ([] if lo[1]["radial_cons"] >= LO else ["cons %.4f < %.3f at z %.3f" % (lo[1]["radial_cons"], LO, lo[1]["z"])]) + \
          ([] if hi[1]["radial_upper"] <= HI else ["upper %.4f > %.2f at z %.3f" % (hi[1]["radial_upper"], HI, hi[1]["z"])]) + \
          ([] if AX[0] <= ax <= AX[1] else ["axial %.4f outside %.2f-%.2f" % (ax, *AX)])
    return dict(ok=ok, why=why, min_radial=lo[1]["radial_cons"], min_at=dict(z=lo[1]["z"], s=float(lo[0])),
                max_radial=hi[1]["radial_upper"], max_at=dict(z=hi[1]["z"], s=float(hi[0])), terminal_z=zt,
                terminal_min=term, terminal_max=term_up, axial_side=ax, closed_layers=r["closed"], layers=r["layers"]), r


def annulus_top(L, P, Pn, d=0.08):
    """copy of L with the top eye layer of Pn narrowed by d radial (a -d annulus inside the hole)"""
    g = solid(L[Pn])
    zt = max(z for z, h in g)
    key = max(g, key=lambda k: k[0])
    c = P[Pn]["t"]
    ring, poly = hole(g[key], c)
    new = dict(L)
    new[Pn] = {(z, h, 0): gg for (z, h), gg in g.items()}
    if ring is not None:
        new[Pn][(key[0], key[1], 0)] = sh.union_all([g[key], ring.difference(ring.buffer(-d, quad_segs=32))])
    return new, zt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    rd = Path(a.round)
    P = MG.parts(rd)
    L = {}
    shas = {}
    for pl, no in (("G1A", 2), ("C1", 3)):
        sub = {k: v for k, v in P.items() if v["plate"] == pl}
        shas[pl], Lp, _, _ = gear_plate(rd / "sliced.3mf", no, sub)
        L.update(Lp)
    out, fails = {}, 0
    for k in HANDS:
        res, _ = evaluate(L, P, k + "-leg-lower", k + "-bogie-A", k + "-bogie-B")
        out[k] = res
        print("G-FIT v2 %s: min radial %.4f (z %.3f, s %.3f), terminal layer z %.3f min %.4f max %.4f, max radial %.4f (z %.3f), "
              "axial side %.4f, closed layers %d -> %s" % (
                  k, res["min_radial"], res["min_at"]["z"], res["min_at"]["s"], res["terminal_z"], res["terminal_min"], res["terminal_max"],
                  res["max_radial"], res["max_at"]["z"], res["axial_side"], res["closed_layers"],
                  "PASS" if res["ok"] else "FAIL (%s)" % "; ".join(res["why"])), flush=True)
        fails += not res["ok"]
    Lc, zt = annulus_top(L, P, "BL-leg-lower")
    res, _ = evaluate(Lc, P, "BL-leg-lower", "BL-bogie-A", "BL-bogie-B")
    out["ctl_annulus"] = res
    print("CTL top-layer -0.08 annulus BL eye (z %.3f): min radial %.4f at z %.3f -> %s" % (
        zt, res["min_radial"], res["min_at"]["z"],
        "NEGATIVE CONTROL OK (fails as required)" if not res["ok"] else "CONTROL DID NOT FAIL"), flush=True)
    fails += res["ok"]
    res, _ = evaluate(L, P, "CTL-fit-W", "WR-bogie-A", "WR-bogie-B")
    out["ctl_fit_W"] = res
    print("CTL d2.50 eye (CTL-fit-W): min radial %.4f -> %s" % (
        res.get("min_radial", float("nan")),
        "NEGATIVE CONTROL OK (fails as required)" if not res["ok"] else "CONTROL DID NOT FAIL"), flush=True)
    fails += res["ok"]
    out["sha"] = shas
    print("G-FIT v2: %d failure(s)" % fails)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, default=float))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
