# N13 W (wing gear) builder log

## W amend3 try (try 2 of 2, CAD screen, no slice) — 26 Dec 14:36–14:50

**Verdict: PASS on every W2 gate (0 design fails, 0 broken controls, 33 NEGATIVE CONTROL OK, every N12-candidate FAILS).**
One W1.4 ruling-fact note goes to the lead (below). No fallback was triggered.

- Script `R13/gear/w/n13_w_t3.py` (sha 3ec77aa5…). It imports the try-1 helpers from `n13_w_screen.py`, which is unchanged.
- Gate lines: `R13/gear/w/gate-lines-t3.txt` (sha 51212021…).
- Hand-off: `R13/gear/w/handoff-W.json` = `handoff-W3.json`, sha256 **c3759b60681542f865721c4ffa779d838410e69c771dab6f44230992aac54fd5**.
  Try 1 is kept as `handoff-W-try1.json` (37b1cb87…) and `gate-lines-try1.txt`.
- STLs in `R13/gear/w/t3/`: tube, cap, rod and the P2 pocket void, for WR and WL. All are watertight, have one body and positive volume.
  WL is a manifold mirror with the winding kept.

### What was built (amend3 W1, exact)

**Section**
- Rod Ø1.49; throat Ø1.81; CAD gap 0.16, printed 0.124 / 0.1555 / 0.183 (d9).
- Bar head 3.40 × 1.60 × 0.60, r 0.20.
- Chamber 3.72 × 1.92 r 0.36; block 4.76 × 2.96 r 0.88; walls 0.52.

**Stack (Z)**
- Gland 7.674.
- Flare start 15.684, then a 45° hull of 1.071.
- Ledge / extension stop 16.755.
- Head bottom 19.455 at compression; compression land 20.055.
- Land, groove, glue band to the rim at 20.955.
- Cap slab 0.52 to the **cap top 21.475 = P2 step**.

**Derived values**
- L 9.081; tilt 2.308°; world band 5.140 … 10.714.
- The L margin covers a deposited gap up to 0.194.

**P2 pocket**
- 5.16 × 3.16 r 0.98, Z 16.8 → 21.475, both hands. The v4 hole is kept (scanned: dX −1.105…1.095, dY −1.455…1.495, roof 21.875).
- Datum pads |dX| 1.095…2.58. Cap contact is 1.275 / 1.285 per end; the cap-on-pad area is 6.91 mm².
- Locality box: X 167.875 ± 3.2, Y ±31.14 ± 2.2, Z 16.8–22.3.

**Masses (g)** per hand, at ρ 0.00126 from N12 WR-leg-lower: tube 0.0821, cap 0.0156, rod 0.0357. CG is in the hand-off.

### Key numbers

- **G-YAW:** θ_free 7.191° at 0.183, plus the θ_install budget 0.60 = 7.791 ≤ 7.986, so the tyre moves 0.781. All-layer INFO: 8.62°.
- **G-INSTALL-W:** CAD 0.000°. The budget is a total flatness of 0.0314 over the 3.00 flat.
- **G-RETAIN:** 0.612, and 0.674 at θ_free plus tilt.
- **G-EXTEND:** 5.872.
- **G-SEAT-SEQ** (one function, `gate_seat_seq(design, bogie_state)`): f_level 0.2347 < f_compress 0.8230, ratio 4.788.
  - Locked bogie: the sequence clause FAILS (f_level ∞), so it is NEGATIVE CONTROL OK.
  - L = 1.00: ratio 0.544, so the ratio clause FAILS (NEGATIVE CONTROL OK).
- **G-SEAT-LOAD:** 4.29 mm².
- **G-VIS-OWNER(3D):**
  - bare piston 4.974;
  - below-skin fitting 4.76 × 2.96;
  - visible height 1.612 at the lowest skin corner (≤ 2.75);
  - 2.771 at the highest corner (INFO, 0.021 over 2.75 if the lead reads the clause at the highest corner).
