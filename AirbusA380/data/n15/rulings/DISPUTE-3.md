# DISPUTE-3: A2.2 G-STRAP and G-EYE after fallbacks 1 and 2 (builder, N15 run4)

## The question

A2.2's written fallbacks are used up. Eye OD +0.06/+0.18 did not help, and neither did the 0.16 process. G-STRAP still
fails on every main unit, and G-EYE fails on W. Both failures come from the slicer's bead layout, not from the
strap or eye wall being too small:
- the lower strap courses get Arachne centre-bead-end voids;
- the W eye crown gets a one-loop course with an empty core.

**Do you allow these two geometry changes, outside the A2.2 list? Or how do you rule instead?**
- **(a)** Strap: eye box half-length in u goes from 0.90 to 1.22. This is the `box(-0.90, 1.66, 0.90, ZP)` term of the
  eye hull in `upright_a380.py::leg2d`.
- **(b)** W eye crown: a bounded trial to remove the one-loop course at z 4.52. The candidates are below; none is tested yet.

All thresholds, the void rule and the M values stay unchanged.

## Evidence (G1; PJ-A15 reads identically where noted)

**Readers and runs**
- Readers:
  - the deposited `paths_gear.py` reader;
  - the light per-course readers `gear/diag3/strap_rows.py` and `eye_wall_light.py`. They use the same logic. On
    e0.06/e0.18 the light eye reader matches the deposited reader to 0.001.
- All variants use `--over -4.0 --drop 1.80 --e-b 0.30 --gland-b -0.40 --bore-w 2.24 --bore-b 2.16`. The 0.12 runs use
  the n12 G1 process (0.12, Arachne, 3 walls, 0.42/0.45, sparse 15 % gyroid).
- Variants:

| Variant | Build | Layout |
|---|---|---|
| e0 | `run3_o4.0` | `gear3_o4.0` |
| e0.06 | `gear/run4/run_e0.06` | `gear/run4/lay_e0.06` |
| e0.18 | `gear/run4/run_e0.18` | `gear/run4/lay_e0.18` |
| 0.16 process (A380_LAYER=0.16, G1 and PJ-A15, first course 0.20) | as above | `gear/run4/lay_e0_l016`, `gear/run4/lay_e0.18_l016` |

### G-STRAP: b_net per course (need ≥ 1.16 on 6 contiguous 0.12 courses, or ≥ 4 contiguous 0.16 courses)

0.12 process (course tops z 1.76 / 1.88 / 2.00 / 2.12 / 2.24 / 2.36):

| Variant | Unit | b_net per course | Contiguous | σ (MPa, < 15) |
|---|---|---|---|---|
| e0 | W | 1.075 1.060 1.037 **1.213 1.272 1.272** | 3 | 27.48 at M 0.720 |
| e0 | B | 1.070 1.022 1.067 **1.183 1.267 1.272** | 3 | 53.45 at M 1.366 |
| e0.06 | W | 0.994 0.992 1.080 **1.233 1.272 1.272** | 3 | 27.03 at M 0.720 |
| e0.06 | B | 1.074 1.050 1.020 **1.205 1.272 1.272** | 3 | 53.04 at M 1.381 |
| e0.18 | W | 1.012 1.066 1.143 **1.269 1.269 1.269** | 3 | 26.27 at M 0.720 |
| e0.18 | B | 1.001 1.017 1.100 **1.249 1.268 1.269** | 3 | 52.25 at M 1.410 |

0.16 process (course tops z 1.80 / 1.96 / 2.12 / 2.28 / 2.44; B M taken as 1.41):

| Variant | Unit | b_net per course | Contiguous | σ (MPa) |
|---|---|---|---|---|
| e0 | W | 1.083 1.084 **1.215 1.272 1.272** | 3 (< 4) | 15.43 |
| e0 | B | 1.076 1.042 **1.187 1.272 1.272** | 3 | 30.94 |
| e0.18 | W | 1.105 1.042 **1.272 1.272 1.272** | 3 | 14.74 (fails the count) |
| e0.18 | B | 1.094 1.070 **1.256 1.272 1.272** | 3 | 29.24 |

PJ-A15 gives the same counts and b_net to within 0.005 (for example e0.18 PJ W 1.271, B 1.249).

**Voids on every failing course**
- Four enclosed voids, symmetric at v ±0.084…0.224 (0.12 process) or ±0.106…0.224 (0.16 process).
- Each is 0.14 × 0.14 (0.12 × 0.12 at 0.16), with inscribed diameter 0.062–0.065 (0.055–0.056 at 0.16). They pass the
  0.10 void rule, but their two chords cut b_net from 1.272 to 0.99–1.14.
