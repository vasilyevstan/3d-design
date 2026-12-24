# MERIDIAN 380 N11 — AMS slot and plate map (kit-b18, sha256 a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73)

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
| 4 | P3 — P3 engines, pylons, N-doors | GP7270-InL, GP7270-InR, GP7270-OutL, GP7270-OutR, N-doors | 8.79 | 118.20 | 214 | `f92c1c5f0f849926` |
| 5 | G1W — G1W gear legs (gear d9 prod) | BL-leg-upper, BR-leg-upper, N-leg, WL-leg-upper, WR-leg-upper | 1.35 | 15.80 | 38 | `a6b8766a40fb575d` |
| 6 | G1A — G1A bogies + wheels (gear d9 prod) | BL-bogie-A, BL-bogie-B, BL-leg-lower, BR-bogie-A, BR-bogie-B, BR-leg-lower, N-wheel-L, N-wheel-R, WL-bogie-A, WL-bogie-B, WL-leg-lower, WR-bogie-A, WR-bogie-B, WR-leg-lower | 1.15 | 12.13 | 18 | `db943c6ecabceddf` |
| 7 | STAND — Stand b10 s3c (N11 release stand) | Stand | 1.49 | 21.39 | 0 | `5875616950312f26` |
| 8 | C1 — C1 G1 control coupons (gear d9 prod) | C1-CTL-bta-W, C1-CTL-cap-W, C1-CTL-fit-W, C1-CTL-free-B, C1-CTL-free-W, C1-CTL-joint-W, C1-CTL-stop-B, C1-CTL-stop-W, C1-CTL-tyre-N | 0.38 | 1.79 | 0 | `44a9b87e6397eea4` |
| 9 | P0 — P0 proof plate (WR + BR bogie halves + leg-lower ends, gear d9 rebuild p0d9, G-P0-ID) | P0-BR-bogie-A, P0-BR-bogie-B, P0-BR-leg-lower, P0-WR-bogie-A, P0-WR-bogie-B, P0-WR-leg-lower | 0.90 | 10.37 | 18 | `d3ce202f63b2f50f` |

Kit totals (C1 coupons excluded, cost:false): 53.90 h / 675.78 g / 667 colour changes; caps 68 h / 920 g / 800.
Mass convention: 675.78 g is plate accounting (sum of plate totals); the packed per-slot sum reads 675.76 g (rounding; see README-kit-b18.md).
Changed vs N10 (kit-b15G): P1A (T3oT1 tail details), P2 (graft B stabiliser hinge/split lines), G1W/G1A/C1 (gear d9), STAND (s3c), P0 (p0d9). P1F and P3 are byte-identical.
Part suffix -N in stl/ = AMS slot N. The stand prints in white only; P2 in alloy only (0 changes).
