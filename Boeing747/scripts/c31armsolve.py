"""C31 FINAL-D (cont.) E2(c) body aft wedge arm: 3-D solve of the truck walls on the SLOTTED mesh.
psi_c: the H-nominal hanging state (c 0.125, du 0, dv 0) first touches the climb wall at 7.00 (+-0.10 gate; solved to 0.02).
psi_l: the table-state T gap (min over the FINAL-C T x dv states, theta 0) = 0.250 (D2 table; gate >= 0.20).
Usage: PY c31armsolve.py OUT [--s 0.30]"""
import json
import math
import os
import sys
import time

import c31geo as C
import c31gstop as T

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
S_OFF = float(sys.argv[sys.argv.index("--s") + 1]) if "--s" in sys.argv else C.ARM["s"]
t0 = time.time()


def pair(psi_l, psi_c):
    return T.Pair("body", {"arm": {"psi_l": psi_l, "psi_c": psi_c, "s": S_OFF}}, label=f"l{psi_l:.2f} c{psi_c:.2f}")


def climb_nom(psi_c, psi_l=-110.0):
    P = pair(psi_l, psi_c)
    lo_hi = T.first_contact(P, T.h_nominal("body"), 1, 2.0, C.CLIMB["body"] + 2.5, coarse=2.0)
    if lo_hi[0] is None:
        return 0.0
    return None if lo_hi[1] is None else 0.5 * (lo_hi[0] + lo_hi[1])


def t_min(psi_l, psi_c):
    P = pair(psi_l, psi_c)
    lvl = P.sp.get("level")
    best = 9.0
    for lab, st, _ in T.t_states("body"):
        pz = P.pose(0.0, st)
        d = -1.0 if T.hit(pz, P.truck) else pz.min_gap(lvl, 1.0)
        best = min(best, d)
    return best


def bisect(f, a, b, target, tol, inc=True, label=""):
    fa, fb = f(a), f(b)
    print(f"  {label} bracket f({a})={fa} f({b})={fb}")
    for _ in range(30):
        if abs(b - a) <= tol:
            break
        m = 0.5 * (a + b)
        fm = f(m)
        print(f"  {label} f({m:.4f}) = {fm}")
        if fm is None:
            fm = 99.0
        if (fm < target) == inc:
            a = m
        else:
            b = m
    return 0.5 * (a + b)


res = {"s": S_OFF}
# 1) climb wall: theta_c increases with psi_c (wall further up = later contact)
psi_c = bisect(lambda p: climb_nom(p), -86.0, -74.0, C.CLIMB["body"], 0.02, inc=True, label="psi_c")
res["psi_c"] = round(psi_c, 3)
res["theta_c_nominal"] = climb_nom(psi_c)
print(f"psi_c {psi_c:.3f}: nominal climb {res['theta_c_nominal']}")
# 2) level wall: T gap decreases as psi_l increases (wall closer to the arm's lower face at 0 deg)
psi_l = bisect(lambda p: t_min(p, psi_c), -116.0, -100.0, 0.250, 0.02, inc=False, label="psi_l")
res["psi_l"] = round(psi_l, 3)
res["t_min"] = t_min(psi_l, psi_c)
print(f"psi_l {psi_l:.3f}: T min {res['t_min']:.4f}")
res["secs"] = round(time.time() - t0, 1)
json.dump(res, open(os.path.join(OUT, "c31armsolve.json"), "w"), indent=1)
print("ARM SOLVE", json.dumps(res))
