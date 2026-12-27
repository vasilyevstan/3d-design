# N14 round 1 — Defender: extend the legs, not the scope

## Recommendation

**Reuse N13's captive main oleos and receiver work, but not its unqualified fork datum or stale packed gear.** Prescreen one keyed, positively seated two-piece fork joint, then select the least travel that satisfies the critic's per-gear photographic bands. Keep the existing compressed table height. A longer body stroke may require the smallest stand-height adjustment; “one fork fix and ship the existing kit” is not yet supported.

**Simplest path:** integral seating lands/collar plus the existing locating pin, with no separate shim and no glue in the running joint. The pin locates yaw; printed seating faces must locate pitch. An axis-vertical socket is the ordered fallback only if its new horizontal eye and bed contact qualify. Do not introduce a split gland merely to obtain a one-piece lower. Attempt the nose once after the main stack is settled; otherwise disclose a static nose oleo.

**Review status:** N13 as built remains **REJECT / NO-GO**. N14 is a promising direction, not an accepted print candidate. Exact blockers are photographic slider length, reachable as-deposited joint/stop attitudes, longer-stroke guidance and stand clearance, and final selected-plate identity.

## Sources and independence

- **[B14]** `S14/BRIEF-N14.md`, `N14-gear-research.md`, `owner-N14.png`; S14 and R14 are the absolute paths in the brief.
- **[M12]** Published `AirbusA380/AirbusA380.blend`. Direct headless Blender reads of connected tyre components, vertices and object matrices. Script `R14/def/measure_n14.py`; no model write/save. This is N12 geometry with the N13 clip repair.
- **[G13]** `R13/gear/g8b/run6/stl/body/{WR,WL,BR,BL}-{tube,fork,rod}__body.stl`, independently read with trimesh. Tube minimum Z minus translated fork maximum Z defines bare slider in this report.
- **[O13]** `R13/gear/board/{A,B,BCTL}.json`, raw images, `owner-board-N13-g8b.png`, `render_board.py`. Independently recomputed raw JSON differences. The board's nearest-vertex clearance is inherited, not a new exact triangle-distance calculation.
- **[J13]** `R13/gear/g8b/run6/coax-g7.json`, `R13/gear/g8b/wlg/wlg.py`, `run6/gate-lines-g4.txt`, and `run6/resolve/BL/gate-lines-g8.txt`. Deposited joint errors and friction/contact outputs are archived evidence, not fresh N14 slices.
- **[K13]** `R13/kit/kit-n13.gcode.3mf`, independently hashed, ZIP-member compared and XML/G-code counted; optional C1 is plate **8**, gear plates **5/6/9/10**.
- **[N13]** S13 reviews and lead amendments 1–5/closing ruling; repository README/REVIEW. Amendment 1 §A3 supplies the unchanged-stand stroke witness; amendment 3 §W1.3/1.6 supplies the W guide/flare limits.
- **[C14]** `S14/N14-chal.md`, read after the restored turn. Independent confirmation status is stated below; unverified subclaims are not promoted to passes.
- **[P]** Inspected N13's unlined D-AIMA/A6-EOC photograph halves and gridded A6-EDC, EK-SFO and A6-EDA crops. Fresh manual local chrome/tyre picks below are from EDC/SFO; no new five-photo camera solution was performed.
- **[AC]** Airbus Aircraft Characteristics, §7-2-0 / §2-2-0, as cited in B14: main/nose tyres **7.00/6.35 mm**, axle pitch **8.50 mm** at 1:200. Maintenance-pit depths are not strokes.
- **[PROC]** `aircraft-experts/README.md`, `PROCESS.md`, `LESSONS.md`, especially the N13 sideways-socket and sourced-limit lessons.

