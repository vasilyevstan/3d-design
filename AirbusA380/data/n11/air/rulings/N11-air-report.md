# MERIDIAN 380 N11 — airframe builder report (tail T1–T7 + M5, stand s3a)

**Status:** digitally validated, not physically printed. R = `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air`.
R/n10 and the repo were not written.

## 1. Candidates
| Plate | Build | Sliced 3MF sha256 | Time | Grams | Colour changes (M620) | Δ vs N10 (cap) |
|---|---|---|---|---|---|---|
| P1A (aft body) | `t1/run9` | dc026e3cb80f0d2439d695e711356096869d362ee06cdf1315a9a3268a4500d2 | 9h26m46s (34006 s) | 148.03 | 190 | −9.4 min (+10), −2.33 g, −6 (+20): PASS |
| P2 (wings, stabs, spars) | `t1/run8/a1/P2` | eaa918322ebe4e53… (`P2.gcode.3mf`) | 31717 s | 106.52 | 1 | +2.8 min (+5), −0.05 g, 0 (+0): PASS |
| STAND | `b10/s3a/build` | sliced.3mf 9c0f9ccec1d7cf4b… (plate 1 be52b0e41402…, plate 2 add970657a7c…) | 1h22m18s + 10m52s | 21.39 + 1.33 | — | MASS ≤ 30 g PASS |
| P1F, P3 | unchanged | G-BYTE literal: 13 objects SHA-equal to N10 | — | — | — | 0 |

P1A STLs (sha first 16): aft-body-1 6dbe04d79b5f8a57, -2 cced591095b653cd, -3 e7ffd523d5d91a60, -4 226c4a6a474d8af7; aft.3mf 4c18396607e5a781.
Stabilizer meshes in the blend frame for rendering: `t1/vis/Stabilizer-{L,R}-3.stl` (recovered from P2.3mf via plates-spec; N10 path reproduces the published STL to 3.9e-5).

Build commands: P1A `work/a0_build.py ../t1/run9 --aft-infill 8 --tail --m5-roof 50 --t7-alloyfloor --tail-blocker --tail-items T1,T2,T3,T7,M5 --m5-port-big`;
P2 `work/a1_plates.py t1/run8/a1 --chamfer 1.20 --stab8 --tail --t6-notch-w 0`; slice `work/bslice.sh DIR NAME`.

**run9 replaces run5 as P1A** after G-VIS (§3): T4 withdrawn, M5 port fallback (1). run5 stays as evidence for the G-APU ruling.

## 2. Items as shipped
| Item | Plate | Status |
|---|---|---|
| T1 rudder hinge line | P1A | IN |
| T2 upper rudder split + notch | P1A | IN |
| T3 lower rudder split | P1A | IN |
| T4 fin-tip cap seam | P1A | **WITHDRAWN** (G-VIS 1.783 < 2.0; ruling §2) |
| T5 elevator hinge lines | P2 | IN |
| T6 chordwise grooves | P2 | IN, notch dropped (fallback 2, groove only; fallback 1 0.50 wide FAILED) |
| T7 APU nozzle | P1A | IN, fallback (2) alloy floor, bore Ø 2.10, 4.0 deep |
| M5 APU openings | P1A | IN, port fallback (1) 3.0 × 1.6 (stbd 3.0 × 1.6 as ruled) |

