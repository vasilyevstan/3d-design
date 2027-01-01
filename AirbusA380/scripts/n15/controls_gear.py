"""N15 Amendment 3 deposited-gear negative controls (A2.1-A2.5, A3.1-A3.6, F1 carry-overs), one reader at a time.
Every control must FAIL the gate it targets; ctl() prints NEGATIVE CONTROL OK.

usage: controls_gear.py LAYOUT RUN [--only c1,c2] [--skip-reslice] [--skip-plants]
  re-slice controls: RUN/ctl/<c> built from the candidate's own build args + the control flag/override, G1 sliced to
  LAYOUT/ctl/<c>, only the tested units read.
  plants: edits of the candidate's own G1 / PJ-A15 deposit or road stream (one reader).
log: LAYOUT/controls-gear.log"""
import sys, json, argparse, subprocess, math
from pathlib import Path
import numpy as np
import manifold3d as md
from shapely.geometry import box, Polygon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/Boeing747/scripts")
import paths_gear as PG
import gates_cad as G
import gear_a2 as A2
from common_a380 import *  # noqa

PY = PG.PY
ZP = G.ZP

# (control, build override, [(unit, gate, extra predicate on the gate text or None)])
RESLICE = [
    # A2.1 (the -1.50 land stands in for theta_ot + 0.50 at -4.0)
    ("over-1.50", {"over": -1.50}, [("WR", "G-STOP-AIR"), ("BR", "G-STOP-AIR"), ("WR", "G-COMP"), ("BR", "G-COMP")]),
    # F1 carry-overs and A2.2 strap breadth
    ("eye_fill", None, [("WR", "G-EYE")]), ("eye_slit", None, [("BR", "G-RETAIN")]),
    ("strap_b100", None, [("WR", "G-STRAP")]), ("strap5", None, [("BR", "G-STRAP")]),
    ("pin_clip", None, [("WR", "G-PIN")]), ("pin_sever", None, [("BR", "G-COMP")]),
    ("through_axle", None, [("WR", "G-SWING"), ("BR", "G-SWING")]), ("stock_obstacle", None, [("WR", "G-STOCK")]),
    ("tyre_lift", None, [("BR", "G-FIRST-CAD")]),
    # A2.3 rim
    ("dishless", None, [("WR", "G-RIM")]), ("flush325", None, [("BR", "G-RIM")]), ("dishless_n", None, [("N", "G-RIM")]),
    ("hub099", {"hub_dm": -0.06}, [("WR", "G-RIM"), ("BR", "G-RIM")]),      # CAD main hub 1.05 - 0.06 = 0.99
    # A3.1
    ("box122", None, [("WR", "G-EYE")]), ("nofoot", None, [("WR", "G-STRAP"), ("BR", "G-STRAP")]),
    # A3.2
    ("nocrown", None, [("WR", "G-EYE")]), ("crown064", None, [("WR", "G-EYE")]),
    # A3.3
    ("noflat", None, [("WR", "G-PIN"), ("BR", "G-PIN")]),
    # A3.6 real 0.15 pin bump: G-EYE radial < 0.20
    ("pin_bump", None, [("BR", "G-EYE"), ("WR", "G-EYE")]),
    # A3.4
    ("stock_short", None, [("WR", "G-CATCH"), ("BR", "G-CATCH")]), ("stock130", None, [("WR", "G-CATCH"), ("BR", "G-CATCH")]),
    # A8.2 C-POCKET-OFF (read by catch_a5.py with the A8.1 pocket datum; build + slice only here, --prep)
    ("stock_short060", None, [("WR", "G-CATCH"), ("BR", "G-CATCH")]),
    # A3.5 nose yoke r 1.05 (island at 2.24)
    ("yoke105", None, [("N", "G-SAG")]),
]


def build_ctl(run, c, over):
    rc = run / "ctl" / c
    if (rc / "build.json").exists(): return rc
    args = json.loads((run / "build.json").read_text())["args"]
    if over: args = dict(args, **over)
    cmd = [PY, str(HERE / "upright_a380.py"), str(rc)]
    if not over: cmd += ["--ctl", c]
    for k_, v_ in args.items():
        if k_ in ("out", "ctl") or v_ is None or v_ is False: continue
        cmd += ["--" + k_.replace("_", "-")] + ([] if v_ is True else [str(v_)])
    subprocess.run(cmd, check=True, capture_output=True)
    return rc


def reslice(lay, run, only):
    for c, over, tests in RESLICE:
        if only and c not in only: continue
        rc = build_ctl(run, c, over)
        s = lay / "ctl" / c / "G1/G1.gcode.3mf"
        if not s.exists(): s = PG.slice_control(rc, lay / "ctl" / c)
        units = sorted(set(u for u, _ in tests), key=PG.UNITS.index)
        Rc, depc, bc = PG.unit_set(s, lay / "ctl" / c, rc, units=units)
        rr = {}
        PG.run_unit_gates("ctl-" + c, Rc, depc, bc, rc, rr, units=units)
        for unit, key in tests:
            v = rr[unit].get(key, dict(ok=False, t="gate not evaluated (counts as fail)"))
            passed = v["ok"]
            if c == "yoke105":
                # the candidate N carries the z 0.32 tyre-bottom dabs (DISPUTE-6); the control must add the yoke island (z > 1.0)
                isl = [i for i in v.get("islands", []) if i["z"] > 1.0]
                ctl("C-%s %s" % (c, unit), passed or not isl, "%s deposited -> yoke islands (z > 1.0) %d %s | %s" % (key, len(isl), isl[:2], v["t"][:400]))
                continue
            ctl("C-%s %s" % (c, unit), passed, "%s deposited -> %s" % (key, v["t"][:700]))
        del Rc, depc


def prep(lay, run, only):
    """build + slice every re-slice control (no reader): may run beside one reader"""
    import time
    for c, over, tests in RESLICE:
        if only and c not in only: continue
        if (lay / "ctl" / c / "G1/G1.gcode.3mf").exists(): continue
        t0 = time.time()
        try:
            rc = build_ctl(run, c, over); PG.slice_control(rc, lay / "ctl" / c)
            print("PREP %s built+sliced %.0f s" % (c, time.time() - t0), flush=True)
        except subprocess.CalledProcessError as e:
            print("PREP %s FAILED: %s %s" % (c, e.cmd[:3], (e.stderr or b"")[-600:]), flush=True)


