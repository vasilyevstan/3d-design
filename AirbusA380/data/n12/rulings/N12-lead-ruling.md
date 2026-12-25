# N12 lead ruling (binding): lift-off at 10°, front-low bogies, static legs, charcoal starter

Lead, 25 Dec. Inputs: `BRIEF-N12.md`, `N12-critic.md` (REJECT), `N12-chal.md` (AMEND), `N12-def.md` (ACCEPT WITH FIXES),
`N12-lead-review.md` (mine). The base is N11 (kit-b18 `a60e8fa5…`, blend `0f02364e…`, main `3831aa5`).

My own measurements for this ruling are in `lead/`:
- `split.json` and `n12_ruling_clr.json`: tail clearance for each stop pair × pitch, rotated about the ICP pivots fitted on the
  N11 mesh to ≤ 5e-5 mm;
- `v_daima_gear.png` and `v_eoc_gear.png`: my own crops of the critic's photos;
- `variants.json`.

Clearances below are predictions on the N11 mesh. The builders' readers decide.

## 0. Summary of decisions

| # | Item | Ruling | Key number |
|---|---|---|---|
| R1 | Display pitch | **10.00° CAD**, peg coaxial with the built 10.002° socket (lean 0). Loaded band **9.70–10.25°** | Clearance at 10° predicted **+2.74** (r8 stops) |
| R2 | Bogie direction | **Front-low**: remove the B14 pad (r8 pad). Deposited hang **W 18.5 ± 1.0, B 12.0 ± 1.0 body** = world **W +8.5, B +2.0** at 10° | Worst in band **+2.24 ≥ 2.00** |
| R3 | Legs | **A: static length, disclosed.** Option 2 and B rejected this round | 0 joints, 0 new gates |
| R4 | Nacelle starter | **Charcoal per chal C04**, no trim; P3 re-slice | Zero starter-white pixels |
| R5 | Stand | Rebuild s4 at 10.0°, re-lofted in the print frame, per chal C01 | Cap 1:45 / 30 g |
| R6 | S04 and other proportions | **Out of scope.** P1F, P1A and P2 stay byte-identical | Next-cycle item #1 |
| R7 | Gates | G-TAILSTRIKE, G-BOGIE-DIR (replaces G-REARLOW), G-STOP, G-R, G-FREE, T-STANCE, the S-set, G-START, byte-identity, caps | Each runs with N11 as the candidate first |

## R1. Pitch: 10.00° CAD, loaded 9.70–10.25°

**Evidence.** All four reviews agree on about 10°.
- FCTM lift-off is about 10° (secondary source: Preflightbase).
- The critic's solved lift-off photos show pitch 9.91° (TO4) and 11.13° (TO2).
- Tail clearance with the N11 stops at 10.0° is +3.064 by my reader, +3.065 / +3.099 by the challenger's two readers and
  +3.06447 by the defender's. All agree to within 0.035.

**Spec.**
- `scripts/n12/air/<stand>/src/g2_common.py` (copied from `n11/air/b10`): `PITCH = 10.0`, `PITCH_SOCK = 10.0`.
  - The peg axis is the socket axis: world vertical, no lean.
  - This is the simplest stand and needs no P1F change.
- Loaded acceptance: **9.70–10.25°** at both CGs (S-AXIS).
- I do not take the challenger's 10.50° CAD first try. With a vertical peg, the N11 settle offset of −0.07…−0.25 lands at
  9.75–9.93, which is inside the band. That keeps the clearance margin and removes the lean.

## R2. Bogie direction: front-low, back to the r8 pad

### Verification (mine, independent of the critic's PnP)
I opened the critic's two lift-off photos at full resolution (`refs/to_daima_str_full.jpg`, `refs/to_a6eoc_lax_full.jpg`) and
cropped the gear (`lead/v_daima_gear.png`, `lead/v_eoc_gear.png`).

- **A6-EOC, LAX.** Near side-on (az 110°, bank −0.8°). The aircraft is airborne and the oleos are extended.
  - Near WLG: the front hub sits about 15 px lower than the aft hub over 185 px, i.e. **front-low about 4.6° in the image**.
    The critic reads 6.2°.
  - BLG: near level (the critic reads −1.3° / −2.4° raw).
- **D-AIMA, STR.** 3/4 view from below.
  - WLG: the front hub is about 24 px lower over 225 px (**about 6° front-low**), while the fuselage line in the image drops
    about 12° aft. So the bogie is far front-down in the body frame.
  - BLG: the lower tyre envelope rises aft by about 4°.

