# N14 gear builder report: S1, S3, S4 (stopped at F4)

## Verdict

**F4 applies to both mains (W and B).** Both gears are no-go. With both mains failed, F5 applies: N12 stays published (kit-n12 e62fb58e).

The failing gate is the deposited **G-JOINT-SEAT pin clearance** on all four hands (limit ≥ 0.02):

| Hand | Deposited socket | Deposited pin | α | Clearance | Result |
|---|---:|---:|---:|---:|---|
| WR | 0.720 | 0.712 | 0.448° | −0.002 | FAIL |
| WL | 0.720 | 0.712 | 0.097° | 0.003 | FAIL |
| BR | 0.720 | 0.712 | 0.044° | 0.004 | FAIL |
| BL | 0.720 | 0.712 | 0.067° | 0.003 | FAIL |

Why it fails:
- The fork prints the Ø0.76 socket with its axis horizontal. It deposits as 6 open layers × 0.12 = 0.720 tall.
- The rod prints the Ø0.62 pin upright. It deposits at 0.712 × 0.692, area 0.389 against 0.302 in CAD.
- Clearance is about 0. The pin would set the joint angle, which the ruling forbids.

A second deposited failure: **G-WALL-S WL** wall 0.449 < 0.45. That alone makes W F4.

I stopped there. The pivot gates (pivot12), G-STOP-SECTOR, G-ATT, T-STANCE, the stand sweep and G-LIFT were not run.

## S1 (CAD, frozen)

- All S1 CAD gates PASS and 0 controls are broken (s1/gate-lines-s1.txt).
- B screen: BR and BL PASS. G-ROBUST BR has a margin of 0.007.
- Readers frozen in s1/FREEZE.txt (fbf5d969…).

amend1 applied:
- **M3, X-only slots ±40°.**
  - W bed wall 0.52 CAD, d9 0.462. Full-round control 0.412 → FAIL.
  - B: the ruled Ø0.86 full round cannot fail on the 0.57 wall, so that line is INFO. The control is scaled to Ø0.96 (d9 0.412) → FAIL.
- **M2, C1-MATCH.**
  - Gate reads 3e-6…1.3e-5 with the zone = prism + 0.005 plus the ruled cut above the land tops.
  - Disclosed: without the ruled cut, the N12 lower above Z zt reads 4.6 because that material is removed by ruling.
  - Bump and shift controls → FAIL.
- **M4, cameras on the same 12 airframe points.** A6 10.66 px is primary; the old camera 16.92 px is secondary. The Q3 board read was not reached.

## S3 slice (one try, s3/run1, sliced.3mf c6c927fc…)

| Plate | Time | Mass | M620 changes | G-code sha256 |
|---|---|---:|---:|---|
| G1W | 1:15:21 | 16.03 g | 39 | baf78e95… |
| G1A | 1:07:28 | 12.99 g | 21 | f48670ed… |
| P0W | 0:05:28 | 0.27 g | 0 | b07ea2ca… |
| P0A | 0:51:25 | 11.20 g | 21 | dcbc9634… |
| C1 | 0:15:21 | 1.78 g | 0 | d0e2d4b4… |

Gear cap: 3:19:42 / 40.49 g / 81 changes, within 4:15 / 48 g / 95 → PASS.

## S4 deposited gates that passed before the stop

- G-STROKE: W 3.001, B 3.120.
- G-DROP and G-CHROME: W 3.722, B 3.721.
- G-WALL-S: WR, BR and BL pass.
- G-RETAIN.
- G-JOINT-SEAT walls ≥ 0.48.
- D4 seat pitch ≤ 0.448°. Deposited roll is up to 2.79° on B, reported only.
- θ_install tube half ≤ 0.150°.
- G-ASM.

## Reader defects seen on the deposit (frozen; reported, not edited)

- **G-JOINT-SEAT bed-shift control on W** reads 0.460, BROKEN. The deposited bed wall is 0.56 against 0.52 CAD because of first-layer and 0.12 quantisation.
- **G-CLOCK W**: missing layers, so no reading.

## Files

- s1/: FREEZE.txt, gate-lines-s1.txt, cam/cam_m4.json
- s3/run1/: plates, sliced.3mf, s4-pass1.log, deposits.pkl
- scripts: AirbusA380/scripts/n14/gear (uncommitted)


## Try 2 (amend2 P1-P5 + P4a) - FINAL NO-GO (F4 both mains; F5 N12 stays published)

Time 03:18. Slice s3/run2 (sliced.3mf c66b20a5...), S4 read with N14_S1=t2. Reader freeze t2/FREEZE.txt dca63c1a127c.

**Changes (limited to amend2):** pin Ø0.54 (screen Y 0.044 / X >= 0.058; INFO 2D stepped fit 0.013-0.023 disclosed); W chamber -0.02/side
(N14_W_CH_SHRINK, both W hands; P0W keeps run1 bytes); P3 bed control (socket 0.24 toward the bed must read <= 0.40); P4 G-CLOCK part
term (<= 1.00, 2.0 deg control); P4a/P5 G-JOINT-VIS on the deposited table-set assembly (yaw = part + 1.15 deg, D4 pitch, roll 0, pin
float (socket-pin)/2, worst sign; owner A6 + 5 photo cameras; controls total yaw 3.0 deg and B glued at 2.79 deg roll).

**Plates (run2):** G1W 1:15:21 / 16.03 g (4fc8ba8a...), G1A 1:07:28 / 12.99 g (82051716...), P0W 0:05:28 / 0.27 g (b07ea2ca... = run1),
P0A 0:51:24 / 11.20 g (24f5b0ba...); C1 delivered = run1 d0e2d4b4... (run2 bdf394b0 differs by slicer path order only, identical inputs).
Gear cap 3:19:41 / 40.49 g / 81 changes <= 4:15 / 48 / 95 PASS.

