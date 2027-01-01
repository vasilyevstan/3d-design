# DISPUTE-16: slice-1 G-FINISH FAIL on classes the A13.1 construction does not reach, plus G-CRADLE (1) clause 1

From: aircraft-builder, 2027-01-01 04:45. Basis: Amendment 14, A14.5 (3) and A14.6; A13.7 fallback (e).
Slice count: 1 of 3 used (slice 1 stands, A14.5 (1)). Fallback (b) is not taken (A14.5 (3): it reaches 4.45 mm² only).

## Question (one)

Slice 1 (P1F `p1f/a13-slice/fore.gcode.3mf`, G-code 4d9b2909…) fails G-FINISH (1)–(4), and it fails G-CRADLE (1) through
clause 1. Each residue is in a class the written A13.1 construction does not reach, or at a reader quantum. Which A15
change should slice 2 use? A14.5 (2) would make it a specification-correction slice that does not count.
- **(A) Ω floor.** S ≥ 0.44 becomes S ≥ 0.385. This covers the keel S-band failures: (1) 18.07 and (3) 16 of 43.
- **(B) Ω X bounds for chin and rear.** The chin residue is at X 11.9–44.9; the A45 cap is 15 and N45 is 110 against 15.
  The rear residue is at X 232.1–263.5; A45 is 29.46 against 15 and N45 is 62 + 14 against 34. The options are to extend
  Ω in X (the builder has not computed it), or to scope (2)/(3) to Ω's X range.
- **(C) G-FINISH (4).** Every off cell is one 0.080 raster pixel (0.0064 mm²) on a cell under 0.75 mm², at Z ≥ 23.24, far
  above the cradle (print Z ≤ 5.00).
- **(D) G-CRADLE (1) clause 1.** Stop rule 12 bars any change to the reading. As written, is (1) a disclosed FAIL? Or is
  this an A14.5 (2) specification inconsistency, with a construction change that you name?

## Measured G-FINISH, slice 1

Source: `finish/a13-s1/g-finish.json` (reader VP venv, recalibrated: `finish/cal-c994-vp/calib.log` CALIBRATION PASS).
Localisation: `finish/diag/where-a13.txt`, `where-c994.txt`, `d16_tables.txt`.

| Row | Result |
|---|---|
| (1) | FAIL. keel 18.07 (≤ 10). chin 7.34, fore 1.18, rear 9.91, cheeks 2.78, sides 0.00 |
| (2) | FAIL. chin 48.40/15.00, rear 31.59/15.00; fore 5.14/15.25 and keel 25.18/30.27 pass |
| (3) | FAIL. chin 110/15, keel 43/40, rear 76/34; fore 12/18 passes |
| (4) | FAIL. 10 of 770 cells off, worst 4.000 % |
| (5) | PASS |

### Per failing row and class: A45 (mm²), N45 (runs) and longest whole-bead air

| Region | Class | (2) A45 | (3) N45 | (1) longest whole-bead air in class |
|---|---|---|---|---|
| chin | outside X 45–232 | 48.32 | 110 | 7.34 (Z 3.68, Overhang wall, body X 35.8–43.0, Y 2.0–3.6). Longest N45 run 5.19 at (20.0, ±2.4), Z 9.08 |
| chin | inside Ω | 0.08 | 0 | — |
| rear | outside X 45–232 | 29.46 | 62 | 9.91 (Z 3.44, Overhang wall, body X 232.2–237.5). Longest N45 run 4.80 at (237.2, 0.1), Z 3.44 |
| rear | inside Ω | 2.13 | 14 | longest N45 run 0.28 |
| keel | S band 0.34–0.44 | 16.54 | 16 | **18.07** (below). Longest N45 run 4.84 at (137.3, 3.2), Z 0.56 |
| keel | inside Ω | 8.40 | 24 | longest N45 run 0.28 |
| keel | within 1.0 of Ω edge | 0.05 | — | — |
| keel | S ≥ 0.44, excluded by slope/opening | 0.18 | — | — |
| keel | other (stand socket, X 166.8, Z 11.0) | — | 3 | 0.28 |
| fore | inside Ω | 0.88 | 8 | 1.18 (Z 4.04, Outer wall, X 110.5–111.7, Y 18.3) |
| fore | S ≥ 0.44, excluded by slope/opening | 4.27 | 4 | 0.86 |

- The class sums match the gate. chin is 48.40 and rear 31.59. keel N45 is 16 + 24 + 3 = 43, and rear N45 is 62 + 14 = 76.
- The cradle works inside Ω. From c994 to A13:

  | Region | A45 (mm²) | N45 (runs) |
  |---|---|---|
  | keel | 285.9 → 8.4 | 392 → 24 |
  | fore | 147.98 → 0.88 | 185 → 8 |
  | rear | 103.79 → 2.13 | 291 → 14 |
  | chin | 15.88 → 0.08 | 42 → 0 |

- Outside Ω the residue is unchanged from c994: chin 45.2 → 48.32, rear 28.67 → 29.46, keel S band 16.54 → 16.54.

