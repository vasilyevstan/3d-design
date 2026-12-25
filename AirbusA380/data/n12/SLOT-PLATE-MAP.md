# MERIDIAN 380 N12 — AMS slot and plate map (kit-n12, sha256 e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0)

## AMS slots

| Slot | Colour |
|---|---|
| 1 | white #F3F1E9 |
| 2 | charcoal #383C42 |
| 3 | alloy #A9ADB2 |
| 4 | red #CF263B (aft tail only) |

## Plates

| # | Plate | Objects | Time h | Grams | Colour changes | Plate G-code sha256 |
|---|---|---|---|---|---|---|
| 1 | P1F — P1-fore body (b15-f139c: f136j + B14h 8.5-deg N void + B14i tongue trim + B14j X+ wall +0.040 Z>=20.000) | Fuselage-fore | 21.67 | 240.66 | 191 | `669ed9a8046c907f` |
| 2 | P1A — P1-aft body + tail (N11 T3oT1: T3 hinge groove law A, T1 upper rudder hinge law A, T7, M5 stbd APU intake) | Fuselage-aft, Fuselage-aft-tail | 9.73 | 150.68 | 188 | `39acff1c96c272f1` |
| 3 | P2 — P2 wings + stabilisers (N11 graft B: T5 elevator hinge + T6 split lines) | Aft-spar, Forward-spar, Stabilizer-L, Stabilizer-R, Tail-spar, Wing-L, Wing-R | 8.81 | 106.55 | 0 | `bf56fa763c4aba6f` |
| 4 | P3 — P3 engines, pylons, N-doors | GP7270-InL, GP7270-InR, GP7270-OutL, GP7270-OutR, N-doors | 9.33 | 127.13 | 233 | `6f5341ca1eeae355` |
| 5 | G1W — G1W gear legs (gear N12 e1 prod, r8 pads) | BL-leg-upper, BR-leg-upper, N-leg, WL-leg-upper, WR-leg-upper | 1.35 | 15.80 | 38 | `a6b8766a40fb575d` |
| 6 | G1A — G1A bogies + wheels (gear N12 e1 prod, r8 pads: front-low hang) | BL-bogie-A, BL-bogie-B, BL-leg-lower, BR-bogie-A, BR-bogie-B, BR-leg-lower, N-wheel-L, N-wheel-R, WL-bogie-A, WL-bogie-B, WL-leg-lower, WR-bogie-A, WR-bogie-B, WR-leg-lower | 1.14 | 12.11 | 18 | `a422e370f58d3721` |
| 7 | STAND — Stand s4 (N12: 10.00 deg CAD, peg on the 10.002 P1F socket axis, head re-lofted in print frame) | Stand | 1.49 | 21.35 | 0 | `c98026832589a0ca` |
| 8 | C1 — C1 G1 control coupons (gear N12 e1 prod) | C1-CTL-bta-W, C1-CTL-cap-W, C1-CTL-fit-W, C1-CTL-free-B, C1-CTL-free-W, C1-CTL-joint-W, C1-CTL-stop-B, C1-CTL-stop-W, C1-CTL-tyre-N | 0.37 | 1.78 | 0 | `34a4aae2afad5bdd` |
| 9 | P0 — P0 proof plate (gear N12 p0n12) | P0-BR-bogie-A, P0-BR-bogie-B, P0-BR-leg-lower, P0-WR-bogie-A, P0-WR-bogie-B, P0-WR-leg-lower | 0.90 | 10.36 | 18 | `bdb49cff4f23ec90` |

Kit totals (C1 coupons excluded, cost:false): 54.42 h / 684.64 g / 686 colour changes; caps 68 h / 920 g / 800.
Changed vs N11 (kit-b18): P3 (charcoal spinner-tip starters), G1A and P0 (front-low r8 stop pads), C1 (N12 coupons), STAND (s4a, 10 deg). P1F, P1A, P2 and G1W are byte-identical.
Part suffix -N in stl/ = AMS slot N. The stand prints in white only; P2 in alloy only (0 changes). The P3 starters are part of the charcoal GP7270-<E>-2 files.
