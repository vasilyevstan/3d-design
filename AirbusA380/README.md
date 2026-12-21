# MERIDIAN 380 — 200 mm Airbus A380-861

![The A380 in its four print colours on the white stand, gear stowed](views/stand-ams.png)

**N4 (kit-11) status: an interim release, not a completed request.** Kit-11 improves cockpit glazing and makes a small nose-leg change. All four main bogies remain fixed level. The requested take-off pitch and movement that levels the bogies when placed on the table are not delivered.

**Still open:**
- **Take-off bogies that level on the table (R): not delivered.** Three free-pivot designs were built and measured, and all failed. The printed pivot pin has up to 0.294 mm of play, and with that play the bogie strikes the body in the gear bay during the fold. The next step is a lower-play pitch bearing or a body-bay relief, in a new round. Details are under [Compromises](#compromises-and-remaining-differences).
- **Nose-gear likeness: only partly improved.** The piston is slimmer and the aft torque link now prints, but at the published nose camera the change is small. Still wrong:
  - wheel spacing 2.06 mm against 2.887 mm (−29 %);
  - no steering bar;
  - axle boss 0.52 mm low;
  - aft doors hang 0.81 mm against 1.44 mm.
- **Gear sizes to fix in the next gear round:** the body-gear strut is 1.68 mm forward of its Airbus station, and the wing-gear strut is a flat 1.90 × 0.81 mm blade instead of a round strut. Every tyre, axle pitch, bogie length, wheelbase, track and gear height is within 0.10 mm; see the [gear size table](#gear-sizes-against-the-airbus-data-n4).

A 200 mm, four-colour Airbus A380-861 for the Bambu Lab P2S. The shape follows delivery-era A6-EDA (MSN 011, Engine Alliance GP7270). **MERIDIAN 380** is an original livery: a warm-white body, charcoal windows, titles and tyres, alloy-grey wings and engine metal, and a red fin with a large white `380`.

**Digitally validated; not physically printed.** Every print gate below was measured on the sliced G-code packed in the delivered projects, not on a render. The four-model panel's review is in [REVIEW.md](REVIEW.md).

- **One-piece fuselage.** The 200 mm double-deck body prints as one four-colour object on tree supports. It has no centre joint or pins. It carries both window rows (238 windows), the six-pane flight deck, 16 door outlines, the wing-body fairing, the `MERIDIAN` titles, the fin with `380` and the tail cone with the APU exhaust.
- **Five retractable gear units and 22 rolling tyres.**
  - The nose gear, the two wing gears and the two body gears each fold by hand into their own bays. **Body gear (BR/BL): choose DOWN or STOWED at assembly. Do not swing the assembled body gear through the fold with the outboard doors attached: the brake rotors of bogies 2 and 3 strike the open outboard door between −23° and −47° of fold (measured overlap up to 0.29 mm³). This was present in kit-10c; the earlier fold gate did not include the doors.**
  - Each unit has a structural down-stop, a snap detent for down and for stowed, and doors that close when stowed.
  - The 22 tyres are eleven twin-wheel rotors that snap into open journals and spin; no tyre is a loose part.
  - On a table, all 11 tyre pairs touch within 0.05 mm in the digital pose with the treads down. On the stand the aircraft displays at 15° nose-up, gear stowed or extended.
- **Flight deck (N4).** The six charcoal windscreen and side panes share one sill (Z 18.77 mm) and one brow (Z 20.37 mm), separated by white posts 0.50 mm wide in CAD and 0.47–0.64 mm in the sliced G-code. Before N4 the panes were separate patches with a 0.50 mm step between the windscreen sill and the side windows, and the pillar between panes 1 and 2 was 1.28 mm wide. The change is colour only: the outer skin is bit-identical.
- **A380 nose and nose gear.** The nose-gear bay is cut into the belly only; the radome and cheeks keep the original smooth skin.
  - The leg is raked 1.8°, with a round main fitting, a steering collar, a stepped piston (1.00 × 0.54 mm at the wheels since N4) and an open aft torque link that now prints in the sliced leg (N4).
  - Its two 3.49 mm tyres carry R22-style hubs and roll on one axle.
  - As on the real aircraft, the two forward doors stay closed with the gear down. The two aft doors hang open at 69° beside the leg.
- **Wings.** The outer wing is re-lofted from the Airbus front view.
  - **Dihedral:** it rises steadily to the tip, 3.9–7.5° on the lower surface; the previous wing sagged 2.1° between Y55 and Y85 and drooped at the tip.
  - **Tip fence:** 3.80 mm above the chord and 2.50 mm below, 1.52:1 like the real one.
  - **Trailing edge:** 0.48 mm thick and printed to the edge.
  - **Flap-track canoes:** they taper from 1.80 to 1.15 mm wide.
  - **Engraved lines:** seven lines on the upper skin, 0.40 mm wide and 0.35 mm deep: the slat seam, the flap/aileron hinge line and five chordwise breaks. All are open in the sliced toolpaths of both wings.
  - **Outer pylons:** their necks are lengthened to meet the new wing.
- **Removable white stand.** A swan-neck leg on a thin oval base. The keyed peg fits the belly socket with 0.15–0.25 mm sliced clearance per side, measured on 671 deposited witnesses with none tight or loose. With the aircraft on the stand, the body gear clears the stand neck by at least 0.15 mm over its whole fold, but see the body-gear warning above: with the outboard doors attached, the gear must not be swung through the fold.

![Digital clearance check of the body gear's fold against the stand neck only; it is not a door-clearance check. With the outboard doors attached, do not swing the gear through the fold (see the warning above).](views/stand-gear-motion.gif)

*Digital clearance check of the body gear's fold against the stand neck only, not a door-clearance check. With the outboard doors attached, do not swing the body gear through the fold (see the warning above).*

| | |
| --- | --- |
| ![Just after lift-off: gear down on the stand](views/liftoff-ams.png) | ![Low three-quarter view on the table, gear down](views/q34-low-ams.png) |
| ![Side view](views/side-ams.png) | ![Plan view](views/plan-ams.png) |
| ![Flight deck and nose](views/cockpit-ams.png) | ![GP7270 engines with integral fan faces](views/engine-ams.png) |
| ![Wing root and fairing](views/wingroot-ams.png) | ![Fin and tail cone](views/tail-ams.png) |
| ![Body gear](views/gear-body-ams.png) | ![Wing gear](views/gear-wing-ams.png) |
| ![Nose gear down: forward doors closed, aft doors open](views/gear-nose-ams.png) | ![Front view](views/front-ams.png) |
| ![Belly, gear stowed: closed doors](views/belly-stowed-ams.png) | ![Belly, gear down](views/belly-down-ams.png) |

These are Blender renders of the printable geometry in the four print colours, not photographs of a print. Every view also has a neutral-grey version for judging the surface: [side](views/side-grey.png) · [plan](views/plan-grey.png) · [front](views/front-grey.png) · [rear](views/rear-grey.png) · [cockpit](views/cockpit-grey.png) · [cockpit front](views/cockpit-front-grey.png) · [cockpit side](views/cockpit-side-grey.png) · [engine](views/engine-grey.png) · [wing root](views/wingroot-grey.png) · [tail](views/tail-grey.png) · [nose gear](views/gear-nose-grey.png) · [body gear](views/gear-body-grey.png) · [wing gear](views/gear-wing-grey.png) · [belly stowed](views/belly-stowed-grey.png) · [belly down](views/belly-down-grey.png) · [stand](views/stand-grey.png) · [stand side](views/stand-side-grey.png) · [lift-off](views/liftoff-grey.png) · [low three-quarter](views/q34-low-grey.png) · [wing leading edge](views/wing-le-grey.png) · [wing trailing edge](views/wing-te-grey.png) · [wingtip](views/wingtip-grey.png).

**N3 wing, before (left) and after (right).** Each pair is the same camera and scale: N2 kit-09 against kit-10c.

| | |
| --- | --- |
| ![Front: kinked dihedral replaced by a smooth, monotonic one](views/n3/front-grey-before-after.png) | ![Plan, before and after](views/n3/plan-ams-before-after.png) |
| ![Trailing edge: engraved control-surface lines and flap-track canoes](views/n3/wing-te-grey-before-after.png) | ![Leading edge and pylon, before and after](views/n3/wing-le-grey-before-after.png) |
| ![Wingtip fence, before and after](views/n3/wingtip-grey-before-after.png) | ![Outer engine and pylon, before and after](views/n3/engine-grey-before-after.png) |

**N4 flight deck and nose gear, before (left) and after (right).** Each pair is the same camera and scale: N3 kit-10c against kit-11. In the grey renders the cockpit pairs show no visible change (no pixel differs by more than 24 of 255), because the outer skin did not change; at the nose-gear camera 894 pixels change in colour and 654 in grey, so the nose-gear change is small.

| | |
| --- | --- |
| ![Flight deck, three-quarter: six panes on one sill with thin posts](views/n4/cockpit-ams-before-after.png) | ![Flight deck, front](views/n4/cockpit-front-ams-before-after.png) |
| ![Flight deck, side](views/n4/cockpit-side-ams-before-after.png) | ![Nose gear: slimmer piston and open aft torque link](views/n4/gear-nose-ams-before-after.png) |

Grey versions: [cockpit](views/n4/cockpit-grey-before-after.png) · [nose gear](views/n4/gear-nose-grey-before-after.png).

## Print it

**To print, open [AirbusA380.gcode.3mf](AirbusA380.gcode.3mf) in Bambu Studio.** It holds the checked G-code of all seven plates, byte for byte, and no model objects, so Bambu shows each plate as sliced and does not re-slice it. To change settings or parts, open the two projects in `editable-3mf/` instead. Every plate in them is arranged and sliced, and each object already has its AMS slot and settings; Bambu applies support settings per project, so the gear has its own project. Bambu Studio re-slices a project when you open it, and the body plate does not always re-slice identically (see Reproducibility below).

| AMS slot | Colour | Used for |
| --- | --- | --- |
| 1 | Warm white `#F3F1E9` | body, nacelles, stand, gear brackets and doors |
| 2 | Charcoal `#383C42` | windows, flight deck, titles, fan faces, tyre rotors |
| 3 | Alloy grey `#A9ADB2` | wings, stabilizers, spars, inlet lips, gear legs |
| 4 | Red `#CF263B` | fin |

Settings: Bambu PLA Basic, 0.4 mm nozzle, Textured PEI plate, 0.20 mm first layer, then 0.12 mm layers.

| Project | Plate | Parts | Time | PLA incl. purge | Colour changes |
| --- | --- | --- | ---: | ---: | ---: |
| [AirbusA380-P2S.3mf](editable-3mf/AirbusA380-P2S.3mf) | P1 body | one-piece fuselage with tree supports | 9:40:41 | 137.94 g | 193 |
| | P2 flying surfaces | wings, stabilizers, forward/aft/tail spars | 1:56:13 | 16.76 g | 0 |
| | P3 powerplants | four GP7270 engines with pylons | 3:55:38 | 53.58 g | 112 |
| | P6 rotors | eleven twin-wheel rotors (22 tyres) | 0:12:17 | 0.30 g | 0 |
| | P7 stand | stand | 0:46:17 | 12.28 g | 0 |
| [AirbusA380-gear-P2S.3mf](editable-3mf/AirbusA380-gear-P2S.3mf) | P4 white gear | four nose doors, body brackets and doors, wing doors | 0:15:39 | 0.67 g | 0 |
| | P5 gear legs | five legs | 0:14:42 | 0.44 g | 0 |
| **Total** | | 41 printed parts | **17:01:27** | **221.97 g** | |

SHA-256: `AirbusA380.gcode.3mf` `1145c5dfd531978848e39fe6e93612bb53f989ca2f0052afc6ee5d4a192027a6`; `AirbusA380-P2S.3mf` `8a7e65acd91e7cd39375fd577d1ccade1aa6a869709e4ba69fb6acd929826c8e`; `AirbusA380-gear-P2S.3mf` `79f34bbb97072b56942215024d350cda7a47ab634bd25ba01f13c20eb60f7362`; `AirbusA380.blend` `920a2d2eb5fed1e434a6699ff39d8acd754a81062adc9446ce0a79e89a97040f`.

**Supports on the body.** On the body, separate the shared aft support footing first, then pull the well supports straight down. The chin supports drop straight down. Remove the socket supports along the 15° key axis before you fit the stand. In the nose-gear bay, five 0.8 mm white pins carry the bay's lowest points on the tree supports, two pairs in the bay and one under the chin; snip them off flush. They are support-anchored sacrificial pins, not grown from the body; physical snip access is unverified. The gear plates use small snug supports; take them out of the open slots. Each aft nose door has one 0.8 mm snip pin at its tip.

**Engines.** Each inlet has a 0.8 mm white pin from the bed to the flattened spinner tip, so that the spinner does not start in mid-air. Snip it off flush after printing. A white tube hidden inside each nacelle carries the core cowl down to the fan.

## Assembly and gear operation

1. **Airframe.** Slide the forward and aft spars through the body's wing-root sockets and push each wing on. The tail spar carries the stabilizers. Glue the engine pylons to their wing positions. Do not glue any gear journal, detent or door hinge.
2. **Body gear (BR/BL).** Glue the bracket into its well, on its faces away from the moving parts. Snap the leg into the bracket from below, snap the three rotors into the open journals, then snap the inboard and outboard doors' integral pins into their hinge seats. **Body gear (BR/BL): choose DOWN or STOWED at assembly. Do not swing the assembled body gear through the fold with the outboard doors attached: the brake rotors of bogies 2 and 3 strike the open outboard door between −23° and −47° of fold (measured overlap up to 0.29 mm³). This was present in kit-10c; the earlier fold gate did not include the doors.**
3. **Wing gear (WR/WL).** Snap the leg into the wing underside, snap its two rotors in, and snap the well door into its hinge.
4. **Nose gear.** Snap the leg's pivot pins into the sockets in the nose bay, then snap the twin-wheel rotor into the leg's journal. Snap the two forward doors' end pins into their sockets so that they hinge outward, then snap the two aft doors onto their bearings.
5. **Retract.** Lift the aircraft off the table. The body gear stays as chosen at assembly (see step 2); do not swing it through the fold with its outboard doors attached. **If the body gear is down, keep the wing gear down too:** with the body gear down, the folding wing gear touches it at −23.7° (measured, 0.000 mm). If the body gear is stowed, open the wing-well door to about 70°, fold the wing gear and close the door. For the nose, swing the forward doors open, fold the leg forward until it clicks into its stowed detent, close the forward doors (they click shut) and close the aft doors. Each leg clicks into its stowed detent and the doors close over the bays.
6. **Deploy** in reverse:
   - Nose: open the forward doors, swing the leg down to its stop and close the forward doors; the aft doors hang open beside the leg.
   - Wing gear: open its door, swing the leg down to the stop and close the door.
   - Body gear: as chosen at assembly (step 2).
   
   Each leg seats against its down-stop and clicks into the down detent; the table load presses it into the stop.
7. **Stand.** Lower the aircraft onto the peg along the 15° key axis, with the gear stowed or extended.

## What was checked

| Check | Result |
| --- | --- |
| Starts in mid-air, all 7 plates (strict G-code parser) | 0 isolated starts; every part one connected deposited body. The largest gear support graze is 0.011 mm² (P4 layer 15). |
| Body | 238/238 window centres. Title counters stay open. The four colour regions overlap by 4.8 × 10⁻⁸ mm³ at most. |
| Flight deck (N4) | In CAD: one sill (step 0.01 mm), brow Z 20.36–20.37 mm, posts 0.479–0.514 mm. In the packed P1 G-code, over the 13 cockpit layers, each post's exposed white run is 0.465–0.631 mm (≥ 0.45 mm required, edge allowance 0.010 mm). All six panes are present on every layer, with no charcoal bridge across a post. |
| Nose leg (N4) | Piston 1.000 × 0.540 mm at the wheels (was 1.197 mm). The aft torque link's apex reaches X 15.24 mm and it prints: 23 deposited courses with no break or isolated start, minimum section 0.524 mm, an opening of up to 0.454 mm (≥ 0.40 required) and 0.0015 mm² of support contact. The tyres still roll past the leg with 0.160 mm. The fold clears the body by 0.180 mm after 0.15 mm trunnion play. Everything above Z 4.60 mm (pivot pins, detent, door contacts) is unchanged. |
| Nose skin | The radome and cheeks keep the uncut skin: 58,342 samples deviate by at most 0.076 mm (none over 0.10 mm), against 19,034 over 0.10 mm on the previous nose. The nose-gear opening is belly-only, at X 2.94–14.60 mm and \|Y\| ≤ 3.11 mm. The body mesh exports with 0 self-crossings, bowties or zero-area faces in all four colour volumes. |
| Gear fold sweeps, including the rotors' ±0.20 mm axial play | Minimum clearance: body 0.192 mm (body gear folded first). **These body-gear sweeps did not include the body gear's outboard doors (found in N4).** With the doors at their open stop, the rotors of bogies 2 and 3 cut the door between −23° and −47° on both hands: rotor 3 up to 0.2945 mm³ at −29.5°, rotor 2 up to 0.0026 mm³ at −45°. Hence the body-gear warning above. In N4 a relief on the door's inner face cleared the rotors by 0.152 mm on both hands, but it left only 0.194 mm of door wall at the stop lug against 0.45 mm required, so it was not shipped. A larger door stop angle is not possible: the lug already touches the hull at 90°. Wing: 0.149 mm sampled between the wing leg and the wing at −78.75° in the full assembled pose, with a lower bound of 0.129 mm over the whole fold. Both values are inherited unchanged from N2 and are the lead's non-regression exception to the 0.15 mm target. The 0.158 mm published with N2 is a separate leg-and-host check, not this pose. Folding the wing gear with the body gear down fails (0.000 mm at −23.7°), as required, so the wing gear folds only with the body gear stowed. Nose: the tyres roll past the leg with 0.160 mm, including ±0.15 mm axial float. The forward doors open at 62° and the aft doors at 69.2° clear the whole nose-gear sweep by 0.302 / 0.304 mm (0.152 / 0.154 mm after 0.15 mm hinge play). Closed, they clear the stowed gear by 1.637 / 0.817 mm. With the gear down, the aft doors clear it by 0.460 mm. |
| Wing (N3) | Dihedral 3.87–7.48° (lower surface) and 2.73–6.24° (mid-plane), rising steadily; Y ≤ 20 byte-identical to N2. Fence 3.80 / 2.50 mm. Trailing edge 0.484–0.486 mm, with 99.5 % of 419 layers depositing within 0.10 mm of it. Canoe tips deposit ≥ 0.45 mm. The seven engraved lines are open on 100 % of their routes in the packed P2 G-code of **both** wings: ≥ 0.30 mm clear and ≥ 0.25 mm deep, with ≥ 0.75 mm core underneath. Only the five true crossings are exempt from the 0.50 mm width cap. 0 isolated starts on both wings. |
| Pylons (N3) | The outer necks are lengthened 1.89 mm, with a straight 18.1° leading edge (max kink 0.02°) and a 46.7° upper trailing edge. The cowl is unchanged; the inner pylons are unchanged. Pylon-to-wing engagement 0.228–0.885 mm; socket clearance 0.180–0.415 mm; skin over the pylon ≥ 0.542 mm. |
| Locks | Each down-stop takes the table load, with the load moment pressing the leg into it. The wing-gear detent holds 3.28× the static load; detent strain is ≤ 2 %. |
| Stowed belly | No gear part outside the outer skin: wing leg ≥ 0.065 mm inside, body-door hinge rod flush (0.000 mm); the closed nose doors stand at most 0.046 (forward) / 0.060 mm (aft) proud. Looking up through the body and wing wells with the gear stowed, no opening other than a designed seam exceeds 0.150 mm. The seams read as panel lines: 0.20 mm between the closed body- and wing-gear doors, 0.18 mm along the wing-leg slots. Around the nose doors they are 0.16 mm on the centreline, 0.14 mm at the front and 0.12 mm at the aft end. The two hinge lines are 0.739 mm (forward doors) and 0.733 mm (aft doors); as printed, the forward one reaches 1.12 mm locally on one layer (see Compromises). The wing underside keeps a blind recess, and the nose has a small chin gap (see Compromises). Openings are compared with their caps at 0.001 mm; the survey rays are 0.010 mm apart. |
| Table stance | 11 tyre pairs within 0.05 mm of the table plane in the tread-down digital pose; the largest gap is the nose pair at 0.004 mm. Pitch 0.00°, roll 0°. The centre of gravity is 13.61 mm inside the contact polygon. The nose tyres carry a 0.10 mm print flat: if it happens to face down, the nose pair sits 0.104 mm above the table and the aircraft rests on its ten main pairs, with the centre of gravity 0.92 mm inside them. The lowest engine is 2.76 mm above the table. |
| Stand, gear down / stowed | 0.421 / 1.71 mm minimum clearance. With ±0.174 mm peg play and the inboard doors at −85…−95°: ≥ 0.170 mm. |
| Body gear moving on the stand | Folding and unfolding the body gear with the aircraft on the stand, over the whole arc with ±0.174 mm peg play and the inboard doors hanging at −85…−95°: ≥ 0.153 mm to the stand everywhere (0.170 mm at the sampled hang limits). Every other rear part clears it by ≥ 0.626 mm. This is a stand check only; the outboard doors are covered by the body-gear warning above. |
| Stand peg | 0.15–0.25 mm per side on 671 deposited witnesses; roof clearance 0.011 mm. |
| Reproducibility | Print from `AirbusA380.gcode.3mf` (see the SHA-256 above): its seven plates are byte-identical to the checked plates, and its P1 G-code passes the strict deposit comparison against the gated body slice (worst layer 0.018 mm², paths within 0.0213 mm, 515 layers, no waivers). Re-slicing the editable project moves one 0.10 mm bead end by 0.025 mm at layer 50 (belly fairing): 0.0247 mm against the 0.020 mm repeatability limit, in the unchanged `Fuselage-3`. That is below printer resolution, but the body plate is not byte-reproducible, so the kit record keeps this as a FAIL (`kit.json`, `pass_ = false`) and the lead accepted it with this disclosure. Any future re-slice difference over 0.025 mm, or any change in bead count, time or grams, is a hard fail. With Bambu Studio 02.09.01.70 the same happened in N3 (layer 14, 0.26 mm², +5 beads, in one of four runs; one run failed to export with `T65535`). The other plates re-slice identically. |
| Cost | 17:01:27 / 221.97 g against the 20:45 / 271 g caps (3:43:33 / 49.03 g to spare). N4 saves 5:55 and 1.90 g on P1 (cockpit glazing) and adds 4 s on P5 (nose leg). In N3 the wings added 10:58 and 0.75 g on P2, and the reshaped outer pylons saved 3:09 and 0.69 g on P3. |

Every gate has a negative control that fails as it should, for example:
- the pre-fix engine (spinner start) and wing (trailing-edge start);
- a tyre pushed onto the stand neck (6.55 mm³);
- the unrelieved stand neck (0.000 mm), and the previous stand with the body gear folding on it (0.000 mm);
- the old body-door rod (0.296 mm proud) and wing leg (0.003 mm proud);
- a filled journal;
- the previous nose skin (19,034 samples off by more than 0.10 mm);
- the previous nose leg, whose wheel block reaches 0.135 mm outside the tyre and whose piston clears the tyres by only 0.041 mm with ±0.15 mm float;
- nose doors opened only to 45° (−0.252 mm, into the gear sweep);
- the N2 wing (dihedral −11.93…6.79°, fence ratio 0.87, trailing edge 0 % deposited), a filled hinge groove, a 0.70 mm trench, a trench on the non-branch flank of a crossing, and the kit-10b left hinge (0.210 mm);
- the kit-10b gooseneck pylon (13.5° kink, 80.6° trailing edge);
- in the sliced print file: one flipped byte in plate 1;
- in the projects' deposit comparison: a deleted bead, a bead at half width, a bead on the wrong tool, the layer-41 outer walls moved 0.03 mm, and a support bead moved 0.2 mm;
- the N4 cockpit gate (C-G2): deleted, buried, clipped and widened posts, a 0.060 mm edge void, 0.020 mm interior and edge voids, and a 0.020 mm strip and a 0.014 mm slot cut through a post edge;
- the N4 nose leg: the published leg (link opening 0.336 mm), a 0.30 mm link (11 of 23 courses break) and the missing link;
- the N4 door relief: the published door (0.2945 mm³ into the rotors), a relief on the right door only, tested on the left, and a relief 0.10 mm too shallow.

The numbers are in [data/](data/): `kit.json`, `wing.json` (N3 wing gates), `stance.json`, `stand-clearance.json`, `stand-motion.json` (body gear moving on the stand), `stand-peg-fit.json`, `engines.json` and the `gear-gates-*.json` files. N4 adds `n4-cockpit-cg2.json` (deposited cockpit posts on the packed P1), `n4-nose-link.json` and `n4-nose-gates.json` (nose leg v7) and `n4-body-door-fold.json` (the measured rotor-door overlap of the shipped body-gear door).

## Compromises and remaining differences

- **Nose gear and doors.** These are the lead's accepted N2 and N4 compromises.
  - **Chin gap.** With the forward doors closed, a gap 0.54 mm tall opens in front of them under the chin, at X 2.90–3.60 mm. From the side it shows daylight over 0.18–0.42 mm², depending on the band of sight lines measured (0.42 mm² is the larger band). A 0.56 mm slit also opens where the forward and aft doors meet, at X 9.60 mm. Closing both needs a new nose-bay cut and body print, so it is the next candidate.
  - **Aft doors.** The doors open at 69° beside the leg reach \|Y\| 2.288 mm below the skin (2.365 mm overall), 0.038–0.115 mm past the 2.25 mm envelope. They hang 0.55–0.71 mm below the belly; the real doors hang about 1.9–2.1 mm at this scale. Trimming them would widen the hinge seam past 0.75 mm, and a smaller opening angle would bring them too close to the leg's sweep.
  - **Hinge lines.** The two door hinge lines read as 0.739 and 0.733 mm seams. Along the forward hinges the skin edge thins to 0.064 mm. On two layers the slicer drops a short piece of that edge, 0.20 mm at X 4.90 mm (layer 45) and 0.38 mm at X 4.43 mm (layer 48), so the printed hinge seam reaches up to 0.739 + 0.38 = 1.12 mm locally, on one layer over a 0.2 mm band. The door hinge pins, webs and bores are not affected: on the body pin/web and the aft door's bore (c3h CAD) the walls are at least 0.448 mm over at least 274°.
  - **Wheels.** The nose tyres are full scale (3.49 mm, 1.20 mm wide), but their centres sit 2.06 mm apart instead of 2.887 mm (−29 %), leaving an inner gap of 0.860 mm against 1.636 mm. Wider spacing does not fit the published nose bay: at 2.50 mm the tyre hits the open forward door by 0.064 mm, and at 2.887 mm the stowed tyre lies outside the door hinge line. The piston between the wheels is 1.00 × 0.54 mm instead of Ø0.80 mm, because the 0.86 mm gap limits its width. The hubs are charcoal: a white hub would add 20–35 colour swaps on a 3.5 mm part.
  - **Not delivered in N4:** a steering bar (its stowed pocket needs 0.655 mm of the body's bay roof, over the 0.50 mm allowed), a brace (it needs a 1.07 mm relief), a lower axle boss (the slicer drops layer 86) and a deeper aft door (its outline is the body's bay cut). Each needs a change to the one-piece body, so they go to the next gear round.
  - **Wheel block.** The leg's wheel block is 2.50 mm long, not the ruled 2.10 mm, because at 2.10 mm the slicer drops the fork walls beside the axle bore. It is trimmed to stay at least 0.15 mm inside the tyre outline.
  - **Stance.** The nose tyres carry a 0.10 mm print flat. The stance above is the tread-down digital pose; with the flat down, the nose pair stands 0.104 mm clear and the aircraft rests on its main gear.
  - The nose bay is open with the gear down, behind the open aft doors.
- **Body gear gear-down.** The inboard body-gear doors cannot close past the extended leg, so they hang below the belly.
- **Body gear fold with the outboard doors (found in N4, present since kit-10c).** The rotors of bogies 2 and 3 strike the open outboard door between −23° and −47° of fold, so the body gear is set DOWN or STOWED at assembly and not swung by hand (see the warning above). The N4 fix, an inner relief in the door, cleared the rotors but would leave 0.194 mm of wall at the door's stop lug against 0.45 mm, and a larger stop angle hits the hull. The next step is to reshape or move the stop lug out of the rotors' path, in the next gear round.
- **No take-off bogie tilt (asked in N3 and N4; not delivered).** All four main bogies ship fixed level, so all axles stand on the table. None of them takes the just-after-lift-off attitude (real A380: wing bogies about 18–20°, body bogies about 13.5°), and none moves to level when the aircraft is set on the table. Five designs were built and measured, and all failed:
  - **N3, body bogies: two-click beam.** It passed its own gates on the sliced parts, but in the gear-down pose its pivot head overlaps the fuselage by 1.75 mm³, within 0.114 mm of the outer skin. Trimming the head, re-routing the link, or pocketing the bay (which kept a 0.45 mm wall) left either the clash or a lost click.
  - **N3, wing bogies.** A stop can sit at most about 4.3–4.5 mm from the pitch pivot inside the tyre outline. With a printed pivot play of 0.15–0.20 mm, that gives ±1.9–2.6° of slop against ±1.5°. The stowed bay also allows only about 0.009 mm of upward shift (N4 stow bound 0.102 mm against 0.15 mm), so the wing bogies stayed level in N4 by ruling.
  - **N4, body bogies: a free pivot behind the bogie's centre of gravity with one take-off stop**, so that gravity holds the take-off pitch and the table levels the bogie. Three variants failed the fold through the bay:
    - A1, an inboard-door relief and a rear-down limit at 3°: 0.104 mm clearance at +2° pitch, only 0.047 mm after printed play, against 0.15 mm required;
    - A2, the beam resting on its limit: the body is hit at the deepest seat, −12.4°;
    - A3, a finger limit on the stop rod: the printed pin has up to 0.294 mm of play into the bay mouth, and with that play the truck reaches the body at about −64.7° of fold (0.004 mm clearance, −0.123 mm after play). No seat angle from −10° to −1° passes.
  - **Smallest next step:** a lower-play pitch bearing, or a relief in the body's gear bay with a new body print. Either one is a new design round, together with the gear-size fixes below.
- **Wing (deferred).**
  - The inboard and mid-span wing is still too thick: the upper skin is up to 1.29 mm above the Airbus section at Y55 and 1.13 mm at Y70.7. The new trailing edge adds about 0.25 mm of that. Washout is not modelled.
  - There is no wing-gear door outline on the wing, no root-fairing line and no spoiler dividers.
  - Where two engraved lines cross, the groove opens up to 1.295 mm along the crossing for about three layers. This is the true junction, not a widened line.
- **Wing-gear wells, gear up.** Beside each stowed wing leg, a blind recess stays open in the wing underside. It is the part of the fold slot outboard of the leg: X 91.2–93.5 mm, |Y| 12.0–16.7 mm, mouth Ø2.09 mm, about 2.6 mm deep and closed above. It does not open into the airframe. Filling it would need a leg-carried fill and a deeper wing slot (new wing and leg prints) for a change seen only from directly below.
- **Gear shapes.** The body and wing trucks read boxy in close-up. The wing-gear strut is a flat 1.90 × 0.81 mm blade with a 1.24 mm kink, not a round strut of about 1.24 mm; the body-gear strut stands 1.68 mm forward of its Airbus station. Both are in the size table below.
- **Engines and tail.** The GP7270 nacelles are 1.49 mm too long, and there is a 16.5° crease in the tail cone.
- **Nose surface (deferred).** The crown above the flight deck rises up to 0.28 mm with slope breaks of 9.6°, and soft dents under the windshield brow go 0.4 mm deep; they show in the grey close-ups.
- **Flight deck (N4).** The outer sill of pane 1 sits at \|Y\| 3.71 mm against 2.85 mm on the aircraft (+0.86 mm), so in the front view the post between panes 1 and 2 bows 0.284 mm and leans 44.4°. Straightening it needs a new body cut and body print, and it is the first item for the next cockpit round. The brow of pane 3 ends at X 9.80 mm against 9.70 mm (accepted). The charcoal glazing is 24.9 mm³ against 8.8 mm³ before, because the panes go 0.9 mm deep into the skin; it is hidden and still saves time and filament.
- **Print aids.**
  - Engines: a hidden white core tube, a 0.6 mm flat on each spinner tip, and the snip-off pin.
  - Body-gear inboard-door hinge rods: flattened flush underneath (bearing arc 208°).
  - Stand neck: relieved locally where the inboard doors hang.
  - Nose bay: five 0.8 mm snip pins standing on the tree supports carry the bay's lowest points: support-anchored sacrificial pins; physical snip access unverified. Four deposit 0.458 mm² on their first layer, the fifth 0.128 mm² (layer 42). The forward nose doors print standing on their front faces, and each aft door has a 0.8 mm pin at its tip. The aft doors' bearings sit on pins and webs whose walls are at least 0.448 mm thick.
  - Outboard flap-track canoe: a 0.30 mm ramp under it. The canoe tails print as shallow (~5°) overhangs.

### Gear sizes against the Airbus data (N4)

The lead's final size table: model against the Airbus A380 Aircraft Characteristics (AC) at 1:363.65 (2.7499 mm per metre), in mm. **A** accept (within 0.10 mm or 3 %), **D** disclosed here, **L** fix later: it needs the body bay, the fold trunnion or the body print changed, so it goes to the next gear round together with the take-off bogies.

| Gear | Item | Model | AC at scale | Δ | Verdict |
|---|---|---|---|---|---|
| Nose | tyre OD × width | 3.392 (flat) / 3.492 nominal × 1.200 | 3.492 × 1.251 | 0 / −0.051 | A |
| Nose | wheel centre spacing | 2.060 | 2.887 | **−0.827 (−29 %)** | D → L (needs a wider bay hinge line; 2.50 failed by −0.064) |
| Nose | inner tyre gap | 0.860 | 1.636 | −0.776 | D (follows from the spacing) |
| Nose | axle station X | 13.670 | 13.667 | +0.003 | A |
| Nose | leg, belly → axle | 5.24–5.75 | 5.68–6.12 (photo) | −0.2 to −0.44 | A (inside the photo uncertainty ±0.25…0.4) |
| Nose | upper strut | 1.12 × 1.12 | ≈ 0.91 | +0.21 | A (strength floor) |
| Nose | piston (Z 3.0) | 1.00 × 0.54 + open link | Ø 0.80 + open link | X +0.20 / Y −0.26 | D |
| Nose | axle-boss bottom | 0.585 | 1.100 | −0.515 | D → L (layer 86 dropped) |
| Nose | steering bar / brace | absent | bar; brace present | — | D → L (pocket 0.655 > 0.50; brace 1.07) |
| Nose | aft door drop | 0.81 | 1.44 | −0.63 | D → L (capped by the bay half-width 2.285) |
| Body (BL/BR) | tyre OD × width | 3.850 × 1.457 | 3.850 × 1.457 | 0 | A |
| Body | axle pitch | 4.673 | 4.675 | −0.002 | A |
| Body | bogie length, tyre to tyre | 13.196 | 13.200 | −0.004 | A |
| Body | wheel centre spacing F/M/R | 3.957 / 4.012 / 3.957 | 4.207 / 4.262 / 4.207 | −0.250 | D (the inner gap reads 0.25–0.50 narrow) |
| Body | leg, fairing keel → axle | 2.63 | 2.64 | −0.01 | A |
| Body | strut section (Z 5.5) | 1.30 × 1.40 | ≈ 1.20 | +0.15 | A |
| Body | **strut station X** | **100.00** | **101.68** (AC p. 129) | **−1.68** (1.43 forward of the middle axle) | **D → L**: the strut is the fold trunnion; moving it is a bay and trunnion change |
| Body | strut Y offset from the bogie centreline | +0.35 outboard | 0 | +0.35 | D → L (same round) |
| Wing (WL/WR) | tyre OD × width | 3.850 × 1.457 | 3.850 × 1.457 | 0 | A |
| Wing | axle pitch | 4.675 | 4.675 | 0 | A |
| Wing | bogie length | 8.525 | 8.525 | 0 | A |
| Wing | wheel centre spacing | 3.462 | 3.712 | −0.250 | D |
| Wing | leg, wing underside → axle | 7.88 | 7.7–8.0 | ±0.15 | A |
| Wing | strut station X | 92.33 | 92.33 | 0 | A |
| Wing | **strut section (Z 4.5–6.0)** | **1.90 × 0.81 blade** | ≈ 1.24 × 1.24 | +0.66 / −0.43 | **D → L**: a new wing leg, re-slice and wing-gear fold gate |
| All mains | hub contrast | black | silver Ø 1.95–2.00 | — | D (20–35 colour swaps) |
| Layout | wheelbase nose → wing gear | 78.658 | 78.661 | −0.003 | A |
| Layout | wheelbase nose → body gear | 87.757 | 87.670 | +0.087 | A |
| Layout | track BL ↔ BR | 14.476 | 14.475 | +0.001 | A |
| Layout | track WL ↔ WR | 34.252 | 34.253 | −0.001 | A |
| Layout | outer track WL ↔ WR, tyre to tyre | 39.172 | 39.422 | −0.250 | D (follows from the spacing) |
| Layout | belly height at the body gear | 4.559 | 4.565 | −0.006 | A |
| Layout | belly height, forward fuselage (X 30) | 5.977 | 6.435 | −0.458 | D (frozen body shape) |

**In short:**
- Sizes are right: every tyre, axle pitch, bogie length, wheelbase, track and gear height is within 0.10 mm.
- Wrong at scale:
  1. nose wheel spacing, −0.83 mm (the most visible);
  2. body-gear strut 1.68 mm forward of its Airbus station;
  3. wing-gear strut a flat 1.90 × 0.81 mm blade instead of a round strut of about 1.24 mm;
  4. main wheel spacing −0.25 mm;
  5. no hubs.
- Items 1–3 are the named scope of the next gear round, together with the take-off bogies, because all three need the bay, trunnion or leg changed together.

## Not checked (needs a physical print)

- Rotors breaking free of their journals and spinning freely.
- Hand force, feel and repeatability of the detents; resistance to collapse under a hand load.
- Snap-in of the legs, rotors and door hinges, and the doors' swing; the nose doors' detents.
- Support removal from the one-piece body (nose, wells, socket) and the finish it leaves; snipping the engine pins, and access to snip the nose-bay pins.
- Wing-key and peg fits, stand flex and balance.

## References

| Reference | Use |
| --- | --- |
| [Airbus A380 Aircraft Characteristics](https://mediaassets.airbus.com/pm_38_947_947448-2ahmdopq8d.pdf?fileName=airbus-commercial-aircraft-ac-a380-dec-2026.pdf) | General arrangement, stations, gear and ground configuration |
| [Airframe record](https://www.jetphotos.com/info/A380-011) and [delivery photograph](https://www.jetphotos.com/photo/6311767) | Airframe identity, engine variant and delivery-era appearance (not the livery) |
| [Approach photograph](https://commons.wikimedia.org/wiki/File:Airbus_A380-861,_Emirates_JP7279278.jpg) | Unloaded gear and leg profile (not redistributed) |

Scale: the 72.73 m overall length gives 1:363.65 at 200 mm, a 219.30 mm span and a 19.63 mm fuselage width. The [source dimensions](data/reference.json) and the [gear reference](data/gear_reference.json) index the drawing pages.

## Files and rebuild

- `AirbusA380.gcode.3mf` is the sliced print file: the seven checked plates, no model objects.
- `editable-3mf/AirbusA380-P2S.3mf` and `editable-3mf/AirbusA380-gear-P2S.3mf` are the editable sliced projects (Bambu re-slices them on open).
- `AirbusA380.blend` is the inspection scene: gear down and stowed, stand, grey and print-colour materials.
- `stl/` holds every printed part. The suffix is the AMS slot, so the body is `Fuselage-1…4` and each engine is `GP7270-*-1…3`.
- `views/` holds the renders.
- `data/` holds the measurements.
- `scripts/` holds the release chain (Python 3.12 with `manifold3d`, `trimesh`, `shapely`, `scipy`; Bambu Studio CLI; Blender 5.2):

```sh
S=AirbusA380/scripts
python $S/c3_gear_nose.py n2build NOSE                   # nose leg and rotor, parts.json
python $S/c3_gear_nose.py n2a DOORS fwd                  # forward nose doors (aft: n2a DOORS aft)
python $S/c3_gear_nose.py n2cut CUT DOORS NOSE           # belly-only nose-bay cutter and its gates
python $S/c3_gear_nose.py n2dg GATES DOORS NOSE          # door sweeps against the whole gear sweep
python $S/c3_gear_nose.py n2slice NOSE n2                # sliced leg check
python $S/c3_detail.py ROOT SOURCE fair-08n ... --one-piece --n2-nose --gear-cuts CUT/n2-bay-cutter.npz ...   # body and colour volumes
python $S/c3_audit.py nose-skin ROOT fair-08n BASE                               # uncut radome and cheeks vs BASE
python $S/c3_slice.py one-piece ROOT/fair-08n ROOT/fair-08n/body-plate          # supported body plate
python $S/c3_audit.py one-piece ROOT fair-08n body-plate                         # windows, titles, starts
python $S/c3_engines.py ROOT                                                     # engine print aids (published engines-10)
python $S/c3_stand.py build ROOT fair-08n roof-stand-05 relief.npz               # stand with neck relief
python $S/c3_stand.py fit ROOT fair-08n roof-stand-05                            # sliced peg fit
python $S/c3_gear_wing.py n3-wing-cad ROOT/n3/step4-wing/run2 w1                 # N3 wing skin W01-W06, gear cutters re-applied
python $S/c3_gear_wing.py n3-wing-cad ROOT/n3/step4-wing/ctrl-paths c-paths ROOT/n3/step4-wing/run2   # path-gate control wing, same routes
python $S/c3_engines.py p3-neck ROOT/n3/step4-wing/run2 ROOT/n3/step4-wing/engines-n3b               # pylon necks stretched to the N3 wing
python $S/c3_gear_wing.py n3-wing-sockets ROOT/n3/step4-wing/run3b ROOT/n3/step4-wing/run2 ROOT/n3/step4-wing/engines-n3b
python $S/c3_gear_wing.py n3-hinge-local ROOT/n3/step4-wing/run3b ROOT/n3/step6-c01/run4             # local hinge trough |Y| 93.6-95.1
python $S/c3_engines.py p3-neck-c ROOT/n3/step4-wing/run2 ROOT/n3/step6-c01/engines-n3c3             # outer neck: straight LE from X 90, TE 45-52 deg
python $S/c3_gear_wing.py n3-wing-sockets ROOT/n3/step6-c01/run5 ROOT/n3/step6-c01/run4 ROOT/n3/step6-c01/engines-n3c3   # sockets re-cut
python $S/c3_gear_wing.py n3-wing-cadgates ROOT/n3/step6-c01/run5                                     # W01-W06 CAD gates and controls
python $S/c3_gear_wing.py n3-wing-slice ROOT/n3/step6-c01/run5 n3                                     # single-wing slice and cost
python $S/c3_gear_wing.py n3-wing-paths ROOT/n3/step6-c01/run5 ROOT/n3/step4-wing/ctrl-paths          # wing G-code path gates
python $S/c3_gear_pose.py ROOT ROOT/fair-08n ROOT/pose-12c                       # stance, stand clearance, gear moving on the stand
python $S/c3_gear_pose.py n3-fold ROOT ROOT/pose-12c                             # gear fold sweeps against the N3 wing and body
python $S/c3_kit.py ROOT ROOT/fair-08n/body-plate ROOT/kit-10c ROOT/kit-10b                           # both projects, gates, P1 strict, reproducibility
python $S/c3_gear_wing.py n3-packed-w03 ROOT/kit-10c/AirbusA380-P2S/reopened.3mf ROOT/n3/step6-c01/run5 ROOT/n3/step6-c01/packed-w03-chord   # grooves on both packed wings
python $S/c3_sliced.py ROOT/kit-10c/AirbusA380-P2S/reopened.3mf AirbusA380/editable-3mf/AirbusA380-gear-P2S.3mf AirbusA380/AirbusA380.gcode.3mf   # sliced print file
blender -b --factory-startup -P $S/c3_gear_scene.py -- ROOT/pose-12c ROOT/roof-stand-05 ROOT/scene-13c
python $S/c3_motion_gif.py ROOT/scene-13c AirbusA380/views/stand-gear-motion.gif   # body gear moving on the stand
# N4 (kit-11): cockpit glazing and nose leg v7. The scripts in n4/ import the release chain from scripts/.
N2_BLK_HX=1.25 N2_BLK_DISC=1.60 python $S/n4/n4nose.py v7 pist,link        # nose leg v7: piston 1.00 x 0.54 and open aft torque link
python $S/c3_gear_nose.py n2slice ROOT/n4/N/n4-v7 n2 && python $S/n4/ng2.py ROOT/n4/N/n4-v7 v7   # sliced leg, N-G2 link gates
python $S/n4/run_recolour.py ROOT/fair-08n ROOT/fair-09 '{"walls":"normal"}'  # six cockpit panes on one sill (c3_detail.recolour_cockpit)
python $S/n4/cg1.py ROOT/fair-09 ROOT/fair-08n --controls                     # C-G1 CAD gate
python $S/c3_slice.py one-piece ROOT/fair-09 ROOT/fair-09/body-plate          # P1 body plate
python $S/n4/cg2.py ROOT/fair-09 --controls                                   # C-G2 deposited-post gate (0.010 mm edge allowance)
python $S/c3_kit.py ROOT ROOT/fair-09/body-plate ROOT/kit-11 ROOT/kit-10c       # both projects, gates, P1 strict, reproducibility
python $S/c3_gear_pose.py ROOT ROOT/fair-09 ROOT/pose-13 && python $S/c3_gear_pose.py n3-fold ROOT ROOT/pose-13
blender -b --factory-startup -P $S/c3_gear_scene.py -- ROOT/pose-13 ROOT/roof-stand-05 ROOT/scene-14
python $S/n4/compare_pairs.py ROOT/n4/scene-13c-n4cams ROOT/scene-14 ROOT/scene-14/compare   # before/after pairs
python $S/c3_sliced.py ROOT/kit-11/AirbusA380-P2S/reopened.3mf ROOT/kit-11/AirbusA380-gear-P2S/reopened.3mf AirbusA380/AirbusA380.gcode.3mf
python $S/c3_sliced_check.py ROOT/kit-11/AirbusA380-P2S/reopened.3mf ROOT/kit-11/AirbusA380-gear-P2S/reopened.3mf AirbusA380/AirbusA380.gcode.3mf   # byte gate
python $S/n4/f3gate.py ROOT CTL-published AirbusA380/stl/BR-door_outboard-1.stl AirbusA380/stl/BR-door_outboard-1.stl   # body gear vs open outboard doors, both hands: FAILS on the shipped door (0.2945 mm3)
```

The scripts read their frozen source meshes and the gear builders' outputs from a working folder (`ROOT`). That folder is not redistributed, so the published STLs and 3MFs are the release artifacts. The optional last argument of `c3_kit.py` names an earlier kit. A project whose part files, slots and settings are all byte-identical to that kit's is carried forward without re-slicing. kit-10c re-sliced the airframe project, because the wings and outer pylons changed, and carried the gear project forward from kit-09. Bambu Studio's P1 re-slice is not byte-repeatable, so the shipped `AirbusA380-P2S.3mf` is the gated slice; a fresh re-slice is checked against it by the strict P1 deposit gate, not by its SHA. `C3_KIT_RESUME=<earlier kit run>` reuses a verified slice and re-runs every gate on it. The body bogies use the published level legs; `C3_BR_V3=1` rebuilds the rejected two-click beam for evidence only, and `c3_gear_main.py n4-r <out> <variant>` rebuilds the rejected N4 free-pivot variants for evidence only. kit-11 re-sliced both projects (the body and the nose leg changed). `c3_gear_wing.py` reads ROOT from its `R` constant.