Photograph sources:
1. A6-EDC: https://commons.wikimedia.org/wiki/File:Emirates_Airbus_A380-861_-_A6-EDC_-_ZRH_(23183111263).jpg
2. EK-SFO: https://commons.wikimedia.org/wiki/File:Emirates_Airlines_Airbus_A-380_landing_at_SFO_(30656362291).jpg
3. D-AIMA: https://commons.wikimedia.org/wiki/File:A380-800_der_Lufthansa_(D-AIMA)_beim_Start_in_Stuttgart.jpg
4. A6-EOC: https://commons.wikimedia.org/wiki/File:A6-EOC_LAX_(24943436185).jpg
5. A6-EDA: https://commons.wikimedia.org/wiki/File:Airbus_A380-861,_Emirates_JP7279278.jpg

A6-EDA is the model's stated shape subject; the other A380-800 photographs corroborate gear configuration across airframes and poses. MERIDIAN is an original livery, not a claim to reproduce Emirates colour boundaries [README]. No livery redesign is justified by this gear request.

## Numbered findings

### D01 — CONFIRMED: airborne extension is the high-return likeness correction

**[B14, G13, O13, P].** Independent N13 STL measurements:

| Hands | Gland Z | Compressed fork top Z | Travel used | Extended bare slider |
|---|---:|---:|---:|---:|
| WR/WL | 7.674 | 7.474 | 2.70 | **2.900 mm** |
| BR/BL | 7.527 | 7.327 | 2.40 | **2.600 mm** |

Independent O13 arithmetic gives hub drops **WR 2.6769, WL 2.6601, BR 2.3646, BL 2.3420 mm**. Body rear-tyre/fore-white gaps increase **BR 1.3211→3.6613, BL 1.3332→3.7164 mm**, approximately **2.77–2.79×**. The B panel visibly separates the trucks from the belly.

The new owner's screenshot is **1423×457 px**, not the old board's **1517×345 px**. Fresh approximate picks are W hubs **(592,347)/(624,343)** and B hubs **(638,357)/(669,356)/(702,354)**; tyre diameters about **25–26 px**. At **3.57–3.71 px/mm**, N13's drop would screen at roughly **9–10 px W / 8–9 px B**. Endpoint picks are approximately ±1 px; this is a local visibility screen, **not a solved-camera render**.

**Fix:** prove relative axle/airframe drop and visible slider at the newly solved owner camera, keeping camera, crop, materials and airframe registration locked. N12/zero travel must fail. A taller stand or changed lens with zero leg travel must also fail. Do not spend this correction on extra brakes, labels or a different pose.

### D02 — PARTLY: correcting the fork alone does not reach the photo-length appearance

**[P, G13, B14, C14].** Fresh manual source-grid picks:

| Photo/gear | Polished segment, approximately | Local tyre diameter | Tyre-scaled projected length |
|---|---|---:|---:|
| A6-EDC near W | x≈2980, y2044…2098: **54 px** | **100 px** | **3.78 mm** |
| A6-EDC B | x≈3370, y2068…2114: **46 px** | **96 px** | **3.35 mm** |
| EK-SFO W | x≈1703, y1461…1488: **27 px** | **58 px** | **3.26 mm** |
| EK-SFO B | x≈1870, y1458…1483: **25 px** | **59 px** | **2.97 mm** |

Calculation: segment/tyre pixels × **7.00 mm**. Approximately ±2 px uncertainty on EDC lengths/diameters gives conservative first-order uncertainties about **±0.30/0.28 mm**; ±3 px on SFO gives about **±0.55/0.51 mm**. Obliquity and hidden endpoints add systematic uncertainty. These are projected chrome lengths, not recovered mechanical strokes.

Independently multiplying B14's ratios gives **W 3.29–3.92 mm**, **B 3.01–3.50 mm**, agreeing with C14's arithmetic. Compared with G13's **2.90/2.60**, the low-edge deficits are **0.39/0.41 mm**. My manual samples support the general deficiency but cannot independently establish those exact acceptance bands.

**Fix:** critic freezes per-gear endpoints/bands before the production try. Do not use one broad **3.0–3.9 mm** target to force the body gear to the wing's longest sample. Do not mix older **1.67/1.93 mm** “chrome”, gland-to-tyre gap and this gland-to-fork definition. If compressed bare segment stays **0.20 mm**, low-edge travel screens at **3.09 W / 2.81 B mm**, not N13's **2.70/2.40**. This is a stack requirement to test, not proof that it fits.

