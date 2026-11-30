# Margaret rev 21 - round 1: add a simple, black, free-spinning propeller

User: "shall we add a propeller to the boat as well? it can be black, can be simple and rotating".
Context (unchanged): 200 mm PLA model of a 2001 Jeanneau Sun Odyssey 43 (1:66), Bambu P2S 0.4 nozzle, 4 AMS colours
(white, blue, navy "ink", teak), lower hull prints upside down (seam on the bed, bottom up), free-sails in light air,
sits on a swan-neck stand that grips the fin root; she comes off the stand by lifting 3 mm, sliding 27 mm FORWARD,
then lifting (fork head is x -38.5..+25, neck rises aft of the keel from x ~-60, stand top z -35 at x -60, -23 at
x -48, -15.3 at x -39). Coordinates: final mm, x forward, z up, waterline z ~0.8, hull bottom on the centreline
z -7.0 at x -60, -6.2 at x -64, -5.3 at x -68, -4.8 at x -70 (flat within 0.3 mm over |y| <= 5).
Rudder leading edge x -74.5 (z -6) .. -75.6 (z -15), stock ~x -77.8, spade, turns.

## Proposal
- Drive type: SHAFT drive with strut ahead of the rudder (a 2001 SO43 listing: Yanmar 4JH3E, shaft drive). A saildrive
  leg aft of the keel (x -30..-45) would hit the fork head/neck on the 27 mm forward slide.
- Prop: 3 blades, D 8.0 mm (17" scale is 6.5 mm; oversize for print), flat blades at 45 deg pitch angle, 0.6 mm
  thick, chord 3.6 with a rounded trailing tip; hub D 3.8 x 3.0 long, through bore D 2.1 (free on 1.75 filament).
  Printed hub-axis vertical, forward hub face and every blade's lower (straight) edge on the bed -> no supports.
- Position: hub x -67.6..-70.6, axis z -10.6 at the hub, shaft angle 10 deg (rising forward). Blade tip to hull
  >= 1.2 mm; spinner tip to rudder LE ~1.8 mm; rudder swing only moves its LE aft.
- Shaft/strut (blue, part of Lower_blue, solid, outside the shell so watertightness is unchanged): printed D 1.8
  shaft from where it leaves the hull (x ~-57) to a strut boss D 3.5 x 5.0 (x -62.2..-67.2); a 0.9 mm web joins
  shaft and boss to the hull along their length (needed to print: upside down they are at the top of the print with
  nothing under them; the web makes the shaft read like a faired shaft log + strut). Teardrop sections pointing at
  the hull (= down in print, 45 deg). Blind bore D 1.95 x 4.5 deep in the boss aft face (teardrop roof).
- Axle: cut 10.0 mm of the user's own 1.75 mm PLA filament (no rust), glue 4.5 mm into the boss bore.
  Prop slides on (0.4 mm end play to the boss), spinner cap (D 3.0 x 2.6 bullet, blind bore D 1.85 x 1.9) pressed on
  the axle tip with a paper strip as spacer, drop of CA inside the cap only; remove the paper.
- Colour/plate: new black filament 5, own plate 5 "propeller (black)": 2 props + 2 caps (spares); single colour, no
  purge. Plates 1-4 unchanged.
- Checks planned: manifold, tip/hull and cap/rudder clearance, stand lift-off audit with prop + cap added to the
  boat, re-slice all plates, mass (~0.1 g onboard, negligible trim).

## Please challenge (short): verdict accept / accept-with-changes / reject, then your top 3 concrete changes with
numbers. Especially: drive type, size/position, printability of the 0.6 mm 45-deg blades and of the horizontal
bore, retention/axle choice, the fairing web look, black plate vs navy ink, sailing drag/fouling, anything that
breaks stand removal or the rudder.
