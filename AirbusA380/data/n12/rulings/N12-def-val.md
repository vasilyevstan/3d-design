# N12 defender validation — approve the front-low direction, not a mismatched final artefact

**VERDICT: REJECT the presently inspectable final-release evidence.** The front-low N12 configuration on the approximately 10° stand is the right candidate, not N12-RL. The remaining blockers are final-artifact identity, its required validation addendum, and truthful final documentation—not a demand for more mechanisms or detail.

This supersedes the tentative **rear-low** recommendation in `N12-def.md`: the new, higher-resolution take-off photographs provide substantially better evidence than the first-flight photograph available to that review.

## Sources and independence

Paths below use:

- **S** = this report's directory.
- **R** = `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012`.
- **[B]** `S/BRIEF-N12.md`, `owner-N12.png`; owner requirements include four swinging main bogies, **22 table-contact tyres**, simple mechanisms and the white display stand.
- **[L]** `S/N12-lead-ruling.md`, `N12-lead-amend1.md`, **`N12-lead-amend2.md`**. Amendment 2 supersedes the old swing, C1 and tail-reader requirements.
- **[C]** `S/N12-chal-val.md`, including its C1-MATCH v2 addendum; `R/n12/chal/c1match/c1match.json`.
- **[K]** Independently hashed and read `R/n12/conductor-pack/kit-n12.gcode.3mf`, SHA-256 **`e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`**. Also read its `README.txt` and `kit-inputs-n12.json`.
- **[M]** Independently opened the available `R/n12/publish/gear/AirbusA380.blend`, SHA-256 **`951bb2345910c384f0ba1f2f0e2b8b48ff7d75d8d5f1dd3a8cdb2cf9301d8203`**. This is still the **P3-b18/white-starter** printset blend, not a blend of final charcoal P3. Its build record is `R/n12/gear/finalrun-n12-full.out`.
- **[P]** `R/n12/gear/dry/gear/views/n12/`: `R2.6-1-photo-pairs.png`, `R2.6-2-runway-side.png`, `R2.6-3-owner-camera.png`, `R2.6-4-proportions.png`, the bogie close-up and `boards.json`; camera/reference data in `R/n12/critic/pnp_results_v3.json`.
- **[EOC]** [A6-EOC departing LAX](https://commons.wikimedia.org/wiki/File:A6-EOC_LAX_(24943436185).jpg), **4131 × 2647**, CC BY-SA 2.0; independently inspected unlined gear crop `S/lead/v_eoc_gear.png`, **1320 × 520**.
- **[DAI]** [D-AIMA departing Stuttgart](https://commons.wikimedia.org/wiki/File:A380-800_der_Lufthansa_(D-AIMA)_beim_Start_in_Stuttgart.jpg), **2896 × 1936**, public domain; independently inspected unlined gear crop `S/lead/v_daima_gear.png`, **1500 × 570**.
- **[AC]** Manufacturer `A380-AC.pdf`, p37 MRW/forward-CG table and dimensional data, already independently read in `S/N12-def.md`. This is not a manufacturer specification for a unique airborne bogie angle or oleo stroke.
- **[D]** `AirbusA380/README.md` Disclosures, `REVIEW.md` N11; the currently staged `R/n12/publish/gear/DISCLOSURE-kitmatch.md`.

Fresh measurements used headless Blender 5.2.3 without saving the scene. I read raw vertices and object matrices, derived Table→Stand from the two `fore-white` matrices, and recovered body coordinates by its inverse. No model or script was changed.

For costs, I independently summed the nine packed G-code headers and counted `M620 S…A` selections minus each plate's initial selection. I then compared **all nine packed G-code members byte-for-byte with their declared source members**: **9/9 identical**. This binds the accounting to the actual final pack.

For photo comparison, my manual hub picks are independent observations. The more precise board-angle statistics below are **my arithmetic on the critic/helper's coordinates**, not a second independent camera or hub fit.

## Numbered findings

### D01 — CONFIRMED / AGREE: front-low N12 is materially closer than N12-RL

**[M, EOC, DAI, P]** Fresh mesh measurements give actual pitch **9.858999°**, with:

| Bogie | Body hang | World front-low angle |
|---|---:|---:|
| WR | 17.698100° | +7.839101° |
| WL | 17.709000° | +7.850001° |
| BR | 11.969100° | +2.110100° |
| BL | 11.999099° | +2.140100° |

These independently reproduce the builder's dry-pose values. They express the recognizable take-off distinction: **wing bogies clearly front-low; body bogies much nearer level**.

Independent manual outer-hub picks in the unlined EOC crop, approximately `(206,322)→(387,305)` and `(684,321)→(860,302)`, give **+5.37° / +6.16° projected front-low**. Allow approximately **±4 px per picked coordinate**: these establish the sign and order of magnitude, not sub-degree precision or calibrated 3D angles. The DAI crop independently shows the same wing-bogie sign.

Using all four reported projected bogie angles in each matched board:

| Matched view | N12 RMS angle error | N12-RL RMS angle error |
|---|---:|---:|
| EOC | 1.082° | 11.968° |
| DAI | 3.015° | 15.769° |
| Both, eight angles equally weighted | **2.265°** | **13.998°** |

That is an **83.82% lower reported-angle RMS error** for N12. It is a useful comparison statistic, **not a likeness gate or an independent photograph survey**.

**AMEND the language:** do not say every real A380 bogie is front-low in every take-off/landing state. The calibrated photo estimates include slightly rear-low body bogies. Do not increase body hang merely to make all four look dramatically tilted.

**N12-RL:** retain only as the named, unpublished owner-choice alternative after showing the comparison. The conductor's costs are **54.43 h / 684.67 g / 686 changes**, effectively the same as N12; cost does not justify the worse photo match. I did not independently re-sum the RL archive.

### D02 — CONFIRMED / AGREE: approximately 10° fixes a real clearance problem

**[M, P, C, L]** The available blend independently gives nominal runway-relative aft clearance **+3.001739 mm**. My original N11 measurement was **−5.46833 mm**: the improvement is **+8.47007 mm**, not a change of shadow or camera.

I reposed the current mesh at **9.70°, 9.858999°, 10.25°**, with each hanging bogie at **−0.5°, 0°, +0.5°** about its seated pivot. The aft domain was recomputed from the rearmost current tyre vertex, rather than retaining the N11 cut:

- Current cuts: **X 196.122010–196.146031 mm**.
- Worst of these nine checks: **+2.436670 mm**, at **10.25° / −0.5°**.
- Exterior witness: body **[245.107727, −0.000012, 12.700228] mm**.
- The **11.25° / −0.5°** negative control gives **+0.730568 mm**, correctly below the **+2.00 mm** requirement.

The challenger's independent **111 × 3** deposited sweep is **+2.37659 mm** worst. My mesh/deposit difference is **+0.060080 mm**, within the lead's **0.20 mm** agreement requirement. This supports the clearance direction strongly.

**PARTLY, not final gate closure:** my check is nine candidate states plus controls on blend **951bb234**, not the stipulated complete sweep and controls on the still-needed charcoal-P3 final blend. The final gate result must use the minimum of the final-blend and deposited results.

Keep nominal **10°** and loaded **9.70–10.25°**. Do not return to **15°** or add leg extension to rescue that pose.

### D03 — CONFIRMED / AGREE: the ground stance and basic proportions deserve protection

**[M, AC, K]** Independently measured current Table scene:

| Datum | Model | AC p37 reference | Difference |
|---|---:|---:|---:|
| Belly minimum | 8.275208 mm | 8.30 mm | −0.024792 mm |
| Fin top | 120.859085 mm | 120.85 mm | +0.009085 mm |
| Inboard nacelle minimum | 5.009440 mm | 5.25 mm | −0.240560 mm |
| Outboard nacelle minimum | 9.259433 mm | 9.50 mm | −0.240567 mm |

All four are within **0.25 mm**. That is a ground-stance comparison at the named manufacturer loading condition, not proof of an exact airborne suspension state.

I independently counted **20 main tyres + 2 nose tyres = 22**, with maximum Table-floor error **0.00001092 mm**. Main-wheel contact-row centres are:

- W: **X 163.625 / 172.125**, wheelbase **8.500 mm**.
- B: **X 175.755 / 184.255 / 192.755**, end-to-end wheelbase **17.000 mm**.

Each nose tyre has two low contour lobes; they are **one tyre**, not two wheels. The count excludes alloy hubs.

Current overall length **363.649965 mm** and span **398.750000 mm** reproduce the **72.73 m / 79.75 m** type dimensions at 1:200. Unchanged airframe vertices register between scenes with **0.000000 mm** residual.

P1F, P1A and P2 packed members independently match their declared N11 source bytes. Preserve these substantial successes. The previously disclosed track widening is a clearance compromise, not a reason to enlarge the tyres or re-space all the landing gear.

### D04 — PARTLY / AGREE with explicit disclosure: static legs are the right scale compromise

**[L, AC, N12-def.md, P]** Retain the existing static legs and swinging bogies. A take-off photograph shows unloaded suspension/chrome that the table-height legs do not reproduce; this is a real visible omission, not a camera-only issue.

The ruling's **approximately 2.3–2.9 mm** model-scale leg discrepancy is an estimate. AC maintenance-pit depths are **not a direct, authenticated oleo-stroke specification**. Do not label that range an exact manufacturer stroke.

The initial independent wall-budget calculation for a coaxial telescope inside the current envelopes gave **0.250 / 0.325 mm** walls at **0.10 mm radial clearance**, below the model's **0.45 mm** wall floor. It rejects that proposed envelope, not every imaginable mechanism.

More importantly, a uniform extension would sacrifice the independently confirmed **22-tyre table stance**. The approximately 10° pose already has positive runway-relative margin without it.

**Acceptable disclosure:** “Static-height legs are retained to preserve the level, 22-tyre table stance. The airborne display does not reproduce unloaded oleo extension; bogie tilt is the moving effect.”

No telescope, second set of airborne legs, miniature linkage or automatic nose-leg extension this round.

### D05 — CONFIRMED cost; DISPUTED final-blend claim: charcoal starter is worth its small premium

**[K, M, L, D]** Actual final packed P3:

- SHA prefix **`6f5341ca1eea`**; byte-identical to the declared charcoal-P3 source.
- **9:19:33 / 127.13 g / 233 changes**.
- Amended cap **9:25 / 128 g / 235**: headroom **5:27 / 0.87 g / 2 changes**.
- Versus N11 P3: **+31:50 / +8.94 g / +19 changes**.

This is a justified, bounded appearance correction at **four intakes**, without another AMS colour. It must be described as **charcoal colouring of the retained cylindrical print starter**, not removal of the plug or a newly accurate conical spinner. Optional flush snipping remains optional.

The independently inspected **available publish blend is still wrong for that claim**. Raw-mesh BVH rays through each starter's centre hit:

| Intake | First hit X | First-hit material |
|---|---:|---|
| InL | 111.095451 mm | AMS1 white |
| InR | 111.095451 mm | AMS1 white |
| OutL | 149.645447 mm | AMS1 white |
| OutR | 149.645447 mm | AMS1 white |

The charcoal fan hits are **2.600098 mm behind** those faces. All **4/4** foreground starter faces are white in blend **951bb234**. This is a material/artefact mismatch, **not lighting**.

The prior independent exposed-starter measurements are **Ø1.45456–1.45461 × 2.600 mm**, with the face approximately **0.109 mm ahead of the lip**. Do not repeat wording that makes the much larger enclosed structural plug sound like a visible Ø9.77 mm spinner, or that calls the whole 2.6 mm stem length proud of the lip.

Rebind the blend to the final P3 print source. Do **not** recolour the entire white cowling. Verify four starters by their own materials/source geometry and two final-camera views; an occluded OutL is not certified by “zero white pixels” in the other intakes.

### D06 — CONFIRMED / AGREE: costs are within the owner's caps, transparently

**[K, L]** My final packed-header sums, excluding optional C1:

**54:25:09 = 54.419167 h / 684.65 g / 686 changes.**

The conductor's **684.64 g** is a **0.01 g accounting difference**, not an overspend. Against **68 h / 920 g / 800**, headroom is **13:34:51 / 235.35 g / 114 changes**.

Including the optional C1 plate: **54:47:32 / 686.43 g / 686**. C1 itself is **0:22:23 / 1.78 g / 0**.

Stand: **1:29:12 / 21.35 g / 0**, below **1:45 / 30 g / 0**.

G1W + G1A + P0: my rounded header sum **3:23:38 / 38.28 g / 74**, versus the recorded **38.27 g** and cap **3:35 / 40.2 g / 78**.

Compared with my N11 packed-header baseline, N12 adds **31:13 / 8.89 g / 19 changes** overall. Reversing the bogies to RL offers no material cost saving. Do not spend the remaining P3 allowance on decorative micro-detail.

### D07 — PARTLY / AMEND: centred-only swing is an honest limitation, not verified loaded freedom

**[L A2.1, C]** Accept the lead's centred-only fallback **as a disclosed scope limitation**, not as a claim of fully certified free swing under all bearing play.

The challenger/lead record gives:

- Centred residual **0.00 mm² on all four hands** over the stated sweep.
- Aft **0.30 mm** control: **0.327–0.334 mm²**, fails.
- Y **±0.30 mm** controls: **12.6–12.8 mm²**, fail.
- Loaded seat throws approximately **0.103–0.109 mm**.
- Solved-v2 residual **9.87e−7–1.00e−6** is **diagnostic only**, not a certified PASS.

I independently reproduced the seated hang angles in D01; I **did not independently rerun the Boolean full-swing/loaded-play reader**. Therefore its complete clearance certificate is not additionally confirmed by this report. The lead has explicitly accepted the narrower fallback.

**Required disclosure:** “Centred swing is reader-checked. Off-bearing clearance under loaded play of up to about 0.11 mm is not certified. Solved-seat v2 is an unverified diagnostic; no physical kit print has been performed.”

Keep the simple mechanism. Use P0 for physical fit/swing proof before expensive body printing; optional C1 contains both test pieces and deliberately adverse controls. Do not clip bearing stock or add tiny cheek bumps to manufacture a stronger claim.

### D08 — PARTLY / AGREE: C1-MATCH v2 is a different v2, and is reported PASS

**[K, L A2.2, C]** Independently confirmed packed C1 member **`34a4aae2afad`** matches **e1 source plate 3 byte-for-byte**, not withdrawn b18 C1 **`44a9b87e`**.

The challenger now reports all **9 coupons** matching expected production-generator variants at maximum **8.35979e−6 mm**, and production-generator ties on **8/8 half/material combinations** at maximum **7.85129e−6 mm**, below **1e−4 mm**. Its old-pad, shifted-rest and wrong-generator controls fail.

I did not regenerate those expected meshes, so those surface-distance results remain **the challenger's independent evidence accepted by the lead**, not a fresh defender mesh certificate.

The revised gate is conceptually correct: `pad_extra=0.30` stop coupons and `closed=True` free controls must match their declared **modified variants**, not the unmodified production pad. Do not call all C1 pieces usable production gear.

**Separate the two v2 labels:** C1-MATCH v2 is reported **PASS**; solved-seat ASM-SWING v2 remains **unverified diagnostic**.

### D09 — PARTLY / AMEND: matched views expose remaining compromises, but do not justify a redesign

**[P, L R6, D]** Photo camera-fit RMS is approximately **22.8 px EOC / 13.1 px DAI**; model refits approximately **25.1 / 12.8 px**. Owner-camera fitting is approximately **5.32 px RMS / 12 px maximum** on **9 landmarks**.

These are comparable-camera boards, **not position-perfect overlays**. Static legs shift hubs relative to an unloaded aircraft; do not treat hub registration residuals as exact strut-shape errors. My D02 clearance measurement, unlike a shadow, is independent of rendering.

The reported aft-belly S04 difference is **0.43–0.93 mm** over approximately **X 200–290 mm**. I have not independently retraced the manufacturer contour this validation; it is explicitly an accepted next-cycle item, not a newly measured release blocker. Overall length/span and the Table stance in D03 do not prove that local contour is perfect.

The staged `DISCLOSURE-kitmatch.md` still says final P3 is pending and C1 is b18, contradicting the current packed sources in D05/D08. Correct final README/REVIEW, rather than leaving a stale build-stage disclosure as release truth.

## Ranked top ten — visible realism per print cost

This is an order of action/preservation, **not a request for ten new features**. Unsliced alternatives have no invented cost estimates.

1. **Keep approximately 10° stand, not 15°** — fixes an independently measured **8.47 mm** runway-relative deficit; stand **1:29:12 / 21.35 g / 0**. [D02, D06]
2. **Ship front-low W / near-level B, not RL** — reported matched-angle RMS **2.265° vs 13.998°**; effectively equal kit cost. [D01]
3. **Make the final blend actually match charcoal P3** — removes four small white intake cues; premium **31:50 / 8.94 g / 19** versus N11 P3. This is already paid in the pack. [D05]
4. **Protect the level 22-tyre ground stance** — all tyres within **0.000011 mm** of the scene floor, manufacturer heights within **0.25 mm**; no new print cost. [D03]
5. **State static legs prominently instead of adding telescopes** — preserve the above stance; current-envelope telescope walls **0.250/0.325 mm** are below **0.45 mm**. [D04]
6. **Publish the centred-only swing limit and distinguish the two v2s** — costs **0 additional sliced plates**, prevents an overclaim without adding hardware. [D07, D08]
7. **Carry final-sha comparison views, not only the dry white-P3 board** — no additional printed part; closes an actual **4/4 starter-material** mismatch. [D05]
8. **Use the existing proof path, not new mechanisms** — P0 **0:53:49 / 10.36 g / 18** is already packed; optional C1 **0:22:23 / 1.78 g / 0**. [D06–D08, K]
9. **Preserve P1F/P1A/P2 and the existing colour layout this round** — independently byte-bound source plates and correct global dimensions; no new body re-slice or AMS colour. [D03, D06]
10. **Revisit the local aft-belly contour next cycle only after matched evidence** — reported **0.43–0.93 mm**, not a reason to reopen two major body plates within this owner's gear/pose request. [D09, L R6]

## Do not add

1. **No telescoping oleos inside the present cylinders:** thin-wall budget **0.250/0.325 mm**; leave them static and disclose the unloaded-state omission. [D04]
2. **No microscopic brake hoses, pins, scissor-link assemblies or actuating rods:** no verified print design/cost for them at **1:200 / 0.4 mm nozzle**. Leave them out; an existing alloy/charcoal boundary is preferable to unsupported cosmetic structure. [B, D04, D07]
3. **No extra airborne leg set or universal extension:** preserve **22** ground contacts and the already positive **+2.37659 mm** conservative deposited tail margin. [D02–D04]
4. **No new BL bearing bump, stock clipping or loaded-swing PASS by wording:** **0** feasible placements in the challenger's bounded search is supporting evidence, not a universal impossibility proof; centred-only is the current binding scope. [L A2.1, D07]
5. **No sharper, thinner separate spinner cone or extra fan-blade detail this round:** retained starter is approximately **Ø1.455 × 2.600 mm**; final P3 has only **0.87 g / 2 changes** cap headroom. Use charcoal, not another fragile part. [D05]
6. **No raised rivets or extra livery colour:** **4 AMS colours** and **686 changes** already express the design. If a later detail has a measured printable purpose, prefer engraving or an existing-colour boundary; otherwise omit it. [B, D06]
7. **No larger “dramatic” body-bogie angle:** measured body world hang is already **+2.11/+2.14°**, while some reference estimates are slightly rear-low. Do not turn the six-wheel body trucks into cartoon versions of the wing trucks. [D01]

## Exact release blockers and smallest closure

**B1 — Wrong inspectable final blend.** Blend **951bb234** has **4/4 white starter faces**, whereas packed P3 **6f5341ca** is the charcoal candidate. Supply a source-matched final blend, its own SHA and four-starter/two-camera evidence. Do not relabel the dry blend as final. [D05, L A2.4]

**B2 — Final-sha addendum not established by this review.** Amendment 2 still requires the complete final-blend tail sweep/controls, deposited S-STAND full-swing coverage, G-LIFT v4b/K-NECK, final renders and owner board. The nine-state check here supports the existing geometry, but is not that complete final-sha certificate. The conductor/lead must close those named requirements from the builders' actual addendum; this report does not independently certify stand/lift gates. [D02, L A2.3–A2.4]

**B3 — Final documentation must match the accepted limitations and sources.** Replace stale P3/C1 stage statements; disclose static legs, centred-only swing, loaded-play uncertainty, unverified ASM-SWING v2, the amended P3 cap, the retained cylindrical starter, optional C1's adverse controls and the absence of a physical kit print. No claim of universally verified free swing or an accurate spinner cone. [D04–D09]

**Not blockers:** the choice of front-low N12, approximately 10° pitch, static legs, the disclosed centred-only fallback, the transparent P3 cap raise, optional corrected C1, or deferring S04. These are proportionate decisions supported by the evidence above.

**After B1–B3 close, my recommended likeness/cost decision is ACCEPT N12, not N12-RL.** Do not add a new mechanism or reopen the body merely to obtain that acceptance.
