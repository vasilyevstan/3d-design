# A380-800 (1:200) — Round N12 Shape Validation (`aircraft-shape-critic`)

- **Role:** Independent Aircraft Shape & Detail Critic (read-only on model)
- **Candidate audited:** N12 gear builder's dry display set (`R/n12/gear/dry/gear/AirbusA380.blend`, `views/n12/*.png`, `views/n12/boards.json`, `views/*.png`) plus P3 charcoal material-ID render (`R/n12/air/p3/pix/engine-ams-cand.png`). *(Final kit differs from dry set only by assigning charcoal AMS material to the P3 nacelle starter pin.)*
- **Rulings & baselines:** `S/N12-lead-ruling.md`, `S/N12-lead-amend1.md`, `S/N12-lead-amend2.md`, `S/N12-critic.md`, published N11 (`AirbusA380/AirbusA380.blend`, sha `0f02364e…`), `A380-AC.pdf` (pp. 34, 37, 87, 287), and the 5 sub-1% RMS PnP-solved Wikimedia A380 photos (`pnp_results_v3.json`).
- **Scale:** `1:200` (`5.000 mm = 1.000 m`; `0.200 m = 1.000 mm`). Sign convention: bogie tilt `+` = **front-low**, `−` = **rear-low**.

---

## 1. Status of Prior N12 Review Findings (`S01`–`S04`)

| ID | Finding (`S/N12-critic.md`) | Ruling | Status | Independent Dry-Blend / Visual Verification |
|---|---|---|---|---|
| **S01** | Inverted rear-low main bogies (`−11.3°/−11.2°` world at `14.88°`, `−6.4°/−6.3°` at `10°`) | **R2** (`W +7.0..+10.0°`, `B +0.5..+3.0°` world; body `W +17.5..+19.5°`, `B +11.0..+13.0°`) | **DONE** | Direct mesh Kabsch + axle-centroid audit on `AirbusA380.blend`: **`WR +7.839°` / `WL +7.850°`** world (`+17.698° / +17.709°` body); **`BR +2.110°` / `BL +2.140°`** world (`+11.969° / +11.999°` body). Visually matches real lift-off photos on `R2.6-1-photo-pairs.png`. |
| **S02** | Stand pitch `14.88°` caused `−5.47 mm` (`−1.09 m`) tail strike | **R1 / R5** (`9.70°–10.25°`, `G-TAILSTRIKE ≥ +2.00 mm`) | **DONE** | Direct Kabsch (`fore-white` Stand vs Table): pitch **`9.8590°`**, roll **`0.00000°`**, RMS `0.000005 mm`. Independent `G-TAILSTRIKE`: lowest tyre `BL` front `Z = 47.1662 mm`, lowest aft airframe `Z = 50.1679 mm` at world `X = 69.528 mm` → **`+3.0017 mm` (`+0.600 m`)** clear daylight (`+2.432 mm` worst-case at `10.25° / −0.5°`). Confirmed on `R2.6-2-runway-side.png`. |
| **S03** | Static MRW legs missing `2.33–2.88 mm` of airborne oleo extension | **R3** (Option A: static legs kept & disclosed in README) | **DEFERRED / DISCLOSED** | Table stance preserved (`22/22` tyres at `Z = 0.00000 ± 0.00001 mm`, `BF1 = 8.275 mm` vs MRW `8.30 mm`); airborne chrome remains static (`gland − tyre top` `0.67 / 0.93 / 0.07 mm`). Must remain disclosed per R3. |
| **S04** | Aft belly-fairing droop (`−0.43 to −0.93 mm`, max `−0.93 mm` at `X = 250 mm`) & `X = 240 mm` keel kink | **R6** (Explicitly out of scope for N12; queued next cycle) | **DEFERRED / DISCLOSED** | Unchanged (`fore-white` bit-for-bit identical to N11). Visible in the `R2.6-2` right-zoom (`X_world = 69.5 mm`) and `R2.6-3` lower aft keel. |

---

## 2. Independent Measurements vs Photo Set, Airbus AC & Published N11

### 2.1 Bogie Direction & Attitude at Matched PnP Cameras (`R2.6-1-photo-pairs.png`)
Camera registration verified directly via `boards.json`: model re-fit against `TO4_DAIMA` RMS **`12.76 px`** (vs critic `13.11 px`), `TO2_A6EOC` RMS **`25.12 px`** (vs critic `22.78 px`), and render-camera verification error **`≤ 0.0020 px`**.

