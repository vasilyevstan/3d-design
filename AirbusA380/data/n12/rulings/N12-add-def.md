# N12 defender addendum — B1–B3 on the final bytes

**VERDICT: ACCEPT WITH FIXES. Configuration accepted; release remains pending B2/B3.**

| Previous blocker | Disposition at this inspection |
|---|---|
| **B1: final blend still had white starters** | **CLOSED**, independently confirmed on final blend `cee0dadf…`. |
| **B2: final-sha validation addendum** | **PARTLY CLOSED / OPEN**: final kit-match, starter, direction, tail sweep and boards are recorded; **completed K-NECK / final G-LIFT v4b addendum remains required**. |
| **B3: truthful final documentation** | **PARTLY CLOSED / OPEN**: the substantive disclosures are present, but the exact text fixes below are needed. |

This is not a recommendation to change the geometry, revert to N12-RL, add telescoping legs or re-slice the body.

## Sources

- **S**: `/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/N12`.
- **R**: `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012`.
- **[M]** Independently hashed and opened `R/n12/publish/gear/AirbusA380.blend`: **`cee0dadfc28e0498c941d5cde2d855df689c7bac106b25c9e106ded67cc94806`**.
- **[K]** Independently rehashed final kit `R/n12/conductor-pack/kit-n12.gcode.3mf`: **`e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`**. Its bytes are unchanged from my independent nine-plate source/accounting check in `S/N12-def-val.md`.
- **[F]** `R/n12/gear/fin/final-run.out`, final kit-mode build, completed **19:12:27**, exit **0**; final-sha measurements and controls.
- **[P]** Final lit `R/n12/publish/gear/views/n12/engine-ams-N11-vs-N12.png`, final `boards.json`; photo angle data in `R/n12/critic/pnp_results_v3.json`.
- **[RD]** `S/docs/README-N12-draft.md`, especially introduction, “How it was checked”, Disclosures → New in N12 **1–10**, Fixed in N12, and the three largest differences.
- **[RV]** `S/docs/REVIEW-N12-draft.md`, N12 entry.
- **[DD]** Corrected `R/n12/publish/conductor/DISCLOSURE-kitmatch.md`.
- **[AG]** `R/n12/publish/conductor/ASSEMBLY-gear.md`, especially §1, §5, §7.
- **[ST]** `R/n12/air/s4/s4a-gates-world-dep.log`, `s4a-glift-d-dep.log`; these identify stand plate **`c98026832589…`** and deposited gear inputs. The inspected lift log records **G-LIFT v3**, with the K-NECK search/sweeps but no completed K-NECK control result.
- **[L]** `S/N12-lead-ruling.md`, amendments 1/2; my preceding `N12-def.md` and `N12-def-val.md`. AC pit data do not directly authenticate an oleo stroke; the operating-attitude figures in the initial review came from a secondary FCTM/FCOM summary, not AC.

All model checks below were fresh headless Blender reads without saving or changing the model. Only this report was written.

## Numbered findings

### D01 — CONFIRMED: B1 is closed

**[M, K, F, P]** Both independently computed hashes match the requested final bytes.

Raw-mesh BVH rays through each starter axis give:

| Starter | First face X, body coordinates | First-hit object/material |
|---|---:|---|
| InL | 111.095451 mm | `GP7270-InL-2`, AMS2 charcoal |
| InR | 111.095451 mm | `GP7270-InR-2`, AMS2 charcoal |
| OutL | 149.645447 mm | `GP7270-OutL-2`, AMS2 charcoal |
| OutR | 149.645447 mm | `GP7270-OutR-2`, AMS2 charcoal |

This holds in **both Table and Stand scenes: 8/8 checks charcoal**. Unlike the previous blend, none of the four forward faces belongs to white nacelle −1.

The final-run record separately reports:

