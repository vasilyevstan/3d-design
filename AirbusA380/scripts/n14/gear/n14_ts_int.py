"""N14 integration T-STANCE (amend3 Q2, C06): N12 code-of-record t_stance_r9c (solver, LP, limits unchanged) on the
registered try-2/integration stack.
- Tyres: the integration slice (s3/run3) G1A deposits of all 8 bogie halves and both nose wheels, injected into the N12 e1/seat
  layer map (same print placement: identical layer sets and bboxes; mapped by the N12 'table'/'fixed' maps).
- r_dep: run3 pivot12 eye_r_max; STOP: run3 pivot12 G-STOP hang (WR 18.62 WL 18.59 BR 12.13 BL 12.08).
- Main axle datum (amend3 Q2, chal): W +0.020 cap land / rod head datum not absorbed (glue at the P5 fixture absorbs the
  D4 foot/boss, eye and pin offsets with the tyres on the table); B 0. env N14_DZ "WR,WL,BR,BL" (+ = up), N14_ROLL "BR,BL".
- Nose (N14 nlg1, glued collar with both wheels on the table): tyre bottom Z 0 (NOSE-STANCE CAD), axle X 24.85 (N12 24.70).
- Extra Q2 gates (added, the N12 gates kept): 22 gaps <= 0.0185 (solver resolution 1e-4, raw 1e-6), every gear group
  reaction > 0, nose share 0.32-0.41 N with W = kit mass x g (N_MASS_G, default 638.71 g, INFO basis).
usage: n14_ts_int.py RUN3_DIR OUT_DIR"""
import os, sys, math, json
from pathlib import Path
R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
SRC = R / "n14/gear/s1/src/g1/r9/c/t_stance_r9c.py"
GD = R / "n12/gear/e1/seat"
RUN3 = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]).resolve()
s = SRC.read_text()
k1 = "for d in D.values(): LAY.update(d[\"layers\"])\n"; assert s.count(k1) == 1
s = s.replace(k1, k1 + '''
_D3 = pickle.loads((Path(%r) / "deposits.pkl").read_bytes())["G1A"]["layers"]
_TN = ["%%s-bogie-%%s" %% (g, h) for g in ("WR", "WL", "BR", "BL") for h in "AB"] + ["N-wheel-L", "N-wheel-R"]
for _n in _TN:
    assert set(_D3[_n]) == set(LAY[_n]), _n
    LAY[_n] = _D3[_n]
GG = json.loads((Path(%r) / "pivot/g1-gates.json").read_text())
''' % (str(RUN3), str(RUN3)))
k2 = "GG = json.loads((GD / \"g1-gates.json\").read_text())\n"; assert s.count(k2) == 1
s = s.replace(k2, "")     # GG now from run3 pivot12 (set above)
k3 = "assert len(STOP) == 4, STOP\n"; assert s.count(k3) == 1
s = s.replace(k3, k3 + '''
import os, math
STOP.update(WR=18.62, WL=18.59, BR=12.13, BL=12.08)
_dz = [float(v) for v in os.environ.get("N14_DZ", "0.020,0.020,0,0").split(",")]
_rl = [float(v) for v in os.environ.get("N14_ROLL", "0,0").split(",")]
_AXY = dict(W=31.14, B=13.060); _FOOT = dict(W=6.349, B=6.322)
for _t, _d in TY.items():
    _g = _d["gear"]
    if _g == "N":
        _p = _d["pts"].copy(); _p[:, 0] += 0.15; _p[:, 2] -= %s; _d["pts"] = _p; _d["x"] = 24.85; continue  # B1: N14 nose deposited stack length vs CAD (+ = longer)
    _i = ("WR", "WL", "BR", "BL").index(_g); _p = _d["pts"].copy(); _p[:, 2] += _dz[_i]
    if _g[0] == "B" and _rl[_i - 2] != 0.0:
        _sg = 1 if _g[1] == "R" else -1; _a = math.radians(_rl[_i - 2]); _c, _s = math.cos(_a), math.sin(_a)
        _y0, _z0 = _sg * _AXY["B"], _FOOT["B"]; _dy, _dzz = _p[:, 1] - _y0, _p[:, 2] - _z0
        _p[:, 1] = _y0 + _dy * _c - _dzz * _s; _p[:, 2] = _z0 + _dy * _s + _dzz * _c
    _d["pts"] = _p
log("INFO N14 int wrapper: tyres from %s G1A deposits; STOP %%s; axle dz %%s; B glued roll %%s; nose X 24.85, nose tyre min Z %%.4f" %% (
    STOP, _dz, _rl, min(TY[n]["pts"][:, 2].min() for n in ("N-wheel-L", "N-wheel-R"))))
''' % (float(os.environ.get('N14_NDZ', '0')), RUN3.name))
# nose support station 24.70 -> 24.85 (N14 axle), solver otherwise unchanged
s = s.replace('sup["N"] = dict(a=0.0, H=-nz, why="fixed", x=24.70, y=0.0)', 'sup["N"] = dict(a=0.0, H=-nz, why="fixed", x=24.85, y=0.0)')
s = s.replace("ph * float(np.median(TY[n][\"pts\"][:, 1])) + TY[n][\"pts\"][:, 2].min()", "ph * float(np.median(TY[n][\"pts\"][:, 1])) + TY[n][\"pts\"][:, 2].min()")
# B1 (N14-lead-final-verdict): W oleo free to slide. The W support stays unilateral at its compressed stop in the LP (the lower
# can only push the airframe up from the stop); if the solved W pin gap > 0 the W lower slides down by that gap (<= travel 2.98,
# its weight beats friction: G-EXTEND W T3 5.624 >= 1) with the bogie at its settled alpha (two contacts bracketing the pin),
# instead of being held at the stop and released about the pin. N14_WLOCK=1 restores the frozen rigid behaviour (control).
_k4 = '        if gap[k] > 1e-6 and not (lock and k == "WR"):\n'
assert s.count(_k4) == 1
if os.environ.get("N14_WLOCK", "0") != "1":
    s = s.replace(_k4, '''        if gap[k] > 1e-6 and k[0] == "W" and not (lock and k == "WR"):
            s["slide"] = gap[k]; hp -= gap[k]; s["why"] += "; W lower slid %.6f (<= 2.98)" % gap[k]
            SLIDE[k] = gap[k]
        elif gap[k] > 1e-6 and not (lock and k == "WR"):
''')
s = s.replace("LINES = []; BAD = []\n", "LINES = []; BAD = []; SLIDE = {}\n", 1)
# Q2 add-on: evaluated after the N12 body (stance() results are in the json the code writes)
sys.argv = [str(SRC), str(GD), str(OUT)]
g = {"__name__": "__main__", "__file__": str(SRC)}
try:
    exec(compile(s, str(SRC), "exec"), g)
