"""C03 stance solver on the printed seats.   n5_c03s.py MEASURE_JSON [OUT_JSON]

Tread heights = CAD tread minima (gear/g7 G7) + per-host printed offsets (shoulder seat dL + joint seat dS, from
n5_c03.py on the deposited P1/P2/P4/P5 G-code). The resting facet carrying the CAD CG is solved over the 22 treads
(rest_facet), then: every tread gap <= 0.05, |pitch|, |roll| <= 0.10 deg, the minimum admissible nose reaction over
all statically valid contact-force distributions on the facet (LP) > 0, lowest non-tyre (CAD minus worst lift) >= 0.30.
Controls are injected into the offsets and re-solved: BR tread row 2 +0.10; nose seat -0.30 / +0.30 (beyond the
0.10 deg pitch tolerance over the 114 mm wheelbase = 0.20 mm; a 0.10 nose offset is absorbed by pitch and is not a failure)."""
import sys, json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import n5_gear as G
import n5_nose as N
from c3_gear_pose import rest_facet

N5 = Path(__file__).resolve().parents[2]


def treads(g7, off, inject=None):
    names, pts = [], []
    for h, sgn in (("WR", 1), ("WL", -1), ("BR", 1), ("BL", -1)):
        hh = "WR" if h[0] == "W" else "BR"; S = G.SPEC[hh]
        for k in [k[len(h):] for k in g7["tread"] if k.startswith(h)]:
            i = int(k[0])-1
            y = sgn*S["strut"][1]+S["off"][i]*(1 if k[1] == "o" else -1)*sgn
            z = g7["tread"][h+k]+off[h]+(.10 if inject == "BR row 2 +0.10" and h == "BR" and k[0] == "2" else 0.)
            names.append(h+k); pts.append((S["axles"][i], y, z))
    for s, nm in ((1, "NR"), (-1, "NL")):
        names.append(nm); pts.append((N.AX[0], s*N.TYRE_Y, g7["tread"][nm]+off["N"]+{"nose seat -0.30": -.30, "nose seat +0.30": .30}.get(inject, 0.)))
    return names, np.array(pts)


def solve(g7, off, inject=None):
    names, pts = treads(g7, off, inject)
    cg = np.array(g7["cg"])
    best = rest_facet(pts, cg)
    if best is None:
        return dict(ok=False, why="CG outside every facet")
    nrm, p0, gaps = best
    pitch = float(np.degrees(np.arctan2(-nrm[0], nrm[2]))); roll = float(np.degrees(np.arctan2(nrm[1], nrm[2])))
    on = np.flatnonzero(gaps < 1e-6)
    # statics on the facet: sum F = 1, sum F x = cg x, sum F y = cg y, F >= 0; minimise the nose share
    A = np.vstack([np.ones(len(on)), pts[on, 0], pts[on, 1]]); b = np.array([1., cg[0], cg[1]])
    c = np.array([1. if names[i][0] == "N" else 0. for i in on])
    lp = linprog(c, A_eq=A, b_eq=b, bounds=[(0, None)]*len(on), method="highs")
    nose = float(lp.fun) if lp.status == 0 else None
    lift = max(0., max(off.values()))
    nonty = min(g7["lowest_non_tyre"].values())-lift-float(gaps.max())
    r = dict(names=names, gaps=dict(zip(names, np.round(gaps, 4).tolist())), gap_max=float(gaps.max()), pitch=pitch, roll=roll,
             contacts=[names[i] for i in on], nose_min_share=nose, lowest_non_tyre=nonty)
    r["ok"] = bool(gaps.max() <= .05 and abs(pitch) <= .10 and abs(roll) <= .10 and nose is not None and nose > 1e-6 and nonty >= .30)
    return r


def main():
    m = json.loads(Path(sys.argv[1]).read_text())
    g7 = json.loads((N5/"gear/g7/gearkit.json").read_text())["G7"]
    off = {h: m["seat"][h]["dL"]+m["joints"][h]["dS"] for h in ("WR", "WL", "BR", "BL", "N")}
    print("C03 printed tread offsets (seat dL + joint dS):", {h: (m["seat"][h]["dL"], round(m["joints"][h]["dS"], 4), round(v, 4)) for h, v in off.items()})
    r = solve(g7, off)
    print("GATE C03 printed-seat stance: gap max %.4f (<= 0.05) worst %s, pitch %.4f roll %.4f (|.| <= 0.10), contacts %s, guaranteed nose share %s (> 0), lowest non-tyre %.3f (>= 0.30) -> %s"
          % (r.get("gap_max", -1), sorted(r.get("gaps", {}).items(), key=lambda t: -t[1])[:3], r.get("pitch", 0), r.get("roll", 0),
             r.get("contacts"), r.get("nose_min_share"), r.get("lowest_non_tyre", 0), "PASS" if r["ok"] else "FAIL"))
    res = dict(offsets=off, gate=r, controls={})
    ok = r["ok"]
    for inj in ("BR row 2 +0.10", "nose seat -0.30", "nose seat +0.30"):
        c = solve(g7, off, inj); res["controls"][inj] = c
        print("CONTROL C03 %s: gap max %.4f pitch %.4f nose share %s -> %s" % (inj, c.get("gap_max", -1), c.get("pitch", 0), c.get("nose_min_share"), "NEGATIVE CONTROL OK" if not c["ok"] else "CONTROL PASSED (BAD)"))
        ok &= not c["ok"]
    # datum sensitivity: smallest single host-height change that makes the gate pass
    fixes = []
    for h in ("W", "B", "N"):
        for d in np.round(np.arange(-.20, .2001, .01), 2):
            o2 = {k: v+(d if k[0] == h else 0.) for k, v in off.items()}
            if solve(g7, o2)["ok"]:
                fixes.append((abs(d), h, float(d)))
    fixes.sort()
    res["single_datum_fixes"] = fixes[:6]
    print("C03 smallest single-datum corrections that pass (|d|, host, d):", fixes[:6])
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