### D03 — CONFIRMED actual geometry; DISPUTED board labels: preserve the present bogie distinction

**[M12, O13, P].** Connected tyre-component centres, transformed into world/body frames, independently give:

| Hand | Actual world front-low axle angle | Actual body-frame axle angle |
|---|---:|---:|
| WR | **7.8391°** | **17.6981°** |
| WL | **7.8499°** | **17.7089°** |
| BR | **2.1100°** | **11.9690°** |
| BL | **2.1400°** | **11.9990°** |

Method: `atan2(ΔZ,ΔX)` from front-to-rear component centres, not object Euler angles. Airframe pitch directly reads **9.8590°**. Table main-wheel axle slopes are within **0.000025°** of level; main tyre minima within **0.00000030 mm** of Z=0. This is baseline mesh evidence, not a new all-22-tyre deposited stance qualification.

O13 A labels W **3.84/3.85°**, B **−1.89/−1.86°** as world angles. Its reader uses only the bogie object matrix, omitting approximately **4°** baked into the mesh. This is a **4° annotation error, not a 4° physical shape error**. Correct B-panel labels with actual axle vectors too.

The owner-image picks screen at approximately **7.1° W / 2.7° B projected**, with several degrees of picking uncertainty. The five reference views corroborate front-low W / much nearer-level B. Do not reverse the pads, move gear stations, or steepen the whole display to repair leg length. This independently resolves the basis-mismatch concern in C14 C02.

### D04 — CONFIRMED angle arithmetic; PARTLY joint qualification: fix the datum, not a failing angle label

**[J13, C14, N13].** Independent endpoint enumeration reproduces:

| W hand | No-joint-error world envelope | With archived joint error | Existing symmetric-error margin |
|---|---|---|---:|
| WR | **5.520…11.094°** | **4.585…12.029°** | **0.520°** |
| WL | **5.140…10.714°** | **4.663…11.191°** | **0.140°** |

Formula: enumerate body seat/production **17.698/18.106°**, pitch **9.70/10.25°**, guide cock **±2.308°**, pad shift **+0.38/0°**, then joint **±0.935/0.477°**. WR spread **7.444°** exceeds the sourced **7°** window by **0.444°**. A uniform pad re-angle cannot reduce that width. An ideally centred unchanged guide envelope permits at most **0.713°** symmetric joint error, before other constraints.

Archived joint errors are **WR 0.93529°, WL 0.47666°, BR 0.19681°, BL 0.79002°**. The shorthand “0.79–0.94°” names the worst hands, not all four. A positive seating datum has functional value even where axle displacement is visually subpixel.

**Important uncertainty:** I have not independently solved C14's reachable-sector objection. Its **17.165° vs reported 17.545°** WR example concerns contact reachability, not merely arithmetic. Consequently a scalar fitted joint angle plus a sampled seat does **not** constitute acceptance. The lead must settle reachable-sector versus seated-contact definitions once, then require both error signs and every hand to satisfy body/world bands, G-R, G-FREE and BLG direction/robustness. Preserve the BL **5.50** / BR **5.60** seat flats unless the new deposits require a ruled change.

### D05 — CONFIRMED dimensional warning: a “small shoulder” is not automatically printable

**[G13, `scripts/n13/gear/n13_parts.py`, C14, PROC].** Current pin Ø**0.70**, hole Ø**0.80**, piston Ø**1.49 W/1.43 B**, pin length **0.80 mm**. Piston-width annular seat stock is only **(1.49−0.80)/2=0.345 W**, **0.315 B mm**, below the **0.45 mm deposited floor**.

A connected **Ø1.90 mm** collar is a packaging screen only: annulus **0.55 mm**, silhouette increase **0.41 W/0.47 B mm**, about **1.5–1.7 px** at the new owner's local scale. At **0.45 mm** thickness, annular stock is approximately **1.05 mm³ / 0.00130 g** per hand at 1.24 g/cm³. It may still lack adequate contact span or supported deposition; it is not my production specification.

