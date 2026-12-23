"""A6 s5.4: seated copy of a unit set for A1/A2/A3 / G-STAND (rows read the as-printed seat, not the CAD).

usage: n7_a6_seated.py SRC_UNITS DST_UNITS SEATS_JSON
  stand units: every parts npz (v) and every units.json body-frame point moved along body z by the measured seat dz
  (seats.json 'stand'; as-seated = CAD + dz; + = higher).  Table units copied unchanged.
"""
import json, shutil, sys
from pathlib import Path
import numpy as np

PT3 = ("P", "top", "brace_end", "knee", "loc_body")
LST3 = ("axles", "bta")
SCAL = ("seat_face_body_z", "flange_under_body_z", "b_shoulder")


def main():
    S, D, SJ = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text())
    st = SJ["stand"]
    (D/"parts").mkdir(parents=True, exist_ok=True)
    uj = json.loads((S/"units.json").read_text())
    for nm, inf in uj.items():
        k, state = nm.split("-")
        dz = float(st[k]) if state == "stand" else 0.0
        for f in sorted((S/"parts").glob(nm+"*.npz")):
            if f.stem != nm and f.stem not in (nm+"-white", nm+"-alloy", nm+"-charcoal"):
                continue
            z = dict(np.load(f, allow_pickle=True))
            if dz:
                v = np.array(z["v"], float); v[:, 2] += dz; z["v"] = v.astype(z["v"].dtype)
            np.savez(D/"parts"/f.name, **z)
        if not dz:
            continue
        for key in PT3:
            if key in inf:
                p = list(inf[key]); p[2] = float(p[2])+dz; inf[key] = p
        for key in LST3:
            if key in inf:
                inf[key] = [[a[0], a[1], float(a[2])+dz] for a in inf[key]]
        for key in SCAL:
            if key in inf and isinstance(inf[key], (int, float)):
                inf[key] = float(inf[key])+dz
        if "bbox" in inf:
            b = list(inf["bbox"]); b[2] = float(b[2])+dz; b[5] = float(b[5])+dz; inf["bbox"] = b
        if "door" in inf:
            inf["door"] = [[a[0], float(a[1])+dz] for a in inf["door"]]
        inf["a6_seated_dz"] = dz
        print("a6 seated %s: body z %+.3f (seats.json) -> parts + units.json points moved" % (nm, dz))
    (D/"units.json").write_text(json.dumps(uj, indent=1))
    for extra in ("print",):
        if (S/extra).exists() and not (D/extra).exists():
            (D/extra).symlink_to(S/extra)


if __name__ == "__main__":
    main()
