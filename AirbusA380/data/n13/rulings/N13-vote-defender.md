# N13 plan challenge — defender

**Direction: AGREE with the captive slider, unchanged approximately 10° pose, and a main-gear-first proof. Plan: AMEND before release.** The most important correction is the captive-head envelope, not another visible mechanism. No N13 build or print is accepted here.

Votes: **R1 AMEND; R2 AMEND; R3 AGREE; R4 AMEND; R5 AMEND; R6 AGREE; R7 AMEND; R8 AMEND; R9 AMEND; R10 AMEND; R11 AMEND.**

Read-only. I did **not** duplicate the gear builder's R11 step-1 B packaging/kinematics screen, run its proposed geometry, or calculate new deposited friction. The new independent work below is ruling cross-section arithmetic, packed N12 cost-header accounting, and consistency checks against the supplied camera/reference data.

## Sources and measurement status

- **[L]** `S13/N13-lead-ruling.md`, sections R1–R11; the plan being challenged.
- **[B]** `S13/BRIEF-N13.md` and independently viewed `owner-N13.png`, **1517 × 345 px**. Same aircraft, visibly extended mains on the stand, static-height legs and **22 tyres** on the table; no swaps/loose parts; **0.45 mm** floor and **4 colours**.
- **[D]** `S13/N13-def.md`, especially D02–D08: independent N12 measurements and the approximately **2.5 mm / 11–12 px** initial visibility screen.
- **[C]** `S13/N13-chal.md`, C03–C06. These are the challenger's deposited measurements, not independently repeated N13 results.
- **[S]** `S13/N13-critic.md`, §§3–5, and `R13/critic/owner_n13_cam.json`. Camera JSON independently read: **12 points**, RMS **5.400341 px**, gear residuals **0.966–2.988 px**. Ruling/critic local axial projection factors **5.11 W / 4.89 B px/mm** are inputs, not a new defender camera solve.
- **[G]** Independently read `AirbusA380/scripts/n10/gear/g1/r9/e/srcp/n10_g1_geom.py`, `LEG`, `SPIG`, `NOSE`, lines **38–66**.
- **[K]** Independently opened the **9 packed G-code headers** in published `AirbusA380/AirbusA380.gcode.3mf`, kit `e62fb58e…`. This is direct packed-byte cost evidence, not the older staged pack's README.
- **[P]** Current `AirbusA380/README.md`, `REVIEW.md`, N12 entry; `aircraft-experts/PROCESS.md` and `LESSONS.md`.

`S13` is this report directory; `R13=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13`. Calculations below are millimetres at **1:200** unless labelled pixels. Geometry screens are not printed performance.

## R1 — AMEND: retain the mechanism, correct its hidden capture envelope

**Defence.** Round visible pistons **Ø1.50 W / Ø1.45 B**, moving pads, an open-top tube and an existing-shoulder/tenon cap are simpler than external rails, springs or a miniature lock. There are **4 additional main cap insertions/glue closures**, or **5** with an extended nose; they must earn their place through captive retention. [L R1, R5]

**Strongest counterexample — independent arithmetic.** With a round throat `d + 0.30`, opposing capture **0.20**, chamber clearance **0.15/side** and CAD walls **0.52**, the minimum diameter across the capture direction is:

`OD ≥ d + 0.30 + 2×0.20 + 2×0.15 + 2×0.52`.

This gives **3.54 W / 3.49 B mm even centred**, against prescribed **2.85 / 2.80**. Allowing **0.15 mm** eccentricity while retaining both ledges adds **0.30**, yielding **3.84 / 3.79**. A rounded rectangular head does not remove this necessary width across the opposing capture direction. These are lower bounds for that architecture, not a completed package. [L R1.1–2, R3; arithmetic]

The exposed gland's piston-bore wall alone is satisfactory on paper: **0.525 mm** for both hands. It is the head chamber, not the visible piston bore, that is missing stock. [L R1; `(2.85−1.80)/2`, `(2.80−1.75)/2`]

**Exact amendment:**

