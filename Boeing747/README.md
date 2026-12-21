# N473EV — 200 mm Boeing 747-121(SF)

![The four-colour 747 climbing on its one-legged takeoff stand](views/cover.png)

This is the **getaway aircraft from *Die Hard 2***: Evergreen's 747-121(A/SF) N473EV, with the short upper deck. It is a 1:353 model, 200 mm long, in four colours. It is shown in the takeoff climb, 15° nose-up with **the landing gear down**, on a white one-legged stand whose tapered swan-neck leg keys into a belly socket.

This is **Candidate 29**:
- **One-piece fuselage.** The fuselage, fin and both tailplanes print as one part, upright on a raft with tree supports. There is no seam to glue and no pins.
- **Simple, strong gear.** Each main unit is four wheels on a bogie beam and one post, and the nose unit is two wheels and one post. The tyres are black with white hubs, in the airborne pose: wing trucks 53° nose-up, body trucks 7°, nose leg straight.
- **Re-checked proportions.** The shape was checked against Boeing's general arrangement. The fin trailing edge, the tailplane position, the engine length and the outer-wing thickness were corrected.
- **Wing detail.** There is a fixed-leading-edge line, the control-surface lines were re-registered and the canoe tips are rounded.

## Print it: one file

**Open [Boeing747.gcode.3mf](Boeing747.gcode.3mf) in Bambu Studio** on the P2S with the 0.4 mm nozzle and the Textured PEI plate. All four plates are already sliced; send each plate on its own.
- Do not re-slice, re-arrange or scale it. The print checks and the named exceptions below apply to exactly this G-code.
- Before sending each plate, check the four AMS slot mappings and that the bed is clear.

| Plate | What prints | AMS slots | Time | Filament | Colour changes |
| --- | --- | --- | ---: | ---: | ---: |
| 1 | `Fuselage`: one piece with the fin and tailplanes, upright on a raft with tree supports | 1, 2, 3, 4 | 15 h 57 m 29 s | 236.65 g | 460 |
| 2 | `Wing_L`, `Wing_R` and the four engines (`Engine_L_In`, `Engine_L_Out`, `Engine_R_In`, `Engine_R_Out`), the engines on a brim | 1, 3, 4 | 3 h 52 m 51 s | 52.42 g | 102 |
| 3 | `Stand`, upright | 1 | 58 m 14 s | 13.28 g | 0 |
| 4 | The five gear units: `Gear_Nose`, `Gear_L_Body`, `Gear_R_Body`, `Gear_L_Wing` and `Gear_R_Wing` | 1, 4 | 58 m 34 s | 13.88 g | 22 |
| **All** | | | **21 h 47 m 08 s** | **316.23 g** | |

Plate 1 has **460 colour changes**. That is above the original planning cap of 450, and it is your choice (owner item O2) whether to print the integral fin livery at that cost. The cap was raised to 480 for this candidate. Most of the changes are in the fin stripes, which print through the fin's thickness.

| AMS slot | Filament | Where it goes |
| --- | --- | --- |
| 1 | Porcelain / warm white `#F3F1E9` | Fuselage, belly, cheatline, fin, engine cowls, gear posts and hubs, stand |
| 2 | Evergreen green `#267156` | Lower fuselage band, fin stripes |
| 3 | Alloy / light grey `#A6ACB0` | Windscreen, wings, inlet lips, spinners, cores |
| 4 | Blue black `#243542` | Upper band, anti-glare visor, upper-deck lights, fin stripes, APU nozzle, fan faces, tyres |

All plates use 0.12 mm layers with a 0.20 mm first layer, Arachne walls, three wall loops and 15 % infill. On plate 1:
- the tail section prints at 100 % infill, which keeps the centre of gravity over the stand peg;
- the fin, from z 27.74 mm up, prints at 0.24 mm layers with six wall loops.

All of these settings are stored in the file.

## Clean the parts (owner steps)

