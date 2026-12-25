# A380-800 (1:200) — Round N12 Shape Critic Review

- **Role:** Independent Aircraft Shape & Detail Critic (read-only on model)
- **Subject:** Published N11 model (`AirbusA380/AirbusA380.blend`, sha `0f02364e…`) vs owner screenshot (`S/owner-N12.png`), official Airbus `A380-AC.pdf` (Dec 01/26, pp. 34, 37, 71–81, 87, 287), and high-resolution real A380-800 photographs solved via 3D camera PnP.
- **Scale:** `1:200` (`5.000 mm = 1.000 m`; `0.200 m = 1.000 mm`).
- **Evidence folder:** `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/critic/`
  - `overlay_n11_on_ac_p34.png` — Vector-registered N11 Table side profile over Airbus `A380-AC.pdf` p. 34 (`FIGURE-2-2-0-991-001-A01`).
  - `pnp_verify_v3_locked.png` & `pnp_results_v3.json` — 3D camera PnP verification across 5 real A380 airborne photos (RMS `0.41%–0.89%` of aircraft length = `0.30–0.65 m` full size).
  - `fine_chrome_sheet_1.png`, `fine_chrome_sheet_2.png`, `grid_fixed_zooms.png` — Pixel-gridded 1:1 gear & chrome-oleo crops.
  - `n11_stand_14p88_tailstrike_side.png` & `n11_owner_angle_tailstrike.png` — N11 Stand renders with tangent runway plane (`Z = 45.422 mm`) showing the `−5.47 mm` tail strike, backwards bogies, and stubby static legs.
  - `ac_p87_crop.png` — Official Airbus `A380-AC.pdf` p. 87 (`FIGURE-2-9-0-991-002-A01`, Landing Gear Maintenance Pits — Necessary Depths).
  - `n10_b14_refs_check.png` & `1st_flight_f_zoom.png` — Audit of the N10 B14 reference photos (`HL7622`, `1st_flight_e/f/g`).

---

## Executive Summary (Verdict: **REJECT** published N11 Stand pose & gear configuration)

The owner's eye on `S/owner-N12.png` (*"not sure that rear gear in the correct configuration, also it does not seem that proportions are correct: at landing and takeoff the plane will hit the ground with the tail"*) is **100% vindicated by measurement**:

1. **Bogie tilt is backwards (S01 — BLOCKER).** Published N11 hangs both WLG and BLG **rear-low** (`−11.3° / −11.2°` world at `14.88°`; `−6.4° / −6.3°` world at `10.0°`, body `+3.58° / +3.73°`). On the real A380-800 — proven across 5 sub-1% RMS PnP-solved photographs — **BOTH** main bogies are trimmed **FRONT-LOW** in body frame, **WLG much more steeply than BLG** (**WLG `+17° to +21°` body; BLG `+10° to +15°` body**). At a **`10°` lift-off pitch**, real **WLG hangs `+7° to +10°` FRONT-LOW in world** while real **BLG hangs nearly LEVEL (`+0° to +2.5°` world)**. Rear-low bogies on an A380 occur **only during gear retraction** (or BTA failure); N10 B14 misapplied an A330/A340 remark from PPRuNe thread `340271`.
2. **Stand pitch (`14.88°`) causes a literal tail strike (S02 — BLOCKER).** `14.88°` exceeds Airbus FCTM tail-strike limits (`11.5°` compressed / `13.5°` extended) and N11's own static tail-strike angle (`12.19°` hung / `12.42°` flat per `S/tailstrike.json`), driving the aft keel at `X = 317.66 mm` **`−5.47 mm` (`−1.09 m` full size)** *below* the lowest BLG tyre (`Z = 39.95 vs 45.42 mm`).
3. **All five legs are compressed to heavy MRW static length — missing `2.3–2.9 mm` of airborne oleo extension (S03 — MAJOR).** Official Airbus `A380-AC.pdf` p. 87 maintenance-pit depths (**NLG `576 mm` = `2.88 mm`**, **WLG `802 mm` = `4.01 mm`**, **BLG `804 mm` = `4.02 mm`** below static ground) and airborne photo chrome measurements (**WLG `3.0–3.8 mm`**, **BLG `3.55–4.00 mm`**, **NLG `4.05–4.45 mm`** exposed chrome) show N11's static legs are short by **`~2.5–2.7 mm` (WLG)**, **`~2.3–2.5 mm` (BLG)**, and **`~2.88 mm` (NLG)**. On N11, the white BLG cylinder gland sits only **`0.35 mm` (`7 cm` full size)** below the belly fairing (`Z = 7.93 vs 8.28 mm`) and **`0.93 mm`** above the tyres, making the 6-wheel truck look jammed into the belly.
4. **Aft belly-fairing bulge / aft-body droop and static squat compound the tail-strike illusion (S04 — MODERATE).** Overlaid on `A380-AC.pdf` p. 34, N11's aft belly fairing & keel (`X = 200–290 mm`) droops **`−0.43 to −0.93 mm` (`max −0.93 mm` at `X = 250 mm`)** with a visible slope kink at `X = 240 mm` (`5.1° → 9.7°`) seen directly in `owner-N12.png`, stealing **`~0.5°`** of tail-strike margin. Overall length, span, fuselage width, tyre diameters, axle spacings (`8.50 / 17.00 mm`), and WLG–BLG stagger (`16.38 mm`) are exact (`0.00 mm` error).

