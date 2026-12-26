# N13 gear s1: B slider packaging and kinematics screen (R11 step 1)

This is a CAD screen of the B (body gear) slider at stroke 2.40, run for the gear builder (owner 5fe6dcd3).
- Both hands were screened; BL is the Y mirror, and the P1F walls were measured on both hands' crops.
- No slices, renders, P1F edits or W/N screens were done.
- Run folder: `RR/n13/gear/s1`.
- Scripts in `RR/n13/gear/scripts/n13/gear/`:
  - `n13_b_slider.py`: the mechanism gates;
  - `n13_b_receiver.py`: the receiver and P1F walls;
  - `n10_g1_geom_n12base.py`: the N12 geometry, copied unchanged as the base for step 4.
- All lines are in `s1/gate-lines.txt` and are copied at the end of this file.

## Verdict
- **Mechanism at L 4.60.** These gates pass:
  - G-EXTEND 2.292
  - G-TILT 4.48° at the 0.18 maximum deposited gap
  - G-RETAIN 0.245 per side
  - G-SEAT-LOAD 3.01 mm² CAD (2.68 mm² predicted deposited)
  - G-SEAT-SEQ (no self-lock, ratio 3.50; residual 0)
  - G-WALL-S CAD (walls 0.52; running gap 0.150 CAD, 0.120 deposited)

  Every gate fails with N12 as the candidate, and all 13 named controls print NEGATIVE CONTROL OK.
- **G-YAW fails structurally.**
  - Free yaw is ±10.9° at the 0.18 gap (±9.0° nominal), against a limit of ±3.0°.
  - One bounded try: the widest head the R4 box allows (W 3.46) still gives ±7.0°, or ±6.5° with D 1.20.
  - At a 0.18 gap, 3.0° needs a key half-span ≥ 3.43, which is beyond the ±2.5 box. This needs a ruling.
- **Receiver walls pass on both hands.**
  - The minimum is 0.483 CAD, to the belly skin, at Z 11.85, where the pocket becomes fully enclosed.
  - No wing/spar socket or bay wall is closer than the skin. The roof wall is 4.90.
- **Locality fails in Z.** The roof eaves are at Z 16.997 and the 45° gable ridge at 18.567, against the box top of 16.0.
- **Stop rule R10 F3.** It is applied here because the receiver does not fit the box, even though the walls pass.
  - On geometry alone, the largest s with L ≥ 3.40 that fits is 2.603. At that point G-EXTEND (1.738) and G-TILT (6.07°) fail.
  - With all the gates kept (L ≥ 4.584), s ≤ 1.403, which is below 2.10: **F3 no-go**.
  - If the gable ridge must also stay inside the box, s ≤ 1.033 even at L 3.40: no-go.

## Values (B, both hands; body frame, table pose)
| Item | Value |
|---|---|
| Stroke B | 2.40 |
| Piston | Ø1.45 round |
| Head (keyed) | Double-D: arcs Ø2.60 along body X, flats 1.60 apart (normal to Y), height 0.60, 0.12 top-edge relief; area 3.880 mm² |
| Capture over the throat | 0.245 per side at worst play 0.18 (0.225 at play 0.20) |
| Chamber | 2.90 × 1.90 (head + 0.15 per side; ≥ 0.12 deposited at −0.03) |
| Throat bore | 1.75 (piston + 0.30), with a 0.30 × 45° entry chamfer |
| Gland tube, throat section | OD 2.80; wall 0.525 |
| Gland tube, chamfer zone | Gland collar OD 3.40 × 0.35 high (Z 7.527–7.877), wall 0.525. Without the collar the chamfer leaves 0.225, so the collar is the one bounded fix. |
| Gland tube, chamber section | Outer double-D 3.94 × 2.94; wall 0.520 |
| Gland tube, flare | 45° flare from Z 11.627 to 12.197, which keeps 0.52 at the chamber corner |
| B gland plane | Z 7.527 |
| Bearing spacing L | **4.60** (full-bore length above the chamfer). G-TILT needs ≥ 4.584 at a gap of 0.18; G-EXTEND alone needs ≥ 3.95. |
| Lower reaction | Land centre at Z 8.067 (chamfer 0.30 + half-land 0.24) |
| Chamber floor (capture ledge) | Z 12.427 |
| Compression land (cap underside) | Z 15.427 |
| Depth from the gland to the land | **7.900** = s + L + 0.90. The ruled s + L + 0.60 counts L from the gland plane, including the chamfer. |
| Cap | Keyed double-D spigot 0.90, made of a 0.20 running land, a 0.30 glue-relief groove and a 0.40 glued band (glue on the sides only). Shoulder 0.52. |
| Cap datum | Axial datum is the printed tube rim (Z 16.327) on the cap shoulder |
| Tube length | 8.800 (gland 7.527 to rim 16.327) |
| Cap top | Z 16.847 |
| Pocket roof | Eaves Z 16.997 (cap top + 0.15 tip gap); 45° gable ridge along X at Z 18.567 |
| Moving mass | Bogie 0.9312 g (N12 deposited) + lower 0.0573 g (N12 0.0431 + CAD change 11.25 mm³ at the N12 deposited density) |
| Lower CG (compressed) | (186.096, 13.530, 6.619) |
| Lower link cap | Cut 0.20 below the new gland, at Z 7.327. The N12 cap top at 7.727 would sit inside the new tube. |

## Gates (N12 candidate first, then the design, then the named controls)
| Gate | N12 candidate | Design | Controls |
|---|---|---|---|
| G-EXTEND ≥ 2.0 (μ 0.40, pitch 9.70–10.25, hang ±0.5, roll ±0.3, full stroke) | FAIL 0.455 (D-spigot engagement 0.80) | **PASS 2.292**. Worst case: hang 11.47, u 2.40, pitch 10.25, roll −0.3 | Planted 0.90 guide: FAIL 0.515, NEGATIVE CONTROL OK. CG +1.0: FAIL 1.650, NEGATIVE CONTROL OK. |
| G-TILT ≤ 4.5° | FAIL 14.32° | **PASS 4.484°** at 0.18 (3.74° nominal; **4.98° at the ±0.05 sensitivity**) | L halved: FAIL 8.97°, NEGATIVE CONTROL OK |
| G-YAW ≤ ±3.0° | FAIL ±90° | **FAIL ±10.9°** (±9.0° nominal). Try with W 3.46: ±7.0° / ±6.5°, FAIL | Round head: FAIL (unbounded), NEGATIVE CONTROL OK |
| G-RETAIN capture ≥ 0.20 per side | FAIL 0 | **PASS 0.245** (yawed check 0.245; at ±0.05, 0.225) | Ledges opened by overlap + 0.05: FAIL −0.050, NEGATIVE CONTROL OK |
| G-SEAT-LOAD ≥ 1.01 mm² | FAIL 0.875 | **PASS 3.012 CAD**, 2.684 predicted deposited (0.05 inset on both faces, worst offset 0.18) | Land 0.875: FAIL, NEGATIVE CONTROL OK |
| G-SEAT-SEQ | FAIL: self-lock ratio 0.621 (L 0.80 < 2μe 1.184) | **PASS**. Bogie levels first (0.260 < 1.384 gf). No self-lock: minimum ratio 3.501 (pin force, pitch −1…+1, roll ±0.3, full stroke). Residual 0.000 (B load ≥ 1.092 N against friction ≤ 0.312 N). | Bogie locked at the hang stop: FAIL 0.640. +0.08 residual: FAIL (gap 0.08 > 0.0185; roll 0.167° > 0.01°). +0.08 glue gap: FAIL (same). All three NEGATIVE CONTROL OK. |
| G-WALL-S (CAD) | FAIL: running gap 0.100 CAD / 0.070 deposited | **PASS**. Walls 0.525 / 0.525 / 0.520 / 0.52. Gap 0.150 CAD / 0.120 deposited over u 0–2.40. Link clearance 0.20. | 0.10 inward deposit mid-guide: FAIL 0.020. Wall thinned 0.15: FAIL 0.370. Six-point reader: misses the choke, so it is rejected and the full-sweep reader FAILS it. All three NEGATIVE CONTROL OK. |
| G-GLUE-SEP (extra) | FAIL 0.00 | **PASS 0.50** | Groove deleted: FAIL 0.20, NEGATIVE CONTROL OK |

## Receiver envelope for the P1F step (`s1/receiver-envelope.json`)

**Axis.** Body X 184.875, Y ±13.160 (the N12 axis, unchanged), direction (0, 0, 1). The mouth is in the belly skin, which is at Z 10.62 on the axis.

