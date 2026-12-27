# N14 Plan Challenge — Aircraft Shape Critic Vote

**Vote:** **`ACCEPT-WITH-CHANGES`** (3 targeted, measured changes below)
**Target ruled document:** `S14/N14-lead-ruling.md`
**Independent verification evidence:** `R14/critic/verify_ruling_n14.py`, `R14/critic/predict_n14_ruling_residuals.py`, `R14/critic/board_ruling_challenge.png` (exact 3D BVH clearance sweeps + matched-camera renders of the full ruled N14 package and the `F-N1` fallback at `owner_n14_cam.json`, `RMS = 3.19 px`).

---

## 1. Will `owner-N14.png` and the 5 Photos Read the Gear as Correctly Positioned?

- **YES — IF full ruled N14 ships (Mains + Vertical NLG, `board_ruling_challenge.png` Row 2):**
  Every visible gear metric at the owner camera (`3.53–3.72 px/mm`) and across all 5 reference photos (`TO2`, `TO4`, `TO3`, `APP1`, `APP2`) moves from glaring `3.1–3.9 mm` (`11–14 px`) static errors to **`≤ 0.34 mm` (`≤ 1.3 px`)** from the 5-photo medians. Clipping the WLG lower white slab at `Z = 9.80` (`R3`) exposes a clean cylindrical shock barrel (`Ø 2.85 mm`), re-centring the forks (`R2.1`) nails Airbus AC tracks (`W 31.14` exact, `B 13.06` within `-0.10 mm`), the `2.60 mm` yoke boss sits unobtrusively between the dual tyres (`1.15 / 1.45 mm/side` clear), and the vertical `X = 24.85` nose gear turns the front silhouette from a crooked toy caster into a climbout A380.
- **NO — IF `F-N1` (static N12 nose) ships silently (`board_ruling_challenge.png` Row 3):**
  Next to tall, vertical, gleaming mains, the unchanged static N12 nose (`0.07 mm` slider, `0.00 mm` drop, `+9.3°` rake, `34.6°` kink) jumps out immediately in the left foreground of `owner-N14.png` (`-3.88 mm / -13.71 px` chrome, `-3.11 mm / -10.99 px` drop). `F-N1` cannot ship without explicit owner sign-off.

---

## 2. Predicted Residual per Gear at `owner-N14.png` (mm and px vs 5-Photo Medians)

Local body-`-Z` scales at `owner_n14_cam.json` (`1423×457`, `RMS 3.19 px`) at N14 re-centred tracks: **WLG `3.717 px/mm`**, **BLG `3.616 px/mm`**, **NLG `3.534 px/mm`**. *(Note: `stand +0.70` lifts the entire aircraft uniformly by `2.48–2.60 px` in frame with zero relative airframe-to-gear shift; `R2.1` track shifts move projected hubs by `≤ 0.09 px`.)*

