# N14 plan challenge — Defender

**VOTE: ACCEPT-WITH-CHANGES.** The main direction earns its cost: physically lower yoke tops, extended oleos, a positively seated fork, a rounder W lower barrel, and no new loose parts. I request **three changes only**, all before S1 reader freeze. This is a plan vote, not acceptance of unbuilt or unsliced geometry.

**Sources:** `S14/N14-lead-ruling.md` (R), my `N14-def.md` D01–D10 (D), `N14-critic.md` §§2/4/5 (S), the current published `AirbusA380.blend` (M), `R14/critic/owner_n14_cam.json` (J), and S13 `N13-lead-amend1.md` §A5 (A). New read-only baseline measurement: `R14/def/vote_measure.py`, run headlessly on M; stdout contains the values below. No model or ruling was changed.

## Three requested changes

### V1 — AMEND D2/G-DROP before freezing: distinguish oleo travel from table-to-hung axle displacement; make the short-W fallback owner-only

**Evidence:** R D2 defines the change in body-frame mid-axle Z from the flat **Table** pose to the settled **Stand** pose. R1 and G-DROP then treat that quantity as the oleo stroke. The existing freely swinging bogie already contributes a nonzero displacement without any oleo travel:

| Hand | Table mid-axle Z | N12 Stand mid-axle Z, body frame | Existing swing contribution | Plus nominal R1 stroke, screening only |
|---|---:|---:|---:|---:|
| WR | 3.500003 | 2.754487 | **0.745516** | **3.725516** at W2.98 |
| WL | 3.500003 | 2.754452 | **0.745551** | **3.725551** at W2.98 |
| BR | 3.500003 | 2.963068 | **0.536934** | **3.486934** at B2.95 |
| BL | 3.499997 | 2.957520 | **0.542477** | **3.492477** at B2.95 |

Method: connected charcoal tyre-component centres transformed by each scene's inverse fore-body matrix [M, `vote_measure.py`]. The last column is a screen retaining the old hang, **not a new candidate prediction**; R2's pad changes alter it further. It proves that zero oleo stroke does not mean zero D2 displacement. The nominal screening values exceed R's upper G-DROP limits **3.40 W / 3.20 B** by about **0.326 / 0.287–0.292 mm** even though the nominal strokes themselves lie within their intended bands.

**Required amendment:** keep three separately labelled quantities:
1. actual stop-to-stop oleo travel;
2. absolute Table→Stand mid-axle displacement, including swing/cock;
3. photo/owner axle residual versus N12 at the same registered airborne pose.

The lead must bind each target to the corresponding measured source before S1. Do **not** silently widen G-DROP or subtract a convenient constant after slicing. Where the existing target is a travel/incremental-airborne target, put it on that reader; retain the absolute axle position as a separately measured likeness check.

R F1's **W2.70 + LINK_DZ1.00** produces **3.70 mm chrome**, but is **0.25 mm below R's 2.95 travel floor**, approximately **0.93 owner px** at 3.72 px/mm. Against S's **3.32 mm** photo median it remains **0.62 mm / 2.31 px** short. Thus the W fallback must be **owner-choice only**, like B F3, unless it satisfies the correctly source-bound reader. It must not receive automatic complete-N14 acceptance merely because trimming the yoke makes chrome pass.

**Why this earns its place:** this avoids rejecting a sound moving assembly for a mixed datum, adding unnecessary travel, or passing a shorter leg on appearance alone. It adds **0 parts, 0 g, 0 transitions**. The owner's complaint is gear position, not just a longer alloy-colour stripe.

### V2 — AMEND camera provenance/validation, not the aircraft: the quoted 3.19 px is not an airframe-only fit record

**Evidence:** R D5 adopts `owner_n14_cam.json` with RMS **3.19 px**; S §2 calls it a 12-airframe-landmark solution. The supplied JSON's `points`/`n_pts` instead list **6 gear hubs out of 12 points**:
`nlg_hub`, `wl_front_hub`, `wl_rear_hub`, `bl_front_hub`, `bl_mid_hub`, `bl_rear_hub`.
The other six are nose tip, three fence landmarks, APU tip and left stabilizer tip. Independently recomputing the listed residuals gives **3.194824 px** overall, but **4.090102 px** on the six non-gear points [J].

