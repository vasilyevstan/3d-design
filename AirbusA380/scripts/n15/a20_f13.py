#!/usr/bin/env python3
"""Amendment 20 A20.4 'F13 on G1' and A20.7 'Cost' as gate lines with negative controls (builder, light; header reader =
budget_a380.stats, unchanged).
  F13-G1[A20]:   the G1 plate: changes = 55; grams <= 29.29; time <= 2:33:01 + 0:00:30 (2:33:31).
  F13-CORE[A20]: (with --kit) the 6 costed kit members: 53:25:09 / 677.85 g / 667 within +-0:00:30 / +-0.01 g, changes equal.
Controls (each must FAIL): C-F13-A20-time (+1 s over 2:33:31), C-F13-A20-grams (29.30), C-F13-A20-changes (56 and 54),
C-F13-A20-REF (the a19 G1 plate, lay_v01, under the same rule must PASS -> reported as INFO regression), C-F13-CORE-A20 (+31 s).
usage: a20_f13.py G1.gcode.3mf [--kit KIT.gcode.3mf] --log F"""
import sys, zipfile, hashlib, argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import budget_a380 as BA                      # noqa: E402
from common_a380 import gate, ctl, info, LOGF  # noqa: E402

T_MAX, G_MAX, CH = 2 * 3600 + 33 * 60 + 1 + 30, 29.29, 55
CORE, DT, DG, CORE_CH = (53 * 3600 + 25 * 60 + 9, 677.85), 30, 0.01, 667


def g1_ok(s):
    return s["changes"] == CH and s["grams"] <= G_MAX + 1e-9 and s["time"] <= T_MAX


def t_g1(s):
    return "%s / %.2f g / %d changes (A20.4: changes = %d; grams <= %.2f; time <= %s)" % (BA.fmt(s["time"]), s["grams"], s["changes"], CH, G_MAX, BA.fmt(T_MAX))


def core_ok(c):
    return abs(c["time"] - CORE[0]) <= DT and abs(c["grams"] - CORE[1]) <= DG + 1e-9 and c["changes"] == CORE_CH


def t_core(c):
    return "%s / %.2f g / %d changes over %s (A20.7: %s / %.2f / %d within +-0:00:30 / +-0.01 g)" % (
        BA.fmt(c["time"]), c["grams"], c["changes"], c["members"], BA.fmt(CORE[0]), CORE[1], CORE_CH)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("g1"); ap.add_argument("--kit"); ap.add_argument("--ref-g1"); ap.add_argument("--log", required=True)
    a = ap.parse_args(); LOGF[0] = a.log; open(a.log, "w").close()
    p = Path(a.g1)
    info("a20_f13.py sha %s; budget_a380.py %s (stats reader unchanged); G1 %s sha %s" % (
        hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12], hashlib.sha256(Path(BA.__file__).read_bytes()).hexdigest()[:12],
        p, hashlib.sha256(p.read_bytes()).hexdigest()[:8]))
    s = BA.stats(zipfile.ZipFile(p).read("Metadata/plate_1.gcode"))
    gate("F13-G1[A20]", g1_ok(s), t_g1(s))
    for lab, d in (("time", dict(time=T_MAX + 1)), ("grams", dict(grams=round(G_MAX + 0.01, 2))), ("changes+1", dict(changes=CH + 1)), ("changes-1", dict(changes=CH - 1))):
        sc = dict(s, **d)
        ctl("C-F13-A20-%s" % lab, g1_ok(sc), "G1 header with %s -> %s" % (d, t_g1(sc)))
    if a.ref_g1:
        r = BA.stats(zipfile.ZipFile(a.ref_g1).read("Metadata/plate_1.gcode"))
        info("REGRESSION F13-G1[A20] rule on the a19 G1 (%s): %s -> %s" % (a.ref_g1, t_g1(r), "PASS" if g1_ok(r) else "FAIL"))
    if a.kit:
        M = BA.kit_members(a.kit)
        cost = {n: v for n, v in M.items() if n not in BA.PROOF}
        c = dict(time=sum(v["time"] for v in cost.values()), grams=round(sum(v["grams"] for v in cost.values()), 2),
                 changes=sum(v["changes"] for v in cost.values()), members=sorted(cost))
        info("kit %s sha %s members %s" % (a.kit, hashlib.sha256(Path(a.kit).read_bytes()).hexdigest()[:8], {n: (BA.fmt(v["time"]), v["grams"], v["changes"]) for n, v in M.items()}))
        gate("F13-CORE[A20]", core_ok(c), t_core(c))
        cc = dict(c, time=CORE[0] + DT + 1)
        ctl("C-F13-CORE-A20", core_ok(cc), "core time set to 53:25:09 + 31 s -> " + t_core(cc))


if __name__ == "__main__":
    main()