- In u they always sit at half − 0.552 … half − 0.412 (0.12) or half − 0.531 … half − 0.412 (0.16), where "half" is the
  deposited section half-length of that course.

| Course (W e0, 0.12) | Section half-length | Void in u | b_net |
|---|---|---|---|
| 1.76 | 0.921 | ±0.369…0.509 | 1.075 |
| 1.88 | 0.996 | ±0.444…0.584 | 1.060 |
| 2.00 | 1.071 | ±0.520…0.659 | 1.037 |
| 2.12 | 1.146 | ±0.595…0.734 | 1.213 |
| 2.24 | 1.222 | ±0.669…0.810 | 1.272 |
| 2.36 | 1.297 | none | 1.272 |

A course passes once its voids leave the 1.30 block (|u| ≤ 0.65), which happens at half ≥ ~1.20. Example: e0.18 W
z 2.12 has half 1.200, voids from 0.648, and b 1.269.

### G-EYE: eye wall net minimum (≥ 0.45) and enclosed voids (≤ 0.10)

| Variant | W wall net | B wall net | W void (u,z) | B void |
|---|---|---|---|---|
| e0 | 0.321 (v −0.58, 196°) | 0.320 (v 0.58, 164°) | 0.119 | 0.000 |
| e0.06 | 0.337 (v −0.58, 188°) | 0.337 (v 0.58, 172°) | 0.119 | 0.000 |
| e0.18 | **0.528** (PJ 0.516) | **0.533** | **0.119 → W fails** | 0.000 → B passes |
| 0.16, e0 (light) | 0.309 | 0.316 | 0.160 | 0.000 |
| 0.16, e0.18 (light) | 0.424 (v 0, 58°) | 0.480 | 0.160 | 0.000 |

e0.12 with the A2.3 rim compensation (`gear/run4/lay_e0.12r`, deposited): W 0.511, B 0.504 (PJ 0.511 / 0.503). So the
smallest OD step that passes the wall is +0.12, and B G-EYE passes there. W still fails on the same 0.119 crown void.
The radial and axial gaps are unchanged
in all variants: W 0.323 / 0.268, B 0.280 / 0.239.

**W crown void (G1 WR, identical in e0, e0.06 and e0.18)**
- Location: course z 4.52 (plane 4.46; bore crown 4.62). The core spans u −1.526…−0.992 and v −0.224…+0.224.
- Size: area 0.239 mm², inscribed 0.448 in XY. In the eye reader's (u,z) section at v 0 it is 0.534 × 0.12, inscribed
  0.119.
- What prints there: the piece (u −1.94…−0.58 × v ±0.637) gets only its outer loop, with centrelines u −1.732…−0.786,
  v ±0.43 and w 0.412. The zone's features at z 4.52 are 22 Outer wall roads and nothing else: no inner wall, no gap
  fill, no infill.
- The OD does not move it. The piece's u extent at that course is set by the neck hull (us −2.10), not the OD circle.
- Under the 0.16 process:
  - z 4.52: u −1.511…−1.024 × v ±0.224, inscribed 0.448 in XY and 0.160 in (u,z);
  - e0.18 also gets z 4.68: u 0.625…1.046 × v ±0.224, inscribed 0.420.
- B at the same courses gets a short inner-wall bead and has no void above 0.091 in XY (none crossing a v band).

## Root cause (one mechanism)

On the 1.274-wide eye/strap section (|v| ≤ 0.637), Arachne lays the outer loop with centreline v ±0.43 and w 0.41,
plus one centre bead on the medial axis.
- The centre bead's half-length is the loop half-length minus 0.43. At z 1.76: 0.718 − 0.43 = 0.288, matching the
  deposited ±0.288.
- So each loop end leaves two 0.14 × 0.14 corner voids.
- Strap: the bottom strap courses are cut from the eye hull's box term, half-length 0.90, which gives a deposited section
  of about 0.92. The voids therefore fall inside the 1.30 strap block on courses 1.76–2.00. Breadth is already the full
  eye width of 1.28, so the "breadth +0.06 to 1.28" step has no room.
- W crown: the loop half-length is 0.47, so the centre bead would be about 0.09 long. Arachne drops it, and nothing fills
  the 0.53 × 0.45 core.

## Smallest changes I expect to pass (not yet adopted)

**(a) Strap: eye box half-length 0.90 → 1.22.**
- The lowest strap section becomes about 1.24, so the voids start at |u| ≈ 0.69, outside the block. b_net is then about
  1.27 on all 6 courses.
- σ ≈ 6 × 1.41 / (1.27 × 0.72²) = 12.9 MPa for B and 6.6 MPa for W.
- Cost: about +0.6 mm³ alloy per main unit. It is hidden in the slot at the eye's bottom corners.
- Clearances: the corner swing radius is 2.21 against the slot end at 2.40 (G-SWING to be rerun). The F4 lands are
  at z ≥ 4.25, so they are unaffected.
