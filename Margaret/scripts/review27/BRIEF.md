# Margaret rev 27 (v7u -> v7v) - round 1 brief

Model: 200 mm PLA free-sailing yacht, Bambu P2S 0.4 nozzle, 0.16 mm layers. Generator `files/build_v7.py`,
plates `files/plate_v7.py`, checks `files/check_v7.py`. Current state v7u (rev 26). All-up 63.9 g, 59 lead balls (9.4 g),
GM 13.2 mm, self-rights to 123 deg. Coordinates: x forward, y port, z up, mm, waterline z 0, hull seam z 2.5.

## User requests (verbatim)
1. "can we think of the wind directors on top of the mast? I also wonder how the head sail will connect nicely to the mast on the top"
2. "we need to have 4 colors max in the model, so replace the dark dark blue with black, the stand is white"
3. "from experience it is very hard to align and glue together the bottom and the upper part of the boat, does not align
   correctly even if I put pieces of filament into the holes and apply glue on whole surface, there should be some guides
   that allow the bottom and the upper part to come together only in a single setting"
4. "if you change the thickness of walls - do not change the overall dimensions" (outer skin must stay bit-identical)

Also answered (no change): the mast already stops in a blind socket floor 5.8 mm below the seam in the lower half
(drop test `review27/mast_drop.py`: glued hull stops at dz -0.3 on the socket floor from every start height; upper half
alone stops at dz -0.5 on the chainplate pocket floors).

## T1 Seam registration (the main item)
Facts:
- Seam at z 2.5. Seam land 1.7 mm wide (wall thickened inward over z 1.3..3.7). Four lug holes D2.15 x 3.5 deep per half
  at x +52 and -46 (assembled, final coords ~ x 50.5 / -50.7), y +-15.8 / +-23.4, meant for 2 mm rod; the user used
  1.75 filament (0.2 mm play/side) and the halves did not line up.
- BOTH halves print seam-face DOWN (lower half keel-up, upper half deck-up). So nothing may protrude from either seam
  face (it would lift the part off the bed / need support / ruin the boot-stripe edge).
- Seam-face map of both halves: `review27/seam_map.png` (lower at z 2.45, upper at 2.55, upper at 5.0). Inside the wall
  there are only: 4 lug bosses, the D mast tube at x~23, the rudder tube at x~-78 (both on the centreline). The cavity
  ends at a flat wall at x~79.5 (bow solid ahead of it); aft the inner contour rounds off at x~-97.
- The hull flares: outer half-breadth grows ~0.4 mm per mm of height at midships (0.65 at x 60, steep at the stern
  quarter), so a vertical feature going 2 mm down into the lower half eats skin quickly.

Proposal A (preferred): a separate printed SEAM KEY RING.
- One closed vertical band, 0.84 mm thick (2 lines), ~3.3 mm tall, following the inside of the hull at the seam,
  printed standing on its edge (pure 2D extrusion, minutes, white, on plate 1 or 4).
- Both halves get a vertical socket wall for it: 1.5 mm deep into the lower half, 2.0 mm into the upper, ring
  clearance 0.10/side, 0.3 mm lead-in chamfers on both socket mouths (elephant foot) and both ring edges.
  The socket wall is placed so the lower skin is >= 0.95 mm at the socket bottom (z 1.0); where the inner wall is
  further out (upper half topsides) it is filled inward. Outer skin untouched (user item 4).
- Ends: closed with transverse segments at x ~ +77 (inside the flat cavity end) and x ~ -73 (forward of the rudder
  tube, which stays sealed), each backed by a thin transverse rib in both halves so the ring locates fore-and-aft.
- The ring outline is pointed forward and blunt aft, so it fits one way only; it is symmetric top/bottom, so it cannot
  be inserted "upside down" wrongly. Drop it into the lower half, press the upper on: one position. It also pulls a
  slightly warped/shrunk half back to the common outline along the whole length (4 pins only fix 4 points).
- Glue: epoxy on the land and on the ring faces; the ring doubles the bonded area and backs the watertight seam.
- Remove the 4 lugs/bosses and their support blockers. Seam land at z 2.5 becomes 1.54..2.3 mm (was 1.7).
- Estimate: +1.2 g net PLA (fill +0.26, cut -0.24, ring 0.98 cm3) -> ~8 fewer lead balls, GM ~-0.6 mm.
Alternatives considered:
- B: precise printed square keys in the 4 bosses (still 4 loose pieces, only 4 points, small-hole accuracy).
- C: integral lip on one half (print on the lip with the outer land as a 0.8-1 mm overhang -> boot-stripe edge quality,
  bed contact only on a 0.9 mm ring for a 7 h, 76 g print).
- D: use the mast and the rudder stock as a jig through both halves (0.25 / 0.15 mm slop, glue risk in the bores).
Questions: ring vs alternatives; depths 1.5/2.0 vs 2/2; clearance 0.10 vs 0.15/side; ring height/thickness; colour;
end closures; anything that breaks printing (both halves still seam-down, the socket is a groove open to the bed;
the socket bottom in the lower half needs a 45 deg chamfer back to the original wall so it is not a ceiling).

## T2 Wind indicator (Windex) at the masthead
Facts: masthead cap top z 240.6; two D-pins (r 0.7, flat on the aft face x = mast aft face): tall port pin y +0.8 to
z 248.6 carries the furler head eye (eye block z 242.0..244.4); short starboard pin y -1.6 to z 245.6 carries the display
main's head board. 4.2 mm of bare tall pin shows above the furler eye; nothing stops the eye lifting.
The mast is 251.6 mm long on a 256 bed (prints on its aft face), so nothing can be added to the mast top itself.
Renders: `review27/now/now.png`, `review27/now/wide.png`.
Proposal: separate black Windex (plate 5, 3 copies) that drops onto the TALL pin and spins on it:
- hub with a blind vertical bore D1.7 (pin 1.4), bottoming on the pin tip, hub hanging z ~245.1..249.4, i.e. 0.7 mm above
  the furler eye block and above the main pin top (245.6) - no contact with either while it spins.
- hub OD <= 2.8 so it clears the main pin (2.4 mm away in y); a horizontal arrow ~14 mm long, a vertical tail vane
  ~5 x 4 mm, two short angled reference tabs (the real Windex "V"), 0.84 mm walls; prints upside down (arrow + tabs on
  the bed, hub and vane standing, bore open at the top).
- ~0.05 g at 245 mm -> G up ~0.2 mm. It also hides the bare pin and is a cosmetic cap over the furler eye.
- Falls off only beyond ~90 deg heel; spares on the plate.

## T3 Head-sail (furler) connection at the masthead
Today: the furler's top is a blocky cranked arm with a square eye block over the tall pin (see renders). Proposal:
keep the proven interface (eye bore, z 242.0..244.4, pin) but restyle the head: a slim, rounded "top swivel + forestay
toggle" link from the foil top to a round eye ring (instead of a block) around the pin; the Windex hub then sits just
above it like the real masthead stack. No change to the mast or its pins (printed v7s+ masts stay compatible).

## T4 Four colours
Today 5 filaments: white, blue, navy (ink), teak, black (black only on the propeller plate 5).
Proposal: navy -> black everywhere (names, boot stripe band, windows, toe rail, wheels, shroud frame, rudder band,
furler drum, display-sail number/insignia, paper-sail PDF marks), stand -> white. AMS: 1 white, 2 blue, 3 black, 4 teak.
Renders use the same 4 colours.

## What to return
For each T1..T4: GO / GO-with-changes / NO-GO, concrete objections with numbers, and what you would change.
Keep it short; we iterate (challenge/defend).
