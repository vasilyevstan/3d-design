# Boeing 747-121(A/SF) — 1:160 kit (C34)

**C34:** The printed P1 inner-wing undersides sagged. P1 now has white tree supports under both
inner wings, and P3 has a removable grey pad under each inboard pylon seat
([before/after](views/c34-p1-support.png)). The owner’s P1 reprint is still pending.

![The 747 on the removable white stand, aircraft pitched up 15°, trucks at their calculated stops](views/c33-stand.png)

**Print PJ-T32 first (plate 6).** This white proof checks all four main units before you spend
filament on the aircraft. Each leg prints upright with the truck already captive on a printed pin.
There is **no wire** to cut or thread. The four-wheel trucks tilt as units; individual wheels do not spin.
The nose unit is fixed. **Physical status: NOT PASS.** Digital checks cannot establish free movement,
retention or strength. Follow the [owner proof sheet](#owner-proof-sheet) before installation.

**C34 keeps the C33 geometry.** The exposed wing strut measures **13.38 mm**, down from 16.62 mm
on [C32](https://github.com/vasilyevstan/3d-design/tree/5a2a2c6/Boeing747). Both wing sockets sit
3.20 mm lower and both legs are 3.20 mm shorter, so the tyres still reach the table. The inner wings
print with the fore fuselage. **Do not mix C32 wings, fore sections or wing legs with C33 or C34.**

![C32 left and C33 right: matched stand, side, front overlay and rear views](views/c33-matched.jpg)

The short upper deck follows Boeing's D6-58326 and photographs of the 747-121(A/SF). The
[main-deck windows](views/c31c-windows.png) follow the passenger configuration: 72 left, 81 right
and five door panes on each side. All 163 print flush, with no separate glazing. The left gap is for the
cargo door. The four-colour model carries no titles, registration or logo. The fin has four stripes over a ring arc.
At 441.6 × 372.8 × 120.8 mm the body exceeds the P2S bed diagonal, so it prints in two sections
with a one-way glued key. Display it [on the table](views/c33-table.png) or on its 15° stand.

## Plates and proof jobs

Open [Boeing747.gcode.3mf](Boeing747.gcode.3mf) on a **Bambu Lab P2S, 0.4 mm nozzle, textured PEI, PLA Basic**.
Send one plate at a time. Keep the supplied orientation, scale, supports and AMS mapping. Do not re-slice.
The file holds the sliced plates only, without the models, so Bambu Studio opens it in **Preview** and prints
the checked G-code as is. Check **P1: 11h 32m, 215 layers** and **P3: 4h 44m, 193 layers**.
If Studio shows 0.20 mm layers on P3 or
offers to slice, you have the `af2a5e5` or older file: it carried the models, and Studio re-sliced them at
its default settings (0.20 mm layers, classic walls, auto brim), which is not the checked kit.
Start with **6 → 7**, then the kit, checking the colour gear on **5** before committing to the large plates.
PJ-T32 replaces PJ-T31; no separate proof download or loose hinge parts are needed.

| Item | What prints | Layers and recipe | Time | Filament | Changes (J-7 / seeded) | Cap (time / g / changes) | Status | SHA-256 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| PJ-T32 | Plate 6: four captive main units, no nose | 0.16 mm after 0.20 first; mono white, modelled stock, no tower | 0:40:02 | 3.51 g | 0 / 0 | 1:15 / 15 / 0 | NOT PASS | `1cfe48bf9a4e80dcac54c48864d7a655aeccf24c992c327c77bb6467d47f4047` |
| PJ-S31 | Plate 7: fore key and aft sleeve samples cut from the kit seam | 0.24 mm after 0.20 first; two-layer raft, tree supports, solid keys; mono white | 0:51:05 | 25.62 g | 0 / 0 | 1:15 / 30 / 0 | NOT PASS | `fa3da13b2fb490f016b0ed53888593067ea8436f0fc78e32c8fc343c9e7c944c` |
| 1 | Fore fuselage, inner wings and male key | 0.24 mm after 0.20 first; two-layer raft, white trees from bed under both inner wings and around gear sockets, solid zig-zag key, prime tower | 11:32:04 | 278.02 g | 182 / 183 | 13:30 / 320 / 186 | NOT PASS | `530928e7da69954afc09fab56577c7687ef58c96317504377b723cfb04df8496` |
| 2 | Aft fuselage, fin and tailplanes | 0.24 mm, 0.28 above object z 44.40; two-layer raft, tree supports, solid zig-zag sleeve, prime tower | 20:02:45 | 368.91 g | 601 / 602 | 23:00 / 420 / 700 | NOT PASS | `93d91c7e30738ab366e86f3901283f5543662c10abdc3d22fc81a8b3aa6f3930` |
| 3 | Both outer panels and four engines | 0.24 mm after 0.20 first; wings 8 mm outer brim, zero gap, four-level tongue stock, two grey inboard pylon-seat pads, no raft; engines 2 mm brim; prime tower | 4:44:24 | 96.48 g | 103 / 104 | 4:58:29 / 99.14 / 105 | NOT PASS | `ac3c73b561480d4858bec5312c0ff335c55a9df5dde4985638f379e874ef2c63` |
| 4 | Stand, upright | 0.24 mm after 0.20 first; no support; mono white | 1:40:59 | 69.78 g | 0 / 0 | 2:00 / 85 / 0 | NOT PASS | `3a3e9b377ea04fc2142629df38b1ba9a803dc5a6b40b3af859728ada499daa46` |
| 5 | Four captive main units and the fixed nose | 0.16 mm after 0.20 first; modelled stock under mains, support under nose, slots 1 and 4, prime tower | 2:04:34 | 28.75 g | 44 / 45 | 2:30 / 36 / 55 | NOT PASS | `c706863d455030363956886fcc3c1dbb0b78a66afa25fece613f29acbbbd2ae1` |
| Kit P1–P5 | Aircraft and stand, excluding proofs | Includes P1 wing trees and P3 seat pads | 40:04:46 | 841.94 g | 930 / 934 | 43:30 / 930 / 1050 | NOT PASS | `b173334c9f4a0136fcdeada8ce2c15aaec0fbf96a81b48853a236a77463b5795` |
| All seven | Kit plus both proofs | C34 kit plus unchanged PJ-T32 and PJ-S31 | 41:35:53 | 871.07 g | 930 / 934 | Kit and proofs capped separately | NOT PASS | `b173334c9f4a0136fcdeada8ce2c15aaec0fbf96a81b48853a236a77463b5795` |

- Plate hashes cover the individual G-code streams. Both totals give the **whole archive** SHA-256.
  P1 and P3 changed. P2, P4, P5, PJ-T32 and PJ-S31 are byte-identical to [C33](https://github.com/vasilyevstan/3d-design/tree/e65fa0b/Boeing747).
  Times include startup; grams sum the per-slot header values, including purge, stock and supports.
- J-7 counts actual slot changes (`M620 S0A` through `M620 S3A`) after machine startup and before
  end code, starting with the last startup load. Seeded adds the first load on each multicolour plate.
  The caps use seeded counts. The [C34 P3 rim check](data/c34-gates.json) includes brims, stock
  and tower: 4.3375 mm to the edge against a 4 mm minimum.

**Plate 3: keep the grey steps under each tongue until the plate cools.** These are removable
supports, not part of the wing. The [C33 underside comparison](views/c33-p3-stock.png) shows how
the retained FB1 stock backs the 1.16 mm course. It is separate from the two new pylon-seat pads.
Across both tongues at 0.92, 1.16 and 1.40 mm, the longest unbacked path is **1.750 mm**
(longest straight stretch **1.666 mm**), with **0.430228 mm** maximum overhang. These pass the
C34 limits of 5 mm and 0.4305 mm. This is a toolpath check, not evidence of physical release.

The engine meshes are unchanged. Re-slicing P3 changed some engine paths; all four engine keys
and underside checks passed. See [C34 measurements and controls](REVIEW.md).

| AMS slot | Filament | Where it goes |
| --- | --- | --- |
| 1 | Porcelain / warm white `#F3F1E9` | Body, belly, cheatline, fin, cowls, legs, hubs, stand and both proofs |
| 2 | Dark green `#267156` | Lower fuselage band, fin stripes |
| 3 | Alloy / light grey `#A6ACB0` | Windscreen, main-deck panes, wings, inlet lips, spinners and cores |
| 4 | Blue black / Charcoal `#243542` | Upper band, visor, upper-deck lights, fin stripes, APU nozzle, fans, tyres and brake packs |

**Print orientations.** On PJ-T32 and P5 the four mains stand upright on their tyres. Viewed from the front
of the bed, the mains run **left body, left wing, right body, right wing**. P5 adds the upright nose to their
left. Keep them labelled as you lift them off; the sides are the pilot's left and right facing the nose.

## Clean the parts

1. **Lift each modelled stock block away** from the cooled main unit. Flex the plate to release the unit,
   hold the tyres and cheeks, and pull the single white block straight down, away from the eye.
   The design leaves a 0.16 mm air gap. Inspect against a light. Do not pry, drill or glue the bearing.
   Stop on a trapped strip, fusion, binding, whitening or a crack. Remove the separate slicer support
   under the fixed nose oleo on P5.
2. **Plate 3 wing brim.** Peel from the trailing edge and tips toward the leading edge. Under the leading-edge
   band the 8 mm brim is fused by design (about 364 mm² per wing); trim or sand any residue flush.
   Expect a step up to 0.12 mm. Pull the grey stepped block straight down from each tongue.
   The minimum vertical gap is 0.24 mm. Stop if the block is fused; do not pry or cut into
   the tongue. Inspect the underside for loose strands and sag before dry-fitting.
   Trim the 2 mm engine brims at the inlet rim.
3. **P3 seat pads.** On each outer panel, find the grey pad under the engine seat nearest the
   fuselage. Support the wing beside the pocket. Grip the exposed pad with tweezers and pull it
   straight out of the pocket, away from the wing. Do not lever against the thin rim. Stop if fused.
   Check for strands up to 7.6 mm and small dabs at the leading edge (R-P3-ZD). Remove loose
   residue, then dry-fit the pylon key without forcing it. See K-6 below.
4. **P1 wing supports.** Once cool, remove the two-layer raft. Hold the wing near its root,
   clip the white tree trunks into small sections and peel each branch away from the underside.
   Do not pull on the grey skin. **Keep the two grey flap-track tabs on each trailing edge.**
   Inspect both gear sockets and wing-joint openings for scraps. Check the left inner wing's
   leading underside just inboard of the outer-wing joint for white support left behind; clip,
   do not pry. Check both undersides for sagging loops before assembly.
5. **P2 and PJ-S31.** Remove the two-layer raft and peel off the trees slowly. On P1 and the
   seam proof, feel along the underside of the male key's tip and scrape any droop flat before fitting.
6. **Plate 4.** No support. Check the stand peg is clean.

## Assembly

Complete the [proof checks](#owner-proof-sheet) first. Dry-fit the colour units before gluing anything.

1. **Seam.** Dry-seat the fore and aft halves three times (≤ 10 N; gap and step ≤ 0.15 mm).
   The [centred key](views/c31b-seam-key.png) is flat on top (12 mm), pointed underneath,
   with 0.10 mm clearance per side and 18 mm engagement. Upside down it stays at least 0.94 mm
   outside the mouth; a roll of 20°–340° is blocked by at least 1.06 mm. Do not force it.
   Glue both seam faces and the male key, clamp on the outer skin with tape or bands nose-to-tail, cure 24 h.
2. **Wings and engines.** Dry-fit the outer panels to the inner wings at the joint 66 mm from the centreline.
   Slide each tongue into its socket without twisting. Check for a flush seam before gluing.
   Push each engine straight onto its pylon key.
3. **Gear.** Dry-fit all five upright units in their keyed sockets. The two longer mains go under the wings,
   the shorter pair under the body. Check all 18 tyre flats on glass or stone and repeat T-Q below.
   Fit each leg with a small dot of gel CA **at the socket only**. Keep the pin, eye and truck free.
   No wire, hinge assembly or adhesive at the joint.
4. **Stand.** Lower the aircraft along the peg at 15° until the belly seats. Do not glue it.
   The 5.0 × 4.0 mm peg seats 15.78 mm into a 5.4 × 4.4 mm socket, leaving 0.20 mm per side.
   Maximum calculated rock is 1.45°. To remove, lift along the peg.

Lift roughly level (within ±5° pitch and ±3° roll) or straight off the stand. Set down within 5° of level
and allow the trucks to slide and settle. Wider handling angles require separate filmed releases.

## Gear

![C32 and C33: wing-root underside and exposed gear at the same angles](views/c33-root.jpg)

- Each main truck and its pin print as one moving body inside the leg's closed eye. The printed pin is
  Ø1.48 mm in a Ø2.16 mm bore. The smallest gap in the sliced paths is **0.202902 mm**.
  P5 drilled-eye wall: **N/A – printed pin, C32 A2**. The internal bead-gap check still applies.
  Loaded eye clearances are 0.840 mm body and 0.765 mm wing.
- The pin gap clears the 0.20 mm limit by **0.002902 mm**. The stock block has 0.199264 mm of
  withdrawal clearance, **0.029264 mm** above the 0.17 mm limit. These are digital clearances,
  not printed running play or release force. Check both on PJ-T32.
- **Bottom strap (AM45).** Four full 0.16 mm courses (height *h* = 0.64 mm) cover the central
  **1.30 mm in u** along the 2.16 mm span. The required transverse breadth *b* is **≥ 1.16 mm in v**
  (working band |v| ≤ 0.58 mm). The deposited breadth is 1.271–1.272 mm. At 1.08 N·mm, calculated
  bending stress σ = 6M/(b·h²) is 12.4 MPa as sliced and 13.6 MPa at the CAD breadth of 1.16 mm,
  below the 15 MPa limit. A 1.00 mm breadth gives 15.8 MPa and fails. This is not a strength test.
- On the 15° stand the calculated truck angles relative to the fuselage are **9.22° / 9.14°** for
  the body and **52.03° / 52.00°** for the wings (left / right). The stops are intended to work by gravity.
  The struts do not extend. The braces, collars, doors, hubs and tyre shoulders are integral details.
- The wing seat prints at 21.00 mm. Its loaded limit is 20.68 mm against the 20.92533 mm socket,
  leaving 0.24533 mm of upward float. The nose and body support the aircraft. With ±0.05 mm
  seat variation the calculated maximum nose gap is 0.0238 mm, roll 1.1463° and tip drop 3.4887 mm.
- [C33 balance estimate](data/cg.json) from model deposits at 1.24 g/cm³: aircraft 292.17 g, CG x 210.612 mm,
  nose share 4.14%, excluding support, purge and stand. The [installed gear](data/c33-gates.json)
  clears the stand by 3.84167 mm in the display pose. The [stand check](data/stand.json) gives
  3.23140 mm swept clearance after play and a 1.11477 mm minimum extraction bound. These are
  different checks, not interchangeable clearances.

## Owner proof sheet

**Print PJ-T32 first.** Use white PLA Basic in slot 1. Clean all four units as above. Check each hand and
family separately, off the airframe. Stop on any failed check; a push that frees a truck does not prove
gravity release. No physical item is PASS. Record results and film the motion with an angle reference at
**120 fps or faster**. The proof contains four units only; use your own jig, weights and gauges.

| Test | Setup and action | Pass limit | Status |
| --- | --- | --- | --- |
| Release | Inspect the empty stock space. Hold the leg and gently rock the truck, then set it down. | Four tyre flats per truck; no strip, binding, whitening or crack. | NOT PASS |
| C03 T6 | Each unit: 4.4 N vertical, 1 N lateral and 1 N fore/aft, 10 s each. | No crack; set ≤ 0.10 mm, wobble ≤ 0.50 mm. | NOT PASS |
| C03 T7 | Apply a 3 N separating pull for 25 cycles to the captive joint. | No crack; migration ≤ 0.10 mm, ovality ≤ 0.05 mm; free motion afterwards. | NOT PASS |
| C04 T1/T2 | Hold the leg in a jig. Film five unassisted releases per unit at each end of the sideways play, level and at 15° nose-up. Continue to 25/25 per family for each test. | Reach body 10° ± 1.5° or wing 53° ± 2° relative to the fuselage. First rebound ≤ 4° body / 10° wing, second ≤ 1° / 2°; settle within ±1° in 1 s and hold 5 s. | NOT PASS |
| C05 T5 | With 145 ± 5 g at 0° and +5° in the jig, set down on the table and on a clean reference. | Body levels within 0.5°; wing rests on four tyres without backlit gaps or white contact. A 0.30 mm rear shim should fail at about 1.87°. | NOT PASS |
| PJ-S31 | After PJ-T32, print plate 7 and check the key as below. | Three seats ≤ 10 N, gap and step ≤ 0.15 mm at eight sites. Upside down must not enter. | NOT PASS |
| T6-N | P5 nose axle: 1.0 N lateral for 10 s. | No crack; returns within 0.20 mm. | NOT PASS |
| T-Q / R7-K | Repeat release and load checks on P5, then dry-fit all five units. Check each nose tyre and gently push a wingtip. | A 0.05 mm feeler cannot pass under either nose tyre. Tip dips ≤ 4.0 mm and returns level unaided. Trucks level within 0.5°. | NOT PASS |

- **PJ-S31.** Before the 3 dry seats, check the male bottom flat: a continuous strip 0.8–0.95 wide;
  no loop hangs > 0.3 below the flat; nothing outside ±0.55 of the key centreline. Trim any strand
  that breaks these with a blade. Stop if it catches at the mouth top; never force the key.
- **T-L/T-L2.** Check level return and body trucks at 25 ± 2° to the ground on the stand.
  Do not shim the nose or install a binding unit. Record any failure before adjusting a seat.
- **K-6 (P3).** Photograph both inboard seats and mortise mouths, plus the leading-edge band, before gluing.
  Include a low front view (about 20°). Report if a strand crosses a mortise mouth, stands proud > 0.2 mm
  after trimming or droop is visible > 0.7 mm from the pylon side. These trigger review of fallback fb1-R.

## Known deviations and likeness residuals

| Residual | Measured condition | Limit or control |
| --- | --- | --- |
| R-C32-CAD | At exact CAD level the body pin is 0.34625 mm off-centre against 0.34 mm radial clearance: **0.001862 mm³ per body truck** (0.001861720 unrounded). | A further +0.05 mm gives 0.046029 mm³. Deposited-contact Table overlap 0, host insertion 0.000000 mm³, stance 0/32 failures. |
| R-C33-FILLET | A shallow 0.39–0.78 mm concavity remains at x 141.5–148, 21.2–23 mm off centre. | The p.28 lower profile differs by 0.336 mm RMS. The exposed strut is 13.384 mm and the wing/body ratio is 2.13. |
| R-C34-P1LIP | Two local underside runs remain at the stand-pocket lip and body gear sockets (5.4865 and 7.3766 mm). They are not on the wings. | Within 0.010 mm of C33. Check the openings for strands before fitting. |
| R-C34-KEYEND | All nine full support bins contact the key. The last partial bin is empty; maximum gap 1.4399 mm. | Limit 1.50 mm. All 816 clearances are 0.1041–0.1132 mm. Inspect the tip before inserting. |
| R-C33-P3STOCK | Top stock clearance L/R 0.220324/0.220516 mm, minimum 0.220 mm. Two short right inner-wall paths miss the two-end bite check. | Calculated downward collision is zero. Neither removal force nor surface finish is proven. [Measurements and controls](data/c34-gates.json) |
| R-C33-P3GAP | Unused. No floating gap fill at 0.92 mm outside the pylon zones. | The separate pylon-zone check below still applies. |
| R-P3-ZD | Four floating runs in the two pylon zones at z 0.92; longest 7.548 mm. Length outside fairing L 3.765 / R 3.764 mm, up to 0.673 mm out. | Strict zero projection fails. Limit 4.00 mm per wing, 0.70 mm out, hidden from 30° above. K-6 remains open. |
| FG1, inherited 0.60 mm stock | Historical hinge probe 0.598 mm from 0.002 mm ray-origin bias; CAD floor 0.600 mm. | The outboard panels use the original C32 surfaces, cut back at the new joint. |
| N / P, nacelle ground clearance | Outboard 13.884 mm; inboard 8.806 mm. | ACAP p.30–31 ranges 11.38–13.31 / 7.13–8.56 mm; +0.57 / +0.24 mm over. |
| R-NAC, nacelle OD | 16.822 mm | JT9D 16.40 mm; +0.42 mm. |
| Front section H/W | 1.0638; constant-section ring 1.0546. | 1.055 ± 0.012, ACAP p.28; ring +0.37 mm. |
| R10-S, tailplane side | Lower edge median / p90 2.134 / 3.99 mm; upper 0.67 / 1.429 mm. | Target ≤ 0.5625 / 1.125 mm; guard recorded value + 0.05 on both hands. |
| R11-U / R11-L, fin | Row 175: 4.74 px; 200 / 225 / 250: 4.99 / 5.70 / 8.55 px. | Pinned reference at 0.309 mm/px; target 4 px; guards 4.99 / 5.24 / 5.95 / 8.80 px. |
| R10-X, tailplane tip | Trailing edge x 439.877 vs 436.56 mm. | ACAP plan 229'2", +3.32 mm; drawing linework extends beyond dimension. |

The supplied **Table** scene uses deposited first contact, not the interfering CAD pose. The body trucks
sit 0.02625 mm below the nominal contact plane in this display only. The 18 nominal tyre contacts
and tolerance sweep are separate measurements. At the **Stand** first-contact angles, continuous CAD
body overlaps are 0.000217855 / 0.000010412 mm³ left / right. Neither display establishes physical fit.

The 7° flight wing puts the tips 5.7–8.0 mm high against the parked drawing. The nose / hump side deviations
are 1.87 / 1.78 mm. Lower leading-edge courses 0.68 / 0.92 can overhang 1.60 / 1.61 mm despite anchored ends.
The open body fork, flat lug and D-section oleo are print compromises. The [Candidate 31](REVIEW.md)
R-F1 reference is a 1.6 × 1.2 mm front window, two 0.16 mm slits, at most 0.15 mm² of low-front light
and a rear opening up to 0.27 mm farther aft over 0.75 × 0.80 mm. The rear gap grew by up to
0.3 × 0.5 mm. These are historical comparison bounds, not a new visibility measurement of the captive joint.
The fixed nose keeps the Ø1.90 / 2.25 mm oleo in place of the measured 1.43 / 1.77 mm.

## Scale and sources

1:160 (6.25 mm per metre), from [Boeing's classic 747 airport-planning manual, D6-58326](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/747_123sp.pdf), §2.2.1.

| Dimension | Real | Model |
| --- | ---: | ---: |
| Length, nose to fin-tip trailing edge (231'10") | 70.66 m | 441.644 mm |
| Fuselage, nose to tail-cone end (225'2") | 68.63 m | 428.947 mm |
| Fin-tip trailing edge aft of the tail cone (6'8") | 2.03 m | 12.697 mm |
| Span | 59.64 m | 372.752 mm |
| Table to fin top on the tyres | 19.33 m | 120.835 mm |

Measure to the bearing face, not the tab tip. Socket heights above the tyre plane
are 21.71 mm at the nose, 14.12 mm under the body and 20.93 mm under the wings. The keys add 5.90, 5.90
and 3.21 mm. The nose shoulder starts at 18.43 mm inside a recess, with the profile skin at 17.70 mm.
Wheelbase is 160.02 mm; body / wing tracks are 24.00 / 68.75 mm. The tandem spacing is 9.21 mm,
paired tyre spacing 6.98 mm (D6-58326 §7.2.1). Nominal 7.31 × 2.54 mm tyres represent the 46 × 16 inch option.
The keel at 12.98 mm follows §2.3.1 (11.75–13.00 mm) rather than the 13.69 mm drawn on p.28.

The colour bands follow photographs of the real airframe and of the type; titles, registration and logo artwork are omitted.
The shades are approximate. Reference airframe N473EV:
[September 1989 photograph](https://www.jetphotos.com/photo/9703936) · [airframe and engine record](https://www.jetphotos.com/info/747-19657) · [period photograph](https://www.airliners.net/photo/Evergreen-International-Airlines/Boeing-747-121-A-SF/1582563).
Panel grooves are wider than scale; fans have 12 ribs. Hoses, louvres, beacons and aerials are omitted.

## Files and rebuild

`Boeing747.blend` opens in **Stand**. Select **Table** for the level pose. `stl/` contains installed parts,
not the print arrangement or breakaway stock. Use the sliced archive to print. All 87 [STL hashes](data/sha256.json)
and the blend match C33. The 11 changes in that historical ledger are relative to C32.
The outer panels use ASCII STL to preserve the original facet planes. Like the binary STLs, these
are byte-pinned assets: do not reformat their headers or convert their line endings.
Use `c32_gear` in [geometry](data/geometry.json) for installed poses;
legacy tilt and inactive displacement fields are construction metadata. See the [C33 layout](data/slice_c31.json),
[pack manifest](data/pack_manifest.json), [C34 sources](data/c34-sources.json), [gates and controls](data/c34-gates.json)
and [review](REVIEW.md).

**C34 support update.** Run `python c34docs.py` from `scripts/` with `e65fa0b` available in git.
The checked print file contains no meshes. For a build, use a separate `e65fa0b` worktree
with the C34 scripts and the **C33** `data/pack_manifest.json` to pin the inputs. The CAD
archive from `af2a5e5` has the same seven streams as `e65fa0b`. On separate cache-free replay projects,
`c34slice.prepare` applied `{1: 4}` (wing windows, socket and mortise exclusions, two pad rings)
and `{3: 3}` (inboard seat pads, local first-layer expansion zero). Only P1 and P3 were sliced.
`c34c03.py` scores the external M1 sweeps and deletion controls. `c34excl.py` checks deposited
support; `c34p3.py` checks the stock and wing paths. `c34pack.py` requires the original run
evidence, including the key and seam replays, before packing and calling `gcode_only.py`.
A fresh slice is not a substitute for a checked stream.

**C33 geometry and original plate build.** The following steps document the baseline, not a
recipe for re-slicing the C34 print file.

Run from [scripts/](scripts/) with fresh absolute output paths. The reference toolchain was Python 3.13,
NumPy 2.5.5, SciPy 1.18.1, trimesh 5.2.6, manifold3d 4.0.0, Shapely 2.2.0, Blender 5.2.3 LTS and
Bambu Studio 02.09.01.70 with its P2S presets. Keep `Margaret/scripts/` in the same checkout.
Set `C32_BASE` to an **extracted 5a2a2c6 Boeing747 directory**, including its archive, blend, STLs and data,
not to the current folder. Keep that commit available to `git show`. Use `C31_K=1.25`, `C32_WING=1`,
`C32_TOP=Fix2`, `C32_PROFILE=REC`, `C32_RIM=blend`, `C32_FAIR=12.3`, a writable `TMPDIR` and the absolute
scripts directory in `PYTHONPATH`. The historical control jobs below are external test fixtures, not
included in the kit. Without them you can build the geometry, but cannot reproduce the certification.

1. Native loft: set `C33_ROOT=F1d`, `C30_Z6=1`, `C30_FIN_GRID=55.1493,0.28,54.7638,0.992325`.
   Use Blender `-b --factory-startup --python-exit-code 1 -P build.py -- NATIVE`, then
   `python c33cut.py NATIVE HOSTS`. The [66 mm facet sections](data/c33-y66-facet.json) register
   the new loft to the archived panels. Do not export the native aft or outboard parts instead.
   Check both sets against the [frozen manifest](data/c33-frozen.json), not against a new self-hash.
   Copy `C32_BASE/data/stand31.json` to `HOSTS/stand31.json`. Use `C31_BASE_GEO=HOSTS/geometry.json`
   and `C33_FROZEN` set to the absolute path of `data/c33-frozen.json` for the following steps.
   With the earlier runs under `BUILD`, the geometry checks are `c33audit.py NATIVE HOSTS BUILD`,
   `c33proof.py NATIVE HOSTS BUILD`, `c33surface.py HOSTS BUILD`, `c33fit.py HOSTS BUILD` and
   `c33jct.py BUILD RUN` (frozen `BUILD/c33-f1d` against F1b/F1c; C++17 and clang required).
   Build `c33distance.cpp` as `BUILD/c33-f1/frozen_distance.dylib` with `-O3 -std=c++17 -shared -fPIC`.
2. Use `GEAR=RUN` and `HOSTS=RUN/installed` for the frozen run. Run `python c32gear.py GEAR/pjt`
   and `python c32gear.py GEAR/p5 --p5`.
   Defaults: A1/A2/A3/A4 = 1/1/4/1, AM16 on, no solid override, right stop +0.006 mm. The two
   `upright.gcode.3mf` files are the mono and colour sources. `python c32sensitivity.py GEAR/k.json`
   reproduces the signed CAD trials. For the deletion controls repeat both `c32gear.py` commands
   under `GEAR/blade/` with `--delete-post`. Run `upright_paths.py` on `GEAR/pjt GEAR/p5`,
   `upright_travel.py` on `GEAR/pjt GEAR/p5 GEAR/blade/pjt GEAR/blade/p5`, then
   `upright_travel.py --legacy-control GEAR/pjt GEAR/p5`. Do not reuse prior measurement files.
3. Certification needs the archived failing inputs, not a re-slice of a different job. Run
   `python c32a.py HOSTS REF/run4-negative GEAR/pjt GEAR/p5`. `REF` contains the original white run4
   (`e43259f3…`, with its trial, travel and upright meshes), `b0` (original hosts), `installed1`
   (over-wide shoulder) and `a1/pjt/travel.json` (low eye). Set `C32_AONLY` to the rejected
   `e30eed55` run containing `p5/`, `pjt/` (including their original caches), `installed2/stl/` and
   `pack1/Boeing747.gcode.3mf`. These historical controls are not part of the print kit.
   The C09b check recomputes eye height, seats, stance and stop deletions from the sliced jobs.
   It compares every saved travel sample with a fresh solve (angle tolerance 0.002°).
   Run `c33drift.py BUILD/am11 RUN BASEPACK` against the two source jobs of the 5a2a2c6 archive `BASEPACK`.
4. `python c32installed.py HOSTS GEAR/p5 KIT`, then `python c32stand.py KIT`. Use `KIT=RUN/kit2`.
   For AM7, use the saved FB1 job as `AIR`, a sibling of `air6`, `air9` and `air11`.
   Keep `AIR/p3dy.3mf`, `AIR/air/{p1,p3}.gcode.3mf`, `AIR/air/slice_c31.json` and
   `AIR/air/work/named.3mf` together. Do not re-slice. The old `c32air.py ... c33` recipe produced
   the rejected enforcer, not FB1. The tower construction is recorded in `c33p3.py` and the
   [layout](data/slice_c31.json); the current stock sections are in `bar` → wing → `tower` in bed XY.
   `BUILD/ref` contains `p3base.3mf` from `8caf095` and `placement.json` from `6118e3d` (see `c31b_inputs.py`).
   Check the saved bytes with `c33bridge.py AIR OLD_PACK F1 F1PRIME_ARCHIVE` using the rejected
   `7170fca3` pack, the F1 job directory (`524a33ff`) and F1′ P3 archive (stream `3a3400dd`).
   These controls are not print alternatives. Then run `c32air.py AIR BUILD/ref --check`,
   `c32fb1.py AIR BUILD/ref BUILD/b0 RUN/proof` and `c32cg.py KIT AIR AIR GEAR/p5 RUN/balance`.
5. In background Blender use `-b --factory-startup --python-exit-code 1 -P c32blend.py -- KIT`.
   Reopen `KIT/Boeing747.blend` with `-P c32blend.py -- KIT --verify`. Run `c31windows.py` on that
   blend with `-- KIT BUILD/ref/c28geo.json BUILD/ref/c31b KIT/scene-windows.json`. The reference files
   are from `442151c` and `903ad9c`. Use `c33views.py -- C32_BASE KIT VIEWS` and
   `c33pairs.py VIEWS GRID` with the 2832 × 3685 p.28 raster.
6. Save the recorded controls under `RUN/proof` and geometry checks under `RUN` as listed in
   `c33pack.py` (`preflight`). Run `c31kitseam.py` with `--c32`, the new `--c32-p1-sha` and
   `--predecessor` (the `8caf095` job); run `c31key1way.py` with the run57 and tf8 controls,
   `c31settingsdiff.py` and `c31g4b.py --windows`. Use `python c33pack.py RUN AIR OUT` only after
   the live seam and one-way summaries show zero failures. Recheck the packed bytes with `c31g1g14.py`
   (unshifted P3 control), `c31settingsdiff.py`, `c31g4b.py`, `c31windows.py` and `c31standg.py`.
   Run `c33preflight_test.py RUN AIR eye` and repeat with `angle` to challenge the live gear replay.
   Repeat `c33bridge.py` with `--packed=OUT/Boeing747.gcode.3mf`. Repeat both B8 scripts on a fresh
   copy of the job layout pointing the P1/P3 paths at this archive; undo the 2.50 mm bed shift
   only in the CAD registration copy. AM7 changes P3 alone. Stop on a changed hash or failed control.
7. Make the print file with `python gcode_only.py OUT/Boeing747.gcode.3mf PRINT/Boeing747.gcode.3mf`. It removes
   the meshes, instances and assembly data, as Studio's "Export all sliced file" does, and keeps every G-code
   stream byte-identical. Studio prints stored G-code only from a file without models; otherwise it re-slices
   each plate from the project settings, resets them to the system "0.20mm Standard" preset and loses the
   0.16 mm gear recipe of plates 5 and 6. The packed-CAD checks above run on `OUT`.
   On the staged model run `python c33docs.py` with `C32_BASE` still pointing to the original C32 files.

Coordinates are millimetres: x aft from the radome, +y starboard, +z up.