This metadata discrepancy does **not** prove the locked camera is wrong. Registering the known N12 model to its own screenshot can legitimately use known N12 hubs. It does mean those hub residuals cannot simultaneously be described as held-out, gear-independent evidence.

**Required amendment:** provide the actual fit-versus-score point set and correct the label. Keep the camera if unchanged-airframe **held-out** landmarks independently validate it; otherwise refit from airframe-only points once. Lock that camera for N12/N14 and never fit it to the candidate's new gear. Do not redo all five photo cameras without a demonstrated problem, and do not modify geometry to absorb registration error.

**Why this earns its place:** the claimed **0.19 px** subpixel allowance and the expected **8–10 px** extension gain [R G-DROP; D01] require honest registration uncertainty. This is a small evidence correction, **0 print cost**, and directly covers D10's artefact-versus-geometry requirement.

### V3 — AMEND the non-discriminating stop control and settle the carried lift reader before freeze

**Evidence:** R G-ATT requires K3, “pads un-centred (g8b WL) plus measured α”, to fail. For W2.98, independently enumerating R's own inputs gives:
- guide cock `atan(0.366/8.801)` = **2.38134°**;
- un-centred WL, **α=0**: **5.06666…10.78734°**, which **passes** [5,12];
- un-centred WL, **α=0.05°**: **5.01666…10.83734°**, which also **passes**.

A successful low-tilt shoulder can therefore make this alleged negative control compliant. Requiring it to fail would punish the improvement or trigger another reader loop. This reproduces the kind of non-discriminating controls that consumed N13.

**Required amendment:** retain K3's old un-centred case as **INFO** if it is compliant; replace its mandatory failure with a deliberately wrong pad/contact state that exceeds the actual band. For example, a **−1.00°** pad shift from the centred W2.98 envelope gives **4.63966…10.36034°** at α=0: a clear **0.36034°** low-side failure. Run it through the actual reachable-contact predicate, not just this scalar screen. Keep K1/K2 and the real physical contact controls; no limit is weakened.

Also settle the lift-reader identity in that same freeze: R §4 names **G-LIFT v4b**, whereas A §A5 explicitly names **v4d, not v4b**, with a full slide/angle check and intermediate-stroke control. Choose and hash the reader implementing R's stated full sweep and **0.10 mm peg / 0.30 mm other** clearances. Do not accidentally carry an endpoint-only version under an old label.

**Why this earns its place:** a mandatory non-failing control or stale reader adds time and no visible realism. Resolve these before the one production try, rather than treating a routine naming/control defect as a reason for more mechanism work.

## What I defend: gain versus cost and restraint

- **AGREE — R1/R2 physical chrome correction.** Nominal **3.70 mm** improves N13's **2.90 W/2.60 B** by **0.80/1.10 mm** [D01/R1]. The yoke is physically cut lower, not merely painted alloy. R's W yoke height **4.20 mm** versus approximately **3.20 mm** real remains a disclosed **1.00 mm** silhouette compromise; do not enlarge the joint further just to add detail.
- **AGREE — re-centred, bed-backed fork.** R's bed-side socket wall changes from **0.00/0.05 mm** to **0.52/0.67 mm CAD**. W/B track moves **0.50/0.60 mm per side** as part of that necessary joint work [R §0/R2]. The track gain is small in the owner's side view, but it is effectively bundled with the datum repair and adds **no loose part**. Keep deposited contact, pin-clearance and pivot checks.
- **AGREE — W slab removal.** R3 clips the white graft below **Z9.80**, with a **3.05 mm** barrel-width gate against the old **3.60 mm** control [R3/§5]. It removes stock and a toy cue rather than adding decoration.
- **AGREE — +0.70 mm column, not a stand redesign.** Using the archived B2.55/40.456 witness gives approximately **40.762 mm at B2.95** and **40.614 mm at B3.10** with +0.70 [D06/A; independent axial arithmetic]. The latter has only **0.114 mm** above 40.50 before the full sweep; no nominal-screen acceptance. This is a justified small functional change for the owner's endorsed longer stand, not a new cage/base.
- **AGREE — one nose attempt.** The new vertical/straight **3.30 mm** nose travel is high-value at the owner's full-side view; P1F's archived remaining budget is only **13:10 / 3.08 g / 4 net changes** [D07/D09]. Keep the single bounded packaging/force/slice screen; do not add springs, detents or a second gear set.
- **AGREE — defer wheel dishing, belly loft and extra links.** Wheel dishing touches **22 tyres** and their repeated fit/pivot evidence [R scope/S04]; belly error is **−0.93 mm** [R board]. These are real residuals, but not a reason to restart the airframe or add clutter during this correction.