- **0/0 white pixels**, **832/828 charcoal pixels** at the two cameras.
- N11 control **833/831 white pixels**, fails.
- Four individual starter footprints **513/511/319/317 px** across the relevant cameras; all four visible, including the outer starters.
- Four controls caught, including a hidden starter and a starter assigned to white.

Those pixel counts are the builder's measurements, not my second independent pixel count. My independent surface/material check supplies the additional confirmation.

The matched lit crop clearly shows a dark cylinder replacing the white cylinder with the cowling unchanged. This proves a colour improvement, **not removal of the cylinder or correction to a conical spinner**. B1 does not need further geometry.

### D02 — CONFIRMED tail/direction evidence; B2 still open for K-NECK

**[M, F, K, L]** Fresh final-blend measurements:

- Actual display pitch **9.858999°**.
- World front-low angles **WR +7.839101°, WL +7.850001°, BR +2.110100°, BL +2.140100°**.
- Current nominal tyre-tangent runway clearance **+3.001739 mm**.
- **22 Table tyres**, maximum absolute scene-floor error **0.00001092 mm**.

I independently swept **111 pitches, 9.70–10.25°, × 3 hang offsets**, plus the displayed pitch at each offset: **336 candidate states**. The body-frame aft cut was recomputed from the current tyre vertices.

- Independent seated-pivot repose minimum **+2.436670 mm**, **10.25° / −0.5°**.
- Witness **[245.107727, −0.000012, 12.700228] mm**.
- Cuts **X 196.122010–196.146031 mm**.
- Independent **11.25°** controls **+0.730568 / +0.822800 / +0.914756 mm**, all below the **+2.00 mm** requirement.
- Algebraic **+10 mm vertical translation** cancels exactly in the independently computed clearance.

The final-run reader uses its actual-Stand fitted repose path and includes the loaded seat poses: **348 states**, minimum **+2.43220 mm**. My seated-pivot construction differs by **0.004470 mm**; I do not replace the more conservative recorded result with mine.

Recorded conservative gate:

`min(+2.37659 deposited replay, +2.43220 final blend) = +2.37659 mm`

Recorded reader gap **0.05561 mm**, below **0.20 mm**; actual N11 and 11.25° controls fail, and the recorded world-Z invariance check passes. The recorded KIT-MATCH is **115/115 objects**, with **11/11 controls**; the final-run carries the final hash and boards. I did not independently repeat all 115 object comparisons.

**[ST]** The deposited stand evidence supports S-STAND **4.575 mm static / 4.410 mm sweep**, versus **0.50 / 0.15 mm** limits. The inspected lift evidence records peg **0.181 mm**, other-part **0.535 mm exact / 0.430 mm conservative**, with L1/L2/K-BUMP controls. These are existing evidence, not missing numerical claims.

**Still open:** the supplied final-run does not contain the completed **K-NECK / final G-LIFT v4b** addendum. The inspected lift log ends in search/sweep progress. A running calculation or a placeholder is not its negative-control result. Supply the completed predicate, result, witness, source identities and lead acceptance. No new hardware is requested.

### D03 — CONFIRMED: the final direction remains the correct likeness/cost choice

**[M, P, K]** Recomputed from the final board's reported projected angles, the eight-angle RMS discrepancy is **2.265° for N12 / 13.999° for N12-RL**. This is my arithmetic on the existing photo fits, not a new photo fit.

The model's wing-front-low/body-nearly-level distinction is retained. The README's New in N12 item 1 correctly says **not every real bogie is front-low in every state**. That closes the substantive amendment to my initial rear-low recommendation.

The documentation must not mislabel the photograph's **projected** angles as world angles. For example:

| Photograph | Projected W, near/far | Converted world W, near/far |
|---|---|---|
| A6-EOC | +6.20 / +4.71° | +7.30 / +5.86° |
| D-AIMA | +11.82 / +10.84° | +11.07 / +10.40° |

The corresponding projected body angles are **−1.29/−2.42°** and **+0.62/−2.41°**, not the converted world estimates. This is a frame-label correction, not an argument for steeper body bogies.