> Keep Ø2.85 W / Ø2.80 B as the exposed gland envelope, not a mandatory diameter over the captive-head chamber. Before accepting the B screen, report the head/chamber section, worst permitted eccentricity and surviving wall. For this opposed-capture/open-top architecture, provide a hidden local chamber envelope at least the calculated requirement (3.84 W / 3.79 B at 0.15 eccentricity and 0.52 CAD walls), or prove an alternative section satisfying unchanged G-WALL-S/G-RETAIN. Do not reduce capture or wall thresholds. Any visible enlargement or receiver beyond R4's corrected envelope returns to the lead; do not add an external keeper. Set L to satisfy G-EXTEND **and** G-YAW/G-TILT, whichever is largest.

No extra loose ring, disc or pin is authorised. The cap remains the complete existing shoulder-plus-tenon subassembly, not a new miniature loose keeper. [B; L R1.3]

## R2 — AMEND text only: the strokes are a reasonable visible compromise

**Defence — independent projection arithmetic.** Nominal **2.70 W / 2.40 B** gives **13.797 / 11.736 px**. At the lower deposited bounds **2.55 / 2.25**, it still gives **13.031 / 11.002 px**, above R7's **12 / 10.5 px** minima. This is a substantial change, not the rejected **1.2 mm** compromise. Actual final renders remain necessary. [L R2, R7; S projection factors]

**Strongest counterexample.** R2 quotes B photographic deficits **2.69–3.21 mm**, then says the chosen cap loses only **0.3–0.4 mm / 1.5–2 px**. At nominal **2.40**, that quoted range leaves **0.29–0.81 mm**, approximately **1.42–3.96 owner-camera px**. An invariant smaller loss is not supported by the stated range. Lowering the gland **0.40** must not also be counted as **0.40 extra pivot stroke** while the compressed pivot datum stays unchanged. [L R1.2, R2, R3; arithmetic]

**Exact amendment:**

> Retain W 2.70 ±0.15, B 2.40 ±0.15 and provisional N 2.80 ±0.15. Describe B as a visibility/packaging compromise, not a match to every photo: the quoted B photo range leaves approximately 0.29–0.81 mm nominal residual, to be replaced by the final registered per-hand values. Treat AC p87 pit differences as supporting estimates, not certified oleo stroke. Report pivot travel, gland relocation and visible chrome separately.

Do not increase B to **2.60** merely to chase a photo mean before the stand/receiver proof. [L R2, R6]

## R3 — AGREE: hard seating, retention and bounded play are worth their cost

**Defence.** A **1.01 mm²** backed compression land, a printed rim/shoulder datum, **0.10 N** retention, **±3°** yaw and **4.5°** tilt prevent an attractive but loose hanging assembly. The **8.03 N / 8 MPa** land calculation is a digital contact-area screen, not a physical PLA strength certificate. [L R3; C C04]

**Strongest counterexample — independent arithmetic.** At nominal radial gap **0.15**, `2g/L` is **7.473° W** for **L=2.30**, but **4.352° B** for **L=3.95**. W needs approximately **L≥3.820 mm** under that approximation to meet **4.5°**; B has only about **0.005 mm** extra radial-gap allowance at its minimum L. Thus the R1 minima are not pre-approved hardware. [L R1.4, R3; arithmetic]

**Disposition.** R3's actual maximum-clearance gates already reject that W example; preserve them. R1's amendment makes their binding effect explicit. No spring or detent substitutes for the hard compression land. [L R3, R7]

## R4 — AMEND: one local P1F reopening is justified, but Ø3.00 is not yet a valid receiver

**Defence.** Reopening **one P1F plate**, while keeping **P1A/P2/P3** byte-identical, is preferable to an external body-gear mechanism. Correcting only the fore half of the aft-belly contour would leave the **X263.6** joint mismatch; it is properly deferred. [L R4, R9]

**Strongest counterexample.** The corrected B hidden chamber lower bound **Ø3.79** cannot enter a **Ø3.00** pocket. At the same **0.10/side** installation clearance, its pocket needs at least **Ø3.99**, before actual roof/cap shape. Also, the two existing locality boxes do not authorise an arbitrary new nose receiver. [R1 arithmetic; L R4–5]

