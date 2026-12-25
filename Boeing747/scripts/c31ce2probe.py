"""C-E2 probe (D-C31-F8-3): G5-sup contact at windows 0.25 + n x 0.24 on the C31 bytes; per support course under the key bottom
(air gap, half-width).  usage: c31ce2probe.py P_3MF PLATE FORE_NAME SLICE_JSON"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import sys
from pathlib import Path

import numpy as np

P3, PLATE, FORE, SJ = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
sys.argv = [sys.argv[0], str(CP.c30("build/proof6"))]
sys.path.insert(0, str(Path(__file__).parent))
import proof_gates as Q  # noqa: E402
import c30paths as P  # noqa: E402
import c30geo as G  # noqa: E402
from c31kitkey import K  # noqa: E402

lay = json.loads(SJ.read_text())["layout"]
Q.model_mask = lambda R, nm: K.single_mask(R, nm)
Q.zshift = K.bed_z
R = P.load(P3, PLATE)
ids = [k for k, v in R["names"].items() if v == FORE]
sel = (R["obj"] == ids[0]) if ids else np.ones(len(R["x0"]), bool)
d = K.to_aircraft(R, sel, FORE, lay)
k = Q.key_measure(R, FORE, None, d, None)
m_, d_, z_ = k["_ctx"]
for n in range(0, 4):
    win = round(0.25 + 0.24 * n, 2)
    c = Q.support_contact(R, m_, d_, z_, win=win)
    print(f"win {win}: hw {c['support_contact_hw']} area {c['support_contact_area']} overlap {c['support_overlap_male']} "
          f"above {c['support_above_bottom']} ok {Q.sup_ok(dict(k, **c))}", flush=True)
