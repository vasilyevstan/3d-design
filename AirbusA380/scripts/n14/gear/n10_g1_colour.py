"""N10 G1 G-COLOUR: every part's deposited extrusion uses only the tools of its own colour volumes (from the G-code).

usage: n10_g1_colour.py ROUND CONTROL_ROUND
GATE on ROUND (deposits.pkl, the fixed reader). CONTROL: CONTROL_ROUND's sliced.3mf (the r2 slice, before the
single-part extruder fix) re-read with the same reader must FAIL (its alloy leg-lowers print with the white tool).
Tolerance: 0.001 g of a foreign tool per part. Exit 1 on any FAIL or a passing control.
"""
import json
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n10_g1_slice as SL   # noqa: E402

RHO = 1.26e-3
TOL = 0.001


def check(out, D):
    P = {r["name"]: r for r in json.loads((out / "parts.json").read_text())["parts"]}
    col = {}
    for pl in json.loads((out / "plates.json").read_text())["plates"]:
        for o in pl["objects"]:
            for f in o["filaments"]:
                col[f - 1] = o["path"].rsplit("__", 1)[-1].replace(".stl", "")
    bad, rows = [], []
    for plate, d in D.items():
        for n, tools in d["mass"].items():
            if n not in P:
                continue
            want = set(P[n]["vols"].keys())
            g = {col.get(t, "T%d" % t): x[0] * RHO for t, x in tools.items()}
            foreign = {c: v for c, v in g.items() if c not in want and v > TOL}
            rows.append((n, sorted(want), {c: round(v, 4) for c, v in g.items()}))
            if foreign:
                bad.append((n, sorted(want), {c: round(v, 4) for c, v in foreign.items()}))
    return bad, rows


out, ctl_out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
D = pickle.loads((out / "deposits.pkl").read_bytes())
bad, rows = check(out, D)
lines = []
ok = not bad
lines.append("GATE G-COLOUR %s %s: %d parts, foreign-tool deposits > %.3f g: %s" % (
    out.name, "PASS" if ok else "FAIL", len(rows), TOL, "none" if ok else "; ".join(
        "%s wants %s has %s" % b for b in bad)))
Dc = SL.read_round(ctl_out)
badc, rowsc = check(ctl_out, Dc)
cok = bool(badc)
lines.append("CONTROL G-COLOUR %s slice (before the single-part extruder fix), same reader: %s %s" % (
    ctl_out.name, "NEGATIVE CONTROL OK (gate fails):" if cok else "CONTROL BROKEN (gate passes)",
    "; ".join("%s wants %s has %s" % b for b in badc)))
for n, w, g in sorted(rows):
    lines.append("  %s %s %s" % (n, "/".join(w), g))
txt = "\n".join(lines)
(out / "gates-colour.log").write_text(txt + "\nexit %d\n" % (0 if ok and cok else 1))
print(txt)
sys.exit(0 if ok and cok else 1)
