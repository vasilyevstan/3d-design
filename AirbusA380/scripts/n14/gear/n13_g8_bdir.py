#!/usr/bin/env python3
"""N13 g8 C15.2 (B): BOGIE-DIR(cocked) + G-ROBUST re-solved with the g7 joint error applied: fork angle +-theta in the hang plane
(stop pads ride on the fork -> world base +-theta) and the axle/eye displacement d_eye*sin(theta)+offset added to the moving-set CG
(whole set, conservative), both signs; K-C15c +3.0 deg fork pitch (nose-up: eye moves fore) through the same functions.
Runs the g5 deposited re-solve (n13_g5_resolve.py) and appends the joint cases. env G5_HAND, G8_TH, G8_OFF, G8_DEYE."""
import os, runpy, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
src = (HERE / "n13_g5_resolve.py").read_text()
# N13 g8b (lead close P1/P2): G8B_PAD = hand pad re-angle in world BLG deg (BL -0.45) added to every judged base;
# G8B_SEAT = seat flat span (BL 5.50) replacing 2*(A-(H_HEAD-END_T)) in the a4e source (K-B17c re-plants with it)
_a4e = (HERE / "n13_b_a4e.py").read_text()
if os.environ.get("G8B_SEAT"):
    _o = "seat_span = 2 * (A - (H_HEAD - END_T))"
    assert _a4e.count(_o) == 1
    _a4e = _a4e.replace(_o, "seat_span = %s" % os.environ["G8B_SEAT"])
if os.environ.get("G8B_PAD"):
    _o = "def judge(cases, tau_f, seat_err, base_off=0.0):\n"
    assert _a4e.count(_o) == 1
    _a4e = _a4e.replace(_o, _o + "    base_off = base_off + %s\n" % os.environ["G8B_PAD"])
src = src.replace('src = (HERE / "n13_b_a4e.py").read_text()', 'src = _A4E_SRC')
add = r'''
th, off, de = float(os.environ["G8_TH"]), float(os.environ["G8_OFF"]), float(os.environ["G8_DEYE"])
g8 = []
def jcase(sgn, th_, off_):
    dx = de * math.sin(math.radians(th_)) + off_
    cs = g["cock_admit"](g["seat_span"] / 2, g["Lc"], g["tau_f"], cg_shift_x=sgn * dx)
    blg = g["judge"](cs, g["tau_f"], g["seat_tilt"], base_off=sgn * th_)[0]
    rob = min(-c["x_line"] for c in cs)
    return blg, rob, dx
for sgn in (1, -1):
    blg, rob, dx = jcase(sgn, th, off)
    g8.append("GATE G-JOINT-FN %s sign %+d: fork %+.3f deg in the hang plane, CG %+.4f (aft +): BOGIE-DIR(cocked) BLG min %.3f %s (>= +0.5); "
              "G-ROBUST %.3f %s (>= %.3f)" % (HAND, sgn, sgn * th, sgn * dx, blg, "PASS" if blg >= 0.5 else "FAIL", rob,
                                             "PASS" if rob >= g["rob_thr"] else "FAIL", g["rob_thr"]))
blg, rob, dx = jcase(1, 3.0, 0.0)
blg2, rob2, dx2 = jcase(-1, 3.0, 0.0)
for nm_, b_, r_ in (("pads +3.0 / eye aft", blg, rob), ("nose-up: pads -3.0 / eye fore", blg2, rob2)):
    f = b_ < 0.5 or r_ < g["rob_thr"]
    g8.append("CONTROL K-C15c %s fork pitched 3.0 deg (%s): BLG %.3f, G-ROBUST %.3f -> %s" % (HAND, nm_, b_, r_,
              "NEGATIVE CONTROL OK" if f else "INFO non-discriminating (passes both)"))
(SC / "gate-lines-g8.txt").write_text("\n".join(g8) + "\n"); print("\n".join(g8))
'''
src = src + add
g0 = dict(__name__="g8", __file__=str(HERE / "n13_g5_resolve.py"), _A4E_SRC=_a4e)
exec(compile(src, "n13_g8_bdir", "exec"), g0)
