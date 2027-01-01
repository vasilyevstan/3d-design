# DISPUTE-9 (builder, 2026-12-31 23:20 EET): A6 G-DRIFT-INT and G-SUP fail on P1F; settings equal, skin passes

**Question (one).** Under Amendment 6, implemented exactly (one full P1F read, no re-slice, no further reader change):
- G-DRIFT-SKIN **PASS**;
- G-DRIFT-INT **FAIL** on (1) bridges and (3) flow;
- G-SUP **FAIL** on (2) coverage and (4) material flow, with (1) settings equal and (3) no new scars.

Per the A6 stop rules 2 and 3, the fails are listed below.

The disputed point is criterion (1) bridge anchoring. As read, it fails on N12's own stream: 41 of the 42 unanchored N15
bridges have an identical N12 twin that is also unanchored. S-DRIFT-SELF (N12 against itself) reads 0 on every
difference metric, yet its verdict FAILs on that anchoring alone. The other fails are measured differences: re-phased
bridges at X 16–25 just below the nose box, real FVS E swaps at z 41.6–42.56, the tree re-route of 5 support runs, and
bin X 160–180 (0.13 mm of 2.43 mm).

What does the lead rule?
- **(a)** G-DRIFT stays FAIL on P1F, with these lists as the measured disposition. A11 is not accepted on drift.
- **(b)** Something else: for example, (1) anchoring binds only on N15 bridges without an unanchored N12 twin, and (3)
  and G-SUP (2)/(4) are judged on their locations.

I have taken neither reading. G-DRIFT is reported FAIL in gates.log and REPORT.md. No mask, band or threshold changed.

## Evidence
- Reader: `scripts/n15/drift_a6.py`.
  - The full read used sha256 `cdf96c35…`: `kit/drift-a6.log` and `kit/drift-a6.json`, which hold every road.
  - C-BR-ANCHOR was rerun with its construction fixed (sha `683384be…`, window z 11.6–11.8):
    `kit/drift-a6-ctl-branchor.log`.
- Inputs:
  - N15: `kit/kit-n15.gcode.3mf` plate 1 (P1F `a691d6bc…`);
  - N12: `AirbusA380/AirbusA380.gcode.3mf` plate 1;
  - projects: `p1f/m-padp/fore.3mf` and `n10/air/a2/b15/f139c/fore.3mf`.
- Masks are the F5/F8/F11.3 boxes exactly: nose box X 21.5–30.5, |Y| ≤ 4.6, Z 12.0–28.6, and m1/m2/m3.
- Structure: 376 courses; raft 0/0; tower courses 317/317 (road counts equal on every course); gap fill N15 126 / N12 122.

## G-DRIFT-SKIN: PASS
- 412,885 N15 / 413,133 N12 skin roads; H > 0.050: 0 / 0; dE-sum > 0.002: 0 / 0.
- Max H 0.0404 / 0.0345; max dE 0.00023 / 0.00017.
- Controls:
  - C-DRIFT-T0.10: 0 → 355,367 + 354,252 failing;
  - C-SKIN-0.06: course skin failing 0 → 2, road H 0.0600;
  - C-SPLIT passes (must pass).

## G-DRIFT-INT: FAIL

Identity read: N15 392 of 2,667,176 INT roads; N12 349. By role (N15): Bridge 52, FVS 183, Internal solid 3, Sparse 154.

**(1) Bridges: FAIL.**
- **Count.** Equal on every course except two, both just below the nose box (Z ≥ 12.0):

  | z | N15 | N12 |
  |---|---|---|
  | 10.16 | 47 | 45 |
  | 11.72 | 33 | 34 |

- **Matching.** 36 N15 and 36 N12 bridges are unmatched (Hausdorff ≤ 0.25 and span ±0.10). All are at z 10.16 / 11.00 /
  11.72 and body X 16.4–25.3, within 5.1 of the nose box in X.
  - At z 11.00 the slicer mirrored the layout in Y. N15 has (23.49, +4.89) L 2.543 and (24.07, −4.89) L 2.488. N12 has
    (23.48, −4.89) L 2.543 and (24.07, +4.89) L 2.510.
  - At z 11.72 the slicer re-phased the hatch. N15 runs 20.97 → 16.43 at 0.404–0.406 pitch; N12 runs 21.11 → 16.42 at
    0.395 pitch. The longest bridges are N15 5.472 / 3.925 and N12 5.355 / 3.914.
  - Full lists: `drift-a6.json` keys `bun.N15` and `bun.N12`.
- **Anchoring.** 42 N15 bridges are not anchored at both ends, by the F8 rule as read: a chain foot ≥ 0.40 with bite
  ≥ 0.030 on the prior course; a chain end is no foot.
  - 41 have an N12 twin (same z, XY within 0.02, L within 0.01) that is also unanchored. N12 has 41 in all, the same set.
  - The one without a twin is z 11.00 (23.49, 4.89) L 2.543, feet 6.222 / 0.0. It is the Y-mirror of N12's
    (23.48, −4.89) L 2.543.
  - Where they are:
    - 21 at z 5.36, X 92.9–99.7, |Y| ≤ 0.3;
    - 18 at z 0.56–3.68;
    - 1 each at z 9.20, 11.00 and 12.44.
  - Each has one short foot: 30 read 0.0 and 12 read 0.341 (< 0.40). The short
    foot is at the end on 27 and at the start on 15. Lengths are 0.014–6.68. List:
    `drift-a6.json` keys `banch` and `banch12`.
  - S-DRIFT-SELF: N12 against itself reads skin 0, INT identity/flow rows 0, support H > 0.050 0, max H 0.0000, max
    dE-sum 0.00000; G-SUP PASS. Its INT verdict FAILs only on this absolute anchoring criterion. The line is logged
    as-is, "CHECK S-DRIFT-SELF FAIL", with no reader change.