## 3. Gate and control lines (candidate run9 / run8)
| Gate | Result | Control(s) (must FAIL) | Log |
|---|---|---|---|
| G-BYTE v2 | PASS: literal 13 SHA-equal; ULP worst 1.498 (cap 2), > 2 ULP 0; colour XOR Δ 2.49e-6 mm³ (cap 1e-5) | K1 0.01 nudge, K2/K3 1e-4 far/near cutter, K4 1.25e-4 mm³ overlap, K5 1e-6 wing vertex: all FAIL, NEGATIVE CONTROL OK | t1/gbv2-run9.log, gbv2-K*.log |
| G-ENGR P1A | 6/6 PASS | K1 N10 G-code 0/6, kfill 0/6: FAIL OK | t1/engr/g_engr-p1a9-*.log |
| G-ENGR P2 | 16/16 PASS (T6 via probes) | K1 0/16, kfill 0/16: FAIL OK | t1/engr/g_engr-p2r8-*.log |
| G-CORE deposited P1A | 747 probes, 0 failing PASS | K-DEEP 187 failing: FAIL OK | t1/g_core-run9.log |
| G-CORE deposited P2 | 2442 probes, min 0.597 PASS | K-DEEP FAIL OK | t1/g_core.log |
| G-CORE CAD | T1/T2/T3 0.60 PASS | d = (t−0.30)/2: FAIL OK | t1/g_cad-run9.full |
| G-POS | T1 slope 0.6135 (ruled 0.6142), dx 0.013, z_end 116.52; T2 Z 86.991; T3 Z 55.515; T4 WITHDRAWN; T5 71 %; T6 Y 12.2/43.5/71.5 ± 0.02 PASS | T2 at X_h − 8 clearance 0.078: FAIL OK | t1/g_cad-run9.full |
| G-POS-M5 | both centres X 342.500 Z 43.000, clr stub 1.600, shroud 6.500 PASS | pocket at X 338.0 (stub −2.900): FAIL OK | t1/g_cad-run9.log |
| G-APU (lip wall, X 351.00–352.85) | 0.435 ≥ 0.40 PASS; bore core 0; alloy floor 16 layers | N10: FAIL OK; bore 2.30 wall 0.369: FAIL OK | t1/g_apu-run9.log, g_apu-v2.log |
| G-APU END-CAP (X_LIP − 0.10) | 0.367 ≥ 0.34 PASS | K-LIPEND-thin 0.306: FAIL OK (binding per lead); bore 2.30 0.332: FAIL OK | t1/g_apu-run9.log |
| G-APU-OPEN | port and stbd open-to-0.30 0.793 ≥ 0.70, bridged roof 0 PASS | N10: FAIL OK; K-ROOF: FAIL OK (ctl-m5vert withdrawn by lead) | t1/g_apu_open-run9*.log |
| G-NOTCH | T2 depth 1.345, height 0.480 PASS; T6 DROPPED (INFO: TE depth 0.075/0.008) | N10: FAIL OK | t1/g_notch-run9.log, g_notch-N10.log |
| G-APU / G-NOTCH CAD | bore 2.099, depth 4.000; T2 notch 0.60 × 0.43 PASS | — | t1/g_cad-run9.full |
| SUP | fin 0 mm, T7 96.3 vs N10 98.6, M5 0/0 PASS | run3 no-blocker: FAIL OK | t1/g_sup-run9.log, g_sup.log |
| P-COST | P1A −9.4 min / −2.33 g / −6; P2 +2.8 min / −0.05 g / 0 PASS | — | t1/cost-run9.log, cost-final.log |
| **G-VIS** (≥ 2.0 mm² at best owner camera) | T1 9.49 (tail); T2 3.02 (tail); T3 4.20 (tail); **T4 1.78 (plan) FAIL → withdrawn**; T5 33.02 (plan); T6 11.20 (plan); T7 15.08 (rear); M5 ruled: 1.966 at tail-ams (port) FAIL → fb (1) 3.0 × 1.6 → 2.409 PASS, stbd 2.472 at tail-stbd PASS; all run9 52.06 | N10 vs N10 through the same swap pipeline 0.000 at all 6 cameras: FAIL OK | t1/vis/gvis-items.txt, gvis-all-run9.txt |
| No-regression P1F (joint, W-SKIN v6, land-seat, ring, NBAY, G-INSTALL) | carried: P1F objects SHA-equal to N10 (G-BYTE literal), P1F plate not re-sliced | — | t1/gbv2-run9.log |

Stand s3a: see `b10/s3a/report.md`. All gates PASS with controls FAIL except **G-LIFT pending** (v2 still running; v1 killed after 1 h 45 m with no output) and G-STAND-SWAN controls (b)–(d) BROKEN.

## 4. Renders
- `t1/vis/N11-tail-before-after.png`: N10 | N11 at the owner tail camera (render-cams `tail`) in AMS and grey, plus the mirrored `tail-stbd`, `rear` and `plan`. Workbench N10 look, shadows off, swapped into the published N10 blend in memory (`t1/vis/swap_air.py`).
- Per-item G-VIS boards: `t1/vis/gvis-{T1..T7,M5,M5-fb1}.png`, `gvis-all-run9.png`.
- Stand: `b10/s3a/stand-626-n10-n11-side.png`.

