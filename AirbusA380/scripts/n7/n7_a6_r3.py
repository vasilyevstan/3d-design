"""A6 s1 R3 flange read, as-seated (exit 1 on any FAIL or CONTROL PASSED (BAD)).

usage: n7_a6_r3.py UNITS_DIR GJOINT_JSON U7_DIR
  read = skin (n7_views_collar method: median skin_low 3.2 fore/aft/in/out of the unit top point) - flange underside with the unit
  as seated: the seat face on the land (design seat), i.e. the CAD underside with the rigid delta removed (W: face-only offset, datum 0).
  Caps: B units <= 0.62 (A6 s1), N and W <= 0.60.  INFO: the CAD-frame read and the read with the measured G-JOINT residual applied.
  Control: the u7 B-stand read (CAD frame shifted by delta -0.039) must FAIL the B cap.
"""
import json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import n7_units_a5 as UA

CAP = {"N": .60, "W": .60, "B": .62}


def skin_at(inf):
    tx, ty = inf["top"][:2]
    return float(np.median([UA.skin_low(tx+dx, ty+dy) for dx, dy in ((3.2, 0), (-3.2, 0), (0, 3.2), (0, -3.2))]))


def main():
    U, GJ, U7 = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    uj = json.loads((U/"units.json").read_text())
    gj = json.loads(GJ.read_text())["res"]
    bad = 0
    out = {}
    for nm in ("N-stand", "WR-stand", "WL-stand", "BR-stand", "BL-stand"):
        inf = uj[nm]
        ss = inf.get("seat_snap", {})
        dlt = float(ss["body_dz"]) if ss.get("kind") == "rigid" else 0.0
        zu = float(inf["flange_under_body_z"])
        sk = skin_at(inf)
        zs = zu-dlt
        rd = sk-zs
        cap = CAP[nm[0]]
        ok = rd <= cap+1e-9
        bad += not ok
        r = float(gj[nm]["dev"]) if nm in gj else float("nan")
        out[nm] = dict(skin=sk, underside_cad=zu, delta_body=dlt, underside_seated=zs, read=rd, cap=cap, residual=r, read_with_residual=rd-r, ok=ok)
        print("GATE R3-A6 %s as-seated flange read: skin %.3f - underside %.3f (CAD %.3f, delta body %+.4f removed) = %+.3f (cap %.2f) -> %s | INFO CAD-frame read %+.3f; with the measured residual %+.3f applied %+.3f (%.1f mm real)"
              % (nm, sk, zs, zu, dlt, rd, cap, "PASS" if ok else "FAIL", sk-zu, r, rd-r, (rd-r)*250))
    u7 = json.loads((U7/"units.json").read_text())["BR-stand"]
    r7 = skin_at(u7)-float(u7["flange_under_body_z"])
    c_ok = not (r7 <= CAP["B"]+1e-9)
    bad += not c_ok
    print("CONTROL R3-A6 u7 BR-stand read (CAD frame shifted by delta %+.4f): %+.3f vs B cap %.2f -> %s"
          % (float(u7["seat_snap"]["body_dz"]), r7, CAP["B"], "NEGATIVE CONTROL OK" if c_ok else "CONTROL PASSED (BAD)"))
    (U.parent/("r3-a6-%s.json" % U.name)).write_text(json.dumps(dict(units=out, control_u7_B=r7), indent=1, default=float))
    print("R3-A6 %s" % ("PASS" if not bad else "FAIL"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
