# MERIDIAN 380: Airbus A380-861 at 1:200 (363.7 mm)

![MERIDIAN 380 N15 on its stand at the 9.86° take-off pitch, the main bogies hanging front-low on their stops (wing gear 8.5°, body gear 2.1°)](views/n15/A6-stand-n15.png)

**N15 (1 Jan 2027): swing main gear on printed pins, a straight nose leg, and a removable belly cradle under the fore body. This is the print kit (53:25:14 / 677.85 g / 667 colour changes for the six kit plates, plus the 0:46:18 / 8.56 g proof coupon PB-N15).** Built and gated digitally, with disclosures; not yet printed. **Verdict: ACCEPT** (lead final, Amendment 20.9), with the disclosures listed under [Disclosures](#new-in-n15): the P1F belly-finish drift and support rows (A18.3), the gear stop lands and the owner-photo registration (A19.7), the main-gear seats (A20.8.2) and the thin-wall check on the relieved main legs (A20.9).

| On the stand (N15) | On the table (N15) |
| --- | --- |
| ![N15 on the stand at the 9.86° take-off pitch, bogies hanging on their stops](views/n15/A6-stand-n15.png) | ![N15 on the table, all 22 tyres down](views/n15/table-side-n15.png) |

- **Gear.** Each main unit (WR, WL, BR, BL) is a leg with a closed eye and a truck with an integral printed pin, printed together on plate G1 and separated by a stock block you pull out after printing. The trucks swing to a -4.0° body stop on the stand and rest on all 22 tyres on the table. The nose leg is straight and sits in a fixed receiver in P1F.
- **Belly.** After the Boeing 747 C35 print (digital support checks passed but the wing undersides printed ribbed and unfused), the fore body now prints on a white belly cradle 0.24 mm below the skin, removed by hand. Plate 7, PB-N15, is a small coupon that proves the cradle on the printer before you commit 21.5 h to P1F.
- **Detail lost (disclosed).** On the table the model stands 1.80 mm higher than N12 (the gear drop); the stand legs are 0.84–1.51 mm short of the airborne photograph median; the body-gear rear-tyre daylight is 3.14 mm in 3D by the ruling (3.46 mm as built) against 4.34 mm in the photographs; on the wing gear the fore stop fin (1.28 mm², between the tyres, 1.15 mm behind the tyre face) stays as the over-travel bearing face, and on the body gear the aft land core (2.33 mm², 1.60 mm behind the tyre face) and its carrier shelf (1.36 mm² side-on, 1.72 mm above the bogie beam) stay. The gear and belly disclosures are listed under [Disclosures](#new-in-n15) and in [REVIEW.md](REVIEW.md); the full evidence is [data/n15/REPORT.md](data/n15/REPORT.md).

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

![N12 (25 Dec): the A380 rotating off its white swan-neck stand, nose up 10 degrees, main bogies hanging front-low](views/stand-ams.png)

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

**To print, open [AirbusA380.gcode.3mf](AirbusA380.gcode.3mf) in Bambu Studio.** It holds the checked G-code of all seven N15 plates (six kit plates and the PB-N15 proof coupon, plate 7), byte for byte, and no model objects. Bambu shows each plate as sliced and does not re-slice it.

To change settings, open the per-plate projects in `editable-3mf/` instead. Bambu re-slices them on open. A re-slice is not byte-identical to the shipped G-code, so the gates hold only for the shipped file.

**Print in this order: G1, then PB-N15, then P1F.** Before printing, check the file: `shasum -a 256 AirbusA380.gcode.3mf` must print `33d74b7b478b3ac6a39891870c95b5c1caa0e9dad4bb1e7986c596575fe09df0`.

1. **G1 first** (plate 5, 2:33:06 / 29.28 g). It is the joint proof of the swing gear: pull each stock out, check the free swing, dry-fit, then glue (see [Gear](#gear)). Also check that the nose yoke at Z 2.72 is intact.
2. **PB-N15** (plate 7, 0:46:18 / 8.56 g / 0 changes). Remove its cradles by hand. Photograph the undersides of K0, K1, K2 and F1 under raking light from the same angle, including the F1 rim line at |Y| 5.6–9.0. **Do not start P1F until the photos show, on K1 and F1:** (i) adjacent roads fused, with no open line or rib on the shelves at Z ≥ 0.56; (ii) a visible improvement over K0; (iii) the cradle came off by hand, without tools and without tearing, leaving no strand ≥ 0.5 mm on the skin. K0 prints with no support and is the photo's negative control: it should show open lines or ribs at Z 0.56 where K1 shows none. If K0 prints closed, the comparison proves nothing: note it, and the P1F release photos below become the proof. PB-N15 proves the keel (X 152–182) and the fore barrel (X 66–96) only; the chin and rear cradles are proven only by the P1F release photos.
3. **P1F** (plate 1, 21:30:55 / 242.86 g). Remove the belly cradle by hand, then photograph with the same criteria (i)–(iii): the keel underside at X 136–193, |Y| ≤ 6; the rear underside at X 232–257; the chin at X 12–53 (the cradle must lift off without touching the nose-gear well); and the keel's first 0.6 mm (no lift; a 128 mm trace at Z 0.44 over the brim at bed X/Y 124–168 is a known low-course air line).

P1A, P2, P3 and STAND do not depend on the proofs and may print at any time once the file hash is verified.

**Re-slicing an editable project (A10 is NOT ACCEPTED).** Before re-slicing any editable project in Bambu Studio 02.09.01.70, open it and check P1F: layer 0.12, Arachne, 3 walls, prime tower 45, preheat 10, and the two cradle parts as their own objects with their overrides. If any differ, do not re-slice; print `AirbusA380.gcode.3mf`.

| AMS slot | Colour | Used for |
| --- | --- | --- |
| 1 | Warm white `#F3F1E9` | body, nacelles, stand, nose doors, upper gear legs |
| 2 | Charcoal `#383C42` | windows, flight deck, titles, fan faces, tyres |
| 3 | Alloy grey `#A9ADB2` | wings, stabilizers, spars, engine metal, lower gear legs, bogie beams and hubs |
| 4 | Red `#CF263B` | fin (aft body only) |

Settings: Bambu PLA Basic, 0.4 mm nozzle, Textured PEI plate, 0.20 mm first layer, then 0.12 mm layers.

| # | Plate | Parts | Time | PLA incl. purge | Colour changes |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | P1F fore body | fuselage from the nose to X 263.6 with every wing, spar, gear and stand socket and the joint receiver; N15 nose receiver, spar-mouth pads and the removable white belly cradle | 21.52 h (21:30:55) | 242.86 g | 191 |
| 2 | P1A aft body | aft fuselage with the fin, tail cone and the joint key (N12 bytes) | 9.73 h (9:44:00) | 150.68 g | 188 |
| 3 | P2 flying surfaces | wings, stabilizers, forward/aft/tail spars (N12 bytes) | 8.81 h (8:48:28) | 106.55 g | 0 |
| 4 | P3 engines | four GP7270 engines with pylons, nose doors (N12 bytes) | 9.33 h (9:19:33) | 127.13 g | 233 |
| 5 | G1 gear | five gear units: four swing main units (leg, truck with printed pin, stock) and the straight nose leg | 2.55 h (2:33:06) | 29.28 g | 55 |
| 6 | STAND | the 10° swan-neck stand (N12 bytes) | 1.49 h (1:29:12) | 21.35 g | 0 |
| 7 | PB-N15 proof coupon | belly-cradle proof, outside the kit totals: K0 baseline (no support), K1 keel 0.24, K2 keel 0.12, F1 fore 0.24 | 0.77 h (0:46:18) | 8.56 g | 0 |
| | **Kit total** | plates 1–6 | **53.42 h (53:25:14)** | **677.85 g** | **667** |
| | **Printed total** | plates 1–7 | **54.19 h (54:11:32)** | **686.41 g** | **667** |

The kit (plates 1–6) is within the N15 limit (54:34:31 / 680.37 g / 708) and the owner caps (68 h, 920 g, 800 colour changes, 4 colours). PB-N15 is capped separately (≤ 1:30:00 / 15.00 g / 0 changes). P1F and G1 are new in N15; P1A, P2, P3 and STAND are byte-identical to kit-n12.

SHA-256:
- `AirbusA380.gcode.3mf` `33d74b7b478b3ac6a39891870c95b5c1caa0e9dad4bb1e7986c596575fe09df0` (N15 kit)
- Plate G-code: P1F `b186e416…`, P1A `39acff1c…`, P2 `bf56fa76…`, P3 `6f5341ca…`, G1 `10aee997…`, STAND `c9802683…`, PB-N15 `f231d5c0…`. P1A, P2, P3 and STAND are byte-identical to kit-n12.
- `AirbusA380.blend` `6fa05f27baf12aa69e59c738650c4dc0ef26714f2d7dcb3ab2a5904e9e5a1b09` (N15 display file, zstd-compressed; gated on the reopened file: [data/n15/blend/gate-blend.log](data/n15/blend/gate-blend.log)). It replaces the N12/N13 file `b2879afd…`.

Per-file hashes for everything published in N15 are in [data/n15/publish-manifest.sha256](data/n15/publish-manifest.sha256) (run `shasum -a 256 -c data/n15/publish-manifest.sha256` from `AirbusA380/`; it exits 0). The N12 manifest [data/n12/publish-manifest.sha256](data/n12/publish-manifest.sha256) is valid at commit f0f3782 only (400/400). The N15 plates are in the table above; the N12 slot and plate map [data/n12/SLOT-PLATE-MAP.md](data/n12/SLOT-PLATE-MAP.md) covers N12 only.

**Supports.**

| Plate | Support | What to do |
| --- | --- | --- |
| P1F fore (N15) | A white belly cradle, printed as part of the P1F object 0.24 mm below the skin from the chin to the rear (X 12–257), plus the N12 tree supports elsewhere. The keel has an inner and outer brim. | Lift the cradle off by hand, without tools, peeling from one end; at the chin it must come away without touching the nose-gear well. Peel the keel brim off. Then take the release photos listed under Print it. The N12 instructions for the remaining trees still apply: Pull the belly and bay trees **straight down**. Pull the stand-socket tree out **along the socket's 10° axis**: a vertical pull jams after 1.7 mm. The nose bay and the receiver have **no support**; clear strings only. |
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

**N15 gear (plate G1).** Order: **stock out, free swing, dry fit, glue.**
1. **Stock out.** Each main unit (WR, WL, BR, BL) prints with a charcoal stock block under the bogie beam and the strap below the leg eye. Grip its front end, which sticks out 1.0 mm in front of the front tyre, and pull the stock **straight forward along the bogie beam**, level with the bed. Do not lever it up or twist it.
2. **Free swing.** Each truck must swing freely on its printed pin and come back to its stop. Never oil, grease or glue the pivot, and never force it.
3. **Dry fit.** Push each leg top into its socket without glue: wing gear into the P2 wing sockets, body gear into the P1F body sockets, the nose leg into the P1F nose receiver. On the table all 22 tyres touch without rocking; on the stand the model lifts off without scuff or catch.
4. **Glue** the leg tops only (medium CA), once. B main legs touch their seat only at the aft-inboard corner: press home and hold the leg square, fore-aft and sideways, until the CA grabs (the tenon allows up to 1.4° of lean).

The rest of this section is the N12 guide for the two-half N12 bogies (plates G1A and P0); it does not apply to the N15 G1 units; N15 retired those parts from `stl/` and `editable-3mf/` (they stay in the git history, commit f0f3782).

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

### New in N15

The N15 rulings (data/n15/rulings/) list these; every number is in [data/n15/REPORT.md](data/n15/REPORT.md) and [REVIEW.md](REVIEW.md).

1. **Physically NOT PASS until printed.** P1F is held for the PB-N15 photos (or the ruled K0 exception); the P1F keel, rear and chin release photos; G1 stock out, free swing and 10 returns per play end; 22 tyres down; spar fit; lift-off.
2. **Detail lost:** table stance 1.80 mm higher than N12; stand legs 0.84–1.51 mm short of the airborne photo median; body-gear daylight 3.14 mm in 3D by the ruling (3.46 mm as built) against 4.34 mm in the photos.
3. **Gear identity (G-IDENT) FAIL** on the sliced G1: WR/WL flow 0.00096 on one cheek-face road and BL 0.055 mm at a slot corner. On the Amendment 19 and 20 G1 the same residuals stand, plus one sub-clause in the changed zones: on the shipped Amendment 20 G1 the wing-gear (WL) deep-void wall minimum is 0.399 mm against 0.40 (0.403 on the A18 G1; the A19 G1 read 0.395 on BR). Printing G1 first is the physical proof. The Amendment 20 identity check passes as ruled (A20.9): apart from the four relieved main-leg whites, every gear part file is byte-identical to the Amendment 19 G1 (30 of 30), and each relieved leg equals the ruled relief recipe; the per-site comparison of the two slices stays FAIL as written and is not binding (the same verdicts; 12 differing sites in the changed zones and 7 outside, all re-slice noise within every limit).
4. **Drift against N12 on P1F**: internal flow, support coverage and support material rows fail as written and are disclosed (support material +25 %, 9.18 g against N12's 7.34 g, from the cradle brim); the skin matches N12 within 0.050 mm except the keel brim.
5. **Belly finish**: the keel N45 count 43 against 40 and the cradle-gap clause are accepted by measured dispositions; a 128 mm low-course air trace at Z 0.44 lies over the keel brim.
6. **The Bambu Studio GUI witness** of P1F was not made (UI scripting is disabled on the build host): A10 is NOT ACCEPTED (0 native witnesses). The delivered file holds stored G-code only, so printing never re-slices; before re-slicing an editable project, do the open-and-check step under [Print it](#print-it).
7. **Gear stop lands (V01, Amendment 19).** The four main-truck stop lands are trimmed to |v| ≤ 0.90 above z 4.58 (fore) / 6.02 (hang), with hang-land tops at 6.86 (wing) / 6.62 (body); gate G-LAND-V passes in CAD and in the G-code. Residual side-on land profile (disclosed): the wing-gear fore fin, 1.28 mm² between the tyres (z 5.90–6.90), is the over-travel bearing face, and the body-gear aft core is 2.33 mm²; both stay, 1.15 / 1.60 mm behind the tyre face (the fin was 0.23 mm) and 1.80 mm wide instead of 3.64 mm. The side-visible land area goes 2.18 → 1.80 mm² (wing) and 3.10 → 2.40 mm² (body). Measured above the 4.30 mm bogie beam, with the tyres and chrome piston subtracted, the recessed fins still show 1.61 mm² (wing; fore top 6.90 mm, the bearing face) and 1.09 mm² (body), and the body-gear aft carrier shelf (z 4.30–6.02 mm, 1.72 mm above the beam, 3.64 mm wide to clear the swinging leg) shows 1.36 mm²: side profile 2.00 → 1.61 mm² (wing), 3.16 → 2.45 mm² (body). The re-slice changed G1 roads outside the trimmed zones by up to 0.030 mm (seam placement; gate G-G1-LOCAL FAIL as written), so every G1 deposited gate was rerun on the new slice; all results match the previous G1 except the disclosed G-IDENT.
8. **Owner-photo daylight registration (D02) DISCLOSED-FAIL.** The airframe-only refit of the owner-photo camera misses the 3.0 px held-out limit (worst held-out point 11.87 px on the first protocol, 10.62 px on the second), so the camera registration is not proven. G-DAYLIGHT, read on the N14 camera, is +2.038 (limit +1.20); the supporting evidence is the fixed-camera gain of +2.333 over N12 and the 3D tyre-to-airframe clearance of 3.455 mm. No geometry change.
9. **Main-gear seats (A6, Amendment 20): DISCLOSED-FAIL.** On the A19 G1 the four main leg shoulders met the wing underside or the belly 0.35–0.49 mm below the socket land, so the tenons did not seat. Amendment 20 relieves each main shoulder below the land, conformal to its host (0.15 mm vertical, 0.18 mm sideways, inside a 4.5 × 4.5 × 1.0 mm box; 0.53–0.55 mm³ removed per leg, hidden under the skin), and centres the wing-gear tenon by 0.059 mm. Read on the sliced G1, every leg inserts with 0.103 mm air and the side fit is 0.104 mm on all four sides of every tenon. Measured seat shifts against the 3D table pose (limit ±0.025 mm): wing gear +0.035 mm (FAIL: the top printed course of the shoulder lies 0.035 mm under the land on the 0.12 mm layer grid, so the wing leg sits 0.035 mm deeper; the wing gear floats on its pin, whose gaps become 0.345 / 0.415 mm), body gear −0.020 mm and nose −0.0005 mm (PASS). The body-gear legs touch their seat only at the aft-inboard corner (0.10 mm² each; fore 0 with a 0.059 mm gap, outboard 0 with a 0.295 mm gap), so the body-gear seat FAILs as written and is disclosed with its patch map. The tenon limits any lean to 1.44°: at that lean the pitch changes by at most 0.017° (both body legs), the roll by at most 0.061° (one leg; 0.42 mm at the wingtips) and the bogie moves at most 0.30 mm fore-aft; without lean, pitch 0.007° and roll 0.0001°. The gear-to-stand gap stays ≥ 4.07 mm and the body-gear daylight ≥ +1.99 (limit +1.20). B main legs touch their seat only at the aft-inboard corner: press home and hold the leg square, fore-aft and sideways, until the CA grabs (the tenon allows up to 1.4° of lean).
10. **Thin-wall check on the relieved main legs (F12): DISCLOSED-FAIL (A20.9).** The check finds 10 items on the relieved leg tops (6 thin slivers and 4 grooves, 0.028–0.072 mm² and 0.10–0.14 mm wide): what the relief cut leaves where it meets the leg's outer wall, 0.04–0.28 mm below the socket lands, under the wing or belly skin. The slicer lays no bead on any of them (the outer wall runs inboard of them and bridges the notches), so nothing prints there: no whisker or strand can fall into a socket, the seat numbers above already include them, and nothing is visible. The A19 G1 had none, but its legs did not seat (0.35–0.49 mm shoulder gap), so it is not used; no further build (stop rule 16).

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

- `AirbusA380.gcode.3mf` (N15 kit, SHA-256 `33d74b7b478b3ac6a39891870c95b5c1caa0e9dad4bb1e7986c596575fe09df0`): the sliced print file, no model objects. Six checked kit plates (P1F, P1A, P2, P3, G1, STAND): 53:25:14 / 677.85 g / 667 colour changes, 4 AMS slots; plus plate 7, "PB-N15: print before P1F", the proof coupon, capped separately (<= 1:30:00 / 15.00 g / 0 changes) and outside the kit totals. All seven plates printed: 54:11:32 / 686.41 g. P1F carries a removable white belly cradle (a support part of the P1F object, 0.24 gap) that is removed by hand. Print order and the photo gate: see [Print it](#print-it).
- The PJ-A15 white rehearsal plate (sliced with the shipped A20 G1: 3MF sha 815002b4…, plate G-code sha 757fdc02…; the A19 copy 7a580723… / aaf8a5ba…, the A18 copy 73cacc54… / ba805dbe…, the Amendment 5 copy 69053a4a… / 8e52fd34…) is archived with the build evidence as "white rehearsal, not a proof"; it is not packed. G1 is the physical proof.
- `data/n15/`: the N15 evidence (`REPORT.md`, `gates.log`, `rulings/`, `kit/`) and `publish-manifest.sha256`; `scripts/n15/`: the N15 build, slice, reader and pack chain.
- `editable-3mf/`: the six per-plate Bambu Studio projects the kit was packed from, one per kit plate: P1F `P1F-fore-body.3mf`, P1A `P1A-aft-body-tail.3mf`, P2 `P2-wings-stabs-spars.3mf`, P3 `P3-engines-ndoors.3mf`, G1 `G1-gear-swing.3mf`, STAND `STAND-s4a.3mf`; their SHA-256 are in `SHA256SUMS`. The proof coupon PB-N15 (kit plate 7) has no project. Bambu re-slices them on open, and object-level layer-height overrides are ignored by the Bambu path used here.
- `AirbusA380.blend` (N15): the inspection file, in print-colour materials. It opens in scene **Stand**: the aircraft at 9.86° on the 10° stand (stand base level), the N15 main trucks hanging front-low on their stops (wing gear 8.54°, body gear 2.14° to the ground) and the straight N15 nose leg ([view](views/n15/A6-stand-n15.png)). Scene **Table** shows it on all 22 tyres on the table plane ([view](views/n15/table-side-n15.png)). The gear is the Amendment 20 G1 gear (without the print stock block), the fore body is the shipped P1F aircraft parts without the removable belly cradle, and the rest of the airframe and the stand are the kit-n12 parts, unchanged. Its gates (object set and hashes, stand pose, bogie angles, 22 tyres, default scene, cameras), each with a control that fails, are in [data/n15/blend/gate-blend.log](data/n15/blend/gate-blend.log).
- `stl/`: every printed part of the six kit plates, extracted from the shipped plate projects, one file per part and AMS slot (the suffix is the slot); gate G-PRINTSET-N15: each plate slot's triangles equal its source project's printed parts. `parts.tsv` maps each file to its kit plate and plate G-code hash; `SHA256SUMS` holds the file hashes. P1F (N15): `Fuselage-fore-1.stl`, `Fuselage-fore-2.stl`, `Fuselage-fore-3.stl`, and the removable white backing printed with it and pulled off after printing (the spar-mouth pads and the belly cradle): `Fuselage-fore-mouth-pad-R-1.stl`, `Fuselage-fore-mouth-pad-L-1.stl`, `Fuselage-fore-cradle-A-1.stl`, `Fuselage-fore-cradle-B-1.stl`. P1A: `Fuselage-aft-1.stl`, `Fuselage-aft-2.stl`, `Fuselage-aft-3.stl`, `Fuselage-aft-tail-4.stl`. P2: `Aft-spar-3.stl`, `Forward-spar-3.stl`, `Stabilizer-L-3.stl`, `Stabilizer-R-3.stl`, `Tail-spar-3.stl`, `Wing-L-3.stl`, `Wing-R-3.stl`. P3: `GP7270-InL-1.stl`, `GP7270-InL-2.stl`, `GP7270-InL-3.stl`, `GP7270-InR-1.stl`, `GP7270-InR-2.stl`, `GP7270-InR-3.stl`, `GP7270-OutL-1.stl`, `GP7270-OutL-2.stl`, `GP7270-OutL-3.stl`, `GP7270-OutR-1.stl`, `GP7270-OutR-2.stl`, `GP7270-OutR-3.stl`, `N-doors-1.stl`. G1 (N15 gear, byte copies of the files the G1 plate loaded, gate G-SOURCE; `stock` is the print stock block): `G1-WR-white-1.stl`, `G1-WR-charcoal-2.stl`, `G1-WR-alloy-3.stl`, `G1-WR-stock-2.stl`, `G1-WL-white-1.stl`, `G1-WL-charcoal-2.stl`, `G1-WL-alloy-3.stl`, `G1-WL-stock-2.stl`, `G1-BR-white-1.stl`, `G1-BR-charcoal-2.stl`, `G1-BR-alloy-3.stl`, `G1-BR-stock-2.stl`, `G1-BL-white-1.stl`, `G1-BL-charcoal-2.stl`, `G1-BL-alloy-3.stl`, `G1-BL-stock-2.stl`, `G1-N-white-1.stl`, `G1-N-charcoal-2.stl`, `G1-N-alloy-3.stl`. STAND: `Stand-1.stl`. The proof coupon PB-N15 has no STL. N15 retired the N12 gear, P0 proof-plate and C1 coupon files; they stay in the git history (commit f0f3782).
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