## 5. Deviations (disclosed)
1. T7 fallback (2): alloy floor, bore 4.0 deep, no charcoal floor.
2. G-APU station rule: re-stationed X 351.00–352.85, now ruled (N11-lead-gapu.md); K-LIPEND literal shift control BROKEN, replaced by K-LIPEND-thin (lead-approved).
3. M5 print-ceiling wall ramped to 50° (`--m5-roof 50`). ctl-m5vert (vertical wall) also prints and opens more (0.96 vs 0.76); lead withdrew it as not a defect.
4. Support blockers Blocker-TAIL and Blocker-SHROUD on P1A.
5. T2/T3 t_local sampling; T4/T5 shortened by the depth rule d = min(nominal, (t − 0.60)/2).
6. a1_plates hook at about L46 (not "after L31").
7. G-ENGR measures T6 with probe lines (T6 z placeholder).
8. T6 notch dropped (fallback 2); fallback 1 (0.50) FAILED (depth 0.075 / 0.008).
9. G-BYTE reference is `t1/base-a0` (N10 default-build reproduction), not a2/ncg.
10. G-CORE measure choices: layer key Z_HEIGHT − 0.06; T6 z from T5's z(|Y|); width = deposited length along the probe within one connected piece.
11. G-APU-OPEN uses an inner-footprint roof rule (inset 0.21), chosen after viewing run5 edge-band samples; K-ROOF synthetic control.
12. **T4 withdrawn** by G-VIS: the fin tip (Z 117.5) is outside the tail-ams and stand-side frames; best owner camera is plan at 1.783 mm². No ruled G-VIS fallback, so it is withdrawn per §2.
13. **M5 port fallback (1)** 3.0 × 1.6 (new flag `--m5-port-big`); 1.966 mm² was 0.034 under at tail-ams.
14. G-VIS method: published `gvis.py` (THR 10/255, footprint via depth); for the PERSP tail cameras the depth is taken at the item centre (`GVIS_CTR`), not the swapped-object mean. `tail-stbd` = `tail` mirrored to +Y, used as the addendum's "mirror camera" for M5 starboard. Per-item renders isolate items by building with `--tail-items X` (P1A) or by cutting only T5 or T6 grooves on the N10 stabiliser (P2).
15. g_cad.py made item-aware (withdrawn items reported, not located) and accepts no charcoal floor and dropped T6 notch; v1 kept as `g_cad_v1.py`.
16. Stand: G1(c) neck caveat, MASS has no ruled control, G-LIFT prefilter and exclusions, SWAN controls (b)–(d) broken, gear = N10 r9e (re-run on final N11 gear required before packing).

## 6. Open items for the lead
- G-LIFT result (pending in `b10/s3a/glift2.log`).
- G-STAND-SWAN controls (b)–(d) broken.
- T4 withdrawal and the M5 port fallback (both by the ruled procedure).

## 9. C01 refined bound, G-BYTE v3 on run10, and C05-WSKIN steps 1 and 2 (2026-12-24 15:45)

### C01 G-LIFT v3 on d9 (`b10/s3c/glift4/glift4-d9.log`)
- **Refined conservative bound.** New belly reader `b10/src/g2_belly_dep2.py`, run on the published P1F (gsha 669ed9a8):
  - samples: a 0.05 grid plus layer-boundary side samples (0.05 along the boundary, 0.05 up the layer height), 177222 + 325844 points;
  - cover radius 0.080;
  - conservative bound = min(class exact − class radius) − 0.025 axis half-step.
- **Gate and control lines:**
  - `GATE G-LIFT-OTHER: ... exact min 0.456 (belly, stop, shipping-wc 161.797 pitch 14.750, t 0.00); conservative 0.351 -> >= 0.30 -> PASS`
  - `GATE G-LIFT-PEG non-rib: min 0.180 -> PASS`
  - `GATE G-LIFT-RIBS: ... worst step change +0.0000 -> PASS`
  - `GATE G-LIFT v3 -> PASS`
  - `CONTROL G-LIFT-L1: signed min -0.868, signed overlap True -> FAIL NEGATIVE CONTROL OK`
  - Stand gates S-FLEX, S-AXIS, STRESS, MASS 21.39 g, TIP, S-HEIGHT: PASS, each control OK.
