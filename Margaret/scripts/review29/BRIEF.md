# Rev 29 brief: print the hull in one piece (v7x)

## Owner's request
"can we think of printing the yacht body as one piece without the bottom and upper part? the keel, propeller and the rudder
can be attached later in assembly, we would need supports, but we will need them anyway"
(Earlier pain: "very hard to align and glue together the bottom and the upper part"; the v7v seam ring was the answer.
Also standing rules: 4 filaments max - white, blue, black, teak; do not change overall dimensions when changing walls; deck
must not be thin/fragile (rev 26 made it 1.12 mm); the strut was moved onto the blue hull in rev 25 because its position was
unclear; the mast must stop at a defined depth in the hull.)

## Today (v7w, Rev 28)
- Hull split at z 2.5 (top of the black boot stripe). Lower half (blue/white/black bands + strut) prints upside down on its
  seam face; upper half (white + teak + black inlays) prints deck-up on its seam face. Both halves use supports from the bed
  (internal supports are removed through the open seam). A 0.84 x 3.0 mm seam ring (plate 1) glues into a step socket in the
  lower half and locates the upper; a 0.95 mm glue land thickens the wall +-1.2 mm around the seam.
- Keel = Fin_cap (fin + bulb top, glued into a 18.2 x 3.4 mm FinSlot in the hull bottom) + Ballast_cup (lead, glued on).
  Rudder = separate, stock in a blind r1.25 bore. Mast = blind bore from the deck to z -3.3 (the stop).
- Slice (v7w): Hull_upper 27.99 g + Hull_lower 15.64 g + Seam_ring 1.09 g = 44.72 g on board. Plate 1 7h05, plate 2 (lower,
  keel, bulb, rudder) 2h40. On-board PLA 53.27 g, 55 lead balls, GM 12.7 mm, AVS 122 deg.

## Measured study (Bambu Studio CLI, P2S, same profile; hull alone, upright, tree supports from the bed only)
| variant | how the closed hull's deck is carried | hull on-board g | supports g | time | tool changes |
|---|---|---|---|---|---|
| A solid hull, slicer walls 3 / top 7 / lightning | slicer walls + object lightning | 52.27 | 11.4 | 9h01 | 166 |
| B solid hull + cavity modifier (0 walls/shells, lightning) | designed shell walls exact + lightning only in the cavity | 47.21 | 11.4 | 9h05 | 166 (after splitting the modifier by colour band; one white modifier gave 226) |
| B + gyroid 4% / grid, honeycomb, crosshatch 5% in the cavity | designed shell + full sparse infill | 52.1-55.6 | 11.4 | 9h05-9h13 | |
| C hollow shell, supports allowed on the model | trapped tree supports inside | 42.88 + ~19 g trapped support = ~62 | 30.4 | 11h49 | 166 |
| **B2 = B without the seam glue land** (bottom wall 1.2 runs to z 2.5) | as B | **46.24** | 11.4 | 9h04 | 166 |
| **B2s = B2 with the strut printed on** | as B | **46.34** | 9.9 | 8h56 | 166 |

Notes:
- Lightning density 5/10/25/50% in the modifier gives identical G-code (47.21 g): the lightning tree is driven by the overhang
  area it must carry, not by density.
- review29/lightning_plan_A_vs_B.png: plan view of lightning (red) above z 8 and the deck's first (bridge) layer (orange): the
  lightning network reaches the whole deck/roof/cockpit underside with 10-20 mm bridge spans between branches.
- review29/slice_sections.png: B2s side view (supports under the bottom and the open stern) and YZ sections at x -45, 0, 26, 60.
- review29/strut_on_bed.png: the strut boss is the lowest point of the boat (z -12.48) and prints straight from the bed; the
  keel flat is at -12.31 (x -14..22). Without a fix the hull's main contact patch would hang 0.17 mm above the bed.

## Proposed plan (v7x)
1. One-piece hull, printed deck-up on plate 1. The outer surface is unchanged (all dimensions unchanged). Removed: seam split,
   seam ring + its socket and fill, glue land, mast-mouth and rudder-bore seam chamfers. Designed walls unchanged: 0.85 topsides,
   1.2 underwater (now up to the boot stripe top, z 2.5), 1.12 deck/roof/soles, mast tube, keel box, rudder tube, chainplate and
   rail bosses, window backing.
2. The closed cavity is filled by the slicer with lightning infill through three modifier volumes (cavity cut at z 0.8, 1.7,
   2.5 so each band's infill is printed in that band's filament: blue / white / black / white), wall loops 0, shells 0.
3. Tree supports from the bed only (as the halves had normal supports), support blockers in the fin slot and rudder bore.
4. Prop strut stays printed on the blue hull; its boss bottom is flattened by 0.17 mm to the keel flat's level, so the keel
   flat and the boss both land on the bed (gate: both minima equal within 0.01).
5. Plate 2 = Fin_cap, Ballast_cup, Rudder only (blue). Plates 3-5 unchanged.
6. Mass/COM: the hull's G-code mass and centre of mass (new gcode_com.py: extruded mass x path midpoint per object, mapped back
   to model coordinates) replace the per-part STL estimate in stability and hydro (a solid STL's volume centroid is not the
   printed mass centre).
7. Checks: shell wall-thickness and fit checks run on solid parts minus the cavity; ring checks drop out; new gates: one hull
   object, cavity modifiers present and in their band's filament, no support inside the fin slot / rudder bore / mast bore,
   strut and keel flat on the bed, outer surface identical to v7w (Hausdorff 0 on the hull skin).
8. Docs: README (plates, assembly: no seam gluing, upgrade note), REVIEW Step 29; keep v7w two-piece files via git tag.

Expected: hull 46.3 g vs 44.72 (+1.6 g PLA, about -10 lead balls); no seam to align or glue; no ring; time about the same.

## Please challenge
- Is lightning under a designed shell the right way to carry the deck in a closed hull? Any failure mode (bridge sag, the deck's
  first layer, lightning roots on the curved bottom shell, Bambu modifier quirks)?
- Is the bottom finish on tree supports acceptable vs the old upside-down lower half? Settings to improve it?
- Strut on the bed (removal, first layer) vs a keyed glue-in strut?
- Anything in the plan that is unnecessary, or missing (stand, sled, renders, gates)?
Answer GO / FIX with exact numbers.