**Exact amendment:**

> Freeze R4's pocket from the accepted B head/chamber/cap envelope, not Ø3.00 in advance. Preserve 0.10/side installation allowance, 0.15 tip gap, ≥0.45 deposited neighbour walls, support-free roof and the two stated locality boxes. For a Ø3.79 hidden B chamber the corresponding round pocket is at least Ø3.99. If the accepted envelope cannot meet locality/walls, invoke F3 rather than enlarge scope silently. A nose receiver requires a separately named lead-approved box before the single P1F slice; otherwise invoke F2. Preserve all unrelated airframe and stand-socket geometry.

This is a handoff requirement, not a second B screen.

## R5 — AMEND: optional nose work must not delay or misdescribe the main-gear result

**Defence.** N is outside the **1517×345** owner crop. Four visibly extended mains are the first persuasive result; the **2.80 mm** nose is a conditional full-aircraft improvement, not a reason to restart the mains. F2 is appropriately explicit. [B; L R5, R10]

**Strongest counterexample.** The current NOSE source has **`cyl=1.70`, `pis=1.12`**, so “piston Ø1.70 → keep 1.70” is not an accurate statement of the source parameters. Also, a late nose receiver after R11 step 2 would require a second P1F slice, contrary to the single-slice scope. [G lines 64–66; L R4, R5, R11]

**Exact amendment:**

> Identify the actual existing moving nose surface and its diameter before specifying the new piston; do not call cyl=1.70 the existing pis=1.12. Keep N=2.80 as one conditional trial only. Decide nose receiver/no receiver before freezing P1F; if it is not ready, choose F2 and proceed with mains. With F2, state “four main oleos extend; nose leg remains N12 static”, never “all five oleos extend”.

No extra nose proof plate or second body re-slice is authorised.

## R6 — AGREE: keep the pose; use the already-ruled height fallback if required

**Defence.** Approximately **10°**, the bit-identical stand socket and the existing white s4a shape isolate the requested **relative gear drop**. A pitch/column change alone produces **0 mm axial travel** and must not count as the fix. [L R6; B; D D07]

**Strongest counterexample — independent arithmetic.** The quoted **42.97 mm** BL witness minus the upper B stroke **2.55×cos10.25°** is approximately **40.461 mm**, below **40.50**. Nominal **2.40** passing does not guarantee the whole stroke tolerance passes. This is a conservative inherited-datum screen, not the final deposited witness. [L R2, R6–7; arithmetic]

**Disposition.** R6 already authorises **+0.50 mm** if deposited S-HEIGHT fails. Apply it to the actual worst permitted stroke/pose, not just nominal extension; re-slice and gate it if used. Do not claim “stand unchanged” until that result exists. Do not spend the extension on a steeper pitch. [L R6–7]

## R7 — AMEND: preserve real gates, not blanket baseline failures or mean-only likeness

**Defence.** The owner thresholds are consistent with R2: the minimum deposits predict approximately **13.0/11.0 px**, greater than the local supplied gear registration residuals up to **2.99 px**. Full-stroke checks, a real set-down sequence and retained **22-tyre** stance protect the owner requirement. [L R7; S JSON; independent arithmetic]

**Strongest counterexamples.**

1. “N12 as candidate first must FAIL” cannot apply to unchanged re-runs/locality: R4 explicitly requires N12-P1F to **PASS**, and N12 already passes its table/pivot checks. [L R4, R7; P]
2. A signed mean of **+2 and −2 mm** is **0**, so a mean-only G-PHOTO-POS can conceal two conspicuously wrong hands. [L R7; arithmetic]
3. G-EXTEND's **2× at μ0.40** remains conditional Coulomb mechanics; it is not a measured guarantee of breakaway at **μ0.80**, glue contamination, seam drag or physical roughness. [L R0 D4, R7; C C03]

**Exact amendment:**

