# N11 Tail Likeness Verdict — Packed Candidate `kit-b16` (`aircraft-shape-critic`)

**Candidate:** `kit-b16.gcode.3mf` (`sha256: 3c402c51cdc805183260ead0ce9bea5fb64d7f7fb9072ebe8168af0ab6f4a13f`)
- **Shipped tail vs N10:** P1A = `T3o` (`044e1df0…`: `T3` lower rudder root groove law A, `T7` alloy APU shroud/nozzle Ø 2.10 × 4.00 bore, `M5-stbd` starboard APU intake 3.0 × 1.6); P2 = **N10 verbatim** (`e82bbe7839cd`).
- **Withdrawn vs N11 ruling / `run10`:** `T1` (upper rudder hinge), `T2` (rudder split + TE notch), `T4` (fin tip cap), `T5` (elevator hinge lines, L+R), `T6` (elevator chordwise splits, L+R), `M5-port` (port APU opening).
- **Evidence inspected:** `S3/N11-air-report.md` §10, `S3/N11-lead-fixes.md` (`C05-WSKIN-3..7`), `t1/vis/gvis-items.txt`, `t1/ws/ev/{pm2-w4B-P2,pm2-w4F6-P2,pm2-w4T3o-P1A,evvis3-T3o}.log`, all 18 `T3o` deposit/CAD crops in `R/n11/air/t1/c05/evvis-crops/wskin7/T3o/`, and stitched verification sheets:
  - `R/n11/critic/tail-final-owner-compare.png` (N10 | `kit-b16` shipped | pre-withdrawal N11 `run10` | green/red kept-vs-withdrawn diff across `tail-ams`, `rear-ams`, `plan-ams`, `stand-side-ams`)
  - `R/n11/critic/tail-final-T3o-e0-800.png` (`e0` M5-stbd + T7 at 800%)
  - `R/n11/critic/tail-final-T3o-e1e2-800.png` (`e1` T3-end & `e2` T3-fwd at 800%)
  - `R/n11/critic/tail-final-T3o-all-100.png` (all 9 `T3o` event/camera pairs at 100% display scale)
- **Registration:** Exact matched N10/N11 Blender owner cameras (`t1/vis/render-cams.json`, `0.000 px` registration residual; footprints `0.07693 mm/px` at `tail-ams`/`tail-stbd-ams`, `0.26365` at `rear-ams`, `0.26706` at `plan-ams`, `0.28396` at `stand-side-ams`, `0.24433` at `side-ams`).

---

## 1. Does the `kit-b16` tail meet the owner's ask (*"the tail of a plane requires additional detail"*)?

