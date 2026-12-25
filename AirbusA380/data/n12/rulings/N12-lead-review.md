# N12 lead review (own, independent): take-off pose, bogie configuration, proportions, nacelle plug

Lead, 25 Dec. Baseline: N11 published (`3831aa5`, kit `a60e8fa5…`, blend `0f02364e…`). The brief is `S/BRIEF-N12.md`.

All evidence is in `S/lead/`:
- `fit.py` / `pivots.json`: ICP pivot fit.
- `variants.py` / `variants.json`: tail clearance for each stop × leg extension × pitch.
- `standpose.py` / `standpose.json`: heights above the base at each pitch.
- `ac-p37.png`: AC page 37.
- `ph-vasters-*`: lift-off photo.

The variant `rows` in `lead_probe.json` are **invalid**, because they used wrong pivots. Do not use them.

## Verdict in four lines

1. **The pose is wrong, not the proportions.**
   - The N11 stand shows 14.88°. The real aircraft's geometric limit is 13.5° with the oleos extended, and the model's own limit is 12.19° (bogies hung) or 12.42° (table legs).
   - The stance matches AC p37 within ≤ 0.24 mm at every Airbus point I checked.
   - The tail heights match within 0.11 mm when compared at the same station (§3.5).
2. **Rule the pitch at 10.0°**, the FCTM lift-off attitude.
   - This is also the built axis of the P1F stand socket: `g2_common.py` `PITCH_SOCK = 10.0`, with the N11 peg 5° off world vertical.
   - At 10° the peg stands vertical, P1F is untouched, and only the stand changes.
3. **The bogies hang ~5° too far rear-low** against the best evidence for lift-off (the BTA holds the bogie ≈ 9° front-down in the body frame, so it is ≈ level in the world at 10°).
   - I recommend a body-frame stop of **8.0° deposited**, which gives −2.0° rear-low in the world at 10°. The rear wheels stay lowest, as the owner chose in 626d075.
   - Cost: clearance 3.06 → 2.58 mm and strike 12.19° → 11.87°.
4. **Legs stay static (option A, disclosed).** A +2.5 mm leg extension reproduces Airbus' 13.5° extended-oleo limit (13.46° measured), which proves the model's proportions. Option B adds 4 sliding joints and is rejected for N12.

   **Nacelle plug:** it is a **Ø 1.452 × 2.60 white bed pin** (a print support for the spinner tip). Print it **charcoal**.

## 1. Method and sanity check

- **Clouds:** dumped from the published blend (Table and Stand scenes) with `S/lead/dump.py`.
- **Pivots:** ICP of the hung bogie onto the table bogie for each gear, rotating about body Y. The residual is 0.000 for all four gears.

  | Gear | Pivot (x, z) | Hung stop (body front-down, deposited) |
  |---|---|---|
  | WR | (169.975, 3.50) | 3.578° |
  | WL | (169.975, 3.50) | 3.603° |
  | BR | (186.355, 3.50) | 3.727° |
  | BL | (186.355, 3.50) | 3.637° |

  - These pivots equal `g2_common.py` `W_PIN`, `B_PIN` and `PIV_Z` exactly.
  - Each pivot is 2.10 aft of its bogie's mid-tyre span: WLG tyres span x 160.12–175.63, BLG 172.25–196.25.
- **Ground line:** the lowest main-tyre point in the world. The airframe set is every Table object except the gear, the nose wheels and doors, and the stand, cut to x > 196.255 (aft of the rearmost tyre). The clearance is the minimum of (z cos θ − x sin θ) over the aft set, minus the same minimum over the tyres.
- **Sanity check:** the N11 hung stops reproduce the conductor's numbers to 0.01 mm: 10° 3.06, 12.5° −0.54, 14.88° −5.47, strike 12.19° at (280.3, 0, 19.2).

## 2. Findings, ranked by visibility × fixability per print cost

### F1. The display pitch exceeds every tail-strike limit (owner-visible, stand-only fix)

| Pitch | 9° | 10° | 11° | 12° | 12.5° | 13.5° | 14.88° (N11) |
|---|---|---|---|---|---|---|---|
| Clearance, N11 stops (mm) | 3.95 | **3.06** | 1.80 | 0.29 | −0.54 | −2.52 | **−5.47** |

- Airbus (FCOM DSC-20-20-50 / FCTM PR-NP-SOP-120, via preflightbase): strike at 13.5° with the gear extended and 11.5° compressed; lift-off ≈ 10°; initial target 12.5°.
  - At the static leg length the model sits between those two limits (12.42° on the table legs), as a static-stance model should.
