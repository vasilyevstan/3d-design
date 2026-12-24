# MERIDIAN 380 N11 (1:200): airframe assembly, as shipped in kit-b18

Kit: `AirbusA380.gcode.3mf`, sha256 `a60e8fa5…` (full sha in MANIFEST.sha256). 9 plates, 53.90 h, 675.78 g, 667 colour changes.
Frame: X runs aft from the nose tip, Y to starboard, Z up. Sizes are in mm. "Deposited" means measured on the shipped G-code.
The gear plates (G1W, G1A, C1, P0) have their own steps in the gear assembly notes (P0 = gear p0d9, G1 = gear d9).

What changed against N10 (kit-b15G): only P1A (aft body: tail details), P2 (stabiliser hinge/split lines), the STAND
(s3c) and the gear plates. P1F and P3 are byte-identical to N10. The body joint, spars, wings, engines and nose doors are
unchanged, so sections 1 and 2 are the N10 text.

## 1. Body joint (fore P1F + aft P1A)

Unchanged from N10: the P1A changes are tail-only and G-BYTE v3 holds the rest of the plate, joint included, to N10.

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
   - **Do not glue:** the cut faces' outer skin edge (squeeze-out shows on the seam); the key roof or floor (preload surfaces); the tip (keep its 0.30 gap).
   - Push home, so the faces touch all round, and hold for 30 s.
6. **Seam check.** Deposited limits: gap 0.060 (≤ 0.10); skin step 0.069 (≤ 0.08); axis 0.0036° (≤ 0.10°); Z offset 0.015. A felt step larger than one layer (0.12) means the faces are not seated; separate before the glue cures and reseat.

## 2. Spars, wings and stabilisers; engines and pylons; nose doors

1. **Wing spars.** Slide the Forward-spar and Aft-spar (alloy) through the wing-root sockets in the fore body. Push Wing-L and Wing-R on until the roots meet the fuselage. Dry-fit, then glue with a drop of CA at each spar exit.
2. **Tail.** Pass the Tail-spar through the aft part, then push Stabilizer-L and Stabilizer-R on and glue at the roots.
   - N11: the stabiliser root/spar joint is unchanged (G-SPAR-JOINT: aft 11 layers, max XOR 0.0069; stab clearance L 0.265, R 0.253).
   - The new elevator hinge lines (T5) and split lines (T6) are on the upper skin; keep glue away from them.
3. **Engines.** Four GP7270 nacelle-plus-pylon parts: InL, OutL, InR and OutR. Glue each pylon to its marked position under the wing, with its top flush to the wing lower skin.
4. **Nose doors (P3 `N-doors`).** Install **after** the nose leg; glue only at its bridge, never to the leg.
5. **Nose leg (for reference).** It enters the fore socket along its **8.5° axis** on one straight push (see the gear notes).

## 3. Stand (b10 s3c, one white piece, 0 support)

s3c = the N10 stand with the S3C-ROOT root (fb1, cone root 38 / 0.72) and raised to the N11 height band. The peg and
seat geometry and the handling steps are unchanged.

1. **Seat.** The peg is the oval post on the saddle. The receiving socket is in the fore belly, on a **10° body axis**, so the peg axis is **5° off world vertical**. Build pitch 15.0, base 156 × 64 × 3.0.
2. **Put on.** Hold the aircraft level in roll, nose up. Lower it straight down the peg axis: tilt it **15° nose-up** and keep the peg's long side along the fuselage. Let it settle under its own weight; do not press or twist it.
3. **Lift off** along the same axis (tilt 15° nose-up, lift straight up the peg). Never rock the aircraft sideways on the peg. G-LIFT (exact stroke to the endpoint 14.1428): peg min 0.180, other parts conservative min 0.351 (≥ 0.30).
4. **Table mode.** Off the stand, the bogies swing flat and all 22 tyres touch.

## 4. Support removal per plate