**Pocket sections, bottom to top:**
1. Ø3.00 (tube OD 2.80 + 0.10 per side) up to Z 11.586.
2. A 45° flare.
3. A double-D section 4.14 (X) × 3.14 (Y) from Z 12.156.
4. The flat-equivalent roof (eaves) at Z 16.997.
5. A self-closing 45° gable roof along X, with the ridge at Z 18.567.

**Notes on the pocket:**
- This deviates from the ruled round Ø3.00 pocket. A round OD 2.80 tube with 0.52 walls cannot hold a head that captures 0.20 per side over a 1.75 throat, so the chamber section has to be wider.
- The gland collar (OD 3.40) is outside the body, below the skin.
- The old v4 socket (2.25 × 3.00, keyed) is replaced. Its corners sit at r 1.875, outside the Ø3.00 section, so the P1F edit has to fill them.

**Walls.** These are CAD reads against the N12 P1F `fore-body-1`, with the old socket faces excluded; BR and BL are identical.
- Enclosed-side minimum: **0.483**, at (185.68, ±14.73, 11.85), to the belly skin.
- Fully enclosed (≥ 0.45 all round) from Z 11.85.
- Clearance to the skin by height: above Z 12.5 it is ≥ 1.058; above 13.5 it is ≥ 1.941; above 15.0 it is ≥ 3.247.
- Roof: 4.899.
- No other cavity (wing/spar sockets or bay walls) is nearer than the belly skin.
- Mouth lip, outboard, Z 11.3–11.85: this is the feather edge of the N12 v4 socket. The new pocket is 0.007 thicker below Z 11.656 and 0.031 thinner above it, because the flats sit 0.07 further outboard (`s1/lip-check.txt`).
- No deposited read was taken. The margin is +0.033 over 0.45 in CAD.

**Locality (R4).** The X/Y half-extent of 2.07 / 1.57 passes (≤ 2.5). Z fails: eaves 16.997 and ridge 18.567, against the box of 7.0–16.0.

## R10 F3 numbers
The eaves must satisfy 7.527 + s + L + 0.90 + cap stack 1.57 ≤ 16.0, which means s + L ≤ 6.003. Keeping the ridge inside the box as well costs another 1.57.

| L | Largest s, eaves ≤ 16.0 | Largest s, ridge ≤ 16.0 | G-EXTEND | G-TILT at 0.18 |
|---|---|---|---|---|
| 3.40 (F3 floor) | 2.603 | 1.033 | FAIL 1.738 (s 2.603) / FAIL 1.801 (s 2.10) | FAIL 6.07° |
| 3.95 (ruled) | 2.053 | 0.483 | PASS 2.060 | FAIL 5.22° |
| 4.60 (this design) | 1.403 | −0.167 | PASS 2.457 | PASS 4.48° |

**Verdict.**
- By the letter of F3 (geometry only, eaves inside the box), s 2.60 at L 3.40 fits and is ≥ 2.10. But G-EXTEND and G-TILT fail there.
- With the gates kept, s ≤ 1.40 < 2.10: **F3 no-go**.
- If the gable ridge must also stay inside the box: **F3 no-go** at any L ≥ 3.40.

The lead has to rule on one of these options; the gates were not changed:
- raise the box top to ≥ 17.0, or to ≥ 18.6 for the ridge;
- accept a flat-roofed (bridged) pocket;
- shorten the stroke.

## Deviations and assumptions
1. **Deposit model.** The running gap is 0.15 ± 0.03 per side, so the maximum is 0.18. This is the project's deposited-fit band, and its low edge is the R1 floor of ≥ 0.12. At ±0.05 (gap 0.20), G-TILT needs L ≥ 5.09, so it fails at 4.60 (4.98°).
2. **L and depth.** L is the full-bore length between the land centres (0.48 lands, chal C03), so the depth is s + L + 0.90 rather than the ruled + 0.60.
3. **Chamber section shape.** It is a double-D (outer 3.94 × 2.94, pocket 4.14 × 3.14), not round Ø3.00. Capture forces this.
4. **Gland collar.** OD 3.40 × 0.35, added for the wall at the chamfer.
5. **Cap dimensions.** Shoulder 0.52 (the CAD wall rule) and glued band 0.40, which is my choice; a 0.30 band would lower everything by 0.10.
6. **Moving mass.** It is the N12 deposited bogie plus the N12 deposited lower, adjusted by the CAD volume change at the N12 lower's density. G-EXTEND rotates the bogie CG about the pin over hang 11.47–12.77; the 0.10 seat throw is ignored.
7. **G-SEAT-SEQ is a reduced analytic model.**
   - It assumes rigid unilateral contact, frictionless ground contacts and the bogie free on its pin, with W modelled as N12 static.
   - **T-STANCE was not re-solved** with the N12 solver. The argument is that the hard land reproduces the N12 static pose (pivot Z 3.500), so the N12 seat of record and the C04 splits apply.
   - The +0.08 controls are judged analytically.
8. **G-YAW model.** The rigid double-D head rotates freely in the double-D chamber at full clearance (an exact convex-fit test). The round piston gives no yaw restraint.
9. **Wall reads.** All walls are CAD reads on the N12 P1F mesh; no slice was made in step 1.