---

## 1. Real A380 Bogie Configuration: Lift-Off vs Approach/Touchdown (WLG & BLG Separately)

### Sign Convention & Camera Registration
- **Bogie tilt $\theta$:** Positive (`+`) = **FRONT-LOW** (front axle lower than rear axle); negative (`−`) = **REAR-LOW** (rear axle lower than front axle).
- **Rigid relation (zero bank):** $\theta_{\text{world}} \approx \theta_{\text{body}} - \alpha_{\text{pitch}}$, where $\alpha_{\text{pitch}} > 0$ is nose-up aircraft pitch.
- **3D PnP Camera Registration:** Solved 7–8 DOF perspective camera (`az`, `el`, `pitch`, `bank`, `dist`, `f_px`, `cx`, `cy`, zero horizon roll) against 9–12 AC p. 34/287 3D airframe landmarks (`nose`, `fin_top_le/te`, `tail_cone`, `nlg_hub`, `wlg_l/r`, `blg_l/r`, `eng1..4_in`). Five primary photos locked to **`0.41%–0.89%` of aircraft length (`0.30–0.65 m` full size)** (`pnp_verify_v3_locked.png`). Every 2D hub-line angle was back-projected through the solved 3D camera at the exact gear 3D station to remove azimuth/elevation foreshortening.

### Reference Photographs (Verified URLs, Licences & PnP Residuals)

| ID | Phase & Airframe | Wikimedia Commons URL | Licence | Size (px) | Solved Camera (`az`, `el`, `pitch`, `bank`) | PnP RMS |
|---|---|---|---|---|---|---|
| **TO2_A6EOC** | Lift-off climb, Emirates A6-EOC (LAX) | https://commons.wikimedia.org/wiki/File:A6-EOC_LAX_(24943436185).jpg | CC BY-SA 2.0 | 4131×2647 | `az 110.5°`, `el −4.9°`, `pitch +11.13°`, `bank −0.78°` | **22.8 px (`0.58%` / `0.42 m`)** |
| **TO4_DAIMA** | Initial climb, Lufthansa D-AIMA (STR) | https://commons.wikimedia.org/wiki/File:A380-800_der_Lufthansa_(D-AIMA)_beim_Start_in_Stuttgart.jpg | Public domain | 2896×1936 | `az 124.9°`, `el −3.6°`, `pitch +9.91°`, `bank +0.09°` | **13.1 px (`0.66%` / `0.48 m`)** |
| **APP1_A6EDA** | Final approach, Emirates A6-EDA | https://commons.wikimedia.org/wiki/File:Airbus_A380-861,_Emirates_JP7279278.jpg | GFDL 1.2 | 1200×810 | `az 110.4°`, `el −3.0°`, `pitch +1.66°`, `bank +0.35°` | **10.7 px (`0.89%` / `0.65 m`)** |
| **APP2_EKSFO** | Landing flare, Emirates A380 (SFO) | https://commons.wikimedia.org/wiki/File:Emirates_Airlines_Airbus_A-380_landing_at_SFO_(30656362291).jpg | CC BY-SA 2.0 | 3565×2377 | `az 106.1°`, `el +2.0°`, `pitch +4.88°`, `bank 0.00°` | **20.8 px (`0.67%` / `0.49 m`)** |
| **TD1_EKSFO** | Touchdown w/ smoke, Emirates A380 (SFO) | https://commons.wikimedia.org/wiki/File:Emirates_Airlines_Airbus_A-380_landing_at_SFO_touchdown_tire_smoke_(30656363591).jpg | CC BY-SA 2.0 | 3413×2741 | `az 105.9°`, `el +2.6°`, `pitch +3.92°`, `bank 0.00°` | **12.6 px (`0.41%` / `0.30 m`)** |
| **TO3_A6EDC*** | Lift-off, Emirates A6-EDC (ZRH) | https://commons.wikimedia.org/wiki/File:Emirates_Airbus_A380-861_-_A6-EDC_-_ZRH_(23183111263).jpg | CC BY-SA 2.0 | 5050×3367 | Starboard-fwd oblique (used for chrome scale only; high oblique bank) | Oleo scale from local tyre Ø |

