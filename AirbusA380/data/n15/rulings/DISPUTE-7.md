# DISPUTE-7 (builder, 2026-12-31 20:50 EET): G-IDENT after Amendment 4 — third datum failure?

**Question (one).** After the A4.3 reader (exactly as ruled, no further reader change), G-IDENT passes on N and fails on all
four mains on three residuals listed below. None is a void, a missing course or a mask; all three are Arachne bead-width
placement differences between the 3-tool G1 regions and the 1-tool PJ-A15 union. Under A4.3 fallback 3, is this the
"third datum failure" (PJ-A15 does not prove G1; the owner chooses a physical G1 proof or a new PJ composition), or does
any of the three fall under an existing A4.3 clause (C4 "cheek corner INFO", C5 "compare like with like")?

**Evidence:** `gear/run5/lay_a3/paths-gear.log` (full re-read, A4 readers, G1 sha e8a0f591…, PJ-A15 sha 69053a4a…;
no re-slice), `gear/diag4/ident_loc.py` (repeats the ident_net course construction at one point) with
`loc_WR_356.png`, `loc_BL_332.png`, `loc_BR_404.png`, `loc_BL_404.png` and `gear/diag3/ident_roads.py`.

| Unit | Sub-rule | Value | Location (u, v, z) | Cause |
|---|---|---|---|---|
| WR, WL | C4 road rule | 3 G1 Outer-wall roads ≥ 0.30 over 0.0004: L 0.357/0.355/0.355, mean dE/mm 0.00096/0.00090/0.00090 | (2.328, −1.238), z 3.56/3.44/3.68 (JZ) | G1 bead w 0.412 (E/mm 0.01928) vs PJ w 0.432 (0.02024, +5.0 %) |
| BL | C1 H joint zone | 0.055 (> 0.050) | (−2.383, −1.024) PJ / (−2.350, −0.980) G1, z 3.32 (JZ) | G1 corner fillet 0.055 into the slot corner |
| BR, BL | C5 H outside | 0.054 (> 0.050) | (−1.744, −1.902) G1 / (−1.690, −1.923) PJ, z 4.04 | stub-axle root face, PJ bead 0.473→0.401 vs G1 0.366 |

Everything else on the mains passes the A4.3 reader:
- JZ mask 0.0000;
- void match 116 (W) / 124 (B) pieces, 0 failing, worst |Δinsc| 0.006 / 0.001;
- deep voids 764–840, wall min 0.400–0.403 (≥ 0.40);
- flow p99 0.00003–0.00008, ratio 1.0000–1.0001;
- hub masks 3.08/4.04 (chord 0.553).

N passes G-IDENT (H 0.000 after the C1.1/C5 fills; N has no joint zone). Every other gate passes on G1 and PJ-A15 on all
five units (G-COMP, G-EYE, G-RETAIN, G-STRAP, G-PIN, G-SWING, G-STOCK, G-FIRST, G-CATCH, G-SAG incl. the A4.1 N dabs, G-RIM 22/22,
G-COLOUR, G-PJ-SOURCE).

**1. WR/WL C4 (fallback 1: at a bearing face).** The road (2.506, −1.226)→(2.150, −1.250) is the bead whose inner
edge forms the cheek inner (axial) face of the slot, v −1.04, next to the slot-end corner u 2.40.
- Arachne splits that wall differently: G1 has 3 roads at w 0.374/0.411/0.412; PJ has 4 roads at w 0.365/0.401/0.428/0.432. The split point
  moves 0.012, so the PJ road (2.518, −1.231)→(2.150, −1.250) is 0.368 long at w 0.432.
- The face position is equal: at the point the outline difference is < 0.03, the window symmetric difference is
  0.0021 mm², and the inner edge is at −1.032 G1 vs −1.024 PJ. The extra PJ flow goes into the solid side.
- The roads are 0.355–0.368 long, so the C4 "< 0.30 at the cheek corners INFO" clause does not cover them.
- Max dE/mm 0.00242 at z 3.08 (2.488, −1.233) is the same corner.

**2. BL JZ H 0.055 (fallback 1: not at a contact surface).** At z 3.26, CAD has an enclosed alloy air rectangle
u −2.40…−0.70 × v ±1.04 with an alloy island u −1.743…−1.052 × v ±0.64.
- At the rectangle's inner corner (−2.40, −1.04), the G1 corner roads take a diagonal (−2.413, −1.337)→(−2.610, −1.053) in 4 steps with
  w 0.583/0.542/0.494/0.456. Their edge leaves a 0.055 fillet of material in the corner. The PJ roads go square
  ((−2.100, −1.337)→(−2.517, −1.317), then u −2.52 up), and the PJ corner is square.
- The island is 0.657 (u) and 0.40 (v) away, so no designed 0.234–0.30 contact gap crosses this corner.
- The over-travel land starts at z 4.25 and the strap block |u| ≤ 0.65 is 1.73 away.
- G-SWING (G1, BL) passes with this fillet. The same corner on BR (mirror) matches: H jz 0.024.

**3. BR/BL outside H 0.054 (fallback 2: cause explained).** Here z 4.04 cuts the middle-axle stub (rim u −2.10, stub true)
0.54 above its axis, a 0.72-wide strip at u −2.46…−1.74. That strip is walled by two 0.366 beads at u −2.273 and −1.927.
- G1: the alloy stub and hub are one region, so the bead at u −1.927 runs straight from v −1.807 to −4.363 at w 0.366.
- PJ-A15: the stub, hub and tyre are one white region, so the contour turns at the tyre's inner sidewall (v −2.513). Arachne
  places its width transition on that bead: w 0.473/0.437/0.401 over 0.285 steps from v −1.658 to −2.513.
- The free stub face (designed air 0.004 away; tyre-gap air 0.68 wide) therefore sits at u −1.690 in PJ vs −1.744 in G1.
- This is 0.588 from the nearest colour interface, outside the 0.25 mask, and not on a hub sliver mask (z 4.04 is a hub
  tangent course, but the boss edge is at |v| 5.15).
- The point is not geometric: on the +v side of BL the same strip matches exactly (PJ 0.366 bead, symmetric difference 0.0000). Only the −v side
  differs, on BR and BL. This is the C5 cause (a one-tool region is not the three-tool region) at a free face beyond the
  seam mask.

**Smallest change I can see (for the lead or owner, not taken).**
- (a) **Physical proof on G1.** The F1 stock-out and swing and the F4 returns are checked on the printed G1 units, with PJ-A15 kept
  as an optional colour-free spare or dropped (−0:49:54 / −4.13 g / 0 changes). This needs no geometry or reader change.
- (b) **New PJ composition.** Slice PJ with G1's three colour parts assigned to three AMS slots that all carry the same white
  filament. The region topology would then be identical to G1's, and the time cost is the G1 purge/tool changes (about 55
  changes; this conflicts with the Amendment 1 "0 changes, no tower" PJ limit).
- (c) **Geometry.** Square off the B slot corner and the stub-root polygon so that Arachne's transitions coincide. This is not
  predictable across slicers and is not recommended.

**State.** The A4 controls (C-IDENT-*, C-DAB-*, C-N-*) run next, one reader at a time. M2/F14 continue while this is
ruled. The PJ-A15 and G1 slices are unchanged: G1 2:33:00 / 29.31 g / 55; PJ-A15 0:49:54 / 4.13 g / 0.
