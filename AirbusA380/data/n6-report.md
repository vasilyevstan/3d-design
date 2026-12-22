# N6 report: take-off bogie tilt (lead amendment A3 + challenger A3 gates)

Builder, R/n6. Base: N5 193ca60. Only P4 (bogies) changed. P1, P2, P3, P5 and P6 are byte-equal to 193ca60.

## 1. A3 pivot test plate (t1/, n6a3.py): FAIL, which triggers A3 §7 option 2

| Variant | G3 | G4 play (0.06..0.20) | G5 R ≥ 3 | G6 seated (WR / BR, differential) | S0 |
|---|---|---|---|---|---|
| V1 Ø1.75 / t1.05 | PASS (margin 53.1°, radial 0.175) | WR 0.050..0.224 **FAIL**; BR 0.063..0.196 PASS | WR 3.03, BR 3.41 PASS | 17.13 / 12.72, diff 4.41 PASS | PASS |
| V2 Ø1.80 / t1.00 | PASS (56.3°, 0.200) | WR 0.083..0.237 **FAIL**; BR 0.086..0.231 **FAIL** | WR **2.95 FAIL**, BR 3.25 | 17.13 / 12.66, diff 4.45 PASS | PASS |

- Peak opening is ≤ 0.45 for all four (0.389 / 0.442 / 0.394 / 0.439).
- All G3, G4, G5 and G6 controls print NEGATIVE CONTROL OK. This includes the challenger's local 0.50 opening control: peak 0.489 printed and 0.500 synthetic.
- G4 fails on both variants, which is the ruled trigger. The pivot G8 swept-hull gate, the stand release/settle gate and the levelling torque gate were therefore not run; they apply to the pivot only.
- Implemented A3 §7 option 2: two hand-swapped friction-fit bogie sets on the unchanged N5 legs. The table set is level. The stand set is fixed at the take-off tilt.

## 2. Option 2 (n6opt2.py; chosen variant o2/r2, gated on the shipped k15 P4 bytes in o2/r2k)

- **Level set:** notch 1.32, lug 1.64.
- **Tilted set:** the notch is rotated in the bogie frame to WR 18.0° and BR 13.5°.
  - WR-T notch is 1.34. This is a deviation: at 1.32 the slanted notch staircase gave x 0.062 > 0.06 (r1).
  - BR-T notch is 1.32.
  - The beam is deepened under the keep-out.
  - The keep-out is the leg rod and pad grown 0.20.
- **Lug bands:**
  - 1.64 below leg-frame z = bar top + 0.40;
  - 1.40 below z 1.15;
  - 1.10 above, to clear the cuff underside corner at y 0.78 / z 1.30.

Gate lines (shipped P4 d7e68299, o2/r2k/opt2.log):
```
GX WR/WL-bogie:   notch stations x 0.033, lug y 0.026/side, 100%/100% stations in interference -> PASS
GX BR/BL-bogie:   x 0.033..0.034, y 0.026 -> PASS
GX WR/WL-bogie-T: x 0.056, y 0.037..0.038 -> PASS
GX BR/BL-bogie-T: x 0.039..0.040, y 0.037 -> PASS
CONTROL GX N5 published WR/BR bogie on shipped P4 bytes: x -0.057, y -0.097 -> NEGATIVE CONTROL OK
CONTROL GX tight notch -0.10: x 0.083 -> NEGATIVE CONTROL OK
G7-S seat angles R: WLG 18.19 (18+-1) BLG 13.57 (13.5+-1) diff 4.62 (3.5..5.5) -> PASS ; L: 18.19 / 13.58 / 4.61 -> PASS
CONTROL G7-S notch +4.70 deg: WLG 22.89 -> NEGATIVE CONTROL OK ; WR set at BR angle: 13.57/13.57 -> NEGATIVE CONTROL OK
G7-S clearance level WR/WL: leg 0.300 air 2.000 -> PASS ; level BR/BL: leg 0.170 air 1.678 -> PASS
G7-S clearance tilted WR/WL 18.0: leg 0.196 air 2.000 stand 2.000 -> PASS ; tilted BR/BL 13.5: leg 0.170 air 0.510 stand 2.000 -> PASS
CONTROL G7-S injected 0.05 beam/pad contact: gap 0.000 -> NEGATIVE CONTROL OK ; level notch forced to 18 (no keep-out): 0.000 -> NEGATIVE CONTROL OK
```