*\*TO3_A6EDC is used solely for local tyre-referenced chrome oleo length (102–112 px tyre Ø, zero camera-model dependence), not for bogie angle.*

### Measured Real-A380 Bogie Angles (WLG vs BLG Separately; `+` = Front-Low)

| Photo & Phase | Solved Pitch $\alpha$ | WLG World $\theta_w$ | WLG Body $\theta_b$ | BLG World $\theta_w$ | BLG Body $\theta_b$ | Visual Behaviour |
|---|---:|---:|---:|---:|---:|---|
| **TO4_DAIMA** (lift-off / climb) | **`+9.91°`** | **`+11.07°`** (port) / **`+10.40°`** (stbd) | **`+20.98°`** / **`+20.31°`** | **`+1.81°`** (port) / **`−0.71°`** (stbd) | **`+11.72°`** / **`+9.20°`** | WLG clearly **front-low**; BLG **nearly level** in world |
| **TO2_A6EOC** (lift-off / climb) | **`+11.13°`** | **`+7.30°`** (port) / **`+5.86°`** (stbd) | **`+18.43°`** / **`+16.99°`** | **`+0.22°`** (port) / **`−0.87°`** (stbd) | **`+11.35°`** / **`+10.26°`** | WLG visibly **front-low**; BLG **horizontal** in world |
| **APP1_A6EDA** (final approach) | **`+1.66°`** | **`+18.56°`** (port) / **`+17.38°`** (stbd) | **`+20.22°`** / **`+19.04°`** | **`+13.51°`** (port) / **`+13.08°`** (stbd) | **`+15.17°`** / **`+14.74°`** | Both strongly **front-low**, WLG `~5°` steeper than BLG |
| **APP2_EKSFO** (landing flare) | **`+4.88°`** | **`+13.21°`** (stbd, clear) | **`+18.09°`** | **`+6.41°`** (port) | **`+11.29°`** | Both visibly **front-low** right before pavement contact |
| **TD1_EKSFO** (touchdown smoke) | **`+3.92°`** | **`+10.07°`** (stbd) | **`+13.99°`** | **`+1.16°`** (port) | **`+5.08°`** | **Front wheels touch runway first** with smoke; rear wheels still settling (`+0.30 m` WLG / `+0.07 m` BLG) |
| **Real A380 Target @ `10.0°` lift-off** | **`+10.00°`** | **`+8.0°` to `+10.0°` (FRONT-LOW)** | **`+18.0°` to `+20.0°`** | **`+1.0°` to `+2.0°` (LEVEL / SLIGHT FRONT-LOW)** | **`+11.0°` to `+12.0°`** | Signature A380 split: WLG noticeably front-low, BLG nearly horizontal |
| **Published N11 @ `14.88°` stand** | `+14.88°` | **`−11.30°` (REAR-LOW)** | `+3.58°` | **`−11.15°` (REAR-LOW)** | `+3.73°` | **WRONG** — error **`19°–21°` WLG**, **`12°–13°` BLG** |
| **Published N11 @ `10.0°` pitch** | `+10.00°` | **`−6.42°` (REAR-LOW)** | `+3.58°` | **`−6.27°` (REAR-LOW)** | `+3.73°` | **WRONG** — error **`14.4°–16.4°` WLG**, **`7.3°–8.3°` BLG** |