def plants(lay, run, only):
    build = json.loads((run / "build.json").read_text())
    want = lambda n: (not only) or (n in only)
    # ---------------------------------------------------------------- G1 WR / BR deposit plants
    RA, depA, _ = PG.unit_set(lay / "G1/G1.gcode.3mf", lay, run, units=["WR", "BR"])
    T = depA["WR"]["T"]; k = depA["WR"]["k"]
    muW = RA["model"] & (RA["obj"] == PG.obj_of(RA, k))
    z = np.round(RA["ztop"], 4)
    metaW = build["units"]["WR"]; metaB = build["units"]["BR"]

    def one(tag, R, dep, units, hooks):
        rr = {}
        PG.run_unit_gates(tag, R, dep, build, run, rr, units=units, hooks=hooks)
        return rr

    if want("strap_loop"):
        # A2.2: delete one strap loop on one course (b_net ~ 0.85): the outermost loop of the course z 2.12 in the block
        def ed(zc, S):
            if abs(zc - 2.12) > 1e-4: return S
            return S.buffer(-0.41, join_style=2).buffer(0.0)
        rr = one("ctl-strap_loop", RA, depA, ["WR"], {"strap_edit": {"WR": ed}})
        ctl("C-STRAP-LOOP WR", rr["WR"]["G-STRAP"]["ok"], rr["WR"]["G-STRAP"]["t"][:400])
    if want("strap_slot"):
        # A2.2: an enclosed slot 0.12 wide along u in the strap (void rule), course z 2.24
        def ed(zc, S):
            if abs(zc - 2.24) > 1e-4: return S
            return S.difference(box(-0.50, -0.06, 0.50, 0.06))
        rr = one("ctl-strap_slot", RA, depA, ["WR"], {"strap_edit": {"WR": ed}})
        ctl("C-STRAP-SLOT0.12 WR", rr["WR"]["G-STRAP"]["ok"], rr["WR"]["G-STRAP"]["t"][:400])
    if want("eye_loop"):
        # A2.2: delete the outer eye loop on one course (net wall < 0.45): the outer-wall roads of the eye side walls
        # (1.0 <= |u| <= 2.2, |v| <= 0.70) on the course through the pin centre (top 3.56)
        sel = muW & (z == 3.56) & P_feat(RA, ("Outer wall",)) & eye_zone_mask(RA, T)
        R2 = dict(RA); R2["model"] = RA["model"].copy(); R2["model"][sel] = False
        dep2 = redeposit(R2, depA, ["WR"])
        rr = one("ctl-eye_loop", R2, dep2, ["WR"], {})
        ctl("C-EYE-OUTERLOOP WR", rr["WR"]["G-EYE"]["ok"], "%d outer-wall roads deleted at z 3.56: %s" % (int(sel.sum()), rr["WR"]["G-EYE"]["t"][:500]))
    if want("pin_drop"):
        # A2.4: delete the crossing roads of the true first pin course; the reader must fail, not skip ahead
        z1 = A2.pin_first_course([float(c) for c in np.unique(z[muW])], 0.12)
        sel = np.where(muW & (z == z1) & slot_mask(RA, T))[0]
        rr = one("ctl-pin_drop", RA, depA, ["WR"], {"pin_drop": {"WR": set(int(i) for i in sel)}})
        ctl("C-PIN-DROP WR", rr["WR"]["G-PIN"]["ok"], "%d crossing roads of z %.2f deleted: %s" % (len(sel), z1, rr["WR"]["G-PIN"]["t"][:300]))
    if want("land_plant"):
        # A2.4: a planted contact 0.30 outside the 0.25-dilated land (truck cube overlapping the eye)
        f = lambda leg, meta: md.Manifold.cube((0.43, 0.75, 0.20)).translate((-1.63, 0.30, 4.50))
        rr = one("ctl-land_plant", RA, depA, ["WR"], {"plant": f})
        ctl("C-LAND-PLANT0.30 WR", rr["WR"]["G-SWING"]["ok"], rr["WR"]["G-SWING"]["t"][:300])
    if want("pin_plant"):
        # A3.6: a contact 0.30 outside the pin r + 0.12 exclusion, planted before every exclusion, overlapping the eye
        f = lambda leg, meta: md.Manifold.cube((0.20, 0.20, 0.14)).translate((-0.10, -0.10, ZP - 0.86 - 0.30 - 0.14))
        for nm in ("WR", "BR"):
            rr = one("ctl-pin_plant", RA, depA, [nm], {"plant_pre": f})
            ctl("C-PIN-ZONE-PLANT0.30 %s" % nm, rr[nm]["G-SWING"]["ok"], rr[nm]["G-SWING"]["t"][:300])
    if want("crown_slot"):
        # A3.2: a planted enclosed 0.12 slot in the narrowed W band (u -1.10..-0.98, z 4.46..4.58, v +-0.40)
        cut = md.Manifold.cube((0.12, 0.80, 0.12)).translate((-1.10, -0.40, 4.46))
        dep2 = {n: dict(d, sol={c_: (s_ - cut) for c_, s_ in d["sol"].items()}) for n, d in depA.items()}
        xyp = lambda zc, S: S.difference(box(-1.10, -0.40, -0.98, 0.40)) if 4.46 < zc < 4.58 + 0.12 - 1e-6 else S
        rr = one("ctl-crown_slot", RA, dep2, ["WR"], {"xy_plant": {"WR": xyp}})
        ctl("C-CROWN-SLOT0.12 WR", rr["WR"]["G-EYE"]["ok"], rr["WR"]["G-EYE"]["t"][-700:])
    if want("sag_island"):
        # A3.5 G-SAG (F9 control 1): a 2.0 road inserted on WR course z 5.60, 3.0 from any prior road -> island
        R2 = insert_road(RA, muW, T, 5.60, (-6.0, 6.5), (-4.0, 6.5))
        mu2 = R2["model"] & (R2["obj"] == PG.obj_of(R2, k))
        st = A2.stock_set(R2, mu2, T, depA["WR"]["sbox"])
        ok_s, ds = A2.sag(R2, mu2, T, st=st)
        ctl("C-SAG-ISLAND WR", ok_s, "islands %d %s" % (len(ds["islands"]), ds["islands"][:1]))
    if want("sag_tail"):
        # A3.5 G-SAG (F9 control 2): a 3.0 road leaving the WR deposit edge at z 5.60 into air: a free tail reaching > 1.20
        zc = 5.60
        S = A2.merged_course(RA, muW, z, zc, T)
        # start 0.30 inside the course's +u extreme (on its own outline, so the start is backed by the course below), run 3.0 along +u
        G_ = S if S.geom_type == "Polygon" else max(S.geoms, key=lambda g_: g_.bounds[2])
        ex = np.asarray(G_.exterior.coords); j_ = int(np.argmax(ex[:, 0]))
        x0_, y0 = float(ex[j_, 0]), float(ex[j_, 1])
        R2 = insert_road(RA, muW, T, zc, (x0_ - 0.30, y0), (x0_ + 2.70, y0))
        mu2 = R2["model"] & (R2["obj"] == PG.obj_of(R2, k))
        st = A2.stock_set(R2, mu2, T, depA["WR"]["sbox"])
        ok_s, ds = A2.sag(R2, mu2, T, st=st)
        ctl("C-SAG-TAIL WR", ok_s or not ds["bad"], "tail road (%.3f, %.3f) -> (%.3f, %.3f) at z %.2f: islands %d; failing runs %d %s; worst tail reach %.3f len %.3f" % (x0_ - 0.30, y0, x0_ + 2.70, y0, zc, len(ds["islands"]), len(ds["bad"]), ds["bad"][:1], ds["worst_tail"], ds["worst_tail_len"]))
        if ds["islands"] or not ds["bad"]: info("C-SAG-TAIL WR construction check: the tail must fail rule (3), not as an island (islands %d, bad %d)" % (len(ds["islands"]), len(ds["bad"])))
    if want("rule1_foot"):
        # A3.5 Rule 1 (F1 "clip one pin foot"): the first pin course's roads clipped at v = +1.06 (cheek face 1.04; with the
        # 0.18 bite reach (w/2 - 0.030) the backed foot on the +v cheek is ~0.20 < 0.40; beyond deleted). 1.24 left ~0.38-0.40.
        z1 = A2.pin_first_course([float(c) for c in np.unique(z[muW])], 0.12)
        R2 = dict(RA); R2["model"] = RA["model"].copy(); R2["y0"] = RA["y0"].copy(); R2["y1"] = RA["y1"].copy(); R2["x0"] = RA["x0"].copy(); R2["x1"] = RA["x1"].copy()
        yl = T[1] + 1.06
        ii = np.where(muW & (z == z1))[0]
        nclip = ndel = 0
        for i in ii:
            ya, yb = R2["y0"][i], R2["y1"][i]
            xa, xb = R2["x0"][i] - T[0], R2["x1"][i] - T[0]
            if max(abs(xa), abs(xb)) > 0.80 + 0.5: continue
            if ya > yl and yb > yl: R2["model"][i] = False; ndel += 1; continue
            if ya > yl or yb > yl:
                t_ = (yl - ya) / (yb - ya)
                xc = R2["x0"][i] + t_ * (R2["x1"][i] - R2["x0"][i])
                if ya > yl: R2["x0"][i], R2["y0"][i] = xc, yl
                else: R2["x1"][i], R2["y1"][i] = xc, yl
                nclip += 1
        mu2 = R2["model"] & (R2["obj"] == PG.obj_of(R2, k))
        r1 = A2.rule1(R2, mu2, T, z1)
        ctl("C-RULE1-FOOT0.20 WR", not r1["bad"], "z %.2f: %d roads clipped at v +1.06, %d beyond deleted: failing runs %d %s; feet of the runs %s" % (z1, nclip, ndel, len(r1["bad"]), A2._fmt_bad(r1["bad"], 2), [r_["foot"] for r_ in r1["runs"]][:6]))
    if want("seam"):
        seam_controls()
    del RA, depA
    # ---------------------------------------------------------------- PJ-A15 plants (mono split, G-IDENT)
    if want("mono_fused") or want("ident"):
        RA, depA, _ = PG.unit_set(lay / "G1/G1.gcode.3mf", lay, run, units=["WR"])
        RB, depB, _ = PG.unit_set(lay / "PJ-A15/PJ-A15.gcode.3mf", lay, run, mono=True, units=["WR"])
        cad = PG.cad_parts(run, "WR")
        if want("mono_fused"):
            # a fused leg+truck PJ deposit (the pin bridged to the bore across the radial gap) must read fused: G-COMP fails
            k = depB["WR"]["k"]; T = depB["WR"]["T"]
            sol = PG.deposit(RB, k, T, depB["WR"]["sbox"], mono=True)
            sol["white"] = sol["white"] + md.Manifold.cube((0.70, 0.40, 0.40)).translate((0.60, -0.20, ZP - 0.20))
            sol = PG.mono_split(sol, cad, build["units"]["WR"].get("us"))
            rr = one("ctl-mono_fused", RB, {"WR": dict(depB["WR"], sol=sol)}, ["WR"], {})
            ctl("C-MONO-FUSED WR", rr["WR"]["G-COMP"]["ok"], rr["WR"]["G-COMP"]["t"][:300])
        if want("ident"):
            ident_controls(RA, RB, depA, depB, cad, build)
        del RA, RB, depA, depB
    # ---------------------------------------------------------------- A4.1 / A4.2 N plants (road streams only, no deposit)
    a4n = [c for c in ("dab056", "dab_zigzag", "dab_out", "n_clip", "n_unback") if want(c)]
    if a4n:
        n_controls(lay, build, a4n)


