# N14 lead ruling: extended gear in the real post-lift-off position (BINDING)

Inputs: BRIEF-N14.md, N14-gear-research.md, N14-critic.md (S01–S08), N14-chal.md (C01–C04), N14-def.md (D01–D10), and my
N14-lead-review.md (L1–L7). Precedents: S13 amend1 A3 (stand), amend3 W1.6 (W flare), amend4 B13/B17/B20, amend5 C13/C15, and
N13-lead-close C16.

**Owner request.** "Gear not in correct position." The visible errors are leg extension and the nose leg; stations and bogie
attitude are right.

**Scope.** Only what the owner sees:
- main leg length (chrome and axle drop);
- the main fork joint that defeated N13;
- the main track (it comes free with the joint fix);
- the W lower slab;
- one bounded nose attempt.

Not in N14:
- wheel dishing S04: deferred to N15 with its numbers, because it touches all 22 tyres and every pivot gate;
- belly loft (S07b);
- stations;
- bogie attitude targets.

## 0. Own measurements behind this ruling (R13/gear/g8b/run6/stl/body, trimesh)

**Gland and fork Z.**

| Hand | Gland Z | Fork top Z | Static bare chrome |
|---|---:|---:|---:|
| WR | 7.674 | 7.474 | 0.200 |
| BR | 7.527 | 7.327 | 0.200 |

This confirms D01 and the critic S01 root cause: `LINK_DZ = 0.20`.

**Root cause of the N13 joint tilt (new finding).**
- The WR fork prints with its inboard paddle face on the bed at Y 30.74. The rod axis is at Y 31.14, only **0.40** from the bed face.
- The fork "stub" therefore prints as a **D-section clipped by the bed**: at Z 6.5 it spans Y 30.74–31.89, not the full Ø1.49
  (30.395–31.885).
- The Ø0.80 socket (radius 0.40) is **tangent to the bed plane**. Its bed-side wall is 0.00 on W and 0.05 on B (BR paddle Y
  12.61–14.71, axis 13.06).
- The rod overhangs the fork by 0.345 inboard (0.40 − 0.745).
- This explains the g7 taper (−2.4…−4.2° on one flank) and the zero deposited pin clearance on 3 of 4 hands. It was the first-layer
  squish of a hole touching the bed, not the reader.

**Paddle geometry.**
- The paddle is full-thickness (WR Y 30.74–32.54 = 1.80; BR 2.10) from Z ≈ 1.5 to ≈ 5.3.
- Above that only the D-stub and the forward torque-link remain:
  - WR link at Z 6.5–7.2: X 166.0–167.3.
  - BR link at Z 6.5–7.2: X 182.8–184.2.
- The paddle centre is outboard of the rod axis by **0.50 (W)** and **0.60 (B, incl. the 0.10 receiver shift)**. This is exactly the
  critic S07 track excess: bogie |Y| W 31.64 against AC 31.14; B 13.66 (N13) against AC 13.16.

## 1. Settled definitions (frozen once; no later re-definition)

**D1 Visible chrome.**
- Definition: along the leg axis, the gland plane (lowest Z of the white tube at r ≤ OD/2) minus the yoke top (highest Z of the fork
  alloy within 1.5 mm of the axis), in the stand-settled extended state.
- Value: chrome = static bare + measured stop-to-stop travel.
- Read the CAD value and the deposited value. Deposited data:
  - vertical parts: layer Z;
  - sideways fork: in-layer path extents through the d9 deposit model.
- This is the critic's photo endpoint "gland → yoke/link top".

**D2 Axle drop.**
- Definition: the body-frame change in mid-axle Z from the table pose (all tyres down, solver) to the stand-settled pose.
- Read on wheel-component centres, not object matrices.

**D3 Attitude.**
- Read world and body `atan2(ΔZ, ΔX)` of the front-to-rear **axle centre vectors**, not matrix elements.
- This fixes the board's 4° label error (D03).
- **The envelope is the full reachable set**, enumerated over all of:
  - both guide-cock extremes at the deposited gap;
  - stand pitch 9.70–10.25 (N13 source);
  - both endpoints of the stop/seat sector;
  - joint pitch α with both signs.
- An endpoint may be excluded only by a contact proof in the same S1 run. This settles C01 (sector, not seat ± joint).

**D4 Joint seat α.**
- Definition: the rod's foot face is a CAD-exact flat annulus. Rest it on the deposited upper envelope of the fork boss's top face
  (path centrelines ± half bead width, d9 model). α_pitch is the tilt of the resting plane in body XZ; α_roll is the tilt in body YZ.
