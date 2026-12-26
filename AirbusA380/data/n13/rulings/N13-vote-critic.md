# N13 Plan Challenge — Shape Critic Votes (`S13/N13-lead-ruling.md`)

- **Role:** `aircraft-shape-critic` (read-only audit against published N12 `cee0dadf`, `n10_g1_geom.py`, 5 matched airborne photos, and solved `owner_n13_cam.json`).
- **Overall stance:** The ruling's core direction — captive free-sliding oleos at `W ~2.70 / B ~2.40–2.55 / N ~2.80` with P1F body receivers, `10°` pitch, static Table stance, and display-only z-fighting cleanup — **will produce a visibly photo-correct result at `owner-N13.png`**. However, **seven sections (`R1, R2, R3, R5, R7, R8, R10`) contain concrete geometric contradictions or gate holes** verified directly on `cee0dadf` that must be amended before builders lock geometry.

---

## Vote Summary (`R1–R11`)

| Section | Vote | Core Issue / Basis |
|---|---|---|
| **R1** | **AMEND** | `capture ≥ 0.20/side` over `piston + 0.30` forces chamber OD `≥ 3.54/3.49`, contradicting `OD 2.85/2.80`; `W L ≥ 2.30` yields `7.43°` cocking (`> R3 4.5°`). |
| **R2** | **AMEND** | `B = 2.40 ± 0.15` upper bound (`2.55`) fails `S-HEIGHT` (`40.458 < 40.50`); lower bound (`2.25`) leaves `0.024 mm` margin on `3.50` belly gap. |
| **R3** | **AMEND** | `4.5°` pitch-plane cocking can push BLG (`+2.14°` world) to `−2.4°` **rear-low**; `BOGIE-DIR` must be checked at the gravity-cocked leg angle. |
| **R4** | **AGREE** | Local P1F receivers + `G-REROUTE` + byte-identical P1A/P2/P3 preserve validated airframe contours. |
| **R5** | **AMEND** | Mistakes N12's white upper cylinder (`cyl = 1.70`, `n10_g1_geom.py:68`) for the chrome piston (`pis = 1.12`); `Ø 1.70` piston forces a `Ø 3.05+` nose club fatter than BLG; `NTL` (`up s=4.28`) bridges `s_gland = 3.41`. |
| **R6** | **AGREE** | `10.00°` pitch matches FCTM lift-off (`0.14°`); `+0.50` stand fallback is shape-clean if triggered. |
| **R7** | **AMEND** | Three gate holes: undefined endpoints for `exposed alloy piston`, missing visible-OD / round-piston bounds, and `G-PHOTO-POS` passes a stubby `+1.55 mm` stroke on noisy `R2.6-1` picks. |
| **R8** | **AMEND** | `fore-white` has `18,193` straddling border polygons up to **`21.425 mm`** long (`1,625` up to `13.00 mm` on cowls, `368` on fin): deleting white faces with "no vertex moved" either leaves ragged z-fighting or rips holes. |
| **R9** | **AGREE** | Correct scope discipline for N13; log `S13-03` fence tab and `S13-04` aft belly droop as top N14 deferrals. |
| **R10** | **AMEND** | F3 floor (`B ≥ 2.10`) fails R7's own `G-VIS-OWNER` (`BLG` belly gap `3.378 < 3.50`, drop `10.27 < 10.5 px`). |
| **R11** | **AGREE** | Sound builder sequence once R1/R3/R5/R7/R8 amendments are applied immediately (especially R8 before step 3 deletes faces). |

---

## Detailed Votes, Counterexamples & Exact Amendments

### R1 — Mechanism: **AMEND**
- **Strongest counterexamples (geometry & likeness):**
  1. **Tube OD contradiction (`OD 2.85 / 2.80` vs `capture ≥ 0.20/side`):** R1.1 sets visible piston `Ø 1.50 W / 1.45 B` and R1.2 sets throat bore `piston + 0.30 = 1.80 W / 1.75 B`. A keyed head capturing `≥ 0.20/side` over a `1.80/1.75` throat must be `≥ 2.20 W / 2.15 B` wide; adding `0.15/side` chamber clearance gives chamber width `≥ 2.50 W / 2.45 B`; adding `0.52 × 2` walls forces chamber OD **`≥ 3.54 W / 3.49 B mm`** — **`+0.69 mm` larger than R1.2's `2.85/2.80`!** Real A380 WLG white outer cylinder measured on `TO3_A6EDC` (`13.8 px/mm`) and `APP2_EKSFO` (`8.21 px/mm`) is **`2.25–2.44 mm`** (`0.45–0.49 m`). While `2.85/2.80` (`+17–27%`) is an acceptable ceiling against `+12–14 px` of drop, flaring the visible lower white barrel to `Ø 3.54 mm` (`+57%` real, `+65%` N12) turns the leg into a toy pillar.
  2. **W bearing spacing contradicts R3 cocking:** R1.4 sets `W L ≥ 2.30` with R1.2's `0.15/side` clearance, allowing free cocking `atan(0.30 / 2.30) = 7.43°` — violating R3's `≤ 4.5°` limit and shifting the W axle laterally by `~1.1 mm` (`5.5 px`).