> Run N12 as the failing baseline for added travel/owner visibility/photo-position and z-fighting requirements; run it as the known-good baseline for unchanged re-runs and R4 locality. Give every new predicate its own wrong-input control rather than requiring every N12 row to fail. G-PHOTO-POS reports all 8 frozen signed residuals, their absolute values, mean absolute residual and maximum; use mean absolute residual ≤1.0 mm and mean absolute improvement ≥1.5 mm, with no absolute per-hand regression against N12. Unknown/occluded picks remain unknown, not zero. Keep G-EXTEND ≥2.0 at μ0.40 as a digital screen; do not claim tested PLA breakaway or automatic physical cycles. F1 is a named hand-set mode, not a G-EXTEND PASS.

No new photographic session, decorative gate or enlarged mechanism is requested.

## R8 — AMEND: fix the viewport without changing print likeness or losing coverage

**Defence.** A derived display mesh costs **0 extra print hours, grams or colour changes** when print meshes remain identical. The screenshot's torn title/fin appearance merits correction; it is not evidence that the printed colour boundary is wrong. [B image; L R8; S S13-02]

**Strongest counterexamples.** Deleting a whole white triangle that is only partly covered by a colour patch leaves an uncovered hole. And the hard-coded **115/115** old print count can omit the **4–5 added cap objects** while appearing complete. These are coverage/source-identity faults, not reasons to reopen P3. [L R1, R5, R8; P old count]

**Exact amendment:**

> Delete only white faces wholly covered by the coincident colour union; prove uncovered white coverage and colour-boundary position unchanged. Partial coverage uses the already-ruled +0.02 display-only fallback rather than deleting exposed stock. Derivation includes all visible colour pairs, not just the named nacelle example. KIT-MATCH enumerates the complete N13 print manifest, including every tube/cap, and reports N/N; 115 is only the N12 baseline count. Display meshes are excluded from print export, and their derivation/offset is disclosed.

Keep the **0.02 mm** fallback display-only; it is not a new engraved or raised printed livery. [L R8]

## R9 — AMEND accounting only: the main work earns the modest premium

**Defence — independently read packed costs.**

| N12 packed item | Total estimated time | Per-slot summed mass |
|---|---:|---:|
| G1W / plate 5 | 1:21:18 | 15.81 g |
| G1A / plate 6 | 1:08:31 | 12.11 g |
| P0 / plate 9 | 0:53:49 | 10.36 g |
| These three | **3:23:38** | **38.28 g** |
| P1F / plate 1 | **21:40:18** | **240.66 g** |
| C1 / plate 8 | **0:22:23** | **1.78 g** |

Mass **38.28** is packed per-slot accounting; older plate totals say **38.27**, a **0.01 g** rounding difference. [K; P]

The raised **gear 4:15 /48 g/95** and **P1F 21:55 /244 g/195** caps permit a premium over actual N12 of at most **1:06:04 /13.06 g/+25 changes**, before a changed C1 or stand. They imply approximately **55:31:13 /697.71 g/711** without C1, or **55:53:36 /699.49 g/711** only if C1 remained at its old cost. These are cap-based bounds, **not an N13 slice prediction**. Changes use published **74 gear +191 P1F**, against new **95+195**. [K; P; L R9; arithmetic]

That premium is justified for approximately **14/12 px** of genuine drop and complete P0 assemblies; a tiny new tail line would not buy the same result. [R2 arithmetic; L R9]

**Strongest counterexample.** Rebound C1 and a raised stand can add cost outside the two changed groups; reporting **711** as the final kit count before those slices would undercount. The extra **4–5 cap assembly operations** are absent from a grams-only justification. [L R1, R5–6, R9]

**Exact amendment:**

> Keep the stated gear/P1F/global caps. Count changed C1 and any stand fallback from their actual packed headers, including purge, preparation and transitions. Report both complete-kit totals including C1 and the optional-C1 exclusion; neither may silently assume unchanged C1 cost. Name the 4 main cap closures, plus the optional nose closure, in the assembly/cost disclosure. No new plate, fifth colour, tail decoration or P2/P3 reopening is authorised by spare global headroom.

