# N11 lead final ruling: A380 MERIDIAN 380, kit-b18

**VERDICT: ACCEPT**

| Item | Value |
|---|---|
| Print kit | `kit-b18.gcode.3mf`, sha256 `a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73` |
| Blend | `AirbusA380.blend`, sha256 `0f02364e9447be4920328bed9474809ddb00cb0ba198a304413f1d619238a551` |
| P1F | N10 |
| P1A | T3oT1 (T1, T3, T7, M5 starboard) |
| P2 | graft B (T5, T6) |
| P3 | N10 |
| G1W, G1A, C1 | d9 |
| STAND | s3c |
| P0 | p0d9 |

The nacelle intake plug ships as a disclosed, pre-existing item. It is candidate #1 for the next cycle. It does not block.

## 1. Own evidence (lead, 24 Dec 21:5x)

**Hashes.** I recomputed both files' sha256 with `shasum -a 256`; both match the values above.

**Per-plate G-code, read from the kit headers.**

| Plate | sha (first 12) | Estimated time | Grams | Colour changes (M620 count) |
|---|---|---|---|---|
| 1 (P1F) | `669ed9a8046c` | 21:40:18 | 240.66 | 192 |
| 2 (P1A) | `39acff1c96c2` | 9:44:00 | 150.68 | 189 |
| 3 (P2) | `bf56fa763c4a` | 8:48:28 | 106.55 | 0 |
| 4 (P3) | `f92c1c5f0f84` | 8:47:43 | 118.19 | 215 |
| 5 | | 1:21:18 | 15.81 | 39 |
| 6 | | 1:08:49 | 12.12 | 19 |
| 7 (STAND) | | 1:29:22 | 21.39 | 0 |
| 8 | | 0:22:33 | 1.79 | 0 |
| 9 (P0) | | 0:53:58 | 10.36 | 19 |
| **Sum** | | **54.27 h** | **677.55 g** | **≤ 673** |

- **P1F and P3 are byte-identical to the published N10 plates:** `669ed9a8` and `f92c1c5f` match README L91.
- **My sums are conservative upper bounds.**
  - Time is the total estimate, including prep.
  - Grams include flush.
  - The M620 count includes initial loads.
  - The builder's figures (53.90 h / 675.76–675.78 g / 667 changes) sit inside them.
- **Margins against the caps** (68 h / 920 g / 800 changes / 4 colours), from my upper bounds: ≥ 13.7 h, ≥ 242 g and ≥ 127 colour changes.
- **The nacelle plug is pre-existing.** `GP7270-{InL,InR,OutL,OutR}-1.stl` are byte-identical between the published N10 `AirbusA380/stl/`
  and the staged N11 `publish/air/stl/`.

  | Part | sha (first 12) |
  |---|---|
  | InL | `fe96141406d9` |
  | InR | `841c49c87cc6` |
  | OutL | `e317500a7544` |
  | OutR | `a063e8ab4c5b` |

  N11 did not change the part. N11's renders now show the real print part, where N10's display nacelles hid it.

## 2. Acceptance list

| # | Item | Evidence | Result |
|---|---|---|---|
| 1 | Stand height (owner ask) | Critic final §1.1: belly +7.08 (48.19 → 55.27 deposited); lowest tyre +7.09 (34.37 → 41.46); 626d075 silhouette overlap 101,710 → 116,811 px. s3c C08 42.98°, TIP 22.40°, lean 37.22° ≤ 40°. | PASS |
| 2 | Tail detail (owner ask) | Critic final §1.2. tail-ams: T1 10.98, T3 5.06, T5/T6 27.36. plan-ams: T5/T6 44.22. T7 bore luma 0.619 vs N10 0.810. M5-stbd 3.0 × 1.6 × 0.5. Zero blemish on all crops. Closes the kit-b16 REJECT (24.9 % kept). | PASS |
| 3 | Gear detail (owner ask) | Critic final §1.3: G1v2 ×22 (G-VIS 20.35 gearside / 47.16 table-side), G2 (22.23), M2 ×16 (23.09). | PASS |
| 4 | Poses | Stand pitch +14.88°, four bogies rear-low (θ −11.15 … −11.30°). Table level, 22 tyres flat (max gap 2.98e-9). | PASS |
| 5 | Caps | §1 above. | PASS |
| 6 | Printability, archive, stand and gear mechanics | Challenger re-check ACCEPT (`N11-chal-final.md`), C01–C11 dispositioned. | PASS |
| 7 | Blend | Kit-match 115/115, controls 8/8, G-BLEND-CLEAN, VERIFY-OBJECTS, PUBLISH-SET. | PASS |
| 8 | Gates on the exact shas | WSKIN-11/11a terminal set: G-WALL 1/2a/2b′ with in-domain K-RUN 0.503 and K-BOTH 0.301 FAIL; 2c N/A; G-REROUTE R1-loc/R2/R3 with their controls; INSIDE-P v3; G-BYTE v3 (the challenger re-check confirms it). | PASS |