### Why N11's `−6.3°` Rear-Low Is Wrong (and How N10 B14 Erred)
1. **Direct answer to Brief Q1:** **No.** At a `10°` lift-off pitch, N11's rear-low `−6.3°` is **inverted** relative to the real A380: WLG should be **`+8° to +10°` front-low** (not `−6.4°` rear-low — a **`14°–16°` error**), and BLG should be **`+1° to +2°` essentially level** (not `−6.3°` rear-low — a **`7°–8°` error**).
2. **Landing look:** Because approach pitch is only `+1.5° to +2.5°` (flaring to `+4° to +5°`), the same front-low body trim puts **both** bogies dramatically **front-low** to the eye (**WLG `+18°` approach / `+13°` flare; BLG `+13°–15°` approach / `+6°–8°` flare**). At touchdown (`TD1_EKSFO`), the **front axles contact the runway first** (visible tyre smoke under the front wheels while the rear wheels are still in the air) and the truck rotates flat onto the pavement.
3. **Root cause of the N10 B14 error:**
   - **Misread technical source:** PPRuNe thread `340271` (*"A380 Landing gear"*, cited in N10 B14) specifically states that **"tail down"** applies to the **A330/A340** wing gears; in the exact same post it states that on the **A380** the bogies are positioned **nose-down (front-low)** by the extended pitch trimmer, and **nose-up (rear-low) occurs ONLY during retraction** (or in a BTA/pitch-trimmer failure case).
   - **Non-diagnostic N10 photos (`n10_b14_refs_check.png`, `1st_flight_f_zoom.png`):** `HL7622` is **still rolling on the runway rotating** (main wheels flat on the asphalt); `1st_flight_f` (`2272×1704`) has the aircraft only `~350 px` wide with severe motion blur where the bogie orientation is unreadable (`< 25 px` across the whole truck).

---

## 2. Airborne Oleo Extension: Real A380 vs Published N11 Static Legs

### Independent Proof A — Official Airbus `A380-AC.pdf` p. 87 (`FIGURE-2-9-0-991-002-A01`)
Airbus specifies exact **minimum zero-clearance pit depths below the static ground plane** required to extend/retract each landing gear on the ground (`ac_p87_crop.png`):
- **NLG extension/retraction depth:** **`576 mm`** (`2.88 mm` at 1:200). Because the NLG is a single twin-wheel axle (no tilting bogie), **`576 mm` (`2.88 mm`) is pure oleo extension** from static ground stance to fully extended airborne length.
- **WLG extension/retraction depth:** **`802 mm`** (`4.01 mm` at 1:200). Subtracting the front-wheel drop from `+18°–19°` front-low bogie tilt (`0.850 m × sin 18.5° = 270 mm` = `1.35 mm`) leaves **`~532 mm` (`2.66 mm` at 1:200) of pure WLG oleo extension**.
- **BLG extension/retraction depth:** **`804 mm`** (`4.02 mm` at 1:200). Subtracting the front-wheel drop from `+11°–12°` front-low bogie tilt (`1.700 m × sin 11.5° = 339 mm` = `1.70 mm`) leaves **`~465 mm` (`2.33 mm` at 1:200) of pure BLG oleo extension** (or `~420 mm` = `2.10 mm` at `+13°` tilt).

### Independent Proof B — Exposed Chrome Piston Measured on Airborne Photographs
Measured directly on 1:1 native pixel-gridded crops (`fine_chrome_sheet_1.png`, `fine_chrome_sheet_2.png`, `grid_fixed_zooms.png`), calibrated locally from the tyre diameter (`1.400 m` main / `1.270 m` nose) in the same crop to eliminate perspective error:

| Gear Unit | Photo Measurements of Exposed Chrome Slider (full-size m → 1:200 mm) | Airborne Mean (1:200) | Static Full-Size Chrome (est.) | Published N11 Static Model (`AirbusA380.blend` Table) | N11 Deficit vs Airborne (1:200 mm / full-size m) |
|---|---|---|---|---|---|
| **WLG** | `TO2`: `0.60–0.64 m` (`3.0–3.2 mm`); `TO3`: `0.71 m` (`3.55 mm`); `TO4`: `0.74 m` (`3.70 mm`); `APP1`: `0.75 m` (`3.75 mm`); `APP2`: `0.725 m` (`3.63 mm`) | **`3.47 mm`** (`0.69 m`) | `~0.9–1.1 mm` (`0.18–0.22 m`) | White gland `Z = 7.674 mm`; tyre top `7.000 mm` (**only `0.67 mm` above tyre!**); gland-to-pivot `4.17 mm` (`0.83 m`) | **`−2.50 to −2.70 mm`** (`−0.50 to −0.54 m`) |
| **BLG** | `TO2`: `0.71 m` (`3.55 mm`); `TO3`: `0.73 m` (`3.65 mm`); `TO4`: `0.74 m` (`3.70 mm`); `APP1`: `0.80 m` (`4.00 mm`); `APP2`: `0.775 m` (`3.88 mm`) | **`3.76 mm`** (`0.75 m`) | `~1.0–1.25 mm` (`0.20–0.25 m`) | White gland `Z = 7.927 mm`; tyre top `7.000 mm` (**only `0.93 mm` above tyre** & **`0.35 mm` below belly fairing!**); gland-to-pivot `4.43 mm` | **`−2.33 to −2.50 mm`** (`−0.47 to −0.50 m`) |
| **NLG** | `TO2`: `0.89 m` (`4.45 mm`); `TO3`: `0.85 m` (`4.25 mm`); `APP1`: `0.81 m` (`4.05 mm`) | **`4.25 mm`** (`0.85 m`) | `~1.4–1.5 mm` (`0.28–0.30 m`) | White collar `Z = 6.423 mm`; tyre top `6.350 mm` (**only `0.07 mm` above tyre!**); exposed chrome `2.41 mm` (`0.48 m`) | **`−2.88 mm`** (`−0.576 m`, exact AC p. 87) |