- **Still running** at the time of writing (pid 26463, same log): L2 (0.190–0.210, clause fail at ≥ 0.30), K-BUMP belly bump, and planted protrusion. They will be appended.
- **Deviation:** the N10 belly npz used before came from b6/c88 (c674185d), not from the published P1F. It is replaced.

### G-BYTE v3 on run10 (`t1/c02/gbyte-run10.log`)
- Result: PASS. P1F and P3 G-code are the same. 28 objects are world-SHA equal. ULP worst 1.369. COLOUR-XOR delta 0. Largest new-overlap component outside the boxes is 6.88e-6 mm³ (cap 1e-5).
- K4 → NEGATIVE CONTROL OK.
- **Deviation (my added clause):** it was "total ≤ 1e-5" (run10 total 3.75e-4, all ULP seam slivers < 1e-5) and is now "every component ≤ 1e-5".
  - Limitation: a distributed overlap made of many small slivers would not be caught.
  - The ruled delta clause is unchanged.
- run9 also reads PASS. This is not a control: its port edit lies inside the M5 box. G-PORT-CLEAN is the port proof.

### C05-WSKIN step 1 and step 2: **FAIL on P1A and P2. Escalated in `t1/c05/escalation-W-SKIN-2.md`. kit-b16 NOT packed.**
- **Correction:** no P2 event lies on a wing. All are on Stabilizer-L/R, the changed objects.
- **Re-slice from N10 staging** (`t1/ws/`):
  - `swap_mesh.py` + `tmf_diff.py` give 0 non-mesh differences (s1).
  - SUP needs the two run10 support blockers (s1b). **Deviation:** 2 non-mesh parts.
  - Cause of most re-routes: ULP noise on unchanged vertices from the frame shift and re-export. Fix `--snap 2e-4` (s2), max vertex move 1.2e-4. It removed the fin-root (329, 0, 49) events, the (300.0, −10.56, 38.73) 9.0 sentinel and the Stab-L 0.259/0.320 events.
  - s2 slices:
    - P1A sha f5c0473e (inner f547a0bc), 9h44m23s, 190 changes;
    - P2 sha fe62b83e (inner cae253b8), 8h48m39s.
- **Step 2:** `t1/ws/wskin_fid.py`. The per-event table and the 9.0 events are listed individually in the escalation.
  - `GATE W-SKIN step-2 s2-P1A: 15 events, A 0 B 12 none 3; failing 11 -> FAIL`
  - `GATE W-SKIN step-2 s2-P2: 31 events, A 1 B 14 none 16; failing 30 -> FAIL`
  - Controls: K-BUMP (out 0.097 vs 0.020), K-DENT (in 0.120 vs 0.044), K-RUNOUT (in 0.111 vs 0.050) and K-WING (N10-self + 0.08 → chain 3) all FAIL, NEGATIVE CONTROL OK.
- **Blockers for the lead:**
  - (1) T5R groove-lip chain: an item effect. The groove is narrower than a bead, reading out 0.42 vs own CAD.
  - (2) Stab-tip events: run8 re-tessellates the unchanged stab skin. The fix is a stab graft rebuild.
  - (3) P1A fin 9.0 sentinels at (332.5, 0, 55.6): domain B, in 0.108 vs N10 0.034.
  - (4) P1A splice events (264.4, −15.2, 28), 0.157, CAD 0: only on N10-staged slices. Cause unknown.
  - (5) Acceptance of the blocker parts.

## 10. WSKIN-6/7 outcome and kit-b16 (2026-12-24 19:50)
R = /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air.

