# N13 gear parts: R11 step 4 (gear builder, g4)

Run of record: `R13/gear/g4/run2`. run1 failed to slice and is kept as evidence. The scripts are in
`AirbusA380/scripts/n13/gear/` (uncommitted). Inputs: W from handoff-W.json (c3759b60…), B from handoff-B.json v6-final
(2cd22d12…). WL and BL are mirrored. The nose is N12 static (amend2 B2.5, F2). Bogies and C1 coupons are N12 e1 bytes.

## Verdict
**NOT CLEAR. Two gate FAILs, three BROKEN controls and one PENDING item.**

- FAILs:
  - **CAP FAIL**: G1W+G1A+P0 = 6:24:10 / 85.47 g / 192 changes, against a cap of ≤ 4:15 / 48 / 95. Plate P0 alone is 4:01 / 56.4 g / 132.
  - **G-FIT BL FAIL**: radial 0.070..0.153, needs 0.08–0.20.
- BROKEN controls:
  - G-STROKE W "land 0.20 low" control is BROKEN.
  - G-TILT W "L halved" control is BROKEN.
- PENDING: W pocket-half θ_install (the W pocket is in P2).
- All other deposited gates PASS, each with its controls and N12-as-candidate FAIL.
- R10 has no fallback for the cap or for G-FIT. Both are left to the lead and nothing was changed.

## Slices (N12 chain, Bambu CLI; run2/sliced.3mf)
| Plate | Time | Grams | Changes (M620) | G-code sha256 |
|---|---|---|---|---|
| G1W | 1:15:54 | 16.06 | 39 | 51f087cc6f8bb9951910bbb1c641c17c96f6a5534b3fefbc3d1b70984d56268d |
| G1A | 1:07:05 | 12.98 | 21 | fe4a8eba88733c3dfc729a5c24238b226a5f74c5220140a2349bf19fb2ad0494 |
| P0 | 4:01:11 | 56.43 | 132 | ed9f8b76e950816cc9707e3b4de2b94e29a2db19301ad6356123c958b9456021 |
| C1 | 0:15:21 | 1.78 | 0 | 19ef8cfc4c1da805de60a1e88f9d99cfa144c5ce8331ec502857685e9fb6a1c1 |

- **Cause of the cap miss.** On P0, the white tubes (up to 13.3 tall) share every layer with the alloy rods (13.8 tall), so every layer needs purges and the prime tower.
- **Informational variant, not of record** (`run2/p0alloy`): P0 with the tubes and caps in alloy reads 0:56:04 / 11.47 g / 21 (sha 61a80200…5df7444…d5df5d).
  - With it, the totals are 3:19:03 / 40.51 g / 81, within the cap.
  - It is a colour deviation, so it needs a lead ruling.
- **run1 slice failure.** Bambu returned rc 156 because each colour STL of the multi-colour N-leg had its own assemble_index. The fix in n13_plates.py makes the parts of one object share one index. The STLs are byte-identical between run1 and run2.

## Gate lines (verbatim files in run2)
Full lines are in these files: `gate-lines-g4.txt`, `gate-lines-g4-more.txt`, `gate-lines-theta-p1f.txt`, `gate-lines-c1match.txt` and `pivot/pivot12.out`.

- **G-ASM (CAD fits) PASS on 4/4 hands.** Criterion: overlap depth ≤ 0.002.
  - W cap/tube has a 0.001 coincident seat film (0.0064 mm³).
  - Control "rod stroke + 0.05": NEGATIVE CONTROL OK on 4/4.
- **G-INSERT-CAD (B) PASS:** 0 mm³ outside pocket_b20. Control "tube 0.15 outboard": 2.26 mm³, OK.
- **G-STROKE PASS.**
  - W: 2.761 (2.70 ± 0.15).
  - B: 2.400 (2.40 ± 0.15).
  - N12 as candidate: static leg, FAIL.
  - Control "land 0.20 low": B OK. **W BROKEN**, because 2.561 is still inside the tolerance since W reads +0.061 high.
- **G-WALL-S PASS.**
  - Chamber gap: W 0.158–0.160, B 0.158–0.162 (≥ 0.12).
  - Walls: W 0.496/0.498, B 0.500/0.501 (≥ 0.45).
  - Rod/throat gap: 0.133–0.145.
  - Controls (wall − 0.15, head + 0.10/side, throat 0.20 smaller): OK.
- **G-RETAIN PASS:** capture W 0.653/0.658, B 2.082/2.087 (≥ 0.20). Control "round-head equivalent": OK.
- **G-YAW PASS.**
  - B: θ_free + θ_install(G1W × P1F) = BR 3.840, BL 3.860 (≤ 4.640).
    - P1F pocket reader covers 54/54 layers.
    - Control "skew 0.11": OK.
    - N12 P1F as candidate: the reader-spec coverage is 27/54, so FAIL, which is OK.
    - My first premise for this control ("no flat on N12") was wrong: N12 shows an inboard flat on 27 layers.
  - W: θ_free (scaled to the deposited gap 0.160) + 0.60 allowance = 6.894 / 6.898 (≤ 7.986).
    - The tube half reads 0.152 / 0.077.
    - **The pocket half is PENDING** (P2).
- **G-TILT PASS:**
  - Values, with tilt = atan(2·gap/L) on the deposited max gap: W 2.020/2.022, B 2.964/2.956 (≤ 4.5).
  - Control "L halved": B OK (5.93).
  - **W BROKEN** (4.04 ≤ 4.5). At W, L = 9.081 has more than 2× margin, so halving L does not discriminate; amend3 accepted this L.