## Gate lines (verbatim, `s1/gate-lines.txt`)
```
# N13 s1 B slider screen  2026-12-26 00:32  (R hand; L = Y mirror)
ASSUMPTION deposit: running gap per side = 0.15 +- 0.03 (project deposited-fit band; R1.2 floor 0.12 is its low edge) -> max deposited gap 0.18; sensitivity +-0.05 -> 0.20
VALUES head double-D W 2.60 x D 1.60 (flats) x h 0.60 (0.12 top relief), area 3.880; chamber 2.90 x 1.90; throat bore 1.75, chamfer 0.30; tube OD 2.80 (bore length) + gland collar 3.40 x 0.35, chamber section 3.94 x 2.94 double-D; walls 0.52 CAD
VALUES L 4.60 (G-TILT needs >= 4.584 at gap 0.18; G-EXTEND alone needs >= 3.95; ruled min 3.95); lower land centre Z 8.067; chamber floor Z 12.427; cap underside (compression land) Z 15.427; depth gland->land 7.900 (= s + L + 0.90; ruled budget s + L + 0.60 = 7.60); cap spigot 0.90 + shoulder 0.52; tube rim Z 16.327; tube length 8.800; cap top Z 16.847; pocket roof (flat-equivalent, +0.15 tip gap) Z 16.997
VALUES moving mass: bogie 0.9312 g (N12 deposited) + lower 0.0573 g (N12 deposited 0.0431 + CAD delta 11.25 mm3 at 0.00126 g/mm3), lower CG [186.096, 13.53, 6.619]
GATE G-EXTEND N12-candidate (existing D-spigot 3.20 at stroke 2.40 -> engagement 0.80) FAIL ratio 0.455 (>= 2.0) worst {'hang': 11.469, 'u': 2.4, 'pitch': np.float64(10.25), 'roll': -0.3, 'L_u': np.float64(0.8), 'e_xy': [-0.694, 0.59], 'dz': -7.388}
GATE G-EXTEND design L 4.60 PASS ratio 2.292 (>= 2.0 at mu 0.40; pitch 9.70-10.25, hang +-0.5 about seat 11.97 / prod 12.27, roll +-0.3, u 0..2.40) worst {'hang': 11.469, 'u': 2.4, 'pitch': np.float64(10.25), 'roll': -0.3, 'L_u': np.float64(4.6), 'e_xy': [-0.694, 0.589], 'dz': -7.271}
CONTROL G-EXTEND planted 0.90 B guide FAIL ratio 0.515 -> NEGATIVE CONTROL OK
CONTROL G-EXTEND CG +1.0 (moved 1.0 further off-axis, -X) FAIL ratio 1.650 -> NEGATIVE CONTROL OK
GATE G-TILT N12-candidate (D-spigot engagement 0.80, CAD gap 0.10) FAIL 14.32 deg (<= 4.5)
GATE G-TILT design L 4.60 at max deposited gap 0.18 PASS 4.484 deg (<= 4.5); nominal 0.15 -> 3.737; at +-0.05 -> 4.982
CONTROL G-TILT L halved (2.30) FAIL 8.968 deg -> NEGATIVE CONTROL OK
GATE G-YAW N12-candidate (D-spigot in D-bore, CAD 0.10, if freed to slide) FAIL free yaw +-90.0 deg (<= 3.0)
GATE G-YAW design double-D 2.60 x 1.60 at max deposited gap 0.18 FAIL free yaw +-10.9 deg (<= 3.0); nominal 0.15 -> +-9.0; needed key half-span for 3.0 deg at 0.18: >= 3.43 (head half-span 1.30)
CONTROL G-YAW round head FAIL free yaw +-90 deg (unbounded) -> NEGATIVE CONTROL OK
GATE G-RETAIN N12-candidate (glued D-spigot, no head, no ledge) FAIL capture 0.000 (>= 0.20)
GATE G-RETAIN design PASS capture 0.245 per side at worst play 0.18 (shapely, yaw 10.9: 0.245); at +-0.05 play 0.225 (>= 0.20); barrier is geometric (0.10 N unloaded holds: no path)
CONTROL G-RETAIN ledges opened by overlap + 0.05 FAIL capture -0.050 -> NEGATIVE CONTROL OK
GATE G-SEAT-LOAD N12-candidate (B gland seating face) FAIL 0.875 mm2 (>= 1.01)
GATE G-SEAT-LOAD design PASS CAD land 3.012 mm2 (head top 2.36 x 1.36 inside the 0.12 relief vs spigot 2.80 x 1.80, worst offset 0.18); predicted deposited (0.05 bead inset both faces) 2.684 (>= 1.01)
CONTROL G-SEAT-LOAD land 0.875 (N12 B gland) FAIL 0.875 < 1.01 -> NEGATIVE CONTROL OK
GATE G-SEAT-SEQ N12-candidate (D-spigot engagement 0.80 as a slider at 2.40) FAIL self-lock: min ratio 0.621 (> 1 needed; L 0.80 vs 2 mu e 1.184 at e 1.48)
GATE G-SEAT-SEQ design PASS bogies level first (front-tyre force to level 0.260 gf < to push the slider 1.384 gf); no self-lock at every contact state (pin force, pitch -1..+1, roll +-0.3, full stroke): min ratio 3.501 (> 1; = L/(2 mu e) 3.885 at e 1.48, 2 mu e 1.184 < L 4.60); seat: B load >= 1.092 N, friction <= 0.312 N, moving weight 0.0097 N -> slides onto the hard land, residual 0.000 (<= 0.010); W = N12 static (stated); T-STANCE NOT re-solved in this screen (deviation): at the hard land the B pivot is the N12 static pose (Z 3.500), so the N12 seat of record and the chal C04 splits at CG 161.797 / 166.775 apply unchanged (22 tyres <= 0.0185, pitch 0.05, roll 0.01)
CONTROL G-SEAT-SEQ bogie locked at the hang stop (force at the front tyre X 176.05, e 8.83) FAIL min ratio 0.640 -> NEGATIVE CONTROL OK
CONTROL G-SEAT-SEQ +0.08 residual on one B: T-STANCE max gap 0.080 > 0.0185, roll 0.167 > 0.01 deg FAIL -> NEGATIVE CONTROL OK
CONTROL G-SEAT-SEQ +0.08 glue gap under one cap: compression land 0.08 high -> that B pivot 0.08 high, T-STANCE gap 0.080 > 0.0185, roll 0.167 > 0.01 deg FAIL -> NEGATIVE CONTROL OK (datum = printed rim-to-shoulder contact)
GATE G-WALL-S N12-candidate (existing D-spigot in its D-bore as the running fit) FAIL running gap 0.100 per side CAD (SPIG_CL), 0.070 deposited (>= 0.12)
GATE G-WALL-S design CAD PASS walls: throat 0.525, gland face in the chamfer 0.525 with the collar (0.225 without it: FAIL, so the collar 3.40 x 0.35 is the one bounded fix), chamber section 0.520, cap shoulder 0.52 (>= 0.52 CAD, deposited >= 0.45 at -0.03; receiver walls below); running gap over u 0..2.40 (constant sections) CAD min 0.150, deposited min 0.120 (>= 0.12); lower link cap must move with the gland: N12 cap top Z 7.727 would sit 0.200 inside the new tube, so the cut stays 0.20 below the new gland (Z 7.327), clearance 0.200
CONTROL G-WALL-S 0.10 inward deposit mid-guide: deposited gap 0.020 < 0.12 FAIL -> NEGATIVE CONTROL OK
CONTROL G-WALL-S wall thinned by 0.15: 0.370 CAD < 0.52 (deposited 0.340 < 0.45) FAIL -> NEGATIVE CONTROL OK
CONTROL G-WALL-S six-point-only reader on the planted mid-guide choke: ends-only sample reads 0.120 (misses it) vs full sweep 0.020 -> the six-point reader is rejected; the full-sweep reader FAILS the choke -> NEGATIVE CONTROL OK
GATE G-GLUE-SEP N12-candidate (D-spigot glued over its full length = the would-be running face) FAIL glued face 0.00 from the running face (>= 0.50)
GATE G-GLUE-SEP design PASS glued band starts 0.50 above the running chamber top (>= 0.50), 0.30 groove between; axial datum = printed tube rim on the cap shoulder (Z 16.327)
CONTROL G-GLUE-SEP groove deleted (glue band dropped 0.30) FAIL 0.20 -> NEGATIVE CONTROL OK
# N13 s1 receiver envelope + P1F walls (N12 P1F fore-body-1 crops; old B socket faces excluded)
RECEIVER BR axis (184.875, 13.160) dir (0,0,1); pocket Ø3.00 (tube OD 2.80 + 0.10/side) to Z 11.586, 45 deg flare to double-D 4.14 (X) x 3.14 (Y) from Z 12.156; flat-equivalent roof (eaves) Z 16.997, 45 deg gable ridge Z 18.567; skin at the axis Z 10.622; fully enclosed (>= 0.45 all round) from Z 11.850
WALL BR PASS enclosed side min 0.483 at [185.68, 14.73, 11.85] -> [185.684, 14.948, 11.419]; roof min 4.899; in-body side min (incl. mouth lip) 0.000 at [183.382, 13.013, 10.55]; other cavity (up-facing faces within 3 mm) None (>= 0.45 deposited, CAD read)
LOCALITY BR X/Y half-extent 2.07/1.57 (<= 2.5) PASS; Z eaves 16.997 FAIL, ridge 18.567 FAIL (box Z 7.0-16.0)
RECEIVER BL axis (184.875, -13.160) dir (0,0,1); pocket Ø3.00 (tube OD 2.80 + 0.10/side) to Z 11.586, 45 deg flare to double-D 4.14 (X) x 3.14 (Y) from Z 12.156; flat-equivalent roof (eaves) Z 16.997, 45 deg gable ridge Z 18.567; skin at the axis Z 10.621; fully enclosed (>= 0.45 all round) from Z 11.850
WALL BL PASS enclosed side min 0.483 at [185.68, -14.73, 11.85] -> [185.684, -14.947, 11.419]; roof min 4.899; in-body side min (incl. mouth lip) 0.000 at [183.382, -13.013, 10.55]; other cavity (up-facing faces within 3 mm) None (>= 0.45 deposited, CAD read)
LOCALITY BL X/Y half-extent 2.07/1.57 (<= 2.5) PASS; Z eaves 16.997 FAIL, ridge 18.567 FAIL (box Z 7.0-16.0)
F3 L 3.40 (F3 floor): largest s with the flat-equivalent roof <= 16.0: 2.603; with the 45 deg gable ridge <= 16.0: 1.033
F3 L 3.95 (ruled; G-EXTEND min): largest s with the flat-equivalent roof <= 16.0: 2.053; with the 45 deg gable ridge <= 16.0: 0.483
F3 L 4.60 (G-TILT at 0.18): largest s with the flat-equivalent roof <= 16.0: 1.403; with the 45 deg gable ridge <= 16.0: -0.167
F3 CHECK L 3.40 s 2.603 (roof eaves <= 16.0): G-EXTEND FAIL ratio 1.738 (>= 2.0); G-TILT FAIL 6.07 deg at 0.18 (<= 4.5)
F3 CHECK L 3.40 s 2.100 (roof eaves <= 16.0): G-EXTEND FAIL ratio 1.801 (>= 2.0); G-TILT FAIL 6.07 deg at 0.18 (<= 4.5)
F3 CHECK L 3.95 s 2.053 (roof eaves <= 16.0): G-EXTEND PASS ratio 2.060 (>= 2.0); G-TILT FAIL 5.22 deg at 0.18 (<= 4.5)
F3 CHECK L 4.60 s 1.403 (roof eaves <= 16.0): G-EXTEND PASS ratio 2.457 (>= 2.0); G-TILT PASS 4.48 deg at 0.18 (<= 4.5)
# lip zone (mouth) wall check
lip zone, outboard wall to the belly skin (BR; BL mirror): old N12 v4 socket face Y 14.66 (X 183.75-186.00) vs new pocket (Ø3.00 to Z 11.586, flats Y 14.73 from Z 11.656)
Z 11.000 old min 0.239  new min 0.269  (delta +0.030)
Z 11.300 old min 0.016  new min 0.023  (delta +0.007)
Z 11.500 old min 0.196  new min 0.203  (delta +0.007)
Z 11.600 old min 0.286  new min 0.293  (delta +0.007)
Z 11.700 old min 0.376  new min 0.344  (delta -0.031)
Z 11.800 old min 0.466  new min 0.434  (delta -0.031)
Z 11.850 old min 0.511  new min 0.479  (delta -0.031)
Z 12.000 old min 0.645  new min 0.613  (delta -0.032)
TRY G-YAW head W 3.46 (widest inside the R4 box) x D 1.60 at gap 0.18: FAIL free yaw +-7.0 deg (<= 3.0)
TRY G-YAW head W 3.46 (widest inside the R4 box) x D 1.20 at gap 0.18: FAIL free yaw +-6.5 deg (<= 3.0)
```