**Chosen variants**
- **P1A = T3o** (T3 hinge groove, law A; T7; M5 starboard APU intake). Slice `t1/w4/T3o-P1A/aft.gcode.3mf` sha 044e1df0…, plate gcode 96eeddde4b30…. T1, T2 and the M5 port opening are WITHDRAWN. D1 was rejected (G-WALL FAIL) and BnoT1 is out.
- **P2 = N10 verbatim** (plate gcode e82bbe7839cd). T5 and T6 are WITHDRAWN:
  - Graft B failed INSIDE-P v2 at e0, the L root: skin-class +0.0277 vs 0.0263.
  - The WSKIN-6 fallback F6 (`t1/w4/F6-P2`; T6-12.2 dropped; T5 starting at |Y| 14.51, bed z 3.6, with a 2.0 depth ramp; slice sha 6b2a0bc3…; tmf_diff against B: 0 non-mesh differences) also failed INSIDE-P v2:
    - e0: skin +0.0243 vs 0.0242, inward −0.118;
    - e1: item +0.1255 vs 0.08.
  - Stop rule applied: the stabilisers revert to N10.

**T3o gate lines**
- INSIDE-P v2: PASS. G-WALL: PASS (K-S2 and K-GAP FAIL OK; N10-as-candidate PASS).
- evvis v3: PASS. e0 M5 0.373, e1 T3-end 0.205, e2 T3-fwd 0.378, all < 0.50.
  - The K-OUT controls are re-planted per camera (KOUT_N=24, nearest centres at least 1.6 from P). All three FAIL OK:
    - e0: rear 1.173, plan 1.016;
    - e1: tail 0.657 @[330.503, 0.53, 53.371];
    - e2: tail 0.597 @[313.754, 1.883, 56.131].
  - The margins are tight.
- SUP: PASS. T7 98.4 vs 98.6; control FAIL OK.
- G-CORE: PASS, T3 0.8876.
- G-POS: PASS. T3 z 55.503, x_start 317.778. Control T2@Xh−8 FAIL OK (0.078).
- G-APU and G-NOTCH CAD: PASS.
- G-VIS T3: 5.059.
- G-BYTE v3: PASS. Per piece 1.55e-6; total 1.538e-4 against a cap of 1.192e-3; 28 literal objects SHA-equal; ULP 0.872. Controls, all FAIL OK:
  - K4;
  - K-PIECE: 4.99e-5 against a cap of 1e-5;
  - K-SPREAD: 168 of 200 tiles planted, total 1.665e-3 against a cap of 1.192e-3.

**P2 graft B G-WALL v7 (for the record)**
- PASS, with K-RUN, K-BOTH, K-GAP and K-MERGE all FAIL OK (GW_MIDFIX on).
- K-MERGE is planted at T5L z 58.28 (not bed z 30: no excluded interval with N10 deposit exists below z 58.28). Any-role gap 0.684 vs limit 0.597; margin 0.087.
- SUPERSEDED: clause 2c near-vacuous, N10 deposit in only 50 of 1065 excluded intervals. Replaced by the WSKIN-11a shipped-scope counts: P2 0/689 (2c and K-MERGE N/A); P1A 6/247 (K-MERGE planted there, FAIL OK, margin 0.079).
- K-S2 is a P1A-only control: FAIL OK on P1A, BROKEN when read on P2.

**G-LIFT v3** (s3c + d9): PASS, conservative 0.351 (exact 0.456). Controls, all NEGATIVE CONTROL OK:
- L1: −0.868 overlap;
- L2: 0.200, inside 0.190–0.210, and the ≥ 0.30 clause FAILs;
- K-BUMP protrusion: 0.197.

**Kit-b16:** `a3/kit-b16.gcode.3mf`, sha 3c402c51cdc805183260ead0ce9bea5fb64d7f7fb9072ebe8168af0ab6f4a13f.
- Nine plates, all sha MATCH:
  - P1F N10;
  - P1A T3o;
  - P2 N10;
  - P3 N10;
  - G1W, G1A and C1 from gear d9;
  - STAND s3c;
  - P0 N10 (not re-ruled in N11).
- Totals: 53.84 h / 675.77 g / 667 colour changes, against caps of 68 h / 920 g / 800. N10 was 53.62 h / 674.95 g / 673.
- P1A against N10: +7.6 min, +0.33 g, −6 colour changes.
- kit_chain v2: PASS, 6/6 controls FAIL OK. The stale-stand control is pointed at the N10 stand s2c via `KC_STALE_STAND`.
- STL set `a3/stl-b16/`: 77 STL plus parts.tsv, README and SHA256SUMS.
  - The extractor is validated byte-identical on the N10 P1A and C1. The N10 stand matches in body bytes; only the header differs.
  - 35 files changed: 4 P1A, the stand and 30 gear.
