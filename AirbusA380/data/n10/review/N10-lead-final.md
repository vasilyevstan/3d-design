# N10 LEAD FINAL: kit-b15G

Binding. Written 2026-12-24 05:15 EET.

**Artifact:** `R/n10/air/a3/kit-b15G.gcode.3mf`
- **sha256:** `3a9b9d6b8b80532d617771a3b51d34fecda71a5126f4448251025b614e058861`. I recomputed it myself; it matches.
- **Contents:** f139c (P1F sha `669ed9a8…`), gear r9e and stand b10 s2c.

## VERDICT: ACCEPT, on this exact sha

There are no kit blockers. The publication conditions in §4 are documentation and packaging steps; they do not change the kit.

## 1. Acceptance list (my own evidence first, then the bound reports)

| # | Item | Evidence | Result |
|---|---|---|---|
| 1 | Pack identity | My `shasum` = 3a9b9d6b…; 9 plates P1F, P1A, P2, P3, G1W, G1A, STAND, C1, P0. The challenger reports byte-delta vs b15F: only the P1F and G1W G-code changed. | PASS |
| 2 | Cost caps 68 h / 920 g / 800 changes / 4 colours | My reading of the G-code headers: total estimated time **53.99 h**, **676.74 g** for the full 9-plate pack. The conductor's 53.62 h / 674.95 g excludes plate 8 (C1 coupon, 0.38 h / 1.79 g). Colour changes: 679 `M620 S#A` across the 6 multi-colour plates, minus 6 initial loads = **673**. AMS colours used: #F3F1E9, #383C42, #A9ADB2, #CF263B = 4. | PASS (margins 14.0 h / 243 g / 127 changes) |
| 3 | N-leg installation (B14h/i/j) | Challenger, complete packed leg (178 slabs vs 101 P1F slabs, 67,086 pair evaluations): **0 overlaps**, minimum gap **0.02765**, Lipschitz lower bound 0.02627 (≥ 0.02), seated gap 0.0327, fully clear at 16.17. K1 1.2996 mm² and K2 0.1316 mm² FAIL; K3 and K4 FAIL (builder). | PASS |
| 4 | G-FIT-N (B14j) | Challenger, 81 sections: X+ **0.0861**, ±Y 0.100, X− 0.154 (land datum, ≤ 0.16). K-wide 0.1461 FAILS. | PASS |
| 5 | G-JOINT-KEY on the 8.5° path | Wrong hand **0.402**, 180° turn **0.339** (≥ 0.30). The bounding-rectangle negative reads 0.163 and FAILS. | PASS |
| 6 | Land and ring (B14d–g) | Reach **0.83976** (≤ 0.85); maximum spacing 0.41646 / **0.44181** (≤ 0.445); backing 0/0/100 %; b-sym spread 0.00317. Controls FAIL: stock-deletion 0.530, inward K-bond-min 0.4514, K-hop, K-seam. | PASS |
| 7 | Land-seat (d) | Production `--cad-fill`: **0.159** (≤ 0.21), 0 isolated starts, CAD 45.02° (≤ 45.5). `--ctl-del-below` reads 0.741 and FAILS. | PASS |
| 8 | NBAY CLR / SUP | CLR **0.30399** (≥ 0.30); SUP 0 mm³. Controls FAIL: wall −0.02 gives 0.288; the planted capsule gives 0.0262 mm³. | PASS |
| 9 | W-SKIN v6 (exterior rule) | **0.0250**, no off-seam chain. Starboard negative 0.0850 and port negative 0.0951 both FAIL. 179/179 exposed flank samples are retained. | PASS |
| 10 | N-STOCK | 1.329 builder, 1.362 challenger (≥ 1.20). K-hole 0.550 and the neck channel 1.113 both FAIL. | PASS |
| 11 | Gear r9e | `g1/r9/e/gate-lines.txt` has 716 lines. My scan finds **no FAIL line outside INFO or controls**. The builder's count is 220 gates / 0 FAIL / 147 controls FAIL. Hang seats 3.99–4.02° body. | PASS |
| 12 | Owner MUST: stand | Pitch 14.88–15.00. World bogie angles **−11.30 / −11.28 / −11.15 / −11.24** (rear-low, inside [−12, −9]). Belly 48.19 (≥ 45). Lowest tyre 34.37 (≥ 25). Tip **24.2°** (≥ 12). Stand 20.91 g (≤ 80). | PASS |
| 13 | Owner MUST: table | 22 tyres within **0.0092**; level; nose share 15.2 / 12.1 % (≥ 2.0). Bogies sit ≥ 2° off their stops. | PASS |
| 14 | Likeness | Critic FINAL ACCEPT on b15F. The B14i visibility delta b15F→b15G is 0.0000 / 0.0000 / **0.0625 mm²** (≤ 0.50), and the +0.5 bump control FAILS, so the verdict carries to b15G. | PASS |

