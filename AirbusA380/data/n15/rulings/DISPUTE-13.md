# DISPUTE-13: R4 (W side-stay crotch web) ladder exhausted, A12 FAIL on R4 to the owner (A9.5)

Builder, 1 Jan 2027, under Amendment 9 (R4 fallback "zw0 10.14 … Then stop: owner"; A9.5 "an exhausted ladder puts that
item to the owner as A12 FAIL, with the item's run_b form as the alternative").
Evidence: `gear/run6/run_c/a9-cad.log` (zw0 10.34) and `gear/run6/run_c1014/a9-cad.log` (zw0 10.14), reader
`scripts/n15/a9_cad.py` (sha256 84f37fe9…). Build args are in `gear/run6/run_c.args` and `gear/run6/run_c1014.args`; the
two builds differ only in `--stay-web-z0`. Both pass A9-IDENT (B + stocks 18/18 sha = run_b; C-A9-IDENT NEGATIVE CONTROL OK).

## The question

**Which W stay-crotch form does the owner take for G1: (1) the R4 web at zw0 10.14 (last rung, G-WEB-R4 FAIL, 0.056 mm²
down-facing per sliver), or (2) the run_b form without a web (the R4 F12 findings stand: THIN 0.052–0.058 at print 12.74,
ENGRAVE 0.017 × 2, inter-island air 0.10–0.43 on 12.86–13.22 that fuses into a blob)?** Or does a lead rule a third rung
(zw0 10.04, predicted 0.0428; 9.94, predicted 0.0317), which A9.5 does not allow me to build?

## Numbers (G-WEB-R4: exposed down-facing area of the web's bottom face, ≤ 0.05 mm² per side)

| zw0 (body) | print z | slivers per W unit | each sliver (mm²) | per unit total | WR = WL | gate |
|---|---|---|---|---|---|---|
| 10.34 (ruled) | 12.14 | 2 (fore and aft of the rod) | 0.0903 | 0.1806 | yes (mirror) | FAIL |
| 10.14 (fallback) | 11.94 | 2 | 0.0560 / 0.0559 | 0.1119 | yes | FAIL |
| 10.04 (predicted, not built) | 11.84 | 2 | 0.0428 | 0.0856 | – | PASS only if "per side" = per sliver |
| 9.94 (predicted, not built) | 11.74 | 2 | 0.0317 | 0.0634 | – | PASS only if "per side" = per sliver |

- Sliver bounds at 10.14 (WR, print frame u, v): u −3.042..−2.517 and −1.683..−1.191, |v| 0.465–1.448. They are the two
  crescents of the hull bottom outside both the strut disc (r 1.05) and the rod's cut ellipse (r 0.525, lean 42.92°, za
  body 9.053). A shapely model of exactly that section reproduces 0.0903 at 10.34 and predicts 0.056 at 10.14; the mesh
  read gives 0.0560, so the predicted values for 10.04 and 9.94 are on the same model.
- Either reading of "per side" fails at both built rungs: per sliver 0.0560 > 0.05, per unit 0.1119 > 0.05.
- The base (run_b, no web) has no down-facing patch at either z (INFO lines in both logs). C-WEB-R4 (a 0.30 × 0.30 pad on
  run_b WR white 1.50 from the strut axis) reads 0.09 mm² → NEGATIVE CONTROL OK.

## What I do meanwhile (no threshold change, no reader change)

- lay_c is built from `gear/run6/run_c1014` (R1 −3.80, R2 hull lx 1.85, R3 u 0.85, R4 zw0 10.14), the last rung of every
  ladder that has been stepped. If the owner takes (2), the W white files revert to run_b's web-free form; that changes
  only `print/W{R,L}__white.stl` (R1 lives on the truck alloy) and needs one G1 + PJ-A15 re-slice and the G1 gates again.
- G-WEB-R4 stays FAIL in REPORT.md and gates.log; A12 is FAIL on R4 until the owner decides.

## Status (1 Jan 2027, 01:30)

Superseded by Amendment 10 (rulings/N15-lead-final.md lines 1965-2031): per crescent, final zw0 9.94 (gear/run6/run_c994).
The "meanwhile" lay_c from run_c1014 was never sliced and has been deleted; the 10.04 and duplicate 9.94 CAD-only
prep builds (run_c1004, run_c0994) were deleted too (run_c0994 was sha-identical 38/38 to run_c994).