### The keel (1) 18.07 run

- Course 4: top Z 0.56, bottom 0.44. Overhang wall, G-code lines 43527–43537, chain 43501–43537.
- The whole-bead air is 18.07 (axis air 32.18). Along the whole-bead-air stretch, body (143.22, 4.27) → (161.26, 5.25):

| line | body X | body Y | S | slope ° |
|---|---|---|---|---|
| 43533 | 144.62 | 4.43 | 0.420 | 7.1 |
| 43534 | 147.33 | 4.67 | 0.411 | 7.3 |
| 43535 | 150.05 | 4.84 | 0.413 | 7.6 |
| 43535 | 152.31 | 4.94 | 0.411 | 7.7 |
| 43536 | 154.58 | 5.04 | 0.411 | 7.8 |
| 43536 | 156.78 | 5.11 | 0.408 | 7.8 |
| 43536 | 158.97 | 5.18 | 0.412 | 7.9 |
| 43536 | 161.16 | 5.25 | 0.409 | 8.0 |

- All 16 samples at 1.0 mm lie in the band: S 0.407–0.420, p50 0.411. 0 of 16 reach the A13.1 floor 0.44.
- The mirror side of the same loop (lines 43501–43508, Y −5.4 to −3.7) reads S 0.407–0.431. The loop is U-shaped around
  X 130.4 (S 0.478 at the keel), so only its two legs are in the band.
- The straight chord between the stretch ends samples S 0.384–0.417. The bead centreline is the true value.
- Lead's preliminary read (A14.5): for 0.38 < S < 0.44 the aircraft starts at course 4 (bottom 0.44), and the course-1
  cradle (top 0.20) gives exactly 0.24. Every sample above is in (0.38, 0.44).
- Proposal (A): smin = 0.385, one 0.005 step clear of the 0.38 plane. The band area is 73.2 mm².
- In c994 the band runs were short (longest 0.12) because tree support backed them. The A13 cradle part removed that
  support. That is why this class fails only now.

### The (4) cells, absolute areas

Areas are in mm². The diff is A13 − c994.

| Region | Course top Z | A13 | c994 | Diff | % |
|---|---|---|---|---|---|
| Fore barrel belly | 23.36 | 0.2050 | 0.1980 | +0.0070 | 3.226 |
| Fore barrel belly | 23.48 | 0.1540 | 0.1600 | −0.0060 | 4.000 |
| Fore barrel belly | 23.60 | 0.3010 | 0.3070 | −0.0060 | 2.083 |
| Fore barrel belly | 23.72 | 0.2690 | 0.2620 | +0.0070 | 2.439 |
| Rear fore-body belly | 23.24 | 0.7360 | 0.7420 | −0.0060 | 0.862 |
| Rear fore-body belly | 23.36 | 0.6720 | 0.6660 | +0.0060 | 0.962 |
| Rear fore-body belly | 23.48 | 0.5700 | 0.5760 | −0.0060 | 1.111 |
| Rear fore-body belly | 23.84 | 0.4800 | 0.4740 | +0.0060 | 1.351 |
| Rear fore-body belly | 23.96 | 0.7040 | 0.6980 | +0.0060 | 0.917 |
| Rear fore-body belly | 24.08 | 0.5570 | 0.5630 | −0.0060 | 1.136 |

- Every difference is ±1 raster pixel of the 0.080 read (0.08² = 0.0064 mm²).
- ±0.5 % is below one pixel on any cell under 1.28 mm². 160 of the 770 cells are under 1 mm².
- The total c994 first-deposition footprint is 9597.06 mm².
- Cause: a seam/start-point shift in the re-slice. Hausdorff is 0.0608 at Z 23.48; E totals are identical; union lengths
  are equal (47.748). The cells are at Z ≥ 23.24, above the cradle, which ends at print Z 5.00.
- Stop rule 11 bars a reader change, so this needs your ruling.

## Measured G-CRADLE (1), slice 1 (A14.3 reading, final under stop rule 12)

Sources: `finish/cradle/a14/s1.json/.log`, reader `scripts/n15/cradle_gate.py` sha cd1aeb5c…

- The reading is at the 0.10 centreline sample. There are 101818 first-deposition samples over the cradle.
- **Clause 2 (no cradle top in (bottom − 0.235, bottom]):** 0, checked exactly at every sample. This agrees with A14.3.
- **Clause 1 (highest cradle top below = bottom − 0.24 ± 0.005): 2588 samples off.** By gap: 0.36 ×2569, 0.48 ×17,
  0.60 ×1, 0.72 ×1. → **(1) FAIL as written.**
- **Independent check** (`finish/cradle/a14/verify_c1.py` / `verify_c1.txt`). It re-reads every off sample with the
  lead's own `rulings/a13/finish_a13.parse` and `body`, and the A13.3 cradle classification (every 0.05 sample in
  C[k] ⊕ 0.25).
  - It reproduces 2357 of 2588: first deposition, and the highest cradle capsule under the centreline is j−4 (0.36) or j−5.
  - Of the rest, 148 read 0.24 (a capsule-edge width difference), 106 have a permanent bead below under that parse, and 3
    have no cradle below.
  - So the failing population is 2357–2588.