**(2) Density: PASS.**
- Every far bin is within 0.001 %.
- Reported-only bins: X 0–20 +0.094 %, 20–40 −0.022 %, 100–120 0.000 %, 120–140 +0.001 %.
- C-INT-DENS (+2 % sparse in X 140–160): +1.269 % → FAIL, NEGATIVE CONTROL OK.

**(3) Flow: FAIL.**
- Logged count: 268 = N15 87 roads with a matched sample > 0.0004/mm + 39 with dE-sum > 0.002, plus N12 95 + 47.
- Distinct roads: N15 94, N12 105.
- N15 by role and body-X bin:

  | Role | Bin | Roads |
  |---|---|---|
  | Bridge | 0–20 | 14 |
  | Bridge | 20–40 | 3 |
  | FVS | 20–40 | 4 |
  | FVS | 40–60 | 40 |
  | FVS | 60–80 | 18 |
  | FVS | 120–140 | 4 |
  | FVS | 140–160 | 3 |
  | FVS | 240–260 | 8 |

- 23 are within 7.5 (X) of the nose box or the m-boxes. The other 71 are FVS at z 41.60 (1), 41.72 (33) and 42.56 (37).
- These are real E swaps between neighbouring FVS roads. The worst is z 42.56 (59.11, 6.30), L 2.764, sample 0.002451.
- The DISPUTE-8 pair is z 42.56 (244.27, −7.81), L 14.225: N15 0.26481 / 0.28195 against N12 0.28297 / 0.26492. Its
  dE-sum is 0.01812.
- N12 shows the same classes: 105 roads, sample max 0.009048.

**(4) Containment: PASS.**
- 430 / 392 failing roads tested; 0 outside.
- C-INT-OUT: contained → not contained, NEGATIVE CONTROL OK.

**Controls.**
- C-BR-SHIFT: NEGATIVE CONTROL OK.
- C-BR-ANCHOR:
  - It was BROKEN in the full read. Deleting the roads under the first foot only let the chain walk find the next backed
    stretch, so the feet went 4.176 → 3.554.
  - With the construction fixed (delete under each start-side foot the walk finds), the feet go (4.176, 3.88) → (0.0,
    1.758) after 2 rounds, with 55 prior roads deleted. NEGATIVE CONTROL OK.
- C-DE-3: the pair is OK but not discriminating, because the base already fails. C-DE-3-SELF goes 0 → 0.00849 / 0.000597,
  NEGATIVE CONTROL OK.

## G-SUP: FAIL (settings equal)

**(1) Settings: PASS.** 46 effective support keys from the project process and the object override, plus 46 G-code config
keys; the diff is empty. These include tree(auto), top z 0.24, build-plate-only 1 and threshold 20.

**(2) Coverage: FAIL.** Per-bin ratio, N15 mm / N12 mm:

| Bin X | N15 mm | N12 mm | Ratio |
|---|---|---|---|
| 0 | 7.69 | 7.69 | 1.000 |
| 20 | 61.01 | 61.71 | 0.9885 |
| 40 | 139.38 | 138.56 | 1.0059 |
| 60 | 162.60 | 162.41 | 1.0012 |
| 80 | 123.41 | 123.59 | 0.9985 |
| 100 | 254.21 | 256.09 | 0.9927 |
| 120 | 297.14 | 299.47 | 0.9922 |
| 140 | 37.87 | 37.94 | 0.9983 |
| **160** | **2.30** | **2.43** | **0.9449 FAIL** |
| 180 | 99.97 | 99.97 | 1.0001 |
| 200 | 354.35 | 349.73 | 1.0132 |
| 220 | 169.14 | 169.85 | 0.9959 |
| 240 | 1.07 | 1.07 | 1.000 |

168 N12-supported runs are ≥ 2.0. Five of them are below 90 % in N15:

| z | Body (X, Y, Z) | L | N15 fraction | Note |
|---|---|---|---|---|
| 2.36 | (206.24, 10.16, 10.58) | 2.026 | 0.000 | N15 has 3 interface roads on its gap course, N12 has 14 |
| 3.08 | (233.16, 2.20, 11.30) | 3.552 | 0.807 | |
| 3.20 | (235.47, 1.01, 11.42) | 2.409 | 0.440 | |
| 3.80 | (123.52, 18.56, 12.02) | 3.134 | 0.439 | in m-box XY, below its Z |
| 3.92 | (32.82, −2.16, 12.14) | 2.517 | 0.757 | 2.3 from the nose box |

**(3) Feet: PASS.** N15 1 / N12 1 foot sample; 0 on Top surface or Outer wall; 0 new.

**(4) Material: FAIL on flow only.**
- Total N15 7.2807 g / N12 7.2775 g (+0.044 %); every bin within ±10 % or ±0.02 g.
- 240 support roads have a matched sample > 0.0004/mm (max 0.002143). The reader logs this count but not their locations.
- Across the plate, 132,972 support roads are > 0.050 (max 2.173), INFO.

**Controls.** C-SUP-COV, C-SUP-SCAR, C-SUP-MAT and C-SUP-SET are all NEGATIVE CONTROL OK. C-SUP-SET plants 0.24 → 0.20
because the override is already 0.24.

## Builder's reading (not acted on)
- The failing INT and support items are slicer non-locality around unchanged geometry, plus N12's own unanchored bridges.
- No geometry or process change outside the box can remove them without a ruling (F5; A6 stop rules 2 and 3).
- The only change that would make every criterion read 0 is to ship N12's P1F stream. That would undo F5 and F8.
