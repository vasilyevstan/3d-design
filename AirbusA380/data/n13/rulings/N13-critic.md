# Round N13 — Shape & Likeness Review (Shape Critic)

- **Baseline audited:** Published N12 (`AirbusA380.blend`, sha `cee0dadfc28e0498...`, Stand scene at pitch `+9.859°`, Table scene at `0°`).
- **Owner input:** `S13/owner-N13.png` (`1517 × 345 px`, low port-side Blender viewport of `cee0dadf` Stand pose) — *"I do not see any changes in the new model"*.
- **Evidence folder (overlays & audits):** `R13/critic/` (`/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13/critic/`):
  - `overlay_TO4_DAIMA_main_zoom.png`, `overlay_TO4_DAIMA_nlg_zoom.png` (1:1 matched PnP overlays, `D-AIMA` lift-off)
  - `overlay_TO2_A6EOC_main_zoom.png`, `overlay_TO2_A6EOC_nlg_zoom.png` (1:1 matched PnP overlays, `A6-EOC` lift-off)
  - `grid_TO3_A6EDC_main.png`, `grid_TO3_A6EDC_nlg.png` (pixel-gridded crops, `A6-EDC` lift-off at ZRH)
  - `grid_APP2_EKSFO_main.png`, `grid_APP2_EKSFO_nlg.png` (pure beam-side level crops, Emirates flare at SFO)
  - `grid_APP1_A6EDA_all.png` (beam-side approach, `A6-EDA`)
  - `board_owner_N13_reg_and_ext_sim.png` (4-row matched camera verification & simulated N13 airborne-extension before/after at `owner-N13.png`)
  - `owner_n13_cam.json`, `n12_landmarks_and_cues.json`, `n13_cues_and_strokes.json`
- **Scale:** `1:200` (`5.000 mm` per real metre; main tyre Ø `1.400 m = 7.000 mm`, nose tyre Ø `1.270 m = 6.350 mm`).

---

## 1. Executive Summary & Answer to the Owner

**The owner's eye is right.** N12 fixed the *direction* of the main-gear bogies (`front-low`, matching real A380 take-off geometry), **but kept all five landing gear legs at static MRW ground-compressed length (`Table` height)** in the airborne Stand pose.

1. **Across all 5 sharp airborne A380 photographs (`TO2 A6-EOC`, `TO4 D-AIMA`, `TO3 A6-EDC`, `APP2 EK-SFO`, `APP1 A6-EDA`) and Airbus `A380-AC.pdf` p. 87**, the real airborne A380's five oleos hang **`+2.64 to +3.41 mm` lower** (`+0.53 to +0.68 m` full scale) than N12, revealing **`3.0–4.1 mm` of bare chrome piston** vs N12's **`1.67–1.93 mm`** (main) and **`0.07 mm` gland-to-tyre gap** (nose).
2. **At the owner's exact viewport camera (`owner-N13.png`, solved at `5.0 px/mm` at the main gear):**
   - N12's BLG rear tyre sits only **`1.33 mm` (`6.7 px`)** below the belly fairing; its white upper cylinder gland sits only `0.36 mm` below the belly keel centerline (effectively hidden inside the belly). Because the wheels stay jammed against the belly, tilting the bogies in N12 shifted wheel vertical positions by only `±1.5–4 px` — visually drowned out by the dark shadow under the fuselage.
   - **Extending the airborne Stand legs (`WLG +2.75 mm`, `BLG +2.55–2.65 mm`, `NLG +2.90 mm`) drops the trucks `+12.5 to +14.1 px` (`~40%` of a full tyre diameter!)**, **triples** the BLG-to-belly daylight gap (`6.7 px → 19–20 px`), doubles the visible chrome slider, and makes the front-low bogie tilt unmistakable at a single glance (`board_owner_N13_reg_and_ext_sim.png` Row 3 vs Row 4).
   - **FCTM Tail-Strike Cross-Check:** On N12's static legs (`Z_ground = 0`), geometric BLG-rear-axle tail-strike occurs at **`12.12°`** (matching A380 FCTM `11.5°` compressed). At **`+2.70 mm` BLG extension**, tail-strike rises to **`13.47°`** — matching Airbus FCTM's **`13.5°` extended oleo limit to `0.03°`**!
3. **Viewport Glitch Cue Found in `owner-N13.png`:** In `cee0dadf`, five multi-material AMS mesh pairs share **coplanar (`0.000 mm`) overlapping faces** (`75.2%` of `fore-charcoal`, `59.5%` of `aft-red`, `26.8%` of `GP7270-OutL-3`), causing severe depth-buffer z-fighting streaks across `"MERIDIAN"`, the engine intake lips, the red fin LE, and `"380"` when the owner opens the `.blend` in Blender's viewport (`owner-N13.png`).

---

## 2. Published N12 (`cee0dadf`) Baseline Measurements (Body Frame, `1:200` mm)

Measured directly on `AirbusA380.blend` (`Table` scene body frame, `Z_ground = 0.000 mm`):

