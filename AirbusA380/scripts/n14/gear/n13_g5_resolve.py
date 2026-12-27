#!/usr/bin/env python3
"""N13 g5 C6 re-solve: runs the v6-final B solver (n13_b_a4e.py source, unchanged gate code) with moving2() replaced by
the DEPOSITED moving set (G1A rod + fork + bogie A/B volumes and first moments from OUT/deposits.pkl, mapped to body by
parts.json print_to_body; glue bead added) -> G-EXTEND, G-SEAT-SEQ (+ controls), BOGIE-DIR(cocked) + G-ROBUST (+ controls).
Scratch: B.OUT -> OUT/resolve (P1F crops linked from s1); never writes s1. usage: n13_g5_resolve.py OUT"""
import json, math, os, pickle, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path(sys.argv[1]).resolve()
SC = OUT / "resolve" / os.environ.get("G5_HAND", "BR"); SC.mkdir(parents=True, exist_ok=True)
import n13_b_slider as B  # noqa: E402
for h in ("BR", "BL"):
    d = SC / ("p1f_%s_crop.stl" % h)
    if not d.exists() and not d.is_symlink():
        d.symlink_to(B.OUT / ("p1f_%s_crop.stl" % h))
B.OUT = SC
D = pickle.loads((OUT / "deposits.pkl").read_bytes())
P = {(q["plate"], q["name"]): q for q in json.loads((OUT / "parts.json").read_text())["parts"]}
RHO = float(os.environ.get("G5_RHO", "1.24e-3"))      # g/mm3, PLA (slicer filament density)
GLUE_MM3, GLUE_RHO = 0.5, 1.10e-3                       # CA bead at the foot joint (assumed, conservative upper)


def dep(nm):
    q = P[("G1A", nm)]; M = np.array(q["print_to_body"]); v = 0.0; mom = np.zeros(3)
    for ext, (vol, m1) in D["G1A"]["mass"][nm].items():
        v += vol; mom += np.asarray(m1)
    cg = (M @ np.r_[mom / v, 1.0])[:3]
    return v * RHO, cg, v


def moving_dep(hand):
    mr, cr, vr = dep(hand + "-rod"); mf, cf, vf = dep(hand + "-fork")
    ys = abs(cr[1]); zfoot = 7.527 - 0.60
    mg, cgg = GLUE_MM3 * GLUE_RHO, np.array([184.875, cr[1], zfoot])
    m_l = mr + mf + mg; cg_l = (mr * cr + mf * cf + mg * cgg) / m_l
    # bogies are N12 bytes (no print_to_body): deposited volume -> mass; CG = N12 CAD table CG (same bytes)
    vb_ = {k: sum(vv[0] for vv in D["G1A"]["mass"][hand + k].values()) for k in ("-bogie-A", "-bogie-B")}
    ma, mb = vb_["-bogie-A"] * RHO, vb_["-bogie-B"] * RHO
    ca = cb = np.array(B.masses["bogies_moving"]["BR"]["cg_body"]["table"])
    m_b = ma + mb; cg_b = ca.copy()
    return dict(m_l=m_l, cg_l=cg_l, m_b=m_b, cg_b=cg_b, parts=dict(rod=(mr, cr.tolist()), fork=(mf, cf.tolist()), glue=(mg, cgg.tolist()),
                                                                      bogieA=(ma, ca.tolist()), bogieB=(mb, cb.tolist())))


MV = {h: moving_dep(h) for h in ("BR", "BL")}
for h, m in MV.items():
    print("DEPOSIT moving set %s: rod %.4f g, fork %.4f g, glue %.4f g -> lower %.4f g CG %s; bogie A+B %.4f g CG %s (N12 carried: "
          "bogie %.4f g CG table %s, lower %.4f g)" % (h, m["parts"]["rod"][0], m["parts"]["fork"][0], m["parts"]["glue"][0], m["m_l"],
          np.round(m["cg_l"], 3).tolist(), m["m_b"], np.round(m["cg_b"], 3).tolist(), B.masses["bogies_moving"]["BR"]["grams"],
          B.masses["bogies_moving"]["BR"]["cg_body"]["table"], B.masses["parts"]["BR-leg-lower"]["grams"]["total"]), flush=True)
HAND = os.environ.get("G5_HAND", "BR")
m = MV[HAND]
cgl = m["cg_l"].copy(); cgb = m["cg_b"].copy()
cgl[1] = abs(cgl[1]); cgb[1] = abs(cgb[1])          # solver is the BR (+Y) pitch-plane model; BL mirrored in Y
src = (HERE / "n13_b_a4e.py").read_text()
a = src.index("def moving2(extra=0.0):"); b = src.index("mov = moving2()")
new = ('def moving2(extra=0.0):\n    return dict(m_b=%r, cg_b_table=np.array(%r), m_l=%r, cg_l=np.array(%r), rho=%r, v_head=0.0, m_head=0.0)\n\n\n'
       % (m["m_b"], cgb.tolist(), m["m_l"], cgl.tolist(), RHO))
src = src[:a] + new + src[b:]
src = src.replace('emit("# N13 B recompute', 'emit("# g5 C6 RE-SOLVE (deposited moving set %s) of' % HAND)
os.environ["HO_NAME"] = "handoff-B-resolve-%s.json" % HAND
g = dict(__name__="g5resolve", __file__=str(HERE / "n13_b_a4e.py"))
exec(compile(src, "n13_b_a4e[g5]", "exec"), g)
(SC / ("moving-%s.json" % HAND)).write_text(json.dumps({k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in m.items()}, indent=1))
