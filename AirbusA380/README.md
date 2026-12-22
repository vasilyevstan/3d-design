# MERIDIAN 380: Airbus A380-861 at 1:250 (290.9 mm)

![The A380 in its four print colours on the white stand, gear down](views/stand-ams.png)

**N6 status: the main gear now has the take-off position.** P4 prints two sets of the four main bogies:
- a **take-off set** (`-T`) for the stand: front axle low, wing gear 18°, body gear 13.5°, hanging 0.2 mm lower like an extended oleo;
- a **level set** for the table: all 22 tyres on the table.

You **choose one set and glue it once**, or hold it with removable putty if you want to swap later (putty is not gated). The bogies do not move by themselves: two gravity-pivot designs failed the printed-play check (N5 A1; N6 A3, Ø1.75/1.80 mm). Everything else is N5: plates P1, P2, P3, P5 and P6 are byte-identical to `193ca60`.

| Stand set: take-off tilt, front axle low | Table set: level |
| --- | --- |
| ![Main gear on the stand with the take-off set](views/n6/gear-closeup-side-stand-set-ams.png) | ![Main gear on the table with the level set](views/n6/gear-closeup-side-table-set-ams.png) |
| ![Three-quarter view, take-off set](views/n6/gear-closeup-q34-stand-set-ams.png) | ![Three-quarter view, level set](views/n6/gear-closeup-q34-table-set-ams.png) |

Grey versions: [stand side](views/n6/gear-closeup-side-stand-set-grey.png) · [table side](views/n6/gear-closeup-side-table-set-grey.png) ·
[stand three-quarter](views/n6/gear-closeup-q34-stand-set-grey.png) · [table three-quarter](views/n6/gear-closeup-q34-table-set-grey.png).

**On the stand the aircraft is 15° nose-up, the stand base is level, and the take-off bogies hang close to level relative to the ground, as on a real A380 just after lift-off.** Before this fix, the blend opened with the aircraft level and the stand tilted under it, so the take-off bogies looked 18° toe-down under a level fuselage. The blend now opens on the scene **Stand (take-off)**, posed as the model stands on a desk. A second scene, **Table (level set)**, shows the table stance. The print files did not change.

![Real A380 climbing after lift-off compared with the model on its stand](views/n6/stand-vs-climb-photo.png)

| Blend scene "Stand (take-off)", seen level from the side | Blend scene "Table (level set)" |
| --- | --- |
| ![The model on its level stand, 15 degrees nose-up, take-off bogie set](views/n6/blend-stand-scene-ams.png) | ![The model resting level on the table set](views/n6/blend-table-scene-ams.png) |

What N5 delivered, still true in N6:
- The model is now **1:250**: 290.9 mm long, 319.0 mm span. It was 200 mm in N4.
- The **body prints as one piece**, diagonally on the P2S bed.
- **All five gear legs are glued down** in the take-off/landing state, and the main-gear bays are closed as on the real aircraft.
- The gear is resized to the Airbus data. The nose gear was rebuilt:
  - wheel spacing 4.20 mm;
  - steering collar, torque link and drag brace;
  - open aft doors hanging close to vertical.

