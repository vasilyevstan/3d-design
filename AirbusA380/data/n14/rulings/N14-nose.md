# N14 S2/S3/S4 — nose (P1F receiver + NLG) and stand +0.70 — airframe builder

Binding: N14-lead-ruling §3/§4, N14-lead-final A4/A7, N14-lead-amend1 M1. One try per item, no git.

## Verdicts
- **Nose: PASS** (after amend1 M1). run1 failed G-VREM-N 0.155 (pre-existing N12 bay-wall remnant); conductor held F-N1; M1 applied in run2.
- **P1F: one slice, folded nose.** fore.3mf `27fcaedc86ba2b3c9c10b6c108deb0856a48f89c390a2131ed788898d0f145ab`,
  fore.gcode.3mf `a9c768460b2123637ac2fe59ccfae8d70501f56845edb37995946d049a51af37`, plate_1.gcode `62684f5e72d686dd813a537f01cf947d68c9eb854b551852ea38021c0260ffaa`
  (R14/nose/p1f/s1). Totals 21h42m02s / 241.00 g (208.65+16.36+15.99) / 192 changes (M620 count 193 = N13's 193) — cap 21:55 / 244 / 195 PASS.
  N13 was 21h41m50s / 240.92 g / 192.
- **STAND: s1 (+0.70) sliced** 1h22m36s / 21.39 g / 0 changes (cap 1:45 / 30 / 0 PASS), sliced.3mf `251b56c5…`, plate_1 `4bd61c39bb778bdc`,
  stand-print.stl `99e470d6…`; deposit at **R14/stand/s1** for gear builder 0954c504. `--column 0` reproduces s4a byte for byte (stand-print 50684ad5).

## NLG CAD (R14/nose/nlg1, n14_nlg.py) — print STLs N-cap c42ae798, N-rod 2e2df198, N-tube 7b626df7, N-yoke 3289a0e0 (go on the gear plates)
    GATE NLG-ONE-BODY PASS: tube/cap/rod/yoke bodies [1, 1, 1, 1]
    GATE G-NLG-CHROME PASS: extended chrome 3.950 in [3.70, 4.25]
    GATE G-NLG-DROP PASS: stop-to-stop travel 3.300 in [3.00, 3.50]
    GATE NLG-STRAIGHT PASS: max |dX| of the leg axis Z 3.2-13.0 (extended, CAD) 0.0000 <= 0.25 (50 stations)
    GATE G-NLG-RAKE PASS: reachable |rake| CAD axis 0.000 + guide cock 1.466 (gap 0.32 / L 12.50) + rib tolerance 0.449 (A7.1 per-side RSS) = 1.915 <= 2.0; INFO linear-sum rib tilt 0.635 -> 2.101; deposited +X wall tilt is re-read on the P1F slice
    GATE G-NLG-YAW PASS: keyed head 1.20 x 2.20 in chamber 1.52 x 2.52: max free yaw 10.15 deg (bounded; limit < 15, the keyed-vs-round predicate)
    CONTROL G-NLG-YAW round unkeyed head FAIL (as required) NEGATIVE CONTROL OK: round Ø1.20 head: yaw unbounded (90)
    GATE NLG-WALLS PASS: tube walls {'barrel': 0.52, 'sec_x': 0.52, 'sec_y': 0.52} >= 0.52; collar 0.50 = ruled 0.50 (A7.5)
    GATE G-WALL-S CAD PASS: rod/bore radial gap 0.160, head/chamber X 0.160 Y 0.160 (>= 0.12; deposited on the gear slice)
    CONTROL G-WALL-S filled mid-guide nib FAIL (as required) NEGATIVE CONTROL OK: nib 0.10 -> radial gap 0.060
    GATE NLG-CLEAR table PASS: solid overlaps none
    GATE NLG-CLEAR extended PASS: solid overlaps none
    GATE G-STATION nose PASS: axle X 24.850 (AC 24.85, ±0.25); wheel spacing (tyre volume centroids) 5.142 = A7.4 5.142 (bbox centres 5.250)
    CONTROL G-STATION N12 wheels FAIL (as required) NEGATIVE CONTROL OK: N12 nose planted 1.0 aft -> X 25.70
    GATE NOSE-STANCE CAD PASS: nose tyre bottom Z 0.0000 with the head on the cap land (N12 0.0000; table set within 0.0185)
    CONTROL NOSE-STANCE +0.08 cap spacer FAIL (as required) NEGATIVE CONTROL OK: cap land +0.08 -> rod and tyres 0.08 lower: tyre Z -0.080
    GATE G-EXTEND nose PASS: ratio min 6.432 (>= 2.0 at mu 0.40; stand pitch 9.70/10.25 ± cock 1.47; CG 5.59 below the gland, guide 12.80) [CAD masses; the deposited moving mass is read on the gear slice]
    CONTROL G-EXTEND guide L 5.5 FAIL (as required) NEGATIVE CONTROL OK: L 5.5: cock 3.33 -> rake 3.78 > 2.0 (ratio 3.41)
    GATE NLG-COMPRESS PASS: P 0.32 - 0.40(0.0522 + 0.0522) - W 0.00209 = 0.2762 N > 0 (one-tyre contact at ±2.625, guide 16.10)
    GATE NLG-CAPTIVE PASS: head 2.20 vs bore 1.52 (retained by the chamber floor ledge 0.34 per side in Y)
    CONTROL G-NLG-DROP stroke 0 FAIL (as required) NEGATIVE CONTROL OK: straight nose with stroke 0 -> drop 0.000 (fails by 3.00)
    CONTROL G-NLG-CHROME stroke 0 FAIL (as required) NEGATIVE CONTROL OK: stroke 0 -> chrome 0.650
    CONTROL G-NLG-RAKE guide L 5.5 FAIL (as required) NEGATIVE CONTROL OK: cock 3.330 + rib 0.449 = 3.779 (fails by 1.78)
    CONTROL G-NLG-RAKE N12 FAIL (as required) NEGATIVE CONTROL OK: N12 white leg axis rake 8.63 deg
    CONTROL NLG-STRAIGHT N12 FAIL (as required) NEGATIVE CONTROL OK: N12 leg dX over Z 3.2-13.0 1.89
    CONTROL G-NLG-CHROME N12 FAIL (as required) NEGATIVE CONTROL OK: N12 gland 6.423 - alloy top 7.451 = -1.028 (static, no travel)
    CONTROL G-NLG-DROP N12 FAIL (as required) NEGATIVE CONTROL OK: N12 travel 0.000
    SUMMARY gates FAIL 0, controls broken 0

## P1F nose CAD gates (run2, n14_p1f_nose.py + n14_p1f_nose_gates.py)
    GATE G-LOCAL-N PASS: N13 triangles removed 456942 / output triangles added 55368 in total; with a vertex outside the nose box X [21.5, 30.5] Y [-4.6, 4.6] Z [12.0, 28.6]: removed 0, added 0 (both 0)
    CONTROL G-LOCAL-N K-BUMP FAIL (as required) NEGATIVE CONTROL OK: vertex at body [150.92, 11.77, 10.45] moved +0.05 Z: removed 6, added 6 outside the box
    GATE G-M1-WINDOW PASS: M1 removal solid vol 1.0878 bbox [24.6, -2.6, 16.9, 27.0, 2.6, 19.88] inside X 24.6-27.0, |Y| <= 2.60, Z 16.9-19.88; overlap with |Y| >= 3.0 (bay side wall) 0.00e+00
    GATE G-INTENT-N PASS: inside the clip new white vs (N13 + fill - receiver - V cut - M1 removal): extra -5.01e-07, missing 7.83e-07 mm3 (<= 1e-3)
    CONTROL G-INTENT-N K-HOLE FAIL (as required) NEGATIVE CONTROL OK: 0.50 cube removed at body (22.0, 0, 22.0): missing 0.1250 mm3
    GATE G-WALL-N PASS: receiver wall per side {'-X': 1.5, '+X': 1.5, '-Y': 1.5, '+Y': 1.5, '+Z': 1.5} (>= 0.52 CAD; capped at 1.5 read); limiting -X 1.500
    CONTROL G-WALL-N no socket fill FAIL (as required) NEGATIVE CONTROL OK: N12 socket left open: walls {'-X': 1.5, '+X': 0.131, '-Y': 1.5, '+Y': 1.5, '+Z': 1.5} -> min 0.131
    CONTROL G-WALL-N offset void FAIL (as required) NEGATIVE CONTROL OK: receiver moved -X by 1.100 toward -X: walls {'-X': 1.5, '+X': 0.039, '-Y': 1.5, '+Y': 1.5, '+Z': 1.5} -> min 0.039
    GATE G-INSERT-N PASS: swept tube prism Z 0-27.50 vs white (minus ribs) / charcoal / alloy: [0.0, 0.0, 0.0] mm3; rib interference volume 0.1198 (crush)
    CONTROL G-INSERT-N V not cut FAIL (as required) NEGATIVE CONTROL OK: inverted V kept: 5.5626 mm3 in the path
    GATE G-RIB-N PASS: 6 rib bodies (3 per band), all material in the new white (missing 0.00e+00); interference X 0.060 Y 0.060 (0.06)
    GATE G-VREM-N PASS: min horizontal width of remnant pieces on the V-cut wall 9.900 at no sliver pieces (all remnant material survives an opening of r 0.225) (>= 0.45)
    CONTROL G-VREM-N planted 0.30 sheet FAIL (as required) NEGATIVE CONTROL OK: 0.30 x 2.0 sheet on the +Y cut wall at X 23.8, Z 17.0-18.0, read at Z 17.55 in its own region: width 0.300 (must be 0.30 +- 0.02, < 0.45); design at the same Z and region 9.900 (>= 0.45; 9.9 = no thin piece)
    GATE G-ONE-BODY PASS: bodies with volume > 1e-3: N13 1 -> 1; main body 303192.419 -> 303137.539 (d -54.8801, expected fill - cut -54.8801)
    SUMMARY P1F nose CAD gates FAIL 0, controls broken 0

## P1F nose deposited reads (s1, n14_p1f_nose_dep.py)
    INPUT s1/fore.gcode.3mf plate_1 sha256 62684f5e72d686dd813a537f01cf947d68c9eb854b551852ea38021c0260ffaa
    GATE G-INSERT-DEP-N PASS: max deposited penetration into the tube section (outside rib windows) 0.000 at body Z None (<= 0.02)
    GATE G-RIB-DEP-N PASS: rib windows (-X, +Y, -Y) deposited-inside-tube layer fraction / max interference {0: (1.0, 0.053), 1: (1.0, 0.052), 2: (1.0, 0.052)} (each >= 50 %; CAD 0.06)
    GATE G-WALL-DEP-N PASS: enclosed receiver layers 63 (with another CAD-air gap in the 8 x 8.8 crop: 0); min receiver gap to other CAD-air gap (or crop edge) 2.568 at body Z 21.855 (>= 0.45)
    CONTROL G-WALL-DEP-N K-WALL: receiver gap grown by 2.168 (min wall - 0.40) reads 0.400 < 0.45 -> FAIL (as required) NEGATIVE CONTROL OK [reader-response check only; does not test the wall itself]
    GATE G-VREM-DEP-N PASS: 49 layers Z 14.0-19.88: deposit between the V-cut gap and any other CAD-air gap within 0.75, min 9.900 at None (>= 0.45; 9.9 = the V gap is merged with the bay, no remnant)
    CONTROL G-INSERT-DEP-N N13-deposit (s1, 04da826b7c42): max penetration 1.280 at Z 19.695 -> FAIL (as required) NEGATIVE CONTROL OK

## Stand A4 TIP (n14_tip_a4.py, deposited first layer, both CGs)
    GATE TIP-A4: deposited first-layer hull 155.7 x 63.7, both CGs {'shipping-wc 161.797': 22.35, 'stress 166.775': 22.6}; min 22.35 deg (>= 18.0; 22.52 s4a INFO) -> PASS
    CONTROL TIP-A4-footprint0.60: hull scaled 0.60 about the column axis (layer z 3.92 centroid [23.75, -0.06]): {'shipping-wc 161.797': 13.03, 'stress 166.775': 13.61}; min 13.03 deg (must read <= 16.0; margin 2.97) -> FAIL (as required) NEGATIVE CONTROL OK

## Stand world and G-LIFT gates (deposit stand/s1, N12 gear-dep)
    GATE S-STAND-INPUT PASS; S-FLEX +0.1422 PASS; STRESS 0.857 MPa PASS; MASS 21.39 g (cap 30) PASS; TIP 22.35 PASS
    GATE S-AXIS: deposited seat 9.87/9.87/10.00 (s4a 10.00/10.06/10.04); world pitch 9.728..9.906 inside 9.70..10.25 -> PASS (thin low margin 0.028; disclosed)
    GATE G-STAND-PROP(ab): belly 55.95 in [54.5, 56.5]; lowest main tyre 43.67 (>= 40.5) -> PASS; controls c1 N10 / c2 +5 / c3 -3 FAIL (as required) NEGATIVE CONTROL OK
    GATE G-LIFT-PEG 0.181 >= 0.10 PASS; G-LIFT-RIBS PASS; G-LIFT-OTHER exact min 0.619 PASS; G-LIFT v3 -> PASS (L1/L2/K-BUMP controls FAIL as required)
    S-HEIGHT with the N14 gear (screen 40.77) is the gear builder's binding sweep (0954c504); the S-STAND full collision sweep and the G-LIFT K-NECK control were still running at report time (stand/s1-gates-world.log, stand/s1-glift-d-dep.log).
## G-TAILSTRIKE (n12/air/ts/g_tailstrike.py, kit-n12 e62fb58e + n12/gear/e1/prod, stand s1)
    GATE G-TAILSTRIKE: min over 9 states (pitch 9.728/9.906/10.25, hang +-0.5) +2.7174 (>= +2.00) -> PASS
    CONTROL pitch 11.25: +1.3661 -> FAIL (as required) NEGATIVE CONTROL OK
## Hand-offs
    P1F slice: nose/p1f/s1 (fore.gcode.3mf a9c76846..., plate_1 62684f5e...), 21h42m02s / 241.00 g / 192 changes (cap 21:55 / 244 / 195) PASS
    Stand deposit for gear builder 0954c504: stand/s1 (sliced.3mf 251b56c5..., stand-print.stl 99e470d6...), 1h22m36s / 21.39 g / 0 changes
## Deviations
    1. V cut starts at Z 14.0 (ruling quotes 16.9); NOSEBOX z0 12.0.
    2. Body count ignores zero-volume slivers (2346 -> 1506 shells); NBAY trim above the roof only.
    3. M1 applied in up to 3 passes; 7 residue films (area <= 0.031 mm2, width <= ~0.04) remain below reader floor and slicer resolution; fallback fill not used. VREM band widened to the cut interior (stricter).
    4. Rake 1.915 uses RSS of cock 1.466 + rib 0.449 (linear 2.101). Wheel spacing 5.142 from tyre centroids (bbox 5.250).
    5. L5.5 control fails on rake, not extend; nib control's extend leg does not fail.
    6. G-WALL-DEP-N 2.568 is a crop-edge lower bound (no other CAD air); K-WALL is a reader-response check only. G-VREM-DEP has no own deposited control (CAD sheet control covers it).
    7. Tailstrike read on kit-n12 with N12 gear (N13 g6 gear naming incompatible with the reader).
    8. New nose gear parts belong on the gear plates (gear builder); not in P1F.

## Update 04:04
    GATE S-STAND (deposited stand vs N12 gear-dep, 4 seat poses, both CGs): static min 4.580, sweep -7..stop+1 min 4.410 (mins 0.50/0.15) -> PASS
    G-LIFT K-NECK control: search finished, verdict line not yet written at the 04:20 deadline (stand/s1-glift-d-dep.log, pid 92383). Open item.

## Integration (try-2 verdict §3 + amend3)
### B1 / amend3 (b): N12-gear stand sweeps superseded
    The S-STAND sweep on the N12 gear had finished: static min 4.580, sweep min 4.410 -> PASS (N12 gear; superseded).
    The world log also read S-PRINT 46.26 deg > 45 at (60.68, 0.376) -> FAIL. s4a read 44.52. This is now INFO under amend3 Q4.
    The K-NECK control (pid 92383) and the world process (91892) were stopped at 04:39 per amend3 (b).
    S-STAND and K-NECK move to the gear builder's N14-pose integration (0954c504).
### amend3 Q4 G-LIP-OVERLAP (scripts/n14/air/n14_stand_lip.py, log stand/s1-lip-overlap.log): no re-slice
    GATE G-LIP-OVERLAP: stand deposit Z 60.0-61.5, 12 layers: max bead-edge reach beyond layer n-1 deposit 0.1674 at z 60.680 (117.565, 127.653) (centreline outside max 0.0000; w 0.3658, Outer wall) (<= 0.183 half bead; chal 0.167) -> PASS
    CONTROL G-LIP-OVERLAP-tab0.30: 0.50 x 0.50 tab planted at z 60.680, outer centreline 0.30 beyond the layer-below deposit at (117.849, 127.667): reach 0.4100 (centreline outside 0.2000) -> FAIL (as required) NEGATIVE CONTROL OK
    Reader definition, disclosed:
    - "Outline" of layer n-1 = the union of its beads (half LINE_WIDTH, round caps and joins) with the interior holes filled.
    - Reach = w/2 + signed distance of each centreline point to that outline, sampled every 0.02 mm, including G2/G3 arcs.
    - Two definition defects were fixed before this reading; the threshold was never changed.
      1. Open sparse-infill gaps counted as outline: infill bridging its own gaps read 0.55.
      2. Flat bead caps opened a false notch at every seam: vertical walls read w/2 = 0.21.
    - The final value agrees with the challenger's independent 0.167.

### Kit kit-n14 (as built; FINAL NO-GO; the ready-to-ship option, kept in R14 only)
    The pack script is scripts/n14/kit/pack_n14.sh. It is one command.
    G1W or G1A can be swapped by setting G1W_SRC/G1W_PLATE and GEAR_HASHES, with a new TAG.
    Kit: R14/kit/kit-n14.gcode.3mf, sha256 0f4f5405f61384c0494fca04b02367c62c2a2643560a6367c91949c163add862
    Plates (9; C1 was not delivered and is not packed):
    - P1F: s1, 62684f5e
    - P1A: kit-n12, 39acff1c
    - P2: N13, 7a887ef7
    - P3: kit-n12, 6f5341ca
    - G1W: 70072fe6
    - G1A: 1b218bb8
    - STAND: c070 s1, 4bd61c39
    - P0W: 3c344fdf
    - P0A: b7ada2b5
    GATE K-PLATE: 9 packed gcodes == source == gated release sha: PASS
    GATE K-RECIPE: source override digests {'P1F': '0e2bf49cd7f9', 'P1A': '2571333f4f47', 'P2': 'ee327457c1cf', 'P3': 'abec79815ffc', 'G1W': '8dfa393c13e9', 'G1A': '8dfa393c13e9', 'STAND': 'd2e6ec4ae97f', 'P0W': '8dfa393c13e9', 'P0A': '8dfa393c13e9'}: PASS
    GATE K-PACK: every plate's packed model_settings/slice_info records, plate json, md5, thumbnails, filament_sequence == re-derived from source AND == frozen release digest (kit-n14-packrec.json): PASS
    CONTROL K-PACK-P1F-ms-maps4444: gcode frozen True -> [('P1F', 'K-PACK model_settings plate record'), ('P1F', 'K-PACK frozen release digest')] FAIL (as required) NEGATIVE CONTROL OK
    CONTROL K-PACK-P1A-si-maps4444: gcode frozen True -> [('P1A', 'K-PACK slice_info plate record'), ('P1A', 'K-PACK frozen release digest')] FAIL (as required) NEGATIVE CONTROL OK
    CONTROL K-PACK-P2-object-removed: gcode frozen True -> [('P2', 'K-PACK slice_info plate record'), ('P2', 'K-PACK frozen release digest')] FAIL (as required) NEGATIVE CONTROL OK
    CONTROL K-PACK-P3-used_g+1: gcode frozen True -> [('P3', 'K-PACK slice_info plate record'), ('P3', 'K-PACK frozen release digest')] FAIL (as required) NEGATIVE CONTROL OK
    CONTROL K-PLATE-staleStand: gcode frozen True -> [('STAND', 'K-PLATE'), ('STAND', 'K-RECIPE'), ('STAND', 'K-PACK slice_info plate record,plate_7.png,plate_7_small.png,top_7.png,plate_no_light_7.png')] FAIL (as required) NEGATIVE CONTROL OK
    CONTROL K-PACK-object-injected: gcode frozen True -> [('KIT', 'K-PACK print-only archive carries 1 editable <object> records')] FAIL (as required) NEGATIVE CONTROL OK
    KIT-CHAIN-DONE bad=[] controls_ok=6/6
    GATE KIT-ID: 9 packed plate G-codes == release hashes from the final slices -> PASS []
    CONTROL KIT-ID-stale-P1F: packed P1F <- stale N13 member n13/air/p1f/s1/fore.gcode.3mf p1 (04da826b7c42) -> FAIL (as required) NEGATIVE CONTROL OK
    CONTROL KIT-ID-stale-STAND: packed STAND <- stale N13 member n12/air/s4/s4a/sliced.3mf p1 (c98026832589) -> FAIL (as required) NEGATIVE CONTROL OK
    CONTROL KIT-ID-stale-G1W: packed G1W <- stale N13 member n13/gear/g6/run5/sliced.3mf p1 (6b78f37eb1e3) -> FAIL (as required) NEGATIVE CONTROL OK
    KIT-ID-DONE bad=[] controls_ok=3/3
    GATE BYTE-ID kit-n14.gcode.3mf: plate G-code sha256 == kit-n12.gcode.3mf for ['P1A', 'P3'] -> PASS
    CONTROL BYTE-ID-flip: P1A byte 12019303 xor 0x01 (in memory): 00043443e7e5 vs 39acff1c96c2 -> FAIL (as required) NEGATIVE CONTROL OK
    GATE BYTE-ID kit-n14.gcode.3mf: plate G-code sha256 == kit-n13.gcode.3mf for ['P2'] -> PASS
    CONTROL BYTE-ID-flip: P2 byte 32771048 xor 0x01 (in memory): 81f9a8302db2 vs 7a887ef7d58c -> FAIL (as required) NEGATIVE CONTROL OK
    CAP P1F    21.701 h  241.00 g  191 ch  <= 21.917 h / 244.00 g / 195 -> PASS
    CAP P2      8.803 h  106.58 g    0 ch  <= 8.984 h / 108.68 g / 0 -> PASS
    CAP P3      9.326 h  127.13 g  233 ch  <= 9.417 h / 128.00 g / 235 -> PASS
    CAP STAND   1.494 h   21.39 g    0 ch  <= 1.750 h / 30.00 g / 0 -> PASS
    CAP GEAR    2.738 h   25.15 g   40 ch  <= 4.250 h / 48.00 g / 95 -> PASS
    CAP KIT    53.794 h  671.93 g  652 ch  <= 68.000 h / 920.00 g / 800 -> PASS
    GATE CAPS-N14: kit colours 4 (<= 4) ['#383C42', '#A9ADB2', '#CF263B', '#F3F1E9'] -> PASS
    CONTROL CAPS-N14-P1F-244.5g -> FAIL (as required) NEGATIVE CONTROL OK
    GATE AMS-N14: per-plate filament records in the kit palette, <= 4 colours, G-code tools in the plate's filaments: PASS []
    CONTROL AMS-N14-5th-colour -> FAIL (as required) NEGATIVE CONTROL OK
    GATE OBJ-N14: 57 plate objects: object-level extruder present; every part's effective extruder == its colour slot and in the plate's filaments -> PASS []
    CONTROL OBJ-N14-flip-gear-extruder -> FAIL (as required) NEGATIVE CONTROL OK
    GATE OBJ-SINGLE: 67 source objects, 47 single-filament: object-level extruder == the single part filament -> PASS []
    CONTROL OBJ-SINGLE-reset-to-1: -> FAIL (as required) NEGATIVE CONTROL OK
    GATE KIT-MATCH-SRC: every packed plate's source mesh == its release reference (rigid invariants 1e-6; worst 0.203 x tol) -> FAIL 1
    CONTROL KIT-MATCH-SRC-P2-vs-KBUMP: 1 parts differ, geometry 2.55 x tol -> FAIL (as required) NEGATIVE CONTROL OK
    CONTROL KIT-MATCH-SRC-P1F-vertex-0.05: fore-alloy.stl 111.4 x tol -> FAIL (as required) NEGATIVE CONTROL OK
    CONTROL KIT-MATCH-SRC-G1A-WLrod-vs-WRfork -> FAIL (as required) NEGATIVE CONTROL OK
    GATE RESLICE-COLOURS: per-object filaments and per-filament grams of the CLI re-slice == packed plate -> PASS
    CONTROL RESLICE-COLOURS-first-object-filament-1-toggled -> FAIL (as required) NEGATIVE CONTROL OK
    DEVIATION, KIT-MATCH-SRC FAIL 1 (STAND).
    - Cause: the stand-print.stl inside the sliced stand 3MF matches the c070 STL in area, volume and inertia to 1e-7 relative.
      Its facet count differs: 57284 against 57758. The non-zero facet counts are 57268 and 57266. The slicer merges near-degenerate facets on import.
    - The same check on the published N12 s4a reads the same way (56746/57356, eq False, 0.014 x tol), so this is a property of the reader, not a stale member.
    - The stand STL is byte-identical: c070 = s1 = 99e470d6. KIT-ID binds the stand G-code (4bd61c39).
    - The gate is NOT relaxed and its FAIL is disclosed.
### Blend (final, as built)
    R14/blend/AirbusA380.blend = run2 (sha256 547486b4...). Every gear object comes from gear/final.
    - Integration pose: gear-dep-int, stroke W 2.98 / B 3.10, pivot12 hangs, nose stroke 3.30.
    - Table scene: 22 tyres down (G-TABLE-22 PASS).
    - The scene that opens first is Stand.
    - G-CLIP (i) and (ii) PASS. The ctl_one_view control fails as required. (iii) reads 20 px, then 0 px on the repeat.
    - G-NO-N12 PASS. The control on the N12 blend finds 63 objects (FAIL as required).
    - The earlier draft is renamed AirbusA380-draft1.blend.
### Owner board (final no-go)
    R14/blend/board/owner-board-N14-final.png: N12 | N14 at the A6 camera and the 5 photo cameras, 2.5x gear crops, a Table render.
    The panel holds the verdict, chrome/travel/Q2/Q3, nose rake, camera RMS, every failing margin with its class, and the three owner choices.
    Composer: blend/run2/board/compose_final.py. Numbers: board-numbers-final.txt.

## Publish staging (06:03)
- R14/publish/AirbusA380/ (repo N12 layout): AirbusA380.gcode.3mf = kit-n14 0f4f5405…, AirbusA380.blend 547486b4…; stl/ 84 STL + parts.tsv/SHA256SUMS/README; editable-3mf/ 6 files; data/n14/{kit,PLATES.md,SLOT-PLATE-MAP.md,ASSEMBLY-gear.md,GATES.txt,publish-manifest.sha256}; views/n14/ (stand-ams, stand-side-ams, table-side, owner gear crop N12|N14).
- One command: scripts/n14/kit/stage_publish_n14.sh; swap: G1W_SRC=<final-a5 sliced.3mf> [G1W_PLATE=n] [GEAR_HASHES=…] → packs kit-n14a5 with all kit gates, re-extracts stl, restages.
- STAGE PASS; every control FAIL as required; KIT-GATES: the only FAIL is the disclosed KIT-MATCH-SRC STAND facet-count line (planted G1A BAD control FAIL).
- Swap path dry-run (G1W_SRC = current final, TAG=n14dry, PUB=R14/publish/dry-swap): all gates PASS, kit hash reproduced 0f4f5405 (deterministic pack).
- Deviations: no C1 plate in kit-n14; P1A/P3 STLs are byte copies of the N12 repo rows (REPO-ROWS gate); the assembly guide is a builder draft and its glue points at the tube tenon and nose cap are inferred.
