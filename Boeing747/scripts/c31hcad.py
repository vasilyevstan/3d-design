"""C31 FINAL-H H8.4 CAD checks for the print geometry added to truck31 (H4 wing stub gussets, H5 T1 hub keels, G4-1 cup fill).

Usage: PY c31hcad.py OUT        (env C31_K=1.25, C31_BASE_GEO=<run4base>/geometry.json)

H4 CLEARANCE (distance check only, ruled): the gusset >= 0.50 from the leg and its door leaf over SWEEP_LO .. CLIMB + 2, every play
  state of the R4 sweep (c31sweep: main disk 8 phi x c {0.095, 0.155} x dv {-0.16, 0, +0.16} about the family slot centre, plus the
  wing extra centres for theta <= +10), 0.25 deg steps, Lipschitz bound (sample - R_piece * 0.125 deg). The same check is run for the
  hub keels (both families). If < 0.50 the R4 sweep is re-run in full (c31sweep partA).
  Controls (must FAIL): continue the gusset inboard to |v| 0.60 against the C31b rectangular door; repeat 1 mm higher
  against the actual C31c tapered door. Also check the corridor-floor fault against the actual leg.
CAD deltas (INFO): truck volume and white/tyre split with/without gusset and keel per family; the wing leaf floor (leg31 is built
  on the shipped truck; FINAL-E expected 3.58).
"""
import json
import math
import sys
import time
from pathlib import Path

import c31geo as C  # noqa: E402
import c31sweep as S  # noqa: E402
import c31gstop as GS  # noqa: E402

REQ = 0.50
FAILS, BAD = [], []


def gap(P, other, search=2.0):
    g = P.min_gap(other, search)
    if g <= 1e-9:
        x = P ^ other
        return -x.volume() if not x.is_empty() else 0.0
    return g


def radius(m):
    import numpy as np
    V = np.asarray(m.to_mesh().vert_properties[:, :3], float)
    return float(np.sqrt(V[:, 0] ** 2 + V[:, 2] ** 2).max()) + 0.155 + 0.35


