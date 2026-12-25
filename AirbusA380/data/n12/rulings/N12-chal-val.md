# N12 challenger validation — Part 1 (packed kit / gates)

**VERDICT: REJECT for release on current evidence.** No production geometry defect established in the checks that passed. Gate blockers are A1.2 (solved swing can absorb first contact; required location check and BL control absent) and A1.3 (C1 pad identity fails as written). The staged tail result is positive, but the official reader is not an end-to-end R7 check. G-LIFT, deposited S-STAND and the release presentation are outside this Part 1 verdict.

Artifact: `R/n12/conductor-pack/kit-n12.gcode.3mf`, SHA-256 `e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`; not the superseded builder pack `23d8e7c3`. `R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012`. Scope: `N12-lead-ruling.md` R1–R9 plus binding amendment 1. All measurements were read-only; controls operated on in-memory copies.

## C01 — Pack, byte identity and caps: PASS

Read each `Metadata/plate_N.gcode` and its MD5 entry as ZIP member bytes, compared to the source-plate member in `conductor-pack/kit-inputs-n12.json`. **9/9 G-code source byte matches and 9/9 valid G-code MD5s.**

| Packed plate | SHA-256 prefix | Origin |
|---|---|---|
| 1 P1F | `669ed9a8` | f139c, byte-identical to published b18 |
| 2 P1A | `39acff1c` | T3oT1, byte-identical to b18 |
| 3 P2 | `bf56fa76` | graft B, byte-identical to b18 |
| 4 P3 | `6f5341ca` | N12 charcoal, not white b18 `f92c1c5f` |
| 5 G1W | `a6b8766a` | e1 source P1; unchanged bytes also verified against b18 |
| 6 G1A | `a422e370` | e1 source P2 |
| 7 STAND | `c9802683` | s4a |
| 8 C1 | `34a4aae2` | e1 source P3, not b18 `44a9b87e` |
| 9 P0 | `bdb49cff` | p0n12 |

BYTE-ID negative: XOR P1F byte 53,511,226 with `0x01` in memory → `82127d49…`, unequal to b18. Four slots. Time/grams are from the packed slicer headers and changes from physical AMS change calls after excluding initial selection, per plate:

| Scope | Time / mass / changes | Binding cap |
|---|---|---|
| Kit excluding optional C1 | **54:25:09 / 684.65 g / 686** | 68 h / 920 g / 800 |
| All 9 plates | **54:47:32 / 686.43 g / 686** | also under kit caps |
| STAND | **1:29:12 / 21.35 g / 0** | 1:45 / 30 g |
| G1W+G1A+P0 | **3:23:38 / 38.28 g / 74** | 3:35 / 40.2 g / 78 |
| P3 | **9:19:33 / 127.13 g / 233** | 9:25 / 128.0 g / 235 |

Per-slot sums in the pack records give 684.64 / 38.27 g rather than the two header sums; note the 0.01 g rounding, not a margin. A 128.50 g P3 control fails by **0.50 g**; actual P3 margins are **5:27 / 0.87 g / 2**. Conductor chain separately reports **6/6 controls** (map/object changes, wrong mass, stale stand); my independent read here was of bytes, MD5s, slot count and costs. Documentation fix: the free-text `note` in the actual `kit-inputs-n12.json` still says *C1 and P3 from N11*. Correct it to e1 C1 and charcoal P3, or drop the historical prose in the release ledger; the structured rows and bytes are correct.

## C02 — P3 starter deposition: PASS; final blend material not yet validated

On packed P3, union of G-code bead capsules in each starter’s **0.75 mm radius** ROI:

| Starter | Land Z=0.20 (mm²) | First fan at Z=2.72 coupled to Z=2.60 (mm²) |
|---|---:|---:|
| InL | 1.34720 | 1.02382 |
| OutL | 1.34756 | 0.76624 |
| InR | 1.34736 | 1.02145 |
| OutR | 1.34704 | 0.77142 |

Limits **1.30 / 0.70**; minimum starter-to-starter-layer intersection **1.19813 mm²**. All **21** starter layers Z **0.20–2.60**: charcoal, **0** white in the ROI. In-memory trim removes the preceding backing, **0.000 mm²** on all four (FAIL); reading b18 starter ROIs gives **26.56–27.08 mm²-layers** of white (FAIL).

Counted exact RGB material IDs in the two staged camera PNGs. Candidate **0/0** white starter pixels and **576/579** charcoal; b18 **576/579** white; single InL revert **576/0** white. OutL contributes **0** pixels in both cams: deposit evidence, not this pixel clause, covers it per A1.1. Bare trim has zero pixels of either starter colour; a pixel-only check would incorrectly pass it. Per the rule the deposited AND catches it. `p3/g_start_render.py` assigns material IDs by variant, so those PNGs test visibility/part identity, not the eventual `.blend`’s actual charcoal assignment. Check the final scene’s four starts and two cameras on its own hash; do not certify the dry/old-P3 blend as release evidence.

