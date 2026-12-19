# MERIDIAN 380 — 200 mm Airbus A380-861

![The A380 in its four print colours on the white stand, gear stowed](views/stand-ams.png)

A 200 mm, four-colour Airbus A380-861 for the Bambu Lab P2S. The shape follows delivery-era A6-EDA (MSN 011, Engine Alliance GP7270). **MERIDIAN 380** is an original livery: a warm-white body, charcoal windows, titles and tyres, alloy-grey wings and engine metal, and a red fin with a large white `380`.

**Digitally validated; not physically printed.** Every print gate below was measured on the sliced G-code packed in the delivered projects, not on a render. The four-model panel's review is in [REVIEW.md](REVIEW.md).

- **One-piece fuselage.** The 200 mm double-deck body prints as one four-colour object on tree supports. It has no centre joint or pins. It carries both window rows (238 windows), the six-pane flight deck, 16 door outlines, the wing-body fairing, the `MERIDIAN` titles, the fin with `380` and the tail cone with the APU exhaust.
- **Five retractable gear units and 22 rolling tyres.**
  - The nose gear, the two wing gears and the two body gears each fold by hand into their own bays.
  - Each unit has a structural down-stop, a snap detent for down and for stowed, and doors that close when stowed.
  - The 22 tyres are eleven twin-wheel rotors that snap into open journals and spin; no tyre is a loose part.
  - On a table the aircraft stands on all 11 axles. On the stand it displays at 15° nose-up with the gear stowed or extended.
- **Removable white stand.** A swan-neck leg on a thin oval base. The keyed peg fits the belly socket with 0.15–0.25 mm sliced clearance per side, measured on 671 deposited witnesses with none tight or loose.

| | |
| --- | --- |
| ![Just after lift-off: gear down on the stand](views/liftoff-ams.png) | ![Low three-quarter view on the table, gear down](views/q34-low-ams.png) |
| ![Side view](views/side-ams.png) | ![Plan view](views/plan-ams.png) |
| ![Flight deck and nose](views/cockpit-ams.png) | ![GP7270 engines with integral fan faces](views/engine-ams.png) |
| ![Wing root and fairing](views/wingroot-ams.png) | ![Fin and tail cone](views/tail-ams.png) |
| ![Body gear](views/gear-body-ams.png) | ![Wing gear](views/gear-wing-ams.png) |
| ![Belly, gear stowed: closed doors](views/belly-stowed-ams.png) | ![Belly, gear down](views/belly-down-ams.png) |

These are Blender renders of the printable geometry in the four print colours, not photographs of a print. Every view also has a neutral-grey version for judging the surface: [side](views/side-grey.png) · [plan](views/plan-grey.png) · [front](views/front-grey.png) · [rear](views/rear-grey.png) · [cockpit](views/cockpit-grey.png) · [engine](views/engine-grey.png) · [wing root](views/wingroot-grey.png) · [tail](views/tail-grey.png) · [nose gear](views/gear-nose-grey.png) · [body gear](views/gear-body-grey.png) · [wing gear](views/gear-wing-grey.png) · [belly stowed](views/belly-stowed-grey.png) · [belly down](views/belly-down-grey.png) · [stand](views/stand-grey.png) · [stand side](views/stand-side-grey.png) · [lift-off](views/liftoff-grey.png) · [low three-quarter](views/q34-low-grey.png).

## Print it

Open both projects in Bambu Studio. Every plate is arranged and sliced, and each object already has its AMS slot and settings. Bambu applies support settings per project, so the gear has its own project.

| AMS slot | Colour | Used for |
| --- | --- | --- |
| 1 | Warm white `#F3F1E9` | body, nacelles, stand, gear hosts, brackets and doors |
| 2 | Charcoal `#383C42` | windows, flight deck, titles, fan faces, tyre rotors |
| 3 | Alloy grey `#A9ADB2` | wings, stabilizers, spars, inlet lips, gear legs |
| 4 | Red `#CF263B` | fin |

Settings: Bambu PLA Basic, 0.4 mm nozzle, Textured PEI plate, 0.20 mm first layer, then 0.12 mm layers.

