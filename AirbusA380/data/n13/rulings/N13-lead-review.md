# N13 lead review: make the take-off gear visible

Lead, 25 Dec, 23:5x. This is an independent review; the binding ruling comes after the panel files.

**Sources:**
- `S13/owner-N13.png` (1517 × 345) and my 4× crop `S13/lead/owner-gear-x4.png`;
- `n12/publish/gear/views/n12/R2.6-1-photo-pairs.png`;
- Airbus `A380-AC.pdf` p. 85 (pit rules), p. 87 (FIGURE 2-9-0-991-002-A01, rendered as `S13/lead/ac-p87.png`) and p. 37;
- `N12/N12-critic.md` §S03 (chrome photo measurements);
- `N12/lead/pivots.json`;
- `scripts/n10/gear/g1/r9/e/srcp/n10_g1_geom.py`.

## 1. What the owner sees, and why N12 read as "no change"

- **Scale at the owner's camera.** A main tyre (7.00 mm) spans 34–36 px, so the scale is about **5.0 px/mm** at the gear.
- **Visible gear today:**
  - the port WLG shows about 25 px (≈ 5 mm) from the wing or fairing underside to the bogie beam;
  - the BLG bogie tops touch the belly-fairing line. The N12 critic measured the BLG gland 0.35 mm below the fairing, and only
    0.67 mm (W) and 0.93 mm (B) of leg above the tyre tops.
- **The N11 → N12 changes at this camera are small:**
  - 5° of pitch;
  - 13–19° of bogie tilt. This moves the W front wheel by about 6.35 × sin 15° ≈ 1.6 mm, or about 8 px;
  - a Ø1.455 starter recoloured, about 7 px.

  None of these changes the gear's proportions: the bogies still sit tucked under the belly and wing. This confirms the
  conductor's diagnosis.
- **Visibility bar for N13 (lead):**
  - the change must move the bogies at least **10 px** at the owner's camera (about 2 mm);
  - it must change the leg **proportion**: exposed alloy piston between the white gland and the bogie at least 3× N12's.
  - A uniform +1.1 mm (about 5–6 px) would repeat N12's "no change".

## 2. Airbus data: what p. 87 does and does not give

- **p. 87 pit depths below the static ground line, zero clearance:**

  | Gear | Depth | At 1:200 |
  |---|---|---|
  | NLG | 576 mm | 2.88 |
  | WLG | 802 mm | 4.01 |
  | BLG | 804 mm | 4.02 |

  These are the "extension/retraction" envelopes.
- **What the depth contains.** Per p. 85, the gear is in the "maximum grown condition" with the weight taken off. The depth is
  therefore the **lowest tyre point** of the unloaded gear, and contains:
  1. the oleo extension;
  2. the tyre recovering from its loaded to its free (grown) radius;
  3. for WLG and BLG, the drop of the lowest tyre from the unloaded bogie tilt.

  It is **not** the oleo stroke. The N12 critic used it as the stroke, which overstates the main-gear drop.
- **Converting to the model:**
  - The model's tyres are round at the free diameter (main 7.00 mm, nose 6.35 mm), and the table heights match the p. 37 MRW
    column within 0.25 mm. So the model's static axle already sits (r_free − r_loaded) high, and recovery term (2) is already
    "in" the model.
  - The needed model drop at the bogie pivot is therefore depth − (r_grown − r_free), about −0.08 mm, minus the tilt term.
  - Tilt term = half-wheelbase × sin θ. The model wheelbase is 8.50 mm (1.70 m), both W and B, from `pivots.json` tyre extents
    (W 15.5, B 24.0, minus 7.0).
  - θ (bogie unloaded, relative to the body) is taken from the solved lift-off photos: W 17–21°, B 10–12° (N12 ruling).

  | Gear | Tilt term | Needed pivot drop |
  |---|---|---|
  | NLG | — | **2.80 mm** |
  | WLG | 4.25 × sin 19° = 1.38 (or 0.85 m × sin 19° at full size) | ≈ 4.01 − 0.08 − 1.38 = **2.55 mm** |
  | BLG | 8.5 × sin 11° = 1.62 for the front axle at 2 × 1.70 m. If the real BLG pivot is near the centre axle, it is 1.62–1.65 | ≈ 4.02 − 0.08 − 1.62 = **2.32 mm** |

- **Independent photo check (critic chrome, tyre-scaled, camera-independent).** Airborne exposed piston:
  - W 3.0–3.75 mm, mean 3.47;
  - B 3.55–4.00 mm, mean 3.76;
  - N 4.05–4.45 mm, mean 4.25.

  Deficits against N12 static: W 2.50–2.70, B 2.33–2.50, N ≈ 2.8. This agrees with my p. 87 derivation within 0.2 mm.
