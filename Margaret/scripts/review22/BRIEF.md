# Margaret rev 22 — print the propeller as one piece? (round 1)

Owner: "do you think we can print the propeller as one piece?"

## Today (v7q, rev 21)
Plate 5, black PLA, Bambu P2S 0.4 nozzle, 0.16 mm layers (first 0.2):
- Prop_strut: glue-on shaft strut printed saddle-down (34.7 mm2 on the bed, 6.7 mm tall); boss D4.0 with a blind
  D2.0 x 4.8 horizontal teardrop bore (prints tight; README says ream 1.8).
- Propeller: D8.0, 3 helicoidal blades (pitch 21, 0.9 mm horizontal width, 2.6 mm tall at the root), hub D4.0 x 3.0,
  D2.2 bore; printed forward-face down. Prop_cap: domed spinner D3.8 x 3.0, D1.85 x 2.2 bore.
- Assembly: 10 mm of 1.75 filament epoxied 4.8 into the strut, prop slid on, 0.4 mm paper spacer, spinner epoxied on.
  Five pieces + glue + spacer. Clearances: tips-hull 1.36, spinner-rudder 1.47 (the closest part to the rudder).

## Proposal A (recommended): propeller + captive axle as ONE print-in-place piece; strut unchanged
Printed with the hub's AFT face on the bed (blades' aft edges on the bed, blades moved to be flush with the aft face).
Two shells in one STL:
- Rotor: hub D4.0 x 3.0 + blades. Bore D1.4 (pin D1.0, radial gap 0.2). At the aft face a counterbore D2.8 with a
  45-degree conical roof.
- Stator: a head on the bed inside the counterbore (D2.3, 0.15 mm 45-degree bottom chamfer so the first-layer gap is
  >= 0.4), its top a 45-degree cone to the D1.0 pin (normal gap to the rotor's roof cone 0.25 mm = 0.35 horizontal
  at every layer); pin D1.0 up through the hub; 0.1 mm above the hub face it widens at 45 degrees to a D1.7 stub
  4.5 mm long that is epoxied into the existing strut bore (the strut is unchanged; owners keep their print).
  The stub's cone (D1.7 vs hub bore D1.4) holds the prop on before gluing; the strut boss face holds it after.
- Every layer has a horizontal gap >= 0.2 between rotor and stator; no flat overhang over a gap (all 45-degree cones).
- Result: two pieces (strut + prop unit), one glue joint, no filament, no cap, no spacer; spins off the plate.
- Cost: no domed spinner (flat hub end with a visible "nut" = the head); bearing length ~1.8 mm with 0.2 radial
  play -> the prop can rock ~+-6 deg if poked; the stator (head + pin + stub, ~7.7 mm tall) stands on ~3 mm2.
- Plate 5: strut + two prop units (spare in case one fuses).

## Proposal B (not recommended): strut + prop + pin all one print-in-place piece
Axis vertical, aft face down; the 16 mm strut (web + 2.4 mm saddle pad) would stand on the D1.0 pin's head
(~3 mm2) and need a breakaway leg under the pad; the saddle-down orientation is impossible (blades would need support
inside the moving gaps).

## Questions
1. Is A the right reading of "one piece", and is it printable on a P2S at this size (hub D4)? Right gaps
   (radial 0.2 at the pin, 0.25 normal on cones, first-layer gap 0.4)? Fusing risk?
2. Retention, wobble, the stator's tiny footprint, anything that makes B worth it?
3. Keep the old 3-part kit on plate 5 as a fallback, or replace it?
