"""C30 kit-level seam gates G5 / G12-key on the shipped P1 (fore, male key) and P2 (aft, receiver) G-code, using the
same deposit measurement as the PJ-S proof gates (proof_gates.key_measure / clearance), each with its negative control.
usage: c30kitseam.py PROJECT SLICE_JSON PROOF_DIR OUT_JSON
FF6 / FF10 C07: G5-sup = exact capsule contact (proof_gates.support_contact) with road A / road B / bin controls; clearance on the
full 6 x 81 inventory (972 sides) with the single-pair / station / strip / 0.00 controls; width-true anchors, any-sample run region.
Exit 1 when a gate fails or a control does not fail.
"""
import json
import sys
from pathlib import Path

import numpy as np

PROJ, SJ, PROOF, OUTJ = map(Path, sys.argv[1:5])
sys.argv = [sys.argv[0], str(PROOF)]
sys.path.insert(0, str(Path(__file__).parent))
import proof_gates as Q  # noqa: E402
import c30paths as P  # noqa: E402
import c30geo as G  # noqa: E402

lay = json.loads(SJ.read_text())["layout"]


def single_mask(R, obj_name):
    return (~P.feat_mask(R, P.SKIP_TEST)) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)


def bed_z(R):
    m = single_mask(R, None)
    z = R["ztop"][m]
    return float(z.min() - np.median(R["h"][m][z == z.min()]))


Q.model_mask = single_mask          # P1/P2 are single-object plates: no object labels in the G-code
Q.zshift = bed_z

for nm in ("Fuselage_Fore", "Fuselage_Aft"):
    r = np.array(lay[nm]["rot"]); assert np.allclose(r, np.eye(3)), nm
d_f = lay["Fuselage_Fore"]["offset"]; d_a = lay["Fuselage_Aft"]["offset"]
R1 = P.load(PROJ, 1); R2 = P.load(PROJ, 2)
kf = Q.key_measure(R1, "Fuselage_Fore", None, d_f, None)
ka = Q.key_measure(R2, None, "Fuselage_Aft", None, d_a)
k = {**kf, **ka}
cv = Q.clearance_verdict(k)
res = dict(key={a: b for a, b in k.items() if a not in ("male_w", "rec", "_ctx")}, clearance=cv.pop("cl"), clearance_inventory=cv)
Q.gate("KIT G5 key clearance 0.08-0.15/side, full 6 x 81 station/course inventory (972 sides)", cv["ok"], Q.clearance_msg(cv))
spare = k["pocket_depth"] - k["male_len"]
Q.gate("KIT G5 engagement >= 18.0, pocket spare >= 0.60", k["engagement"] >= 18.0 and spare >= 0.60,
       f"engagement {k['engagement']:.3f} male {k['male_len']:.3f} pocket {k['pocket_depth']:.3f} spare {spare:.3f}")
Q.gate_sup("KIT G5-sup", k)
# unbacked runs in the key window (male region on P1, receiver region on P2)
ub = {}
for R, nm, d, cond in ((R1, "P1_male", d_f, lambda ax, ay, az: (ax > G.X_CUT - 2.5) & (np.abs(ay) < 10.5) &
                        (np.abs(az - G.KEY_Z) < G.KEY_H / 2 + 2.6)),
                       (R2, "P2_receiver", d_a, lambda ax, ay, az: (ax < G.X_CUT + 22) & (np.abs(ay) < 10.5) &
                        (np.abs(az - G.KEY_Z) < G.KEY_H / 2 + 2.6))):
    zs = bed_z(R)
    m = single_mask(R, None)
    allr = P.unbacked_runs(R, m & ~P.feat_mask(R, ("Sparse infill",)))
    runs = [r for r in allr if P.run_in(r, cond, d, zs)]          # FF10 C07: any sample of the run in the region
    ub[nm] = P.run_verdict(runs)
    ub[nm]["floating_ex"] = [dict(z=round(r["z"] - zs - d[2], 4), run=r["run"], feat=r["feat"], w=r.get("w"),
                                  at=[round(r["xy"][0] - d[0] - G.X_CUT, 3), round(r["xy"][1] - d[1], 3)])
                             for r in runs if not r["anchored_both"] or r["run"] > 4.0][:6]
res["unbacked"] = ub
Q.gate("KIT G5 key unbacked run <= 4.0, both anchors >= 0.03 (width-true bite)", all(v["ok"] for v in ub.values()),
       "; ".join(f"{n} worst {v['worst_run']} floating {v['n_floating']} long {v['n_long']}" for n, v in ub.items()))
Q.gate("KIT G12-key deposited Sx, Sy >= 210 every 0.5 slab 0-18.0", k["min_Sx"] >= 210 and k["min_Sy"] >= 210,
       f"min Sx {k['min_Sx']} min Sy {k['min_Sy']}")
# ---- controls (same predicates)
mw0 = {s: k["rec"][s] for s in k["male_w"] if s in k["rec"]}            # male flanks = receiver walls (0.00/side)
res["clearance_controls"] = Q.clearance_controls("KIT", k, dict(k, male_w={**k["male_w"], **mw0}))
Q.anchor_control_lines("KIT")
sp19 = 19.0 - k["male_len"]
Q.control("KIT G5 19.0 pocket", not (k["engagement"] >= 18.0 and sp19 >= 0.60), f"spare {sp19:.3f}")
ci = json.loads((PROOF / "PJ-S-ctl/pjs_ctl_info.json").read_text())
RC = P.load(PROOF / "PJ-S-ctl/C30_PJ-S_controls.gcode.3mf")
res["ff6_controls"] = Q.ff6_controls("KIT", R1, kf)               # C-E2, C-E3, road A, road B, 3 mm bins (kit P1 bytes)
LINES1 = list(Q.LINES)
import importlib  # noqa: E402
Q2 = importlib.reload(Q)                                                   # labelled multi-object control job: original helpers
kw = Q2.key_measure(RC, "ctl_fore_wide", None, ci["ctl_fore_wide"]["bed_offset"], None)
Q2.control("KIT C-E1 G5-sup support on the flanks (PJ-S-ctl ctl_fore_wide, blocker hole +-3.0)", not Q2.sup_ok(kw), Q2.sup_msg(kw))
kn = Q2.key_measure(RC, "ctl_fore_neck", None, ci["ctl_fore_neck"]["bed_offset"], None)
Q2.control("KIT G12-key 1.0 neck at X+15 (deposits)", not (kn["min_Sx"] >= 210 and kn["min_Sy"] >= 210),
           f"min Sx {kn['min_Sx']} min Sy {kn['min_Sy']}")
R2c = P.load(Q2.CHAL / "pc-hex/sliced.3mf")
v = P.run_verdict(P.unbacked_runs(R2c, ~P.feat_mask(R2c, P.SKIP_TEST)))
Q2.control("KIT G5 unbacked: no-support hex (pc-hex)", not v["ok"], f"worst run {v['worst_run']} floating {v['n_floating']}")
res["lines"] = LINES1 + Q2.LINES
OUTJ.write_text(json.dumps(res, indent=1, default=str))
bad = [s_ for s_ in res["lines"] if (s_.startswith("GATE") and ": PASS" not in s_) or (s_.startswith("CONTROL") and "NEGATIVE CONTROL OK" not in s_)]
sys.exit(1 if bad else 0)
