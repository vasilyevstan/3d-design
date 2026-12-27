# N14 FINAL verdict (lead): integration slice run3

**Sources**
- Main report: R14/gear/N14-gear.md, the integration section (run3). Logs: nose-dep.log, q2/.
- AirbusA380/REVIEW.md lines 118 and 202.
- Rulings: N14 amend3 Q1–Q4 and N14-lead-try2-verdict.md.

**Rules for this round**
- No more slices. A reader may be re-run, but no limit is changed.
- Every failure is kept and disclosed.

## 0. Source of 0.0185 (asked)

**0.0185 is the N12 observed value, not a limit.** REVIEW.md line 118 gives T-STANCE "22 tyres within 0.0185 mm" as the observed
value, with limits **0.020 (gap) / 0.05° (pitch) / 0.01° (roll)**. Line 202 gives "≤ 0.05" against "≥ 2 %" nose share.

My ruling (§3 and amend3 Q2) wrongly quoted the observation as the limit, the same defect as TIP 22.5 vs 18 (A4). **The sourced limit
is 0.020**, the stricter of the two REVIEW rows. This changes nothing below: 0.0448 fails both 0.0185 and 0.020.

## 1. Classification

| # | Failure | Class | Evidence |
|---|---|---|---|
| 1 | T-STANCE worst gap 0.0448 at WR-B1; W reaction 0 at both CGs | **MODEL DEFECT** in the solver. It is not a function risk. | **What the solver does:** it holds each W leg rigid at its compressed stop.<br>**What the build does:** the N14 W is a free gravity oleo. G-EXTEND W is about 5.8 ≥ 2.0 at μ 0.40, so gravity beats friction by 5.8 times over the whole travel, starting from the compressed stop.<br>**Load path:** with zero airframe load on W (reaction 0 / 0.848 / 0.152 at both CGs, the same with W datum 0 or +0.020), nothing holds the W lower at the stop. It slides down 0.045 (≪ 3.00 travel) until its tyres touch the table. The free bogie pivot puts both axles down, and the roll is already set by the table-glued fork (P5). The B + nose tripod sets pitch and roll; the gaps there are not changed by the W datum (the W datum 0 case gives an overall max of 0.018511 with the same reactions).<br>**Result:** 22 tyres down. W carries its own lower-leg weight. Level is set by B + nose.<br>**If the aircraft is touched:** a wingtip push rolls it onto W, which reaches its compressed stop after 0.045.<br>**Owner requirement** (22 tyres down, level): met by the mechanism. |
| 2 | Nose rake: deposited straight sum 2.209 vs ±2.0 | **EDGE**. Function is proven and it is not visible to the owner. | **Breakdown:** cock 1.574 (deposited bore 1.496 vs rod 1.151 over L 12.56) + rib 0.635, all aligned. This is the worst case of the reachable set, not a measured pose.<br>**Visibility:** the excess of 0.209° over the about 15 mm visible leg is 0.055 mm, or 0.19 px at 3.53 px/mm (owner A6).<br>**Source:** it is inside the photo spread of −1.3…+2.5°.<br>**Function:** nose DROP 3.340, CHROME 3.940, gaps 0.134 / 0.165 / 0.161, walls ≥ 0.478, all PASS. |
| 3 | BL continuous wall 0.342 vs ≥ 0.45 | **EDGE**. Function is proven; the wall is hidden and not loaded. | **Where:** one layer, bed 4.280 / body 13.662, the last chamber layer before the solid floor. It is at the +X end-corner fillet (CAD 0.519; BR 0.514).<br>**Print:** the value is read from the actual G-code paths, so it is the printed state, not a print-failure prediction. The wall is continuous, with no breach.<br>**Load:** the extended-stop load goes axially into the solid floor (19.3 mm², bed ≥ 4.40), not into this wall. It is not a running surface: running gaps and G-RETAIN pass.<br>**Visibility:** hidden inside P1F. |

**Real risk: none, provided that both blockers B1 and B2 pass.**

## 2. Verdict

**ACCEPT: ship as built, margins disclosed.** This holds only if all of the following pass. They are reader runs only, with no slice
and no geometry change.

- **B1. T-STANCE re-run with the defect corrected (frozen solver, with one input change).**
  - **The change:** each W lower may slide in Z over [compressed stop, compressed stop + travel], under its own weight against μ 0.40
    friction.
  - **Nose:** the actual integration-slice nose (run3 deposit). The run3 log says the N12 nose was used; that must be replaced.
  - **Pass conditions:**
    - all 22 gaps ≤ **0.020** (REVIEW l.118);
    - pitch ≤ 0.05° and roll ≤ 0.01°;
    - nose share 0.32–0.41 N;
    - every W tyre in contact, with W lower travel used ≤ 0.10;
    - W lower in force balance: its own weight greater than friction (μ 0.40).
  - **Controls (must FAIL):**
    - W locked at the compressed stop (the run3 case): 0.0448 > 0.020;
    - a +0.10 B cap spacer;
    - B glued at 2.79° roll.
- **B2.** The stand sweep, K-NECK and G-LIFT v4d on the integration pose all PASS. They are still running.
- **B3.** The challenger independently finds no real risk. If the challenger finds one → **NO-GO**, the owner board goes up and N12
  stays published.

**If B1 fails:** the W lower does not reach the table, or a B or nose gap exceeds 0.020. That is a real 22-tyres-down failure →
NO-GO.

## 3. Disclosures (board, README and REVIEW)

**Failing margins, as measured:**
- G-FIT: WR 0.077 / WL 0.076 / BR 0.061 vs 0.08.
- BR stop-sector centre 12.050.
- JOINT-VIS at TO3: 1.37–1.89 px. The owner camera passes at ≤ 0.25 px.
- Q3: 6 of 12 cells.
- Nose rake 2.209.
- BL wall 0.342.

**Label corrections:** the 0.0185 and 22.5° figures are observations, not limits.

**Table display note (README):** on the table, the B and nose gears carry the aircraft; the W legs rest on their tyres.

**Assembly steps:**
- glue each fork with its tyres on the table;
- centre the foot on the boss ends.

**Residuals:**
- W yoke top 1.00 high;
- B absolute axle +0.66 against the photo median (inside the spread);
- no rim dish (N15).

**Alternative:** N12 stays as the named alternative (kit-n12 e62fb58e, commit 880e5d8).
