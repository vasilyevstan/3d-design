# MERIDIAN 380 N10 (1:200): airframe assembly, as shipped in kit-b15G

Kit: `AirbusA380.gcode.3mf`, sha256 `3a9b9d6b…861`.
Frame: X runs aft from the nose tip, Y to starboard, Z up. Sizes are in mm. "Deposited" means measured on the shipped G-code.
The gear plates (G1W, G1A, C1, P0) have their own steps in the gear assembly notes.

## 1. Body joint (fore P1F + aft P1A)

1. **Station.** The body splits at **X 263.584**, 1.885 mm ahead of the fin. The **male key is on the aft part** and the **receiver is in the fore part**.
2. **One-way gable key.**
   - Section: 18.0 wide, vertical sides Z 25.0–34.0, a 45° roof to the apex at Z 43.0, a flat floor, and 12.0 engagement.
   - The male has a **3.0 × 45° chamfer on its lower starboard (right-wing side) edge only**.
   - **Right way:** hold both parts crown up, so the fin is up. The chamfered corner is then bottom-right when you look forward from behind the aft part, and it meets the chamfered corner of the receiver.
   - Turned 180°, the key collides by ≥ 1.0 mm and will not enter. Never force it.
3. **Clean first.**
   - The receiver has 0 support inside, because its roof self-supports in the crown-up print.
   - Snip the external tree support under the aft male flush. It sits on the hidden glue face.
   - Clear the two 0.6 × 0.6 glue grooves along the male's sides with a blade.
4. **Dry-fit.**
   - Slide the male straight in along the body axis until the two cut faces meet. The cut faces are the datum (shoulder).
   - Clearance is 0.15/side in CAD and 0.10–0.22 deposited. The fit has light preload at the side ribs (0.033–0.040) and at the roof (0.027). At the tip there is a 0.30 gap.
   - If it binds, check the hand (step 2) and look for strings. Do not sand the cut faces.
5. **Glue.**
   - Put thin lines of medium CA (or 2-part epoxy) in the **two side grooves only**.
   - **Do not glue:**
     - the cut faces' outer skin edge (squeeze-out shows on the seam);
     - the key roof or floor (preload surfaces);
     - the tip (keep its 0.30 gap).
   - Push home, so the faces touch all round, and hold for 30 s.
6. **Seam check.** Run a fingernail around the seam. Deposited limits:
   - gap 0.060 (≤ 0.10);
   - skin step 0.069 (≤ 0.08);
   - axis 0.0036° (≤ 0.10°);
   - Z offset 0.015.

   A felt step larger than one layer (0.12) means the faces are not seated. Separate the parts before the glue cures and reseat. The seam is a disclosed seam, not a panel line.

## 2. Spars, wings and stabilisers; engines and pylons; nose doors

1. **Wing spars.**
   - Slide the Forward-spar and Aft-spar (alloy) through the wing-root sockets in the fore body. The fore part holds every wing socket, spar and gear bay.
   - Push Wing-L and Wing-R on until the roots meet the fuselage.
   - Dry-fit both wings, then glue with a drop of CA at each spar exit.
2. **Tail.** Pass the Tail-spar through the aft part, then push Stabilizer-L and Stabilizer-R on and glue at the roots.
3. **Engines.**
   - Four GP7270 nacelle-plus-pylon parts: InL, OutL, InR and OutR. L/R are mirror parts; "In" is the inboard position.
   - Glue each pylon to its marked position under the wing, with its top flush to the wing lower skin.
4. **Nose doors (P3 `N-doors`).**
   - The fore body skin aft of the nose-leg slot prints closed.
   - The `N-doors` part keys into the open nose bay beside the leg.
   - Install it **after** the nose leg. Glue only at its bridge, never to the leg.
5. **Nose leg (for reference).** It enters the fore socket along its **8.5° axis**, on one straight push from clear to seated. G-INSTALL is gated over the whole stroke: 0 overlaps, minimum gap 0.0279 (≥ 0.02).

## 3. Stand (b10 s2c, one white piece, 0 support)

1. **Seat.** The peg is the oval post on the saddle. The receiving socket is in the fore belly, on a **10° body axis**, so the peg axis is **5° off world vertical**.
2. **Put on.**
   - Hold the aircraft level in roll, nose up.
   - Lower it straight down the peg axis: tilt the aircraft **15° nose-up** and keep the peg's long side along the fuselage.
   - Let it settle under its own weight; the seat sets the pitch. Do not press or twist it.
3. **Lift off** along the same axis, i.e. tilt 15° nose-up and lift straight up the peg. Never rock the aircraft sideways on the peg.
4. **Table mode.** Off the stand, the bogies swing flat and all 22 tyres touch. The aircraft sits level: pitch +0.05°, roll +0.001°.

## 4. Support removal per plate