**VERDICT: `REJECT` (tail fails the owner's ask at the owner cameras; all three shipped `T3o` items are clean and print-blemish-free, but the W-SKIN stop rules stripped out 75.8% of the visible tail upgrade — including 100% of horizontal stabilizer detail and 100% of upper-fin rudder detail — over sub-noise margins as tiny as 0.0001–0.0014 mm).**

### Measured visible change vs N10 across all 6 owner cameras (`tail-final-owner-compare.png`)

| Owner camera | Shipped `kit-b16` (`T3 + T7 + M5-stbd`) | Pre-withdrawal N11 (`run10`: `+T1,T2,T5,T6`) | Detail KEPT | Detail LOST | What the owner actually sees on `kit-b16` vs N10 |
|---|---:|---:|---:|---:|---|
| **`tail-ams.png`** (primary port closeup) | **12.23 mm²** *(13.15 w/ `T3o` 5.059)* (`2,047 px`) | **49.18 mm²** *(50.14)* (`8,233 px`) | **24.9%** *(26.2%)* | **75.1%** *(73.8%)* | Entire red fin above `Z 55.5` is **100% identical to N10** (rudder hinge still ends abruptly mid-fin beside "380", no split rudder); both horizontal stabilizers are **100% blank grey paddles**; `M5-stbd` is on the hidden `+Y` side (`0.00 mm²` on `r-M5`, `0.010 mm²` rim graze in `T3o`). Only a single `14.5 mm` horizontal slit at the fin root (`T3`) and the small `T7` APU rim in the bottom-right corner change. |
| **`tail-stbd-ams.png`** (starboard mirror) | **14.95 mm²** | **51.71 mm²** | **28.9%** | **71.1%** | Same untouched upper fin and blank stabilizers; adds the single `3.0 × 1.6 mm` starboard `M5` intake pocket (`2.47 mm²`). |
| **`rear-ams.png`** | **18.00 mm²** (`259 px`) | **48.10 mm²** (`692 px`) | **37.4%** | **62.6%** | Both stabilizers completely blank; entire fin above `Z 55.5` blank; only the bright alloy `T7` APU bore (`15.08 mm²`) + one `24 px` (`1.67 mm²`) starboard intake speck. |
| **`plan-ams.png`** (top-down) | **4.92 mm²** (`68 px`) | **49.00 mm²** (`686 px`) | **10.0%** | **90.0%** | **Visually indistinguishable from N10 at display scale.** Both full-span (`~150 mm`) horizontal stabilizers revert to blank grey slabs (`0.00 mm²` on stabs and fin). |
| **`stand-side-ams.png`** (display side) | **4.84 mm²** (`60 px`) | **24.35 mm²** (`302 px`) | **19.9%** | **80.1%** | Zero visible change on the fin (`0.08 mm²`) or stabilizer (`0.00 mm²`); only the APU tail-cone tip (`T7`, `4.76 mm²`) changes. |
| **`side-ams.png`** (ortho side) | **5.49 mm²** | **27.58 mm²** | **19.9%** | **80.1%** | Fin above `Z 55.5` and stabilizer untouched (`T7` 4.84 + `T3` 0.66). |
| **6-camera union sum** | **60.44 mm²** | **249.92 mm²** | **24.2%** | **75.8%** | **Three-quarters of the planned tail detail was discarded.** |

### Why this does NOT answer the owner's ask (and why the P2 withdrawal is a gate-datum misfire)
1. **Side-by-side likeness check (`tail-final-owner-compare.png`):** Comparing N10 (Col 1) and `kit-b16` (Col 2) at `tail-ams.png`, `plan-ams.png`, and `stand-side-ams.png`, the empennage still reads as the **same simplified toy tail the owner complained about**: two featureless grey horizontal paddles (`~150 mm` span) and a red vertical fin whose rudder hinge still stops dead halfway up next to the "380" lettering. A `14.5 mm` root scratch (`T3`), a hidden far-side intake (`M5-stbd`), and an APU bore (`T7`) do not read as *"additional detail on the tail of a plane"* at any primary owner camera.
2. **Challenging the P2 withdrawal (`T5` + `T6`, worth 66% of total 6-camera tail visibility):**
   - **P2 Graft B (`w4B-P2`, which already passes `G-WALL v7` + all 4 controls and passes `item-class` on every event at `≤ +0.0464` vs `0.08`)** failed `INSIDE-P v2` on **one single sample** (`e0` at `[326.65, -11.59, 37.75]`, `0.039 mm` from the groove rim) at **`+0.0277 mm` vs `+0.0263 mm` = `+0.0014 mm` (`1.4 µm`)**.
   - At that exact failing sample, `signed d to N10 skin` is **`+0.0063 mm`** — **`9.4×` smaller than N10's own whole-plate print noise (`p99.9 = 0.059 mm`, `p99 = 0.054 mm`, `max = 0.131 mm`)**, and `1/285` of a `0.40 mm` nozzle. Events `e1..e7` all passed cleanly (`skin-class ≤ +0.0169 mm`).
   - **Fallback F6 (`w4F6-P2`)** failed `e0` (`[328.61, -14.95, 38.21]`, `0.032 mm` from item CAD) by **`+0.0243 mm` vs `+0.0242 mm` = `+0.0001 mm` (`0.1 µm`, 100 nm)** — where `signed d to N10 skin` is **`-0.0124 mm`** (recessed **inward** of N10 skin, not protruding!). Its `e1` fail (`+0.1255` vs `0.08` at `[199.10, -19.87, 5.59]`) is an `item-class` groove printed `0.045 mm` shallower than CAD in a box where N10 itself reads `+0.4927 mm` — zero outward blemish.
   - Throwing away `44.22 mm²` (`plan-ams`) / `27.36 mm²` (`tail-ams`) of clean, zero-blemish elevator geometry because a single `0.039 mm`-from-edge sample exceeded an unbuffered local `+0.0063 + 0.02` cap by `1.4 µm` (42× below N10's own `0.059 mm` noise) repeats the exact local-baseline datum bug `C05-WSKIN-7` just fixed for `item-class`.
3. **Also note `T1` (`C1T1`):** `C1T1` already passed `G-WALL` (`0` failing reads) and was withdrawn under `INSIDE-P v1` (`+0.030..+0.050` vs `N10 + 0.02`) *before* `WSKIN-7` raised `item-class` to `0.08`. Re-scoring `C1T1` under `INSIDE-P v2` (no re-slice) should be checked to see if the upper rudder hinge (`+9.49 mm²` at `tail-ams`) is already clean.

---

## 2. Ranking of Withdrawn Items by Visible Likeness Lost

Ranked from largest to smallest visible likeness loss across the owner cameras (exact `mm²` from `t1/vis/before` vs `r-<item>`, matching `t1/vis/gvis-items.txt`):

| Rank | Withdrawn item | Peak camera (`mm²`) | `tail-ams` (`mm²`) | `tail-stbd` (`mm²`) | `rear-ams` (`mm²`) | `plan-ams` (`mm²`) | `stand-side` (`mm²`) | 6-cam sum (`mm²`) | Likeness impact & withdrawal assessment |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| **1** | **`T5` — Elevator hinge lines** (both stabs, 71% chord) | **`plan-ams`: 33.02** | **19.99** *(20.16)* | **19.90** *(20.14)* | **20.16** | **33.02** | **13.14** *(13.22)* | **120.61** | **Catastrophic #1 loss (48.3% of full N11 6-cam visibility).** Restores blank grey paddle stabilizers across all 6 cameras. Killed by `1.4 µm` (`+0.0277` vs `0.0263`) on Graft B / `0.1 µm` on F6. **Must restore (Graft B).** |
| **2** | **`T6` — Elevator chordwise splits** (6 grooves: `|Y| = 12.2, 43.5, 71.5`) | **`plan-ams`: 11.20** | **7.37** *(7.41)* | **7.34** *(7.41)* | **5.14** *(5.28)* | **11.20** | **6.37** *(6.53)* | **45.00** | **Major #2 loss (18.0% of full N11).** Removes the A380's signature twin-panel elevator bays on both stabilizers. Killed by the same `1.4 µm` Graft B margin. **Must restore (Graft B).** |
| **3** | **`T1` — Upper rudder hinge line** (extended to `Z 116.52`) | **`tail-ams`: 9.49** | **9.49** | **9.45** | **4.03** | **0.00** | **0.00** | **23.02** | **Worst remaining vertical-fin defect (#3 loss).** Leaves N10's abrupt mid-fin rudder cutoff right beside the "380" on the bright red fin. `C1T1` already passed `G-WALL` (0 fails); re-check under `INSIDE-P v2`. |
| **4** | **`T2` — Upper/lower rudder split (`Z 86.99`) + TE notch** | **`tail-ams`: 3.02** | **3.02** | **2.99** | **1.39** | **0.00** | **0.65** | **8.76** | **Noticeable A380 signature lost.** Removes the twin-rudder horizontal break at mid-fin. Unlike `T5/T6`, `D1`'s withdrawal had a real thin-fin `G-WALL` defect (`-0.820 mm` TE bite, `0.520 mm` dropout at `z 71.24`). |
| **5** | **`T4` — Fin-tip fairing cap (`Z 117.5`)** | **`plan-ams`: 1.71** *(1.78)* | **0.01** | **0.02** | **0.83** | **1.71** *(1.78)* | **0.00** | **3.77** | **Negligible loss.** Out of frame in `tail-ams` and `stand-side-ams`; legitimately failed `G-VIS ≥ 2.0`. Acceptable withdrawal. |
| **6 *(Gain)*** | **`M5-port` — Port APU opening** (`-Y`) | **`plan-ams`: 2.92** (`tail-ams`: 2.41) | **2.41** | **0.00** | **1.60** | **2.92** | **0.00** | **6.93** | **Net likeness GAIN — keep withdrawn.** The real A380-800 has a single starboard (`+Y`) APU intake; removing `M5-port` cured the symmetric "twin-nostril cartoon face" toy cue flagged in `N11-critic-early.md`. |

*(Parenthetical values show exact `t1/vis/gvis-items.txt` item-centre depth footprints vs uniform `0.07693` pixel-union measurements.)*

---

## 3. Judgement of All 18 `T3o` Crops (`wskin7/T3o/`) — Intended Detail vs Blemish

Direct visual inspection at both **800%** (`tail-final-T3o-e0-800.png`, `tail-final-T3o-e1e2-800.png`) and **100% display scale** (`tail-final-T3o-all-100.png`), cross-checked with `pm2-w4T3o-P1A.log` and `evvis3-T3o.log`:

| Event & location | Crops inspected (100% & 800%) | Measured `evvis v3` (`out-P` / max blob) & `INSIDE-P v2` | Visual call | Notes |
|---|---|---|---|---|
| **`e0` — `M5-stbd` + `T7` shroud** `[342.54, 3.39, 43.89]` | `w4T3o-P1A-e0-M5-stbd-{rear,plan,tail}-ams-{100,800}.png` | `rear`: `0.3725` (blob `0.0967`); `plan`: `0.2552` (blob `0.1036`); `tail`: `0.0101` (blob `0.0065`). Skin max `+0.0421` vs N10 `+0.0535`. | **INTENDED DETAIL — NO BLEMISH (PASS)** | Clean rectangular starboard intake pocket (`~1.0 × 1.7 mm`) and uniform tapered `T7` shroud; zero outward bulge, zero ragged rim, and single-sided asymmetric layout matches the real A380. |
| **`e1` — `T3-end`** `[329.53, 0.85, 55.65]` | `w4T3o-P1A-e1-T3-end-{tail,rear,plan}-ams-{100,800}.png` | `tail`: `0.2047` (blob `0.0191`); `rear`: `0.0206` (blob `0.0163`); `plan`: `0.0000`. Skin max `+0.0057` vs N10 `-0.0018`; item max `+0.0184`. | **INTENDED DETAIL — NO BLEMISH (PASS; CURED `s2` BITE)** | **Completely fixed the `0.87–1.00 mm` ragged TE bite flagged in `N11-critic-wskin.md`.** Law-A depth taper (`core_min = 0.888 mm`, ending at `X = 332.29` before the `X = 333.75` TE) keeps the trailing edge 100% straight and continuous. Only a 1-bead end cap shows at 800%; completely crisp at 100%. |
| **`e2` — `T3-fwd` hinge T-junction** `[315.81, 1.84, 55.77]` | `w4T3o-P1A-e2-T3-fwd-{tail,rear,plan}-ams-{100,800}.png` | `tail`: `0.3162` (blob `0.0419`); `rear`: `0.1499` (blob `0.0402`); `plan`: `0.3778` (blob `0.3566`). Skin max `+0.0311` vs N10 `+0.0314`. | **INTENDED DETAIL — NO BLEMISH (PASS)** | Crisp horizontal-to-swept T-junction where `T3` meets the existing N10 rudder hinge. The `0.3566 mm²` yellow seam trace in `plan-ams` is recessed inside the vertical hinge crease and invisible at normal 100% display scale. |

---

## 4. Three Largest Remaining Tail Differences & Minimum Path to `ACCEPT`

1. **Blank horizontal stabilizers (`T5 + T6` withdrawn):** **−44.22 mm²** lost at `plan-ams` (`−90%`), **−27.36 mm²** at `tail-ams`, **−25.30 mm²** at `rear-ams` — both `~150 mm` stabilizers remain featureless grey N10 slabs.
2. **Truncated vertical-fin rudder hinge (`T1` withdrawn):** **−9.49 mm²** lost at `tail-ams` — the rudder hinge still terminates abruptly mid-fin next to "380", leaving the upper ~40 mm of rudder unarticulated.
3. **Missing A380 split-rudder break (`T2` withdrawn) & bright shadowless `T7` alloy floor:** **−3.02 mm²** lost at `tail-ams` for the mid-fin rudder split, plus `T7`'s alloy bore floor still reads brighter than N10's dark exhaust in shadowless `rear-ams`.

**VERDICT: `REJECT` `kit-b16` tail as packed.**
**Smallest printable fix to turn this to `ACCEPT`:**
- **Required:** Restore **P2 Graft B (`w4B-P2`: `T5` + `T6`, already sliced and `G-WALL v7` PASS)** by setting the `INSIDE-P v2` skin-class floor to include N10's own plate noise (`max(N10_local, N10_p99) + 0.02`, matching `WSKIN-7`'s `0.059 + 0.02` rationale) instead of rejecting `44.22 mm²` of clean stabilizer detail over a `0.0014 mm` (`1.4 µm`) rim sample (`+0.0063 mm` vs N10).
- **Strongly recommended (zero-slice check):** Re-evaluate **`C1T1`** (`G-WALL PASS`, 0 fails) under `INSIDE-P v2`; if `T1` passes, restore it to eliminate the mid-fin rudder cutoff (`+9.49 mm²` at `tail-ams`). Keep all three clean `T3o` items (`T3`, `T7`, `M5-stbd`) as-is.
