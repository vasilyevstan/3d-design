# N10 lead ruling (binding): 1:200, two-part body, one gear set with four free bogies

**Lead, 2026-12-23, 13:05.** Inputs: brief-N10, N10-challenger, N10-critic, N10-defender, R/n10/air-prep/report.md and json, LESSONS. The owner's MUST 1–4 bind. No fallback below drops a MUST. Fixed bogies, glued swap sets and a landing pose are not fallbacks.

Frame: 1:200 body frame. X is aft from the nose tip, Y is starboard and Z is up. Bogie tilt +θ means the front axle is low. Every "deposited" number is measured on the packed G-code paths of the plate that ships.

## 0. Scale and frozen airframe
- **Scale:** uniform ×1.25 of N9 `8599c18` about the N9 origin, giving 363.650 long and 398.750 span.
- **Unchanged from N9:** tail, APU nozzle, livery, 4 AMS slots, P2S with a 0.4 nozzle, 0.20 first layer then **0.12** layers, Arachne, PLA Basic, Textured PEI.
- **Only airframe edits allowed:** the split and joint (§4), the stand socket (§6), the gear sockets (§3.6) and the nose ballast modifier (§1).
- **Disclosed, not fixed in N10:** critic D05 (nacelle +2.70), D09, D10, D11 and D17.

## 1. Dispute 1: nose load (challenger 0.76 % at the aft CG). Ruling: guarantee it by placing the CG, not by leg length.
With free bogies the aircraft can balance on its mains whenever its CG lies aft of the WLG reaction line. The challenger's table shows the worst case is f = 0, all main load on the WLG. So I bind a criterion that does not depend on how the load splits:
- **N-CG gate:** the deposited CG of the aircraft as assembled on the table satisfies **X_CG ≤ X_Weff − 0.02·(X_Weff − 24.85)**, where X_Weff = WLG pin X − μj·r_dep (μj 0.40).
  - With the pin at **169.975** (§3.2) and r_dep 1.38, X_Weff = 169.42, so **X_CG ≤ 166.53**.
  - Design target **X_CG ≤ 165.5**. This gives a nose share of **≥ 2 %** for every split f between 0 and 1.
  - Measure it from G-code extrusion mass per part in its assembled pose. Exclude purge, prime tower, supports and brim.
  - Also report the f = 0, 0.5 and 1 shares and the solved-stance share. Each must be **≥ 2.0 %**.
- **Means, in order:**
  1. An integral infill modifier in the fore body at **X 6–100**: 100 % sparse infill, interior only, no new part. My estimate is +60–75 g and about −10 to −13 mm of CG shift. That estimate is to be measured.
  2. Aft part, fin and stabilisers at **8 %** infill.
  3. WLG pin offset raised to **2.60** (§3.2). This also raises R.
- **Forbidden:** a long nose leg (it lifts the WLG and the bogies hang), loose weights, and any fixture.
- **Control:** the same kit with modifier 1 removed must **fail** N-CG (expected near X 175).

## 2. Dispute 3: stand pose, stops and stance. The critic's photo numbers win on angles; the challenger's tolerances win on stance.
- **Stand pitch:** **+10.0° ±0.5°** nose-up, roll and yaw **0 ±0.3°**. Source: FCTM lift-off and the 4-photo mean of 10.1°.
- **Hanging stops in the body frame:** WLG **+18.5°**, BLG **+12.0°**, each **±1.0°** deposited. In the world frame on the stand that is WLG +8.5° and BLG +2.0°, both front-low.
- **Legs:** one fixed length per leg at the critic's **+1.00 mm** light-static extension, cap **+1.25**, the same for all five.
  - Table pivot height above the table: **3.50** (main) and nose axle **3.175**.
  - NLG axle X **24.70**. The bogie mid-wheelbase sits at the AC stations: **WLG 167.875**, **BLG 184.255** (visible BLG strut at 184.875).
- **Table stance (T-gate):**
  - all **22 tyres within ≤ 0.05** of the plane;
  - |pitch| and |roll| **≤ 0.10°**;
  - every bogie **≥ 2.0° off its stop**;
  - solved from the hanging state on deposited seats and journals, at both CGs (the deposited one and 166.775).
  - The critic's 0.10 / 0.3° are overruled. The challenger's 0.05 / 0.10° are what a 0.17–0.34° bogie tilt needs.
- **Tyres** are round. A tread flat must be **≤ 0.05**, because the critic shows a flat rotates into view at 18.5°.

## 3. Dispute 2: pivot type. Ruling: a **split-bogie captive eye**. Both bearing surfaces are vertical in print, which is the challenger's coupon configuration.
**Reason.** A round tread needs the bogie printed tyre-face down. That forces a split bogie: a whole bogie on its side needs supports under the upper tyre row.
- Once the bogie is split, an axle on one half plus a closed eye in the leg gives both bearing surfaces vertical in print. That is exactly the coupon that measured a deposited radial gap of **0.111–0.155** at Ø2.50/2.76.
- The defender's captured trunnion keeps the bogie whole and upright. That puts the trunnion horizontal (the N5/N6 failure family) and leaves tread flats. It becomes fallback F2.
- In both designs the capture is closed and glued once, with no loose pin. The defender's no-loose-pin principle is kept.

