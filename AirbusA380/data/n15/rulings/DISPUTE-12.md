# DISPUTE-12: A7.2 closed list, D3 and D5 rows that miss their condition, and C-D3 BROKEN

Builder, 1 Jan 2027, under Amendment 7 ("A D-item misses its condition … that row FAILs. DISPUTE with the row and its
numbers"; stop rule 5: no further drift reader change) and Amendment 9 (A9.3: send any confirmed D3/C-D3/D5 miss as
DISPUTE-12).
Evidence: the full P1F read with every control, `kit/drift-a7.out` / `.log` / `.json` and `kit/a7-dispo-full.log` / `.json`
(drift_a6.py sha `85979653…`, a7_dispo.py sha `7c27dac3…`), 00:45–01:11. It confirms the light record read of 00:04
(`kit/a7-dispo.log`) row for row. No re-slice, no reader change, no mask in this file.

## The question

**The full read maps all 520 failing G-DRIFT-INT / G-SUP rows to D1–D6 (off-list 0; C-A7-OFFLIST NEGATIVE CONTROL OK),
but 40 rows miss their condition (D3 38, D5 2) and C-D3 is BROKEN (the disc test cannot see its own plant). Does the lead
(a) re-state the D3 condition and C-D3 and the D5 (iii) condition so that these rows are judged, or (b) rule that
G-DRIFT-INT and G-SUP stay FAIL with these 40 rows disclosed?** Everything else in the A11 drift cell holds (below).

## What holds

- G-DRIFT-SKIN PASS (0 of 412,885 / 413,133; max H 0.0404, dE 0.00023). S-DRIFT-SELF PASS: reads 0 on every INT and SUP
  condition after A7.1 (stop-rule fallback 2 not triggered).
- A7.1: 41 twinned bridges identical (min, max) feet, Δfoot 0.000; 1 untwinned = D2, which MEETS (one start tail reach
  0.56, length 0.648, backed 0.7451 ≥ 0.70).
- D1 74 rows, D2 1, D4 1, D6 240 rows (Support 208, interface 32, max 0.002143 ≤ 0.0025; support +0.044 %): 0 misses.
- Controls NEGATIVE CONTROL OK: C-BR-ANCHOR (4.176, 3.88) → (0.0, 1.758); C-BR-TWIN-MAX (0.0, 12.667) → (0.0, 0.0);
  C-A7-OFFLIST; C-D2 (backed 0.7451 → 0.2549); C-D5 (stretch 23.235 split, (i) True → False); T0.10, C-SKIN-0.06, C-DE-3,
  C-DE-3-SELF, C-INT-DENS, C-INT-OUT, C-SUP-COV, SCAR, MAT, SET, C-BR-SHIFT. C-SPLIT PASS (as required).

## D3: 38 of 199 rows outside ±2 % (disc r 1.00, same-course INT roads outside the masks, clipped)

| Side | z | Role | Rows | Body X | Body Y | Disc Δ (INT) | Disc Δ (all roads, INFO) |
|---|---|---|---|---|---|---|---|
| N15 | 10.16 | Bridge | 6 | 17.58–17.83 | 3.35–5.49 | +2.18 … +19.59 % | ≤ 19.59 % |
| N12 | 10.16 | Bridge | 3 | 17.81–17.83 | 3.54–4.33 | −2.44 … +10.73 % | ≤ 10.73 % |
| N15 / N12 | 11.00 | Bridge | 1 / 1 | 24.07 / 23.48 | ∓4.89 | −3.91 / −3.26 % | 1.24 / 1.06 % |
| N15 / N12 | 11.72 | Bridge | 2 / 2 | 20.06–21.16 | 0.00 | +2.03 … +7.89 % | ≤ 2.67 % |
| N15 | 12.08 | FVS | 4 | 20.30–21.49 | 0.03–0.29 | +9.84 … **+166.49 %** | ≤ 9.71 % |
| N15 / N12 | 41.60 | FVS | 1 / 1 | 41.14 / 41.40 | 2.62 / −2.82 | +2.99 / +5.17 % | same |
| N15 / N12 | 41.72 | FVS | 2 / 7 | 44.61–57.43 | −4.63–7.78 | −3.58 … +5.70 % | same |
| N15 / N12 | 42.56 | FVS | 2 / 6 | 50.98–61.96 | −6.98–7.12 | −3.43 … +5.99 % | same |

- 19 rows (z 10.16–12.08, X 17.6–24.1) are in the D1 near-box zone (X < 38.0) over the F5 cavity: the bridges re-phase
  (D1) and the disc around a moved bridge cannot match by construction. The two largest (+166 %, +79 %, z 12.08 at X 21.1–21.5)
  are tiny discs: the all-roads disc there is +9.7 / +5.2 %.
- 19 rows are the far FVS re-plan at z 41.60–42.56 (A7 "not resolved", mesh identical). All are within ±6.0 %, inside the
  ruling's own risk statement ("neighbour E swaps of ≤ 6.4 %"). Far density bins stay ≤ ±1 % (PASS, max 0.094 %).

## C-D3: BROKEN (finds its site, does not fail)

+5 % E on the flagged z 42.56 FVS road at (244.27, −7.81), L 14.225, E 0.26481: the disc moves −0.361 % → +1.539 %, which
is inside ±2 %. The disc holds 0.0976 of E, and the road's clipped share is about 0.038 (≈ 39 %), so +5 % on it is +1.9 %
of the disc. Any single-road plant under +5.2 % on a road with < 40 % share cannot fail a ±2 % disc test. The read is not
a bug: the plant is below the test's resolution.

## D5: 2 of 5 runs miss (iii) chain supported length ≥ 0.90 × N12

| Run | z | Body start | (i) all anchored | (ii) longest N15 / N12 | (iii) supported N15 / N12 | ratio |
|---|---|---|---|---|---|---|
| 3 | 3.20 | (235.47, 1.01) | True | 2.229 / 2.229 (local) | 7.021 / 8.266 | **0.8494** |
| 5 | 3.92 | (32.82, −2.16) | True | 3.152 / 3.152 (local) | 8.243 / 9.549 | **0.8632** |

Runs 1, 2 and 4 meet all three (run 1: (ii) by envelope 23.235 ≤ 50.774, (iii) 0.9227). On runs 3 and 5 the longest
unsupported stretch equals N12's exactly and every stretch is anchored at both ends; the deficit is 1.25 / 1.31 mm of
supported length, with more and shorter unsupported stretches (3 and 7 in the window, against N12's 2 and 5).

## Smallest change I think would pass (for the lead; not applied)

1. D3: judge the 19 near-box rows (z ≤ 12.08, X < 38.0) under D1 (they are D1's re-phase), and hold the 19 far FVS rows
   to |Δ| ≤ 6.4 % (the ruling's own bound) with far bins ≤ ±1 %. Max today 5.99 %.
2. C-D3: plant +5 % on every INT road in the flagged road's disc (disc → +4.6 %, fails ±2 %), or +10 % on the road alone
   (≈ +3.5 %). Either finds the site and fails.
3. D5 (iii): accept (iii) when (i) holds and (ii) holds locally with the longest stretch equal to N12's (runs 3 and 5),
   or lower (iii) to 0.85 for those two named runs only. Both are threshold decisions for the lead, not for me.
