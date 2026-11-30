# Review 20 — stand under load (PLA creep) and how the boat physically sits on the fork

User: "consider the weight of the model - everything is printed with PLA, then the model on the stand it bends it down
with weight? if you change the stand still keep it light and minimalistic design" and "besides weight consider how the
model will physically stand on the stand, maybe the forking part of the stand should have a dip".

Files (session `files/`): generator `stand_neck.py` (v7o backup `stand_neck_pre7p.py`), FE `review20/stand_fe.py`,
hull profile `review20/hull_bottom.py`, beam check `stand_strength.py`; v7o stand `yacht-build/v7o/stand/stand.json`,
v7p candidates `review20/gen_s0/stand.json` (no spine), `review20/gen_s4/stand.json` (4 mm spine).

## Findings on the printed v7o stand (10.6 g, swan neck from aft, fork on the fin root, flat 1.4 mm base)

Loads: 63.9 g sailing trim, 68.0 g with printed display sail, 69.4 g + furler, worst 89.4 g (cup filled to capacity,
32 g lead). Boat G at x = -3.6.

1. Neck beam (layer-plane sections of the STL): 1.41 MPa peak layer tension vs 15 MPa conservative interlayer, SF 10.6;
   head rotation 0.72 deg, sag 0.58 mm. Not a strength problem.
2. Creep: printed PLA flexural creep modulus after 1 week = 0.56 x static (Fischbach & Weinberg, arXiv 2302.11240), still
   creeping -> we use x1.8 (week) and x3 (years, room temperature). v7o neck alone: 2.15 deg long term.
3. Voxel FE of the whole stand on a table with one-sided contact (QM6 bricks, h 1.4, shell/core PLA): the thin base peels
   up at the rear (0.25 mm lift over x -68.5..-47.5) and the boat pitches 1.84 deg bow-down (1.09 deg if the base were glued).
   Times x3 creep -> 3-5 deg long-term droop is possible on v7o.
4. Seating: fore-aft hold is friction only. Pads ran x -31.5..+4.9, i.e. they END at the hull's lowest point (x ~ 0), so
   the "cradle" rim is only 0.13 mm; 0.2 N push starts a slide; G is only 8.6 mm behind the front pad end.
   Hull bottom (review20/hull_bottom.py): z at y=3: x0 -12.11, x+20 -11.78, x+30 -11.42, x-30 -11.07 (it rises fore and aft).

## Proposal v7p (built, audits pass)

- Fork/dip: prong tips X_TIP 5 -> 25 (pads x -33.5..+24.9 following the forward rocker). Cradle rim >= 0.76 mm (was 0.13),
  slope at rest 4.4 deg (1.4), holds to 20.3 deg forward table tilt (17.5), G 28.6 mm inside the front pad end (8.6).
  Lift-off path (up 3, forward 29, up) still clear; head underside support area 195 -> 292 mm2 (tree supports).
- Neck: thickness square to the lean T_L 5.0 -> 6.5, root rear face XR0 -60 -> -61.5 (thickened rearward, bulb gap
  unchanged 3.68 mm; rudder gap at rest 20.3, closest during lift-off slide 1.34 mm (was 2.84)).
  Beam: 0.83 MPa SF 18; rotation 0.33 deg (x3: 0.98 deg); worst 89 g case SF 13.7, 1.29 deg long term.
- Base: FE pending on (a) a 4 mm-high, 3 mm-wide tapering centreline spine from the neck root to x -10 (+0.33 cm3, ~0.4 g)
  vs (b) a 2.1 mm plate (~+3.5 g). Stand estimate 11.5 g (+0.9 g), spine 11.7 g.
- Audit fix: the lift-off inside test used one ray (parity); a grazing ray gave 2 false hits 2.7-3.8 mm from any stand
  surface (5-ray check: outside). Now majority of 3 rays.
- Not done: nose-up pre-tilt to centre creep; a positive fore-aft lock. Advice to the user: keep out of sun/warm spots
  (PLA Tg 55-60 C).

## Questions (challenge, be specific, no style nits)

1. Is the dip (prongs to +25) the right fix for "how it physically stands"? Is 0.76 mm rim / 4.4 deg enough, or should the
   head get a small raised lip or go further forward? Any risk the longer head hits anything (fin LE, bulb on lift-off)?
2. Neck: is 6.5 mm (root 8.0 x 5.6) the right stiffening for "light and minimalistic", or would you change width instead?
   Is 1.34 mm rudder clearance during the lift-off slide acceptable?
3. Base: spine vs thicker plate vs something else (e.g. widen the base footprint aft, small feet)? What would you accept
   as the long-term droop target?
4. Pre-tilt nose-up by ~0.5-1 deg: worth it or overengineering?
5. Anything wrong in the method (FE contact, creep factor, load cases)?
