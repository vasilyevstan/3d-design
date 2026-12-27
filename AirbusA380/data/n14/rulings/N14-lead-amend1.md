# N14 lead amend1: four ruling defects found in S1/S2 CAD (BINDING; not new tries)

Sources:
- R14/nose/p1f/run1/cad-gates.log (G-VREM-N);
- R14/gear/progress.log 02:15 and 02:25 (C1-MATCH, groove, camera).

These amend N14-lead-final.md. No limit changes.

## M1. Nose V-cut sliver (amends A7.3)

**Fact.** The tube prism + 0.30 cut leaves a pre-existing bay-wall remnant:
- bounds X 25.10–26.36, Y −2.31…−2.08, Z 19.15;
- minimum width 0.155, area 0.061;
- no cut margin in [0, 0.30] removes it.

**Fix: remove it, do not fill it.**
- In `n14_p1f_nose.py`, after the cut, take the horizontal section every 0.05 over Z 16.9–19.88.
- Delete every remnant piece narrower than 0.45 that touches the cut wall, within |Y| ≤ 2.60, X 24.6–27.0.
- The bay side wall at |Y| ≈ 3.8 is not touched.
- G-VREM-N stays **≥ 0.45**.

**Fallback.** If the removal itself leaves a piece narrower than 0.45, fill that piece outward to a width of 0.45 (Y to −2.53 / +2.53)
over its X and Z bounds.

**Control fix.** The current planted control reads the same 0.155 piece, so it does not discriminate.
- Plant the 0.30 × 2.0 sheet on the cut wall **after** removal, at X 23.8.
- It must read 0.30 ± 0.02 (FAIL at its own width).
- The design must read ≥ 0.45 at the same Z.

## M2. C1-MATCH zone (amends §5 C1-MATCH)

- **Confirmed.** The exclusion is the **ruled A3 boss prism**: X Xs ± 1.30, full paddle Y, from Z 5.0 to the foot top, grown by
  **0.005**. This replaces "Z > 5.0 within r 1.5".
- The builder's 3e-6…1.3e-5 is accepted.
- Controls:
  - a 0.03 bump placed 0.05 outside the prism on the paddle face must FAIL;
  - the 0.05 shift control is kept.

## M3. Socket glue groove (amends A3 pin/socket)

**Fact.** The Ø0.86 groove leaves a W bed-side wall of 0.47 CAD, which d9 predicts at 0.412 deposited, below 0.45. That is a known
F4 failure.

**Fix, W and B, same code path.**
- The groove becomes **two X-only slots**: Ø0.86 relief within ±40° of the ±X directions, same depths 0.30–0.60.
- Bed-side walls return to the plain socket:
  - W (1.80 − 0.76)/2 = **0.52** CAD, d9 ≈ 0.462;
  - B 0.57 CAD.
- The X wall becomes 0.87 CAD.

**Control.** A full-round Ø0.86 groove must FAIL G-WALL (d9 0.412).

**Fallback.** If deposited W < 0.45 at S4, it is F4. There is no new try.

## M4. Camera (amends A6)

**Fact.** The refit's held-out RMS is 4.86 ≤ 5.0, but its fit RMS is 11.5 px. The old camera reads 4.09 px on its 6 airframe points.
A6 did not compare the two on one point set; that is the defect.

**Rule.**
- Score **both** cameras on the same 12 airframe points (10 refit plus 2 held-out). The **lower RMS** camera is the board primary;
  the other is shown as secondary.
- The Q3 no-regression gate (N14 ≤ N12 + 1.0 px, same camera) must pass on **both** cameras.
- Both RMS values go in the board's camera provenance line.
- The camera is never fit to the gear.
- Control: Q3 with the N14 hubs shifted 0.50 mm (≈ 1.9 px) must FAIL on both cameras.

**Time.** M1–M4 fit inside the remaining S1/S2 boxes. Re-freeze the readers once after M1–M4.
