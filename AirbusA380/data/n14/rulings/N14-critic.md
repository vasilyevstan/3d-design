# N14 Round 1 — Aircraft Shape Critic Review

**Subject:** Airbus A380-800 (1:200 scale, `5.000 mm/m`, overall length `363.60 mm` AC vs `363.65 mm` model)
**Published baseline audited:** `AirbusA380/AirbusA380.blend` (SHA `b2879afda9818076...`, commit `880e5d8`, N12 static gear + B6 viewport clip fix)
**Unshipped N13 candidate audited:** `R13/gear/g8b/run6/stl/body/` & `R13/gear/board/` (kit-n13 `e58bb7d5`, NO-GO due to sideways-printed fork socket tilt `0.79–0.94°`)
**Owner screenshot:** `S14/owner-N14.png` (`1423×457`, port side slightly below, Stand scene)
**Scratch & visual evidence:** `R14/critic/` (`board_owner_N14_4row.png`, `board_owner_N14_comparison.png`, `board_5photos_matched.png`, `raw_gear_grid_5photos.png`, `owner_n14_cam.json`, `photo_cams_5.json`, `photo_metrics_5.json`, `silhouette_drops_v2.json`, `stand_and_strut_audit.json`, `n12_n13_detail.json`)

---

## 1. Executive Summary & Audit of the Conductor's Diagnosis

1. **`owner-N14.png` is pixel-matched to published N12 (`b2879afd`), not N13:** Re-solving the owner camera purely from 12 airframe landmarks (`RMS = 3.19 px`) places N12's gear hubs within `0.66 px` (NLG), `1.77–2.35 px` (WLG), and `1.73–2.25 px` (BLG) of the screenshot. Because N13 never shipped, the owner is still looking at **static ground-compressed legs on all three gears** (`0.07–0.20 mm` visible slider vs `3.45–4.32 mm` in real lift-off/approach photographs).
2. **Confirmed parts of the conductor's diagnosis:**
   - Fore-aft gear X-stations match Airbus AC §2.2.0 within `0.15 mm` (`NLG -0.15 mm`, `WLG -0.025/+0.10 mm`, `BLG +0.005/+0.07 mm`).
   - N12/N13 bogie **body-frame attitudes** (`WLG +17.71°`, `BLG +12.00°` front-low) sit inside the real 5-photo band (`WLG +17.8°..+19.0°`, median `+18.8°`; `BLG +11.2°..+12.7°` on the 4 steady takeoff/approach shots, median `+11.9°`). *(Note on `R13/gear/board/board-numbers.txt`: `render_board.py` read `atan2(bm[0][2], bm[0][0])` on `WL/BL-bogie-A` giving `3.85° / -1.86°`, which omitted a baked `4.000°` local mesh angle; actual axle-to-axle angles are `+7.85° / +2.14°` world at `9.86°` Stand pitch, i.e., `+17.71° / +12.00°` body.)*
3. **Refuted / amended parts of the conductor's diagnosis (critical for N14):**
   - **Unshipped N13 run6 main gear (`W 2.70 / B 2.40 mm` stroke; bare slider `2.90 / 2.60 mm`) is STILL `0.55–1.19 mm` below the 5-photo visible-slider band (`W 3.45–3.77 mm`, `B 3.67–3.79 mm`)!** Two root causes compound this: (a) strokes are `0.5–0.6 mm` shy of the 5-photo drop median, and (b) `n13_parts.py:fork()` (`LINK_DZ = 0.20`) retains N12's oversized static fork link top `4.72 mm` above the WLG axle (`~1.5 mm` higher than the real A380 yoke at `~3.2 mm` above axle) while `b_parts()` lowered `BL-tube` gland `-0.40 mm` (`7.927 → 7.527`), leaving only `0.20 mm` static bare chrome instead of a real MRW static chrome of `~0.6–0.8 mm`.
   - **NLG is the single largest unaddressed error in BOTH N12 and N13 run6:** NLG remains completely static (`0.00 mm` stroke, `0.07 mm` gland-to-tyre gap vs `3.77–4.32 mm` real chrome, `3.1–3.5 mm` short on axle drop) AND carries a **wrong `8.5° / 9.3°` forward upper rake + `34.6°` cranked lower alloy dog-leg** (`n10_g1_geom.py:NOSE["rake"] = 8.5`, `s_gland = 3.41`), whereas all 5 real photos show a **straight vertical NLG strut (`-1.3°..+2.5°`, median `-0.2°` body rake)**.
   - **Stand `stand-s4a` does NOT block full N14 extension:** Exact 3D mesh clearance sweeps prove that extending to `W 3.20 / B 3.00 / N 3.30 mm` keeps base clearances at `36.4 / 34.3 / 62.2 mm` and **increases** BLG-to-swan-neck 3D clearance from `4.62 mm` (N12) to `5.11 mm` (N14), because extending along body `-Z` moves the BLG down-aft away from the forward-swept swan neck.
   - **Additional visible toy cues in `owner-N14.png`:** `3.60 mm` blocky WLG lower white fairing (`~2×` real strut diameter), flat `0.000 mm`-flush oversized wheel rims (`+0.31/+0.33 mm` over 22"/23" rims), `+0.50–0.60 mm/side` outboard main bogie track offset vs Airbus AC, and the known `-0.93 mm` aft-belly low error pinching BLG rear-tyre daylight gap.

---

## 2. Registration Proof (All 6 Cameras — Zero Gear Contamination)

All cameras were solved strictly from **airframe-only** landmarks (nose tip, windscreen, upper/lower windows, doors, wingtip/winglet, fin root/tip, hstab root/tip, nacelle lips/cones) before projecting any gear geometry.

| View / Photo ID | Source & Airframe | Resolution | Solve | Airframe RMS | Pitch / Cam El | Local Gear Scale / Notes |
|---|---|---|---|---|---|---|
| **`owner-N14.png`** | Owner screenshot (`S14/owner-N14.png`, Stand scene) | `1423×457` | 12 Stand airframe lm; `f=60.14 mm`, `shift=(+0.122,+0.214)` | **`3.19 px`** (max `6.31 px`, **`0.22% W`**) | `+9.86°` Stand / `-4.1°` port | NLG `3.53`, WLG `3.72`, BLG `3.62 px/mm`; N12 hub residuals `0.66–2.35 px` |
| **`TO2_A6EOC`** | Wikimedia Commons, Emirates A6-EOC takeoff (port broadside, climbout) | `4131×2647` | 12 airframe lm (verified via `board_5photos_matched.png`) | **`25.1 px`** (**`0.61% W`**) | `+11.1°` / `-4.9°` | Cleanest port takeoff; sharp sunlit chrome on all 3 struts; tyre D = `51.8–56.7 px` |
| **`TO4_DAIMA`** | Wikimedia Commons, Lufthansa D-AIMA takeoff (port broadside, climbout) | `2896×1936` | 12 airframe lm | **`12.8 px`** (**`0.44% W`**) | `+9.9°` / `-3.6°` | Exact match to Stand pitch (`9.9°` vs `9.86°`); tyre D = `36.3–40.4 px` |
| **`TO3_A6EDC`** | Wikimedia Commons, Emirates A6-EDC takeoff (starboard steep climb) | `5050×3367` | Fresh zero-shift 8-lm PnP (`f=162.8 mm`) | **`27.0 px`** (**`0.53% W`**) | `+20.6°` / `-11.2°` | Starboard oblique; highest-res chrome detail; tyre D = `53.2–60.2 px` |
| **`APP1_A6EDA`** | Wikimedia Commons, Emirates A6-EDA final approach (port broadside) | `1200×810` | 12 airframe lm | **`10.7 px`** (**`0.89% W`**) | `+1.7°` / `-3.0°` | Near-level port broadside; clean belly daylight under BLG; tyre D = `16.4–18.8 px` |
| **`APP2_EKSFO`** | Wikimedia Commons, Emirates A380 approach SFO (port level broadside) | `3565×2377` | 12 airframe lm | **`20.8 px`** (**`0.58% W`**) | `+4.9°` / `+2.0°` | Slight positive cam elevation (`+2.0°`, zero belly perspective occlusion!); tyre D = `49.2–53.8 px` |

