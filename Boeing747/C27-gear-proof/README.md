# Boeing 747: C27 gear proof plate (fixed, robust landing gear)

| Five gear units | Units in the socket gauge |
|---|---|
| ![The five C27 gear units](views/units.png) | ![All five units seated in the white socket gauge](views/gauge-seated.png) |

**Why this exists.** The owner printed the [C25 moving gear](../C25-moving-gear/README.md) and it failed: it was too small and fragile, and the pivots did not work. The C27 panel measured why:
- The loosest C25 pivot had only 0.008 mm clearance per side.
- In places the pivot eye was a single extrusion road.
- The eye-to-leg bond was 0.03–0.08 mm² per layer.
- Each leg weighed 0.03–0.05 g.

C27 replaces it with five fixed, one-piece gear units: no pins, pivots or loose parts.

**Print this plate first** to test strength and fit before printing the aircraft. It also holds a small white socket gauge with the five real keyed seats at their true positions, so the units can be tested without the fuselage.

## What changed against C25

| | C25 moving gear | C27 fixed gear |
|---|---|---|
| Parts per main gear | leg + truck (pivot) | one piece |
| Thinnest load section | 0.43 mm² (piston), 0.61 mm² (beam) | ≥ 1.69 mm² (beam), ≥ 2.0 mm² (struts, pistons, axle roots) |
| Main strut / axle | Ø 0.84–0.90 piston | Ø 1.80 / 1.65 strut, Ø 1.40 axle, 1.30 mm square beam |
| Mass per unit | 0.03–0.05 g leg | nose 0.064 g, body 0.096 g, wing 0.124 g |
| Stance | airborne oleo extension | static ground stance, trucks level, all 18 tyres on the table |

The tyres are kept at true scale: 46 × 16 in, which is 3.31 × 1.15 mm at 1:353. The positions, track and wheelbase are unchanged. Hubs are small and recessed. Doors are thickened to at least 0.90 mm and fused on, and the nose aft doors are restored. The thin positioner, brace rod, steering lugs and taxi light are left off because they cannot print robustly at this size.

## Print
- **File:** `Boeing747-C27-gear-proof.gcode.3mf`. It is the checked G-code, one plate, with no model objects, so Bambu Studio prints it exactly as checked and does not re-slice. `Boeing747-C27-gear-proof.3mf` is the editable project it came from.
- **Printer:** Bambu P2S, 0.4 mm nozzle, white PLA in AMS slot 1, no supports, no colour changes.
- **Time and filament:** 24 min 38 s, 2.31 g. The five gear units alone take 14.4 min and 0.50 g.
- **Axle roots:** each of the 18 axle roots prints with a slicer modifier that adds wall loops. It is already in the file.

## Digital checks (deposited G-code)
Every gate passes, and each has a negative control that fails as required. The C25 parts fail the strength gates.
- **Struts and beams:** at least 3 roads in every layer, chord ≥ 1.297 mm.
- **Axle slabs:** area ≥ 1.539 mm², no void.
- **Supports and bed contact:** no supports, no floating islands, tyre bed pads ≥ 6.81 mm².
- **Fit and seating:** key fit 0.216 mm per side, and the gauge seats are geometry-identical to the fuselage and wing seats.

The plate has **not been physically printed yet**. Your print is the test.

## Owner test
1. **Print and remove.** Let the plate cool, then flex it so the parts pop off. Do not pry the units by their struts. Note anything missing, stringy or drooping, especially the axles and the strut-to-beam corners.
2. **Fit in the gauge.**
   - The nose seat is the single seat at the end of the long bar.
   - The four main seats are at the T end: the wing seats are the outer pair and the body seats are the inner pair, left and right as on the aircraft.
   - Push each unit straight in by hand, with no trimming or sanding, until its shoulder sits flat.
   - Record for each unit: falls out, snug, needs force, or does not enter.
3. **Rocking.** Turn the gauge over so the five units stand on their 18 tyres on a flat surface. Press each corner lightly and note whether it rocks, and which tyre lifts if it does.
4. **Handling.**
   - Hold each unit by its key and push the wheels sideways and fore-aft with a fingertip (about 1 N). Note whether it springs back, bends or breaks.
   - Insert and remove each unit 3 times, then repeat the fit check.
5. **Report back** with:
   - photos: the plate, each unit, the gauge with all units, and the rocking test, with the old C25 parts beside the new units;
   - the fit per unit;
   - whether it rocks;
   - any breakage;
   - anything that looks too thin or toy-like.

## Next
After this proof passes, the full C27 kit follows. It fixes three airframe proportion errors found in the audit against Boeing's planning data:
- the aft-fuselage keel upsweep and tail cone;
- the mid-wing trailing edge;
- the tailplane root.

It uses these gear units, with white structure and black tyres.
