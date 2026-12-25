# A380-800 (1:200) — Round N12 Final-Pack Shape Addendum (`aircraft-shape-critic`)

- **Role:** Independent Aircraft Shape & Detail Critic (read-only on model)
- **Candidate audited:** Final published N12 blend `R/n12/publish/gear/AirbusA380.blend` (sha256 `cee0dadfc28e0498c941d5cde2d855df689c7bac106b25c9e106ded67cc94806`, charcoal P3), final boards `R/n12/publish/gear/views/n12/*.png` (11 PNGs + `boards.json`), and all 49 top-level views `R/n12/publish/gear/views/*.png`.
- **Baseline:** Dry-run `ACCEPT` (`S/N12-critic-val.md`, dry set `R/n12/gear/dry/gear/`) and Lead Ruling **R4** (`S/N12-lead-ruling.md`).

---

## 1. Ruling R4 / Defender D08 Call — `engine-ams-N11-vs-N12.png`

- **Visual & pixel measurements (`engine-ams-N11-vs-N12.png`, `views/engine-ams.png`, `views/gear-nose-ams.png`, `views/stand-ams.png`):**
  - On `views/engine-ams.png`, **`978 px`** (`>10/255`; `1,061 px` `>2/255`, `0.07%` of frame) shifted from bright white RGB `(167, 166, 164)` down to dark charcoal RGB `(53, 57, 61)` (`−114` luminance drop, `max Δ = 155/255`), strictly on the two engine starter pins (inboard `609 px` across `53 × 60 px`; outboard `369 px` across `24 × 19 px`).
  - On `views/gear-nose-ams.png`, **`1,928 px`** (`>10/255`; `2,136 px` `>2/255`) shifted from white `(165, 164, 162)` to charcoal `(54, 58, 62)` inside the two visible intakes (`x = 920..1139`, `y = 503..661`).
  - On `views/stand-ams.png` (`387 px`, `0.02%`, `x = 814..1238`, `y = 635..694`), the glaring white chalk-peg distraction from N11 is **completely eliminated** at display distance — a clear likeness upgrade.
- **R4 / D08 verdict — DOWEL (NOT a spinner tip):**
  - In both the 2× lit close-up (`engine-ams-N11-vs-N12.png` right) and the oblique close-up (`views/gear-nose-ams.png`), the flat-ended cylindrical geometry (**`Ø1.455 × 2.600 mm`**, protruding **`+0.109 mm`** ahead of the intake lip) **clearly reads as a short charcoal cylindrical dowel / print-support stem** projecting out of the rounded spinner dome, **not** as a pointed conical GP7270 spinner tip.
  - **Binding R4 action triggered:** **SHIP charcoal P3** AND **INCLUDE the mandatory R4 README disclosure**: *"Ø1.455 × 2.600 mm charcoal print-support stem at the spinner tip, 0.109 mm ahead of the intake lip; may be snipped flush (optional)"*, correcting the stale `"Ø1.71, 6.5–7.3 proud"` wording.

---

## 2. Close-Out & Zero-Regression Check vs Dry-Run `ACCEPT`

### 2.1 Direct Blend Vertex & Material Audit (`dry` vs `publish cee0dadf…`)
- **99 / 115 meshes** across `Stand` and `Table` scenes are **100% bit-for-bit vertex and material identical (`0.0000 mm` diff)** — entire airframe, wings, N11 tail (`T1, T3, T5, T6, T7, M5`), stand `s4a` (`9.859°`), all 5 landing-gear legs, all 8 bogie beam halves (`WR +7.839°`, `WL +7.850°`, `BR +2.110°`, `BL +2.140°` world), and all 22 tyres (`Table Z_min = 0.00000 mm`).
- **Only 16 / 115 meshes changed:** exclusively the 4 engine nacelle white/charcoal split pairs (`GP7270-{InL,InR,OutL,OutR}-{1,2}` × `Stand/Table`), cleanly reassigning **`95–98` vertices per engine** (`InL ±96`, `InR ±98`, `OutL ±95`, `OutR ±96`) from `AMS1 white` (`-1`) to `AMS2 charcoal` (`-2`) with exact total vertex conservation (`0.0000 mm` shape change).

### 2.2 Top-Level Views (`R/n12/publish/gear/views/*.png`, 49 PNGs)
- **33 / 49 views** are pixel-identical (`0 px > 2/255`).
- **16 / 49 views** (exclusively the 8 AMS/grey pairs with engine intakes in view: `engine`, `front`, `gear-nose`, `liftoff`, `q34-low`, `stand`, `table-q34`, `wing-le`) changed by only **`88–2,136 px` (`0.01%–0.13%`)**, localized strictly to the darkened starter pins. **Zero regressions.**