C14's **2.40 mm** bearing-span calculation independently reproduces **2.40·tan(0.140°)=0.00586 mm** opposite-edge stack-up. That is extremely tight if WL pads stay as-is. At the longer W stroke in D06, its margin shrinks further. Select the joint and nominal permitted pad state together in the prescreen, not by post-failure retuning.

**Fix:** distributed integral bearing lands with keyed registration and glue relief; no separate washer/shim. Qualify the actual deposited seating polygon, insertion and rocking. Original sideways press-seat must fail; deleting a land or planting a **0.05 mm** edge lift over **2.40 mm** (≈**1.19°**) must fail the same reachable-contact/attitude predicate. Do not substitute an unsourced universal 0.5° coax gate.

### D06 — PARTLY: longer travel is plausible, but an unchanged stand/receiver promise is premature

**[N13 amendment 3, C14, G13].** Independent W arithmetic with fixed cap datum:

| Extra travel | Guide L | Cock `atan(0.366/L)` | WL no-joint world minimum | Flare start |
|---|---:|---:|---:|---:|
| 0 | **9.081** | **2.3080°** | **5.1400°** | **15.684** |
| +0.39 | **8.691** | **2.4114°** | **5.0366°** | **15.294** |
| +1.02 | **8.061** | **2.5997°** | **4.8483°** | **14.664** |

The existing round-envelope minimum is flare Z**15.40**; available floor/flare lowering is therefore **0.284 mm**, less than the **0.39 mm** photo low-edge screen. At +0.39 the current WL world margin is only **0.0366°**, before the joint. This confirms C14's stack warning; it does not prove an approved local flare reprofiling or P2 recut impossible.

For B, shortening reported minimum guide separation **6.275→5.865 mm** gives a proportional G-EXTEND screen **2.993·5.865/6.275=2.7974**. This remains above **2**, but is not a new friction solve: longer travel changes CG, reaction pairs and rocking. I have not independently re-run C14's axis-Y or full deposited-moment concerns.

**Stand constraint:** amendment 1 §A3 explicitly limits B to **2.50 mm** on unchanged s4a and records the **2.55 mm / 40.456 mm** failing witness against **40.50 mm**. Extrapolating only that axial witness to **2.81** at pitch **9.859°** gives **40.1998 mm**, about **0.3002 mm short**. A **+0.50 mm** stand-height change screens at **40.6998 mm**, but is not a full reachable-state clearance certificate.

**Fix:** preserve the compression datum; obtain minimum photo-compliant travel with an explicitly ruled local flare/guide change. If B requires it, use the smallest certified column-height adjustment rather than a wholesale stand redesign. Re-run full slide/yaw/cock/swing, G-LIFT/K-NECK, S-HEIGHT and table stance. Do not claim “stand unchanged” from a nominal mesh clearance.

### D07 — PARTLY: nose extension is owner-visible and worth one separate attempt

**[B14, P, C14, N13 amendment 1].** The nose is now visible in the owner's full-side view; the earlier “outside crop, 0 px” reason no longer applies. Both EDC and SFO show polished nose extension. I have not independently camera-solved nose chrome endpoints, so I do not adopt an exact photographic nose stroke.

Independent dimension/axis arithmetic confirms:
- Existing Ø**1.70** barrel around Ø**1.12** rod at **0.16 mm/side** clearance leaves only **0.130 mm** radial wall.
- A **2.80 mm** travel screen along the true **8.5°** axis gives **2.7692 mm** vertical and **0.4139 mm** forward displacement; these are model proposal values, not Airbus stroke data.
- Independent rays on `R13/air/p1f/run1/fore-body-1.stl`, started just above Z**19.875**, reproduce **12/15** first roof hits at **24.3436–24.4033 mm** and centre **24.3813 mm**. Centre axis depth is approximately **4.556 mm**. A 2.80+0.60+0.80+0.52 stack needs **4.72 mm**, before other allowances.

