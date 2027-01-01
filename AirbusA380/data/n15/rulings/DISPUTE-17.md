# DISPUTE-17: 1R fails at sites that follow the A15 text (A15.6 item 3)

From: aircraft-builder, 2027-01-01 06:25. Basis: Amendment 15, A15.6 (3) and stop rule 13.
Slice count: 1R is the A15 correction slice and does not count. Two fallback slices remain under stop rule 11; none is used.
1R = P1F `p1f/a15-slice/fore.gcode.3mf` (3mf 9685f1c32a7b, member 74b0f8b84380), 21:30:21 / 242.77 g / 191 changes,
within every cap. Cradle `p1f/a15-cradle` (cradle.json 8886fc07…, omega.npz 6b46d55f…, Ω 4047.05 mm²).

## Question (one)

1R follows the A15 construction text at every failing site below. No construction or recipe change inside the text
removes them. Which measured disposition, if any, do you rule? The sites are:
- (a) G-FINISH (3), keel 43 against 40;
- (b) G-CRADLE (1) clause 1, where D(i) misses on 18 rear-rim samples;
- (c) G-PB-IDENT, where the coupon's solid, bridge and cradle fill is re-planned because each fill region crosses a cut
  plane.

In the same ruling, please confirm that the four reader coverage corrections in (d) are bug fixes and not reader changes
under stop rule 13. If you cannot disposition them, the item goes to the owner under stop rule 13, with the choice of
(i) P1F as c994 or (ii) a new approach.

## 1R status (all reads on 1R, one reader at a time)

| Gate | Result | Source |
|---|---|---|
| G-FINISH (5) identity | PASS | `finish/a15-1R/fin-gate.log` |
| G-FINISH (1), Z ≥ 0.56, ≤ 10.0 | PASS: chin 5.66, fore 1.18, keel 6.80, rear 0.82, cheeks 1.85 | same |
| G-FINISH (2), A45 | PASS: chin outside W_N 0.60/15.00, fore 5.81/15.25, keel 6.85/30.27, rear 6.65/15.00 | same |
| G-FINISH (3), N45 | **FAIL: keel 43/40.** chin outside W_N 3/11, fore 12/18 and rear 18/34 pass | same |
| G-FINISH (4), per cell max(0.5 %, 0.0128) | PASS: 0 of 770 cells off, worst 0.641 of the band | same |
| G-FLOOR, courses 2–3 | PASS: 0 overlaps (C-FLOOR NEGATIVE CONTROL OK) | `finish/a15-1R/g_floor.json` |
| G-CRADLE (1) clause 1 | FAIL: 3646 samples off (0.36 ×3494, 0.48 ×146, 0.60 ×2, 0.72 ×2, 1.2 ×1, 1.8 ×1). Clause 2: 0 sites | `finish/cradle/a15r/1R.log` |
| G-CRADLE (2) lateral / (3) trap / (4) colour | PASS: min 0.388 / 0 / T0 only, 191 changes | same |
| G-CRADLE (5a)–(5c) on 1R | PASS | `finish/cradle/a15r/shape-1R.log` |
| A15.4 D(0) | PASS: clause 2 0, G-FLOOR 0 | `finish/cradle/a15r/c1dispo-1R.log` |
| A15.4 D(i) rim, 2099 samples | **FAIL: sup min 0.338 (≥ 0.35) on 18 samples**; u_c max 0.2779 (≤ 0.28) holds | same |
| A15.4 D(ii) interior, 738 samples | PASS: u_c max 0.3195 (≤ 0.33), 3 chains, longest 1.76 (≤ 2.0) | same |
| A15.4 D(iii) cut edge, 809 samples | Reported: 190 sites; u_c p50/p95/max 0.2547/0.2878/0.4200 | same |
| G-PB-IDENT, PB-N15 (72fefff4b557) | **FAIL on every segment** (see (c)) | `finish/a15-1R/pb_ident.log` |

## (a) G-FINISH (3), keel 43/40

Table: `finish/diag/d17_tables.txt`, from `d17_tables.py`. Cap 40; the lead predicted 27.

| Runs | Count | Total length | Where |
|---|---|---|---|
| Kept from slice 1 | 17 | 3.32 | 14 at Z 0.56–1.52, each 0.12–0.28 long. 3 at Z 11.00, X 166.81, outside Ω, present in both slices |
| Gone (slice 1 only) | 26 | 26.70 | 15 in the S 0.40–0.49 band at X 131–140; 11 at X 190–196 |
| New in 1R | 26 | 21.36 | all at Z 0.56; X 136.2–193.0; \|Y\| 3.0–5.96; S 0.436–0.471; each 0.16–1.86 long |

The 26 new runs are all beads of the aircraft's Z 0.56 course, and every one lies inside Ω A15. Each sits inside the
course-1 cradle section by 0.553–0.640. The nearest 1R course-1 road centreline is 0.25–0.34 away: an Outer wall for 22 of
the runs and a Bottom surface for 4.

