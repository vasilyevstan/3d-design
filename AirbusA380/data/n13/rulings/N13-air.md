# N13-air: P1F receiver pockets (builder report)

## Phase 1: prepare (no slice, by order)

### Located chain
- kit P1F = kit-b18 bytes = R/n10/air/a2/b15/f139c/fore.gcode.3mf (BYTE-ID plate sha 669ed9a8046c; file sha256 88631c992eb9...).
- slicer input f139c/fore.3mf (sha256 afb59f44e37a...): runf139c.sh -> build22n.sh -> AirbusA380/scripts/n10/air/a0_build.py; slice via n10/air/bslice.sh (CFFIXED_USER_HOME=R/n10/air/work/bshome BambuStudio --slice 0).
- sockets: R/n11/air/sockets/sockets.json v6 (BR axis 184.898, 13.193; mouth Z 9.85; rim skin Z 9.97-11.43).
- kit tools: AirbusA380/scripts/n12/air/kit/{a3_kit.py,kit_chain.py,byte_id.py,mkspec.py}; spec R/n12/conductor-pack/kit-inputs-n12.json; Margaret/scripts/{patch3mf.py,gcode_mass.py,plate_times.py}.

### Scripts (R/n13/air/scripts)
- n13_p1f_pocket.py: reads fore.3mf; builds a per-hand void from handoff stages (prism / loft / gable) or pocket_stl, with an optional key; cuts the white, charcoal and alloy parts with manifold3d Mesh64 in the 3MF local frame; asserts body count unchanged; enlarges Blocker-BR/BL; rewrites only the changed mesh blocks, other bytes verbatim. Stop-rule assert: the void must lie inside the amend2 box (X 184.875 +/-4.5, Y +/-13.16 +/-2.5, Z 7.0-20.5). Control options: --plant-hole, --plant-bump, --offset-void, --z2 (fallback roof).
- n13_p1f_cad_gates.py: G-LOCAL-CAD (exact triangle sets outside the boxes, both directions, plus volume deltas <= 1e-3), G-WALL-CAD (>= 0.45), G-INSTALL, G-FIT (control: s1 pocket must FAIL); --n12-as-cand baseline.
- n13_p1f_dep_gates.py: deposited G-REROUTE-P1F with a per-layer void mask and planted K-BUMP2 / K-HOLE; G-WALL-DEP and K-WALL still to add; not yet run.

### Dry runs (provisional envelope dry/handoff-provisional-v3.json, amend2 estimates)
- d1 empty void (section orientation), fixed. d2: float32 round trip broke locality (773k triangles), fixed with Mesh64. d3: STL export index bug, fixed.
- d4: void 193.3 mm3 per hand, bounds X 181.135-188.615, |Y| 11.59-14.73, Z 7.0-19.97, inside the ruled box; white removed 285.7 mm3; bodies 7609 unchanged. Gate results pending.

### Notes and deviations
- The white part is already 7609 bodies (genus -7008) in N12. The gate is "body count unchanged", not "== 1".
- R4 calls the sockets "v5"; sockets.json is already v6, so the new version is v7.
- The A2 key is provisionally at the aft end, clear of the amend2 inboard datum flat; final placement follows handoff-B.
- s1 CAD skin wall 0.483 vs 0.45: thin margin; G-WALL-DEP decides.

## air2 (N13 airframe, resumed): P1F (B v6) + P2 (W) built, sliced once each, deposited reads

Inputs:
- handoff-B: v6-final, sha256 2cd22d12d4c1e6f65683b26f23e096ceff6c4f82592f5cc3a82b3017b107a40c (pocket solids 38c4011b / a8e21c23).
  B20.status read "B20 PASS" before the slice.
- handoff-W: c3759b60681542f865721c4ffa779d838410e69c771dab6f44230992aac54fd5.

Deliverables (one slice each; BambuStudio 02.09.01.70):
- P1F: R13/air/p1f/s1/fore.gcode.3mf, sha256 ee27a449873d7171ec302dd54d2a0a65e775f07b9a1c85168adf7a3232ec7027. Kept in place for the gear
  θ_install read.