### 3.1 Bearing
- **Axle:** Ø**2.50**, integral to bogie half A, vertical in print.
- **Eye:** closed, Ø**2.76** in the leg paddle, vertical in print. Fallback Ø2.84.
- **Paddle and boss:** paddle thickness **WLG 1.80 / BLG 2.10**. Eye boss Ø**4.40**, hidden between the tyres.
- **Axial relief:** **0.15/side** CAD.
- **Cheeks:** each bogie-half cheek is **1.00 (W) / 1.30 (B)** thick, flush with the inner tyre faces, with nothing proud. Stack: W 1.00 + 0.15 + 1.80 + 0.15 + 1.00 = **4.10**; B 1.30 + 0.15 + 2.10 + 0.15 + 1.30 = **5.00**.
- **Half B:** a blind hole Ø**2.60** × 0.90 deep takes the axle tip.
- **Yaw key:** one Ø1.20 D-pin at the front of the beam keys yaw between the halves.
- **Glue:** only on beam faces outside a **Ø5.40 dam** recessed 0.30 around the eye.

### 3.2 Bias
- **Pivot height:** at the axle line. **|h| ≤ 0.40** from the deposited moving-part CG.
- **Pin offset:** the pin sits **2.10 aft** of the bogie mid-wheelbase on both gears: **W pin X 169.975** and **B pin X 186.355**.
  - The dog-leg from the visible strut to the eye stays below Z 7.0 between the tyres, so it is invisible in side view.
  - The critic's 0.80/1.20 offsets are **overruled**: they give R ≈ 1.2.
- **R-gate:** R = (b·cosα − h·sinα − p)/(μj·r) **≥ 3.0** at μj **0.40**.
  - Inputs: b and h from the deposited CG of both halves; p = max deposited radial gap; r = deposited eye radius.
  - Check at α = the world hang angle and at α = 0 (release from level). In practice this needs b ≥ 1.90.
- **Ground transition:** **L − 0.60·H − 0.40·r ≥ 2.0** at the first front-tyre contact, where L is the toe arm and H the floor-shear arm.

### 3.3 Single stop
- **Mechanism:** the leg paddle's tail extends aft of the eye. Arm **≥ 6.0 (W) / ≥ 7.0 (B)** from the eye centre to the contact. It meets the floor of the bogie slot formed between the halves, at the §2 angles.
- **Free travel:** the aft slot top is open. Free travel is **≥ 3.0°** front-up past level, and there is no second stop.
- **Concealment:** the stop must not be visible from the side or front, or at 3/4 (critic T03).

### 3.4 BTA and braces
- **BTA:** Ø**0.70**. Its upper end is on the leg. The lower tip floats **≥ 0.30 deposited** from the moving bogie over the whole 0° to stop sweep.
- **Braces, stays and torque links:** fixed on the leg, at the N7 u11b layout scaled. Brace ends sit **0.15–0.23** off the skin, as in A13.

### 3.5 Re-tunes (critic)
| Part | Size |
|---|---|
| Main hubs | Ø**2.95**, alloy, flush on the bed face as a 3-layer alloy disc. No bridged recess. |
| NLG hub | Ø**2.80** |
| WLG cylinder / piston | **2.15 / 1.45** |
| BLG cylinder / piston | **2.40 / 1.55** |
| NLG cylinder | **1.60** |
| Minimum member | ≥ 0.65 |
| Plumbing, bolts, moving oleos | none (defender D10) |

### 3.6 Leg attachment and nose gear
- **Leg attachment:** keyed glued tenons in the ×1.25 N7 sockets, glued once.
  - **Clearance:** 0.10 ±0.03/side deposited, absolute and not scaled.
  - **Yaw:** ≤ 1.0° with the A2 key flat. Collision with the wrong hand or a 180° turn ≥ 0.30.
  - **Seating:** the shoulder seats first.
- **Leg print:** whole, eye axis vertical. If the leg cylinder fails roundness ≤ 0.08 or needs support on a visible face, use leg option F-L: split the leg at the gland into the upright white cylinder and a lower alloy piston and paddle, glued with a keyed D-spigot ≥ 3.0 long.
- **Nose gear:** fixed and extended, rake −8.5°, steering collar and taxi lamp bar kept.
- **Doors:** main and nose bay doors **closed**. The nose leg-side door pair and the WLG strut door hang on the legs.

## 4. Dispute 4: split station and joint. Ruling: **X 263.584**, male on the AFT part.
- **Why not X 225.00:** it is only 0.264 from an upper-deck window, which fails the ≥ 0.60 window-edge gate.
- **X 263.584 clearances:** 0.70/0.70 to the windows, 1.885 ahead of the fin, and ≥ 31 from everything else. Every socket, spar and gear bay stays in the fore part.
- **Key position:** the receiver goes in the **fore** part, which has stock 3.87–4.25 at X 251.6, not the 1.59 of the aft part.
- **Key section:** gable. Width **18.0**, vertical sides **Z 25.0–34.0**, 45° roof to an apex at **Z 43.0**, flat floor.
  - **One-way feature:** a **3.0 × 45° chamfer at the lower starboard edge only**. Rotated 180°, it collides by ≥ 1.0.