**Failing deposited gates:**
- G-WALL-S WL wall 0.449 < 0.45 at Z 15.49 (bore band below the chamber; WR mirror 0.497). P2 shrank the chamber, not this band, so run1's value repeats.
- G-JOINT-VIS all four hands at TO3_A6EDC: 1.89 / 1.62 / 1.37 / 1.43 px (<= 0.5), in-plane 0.135 / 0.119 / 0.099 / 0.105 (<= 0.10).
  Pre-read on run1 (pin float 0.004): WR 0.995, WL 0.726, BL 0.574 px FAIL, BR 0.463 PASS -> the 1.15 deg assembly yaw alone fails W and BL.
- Not read after the stop: pivot12 / G-STOP-SECTOR / G-ATT, T-STANCE, stand sweep, G-LIFT v4d.

**Controls:** all listed controls read NEGATIVE CONTROL OK (3.0 deg yaw, B 2.79 deg roll, P3 0.320, clock 2.0 deg, wall thinned, head grown).

**Deviations / disclosures:** the G-JOINT-VIS reader and FREEZE were written during S4 (freeze after the run2 read, no edits in between);
t3 d9-min gap 0.104 (deposit reads 0.139-0.140 PASS); G-TILT half-L standalone control broken in CAD (group control fails);
old G-CLOCK datum-insets reader 'missing layers' on W (as run1); C1 slicer nondeterminism; old socket chord reader overstates near the mouth.

**Owner board:** board/owner-board-N14-try2.png 46fe424b... (A N12 / B N14 stand / C table + numbers + choices).

