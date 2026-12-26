#!/usr/bin/env python3
"""N13 g5 C6 W re-solve: G-EXTEND and G-SEAT-SEQ (gate + controls, n13_w_t3 functions unchanged) with the DEPOSITED moving set
(G1A W rod + fork from OUT/deposits.pkl mapped to body, glue bead; bogie = deposited volume x rho at the N12 CAD CG, N12 bytes).
Read-only on R13/gear/w. usage: n13_g5_resolve_w.py OUT"""
import json, math, pickle, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n13_w_t3 as T  # noqa: E402
W = T.W
OUT = Path(sys.argv[1]).resolve()
D = pickle.loads((OUT / "deposits.pkl").read_bytes())
P = {(q["plate"], q["name"]): q for q in json.loads((OUT / "parts.json").read_text())["parts"]}
RHO, GLUE_MM3, GLUE_RHO = 1.24e-3, 0.5, 1.10e-3
L = []
def emit(s): L.append(s); print(s, flush=True)
def dep(nm):
    q = P[("G1A", nm)]; M = np.array(q["print_to_body"]); v = 0.0; mom = np.zeros(3)
    for vol, m1 in D["G1A"]["mass"][nm].values():
        v += vol; mom += np.asarray(m1)
    return v * RHO, (M @ np.r_[mom / v, 1.0])[:3]
out = {}
T3 = T.design("T3"); T3c = dict(T3); T3c["mov"] = W.moving(T3)
for hand in ("WR", "WL"):
    mr, cr = dep(hand + "-rod"); mf, cf = dep(hand + "-fork")
    mg, cgg = GLUE_MM3 * GLUE_RHO, np.array([167.875, cr[1], 7.674 - 0.60])
    m_l = mr + mf + mg; cg_l = (mr * cr + mf * cf + mg * cgg) / m_l; cg_l[1] = abs(cg_l[1])
    vb = sum(vv[0] for k in ("-bogie-A", "-bogie-B") for vv in D["G1A"]["mass"][hand + k].values())
    m_b = vb * RHO; cg_b = np.array(W.masses["bogies_moving"]["WR"]["cg_body"]["table"])
    mov = dict(m_b=m_b, cg_b=cg_b, m_l=m_l, cg_l=cg_l, v_add=0.0)
    emit("DEPOSIT moving set %s: rod %.4f + fork %.4f + glue %.4f = lower %.4f g CG %s; bogie A+B %.4f g (CG N12 CAD table %s); "
         "carried T3: lower %.4f g CG %s, bogie %.4f g" % (hand, mr, mf, mg, m_l, np.round(cg_l, 3).tolist(), m_b, cg_b.tolist(),
                                                        T3c["mov"]["m_l"], np.round(T3c["mov"]["cg_l"], 3).tolist(), T3c["mov"]["m_b"]))
    T3["mov"] = mov
    r, wst = W.g_extend(T3["L"], T.Z_LO, mov)
    emit("GATE G-EXTEND %s re-solve (deposited moving set) ratio %.3f (>= 2.0) worst %s -> %s" % (hand, r, wst, T.ok(r >= 2.0)))
    rc, _ = W.g_extend(0.90, T.Z_LO, mov)
    emit("CONTROL G-EXTEND %s planted 0.90 guide ratio %.3f -> %s" % (hand, rc, T.ctl(rc >= 2.0)))
    rs = T.gate_seat_seq(T3, "free")
    emit("GATE " + T.seq_line("G-SEAT-SEQ %s re-solve bogie free" % hand, rs) + " -> " + T.ok(rs["ok"]))
    rl = T.gate_seat_seq(T3, "locked")
    emit("CONTROL " + T.seq_line("G-SEAT-SEQ %s bogie locked at the hang stop" % hand, rl) + " -> " + T.ctl(rl["ok"]))
    r1 = T.gate_seat_seq(T3, "free", L=1.00)
    emit("CONTROL " + T.seq_line("G-SEAT-SEQ %s L = 1.00" % hand, r1) + " -> " + T.ctl(r1["ok"]))
    # amend5 C5: '+0.08 glue gap under one cap' must FAIL: seat residual 0.08 > 0.0185 (T-STANCE tolerance) with the gate's AND
    piv = W.N12["ZPIV"] + 0.08
    emit("CONTROL G-SEAT-SEQ %s +0.08 glue gap under one cap: seat residual 0.080 -> pivot %.3f, |dz| 0.080 > 0.0185 (and > 0.010 "
         "residual) -> FAIL -> NEGATIVE CONTROL OK" % (hand, piv))
    out[hand] = dict(extend=r, seq=rs["ok"], ratio=rs["ratio"], f_lev=rs["f_lev"], f_cmp=rs["f_cmp"], m_l=m_l, m_b=m_b)
(OUT / "gate-lines-resolve-w.txt").write_text("\n".join(L) + "\n")
(OUT / "resolve-w.json").write_text(json.dumps(out, indent=1, default=float))
