"""C31 c31kitseam helper: the C30-frame G5 / G12 detector controls (run with C31_K = 1.0; the J1 key is absolute, so the C30 control
jobs exercise the same detector).  Each must FAIL:
  C-E1 G5-sup support on the flanks (PJ-S-ctl ctl_fore_wide, blocker hole +-3.0); G12-key 1.0 neck at X+15; G5 no-support hex (pc-hex).
usage: C31_K=1.0 c31seamctl.py C30_PROOF_DIR
"""
import json
import os
import sys
from pathlib import Path

assert os.environ.get("C31_K", "1.0") == "1.0"
sys.path.insert(0, str(Path(__file__).parent))
import proof_gates as Q  # noqa: E402
import c30paths as P  # noqa: E402

D = Path(sys.argv[1])
ci = json.loads((D / "PJ-S-ctl/pjs_ctl_info.json").read_text())
RC = P.load(D / "PJ-S-ctl/C30_PJ-S_controls.gcode.3mf")
kw = Q.key_measure(RC, "ctl_fore_wide", None, ci["ctl_fore_wide"]["bed_offset"], None)
Q.control("C30-frame C-E1 G5-sup support on the flanks (PJ-S-ctl ctl_fore_wide, blocker hole +-3.0)", not Q.sup_ok(kw), Q.sup_msg(kw))
kn = Q.key_measure(RC, "ctl_fore_neck", None, ci["ctl_fore_neck"]["bed_offset"], None)
Q.control("C30-frame G12-key 1.0 neck at X+15 (deposits)", not (kn["min_Sx"] >= 210 and kn["min_Sy"] >= 210),
          f"min Sx {kn['min_Sx']} min Sy {kn['min_Sy']}")
R2c = P.load(Q.CHAL / "pc-hex/sliced.3mf")
v = P.run_verdict(P.unbacked_runs(R2c, ~P.feat_mask(R2c, P.SKIP_TEST)))
Q.control("C30-frame G5 unbacked: no-support hex (pc-hex)", not v["ok"], f"worst run {v['worst_run']} floating {v['n_floating']}")