- P2: R13/air/p2/s1/P2.gcode.3mf, sha256 090c19f0ba6e092e95505df7a34f41c4c647a53d7f5244e310f77c1f09f030f2.
- P1A and P3 are not rebuilt; their kit sources are unchanged.
  - P1A = n11/air/t1/w4/T3oT1-P1A/aft.gcode.3mf (e301cffe…). Its plate_1.gcode 39acff1c… is identical to kit e62fb58e plate_2.
  - P3 = n12/air/p3/c/P3.gcode.3mf (bd5e9461…). Its plate_1.gcode 6f5341ca… is identical to kit plate_4.
  - BYTE-ID PASS.
- The kit is not packed.

Caps:

| Plate | Time | Mass | Changes | Reference | Verdict |
|---|---|---|---|---|---|
| P1F | 21h41m50s | 240.92 g | 192 | N12 21h40m18s / 240.66 g / 192 | PASS (cap ≤21:55 / 244 g / 195) |
| P2 | 8h48m09s | 106.58 g | 0 | N12 8h48m28s / 106.55 g | PASS (≤ N12 +2 %) |

The P2 mass is +0.03 g, where amend3 predicted about −0.06 g per wing. This is a deviation.

CAD (from run1):
- P2 W pockets: locality both ways, walls ≥0.52, fit and install PASS.
- Controls: N12-P2 locality PASS; skin bump, planted hole and offset void FAIL (NEGATIVE CONTROL OK).
- P1F B v6: locality and controls OK.

Deposited gate lines (logs in R13/air/dep; scripts in R13/air/scripts):
- G-REROUTE-SKIN (o1_list.py v3b):
  - P1F s1 PASS; P2 s1 PASS. N12-as-candidate PASS on both plates.
  - P1F K-BUMP2 (160.02, 12.393, 10.535) FAIL, NEGATIVE CONTROL OK. P1F K-HOLE (192.732, 16.966, 12.86) FAIL OK.
  - P2 K-BUMP (170.805, 29.023, 22.29) FAIL OK. P2 K-HOLE (170.775, 29.24, 22.25) FAIL OK.
  - The older "GATE G-REROUTE-P1F s1: FAIL" line comes from the predecessor's all-feature reader. It is superseded by the skin reader;
    internal reroutes are INFO.
- G-WALL-DEP-B20 (wall_dep.py), closed 0.52 normal band, staircase read, ≥0.45:
  - P1F s1 PASS, BR 0.521 / BL 0.521. P2 s1 PASS, WR 0.521 / WL 0.521.
  - Internal-air min is inf on both plates: there are no CAD holes within 2.5 of the pockets.
  - Controls:
    - K-DEPa groove: P1F 0.370 / 0.370 FAIL OK; P2 0.007 / 0.007 FAIL OK.
    - K-DEPb thinned skin: P1F 0.360 / 0.360 FAIL OK; P2 0.053 / 0.056 FAIL OK.
  - INFO: the h_n-band exterior read (at the sample z) is P1F 0.432 / 0.484 and P2 0.003 / 0.018. The P2 value comes from an existing
    CAD notch at Y 29.3–29.55, near the W mouth, which the interpolated skin smooths over.
  - INFO: N12-as-candidate on P1F reads 0.000 / 0.003. This is not applicable, because the candidate void overlaps the old N12 sockets.
- G-LIP-DEP P1F s1 PASS (≥45°; CAD 63.92): BR 58.73 / BL 58.71. Skin slope 29.5°, wall lean +1.8°.
  - K-LIP25 (deposited face leaned 25°): 34.07 / 34.05, FAIL OK.
- G-ROOF-DATUM P1F s1 PASS:
  - All 2162 stations per hand are Bridge. Spread 0.000; roof body 18.075 vs CAD 18.082 (−0.007).
  - Bridge end overlap min 1.063 (≥0.03). Support beads in the pocket: 0.
  - K-SUPP (support under the roof): spread 0.120, FAIL OK.
- G-PAD-DATUM-W P2 s1 PASS:
  - Seats 21.475 / 21.475 (WR) and 21.475 / 21.474 (WL); pad-to-pad 0.000 / 0.001; mean Z 21.475 vs CAD 21.475. 0 support in the pocket.
  - K-SUPP (support tip on the dx+ pad): 0.620 FAIL OK.
- G-INSTALL-W θ_install P2 s1 PASS (≤0.60°): WR 0.000°, WL 0.012°.
  - N12-pocket control (N12 P2 slice): 16.885 / 16.885, FAIL, NEGATIVE CONTROL OK.
  - One-layer bump control: 1.854 / 1.859, FAIL OK.