def clearance(fam, piece, leg, step=0.25):
    lo, hi = C.SWEEP_LO, C.CLIMB[fam] + C.VIRTUAL
    ths = S.grid(lo, hi, step)
    sts = S.disk(fam, S.CENTRE[fam])
    extra = [s for c in S.EXTRA_W for s in S.disk(fam, c)] if fam == "wing" else []
    R = radius(piece)
    lip = R * math.radians(step / 2)
    best = (9.9, None, None)
    n = 0
    for th in ths:
        for lab, st in sts + (extra if th <= S.EXTRA_TH + 1e-9 else []):
            g = gap(S.pose(piece, th, st), leg)
            n += 1
            if g < best[0]:
                best = (g, th, lab)
    return dict(min=round(best[0], 4), bound=round(best[0] - lip, 4), th=best[1], state=best[2], n=n, R=round(R, 3),
                lip=round(lip, 4), range=[lo, hi])


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for fam in ("wing", "body"):
        ss = C.final_stopset(fam)
        T, ti = C.truck31(fam, stopset=ss)
        leg, li = C.leg31(GS.G_UNIT[fam], truck=T, stopset=ss)
        aw = ti["axle_w"]
        uf = C.A - C.U_P
        # CAD deltas
        Tb, Tt, _ = C.truck31(fam, stopset=ss, keep_parts=True)
        N, Nt, _ = C.truck31(fam, stopset=ss, keep_parts=True, stub_gusset=False, hub_keel=False)
        Ng, _, _ = C.truck31(fam, stopset=ss, keep_parts=True, stub_gusset=False)
        P, _, _ = C.truck31(fam, stopset=ss, keep_parts=True, stub_gusset=False, hub_keel=False, cup_fill_w=None)
        d = dict(truck=round(Tb.volume(), 4), white=round(Tb.volume() - Tt.volume(), 4), tyre=round(Tt.volume(), 4),
                 d_gusset=round(Tb.volume() - Ng.volume(), 4), d_keel=round(Ng.volume() - N.volume(), 4),
                 d_cupfill=round(N.volume() - P.volume(), 4), d_total_vs_preG4=round(Tb.volume() - P.volume(), 4),
                 bodies=len(Tb.decompose()), leaf_floor=li.get("leaf_floor"))
        print(f"INFO CAD {fam}: {json.dumps(d)}", flush=True)
        res[fam] = dict(cad=d)
        t0 = time.time()
        pieces = {"keel": C.hub_keels(uf, aw, C.CUP_FILL_W_SHIP)}
        if fam == "wing" and C.GUSSET_SHIP:       # FINAL-H1 H1-1: gusset dropped -> its H4-CLEAR gate is retired
            pieces["gusset"] = C.stub_gussets(uf, aw, deg=C.GUSSET_DEG_SHIP)
        for k, pc in pieces.items():
            r = clearance(fam, pc, leg)
            ok = r["bound"] >= REQ
            res[fam][k] = r
            print(f"H4-CLEAR {fam} {k} {'PASS' if ok else 'FAIL'}: min {r['min']} (Lipschitz bound {r['bound']}, R {r['R']}) at "
                  f"theta {r['th']} [{r['state']}] over {r['range'][0]}..{r['range'][1]} deg, {r['n']} poses, vs leg + door leaf "
                  f">= {REQ} ({time.time() - t0:.0f} s)", flush=True)
            if not ok:
                FAILS.append(f"H4-CLEAR {fam} {k}")
        if fam == "wing":
            # control: gusset continued inboard to |v| 0.60 along the same (shipped-angle) hypotenuse (top edge under the stub bottom w aw - AR
            # extended inboard at the stub-bottom level; the extension sits in the corridor)
            import numpy as np
            from c30geo import prism_y
            wb = aw - C.AR
            v0 = 0.60
            kk = math.tan(math.radians(C.GUSSET_DEG_SHIP))      # the shipped gusset angle (FINAL-H H4 fallback 2: 50 deg)
            tri = [(v0, wb), (v0, wb + 0.05), (C.YIN + 0.05, wb + 0.05), (C.YIN + 0.05, wb - (C.YIN + 0.05 - v0) * kk)]
            out_ = []
            for sv in (1, -1):
                poly = C._poly(np.array([(sv * v, w) for v, w in tri]))
                pr = prism_y(poly, uf - 0.25, uf + 0.25)
                out_.append(pr.transform(((0., 1., 0., 0.), (1., 0., 0., 0.), (0., 0., 1., 0.))))
            ctl = C.union(out_)
            # The old negative hit the *door*, not the oleo. Keep that exact
            # fixture as well as checking the real door at the narrower sill.
            hv = C.LUG_W / 2
            old_leaf = C.box(0., C.LEAF_U, -hv, -hv + C.LEAF_T, li["leaf_floor"], li["z_sh"] - .4 * C.K)
            for key, label, piece, target in (
                    ("ctl_inboard", "C31b rectangular leaf", ctl, leg + old_leaf),
                    ("ctl_taper", "C31c tapered leaf, gusset +1.00 w", ctl.translate((0., 0., 1.)), leg)):
                r = clearance(fam, piece, target)
                fail = r["bound"] < REQ
                res[fam][key] = r
                print(f"CONTROL H4-CLEAR wing gusset continued to |v| {v0} ({label}): min {r['min']} (bound {r['bound']}) "
                      f"at theta {r['th']} [{r['state']}] -> {'FAIL -> NEGATIVE CONTROL OK' if fail else 'PASS -> CONTROL BROKEN'}",
                      flush=True)
                if not fail:
                    BAD.append("H4-CLEAR " + key)
            # control B (clear margin): the same 45 deg profile run across the corridor (|v| 0 .. YIN) and aft to the pivot (u 0 ..
            # u_f + 0.25) = a corridor floor under the stubs, the mistake the open corridor exists to prevent (meets the leg eye)
            tri = [(0.0, wb), (0.0, wb + 0.05), (C.YIN + 0.05, wb + 0.05), (C.YIN + 0.05, wb - (C.YIN + 0.05) * kk)]
            out_ = []
            for sv in (1, -1):
                poly = C._poly(np.array([(sv * v, w) for v, w in tri]))
                out_.append(prism_y(poly, 0.0, uf + 0.25).transform(((0., 1., 0., 0.), (1., 0., 0., 0.), (0., 0., 1., 0.))))
            ctl = C.union(out_)
            r = clearance(fam, ctl, leg)
            fail = r["bound"] < REQ
            res[fam]["ctl_floor"] = r
            print(f"CONTROL H4-CLEAR wing gusset profile as a corridor floor (|v| 0..{C.YIN}, u 0..{uf + 0.25:.3f}): min {r['min']} "
                  f"(bound {r['bound']}; < 0 = interference volume) at theta {r['th']} [{r['state']}] -> "
                  f"{'FAIL -> NEGATIVE CONTROL OK' if fail else 'PASS -> CONTROL BROKEN'}", flush=True)
            if not fail:
                BAD.append("H4-CLEAR ctl floor")
    (out / "c31hcad.json").write_text(json.dumps(res, indent=1, default=str))
    print(f"SUMMARY c31hcad: fails {FAILS or 'none'}; broken controls {BAD or 'none'}")
    sys.exit(1 if FAILS or BAD else 0)


if __name__ == "__main__":
    main()
