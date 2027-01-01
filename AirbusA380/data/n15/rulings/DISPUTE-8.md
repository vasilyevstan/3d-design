# DISPUTE-8 (builder, 2026-12-31 22:03 EET): G-DRIFT (F11.3), slicer re-routing outside the masks with the mesh unchanged

**Question (one).** Under F11.3 as written, G-DRIFT FAILs. The P1F mesh is unchanged outside the nose box and the F8 masks,
but two kinds of sliced roads still move:
- the tree(auto) support roads, up to 2.17 across the whole plate;
- 393 permanent infill, bridge and floating-shell roads, mostly within 7 mm of the nose box.

F11.3 sets no support clause and no fallback, and the wording differs between clauses:
- F11.3 says "P1F roads outside the nose box and the F8 masks".
- F8 says "zero new **permanent-road** change outside the masks".

What does the lead rule?
- **(a)** Does G-DRIFT stay FAIL, reported as a measured difference, with A11 not accepted on drift? This is how G-IDENT
  was ruled.
- **(b)** Or do support roads, which are removed after printing, fall outside "roads" (the F8 permanent-road reading)? If
  so, how are the 393 permanent roads ruled? They are listed by location below.

I have not taken either reading. The gate is reported FAIL in gates.log and REPORT.md. No mask was added or widened and no
threshold was changed.

## Evidence
- Log: `kit/paths-a380-drift-A5.log`. Kit `kit-n15.gcode.3mf` sha 5ba2efa8…, P1F plate 1, against N12
  `AirbusA380/AirbusA380.gcode.3mf` plate 1.
- Every failing permanent road: `kit/drift-A5-fails.json`. Every failing support road: `kit/drift-A5-fails-support.npy`
  (columns: side, body X, Y, Z, H, distance to the nearest mask, interface flag).
- First read: `kit/paths-a380-drift-A5-run1.log`. The gate numbers are identical in both reads.

**Masks used, exactly as F5/F8/F11.3 define them, body frame:**
- nose box: X 21.5–30.5, |Y| ≤ 4.6, Z 12.0–28.6;
- m1: X 119.2–127.8, |Y| 16.3–18.7, Z 19.8–20.8;
- m2: same X and Y, Z 17.00–20.80;
- m3: X 119.60–126.84, |Y| 19.40–21.75, Z 20.10–20.25.

A road is masked when it touches a box whose Z range holds the course mid-height.

**Mesh identity outside the masks holds.**
- G-LOCAL-N (`p1f/nose1-a3`): N12 triangles removed 0 and added 0 with a vertex outside the nose box.
- The F8 pad is a separate normal_part inside m2.
- So every road difference below is the slicer's, not the model's.

## Reader change (disclosed; thresholds unchanged)
**Old reader: endpoint matching.**
- Matched 3,249,550 roads; unmatched N15 161,175 and N12 161,169 (`kit/paths-a380.log`).
- `gear/run5/diag/drift.out` breaks the unmatched N15 roads down:

| Role | Unmatched |
|---|---|
| Support | 147,662 |
| Outer wall | 5,438 |
| Support interface | 3,969 |
| Inner wall | 3,412 |
| Floating vertical shell | 366 |
| Sparse infill | 226 |
| Bridge | 58 |
| Overhang wall | 31 |
| Internal solid infill | 13 |

- All of them are object id 500, the one P1F object.
- Under point sampling, those Outer-wall and Inner-wall roads lie within 0.0404 / 0.0303 of the N12 roads. Their endpoints
  differ because the slicer splits the same path into different pieces. Endpoint matching therefore counts a re-split road
  as a changed road.

**New reader (A5): point-sampled two-way Hausdorff.**
- Each road is sampled every ≤ 0.05, ends included, and the reader takes the distance to the nearest same-course road on the
  other side, in both directions.
- dE is compared on the same length, against the road nearest the midpoint (E per mm × length).
- The F11.3 limits are unchanged: ≤ 0.050 and ≤ 0.002.
- Results are split permanent (object) / support.

**Controls (lines appended below when the run ends).**
- C-DRIFT-T0.10 is the F11.3 "0.10 translation of an unchanged object" (P1F object 500, every road +0.10 X).
- C-DRIFT-OBJ-T0.10 translates permanent roads only.
- Both must fail the gate and must make the candidate-clean roles fail. Those roles are Outer, Inner and Overhang wall,
  Brim, Top and Bottom surface, and Gap infill: 826,018 roads, 0 failing, max H 0.0404.
- The F11.3 flipped-byte control is BYTE-ID-flip in `kit/byteid-n15.log`. The drift reader does not touch it:
  "CONTROL BYTE-ID-flip: P1A byte 12019303 xor 0x01 (in memory): 00043443e7e5 vs 39acff1c96c2 -> FAIL (as required)
  NEGATIVE CONTROL OK".
- S-DRIFT-SELF runs the reader on N12 against itself; it must read 0.

## Gate line (verbatim)
`GATE G-DRIFT FAIL: ... permanent (object) roads 6160412: > 0.050 655 (max 0.7649), |dE| > 0.002 86 (max 0.01812) -> FAIL;
support roads (Support/interface, tree(auto), removed after printing) 661067: > 0.050 265564 (max 2.1732), |dE| > 0.002 0
(max 0.00014) -> FAIL; raft_layers 0 / 0, tower courses 317 / 317; gap fill roads N15 126 / N12 122; structural equal`