Table stance G7-T (n6_g7t.py, free solve, shipped P4 bytes, o2/g7tk.log):
```
GATE G7-T CG 133.42 gap max 0.0168 nose gap 0.0000 nose share 0.155 pitch 0.0708 roll 0.0000 -> PASS
GATE G7-T CG 140.52 gap max 0.0168 nose gap 0.0000 nose share 0.102 -> PASS
CONTROLS (each FAIL): early stop 0.0256 mm2; injected 0.11 x 0.11 early stop; grazing 0.010 (not registered); nose leg 0.15 short;
  k13 legs; WR stand set at its stop on the table (gap 2.24) -> GATE G7-T PASS | NEGATIVE CONTROL OK
```
The nose load is positive at both CGs (shares 0.155 and 0.102). Because the bogies are fixed, there is no free hinge. The "one bogie locked" control is covered by the stand set placed on the table, which fails as required.

## 3. Kit k15 and package

- **Gear project:** n6_kit15.py → kit/k15g. P4 GATE PASS and P5 GATE PASS, with fixpoint controls (deleted bead, half width, wrong tool, wall shift 0.03, moved support 0.2) all failing as required. Isolated starts 0; every object is one body.
- **P5 bytes:** the k15g re-slice changed the P5 bytes (06cc3d15). n6_splice.py puts back the shipped P5 bytes 5095ee85 (kit/k15). The air project is the k14 file byte for byte (12f5de88).
- **Package:** kit/k15/AirbusA380.gcode.3mf, sha256 `c5b2d97976d3960d9f1021272976156bb57d0120b7ef6a5f259382dcec0ba3e6`.
```
GATE all-plates gcode.3mf: 6 plates byte-equal to the gated projects: PASS
GATE C07 release identity: plates 6 objects 0 -> PASS ; NEGATIVE CONTROL OK (flip P1 / P4, older P1 -> FAIL)
GATE B0 P1/P2/P3/P5/P6 byte-equal to 193ca60, P4 new: PASS ; NEGATIVE CONTROL OK (one byte flipped per kept plate -> FAIL each)
GATE G13 cost: PASS ; NEGATIVE CONTROL OK (4 controls)
```

| Plate | Time | Grams | Colour changes | SHA (8) |
|---|---|---|---|---|
| P1 body | 16h28m | 230.73 | 279 | db980900 (=) |
| P2 flying surfaces | 3h44m | 43.76 | 0 | eb4d13c3 (=) |
| P3 powerplants | 6h05m | 83.95 | 168 | 106e8fd7 (=) |
| P4 bogies, both sets, + N wheels | 44m39s | 3.24 | 0 | **d7e68299** (new; N5 26m13s / 1.66 g) |
| P5 legs | 12m09s | 0.37 | 0 | 5095ee85 (=) |
| P6 stand + N doors | 1h38m | 28.85 | 0 | f65c4a99 (=) |
| **Total** | **28h54m** | **390.90** | **447** | caps 36 h / 450 g, gear plates 3 h / 10 g / 0 |

G9 and the C02 socket checks are unchanged, because P1 and P5 are byte-equal (k14 gates stand).

## 4. Views

- scene/s1 (n6_scene.py): 42 views and 38 mesh checks.
  - Table and no-stand views use the table set.
  - Stand views (stand, stand-side, liftoff) use the tilted set.
- views/n6 (n6_closeups.py): the stand set and the table set at the same cameras (side, q34), AMS and grey.
- I inspected liftoff, stand-side, q34-low and the close-ups. The toe-down tilt is visible on the stand set. The table set is level. Nothing intrudes.
- The blend note says: "hand-swapped bogie sets (not automatic, not hinged)".

## 5. Deviations (disclosed)

