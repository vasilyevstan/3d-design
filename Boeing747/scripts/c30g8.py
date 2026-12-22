"""C30 gate G8 (Z7 / B7 / FINAL-C FC2): CG + stand, with controls.

usage: c30g8.py RUN PROJECT SLICE_JSON [CG_NOMOD_JSON]
CG: c30cg.cg (deposited E of P1/P2/P3/P5; tower/support/raft/purge out; key + pins in; flush-into-infill is OFF in the recipe, so the
"with" and "without" values are identical and both are printed). Stand: deposited E of P4 mapped back through the layout.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30cg as CG  # noqa: E402
import c30geo as G  # noqa: E402
import c30stand as T  # noqa: E402

CG_MAX, OFF_MAX, TIP_MIN, STAND_MAX, NECK_MAX, SEAT_MIN, ROCK_MAX = 170.1, 0.50, 35.0, 52.0, 5.8, 9.5, 2.0
RES = []


def line(kind, name, ok, detail):
    RES.append(dict(kind=kind, name=name, ok=bool(ok), detail=detail))
    if kind == "GATE":
        print(f"GATE {name}: {'PASS' if ok else 'FAIL'} ({detail})")
    else:
        print(f"CONTROL {name}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok else 'PASSED - CONTROL BROKEN'} ({detail})")


def g8(cg, M, pivot, stand_m, stand_c, neck_d, seat, rock, clr, a=T.BASE_A, b=T.BASE_B):
    q = T.to_q(cg, pivot)
    off = math.hypot(q[0], q[1])
    Mt = M + stand_m
    comb = (np.asarray(cg) * M + np.asarray(stand_c) * stand_m) / Mt
    qc = T.to_q(comb, pivot)
    h = qc[2] - (-T.H - T.BASE_T)
    tip, d, ang = T.tip_deg(qc[:2], h, a, b)
    ok = dict(cg=cg[0] <= CG_MAX, off=off <= OFF_MAX, tip=tip >= TIP_MIN, mass=stand_m <= STAND_MAX, neck=neck_d <= NECK_MAX + 1e-6,
              seat=seat >= SEAT_MIN, clr=all(.15 <= c <= .25 for c in clr), rock=rock <= ROCK_MAX)
    det = dict(cg_x=round(float(cg[0]), 3), cg_z=round(float(cg[2]), 3), aircraft_g=round(M, 2), peg_offset=round(off, 3),
               tip_deg=round(tip, 2), tip_margin_mm=round(d, 2), tip_edge_deg=round(ang, 1), comb_h=round(h, 2), stand_g=round(stand_m, 2),
               neck_d=neck_d, seat=seat, rock_deg=rock, clear=clr)
    return all(ok.values()), ok, det


def main():
    run, project, sj = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    geo = json.loads((run / "geometry.json").read_text())
    s30 = geo["stand30"]; pivot = np.array(s30["pivot"])
    rep = json.loads((run / "stand30.json").read_text())
    M, C, rows = CG.cg(run, project, sj)
    # stand: deposited P4
    lay = json.loads(sj.read_text())["layout"]
    D = CG.deposits(project, lay, plates=(4,))
    d = D["Stand"]; L = lay["Stand"]
    A = (d["b"] - np.array(L["offset"])) @ np.array(L["rot"])
    sm = float(d["mass"].sum()); sc = (A * d["mass"][:, None]).sum(0) / sm
    grams_p4 = json.loads(sj.read_text())["costs"]["4"]["grams"]
    stl = trimesh.load(run / "stl" / next(p["stl"] for p in geo["parts"]["Stand"]))
    st_q = G.from_arrays(T.to_q(stl.vertices, pivot), stl.faces)
    neck = T.neck_diameter(st_q)
    clr = rep["clear_per_side"]
    ok, parts, det = g8(C, M, pivot, max(sm, grams_p4), sc, neck, rep["seat"], rep["rock_deg"], clr)
    det["stand_deposit_g"] = round(sm, 2); det["stand_header_g"] = grams_p4
    det["flush_into_infill"] = "0 in recipe -> CG with == without = %.3f" % C[0]
    print(f"CG with flush-into-infill {C[0]:.3f}; without flush-into-infill {C[0]:.3f} (flush_into_infill=0; gate reads 'with')")
    line("GATE", "G8 CG<=170.1, peg<=0.50, tip>=35, stand<=52, neck<=5.8, seat>=9.5, 0.15-0.25/side, rock<=2", ok,
         json.dumps(dict(det, parts=parts), default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    # controls
    C2 = (C * M + np.array([350.0, 0, C[2]]) * 2.0) / (M + 2.0)
    c_ok, p_, d_ = g8(C2, M + 2, pivot, sm, sc, neck, rep["seat"], rep["rock_deg"], clr)
    line("CONTROL", "G8 +2 g at the tail tip (x350)", c_ok, f"cg_x {d_['cg_x']}")
    q = T.to_q(C, pivot); sgn = 1.0 if q[0] >= 0 else -1.0
    piv2 = pivot - sgn * 1.0 * (T.RQ @ np.array([1.0, 0, 0]))          # peg moved 1.0 along q-x, residual-increasing
    c_ok, p_, d_ = g8(C, M, piv2, sm, sc, neck, rep["seat"], rep["rock_deg"], clr)
    line("CONTROL", "G8 peg moved 1.0 (residual-increasing)", c_ok, f"peg_offset {d_['peg_offset']}")
    if len(sys.argv) > 4:
        nm = json.loads(Path(sys.argv[4]).read_text())
        C0 = np.array(nm["cg"]); M0 = nm["mass"]
        t = (C0[2] - T.PZ) / T.AX[2]; piv0 = np.array([C0[0] - T.AX[0] * t, 0, T.PZ])
        c_ok, p_, d_ = g8(C0, M0, piv0, sm, sc, neck, rep["seat"], rep["rock_deg"], clr)
        line("CONTROL", "G8 socket-only move, no modifier (measured v1)", c_ok, f"cg_x {d_['cg_x']} (ruling's estimate 177.82)")
    Cx = np.array([177.82, 0, C[2]]); t = (Cx[2] - T.PZ) / T.AX[2]; pivx = np.array([Cx[0] - T.AX[0] * t, 0, T.PZ])
    c_ok, p_, d_ = g8(Cx, M, pivx, sm, sc, neck, rep["seat"], rep["rock_deg"], clr)
    line("CONTROL", "G8 socket-only move, no modifier (x177.82)", c_ok, f"cg_x {d_['cg_x']}")
    # base cut to a 33 deg tip (uniform plan scale k)
    lo, hi = 0.3, 1.0
    for _ in range(50):
        k = (lo + hi) / 2
        _, _, d_ = g8(C, M, pivot, sm, sc, neck, rep["seat"], rep["rock_deg"], clr, T.BASE_A * k, T.BASE_B * k)
        lo, hi = (k, hi) if d_["tip_deg"] < 33 else (lo, k)
    c_ok, p_, d_ = g8(C, M, pivot, sm, sc, neck, rep["seat"], rep["rock_deg"], clr, T.BASE_A * k, T.BASE_B * k)
    line("CONTROL", "G8 base cut to a 33 deg tip", c_ok, f"tip {d_['tip_deg']} (plan x{k:.3f})")
    nq = T.stand_q(neck=7.77 / 2)
    c_ok, p_, d_ = g8(C, M, pivot, sm, sc, T.neck_diameter(nq), rep["seat"], rep["rock_deg"], clr)
    line("CONTROL", "G8 O7.77 neck", c_ok, f"neck {d_['neck_d']}")
    (run / "g8.json").write_text(json.dumps(RES, indent=1, default=float))
    sys.exit(0 if ok and all(not r["ok"] for r in RES if r["kind"] == "CONTROL") else 1)


if __name__ == "__main__":
    main()
