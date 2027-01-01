# DISPUTE-6: N first courses (F9 G-SAG, PJ Rule 1) and G-IDENT (A2.5 fallback) on the A3 candidate (builder, N15 run5)

## The question

The written fallbacks are exhausted:
- A3.5 yoke: |Y| 1.49 was built (`gear/run5/run_a3y149`) and gives the same bytes on the failing courses.
- A2.5: "merged Hausdorff > 0.050 inside the joint zone → DISPUTE, with the locations".

**For each of the three blockers below, which change do you rule: the reader reading I list, the geometry change I list, or
another one?** I have changed no reader, mask or threshold. Everything else on the candidate passes on G1 and PJ-A15
(listed at the end).

Candidate: `gear/run5/run_a3`, sliced as `gear/run5/lay_a3`:
- G1: 2:33:00, 29.31 g, 55 changes.
- PJ-A15: 0:49:54, 4.13 g, 0 changes.

Args: `--drop 1.80 --e-b 0.30 --gland-b -0.40 --bore-w 2.24 --bore-b 2.16 --g-hang-w 0.34 --g-hang-b 0.30 --over -4.0
--eye-od 0.12 --dish-dm -0.053 --hub-dm 0.058 --dish-dn -0.053 --hub-dn 0.048`, plus the A3 defaults (strap foot ±1.22 to
z 2.110 W / 2.150 B, W crown |v| ≤ 0.45, pin flat Z 2.82, yoke hull |Y| 1.20).
Full read: `gear/run5/lay_a3/paths-gear.log`.

## A. N G-SAG (F9 rule 1, "0 islands"): two tyre-patch dabs at z 0.32, on G1 and PJ

Evidence: `gear/run5/n_d6.log` and `light_a3.log`.
- **The dabs.** Two Inner wall dabs, 0.205 long, w 0.398, at u −0.145…0.06, |v| 2.62, one per tyre. The centreline is
  0.390 from the nearest prior road, and 20 % of each dab is backed by bite only, so each dab is an island. The immediate
  (INFO) reader counts 13 islands on G1 and 8 on PJ, all on these patches.
- **Cause.** The N first course z 0.20 is an outer-wall loop only:
  - 10 roads, w 0.491, bounds u ±0.78 × v 1.774–3.474, area 2.014.
  - It has a bare-bed hole of 0.393 mm² (u ±0.29, v 2.267–2.981).
  - The z 0.32 inner wall lands in that hole.
- **Main patch, for comparison.** The WR first course has 14 roads (outer + inner), bounds 1.634 × 1.94, area 2.891, and
  no hole. The N patch is 1.565 × 1.70. Across v, 1.70 − 2 × 0.491 = 0.72, which is narrower than one inner loop
  (≈ 0.90), so the slicer leaves the hole bare.
- **Fall.** The dab's fall is bounded by the bed: 0.20 at Z 0.32, which is exactly the F9 rationale. But F9 (1) says "the
  bed does not count".
- **Options:**
  - (a) **Reader**: on z 0.32 only, a dab ≤ 0.30 long whose unbacked part lies over the course-1 hole of the same patch is
    bed-bounded and counted as INFO. Controls: the same dab at z 0.56 fails; a 2.0 road at z 0.32 fails.
  - (b) **Geometry**: widen the N tyre contact so the patch reaches ≥ 0.95 across v inside the outer wall. This needs a
    wider nose tyre (+0.25 in v, visible in front view) or a deeper flat. A deeper flat lowers the nose by the same depth,
    so the N leg needs compensation and the stance changes. Untried.
  - (c) **Process**: per-object "filter out tiny gaps" = 0 / gap fill everywhere on the N unit, so course 1 fills the
    0.393 mm² hole. Untried. This would change the process, which F7/A15 hold identical between G1 and PJ.
- **My pick:** (a). It is the F9 rationale applied at the scale F9 already accepts (≤ 0.20 fall).

## B. PJ-A15 N Rule 1 (A3.5 F1 first course): axle bead feet 0.28 < 0.40, G1 PASSES

Evidence: `gear/run5/n_d6.log`.
- **PJ.** The first yoke/axle course z 2.72 is a single Outer wall bead on the axle centreline (u 0): roads 30679–30695,
  w 0.600, L 3.026, from (0, −1.500) to (0, +1.526).