- The pin must not touch the socket in the seated pose (deposited radial clearance ≥ 0.02 all round). If it touches, the pin sets the
  angle and the gate FAILS. No fitted centres.

**D5 Owner camera and photos.**
- Use only the critic's solved cameras:
  - `R14/critic/owner_n14_cam.json` (RMS 3.19 px);
  - `photo_cams_5.json`.
- Measurements use per-object ID masks with no coincident faces and the published clip (1/2000).
- An occluded hand is reported as "unknown", never as a pass.

**D6 Cost convention (one convention for every cap).**
- Packed XML prediction time (prep-inclusive), XML mass and net colour changes (C04).
- Model-only times are INFO only.

## 2. Mains (W and B): numbers, files, functions

New code goes in `AirbusA380/scripts/n14/gear/` and starts as copies of the n13 files. N13 stays untouched.

### R1. Leg length (chrome and drop)

Targets come from the critic §5 bands; the five-photo matched source is N14-critic §4.1/4.2.

| | W | B |
|---|---|---|
| Stroke | **2.98**: floor and flare lowered **0.28** inside the tube. Flare start 15.684 → **15.404** ≥ amend3 W1.6 minimum 15.40. Guide L 9.081 → 8.801; cock atan(0.366/8.801) = 2.381°. | **2.95**: `B["FLOOR"]` 14.282 → **13.732**. Minimum land separation 6.275 → 5.725; G-EXTEND screen 2.993·5.725/6.275 = 2.73 ≥ 2.0. |
| Static bare (`LINK_DZ`, now per gear) | **0.72** | **0.75** |
| Extended chrome | **3.70** (band 3.45–3.85) | **3.70** (band 3.55–3.90) |
| Gland | 7.674 unchanged | 7.527 unchanged (critic S06 band 7.30–7.60) |

- **P1F and P2 receivers do not change.** The floors are inside the gear tubes (C02/D06). Check P2 and P1F by hash.
- Files and functions:
  - W: T3 regeneration (`n14_w_t3.py`, a copy of `n13_w_t3.py`), floor and flare −0.28.
  - B: `n14_parts.py: b_parts()`, B dict `FLOOR`/`STROKE`.

**Prescreen selection (before any slice; not a second try).**
- B stroke is the smallest value in **[2.95, 3.10]** that gives G-GAP ≥ 4.10. Then `LINK_DZ_B = 3.70 − stroke`.
- W is 2.98 unless the S1 CAD/deposit-model W envelope leaves < 0.10° margin. In that case use **W 2.70** (T3 unchanged) with
  `LINK_DZ_W = 1.00` (chrome 3.70, drop 2.70 disclosed −0.30 = 1.1 px).

### R2. Joint: face-seated yoke boss on a re-centred fork (replaces the N13 pin-in-D-stub)

All changes are in `n14_parts.py: fork()` and the rod builders. Every fork change applies to WR, WL, BR and BL (mirrored for the left
hands).

**1. Re-centre the fork on the rod axis.**
- Translate the N12 lower (paddle, eye, stop pads, links) by **dy = −0.50 (W) and −0.60 (B)** inboard on the R hands; mirror for L.
  The B value replaces `YSH` for the fork; the tube keeps its 0.10.
- The bogie moves with it. The track becomes **W |Y| 31.14 (AC 31.14)** and **B 13.06 (AC 13.16)**. This is S07, at 0 g.
- The paddle bed face then lies at **Ys − 0.90 (W) and Ys − 1.05 (B)**. The rod disc (r 0.745 or 0.715) is fully backed, with no
  D-clip.

**2. Yoke boss.**
- Shape: a solid alloy block in the fork, X [Xs − 1.30, Xs + 1.30] (2.60), full paddle thickness in Y, from Z 5.0 up to
  **Z_J = ZG − LINK_DZ** (W 6.954; B 6.777 at stroke 2.95).
- Fusion: it unites with the paddle and the forward link stub.
- Cut everything above Z_J. Cut the link where it would intrude on the rod cylinder + 0.05.
- Visual: the side silhouette at the yoke stays about 2.6 wide, as N13's stub + link (166.0–168.6). This is the real yoke at the
  piston foot.

**3. Rod.**
- Run it round (Ø1.49 / Ø1.43, kept per S05) from the head down to **Z_J**. It is longer by 0.12 (W) and 0.15 (B).
- Its flat foot face, printed as the rod's top layer (axis-vertical, head-down), seats on the boss top face.
- Pin: **Ø0.64 × 0.80** on the rod (`PIN_D` 0.70 → 0.64).