### D04 — PARTLY CLOSED: the central disclosures are present and mostly good

**[RD, RV, DD, AG, L]**

| Requested disclosure | Assessment |
|---|---|
| Static legs preserve 22-tyre table stance; unloaded oleo extension omitted | Present, including the prior defender's wording in README item 3. Qualify the **2.3–2.9 mm estimate** as in F02. |
| Centred-only swing; loaded play ≤ approximately 0.11 mm not certified | Correctly present **verbatim** in README item 4. Carry it into REVIEW/assembly and remove conflicting guarantees. |
| ASM-SWING solved v2 diagnostic, not PASS | Correctly present in README item 4 and REVIEW's amendment-2 history. **C1-MATCH v2 PASS is a separate v2.** |
| Not physically printed | Prominent in README and repeated in items 4/10. Assembly says physical pivots unproven. Add an explicit N12 REVIEW sentence. |
| P3 cap raise | Correct: **9:00/120/220 → 9:25/128/235**; actual **9:19:33/127.13/233**. |
| Retained starter; optional flush snip | Correct dimensions and optional status in README item 5. Clarify “fixed” means the white colour, not a corrected cone. |
| C1 optional, correct N12 source | Correct **`34a4aae2…`**, optional/outside caps. Missing explanation that it includes deliberately adverse modified controls. |
| New P3/source identities replace stale staged disclosure | Corrected **DD** now names final blend, kit, charcoal P3, N12 C1/P0 and final materials. The old stage text is explicitly superseded. |
| Three largest differences | Static legs, aft belly **0.43–0.93 mm**, omitted secondary detail are disclosed. Do not convert the leg estimate into a manufacturer stroke. |

B3 is not closed merely because these items exist: the contradictory blanket claims and the premature REVIEW closure line must also be corrected.

### D05 — CONFIRMED: the cap increase remains proportionate

**[K, RD, RV, previous independent accounting]** Final P3 has **5:27 / 0.87 g / 2 changes** headroom under the amended cap; the appearance premium is **+31:50 / +8.94 g / +19 changes** versus N11 P3.

The unchanged final kit has independently checked packed-header totals **54:25:09 / 684.65 g / 686 changes** excluding C1, or **54:47:32 / 686.43 g / 686** including it. The drafts' **684.64/686.42 g** use plate accounting; disclose the **0.01 g** convention difference rather than implying it is new geometry.

Keep the simple static-leg/tilting-bogie solution. No additional spinner, brake hose, miniature linkage, bearing bump or AMS colour earns its cost in this addendum.

## Exact text fixes for open B2/B3

All fixes below are **documentation only**. Do not alter the model or weaken a gate.

### F01 — Photograph angle frames and phase [D03, P]

**Locations:** README opening bogie bullet and New in N12 item 1; REVIEW “Rear-gear configuration”; assembly §7 item 1.

Keep the numerical photo angles, but introduce them with:

> The reported axle-line angles in the photographs are projected image-plane angles: D-AIMA wing +11.8/+10.8°, body +0.6/−2.4°; A6-EOC wing +6.2/+4.7°, body −1.3/−2.4°. They are not the model's world-frame hang angles. The photographs support front-low wing bogies and body bogies much nearer level; they do not establish one universal attitude for every flight phase.

Delete the REVIEW's erroneous **“(world frame)”** attached to those photo numbers. In the opening README use **“take-off photographs”**, not “lift-off and approach photographs” for these two references. Delete unqualified **“approach photographs agree”** unless a separately identified approach measurement is cited.

### F02 — Static-leg estimate, not authenticated stroke [D04, L]

**Locations:** README opening proportions bullet, New in N12 item 3 and largest-difference item 1; REVIEW proportions paragraph.

Use:

