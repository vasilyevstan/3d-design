# N10 lead amendment B14j: widen the N-socket void's X+ wall above the land

Binding. Written 2026-12-24 03:58 EET.

**Source:** `R/n10/air/a2/b15/escalation-B14i-gap.md` and the run log `a3/inst/GINST-f138-r9e.*`.

## 0. Finding

The B14i tongue trim works: f138 + r9e has 0 intersecting pairs over all 810 poses. Every control fails as required, including K-tongue at 0.30948 and K-trim-short at 0.07726.

The only failure is the minimum gap: **0.01703 < 0.02** at t 0.58, on host layer Z 23.475.
- It is between the r9e tenon's X+/−Y corner at (29.053, −1.19) and the sheared void's X+ wall at 29.070.
- Six steps in t 0.10–0.58 fall below 0.02. The seated gap is 0.0213.

**Cause:** my B14h carried the land's X+ CAD clearance of **0.046** up the bore. Deposited wall growth and the 0.018 stair between two parts sheared at 8.5° (tan 8.5° × 0.12) consume most of it. The gear builder independently flagged that 0.046 is below the 0.07–0.13 fit band. **The datum was wrong, not the gate.** G-INSTALL ≥ 0.02 stays.

## 1. Ruling: the conductor's recommendation, airframe only (r9e unchanged)

**Edit, f138 → f139:**
- Offset the socket-N void's **X+ wall (including its two X+ corner chamfers)** outward by **+0.040**, normal to the wall.
- Apply it for **Z ≥ 20.000** (just above the land top at 19.995) up to the roof at 24.408, along the same 8.5° axis.
- This gives an X+ CAD clearance of **0.086**, inside the fit band.

**Unchanged:**
- the land slab Z 19.875–19.995, whose section at Z_L 19.935 stays identical;
- the X− wall at 0.154, which is inherited from the land and not reopened;
- the Y walls at 0.10 per side;
- the roof Z;
- the tongue trim;
- every other part of P1F.

**Predicted deposited gap:** about 0.017 + 0.040 ≈ **0.057**.

**Rejected alternative: trimming the tenon's X+ face on the gear.** It would touch the gated key and flank (G-JOINT-KEY 0.402 / 0.339) and G-NLG-IFACE. The fit band is a property of the void.

**One run, not two.** If the f138 re-gating (land, ring, SUP, CLR, N-STOCK, W-SKIN, J) has not finished, stop it and run the full set once on f139. f138's carry-over already failed (1118 moves changed by the body-1 re-mesh), so its results would be superseded anyway.

## 2. Gates (f139 + r9e, deposited)

1. **G-INSTALL** (as in B14h/B14i):
   - 0 intersecting pairs;
   - a minimum gap of **at least 0.02** over the whole stroke.
   - Report the minimum-gap witness and both endpoints.
2. **G-FIT-N (new; the fit band made explicit):**
   - Seated CAD clearance per side **0.07–0.13** on X+ and ±Y.
   - X− is exempt up to **0.16**, because it is the land datum.
   - Report the deposited seated gaps per side as INFO.
3. **Land identity:**
   - The f139 G-code of the land slab (Z 19.875–19.995) inside X 17.5–29.5, |Y| ≤ 2.5 must be identical to f138's (0 changed moves).
   - In any case, run on f139: land-seat v2 (a)–(h), b-open, b-ring v2 (including the **inward** K-bond-min control of B14g, 0.4514, which must FAIL), b-sym, G-NBAY-SUP, G-NBAY-CLR and G-MOUTH-N v2.
4. **N-STOCK and W-SKIN v6:**
   - N-STOCK around the widened X+ wall stays at or above its B10 floor.
   - W-SKIN v6 and J are re-run.
5. **Remaining gates:** G-JOINT-KEY ≥ 0.30 on the 8.5° path (f137 gave 0.402 / 0.339), P-COST and the pack (`kit_chain` with model_settings and filament_maps).

## 3. Controls (each must FAIL and be reported)

- **K-gap:** f138 + r9e. Minimum gap 0.01703 at t 0.58, on Z 23.475.
- **K-wide:** the void's X+ wall offset **+0.10** instead of +0.04, giving 0.146 > 0.13, so G-FIT-N must FAIL.
- **Kept from B14h and B14i:** K1–K4, K-tongue and K-trim-short.

**Attacker:** the challenger runs G-INSTALL and G-FIT-N with their own readers on the rebuilt pack.

## 4. Fallbacks (ordered)

1. If N-STOCK or W-SKIN fails at +0.040, use **+0.025** (clearance 0.071, predicted gap about 0.042).
2. Otherwise escalate to me with the witness. There is no gate relaxation and no disclosure for a part that cannot be installed.

**Cost:** about 0 g, about 0 min of print time and 0 colour changes, plus one fore re-slice. All caps are unchanged.