Gate lines:
    GATE G-CAP-GEAR G1W+G1A+P0W+P0A 3:19:41 / 40.49 g / 81 changes (<= 4:15:00 / 48 g / 95) -> PASS
    GATE G-STROKE WR deposited: floor 16.514, cap land 20.075, head 0.560 -> stroke 3.001 (2.98 +- 0.15) -> PASS
    RETIRED CONTROL G-STROKE WR cap land 0.20 low (amend5 C3.1, compliant variant): 2.801
    CONTROL G-STROKE WR cap land 0.20 high: 3.201 -> NEGATIVE CONTROL OK
    GATE G-STROKE WL deposited: floor 16.514, cap land 20.075, head 0.560 -> stroke 3.001 (2.98 +- 0.15) -> PASS
    RETIRED CONTROL G-STROKE WL cap land 0.20 low (amend5 C3.1, compliant variant): 2.801
    CONTROL G-STROKE WL cap land 0.20 high: 3.201 -> NEGATIVE CONTROL OK
    GATE G-STROKE BR deposited: floor 13.602, cap land 17.282, head 0.560 -> stroke 3.120 (3.10 +- 0.15) -> PASS
    CONTROL G-STROKE BR cap land read 0.20 low (spacer): 2.920 -> NEGATIVE CONTROL OK
    GATE G-STROKE BL deposited: floor 13.602, cap land 17.282, head 0.560 -> stroke 3.120 (3.10 +- 0.15) -> PASS
    CONTROL G-STROKE BL cap land read 0.20 low (spacer): 2.920 -> NEGATIVE CONTROL OK
    GATE G-STROKE N12-candidate: N12 legs static (one-piece upper/lower glued), stroke 0.000 -> FAIL
    GATE G-WALL-S WR rod/throat running gap deposited: throat min 1.744, rod max 1.453 -> 0.146 (>= 0.12) -> PASS
    CONTROL G-WALL-S WR rod/throat with the CAD throat 0.20 smaller: 0.046 -> NEGATIVE CONTROL OK
    GATE G-WALL-S WR deposited: chamber layers 27, bore layers 8; running gap min 0.140 (Y) / 0.139 (X) (>= 0.12) PASS; wall min 0.497 (>= 0.45) PASS -> PASS
    CONTROL G-WALL-S WR wall thinned 0.15 on the deposit: 0.347 -> NEGATIVE CONTROL OK
    CONTROL G-WALL-S WR head grown 0.10/side (gap - 0.10): 0.039 -> NEGATIVE CONTROL OK
    GATE G-WALL-S WL rod/throat running gap deposited: throat min 1.743, rod max 1.456 -> 0.144 (>= 0.12) -> PASS
    CONTROL G-WALL-S WL rod/throat with the CAD throat 0.20 smaller: 0.044 -> NEGATIVE CONTROL OK
    GATE G-WALL-S WL deposited: chamber layers 27, bore layers 8; running gap min 0.140 (Y) / 0.139 (X) (>= 0.12) PASS; wall min 0.449 (>= 0.45) FAIL -> FAIL
    CONTROL G-WALL-S WL wall thinned 0.15 on the deposit: 0.299 -> NEGATIVE CONTROL OK
    CONTROL G-WALL-S WL head grown 0.10/side (gap - 0.10): 0.039 -> NEGATIVE CONTROL OK
    CONTROL G-JOINT-SEAT WR socket 0.24 toward the bed (amend2 P3, 2 layers): wall 0.320 -> NEGATIVE CONTROL OK (must read <= 0.40)
    CONTROL G-JOINT-SEAT WL socket 0.24 toward the bed (amend2 P3, 2 layers): wall 0.320 -> NEGATIVE CONTROL OK (must read <= 0.40)
    CONTROL G-JOINT-SEAT BR socket 0.24 toward the bed (amend2 P3, 2 layers): wall 0.320 -> NEGATIVE CONTROL OK (must read <= 0.40)
    CONTROL G-JOINT-SEAT BL socket 0.24 toward the bed (amend2 P3, 2 layers): wall 0.320 -> NEGATIVE CONTROL OK (must read <= 0.40)
    GATE G-JOINT-SEAT WR pin clearance deposited: (socket 0.720 - pin 0.618)/2 - 0.80 tan(alpha 0.448) = 0.045 PASS (>= 0.02)
    GATE G-JOINT-SEAT WL pin clearance deposited: (socket 0.720 - pin 0.618)/2 - 0.80 tan(alpha 0.097) = 0.050 PASS (>= 0.02)
    GATE G-JOINT-SEAT BR pin clearance deposited: (socket 0.720 - pin 0.618)/2 - 0.80 tan(alpha 0.044) = 0.050 PASS (>= 0.02)
    GATE G-JOINT-SEAT BL pin clearance deposited: (socket 0.720 - pin 0.618)/2 - 0.80 tan(alpha 0.067) = 0.050 PASS (>= 0.02)
    GATE G-CLOCK WR deposited datum: missing layers -> FAIL
    GATE G-CLOCK WL deposited datum: missing layers -> FAIL
    READ G-CLOCK BR deposited datum: boss X-end mean 1.255 / 1.230, foot X-end 1.248 / 1.250 -> insets 0.007 / -0.020 (flush within 0.05 is the fixture setting); the fork-to-rod yaw is read in the fixture before glue (<= 1.00)
    READ G-CLOCK BL deposited datum: boss X-end mean 1.253 / 1.229, foot X-end 1.248 / 1.248 -> insets 0.005 / -0.018 (flush within 0.05 is the fixture setting); the fork-to-rod yaw is read in the fixture before glue (<= 1.00)
    GATE G-CLOCK WR deposited (P4/P4a part term): foot axis -0.102 vs land line 0.447 -> yaw 0.549 + 0.000 = 0.549 PASS (<= 1.00)
    CONTROL G-CLOCK WR foot rotated 2.0 deg: 2.549 -> NEGATIVE CONTROL OK
    GATE G-CLOCK WL deposited (P4/P4a part term): foot axis -0.101 vs land line -0.495 -> yaw 0.395 + 0.000 = 0.395 PASS (<= 1.00)
    CONTROL G-CLOCK WL foot rotated 2.0 deg: 2.395 -> NEGATIVE CONTROL OK
    GATE G-CLOCK BR deposited (P4/P4a part term): foot axis -0.007 vs land line 0.206 -> yaw 0.213 + 0.000 = 0.213 PASS (<= 1.00)
    CONTROL G-CLOCK BR foot rotated 2.0 deg: 2.213 -> NEGATIVE CONTROL OK
    GATE G-CLOCK BL deposited (P4/P4a part term): foot axis -0.007 vs land line 0.318 -> yaw 0.325 + 0.000 = 0.325 PASS (<= 1.00)
    CONTROL G-CLOCK BL foot rotated 2.0 deg: 2.325 -> NEGATIVE CONTROL OK
    GATE G-JOINT-VIS WR deposited table-set (P4a/P5): yaw 1.699 (part 0.549 + 1.15) pitch -0.448 roll 0 (table) pin float 0.051 -> eye move |d| 0.1358 mm; worst camera TO3_A6EDC: in-plane 0.1352 mm (<= 0.10), 1.894 px (<= 0.5) -> FAIL
    CONTROL G-JOINT-VIS WR total yaw 3.0 deg: worst TO3_A6EDC 2.406 px, in-plane 0.1717 -> NEGATIVE CONTROL OK
    GATE G-JOINT-VIS WL deposited table-set (P4a/P5): yaw 1.545 (part 0.395 + 1.15) pitch 0.097 roll 0 (table) pin float 0.051 -> eye move |d| 0.1214 mm; worst camera TO3_A6EDC: in-plane 0.1185 mm (<= 0.10), 1.623 px (<= 0.5) -> FAIL
    CONTROL G-JOINT-VIS WL total yaw 3.0 deg: worst TO3_A6EDC 2.198 px, in-plane 0.1604 -> NEGATIVE CONTROL OK
    GATE G-JOINT-VIS BR deposited table-set (P4a/P5): yaw 1.363 (part 0.213 + 1.15) pitch 0.044 roll 0 (table) pin float 0.051 -> eye move |d| 0.1001 mm; worst camera TO3_A6EDC: in-plane 0.0990 mm (<= 0.10), 1.368 px (<= 0.5) -> FAIL
    CONTROL G-JOINT-VIS BR total yaw 3.0 deg: worst TO3_A6EDC 1.812 px, in-plane 0.1312 -> NEGATIVE CONTROL OK
    CONTROL G-JOINT-VIS BR glued at the free-seat roll 2.79 deg (P5): lateral 0.2232, worst TO3_A6EDC 2.783 px, in-plane 0.2015 -> NEGATIVE CONTROL OK
    GATE G-JOINT-VIS BL deposited table-set (P4a/P5): yaw 1.475 (part 0.325 + 1.15) pitch -0.067 roll 0 (table) pin float 0.051 -> eye move |d| 0.1054 mm; worst camera TO3_A6EDC: in-plane 0.1045 mm (<= 0.10), 1.430 px (<= 0.5) -> FAIL
    CONTROL G-JOINT-VIS BL total yaw 3.0 deg: worst TO3_A6EDC 1.857 px, in-plane 0.1357 -> NEGATIVE CONTROL OK
    CONTROL G-JOINT-VIS BL glued at the free-seat roll 2.79 deg (P5): lateral 0.2262, worst TO3_A6EDC 2.850 px, in-plane 0.2083 -> NEGATIVE CONTROL OK