| Plate | Support | What to do |
|---|---|---|
| **P1F fore** | Tree supports under the belly. The blockers `Blocker-N`, `Blocker-BR`, `Blocker-BL`, `Blocker-NBAY` and `Blocker-Receiver` keep support out of the three gear sockets, the nose bay and the joint receiver. | 1. Pull the belly and bay trees **straight down**. 2. The **stand-socket tree** pulls out **along the 10° socket axis**; a vertical pull hits after 1.68 mm. 3. Nose bay: SUP 0 mm³ (nothing to remove). 4. **Receiver: 0 support.** Clear strings only. |
| **P1A aft** | Tree supports under the aft male and belly. `Blocker-APU` keeps the APU nozzle clear. | Snip the trees from the male's lower glue face flush. Keep the grooves and chamfer intact. The nozzle lower lip may droop slightly. |
| **P2 flying surfaces** | Trees on Wing-L/Wing-R (about 1,500 support features each), a few under each stabiliser, none on the spars. | WLG sockets: 1. Snap off the external base tree at the bed. 2. Grip the internal tree at the mouth and slide it **straight out along the socket axis, 5.2 mm, no twist**. 3. Check the mouth chamfer and key flats, and clear strings with a 1.5 mm drill turned by hand. B sockets are "base only" (no internal tree). |
| **P3 engines** | Small trees under each nacelle (OutR the most) and under `N-doors`. | Snip them flush from the undersides. Do not twist the pylon tips. |
| **STAND** | **0 support**, 0 isolated starts. | Take it off the plate. |

## 5. Key numbers (b15G)

- **Length** 363.650 (fin and APU included). **Span** 398.750.
- **Deposited CG** X 161.797, measured from G-code part masses as assembled. The stress case at X 166.775 is ruled as the worst case.
- **Nose load on the table at X 161.797:**
  - solved stance 15.19 % (stress CG 12.11 %);
  - main-load splits f = 0/0.5/1 give 5.27/10.35/14.91 % (each ≥ 2.0).
- **Stand pitch:** 14.776–14.946° deposited (+15.0 ±0.5), roll 0.003°. The stand flexes 0.094° (cap 0.30).
- **Tipping:** min 24.25° (≥ 12°) with the 272.84 g aircraft plus the 20.57 g stand.
- **Clearances above the deposited base top:**
  - belly at the socket mouth 48.19 (≥ 45);
  - lowest main tyre over its whole swing 34.37, BL-bogie-A at −7° (≥ 25).
- **Stand to gear:** min 4.410 (≥ 0.50 static, ≥ 0.15 swept). Checked against r9d; only the N-leg changed in r9e.
- **Peg fit:**
  - play per side X 0.186, Y 0.195 (band 0.15–0.25);
  - yaw free play +0.162 / −0.098°;
  - seat pitch 9.87–10.00° on the body axis.
- **Stand:** neck stress max 0.684 MPa (cap 8); mass 20.91 g; print time 1 h 18 m.
- **Body seam:** gap 0.060, step 0.069, axis 0.0036°.

## 6. Airframe disclosures still in b15G

1. **C04: W-SKIN named exception.** There is one single-layer re-trace of 0.1026 × 0.969 at the left upper-deck window-recess corner, X 109 (body 108.97, −14.66, 44.0; print Z 35.72). The slicer planned the path that way; the geometry is unchanged. It is ≤ 0.12 and < 1 px at the owner camera. The b15G W-SKIN v6 against f136j reads 0.0250 PASS.
2. **C02: wing-gear pivot tail visible.** At the owner oblique camera the WR/WL W pivot tail shows 0.737/0.735 mm² on the stand and 0.716/0.714 mm² on the table, under a disclosed limit of 0.75. The margin is 0.013, which makes this a watch item.
3. **Nose-socket mouth ring, two-hop anchor.**
   - The middle loop of the three mouth-ring loops is 0 % backed by the layer below. It is anchored through two hops to the outer loop, which is 100 % backed.
   - Max centre spacing is 0.4418 (≤ 0.445) and reach 0.840 (≤ 0.85); immediate contacts 100 %.
4. **S-PRINT stair-step (stand).**
   - The 3-layer overhang is 44.09° (≤ 45°) at Z 51.08. The CAD faces have 0 steeper than 45° (max 44.47°).
   - The 1-layer slicer step peaks at 0.137 over 0.12 (48.8°) at Z 49.16. It prints with 0 support.
5. **LAND-ID (INFO).**
   - The fore G-code differs from f137 by 9 moves, all on layer Z 19.8752 at X 20.99–25.14, away from the ring loops (11 moves against f138c).
   - The full land-seat, ring, nose-bay and N-STOCK set was re-run on the shipped G-code and passes. Land-seat (d): step 0.159 at Z 18.675, CAD 45.02°.
6. **W-SKIN collar.**
   - The 0.60 mask collar around the nose socket void covers internal socket-wall stock 13.14–13.22 mm from the outer shell, not skin.
   - That wall is guarded by N-STOCK: 1.329 (≥ 1.20), with a hole control reading 0.550 FAIL.
   - Exterior skin inside the bay box is never masked (final2); the reproducer control reads 0.085 FAIL.
7. **Likeness items, inherited and not fixed in N10:**
   - **D05:** nacelle 42.60 vs 39.90 (+2.70).
   - **D09:** tailcone +1.06.
   - **D10:** forward body height 42.78 vs 42.05 (+0.73).
   - **D11:** wingtip fence 11.46 vs 12.00 (−0.55).
   - **D17:** radome tip Z −0.32.