- **PJ print order:**
  - the −v tyre's inner and outer walls (the outer chain 30597–30665 ends at (−2.707, −1.764));
  - **the axle bead**;
  - the +v tyre's inner wall (30696–30712);
  - the +v tyre's outer-wall loop (30713–30779). This loop starts exactly at (0, 1.526), the bead's end, but it is a
    separate stroke in file order.
- **Feet.** The bead is fused in-course to both tyre loops. Its prior-course bite is only v 1.22–1.50 at each end (feet
  **0.28**).
- **G1.** The same course is an alloy chain, roads 34083–34139, L 8.374, from (1.008, −3.229) to (1.008, 3.229). It runs
  on into both hubs, so feet are **2.964** and it PASSES.
- **Why the A3 prediction fails in PJ.** A3 predicted "feet ≥ 1.5 in the tyres". With one tool, the hub merges into the
  tyre region, and the slicer ends the bead at that region's perimeter.
- **Yoke |Y| 1.49 fallback.** It changes nothing: the hull bottom equals the axle circle on the first course.
- **Options:**
  - (a) **Reader**: count an in-course fused junction with a loop already deposited on the same course as foot, as A2.4
    counts "a road that turns into the cheek". Here only the −v end qualifies (the +v loop prints after), so (a) alone does
    not pass. I list it for completeness.
  - (b) **Geometry (smallest)**: an alloy inboard hub boss on each nose wheel:
    - Ø ≥ axle Ø + 0.40;
    - 0.15 proud of the inboard tyre face (|v| 1.22 → 1.07), so courses ≤ 2.60 back each bead end ≥ 0.43.
    - It is hidden between the tyres in side view; in front view it is the inner hub face, which the real nose wheel has.
  - (c) Accept PJ's N axle course as proved by G1 only (G1 feet 2.964), with G-IDENT on N unaffected (N has no joint-zone
    points).
- **My pick:** (b), with A3.5 re-read on both slices.

## C. G-IDENT (A2.5): all five units fail; joint-zone H > 0.050 on W and B

Evidence: `gear/run5/ident_jz_a3_{WR,BL,N}.log` (zone split), `ident_spot.log` (spot probe), `core_probe.log` (WR z 6.56),
`ident_ext.log` (holes filled outside the zone; diagnostic only).