## Try 2 — complete S4 (conductor order: run every gate to completion; verdict unchanged: FINAL NO-GO)

Run2 deposits (s3/run2, sliced.3mf c66b20a5; G1W 4fc8ba8a, G1A 82051716, P0W b07ea2ca, P0A 24f5b0ba; cap 3:19:41 / 40.49 g / 81 PASS).
Frozen readers dca63c1a (t2/FREEZE.txt). Wrappers used below are copies or wrappers under s3/run2; no gate, threshold or frozen reader was edited.

| Gate | Result | Values |
|---|---|---|
| G-WALL-S (deposit) | **FAIL WL** | WL 0.449 < 0.45; WR 0.497, BR 0.500, BL 0.501; running gaps 0.131..0.163 PASS |
| G-JOINT-VIS (worst camera TO3) | **FAIL all 4** | WR 1.894 px / 0.135 mm; WL 1.623 / 0.119; BR 1.368 / 0.099; BL 1.430 / 0.105 |
| G-JOINT-VIS owner A6 (INFO, same d) | PASS all 4 | worst over signs: WR 0.247 px / 0.075 mm; WL 0.211 / 0.057; BR 0.197 / 0.058; BL 0.202 / 0.057 |
| pivot12 G-FIT radial 0.08–0.20 | **FAIL WR, WL, BR** | WR 0.077..0.153; WL 0.076..0.153; BR 0.061..0.152; BL 0.084..0.173 PASS; axial 0.140 |
| pivot12 G-R ≥3.0, G-STOP, G-FREE, G-CAP, G-CONCEAL, G-BTA | PASS | R WR 3.32, WL 3.33, BR 3.91, BL 3.82; stops WR 18.62, WL 18.59, BR 12.13, BL 12.08 |
| G-STOP-SECTOR | **FAIL BR centre** | BR 11.95..12.15, centre 12.050 vs 12.00 ± 0.05; WR, WL, BL PASS |
| G-ATT envelope (W) | PASS | WR 5.161..11.889, WL 5.472..11.518 (+5…+12); K1–K4 controls OK |
| BOGIE-DIR(cocked) B | PASS | BLG min world BR 1.675, BL 1.622 (≥ +0.5); K-B17a/b/c FAIL OK |
| G-ROBUST B | PASS | BR 2.957 (margin 0.007), BL 2.958 (≥ 2.95); CG 0.20 aft control FAIL OK |
| T-STANCE R2.5 (table-glued, nominal) | PASS | 22 tyres, max gap 0.0185, pitch +0.0377, roll +0.0040; nose share 15.19 / 12.11 % |
| T-STANCE, land-top error not absorbed (sensitivity) | **FAIL** | axle −land mean: gap 0.0496; +land mean: gap 0.0218, share 5.63 / 2.20 % |
| T-STANCE controls | OK | WR locked 2.7235; WR-A0 −0.08 at 0.0776; **B glued roll 2.79°: gap 0.3728 FAIL OK** |
| G-GND (W, B) | PASS | W 2.215, B 6.494; controls FAIL OK |
| S-HEIGHT / G-STAND-PROP(ab) | PASS | lowest main tyre 40.62 at BL-bogie-A −7° (≥ 40.50); belly 55.95; controls c1–c3, b9, M36 FAIL OK |
| S-AXIS, S-FLEX, STRESS, MASS, TIP | PASS | stand deposit only, unchanged from the airframe builder's s1 reads |
| S-STAND sweep (gear vs stand) | see below | |
| G-LIFT v4d: PEG, RIBS, OTHER | PASS | PEG 0.181, OTHER 0.619 (belly); L1, L2, K-BUMP FAIL OK |
| G-LIFT K-NECK / tip control | see below | |
| G-TAILSTRIKE, extended (display) | PASS | +5.768 at 10.25° hang +0.5 (deposit), ≥ +2.00 |
| G-TAILSTRIKE, compressed | PASS | +2.717 (equal to N12) |
| TAILSTRIKE control: 11.25° compressed | FAIL OK | +1.366 |
| **TAILSTRIKE control: 12.25° extended** | **CONTROL BROKEN (passes)** | +2.865 ≥ 2.00: with the N14 legs extended, 12.25° no longer strikes |
| Q3 hub no-regression | **FAIL 6 of 12 cells** | owner A6: WL 9.13 → 16.04, BL 12.93 → 18.77; TO2 WR 11.26 → 22.57; TO4 BL 40.48 → 44.77; APP1 BL 3.79 → 10.58; APP2 BL 14.52 → 17.69 |
| Q3 control: 0.50 mm hub shift | Reacts | N12 + shift gives 3 FAILs |

Failing gates (final list): WL G-WALL-S; G-JOINT-VIS (TO3, all hands); G-FIT on WR, WL and BR; G-STOP-SECTOR BR centre;
Q3 (6 of 12 cells); the T-STANCE sensitivity case; and the broken TAILSTRIKE 12.25° extended control.

### WL G-WALL-S 0.449: location and cause
- **Where.**
  - Part WL-tube on G1W, one layer at print z 15.494 (0.12 layers), inside the reader's bore band (8.2 .. floor − 0.15 = 16.325).
  - The two surfaces are the inner bore/throat perimeter and the tube's outer perimeter.
  - Point pair (print XY): bore (21.124, 30.675), outer (20.980, 30.262); axis (21.584, 31.53).
  - At 0.01 sampling the minimum is 0.437; the reader samples at 0.05 and reads 0.449.