## C03 — Deposited bogie direction, gravity and table stance: PASS for Part 1

Read packed G1A capsules/slabs in body coordinates with the registered e1 transforms. At the recorded loaded stop (body WR/WL/BR/BL **17.6981/17.7090/11.9691/11.9991°**), compare minimum outer tread from first and last axles. At pitch 10.00°, respectively **+7.6981/+7.7090/+1.9691/+1.9991°** front-low. Through pitch 9.70–10.25 the nominal-seat range is W **+7.4481…+8.0090°**, B **+1.7191…+2.2991°**, within W +7…+10 and B +0.5…+3. W witnesses on P6 at bed Z **1.40** (`A0-WR/A1-WR`, `B0-WL/B1-WL`); B at **1.04** (`B0-BR/B2-BR`, `A0-BL/A2-BL`). This independently verifies direction/tread at the supplied seats, not a fresh all-hand G-STOP sector fit. `e1/g_seat_n12.log` records loaded throws **0.10946/0.10909/0.10315/0.10769 mm**; `e1/seat/gates.log` +0.30 pad control peaks **15.20° W / 9.95° B**, outside the bands. N11 pads return **−6.42…−6.27°** at 10°, and a level plant returns **0°**; both FAIL.

For G-R, integrated positive E volume/moment for both bogie halves, transformed to body frame, fitted deposited pin/bore sections to bound \(p,r\), and searched \((b\cos\alpha-h\sin\alpha-p)/(0.40r)\) on 5,001 samples from **−11.25°** (extra 1° over the ruled table bound) to the production stop+0.5−9.70°. Independent minima **3.3224/3.3256/3.9142/3.9175** (limit **3.00**); **+1.40 mm aft** CoM gives **0.8158/0.8182/1.4249/1.4283** (all FAIL). Fitted \(b\) is **2.0187/2.0200/2.3478/2.3497 mm**; \(r\) **1.3790–1.3795 mm**. G-R establishes gravity drive relative to bearing friction; it cannot validate absence of interference outside the bearing (C04).

Independent rigid tyre-plane solve with reported upward play at XCG **161.797 / 166.775** finds **22** gaps ≤ **0.00819 mm**, pitch **+0.03784°**, roll **+0.00400°**, nose **15.178 / 12.101%**. Builder's strict R2.5 reconstruction gives **0.0185 mm**, **+0.0377 / +0.0040°**, **15.19 / 12.11%**; retain the more conservative **0.0185**, not an improved claim. Locking WR on its front-low stop in my solve yields **2.8358 mm** max gap (`A1-WR`), **−0.3570° pitch / +1.7790° roll**, clearly FAIL. At 9.859°, first BR/BL tread contacts are the *front* axle; BL `A0-BL` bed witness **(175.5830, −17.9900, 0.00525)**, layer **1.04**. Its adverse-traction levelling arm is **7.654 mm**, normal load equivalent **0.366 g** needed to overcome the modelled gravity bias plus bearing friction; these are quasi-static predictions, not a physical 10-release P0 check.

## C04 — ASM-SWING: v1 false failure reproduced; v2 acceptance condition not met

On exact P6 `a422e370…`, BL +2.0° measured first available throw **0.095047 mm**, not the stop's fixed **0.10769 mm**. Applying the latter makes **0.00130998 mm²** intersection at body X/Z **(186.5158, 2.1659)**, radius **1.3437 mm**, lower-leg layer **1.04**, bogie layer **5.24**; +1.9° yields **0.00130969 mm²**. First-contact spot witnesses at −0.5…11° are at radius **1.3408–1.3514 mm**, consistent with the bore there. This is a v1 bearing false failure; do not cure it by clipping stock.

`gear/readers/asm_swing_v2.py` `seat_at` instead bisects any overlap \(>10^{-6}\) mm² in the **±2.75 mm square** and returns only a throw and jam Boolean. `at` subsequently measures the residual at that same throw. Therefore an early stationary cheek contact inside the square can shorten the throw and pass (unless it also creates a centred jam, prevents the stop witness, or causes a second interference). The accepted radius certificate is **±0.05 mm** around the bore at **100% of angles**; script emits **0** such checks and no `K-BUMP-SWING`. My bounded search for a legitimate ≥0.50-off-bearing BL 0.10 mm cheek addition yielding an earlier first contact found **0** feasible placements in the checked slabs/angles; this is not a passing negative control or an all-swing clearance proof.

