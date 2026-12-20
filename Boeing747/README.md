# N473EV — 200 mm Boeing 747-121(SF)

![The four-colour 747 climbing on its one-legged takeoff stand](views/cover.png)

This is the **getaway aircraft from *Die Hard 2***: Evergreen's 747-121(A/SF) N473EV, with the short upper deck. It is a 1:353 model, 200 mm long, in four colours. It is shown in the takeoff climb, 15° nose-up with **the landing gear down**, on a white one-legged stand whose tapered swan-neck leg keys into a belly socket.

The gear is in the airborne pose, as just after liftoff:
- **Pose:** the wing trucks tilt 53° nose-up, the body trucks 7°, and the nose leg is straight.
- **Oleos and tyres:** the oleos are extended, and the tyres are round and black with white hubs.
- **Strength:** each of the five gear units is a single strong piece that pushes into a keyed seat. Nothing pivots or retracts.

## Print it: one file

**Open [Boeing747.gcode.3mf](Boeing747.gcode.3mf) in Bambu Studio** on the P2S with the 0.4 mm nozzle and the Textured PEI plate. All four plates are already sliced; send each plate on its own.
- Do not re-slice, re-arrange or scale it. The print checks were run on exactly this G-code.
- Before sending each plate, check the four AMS slot mappings and that the bed is clear.

| Plate | What prints | AMS slots | Time | Filament | Colour changes |
| --- | --- | --- | ---: | ---: | ---: |
| 4 — **print first** | The five gear units (`Gear_Nose`, `Gear_L_Body`, `Gear_R_Body`, `Gear_L_Wing`, `Gear_R_Wing`) and a white test gauge with the five real seats | 1, 4 | 57 m 40 s | 13.57 g | 19 |
| 1 | `Fuselage_L`, `Fuselage_R`, glue face down | 1, 2, 3, 4 | 10 h 50 m 54 s | 147.23 g | 248 |
| 2 | `Wing_L`, `Wing_R` on the lower wing land; four engines intake-down on a brim | 1, 3, 4 | 4 h 18 m 06 s | 57.96 g | 113 |
| 3 | `Stand`, upright | 1 | 58 m 15 s | 13.28 g | 0 |
| **All** | | | **17 h 04 m 55 s** | **232.04 g** | |

| AMS slot | Filament | Where it goes |
| --- | --- | --- |
| 1 | Porcelain / warm white `#F3F1E9` | Fuselage, belly, cheatline, cockpit posts and sill line, fin, engine cowls, gear struts and hubs, gauge, stand |
| 2 | Evergreen green `#267156` | Lower fuselage band, two fin stripes |
| 3 | Alloy / light grey `#A6ACB0` | Windscreen, main-deck and door windows, wings and canoe tabs, inlet lips, spinners, heat shields and cores |
| 4 | Blue black `#243542` | Upper band, anti-glare visor, upper-deck lights, fin stripes and ring, APU nozzle, fan faces, tyres |

Plates 1–3 use 0.12 mm layers with a 0.20 mm first layer, Arachne walls, three wall loops and 15 % infill. Plate 1 prints the tail section at 100 % infill, which keeps the centre of gravity over the stand peg. Plate 4 uses its own variable layer heights. All of this is stored in the file.

### Check the gear plate before printing the rest
Plate 4 is the newest part and has not been printed yet. Print it first and check:
1. **Wing struts.** Before fitting anything, look at both wing units on the face that lay on the plate, with a loupe or macro photo. Check the spot where the piston enters the lower strut, 0.5–0.7 mm above that face, and the joint between the tyres and the white pad. You should see no loose or drooping strand, no gap and no notch.
2. **Fit.** Push each unit into its seat in the white gauge until the shoulder is flush. Reseat it 3 times; it must not loosen. Check the pose: wing trucks about 53° nose-up, body trucks 7°, nose leg straight.
3. **Strength.** With each unit seated, hang **100 g** from each of the 9 axles for 10 s. Then push about **1 N** (the weight of 100 g) fore-aft and sideways at each wing axle. You should see no crack, whitening or permanent bend.
4. **Colour.** The tyres are black and the hubs light.

If anything fails, stop and send close-ups before printing plates 1–3.

## Assembly

![Numbered exploded assembly showing the named component groups](views/assembly-guide.png)

`L` and `R` are the pilot's left and right when facing the nose. `In` is the engine nearer the fuselage.

