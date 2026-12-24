# N10 FINAL Likeness Validation (Shape Critic)

- **Role:** `aircraft-shape-critic` (read-only on model scripts and meshes; independent STL, Blender, and visual audit)
- **Final Kit Audited:** `R/n10/air/a3/kit-b15F.gcode.3mf`
  - **Kit `sha256` (independently verified):** `321445b4be91ccd74d764717e719d475d03ddd63f34484d8c83be3625a978f6b`
- **Final Components Audited:**
  - **Airframe:** `f136j` (`R/n10/air/a2/b15/f136j`) + aft `ncg`
  - **Gear:** `r9d prod` (`R/n10/gear/g1/r9/d/prod/stl/body/`)
  - **Stand:** `b10 s2c` smooth swan S (`R/n10/air/b10/s2c/stand-world.stl`)
  - **Display Blend:** `R/n10/gear/owner/b14-r9d/N10-display.blend`
    - **Blend `sha256` (independently verified):** `963d94491e8efc80428e6068d49b5dd2a1c9dc5aa9c4db11d04ceaa67fe544df`
    - **Metadata reviewed:** `display-verify.json`, `inputs.json`
- **Visual & Quantitative Evidence Inspected:**
  - `R/n10/air/b10/render-s2c/board-626d075-vs-b10-s2c-side.png`
  - `R/n10/gear/owner/b14-r9d/`: `board-1-626d075-vs-b10-stand-side.png`, `board-2-626d075-vs-b10-gear-zoom.png`, `board-3-liftoff-photo-vs-gear-closeup.png`, `b14-2b-main-gear-side-ortho.png`, `b14-3-stand-34-low-front-left.png`, `b14-4-table-side-pitch0.png`
  - **Independent shape-critic proof artifacts:**
    - `R/n10/val/critic/board8-final-s2c-audit.png` (exact `0.5 mm` slice overlays of `626d075 × 1.81825` vs rejected `b10/s1` vs final `b10/s2c`: silhouette `X(Z)`, chord taper `dX(Z)`, centerline lean `lean(Z)`, and cross-sections at `Z = 25, 42 mm`)
    - `R/n10/val/critic/blend-direct-proof-stand.png` (direct render from `N10-display.blend` `Stand` scene confirming zero ghost meshes, kit AMS materials, clean gear detail, and smooth `s2c` swan-neck entry into belly)

> **Registration:** `board-1`, `board-2`, and `board-626d075-vs-b10-s2c-side.png` match `626d075`'s orthographic side and close-up lift-off cameras (`< 1 px` registration residual on fuselage datum and table plane `Z = 0`). `board8` aligns `626d075:AirbusA380/stl/Stand-1.stl × 1.81825`, `b10/s1`, and `b10/s2c` strictly on `Z_base = 0.000 mm` and socket mouth `M_x = 0.000 mm`.

---

## 1. Round 2 Blockers Audit

### 1.1 Stand `b10/s2c` Smooth Swan-S Neck vs `G-STAND-SWAN` Spec & `626d075` — **CLOSED (PASS)**

Independently sliced `R/n10/air/b10/s2c/stand-world.stl` every `0.5 mm` (`Z = 3.5..50.0 mm`) against `626d075 × 1.81825` and negative control `b10/s1` (plotted in `board8-final-s2c-audit.png`):

| `G-STAND-SWAN` Clause / Metric | Target Spec (R2) | `626d075 × 1.818` (Ref) | `b10/s1` (Neg. Control) | **`b10/s2c` (FINAL)** | Result |
|---|---|---:|---:|---:|---|
| **(a) Centerline lean `Z = 8..45`** | `[-40.0°, -0.5°]`, `min ≤ -30°` (monotonic, zero reversal) | `[-45.00°, -3.88°]` | `[-33.37°, +19.74°]` (**FAIL**) | **`[-37.13°, -3.57°]`** | **PASS** |
| **(b) Max curvature rate `Z = 6..47`** | `max \|d(lean)/dZ\| ≤ 8.0 deg/mm` | `34.60 deg/mm` (at `Z 38.5`) | `73.51 deg/mm` (**FAIL**) | **`5.73 deg/mm`** (at `Z 47.0`) | **PASS** |
| **(c) Wall overhang `Z = 6..47`** | Front & aft `\|ang\| ≤ 45.0°` (0 supports) | Front `[-37.6°, +20.5°]`, Aft `[-50.9°, -0.9°]` | Aft `-74.09° / +37.02°` (**FAIL**) | **Front `[-37.07°, +15.62°]`, Aft `[-43.98°, -2.38°]`** | **PASS** |
| **(d1) Sculpted foot `dX(4.0)`** | `20.0 .. 27.0 mm` | `25.46 × 16.81 mm` | `19.76 × 10.50 mm` (**FAIL**) | **`22.93 × 13.29 mm`** (`X_foot = +20.43`) | **PASS** |
| **(d2) Continuous taper `Z = 6..38`** | `dX(6) - dX(38) ≥ 6.0 mm`, non-increasing | `16.17 mm` (`max inc -0.779`) | `3.87 mm`, `+0.389` bulge (**FAIL**) | **`11.50 mm` (`max 2 mm inc -0.012 mm`)** | **PASS** |
| **(d3) Slim upper neck `Z = 40..45`** | `7.5 .. 11.0 mm` | `7.57 .. 7.68 mm` | `11.62 .. 17.94 mm` (**FAIL**) | **`9.80 × 7.00 mm`** (`-8.14 mm` vs `s1` at `Z 45`) | **PASS** |
| **(d4) Belly saddle confinement** | Flare strictly in top `≤ 4.0 mm` (`Z ≥ 46.5`), no aft anvil | `7.56 mm` at `Z 48` | `19.07 mm` anvil `Z 38..50` (**FAIL**) | **`9.81 mm` at `Z 47` → `11.61` (`Z 48`) → `13.48` (`Z 50`)**, aft `X ≤ +5.37` | **PASS** |
| **(f) Cross-section roundness** | Elliptical / stadium (`r ≥ 0.40 × dY`) | Pure ellipse (fill `0.785`) | Chamfered rect (`0.974 / 0.971`) | **Full-radius stadium (`r = 0.50 × dY`, fill `0.893 / 0.875`)** | **PASS** |