**The sign is confirmed on both photos.** At lift-off the WLG is front-low in the world, and the BLG is level to slightly
front-low.

N11 at 10° would be **−6.4° (rear-low)** for all four bogies. That is about 13° off on the WLG and about 6–8° off on the BLG.

The magnitudes come from the critic's PnP: TO2 RMS 0.58 % of length; TO4 0.41–0.89 %. TO3 (RMS 6.2 %) is excluded. In the body
frame:
- WLG +16.99…+20.98;
- BLG +9.20…+11.72.

The approach and flare photos agree: APP2 W +18.09 / B +11.29; APP1 +19–20 / +15. So **one front-low setting reads right for
both take-off and landing**, which answers the owner's "at landing and takeoff".

The defender's D03 support for rear-low rests on the F-WWOW photo, which the defender itself calls blurred and "not
permission". The defender did not have the critic's photos. The challenger's C02 is a mechanical argument (G-R), and G-R passes
equally front-low (below), so it does not decide the direction.

**My own review's F2 (8° stop, −2° world) is superseded.** It was a compromise toward level, made before the photos were
verified.

**Owner context.** The owner's N10 rear-low choice (626d075) was made after the panel's B14 told him rear-low was real. B14's
photo basis is withdrawn: HL7622 was still rolling, and 1st_flight_f is blurred (critic `n10_b14_refs_check.png`). His latest
words are "I am not sure that rear gear in the correct configuration", and his top rule is "like the real aircraft". **Front-low
is the candidate.** The owner board (R2.6) shows him the photo evidence.

**Named alternative N12-RL: rear-low at 10°.**
- Gear plates G1W, G1A and P0 byte-identical to kit-b18 (main `3831aa5`), plus the N12 stand. World −6.4°, clearance +3.06.
- Cost: one pack command, no gear slicing.
- Pack it only if the owner re-affirms rear-low after seeing the board.

### R2.1 Geometry (gear builder 5fe6dcd3; copy d9 into `scripts/n12/gear/`, change only these lines)

1. `g1/r9/work/mg_b13.py`, `PAD_DELTA`: set `MG_PAD_DW=0`, `MG_PAD_DB=0`.
   - The zero path in `pad_rot()` and `_b_profiles()` returns the **r8 pad unchanged**. This removes the B14 stock and adds
     none.
   - Also set the env in `build_n11.sh` (copied as `build_n12.sh`) and in `p0id/p0_pivot.py` L71
     (`MG_PAD_DW='0', MG_PAD_DB='0'`).
2. Keep `--trimW -1.62 --trimB -0.10`. These are the r8 trims; `stop_geo` is 16.88 / 11.90 CAD.
   - The recorded deposits on this pad: B14 ruled 14.1 / 8.0 gave a0 deposits of 4.17 / 4.14, so the r8 hang ≈ **W 18.28,
     B 12.14**. N10 ready text: r8 = +18.5 / +12.0.
3. `g1/r9/n11/srcp/n10_g1_gates.py`: `RULED = dict(W=18.5, B=12.0)`, tolerance ±1.0 unchanged, so the bands are **W 17.5–19.5,
   B 11.0–13.0**.
   - `src/n10_g0_geom.py`: `PITCH = 10.0` and GEARS `stop` 18.5 / 12.0 stay as they are. This is the original N10 G0 design at
     10°.
   - Update the pose text in `n10_g1_ready.py`.
4. The W lens (`n10_g1_geom.params`: `lens_lo -1.0`, `lens_hi 20.0`) already covers this. **W must stay ≤ 19.5.** My vertex
   probe shows the leg–bogie gap is 0.151 at 18.2 but 0.096 at 20.0.
5. Stand constants (airframe builder, `g2_common.py`): `HANG = {"W": <deposited W>, "B": <deposited B>}`, taken from the gear
   builder's G-STOP JSON. Until that arrives, use 18.5 / 12.0.

**Predicted tail clearance, static legs** (from `lead/n12_ruling_clr.json`):

| Stops (W/B body) | 9.70° | 10.00° | 10.25° | 11.25° | Strike |
|---|---|---|---|---|---|
| N11 (3.58–3.73) | +3.33 | +3.06 | +2.84 | +1.42 | 12.19° |
| r8 18.2 / 12.1 | +3.10 | **+2.74** | +2.44 | +0.73 | 11.66° |
| Band low 17.5 / 11.0 | +2.90 | +2.54 | **+2.24** | +0.61 | 11.65° |
| Band high 19.5 / 13.0 | +3.27 | +2.91 | +2.61 | +0.90 | 11.75° |