| Gear | Metric | Ruled N14 | 5-Photo Median (Band) | **Predicted Residual (mm)** | **Owner-Cam Residual (px)** | Status |
|---|---|---:|---|---:|---:|---|
| **WLG** | Visible chrome (`R1`) | `3.70` | `3.69` (`3.45–3.77`) | **`+0.01 mm`** | **`+0.04 px`** | Dead-on |
| **WLG** | Axle drop (`R1`, `W=2.98`) | `2.98` | `3.32` (`2.22–3.92`) | **`-0.34 mm`** | **`-1.26 px`** | Inside 5-photo spread |
| **WLG** | *Fallback `F1` (`W=2.70`)* | `2.70` | `3.32` (`2.22–3.92`) | **`-0.62 mm`** | **`-2.30 px`** | **Fails `G-DROP` (`-0.25`)** |
| **WLG** | Yoke top above axle (`R2.2`) | `4.20` | `3.20` (`3.15–3.30`) | **`+1.00 mm`** | **`+3.72 px`** | Disclosed; clean in Row 2 |
| **WLG** | Track `|Y|` (`R2.1`) | `31.14` | `31.14` (Airbus AC) | **`0.00 mm`** | **`0.00 px`** | Exact |
| **WLG** | Bogie attitude (nom. world / body) | `+8.50° / +18.36°` | `+8.9° / +18.8°` | **`-0.4°`** | — | Dead-on |
| **BLG** | Visible chrome (`R1`) | `3.70` | `3.72` (`3.67–3.79`) | **`-0.02 mm`** | **`-0.07 px`** | Dead-on |
| **BLG** | Axle drop (`R1`, `B=2.95` → **`3.05`**) | `2.95` / **`3.05`** | `3.00` (`2.42–4.26`) | **`-0.05` / `+0.05 mm`** | **`-0.18` / `+0.18 px`** | Dead-on |
| **BLG** | 3D rear-tyre belly gap (`|Y|=13.06`) | `4.073` (`2.95`) / **`4.171`** (`3.05`) | `≥ 4.10` (`G-GAP`) | **`-0.027` / `+0.071 mm`** | **`-0.10` / `+0.26 px`** | **`2.95` FAILS; `3.05` PASSES** |
| **BLG** | Projected rear-tyre gap (`owner-N14`, CL / local) | `+2.72 / +4.02` (`B=3.05`) | N12 `-0.30 / +1.00` | **`+3.02 mm` gained** | **`+10.9 px` gained** | Crisp open daylight |
| **BLG** | Track `|Y|` (`R2.1`) | `13.06` | `13.16` (Airbus AC) | **`-0.10 mm`** | **`-0.08 px`** | Pass (`G-TRACK`) |
| **BLG** | Bogie attitude (nom. world / body) | `+2.14° / +12.00°` | `+2.0° / +11.9°` | **`+0.1°`** | — | Exact |
| **NLG** | Visible chrome (`§3`, `N=3.30`) | `3.95` | `3.95` (`3.77–4.32`) | **`0.00 mm`** | **`0.00 px`** | Exact |
| **NLG** | Axle drop (`§3`, `N=3.30`) | `3.30` | `3.11` (`2.00–4.29`; 5/5 @ `3.3`) | **`+0.19 mm`** | **`+0.67 px`** | Dead-on |
| **NLG** | Body rake (`§3`, `X=24.85`) | `0.0°` | `-0.2°` (`-1.3°..+2.5°`) | **`+0.2°`** | — | Exact |
| **NLG** | *Fallback `F-N1` (static N12 nose)* | `0.07` chr / `0.00` drop | `3.95` / `3.11` | **`-3.88` / `-3.11 mm`** | **`-13.71` / `-10.99 px`** | **Visually broken (Row 3)** |

---

## 3. Exact 3D Clearance Audit of the Ruled Geometry (`verify_ruling_n14.py`)