### Visual & Printability Impact of Static vs Extended Legs
- **Why it reads wrong in `owner-N12.png`:** On N11, the BLG white outer cylinder (`Z = 7.927 mm`) barely clears the belly fairing (`Z = 8.275 mm`) by **`0.35 mm`** (`7 cm` full size), leaving only **`0.93 mm`** of alloy leg visible above the `7.00 mm` tyres (WLG: **`0.67 mm`**). In real airborne photos, the chrome slider adds **`~2.4–2.7 mm` (`0.48–0.54 m`)**, dropping the entire 6-wheel and 4-wheel trucks cleanly beneath the belly fairing and inboard nacelle with a bright, unmistakable `3.5–4.2 mm` silver piston segment.
- **Dual-pose trade-off (Stand vs Table standing rule):** Because N11 uses one non-telescoping gear set for both the Stand (airborne) and Table (ground) poses:
  - **Option 1 — Static legs (`0 mm` stretch):** Preserves exact heavy-MRW table height, but leaves stubby airborne legs and tightens `10.0°` tail clearance to **`+2.07 mm`** (`+0.41 m`) once front-low bogies are restored.
  - **Option 2 — Uniform light-weight / 300t stretch (`+1.0 to +1.2 mm` on NLG/WLG/BLG chrome piston):** Keeps the aircraft dead level (`0°`) on the table at a realistic **empty / 300 t ramp stance** (`BF1 = 9.28–9.48 mm` vs AC p. 37 300t `9.10 mm`; inboard nacelle `6.01–6.21 mm` vs 300t `6.50 mm` — actually *closer* to typical ramp/300t photos than MRW!), doubles the visible chrome gap above the tyres (`1.9–2.1 mm`), and increases `10.0°` tail clearance to **`+3.2 mm` (`+0.64 m`)**. **Zero new moving parts; prints identically at `≥ 1.70 mm` chrome strut Ø.**
  - **Option 3 — Full airborne extension (`+2.88 NLG / +2.66 WLG / +2.33 BLG mm`):** Visually exact in the air (`+4.39 mm` tail clearance at `10°`, matches Airbus AC p. 87 and FCTM), **but** requires either accepting a `~2.5 mm` jacked/tall table stance (with `0.55 mm` nose-up table pitch unless equalized to `+2.50 mm` uniform) OR supplying **swap-in Stand vs Table lower-leg subassemblies** (added part count/AMS cost).

---

## 3. Other Proportion & Profile Deviations Visible at `owner-N12.png`

Measured by overlaying N11's exact Table centerline & gear meshes directly on Airbus `A380-AC.pdf` p. 34 (`overlay_n11_on_ac_p34.png`, registration residual `0.004–0.029 mm` across length, fin top, WLG, and BLG witness lines) and checking against `A380-AC.pdf` pp. 37 & 287:

| Feature / Station (1:200 mm) | Airbus AC Reference | Published N11 (`Table`) | Difference (N11 − Ref) | Visible at `owner-N12.png`? |
|---|---:|---:|---:|---|
| **Aft belly fairing & aft-body keel (`X = 200–290`)** | Smooth upsweep (`AC p. 34`) | Droops low to `X = 240`, then kinks `5.1° → 9.7°` | **`−0.43 to −0.93 mm`** (`max −0.93 mm` at `X = 250`; `−0.89` at `260`; `−0.84` at `270`; `−0.72` at `280`) | **YES** — visible downward belly bulge/step under aft doors in `owner-N12.png`; costs `~0.5°` tail-strike margin |
| **Forward fuselage keel (`X = 60–80`)** | `11.14 mm` (`AC p. 34`) / `11.70–12.95 mm` (`p. 37 F1`) | `10.71 mm` (`2.14 m`) | **`−0.43 mm`** vs p. 34 (`−0.99 to −2.24 mm` vs p. 37) | Contributes to low squat silhouette |
| **Fuselage crown (`X = 80–240`) / depth** | Crown `53.89 mm` (`p. 34`); depth `42.05 mm` (`8.41 m`) | Crown `53.46 mm`; depth `42.75 mm` (`8.55 m`) | Crown **`−0.43 mm`**; depth **`+0.70 mm`** | Airframe sits `0.43 mm` squatted on static gear |
| **Belly fairing minimum (`BF1`, `X = 160–180`)** | `8.30 mm` (MRW) / `9.10 mm` (300 t) (`p. 37`) | `8.275 mm` (`1.655 m`) | **`−0.025 mm`** vs MRW (`−0.825 mm` vs 300 t) | Heavy MRW compression; leaves only `0.35 mm` BLG white-cylinder reveal |
| **Inboard / outboard nacelle clearance (`N1` / `N2`)** | `N1`: `5.25–5.40` MRW / `6.50` 300t; `N2`: `9.50` / `11.35` | `N1`: `5.009 mm`; `N2`: `9.259 mm` | **`−0.24 mm`** vs MRW (**`−1.49 / −2.09 mm`** vs 300t) | **YES** — inboard GP7270 nacelle hangs noticeably close over the short static WLG in `owner-N12.png` |
| **WLG / BLG track (`AC p. 287`)** | WLG `62.28 mm` (`12.456 m`); BLG `26.32 mm` (`5.264 m`) | WLG `63.28 mm`; BLG `27.52 mm` | **`+1.00 mm`** WLG / **`+1.20 mm`** BLG (`+0.5–0.6 mm`/side) | Negligible at side/3-quarter view; needed for print/wheel clearance |
| **Overall length / span / fin height / body width** | `363.65` / `398.75` / `120.85` / `35.70 mm` | `363.65` / `398.75` / `120.86` / `35.70 mm` | **`0.00 / 0.00 / +0.01 / 0.00 mm`** | **Exact — NOT a proportion error** |
| **Bogie size, tyre ODs, axle pitch & WLG–BLG stagger** | Tyres `7.00 / 6.35`; axles `8.50 / 17.00`; stagger `16.38` | Tyres `7.00 / 6.35`; axles `8.50 / 17.00`; stagger `16.38` | **`0.00 mm`** on every dimension (wheelbase `+0.15 mm`) | **Exact — bogie dimensions themselves are NOT oversized or undersized** |

---

## 4. Recommended Display Pitch (with Tail-Strike & Clearance Arithmetic)

Exact vertical clearance (`Z_aft_keel_min − Z_lowest_tyre`, positive = daylight above runway plane, negative = tail strike) evaluated directly on N11's centerline keel mesh (`n11_side_profile.json`, reconciled with `S/tailstrike.json` and `S/sweep.json`):

| Aircraft Pitch $\alpha$ | Published N11 (static, rear-low `+3.65°b`) | Static legs + Real Bogies (W `+18°b` / B `+12°b`) | `+1.1 mm` 300t Stretch + Real Bogies (W `+18°b` / B `+12°b`) | Full Airborne Oleo (`+2.7W / +2.35B`) + Real Bogies | Real-World Reference |
|---:|---:|---:|---:|---:|---|
| `9.0°` | `+3.64 mm` (`+0.73 m`) | `+3.29 mm` (`+0.66 m`) | `+4.38 mm` (`+0.88 m`) | `+5.61 mm` (`+1.12 m`) | Early rotation / lift-off (`HL7622` ~`8.5°–9°`) |
| `9.5°` | `+3.18 mm` (`+0.64 m`) | `+2.69 mm` (`+0.54 m`) | `+3.78 mm` (`+0.76 m`) | `+5.01 mm` (`+1.00 m`) | Lift-off (`TO4_DAIMA` `9.9°`) |
| **`10.0°`** *(REC.)* | `+2.72 mm` (`+0.54 m`) | **`+2.07 mm` (`+0.41 m`)** | **`+3.15 mm` (`+0.63 m`)** | **`+4.39 mm` (`+0.88 m`)** | **Airbus FCTM lift-off pitch (`~10°`)** |
| `10.5°` | `+2.18 mm` (`+0.44 m`) | `+1.39 mm` (`+0.28 m`) | `+2.47 mm` (`+0.49 m`) | `+3.70 mm` (`+0.74 m`) | Upper lift-off band |
| `11.0°` | `+1.45 mm` (`+0.29 m`) | `+0.51 mm` (`+0.10 m`) | `+1.59 mm` (`+0.32 m`) | `+2.81 mm` (`+0.56 m`) | `TO2_A6EOC` initial climb (`11.1°`) |
| `11.5°` | `+0.69 mm` (`+0.14 m`) | **`−0.40 mm` (STRIKE)** | `+0.68 mm` (`+0.14 m`) | `+1.90 mm` (`+0.38 m`) | **Airbus FCTM compressed tail-strike (`11.5°`)** |
| `13.5°` | `−2.94 mm` (STRIKE) | `−4.17 mm` (STRIKE) | `−3.09 mm` (STRIKE) | `−1.89 mm` (STRIKE*) | **Airbus FCTM extended tail-strike (`13.5°`)** |
| `14.88°` *(N11 pub)* | **`−5.47 mm`** *(exact `tailstrike.json`)* | **`−7.14 mm` (STRIKE)** | **`−6.06 mm` (STRIKE)** | **`−4.87 mm` (STRIKE)** | Impossible attitude with gear down |