## R10 — AMEND F3: its 2.10 floor contradicts the actual acceptance band

**Defence.** Same-hardware hand-set F1 avoids a detent; F2 prevents an unseen nose issue from blocking the main result; F4 correctly rejects another static refresh. The ordered bounded tries are preferable to indefinite friction tuning. [L R10; B]

**Strongest counterexample — independent arithmetic.** B **2.10 mm** projects to **10.269 px**, below **10.5**, and both **2.10 and 2.20** fail R7's physical **2.25 mm** minimum and G-STROKE **2.40±0.15**. Thus “do not ship only if <2.10” would authorise a failing fallback. [L R7, R10 F3; S factors]

**Exact amendment:**

> F3 may reduce B only while every final deposited B stroke remains within 2.25–2.55 mm and all unchanged owner-visibility, photo, stance, wall, retention and stand predicates pass. If the largest package cannot reach 2.25 mm, do not ship as complete: send the measured no-go and W-only comparison for owner choice. A W-only preview is never N13 completion. F1 remains hand-set extension only; automatic table seating and all other safety/geometry predicates still pass. Disclose manual pulls without calling G-EXTEND a PASS.

No spring, latch or gate weakening is the next fallback.

## R11 — AMEND sequencing: avoid a late second P1F slice

**Defence.** The already-started **60-minute B screen** attacks the tight package first. The independent **45-minute** display task need not hold it up. The **90-minute P1F**, **120-minute gear** and **60-minute final** boxes are bounded tasks, not permission for a fresh panel. Their sum with B is **375 agent-minutes**, not elapsed wall time because some work can run in parallel. [L R11]

**Strongest counterexample.** Step 2 slices P1F before step 4 decides a nose receiver, while R4 requires that receiver in the **same single P1F slice**. This can waste another approximately **21:40** owner print commitment or another full slicing/gating pass without improving the owner-visible mains. [L R4–5, R11; K P1F baseline]

**Exact amendment:**

> Keep the current B builder and screen; do not duplicate it. Before the sole P1F slice, freeze the accepted B receiver envelope and a nose receiver decision (ready and lead-boxed, or F2 static). Publish a matched main-gear owner-camera preview as soon as W/B geometry exists; a preview is not print acceptance. Each builder supplies a first useful artefact/blocker within 20 minutes and obeys the PROCESS 15-minute no-progress escalation. Reuse unchanged P1A/P2/P3 bytes and evidence by hash. Final pack and blend use the same frozen print manifest; no late nose/cap changes after the slice.

## Priority and restraint

1. **Actual main drop first:** approximately **13.8 W /11.7 B px**, against **0** N12 travel. Keep pitch/camera fixed. [R2; B]
2. **Hidden capture and guide next:** corrected **3.84/3.79 mm** chamber screen, not bulky external collars. Preserve the visible gland envelope if possible. [R1]
3. **One body reopening, complete P0:** spend the capped **≤1:06:04 /13.06 g/+25** scoped premium only after the B proof. [R9]
4. **Viewport cleanup:** **0 print premium**; never use a display-only drop to pass physical travel. [R8]
5. **Optional nose last:** **0 owner-crop pixels** gained; choose F2 rather than trigger a late body re-slice. [R5, R11]

**Do not add:** springs/magnets/detents, loose pins/rings, moving scissor links or hoses across the slider; swapped gear sets; a taller/steeper pose as a substitute for travel; a fifth colour; extra printed livery thickness; tail rivets/rudder/rub-plate/APU work this round; a P1F-only aft-belly correction across the **X263.6** joint; a new P2 fence slice merely because the kit has budget left. Leave unprintable micro-hardware out, retain integral existing detail, and reserve engraved/colour-boundary details for their own evidenced scope. [B; L R9–10; P printing floor]

**Release blockers from this plan review:** unresolved head/chamber/receiver envelope; fallback stroke inconsistent with the **2.25 mm** B floor; incomplete final manifest or cost accounting. All automatic-operation claims remain digital/conditional until physically tested. The current B builder's result, not this paper review, decides whether the smallest mechanism actually fits.