## S1b — ruled vs minimum working (helper, 00:35–01:00)

- Script: `RR/n13/gear/scripts/n13/gear/n13_b_s1b.py`. It reuses `n13_b_slider` and `n13_b_receiver` read-only and does not call `main()`.
- Gate lines: `s1/gate-lines-s1b.txt`, also appended as the s1b block of `s1/gate-lines.txt`. Data: `s1/s1b.json`. Run log: `s1/s1b-run.log`.
- Pass criteria (task): all gates including capture ≥ 0.20 per side, walls ≥ 0.52 CAD and ≥ 0.45 deposited, and a deposited chamber gap ≥ 0.12.
- Table deposit model: the s1 band (CAD 0.15 ± 0.03, so maximum eccentricity e = 0.18), plus 0.015 per surface on the head and the throat. The d9 model below changes L only.

| B dimension | Ruled | Minimum that works | Limiting constraint (number) |
|---|---|---|---|
| Head W × D × h | R1: keyed head, capture ≥ 0.20. s1: 2.60 × 1.60 × 0.60. Amend1 A1.2: W 2.45 | W 2.57 (2.51 in the s1 CAD-head convention) × D 1.45 × h 0.60. This passes every gate except G-YAW. | **Capture over the Ø 1.75 throat at e 0.18:** W 2.60 gives 0.215 (0.245 in the s1 convention). A1.2's 2.45 gives 0.140 / 0.170, a FAIL; it works only at e ≤ 0.15 (the CAD gap). **D:** set by the Ø 1.45 piston; G-SEAT-LOAD still passes at D 1.00. **G-YAW:** no head inside the R4 box (W ≤ 3.46) passes. A1.4 needs W ≥ 4.62. |
| Chamber inner / outer (CAD) | R1: head + 0.15 per side, 0.52 walls. s1: 2.90 × 1.90 / 3.94 × 2.94. A1.2: 2.75 / ≥ 3.79 | Inner 2.87 × 1.75, outer 3.91 × 2.79 | W_min 2.57 + 2 × 0.15 gap (0.12 deposited floor) + 2 × 0.52 CAD wall |
| Gland tube OD | R1: 2.80 over the bore | 2.79 over the bore. 3.39 at the 0.30 × 45° chamfer face (or a chamfer ≤ 0.005). 3.91 × 2.79 for the chamber section inside the body. | Bore 1.75 + 2 × 0.52. At OD 2.80 the chamfer-face wall is 0.225. s1's 3.40 × 0.35 collar shows below the skin, so it **conflicts with amend1 A5 G-VIS-OWNER (≤ 2.80)**. Still open. |
| Receiver pocket | R4: Ø 3.00 (tube 2.80 + 0.10). s1 section 4.14 × 3.14 | Throat Ø 2.99. Chamber section 4.11 × 2.99 (tube + 0.10 per side, A2). | **Belly-skin wall:** 0.483 CAD at Z 11.85, which fails 0.52. All walls are ≥ 0.52 CAD from Z 11.90 (≥ 0.45 from Z 11.85, as in s1) and reach 0.746 at Z 12.15. Below Z 11.90 is the entry lip (0.289 at the flare start, Z 11.59), the same convention as s1. Both hands are identical. |
| Depth / roof Z (eaves) | R4 box: Z ≤ 16.0. A1.3: roof ≤ 15.6, cap engagement 0.80. s1: depth 7.90, roof 16.997 | Eaves 16.871 at L 4.574 (16.948 at L 4.65 under d9). Ridge is +1.57. | **Stack:** ZG 7.527 + chamfer 0.30 + L + stroke 2.40 + head 0.60 + cap 0.80 + shoulder 0.52 + tip 0.15. That is **0.871 over 16.0 and 1.271 over 15.6**. It fits only with a stroke ≤ 1.53 (16.0) or ≤ 1.13 (15.6), so the F3 no-go stands. |
| L (bearing spacing) | s1: 4.60 | 4.574 (s1 band, gap 0.18). 4.650 under the d9 model with the 0.12 floor (CAD gap 0.16, maximum 0.183). | **G-TILT:** atan(2g/L) ≤ 4.5° (A1.5). G-EXTEND needs only 3.926 (ratio ≥ 2.0; 1.763 at 3.40). G-SEAT-SEQ needs only L > 1.18. |

### Challenger C01/C04 check

I reproduced the challenger's arithmetic and get the same numbers.

**Challenger's figures:**
- 3.29 = bore 1.75 + 2 × 0.20 capture + 2 × 0.12 gap floor + 2 × 0.45 deposited wall, with eccentricity e = 0.
- With the CAD gap 0.15 and wall 0.52 this becomes 3.49. Adding 2 × 0.15 eccentricity gives 3.79, which is A1.2's outer value.
- Receiver = tube + 2 × 0.10: 3.49 deposited, 3.69 CAD, 3.99 at e 0.15.

**Our figure, 3.91:**

3.91 = 3.29 + 0.36 + 0.06 + 0.14 + 0.06, where:
- **+0.36:** e = 0.18, the maximum deposited play. The challenger's 3.29 assumes e = 0, so it is a lower bound.
- **+0.06:** CAD gap 0.15 instead of the 0.12 floor.
- **+0.14:** CAD wall 0.52 instead of 0.45.
- **+0.06:** per-surface deposit on the head and the throat.

Equivalently, 3.91 = 3.79 + 0.06 (e 0.18 instead of 0.15) + 0.06 (per-surface deposit).

**Conclusion:**
- We agree that the ruled 2.80 tube cannot hold the chamber and the Ø 3.00 pocket cannot hold it either.
- The working minimums are 3.91 for the tube and 4.11 for the pocket. s1's 3.94 / 4.14 flare inside the body already meets them.
- The cost is the depth stack (row above), not the plan.

### G-YAW / G-TILT at printed clearances

**Deposit model (d9 reader convention):**
- Source: `RR/n11/gear/d9`, G-FIT eye: a Ø 2.50 axle in a Ø 2.76 eye, CAD radial gap 0.130, both parts deposited. Deposits are read as G-code paths ± half the 0.42 line width.
- The mid-layer reader governs: Δ −0.036 / −0.0045 / +0.023. The running lands are mid-layer surfaces:
  - the lower land at tube print z 0.30–0.78;
  - the head band above the 0.12 relief;
  - the chamber at mid-height.
- Sensitivity: the all-layer reader, Δ −0.043 / +0.058, which includes the first layer and the terminal top layer.

| CAD gap | Printed min / nom / max (mid-layer) | All-layer range | 0.12 floor | G-TILT at max, L 4.60 | G-YAW at max |
|---|---|---|---|---|---|
| 0.15 | 0.114 / 0.146 / 0.173 | 0.107–0.208 | **FAIL** (0.114) | 4.30° PASS (all-layer: 5.17° FAIL); L needed 4.40 | ±10.47° FAIL against both 3.0° and A1.4's 4.64° (nominal ±8.68°, all-layer ±12.85°) |
| 0.16 | 0.124 / 0.156 / 0.183 | 0.117–0.218 | PASS | **4.55° FAIL**; L needed 4.65 | ±11.14° FAIL |

**A1.4 limit and the head width it needs:**
- r_end is 9.890: the front tyre centre measured from the leg axis (dX −9.12, dY 3.825). That gives θ_max 4.64°. With the lead's 10.60 measured from the pin, θ_max is 4.33°.
- To pass at the printed maximum, the head needs W ≥ 4.62 (outer 5.96). That is outside the R4 box (W ≤ 3.46).
- For 3.0°, the key half-span must be ≥ 3.30.