*Evidence files:* `R14/critic/owner_n14_cam.json`, `R14/critic/photo_cams_5.json`, `R14/critic/board_5photos_matched.png`, `R14/critic/board_owner_N14_4row.png`, `R14/critic/raw_gear_grid_5photos.png`.

---

## 3. Airbus AC §2.2.0 / §7.2.0 Reference Station Check (`1:200 = 5.000 mm/m`)

| Dimension | Airbus AC (full) | AC @ 1:200 (mm) | N12 `AirbusA380.blend` (mm) | N13 run6 (mm) | Diff vs AC (mm) | Verdict |
|---|---:|---:|---:|---:|---:|---|
| Overall length | `72.72 m` | `363.60` | `363.65` | `363.65` | `+0.05` | Scale locked (`0.01%`) |
| NLG X aft of nose | `4.97 m` | `24.85` | `24.70` | `24.70` | `-0.15` | Pass |
| WLG X aft of nose (mid axle) | `33.58 m` | `167.90` | `167.875` (Tbl) / `168.00` (Std) | `168.00` | `-0.025 / +0.10` | Pass |
| BLG X aft of nose (mid axle) | `36.85 m` | `184.25` | `184.255` (Tbl) / `184.32` (Std) | `184.32` | `+0.005 / +0.07` | Pass *(upper strut `X=184.88`, `+0.63` aft)* |
| WLG track c-c (outer/inner wheel mid) | `12.456 m` (`|Y|=6.228`) | `62.28` (`|Y|=31.14`) | Strut `62.40`, Bogie **`63.28`** (`|Y|=31.64`) | Strut `62.28`, Bogie **`63.28`** | **`+1.00` (`+0.50`/side)** | Minor outboard bias (`S07`) |
| BLG track c-c | `5.264 m` (`|Y|=2.632`) | `26.32` (`|Y|=13.16`) | Strut `26.32`, Bogie **`27.52`** (`|Y|=13.76`) | Strut `26.12`, Bogie **`27.32`** | **`+1.20` / `+1.00`** | Minor outboard bias (`S07`) |
| Main bogie axle pitch | `1.70 m` | `8.50` | `8.50` | `8.50` | `0.00` | Exact |
| Main tyre (`1400×530 R23`) | `Ø1.40 × 0.53 m` | `Ø7.00 × 2.65` | `Ø7.00 × 2.65` | `Ø7.00 × 2.65` | `0.00` | Exact *(rim Ø `3.25` vs `2.92` = `+0.33`)* |
| Nose tyre (`1270×455 R22`) | `Ø1.27 × 0.455 m` | `Ø6.35 × 2.275` | `Ø6.35 × 2.275` | `Ø6.35 × 2.275` | `0.00` | Exact *(rim Ø `3.10` vs `2.79` = `+0.31`)* |
| Dual tyre spacing c-c (W / B / N) | `1.35 / 1.53 / ~1.05 m` | `6.75 / 7.65 / 5.25` | `6.750 / 7.650 / 5.315` | `6.750 / 7.650 / 5.315` | `0.00 / 0.00 / +0.06` | Exact |

---

## 4. Per-Gear Matched-Camera Measurements (5 Photos vs `owner-N14.png` vs N12 vs N13 run6)