Independent BVH checks on the exact `AirbusA380.blend` airframe and `stand-s4a` meshes after applying `R1 + R2 + R3 + §3`:
1. **BLG 3D rear-tyre belly gap (`R2.1` inboard track `|Y| = 13.06`):** Moving BLG `0.60 mm` inboard of N13 (`-13.66 → -13.06`) puts the inner rear tyre (`Y = -8.47`) under a `0.12 mm` lower belly curve (`Z = 9.26` vs `9.38`):
   - `B = 2.95 mm` → **`4.073 mm`** (**FAILS `G-GAP ≥ 4.10` by `-0.027 mm`**);
   - `B = 3.00 mm` → **`4.122 mm`** (`+0.022 mm` thin margin);
   - **`B = 3.05 mm`** → **`4.171 mm`** (`+0.071 mm` margin; `S-HEIGHT = 40.67 ≥ 40.50`);
   - `B = 3.10 mm` → **`4.220 mm`** (`+0.120 mm` margin; `S-HEIGHT = 40.62 ≥ 40.50`);
   - `F3` (`B = 2.50 mm` at `|Y| = 13.06`) → **`3.631 mm`** (worse than the ruling's `≈ 3.84` estimate by `-0.21 mm`!).
2. **BLG → `stand-s4a (+0.70)`:** At `|Y| = 13.06, B = 2.95..3.10`, 3D neck clearance is **`4.410 mm`** (`tyre Y = -7.91` vs `stand Y = -3.50`) and base clearance is **`34.91–35.05 mm`** — zero collision risk.
3. **WLG (`|Y| = 31.14, W = 2.98`):** Minimum clearance to nearest airframe/nacelle is **`11.596 mm`**; yoke boss clears dual tyres by **`1.150 mm/side`** (`1.450 mm/side` on BLG).
4. **Vertical NLG (`X = 24.85, Y = 0`):** Barrel (`r = 1.28`) clears `N-doors` (`|Y| = 3.44`) by **`2.16 mm/side`**; bay roof is at `Z = 18.70–19.88` with fuselage crown at **`Z = 45.77 mm`** (`23.1 mm` solid headroom above `Z = 22.70` cap!). **Hidden trap found:** the old N12 tilted NLG socket cavity begins at **`X = 26.65 mm`** (`Z = 22.21`), literally **`0.02 mm`** from the aft face of the new `3.56 mm` vertical chamber (`X_max = 24.85 + 1.78 = 26.63 mm`)!

---

## 4. Three Required Changes (Max 3, With Exact Numbers)

1. **`AMEND R1 / F1` — Raise `B` nominal stroke from `2.95` to `3.05 mm` (`LINK_DZ_B = 0.65`, band `[3.00, 3.10]`), and require owner sign-off for `F1` (`W = 2.70`):**
   - `B = 2.95` at `|Y| = 13.06` fails `G-GAP ≥ 4.10` (`4.073 mm`, `-0.027 mm`). Starting at **`B = 3.05 mm`** (`B["FLOOR"] = 13.632`, `LINK_DZ_B = 0.65`, chrome `3.70`) clears `G-GAP` at `4.171 mm` (`+0.071 mm`), keeps `S-HEIGHT = 40.67 ≥ 40.50`, and keeps `G-EXTEND` screen `≈ 2.68 ≥ 2.0`.
   - `W = 2.70` (`F1`) directly fails `G-DROP [2.95, 3.40]` by `-0.25 mm` (`-0.62 mm / -2.30 px` vs 5-photo median) and is literally `G-DROP`'s own negative control — promote `W 2.70` out of silent `F1` selection into **owner-choice-only** alongside `F3`.
2. **`AMEND §3 / F2` — Fix three nose-build traps (`Ø 0.50` pin, `X = 26.65` socket sliver, `F-N1` silent fallback):**
   - Replace the fragile `Ø 0.50 mm` pin / `Ø 0.62` socket (barely 1.25 nozzle widths, and consuming an impossible `0.33° = 0.0069 mm` flatness budget if counted in `G-NLG-RAKE`) with a **coaxial socket collar on the axle yoke (`Ø 1.20` rod bottom seated `≥ 1.0 mm` deep into a `Ø 2.20` yoke socket, `0.50 mm` radial wall)**, and clarify that `G-NLG-RAKE [-2.0°, +2.0°]` measures the continuous vertical slider rod (circular nose wheels have no pitch stop).
   - Explicitly **plug the old N12 tilted NLG socket (`X = 26.6–29.0`) inside `n14_p1f_nose.py`** before cutting the vertical `X = 24.85` receiver (`X_max = 26.63`), eliminating a `0.02 mm` knife-edge sliver wall.
   - Require **explicit owner sign-off** before shipping `F-N1` (static N12 nose, `-3.88 mm / -13.71 px` chrome, Row 3), matching `F3`.
3. **`AMEND §8` Acceptance Board — Add projected BLG daylight gap & visual chrome checks and lock `S04` N15 numbers:**
   - Require the §8 board to report projected BLG rear-tyre daylight gap below belly CL at `owner-N14.png` (**`≥ 2.50 mm / 9.0 px`**, predicted `+2.72 mm / +9.9 px` vs N12 `-0.30 mm / -1.1 px`) and `APP2_EKSFO` (`≥ 3.50 mm`, photo `4.24 mm`), plus visual chrome on the 5 matched photo renders (confirming the `2.60 mm` yoke boss reads cleanly).
   - Record the frozen `S04` N15 rim target (`Ø 2.90` main / `Ø 2.75` nose, `0.36 mm` annular recess around `Ø 1.05–1.10` bed-touching hub) in the deferred residual list.

---

## 5. Item-by-Item Plan Challenge Votes & `MISSING:`

| Plan Item | Vote | Measured Basis |
|---|---|---|
| **§1 `D1–D6`** (Settled definitions) | **AGREE** | Matches `S01–S08` endpoints, fixes the 4° board error, locks critic cameras (`3.19 px` RMS). |
| **§2 `R1`** (W `2.98` / B `2.95`, chrome `3.70`) | **AMEND** | `W 2.98` OK (`-0.34 mm / -1.26 px`); **`B 2.95` fails `G-GAP` (`4.073 < 4.10`)** at `|Y|=13.06` → raise to **`3.05 mm`** (`LINK_DZ_B = 0.65`, gap `4.171`). Gate `W 2.70` behind owner choice (Change 1). |
| **§2 `R2`** (Re-centred fork `dy -0.50/-0.60`, `2.60` yoke boss, round rods, centred stops) | **AGREE** | Solves N13 bed-tangent D-clip (`0.52 / 0.67 mm` walls), nails AC tracks (`31.14 / 13.06`), clears tyres (`1.15/1.45 mm/side`) & nacelles (`11.60 mm`), reads cleanly in Row 2. |
| **§2 `R3`** (`W` lower slab clip at `Z = 9.80`) | **AGREE** | Eliminates `3.60 mm` blocky white slab (`S03`); exposes crisp `Ø 2.85` cylinder at 0 g / 0 swaps. |
| **§2 `R4`** (Defer `S04` dishing → N15, defer belly loft `S07b`) | **AGREE** | Acceptable N14 scope cap; both residuals must stay disclosed on §8 board and `S04` numbers locked for N15 (Change 3). |
| **§3 Nose** (Vertical `X = 24.85`, `3.30` stroke, `3.95` chrome) | **AMEND** | Silhouette dead-on (`0.00 mm / 0.00 px` chrome, `+0.19 mm / +0.67 px` drop); replace `Ø 0.50` pin with coaxial `Ø 2.20` yoke socket, plug old N12 socket (`X = 26.65`), and gate `F-N1` on owner sign-off (Change 2). |
| **§4 Stand** (`s4a + 0.70` column) | **AGREE** | `55.97 ≤ 56.50` belly height, `S-HEIGHT = 40.67 ≥ 40.50` at `B = 3.05`, neck 3D clearance `4.410 mm`, base `35.0 mm`. |
| **§5 Gates & §6 Fallbacks** | **AMEND** | All limits sourced accurately; align `F1 (W 2.70)` and `F2 (F-N1)` with `F3` (owner choice only; no silent ship of gate-failing drops/static nose). |
| **§8 Acceptance Board** | **AMEND** | Add projected `owner-N14` & `APP2` BLG rear-tyre gap and 5-photo visual chrome verification (Change 3). |

**`MISSING:`**
1. **Old N12 tilted NLG socket plug (`n14_p1f_nose.py`):** Raycast confirms the old socket starts at `X = 26.65`, only `0.02 mm` aft of the new vertical NLG chamber (`X_max = 26.63`); plug the old socket cavity before cutting the new receiver.
2. **NLG twin taxi-light housing (`Z = 7.3–8.0 mm`):** Mounted entirely on the **fixed** white outer barrel above `Z_gland = 7.00 mm`, it does **not** cross the sliding interface — retain it (`1.85 × 0.70 mm` printable relief) rather than omitting it under §3's sliding-interface rule.
3. **Owner-cam projected BLG daylight gap check (`≥ 2.50 mm / 9.0 px` below belly CL):** Add to §8 so the exact visual symptom in `owner-N14.png` (`-0.30 mm / -1.1 px` overlap in N12) is proved resolved on the rendered board.
