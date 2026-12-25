"""C31 R1 gate G-SC: scale 1:160 with absolute detail.

usage: c31sc.py KIT RUN9 [OUT_JSON] [--ctl LABEL=KIT_RUN ...] [--info LABEL=KIT_RUN ...]
      KIT = C31 kit stage A (stl/ installed mm, geometry.json); RUN9 = C30 run9 kit (1:200)

GATE  G-SC-T tail datum (FINAL-J4 J4-2 b; ACAP D6-58326 2.2.1 side view): T1 the argmax-x vertex at z >= 118.40, |y| <= 3.0 (fin
      tip); T2 cone end (max x of Fuselage_Aft* at |y| < 3.0, z < 119.406 - 60) - nose = 428.94 +- 0.50 (225'2"); T3 fin-tip TE -
      cone end = 12.70 +- 0.25 (6'8"). INFO R10-X tailplane tip TE vs 436.56 (229'2").
      --ctl kits (J4-3, must FAIL G-SC bbox + G-SC-T): run70case kit, J3-2 run71kit, ramp 0 / dx +0.80, ramp -0.80 / dx 0,
      dx +2.05 / ramp -0.80; synthetic: T1 fin removed, T2 x-scaled x1.002 about the nose. --info: the Z8 no-ramp kit (passes).

GATE  bbox: L (x extent) 441.6 +- 0.5, span (y extent) 372.8 +- 0.5, height (top z - table plane) 121.1 +- 0.5 over the aircraft
      STLs (Stand* / Gear_Gauge* excluded);
GATE  absolute constants: c31case.abs_table(K) evaluated from the code (build.py, c30geo.py vs C30 1adec4f, c31geo when present)
      - every non-exempt row c31 == c30 (1e-9); every exempt row (F9 R1 wire/bore/eye/slot, F3 AMEND 2 lug/gap) == its ruled
      C31 absolute value;
GATE  as-built grooves: every logged FG1 sample of the C31 build (geometry fg1.samples, mm) replays the C30 absolute rule
      d = max(0, min(D_class(nz), (t - 0.60)/share)), D_class = 0.46 side .. 0.62 top blended over |nz| 0.65-0.75 (1e-3), and
      every cutter ring depth (grooves[].points[6], C29 units) x scale is one of the logged sample depths in mm.
      (Per-sample EQUALITY with C30 run9 is not the test: the Z2 belly moves the door outlines, so nz and t differ by design;
      the C30 constants, not the C30 depths, must carry over.)
CONTROLS (must FAIL): grooves scaled x1.25 (Z6 0.425 -> 0.531 W, as-built depths x1.25); bore scaled x1.25 (C30 2.05 -> 2.5625);
      bbox of the 1:200 run9.
"""
import glob
import json
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c31case as M  # noqa: E402

_A = sys.argv[1:]
CTL_KITS, INFO_KITS, _POS = [], [], []
_i = 0
while _i < len(_A):
    if _A[_i] in ("--ctl", "--info"):
        lab, pth = _A[_i + 1].split("=", 1)
        (CTL_KITS if _A[_i] == "--ctl" else INFO_KITS).append((lab, Path(pth)))
        _i += 2
        continue
    _POS.append(_A[_i])
    _i += 1
KIT, RUN9 = Path(_POS[0]), Path(_POS[1])
OUTJ = Path(_POS[2]) if len(_POS) > 2 else KIT / "c31_sc.json"
K = 1.25
TARGET = dict(L=441.6, span=372.8, height=121.1)
TOL = 0.5
RULED_ABS = dict(pin_d=1.00, eye_bore_d=1.25, eye_od=3.20, wing_slot=[1.25, 1.60], cheek_hole_d=1.05, lug_w=1.28, axial_gap=0.16,
                 # C31b: the two new exempt rows at their ruled absolute values (D-C31b-KEY1W 1 top flat 12.0; D-C31b-G5UB (a) pad +-2.0)
                 KEY_TOP_FLAT=12.00, SLEEVE_PAD_HW=2.00)
