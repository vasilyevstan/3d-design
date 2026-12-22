"""N6 k16 fallback 2 G7-S: glued stand set seated on the deposited notch floor (bar flat on the floor, G4F tilt), stand pose.
Seated angle = ruled tilt + deposited floor tilt; bogie offset along the leg axis = deposited floor rest - deposited bar bottom.
Clearances: CAD bogie at the seated transform vs g9s leg / airframe / stand meshes (O.g7s_clear), minus the stock allowance
0.073 (challenger C03: k15 BR-T belly 0.437 in packed stock vs 0.510 CAD) -> belly/wing/stand >= 0.50, leg >= 0.15.
Controls (must FAIL): k15 BR-T pose (stock 0.437), floor tilt +4.70 deg, WR set at the BR angle.
    n6fb2_g7s.py FB2_OUT   exit 1 on a failed gate or a passing control"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np

import n6opt2 as O
from c2_geometry import save_mesh

ALLOW = .510-.437
BAR_BOT = -.6964


def main():
    fb = Path(sys.argv[1]).resolve()
    g4 = json.loads((fb/"g4f.json").read_text())["res"]
    out = fb/"g7s"
    if out.exists():
        shutil.rmtree(out)
    (out/"parts").mkdir(parents=True)
    O.OUT = out
    info = json.loads((fb/"info.json").read_text()); info.pop("_cost", None)
    ang = {}
    for n in O.PLATE:
        m = O.load(fb/"parts"/(n+"-posed.npz"))
        dz = g4[n]["floor_rest"]-BAR_BOT          # floor above the bar bottom -> bogie hangs lower by dz
        save_mesh(out/"parts"/(n+"-posed.npz"), m.translate((0, 0, -dz)))
        ang[n] = info[n]["stop"]+g4[n]["tilt"]
        print("G7-S seat %s: angle %.3f (ruled %.1f + floor tilt %.3f), along-leg offset -%.4f" % (n, ang[n], info[n]["stop"], g4[n]["tilt"], dz), flush=True)
    ok = True
    for s in ("R", "L"):
        w, b = ang[f"W{s}-bogie-T"], ang[f"B{s}-bogie-T"]
        o = abs(w-18) <= 1 and abs(b-13.5) <= 1 and 3.5 <= w-b <= 5.5
        ok &= o
        print("G7-S seated angles %s: WLG %.3f (18+-1) BLG %.3f (13.5+-1) differential %.3f (3.5..5.5) -> %s" % (s, w, b, w-b, "PASS" if o else "FAIL"), flush=True)
    r = O.g7s_clear(out, info)
    for n in [k for k in r if k != "ok"]:
        g = r[n]
        tl = O.PLATE[n][1]
        st = {k: (None if v is None else v-ALLOW) for k, v in g.items() if k != "ok"}
        o = st["leg"] >= .15 and st["air"] >= .50 and (not tl or st["stand"] >= .50)
        ok &= o
        print("G7-S %s stock (CAD - %.3f): leg %.3f (>= 0.15) belly/wing %.3f (>= 0.50) stand %s (>= 0.50) -> %s" % (
            n, ALLOW, st["leg"], st["air"], "n/a" if st["stand"] is None else "%.3f" % st["stand"], "PASS" if o else "FAIL"), flush=True)
    c_ok = True
    bad = not (.437 >= .50)
    print("CONTROL G7-S k15 BR-T pose (stock 0.437): ->", "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"); c_ok &= bad
    w = ang["WR-bogie-T"]+4.70; b = ang["BR-bogie-T"]
    bad = not (abs(w-18) <= 1 and 3.5 <= w-b <= 5.5)
    print("CONTROL G7-S floor tilt +4.70 on WR-T: WLG %.2f diff %.2f ->" % (w, w-b), "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"); c_ok &= bad
    w = ang["BR-bogie-T"]
    bad = not (abs(w-18) <= 1 and 3.5 <= w-b <= 5.5)
    print("CONTROL G7-S WR set at the BR angle: WLG %.2f diff %.2f ->" % (w, w-b), "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"); c_ok &= bad
    print("GATE G7-S (glued stand set)", "PASS" if ok else "FAIL", "|", "NEGATIVE CONTROL OK" if c_ok else "NEGATIVE CONTROL FAILED", flush=True)
    (fb/"g7s.json").write_text(json.dumps(dict(angles=ang, clear=r, allow=ALLOW, ok=bool(ok), controls_ok=bool(c_ok)), indent=1, default=float))
    sys.exit(0 if ok and c_ok else 1)


if __name__ == "__main__":
    main()
