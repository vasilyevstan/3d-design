# N7 kit-21 integration report

Written 2026-12-23 07:44 by the u9 finisher. Work folder `n7/r1/u11b/kit21/` (tooling = kit-18 scripts renamed
kit21_*, pipeline `run_kit21.sh`); the published repo was only read (no edit, no commit).

## Result

- `out/AirbusA380.gcode.3mf`: 7 plates, sha256 `eee1ed3838b8cad8e969ad8cb7109ed5d66ef618ce6062be9f5858eabb910af7`.
  Kit **31:05:45, 417.30 g, 500 colour changes, 4 slots [1, 2, 3, 4]** (A9 s6 caps 36 h / 450.00 g / 4 slots).
  `GATE G-COST kit 31:05:45 417.30 g 500 colour changes 4 slots [1, 2, 3, 4] (caps 36:00:00 / 450.00 g / 4 slots; margin 4:54:15 / 32.70 g) -> PASS`. KIT19 PASS.
- **P1** = N6 P1 fallback `n7/t1/handoff/N6-P1-TF5/` = published N6 P1 plate unchanged (GATE P1-IDENTITY, B0). FINAL, no swap.
- **P4** = N7 u11b final stand set `n7/r1/u11b/p4` (A9 s7 fallbacks applied: V1/V3 members reverted to u8-fb2, V2 flange + V4 nose
  ship), delivered as its **reopened re-slice** (kit-17 finding #4 pattern). Kit gate reopened-vs-fixpoint PASS; u11b/p4-vs-reopened
  is the expected first-reopen finding (same cost, deposit-rule FAIL in the same layers as kit-18's fb2). G-WIDTH, G-COLOUR and
  G-JOINT re-run on the reopened bytes: PASS (G-JOINT lines identical to u11b/p4's). P4 cap (A9 s6 <= 64 / 31.0 g / 2:35) PASS.
- **P2/P3** published (B0). **P5 + P7** = N6 fb4 table set unchanged. **P6** = stand run5 (50516a36).
- Editable projects: gear `out/editable-3mf/AirbusA380-gear-P2S.3mf` (sha256 `dcf03247e561220ca4c34244a49f5f98245ee7fd8a48afe770d4bdaece5520fb`; plates P4 P5 P7) re-sliced: K-RESLICE PASS
  on all 3 plates. Airframe `out/editable-3mf/AirbusA380-P2S.3mf` (sha256 `f83b3266d7c6b4993cffc8ab430d07a4ce229c98f9cad811809e9030afa8d3dd`) is **byte-identical to kit-18's** (`f83b3266d7c6`;
  P1 P2 P3 P6 unchanged), so it was not re-sliced again: kit-18's airframe K-RESLICE evidence applies unchanged (cost rule PASS on 4,
  deposits PASS on P2 P3 P6, P1 2-layer floating-shell finding inherited from the published N6 project). K-PROJ PASS (6 controls OK).

## Plates (time / grams / colour changes from `check.log`)

| Plate | Content | Source | G-code sha (B0) | Time | Grams | Colour changes | Slots |
|---|---|---|---|---|---|---|---|
| P1 | P1 body (published N6 P1 = tail fallback N6-P1-TF5) | published `AirbusA380.gcode.3mf` plate 1 (= N6-P1-TF5, GATE P1-IDENTITY) | db980900 (kept) | 16h 28m 46s | 230.73 | 279 | [1, 2, 3, 4] |
| P2 | P2 flying surfaces (published) | published plate 2 | eb4d13c3 (kept) | 3h 44m 38s | 43.76 | 0 | [3] |
| P3 | P3 powerplants (published) | published plate 3 | 106e8fd7 (kept) | 6h 5m 53s | 83.95 | 168 | [1, 2, 3] |
| P4 | P4 stand gear set (N7 u11b final u11b/p4, reopened re-slice) | `n7/r1/u11b/p4/sliced.3mf` (u11b final, carried 023eb863) reopened re-slice `reslice/p4-reopened.3mf` | f0eaf62e (new) | 2h 10m 16s | 26.28 | 53 | [1, 2, 3] |
| P5 | P5 table set: N6 fb4 level and take-off bogies, nose wheels (published N6 P4) | published plate 4 (shipped N6 P4) | c8bb753c (kept) | 44m 24s | 3.23 | 0 | [2] |
| P6 | P6 stand 5 deg D5 and nose doors (run5) | `n7/r1/stand/run5/sliced.3mf` (50516a36) | 50516a36 (new) | 1h 39m 39s | 28.98 | 0 | [1] |
| P7 | P7 table set: N6 gear legs (published N6 P5) | published plate 5 (shipped N6 P5) | 5095ee85 (kept) | 12m 9s | 0.37 | 0 | [3] |
| **Kit** | 7 plates | | | **31:05:45** | **417.30** | **500** | [1, 2, 3, 4] |

Deviation (kept from kit-17/18, flag to the lead): the N6 fb4 table set is two shipped N6 plates - P5 = shipped N6 P4 (c8bb753c)
and P7 = shipped N6 P5 (5095ee85, legs); the N7 stand-set units are leg+bogie in one body, so the N6 table display needs both.

## Gates (verbatim)

### P1 identity (computed by `kit21_report.py`)
```
  Fuselage-1.stl: TF5 1bfcb2bd7d3c | handoff SHA256SUMS 1bfcb2bd7d3c | published tree 1bfcb2bd7d3c | published HEAD 1bfcb2bd7d3c -> identical
  Fuselage-2.stl: TF5 105ac1755bcd | handoff SHA256SUMS 105ac1755bcd | published tree 105ac1755bcd | published HEAD 105ac1755bcd -> identical
  Fuselage-3.stl: TF5 4dabf1631b8c | handoff SHA256SUMS 4dabf1631b8c | published tree 4dabf1631b8c | published HEAD 4dabf1631b8c -> identical
  Fuselage-4.stl: TF5 0daebea3de8a | handoff SHA256SUMS 0daebea3de8a | published tree 0daebea3de8a | published HEAD 0daebea3de8a -> identical
GATE P1-IDENTITY PASS: 4/4 N6-P1-TF5 STLs byte-identical to the published AirbusA380/stl STLs (working tree and git HEAD) and to t1/handoff/SHA256SUMS.txt -> kit P1 = published N6 P1 plate unchanged (B0 covers P1)
NEGATIVE CONTROL OK P1-IDENTITY: TF5 Fuselage-1 vs published Fuselage-2 -> FAIL
NEGATIVE CONTROL OK P1-IDENTITY: held t1r1 Fuselage-1 vs published Fuselage-1 -> FAIL (the held build is a different P1)
```

### K-BYTES, B0, G-SLOTS (fifth-slot mutant), G-COST / G13 incl. A9 s6 P4 cap (`check.log`)
```
CMD /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u scripts/kit21_check.py out/AirbusA380.gcode.3mf
GATE K-BYTES AirbusA380.gcode.3mf: 7 plates byte-equal to their sources (SHA-256 + stored md5), release identity (N plates, 0 objects, 0 items, 0 external meshes): PASS | sha256 eee1ed3838b8cad8e969ad8cb7109ed5d66ef618ce6062be9f5858eabb910af7
NEGATIVE CONTROL OK K-BYTES: one byte flipped in P1 / P4 (zip CRC valid), held t1r1 P1 / published N6 P4 / pre-reopen u11b/p4 P4 bytes swapped in with md5 recomputed -> FAIL on [((1,), [1]), ((4,), [4]), ('held t1r1 P1', [1]), ('u11b/p4 pre-reopen P4', [4]), ('old P4', [4])]
  P1 kit db980900  published plate 1 db980900  (kept) P1 body (published N6 P1 = tail fallback N6-P1-TF5)
  P2 kit eb4d13c3  published plate 2 eb4d13c3  (kept) P2 flying surfaces (published)
  P3 kit 106e8fd7  published plate 3 106e8fd7  (kept) P3 powerplants (published)
  P4 kit f0eaf62e  published plate 4 c8bb753c  (new) P4 stand gear set (N7 u11b final u11b/p4, reopened re-slice)
  P5 kit c8bb753c  published plate 4 c8bb753c  (kept) P5 table set: N6 fb4 level and take-off bogies, nose wheels (published N6 P4)
  P6 kit 50516a36  published plate 6 f65c4a99  (new) P6 stand 5 deg D5 and nose doors (run5)
  P7 kit 5095ee85  published plate 5 5095ee85  (kept) P7 table set: N6 gear legs (published N6 P5)
GATE B0 P1 (= N6-P1-TF5)/P2/P3 byte-equal to published c50f00ab, P5/P7 = published N6 P4/P5 (N6 table set), P4/P6 new, P4 = reopened u11b/p4 f0eaf62e, P6 = run5 50516a36 (peg proof = the A4/A5 run5-vs-N6 evidence on the same byte pair, not 'equal to N6 P6'): PASS
NEGATIVE CONTROL OK B0: one byte flipped in each kept plate, published P4 or the pre-reopen u11b/p4 in place of the new P4, P6 off by one byte, held t1r1 in place of P1 -> FAIL each: [(1, True), (2, True), (3, True), (5, True), (7, True), ('P4 = published N6 P4', True), ('P4 = pre-reopen u11b/p4', True), ('P1 = held t1r1', True), ('P6 off by one byte', True)]
SLOTS P1 metadata [1, 2, 3, 4] ['#F3F1E9', '#383C42', '#A9ADB2', '#CF263B'] | G-code header [1, 2, 3, 4] selects [1, 2, 3, 4] grams [161.15, 13.17, 24.36, 32.05] | project colours match: OK
SLOTS P2 metadata [3] ['#A9ADB2'] | G-code header [3] selects none grams [43.76] | project colours match: OK
SLOTS P3 metadata [1, 2, 3] ['#F3F1E9', '#383C42', '#A9ADB2'] | G-code header [1, 2, 3] selects [1, 2, 3] grams [54.94, 4.91, 24.1] | project colours match: OK
SLOTS P4 metadata [1, 2, 3] ['#F3F1E9', '#383C42', '#A9ADB2'] | G-code header [1, 2, 3] selects [1, 2, 3] grams [4.5, 6.81, 14.97] | project colours match: OK
SLOTS P5 metadata [2] ['#383C42'] | G-code header [2] selects none grams [3.23] | project colours match: OK
SLOTS P6 metadata [1] ['#F3F1E9'] | G-code header [1] selects none grams [28.98] | project colours match: OK
SLOTS P7 metadata [3] ['#A9ADB2'] | G-code header [3] selects none grams [0.37] | project colours match: OK
GATE G-SLOTS (A9 5.7) metadata-based active slots, consistent with G-code and project on 7 plates: PASS
PLATE P1 P1 body (published N6 P1 = tail fallback N6-P1-TF5): 16h 28m 46s 230.73 g 279 colour changes slots [1, 2, 3, 4]
PLATE P2 P2 flying surfaces (published): 3h 44m 38s 43.76 g 0 colour changes slots [3]
PLATE P3 P3 powerplants (published): 6h 5m 53s 83.95 g 168 colour changes slots [1, 2, 3]
PLATE P4 P4 stand gear set (N7 u11b final u11b/p4, reopened re-slice): 2h 10m 16s 26.28 g 53 colour changes slots [1, 2, 3]
PLATE P5 P5 table set: N6 fb4 level and take-off bogies, nose wheels (published N6 P4): 44m 24s 3.23 g 0 colour changes slots [2]
PLATE P6 P6 stand 5 deg D5 and nose doors (run5): 1h 39m 39s 28.98 g 0 colour changes slots [1]
PLATE P7 P7 table set: N6 gear legs (published N6 P5): 12m 9s 0.37 g 0 colour changes slots [3]
GATE G-COST kit 31:05:45 417.30 g 500 colour changes 4 slots [1, 2, 3, 4] (caps 36:00:00 / 450.00 g / 4 slots; margin 4:54:15 / 32.70 g) -> PASS
GATE G-COST P1 sub-cap (A5 2.3) vs published N6 P1 16h 28m 46s 230.73 g 279: +0:00:00 +0.00 g +0 changes (caps +0:30:00 / +5.50 g / +14) -> PASS
GATE G-COST P4 cap (A9 s6): 2h 10m 16s 26.28 g 53 changes (caps 2:35:00 / 31.00 g / 64) -> PASS
NEGATIVE CONTROL OK G-COST P4 cap: P4 with 65 colour changes -> FAIL; P4 at 31.01 g -> FAIL; P4 at 2:35:01 -> FAIL
NEGATIVE CONTROL OK G-COST: [('+10 g phantom plate', 'PASS', 'margin > 10 g: not discriminating'), ('phantom plate to 450.01 g (+32.71 g)', 'FAIL', 'must FAIL'), ('phantom plate to 36:00:01', 'FAIL', 'must FAIL'), ('a fifth slot', 'FAIL', 'must FAIL')]
NEGATIVE CONTROL OK G-COST P1 sub-cap: P1 + 5.51 g -> FAIL
NEGATIVE CONTROL OK G-COST/G-SLOTS fifth-slot mutant (A9 5.7, actual packed metadata, four grams columns kept): [('P6 + slot 5 in packed metadata', [1, 2, 3, 4, 5], 'cap FAIL', 'G-SLOTS FAIL'), ('P6 + slot 5 in packed metadata and G-code header', [1, 2, 3, 4, 5], 'cap FAIL', 'G-SLOTS FAIL')]
KIT19 PASS
exit 0
```

### G-COST table (`out/g-cost.md`)
| Plate | Source | Time | Grams incl. purge | Colour changes | Slots |
|---|---|---|---|---|---|
| P1 P1 body (published N6 P1 = tail fallback N6-P1-TF5) | `AirbusA380/AirbusA380.gcode.3mf` plate 1 | 16h 28m 46s | 230.73 | 279 | [1, 2, 3, 4] |
| P2 P2 flying surfaces (published) | `AirbusA380/AirbusA380.gcode.3mf` plate 2 | 3h 44m 38s | 43.76 | 0 | [3] |
| P3 P3 powerplants (published) | `AirbusA380/AirbusA380.gcode.3mf` plate 3 | 6h 5m 53s | 83.95 | 168 | [1, 2, 3] |
| P4 P4 stand gear set (N7 u11b final u11b/p4, reopened re-slice) | `reslice/p4-reopened.3mf` plate 1 | 2h 10m 16s | 26.28 | 53 | [1, 2, 3] |
| P5 P5 table set: N6 fb4 level and take-off bogies, nose wheels (published N6 P4) | `AirbusA380/AirbusA380.gcode.3mf` plate 4 | 44m 24s | 3.23 | 0 | [2] |
| P6 P6 stand 5 deg D5 and nose doors (run5) | `run5/sliced.3mf` plate 1 | 1h 39m 39s | 28.98 | 0 | [1] |
| P7 P7 table set: N6 gear legs (published N6 P5) | `AirbusA380/AirbusA380.gcode.3mf` plate 5 | 12m 9s | 0.37 | 0 | [3] |
| **Kit** | 7 plates | **31:05:45** | **417.30** | **500** | **[1, 2, 3, 4]** |

### Print file and editable projects (`sliced.log`, `gear.log`, `airframe.log`, `projcheck.log`)
```
CMD /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u scripts/kit21_sliced.py out/AirbusA380.gcode.3mf
plate 1 'P1 body (published N6 P1 = tail fallback N6-P1-TF5)' <- AirbusA380.gcode.3mf plate 1: sha MATCH db98090076df, md5 OK, time 16h 28m 46s, filament g 161.15,13.17,24.36,32.05
plate 2 'P2 flying surfaces (published)' <- AirbusA380.gcode.3mf plate 2: sha MATCH eb4d13c3d952, md5 OK, time 3h 44m 38s, filament g 43.76
plate 3 'P3 powerplants (published)' <- AirbusA380.gcode.3mf plate 3: sha MATCH 106e8fd7e89b, md5 OK, time 6h 5m 53s, filament g 54.94,4.91,24.10
plate 4 'P4 stand gear set (N7 u11b final u11b/p4, reopened re-slice)' <- p4-reopened.3mf plate 1: sha MATCH f0eaf62ebf76, md5 OK, time 2h 10m 16s, filament g 4.50,6.81,14.97
plate 5 'P5 table set: N6 fb4 level and take-off bogies, nose wheels (published N6 P4)' <- AirbusA380.gcode.3mf plate 4: sha MATCH c8bb753ccf15, md5 OK, time 44m 24s, filament g 3.23
plate 6 'P6 stand 5 deg D5 and nose doors (run5)' <- sliced.3mf plate 1: sha MATCH 50516a364845, md5 OK, time 1h 39m 39s, filament g 28.98
plate 7 'P7 table set: N6 gear legs (published N6 P5)' <- AirbusA380.gcode.3mf plate 5: sha MATCH 5095ee854cbd, md5 OK, time 12m 9s, filament g 0.37
wrote out/AirbusA380.gcode.3mf (27170380 bytes, 7 plates, P1 = published N6 P1), xml/json parse OK, no model objects, zip CRC OK
exit 0
CMD /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u scripts/kit21_gear.py out/editable-3mf/AirbusA380-gear-P2S.3mf
gear plate 1: sha f0eaf62ebf76 MATCH, md5 OK
gear plate 2: sha c8bb753ccf15 MATCH, md5 OK
gear plate 3: sha 5095ee854cbd MATCH, md5 OK
gear plate 1 objects: ['33', '38', '43', '48', '53']
gear plate 2 objects: ['2', '4', '6', '8', '10', '12', '14', '16', '18']
gear plate 3 objects: ['20', '22', '24', '26', '28']
objects 19 (gear 14 + P4 5), unique ids/UUIDs, all component paths present
project settings: gear project's; P4 source differs (besides towers) in ['raft_first_layer_expansion']
wrote out/editable-3mf/AirbusA380-gear-P2S.3mf (4356567 bytes) sha256 dcf03247e561220ca4c34244a49f5f98245ee7fd8a48afe770d4bdaece5520fb
exit 0
CMD /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u scripts/kit21_airframe.py out/editable-3mf/AirbusA380-P2S.3mf
airframe plate 1: sha db98090076df MATCH, md5 OK
airframe plate 2: sha eb4d13c3d952 MATCH, md5 OK
airframe plate 3: sha 106e8fd7e89b MATCH, md5 OK
airframe plate 4: sha 50516a364845 MATCH, md5 OK
doors mesh identical to published: True; wrote out/editable-3mf/AirbusA380-P2S.3mf (56145938 bytes) sha256 f83b3266d7c6b4993cffc8ab430d07a4ce229c98f9cad811809e9030afa8d3dd
exit 0
CMD /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u scripts/kit21_projcheck.py out/AirbusA380.gcode.3mf out/editable-3mf/AirbusA380-P2S.3mf out/editable-3mf/AirbusA380-gear-P2S.3mf
GATE K-PROJ plates: PASS (7 print plates = airframe 4 + gear 3 project plates, byte-equal, md5 OK)
GATE K-PROJ objects: PASS (airframe 13 kept object files incl. N-doors, gear 14 object files byte-equal to published N6; replaced: airframe object_13 (P6 stand))
NEGATIVE CONTROL OK K-PROJ: P1 one byte flipped in the print file -> FAIL
NEGATIVE CONTROL OK K-PROJ: gear plate 1 (P4) one byte flipped in the project -> FAIL
NEGATIVE CONTROL OK K-PROJ: gear plates 2/3 swapped -> FAIL
NEGATIVE CONTROL OK K-PROJ: published N6 airframe project in place of the kit-21 one -> FAIL
NEGATIVE CONTROL OK K-PROJ: airframe plate 4 md5 member wrong -> FAIL
NEGATIVE CONTROL OK K-PROJ: N-doors object file with its last byte changed -> FAIL
K-PROJ PASS
exit 0
```

### P4 reopened re-slice (`reslice-p4-fixpoint.log` = kit gate, `reslice-p4-vs-u9.log` = finding, `p4diff.log`)
```
INFO P4 reopen: object mesh files byte-identical u11b/p4 = reopened = fixpoint 5/5; build transforms identical True
INFO P4 reopen: Bambu CLI rewrites the per-part 'matrix' metadata on every re-open (first part translation u11b/p4 (140.01, 350.00, 27.14) -> reopened (210.02, 525.00, 40.71) -> fixpoint (280.03, 700.00, 54.28)); mesh and build unchanged, reopened vs fixpoint deposits identical (below)
CMD /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u scripts/kit21_reslice_check.py reslice/p4-reopened.3mf reslice/p4-fixpoint.3mf p4-reopened-vs-fixpoint
p4-reopened-vs-fixpoint: project 1 plates, re-slice 1 plates, compared [(1, 1)]
GATE K-RESLICE p4-reopened-vs-fixpoint plate 1->1: PASS carried 2h 10m 16s 26.28 g 53 ch | re-slice 2h 10m 16s 26.28 g 53 ch | deposits pass=True failed layers [] max symdiff 0.00000 mm2
NEGATIVE CONTROL OK K-RESLICE p4-reopened-vs-fixpoint: plate 1 with the tower expected 5 mm off -> FAIL
K-RESLICE p4-reopened-vs-fixpoint PASS
exit 0
(reslice-p4-vs-u9.log missing)
CMD /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u scripts/kit21_p4diff.py /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/u11b/p4/sliced.3mf reslice/p4-reopened.3mf
p4/sliced.3mf vs reslice/p4-reopened.3mf: layers 175 / 175, same z list True
  FAILED L1 z 0.200: footprint XOR 0.0589 mm2 | Inner wall/T1 dlen +0.013 mm dvol +0.0024 mm3 hausdorff 0.027 mm; Outer wall/T1 dlen -0.008 mm dvol -0.0009 mm3 hausdorff 0.033 mm
  FAILED L5 z 0.680: footprint XOR 0.0162 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L8 z 1.040: footprint XOR 0.0355 mm2 | Outer wall/T1 dlen +0.006 mm dvol +0.0004 mm3 hausdorff 0.032 mm
  FAILED L9 z 1.160: footprint XOR 0.0309 mm2 | Outer wall/T1 dlen +0.001 mm dvol +0.0000 mm3 hausdorff 0.026 mm
  FAILED L10 z 1.280: footprint XOR 0.0152 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L12 z 1.520: footprint XOR 0.0477 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L13 z 1.640: footprint XOR 0.0248 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L14 z 1.760: footprint XOR 0.0659 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L16 z 2.000: footprint XOR 0.1043 mm2 | Outer wall/T1 dlen +0.002 mm dvol +0.0003 mm3 hausdorff 0.025 mm
  FAILED L17 z 2.120: footprint XOR 0.0200 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L20 z 2.480: footprint XOR 0.0644 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L22 z 2.720: footprint XOR 0.0160 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L25 z 3.080: footprint XOR 0.0149 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L26 z 3.200: footprint XOR 0.0441 mm2 | Outer wall/T2 dlen +0.000 mm dvol +0.0000 mm3 hausdorff 0.026 mm
  FAILED L27 z 3.320: footprint XOR 0.0309 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L28 z 3.440: footprint XOR 0.0429 mm2 | Outer wall/T1 dlen +0.022 mm dvol +0.0010 mm3 hausdorff 0.028 mm
  FAILED L29 z 3.560: footprint XOR 0.0451 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L30 z 3.680: footprint XOR 0.0681 mm2 | Outer wall/T1 dlen +0.002 mm dvol +0.0001 mm3 hausdorff 0.025 mm
  FAILED L32 z 3.920: footprint XOR 0.0133 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L33 z 4.040: footprint XOR 0.0262 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L37 z 4.520: footprint XOR 0.0399 mm2 | Outer wall/T1 dlen -0.001 mm dvol -0.0000 mm3 hausdorff 0.027 mm
  FAILED L39 z 4.760: footprint XOR 0.0155 mm2 | Outer wall/T1 dlen -0.004 mm dvol -0.0002 mm3 hausdorff 0.031 mm
  FAILED L40 z 4.880: footprint XOR 0.0332 mm2 | Outer wall/T1 dlen +0.001 mm dvol +0.0000 mm3 hausdorff 0.026 mm
  FAILED L41 z 5.000: footprint XOR 0.0187 mm2 | Outer wall/T1 dlen +0.005 mm dvol +0.0002 mm3 hausdorff 0.030 mm
  FAILED L42 z 5.120: footprint XOR 0.0294 mm2 | Outer wall/T1 dlen -0.008 mm dvol -0.0003 mm3 hausdorff 0.031 mm
  FAILED L65 z 7.880: footprint XOR 0.0199 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L78 z 9.440: footprint XOR 0.0333 mm2 | Outer wall/T0 dlen +0.001 mm dvol +0.0000 mm3 hausdorff 0.029 mm
  FAILED L84 z 10.160: footprint XOR 0.0199 mm2 | Inner wall/T0 dlen -0.002 mm dvol -0.0001 mm3 hausdorff 0.027 mm; Outer wall/T0 dlen +0.030 mm dvol +0.0013 mm3 hausdorff 0.042 mm
  FAILED L87 z 10.520: footprint XOR 0.0148 mm2 | Inner wall/T0 dlen +0.015 mm dvol +0.0006 mm3 hausdorff 0.028 mm
  FAILED L95 z 11.480: footprint XOR 0.0443 mm2 | Inner wall/T0 dlen +0.011 mm dvol +0.0013 mm3 hausdorff 0.024 mm
  FAILED L98 z 11.840: footprint XOR 0.0119 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L100 z 12.080: footprint XOR 0.0610 mm2 | Outer wall/T0 dlen +1.063 mm dvol +0.0361 mm3 hausdorff 0.202 mm
  FAILED L104 z 12.560: footprint XOR 0.0272 mm2 | Inner wall/T0 dlen -0.003 mm dvol +0.0005 mm3 hausdorff 0.027 mm
  FAILED L111 z 13.400: footprint XOR 0.0159 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L113 z 13.640: footprint XOR 0.0200 mm2 | paths within 0.025 mm, length/volume equal
  FAILED L114 z 13.760: footprint XOR 0.0119 mm2 | paths within 0.025 mm, length/volume equal
layers failing the deposit rule: 36 [1, 5, 8, 9, 10, 12, 13, 14, 16, 17, 20, 22, 25, 26, 27, 28, 29, 30, 32, 33, 37, 39, 40, 41, 42, 65, 78, 84, 87, 95, 98, 100, 104, 111, 113, 114]
whole plate volume per feature/tool that differs by > 0.001 mm3: Inner wall/T0 +0.0030 mm3, Outer wall/T0 +0.0377 mm3
exit 0
```

### Deposit gates on the reopened P4 (`p4gates/gwidth.log`, `p4gates/gcolour.log`, `p4gates/gjoint.log` GATE/CONTROL lines)
```
GATE G-WIDTH p4-u11b-reopened PASS (0 fails)
  control (a delete a torque link) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.000 at t 0.09 layer 32 xyz [101.04, 110.0, 3.91], missing 40/44, connected False] -> NEGATIVE CONTROL OK
  control (b 0.40 spur over >= 2 layers (BTA)) on BR-stand: new fails 1 [BR-stand BTA: min 0.399 at t 0.49 layer 46 xyz [102.05, 110.0, 5.51], missing 0/119, connected True] -> NEGATIVE CONTROL OK
  control (c 0.06 root cut (lower link)) on BR-stand: new fails 1 [BR-stand torque link lower: min 0.460 at t 0.16 layer 34 xyz [101.12, 110.0, 4.04], missing 0/44, connected False] -> NEGATIVE CONTROL OK
  control (d wrong-layer-only brace landing) on BR-stand: new fails 1 [BR-stand drag brace upper: min 0.000 at t 0.35 layer 80 xyz [102.03, 110.0, 9.56], missing 4/24, connected False] -> NEGATIVE CONTROL OK
  control (e support inside the tenon) on BR-stand: new fails 1 [BR-stand support inside tenon: 0.0706 mm2 from layer (81, 9.8)] -> NEGATIVE CONTROL OK
  control (f first layer clipped 0.15) on BR-stand: new fails 6 [BR-stand first-layer tread BR-stand ax0 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax0 w- landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w+ landing 0.000 < 0.45; BR-stand first-layer tread BR-stand ax1 w- landing 0.000 < 0.45; ] -> NEGATIVE CONTROL OK
  control (h0 strand with both pads on object n-1 (positive)) on BR-stand layer 69 at (104.86, 110.0): injected spans 1, injected bad 0 [] -> POSITIVE CONTROL OK
  control (h1 pads as support on n-2 only (C04 fixture)) on BR-stand layer 69 at (104.86, 110.0): injected spans 1, injected bad 1 [{'span': 1.4, 'lands': [0.0, 0.0]}] -> NEGATIVE CONTROL OK
  control (h2 pads as object stock on n-2 only) on BR-stand layer 69 at (104.86, 110.0): injected spans 1, injected bad 1 [{'span': 1.4, 'lands': [0.0, 0.0]}] -> NEGATIVE CONTROL OK
  control (i1 travelled-return strand (run B restarts at run A's end after a travel)) on BR-stand layer 69 at (104.86, 110.0): injected spans 1, injected bad 1 [{'span': 0.5, 'lands': [0.01, 0.08]}] -> NEGATIVE CONTROL OK
  control (i0 same runs A+B continuous, no travel (positive)) on BR-stand layer 69 at (104.86, 110.0): injected spans 1, injected bad 0 [] -> POSITIVE CONTROL OK
  control (j M-f real clip: BR-stand ax0 w+ L1 island 3.752 mm2 [92.17, 112.07, 94.22, 114.05], its capsules removed: 14 beads) on BR-stand: tread 1.482 -> 0.000; new tread fails ['BR-stand ax0 w+']; other treads changed none -> NEGATIVE CONTROL OK (exactly one tread fails)
MEMGUARD done rc 0 peak RSS 0.31 GB
exit 0
GATE G-COLOUR p4-u11b-reopened PASS (0 fails)
  control (a one hub suppressed): BR-stand ax0 w+ f+: cov 58.8% centre 9.000 tread 100.0% ring alloy 0.0% -> NEGATIVE CONTROL OK
  control (b one hub on tool 2 (charcoal)): BR-stand ax0 w+ f+: cov 0.0% centre 9.000 tread 100.0% ring alloy 0.0% -> NEGATIVE CONTROL OK
  control (c a hub 0.30 off axis): BR-stand ax0 w+ f+: cov 86.0% centre 0.300 tread 100.0% ring alloy 0.0% -> NEGATIVE CONTROL OK
  control (d a tread band in alloy): BR-stand ax0 w+ f+: cov 99.7% centre 0.016 tread 0.0% ring alloy 31.6% -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on N-stand: 6 failing binding stations t 0.915..0.954; N-stand piston probe t 0.91538 (0.220 from gland, z 5.981): alloy 330/360 sampled = 91.7% < 95% (white 30 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on WR-stand: 7 failing binding stations t 0.910..0.951; WR-stand piston probe t 0.90972 (0.259 from gland, z 6.463): alloy 336/360 sampled = 93.3% < 95% (white 24 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on WL-stand: 7 failing binding stations t 0.910..0.951; WL-stand piston probe t 0.90972 (0.259 from gland, z 6.463): alloy 336/360 sampled = 93.3% < 95% (white 24 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on BR-stand: 11 failing binding stations t 0.911..0.967; BR-stand piston probe t 0.91111 (0.320 from gland, z 7.293): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
  control (e 30 deg outer-bead colour swap at t 0.94) on BL-stand: 11 failing binding stations t 0.911..0.967; BL-stand piston probe t 0.91111 (0.320 from gland, z 7.293): alloy 335/360 sampled = 93.1% < 95% (white 25 mixed 0 other 0) -> NEGATIVE CONTROL OK
MEMGUARD done rc 0 peak RSS 0.27 GB
exit 0
CONTROL G-JOINT N-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1L+) literal 0.10 bead on the wall end (positive non-bearing case: deep recess, stays 0.454..0.454 above the support line) rows [0.9]: yaw 0.05 rock 0.00 worst 0.05 deg (<=1.5) -> POSITIVE NON-BEARING CASE (not counted; see yb*)
CONTROL G-JOINT N-stand (y1L-) literal 0.10 bead on the wall end (positive non-bearing case: deep recess, stays 0.454..0.454 above the support line) rows [-0.9]: yaw 0.05 rock 0.00 worst 0.05 deg (<=1.5) -> POSITIVE NON-BEARING CASE (not counted; see yb*)
CONTROL G-JOINT N-stand (yb0) real 0.10 bead on measured bearing contact y -0.643 rows [-0.771, -0.643, -0.514]: yaw 4.87 rock 0.00 worst 4.87 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (yb1) real 0.10 bead on measured bearing contact y +0.643 rows [0.514, 0.643, 0.771]: yaw 4.96 rock 0.00 worst 4.96 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.75 rock 0.00 worst 3.75 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.66 rock 0.00 worst 3.66 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 8.89 rock 17.68 worst 8.89 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, 0.0, 0.129, 0.257]: yaw 0.05 rock 0.00 worst 0.05 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT N-stand (a) key swollen 0.123/side: clearance X -0.021 Y -0.015 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': 0.003, 'X-': 0.045, 'Y+': 0.107, 'Y-': -0.02}, clearance X 0.024 Y 0.044 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.024 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (b) 180 deg at nominal pose: sides {'X+': 0.024, 'X-': 0.015, 'Y+': 0.107, 'Y-': 0.105}, clearance X 0.019 Y 0.106 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.019 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT N-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.065 (dev -0.040) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (19.40, -1.00): seat dz -0.135 (dev -0.110) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.480, blocked ['shoulder', 'tip']), Y offset 0.297, min side gap -0.190 -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted low by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz -0.075 (dev -0.050, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT N-stand (f) A6 corrected: measured seat shifted high by 0.050 (= 0.030 + |r| 0.000 + 0.020): seat dz +0.025 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT N-stand  clearance X 0.102 Y 0.103 per side (0.06-0.12; sides X+ 0.002 X- 0.201 Y+ 0.103 Y- 0.104) | insertion free | seat dz -0.025 vs datum CAD placement -0.025 (residual +0.000, +-0.03; INFO land - CAD shoulder -0.100; shoulder stop -0.02 tip stop 0.1 pad stop None, start counts (0, 0, 0)) | tip 0.120 (>=0.10) | engagement 3.40 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.05, rock range 0.00, worst 0.05 deg (<=1.5; support contacts (y, g) [[-0.6429, 0.0027], [0.6429, 0.0017]], edge angles [-0.0453]; INFO old A3 outer hull + asin(proud/1.10) 0.05, centre proud +0.000; INFO worst single level 0.24 at z 17.50, old L/R yaw 0.12, wall range 0.007) free 5.30 (report, cap 6) | station aft +0.002 Y 0.000 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WR-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1L+) literal 0.10 bead on the wall end rows [0.915]: yaw 2.53 rock 0.00 worst 2.53 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1L-) literal 0.10 bead on the wall end rows [-0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (yb0) real 0.10 bead on measured bearing contact y -0.915 rows [-0.915, -0.784]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (yb1) real 0.10 bead on measured bearing contact y +0.784 rows [0.654, 0.784, 0.915]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.915]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 7.27 rock 13.50 worst 7.27 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 rock 0.00 worst 0.00 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT WR-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.106}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': -0.05, 'Y-': 0.106}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, 26.22): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (e) Y shift 0.30: seat dz -0.035 (dev -0.035, blocked ['tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WR-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WR-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.112 Y- 0.065) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.15, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.915, -0.01], [0.7843, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.00 at z 16.90, old L/R yaw 0.24, wall range 0.103) free 4.62 (report, cap 6) | station aft -0.010 Y 0.024 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT WL-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1L+) literal 0.10 bead on the wall end rows [0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1L-) literal 0.10 bead on the wall end rows [-0.915]: yaw 2.53 rock 0.00 worst 2.53 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (yb0) real 0.10 bead on measured bearing contact y -0.784 rows [-0.915, -0.784, -0.654]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (yb1) real 0.10 bead on measured bearing contact y +0.915 rows [0.784, 0.915]: yaw 3.65 rock 0.00 worst 3.65 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.915]: yaw 3.37 rock 0.00 worst 3.37 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.915]: yaw 3.13 rock 0.00 worst 3.13 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y2) bearing-line comparator 0.10 at the centre rows [0.0]: yaw 7.27 rock 13.50 worst 7.27 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.261, -0.131, 0.0, 0.131, 0.261]: yaw 0.00 rock 0.00 worst 0.00 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT WL-stand (a) key swollen 0.110/side: clearance X -0.020 Y -0.024 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.106, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (b) 180 deg at nominal pose: sides {'X+': -0.01, 'X-': -0.01, 'Y+': 0.106, 'Y-': -0.05}, clearance X -0.010 Y 0.028 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance -0.010 (blocked)
CONTROL G-JOINT WL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.045 (dev -0.045) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (132.54, -26.19): seat dz -0.115 (dev -0.115) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (e) Y shift 0.30: seat dz +0.045 (dev +0.045, blocked ['shoulder', 'tip']), Y offset 0.299, min side gap -0.210 -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted low by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz -0.060 (dev -0.060, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT WL-stand (f) A6 corrected: measured seat shifted high by 0.055 (= 0.030 + |r| 0.005 + 0.020): seat dz +0.050 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT WL-stand clearance X 0.090 Y 0.089 per side (0.06-0.12; sides X+ -0.010 X- 0.190 Y+ 0.065 Y- 0.112) | insertion free | seat dz -0.005 vs datum CAD placement +0.000 (residual -0.005, +-0.03; INFO land - CAD shoulder -0.120; shoulder stop 0.0 tip stop 0.21 pad stop 0.15, start counts (0, 0, 0)) | tip 0.210 (>=0.10) | engagement 2.55 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.7843, -0.01], [0.915, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.01 at z 14.70, old L/R yaw 0.25, wall range 0.102) free 4.62 (report, cap 6) | station aft -0.010 Y 0.024 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BR-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1L+) literal 0.10 bead on the wall end rows [0.9]: yaw 3.11 rock 0.00 worst 3.11 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1L-) literal 0.10 bead on the wall end rows [-0.9]: yaw 3.25 rock 0.00 worst 3.25 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (yb0) real 0.10 bead on measured bearing contact y -0.129 rows [-0.257, -0.129, -0.0]: yaw 6.39 rock 3.33 worst 6.39 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (yb1) real 0.10 bead on measured bearing contact y +0.900 rows [0.771, 0.9]: yaw 3.36 rock 0.00 worst 3.36 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.11 rock 0.00 worst 3.11 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.61 rock 0.00 worst 3.61 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y2) bearing-line comparator 0.10 at the centre rows [-0.0]: yaw 6.77 rock 13.40 worst 6.77 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.06 rock 0.00 worst 0.06 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT BR-stand (a) key swollen 0.112/side: clearance X -0.019 Y -0.035 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.01, 'X-': 0.042, 'Y+': 0.061, 'Y-': 0.042}, clearance X 0.016 Y 0.052 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.016 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (b) 180 deg at nominal pose: sides {'X+': -0.03, 'X-': 0.041, 'Y+': 0.063, 'Y-': 0.042}, clearance X 0.006 Y 0.053 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.006 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BR-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (147.02, 9.57): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (e) Y shift 0.30: seat dz -0.045 (dev +0.007, blocked ['tip']), Y offset 0.302, min side gap -0.230 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BR-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BR-stand clearance X 0.092 Y 0.077 per side (0.06-0.12; sides X+ -0.010 X- 0.195 Y+ 0.061 Y- 0.092) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.055; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.43, rock range 0.00, worst 0.43 deg (<=1.5; support contacts (y, g) [[-0.1286, -0.01], [0.9, -0.0023]], edge angles [0.4308]; INFO old A3 outer hull + asin(proud/1.10) 0.06, centre proud +0.006; INFO worst single level 0.43 at z 9.16, old L/R yaw 0.21, wall range 0.101) free 3.99 (report, cap 6) | station aft -0.010 Y 0.015 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
CONTROL G-JOINT BL-stand (fx) C05 off-centre fixture (true 1.816) rows (fixture): yaw 1.82 rock 0.00 worst 1.82 deg (<=1.5); INFO old A3 rule 0.677 deg -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1L+) literal 0.10 bead on the wall end rows [0.9]: yaw 3.18 rock 0.00 worst 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1L-) literal 0.10 bead on the wall end rows [-0.9]: yaw 3.18 rock 0.00 worst 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (yb0) real 0.10 bead on measured bearing contact y -0.900 rows [-0.9, -0.771]: yaw 3.20 rock 0.00 worst 3.20 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (yb1) real 0.10 bead on measured bearing contact y +0.900 rows [0.771, 0.9]: yaw 3.42 rock 0.00 worst 3.42 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1+) bearing-line comparator 0.10 at the wall end rows [0.9]: yaw 3.18 rock 0.00 worst 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y1-) bearing-line comparator 0.10 at the wall end rows [-0.9]: yaw 3.18 rock 0.00 worst 3.18 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y2) bearing-line comparator 0.10 at the centre rows [-0.0]: yaw 6.34 rock 12.68 worst 6.34 deg (<=1.5) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (y3) 0.10 x 0.6 recess at the centre rows [-0.257, -0.129, -0.0, 0.129, 0.257]: yaw 0.00 rock 0.00 worst 0.00 deg (<=1.5) -> POSITIVE CONTROL OK
CONTROL G-JOINT BL-stand (a) key swollen 0.114/side: clearance X -0.018 Y -0.035 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (b) wrong hand (mirror Y) at nominal pose: sides {'X+': -0.005, 'X-': 0.042, 'Y+': 0.051, 'Y-': 0.062}, clearance X 0.019 Y 0.056 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.019 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (b) 180 deg at nominal pose: sides {'X+': -0.005, 'X-': 0.041, 'Y+': 0.043, 'Y-': 0.066}, clearance X 0.018 Y 0.054 -> NEGATIVE CONTROL OK; INFO best escape (centred) min clearance 0.018 (insertable: NOT mistake-proof, README hand check)
CONTROL G-JOINT BL-stand (c) roof ledge 0.04 before the shoulder: tip -0.040, seat dz -0.115 (dev -0.063) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (d) 0.11 early boss 0.16x0.16 (0.0256 mm2) at (147.02, -9.56): seat dz -0.185 (dev -0.133) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (e) Y shift 0.30: seat dz +0.455 (dev +0.507, blocked ['shoulder', 'tip']), Y offset 0.298, min side gap -0.220 -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted low by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.148 (dev -0.096, band +-0.03) -> NEGATIVE CONTROL OK
CONTROL G-JOINT BL-stand (f) A6 corrected: measured seat shifted high by 0.073 (= 0.030 + |r| 0.023 + 0.020): seat dz -0.002 (dev +0.050, band +-0.03) -> NEGATIVE CONTROL OK
GATE G-JOINT BL-stand clearance X 0.094 Y 0.076 per side (0.06-0.12; sides X+ -0.010 X- 0.197 Y+ 0.096 Y- 0.056) | insertion free | seat dz -0.075 vs datum CAD placement -0.052 (residual -0.023, +-0.03; INFO land - CAD shoulder -0.055; shoulder stop -0.07 tip stop 0.17 pad stop None, start counts (0, 0, 0)) | tip 0.240 (>=0.10) | engagement 2.50 (>=2.0) | yaw (A9 support edges through the pushed point y 0) 0.00, rock range 0.00, worst 0.00 deg (<=1.5; support contacts (y, g) [[-0.9, -0.01], [0.9, -0.01]], edge angles [0.0]; INFO old A3 outer hull + asin(proud/1.10) 0.00, centre proud +0.000; INFO worst single level 0.53 at z 9.16, old L/R yaw 0.44, wall range 0.101) free 3.95 (report, cap 6) | station aft -0.010 Y 0.020 | (f) A6 +-(0.050+|r|) low/high both fail (OK) -> PASS
G-JOINT ALL PASS; controls ALL NEGATIVE CONTROL OK
MEMGUARD done rc 0 peak RSS 1.66 GB
exit 0
```

### Re-slice of the editable gear project (Bambu CLI; N6 rule) + airframe evidence carried from kit-18 (byte-identical project)
```
CMD /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u scripts/kit21_reslice_check.py out/editable-3mf/AirbusA380-gear-P2S.3mf reslice/gear-resliced.3mf gear
gear: project 3 plates, re-slice 3 plates, compared [(1, 1), (2, 2), (3, 3)]
GATE K-RESLICE gear plate 1->1: PASS carried 2h 10m 16s 26.28 g 53 ch | re-slice 2h 10m 16s 26.28 g 53 ch | deposits pass=True failed layers [] max symdiff 0.00035 mm2
GATE K-RESLICE gear plate 2->2: PASS carried 44m 24s 3.23 g 0 ch | re-slice 44m 24s 3.23 g 0 ch | deposits pass=True failed layers [] max symdiff 0.00898 mm2
GATE K-RESLICE gear plate 3->3: PASS carried 12m 9s 0.37 g 0 ch | re-slice 12m 9s 0.37 g 0 ch | deposits pass=True failed layers [] max symdiff 0.00677 mm2
NEGATIVE CONTROL OK K-RESLICE gear: carried plate 1 vs re-sliced plate 2 -> FAIL
NEGATIVE CONTROL OK K-RESLICE gear: plate 1 with the tower expected 5 mm off -> FAIL
K-RESLICE gear PASS
exit 0
--- kit-18 airframe (same bytes f83b3266d7c6) ---
airframe: project 4 plates, re-slice 4 plates
K-RESLICE airframe plate 1 cost: carried 16h 28m 46s 230.73 g 279 ch | re-slice 16h 28m 37s 230.73 g 279 ch (d -9 s, +0.00 g) -> PASS (cost rule only)
K-RESLICE airframe plate 2 cost: carried 3h 44m 38s 43.76 g 0 ch | re-slice 3h 44m 38s 43.76 g 0 ch (d +0 s, +0.00 g) -> PASS (cost rule only)
K-RESLICE airframe plate 3 cost: carried 6h 5m 53s 83.95 g 168 ch | re-slice 6h 5m 53s 83.95 g 168 ch (d +0 s, +0.00 g) -> PASS (cost rule only)
K-RESLICE airframe plate 4 cost: carried 1h 39m 39s 28.98 g 0 ch | re-slice 1h 39m 39s 28.98 g 0 ch (d +0 s, +0.00 g) -> PASS (cost rule only)
NEGATIVE CONTROL OK K-RESLICE airframe cost: carried plate 1 vs re-sliced plate 2 -> FAIL
K-RESLICE airframe cost PASS
exit 0
airframe-P2P3P6: project 4 plates, re-slice 4 plates, compared [(4, 4), (2, 2), (3, 3)]
GATE K-RESLICE airframe-P2P3P6 plate 4->4: PASS carried 1h 39m 39s 28.98 g 0 ch | re-slice 1h 39m 39s 28.98 g 0 ch | deposits pass=True failed layers [] max symdiff 0.80452 mm2
GATE K-RESLICE airframe-P2P3P6 plate 2->2: PASS carried 3h 44m 38s 43.76 g 0 ch | re-slice 3h 44m 38s 43.76 g 0 ch | deposits pass=True failed layers [] max symdiff 0.00000 mm2
GATE K-RESLICE airframe-P2P3P6 plate 3->3: PASS carried 6h 5m 53s 83.95 g 168 ch | re-slice 6h 5m 53s 83.95 g 168 ch | deposits pass=True failed layers [] max symdiff 0.00000 mm2
NEGATIVE CONTROL OK K-RESLICE airframe-P2P3P6: carried plate 2 vs re-sliced plate 3 -> FAIL
K-RESLICE airframe-P2P3P6 PASS
exit 0
slicer pids (reslice/pids.txt): 635 p4-reopened 07:32:02 | 672 p4-fixpoint 07:32:07 | 2710 gear-reslice 07:34:26
(tmpclean.log missing)
```

## Manifest (`out/SHA256SUMS.txt`)
```
# kit-21 SHA-256 manifest (deliverables relative to n7/r1/u11b/kit21/, sources absolute; t1r1-sliced.3mf is held, not used)
eee1ed3838b8cad8e969ad8cb7109ed5d66ef618ce6062be9f5858eabb910af7  out/AirbusA380.gcode.3mf  (27170380 bytes)
f83b3266d7c6b4993cffc8ab430d07a4ce229c98f9cad811809e9030afa8d3dd  out/editable-3mf/AirbusA380-P2S.3mf  (56145938 bytes)
dcf03247e561220ca4c34244a49f5f98245ee7fd8a48afe770d4bdaece5520fb  out/editable-3mf/AirbusA380-gear-P2S.3mf  (4356567 bytes)
c6747f4f299f8b70e097f7a512b0724c3ac2da18fb0edf87b5d7b03d4a4cbfe6  out/g-cost.md  (1079 bytes)
4e480dedeef0b49b3fe0c31636d1416c178bbe41c59260c391fb0bc195488c51  out/kit21.json  (3051 bytes)
10a45520c02c78bcf4677bf2f3b7e0acbcfd00f4910a6d46727a9b55281f9390  run_kit21.sh  (3194 bytes)
f546b86bddb8c53fe103cb9eed58da18dec6acf3138b8e3664f839ce266ac866  scripts/kit21_airframe.py  (6304 bytes)
ef16a736408361381278b64f9e9bd3e9f9ad931ffc065377227dda30aec7eb68  scripts/kit21_check.py  (17707 bytes)
a94c30125f04b7a437e77a1099416b191a36ffc58bc349353fc819100392ab32  scripts/kit21_costcmp.py  (1466 bytes)
d54ef8ad56b45c012b468fd7ce36fb19a9316f8848e6e690b529f7f769d199c4  scripts/kit21_gear.py  (10153 bytes)
962f8b4c0455a6809c89d4a677c42297ce85f1cd5c33a06862b3266c9040ffed  scripts/kit21_p4diff.py  (3340 bytes)
5821715f2076f61c893ba283a8183d1860c66966922568f5035a95092ea1a522  scripts/kit21_projcheck.py  (4559 bytes)
5e5c21e02857a61fc47eb0b3d2b723b35386d941362d7f395e8af6057bc096b3  scripts/kit21_report.py  (10992 bytes)
03483a4297be94d011585c1f608757171305b4e2dbfba2e93983a1953e467d77  scripts/kit21_reslice_check.py  (2926 bytes)
5c17a8d5f7ca667ffc11331c0a8bc3486adaa5ea0684434df169f51ee1235eb4  scripts/kit21_slice.py  (1118 bytes)
e66aa748ff290570017f95b41deec9fdf90abebef8b360c94bb322c0b8eb5123  scripts/kit21_sliced.py  (5916 bytes)
daed9c1444f2c108488acbc629f1f86ddbc1ae571c09903fef8ece368f02ab72  scripts/kit21_spec.py  (2485 bytes)
74ea799c2532e3fb297f077fe2f55e53081cfb710e025c0d40f9ce3b8587853b  scripts/kit21_tmpclean.py  (1436 bytes)
c42d940c0585be6402afc07257555a4b6ce93f7abb71a215202e80bfb5da7e67  airframe.log  (551 bytes)
8b976939cb811f8d91643393259c1558ebd068a1023638a19f4461acc25703c4  check-pass1-nodir.log  (890 bytes)
36f4b4fb4b5b90a7d26b84c92d6b86632729ab8a269b8b56e9bdde3de06ba5c8  check.log  (4932 bytes)
95c3eb7bfb3be666e78960a5dd9e83cadfbedc5338d77ec0620cc4f013a49c0e  gear.log  (811 bytes)
9b515e923816e64c81322862849de04328892ceeed14a098c36231ab8cb080f7  p4diff.log  (4485 bytes)
480c531fa7bf850e30ae001d180f19d45c523898916e2604cea6db0fee00cbff  projcheck-pass1-nodir.log  (848 bytes)
a03b395cbdc314f0f31545b41b3a2045d10cda49fe691a0a2bac03907f4b358d  projcheck.log  (989 bytes)
a50498f619eef65274327852ecf62905f0a72de2b3b5675d77c9c81af3b9d2a5  reslice-gear-slice.log  (288 bytes)
19265841d8d738b3cdc45b027309596e80ba2e93d1d5f3084e92e72c47524043  reslice-gear.log  (969 bytes)
7a0c0e50d39143d49162fa444b0cab795bcb2d593c317752534a7b5ec184b727  reslice-p4-fixpoint.log  (634 bytes)
e3f35c0815a201e669d9dce9a2f48d7c90ff6a0086af789dde4c2cfb50e0a420  reslice-p4-vs-u11b.log  (754 bytes)
cc9c2b753292f490e50a15f0c47dfbc960823cbf16a9f4a1b3e42430acdbdd0a  reslice.log  (118 bytes)
8e76206290c69999eed669e3f8366a2e9d1c02d8bb921be4cd0f2d0baf2a36ce  sliced-pass1-nodir.log  (743 bytes)
c9e5cdd1b1b3b03a2020743d39e27368818e0d8549e8d001b67a51ad53f3f868  sliced.log  (1412 bytes)
081ea020fe91d9e029b3d0089b294fe7fa17d15000e240c9be8fd338695c0860  p4gates/gcolour.log  (6343 bytes)
cb963e0f8f49e86b5a3517e516a7471be8bcaa04ff9b872b19b87088ab163ea3  p4gates/gjoint.log  (23337 bytes)
c26b84c6b7d46ef48b40cbaa2e9c053355864ae46b2cdb6d07c6469ef51d87f9  p4gates/gv4d.log  (1932 bytes)
76434f737c71bb4b5f31a00c644128cc6313fb216c3002448ea609f7c5d5bf4c  p4gates/gwidth.log  (4884 bytes)
feca11c49e9493757d8a130e489c93792fbaa822290d46b9c1db4d198f544a04  reslice/p4-reopened.3mf  (2622297 bytes)
4975882e0a5823f719cb38d3eef74d2a6a8ce6e19a28df182a18c35f1115f71e  reslice/p4-fixpoint.3mf  (2622305 bytes)
fef979eec612eec96fe5623011ee84e574164d64ce0cb8f337f2e52fbf526e6b  reslice/gear-resliced.3mf  (4258960 bytes)
43a31cc22530d86099f401a5bac8667c1f71d50488d7e576b2fea7f2791d1408  reslice/pids.txt  (77 bytes)
# sources
1bfcb2bd7d3cbe805a6004d8d286911f36cfafcafd51819f5edb69155255adbb  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5/Fuselage-1.stl  (79352184 bytes)
105ac1755bcd499f74a8c8ab586ac1d199880b55ac121bfb926e452a7d12a704  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5/Fuselage-2.stl  (4694484 bytes)
4dabf1631b8cdd21abb3124a09e022aa5a0b6b1257a0556a4b8f210f08ef6557  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5/Fuselage-3.stl  (5927884 bytes)
0daebea3de8a56588daa130aa275e6fe8dadca6f1f82571526b9bf64b1efdac9  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5/Fuselage-4.stl  (995184 bytes)
d1e1e7c26a6c067b9ba7acf8f88c3f3788f97ded763e702535a5d51660fd9182  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/SHA256SUMS.txt  (905 bytes)
89e277f6642a4a781c72f0d565f93ff2cc93dc294b427f7d89ef429d3c673351  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/t1r1-held/t1r1-sliced.3mf  (41951288 bytes)
023eb8635adc001cb4dae953218ce02938d0ea0e70a83856dddceb4ea1b157a2  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/u11b/p4/sliced.3mf  (2622247 bytes)
81801c92fcd1599bcd2ae7e504527b2ae39e0e64eb1b4ec7c1ab3041b9d77e2f  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/stand/run5/sliced.3mf  (1344160 bytes)
f83b3266d7c6b4993cffc8ab430d07a4ce229c98f9cad811809e9030afa8d3dd  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/kit18/out/editable-3mf/AirbusA380-P2S.3mf  (56145938 bytes)
2679b45b27b690adfe7d0823ced70846e185622023d0dadea10bd2d36fdb10ca  /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/kit18/out/AirbusA380.gcode.3mf  (27215310 bytes)
1bfcb2bd7d3cbe805a6004d8d286911f36cfafcafd51819f5edb69155255adbb  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/stl/Fuselage-1.stl  (79352184 bytes)
105ac1755bcd499f74a8c8ab586ac1d199880b55ac121bfb926e452a7d12a704  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/stl/Fuselage-2.stl  (4694484 bytes)
4dabf1631b8cdd21abb3124a09e022aa5a0b6b1257a0556a4b8f210f08ef6557  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/stl/Fuselage-3.stl  (5927884 bytes)
0daebea3de8a56588daa130aa275e6fe8dadca6f1f82571526b9bf64b1efdac9  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/stl/Fuselage-4.stl  (995184 bytes)
c50f00abb43f641a4c9ec27e091e0240faa8a7b10b5c775ef53916909fc8c32c  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/AirbusA380.gcode.3mf  (26417395 bytes)
12f5de88bc218db737bbb2aae25c65a99065dc4245ab8f5f21fcedbccb0af7ae  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/editable-3mf/AirbusA380-P2S.3mf  (55024512 bytes)
e57f9a2fae546f6bfd178bfa662104d70260525af9a6ae0a1de97ad14f25d4d4  /Users/stanvasilyev/projects/pet/3d_design/AirbusA380/editable-3mf/AirbusA380-gear-P2S.3mf  (1678787 bytes)
```

## Open

1. P4 = reopened u11b/p4 (first-reopen deposit-rule differences, same cost; G-WIDTH/G-COLOUR/G-JOINT PASS on the reopened bytes) -
   for the lead to accept, as for kit-18.
2. P5/P7 table-set interpretation (kept from kit-17/18).
3. Not published; README/REVIEW untouched.
