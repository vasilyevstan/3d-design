# DISPUTE-10: G1 G-CATCH (A3.4) at course z 1.76, the beam-end corner over the stock

Builder, 31 Dec 2026, after Amendment 6. Evidence: `gear/run5/lay_a3/catch-A5.log` (reader `catch_a5.py`), the diagnostic
`gear/run5/diag_catch_a6/diag.py` and `diag.out`, and the G1 stream `gear/run5/lay_a3/G1/G1.gcode.3mf`. There is no geometry
change, no re-slice and no reader change in this file.

## The question

A3.4 requires 100 % of the unbacked samples of course 1.76 to be caught: centreline ≤ 0.25 of a deposited stock top-course
road, gap ≤ 0.245. Any sample that is not caught goes to A3.5 rule 1. Here a short run of the beam's aft-end wall is
not caught: it lies 0.251–0.300 from the nearest stock top-course centreline. Its bead overlaps the stock top bead by
0.112–0.129, so it bites by the F8 measure, but it has no foot on the prior course, because the prior deposit is
0.70–1.53 away. **Which of these does the lead rule?**

- **(a) Reader datum.** A sample counts as caught when it bites the stock top-course bead by the F8 measure,
  (w + w_stock)/2 − centreline distance ≥ 0.030, at the same gap of 0.24 or less. This replaces centreline ≤ 0.25 on this
  course only. Both A3.4 controls stay as they are.
- **(b) Geometry.** Shorten the stock's aft end by 0.06: W 3.35 → 3.29 and B 7.60 → 7.54. This moves the stock outer-wall
  road from 3.140 / 7.390 to about 3.08 / 7.33, which is 0.218–0.242 from the run. It needs a G1 re-slice and every G1
  gear gate again: G-STOCK, G-CATCH, rule 1, G-SAG, G-COMP and the rest. The stock still overhangs the beam end by 0.24,
  down from 0.30.
- **(c)** The FAIL stands, disclosed, and G1 is not accepted.

## Numbers

| Unit | Uncaught run (course 1.76, role Overhang wall, closed chain) | Length | Centreline to stock road | Outside the deposited stock footprint | Bite on the stock top bead | Prior-course deposit (z 1.64) | Rule 1 |
|---|---|---|---|---|---|---|---|
| WR | (2.862, −1.187) → (2.838, −1.360), 36 samples | 0.180 | 0.251–0.295 | 0.084 | 0.124–0.168 | 0.696–0.869 away | span 26.178, feet (0.0, 0.0): FAIL |
| WL | none | 0 | | | | | PASS, 15277 of 15277 caught |
| BR | (7.090, −0.980) → (7.090, −1.355), 76 samples | 0.380 | 0.252–0.300 | 0.094 | 0.112–0.160 | 1.151–1.526 away | span 43.200, feet (0.0, 0.0): FAIL |
| BL | same as BR (mirror read) | 0.380 | 0.252–0.300 | 0.094 | 0.112–0.160 | 1.151–1.526 away | FAIL |

- **Caught fractions.** WR 15239 of 15275 (99.76 %); BR 30291 of 30367 (99.75 %); BL 30293 of 30369 (99.75 %).
  Catch gap 0.24 (course bottom 1.64 − stock top 1.40).
- **Where the gap is.** The stock top course (z 1.40) has a corner void between two sets of roads:
  - its outer-wall road at x 3.140 (W) / 7.390 (B), running from y 0 to −1.61 (w 0.412);
  - the ends of its diagonal Top-surface roads, at x 2.923 / 7.173 and y −0.770 / −0.541 → −1.393 (w 0.412).

  The beam's aft-end wall of course 1.76 runs at x 2.84–2.86 (W) / 7.09 (B), which is the beam end 3.05 / 7.30 minus half
  a bead. That puts it 0.29–0.30 inside the stock outer-wall road and over this void. Both neighbours of the run are caught.
- **Why rule 1 cannot apply.** A3.4 says "anchoring cannot apply because the whole course is over the catch". The chain is
  a closed loop with no real foot, so the closed branch of rule 1 reports the whole loop span with feet (0, 0).
- **Controls (A3.4, unchanged).** Both fail as required:
  - C-stock_short: WR uncaught 7.065 and BR 6.620;
  - C-stock130: gap 0.36, so nothing is caught.
- **Physical.** On 0.18 / 0.38 mm of the beam's aft-end wall, the underside bead may sag up to 0.24 into the stock's corner
  void. That face is at the beam end, faces the ground and is hidden on the stand, the same class as A3.4's disclosed
  "up to 0.24 of roughness on the beam and strap underside".

## Same lead round, second item: the F9 control C-NB-Z0.56 is BROKEN as written

F9 (ruling line 384) reads: "The same planted run at Z 0.56 is not eligible (G-MOUTH fails)."

- **As written.** The control plants a 2.0 Outer-wall road at Z 0.56, plate (27.50, 38.87), 3.53 from any prior road.
  It PASSES, so the control is BROKEN, because the G-MOUTH sag reader (the N12 reader, args `.46 .006 0 -1 0 0 0 1 1`,
  courses ≤ 0.68) reads runs ≥ 4.0 only. The 2.0 road is never examined: FAIL rows on the planted road 0, all FAIL rows 9.
- **With a 6.0 road.** The same plant (plate (23.50, 38.87)) fails as required: 1 FAIL row (0.56, [26.5, 38.873], Outer,
  6.0); all FAIL rows 10. Source: `kit/paths-a380-z056.log`.
- **Question.** Do you accept the L6.0 plant as C-NB-Z0.56, as long enough for the unchanged G-MOUTH reader? The other
  option is to rule that G-MOUTH must read 2.0 runs at Z 0.56, which would be a change to F8's reader.

## Not in this file

The F12 audit (A12) on the G1 STLs reads FAIL: THIN 44, ENGRAVE 415, CHEEK 1.560. It is being classified now:
- reader false positives against F1-ruled geometry (the cheek-to-tyre air 0.23 bridged by the stub axles; the CHEEK probe
  through the stub axle);
- N12-frozen upper-leg geometry;
- N15-new items. Among these is the W over-travel land, 0.29–0.45 thick in u at z 5.43–6.37, where the stop bears.

If real items remain, they go to DISPUTE-11.