- B θ_install, G-LIFT, K-NECK and the functional S-STAND are gear/stand-side reads on p1f/s1 and are not run here.
- **S-STAND-DEP P1F s1: FAIL** (literal bit-identity of the stand-socket region against the N12 P1F slice).
  - 9975 of about 24.9k beads differ from layer 0.2 up: sparse infill 4167, inner wall 4665, outer wall 1108, brim 21. The cause is the
    global re-slice re-planning paths, not the B pocket; the region is disjoint from the B boxes.
  - The functional read is also FAIL by my 0.02 threshold: the deposited socket-cavity surfaces differ from N12 by a max Hausdorff 0.0212
    at layer 3.08 (body Z 11.36), with symdiff ≤ 0.067 mm² per layer. The K-SOCK control does not discriminate on the surface read, so
    that read is not sound.
  - Per the rule, there is no re-slice. The conductor/lead must decide: S-STAND (peg fit 0.187) should be re-read by the stand owner on
    p1f/s1.

Deviations:
- the handoff adapter schema;
- like-for-like body count;
- straddler locality;
- G-REROUTE read on skin paths with a 3D 1.30 mask and the run-end offset rule;
- K-HOLE relocated;
- calibration re-slices of the N12 inputs;
- the wall band follows the gear CAD reader (pocket→exterior ≤0.521 is band, so the binding minimum is the band edge);
- W θ_install read on the floor layer, with a one-layer bump control (layer quantisation);
- pad datum read as the pad-to-pad seat (min Z) and mean over the cap contact, as defined in W1.5. The all-station spread including the
  bead corners at the v4-hole edge and the pocket corner is 0.17 (INFO);
- G-LIP skin edge anchored to the bead end within 0.15 of the CAD skin crossing. At 0.4 an inter-bead gap was picked; that run read
  54.17, which also passes;
- P2 mass +0.03 g.

## kit2: kit-n13 pack (2026-12-26 16:40)

**Kit:** R13/kit/kit-n13.gcode.3mf, sha256 e58bb7d5d27aee23e959de50721e6d29a62379ed71ff6834394f5102f44411c6.
10 plates: P1F, P1A, P2, P3, G1W, G1A, STAND, C1 (cost: false), P0W, P0A. The N12 P0 plate is replaced by P0W + P0A.

**Inputs:** kit-inputs-n13.json and kit-n13-gated.json.
- P1F 04da826b7c42 (3MF ee27a449).
- P2 7a887ef7d58c (3MF 090c19f0).
- P1A, P3 and STAND are kit-n12 bytes.
- Gear from g6/run5: G1W p1, G1A p2, P0W p3, P0A p4, C1 p5.

**Totals** (from the packed slice_info):

| Row | Time (h) | Mass (g) | Changes | Cap | Result |
|---|---|---|---|---|---|
| KIT (costed plates) | 54.849 | 687.16 | 690 | 68 / 920 / 800, 4 colours | PASS, 4 colours |
| P1F | 21.697 | 240.92 | 191 | 21:55 / 244 / 195 | PASS |
| P2 | 8.803 | 106.58 | 0 | 8.984 / 108.68 / 0 | PASS |
| P3 | 9.326 | 127.13 | 233 | 9:25 / 128 / 235 | PASS |
| STAND | 1.487 | 21.35 | 0 | 1:45 / 30 / 0 | PASS |
| GEAR (G1W + G1A + P0W + P0A) | 3.803 | 40.50 | 78 | 4:15 / 48 / 95 | PASS |

C1 (0.373 h / 1.78 g) is outside the kit totals.

**Gate lines** (logs in R13/kit):
- KIT-CHAIN-DONE bad=[] controls_ok=6/6. K-PLATE, K-RECIPE and K-PACK PASS; frozen record kit-n13-packrec.json.
- BYTE-ID: P1A, P3 and STAND == kit-n12 e62fb58e, PASS. Flip control FAIL, NEGATIVE CONTROL OK.
- CAPS-N13 PASS. Control (P1F planted at 244.5 g) FAIL, OK.
- AMS-N13 PASS: every plate's filament records are in the white/charcoal/alloy/red palette, and the G-code M620 tools are within them. Control (5th colour) FAIL, OK.
- OBJ-N13 PASS on 63 plate objects: the object extruder is present, and every part's effective extruder equals its colour slot and is in the plate's filaments. Control (G1A part extruder flip) FAIL, OK.
- KIT-MATCH-SRC PASS, worst 0.203 × tol.
  - Every source mesh of P1F, P2, G1W, G1A, C1, P0W and P0A equals its release reference by rigid invariants, relative tolerance 1e-6.
  - The gear references are g6/run5/parts.json, re-hashed. P1A, P3 and STAND are covered by BYTE-ID.
  - Controls, all FAIL, OK: P2 vs K-BUMP 2.55 × tol; P1F vertex moved 0.05 mm, 111 × tol; WL-rod vs WR-fork.

