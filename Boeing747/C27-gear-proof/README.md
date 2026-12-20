# Boeing 747: C27 gear proof plate v2 (fixed, robust landing gear)

> **Newer: [C28](../C28/README.md).** C28 gives the gear the airborne look for the stand, with black tyres. Only the gear plate changes, and it is an opt-in experimental proof. Print its gear plate if you want that look; this C27 plate is still a valid fit and strength test of the static white gear.

**Status: digitally validated; physical proof pending.** Print **v2**: `proof-gear-v2.gcode.3mf`.

> **v1 SUPERSEDED: key/shoulder bed faces print over air (D-5). Do not print.**
> The v1 files are in [`v1-superseded/`](v1-superseded/) only for traceability. If you already printed v1, its
> gauge-fit result is advisory only, because droop on the bed side may tighten the key. Judge the fit with v2.

| Five gear units (v2) | Units in the socket gauge |
|---|---|
| ![The five C27 gear units, v2](views/units.png) | ![All five units seated in the white socket gauge](views/gauge-seated.png) |

![The v2 proof plate as sliced](views/proof-plate.png)

## Why the plate exists
The owner printed the [C25 moving gear](../C25-moving-gear/README.md) and it failed: it was too small and fragile, and the pivots did not work. The C27 panel measured why:
- the loosest C25 pivot had 0.008 mm clearance per side;
- in places the pivot eye was a single road;
- the eye bond was 0.03–0.08 mm² per layer;
- each leg weighed 0.03–0.05 g.

C27 replaces this with five fixed, one-piece gear units: no pins, pivots or loose parts.

Print this plate first. It tests strength and fit before you print the aircraft. It also holds a white socket gauge with the five real keyed seats at their true positions, so you can test the units without the fuselage.

## What changed in v2 (D-5)
The units print lying on their side. In v1, the bed-facing side of the key and seating shoulder printed over air, so it could droop and tighten the fit. v2 changes only non-mating faces:
- **Web under the shoulder.** A 45° web on the bed side supports the shoulder.
- **Self-supporting key taper.** A 45° taper on the main keys' bed-side wall, which is a clearance face.
- **Supported faces.** Small 45° webs and flares under the other bed-facing faces.
- **Nose key.** The nose key keeps its v1 shape. It has one small painted slicer support under it (ruled fallback F2) and a 0.45 mm chamfer on the shoulder's bed-side edge (F1).

These parts did not change:
- the key top and side walls;
- the shoulder bearing face;
- the seats in the aircraft and the gauge.

Checks against v1:
- **Mating faces:** identical to v1 within 0.001 mm.
- **Key size and depth:** each v2 key fits inside the v1 key; engaged depth is 1.29–2.67 mm (≥ 1.00).
- **Clearance:** the new material clears the fuselage, the wing seats and the gauge by ≥ 0.10 mm.

## What changed against C25

| | C25 moving gear | C27 fixed gear |
|---|---|---|
| Parts per main gear | leg + truck (pivot) | one piece |
| Thinnest load section (deposited) | 0.43 mm² (piston) | ≥ 1.67 mm² (beam), ≥ 2.10 mm² (struts, pistons) |
| Main strut / axle | Ø 0.84–0.90 piston | Ø 1.80 / 1.65 strut, Ø 1.40 axle, 1.30 mm square beam |
| Mass per unit (deposited) | 0.03–0.05 g leg | nose 0.076 g, body 0.096 g, wing 0.137 g |
| Stance | airborne oleo extension | static ground stance, trucks level, all 18 tyres on the table |

The tyres are true scale, 46 × 16 in (3.31 × 1.15 mm at 1:353). Gear positions, track and wheelbase are unchanged.

## Print
- **File:** `proof-gear-v2.gcode.3mf`. It holds the checked G-code on one plate with no model objects, so Bambu Studio prints it exactly as checked and does not re-slice. `proof-gear-v2.3mf` is the editable project it came from.
- **Printer:** Bambu P2S, 0.4 mm nozzle, white PLA in AMS slot 1. No colour changes.
- **Time and filament:** 24 min 5 s, 2.37 g for the whole plate (gear + gauge). The five gear units alone take 0.57 g (about 14 min).
- **Slicer settings already in the file:**
  - axle-root wall modifiers;
  - a shoulder modifier;
  - one painted support under the nose key.

## Digital checks (deposited G-code)
Every gate passes, and each has a negative control that fails as required.
- **Strength:** struts and beams have ≥ 3 roads per layer, chord ≥ 1.297 mm. The thinnest connected section is 1.67 mm² (C25 piston 0.43). Axle slabs are ≥ 1.539 mm² with no void. The C25 parts fail these gates.
- **No section printed over air:** v2 has 0 unanchored runs; v1 fails with 29–43 per unit.
  - Hub floors (allowed class): the bed-side hub-recess floors are short cosmetic bridges, allowed only if span ≤ 0.80 and landing ≥ 0.15 mm.
- **Supports:** the only support is the one under the nose key, and it sits only under the key.
- **Bed contact:** tyre pads ≥ 6.81 mm².
- **Fit:** the key clears the gauge socket by 0.217–0.219 mm per side (≥ 0.12). The gauge seats are geometry-identical to the aircraft seats.

## Owner test (A1.4 checklist)
1. **Print and remove.**
   - Let the plate cool, then flex the plate so the parts pop off. Do not pry the units by their struts.
   - **Snap the support from each key.** Only the nose unit has one: a small tab under its key.
   - Note anything missing, stringy or drooping, especially the axles and the strut-to-beam corners.
2. **Fit in the gauge.**
   - The nose seat is the single seat at the end of the long bar. The four main seats are at the T end: wing gear is the outer pair and body gear the inner pair, left and right as on the aircraft.
   - Push each unit straight in by hand until its shoulder sits flat. Do not trim or sand.
   - Record each unit as: falls out / snug / needs force / does not enter.
3. **Rocking.** Turn the gauge over so the five units stand on their 18 tyres on a flat surface. Press each corner lightly and note whether it rocks, and which tyre lifts.
4. **Handling.**
   - Hold each unit by its key and push the wheels sideways and fore-aft with a fingertip (about 1 N). Note whether it springs back, bends or breaks.
   - Insert and remove each unit 3 times, then repeat step 2.
5. **Hub floors.** Look at the eight main hub floors (bed side) for droop.
6. **Report back:**
   - photos of the plate, each unit, the gauge with all units, and the rocking test, with the old C25 parts beside the new units;
   - the fit per unit;
   - whether the gauge rocks;
   - any breakage or hub-floor droop;
   - anything that looks too thin or toy-like.

## Next
The full kit is [C27](../C27/README.md), opt-in and pending this proof. It uses these v2 gear units as its gear plate, with white tyres that you can paint.

C21 stays the default kit until you confirm steps 1–5. Dark tyres are a later option (C28, a dark tyre skin on the tyre faces only), and only after this proof.