| Gear Unit | `X_axle / pivot` | `Y_center` | Local Datum Above Gear (`Z`) | Belly CL (`Z`) | Upper White Gland Bottom (`Z`) | Bare Chrome Slider Length | Gland − Tyre Top | Axle Drop Below Local Datum | Axle Drop Below Belly CL |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **NLG** | `24.70` | `0.00` | Nose belly `12.491` (`N-doors` `10.00`) | `12.491` | `6.423` | `2.42` (to fork `4.00`) | **`0.073`** | **`9.316`** | **`9.316`** |
| **WLG** | `167.875` | `±31.64` | Wing underside `16.997` | `8.302` | `7.674` | **`1.67`** (`6.00..7.674`) | **`0.674`** | **`13.497`** | **`4.802`** |
| **BLG** | `184.255` | `±13.76` | Local belly `9.831` (`r4` `9.513`) | `8.290` | `7.927` | **`1.93`** (`6.00..7.927`) | **`0.927`** | **`6.331`** | **`4.790`** |

- **Stand-pose (`+9.859°`) clearance audit on `cee0dadf`:**
  - `BL-bogie-B-charcoal` (port BLG rear tyre) minimum 3D clearance to `fore-white` belly skin = **`1.327 mm`**.
  - Lowest hung tyre (`BL-bogie-*`, world `Z_min = 47.166 mm`) above `stand-s4a` base top (`Z = 3.000 mm`) = **`44.166 mm`** (R5 minimum is `40.5 mm` → **`3.67 mm` headroom**).
  - Closest tyre to `stand-s4a` swan neck (`BL-bogie-B-charcoal`) = **`4.624 mm`**; dropping BLG by `+2.5` to `+3.0 mm` along body `−Z` actually **increases** neck clearance to **`5.110 mm`** while keeping lowest tyre at **`41.70 mm`** (`+2.5 mm` drop) or **`41.21 mm`** (`+3.0 mm` drop) — **zero stand modification needed**.

---

## 3. Matched-Camera Photo Measurements vs N12 (`cee0dadf`)