1. **Raft and supports.** Let each plate cool. Remove the plate 1 raft and all supports, and the engine brims at the inlet rims.
2. **Plate 1 tree supports.** The tree supports on plate 1 have a denser interface under the belly. Peel them off **slowly**, so that the skin does not lift.
3. **Socket mouths.** There are five gear sockets and the stand socket in the belly. The supports touch the belly just under each mouth, but nothing reaches inside a socket.
   - Scrape each mouth rim with a hobby blade until the key or post goes in **dry, by hand, to its stop**.
   - Do not drill.
4. **Gear shoulders.** On each gear unit, file the shoulder face flat where the plate 4 support touched it. Do not file the key.
5. **Reseat test (O6).** Push each gear unit into its socket and pull it out 3 times. It must seat to its stop every time and must not loosen.
   - If you can, also hang 100 g from each of the 9 axles for 10 s, then push about 1 N fore-aft and sideways at each wing axle.
   - You should see no crack, whitening or permanent bend.

## Assembly

![Numbered exploded assembly showing the named component groups](views/assembly-guide.png)

`L` and `R` are the pilot's left and right when facing the nose. `In` is the engine nearer the fuselage.

1. **Wings.** Slide `Wing_L` and `Wing_R` in from the side; each tongue engages about 4.2 mm. Check the symmetry and the 7° dihedral from the front, then glue.
2. **Engines.** Fit each engine with its pylon key up into its wing pocket and the inlet facing forward.
   - **Push each engine straight onto its key; do not lever on the saddle.**
   - Glue at the pylon and key, not on the thin wing skin. Each outboard engine has a flat pad on its pylon top; glue that pad to the wing underside.
3. **Gear.** After the reseat test passes, push each unit straight into its keyed socket until the shoulder is flat, and fix it with a small dot of CA glue. The nose unit goes in the nose seat, the body units in the inner pair and the wing units in the outer pair, left and right as on the aircraft.
4. **Stand.**
   - Put the stand on a level surface. Lower the aircraft **straight down along the peg** at the 15° pose until the belly seats; the key sets the direction.
   - To remove the aircraft, lift it straight up at least 15 mm before tilting it.
   - Do not glue the stand. Display the model on the stand only: in the airborne pose the wheels are not level, so it cannot stand on them.

## What it shows

| On the stand | Side | Underside |
| --- | --- | --- |
| ![On the stand](views/takeoff-stand.png) | ![Profile](views/profile.png) | ![Underside](views/after-underside.png) |
| ![Running gear](views/running-gear.png) | ![Powerplants](views/powerplants.png) | ![Tail cone and APU](views/tail-cone.png) |

![Boeing's three-view (ACAP) beside the model's plan, side and front](views/acap-3view.png)

![Candidate 28 (two-piece body) beside Candidate 29 (one-piece body)](views/c28-vs-c29.png)

These are renders of the printable geometry, not photographs of a print. The plan and front panels on the ACAP sheet are unregistered renders; the proportions are checked by the gates (span, sweep, thickness, engine length), not by that overlay.
- **Nose and flight deck:**
  - the forward nose and shoulders follow Boeing's plan and front views;
  - a seamless radome runs into the short upper-deck hump, which carries three lights per side;
  - the windscreen panes are light grey on a thin white sill line, over a dark anti-glare visor.
- **Windows and doors:**
  - There is no main-deck window row. This is intentional: in the September 1989 photograph N473EV flew as a freighter with the windows plugged. The window marks seen in the film are owner option O4.
  - The passenger doors are engraved 0.50 mm wide and 0.48 mm deep, normal to the skin. The freight door and the upper door are also engraved.
- **Wings:** 7° dihedral and a thinner outer wing. There are four rounded flap-track canoe tabs per wing, the fixed-leading-edge line and the inboard control-surface lines.
- **Tail:**
  - The fin trailing edge follows the photograph.
  - The tailplanes have 7° dihedral on the upper surface and 35.2° quarter-chord sweep.
  - The livery bands converge before the dark APU nozzle.
