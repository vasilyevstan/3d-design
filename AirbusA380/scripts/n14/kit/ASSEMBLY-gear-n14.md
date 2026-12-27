# A380 1:200 gear: assembly (N14, telescopic oleo legs)

This guide covers the N14 gear as staged in kit-n14: plates G1W, G1A, P0W and P0A, with the nose leg now on the gear plates.

It is the builder's draft. It is written from the N14 CAD (`scripts/n14/gear/n14_parts.py`, `scripts/n14/air/n14_nlg.py`) and the binding rulings:
- `N14-lead-ruling.md` §2/§3;
- `N14-lead-final.md` A3, A7;
- `N14-lead-try2-verdict.md` P4a/P5 and item 7.

All sizes are in mm at model scale.

## Parts

| Part (STL) | Plate | Colour | What it is |
|---|---|---|---|
| `WR-`, `WL-`, `BR-`, `BL-tube-1` | G1W | white | Fixed oleo barrel: the gland at the bottom and the keyed chamber inside. It sits in the wing pocket (W, P2) or the body pocket (B, P1F). |
| `WR-`, `WL-`, `BR-`, `BL-cap-1` | G1W | white | Tenon cap. Its land closes the chamber top (the compressed stop) and carries a glue band. |
| `WR-`, `WL-`, `BR-`, `BL-rod-3` | G1A | alloy | Sliding piston: keyed head on top. At the bottom, a flared foot with a Ø0.62 × 0.80 glue pin. |
| `WR-`, `WL-`, `BR-`, `BL-fork-3` | G1A | alloy | Fork: the paddle with the bogie eye, the stop pads, and the yoke boss with the Ø0.76 × 0.90 socket. |
| `*-bogie-A-2/3`, `*-bogie-B-2/3` | G1A | charcoal + alloy | Bogie halves (outboard A carries the axle peg, inboard B the blind hole), as in N12 |
| `N-tube-1`, `N-cap-1` | G1W | white | Nose barrel (Ø2.56, gland Z 7.00, taxi-light relief) and its cap. The cap's 2.56 × 3.56 spigot goes into the P1F receiver (crush ribs). |
| `N-rod-3`, `N-yoke-3` | G1A | alloy | Nose piston Ø1.20 with keyed head 1.20 × 2.20, and the coaxial collar yoke (OD 2.28, rod seats 1.00 deep) carrying the axle |
| `N-wheel-L/R-2/3` | G1A | charcoal + alloy | Nose wheels (N12), spacing 5.142 on the axle at X 24.85 |
| `P0-WR-/P0-BR-tube-1`, `P0-…-cap-1` (P0W); WR/BR rod, fork, bogies (P0A) | P0W, P0A | as above | Fit proof: print and check these first |

**Glue.**
- Use medium CA on pins and glue bands, and gel CA on the bogie halves.
- Never glue, oil or grease a sliding rod or a bogie pivot.
- Never force a part.

## 1. Proof first (P0W + P0A)

1. Print P0W and P0A.
2. Assemble one WR and one BR leg by steps 2–4 below.
3. The rod must slide freely through the full stroke (W 2.98, B 2.95–3.10) and drop back to the gland stop under its own weight.
4. The bogie must swing freely on its eye and return to its stop.
5. If either part sticks, stop and report it. Do not print G1W/G1A until the proof passes.

## 2. Oleo: rod into tube, cap on (each main leg)

1. Drop the rod **head first** into the tube from the top. The key on the head must enter the keyed chamber. The rod comes out through the gland, pin down.
2. Push the cap's land into the tube top. Glue **only on the cap's glue band** (above the groove). Keep glue out of the chamber.
3. Check that the rod slides freely from the floor stop to the cap land.

## 3. Fork on the rod: tyres on the table (P5), foot centred on the boss ends (P4a)

1. Assemble the bogie on the fork eye as in N12: A half, the eye over the peg, then B half. Glue only the half-to-half faces (gel CA), never the eye.
2. Stand the aircraft on the table, gear down, with **all the tyres of that fork on the table**.
3. Put the fork's yoke socket onto the rod pin. Set the foot so that **both foot X-ends sit flush with the boss X-ends, within 0.05**.
   - Fork-to-rod yaw ≤ 1.00° (G-CLOCK).
   - Check this dry, in the fixture, before glue.
4. Glue **on the pin only**. The foot face goes on dry. Press for 60 s with the tyres held on the table.
   - The glue groove (Ø0.86, socket depth 0.30–0.60) takes the excess.
   - The joint sits ≥ 0.50 below the gland, so glue cannot reach the slide (G-GLUE-SEP).
5. Glue each fork this way, one leg at a time. The table sets the stance (22 tyres down, max gap 0.0185 in the nominal CAD case).

## 4. Legs into the airframe

1. Seat each W tube in its P2 wing pocket and each B tube in its P1F body pocket, fully home, with the cap tenon up.
2. Glue at the tenon only. Keep glue out of the gland and the bore.

## 5. Nose oleo

1. Drop `N-rod` head first into `N-tube` from the top, with the key in the keyed chamber.
2. Close the chamber with `N-cap`: plug land on the head-top stop, glue at the plug flange only.
3. Press the cap spigot into the P1F nose receiver.
   - The receiver has 3 axial crush ribs (0.06 interference) in two bands.
   - Press it straight and fully home. Do not glue the spigot if the ribs hold it.
4. Slide `N-wheel-L/R` onto the yoke axle.
5. Put the yoke collar onto the rod's lower end. The rod seats 1.00 deep.
6. Glue with **both nose wheels on the table**: the stance fixture sets the axle roll.

## 6. Check

1. On the table, all 22 tyres touch.
2. On the stand (c070), each oleo extends by gravity and each bogie hangs on its stop.
3. Known as-built margins are listed on the owner board (`R14/blend/board/owner-board-N14-final.png`):
   - BL tube wall 0.342 at one layer, hidden (kit-n14 as built; a G1W swap that passes amend5 clears this item);
   - G-FIT 0.061–0.077;
   - BR stop centre 12.050;
   - nose rake reader 2.209 / contact 1.988.
