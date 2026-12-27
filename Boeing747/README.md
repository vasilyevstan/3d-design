# Boeing 747-121(A/SF) — 1:160 kit (C31c)

![The 1:160 C31 747 on its 15° display stand, main trucks at their climb stops (CAD render; physical proof pending)](views/c31-z9-cover.png)

The short upper deck and airframe follow Boeing's airport-planning document D6-58326 and photographs of the 747-121(A/SF).
The [main-deck windows](views/c31c-windows.png) follow the passenger configuration rather than the blank band in the 1989 freighter photo.
There are 72 cabin windows on the left and 81 on the right, plus five door panes on each side. All 163 print flush in the
dark band, with no separate glazing. The gap on the left is for the cargo door. 441.6 × 372.8 × 120.8 mm
(measured 441.644 × 372.752 × 120.835), four colours. The body prints in two halves: at 441.6 mm it cannot fit the P2S bed
(256 × 256 mm, 362 mm diagonal) in one piece. The halves join by a glued key that fits only one way round: the key is centred on the
barrel, flat on top and pointed underneath, with 0.10 mm clearance a side. Held upside down, the fore half cannot seat however
it is shifted: its key tip stays at least 0.94 mm outside the mouth, and any roll from 20° to 340° is blocked by at least
1.06 mm (1.43 mm from 160° to 200°; [seam-key figure](views/c31b-seam-key.png)). The
four main trucks are designed to tilt to the takeoff attitude by gravity when the model is lifted or sits on the 15° stand, and to
level under the aircraft's weight on the table (design intent, pending the owner's proof). The model carries no airline titles,
wordmarks, registration or logo; the fin has an unlettered geometric motif of four diagonal stripes over a ring arc.