**4. Socket.**
- Size: **Ø0.76** (radial CAD clearance 0.06) × 0.90 deep (0.80 + 0.10 end relief), coaxial in the boss.
- Mouth chamfer 0.08 × 45° as a glue trap.
- Walls: Y (1.80 − 0.76)/2 = **0.52** W and 0.67 B; X 0.92. All are ≥ 0.52 CAD.
- **Glue on the pin only. The face is assembled dry and pressed 60 s.**
- G-GLUE-SEP: the joint sits 0.72 / 0.75 below the gland in compression (≥ 0.50).

**5. Stop pads re-centred per hand.**
- W: the no-joint reachable world envelope is centred at **+8.50 ± 0.05** (the centre of the A1.5 window +5…+12).
  - From the g8b endpoints, the expected changes are **WR +0.19°** and **WL +0.57°** relative to g8b.
  - Allowance at W 2.98: envelope width 0.408 + 0.55 + 2·2.381 = 5.72°, so α ≤ **0.64°** per sign. Over the 1.49 face span that means
    Δ ≤ 0.0166 mm.
- B: the body sector is centred at **12.00 ± 0.05** (band 11.0–13.0). Then BOGIE-DIR and G-ROBUST must still pass.
- Keep the BL 5.50 and BR 5.60 seat flats and the run6 per-hand bores (C8).

### R3. W lower slab (S03)

- Change: in `n14_parts.py: w_parts()`, clip the N12 graft below **Z 9.80**. Only the round T3 barrel shows from Z 7.67 to 9.80.
- Effect: removes material from the white part, 0 changes.

### R4. Not done on the mains

- No split gland and no one-piece lower (C01 option 3).
- No axis-vertical fork reprint (C01 option 2).
- No scissor links, shims, springs or wheel dishing.
- No stand redesign.

## 3. Nose (one bounded CAD screen, then fold into the single P1F slice or fall back)

The critic S02 source gives the five-photo targets: rake −0.2° (band ±2.0), straight, chrome 3.77–4.32, drop +3.11..+3.30.

**Geometry.**
- Vertical axis at **X 24.85, Y 0** (AC).
- Rod **Ø1.20**, bore Ø1.52 (0.16 per side). Visible white barrel **Ø2.56** (wall 0.52).
- Gland **Z 7.00**. Table axle Z 3.175. Stroke **3.30**: static chrome 0.65, extended 3.95.
- Guide L **≥ 11.0** (gland 7.00 → chamber floor 18.00). Cock atan(0.32/11.0) = 1.67° ≤ the 2.0 rake band.
- Keyed head **2.20 × 1.20 × 0.60** (anti-yaw) in a chamber 2.52 × 1.52.
- Compressed head top 21.90; cap to 22.70.
- The tube section around the chamber is ≥ 3.56 × 2.56 and sits flush in a new P1F receiver with a full-section mouth (B13 pattern).
  P1F must hold material to Z ≥ 22.90 at the axis; the challenger's rays found skin at Z ≈ 48.
- Lower part: a straight rod to the same face-seated yoke boss (pin Ø0.50 / socket Ø0.62). Axle Ø1.20 at X 24.85, carrying the N12
  nose wheels (5.315 spacing).
- N12 nose doors stay on P1F. Any drag brace or lamp that crosses the sliding interface is omitted and disclosed (C03).

**Files.** `scripts/n14/gear/n14_nlg.py`; P1F cut in `scripts/n14/air/n14_p1f_nose.py`, a copy of `n13_p1f_pocket.py`.

**Pass conditions (every one is needed to fold into the P1F slice).**

| Gate | Limit |
|---|---|
| G-NLG-RAKE | [−2.0, +2.0]° on the reachable set |
| Straightness | \|ΔX\| ≤ 0.25 over Z 3.2–13.0 |
| G-NLG-CHROME | 3.70–4.25 |
| G-NLG-DROP | 3.00–3.50 |
| Walls | ≥ 0.52 CAD to every neighbour (B20 semantics plus non-skin surfaces) |
| Insertion | swept path clear |
| G-EXTEND | ≥ 2.0 at μ 0.40 (deposited moving mass, both stand pitches) |
| Compression | P∥ − 0.40(\|R1\| + \|R2\|) − W∥ > 0 at nose share 0.32 N, including one-tyre contact at ±2.625 |
| Table stance | 22 tyres within 0.0185; residual ≤ 0.010; pitch ≤ 0.05°; roll ≤ 0.01° |
| P1F cap | ≤ 21:55 / 244 g / 195 |