*\*With AC p. 34 aft-keel height (`+0.85 mm`) + full extended oleos (`~3.0 mm`), geometric tail-strike reaches `~13.3°–13.5°`, matching Airbus FCTM `13.5°`.*
*Note why front-low bogies reduce static tail-strike pitch from `12.27°` to `11.28°`: tilting the BLG `+12°` front-low levels the 3-axle truck in world space instead of dropping the rear axle `+8.50 × sin(α)` downward. That makes pairing corrected front-low bogies with a **lower pitch (`10.0°`)** AND **at least `+1.0–1.2 mm` (or full `+2.4–2.7 mm`) oleo extension** essential!*

### Pitch Recommendation
- **Recommended display pitch: `10.0°` (allowable band `9.5°–10.5°`).**
- **Why `10.0°`:**
  1. Matches **Airbus FCTM lift-off (`~10°`)** and solved takeoff photos (`TO4_DAIMA` `9.9°`, `TO2_A6EOC` `11.1°`).
  2. Guarantees **clear, unmistakable tail-to-runway daylight** (`+2.07 mm` static / `+3.15 mm` with `+1.1 mm` 300t leg stretch / `+4.39 mm` with full airborne oleos) so the plane never looks like it will strike its tail from `owner-N12.png`'s low port-aft camera or pure side profile.
  3. Produces the **exact real A380 lift-off bogie silhouette** when paired with real body-frame trim (`WLG +18°..+19°` body → **`+8°..+9°` world front-low**; `BLG +11°..+12°` body → **`+1°..+2°` world nearly level**).
  4. **Hard upper cap:** Do **not** exceed `10.5°` if legs remain static (`11.0°` leaves only `0.51 mm` clearance = invisible hairline), and do **not** exceed `11.0°` even with extended legs (beyond `11°`, an A380 with gear still fully down reads visually as over-rotated).

---

## Numbered Findings (`S01`–`S04`) & Gates

- **S01 (BLOCKER) — Inverted rear-low main bogies (`WLG` & `BLG`):**
  - **Where:** Stand pose (`owner-N12.png`, `n11_owner_angle_tailstrike.png`); WLG & BLG stops.
  - **Ref vs Model:** At `10.0°` pitch, real WLG = `+8°..+10°` world front-low (`+18°..+20°` body), real BLG = `+1°..+2°` world nearly level (`+11°..+12°` body); N11 = `−6.4° / −6.3°` rear-low (`+3.58° / +3.73°` body; at `14.88°`: `−11.3° / −11.2°` world). Error: **`14°–21°` WLG**, **`7°–13°` BLG**.
  - **Fix:** Re-orient bogie stops/trimmers to **front-low** body-frame angles: **WLG `+18.0° ± 1.0°` body** and **BLG `+11.5° ± 1.0°` body** (swinging smoothly to `0.0°` flat on the table). Check hinge-pin / stop-tab clearance so no stop tab protrudes as a toy cue.
  - **Gate + Negative Control:** Measure world bogie pitch of all 4 main trucks on the Stand at `10.0°` pitch: require `WLG ∈ [+7.0°, +10.0°]` (front-low) and `BLG ∈ [+0.5°, +3.0°]` (level / slightly front-low), AND require Table pose `∈ [−0.3°, +0.3°]` on all 4 trucks. Negative control: N11 `r9e` (`−11.3° / −11.2°` or `−6.4° / −6.3°`) must FAIL.