- **G-EXTEND PASS** (carried from the handoffs; the deposited head and gap are within 0.005 of the design): B min_sep 3.006, W 5.872 (≥ 2.0).
- **G-SEAT-SEQ PASS** (carried):
  - B: stalled ratio 1.862. Controls "L halved" and "bogie locked" both FAIL, which is OK.
  - W: ratio 4.788.
- **G-SEAT-LOAD PASS** (deposit, head bed layer ∩ cap land layer): WR 4.166, WL 4.164, BR 5.738, BL 5.575 mm² (≥ 1.01).
  - Control "4.5° canted cap": 0.07–0.15, OK.
  - Control "N12 0.875 land": OK.
- **G-GLUE-SEP PASS** (deposited fork rod column top against the deposited gland): W 0.589, B 0.530 (≥ 0.50).
  - Control "glue on the throat": OK.
  - The first reader used r 1.2 and read the fork links, not the glue face. It was corrected to r 0.70, which is inside the rod.
- **BOGIE-DIR(cocked) / G-ROBUST PASS** (carried from v6-final; bogies and pads are N12 bytes):
  - BLG min 1.769 (≥ 0.5).
  - K-B17a/b/c FAIL, which is OK.
  - G-ROBUST 2.974 (≥ 2.95); control "CG 0.20 aft" 2.774 FAILs, which is OK.
- **Pivot group** (on N13 G1A deposits, run with the N12 srcp n10_g1_gates.py read-only, sha c8a62594…, N12 env):
  - G-STOP: WR 18.10, WL 18.13, BR 12.28, BL 12.29. PASS.
  - G-R (μ 0.30 / μ 0.40): W 4.43 / 3.32, B 5.21 / 3.91 (≥ 3.0). PASS.
  - G-FREE: change ≤ 0.13. PASS.
  - G-CAP, G-CONCEAL-1/2, G-BTA: PASS.
  - All controls OK.
  - **G-FIT BL FAIL**, radial 0.070..0.153; N12 read 0.094. G-FIT BR passes at 0.086 (N12 0.100).
    - The eye geometry and print pose are identical to N12.
    - The difference is a slicer path at layer z 1.28: hole min radius 1.316 vs 1.353 on N12. It follows from the changed fork object (rod cut, new rod).
    - R10 has no fallback for this, so nothing was changed.
- **C1-MATCH v2 PASS.**
  - The 25 coupon and bogie STLs are N12 e1 bytes, so the N12 C1-MATCH v2 PASS applies.
  - The fork matches the N12 lower to 0 mm in the coupon region Z ≤ 5.30 on 4/4 hands.
  - Control "0.05 shift": OK.

## Deviations
1. The rod and fork are split and glued at gland − 0.60. R1.1 calls for one part per hand.
2. The B cap glue band is 0.10.
3. The B tube is printed inverted (amend4 B13).
4. W brace/door graft on the T3 tube. The T3 W stub is replaced by a pin.
5. C1 is not rebound: it uses the N12 coupons, bound by the C1-MATCH carry above.
6. The pivot gates were run with the N12 srcp code. The r9/e copy uses pitch 15 / ruled 4.0, which is wrong for the N12 pads; its output is in pivot/pivot.out and is not of record.
7. G-EXTEND, G-SEAT-SEQ and BOGIE-DIR are carried from the handoffs instead of re-solved on the deposit.
8. G-TILT and W θ_free are scaled from the handoff laws to the deposited gap.

## Hashes
- STL sha256 (first 16 hex digits):
  - Tubes: WR 377ccc6026e1348e, WL 8f63e4737ac24e74, BR e56fae2c59652ede, BL 916d9e99b1c13301.
  - Caps: WR 5c78e50fc4c60f67, WL f4095316101de139, BR 7cb16f0600226b63, BL e9cdc522c5fc43c0.
  - Rods: WR 4858a09526c12d58, WL f948c605f397f1fe, BR c23d7b2fdd7e4de0, BL 6276593d9ea50907.
  - Forks: WR 070f255c77b9852e, WL 5c022c8596313cd7, BR 79b955908ae18b11, BL ca81e0f7580dfd8b.
- Script sha256:
  - n13_parts.py: e76ad2ab…
  - n13_plates.py: 0b8c9516…
  - n13_g4_gates.py: db84a15d…
  - n13_g4_more.py: 7e7b4c72…
  - n13_g4_theta_p1f.py: 700a8c75…
  - n13_g4_c1match.py: 0fe78734…

## amend5 (g5) — one bounded try, 2026-12-26 15:59–16:20

Runs: R13/gear/g5/run3 (eye +0.030, the record) and run4 (eye +0.020, alternate, sliced in the same try). Scripts:
AirbusA380/scripts/n13/gear: n13_parts.py (N13_EYE_DR, grow_eye: 192-seg cylinder r 1.38+dr on the found eye axis),
n13_plates.py (P0 → P0W/P0A), n13_g4_gates.py (CAP over the present plates + run2 control; W G-STROKE control C3.1),
n13_g4_more.py (W G-TILT control C3.2), n13_g5_pivot.py, n13_g5_coax.py, n13_g5_resolve.py (B, a4e solver unchanged,
moving2 → deposited set, scratch OUT; s1 untouched: handoff-B.json still 2cd22d12…), n13_g5_resolve_w.py, n13_g4_c1match.py (INFO locator).

**Verdict: B NO-GO per C2.3 (Y2 board)** — neither eye variant passes G-FREE on both B hands. W passes everything
except the deposited G-COAX bound on WL (0.057 > 0.05). Per amend5, W-only is not complete. No third try.