- **Cause.** The inner perimeter bulges on that single layer.
  - The bore radius along the ray is 0.971, against 0.845–0.849 below and 0.865 above.
  - The outer radius is 1.502, against 1.530. This is the layer where the outer flare begins (outer r 1.55–1.68 above).
  - It looks like a seam/transition artefact on one layer.
  - WR at the same layer: bore 0.879, wall 0.547.
- **Why P2 did not move it.** The −0.02 per side shrink changed only the chamber, Z ≥ floor + 0.30 ≈ 16.78. The throat/bore CAD below the floor is unchanged, so run1 and run2 both read 0.449.
- Scratch scripts: t2/wl_loc_full.py, wl_loc2.py, wl_loc3.py.

### G-JOINT-VIS per camera (t2/jv_a6.py, t2/jv_a6.txt)
- The script executes the frozen helper code unchanged. It evaluates the reader's worst-camera eye move d on every camera, and re-runs the sign set for A6.
- WR |d| 0.136: A6 0.247 px / 0.075 mm; TO3 1.894 / 0.135; TO2 0.332; APP2 0.366.
- WL |d| 0.121: A6 0.211 / 0.057; TO3 1.623 / 0.119.
- BR |d| 0.100: A6 0.168 (signs worst 0.197) / 0.058; TO3 1.368 / 0.099.
- BL |d| 0.105: A6 0.194 (0.202) / 0.057; TO3 1.430 / 0.105.
- The owner camera passes on every hand. TO3 (close side view) fails on every hand; the pin float 0.051 dominates.

### Deviations and disclosures for this pass
- **B BOGIE-DIR/G-ROBUST.**
  - Run with n14_b_screen.py on the t2 parts, using CAD masses.
  - Pads are conservative: sector low end − 12.00 − D4 α. BR −0.094, BL −0.147.
- **Stand sweep, G-LIFT and S-HEIGHT.**
  - Read with the N12 readers on an N14 gear-dep (s3/run2/stand/gear-dep-n14, mk_gear_dep.py):
    - legs from the run2 body STLs (CAD, not deposit), lower translated −stroke;
    - N12 bogies translated (0, dy, −stroke);
    - hang = table rotated to the pivot12 deposited stops.
  - run_shift.py moves the bogie sweep pivot by the same translation. The reader logic and limits are unchanged.
- **T-STANCE.**
  - Run with the N12 t_stance_r9c and tstance_r25 on the N12 seat round. The bogies and tyres are N12, and the compressed table pose is unchanged in CAD.
  - Wrapper ts_n14.py: STOP = pivot12 N14 hang. The axle-Z sensitivity uses ± the D4 land-top mean (an assumption). The B 2.79° glued roll is about X through the seat.