The three forward-offset rays skip the existing land because my origins are just above it; they hit external skin around **Z47.88–47.93**. They do **not** prove a clear install path or available full-width chamber. I therefore confirm the central-depth warning, not a blanket impossibility of a new cavity.

**Fix:** one exact nose cavity/slider feasibility screen, then fold it into the one P1F slice only if it passes. The brief's **0.32–0.41 N** nose share is table compression load, not hanging gravity drive. A new moving-mass/CG/contact solve is still required. No spring, detent, manual swap or loose pin. If it fails, say **“nose oleo remains at static length”**; “nose gear is extended” ambiguously conflates deployment with oleo extension.

### D08 — CONFIRMED: the packed N13 kit is not the board's run6 gear

**[K13, G13, C14].** Independently hashed pack:
`e58bb7d5d27aee23e959de50721e6d29a62379ed71ff6834394f5102f44411c6`.

ZIP-member SHA comparison against `gear/g8b/run6/sliced.3mf`:

| Run6 plate | Run6 G-code SHA prefix | Present among packed members? |
|---|---|---|
| G1W | **6b78f37eb1e3** | YES |
| P0W | **3e31d6fa4abc** | YES |
| G1A | **ee73a336c6bb** | **NO** |
| P0A | **37e98c1310f5** | **NO** |
| C1 | **213bcf6b69f6** | **NO** |

This independently confirms the material C14 C04 finding. A coherent old pack can pass a source-chain gate and still not contain the selected final candidate. Step 5's final blend/kit proof did not run [N13 closing record].

**Fix:** freeze selected per-plate hashes independently of the packer's input list; substitute each stale G1A/P0A/C1 member as a separate failing control. Repack the finally gated bytes. This is necessary publishing work, not a new geometric mechanism.

### D09 — CONFIRMED costs; AMEND reuse scope

**[K13, J13, C14].** Independently summed XML prediction/weight and anchored `M620 S[0-9]+A` counts, subtracting one initial selector on each switched plate; C1 plate **8** excluded:

| Set | Prediction time | XML mass | Net changes | Headroom |
|---|---:|---:|---:|---|
| N13 packed kit | **54:50:56** | **687.16 g** | **690** | **13:09:04 / 232.84 g / 110** under 68h/920g/800 |
| Packed gear 5/6/9/10 | **3:48:12** | **40.50 g** | **78** | **26:48 / 7.50 g / 17** under 4:15/48g/95 |
| Packed P1F | **21:41:50** | **240.92 g** | **191** | **13:10 / 3.08 g / 4** under 21:55/244g/195 |

Run6 gear reader's model-printing-only total is **3:20:09 / 40.51 g / 81 raw selectors** [J13]. That is a different convention, not a contradictory slice. Do not mix it with XML prep-inclusive/net budgets. There is no measured N14 cost yet.

Reuse hash-identical P1A/P3 and unchanged receiver deposit geometry; retain P0W/P0A split. The old mixed P0 pushed model-time gear to **6:24:10 / 85.47 g / 192 raw**, over its cap [N13]. A one-material hidden backing is preferable to repeated white/alloy purge.

Changed forks/rods require new affected slices and pivot/fit/stop/support/mass checks, even in the old orientation. Longer stroke changes receiver function even if receiver bytes stay unchanged. C14's stand-socket changed-bead finding was not independently replayed here: **functional peg/lift checks cannot carry by assertion**. Nose cavity work invalidates P1F slice reuse and is constrained by that plate's small remaining budget.

### D10 — CONFIRMED artefact distinction: count slider endpoints, not all alloy pixels

**[O13, N13, M12].** Independent A→B alloy count differences: **WL 196→278**, **BR 39→89**, **BL 112→159**, **WR 0→0**. These include fork/links and depend on occlusion; WR is hidden, not absent.

BCTL's hub Z reproduces A exactly on all four hands (**0.0000 mm** difference), yet its old pixel/bbox control misses by up to **2 px** [O13]. Consequently extra alloy area is not proof of an exposed axial length. The old board render explicitly used **0.01 mm** clip start; the published clip repair is **1/2000 mm**, with archived flicker **8013→30 px** [README/N13].

