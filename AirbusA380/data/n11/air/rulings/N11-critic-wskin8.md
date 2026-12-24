# N11 WSKIN-8 Crop Judgement — Graft B (`P2`) & `C1T1` (`P1A`) (`aircraft-shape-critic`)

**Scope:** Blemish-vs-same-skin audit of `R/n11/air/t1/c05/evvis-crops/wskin8/{B,C1T1}/` (`N10 deposit | candidate deposit | candidate CAD | diff` at 100% and 800%, `tail-ams`, `plan-ams`, `rear-ams`), cross-checked with `R/n11/air/t1/ws/ev/{diagB-e2e4,diagC1T1-e3e4,pm3-w4B-P2,pm3-w4C1T1-P1A,evvis3-C1T1}.log`, `t1/w4/buildC1T1.log`, and `t1/vis/r-{T1,T2,T2w4,T2w4n}/tail-ams.png`.
**Stitched inspection sheets:**
- `R/n11/critic/wskin8-sheet1-B-e2e4.png` (Graft B `e2`, `e4` at 100% & 800% + `e0`, `e1` at 100%)
- `R/n11/critic/wskin8-sheet2-C1T1-e3e4.png` (`C1T1` `e3`, `e4` at 100% & 800% + `e5`, `e98` at 100%)
- `R/n11/critic/wskin8-sheet3-T2-compare.png` (matched 100% `tail-ams` upper-fin strip: N10 | `r-T2w4` groove-only law B | `r-T2w4n` | `r-T2` full chord + notch | `r-T1`)

**Registration:** Exact matched N10/candidate owner cameras (`0.000 px` registration residual; footprints `0.07693 mm/px` at `tail-ams`, `0.26365` at `rear-ams`, `0.26706` at `plan-ams`).

---

## 1. Per-Event Blemish Audit (100% & 800% Owner Cameras)

| Plate / Event | Location & outside-P area (`tail / rear / plan`, mm²) | Path & outward diagnostics | Visual call at 100% owner cameras | Evidence & detail |
|---|---|---|---|---|
| **Graft B `e2`** (`stabR-root-skin`, CAD unchanged, bed z `0.20–4.88`) | `[318.96, 12.55, 41.19]`; `2.369 / 0.302 / 0.456`; max blob `0.123 / 0.062 / 0.185` | `p50 0.002`, `p99 0.051`, `3/13603` pts `>0.10`; `cand max out +0.0558` vs `N10 +0.0558` (`Δ 0.0000`); `0` samples `> N10+0.02`; `CAD-diff 0.000` | **SAME SKIN — INVISIBLE BEAD RE-ROUTING (NO BLEMISH / PASS)** | `wskin8-sheet1-B-e2e4.png` Rows 1–4: Col 1 (`N10`) and Col 2 (`candidate`) are visually identical at 100% and 800%. Yellow diff is pure diffuse 1-px horizontal layer-line shading shimmer with zero step, blob, or roughness change. |
| **Graft B `e4`** (`T5R end / T6R-43.5 tip`, bed z `34.16–40.76`) | `[342.96, 48.31, 43.99]`; `1.029 / 0.036 / 0.490`; max blob `0.017 / 0.004 / 0.111` | `cand max out +0.0256` vs `N10 +0.0257` (`Δ −0.0001`); `0` samples `> N10+0.02`; `INSIDE-P v3 PASS` (`skin +0.0063`, `item +0.0199`) | **SAME SKIN — INVISIBLE BEAD RE-ROUTING (NO BLEMISH / PASS)** | `wskin8-sheet1-B-e2e4.png` Rows 5–8: Outside-P yellow at `tail-ams` is microscopic speckle (`max blob 0.017 mm²`); at `plan-ams` (`0.111 mm²`) it is a 1-px trace hugging the crisp `T6R-43.5` groove rim. Surrounding airfoil skin reads identically to N10. |
| **`C1T1` `e3`** (`T1-low-T2`, bed z `72.80–79.28`) | `[340.70, 0.99, 92.01]`; `0.634 / 0.000 / 0.072`; max blob `0.144 / 0.000 / 0.009` | **`0` outside-P samples `>0.10` off N10 path**; `p50 0.000`, `p99 0.050`; `skin max out +0.0312` vs `N10 +0.0312` (`Δ 0.0000`); `INSIDE-P v3 PASS` | **SAME SKIN — INVISIBLE BEAD RE-ROUTING (NO BLEMISH / PASS)** | `wskin8-sheet2-C1T1-e3e4.png` Rows 1–4: Surrounding fin skin is visually identical to N10 at 100% and 800%. The `0.144 mm²` yellow cluster hugs the rounded start lip of `T1`'s run-in; zero bulge, zero step, zero skin defect. |
| **`C1T1` `e4`** (`T1`, bed z `78.92–85.64`) | `[340.56, 1.13, 98.37]`; `1.154 / 0.016 / 0.096`; max blob `0.051 / 0.016 / 0.008` | **`0` outside-P samples `>0.10` off N10 path**; `p50 0.023`, `p99 0.051`; `skin max out +0.0009` vs `N10 +0.0007` (`Δ +0.0002`); `INSIDE-P v3 PASS` | **SAME SKIN — INVISIBLE BEAD RE-ROUTING (NO BLEMISH / PASS)** | `wskin8-sheet2-C1T1-e3e4.png` Rows 5–8: `1.154 mm²` outside-P is distributed sub-pixel layer-line shimmer (`max blob 0.051 mm²`, `≤ 0.051 mm` path shift) across the vertical fin faces. Completely invisible at 100% display scale. |