**Controls (each must FAIL its predicate).**
- N12 nose: +9.3°, kink ΔX 1.53, chrome 0.07, drop 0.
- Straight nose with stroke 0: fails drop by 3.0.
- Guide L 5.5: cock 3.3°, fails rake by 1.3.
- Round, unkeyed head: fails yaw.
- +0.08 cap spacer: fails stance.
- Filled mid-guide nib: fails G-WALL-S and extend.

**Fallback.**
- F-N1: the nose stays N12, hash-identical, static. The board discloses chrome −3.88, rake +9.3° and the 34.6° kink.
- A static vertical rebuild is offered to the owner as N15. It is not executed.

## 4. Stand

- **s4a + 0.70 column**, required because B > 2.50 (amend1 A3).
- Height check: belly 55.27 + 0.70 = 55.97 ≤ the 56.50 limit (N13 R6 source).
- S-HEIGHT screen at B 2.95: 42.97 − 0.983·2.95 + 0.70 = **40.77 ≥ 40.50**.
- Gates: S-HEIGHT, tip-over ≥ 22.5°, G-LIFT v4b/K-NECK (0.10 peg / 0.30 other), and G-TAILSTRIKE ≥ 2.00 on packed and blend.
  All are swept over slide, pivot and yaw with both CGs.
- The critic's 4.50 neck distance is INFO only, not a gate.
- File: the stand builder in `scripts/n13/air` → `scripts/n14/air/n14_stand.py`, column parameter only.

## 5. Gates (sourced limits; each control must FAIL by the stated margin)

| Gate | Limit (source) | Controls that must FAIL |
|---|---|---|
| **G-CHROME** (D1) | W [3.45, 3.85]; B [3.55, 3.90] (critic §5, five photos) | • N12 0.20 (−3.25)<br>• N13 run6 2.90/2.60 (−0.55/−0.95)<br>• N14 with `LINK_DZ` 0.20 → 3.18/3.15 (−0.27/−0.40)<br>• W `LINK_DZ` +0.30 → 4.00 (+0.15) |
| **G-DROP** (D2) | W [2.95, 3.40]; B [2.80, 3.20]. Critic §5. The W floor is 3.00 − 0.05, the owner-camera sub-pixel allowance at 3.72 px/mm: 0.19 px. | • N13 W 2.70 (−0.25)<br>• B floor raised 0.30 → 2.65 (−0.15) |
| **G-GAP** (B) | 3D minimum from rear-tyre to local belly ≥ **4.10** (critic §5, five-photo median 3.43 projected) | • N13 run6 3.74 (−0.36) |
| **G-TRACK** | W \|Y\| [30.89, 31.39]; B [12.91, 13.41]. AC §2-2-0 ± 0.25, about 0.9 px at the owner camera (L1). | • N13 forks, no dy: 31.64 / 13.66 (+0.25 / +0.25) |
| **G-STATION** | X within 0.25 of AC (L1) | • WLG planted 1.0 aft |
| **G-ATT** (D3) | W world reachable within **[+5.0, +12.0]** (A1.5). G-STOP sector W [17.5, 19.5], B [11.0, 13.0] body. B BOGIE-DIR ≥ +0.5 and G-ROBUST ≥ 2.95 (B17). | • K1: N13 g8b WR sideways socket → 4.585 (−0.415)<br>• K2: 0.05 edge lift planted on the boss face → α 1.92° → W fails by ≥ 1.2°<br>• K3: pads un-centred (g8b WL) plus measured α → fails low |
| **G-JOINT-SEAT** (D4) | Pin clearance ≥ 0.02 deposited (functional: the pin must not set the angle). α_roll within G-JOINT-VIS ≤ 0.10 mm / ≤ 0.5 px (C15, visibility). | • socket Ø0.64, zero clearance: pin contact → FAIL<br>• socket shifted 0.10 toward the bed: wall 0.42 < 0.45 → FAIL |
| **G-WLG-BARREL** | Z 8.0 / 8.5 / 9.0 / 9.5: dX ≤ **3.05**, dX/dY ≤ 1.15. Source: critic S03, photo barrel Ø1.8–2.1; model floor T3 OD 2.85 + 0.20 bead allowance. | • N13 WL-tube 3.60 (+0.55) |
| Carried and re-read | • G-STROKE<br>• G-WALL-S ≥ 0.12 printed<br>• G-RETAIN<br>• G-INSERT/ASM<br>• G-YAW/TILT<br>• **G-EXTEND ≥ 2.0** (R7; reaction arm bound to the registered guide axis, C02)<br>• G-SEAT-SEQ/LOAD<br>• G-GLUE-SEP ≥ 0.50<br>• G-FIT 0.08–0.20<br>• G-FREE<br>• G-R ≥ 3.0 at μ 0.40<br>• G-PIN (C15)<br>• walls ≥ 0.45 deposited<br>• T-STANCE/N-SHARE 0.32–0.41 N<br>• G-GND | N13 controls as ruled, re-planted to fail at the new reach:<br>• W cap spacer +0.20 → stroke above the band<br>• G-TILT with the guide land removed (≈ 28°)<br>• mid-guide nib +0.10 → gap 0.033 < 0.12<br>• half-L G-EXTEND 1.67 < 2 |
| **C1-MATCH** | ≤ 1e-4 outside the approved regions. The approved regions are: the eye bore r ≤ r_bore + 0.005 (C13); the boss/link cut zone Z > 5.0 within 1.5 of the axis; and the rigid dy translation, compared after removing it. | • 0.03 side-face bump<br>• 0.05 shift |
| **Caps** (D6) | • gear ≤ 4:15 / 48 g / 95<br>• P1F ≤ 21:55 / 244 / 195<br>• stand ≤ 1:45 / 30 / 0<br>• kit ≤ 68 h / 920 g / 800 / 4 colours<br>No cap changes. | • the old mixed-P0 plate (6:24 / 85.47 / 192) |
| **KIT-ID** | Per-plate hashes frozen from the S3 slices, independent of the packer list (C04/D08) | • stale G1A, P0A and C1 members substituted one at a time; each must FAIL |