**Existing controls, re-run at the printed maximum 0.173:**
- Round head: ±90° FAIL → NEGATIVE CONTROL OK.
- L halved: 8.555° FAIL → NEGATIVE CONTROL OK.
- Over-wide guide, +0.10 per side (A1.5): 6.77° FAIL → NEGATIVE CONTROL OK.

**Net result under d9:**
- CAD 0.15 breaks the 0.12 floor, and CAD 0.16 breaks G-TILT at L 4.60. The fix is L ≥ 4.65, which raises the roof by 0.05.
- Yaw does not change in kind: the double-D key cannot meet 3.0° or A1.4's 4.64° at printable gaps.

### Stalled set-down (new gate G-SEAT-STALL)

**Model:**
- One B slider is stalled at the G-EXTEND worst state. The re-run worst state is ratio 2.292 at hang 11.469, u 2.40, pitch 10.25, roll −0.3, μ 0.40. The stall position is swept over u = 0–2.40.
- First contact is on the hung tyre (X 176.05, e 8.83). There the slider ratio is 0.651, so the slider holds and the bogie levels first: 0.260 gf to level versus 3.684 gf to push.
- After levelling, the ground resultant passes through the pin X (e 1.48). **New versus s1:** it acts on a single tyre row (dY ±3.825). s1's G-SEAT-SEQ placed it on the leg plane (dY 0).
- Set-down pitch is swept over −1..+1 and over the stand pitch 9.70–10.25. Roll is ±0.3 plus the mismatch roll atan((2.40 − u)/26.32), which is at most 5.21°.

**Result (PASS):**
- The minimum push ratio is **1.367**, at u 2.40, pitch −1.0, roll −0.3, row +3.825. No state self-locks.
  - Self-lock margin: 1.367 (μ to lock 0.547).
  - The s1 two-row model gives 3.501.
  - Worst strictly partial stall (u ≤ 2.20): 1.405.
- A B load ≥ 1.092 N gives a net drive of 0.293 N against the 0.0097 N moving weight (×30).
- All sliders seat, with **residual 0.000** (≤ 0.010).

**Controls:**
- μ 0.60: ratio 0.911 FAIL, residual 2.40 → NEGATIVE CONTROL OK.
- L halved (2.30): ratio 0.686 FAIL, residual 2.40 → NEGATIVE CONTROL OK.
- The μ 0.60 control fails only because of the single-row eccentricity. Under s1's two-row model it would pass at 2.33. **So s1's G-SEAT-SEQ margin of 3.5 overstated the real margin, which is 1.37.**

### Open flags for the conductor

1. **Collar vs visible OD:** A5 G-VIS-OWNER (≤ 2.80) conflicts with the 3.40 collar that the chamfer-face wall needs.
2. **Gap floor vs tilt:** under the d9 model, CAD gap 0.15 gives a 0.114 printed minimum, below the 0.12 floor. CAD 0.16 then needs L ≥ 4.65.
3. **Receiver wall:** 0.52 CAD holds only from Z 11.90.
4. **F3:** the depth stack is 0.87 over the 16.0 box and 1.27 over A1.3's 15.6. F3 remains a no-go unless the stroke is ≤ 1.53 or ≤ 1.13.
5. **G-YAW:** still FAIL under A1.4.
6. **Not done:** amend1 A9 `handoff-B.json` was outside this task.


## A1 re-screen (helper b-a1, 00:57-01:10; amend1 A1-A3, not R1)

- Script `RR/n13/gear/scripts/n13/gear/n13_b_a1.py` (reuses `n13_b_slider` read-only, the s1b P1F crops, the d9 deposit model and the s1b stalled set-down model). Gate lines `s1/gate-lines-a1.txt` (also appended to `s1/gate-lines.txt`); log `s1/a1-run.log`.
- **Hand-off `RR/n13/gear/s1/handoff-B.json`**, sha256 `9d5ae182270009f29c6945a282b9c93e507921c1f2fcb291d8bb9146ec3618cd`. BR and BL are mirror-identical (skin 10.622 / 10.621).

| A9.1 field | B value |
|---|---|
| Head section | Bar 4.76 (X) x 2.45 (Y, capture axis) x 0.60, corner r 0.20. Flat underside ledge r <= 2.309, then a 45 deg end chamfer leaving 0.30 at the corners. Printed head-down. |
| e / g | e: 0.15 CAD, 0.173 d9 max. g: 0.15 CAD; d9 0.114 / 0.1455 / 0.173; v2 0.107-0.208. |
| Chamber / outer | Inner 5.06 x 2.75 (r 0.35); outer 6.10 x 3.79 (r 0.87): law 3.79 PASS. Visible tube OD 2.80 / bore 1.75 from the gland 7.527 to the step-out (skin + 0.30 = 10.922), then a 45 deg cone. |
| L | Extrema 5.731, land centres 5.251, minimum land separation 4.771. |
| Tilt | d9 3.455 deg PASS; v2 4.152 deg (<= 4.5). |
| Yaw | r_end 9.890 (front tyre centre), theta_max 4.640 deg. Free yaw at d9 max +-4.636 deg moves the tyre 0.799 mm: PASS. v2 +-5.603 deg (0.966 mm) FAIL, sensitivity only. The lead's b >= g/tan(theta) gives 4.26; translation play and the corners need 4.76. |
| Stop stack | Ledge (head bottom at extension) 12.778, cap underside 15.778, tube top 16.578, **roof 16.728**. |
| No-stall sequence | Hung-tyre slider ratio 0.676 (the slider holds). The bogie levels first (0.260 gf < 3.352 gf). Stalled push ratio 1.418 > 1. Residual 0.000. G-EXTEND 2.414 at L 4.771. |
| Pocket | 6.30 x 3.99 (r 0.97). Round Dia 3.00 throat, then the 45 deg cone. Flat bridged roof; a gable would add 1.995. |
| Key | 0.60 x 0.60, radial at the inboard-aft corner arc; groove +0.10. 180 deg, wrong hand, and wrong hand at 180 deg: each 0.531 PASS. |
| Roof Z | 16.728 |
| Box | XY half extents 3.573 x 2.418 PASS; Z FAIL. |

**Gate results**

| Gate | N12 | Design | Negative controls |
|---|---|---|---|
| G-YAW | 0 (static) | PASS 4.636 deg | Round head 90 deg FAIL; half bar 10.69 deg FAIL |
| G-TILT | — | PASS 3.455 deg | Half-L 6.885 FAIL; +0.10 guide 5.442 FAIL |
| G-EXTEND | FAIL (0 travel) | PASS 2.414 | Half separation 1.320 FAIL; CG -0.866 X 1.800 FAIL |
| G-SEAT-SEQ / stall | — | PASS 1.418 | mu 0.60 0.946 FAIL; L/2 0.712 FAIL |
| G-GLUE-SEP | — | PASS 2.127 | Flash 0.350 FAIL |
| CHAMBER-LAW | 2.80 FAIL | PASS 3.790 | R4 2.80 FAIL |
| G-INSTALL | 0 FAIL | PASS 0.531 | Symmetric key 0.000 FAIL |
| G-RETAIN | FAIL | CAD PASS 0.200; d9 **FAIL** 0.154 | Head 2.15 FAIL; no ledge FAIL |
| G-WALL-S | — | d9 min **FAIL** 0.114 < 0.12 | 0.10 intrusion FAIL |
| ROOF | — | **FAIL** 16.728: +1.128 over 15.6, +0.728 over the 16.0 box | Lead's A1.3 sketch (ledge 11.50) has a -0.384 floor-to-cone wall, so it is not buildable |
| LOCALITY | PASS | **FAIL** (Z) | K-BUMP2 FAIL |
| P1F WALLS | PASS | **FAIL**: the cone breaches the belly skin (0.000 at Z 11.47) | Through-hole FAIL |

Every negative control above FAILed as required (NEGATIVE CONTROL OK).

- P1F walls are >= 0.45 only from Z 12.07 and >= 0.52 from Z 12.17 (BR) / 12.12 (BL). Roof walls are 4.42.

**Verdict: FAIL, so the A2 stop rule applies (stop before slicing).**
- The F3 stroke that fits is 1.272 under the 15.6 roof and 1.672 under the 16.0 box. Both are below the 2.25 floor, so F3 is also a no-go.
- **Limiting item:** the A1.4 yaw needs a 4.76 bar, which needs a 6.10 x 3.79 chamber outer. A support-free 45 deg step-out from the visible Dia 2.80 tube to that outer consumes 1.86 of height above skin + 0.30. The cone also breaks through the belly skin below Z 12.07.
- If the head is set to the d9-passing width 2.542, the outer becomes 3.882 and the pocket 4.08, which is worse.
- **Not run:** S-HEIGHT, G-VIS-OWNER, BOGIE-DIR / G-STOP at cocked extremes, drag strap, G-ATTACH and the stand socket (outside the B-screen box).