- At 14.88° the tail would be 1.09 m into the runway at full scale. No real attitude in a take-off or landing looks like that.
- **Fix:** pitch 10.0°.
  - This is the socket's built axis (`g2_common.py` L12–13, `PITCH_SOCK = 10.0`), so the peg goes vertical in the world.
  - G-LIFT becomes a straight vertical lift, and the 5° side load on the peg disappears.

### F2. Bogie configuration: the hang is too far rear-low for lift-off (owner-visible; gear reprint)

**Evidence.**

| Source | Kind | Body-frame front-down |
|---|---|---|
| AC p74 / p77: a Bogie Trim Actuator on **both** WLG and BLG | Primary | — |
| ATA32 notes (LinkedIn): "pitch-down ≈ 9°" held while the weight is off the wheels, until touchdown | Secondary | ≈ 9° |
| Vasters lift-off photo (Commons 7234017116, `ph-vasters-gear4x.png`, uncalibrated 3/4 view): all three visible bogies near level in the image, fuselage ≈ 10° nose-up | Photo | ≈ 8–11° |
| Repo approach photo (reference.json): front-low at a ~3–4° approach pitch | Photo | ≈ 9°+ (consistent) |
| N10 panel photo: −4° to −6° rear-low at "≈ 10.5°" | Photo | 4.5–6.5° |

- The N10 photo matches a 9° BTA only if the pitch was 13–15°, which is the climb-out after lift-off, not lift-off itself. I flag it as an attitude-estimate conflict for the critic's solved-camera measurement.

**Model.** Body-frame 3.58–3.73° deposited (CAD 4.0, `n10_g1_gates.py` `RULED = dict(W=4.0, B=4.0)`, `g2_common.HANG`).

| | N11 (14.88°) | At 10° with the N11 stops |
|---|---|---|
| World tilt | −11.2° rear-low | −6.35° rear-low |

So at 10° the model's bogies are about 5° more rear-low than the BTA evidence.

**Variants at 10° pitch, static legs** (`variants.json`):

| Body stop (front-down) | World at 10° | Clearance at 10° | Model strike | Witness |
|---|---|---|---|---|
| 3.65° (N11) | −6.35° | 3.06 | 12.19° | (280.3, 0, 19.2) |
| 6.0° | −4.0° | 2.80 | 12.02° | (279.5, 0, 19.1) |
| **8.0°** | **−2.0°** | **2.58** | **11.87°** | (278.9, 0, 18.9) |
| 9.0° | −1.0° | 2.47 | 11.80° | (278.9, 0, 18.9) |
| 10.0° (world-level) | 0° | 2.36 | 11.72° | — |

- **Recommendation:** 8.0° deposited (CAD ≈ 8.35°, from the N11 deposition offset of −0.27 to −0.42°).
  - It is close to the BTA evidence and keeps "rear wheels lowest" visible: the BLG aft tyre sits 0.59 mm below the front over its 17.0 axle span.
  - Its angular margin to strike is 1.87°.
- **Geometry change:**
  - BLG aft axle (6.40 aft of the pivot): rises 0.49 toward the belly and doors.
  - BLG front axle (10.60 forward): drops 0.80.
  - WLG aft axle (2.15 aft): rises 0.16.
  - WLG front axle (6.35 forward): drops 0.48.
  - These all need an asmcheck at the new hang.
- **Gravity:** the CoM is about 2.10 forward of the pivot, at about +0.3 above it. The seating moment arm is u cos β − h sin β:
  - 2.002 at β = 11.2° (N11);
  - 2.054 at 6.35°;
  - 2.090 at 2.0°.

  The gravity bias onto the stop improves by 4%, so the N5 G5 margins (WR 3.62, BR 3.91 at μ 0.30) do not fall. They are still re-gated.
- **Table:** the swing off the stop grows from 3.46° to about 7.6°. The W lens already covers −1° to 20° (`n10_g1_geom.params`, `lens_lo -1.0`, `lens_hi 20.0`).

### F3. Leg length in the air: proportions proven, legs static (disclose, no build)

| Leg extension | Model strike (N11 stops) |
|---|---|
| +1.0 mm | 12.73° |
| +2.0 mm | 13.22° |
| +2.5 mm | **13.46°** |

- Airbus' extended limit is 13.5°. So the model's geometry plus a 2.5 mm (0.5 m) static→extended oleo stroke reproduces Airbus. This is the proof the owner asked for that the proportions are right.
- With a 2.5 mm extension and the 8° stop, the clearance at 10° would be 5.04 mm. The static model shows 2.58 mm.
- **Option B** (gravity-drop telescoping lower leg) needs:
  - 4 sliding joints, each carrying the bogie's off-axis moment;
  - a captive retention feature;
  - full bottom-out on the table to keep T-STANCE.

  That is a new mechanism, against "simple; no complicated mechanisms" (N5: no loose pins, no springs). **Reject for N12.** Disclose that the legs are at static length: about 0.5 m too short for an airborne attitude, and the chrome piston is not shown.