| Reference / Model | Aircraft Pitch | WLG World (`L / R`) | BLG World (`L / R`) | 2D Hub-Line Angle in Photo Crop (`WL / WR / BL / BR`) | Assessment |
|---|---:|---:|---:|---|---|
| **TO4 `D-AIMA` (real lift-off, STR)** | `+9.91°` | `+11.07° / +10.40°` | `+1.81° / −0.71°` | `+11.82° / +10.84° / +0.62° / −2.41°` | Reference (airborne extended) |
| **N12 at `TO4` camera** | **`+9.859°`** | **`+7.85° / +7.84°`** | **`+2.14° / +2.11°`** | **`+7.92° / +7.77° / +1.02° / +0.99°`** | **PASS** — within `0.3°–3.2°` world (`0.4°–3.9°` 2D); reproduces WLG steep front-low vs BLG near-level split |
| **N12-RL (N11 gear at `9.86°`)** | `+9.859°` | `−6.26° / −6.28°` | `−6.22° / −6.13°` | `−9.42° / −9.20° / −9.27° / −9.05°` | **FAIL** — blatantly inverted (`17°–21°` WLG error, `7°–10°` BLG error) |
| **TO2 `A6-EOC` (real lift-off, LAX)** | `+11.13°` | `+7.30° / +5.86°` | `+0.22° / −0.87°` | `+6.20° / +4.71° / −1.29° / −2.42°` | Reference (airborne extended) |
| **N12 at `TO2` camera** | **`+9.859°`** | **`+7.85° / +7.84°`** | **`+2.14° / +2.11°`** | **`+5.43° / +5.43° / −0.64° / −0.65°`** | **PASS** — within `0.5°–3.0°` world (`0.7°–1.8°` 2D across all 4 trucks!) |
| **N12-RL (N11 gear at `9.86°`)** | `+9.859°` | `−6.26° / −6.28°` | `−6.22° / −6.13°` | `−9.64° / −9.58° / −9.57° / −9.43°` | **FAIL** — blatantly inverted (`14°–16°` WLG error, `7°–8°` BLG error) |

- **Axle vertical drop confirmed on Stand mesh:** `WL/WR` front tyres sit `Z = 49.498 / 49.499 mm`, rear tyres `50.659 / 50.658 mm` (front **`−1.160 mm`** lower); `BL/BR` front tyres sit `Z = 47.166 / 47.176 mm`, rear tyres `47.801 / 47.802 mm` (front **`−0.630 mm`** lower).
- **Clearance & toy-cue check (`bogie-closeup-N11-rear-low-vs-N12-front-low.png`, `N11-vs-N12-gear.png`):** BLG rear tyre top clears the aft belly fairing by **`1.349 mm`** (clean daylight gap, zero clipping). On the port ortho and `gear626` underside close-ups, the flipped internal stop shelf adds **zero** protruding stop tabs, **zero** pin heads, and **zero** widened leg–bogie gap; all N11 details (`G1v2` dished wheels, `G2` tapered thin wing doors, `M2` brake packs, torque links, BTAs) remain sharp and intact (`G-VIS 8/8 PASS`).

