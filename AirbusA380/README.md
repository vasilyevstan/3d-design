# MERIDIAN 380: Airbus A380-861 at 1:200 (363.7 mm)

![The A380 rotating off its white swan-neck stand, nose up 10 degrees, main bogies hanging front-low](views/stand-ams.png)

**N14 (27 Dec): the gear rebuilt in its real lift-off position, with all three legs extended. It is measured but not shipped,
because one hidden wall layer fails, so N12 stays the print kit.** About N12 the owner wrote: "the gear is still not in correct
position - check with references and real sources".
- **What the real aircraft shows.** The gear stations and bogie angles in N12 are already right; the leg length is what is wrong.
  - **Stations.** Airbus's Aircraft Characteristics put the gear where N12 has it. At 1:200 the nose axle is at X 24.85 mm, the wing
    gear at 167.90 and the body gear at 184.25; the tracks are 62.28 / 26.32.
  - **Bogie attitude.** Five sharp lift-off and approach photographs (A6-EOC at Los Angeles, D-AIMA at Stuttgart, A6-EDC at Zurich,
    A6-EDA at Rome, an Emirates A380 at San Francisco) agree with N12: wing bogies front-low, body bogies near level.
  - **Leg length.** In the air every oleo hangs fully extended, with polished slider showing for about 0.43–0.56 of a main-tyre
    diameter: **3.0–3.9 mm at 1:200**. The nose leg hangs straight down and extended. N12's legs are at their loaded length, showing
    0.20 mm of slider, and its nose leg is short and raked.
  - **Source of the band.** Airbus does not publish the strokes, so the band is measured on the photographs
    ([sources](data/n14/rulings/N14-gear-research.md)).
- **What N14 built.** Every leg is a free-sliding oleo: gravity extends it on the stand, and the weight of the aircraft closes it on
  the table.
  - **Main gear.** 3.00 mm (wing) and 3.12 mm (body) of travel, with **3.72 mm** of chrome showing, inside the photograph bands of
    3.45–3.85 and 3.55–3.90.
  - **New fork joint.** N13's tilting sideways socket is replaced by a two-land seat, a flared foot (the visible yoke) and a Ø0.54 pin.
    The wing-bogie attitude now stays inside +5…+12° (WR +5.16…+11.89°, WL +5.47…+11.52°).
  - **Nose gear.** A new vertical oleo at the Airbus station, with 3.34 mm of travel and 3.94 mm of chrome, in a new P1F receiver.
  - **Stand.** The column is 0.70 mm taller. On the N14 pose, the stand checks that have finished pass: height, tip-over, stress and
    the lift gate. The full G-LIFT v4d sweep is still running.
  - **Tail clearance at 10°.** +5.34 mm with the gear extended, +2.29 mm compressed.
  - **On the table.** All 22 tyres touch within 0.008 mm; pitch 0.038°, roll 0.004°.
  - **kit-n14.** 9 plates: 53.8 h, 671.93 g, 652 colour changes, 4 colours. The kit gates pass, except one source-match line on the
    stand. That line differs only in facet count; the published N12 stand reads the same way.
- **Why it does not ship.** One layer of the left body-gear oleo tube deposits a **0.342 mm** wall, against the 0.45 mm floor. The tube
  prints upright on G1W and is hidden inside P1F.
  - **Cause.** Bambu's Arachne wall generator splits the outer wall into open paths where the chamber's self-supporting roof chamfer
    pulls in.
  - **Fix attempts.**
    - A seam move and a fillet left the G-code unchanged.
    - A last slicer-only try with Classic walls and an Arachne retune closed the corner (0.508 mm), but opened voids between wall loops
      in the floor band, and the stroke check then failed.
  - **Verdicts.** The lead classes the notch as an edge: hidden, carrying no load, continuous. The challenger holds it as a real
    print-spec failure. Under the panel's stop rule both must agree, so this is a final no-go
    ([board](views/n14/owner-board-N14-final.png); details in [REVIEW.md](REVIEW.md)).

| The owner's camera, 2.5×: N12 as published (left) against N14 as built (right), main and nose gear | N14 on the stand |
| --- | --- |
| ![N12 against N14 at the owner's camera: N14's oleos hang extended with chrome showing, and its nose leg is straight](views/n14/owner-gear-crop-N12-N14.png) | ![N14 on its stand at the 10-degree take-off rotation, legs extended](views/n14/stand-ams-N14.png) |

**Owner choices.**
1. **Ship N14 as built**, with the 0.342 mm notch disclosed.
   - Ready and staged outside the repo: kit-n14 (`0f4f5405…`), the N14 blend (`547486b4…`) and the full folder layout (STLs, plate
     projects, assembly notes), produced by `scripts/n14/kit/stage_publish_n14.sh`.
   - Shipping it means copying that staged folder over this one and updating these docs.
   - Before shipping, the last stand-lift sweep (G-LIFT v4d on the N14 pose) must finish. The other stand checks pass.
2. **Fix the tube end in geometry:** reshape the left body-gear chamber end that triggers the split, then re-slice G1W once and repack.
3. **Keep N12**, the default now in force.

The conductor recommends option 1. The notch is one hidden layer that carries no load, and N14's gear is the gear the photographs
show.

**N13 (26 Dec): the extended take-off gear was built and measured, but it is not shipped; the viewport streaks are fixed.** The owner wrote "I do not see any changes in the new model" about N12, with a screenshot of the gear and tail.
- **Torn streaks on the livery: fixed in the blend.** Every 3D view and camera in the N12 blend was saved with clip start 0.01 mm. At that setting the coincident colour patches (fin, titles, windows, cowls) flicker against the white skin, and that is the tearing in the owner's screenshot. The blend now saves clip start **1 mm** / clip end 2000 mm. Measured at the owner's camera inside the colour masks, the flicker falls from **8,013 px to 30 px**. No mesh changed: all 120 objects in both scenes are identical, and only two ortho cameras moved along their own line of sight. The coincident display faces themselves remain (next cycle). **If you open the blend with Load UI off, or open a new 3D view, set View ▸ Clip Start to 1 mm.**
- **Extended gear: a measured no-go, so N12 stays the print kit.** N13 built sliding oleos that drop under gravity on the stand and compress on the table. The body-gear receivers were cut into P1F and the wing-gear tracks into P2; both slices and the 10-plate kit pass their gates. At the owner's camera the hubs drop **2.3–2.7 mm** and **2.6–2.9 mm** of piston shows, against 0.2 mm on N12. It fails one binding gate: the wing bogie's world attitude has to stay within +5…+12°. With the measured tilt of the sideways-printed fork socket (0.8–0.9°) it reads **4.585…12.029°** (WR) and **4.663…11.191°** (WL). A stop-pad re-angle cannot fit a 7.44° spread into a 7° window, so the panel's stop rule applies: [owner board](views/n13/owner-board-N13-g8b.png), details in [REVIEW.md](REVIEW.md).