1. The take-off tilt is delivered as a **hand-swapped second bogie set**, not by an automatic or hinged pivot, because A3 G4 failed (§1). Swap: pull the bogie down off the bar and push the other set fully home.
2. GX "both axes" means x (notch walls on the bar) and y (lug in the fork cheeks). The statistic is the tightest-station interference in 0.02..0.06 plus at least 50 % of stations in interference. The actual result is 100 %.
3. The WR-T notch is 1.34 rather than 1.32, because of the slanted-notch staircase.
4. The lug is banded (1.64 / 1.40 / 1.10) to clear the cuff. The level bogies also changed from the N5 1.50 notch / 1.40 lug, because the N5 bogies do not grip (control x −0.057).
5. G8 swept hull, stand release/settle and levelling torque are N/A. They are pivot-only gates, and there is no moving joint.
6. The shipped P4 is the kit re-slice d7e68299, not the single-plate r2 slice. The deposits are equal: max symdiff 0.00027 mm², 0 failed layers. GX, G7-S and G7-T were re-run on the shipped bytes with identical numbers.
7. P5 was spliced back to the shipped bytes, because the gear-project re-slice is not byte-repeatable.

## 6. Publish payload: R/n6/publish (193 files, data/n6-publish-manifest.sha256)

- **AirbusA380.gcode.3mf:** c5b2d979.
- **editable-3mf/:**
  - AirbusA380-gear-P2S.3mf, 93d31ed1 (the k15 spliced project);
  - AirbusA380-P2S.3mf, 12f5de88 (unchanged).
- **AirbusA380.blend:** 3ca7fe7b.
- **stl/:**
  - WR/WL/BR/BL-bogie-2 (new level set) and WR/WL/BR/BL-bogie-T-2 (stand set). All other STLs are unchanged.
  - New SHAs (8): WR 704ea018, WL 0ba82fe6, BR ddcc8848, BL d5e5ed39; WR-T 3884d294, WL-T f8dea275, BR-T b5ba2b3d, BL-T b1628c02.
- **views/:** s1, plus views/n6 close-ups; views/n5 is kept.
- **data/:** n6-a3-pivot-test, n6-opt2-shipped-p4, n6-opt2-bogie-sizes, n6-stance-g7t-shipped, n6-kit15-gear.
- **scripts/n6/:** n6a3, n6opt2, n6_g7t, n6_kit15, n6_splice, n6_b0, n6_scene, n6_closeups. They use repo-relative imports (scripts/n6 → scripts/n5 → scripts) and the A380_WORK environment variable for the build tree.

**README text for the conductor:** "Two sets of main bogies are printed on P4. Fit the level set for the table and the -T (take-off tilt) set for the stand. Each set is a friction fit on the glued leg: pull the bogie straight down off the bar, then push the other set fully home. Neither set moves by itself."


## k16 (N6-lead-final fix box, 09:16-10:25): RESULT = fallback 3, N5 193ca60 stays published

### SL snap lug (section 2), P4 only, legs frozen (P5 5095ee85)
- sl1 CAD: level notch 1.3895 / mouth 1.2945 (outer lip layers 1.3270), T notch 1.3655 / mouth 1.2705; lips CAD z 0.71-1.05 (level print 4.88-5.24); floor -0.72; arms +-(notch/2+0.50), 0.12 chamfer; lug 1.48 uniform; T drop 0.20. 8 bogies one body each. P4 44m08s 3.21 g 0 cc (cap 1 h / 5 g / 0) PASS. sliced.3mf 26d08c7e.
- GX-SL sl1: FAIL (level c_x interior 0.006-0.007, deposited notch only +0.0095 over CAD, not the assumed +0.033; T sets staircase c_x -0.12..+0.004, K -0.007..0.125).
- One correction (median station centres): level notch 1.4125 / mouth 1.3175; T notch 1.4555 / mouth 1.3295. Stations |y| <= 0.65 (|y| 0.70 lies outside the deposited lug, half 0.687). sl2 sliced.3mf 50b52433, P4 44m11s 3.22 g 0 cc.
- `GX-SL WR-bogie : c_x 0.0283..0.1491 [0,0.06] | v 0.0470..0.0480 | K 0.0372..0.0657 [0.04,0.09] | side overlap min 0.0000 (>=0.015) | lug 1.3579..1.4097 gap 1.5600 c_y 0.1503..0.2021 [0.02,0.16] | sweep non-lip overlaps 0 -> FAIL` (lug-corner stations |y| 0.55-0.65: bead rounding at the notch/lug-face corner opens the notch and removes the bottom lip layer)
- `GX-SL WR-bogie-T : c_x 0.0117..0.2055 | v -0.0791..0.2452 | K -0.1011..0.0592 | side overlap min -0.0797 | c_y 0.0895..0.4655 -> FAIL`; BR-T c_x -0.0311..0.1995, K -0.0722..0.0644 -> FAIL (18/13.5 deg slanted lips/walls print as 0.12 stairs).
- Item 3 arm L (lip top - beam top at the outer face, leg frame): level 1.85 PASS; T aft arm 1.703 (WR) / 1.784 (BR) < 1.94 FAIL (the vertical arm meets a tilted beam; the 1.94 figure assumed an untilted root). Item 5: strain 0.72-0.77 %, pull-off 0.76-1.05 N PASS.
- Controls (all through the same extraction): `CONTROL GX-SL k15 P4 d7e68299: NEGATIVE CONTROL OK`; `CONTROL GX-SL N5 published P4 e95045d7: NEGATIVE CONTROL OK`; `CONTROL GX-SL one WR lip deleted (stock): NEGATIVE CONTROL OK`; `CONTROL GX-SL challenger 51 %-positive patch (49 at -0.01, 50 at +0.001, 1 at 0.03): 51/100 stations >= 0 -> NEGATIVE CONTROL OK`.
- `GATE GX-SL FAIL | NEGATIVE CONTROL OK` after the one correction -> ruled fallback 2.