- **Engines:** four JT9D-style nacelles, 18.8 mm long, with alloy inlet lips, an exposed core and a dark fan face with an alloy spinner and 12 ribs.
- **Gear:** five one-piece units (nose, two body, two wing), each with black tyres and white hubs.

Other views: [plan](views/plan.png) · [front](views/front.png) · [gear side](views/gear-side.png) · [belly doors](views/belly-doors.png) · [gear from ahead](views/after-front-gear.png) · [nose gear](views/after-nose-gear.png) · [flight deck](views/flight-deck.png) · [stand](views/stand.png) · [stand side](views/stand-side.png) · [stand peg](views/stand-peg.png) · [reference stations](views/reference-stations.png) · [photo pairs](views/photo-cabin.png), [engine](views/photo-engine.png), [gear](views/photo-gear.png), [tail](views/photo-tail.png), [wing underside](views/photo-wing-underside.png).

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
- The gear is four wheels on a bogie beam and one post per main unit, and two wheels and one post on the nose. The posts are flattened stadium sections (main 1.50 × 2.10 mm, nose 1.10 × 1.95 mm) so they are strong and still clear the tyres. Doors, braces, links and scissors are left off.
- The outer wing is about 9 % thick instead of 13 % so that it looks like the real thin wing. To make that possible, the outer-aileron hinge line and the lower Krueger line are left off.
- The wingtip underside sits 1.97 mm above Boeing's line, so that the outboard engine stays in place.
- Louvres, beacons, aerials and the small U.S. flag are omitted.

## Known exceptions in this print file

Some print checks did not fully pass. The lead accepted each of the following as a **named exception**. Each exception is bound to the SHA-256 of its plate G-code, so re-slicing voids it. The exact numbers are in [data/exceptions.json](data/exceptions.json) and [REVIEW.md](REVIEW.md).

**Plate 1 (fuselage)**
- **Fin voids and fin-tip pit.** The through-thickness fin stripes leave small closed voids inside the fin on up to 96 layers. The skin stays closed. At the very tip there is one small pit, 0.31 × 0.92 mm and up to 0.48 mm deep.
- **Fin trailing edge.** On one layer near the fin tip (z 50.54) a sliver of trailing edge, about 0.4 mm², prints as a separate island.
- **Fin green.** On one layer (z 35.42) the green stripe touches the next colour without a white bead between them.
- **Fin thickness.** The fin is a hair thicker than drawn, at most 0.0035 mm per side, so that its thin edges print.
- **Door height.** Two door pairs are slightly short:
  - x 86.6 is 5.19 mm and x 156.1 is 5.11 mm, against 5.25 mm.
  - That is 21–49 mm at full scale on a 1.93 m door.
  - Their depth and opening pass.
- **Support near the sockets.** Tree-support tips touch the belly just under the five gear mouths and the stand mouth, and the raft touches it at the stand. Nothing touches inside any socket. Scrape the mouths as described above.
- **Stand seat.** The stand peg seats 6.904 mm deep instead of 7.0 mm. The socket floor is flat. The model sits 0.1 mm higher along the peg, which is not visible and has no effect on balance.

**Plate 2 (wings and engines)**
- **Outboard pylon pad.** The pylon pad top overlaps the wing underside by up to 0.017 mm. This press fit is taken up by the glue.
- **Pylon web.** The visible pylon web comes within 0.001 mm of the wing near its aft end.
- **Pylon saddle.** The wall around each engine key's saddle is 0.33 mm thick on the inboard engines and 0.40 mm on the outboard engines, against a 0.40 mm target. The key root and the roof pass, which is why the engines must be pushed straight on.
- **Leading-edge line end.** At the outer end of the fixed-leading-edge line, the skin under the groove is 0.584 mm against 0.60 mm.

**Plate 3 (stand)**
- **Stand check control.** One negative control in the stand's head-on view check no longer fails by its full margin. The check thresholds are unchanged and the stand itself passes. No action is needed.