- **Visual verdict on `b10/s2c`:** Both `board-626d075-vs-b10-s2c-side.png` and `board-1` / `board-2` / `b14-2b` / `b14-3` / `blend-direct-proof-stand.png` confirm that `s1`'s rigid slanted stick, `40.4°` dog-leg kink, and giant `19.07 mm` blocky anvil chin are **completely gone**. The `s2c` swan neck is even smoother in curvature than `626d075`'s original piecewise neck (`5.73` vs `34.60 deg/mm`, `board8` Panel 3), holds a clean rounded highlight down the entire S-sweep (`b14-3`, `blend-direct-proof-stand.png`), and meets the belly with a sleek, short (`3 mm`) conical saddle.

### 1.2 F3 (`N10-display.blend` Ghost Meshes & Kit AMS Materials) — **CLOSED (PASS)**

Independently opened `R/n10/gear/owner/b14-r9d/N10-display.blend` (`sha256 963d94491e8efc80428e6068d49b5dd2a1c9dc5aa9c4db11d04ceaa67fe544df`) in headless Blender 5.2.3 LTS:
- **Object & Ghost-Mesh Audit (`G-BLEND-CLEAN`):**
  - `Stand` scene: **`59` mesh objects = `58` kit meshes (`31` `r9d` gear + `26` `f136j`/`ncg` airframe + `1` `stand-b10-s2c`) + `1` `Display floor`**. **`0`** legacy/N9 ghost objects, **`0`** hidden meshes, **`0`** orphan datablocks (`display-verify.json` `"orphans": []`, `"problems": []`).
  - `Table` scene: **`58` mesh objects = `57` kit meshes (`31` `r9d` gear + `26` airframe) + `1` `Display floor`**. **`0`** ghosts, **`0`** hidden meshes, **`0`** stand objects.
- **Materials Audit:** **`0`** meshes missing materials in either scene. Exactly `5` datablock materials matching the kit AMS palette (`AMS1 white #F3F1E9`, `AMS2 charcoal #383C42`, `AMS3 alloy #A9ADB2`, `AMS4 red #CF263B`, `Display floor #17181B`).
- **Direct Visual Verification:** `R/n10/val/critic/blend-direct-proof-stand.png` rendered directly from `N10-display.blend` (`Stand` scene) visually confirms zero colliding legacy gear, exact AMS colour separation, crisp WLG/BLG struts & braces, and smooth `s2c` swan neck.

### 1.3 Prior Gear Blockers Regression Check (`r9d` vs `r9c`) — **ALL CLOSED (ZERO REGRESSION)**
- Hash comparison of `R/n10/gear/g1/r9/d/prod/stl/body/` vs `r9/c/prod/stl/body/` confirms **every NLG, bogie, tyre, and upper-leg STL is byte-identical to `r9/c`**; only the 4 `*-leg-lower__fixed__alloy.stl` parts updated for the pin-seat stop solve.
- **F1 (NLG):** re-verified `dY = 1.700 mm` at `Z = 9.0, 10.0, 11.0`, aft alloy torque link (`n_max = 1.800 mm`), white `38.0°` forward drag brace intact — **CLOSED**.
- **F2 (BLG):** re-verified **`0` vertices** in the deleted wrong-way alloy forward-arm zone (`X < 182.6, Z > 5.8`) on `r9d` `BL-leg-lower`, and white `53.76°` aft drag brace (`566` verts, `X_max = 189.131`, bed-seated lug) intact — **CLOSED**.
- **F4 (Tyre shoulders):** byte-identical to verified `r6/d`/`r7` — **CLOSED (PASS)**.

---

## 2. Whole-Aircraft Likeness (Stand & Table Poses, Matched Cameras, Toy Cues)