### C1 plates (run3)
| Plate | Time | g | Changes | sha256 |
|---|---|---|---|---|
| G1W | 1:15:54 | 16.06 | 39 | 6b78f37eb1e34faf5e7e1ad6b6941bc20018c12fb250299b6b6023168ee57159 |
| G1A | 1:07:06 | 12.98 | 21 | e10de0f4b50a194b9497163b4fc3d1e26fa442446dd4b0c2960291de12a27cc2 |
| P0W | 0:05:48 | 0.28 | 0 | 3e31d6fa4abcf6c18a9243a56fa56da59ed6c89c5414916982cef0d8d3a4942c |
| P0A | 0:51:17 | 11.19 | 21 | fd7472c88c98cb2d3c35bac8659ec849de6d95ae3fd15fe37fa260a492db5e9b |
| C1 | 0:15:20 | 1.78 | 0 | f693fcc209aab77ab3713959e9a373ae80c80002a1849929f60c00ab3e0efb4d |
- `GATE G-CAP-GEAR G1W+G1A+P0W+P0A 3:20:05 / 40.51 g / 81 changes (<= 4:15:00 / 48 g / 95) -> PASS` (run4 3:20:04 / 40.51 / 81).
- `CONTROL G-CAP-GEAR run2 single P0 (G1W+G1A+P0 6:24:10 / 85.47 g / 192 changes ...) -> NEGATIVE CONTROL OK`
- The ruling's estimate was about 4 g for P0W. The measured 0.28 g is genuine: 229.5 mm³ of white parts and no prime tower, because the plate is single-colour.
- run4 sha256: G1A f9f142d6…2308, P0A e0db0104…936d, C1 8c5237e7…4b5f; G1W and P0W are byte-identical to run3.

### C2 eye bore (N12 pivot gates, unchanged, on the deposits)
| Variant | Hand | G-FIT radial | G-R μ0.4 | G-STOP | G-FREE |
|---|---|---|---|---|---|
| +0.030 | WR / WL | 0.134 / 0.137..0.183 PASS | 3.20 | 18.43 / 18.45 | PASS / PASS |
| +0.030 | BR / BL | 0.117 / 0.099..0.183 PASS | 3.77 | 12.48 / 12.50 | **FAIL** table blocked (level overlap 0.009 mm / 0.003 mm²; 0.006 / 0.001) |
| +0.020 | WR / WL | 0.125 / 0.128..0.173 PASS | 3.24 | 18.34 | PASS / PASS |
| +0.020 | BR / BL | 0.105 / 0.089..0.173 PASS | 3.81 | 12.42 / 12.43 | **BR FAIL** (table −6.28, level overlap 0.001 / 0.000 mm²); BL PASS |
- At g4 run2 (eye +0) B G-FREE passed (table 4.35 / 4.33). The bore growth lets the B bogie sit lower in its eye, and the table-pose sweep then touches at level.
- Read as FAIL; not retuned. → C2.3 B no-go (Y2). W would take +0.030, the first variant in ruled order.
- C2 control: `GATE G-FIT BL eye 2.76 FAIL radial 0.070..0.153` (run2 BL fork) → FAILs as required.
- All pivot controls in run3 and run4 pivot12.out: 0 BROKEN.
- C1-MATCH re-confirm:
  - bytes: 25/25 identical → PASS.
  - fork vs N12 lower, Z ≤ 5.30: 3.074e-02 → **FAIL as read**.
  - Locator: the only differing vertices are the 384 N12 eye-bore vertices at r 1.379–1.380 about the pin axis (X 186.355 / 169.975, Z 3.50). Everything else is ≤ 1e-4, so the difference is exactly the C2 bore growth (0.0307 vs the ruled 0.030).
  - Control: 0.05 shift → NEGATIVE CONTROL OK.
  - The lead decides whether C1-MATCH should exclude the bore. I did not change the gate.

### C3 W controls (old ones kept for B, logged RETIRED for W)
- `CONTROL G-STROKE WR/WL cap land 0.20 high: 2.961 -> NEGATIVE CONTROL OK` (gate 2.761 PASS; B gate 2.400 PASS with the 0.20 low control OK).
- `CONTROL G-TILT WR/WL lower guide land deleted (single bearing = 0.60 head land): 28.098 / 28.114 -> NEGATIVE CONTROL OK` (gate 2.020 / 2.022 PASS).

### C5.1 G-COAX (new, n13_g5_coax.py)
- CAD as assembled (sections every 0.1 over Z FOOT−0.75..FOOT−0.05): offset 0.0000, angle 0.000° on all 4 hands → PASS. Control: rod moved 0.10 → OK.
- Deposited bound (hole r from a 6-layer chord fit, min with max chord/2, minus pin r 0.337):
  - WR 0.046, WL **0.057 FAIL**, BR 0.047, BL 0.046.
  - Control: +0.10 → 0.146–0.157, NEGATIVE CONTROL OK.
- Deposited hole-axis tilt reads 0.93–1.40° (INFO only). The hole is ≤ 0.8 mm long and Y is quantised to 0.08 layers, so this cannot resolve 0.5°.
- No G-COAX fallback is ruled → reported for the lead.

### C6 re-solves (deposited moving set; G1A rod + fork volumes and first moments → body; bogie = deposited volume × 1.24e-3 at the N12 CAD CG, since the bogies are N12 bytes; CA glue bead 0.5 mm³ at the foot)
- Deposited moving sets:
  - B: lower 0.0583 g (CG X 186.045, Z 7.413) + bogie 0.9165 g; carried values were 0.0431 / 0.9312.
  - W: lower 0.0600 g + bogie 0.5758 g; carried values were 0.0660 / 0.5851.
