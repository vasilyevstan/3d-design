# MERIDIAN 380 — 200 mm Airbus A380-861

![The A380 in its four print colours on the white stand, gear stowed](views/stand-ams.png)

A 200 mm, four-colour Airbus A380-861 for the Bambu Lab P2S. The shape follows delivery-era A6-EDA (MSN 011, Engine Alliance GP7270). **MERIDIAN 380** is an original livery: a warm-white body, charcoal windows, titles and tyres, alloy-grey wings and engine metal, and a red fin with a large white `380`.

**Digitally validated; not physically printed.** Every print gate below was measured on the sliced G-code packed in the delivered projects, not on a render. The four-model panel's review is in [REVIEW.md](REVIEW.md).

- **One-piece fuselage.** The 200 mm double-deck body prints as one four-colour object on tree supports. It has no centre joint or pins. It carries both window rows (238 windows), the six-pane flight deck, 16 door outlines, the wing-body fairing, the `MERIDIAN` titles, the fin with `380` and the tail cone with the APU exhaust.
- **Five retractable gear units and 22 rolling tyres.**
  - The nose gear, the two wing gears and the two body gears each fold by hand into their own bays.
  - Each unit has a structural down-stop, a snap detent for down and for stowed, and doors that close when stowed.
  - The 22 tyres are eleven twin-wheel rotors that snap into open journals and spin; no tyre is a loose part.
  - On a table, all 11 tyre pairs touch within 0.05 mm in the digital pose with the treads down. On the stand the aircraft displays at 15° nose-up, gear stowed or extended.
- **A380 nose and nose gear.** The nose-gear bay is cut into the belly only; the radome and cheeks keep the original smooth skin.
  - The leg is raked 1.8°, with a round main fitting, a steering collar, a stepped piston and open torque links.
  - Its two 3.49 mm tyres carry R22-style hubs and roll on one axle.
  - As on the real aircraft, the two forward doors stay closed with the gear down. The two aft doors hang open at 69° beside the leg.
- **Wings.** The outer wing is re-lofted from the Airbus front view.
  - **Dihedral:** it rises steadily to the tip, 3.9–7.5° on the lower surface; the previous wing sagged 2.1° between Y55 and Y85 and drooped at the tip.
  - **Tip fence:** 3.80 mm above the chord and 2.50 mm below, 1.52:1 like the real one.
  - **Trailing edge:** 0.48 mm thick and printed to the edge.
  - **Flap-track canoes:** they taper from 1.80 to 1.15 mm wide.
  - **Engraved lines:** seven lines on the upper skin, 0.40 mm wide and 0.35 mm deep: the slat seam, the flap/aileron hinge line and five chordwise breaks. All are open in the sliced toolpaths of both wings.
  - **Outer pylons:** their necks are lengthened to meet the new wing.
- **Removable white stand.** A swan-neck leg on a thin oval base. The keyed peg fits the belly socket with 0.15–0.25 mm sliced clearance per side, measured on 671 deposited witnesses with none tight or loose. With the aircraft on the stand, the body gear folds and unfolds by hand past the stand neck with at least 0.15 mm to spare.

![On the stand: the body gear folding and unfolding past the stand neck](views/stand-gear-motion.gif)

| | |
| --- | --- |
| ![Just after lift-off: gear down on the stand](views/liftoff-ams.png) | ![Low three-quarter view on the table, gear down](views/q34-low-ams.png) |
| ![Side view](views/side-ams.png) | ![Plan view](views/plan-ams.png) |
| ![Flight deck and nose](views/cockpit-ams.png) | ![GP7270 engines with integral fan faces](views/engine-ams.png) |
| ![Wing root and fairing](views/wingroot-ams.png) | ![Fin and tail cone](views/tail-ams.png) |
| ![Body gear](views/gear-body-ams.png) | ![Wing gear](views/gear-wing-ams.png) |
| ![Nose gear down: forward doors closed, aft doors open](views/gear-nose-ams.png) | ![Front view](views/front-ams.png) |
| ![Belly, gear stowed: closed doors](views/belly-stowed-ams.png) | ![Belly, gear down](views/belly-down-ams.png) |