**Print feedback.** The fixed nose came out well. The P7 joint samples fit with a little play. The main problem is
threading the four tiny wire pivots on P5. These are field reports, not a completed [proof sheet](#owner-proof-sheet).
The [gear heights](views/gear-lengths.png) show which parts of the legs disappear inside the aircraft.

**Upright main gear — loose movement test.** Start with the white proof linked from
[issue #1](https://github.com/vasilyevstan/3d-design/issues/1), not another P5. The separate test plate takes
40 min 56 s and 3.64 grams of PLA Basic in slot 1 on the P2S with a 0.4 mm nozzle and textured PEI. It contains all four main units,
standing on their tyres with the pivot already inside the leg. There is no wire to cut or thread and no nose to reprint.
See the [removal guide](views/upright-guide.png) and [installed comparison](views/upright-compare.png).

1. Keep the supplied orientation and local supports. From the front of the bed, left to right: **left body,
   left wing, right body, right wing**. Keep track of the sides when lifting them off.
2. Let the plate cool. Hold each truck by the tyres and pull only the thin support underneath it straight down.
   Look through the joint against a light. Leave the pin inside the ring alone. Stop if support is stuck.
   Do not drill, glue or pry the joint.
3. Hold the leg, gently rock the four-wheel truck as a unit and set it down. All four tyres should settle flat.
   Lift it again: the wing truck should tilt much farther than the body truck. The wheels do not spin.
   Stop if it binds, cracks or shows stress marks.
4. To check gravity, hold the leg in a jig, not the wheels. Record five unassisted releases per unit at each end
   of its sideways play, first level and then pitched up 15°, at 120 fps or faster. Note the stopping angle.
   A truck needing a push has failed the test.

**Do not install these units. H5 internal gap: FAIL.** The left body leg has a 0.176 mm internal gap above the
pivot (kit limit 0.10 mm). The eye thins to less than 0.45 mm near its edges and the body truck can stop early.
Even a successful movement test does not qualify these parts to carry the aircraft.

**Original release state, before that feedback:** C31 candidate — digital, built on the OD1 = yes assumption (route A, Ø1.0 wire); nothing printed; print PJ-T31 first, then PJ-S31, then the kit.
- **OD1 stays OPEN and BLOCKING BEFORE ANY PRINT** (Ø1.0 steel wire pins, the hidden 4.24 mm pin by default): assumed yes by the conductor; the owner may veto before printing. The case manifest records route A and pin Ø1.0, so a veto voids every 1:160 wire archive by its hash.
- OD2–OD7 (scale 1:160; the route A caps; handling; the 7° in-flight wing; B1 only if OD1 = no; the pivot 0.45 forward): lead recommendation, assumed. The owner has not answered them.
- No physical item is PASS. Every plate and every proof test below stays **NOT PASS** until the owner prints and films it.
- C29 (one-piece body, smaller), the previous design, is archived at commit
  [`5cfbe2a`](https://github.com/vasilyevstan/3d-design/tree/5cfbe2a/Boeing747). C30 (commit `1adec4f`) is the named alternative.
  C31 is proof-first (see [Owner proof sheet](#owner-proof-sheet)).
- `Boeing747.gcode.3mf` in this folder is the C31 print: one packed file with seven plates (P1–P5, PJ-T31, PJ-S31).
  P5 and PJ-T31 still use the wire joint.
- **C31 correction (2026-12-24):** the body trucks now stop at 10° nose-up to the fuselage (was 7°), between the 8.5° and 11.4°
  measured on two lift-off photos, and the seam key fits one way only (a centred key, flat on top and pointed underneath,
  0.10 mm a side; upside down its tip stays ≥ 0.94 mm out, any roll of 20°–340° is blocked by ≥ 1.06 mm, 160°–200° by ≥ 1.43 mm).
  Plates P1, P2, P5, PJ-T31 and PJ-S31 were re-sliced for it; see [REVIEW.md](REVIEW.md).
- Route A: scale 1:160 with **Ø1.0 steel wire pins** in the four main trucks (owner decision OD1, assumed yes).

## Plates and proof jobs

| Item | What prints | Layers and recipe | Time | Filament | Changes (J-7 / seeded) | Cap (time / g / changes) | Status | SHA-256 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| PJ-T31 | Truck proof (a plate of `Boeing747.gcode.3mf`): design wing and body trucks with legs, balanced control truck, spare long leg, jigs, angle card | P5 recipe, mono white, no prime tower | 0:55:13 | 8.42 g | 0 / 0 | 1:15 / 15 / 0 | NOT PASS | `78d9d641d114eeae8f2701f43df8d4260d96dd16709bbfcbe62dc238ff6cdb55` |
| PJ-S31 | Seam proof (a plate of `Boeing747.gcode.3mf`): the fore stub with the male key and the aft stub with the sleeve, cut from the kit seam | P1/P2 recipe: 0.24 mm layers (0.20 first course), raft 2 + tree supports from the plate, keys 100 % zig-zag; mono white | 0:51:05 | 25.62 g | 0 / 0 | 1:15 / 30 / 0 | NOT PASS | `fa3da13b2fb490f016b0ed53888593067ea8436f0fc78e32c8fc343c9e7c944c` |
| 1 | `Fuselage_Fore` with the male key (a plate of `Boeing747.gcode.3mf`) | 0.24 mm layers (0.20 first course); raft 2 + tree supports from the plate; male key 100 % zig-zag; prime tower | 9:27:39 | 251.27 g | 180 / 181 | 9:50 / 270 / 185 | NOT PASS | `7410bb897047b71e2163267e51b28ab845c554e33d8ca6a471ce4299b18c5fd2` |
| 2 | `Fuselage_Aft`, fin and tailplanes (a plate of `Boeing747.gcode.3mf`) | 0.24 mm layers, 0.28 above object z 44.40 (R14, crown-bound to KEY_Z 33.16); raft 2 + tree supports from the plate; sleeve 100 % zig-zag; prime tower | 20:02:45 | 368.91 g | 601 / 602 | 23:00 / 420 / 700 | NOT PASS | `93d91c7e30738ab366e86f3901283f5543662c10abdc3d22fc81a8b3aa6f3930` |
| 3 | `Wing_L`, `Wing_R` and the four engines (a plate of `Boeing747.gcode.3mf`) | FINAL-I recipe on the C31 meshes: 0.24 mm layers (0.20 first course); wings brim 8 mm, outer only, gap 0; engines brim 2 mm; prime tower; whole arrangement +2.50 mm in y so the brim clears the 4 mm bed rim (G1). Digital label P3 PASS (R-P3-ZD) | 5:25:50 | 114.09 g | 114 / 115 | 6:15 / 128 / 125 | NOT PASS | `0ba9eb54800ceea9fb06cf3dbc7dd78e89b8d3df966e59b261037e3788f68131` |
| 4 | `Stand` (stand31), upright (a plate of `Boeing747.gcode.3mf`) | 0.24 mm layers (0.20 first course); no support; mono white | 1:40:59 | 69.78 g | 0 / 0 | 2:00 / 85 / 0 | NOT PASS | `3a3e9b377ea04fc2142629df38b1ba9a803dc5a6b40b3af859728ada499daa46` |
| 5 | Gear (a plate of `Boeing747.gcode.3mf`): 4 trucks, 4 legs, the nose unit | 0.16 mm layers (0.20 first course); prime tower; solid-interface slicer support under the 4 truck keels and the nose oleo floor only | 2:01:52 | 28.90 g | 44 / 45 | 2:10 / 33 / 50 | NOT PASS | `1ce0186cf254402f0983e32509f70ccad72f6c19cbb983eaea0a444212a58879` |
| Kit P1–P5 | Plates 1–5 of the packed `Boeing747.gcode.3mf` (its SHA-256 is in this row) | as the plates | 38:39:05 | 832.95 g | 939 / 943 | 43:30 / 930 / 1050 | NOT PASS | `4803e11e9e485475ce7f1b78526d041c352a20a63073a0ea134f5b7ac66a2145` |

- **SHA-256.** Each plate row gives the SHA-256 of that plate's G-code inside the packed file; the kit row gives the SHA-256 of the
  packed `Boeing747.gcode.3mf` itself. P1, P2, P5, PJ-T31 and PJ-S31 were re-sliced for C31c; the 16 revised and four new printable meshes are
  `Fuselage_Fore_21_Blue black.stl`, `Fuselage_Fore_23_Alloy.stl`, `Fuselage_Fore_24_Alloy.stl`,
  `Fuselage_Aft_8_Blue black.stl`, `Fuselage_Aft_10_Alloy.stl`, `Fuselage_Aft_11_Alloy.stl`,
  `Gear_Nose_1_Porcelain.stl`, `Gear_Nose_2_Blue black.stl`,
  `Gear_L_Body_1_Porcelain.stl`, `Gear_L_Body_2_Porcelain.stl`, `Gear_L_Body_3_Blue black.stl`,
  `Gear_R_Body_1_Porcelain.stl`, `Gear_R_Body_2_Porcelain.stl`, `Gear_R_Body_3_Blue black.stl`,
  `Gear_L_Wing_1_Porcelain.stl`, `Gear_L_Wing_2_Porcelain.stl`, `Gear_L_Wing_3_Blue black.stl`,
  `Gear_R_Wing_1_Porcelain.stl`, `Gear_R_Wing_2_Porcelain.stl`, `Gear_R_Wing_3_Blue black.stl`,
  plus regenerated modifiers `stl/mod/male_mod.stl` and `stl/mod/sleeve_mod.stl`; the other 64 printable STLs and P3 and P4
  G-codes are byte-identical to C31b (`903ad9c`).
  All seven plates together: 40:25:23 / 866.99 g. Grams sum the rounded per-slot G-code header values; P1 displays as 251.28 g
  in the slicer. Every plate keeps its whole deposit, brim and prime tower at least 4 mm inside the bed edge (G1, replayed on all seven packed plates).
- **Colour changes (J-7 rule).** Count the lines `M620 S<n>A` (n 0–3) strictly between `; MACHINE_START_GCODE_END` and the end
  G-code, each only when its slot differs from the slot already loaded; the loaded slot starts as the last load of the start
  G-code. Plate 5 reads 44 (one Charcoal load and one white load on every course from z 0.20 to 7.08); PJ-T31 reads 0. The seeded
  count adds the first load of each multi-colour plate (the R19 convention) and is the number checked against the cap.
- Plates with colour changes use a prime tower; PJ-T31 has none.
- The kit P1–P5 is inside the route A caps (R19): 38:39:05 / 832.95 g / 943 against 43:30 / 930 / 1050. Every plate is inside its
  own cap.
- **Plate 3 (P3 PASS (R-P3-ZD)).** The FINAL-I recipe on the C31 meshes, re-sliced with the whole arrangement +2.50 mm in y (brim edge 4.34 mm from the bed
  edge; P3 bytes `e5171378…2879`, the FINAL-M basis `05186e19…0cb8` moved +2.50 mm): 5:25:50 / 114.09 g / 114 J-7 (115 seeded) against 6:15 / 128 / 125. Every P3
  gate passes with the named residual R-P3-ZD (see [Clean the parts](#clean-the-parts)); the label is digital and the physical
  status stays NOT PASS. The FINAL-I 8 mm brim prototype on the surrogate meshes measured 5:26:45 / 114.36 g / 114.
- Send each plate on its own; do not re-slice, re-arrange or scale.

| AMS slot | Filament | Where it goes |
| --- | --- | --- |
| 1 | Porcelain / warm white `#F3F1E9` | Fuselage, belly, cheatline, fin, engine cowls, gear legs and hubs, stand |
| 2 | Dark green `#267156` | Lower fuselage band, fin stripes |
| 3 | Alloy / light grey `#A6ACB0` | Windscreen, main-deck cabin and door panes, wings, inlet lips, spinners, cores |
| 4 | Blue black / Charcoal `#243542` | Upper band, anti-glare visor, upper-deck lights, fin stripes, APU nozzle, fan faces, tyres, the brake drums and packs between the main tyres |

**Print orientations (plate 5 and PJ-T31).** The four main trucks print UPRIGHT. The four main legs print SIDE-DOWN, so the
oleo bends along the roads. The nose leg prints UPRIGHT.

## Clean the parts

1. **Plate 5 gear support.** The model stands on its tyres only. Slicer support sits under the four truck keels and under the nose
   oleo floor. Lift each support block away with tweezers. No support touches a tyre, cheek, slot, eye, pin bore or leg.
2. **Plate 3 wing brim (8 mm).** Peel the brim from the trailing edge and the tips toward the leading edge. Under the
   leading-edge band the brim is fused to the wing by design (about 540 mm² per wing on the C31 meshes); trim or sand any residue
   flush. The expected residual is ≤ 0.12 mm, the slice-plane step that is there with or without a brim. Trim the 2 mm engine
   brims at the inlet rim.
3. **Plate 3 inboard pylon seats (named residual R-P3-ZD).** C31 meshes; FINAL-I recipe. At each inboard pylon-nose seat, course
   0.92 prints one unanchored strand (≤ 7.6 mm). Up to 2.8 mm of it, and 1.05 mm of the LE wall, lies ≤ 0.67 mm outside the pylon
   fairing edge on the down-facing LE underside, not visible from 30° above. Trim flush before gluing the pylon.
4. **Plates 1 and 2 (and PJ-S31).** Let each plate cool. Remove the 2-layer raft and peel the tree supports off slowly so that the
   skin does not lift. Clear the **key datum strip**, the flat bottom of the male key on `Fuselage_Fore` that prints on support:
   scrape it flat and remove every support witness before the first dry seat. On PJ-S31, check the male bottom flat first (see
   the [Owner proof sheet](#owner-proof-sheet)).
5. **Plate 4 stand.** No support; remove it from the plate and check that the peg is clean.

## Assembly

`L` and `R` are the pilot's left and right when facing the nose.

1. **Seam (the glued key).** Dry-seat `Fuselage_Fore` onto `Fuselage_Aft` three times (≤ 10 N; seam gap and step ≤ 0.15). Glue
   **both seam faces and the male key**, clamp **by the outside skin** with tape or bands nose-to-tail, and cure 24 h.
   - The key is centred on the barrel centreline (KEY_Y 0) and vertically at the seam (KEY_Z 33.16; walls 13.011 below /
     13.004 above). It is flat on top (12.0 mm, KEY_TOP_FLAT) and pointed underneath, and fits with 0.10 mm a side. It goes in
     only the right way round: rolled 180° and moved to any position, its tip still stays at least 0.94 mm outside the socket
     (2.83 mm when centred), and any roll between 20° and 340° is blocked by at least 1.06 mm (1.43 mm between 160° and 200°;
     G-KEY-1WAY, certified bounds; [seam-key figure](views/c31b-seam-key.png)).
   - Structural engagement: 0–18.0 mm of key depth, minimum section modulus Sx / Sy 361.336 / 397.076 mm³ on every 0.50 mm slab
     (gate ≥ 210). The 0.8 mm lead taper and the 1 mm end spare are extra and are not counted in that domain.
2. **Wings and engines** as in C30: wings slide in on their tongues; each engine pushes straight onto its pylon key.
3. **Gear pins: Ø1.0 steel wire (owner decision OD1).**
   - Wire: 1.0 mm music wire, or a straightened paperclip measured Ø0.99–1.01 mm. You need 4 pins plus spares.
   - Length: cut each pin **4.24 mm** long and deburr both ends. The pin is hidden and sits centred in the truck within ±0.10 mm.
     The full-span **9.52 mm** pin is not an automatic answer to a T7 failure: it is the Z6 fallback for the physical T3 test only
     (deposited lever on plate 5 L 1.3562 / 1.3214 / 1.3032 at a climb end of 68° / 69.5° / 70.27°, below the 1.41 G-T1m minimum
     and above the 1.30 floor; its T3 bounds are δ ≤ 7.22° / 7.02° / 6.92° and ρ_U ≤ 0.2712 / 0.2642 / 0.2606).
   - **Body legs (G-ASM path θ 0°, s +0.35):** with the truck level, lower the body leg straight down with its lug 0.35 mm forward
     of its seat, slide it 0.35 mm aft, then push the Ø1.0 wire through both cheeks.
   - **Wing legs (G-ASM path θ 25°, s 0, or θ 0°, s +0.25):** either tilt the truck about 25° front wheels up and lower the leg
     straight down along its axis, or hold the truck level, lower the leg with its lug 0.25 mm forward of its seat and slide it
     0.25 mm aft. A straight drop with the truck level and no offset (θ 0°, s 0) strikes the level stop (PBW). Then push the wire
     through cheek, eye and cheek the same way.
   - Glue: a small drop of **gel CA** on the **outboard boss faces only** (|v| 2.12), at least 1.32 mm from the eye and from the
     lug-facing cheek faces. Keep glue out of the eye.
   - Check: after a **24 h** cure the eye must turn freely. Stops: climb +53° (wing trucks) / +10° (body trucks); a hidden level stop
     limits nose-down travel.
4. **Gear legs.** Dry-fit and tune the legs **before gluing**, in ±0.05 mm reprint steps, on a flat table (glass or stone; table
   flatness matters at this scale). Then push each unit into its keyed socket and fix it with a small dot of CA. The airframe
   sockets are cut for the C31 legs (G-HOSTFIT: all five legs insert and seat with no interference).
5. **Stand (stand31).** Lower the aircraft straight down along the peg at the 15° pose until the belly seats. Do not glue the
   stand. The 5.0 × 4.0 mm peg enters a 5.4 × 4.4 mm socket in the belly at the stand pivot (x 216.641), 0.20 mm clear per side,
   15.78 mm deep, so the model can rock at most 1.45° on it; the neck is Ø6.8 (6.735 as printed) (G-STAND).

**Handling (design intent / expected, pending the owner's proof).**
- Lift the model roughly level: within ±5° pitch and ±3° roll, or straight off the 15° stand. ±10° pitch is allowed only after
  a separate filmed T2 at both −10° and +10° passes. The level test alone does not qualify.
- **Set it down level, within 5°, and let it slide** so that every truck settles flat.
- **Rebound (expected, pending T1/T2):** when the trucks swing to their stops, one small rebound is expected, settling within about
  1 s. Limits: wing first rebound ≤ 10°, body ≤ 4°. **OD8 (pending owner exception):** in the 10–13° band, exactly 10° meets
  the normal limit. Anything above 10° through 13° needs explicit owner approval of the T1/T2 video; above 13° it fails.

## Gear

![Landing gear before and after: nose, body and wing units](views/c31c-gear.png)

The collars, braces, scissor links and hub centres print as part of the existing pieces. Only the four main trucks pivot;
the nose unit is fixed. Plate 5 is still four trucks, four main legs and one nose unit. The rectangular tabs above the
collars fit inside the airframe.

- **Pivot.** Each main truck pivots 0.45 mm forward of mid-tandem, a visible front/rear gap ratio of 1.217:1 (about 72 mm at full
  size).
- **Self-setting margin (J-5).** The gravity lever is at least 5× the pin's conservative friction radius (0.2814 mm) over the
  ruled nominal ranges (wing 0–53° and 15–68°, body 0–25°): deposited minimum L 1.4251 on plate 5 and 1.4318 on PJ-T31, CAD
  1.4246, against the 1.41 minimum. At the broad-disk extreme (climb contact at 55.27° on the 15° stand, 70.27° world) the ratio
  is 4.87× on plate 5 (L 1.3694) and 4.89× on PJ-T31 (L 1.3756); the deposited lever stays ≥ 1.30 at every admitted endpoint
  (G-T1e).
- **Wing-leg float and stance.** The two wing legs carry their pin in a vertical obround slot with κ 0.25 mm of float, so the nose
  and body gear carry the airframe on the table. Each wing truck rests on its four tyres; its pin keeps 0.05–0.45 mm of upward
  float in the slot (design intent) over the ±0.05 tolerance vertices (G-Q3).
  - **Roll rock (J-3, reported, no fix in C31):** A push at a wingtip rolls the airframe about the body-tyre line until that wing
    pin reaches its slot stop: 0.64° nominal, tip drop about 1.95 mm; worst ±0.05 vertex 1.15° / 3.51 mm (T-Q limit 4.0 mm;
    physical NOT PASS). The stance is statically stable (CG on the centreline, restoring lever ≥ 12.0 mm). The ±0.06 tolerance row is INFO: 8 of 32 vertices sit below the 0.03 buffer (min 0.013).
  - **Owner check T-Q** and its remedy are on the [proof sheet](#owner-proof-sheet).
- **Nose share.** 4.29 % of the weight on the nose wheels, from the deposited kit (the model roads of plates 1, 2, 3 and 5
  plus four short pins: 293.60 g, CG x 210.360; Z14, G-Q3 ≥ 2.0 %). This balance calculation assumes 1.24 g/cm³.
  At the slicer's 1.26 g/cm³ the same aircraft with pins is about 298.33 g. Neither value includes the stand, supports or purge.
- **Struts and wheels.** Each main leg has a pair of 0.92 mm arms meeting at a round knee between two collars.
  The wing leg also has a diagonal stay and a tapered door. The nose strut has two flared collars and paired braces.
  The [raised hubs and rounded tyres](views/c31c-gear-parts.png) print with the wheels. The shoulders roll inward by
  0.42 mm on the fixed nose wheels but only 0.28 mm on the mains to preserve the trucks' balance with the heavier pin.
  At the top of the rear body tyres the roll reduces to 0.14 mm to hide the fork opening from behind.
  The contact flats and the pivot locations stay where they were.
- **Nose oleo (J-12a, fallback 1).** The nose strut is Ø1.90 lower / Ø2.25 upper, slimmer than the C30-derived 2.125 / 2.50 and
  closer to the measured 1:160 strut (1.43 / 1.77 from 4 airframes and 5 photographs). The ruled Ø1.75 / 2.05 failed the
  deposited-section gate on plate 5, so the first fallback is used. The shoulder, pocket and key do not move. Owner test T6-N
  on the kit nose unit is still pending.
- **Brake drums (J-11).** The rear brake drums and packs between the tyres are Charcoal, like the tyres, so no white drum shows
  between the wheels.
- **Named residual R-F1 (body trucks).** Body trucks: the fork is open above the pivot so that the leg can be lowered in.
  - From the front (within ±30°): a 1.6 × 1.2 mm window at the end of the slot between the front wheels shows the leg's lug, with
    two 0.16 mm slits beside it. On the stand, seen from low in front (about 5° up), light shows through the slits over at most
    0.15 mm².
  - From the rear quarter (mainly 15–30° above): the aft end of that opening, beside the leg, sits up to 0.27 mm further aft than
    a closed fork would, over at most 0.75 × 0.80 mm.
  - On the stand, seen from within 15° of straight behind: the existing gap between the inner front tyre and the leg is up to
    0.3 × 0.5 mm larger.
  - Straight side views (45–90° off the nose) show nothing; the tyres hide it.

  ![R-F1 front window, table az 15 el 5: before | after | depth gain (magenta) | marked cut faces (cyan)](views/c31-rf1-table-az015-el05.png)

- **Main oleo (FINAL-E).** The lower oleo is a Ø2.30 D-section with a flat on the door-leaf side. In front and rear view it reads
  1.79 mm wide, not 2.30, on that side. The owner's T6 load test is the physical proof; if T6 fails, the fallback is Ø2.40.
- **Lug paddle.** The round piston starts 3.28 mm above the pivot (z_os 3.28). The flat 1.28 mm lug paddle below it is a named
  residual; it is mostly behind the tyres in side view and reads as the real flat-sided piston lug.
- **Wing leading-edge underside (P3, FINAL-I).** The two courses above the brim-backed course (0.68 and 0.92 mm) overhang the
  course below by up to 1.62 / 1.71 mm along the lower leading edge. Both ends of every such wall are anchored, and the brim neither
  helps nor worsens them (the gate holds them to the surrogate slice). Expect some droop or roughness on the lower leading edge,
  within about 1.7 mm of that edge. This is unproven until the owner's print.

## Owner proof sheet

![PJ-T31 proof plate: trucks, legs, control truck, jigs and angle card](views/c31-proof-sheet.png)

Print PJ-T31 first (one plate, mono white, 0:55:13). Assemble the design wing and body trucks on their legs with the 4.24 mm pins as in
[Assembly](#assembly), and the balanced control truck on its own wing leg. Mount the legs in the J1 deck jig (0° and 15° sockets,
W–B 19.21) or on the J2 15° stand face. Read angles on the angle card (−3 / 0 / 10 / 15 / 53 / 68°; the 10 numeral sits 1° short of its tick so it clears the 15° tick). Film every release uncut at
≥ 120 fps with the truck index visible. Run T1–T7 on PJ-T31 except for T6-N: the nose unit is on kit plate 5 only.
Do T6-N and T-Q on the first kit, after both proof plates; every item is **NOT PASS** until the owner films it.

| Test | Setup and action | Pass limit | Status |
| --- | --- | --- | --- |
| T1 | 15° stand face: release each design truck from θ_rel 0 ± 0.5°; pitch 0, ±5, ±10; roll ±3 | reaches its stop within ±2.0° (wing) / ±1.5° (body); first rebound ≤ 10° wing (OD8 only above 10° through 13° with owner approval) / ≤ 4° body; second ≤ 2° / ≤ 1°; settles within ±1° in 1.0 s and holds 5 s; 25/25 releases per family | NOT PASS |
| T2 | Lift the jig level at 0°, including ±3° roll. For extended handling, repeat separately at −10° and +10° pitch on video | as T1; 25/25 per family | NOT PASS |
| T3 | Wing friction: jig nose-up at about 90°, then 75° and 105°; rock ±15°; read the hang δ (5 repeats, both axial seatings, roll ±3°), before and after the 24 h cure and after T6/T7 | δ ≤ asin(L_end / (5 (R + 0.02))) − 0.5°: 7.62° / 7.41° / 7.30° at a measured climb end of 68° / 69.5° / 70.27° (L_end 1.4251 / 1.3886 / 1.3694 on plate 5, R 1.9968) | NOT PASS |
| T3-B | Body: bounded small-angle traversal / breakaway from each stop, stop contact checked by video and a 0.05 feeler | δ ≤ 10.05° (L 1.8149 on plate 5; R 1.9618); ρ_B ≤ 0.349 wherever motion is confirmed | NOT PASS |
| T4 | Balanced control truck on a wing leg, released as T1, 10 times | must NOT self-set: stays within ±5° in ≥ 8 of 10 (moving the wrong way also fails the control) | NOT PASS |
| T5 | J3 cradle with 145 ± 5 g of weighed coins, at pitch 0 and +5°, on the owner's table and a clean reference | body truck levels ≤ 0.5°; wing truck on 4 tyres by its own weight, no backlit gap; no white contact. Control: a 0.30 shim under the body rear axle reads ≈ 1.87° and must FAIL | NOT PASS |
| T6 | 4.4 N vertical, 1 N lateral, 1 N longitudinal, each 10 s, on each main unit | set ≤ 0.10, wobble ≤ 0.50, no crack | NOT PASS |
| T6-N | First kit only, plate 5 nose unit (J-12a): 1.0 N lateral at the nose axle for 10 s | no crack; returns to within 0.20 | NOT PASS |
| T7 | Pin retention: 3 N pull, 25 cycles; CA only on the outboard boss faces, 24 h cure | migration ≤ 0.10, ovality ≤ 0.05; the eye turns freely after the cure | NOT PASS |
| T-Q | On the first kit, standing on the table: (a) a 0.05 feeler at each nose tyre; (b) a fingertip at a wingtip | (a) the feeler does not pass under either nose tyre; (b) the tip dips ≤ 4.0 mm and the airframe returns level unaided | NOT PASS |

- **T-Q remedy if the nose lifts:** remove one 0.16 mm course from the top face of the **wing-leg seat shoulder**, the face that
  bears on the wing socket mouth (installed z 22.70, at x 198.85, y ±34.375). The leg then seats 0.16 deeper and the wing tyres
  rise 0.16. Re-check T-Q. Never shim the nose.
- **PJ-S31 (seam proof), printed after PJ-T31 and before the kit.** Before the 3 dry seats, check the male bottom flat (the key
  bottom course that prints over support): it must be a continuous strip 0.8–0.95 wide; no loop strand hangs > 0.3 below the flat;
  nothing lies outside ±0.55 of the key centreline; trim any strand that breaks these with a blade, then seat. Pass: 3 seats
  ≤ 10 N, each a full slide-home with no catch at the pocket-mouth top (the flat top of the key under the relief roof); gap and
  step ≤ 0.15 at 8 sites; and the fore stub rolled upside down does not enter the aft stub. If the key catches at the mouth top,
  stop and report it: the remedy is a deeper top relief (F2), not force.
- Other physical items, all **NOT PASS**: PJ-S31 (above); R7-K (table stance on the first kit: feelers, backlit
  gaps, truck level ≤ 0.5°); T-L and T-L2 (level stop; stand body trucks 25 ± 2° to the ground, 10° nose-up to the airframe);
  the P3 leading edge (FINAL-I): after removing the brim, photograph both wings' leading-edge underside from low in front
  (about 20°), over x 14–106 of the plate frame, and report any droop or roughness on the lower leading edge. If it shows
  visible strands, the lead chooses between support under the leading-edge band and a CAD fill, each with its shape cost in mm.
- **K-6 photo check (P3, R-P3-ZD).** Photograph both inboard seats and mortise mouths, plus the LE band, before gluing. It triggers
  the ruled fallback fb1-R for the next print if a strand crosses a mortise mouth, if a strand stands proud > 0.2 after trimming,
  or if a droop is visible > 0.7 mm from the pylon side.
- On any physical failure: DISPUTE to the panel (no automatic geometry change).

The C30 proof prints (PJ-S proof6, PJ-G proof9, PJ-G2) are superseded and kept as history only:
`/Volumes/BigMac_Ext/copilot_tmp/boeing747_c30/build/proof6/` and `.../proof9/`.

## Known deviations and likeness residuals

| Residual | Model | Reference | Difference | Source |
| --- | ---: | ---: | ---: | --- |
| N, outboard nacelle ground clearance (J-10) | 13.884 | 11.38–13.31 | +0.57 over the maximum | ACAP §2.3.1, p.30–31 (6'-0"–7'-0" = 1.82–2.13 m) |
| P, inboard nacelle ground clearance (J-10) | 8.806 | 7.13–8.56 | +0.24 over the maximum | ACAP §2.3.1, p.30–31 |
| R-NAC, nacelle OD (J-10) | 16.822 | 16.40 | +0.42 (2.6 %) | JT9D nacelle |
| Front section H/W (J-9d) | 1.0638 | 1.055 ± 0.012 gate (constant-section ring 1.0546) | ring +0.37 mm | ACAP p.28 front, deskewed |
| R10-S, tailplane side (J-9a) | as built (root-z 0, dihedral 7.0°): lower edge median 2.134 / p90 3.99; upper 0.67 / 1.429 | ≤ 0.5625 / ≤ 1.125 | guarded at the recorded value + 0.05; both hands | ACAP p.28 side; FINAL-J3 D4a (no tail change; front-view tip height INFO) |
| R11-U, fin row 175 (J-9b) | 4.74 px | ≤ 4.0 px | 1.46 image-plane mm at 0.309 mm/px (≈ 2.76 mm of fin x); guard ≤ 4.99 px | ref2 photo, pinned crown registration; ACAP §2.2.1 231'10" and the p.28 fin win (FINAL-J4) |
| R11-L, fin rows 200 / 225 / 250 (J-9b) | 4.99 / 5.70 / 8.55 px | ≤ 4.0 px | 1.54 / 1.76 / 2.64 image-plane mm at 0.309 mm/px (≈ 2.90 / 3.31 / 4.97 mm of fin x); guards 5.24 / 5.95 / 8.80 px | ref2 photo; no lower-fin shear (FINAL-J3 D4c); ACAP p.28 fin wins (FF4d) |
| R10-X, tailplane tip trailing edge (INFO) | 439.877 | 436.56 | +3.32 | ACAP plan 229'2"; the plan linework draws it ≈ 0.5 m beyond its own number; a C32 item, not gated |
| R-P3-ZD, P3 inboard pylon-nose seat strand (FINAL-M) | course 0.92: one unanchored strand ≤ 7.6 mm per wing; outside the pylon fairing edge L 3.822 / R 3.665 mm, ≤ 0.668 mm out | nothing outside the pylon root (the strict Z-d) | Z-dR: ≤ 0.70 out, ≤ 4.00 mm per wing, hang ≤ 1.667 strand / 2.44 LE; hidden from 30° above | FINAL-M; review/lead/finalm/ |

- **Wing tips** sit +5.7…+8.0 mm high against the ACAP parked wing: the wing keeps the 7° in-flight datum (OD5).
- **Side nose / hump** 1.87 / 1.78 mm (two-sided horizontal nose-stroke metric, ground-registered).
- **Pivot** 0.45 forward (1.217:1), **lug paddle** z_os 3.28, **R-F1**, the **main oleo** width, the **nose oleo** and the **roll
  rock**: see [Gear](#gear).
- **Wing truck lever margin** is thin: CAD G-T1m 1.4246, deposited 1.4318 (PJ-T31) / 1.4251 (kit P5) against the 1.41 minimum.
- **Plate 5 time** 2:01:52 against the J-1 forecast 1:59:29 ± 0:02, including the new gear detail and the J-12a nose oleo fallback. Plate 5 is inside its 2:10 cap.
- Builder deviations D-C31-P3-1..9, D-C31-PJT-1, D-C31-J2-1, D-C31-J9-1, D-C31-J3-1 / 3 / 4 / 5 / 6, D-C31-J4-1..3,
  D-C31-F8-1..6, D-C31-M-1, the G-Q3 and J-5 notes and the Z6 notes are listed in [REVIEW.md](REVIEW.md) under Candidate 31.

## Scale and sources

1:160 (6.25 mm per metre), from [Boeing's classic 747 airport-planning manual, D6-58326](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/747_123sp.pdf), §2.2.1. The C31 kit is the C29 build frame × 1.766575 × 1.25 (C31_K 1.25).

| Dimension | Real | Model |
| --- | ---: | ---: |
| Length, nose to fin-tip trailing edge (231'10") | 70.66 m | 441.6 mm (measured 441.644) |
| Fuselage, nose to tail-cone end (225'2") | 68.63 m | 428.94 mm (measured 428.947) |
| Fin-tip trailing edge aft of the tail cone (6'8") | 2.03 m | 12.70 mm (measured 12.697) |
| Span | 59.64 m | 372.8 mm (measured 372.752) |
| Table to fin top, standing on the tyres | 19.33 m | 120.8 mm (measured 120.835; target 120.81 ± 0.375) |

**Landing gear.** Measure from the tyre contact plane to the bearing face, not to the top of the tab.
The [bearing heights](views/gear-lengths.png) are 21.71 mm at the nose, 14.12 mm under the body and 24.13 mm
under the wings. The keys above those faces add 5.90, 5.90 and 3.21 mm respectively. The nose shoulder starts
at 18.43 mm and sits inside a recess; the skin in profile is at 17.70 mm.

The wheelbase is 160.02 mm. The body and wing tracks are 24.00 and 68.75 mm. The four-wheel trucks have
9.21 mm between axles and 6.98 mm between paired tyres. These agree with the long-body footprint in
D6-58326 §7.2.1. The nominal 7.31 × 2.54 mm tyres correspond to the 46 × 16 inch option in §7.2;
the flat on the bottom represents a loaded tyre.

The model uses the 7° in-flight wing shape on the table too. Against the parked drawing, the projected skin
line is about 3 mm high at the wing legs, roughly 1 mm high at the nose and close at the body legs. These are
approximate outline readings, not specified strut lengths. Correcting the wing gear would mean lowering the
inboard wing and its sockets as well. Shortening just the outer legs would lift their tyres off the table.
On the stand the trucks tilt but the struts do not extend like a real 747's: the
[lift-off comparison](views/c31-gear-tilt-vs-photos.png) puts the wheels about 2 mm high.

- **Fin (FINAL-J4).** The whole fin sits +0.80 mm aft of C30 (C31_FIN_DX 0.64 in the C30 build frame), and the upper fin is ramped
  back −0.80 from z 90.81 to the fin top, so the tip returns to the C30 tip: the fin-tip trailing edge is the aftmost point, at
  ACAP 231'10" exactly (gate G-SC-T). The tip chord 26.54 and the fin height are unchanged; the stripes follow the fin.
- **Belly.** The lower lobe is re-lofted −1.70 mm with the stance −1.00 and the fin raised +0.75 (Z2): keel E 12.98 mm (ACAP §2.3.1 band
  11.75–13.00).
- **ACAP p.28 note.** The p.28 drawing draws the keel at 13.69 mm at 1:160, while the §2.3.1 table gives E max 13.00: the two ACAP
  sources differ by 0.69 mm. The gate uses the ground-registered table band; the ground-registered p.28 side-keel read (−0.708) is
  reported as INFO only.

The colour bands follow photographs of the real airframe and of the type; titles, registration and logo artwork are omitted. The
shades are approximate.

**Sources.** Reference airframe N473EV (a citation of the photographed aircraft; the model carries no marks):
[September 1989 aircraft photograph](https://www.jetphotos.com/photo/9703936) · [airframe and engine record](https://www.jetphotos.com/info/747-19657) · [period photograph](https://www.airliners.net/photo/Evergreen-International-Airlines/Boeing-747-121-A-SF/1582563). The reference images were compared locally and are not redistributed.

**Simplified for printing:** panel lines are engraved grooves, wider than scale; each fan is 12 ribs. Gear linkages are
solid details rather than working hinges. Tyres retain flat contact patches. Hydraulic hoses, louvres, beacons, aerials
and flags are omitted.

**Views (1:160, from the sealed meshes):** [profile](views/c31-z9-profile.png) · [plan](views/c31-z9-plan.png) ·
[front](views/c31-z9-front.png) · [rear 3/4](views/c31-z9-rear34.png) ·
[gear tilt vs two lift-off photos](views/c31-gear-tilt-vs-photos.png).

## Files and rebuild

The files in this folder are the C31 set: `Boeing747.gcode.3mf` (seven plates), `Boeing747.blend`, `stl/` (the sealed kit
meshes), `data/` (geometry, stand, slice and view JSON) and `views/`; the C29 files are at commit `5cfbe2a`. `Boeing747.blend`
opens in the scene **Stand**: the aircraft on its 15° stand, each main truck resting on its climb stop (wing trucks 67.6° and body
trucks 25.0° to the ground), seen through the cover camera. The body trucks sit 10° nose-up to the fuselage, between the two lift-off photos' 8.5° and 11.4°: after lift-off a 747 tilts its wing trucks steeply and its body trucks only slightly
([check against two lift-off photos](views/c31-gear-tilt-vs-photos.png)). The scene **Table** (scene selector, top right) holds the table pose
with every truck level. The C31 pipeline is in [scripts/](scripts/);
run it from `Boeing747/scripts` into fresh folders with `C31_K=1.25`, `C31_BASE_GEO=RUNbase/geometry.json` and `PYTHONPATH=.`.

1. **Geometry:** `build.py` (Blender) into `RUNbase`, then the C30 kit stage into `RUNa`; `c31belly.py` (belly and front gates),
   `c31sc.py` (size), `c31gkf.py`, `c31z8.py` (tail and fin), `c31z9gate.py` (views).
2. **Gear:** `c31geo.py` (truck31 / leg31 / nose31, the stops and the socket cut), `c31stops.py`, `c31armsolve.py`, gates
   `c31gstop.py`, `c31gt2.py`, `c31sweep.py`, `c31stance.py` (G-Q3), `c31hcad.py`, `c31ghidbase.py`, `c31ghidb.py` +
   `c31ghidb_render.py` (Blender), `c31hpair.py` + `c31hpair_render.py`.
3. **Plate 5 and PJ-T31:** `c31p5.py` → `c31p5g.py` (G-code gates), `c31drum.py` (G-DRUM); `c31pjt.py` → `c31pjtg.py` (Z6
   deposited lever, G-T1e, G-T4C, PJT-ROADS); `c31m620.py` (J-7 colour-change count).
4. **Plate 3:** `c31p3brim.py` (FINAL-I recipe on the C31 meshes; the gate stage holds CURL v2, CURL-LEN, ZONE with Z-dR
   (FINAL-M), MARK and EVID).
5. **Kit (Z14):** `c31stand.py` → `c31standg.py` (stand31 and G-STAND), `slice_c31.py` (plates 1, 2, 4 and PJ-S31), `c31r14.py`
   (P2 0.24 / 0.28 crown binding), `c31g4b.py`, `c31kitseam.py` (seam key, G5-WIN), `c31cg.py` (deposited CG and nose share),
   `c31pack.py` (the packed `Boeing747.gcode.3mf`, J-7 and seeded counts, caps), `c31z9views.py` (views on the stand;
   `--save-blend PATH` saves the table-frame scene), then `c31stand_blend.py` (Blender, `-- data/geometry.json OUT.blend` on that
   blend: the shipped `Boeing747.blend` with its Stand and Table scenes).
6. **Docs and case:** `c31rf1pair.py` + `c31rf1pair_render.py` (the R-F1 sheets in `views/c31-rf1-*.png`),
   `c31proofsheet_render.py` + `c31proofsheet_label.py` (the proof-sheet figure), the doc gate `c31docs.py`, and `c31case.py`
   (sealed case manifest, route A, pin Ø1.0; every gate runs through it).
7. **C31 correction (one-way key, 10° body stops):** `c31geo.py` holds `CLIMB` body 10.0 and `c30geo.py` the key's
   `KEY_TOP_FLAT` 12.0 (flat top, centred: `KEY_Y` 0; environment `C31B_BODY_CLIMB`, `C31_KEY_TOP_FLAT` and `C31_KEY_Y` only for
   controls; `C31B_LEGACY=1` admits the C31 7.0° stop and 0.8 top flat solely to rebuild control inputs). `c31key1way.py` is
   G-KEY-1WAY (fit, free-approach roll sweep with certified bounds) and `c31b_keyfig.py` draws `views/c31b-seam-key.png` from its
   JSON; `c31relief.py` is G5-RELIEF-BRIDGE (the bridge that closes the key's top relief); `c31meshid.py`, `c31plateident.py` and `c31settingsdiff.py` prove what stayed
   byte- or mesh-identical; `c31p3carry.py`, `c31z8b.py`, `c31fnscope.py` and `c31repointonly.py` carry sealed C31 verdicts by
   identity; `c31pred.py` runs the predecessor controls; `c31blendcheck.py` checks the saved blend; `c31b_inputs.py` and
   `c31finald_polys.py` regenerate control inputs. `c31paths.py` resolves every scratch input: set `C31_SCRATCH`,
   `C30_SCRATCH` and `C31_PYLIB` to your own folders (the C31 scratch folders are not in the repository).

8. **C31c windows:** use the default `C31_K=1.25` build, with `C31_BLANK_CONTROL` unset. Archive C28 (`442151c`)
   `data/geometry.json` as `C28_JSON` and C31b (`903ad9c`) as `OLD`, with `OLD/data/geometry.json` also at `OLD/geometry.json`.
   Check the stripe at all original stations with `c31g4b.py PACK PACK SLICE_JSON --windows`. Run
   `c31windows.py KIT C28_JSON OLD OUT_JSON PACK SLICE_JSON` on the STLs, 3MF and paths, then run the same script in
   Blender on the saved display file with `-- KIT C28_JSON OLD SCENES_JSON`. Render both kits with
   `c31z9views.py KIT PAIR --window-pair --tag before` (then `after`), and combine with `c31windows_fig.py PAIR OUT_PNG`.
9. **C31c gear and pack:** after building both gear jobs, run `c31cgear.py OUT --p5=RUN --pjt=RUN --prior=OLD/Boeing747.gcode.3mf`
   where `RUN` contains `design/` and `pjt/`. For plate 3, use `c31b_inputs.py p3input` on the original `8caf095` pack,
   not on a later re-export (Studio dropped ten engine triangles on the next import). Apply `--shift 3=2.50` in `c31pack.py`
   and compare P3/P4 with `c31plateident.py`. Include the measured P4 slice record in `slice_c31.json` for `c31standg.py`.
   `c31cg.py --packed-p5` reads the gear from plate 5 when all four sources are the final pack.
10. **Separate upright proof:** from `Boeing747/scripts`, with the stock C31c data and no control overrides,
    run `python upright.py OUT --number 4` into a new directory. `OUT/named.3mf` is editable;
    `OUT/upright.gcode.3mf` is the sliced test. Run `python upright_paths.py OUT` for deposited components and
    `python upright_travel.py OUT` for the contact sweep, then `python upright_check.py OUT` for the controls and
    kit exceptions. Use a different output directory with `--colour` for
    the slot 1/4 comparison. Run Blender in background with `--python upright_preview.py -- OUT` on the colour job
    to render both configurations at the same cameras.

Each negative control must fail (`NEGATIVE CONTROL OK`).

**Coordinates.** `x` runs aft from the radome, `+y` is starboard, 1 unit = 1 mm. The generic 3MF and G-code helpers come from
`Margaret/scripts/`. [REVIEW.md](REVIEW.md) holds the design history and the panel's decisions, newest first.