- B results, BR and BL identical to 0.001:

  | Gate | Result | Controls (all NEGATIVE CONTROL OK) |
  |---|---|---|
  | G-EXTEND | 2.994 / 2.993 PASS | half-L 1.673; CG −1.78 X 1.800 |
  | G-SEAT-SEQ | ratio 1.862, f_level 0.256 < f_compress 2.106, PASS | L/2 0.935; bogie locked |
  | BOGIE-DIR(cocked) | BLG min 1.769 PASS | K-B17a 0.469, K-B17b 0.419, K-B17c −0.837 |
  | G-ROBUST | 2.985 / 2.986 PASS (≥ 2.95, margin 0.035) | CG 0.20 aft 2.785 |

- W results (n13_w_t3 functions unchanged):

  | Gate | WR / WL | Controls (all NEGATIVE CONTROL OK) |
  |---|---|---|
  | G-EXTEND | 5.829 / 5.832 PASS | planted 0.90 guide 0.913 |
  | G-SEAT-SEQ | f_level 0.231 < f_compress 0.804, ratio 4.788, PASS | locked; L 1.00 |

- "+0.08 glue gap under one cap" control (C5.2): both solvers model a rigid seat (residual 0), so this control is an analytic seat-residual check outside the gate function. Residual 0.080 > 0.010 (and > 0.0185 T-STANCE) → FAIL → NEGATIVE CONTROL OK on W and B. Disclosed as a deviation.
- Outputs: run3/resolve/{BR,BL}/ (gate-lines-b20.txt, handoff-B-resolve-*.json are scratch), run3/gate-lines-resolve-w.txt.

### Other deposited gates (run3, unchanged from g4 apart from the eye)
- G-STROKE: W 2.761, B 2.400 PASS.
- G-WALL-S: walls ≥ 0.496, running gaps ≥ 0.133 PASS.
- G-RETAIN: W 0.653 / 0.658, B 2.082 / 2.087 PASS.
- G-YAW: B 3.840 / 3.860 PASS. W 6.894 / 6.898 uses the 0.600 allowance; the P2 θ_install read is the airframe builder's (C4).
- G-TILT: W 2.02, B 2.96 PASS.
- G-SEAT-LOAD: ≥ 4.16 mm² PASS.
- G-GLUE-SEP: 0.589 / 0.530 PASS.
- N12-as-candidate FAILs on every mechanism gate.

### Deviations
1. B G-FREE fails on both variants, so B is no-go per C2.3. The ream option is rejected per the ruling.
2. C1-MATCH Z ≤ 5.30 reads 0.0307, confined to the ruled eye bore.
3. G-COAX deposited WL bound 0.057 > 0.05. The deposited angle cannot be resolved; CAD passes.
4. The +0.08 glue-gap control is analytic, outside the gate functions.
5. The bogie CG in the re-solve is the N12 CAD CG; the mass is deposited.
6. theta-p1f.json is carried from g4 run2, since G1W and P0W are byte-identical.

## g6 (amend5 C8–C11) — run5 = R13/gear/g6/run5, no geometry change
- C8 bores: BR +0, BL +0.020, WR/WL +0 (env N13_EYE_DR_<HAND>). G-PART-BYTES PASS: WR 070f255c…, WL 5c022c85…, BR 79b95590… = g4 run2; BL 51fbb71d… = g5 run4.
- Slice (rc 0): G1W 1:15:54/16.06 g/39 (6b78f37e…); G1A 1:07:05/12.98/21 (a9a704e6…); P0W 0:05:48/0.28/0 (3e31d6fa…); P0A 0:51:17/11.19/21 (a16f058b…); C1 0:15:21/1.78/0 (632b8661…). `GATE G-CAP-GEAR 3:20:04 / 40.51 g / 81 changes (<= 4:15:00 / 48 g / 95) -> PASS`; run2 control FAIL -> OK.
- Pivot gates on deposit (pivot/pivot12.out): all PASS on WR/WL/BR/BL, 0 BROKEN. G-FIT radial WR 0.100..0.152, WL 0.099..0.153, BR 0.086..0.153, BL 0.089..0.173; G-FREE table 4.40/4.48/4.35/4.09; G-STOP 18.10/18.13/12.28/12.43; G-R μ0.40 3.32/3.32/3.91/3.82 (≥3.0); BTA 0.496/0.507/0.499/0.488; G-CAP, G-CONCEAL-1/2 PASS. Controls: g4 run2 BL fork `G-FIT BL FAIL radial 0.070..0.153` -> OK; g5 run3 BR +0.030 `G-FREE BR FAIL (level overlap 0.009)` -> OK (cited reads of those deposits; same reader).
- BOGIE-DIR/G-ROBUST re-solve (resolve/{BR,BL}): BOGIE-DIR(cocked) BLG min 1.769 PASS both; G-ROBUST 2.984 BR / 2.986 BL PASS (≥2.950); G-EXTEND 2.995/2.993; G-SEAT-SEQ 1.862; G-SEAT-LOAD 7.981; K-B17a/b/c, G-ROBUST CG-aft and all live controls OK (36 per hand), 0 non-retired BROKEN.
- C9 G-COAX (n13_g6_coax.py): fork column deposit spans only 8 (W) / 9 (B) layers < 10 -> chord bound per C9: WR 0.046 PASS, **WL 0.057 FAIL -> W F4 no-go**, BR 0.047 PASS, BL 0.046 PASS. LSQ (INFO, under-sampled): offsets 0.027/0.027/0.070/0.075, angles 1.8/2.1/6.3/6.8°. Rod fits 81–103 layers rms ≤0.003. Plants +0.10, +0.06 FAIL -> OK; 1.0° plant reads FAIL but the chord bound carries no angle -> disclosed as non-discriminating.
- C10 C1-MATCH (n13_g6_c1match.py, bore excluded): WR/WL/BR PASS (≤3e-6). **BL FAIL 1.450e-05 / 2.057e-02**. Locator: 758 N12 points, all r 1.379..1.400 about the eye axis = side-face mouth annulus removed by the ruled +0.020 bore; with the whole r ≤1.410 eye region excluded: 1.35e-05/1.18e-05 (INFO, not the ruled exclusion). Controls 0.05 shift (0.070) and 0.03 bump (0.030) FAIL -> OK on all hands.
- Verdicts: W no-go (F4, WL coax). B: pivot, BOGIE-DIR, G-ROBUST, cap PASS; BL C1-MATCH FAIL as read (mouth annulus of the +0.020 bore) -> lead ruling needed whether the annulus belongs to the excluded bore; not self-widened.
- Deviations: G-COAX on chord bound (fork <10 layers), tilt plant non-discriminating; G-FIT/G-FREE controls cited from g4/g5 reads, not re-sliced; theta-p1f.json copied from g4 run2.