def ident_controls(RA, RB, depA, depB, cad, build):
    """A4.3 G-IDENT controls on WR (the A2.5 three with the new reader, and the four new plants). The candidate fails C4's road
    rule (DISPUTE-7), so every control is judged on the sub-rule it targets, which the candidate passes."""
    meta = build["units"]["WR"]; hub = A2.hub_info(build, "WR")
    kA, kB, TA, TB = depA["WR"]["k"], depB["WR"]["k"], depA["WR"]["T"], depB["WR"]["T"]
    run_ = lambda RA_, RB_, **kw: A2.ident_net(RA_, RB_, kA, kB, TA, TB, cad, meta, "M", hub=hub, **kw)
    ok0, d0, t0 = run_(RA, RB)
    Hok = lambda d: d["H_jz"] <= 0.050 and d["H_out"] <= 0.050
    info("G-IDENT WR candidate (A4.3 reader): H jz %.3f out %.3f; mask %.4f; void-match failing %d; deep failing %d; p99 %.5f ratio %.4f; long roads over %d %s" % (
        d0["H_jz"], d0["H_out"], d0["mask_jz"], len(d0["vm_bad"]), len(d0["deep_bad"]), d0["p99"], d0["ratio"], d0["n_long_bad"],
        [(round(r[0], 5), round(r[1], 3), r[2], r[3]) for r in d0["long_bad"]]))
    zA = np.round(RB["ztop"], 4); ob = PG.obj_of(RB, kB); mB = RB["model"] & (RB["obj"] == ob)
    # A2.5 (1) shift one PJ unit 0.06 -> H
    RS = dict(RB); m = RB["obj"] == ob
    for key in ("x0", "x1"): RS[key] = RB[key].copy(); RS[key][m] += 0.06
    ok1, d1, t1 = run_(RA, RS)
    ctl("C-IDENT-SHIFT0.06 WR", Hok(d1), "H jz %.3f / out %.3f (candidate %.3f / %.3f): %s" % (d1["H_jz"], d1["H_out"], d0["H_jz"], d0["H_out"], t1[:300]))
    # A2.5 (2) +3 % flow on one PJ unit's joint walls -> p99 / ratio
    ok2, d2, t2 = run_(RA, RB, flow_scale=1.03)
    ctl("C-IDENT-FLOW+3% WR", d2["p99"] <= A2.FLOW_P99 and abs(d2["ratio"] - 1.0) <= A2.FLOW_RATIO,
        "p99 %.5f (<=0.0004; candidate %.5f), ratio %.4f (1+-0.010; candidate %.4f), long roads over %d" % (d2["p99"], d0["p99"], d2["ratio"], d0["ratio"], d2["n_long_bad"]))
    # A2.5 (3) any mask inside |v| <= 1.60
    ok3, d3, t3 = run_(RA, RB, extra_iface=lambda zm: ({"ctlmask": box(1.20, -0.30, 1.60, 0.30)} if 2.5 <= zm <= 6.0 else {}))
    ctl("C-IDENT-JZMASK WR", d3["mask_jz"] == 0.0, "mask inside the joint zone %.4f (candidate %.4f)" % (d3["mask_jz"], d0["mask_jz"]))
    # new (1) a 0.20 enclosed void in PJ only, 0.10 from the bore (course 3.56, v 0) -> void match
    zv = 3.56
    B0 = A2.affinity.translate(A2.P.capsule_union(RB, mB & (zA == zv)), -TB[0], -TB[1])
    seg = B0.intersection(A2.LineString([(0.95, 0.0), (3.5, 0.0)]))
    edge = min(g.bounds[0] for g in getattr(seg, "geoms", [seg]) if not g.is_empty)
    circ = A2.Point(edge + 0.20, 0.0).buffer(0.10, quad_segs=16)
    info("C-IDENT-VOID construction: PJ course %.2f deposited bore edge at u %.3f (v 0); void r 0.10 centre (%.3f, 0); inside the deposit with 0.02 margin %s" % (
        zv, edge, edge + 0.20, B0.contains(circ.buffer(0.02))))
    ok4, d4, t4 = run_(RA, RB, plantB=lambda zc, X: X.difference(circ) if abs(zc - zv) < 1e-4 else X)
    ctl("C-IDENT-VOID0.20 WR", not d4["vm_bad"], "void-match failing %d %s (candidate %d)" % (len(d4["vm_bad"]), d4["vm_bad"][:3], len(d0["vm_bad"])))
    # new (2) a deep void (r 0.10) with a 0.30 wall, > 0.30 from designed air and the strap block -> wall rule
    found = None
    for zc in (5.60, 5.00, 6.20, 4.40, 6.80, 3.80, 2.60):
        X = A2.affinity.translate(A2.P.capsule_union(RB, mB & (zA == zc)), -TB[0], -TB[1])
        if X.is_empty: continue
        zm = zc - 0.06
        secs = {c: G.section(mm, zm) for c, mm in cad.items()}
        DA = A2.designed_air(secs); NB = DA
        zbb = ZP - meta["bore"] / 2
        if A2.BEAM_Z0 - 0.06 < zm < zbb: NB = NB.union(A2.STRAP_BLK) if not NB.is_empty else A2.STRAP_BLK
        Xf = A2._fill(X)
        if not DA.is_empty: Xf = Xf.difference(DA)
        J = A2.in_jz(A2.joint_zone(meta, "M"), zc, None).intersection(Xf)
        if J.is_empty: continue
        bx = J.bounds; gx, gy = np.meshgrid(np.arange(bx[0], bx[2], 0.02), np.arange(bx[1], bx[3], 0.02))
        pp = A2.sh.points(np.c_[gx.ravel(), gy.ravel()])
        ins = np.asarray(A2.sh.contains(J, pp))
        if not ins.any(): continue
        pp = pp[ins]
        dwall = np.asarray(A2.sh.distance(Xf.boundary, pp))
        dnb = np.asarray(A2.sh.distance(NB, pp)) if not NB.is_empty else np.full(len(pp), 9.0)
        hs = A2._holes(X)
        dh = np.asarray(A2.sh.distance(A2.sh.union_all(hs), pp)) if hs else np.full(len(pp), 9.0)
        ok_ = (np.abs(dwall - 0.40) <= 0.005) & (dnb >= 0.45) & (dh >= 0.45)
        if ok_.any():
            q = pp[np.where(ok_)[0][0]]; found = (zc, A2.sh.get_x(q), A2.sh.get_y(q), float(dwall[ok_][0]), float(dnb[ok_][0])); break
    if found is None:
        info("C-IDENT-DEEP construction: no point found with wall 0.40 and >= 0.45 from designed air/strap block -> CONTROL NOT RUN")
    else:
        zc, cx, cy, dw, dn = found
        cd = A2.Point(cx, cy).buffer(0.10, quad_segs=16)
        info("C-IDENT-DEEP construction: PJ course %.2f void r 0.10 at (%.3f, %.3f): centre to the outline %.3f (wall %.3f), to designed air/strap block %.3f" % (zc, cx, cy, dw, dw - 0.10, dn))
        ok5, d5, t5 = run_(RA, RB, plantB=lambda z_, X: X.difference(cd) if abs(z_ - zc) < 1e-4 else X)
        ctl("C-IDENT-DEEP-WALL0.30 WR", not d5["deep_bad"], "deep voids failing the 0.40 wall %d %s (candidate %d)" % (
            len(d5["deep_bad"]), [(x["side"], x["z"], x["insc"], x["wall"], x["c"]) for x in d5["deep_bad"][:3]], len(d0["deep_bad"])))
    # new (3) +10 % flow on the PJ eye ring roads only (|v| <= 0.95, 1.02 <= r <= 1.90 from the pin axis) -> road rule
    xm = 0.5 * (RB["x0"] + RB["x1"]) - TB[0]; ym = 0.5 * (RB["y0"] + RB["y1"]) - TB[1]
    rr_ = np.hypot(xm, RB["ztop"] - 0.5 * RB["h"] - ZP)
    ring = mB & P_feat(RB, A2.WALLS) & (np.abs(ym) <= 0.95) & (rr_ >= 1.02) & (rr_ <= 1.90)
    RE = dict(RB); RE["E"] = RB["E"].copy(); RE["E"][ring] *= 1.10
    ok6, d6, t6 = run_(RA, RE)
    inring = lambda r: abs(r[3][1]) <= 0.95 and 1.02 <= math.hypot(r[3][0], r[2] - 0.06 - ZP) <= 1.90
    lr6 = [r for r in d6["long_bad_all"] if inring(r)]; lr0 = [r for r in d0["long_bad_all"] if inring(r)]
    ctl("C-IDENT-EYERING+10% WR", not lr6, "%d PJ eye-ring wall roads x1.10: G1 roads >=0.30 over 0.0004 in the eye ring %d (candidate %d), e.g. %s; all long roads over %d (candidate %d)" % (
        int(ring.sum()), len(lr6), len(lr0), [(round(r[0], 5), round(r[1], 3), r[2], r[3]) for r in lr6[:3]], d6["n_long_bad"], d0["n_long_bad"]))
    # new (4) a 0.12 outer-surface bump on a PJ wheel face outside the masks (course 3.56, u -4.15, the +v tyre face) -> outside H
    zb_ = 3.56
    Bb = A2.affinity.translate(A2.P.capsule_union(RB, mB & (zA == zb_)), -TB[0], -TB[1])
    ub = -6.35 + 2.2
    sg = Bb.intersection(A2.LineString([(ub, 3.0), (ub, 6.5)]))
    face = max(g.bounds[3] for g in getattr(sg, "geoms", [sg]) if not g.is_empty)
    bump = box(ub - 0.30, face - 0.02, ub + 0.30, face + 0.12)
    secs = {c: G.section(mm, zb_ - 0.06) for c, mm in cad.items()}
    I = A2.colour_interfaces(cad, zb_ - 0.06, None, secs=secs)
    info("C-IDENT-BUMP construction: PJ course %.2f +v wheel face at u %.2f is v %.3f; bump 0.60 x 0.12 proud; distance to the colour interface %.3f (mask 0.25); in the joint zone %s" % (
        zb_, ub, face, float(bump.distance(I)) if not I.is_empty else 9.9, ub > -3.70))
    ok7, d7, t7 = run_(RA, RB, plantB=lambda zc, X: X.union(bump) if abs(zc - zb_) < 1e-4 else X)
    ctl("C-IDENT-BUMP0.12 WR", d7["H_out"] <= 0.050, "H outside %.3f (candidate %.3f) worst %s" % (d7["H_out"], d0["H_out"], t7.split("H outside")[1][:160]))


