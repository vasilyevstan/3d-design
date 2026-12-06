# Rev 25 brief: strut printed on the lower hull, and the rudder stock fit

## Owner's words
"on the bottom body currently it is not clear where should be the propeller, maybe we can print the shaft on the blue body? the hole for the rudder is a little bit loose"

## Facts (v7s)

**Strut**
- Today the strut (`Prop_strut`) is a separate black glue-on part on plate 5:
  - boss Ø4.0, from s 0.2 to 5.8 along the shaft axis;
  - shaft Ø1.8, at 10° (hub face F = (−67.6, 0, −10.55));
  - teardrop sections with the apex toward the hull;
  - web 0.9 thick, from the boss up to the hull;
  - a 0.6 mm saddle pad (x −66.8..−52.3) on a fitted plane, with a max gap of 0.11 to the hull.
- The blind bore is Ø2.0 × 4.8 with the roof away from the hull. The one-piece prop unit's pin bottoms in it.
- The hull has no mark for where to glue it. The README locates it with a Ø5 drill-shank gauge to the rudder.

**Lower hull**
- `Lower_blue` (plate 2) prints seam face down, so the hull bottom faces up.
- The bottom wall is 1.2 mm. The strut sits on the aft bottom, well below the hull's highest print point amidships.

**Rudder fit**
- The bore is Ø2.5 in both halves (since v7l, when an Ø2.1 bore did not take the stock), with seam chamfers r 1.55 for ±0.35 mm.
- The stock is a round Ø2.0 lathe body, and the rudder prints flat.
  - The stock's fore/aft width lies in the bed plane: it prints 2.044 wide on the toolpaths.
  - Its thickness (boat y) is the layer stack.
  - The blade face is flush with the stock's print face (`RUD_Y_OFF = 0.6 − R`).
- Bore radius on the toolpaths: median 1.232 (Ø2.46); along x 1.264, across y 1.223.
  - Real printed holes come out about 0.1 smaller: Ø2.1 measured 2.03–2.11 on the toolpaths and jammed a 2.044 stock in reality.
- Bore length: lower half ≈ 5.4 mm (hull bottom up to the seam at z 2.5); upper half ≈ 7 mm, up to the deck counterbore (Ø3.2, z 9.6), where the slotted Ø2.0 tip sits.
- The README currently says PTFE tape on the stock gives trim and retention. The owner finds the rudder loose (wobble and/or no hold).

## Proposal

**P1. Print the strut on the hull**
- Union the same strut geometry into `Lower_blue`.
- No pad: the web and shaft continue up into the bottom wall, clipped 0.8 mm above the outer skin, so they stay inside the 1.2 wall and never reach the interior.
- Blue, as part of the hull, like a real shaft strut and antifouling.
- In print orientation the teardrop apexes and the bore roof point down and up exactly as when the strut printed alone saddle-down, so no supports.
- Remove the strut from plate 5, which keeps the two units and the fallback kit.
- The black glue-on strut STL stays in `stl/` for owners whose lower hull is already printed or glued.
- Re-run every clearance and the stand lift-off audit. The geometry is the same, so the results should not change.

**P2. Rudder stock Ø2.0 → Ø2.3 in the bore zone**
- The stock goes from just below the hull to the counterbore. The tip in the counterbore stays Ø2.0 with its trim slot.
- Printed ≈ 2.33 fore/aft and about 2.3 thick, in a real bore of about Ø2.40–2.45, which leaves ≈ 0.05/side. That cuts the wobble about 4×.
- One wrap of PTFE tape (about 0.08 mm) then gives a firm, turnable trim hold. Today that needs 2–3 wraps.
- `RUD_Y_OFF` → −0.55, a cosmetic shift of the blade 0.15 off the stock axis.
- The rudder is on plate 2, which is reprinted anyway. It fits the owner's already-printed upper half (bore unchanged).
- Rejected alternatives:
  - a split-stock spring: with 1.1 mm legs it needs about 55 N and is about 50 MPa at 0.6 mm;
  - a compliant leaf: 0.6 mm leaves and 0.3 slots in a 2.3 stock print unreliably;
  - shrinking the bore: the upper half is already printed, and Ø2.1 jammed.

## Question
For each of P1 and P2, answer GO / CHALLENGE / NO-GO, with a concrete failure and a number if you challenge. Under 200 words.
