"""C31 Z12 / R18 stand gate (G-STAND) on the shipped P4 G-code, the deposited kit CG and the c31stand geometry, with its controls.

usage: c31standg.py KIT SLICE_JSON CG_JSON P4_3MF OUT_JSON [--p4-plate 4]
  KIT: c31stand output (geometry.json "stand31", stand31.json, stl/).  SLICE_JSON: slice_c31.json of the P4 slice (layout).
  CG_JSON: c31cg.py deposited installed CG of the final P1/P2/P3/P5 (route A pins).

Gates (Z12):
  G-STAND-PEG   the peg axis passes <= 0.50 from the deposited CG (distance in the q plane);
  G-STAND-NECK  deposited neck >= 6.5 (min caliper of the P4 outer-wall roads +- w/2 on every neck course, q -7 S .. -3 S);
                CAD nominal O6.8 (INFO);
  G-STAND-TIP   rigid tip >= 35 deg: convex hull of the P4 first-course model roads (bead centres: conservative), the combined
                deposited CG (aircraft + stand), h above the bed;
  G-STAND-SOCK  0.15-0.25 / side, seat >= 11.6, rock <= 2 deg;
  G-STAND-COST  P4 <= 2:00 / 85 g / 0 changes (R19); goal <= 75 g INFO;
  G-STAND-CLR   >= 1.0 static (belly / neck / gear), swept trucks (- 0.35 play), extraction 0..18 at 0 / +-5 deg pitch / roll
                (0.05 steps, bound = min - 0.025); one printed body.
Controls (must FAIL): surrogate peg (C30 pivot 174.611 x 1.25 = 218.264); a synthetic peg 0.544 from the CG, fore and aft (D-C31b-STANDCTL); a +1.00 peg shift; base
clipped to a 33 deg tip; an injected >= 1 mm swept interference (L body truck envelope moved into the stand); R18 neck O6.2.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30paths as P  # noqa: E402
import c31stand as T  # noqa: E402

OFF_MAX, NECK_MIN, TIP_MIN, SEAT_MIN, ROCK_MAX, CLR_MIN = 0.50, 6.5, 35.0, 11.6, 2.0, 1.0
P4_CAP = dict(s=2 * 3600, g=85.0, changes=0)
P4_GOAL_G = 75.0
FA = math.pi * 1.75 ** 2 / 4
RHO = 1.24e-3
RES = []


def line(kind, name, ok, detail):
    RES.append(dict(kind=kind, name=name, ok=bool(ok), detail=detail))
    if kind == "GATE":
        print(f"GATE {name}: {'PASS' if ok else 'FAIL'} ({detail})")
    elif kind == "INFO":
        print(f"INFO {name}: {detail}")
    else:
        print(f"CONTROL {name}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok else 'PASSED - CONTROL BROKEN'} ({detail})")


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def to_q(p, pivot):
    return (np.asarray(p, float) - pivot) @ T.RQ


def peg_offset(cg, pivot):
    q = to_q(cg, pivot)
    return float(math.hypot(q[0], q[1]))


def tip(hull_q, cg_q, z_bed_q):
    """min over hull edges of atan(inward distance of the CG projection to the edge line / h); negative if outside"""
    h = cg_q[2] - z_bed_q
    ring = np.asarray(hull_q.exterior.coords)[:-1]
    if sh.Polygon(ring).exterior.is_ccw is False:
        ring = ring[::-1]
    best = (9e9, None)
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        e = b - a
        n = np.array([-e[1], e[0]]) / np.linalg.norm(e)          # inward normal for a ccw ring
        d = float((np.asarray(cg_q[:2]) - a) @ n)
        if d < best[0]:
            best = (d, ((a + b) / 2).round(2).tolist())
    return math.degrees(math.atan2(best[0], h)), best[0], h, best[1]


def caliper(pts):
    hull = sh.MultiPoint([tuple(p) for p in pts]).convex_hull
    ring = np.asarray(hull.exterior.coords)[:-1]
    w = 9e9
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        e = b - a
        n = np.array([-e[1], e[0]]) / np.linalg.norm(e)
        w = min(w, float(np.abs((ring - a) @ n).max()))
    return w


def main():
    kit, sj, cgj, p4, outj = (Path(a) for a in sys.argv[1:6])
    plate = int(arg("--p4-plate", 4))
    geo = json.loads((kit / "geometry.json").read_text())
    s31 = geo["stand31"]
    rep = json.loads((kit / "stand31.json").read_text())
    pivot = np.array(s31["pivot"])
    cgd = json.loads(cgj.read_text())
    Cg, Mg = np.array(cgd["cg"]), float(cgd["mass"])
    SJ = json.loads(sj.read_text())
    L = SJ["layout"]["Stand"]
    Rm, off = np.array(L["rot"]), np.array(L["offset"])
    cost = SJ["slices"][str(plate)] if "slices" in SJ and str(plate) in SJ["slices"] else None
    # ---------------------------------------------------------------- deposited P4
    R = P.load(p4, plate)
    model = ~P.feat_mask(R, P.SKIP_TEST) & (R["E"] > 0) & (R["feat"] >= 0)
    z0 = float(R["ztop"][model].min())
    lift = float(z0 - np.median(R["h"][model][R["ztop"][model] == z0]))
    mid = np.column_stack([(R["x0"] + R["x1"]) / 2, (R["y0"] + R["y1"]) / 2, R["ztop"] - R["h"] / 2 - lift])
    air = (mid - off) @ Rm
    q = to_q(air, pivot)
    mass = R["E"] * FA * RHO
    sm = float(mass[model].sum())
    sc_air = (air[model] * mass[model][:, None]).sum(0) / sm
    grams = cost["grams"] if cost else None
    m620 = R["gcode"].count("\nM620 S") if isinstance(R.get("gcode"), str) else None
    # first course hull (bead centres, both endpoints) in q
    f1 = model & (np.abs(R["ztop"] - z0) < 1e-4)
    e0 = np.column_stack([R["x0"][f1], R["y0"][f1], np.full(f1.sum(), z0 - lift)])
    e1 = np.column_stack([R["x1"][f1], R["y1"][f1], np.full(f1.sum(), z0 - lift)])
    qe = to_q(np.vstack([(e0 - off) @ Rm, (e1 - off) @ Rm]), pivot)
    hull = sh.MultiPoint([tuple(p) for p in qe[:, :2]]).convex_hull
    h1 = float(np.median(R["h"][f1]))
    z_bed_q = float(np.median(qe[:, 2])) - h1         # the bed plane (the first course top minus its height)
    # ---------------------------------------------------------------- neck: outer walls on the neck courses
    ow = P.feat_mask(R, ("Outer wall",)) & model
    band = ow & (q[:, 2] >= -7.0 * G.S) & (q[:, 2] <= -3.0 * G.S)
    zs = np.unique(np.round(R["ztop"][band], 4))
    cal = []
    for z in zs:
        s = band & (np.abs(R["ztop"] - z) < 1e-4)
        pts = np.vstack([np.column_stack([R["x0"][s], R["y0"][s]]), np.column_stack([R["x1"][s], R["y1"][s]])])
        w = float(np.median(R["w"][s]))
        cal.append((float(z), caliper(pts) + w, w, int(s.sum())))
    neck_dep = min(c[1] for c in cal)
    # ---------------------------------------------------------------- gate functions
    def g_peg(cg, piv):
        o = peg_offset(cg, piv)
        return o <= OFF_MAX, f"peg offset {o:.4f} (<= {OFF_MAX}); pivot x {piv[0]:.4f}; CG {np.round(cg, 4).tolist()}"

    def g_tip(hullq):
        Mt = Mg + max(sm, grams or 0)
        comb = (Cg * Mg + sc_air * max(sm, grams or 0)) / Mt
        cq = to_q(comb, pivot)
        t, d, h, at = tip(hullq, cq, z_bed_q)
        return t >= TIP_MIN, f"tip {t:.3f} deg (>= {TIP_MIN}); margin {d:.3f} at edge {at}; h {h:.3f}; product {Mt:.2f} g " \
                             f"(aircraft {Mg:.2f} + stand {max(sm, grams or 0):.2f}); comb q {np.round(cq, 3).tolist()}"

    def g_neck(nd):
        return nd >= NECK_MIN, f"deposited neck {nd:.4f} (>= {NECK_MIN}) over {len(cal)} courses"

    def g_clr(static, swept, ext, parts):
        worst = min([static] + list(swept.values()) + [e["bound"] for e in ext])
        ok = worst >= CLR_MIN and parts == 1
        return ok, f"static {static}; swept-play {swept}; extraction bounds " \
                   f"{ {e['tilt']: e['bound'] for e in ext} }; worst {worst:.4f} (>= {CLR_MIN}); bodies {parts}"

    ok_all = True
    o, t = g_peg(Cg, pivot)
    line("GATE", "G-STAND-PEG peg axis <= 0.50 from the deposited kit CG", o, t); ok_all &= o
    o, t = g_neck(neck_dep)
    line("GATE", "G-STAND-NECK deposited neck >= 6.5", o, t + f"; per course {[(round(a, 2), round(b, 3)) for a, b, _, _ in cal[:3]]}.."
                                                         f"{[(round(a, 2), round(b, 3)) for a, b, _, _ in cal[-2:]]}"); ok_all &= o
    line("INFO", "G-STAND-NECK CAD nominal", None, f"O{rep['neck_d_cad']} (R18 O6.8)")
    o, t = g_tip(hull)
    line("GATE", "G-STAND-TIP rigid tip >= 35 deg (first-course hull, product mass)", o, t + f"; hull area {hull.area:.1f} mm2"); ok_all &= o
    ellip = T.T.tip_deg(to_q((Cg * Mg + sc_air * sm) / (Mg + sm), pivot)[:2], to_q((Cg * Mg + sc_air * sm) / (Mg + sm), pivot)[2]
                        - (-T.H - T.BASE_T))
    line("INFO", "G-STAND-TIP CAD ellipse cross-check", None, f"{ellip[0]:.3f} deg (margin {ellip[1]:.3f})")
    clr = rep["clear_per_side"]
    o = all(.15 <= c <= .25 for c in clr) and rep["seat"] >= SEAT_MIN and rep["rock_deg"] <= ROCK_MAX
    line("GATE", "G-STAND-SOCK 0.15-0.25/side, seat >= 11.6, rock <= 2", o,
         f"clear {clr}; seat {rep['seat']}; rock {rep['rock_deg']}; walls to gear sockets {rep['walls_to_gear_sockets']}"); ok_all &= o
    o = cost is not None and cost["seconds"] <= P4_CAP["s"] and cost["grams"] <= P4_CAP["g"] and cost["changes"] == 0
    line("GATE", "G-STAND-COST P4 <= 2:00 / 85 g / 0 changes", o, f"{cost['hms']} / {cost['grams']} g / {cost['changes']} changes; "
         f"deposit {sm:.2f} g; M620 {m620}; sha {cost['sha256'][:12]}"); ok_all &= o
    line("INFO", "G-STAND-COST goal <= 75 g", None, f"{cost['grams']} g ({'met' if cost['grams'] <= P4_GOAL_G else 'MISSED'})")
    o, t = g_clr(rep["static_gap"], rep["swept_gap_minus_play"], rep["extraction"], rep["stand_parts"])
    line("GATE", "G-STAND-CLR >= 1.0 static / swept trucks / extraction 18 at +-5 deg; one body", o, t); ok_all &= o
    # ---------------------------------------------------------------- controls
    sur = np.array([174.611 * 1.25, 0.0, T.PZ])
    o, t = g_peg(Cg, sur)
    line("CONTROL", "G-STAND-PEG surrogate peg (C30 pivot 174.611 x 1.25)", o, t)
    ex = T.RQ @ np.array([1.0, 0, 0])
    # D-C31b-STANDCTL: the synthetic peg sits 0.544 from the deposited CG itself (fore and aft along the airframe x), not 0.544 from
    # the shipped pivot: shifting the pivot by a fixed 0.544 read 0.5029 at the C31 CG but 0.3393 (a passing control) once the C31b
    # key moved the CG 0.16 aft.  Both sides must FAIL.
    def _off(sv):
        return peg_offset(Cg, pivot + sv * ex)
    a_, b_ = -20.0, 20.0
    for _ in range(200):                                    # golden-section minimum of the convex offset(s)
        m1, m2 = a_ + (b_ - a_) * 0.381966, b_ - (b_ - a_) * 0.381966
        if _off(m1) < _off(m2):
            b_ = m2
        else:
            a_ = m1
    s0 = (a_ + b_) / 2
    for side, far in (("fore", -20.0), ("aft", 20.0)):
        lo_, hi_ = s0, s0 + far
        for _ in range(200):
            mid = (lo_ + hi_) / 2
            if _off(mid) < 0.544:
                lo_ = mid
            else:
                hi_ = mid
        o, t = g_peg(Cg, pivot + hi_ * ex)
        line("CONTROL", f"G-STAND-PEG synthetic 0.544 offset (peg moved {side}, shift {hi_:+.4f})", o, t)
    o, t = g_peg(Cg, pivot + 1.00 * ex)
    line("CONTROL", "G-STAND-PEG +1.00 peg shift", o, t)
    lo, hi = 0.3, 1.0
    cen = np.array([0.0, 0.0])
    for _ in range(50):
        k = (lo + hi) / 2
        hk = sh.affinity.scale(hull, k, k, origin=tuple(cen))
        Mt = Mg + max(sm, grams or 0)
        cq = to_q((Cg * Mg + sc_air * max(sm, grams or 0)) / Mt, pivot)
        lo, hi = (k, hi) if tip(hk, cq, z_bed_q)[0] < 33.0 else (lo, k)
    o, t = g_tip(sh.affinity.scale(hull, k, k, origin=tuple(cen)))
    line("CONTROL", f"G-STAND-TIP base clipped to a 33 deg tip (plan x{k:.4f})", o, t)
    # injected swept interference: the L body truck envelope moved toward the stand by its gap + 1.0
    body = T.post(T.stand_body_q(s31["neck_cut_z"], s31["neck_r"]), pivot)
    env, _ = T.swept_envelope(kit, geo, "Gear_L_Body")
    g0 = body.min_gap(env, 10.0)
    env2 = env.translate((0, g0 + 1.0, 0))
    inter = (body ^ env2).volume()
    sw2 = dict(rep["swept_gap_minus_play"], Gear_L_Body=round(body.min_gap(env2, 10.0) - T.PLAY, 4))
    o, t = g_clr(rep["static_gap"], sw2, rep["extraction"], rep["stand_parts"])
    line("CONTROL", f"G-STAND-CLR injected swept interference (L body envelope +y {g0 + 1.0:.3f}; overlap {inter:.2f} mm3)", o, t)
    stq = T.stand_q(s31["neck_cut_z"], 3.1)
    nd62 = T.neck_diameter(stq) + (neck_dep - rep["neck_d_cad"])
    o, t = g_neck(nd62)
    line("CONTROL", "G-STAND-NECK R18 neck O6.2 (CAD caliper + the nominal deposited delta)", o,
         t + f"; CAD {T.neck_diameter(stq)}; delta {neck_dep - rep['neck_d_cad']:+.4f}")
    nctl = [r for r in RES if r["kind"] == "CONTROL"]
    bad = [r["name"] for r in nctl if r["ok"]]
    print(f"G-STAND SUMMARY: gates {'PASS' if ok_all else 'FAIL'}; controls {len(nctl) - len(bad)}/{len(nctl)} FAIL as required; "
          f"broken {bad}")
    outj.parent.mkdir(parents=True, exist_ok=True)
    outj.write_text(json.dumps(dict(results=RES, deposit_g=sm, stand_cg_air=sc_air.tolist(), neck_courses=cal, first_course_hull=
                                    sh.to_wkt(hull, rounding_precision=3), z_bed_q=z_bed_q, lift=lift, kit=str(kit), p4=str(p4),
                                    cg=str(cgj)), indent=1, default=float))
    sys.exit(0 if ok_all and not bad else 1)


if __name__ == "__main__":
    main()