### 2.3 Final Boards (`R/n12/publish/gear/views/n12/`, 11 PNGs)

| Board | Status | Exact Verification vs Dry-Run `ACCEPT` |
|---|---|---|
| `engine-ams-N11-vs-N12.png` | **PASS (NEW)** | `1568×830` lit N11-vs-N12 2× crop delivered (`0` white starter px); R4 call = **dowel** (ship charcoal + disclose optional flush snip). |
| `R2.6-1-photo-pairs.png` | **PASS** | Re-rendered from final blend `cee0dadf`; refit RMS `12.760 px` (`TO4`) / `25.134 px` (`TO2`), camcheck `≤ 0.0020 px`; `W +7.85/+7.84°`, `B +2.14/+2.11°` world. Persuasive side-by-side preserved. |
| `R2.6-2-runway-side.png` | **PASS** | Posed `+3.002 mm` at `9.859°`; updated caption (`+34 px` height) adds final-blend worst-case `+2.432 mm` & deposit replay `+2.377 mm` (gap `0.056 mm ≤ 0.20 mm`). |
| `R2.6-3-owner-camera.png` | **PASS** | `0 px` diff (`RMS 5.32 px` to `owner-N12.png`); clean framing and attitudes preserved. |
| `R2.6-4-proportions.png` | **PASS w/ UNADDRESSED CAPTION NOTE** | **Byte-identical (`148,703` bytes)** to dry run — the recommended 1-line caption polish separating `gland − tyre top` (`0.67 / 0.93 / 0.07 mm`) from airborne total exposed chrome piston (`3.47 / 3.76 / 4.25 mm`, vs N12 exposed NLG chrome `2.41 mm`) was **not applied**. Non-blocking text erratum (zero geometry/kit impact; clarify in README/owner note if not re-rendered). |
| `stand-vs-table.png` & `N11-vs-N12-side.png` | **PASS** | Dry-run banner removed (`−34 px` height), now citing `kit-n12.gcode.3mf` and `cee0dadfc28e0498`; `9.859°` Stand / `0.000 mm` Table 22-tyre stance intact. |
| `bogie-closeup-N11-rear-low-vs-N12-front-low.png` | **PASS** | Pixel-identical (`0 px` diff); `1.349 mm` BLG belly gap and zero stop-tab/pin-head toy cues intact. |
| `N11-vs-N12-gear.png` | **PASS** | `20,801 px` (`0.30%`) diff strictly from row 3 (`gear-nose-ams`) charcoal starter upgrade + refreshed caption; all 6 gear rows and Table stance spotless. |
| `stand-height-N11-vs-N12.png` | **PASS** | Pixel-identical (`0 px` diff); belly datum `55.14 mm`, lowest tyre `44.17 mm` above base top, stand height `69.57 mm`. |

---

## 3. Three Largest Remaining Differences vs Real A380-800 (Unchanged from Dry-Run `ACCEPT`)

1. **`S03` — Static MRW legs in Stand pose (`−2.33 to −2.88 mm` airborne chrome deficit, R3):** Disclosed in README (`11.7°` strike angle ≈ Airbus `11.5°` compressed).
2. **`S04` — Aft belly-fairing droop & `X = 240 mm` keel kink (`−0.43 to −0.93 mm`, max `−0.93 mm` at `X = 250 mm`, R6):** Deferred to next cycle.
3. **GP7270 intake charcoal print-support dowel (`Ø1.455 × 2.600 mm`, `+0.109 mm` ahead of lip, R4 optional flush snip) & print-clearance main-gear track (`+1.00 / +1.20 mm` vs AC p. 287; `N1/N2 −0.241 mm` vs MRW).**

---

## 4. Final Verdict

**VERDICT: ACCEPT** (final blend `cee0dadfc28e0498…`, charcoal P3, 49 views, and `n12/` boards — **0 geometry or likeness blockers**, **0 regressions** vs dry-run `ACCEPT`).
- **R4 binding trigger:** **Dowel (not spinner tip)** → ship charcoal P3 and include the R4 optional-flush-snip README disclosure (`Ø1.455 × 2.600 mm`, `+0.109 mm` proud).
- **Non-blocking note:** `R2.6-4-proportions.png` was left byte-identical (caption still mixes `gland − tyre top` `0.67/0.93/0.07 mm` with airborne total chrome `3.47/3.76/4.25 mm`); note in README/owner summary if not re-rendered.