## amend2 re-screen (b-a2, replacement builder, 26 Dec 14:22–15:00; amend2 B1+B2, B3 not needed)

- Script `RR/n13/gear/scripts/n13/gear/n13_b_a2.py` (reuses `n13_b_slider` read-only, the s1b P1F crops, d9, the a1 stalled model). Log `s1/a2-run.log`; gate lines `s1/gate-lines-a2.txt` (also appended to `s1/gate-lines.txt`). Python: scratch venv `RR/n13/gear/venv`.
- **Hand-off `s1/handoff-B.json` sha256 `a147a177065288dfee61a5933f79670988fcc63ddb5f7382447b542a147aa570`**; the a1 file is kept as `s1/handoff-B-a1.json` (9d5ae182…18cd). Pocket solids `s1/pocket_BR_a2.stl` / `pocket_BL_a2.stl` (watertight, one body, 159.6 mm³ each, body frame; BL re-exported with its winding fixed: an earlier BL file was inside-out, the gate lines are unchanged).

| B2.7 field | Value (BR = BL mirror) |
|---|---|
| r_end | **9.890** governing: level/table front tyre. Hang pose (seat/G-STOP ±0.5) max is 9.704, so level is used because it is larger. The lead's 10.6 is the distance from the pin, not from the leg axis. |
| θ_max / θ_free / θ_install | 4.640° / 4.028° at the ruled 0.18 gap (d9 0.173: 3.875; CAD 3.354; v2 0.208: 4.666) / 0.60 budget. Total **4.628 ≤ 4.640**, tyre move 0.798. |
| a | **2.78**: head **5.56 × 1.60 × 0.60**, r_c 0.20. Exact convex-fit reader; lead law 0.9798 ≤ 0.98. The underside is a flat ledge to r 2.549 with a 45° end chamfer to 0.30. |
| Sections | Chamber 5.86 × 1.90 (r 0.35). Tube long section 6.90 × 2.94 (r 0.87). Pocket 7.10 × 3.14 (r 0.97). Key 0.60 radial at the inboard-aft corner, groove +0.10. |
| Flare start | **Z 11.86 measured** (skin + 1.238), the same on both hands. The search took the first Z where every pocket flare row to the full section + 0.3 is ≥ 0.52 to the skin and above it: min 0.529. a1's "0.52 from 12.17" was read on a1's cone from 10.92, so it does not apply here. |
| Flares | Pocket: Ø3.00 to 11.86, then a circular 45° cone r = 1.50 + (z − 11.86), clipped by the pocket section; full section at 14.582. Tube: OD 2.80 to 11.86, cone r = 1.40 + (z − 11.86). The 0.10 horizontal offset and common start make the flare the seat. Below the skin, as in s1. |
| Chamber floor | Head bottom at extension **13.957**. The floor cone meets the chamber walls at 14.195. |
| L / L_max | Land centres **6.430** (extrema 6.910, minimum land separation 5.950) / **6.830**. |
| Stack | Compression land 16.957, tube top 17.757, eaves (L_max + 0.15 tip) 18.307, **gable ridge 19.877** (≤ 20.5). Tip at nominal 0.55. Z2 not needed. |
| Datum | Tube pushed home on the pocket flare along the inboard cone generatrix with the inboard long flat pressed. Because the start is common and the offset is horizontal, the cone and the flat touch together. This gives the axial datum and the yaw datum. Rod head-top-to-pivot is 13.457 (pivot 3.500 ± 0.020). The deposited seat is to be read on the slices. |
| Box | Half X 3.973 / Y 1.993, Z 10.321–19.877: **PASS** (X ± 4.5, Y ± 2.5, Z 7.0–20.5). |
| Mass | Moving 0.9946 g (head 4.71 mm³, 0.0059 g). Table CG (184.133, 13.745, 3.717). G-EXTEND worst e_xy (−0.689, +0.585). |

**Gates (N12 candidate FAILs every N13 mechanism gate on the stroke-0 precondition; LOCALITY N12 PASS as required)**

| Gate | Design | Controls (all FAIL → NEGATIVE CONTROL OK unless noted) |
|---|---|---|
| G-YAW | PASS 4.028 + 0.60 = 4.628 ≤ 4.640 | s1 double-D 11.542; round head 90°; datum removed 4.028 + 2.234 = 6.262; install 0.61 |
| G-TILT | PASS 2.982° (ruled 0.18), v2 3.445° | half-L 5.949; +0.10 guide 4.633 |
| G-EXTEND | PASS 2.910 (minimum land separation 5.950) | half separation 1.622; CG −1.61 X 1.800 |
| G-SEAT-SEQ / stall | PASS 1.766, residual 0.000; hung-tyre hold 0.843; levels first 0.260 < 2.293 gf | L/2 0.887 OK; ruled locked-hang residual 2.40 OK; **μ 0.60 (s1b helper control) 1.177: NEGATIVE CONTROL BROKEN**, because the lock μ is now 0.706; T-STANCE controls not run |
| G-SEAT-LOAD | PASS 7.230 mm² CAD / 6.758 d9 | 0.875 |
| G-RETAIN | PASS capture X 1.755 CAD / 1.709 d9 | round Ø1.60 −0.225; ledges removed −0.300 |
| G-WALL-S | Walls PASS (0.497 d9 / 0.462 v2). Running gap: ruled band 0.120 PASS; **d9 v1 0.114 FAIL** (unchanged from a1) | 0.10 intrusion; wall −0.15 |
| G-GLUE-SEP | PASS 2.127 | flash 0.350 |
| G-INSTALL | PASS 0.531 (180°, wrong hand, wrong hand 180°) | symmetric key 0.000; s1 pocket fit 2.019 |
| P1F walls (CAD) | PASS both hands. Min enclosed 0.494 at Z 11.82: the s1 Ø3.00 mouth lip, unchanged; read it on the slice. Flare min 0.534; roof 5.895 | pocket +0.10 toward the skin 0.394; through-hole 0; a1 cone |
| LOCALITY | PASS | K-BUMP2 X 4.9; ridge 21.1 |

**Verdict: CONDITIONAL.** Geometry and every B gate pass in CAD and at the ruled band, and no fallback was needed. Open items:
1. **G-WALL-S running gap at d9: 0.114 < 0.12.** This follows from the ruled 0.15 per side, the same as in a1. A 0.156 CAD gap would give d9 0.120–0.179, but that is the lead's call, not a builder edit.
2. **θ_install is the 0.60 budget, not a read.** The G-YAW margin at the budget is 0.012°. The flats need a combined deposited flatness ≤ 0.054 over 5.16 on the G1 and P1F slices. A d9 full-range bound of 0.059 per flat would give 1.31° and fail.
3. The μ 0.60 helper control is broken, as above.

**Deviations and assumptions:**
- r_end uses the larger of level and hang (conservative). The hang-pose tyre radius 3.55 was assumed; it affects only the informational hang values.
- The chamber floor is the a1 head-chamfer cone floor, not a flat floor. A flat floor at the full section would put the head bottom about 0.24 higher.
- The insertion path of the 6.90-long tube past the Ø3.00 mouth is not screened here. The G-INSTALL key test is axial only.
- No slicing and no P1F edit.

## amend4 recompute (b-a4 builder, 26 Dec 14:43; script R13/gear/scripts/n13/gear/n13_b_a4.py; log s1/a4-620-run.log, gate lines s1/gate-lines-a4-620.txt)

- The ruling was applied as written: gap 0.16/side (d9 0.124/0.1555/0.183), rod Ø1.43, throat 1.75 (wall 0.525), head 6.20 × 1.58 (fixed). Sections: chamber 6.52 × 1.90 r0.36, tube 7.56 × 2.94 r0.88, pocket 7.76 × 3.14 r0.98, key at the inboard-aft corner.
- **Yaw:** θfree(0.183) = 3.640° (lead 3.644°). θmax is 4.640°, so the θ_install allowance is 1.000°, or a combined flatness ≤ 0.101 over the 5.80 straight. The CAD flat is 2a − 2r_c = 5.80; the lead wrote 5.82.
  - The d9 full-range fallback bound gives 1.166°, which fails, so a per-layer G-code read is required. The reader spec is in handoff.theta_install_deg.reader_spec.
  - Controls: double-D, round head, datum removed, a2 head + 0.60, and an install read above the allowance. All **NEGATIVE CONTROL OK**.