![Owner board: N12 as published, N13 extended on the stand and N13 on the table, at the owner's camera, with the measured drops and the failing margins](views/n13/owner-board-N13-g8b.png)

| Viewport clip 0.01 mm (left) against 1 mm (right): fin | Titles and windows |
| --- | --- |
| ![Fin at clip 0.01 against 1 mm](views/n13/clip-side-red-fin.png) | ![Titles at clip 0.01 against 1 mm](views/n13/clip-side-charcoal-titles-windows.png) |

**N12 (kit-n12): a take-off pose that clears the runway, and main bogies that hang the way the real ones do.** The owner wrote: "at landing and takeoff the plane will hit the ground with the tail", and doubted the rear-gear configuration. Both were right.
- **No tail strike.** In N11's 14.88° pose the aft body lay **5.47 mm below** a horizontal runway plane tangent to the lowest main tyre: on a runway, the tail would have touched first. This is the model's wheel-contact rotation test, not a certified operating limit of the real aircraft. Published A380 figures (FCOM DSC-20-20-50, as quoted in training summaries) put the tail-strike attitude at 11.5° with the main gear compressed and 13.5° fully extended. N12 uses a nominal **10°** display attitude. The aft body clears the runway plane by **+3.00 mm** as displayed; over the stand's whole seat range (9.70–10.25°) with the bogies ±0.5° off their stops it clears by at least **+2.432 mm** on the final blend and **+2.377 mm** on the packed G-code (the gate of record).
- **Bogies front-low, like the photographs.** Camera-solved take-off photographs of real A380s (Lufthansa D-AIMA at Stuttgart, Emirates A6-EOC at Los Angeles) show the wing bogies tilted **front wheels down** (projected axle lines about +5° to +12°) and the body bogies much nearer level. N11 hung them rear-low at −11.2°, chosen in N10 on two reference photographs that do not hold up (one aircraft was still rolling, the other photograph is blurred), so that basis is withdrawn. N12 hangs the wing bogies at **+7.8°** and the body bogies at **+2.1°** (world frame on the stand). On the table they still swing flat.
- **Charcoal engine starters.** The small print-support stem at each spinner tip is now charcoal, so there is no white dot in the intakes (the small stem itself remains).
- **Proportions checked against Airbus data.** Length, span, fin height, tyres and axles are exact at 1:200, and on the table the heights match the Airbus Aircraft Characteristics within 0.25 mm (largest difference about 0.241 mm). What does not match is disclosed: the legs are at their loaded length (airborne oleos an estimated 2.3–2.9 mm longer), and the aft belly sits 0.43–0.93 mm low (next cycle).
- **Unchanged:** the fore body, aft body and flying surfaces (P1F, P1A, P2) are byte-identical to N11; the gear legs (G1W) too.

![Runway line, side view from port: N11 at 14.88° strikes the tail (−5.47 mm); N12 at 9.86° clears it (+3.00 mm)](views/n12/R2.6-2-runway-side.png)

![Bogie attitude at take-off: real photographs, N12 front-low, and the rejected rear-low alternative, at the same cameras](views/n12/R2.6-1-photo-pairs.png)

![The owner's own camera: N11 against N12](views/n12/R2.6-3-owner-camera.png)

**One model, two ways to display it. Nothing to swap (since N10).**
- **On the stand** it is in the take-off rotation: nose up **10°**, on a tall white swan-neck stand.
  - The four main bogies hang free on their pivots, front wheels low, as at lift-off.
  - The nose gear is extended.
- **Lift it off and set it on a table.** The bogies swing flat under the weight of the model. All **22 tyres** touch, and the aircraft sits level (pitch and roll within 0.05°).
  - Nothing is glued, swapped or adjusted between the two.
- **How the bogies move:**
  - Each main bogie (two 4-wheel wing gears, two 6-wheel body gears) is two printed halves, glued once around a closed eye in its leg.
  - The pivot pin sits 2.10 mm behind the middle of the bogie, so gravity tips the bogie's front end down onto its stop.
  - There are no springs and no loose pins.
- **Bigger, so the gear is bigger:**
  - The model is **1:200**: 363.65 mm long with a 398.75 mm span. N9 was 1:250.
  - The fuselage prints in **two parts**, joined by a one-way keyed joint at X 263.6, just ahead of the fin.

![Stand and table from the owner's side camera: rotation with the bogies front-low, and level on the table with all 22 tyres down](views/n12/stand-vs-table.png)

| On the stand, side view | On the table, side view |
| --- | --- |
| ![Side view on the stand](views/stand-side-ams.png) | ![Side view on the table](views/table-side-ams.png) |

![N11 and N12 from the same side camera](views/n12/N11-vs-N12-side.png)

![Stand height, N11 against N12](views/n12/stand-height-N11-vs-N12.png)

![Main-gear close-up on the stand: N11 rear-low against N12 front-low](views/n12/bogie-closeup-N11-rear-low-vs-N12-front-low.png)

![Proportions against the Airbus data](views/n12/R2.6-4-proportions.png)

Gland-to-tyre-top 0.67 / 0.93 / 0.07 mm is not the exposed chrome. The airborne exposed piston would be 3.47 / 3.76 / 4.25 mm against the model's 2.41 mm (nose).

**MERIDIAN 380** is an original livery:
- warm-white body and stand;
- charcoal windows, titles and tyres;
- alloy-grey wings, engine metal and gear;
- a red fin with a large white `380`.

The shape follows delivery-era A6-EDA (MSN 011, Engine Alliance GP7270).

**Digitally validated; not physically printed.** Print-path checks use the shipped G-code; fit and pose checks also use registered CAD and mesh geometry, and starter and likeness checks use matched renders. Centred swing is reader-checked, but loaded off-bearing clearance is not certified. The four-model panel review is in [REVIEW.md](REVIEW.md).

| | |
| --- | --- |
| ![Lift-off on the stand](views/liftoff-ams.png) | ![Low three-quarter on the table](views/table-q34-ams.png) |
| ![Side view](views/side-ams.png) | ![Plan view](views/plan-ams.png) |
| ![Nose gear](views/gear-nose-ams.png) | ![Body gear](views/gear-body-ams.png) |
| ![Wing gear](views/gear-wing-ams.png) | ![Flight deck and nose](views/cockpit-ams.png) |
| ![GP7270 engines](views/engine-ams.png) | ![Fin and tail cone](views/tail-ams.png) |

These are Blender renders of the printed geometry, not photographs of a print. Grey versions for judging the surface:
[side](views/side-grey.png) · [plan](views/plan-grey.png) · [front](views/front-grey.png) · [rear](views/rear-grey.png) ·
[cockpit](views/cockpit-grey.png) · [cockpit front](views/cockpit-front-grey.png) · [cockpit side](views/cockpit-side-grey.png) ·
[engine](views/engine-grey.png) · [wing root](views/wingroot-grey.png) · [wingtip](views/wingtip-grey.png) ·
[wing leading edge](views/wing-le-grey.png) · [wing trailing edge](views/wing-te-grey.png) · [tail](views/tail-grey.png) ·
[nose gear](views/gear-nose-grey.png) · [body gear](views/gear-body-grey.png) · [wing gear](views/gear-wing-grey.png) ·
[belly](views/belly-down-grey.png) · [stand](views/stand-grey.png) · [stand side](views/stand-side-grey.png) ·
[lift-off](views/liftoff-grey.png) · [low three-quarter](views/q34-low-grey.png) · [table side](views/table-side-grey.png) ·
[table three-quarter](views/table-q34-grey.png).

## Print it

**To print, open [AirbusA380.gcode.3mf](AirbusA380.gcode.3mf) in Bambu Studio.** It holds the checked G-code of all nine plates, byte for byte, and no model objects. Bambu shows each plate as sliced and does not re-slice it.

To change settings, open the per-plate projects in `editable-3mf/` instead. Bambu re-slices them on open. A re-slice is not byte-identical to the shipped G-code, so the gates hold only for the shipped file.

**Print plate P0 first** (0:54, 10.4 g). It holds a wing and a body bogie with their leg ends, built from the same N12 parts as G1A. Assemble them and check that each bogie swings freely and rests on its stop before you commit 21.7 h to the fore body. See [Assembly](#assembly).

| AMS slot | Colour | Used for |
| --- | --- | --- |
| 1 | Warm white `#F3F1E9` | body, nacelles, stand, nose doors, upper gear legs |
| 2 | Charcoal `#383C42` | windows, flight deck, titles, fan faces, tyres |
| 3 | Alloy grey `#A9ADB2` | wings, stabilizers, spars, engine metal, lower gear legs, bogie beams and hubs |
| 4 | Red `#CF263B` | fin (aft body only) |

Settings: Bambu PLA Basic, 0.4 mm nozzle, Textured PEI plate, 0.20 mm first layer, then 0.12 mm layers.

| # | Plate | Parts | Time | PLA incl. purge | Colour changes |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | P1F fore body | fuselage from the nose to X 263.6: every wing, spar, gear and stand socket, and the joint receiver (unchanged from N11) | 21.67 h | 240.66 g | 191 |
| 2 | P1A aft body | aft fuselage with the fin, its hinge and gap lines, tail cone, APU nozzle and intake, and the joint key (unchanged from N11) | 9.73 h | 150.68 g | 188 |
| 3 | P2 flying surfaces | wings, stabilizers with hinge and split lines, forward/aft/tail spars (unchanged from N11) | 8.81 h | 106.55 g | 0 |
| 4 | P3 engines | four GP7270 engines with pylons, nose doors; the spinner-tip starters now charcoal | 9.33 h | 127.13 g | 233 |
| 5 | G1W gear legs | five upper legs (nose leg complete; unchanged from N11) | 1.36 h | 15.80 g | 38 |
| 6 | G1A bogies | bogie halves A and B with dished wheels and brake discs, lower legs, nose wheels; front-low stop pads | 1.14 h | 12.11 g | 18 |
| 7 | STAND | the 10° swan-neck stand | 1.49 h | 21.35 g | 0 |
| 8 | C1 coupons (optional) | nine fit and pivot test coupons, with the N12 stop pads | 0.37 h | 1.78 g | 0 |
| 9 | P0 proof plate | WR and BR bogie halves with their lower legs (N12 pads) | 0.90 h | 10.36 g | 18 |
| | **Total** | 9 plates | **54.79 h** | **686.42 g** | **686** |

Without the optional C1 coupons the kit is 54.42 h and 684.64 g (plate accounting; the packed per-slot sums read 684.65 g and 686.43 g, a 0.01 g rounding difference). Both are within the ruled caps: 68 h, 920 g, 800 colour changes and 4 colours. P3's own cap was raised from 9:00 / 120 g / 220 to 9:25 / 128 g / 235 for the charcoal starters, which add 21 two-colour layers (+31:50, +8.94 g, +19 changes). The times are Bambu's estimates and include preparation.

SHA-256:
- `AirbusA380.gcode.3mf` `e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0` (kit-n12)
- Plate G-code: P1F `669ed9a8…`, P1A `39acff1c…`, P2 `bf56fa76…`, P3 `6f5341ca…`, G1W `a6b8766a…`, G1A `a422e370…`, STAND `c9802683…`, C1 `34a4aae2…`, P0 `bdb49cff…`. P1F, P1A, P2 and G1W are byte-identical to N11 (kit-b18).
- `AirbusA380.blend` `b2879afda9818076dbf1d2269982e96e1c75975971614e3746a96cdd9d62f4ba` (inspection file only; N13 re-save of N12's `cee0dadf…` with viewport and camera clip settings only, see [data/n13/publish-manifest.sha256](data/n13/publish-manifest.sha256)).

Per-file hashes for everything published in N12 are in [data/n12/publish-manifest.sha256](data/n12/publish-manifest.sha256) (run `shasum -a 256 -c data/n12/publish-manifest.sha256` from `AirbusA380/`). The slot and plate map is [data/n12/SLOT-PLATE-MAP.md](data/n12/SLOT-PLATE-MAP.md).

**Supports.**

| Plate | Support | What to do |
| --- | --- | --- |
| P1F fore | Tree supports under the belly. Blockers keep support out of the three gear sockets, the nose bay and the joint receiver. | Pull the belly and bay trees **straight down**. Pull the stand-socket tree out **along the socket's 10° axis**: a vertical pull jams after 1.7 mm. The nose bay and the receiver have **no support**; clear strings only. |
| P1A aft | Tree supports under the joint key and the belly. Blockers keep support off the APU nozzle and, new in N11, off the visible tail skin, the hinge grooves and the starboard APU intake. | Snip the trees flush from the key's lower glue face. Keep its grooves and chamfer intact. Do not scrape the tail: the hinge and gap lines and the intake are printed detail. The nozzle's lower lip may droop slightly. |
| P2 flying surfaces | Trees under the wings and stabilizers, none on the spars. | Wing-gear sockets: snap off the outer tree at the bed, then grip the inner tree at the mouth and slide it **straight out along the socket axis (5.2 mm), without twisting**. Clear strings with a 1.5 mm drill turned by hand. |
| P3 engines | Small trees under each nacelle and under the nose doors. | Snip them flush. Do not twist the pylon tips. |
| STAND | None. | Take it off the plate. |

## Assembly

### Airframe

1. **Join the body (fore P1F + aft P1A).**
   1. **The key goes one way only.** The aft part carries the gable-shaped key (18.0 wide, 12.0 long) and the fore part the receiver. The key has a **3 × 45° chamfer on its lower right-wing edge only**. Hold both parts crown up, so the chamfered corners meet. Turned 180°, the key collides by at least 1 mm and will not enter: never force it.
   2. **Clean first.** Snip the support under the key flush, and clear the two 0.6 × 0.6 glue grooves along its sides with a blade. The receiver prints with no support inside.
   3. **Dry-fit.** Slide the key straight in until the two cut faces meet; they are the datum. If it binds, check the hand and look for strings. Do not sand the cut faces.
   4. **Glue only in the two side grooves** (thin lines of medium CA or 2-part epoxy). Keep glue off the outer edge of the cut faces, where squeeze-out would show on the seam, off the key's roof and floor, and off its tip. Push home so the faces touch all round, and hold for 30 s.
   5. **Check the seam with a fingernail.** As printed it measures 0.060 mm gap, 0.069 mm step and 0.004° axis. A step you can feel (more than one 0.12 mm layer) means the faces are not seated: pull them apart before the glue cures and reseat.
2. **Wings.** Slide the forward and aft spars through the wing-root sockets in the fore body, push both wings on until the roots meet the fuselage, dry-fit, then glue with a drop of CA at each spar exit.
3. **Tail.** Pass the tail spar through the aft body, push both stabilizers on and glue at the roots.
4. **Engines.** Glue each nacelle-and-pylon part (InL, OutL, InR, OutR; "In" is inboard) to its position under the wing, with the pylon top flush to the wing skin.

### Gear

The full step-by-step guide, with every fit number, is [data/n12/ASSEMBLY-gear.md](data/n12/ASSEMBLY-gear.md).

The rulings say "glue once" but name no glue. This guide's advice:
- **gel CA** on the bogies, because it does not wick;
- **medium CA** for the leg joints, the nose wheels and the sockets.

**Never oil, grease or glue a pivot, and never force a part.**

1. **Prove the pivot on P0 first.** Assemble the WR and BR bogies from P0 dry, with no glue:
   1. **Check the prints.** Each leg-lower eye is closed and round, with no string across it.
   2. **Assemble.** Lay bogie-A mating face up. Drop the leg-lower's eye over its axle peg, with the stop tail towards the bogie's rear. Close bogie-B on top, and pinch the halves together.
   3. **Check fit.** The eye slides onto the peg by hand, and the halves close flat.
   4. **Check the swing.** Hold the leg upright, lift either end of the bogie and let go. It must swing back **by itself** onto its stop, with the front wheels slightly low.
   5. **Check the stand pose.** Tilt the leg top back about 10°: the front wheels hang low (about 8° on a wing bogie, about 2° on a body bogie).
   6. **Check the table pose.** Stand it on a table: the bogie sits level, with every tyre touching.
   7. **Repeat 10 times.**

   **If a pivot is stiff:**
   - Work it through 20 slow swings.
   - Shave any flash or string at the eye's bed-side edge with a knife tip.
   - **Do not drill the eye**; its wall is only 0.76 mm.
   - If it is still stiff, stop and report it before printing G1A. The fallback is a larger eye, which needs a rebuild.

   A P0 bogie that passes is identical to the G1A part and can be used.
2. **Each main gear (WR, WL, BR, BL).** Left and right are mirror images, and every part carries its gear's name.
   1. **Leg joint.**
      - Push the leg-lower's D-spigot into the bottom of the leg-upper, flat to flat. It fits one way only.
      - The paddle with the eye and its stop tail point **aft**.
      - Put one 1 mm drop of medium CA on the round side of the spigot, push home and hold for 20 s. Wipe the joint ring at once.
   2. **Bogie.**
      - Lay **bogie-A** (the outboard half, with the axle peg and the D-pin) mating face up, and drop the leg's eye over the peg with the stop tail to the rear.
      - Close **bogie-B** (the inboard half) dry and check the swing.
      - Lift bogie-B off. Put 2–3 pin-head dots of gel CA on its beam faces, **only outside the recessed Ø 5.40 ring around the eye**. Keep glue off the ring, the peg, the paddle and the D-pin.
      - Close and press for 10 s with the paddle centred.
      - Check the swing again **within 20 s**. If it binds, pull the halves apart at once, wipe them and start again.
      - Cure for 10 min with the leg upright and the bogie hanging free.
3. **Nose wheels.**
   - `N-wheel-R` goes on the right and `N-wheel-L` on the left, each with the **alloy hub outboard** and the bore's flat to the axle's flat, facing down.
   - Put a pin-head drop of medium CA on the axle flat and hold for 10 s. The nose wheels do not turn.
4. **Legs into the sockets.** Do this last.
   1. **Prepare.**
      - Lay the aircraft **on its back** on a soft cloth and work on one leg at a time.
      - Clear any strings from the sockets.
   2. **Dry-fit the main legs.**
      - Push each one straight in along its own axis until its shoulder lands.
      - A key chamfer stops a wrong-hand leg (it collides by 0.43 mm) or a leg turned 180° (0.31 mm). **If a leg does not drop in by hand, it is the wrong leg or it is turned.**
      - Check that bogie-A is outboard, the stop tail aft and the bogie still swings.
   3. **Dry-fit the nose leg along its 8.5° rake.**
      - Tilt it as it will stand: wheels forward, top aft.
      - Put the tip into the socket mouth and slide it in along the leg's own axis, about 4.4 mm, until the shoulder seats.
      - **A straight push does not seat.**
      - The key also catches a turned nose leg, but only just. Check the rake direction by eye before pushing.
   4. **Glue each leg.**
      - Put one small drop of medium CA on each of two opposite flat sides of the tenon.
      - Re-insert it on the same path, press the shoulder home and hold for 20 s, square by eye from the side and the front.
      - **Keep glue off** the shoulder's seat face (it sets the leg height), the key chamfer, the tenon tip, everything below the leg joint, and the skin around the socket.
   5. **Cure.** Leave the aircraft on its back for 10 min with the bogies free. Turn it over only when all five legs have cured.

### Stand and table

1. **On the stand.** The peg goes into a small hidden socket in the belly between the wing and body gear bays. Hold the aircraft level in roll and tilted **10° nose-up**, with the peg's long side along the fuselage. Lower it straight down the peg and let it settle under its own weight: the seat sets the pitch. Do not press or twist it.
2. **Off the stand.** Lift it straight up the peg at the same 10° tilt. Never rock it sideways or lever the neck.
3. **On the table.** Set it down on its wheels. The bogies swing flat by themselves.

On the stand the model sits at 9.86–9.97° pitch (the stand flexes 0.14°). Tipping it over needs at least 22.5° of tilt. In the deposited stand gates the belly is 55.27 mm above the base and the lowest tyre, over its whole swing, 42.97 mm (the displayed blend reads 55.08 mm and 44.17 mm with the bogies on their stops). The nearest stand-to-gear gap is 4.41 mm.

## How it was checked

The checks below use the shipped G-code, registered geometry or matched renders as stated. Each recorded negative control fails its own predicate:
- **Bogie pivots:** free radial and axial play in the captive eye without fusing; no escape path at any angle; the stop angle; the gravity bias (hanging torque at least 3× the pivot friction); the swing to flat on first wheel contact.
- **Stand:** pitch 9.86–9.97° on the four loaded seats; each bogie hangs front-low on its stop at **+7.84 / +7.85 / +2.11 / +2.14°** (WR / WL / BR / BL, world frame; +7…+10 and +0.5…+3.0 required); no bogie touches the stand or the base over its swing (nearest 4.41 mm, with the deposited hangs); the aircraft lifts straight off the peg (peg play at least 0.18 mm, every other part 0.535 mm clear exactly and at least 0.430 mm conservatively, over the full bogie swing; a 5° off-axis lift, a 0.23 mm stand shift, a belly bump and a 0.6 mm neck bump each fail); tip-over at 22.5°; peg play 0.19–0.20 mm per side; the stand prints without support, with no overhang steeper than 45° over three layers (worst 44.52°).
- **Tail strike (G-TAILSTRIKE):** a runway plane tangent to the lowest main tyre, at every seat pitch (9.70–10.25°) and with the bogies ±0.5° off their stops, stays at least **+2.00 mm** below the aft airframe. Measured: +2.377 mm on the packed G-code (fore and aft body beads, loaded bogie offsets) and +3.00 mm on the displayed blend. N11's pose (−5.47 mm) and N12 reposed at 11.25° (+0.73 to +0.92 mm) both fail.
- **Bogie direction:** the hung angles above, read on the deposited parts and in the blend; N11's rear-low pads and a level hang both fail.
- **Table:** with the bogies free, at both centre-of-gravity estimates:
  - all 22 tyres lie within 0.02 mm of the table plane (limit 0.05);
  - pitch and roll are within 0.04°;
  - every bogie lies level, clear of its front-down stop by its full stop angle (11.97–17.71°);
  - the nose wheels carry 15.2 % of the weight, or 12.1 % at the worst-case aft centre of gravity.
- **Nose-leg fitting:** the complete printed nose leg passes along its 8.5° fitting path from clear to seated with no contact and at least 0.028 mm of gap. The key stops a nose leg turned 180° by 0.339 mm on that path, measured on the printed leg against the socket's CAD geometry.
- **Main-leg sockets:** re-read on the shipped fore-body G-code. Side play is 0.103–0.104 mm per side (band 0.07–0.13). A wrong-hand leg collides by 0.434 mm and a 180° turn by 0.312 mm. The shoulder seats before the tip reaches the socket roof.
- **Body joint:** one way only; seam gap, step and axis as above; at least 3 mm of stock around the key and receiver.
- **Kit:** every plate record in the packed file is checked against its source; mutating any packed record fails.
- **N11 tail (P1A, P2), against N10 on the same layers:**
  - every new line is visible at an owner camera (at least 2.0 mm² of changed area: T1 10.98, T3 5.06, T5/T6 27.36 at the tail camera and 44.22 from above);
  - the outer wall stays continuous next to every groove (G-WALL; planted wall gaps of 0.35–0.50 mm and a 0.15 mm cut through both faces fail);
  - beside each groove, the skin prints no further out than N10's own local maximum + 0.02 mm, and both skin and groove faces stay within 0.08 mm of their CAD (INSIDE-P v3);
  - beads away from the grooves stay on N10's path: no bump, dent, shift or missing run beyond N10's own noise (G-REROUTE; planted bumps, dents, shifts and 0.80 mm holes fail);
  - the 28 pieces meant to stay unchanged match N10's geometry (G-BYTE: at most 1.6 × 10⁻⁶ mm³ per piece and 1.5 × 10⁻⁴ mm³ in total, limit 1.19 × 10⁻³; a rotated wing fails);
  - no new support reaches the tail detail.
- **N11 gear (G1W, G1A, P0):** all 22 dished wheels keep a first-layer lip and flanks of at most 42°; 16 brake discs print at least 5 layers deep; the wing-gear door prints 0.63 mm thick (limit 0.55). P0 is rebuilt from the same parts and passes the same pivot gates.

## Gear sizes against the Airbus data (1:200)

From the Airbus A380 Aircraft Characteristics, full scale ÷ 200, against the shipped gear (mm).

| Item | Airbus ÷ 200 | Model | Δ | Note |
| --- | ---: | ---: | ---: | --- |
| Nose axle X from the nose | 24.850 | 24.700 | −0.150 | as ruled |
| Nose tyre Ø / width | 6.350 / 2.275 | 6.350 / 2.275 | 0.000 | |
| Nose wheel spacing / inner gap | 5.250 / 2.975 | 5.250 / 2.975 | 0.000 | |
| Main tyre Ø / width (1400 × 530 R23) | 7.000 / 2.650 | 7.000 / 2.650 | 0.000 | |
| Main axle height on the table | 3.500 | 3.500 | 0.000 | pivot on the axle line |
| Wing-gear wheel spacing | 6.750 | 6.750 | 0.000 | |
| Body-gear wheel spacing | 7.750 | 7.650 | −0.100 | as in N9 |
| Wing-gear bogie wheelbase | 8.500 | 8.500 | 0.000 | |
| Body-gear bogie wheelbase, front to rear axle | 17.000 | 17.000 | 0.000 | |
| Strut X, wing / body gear | 167.875 / 184.875 | 167.875 / 184.875 | 0.000 | |
| Bogie centre X, wing / body gear | 167.875 / 184.255 | 167.875 / 184.255 | 0.000 | |
| Track at the struts, wing / body gear | 62.280 / 26.320 | 62.280 / 26.320 | 0.000 | |
| Track at the bogie centres, wing / body gear | 62.280 / 26.320 | 63.280 / 27.520 | +1.000 / +1.200 | wider for swing clearance (disclosed) |

The pivot pin sits 2.10 mm aft of each bogie's mid-wheelbase, inside the bogie (wing gear X 169.975, body gear X 186.355). The visible strut stays at the Airbus station.

## Disclosures

The lead's final rulings list these as shipped exceptions (N12 on kit-n12; N11 ACCEPTED on kit-b18; N10 on kit-b15G).

### New in N14 (not shipped)

1. **Extended gear still not shipped.** The static legs of N12 disclosure 3 remain in the print kit. N14 extended all three legs to the
   photographed lift-off length (3.72 mm of main chrome, 3.94 mm nose). It is not shipped because of one 0.342 mm wall layer in the left
   body-gear tube. See the N14 section above, [REVIEW.md](REVIEW.md) and `data/n14/`.

### New in N13 (blend only)

1. **Viewport clip.** The blend saves every 3D view and camera at clip start 1 mm / clip end 2000 mm (it was 0.01 / 1000). Flicker inside the owner-camera colour masks falls from 8,013 px to 30 px (gate ≤ 40). The coincident white faces under the colour patches remain; that geometry fix is for a later cycle. With Load UI off, or in a new 3D view, set View ▸ Clip Start to 1 mm.
2. **Extended gear not shipped.** The static legs of N12 disclosure 3 remain. N13's sliding oleos are documented in [REVIEW.md](REVIEW.md) and `data/n13/`.

### New in N12

1. **Bogie direction.** On the stand the wing bogies hang front-low at +7.8° and the body bogies at +2.1° (world frame). The reported axle-line angles in the photographs are projected image-plane angles: D-AIMA wing +11.8 / +10.8°, body +0.6 / −2.4°; A6-EOC wing +6.2 / +4.7°, body −1.3 / −2.4°. They are not the model's world-frame hang angles. The photographs support front-low wing bogies and body bogies much nearer level; they do not establish one universal attitude for every flight phase, so the body bogies are kept nearly level on purpose. N10 and N11 hung all four rear-low at −11.2° (the owner's N10 choice, made on photographs that turned out to be a rolling aircraft and a blurred frame). The rear-low alternative (**N12-RL**: N11's gear plates on the N12 stand, −6.4° world, also clear of the tail, no new slicing) is packed and available on request; it reads −9° to −9.6° against the same photographs.
2. **Stand at 10°, not 15°.** On the model's own wheel-contact rotation test the aft body touches the tyre-tangent runway plane at 11.7°, so N11's 14.88° pose was past it. This is not a certified operating limit of the real aircraft; published A380 figures (FCOM DSC-20-20-50, as quoted in training summaries) put the tail-strike attitude at 11.5° with the main gear compressed and 13.5° fully extended. The gate of record is the lower of two independent readers: +2.377 mm on the packed G-code (challenger replay) and +2.432 mm on the final blend, over seat pitch 9.70–10.25° and hang ±0.5°.
3. **Static legs.** Legs at loaded static length for the 22-tyre table stance; airborne oleos are about 2.3–2.9 mm longer at 1:200 (Airbus AC landing-gear pit data, photographs). The approximately 2.3–2.9 mm model-scale shortfall is an estimate from photographs and AC pit allowances, not an Airbus-specified oleo stroke. On the stand the gland sits 0.67 mm (wing gear), 0.93 mm (body gear) and 0.07 mm (nose) above the tyre tops; that is not the exposed chrome. The airborne exposed piston would be 3.47 / 3.76 / 4.25 mm against the model's 2.41 mm (nose). Static-height legs are retained to preserve the level, 22-tyre table stance. The airborne display does not reproduce unloaded oleo extension; bogie tilt is the moving effect. The proposed telescope within the present cylinder envelopes would have approximately 0.25–0.33 mm walls, below the 0.45 mm floor, and was not adopted.
4. **Swing check scope.** Centred swing is reader-checked. Off-bearing clearance under loaded play of up to about 0.11 mm is not certified. Solved-seat v2 is an unverified diagnostic; no physical kit print has been performed. Print P0 first.
5. **Engine starters.** The spinner-tip starter is a Ø1.455 × 2.600 mm print-support stem, its tip 0.109 mm ahead of the intake lip, now printed charcoal (N11 shipped it white, and N11's README wrongly gave it as Ø1.71, 6.5–7.3 mm proud). N12 corrects its white colour; the cylindrical stem remains and is not an accurate conical spinner. From display distance it blends into the dark spinner; in close-up it still reads as a small dark dowel. A flush snip is optional, not needed for the digital checks, and its physical access and result have not been tested. The charcoal adds 21 two-colour layers, so P3's own cap was raised from 9:00 / 120 g / 220 changes to 9:25 / 128 g / 235 (P3 ships at 9:19:33 / 127.13 g / 233).
6. **C1 coupons** carry the N12 stop pads (`34a4aae2…`) and were checked against the production parts plus each coupon's declared modifier (C1-MATCH v2: nine coupons within 8.4 × 10⁻⁶ mm; the N11 coupons, a 0.05 mm shift and the withdrawn B14 pads fail). C1 contains deliberately modified controls as well as fit specimens: CTL-stop-W/B carry 0.30 mm of extra pad and CTL-free-W/B are closed variants. They are expected to differ from the production parts; do not use a coupon as replacement gear or expect every coupon to swing freely. C1 stays optional and is not in the caps.
7. **Packing.** The kit was packed by the conductor from the builders' checked plates, after the first pack carried N11's white P3 and N11's coupons. The re-pack is checked plate by plate against its sources (kit chain 6/6; P1F, P1A and P2 byte-identical to kit-b18), and a stale-stand control fails.
8. **Stand neck control (K-NECK).** G-LIFT must catch a fault in the stand neck, not only on the belly. A 0.6 mm-radius column planted on the deposited neck, 4.360 mm toward the body gear (layers Z 54.68–55.88, at [2.695, 4.2, 55.28], heavy-CG pose 166.775), reads **−0.266 mm** (an overlap) with BR-bogie-B swung 9.00° from its stop at 6.05 mm of lift, below the 0.30 mm limit: the control **fails as required**, on the deposited and on the predicted gear alike. The full-angle reader catches this plant. The endpoints-only reader also reports −0.266 mm and fails for this plant; its result is informational and does not certify the complete swing.
9. **Aft belly.** The aft belly sits 0.43–0.93 mm low at X 200–290 against the Airbus side view (kink near X 240). Fixing it would re-slice both body plates; it is next cycle's first item, after a matched-camera proof.
10. **Not verified:** a physical print of the N12 kit. Fit and swing numbers are digital estimates from G-code and CAD/mesh readers; physical behaviour has not been tested.

### Fixed in N12 (from N11)

- N11's "New in N11" item 1: the white colour of the engine starter stem is corrected (charcoal); the cylindrical stem itself remains (New in N12, item 5).
- N11's "Carried from N10" item 1, the rear-low bogies (the owner's choice), is replaced by front-low (New in N12, item 1).

### New in N11

1. **Engine intake plug.** Its white colour is corrected in N12; the stem remains (see above). N11's renders were the first built from the printed nacelles, so they showed the stem; the same change shows the outer pylon tops 3.44 mm taller, as printed.
2. **Tail items withdrawn** because they failed a print or visibility gate (changed area in mm² at the cameras tail / tail-stbd / rear / plan / stand-side / side; an item needs at least 2.0 at its best camera):

   | Item | Variant | tail | stbd | rear | plan | stand-side | side | Reason |
   | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
   | T2 rudder split at Z 87 | with trailing-edge notch | 3.024 | 2.995 | 1.390 | 0.000 | 0.645 | 0.776 | the notch printed too shallow or broke the trailing-edge wall in every variant |
   | T2 | groove only | 1.788 | 1.743 | 0.834 | 0.000 | 0.161 | 0.537 | under 2.0, and it read as a scratch, not a split |
   | T4 fin-tip cap seam | | 0.012 | 0.024 | 0.834 | 1.783 | 0.000 | 1.492 | under 2.0 |
   | M5 port APU intake | 3.0 × 1.6 | 2.409 | 2.472 | 3.267 | 4.636 | 0.000 | 0.000 | the real A380 has one, starboard, intake; twin openings read as a toy cue |

   Also withdrawn: the trailing-edge notch on the elevator split at |Y| 43.5 (the engraved split line ships) and, separately, the elevator split line at |Y| 71.5.
3. **The upper rudder hinge line (T1)** starts at Z 92.09, so a 2.1 mm stretch at Z 90.0–92.1 stays solid. Its last measured sample is at Z 116.533; the nominal end is Z 117.491.
4. **Gear detail not added**, each for a measured reason:
   - nose-gear lamp bar (G3): 1.70 mm² at its best camera (needs 2.0), and its bevel printed 0.097 mm² unsupported;
   - nose steering barrels (G4): 1.10 mm² unsupported per barrel;
   - nose torque link (G5): 0.06 mm² visible;
   - stepped bogie trim actuator (G6): predicted 0.35–0.45 mm² visible;
   - main-gear torque links (M1): at most 1.19 mm² visible per gear;
   - wing-gear brace knee knuckles (M3): 74.9–76.2° overhang (limit 45°).

   The struts and braces are as in N10. The wing-gear door taper is symmetric, not aft-only. The four aft (steered) body-gear wheels have no brake discs, as on the real aircraft.
5. **Proof plate P0** was rebuilt from the N11 gear parts (G-P0-ID): plate G-code `d3ce202f…`, 0.90 h, 10.37 g, 18 colour changes. Its pivot gates pass with every control failing.
6. **Gate changes during N11.** The tail gates were corrected in ten rulings (C05-WSKIN-3 to 11a, in [data/n11/air/rulings](data/n11/air/rulings)), each with a reason and a planted control that fails:
   - beside the grooves, skin is read against N10's skin (local maximum + 0.02), not its own moved CAD, and still within 0.08 of its own CAD;
   - the summed visible-change area (evvis) is information only, because it counted slicer re-routing below one bead;
   - G-REROUTE added for beads away from the grooves; missing wall is detected by G-WALL;
   - the merged-trailing-edge clause (2c) is not applicable on P2, which has no N10 merged stock in the shipped groove scope (0 of 689 intervals); on P1A, 6 of 247 intervals have stock, and a planted deletion there fails (1.022 > 0.943). The earlier "2c 50/1065" result was read on the wrong scope and is superseded.
7. **Control and evidence limits:** one byte-spread control planted 168 of its 200 tiles (it still fails); the rim-hole control fired at event e2, not e0; the body-joint splice sub-clauses were not re-certified independently on the changed plates; the groove exclusion is anchored to clusters of changed faces, not to named cutter volumes.

### Carried from N10

1. **Bogie angle on the stand.** Replaced in N12 by front-low (New in N12, item 1). N10 and N11 hung the bogies rear-low at −11.2° on the 15° stand.
2. **Nose-gear forward doors** are a closed slab, 9.00 × 4.00 × 3.90 mm, thicker than the scale doors so that they print. The aft leg doors hang open.
3. **Body-gear pivot:** the captive-eye drum is Ø 5.50 mm and sits 0.90 mm below the bogie beam. It is visible from low angles.
4. **Bogie track:** the outboard bogies sit 0.50 / 0.60 mm per side wider than scale, for swing clearance.
5. **Wing-gear stop tail:** the end of the stop shows as up to 0.73 mm² in the owner's table view (limit 0.75).
6. **Nose leg fitting:** insert it along its raked 8.5° axis, tip first, upward and aft. A straight-up push does not seat. Read layer by layer on the shipped G-code (INFO):
   - side play of the seated nose tenon is 0.077–0.081 mm at the front (X+), and 0.041 mm on the layer where it seats;
   - 0.094–0.104 mm at the sides;
   - 0.162–0.167 mm at the back (X−), against a 0.16 CAD allowance.
7. **Stand:** lift the model straight off along the peg axis. The neck's smallest printed section is 8.92 × 7.00 mm (7.6 mm wide on the first version), for stiffness and support-free printing.
8. **Supports:** clean the wing-gear socket supports as described in [Print it](#print-it). The nose bay prints without support.
9. **Two-part fuselage:** the joint at X 263.584 is a visible seam (0.060 mm gap, 0.069 mm step, measured on N10), not a panel line.
10. **Print details measured on the G-code:**
    - One single-layer re-trace, 0.10 × 0.97 mm, at the left upper-deck window recess near X 109, under 1 pixel at the owner camera.
    - The nose-socket mouth ring: its middle loop is anchored through the outer loop (spacing 0.442 mm, reach 0.840 mm).
    - The stand neck's steepest outline step is 44.45° over three layers (limit 45°) and it leans at most 37.2°, printed without support.
11. **Inherited shape differences, not fixed in N10 or N11:**
    - nacelles 2.70 mm over scale (42.60 against 39.90 mm);
    - the tail cone 1.06 mm over scale;
    - the forward body 0.73 mm tall;
    - the wingtip fences 0.55 mm short;
    - the radome tip 0.32 mm low.
12. **Not verified:**
    - a physical print;
    - the bogie pivots swinging freely and resting on their stops;
    - the fit of the body joint, legs, nose leg and stand peg;
    - the gluing;
    - the stand's stiffness and balance;
    - the table stance;
    - how the N11 tail lines, dished wheels and brake discs look in plastic.

    "All 22 tyres down" is a contact result, not equal loading. In the rigid stance solve the body gears and the nose wheels carry the weight, and the wing-gear tyres touch but carry almost none. Fit numbers are digital estimates from G-code and CAD/mesh readers. Print plate P0 first to prove the pivot.
13. **Shipped differently from the first ruling:**
    - The body-gear drag brace ends at X 188.60 at 53.76°, against the ruled X 189.00. The ruled version failed its print gate.
    - The N12 stops hang the bogies at W 17.70 / 17.71° and B 11.97 / 12.00° in the body frame on the sliced parts (bands 17.5–19.5 and 11.0–13.0; CAD 16.88 / 11.90).
    - The glue choice and the stiff-pivot advice are this guide's, not a ruling.

The three largest remaining differences from the real aircraft (lead, N12):
1. **Static legs:** the main and nose legs are at their loaded static length. On the stand the airborne oleos read an estimated 2.3–2.9 mm short (New in N12, item 3).
2. **Aft belly:** 0.43–0.93 mm low at X 200–290, with a kink at X 240. This is next cycle's first item (New in N12, item 9).
3. **Engine spinner tips:** each GP7270 spinner ends in a Ø1.455 × 2.600 mm charcoal print-support stem, 0.109 mm ahead of the intake lip. The real tip is a cone, and in close-up the stem reads as a small dark dowel. A flush snip is optional (New in N12, item 5).

Also still left out (disclosed): the rudder split at Z 87, the fin-tip seam, the outer elevator split, the stabilizer pivot collar, the gear torque links, steering cylinders and brace knees (New in N11, items 2 and 4). The main-gear track is +1.00 / +1.20 mm wider than AC p. 287 for print clearance.

## References

| Reference | Use |
| --- | --- |
| [Airbus A380 Aircraft Characteristics](https://mediaassets.airbus.com/pm_38_947_947448-2ahmdopq8d.pdf?fileName=airbus-commercial-aircraft-ac-a380-dec-2026.pdf) | General arrangement, stations, gear and ground configuration |
| [Airframe record](https://www.jetphotos.com/info/A380-011) and [delivery photograph](https://www.jetphotos.com/photo/6311767) | Airframe identity, engine variant, delivery-era appearance and gear-down nose doors (not the livery) |
| [Approach photograph](https://commons.wikimedia.org/wiki/File:Airbus_A380-861,_Emirates_JP7279278.jpg) | Unloaded gear and leg profile (not redistributed) |

Scale: the 72.73 m overall length gives 1:200 at 363.65 mm, a 398.75 mm span. N10 is the N9 geometry (commit `8599c18`) ×1.25, then split, with new gear and stand. The [source dimensions](data/reference.json) and the [gear reference](data/gear_reference.json) index the drawing pages; their stored numbers are at the earlier 1:363.65 scale.

## Files and rebuild

- `AirbusA380.gcode.3mf`: the sliced print file. Nine checked plates, no model objects.
- `editable-3mf/`: the seven per-plate Bambu Studio projects the kit was packed from (fore, aft with tail, wings, engines, gear, stand, proof plate), with their SHA-256 in `editable-3mf/SHA256SUMS`. Bambu re-slices them on open, and object-level layer-height overrides are ignored by the Bambu path used here.
- `AirbusA380.blend`: the inspection file, in print-colour materials. Scene **Stand** shows the aircraft at 9.86° on the 10° stand with the bogies front-low on their stops; scene **Table** shows it on the table with the bogies flat. It is built from exactly the shipped parts, including the charcoal starters, matched object by object against the kit (115/115).
- `stl/`: every printed part, extracted from the shipped plate projects. The suffix is the AMS slot. `stl/parts.tsv` maps each file to its plate and plate G-code hash. `P0-*` is the proof plate and `C1-CTL-*` the optional coupons.
- `views/`: the renders of N12. `views/n12/` holds the N12 boards (runway line N11 against N12, photo pairs, the owner's camera, stand and table, stand height, the bogie close-up, proportions, the engine starter crop). The older folders hold earlier candidates' boards.
- `data/n12/`: the N12 evidence.
  - `air/`: the stand and P3 gate results and the panel's rulings and reviews (`rulings/`);
  - `gear/`: the gear gate results, tail strike, bogie direction, kit-match against the blend, and the gear report;
  - `kit/`: the kit spec, pack records, kit chain, BYTE-ID and tail-strike records of the conductor's pack;
  - `SLOT-PLATE-MAP.md`;
  - `publish-manifest.sha256`: SHA-256 of every published N12 file, relative to `AirbusA380/`.
- `scripts/n12/air/`: the stand, P3 and kit chain. See [scripts/n12/air/README.md](scripts/n12/air/README.md).
- `scripts/n12/gear/`: the gear (front-low pads), blend, tail-strike and render chain. The chain is in `scripts/n12/gear/publish/`; see [data/n12/gear/README-rebuild.md](data/n12/gear/README-rebuild.md).
- `scripts/n13/`: the N13 extended-gear study (not shipped). `gear/` sliding oleos and gates, `air/` the P1F body-gear receivers and P2 wing pockets with their CAD and deposited gates, `kit/` the kit-n13 pack (`pack_n13.sh`), `display/` the viewport clip fix (`apply_clip.py`, gate `gate_clip.py`, see `display/HANDOFF-clip.md`). The rulings, reports and gate records are in `data/n13/rulings/`.
- `data/n13/publish-manifest.sha256`: SHA-256 of every file published in N13, relative to `AirbusA380/`.
- `scripts/n14/`: the N14 lift-off gear (not shipped).
  - `gear/`: the sliding main oleos, the fork joint, the integration slice and the gate readers, including `n14_a5_gates.py` for the
    last BL try.
  - `air/`: the nose oleo (`n14_nlg.py`), the P1F nose receiver, the +0.70 stand and its tip and lip checks.
  - `kit/`: the kit-n14 pack (`pack_n14.sh`) and the staging of a full N14 folder (`stage_publish_n14.sh`).
- `data/n14/`: the N14 evidence.
  - `rulings/`: the brief, the cited gear research, the round-1 reviews, the lead's rulings and amendments 1–4 (with R5/R6), the
    conductor's amend5, every vote and verdict, and the two builder reports.
  - `kit-n14/`: the unshipped kit's plate table and gate summary.
  - `publish-manifest.sha256`.
- `views/n14/`: the N14 owner board, the owner-camera gear crop of N12 against N14, and N14 on its stand.
- Earlier chains (N2–N11) stay in `scripts/` and `data/`; N11 is at commit `3831aa5`.

Tools: Python 3.12 with `manifold3d`, `trimesh`, `shapely` and `scipy`; the Bambu Studio CLI; Blender 5.2. The scripts carry the build machine's absolute paths; edit them before rerunning.