- **G-TAILSTRIKE.** Run with a copy (g_tailstrike_n14.py) that translates the tyres by (0, dy, −stroke) when N14_EXT=1. Kit kit-n12, N12 G1A tyre deposit, N11 blend hang (as the airframe builder's s1 read).
- **Carried disclosures.**
  - Freeze written after the run2 read.
  - G-ROBUST BR design margin 0.007.
  - A6 camera RMS 11.5.
  - t3 d9-min gap 0.104.
  - C1 nondeterminism.
  - P0W run1 bytes.

## Integration slice (amend3 Q1–Q4 + verdict §3.1–3.2) — s3/run3, the LAST slice

Verdict as measured: **real failures after the last slice → final no-go per the stop rule, pending the lead's classification**:
Q2 T-STANCE (rebuilt stack) FAIL; nose G-NLG-RAKE deposited straight sum 2.209 FAIL; BL continuous-boundary wall 0.342 FAIL
(pre-existing in run2, see below). W Q1 PASS. Stand sweep/K-NECK on the integration pose still running at write time.

### Plates (run3, sliced.3mf 1b7790df…; delivered in R14/gear/final/ with hashes.txt)
| Plate | Time | g | changes | sha256 |
|---|---|---|---|---|
| G1W | 10m46s (total est. 17m48s) | 0.66 | 0 | 70072fe6640796b693c32f7729453e1e38afd304ebfdd32bbf428b2ace94bab8 |
| G1A | 1h08m36s | 13.03 | 21 | 1b218bb8e952bc5d3c752ab255f15a3eea14d7eb384af2cc57efb33b228feb94 |
| P0W | 5m25s | 0.27 | 0 | 3c344fdf9b3a2993502d9fab5a587e4bbbed4ccc0980ef72ad11ed6f28770a7c |
| P0A | 51m24s | 11.20 | 21 | b7ada2b52a25ae2cc47abf3ffdd2d2c1af1dcb9730eb46c0d895eca255235d13 |
G-CAP-GEAR G1W+G1A+P0W+P0A 2:16:11 / 25.16 g / 42 changes (≤ 4:15 / 48 / 95) PASS.

**G1W 0.66 g vs run2 1:15:21 / 16.03 g / 39 changes (conductor item 1).** The plate is complete: 10 objects, all printed
(WR/WL/BR/BL tube 110/110/86/86 layers, 4 caps, N-tube 141 layers, N-cap 33 layers). The packed header reads:
`; model printing time: 10m 46s; total estimated time: 17m 48s; total layer number: 141; filament: 1;
total filament weight [g]: 0.66; enable_prime_tower = 0`. The CAD volume is 545.1 mm³ → 0.687 g at 1.26, so 0.66 g matches.
Run2 G1W carried the N12 N-leg, which has an **alloy** part (N-leg__alloy). That made it two-filament (`filament: 1,3`,
10.68 + 5.35 g, prime tower on, 40 M620 tool changes), so most of run2's 16 g and an hour were the prime tower and flushes.
The N14 nose barrel and cap are white only, so the run3 G1W is single-colour with no tower and no changes. The N14 nose
rod and yoke (the alloy parts) are on G1A.

### Path identity run2 → run3 (pathhash.txt)
Identical for every main-gear object except WL/WR/P0-WR tube and P0-WR cap (Q1 geometry) and BL-bogie-A (same moves,
different order). Nose parts are new; the N-leg is gone. WL/WR gates re-read in full (s4 below).

### Q1 WL wall (n14_q1_wall.py, frozen FREEZE-int-1)
- G-WALL-S-CONT WR 0.49766 PASS; **WL 0.49658 PASS** (bed 7.040 / body 14.654); BR 0.50007 PASS; **BL 0.34208 FAIL** (bed 4.280 / body 13.662).
- Controls: run2 WL 0.43414 FAIL OK; planted 0.08 bulge WL 0.41727 / WR 0.41833 FAIL OK.
- Disclosure: the seam paint is ineffective. The pass comes from the r 1.530 fill.
- s4 G-WALL-S WL wall min is now 0.497 PASS (run2 0.449 FAIL); WR 0.498.

**BL 0.342 (conductor item 2).** Measured on run3, identical in run2. The wall reader is unchanged.
- **Where.** It is one layer only: bed 4.280, the last chamber layer before the solid floor, which starts at bed 4.40 / body 13.54. That is body 13.662 in the B floor band.
- **Location in the layer.** It sits at the chamber's +X-end corner fillet. Print coordinates relative to the axis: bore point (3.116, 0.886), outer point (3.406, 1.068).
- **The two surfaces.**
  - Inner: the chamber cavity ring (the 6.52 × 1.90 chamber; at this layer the slicer has already pulled the cavity end in, r max 3.240 vs 3.309 above).
  - Outer: the tube exterior (7.56 × 2.94 section), which has a **local inward cusp** at the corner. The exterior goes (3.496, 1.059) → (3.43, 1.068) → (3.409, 1.08) → (3.417, 1.131), about 0.15–0.18 inside the true corner arc that the layers above and below follow, e.g. (3.526, 1.212) / (3.485, 1.246).
  - So it is an outer-boundary notch on one layer, not a thin designed wall. The CAD wall at this Z is 0.519 (BL and BR). BR at the same layer reads 0.514 because its exterior has no cusp.
  - I believe the cusp is the outer-wall seam or start point on that layer. I have not verified that against the G-code.
- **Load.** It does not carry the extended-stop load. Extended, the B head bears axially down on the solid floor (bed ≥ 4.40, a full layer of area 19.3 mm² with only the rod bore). This wall layer is the chamber side wall at its end corner, so it sees only head yaw/end contact.
  - The moving mass is about 0.1 g, so the forces are negligible.
  - The layer is fused between a full-wall layer above (0.501) and the solid floor below.
- **Risk.**
  - No breach: 0.342 of material remains.
  - The cusp is on the tube exterior, inside the P1F pocket, so it is not visible.
  - Function: no running surface is involved (the head/chamber gap is unaffected; s4 running gaps PASS).
  - My assessment is low print and function risk. **The gate reads FAIL (0.342 < 0.45); the lead rules whether it is real.**

### s4 deposited gates on run3 (n14_s4_gates.py frozen; pivot12 rerun with the n11 srcp, RULED 18.5/12, G1_SOCK_DIR f136j)
- pivot12: stops WR 18.62, WL 18.59, BR 12.13, BL 12.08, the same as run2. G-FIT WR/WL/BR FAIL as in run2 (accepted). The only diff is one duplicated BR G-CONCEAL control line.
- SUMMARY: 7 FAIL lines (run2: 8), broken controls 0. Same as run2 minus the WL G-WALL-S. The remaining FAIL lines are all carried from run2:
  - G-STOP-SECTOR BR centre 12.050 vs 12.00 ± 0.05;
  - G-CLOCK WR/WL datum sub-line "missing layers" (the part-term G-CLOCK gates PASS 0.549 / 0.395);
  - G-JOINT-VIS TO3 on all four hands (WR 0.135 mm / 1.89 px, WL 0.119 / 1.62, BR 0.099 / 1.37, BL 0.105 / 1.43).
- G-ATT WR 5.161..11.889 and WL 5.472..11.518 PASS, K1–K4 FAIL OK.
- G-RETAIN, the W walls and theta_install controls moved by ≤ 0.05.

### Nose deposited gates (n14_nose_dep.py, run3/nose-dep.log)
- PASS: DROP 3.340; CHROME 3.940 (static 0.600); nose gap 0.134; head/chamber gaps 0.165/0.161; walls 0.495/0.520; collar 0.478; cap fit 0.050/0.047.
- **G-NLG-RAKE deposited straight sum 2.209 > 2.0 FAIL.** That is cock 1.574 (bore max 1.496 − rod min 1.151, L 12.56) + rib 0.635.
  - The CAD sum was 2.101, which verdict item 8 classed as EDGE.
  - On a median basis it is 2.013 (INFO). The rod min 1.151 may be an end-layer artefact.
- All controls FAIL OK.

### Q2 T-STANCE on the registered stack (n14_ts_int.py, run3/q2)
Solver: the N12 code-of-record t_stance_r9c, unchanged. Inputs:
- the run3 G1A deposits of the 8 bogie halves and 2 nose wheels (same print placement as N12 e1/seat; injected);
- run3 pivot12 r_dep and stops;
- W cap/head datum +0.020 (axle up, not absorbed); B 0;
- glue at the fixture absorbs the D4/eye/pin offsets;
- the N14 nose: tyre Z 0, axle X 24.85.

Nose share uses W = 272.84 g (the aircraft mass in the stand reader) → 2.676 N. Resolution 1e-4.

| case | 22-gap max | reaction W/B/N | nose N (161.8 / 166.8) | result |
|---|---|---|---|---|
| nominal W +0.020 | 0.044765 (WR-B1) | 0 / 0.848 / 0.152 | 0.407 / 0.324 | **FAIL** (gaps, W reaction 0) |
| control W cap spacer +0.10 | 0.126280 | 0.944 / 0 / 0.056 | 0.151 / 0.059 | FAIL OK |
| control B glued roll 2.79° | 0.406147 | 0 / 0.848 / 0.152 | — | FAIL OK |
| INFO W datum 0 | 0.018511 PASS | 0 / 0.848 / 0.152 | 0.407 / 0.324 | reaction FAIL |
| INFO W datum −0.020 | 0.019193 | 0.944 / 0 / 0.056 | 0.151 / 0.059 | FAIL |

The rigid LP always unloads one main pair (the tripod), so the gate "every gear group > 0" fails at every W datum. The N12
code notes this split as indeterminate.

### Q3 tailstrike (ts2)
- Extended +5.3438 and compressed +2.2933, both PASS.
- θ0 = 13.255°. The θ0 + 0.5 = 13.755° control reads −1.036 → FAIL OK.
- Disclosure: this ran on the N12 nose and the N12 kit plates, not the integration nose.

### Q4 S-STAND / K-NECK / G-LIFT v4d on the integration pose (gear-dep-int: run2 legs at the pivot12 hang + the N14 nose)
- The first launch crashed because gates-sock.json was missing. I copied it from the earlier run (same stand s1 4bd61c39) and relaunched at 04:46.
- So far: S-STAND-INPUT, S-FLEX 0.1422, S-AXIS, STRESS 0.857 MPa, MASS 21.39 g, TIP 22.35°, S-HEIGHT 55.95, G-STAND-PROP(ab) 55.95 (controls FAIL OK), G-LIFT v3 PASS. K-NECK and the v4d remainder were still running at write time.
- The stand lip overlap (Q4 reader on 251b56c5) is with the airframe builder; I did not run it.

### Deviations / disclosures
- Seam paint is ineffective.
- BL-bogie-A path order changed.
- P0W was re-sliced.
- Tailstrike used the N12 nose.
- The Q2 nose-share mass basis is mine (272.84 g from the stand reader).
- In Q2 the W datum sign is "+ = axle up"; both signs are shown.
- gates-sock.json was copied for the -int stand runs.
- No git.

## B1/B2 (N14-lead-final-verdict.md) and amend4 BL notch try

### B1 free-slide T-STANCE (n14_ts_int.py sha 0d217503…, frozen N12 solver t_stance_r9c with one input change; out s3/run3/b1/)
- Change: for a W hand whose solved pin gap is > 0, the W lower slides down by that gap (≤ travel 2.98) instead of being held at the compressed stop and released about the pin. It slides because its weight beats friction: G-EXTEND W T3 5.624 ≥ 1 at μ 0.40. `N14_WLOCK=1` restores the frozen rigid behaviour.
- Nose: run3 deposited N-wheels at X 24.85. Nose stack length vs CAD comes from nose-dep.log: land +0.06, rod bottom −0.03, yoke −0.005, giving about −0.035, bracketed by `N14_NDZ` −0.055…+0.030.
- **nom (NDZ 0), both CGs 161.797 / 166.775: PASS.**
  - 22 tyres max 0.007925 (≤ 0.020); pitch +0.0377°; roll +0.0040°.
  - W tyres max 0.0021; W lower slide WR 0.0322 / WL 0.0297 (≤ 0.10).
  - Nose 0.407 / 0.324 N (0.32–0.41, mass 272.84 g).
- **Nose bracket: PASS at every value.**
  - NDZ −0.055: max 0.0080, pitch 0.018.
  - NDZ −0.025: max 0.0080, pitch 0.029.
  - NDZ +0.030: max 0.0079, pitch 0.048.
- INFO: the LP marginal load split still shows W 0. The tripod LP has no oleo term; with the slide applied, the W tyres are in contact at ≤ 0.0021.
- **Controls: all FAIL OK.**
  - W locked at the compressed stop: max 0.044765.
  - +0.10 B cap spacer: W slide 0.122 / 0.120 > 0.10 (gaps 0.008).
  - +0.08 W cap spacer: 0.126.
  - B glued 2.79° roll: 0.372, roll −0.138.
- Agrees with the challenger replay (≤ 0.0082 / 0.038° / 0.004°).

### Nose used
- Tailstrike ts2: N12 nose (N12 kit plates).
- S-STAND / G-LIFT `-int` runs (gear-dep-int): the N14 nose CAD placement (tube + cap, rod/yoke/wheels at STROKE 3.30), not the deposit.
- B1 above: the N14 run3 deposited nose wheels at 24.85, with the deposited stack bracket.

### B2 (integration pose, stand c070)
- world-int completed. Every gate PASS and every control OK, identical to world.log:
  - S-FLEX 0.1422, S-AXIS, STRESS 0.857, MASS 21.39, TIP 22.35;
  - S-HEIGHT 55.95 / lowest tyre 40.62 (BL-A, −7°);
  - G-STAND-PROP(ab).
- glift-int: G-LIFT v3 PASS (peg 0.181, ribs, other 0.619), controls OK. **K-NECK and the v4d sweep were still running at the time of writing** (see the status line below).

### amend4 BL notch (one G1W try): FAIL → final no-go per R4
- **R1.1 seam move (run4).** BL-tube seam painted, witness 90° print: blockers cover print az 0–180 including the notch at +17°; enforcers at the print −Y side midpoint, 107° from the notch, side wall CAD 0.52.
  - The BL path changed (pathhash 955bcdc8 vs run3 f5656406).
  - The notch is unchanged: **BL 0.34208 at bed 4.280 FAIL.**
  - Cause, read on the G-code: at bed 4.28 the outer wall is not one loop. Arachne splits it into open polylines. One piece ends at (47.185, 32.991), the next starts at (47.445, 32.578), leaving a 0.49 corner gap. The slicer emits this where the chamber end pulls in (the floor chamfer at print z 4.08–4.30). It is not the seam.
- **R1.2 fallback (run5).** BL chamber +X-end corner (body +X/−Y = print +X/+Y) r 0.36 → 0.44 over body 13.54–13.90.
  - CAD: +0.0023 mm³, one body, watertight.
  - Head-corner gap 0.1269 ≥ 0.12. Chamfer-zone gaps are unchanged from run3.
  - Floor solid area 19.525 is unchanged (the loss is ≤ 0.014 mm² at the corner above the floor).
  - **G1W G-code identical to run4 (3df94af6…)**, BL still 0.34208 FAIL. At the notch layer (mid z 4.22) the chamfer already puts the cavity corner inside the r 0.44 arc, so the fillet cannot reach that layer.
- **Other G1W objects:** all 9 have the same path hash as run3.
  - C1 control objects differ (slicer nondeterminism). They are not on G1W.
  - P0A P0-BR-bogie-B differed in run4 only; run5 is identical.
- Controls C1–C3: C1 (run3 0.342) reads FAIL OK. C2/C3 are moot, because the gate itself fails.
- **Per R4: final NO-GO.** R14/gear/final/ is NOT replaced (still run3). N12 stays published per the stop rule.
- Files: s3/run4, s3/run5 (sliced.3mf 226c806e… / b21d6b10…), s3/amend4/fillet.py, cad-checks.log, BL-tube STL 4efc3a9a…

## amend5 (owner-proxy BL try, slicer-side, lead R5/R6 frozen): FAIL, no final-a5

Frozen gate reader `n14_a5_gates.py` sha 90bdee6e…. The pre-R5 copy is in s3/n14_a5_gates.pre-R5.py. Logs: s3/run6|run7/a5-gates.log.

| run | option | BL G-WALL-S-CONT (boundary) | BL G-WALL-SOLID run (R6, binding) | non-BL G1W path hash | other |
|---|---|---|---|---|---|
| run6 | O1 Classic | 0.50820 PASS | **0.4200** bed 5.360 az 45: FAIL | = run3 | G1W 10m58s / 0.69 g (in limits). s4: **G-STROKE / G-DROP BL 5.520 FAIL** (floor read 11.202; Classic floor-layer voids 0.15 mm²) and G-CHROME BL 6.121 FAIL. Running gaps 0.163/0.158 and 0.161; G-RETAIN 2.069 (run3 2.090, a 0.021 change, outside ±0.005) |
| run7 | O1 Arachne (transition 40°, min bead 50%, min feature 10%) | 0.49845 PASS | **0.3752** bed 6.920 az 33: FAIL | = run3 | s4 not run (failed first) |
| run8 | O1 Arachne (10°, filter 50%, 85%, 25%) | 0.34208 FAIL | — | all = run3 | BL path hash unchanged from run3: the settings had no effect |

- **Why it fails.** The G-WALL-SOLID failure sits in the BL floor-band layers, bed 4.40–7.52 (body Z ~10.4–13.5). Inter-loop voids between the bore loop and the outer loop/infill cut the first contiguous run to 0.38–0.42. The same holds on run3 (0.4177). It is a property of every wall generator tried, not of the notch.
- **O2 (yaw) not run.** O1 used its 3 pre-slices. A plate yaw does not remove floor-band inter-loop voids, and the 06:40 box did not allow building and validating the placement edit.
- **Controls, R5:**

  | Control | run6 | run7 |
  |---|---|---|
  | run3 BL (run 0.4177, boundary 0.342) | FAIL OK | FAIL OK |
  | 0.10 void 0.30 from the bore at bed 4.28 | 0.4854 BROKEN | 0.3380 FAIL OK |
  | BL 0.30 outer-loop arc cut at bed 2.00 | 0.452 BROKEN | 0.271 FAIL OK |
  | BR 0.30 arc cut at bed 4.28 | 0.514 BROKEN | 0.514 BROKEN |
  | INSERT grown 0.02 | 0.056 vs limit −0.017 BROKEN | −0.006 BROKEN |

  The BR arc cut is BROKEN because the inner loop covers the cut.
- **INSERT basis.** BL tube CAD section + 0.100/side (the carried b20 pocket). The packed kit-n14 P1F receiver boundary was not extracted. run3 BL reads −0.0070, so the relative limit is −0.017 and the grown control cannot fail.
- **EDGE (R6, disclosed):** BR contiguous run 0.4163 at bed 4.880 (run3 BR bore-side 0.417, body 13.062); W 0.42 at body 16.094.
- **Verdict:** no option passes. gear/final-a5/ was not created. gear/final/ (run3) is unchanged.
- **B2:** world-int completed earlier (all PASS). glift-int: G-LIFT v3 PASS and K-NECK INFO are recorded. The v4d sweep (PID 17516, 1h21m CPU) is still in block 3 ("shipping-wc 161.797", kept 1.09M/839M); ETA several hours (est. 08:00+).