**Not delivered:**
- The bogies do not tilt or level themselves. The take-off angle comes from the set you glue. See [Disclosures](#disclosures).
- The gear does not retract, and the tyres do not spin.

The previous retractable 200 mm version (N4, kit-11) is in git history at commit `93d92b5`.

**MERIDIAN 380** is an original livery:
- warm-white body;
- charcoal windows, titles and tyres;
- alloy-grey wings and engine metal;
- a red fin with a large white `380`.

The shape follows delivery-era A6-EDA (MSN 011, Engine Alliance GP7270).

**Digitally validated; not physically printed.** Every print gate was measured on the sliced G-code in the shipped file, not on a render. The four-model panel review is in [REVIEW.md](REVIEW.md).

| | |
| --- | --- |
| ![Just after lift-off on the stand, gear down](views/liftoff-ams.png) | ![Low three-quarter view on the table](views/q34-low-ams.png) |
| ![Side view](views/side-ams.png) | ![Plan view](views/plan-ams.png) |
| ![Nose gear: steering collar, torque link, open aft doors](views/gear-nose-ams.png) | ![Body gear, six-wheel bogie on a round strut](views/gear-body-ams.png) |
| ![Wing gear](views/gear-wing-ams.png) | ![Flight deck and nose](views/cockpit-ams.png) |
| ![GP7270 engines](views/engine-ams.png) | ![Fin and tail cone](views/tail-ams.png) |

These are Blender renders of the printable geometry, not photographs of a print. Grey versions for judging the surface:
[side](views/side-grey.png) · [plan](views/plan-grey.png) · [front](views/front-grey.png) · [rear](views/rear-grey.png) ·
[cockpit](views/cockpit-grey.png) · [cockpit front](views/cockpit-front-grey.png) · [cockpit side](views/cockpit-side-grey.png) ·
[engine](views/engine-grey.png) · [wing root](views/wingroot-grey.png) · [tail](views/tail-grey.png) · [nose gear](views/gear-nose-grey.png) ·
[body gear](views/gear-body-grey.png) · [wing gear](views/gear-wing-grey.png) · [belly](views/belly-down-grey.png) ·
[stand](views/stand-grey.png) · [stand side](views/stand-side-grey.png) · [lift-off](views/liftoff-grey.png) ·
[low three-quarter](views/q34-low-grey.png) · [wing leading edge](views/wing-le-grey.png) · [wing trailing edge](views/wing-te-grey.png) ·
[wingtip](views/wingtip-grey.png).

**Before (N4, 200 mm) and after (N5, 1:250).** Each pair uses the same camera at matched scale.
- The lift-off and low three-quarter pairs use the published N4 images byte for byte.
- In the two main-gear pairs the published N4 geometry is re-rendered with the table hidden, because the N4 close-up camera sat below the table.

| | |
| --- | --- |
| ![Lift-off on the stand, before and after](views/n5/g15/liftoff-ams-before-after.png) | ![On the table, before and after](views/n5/g15/q34-low-ams-before-after.png) |
| ![Nose gear, before and after](views/n5/g15/gear-nose-ams-before-after.png) | ![Body gear: re-render of published 93d92b5 geometry, table hidden](views/n5/f2b/gear-body-ams-before-after-table-hidden.png) |

Grey and wing-gear pairs: [lift-off](views/n5/g15/liftoff-grey-before-after.png) ·
[table](views/n5/g15/q34-low-grey-before-after.png) · [nose gear](views/n5/g15/gear-nose-grey-before-after.png) ·
[body gear](views/n5/f2b/gear-body-grey-before-after-table-hidden.png) ·
[wing gear](views/n5/f2b/gear-wing-ams-before-after-table-hidden.png) ·
[wing gear grey](views/n5/f2b/gear-wing-grey-before-after-table-hidden.png).

## Print it

**To print, open [AirbusA380.gcode.3mf](AirbusA380.gcode.3mf) in Bambu Studio.** It holds the checked G-code of all six plates, byte for byte, and no model objects, so Bambu shows each plate as sliced and does not re-slice it. To change settings, open the two projects in `editable-3mf/` instead. Bambu re-slices them on open, and the re-slice is not byte-identical: P1 differs by up to 0.03 mm³ per layer and P4 by one move.

**Print the gear plates P4 and P5 first** (57 min). Dry-fit the five legs and both bogie sets before committing 16.5 h to the body.

| AMS slot | Colour | Used for |
| --- | --- | --- |
| 1 | Warm white `#F3F1E9` | body, nacelles, stand, nose doors |
| 2 | Charcoal `#383C42` | windows, flight deck, titles, fan faces, bogies and tyres |
| 3 | Alloy grey `#A9ADB2` | wings, stabilizers, spars, inlet lips, gear legs |
| 4 | Red `#CF263B` | fin |

Settings: Bambu PLA Basic, 0.4 mm nozzle, Textured PEI plate, 0.20 mm first layer, then 0.12 mm layers.

| Project | Plate | Parts | Time | PLA incl. purge | Colour changes |
| --- | --- | --- | ---: | ---: | ---: |
| [AirbusA380-P2S.3mf](editable-3mf/AirbusA380-P2S.3mf) | P1 body | one-piece fuselage, diagonal on the bed, tree supports | 16:28:46 | 230.73 g | 279 |
| | P2 flying surfaces | wings, stabilizers, forward/aft/tail spars | 3:44:38 | 43.76 g | 0 |
| | P3 powerplants | four GP7270 engines with pylons | 6:05:53 | 83.95 g | 168 |
| | P6 stand | stand and the nose aft-door pair | 1:38:25 | 28.85 g | 0 |
| [AirbusA380-gear-P2S.3mf](editable-3mf/AirbusA380-gear-P2S.3mf) | P4 bogies | two sets of four main bogies (level and take-off `-T`, tyres integral) and the nose wheel pair | 0:44:24 | 3.23 g | 0 |
| | P5 legs | five legs | 0:12:09 | 0.37 g | 0 |
| **Total** | | 39 STL parts on 6 plates | **28:54:15** | **390.89 g** | **447** |

These are within the ruled caps of 36 h, 450 g and 4 colours.

SHA-256:
- `AirbusA380.gcode.3mf` `c50f00abb43f641a4c9ec27e091e0240faa8a7b10b5c775ef53916909fc8c32c`
  - Only plate 4 changed (`c8bb753c`). Plates 1, 2, 3, 5 and 6 are byte-identical to N5.
- `AirbusA380-P2S.3mf` `12f5de88bc218db737bbb2aae25c65a99065dc4245ab8f5f21fcedbccb0af7ae` (unchanged)
- `AirbusA380-gear-P2S.3mf` `e57f9a2fae546f6bfd178bfa662104d70260525af9a6ae0a1de97ad14f25d4d4`
- `AirbusA380.blend` `fb744ce705a1c0d07bd19969aaf659e6ddbbe46453ca2e3614744667f219936d` (inspection file only; posed by `scripts/n6/n6_blend_pose.py`)

Per-file hashes are in [data/n6-publish-manifest.sha256](data/n6-publish-manifest.sha256).

**Supports.**
- **Body:** the body prints on tree supports. Support blockers keep the three leg sockets (BR, BL, nose) clear: only 0.003–0.004 mm³ remains in each, and the socket roofs print as anchored bridges. Pull the bay and belly supports straight down. Remove the stand-socket supports along the 15° key axis.
- **Stand plate:** the nose aft doors print upright with a small door-only tree support under their connector. Snip it off.

## Assembly

1. **Airframe.** Slide the forward and aft spars through the body's wing-root sockets and push each wing on. The tail spar carries the stabilizers. Glue the engine pylons to their wing positions.
2. **Bogies: choose the set, then glue it once.**

   | Set | Parts | Use | Pose |
   | --- | --- | --- | --- |
   | Level | WR-, WL-, BR-, BL-bogie | standing on the table | level; all 22 tyres on the table |
   | Take-off | WR-, WL-, BR-, BL-bogie-T | on the stand | front axle low: wing gear 18°, body gear 13.5° |

   Each bogie has an up-open notch. The leg's square key bar (1.40 mm) drops into it, and the lug goes up between the leg's two cheeks. L and R parts are mirror images: WR goes on the right wing leg, BL on the left body leg, and so on.
   1. **Dry-fit.** Hold the model upside down and press the bogie onto its leg until the bar rests flat on the notch floor. The lug should sit centred between the cheeks without forcing. On the take-off set, the end with the lower wheel row points forward.
   2. **Glue.** Put one small drop of medium or gel CA on the notch floor only, never on the cheeks. Seat the bar and hold it for 20 s; the notch floor sets the angle.
   3. **Check from the side:** take-off set about 18° (wing) and 13.5° (body); level set flat. Let it cure for 10 min.
   4. **Optional swap (not gated).** To change sets later, use a removable putty thinned to about 0.1 mm on the notch floor instead of CA. Pull a bogie straight down along the leg, without twisting, roll the putty off and fit the other set. Keep the layer thin: thick putty lifts the take-off set towards the belly (0.66 mm margin) or makes the level set rock. Never load the cheeks sideways.
3. **Legs: dry-fit, check the hand, then glue.** The keys are **not mistake-proof** (a wrong-hand leg can still be pushed in, with only 0.036 mm of interference). For each of the five legs:
   1. Dry-fit the leg in its socket.
   2. Check the hand:
      - wing-gear side stay outboard;
      - trimmer rod aft;
      - tenon chamfer inboard-forward.

      BL and BR are mirror images, so swapping those two is harmless.
   3. Centre the leg sideways in its socket.
   4. Press it **aft** against the back wall of the socket. This sets the yaw within 1.5°; unpressed it can twist about 5°.
   5. Hold for 15 s while thin CA wicks in.

   Then set the aircraft on a flat table and check that all 22 tyres touch before the glue cures. Do this check with the level set; the take-off set is for the stand.
4. **Nose aft doors.** The two aft doors are one white part, joined by a hidden bridge. Key the bridge up into the open aft nose bay, with the doors hanging beside the leg, and glue it.
5. **Stand.** Dry-fit the peg gently first; the physical fit is not verified. Then lower the aircraft onto the peg along the 15° key axis.

## Gear sizes against the Airbus data (1:250)

All 31 rows are measured in the model against the Airbus Aircraft Characteristics at 1:250 (mm). One row fails, and it is disclosed.

| Row | Model | Airbus ÷ 250 | Δ | Verdict |
| --- | ---: | ---: | ---: | --- |
| Nose axle X / Z | 19.880 / 2.540 | 19.880 / 2.540 | 0.000 | ok |
| Nose tyre diameter / width | 5.080 / 1.820 | 5.080 / 1.820 | 0.000 | ok |
| Nose wheel spacing / inner gap | 4.200 / 2.380 | 4.200 / 2.380 | 0.000 | ok |
| Nose strut / piston diameter | 1.499 / 1.179 | 1.500 / 1.180 | −0.001 | ok |
| Nose aft door, lowest Z | 8.000 | 8.000 | 0.000 | ok |
| Nose DIM A (ground to boss) | 1.600 | ≥ 1.60 | – | ok |
| Wing-gear strut X / Y / diameter | 134.300 / 24.912 / 1.880 | same | 0.000 | ok |
| Wing-gear axles X | 130.900, 137.700 | same | 0.000 | ok |
| Wing-gear wheel spacing | 5.400 | 5.400 | 0.000 | ok |
| Body-gear axles X | 140.604, 147.404, 154.204 | same | 0.000 | ok |
| Body-gear strut X / Y / diameter | 147.900 / 10.528 / 1.899 | 147.900 / 10.528 / 1.900 | −0.001 | ok |
| Body-gear wheel spacing | 6.12 (6.20 middle axle) | 6.20 | −0.08 | ok (3 %) |
| Main tyre diameter, wing / body | 5.600 / 5.600 | 5.600 | 0.000 | ok |
| Wheelbase, nose to wing / body gear | 114.420 / 127.524 | same | 0.000 | ok |
| Track, body / wing gear | 21.056 / 49.823 | 21.056 / 49.824 | −0.001 | ok |
| Belly height at the body gear | 6.663 | 6.640 | +0.023 | ok |
| **Belly height at X 26** | **9.541** | **9.360** | **+0.181** | **FAIL** (the frozen body shape; disclosed) |

On the table, the stance check takes the **as-printed** seats of all five legs. It solves the resting plane at both centre-of-gravity estimates: X 133.42 mm (CAD) and X 140.52 mm (from the packed G-code).
- All 22 tyres are within 0.017 mm of the table, the nose tyres included.
- Pitch is 0.071°, roll 0.000°.
- The nose carries 10–16 % of the weight.
- Every part other than the tyres sits at least 1.49 mm above the table.

## Disclosures

The lead's rulings list these as shipped exceptions. N5 was ACCEPTED WITH FIXES; N6 (the P4 bogie sets) is ACCEPTED.

1. **Gear and bogies (N6):**
   - P4 has two main-bogie sets: a level set for the table and a take-off set (`-T`) for the stand (wing gear 18°, body gear 13.5°, front axle low). The take-off set hangs 0.2 mm lower, as the real oleo extends at lift-off.
   - **You choose one set per leg and glue it once** with a small drop of CA on the notch floor. The joint is not hinged or automatic, and it is not meant to be swapped.
   - **Optional removable putty** lets you change sets by hand. This is **not gated**: the angle and retention with putty are unverified.
   - **Automatic tilt was not delivered.** Two gravity-pivot designs failed the printed-play gate: N5 A1 (0.00–0.04 mm against the 0.06 minimum) and N6 A3 (Ø1.75 / Ø1.80 mm journals: 0.050 minimum, 0.237 maximum, against 0.06–0.20). A snap-on clip also failed its printed-fit gate.
   - The BR/BL take-off lugs are 1.10 mm thick above the key bar (lead amendment A4), so they clear the printed fork cheeks. This is hidden inside the fork.
   - Measured on the printed geometry, with each bar seated on its full notch floor, the take-off set:
     - seats at 18.009° / 13.504°;
     - clears the leg by ≥ 0.174 mm and the belly by ≥ 0.658 mm;
     - has no point more than 0.02 mm inside the leg.

     The glue clearance is 0.09–0.11 mm. The level set keeps the table stance below.
   - **Stand clearance** to the take-off set is bounded at ≥ 3.4 mm by the challenger's independent check, not by the build script.
   - **Gate history:** the obsolete "centred bogie" control was replaced by a full-footprint seated control, not waived.
   - The tyres do not spin, and the gear does not retract.
2. **Windows and cockpit carry the 200 mm detail scaled ×1.4546, not re-tuned for 1:250** (G11 failed by the fallback):
   - Cabin windows are 1.396 × 1.775 mm against the real-scale 1.04 × 1.48.
   - The cockpit pane-1 sill sits at |Y| 5.42 against 3.72–4.15.
   - Cockpit post 0 prints 0.390 mm wide (0.291 in CAD).
   - The closed belly and wing-bay doors have no seam lines.
3. **Body mesh:**
   - 4 white and 2 alloy faces cross, at single sites under 0.15 mm.
   - The sliced G-code shows no new wall break at those sites, but there is one open 7.552 mm alloy wall run at bed Z 9.20.
4. **Isolated starts and thin features** (from the sliced G-code):
   - **P1 (body):**
     - 2 isolated starts: in the nose bay (L36, Z 4.40, 0.146 mm²) and on the fin (L502, Z 60.32, 0.243 mm²).
     - 1,351 narrow layer-region occurrences that persist across layers (787 more that do not).
     - 101 of 824 tagged bridges have less than 0.03 mm of landing at one end.
   - **P2 (flying surfaces):** 6 isolated starts on the flap-track fairings, 1.36–2.36 mm² each. They are **new at 1:250**: the published 200 mm P2 has none. Expect a small curl on the inboard side of those fairings.
   - **P5 (legs):** 46 narrow items. 44 are the same as in the k13 legs; 2 are new, on the nose leg at the inserted 0.14 mm slab.
   - **P6 (stand):** 20 narrow items, on the 0.38 mm door-leaf edge and the stand-neck top (≤ 0.19 mm²). The stand base has 3 unanchored bridges of 1.0–3.9 mm.
5. **Belly height at X 26** is 9.541 mm against 9.360 (+0.181). The body shape is frozen.
6. **Leg fit:**
   - The 0.40 mm chamfer keys are not mistake-proof: a wrong-hand leg collides by only 0.036 mm.
   - Three small offsets are built into the legs:
     - Each tenon is moved 0.10 mm aft, so the pressed-aft leg lands on its station.
     - The BR/BL land and tenon sit 0.14 mm into the leg.
     - The nose leg is 0.14 mm longer, so the nose tyres meet the table.
   - The wing-leg tenon tips are 0.15 mm shorter, so the shoulder seats before the tip reaches the socket roof.
   - Body-gear and nose yaw with the leg pressed aft: 0.22 / 0.50 / 0.56°. Unpressed: 5.41 / 5.40 / 4.95°.
7. **Stand fit:**
   - 1,053 of 1,057 complete sample rays measure 0.15–0.25 mm. The four outliers are 0.095, 0.104, 0.257 and 0.257 mm, and all clear.
   - Two edge rays at the socket mouth are incomplete.
   - Tipping needs a 48.8° tilt (127 g aircraft on a 28 g stand).
   - The physical fit is not verified.
8. **Table stance:** the passing stance above is a digital result for the as-printed seats at both centre-of-gravity estimates. It is not a physical test.
9. **Wings:** the trailing edge is 0.77–0.81 mm thick and the tip fence 0.844 mm (the scaled N3 wing).
10. **Release identity:**
    - The print file above is the verified artifact. Re-slicing the editable projects may differ slightly.
    - The colour-change counts are 279 (P1), 168 (P3) and 447 in total.
11. **Not verified:** a physical print, the physical fit of the legs, bogie sets and stand, gluing or swapping a bogie set, and the physical stance. Every fit number is a G-code estimate.

The three largest remaining differences from the real aircraft:
1. the take-off tilt is a one-time glued choice, not a moving gear;
2. the windows and cockpit carried over from the 200 mm model;
3. the P2 fairing starts and narrow P1 regions, which can show as small curls on a real print.

## References

| Reference | Use |
| --- | --- |
| [Airbus A380 Aircraft Characteristics](https://mediaassets.airbus.com/pm_38_947_947448-2ahmdopq8d.pdf?fileName=airbus-commercial-aircraft-ac-a380-dec-2026.pdf) | General arrangement, stations, gear and ground configuration |
| [Airframe record](https://www.jetphotos.com/info/A380-011) and [delivery photograph](https://www.jetphotos.com/photo/6311767) | Airframe identity, engine variant, delivery-era appearance and gear-down nose doors (not the livery) |
| [Approach photograph](https://commons.wikimedia.org/wiki/File:Airbus_A380-861,_Emirates_JP7279278.jpg) | Unloaded gear and leg profile (not redistributed) |

Scale: the 72.73 m overall length gives 1:250 at 290.9 mm, a 319.0 mm span and a 28.56 mm fuselage width. The [source dimensions](data/reference.json) and the [gear reference](data/gear_reference.json) index the drawing pages. Their stored numbers are at the earlier 1:363.65 scale; N5 is that geometry ×1.45460.

## Files and rebuild

- `AirbusA380.gcode.3mf`: the sliced print file. Six checked plates, no model objects.
- `editable-3mf/`: the two editable sliced projects (airframe and gear).
- `AirbusA380.blend`: the inspection file, in print-colour and grey materials. It opens on the scene **Stand (take-off)**: the stand base level, the aircraft 15° nose-up with the take-off bogie set. The scene **Table (level set)** shows the aircraft on the table with the level set.
- `stl/`: every printed part. The suffix is the AMS slot, so the body is `Fuselage-1…4`. The take-off bogies are `*-bogie-T-2.stl`.
- `views/`: the renders. `views/n5/` holds the N4→N5 before/after pairs; `views/n6/` the stand-set and table-set gear close-ups.
- `data/n6-*`: the N6 gate results and logs (A3 pivot test, G4F glue fit, G7-S stand seat, G7-T table stance, B0 byte equality, G13 costs, the publish manifest and the builder's report).
- `data/n5-*.json`: the N5 gate results:
  - stance;
  - sockets;
  - leg fixes;
  - stand fit;
  - G12/G15;
  - kit costs;
  - the publish manifest.
- `scripts/n6/`: the N6 bogie-set chain. See [scripts/n6/README.md](scripts/n6/README.md).
- `scripts/n5/`: the N5 build and gate chain. See [scripts/n5/README.md](scripts/n5/README.md) for the run order.
  - It imports the earlier helpers from `scripts/`.
  - It reads the frozen 200 mm kit-11 inputs from a working folder, which is not redistributed. The published STLs and 3MFs are the release artifacts.
  - Run every heavy step under `memguard.py`.
  - Tools: Python 3.12 with `manifold3d`, `trimesh`, `shapely`, `scipy`; the Bambu Studio CLI; Blender 5.2.

The earlier N2–N4 build chain is still in `scripts/`. Its usage is documented in the git history of this README.