- The lowest tyre is the BR/BL front tyre; the witness is at body X 278.4.
- The front-low cost against N11 is −0.32 at 10°.
- The model's strike angle of 11.66° matches Airbus's 11.5° compressed limit.

### R2.2 Gravity bias
The challenger's formula is R = (b cos α − h sin α − p)/(0.40 r), with α = hang − pitch. It is evaluated over the whole swing
from table (α = −10.25) to stop:
- W (b 1.992, h 0.052, p 0.152, r 1.378): R **3.27–3.30**;
- B (2.311, 0.049, 0.153, 1.379): R **3.86–3.91**.

The CoM is ahead of the pivot, so gravity drives the bogie onto the front-down stop at every angle in the swing.

**Gate G-R:** R ≥ **3.00** at μ 0.40, on the deposited pin and bore of all four hands (existing G5 reader), with the deposited
r8-pad bogie mass and CoM.

### R2.3 Swing clearance
G-FREE and the asm swing checks (`n10_val_r2_asm`, G-FREE) use their N11 thresholds over **[−1.0°, deposited hang + 0.5°]**
per hand.

My vertex probe (approximate) found:
- BLG aft tyre to belly is 1.23 at 12.1 (N11: 2.13);
- WLG tyre to wing is ≥ 8.8;
- the leg–bogie pin gap is 0.151.

Front-low raises the aft tyre tops in the body frame: B 7.42 → 8.33, W 7.13 → 7.66.

### R2.4 Stand interaction
The nearest tyre to the peg axis stays 8.61 mm off-axis at every stop (it is limited by Y). At 10° the lowest hung tyre is
0.34 **higher** than with the N11 stops (world −10.81 vs −11.15 relative to M). S-STAND uses the N12 hung clouds and the full
swing.

### R2.5 Table continuity
- Table stance is unchanged: the bogies lie at 0, now 18.5° / 12° off the stop instead of 4°.
- Lowering the model from the stand to the table loads the front tyres first, and the airframe weight levels the bogies.
- Lifting it back drops them onto the stop (G-R).

**Gate T-STANCE / N-SHARE on the deposited parts:**
- 22 tyres with gap ≤ 0.020;
- pitch ≤ 0.05°, roll ≤ 0.01°;
- nose share 15.19 / 12.11 % ± 1.0 pp (N11 values).

**P0 dry-fit** (README): 10 releases per bogie at 10° must seat inside the band. This is a physical check by the owner; it is
listed, not gated.

### R2.6 Owner board (gear builder renders; the critic judges)
1. **Photo pairs.** TO4 D-AIMA and TO2 A6-EOC crops | N12 model at the critic's PnP cameras (`pnp_results_v3.json`) | N12-RL at
   the same cameras. Same crop, with the bogie line drawn.
2. **Side view with the runway line.** N11 14.88° (−5.47) | N12 at the settled pitch (≥ +2.00). Labels in mm.
3. **The owner's own camera** (`owner-N12.png` view), N11 vs N12.
4. **Proportions table**:
   - AC p37 MRW vs model: BF1 8.28 / 8.30, VT 120.86 / 120.85, N1 / N2 −0.24;
   - length and span exact;
   - static-leg chrome: model vs photos.

## R3. Legs: A (static, disclosed); option 2 and B rejected this round

**Why not option 2** (uniform +1.0–1.2 mm):
- It buys +0.98 at 10° (r8 18/12 + 1.0: 3.71 vs 2.73), but R1 + R2 already pass with a 0.24 margin.
- It moves the table from the AC MRW column (now within 0.24) to the 300 t column (BF1 9.28–9.48 vs MRW 8.30, about +1.0).
- It shows only 1.07–1.93 mm of chrome against 3.0–4.45 on the photos, i.e. still under half.

If option 2 were taken it would reopen:
- T-STANCE and N-SHARE;
- the AC height table;
- G1W, G1A and P0 leg re-cut and re-slice, including the NLG leg;
- the MG brace gates (MG_BRACE_END_X / REACH, G-BLG-BRACE);
- the leg sockets and tenons (G9);
- G-FREE;
- S-STAND heights;
- C01 heights;
- the CG / nose loads.

