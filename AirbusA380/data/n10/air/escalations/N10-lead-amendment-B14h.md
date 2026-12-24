# N10 lead amendment B14h: N-leg installation release blocker

Binding. Written 2026-12-24 03:30 EET.

**Source:** `validation-challenger-N10-final.md`, section "Release blocker: actual full N-leg installation".

**My CAD probe:**
- the r9 `stl/body/N-leg__fixed__white.stl` sectioned in body Z;
- f136j `socket-N-void.stl`.

## 0. What the collision is (measured)

**The P5 tenon is a vertical prism.** Its section is identical at every Z from 19.935 to 24.0:
- X 26.464–28.515;
- Y ±1.400;
- top at 24.125.

**The P1F socket void leans 1.8° X+ upward.**
- Its X− wall is 26.310 at Z 19.935 and 26.438 at Z 24.0, i.e. +0.0314 per mm.
- Its X+ wall goes from 28.561 to 28.689.

**The ruled stroke is 8.5°.** The challenger's −0.639 X over −4.273 Z gives tan = 0.1494.

**On that stroke, the vertical tenon moves 0.639 toward X− by the time its tip reaches the land.**
- The tip's X− face is then at 26.464 − 0.639 = 25.825.
- The land's X− edge is at 26.310, so the lateral intrusion is **0.485**.
- 0.485 × the 2.80 tenon width = 1.36 mm². The challenger measured 1.2996 mm².
- In CAD, the tip's X− top corner already meets the bore wall after about 0.19 of withdrawal. The gap there is 0.0224 − 0.1176·Δz.
- The challenger's "≥ 0.01724 through-depth" is the **axial slab overlap**: tip top 19.892 − land bottom 19.875. It is not the lateral depth.

**The root cause is my own lineage error.** B13 §G-NLG-BRACE(e), B13a and B14a prescribed an 8.5° stroke, but the tenon and socket were built vertical (1.8° on the socket). The bay is swept on 8.5°, so a pure vertical path then grazes the bay's X+ lower wall instead: 0.1315 mm² at (28.012, 0.006, 13.635).

## 1. Options (a), (b) and (c) rejected, with numbers

- **(a) Tip chamfer, rejected.** The intrusion is 0.485 laterally along the whole X− flank as the tenon passes the land, not 0.017 at the tip. A chamfer of 0.067 removes nothing that matters. A chamfer of 0.54 would remove about 26 % of the tenon section.
- **(b) Land cut, rejected.** Cutting the land's X− mouth edge by the 8.5° sweep (≥ 0.54) takes G-MOUTH-N v2 from +0.304 to about −0.24. That is a visible open mouth, and it also invalidates b-ring and b-open.
- **(c) Two-step path, rejected.** The tenon engages the land over 4.19 of the 4.397 stroke, which leaves no segment to split. Its vertical part is the zero-angle path, which grazes the bay (0.1315 mm²).

## 2. Ruling: align the tenon and the socket to the ruled 8.5° stroke (shear about the land plane)

Nothing changes at or below the land, so the land, ring, mouth, bay, brace and every gate that has passed on them stay valid.

**Gear (P5 N-leg, r9d → r9e).** The gear builder applies this edit:
- Shear only the tenon above Z_L = 19.935: x' = x + 0.14945·(z − 19.935). The y and z coordinates are unchanged.
- Use the exact B13 axis vector if it differs in the fourth decimal.
- The section at every horizontal Z stays identical, so the key, the flank, the key-corner flat, the shoulder, the flange and the seat datum are unchanged.
- The tip moves X+ by 0.626 at Z 24.125.
- Below Z 19.935, nothing changes.

**Airframe (P1F, f136j → f137).** The airframe builder applies this edit:
- Rebuild the socket-N void so that its Z 19.935 section is **identical** to today's (X 26.310–28.561, Y ±1.50, with the key chamfer).
- Extrude that section along the same 8.5° axis to the existing roof height, 24.408.
- The roof is unchanged in Z, and the tip gap is unchanged.
- Today's 1.8° lean is retired.
- This gives constant seated clearances of X− 0.154, X+ 0.046 and Y 0.10 per side, which is the land's values carried up the bore.

**G-NLG-IFACE exception.** The tenon key, flank and seat are now evaluated in horizontal (body-Z) sections, not perpendicular to the leg. The values must be unchanged from r9d.

### Gates (deposited, both builders)

1. **G-INSTALL (new; replaces `g_insert_reg` for the N-leg).**
   - Move the complete packed deposited P5 N-leg (all slabs, both colours, brace included) along one continuous straight 8.5° trajectory.
   - Range: from the seated assembly pose to fully clear, meaning no leg capsule within the bounding box of P1F's stock.
   - Step ≤ 0.02 along the stroke; Z is continuous, not snapped to layers.
   - Test every axially overlapping capsule pair against all packed P1F stock: walls, key, roof, land, bay and brace notch.
   - **PASS:** 0 intersecting pairs and a minimum lateral gap ≥ **0.02** at every step.
   - Report both endpoint poses and the minimum-gap witness.
2. **The land below Z 19.995 is unchanged.**
   - The f137 G-code inside X 17.5–29.5 and |Y| ≤ 2.5 at Z ≤ 19.995 must equal f136j's with 0 changed moves.
   - If it does, B14a/d/e/f/g carry over: (a)–(h), b-open, b-ring v2, b-sym, G-NBAY-CLR, G-NBAY-SUP and G-MOUTH-N v2.
   - If any move changes, all of them are re-run.
3. **N-STOCK** around the leaned void stays at or above its B10-ruled floor. Also re-run W-SKIN v6 and J for P1F.
4. **G-JOINT-KEY** stays ≥ 0.30 for wrong-hand and 180°, evaluated on the 8.5° path.
5. **The P5 slice** has 0 new support and 0 isolated starts; the tenon's 8.5° lean is a trivial overhang.
6. **P-COST and the pack** are re-run (`kit_chain` reading model_settings and filament_maps, per the conductor).

### Controls (must FAIL, each reported)

- **K1:** kit-b15F (r9d + f136j) on 8.5°. Witness (26.068, 0.027, 19.892), 1.30 mm².
- **K2:** kit-b15F on the 0° path. Witness (28.012, 0.006, 13.635), 0.13 mm².
- **K3 (threshold):** the r9e tenon sheared at only 5.0° (0.0875 per mm). Predicted land intrusion 0.0619·Δz − 0.154 > 0 for Δz > 2.5.
- **K4:** the r9e tenon in the old f136j 1.8° void. This interferes at the seated pose (tip X+ 29.14 vs void 28.69), which proves both edits are needed.

**Attacker:** the challenger re-runs G-INSTALL with their own reader on the rebuilt pack.

## 3. Fallbacks (ordered)

1. **F1:** if N-STOCK or G-INSTALL fails, for example at the brace, retire the 8.5° stroke.
   - Install along a straight path inside the measured tenon/socket window, CAD θ ∈ [−0.6°, +2.1°]; the socket axis is 1.8°.
   - Re-cut the bay and C07 fill with the r9d leg swept along that path + 0.33.
   - Re-run every land, ring, bay and door gate. The belly-opening growth must be ≤ 0.15, and G-NLG door coverage must still hold.
2. **F2:** escalate to me with the G-INSTALL witness. (a), (b) and (c) stay rejected, and no disclosure can release a part that cannot be installed.

**Cost:** about 0 g, about 0 min of print time and 0 colour changes, plus re-slicing P1F fore and P5 (about 45–60 min). All caps are unchanged.