**Fix:** actual geometric slider endpoints plus dedicated visible masks at one registered camera, reporting held-out local residual and obscured hands as unknown. Preserve/reopen-check clip settings; do not repaint or offset livery faces to fix leg position. New owner-camera residual is still the critic's task, not supplied by my local tyre ruler.

## Independent disposition of the challenger's findings

| Finding | Status | My measurement / boundary |
|---|---|---|
| C01 angle spread and datum correction | **CONFIRMED** arithmetic | WR **7.444°** spread, WL **0.140°** margin; D04. Reachable-sector objection remains **PARTLY**, not independently solved. |
| C01 thin annular shoulder | **CONFIRMED** | **0.345/0.315 mm** stock, **0.00586 mm** two-edge budget at 2.40 mm span; D05. Actual deposited contact/taper needs the new proof. |
| C01 axis-vertical fork | **PARTLY** | New orientation changes a nominal **Ø2.76 mm** eye into a horizontal opening [C14]. I did not independently repeat its footprint/bridge sections; no pass claimed. |
| C01 one-piece lower in existing gland | **PARTLY; REJECT as an unproven round-1 path** | Independent keyed-head spans **3.400/6.200 mm**, versus throat **1.81/1.75 mm** [G13/N13], rule out unchanged coaxial insertion. I did not solve arbitrary six-degree-of-freedom insertion paths. Changing print orientation alone does not qualify assembly. |
| C02 photographic/stroke and W flare | **CONFIRMED** arithmetic; **PARTLY** photo bands | W/B low-edge deficits **0.39/0.41 mm**; +0.39 W yields flare **15.294**, cock **2.4114°**; D02/D06. No new five-photo fit. |
| C02 B stand and guidance | **CONFIRMED** source/witness arithmetic; **PARTLY** full sweep | At B 2.81 the old witness screens **40.1998 mm**; scaled G-EXTEND **2.7974** is not a new friction solve; D06. |
| C02 board angle basis | **CONFIRMED** | Actual axle vectors are **4°** steeper than the matrix-only labels; D03. |
| C03 nose wall/depth/load distinction | **CONFIRMED** screen; **PARTLY** mechanism | Wall **0.130 mm**, centre depth **4.556 mm**, proposed stack **4.72 mm**; D07. No new force/retention/stance solution. |
| C04 stale pack and cost convention | **CONFIRMED** | **3** run6 gear/coupon members absent; **197456 s/687.16 g/690** kit, **13692 s/40.50 g/78** gear; D08/D09. |
| C04 full reuse inventory/controls | **PARTLY** | Receiver geometry can carry by hash, not changed travel/peg/stance. I did not replay every deposited control or the cited **0.0212 mm** socket diagnostic; D09. |

## Ranked top 10 — visible realism per print/assembly cost

Ordinal ranking; prospective N14 slice costs are not available.

| Rank | Action | Quantified benefit and cost/risk |
|---|---|---|
| 1 | Positively seated keyed two-piece fork | Removes the **0.935°** WR joint error that defeats its band; no loose part. Prescreen actual seating/rocking, D04–05. |
| 2 | Minimum photo-compliant main extension | Buys **8–10 owner px** versus N12 and approximately **2.8×** body-tyre daylight; residual low-edge **0.39/0.41 mm** must not be ignored, D01–02. |
| 3 | Preserve current W/B direction and correct board labels | Actual **7.84/2.11°**, not **3.84/−1.89°**; **0 g / 0 changes** to protect sound shape, D03. |
| 4 | Lock camera/endpoints before selecting stroke | Prevents false chrome gains and a **2 px** mask artefact; render/reader work only, D02/D10. |
| 5 | Local guide/flare correction rather than receiver redesign | Existing W extra lowering only **0.284 mm**; reopen P2 only if the smallest qualified reprofile fails, D06. |
| 6 | Minimum stand-height adjustment only if longer B requires it | Old witness at B2.81 is **0.300 mm** short; **+0.50 mm** is a screen, not a new stand shape mandate, D06. |
| 7 | Preserve automatic compressed table stance | Baseline main tyres within **0.00000030 mm** of Z=0; certify all **22** in new deposited assembly, not a compromise fixed leg, D03/D07. |
| 8 | One nose-oleo attempt, or explicit static disclosure | Now owner-visible; **0.130 mm** old wall/short cavity prevent treating it as a free addition. P1F budget only **13:10/3.08g/4 changes**, D07/D09. |
| 9 | Keep split proof plates and current four-colour boundaries | Avoid mixed-P0 **6:24/85.47g/192 raw**; keep white gland/alloy slider, no chrome insert, D09. |
| 10 | Freeze final plate identity and pack those bytes | **3 stale members** cannot represent the board candidate; zero geometric clutter and necessary release correctness, D08. |