### Dispositions ratified

- **LAND-ID as INFO: ratified, with the challenger's counts.**
  - The differences are 9 moves vs f137 and **11 vs f138c**, all on layer Z 19.8752 at X 20.99–25.65. None of them is on the three ring loops.
  - B14j gate 3 required the full ring and land re-measurement "in any case", and items 6–8 pass. Move identity was a shortcut that the re-measurement replaces.
- **f139 → f139c (one-pass trim): ratified.**
  - The geometry is as ruled: X+ +0.040 measured, giving 0.0861. The tongue trim is unchanged in effect: K-tongue 0.3095 and K-trim-short 0.0773 both FAIL.
- **G-CONCEAL-2 envelope ("lead to confirm"): confirmed.**
  - The ruled pivot round r 2.75 (+0.05) is the disclosed Ø5.50 captive-eye drum (B13 S05).
  - The band-only reading of 2.68–2.90 mm² is that drum and is recorded as INFO.

## 2. Final disclosure list (README, verbatim intent)

1. **Scale and sizes.** The model is 1:200, with a two-part fuselage glued at the joint. The kit is 9 plates: **53.99 h / 676.74 g / 673 colour changes / 4 AMS colours** (white #F3F1E9, charcoal #383C42, alloy #A9ADB2, red #CF263B). Plate 8 (C1, the fit coupon) is optional: 0.38 h / 1.79 g; without it the kit is 53.62 h / 674.95 g.
2. **Bogie angle on the stand (owner choice, B14).** On the 15° stand the main bogies hang **rear-low at −11.2° ± 0.1°** in the world frame. The real A380 at lift-off shows about −4° to −6° at about +10.5° pitch, so the model is about 5–7° steeper by design. On the table the bogies swing level and all 22 tyres touch.
3. **NLG forward doors.** These are a closed slab, **9.00 × 4.00 × 3.90**, which is thicker than the scale sheet doors for printability (B11). The aft leg doors hang open.
4. **BLG pivot.** The captive-eye drum is **Ø5.50**, sitting 0.90 below the beam. It is visible from low angles (B5/B13).
5. **F-L bogie track.** The outboard bogies sit **+0.50 / +0.60 per side** wider than scale, for sweep clearance (B4).
6. **WLG stop tail.** It is visible up to **0.75 mm²** (measured 0.733) in the owner table view (B13 C02 fallback).
7. **Nose leg assembly.** Insert the leg **along its raked 8.5° axis** (tip first, upward and aft), dry-fit first, then glue. The key prevents wrong-hand or 180° fitting. A straight-up push does not seat.
8. **Stand use.** Lift the model straight off along the peg axis; do not lever the neck. The neck is 9.80 wide against the original's 7.6, for stiffness and support-free printing.
9. **Support cleanup.** Clean the wing-socket support as documented (C08). The nose bay prints without support (C07 counterbore).

## 3. The three largest remaining likeness differences

1. **The bogie hang is 5–7° steeper than at a real lift-off** (−11.15 to −11.30 vs about −4 to −6). This is the owner's binding B14 choice, matching 626d075, and it is visible in every stand view.
2. **The N-doors slab is 9.00 × 4.00 × 3.90.** It is about +2.5 thicker and wider than scale. It reads as a small white block ahead of the NLG in side and 3/4 views and partly masks the forward brace (critic, b14-3 and b14-4).
3. **The main gear is heavier than scale.** The BLG Ø5.50 drum sits 0.90 below the beam, and the F-L track is +0.50 / +0.60 per side. It is quiet in the rear-low hang, but it is the largest gear-scale error at low camera angles.

The stand neck chord, 9.80 vs 7.6 (+2.24), is a stand difference and is not counted among the aircraft differences.

## 4. Publication conditions (conductor; not kit changes)

1. **Rebuild the published files from the exact shipped sources** (f139c + r9e + s2c), with a SHA-256 manifest. This covers `stl/`, `AirbusA380.blend`, `views/` and `data/`. The critic's display blend `963d9449…` was built from r9d / f136j. The visible delta is only 0.0625 mm², but the published STLs and blend must be the shipped ones. Re-run G-BLEND-CLEAN (0 ghosts, 0 hidden meshes, 5 AMS materials) on the rebuilt blend.
2. **Write `README.md`** with the §2 disclosures, plate and slot table and assembly steps. **Write `REVIEW.md`** with the panel verdicts (challenger ACCEPT, critic ACCEPT, lead ACCEPT) and the sha above, with N9 linked by commit SHA.
3. **Add to LESSONS:**
   - Test any assembly path with one continuous trajectory of the complete part, never two readers that each cover half.
   - A ruled stroke must be parallel to every mating feature it passes: tenon, bore and key tongue.
   - Report slab-overlap depth separately from lateral penetration.
   - A threshold must be measured in the width model it was derived in.
   - Check every negative control's direction against the geometry before ruling it.