Raft counts (0/0), the tower course counts (317/317), the per-course tower road counts and the 376 course heights are all
equal.

## (1) Support roads: 132,972 N15 + 132,592 N12 read > 0.050; none is inside an F11.3 mask
**Distance from the nearest mask box (N15):**

| Distance (mm) | Roads |
|---|---|
| 0–1 | 1,639 |
| 1–3 | 3,318 |
| 3–10 | 25,338 |
| 10–30 | 41,346 |
| ≥ 30 | 61,331 |

**By H (N15):**

| H (mm) | Roads |
|---|---|
| 0.05–0.2 | 55,731 |
| 0.2–0.5 | 50,404 |
| 0.5–1 | 24,687 |
| 1–3 | 2,150 |

- Body Z 8.42–20.06, which is the whole under-fuselage support volume.
- 3,169 of the N15 roads are support interface, the contact layer on the model underside. The largest interface move is
  2.17 at body (101.95, −3.58, 10.22), 22.5 from m-boxes. Others are 1.18 at X 214–235 (87–108 away) and 1.14 at
  (117.97, 18.78, 11.66), 5.5 from m1/m2.
- By |Y|:
  - 0–8: 51,289 (max 2.17);
  - 8–16: 32,074 (max 1.67);
  - 16–30: 49,609 (max 1.87).
- The re-route covers the whole plate, from body X 0 to 260 (N15 road counts per 20 mm bin):

| Body X | Roads | Max H |
|---|---|---|
| 20–40 | 8,970 | 1.29 |
| 40–60 | 3,411 | 1.28 |
| 60–80 | 3,304 | 1.16 |
| 80–100 | 6,601 | 1.87 |
| 100–120 | 17,697 | 2.17 |
| 120–140 | 23,261 | 1.50 |
| 140–160 | 16,603 | 1.37 |
| 160–180 | 8,310 | 1.52 |
| 180–200 | 2,652 | 0.88 |
| 200–220 | 11,057 | 1.40 |
| 220–240 | 19,453 | 1.26 |
| 240–260 | 11,650 | 1.57 |

- **Support |dE| max is 0.00014.** The support carries the same filament per mm; it only takes different branches.
- **Cause.** tree(auto) plans its branches over the whole layer stack, so a changed overhang set (the F5 receiver and the
  filled raked cavity, the F8 pad part) re-routes branches far from the change. Studio 02.09.01.70 has no setting that
  freezes the N12 tree. Any re-slice of a changed P1F re-routes it.

## (2) Permanent roads: N15 393 failing (353 on H, 40 on dE only); N12 side 348
**N15 failures by region:**

| Region (body) | Roads | Roles | H max | Z | Distance to mask |
|---|---|---|---|---|---|
| Nose, X < 21.5 (forward of the box) | 230 | FVS 149, Bridge 46, Sparse 32, Internal solid 3 | 0.730 | 17.18–22.46 | 0.0–6.3 |
| X 21.5–35 (beside/aft of the box) | 103 | Sparse 97, Bridge 6 | 0.696 | 19.22–24.74 | 0.1–7.1 |
| X 35–60 | 37 | Sparse 24 (H ≤ 0.495), FVS 13 (dE only ≤ 0.0068) | 0.495 | 19.94–50.78 | 8.7–36.7 |
| X 60–115 | 11 | Sparse 1 (H 0.217 at (97.74, −9.85, 18.62)), FVS 10 (dE only ≤ 0.0047) | 0.217 | — | 22–45 |
| X > 132 | 12 | FVS, dE only, 0.0087–0.0181 | 0.000 | 49.94 / 50.78 | 31–134 |

The X > 132 roads are long top-skin roads, L 14–153, e.g. L 14.225 at (244.27, −7.81, 50.78) with dE 0.01812 in both
directions.

**Reference-tie check (done, from `kit/drift-A5-fails.json`, 22:12).** This is not a reader tie. Each failing road's
reference is the same road in the other print: same position (H ≤ 0.0175) and the same length to 0.002. The filament
really differs.
- At (244.27, −7.81) and the neighbouring road at (244.28, −7.41), each L 14.225:
  - N15 E is 0.26481 and 0.28195;
  - N12 E is 0.28297 and 0.26492.
  The two adjacent roads have swapped flow between the prints (±6.4 %).
- The long roads (L 123–154) differ by 0.1–0.5 % per mm. For example, at (135.59, 8.84, 49.94) N15 has E 1.97973 over
  124.232 and N12 has E 1.95649 over 123.415.
So the 40 dE-only roads are a measured slicer flow difference on Floating-vertical-shell top skin, with the mesh
unchanged there. There is no reader change and no control is needed. The verdict was FAIL anyway on the 353 H roads.

**Clean roles.** Outer, Inner and Overhang walls, Top and Bottom surface, Gap infill and Brim have 0 failing roads (max H
0.0404). The outside skin of P1F is unchanged everywhere outside the masks.

## Smallest change I can see (not taken)
- **Geometry.** None outside the masks is allowed (F5 fallback: "anything outside the box needs a DISPUTE"), and inside the
  masks nothing stops the slicer re-planning bridges, infill and tree support around them.
- **Rule options for the lead:**
  - G-DRIFT stays FAIL and is reported, with the locations above.
  - Or bind F11.3 on permanent roads, as F8 does, and rule on the 393 near-nose infill/bridge/FVS roads. 333 of them are
    within 7.1 of the nose box; the other 60 are X 35–60 sparse/FVS and the dE-only top-skin roads.
