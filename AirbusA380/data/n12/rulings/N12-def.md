# N12 defender — take-off likeness without sacrificing the working gear

**REVIEW / DEFEND.** Read-only review of the N11 model; no model, script, slice or scene was saved or changed. Recommendation: **10° lift-off, existing swinging bogies and static legs, plus removal of the exposed white intake stems.** Do not try to rescue the 15° pose with longer legs.

## Evidence and independence

- **[B] Binding request:** `BRIEF-N12.md`, `owner-N12.png`, in this directory. Preserve four gravity-swinging main bogies, level table mode with **22 tyres**, two body parts, simple mechanisms and N11's high white stand.
- **[M] Independently opened baseline:** `AirbusA380/AirbusA380.blend`, SHA-256 **`0f02364e9447be4920328bed9474809ddb00cb0ba198a304413f1d619238a551`**. Recomputed hash matches N11. Measurements below came from a fresh headless Blender process, not the conductor's scripts.
- **[K] Independently read print archive:** `AirbusA380/AirbusA380.gcode.3mf`, SHA-256 **`a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73`**. Read every plate's G-code header and counted `M620 S…A` selections minus the initial selection on each multicolour plate.
- **[AC] Manufacturer reference:** local `files/A380-AC.pdf`, indexed by `AirbusA380/data/reference.json`; [Airbus AC](https://mediaassets.airbus.com/pm_38_947_947448-2ahmdopq8d.pdf?fileName=airbus-commercial-aircraft-ac-a380-dec-2026.pdf). Independently read PDF **37, 71, 74, 77, 81, 86–89**, and viewed the p37 table. Use **MRW / forward CG 37.8%** consistently.
- **[P] Same-airframe photograph:** [A6-EDA, A380-861, 19 December 2011 approach](https://commons.wikimedia.org/wiki/File:Airbus_A380-861,_Emirates_JP7279278.jpg), local `files/airborne-c.jpg`; calibration and hub coordinates in `data/gear_reference.json#photo_c` and `data/reference.json#unloaded_trucks_photo_estimate`.
- **[F] Take-off photograph:** [F-WWOW first flight, 27 April 2005](https://commons.wikimedia.org/wiki/File:A380_f%29_1st_flight.JPG), local `review-N10/refs/a380_1st_flight_f_liftoff.jpg`, **2272 × 1704 px**. Also inspected the archived N10 photo/model board. This is a prototype/type reference, not A6-EDA; do not use its engines or livery to judge this model.
- **[O] Operating-attitude evidence:** [Preflightbase's FCTM/FCOM summary](https://preflightbase.com/en/learn/a380-fctm-takeoff.html), independently fetched: lift-off approximately **10°**, initial target **12.5°**, limits quoted as **11.5° compressed / 13.5° extended**. **Secondary source, not independently authenticated primary FCTM.** AC does not supply those flight-attitude limits or an oleo stroke.
- **[D] Archived evidence:** README §Disclosures; REVIEW §N11; `data/n11/gear/p0id/pivot-lines.txt`; `data/n10/review/N10-owner-override-B14.md`; `data/n11/air/rulings/N11-lead-final.md`.

**Measurement method.** Updated each scene's view layer, read raw mesh vertices and its object matrices. Derived the Table→Stand transform directly as `M_Stand(fore-white) × inverse(M_Table(fore-white))`, **without Kabsch**. For unchanged airframe objects the transformed-vertex maximum residual is **0.000000 mm**: the two scenes share their mesh data. This establishes pose consistency, not dimensional accuracy against Airbus.

Recovered hanging tyre vertices into the Table/body frame using the inverse transform. With aft-positive X, tested

`clearance(θ) = min_airframe_aft(Z cosθ − X sinθ) − min_main_tyres(Z cosθ − X sinθ)`.

The aft domain starts beyond the rearmost main-tyre vertex, **X 196.25502 mm**. All airframe meshes participate; gear and stand are excluded from the airframe minimum. Extrema of the triangulated surfaces occur at vertices. Bisection of this independently computed function gives the strike angles. Tyres were separated by their actual gaps in X and measured individually; bogie articulation came from principal-axis rotation relative to its flat counterpart.

No N12 challenger/critic report was present in the named review folder when inspected. The dispositions below independently check the conductor's findings and archived panel claims; they are **not invented concurrence with unfinished N12 reviews**.

## Numbered findings

### D01. CONFIRMED — the owner's tail-strike objection is geometry, not a shadow

**[M, B]** Actual pitch **14.879999°**. The lowest main tyre is at world **Z 45.421539 mm**; the aft airframe minimum is **5.46833 mm below** that horizontal ground plane, at body **[317.65591, −0.00003, 27.81673] mm**. That is approximately **1.094 m** at full scale.

Independent strike angles: **12.18612°** with hanging bogies, **12.41888°** with flat bogies/static legs. These reproduce the conductor's **12.19 / 12.42°**. A nominal **15.00°** pose is worse: **−5.73507 mm**.

The screenshot is a cropped **1061 × 275 px** oblique viewport without a registered runway horizon. It cannot independently establish a precise flight pitch or a tail-shape error. Nevertheless the mesh/world-plane test proves the clearance defect independently of camera, lighting and crop. Raising the complete stand translates tyres and tail equally and buys **0 mm** of runway-relative clearance.

**Recommendation:** change the stand's supported attitude, not the tail upsweep or tyre size. Gate `G-TAILSTRIKE` on the saved pose and on deposited stand/kit geometry; N11 must fail at approximately **−5.47 mm**. Sources/functions: `scripts/n11/air/` stand chain; current clearance computation above.

### D02. CONFIRMED — 10° wins over 11° at essentially the same print scope

**[M] Independent sweep, existing legs and stops:**

| Pitch | Minimum aft-airframe clearance | Witness body X |
|---:|---:|---:|
| 9.50° | +3.51151 mm | 242.65312 mm |
| **10.00°** | **+3.06447 mm** | 244.01678 mm |
| 10.25° | +2.83529 mm | 245.10773 mm |
| 10.50° | +2.53774 mm | 275.65433 mm |
| **11.00°** | **+1.79815 mm** | 277.01801 mm |
| 11.50° | +1.04809 mm | 278.10898 mm |
| 12.50° | −0.54500 mm | 295.01868 mm |
| 13.50° | −2.52172 mm | 309.20105 mm |
| 14.88° | −5.46833 mm | 317.65591 mm |

**10° gains 8.53280 mm** over N11, and **1.26633 mm** over 11°. It also approaches the **~10°** lift-off reference [O] without compromising the owner's take-off requirement.

Recommend **10.0° nominal**, preferably a measured seated/flexed band **9.75–10.25°**, with a separate **≥2.50 mm** tail-clearance gate over the complete validated pose/play envelope. These are proposed acceptance targets, **not a claim that the unbuilt stand passes**. If the deposited result misses, lower the pitch within the ruled lift-off band; do not relax the clearance gate.

**[K, B] Cost:** requalify/reprint STAND, whose N11 cost is **1:29:22 / 21.39 g / 0 changes**. New stand cost is unknown until sliced. Preserve P1F: avoiding its reprint saves **21:40:18 / 240.66 g / 191 changes**. The built socket's **10° body axis** permits a world-vertical peg at 10° pitch; no fore-body redesign is justified merely to obtain this attitude.

### D03. CONFIRMED model angles; PARTLY real lift-off claim — keep the present stops

**[M]** Positive body articulation means the rear axle rises relative to the body; negative world angle means rear-low:

| Bogie | Body articulation | World at 10° | World at 11° | World in N11 | Rear/front tyre-height difference at 10° |
|---|---:|---:|---:|---:|---:|
| WR | +3.57820° | **−6.42180°** | −7.42180° | −11.30180° | 0.95070 mm |
| WL | +3.60340° | **−6.39660°** | −7.39660° | −11.27660° | 0.94698 mm |
| BR | +3.72650° | **−6.27350°** | −7.27350° | −11.15350° | 1.85767 mm |
| BL | +3.63670° | **−6.36330°** | −7.36330° | −11.24330° | 1.88415 mm |

Thus the brief's “about −6.3°” is correct, with the wing gear reaching **−6.42°**. Lowering pitch alone reduces the exaggerated N11 hang by **4.88°**, keeps the rear wheels visibly lowest, and requires **0 new gear parts or gear colour changes**.

The archived claim “real lift-off −4° to −6° at ~10.5°” [D] is **not independently confirmed as a precise 3D band**: the F-WWOW image is blurred and the archived board does not provide a newly solved, held-out camera fit. I defend it only as a near-level/rear-low *candidate reference*, not as permission to claim exact photographic matching. Relative to that quoted band, the 10° model is only **0.27–0.42°** beyond its −6° edge; the 11° model is **1.27–1.42°** beyond it.

**[D] Independent analytical replay using published deposited inputs:** WR `(b,h,p,r)=(1.992,0.052,0.152,1.378) mm`; BR `(2.311,0.049,0.153,1.379) mm`. For `R=(b cosα−h sinα−p)/(0.40r)`, the 10° world angles give **R 3.326 / 3.897**, versus required **3.0**. These support retaining gravity bias; they do **not** replace four-bogie deposited seat/swing checks or a physical pivot test.

**Recommendation:** preserve +3.58…+3.73° deposited stops; propose `G-REARLOW` at 10° around **−6.8…−5.8°**, coupled to the actual measured pitch. Run all four bogies through `G-FREE`, stop seating, gravity return and stand-clearance checks. Do not copy the old **−12…−9°** world band into N12.

### D04. CONFIRMED projection; DISPUTED inference — approach is not the take-off setting

**[P]** Independently recomputing the stored visible hub lines gives WLG **atan2(8,27)=16.504°**, BLG **atan2(9,56)=9.130°**, rising aft in the approach image. These are **projected image angles**, not world articulation.

With **±2 px per hub** as the record's stated uncertainty, the two-endpoint projected ranges alone are approximately **7.35–27.55° WLG** and **4.76–14.04° BLG**, before camera/pitch uncertainty. A precision stop target cannot be extracted by subtracting aircraft pitch from those raw image angles. AC p71 confirms oleos and WLG trim equipment; p77 also labels BLG bogie trim equipment. Neither provides this flight-phase setting.

The owner mentions landing and take-off to question clearance, but requests **one take-off display** [B]. Do not substitute an approach/front-low configuration or offer glued alternative gear sets. Disclose that one static display is **not every stage of approach, touchdown, rotation and climb**.

### D05. CONFIRMED — the loaded proportions deserve protection, not a wholesale gear rebuild

**[M, AC p37]** Independent table-frame minima:

| Landmark | Airbus MRW/fwd CG ÷200 | N11 | Difference |
|---|---:|---:|---:|
| Belly minimum / BF1 comparison | 8.300 mm | 8.27521 mm | −0.02479 mm |
| Fin top VT | 120.850 mm | 120.85909 mm | +0.00909 mm |
| Inboard nacelle bottom N1 | 5.250 mm | 5.00944 mm | −0.24056 mm |
| Outboard nacelle bottom N2 | 9.500 mm | 9.25943 mm | −0.24057 mm |

The four quoted height comparisons are within **0.241 mm**, confirming the brief's **0.25 mm** statement. The belly value is a whole-body minimum, not proof that every longitudinal belly station is correct.

**[M, AC dimensions indexed in reference.json]** Independently measured **20 main tyres** at approximately **Ø7.000 × 2.650 mm**, **2 nose tyres** at **Ø6.350 × 2.275 mm**, wing wheelbase **8.500 mm**, body outer-axle span **17.000 mm**. Visible strut attachment X is **167.875 mm WLG / 184.875 mm BLG**, exactly the referenced stations at the displayed precision. All **22** mesh tyre bottoms are within **0.000012 mm** of the table plane; this is the inspection mesh, not a newly solved deposited stance.

**Restraint on “exact”:** body tyre-row spacing measures **7.650 mm**, including the middle row, versus **7.750 mm** for the referenced middle row (**−0.100 mm**). Bogie-centre tracks measure **63.280 / 27.520 mm**, versus scale **62.280 / 26.320 mm** (**+0.50 / +0.60 mm per side**), the disclosed swing-clearance offsets. Do not broaden “tyres, wheelbases and strut stations exact” into “all gear dimensions exact.”

The released deposited stance is **22 tyres ≤0.0185 mm**, pitch **0.038°**, roll **0.004°**, with nose share **15.2% / 12.1%** [D, REVIEW N11]. I have not independently re-solved those deposited load shares. Preserve their gated geometry rather than throwing it away to address a pitch defect.

### D06. PARTLY — missing airborne extension is real; “2–2.5 mm” is not a surveyed stroke

**[AC, M, O]** Static-length legs do not reproduce unloaded oleo extension. That is a legitimate likeness compromise, even when the table heights match. AC's jacked column is **not** an oleo-stroke specification: BF1 changes **1.66→3.68 m**, a **10.10 mm** model-height difference, much more than the proposed extension.

Geometry gives useful requirements, not a measurement of the real piston:

- To bring the hanging-gear model's strike limit to the quoted **13.5°**, an ideal uniform body-Z gear drop needs **2.59337 mm** (`2.52172/cos13.5°`).
- Flat bogies would need approximately **2.184 mm** at that angle, using the conductor's flat-gear clearance **−2.123 mm**.
- Merely making N11's **14.88°** runway clearance zero needs **5.65807 mm**; at nominal **15°**, **5.93738 mm**, before any positive safety margin.

Thus **2–2.5 mm** is a plausible rough extension scale but not independently established full-size stroke, and it **does not rescue 15°**. The approach photograph's documented chrome-highlight windows are only **16 / 13 px** long and are not full piston-end datums [P]. I will not turn them into a millimetre-accurate extension claim.

**Recommendation A:** retain static legs, make the display **10°**, disclose “loaded-length legs retained for reliable 22-tyre table mode; not fully stretched airborne oleos.” This costs **0 new joints, 0 extra gear plates, 0 extra gear transitions**.

### D07. AMEND / normally defer — a gravity-drop telescope is not automatically simple

**[D, PROCESS minimum 0.45 mm]** At the quoted cylinder/piston envelopes WLG **2.15 / 1.45 mm**, BLG **2.40 / 1.55 mm**, a coaxial sliding bore with **0.10 mm radial clearance** leaves walls only **0.250 / 0.325 mm**. Both fall below the **0.45 mm** feature floor.

Keeping those piston diameters, **0.10 mm radial play + 0.45 mm wall** requires cylinder OD at least **2.55 / 2.65 mm**, approximately **+19% / +10%** over the quoted envelopes, before retention shoulders or antirotation. This proves a constraint on that coaxial design, **not impossibility of every hidden-slider design**.

A full airborne/table conversion also introduces up to **5 sliding joints**; each must compress on the table and drop under gravity on the stand. Wing-gear contact with almost no load in the released rigid solve [README Disclosures] means “the model's weight compresses everything” is not adequate evidence.

**Bounded exception only:** one proof if the lead can keep the exterior envelope, provide approximately **2.2–2.6 mm** stroke, retain ≥**0.45 mm** stock, no new loose pins/springs, and demonstrate both end states at both CGs. Gate deposited clearances, continuous capture, antirotation, nonbinding braces and gravity return. A slider frozen short and a retained slider that cannot drop must fail. Never accept merely a CAD animation.

**Print debit, not a new estimate:** existing G1W + G1A + P0 together already cost **3:24:05 / 38.29 g / 74 changes** [K]. Their replacements require new qualification and physical proof; additional cost is presently unknown. This is materially more risk than preserving the four already-gated pivots.

### D08. CONFIRMED defect; PARTLY archived dimensions — trim the white support, not just its colour

**[M]** Independently measured **all four** white tip discs:

| Engines | White tip X | Lip X, excluding central stem | Tip ahead of lip |
|---|---:|---:|---:|
| InL / InR | 111.09545 mm | 111.20454 mm | 0.10909 mm |
| OutL / OutR | 149.64545 mm | 149.75455 mm | 0.10910 mm |

Their tip/forward stem diameter is **1.45456–1.45461 mm**, and the two forward stem end sections are **2.6000 mm** apart. Raw-mesh axial rays hit charcoal at **113.69555 / 152.24554 mm**, respectively: the white end is ahead of the dark spinner. Therefore the white-dowel cue is confirmed independently of illumination.

**Important correction:** the archived **Ø1.71 mm / 6.5–7.3 mm proud** description [D] is **not reproduced for this forward stem**. Do not use it as the cutting specification. My measurements do not certify all internal plug sections or apparent oblique lengths.

**Preferred final condition:** no exposed white stem; any retained white tip at least **3.0 mm aft of its lip**, i.e. **X≥114.20455 / 152.75455 mm**, and on/inside the charcoal cone. Keep the lip and cone silhouette intact. Four white stems remain a real blocker even though they were inherited.

**Cost/risk ordering:**
1. Explicitly remove the sacrificial stem **after printing**, if a bounded removal proof shows the spinner survives: **0 extra print time, 0 added grams, 0 added transitions**. `scripts/c3_engines.py` expressly describes a white **snip-off pin** anchoring the spinner. Publish stock geometry and finishing instructions honestly; do not silently substitute a render-only engine.
2. If the lead requires a geometry/slice remedy, trim/rework only this feature and requalify P3's spinner anchoring and first starts. N11 P3 is **8:47:43 / 118.19 g / 214 changes** [K]; replacement cost is unknown. Deleting the print support before slicing is **not equivalent** to removing it after printing.
3. Charcoal exposed stem is the fallback, not the preferred likeness fix: it can pass a white-pixel predicate while retaining a cylindrical dowel instead of a cone. Extra AMS cost is unknown until sliced; do not assume recolouring is free.

Gate **zero white first-hit material inside the intake disc** at `engine-ams`, excluding the lip boundary, plus preserved spinner silhouette. N11 must fail. Add a **black, untrimmed dowel** control to the silhouette check so a colour-only false pass is visible.

## Candidate decisions — PLAN CHALLENGE

| Item | Vote | Measurement / condition |
|---|---|---|
| **10° lift-off** | **AGREE** | +3.06447 mm tail clearance; current bogies −6.42…−6.27° world. Rebuild/gate stand only where necessary. |
| **11°** | **AMEND** | +1.79815 mm, losing 1.26633 mm versus 10° for the same scope; use only if the owner specifically prefers it and the lead rules a smaller clearance target before building. |
| **Keep 15°** | **REJECT** | −5.73507 mm nominal; static legs require 5.93738 mm ideal extension merely to reach zero. |
| **Bogie angle at 10°** | **AGREE with existing stops** | +3.578…+3.726° body gives rear-low −6.422…−6.274°; update world-angle gate, retain free swing. Exact photo matching remains PARTLY. |
| **Static legs + disclosure** | **AGREE** | Loaded landmarks differ ≤0.24057 mm; 22 mesh contacts retained. Airborne extension is a named compromise, not denied. |
| **Gravity-drop telescoping oleo** | **AMEND / defer** | 0.250/0.325 mm coaxial walls fail 0.45 mm floor; one bounded feasibility proof only, never mandatory to rescue 15°. |
| **Intake-plug trim** | **AGREE, amend implementation** | Measured forward stem Ø1.455 ×2.600 mm; final white limit ≥3.0 mm behind lip. Preserve print anchoring or prove post-print removal. |

## Ranked top 10 — likeness gained per print cost/risk

These are priorities, **not a request to add ten new features**. Costs below are measured baseline replacement exposure or zero-cost preservation; an unbuilt variant has no certified estimate.

| Rank | Action | Visible benefit / measured reason | Print cost and risk |
|---:|---|---|---|
| **1** | **10° stand attitude** | Corrects the owner's runway objection by **+8.53280 mm** versus N11; approaches ~10° lift-off [M,O]. | STAND baseline **1.489 h / 21.39 g / 0 changes**; re-gate balance, flex and peg path. |
| **2** | **Keep existing bogie stops at that pitch** | Reduces hang by **4.88°** while retaining **0.95 / 1.87 mm** visible rear-low height differences [M]. | **0 new gear print cost**; requalify four posed pivots, no new mechanisms. |
| **3** | **Remove four exposed white intake stems** | Removes **four Ø1.455 mm** toy-dowel cues **0.109 mm ahead of the lip** [M]. | Post-print route **0 extra print cost**, with removal risk to prove; otherwise bounded P3 requalification. |
| **4** | **Static legs + precise disclosure** | Preserves table heights within **0.241 mm** and **22 tyres**, rather than enlarging oleos for an uncertain stroke [M,AC]. | **0 extra joints/gear transitions**; explicitly concede unloaded-length compromise. |
| **5** | **Preserve the exact tyre/wheelbase/station geometry** | **Ø7/6.35**, **8.5/17** wheelbases and **167.875/184.875** strut X stations are defensible [M]. | **0 reprint cost**. Do not rescale tyres or move gear to conceal pitch. |
| **6** | **Keep N11 stand height and narrow white silhouette** | Owner's higher-stand gain: belly **55.27 mm**, swept lowest tyre **41.46 mm** [D]. | No second height upgrade; maintain these gated heights after the pitch change. |
| **7** | **Print/reuse P0 before committing to the body** | Proof addresses the real unresolved “free swing” claim: **2 representative bogies**, **10 releases** each [README]. | Existing P0 **0.899 h / 10.36 g / 18 changes**, already part of the kit; no additional kit debit if reused. |
| **8** | **Matched side/owner-angle evidence with runway line** | Shows the **−5.468→+3.064 mm** change without confusing camera roll or stand height [M]. | **0 filament / 0 transitions**; do not claim a solved photo camera that has not been solved. |
| **9** | **11° only as an owner-driven alternative** | Still positive at **+1.798 mm**, but worse clearance and hang than 10° [M]. | Same stand scope, no numerical benefit per print cost; not the default fallback. |
| **10** | **Telescope only after an unusually cheap proof** | Potential **~2.2–2.6 mm** airborne-length gain, but not a measured real stroke [M,O]. | New sliding fit/capture risks and replacement gear/proof scope; defer if any simple-mechanism condition fails. |

## Do not add

1. **No fixed long legs or swap sets:** a permanent **2.2–2.6 mm** extension changes the protected table heights; fixed/swap bogies remove the owner's **4 swinging pivots** [B,M].
2. **No springs, loose pins or tiny retained oleo collars:** preserve **0 new loose mechanism parts**. The quoted coaxial wall budget is already only **0.250/0.325 mm** [D07].
3. **No functional bogie-trim actuators, steering or hydraulic plumbing.** N11's stepped BTA gained only **0.35–0.45 mm²**; main torque links at most **1.19 mm²**, below the **2.0 mm²** visibility criterion [README Disclosures]. Omit them rather than enlarge them into clutter or restrict the pivot.
4. **No brace-knee knuckles at the failed geometry:** N11 measured **74.9–76.2°** overhang against **45°** [README]. Leave the existing brace, not extra support scars around it.
5. **No resurrected tiny lamp/steering parts:** lamp bar **1.70 mm²** visibility; steering barrels **1.10 mm² unsupported per barrel**; nose torque link **0.06 mm²** visibility [README]. Omit. For a genuinely visible new line, use engraving only at the process's **≥0.3 mm width/depth**, with a wall budget and sliced proof.
6. **No extra tyre, hub, fan or brake prints:** retain **22 integrated tyres** and **16 integrated brake discs**, not miniature loose assemblies [README, AC p71]. Preserve black tyres/alloy hubs as colour boundaries.
7. **No new tail grooves merely because the screenshot looks low:** N11 already gained T1/T3/T5/T6 visibility **10.98 / 5.06 / 27.36 mm²** at its reviewed cameras [REVIEW]. The measured clearance fix is pitch, not more lines or a **5.47 mm** tail reshaping.
8. **No second APU intake or extra colour:** the accepted original livery uses **4 AMS slots**; keep the single starboard **3.0×1.6 mm** intake [README]. The red/white fin and charcoal/white intake boundaries are design boundaries, not missing mechanical hardware.
9. **No taller stand as a tail-strike “fix”:** a rigid height increase yields **0 mm** change in tyre-relative runway clearance [D01].
10. **No black-dowel false finish:** zero white pixels alone does not prove a spinner cone. Test the **untrimmed black stem** as the negative control [D08].

## Validation position and exact blockers

**VERDICT: ACCEPT WITH FIXES — N11 is a sound base, not accepted unchanged for the N12 request.** This is a review recommendation, not validation of an unbuilt N12 kit.

1. **Blocker:** current display tail clearance **−5.46833 mm** at **14.88°**. Require the new saved/deposited pose to meet the lead's clearance target; my recommendation is **≥2.50 mm** with nominal **10°**.
2. **Blocker for closing the carried N12 intake item:** exposed white stems in **4/4 engines**, tip **0.109 mm ahead of the lip**. Require proven finishing or a gated print remedy, no hidden render stand-in.
3. **Required regression evidence, not a new measured defect:** re-run S-STAND, G-LIFT along the existing socket axis, S-PRINT, G-REARLOW, G-FREE, gravity return and bogie-to-stand swing clearance on the new pitch. Preserve the N11 height targets, **22-tyre** table stance and **4** moving bogies. Telescoping oleos are **not** a condition of acceptance.

**Cost check [K]:** independently summed released headers excluding C1: **53.898889 h / 675.76 g / 667 changes**. Plate-accounting mass is **675.78 g** [D]; keep the convention explicit. Including C1: **54.274722 h / 677.55 g** from headers, versus README plate accounting **677.57 g**. Caps remain **68 h / 920 g / 800 changes / 4 colours** [B]. These margins are headroom, not an invitation to add low-value mechanisms.

**Owner-facing conclusion:** the proportions are broadly right **on the table**, and the complaint about the **displayed** tail strike is right too. A lower, real lift-off attitude improves both tail clearance and rear-bogie appearance without discarding the gear work that already succeeds.