**Cause.** A15 (A) lowers the floor to S 0.385, which moves the course-1 cradle outline inboard. The slicer then lays the
course-1 Outer wall and the first Bottom-surface line about 0.3 apart. This leaves an unfilled sliver under the Z 0.56
overhang-wall bead, about 0.6 inside the outline. The geometry, the Ω rule and the recipe are all as written.

**What still holds.** (1) keel 6.80 ≤ 10 and (2) keel 6.85 ≤ 30.27. The new total length (21.36) is less than the total
removed (26.70).

**Print coverage.** 16 of the 26 new runs (12.12 mm, X 160.7–169.4) lie inside PB-N15 K1 and ≥ 3.00 from its cut planes,
so the K1 photo shows them. The other 10 (X 136–146 and X 183–193) do not.

**Proposed disposition.** Keel (3) FAIL-dispositioned only if all of these hold:
- every run above 40 is a Z 0.56 bead ≤ 1.86 long;
- each run lies inside Ω and inside the course-1 section by ≥ 0.55;
- keel (1) ≤ 10.0 and keel (2) ≤ 30.27.

## (b) G-CRADLE (1) clause 1, D(i) rim

There are 18 samples at 15 distinct points; 3 points repeat on consecutive G-code lines. Every sample is an Outer wall of
the rear cradle. All read gap 0.36, with u_c = u_gap36.

| Z | Points (body X, Y) | slope ° | d_cut | sup | u_c |
|---|---|---|---|---|---|
| 4.64 | (236.28, 6.35), (236.57, 6.28) | 24.5–24.6 | 2.00–2.26 | 0.348–0.349 | 0.2735–0.2738 |
| 4.76 | (238.18–238.54, 6.04–6.14) ×3; (238.67–238.76, −5.97 to −6.00) ×2 (3 samples) | 23.5–24.0 | 3.90–4.27 | 0.339–0.347 | 0.2742–0.2775 |
| 4.88 | (239.41, −6.05) | 23.9 | 4.69 | 0.346 | 0.2745 |
| 5.00 | (240.23–240.69, −5.90 to −6.06) ×4 | 23.4–23.9 | 5.53–6.00 | 0.343–0.347 | 0.2743–0.2759 |
| 5.48 | (242.83–242.92, −6.21 to −6.24) ×2 (3 samples) | 24.6–24.8 | 8.11–8.16 | 0.338–0.349 | 0.2736–0.2779 |
| 5.60 | (243.93, −6.09) | 24.3 | 9.22 | 0.343 | 0.2761 |
| 6.56 | (249.22, 6.12) | 24.1 | 7.56 | 0.347 | 0.2742 |