Too much for a 1 mm gain the owner cannot see on the table.

**Why not B:** chal C03. The annulus walls are 0.200 / 0.275 against ≥ 0.45, the force budget fails, and the defender's D07
agrees.

**Disclosure for the README:** "Legs at loaded static length for the 22-tyre table stance; airborne oleos are about 2.3–2.9 mm
longer at 1:200 (AC p87 pits, photos). Model strike angle 11.7° ≈ Airbus 11.5° compressed."

## R4. Nacelle starter: charcoal (chal C04)

`scripts/c3_engines.py`, `build()`: the starter / pin body, Ø 1.455, Z 0–2.600, 21 layers, gets the **charcoal** material.
Geometry is unchanged. Only P3 is re-sliced.

**Gate G-START:**
- landing ≥ 1.30 mm² at Z 0.20;
- first charcoal / previous-layer overlap ≥ 0.70 mm² within r 0.75;
- **zero starter-white pixels** in the intake disc at engine-ams (unlit material-ID).

Controls that must FAIL:
- N11 P3 (white);
- a revert of one starter;
- the bare-trim plant (overlap 0).

**Defender's silhouette concern (D08):** one lit matched crop at engine-ams, N11 vs N12. If the critic calls the charcoal stem a
dowel rather than a spinner tip, ship and disclose: "Ø1.455 × 2.60 charcoal print-support stem at the spinner tip; may be
snipped flush (optional)."

Correct the README "Ø1.71, 6.5–7.3 proud" text to "Ø1.455 × 2.600, tip 0.109 ahead of the lip".

**Fallback:** if the landing or overlap gate fails, ship the N11 P3 bytes with the white stem, disclosed, plus the optional snip
note.

## R5. Stand: rebuild at 10.0° (airframe builder 802f29e2), per chal C01

- **Head.** Re-loft the head in the print frame. A rigid rotation of the s3c head is the S-PRINT control and must FAIL (69.25 mm²
  over 45°). Keep the narrow white silhouette.
- **Heights.**
  - Lowest hung tyre above the base top ≥ **40.5** (predicted ≈ 43.3 with r8: the C01 value 42.98 plus 0.34).
  - Belly datum **54.5–56.5** (C01 55.12).
- **Gates and controls (C01 thresholds):**
  - S-AXIS: 9.70–10.25 at both CGs;
  - PEG-FIT: 0.15–0.25 per side;
  - S-YAW ≤ 0.50°;
  - TIP ≥ 18°: the old foot (22.5° at 10–11°) may stay if it passes;
  - STRESS ≤ 8 MPa;
  - S-FLEX ≤ 0.25°;
  - S-STAND ≥ 0.50 stationary and ≥ 0.15 over the full N12 bogie swing;
  - S-PRINT: 0 supports, lean ≤ 40°, overhang ≤ 45° over 0.36 mm / 3 layers;
  - G-LIFT along the deposited peg axis, with the L1 5°-off control, the lift sweep and the 0.031 allowance.
- **Cap:** STAND ≤ **1:45 / 30 g / 0 changes** (N11 1:29:22 / 21.39 g).

## R6. S04 and proportions: out of scope this round (explicit)

The owner's ask is met without P1F or P1A:
- the tail clears by +2.24…+2.91 over the whole band;
- the table heights match AC p37 MRW within 0.24;
- length, span, fin, tyres and axles are exact.

S04 (aft-belly droop of 0.43–0.93 at X 200–290 against the AC p34 overlay, kink at X 240) is worth about 0.5° of strike margin.
Fixing it would cost:
- a P1F re-slice: 21:40:18 / 240.66 g / 191 changes;
- a P1A re-slice;
- re-opening the W-SKIN / tail gates, which took 11 rulings in N11.

**Next-cycle item #1, with a matched-camera proof first.** The track offsets (+0.50 / +0.60 per side) stay as disclosed swing
clearance. **P1F, P1A, P2 and C1 must be byte-identical to kit-b18.**

## R7. Gates

Every new gate runs on N11 as the candidate first. Its controls must FAIL before the gate is used on N12.