> Static-height legs are retained to preserve the level, 22-tyre table stance. The airborne display does not reproduce unloaded oleo extension; bogie tilt is the moving effect. The approximately 2.3–2.9 mm model-scale shortfall is an estimate from photographs and AC pit allowances, not an Airbus-specified oleo stroke. The proposed telescope within the present cylinder envelopes would have approximately 0.25–0.33 mm walls, below the 0.45 mm floor, and was not adopted.

This retains the lead's compromise and the existing disclosure; it does not claim that every possible telescoping design is unprintable.

### F03 — Remove the physical/design guarantee [D04, AG §1 step 4]

Replace:

> Sticking therefore means a print defect, not the design.

with:

> The torque calculation is a design estimate, not proof of loaded physical freedom. Off-bearing clearance under approximately 0.11 mm loaded play is not certified. Sticking may arise from print variation, glue, bearing play or an unresolved interference; stop and report it rather than forcing the pivot.

In README/assembly use statements such as **“is designed to swing by gravity; verify on P0”** for expected operation. The hands-on pass/fail instruction that a proof bogie **must** return to its stop is appropriate; presenting that result as already physically achieved is not.

### F04 — Distinguish the tyre-tangent model test from aircraft operating limits [L, RD, RV]

**Locations:** README “No tail strike”, New in N12 item 2 and the strike-angle comparison in item 3; REVIEW “Tail strike”.

Replace the unsupported operating-limit comparison with:

> In N11's 14.88° pose the aft body lies 5.47 mm below a horizontal runway plane tangent to the lowest main tyre. This is the model's wheel-contact rotation test, not a certified real-aircraft operating limit. N12 uses a nominal 10° display attitude; the conservative clearance is +2.37659 mm over pitch 9.70–10.25° and hang ±0.5°.

Delete the unqualified **“Airbus” 11.5°/13.5°/10°** assertions unless a verified primary flight-manual source is supplied. AC is not that source. Do not imply an airborne aircraft climbing at 15° necessarily strikes a runway.

### F05 — Mixed evidence, not “every gate on G-code” [RD introduction/How checked/item 10; RV]

Replace:

> Every print and fit gate was measured on the sliced G-code in the shipped file, not on a render.

with:

> Digitally reviewed; not physically printed. Print-path checks use the shipped G-code; fit and pose checks also use registered CAD/mesh geometry, and starter/likeness checks use matched renders. Centred swing is reader-checked, but loaded off-bearing clearance is not certified. The final K-NECK addendum is pending.

Replace **“All on the shipped G-code, each gate with a negative control that fails”** with:

> The checks below use the shipped G-code, registered geometry or matched renders as stated. Recorded negative controls fail their respective predicates; K-NECK is still pending.

For the README tail bullet, state both **+2.43220 mm final-blend sweep** and **+2.37659 mm deposit replay**, rather than mentioning only **+3.00 mm displayed** as the blend comparator.

Replace **“Every fit and swing number is an estimate from the G-code”** with **“Fit and swing numbers are digital estimates from G-code and CAD/mesh readers; physical behaviour has not been tested.”**

### F06 — C1's intentional adverse controls [RD item 6/table; RV C1; AG Parts]

Append:

> C1 contains deliberately modified controls as well as fit specimens: CTL-stop-W/B use pad_extra=0.30 mm, and CTL-free-W/B are closed variants. They are expected to differ from unmodified production parts; do not treat every coupon as usable replacement gear or expect every coupon to swing freely. C1-MATCH v2 compares each specimen with its declared production-generator variant.

Replace **“each coupon's declared offset”** with **“each coupon's declared modifier”**; a closed eye is not simply an offset.

### F07 — REVIEW cannot pre-close this report [RV verdict/defender line]

Replace the defender line that says **“B1 … B2 … B3 … closed on the final bytes”** with:

> Defender: ACCEPT WITH FIXES on configuration. B1 CLOSED on blend cee0dadf…; B2 OPEN for the completed K-NECK/final G-LIFT addendum; B3 OPEN for the text fixes in N12-add-def.md. No geometry change or N12-RL substitution requested.

Add within the N12 entry:

> Static-height legs remain for the 22-tyre table stance. Centred swing alone is reader-checked; loaded off-bearing clearance up to approximately 0.11 mm is not certified. ASM-SWING solved v2 is an unverified diagnostic, not a PASS; C1-MATCH v2 is separately reported PASS. The N12 kit has not been physically printed.

Populate the lead/other reviewers' placeholders only from their actual final decisions, not from anticipated acceptance.

### F08 — K-NECK and final hashes [RD item 8/SHA; RV K-NECK/SHA]

Until the completed result arrives, replace the K-NECK placeholders with:

> PENDING: the required K-NECK negative control has not yet produced a recorded result. Final G-LIFT/stand acceptance remains open.

For the REVIEW row:

> | K-NECK | PENDING—not a PASS | required negative control | completed result and witness awaited |

Replace both **`{BLEND_SHA}`** placeholders with:

`cee0dadfc28e0498c941d5cde2d855df689c7bac106b25c9e106ded67cc94806`

**Evidence closure, not merely a text fix:** after K-NECK finishes, replace PENDING with its actual result/predicate/witness and cite the completed source-bound final addendum. No future result is assumed here.

### F09 — “Fixed” means white colour, not corrected spinner geometry [RD Fixed in N12/item 5; DD]

Use:

> The white starter-tip colour is corrected in N12. The Ø1.455 × 2.600 mm cylindrical print-support stem remains; it is not an accurate conical spinner. A flush snip remains optional, is not needed for digital acceptance, and its physical access/outcome has not been tested.

The existing dimensions, **0.109 mm ahead of the lip**, optional status and raised P3 cap are good; do not remove those disclosures or call the stem 2.6 mm proud.

### F10 — Assembly's current-source and P0 statements [AG introduction/§1/§7.15]

Replace the ambiguous **“N12 changes only the bogie stop pads and the stand”** with:

> Within the gear, N12 changes the stop pads and re-slices G1A, P0 and C1. The kit also changes the stand and charcoal-starter P3. P1F/P1A/P2 and G1W are byte-identical to N11. Historical d9 fit data are retained only for unchanged features; current N12 stops and proof/coupon sources are e1.

Replace the current-P0 paragraph citing **`p0d9` / `6b9c4fad…`** with:

> The shipped P0 is the N12 e1-derived WR/BR proof plate: source project d432e9c8…, packed G-code bdb49cff…. Total estimated time is 53:49, including 46:47 model printing time, at 10.36 g. The d9/P0-ID rebuild history below is historical evidence, not the identity of the current N12 P0.

Correct the opening **46:56** model-printing time to **46:47**. Do not discard the useful historical explanation; label it as history.

### F11 — Small precision/source labels, not geometry faults [RD/RV; K/F/ST]

- Change **“within 0.24 mm”** to **“within 0.25 mm (largest measured difference approximately 0.241 mm)”**. The final-run and my preceding measurements give approximately **0.24056 mm** at the nacelles.
- Add the accounting footnote: **“Packed-header mass sums are 684.65 g without C1 / 686.43 g with C1; plate-accounting totals are 684.64 / 686.42 g, a 0.01 g rounding/convention difference.”**
- REVIEW's stand **1:22:10** is model printing time; label it **“1:29:12 total estimated time (1:22:10 model printing time)”**.
- Where **55.27/42.97 mm** stand-height values are used, label them **deposited stand-gate estimates**. The final display log separately reports **55.080 mm at M / 44.166 mm lowest main tyre above its 3.000 mm base top**; do not imply those are the identical measurement.
- REVIEW's centred ASM-SWING controls should name the accepted record: **“aft 0.30 mm and Y ±0.30 mm controls fail”**, rather than the unexplained **“a / c / p”** unless evidence for the additional control is supplied.

These are inexpensive honesty/precision corrections, not reasons to enlarge parts or re-slice anything.

## Smallest next action and final disposition