### 2.2 Take-Off Pose (`9.86°`), Stand `s4a` Silhouette & Owner-Camera View
- **Runway-line proof (`R2.6-2-runway-side.png`, `N11-vs-N12-side.png`):** Dropping pitch from `14.88°` to **`9.859°`** transforms N11's `−5.468 mm` tail strike into **`+3.002 mm`** (`+0.600 m` full size) runway clearance — matching Airbus FCTM lift-off (`~10°`) and Lufthansa `TO4_DAIMA` (`9.91°`). Visually, the aircraft shifts from an exaggerated tail-dragging climb to a composed, authoritative A380 rotation.
- **Stand `s4a` silhouette & heights (`stand-height-N11-vs-N12.png`, `views/stand-ams.png`, `stand-vs-table.png`):**
  - Base top `Z = 3.000 mm`, stand top `69.575 mm` (`−0.39 mm` vs N11 `s3c` `69.96 mm`), belly datum at peg `55.14 mm` above base top (R5 target `54.5–56.5 mm`), lowest hung tyre **`44.166 mm`** above base top (R5 `≥ 40.5 mm`, **`+1.74 mm` higher** than N11 `s3c`'s `42.43 mm`!).
  - Visually, `s4a` preserves the clean, slim white swan-neck S curve of `s3c` with zero neck kink, zero blocky collar at the re-lofted `10°` head, and a balanced oval base footprint.
- **Owner's exact camera (`R2.6-3-owner-camera.png`, RMS `5.32 px` to `owner-N12.png`):** At the owner's own framing, N12 fixes every visual alarm from `owner-N12.png`: the aft fuselage and tailplane lift cleanly above the bottom edge instead of grazing it, the WLG tilts visibly nose-down while the BLG hangs nearly level, and the stand remains discreet under the mid-belly.

### 2.3 Proportions vs Airbus AC & Mathematical Zero-Regression Check vs N11
- **AC p. 37 MRW proportions (`R2.6-4-proportions.png`, independently verified on `Table` scene):**
  - Overall length: **`363.650 mm`** vs `363.65 mm` (`0.000 mm`).
  - Wingspan: **`398.750 mm`** vs `398.75 mm` (`0.000 mm`).
  - Fin top (`VT`): **`120.859 mm`** vs `120.85 mm` (`+0.009 mm`).
  - Belly-fairing low point (`BF1`, `X = 160..180`): **`8.275 mm`** vs `8.30 mm` (`−0.025 mm`).
  - Inboard / outboard nacelle low points (`N1 / N2`): **`5.009 / 9.259 mm`** vs `5.25 / 9.50 mm` (`−0.241 / −0.241 mm`).
  - Table 22-tyre stance (`stand-vs-table.png`): all 10 tyre meshes sit at **`Z_min = 0.00000 ± 0.00001 mm`**, pitch `0.000°`, roll `0.000°`.
- **Full mesh diff (`AirbusA380.blend` Table scene, N11 vs N12-dry):** **`49 / 57` meshes are bit-for-bit vertex-identical (`0.0000 mm`)** — including the entire fuselage, wings, engines, N11 tail details (`T1, T3, T5, T6, T7, M5`, confirmed visually on `views/tail-ams.png`), legs, doors, brakes, and wheels. Only the 8 alloy bogie-beam halves (`{WL,WR,BL,BR}-bogie-{A,B}-alloy`) changed, with **`0.000 mm` identical outer bounding boxes** (`WL/WR X 161.325..175.402, Z 0.750..6.250`; `BL/BR X 173.455..194.555, Z 0.810..6.250`). **Zero regressions vs N11.**

---

## 3. Persuasiveness of the Owner Boards & One Board-Caption Fix

### 3.1 Will `R2.6-1`–`R2.6-4` Persuade an Owner Who Earlier Asked for Rear-Low?
**YES — decisively.** `R2.6-1-photo-pairs.png` is the strongest visual rebuttal possible:
1. Showing two independent real A380 lift-off photos (`TO4_DAIMA` at `9.91°` and `TO2_A6EOC` at `11.13°`) side-by-side with **N12** and **N12-RL** at the *exact same solved perspective camera and crop* removes all hand-waving. Even without reading a single degree number, the eye immediately sees that `N12-RL` (`−9.1° to −9.6°`) tips every truck backwards compared to the real planes, while **N12** matches the unmistakable A380 signature (WLG tilted front-low, BLG nearly horizontal).
2. `R2.6-2-runway-side.png` (red `−5.47 mm` strike vs green `+3.00 mm` clearance with 20× low-point zooms) and `R2.6-3-owner-camera.png` (the owner's own photo angle) directly close the owner's second complaint (*"at landing and takeoff the plane will hit the ground with the tail"*).

### 3.2 Minor Caption Fix Recommended on `R2.6-4-proportions.png` (Non-Blocking)
In `R2.6-4-proportions.png`, the bottom 3 rows under the header **`static-leg chrome: gland - tyre top`** place the model's `gland − tyre top` clearance (`WLG 0.67`, `BLG 0.93`, **`NLG 0.07 mm`**) in the same row as the airborne photos' **total exposed chrome piston length (`gland to fork/yoke`)** (`3.47 / 3.76 / 4.25 mm`) and the static full-size **total exposed chrome piston** estimate (`0.9..1.1 / 1.0..1.25 / 1.4..1.5 mm`). While both sets of values came from `S/N12-critic.md` §2, putting them under a single `gland - tyre top` row label invites an owner to misread N12's NLG chrome as `0.07 mm` vs `1.4–1.5 mm` static (`4.25 mm` airborne), whereas N12's actual exposed NLG silver piston below the white collar (`Z = 6.423 mm`) is **`2.41 mm`** (and WLG/BLG bare silver piston between gland and yoke is `~2.17 / 2.43 mm`, `4.17 / 4.43 mm` gland-to-pivot).
- **Simple 1-line fix:** Split the column header or add one clarifying footnote line (`"Model = gland − tyre top (0.67 / 0.93 / 0.07 mm; exposed silver piston below gland ≈ 2.2 / 2.4 / 2.41 mm); airborne photos & static est. = total exposed chrome piston (gland to fork/yoke)"`).

---

## 4. R4 / Defender D08 Judgement on P3 Nacelle Starter

- **Visual check (`views/engine-ams.png` dry white vs `R/n12/air/p3/pix/engine-ams-cand.png` unlit charcoal):** Recolouring the `Ø1.455 × 2.600 mm` starter pin from white to charcoal eliminates **`1155 → 0`** stark white pixels inside the dark fan intake (`G-START` PASS), removing the bright white toy-plug eyesore at display distance (`stand-ams`).
- **Answer to Defender D08 (`N12-lead-ruling.md` R4 & Amend 1 A1.1):** Because the pin is a **flat-ended cylinder (`Ø1.455 mm`, protruding `0.109 mm` ahead of the lip)** rather than a tapered cone, even in charcoal it will still read at close-up (`engine-ams`) as a **short cylindrical print-support dowel/stem**, not a conical spinner tip.
- **Ruling call (per R4):** **Ship charcoal P3 AND keep the mandatory R4 README disclosure** (`"Ø1.455 × 2.600 mm charcoal print-support stem at the spinner tip; may be snipped flush (optional)"`, correcting the stale `"Ø1.71, 6.5–7.3 proud"` text).
- **Final-pack check (already required by Amend 2 A2.4 #3):** Because the dry blend still renders white P3 (`views/engine-ams.png`), the final packed `AirbusA380.blend` must bind charcoal P3 on its own `kit-match` hash and include the **lit matched `engine-ams` N11-vs-N12 crop** specified in R4.

---

## 5. Three Largest Remaining Differences vs the Real A380-800 (for README Disclosure)

1. **Static MRW landing-gear legs in airborne Stand pose (`S03` — `−2.33 to −2.88 mm` airborne chrome deficit):** Per **R3**, all 5 legs remain at heavy-MRW static length so the same gear prints and stands level on all 22 tyres on a table (`gland − tyre top` `0.67 / 0.93 / 0.07 mm`; real airborne oleos extend `+2.66 WLG / +2.33 BLG / +2.88 NLG mm` per `A380-AC.pdf` p. 87, showing `3.47 / 3.76 / 4.25 mm` total chrome). Model tail-strike angle (`11.7°`) matches Airbus's compressed limit (`11.5°`) rather than extended (`13.5°`).
2. **Aft belly-fairing droop & `X = 240 mm` keel kink (`S04` — `−0.43 to −0.93 mm`, max `−0.93 mm` at `X = 250 mm`):** Per **R6**, unchanged in N12 (queued as next-cycle #1). Visible as a slight downward belly knee ahead of the aft upsweep in `R2.6-2` right-zoom and `R2.6-3`.
3. **Engine intake print-support stem & print-clearance gear track (`R4` & `A380-AC.pdf` p. 287):** Each GP7270 intake carries a `Ø1.455 × 2.600 mm` flat-ended charcoal print-support stem (`0.109 mm` ahead of the lip, optional flush snip per R4) instead of a pointed spinner; main-gear track is widened `+1.00 mm` WLG / `+1.20 mm` BLG (`+0.50–0.60 mm`/side) for wheel/leg print clearance, and `N1/N2` nacelles sit `−0.241 mm` below MRW (`−1.49 / −2.09 mm` vs 300 t ramp clearance).

---

## 6. Verdict

**VERDICT: ACCEPT (shape & geometry — 0 geometry blockers; `ACCEPT WITH FIXES` strictly on two non-geometry final-pack close-outs):**

1. **Mandatory final-pack close-out (already in A2.4 #3 & R4):** Rebuild the final `AirbusA380.blend` with **charcoal P3**, render the lit matched `engine-ams` N11-vs-N12 crop, and include the **R4** dowel/optional-flush-snip disclosure (D08 judged **"dowel, not spinner tip — ship charcoal + disclose"**).
2. **Recommended board polish (non-blocking, 2 min):** Clarify the bottom-row label/footnote on `R2.6-4-proportions.png` so `gland − tyre top` (`0.67 / 0.93 / 0.07 mm`) is not misread against total airborne chrome piston length (`3.47 / 3.76 / 4.25 mm`).
