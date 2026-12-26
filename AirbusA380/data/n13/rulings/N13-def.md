# N13 defender, round 1 — make the gear drop visible, not merely the review stronger

**Recommendation: a bounded trial of a keyed, captive, two-stop gravity slider, with longer hidden guidance; allow modest local cylinder thickening rather than add springs or miniature linkages.** The first likeness preview should show approximately **2.5 mm extra main-gear drop** at the *unchanged, re-solved owner camera*, subject to the critic/lead's independently registered photographic targets. This is a provisional design target, **not a measured Airbus stroke**.

**Simplest fallback:** the same captive slider operated manually between two positions, **only if the lead obtains permission for a manual adjustment**. It preserves one gear set and no loose parts, but does not satisfy an automatic stand-to-table transition. A fixed longer leg, a second gear set or another pitch-only change is not a compliant substitute.

**Round-1 verdict: ACCEPT WITH FIXES as a direction for a proof, not print approval.** No N13 mechanism, slice, photographic stroke survey or finished owner-camera fit has been supplied. Do not call a CAD drop animation a functioning gravity mechanism.

## Sources and independence

- **[B]** `BRIEF-N13.md`, `owner-N13.png` in this directory. Owner: **“I do not see any changes in the new model.”** Required: visibly extended main gear on the stand; the same model with static-height legs, flat bogies and **22 tyres touching** on the table; no swaps or loose parts; simple mechanisms; **0.45 mm** minimum walls/struts; **0.4 mm nozzle**, **4 AMS colours**.
- **[M]** Independently hashed/read current `AirbusA380/AirbusA380.blend`: **`cee0dadfc28e0498c941d5cde2d855df689c7bac106b25c9e106ded67cc94806`**. Independently rehashed kit: **`e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`**. The brief identifies published N12 commit **`f0f3782`**.
- **[G]** `AirbusA380/scripts/n10/gear/g1/r9/e/srcp/n10_g1_geom.py`, `LEG`/`SPIG` at lines **38–53**, `lower_leg()` **308–350**, `upper_leg()` **514–553**. Existing split is glued/keyed, not a sliding cartridge.
- **[P]** Existing native reference photographs: [A6-EOC departing LAX](https://commons.wikimedia.org/wiki/File:A6-EOC_LAX_(24943436185).jpg), **4131×2647**, CC BY-SA 2.0; [D-AIMA departing Stuttgart](https://commons.wikimedia.org/wiki/File:A380-800_der_Lufthansa_(D-AIMA)_beim_Start_in_Stuttgart.jpg), **2896×1936**, public domain. Independently inspected the unlined gear crops and gridded chrome sheets from the N12 reference pack.
- **[PC]** `R/n12/critic/pnp_results_v3.json`, where `R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012`; final `R/n12/publish/gear/views/n12/boards.json` and `_src/pnp-render-n12.json`. The photograph hub picks are the N12 helper's by-eye picks, not fresh defender picks.
- **[N12]** Published README/REVIEW and `data/n12/rulings/`, particularly `N12-critic.md`, `N12-chal.md`, `N12-lead-final.md`, my earlier `N12-def-val.md` and `N12-add-def.md`.
- **[AC]** Manufacturer A380 Aircraft Characteristics p37 ground heights and p87 pit clearances, independently read in the preceding defender review. Pit clearance is **not a directly authenticated oleo stroke**.
- **[PROCESS]** `aircraft-experts/README.md`, `PROCESS.md`, `LESSONS.md`.

Fresh mesh measurements used headless Blender, raw vertices/object matrices and the Table→Stand transform obtained from the two `fore-white` matrices. Mesh volume/centroid calculations are full-solid geometric estimates, not the actual infilled print mass. No model, source, image or slice was changed; only this report was written.

No other N13 review was present at the independent-report inspection. The findings below check the brief and existing N12 claims; they do not invent agreement with pending N13 reviewers.

## Numbered findings

### D01 — PARTLY: “no changes” is understandable at this view, not literally true

**[B, M, N12]** The owner's screenshot is **1517×345 px** and shows the low port-side main-gear/wing/aft-body view. Five visible main-wheel centres are approximately:

`(355,285), (398,279), (420,297), (461,293), (503,292) px`.

These are independent manual picks in the screenshot. The near wing axle line is already **front-low by approximately 7.94° projected**: `atan2(285−279,398−355)`. The three body wheels are much nearer level. That supports the brief's identification of the **N12 direction**, although the screenshot alone does not identify the blend's SHA.

N12's pitch, bogie attitudes and starter colour genuinely changed. However, **P1F/P1A/P2 and G1W stayed byte-identical**, and no oleo travel was added. The same cramped leg-to-belly relationship remains. The owner's complaint is therefore credible as a **visible configuration shortfall**, not a reason to deny that the previous changes existed.

Do not answer this request with a darker tyre, a larger label, a different lens, a taller stand or another few degrees of body pitch. Those do not produce the requested **relative bogie-to-airframe drop**.

### D02 — CONFIRMED local scale: a 2–3 mm drop should be readily legible

**[B, M]** Independently estimated visible tyre diameters are **31–35 px**, mean **32.8 px**, against unchanged **7.00 mm** main tyres. Local scale is approximately **4.43–5.00 px/mm**, mean **4.686 px/mm**.

Using that tyre-based local ruler:

| Additional drop | Approximate screen displacement before perspective/axis correction |
|---|---:|
| 1.0 mm | 4.69 px |
| 2.0 mm | 9.37 px |
| 2.5 mm | 11.71 px |
| 3.0 mm | 14.06 px |
| 4.0 mm | 18.74 px |

A simple 10° projection factor makes the provisional **2.5 mm** displacement approximately **10.90–12.31 px**. This is a visibility screen, **not a solved-camera measurement**. The existing N12 owner camera used a different **1061×275 px** screenshot, so it must not be reused as though it were N13's registration.

**Proposed visible-change gate for the lead:**

- Re-solve the N13 owner camera on unchanged airframe landmarks; lock camera, airframe transform, crop, materials and lighting between N12 and the candidate.
- At the near wing and body gear, measure **additional axle-line separation from the same local wing/belly datum**, not a change of overall image location.
- Provisional minimum **2.0 mm physical relative drop** and **8 px** at the original screenshot size, **provided the independently measured photographic target supports that stroke**.
- Show the extra exposed alloy piston and both bogie outlines without the stand occluding them.
- N12 **0 mm additional travel** must fail. A zero-travel candidate with a changed camera/pitch must also fail.

The final pixel threshold should exceed the measured registration uncertainty; if the photo requires less travel, improve evidence/crop rather than exaggerate the aircraft to satisfy an arbitrary pixel score.

### D03 — PARTLY: the photos support a lower gear appearance, but not one universal 2–4.5 mm stroke

**[P, PC]** I independently recomputed the vertical difference between the helper's photo axle-centre picks and the final N12 rendered front/rear axle midpoint, using each photograph's local tyre diameter:

| Reference | Gear | Photo − N12 screen Y | Tyre-scaled apparent difference |
|---|---|---:|---:|
| EOC | WR | +18.39 px | +1.430 mm |
| EOC | WL | +57.84 px | +4.218 mm |
| EOC | BR | +34.19 px | +2.630 mm |
| EOC | BL | +50.67 px | +3.898 mm |
| DAI | WR | +22.47 px | +2.967 mm |
| DAI | WL | −8.40 px | −1.109 mm |
| DAI | BR | +18.33 px | +2.516 mm |
| DAI | BL | +5.98 px | +0.821 mm |

These are **my arithmetic on existing picks/registration**, not a fresh independent photograph fit. The inconsistent near/far results, including a negative DAI WL residual, prove that the board's “tens of pixels lower” **cannot be directly read as pure oleo travel for every hand**.

Existing camera RMS is approximately **25.1 px EOC / 12.8 px DAI** for the model, and **22.8/13.1 px** for the critic's original fits. At local tyre scales, those errors are of order **1–2 mm**. Airframe contour, bank, perspective, occlusion and differing bogie angles matter.

**Required amendment:** obtain per-gear targets using a local, same-photograph belly/wing datum and the same piston endpoints. Never compare the model's **gland-to-tyre-top 0.67/0.93 mm** with a photograph's **gland-to-fork or gland-to-pivot length**.

The current source's rod runs from body **Z 3.50+1.90=5.40 mm** to gland **Z 7.674/7.927 mm**, giving axial rod spans **2.274/2.527 mm** before obscuration and trim. The earlier **3.47/3.76 mm** photo chrome means cannot simply be added as travel; they are target **visible lengths**, and their endpoints must match.

I support **approximately 2.5 mm as a first visible preview**, with a **2–3 mm exploration band** until the critic supplies matched targets. I dispute treating **2.88 mm NLG / 2.66 mm WLG / 2.33 mm BLG** derived from AC pits as exact, independently proven stroke values.

### D04 — CONFIRMED: merely freeing the existing glued spigot is not a viable full-travel design

**[G, M]** Existing dimensions:

| Item | Wing gear | Body gear |
|---|---:|---:|
| Outer cylinder Ø | 2.15 mm | 2.40 mm |
| Visible piston Ø | 1.45 mm | 1.55 mm |
| Hidden keyed spigot Ø | 0.90 mm | 1.00 mm |
| Current spigot engagement | 3.20 mm | 3.20 mm |
| Gland Z | 7.674 mm | 7.927 mm |
| Shoulder land Z | 17.875 mm | 10.320 mm |

My independent mesh bounds reproduce gland/upper limits: W upper **Z 7.674–21.575**, B **7.927–14.525 mm**. Body cartridge stock from gland to the current tenon tip is only **6.598 mm**; the exposed body cylinder below its shoulder is **2.393 mm**.

At **0.15 mm radial play**, a full-piston bore inside the current cylinder leaves walls:

- W `(2.15−1.45−0.30)/2 = 0.200 mm`;
- B `(2.40−1.55−0.30)/2 = 0.275 mm`.

Both fail **0.45 mm**. Minimum external cylinders would be **Ø2.65 / Ø2.75 mm**, before retention notches or actual sliced deviations.

At **2.5/3.0 mm** travel the existing 3.2 mm guide retains only **0.7/0.2 mm** overlap. That is not a robust pair of guide reactions with an off-axis bogie attached.

**Defensible simplification:** first examine a **longer hidden keyed spine** instead of guiding the entire visible piston. With current Ø0.90/1.00 spigots and 0.15 mm radial play, nominal walls would be **0.475/0.550 mm** in the present cylinders. This is just a packaging advantage; the slender spine's bending, stop strength, retention and deposited clearances still need proof.

Do not call the original glued joint “a slider” after deleting the glue. Its guide length and stop/retention geometry must change.

### D05 — CONFIRMED screen: guidance and friction, not extra plastic grams, dominate the risk

**[M, G, N12]** I independently integrated the actual Stand-scene lower-leg plus four bogie material-half meshes for each main gear at the N12 hangs:

| Hand | Full-solid moving volume | Full-solid mass at 1.24 g/cm³ | Axial gravity drive at 10° |
|---|---:|---:|---:|
| WR | 565.103 mm³ | 0.700728 g | 6.767 mN |
| WL | 565.103 mm³ | 0.700728 g | 6.767 mN |
| BR | 878.543 mm³ | 1.089394 g | 10.521 mN |
| BL | 878.543 mm³ | 1.089394 g | 10.521 mN |

These are **full-solid upper-mass estimates**, not deposited moving masses or measured breakaway forces. The existing N12 challenger estimated **0.625/0.978 g**, giving approximately **6.04/9.44 mN** drive; the discrepancy is a reason to use the actual new deposited mass for a final force gate, not the more favourable number.

From the actual geometric moving centroids, after a hypothetical **2.5 mm body-Z drop**, perpendicular gravity-line offsets from the gland are approximately:

- W **1.122 mm**;
- B **2.034 mm**.

A simple conservative two-reaction Coulomb screen with **μ=0.40**,

`friction/weight ≈ μ(sin10° + 2e/L)`,

needs effective guide separation about **2.16 mm W / 3.92 mm B** to reserve half the axial gravity budget. This excludes roughness, wedging, stop rubbing, glue and the new geometry's mass/CG change.

Thus the body slider needs approximately **2.5+3.92=6.42 mm** shaft/guide travel envelope, **before** a roof wall, lead-in or captive stop. Adding just **0.45 mm** end stock gives **6.87 mm**, already greater than the present **6.598 mm** overall stock. A “drop-in” body telescope is not established.

The table's approximately **273 g** total load is not the hanging drive. Existing body-gear shares approximately **41–45%** imply **112–124 g** per body gear, around **1.1–1.2 N**; the hanging drive is only about **0.01 N**. Wing gears may carry near-zero final airframe load in the rigid solve. Their own moving weight and table contact still matter, so zero airframe share does **not** prove they cannot compress; it does mean that a coupled sit-down solve is needed.

The mechanism must survive the much larger table stop load **and** move under millinewton hanging force. Do not add a detent, spring or snap friction and then assume gravity will overcome it.

### D06 — AGREE with restraint: small cylinder widening is cheaper visually than a bulky external mechanism

**[D02, D04, M]** For a full-piston guide, minimum changes to OD are **+0.50 mm W / +0.35 mm B**: radius increases **0.250/0.175 mm**, roughly **1.2/0.8 screen px** at the owner gear scale.

For comparison, **2.5 mm drop** is approximately **11–12 screen px**. A small diameter compromise buys much more obvious leg extension than it costs in silhouette, provided the lead/critic accept it.

A simple **6 mm-long cylindrical widening screen** adds only about **0.0140 g per W / 0.0105 g per B** in full-solid plastic. This does **not** include extra shaft/retainers, new supports or purge, and is not a predicted new plate cost.

Prefer hidden guide length and limited local cylinder growth to:

- a broad rectangular guide hanging alongside the piston;
- a new Ø5.5-like keeper dominating the wheel pair;
- a chain of tiny moving scissor links;
- another separate visible collar or pin.

The **0.45 mm** floor is not a licence to put only one fragile road around a notched bearing; check the sliced surviving wall around the whole retention feature.

### D07 — AGREE: keep the existing 10° pitch and bogie stops for the first preview

**[M, N12]** The independent preceding final-blend check gives W world **+7.84/+7.85°**, B **+2.11/+2.14°**, nominal clearance **+3.00174 mm** and conservative recorded gate **+2.37659 mm**.

My new uniform-main-drop CAD screen at nominal hangs gives:

| Main drop | Clearance at 10.25° | Clearance at 11.25° |
|---|---:|---:|
| 0 mm | +2.52937 mm | +0.82280 mm |
| 2.0 mm | +4.49745 mm | +2.78437 mm |
| 2.5 mm | +4.98947 mm | +3.27476 mm |
| 3.0 mm | +5.48149 mm | +3.76516 mm |

This is **a synthetic uniform-body-Z mesh translation**, not the new mechanism's actual travel, loaded hang or deposited tail gate. It shows why extension should not be spent immediately on a steeper pose.

Hold approximately **10°** while proving the visible relative drop, and preserve the independently supported wing-front-low/body-nearly-level distinction. A later pitch decision belongs to the lead after new stroke/clearance evidence.

Do not reuse **11.25°** as a mandatory failing tail control if extension makes it legitimately pass. Keep N12's zero-travel negative control for the extension gate, and choose an actually unsafe higher pitch for the new tail gate without changing the **+2.00 mm** clearance requirement.

### D08 — AMEND: manual alternatives are legitimate only as named, owner-approved fallbacks

**[B, D04–D05]**

| Candidate | Likeness benefit | Mechanism/assembly cost | Defender vote |
|---|---|---|---|
| **Keyed captive gravity slider, two hard stops, no spring/detent** | Approximately 2–3 mm additional drop can be visible; table compresses without swapping | Four new main slides; longer guidance and integral retention; new slice/assembly proof | **AGREE for one bounded proof** |
| **Same captive slider manually set at two positions** | Same visible drop if it stays at its selected stop | Adds four manual adjustments; retention remains necessary; cannot claim automatic compression | **AMEND: lead/owner permission required** |
| **External manual detent/clip or bayonet hardware** | No extra likeness beyond the plain slider | Extra snap/rotation/retention features and wrong-orientation risk | **REJECT unless plain captive option demonstrably fails** |
| **Fixed +1 mm legs** | Only approximately 4.7 px local drop | No new joint, but alters table heights and does not change between states | **REJECT as N13 fulfilment** |
| **Fixed +2.5 mm legs** | Approximately 11–12 px visible | Leaves the table aircraft approximately 2.5 mm taller | **REJECT as N13 fulfilment** |
| **Two interchangeable gear sets** | Can match each pose | Swapping/loose assemblies, explicitly prohibited | **REJECT** |
| **Static legs + more disclosure/pitch/colour** | 0 mm relative extension | Cheapest, but repeats the owner's visible failure | **REJECT as N13 fulfilment** |

The **nose gear is outside the owner's screenshot**, so prioritize one W and one B proof and the four main slides for the visible preview. A fifth nose slider should earn its place through the full-aircraft photo/stance requirement; do not silently imply a four-main-slider proof establishes an accurate unloaded nose leg.

## Ranked top ten — likeness gained per print/assembly risk

These are priorities, not ten added details. Unsliced N13 alternatives have **no verified hours/grams/transitions**.

1. **Show 2–3 mm relative main-gear drop at the locked N13 owner camera** — approximately **9–14 px** here, directly addresses the complaint. [D02]
2. **Prove one complete wing/body slider pair before the body** — tests the **~6–10 mN** force problem and the shorter **6.598 mm** body envelope, rather than proving only the easier W unit. [D04–D05]
3. **Use the longer hidden keyed spine first** — nominal current-envelope walls **0.475/0.550 mm**, versus **0.200/0.275 mm** for a full-piston bore. [D04]
4. **Accept modest local cylinder widening if necessary** — about **0.8–1.2 px** radius cost versus **11–12 px** drop benefit; no new colour. [D06]
5. **Retain N12's bogie shape, tyres and near-level B hang** — preserve **7 mm tyres / 8.5 and 17 mm wheelbases**, rather than turn all four trucks dramatically front-low. [M, G, D07]
6. **Prove captive travel and automatic sit-down to 22 tyre contacts** — automatic operation is a requirement, not decoration; table stops see approximately **1.1–1.2 N** on body gear. [D05]
7. **Keep 10° pitch while isolating extension** — synthetic **2.5 mm** main drop adds approximately **2.46 mm** clearance at 10.25°, without another stand change. [D07]
8. **Reuse unchanged P1F/P1A/P2/P3 wherever the cartridge fits** — N12 already costs **54.42 h / 684.65 g / 686**; do not reopen the expensive body for an unproven tiny slider. [K, N12]
9. **If gravity fails, ask for the plain manual captive fallback** — same appearance, fewer requirements than springs or external linkages, but the **four manual adjustments** must be admitted. [D08]
10. **Defer aft-body/tail micro-detail until the gear change is visible** — existing reported aft contour **0.43–0.93 mm** matters, but a new engraved line will not substitute for **2–3 mm gear drop**. [N12, D02]

## Do not add

1. **No coil springs, magnets, loose pins or separate retaining rings:** the current hanging drive is only millinewtons and the owner prohibits tiny separate parts. Use integral captive stops and keyed guidance. [B, D05]
2. **No moving torque-link/scissor mechanism this round:** existing decorative links can stay integral to their proper moving/fixed part, but a rod must not rigidly bridge the slider. Prove the complete **0…stroke** sweep, not an attractive resting pose. [G, B]
3. **No thin telescope in the unchanged full-piston cylinder:** **0.200/0.275 mm** nominal walls fail **0.45 mm**. [D04]
4. **No hidden fake extension:** moving only the rendered bogie, enlarging tyres, lowering the stand or changing the lens must not pass the physical-drop gate. N12's **0 mm** travel remains the negative control. [D02]
5. **No steeper pitch to make the screenshot look different:** keep approximately **10°** until actual extension and conservative tail clearance are proven. [D07]
6. **No further spinner/fan/livery work as the headline fix:** the N12 starter is already charcoal at all four intakes; it is largely outside this rear/side view. [M, N12]
7. **No raised rivets, brake hoses or new tiny gear actuators:** omit subscale clutter; future nonmoving details should be engraved or expressed in an existing alloy/charcoal boundary only after a visibility/print gate. [B, PROCESS]
8. **No whole-body “proportion” rebuild without a new matched contour defect:** preserve the previously verified ground heights within **0.25 mm**, **363.65 mm** length and **398.75 mm** span. [M, N12]

## Proof requirements that earn a release, not just a preview

For the lead/challenger to specify exactly on the new slices:

- **Travel/visibility:** per-gear physical stroke, matched owner-camera drop and correct photo datums; N12 and a visually misleading zero-travel plant fail.
- **Guide:** surviving wall ≥**0.45 mm** throughout the actual printed bore/retainer; clearance and guidance at both stops and every intermediate state; a deliberately tightened guide fails.
- **Gravity:** actual deposited moving mass/CG, explicit friction assumptions and a conservative breakaway budget; an imposed stiction/locked slider fails. Digital evidence remains digital, not a claim of an already tested physical print.
- **Retention:** no escape path under extension/off-axis displacement; removing or undersizing the captive stop fails.
- **Compression:** full contact-driven stand-to-table path, not just two hand-posed endpoints; no swap, no glue in the slider or pivot, and all **22 tyres** at the agreed table-height condition. A slider locked extended must fail.
- **Interaction:** full bogie swing at every slider state, stand gap and lift-off sweep, new tail-strike sweep with per-state rear tread datum and **≥+2.00 mm** margin. Do not carry N12's centred-only pivot evidence across changed loaded geometry by assertion.
- **Cost:** actual new G1W/G1A/P0 and C1 if changed; source-match proof coupons to production. Current kit caps **68 h / 920 g / 800 changes / 4 colours**, with prior per-plate caps in force until explicitly re-ruled.

**Smallest next action:** one W/B cartridge proof and a locked-camera visible-drop preview, with the lead's measured photo targets. If packaging or gravity fails, report the limiting number and seek the manual captive fallback—not a third invisible “done” model.