**Swap for C15:**
`cd R13/kit && TAG=n13b G1A_SRC=<sliced.3mf> G1A_PLATE=<n> [P0A_SRC=.. P0A_PLATE=..] ./pack_n13.sh`
It regenerates the spec and gated JSON from the sources, packs, and runs every gate above. A dry run (TAG=swaptest) with the g6 inputs reproduced e58bb7d5 byte-identically, with all gates PASS.

**Deviations:**
1. KIT-MATCH here is the kit-time source-mesh subset (KIT-MATCH-SRC). The N12 blend-to-kit KIT-MATCH (kit_match.py via final_run) needs the N13 saved blend, print STL dir and handoff, so it runs in the step-5 publish chain.
2. KIT-MATCH-SRC tolerance was tightened from 1e-5 to 1e-6. At 1e-5 the K-BUMP control failed only on facet count; its geometry was 0.25 × tol.
3. KIT-MATCH-SRC facet count accepts either raw equality or equality of non-zero-area facets. The slicer drops the zero-area facets of the N12 bogie and CTL STLs on import.
4. OBJ INFO: 14 gear multi-part objects keep object default extruder 1 while their parts carry extruders 2/3, as in N12 e1. They print correctly, but the GUI object row shows white. The gear sources keep the names assemble_N (INFO).
5. The gear time from the packed slice_info (3.803 h) is higher than the sum in the g6 notes (3:20:04). Both are within the cap.
6. G-TAILSTRIKE (an N12 kit-level gate) was not run here. The gear plates changed, so it belongs to step 5.
7. The g7 G-COAX / W status is pending from the conductor.

## kit3: object-level filament fix (2026-12-26 16:50, metadata only)

**Finding:** no object needed a change.
- All 43 single-filament source objects already carry their part filament at object level.
- The 14 G1A/P0A objects that report object filament 1 have parts on 2 and 3: charcoal tyre plus alloy hub, a genuinely mixed object.
- Per the ruling, the mixed objects keep their per-part filaments. All 21 mixed objects are listed in gates-n13.log:
  - P1F fore;
  - P1A aft;
  - 4 P3 nacelles;
  - gear assemble_9 (parts 1/3);
  - 16 gear tyre/hub objects (parts 2/3).

**Gate lines:**
- GATE OBJ-SINGLE: 64 source objects, 43 single-filament; object-level extruder == the single part filament -> PASS.
- CONTROL OBJ-SINGLE-reset-to-1 (one alloy object reset to 1, in memory) -> FAIL, NEGATIVE CONTROL OK.

**Bambu CLI re-slice check:**
- Re-sliced G1A from the g6 source (`--slice 2`) into R13/kit/reslice-g1a.
- Per-object filaments read from the G-code extrusion blocks: 18 objects, either [2, 3] or [3]. No white anywhere.
- Per-filament grams are equal: 5.10 g charcoal, 7.88 g alloy.
- GATE RESLICE-COLOURS -> PASS. CONTROL (first object's filament 1 toggled) -> FAIL, OK.
- The re-slice G-code bytes differ (9b84460e vs a9a704e6; INFO). The re-slice is not packed.

**Kit:** no metadata change was needed, so there was no repack. kit-n13 stays at e58bb7d5d27aee23e959de50721e6d29a62379ed71ff6834394f5102f44411c6.
- All plate G-code is unchanged.
- KIT-CHAIN, BYTE-ID, CAPS, AMS, OBJ, OBJ-SINGLE and KIT-MATCH-SRC re-ran PASS, with all controls OK.

**pack_n13.sh** now also runs the G1A CLI re-slice colour check (reslice-$TAG.log). A dry run with TAG=swaptest2 reproduced e58bb7d5 byte-identically, all PASS.