- **R2.6-1 position residuals (my reads on the board), photo bogie centre below the model's, in mm via tyre scale:**

  | Photo | WR | WL | BR | BL | Mean | Camera rms |
  |---|---|---|---|---|---|---|
  | TO4 | +3.3 | −1.3 | +3.1 | +1.1 | 1.5 | 12.8 px ≈ 2.1 mm |
  | TO2 | +1.4 | +4.8 | +2.9 | +4.4 | 3.4 | 25 px ≈ 2.2 mm |

  The pooled mean is 2.4 ± 0.8 mm. This is consistent with the above, and too noisy to be a gate datum alone.
- **Model-specific correction.** The model's bogie centre is **2.10 mm forward of its pin** (W: pin 169.975, mid-axle
  167.875; B: 186.355 against 184.255). At the hung angles (body W 17.7°, B 12.0°) it already sits 2.10 × sin θ lower than a
  centred-pin bogie: W **0.64 mm**, B **0.44 mm**. So matching the chrome length needs pivot drops W ≈ 2.5 and B ≈ 2.3, while
  matching the bogie-centre position needs W ≈ 1.9 and B ≈ 1.9. Both are inside ±0.3 of **W 2.2 / B 2.1 / N 2.7**, my
  provisional strokes.

  At the owner's camera that is about **11 px** (W) and **10.5 px** (B) of bogie drop, and the exposed piston goes from about
  0.7–0.9 mm to about 2.9–3.0 mm (×3.3–4).

## 3. Consequences for pose, stand and table

1. **Pitch stays 10.00°**, on the P1F socket at 10.002°, so no airframe re-slice is needed.
   - The rotation point (rear BLG tyre) drops about 2.1 mm in the body frame. The wheel-contact strike angle rises from 11.7° to
     about 13.0° (Airbus quotes 13.5° fully extended).
   - The tail clearance at 10° rises from +2.38 to about **+4.3 mm** (+2.1 × cos 10°).
   - G-TAILSTRIKE (≥ +2.00, N11 and 11.25° controls) is kept.
   - A higher pitch is not justified: real lift-off is about 10°, and the owner's complaint was the 15° pose.
2. **Stand.** The bogies drop about 2.1–2.2 mm toward the base, so S-STAND (deposited 4.410 now) and G-LIFT v4d/K-NECK must
   be re-run on the extended gear.
   - The s4a neck rises between the BLGs, so the lateral gap does not shrink much. The swept volume does move down 2.1 mm
     where the neck flares.
   - The peg and socket are unchanged.
3. **Table.** The compressed state must reproduce **N12 static geometry exactly**:
   - a hard seat at the top of the stroke;
   - T-STANCE with 22 tyres and the 0.0185 gap bound unchanged.

   Load available to compress: 273 g × N-SHARE (nose 12.1–15.2 %), so about 33–41 g on the nose and about 58–60 g per main.
   This is ample against PLA friction.

## 4. Mechanism screen (lead estimates; the challenger owns the deposited numbers)

| # | Option | Likeness | Failing dimension (lead estimate) |
|---|---|---|---|
| M1 | **Gravity slider at the existing gland split.** The alloy lower slides on its D-spigot into the white upper. | Best: the real oleo look, a longer alloy piston. | **Engagement length.** On the stand the bogie rests on its front-low stop. Its CoM is about 2.0 mm off the pin, so the hanging lower assembly carries an off-axis moment, e ≈ 1.6–2.0 mm. For a cocking ratio ≥ 3 at μ 0.40, the spigot needs ≥ 3 × 2μe = **3.8–4.8 mm engaged at full extension**, plus a 2.2 stroke, so **6.0–7.0 mm** of bore. The white upper offers gland → land ≈ **3.2 mm** (W 7.674 → 10.874, B 7.927 → 11.127). It **fails by ~3–4 mm** unless the bore runs into the tenon and airframe socket: that changes P1F / P1A / P2, loses byte identity, and the tenon (1.6 × 2.16) leaves a bore ≤ 0.7. Second issue: the D-flat yaw play. |
| M2 | **Elongated pivot journal.** The bogie pin rides in a vertical slot of stroke s (no oleo slide). | Good: the bogie drops and the leg (cheek) looks longer. | No sliding moment: the stop moment is reacted at the pad, and slot-wall loads are lateral, so a G-R-class ratio is likely. Table collision: with the slot in the cheek, cheek bottom Z ≈ 3.50 − (s 2.2 + r 1.38 + c 0.15 + w 0.45) ≈ **−0.7 (fails)**. With the slot in the lug and the pin on the cheek, the lug top reaches ≈ 3.5 + 4.2 = **7.7, against gland W 7.674 / B 7.927 (marginal)**. The stop pad must work at the slot end only. Needs a CAD screen. |
| M3 | **Manual two-position leg.** Pull down for the stand, push up for the table; friction-held. | As M1. | Holding friction without clicks (owner: none; PLA interference fits wear), plus 5 legs to set each time, against "simple". |
| M4 | **Fixed uniform +1.1 mm** (AC p. 37 300 t column). | Table realistic at 300 t. | **Visibility:** about 5–6 px at the owner's camera, which repeats N12. |
| M5 | **Fixed full extension; table on extended legs.** | Stand exact. | Table belly +2.2–2.8 mm (+0.44–0.56 m) above any p. 37 column: stilts. Owner: "sit normally". Rejected, as in N12. |

