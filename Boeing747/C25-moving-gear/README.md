# Boeing 747: C25 moving main gear kit

> **PHYSICALLY FAILED on the owner's print (2026-12-19):** the gear was too small and fragile, and the pivots did not work. Do not print this kit.
> The measured causes: 0.008 mm pivot clearance per side, a single-road eye, and a 0.03–0.08 mm² eye bond per layer.
> Superseded by the fixed gear in [C27](../C27/README.md). Print its [gear proof v2](../C27-gear-proof/README.md) first. C21 remains the default kit.

| On the stand: Wing 47°, Body 9° | On a table: all trucks level |
|---|---|
| ![Main gear in the takeoff pose on the stand](views/stand-gear-closeup.png) | ![Main gear level for tabletop display](views/table-gear-closeup.png) |

The C25 kit gives the 747 four main gears whose trucks pivot. The fuselage, wings, engines, nose gear and stand are the C21 parts,
unchanged (git `2bd6acd`). Only the four fixed `Gear_L/R_Wing/Body` units are removed from plate 1. They are replaced by two
single-colour plates.

## Plates (Bambu P2S, 0.4 mm nozzle, 0.12 mm High Quality, textured PEI)
| Plate | Content | AMS | Time | Filament | Colour changes |
|---|---|---|---|---|---|
| P1 | Fuselage L/R + nose gear (C21 objects) | 4 colours (C21) | 10h36m41s | 147.44 g | 248 (cap 281) |
| P2 | Wings and engines (C21) | C21 | 4h16m52s | 57.62 g | 113 (cap 141) |
| P3 | Stand (C21, white) | slot 1 | 58m15s | 13.28 g | 0 |
| P4 | 4 main gear legs, door face down | slot 1 white `#F3F1E9` | 10m25s | 0.19 g | 0 |
| P5 | 12 trucks: B/C/D for each of the 4 legs | slot 4 blue-black `#243542` | 17m08s | 0.72 g | 0 |
| **Kit** | | | **16h19m21s** (cap 17h45m) | **219.25 g** (cap 251.05 g) | |

**Print from the one sliced file.** [`Boeing747-C25-all-plates.gcode.3mf`](Boeing747-C25-all-plates.gcode.3mf) holds the
checked G-code of all five plates, byte for byte: plates 1–3 airframe and stand, plate 4 legs, plate 5 trucks. Open it in Bambu
Studio. It opens in Preview with the five plates already sliced; select a plate and press **Print plate**. To try the gear first,
print only plates 4 and 5: 27 minutes and 0.91 g. Don't auto-arrange, rotate or switch to by-object sequence.

Why a sliced file:
- Bambu Studio re-slices any 3MF that contains model objects when it opens it. It keeps stored G-code only for a sliced file with no objects (`Plater.cpp`, `load_gcode_files`).
- Re-slicing the separate projects below gives the same trucks; the extrusion matches on every layer.
- On the legs, it changes the supports under the four pivot eyes by up to 0.29 mm of filament (R Wing). Those supports weren't re-checked.
- One editable project can't hold the whole kit either. Bambu ignores `resolution` set on an object, and the trucks need 0.002 while the rest uses 0.012. At 0.012 the trucks lose 1.5% of their material, fit walls included.

Files:
- `Boeing747-C25-all-plates.gcode.3mf`: the print file with all five plates. The plate 5 picture is drawn from its toolpaths, because the sliced trucks project's own picture is blank.
- `C25-P1-P3-airframe-stand.3mf`, `C25-P4-legs.3mf`, `C25-P5-trucks.3mf`: the editable projects the G-code came from.

The final full-kit slice (run 3) agrees with run 2 within 1 s and 0.00 g. The P4 G-code is identical to the accepted §25.18 V1 trial. P5 is the frozen file from run 1; the run 3 re-slice has identical extrusion roads (G8 24/24).

**P4 (legs).** Each leg is two locked objects: `Leg_X~E` (the eye, Classic walls) and `Leg_X` (the strut, Arachne). They print welded
into one body. Do not move, split or re-arrange the objects. Stations along +x at y128 are:
- L Wing at x107;
- L Body at x121;
- R Body at x135;
- R Wing at x149. This leg is turned 90° on the bed on purpose (§25.17).

**P5 (trucks).** There are four trays. L Wing and L Body are at x87–111; R Wing and R Body are at x163–187. Each tray is a row B→C→D in +x.
- Every truck prints on a small carrier. Snap the carrier off after printing.
- No letters are engraved. As soon as each truck comes off the bed, pen its letter on the inboard web.

Colour concessions (accepted):
- The pistons and the eye are white rather than alloy.
- The truck hubs are blue-black.

## Truck letters
The B, C and D trucks differ only in the peg diameter, so only the fit in the leg's bore changes:
- **B** is the loosest: the bore is about 0.016 mm larger than the peg.
- **C** is nominal: about 0.002 mm of clearance.
- **D** is the tightest: about 0.016 mm of interference.

These values are bore minus peg, measured from the sliced G-code; a negative value is interference. They are selectable options, not physically qualified fits.