- **P2 walls, CAD, both hands:**
  - no non-v4 void within 0.52;
  - upper skin over the pads 1.136 (WR) / 1.135 (WL);
  - v4 roof 0.854 / 0.833.

### Deviations and notes for the lead

1. **The W1.4 box assertion is false by 0.057.** W1.4 says "the upper skin stays outside the box".
   - At the +X/−Y box corner (dX 2.68…3.18, dY −2.03…−2.18; 24 of 11 264 columns; same on WL) the upper skin dips to Z 22.243,
     below the box top at 22.3.
   - No cut comes near it: it is 0.248 above the pocket's 0.52 shell and 1.25 from the pocket in plan.
   - The box was **not widened**. The CAD locality clauses all pass.
   - Consequence: the P2 G-REROUTE reader must also hold the upper-skin paths inside that corner identical. Alternatively, the lead
     restates the assertion.
   - This is printed as a CHECK line, not as a gate. The lead decides whether W-P applies.
2. **The G-TILT over-wide-guide control does not fail G-TILT alone.** At +0.10 per side the tilt is 3.567° ≤ 4.5 at L 9.081.
   - It FAILS the W2.4 group, because BOGIE-DIR reads 3.882 … 11.973, so the group line reads NEGATIVE CONTROL OK.
   - The G-TILT-alone result is printed as INFO. No threshold was changed.
3. **Control fix.** The mirrored-without-winding-flip mesh control was rebuilt as a raw vertex mirror. trimesh's `apply_transform` flips
   the winding automatically, so the first version passed: a construction error in run 1. It now FAILS (vol −65.18).
4. **P2-LOCAL-W is CAD-only.** The cuts are checked to lie inside the box and inside the pocket, with the fit and the wall scan by column
   parity on kit-n12 Wing-R/L (identical to kit-b18 over the box columns). Deposited path identity, deposited walls and the pad Z / spread
   are PENDING the P2 slice.
   - The K-BUMP, through-hole, pocket-offset and support-on-pad controls all FAIL as required.
   - The pocket offset fails on the 0.10 Y fit. The walls alone do not catch it: there is no neighbour within 0.62.
5. **Modelling choices (not ruled in detail):**
   - The head's 0.12 top relief is modelled as a 0.12 inset step.
   - The cap spigot uses a 0.05 glue clearance per side and a 0.20 groove inset.
   - The foot spigot is Ø1.00 with the D-flat at +0.30 (+X), 1.20 long, with a Ø0.80 × 0.30 groove.
   - The cap has no tenon in the v4 hole. The cap top is the datum on the pads.
6. **Pending:** the critic's W1.6 call, the P2 slice (W boxes), the G1W slice and deposited gates, and the G-VIS-OWNER px clauses.

