# Rev 24 plan — transport sled (after round 1: GPT / Opus / Grok)

Agreed by all: hull carries the weight on two saddles (x +40, x -60); bulb hangs free (no chock: a chock only loads the
fin joint — GPT; the sections rise fore and aft of both saddles, so the hull cannot slide fore-aft without lifting —
Opus); |y| < 8 open at both saddles (strut/prop ±4 -> 4 mm a side); one band (not four ears) placed clear of cleats,
wheels and chainplates; base-down print, no supports, <= 20-25 g.

Rig: 2/3 rejected forks on the sled (252 mm truss edge-loaded, 100 mm grip spacing, masthead whips); Opus wanted grips at
z 30/190 on 250 mm rails. My resolution — one part that carries everything without edge-loading the rig:

1. **Floor = ladder**: two rails 3 x 3 mm at |y| 37..40, 252 mm long (fits the 256 bed straight), six transverse ribs
   2.4 x 3 mm. The rig lies FLAT on the ribs exactly as it was printed (mast on its aft face, frame flat; 4.46 mm tall;
   furler on its flat face 3.5 mm; boom upright 2.6 mm) — no edge load, supported every ~45 mm.
   Lanes: mast + frame centred (±27), furler y +29..+35, boom y -29..-34. Shallow 1.0 mm grooves in the ribs locate the
   spar, furler and boom sideways; a heel block stops the mast heel lengthwise.
2. **Boat above the rig**: bulb bottom 3 mm above the top of the rig (rib top = boat z -63.0). The rig is caged by the
   hull: you lift the boat off first, then take the rig out.
3. **Four half-saddles** (2.4 mm plates in the y-z plane at x +40 and x -60): outer leg on the rail (|y| 36..40,
   clear of the 31.7 half-beam by >= 4 mm so the boat lowers straight in); top edge = hull section + 0.2 mm over
   |y| 8..24; underside a 45° line from the inner tip down to the leg (prints without supports, leaves the rig lanes open
   underneath: underside >= 20 mm above the rig).
4. **Band**: two mushroom hooks (Ø4 post, Ø7 head with a 45° undercut) on rail ears at x +8, y ±44. One ~90 mm (#33)
   rubber band or hair tie over the coachroof at x +8: clear of the spring cleats (x ≈ -6), chainplate blocks (x ≈ 22),
   wheels/cockpit (x < -50). ~1.25x stretch -> gentle 1-2 N.
5. **Prop/rudder**: remain >= 40 mm above the floor inside the footprint; README: carry the sled in a bag/box, rudder
   may be pulled out.
6. **Checks**: boat lowered vertically from +60 mm to seated in 0.5 mm steps: zero overlap with the sled; rig (Mast,
   Furler, Boom in print poses) vs sled and vs boat: zero overlap; fore/aft 1 mm shift of the seated boat must overlap
   (proves the cradle lock); mass sliced <= 20 g; bed fit; manifold.
