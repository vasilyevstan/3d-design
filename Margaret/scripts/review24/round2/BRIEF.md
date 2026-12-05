# Rev 24 round 2: transport sled as built

Files in this folder: sled-1..4.png (seated with band / rig laid in / empty / port profile), sled.json (all audit
numbers), transport_sled.py (the generator).

Adopted from the plan challenge:
- Rig hold-down: two keeper rubber bands round the floor at boat x -87.4 and +60.6, in 4 x 1 mm notches under the
  rails, crossing all three lanes over a rib. Every spar is blocked in +-X and +-Y by pegs/ribs, verified by 1.6 mm X
  and 1.0 mm Y shifts that all collide.
- Pin guard: 2.4 mm end rib, 6 mm tall (3 mm above the support plane), 1.5 mm clear of the masthead pin tips. The sled is
  255.6 mm long; the heel end is flush with the last rib.
- Band: ears raised to boat z -4 at x +8 with an outward horn (45 deg underside, retaining lip). Routed path 120.0 mm,
  so a #33 band (89 mm lay-flat) stretches 1.35x.
- Added after the renders: 10 mm 45-degree fore/aft gussets along the rail at every saddle and ear leg, against parallelogram sway.

Numbers:
- Sliced in Bambu Studio (P2S, PLA, 3 walls, 15% infill): 20.15 g, 1 h 21 m 54 s.
- Mesh: 16.64 cm3, 0 non-manifold edges, 255.6 x 94 x 69.1 mm. About 182 mm2 of the downward area is the flat roof of
  the four saddle lightening windows, each a 20.5 mm bridge.
- Half-saddles: 2.0 mm thick at boat x +40 / -60. The top edge is the hull bottom minus 0.2 mm over |y| 8..24, taken as
  the minimum over the plate thickness plus 0.3 mm on each side.
- Lowering sweep from +60 mm to a 0.1 mm gap: no overlap with any boat part. 0.4 mm lower she sinks into Lower_blue, so
  she rests on the saddles.
- Fore/aft at a 0.05 mm gap: a 1 mm or 2 mm shift aft collides; 1 mm forward does not, 2 mm forward does. That gives
  about 1-2 mm of play forward.
- Rig vs sled: 0.0 mm3. Rig vs seated boat: 0.0 mm3. Gap from the bulb to the top of the rig: 2.89 mm.

Challenge only concrete failures with a number. GO / NO-GO, under 150 words.