### Gate lines (verbatim)
```
# N13 amend3 W try (2 of 2)  2026-12-26 14:37  WR; WL = Y mirror; CAD screen, no slice
ASSUMPTION deposit d9: CAD gap 0.16 -> printed (0.124, 0.1555, 0.183) (min/nom/max); all-layer -0.043/+0.058 -> 0.117 / 0.218
VALUES T3: rod Ø1.49, throat Ø1.81, bar head 3.40 X x 1.60 Y x 0.60 (r 0.20, 0.12 top relief), chamber 3.72 x 1.92 r 0.36, block 4.76 X x 2.96 Y r 0.88 (walls 0.520 / 0.520, throat wall 0.520); flare 45 deg height 1.071
STOP-STACK T3 (Z): gland (bed) 7.674; lower land centre 7.914; flare start 15.684; chamber floor = throat ledge = extension stop 16.755; head bottom at compression 19.455; compression land (cap underside) 20.055; cap land top 20.255; groove top 20.555; tube rim (glue band top) 20.955; cap top = axial datum 21.475; P2 step 21.475; v4 roof 21.875
VALUES T3 L 9.081 (land centres), round part 8.010 of the visible, r_end 5.758, theta_max 7.986
VALUES v4 hole (scan of kit-n12 Wing-R, columns roofed at 21.875): dX -1.105 .. 1.095, dY -1.455 .. 1.495; land-ring columns inside the pocket 856
VALUES datum pads: cap-on-pad contact along X 1.275 (-X end) / 1.285 (+X end) (>= 0.80, expected 1.28); pad footprint in the pocket |dX| 1.095 .. 2.580; cap-on-pad area 6.909 mm2
VALUES P2 walls (WR, CAD): side wall to any non-v4 void none within 0.52; upper skin over the pads 1.136 (min upper 22.611); v4 roof 0.854 (unchanged); 3380 shell columns
VALUES locality box WR: X 167.875 +-3.2, Y 31.140 +-2.2, Z 16.8-22.3; wing over the box footprint: lowest lower skin 16.980, lowest upper skin 22.255 (INSIDE the box)
GATE W-STACK N12-candidate FAIL: no chamber, D-spigot glued, cap seat 17.875 under the skin, holds no head track (needs s + h = 3.30)
GATE W-STACK T3 PASS: cap top 21.475 <= step 21.475 PASS; cap slab 0.520 >= 0.52 PASS; flare start 15.684 >= 15.40 PASS; P2 walls in P2-LOCAL-W
CONTROL W-STACK rim 0.10 higher at fixed Z_s FAIL: cap top 21.475 (step 21.475), slab 0.420, flare start 15.684 -> NEGATIVE CONTROL OK
CONTROL W-STACK flare 0.10 taller at a fixed start FAIL: cap top 21.575 (step 21.475), slab 0.520, flare start 15.684 -> NEGATIVE CONTROL OK
CONTROL W-STACK flare start 15.30 FAIL: cap top 21.091 (step 21.475), slab 0.520, flare start 15.300 -> NEGATIVE CONTROL OK
CONTROL W-STACK T1 as handed off FAIL: flare start 13.300 < 15.40, rim 18.524 vs lowest skin-cut top 17.067 (slab -1.457: the stack exceeds the skin) -> NEGATIVE CONTROL OK
GATE G-YAW N12-candidate (D-spigot if freed to slide) FAIL free yaw 90.0 deg -> tyre 5.758 (<= 0.80)
GATE G-YAW T3 PASS: theta_free 7.191 deg at printed max 0.183 (nominal 0.1555 -> 6.079) + theta_install budget 0.60 (datum flat; deposited flatness read in G-INSTALL-W) = 7.791 <= 7.986 -> outer tyre 0.781 (<= 0.80); free part alone 0.721; INFO all-layer 0.218 -> 8.62 deg
CONTROL G-YAW T1 head 2.76 x 2.50 FAIL: free 90.00 + install 0.60 = 90.60 deg -> tyre 5.758 -> NEGATIVE CONTROL OK
CONTROL G-YAW round Ø1.60 head FAIL: free 90.00 + install 0.60 = 90.60 deg -> tyre 5.758 -> NEGATIVE CONTROL OK
CONTROL G-YAW bar shortened 0.40 (3.00) FAIL: free 8.39 + install 0.60 = 8.99 deg -> tyre 0.900 -> NEGATIVE CONTROL OK
CONTROL G-YAW datum flat removed (tube-in-pocket free yaw 3.889 deg) FAIL: free 7.19 + install 3.89 = 11.08 deg -> tyre 1.107 -> NEGATIVE CONTROL OK
GATE G-INSTALL-W N12-candidate FAIL: no datum flat (glued tenon in the v4 socket, 0.10/side, set by the jig)
GATE G-INSTALL-W T3 PASS: theta_install = atan((tube flat + pocket flat deviation) / 3.00 straight) = 0.000 deg CAD (<= 0.60; deposited flatness of both flats read on G1W and P2; budget = 0.0314 mm total)
CONTROL G-INSTALL-W 0.05 bump on the datum flat FAIL 0.955 deg -> NEGATIVE CONTROL OK
GATE G-TILT N12-candidate FAIL 21.80 deg (<= 4.5)
GATE G-TILT T3 PASS: L 9.081 at 0.183 + 0.183 -> 2.308 deg (<= 4.5); land extrema 2.192; all-layer 2.749
CONTROL G-TILT T3 half-L FAIL 4.609 -> NEGATIVE CONTROL OK
INFO G-TILT-alone over-wide guide (+0.10/side) PASS 3.567 deg: control does not fail for G-TILT alone (4.5 limit looser than the BOGIE-DIR window at L 9.081); evaluated as the W2.4 group below
GATE BOGIE-DIR(cocked) N12-candidate FAIL -14.35 .. 30.21
GATE BOGIE-DIR(cocked) T3 PASS: tilt +-2.308 -> world 5.140 .. 10.714 (within [5.0, 12.0]); allowed cock 2.448 deg; L covers a deposited gap up to 0.194 per side
CONTROL BOGIE-DIR(cocked) T3 half-L FAIL 2.840 .. 13.015 -> NEGATIVE CONTROL OK
CONTROL BOGIE-DIR(cocked) T3 over-wide guide FAIL 3.882 .. 11.973 -> NEGATIVE CONTROL OK
GATE G-TILT/BOGIE-DIR group (W2.4) T3 PASS
CONTROL G-TILT/BOGIE-DIR group half-L FAIL -> NEGATIVE CONTROL OK
CONTROL G-TILT/BOGIE-DIR group over-wide guide (+0.10/side) FAIL (G-TILT alone 3.567 <= 4.5 does not discriminate at L 9.081; the BOGIE-DIR window catches it) -> NEGATIVE CONTROL OK
INFO G-STOP(cocked): hang stop pads on paddle and bogie (both moving); a rigid cock rotates both, contact unchanged
GATE G-RETAIN N12-candidate FAIL capture 0.000 (no head, no ledge)
GATE G-RETAIN T3 PASS: capture on X at worst e 0.183 = 0.612; shapely at theta_free 7.191 + tilt 2.308 = 0.674 (>= 0.20); Y is not a capture axis (head 1.60 < throat 1.81)
CONTROL G-RETAIN both ledges removed (throat = chamber 3.72) FAIL capture -0.343 -> NEGATIVE CONTROL OK
CONTROL G-RETAIN cap disconnected: no upward stop, head leaves through the open top -> FAIL -> NEGATIVE CONTROL OK
CONTROL G-RETAIN head 2.20 long FAIL capture 0.012 -> NEGATIVE CONTROL OK
GATE G-EXTEND T3 PASS ratio 5.872 (>= 2.0) worst {'bogie': 8.803, 'u': 2.7, 'pitch': 10.25, 'roll': -0.3, 'L_u': 9.081, 'e_xy': [0.223, 0.476]}; moving bogie 0.5851 g + lower 0.0660 g (delta +22.18 mm3)
CONTROL G-EXTEND planted 0.90 guide FAIL ratio 0.924 -> NEGATIVE CONTROL OK
GATE G-SEAT-SEQ N12-candidate FAIL ratio clause min ratio 0.273 (> 1) at engagement 0.50
GATE G-SEAT-SEQ T3 bogie free: sequence clause f_level 0.2347 gf < f_compress 0.8230 gf PASS; ratio clause min ratio 4.788 > 1 (L 9.081) PASS; AND PASS -> PASS; residual 0 (rigid seat: head top on the cap underside 20.055)
CONTROL G-SEAT-SEQ T3 bogie locked at the hang stop: sequence clause f_level inf gf < f_compress 0.8230 gf FAIL; ratio clause min ratio 4.788 > 1 (L 9.081) PASS; AND FAIL -> NEGATIVE CONTROL OK
CONTROL G-SEAT-SEQ T3 with L = 1.00: sequence clause f_level 0.2347 gf < f_compress inf gf PASS; ratio clause min ratio 0.544 > 1 (L 1.000) FAIL; AND FAIL -> NEGATIVE CONTROL OK
GATE T-STANCE(W datum) T3 PASS: pivot Z 3.5000 from the cap top on the pad datum 21.475 (3.500 +- 0.020; pad spread CAD 0.000 <= 0.04; deposited mean pad Z moves the cap-top CAD per W1.5)
CONTROL T-STANCE +0.08 cap spacer on the pad datum: pivot 3.580, gap 0.080 > 0.0185 FAIL -> NEGATIVE CONTROL OK
GATE G-SEAT-LOAD T3 PASS: head-top land on the cap underside 4.292 mm2 (>= 1.01), normal to the stroke, backed by the 0.52 slab on the pads
CONTROL G-SEAT-LOAD 0.875 land: FAIL -> NEGATIVE CONTROL OK
GATE G-WALL-S T3 PASS: walls throat 0.520, chamber 0.520 / 0.520, slab 0.520 (>= 0.52; printed 0.497 >= 0.45); running gap printed min 0.124 (>= 0.12)
CONTROL G-WALL-S wall thinned 0.15: 0.370 < 0.52 FAIL -> NEGATIVE CONTROL OK
CONTROL G-WALL-S 0.10 intrusion: gap 0.024 < 0.12 FAIL -> NEGATIVE CONTROL OK
GATE G-GLUE-SEP T3 PASS: glue band starts 0.50 above the compression land (0.30 groove); foot joint 2.274 below the gland (>= 0.50)
CONTROL G-GLUE-SEP groove deleted: 0.20 < 0.50 FAIL -> NEGATIVE CONTROL OK
GATE P2-LOCAL-W N12-P2 (no cut) PASS: no change outside or inside the boxes (path identity to kit-b18 trivially; kit-n12 and kit-b18 Wing-R identical over the box columns)
GATE P2-LOCAL-W T3 WR (CAD) PASS: cuts inside the box and the pocket PASS; block-in-pocket 0.200 X / 0.100 Y (0.20 / 0.10); side walls none within 0.52; upper skin over the pads 1.136, v4 roof 0.854 (>= 0.52); pad contact 1.275 / 1.285 (>= 0.80); pocket + 0.52 shell inside the box PASS; deposited path identity and walls on the P2 slice: PENDING
CHECK W1.4 box assertion 'the upper skin stays outside the box' (WR) FAIL: 24 of 11264 columns (0.05 grid) have the upper skin below Z 22.3, min 22.243 at dX [2.675, 3.175], dY [-2.175, -2.025] (by 0.057); nearest cut (pocket top 21.475, shell 21.995) is 0.248 below it and 1.247 from it in plan; box NOT widened (W-P); consequence: the P2 path reader must also hold upper-skin paths inside that corner identical -> LEAD NOTE
CONTROL P2-LOCAL-W K-BUMP 0.50 x 0.50 x 0.30 at dX +6.25 (outside the box) FAIL ['K-BUMP outside the box'] -> NEGATIVE CONTROL OK
CONTROL P2-LOCAL-W 0.50 x 0.50 through-hole in the lower skin at dX 2.65..3.15 (inside the box, outside the pocket) FAIL ['through-hole inside the box but outside the pocket']; wall to it 0.095 -> NEGATIVE CONTROL OK
CONTROL P2-LOCAL-W pocket offset 0.10 toward -Y (nearest: the 0.10 Y fit to the block datum flat) FAIL ['WR pocket offset inside the box but outside the pocket', 'block-in-pocket clearance 0.200 X / 0.000 Y < 0.20 / 0.10 (pocket off the leg axis)']; walls none within 0.52 -> NEGATIVE CONTROL OK
CONTROL P2-LOCAL-W support tip planted on the +X datum pad (pad Z 21.475 / 21.725): spread 0.250 > 0.04 FAIL -> NEGATIVE CONTROL OK
GATE G-VIS-OWNER(3D) N12-candidate FAIL bare piston 1.67 (>= 4.10)
GATE G-VIS-OWNER(3D) T3 PASS: bare piston 4.974 (>= 4.10); round OD 2.85 to Z 15.684 (>= 15.40); below-skin fitting 4.76 X x 2.96 Y (<= 4.80 x 3.00); visible flare+block height at the lowest skin corner 1.612 (<= 2.75; T1 3.77), at the highest 2.771 (INFO); px clauses NOT RUN (owner camera, G1W parts)
CONTROL G-VIS-OWNER(3D) stroke +1.70: bare 3.974 < 4.10 FAIL -> NEGATIVE CONTROL OK
CONTROL G-VIS-OWNER(3D) T1 block 4.10 x 3.84, visible 3.77: FAIL -> NEGATIVE CONTROL OK
GATE G-MESH W-T3-tube__WR.stl PASS: watertight True, volume 65.181 mm3, bodies 1
GATE G-MESH W-T3-tube__WL.stl PASS: watertight True, volume 65.181 mm3, bodies 1
GATE G-MESH W-T3-cap__WR.stl PASS: watertight True, volume 12.396 mm3, bodies 1
GATE G-MESH W-T3-cap__WL.stl PASS: watertight True, volume 12.396 mm3, bodies 1
GATE G-MESH W-T3-rod__WR.stl PASS: watertight True, volume 28.371 mm3, bodies 1
GATE G-MESH W-T3-rod__WL.stl PASS: watertight True, volume 28.371 mm3, bodies 1
GATE G-MESH W-T3-P2-pocket-void__WR.stl PASS: watertight True, volume 72.352 mm3, bodies 1
GATE G-MESH W-T3-P2-pocket-void__WL.stl PASS: watertight True, volume 72.352 mm3, bodies 1
CONTROL G-MESH T1 WL STL as handed off (try 1): watertight False, volume -98.65 FAIL -> NEGATIVE CONTROL OK
CONTROL G-MESH T3 tube WL mirrored without a winding flip: volume -65.181 FAIL -> NEGATIVE CONTROL OK
VALUES masses (rho 0.00126 g/mm3 from N12 WR-leg-lower): {"tube": {"WR": {"grams": 0.0821, "cg_body": [167.875, 31.14, 15.192]}, "WL": {"grams": 0.0821, "cg_body": [167.875, -31.14, 15.192]}}, "cap": {"WR": {"grams": 0.0156, "cg_body": [167.875, 31.14, 20.909]}, "WL": {"grams": 0.0156, "cg_body": [167.875, -31.14, 20.909]}}, "rod": {"WR": {"grams": 0.0357, "cg_body": [167.874, 31.14, 13.026]}, "WL": {"grams": 0.0357, "cg_body": [167.874, -31.14, 13.026]}}}
GATE P2-LOCAL-W T3 WL (CAD, kit-n12 Wing-L) PASS: v4 hole dX -1.105..1.095 dY -1.455..1.495; cuts PASS; fit 0.200 / 0.100; side walls none within 0.52; upper over pads 1.135, v4 roof 0.833; pad contact 1.275 / 1.285; shell in box PASS
CHECK W1.4 box assertion (WL) FAIL: upper skin min 22.243 over the box (24 columns below 22.3)
VERDICT PASS (CAD screen, try 2 of 2) with 2 W1.4 box-assertion note(s) for the lead: design gate fails 0, broken controls 0, N12-candidate passes 0; pending: critic W1.6 call, P2 slice (W boxes) + deposited W1.4/W2.7 + pad Z (W1.5), G1W slice + deposited gap/yaw/tilt, G-VIS-OWNER px
```
