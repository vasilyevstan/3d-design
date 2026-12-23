"""u11b copy of n7_u10_seatctl.py (U = R/u11b; A13 s2 SEAT-D/SEAT-MAP). A10 s4.3 seat controls on the fixed production datum + the absolute<->deviation map swap.
Exits non-zero when a production check fails or a control passes."""
import json, re, sys
from pathlib import Path
import numpy as np

R = Path(__file__).resolve().parents[2]
U = R/"u11b"
S = json.loads((U/"gates/gjoint/seats.json").read_text())
ABS, DEV, DAT = S["absolute_offset"], S["deviation_from_design"], S["design_datum"]
TOL, MAPTOL = 0.030, 0.001
ok = True
bad = 0


def pr(*a):
    print(*a, flush=True)


# (ii) snap-off twin (off06) judged on the fixed production datum, not on its own CAD datum
twin = (U/"gates/gjoint-off06.log").read_text().splitlines()
for un in ("N-stand", "BR-stand", "BL-stand"):
    ln = next(l for l in twin if l.startswith("GATE G-JOINT %s " % un) or l.startswith("GATE G-JOINT %s  " % un))
    dz = float(re.search(r"seat dz ([-+0-9.]+)", ln).group(1))
    own = float(re.search(r"vs datum CAD placement ([-+0-9.]+)", ln).group(1))
    cx, cy = (float(v) for v in re.search(r"clearance X ([0-9.]+) Y ([0-9.]+)", ln).groups())
    yaw = float(re.search(r"yaw \(A9[^)]*\) ([0-9.]+)", ln).group(1))
    free = "insertion free" in ln
    res = dz-DAT[un]
    seat_fail = abs(res) > TOL
    clear_ok = 0.06 <= cx <= 0.12 and 0.06 <= cy <= 0.12 and free and yaw <= 1.5
    good = seat_fail and clear_ok
    bad += not good
    pr("CONTROL SEAT-D (ii) %s snap-off twin (u11b + flange/shoulder 0.06 off, real slice p4-off06): seat dz %+.3f vs FIXED production datum %+.6f "
       "-> residual %+.3f (+-%.3f) -> seat-residual predicate %s; clearance X %.3f Y %.3f, %s, yaw %.2f -> %s | INFO own CAD datum %+.3f residual %+.3f -> %s"
       % (un, dz, DAT[un], res, TOL, "FAIL" if seat_fail else "pass", cx, cy, "insertion free" if free else "blocked", yaw,
          "NEGATIVE CONTROL OK (fails on the seat residual only)" if good else "PASSED (BAD)" if not seat_fail else "NOT A SEAT-ONLY FAILURE (BAD)",
          own, dz-own, "fail" if abs(dz-own) > TOL else "pass"))

# map swap: absolute <-> deviation_from_design. Production placement must use absolute_offset.
seated = json.loads((U/"units-seated/units.json").read_text()) if (U/"units-seated/units.json").exists() else {}
for un in ("N-stand", "WR-stand", "WL-stand", "BR-stand", "BL-stand"):
    a = np.load(U/("units/parts/%s.npz" % un))["v"]; b = np.load(U/("units-seated/parts/%s.npz" % un))["v"]
    dxy = float(np.abs(b[:, :2]-a[:, :2]).max()) if a.shape == b.shape else float("nan")
    dzs = (b[:, 2]-a[:, 2]) if a.shape == b.shape else np.array([np.nan])
    inst = float(np.median(dzs)); spread = float(dzs.max()-dzs.min())
    prod = abs(inst-ABS[un]) <= MAPTOL and dxy <= 1e-9 and spread <= 1e-6
    ok &= prod
    pr("GATE SEAT-MAP %s production units-seated installed dz %+.6f (spread %.1e, xy %.1e) vs absolute_offset %+.6f (|d| <= %.3f) -> %s"
       % (un, inst, spread, dxy, ABS[un], MAPTOL, "PASS" if prod else "FAIL"))
    sw = DEV[un]
    move = sw-ABS[un]
    swf = abs(sw-ABS[un]) > MAPTOL
    if un[0] in "NB":
        exp = -DAT[un]
        good = swf and abs(abs(move)-abs(exp)) <= 1e-6
        bad += not good
        pr("CONTROL SEAT-MAP %s swap (deviation_from_design used as the placement): installed dz %+.6f, moves %+.6f (expected |%.6f|) vs absolute_offset -> %s"
           % (un, sw, move, abs(exp), "NEGATIVE CONTROL OK" if good else "PASSED (BAD)"))
    else:
        pr("INFO SEAT-MAP %s swap moves %+.6f (W design datum 0: absolute = deviation, the swap is invisible for W; A10 names B and N)" % (un, move))

for l in (U/"gates/gjctrl.log").read_text().splitlines():
    if "B-d1" in l or ("N-stand (ii)" in l):
        pr("CITED", l[:330])
pr("GATE SEAT-D production %s; controls %s" % ("PASS" if ok else "FAIL", "0 PASSED (BAD)" if not bad else "%d BAD" % bad))
sys.exit(0 if ok and not bad else 1)