## What will still look wrong if dropped

1. **Nose fallback is the largest visible residual.** F-N1 retains approximately **3.88 mm chrome deficit**, **+9.3° upper rake** and **34.6° kink** [R §3; S §4.3]. At the owner's **3.53 px/mm** nose scale, the chrome deficit is roughly **13.7 px**. The brief permits this disclosed exception, so I do not request another mechanism or a fourth change. But the owner board must prominently show these numbers, not hide them behind “static” or “gear deployed”. It cannot be described as all five oleos matching lift-off.
2. **Short-W fallback remains under-positioned despite 3.70 mm chrome.** The **0.25 mm** ruled-floor deficit and **0.62 mm** median deficit are why V1 requires an owner choice, not an automatic substitute.
3. **The shallow/dishless rims and 1.00 mm high W yoke remain toy cues.** They are explicitly disclosed/deferred [R scope/board]. Accepting those bounded shape compromises is preferable to an extra wheel rebuild, unsupported collar or new moving link in N14.

## D01–D10 coverage check

“Covered” means the ruling specifies the correction/evidence, **not that it has passed**.

| My finding | Ruling coverage | Plan disposition |
|---|---|---|
| D01 visible main extension | R1, D1/D2, owner/photo board | **COVERED**, subject to V1's distinct displacement readers |
| D02 per-gear chrome and travel | Separate W/B chrome bands, physical LINK_DZ cuts and travel selection | **COVERED**, short W is owner-only under V1 |
| D03 **4° board-label error** | D3 axle-centre vectors; S5 and acceptance board correct labels | **COVERED explicitly**; no geometry re-angle to fix the old labels |
| D04 reachable joint/attitude | D3 full sector/cock/pitch/α set, R2 centring, G-ATT | **COVERED**, V3 makes the negative control discriminating |
| D05 printable seating datum | Re-centred boss, backed round rod, separate pin clearance and dry seating face | **COVERED in design**; deposited rocking/contact remains a gate |
| D06 travel/guide/stand coupling | R1 floors/L, G-EXTEND re-read, +0.70 stand and full sweep | **COVERED**, V1 datum and V3 reader identity must settle before freeze |
| D07 owner-visible nose | Vertical straight slider, force/stance/P1F caps, F-N1 disclosure | **COVERED conditionally**; static fallback still visibly wrong |
| D08 **three stale kit members** | KIT-ID independently frozen S3 hashes; stale G1A/P0A/C1 controls individually | **COVERED explicitly**; old e58bb7d5 pack cannot be treated as run6 |
| D09 cost convention/reuse | D6 prep-inclusive XML/net counts; per-plate caps; hash carry | **COVERED**, unchanged print bytes do not certify changed assembly motion |
| D10 artefacts/occlusion | D5 masks, clip1/2000, unknown occluded hands, locked comparison | **COVERED**, V2 corrects the fit/held-out provenance |

## Bottom line

The ruling does **not** need more geometry, an extra colour, a new stand architecture or another panel round. Correct the drop datum/fallback status, camera provenance and non-discriminating/stale reader details once before S1. Then execute the restrained one-try plan, certify freely swinging mains and the **22-tyre** table stance, and publish only the finally selected bytes.