## Do not add

1. **Springs, detents or manual locks:** required additional loose pieces **0**; gravity drive must come from moving gear, not the **0.32–0.41 N** table nose load. D07/B14.
2. **Alternate airborne legs, loose spacers or shims:** **one model / zero swaps** remains bound. Use the captive slider. B14.
3. **A split gland/side-loading cover just for a one-piece lower:** introduces a new retention seam to bypass **3.40/6.20 mm** heads. Reject this unproven assembly route this round. Challenger disposition.
4. **Piston-width annular washers:** **0.315–0.345 mm** is below **0.45 mm**. Use connected integral bearing lands, not a separate collar. D05.
5. **Working scissor links, hoses or steering actuators:** free details below **0.45 mm** cannot print under this brief; oversized substitutes clutter **7 mm** wheels. Omit, or engrave only where **≥0.30 mm width/depth** survives; no added moving link. PROC/D09.
6. **Loose tyres, brake discs or chrome inserts:** all **22 tyres** belong to larger assemblies; preserve **4 AMS colours** and express chrome by the alloy/white boundary. B14/README.
7. **Raised rivets or another livery layer:** **0 new colours** for this request. Existing MERIDIAN boundaries are intentional; the old streaks have a separate clip diagnosis. D10/README.
8. **Bogie reversal, station shift or steeper aircraft pitch as compensation:** preserve measured **7.84/2.11°**, **9.859°** pitch; AC station checks remain separate from chrome length. D03/AC.
9. **A larger stand base or obscuring support cage:** first screen the smallest column-height change; the recorded shortfall is about **0.300 mm**, not evidence for a new stand architecture. D06.
10. **Belly/engine/window/fin redesign in this correction:** **0 extra scope** unless the changed gear actually collides. Do not confuse display artefacts with physical gear position. D10/B14.

## Smallest bounded shipping sequence

1. Critic freezes per-gear photo endpoints, owner registration and actual axle-vector definitions; lead settles reachable sector/contact semantics **once**. Do not copy the board's **4°** label error.
2. Prescreen the positive two-piece shoulder/lands and minimum photographic strokes together, including WL's shrinking angular margin. One production try; no tiny shim, no post-failure threshold change.
3. Keep P1F/P2 receiver bytes where possible, but change the local W flare/guide and minimum stand height if measured constraints require it. Run both error signs and the full **slide/yaw/cock/swing** state envelope, not nominal poses.
4. Nose: one cavity/force/fit attempt; if unsuccessful, keep it static and explicitly disclosed. Do not weaken the main photographic bands to buy a nose mechanism.
5. Re-slice affected parts; run pivot, seating, gravity, retention, walls, anchoring, stance and stand/lift/tail gates with discriminating controls. Carry only unchanged evidence by hash. Preserve **22-tyre** table stance and **68h/920g/800/4-colour** caps.
6. Independently freeze the release plate hashes, fail each stale-member control, pack the final checked bytes, and build the final matched display from that exact selection. The old `e58bb7d5…` pack is not a shortcut to acceptance.

**No N14 print acceptance is given.** A collar preview, a correct CAD angle or a coherent old kit is not a shippable result. The restrained target is four convincingly extended, correctly hung mains with automatic table compression; the nose is the explicitly allowed bounded exception.
