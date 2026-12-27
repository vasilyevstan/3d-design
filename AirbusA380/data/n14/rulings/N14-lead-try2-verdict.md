# N14 try-2 verdict (lead) — classification, verdict, integration

**Sources**
- Main-gear report: R14/gear/N14-gear.md, "Try 2" and "complete S4".
  - Gate lines: s3/run2/gate-lines-s4.txt.
  - T-STANCE results: tstance/ctl-roll/t-stance.json.
- Nose report: R14/nose/N14-nose.md, lines 19 and 90.
- Rulings: N14-lead-final.md A1/A7, amend1 M4, amend2 P4a.

**Authority.** The conductor's decision for the absent owner supersedes the amend2 stop rule. It ships "as built, margins disclosed"
only if no failure is a real print, function or owner-visible likeness risk, and only if the challenger agrees independently.
No gate limit is changed here. Each failure is classified, and the fail is kept and disclosed.

## 1. Classification

Key to the class column:
- **RISK** = a real print, function or owner-visible likeness risk.
- **EDGE** = a tolerance edge, with the function proven by a passing functional gate.
- **NOISE/DEFECT** = the reader is below its measurement noise, or the ruling itself is defective.

| # | Failure | Class | Evidence |
|---|---|---|---|
| 1 | WL G-WALL-S 0.449 (0.437 at 0.01 sampling) vs ≥0.45 | **NOISE** (+EDGE) | **Where:** one layer, z 15.494. The inner perimeter bulges outward at the seam: bore r 0.971 against 0.845–0.865 on the layers next to it. WR at the same layer reads 0.547; BR/BL read 0.500/0.501.<br>**Size of the shortfall:** 0.013, which is below the d9 deposit-model spread of 0.059 (−0.036/+0.023, chal C01).<br>**Function:** running gaps 0.139–0.144 PASS; G-RETAIN PASS. No sliding surface is affected, because the bulge is outward. |
| 2 | G-FIT radial minimum WR 0.077 / WL 0.076 / BR 0.061 vs ≥0.08 | **EDGE** | The 0.08 floor is a proxy for free swing. The functional gates pass on all hands: G-FREE (60° sweep, no blocking contact) and G-R 3.32–3.91 ≥ 3.0 at μ 0.40. The axial gap of 0.140 and the 0.20 upper limit both pass. |
| 3 | STOP-SECTOR BR centre 12.050 vs 12.00 ± 0.05 | **EDGE** | The value sits exactly on the limit; the band read is 11.95–12.15.<br>The source band 11.0–13.0 holds with 0.85 to spare.<br>BOGIE-DIR 1.675 and G-ROBUST 2.957 PASS; G-ATT PASS. |
| 4 | G-JOINT-VIS at TO3 1.37–1.89 px / 0.099–0.135 mm | **DEFECT** (mine, P4a) | **The defect:** P4a let the worst camera count in px. But C15's 0.5 px / 0.10 mm is an owner-camera budget (0.10 mm = 0.37 px at 3.72 px/mm). TO3 is a 5050 px photo with 27 px registration RMS, so 1.9 px there is 7% of its own noise.<br>**Owner camera A6:** 0.197–0.247 px and 0.057–0.075 mm, PASS on all hands.<br>**Inputs are assumed worst cases:** the 1.15° assembly yaw and the worst-sign pin float of 0.051. |
| 5 | Q3 hub no-regression, 6 of 12 cells FAIL at 1 px | **DEFECT** (mine, A1/M4) | **Noise:** camera RMS is 10.7–27 px, 10–27 times the 1 px limit.<br>**Owner-camera cells:** both A6 cells score against hubs in the owner's N12 screenshot. So any gear change must "regress" there.<br>**Photo cells:** 4 of 10 worse, 6 hold or improve. That is consistent with noise; the 0.50 mm control flips only 3 of 12.<br>**Likeness is carried by the sourced gates from the same five photos,** all PASS: chrome W 3.722 / B 3.721, travel 3.001 / 3.120, G-ATT, BOGIE-DIR.<br>**Absolute axle position (Q2 = N12 swing + travel), against the critic's per-photo spreads:**<br>• W 0.75 + 3.00 = 3.75, inside 2.22–3.92;<br>• B 0.54 + 3.12 = 3.66, inside 2.42–4.26.<br>So both datum readings are inside the photo spread. |
| 6 | T-STANCE sensitivity: land error not absorbed, gap 0.0496, nose share 2.20–5.63 % | **EDGE** (procedure) | This case is not the ruled assembly. P5 rules gluing on the table, which absorbs the land error, and the nominal case passes: 0.0185, pitch 0.038, roll 0.004, nose 12.1–15.2 %.<br>The "1.51° / 0.373" figure is the B 2.79° roll **control** (ctl-roll), which fails as required.<br>A 0.05 tyre gap is invisible, and the nose share stays above 0. |
| 7 | TAILSTRIKE 12.25° extended control passes at +2.865 | **DEFECT** (control) | The longer legs lift the tail, so 12.25° no longer strikes. The gate passes: +5.768 extended and +2.717 compressed (N12 equal).<br>Fix: replace the control with one at θ0 + 0.5°, where θ0 is the angle at which the same reader gives 0 extended. It must FAIL. |
| 8 | Nose rake: straight sum 2.101 (RSS 1.915) vs ±2.0 | **EDGE** | **Which sum:** the ruling's reachable set is the straight sum, so this is a fail by 0.101°. My A7.1 screen of 1.92 understated the rib term; it is 0.635 linear.<br>**Visibility:** 0.101° over the 15 mm visible leg is 0.026 mm, or 0.09 px at 3.53 px/mm.<br>**Source:** the photo spread is −1.3…+2.5°, which contains it.<br>**How likely:** it needs the rod cocked fully in the bore and both rib bands at their extremes, all at once. |