### Fallback 2 (glue notch 1.50 / lug 1.40, both sets, glued once, T drop 0.20)
- fb2/fb3 P4 44m23s 3.23 g 0 cc PASS; 0 isolated starts. fb3 = fb2 + k15 cuff relief on the T sets only (lug 1.10 above leg-frame z 1.15); level set = N5 lug. fb3 sliced.3mf 446d795c.
- `GATE G4F fallback-2 (8 bogies) PASS | NEGATIVE CONTROL OK`: clearance 0.107-0.113 (0..0.25), floor tilt 0.000 / 0.009 (WR-T) / 0.004 (BR-T) deg (<= 0.5), bar rest -0.640/-0.644/-0.642. Controls bar +0.15, notch filled, notch +0.40, 0.03x0.30 floor bump (tilt 5.9 deg) all FAIL as required.
- `GATE G7-T PASS | NEGATIVE CONTROL OK` (fb2 P4; level set identical in fb3): 22/22 deposited treads on the bed; CG 133.42 gap 0.0168, nose share 0.155; CG 140.52 gap 0.0168, nose share 0.102 (>= 0.05); pitch 0.071, roll 0. `CONTROL G7-T short seat: 0.03 obstruction on the WR notch floor in the P4 stock: ... CG 140.52 nose share 0.000 -> NEGATIVE CONTROL OK`; early stop, 0.11 sq, grazing, nose 0.15 short, k13 legs, WR stand set on table all OK.
- G7-S (glued, seated on the deposited floor): angles WR-T 18.009, BR-T 13.504, differential 4.505 PASS. Clearances = CAD at the seated transform minus a 0.073 stock allowance (challenger C03 0.437 stock vs 0.510 CAD; no <= 0.015 stock grid was built - deviation): WR-T leg 0.153, belly 1.927, stand 1.927 PASS; **BR-T leg 0.115 (CAD 0.188) < 0.15 FAIL**, belly 0.682 PASS, stand 1.927 PASS. Controls k15 BR-T 0.437, floor tilt +4.70, WR at BR angle, beam/pad injection, no keep-out: all NEGATIVE CONTROL OK.
- `GATE G7-S (glued stand set) FAIL | NEGATIVE CONTROL OK` -> fallback 2 condition not met -> **fallback 3: N5 193ca60 stays published; take-off tilt not delivered.** No k16 kit packaged; B0/G13 kit not run (no kit). k15 payload moved to publish-k15-rejected/; publish/ holds the k16 evidence only.

### Disputes for the conductor/lead (not acted on)
1. GX-SL is not certifiable by any width correction: lug-corner bead rounding (|y| >= 0.55) and the T-set 0.12 staircase each spread c_x/K by > the 0.06/0.05 bands; T aft-arm L >= 1.94 is geometrically unreachable with the ruled vertical arm.
2. Fallback-2 G7-S fails only BR-T leg >= 0.15, and only through my blanket 0.073 stock allowance (CAD 0.188 passes). A true P4/P5 stock measurement at the BR cuff could clear it; I did not build it inside the box.