The existing controls (a) 0.30 aft **0.327–0.334 mm²**, (b) old fixed oversize **0.0164–0.0220**, (c) 0.30 Y shift **12.6–12.8** fail as recorded, but none puts a locally shortened throw to the test. Unplanted centred runs are **0.00** on all four. **Exact disposition:** do not call solved v2 verified. Apply A1.2’s explicitly disclosed centred-only fallback (all four, controls a/c), or have the lead confirm the completed bearing-first run and the actual BL plant against these packed bytes. Do not revive v1.

## C05 — C1-MATCH: rest PASS; literal pad clause FAIL

Other **5/5** coupon STL sets are byte-identical to b18. Shift any one by 0.05 mm along body X: the extremal X surface alone establishes Hausdorff ≥ **0.050 mm**, versus **0.0001 mm**. Packed C1 comes from the declared rebuilt source (`34a4aae2…`), not b18; source IDs and file selection are correct.

Registered the C1 and production G1A mesh surfaces via `parts.json` `table` transforms, including both material STLs on production. At print-Z **3.731** (W, body X **174.575–175.775**, Z **1.60–4.05**), sectional Hausdorff errors are **0.43158/0.31037 mm** for free/stop; additions **0.135203/0.084696 mm²**. At print-Z **3.971** (B, X **193.255–195.155**, same body-Z range), **0.20001/0.30000 mm**, additions **0.075227/0.300003 mm²**. Those planar distances are not used as 3D Hausdorff bounds. Closest-triangle distances from sampled surface vertices and triangle/edge centres establish true 3D lower bounds for e1 of **0.37500/0.31037 mm W** and **0.000488/0.30000 mm B** (free/stop), all over \(10^{-4}\) mm. For example, on N12 `CTL-stop-W` at body **(175.38529, 32.31600, 2.99974)** the closest production triangle is **0.3103666 mm** away; N11 stop-W gives **0.79509 mm** on its own witness.

The differences are intentional in `n10_g1_build.py:119–126`: `CTL-stop-W/B` add +0.30 pad; `CTL-free-W/B` use `closed=True`. These are useful negative coupons, not duplicates of the production part. **Exact fix:** the lead must resolve A1.3 explicitly. Compare each packed-source mesh with its registered production-derived expected variant after applying the one declared modifier (+0.30 or closed), both ways ≤0.0001, with the ROI including the edited pad. Prove b18 and a 0.05-shifted rest coupon fail and retain the separate deposited G-STOP/G-FREE outcomes. Do not exclude the tested contact region or compare the four changed coupons only to their own source copies.

## C06 — Tailstrike: independent packed deposit PASS; final blend open

Official packed log **+2.2689 mm** on DEPOSIT / **+2.3290 mm** on proxy BLEND at 10.25°, hangs −0.5°, against **+2.00 mm**. Its 11.25° control **+0.6553 mm** fails; actual N11 scene independently **−5.468 mm**, and builder's +10-Z replay preserved the result. Independently opened the *actual dry* Stand scene and registered it to Table (fore/aft max residual **0.00000181/0.00000258 mm**). Actual pitch **9.8590°**, tyre floor **47.16620**, aft **50.16794**, difference **+3.00174 mm** at body **(243.4713, −0.00002, 12.4097)**. Reposing this actual dry geometry over the band, recalculating the rear-tyre cut each time, gives worst **+2.43667 mm** at **10.25° / −0.5°**, cut **196.14510**, witness **(245.10773, −0.00001, 12.70023)**; at 11.25° / −0.5°, **+0.73055 mm** (FAIL). The dry scene uses the old white-P3 printset; this is independent posed-geometry corroboration, not final scene approval.

Independent packed replay: read P6 tread capsule boundaries, translate each by its loaded seat vector (BL **dx +0.01952**, **dz −0.10591 mm**), and recompute the rear cut. For P1F/P1A take the rearmost support point of each positive non-auxiliary capsule and bottom of its slab; this minimizes \(z\cos\beta-x\sin\beta\) for these print transforms. **111** pitch samples × three hang offsets give worst **+2.37659 mm** at **10.25° / −0.5°**. Cut **X 196.14149** (range **196.12029–196.14149**). P1F witness at bed **Z 4.52**, G-code index **513259**, body capsule support **X 245.29870 / Z 12.67521**, centreline **Y 0.00069**; lowest `A0-BL` on P6 at layer **0.80**, print-frame **(175.59303, −18.23000, 0.00500)**. At 9.70° / −0.5° **+3.03850**; at 11.25° **+0.76307** nominal, **+0.67037** worst (FAIL), P1A bed Z **2.48** at body X **276.79178**. On 101 hang samples per hand at both pitch ends, each hand's minimum tread world Z monotonically falls over −0.5…+0.5°; the all−0.5 endpoint is adverse, not averaged across hands. Adding 10 mm to both support heights leaves their mathematical difference invariant. The independently corrected packed result is **0.1077 mm** higher than the cached result, almost exactly the loaded BL downward throw projected into world Z; the unchanged fuselage bead governs.