except SystemExit:
    pass
MASS = float(os.environ.get("N_MASS_G", "638.71")); WN = MASS * 9.80665e-3
lines = []; bad = []
for x in (161.797, 166.775):
    g["SLIDE"].clear()
    d = g["stance"](x, label="q2")
    gaps = {t: v[0] for t, v in d["tyre_gap"].items()}
    gmax = max(gaps.values()); gmin = min(gaps.values())
    wg = max(v for t, v in gaps.items() if t[0] == "W"); sl = dict(g["SLIDE"])
    okb = round(gmax, 4) <= 0.020 and abs(d["pitch_deg"]) <= 0.05 and abs(d["roll_deg"]) <= 0.01 and round(wg, 4) <= 0.020 \
        and all(v <= 0.10 for v in sl.values())
    lines.append("GATE B1-T-STANCE X_CG %.3f %s: 22 tyres max %.6f min %.6f (<= 0.020); pitch %+.4f (<= 0.05) roll %+.4f (<= 0.01); W tyres max %.6f; "
                 "W lower slide %s (<= 0.10; weight/friction G-EXTEND W T3 5.624 >= 1); W lock %s" % (
        x, "PASS" if okb else "FAIL", gmax, gmin, d["pitch_deg"], d["roll_deg"], wg, {k: round(v, 6) for k, v in sl.items()},
        os.environ.get("N14_WLOCK", "0")))
    bad += [] if okb else ["B1"]
    ok1 = round(gmax, 4) <= 0.0185
    ls = d["load_split"]
    ok2 = all(ls.get(k, 0.0) > 0 for k in ("WR", "WL", "BR", "BL", "N"))
    wgrp = {"W": ls.get("WR", 0) + ls.get("WL", 0), "B": ls.get("BR", 0) + ls.get("BL", 0), "N": ls.get("N", 0)}
    nN = ls.get("N", 0) * WN
    ok3 = 0.32 <= nN <= 0.41
    lines.append("GATE Q2-T-STANCE-GAPS X_CG %.3f %s: 22 tyres max %.6f min %.6f (<= 0.0185 at 1e-4) pitch %+.4f roll %+.4f" % (
        x, "PASS" if ok1 else "FAIL", gmax, gmin, d["pitch_deg"], d["roll_deg"]))
    lines.append("GATE Q2-REACTION X_CG %.3f %s: LP load split %s (every gear group > 0); groups W %.4f B %.4f N %.4f" % (
        x, "PASS" if ok2 else "FAIL", {k: round(v, 4) for k, v in ls.items()}, wgrp["W"], wgrp["B"], wgrp["N"]))
    lines.append("GATE Q2-NOSE-SHARE X_CG %.3f %s: nose %.2f%% x W %.3f N (kit %.2f g, INFO basis) = %.3f N (0.32-0.41)" % (
        x, "PASS" if ok3 else "FAIL", 100 * ls.get("N", 0), WN, MASS, nN))
    lines.append("INFO Q2 tyre gaps X_CG %.3f: %s" % (x, "; ".join("%s %.6f" % (t, v) for t, v in sorted(gaps.items()))))
    bad += [n for n, o in (("gaps", ok1), ("reaction", ok2), ("share", ok3)) if not o]
for l in lines: print(l, flush=True)
(OUT / "q2-lines.txt").write_text("\n".join(lines) + "\n")
print("Q2 SUMMARY fails %s" % bad)