## 3. The nacelle intake plug: ship, disclosed

- **What it is:** a Ø 1.71 white stem, part of the internal Ø 9.77 × 16.36 print plug, on each of the 4 GP7270 nacelles.
  - It stands 6.5–7.3 proud through the charcoal spinner, with its tip at X 111.10, 0.10 ahead of the lip.
  - It reads as a toy-dowel cue at engine-ams, gear-nose-ams and q34-low-ams.
- **Why it ships and does not block:**
  - It is byte-identical to the published N10 kit, so it is not an N11 regression.
  - It lies outside the owner's three N11 asks.
  - Fixing it means a new engine plate change and slice. That is outside the terminal WSKIN-11 box, and on Christmas Eve it would put
    the accepted stand, tail and gear gains at risk.
- **Next-cycle ruling (N12 candidate #1):**
  - Trim the stem so its tip sits ≥ 3.0 aft of the lip plane, on or inside the spinner cone surface.
  - Or make the exposed length charcoal (the spinner slot).
  - Gate: zero white pixels inside the intake disc at engine-ams. Control: the N11 part must FAIL.

## 4. Final disclosure list (README and REVIEW)

### 4.1 Withdrawn tail items

The six-camera table is in the README per C11 (challenger: closed). The gated rows are below, in mm², camera order tail / tail-stbd /
rear / plan / stand-side / side.

| Item | Variant | tail | stbd | rear | plan | stand-side | side | Sum | Reason |
|---|---|---|---|---|---|---|---|---|---|
| T2 | with notch (run9) | 3.024 | 2.995 | 1.390 | 0.000 | 0.645 | 0.776 | 8.830 (critic Δ 8.76) | Withdrawn in full. The notch failed (D1 INSIDE-P, BnoT1 notch on 2 layers). |
| T2 | groove-only | 1.788 | 1.743 | 0.834 | 0.000 | 0.161 | 0.537 | 5.063 | G-VIS FAIL (< 2.0), and the critic called it a scratch. |
| T4 | | 0.012 | 0.024 | 0.834 | 1.783 | 0.000 | 1.492 | 4.145 (critic Δ 3.77) | G-VIS FAIL (best camera plan, < 2.0). |
| M5-port | fallback 3.0 × 1.6 (M5-fb1 item rows) | 2.409 | 2.472 | 3.267 | 4.636 | 0.000 | 0.000 | critic Δ 6.93 | Withdrawn as a likeness **gain**: the real A380 has a single starboard intake, and the twin-nostril toy cue is cured. |

Sources:
- The values are from `t1/vis/gvis-items.txt`, as repeated in `publish/air/README-kit-b18.md` L18–25.
- The critic's six-camera deltas are from `N11-critic-tail-final.md` L51–53.
- The T2 with-notch total of 8.830 counts all six cameras. The critic's 8.76 is their own delta read.

- **T6-43.5 notch:** the notch is withdrawn; the engraved line is kept.
- **T6-71.5:** the line is withdrawn. List it separately from the notch.
- **T1:** starts at body Z 92.09 (law A). There is a ~2.1 mm solid bridge at Z ≈ 90.0–92.1. Z 116.533 is the **cropped G-POS sample
  maximum**; the nominal station end is 117.491.

### 4.2 Gear

- G3, G4, G5, G6, M1 and M3 are dropped. The NLG strut and the main struts and braces are unchanged from N10.
- G2 uses a symmetric taper.
- M2 has no discs on the four aft steered BLG wheels, which matches the unbraked real architecture.

### 4.3 Gate changes (C05-WSKIN-3 … 11a), each with its reason in `N11-lead-fixes.md`

| Ruling | Changes |
|---|---|
| WSKIN-3 | 3D item footprint P |
| WSKIN-4 | Groove thickness law A; G-WALL |
| WSKIN-5 | T1 bounded attempt |
| WSKIN-6 | D1; G-WALL 2a/2b |
| WSKIN-7 | INSIDE-P v2; 2b′/2c; GW_MIDFIX (N10 2b 1100 → 1065) |
| WSKIN-8 | INSIDE-P v3 (skin-class read against the N10 skin); K-OUT2′; G-P0-ID |
| WSKIN-9 | evvis v3 INFO-only; G-REROUTE; K-RIM-M5 |
| WSKIN-10 | R1-loc; R3 scope |
| WSKIN-11 | R3 removed-volume scope; K-MISS re-sized to 0.80; missing wall assigned to G-WALL |
| WSKIN-11a | 2c N/A on P2 (0/689) and P1A (0/247 in-scope N10 merged stock); K-MERGE N/A, not waived; the old 50/1065 outboard witness is superseded |

### 4.4 Control and evidence limits (challenger)

- K-SPREAD 168/200. Not every intermediate K4/K-PIECE/K-SPREAD trial was run on the final P1A.
- K-MISS-RIM-80 fired at e2 (bed Z 39.92, body ≈ [317.68, −1.67, 56.01], run 0.500), not at e0.
- The splice subclauses are not independently certified on the changed plates.
- The R3 exclusion is anchored to clusters of changed CAD faces, not to named cutter volumes. For N12, anchor it to frozen named cutter
  faces and reject any extra group.
- K-RIM-M5 (+0.05 planted on the M5 rim) FAILs as required, at +0.0922 (README L15).

### 4.5 Other disclosures

- The nacelle plug (§3), and that N10's renders used display nacelles.
- Outer pylon tops +3.44 (Z 30.99 → 34.43), a likeness gain.
- P0 is rebuilt as p0d9: give its inner sha and time, and the README line "P0 = d9 parts, verified".
- **Nothing has been physically printed.** Print P0 first to prove the pivot.

## 5. Three largest remaining differences (README)

1. **Engine intake plug ×4 (pre-existing).** A Ø 1.71 white stem stands 6.5–7.3 proud through the spinner, 0.10 ahead of the lip. The
   real GP7270 spinner is a dark cone recessed well aft of the lip.
2. **Rudder and fin-tip detail still missing.**
   - The upper/lower rudder split with its TE notch at Z 87 (T2, 8.76 mm² six-camera).
   - The ~2.1 mm hinge bridge at Z 90.0–92.1.
   - The fin-tip cap seam (T4, 4.15).
   - The outboard elevator split at |Y| 71.5 (T6-71.5).
   - The THS pivot collar and trim-arc fairing (X 295–342).
3. **Gear secondary hardware.** The struts, oleo collars, NLG steering cylinders, folding brace knees, bogie I-beam relief and BLG
   steering actuators are all unchanged from N10 (G3–G6, M1 and M3 dropped). The wheels, wing doors and brakes are upgraded.

## 6. Conditions for publishing (no re-pack)

- The README and REVIEW carry §4 in full. Specifically:
  - the C11 table;
  - the challenger's editorial labels. README L15 still says "2c near-vacuous (50/1065), K-MERGE margin 0.087"; it must be marked
    superseded by WSKIN-11a (0/689, 0/247, N/A). L28 "CAD end Z 116.533 (G-POS z_end)" must read "cropped G-POS sample maximum;
    nominal station end 117.491". These are text-only edits; the kit and blend bytes stay the same;
  - the K-RIM-M5 result.
- Publish exactly kit `a60e8fa5…` and blend `0f02364e…`. Any byte change voids this ACCEPT.

## 7. Lessons for LESSONS.md (lead)

1. Before a gate is ruled, run it with N10 as the candidate. It must PASS. R1-abs failed N10 itself (+0.1255).
2. Size each negative control to the resolution of the clause it tests. K-MISS 0.40 sat below R3's ≈ 0.72 limit.
3. Tie each scope to the item's real cut depth, not to the footprint-band width. T3 and T1 cut to 1.018, but P was 0.45 wide.
4. Anchor exclusion masks to frozen, named cutter volumes, not to clusters of changed triangles.
5. Show the printed part in renders. Display-only stand-ins hid the nacelle plug for a whole cycle.
6. Choose groove ends by the local wall budget: depth must be ≤ thickness − 2 walls, or taper to 0. Rulings that patched clauses each
   cost a cycle; a geometric law set at the start would have saved most of WSKIN-3…11.