1. **B1 CLOSED:** keep final blend **cee0dadf** and kit **e62fb58e**.
2. **B2 OPEN:** finish and attach the K-NECK/final G-LIFT addendum; the remaining final-sha kit/pose/starter/tail/board evidence now exists.
3. **B3 OPEN:** apply F01–F11, fill only real review outcomes/hashes, and retain the explicit absence of a physical print.

**Configuration ACCEPT; release ACCEPT WITH FIXES, not unconditional ACCEPT.** The approximately 10° stand, front-low wing bogies, near-level body bogies, static legs, charcoal cylindrical starters and corrected optional C1 are the right proportionate solution. No additional mechanism or cosmetic detail is required to close these blockers.

## Final

**VERDICT: ACCEPT WITH FIXES on the frozen pair. B1 CLOSED; B2 CLOSED; B3 requires the publication-text corrections below. No geometry or print-file change is requested.**

1. **Frozen identity confirmed again.** Independently rehashed blend **`cee0dadfc28e0498c941d5cde2d855df689c7bac106b25c9e106ded67cc94806`** and kit **`e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`**. The independent starter, 22-tyre and tail-sweep measurements above therefore still apply. Packed P0 header independently confirms **46:47 model / 53:49 total**, **3.77 + 6.59 = 10.36 g**. [M, K]

2. **B2 CLOSED.** Both `s4a-glift-d-dep.log` and `s4a-glift-d-pred.log` now complete with **EXIT 0** and a full-angle K-NECK control of **−0.266 mm**, **BR-bogie-B a+9.00°, lift t=6.05 mm**. Against the **≥0.30 mm** clearance predicate, it fails by **0.566 mm**, as required. This closes the previously missing recorded negative control; I did not rerun the expensive lift reader. **Both logs also report −0.266 mm for the endpoints-only reader.** The control is valid, but it does not demonstrate that an endpoints-only reader would miss this plant. No further control-placement search is requested. [ST, completed logs line 54]

3. **B3 substantially corrected.** Spot-checks confirm the revised README/REVIEW/assembly distinguish projected photo angles from world hang, qualify the static-leg estimate, disclose centred-only swing and uncertified loaded play, separate the two v2s, identify adverse C1 variants, retain the cylindrical starter/optional untested snip, explain the cap raise and state that N12 is not physically printed. The assembly no longer claims that sticking cannot be a design issue. F04's **FCOM DSC-20-20-50 “as quoted in training summaries”** qualification is acceptable as secondary context, not primary authentication or a release-gate basis. [RD, RV, AG]

4. **Exact remaining text corrections before publication:**
   - **README New in N12 item 8:** replace “The full bogie swing is needed to catch it; the endpoints-only reading is informational” with **“The full-angle reader catches this plant. The endpoints-only reader also reports −0.266 mm and fails for this plant; its result is informational and does not certify the complete swing.”** [RD item 8; ST line 54]
   - **LESSONS-N12-draft.md, Shape:** identify the **+4.7…+11.8° / −2.4…+0.6°** photo values as **“projected image-plane axle-line angles, not world-frame hang angles.”** [LESSONS Shape; P]
   - **LESSONS, Gates:** replace “so the real aircraft would have struck its tail” with **“so the model did not represent wheel-contact rotation on that tyre-tangent runway plane; this diagnostic does not establish a real-aircraft operating limit.”** [LESSONS Gates; RD revised test scope]
   - **Finalization:** replace `{BLEND_SHA}` in README/REVIEW with the full frozen blend hash above; set REVIEW `{DEF_B2}` to **“CLOSED: completed deposited/predicted K-NECK full-angle control −0.266 mm fails as required.”** Populate lead/challenger verdict fields only from their actual final decisions. [RD SHA; RV N12 entry]

**The frozen model/kit has no remaining defender geometry blocker.** After these text-only corrections and routine verdict finalization, my release recommendation is **ACCEPT** on this exact pair. Keep the disclosed simple mechanisms and print P0 before committing to the body.
