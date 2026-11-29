# N473EV — 200 mm Boeing 747-121(SF)

![The four-color 747 on its removable cradle](views/cover.png)

This is the **getaway aircraft from *Die Hard 2***, not Windsor 114: a short-upper-deck 747 converted from passenger service to a freighter. The model has classic wing tips without winglets, four recessed JT9D-style intakes, a port cargo-door outline, a wraparound No. 1 windshield pair meeting at a nose centre post plus two framed side panes per side, three narrow upper-deck lights per side and all 18 tires. The starboard upper-deck door outline is modelled from the same-airframe photo. The landing gear stays extended. Two shaped saddle tops carry the fuselage; the aircraft lifts straight off without a catch or a pin.

**To print, open [Boeing747-P2S.3mf](Boeing747-P2S.3mf) as a project in Bambu Studio.** Both plates are already arranged and sliced. There are 17 named print objects including the stand. This kit has been checked digitally, **not physically printed**.

| Dimensions | Model |
| --- | ---: |
| Overall length / span / height above tire plane | 200.0 / 168.80 / 54.30 mm |
| Fuselage width / horizontal tail span | 18.40 / 62.75 mm |
| Approximate scale | 1:353 |
| Stand footprint / height | 80.0 × 41.2 / 20.1 mm |
| Height on stand | 66.3 mm |

### What is to scale?