## g7 (amend5 C12–C13) — one reader pass on run5 deposits (R13/gear/g6/run5), no geometry change
Scripts: n13_g7_coax.py, n13_g7_c1match.py (new). Gate lines: run5/gate-lines-coax-g7.txt, gate-lines-c1match-g7.txt.

**Joint location (C12.4):** this is a spigot-and-socket joint, not a butt joint. The rod's glue pin (CAD Ø0.70 × 0.80) goes into a fork socket (CAD Ø0.80, 0.05 radial clearance). The socket is tangent to the paddle (bed) face, so its first layer is a slot open to that face.

Deposited locating clearance: the straight-pin centre free set is the intersection over 8 Z levels (FOOT−0.75..FOOT−0.05) of the socket air, including the open bed face, eroded by the deposited pin radius 0.337.
- WL: travel 0.016 → PASS.
- WR, BR, BL: no common free position, so the deposit interferes and the pin has to be forced in. That still meets the ≤ 0.05 clause, but insertion is a risk: the d9 printed gap is −0.036..+0.023.
- Because there is a locating feature, no butt-joint README glue step applies.

**G-COAX (C12):**
- Reader used:
  - In-plane: the column's −X outer flank is fused to the link on every column layer, so the ruled column two-flank midline cannot be read. The in-plane axis is the midline of the two free socket flanks (41 (layer, Z) points on 7 layers, mouth row FOOT−0.05 excluded).
  - Across: the column's commanded layer band from the bed to the top of the contiguous column, minus the CAD band centre. The column is truncated by the bed face, so the band is not symmetric about the axis.
  - Rod: the vertical fit (81–103 layers, rms ≤ 0.003).

| Hand | In-plane dX | Across dY | Offset | In-plane / across angle | Verdict |
|---|---|---|---|---|---|
| WR | −0.0125 | +0.0225 | 0.026 | −0.935 / 0.000° | **FAIL** |
| WL | −0.0112 | −0.0225 | 0.025 | 0.477° | PASS |
| BR | −0.0113 | −0.0032 | 0.012 | 0.197° | PASS |
| BL | −0.0168 | +0.0024 | 0.017 | 0.790° | **FAIL** |

- INFO: the in-plane angle comes from the socket taper, not from the column.
  - Socket −X flank: −2.4..−4.2°. Socket +X flank: +1.5..+2.6°.
  - The free outer +X column flank reads −0.10° (W) / +0.01° (B), with dX +0.020 (W) / +0.007 (B) against the rod.
  - Reading the column's outer +X flank against the CAD radius would put all hands under 0.05 / 0.5°. That is not the ruled two-flank reader, so it is reported as INFO only.

**Controls (same reader on perturbed deposit data):**
- K-C12a (0.12 across): offset 0.117–0.143 → OK on all hands.
- K-C12d (far end one layer higher): 11.3° → OK on all hands.
- +0.10 in-plane: 0.083–0.092 → OK on all hands.
- K-C12b (+0.06 in-plane): OK on WR, WL and BL. **BROKEN on BR** (0.0488). The base dX of −0.011 cancels part of the shift; −0.06 would read 0.071.
- K-C12c (1.0° yaw), applied both signs:
  - (+) is **BROKEN on WR** (0.065°) and **on BL** (0.210°), because the base in-plane angle has the opposite sign.
  - (−) is OK on all hands, and WL (+) is OK.

**C1-MATCH (C13):** the exclusion is r ≤ r_bore + 0.005 (BL 1.405, others 1.385), all normals, over the full eye length.
- WR 2e-13, WL 3e-13, BR 2.9e-06, BL 1.35e-05 / 1.26e-05 → PASS on all hands (≤ 1e-4).
- Controls OK on all hands: 0.05 shift (0.050), 0.03 outer bump (0.030), new 0.03 eye side-face bump at r 1.42–1.50 (0.030, 90–993 points).

**Verdicts under C12.5:**
- WR: no-go (angle 0.935 plus a BROKEN control) → **W F4**.
- WL: PASS on every item.
- BR: no-go (K-C12b BROKEN).
- BL: no-go (angle 0.790 plus K-C12c(+) BROKEN) → **B Y2**.
- C1-MATCH passes on all hands. Stop rule applies; step 5 not started.