### 3.1 Registration Verification
Before attributing any difference to the model, registration was verified on the 1:1 matched PnP renders from N12 (`pnp-TO4_DAIMA-n12-ams.png`, `pnp-TO2_A6EOC-n12-ams.png`):
- **`TO4_DAIMA` (`overlay_TO4_DAIMA_main_zoom.png`, `overlay_TO4_DAIMA_nlg_zoom.png`):** Fuselage belly keel, nose underside, engine cowlings, and wing root match to **`1–4 px` (`0.14–0.54 mm`)** at `7.43–7.56 px/mm`. All four real main bogies and the NLG hang completely below N12's magenta silhouette.
- **`TO2_A6EOC` (`overlay_TO2_A6EOC_main_zoom.png`, `overlay_TO2_A6EOC_nlg_zoom.png`):** Nose belly and NLG bay doors match within **`2 px` (`0.15 mm`)** at `12.91 px/mm`; belly centerline above port BLG matches within **`3 px` (`0.22 mm`)** at `13.71 px/mm`. (Port WLG in N12's `pnp-TO2` render shows minor camera-roll divergence vs starboard WLG, so `TO2` WLG drop is also verified directly from local wing/belly pixels.)
- **`APP2_EKSFO` (`grid_APP2_EKSFO_main.png`, `grid_APP2_EKSFO_nlg.png`):** Pure level beam-side shot (`3.14°` nose-up flare; NLG tyre scale `8.189 px/mm` vs main tyre scale `8.214 px/mm`, **`0.3%` agreement** — essentially orthographic in vertical drop).
- **`TO3_A6EDC` (`grid_TO3_A6EDC_main.png`, `grid_TO3_A6EDC_nlg.png`) & `APP1_A6EDA` (`grid_APP1_A6EDA_all.png`):** Sharp upward-looking oblique/side views (`13.36–14.96 px/mm` and `3.43–3.47 px/mm`). Because upward elevation foreshortens vertical drop, any drop measured directly along the leg here is a **lower bound** on true body-Z extension.

### 3.2 Per-Gear Measurements Across 5 Airborne Photos + `A380-AC.pdf` p. 87 vs N12 (`mm` at `1:200`)

#### A. Nose Landing Gear (NLG — tyre Ø `6.35 mm`)

| Source / View | Scale (`px/mm`) | Belly → Axle Drop (`mm`) | N12 Drop (`mm`) | **Drop Deficit (`mm`)** | Bare Chrome / Gland→Fork (`mm`) | Gland − Tyre Top (`mm`) | Notes / Registration |
|---|---:|---:|---:|---:|---:|---:|---|
| **Airbus `A380-AC.pdf` p. 87** (max jacked − MRW `575 mm`) | — | `12.20` | `9.32` | **`+2.88`** | `~4.0` | `~2.3` | Manufacturer oleo stroke |
| **`TO2_A6EOC`** (`overlay_TO2_A6EOC_nlg_zoom.png`, lift-off) | `12.91` | `12.63` (`163 px`) | `9.32` | **`+3.41`** (`+44 px` direct overlay!) | `4.18` (`54 px`) | `2.32` (`30 px`) | Belly/door reg `≤ 2 px` |
| **`TO4_DAIMA`** (`overlay_TO4_DAIMA_nlg_zoom.png`, lift-off) | `7.56` | `9.39` (oblique, `71 px`) | `6.75` (`51 px`) | **`+2.64`** (`+20 px` direct overlay!) | `3.57` (`27 px`) | `2.91` (`22 px`) | Nose keel reg `≤ 1 px` |
| **`TO3_A6EDC`** (`grid_TO3_A6EDC_nlg.png`, lift-off ZRH) | `14.96` | `11.03` (up-angle LB) | `9.32` | **`≥ +1.71`** (upper leg `6.08` = N12 `6.07`!) | `3.34` (`50 px`, gland→fork) | `1.67` (`25 px`) | Sharpest chrome close-up |
| **`APP2_EKSFO`** (`grid_APP2_EKSFO_nlg.png`, level flare) | `8.19` | `12.58` (`103 px`) | `9.32` | **`+3.26`** | `~3.8–4.0` | `~2.8–3.3` | Level side, `0.3%` scale match |
| **`APP1_A6EDA`** (`grid_APP1_A6EDA_all.png`, approach) | `3.47` | `13.56` (`47 px`) | `9.32` | **`+3.0–3.5`** | `3.75` (`13 px` to tyre top) | `3.75` | Clean level nose side |
| **N12 (`cee0dadf`)** | — | **`9.32`** | — | **Baseline** | **`2.42`** (to fork) | **`0.07`** | Gland touches tyre top |

> **NLG Consensus:** Real airborne NLG axle hangs **`+2.85 to +3.30 mm`** below N12 (upper cylinder belly-to-gland matches `TO3_A6EDC` to `0.01 mm`: `6.07 vs 6.08 mm` — 100% of the deficit is missing **lower chrome slider extension**). Recommended N13 airborne NLG extension: **`+2.88 mm`** (exact `A380-AC.pdf` p. 87 stroke; moves gland−tyre gap from `0.07 mm` to `2.95 mm` and exposed chrome to `~3.9–4.1 mm`).

#### B. Wing Landing Gear (WLG — 4-wheel, tyre Ø `7.00 mm`)

| Source / View | Scale (`px/mm`) | Drop Below Belly CL / Wing (`mm`) | N12 (`mm`) | **Drop Deficit (`mm`)** | Bare Chrome Slider (`mm`) | Bogie Tilt (World / Body) | Notes / Registration |
|---|---:|---:|---:|---:|---:|---:|---|
| **Airbus `A380-AC.pdf` p. 87** (max jacked − MRW `532 mm`) | — | `7.46` (CL) / `16.16` (wing) | `4.80` / `13.50` | **`+2.66`** | `~3.8–4.0` | `+8.5°` W / `+18°`? (see photos) | Manufacturer stroke |
| **`TO4_DAIMA`** (`overlay_TO4_DAIMA_main_zoom.png`, lift-off) | `7.43` | Direct 1:1 overlay: port `+24 px`, stbd `+21 px` | Baseline | **`+2.83` stbd / `+3.23` port** | `3.63` (`27 px`) | Front-low `+8–10°` W | Airframe reg `≤ 4 px` |
| **`TO3_A6EDC`** (`grid_TO3_A6EDC_main.png`, lift-off ZRH) | `13.36–13.79` | `16.69` below wing (port, `223 px`) | `13.50` | **`+3.19`** (port) / **`+2.86`** (stbd gland→pivot) | **`3.89` port / `3.19–4.06` stbd** | Front-low (clear sky bg) | Leg door ends at gland `y=2040`, full chrome below |
| **`APP2_EKSFO`** (`grid_APP2_EKSFO_main.png`, level flare) | `8.21` | `7.49` below belly CL (`61.5 px`) | `4.80` | **`+2.69`** | **`3.29`** (`27 px`) | `+13.0°` W (`+9.9°` body) | Pure level side (`0.03 mm` of AC!) |
| **`APP1_A6EDA`** (`grid_APP1_A6EDA_all.png`, approach) | `3.43` | Unobstructed drop below leg door | Baseline | **`+2.8–3.2`** | **`3.79`** (`13 px`) | `+12.7°` W (front-low) | White leg door stops above full chrome |
| **N12 (`cee0dadf`)** | — | **`4.80` (CL) / `13.50` (wing)** | — | **Baseline** | **`1.67`** | `+7.85°` W (`+17.7°` body) | Gland `0.67 mm` above tyre top |

> **WLG Consensus:** Real airborne WLG hangs **`+2.66 to +3.20 mm`** lower than N12 (mean of AC `2.66`, level `APP2` `2.69`, `TO4` stbd `2.83` / port `3.23`, `TO3` `2.86–3.19` = **`+2.85 mm`**). Recommended N13 airborne WLG extension: **`+2.75 mm`** (within `0.09 mm` of `AC p. 87` and `0.06 mm` of `APP2_EKSFO`; gives `~3.8–4.0 mm` bare chrome cleanly below the white `G2` leg door!).

#### C. Body Landing Gear (BLG — 6-wheel, tyre Ø `7.00 mm`)

| Source / View | Scale (`px/mm`) | Drop Below Belly CL / Local (`mm`) | N12 (`mm`) | **Drop Deficit (`mm`)** | Bare Chrome Slider (`mm`) | Belly-to-Tyre Daylight (`mm`) | Bogie Tilt |
|---|---:|---:|---:|---:|---:|---:|---|
| **Airbus `A380-AC.pdf` p. 87** (max jacked − MRW `466 mm`) | — | `7.12` (CL) / `8.66` (local) | `4.79` / `6.33` | **`+2.33`** | `~3.6` | `3.62` (at `0°`) | Front-low `+2°` W |
| **`TO4_DAIMA`** (`overlay_TO4_DAIMA_main_zoom.png`, lift-off) | `7.43` | Direct 1:1 overlay: port `+20 px`, stbd `+21 px` | Baseline | **`+2.69` port / `+2.83` stbd** | `3.36` (`25 px`) | `~3.9` | Front-low `+2–3°` W |
| **`TO2_A6EOC`** (`overlay_TO2_A6EOC_main_zoom.png`, lift-off) | `13.71` | Direct 1:1 overlay port BLG `+40..44 px` | Baseline | **`+2.92 to +3.21`** | `3.50` (`48 px`) | `~4.1` | Front-low `+2°` W |
| **`TO3_A6EDC`** (`grid_TO3_A6EDC_main.png`, lift-off ZRH) | `14.00` | `10.00` below local belly (`140 px`) | `6.33` | **`+3.67`** (incl. camera persp.) | **`3.36`** (`47 px`) | Wide daylight | Front-low |
| **`APP2_EKSFO`** (`grid_APP2_EKSFO_main.png`, level flare) | `8.21` | `7.91` below belly CL (`65 px`) | `4.79` | **`+3.12`** | **`3.04`** (`25 px`, stbd) | **`4.38`** (`36 px`!) | Near-level / `+1.5°` W |
| **FCTM Tail-Strike (`13.5°` ext vs `11.5°` comp)** | — | `13.47°` at `+2.70 mm` (`13.30°` at `+2.33`) | `12.12°` | **`+2.70`** (exact FCTM match!) | — | `4.0` | — |
| **N12 (`cee0dadf`)** | — | **`4.79` (CL) / `6.33` (local)** | — | **Baseline** | **`1.93`** | **`1.33`** (3D min at `9.86°`!) | `+2.14°` W (`+12.0°` body) |

> **BLG Consensus:** **Critical observation!** Every single airborne photograph (`TO4` `+2.69–2.83`, `TO2` `+2.92–3.21`, `APP2` `+3.12`) AND the FCTM extended tail-strike limit (`13.47°` at `+2.70 mm`) shows the airborne BLG hangs **`+2.65 to +3.00 mm`** below N12 — **noticeably more than the bare `2.33 mm` `AC p. 87` difference** (`+0.35 to +0.75 mm` extra!). Why? Because on N12, `BL-leg-upper-white` gland (`Z = 7.927`) sits **`0.25 mm` higher** than `WL-leg-upper-white` (`7.674`) and **barely exits the belly keel (`0.36 mm` below CL vs `~1.7 mm` in `APP2_EKSFO`)**, so N12's BLG upper cylinder was mounted ~`0.3–0.4 mm` too deep inside the belly bay!
> - **Recommended N13 BLG extension:** **`+2.65 mm`** total drop below N12 (e.g., `+0.32 mm` lower upper-cylinder gland exposure + `+2.33 mm` chrome piston stroke = exact `AC` stroke AND exact photo/FCTM drop!). That moves BLG rear-tyre-to-belly clearance from **`1.33 mm` → `3.95 mm`** and gives **`3.7–4.0 mm`** visible chrome + visible white gland below the belly.

### 3.3 Bogie Tilt & Display Pitch Check
- **Bogie tilt (N12):** `WLG +7.85°` world / `+17.7°` body (front-low) and `BLG +2.14°` world / `+12.0°` body (front-low) **match `TO4_DAIMA`, `TO2_A6EOC`, and `APP2_EKSFO` within `~1–2°`**. Do **NOT** revert to rear-low; once the legs extend `~2.7 mm` into open daylight (`board_owner_N13_reg_and_ext_sim.png` Row 4), the front-low hang reads immediately as a real Airbus A380 taking off.
- **Stand pitch (`9.859°`):** Matches Airbus FCTM lift-off (`~10°`) within `0.14°`. Keeping `+9.86°` (or nudging to `+10.0°` only if stand is rebuilt) preserves existing `stand-s4a` fit and `41.5 mm` tyre-above-base clearance (`> 40.5 mm` R5 gate).
- **Table stance constraint (CRITICAL):** Do **NOT** make one compromise mid-length leg for both Stand and Table! A half-measure (`+1.2 mm`) ruins both poses (still looks stubby in flight, looks like awkward stilts on the table). Either supply **two snap-fit lower-leg / oleo sets** (short MRW static set for Table + extended airborne set for Stand — or clean interchangeable spacer/extended lower chrome slider, zero extra build-plate penalty) OR a print-safe telescoping pin/slider if Challenger confirms tolerances. From a **shape** standpoint, Stand MUST show **`+2.75 WLG / +2.65 BLG / +2.88 NLG`** and Table MUST stay at **`0.0 mm` MRW static** (`12.12°` static geometry).

---

## 4. Re-Solved `owner-N13.png` Camera & Visibility Proof

### 4.1 Solved Camera (`R13/critic/owner_n13_cam.json`)
Solved by PnP/Levenberg-Marquardt directly against `cee0dadf` Stand-scene 3D landmarks (`1517 × 345 px`):
- **Location (`mm`, Stand world):** `C = [30.00, −434.72, 51.49]` (distance `~435 mm` off port beam, nearly level with the main gear at `Z ≈ 51.5 mm`, slightly aft of WLG/BLG looking forward-inboard).
- **Optics:** `f = 2050.6 px` (`48.66 mm` equivalent on 36 mm horizontal sensor), `shift_x = +0.0256`, `shift_y = −0.0387`.
- **Registration verification (`board_owner_N13_reg_and_ext_sim.png` Row 2):**
  - Core airframe + gear residuals (`12` landmarks): **RMS `5.40 px`**; on the **target gear/belly/tail zone** (`wl_front_hub`, `wl_rear_hub`, `bl_front/mid/rear_hubs`, `apu_tip`, `stabL_tip`, `fence_le`): **`0.5–3.0 px`** (`0.1–0.6 mm`)!
  - Local pixel scale at gear: **WLG = `5.17 px/mm`** (`+5.11 px` vertical drop per `+1.0 mm` body-Z extension); **BLG = `4.96 px/mm`** (`+4.89 px` vertical drop per `+1.0 mm` body-Z extension).

### 4.2 Exact Visible Delta at `owner-N13.png` (`board_owner_N13_reg_and_ext_sim.png` Row 3 vs Row 4)

| Feature at `owner-N13.png` Camera | N12 (`cee0dadf`) | Proposed N13 (`+2.75 W / +2.65 B`) | **Visible Change** |
|---|---:|---:|---|
| **WLG hub vertical drop** | `y = 307 px` | `y = 321 px` | **`+14.1 px` down (`+2.75 mm` = `39%` of tyre Ø!)** |
| **BLG hub vertical drop** | `y = 313 px` | `y = 326 px` | **`+13.0 px` down (`+2.65 mm` = `37%` of tyre Ø!)** |
| **BLG rear-tyre → belly daylight gap** | **`6.7 px` (`1.33 mm`)** | **`19.7 px` (`3.95 mm`)** | **`+13.0 px` (`3.0×` larger daylight gap!)** |
| **WLG visible bare chrome below door** | **`8.6 px` (`1.67 mm`)** | **`22.8 px` (`4.42 mm` / `3.9` w/ collar)** | **`+11–14 px` (`2.3–2.6×` longer gleaming piston!)** |
| **BLG visible white gland + chrome** | **`9.6 px` (`1.93 mm`, gland hidden)** | **`22.6 px` (`4.58 mm`, white gland clear)** | **`+13 px` (`2.4×` longer strut column!)** |
| **Coplanar viewport z-fighting pixels** | Severe streaks on `"MERIDIAN"`, fin LE, `"380"`, cowls | **`0` coplanar faces** | **100% clean viewport skin** |

### 4.3 Proposed Gate: `G-OWNER-VIS` (Visible Airborne Extension at Owner Camera)
- **Check:** Render `AirbusA380.blend` (`Stand` scene) from `owner_n13_cam.json` (`1517 × 345 px`) and measure directly on the rendered pixels + 3D Stand geometry:
  1. `BLG_belly_gap_3D ≥ 3.60 mm` (and rendered vertical daylight gap above port BLG rear tyre at `owner_n13_cam` `≥ 17 px`).
  2. `WLG_chrome_exposed_mm ≥ 3.30 mm` (`≥ 17 px` below white leg door) and `BLG_chrome_exposed_mm ≥ 3.10 mm` (`≥ 15 px`).
  3. `WLG_drop_vs_Table_mm ∈ [2.55, 2.95]`, `BLG_drop_vs_Table_mm ∈ [2.45, 2.85]`, `NLG_drop_vs_Table_mm ∈ [2.70, 3.10]`.
  4. `Table` scene legs remain at `0.00 ± 0.05 mm` static MRW drop (all 22 tyres flat on `Z = 0`).
  5. `Stand` lowest tyre above base top `≥ 40.5 mm` and BLG-to-stand-neck 3D clearance `≥ 4.0 mm`.
- **Negative control (MANDATORY):** Run `G-OWNER-VIS` on published N12 (`cee0dadf`) — **MUST FAIL** on clauses 1 (`1.33 mm / 6.7 px`), 2 (`1.67 / 1.93 mm`), and 3 (`0.00 mm` drop). Also test a half-baked `+1.2 mm` stroke — **MUST FAIL** clauses 1 (`2.53 mm < 3.60`) and 3.

---

## 5. Complete Toy-Cue & Shape-Defect Catalogue Visible in `owner-N13.png`

Every visual cue visible in `S13/owner-N13.png` is measured on `cee0dadf` (`1:200` mm), checked for `0.4 mm` nozzle printability (`≥ 0.45 mm` walls/rods, `≥ 0.30 mm` engraving), and assigned a priority by visible likeness gain at `owner-N13.png`:

| ID | Priority | Where (`owner-N13.png` coords) | Reference vs N12 (`cee0dadf`) in `mm` | Why It Reads Wrong / Toy-Like | Print-Safe Fix & Exact Numbers | Gate + Negative Control |
|---|---|---|---|---|---|---|
| **S13-01** | **P0 (Blocker)** | Main gear (`x=330..530, y=260..340`) & NLG | Real airborne drop `+2.88 N / +2.75 W / +2.65 B mm` vs N12 **`0.00 mm`** (static MRW). BLG belly gap `3.9–4.4 mm` real vs **`1.33 mm`** N12; bare chrome `3.2–4.1 mm` vs **`1.67–1.93 mm`** N12. | Wheels look glued into the belly; front-low tilt is visually swallowed; plane looks like a static shelf model stuck on a peg. | Extend airborne Stand legs (`+2.88 NLG / +2.75 WLG / +2.65 BLG`), keeping Table legs at static MRW (`0.00 mm`). Printable: chrome rod Ø `≥ 1.50 mm` (`3.3×` nozzle min) in `AMS3 alloy`. | `G-OWNER-VIS` (§4.3); neg-ctrl: N12 (`0.00 mm`) FAILS. |
| **S13-02** | **P0 (Blocker — Display Blend)** | `"MERIDIAN"` (`x=130..310`), cowls (`x=40..420`), fin LE & `"380"` (`x=950..1350`) | **Coplanar (`0.000 mm`) overlapping faces** between AMS colour shells in `AirbusA380.blend`: `fore-charcoal` **`75.2%`** (`69,519` faces, med `7.7 nm`), `aft-red` **`59.5%`** (`15,790` faces, med `7.7 nm`), `aft-charcoal` **`62.8%`**, `GP7270-OutL-3` **`26.8%`** (`12,265` faces, med `11 nm`), `GP7270-InL-3` **`17.8%`**. | In Blender's Solid/Material Preview viewport (`owner-N13.png`), exact coplanar faces violently z-fight, producing torn/scratched decal streaks across the entire aircraft! | In display `.blend` generation (or clean boolean surface-split on colour patches, zero print-mesh change), either cleanly split non-overlapping outer skin faces OR apply a display-only `+0.015 mm` outward offset to secondary colour shells (`aft-red`, `*-charcoal`, intake lip rings) and set viewport `clip_start = 1.0 mm`. **100% print-neutral** (does not alter `.3mf` STLs). | `G-NO-ZFIGHT`: 0% of secondary outer-skin faces within `< 0.005 mm` of white shell on visible display surfaces; neg-ctrl: `cee0dadf` (`75.2%` / `59.5%`) FAILS. |
| **S13-03** | **P1 (High)** | Wingtip fence (`x=900..1055, y=10..95`) | Real A380 wingtip fence: height `2.25 m = 11.25 mm`, thickness `~0.15 m = 0.75 mm`, **flush swept TE** (no rear tab). N12: height `11.46 mm` (good), root `dY = 3.00 mm` (`4×` real!), tip `1.06 mm`, AND a **blocky square aft tab (`~3.5–4.0 mm` long, `X = 250.3..254.37`, `Z = 38.0..39.5`)** jutting straight out of the fence's trailing edge! | That square grey tab sticking out behind the fence catches the eye immediately right at the top-center of `owner-N13.png` and screams crude CAD boolean extrusion. | Trim the wingtip TE flush to the swept fence trailing edge (`0.0 mm` protruding tab), taper fence blade thickness to `0.65–0.80 mm` (`≥ 0.45 mm` printable wall!) with crisp swept upper/lower triangular tips. Printable on 0.4 mm nozzle (2 perimeters). | `G-FENCE-CLEAN`: max X protrusion of wingtip past fence TE line `≤ 0.20 mm`; fence blade thickness at mid-height `≤ 0.90 mm` (`≥ 0.55 mm`). Neg-ctrl: N12 (`+3.5 mm` tab, `3.00 mm` root) FAILS. |
| **S13-04** | **P1 (High)** | Aft belly behind BLG (`x=520..880, y=245..295`) | Carried over from N12 (`S04`): N12 belly fairing droops **`−0.43 to −0.93 mm`** (`max −0.93 mm` at `X = 250 mm`) vs `A380-AC.pdf` p. 34, creating a visible upward kink at `X = 240 mm`. | Clearly visible as a sagging "pot-belly" step right behind the BLG in `owner-N13.png`, making the BLG look even tighter to the belly. | Raise aft belly-fairing keel spline smoothly by `+0.43..+0.93 mm` across `X = 210–265 mm` (tangent continuous into aft fuselage upsweep). Fully print-safe (`> 2 mm` solid shell). | `G-KEEL-AFT`: side-ortho deviation vs `A380-AC` keel `≤ 0.25 mm` over `X = 200–280 mm`; neg-ctrl: N12 (`−0.93 mm`) FAILS. |
| **S13-05** | **P1 (High)** | WLG & BLG chrome pistons & BLG gland (`x=360..510, y=260..315`) | Real A380 main oleo piston is a **round cylindrical chrome tube** (`Ø ~0.34 m = 1.70 mm` WLG, `1.60 mm` BLG) emerging below a visible white outer cylinder (`~1.7 mm` below belly keel on BLG in `APP2_EKSFO`). N12 pistons are **flattened oval bars (`1.41 × 0.94 mm` WLG, `1.29 × 0.94 mm` BLG)** and BLG white gland stops only `0.36 mm` below belly CL (`1.90 mm` below local belly). | Reads as thin stamped flat struts instead of heavy cylindrical hydraulic oleos; BLG upper white housing disappears inside the belly. | Make extended lower chrome pistons true cylinders **`Ø 1.50 mm` (WLG) and `Ø 1.45 mm` (BLG)** (`AMS3 alloy`, easily prints ≥ 3 walls!), extend BLG white gland bottom down by `0.35–0.50 mm` (`Z ≈ 7.45–7.55`) with a distinct `0.25 mm` step collar at the gland seal, and keep WLG `G2` door terminating cleanly at the gland so `~3.8 mm` chrome shines below it. | `G-OLEO-ROUND`: piston cross-section aspect ratio `dX/dY ∈ [0.95, 1.05]`, `Ø ∈ [1.35, 1.65] mm`; BLG white gland `Z ≤ 7.60 mm`. Neg-ctrl: N12 (`aspect 1.50`, `Z = 7.93`) FAILS. |
| **S13-06** | **P2 (Med)** | Red vertical fin (`x=950..1350, y=0..165`) | Real A380 fin has a prominent **split upper/lower rudder** (`T2` split + full-height hinge line `T1`). In N11, `T2` was withdrawn; in `owner-N13.png`, the entire red fin reads as a flat blank triangle (even `T1` disappears at display distance/angle). | Blank red slab reads toy-like right next to detailed aft windows and doors. | Add a clean **engraved rudder hinge + upper/lower split groove** (`0.35 mm` wide × `0.35 mm` deep, or dark-charcoal/alloy `0.45 mm` inlaid hinge line if `W-SKIN` allows) — OR if `W-SKIN` blocks cutting the printed red shell, test a `0.40 mm` chamfered step along the aft rudder chord (`T1` full height + `T2` horizontal split at `Z ≈ 79 mm`). | `G-FIN-RUDDER`: visible hinge + split contrast across `Z = 56..115 mm` at `tail-ams` and `owner-N13` cameras; neg-ctrl: N12 blank lower fin FAILS. |
| **S13-07** | **P2 (Med)** | THS & wing undersides (`x=300..1510, y=40..235`) | Real A380 THS root has a **dark-grey teardrop trim rub-plate fairing** (`~35 mm × 7 mm` at 1:200 around `X = 295..340, Z = 36..44`) AND both wing and THS undersides are **light BAC707 grey / white (`#D8DCE0`)**, NOT dark metallic grey. N12 `Wing-L` & `Stabilizer-L-3` are `AMS3 alloy` (`#A9ADB2`, dark in shadow), and `Stabilizer-L-3` (`3.94 mm` root thick) plunges straight into the white tail cone with zero rub-plate. | Wing & THS undersides read almost black/charcoal in `owner-N13.png`, and the THS-to-fuselage junction looks like a toy wing plugged into a slot. | (a) Add a **flush `AMS2 charcoal` or `AMS3 alloy` teardrop THS rub-plate patch** (`44 × 6.5 mm`, `0.35 mm` proud or flush colour inlay on `aft-white`) around the stabiliser root (printable via AMS colour swap, zero wall risk!); (b) Consider `AMS1 white` main wing/THS skins with `AMS3 alloy` leading edges only (cost/AMS trade-off for Lead/Defender). | `G-THS-RUBPLATE`: distinct rub-plate silhouette around `Stabilizer-L/R` root in `tail-ams` and `owner-N13`; neg-ctrl: N12 plain white junction FAILS. |
| **S13-08** | **P2 (Med)** | Aft fuselage vertical seam (`x=865..885, y=125..275`) | Print-split join plane at `X = 263.584 mm` runs straight vertically down the fuselage and clips the aft cabin door (`owner-N13.png` `x ≈ 875`). | Reads as a visible model-kit glue seam right in the hero side silhouette. | Keep print split hidden behind/at a natural fuselage barrel frame line (or shift split `~3–5 mm` aft clear of the door surround + tighten display `.blend` vertex seam display; print-split shift only if structural spar allows). | Visual check: split plane does not intersect cabin door outline (`clearance ≥ 1.5 mm`). |
| **S13-09** | **P3 (Low)** | Tail cone & APU exhaust (`x=1260..1310, y=215..235`) | N12 APU nozzle is a round `Ø 3.10 mm` (`Ø 2.10` bore) alloy cylinder protruding `2.60 mm` straight out of `aft-white`; real A380 APU exhaust has a **tapered oval metallic fairing shroud** (`~5 mm` long) seamlessly blending the flattened cone into the exhaust lip. | Reads slightly like a blunt grey pin inserted into the tail tip at close range. | Taper the protruding `aft-alloy` exhaust cone smoothly from the `aft-white` oval section (`4.2 × 3.4 mm` → `Ø 2.8 mm` lip, `0.45 mm` wall thickness, `Ø 1.9 mm` bore) — printable cleanly in vertical orientation. | `G-APU-TAPER`: alloy shroud root-to-tip taper ratio `≥ 1.25` with `0.0 mm` step at `aft-white` junction; neg-ctrl: N12 straight cylinder (`1.00`) FAILS. |
| **S13-10** | **P3 (Low)** | Flap-track canoes & engine pylon join (`x=360..790, y=120..210`) | Measured 4–5 port canoes: lengths `15.0–19.0 mm` (`3.0–3.8 m` real — actually close to A380's `3.1–3.9 m`!), depth `1.76–2.26 mm` (`0.35–0.45 m`, slightly chunky at aft ends). Engine cowls (`29.3 × 19.0 × 19.5 mm`) match GP7270 (`5.86 × 3.74 m`) within `1.6%` (`238` smooth outer faces), but the aft pylon underside (`GP7270-*-3`) meets the wing/core with sharp flat triangular facets. | Minor toy cue at close inspection; far smaller impact than `S13-01..05`. | Soften pylon underside fillet and taper canoe aft tips to `0.6 mm` radius (`≥ 0.45 mm` printable) if wings/engines are reopened. Do **not** touch engines solely for this. | Secondary polish; hold cowling OD within `±0.4 mm` of `18.70 mm`. |

---

## 6. Three Largest Remaining Differences vs the Real A380 (Published N12 `cee0dadf`)

1. **Airborne landing-gear oleo compression (`S13-01` — `−2.65 to −3.41 mm` across all 5 units):** N12 uses static ground-compressed MRW legs in the airborne Stand pose (`BLG` rear tyre `1.33 mm` from belly vs `3.9–4.4 mm` real; bare chrome `1.67–1.93 mm` vs `3.2–4.1 mm` real; `NLG` gland `0.07 mm` from tyre vs `2.3–3.3 mm` real; FCTM extended tail-strike `12.12°` vs `13.5°`).
2. **Wingtip fence blocky trailing tab & `4×` root thickness (`S13-03` — `+3.5–4.0 mm` aft tab, `3.00 mm` root thickness vs `0.75 mm` real):** Conspicuous CAD extrusion artifact protruding aft of the fence TE in `owner-N13.png`.
3. **Aft belly-fairing droop & `X = 240 mm` keel kink (`S13-04` — `−0.93 mm` max at `X = 250 mm`)** — tied in visual impact at the owner's viewport with **`S13-02` coplanar `0.000 mm` multi-material z-fighting** (`59.5–75.2%` overlapping faces causing torn-decal streaks across `"MERIDIAN"`, fin LE, `"380"`, and engine lips in Blender).

---

## 7. Summary of Recommended N13 Priorities for the Panel

1. **MUST FIX (answers the owner directly):** **`S13-01`** (airborne-extended Stand gear: **`+2.88 NLG / +2.75 WLG / +2.65 BLG mm`**, cylindrical `Ø 1.45–1.50 mm` chrome pistons per **`S13-05`**, keeping Table gear at static MRW `0.00 mm`, verified by `G-OWNER-VIS` at `owner_n13_cam.json`) + **`S13-02`** (eliminate `0.000 mm` coplanar viewport z-fighting in `AirbusA380.blend`).
2. **HIGH-VALUE SHAPE FIXES (visible in `owner-N13.png`):** **`S13-03`** (remove square wingtip-fence aft tab & slim blade to `0.75 mm`) + **`S13-04`** (fix `−0.93 mm` aft belly droop).
3. **SECONDARY DETAIL UPGRADES (if airframe plates reopen):** **`S13-07`** (THS root rub-plate fairing), **`S13-06`** (rudder hinge/split visibility), **`S13-09`** (tapered APU shroud).
