# MERIDIAN 380: Airbus A380-861 at 1:200 (363.7 mm)

![The A380 rotating off its white swan-neck stand, nose up 15 degrees, main bogies hanging](views/stand-ams.png)

**N11 (kit-b18): a higher stand, more tail detail and more gear detail.** Everything else is N10, and the fore body and engines are byte-identical to it.
- **Stand 7.08 mm higher**, like the first stand version (commit `626d075`): the belly is now 55.27 mm above the base (N10: 48.19), and the lowest tyre 41.46 mm (N10: 34.37) over its whole swing.
- **Tail:** printed hinge and gap lines on the rudder (the hinge line now runs up to the fin top, T1, and a root gap at the foot of the rudder, T3) and on both elevators (hinge line T5, split lines T6), plus the starboard APU intake (M5) next to the alloy APU nozzle (T7). See [what was withdrawn](#disclosures).
- **Gear:** dished wheels with a hubcap on all 22 wheels, 16 printed brake discs, and a tapered, thinner wing-gear door.

![N10 and N11 tail at the owner's tail cameras; the changed pixels in magenta](views/n11/N10-vs-N11-tail.png)

![N10 and N11 gear](views/n11/N10-vs-N11-gear.png)

**One model, two ways to display it. Nothing to swap (since N10).**
- **On the stand** it is in the take-off rotation: nose up **15°**, on a tall white swan-neck stand.
  - The four main bogies hang free on their pivots, rear wheels low.
  - The nose gear is extended.
- **Lift it off and set it on a table.** The bogies swing flat under the weight of the model. All **22 tyres** touch, and the aircraft sits level (pitch and roll within 0.05°).
  - Nothing is glued, swapped or adjusted between the two.
- **How the bogies move:**
  - Each main bogie (two 4-wheel wing gears, two 6-wheel body gears) is two printed halves, glued once around a closed eye in its leg.
  - The pivot pin sits 2.10 mm behind the middle of the bogie, so gravity holds the bogie against one stop.
  - There are no springs and no loose pins.
- **Bigger, so the gear is bigger:**
  - The model is **1:200**: 363.65 mm long with a 398.75 mm span. N9 was 1:250.
  - The fuselage prints in **two parts**, joined by a one-way keyed joint at X 263.6, just ahead of the fin.

![Stand and table from the owner's side camera: rotation with the bogies rear-low, and level on the table with all 22 tyres down](views/n11/stand-vs-table.png)

| On the stand, side view | On the table, side view |
| --- | --- |
| ![Side view on the stand](views/stand-side-ams.png) | ![Side view on the table](views/table-side-ams.png) |

![The first stand version (commit 626d075), N10 and N11 from the same side camera](views/n11/626d075-vs-N10-vs-N11-side.png)

![Stand height, N10 against N11](views/n11/stand-height-N10-vs-N11.png)

![Main-gear close-up on the stand: wing and body bogies hanging rear-low on their stops](views/n11/rear-low-bogie-closeup.png)

**MERIDIAN 380** is an original livery:
- warm-white body and stand;
- charcoal windows, titles and tyres;
- alloy-grey wings, engine metal and gear;
- a red fin with a large white `380`.

The shape follows delivery-era A6-EDA (MSN 011, Engine Alliance GP7270).

**Digitally validated; not physically printed.** Every print and fit gate was measured on the sliced G-code in the shipped file, not on a render. The four-model panel review is in [REVIEW.md](REVIEW.md).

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

**Print plate P0 first** (0:54, 10.4 g). It holds a wing and a body bogie with their leg ends, built from the same N11 parts as G1A. Assemble them and check that each bogie swings freely and rests on its stop before you commit 21.7 h to the fore body. See [Assembly](#assembly).

| AMS slot | Colour | Used for |
| --- | --- | --- |
| 1 | Warm white `#F3F1E9` | body, nacelles, stand, nose doors, upper gear legs |
| 2 | Charcoal `#383C42` | windows, flight deck, titles, fan faces, tyres |
| 3 | Alloy grey `#A9ADB2` | wings, stabilizers, spars, engine metal, lower gear legs, bogie beams and hubs |
| 4 | Red `#CF263B` | fin (aft body only) |

Settings: Bambu PLA Basic, 0.4 mm nozzle, Textured PEI plate, 0.20 mm first layer, then 0.12 mm layers.

| # | Plate | Parts | Time | PLA incl. purge | Colour changes |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | P1F fore body | fuselage from the nose to X 263.6: every wing, spar, gear and stand socket, and the joint receiver (unchanged from N10) | 21.67 h | 240.66 g | 191 |
| 2 | P1A aft body | aft fuselage with the fin, its hinge and gap lines, tail cone, APU nozzle and intake, and the joint key | 9.73 h | 150.68 g | 188 |
| 3 | P2 flying surfaces | wings, stabilizers with hinge and split lines, forward/aft/tail spars | 8.81 h | 106.55 g | 0 |
| 4 | P3 engines | four GP7270 engines with pylons, nose doors (unchanged from N10) | 8.79 h | 118.20 g | 214 |
| 5 | G1W gear legs | five upper legs (nose leg complete) | 1.36 h | 15.80 g | 38 |
| 6 | G1A bogies | bogie halves A and B with dished wheels and brake discs, lower legs, nose wheels | 1.15 h | 12.13 g | 18 |
| 7 | STAND | the 15° swan-neck stand, 7.08 mm taller than N10 | 1.49 h | 21.39 g | 0 |
| 8 | C1 coupons (optional) | nine fit and pivot test coupons | 0.38 h | 1.79 g | 0 |
| 9 | P0 proof plate | WR and BR bogie halves with their lower legs | 0.90 h | 10.37 g | 18 |
| | **Total** | 9 plates | **54.27 h** | **677.57 g** | **667** |

Without the optional C1 coupons the kit is 53.90 h and 675.78 g (675.76 g if summed per AMS slot from the packed file; the difference is rounding). Both are within the ruled caps: 68 h, 920 g, 800 colour changes and 4 colours. The times are Bambu's estimates and include preparation.

SHA-256:
- `AirbusA380.gcode.3mf` `a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73` (kit-b18)
- Plate G-code: P1F `669ed9a8…`, P1A `39acff1c…`, P2 `bf56fa76…`, P3 `f92c1c5f…`, G1W `a6b8766a…`, G1A `db943c6e…`, STAND `58756169…`, C1 `44a9b87e…`, P0 `d3ce202f…`. P1F and P3 are byte-identical to N10.
- `AirbusA380.blend` `0f02364e9447be4920328bed9474809ddb00cb0ba198a304413f1d619238a551` (inspection file only).

Per-file hashes for everything published in N11 are in [data/n11/publish-manifest.sha256](data/n11/publish-manifest.sha256) (run `shasum -a 256 -c data/n11/publish-manifest.sha256` from `AirbusA380/`). The builders' staging manifests are kept as records in `data/n11/air/MANIFEST-staged.sha256` and `data/n11/gear/SHA256SUMS-staged`. The slot and plate map is [data/n11/SLOT-PLATE-MAP.md](data/n11/SLOT-PLATE-MAP.md).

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

The full step-by-step guide, with every fit number, is [data/n11/ASSEMBLY-gear.md](data/n11/ASSEMBLY-gear.md).

The rulings say "glue once" but name no glue. This guide's advice:
- **gel CA** on the bogies, because it does not wick;
- **medium CA** for the leg joints, the nose wheels and the sockets.

**Never oil, grease or glue a pivot, and never force a part.**

1. **Prove the pivot on P0 first.** Assemble the WR and BR bogies from P0 dry, with no glue:
   1. **Check the prints.** Each leg-lower eye is closed and round, with no string across it.
   2. **Assemble.** Lay bogie-A mating face up. Drop the leg-lower's eye over its axle peg, with the stop tail towards the bogie's rear. Close bogie-B on top, and pinch the halves together.
   3. **Check fit.** The eye slides onto the peg by hand, and the halves close flat.
   4. **Check the swing.** Hold the leg upright, lift either end of the bogie and let go. It must swing back **by itself** onto its stop, with the front wheels slightly low.
   5. **Check the stand pose.** Tilt the leg top back about 15°: the rear wheels hang low.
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

1. **On the stand.** The peg goes into a small hidden socket in the belly between the wing and body gear bays. Hold the aircraft level in roll and tilted **15° nose-up**, with the peg's long side along the fuselage. Lower it straight down the peg and let it settle under its own weight: the seat sets the pitch. Do not press or twist it.
2. **Off the stand.** Lift it straight up the peg at the same 15° tilt. Never rock it sideways or lever the neck.
3. **On the table.** Set it down on its wheels. The bogies swing flat by themselves.

On the stand the model sits at 14.75–14.93° pitch (the stand flexes 0.12°). Tipping it over needs at least 22.4° of tilt. The belly is 55.27 mm above the base and the lowest tyre, over its whole swing, 41.46 mm (N10: 48.19 and 34.37). The nearest stand-to-gear gap is 4.41 mm.

## How it was checked

All on the shipped G-code, each gate with a negative control that fails:
- **Bogie pivots:** free radial and axial play in the captive eye without fusing; no escape path at any angle; the stop angle; the gravity bias (hanging torque at least 3× the pivot friction); the swing to flat on first wheel contact.
- **Stand:** pitch 14.75–14.93°; each bogie hangs rear-low on its stop at **−11.30 / −11.28 / −11.15 / −11.24°** (WR / WL / BR / BL, world frame); no bogie touches the stand or the base over its swing; the aircraft lifts straight off the peg with at least 0.35 mm clearance; tip-over at 22.4°; peg play 0.19–0.20 mm per side; the stand prints without support, with no overhang steeper than 45° over three layers.
- **Table:** with the bogies free, at both centre-of-gravity estimates:
  - all 22 tyres lie within 0.02 mm of the table plane (limit 0.05);
  - pitch and roll are within 0.04°;
  - every bogie is at least 3.46° off its stop (at least 2.0°);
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

The lead's final rulings list these as shipped exceptions (N11 ACCEPTED on kit-b18; N10 on kit-b15G).

### New in N11

1. **Engine intake plug (pre-existing, now shown).** Each printed GP7270 nacelle has a white Ø 1.71 mm stem from its internal print plug that stands 6.5–7.3 mm proud through the charcoal spinner, its tip 0.10 mm ahead of the intake lip. It reads as a small white dowel in the engine and low three-quarter views. The four nacelle files are byte-identical to N10's: N10's renders used display nacelles and did not show it. N11's blend and renders are built from the printed parts, so they now do. Fixing it (trim the stem well behind the lip, or print it charcoal) is the first item for the next round. The same change shows the outer pylon tops 3.44 mm taller, as printed.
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

1. **Bogie angle on the stand (the owner's choice).** On the 15° stand the main bogies hang **rear-low at −11.2° ± 0.1°**. A real A380 at lift-off shows about −4° to −6° at about +10.5° pitch, so the model's bogies hang 5–7° steeper by design. This matches the first stand version (commit `626d075`), which the owner chose. On the table the bogies swing level.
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

    "All 22 tyres down" is a contact result, not equal loading. In the rigid stance solve the body gears and the nose wheels carry the weight, and the wing-gear tyres touch but carry almost none. Every fit number is an estimate from the G-code. Print plate P0 first to prove the pivot.
13. **Shipped differently from the first ruling:**
    - The body-gear drag brace ends at X 188.60 at 53.76°, against the ruled X 189.00. The ruled version failed its print gate.
    - The stop seats measure 3.58–3.73° on the sliced parts, against 4.00° in CAD (band 3.0–5.0).
    - The glue choice and the stiff-pivot advice are this guide's, not a ruling.

The three largest remaining differences from the real aircraft (lead, N11):
1. **The engine intake plug** on all four engines: a white Ø 1.71 mm stem stands 6.5–7.3 mm proud through the spinner, 0.10 mm ahead of the lip, where the real GP7270 spinner is a dark cone well behind the lip (New in N11, item 1).
2. **Rudder and fin-tip detail still missing:** the upper/lower rudder split with its notch at Z 87, the 2.1 mm hinge bridge at Z 90.0–92.1, the fin-tip cap seam, the outer elevator split at |Y| 71.5, and the stabilizer pivot collar and trim fairing.
3. **Gear secondary hardware:** the struts, oleo collars, nose steering cylinders, folding brace knees, bogie-beam relief and body-gear steering actuators are as in N10. The wheels, wing-gear doors and brakes are upgraded.

The bogies' 5–7° steeper stand angle remains the owner's choice (Carried from N10, item 1).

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
- `AirbusA380.blend`: the inspection file, in print-colour materials. Scene **Stand** shows the aircraft at 15° on the stand with the bogies on their stops; scene **Table** shows it on the table with the bogies flat. It is built from exactly the shipped parts, matched object by object against the kit (115/115).
- `stl/`: every printed part, extracted from the shipped plate projects. The suffix is the AMS slot. `stl/parts.tsv` maps each file to its plate and plate G-code hash. `P0-*` is the proof plate and `C1-CTL-*` the optional coupons.
- `views/`: the renders of N11. `views/n11/` holds the N11 boards (stand and table, the first stand version against N10 and N11, stand height, the tail and gear N10-against-N11 boards, the critic's tail boards, the rear-low bogie close-up). The older folders hold earlier candidates' boards.
- `data/n11/`: the N11 evidence.
  - `air/`: the airframe, tail and stand gate results (`n11-air-gate-lines.txt`), kit totals and pack records (`kit-b18/`), the kit's disclosure notes (`README-kit-b18.md`) and the panel's rulings and reviews (`rulings/`);
  - `gear/`: the gear gate results, kit-match against the blend, and the gear report;
  - `ASSEMBLY-air.md`, `ASSEMBLY-gear.md`, `SLOT-PLATE-MAP.md`, `stl-map.json`;
  - `publish-manifest.sha256`: SHA-256 of every published N11 file, relative to `AirbusA380/`.
- `scripts/n11/air/`: the airframe, tail, stand and kit chain. See [scripts/n11/air/README.md](scripts/n11/air/README.md) for the run order.
- `scripts/n11/gear/`: the gear (d9), blend and render chain. See [scripts/n11/gear/README.md](scripts/n11/gear/README.md).
- Earlier chains (N2–N10) stay in `scripts/` and `data/`; N10 is at commit `1eeed63`.

Tools: Python 3.12 with `manifold3d`, `trimesh`, `shapely` and `scipy`; the Bambu Studio CLI; Blender 5.2. The scripts carry the build machine's absolute paths; edit them before rerunning.