R = {"gates": {}, "controls": {}}
FAILS = []


def gate(name, ok, val):
    R["gates"][name] = dict(ok=bool(ok), value=val)
    print(f"GATE G-SC {name}: {'PASS' if ok else 'FAIL'} {val}")
    if not ok:
        FAILS.append(name)


def control(name, gate_ok, val):
    R["controls"][name] = dict(gate_fails=not gate_ok, value=val)
    print(f"CONTROL G-SC {name}: {'NEGATIVE CONTROL OK (gate FAILS)' if not gate_ok else 'CONTROL DID NOT FAIL'} {val}")
    if gate_ok:
        FAILS.append("control " + name)


def load(run):
    """{file name: triangles (n, 3, 3) float64} over the bbox STL set (Stand* / Gear_Gauge* excluded)."""
    out = {}
    for f in sorted(glob.glob(str(run / "stl" / "*.stl"))):
        nm = Path(f).name
        if nm.startswith(("Stand", "Gear_Gauge")):
            continue
        b = open(f, "rb").read()
        c = struct.unpack("<I", b[80:84])[0]
        v = np.frombuffer(b[84:84 + 50 * c], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"]
        out[nm] = v.reshape(-1, 3, 3).astype(np.float64)
    return out


def bbox_t(tris, table):
    v = np.concatenate([t.reshape(-1, 3) for t in tris.values()])
    lo, hi = v.min(0), v.max(0)
    return dict(L=round(float(hi[0] - lo[0]), 3), span=round(float(hi[1] - lo[1]), 3), height=round(float(hi[2] - table), 3),
                n=len(tris))


def bbox(run, table):
    return bbox_t(load(run), table)


# ------------------------------------------------------------------ FINAL-J4 J4-2 (b) G-SC-T tail datum (ACAP D6-58326 2.2.1)
T1_ZMIN, T1_YMAX = 118.40, 3.0          # run70case fin top 119.406 - 1.0 (fixed); |y| <= 3.0
FIN_TOP_FIXED = 119.406                 # T2 cone window z < fin top - 60, fin top = the same fixed run70case number as T1
CONE_ACAP, CONE_TOL = 428.94, 0.50      # 225'2" = 2702 in = 68.631 m at 1:160
OVH_ACAP, OVH_TOL = 12.70, 0.25         # 231'10" - 225'2" = 6'8" = 2.032 m at 1:160
R10X_ACAP = 436.56                      # INFO: ACAP plan 229'2" = 69.85 m at 1:160 (tailplane tip TE)


def tail_datum(tris):
    """T1 the aircraft's argmax-x vertex lies at z >= 118.40 and |y| <= 3.0 (the fin tip); T2 cone end (max x of Fuselage_Aft*
    vertices with |y| < 3.0 and z < 119.406 - 60) - nose (min x of the set) = 428.94 +- 0.50; T3 argmax-x - cone end = 12.70 +- 0.25.
    INFO R10-X: the tailplane tip TE (max x of Fuselage_Aft* at |y| >= 0.9 x its max |y|) against 436.56."""
    v = np.concatenate([t.reshape(-1, 3) for t in tris.values()])
    aft = np.concatenate([t.reshape(-1, 3) for n, t in tris.items() if n.startswith("Fuselage_Aft")])
    nose = float(v[:, 0].min())
    i = int(np.argmax(v[:, 0]))
    tip = v[i]
    cw = aft[(np.abs(aft[:, 1]) < 3.0) & (aft[:, 2] < FIN_TOP_FIXED - 60.0)]
    cone = float(cw[:, 0].max())
    t1 = bool(tip[2] >= T1_ZMIN and abs(tip[1]) <= T1_YMAX)
    t2 = abs((cone - nose) - CONE_ACAP) <= CONE_TOL
    t3 = abs((float(tip[0]) - cone) - OVH_ACAP) <= OVH_TOL
    hs = float(np.abs(aft[:, 1]).max())
    tp = aft[np.abs(aft[:, 1]) >= 0.9 * hs]
    j = int(np.argmax(tp[:, 0]))
    return dict(T1=t1, T2=t2, T3=t3, ok=t1 and t2 and t3, nose=round(nose, 3),
                tip=[round(float(x), 3) for x in tip], tip_x_rel=round(float(tip[0]) - nose, 3),
                cone_rel=round(cone - nose, 3), overhang=round(float(tip[0]) - cone, 3),
                r10x=dict(x_rel=round(float(tp[j, 0]) - nose, 3), y=round(float(tp[j, 1]), 3), z=round(float(tp[j, 2]), 3),
                          half_span=round(hs, 3), acap=R10X_ACAP, d=round(float(tp[j, 0]) - nose - R10X_ACAP, 3)))


def tail_line(t):
    return (f"T1 argmax-x (x {t['tip_x_rel']}, y {t['tip'][1]}, z {t['tip'][2]}) z >= {T1_ZMIN} and |y| <= {T1_YMAX}: "
            f"{'ok' if t['T1'] else 'OUT'}; T2 cone - nose {t['cone_rel']} = {CONE_ACAP} +- {CONE_TOL}: {'ok' if t['T2'] else 'OUT'}; "
            f"T3 fin-tip TE - cone {t['overhang']} = {OVH_ACAP} +- {OVH_TOL}: {'ok' if t['T3'] else 'OUT'}")


def fin_removed(tris):
    """J4-3 T1 control: every triangle with any vertex at z > 60 and |y| < 3 dropped."""
    out = {}
    for n, t in tris.items():
        bad = ((t[:, :, 2] > 60.0) & (np.abs(t[:, :, 1]) < 3.0)).any(axis=1)
        out[n] = t[~bad]
    return {n: t for n, t in out.items() if len(t)}


def x_scaled(tris, k=1.002):
    """J4-3 T2 control: the kit x-scaled about the nose."""
    nose = min(float(t[:, :, 0].min()) for t in tris.values())
    out = {}
    for n, t in tris.items():
        u = t.copy()
        u[:, :, 0] = nose + (u[:, :, 0] - nose) * k
        out[n] = u
    return out


def bbox_ok(b):
    return all(abs(b[k] - TARGET[k]) <= TOL for k in TARGET)


def abs_ok(rows):
    bad = []
    for r in rows:
        if r["name"] in M.EXEMPT:
            # FINAL-J3 pass (deviation D-C31-J3-3): equality at the documented 1e-9, as the non-exempt rows; the exact '!='
            # failed on float representation only (axial_gap (1.60 - 1.28)/2 = 0.16000000000000003 vs ruled 0.16).
            rv, cv = RULED_ABS[r["name"]], r["c31"]
            if cv is None or not np.allclose(np.atleast_1d(np.asarray(cv, float)), np.atleast_1d(np.asarray(rv, float)), rtol=0, atol=1e-9):
                bad.append((r["name"], r["c31"], RULED_ABS[r["name"]]))
        elif r["c30"] is None or r["c31"] is None or abs(r["c30"] - r["c31"]) > 1e-9:
            bad.append((r["name"], r["c30"], r["c31"]))
    return bad


C30_FG1 = dict(side=0.46, top=0.62, res=0.60, blend=(0.65, 0.75))


def replay(samples, k=1.0):
    """max |d_logged*k - rule(nz, t)| over the samples, rule with the C30 absolute constants (mm)."""
    worst, n = 0.0, 0
    for s in samples:
        a = min(1.0, max(0.0, (abs(s["nz"]) - C30_FG1["blend"][0]) / (C30_FG1["blend"][1] - C30_FG1["blend"][0])))
        dc = C30_FG1["side"] + (C30_FG1["top"] - C30_FG1["side"]) * a
        d = dc if s["t"] is None else min(dc, (s["t"] - C30_FG1["res"]) / s["share"])
        worst = max(worst, abs(s["d"] * k - max(d, 0.0)), abs(s["d_class"] * k - dc))
        n += 1
    return worst, n


def main():
    g31 = json.loads((KIT / "geometry.json").read_text())
    t31 = g31["c30"]["G2_meas"]["table"]
    t30 = json.loads((RUN9 / "geometry.json").read_text())["c30"]["G2_meas"]["table"]
    table = -1.9432325 * K + 1.00
    tris = load(KIT)
    b = bbox_t(tris, table)
    gate(f"bbox {TARGET['L']} x {TARGET['span']} x {TARGET['height']} +- {TOL}", bbox_ok(b), dict(b, table_rec=t31))
    td = tail_datum(tris)
    R["tail_datum"] = td
    print(f"GATE G-SC-T tail datum (FINAL-J4 J4-2 b, ACAP 231'10\" / 225'2\"): {'PASS' if td['ok'] else 'FAIL'} {tail_line(td)}")
    R["gates"]["G-SC-T tail datum"] = dict(ok=td["ok"], value=td)
    if not td["ok"]:
        FAILS.append("G-SC-T tail datum")
    x = td["r10x"]
    print(f"INFO G-SC-T R10-X tailplane tip TE (max x at |y| >= 0.9 x half-span {x['half_span']}): x {x['x_rel']} (y {x['y']}, "
          f"z {x['z']}) vs ACAP plan 229'2\" {x['acap']}: d {x['d']:+.3f} (report only; C32 likeness item, tail R10-S as ruled)")
    rows = M.abs_table(K)
    # minimum feature: the build's groove-width floor W_MIN (build.py GD-mesh) must stay ABSOLUTE (0.40 mm physical /C30_S) and the
    # G9b ceiling 0.45 must stay in the gate; evaluated from the source text of C31 and C30 1adec4f
    import re
    wm = {}
    for tag, src in (("c31", (HERE / "build.py").read_text()), ("c30", M.git_show("Boeing747/scripts/build.py"))):
        m = re.search(r"W_MIN=\.(\d+)/C30_S if C30_Z6", src)
        wm[tag] = float("0." + m.group(1)) if m else None
    g9 = {tag: "max(W) <= 0.45" in src for tag, src in (("c31", (HERE / "c30g9_ff0.py").read_text()),
                                                       ("c30", M.git_show("Boeing747/scripts/c30g9_ff0.py")))}
    rows.append(dict(name="min_feature_W_MIN_mm", source="build.py", c30=wm["c30"], c31=wm["c31"],
                     status="equal" if wm["c30"] == wm["c31"] and wm["c31"] is not None else "CHANGED"))
    rows.append(dict(name="min_feature_G9b_ceiling_0.45", source="c30g9_ff0.py", c30=float(g9["c30"]), c31=float(g9["c31"]),
                     status="equal" if g9["c30"] and g9["c31"] else "CHANGED"))
    bad = abs_ok(rows)
    gate("absolute constants vs C30 (non-exempt equal; exempt = ruled C31 absolute)", not bad,
         dict(rows=len(rows), equal=sum(r["status"] == "equal" for r in rows),
              exempt={r["name"]: r["c31"] for r in rows if r["name"] in M.EXEMPT}, bad=bad))
    g = g31
    rep, n = replay(g["fg1"]["samples"])
    logged = {round(x["d"], 4) for x in g["fg1"]["samples"]}
    ring = [p[6] * g["scale"] for gr in g["grooves"] for p in gr["points"]]
    off = max(min(abs(r - L) for L in logged) for r in ring)
    gate("as-built grooves replay the C30 absolute FG1 rule (1e-3); ring depths in the logged set", rep <= 1e-3 and off <= 1e-3,
         dict(samples=n, max_rule_dev=round(rep, 6), rings=len(ring), ring_off=round(off, 6), fg1={k: g["fg1"][k] for k in
              ("side", "top", "residual", "blend", "cargo_r_mm")}, skin_limited=sum(x["tag"] == "SKIN-LIMITED" for x in
                                                                                  g["fg1"]["samples"])))
    # ---------------------------------------------------------------- controls
    rep_c, _ = replay(g["fg1"]["samples"], K)
    control("grooves scaled x1.25 (as-built depths x1.25 vs the C30 rule)", rep_c <= 1e-3, dict(max_rule_dev=round(rep_c, 4)))
    rows_g = [dict(r, c31=round(r["c30"] * K, 9)) if r["name"] in ("groove_w", "groove_d") else r for r in rows]
    control("grooves scaled x1.25 (absolute table: Z6 0.425 -> 0.531 W)", not abs_ok(rows_g),
            [x for x in abs_ok(rows_g)])
    rows_b = [dict(r, c31=round(r["c30"] * K, 9)) if r["name"] == "eye_bore_d" else r for r in rows]
    control("bore scaled x1.25 (C30 2.05 -> 2.5625)", not abs_ok(rows_b), [x for x in abs_ok(rows_b)])
    # C31b controls (D-C31b-KEY1W): the shipped C31 symmetric key (top flat 0.8) on the exempt row must FAIL the ruled 12.0, and
    # the superseded offset key (KEY_Y +1.5, no longer exempt) must FAIL the C30 equality
    rows_k = [dict(r, c31=0.8) if r["name"] == "KEY_TOP_FLAT" else r for r in rows]
    control("C31b KEY_TOP_FLAT symmetric (C31 0.8 vs ruled 12.0)", not abs_ok(rows_k), [x for x in abs_ok(rows_k)])
    rows_y = [dict(r, c31=1.5) if r["name"] == "KEY_Y" else r for r in rows]
    control("C31b superseded offset key KEY_Y +1.5 (not exempt: C30 0.0)", not abs_ok(rows_y), [x for x in abs_ok(rows_y)])
    b9 = bbox(RUN9, t30)
    control("bbox of the 1:200 run9", bbox_ok(b9), b9)
    # FINAL-J4 J4-3 controls (must FAIL): fin-variant kits judged on G-SC bbox + G-SC-T, and two synthetic transforms of KIT
    for lab, pth in CTL_KITS:
        tc = load(pth)
        bc, tdc = bbox_t(tc, table), tail_datum(tc)
        control(f"{lab} ({pth.name}): G-SC bbox + G-SC-T", bbox_ok(bc) and tdc["ok"],
                dict(L=bc["L"], dL=round(bc["L"] - TARGET["L"], 3), bbox_ok=bbox_ok(bc), T1=tdc["T1"], T2=tdc["T2"], T3=tdc["T3"],
                     cone=tdc["cone_rel"], overhang=tdc["overhang"], tip=tdc["tip"]))
    tf = tail_datum(fin_removed(tris))
    control("T1 fin removed (every triangle with a vertex at z > 60, |y| < 3 dropped): G-SC-T", tf["ok"],
            dict(T1=tf["T1"], tip=tf["tip"], tip_x_rel=tf["tip_x_rel"]))
    xs = x_scaled(tris)
    bx, tx = bbox_t(xs, table), tail_datum(xs)
    control("T2 kit x-scaled x1.002 about the nose: G-SC bbox + G-SC-T", bbox_ok(bx) and tx["ok"],
            dict(L=bx["L"], bbox_ok=bbox_ok(bx), T2=tx["T2"], cone=tx["cone_rel"], T3=tx["T3"], overhang=tx["overhang"]))
    for lab, pth in INFO_KITS:
        tc = load(pth)
        bc, tdc = bbox_t(tc, table), tail_datum(tc)
        R["controls"]["INFO " + lab] = dict(L=bc["L"], bbox_ok=bbox_ok(bc), tail=tdc)
        print(f"INFO G-SC {lab} ({pth.name}): bbox L {bc['L']} {'PASS' if bbox_ok(bc) else 'FAIL'}; G-SC-T "
              f"{'PASS' if tdc['ok'] else 'FAIL'} {tail_line(tdc)} (its control role is in Z8: FF4d TE / row 150)")
    OUTJ.write_text(json.dumps(R, indent=1, default=float))
    print(f"G-SC RESULT: {'PASS' if not FAILS else 'FAIL ' + str(FAILS)} -> {OUTJ}")
    sys.exit(0 if not FAILS else 1)


if __name__ == "__main__":
    main()