All linear measurements are in **1:200 body-frame millimetres** (foreshortening-corrected via each solved camera's exact 3D body-frame Jacobian `d(-Z)_duv` and cross-checked against local tyre-diameter scaling `Ø7.00 mm` main / `Ø6.35 mm` nose). Body-frame datums in `AirbusA380.blend`: wing underside over WLG `Z = 17.10 mm`, fuselage belly CL at BLG `Z = 8.29 mm` (local belly over BLG rear tyre at `Y = -13.76`: `Z = 9.93 mm`), fuselage belly CL outside NLG bay `Z = 12.49 mm`.

### 4.1 Wing Landing Gear (WLG)

| Metric (1:200 body mm or deg) | `TO2` | `TO4` | `TO3` | `APP1` | `APP2` | **5-Photo Range (Median)** | **N12 (`b2879afd`)** | **N13 run6 (`g8b`)** | **N12 Diff vs Med** | **N13 Diff vs Med** |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| **Visible chrome slider** (tyre-D scaled) | `3.76` | `3.77` | `3.69` | `3.65` | `3.45` | **`3.45–3.77` (`3.69`)** | `0.20` | `2.90` | **`-3.49`** | **`-0.79`** |
| Visible chrome slider (3D Jac scaled) | `3.78` | `3.94` | `3.57` | `3.62` | `3.51` | **`3.51–3.94` (`3.62`)** | `0.20` | `2.90` | **`-3.42`** | **`-0.72`** |
| **Axle drop vs N12 static** (raw PnP) | `+3.43` | `+3.92` | `+3.32` | `+3.01` | `+2.22` | **`+2.22..+3.92` (`+3.32`)** | `0.00` | `+2.70` | **`-3.32`** | **`-0.62`** |
| **Leg length: wing underside (`Z=17.10`) → mid axle** | `17.78` | `18.27` | `17.67` | `17.36` | `16.57` | **`16.57–18.27` (`17.67`)** | `14.35` | `17.05` | **`-3.32`** | **`-0.62`** |
| **Bogie drop: belly CL (`Z=8.30`) → mid axle** | `8.98` | `9.47` | `8.87` | `8.56` | `7.77` | **`7.77–9.47` (`8.87`)** | `5.55` | `8.25` | **`-3.32`** | **`-0.62`** |
| **Fork top height above axle midpoint** | `~3.2` | `~3.2` | `~3.2` | `~3.3` | `~3.2` | **`~3.15–3.30` (`3.20`)** | **`4.72`** | **`4.72`** | **`+1.52`** | **`+1.52`** |
| **Bogie attitude (front-low, body frame)** | `+18.9°` | `+19.0°` | `+17.8°` | `+17.8°` | `+18.8°` | **`+17.8°..+19.0°` (`+18.8°`)** | `+17.71°` | `+17.7°..+18.1°` CAD *(WR print tilt `14.5°..21.9°`)* | `-1.09°` | CAD OK; print tilt FAIL |
| Bogie attitude (world @ `9.86°` Stand pitch) | `+9.0°` | `+9.1°` | `+7.9°` | `+7.9°` | `+8.9°` | **`+7.9°..+9.1°` (`+8.9°`)** | `+7.85°` | `+4.59°..+12.03°` WR | `-1.05°` | Print tilt FAIL (`0.42°` out) |
| **Shock strut rake (body frame, fwd +)** | `+0.1°` | `+0.2°` | `+2.0°` | `+1.6°` | `+0.3°` | **`+0.1°..+2.0°` (`+0.3°`)** | `0.0°` upper *(fork `+2.1 mm` aft)* | `0.0°` | `-0.3°` | Pass |

*Key insight on WLG:* Real A380 MRW static oleos already show `~0.6–0.8 mm` chrome at rest; adding `~3.0–3.4 mm` airborne stroke gives `3.6–4.0 mm` visible chrome. N12/N13's `WL-fork` link top sits at `Z = 7.474` (`4.72 mm` above axle — `1.52 mm` taller than the real yoke!), so at `stroke = 2.70 mm` N13 only exposes `2.90 mm` of chrome (`0.55–0.87 mm` below every photo).

### 4.2 Body Landing Gear (BLG)

| Metric (1:200 body mm or deg) | `TO2` | `TO4` | `TO3` | `APP1` | `APP2` | **5-Photo Range (Median)** | **N12 (`b2879afd`)** | **N13 run6 (`g8b`)** | **N12 Diff vs Med** | **N13 Diff vs Med** |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| **Visible chrome slider** (tyre-D scaled) | `3.67` | `3.72` | `3.71` | `3.79` | `3.77` | **`3.67–3.79` (`3.72`)** | `0.20` | `2.60` | **`-3.52`** | **`-1.12`** |
| Visible chrome slider (3D Jac scaled) | `3.81` | `4.19` | `3.80` | `3.76` | `3.85` | **`3.76–4.19` (`3.81`)** | `0.20` | `2.60` | **`-3.61`** | **`-1.21`** |
| **Belly-locked axle drop vs N12** *(broadsides)* | `+4.26` | *(`el -3.6°`)* | *(`el -11.2°`)* | `+2.42` | `+2.64` | **`+2.42..+4.26` (`+2.64–3.11`)** | `0.00` | `+2.40` | **`-2.64..4.26`** | **`-0.24..1.86`** |
| **Rear-tyre daylight gap below belly** (projected) | `2.75` | `2.63` | `3.43` | `2.93` | `4.24` | **`2.63–4.24` (`3.43`; `APP2 4.24`)** | `-1.85..+0.76` (`owner -0.35` CL / `1.61` loc; 3D `1.34`) | `+0.55..+3.15` (`owner 2.00` CL / `3.96` loc; 3D `3.74`) | **`-2.67..-3.50`** | **`-0.28..-1.09`** |
| **Leg length: belly CL (`Z=8.29`) → mid axle** | `~9.6` | `~8.0` | `~8.3` | `7.75` | `7.97` | **`7.75–9.6` (`~8.2–8.5`)** | `5.33` | `7.73` | **`-2.9..-3.2`** | **`-0.5..-0.8`** |
| **Leg length: local belly (`Z=9.83`) → mid axle** | `~11.1` | `~9.5` | `~9.8` | `9.29` | `9.51` | **`9.29–11.1` (`~9.7–10.0`)** | `6.87` | `9.27` | **`-2.8..-3.1`** | **`-0.4..-0.7`** |
| **Bogie attitude (front-low, body frame)** | `+11.2°` | `+11.9°` | *(`+17.1°` stbd climb)* | `+12.7°` | `+11.4°` | **`+11.2°..+12.7°` (`+11.9°`, 4 steady)** | **`+12.00°`** | `+11.8°..+12.1°` | `+0.10°` | Pass |
| Bogie attitude (world @ `9.86°` Stand pitch) | `+1.3°` | `+2.0°` | *(`+7.2°`)* | `+2.8°` | `+1.5°` | **`+1.3°..+2.8°` (`+2.0°`)** | **`+2.14°`** | `+1.9°..+2.2°` | `+0.14°` | Pass |
| **Shock strut rake (body frame, fwd +)** | `+2.1°` | `+3.3°` | `-2.4°` | `+2.4°` | `+1.2°` | **`-2.4°..+3.3°` (`+2.1°`)** | `0.0°` upper *(fork `+1.5 mm` aft)* | `0.0°` | `-2.1°` | Pass |

*Key insight on BLG:* In `owner-N14.png` (published N12), the port BLG rear tyre top (`v = 342.3 px`) actually overlaps above the belly centerline (`v = 343.6 px`, **`-0.35 mm` gap**!), directly triggering the owner's critique. Even N13 run6 (`B 2.40`, bare `2.60 mm`) leaves visible chrome **`1.07–1.19 mm` shorter** than all five photos (`3.67–3.79 mm`) because `n13_parts.py` lowered `BL-tube` gland `-0.40 mm` (`7.927 → 7.527`) without trimming `BL-fork`'s static `LINK_DZ = 0.20` top! Note also that `N12/N13`'s `-0.93 mm` aft-belly low bias (`REVIEW.md`, `X = 200–290`) pinches projected BLG rear-tyre daylight gap by `~0.8–1.0 mm` at broadside cameras (`APP1/APP2`, `owner-N14.png`).

### 4.3 Nose Landing Gear (NLG)

| Metric (1:200 body mm or deg) | `TO2` | `TO4` | `TO3` | `APP1` | `APP2` | **5-Photo Range (Median)** | **N12 (`b2879afd`)** | **N13 run6 (`g8b`)** | **N12 / N13 Diff vs Med** |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| **Visible chrome slider** (tyre-D scaled) | `4.32` | `3.77` | `3.93` | `3.95` | `3.98` | **`3.77–4.32` (`3.95`)** | **`0.07`** *(0 cyl)* | **`0.07`** *(unchanged!)* | **`-3.88`** |
| Visible chrome slider (3D Jac scaled) | `4.31` | `3.98` | `3.84` | `4.03` | `4.19` | **`3.84–4.31` (`4.03`)** | **`0.07`** | **`0.07`** | **`-3.96`** |
| **Belly-locked axle drop vs N12** | `+4.29` | `+2.85` | `+2.00` | `+3.11` | `+3.27` | **`+2.00..+4.29` (`+3.11`, broadsides `+2.85..+4.29`)** | `0.00` | `0.00` | **`-3.11`** *(5/5 hub match @ `+3.3 mm`!)* |
| **Leg length: belly CL (`Z=12.49`) → axle** | `13.61` | `12.17` | `11.32` | `12.43` | `12.59` | **`11.32–13.61` (`12.43`)** | `9.32` | `9.32` | **`-3.11`** |
| **Gland bottom → axle** | `7.11` | `6.14` | `5.97` | `6.70` | `6.66` | **`5.97–7.11` (`6.66`)** | `3.25` | `3.25` | **`-3.41`** |
| **Upper white leg rake (body frame, fwd +)** | `-1.3°` | `-0.8°` | `+0.9°` | `+2.5°` | `-0.2°` | **`-1.3°..+2.5°` (`-0.2°` = VERTICAL)** | **`+9.3°`** (`8.5°` ruled) | **`+9.3°`** | **`+9.5°` TOO FAR FWD** |
| **Lower alloy leg kink / crank (body frame)** | `0°` straight | `0°` straight | `0°` straight | `0°` straight | `0°` straight | **`0°` straight cylindrical slider** | **`+34.6°` dog-leg** (`X 26.23 → 24.70`) | **`+34.6°` dog-leg** | **Gross silhouette error** |

*Visual proof:* On `R14/critic/board_5photos_matched.png`, the yellow **`+3.3 mm` axle drop marker** lands dead-center on the real NLG wheel hub in **5 out of 5 photographs** (`TO2`, `TO4`, `TO3`, `APP1`, `APP2`). On `R14/critic/board_owner_N14_4row.png` Row 4, extending NLG `3.30 mm` (`11.7 px` at `owner-N14.png`) immediately exposes the kink between N12's `+9.3°` raked white upper leg and a true vertical chrome slider — confirming **both** the rake and the extension must be fixed together.

### 4.4 Stand-s4a Clearance Audit (No Stand Bottleneck)

Exact 3D mesh distances (`stand_and_strut_audit.json`, Stand world, base top `Z = 9.905 mm`):

| Gear | Stroke `0.0 mm` (N12) | Stroke `2.4–2.7 mm` (N13) | Stroke `3.0–3.3 mm` (N14 Target) | Stroke `4.0 mm` (Margin) | Conclusion |
|---|---|---|---|---|---|
| **NLG** (base Z / 3D stand) | `65.45 / 97.95 mm` | `65.45 / 97.95 mm` | **`62.20 / 95.9 mm`** (`3.30`) | `61.51 / 95.50 mm` | **Zero stand constraint** |
| **WLG** (base Z / 3D neck) | `39.59 / 22.74 mm` | `36.93 / 22.78 mm` (`2.70`) | **`36.44 / 22.79 mm`** (`3.20`) | `36.05 / 22.79 mm` (`3.60`) | **Zero stand constraint** |
| **BLG** (base Z / 3D neck) | `37.26 / 4.62 mm` | `34.90 / 4.98 mm` (`2.40`) | **`34.30 / 5.06 mm`** (`3.00`) | `33.71 / 5.11 mm` (`3.60`) | **Clearance IMPROVES `+0.44 mm`!** |

---

## 5. Sourced N14 Target Bands per Gear (1:200 Body Frame & `9.86°` Stand World)

Every limit below is anchored directly to the 5-photo measurement envelope (`photo_metrics_5.json`), Airbus AC §2.2.0 / §7.2.0, or static-pose compatibility on a flat table.

| Gear | Metric | **N14 Target Band (Nominal)** | Primary Source | Published N12 | Unshipped N13 run6 |
|---|---|---|---|---|---|
| **WLG** | Visible chrome slider (gland → fork yoke/link top) | **`3.45–3.85 mm` (`3.70`)** | 5-photo band `3.45–3.77` (med `3.69`) | `0.20` (FAIL `-3.49`) | `2.90` (FAIL `-0.79`) |
| **WLG** | Airborne oleo stroke (Table → Stand `-Z`) | **`3.00–3.40 mm` (`3.20`)** | 5-photo raw PnP `+3.01..+3.92` (med `+3.32`) | `0.00` (FAIL `-3.32`) | `2.70` (LOW `-0.30` below floor) |
| **WLG** | Leg length (wing `Z=17.10` → mid axle) | **`17.35–17.75 mm` (`17.55`)** | 5-photo `16.57–18.27` (med `17.67`) | `14.35` (FAIL) | `17.05` (LOW) |
| **WLG** | Bogie attitude (front-low, body / Stand world) | **`+17.0°..+20.0°` body (`+18.5°`)** / **`+7.1°..+10.1°` world (`+8.6°`)** | 5-photo `+17.8°..+19.0°` body (med `+18.8°`) | `+17.71°` / `+7.85°` (PASS) | CAD PASS; WR print `+4.59°..+12.03°` (FAIL) |
| **WLG** | Shock strut rake (body frame) | **`0.0° ± 2.0°` (`0.0°`)** | 5-photo `+0.1°..+2.0°` (med `+0.3°`) | `0.0°` (PASS) | `0.0°` (PASS) |
| **BLG** | Visible chrome slider (gland → fork yoke/link top) | **`3.55–3.90 mm` (`3.70`)** | 5-photo band `3.67–3.79` (med `3.72`) | `0.20` (FAIL `-3.52`) | `2.60` (FAIL `-1.12`) |
| **BLG** | Airborne oleo stroke (Table → Stand `-Z`) | **`2.80–3.20 mm` (`3.00`)** | Broadside belly-locked `+2.42..+4.26` + gap match | `0.00` (FAIL) | `2.40` (LOW `-0.40` below floor) |
| **BLG** | Rear-tyre daylight gap (3D local belly / broadside proj.) | **`4.10–4.55 mm` 3D (`4.34`)** / **`3.0–4.0 mm` broadside** | 5-photo projected `2.63–4.24` (med `3.43`, `APP2 4.24`) | `1.34` 3D / `-0.35..0.76` (FAIL) | `3.74` 3D / `2.65..3.15` (LOW) |
| **BLG** | Leg length (local belly `Z=9.83` → mid axle) | **`9.65–10.05 mm` (`9.87`)** | 5-photo broadsides `9.29–11.1` (`~9.8`) | `6.87` (FAIL) | `9.27` (LOW) |
| **BLG** | Bogie attitude (front-low, body / Stand world) | **`+10.5°..+13.5°` body (`+12.0°`)** / **`+0.6°..+3.6°` world (`+2.1°`)** | 4 steady photos `+11.2°..+12.7°` body (med `+11.9°`) | `+12.00°` / `+2.14°` (PASS) | `+11.8°..+12.1°` (PASS) |
| **BLG** | Shock strut rake (body frame) | **`0.0° ± 2.0°` (`0.0°`)** | 5-photo `-2.4°..+3.3°` (med `+2.1°`) | `0.0°` (PASS) | `0.0°` (PASS) |
| **NLG** | Visible chrome slider (gland → fork/tyre top) | **`3.70–4.25 mm` (`3.90`)** | 5-photo band `3.77–4.32` (med `3.95`) | `0.07` (FAIL `-3.88`) | `0.07` (FAIL `-3.88`) |
| **NLG** | Airborne oleo stroke (Table → Stand `-Z`) | **`3.00–3.50 mm` (`3.30`)** | 5-photo belly-locked `+2.78..+4.29` (med `+3.11`; 5/5 hub @ `+3.3`) | `0.00` (FAIL `-3.30`) | `0.00` (FAIL `-3.30`) |
| **NLG** | Leg length (belly CL `Z=12.49` → axle) | **`12.30–12.80 mm` (`12.62`)** | 5-photo `11.32–13.61` (med `12.43`) | `9.32` (FAIL `-3.11`) | `9.32` (FAIL `-3.11`) |
| **NLG** | Shock strut rake & straightness (body frame) | **`0.0° ± 2.0°` (`0.0°`), zero crank kink** | 5-photo `-1.3°..+2.5°` (med `-0.2°`), straight cylinder | `+9.3°` upper + `34.6°` kink (FAIL) | `+9.3°` upper + `34.6°` kink (FAIL) |

*Note on table static pose:* All three gears must remain **captive gravity-sliding oleos** that compress cleanly back to Table static `Z = 0` (all 22 tyres coplanar on the table within `≤ 0.15 mm`), retaining `~0.5–0.7 mm` static bare chrome at MRW (just as the real parked A380 shows) so that `~0.6–0.7 mm` static + `3.0–3.3 mm` stroke = **`3.7–4.0 mm` airborne visible chrome** without over-dropping the axles!

---

## 6. Numbered Shape & Toy-Cue Findings (`S01..S08`)

**`S01`. Main gear (WLG & BLG) static in published N12 and `0.55–1.19 mm` short on visible chrome & stroke in N13 run6 — views: `owner-N14.png`, all 5 reference photos; stations: WLG `X=168.0`, BLG `X=184.3`**
- **Reference vs model (mm):**
  - Visible chrome slider: 5-photo **WLG `3.45–3.77` (med `3.69`) / BLG `3.67–3.79` (med `3.72`)** vs **N12 `0.20 / 0.20`** (`-3.49 / -3.52 mm`) vs **N13 run6 `2.90 / 2.60`** (`-0.79 / -1.12 mm`).
  - Airborne drop / stroke: 5-photo **WLG `+3.01..+3.92` (med `+3.32`) / BLG `+2.42..+4.26` (`APP2` rear-tyre daylight gap `4.24`)** vs **N12 `0.00 / 0.00`** (`owner-N14.png` BLG rear tyre overlaps belly CL by `-0.35 mm`!) vs **N13 run6 `2.70 / 2.40`** (`APP2` gap `3.15`, `-1.09 mm` short).
  - Fork collar height above WLG axle: real **`~3.20 mm`** vs N12/N13 **`4.72 mm`** (`+1.52 mm` too tall).
- **Why it reads wrong:** In `owner-N14.png` (N12), both main bogies look squashed up against the wing fairing and fuselage belly with zero gleaming oleo piston, reading immediately as a parked aircraft pasted onto a flying stand. In N13 run6, leaving `LINK_DZ = 0.20` (`fork()`) and lowering `BL-tube` gland `-0.40 mm` (`ZG = 7.527`) swallows `0.5–0.7 mm` of chrome even when extended, keeping BLG noticeably stubby (`2.60 mm` vs real `3.72 mm`).
- **Fix (exact numbers, file & function):**
  1. In `AirbusA380/scripts/n13/gear/n13_parts.py` (`W`, `B`, `b_parts()`, `w_parts()`, `fork()`): raise strokes to **`W["STROKE"] = 3.20`** (band `3.00–3.40`) and **`B["STROKE"] = 3.00`** (band `2.80–3.20`) — *or* if receiver depth in P1F/P2 caps stroke at `2.70–3.00 mm`, lower `LINK_DZ` in `fork()` from `0.20` to **`0.75 mm`** (W) / **`0.90 mm`** (B) and raise `B["ZG"]` by `+0.20 mm` (`7.527 → 7.727`) so `visible_chrome = stroke + static_bare` reaches **`3.70 mm`** (band `3.45–3.85 W / 3.55–3.90 B`) while keeping `W` stroke `≥ 3.00` and `B` stroke `≥ 2.80` (check with Challenger on receiver wall budget!).
  2. Replace the sideways-printed pin socket in `fork()` (which tilted `0.79–0.94°` and pushed WR world attitude `0.42°` out of band) with an axis-vertical socket or printed registration shoulder so as-printed bogie world attitude stays strictly inside **`+7.1°..+10.1°` (W)** and **`+0.6°..+3.6°` (B)** at `9.86°` Stand pitch.
- **Printability (0.4 mm nozzle):** `Ø 1.49 mm` (W) / `Ø 1.43 mm` (B) round alloy slider rods print vertically (≥ `3.5×` the `0.45 mm` limit, already sliced & passing in N13). Trimming the static fork link top down `0.55–0.70 mm` removes thin overhanging tips and **improves** printability while leaving `≥ 1.0 mm` structural neck above the fork eye.
- **Gate + negative control:** `G-N14-MAIN-EXT` measuring (a) CAD + deposited extended bare chrome slider (`W ∈ [3.45, 3.85]`, `B ∈ [3.55, 3.90]`), (b) Table-to-Stand axle drop (`W ∈ [3.00, 3.40]`, `B ∈ [2.80, 3.20]`), (c) 3D BLG rear-tyre-to-local-belly gap (`≥ 4.10 mm`), and (d) as-printed bogie world attitude (`W ∈ [+7.1°, +10.1°]`, `B ∈ [+0.6°, +3.6°]`). *Negative controls:* (1) evaluate published N12 (`bare 0.20`, `drop 0.00`) → fails by `> 3.0 mm`; (2) evaluate N13 run6 (`bare 2.90/2.60`, `WR tilt 4.59°..12.03°`) → fails both bare-slider floor (`-0.55/-0.95 mm`) and WR attitude window (`-2.51°`).

**`S02`. Nose landing gear (NLG) is static (`0.00 mm` stroke, `0.07 mm` slider), wrongly raked `+9.3°` forward, and cranked into a `34.6°` lower dog-leg in BOTH N12 and N13 run6 — views: `owner-N14.png`, all 5 reference photos; station: `X = 24.85 mm`**
- **Reference vs model (mm):**
  - Visible chrome slider: 5-photo **`3.77–4.32 mm` (med `3.95`)** vs N12 & N13 **`0.07 mm`** (**`-3.88 mm`**).
  - Airborne axle drop: 5-photo belly-locked **`+2.00..+4.29 mm` (med `+3.11`; 5/5 visual hub match at `+3.30 mm`)** vs N12 & N13 **`0.00 mm`** (**`-3.11..-3.30 mm`**).
  - Upper strut rake: 5-photo **`-1.3°..+2.5°` (med `-0.2°`, vertical)** vs N12 & N13 **`+9.3°` forward** (`n10_g1_geom.py:NOSE["rake"] = 8.5`, **`+9.5°` error**).
  - Lower alloy straightness: 5-photo **`0°` straight cylinder** vs N12 & N13 **`34.6°` forward dog-leg lump** (`X` jumps aft to `26.23` at `Z=5.83`, then forward to axle `24.70` at `Z=3.175`).
- **Why it reads wrong:** Directly visible in `owner-N14.png` (`NLG 2.5×` crop on `board_owner_N14_4row.png` Row 1 & Row 3): the nose wheels appear tucked right up against a bent grey stub below the nose doors, looking like a toy caster wheel instead of the A380's signature tall, dead-vertical silver nose oleo seen in `TO2`, `TO4`, `TO3`, `APP1`, and `APP2`. Because the NLG sits isolated at the front silhouette against open sky, a static NLG undermines the entire lift-off pose even if WLG/BLG are extended.
- **Fix (exact numbers, file & function):**
  1. Build a captive gravity-sliding NLG oleo (matching the main-gear architecture) in a new `n14_nlg.py` / updated `AirbusA380/scripts/n13/gear/n10_g1_geom.py` (`NOSE`) & `n13_parts.py`: set shock-strut axis strictly **vertical (`rake = 0.0°`, band `±2.0°`) at `X = 24.85 mm`** (Airbus AC `4.97 m`), `Y = 0.00 mm`.
  2. Set `NLG` captive stroke **`3.30 mm`** (band `3.00–3.50 mm`; fallback if P1F fore-fuselage receiver depth constrains stroke: disclose max achievable stroke `≥ 2.50 mm` + adjust gland Z). Place white outer cylinder gland bottom at **`Z = 7.00 mm`** (so Table static pose shows `0.65 mm` bare chrome above the `Z = 6.35` tyre top, and Stand extended pose shows **`3.95 mm` visible chrome** and **`12.62 mm` belly-CL-to-axle length** — dead center in the 5-photo band!).
  3. Replace the cranked `N-leg-alloy` with a **straight vertical round `Ø 1.45 mm` alloy slider rod** (real A380 NLG piston `~0.24 m = 1.20 mm`; `1.45 mm` is `+0.25 mm` for stiffness and identical in visual gauge to `W/B`) terminating in a clean coaxial **`Ø 1.20 mm` axle yoke** centered on `X = 24.85`, with the aft torque-link cue relocated as an integral **`0.65 mm` thick triangular boss** on the fixed lower fork (`Z ≤ 3.8 mm`, clear of sliding travel) and the twin taxi-light collar (`1.85 × 0.70 mm`) mounted flush on the front of the white gland cylinder at `Z = 7.3–8.0 mm`.
- **Printability (0.4 mm nozzle):** Vertical round `Ø 1.45 mm` slider rod + `Ø 2.65 mm` white outer cylinder (`≥ 0.50 mm` wall around `Ø 1.65 mm` bore) print axis-vertical with zero supports, zero overhangs, and zero separate tiny parts (`≥ 0.45 mm` everywhere). Note: check with Challenger on P1F vertical room above `Z = 19.8 mm` (`Z_belly_roof` to `Z_nose_crown ≈ 34 mm` at `X = 24.85` → ~`14 mm` of vertical fuselage interior available!) and Table-stance nose load share (`0.32–0.41 N`).
- **Gate + negative control:** `G-N14-NLG-EXT` checking (a) NLG body rake `∈ [-2.0°, +2.0°]`, (b) strut centerline straightness (`max |ΔX| ≤ 0.25 mm` from `Z = 3.2` to `Z = 13.0`), (c) Stand visible chrome slider `∈ [3.70, 4.25] mm`, (d) Table-to-Stand axle drop `∈ [3.00, 3.50] mm`, and (e) Table static nose tyre bottom `Z = 0.00 ± 0.15 mm`. *Negative controls:* (1) N12/N13 NLG (`rake +9.3°`, `ΔX = 1.53 mm` crank, `bare 0.07`, `drop 0.00`) → fails all 4 geometry checks by `> 3 mm / > 7°`; (2) straight vertical NLG with `stroke = 0` → fails drop & chrome by `> 3 mm`.

**`S03`. Blocky, oversized WLG white lower fairing slab (`dX = 3.60 mm` at gland, `8.18 / 7.65 mm` full fairing) — views: `owner-N14.png`, `TO2_A6EOC`, `APP2_EKSFO`; station: WLG `X = 167.9, |Y| = 31.14, Z = 7.67..16.70`**
- **Reference vs model (mm):** Real A380 WLG outer shock cylinder emerging below the wing-mounted leg door (`Z ≈ 7.7–10.0 mm`) is a slender round white tube **`Ø ≈ 1.8–2.1 mm`** (`~0.28×` tyre D in `TO2`, `TO3`, `APP2`), with the flat trapezoid fairing door terminating higher up near the wing underside (`Z ≈ 10.0–17.0 mm`). In both N12 (`WL-leg-upper-white`) and N13 (`WL-tube` via `n13_parts.py:w_parts()` `graft`), the white block extends at **`dX = 3.60 mm × dY = 2.85 mm`** all the way down to `Z = 7.674 mm` (`+1.6 mm` / `+80%` too wide fore-aft at the gland!).
- **Why it reads wrong:** Visible right in `owner-N14.png` (`WLG + BLG 2.5×` crop): the WLG reads as a chunky flat white paddle bolted to the wing rather than a slender cylindrical oleo barrel emerging from an upper leg fairing door.
- **Fix (exact numbers, file & function):** In `AirbusA380/scripts/n13/gear/n13_parts.py` (`w_parts()`): clip the `E1` door/brace `graft` below **`Z = 9.80 mm`** (currently unclipped down to `ZG = 7.674 mm`), leaving only the true cylindrical T3 gland barrel (**`Ø 2.80–2.90 mm`** outer diameter around `Ø 1.80 mm` bore = `0.50–0.55 mm` wall) cleanly exposed for `2.1 mm` (`Z = 7.67..9.80 mm`) below the tapered fairing door (`0.90 mm` plate thickness).
- **Printability (0.4 mm nozzle):** Pure vertical cylinder (`Ø 2.85 mm`, wall `≥ 0.50 mm` = 1.25× nozzle width; already the exact geometry of the T3 cylinder core!) printed upright on the gland face. Clipping the lower graft overhang **removes** unnecessary material with zero printability penalty.
- **Gate + negative control:** `G-N14-WLG-BARREL` slicing `WL-tube` & `WR-tube` at `Z = 8.0, 8.5, 9.0, 9.5 mm` (CAD & deposited): cross-section fore-aft `dX ≤ 3.05 mm` (down from `3.60 mm`) and aspect ratio `dX / dY ≤ 1.15` (round cylinder, not a `1.26+` rectangular slab), while deposited bore wall stays `≥ 0.45 mm`. *Negative control:* N12/N13 `WL-tube` (`dX = 3.60 mm` at `Z = 8.0`) → fails by `+0.55 mm`.

**`S04`. Flat, flush, oversized alloy wheel rims (`0.000 mm` dish recess; `+11%` oversized rim Ø) reading as bare two-colour discs — views: `owner-N14.png`, `TO2_A6EOC`, `TO3_A6EDC`; stations: all 22 tyres (WLG, BLG, NLG)**
- **Reference vs model (mm):**
  - Real A380 rims: main 23" (`584 mm`) = **`Ø 2.92 mm`** at 1:200; nose 22" (`559 mm`) = **`Ø 2.79 mm`**. Model N12 & N13: main **`Ø 3.250 mm`** (`+0.33 mm`, `+11.3%` oversized); nose **`Ø 3.100 mm`** (`+0.31 mm`, `+11.1%` oversized).
  - Outer rim recess depth vs tyre outer sidewall: real A380 wheel hubs are deeply dished (`~0.5–0.7 mm` at 1:200) with a prominent central axle cap. Model N12 & N13: **`rim_flush_diff = 0.000 mm`** (completely coplanar flat 2-colour target circle).
- **Why it reads wrong:** In `owner-N14.png` (`2.5×` crops, `board_owner_N14_4row.png`), all 11 visible port tyres look like flat painted grey washers stuck onto black rings ("bare discs for wheels" toy cue), immediately giving away the 3D print in side close-ups.
- **Fix (exact numbers, file & function):** In `AirbusA380/scripts/n13/gear/n10_g1_build.py` / `n10_g1_geom.py` (bogie wheel generator & NLG wheel generator, verified by `n10_g1_tyres.py`):
  1. Reduce outer alloy rim diameter from `3.25 →` **`2.90 mm`** (main) and `3.10 →` **`2.75 mm`** (nose) (exact to real 23"/22" within `0.04 mm`).
  2. Remember all 22 tyres print **outer face down on the build plate (`Z = 0`, axis vertical)**: cut a **`0.36 mm` deep (3 layers @ `0.12 mm`) annular dish groove** from `Ø 2.90 → Ø 1.10 mm` (main) / `Ø 2.75 → Ø 1.05 mm` (nose), leaving a **`Ø 1.10 / 1.05 mm` central hub cap** touching `Z = 0` (or inset `0.12 mm`) so the `0.90 mm` annular span bridges cleanly across 3 layers with ZERO sagging and ZERO supports, creating crisp rim-lip and hub-cap shadows on every wheel!
- **Printability (0.4 mm nozzle):** `0.90 mm` annular bridge at `0.12 mm` layer height prints effortlessly on Bambu P2S; central hub boss `Ø 1.05–1.10 mm` is `> 2.3×` the `0.45 mm` minimum feature limit; zero extra AMS colour swaps (stays on the existing alloy/charcoal bed layers!).
- **Gate + negative control:** `G-N14-WHEEL-DISH` measuring on all 22 CAD + deposited wheels: (a) alloy outer rim `Ø ∈ [2.80, 3.00] mm` (main) / `[2.65, 2.85] mm` (nose), and (b) recessed annular dish depth `≥ 0.30 mm` (minimum 2 deposited layers recessed inside `r ∈ [0.65, 1.30] mm`). *Negative control:* N12/N13 bogie STL (`Ø 3.25 / 3.10 mm`, dish depth `0.000 mm`) → fails both diameter (`+0.25 mm`) and depth (`-0.30 mm`).

**`S05`. N12 flattened/oval lower alloy struts (fixed in N13 run6 — MUST stay fixed in N14) — views: 3/4 & front; stations: WLG & BLG sliders**
- **Reference vs model (mm):** Real A380 main oleo pistons are true cylinders **`Ø ≈ 1.50–1.60 mm`** (`0.30–0.32 m`). Published N12 `WL/BL-leg-lower-alloy` shafts are flattened ovals (`1.45×1.12 mm` tapering to `1.28×0.94 mm` on WLG; `1.90×1.23 mm` on BLG). Unshipped N13 run6 fixed this to true round cylinders (`W Ø 1.49 mm`, `B Ø 1.43 mm` — within `0.07 mm` of real scale!).
- **Why it matters:** Retaining N13's true round `Ø 1.43–1.49 mm` vertical rods in N14 is mandatory; any fallback to N12's flat-printed oval bars restores the flat-tab toy cue.
- **Fix:** Preserve `W["DP"] = 1.49 mm` and `B["DP"] = 1.43 mm` round sliders from `n13_parts.py` (and match with `N["DP"] = 1.45 mm` on NLG).
- **Printability (0.4 mm nozzle):** Already proven printable in N13 run6 (`Ø 1.43–1.49 mm` vertical cylinder = `3.6×` nozzle width).
- **Gate + negative control:** `G-N14-SLIDER-ROUND` checking deposited slider cross-section circularity `d_max / d_min ≤ 1.12` and `Ø ∈ [1.35, 1.60] mm` across the entire exposed slider span on WLG, BLG, and NLG. *Negative control:* N12 `WL-leg-lower-alloy` (`1.28 / 0.94 = 1.36`) → fails circularity by `+0.24`.

**`S06`. Buried BLG upper white cylinder (`0.36 mm` below belly CL in N12; `0.76 mm` in N13) & oversized BLG/WLG lower fork collars — views: `owner-N14.png`, `TO2`, `APP1`, `APP2`; station: BLG `X=184.9, Z=7.5–9.8`**
- **Reference vs model (mm):** In `TO2`, `APP1`, and `APP2` (`raw_gear_grid_5photos.png`), **`~1.0–1.5 mm`** of the white BLG outer shock cylinder + collar clearly protrudes below the fuselage belly silhouette before the `3.72 mm` chrome piston begins. In N12, `BL-leg-upper-white` ends at `Z = 7.927` (`0.36 mm` below belly CL `8.29`); in N13, `BL-tube` ends at `Z = 7.527` (`0.76 mm` below belly CL, better!) — **but** because N13 kept `BL-fork` top `0.20 mm` below `ZG` (`Z = 7.327`), extending `2.40 mm` gave only `2.60 mm` chrome!
- **Why it reads wrong:** If you leave `BL-tube` buried inside the belly, the silver piston looks like it pokes straight out of a hole in the fuselage; if you lower `BL-tube` without trimming `BL-fork`'s tall static collar (`Z = 7.327`), you steal chrome length!
- **Fix (exact numbers, file & function):** Keep `BL-tube` gland collar cleanly visible at **`Z = 7.40–7.55 mm`** (`0.75–0.90 mm` below belly CL, `2.3–2.4 mm` below local belly skin at `Y = ±13.16`, `Ø 2.80 mm` cylinder + `Ø 3.20 × 0.35 mm` gland ring — already cleanly sculpted in `n13_parts.py:b_parts()`!) **AND** lower `BL-fork` upper static collar cut in `n13_parts.py:fork()` (`LINK_DZ` from `0.20` to **`0.85 mm`**, or lower the non-structural link cap to `Z = 6.60 mm` at static) + set **`B["STROKE"] = 3.00 mm`**. Result: `~0.85 mm` visible white BLG gland below belly CL **AND** **`3.70–3.85 mm`** visible chrome slider (exact match to all 5 photos!).
- **Printability (0.4 mm nozzle):** `Ø 2.80 mm` cylinder + `0.35 mm` gland collar already sliced & passing in N13 `b_parts()`. Note on torque links across the sliding chrome gap: **do NOT add separate or thin (`< 0.45 mm`) V-scissor links across the sliding travel** — a solid link bridging gland-to-fork would lock the captive oleo solid, and tiny articulated links cannot print on a `0.4 mm` nozzle. Express the lower yoke/BTA cue cleanly on the stationary fork below the slider (`≥ 0.60 mm` ribs).
- **Gate + negative control:** `G-N14-BLG-GLAND` checking `BL-tube` gland bottom `Z ∈ [7.30, 7.60] mm` (protruding `0.70–1.00 mm` below belly CL `8.29`) AND simultaneous extended bare chrome `∈ [3.55, 3.90] mm`. *Negative control:* N12 `BL-leg-upper-white` (`Z_bot = 7.927`, `0.36 mm` protrusion, `0.20 mm` chrome) → fails both checks.

**`S07`. Outboard main-gear track bias (`+0.50 mm`/side WLG, `+0.50–0.60 mm`/side BLG vs Airbus AC) & known `-0.93 mm` aft-belly low error — views: front, underside, `APP1/APP2`, `owner-N14.png`**
- **Reference vs model (mm):**
  - Airbus AC §2.2.0 tracks: **WLG `62.28 mm` (`|Y| = 31.14`)**, **BLG `26.32 mm` (`|Y| = 13.16`)**. N12/N13 bogie centerlines sit at **WLG `63.28 mm` (`+1.00 mm` total / `+0.50 mm`/side)** and **BLG `27.52 mm` N12 / `27.32 mm` N13 (`+1.20 / +1.00 mm` total)** because the fork eye shifts the bogie `0.44–0.60 mm` outboard of the strut centerline.
  - Known aft-belly low error (`AirbusA380/REVIEW.md`: `-0.93 mm` over `X = 200–290`, up to `~1.0–1.3 mm` near `X = 193–200` on `APP1/APP2` overlays) reduces projected BLG rear-tyre daylight gap in side/port views by `~0.8–1.0 mm`.
- **Why it reads wrong:** In front/three-quarter views the main tracks sit slightly wide (`+1.0 mm` total), and in broadside views the low aft belly visually compresses the daylight space above the BLG rear wheels — making an under-extended BLG (`B 2.40`) look tighter than its CAD stroke suggests.
- **Fix (exact numbers, file & function):** (a) Do **not** churn the P1F/P2 airframe fuselage loft in N14 (out of N14 scope; keep `-0.93 mm` belly bias documented and compensated by targeting **`B["STROKE"] = 3.00 mm`** so projected broadside gap lands squarely inside `3.0–4.0 mm` despite the low aft belly); (b) if fork geometry is rebuilt for the axis-vertical socket fix (`n13_parts.py:fork()`), centre the fork-to-bogie Y offset `0.45 mm` inboard on WLG and `0.50 mm` inboard on BLG to bring tracks to **`62.3 ± 0.3 mm` (W)** and **`26.3 ± 0.3 mm` (B)** (defer only if bogie cheek clearance against the fork paddle blocks it — verify before moving!).
- **Printability (0.4 mm nozzle):** Pure Y-shift of the fork paddle/eye within existing wall thicknesses (`≥ 0.80 mm`), zero new features.
- **Gate + negative control:** `G-N14-TRACK` checking WLG bogie midpoint `|Y| ∈ [30.9, 31.65] mm` (target `31.14`, N13 baseline `31.64` logged if unchanged) and BLG `|Y| ∈ [13.0, 13.70] mm` (target `13.16`), plus `G-N14-BLG-GAP` verifying projected port broadside (`APP2` & `owner-N14` cams) BLG rear-tyre daylight gap `≥ 2.50 mm` above belly CL / `≥ 4.10 mm` 3D below local belly. *Negative control:* N12 (`owner-N14` CL gap `-0.35 mm`, 3D `1.34 mm`) → fails by `> 2.7 mm`.

**`S08`. Stand swan-neck visual overlap behind port BLG front tyre at `owner-N14.png` — view: `owner-N14.png` (`WLG + BLG + Stand 2.5×`)**
- **Reference vs model (mm):** `stand-s4a [Stand]` upper swan neck (`Y = ±5.43 mm`) has ample physical 3D clearance from BLG (`4.62 mm` in N12, **improving to `5.06 mm`** at `B = 3.00 mm` in N14), **but** from the owner's low port-side viewing azimuth (`owner-N14.png`), the pale white swan neck passes directly behind the port BLG front tyre, visually crowding the BLG front wheel against the stand.
- **Why it reads wrong:** In N12 (`board_owner_N14_4row.png` Row 1), the compressed BLG front/mid tyres visually merge into the bright white stand neck; lowering BLG by `3.00 mm` (Row 4) separates the tyres cleanly from the fuselage belly and breaks most of the visual tangency, though the neck remains visible behind the BLG front tyre.
- **Fix (exact numbers, file & function):** Keep `stand-s4a` unchanged in N14 (simple, zero stand-reprint cost, physical clearance already improves `+0.44 mm` to `5.06 mm`!). Confirm visually on a matched `owner-N14.png` render once `W 3.20 / B 3.00 / N 3.30` are built; only if the owner specifically requests stand relocation later would the neck entry shift `~6 mm` aft of BLG.
- **Printability:** N/A (existing passing white stand reused).
- **Gate + negative control:** `G-N14-STAND-CLR` verifying minimum 3D mesh distance from all 4 extended main bogies + extended NLG to `stand-s4a` `≥ 4.50 mm` and stand-base Z clearance `≥ 30.0 mm`. *Negative control:* translate BLG `5.5 mm` toward neck (`+Y/-X`) → minimum distance drops `< 0.0 mm` (collision) and gate fails.

---

## 7. Three Largest Remaining Differences (Before Any Verdict)

Comparing the **published model (`AirbusA380.blend`, N12 `b2879afd`)** — and noting where **unshipped N13 run6 (`g8b`)** still sits — against the 5 real A380 reference photographs at matched cameras:

1. **NLG completely static, cranked (`34.6°`), and forward-raked (`+9.3°`) in BOTH N12 and N13 run6 (`S02`):** visible chrome slider **`0.07 mm` vs `3.95 mm` real (`-3.88 mm`)**, axle drop **`0.00 mm` vs `+3.11..+3.30 mm` real (`-3.11..-3.30 mm`)**, upper rake **`+9.3°` vs `-0.2°` real (`+9.5°`)**.
2. **BLG static in N12 and still `1.12 mm` short on visible chrome in N13 run6 (`S01`, `S06`):** visible chrome slider **`0.20 mm` (N12) / `2.60 mm` (N13) vs `3.72 mm` real (`-3.52 / -1.12 mm`)**; `owner-N14.png` rear-tyre gap **`-0.35 mm` CL overlap (N12)** vs **`+2.58 mm` CL / `4.55 mm` local (`3.00 mm` target)**; `APP2` broadside gap `0.76 mm` (N12) / `3.15 mm` (N13) vs **`4.24 mm` real**.
3. **WLG static in N12 and still `0.79 mm` short on visible chrome (+ `1.52 mm` oversized fork collar, `3.60 mm` blocky white lower fairing, and `0.42°` WR print-tilt miss) in N13 run6 (`S01`, `S03`):** visible chrome slider **`0.20 mm` (N12) / `2.90 mm` (N13) vs `3.69 mm` real (`-3.49 / -0.79 mm`)**, axle drop **`0.00 mm` (N12) / `+2.70 mm` (N13) vs `+3.32 mm` real (`-3.32 / -0.62 mm`)**.

*(Secondary open shape differences: flat `0.000 mm`-flush oversized wheel rims `+0.31/+0.33 mm` (`S04`); `+0.50–0.60 mm/side` outboard main track offset & `-0.93 mm` aft belly low error (`S07`).)*

**Review stance (Round 1):** **REJECT** both published N12 (`b2879afd`) and an unmodified N13 fork-only reship (`W 2.70 / B 2.40 / N 0.00`). Shipping N14 requires meeting the sourced 5-photo target bands in §5 (**WLG stroke `3.00–3.40` / bare `3.45–3.85 mm`**, **BLG stroke `2.80–3.20` / bare `3.55–3.90 mm`**, **NLG straight vertical `0° ± 2°` stroke `3.00–3.50` / bare `3.70–4.25 mm`**), fixing the sideways fork joint tilt, trimming the blocky `3.60 mm` WLG lower white slab (`S03`), and dishing the 22 flat wheel rims (`S04`).