| Project | Plate | Parts | Time | PLA incl. purge | Colour changes |
| --- | --- | --- | ---: | ---: | ---: |
| [AirbusA380-P2S.3mf](AirbusA380-P2S.3mf) | P1 body | one-piece fuselage with tree supports | 9:48:22 | 137.61 g | 192 |
| | P2 flying surfaces | wings, stabilizers, forward/aft/tail spars | 1:45:15 | 16.01 g | 0 |
| | P3 powerplants | four GP7270 engines with pylons | 3:58:47 | 54.27 g | 114 |
| | P6 rotors | eleven twin-wheel rotors (22 tyres) | 0:12:06 | 0.29 g | 0 |
| | P7 stand | stand | 0:46:17 | 12.28 g | 0 |
| [AirbusA380-gear-P2S.3mf](AirbusA380-gear-P2S.3mf) | P4 white gear | nose host and doors, body brackets and doors, wing doors | 0:28:08 | 2.30 g | 0 |
| | P5 gear legs | five legs | 0:14:09 | 0.46 g | 0 |
| **Total** | | 40 printed parts | **17:13:04** | **223.22 g** | |

SHA-256: `AirbusA380-P2S.3mf` `574417193a2c027513245a464bf475baff71642dd449fc8ea47a5a1463e58d57`; `AirbusA380-gear-P2S.3mf` `a4a288e0f51b8e7f896535cf667fdf072e8f5660a5d0329b6ee5cbc16151d588`.

**Supports on the body.** On the body, separate the shared aft support footing first, then pull the well supports straight down. The chin supports drop straight down. Remove the socket supports along the 15° key axis before you fit the stand. The gear plates use small snug supports; take them out of the open slots.

**Engines.** Each inlet has a 0.8 mm white pin from the bed to the flattened spinner tip, so that the spinner does not start in mid-air. Snip it off flush after printing. A white tube hidden inside each nacelle carries the core cowl down to the fan.

## Assembly and gear operation

1. **Airframe.** Slide the forward and aft spars through the body's wing-root sockets and push each wing on. The tail spar carries the stabilizers. Glue the engine pylons to their wing positions. Do not glue any gear journal, detent or door hinge.
2. **Body gear (BR/BL).** Glue the bracket into its well, on its faces away from the moving parts. Snap the leg into the bracket from below, snap the three rotors into the open journals, then snap the inboard and outboard doors' integral pins into their hinge seats.
3. **Wing gear (WR/WL).** Snap the leg into the wing underside, snap its two rotors in, and snap the well door into its hinge.
4. **Nose gear.** Glue the host into the nose bay. Snap the leg into the host, the rotor into the fork, and the two doors into the host.
5. **Retract.** Lift the aircraft off the table. Fold the **body gear first**, then open the wing-well door to about 70°, fold the wing gear and close the door. Fold the nose gear forward. Each leg clicks into its stowed detent and the doors close over the bays.
6. **Deploy** in reverse: nose, then wing gear (open its door, swing the leg down to the stop, close the door), then the body gear. Each leg seats against its down-stop and clicks into the down detent; the table load presses it into the stop.
7. **Stand.** Lower the aircraft onto the peg along the 15° key axis, with the gear stowed or extended.

## What was checked