1. **Clean the parts.**
   - Let each plate cool. Remove the engine brims at the inlet rims.
   - Snap off the one support under the nose gear. Clean the nose strut and key faces with a fingernail; do not scrape the seat shoulders. The main gear units and the gauge print without supports.
   - Check every key, socket mouth and pin hole for burrs, and never force a tight fit.
   - Cut three **5.0 mm** pins from 1.75 mm PLA filament with square ends.
2. **Fuselage.**
   - Push a pin into each of the three Ø2.05 holes in `Fuselage_L`, then lower `Fuselage_R` squarely onto them.
   - Check that the nose, windscreen post, bands and fin stripes meet flush.
   - Separate the halves, glue the mating lands and the pins, and let it cure. Keep glue out of the stand socket.
3. **Wings.** Slide `Wing_L` and `Wing_R` in from the side; each tongue engages about 4.2 mm. Check the symmetry and the 7° dihedral from the front, then glue.
4. **Engines.** Fit `Engine_L_In`, `Engine_L_Out`, `Engine_R_In` and `Engine_R_Out`, with each pylon key up into its wing pocket and the inlet facing forward. Glue at the pylon, not on the thin wing skin. Each outboard engine has a flat pad on its pylon top; glue that pad to the wing underside.
5. **Gear.** Push each unit straight into its keyed seat until the shoulder is flat: the nose seat, the inner pair for the body gear, and the outer pair for the wing gear, left and right as on the aircraft.
   - No glue is needed. A loose unit can take a small dot of removable glue (PVA); never pry out glued gear.
   - The gauge is only a test piece and is not part of the model.
6. **Stand.**
   - Put the stand on a level surface. Lower the aircraft **straight down along the peg** at the 15° pose until the belly seats; the key sets the direction.
   - To remove the aircraft, lift it straight up at least 15 mm before tilting it.
   - Do not glue the stand. Display the model on the stand only: in the airborne pose the wheels are not level, so it cannot stand on them.

## What it shows

