# Margaret rev 27 (v7u -> v7v) - round 2 brief (implementation built, sliced and measured)

All paths are under `files/`. Build `yacht-build/v7v/`, renders `stage7v/render/`, close-ups `diag7/v7v/`,
seam ring renders `review27/ring/`, sections `review27/diag/`. Same frame as round 1.

## What was built (round-1 decisions)
T1 seam ring (white, plate 1, printed on edge with brim, 1.09 g):
- Ring 0.84 thick, z 0.8..3.8 (1.3 below / 1.3 above the seam at 2.5), x -73..+77, pointed forward / blunt aft, closed by
  transverse ends backed by 0.85 ribs in both halves. Socket clearance 0.15/side on faces and top.
- Lower: vertical socket face at skin 0.85, 45 deg seat cone 0.7 deep (ring's chamfered edge sits on it); upper: open step
  1.6 deep, no roof (the land stops the halves). 0.3x45 mouth relief on both halves. The 4 lugs, bosses and their support
  blockers are gone.
- Checks (`checks.json`): ring vs every part 0.000 mm3 intersection; face gap 0.150, top gap 0.150; seat contact 0.
  Outer skin vs v7u: max 0.0015 mm over 11,776 rays (user item 4 - overall dimensions unchanged).
  Socket-band skin minimum 0.937 at z 1.25 (gate 0.85); 1.09..1.23 elsewhere.
- Plate 2 (lower, keel-up): the long v7u wall-ledge support x 41-63 is gone; a 9 mm two-layer strip remains in the open
  seam face (removable). `review27/diag/p2_zoom.png` (left v7u, right v7v).
T2 Windex: black, 3 copies on plate 5 (0.05 g each), hub OD 3.5, bore 1.8 on the 1.4 tall pin, rests on the pin's chamfered
  tip, hub bottom 0.3 above the main pin tip; sweep gap to everything 0.513, COM offset 0.007 (it balances on the pin).
  `diag7/v7v/masthead_wide.png`, `masthead_port.png`, `masthead.png`.
T3 Furler head: slim swivel link + round eye ring on the same pin, eye z unchanged; full fit path still zero overlap.
T4 Colours: AMS 1 white #F6F5EE, 2 blue #15499D, 3 black #1E1E1E, 4 teak. Navy gone everywhere (model, display sail
  marks, paper PDF, renders); stand white (plate 4 now 21.7 g white + 0.8 g black, 1h18 vs 1h45); sled black.

## Bugs found and fixed on the way
1. Non-manifold edge: the upper fill's 45 deg chamfer passed exactly through the socket cut's top edge (z 4.1) - chamfer
   start moved 0.05 above it (SEAM+DU+0.05).
2. Brim was counted as onboard mass - excluded.
3. Plate 2 support ledge under the seat - fixed with an extended seat cone (see above).
4. Coachroof crown was 1.6-2.0 mm thick (older bug, found while hunting mass): the window backing solid `WinThick` was extruded across
   the full beam, so between x -35 and +27 the whole roof crown was 1.6 instead of 1.12. Fix: cavity roof follows DECK
   (1.12) everywhere and a central strip |y| < half-width - 6.5 is cut out of WinThick, so the glazing backing is unchanged.
   Probe (outer -> inner): (0,0) 1.12, (0,8) 1.14, (10,10) 1.16, (25,6) 1.15; windows unchanged. Upper -0.61 cm3
   (-0.75 g at z 22). Outer skin unchanged.

## Results v7u -> v7v (sliced G-code masses)
| | v7u | v7v | gate |
|---|---:|---:|---|
| onboard PLA | 52.66 g | 53.30 g | |
| Hull_upper / Hull_lower / Seam_ring | 28.14 / 15.99 / - | 27.99 / 15.64 / 1.09 | |
| lead to the DWL | 9.4 g = 59 balls | 8.8 g = 55 balls | >= 55 |
| GM (small angle) | 13.19 mm | 12.61 mm | >= 12 |
| GZ 10/20/30 deg | 2.24/4.16/5.63 | 2.15/3.97/5.35 | |
| AVS | 123.1 | 121.2 | >= 120 |
| trim bow-down | 0.13 deg | 0.17 deg | |
| heel full / start sail at 3 m/s | 34.0 / 11.8 | 35.2 / 12.3 | |
| plate times 1/2/3/4/5 | 7h11/2h49/53m/1h45/10m | 7h13/2h48/52m/1h18/11m | |
Before the crown fix v7v was 50 balls, GM 11.8 (both gates failed).
Stand: STL unchanged (md5), tipping min 25.0 deg (v7u 26.4), neck SF 16.9 static. Sled: furler stop rib moved 0.09 mm
(new furler head), every lowering/overlap check unchanged, 21.6 g black.

## Images to look at
`review27/ring/ring-exploded.png` (ring in yellow for clarity, upper lifted 45), `ring-bow-closeup.png`,
`ring-stern-closeup.png`; `review27/diag/xs_seat.png`, `xs_cmp.png` (sections v7u vs v7v at the seam);
`diag7/v7v/masthead_wide.png`, `masthead_port.png`; `stage7v/render/stand-1.png`; `/tmp/m7v/deliv/Margaret-views.png`.

## What to return
Per item T1..T4 and the crown fix: ACCEPT / FIX (concrete, with numbers). Anything that would make the user's glue-up
ambiguous (can the halves still go together in more than one position?), any print risk, any colour slip. Short.