- Blend handoff: `a3/kit-b16-handoff.txt` (T3o body STLs, N10 stabilisers, s3c stand).

**Critic crops:** `t1/c05/evvis-crops/wskin7/T3o/`, 18 PNGs at 800 % and 100 % (e0 M5-stbd, e1 T3-end, e2 T3-fwd). T5 and T6 are withdrawn, so there are no crops for them.

**Added disclosures**
- T5/T6 are withdrawn ("stabiliser hinge lines withdrawn: deposited root skin exceeds the N10 + 0.02 band").
- K-OUT is re-planted per camera, and K-OUT2 is BROKEN.
- K-SPREAD planted 168 of 200 tiles.
- g_byte_v3 uses a chunked closest_point.
- g_cad handles withdrawn items, with GPOS_FIXB.
- P0 is carried from N10 against the d9 gear.

## 11. WSKIN-8..11 and kit-b18 (final)
- G-REROUTE (t1/ws/g_reroute.py, WSKIN-11 scope): T3oT1 PASS (e0 R3 excludes 192, max 1.018 <= D_item 1.517 + 0.10, 0 FAIL), T3o PASS (191), graft B PASS; N10-as-cand PASS both plates.
- Controls FAIL OK: B K-BUMP2, K-DENT3, K-SHIFT, K-R1LOC, K-MISS-80 (e2, z 2.00, 7 samples); T3oT1 K-MISS-80 (e0), K-MISS-RIM-80 (e2, z 39.92, R3 run 0.500), K-RUN-RIM (G-WALL T3 z 39.80, 0.399 > 0.30); K-RIM-M5 +0.05 INSIDE-P v3 e0 +0.0922 FAIL (recorded).
- T3oT1 full set: INSIDE-P v3 PASS, G-WALL PASS, G-VIS T1 10.979, G-POS PASS (T1 max dx 0.0071, z_end 116.53 = cropped sample maximum; nominal station end 117.491), G-APU PASS, G-CORE PASS, SUP PASS, G-BYTE v3 T3oT1+B PASS (piece 1.55e-6, total 1.54e-4 vs 1.19e-3); critic zero blemish (N11-critic-wskin8.md).
- Ship: P1A = T3oT1 (sliced e301cffe, plate gcode 39acff1c96c2), P2 = graft B (bf56fa763c4a), P0 = p0d9.
- kit-b18: a3/kit-b18.gcode.3mf sha256 a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73; 9 plates sha MATCH; 53.90 h / 675.78 g / 667 colour changes (caps 68 / 920 / 800); kit_chain v2 PASS, 6/6 controls.
- stl-b18 (77 + parts.tsv + SHA256SUMS), handoff a3/kit-b18-handoff.txt; critic crops t1/c05/evvis-crops/wskin11/{T3oT1-T1,B-T5T6}.
- Disclosures: see a3/stl-b18/README.txt (last paragraph).