| Plate | Support | What to do |
|---|---|---|
| **P1F fore** | Unchanged from N10. Tree supports under the belly; `Blocker-N`, `Blocker-BR`, `Blocker-BL`, `Blocker-NBAY` and `Blocker-Receiver` keep support out of the gear sockets, nose bay and joint receiver. | 1. Pull the belly and bay trees **straight down**. 2. The **stand-socket tree** pulls out **along the 10° socket axis**. 3. Nose bay and receiver: 0 support; clear strings only. |
| **P1A aft** | Tree supports under the aft male and belly. `Blocker-APU` keeps the APU nozzle clear; **new in N11:** `Blocker-TAIL` and `Blocker-SHROUD` keep support off the visible tail skin, the hinge grooves and the starboard APU intake. SUP: support top under T7 98.4 (limit 98.6). | Snip the trees from the male's lower glue face flush. Keep the grooves and chamfer intact. Do not scrape the tail: the T1/T3 hinge grooves and the starboard intake are printed detail. |
| **P2 flying surfaces** | Trees on Wing-L/Wing-R, a few under each stabiliser, none on the spars (as N10). | WLG sockets as N10: snap off the external base tree at the bed; slide the internal tree **straight out along the socket axis, 5.2 mm, no twist**. Do not run a blade along the stabiliser upper skin (T5/T6 lines). |
| **P3 engines** | Unchanged from N10. | Snip flush from the undersides. Do not twist the pylon tips. |
| **STAND** | **0 support**, 0 isolated starts. | Take it off the plate. |

## 5. Key numbers (b18)

- **Length** 363.650 (fin and APU included). **Span** 398.750.
- **Deposited CG** X 161.797 (shipping case); the stress case X 166.775 is the ruled worst case. Aircraft 272.84 g.
- **Stand pitch:** 14.750–14.927° (band 15.0 ± 0.5), roll 0.003°. Flex 0.1201° (cap 0.25).
- **Tipping:** min 22.40° (≥ 18°) with the 272.84 g aircraft plus the 21.05 g (deposited) stand.
- **Heights above the deposited base top** (G-STAND-PROP): belly at M 55.27 (band 54.5–56.5); lowest main tyre over its whole swing 41.46, BL-bogie-A at −7° (≥ 40.5).
- **Stand to gear:** static min 4.410 (≥ 0.50; swept ≥ 0.15).
- **Peg fit:** play per side X 0.186, Y 0.195; yaw free play +0.162 / −0.098°; seat pitch 9.87–10.00°.
- **Stand:** stress max 0.769 MPa (cap 8); slicer 21.39 g; print time 1 h 22 m. S-PRINT: overhang max 44.45° at Z 60.92 (≤ 45), neck lean 37.22° (≤ 40), CAD max 44.353°.
- **Body seam:** gap 0.060, step 0.069, axis 0.0036°.

## 6. Tail details in N11 and disclosures

Shipped tail and stabiliser details (P1A = T3oT1, P2 = graft B):
- **T3** rudder hinge groove (lower) and **T1** upper rudder hinge line (from Z 92.09 to the nominal station end Z 117.491; 116.533 is the cropped G-POS sample maximum).
- **T7** and the **M5 starboard** APU cooling intake.
- **T5** elevator hinge lines on both stabilisers (end at |Y| 48.333) and **T6** split lines at 12.2 and 43.5 (the 43.5 notch is withdrawn).

Withdrawn and disclosed (full camera tables in README-kit-b18.md):
- T2 (rudder split / TE notch): with-notch and groove-only variants both failed G-VIS or read as a scratch.
- T4.
- M5 port intake.
- the T6 43.5 notch (its line ships) and the T6 71.5 line.

Airframe disclosures carried from N10 (P1F/P3 byte-identical): C04 W-SKIN named exception at X 109; nose-socket mouth ring two-hop anchor; LAND-ID (INFO); W-SKIN collar; likeness items D05, D09, D10, D11, D17 (see the N10 notes). The N10 S-PRINT stair-step item is superseded by the s3c numbers above. The C02 wing-gear pivot item moves to the gear notes (gear d9).

N11 gate-reader disclosures (data/rulings, README-kit-b18.md):
- G-WALL 2c and K-MERGE are N/A on P2 (0/689 excluded intervals with N10 stock). On P1A, K-MERGE was planted at the 6/247 in-scope intervals and FAILs (margin 0.079).
- evvis v3 is INFO only (WSKIN-9).
- K-RIM-M5 is recorded only.
- Mass convention: 675.76 g (packed per-slot) vs 675.78 g (plate accounting).