**Deviations:**
1. Socket flanks used in place of the column flanks (the column's −X flank is fused on the deposit).
2. Across-layer reading uses the CAD band centre of the truncated column.
3. The mouth row is excluded from the in-plane reading.
4. K-C12c was run with both signs; the ruling gives none.
5. The clearance clause reads interference (not clearance) on WR, BR and BL.


## g8 (C15 A) — joint error re-pass on run5, G-COAX retired

Readers: AirbusA380/scripts/n13/gear/n13_g8_joint.py (G-JOINT-VIS, G-STOP ±θ, G-PIN, K-C15a/b/c) and n13_g8_bdir.py (B BOGIE-DIR/G-ROBUST re-solve via n13_g5_resolve.py with fork ±θ and CG ±(d·sinθ+off), signs coupled). Outputs: R13/gear/g8/.

### Gate and control lines
```
GATE G-JOINT-VIS WR: theta 0.935 deg (g7 C12, worst sign), offset 0.0258, d_eye 3.574 (glue plane -> eye axis; 3D lever 4.145 INFO) -> axle move 0.0841 mm (<= 0.10), owner camera 0.367 px (<= 0.5; f 2051 px, nearest hub depth) -> PASS
CONTROL G-JOINT-VIS WR K-C15a theta asin(0.20/d_eye) = 3.208 deg: 0.2258 mm, 0.986 px -> NEGATIVE CONTROL OK
CONTROL G-JOINT-VIS WR K-C15b 0.15 lateral offset: 0.2083 mm, 0.910 px -> NEGATIVE CONTROL OK
GATE G-JOINT-FN G-STOP WR: deposited hang seat 18.10 (sector 17.72..18.25) with the fork +0.935 deg in the hang plane (stop pads ride on the fork) -> 17.16..19.04 (ruled 18.5 +-1.0 = 17.5..19.5) -> FAIL
CONTROL G-JOINT-FN G-STOP WR K-C15c fork pitched 3.0 deg: 15.10..21.10 -> NEGATIVE CONTROL OK
GATE G-PIN WR: deposited pin r 0.337 (rod vertical layer fit) vs largest straight pin through the socket's narrowest deposited section over 8 Z levels r 0.331 -> radial interference 0.006 (interference <= 0.03) -> PASS
CONTROL G-PIN WR pin r +0.05: interference 0.056 -> NEGATIVE CONTROL OK
GATE G-JOINT-VIS WL: theta 0.477 deg (g7 C12, worst sign), offset 0.0251, d_eye 3.574 (glue plane -> eye axis; 3D lever 4.145 INFO) -> axle move 0.0549 mm (<= 0.10), owner camera 0.283 px (<= 0.5; f 2051 px, nearest hub depth) -> PASS
CONTROL G-JOINT-VIS WL K-C15a theta asin(0.20/d_eye) = 3.208 deg: 0.2251 mm, 1.163 px -> NEGATIVE CONTROL OK
CONTROL G-JOINT-VIS WL K-C15b 0.15 lateral offset: 0.1797 mm, 0.928 px -> NEGATIVE CONTROL OK
GATE G-JOINT-FN G-STOP WL: deposited hang seat 18.13 (sector 17.73..18.30) with the fork +0.477 deg in the hang plane (stop pads ride on the fork) -> 17.65..18.61 (ruled 18.5 +-1.0 = 17.5..19.5) -> PASS
CONTROL G-JOINT-FN G-STOP WL K-C15c fork pitched 3.0 deg: 15.13..21.13 -> NEGATIVE CONTROL OK
GATE G-PIN WL: deposited pin r 0.337 (rod vertical layer fit) vs largest straight pin through the socket's narrowest deposited section over 8 Z levels r 0.338 -> radial clearance 0.001 (interference <= 0.03) -> PASS
CONTROL G-PIN WL pin r +0.05: interference 0.049 -> NEGATIVE CONTROL OK
GATE G-JOINT-VIS BR: theta 0.197 deg (g7 C12, worst sign), offset 0.0117, d_eye 3.427 (glue plane -> eye axis; 3D lever 3.733 INFO) -> axle move 0.0235 mm (<= 0.10), owner camera 0.107 px (<= 0.5; f 2051 px, nearest hub depth) -> PASS
CONTROL G-JOINT-VIS BR K-C15a theta asin(0.20/d_eye) = 3.346 deg: 0.2117 mm, 0.960 px -> NEGATIVE CONTROL OK
CONTROL G-JOINT-VIS BR K-C15b 0.15 lateral offset: 0.1618 mm, 0.734 px -> NEGATIVE CONTROL OK
GATE G-JOINT-FN G-STOP BR: deposited hang seat 12.28 (sector 12.12..12.29) with the fork +0.197 deg in the hang plane (stop pads ride on the fork) -> 12.08..12.48 (ruled 12.0 +-1.0 = 11.0..13.0) -> PASS
GATE G-PIN BR: deposited pin r 0.337 (rod vertical layer fit) vs largest straight pin through the socket's narrowest deposited section over 8 Z levels r 0.331 -> radial interference 0.006 (interference <= 0.03) -> PASS
CONTROL G-PIN BR pin r +0.05: interference 0.056 -> NEGATIVE CONTROL OK
GATE G-JOINT-VIS BL: theta 0.790 deg (g7 C12, worst sign), offset 0.0170, d_eye 3.427 (glue plane -> eye axis; 3D lever 3.733 INFO) -> axle move 0.0642 mm (<= 0.10), owner camera 0.318 px (<= 0.5; f 2051 px, nearest hub depth) -> PASS
CONTROL G-JOINT-VIS BL K-C15a theta asin(0.20/d_eye) = 3.346 deg: 0.2170 mm, 1.073 px -> NEGATIVE CONTROL OK
CONTROL G-JOINT-VIS BL K-C15b 0.15 lateral offset: 0.1973 mm, 0.976 px -> NEGATIVE CONTROL OK
GATE G-JOINT-FN G-STOP BL: deposited hang seat 12.43 (sector 12.29..12.43) with the fork +0.790 deg in the hang plane (stop pads ride on the fork) -> 11.64..13.22 (ruled 12.0 +-1.0 = 11.0..13.0) -> FAIL
GATE G-PIN BL: deposited pin r 0.337 (rod vertical layer fit) vs largest straight pin through the socket's narrowest deposited section over 8 Z levels r 0.330 -> radial interference 0.007 (interference <= 0.03) -> PASS
CONTROL G-PIN BL pin r +0.05: interference 0.057 -> NEGATIVE CONTROL OK
GATE G-JOINT-FN BR sign +1: fork +0.197 deg in the hang plane, CG +0.0235 (aft +): BOGIE-DIR(cocked) BLG min 1.966 PASS (>= +0.5); G-ROBUST 2.960 PASS (>= 2.950)
GATE G-JOINT-FN BR sign -1: fork -0.197 deg in the hang plane, CG -0.0235 (aft +): BOGIE-DIR(cocked) BLG min 1.572 PASS (>= +0.5); G-ROBUST 3.007 PASS (>= 2.950)
CONTROL K-C15c BR fork pitched 3.0 deg (pads +3.0 / eye aft): BLG 4.769, G-ROBUST 2.805 -> NEGATIVE CONTROL OK
CONTROL K-C15c BR fork pitched 3.0 deg (nose-up: pads -3.0 / eye fore): BLG -1.231, G-ROBUST 3.163 -> NEGATIVE CONTROL OK
GATE G-JOINT-FN BL sign +1: fork +0.790 deg in the hang plane, CG +0.0643 (aft +): BOGIE-DIR(cocked) BLG min 2.559 PASS (>= +0.5); G-ROBUST 2.922 FAIL (>= 2.950)
GATE G-JOINT-FN BL sign -1: fork -0.790 deg in the hang plane, CG -0.0643 (aft +): BOGIE-DIR(cocked) BLG min 0.979 PASS (>= +0.5); G-ROBUST 3.050 PASS (>= 2.950)
CONTROL K-C15c BL fork pitched 3.0 deg (pads +3.0 / eye aft): BLG 4.769, G-ROBUST 2.806 -> NEGATIVE CONTROL OK
CONTROL K-C15c BL fork pitched 3.0 deg (nose-up: pads -3.0 / eye fore): BLG -1.231, G-ROBUST 3.165 -> NEGATIVE CONTROL OK
```

### Verdicts
| Hand | θ (g7 C12) | axle move / px | G-JOINT-VIS | G-STOP ±θ | BOGIE-DIR / G-ROBUST | G-PIN | Hand |
|---|---|---|---|---|---|---|---|
| WR | 0.935° | 0.084 / 0.37 | PASS | 17.16..19.04 vs 17.5..19.5 **FAIL** | W band not re-solved | PASS 0.006 | **FAIL** |
| WL | 0.477° | 0.055 / 0.28 | PASS | PASS | W band not re-solved | PASS | pass (items run) |
| BR | 0.197° | 0.024 / 0.11 | PASS | PASS | 1.572 / 2.960 PASS | PASS 0.006 | PASS |
| BL | 0.790° | 0.064 / 0.32 | PASS | 11.64..13.22 vs 11.0..13.0 **FAIL** | 0.979 PASS / **2.922 FAIL** (sign +) | PASS 0.007 | **FAIL** |

Controls: K-C15a, K-C15b, G-PIN +0.05 and K-C15c (W G-STOP ±3°, B BLG/G-ROBUST ±3°) all NEGATIVE CONTROL OK on every hand.

**Result: W → F4 no-go (WR G-STOP). B → Y2 no-go (BL G-STOP and G-ROBUST). The C15 stop rule applies, so (B)/g9 was NOT started.**

### Deviations and choices
- θ is the g7 C12 socket-midline angle at the worse sign. The per-flank slopes (2.4–4.2°) were not used; they would fail G-JOINT-VIS too.
- px = f·d/depth at the owner camera (owner_n13_cam.json), an upper bound that assumes the move lies in the image plane.
- d_eye = glue plane to eye axis (W 3.574, B 3.427); the 3D lever is INFO.
- Not run: G-LIFT/K-NECK (no local reader); the W WLG +5…+12 band re-solve. The verdict does not depend on either, because G-STOP has already failed.

## g8b — one G1A try per C16 (P1 pads WR +0.40° / BL −0.45°, P2 BL seat 5.50): FINAL NO-GO

**Inputs and build.** The stop pads are on the bogie (N12 r8 `pad_poly`, mg_b13 `pad_rot`). The bogies were rebuilt from a scratch copy of the N12 gear tree (R13/gear/g8b/src):

| Build | Change | Result |
|---|---|---|
| bW | `MG_PAD_DW=-0.40` | pad trim |
| bB | `MG_PAD_DB=+0.45` | hull |
| b0 | control | byte-identical to N12 e1 |

- Only the W/B bogie alloy changes.
- Parts are in run6 (R13/gear/g8b/run6), built with `N13_EYE_DR_BL=0.020 N13_LEDGE_R=2.809` (BL seat 5.50). The BR rod was restored from run5, so BR stays at 5.60.

**Slice (run6).**

| Plate | Time / mass / changes | sha256 |
|---|---|---|
| G1W | unchanged | 6b78f37e… |
| G1A | 1:07:09 / 12.98 g / 21 | ee73a336… |
| P0W | 0:05:48 / 0.28 g / 0 | 3e31d6fa… |
| P0A | 0:51:18 / 11.19 g / 21 | 37e98c13… |
| C1 | 0:15:21 / 1.78 g / 0 | 213bcf6b… |

- G-CAP-GEAR ≈ 3:20 / 40.5 g / 81 ≤ 4:15 / 48 / 95: PASS.

**Pivot gates (N12 code of record) on the run6 deposits.** G-FIT, G-CAP, G-R, G-STOP, G-FREE, G-CONCEAL-1/2 and G-BTA pass on all four hands, and all controls are NEGATIVE CONTROL OK.

| Hand | Hang seat | G-R μ0.40 |
|---|---|---|
| WR | 18.48 | 3.32 |
| WL | 18.13 | 3.32 |
| BR | 12.28 | 3.91 |
| BL | 11.98 | 3.82 |

**C15 joint error on run6 (both signs).**

| Hand | G-STOP ±θ | Ruled band | Result |
|---|---|---|---|
| WR | 17.54..19.42 | 17.5..19.5 | PASS |
| WL | 17.65..18.61 | 17.5..19.5 | PASS |
| BR | 12.08..12.48 | 11.0..13.0 | PASS |
| BL | 11.19..12.77 | 11.0..13.0 | PASS |

- G-JOINT-VIS and G-PIN pass. K-C15a/b/c are OK.
- The g8 run5 pads (WR 17.16..19.04, BL 13.22) FAIL G-STOP, as the required "old pads" controls.

**B re-solve (n13_g8_bdir).**

- BR is unchanged and PASS:
  - BLG 1.966 / 1.572;
  - G-ROBUST 2.960 / 3.007.
- BL (pad −0.45, seat 5.50):
  - G-EXTEND 2.993; G-SEAT-SEQ 1.862; G-SEAT-LOAD 7.981.
  - BOGIE-DIR(cocked) design BLG 1.319.
  - With the joint error: BLG 2.109 (+) and **0.529** (−), PASS (≥ 0.5, margin 0.029).
  - G-ROBUST: 2.922 (+) / 3.050 (−) against a threshold of 2.900 (= half-span 2.75 + 0.15), PASS.
    - In the lead's frame this is 2.972 ≥ 2.95. The margin of 0.022 is the same in both frames: the trim lowers the coded threshold by 0.05 rather than raising the offset.
  - Controls K-B17a 0.019, K-B17b −0.231, K-B17c −1.334 (re-planted for the 5.50 seat) and CG 0.20 aft 2.786 all FAIL: OK.

**C1-MATCH v2 (C13).** All four hands are at ≤ 1.4e-5 and PASS, with all controls OK. The pads are on the bogie, not in the fork coupon.

**W BOGIE-DIR WLG with the C15 fork error: FAIL.** This is the first read; g8 listed it as not run. Reader: R13/gear/g8b/wlg/wlg.py, which uses the n13_w_screen `world_band` with T3 τ ±2.308, hang seat 17.698 / prod 18.106 plus the deposited pad shift, pitch 9.70–10.25, and the fork ±θ.

| Hand | Without joint error | With fork ±θ | Window | Result |
|---|---|---|---|---|
| WR (+0.38) | 5.520..11.094 | ±0.935: **4.585..12.029** | [5, 12] | FAIL (−0.415 low, −0.029 high) |
| WL | 5.140..10.714 | ±0.477: **4.663..11.191** | [5, 12] | FAIL (−0.337 low) |

- Controls: N12 tilt 2.978 → 4.470..11.384 FAIL OK; fork 3° FAIL OK.
- A pad re-angle cannot fix WR, because it fails on both edges.

**Not run.**
- G-LIFT/K-NECK: there is no local reader. The lead's bound is a swing shift ≤ 0.45° against a nearest gap of 4.41.
- Swing margins beyond G-FREE/G-BTA.

**Verdict: final no-go per C16.** N12 stays published. swap.env was not written.

**Owner board** (lead-close §3): R13/gear/board/owner-board-N13-g8b.png, sha256 2a1dacdda58602f225f894055d2196c4d4ca9b74a5e92d8bd108fc767eb09bc5. Scripts: render_board.py and compose_board.py.
- Panels:
  - A: N12.
  - B: N13 run6, extended, with the pads applied.
  - C: Table, compressed.
  - D: 4× WR/BL with the band and ±θ overlay.
- The numbers table, failing margins and owner choices are in board-numbers.txt.
- Panel shas: A c932b650…, B e8913836…, C 03f38233…; camera 4ba33a09….
- Board control (panel B pipeline with N12 legs): the geometry numbers match exactly. The alloy bbox differs by 2 px and the alloy px count by up to 27, from a z-fight of coincident N12 upper/lower faces (41 px). The 0.5 px criterion is therefore **not met** for the px metrics. This is disclosed and not fixed.

**Deviations.**
- New pad-trim code mode (a hull cannot trim).
- BR rod bytes restored from run5.
- The pivot script crashed after the pivot gates (KeyError 'N-wheel-R' on a non-pivot part).
- Panel D overlay rays are short.
- WR is on the far side at the owner camera.
- Finished at 17:02, inside the 45 min box.
