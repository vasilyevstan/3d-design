# N14 FINAL ruling: amendments to N14-lead-ruling.md (BINDING)

Inputs: N14-vote-chal.md (C01–C03), N14-vote-def.md (V1–V3), N14-vote-critic.md (changes 1–3, MISSING 1–3),
R14/nose/PREP.md, R14/gear/PREP.md. All three votes were ACCEPT-WITH-CHANGES.
Only the items below change. Everything else in N14-lead-ruling.md stands. No new scope, no cap changes, no gate is widened.
**Autopilot rule:** the owner is away. Any item marked "owner choice" goes on the owner board and is **not shipped**. N12 stays
published (F5) until a complete N14 passes.

## A1. Drop datum (settles def V1, chal C02, gear PREP 2)

Three quantities are now kept apart. Each band is bound to the quantity its source measured.

| # | Quantity | Reader | Limit and source | Status |
|---|---|---|---|---|
| Q1 | **Oleo travel**: the measured stop-to-stop travel, head on the floor stop → head on the gland stop. CAD in S1, deposited in S4. | `chrome_cad` / the travel reader. This is the same number D1 uses (A10). | **G-DROP**: W [2.95, 3.40], B [2.80, 3.20]. The critic's §5 bands are stroke and extension bands; its vote table compares stroke to them. The W floor of 2.95 is the critic's 3.00 minus 0.05 (0.19 px at 3.72 px/mm, under the 4.09 px airframe-only registration RMS, A6). | **Gate** |
| Q2 | **Absolute mid-axle displacement** from the table pose to the stand pose. This was the old D2. It includes the bogie swing: N12 is already 0.746 W / 0.537–0.543 B (def V1, gear PREP; chal 2.10 mm axle-to-pivot offset). | `n14_pose_post.py` on wheel-component centres | None. INFO, reported on the board. | INFO |
| Q3 | **Axle-position likeness**: N14 hub residual against the real hubs at the owner camera and the 5 matched photos, same locked camera (A6). | Board reader, §8 | Per gear and per photo, the N14 hub residual must be ≤ the N12 residual + 1.0 px (no regression). The value is reported against the critic's per-photo spread. | Gate (no-regression) |

- D2 in §1 is renamed Q2 and is INFO.
- G-DROP in §5 reads Q1.
- Nothing is subtracted after slicing.

## A2. Strokes (settles critic change 1, chal C02)

**B stroke = 3.10. One value, no selection loop.**
- Numbers:
  - `B["FLOOR"]` = 13.582 (14.282 − 0.70);
  - `LINK_DZ_B` = 0.60, so chrome 3.70;
  - Z_J (the yoke flare top) = 7.527 − 0.60 = 6.927.
- Why 3.10:
  - It is the only value in the ruled [2.95, 3.10] window that clears G-GAP ≥ 4.10 on both reviewers' readers: chal 4.134 (sampled), critic 4.220 (BVH) at |Y| 13.06.
  - At the A9 track 13.16 the tyre sits 0.10 further outboard, under a higher belly, so the gap only grows.
  - 3.05 passes only on the critic's reader (4.171), against about 4.08 interpolated from the chal reader.
- Checks:
  - G-DROP: travel 3.10 is inside [2.80, 3.20].
  - G-EXTEND screen: 2.70 ≥ 2.0 (chal).
  - S-HEIGHT: 42.97 − 0.983·3.10 + 0.70 = **40.62 ≥ 40.50** (def).
  - B chamber wall: 0.519 CAD at both floor extremes (chal).
- **G-GAP reader, settled once:** exact BVH triangle-to-triangle minimum. Tyres come from the measured wheel components in the same
  settled contact solve as Q1–Q3, against the unchanged P1F (hash 63a3f276…). Vertex sampling is INFO only.
- If B fails G-GAP or G-DROP at 3.10 in S1, B is no-go and goes to the board. There is no second value.

**W stroke = 2.98** (flare start 15.404 ≥ 15.40), `LINK_DZ_W` 0.72, Z_J 6.954.
- The "< 0.10° margin" switch is deleted.
- W 2.70 fails G-DROP by 0.25 (it is the travel control in A5). It is **owner choice only**: board, not shipped.

**Fallbacks F1 and F3 (B 2.50 on the old stand) are owner choice only.** Under autopilot both go to the board.

## A3. Joint seat (settles chal C01; replaces R2.2–R2.5)

**Contact.**
- The fork boss top carries **two lands**, X ∈ [Xs − 1.25, Xs − 0.70] and [Xs + 0.70, Xs + 1.25] (centres ±0.975, span 1.95), full
  paddle Y.
- Between them, |x| < 0.70, the boss top is relieved **0.10** deep. This relief takes the socket mouth.
- The land tops are one straight perimeter segment each, with no seam (seam set to the far paddle corner, `seam_position` painted).