def _copyR(R, keys):
    R2 = dict(R)
    for k_ in keys: R2[k_] = R[k_].copy()
    return R2


def _append_roads(R, i0, segs, T, zc):
    """append consecutive extruding roads (unit frame segs) copying road i0's width/height/tool/object/feature, at ztop zc"""
    n = len(R["x0"]); m = len(segs)
    R2 = {}
    for key, v in R.items():
        R2[key] = np.concatenate([v, np.repeat(v[i0:i0 + 1], m, axis=0)]) if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v
    for j, (a, b) in enumerate(segs):
        R2["x0"][n + j], R2["y0"][n + j] = a[0] + T[0], a[1] + T[1]
        R2["x1"][n + j], R2["y1"][n + j] = b[0] + T[0], b[1] + T[1]
        R2["ztop"][n + j] = zc
        if "E" in R2: R2["E"][n + j] = R["E"][i0] / max(1e-9, math.hypot(R["x1"][i0] - R["x0"][i0], R["y1"][i0] - R["y0"][i0])) * math.hypot(b[0] - a[0], b[1] - a[1])
    return R2


def _road_lines(R, sel, T):
    ii = np.where(sel)[0]
    return ii, A2.sh.linestrings(np.stack([np.c_[R["x0"][ii] - T[0], R["y0"][ii] - T[1]], np.c_[R["x1"][ii] - T[0], R["y1"][ii] - T[1]]], 1))


