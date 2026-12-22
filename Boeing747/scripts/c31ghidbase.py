"""C31 FINAL-F F3(b) G-HID-base, CAD part (the depth-gain part is c31ghidb_render.py --comps=base).

Usage: PY c31ghidbase.py OUT        (env C31_K=1.25, C31_BASE_GEO=<run4base>/geometry.json)

Removal = un-channelled no-stop body truck (base_ch False) minus the base truck (no-stop + base_channel), truck UNIT frame.
PASS: removal 0.344 +- 0.005 mm3; removal bbox inside u [1.50, 1.81], |v| <= 0.801, w [1.20, 2.41]; material left in
u [1.0, 1.80], |v| <= 0.80, w >= 0.5 of the base truck <= 0.001 mm3 (no sub-bead skin). The same material-left box is reported for
the shipped FB1 truck (INFO; F1b: FB1 removes nothing beyond the channel).
Controls (each must FAIL): (1) channel widened to |v| <= 1.00 (bbox / volume); (2) channel stopped at w 2.30 (material left);
(3) channel run 0.30 forward of COR_START (u 2.10) at |v| <= 1.70 (bbox).
"""
import json
import sys
from pathlib import Path

import c31geo as C  # noqa: E402
from c30geo import box  # noqa: E402

VOL, VTOL = 0.344, 0.005
BB = dict(u=(1.50, 1.81), v=0.801, w=(1.20, 2.41))
LEFT_BOX = (1.0, 1.80, -0.80, 0.80, 0.5, 20.0)
LEFT_MAX = 0.001


def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def check(name, bch, raw):
    base = C.truck31("body", base_ch=bch)[0]
    rem = raw - base
    v = vol(rem)
    bb = list(rem.bounding_box()) if v > 0 else None
    left = vol(base ^ box(*LEFT_BOX))
    ok_v = abs(v - VOL) <= VTOL
    ok_b = bb is not None and BB["u"][0] <= bb[0] and bb[3] <= BB["u"][1] and max(abs(bb[1]), abs(bb[4])) <= BB["v"] \
        and BB["w"][0] <= bb[2] and bb[5] <= BB["w"][1]
    ok_l = left <= LEFT_MAX
    ok = ok_v and ok_b and ok_l
    print(f"  {name}: removal {v:.4f} mm3 ({'ok' if ok_v else 'OUT'} {VOL} +- {VTOL}); bbox u {bb[0]:.4f}-{bb[3]:.4f} "
          f"v {bb[1]:.4f}..{bb[4]:.4f} w {bb[2]:.4f}-{bb[5]:.4f} ({'ok' if ok_b else 'OUT'} u {BB['u']} |v| <= {BB['v']} "
          f"w {BB['w']}); material left {left:.4f} mm3 ({'ok' if ok_l else 'OUT'} <= {LEFT_MAX})")
    return ok, dict(removal=v, bbox=bb, left=left, ok_vol=ok_v, ok_bbox=ok_b, ok_left=ok_l)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    raw = C.truck31("body", base_ch=False)[0]
    res, bad = {}, []
    ok, res["design"] = check("design base_channel (s 0.40, clear 0.06, |v| <= 0.80)", None, raw)
    fb1 = C.truck31("body", stops=True, stopset=C.default_stopset("body"))[0]
    res["fb1_left"] = vol(fb1 ^ box(*LEFT_BOX))
    res["fb1_vol"], res["raw_vol"] = vol(fb1), vol(raw)
    print(f"  INFO shipped FB1 truck {res['fb1_vol']:.4f} mm3 (raw no-stop {res['raw_vol']:.4f}); material left in the box "
          f"{res['fb1_left']:.4f} mm3")
    print(f"G-HID-base CAD {'PASS' if ok else 'FAIL'}: removal {res['design']['removal']:.4f}, bbox "
          f"{[round(x, 4) for x in res['design']['bbox']]}, material left {res['design']['left']:.4f}")
    for k, name, bch in (("ctl1", "(1) channel widened to |v| <= 1.00", dict(hv=1.00)),
                         ("ctl2", "(2) channel stopped at w 2.30", dict(w_max=2.30)),
                         ("ctl3", "(3) channel run to u 2.10 (COR_START + 0.30) at |v| <= 1.70", dict(fwd=(2.10, 1.70)))):
        cok, res[k] = check("CONTROL " + name, bch, raw)
        print(f"CONTROL G-HID-base {name}: {'PASS -> CONTROL BROKEN' if cok else 'FAIL -> NEGATIVE CONTROL OK'}")
        if cok:
            bad.append(k)
    (out / "ghidbase_cad.json").write_text(json.dumps(res, indent=1))
    print(f"SUMMARY G-HID-base CAD: gate {'PASS' if ok else 'FAIL'}; broken controls {bad or 'none'}")
    sys.exit(0 if ok and not bad else 1)


if __name__ == "__main__":
    main()