These are Blender renders of the printable geometry in the four print colours, not photographs of a print. Every view also has a neutral-grey version for judging the surface: [side](views/side-grey.png) · [plan](views/plan-grey.png) · [front](views/front-grey.png) · [rear](views/rear-grey.png) · [cockpit](views/cockpit-grey.png) · [engine](views/engine-grey.png) · [wing root](views/wingroot-grey.png) · [tail](views/tail-grey.png) · [nose gear](views/gear-nose-grey.png) · [body gear](views/gear-body-grey.png) · [wing gear](views/gear-wing-grey.png) · [belly stowed](views/belly-stowed-grey.png) · [belly down](views/belly-down-grey.png) · [stand](views/stand-grey.png) · [stand side](views/stand-side-grey.png) · [lift-off](views/liftoff-grey.png) · [low three-quarter](views/q34-low-grey.png) · [wing leading edge](views/wing-le-grey.png) · [wing trailing edge](views/wing-te-grey.png) · [wingtip](views/wingtip-grey.png).

**N3 wing, before (left) and after (right).** Each pair is the same camera and scale: N2 kit-09 against kit-10c.

| | |
| --- | --- |
| ![Front: kinked dihedral replaced by a smooth, monotonic one](views/n3/front-grey-before-after.png) | ![Plan, before and after](views/n3/plan-ams-before-after.png) |
| ![Trailing edge: engraved control-surface lines and flap-track canoes](views/n3/wing-te-grey-before-after.png) | ![Leading edge and pylon, before and after](views/n3/wing-le-grey-before-after.png) |
| ![Wingtip fence, before and after](views/n3/wingtip-grey-before-after.png) | ![Outer engine and pylon, before and after](views/n3/engine-grey-before-after.png) |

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
| [AirbusA380-P2S.3mf](editable-3mf/AirbusA380-P2S.3mf) | P1 body | one-piece fuselage with tree supports | 9:46:36 | 139.84 g | 197 |
| | P2 flying surfaces | wings, stabilizers, forward/aft/tail spars | 1:56:13 | 16.76 g | 0 |
| | P3 powerplants | four GP7270 engines with pylons | 3:55:38 | 53.58 g | 112 |
| | P6 rotors | eleven twin-wheel rotors (22 tyres) | 0:12:17 | 0.30 g | 0 |
| | P7 stand | stand | 0:46:17 | 12.28 g | 0 |
| [AirbusA380-gear-P2S.3mf](editable-3mf/AirbusA380-gear-P2S.3mf) | P4 white gear | four nose doors, body brackets and doors, wing doors | 0:15:39 | 0.67 g | 0 |
| | P5 gear legs | five legs | 0:14:38 | 0.44 g | 0 |
| **Total** | | 41 printed parts | **17:07:18** | **223.87 g** | |

SHA-256: `AirbusA380.gcode.3mf` `309fc5764c5bee310a50dffb69985f2f8baed721649192fef81f2ee648790348`; `AirbusA380-P2S.3mf` `1e4b527acaeb2600a199c4dd6d89e72d1a69cc9450ba19c802351f8546afd099`; `AirbusA380-gear-P2S.3mf` `1f9e34738e10607a65cbd291f6a9dd027f18a72b6a6b298595fe80ff7878f411`.

**Supports on the body.** On the body, separate the shared aft support footing first, then pull the well supports straight down. The chin supports drop straight down. Remove the socket supports along the 15° key axis before you fit the stand. In the nose-gear bay, five 0.8 mm white pins carry the bay's lowest points on the tree supports, two pairs in the bay and one under the chin; snip them off flush. They are support-anchored sacrificial pins, not grown from the body; physical snip access is unverified. The gear plates use small snug supports; take them out of the open slots. Each aft nose door has one 0.8 mm snip pin at its tip.