### F4. Nacelle intake plug: the measurement differs from the N11 description

I measured `stl/GP7270-{InL,OutL,InR,OutR}-1.stl` in the print frame (inlet-down):

| Part | Print Z | Size |
|---|---|---|
| White pin | 0.00–2.60 | Ø 1.452 (section 1.657 mm² at every Z) |
| Spinner tip (charcoal, slot 2) | starts at 2.60 | 1.064 mm² flat at Z 2.65 |
| Alloy lip | 0.00 to ≈ 1.2 | — |
| Internal white plug | 7.07–16.36 | Ø 9.77, hidden |

- The white pin is a **bed-anchored print support** for the recessed spinner tip, from `c3_engines.py` R2 ("the spinner tip ends in a flat on a white snip-off pin from the bed"). It cannot simply be trimmed back 3 mm: the spinner tip would then start in the air, which was C01 in kit-06.
- The N11 text "Ø 1.71, 6.5–7.3 proud" does not match the STL. The builder must reconcile it on the assembled blend.
- **Recommended fix:** print the pin **charcoal** (slot 2) at the same Ø 1.452 × 2.60.
  - R2 rejected charcoal for 26 colour changes when the cap was 271 g / 20:45.
  - Now the headroom is 133 changes / 244 g / 14.1 h. My estimate is +16–26 changes, +5–10 g of purge and +0.3–0.5 h.
  - It needs no post-print step, and the gate "zero white pixels in the intake disc" becomes reachable.
- **Fallbacks:**
  1. An alloy pin adds the same changes on Z 1.2–2.6 and reads lighter, so it is not preferred.
  2. A white Ø 0.8 pin with a Ø 0.6 neck at the spinner tip and a README snip step, with renders showing the snipped state (the R2 original).
  3. Ship it as disclosed.

### F5. Stand heights at 10° (kept or higher than N11)

Rotation about the socket point, keeping its world height (heights above the base bottom, ±0.5 for the rotation point):

| Point | 14.88° | 10° |
|---|---|---|
| Lowest main tyre (hung) | 45.42 | ≈ 46.5–46.9 |
| Aft belly witness | 39.95 | ≈ 49.5 |
| Nose gear lowest | 88.2 | ≈ 75.3 |
| Nose tip | 117.1 | ≈ 102.5 |
| Fin top | 133.3 | ≈ 138.3 |

The owner's N11 "higher stand" request is kept: belly ≥ N11, lowest tyre ≥ N11. The tip-over, CG-over-base and flex values must be re-gated.

## 3. Piece by piece

1. **Nose and flight deck:** no shape change (N11 accepted). The pose lowers the nose about 14.6 mm on the stand. Nothing to rule.
2. **Fuselage and upper deck:** BF1 8.28 vs 8.30 and BF2 within the README table; the centreline underside matches.

   | x | 244 | 276 | 308 | 340 |
   |---|---|---|---|---|
   | z | 12.51 | 18.40 | 25.41 | 34.23 |

   - The strike witness is the aft belly at X 278.9–280.3, Z 18.9–19.2 (hung, ≤ 12.2°), and the tail cone at X 294–309 for extended legs.
   - No upsweep error is measurable against AC p37, which has no aft-underside point. Static strike 12.42° lies inside Airbus' 11.5–13.5° bracket.
3. **Wing and fairing:** no N12 change. W1/W2 are not re-measured; the N11 values are accepted.
4. **Engines and pylons:** nacelle bottoms N1 5.01 vs 5.25 and N2 9.26 vs 9.50, both −0.24 mm (4.8 cm full scale, not visible; no action). Plug: F4.
5. **Tail and tail cone** (matched AC stations, from the upper p37 drawing at 0.1534 m/px):

   | Point | Station | Model | AC (÷ 200) | Difference |
   |---|---|---|---|---|
   | HT1 | 67.0 m (x 335) | 38.14 | 38.25 | −0.11 |
   | HT | 71.9 m (x 360) | 45.99 | 46.00 | −0.01 |
   | VT | — | 120.86 | 120.85 | — |

   - My earlier "HT1 −1.1" compared the stabiliser root LE minimum (37.15 at x 310) with the HT1 station. It is **withdrawn**.