### 2.1 Stand Pose (`board-1`, `board-2`, `board-3`, `b14-2b`, `b14-3`, `blend-direct-proof-stand.png`)
- **Attitude & Silhouette:** Aircraft pitched **`+14.88°`** on `b10/s2c` (`M_Z = 51.0 mm`, base `Z_min = 0.0000 mm`), matching `626d075`'s dramatic take-off presentation in `board-1` and `board-626d075-vs-b10-s2c-side.png` while preserving clean nose, crown/keel, double-deck window bands, GP7270 nacelles/pylons, wing dihedral/wingtips, flap-track fairings, and red `380` fin.
- **Independently Verified Seat-Solved Bogie World Angles (`N10-display.blend` `Stand` scene):**
  - **`WR`: `−11.302°`** (aft axle drop `1.666 mm` over `dX 8.34 mm`; matches `display-verify.json` `-11.302°` to `0.000°`)
  - **`WL`: `−11.277°`** (aft axle drop `1.662 mm` over `dX 8.34 mm`; delta `0.000°`)
  - **`BR`: `−11.153°`** (aft axle drop `3.288 mm` over `dX 16.68 mm`; delta `0.000°`)
  - **`BL`: `−11.243°`** (aft axle drop `3.315 mm` over `dX 16.67 mm`; delta `0.000°`)
  - All 4 main bogies sit cleanly inside B14's `−12° .. −9°` rear-low target, matching `626d075` (`board-2`) and the rear-low direction of the real `F-WWOW` lift-off photo (`board-3` left), with generous open belly daylight (`~2.1 mm` above `B3` in `b14-2b`).

### 2.2 Table Pose (`b14-4-table-side-pitch0.png` & `N10-display.blend` `Table` Scene)
- **Independently Verified Floor Contact:** across all `10` charcoal tyre meshes (all `22` tyres), **`minZ = 0.0000 mm` and `maxZ = 0.0000 mm`** (`0.000 mm` max gap to `Z = 0.000 mm` table plane; pitch `0.000°`).
- **Visual Likeness (`b14-4`):** Level, grounded, unmistakable A380 proportions from radome to tail cone; clean engine-to-ground daylight; NLG torque link and BLG white aft brace clearly legible even at full-aircraft scale.

### 2.3 Toy Cues Check
- **Eliminated since R1/R2:** oversized `Ø 2.15` bare NLG post, missing NLG torque link/brace, wrong-way BLG alloy forward arm, missing BLG white aft brace, `.blend` legacy ghost gear & flat grey shading, and `b10/s1`'s boxy angular stick + `19.07 mm` chin block — **all eliminated**.
- **Accepted print/override trade-offs remaining (non-blocking):** B11 `N-doors.stl` slab (`9.00 × 4.00 × 3.90 mm`), B5 `Ø 5.50 mm` captive-eye pivot drum (visually quiet under rear-low hang in `b14-2b`), and B4 F-L outboard bogie offset (`+0.50 / +0.60 mm/side`). Nothing reads as an unaddressed toy cue at display distance (`board-1`, `b14-3`, `b14-4`).

---

## 3. Three Largest Remaining Differences & Final Verdict

1. **B11-disclosed `N-doors.stl` slab (`L 9.00 × W 4.00 × H 3.90 mm`, `+2.5 mm` depth/width over scaled thin sheet doors):** reads as a small vertical white block ahead of the NLG in `b14-3` and `b14-4` (partially masking the upper NLG forward brace in pure side view). Accepted printability compromise under B11.
2. **Stand `b10/s2c` upper neck chord (`9.80 mm` at `Z 40..47` vs `626d075 × 1.818`'s `7.56–7.68 mm`, `+2.24 mm`) and foot offset (`X_foot = +20.43 mm` vs `+24.60 mm`, `-4.17 mm`):** deliberate structural/printability sizing for 1:200 3-wall stiffness and `≤ 40°` support-free lean (`S-FLEX` / `STRESS` / `S-PRINT`, vs `626d075`'s `-45°` lean). Passes every `G-STAND-SWAN` clause and matches `626d075` cleanly in `board-1`.
3. **B14 rear-low bogie world angle (`−11.15° .. −11.30°` at `+14.88°` pitch vs real `F-WWOW` lift-off photo `~−4° .. −6°` at `~+10.5°` pitch, `~5°–7°` steeper rear-low; plus B5 `Ø 5.50 mm` drum and B4 `+0.50/+0.60 mm` track offset):** binding owner visual override (`N10-owner-override-B14.md`) matching `626d075`'s dramatic take-off stance while keeping `≥ 2°` stop margin on a `0°` flat table.

### **FINAL VERDICT: `ACCEPT`**

Kit `kit-b15F.gcode.3mf` (`sha256 321445b4be91ccd74d764717e719d475d03ddd63f34484d8c83be3625a978f6b`), gear `r9d prod`, stand `b10 s2c`, airframe `f136j`, and display blend `N10-display.blend` (`sha256 963d94491e8efc80428e6068d49b5dd2a1c9dc5aa9c4db11d04ceaa67fe544df`) close every Round 1 and Round 2 shape blocker (F1–F4 and `G-STAND-SWAN`) with zero regressions and verified likeness across stand and table poses.