- A diagnostic build of this change (`--eye-box-u 1.22`, defaults unchanged) is appended below when sliced.

**(b) W crown void: no tested cure.** In order of size, the candidates for a bounded trial are:
1. W neck hull circle r 1.00 → 1.10 (`leg2d` neck term). This moves the one-loop band away from the z 4.40–4.64 crown
   courses.
2. A W-eye modifier volume (|u| ≤ 2.0, |v| ≤ 0.64, Z 3.9–5.2) with `wall_loops` 4 and `sparse_infill_density` 100 %.
   This is a process change, so it needs your ruling as well.

## Other open items (no ruling asked here; reported later)

- A2.4 G-PIN:
  - the 0.12 z 2.84 sliver course deposits (one Outer-wall road, foot 0.13). That is the A2.4/F8 route to a DISPUTE.
  - the unit-wide unbacked runs include the first eye course and the beam's first course over the 0.24 stock air.
- A2.1 G-SWING B: 0.219 at +13° body. Being diagnosed.

## Addendum 18:58: diagnostic for (a), not adopted

- **Build.** `gear/run4/run_e0.12rB122` = e0.12 + A2.3 rim compensation + `--eye-box-u 1.22`. Layout and slices are in
  `gear/run4/lay_e0.12rB122`.
- **Strap, deposited G1** (light per-course reader `strap_rows.py`, same logic as the gate), courses z 1.76 / 1.88 / 2.00 / 2.12 / 2.24 / 2.36:

| Unit | Section half-length per course | b_net per course |
|---|---|---|
| W | 1.231 1.278 1.324 1.370 1.416 1.462 | **1.269** 1.272 1.272 1.272 1.272 1.272 |
| B | 1.230 1.272 1.314 1.356 1.398 1.440 | 1.272 × 6 |

  - The z 1.76 end voids moved to |u| 0.68–0.82, outside the 1.30 block. Inscribed diameter 0.062–0.063.
  - Courses 1.88 and up have no voids.
  - Result: 6 contiguous courses. σ = 6M/(b h²) with b 1.269 and h 0.72 gives W 6.6 MPa (M 0.720) and B 12.7 MPa
    (M 1.395); the limit is < 15.
- **Eye wall unchanged** (light reader): W 0.510 with the crown void 0.120 still there; B 0.504 with no void. So (a) does
  not touch (b).
- **CAD gates on this build** (`run_e0.12rB122/gates_cad.log`):
  - G-COMP 2 + stock: PASS.
  - G-EYE: W 0.379 / 0.400 / 0.680, B 0.339 / 0.400 / 0.680.
  - G-STRAP 6 courses: W σ 6.51, B 12.62.
  - G-SWING (−4.5…+22): W 0.332, B 0.400, PASS.
  - G-HANG: W 18.40 body (world 8.54), B 12.00 body (world 2.14), both in window.
  - G-FIRST-CAD: PASS.
  - The full deposited gate set is running in `lay_e0.12rB122/paths-gear.log`.

## Addendum 19:04: deposited gate set on the box diagnostic (`gear/run4/lay_e0.12rB122/paths-gear.log`)

| Gate (G1 and PJ-A15, every main) | W | B |
|---|---|---|
| G-STRAP | PASS: 6 contiguous courses z 1.76–2.36, b_net min 1.269, σ 6.57 MPa, voids max 0.062 | PASS: 6 courses, b_net 1.272, σ 12.70 MPa (PJ 12.73), voids 0.063 |
| G-EYE | FAIL: net wall 0.511 (≥ 0.45 ok), radial 0.323, axial 0.268, **enclosed void 0.119 (≤ 0.10)** | PASS: 0.504, radial 0.280, axial 0.239, void 0.000 |
| G-COMP / G-RETAIN / G-STOCK / G-FIRST / G-COLOUR / G-RIM | PASS | PASS |
| G-STOP-AIR | PASS: over-travel 0.235, hang 0.647 | PASS: 0.235, hang 0.556 |
| G-SWING | PASS 0.262 at −3.50° | FAIL 0.219 at +13.00° (unchanged from e0.12r; separate A2.1 item) |
| G-PIN, G-IDENT | FAIL as in e0.12r (DISPUTE-4; A2.5 open) | same |

Slices: G1 2:33:22 / 29.32 g / 55 changes; PJ-A15 0:50:11 / 4.13 g / 0. Both are within the Amendment 1 limits.

So (a) eye box half-length 1.22 cures G-STRAP on every main unit in both plates by a clear margin. The only A2.2 failure
left is (b), the W crown void 0.119.