Lead's provisional order: **M2 (if the CAD screen clears the table and the gland) > M1 (only if ≥ 6 mm of bore exists inside the
leg) > M3 > M4**. The binding choice comes after the challenger's numbers.

**NLG.** One straight Ø1.70 strut on the 8.5° axis, with the gland collar at Ø2.00 Z 7.2–8.0. The same options apply; N has no
bogie moment, so M1 is more plausible on the nose than on the mains. A nose-only M1 with mains on M2 is acceptable if each meets
its gate.

## 5. Other cues visible in `owner-N13.png`

1. **Rudder and fin show pink and white streak speckle, and the "380" and "MERIDIAN" edges are ragged** in the owner's viewport.
   See `lead/owner-fin-x3.png`: streaks along the rudder, about 20–60 px at 3×. This reads as worn paint or a defect, not a
   livery.
   - Likely cause: coincident-face z-fighting between two display meshes, or per-face colour islands from the print split.
   - Check blend `cee0dadf`:
     - overlapping objects on the fin and rudder skin (co-planar faces within 0.01 mm);
     - white material IDs inside the red field.
   - Fix in the blend's display only, with no print change, if confirmed.
   - Gate: 0 co-planar duplicate faces and 0 white faces inside the red field at the owner's camera. Control: N12 blend fails if
     the speckle is real.
2. **The stand neck** fills the gear area at this camera (white, about 30–40 px wide behind the BLG). It is unchanged and accepted
   (minimal white stand). The lowered bogies will read more clearly against it.
3. **Gear detail** (owner ask): the torque links on the mains are absent (N11 item 4). Extending the oleo makes their absence more
   visible.
   - Option: a fixed half-link on the white upper only. It does not articulate, so there is no mechanism.
   - This is the defender's call on cost and likeness, and is secondary to the extension.

## 6. Gates I expect to rule (each must FAIL on N12)

- **G-VIS-OWNER.** At the re-solved `owner-N13` camera, bogie-centre drop against N12 ≥ **10 px** on the near WLG and near
  BLG, and exposed alloy piston ≥ **3×** N12's in px. Control: N12 reads 0 px and ×1.0 (FAIL).
- **G-PHOTO-POS.** TO2 and TO4 photo-minus-model bogie-centre vertical residual: |mean over 8| ≤ **1.0 mm** (N12 ≈ 2.4,
  FAIL). Per-photo camera rms is reported.
- **G-STROKE.** On the stand (deposited) the pivot drops relative to N12 static by **W 2.2 / B 2.1 / N 2.7 ± 0.3**. On the
  table it is **0.00 ± 0.02**. Control: one leg stuck mid-stroke fails T-STANCE (22 tyres, ≤ 0.0185).
- **G-EXTEND.** Gravity against friction ≥ **3.0 at μ 0.40**, with deposited clearances and the stop moment included. Control:
  CoM offset +1.0 mm, or engagement −50 %, fails.
- **G-RETAIN / G-YAW.** The extended stop holds, with deposited catch ≥ 0.30 per side. Yaw ≤ ±2.0°. Control: catch removed and
  round spigot both FAIL.
- **Re-runs:** G-TAILSTRIKE (≥ +2.00; N11 and 11.25° FAIL), S-STAND, G-LIFT/K-NECK, G-R, G-STOP and BOGIE-DIR at the new pivot
  position.

**Scope:** G1W, G1A and P0 (and the NLG in G1A) only. P1F / P1A / P2 / P3 stay byte-identical. Caps as A1.1 (G1W + G1A + P0 ≤
3:35 / 40.2 g / 78), unless the ruling re-rules them with a reason.
