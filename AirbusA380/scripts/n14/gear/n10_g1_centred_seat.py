# r4 report-only: hang seat with the pin centred in the deposited eye (seat offset 0,0), same contact solver as G-STOP
import sys, json, math
from pathlib import Path
import numpy as np
import n10_g1_gates as GT
out = Path(sys.argv[1]).resolve()
P, args, D, layers, mass, meta = GT.load(out)
for n, m in meta.items():
    m["hand"] = "R" if (n.startswith("CTL") or n[1] == "R") else "L"
res = {}
for gh in ("WR", "WL", "BR", "BL"):
    A, B, Pn = gh + "-bogie-A", gh + "-bogie-B", gh + "-leg-lower"
    p = meta[A]["params"]
    ok, fr = GT.S.fit(meta, layers, Pn, A, B)
    pk = {n: GT.S.top_at(layers[n], (meta[n]["cx"], meta[n]["cy"] + meta[n]["s"] * -1.95))
          for n in meta if meta[n]["kind"] == "half"}
    C = GT.R5.ctx(meta, layers, fr, A, B, Pn, pk)
    a = GT.S.contact_angle(C["bog_raw"], C["pad"], C["piv_b"], C["eye"], np.array([0.0, 0.0]), 0.0, p["stop"] + 10, +1)[0]
    ruled = getattr(GT, "RULED", {}).get(gh[0], p["stop"])   # r9: B14 G-STOP v2 ruled seat, not the r8 build parameter
    res[gh] = dict(centred_seat=a, ruled=ruled, seat_c=C["c"])
    print("REPORT centred seat %s %.2f deg body (pin centred in the deposited eye; ruled %.1f; play radius c %.3f)" % (gh, a, ruled, C["c"]))
(out / "centred-seat.json").write_text(json.dumps(res, indent=1))