| Class (2357 confirmed) | n | Roles | Regions | Slope p50 | Measure |
|---|---|---|---|---|---|
| Centreline inside CAD section j−3; misses the deposited j−3 capsule (slicer inset) | 1412 | Outer wall 1217, Overhang wall 166 | fore 551, keel 513, rear 271, chin 77 | 24.8° | CAD inset p50 0.039; capsule-edge miss p50 0.021, p95 0.101, max 0.117 |
| Centreline outside CAD section j−3 by < 0.2 (contour itself) | 674 | Outer wall 608 | fore 266, keel 256, rear 138, chin 14 | 25.0° | — |
| Outside section j−3 by ≥ 0.2 | 271 | Outer wall 164, Internal solid infill 64, Bridge 43 | keel 121, fore 91 | 25.1° | Z 2.72/2.96 mostly |

- Slope at the confirmed samples: 1873 of 2357 are at 24–25.5°.
- Geometry: a course-j outer-wall centreline sits w/2 = 0.21 inside its contour. At 25° the 0.12 contour spacing is
  0.257 in plan, so the written construction leaves about 0.047 of margin. The slicer's cradle-wall inset (CAD to capsule
  edge, about 0.04–0.06) uses it up.
- Physically: at these samples the bead centre is 0.36 above the cradle, and the outer half of the bead overhangs the j−3
  top at 0.24.
- The lead's A14.0.6/A14.3 measurement checked clause 2 (j−1/j−2) only. Clause 1 was not measured there.
- **Smallest construction change I see:** grow every cradle course section outwards in plan by the capsule-edge p95 miss,
  0.10. This is an estimate, not built. It would lower the G-CRADLE (2) minimum edge air of 0.388 (z 4.28, cradle row
  278147) by up to 0.10, to about 0.29 < 0.30. So (1) clause 1 and (2) appear to conflict at 24–25° under A13.1.
- I have not built or sliced it. That needs your ruling.

### Controls (A14.3 and A13.2, on slice 1, the new reader)

| Control | Result |
|---|---|
| C-CRADLE-UNDER | NEGATIVE CONTROL OK: (1) clause 2, 75 sites (baseline 0); (2) also fails, 0.132. Site rows 10 on course 25 top 3.08; line 336675 at Z 3.32, Outer wall |
| C-FIN-GAP12 | NEGATIVE CONTROL OK: (1) clause 1 at gap 0.12, 86484 samples (baseline 0) |
| C-FIN-GAP36 | NEGATIVE CONTROL OK: (1) clause 1 at gap 0.36, 58214 ≥ 10× the baseline 2569 |
| C-CRADLE-LAT | NEGATIVE CONTROL OK: (2) −0.012 |
| C-CRADLE-TRAP | NEGATIVE CONTROL OK: (3) 10 traps |
| C-CRADLE-T1 | NEGATIVE CONTROL OK: (4) tools [0, 1] |

- (2)–(4) on slice 1: PASS. (2) minimum edge air is 0.388, (3) has 0 traps, (4) tools are [0] with 191 changes.
- (5a)–(5c) per A14.2: PASS (`finish/cradle/a14/shape.log`).
  - (5a): 1 component, 3458.18 mm².
  - (5b): max 0.0031 at k29.
  - (5c): J_max 5, worst J 5. The J table equals the lead's.
  - Controls: C-CRADLE-FIN (5c) J 20, C-CRADLE-SPECK (5a) 2.25 mm², and C-CRADLE-OVH (5b) 62.9951 all FAIL as required.
- A14.3 abutment INFO, per permanent road against cradle j−1/j−2: n 1912, p50 0.0065, p95 0.0930, p99 0.1191, max 0.1618
  (z 4.52, line 447705, Outer wall, rear (223.13, 12.68)). Counts: > 0.05 176, > 0.10 78, ≥ w/2 0, centreline over 0.
  - The lead's read is n 3553 and max 0.1657. The lead counts parsed G-code segments, and I count road-table roads.
    Same site, same p99.

## Reader deviations (disclosed)

- **G-CRADLE (1) population.** I read it as first deposition: no permanent capsule contains the point between it and the
  cradle. Read literally, every upper course over the cradle would fail, because the cradle is far below. INFO: the literal
  population holds 2,259,324 model-backed samples. Clause 2 is checked at every sample without that restriction.
- **Finish readers.** The PYA venv was deleted externally, so they run under the VP venv (py3.9, numpy 2.0.2, scipy
  1.13.1, shapely 2.0.7, trimesh 4.12.2).
  - `finish/cal-c994-vp/calib.log` reads CALIBRATION PASS, every row within 0.01.
  - `baselines-z056.json` is byte-identical.