- **Engagement:** **12.0**. Lead-in 0.50 × 45°. Tip gap 0.30.
- **Clearance:** 0.15/side CAD; 0.10–0.22 deposited.
- **Glue grooves:** two **0.6 × 0.6** grooves along the male's sides.
- **Datum:** the cut faces themselves are the shoulder datum.
- **Supports:** the receiver roof self-supports in the crown-up print, so there is **0 support inside the receiver**. External tree support under the aft male is allowed; it falls on a hidden glue face.
- **Seam gates (deposited):**
  - gap ≤ **0.10**;
  - skin step ≤ **0.08**;
  - axis ≤ **0.10°**;
  - stock ≥ **3.0** around the receiver and the male root;
  - seam renders at the owner, side and upper-3/4 cameras.
  - The seam is disclosed as a seam, not as a panel line.

## 5. Dispute 5: cost ceilings
| Cap | Value |
|---|---|
| Kit time | **68:00:00** |
| Kit mass | **920 g** (+20 g over the brief's 900, for the §1 ballast, by this ruling) |
| AMS colours | **4** |
| Colour changes | **800** |
| Stand | **≤ 80 g** |
| Every plate | **≥ 3.0** bed margin |

Raise any cap only by ruling.

## 6. Stand
- **Socket:** small and hidden in the belly, between the WLG and BLG bays. Opening ≤ **14 × 10**, not visible at the side camera on the table.
- **Peg fit:** 0.15–0.25/side deposited.
- **Clearances:**
  - nose tyre to base **≥ 5.0**;
  - every gear part to the stand **≥ 0.50** static and **≥ 0.15** over the reachable bogie sweep;
  - the bogies hang free.
- **Tipping:** **≥ 12°** at both CGs. Pitch per §2.

## 7. Gates (one threshold and one in-domain deposited control each; the control must FAIL)
| Gate | Threshold | Control |
|---|---|---|
| G-FIT | radial 0.08–0.20, axial 0.08–0.25, deposited | eye Ø2.50 |
| G-CAP | 0 escape path at any angle; closed eye | eye cut open 1.0 |
| G-R | ≥ 3.0 (§3.2) | CG moved under the pin |
| G-STOP | ±1.0° of the ruled angle | +0.30 stock on the pad |
| G-FREE | ≥ 3.0° front-up past level | slot closed at level |
| G-GND | ≥ 2.0 | pivot +4.0 above the axle line |
| G-BTA | ≥ 0.30 | tip extended 0.40 |
| T-STANCE | §2 | one WLG locked at its stop |
| N-CG | §1 | without the modifier |
| S-STAND | §6 | 0.25 intrusion at the closest neck witness |
| J-SEAM | §4 | male 180° |
| J-STOCK | ≥ 3.0 | 20 × 20 key at Z 43.1 |
| W-EDGE | window edge ≥ 0.60 | cut at X 225 |
| G-JOINT / INSERT | per §3.6 | tenon +0.10 |
| L-TYRE | flat ≤ 0.05 | N7 0.125 flat |
| N9 tail gates | carried over | carried over |
| P-COST | §5 | not applicable |

- **Proof plate:** ship plate P0 with a WR and a BR bogie and their leg ends, about 1 h, for the owner to print first. Until it is printed, disclose the pivot as digitally validated only.

## 8. Work split and boxes (parallel)
**Gear builder 5fe6dcd3 (gear, stand, stance):**
1. **G0 (≤ 60 min):** WR and BR pivot screen on deposits, covering G-FIT, G-CAP, G-R, G-STOP and G-FREE with their controls.
2. **G1 (≤ 150 min):** 5 legs, 4 bogies and the NLG.
3. **G2 (≤ 60 min):** stand.
4. **G3 (≤ 60 min):** T-STANCE, S-STAND, G-GND and G-BTA.

**Airframe builder 802f29e2:**
1. **A0 (≤ 60 min):** split and joint slice, covering J-SEAM, J-STOCK and W-EDGE.
2. **A1 (≤ 120 min):** ×1.25 parts and plates. Deliver the sockets to the gear builder within **90 min**. Until then the gear builder uses the scaled N7 socket CAD.
3. **A2 (≤ 45 min):** N-CG ballast, using gear masses from G1.
4. **A3 (≤ 60 min):** kit, P-COST, views and the blend in the display attitude.

**Fallbacks:**
| Item | Fallbacks in order |
|---|---|
| Eye | Ø2.84, then F-L |
| Pivot | F2: defender's captured trunnion, with the leg cheeks printed flat so the bores are vertical, round treads required. Then F3: challenger's keeper-cheek axle. |
| Bias | Pin offset 2.60 plus a forward mass bias hidden in the beam |
| Joint | Key 16 wide, then X 262.95 (still ≥ 0.60 from the windows) |
| N-CG | §1 order |

**Stop rule:** if a box misses, report the measured blocker and take the next fallback. Two misses in one item means a DISPUTE to me. N9 stays live until this ruling is accepted.