def n_controls(lay, build, which):
    """A4.1 dab controls and the A4.2 scope controls on the N unit's own G1 / PJ-A15 road streams"""
    L = {u["unit"]: u for u in json.loads((lay / "layout.json").read_text())["units"]}
    uN = L["N"]; TN = np.asarray(uN["vols"][0]["translate"]); kN = uN["index"]; metaN = build["units"]["N"]
    sagt = lambda a3: a3["sag"]["t"][:900]
    # Amendment 5: every N control runs on G1 (C-DAB-*, A4.2 G1 Rule-1 clip); PJ-A15 is withdrawn, C-N-BEAD-UNBACK retired
    if "n_unback" in which: info("C-N-BEAD-UNBACK: RETIRED by Amendment 5 (PJ-N G-SAG control; PJ-A15 withdrawn)")
    for pl in ("G1",):
        need = [c for c in which if c != "n_unback"]
        if not need: continue
        R = PG.load_stream(lay / pl / ("%s.gcode.3mf" % pl))
        ob = PG.obj_of(R, kN); mu = R["model"] & (R["obj"] == ob); z = np.round(R["ztop"], 4)
        cs = np.unique(z[mu]); c1 = float(cs[0])
        L_ = np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"])
        xm = 0.5 * (R["x0"] + R["x1"]) - TN[0]; ym = 0.5 * (R["y0"] + R["y1"]) - TN[1]
        win = (R["feat"] >= 0) & (L_ > 1e-5) & (np.abs(xm) < 12) & (np.abs(ym) < 12)
        ok0, ds0 = A2.sag(R, mu, TN)
        fa = A2.first_axle_courses(R, mu, TN, metaN, nose=True); zy = fa["yoke"]
        info("N %s candidate: G-SAG %s, dabs %d %s; yoke course %.2f" % (pl, ok0, len(ds0["dabs"]), [(d["z"], d["length"], d["hole_area"], d["bounds"]) for d in ds0["dabs"]], zy))
        dab = max(ds0["dabs"], key=lambda d: d["bounds"][1]) if ds0["dabs"] else None
        if "dab056" in need and dab is not None:
            rd = np.asarray(dab["roads"], int)
            dl = A2._lines(R, rd, TN)
            ii, lines = _road_lines(R, win & ((z == 0.32) | (z == 0.44)), TN)
            dd = np.asarray(A2.sh.distance(lines, dl))
            dele = np.setdiff1d(ii[dd <= 0.30], rd)
            R2 = _copyR(R, ("ztop", "model", "feat")); R2["ztop"][rd] = 0.56
            R2["model"][dele] = False; R2["feat"][dele] = -1
            mu2 = R2["model"] & (R2["obj"] == ob)
            a3 = A2.a3_unit(R2, mu2, TN, metaN, "N")
            isl = [i for i in a3["sag"]["det"]["islands"] if abs(i["z"] - 0.56) < 1e-4 and set(i.get("roads", [])) & set(rd.tolist())]
            okz, dz = A2.sag(R2, mu2, TN, dab_z=(0.56,))
            info("C-DAB-Z0.56 construction: dab roads %s moved z 0.32 -> 0.56; %d roads of z 0.32/0.44 (any object) within 0.30 of it deleted; the moved dab read as an island %s; INFO with dab_z=(0.56,) it reads as a dab %s (z rule isolates it)" % (
                rd.tolist(), len(dele), bool(isl), any(set(d["roads"]) & set(rd.tolist()) for d in dz["dabs"])))
            ctl("C-DAB-Z0.56 N(%s)" % pl, a3["sag"]["ok"] or not isl, sagt(a3))
        if "dab_zigzag" in need and dab is not None:
            holes = A2._course1_holes(R, mu, TN, z, c1, 0.005)
            cen = A2.Point(0.5 * (dab["bounds"][0] + dab["bounds"][2]), 0.5 * (dab["bounds"][1] + dab["bounds"][3]))
            hh = [h for h in holes if h["poly"].buffer(0.02).contains(cen)]
            ii, lines = _road_lines(R, win & (z < 0.32 - 1e-6), TN)
            pb = A2.sh.union_all(lines).buffer(A2.SAG_D, quad_segs=6)
            reg = hh[0]["poly"].difference(pb).buffer(-0.01) if hh else A2.Polygon()
            segs, tot = [], 0.0
            if not reg.is_empty:
                rg = max(A2.polys(reg), key=lambda g: g.area)
                x0_, y0_, x1_, y1_ = rg.bounds
                sp = max(0.004, min(0.02, (y1_ - y0_) / 12))
                ys = np.arange(y0_ + sp / 2, y1_, sp)
                prev = None; flip = False
                for yy in ys:
                    g = rg.intersection(A2.LineString([(x0_ - 1, yy), (x1_ + 1, yy)]))
                    gs = [q for q in getattr(g, "geoms", [g]) if q.geom_type == "LineString" and q.length > 1e-3]
                    if not gs: continue
                    q = max(gs, key=lambda q: q.length); a, b = list(q.coords)[0], list(q.coords)[-1]
                    if a[0] > b[0]: a, b = b, a
                    if flip: a, b = b, a
                    flip = not flip
                    if prev is not None: segs.append((prev, a)); tot += math.dist(prev, a)
                    segs.append((a, b)); tot += math.dist(a, b); prev = b
                    if tot >= 2.0: break
                # trim to 2.0
                over = tot - 2.0
                if over > 0:
                    a, b = segs[-1]; Ls = math.dist(a, b); f = (Ls - over) / Ls
                    segs[-1] = (a, (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))); tot = 2.0
            if not segs or tot < 2.0 - 1e-6:
                info("C-DAB-LEN2.0 construction: hole region too small for a 2.0 chain (length %.3f) -> CONTROL NOT RUN" % tot)
            else:
                i0 = int(np.where(mu & (z == 0.32))[0][0])
                R2 = _append_roads(R, i0, segs, TN, 0.32)
                mu2 = R2["model"] & (R2["obj"] == ob)
                sp_ = np.vstack([np.linspace(a, b, 20) for a, b in segs])
                info("C-DAB-LEN2.0 construction: %d consecutive roads, length %.3f, inside the course-1 hole %.4f mm2 (shrunk to its unbacked part - 0.01); samples within 0.25 of a prior road %d" % (
                    len(segs), tot, hh[0]["area"], int(np.asarray(A2.sh.contains(pb, A2.sh.points(sp_))).sum())))
                a3 = A2.a3_unit(R2, mu2, TN, metaN, "N")
                nn = len(R["x0"]); isl = [i for i in a3["sag"]["det"]["islands"] if any(r_ >= nn for r_ in i.get("roads", []))]
                ctl("C-DAB-LEN2.0 N(%s)" % pl, a3["sag"]["ok"] or not isl, "planted chain read as island %s why %s; %s" % (bool(isl), isl[0]["dab_why"] if isl else None, sagt(a3)))
        if "dab_out" in need:
            D1 = A2.affinity.translate(A2.P.capsule_union(R, mu & (z == c1)), -TN[0], -TN[1])
            ii, lines = _road_lines(R, win & (z < 0.32 - 1e-6), TN); prl = A2.sh.union_all(lines)
            bx = D1.bounds
            gx, gy = np.meshgrid(np.arange(bx[0] - 2.0, bx[2] + 2.0, 0.05), np.arange(bx[1] - 2.0, bx[3] + 2.0, 0.05))
            P0 = np.c_[gx.ravel(), gy.ravel()]
            pa, pb_ = A2.sh.points(P0), A2.sh.points(P0 + [0.20, 0.0])
            dD = np.minimum(np.asarray(A2.sh.distance(D1, pa)), np.asarray(A2.sh.distance(D1, pb_)))
            dP = np.minimum(np.asarray(A2.sh.distance(prl, pa)), np.asarray(A2.sh.distance(prl, pb_)))
            okp = (dD >= 1.0) & (dD <= 1.10) & (dP >= 0.50)
            if not okp.any():
                info("C-DAB-OUT1.0 construction: no site 1.0 outside the patch and 0.50 from prior roads -> CONTROL NOT RUN")
            else:
                a = tuple(P0[np.where(okp)[0][0]]); b = (a[0] + 0.20, a[1])
                i0 = int(np.where(mu & (z == 0.32))[0][0])
                R2 = _append_roads(R, i0, [(a, b)], TN, 0.32)
                mu2 = R2["model"] & (R2["obj"] == ob)
                info("C-DAB-OUT1.0 construction: a 0.20 road at z 0.32 from (%.3f, %.3f) to (%.3f, %.3f): %.3f outside the course-1 patch, %.3f from any prior road" % (
                    a[0], a[1], b[0], b[1], float(dD[okp][0]), float(dP[okp][0])))
                a3 = A2.a3_unit(R2, mu2, TN, metaN, "N")
                nn = len(R["x0"]); isl = [i for i in a3["sag"]["det"]["islands"] if any(r_ >= nn for r_ in i.get("roads", []))]
                ctl("C-DAB-OUT1.0 N(%s)" % pl, a3["sag"]["ok"] or not isl, "planted road read as island %s why %s; %s" % (bool(isl), isl[0]["dab_why"] if isl else None, sagt(a3)))
        if "n_clip" in need:
            # A4.2 (G1 N): clip the alloy chain of the yoke course 0.28 beyond its unbacked run at both ends (feet 0.28 < 0.40)
            ci = int(np.where(np.abs(cs - zy) < 1e-4)[0][0])
            back = A2.affinity.translate(A2.P.capsule_union(R, mu & (z == cs[ci - 1])), -TN[0], -TN[1])
            R2 = _copyR(R, ("x0", "y0", "x1", "y1", "model", "feat")); done_ = None
            for ch in A2._chains(R, np.where(mu & (z == zy))[0]):
                pts, w, closed = A2._chain_pts(R, ch, TN, 0.005)
                w = np.clip(np.where(np.isfinite(w), w, .42), .05, 1.2)
                okb = A2._bite_ok(R, back, pts, w)
                un = np.where(~okb & (np.abs(pts[:, 0]) <= 0.85) & (np.abs(pts[:, 1]) < 1.6))[0]
                if closed or not len(un): continue
                arc = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
                A_, B_ = arc[un.min()] - 0.28, arc[un.max()] + 0.28
                s = 0.0; nclip = ndel = 0
                for j in ch:
                    a = np.array([R["x0"][j], R["y0"][j]]); b = np.array([R["x1"][j], R["y1"][j]]); Lj = float(np.hypot(*(b - a)))
                    sa, sb = s, s + Lj; s = sb
                    if sb <= A_ or sa >= B_:
                        R2["model"][j] = False; R2["feat"][j] = -1; ndel += 1; continue
                    if sa < A_:
                        p_ = a + (A_ - sa) / Lj * (b - a); R2["x0"][j], R2["y0"][j] = p_; nclip += 1
                    if sb > B_:
                        p_ = a + (B_ - sa) / Lj * (b - a); R2["x1"][j], R2["y1"][j] = p_; nclip += 1
                done_ = (ch[0], ch[-1], R["tool"][ch[0]], round(float(arc[un.max()] - arc[un.min()]), 3), nclip, ndel)
                break
            if done_ is None:
                info("C-N-RULE1-CLIP0.28 construction: no open chain with an unbacked yoke run -> CONTROL NOT RUN")
            else:
                mu2 = R2["model"] & (R2["obj"] == ob)
                a3 = A2.a3_unit(R2, mu2, TN, metaN, "N")
                info("C-N-RULE1-CLIP0.28 construction: chain %d..%d tool %d, unbacked run %.3f, clipped 0.28 beyond both ends (%d road ends moved, %d roads deleted): constructed feet (0.28, 0.28)" % done_)
                ctl("C-N-RULE1-CLIP0.28 N(%s)" % pl, a3["rule1"]["ok"], a3["rule1"]["t"][:600])
        if "n_unback" in need:
            # A4.2 (PJ N): remove the prior-course backing under the bead's +v end -> a one-end run (G-SAG (2))
            bead = [r for r in ds0["report"] if abs(r["z"] - zy) < 1e-4 and abs(r["xy"][0]) <= 0.85]
            if not bead:
                info("C-N-BEAD-UNBACK construction: no bead run on the yoke course -> CONTROL NOT RUN")
            else:
                b = bead[0]; ch = b["roads"]
                pts, w, closed = A2._chain_pts(R, ch, TN, 0.005)
                tail = pts[pts[:, 1] >= 1.2]
                tl = A2.LineString(tail) if len(tail) > 1 else A2.Point(tail[0])
                ii, lines = _road_lines(R, win & (z < zy - 1e-6), TN)
                dele = ii[np.asarray(A2.sh.distance(lines, tl)) <= 0.35]
                R2 = _copyR(R, ("model", "feat")); R2["model"][dele] = False; R2["feat"][dele] = -1
                mu2 = R2["model"] & (R2["obj"] == ob)
                a3 = A2.a3_unit(R2, mu2, TN, metaN, "N")
                hit = [r for r in a3["sag"]["det"]["bad"] if abs(r["z"] - zy) < 1e-4 and set(r.get("roads", [])) & set(ch)]
                info("C-N-BEAD-UNBACK construction: bead chain %d..%d (closed %s) run %s..%s reach %.3f both %s; %d roads below z %.2f (any object) within 0.35 of its v >= 1.2 part deleted" % (
                    ch[0], ch[-1], closed, b["xy"], b["xy1"], b["reach"], b["both"], len(dele), zy))
                ctl("C-N-BEAD-UNBACK N(%s)" % pl, a3["sag"]["ok"] or not hit, "bead run now %s; %s" % ([(r["reach"], r["length"], r["both"], r["xy"]) for r in hit[:2]], sagt(a3)))
        del R


