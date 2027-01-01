#!/usr/bin/env python3
"""Diagnostic only (no gate): the A3.4 caught course 1.76, per uncaught sub-run (neither biting >= 0.030 on the prior course
nor within 0.25 of a stock top-course road): where it is, how long, and what bounds it on each side (a real foot = a
contiguous bite stretch >= 0.40, or a caught stretch). usage: diag_catch.py LAY RUN UNIT [UNIT ...] [--stream S]"""
import sys, json, argparse
from pathlib import Path
import numpy as np
import shapely as sh
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths_gear as PG  # noqa: E402
import gear_a2 as A2  # noqa: E402
import gates_cad  # noqa: E402,F401


def stretch_len(pts, i0, i1, closed):
    N = len(pts); ii = np.arange(i0, i1 + 1) % N
    return float(np.sum(np.hypot(*np.diff(pts[ii], axis=0).T))) if len(ii) > 1 else 0.0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("lay"); ap.add_argument("run"); ap.add_argument("units", nargs="+"); ap.add_argument("--stream")
    a = ap.parse_args()
    lay = Path(a.lay); stream = a.stream or str(lay / "G1/G1.gcode.3mf")
    R = PG.load_stream(stream)
    L = json.loads((lay / "layout.json").read_text()); U = {u["unit"]: u for u in L["units"]}
    for name in a.units:
        u = U[name]; T = np.asarray(u["vols"][0]["translate"])
        stv = [v for v in u["vols"] if v["colour"] == "stock"]
        bb = np.asarray(stv[0]["bbox"]); sbox = (bb[0] - T, bb[1] - T)
        mu = R["model"] & (R["obj"] == PG.obj_of(R, u["index"]))
        st = A2.stock_set(R, mu, T, sbox)
        z = np.round(R["ztop"], 4); cs = np.unique(z[mu]); ci = int(np.where(np.abs(cs - A2.CATCH_TOP) < 1e-4)[0][0])
        back = A2.P.capsule_union(R, mu & (z == cs[ci - 1]))
        from shapely import affinity
        back = affinity.translate(back, -T[0], -T[1])
        idx = np.where(mu & (z == cs[ci]))[0]
        sl = st["lines"]
        sxy = np.asarray(sh.get_coordinates(sl))
        print("== %s stock top %.2f; stock top-course roads u %.3f..%.3f v %.3f..%.3f; stock box %s" % (
            name, st["top"], sxy[:, 0].min(), sxy[:, 0].max(), sxy[:, 1].min(), sxy[:, 1].max(), np.round(np.r_[sbox[0], sbox[1]], 3)))
        for ch in A2._chains(R, idx):
            pts, w, closed = A2._chain_pts(R, ch, T, 0.005)
            w = np.clip(np.where(np.isfinite(w), w, .42), .05, 1.2)
            bite = A2._bite_ok(R, back, pts, w)
            cg = np.asarray(sh.distance(sl, sh.points(pts))) <= A2.CATCH_D + 1e-9
            unc = ~bite & ~cg
            if not unc.any(): continue
            feat = R["feats"][R["feat"][ch[0]]]
            tot = stretch_len(pts, 0, len(pts) - 1, False)
            # real feet: contiguous bite stretches >= FOOT
            feet = [(s0, s1) for s0, s1 in A2._runs_of(bite, closed) if stretch_len(pts, s0, s1, closed) >= A2.FOOT - 1e-9]
            print("  chain %d..%d %s closed %s length %.3f: bite %.3f caught-only %.3f uncaught %.3f; real feet (>=0.40) %d" % (
                ch[0], ch[-1], feat, closed, tot, 0.005 * bite.sum(), 0.005 * (cg & ~bite).sum(), 0.005 * unc.sum(), len(feet)))
            N = len(pts)
            for s0, s1 in A2._runs_of(unc, closed):
                ln = stretch_len(pts, s0, s1, closed)
                def side(k, d):
                    k = k % N if closed else k
                    if not closed and (k < 0 or k >= N): return "chain end"
                    return "bite" if bite[k % N] else ("caught" if cg[k % N] else "?")
                p0 = pts[s0 % N]; p1 = pts[s1 % N]
                print("    uncaught %.3f from (%.3f, %.3f) to (%.3f, %.3f); before: %s, after: %s" % (ln, p0[0], p0[1], p1[0], p1[1], side(s0 - 1, -1), side(s1 + 1, 1)))
        c = A2.rule1(R, mu, T, A2.CATCH_TOP, st=st, catch=True)
        print("  rule1 (as read): unbacked %d caught %d runs %s" % (c["n_unb"], c["n_caught"], c["runs"]))


if __name__ == "__main__":
    main()