**Rod foot (yoke flare), new.**
- The rod ends in a flare: Ø1.49 / Ø1.43 at Z_J, widening at 45° in X to **2.50** at Z_J − 0.505, then 0.10 straight. The foot face
  is at **Z_J − 0.605**. Foot Y = rod Ø (1.49 W / 1.43 B).
- Printing: the rod prints head-down, so the flare widens upward in print, a 45° overhang with no support. The foot face is the
  top layer, a flat top surface.
- The flare is the visible yoke. D1 "yoke top" = Z_J, so chrome is unchanged at 3.70.
- G-GLUE-SEP is now measured to the foot face (0.72 + 0.605 W; 0.60 + 0.605 B) ≥ 0.50.
- The boss top moves to Z_J − 0.605 (W 6.349; B 6.322). The boss still starts at Z 5.0. Cut the link above the boss top.

**Pin and socket.**
- Pin: **Ø0.62 pilot × 0.80** on the foot face.
- Socket: **Ø0.76 × 0.90**, radial CAD 0.07.
- No mouth chamfer. The glue relief is a groove, Ø0.86 over socket depth 0.30–0.60.
- Socket walls: W 0.52 / B 0.57 bed side (bed at Ys − 0.95, A9); X 0.92 CAD.
- Deposited: pin clearance ≥ 0.02 all round including the groove; walls ≥ 0.45.

**Clocking.**
- Assemble in the fixture with both foot X-ends flush to the boss X-ends, within 0.05.
- G-CLOCK: fork-to-rod yaw ≤ **1.00°**. Source: the amend4 G-YAW allowance 1.000.
- Read in the fixture on the deposited pair before glue.

**Pads.**
- Shift W from the run6 **deposited contact sectors** (WR 18.11–18.62, WL 17.73–18.30), so that the full no-joint reachable world
  envelope is centred at +8.50 ± 0.05.
- Expected shifts: **+0.110 WR / +0.460 WL** (chal). This replaces +0.19 / +0.57.
- Joint allowance: 0.539 / 0.509°. Over the 1.95 land span this means the land-pair differential must be ≤ 0.0183 / 0.0173 mm.
- B: sector centre 12.00 ± 0.05, unchanged.
- G-ATT reads the deposited land pair against the CAD-flat foot face (D4 with "boss top" → "two lands").

## A4. Stand tip limit (settles chal C02)

- TIP ≥ **18.0°**. Source: the s4a functional limit (chal). The 22.52° s4a value was an observation and is now INFO.
- Screen at +0.70: 22.35° (chal); re-read on the final deposits.
- Control: the same reader with the base first-layer footprint scaled 0.60 about the column axis. It must read ≤ 16.0°. The builder
  sets the scale before the freeze, so the control fails by ≥ 2.0°.
- No base change.

## A5. Controls (replace the §5 entries; all must FAIL on the same reader)

| Gate | Controls |
|---|---|
| **G-DROP** (Q1 travel) | • Zero stroke: 0 (fails by 2.95 / 2.80)<br>• N13 deposited W 2.761 (−0.19) and B 2.400 (−0.40)<br>• W 2.70 (−0.25)<br>• High plant: W floor −0.50 → 3.48 (+0.08); B floor −0.20 → 3.30 (+0.10) |
| **G-ATT** | • K1 kept as a stale-run6 failure. No old numeric margin is required.<br>• **K2:** a 0.070 wedge across the loaded land pair → 2.06° (chal 2.005° at 2.00), must fail on W.<br>• **K3 replaced:** one W pad sector shifted **+0.90°** from its settled centre → no-joint high 12.341 (fails at α = 0). The old un-centred K3 is INFO.<br>• Def's −1.00° shift (low 4.640) is added as K4. |
| **G-EXTEND** | • W: the **0.90 mm guide plant** → 0.963–0.964 (chal)<br>• B: half L → 1.50 at 3.10<br>• Half-L on W is deleted (reads 4.40)<br>• The mid-guide nib is a **G-WALL-S** control: 0.10 bead intrusion → 0.033 < 0.12. It is not an extend control. |
| **G-LIFT** | **v4d** (amend1 A5): full slide and angle sweep, 0.10 peg / 0.30 other clearance, with its intermediate-stroke control. v4b is not used. Hash it at the freeze. |
| **G-JOINT-SEAT** | • Socket Ø0.62 (zero clearance) on the swept deposited pin → contact, FAIL<br>• Socket 0.10 toward the bed → wall < 0.45, FAIL |
| **G-CLOCK** | Fork clocked 2.0° → FAIL |

## A6. Camera provenance (settles def V2)

- Correct the label: `owner_n14_cam.json` is fit on 12 points, 6 of them N12 gear hubs. RMS 3.19 px overall, **4.09 px on the 6
  airframe points**. It is not airframe-only.