| On the stand | Gear from ahead | Nose gear |
| --- | --- | --- |
| ![The gear under the wing from the owner's angle](views/owner.png) | ![Main gear from ahead](views/front-gear.png) | ![Nose gear](views/nose-gear.png) |
| ![Underside](views/underside.png) | ![Tail cone and APU](views/tail-cone.png) | ![The five gear units](views/units.png) |

![Previous fixed gear (white tyres, ground stance) next to the current airborne gear with black tyres](views/before-after.png)

These are renders of the printable geometry, not photographs of a print.
- **Nose and flight deck:**
  - the forward nose and shoulders follow Boeing's plan and front views;
  - a seamless radome runs into the short upper-deck hump;
  - the windscreen panes are light grey on a thin white sill line, over a dark anti-glare visor.
- **Windows and doors:** the main-deck window row (72 port, 81 starboard, interrupted by the port cargo door) and five engraved passenger doors per side with door windows. Also engraved: the cargo doors, the closed gear-bay doors and the closed forward nose-gear doors.
- **Surface lines:** the wing control-surface breaks, the rudder split and the elevator split.
- **Tail:** the tail cone ends in a dark APU nozzle. The livery bands converge and taper out before it.
- **Wings:** 7° dihedral, with four flap-track canoe tabs per wing.
- **Engines:** four JT9D-style nacelles with alloy inlet lips, reverser seams, an exposed core with heat shield, and a dark fan face with an alloy spinner and 12 swept ribs.
- **Gear:** five complete units (nose, two body, two wing). Each prints in one piece with its tyres, hubs, struts, braces, links and doors.

Other views: [profile](views/profile.png) · [plan](views/plan.png) · [front](views/front.png) · [gear side](views/gear-side.png) · [stand](views/stand.png) · [stand side](views/stand-side.png) · [on the stand](views/takeoff-stand.png) · [reference stations](views/reference-stations.png) · [side overlay](views/overlay-p028-side.png) · [gear in the gauge](views/gauge-seated.png) · [gear plate](views/proof-plate.png) · [nose support contacts](views/ns1c-contact-map.png).

## Scale and sources

Exactly 1:353 (2.8304 mm per metre), from [Boeing's classic 747 airport-planning manual, D6-58326](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/747_123sp.pdf), §2.2.1. The 231 ft 10 in overall length sets the scale. The manual's door table and gear data place the doors, the flap-track fairings and the gear.

| Dimension | Real | Model |
| --- | ---: | ---: |
| Length | 70.66 m | 200.0 mm |
| Span | 59.64 m | 168.80 mm |
| Main-gear track | 11.0 m | 31.13 mm |
| Body-gear track | 3.84 m | 10.87 mm |
| Tyres | 46 × 16 in | 3.31 × 1.15 mm |
| Stand | — | 104 × 88 mm oval base, 60 mm leg, 15° pitch |

The livery follows photographs of this airframe and stills from the film, with the titles removed as in the film. The bands run level along the forward fuselage and sweep up towards the tail. The exact shades are approximate.

**Sources.** [September 1989 aircraft photograph](https://www.jetphotos.com/photo/9703936) · [airframe and engine record](https://www.jetphotos.com/info/747-19657) · [period photo and film identification](https://www.airliners.net/photo/Evergreen-International-Airlines/Boeing-747-121-A-SF/1582563) · [film livery note](https://www.imdb.com/title/tt0099423/trivia/?item=tr1067264). The reference images were compared locally and are not redistributed.

**Simplified for printing:**
- Engraved lines are at least 0.45 mm wide, and colour inlays at least 0.7 mm.
- Each fan is 12 ribs, not every blade. The canoe bodies are flat tabs with a relief outline.
- The gear struts are about 1.5× scale thickness, for strength. The taxi light, steering lugs, tilt positioner and brace rod are left off. The torque links are simplified to solid webs.
- The wingtip underside sits 1.97 mm above Boeing's line, so that the outboard engine stays in place.
- Louvres, beacons, aerials and the small U.S. flag are omitted.

**Known print-check exceptions on plate 4.**
- A few short strands overhang on the plate side of both wing struts: 7 on the left and 5 on the right, each up to 0.46 mm.
- There is one tiny white speck (0.0024 mm²) on a nose tyre edge.

These were accepted for this exact sliced file only, so re-slicing voids them. The physical checks above decide. Details are in [REVIEW.md](REVIEW.md#candidate-28--airborne-gear-and-black-tyres-experimental-gear-proof-opt-in) and [data/gates28.log](data/gates28.log).

## Files

| File | What it is |
| --- | --- |
| [Boeing747.gcode.3mf](Boeing747.gcode.3mf) | **The print file:** all four plates, sliced |
| [Boeing747.blend](Boeing747.blend) | The assembled model in Blender, with named parts, print colours and cameras |
| [editable-3mf/](editable-3mf/) | Editable Bambu projects, only needed to re-slice: `Boeing747-airframe-stand.3mf` (plates 1–3) and `Boeing747-gear.3mf` (plate 4) |
| [stl/](stl/) | The coloured meshes in assembled aircraft coordinates, in mm; use the print file to print |
| [data/](data/) | Geometry, joints, plate layout, times, masses and the print-check log |
| [views/](views/) | Renders and comparison figures; `views/MANIFEST.json` records the file each was rendered from |
| [REVIEW.md](REVIEW.md) | The design history and the expert panel's decisions, newest first |
| [SHA256SUMS](SHA256SUMS) | Checksums of the files above; run `shasum -a 256 -c SHA256SUMS` in this folder |

**Earlier versions** are not kept as folders. You can browse them at commit [`31262d2`](https://github.com/vasilyevstan/3d-design/tree/31262d2/Boeing747), the last one with them, and [REVIEW.md](REVIEW.md) explains each:
- the C21 kit with white ground-stance gear;
- the C25 moving gear, which failed on the real print;
- C27, with the same corrected airframe and white fixed gear.

## Rebuild

**Requirements.** macOS, Blender 5.2, Bambu Studio (tested with 2.9.1.70), and Python 3 with NumPy, SciPy, Shapely, Matplotlib and Pillow. Run from the repository root into a fresh output folder. Every Blender step runs as a separate background process.

The scripts in [scripts/](scripts/) build this model. Each script states its usage in its first lines. Run them in this order:
1. `build.py` and `assembly.py`: the meshes and the assembled blend;
2. `gear27_mesh.py --proof-v2` and `proof.py`: the gear units, gauge and plate 4;
3. `gear27_gcode.py proof` and `paths.py`: the print checks on the sliced G-code;
4. `sliced28.py`: the single four-plate print file;
5. `present.py`, `render27.py` and `figures.py`: the views;
6. `stage28.py`: stages the release in this folder's layout. It runs `release28.py` first, and `g_v28.py` checks the views.

Every check has a negative control that must fail; the logs print `NEGATIVE CONTROL OK`.

**Coordinates.** `x` runs aft from the radome, `+y` is starboard and `z = 0` is the original tyre-plane datum; 1 unit = 1 mm. The generic 3MF and G-code helpers come from `Margaret/scripts/`.