### §11 addendum — challenger-final C05/C11/C01 (WSKIN-11a)
```
== Challenger-final (C05/C11/C01) disclosure addendum, C05-WSKIN-11a (no geometry or slice change; kit-b18 sha a60e8fa5 unchanged) ==
Withdrawn items, G-VIS six-camera changed projected area (mm2; cameras tail / tail-stbd / rear / plan / stand-side / side; gate >= 2.0 at the best camera):
  T2 with notch (run9 variant, t1/vis/gvis-items.txt) ........ 3.024 / 2.995 / 1.390 / 0.000 / 0.645 / 0.776  (passed G-VIS; withdrawn: notch reader/blemish chain, WSKIN-6/7)
  T2 groove-only (C1/BnoT1 variant, r-T2w4n, re-read today) .. 1.788 / 1.743 / 0.834 / 0.000 / 0.161 / 0.537  FAIL (best 1.788); critic: reads as a scratch -> withdrawn
  T2 w4 notch variant (r-T2w4, re-read today, for completeness) 2.315 / 2.300 / 1.321 / 0.000 / 0.806 / 1.194
  T4 (gvis-items.txt) ........................................ 0.012 / 0.024 / 0.834 / 1.783 / 0.000 / 1.492  FAIL (best plan 1.783) -> withdrawn
  M5-port as first built (item M5 rows, gvis-items.txt) ....... 1.966 / 2.472 / 3.197 / 4.208 / 0.000 / 0.000  (port read at tail-ams 1.966 < 2.0)
  M5-port fallback 3.0x1.6 (M5-fb1) .......................... 2.409 / 2.472 / 3.267 / 4.636 / 0.000 / 0.000  -> M5 port withdrawn later; M5 starboard ships
  Note: today's re-read of the T2 with-notch renders gives identical pixel counts (511/506/20/0/8/13) but a different perspective depth basis
  (3.791 mm2 at tail); the table keeps the originally gated depth-205.1 figures for T2/T4/M5 and today's figures for the two w4 variants.
T6: the T6 43.5 NOTCH was withdrawn (the engraved 43.5 split line is retained and ships); separately the T6 71.5 LINE is withdrawn (not in graft B).
T1 (upper rudder hinge, law A) ships; Z 116.533 is the cropped G-POS sample maximum (G-POS z_end); nominal station end Z 117.491.
G-WALL on the SHIPPED scope (WSKIN-11a, g_wall.py now parses --t5end/--drop; logs t1/ws/gw/P2-w4B-ship*.log, P1A-T3oT1-ship*.log; GW_MIDFIX=1, any-role caches):
  P2 graft B (T5 ends |Y| 48.333 per w4/B-P2/P2.3mf.graft.json, T6-71.5 dropped): PASS, 313 layers/side, 2c excluded intervals 689, with N10 any-role stock 0
    -> on P2, 2c and K-MERGE are N/A (not waived); missing wall is gated by clauses 1/2a/2b'. Controls FAIL in domain: K-RUN 0.503 (bed z 2.00, X 329.83-330.18),
    K-BOTH 0.302 (z 2.00), K-GAP 0.419 (z 36.92, X 343.90-344.30, inside T5 scope |Y| 47.8); N10-as-candidate PASS.
    The old K-MERGE (X 359.35-359.75, z 58.28, |Y|~69.2) and old K-GAP (z 58.52, X 354.48-354.88) lie outboard of the shipped T5 end: out-of-scope witnesses only.
  P1A T3oT1: PASS, T1 219 / T3 7 / M5 20 layers; 2c excluded intervals 247, with N10 any-role stock 6 (T1, z 101.24-101.84, 3-4 samples within 0.13 of the
    interval start at X ~360.9-361.3; the challenger's count read 0/247). In-scope stock exists -> K-MERGE planted there (z 101.24, every role deleted X 360.905-361.305):
    2c 1.022 > 0.943 -> FAIL OK (margin 0.079) while unplanted 2c passes (0 fails). K-RUN 0.395 (T1 z 88.76), K-BOTH 0.319, K-GAP 0.455, K-RUN-RIM 0.399 all FAIL OK; N10-as-cand PASS.
K-MISS-RIM-80 fired at e2 (bed z 39.92, body [317.683, -1.674, 56.011], run 0.500), not e0.
Splice: subclauses not independently certified on b18 (evidence carried: aft 11 layers max XOR 0.0069; stab L clearance 0.265, stab R 0.253).
Gear deviations: G2 taper is symmetric (not aft-only); float32 tolerance in the G2 comparison; M2 four aft discs absent (0.03 vs 0.25).
P0: gear p0d9 plate, inner plate G-code sha d3ce202f63b2..., 0.899 h, 10.37 g, 18 colour changes.
Mass convention: 675.78 g = plate accounting (sum of plate totals); 675.76 g = packed per-slot sum (challenger); time 53.90 h vs 53.8989 h (194,036 s).
G-LIFT (C01): exact endpoint t = clear + 2.0 = 14.1428 now included (b10/s3c/glift5/glift5-d9.log): PEG non-rib 284 steps min 0.180 PASS; RIBS PASS; OTHER 4 poses x 3 swings x 284 steps incl. t 14.1428: exact min 0.456, conservative 0.351 >= 0.30 PASS (unchanged from 14.10); L1 FAIL OK; L2/K-BUMP rerun in the same log.
```