The general arrangement comes from [Boeing's classic 747 manual, D6-58326](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/747_123sp.pdf), §2.2.1, printed p. 22 (PDF p. 28). The 231 ft 10 in overall length fixes scale; the 59.64 m span, 6.50 m body width, engine centerlines, gear tracks and tail span fix the other main landmarks. The nose axle is 21.94 mm behind the radome. The vertical fin emerges above the crown at approximately 150.2 mm. See the [front elevation](views/front.png) and [plan view](views/plan.png).

![Original side elevation with independently measured reference landmarks](views/reference-stations.png)

[September 1989 aircraft photograph](https://www.jetphotos.com/photo/9703936) · [airframe and engine record](https://www.jetphotos.com/info/747-19657) · [period photo and film identification](https://www.airliners.net/photo/Evergreen-International-Airlines/Boeing-747-121-A-SF/1582563) · [film livery note](https://www.imdb.com/title/tt0099423/trivia/?item=tr1067264).

The title-free livery follows the same-airframe photographs and film stills: a dark upper band, a white cheatline and a green lower band, all continuous across the radome, over a white belly. The fin has two dark and two green diagonal stripes and a text-free dark ring that dips beneath them and curls back up. The exact shades remain approximate. Cockpit frames and the upper-deck lights are locally strengthened for the final P2S slice. The dark anti-glare panel sits on the nose directly beneath the windshield, with a porcelain frame between them. The upper-deck door outline is starboard-only because the available reference does not justify mirroring it; the small U.S. flag is omitted rather than represented misleadingly in the four-color palette. This is not a frame-for-frame reconstruction. The port cargo outline is an inlay, not an opening door. There is no factory-freighter nose hinge. **There is deliberately no main-deck passenger window row**: N473EV had been converted to a freighter, and the same-airframe photographs and film stills show a plain main deck. A passenger-window variant would be a deviation from the reference. At this scale the oleos, axles, pylon attachments and trailing edges need printable thickness. The eight relief vanes per intake suggest a fan rather than reproducing every blade; the bogies have shared structure and fixed wheels. All images here are original renders of the printable geometry, not film stills or photographs of a print.

### Print settings

Use the **P2S, 0.4 mm nozzle, Textured PEI plate, Bambu PLA Basic** presets. The project uses 0.12 mm layers, a 0.20 mm first layer, Arachne walls, three wall loops, 15% infill and a prime tower. The gear has solid infill and build-plate supports; the engines have a small brim. Do not scale individual objects, auto-arrange, or flatten the colored volumes independently.

| AMS slot | Filament in project | Where it goes | Estimated spool use, both plates |
| --- | --- | --- | ---: |
| 1 | Porcelain / warm white `#F3F1E9` | Fuselage, white belly, cheatline, frames and fin | 49.64 g |
| 2 | Evergreen green `#267156` | Lower fuselage band and two fin stripes | 35.78 g |
| 3 | Alloy / light gray `#A6ACB0` | Wings, cargo-door outline, engine cases, gear structure, keys | 98.49 g |
| 4 | Blue black `#243542` | Glazing, anti-glare panel, upper band, two fin stripes, fin ring, tires, fans, stand | 50.03 g |

| Plate | Named objects and orientation | Estimated time | Filament including purge, tower and supports |
| --- | --- | ---: | ---: |
| 1 | `Fuselage_L`, `Fuselage_R`: longitudinal glue faces down; tailplanes, fin and inner wing roots integral | 9 h 53 m 32 s | 141.25 g |
| 2 | 2 wings, 4 engine/pylon units, 5 gear groups, 3 loose dowels and `Stand`. Wings lie along the lower wing land; engines intake-down, gear on its side, base flat | 6 h 13 m 28 s | 92.69 g |

Total slicer estimate: **16 h 07 m 00 s and 233.94 g from the spools**. Deposited parts are approximately **56.61 g for the aircraft and 7.28 g for the stand**. The difference is mostly purge and the prime tower. Leave some filament beyond the estimates. Print the two plates separately; do not send a plate until you have checked the four slot mappings and that its bed is clear.

### Dry fit and assembly

![Numbered exploded assembly showing the named component groups](views/assembly-guide.png)

`L` and `R` are the pilot's left and right when facing the nose. `In` means the engine nearer the fuselage; the wing bogies are farther outboard **and** farther forward than the body bogies. Use the object names on plate 2 to identify the parts **before** removing them. The dark wheels, gray axles and dark fan inserts are already part of their print objects.

1. **Clean before fitting.** Let the plate cool. Remove the engine brims at the inlet rims. Only the five `Gear_*` objects receive support in this slice. Remove it from between and beside the wheels while the gear is still loose, holding the solid bogie or strut rather than twisting a tire. Inspect every key and socket mouth for burrs. Do not force a tight fit or drill a blind socket deeper.
2. **Close the fuselage.** Lay `Fuselage_L` glue face up. Fit `Dowel_Front`, `Dowel_Middle`, then `Dowel_Aft` in their corresponding seats, leaving roughly half of each loose key protruding. Lower `Fuselage_R` squarely onto all three. Check the nose, windshield centre post, fuselage bands and fin stripes meet flush. Separate, apply a small amount of PLA-compatible adhesive to the mating lands, reassemble and allow it to cure. Keep adhesive out of the nose-gear and stand seats.
3. **Seat the wings.** Dry-fit `Wing_L`, then `Wing_R`, moving straight in from each side. The tongue engages about 4.2 mm; the wing-root seam should close without twisting the panel. Check symmetry from the front before bonding the roots.
4. **Install the powerplants from below.** In order: `Engine_L_In`, `Engine_L_Out`, `Engine_R_In`, `Engine_R_Out`. The inlet faces the nose. Seat the pylon shoulder against its recess; apply glue at the pylon, not the thin wing skin or intake.
5. **Fit the gear.** In order: `Gear_Nose`, `Gear_L_Wing`, `Gear_L_Body`, `Gear_R_Wing`, `Gear_R_Body`. Push each rectangular key up until the little shoulder meets its seat. Check stance and symmetry before the glue sets. These are display legs, not rolling undercarriage.
6. **Display.** Place `Stand` on a level surface. With the nose over the forward saddle (the seat nearer the nose), lower the aircraft so the two elliptical tops enter the two recesses in the belly and both shoulders bear. The posts lean toward the middle; the aircraft should not rest on a wheel or nacelle. Leave the stand **unglued**. Lift the aircraft vertically by the fuselage, not by a wing tip, engine or gear leg.

[Flight deck, port](views/flight-deck.png) · [flight deck, starboard](views/flight-deck-starboard.png) · [engine detail](views/powerplants.png) · [gear detail](views/running-gear.png) · [cradle fitted](views/cradle.png) · [stand alone](views/stand.png).

### What was verified

The 16 nominal assembly motions were swept on the exported STLs in the order above at steps of at most 0.12 mm, stopping 0.035 mm before intended face contact. On 11 wing, pylon and gear joints, three seated sections were also tested with **+0.08 mm on the key and −0.08 mm on the socket per side together**. Those sectional checks are not complete sweeps at worst-case tolerances. One sampled direction per key/socket in the final G-code gives **0.220–0.223 mm mean clearance per side**, not a guaranteed minimum on a physical printer.

The fresh slice contains 18 distinguishable tire regions, three separate cockpit panes and three upper-deck lights per side. Porcelain outer-wall paths cross both cockpit mullions (0.55 mm mesh gaps, 49 and 84 segments). On the centreline the anti-glare panel sits 0.548 mm below the windshield, and 38 porcelain wall segments over 12 layers fill that frame; the panel also has slot-4 paths within 0.2 mm of the seam. The dark upper band, white cheatline, fin stripes, fin ring, starboard upper-deck door outline and port cargo-door marking all have distinct paths. `data/paths.json` reports the measured mesh gaps and actual path coverage; it does not claim a physical print test. The named plates, filaments and their gram totals survived reload and re-slicing. Six nominal surface probes place both saddles against the fuselage. The nearest sampled gear/wing/engine point to the stand is 8.8 mm away. Using deposited mass, the rear saddle carries about 51% of the aircraft weight; the combined center-of-gravity projection is 19.94 mm inside the base edge, or **17.94 mm** allowing 2 mm of position uncertainty. It is a static estimate, not a test of adhesion, strength, long-term sag or resistance to a knock.

### Files and rebuild

| Artifact | Purpose |
| --- | --- |
| [Boeing747.blend](Boeing747.blend) | Editable assembled model with named part collections, physical material colors and a presentation camera |
| [Boeing747-P2S.3mf](Boeing747-P2S.3mf) | Ready-to-open two-plate project; preferred print input |
| [stl/](stl/) / [geometry.json](data/geometry.json) | 73 named color-body meshes in assembled millimeters and their exact grouping/slot mapping; **not** pre-oriented plate STLs |
| [data/](data/) | Geometry, plate transforms, sliced times/masses, deposited-path evidence, stand estimates and assembly proof |
| [views/](views/) / [REVIEW.md](REVIEW.md) | Original pictures and the three-model challenge/defence decisions |

From the repository root on macOS, with Blender 5.2, Bambu Studio (tested with 2.9.1.70), Python 3, NumPy and Pillow. Use a fresh output directory so no previous export is mistaken for a deliverable. All Blender commands below create or open a **separate background process**; they do not reset your open scene. Blender MCP was used to inspect the live environment and scale the reference landmarks, without replacing the unsaved Margaret scene.

```bash
OUT="$(mktemp -d)"
B=/Applications/Blender.app/Contents/MacOS/Blender
S=Boeing747/scripts
"$B" -b --factory-startup --python-exit-code 1 -P "$S/build.py" -- "$OUT"
"$B" -b --factory-startup --python-exit-code 1 -P "$S/assembly.py" -- "$OUT"
python3 "$S/slice.py" "$OUT"
python3 "$S/paths.py" "$OUT"
"$B" -b "$OUT/Boeing747.blend" --python-exit-code 1 -P "$S/present.py" -- "$OUT"
python3 "$S/figures.py" "$OUT"
```

Coordinates: `x` aft from the radome, `+y` starboard, `z=0` at tire contact; 1 coordinate unit = 1 mm. The three generic 3MF naming and G-code accounting helpers are used directly from `Margaret/scripts/`; the yacht geometry is not imported.