**Engines.** Each inlet has a 0.8 mm white pin from the bed to the flattened spinner tip, so that the spinner does not start in mid-air. Snip it off flush after printing. A white tube hidden inside each nacelle carries the core cowl down to the fan.

## Assembly and gear operation

1. **Airframe.** Slide the forward and aft spars through the body's wing-root sockets and push each wing on. The tail spar carries the stabilizers. Glue the engine pylons to their wing positions. Do not glue any gear journal, detent or door hinge.
2. **Body gear (BR/BL).** Glue the bracket into its well, on its faces away from the moving parts. Snap the leg into the bracket from below, snap the three rotors into the open journals, then snap the inboard and outboard doors' integral pins into their hinge seats.
3. **Wing gear (WR/WL).** Snap the leg into the wing underside, snap its two rotors in, and snap the well door into its hinge.
4. **Nose gear.** Snap the leg's pivot pins into the sockets in the nose bay, then snap the twin-wheel rotor into the leg's journal. Snap the two forward doors' end pins into their sockets so that they hinge outward, then snap the two aft doors onto their bearings.
5. **Retract.** Lift the aircraft off the table. Fold the **body gear first**, then open the wing-well door to about 70°, fold the wing gear and close the door. For the nose, swing the forward doors open, fold the leg forward until it clicks into its stowed detent, close the forward doors (they click shut) and close the aft doors. Each leg clicks into its stowed detent and the doors close over the bays.
6. **Deploy** in reverse:
   - Nose: open the forward doors, swing the leg down to its stop and close the forward doors; the aft doors hang open beside the leg.
   - Wing gear: open its door, swing the leg down to the stop and close the door.
   - Body gear last.
   
   Each leg seats against its down-stop and clicks into the down detent; the table load presses it into the stop.
7. **Stand.** Lower the aircraft onto the peg along the 15° key axis, with the gear stowed or extended.

## What was checked