- **Exact amendment:**
  1. Cap **visible lower white barrel OD at `≤ 2.85 W / ≤ 2.80 B mm`** below the wing/belly fairing. Any wider chamber for the `≥ 0.20/side` retention head must either sit **hidden** above the fairing/inside the bay/receiver, OR use a stepped-down flat-sided throat/neck narrower than the visible `1.50/1.45` piston so the visible white cylinder never exceeds `2.85/2.80`.
  2. Raise R1.4 **`W L ≥ 3.85 mm`** (required depth `2.70 + 3.85 + 0.60 = 7.15 mm`, easily inside W's `10.20 mm` gland-to-land!), bringing W free cocking down from `7.43°` to `4.46°` (`3.5°` at deposited `g = 0.12`).
  3. Confirmed safe on `cee0dadf`: lowering B gland to `Z = 7.527` at `OD 2.80` leaves `1.093 mm` 3D bogie clearance and `0.527 mm` vertical clearance above tyres at Table stance (`W` at `7.674, OD 2.85` leaves `1.474 mm` 3D / `0.674 mm` Z).

### R2 — Strokes: **AMEND**
- **Strongest counterexample:**
  - At `owner_n13_cam.json`, **`W 2.70 / B 2.40` IS clearly visible and photo-believable** (`+13.8 / +11.7 px` hub drop; 3D BLG-rear-tyre-to-belly gap jumps `2.77×` from **`1.327 mm → 3.671 mm`**; `W 2.70` matches `APP2_EKSFO` `2.69` and `AC` `2.66` to `0.04 mm`).
  - **However, `B = 2.40 ± 0.15` collides with `S-HEIGHT ≥ 40.50` inside its own tolerance band:** at legal deposited `s_B = 2.55 mm`, the `BL −7°` witness is `42.97 − 2.55 × cos(9.859°) = 40.458 mm < 40.50 mm` (**FAILS `S-HEIGHT`**!). Conversely, at legal lower bound `s_B = 2.25 mm`, BLG belly gap drops to **`3.524 mm`** (`0.024 mm` above R7's `3.50 mm` cliff), and `B 2.40` sits `0.30–0.72 mm` below every airborne photo (`TO4 +2.69–2.83`, `TO2 +2.92–3.21`, `APP2 +3.12`) and FCTM `13.5°` (`13.47°` at `+2.70`).
- **Exact amendment:**
  - Keep `W = 2.70 ± 0.15` and `N = 2.80 ± 0.15`.
  - For `B`, either **(a) pre-authorise R6's `+0.50 mm` stand column** to target **`B = 2.55 ± 0.10 mm`** (`BL −7°` witness `40.96 mm`, belly gap `3.82 mm`, within `0.14 mm` of `TO4` and `0.10°` of FCTM `13.5°`), **or (b) if keeping `s4a` untouched**, tighten `B` to asymmetric **`2.40 +0.08 / −0.10 mm`** (`[2.30, 2.48]`) so no legal `G-STROKE` deposit fails `S-HEIGHT` (`≥ 40.53 mm`) or `BLG_belly_gap` (`≥ 3.57 mm`).

### R3 — Compression, retention and seating: **AMEND**
- **Strongest counterexample:**
  - Allowing `≤ 4.5°` free cocking tilt in the X-Z pitch plane skews the lower leg (and bogie stop pads mounted on it) directly in pitch. Because BLG hangs at **`+2.14°` front-low** in world frame, **`4.5°` of cocking shifts BLG world attitude anywhere from `−2.4°` (REAR-LOW!) to `+6.6°` nose-down**, and WLG from `+3.3°` to `+12.4°`! Under gravity with CoM forward of the pin, the slider sits hard against the forward cocking stop on the stand — so `BOGIE-DIR` evaluated only at `0°` vertical leg misses the real hung attitude.
- **Exact amendment:**
  - Evaluate `BOGIE-DIR` and `G-STOP` at the **gravity-cocked leg angle** (`± atan(2g/L)` in the pitch plane), requiring `BLG` to remain strictly **front-low / near-level (`≥ +0.5°` world)** and `WLG` within `[+5.0°, +12.0°]` world under worst deposited clearance. Pair with `L_W ≥ 3.85` (R1) so actual deposited pitch-plane cocking stays `≤ 3.5–4.5°`.

### R4 — Body receiver in P1F: **AGREE**
- Strict locality inside the two receiver boxes + `G-REROUTE` + byte-identical P1A/P2/P3 protects every validated N11/N12 airframe shape while solving the B depth ceiling honestly.

### R5 — Nose: **AMEND**
- **Strongest counterexample:**
  - R5 writes *"Piston Ø 1.70 → keep 1.70 round."* Direct read of `n10_g1_geom.py:68` proves **`cyl = 1.70`** is the **white upper outer cylinder**, whereas the **alloy chrome piston is `pis = 1.12 mm`** (`0.224 m` full size, matching `TO3_A6EDC` and `TO2_A6EOC`!). Making the nose chrome piston `Ø 1.70 mm` makes it **fatter than both WLG (`1.50`) and BLG (`1.45`) main pistons**, and forces the white NLG barrel to `Ø 3.05–3.75 mm` (`0.61–0.75 m` — **larger than the 6-wheel BLG strut!**), turning the nose gear into a grotesque toy club.
  - Additionally, `n10_g1_geom.py:72` places N12's solid alloy torque link `NTL` from `s = 1.05` up to **`s = 4.28`**, crossing above `s_gland = 3.41` (`collar` `3.785..5.285`). Sliding the lower leg `2.80 mm` without revising `NTL` either collides with the gland barrel or leaves an unattached upper link hanging in space.
- **Exact amendment:**
  - Set NLG round chrome piston to **`Ø 1.12–1.20 mm`** inside a white outer barrel **`≤ Ø 2.45–2.50 mm`** (matching the existing `Ø 2.00` collar profile, never `> 2.50 mm`).
  - Terminate `NTL` cleanly below `s_gland` (`s_max ≤ 3.30`, riding with the lower leg clear of the barrel over `0..2.80`), or omit the upper scissor arm so it never bridges the sliding gland.
  - Keep `F2` static nose strictly as a disclosed fallback (noting the `+2.88 mm` full-side nose deficit if invoked).

### R6 — Pose and stand: **AGREE**
- `10.00°` pitch matches Airbus FCTM lift-off (`~10°`) and preserves the P1F socket. If `S-HEIGHT` (or an amended `B = 2.55`) triggers the `+0.50 mm` stand column, belly height `55.77 ≤ 56.50` keeps the `626d075` stance proportions clean.

### R7 — Gates and controls: **AMEND**
- **Three concrete counterexamples:**
  1. **`G-VIS-OWNER` `exposed alloy piston W ≥ 3.9, B ≥ 3.6 (mm and px)` has undefined endpoints:** Measuring down to `Z = 5.40` fork foot (`n10_g1_geom.py:40`, N12 span `2.27 W / 2.53 B`) lets a failed stubby stroke **`+1.70 W / +1.50 B`** PASS (`3.97 ≥ 3.9` and `2.53 − 0.40 + 1.50 = 3.63 ≥ 3.6`)! Conversely, measuring *only* un-occluded rendered alloy pixels above the near tyres at `owner_n13_cam` makes a **compliant `W 2.70 / B 2.40` build FAIL** because the near tyres occlude the bottom `~1.0–1.5 mm` of the piston (`~2.7–2.9 mm` un-occluded above tyres)!
  2. **`G-VIS-OWNER` omits anti-toy-column & roundness bounds:** A build that flares the visible white barrel to `Ø 3.55 mm` or keeps N12's flat `1.41 × 0.94 mm` oval piston passes every R7 clause.
  3. **`G-PHOTO-POS` passes a stubby `+1.55 mm` stroke:** On N12's `R2.6-1` 8-hand mean (`+2.17 mm`, `N13-def.md` D03), a `+1.55 mm` stroke gives `|mean| = 0.62 ≤ 1.0 mm` AND improvement `1.55 ≥ 1.5 mm` (PASS!), despite being `1.1–1.3 mm` short of real lift-off; moreover, `R2.6-1` carries `25 px` camera RMS and a `−1.11 mm` `TO4 WL` outlier.
- **Exact amendment:**
  1. Split `G-VIS-OWNER`'s piston clause into two unambiguous bounds:
     - **3D cylindrical bare piston** (gland bottom plane to top of wide lower yoke shoulder `Z_yoke = 6.00 − s`): **`W ≥ 4.10 mm` (N12 `1.67`), `B ≥ 3.70 mm` (N12 `1.93`)**;
     - **Rendered un-occluded alloy column height** directly above the near tyre rim along the leg axis at `owner_n13_cam` (`1517 × 345`): **`W ≥ 12 px`, `B ≥ 10 px`** (N12 `≤ 2 px` FAILS).
  2. Add to `G-VIS-OWNER`: **`visible_upper_OD ≤ 2.85 W / 2.80 B`** below the wing/belly fairing and **`piston_aspect dX/dY ∈ [0.95, 1.05]`** (neg-ctrl: N12 oval `1.50` and a `Ø 3.50` white barrel both FAIL).
  3. Tighten `G-PHOTO-POS`: `R2.6-1` 8-hand **`|mean| ≤ 0.60 mm` and improvement `≥ 2.0 mm` vs N12** (so `+1.55 mm` FAILS), **plus** a **local-datum belly-to-axle check** on level beam-side `APP2_EKSFO` (`W` and `B` pivot drop below belly CL within `±0.80 mm` of `7.49 W / 7.91 B mm`; N12 fails at `−2.69 / −3.12 mm`).

### R8 — Blend z-fighting (display only): **AMEND**
- **Strongest counterexample (measured directly on `cee0dadf`):**
  - Auditing vertex-to-patch distances of every polygon on `cee0dadf`'s white shells against the overlapping colour patches finds massive **straddling border triangles** that are partly under a colour patch (`d ≤ 0.01 mm`) and partly outside on white skin (`d > 0.10 mm`):
    - `fore-white` vs `fore-charcoal`: **`18,193` straddling polygons**, max edge length **`21.425 mm`**!
    - `GP7270-OutL-1` vs `GP7270-OutL-3`: **`1,625` straddling polygons**, max edge length **`12.997 mm`**!
    - `aft-white` vs `aft-red`: **`368` straddling polygons**, max edge length **`1.371 mm`**!
  - Implementing R8's primary method (*"delete white faces under colour patches, no vertex moved"*) fails both ways: keeping straddling faces leaves ragged z-fighting halos around `"MERIDIAN"`, every window, `"380"`, and every intake lip (failing `G-NO-ZFIGHT`); deleting straddling faces tears **`1.4–21.4 mm` triangular HOLES** into the fuselage and cowls!
- **Exact amendment:**
  - **Promote the display-copy `+0.02 mm` outward normal offset on secondary colour shells** (`aft-red`, `*-charcoal`, nacelle alloy lip rings) + viewport `clip_start = 1.0 mm` to the **primary R8 method** (zero holes, `0.02 mm = 0.10 px` visually invisible at every camera, zero modification to print meshes), **OR** if deleting white faces is preferred, require an **exact boolean knife-split** along colour borders first and replace R8's *"no vertex moved"* derivation gate with a `0.000 mm` Hausdorff surface-distance check against the print collection.

### R9 — Scope and caps: **AGREE**
- Freezing P1A, P2, and P3 keeps N13 focused and low-risk. Confirm no decorative main torque links are added this round (a floating fixed half-link above a 4 mm extended chrome rod reads worse than clean chrome).

### R10 — Ordered fallbacks: **AMEND**
- **Strongest counterexample:**
  - F3 allows shipping `B` down to `2.10 mm`, asserting that `< 2.10` is where `G-VIS-OWNER B` fails. Direct 3D measurement on `cee0dadf` shows that at **`B = 2.10 mm`**, `BLG` rear-tyre-to-belly 3D gap is **`3.378 mm < 3.50 mm`** and screen drop at `owner_n13_cam` is **`10.27 px < 10.5 px`** — so **`2.10..2.24 mm` ALREADY fails `G-VIS-OWNER`!**
- **Exact amendment:**
  - Raise F3's no-go floor to **`B < 2.25 mm`** (matching R7's `2.25 mm / 10.5 px / 3.50 mm` belly gap).
  - On **F1 (hand-set)**: visually identical to F0 on the stand (accepted) strictly provided `G-SEAT-SEQ` (automatic table compression to 22 tyres) and `G-RETAIN` remain passing.

### R11 — Builders and time boxes: **AGREE**
- Sequence is sound. Pass the R8 straddling-triangle audit (`18,193` straddling faces on `fore-white`) to the fresh display builder **immediately** so step 3 does not waste 45 minutes discovering holes from naïve face deletion.

---

## MISSING (Shape Items Ignored by the Plan)

1. **Level beam-side local-datum photo gate (`APP2_EKSFO`):** Unlike `TO2/TO4` (`13–25 px` PnP RMS), `APP2_EKSFO` (`grid_APP2_EKSFO_main.png`) has `0.3%` nose-to-main scale consistency and gives direct belly-CL-to-axle reference drops (`W 7.49 mm`, `B 7.91 mm`, `N 12.58 mm`) free of camera roll skew — add to `G-PHOTO-POS`.
2. **Explicit N14 disclosure queue for top visible non-gear cues in `owner-N13.png`:** `S13-03` (the blocky **`+3.5–4.0 mm` square aft tab** on the `3.00 mm`-root wingtip fence, #2 most obvious toy cue in `owner-N13.png`) and `S13-04` (`−0.93 mm` aft belly-fairing droop directly behind BLG) should be named explicitly in the N13 README / handoff as the next shape batch.
