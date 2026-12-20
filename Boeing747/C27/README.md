# Boeing 747-121 N473EV: C27 kit (corrected airframe + robust fixed gear)

> **Newer: [C28](../C28/README.md).** C28 gives the gear the airborne look for the stand, with black tyres. Only the gear plate changes, and it is an opt-in experimental proof. Print its gear plate if you want that look; this C27 plate is still a valid fit and strength test of the static white gear.

**Status: opt-in. Digitally validated; physical proof pending.** The default kit stays C21 (`Boeing747/Boeing747-P2S.3mf`). C27 becomes the default only after you print the [gear proof v2](../C27-gear-proof/README.md) and confirm its [A1.4 checklist](../C27-gear-proof/README.md#owner-test-a14-checklist).

| On the stand | Tail cone and APU |
|---|---|
| ![C27 on the takeoff stand](views/cover.png) | ![Raised aft keel, tail cone and APU](views/tail-cone.png) |

![C21 (default) vs C27 (opt-in), same cameras: side, plan, tail cone, gear](views/before-after.png)

C27 does two things:
- **Corrects three measured airframe shape errors.**
- **Replaces the gear** with five fixed, one-piece units: the units on the gear proof plate v2.

The two-half fuselage, the joints and the stand are unchanged from C21.

- **Airframe fixes.**
  - **Aft belly and tail cone:** raised to the ACAP line; they were up to 3.7 mm low. The APU exhaust and the livery at the tailplane root follow the new skin.
  - **Mid-wing trailing edge:** extended to its node at x 122.4; it was up to 3 mm short.
  - **Tailplane root:** re-registered to ACAP (TE +4.6 / LE +3.0 at y 9.5; net chord +1.6). The elevator split follows it.
- **Gear. Digitally validated; physical proof pending.**
  - **Plate 4 is the proof v2 plate:** same G-code, all white, 24 min 5 s, 2.37 g for the plate (gear + gauge). The gear alone is 0.57 g.
  - **Tyres:** white tyres, as printed. You can paint them with matt black acrylic, brushing the tyre faces only.
  - **Dark tyres (C28):** a later option, a surface-only dark tyre skin on plate 4, offered only after your proof.
- **C25 moving gear:** PHYSICALLY FAILED on 2026-12-19 on your print (too small and fragile). Superseded.
- **C21 fixed-gear kit:** remains the DEFAULT.

## Plates (Bambu P2S, 0.4 mm nozzle, textured PEI)
| Plate | Content | AMS | Time | Filament | Colour changes |
|---|---|---|---|---|---|
| 1 | Fuselage L/R + tail | 1 Porcelain, 2 Evergreen, 3 Alloy, 4 Blue-black | 10h50m54s | 147.22 g | 248 (cap 281) |
| 2 | Wings and engines | slots 1, 3, 4 | 4h18m06s | 57.97 g | 113 (cap 141) |
| 3 | Takeoff stand, white | slot 1 | 58m15s | 13.28 g (cap 18 g) | 0 |
| 4 | Gear: five units + socket gauge (= proof v2 plate) | slot 1 white | 24m05s | 2.37 g (gear alone 0.57 g) | 0 |
| **Kit** | | | **16h31m20s** (cap 17h45m) | **220.84 g** (cap 251.05 g) | |

**Print from the one sliced file:** [`Boeing747-C27-all-plates.gcode.3mf`](Boeing747-C27-all-plates.gcode.3mf).
- It holds the checked G-code of all four plates, byte for byte, and has no model objects.
- Open it in Bambu Studio. It opens in Preview, already sliced, so Studio does not re-slice it.
- Select a plate and press **Print plate**. Do not auto-arrange or rotate.
- Plate 4 has one small painted support under the nose key. Snap it off after printing.
- If you already printed the proof v2 plate, skip plate 4: those units are the kit gear. A v1 proof print is superseded; do not use it.

**Editable projects:**
- `C27-P1-P3-airframe-stand.3mf` (plates 1–3);
- `proof/proof-gear-v2.3mf` (plate 4). It and `proof/proof-gear-v2.gcode.3mf` are byte-identical to the files in the gear proof v2 folder.

**Tail infill.** The raised aft keel took about 1.4 g out of the tail. Plate 1 therefore prints the tail section (x 130–188) at 100 % sparse infill, which keeps the centre of gravity within 0.30 mm of the stand peg. The modifier is inside the project; keep it if you re-slice.

## Assembly (digitally validated; physical proof pending)
1. **Fuselage halves:** join them with three 1.75 mm filament pins, 5.0 mm total, six holes (three per half), at x 31 / 124 / 173, as C21.
2. **Wings and engines:** as C21.
3. **Gear:**
   - Dry-fit the gear first. Push each unit straight into its keyed seat until the shoulder is flat:
     - the nose seat;
     - the body gear, inner pair;
     - the wing gear, outer pair, left and right as on the aircraft.
   - No glue is needed. A loose unit may take a small dot of removable adhesive (e.g. PVA). Never pry out glued gear.
4. **Stand:** lower the belly socket onto the peg at 15°. To remove the aircraft, lift straight along the peg axis before tilting.

**Proof-gauge note.** If a unit stops short of its seat in the gauge, check whether its door top touches the gauge underside. That is a gauge clearance issue, not a gear defect; tell us. The gauge has 0.279 mm there, while the aircraft seat leaves the door 0.20 mm by design, so the gauge is looser than the aircraft.

## What is to scale?
Exactly 1:353 against Boeing's ACAP manual:

| Dimension | Real | Model |
|---|---|---|
| Length | 70.66 m | 200.0 mm |
| Span | 59.64 m | 168.80 mm |
| Main-gear track | 11.0 m | 31.13 mm |
| Body gear track | 3.84 m | 10.87 mm |
| Tyres | 46 × 16 in | 3.31 × 1.15 mm |

Disclosures:
- **Gear:**
  - The struts are about 1.5× scale diameter, for strength.
  - The trucks sit level on the 15° stand, with no takeoff tilt. C21 is the takeoff-look alternative.
  - The taxi light, steering lugs, tilt positioner and brace rod are left off.
- **Tyres:** white, paintable.
- **Wingtip:** tip lower surface 18.50 vs ACAP M max 16.54 (+1.97). Retained because a dihedral cut puts the outboard nacelle below ACAP N.
- **Hub floors:** the bed-side hub-recess floors print as short cosmetic bridges (span ≤ 0.80, landing ≥ 0.15). At worst a floor sags slightly inside its 0.20 mm recess.

## Checks (digitally validated; physical proof pending)
Every check runs on the deposited G-code and has a negative control that fails. Every line is in `gates27.log`.
- **Gear identity:**
  - plate 4 is the proof v2 G-code (SHA `4a1f2749…`, plate `cb1e704dbc9d`); the superseded v1 file fails;
  - plate 1 holds no gear;
  - the 23 proof gear gates pass on it, with their controls failing;
  - the v2 mating faces are identical to v1, and the new webs clear the fuselage and the gauge by ≥ 0.10 mm.
- **Shape:**
  - S01 aft keel is at most 0.124 mm from the ACAP line (origin/main is 3.25 off and fails);
  - the livery at the tailplane root stays on the skin (+0.052 ≤ 0.12; the old slab, +4.56, fails);
  - the elevator split recess is ≥ 0.155 mm deep (≥ 0.15).
- **Joints:** all 6 pin holes print a void radius of 0.968–0.999 (0.95–1.05); pin engagement is 2.4 mm.
- **Stand:**
  - CG offset 0.30 mm (≤ 0.5);
  - base margin 43.68 mm;
  - tip angle 36.27° (≥ 35);
  - stand 13.28 g.
- **Second slice:** plates 2–3 are byte-identical; plates 1 and 4 differ only in travel/fill order on single layers. Every gate passes again.

Nothing in this kit has been physically printed. The proof v2 plate is your test.

## Rebuild
Run from the repo root with `B` = Blender, `S=Boeing747/scripts` and `OUT` a fresh folder:
```
"$B" -b --factory-startup --python-exit-code 1 -P $S/build.py -- $OUT
python3 $S/gear27_mesh.py $OUT          # needs trimesh + manifold3d
python3 $S/proof.py $OUT                # proof v2 plate -> $OUT/proof
python3 $S/gear27_gcode.py $OUT proof ; python3 $S/g_k.py $OUT <v1 OUT> ; python3 $S/g_l1.py $OUT
"$B" -b --factory-startup --python-exit-code 1 -P $S/assembly.py -- $OUT
python3 $S/slice.py $OUT --gear-plate=$OUT/proof/Boeing747-C27-gear-proof.gcode.3mf
python3 $S/paths.py $OUT ; python3 $S/paths.py $OUT --suppress-features
"$B" -b $OUT/Boeing747.blend --python-exit-code 1 -P $S/present.py -- $OUT
"$B" -b --factory-startup -P $S/render27.py -- $OUT $OUT/proof ; python3 $S/figures.py $OUT
python3 $S/sliced27.py $OUT/Boeing747-P2S.3mf $OUT/proof/Boeing747-C27-gear-proof.gcode.3mf $OUT/Boeing747-C27-all-plates.gcode.3mf
python3 $S/stage27.py $OUT <release> ; python3 $S/g_v1.py <release> ; python3 $S/g_d1.py <release>
```