- **Stack:**
  - Zt 11.86 as ruled; flare walls min 0.529 on both hands. Chamber floor 14.282, so Δ = 0.325.
  - L: centres 6.755, extrema 7.235, minimum land separation 6.275. L_max is 6.830, a spare of 0.075.
  - Compression land 17.282, tube top 18.082, eaves 18.307 (top unmoved), ridge 19.877 ≤ 19.90. Gable roof; Z2 not needed.
- **Gates that PASS:**
  - G-RETAIN: capture 2.065 CAD, 2.042 d9.
  - G-WALL-S: d9 minimum 0.124 ≥ 0.12 (closes the a2 item). v2 0.117 is sensitivity only.
  - G-TILT: 2.896° at d9 0.183.
  - G-EXTEND: 3.038.
  - G-SEAT-SEQ via gate_seat_seq(): ratio 1.862, f_level 0.260 < f_compress 2.151 gf, residual 0. μ_lock 0.745 (INFO).
  - G-SEAT-LOAD: 7.46 mm² d9.
  - G-INSTALL: 0.531 for each wrong orientation.
  - G-GLUE-SEP: 2.127.
  - P1F walls: minimum enclosed 0.494 (Y, unchanged), flare minimum 0.534, roof 5.892. Fore/aft walls are 1.508 BR and 1.503 BL, ≥ 0.52, so **B10.1 is not needed; the head stays at 6.20**.
  - LOCALITY: half X 4.300 (aft, key groove), Y 1.990, Z 10.32–19.877.
  - Pocket STLs pocket_B?_a4_620.stl: watertight, one body, +169.790 mm³.
- **FAIL 1, INSERT (limiting):**
  - The 7.56 tube swept up the axis through the ruled mouth (Ø3.00 to 11.86, then the 45° cone) has a minimum clearance of −2.896. The long section cannot pass the Ø3.00 neck or the cone; any pocket that narrows below the section blocks insertion from below.
  - The control (a2 Ø3.00 full-height mouth) fails as required.
  - INFO: a full-section mouth through the skin gives 0.100 (PASS). However, it opens a 7.76 × 3.14 slot in the belly beyond the 3.40 collar and loses the flare-seat datum. This needs a lead ruling: a split tube, a glued flare or a slot cover.
- **FAIL 2, BOGIE-DIR(cocked), amend1 A1.5 law as applied to W in amend3:**
  - BLG base world band 1.719–2.571 (hang.json, pitch 10.25 to 9.70), minus the tilt of 2.896, gives **−1.177 < +0.5**. Passing needs tilt ≤ 1.219°, which means L ≥ 17.20 at 0.183.
  - Controls (half-L, +0.10 guide) fail as required.
  - INFO for the lead: when hung, the head sits on the 45° floor cone at both X ends (span about 5.90). The cock is then bounded by the d9 seat error, 1.146°, which gives BLG 0.573 (PASS). This is not the ruled law.
- **CONTROL BROKEN, G-TILT +0.10/side guide:** 4.473° ≤ 4.5. The longer L absorbs it, the same pattern as B9's μ 0.60. It was not retuned; the lead decides.
- INFO: the amend2 B1.4 lead law at a = 3.10 is 0.9829 > 0.98.
- Not run: the T-STANCE +0.08 residual and +0.08 cap-spacer controls, and the θ_install G-code read (airframe builder).
- handoff-B.json v3 sha256 8aa669038d18282da958a52b8099c09806fecfd4013e08d723543de06ec33c82. The a2 copy is kept as handoff-B-a2.json (a147a177…).
- **VERDICT FAIL** (INSERT, BOGIE-DIR(cocked)).

## amend4 B13 (B13–B15 CAD try, 2026-12-26 14:57, script R13/gear/scripts/n13/gear/n13_b_a4b.py)
Handoff v4: R13/gear/s1/handoff-B.json sha256 2ccddbd3150c8440b49de7a631c547ccc64b45c4a73cf18a9d8ac7dc8f0c4c96 (v3 kept as handoff-B-a4.json, 8aa66903…). Gate lines: s1/gate-lines-b13.txt; log s1/b13-run.log.
**VERDICT FAIL**. Two items limit it: P1F walls, and the BOGIE-DIR(cocked) controls are BROKEN.
- **B13 pocket.** Full-section 7.76×3.14 pocket (r 0.98 + key groove) straight from the skin to a flat bridged roof at 18.082. The neck, cone and gable are deleted. Y span 3.140; overlap and bridge are the slicer's read.
  - Pocket solids: s1/pocket_BR_b13.stl (sha c09d9a84766e…) and pocket_BL_b13.stl (efc08c609591…). Both watertight, 1 body, vol 209.025, Z 9.388–18.082.
  - Locality: half X 4.300, Y 1.990, Z 10.321–18.082. PASS, controls OK.
- **Walls (CAD ≥0.52): FAIL, min 0.469 on both hands** at [181.383, ±14.531, 11.72]. This is the fore-outboard mouth lip where the belly slopes about 25°: a straight pocket through a sloped skin leaves a wedge.
  - Roof 5.715.
  - Fore/aft reader rewritten to use end-cap points (|x_loc| > straight half). The minimum is the same point.
  - Controls (offset 0.10, grown 0.40, through-hole) all FAIL → OK.
  - I did not change the mouth exclusion (skin + 0.52). The lead must rule this item: a mouth chamfer or a local skin thickening (P1F, airframe builder).
- **INSERT:** 0.100 PASS. Ø3.00-neck control −2.896 FAIL → OK.
- **G-FLUSH:** the tube is cut on the skin surface (deviation 0.000), gap 0.100 per side. PASS. Controls (0.20 proud, gap 0.20) FAIL → OK.
- **ROOF-DATUM:** CAD spread 0.000. The deposited read is pending (airframe builder).
- **G-COCK-ADMIT (B14):**
  - Contact model: the first try used 45° cone contacts and gave no admissible state. The CAD seat is the flat extension ledge (the chamfer and the cone are offset by the gap), so the model uses seat-edge contacts ±2.80 (head flat 5.60) plus the throat land at −6.755, with μ 0.40 everywhere.
  - Also fixed: φ = 0 was never sampled.
  - Result: the gravity line at the seat is −3.110..−2.974 in every case, outside the 2.80 half-span fore. The seated state is never admissible; admissible τ is +0.05..+1.25 only (front-down).
  - **BOGIE-DIR(cocked) design: BLG min 1.769 world PASS.**
  - **All 5 controls BROKEN:**
    - zero-moment 0.512 PASS;
    - head 3.00: 1.769;
    - half-L: 1.769;
    - seat error 0.15: 1.769;
    - +0.10 guide zero-moment: 0.512.
  - So this gate cannot discriminate in this geometry: the CG lies beyond the seat whatever the head size. I did not retune the gate or its controls. The lead must rule.
  - The zero-moment control misses by 0.012 (1.719 − 1.207 seat error).
  - B14.5 pad re-angle: not triggered, because the design BLG is ≥0.5. G-STOP/G-FREE/G-R/G-LIFT were not re-run.
- **Unchanged from v3, PASS:** G-TILT, G-EXTEND, G-SEAT-SEQ, G-SEAT-LOAD, G-GLUE-SEP, G-RETAIN, G-INSTALL, G-YAW.
- **Open:**
  - θ_install G-code read (spec in the handoff);
  - T-STANCE +0.08 controls not run.

## amend4 B16 (B16–B18 CAD try, 2026-12-26 15:05, script R13/gear/scripts/n13/gear/n13_b_a4c.py, env YSH=0.10)
Handoff v5: R13/gear/s1/handoff-B.json sha256 f3a62307ab641e33e88e6210409d8090cdb6df5cfd40a0ef088579815a058f97. The v4 file is kept as handoff-B-v4.json (2ccddbd3…). Log: s1/b16-run.log; gate lines: s1/gate-lines-b16.txt.
**VERDICT FAIL. Limiting item: P1F walls 0.469 < 0.52 CAD on both hands, unchanged by the B16.1 shift.**

**B16.1: pocket, tube and gear moved 0.10 inboard** (|Y| 13.160 → 13.060).
- The crop and old-socket removal stay on the v4 axis.
- Locality is judged in the fixed world box: half Y 2.090, X 4.300, Z 10.321–18.082. **PASS**, controls OK.

**Walls: min 0.469** at [181.547, ±14.531, 11.722]. Roof 5.785.
- The diagnostic shows this is not a pocket-position wedge:
  - The minimum point sits 0.52 above the skin, exactly at the vertical mouth-exclusion boundary.
  - The local skin slope is 25.4°, and 0.52·cos 25.4° = 0.470 = the reader minimum.
  - With points ≥ skin + 0.60 (INFO only, exclusion not changed) the minimum becomes 0.539.
  - Any vertical pocket wall through this sloped skin reads 0.469 at the 0.52 boundary. The wall reaches 0.52 at 0.576 above the skin.