**Plate 4 (gear)**
- **Gear shoulders.** The support touches the side faces of the gear shoulders: up to 1.04 mm² on the wing units, 0.80 mm² on the body units and 0.15 mm² on the nose unit. It does not touch any key face. File the shoulder face flat.

## Files

| File | What it is |
| --- | --- |
| [Boeing747.gcode.3mf](Boeing747.gcode.3mf) | **The print file:** all four plates, sliced |
| [Boeing747.blend](Boeing747.blend) | The assembled model in Blender, with named parts, print colours and cameras |
| [editable-3mf/Boeing747-kit.3mf](editable-3mf/Boeing747-kit.3mf) | The editable Bambu project for all four plates, with the support blockers, the plate 1 layer profile and the fin range. It is only needed to re-slice, and re-slicing voids the named exceptions. |
| [stl/](stl/) | The coloured meshes in assembled aircraft coordinates, in mm; use the print file to print |
| [data/](data/) | Geometry, joints, layout, times, masses, the named exceptions ([exceptions.json](data/exceptions.json)) and the gate logs ([data/logs/](data/logs/)) |
| [views/](views/) | Renders, the ACAP three-view sheet and the C28-versus-C29 comparison |
| [REVIEW.md](REVIEW.md) | The design history and the expert panel's decisions, newest first |
| [SHA256SUMS](SHA256SUMS) | Checksums of the files above; run `shasum -a 256 -c SHA256SUMS` in this folder |

**Earlier versions** are not kept as folders. Candidate 28 (two-piece body, airborne gear proof) is at commit [`442151c`](https://github.com/vasilyevstan/3d-design/tree/442151c/Boeing747). The C21 kit, C25 and C27 are at [`31262d2`](https://github.com/vasilyevstan/3d-design/tree/31262d2/Boeing747). [REVIEW.md](REVIEW.md) explains each.

## Rebuild

**Requirements.** macOS, Blender 5.2, Bambu Studio CLI 02.09.01.70, and Python 3 with NumPy, SciPy, Shapely, trimesh, Matplotlib and Pillow. Run from the repository root into a fresh output folder `OUT`. Every Blender step runs as a separate background process.

The scripts in [scripts/](scripts/) build this model. Run them in this order:
1. `build.py` and then `assembly.py`, both in Blender: the meshes, the build checks, and the fit and sweep checks.
2. `slice.py OUT`: the four-plate print file. It uses `slice_p1_c29.py` for the plate 1 layer profile and fin range.
3. `paths.py OUT`: every G-code and STL gate, with its negative controls. `paths.py OUT --suppress-features` is the negative control of the whole run and must fail. `paths.py` calls these helpers:
   - `gates_c29.py`, `gfin_c29.py`, `gtile_c29.py`, `gcost_c29.py`, `gdoor_k2.py`, `gsocket_c29.py`, `gstand_k5.py`, `gshoulder_k7.py`, `gmiss_c29.py`, `gpadsup_c29.py` and `gstl_c29.py`;
   - `roads_c26.py`, the G-code road reader, from Candidate 26.
   It matches failing lines against [data/exceptions.json](data/exceptions.json) by plate SHA.
4. `present.py` (in Blender, on `OUT/Boeing747.blend`), then `figures.py`, `clip_c29.py` and `b12_sheet.py`: the views and their camera-clipping check.

Every check has a negative control that must fail; the logs print `NEGATIVE CONTROL OK`. Some controls compare against intermediate builds of this candidate and the unpublished Candidate 26 pilot, which lived on a temporary scratch volume and were deleted after publishing. Their results are recorded in [data/logs/](data/logs/). Without those inputs, those controls stop with an error; they never report a pass. Scripts from earlier candidates are in git history (Candidate 28: commit `442151c`).

**Coordinates.** `x` runs aft from the radome, `+y` is starboard and `z = 0` is the original tyre-plane datum; 1 unit = 1 mm. The generic 3MF and G-code helpers come from `Margaret/scripts/`.