# ------------------------------------------------------------------------------------------------ helpers
CAND = {}


def P_feat(R, names):
    return np.isin(R["feat"], [i for i, n in enumerate(R["feats"]) if n in names])


def eye_zone_mask(R, T):
    xm = 0.5 * (R["x0"] + R["x1"]) - T[0]; ym = 0.5 * (R["y0"] + R["y1"]) - T[1]
    return (np.abs(xm) >= 1.0) & (np.abs(xm) <= 2.2) & (np.abs(ym) <= 0.70)


def slot_mask(R, T):
    out = np.zeros(len(R["x0"]), bool)
    for s in np.linspace(0, 1, 21):
        x = R["x0"] + s * (R["x1"] - R["x0"]) - T[0]; y = R["y0"] + s * (R["y1"] - R["y0"]) - T[1]
        out |= (np.abs(x) <= 0.74) & (np.abs(y) < 1.04)
    return out


def redeposit(R2, dep, units):
    out = dict(dep)
    for n in units:
        sol = PG.deposit(R2, dep[n]["k"], dep[n]["T"], dep[n]["sbox"])
        out[n] = dict(dep[n], sol=sol)
    return out


def insert_road(R, mu, T, zc, a, b):
    """append one extruding road of the unit on course zc from a to b (unit frame), same width/height/tool as the course"""
    i0 = int(np.where(mu & (np.round(R["ztop"], 4) == zc))[0][0])
    R2 = {}
    n = len(R["x0"])
    for key, v in R.items():
        if isinstance(v, np.ndarray) and v.shape[:1] == (n,):
            R2[key] = np.concatenate([v, v[i0:i0 + 1]])
        else:
            R2[key] = v
    R2["x0"][-1], R2["y0"][-1] = a[0] + T[0], a[1] + T[1]
    R2["x1"][-1], R2["y1"][-1] = b[0] + T[0], b[1] + T[1]
    return R2