`air/ts/g_tailstrike.py` computes `xrear_hung` but ignores it in favour of **196.255 mm**; its BLEND line reposes N11 Table clouds rather than reading the final Stand scene; tyres come from a precomputed source cache, without loaded bearing translations (~**0.10 mm**). Source-byte identity secures plate selection, not the correctness of those computations. Its deposit exterior scope is P1F/P1A only. In the independent dry BLEND scan, P2 stabilizer-R-3 is the next non-fuselage-plate contender at body **(338.64011, 10.90950, 38.56223)**, respectively **9.744/8.806 mm** above the lowest fuselage vertex at the pitch ends. P3 pieces have no vertices aft of **X 196.0** in that scan. **Exact fix:** use the current-state outer tread cut per reader (test bead extent, not centreline alone), apply the handoff seat X/Z offsets, read the final Stand geometry by hash, and explicitly cover or bound the other pieces that cross the cut. Re-run the two failure controls and +10-Z invariance with those same readers. Keep this apart from the pending deposited S-STAND/full-swing and G-LIFT v4b/K-NECK addendum.

## A2.2 re-check — C1-MATCH v2 PASS; C05 closed

Kit unchanged: `e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`. Packed P8 `34a4aae2afad5bdd8f5777f5282953032a9d7dab8c75006f453d64d4eedc441d` matches e1 source P3 G-code, MD5 and plate JSON byte for byte. The print-only archive does not carry the meshes; the audit extracted source 3MF triangles via component/build transforms and checked G-code instance IDs **537–545**, plus matching source STLs by digest and surface distance. Packed G1A P6 `a422e370…` is likewise bound to e1 source P2.

Regenerated with e1 `K.params/half/lower_leg/upper_leg/nose_wheel`, trims W **−1.62°** / B **−0.10°**, pad deltas **0/0**, and only the named coupon’s modifier (including the joint cube cut and tyre flat). Registered in body coordinates via each `table`/`fixed` map, with no cropped ROI or fitted translation. At every vertex, triangle centre and edge centre, computed exact point-to-triangle distance to the opposing mesh; columns are directional *sampled maxima* in mm. Separate G-STOP and G-FREE deposition evidence is unchanged.

| P8 ID and coupon | Modifier | Source → expected | Expected → source |
|---|---|---:|---:|
| 537 `CTL-stop-W` | `pad_extra=0.30` | 2.809e−6 | 3.299e−6 |
| 538 `CTL-free-W` | `closed=True` | 7.960e−7 | 7.959e−7 |
| 539 `CTL-stop-B` | `pad_extra=0.30` | 4.017e−7 | 4.014e−7 |
| 540 `CTL-free-B` | `closed=True` | 4.207e−6 | 4.203e−6 |
| 541 `CTL-fit-W` | `eye_d=2.50` | 5.120e−7 | 5.131e−7 |
| 542 `CTL-cap-W` | `eye_cut=1.0` | 1.964e−6 | 1.964e−6 |
| 543 `CTL-bta-W` | `bta_ext=0.40` | 9.901e−7 | 9.904e−7 |
| 544 `CTL-joint-W` | `tenon_plus=0.10`, cube cut | 8.35968e−6 | **8.35979e−6** |
| 545 `CTL-tyre-N` | `flat=0.125` | 7.60251e−6 | 7.60247e−6 |

**Clause 2 PASS:** production hooks restored, same pad zeros and trims, no coupon modifiers. Both materials on **8/8** production halves (all four hands) pass both ways. Max to the P6 source mesh **7.85129e−6 mm** (`WL-bogie-B` alloy, ID 527 at body **170.21261, −29.69000, 2.22220**), and to the actual production STLs **3.30017e−6 mm**; limit **1.0e−4 mm**.

**3/3 control types FAIL as required.** Bound kit-b18 P8 `44a9b87e…` to d9 source P3: two-way maxima **1.34321/0.91984/1.13576/1.13783 mm** (stop-W/free-W/stop-B/free-B), all four reject. Shift +0.05 mm body X on ID 545: **0.05000760 mm** both ways. B14 generator at W/B **14.28°/8.14°**, otherwise unchanged: right A alloy **1.34468/1.13879 mm** (W/B), at body **(175.35728, 31.64000, 4.03974)** and **(194.35936, 13.76000, 4.03878)** on the planted meshes. Charcoal stays within **3.20e−7 mm**, confirming the control changes the alloy pad rather than shifting the assembly.

Retain C1 on this kit. Script, full log and directional witnesses: `R/n12/chal/c1match/{c1match.py,c1match.log,c1match.json}`; script SHA-256 `18e62204db21ad1e27801e5f8f93238becee9c98c90b47e1554bd04bf55fefff`. This closes C05 only; release validation is separate.