- **S02 (BLOCKER) — Tail-strike stand pitch (`14.88°`):**
  - **Where:** Stand `b10-s3c` pitch (`owner-N12.png`, `n11_stand_14p88_tailstrike_side.png`).
  - **Ref vs Model:** Airbus FCTM lift-off `~10°`, compressed tail-strike `11.5°`, extended `13.5°`; N11 stand `14.88°` puts aft keel **`−5.47 mm` (`−1.09 m`)** below the lowest tyre.
  - **Fix:** Reduce stand pitch from `14.88°` to **`10.0° ± 0.3°`** (keeping the smooth swan-neck S curve and tall display height above the base).
  - **Gate + Negative Control:** In Stand world coordinates, require `min(Z_aft_keel) − min(Z_lowest_tyre) ≥ +2.0 mm` (static) or `≥ +3.0 mm` (with `+1.1 mm` stretch / extended oleos), AND `pitch ∈ [9.5°, 10.5°]`. Negative control: N11 `14.88°` (`−5.47 mm`) and `11.5°` static (`−0.40 mm`) must FAIL.

- **S03 (MAJOR) — Missing airborne oleo extension on all 5 gear legs:**
  - **Where:** NLG, WLG, BLG lower alloy chrome sliders (`owner-N12.png`, `n11_owner_angle_tailstrike.png`).
  - **Ref vs Model:** Airborne exposed chrome = `3.47 mm` WLG / `3.76 mm` BLG / `4.25 mm` NLG (Airbus AC p. 87 pit extension: `+2.88 mm` NLG, `+2.66 mm` WLG, `+2.33 mm` BLG above static). Published N11 has only `0.67 mm` (WLG), `0.93 mm` (BLG; gland only `0.35 mm` below belly), and `0.07 mm` (NLG) above tyre tops.
  - **Fix (lead to choose dual-pose strategy):** Either **(a) uniform `+1.1 mm` (300t-stance) chrome piston lengthening** on all 5 units (keeps single-set level table pose within AC p. 37 300t clearances while doubling visible chrome and lifting `10°` tail clearance to `+3.15 mm`), OR **(b) full airborne extension (`+2.88 NLG / +2.66 WLG / +2.33 BLG mm`)** via swap-in airborne lower legs (or accepted `+2.5 mm` uniform tall table stance). Printability: `≥ Ø1.70 mm` alloy cylinder prints cleanly at `0.4 mm` nozzle with zero risk.
  - **Gate + Negative Control:** Measure exposed chrome height `Z_white_gland − Z_tyre_top` on WLG/BLG/NLG in Stand pose: require `≥ 1.8 mm` (Option a) or `≥ 3.2 mm` (Option b) on WLG/BLG, and `BLG Z_belly − Z_white_gland ≥ 1.2 mm` (no "glued-to-belly" look). Negative control: N11 static (`0.67 / 0.93 / 0.07 mm`) must FAIL.

- **S04 (MODERATE) — Aft belly-fairing droop & slope kink (`X = 200–290 mm`):**
  - **Where:** `fore-white` / `aft-white` centerline keel (`owner-N12.png`, `overlay_n11_on_ac_p34.png`).
  - **Ref vs Model:** N11 droops **`−0.43 to −0.93 mm`** (`max −0.93 mm` at `X = 250 mm`) below `A380-AC.pdf` p. 34 with an abrupt slope kink (`5.1° → 9.7°`) at `X = 240 mm`.
  - **Fix (optional airframe pass if airframe is opened; do not hold gear/stand if airframe stays frozen):** Fair the aft belly-fairing termination smoothly upward `+0.50 to +0.85 mm` over `X = 215–285 mm` to remove the `X = 240 mm` kink and recover `+0.5°` of real tail-strike clearance.
  - **Gate + Negative Control:** Centerline keel vs AC p. 34 over `X = 200–290 mm` within `±0.35 mm` and no slope jump `> 2.5°` per `10 mm` station step. Negative control: N11 `−0.93 mm` / `4.6°` kink at `X = 240 mm` must FAIL.

---

## Three Largest Remaining Differences vs Real A380 (Published N11)
1. **Stand pitch & tail strike (`S02`):** `14.88°` stand pitch drives aft keel **`−5.47 mm` (`−1.09 m`)** below the lowest BLG tyre (vs `+4.39 mm` / `+0.88 m` daylight at `10°` lift-off).
2. **Main bogie tilt (`S01`):** Both WLG and BLG hang **rear-low** (`−11.3° / −11.2°` world at `14.88°`, `−6.4° / −6.3°` at `10°`) — **`14°–21°` inverted on WLG** and **`7°–13°` off on BLG** vs real front-low airborne trim (`WLG +18°..+20°` body, `BLG +11°..+12°` body).
3. **Missing airborne oleo extension (`S03`):** All 5 legs are compressed to MRW static length — **`−2.33 to −2.88 mm` (`−0.47 to −0.58 m`)** shorter than airborne extended oleos (`A380-AC.pdf` p. 87 & 5 airborne photos), leaving the BLG white cylinder only `0.35 mm` below the belly fairing.