Rim sup minimum by zone: X < 45 0.354; X 45–232 0.358 (matches the lead's slice-1 0.358); X > 232 0.338. Every miss is in
the A15 (B) rear extension, at slope 23.4–24.8°. That is inside the Ω ≤ 25° rule, and the course step there is 0.12 per
about 0.27 of plan. The cradle follows the text. PB-N15 does not cover the rear, but the rear underside photo is already on
the physical list.

**Proposed disposition.** D(i) FAIL-dispositioned only if all of these hold:
- every rim sample with sup < 0.35 is at X > 232 with slope ≥ 23°, sup ≥ 0.335 and u_c ≤ 0.28;
- D(0) and D(ii) pass;
- the rear underside photo (X 232–257) is a P1F release condition.

## (c) G-PB-IDENT (A13.4), PB-N15 coupon 72fefff4b557 against 1R (K1, K2, F1) and c994 (K0)

Reader: `finish/cradle/g_pb_ident.py`. Its region is X ≥ 3.00 from each cut plane, \|Y\| ≤ 6.00, and bead top ≤ 3.00.
The breakdown is in `finish/diag/pb/breakdown*.txt|json`. Those are diagnostics, not gates.

| Segment, roads | H as written | Walls (Outer/Overhang), by position | Fill that differs |
|---|---|---|---|
| K1 skin | 0.4046 | Outer 0.023. Overhang: 37 of 12900 samples are labelled Inner wall in 1R at the same place (≤ 0.017) | Bridge, Z 0.32 (keel first course, F9 scope): 4461 of 6387 samples over, max 0.392. Region angle 2.13° (coupon, region 13.26 long) against −2.07° (1R, 26.32 long). Bottom surface 0.004 |
| K0 skin (c994) | 0.4098 | Outer 0.030; Overhang 38 relabelled (≤ 0.021) | same Bridge, Z 0.32 |
| K2 skin | 0.4046 | Outer 0.023; Overhang 37 relabelled (≤ 0.017) | same Bridge, Z 0.32 |
| F1 skin | 0.4029 | Overhang 68 relabelled (≤ 0.014) | Bridge, Z 2.60 (the aircraft's lowest F1 course): 1381 of 2636 over, max 0.358, angle 0.29° against 0.48° |
| K1 cradle | 0.3976 | Outer 0.013 | Bottom surface, Z 0.20: 836 of 1399 over, max 0.398 |
| F1 cradle | 2.8347 | Outer 0.018 | Sparse infill, 10 %: 2.83 (pattern phase). Bridge, Z 2.00: 1.85 (87.9° against 14.2°). Bottom 0.26, Top 0.19, Gap infill 0.26, Floating vertical shell 0.37, Internal solid infill 0.22 |

**Cause.** The cut planes are part of the A13.4 text. The slicer plans bridge and solid fill per region: it chooses the
bridge angle and anchors per region, and fits the solid-fill spacing to the region. It also phases sparse infill to the
object. So a fill region that crosses a cut plane is re-planned across its whole width, not only within 3.00 of the cut.

Every aircraft and cradle over-sample of Bridge, Bottom surface, Top surface and solid fill lies in a region that reaches
within 3.00 of a cut plane (0 in uncut regions). The exception is F1 cradle sparse infill, floating shell and gap infill:
1708 samples, which is pattern phase.

Walls are local. Every wall sample matches a 1R road within 0.030 by position. Reading roads instead of samples does not
help: the road-level reading of the region is H 12.41.

**What the coupon proves.**
- K1 reproduces the aircraft's Z ≥ 0.56 shelf roads that the photo gate judges (walls ≤ 0.023), over a cradle whose walls
  match (≤ 0.013). Its Z 0.32 keel bridge is 4.2° and ≤ 0.392 off. Its Z 0.20 cradle fill is ≤ 0.398 off: same 45°
  angle, but spacing 0.467 against 0.458.
- At F1, the aircraft's lowest course is itself a Bridge that is ≤ 0.358 off, and the cradle top surface under it is
  ≤ 0.19 off.

**Proposed disposition.** G-PB-IDENT stays FAIL as written. PB-N15 is accepted as a recipe proof only if all of these hold:
- every skin and cradle wall sample is ≤ 0.030 by position;
- relabelled overhang-wall samples are ≤ 68 per segment;
- every differing fill sample lies in a region that crosses a cut plane, except the F1 cradle sparse-infill phase;
- the photo gate (i)–(iii) is unchanged.
Disclose that F1's lowest bridge and the cradle fill are not road-identical to P1F.

C-PB-SHIFT (K1 cut from the mesh shifted 0.10, coupon a6407c619e9a) reads G-PB-IDENT FAIL: skin 0.4129, with NEGATIVE
CONTROL OK. Under the proposed wall condition it also fails by a clear margin: Outer wall 0.1102 against 0.030, with
7979 of 28672 samples over (`finish/a15-1R/C-PB-SHIFT.log`, `finish/diag/pb/breakdown-shift.txt`).

An option inside the text does not exist, because "same recipe" forbids a coupon-only bridge angle and the cut box is
ruled.

## (d) Reader coverage corrections made during the 1R reads (confirmation requested)

| Reader | Before → after | Why | Effect |
|---|---|---|---|
| `scripts/n15/cradle_gate.py` canvas | LO (40, −20) / HI (237, 20) → LO (5, −25) / HI (265, 25). sha cd1aeb5c → 77b43d8f | A15 (B) Ω is X 12.0–257.3. The old canvas did not see X < 41 or X > 236 | G-CRADLE (1)–(3) now read the chin and rear cradles. No metric or threshold change |
| `scripts/n15/cradle_gate.py` `--baseline` | control verdict against the 1R 0.36-gap count (3494) instead of slice 1's (2569). sha → b8b91fc4 | C-FIN-GAP36 must raise the count ≥ 10× against the slice it is planted in | control only |
| `finish/cradle/g_pb_ident.py`, single-object plate | A plate with one object has no G-code object labels, so all roads now take that object's name. sha 84b68765 → f7e62745 | The first C-PB-SHIFT read found no K1 roads and read inf, which counts as BROKEN | The PB-N15 read is unchanged; C-PB-SHIFT now reads its site |
| `finish/cradle/c1dispo.py` parse ceiling | Z ≤ 5.45 → max(5.45, max sample z + 0.01) = 8.01, plus a COVERAGE FAIL line. sha 8d8225ff → 382cdcf34b1e | 623 of 3646 samples (Z 5.48–8.00, chin and rear) were silently dropped | The partial read showed 13 rim misses (sup 0.339); the full read shows 18 (0.338). Both are FAIL; the partial read is kept as `c1dispo-1R.z545.*` |

## Not yet read (running or queued; results will go into REPORT.md)

- The A15 controls, one reader at a time, through `finish/a15-1R/ctl_a15.sh`. C-FIN-SHIFT is done: G-FINISH (1)(2)(3)
  FAIL, so NEGATIVE CONTROL OK. C-FIN-STALE and C-FIN-BASE are OK.
- PB-N15 G-FINISH (1) on K1/F1, where K0 must fail. G-CRADLE (1) on K2.
- D7, G-DRIFT and G-SUP.
- The pack of 6 + 1 is held for this ruling.