| Check | Result |
| --- | --- |
| Starts in mid-air, all 7 plates (strict G-code parser) | 0 isolated starts; every part one connected deposited body. The largest gear support graze is 0.011 mm² (P4 layer 15). |
| Body | 238/238 window centres. Title counters stay open. The four colour regions overlap by 4.8 × 10⁻⁸ mm³ at most. |
| Gear fold sweeps, including the rotors' ±0.20 mm axial play | Minimum clearance: nose 0.160 mm, body 0.192 mm (body gear folded first), wing 0.158 mm. Folding the wing gear first fails, as required. The nose doors clear the host and its closing fill by ≥ 0.198 mm while they swing (after 0.15 mm play), and the folding nose gear clears the fill by 0.174 mm (after 0.30 mm play). |
| Locks | Each down-stop takes the table load, with the load moment pressing the leg into it. The wing-gear detent holds 3.28× the static load; detent strain is ≤ 2 %. |
| Stowed belly | No gear part outside the outer skin: wing leg ≥ 0.065 mm inside, body-door hinge rod flush (0.000 mm). Looking up through all five wells with the gear stowed, no opening other than a designed seam exceeds 0.150 mm. The seams read as panel lines: 0.20 mm between the closed body- and wing-gear doors, 0.18 mm along the wing-leg slots, and around the nose doors 0.20 mm at the centre, 0.44 mm at the hinge, 0.49 mm at the front, 0.65 mm at the sides and 0.67 mm at the aft edge. The wing underside keeps a blind recess (see Compromises). Openings are compared with their caps at 0.001 mm; the survey rays are 0.010 mm apart. |
| Table stance | All 11 axles within 0.055 mm of the table plane; pitch 0.20°, roll 0°. The centre of gravity is 12.80 mm inside the contact polygon. The lowest engine is 2.88 mm above the table. |
| Stand, gear down / stowed | 0.421 / 1.71 mm minimum clearance. With ±0.174 mm peg play and the inboard doors at −85…−95°: ≥ 0.170 mm. |
| Stand peg | 0.15–0.25 mm per side on 671 deposited witnesses; roof clearance 0.011 mm. |
| Reproducibility | Re-slicing each delivered project gives identical time and grams. Deposits match layer by layer within 0.0054 mm² (P1) and 0.0010 mm² (P4); the other plates are identical. |
| Cost | 17:13:04 / 223.22 g against the 20:45 / 271 g caps. |

Every gate has a negative control that fails as it should, for example:
- the pre-fix engine (spinner start) and wing (trailing-edge start);
- a tyre pushed onto the stand neck (6.55 mm³);
- the unrelieved stand neck (0.000 mm);
- the old body-door rod (0.296 mm proud) and wing leg (0.003 mm proud);
- a filled journal;
- the previous nose doors (a Ø1.93 mm hole into the bay), doors cut short to keep the old span (Ø1.92 mm) or ending at X 14.25 mm (Ø0.57 mm), and the bay fill deleted (Ø0.60 mm);
- a deleted bead or a support bead moved 0.2 mm in the re-slice comparison.

The numbers are in [data/](data/): `kit.json`, `stance.json`, `stand-clearance.json`, `stand-peg-fit.json`, `engines.json` and the `gear-gates-*.json` files.

## Compromises and remaining differences

- **Nose doors gear-down.** The two nose doors swing out to a 17.55 mm span (|Y| 8.77 mm), reach 0.72 mm forward to X 1.55 mm, and their ends wrap the radome cheeks up to Z 13.47 mm. In the grey close-up they leave small notches low on the nose side.
  - Real A380 nose doors hang close to vertical. A tighter hinge (y 3.00 mm) was tried: it cut the fixed skin, the hinge sockets broke through it, and the door reached too far forward.
  - The doors run aft to X 14.75 mm to cover the strut's fold slot when stowed. Because the belly drops aft, this widens the open span by 0.17 mm a side; doors short enough to keep the old 17.20 mm span left a Ø1.92 mm hole into the bay.
  - Gear up, the doors close flush (0.000 mm). The gear-up seams around them are wider than elsewhere, up to 0.67 mm, because the doors swing by hand with 0.45 mm play. The stowed gear clears the closed doors by 0.596 mm, 0.004 mm short of the 0.15 mm target once that play is taken off.
  - The extended doors carry a faceted relief, about 0.3 mm deep, on their inner face where they clear the stowed wheel. It is hidden with the gear up and shows only in the gear-down nose close-up.
  - The nose bay is open with the gear down.
- **Body gear gear-down.** The inboard body-gear doors cannot close past the extended leg, so they hang below the belly. The bogies are fixed level, so all axles stand on the table; there is no airborne bogie tilt.
- **Wing-gear wells, gear up.** Beside each stowed wing leg, a blind recess stays open in the wing underside. It is the part of the fold slot outboard of the leg: X 91.2–93.5 mm, |Y| 12.0–16.7 mm, mouth Ø2.09 mm, about 2.6 mm deep and closed above. It does not open into the airframe. Filling it would need a leg-carried fill and a deeper wing slot (new wing and leg prints) for a change seen only from directly below.
- **Gear shapes.** The trucks read boxy in close-up, and the wing-gear strut has a 1.24 mm kink.
- **Engines and tail.** The GP7270 nacelles are 1.49 mm too long, and there is a 16.5° crease in the tail cone.
- **Surface.** Soft dents under the windshield brow are visible in the grey close-ups only.
- **Print aids.**
  - Engines: a hidden white core tube, a 0.6 mm flat on each spinner tip, and the snip-off pin.
  - Body-gear inboard-door hinge rods: flattened flush underneath (bearing arc 208°).
  - Stand neck: relieved locally where the inboard doors hang.
  - Nose-bay fill: along each door hinge (X 4.2–6.0 mm) the fill ends in a 0.06 mm knife edge. The slicer drops it on 9 of its 10 layers and prints a 0.14 mm wall end, still attached to the host, on the tenth. It sits inside the closed bay. Columns were cut from the fill where it had started in mid-air.
  - Outboard flap-track canoe: a 0.30 mm ramp under it. The canoe tails print as shallow (~5°) overhangs.