6. **Gear:** F2 (stop), F3 (legs).
   - Pivot height = tyre radius 3.50.
   - The NLG is unchanged. On the stand at 10° the nose wheels sit 75 mm above the base, with no clash risk.
   - Table stance unchanged (T-STANCE, N-SHARE and the Airbus height table are not touched by F2, because flat on the table is 0° for any stop).
7. **Livery bands:** no change.
8. **Stand:** F1 and F5.
   - Only the neck or column top changes, so that the peg axis is world-vertical at 10.0°.
   - In `n11/air/b10/src/g2_common.py`, set `PITCH` to 10.0 and `HANG` to the new stop. `g2_build_b10*.py` then builds the neck, and `g2_gates_b10_world.py` / `g2_gate_swan.py` gate it.

## 4. Gates I will require (each with a negative control that must FAIL)

Every new gate runs on N11 first, as the candidate.

| Gate | Pass condition | Negative control (must FAIL) |
|---|---|---|
| **G-TAILSTRIKE** (posed blend and deposited stand + kit; deposited = stand peg/socket from the sliced stand, bogie seats from G-STOP) | Clearance ≥ 2.0 mm aft of x 196.26 under the ground line through the lowest hung tyre, **and** model strike − display pitch ≥ 1.5° | N11 pose 14.88° (−5.47); a 12.5° pose with the new stops (≈ −1.0) |
| **G-REARLOW v3** | Each bogie world −2.0 ± 0.6° at 10°; rear axle lowest on all four | The N11 seats at 10° (−6.35) |
| **G-STOP / G5 (gravity vs friction) at 10°** | Deposited pin and bore, ratio ≥ 3.0 at μ 0.30 for WR, WL, BR, BL | A 0.30 pad-extra variant (`ctl_stop`) |
| **Hang asmcheck** (bogie vs leg, doors, belly, stand, over the swing from −1° to stop + 0.5°) | ≥ 0.20 clearance outside the named stop contact | An aft tyre planted +0.25 up |
| **T-STANCE / table swing** | Unchanged; ≥ 2.0° off the stop on the table | The existing +1.0 pad control |
| **S-STAND** (pitch 10.0 ± 0.15 deposited) | Peg axis ≤ 0.3° from world vertical; tip-over ≥ 15°; CG over the base; heights ≥ N11 (belly 55.27 at the socket, lowest tyre over the swing ≥ 41.46); flex; S-PRINT (no support, ≤ 45° over 3 layers); G-LIFT ≥ 0.35 vertical | The N11 stand (14.88) |
| **G-PLUG** | 0 white pixels inside the intake disc at engine-ams, gear-nose-ams and q34-low-ams; P3 0 isolated starts; the pin deposits on every layer from Z 0 to 2.60 | The N11 GP7270-*-1 |
| **Caps** | ≤ 68 h / 920 g / 800 changes / 4 colours | — |

## 5. Ordered fallbacks

1. **Stop at 8.0° fails G-STOP or asmcheck:** use 6.0° deposited (world −4.0°, clearance 2.80). If that also fails, keep the N11 stops (world −6.35° at 10°, disclosed). The pitch stays 10.0 in every case.
2. **G-TAILSTRIKE margin fails** (deposited < 2.0 mm): pitch 9.5° (≈ +0.45 mm). Never go below 9.0°.
3. **Plug:** charcoal pin → alloy → white necked snip pin with the README step → ship disclosed.
4. **Stand:** if a vertical peg costs tip-over margin, widen the base footprint. Do not tilt the peg off the socket axis.

## 6. Builder split and cost

| Builder | Work | Cost |
|---|---|---|
| **Airframe 802f29e2** | Stand at 10.0° (`g2_common` PITCH, neck build, S-STAND / G-LIFT / S-PRINT); P3 charcoal pin (`c3_engines.py` `build`, `PIN_D` / slot); kit re-pack; G-TAILSTRIKE (deposited) | Stand about 1.5 h / 21 g (N11 STAND 1:29 / 21.39); P3 +0.3–0.5 h, +5–10 g, +16–26 changes |
| **Gear 5fe6dcd3** | Stop 8.0° (`n10_g0_geom` GEARS stop / `stop_trim`, `n10_g1_gates.RULED`, `g2_common.HANG`, paddle and lens), G-STOP / G5 / asmcheck / G-REARLOW at 10°, blend pose, renders, stance re-read, G-TAILSTRIKE (blend) | Gear plates only (plates 5, 6, 8 and 9 today: 3:47 h / 40.1 g; the time is unchanged within ±5 %) |

- **Expected total:** ≈ 54.3 h / 685 g / 693 changes, against caps 68 / 920 / 800.
- P1F and P1A are unchanged.