**Reader freeze.** All readers and controls are committed and hashed at the end of S1, before any slice. A reader edit after that is a
failure of the try.

## 6. Ordered fallbacks

1. **F1 (pre-slice selection, inside the one try).**
   - B stroke is the smallest value in [2.95, 3.10] that meets G-GAP.
   - W 2.98 → W 2.70 with `LINK_DZ` 1.00 if the W margin is < 0.10°.
2. **F2 (nose).** Static N12 nose, disclosed (F-N1).
3. **F3 (stand).** If the +0.70 column fails a stand gate, B goes to 2.50 on unchanged s4a with `LINK_DZ` 1.20 (chrome 3.70).
   - The B drop (−0.30) and gap (≈ 3.84 < 4.10) residuals are disclosed on the board.
   - B ships in this state **only by owner choice**.
4. **F4 (deposit).** Any deposited main gate failing on any hand makes that gear a no-go (W F4 / B Y2) and goes to the owner board.
   No further tries (C16 precedent).
5. **F5.** If both mains fail, N12 stays published (kit-n12 e62fb58e).

## 7. Builder steps and time boxes (one try per item)

| Step | Who | Time box | Content |
|---|---|---:|---|
| S1 | Gear builder | 3.0 h | • `n14_parts.py` / `n14_w_t3.py` per R1–R3<br>• CAD and deposit-model prescreen of every gate and control in §5<br>• F1 selection<br>• reader freeze |
| S2 (∥ S1) | Second builder | 2.5 h | • Nose screen §3 (CAD and force)<br>• pass → nose plus P1F cut; fail → F-N1 |
| S3 | Gear and airframe builders | 1.5 h | One slice each of:<br>• G1W, G1A, P0W, P0A<br>• P1F, only if S2 passed; otherwise hash-identical<br>• STAND (+0.70)<br>• P2 hash check only |
| S4 | Builders | 2.0 h | • Deposited gates, assembly, table stance, stand sweep<br>• all controls |
| S5 | Builder | 1.5 h | • `pack_n13.sh` → kit-n14 with KIT-ID controls<br>• board<br>• README/REVIEW: observed vs limit labels, the 4° fix |

Total wall time is about 10 h (S1 ∥ S2).

## 8. Acceptance board (VALIDATION evidence)

**Owner camera** (`owner_n14_cam.json`, 1423 × 457): N12 as published | N14 as built (deposited geometry, stand-settled), same crop
and materials. Per gear, list:
- chrome in mm and px;
- drop;
- B gap;
- attitude from the axle vector;
- nose rake and chrome, or "static, disclosed".

Also show the margins to each band.

**Five photos** (TO2, TO4, TO3, APP1, APP2; `photo_cams_5.json`): photo | N12 | N14 at the matched camera, with gear crops at 2.5×.
- Hub residuals in px.
- The yellow N14 axle markers must land on the real hubs within the critic's per-photo spread.

**Table:** an N14 render with 22 tyres down, plus the stance numbers.

**Disclosed residuals (expected):**
- W yoke top 4.20 above the axle against a real ≈ 3.2;
- W drop 2.98 against the 3.32 median;
- the wheel dish (N15);
- the aft belly −0.93.