### k16 G7-S rerun as ruled (conductor 09:34, last run 10:45 hard stop)
- n6fb2_g7s2.py: deposited P4 fb3 / P5 5095ee85 / P1 db980900 / P2 eb4d13c3 stocks (model-bead capsules per layer, C03 frames), surface samples <= 0.015, KD-tree gaps, no allowance. Seat: deposited bar bottom on the highest deposited notch-floor point (9 rays), angle = stop + G4F floor tilt.
- Run 1: obstacle windows too large (stopped). Diagnostics: 0.001 BR-T "leg" gap = lug vs the deposited cheek inner face (y 0.720 vs CAD 0.78, outside the CAD key box) -> key exempts the deposited cheek face (inner - 0.10); bbox penetration test replaced by samples > 0.02 inside the leg bead stock.
- Run 2 (`G7-S2 ... FAIL | NEGATIVE CONTROL OK`): angles 18.009 / 13.504 diff 4.505 PASS; WR/WL-T leg 0.196/0.197, belly/wing > 1.0 (none within 1 mm), 0 interference -> PASS; BR/BL-T leg 0.177/0.165, belly 0.642/0.643 PASS but 142/139 samples up to 0.063 inside the +Y deposited cheek at z 0.83-1.14 (lug centred at bar height; fork faces asymmetric -0.84/+0.72) -> FAIL as a seat. Stand: CAD 2.000 (not stock, disclosed).
- Controls (run 2): k15 BR-T pose leg 0.112 belly 0.428 -> NEGATIVE CONTROL OK; pressed 0.15 up leg 0.031 interference 11712 -> NEGATIVE CONTROL OK; notch +4.70 angle 22.71 -> NEGATIVE CONTROL OK; WR at BR angle diff 0.00 -> NEGATIVE CONTROL OK.
- Run 3 (Y contact solve: smallest Y shift with no lug/cheek overlap) did not finish by 10:45 (each trial shift re-runs the full KD gap set); killed. Conductor rule: no result -> **N5 193ca60 stays published; take-off tilt not delivered.** Not packaged: k16, B0, G13, C07, views.