| Check | Result |
| --- | --- |
| Starts in mid-air, all 7 plates (strict G-code parser) | 0 isolated starts; every part one connected deposited body. The largest gear support graze is 0.011 mm² (P4 layer 15). |
| Body | 238/238 window centres. Title counters stay open. The four colour regions overlap by 4.8 × 10⁻⁸ mm³ at most. |
| Nose skin | The radome and cheeks keep the uncut skin: 58,342 samples deviate by at most 0.076 mm (none over 0.10 mm), against 19,034 over 0.10 mm on the previous nose. The nose-gear opening is belly-only, at X 2.94–14.60 mm and \|Y\| ≤ 3.11 mm. The body mesh exports with 0 self-crossings, bowties or zero-area faces in all four colour volumes. |
| Gear fold sweeps, including the rotors' ±0.20 mm axial play | Minimum clearance: body 0.192 mm (body gear folded first). Wing: 0.149 mm sampled between the wing leg and the wing at −78.75° in the full assembled pose, with a lower bound of 0.129 mm over the whole fold. Both values are inherited unchanged from N2 and are the lead's non-regression exception to the 0.15 mm target. The 0.158 mm published with N2 is a separate leg-and-host check, not this pose. Folding the wing gear first fails, as required. Nose: the tyres roll past the leg with 0.160 mm, including ±0.15 mm axial float. The forward doors open at 62° and the aft doors at 69.2° clear the whole nose-gear sweep by 0.302 / 0.304 mm (0.152 / 0.154 mm after 0.15 mm hinge play). Closed, they clear the stowed gear by 1.637 / 0.817 mm. With the gear down, the aft doors clear it by 0.460 mm. |
| Wing (N3) | Dihedral 3.87–7.48° (lower surface) and 2.73–6.24° (mid-plane), rising steadily; Y ≤ 20 byte-identical to N2. Fence 3.80 / 2.50 mm. Trailing edge 0.484–0.486 mm, with 99.5 % of 419 layers depositing within 0.10 mm of it. Canoe tips deposit ≥ 0.45 mm. The seven engraved lines are open on 100 % of their routes in the packed P2 G-code of **both** wings: ≥ 0.30 mm clear and ≥ 0.25 mm deep, with ≥ 0.75 mm core underneath. Only the five true crossings are exempt from the 0.50 mm width cap. 0 isolated starts on both wings. |
| Pylons (N3) | The outer necks are lengthened 1.89 mm, with a straight 18.1° leading edge (max kink 0.02°) and a 46.7° upper trailing edge. The cowl is unchanged; the inner pylons are unchanged. Pylon-to-wing engagement 0.228–0.885 mm; socket clearance 0.180–0.415 mm; skin over the pylon ≥ 0.542 mm. |
| Locks | Each down-stop takes the table load, with the load moment pressing the leg into it. The wing-gear detent holds 3.28× the static load; detent strain is ≤ 2 %. |
| Stowed belly | No gear part outside the outer skin: wing leg ≥ 0.065 mm inside, body-door hinge rod flush (0.000 mm); the closed nose doors stand at most 0.046 (forward) / 0.060 mm (aft) proud. Looking up through the body and wing wells with the gear stowed, no opening other than a designed seam exceeds 0.150 mm. The seams read as panel lines: 0.20 mm between the closed body- and wing-gear doors, 0.18 mm along the wing-leg slots. Around the nose doors they are 0.16 mm on the centreline, 0.14 mm at the front and 0.12 mm at the aft end. The two hinge lines are 0.739 mm (forward doors) and 0.733 mm (aft doors); as printed, the forward one reaches 1.12 mm locally on one layer (see Compromises). The wing underside keeps a blind recess, and the nose has a small chin gap (see Compromises). Openings are compared with their caps at 0.001 mm; the survey rays are 0.010 mm apart. |
| Table stance | 11 tyre pairs within 0.05 mm of the table plane in the tread-down digital pose; the largest gap is the nose pair at 0.004 mm. Pitch 0.00°, roll 0°. The centre of gravity is 13.61 mm inside the contact polygon. The nose tyres carry a 0.10 mm print flat: if it happens to face down, the nose pair sits 0.104 mm above the table and the aircraft rests on its ten main pairs, with the centre of gravity 0.92 mm inside them. The lowest engine is 2.76 mm above the table. |
| Stand, gear down / stowed | 0.421 / 1.71 mm minimum clearance. With ±0.174 mm peg play and the inboard doors at −85…−95°: ≥ 0.170 mm. |
| Body gear moving on the stand | Folding and unfolding the body gear with the aircraft on the stand, over the whole arc with ±0.174 mm peg play and the inboard doors hanging at −85…−95°: ≥ 0.153 mm to the stand everywhere (0.170 mm at the sampled hang limits). Every other rear part clears it by ≥ 0.626 mm. |
| Stand peg | 0.15–0.25 mm per side on 671 deposited witnesses; roof clearance 0.011 mm. |
| Reproducibility | The sliced file's seven plates are byte-identical to the checked plates. With Bambu Studio 02.09.01.70, re-slicing the body plate (P1) from identical inputs was not always identical. Of four N3 runs, one failed to export (`T65535`) and one differed by 0.26 mm² (+5 beads) on layer 14. The others matched the verified plate within 0.0017 mm², and the delivered P1 is one of those (strict comparison, no waivers). Re-slicing each delivered project gives identical time and grams. Deposits match per feature and tool, layer by layer, within 0.00085 mm² (P1) and 0.00131 mm² (P5); the other plates are identical. Against the separately verified plates, the kit's body matches in length, volume and width on every feature, with paths within 0.0213 mm (a seam on layer 41 that Bambu re-plans on each slice; the lead's tolerance is 0.025 mm when length, volume and width all match). |
| Cost | 17:07:18 / 223.87 g against the 20:45 / 271 g caps. The N3 wings add 10:58 and 0.75 g on P2; the reshaped outer pylons save 3:09 and 0.69 g on P3. |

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
- in the projects' deposit comparison: a deleted bead, a bead at half width, a bead on the wrong tool, the layer-41 outer walls moved 0.03 mm, and a support bead moved 0.2 mm.

The numbers are in [data/](data/): `kit.json`, `wing.json` (N3 wing gates), `stance.json`, `stand-clearance.json`, `stand-motion.json` (body gear moving on the stand), `stand-peg-fit.json`, `engines.json` and the `gear-gates-*.json` files.

## Compromises and remaining differences

- **Nose gear and doors.** These are the lead's accepted N2 compromises.
  - **Chin gap.** With the forward doors closed, a gap 0.54 mm tall opens in front of them under the chin, at X 2.90–3.60 mm. From the side it shows daylight over 0.18–0.42 mm², depending on the band of sight lines measured (0.42 mm² is the larger band). A 0.56 mm slit also opens where the forward and aft doors meet, at X 9.60 mm. Closing both needs a new nose-bay cut and body print, so it is the next candidate.
  - **Aft doors.** The doors open at 69° beside the leg reach \|Y\| 2.288 mm below the skin (2.365 mm overall), 0.038–0.115 mm past the 2.25 mm envelope. They hang 0.55–0.71 mm below the belly; the real doors hang about 1.9–2.1 mm at this scale. Trimming them would widen the hinge seam past 0.75 mm, and a smaller opening angle would bring them too close to the leg's sweep.
  - **Hinge lines.** The two door hinge lines read as 0.739 and 0.733 mm seams. Along the forward hinges the skin edge thins to 0.064 mm. On two layers the slicer drops a short piece of that edge, 0.20 mm at X 4.90 mm (layer 45) and 0.38 mm at X 4.43 mm (layer 48), so the printed hinge seam reaches up to 0.739 + 0.38 = 1.12 mm locally, on one layer over a 0.2 mm band. The door hinge pins, webs and bores are not affected: on the body pin/web and the aft door's bore (c3h CAD) the walls are at least 0.448 mm over at least 274°.
  - **Wheels.** The nose tyres are full scale (3.49 mm, 1.20 mm wide), but sit 0.860 mm apart instead of 1.488 mm. The pair is therefore 3.260 mm wide against 4.139 mm, leaving the leg room to fold. The piston between them is 1.20 × 0.54 mm instead of round. The hubs are charcoal: a white hub would add 20–35 colour swaps on a 3.5 mm part.
  - **Wheel block.** The leg's wheel block is 2.50 mm long, not the ruled 2.10 mm, because at 2.10 mm the slicer drops the fork walls beside the axle bore. It is trimmed to stay at least 0.15 mm inside the tyre outline.
  - **Stance.** The nose tyres carry a 0.10 mm print flat. The stance above is the tread-down digital pose; with the flat down, the nose pair stands 0.104 mm clear and the aircraft rests on its main gear.
  - The nose bay is open with the gear down, behind the open aft doors.
- **Body gear gear-down.** The inboard body-gear doors cannot close past the extended leg, so they hang below the belly.
- **No take-off bogie tilt (N3, not delivered).** Of the three N3 requests, only the wing detail was delivered: the rear gear in the take-off position and bogies that move between take-off and level for the table were not. All four main bogies ship fixed level, so all axles stand on the table. None of the four tilts to the just-after-lift-off attitude (real A380: wing bogies about 18°, body bogies about 13.5°), and there is no switchable level/take-off click. Two designs were built and measured, and both failed:
  - **Body bogies.** A two-click beam (level and +13.5°) passed its own gates on the sliced parts. But in the gear-down pose its pivot head overlaps the fuselage by 1.75 mm³, within 0.114 mm of the outer skin. Trimming the head, re-routing the link, or pocketing the bay (which kept a 0.45 mm wall) left either the clash or a lost click.
  - **Wing bogies.** A stop can sit at most about 4.3–4.5 mm from the pitch pivot inside the tyre outline. With a printed pivot play of 0.15–0.20 mm, that gives ±1.9–2.6° of slop against ±1.5°. The stowed bay also allows only about 0.009 mm of upward shift.
  - **Smallest next step.** A new body-gear bay cut with a reshaped body print, or a two-sided stop (a hook under the front of the beam plus a pad over the rear). Either one is a new design round.
- **Wing (deferred).**
  - The inboard and mid-span wing is still too thick: the upper skin is up to 1.29 mm above the Airbus section at Y55 and 1.13 mm at Y70.7. The new trailing edge adds about 0.25 mm of that. Washout is not modelled.
  - There is no wing-gear door outline on the wing, no root-fairing line and no spoiler dividers.
  - Where two engraved lines cross, the groove opens up to 1.295 mm along the crossing for about three layers. This is the true junction, not a widened line.
- **Wing-gear wells, gear up.** Beside each stowed wing leg, a blind recess stays open in the wing underside. It is the part of the fold slot outboard of the leg: X 91.2–93.5 mm, |Y| 12.0–16.7 mm, mouth Ø2.09 mm, about 2.6 mm deep and closed above. It does not open into the airframe. Filling it would need a leg-carried fill and a deeper wing slot (new wing and leg prints) for a change seen only from directly below.
- **Gear shapes.** The body and wing trucks read boxy in close-up, and the wing-gear strut has a 1.24 mm kink.
- **Engines and tail.** The GP7270 nacelles are 1.49 mm too long, and there is a 16.5° crease in the tail cone.
- **Nose surface (deferred).** The crown above the flight deck rises up to 0.28 mm with slope breaks of 9.6°, and soft dents under the windshield brow go 0.4 mm deep; they show in the grey close-ups. The pillar between windows 1 and 2 is 1.28 mm wide against 0.52–0.58 mm.
- **Print aids.**
  - Engines: a hidden white core tube, a 0.6 mm flat on each spinner tip, and the snip-off pin.
  - Body-gear inboard-door hinge rods: flattened flush underneath (bearing arc 208°).
  - Stand neck: relieved locally where the inboard doors hang.
  - Nose bay: five 0.8 mm snip pins standing on the tree supports carry the bay's lowest points: support-anchored sacrificial pins; physical snip access unverified. Four deposit 0.458 mm² on their first layer, the fifth 0.128 mm² (layer 42). The forward nose doors print standing on their front faces, and each aft door has a 0.8 mm pin at its tip. The aft doors' bearings sit on pins and webs whose walls are at least 0.448 mm thick.
  - Outboard flap-track canoe: a 0.30 mm ramp under it. The canoe tails print as shallow (~5°) overhangs.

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
```

The scripts read their frozen source meshes and the gear builders' outputs from a working folder (`ROOT`). That folder is not redistributed, so the published STLs and 3MFs are the release artifacts. The optional last argument of `c3_kit.py` names an earlier kit. A project whose part files, slots and settings are all byte-identical to that kit's is carried forward without re-slicing. kit-10c re-sliced the airframe project, because the wings and outer pylons changed, and carried the gear project forward from kit-09. Bambu Studio's P1 re-slice is not byte-repeatable, so the shipped `AirbusA380-P2S.3mf` is the gated slice; a fresh re-slice is checked against it by the strict P1 deposit gate, not by its SHA. `C3_KIT_RESUME=<earlier kit run>` reuses a verified slice and re-runs every gate on it. The body bogies use the published level legs; `C3_BR_V3=1` rebuilds the rejected two-click beam for evidence only. `c3_gear_wing.py` reads ROOT from its `R` constant.
