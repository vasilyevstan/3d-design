"""A6 s1 R3 flange read, as-seated (exit 1 on any FAIL or CONTROL PASSED (BAD)).

A6 note R3 (lead): the as-seated read WITH the measured G-JOINT residual binds; B cap <= 0.64; no geometry change.
usage: n7_a6_r3b.py UNITS_DIR GJOINT_JSON U7_DIR U7_GJOINT_JSON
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

CAP = {"N": .60, "W": .60, "B": .64}


def skin_at(inf):
    tx, ty = inf["top"][:2]
    return float(np.median([UA.skin_low(tx+dx, ty+dy) for dx, dy in ((3.2, 0), (-3.2, 0), (0, 3.2), (0, -3.2))]))


def main():
    U, GJ, U7, GJ7 = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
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
        r = float(gj[nm]["dev"])
        rd = sk-zs-r
        cap = CAP[nm[0]]
        ok = rd <= cap+1e-9
        bad += not ok
        out[nm] = dict(skin=sk, underside_cad=zu, delta_body=dlt, underside_seated=zs, read_as_seated=rd, cap=cap, residual=r, read_delta_removed=sk-zs, ok=ok)
        print("GATE R3-A6b %s as-seated flange read (A6 note R3): skin %.3f - (underside %.3f [CAD %.3f, delta body %+.4f removed] %+.3f measured seat residual) = %+.3f (%.1f mm real) (cap %.2f) -> %s | INFO CAD-frame %+.3f, delta-removed only %+.3f"
              % (nm, sk, zs, zu, dlt, r, rd, rd*250, cap, "PASS" if ok else "FAIL", sk-zu, sk-zs))
    u7 = json.loads((U7/"units.json").read_text())["BR-stand"]
    d7 = float(u7["seat_snap"]["body_dz"]); g7 = float(json.loads(GJ7.read_text())["res"]["BR-stand"]["dev"])
    r7 = skin_at(u7)-(float(u7["flange_under_body_z"])-d7)-g7
    c_ok = not (r7 <= CAP["B"]+1e-9)
    bad += not c_ok
    print("CONTROL R3-A6b u7 BR-stand as-seated read (delta body %+.4f removed, measured residual %+.4f applied): %+.3f vs B cap %.2f -> %s"
          % (d7, g7, r7, CAP["B"], "NEGATIVE CONTROL OK" if c_ok else "CONTROL PASSED (BAD)"))
    (U.parent/("r3-a6b-%s.json" % U.name)).write_text(json.dumps(dict(units=out, control_u7_B=r7), indent=1, default=float))
    print("R3-A6b %s" % ("PASS" if not bad else "FAIL"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