def _synR(courses_):
    """synthetic stream: courses_ = [(ztop, [ ((x0,y0),(x1,y1), w), ... ]), ...]; one object, feature Outer wall"""
    rows = [(zt, a, b, w) for zt, segs in courses_ for a, b, w in segs]
    n = len(rows)
    R = dict(x0=np.array([r[1][0] for r in rows], float), y0=np.array([r[1][1] for r in rows], float),
             x1=np.array([r[2][0] for r in rows], float), y1=np.array([r[2][1] for r in rows], float),
             w=np.array([r[3] for r in rows], float), ztop=np.array([r[0] for r in rows], float), h=np.full(n, 0.12),
             feat=np.zeros(n, int), feats=["Outer wall"], obj=np.zeros(n, int), tool=np.zeros(n, int), model=np.ones(n, bool))
    return R


def seam_controls():
    """A3 seam-closure reader fix (<= 0.10, chains > 1.0, both ends of the same chain) on synthetic loops through the same
    Rule-1 reader: a 2 x 2 loop starting at (1, 0) and returning along +u to (1 - gap, 0); the prior course backs only a
    0.0001 road at the seam (0.10 wide: backed reach 0.05 + 0.18 = 0.23 each side). Closed: one 0.46 anchor -> PASS; open:
    0.23 and <= 0.17 stretches, no anchor -> FAIL."""
    T0 = np.zeros(3)
    back = [((1.0, 0.0), (1.0001, 0.0), 0.10)]
    def loop(gap):
        pts = [(1.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0), (0.0, 0.0), (1.0 - gap, 0.0)]
        return [(pts[i], pts[i + 1], 0.42) for i in range(len(pts) - 1)]
    for gap in (0.059, 0.20):
        R = _synR([(0.12, back), (0.24, loop(gap))])
        r1 = A2.rule1(R, R["model"], T0, 0.24)
        if gap < 0.1:
            info("SEAM reader: loop with the measured 0.059 seam gap: failing runs %d (reads closed; expected PASS)" % len(r1["bad"]))
        else:
            ctl("C-SEAM-BREAK0.20", not r1["bad"], "loop with a 0.20 break: failing runs %d %s" % (len(r1["bad"]), A2._fmt_bad(r1["bad"], 1)))
    # two different chains: A (1,0)->(2,0)->(2,2)->(1.2,2); B (1.1,2)->(0,2)->(0,0)->(0.9,0): B's end is 0.10 from A's start
    A_ = [((1.0, 0.0), (2.0, 0.0), 0.42), ((2.0, 0.0), (2.0, 2.0), 0.42), ((2.0, 2.0), (1.2, 2.0), 0.42)]
    B_ = [((1.1, 2.0), (0.0, 2.0), 0.42), ((0.0, 2.0), (0.0, 0.0), 0.42), ((0.0, 0.0), (0.9, 0.0), 0.42)]
    R = _synR([(0.12, back), (0.24, A_ + B_)])
    ch = A2._chains(R, np.where(R["ztop"] == 0.24)[0])
    r1 = A2.rule1(R, R["model"], T0, 0.24)
    ctl("C-SEAM-TWOCHAINS0.10", not r1["bad"], "two chains (%d read) with a 0.10 gap at the backed junction: failing runs %d %s" % (len(ch), len(r1["bad"]), A2._fmt_bad(r1["bad"], 2)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("layout"); ap.add_argument("run")
    ap.add_argument("--only", default=""); ap.add_argument("--skip-reslice", action="store_true"); ap.add_argument("--skip-plants", action="store_true")
    ap.add_argument("--prep", action="store_true")
    a = ap.parse_args()
    lay, run = Path(a.layout).resolve(), Path(a.run).resolve()
    if a.prep:
        prep(lay, run, set(x for x in a.only.split(",") if x)); sys.exit(0)
    part = "-plants" if a.skip_reslice else ("-reslice" if a.skip_plants else "")
    LOGF[0] = str(lay / ("controls-gear%s%s.log" % (part, "-" + a.only.replace(",", "_") if a.only else ""))); open(LOGF[0], "w").close()
    only = set(x for x in a.only.split(",") if x)
    pj = lay / "paths-gear.json"
    if pj.exists():
        res = json.loads(pj.read_text())["G1"]
        for n, r in res.items():
            for k_, v_ in r.items():
                if isinstance(v_, dict) and "t" in v_: CAND[(n, k_)] = v_["t"]
    if not a.skip_plants: plants(lay, run, only)
    if not a.skip_reslice: reslice(lay, run, only)
