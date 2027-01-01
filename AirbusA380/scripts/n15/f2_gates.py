#!/usr/bin/env python3
"""N15 F2 gate lines that are read from other tools' outputs (N15-lead-final.md F2, A2):
  G-DAYLIGHT   B rear-tyre daylight at owner camera A6 >= +1.20 (daylight/<mode>.log, written by the Blender projector with
               a locked airframe-only registration; the 3D value and the registration residual are quoted beside it).
  Control C-N12-LENGTHS (F2 control 1): N12 leg lengths fail G-DAYLIGHT (daylight/n12.log) and G-CHROME (the run built
               with --drop 0 --e-b 0, gates_cad.json of that run; the gate is the AND over the units).
usage: f2_gates.py RUN5 --log F"""
import sys, re, json, argparse
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("run5"); ap.add_argument("--log", required=True)
a = ap.parse_args(); R5 = Path(a.run5); OUT = []


def emit(s): OUT.append(s); print(s, flush=True)


def daylight(mode):
    t = (R5 / "daylight" / ("%s.log" % mode)).read_text()
    m = re.search(r"^DAYLIGHT %s: B rear-tyre daylight at A6 ([+-][0-9.]+) mm.*$" % mode, t, re.M)
    return float(m.group(1)), m.group(0)


bad = 0
for mode in ("dep", "cad"):
    v, line = daylight(mode)
    emit("GATE G-DAYLIGHT %s %s: %+.3f (>= +1.20) [%s]" % (mode, "PASS" if v >= 1.20 else "FAIL", v, line))
    bad += v < 1.20
v12, line12 = daylight("n12")
emit("CONTROL C-N12-LENGTHS G-DAYLIGHT %s: N12 leg lengths -> %+.3f (>= +1.20) [%s]" % (
    "fails the gate as required: NEGATIVE CONTROL OK" if v12 < 1.20 else "PASSES -> CONTROL BROKEN", v12, line12))
bad += v12 >= 1.20
cj = R5 / "ctl_n12len" / "gates_cad.json"
if cj.exists():
    res = json.loads(cj.read_text())["res"]
    # gates_cad.json writes numpy bools as the strings "True"/"False" (json default=str): read them as booleans
    per = [(u, res[u]["G-CHROME"]["ok"] in (True, "True"), res[u]["G-CHROME"]["t"]) for u in ("WR", "WL", "BR", "BL", "N") if u in res and "G-CHROME" in res[u]]
    gate_ok = all(p[1] for p in per) and len(per) == 5
    emit("CONTROL C-N12-LENGTHS G-CHROME %s: N12 leg lengths (upright_a380 --drop 0 --e-b 0, %s) -> %s" % (
        "fails the gate as required: NEGATIVE CONTROL OK" if not gate_ok else "PASSES -> CONTROL BROKEN", cj.parent.name,
        "; ".join("%s %s %s" % (u, "PASS" if ok else "FAIL", t) for u, ok, t in per)))
    bad += gate_ok
else:
    emit("CONTROL C-N12-LENGTHS G-CHROME NOT RUN: %s missing" % cj); bad += 1
Path(a.log).write_text("\n".join(OUT) + "\n")
sys.exit(1 if bad else 0)