- In S1, refit once on airframe-only landmarks:
  - the 6 existing points plus ≥ 4 unchanged airframe points (e.g. the inner and outer nacelle inlet centres and the HTP root
    leading edge);
  - hold out 2 airframe points.
- Lock the refit camera if the held-out RMS is ≤ 5.0 px; otherwise keep the old camera, relabelled.
- Gear hubs are scored, never fit.
- The 5 photo cameras are unchanged.

## A7. Nose (amends §3 with the nose PREP facts)

1. **Grip.** The tube hangs in open bay air from Z 7.0 to 19.88. This matches the real NLG.
   - Extend the white tube upward as a solid spigot to **Z 27.5**, giving 7.62 of P1F engagement over Z 19.88–27.5 (P1F is solid to
     45.77).
   - Raise the chamber floor to **Z 19.50**, so guide L = 12.5 and cock is atan(0.32/12.5) = 1.47°. Compressed head top 23.40; cap to
     24.20.
   - Receiver: 0.05 radial clearance, plus 3 axial crush ribs (0.30 wide, 0.06 interference) in two bands, Z 19.88–21.0 and
     26.4–27.5.
   - The rake reachable set includes the rib tolerance of ±0.036 per side over 6.5. The screen expects ≤ 1.92°.
2. **N12 socket.** In `n14_p1f_nose.py`, first fill the N12 socket cavity solid: X 26.25–29.2, Y ±2.0, Z 19.88–24.95.
   - Then cut the receiver with the long side of the **3.56 section along Y** (X 23.57–26.13).
   - Delete or retarget the NSOCK collar and Blocker-N. Trim Blocker-NBAY to exclude the tube + 0.52.
   - Wall ≥ 0.52 CAD to every neighbour.
3. **Inverted-V feature** (Z 16.9–19.88). Cut it only within the tube prism + 0.30 and keep the rest. Remnant sheet ≥ 0.45.
4. **Wheel spacing.** Use **5.142** (measured, Y ±2.571). The 5.315 in the ruling is a typo. The N12 wheels move +0.15 to the axle at
   X 24.85 (G-STATION).
5. **Yoke.** The critic's coaxial collar replaces the Ø0.50 pin:
   - the rod seats **1.00** deep in a Ø1.28 socket, collar OD **2.28** (wall 0.50);
   - glue with both nose wheels on the table (the stance fixture sets axle roll);
   - G-NLG-RAKE reads the rod and barrel axis only.
6. **Taxi light.** Keep it as a printed relief, 1.85 × 0.70 × 0.30, on the fixed white barrel at Z 7.30–8.00, above the gland.
   - It costs 0 colour changes.
   - It does not cross the sliding interface.
7. **F-N1 (static nose) is owner choice only.** If the nose screen fails, N14 with a static nose goes to the board and is not
   shipped.

## A8. Board additions to §8 (critic change 3)

Add to the board:
- **Projected BLG rear-tyre daylight below the belly CL:**
  - owner camera ≥ **2.50 mm / 9.0 px** (N12 −0.30 / −1.1);
  - APP2 ≥ **3.50 mm** (photo 4.24).
  - Blocking.
- Chrome visible on all 5 matched photo crops.
- Q1, Q2 and Q3 listed separately per gear (A1).
- The camera provenance line (A6).
- If applicable, the F-N1 numbers: −3.88 mm / −13.7 px chrome, +9.3° rake, 34.6° kink.
- Every failing margin.
- The deferred list with the S04 N15 numbers locked:
  - rims Ø2.90 main / Ø2.75 nose;
  - 0.36 annular dish around a Ø1.05–1.10 hub;
  - aft belly −0.93;
  - W yoke 4.20 against 3.2.

## A9. B fork dy (gear PREP 1)

- Targets: **B |Y| = 13.16** (AC §2-2-0) and **W |Y| = 31.14** (AC).
- Reference part: the **N12 lower** (`N14_FORK_DY_*` applied to it).
- R-hand values, mirrored: **dy_W = −0.50, dy_B = −0.60**. B replaces YSH for the fork; the tube keeps its 0.10.
- B bed lands at Ys − 0.95. The "13.06" and "Ys − 1.05" in R2.1 are void.
- G-TRACK reads 13.16 ± 0.25.

## A10. D1 travel (gear PREP 3)

- D1 chrome = static bare + the **measured stop-to-stop travel** (Q1). It is not the ruled stroke parameter.
- The builder wires `chrome_cad` to the travel reader before the freeze.
- The prep's WR axle vector, world 7.84° against the board's 3.84°, confirms the D03 4° label fix. The board uses axle vectors only.

## Steps and time

- S1 (3.0 h) and S2 (2.5 h) are unchanged in length.
- S1 adds A3, A5, A6, A9 and A10 before the freeze. S2 adds A7.
- Total is still about 10 h. One try per item. F4/F5 stand.