**Real risks: none found. Every item is EDGE or NOISE/DEFECT, and the evidence is given above.**

**Largest remaining likeness differences, disclosed:**
1. W yoke top sits 1.00 high: 4.20 against 3.2.
2. B absolute axle is +0.66 against the critic's B photo median of 3.00, but inside its spread.
3. The rims have no dish (deferred to N15).

## 2. Verdict

**ACCEPT WITH FIXES: ship as built, margins disclosed.** This holds only if all of the following are met:
- **B1** S-STAND full sweep and K-NECK PASS. Both are still pending, and they block.
- **B2** The replacement TAILSTRIKE control (#7) FAILs on the frozen reader.
- **B3** The challenger independently agrees on #1–#8. A RISK finding from the challenger turns this into the final no-go plus the
  board.
- **B4** Integration (§3) passes with no regression.

## 3. Integration (least disturbance; no new try)

1. **Nose onto the gear plates, as a swap in place.**
   - The N14 nose white barrel and cap replace the N12 N-leg white on **G1W**.
   - The N14 nose rod and yoke collar replace the N12 N-leg alloy on **G1A**.
   - The nose wheels stay as they are.
   - No main-gear object moves, rotates or changes its settings.
2. **Re-slice G1W and G1A once.**
   - Parse the run2 and the new G-code per object. Every main-gear object must have **identical extrusion paths** (a per-object
     path hash; path order is ignored).
   - If they are identical, carry the run2 reads.
   - If any object differs, re-read every deposited main gate on that object once. Its controls must still fail.
   - Read the nose deposited gates on the new slice: rake, chrome, drop, walls, yoke collar, receiver ribs. Then read T-STANCE with
     the deposited nose.
   - The gear cap stays ≤ 4:15 / 48 g / 95.
3. **P1F.** Use the nose-receiver P1F slice that already passed. Check P2 by hash. The stand is +0.70 as passed.
4. **Kit.**
   - Run `pack_n13.sh` → kit-n14. KIT-ID hashes come from the final slices, and the stale-member controls must FAIL.
   - Kit caps stay ≤ 68 h / 920 g / 800 / 4 colours.
5. **Blend.** Update `AirbusA380.blend` to N14: gear, stand, and the P1F nose. Keep N12 as the named alternative (kit-n12 e62fb58e,
   commit 880e5d8).
6. **Owner board.** N12 | N14 at the A6 camera and the 5 photos, plus:
   - this classification table, with every failing margin as measured;
   - Q1 / Q2 / Q3 per gear;
   - the camera RMS (A6 10.66 / old 16.92);
   - the nose rake 2.101 straight sum;
   - the three residuals listed above;
   - the S04 N15 numbers.
7. **README / REVIEW.** Add two assembly steps:
   - glue each fork with its tyres on the table (P5);
   - centre the foot on the boss ends (P4a).
   - Also record the observed-vs-limit labels and the 4° label fix.