| Unit | H joint zone (≤ 0.050) | JZ courses > 0.05 | JZ mask (must be 0) | Flow max (≤ 0.0004), samples over | H outside zone |
|---|---|---|---|---|---|
| WR/WL | **0.484** PJ (−2.718, −1.333) | 2.96–4.16 (11), 6.56 | **0.0137** z 3.08/4.04, u 1.672–2.5, \|v\| ≤ 1.82 (9 courses) | **0.00370**, 31 of 21889 (0.14 %) | 1.194 (16 courses) |
| BR | not zone-split (BL's mirror) | — | 0 | **0.00219** at z 3.20 (−2.528, −1.626) | 1.194 |
| BL | **0.493** G1 (0.382, 1.323) z 7.04; 0.488 z 2.60; 0.478 z 2.96 | 2.60–3.32 (6), 7.04 | 0 | **0.00647**, 14 of 27670 (0.05 %) | 1.194 (15) |
| N | no joint-zone points | — | 0 | (0 matched) | 1.128 (20) |

**C1. Joint-zone knife-edges.** These are the W/B eye-strap corners at (−2.72, ±1.34), plus BL z 7.04.
- Both slices have an enclosed air piece between the Inner and Outer wall roads. Its largest inscribed diameter straddles
  the 0.10 that the radius-0.05 closing removes:

| Location | G1 insc | PJ insc | Closing removes it in |
|---|---|---|---|
| WR z 2.96 | 0.082 | 0.108 | G1 only |
| BL z 2.60 | 0.109 | 0.082 | PJ only |
| BL z 2.96 | 0.070 | 0.100 | G1 only |
| BL z 7.04 | 0.100 | 0.099 | PJ only |

- So the reading is 0.48 where the deposits differ by ≤ 0.03 in void size.
- The WR 0.484 repeats on 11 courses (2.96–4.16) at the same point.

**C2. WR z 6.56 (−2.375, −0.142), the over-travel stop block.**
- The CAD is solid alloy there (0.44 inside the 1.50 × 1.50 block section).
- Both slices leave a 0.61 × 0.64 void (insc 0.607–0.610) inside the block at z 6.68.
- G1 also leaves it at z 6.56 (10 Outer wall roads and no Inner wall roads within 0.8). PJ fills z 6.56 with 5 Inner wall
  roads.
- This is a real one-course deposit difference. G-STOP-AIR is unaffected (0.234 on both).

**C3. W joint-zone mask 0.0137.**
- The CAD colour interface at the wheel/stub joint enters the joint-zone box at u 1.672–2.5 on 9 courses.
- A2.5 requires a mask of 0, so this fails as written.
- The box edge, not the joint, causes it: the stub's alloy/charcoal seam is the wheel side of the truck.

**C4. Flow.**
- Mean E/mm is equal on both slices (ratio 0.9999 W / 1.0000 B).
- p99 is 0.00008 W / 0.00004 B; p99.9 is 0.00096 W / 0.00025 B.
- Every sample over 0.0004 is a short Outer wall road (L 0.050–0.09) at the cheek corners (u ±2.3…2.6, |v| 1.1–1.8). There
  Arachne picks a different width in the two slices (0.399 vs 0.473, 0.542 vs 0.412).
- These samples lie on courses 3.08–4.16 (W) and 3.08–4.16, 6.32 (B).

**C5. Outside the zone.** H 1.194 W/B and 1.128 N come from G1 colour-seam voids inside the wheels, at the tyre/hub
interface (Inner wall/t1, insc 0.116–0.580):
- W z 3.32 (0.261, −3.248), insc 0.305;
- W z 2.96 (3.958, 3.213), insc 0.211;
- B z 3.32 (4.511, −3.698), insc 0.305;
- N z 2.00 (−1.391, −2.63), insc 0.580;
- N z 4.52 (1.237, 2.557), insc 0.116.

PJ fills these voids. Their far edge is > 0.25 from the interface, so the 0.25 mask does not reach them.
- With enclosed holes filled outside the joint zone (diagnostic only), the outside H is 0.101 W / 0.098 B / 0.054 N.
- The 0.10 W/B residue is at the outer tyre face on courses 3.08 and 4.04. These are the same two courses that carry the
  flow outliers and the mask. I have not explained it yet.

**Options:**
- (a) **Reader**: compare enclosed voids by size class rather than by closing:
  - remove enclosed air pieces of insc < 0.12 from both slices;
  - fill G1 voids whose boundary touches the colour-interface mask outside the joint zone;
  - clip the joint-zone box at the CAD colour interface, so the mask is 0 by construction;
  - read flow length-weighted per G1 road ≥ 0.30 long (or as p99.9 ≤ 0.0004 with the max reported).

  The A2.5 controls (shift 0.06, +3 % flow, a mask inside the zone) stay as written and must still fail. C2 would still
  fail (0.42) under (a).
- (b) Accept A2.5's own fallback outcome: PJ-A15 does not prove G1's joint. The joint is then proved by the G1 F1 gates
  (all PASS) and by the physical print of G1.
- (c) **For C2, geometry**: none needed if (b). Otherwise a solid-infill modifier on the stop block for both slices, which
  is a process change. Untried.
- **My pick:** (a) for C1/C3/C4/C5 plus (b) for C2. A PJ-vs-G1 one-course difference inside a stop block is not
  evidence about the bearing.

## Everything else on the candidate (`lay_a3/paths-gear.log`, G1 and PJ)

- Mains WR/WL/BR/BL PASS:
  - G-EYE (WR net 0.511, radial 0.267, axial 0.282; BR 0.504 / 0.239 / 0.249);
  - G-SWING (WR 0.384, BR 0.383);
  - G-STRAP (W 6 courses, b 1.268, 6.57 MPa; B b 1.272, 12.70 MPa);
  - G-STOP-AIR (0.234–0.235, hang W 0.647, B 0.556);
  - G-RIM 22/22;
  - CATCH, SAG, PIN, STOCK, FIRST, COMP, RETAIN, COLOUR, G-PJ-SOURCE.
- N passes everything except A (both slices) and B (PJ).
- Controls are running next (`scripts/n15/controls_gear.py`); results go in `gates.log`.