## Assembly
1. Print P1–P5. Keep the P5 trays in their rows. Before taking each truck off the bed, pen its letter (B, C or D) on the inboard web, then snap off its carrier.
2. Remove the P4 leg supports from under the strut. The short pin under the eye (the pivot-pin end) is **part of the leg: never cut it off**. The bore and eye carry no supports.
3. Stand a truck level on its four tyres on the table, and lean a ruler on edge against its two **inboard** tyres so it can't slide away. Keep it standing level on all four tyres (pitch 0°) while you lower the leg. Never lift the front of the truck.
4. Hold the leg strut-up with the door outboard. Lower it so the eye sits on the axle line just **outboard** of the peg tip, with the pivot pin between the two outboard tyres.
5. Press the end of the pivot pin with a fingertip straight **inboard** along the transverse peg (axle) axis, about 0.6 mm, until the eye seats against the truck's collar. Keep the truck pitch within −10°…+5° while inserting (checked in CAD down to −10°, up to +5°; at +10° the clearance is only .043–.064 mm).
   - Try **C** first.
   - Stop at about 1 N (100 g on a kitchen scale), or if the plastic whitens or bends.
   - If C won't go in, use **B** (looser).
   - If C turns too freely, or droops from the 47° pose within a minute, use **D** (tighter).
   - Don't glue, sand, drill or lubricate the peg or the bore. Keep the spare letters.
   - If no letter is viable (B won't go in, or D still droops), stop and use the C21 fixed gear (see Named alternatives).
6. Dry-fit each leg's key into its C21 seat: left or right, Wing or Body, per the object name and the map CSV. The left and right legs are mirror parts. Then follow the C21 steps for glue, stand and display. Keep glue away from the eye and truck.
7. **On the stand:** turn the trucks by hand, front axle up, to **Wing 47°** and **Body 9°** relative to the aircraft. Don't add the stand's 15° (see the [angle figure](views/angle-guide.png)).
   **Droop check, per family:** after one minute the Wing trucks must still sit at 47° and the Body trucks at 9°. If a truck has drooped, change to the next tighter letter (C → D).
8. **On a table:** turn all four trucks to **0°** (level). In the CAD scene all 16 main tyres and the nose tyres touch the table plane at z = 0.000. Physical tabletop holding hasn't been tested, so check the trucks stay level after setting the aircraft down.
9. Record which letter fits each station; this is feedback for a later qualification.

## Not qualified by test
Physical holding torque of the B/C/D fits and tabletop behaviour have not been tested on a printed kit. The fits are measured
on the sliced G-code and the CAD meshes only.

## Recorded concessions
1. **Colours.** The pistons and the eye are white rather than alloy. Each truck is one colour, blue-black (no alloy hubs or beam).
2. **Silhouette loss against the published C21 gear** (mm²; cap = measured + 10%; R equals L within 1e-4):
   - Wing: front 2.300 (cap 2.53), side .831 (cap .91).
   - Body: front .714 (cap .79), side 1.520 (cap 1.67).
   - Sources:
     - the 47° display pose (C21: 50°);
     - the run262 leg detail (door webs, upper leg, medians .2–.3 mm);
     - the one-colour trucks;
     - the visible pivot-pin end.
   - Of the Body side loss, 1.234 mm² is the C21 **tilt positioner**, the rod from the truck beam to the leg. The kit truck pivots,
     so that rod is not present. The C21 drag brace is present in the kit leg at its run262 position.
3. **Silhouette gain** (mm²): Wing front .172, side 1.263; Body front .261, side .528.
4. **Tyre low point** against C21: Wing +.118 mm, Body +.050 mm.
5. **R Wing torque-link cover** is .9304 against a floor of .9301 (C21 − .05). The §25.17c waiver (.9286) was not used.
6. **Stand clearance** swept over the Body truck range is 1.096 mm, against C21's 1.098.
7. **Truck pitch at +10° during insertion** gives only .043–.064 mm of descent clearance. Hence the level-truck rule in step 3.
8. **The pivot-pin end is visible** between and outboard of the tyres.

## Evidence
- `gates25.log`: every gate and every negative-control line (including G4 fit, G5 motion, G9 likeness/key/stand).
- `map-c25-kit.csv`: plate, tray, hand, family, letter, bed position and mating leg for each part.
- `Boeing747-C25-kit.blend`: two scenes, "Stand (Wing 47 / Body 9)" and "Table level (0)".
- `views/`: matched renders: assembled, port-side orthographic and gear close-up, in each pose.
- `views/g9/`: matched C21-vs-kit gear views (front, side, ¾) for Wing and Body.
- `views/brace/`: the drag brace (red) at its run262 position in the kit leg, in side and ¾ views.
- `SHA256SUMS`: hashes of the print files, blend, map and pre-test plate.
- `scripts/`: the as-run kit, fit, motion, weld and gate scripts. They read the session's local pilot inputs (absolute paths), so they document the method rather than rebuild the kit standalone. The exception is `sliced25.py`, which rebuilds the print file from this folder: first `python3 scripts/thumb25.py C25-P5-trucks.3mf 1 p5.png 512` and the same with `p5s.png 128`, then `python3 scripts/sliced25.py . out.gcode.3mf --thumb 5 p5.png p5s.png`. The result is byte-identical to the published file.

## Optional joint pre-test
[`pre-test/C25-MOD-NOT-R7.3mf`](pre-test/C25-MOD-NOT-R7.3mf) is a separate 27-minute, 1.47 g single-colour plate: 20 hand-held joints in fit sizes A–E for each gear position. The grips don't fit the aircraft. Print it first if you want to see how the pin fit behaves on your printer before the 16-hour kit. Use [Pairing.png](pre-test/Pairing.png), [Assembly.png](pre-test/Assembly.png), [print-sheet24.txt](pre-test/print-sheet24.txt) and [results24.csv](pre-test/results24.csv).

## Named alternatives
- C21 fixed gear: [`../Boeing747-P2S.3mf`](../Boeing747-P2S.3mf), git `2bd6acd`, SHA `2ef9d0146d787c12787836ea551f78c99f9994d95949f329b95fc830e4ca37f0`.
- Run333 joint pre-test: `pre-test/C25-MOD-NOT-R7.3mf`, SHA `e3a55af4c3c4e5eafe65ebde8be021db0b2105ce7d1583567d1b648bc39a7aa4`.