| Gate | Criterion | Controls that must FAIL |
|---|---|---|
| **G-TAILSTRIKE** (chal C05) | Δ = min z_world(external airframe aft of the rearmost main-tyre vertex *in that state*) − min z_world(main tread) ≥ **+2.00**, conservative minimum over the blend and deposit readers, both CGs, settled pitch band ends 9.70 / 10.25, hang ± 0.5° | (a) N11 pose −5.47 ± 0.05; (b) N12 at 11.25° (predicted +0.73); (c) PASS invariance: a +10 vertical shift changes Δ ≤ 0.001 |
| **G-BOGIE-DIR** (replaces G-REARLOW) | Deposited hang W 17.5–19.5, B 11.0–13.0 body. Blend Stand-scene world W +7.0…+10.0, B +0.5…+3.0. All four hands | N11 pads (3.58–3.73 → world −6.4); "level" (hang = pitch → world 0) |
| **G-STOP** (existing) | RULED 18.5 / 12.0 ± 1.0 | +0.30 pad stock (if it no longer fails with r8, plant +0.50) |
| **G-R** | ≥ 3.00 at μ 0.40 over the swing, deposited | Bogie CoM planted 1.40 aft (b ≈ 0.59) |
| **G-FREE / asm swing** | N11 thresholds over [−1.0, hang + 0.5] | Existing `ctl_free` |
| **T-STANCE / N-SHARE** | R2.5 | Existing |
| **S-set** | R5 | R5 |
| **G-START** | R4 | R4 |
| **BYTE-ID** | P1F, P1A, P2, C1 plate G-code sha = kit-b18 | One flipped byte |
| **CAPS** | Total ≤ 68 h / 920 g / 800 changes / 4 colours; STAND ≤ 1:45 / 30 g; G1W + G1A + P0 ≤ 3:35 / 40.2 g / 78 changes (N11 3:24:05 / 38.29 / 74, +5 %); P3 ≤ 9:00 / 120 g / 220 changes | — |

## R8. Ordered fallbacks (one bounded try per item)

**Bogies**
1. If a deposited hang is outside its band, recalibrate once:
   - too front-down → `MG_PAD_D*` = measured − target (the B14 path adds stock);
   - too little → `--trimW` / `--trimB` (leg tail).
2. If G-FREE or swing fails at W 18.5: W 17.0 ± 0.75 (still world +7 at 10°), disclosed.
3. If G-R or swing still fails: **N12-RL** (the kit-b18 gear plates, rear-low −6.4°), disclosed as not matching the photos.

**Tail strike**
1. If G-TAILSTRIKE is below +2.00 at the settled pitch: −0.25° peg lean (9.75 nominal).
2. Then 9.50° (predicted +3.34 with r8).
3. **Never legs, never a gate change.**

**Stand:** C01 fallbacks (foot growth for TIP; head wall for STRESS).

**Nacelle:** R4.

## R9. Builder split, order and time boxes

**Step 0 (both, 20 min).** Run the new readers on N11 as the candidate:
- G-TAILSTRIKE: −5.47 FAIL;
- G-BOGIE-DIR: FAIL;
- G-START: FAIL;
- BYTE-ID: PASS.

**Gear builder 5fe6dcd3**
1. r8 pads → G1W, G1A and P0 rebuild and slice → G-STOP, G-BOGIE-DIR (deposited), G-R, G-FREE, swing (**90 min**).
2. Export the deposited hang JSON and hung tyre clouds to the airframe builder.
3. T-STANCE / N-SHARE.
4. Blend Stand scene at the settled pitch with the deposited hangs.
5. G-TAILSTRIKE (blend reader).
6. Renders and the owner board R2.6 (**60 min**).

**Airframe builder 802f29e2**
1. Stand s4 at 10.0°. Start from the r8-predicted clouds (rotate the N11 bogies about my `lead/pivots.json` pivots to 18.5 / 12.0),
   then re-check with the gear JSON (**90 min**).
2. P3 charcoal starter and slice (**45 min**, in parallel).
3. Kit pack: P1F / P1A / P2 / C1 bytes from kit-b18; new STAND, P3, G1W, G1A, P0 → G-TAILSTRIKE (deposit reader), BYTE-ID,
   CAPS (**30 min**).

**README / REVIEW**
- L281: replace the rear-low owner-choice disclosure with front-low (photos, B14 withdrawal, N12-RL alternative).
- L22: pivot.
- L146: dry-fit at 10°.
- L203: stand gates.
- L250 / L319: plug text.
- Add the leg disclosure (R3) and the S04 next-cycle note.

**Then:** four-model validation.

**Owner gate.** The conductor shows the owner board before publishing. If the owner re-affirms rear-low, pack N12-RL; nothing
else changes.