## Not checked (needs a physical print)

- Rotors breaking free of their journals and spinning freely.
- Hand force, feel and repeatability of the detents; resistance to collapse under a hand load.
- Snap-in of the legs, rotors and door hinges, and the doors' swing.
- Support removal from the one-piece body (nose, wells, socket) and the finish it leaves; snipping the engine pins.
- Wing-key and peg fits, stand flex and balance.

## References

| Reference | Use |
| --- | --- |
| [Airbus A380 Aircraft Characteristics](https://mediaassets.airbus.com/pm_38_947_947448-2ahmdopq8d.pdf?fileName=airbus-commercial-aircraft-ac-a380-dec-2026.pdf) | General arrangement, stations, gear and ground configuration |
| [Airframe record](https://www.jetphotos.com/info/A380-011) and [delivery photograph](https://www.jetphotos.com/photo/6311767) | Airframe identity, engine variant and delivery-era appearance (not the livery) |
| [Approach photograph](https://commons.wikimedia.org/wiki/File:Airbus_A380-861,_Emirates_JP7279278.jpg) | Unloaded gear and leg profile (not redistributed) |

Scale: the 72.73 m overall length gives 1:363.65 at 200 mm, a 219.30 mm span and a 19.63 mm fuselage width. The [source dimensions](data/reference.json) and the [gear reference](data/gear_reference.json) index the drawing pages.

## Files and rebuild

- `AirbusA380-P2S.3mf` and `AirbusA380-gear-P2S.3mf` are the sliced projects.
- `AirbusA380.blend` is the inspection scene: gear down and stowed, stand, grey and print-colour materials.
- `stl/` holds every printed part. The suffix is the AMS slot, so the body is `Fuselage-1…4` and each engine is `GP7270-*-1…3`.
- `views/` holds the renders.
- `data/` holds the measurements.
- `scripts/` holds the release chain (Python 3.12 with `manifold3d`, `trimesh`, `shapely`, `scipy`; Bambu Studio CLI; Blender 5.2):

```sh
S=AirbusA380/scripts
python $S/c3_detail.py ROOT SOURCE fair-07b ... --one-piece --gear-cuts ...   # body and colour volumes
python $S/c3_slice.py one-piece ROOT/fair-07b ROOT/fair-07b/body-plate          # supported body plate
python $S/c3_audit.py one-piece ROOT fair-07b body-plate                         # windows, titles, starts
python $S/c3_engines.py ROOT                                                     # engine print aids
python $S/c3_stand.py build ROOT fair-07b roof-stand-05 relief.npz               # stand with neck relief
python $S/c3_gear_pose.py ROOT ROOT/fair-07b ROOT/pose-09                        # stance and stand clearance
python $S/c3_stand.py fit ROOT fair-07b roof-stand-05                            # sliced peg fit
python $S/c3_kit.py ROOT ROOT/fair-07b/body-plate ROOT/kit-07 [ROOT/kit-06]      # both projects, gates, reproducibility
blender -b --factory-startup -P $S/c3_gear_scene.py -- ROOT/pose-09 ROOT/roof-stand-05 ROOT/scene-09
```

The scripts read their frozen source meshes and the gear builders' outputs from a working folder (`ROOT`). That folder is not redistributed, so the published STLs and 3MFs are the release artifacts. The optional last argument of `c3_kit.py` names an earlier kit. A project whose part files, slots and settings are all byte-identical to that kit's is carried forward without re-slicing; kit-07 carried the airframe project forward from kit-06 this way.
