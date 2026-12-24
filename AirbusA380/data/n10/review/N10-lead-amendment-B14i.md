# N10 lead amendment B14i: trim the bay key tongue for the 8.5° installation stroke

Binding. Written 2026-12-24 03:45 EET.

**Source:** `R/n10/air/a2/b15/escalation-B14h-install.md`, with the logs `a3/inst/I-f137-r9d-8p5.*` and `K1v-b15F-8p5`.

## 0. Finding

G-INSTALL also fails in the band t 5.32–6.88.
- The worst pose is t 6.04: 0.3096 mm² at (27.867, −0.002, 13.275).
- On b15F the same band reads 0.2985 mm² at t 6.12.
- The obstacle is the P1F centreline key tongue: Y ±0.23, nose at X 27.93, running aft to X ≥ 28.44, at Z 13.16–13.64.
- It is struck by the leg slabs that sit at Z 19.0–19.85 when the leg is seated. Those slabs move 0.80–1.02 toward X− on the 8.5° stroke.
- **Why no gate caught it:** the C07 bay cut and the nbay2 reader swept only the leg's lower body. The flange and shoulder band was never swept against the bay, so the tongue was never cut. This is a datum gap in the bay envelope, not a new conflict.
- **(iii) F1 does not avoid it.** The challenger's 0° witness at (28.012, 0.006, 13.635) is this same tongue, so a near-vertical path needs a tongue fix too.

## 1. Ruling: option (i), the airframe trims the key tongue (gear r9e unchanged)

The trim keeps:
- G-JOINT-KEY, because the tenon key above the land is untouched;
- G-MOUTH-N v2 at +0.304, because the shoulder and flange are untouched;
- every gear gate.

Option (ii) is rejected. A 0.5-wide slot about 1.07 long through the shoulder at Z 19.0–19.85 would reach the shoulder perimeter at the aft centreline. That falls inside the last 0.75 below the land, which G-MOUTH-N v2 projects, so it would open the mouth coverage and reopen the B13a chain. It would also weaken the tenon root.

### The trim (airframe, f137 → f138)

Remove P1F stock only where the tongue overlaps the 8.5° swept envelope of the **complete** r9e N-leg, offset outward by **+0.10 CAD**.
- The complete leg means every slab, including the flange and shoulder band at Z 19.0–19.85.
- The 0.10 allows for the deposited wall growth of about 0.03–0.05, leaving a deposited gap of at least 0.02.
- The trim is confined to the box X 27.6–29.4, |Y| ≤ 0.45, Z 13.0–14.0.
- No other P1F geometry changes.
- Expected nose: about X 29.0 for this band; the builder reports the actual value.

**If the tongue also engages the leg's groove at the seat,** report the remaining engagement as INFO: the overlap length in X and the Y-flank overlap. Anti-rotation at the seat is still governed by G-JOINT-KEY on the tenon key, which this trim does not touch.

### Gates

1. **G-INSTALL** (B14h §2 gate 1) on f138 + r9e.
   - PASS: 0 intersecting pairs and a gap of at least 0.02 over the whole stroke.
   - Report both endpoints and the witness.
2. **Carry-over.** Compare the f138 G-code at Z ≥ 14.5 inside X 17.5–29.5, |Y| ≤ 2.5 with f137.
   - If it is identical (0 changed moves), f137's results carry over: land-seat v2, ring v2 at 0.84, b-sym 0.0032, SUP 0 and CLR 0.308.
   - Otherwise, re-run all of them.
   - G-NBAY-CLR and SUP must be re-run in any case for Z 13.0–14.5.
3. **Visibility.** Measure the change to the bay-mouth outline at the owner camera and from an underside orthographic view.
   - The visible change may be at most **0.50 mm²** at the owner camera.
   - Report the area that is new in the underside view.
4. **Remaining B14h gates** run on f138 + r9e: N-STOCK, W-SKIN v6, J, G-JOINT-KEY ≥ 0.30 on the 8.5° path, the P5 slice, P-COST and the pack.

### Controls (each must FAIL and be reported)

- **K-tongue:** f137 + r9e with the tongue untrimmed. Expected: t about 5.3–6.9, witness near (27.867, −0.002, 13.275).
- **K-trim-short:** the trim made to the swept envelope offset by **−0.10** instead of +0.10, which leaves the tongue 0.20 proud of the passing trim. This proves the gate measures the flange band.
- **B14h K1–K4** stay in force.

**Attacker:** the challenger runs G-INSTALL with their own reader.

## 2. K-bond-min reminder

**B14g governs.** The control offsets L2 **inward** by 0.010, which must give a spacing of 0.4514 and FAIL. The B14f outward literal that "doesn't fail" on f136j and f137 is the known wrong-direction control. Run the inward control on f138 and report it.

## 3. Fallbacks (ordered)

1. If the visibility check (gate 3) fails, make the trim on the swept envelope offset by **+0.05** instead. The deposited G-INSTALL gap must still be at least 0.02.
2. If that still fails, use (ii), the groove opening, but only if G-MOUTH-N v2 stays at least +0.30 and the uncovered area stays at 0.
3. Otherwise escalate to me with the witnesses. No disclosure can release a part that cannot be installed.

**Cost:** about 0 g, about 0 min of print time and 0 colour changes, plus one fore re-slice. All caps are unchanged.