*(Additional events inspected in the same folders: Graft B `e0` `T5L-root` & `e1` `T6R-12.2`, and `C1T1` `e0` `M5-stbd`, `e1` `T3-end`, `e2` `T3-fwd`, `e5` `T1-top`, `e98`: all clean, zero skin blemish.)*

---

## 2. Feature Likeness Calls (`T5/T6`, `T1`, and `C1T1`'s `T2` Groove-Only)

1. **`T5` & `T6` (Graft B — elevator hinge & chordwise splits): PASS — read unmistakably as real hinge and split lines.**
   - In `wskin8-sheet1-B-e2e4.png` (`e0`, `e1`, `e4`), both `T5` and `T6` deposit as crisp, straight, continuous dark engraved control-surface lines with clean walls and zero rim bulge. Together they restore **`+44.22 mm²` at `plan-ams`** and **`+27.36 mm²` at `tail-ams`**, turning both `~150 mm` blank grey N10 slabs back into articulated A380 tailplanes. **Recommend: ACCEPT & SHIP Graft B.**
2. **`T1` (`C1T1` — upper rudder hinge line, law A, `Z 92.09..117.49`): PASS — reads cleanly as the upper rudder hinge line (one disclosed minor bridge cue).**
   - In `wskin8-sheet2-C1T1-e3e4.png` (`e3`, `e4`, `e5`), `T1` prints as a straight, sharp upper rudder hinge running cleanly to the fin tip (`+9.49 mm²` at `tail-ams`), fixing N10's glaring `~28 mm` blank upper fin.
   - **Disclosed minor cue (`e3`, Rows 1–2):** Because `C1T1` starts `T1` at `Z = 92.09` (`WSKIN-5` Step 2) while N10's lower hinge ends around `Z ≈ 90.0`, a **`~2.1 mm` unbroken solid bridge** remains between lower and upper hinge lines at `Z ≈ 90.0–92.1` (`~4 mm` above the real A380 rudder split at `Z = 87.0`). It is clean skin (not a blemish) and vastly better than N10's missing upper hinge. **Recommend: ACCEPT `T1`.**
3. **`C1T1`'s `T2` groove-only (`law B`, `T2-notch: dropped = true`): FAIL — reads as a short dead-end scratch, NOT as a rudder split.**
   - **Measurement (`buildC1T1.log`):** At `Z = 87.0`, rudder hinge is `X = 337.126` and fin TE is `X = 348.270` (`11.14 mm` rudder chord). `C1T1`'s `T2` runs `X = 337.126 → 341.889` = **`4.76 mm` long = only `42.7%` of rudder chord**, stopping **`6.38 mm` short of an unbroken trailing edge** with no TE notch.
   - **Visual check (`wskin8-sheet3-T2-compare.png`, Panel 2 `r-T2w4` vs Panel 4 `r-T2`):** Rather than separating the upper and lower rudder panels, `T2` groove-only reads as a stubby blunt horizontal **dead-end tick/scratch** protruding less than halfway into unbroken red plastic (and already falls below the `G-VIS` floor at `1.788 / 1.846 mm² < 2.0 mm²`).
   - **Recommendation:** **Do NOT ship stubby groove-only `T2` if a `T1 + T3 + T7 + M5-stbd` P1A build (dropping `T2` only) is cheap/clean.** If no further P1A slice is allowed, `C1T1` (`T1 + T2-stub + T3 + T7 + M5-stbd`) still beats `T3o` on net likeness because `T1` (`+9.49 mm²`) dwarfs the `T2` stub — but dropping the `4.76 mm` `T2` stub is the visually cleaner A380 fin.

---

## 3. Summary Recommendation for Lead Ruling

- **Zero skin blemishes found** on any of the four audited events (`B e2`, `B e4`, `C1T1 e3`, `C1T1 e4`) — all four read identically to N10 skin at 100% owner cameras (diffuse `≤ 0.051 mm` bead re-routing, `0.0000–0.0002 mm` outward delta vs N10).
- **Ship P2 = Graft B (`T5 + T6`)** immediately; **restore `T1` (`C1T1`)** on P1A, preferably **without** the `4.76 mm` (`42.7%`-chord) dead-end `T2` stub (`T1 + T3 + T7 + M5-stbd`).