## A4 (lead amendment A4): BR/BL-T lug 1.40 -> 1.10 from z >= +0.70, fb4. Verdict: STOP, N5 stays
- Geometry: `N6_FB2=1 N6_A4=1 n6sl_geo.py k16/fb4`. Only BR-/BL-bogie-T changed versus fb3. One P4 re-slice: 44m24s, 3.23 g, 0 colour changes. fb4 slice sha256 aabb2b62...
- G4F (fb4) PASS: BR/BL-T clearance 0.0921, floor tilt 0.004 deg, WR-T 0.1073, level sets 0.1127, isolated starts 0. 4x NEGATIVE CONTROL OK. Disclosed: the notch max reads 6.000 because stations above the relief have no wall.
- G7-T (fb4): `GATE G7-T PASS | NEGATIVE CONTROL OK`. Gap 0.0168, nose share 0.155/0.102, pitch 0.0708. The short-seat control reads 0.036.
- G7-S2c (fb4, n6fb2_g7s2c_a4.py; the conductor's g7s2c plus the A4 control):
  - `G7-S2 WR-bogie-T ... leg 0.196, samples inside leg stock 0 -> PASS`; WL 0.197, 0 -> PASS
  - `G7-S2 BR-bogie-T seat: angle 13.504 ... leg 0.181, belly P1 0.645, samples > 0.02 inside leg stock 52 -> FAIL`
  - `G7-S2 BL-bogie-T seat: angle 13.504 ... leg 0.171, belly P1 0.641, samples > 0.02 inside leg stock 3 -> FAIL`
  - Y contact search: no shift beats the centred pose (best = centred: 52 / 3).
  - Seated angles R/L: diff 4.505 PASS.
  - Controls: k15 BR-T, pressed-up, notch +4.70, WR-at-BR-angle, and the A4 fb3 BR-T control: all NEGATIVE CONTROL OK (controls_ok true in g7s2c.json).
  - `GATE G7-S2 (glued stand set, deposited stock, ruled seat) FAIL | NEGATIVE CONTROL OK` (rc 1)
- Ruling: any gate failure means STOP. N5 193ca60 stays; the take-off tilt is not delivered.
- Pre-staged and NOT published: kit/k16/AirbusA380.gcode.3mf c218a5db. sliced_check, C07, G13 (28h54m, 390.89 g, 447) and B0 (P4 8b2a6054) all PASS. Scene s2 views were rendered and inspected but not published.
- Disclosures: the stand clearance uses the CAD value 2.000; the cheek-face key exemption is inner -0.10; the A4 control line was hidden by my output filter (result recorded in JSON); gates measured on the fb4 single-plate slice.

## Where the fb4 BR/BL-T penetration is (n6fb4_penloc.py, the g7s2c pose; data/n6-k16-fb4-penloc-A4.json)
- Part: the aft edge of the bogie NOTCH FLOOR pressing up into the deposited BAR bottom (key box: bar 52/52 and 3/3). It is not the lug: 0 samples above the bar top. It is not a cheek and not the beam.
- BR-T: 52 samples on a single line, aircraft X 148.818-148.819, Y 10.055-11.030, Z 3.521-3.522. Relative to the bar centre: x +0.407, y -0.47..+0.50, z -0.679 (bar bottom -0.696). In the untilted bogie frame: x +0.245, z -0.720 (the floor top), spanning the full floor width.
- BL-T: 3 samples, mirrored: Y -11.017..-10.201, same x/z.
- Depth: max 0.0205, median 0.0200. That is just over the 0.02 threshold, at a 0.015 grid.
- Cause: the 9-ray seat samples the floor at dx -0.3/0/+0.3, and the tilted floor's aft edge at x +0.41 rides 0.0205 higher than the highest ray.
- Smallest next fix (owner/lead decision, not applied): chamfer or relieve the BR/BL-T notch-floor aft edge by >= 0.03 for bogie-frame x >= +0.20 (the 0.15 slot behind the bar). The alternative is to seat with rays out to the floor edge (dx up to +/-0.45), which would drop the set about 0.02 (leg stays >= 0.15, belly 0.64 >> 0.50).

## k16 staged from fb4 after the conductor's full-width seat (n6fb2_g7s2d.py, rays dx +/-0.6). Staged, NOT published; the challenger is checking.
- G7-S2d (conductor run, k16/fb4/g7s2d.log):
  - BR-T leg 0.180, belly 0.660, 0 samples. BL-T 0.174 / 0.655 / 0. WR/WL-T 0.200 / 0.202, 0 samples. Angles 18.009 / 13.504.
  - `GATE G7-S2 ... PASS | NEGATIVE CONTROL FAILED`.
  - Four controls OK: the fb3 BR-T control (min 12 samples), pressed-up, notch +4.70, and WR at the BR angle.
  - The "centred without Y solve" controls PASSED (BAD). That control has no meaning once the centred pose needs no Y shift. It is flagged for the challenger/lead and not resolved by me.
- The fb4 STLs were deleted by the 11:2x cleanup. They were regenerated into k16/fb4r with the same command, and all 16 part npz are SHA-equal to fb4. The STLs were copied into k16/fb4/bogies; the gated fb4 sliced.3mf was not changed.
- kit/k16g2 (n6_kit16.py): P4 GATE PASS (deposit symdiff 0.00031 mm2 vs the fb4 slice, isolated 0) and P4 FIXPOINT PASS; P5 GATE/FIXPOINT PASS; controls fail as required.
- n6_splice: P4 c8bb753c, P5 5095ee85 from k14. The air project is k14, byte for byte (12f5de88).
- Package kit/k16/AirbusA380.gcode.3mf: sha256 c50f00abb43f641a4c9ec27e091e0240faa8a7b10b5c775ef53916909fc8c32c.
  - sliced_check PASS, C07 PASS, control OK.
  - G13 PASS: total 28h54m, 390.89 g, 447 changes. P1 16h28m 230.73 g 279; P2 3h44m 43.76 g; P3 6h05m 83.95 g 168; P4 0h44m 3.23 g 0; P5 0h12m 0.37 g 0; P6 1h38m 28.85 g 0. 4 controls OK.
  - B0 PASS: P1/P2/P3/P5/P6 equal to 193ca60 (512102a6); P4 c8bb753c new. Byte-flip controls OK.
- Projects: gear e57f9a2f, air 12f5de88.
- Scene s3 (N5_GK=gear/g9s, fb4 sets): 42 views plus 8 n6 close-ups, inspected. Stand set toe-down on the stand (liftoff), table set level on the table (q34-low).
- publish/: payload refreshed in repo layout, plus README-N6-assembly.md (set table, glue steps, optional putty swap, not gated).
