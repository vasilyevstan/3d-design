# Boeing 747-121(A/SF) — 1:160 kit (C35)

**Print PW-R first (plate 3, 2:33), then PB-C35 (plate 8, 0:43).** Do not start P1, PW-L or PE
until the owner's photos of both proofs show a sound wing, a clean belly sample and a good root fit.
**Physical status: NOT PASS.** A clean preview is not a finish test.

The last two forebody prints showed sagging or ribbed wing undersides; the later print also showed belly ridges.
Each complete wing now stands on its root, so the lower skin builds up the side instead of bridging between support tips.
P1 is the forebody alone, with finer belly layers and two integral white tenons.

![The right wing standing on its root on the print bed, before slicing](views/c35-pw-r.png)

1. **PW-R is the real right wing.** At the first layer, check whether the brim bonds to the root;
   record it if it stays separate. Watch for root lift or tip wobble during the print. Stop on either
   and send photos before printing PB-C35. Let it cool and [clean it](#clean-the-parts). Photograph both
   skins, the tip, the root pocket and the two pylon slots. Look for fused, continuous skin without
   loose strands, ribs or shift marks, a straight tip and four intact flap-track tabs. No strand
   should hang below the outboard land of the outer pylon slot.
   - **At about 40, 80 and 120 mm of build height**, look for light under every root edge. There
     should be none. With motion stopped and the nozzle clear, lightly touch the plate beside the
     part. The root must not rock. The 10 mm brim is separate in the sliced paths; the root itself
     must hold to the bed.
   - **During the top 30 mm**, watch for sway as the nozzle passes. After cooling, check the top
     30 mm for layer shift or wobble marks. Check that the brim lifts off cleanly without root damage.
2. **PB-C35 is a white belly and tenon sample.** Check that the support peels off without scars
   and there are no visible contour ridges at 350 mm. Dry-fit PW-R on the right tenon as in
   [assembly](#assembly). It should slide on one way by hand (≤ 10 N); gap and step each ≤ 0.15 mm.
   Photograph the underside and the fitted joint from the front. Do not glue the sample.
3. **Stop on a defect.** If both proofs look right in the photos, continue with the
   [gear and seam checks](#owner-proof-sheet) before printing the long jobs. Dry-fit the wing
   leg and both pylons when available. Check the same features on PW-L.

**If PW-R fails, stop and send photos.** These are options for a revised file, not settings to
change on this one. Use one photo-approved fallback and one reprint per failure.

- **Root lift or edge peel:** keep the 10 mm brim and set `brim_object_gap` to `0.00` on the
  revised plate. After cooling, carefully trim any residue on the bevel edge with a knife.
- **Root holds but the tip sways or shifts:** use a 15 mm brim and 50% outer-wall speed above
  build Z 100 mm. The next option is a modelled breakaway prop under the tip's trailing edge.
- **Two failures = STOP.** Discuss options with the owner before another attempt. PW-L must
  mirror the proven PW-R recipe. Keep P1, PW-L and PE on hold until both proof photos pass.

PB-C35 proves the X152–178 belly only; the rear belly keel X239–263 (24 mm first road without
interface underneath) is unproven until the owner's P1 print. Check it on the print.

![C34 and C35 assembled undersides at the same camera and scale; CAD, not printed finish](views/c35-underside.png)

**Do not mix an earlier forebody or wing panel with C35.** The wing joint now meets the white
fairing. The exposed wing strut remains **13.38 mm**. Each main truck prints captive on its pin;
there is **no wire** to fit. The trucks tilt as units; individual wheels do not spin. The nose is fixed.

The short upper deck follows Boeing's D6-58326 and photographs of the 747-121(A/SF). The
[main-deck windows](views/c31c-windows.png) follow the passenger configuration: 72 left, 81 right
and five door panes on each side. All 163 are flush in CAD and present in the packed paths, with no separate glazing.
The left gap is for the cargo door. The four-colour model carries no titles, registration or logo. The fin has four stripes over a ring arc.
At 441.6 × 372.8 × 120.8 mm the body exceeds the P2S bed diagonal, so it prints in two sections
with a one-way glued key. The [Blender file](Boeing747.blend) shows it on the table and on its 15° stand.

## Plates and proof jobs

Open [Boeing747.gcode.3mf](Boeing747.gcode.3mf) on a **Bambu Lab P2S, 0.4 mm nozzle, textured PEI, PLA Basic**.
Send one plate at a time. Keep the supplied orientation, scale, supports and AMS mapping. Do not re-slice.
The file holds the sliced plates only, without the models, so Bambu Studio opens it in **Preview** and prints
the checked G-code as is. Look for **ten plates**, **PW-R: 991 layers** and **PB-C35: 143 layers**.
If Studio offers to slice or shows an older seven-plate kit, stop. The names are job labels, not
plate numbers: for example, **P4 is plate 6**. The table starts with the two finish proofs.

| Item | What prints | Layers and recipe | Time | Filament | Changes (J-7 / seeded) | Cap (time / g / changes) | Status | SHA-256 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| PW-R | Plate 3: complete right wing, first proof | Root down, 0.16 mm after 0.20 first; 10 mm brim, trees at four tab starts, lamp tower | 2:32:46 | 43.70 g | 24 / 25 | 3:00 / 45 / 40 | NOT PASS | `54d7ebc98917d175456f893e7f0f13ada6fa4613f97bc82f85b85415c5b6af69` |
| PB-C35 | Plate 8: belly and both tenons | P1 belly recipe; mono white, no tower | 0:42:40 | 12.50 g | 0 / 0 | 0:45 / 25 / 0 | NOT PASS | `9fd296f0ec277d7381d8e92aeed2e671661d93825648756cf791fdacc20d0f09` |
| PJ-T32 | Plate 9: four captive main units, no nose | 0.16 mm after 0.20 first; mono white, modelled stock, no tower | 0:40:02 | 3.51 g | 0 / 0 | 1:15 / 15 / 0 | NOT PASS | `1cfe48bf9a4e80dcac54c48864d7a655aeccf24c992c327c77bb6467d47f4047` |
| PJ-S31 | Plate 10: fore key and aft sleeve samples | 0.24 mm after 0.20 first; two-layer raft, tree supports, solid keys; mono white | 0:51:05 | 25.62 g | 0 / 0 | 1:15 / 30 / 0 | NOT PASS | `fa3da13b2fb490f016b0ed53888593067ea8436f0fc78e32c8fc343c9e7c944c` |
| P1 | Plate 1: fore fuselage, white fairings, wing tenons and seam key | Two-layer raft, trees; 0.10 mm belly, 16 × 0.20 mm, then 0.24 mm; prime tower | 8:31:54 | 219.37 g | 105 / 106 | 12:30 / 300 / 186 | NOT PASS | `90694a13aeb1b762f60f9b21582921fb073a0a38a0abe639d6b698206fd64a72` |
| P2 | Plate 2: aft fuselage, fin and tailplanes | 0.24 mm, 0.28 above object Z 44.40; two-layer raft, trees, solid zig-zag sleeve, prime tower | 20:02:45 | 368.91 g | 601 / 602 | 23:00 / 420 / 700 | NOT PASS | `93d91c7e30738ab366e86f3901283f5543662c10abdc3d22fc81a8b3aa6f3930` |
| PW-L | Plate 4: complete left wing | Root down, 0.16 mm after 0.20 first; 10 mm brim, trees at four tab starts, lamp tower | 2:33:23 | 43.74 g | 24 / 25 | 3:00 / 45 / 40 | NOT PASS | `4b18f05d63dfb26b0799df5b8e8477cabe71af7e44ab495664ee40ebe4be9e00` |
| PE | Plate 5: four engines with integral pylons | 0.24 mm after 0.20 first; 2 mm brims, no raft or supports, prime tower | 3:35:26 | 63.56 g | 102 / 103 | 4:58:29 / 99.14 / 105 | NOT PASS | `bea06dabb028c1b9f8245f40b04510609a698031426f6fe3f6faab344c1337ef` |
| P4 | Plate 6: stand, upright | 0.24 mm after 0.20 first; no support; mono white | 1:40:59 | 69.78 g | 0 / 0 | 2:00 / 85 / 0 | NOT PASS | `3a3e9b377ea04fc2142629df38b1ba9a803dc5a6b40b3af859728ada499daa46` |
| P5 | Plate 7: four captive main units and fixed nose | 0.16 mm after 0.20 first; modelled stock under mains, support under nose, slots 1 and 4, prime tower | 2:04:34 | 28.75 g | 44 / 45 | 2:30 / 36 / 55 | NOT PASS | `c706863d455030363956886fcc3c1dbb0b78a66afa25fece613f29acbbbd2ae1` |
| Kit | Plates 1–7: aircraft and stand | PW-R counts once; exclude the three coupons | 41:01:47 | 837.81 g | 900 / 906 | 43:30 / 930 / 1050 | NOT PASS | `2d65d3d2103c495b38821e2edadf0bbf7987e868c4cb6e478cc3d66eb6bb2319` |
| All ten | Kit plus PB-C35, PJ-T32 and PJ-S31 | Plates 1–10 | 43:15:34 | 879.44 g | 900 / 906 | Kit and proofs capped separately | NOT PASS | `2d65d3d2103c495b38821e2edadf0bbf7987e868c4cb6e478cc3d66eb6bb2319` |

- Plate hashes cover the individual G-code streams. Both totals give the **whole archive** SHA-256.
  P1 changed; PW-R, PW-L and PE replace P3. PB-C35 is new. P2, P4, P5, PJ-T32 and PJ-S31
  are byte-identical to [C34](https://github.com/vasilyevstan/3d-design/tree/e6381b4/Boeing747).
  Times include startup; grams sum the per-slot header values, including purge, stock and supports.
- J-7 counts actual slot changes (`M620 S0A` through `M620 S3A`) after machine startup and before
  end code, starting with the last startup load. Seeded adds the first load on each multicolour plate.
  The caps use seeded counts.
- **P1 and PB-C35:** Three concentric interface layers, zero spacing, 0.20 mm top gap and
  0.35 mm side clearance. The coupon uses the same settings, not the same individual branches.
- **[PE engine plate](views/c35-pe.png):** `raft_layers 0, enable_support 0, raft_first_layer_expansion −1 (inactive, inherited); C34 engine recipe unchanged.`
  The engines retain the C34 relative layout; PE translates all four +2.50 mm in bed Y.

| AMS slot | Filament | Where it goes |
| --- | --- | --- |
| 1 | Porcelain / warm white `#F3F1E9` | Body, belly, fairings, wing lights, cheatline, fin, cowls, legs, hubs, stand and three proof jobs |
| 2 | Dark green `#267156` | Lower fuselage band, fin stripes |
| 3 | Alloy / light grey `#A6ACB0` | Windscreen, main-deck panes, wings, inlet lips, spinners and cores |
| 4 | Blue black / Charcoal `#243542` | Upper band, visor, upper-deck lights, fin stripes, APU nozzle, fans, tyres and brake packs |

**Print orientations.** On PJ-T32 and P5 the four mains stand upright on their tyres. Viewed from the front
of the bed, the mains run **left body, left wing, right body, right wing**. P5 adds the upright nose to their
left. Keep them labelled as you lift them off; the sides are the pilot's left and right facing the nose.

## Clean the parts

1. **PW-R and PW-L.** Let the plate cool and support the wing near the root as you release it.
   Remove any attached brim without rounding the bevel or the pocket mouth. If the brim was detached,
   record it rather than treating it as proof of stability.
   Clip the small support branches away from the four trailing-edge tabs. **Keep all four tabs.**
   Check the gear socket, pylon seats and tenon pocket for residue. Stop if a strand hangs below
   the outer pylon land or a tab is fused. There are no tongue blocks or seat pads to pull out.
2. **PB-C35 and P1.** Remove the raft, clip the tree trunks in sections and peel the interface
   away from the belly. Check the finish and the bearing faces of the tenons before fitting.
   On P1, check the stand opening, body gear sockets and rear keel as well.
3. **PE.** Trim the 2 mm engine brims flush at the inlet rims. Keep the pylons on their engines.
4. **PJ-T32 and P5. Lift each modelled stock block away** from the cooled main unit. Flex the plate to release the unit,
   hold the tyres and cheeks, and pull the single white block straight down, away from the eye.
   The design leaves a 0.16 mm air gap. Inspect against a light. Do not pry, drill or glue the bearing.
   Stop on a trapped strip, fusion, binding, whitening or a crack. Remove the separate slicer support
   under the fixed nose oleo on P5.
5. **P2 and PJ-S31.** Remove the two-layer raft and peel off the trees slowly. On P1 and the
   seam proof, feel along the underside of the male key's tip and scrape any droop flat before fitting.
6. **P4 (plate 6).** No support. Check the stand peg is clean.

## Assembly

Complete the [proof checks](#owner-proof-sheet) first. Dry-fit the colour units before gluing anything.

1. **Seam.** Dry-seat the fore and aft halves three times (≤ 10 N; gap and step ≤ 0.15 mm).
   The [centred key](views/c31b-seam-key.png) is flat on top (12 mm) and pointed underneath.
   The nominal design uses 0.10 mm clearance per side and 18 mm engagement; the C35 deposited
   checks measured 0.1041–0.1132 mm and 18.695 mm, respectively. Upside down it stays at least 0.94 mm
   outside the mouth; a roll of 20°–340° is blocked by at least 1.06 mm. Do not force it.
   Glue both seam faces and the male key, clamp on the outer skin with tape or bands nose-to-tail, cure 24 h.
2. **Wings and engines.** With the body upright, align the [root pocket](views/c35-root-joint.png)
   with the 18 × 3 mm body tenon. Slide each wing **down and inboard at 45°** toward the fuselage.
   Do not push horizontally or twist. Dry-fit first: the faces should seat flush on either side
   of the intentional 0.35 mm V-line. Check the tip angles from the front. Glue the mating face
   and tenon on P1 only. Fit each engine's pylon key straight up into its slot without forcing it.
3. **Gear.** Dry-fit all five upright units in their keyed sockets. The two longer mains go under the wings,
   the shorter pair under the body. Check all 18 tyre flats on glass or stone and repeat T-Q below.
   Fit each leg with a small dot of gel CA **at the socket only**. Keep the pin, eye and truck free.
   No wire, hinge assembly or adhesive at the joint.
4. **Stand.** Lower the aircraft along the peg at 15° until the belly seats. Do not glue it.
   The 5.0 × 4.0 mm peg seats 15.78 mm into a 5.4 × 4.4 mm socket, leaving 0.20 mm per side.
   Maximum calculated rock is 1.45°. To remove, lift along the peg.

Lift roughly level (within ±5° pitch and ±3° roll) or straight off the stand. Set down within 5° of level
and allow the trucks to slide and settle. Wider handling angles require separate filmed releases.

![C35 root joint: body tenon above, wing pocket below](views/c35-root-joint.png)

## Gear

- Each main truck and its pin print as one moving body inside the leg's closed eye.
  Nominal CAD dimensions are a Ø1.48 mm pin and Ø2.16 mm bore. The smallest gap in the sliced paths is **0.202902 mm**.
  P5 drilled-eye wall: **N/A – printed pin, C32 A2**. The internal bead-gap check still applies.
  Loaded eye clearances are 0.840 mm body and 0.765 mm wing.
- The pin gap clears the 0.20 mm limit by **0.002902 mm**. The stock block has 0.199264 mm of
  withdrawal clearance, **0.029264 mm** above the 0.17 mm limit. These are digital clearances,
  not printed running play or release force. Check both on PJ-T32.
- **Bottom strap (AM45).** Four full 0.16 mm courses (height *h* = 0.64 mm) cover the central
  **1.30 mm in u** along the 2.16 mm span. The required transverse breadth *b* is **≥ 1.16 mm in v**
  (working band |v| ≤ 0.58 mm). The deposited breadth is 1.271–1.272 mm. At 1.08 N·mm, calculated
  bending stress σ = 6M/(b·h²) is 12.4 MPa as sliced and 13.6 MPa at the CAD breadth of 1.16 mm,
  below the 15 MPa limit. A 1.00 mm breadth gives 15.8 MPa and fails. This is not a strength test.
- On the 15° stand the calculated truck angles relative to the fuselage are **9.22° / 9.14°** for
  the body and **52.03° / 52.00°** for the wings (left / right). The stops are intended to work by gravity.
  The struts do not extend. The braces, collars, doors, hubs and tyre shoulders are integral details.
- The wing seat prints at 21.00 mm. Its loaded limit is 20.68 mm against the 20.92533 mm socket,
  leaving 0.24533 mm of upward float. The nose and body support the aircraft. With ±0.05 mm
  seat variation the calculated maximum nose gap is 0.0238 mm, roll 1.1463° and tip drop 3.4887 mm.
- The [C33 balance estimate](data/cg.json) is historical, not a C35 mass measurement.
  The [C33 installed gear](data/c33-gates.json)
  clears the stand by 3.84167 mm in the display pose. The [stand check](data/stand.json) gives
  3.23140 mm swept clearance after play and a 1.11477 mm minimum extraction bound. These are
  different checks, not interchangeable clearances.

## Owner proof sheet

**After PW-R and PB-C35, print PJ-T32 (plate 9).** Use white PLA Basic in slot 1.
Clean all four units as above. Check each hand and
family separately, off the airframe. Stop on any failed check; a push that frees a truck does not prove
gravity release. No physical item is PASS. Record results and film the motion with an angle reference at
**120 fps or faster**. The proof contains four units only; use your own jig, weights and gauges.

| Test | Setup and action | Pass limit | Status |
| --- | --- | --- | --- |
| Release | Inspect the empty stock space. Hold the leg and gently rock the truck, then set it down. | Four tyre flats per truck; no strip, binding, whitening or crack. | NOT PASS |
| C03 T6 | Each unit: 4.4 N vertical, 1 N lateral and 1 N fore/aft, 10 s each. | No crack; set ≤ 0.10 mm, wobble ≤ 0.50 mm. | NOT PASS |
| C03 T7 | Apply a 3 N separating pull for 25 cycles to the captive joint. | No crack; migration ≤ 0.10 mm, ovality ≤ 0.05 mm; free motion afterwards. | NOT PASS |
| C04 T1/T2 | Hold the leg in a jig. Film five unassisted releases per unit at each end of the sideways play, level and at 15° nose-up. Continue to 25/25 per family for each test. | Reach body 10° ± 1.5° or wing 53° ± 2° relative to the fuselage. First rebound ≤ 4° body / 10° wing, second ≤ 1° / 2°; settle within ±1° in 1 s and hold 5 s. | NOT PASS |
| C05 T5 | With 145 ± 5 g at 0° and +5° in the jig, set down on the table and on a clean reference. | Body levels within 0.5°; wing rests on four tyres without backlit gaps or white contact. A 0.30 mm rear shim should fail at about 1.87°. | NOT PASS |
| PJ-S31 | After PJ-T32, print plate 10 and check the seam key as below. | Three seats ≤ 10 N, gap and step ≤ 0.15 mm at eight sites. Upside down must not enter. | NOT PASS |
| T6-N | P5 nose axle: 1.0 N lateral for 10 s. | No crack; returns within 0.20 mm. | NOT PASS |
| T-Q / R7-K | Repeat release and load checks on P5, then dry-fit all five units. Check each nose tyre and gently push a wingtip. | A 0.05 mm feeler cannot pass under either nose tyre. Tip dips ≤ 4.0 mm and returns level unaided. Trucks level within 0.5°. | NOT PASS |

- **PJ-S31.** Before the 3 dry seats, check the male bottom flat: a continuous strip 0.8–0.95 wide;
  no loop hangs > 0.3 below the flat; nothing outside ±0.55 of the key centreline. Trim any strand
  that breaks these with a blade. Stop if it catches at the mouth top; never force the key.
- **T-L/T-L2.** Check level return and body trucks at 25 ± 2° to the ground on the stand.
  Do not shim the nose or install a binding unit. Record any failure before adjusting a seat.
- **K-6 (PW-R and PW-L).** Photograph both pylon seats and the gear socket on each wing before
  gluing. Include a low front view. Stop if a strand crosses a slot, the pylon will not seat flat
  or a leg binds. The outer slot has a small bevel by design. Do not enlarge the slot.

## Known deviations and likeness residuals

| Residual | Measured condition | Limit or control |
| --- | --- | --- |
| R-C32-CAD | At exact CAD level the body pin is 0.34625 mm off-centre against 0.34 mm radial clearance: **0.001862 mm³ per body truck** (0.001861720 unrounded). | A further +0.05 mm gives 0.046029 mm³. Deposited-contact Table overlap 0, host insertion 0.000000 mm³, stance 0/32 failures. |
| R-C33-FILLET | A shallow 0.39–0.78 mm concavity remains at x 141.5–148, 21.2–23 mm off centre. | The p.28 lower profile differs by 0.336 mm RMS. The exposed strut is 13.384 mm and the wing/body ratio is 2.13. |
| P1 rear keel | At X239–263, a first-road axis contains a 24.34 mm interval with no eligible interface within 0.25 mm beneath it (bed Z1.94). | Outside the sample. Inspect P1 for ribs, sag and scars. |
| R-C34-KEYEND replay | Seam key: 10/10 support bins, maximum gap 1.0191 mm. | Limit 1.50 mm. All 816 clearances are 0.1041–0.1132 mm. Inspect the tip before inserting. |
| Outboard pylon slots | One weak layer on PW-R and two on PW-L. Longest weak span 8.055 mm. | The printed paths leave calculated clearance, not a guarantee against droop. Check K-6. |
| FG1, inherited 0.60 mm stock | Historical hinge probe 0.598 mm from 0.002 mm ray-origin bias; CAD floor 0.600 mm. | The outer wing retains the original panel surface. |
| N / P, nacelle ground clearance | Outboard 13.884 mm; inboard 8.806 mm. | ACAP p.30–31 ranges 11.38–13.31 / 7.13–8.56 mm; +0.57 / +0.24 mm over. |
| R-NAC, nacelle OD | 16.822 mm | JT9D 16.40 mm; +0.42 mm. |
| Front section H/W | 1.0638; constant-section ring 1.0546. | 1.055 ± 0.012, ACAP p.28; ring +0.37 mm. |
| R10-S, tailplane side | Lower edge median / p90 2.134 / 3.99 mm; upper 0.67 / 1.429 mm. | Target ≤ 0.5625 / 1.125 mm; guard recorded value + 0.05 on both hands. |
| R11-U / R11-L, fin | Row 175: 4.74 px; 200 / 225 / 250: 4.99 / 5.70 / 8.55 px. | Pinned reference at 0.309 mm/px; target 4 px; guards 4.99 / 5.24 / 5.95 / 8.80 px. |
| R10-X, tailplane tip | Trailing edge x 439.877 vs 436.56 mm. | ACAP plan 229'2", +3.32 mm; drawing linework extends beyond dimension. |

The supplied **Table** scene uses deposited first contact, not the interfering CAD pose. The body trucks
sit 0.02625 mm below the nominal contact plane in this display only. The 18 nominal tyre contacts
and tolerance sweep are separate measurements. At the **Stand** first-contact angles, continuous CAD
body overlaps are 0.000217855 / 0.000010412 mm³ left / right. Neither display establishes physical fit.

The 7° flight wing puts the tips 5.7–8.0 mm high against the parked drawing. The nose / hump side deviations
are 1.87 / 1.78 mm.
The open body fork, flat lug and D-section oleo are print compromises. The [Candidate 31](REVIEW.md)
R-F1 reference is a 1.6 × 1.2 mm front window, two 0.16 mm slits, at most 0.15 mm² of low-front light
and a rear opening up to 0.27 mm farther aft over 0.75 × 0.80 mm. The rear gap grew by up to
0.3 × 0.5 mm. These are historical comparison bounds, not a new visibility measurement of the captive joint.
The fixed nose keeps the Ø1.90 / 2.25 mm oleo in place of the measured 1.43 / 1.77 mm.

## Scale and sources

1:160 (6.25 mm per metre), from [Boeing's classic 747 airport-planning manual, D6-58326](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/747_123sp.pdf), §2.2.1.

| Dimension | Real | Model |
| --- | ---: | ---: |
| Length, nose to fin-tip trailing edge (231'10") | 70.66 m | 441.644 mm |
| Fuselage, nose to tail-cone end (225'2") | 68.63 m | 428.947 mm |
| Fin-tip trailing edge aft of the tail cone (6'8") | 2.03 m | 12.697 mm |
| Span | 59.64 m | 372.752 mm |
| Table to fin top on the tyres | 19.33 m | 120.835 mm |

Measure to the bearing face, not the tab tip. Socket heights above the tyre plane
are 21.71 mm at the nose, 14.12 mm under the body and 20.93 mm under the wings. The keys add 5.90, 5.90
and 3.21 mm. The nose shoulder starts at 18.43 mm inside a recess, with the profile skin at 17.70 mm.
Wheelbase is 160.02 mm; body / wing tracks are 24.00 / 68.75 mm. The tandem spacing is 9.21 mm,
paired tyre spacing 6.98 mm (D6-58326 §7.2.1). Nominal 7.31 × 2.54 mm tyres represent the 46 × 16 inch option.
The keel at 12.98 mm follows §2.3.1 (11.75–13.00 mm) rather than the 13.69 mm drawn on p.28.

The colour bands follow photographs of the real airframe and of the type; titles, registration and logo artwork are omitted.
The shades are approximate. Reference airframe N473EV:
[September 1989 photograph](https://www.jetphotos.com/photo/9703936) · [airframe and engine record](https://www.jetphotos.com/info/747-19657) · [period photograph](https://www.airliners.net/photo/Evergreen-International-Airlines/Boeing-747-121-A-SF/1582563).
Panel grooves are wider than scale; fans have 12 ribs. Hoses, louvres, beacons and aerials are omitted.

## Files and rebuild

`Boeing747.blend` opens in **Stand**. Select **Table** for the level pose. `stl/` contains
installed parts and modifiers, not the plate layouts. The [87 STL hashes](data/sha256.json)
include the four lamps now assigned to the wings. Preserve the ASCII meshes byte for byte.
Use `c35` for the root joint and `c32_gear` for installed poses in [geometry](data/geometry.json).

**Verify the installed kit:** from the repository root run `python3 Boeing747/scripts/c35docs.py`
with the Python dependencies below and `e6381b4` available in git. See the [print manifest](data/pack_manifest.json),
[C35 file hashes](data/c35-manifest.json), [plate ledger](data/c35-ledger.json),
[measurements and controls](data/c35-gates.json) and [review](REVIEW.md).

**Engineering replay, not printing instructions.** Use fresh output directories outside the
repository. Use a separate [C34 checkout](https://github.com/vasilyevstan/3d-design/tree/e6381b4/Boeing747)
with the current `Boeing747/scripts/` copied over it. The post-loft and comparison scripts read
the old STLs, layout, G-code and data relative to that directory. Keep `Margaret/scripts/` alongside.
The reference tools were Python 3.13, NumPy, SciPy, trimesh, manifold3d, Shapely, Pillow,
Blender 5.2.3 LTS and Bambu Studio 02.09.01.70 with P2S presets.

1. **Geometry only.** Use empty `run2` and `run3` directories in a separate scratch location,
   never the saved fixtures.
   From `Boeing747/scripts/`, run `python c35wing.py BUILD/run2 --l2`, then
   `python c35wing.py BUILD/run3 --l3` for the root and seat relief.
2. **Full certification needs external fixtures.** The Run 4 Blender command below refers to the
   final chamfer, run from `Boeing747/scripts/` with
   `-b --factory-startup --python-exit-code 1 -P build.py -- BUILD/run4 --c35`.

   Creating fresh Run 2 and Run 3 directories with `c35wing.py` regenerates geometry only;
   it does not recreate the historical passes and failures. To certify Run 4, keep the saved `BUILD/run1`,
   `BUILD/run2` and `BUILD/run3` as read-only siblings and start with a fresh `BUILD/run4`.
   Put the model-containing `Boeing747.gcode.3mf` from `af2a5e5` at `BUILD/c33-project.3mf`
   (SHA-256 `cfea2a735cc6c0ff878bcfe93e23f0f4c31b3f0697bde3de0ec18eb86f747af4`).
   Export `C35_PYTHON` to the geometry Python executable before running the Run 4 Blender command.
   From `Boeing747/scripts/`, with `BUILD` set to the absolute replay path, run
   `clang++ -std=c++17 -O3 -dynamiclib c33distance.cpp -o "$BUILD/run4/distance.dylib"`,
   then `python c35cad.py "$BUILD/run4"`.
3. Carry the run 3 P1, PB-C35 and PE primary input, recipe, sliced archive and cost records
   unchanged. For each of PW-R and PW-L, use `python c35pack.py prepare BUILD/run4 PLATE`
   then `python c35pack.py slice BUILD/run4 PLATE`. A new slice is not a verified stream.
   Run `python c35paths.py BUILD/run4 CHECK` for `fitR`, `fitL`, `skinR`, `skinL`, `belly`,
   `seam`, `bridgeR`, `bridgeL`, `paired` and `cost`, in that order. Stop on any failure.
4. Run `c32blend.py` in background Blender with `-- BUILD/run4`.
   Reopen `BUILD/run4/Boeing747.blend` in headless Blender before running `c32blend.py -- BUILD/run4 --verify`.
   Run `c35views.py` headless with `-- BUILD/run4`, then run `python c35views.py BUILD/run4` to assemble
   the four JPEG sheets. The published PNGs are lossless conversions of `01-PW-R.jpg`, `02-underside.jpg`,
   `03-root-joint.jpg`, and `04-PE.jpg` to `c35-pw-r.png`, `c35-underside.png`, `c35-root-joint.png`,
   and `c35-pe.png`, respectively.
   `python c35kit.py BUILD/run4` assembles the checked jobs and calls `gcode_only.py`.
   Verify all ten stream hashes and MD5s, not just the ZIP filename.

Coordinates are millimetres: x aft from the radome, +y starboard, +z up.