- The v4-position control reads 0.469, so it FAILs, but it is **NON-DISCRIMINATING**: it equals the v5 value. The other wall controls are OK.
- The B16.4 fallback (a 0.10 interior pad) is out of my scope: a P1F edit is the airframe builder's.
  - It cannot change this minimum either, because the minimum is the normal distance to the **outer** skin.
  - So under B16.4, B → no-go (Y2), unless the lead rules on how the mouth exclusion is measured: a vertical 0.52 band against a skin-normal 0.52.

**INSERT:** 0.100 PASS. The neck control reads −2.896, so it FAILs: control OK.

**G-FLUSH:** recut on the shifted outline, deviation 0.000, gap 0.100 per side. PASS. Controls OK.

**B17 BOGIE-DIR(cocked):**
- BLG min 1.769 PASS.
- The old 5 controls are retired with their values: 0.512, 1.769, 1.769, 1.769, 0.512.
- New controls, all through the same function, all FAIL → OK:
  - K-B17a: 0.469;
  - K-B17b: 0.469 (mirror = CG x and gravity x both mirrored; admissible τ −1.25…−0.05);
  - K-B17c: −0.837 (gravity line −2.52…−2.66, seated in 54/54 cases).
- The gravity line per case is printed: offset 2.974–3.110 against half-span 2.80, margin ≥ 0.174.
- INFO: the maximum admissible BLG is 3.296, not 3.82 as the ruling expects. The cases at the base band top (2.571) only admit τ ≤ 0.70.
- G-STOP at τ +1.25 is pending (A1.5).

**G-ROBUST:** 2.974 ≥ 2.95 PASS, margin 0.024. Perturbed: 2.874 against 2.850. The CG-0.20-aft control reads 2.774, so it FAILs: control OK.

**G-VIS-OWNER (BLG rear tyre to belly ≥ 3.50):** not re-measured here. This script has no tyre/belly read. It is listed in the slice reads.

**Pocket STLs:** pocket_BR_b16.stl (38c4011b4e2e…) and pocket_BL_b16.stl (a8e21c2309ee…). Both watertight, 1 body, vol 209.750.

**Handoff:** slice_reads_b18 carries the B18 list.

**Unchanged and PASS:** G-TILT, G-EXTEND, G-SEAT-SEQ, G-SEAT-LOAD, G-GLUE-SEP, G-RETAIN, G-INSTALL, G-YAW.

**Open:** θ_install G-code read; T-STANCE +0.08 controls.

## amend4 B19 (final CAD try, 2026-12-26 15:18, script R13/gear/scripts/n13/gear/n13_b_a4d.py)
Handoff v6: R13/gear/s1/handoff-B.json sha256 72b75e2614ee7d55ab9ff5e84fd633444bf67e24f3cf1214495881ce2953ceec. v5 is kept as handoff-B-v5.json. Log: s1/b19-run.log; gate lines: s1/gate-lines-b19.txt.
**VERDICT FAIL → no-go under B19.4.** Strictly, the walls read below 0.52 outside the band.

**Y shift:** the B16 0.10 inboard shift is **kept**. Leg axis |Y| is 13.060; the box stays fixed on 13.160.

**Wall datum (B19.1).** A point is in the mouth band when its height above the skin, measured along the local skin normal, is < 0.52. That height is (z − skin)/√(1+|∇skin|²), with the gradient taken by central difference 0.05 on the crop skin.

**Walls outside the band:**
- BR min **0.52000**; BL min **0.51995**, at [181.841, ±14.621, 11.82]. Roof 5.785.
- The minimum sits exactly on the band boundary. Its closest neighbour is the outer skin at the band-edge foot ([181.841, ±14.851, 11.355], distance 0.520/0.519). The read is therefore the band width itself.
- The shortfall is ≤ 5e-5, which is griddata-linear skin against the mesh skin. It is a tautology of the datum, not a thin wall.
- No other surface comes closer: side, fore/aft and roof all read 0.520 / 5.785.
- I did not change the threshold or the band. Under B19.4 this is "< 0.52 outside the band" → no-go. **The lead must rule on whether a band-edge self-read counts.**
- With the band measured strictly (excluding the outer skin within 0.52 of the band edge), the design would pass. That is not applied.

**Controls (both hands):**

| Control | Reads | Result |
|---|---|---|
| K-B19a, 0.40 groove 0.40 outboard | 0.400 | FAIL → OK |
| K-B19b, skin inner brought to 0.45 at the min point (r 0.30 intrusion along the wall-to-skin normal; a local form of the "thinned skin") | 0.450 / 0.451 | FAIL → OK |
| K-B19c, wall leaned 25° | G-LIP 38.9° | FAIL → OK |
| Old offset-0.10 control | 0.519 | FAIL → OK |
| Old grown-0.40 control | 0.518 | FAIL → OK |
| Through-hole control | 0.000 | FAIL → OK |
| v4-position control | — | retired (B19.3) |

The offset-0.10 and grown-0.40 controls fail only by band-edge noise, so they are now **non-discriminating**.

**G-LIP:** 63.9° on both hands, ≥ 45° **PASS**. The expectation was 64.6°; the minimum is at [181.975, ±14.63].

**Unchanged from v5, PASS:** INSERT 0.100, G-FLUSH, locality, B17 BOGIE-DIR 1.769 with K-B17a/b/c OK, G-ROBUST 2.974 with its control OK, and the mechanism gates.

**Pocket STLs:** pocket_B?_b19.stl, identical to b16 (38c4011b4e2e…, a8e21c2309ee…).

**slice_reads_b18** now also lists:
- the deposited wall ≥ 0.45 outside the 0.52 normal band;
- G-LIP on the deposit.

**Open:** θ_install G-code read; T-STANCE +0.08 controls.

## B20 reader check (v6 geometry, no CAD change, 2026-12-26 15:33, script n13_b_a4e.py)
Final handoff: R13/gear/s1/handoff-B.json **version "6-final", sha256 2cd22d12d4c1e6f65683b26f23e096ceff6c4f82592f5cc3a82b3017b107a40c**. The pre-B20 v6 is kept as handoff-B-v6.json (72b75e26…). The status file R13/gear/s1/B20.status reads **B20 PASS**. Log: s1/b20-run.log.

**Reader.** The P1F crop is split into the outer skin (faces with normal z < −0.3 lying on the skin ray surface within 0.03) and every other surface.
- Reads to the outer skin of ≤ 0.52 + 0.001 are the closed band and are excluded. The 0.001 is a read tolerance, disclosed here.
- Reads to every other surface (and to control voids) count from the skin up, with no band.
- The v6 band-edge reads 0.52000 / 0.51995 are recorded as INFO.
- **Minimum non-band wall:** 0.521 on both hands, at [180.995, ±13.65, 11.37], to the outer skin outside the band.
  - Disclosure: this read sits just past the 0.001 tolerance, so it is still essentially band-edge.
  - The genuine minimum to non-skin surfaces is BR 1.397 at [187.775, 11.49, 10.07] and BL 0.826 at [181.975, −11.49, 10.12]. The two hands are asymmetric in the P1F interior.
  - Roof 5.785. WALLS PASS on both hands.

**Controls (both hands; each must read ≤ 0.50):**

| Control | Reads | Result |
|---|---|---|
| K-B20a, 0.40 groove | 0.400 | FAIL → OK |
| K-B20b, inner surface pushed to 0.45 at the nearest non-skin pair | 0.450 / 0.451 | FAIL → OK |
| K-B20c, pocket shifted 0.947 (BR) / 0.376 (BL) toward the nearest non-skin neighbour | 0.450 | FAIL → OK |
| K-B19c, acute lip | G-LIP 38.9° | FAIL → OK |
| G-LIP design | 63.9° | PASS |

- The first run's K-B20b read 0.000 (the intrusion sphere was aimed at the outer skin and swallowed the mouth rows). I re-aimed it at the non-skin pair. Its log label still carries the old wording.
- The offset and grown-pocket controls are retired (v6 values 0.519 / 0.518; under the B20 reader 0.521, so they would be BROKEN).

**Verdict: CONDITIONAL.** Every B gate PASSES in CAD. Still open:
- θ_install (G-code read);
- the T-STANCE +0.08 controls;
- the B20.3 slice reads for the airframe builder: deposited non-band wall ≥ 0.45, G-LIP on the deposit, roof datum ≤ 0.04, G-LIFT, K-NECK, S-STAND.

**Pocket STLs:** pocket_B?_b20.stl, identical to b16/b19.
