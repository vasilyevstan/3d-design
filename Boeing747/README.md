# Boeing 747-121(A/SF) — 1:160 kit (C38)

**Print PG first (plate 12).** Both grey wings and both tailplanes print together in **5:16:57 / 90.83 g**.
Load Porcelain in AMS slot 1 for the wing lights and Alloy in slot 3 for the grey parts.
Use the [sliced file and plate list](#plates-and-proof-jobs). **Plates 4, 5 and 9 are reprint-only.**
They are alternatives to PG, not extra steps. Sharing one tower saves 44:25 and 10.51 g.

**Risk:** One failure can cost the whole plate instead of about 2:33 / 43.7 g for a wing. A lifted or toppled wing can mark the other parts or end the job.

**Physical status: NOT PASS.** Stop and send photos on any defect. Use **Skip object** on the
printer screen for one isolated failure. Skip starts on the next layer. Some travel and
purge/tower moves still run; cancel immediately if the part is loose or moving, or if the
Skip thumbnail is unavailable. Cancel the job if the failed part can reach another one.
For a replacement use plate 4 (right wing), 5 (left wing) or 9 (both tails). The file is
model-free: you cannot remove parts in Studio. Do not re-slice.

![Plate 12 from the front of the bed, with enlarged first-layer paths at the left tail and wing roots](views/c38-pg.png)

### PG checks

1. **Layer 1:** All four brims down, both wing roots flat, no lifted corner. The 8 mm tailplane
   brims must attach along both roots. Look closely at the **Tail_L corner, X89–97, Y90–95**
   on the bed (A). The 10 mm wing brims are **not bonded**: expect a visible **0.22 mm gap**
   on both wings (B). The roots themselves must hold.
2. **At about 40, 80 and 120 mm**, check both roots for light underneath or rocking. When PT
   finishes at **Z67.72**, check that both tail brims held. During the **top 30 mm** of each
   wing, watch for sway or shift as the nozzle passes.
3. Let the plate cool and [clean the parts](#clean-the-parts). Check that the wing brims lift
   off without root damage. Photograph both skins of each wing, the straight tip, all four
   flap-track tabs, the root pocket and both pylon slots. Look for ribs, loose strands or
   wobble marks. No strand should hang below the outboard land of the outer pylon slot.
   For each tailplane photograph both skins, the straight edges and the cleaned groove.
4. **Dry-fit on an existing body before gluing.** The wings fit any C35 or later fore body,
   including C36 P1 `90694a13`. Slide each wing down and inboard at 45° onto its tenon.
   PT fits only the **ribbed C36 or later P2** (`829b8f40` here). **C35 P2 `93d91c7e`
   already has integral tailplanes.** Keep the PG tails as spares; do not glue them there.
   If you have no matching body yet, save the dry fit for [assembly](#assembly).

**On failure:** Use the failed part's separate plate for any revised file, with one
photo-approved change per failure. For root lift keep the 10 mm wing brim and set
`brim_object_gap` to `0.00`. For sway use a 15 mm brim and 50% outer-wall speed above
build Z 100 mm, then a modelled breakaway prop if needed. **Two failures = STOP** for owner options.

### New body only

**Proof order: PG → P1L → P1U → dry-fit and glue.** Wait for the owner's PG photos before
printing the white belly (plate 1, 2:01:43). **Wait for the owner's P1L photos before starting P1U.**
Keep the pieces unglued. Hold P2 and PE until the PG and fore-body photos pass inspection.

The old fore belly printed face down. The owner found open strands and rings along the keel.
The fore body now splits at the bottom of the green band. Both flat faces go on the bed.
The white keel prints on top, away from the supports. **P1L is the actual part and the proof**:
there is no separate belly sample. The aft belly still prints face down on P2.

![Old and new paths seen from below, at the same scale; not a finish prediction](views/c37-belly.png)

1. **P1L.** Cool and [clean the part](#clean-the-parts). Photograph the keel from below with
   the nose to the left and the stand opening on the right, as above. Include the two fairing
   cheeks. Shine **raking light along the centreline 125–160 mm aft of the nose tip** of the
   white piece. Check particularly at X142, Y0 on the assembled datum (133.24 mm aft of
   P1L’s own tip): nine solid layers (0.7221 mm) rather than
   the 0.80 mm target. Stop and send a photo of any pillowing, pinhole, loose line or ridge.
   - Check for a raised lip on the flat bed edge. File the support scars in Zone 2
     (X180–226.5). They should stay in the wing-root crease.
     The open rear fairing in Zone 3 (X226.5–258) should be clean. Inspect both tenons:
     **≤ 3.05 mm thick** after cleanup. Each wing root must slide on without force.
   - Check that the lower part of the J1 key is intact. Seat the nose gear in unglued P1L
     and try the stand peg without glue. Inspect the socket roof. Repeat with the aircraft dry-assembled: no rocking,
     wings level side to side, **≤ 1 mm difference between wingtips**. Record any checks that
     must wait for the matching part. These checks are not a load rating.
2. **After the owner approves the P1L photos, print P1U (plate 2) from this file only.**
   Stitched G6 passed on P1U `279604ed`, retained byte for byte in archive `d3c4094c`. Check both hashes
   in the table below. Do not use the earlier 142-layer upper shell. Photograph the
   radome lip from low in front: the first 1 mm above the seam, X≈8–12 mm from the assembled
   nose tip. Check the green crest and door tops. Stop on a loose strand, sag or raised edge.
3. **Dry-fit only after both parts pass inspection.** Use P2 as the jig. Check the J1 seat
   and both cheeks at the [six stations](#assembly). The stand peg must slide in without
   bottoming on the socket roof. Then follow the two glue stages below. Keep glue out of
   the stand socket. **If you don't have P2 yet**, leave the halves separate while you
   complete the [gear and seam checks](#owner-proof-sheet). Return to this step once P2 is available.

![Front-low view of the packed P1U paths; the three fine layers are highlighted on the right](views/c37-nose.png)

**Inspect on the actual prints.** On P1L inspect the rear keel X239–263, both fairing cheeks,
chin and white transition apron. On P2 inspect the first skin just aft of the seam, under the
aft belly and tailcone, and around the exhaust. Inspect the four wing tab heels on PW-R,
the four fan faces on PE, the main-truck undersides on PJ-T32 and both external belly faces
on PJ-S31. Send a photo of any loose strands, ridges or removal scars.

**No PC-T plate.** The tailcone sample missed P2's layer heights. On P2 itself inspect the
tailcone underside X ≥ 360 (bed Z19.46–35.30), especially S2 at X367.5–376.1 near Z23.
Look for fused support, scars and sag along the strip. X is measured aft from the nose in mm.

![P2 from below, before and after moving the tailplanes to PT; same CAD camera and scale](views/c36-underside.png)

**Use PT with this P2** (unchanged from C36). Earlier aft bodies already include the tailplanes. The wing joint
meets the white fairing. The exposed wing strut remains **13.38 mm**. Each main truck prints captive on its pin;
there is **no wire** to fit. The trucks tilt as units; individual wheels do not spin. The nose is fixed.

The short upper deck follows Boeing's D6-58326 and photographs of the 747-121(A/SF). The
[main-deck windows](views/c31c-windows.png) follow the passenger configuration: 72 left, 81 right
and five door panes on each side. All 163 are flush in CAD, with no separate glazing.
The left gap is for the cargo door. The four-colour model carries no titles, registration or logo. The fin has four stripes over a ring arc.
At 441.6 × 372.8 × 120.8 mm the body exceeds the P2S bed diagonal. The two fore pieces
share one glued key into the aft body. The [Blender file](Boeing747.blend) opens on the
[15° stand](views/c37-stand.png) with a separate [Table scene](views/c37-table.png).

## Plates and proof jobs

Open [Boeing747.gcode.3mf](Boeing747.gcode.3mf) on a **Bambu Lab P2S, 0.4 mm nozzle, textured PEI, PLA Basic**.
Send one plate at a time. Keep the supplied orientation, scale, supports and AMS mapping. Do not re-slice.
The file holds the sliced plates only, without the models, so Bambu Studio opens it in **Preview** and prints
the checked G-code as is. Look for **twelve plates**, **PG: 991 layers**, **P1L: 149 layers**,
**P1U: 144 layers** and **PT: 423 layers**. If Studio offers to slice or shows an older kit, stop.
Use the job labels: **P2 is plate 3**, **P4 is plate 7**. The plate numbers are not the proof order.

| Item | What prints | Layers and recipe | Time | Filament | Changes (J-7 / seeded) | Cap (time / g / changes) | Status | SHA-256 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| P1L | Plate 1: white fore belly, tenons and lower key | Belly up, 149 layers, local supports only, no tower | 2:01:43 | 53.37 g | 0 / 0 | 3:00 / 65 / 0 | NOT PASS | `88bc45327f6999f8ea3532a897f6b088451dfdb4df1761b52a900e4c5155d3a1` |
| P1U | Plate 2: upper fore body and upper key | Crown up, 0.20 mm first, 3 × 0.08, then 0.24; four colours, tower, no supports | 5:11:25 | 157.90 g | 108 / 109 | 5:15 / 162 / 110 | NOT PASS | `279604ed1fe7207fd1a0b1222a70df7b5c6c87772208c21f9dd7f4fa04ce38a9` |
| P2 | Plate 3: aft fuselage, fin and integral tail ribs | Two-layer raft, trees, terraced S1 and curved S2; 0.24 mm to Z45.14, then 0.28 mm; prime tower | 18:14:08 | 342.97 g | 585 / 586 | 20:30 / 365 / 592 | NOT PASS | `829b8f40d51ca7d142dbd474ad7c2b50ad3f4ccfafb196155d1fe6565a9e8d99` |
| PW-R | Plate 4: right wing, **reprint-only** | Root down, 0.16 mm after 0.20 first; 10 mm brim, trees at four tab starts, lamp tower | 2:32:46 | 43.70 g | 24 / 25 | 3:00 / 45 / 40 | NOT PASS | `54d7ebc98917d175456f893e7f0f13ada6fa4613f97bc82f85b85415c5b6af69` |
| PW-L | Plate 5: left wing, **reprint-only** | Root down, 0.16 mm after 0.20 first; 10 mm brim, trees at four tab starts, lamp tower | 2:33:23 | 43.74 g | 24 / 25 | 3:00 / 45 / 40 | NOT PASS | `4b18f05d63dfb26b0799df5b8e8477cabe71af7e44ab495664ee40ebe4be9e00` |
| PE | Plate 6: four engines with integral pylons | 0.24 mm after 0.20 first; 2 mm brims, no raft or supports, prime tower | 3:35:26 | 63.56 g | 102 / 103 | 4:58:29 / 99.14 / 105 | NOT PASS | `bea06dabb028c1b9f8245f40b04510609a698031426f6fe3f6faab344c1337ef` |
| P4 | Plate 7: stand, upright | 0.24 mm after 0.20 first; no support; mono white | 1:40:59 | 69.78 g | 0 / 0 | 2:00 / 85 / 0 | NOT PASS | `3a3e9b377ea04fc2142629df38b1ba9a803dc5a6b40b3af859728ada499daa46` |
| P5 | Plate 8: four captive main units and fixed nose | 0.16 mm after 0.20 first; modelled stock under mains, support under nose, slots 1 and 4, prime tower | 2:04:34 | 28.75 g | 44 / 45 | 2:30 / 36 / 55 | NOT PASS | `c706863d455030363956886fcc3c1dbb0b78a66afa25fece613f29acbbbd2ae1` |
| PT | Plate 9: both tailplanes, **reprint-only** | Root down, 0.16 mm after 0.20 first; 8 mm outer brim, zero gap, 3 walls, 15% infill, no supports | 0:55:13 | 13.90 g | 0 / 0 | 1:00 / 15 / 0 | NOT PASS | `b4fa2410457ef89ce8cfd687d79c4d175db9a9bca8cd03003513957fadf63b65` |
| PJ-T32 | Plate 10: four captive main units, no nose | 0.16 mm after 0.20 first; mono white, modelled stock, no tower | 0:40:02 | 3.51 g | 0 / 0 | 1:15 / 15 / 0 | NOT PASS | `1cfe48bf9a4e80dcac54c48864d7a655aeccf24c992c327c77bb6467d47f4047` |
| PJ-S31 | Plate 11: fore key and aft sleeve samples | 0.24 mm after 0.20 first; two-layer raft, tree supports, solid keys; mono white | 0:51:05 | 25.62 g | 0 / 0 | 1:15 / 30 / 0 | NOT PASS | `fa3da13b2fb490f016b0ed53888593067ea8436f0fc78e32c8fc343c9e7c944c` |
| PG | Plate 12: both wings and both tails, **print first** | Roots down, 0.20 mm then 0.16, 3 walls, 15% infill, wing tab trees, one lamp tower, 10 s minimum | 5:16:57 | 90.83 g | 24 / 25 | 6:01:22 / 101.34 / 26 | NOT PASS | `3c84221158d527bedcb1d4c343da74a20ca1c523b39ace1ff6ddfef90d2d8f36` |
| Kit | Aircraft and stand | Plates 1–3, 6–8 and 12 | 38:05:12 | 807.16 g | 863 / 868 | 42:06:29 / 881.40 / 924 | NOT PASS | `d3c4094cda9cc4ff413fead8ee1730fb8b9f9ecc00c93f63ec69c4181ba9e5ad` |
| Print set | Kit plus PJ-T32 and PJ-S31 | Adds plates 10 and 11 | 39:36:19 | 836.29 g | 863 / 868 | 43:30 / 930 / 1050 | NOT PASS | `d3c4094cda9cc4ff413fead8ee1730fb8b9f9ecc00c93f63ec69c4181ba9e5ad` |
| All twelve | Inventory only, not a print order | Includes reprints 4, 5 and 9 | 45:37:41 | 937.63 g | 911 / 918 | Information only | NOT PASS | `d3c4094cda9cc4ff413fead8ee1730fb8b9f9ecc00c93f63ec69c4181ba9e5ad` |

- Plate hashes cover the individual G-code streams. The three totals give the **whole archive** SHA-256.
  Plates 1–11 are byte-identical to [C37](https://github.com/vasilyevstan/3d-design/tree/6831266/Boeing747).
  Times include startup; grams sum the per-slot header values, including purge, stock and supports.
- J-7 counts actual slot changes (`M620 S0A` through `M620 S3A`) after machine startup and before
  end code, starting with the last startup load. Seeded adds the first load on each multicolour plate.
  The caps use seeded counts. **P1L + P1U: 7:13:08 / 211.27 g / 109 seeded**, cap 10:30 / 275 g / 140.
- **PG only: `slow_down_layer_time` is 10 s.** On the separate plates the wing outer walls slow
  to about 68/48/32 mm/s toward the tips. Two wings share the cooling time, so even 8 s
  let the tips print too fast. At 10 s the fastest matched wing wall above the tails was
  1.000× its separate-plate speed. The shorter sections and tails can still print faster.
- **Tail brim check (G-BRIM′).** Each tail must touch at least 99.40% of its root perimeter
  and lose at most 0.010 percentage points against plate 9 by the same method. Both gaps
  must be zero, first-layer part paths identical and brim extrusion within ±0.5%.
  Reordering one corner changed left-tail contact by 0.0019 percentage points (2 µm),
  enough to cross the old rounded 99.45% cutoff. This measures paths, not adhesion on the bed.
- **P1L:** 0.20 mm first layer, then 68 × 0.08, 2 × 0.18, 36 × 0.20 and 42 × 0.080233 mm.
  Top thickness setting 0.88 mm, ironing off. Manual supports only under the tenons and
  Zone 2, two interface layers at zero spacing, 0.20 mm nominal top gap. Neither fore
  piece has a raft or brim. Both have 0.10 mm first-layer edge compensation.
- **P2:** Two interface layers, zero spacing, 0.35 mm side clearance. The white S1 and S2
  strips give 0.24 mm nominal air along the two measured paths. Native support touches
  0.00 mm of the 24.28 mm S2 path at zero gap. Neither measured path has a wholly
  unsupported interval, but the air gap does not prove fusion. At the S1 terrace edges
  there is local contact outside the measured path. Check for scars when removing both strips.
- **[PE engine plate](views/c35-pe.png):** `raft_layers 0, enable_support 0, raft_first_layer_expansion −1 (inactive, inherited); C34 engine recipe unchanged.`
  The engines retain the C34 relative layout; PE translates all four +2.50 mm in bed Y.

| AMS slot | Filament | Where it goes |
| --- | --- | --- |
| 1 | Porcelain / warm white `#F3F1E9` | Body, belly, fairings, wing lights, cheatline, fin, cowls, legs, hubs, stand and two sample jobs |
| 2 | Dark green `#267156` | Lower fuselage band, fin stripes |
| 3 | Alloy / light grey `#A6ACB0` | Windscreen, main-deck panes, wings, tailplanes, inlet lips, spinners and cores |
| 4 | Blue black / Charcoal `#243542` | Upper band, visor, upper-deck lights, fin stripes, APU nozzle, fans, tyres and brake packs |

**Print orientations.** On PJ-T32 and P5 the four mains stand upright on their tyres. Viewed from the front
of the bed, the mains run **left body, left wing, right body, right wing**. P5 adds the upright nose to their
left. Keep them labelled as you lift them off; the sides are the pilot's left and right facing the nose.

## Clean the parts

1. **PW-R and PW-L.** Let the plate cool and support the wing near the root as you release it.
   Remove any attached brim without rounding the bevel or the pocket mouth. If the brim was detached,
   record it rather than treating it as proof of stability.
   Clip the small support branches away from the four trailing-edge tabs. **Keep all four tabs.**
   Check the gear socket, pylon seats and tenon pocket for residue. Stop if a strand hangs below
   the outer pylon land or a tab is fused. There are no tongue blocks or seat pads to pull out.
2. **PT.** Facing the front edge of the bed, the aircraft's right tailplane is on your left.
   Label the pair before lifting. Cut away the cooled brims in short sections. Trim the lip
   on the hidden root face only; keep the bevel and both ends of each groove intact.
3. **P1L and P1U.** Remove support only from under the two wing tenons and the adjoining
   fairing creases on P1L. File residue flush, not into the 3 mm tenons. Check both halves
   of the key, the gear sockets, stand opening and the pocket above it. Leave both broad
   bed faces flat. Neither part has a raft. P1U has no support to remove.
4. **PE.** Trim the 2 mm engine brims flush at the inlet rims. Keep the pylons on their engines.
5. **PJ-T32 and P5. Lift each modelled stock block away** from the cooled main unit. Flex the plate to release the unit,
   hold the tyres and cheeks, and pull the single white block straight down, away from the eye.
   The design leaves a 0.16 mm air gap. Inspect against a light. Do not pry, drill or glue the bearing.
   Stop on a trapped strip, fusion, binding, whitening or a crack. Remove the separate slicer support
   under the fixed nose oleo on P5.
6. **P2.** Clip the trees and break down the white columns from the raft end.
   Peel the stepped aft-belly strip (S1, X303–317) and curved tailcone strip (S2) away
   in small sections. Stop if either pulls at the skin. Leave the two **grey ribs** on
   the tail collars intact.
7. **PJ-S31.** Remove the raft and trees. Feel along the underside of the sample key's tip
   and scrape any droop flat before fitting. This sample tests the aft socket fit, not
   alignment of the two fore parts.
8. **P4 (plate 7).** No support. Check the stand peg is clean.

## Assembly

**Fore joint · Proof order: P1L → P1U → dry-fit.** Complete the checks for each joint
before gluing it. **Two glue operations, not one.**
The fore split runs along the bottom of the green band, at Z27.16. The two projecting
pieces together form the [centred J1 key](views/c31b-seam-key.png), flat on top (12 mm)
and pointed underneath. Its 18 mm engagement locates the body in P2. No loose pins.

![Fore seam and separated halves; front at left](views/c37-seam.png)

1. **Dry-fit P1U and P1L into P2 with both male pieces seated.** Meet the flat faces.
   Butt P1L against P2 at X263.88; the lower key's 45° sides sit in the V-groove.
   Insert the stand peg and tape across the seam at X40 and X250. Check the aft butt for
   a gap. Repeat three times (≤ 10 N; gap and step ≤ 0.15 mm). Never force the key.
2. **Run a fingernail across the seam on both cheeks at X≈10, 40, 130, 185, 250 and 263 mm,
   and along the nose curve.** Measure X from the assembled nose tip. Any catch means
   re-seat. Aim for no perceptible step: ≤ 0.10 mm at X40 and X250, ≤ 0.15 mm along the
   whole seam. Two checks alone can miss a sideways shift at the nose.
3. **Glue the fore faces only.** Separate the parts. Use medium CA or 5-minute epoxy,
   leaving a **2 mm dry band inside the skin** and **2 mm around the stand socket, opening,
   pocket and tapered relief**. At this stage put **no glue aft of X258.88 or on the male key**.
   Reassemble in P2 as a dry jig. Repeat the peg and fingernail checks, tape and hold
   for 60 s with CA. Keep P2 and the peg unglued. Allow a full cure (24 h for CA;
   follow the adhesive instructions for epoxy).
4. **Only then glue J1.** Pull the fore assembly out of P2. Glue both transverse seam
   faces and the male key, bonding its two pieces together. Seat again and hold with
   tape or bands nose-to-tail. Allow the second joint to cure fully (24 h for CA).
   **Only after full cure**, lift by the crown off the stand. Stop if the joint opens or creaks.
5. **Wings and engines.** With the body upright, align the [root pocket](views/c35-root-joint.png)
   with the 18 × 3 mm body tenon. Slide each wing **down and inboard at 45°** toward the fuselage.
   Do not push horizontally or twist. Dry-fit first: the faces should seat flush on either side
   of the intentional 0.35 mm V-line (≤ 10 N by hand; gap and step each ≤ 0.15 mm outside the bevel).
   Photograph the fit and check the tip angles from the front. Glue the mating face
   and tenon on the fore body only. Fit each engine's pylon key straight up into its slot without forcing it.
6. **Tailplanes on a ribbed P2 only.** Skip this step on C35 P2. Match each PT root to its P2 collar with the elevator line aft.
   **Slide the groove onto the rib** straight toward the sloping face. The ends are closed:
   do not slide along the rib. Dry-fit both sides without force. Check the tips from behind;
   the bevels should leave a narrow, even 0.30 mm V-line. Remove, apply a thin film of glue
   to the mating faces and seat again. Hold both sides aligned as the glue cures. No loose key.
7. **Gear.** Dry-fit all five upright units in their keyed sockets. The two longer mains go under the wings,
   the shorter pair under the body. Check all 18 tyre flats on glass or stone and repeat T-Q below.
   Fit each leg with a small dot of gel CA **at the socket only**. Keep the pin, eye and truck free.
   No wire, hinge assembly or adhesive at the joint.
8. **Stand.** Lower the aircraft along the peg at 15° until the belly seats. Do not glue it.
   The 5.0 × 4.0 mm peg fits a 5.4 × 4.4 mm socket, leaving 0.20 mm per side.
   Calculated rock is 1.46°. To remove, lift along the peg.

Lift roughly level (within ±5° pitch and ±3° roll) or straight off the stand. Set down within 5° of level
and allow the trucks to slide and settle. Wider handling angles require separate filmed releases.

![C35 root joint: body tenon above, wing pocket below](views/c35-root-joint.png)

![Tail joint: collar rib, matching root groove and seated tailplane](views/c36-tail-joint.png)

## Gear

- Each main truck and its pin print as one moving body inside the leg's closed eye.
  Nominal CAD dimensions are a Ø1.48 mm pin and Ø2.16 mm bore. The smallest gap in the sliced paths is **0.202902 mm**.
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
- The [C33 balance estimate](data/cg.json) is historical, not a C37 mass measurement.
  The [C37 stand check](data/c37-gates.json) gives 3.21251 mm swept clearance and
  a 1.05748 mm minimum extraction bound. The peg clears the upper pocket by 0.41506 mm.
  The projected bearing area at 0.20 mm closure is 9.16 mm², not a load test.

## Owner proof sheet

**After PG and P1L pass inspection, print PJ-T32 (plate 10).** Use white PLA Basic in slot 1.
Clean all four units as above. Check each hand and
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
| PJ-S31 | After PJ-T32, print plate 11 and check the seam key as below. | Three seats ≤ 10 N, gap and step ≤ 0.15 mm at eight sites. Upside down must not enter. | NOT PASS |
| T6-N | P5 nose axle: 1.0 N lateral for 10 s. | No crack; returns within 0.20 mm. | NOT PASS |
| T-Q / R7-K | Repeat release and load checks on P5, then dry-fit all five units. Check each nose tyre and gently push a wingtip. | A 0.05 mm feeler cannot pass under either nose tyre. Tip dips ≤ 4.0 mm and returns level unaided. Trucks level within 0.5°. | NOT PASS |

- **PJ-S31.** Before the 3 dry seats, check the male bottom flat: a continuous strip 0.8–0.95 wide;
  no loop hangs > 0.3 below the flat; nothing outside ±0.55 of the key centreline. Trim any strand
  that breaks these with a blade. Stop if it catches at the mouth top; never force the key.
- **T-L/T-L2.** Check level return and body trucks at 25 ± 2° to the ground on the stand.
  Do not shim the nose or install a binding unit. Record any failure before adjusting a seat.
- **K-6 (PW-R and PW-L).** Photograph both pylon seats and the gear socket on each wing before
  gluing. Include a low front view. Stop if a strand crosses a slot, the pylon will not seat flat
  or a leg binds. The outer slot has a small bevel by design. Do not enlarge the slot.

## Known deviations and likeness residuals

| Residual | Measured condition | Limit or control |
| --- | --- | --- |
| R-C32-CAD | At exact CAD level the body pin is 0.34625 mm off-centre against 0.34 mm radial clearance: **0.001862 mm³ per body truck** (0.001861720 unrounded). | A further +0.05 mm gives 0.046029 mm³. Deposited-contact Table overlap 0, host insertion 0.000000 mm³, stance 0/32 failures. |
| R-C33-FILLET | A shallow 0.39–0.78 mm concavity remains at x 141.5–148, 21.2–23 mm off centre. | The p.28 lower profile differs by 0.336 mm RMS. The exposed strut is 13.384 mm and the wing/body ratio is 2.13. |
| P1L keel | 14,679/14,680 sampled columns reach 0.80 mm of solid skin. At X142, Y0 one measures 0.7221 mm. | Check with raking light. Fine layers cover 81.255% of the shallow dome by area, not all of it. |
| P1U | Eight legacy door spans shorten. The longest unsupported nose span through bed Z1.00 is now 2.761 mm at Z0.92. | Check the lip just above the seam on the print. |
| P2 remaining spans | Existing unsupported spans remain at Z9.62 (34.26 mm), Z15.14 (28.63 mm) and Z22.82 (22.75 mm). | Inspect the actual underside. If it has the old keel defect, the next option is a flat split at Z27.16 to X333, not included here. |
| Fore seam and J1 | First-layer inset 0.1043–0.1048 mm on the two cut faces. J1: 1,128/1,128 sides including 1,104/1,104 reference checks, 0.1046–0.1212 mm away from the relieved first courses. | Roll 20°–340° blocked by ≥ 1.198 mm. Check both halves together in P2, not just the sample. |
| Outboard pylon slots | One weak layer on PW-R and two on PW-L. Longest weak span 8.055 mm. | The printed paths leave calculated clearance, not a guarantee against droop. Check K-6. |
| FG1, inherited 0.60 mm stock | Historical hinge probe 0.598 mm from 0.002 mm ray-origin bias; CAD floor 0.600 mm. | The outer wing retains the original panel surface. |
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
are 1.87 / 1.78 mm.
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

`Boeing747.blend` opens in **Stand**. Select **Table** for the level pose. `stl/` contains
installed parts and modifiers, not the plate layouts. The [90 STL hashes](data/sha256.json)
are all unchanged from C37, including the three modifiers. Preserve the meshes byte for byte. See `c37` for the fore
split, `c36` for the tail joint, `c35` for the wing joint and `c32_gear` for poses in
[geometry](data/geometry.json).

**Verify the installed kit:** Use a Python environment with the dependencies listed below and fetch history
containing `6831266`. From the repository root run `<path-to-venv>/bin/python -B Boeing747/scripts/c38docs.py`.
See the [print manifest](data/pack_manifest.json),
[C38 file hashes](data/c38-manifest.json), [plate ledger](data/c38-ledger.json),
[measurements and controls](data/c38-gates.json) and [review](REVIEW.md).

**C38 print-only replay.** No geometry build. `c38grey.py` records the translations and the
Studio recipe. For exact replay place the C37 archive at `ROOT/6831266.3mf` and restore
the external PG fallback `input.3mf`, `recipe.json`, `cost.json` and `sliced.3mf` in a
fresh `ROOT/build/run3` (`OUT`). Do not re-slice. From `Boeing747/scripts/` run
`python c38gates.py OUT`, `python c38kit.py OUT` (calls `gcode_only.py`),
`python c38gates.py OUT --packed` and `python c38view.py OUT`. Only use
`python c38kit.py OUT --install` in a disposable C37 checkout with the C38 scripts.

**Historical C37 engineering replay, not printing instructions.** Use fresh output directories outside the
repository. Use a separate [C36 checkout](https://github.com/vasilyevstan/3d-design/tree/e847d32/Boeing747)
with the current `Boeing747/scripts/` copied over it. The post-loft and comparison scripts read
the old STLs, layout, G-code and data relative to that directory. Keep `Margaret/scripts/` alongside.
The reference tools were Python 3.14 for geometry and paths, NumPy, SciPy, trimesh, manifold3d, Shapely, rtree, Pillow for sheets,
Blender 5.2.3 LTS and Bambu Studio 02.09.01.70 with P2S presets.

1. **Geometry.** From `Boeing747/scripts/`, export `C37_PYTHON` pointing to the geometry
   Python, and use an absolute path for `BUILD`. Create an empty `BUILD/run1`. Run Blender
   with `-b --factory-startup --python-exit-code 1 -P build.py -- BUILD/run1 --c37`.
   `c37split.py` cuts the archived solids, not a new loft. Check `sha256.json` against the
   installed hashes. Copy `stl/`, `geometry.json` and `sha256.json` to a fresh `BUILD/run4`.
   Repeat the Blender command with `assembly.py -- BUILD/run4 --c37`.
2. **Slice inputs.** `c37slice.py` records the P1L settings, triangle painting and profile
   guard. The source was `BUILD/c33-project.3mf` from `af2a5e5`, SHA-256
   `cfea2a735cc6c0ff878bcfe93e23f0f4c31b3f0697bde3de0ec18eb86f747af4`.
   The final jobs use F-G5 for P1L and F-N1 for P1U. **Exact replay needs external fixtures, not a new slice.**
   Restore `input.3mf`, `sliced.3mf`, `recipe.json` and `cost.json` in `run4/P1L/fallback`
   and `run4/P1U/fallback`. For the controls also restore `run1/P1L/{primary,fallback}`,
   `run2/P1L/primary`, `run3/P1U/primary`, `run4/P1U/primary` and the rejected `run3/Boeing747.gcode.3mf`
   under `BUILD`. These trial projects are not part of the print file.
3. **Checks.** Run `python c37gates.py BUILD/run4 fit fallback`, replacing the last two
   arguments in turn with `recipes fallback`, `tenons fallback`, `backing P1`, `backing P1L fallback`,
   `backing P1U fallback`, `key legacy` and `key fallback`. Each command appends to the same evidence file.
   Run `python c37gates.py BUILD/run4 inherited` for the report-only C36 inventory.
4. **Display and pack.** Run `c32blend.py` in background Blender with `-- BUILD/run4`.
   Reopen `BUILD/run4/Boeing747.blend` headlessly with that script and `-- BUILD/run4 --verify`.
   `python c37kit.py BUILD/run4` calls `gcode_only.py`. Run `python paths.py BUILD/run4 --c37`,
   then repeat with `--suppress-features` (must fail on the missing coloured paths). Reopen
   the blend in background with `present.py -- BUILD/run4 --c37`, then run
   `python figures.py BUILD/run4 --c37`. Use `python c37kit.py BUILD/run4 --install` only
   in the disposable C36 checkout: this replaces the old parts and print file there.

Coordinates are millimetres: x aft from the radome, +y starboard, +z up.
