# N11 gear report: A380 1:200, final round d9

**Status:** digitally validated, not physically printed.

**Final round:** `d9/prod` = d8 plus item **G1v2** (wheels, g1alt ruling). M1 and M3 are dropped. See "## d9" below. The d8 text that follows it is the base round's record; where the two differ, "## d9" wins.

## d9

**Round:** `d9/prod` = the published N10 gear r9/e plus items **G2, M2 and G1v2** (`N11_ITEMS=g2,m2,g1v2`; `d9/build_prod.log`). 60 STLs differ from r9/e, all inside the items' allow-lists. The full no-regression chain (`chain_n11.sh`) on d9 ends `CHAIN EXIT 0` (`d9/chain.out`). Its sub-step EXIT 1 lines for gates, mg C02 and mg C02 seat are the same as d8's. `d9/chain.out` (13:55) predates the fix of the co-covered "without m2" control (see "No-regression" below), so its gather line (230 / 157, 2 not failing) is superseded by the regenerated `d9/gate-lines.txt`. Digitally validated, not physically printed.

**Evidence file:** `d9/gate-lines.txt`. The counts below were re-checked with grep at 14:18, after the finishing lines were added:
- 257 GATE lines by the gather rule, **0 FAIL**. `grep -c '^GATE'` = 193 and `grep -cE '^GATE [^:]* FAIL'` = **0**.
- 174 CONTROL/CTL lines (`grep -cE '^(CONTROL|CTL)'`), **0 not failing or absent**: no line carries CONTROL BROKEN or DID NOT FAIL. 142 CONTROL lines and 25 CTL lines read "NEGATIVE CONTROL OK". The other 7 are stand, peg and mass lines carried from the r9/e chain (PEG-FIT, S-AXIS, STRESS, MASS-fore, BED-shift, TIP-front-cut, S-STAND), and each ends "-> FAIL (as required)".
- Evidence for dropped and withdrawn items (G1 v1, G3, G4, G5, M1, the G1v2 hubcap sweep) is prefixed INFO and is not counted. M3's evidence is not in this file: it is in `d9x/m3.cad.out` and `d9x/m3.dep.out` (`progress.log` 13:41).

**Plates** (full sha256 of the plate G-code in `d9/prod/sliced.3mf`; the 3MF file's sha256 is 060455a7a0f9…):
- **P5 (G1W):** `a6b8766a40fb575ddf26ddd70d91072bb948c0f72db2ecd05e43bb5f9d2610c0` (the same as d8)
- **P6 (G1A):** `db943c6ecabceddf46fdffdb1bf8837303d52b643b7a97bb6fb711ceab22dbd7`
- **P3 C1 (controls, kit P8):** `44a9b87e6397eea4223dcf7cb7b8993f82e3945c8fef58e803a41764293fb0f2`. It has the same paths as r9/e (57/57 layers, 59840/59840 moves, no E deltas); only the object order changes the sha.

### d9 items
| Item | d9 | Deciding evidence |
|---|---|---|
| G2 W leg doors | **IN** | G-DOOR-W WR/WL PASS (CAD 0.6500, chamfer 0.27); G-DOOR-W+ PASS (bottom 3.6026, 5.0000 over 34 rows); G-VIS gear-wing 22.227 mm², side 2.488 mm²; 3 + 1 controls fail |
| M2 brake discs | **IN** | G-BRAKE 16/16 braked, 4/4 aft clear [G1A db943c6ecabc]; G-VIS per gear at gear626, with G1v2 present: WR 5.161, WL 5.304, BR 6.340, BL 6.283 mm²; 2 controls fail |
| G1v2 wheels (g1alt ruling) | **IN** | hubcap R 0.75; G-RIM-v2 22/22 PASS; G-BYTE-WHEEL 0.000 mm³; G-VIS gearside 20.352 / table-side 47.158 mm²; 5 + 1 controls fail (see below) |
| G1 v1 wheel dish | **DROPPED** | G-RIM 0/22 in d1 and d2; superseded by G1v2 |
| G3 N lamp bar | **DROPPED** after 2 fallbacks; stays dropped after the F3 screen (see "## G3c") | G-NLG-DETAIL/G3 still FAILS in d6 (body-Z side bevel): deposited unsupported area 0.0970 mm² (worst 0.0685 at Z 7.545). F3 G-VIS screen on the d6 bar: best gear-nose-ams 1.700 mm² (< 2.0), so no G3c build |
| G4 steering barrels | **DROPPED** | unsupported area 1.10 mm² per barrel |
| G5 N torque link | **WITHDRAWN** by G-VIS | best camera 0.062 mm² (< 2.0) |
| G6 | **WITHDRAWN** | addendum A4 |
| M3 WLG knee knuckles | **DROPPED** (ruled fallback, ratified in M1-v2 §8) | G-KNUCKLE-CAD PASS, but G-KNUCKLE-DEP FAILS: overhang 74.9–76.2° (≤ 45 required); width 1.58–2.00 PASS; N10 control fails (`d9x/m3.cad.out`, `d9x/m3.dep.out`) |
| M1 main torque links | **DROPPED on all 4 gears** | G-VIS ≥ 2.0 fails per gear: best 1.187 / 1.187 / 1.124 / 1.124 mm² (WR / WL / BR / BL); see "M1" below |

**G1v2 gates** (`d9/gate-lines.txt`, G1v2 section):
- `GATE G-RIM-v2 PASS`: 22/22 wheels; first-layer rim R 1.539–1.617.
- Controls, each failing as required: the N10 flat disc (0/22), K-FILL (0/22), K-FLANK (0/22), K-LIP (0/22), and K-PIN (21/22).
- `GATE G-BYTE-WHEEL PASS`: the XOR against d8 outside the wheel cylinders is 0.000 mm³. Its control, a tyre nudged 0.05, gives 5.750 mm³ and fails.
- `GATE G-VIS G1v2 side+table PASS`: 20.352 / 47.158 mm².
- Hubcap sweep (INFO): R 0.80 also passes; R 0.70 fails the flank on 11 wheels.
- Cost: P6 +1.0 min, +0 colour changes.

### M1 (addendum §2-M1 and Amendment M1-v2): DROPPED on all four gears
**§2-M1 sweep:** a = 2.15 / 2.00 / 1.85 all give the same gaps: WR 0.512, WL 0.512, BR 0.154, BL 0.156. The a = 2.30 / 2.60 controls could not fail, and the amendment withdrew them. FB1 (N10 apex with width 0.85 and the boss) regressed B and showed 0 px at gear-wing, gear-body and gear626 on all 4 gears.

**M1-v2** (`d9x/m1v2`, NOSLICE; only the 4 leg-lower alloy STLs differ from d9/prod):
- `GATE G-LINK-SWEEP-v2 PASS`:
  - minimum gap WR 0.5120, WL 0.5119, BR 0.1863, BL 0.1913, against floors W 0.4843 and B 0.1812 / 0.1863;
  - the N10 reading (INFO) is 0.5843 / 0.5843 / 0.1862 / 0.1913;
  - W loses 0.072 (≤ 0.10) and B loses nothing.
- `CONTROL K-LINK-B` fails as required: BR 0.1541, BL 0.1563.
- `CONTROL K-LINK-HIT` fails as required on all 4 gears: the overlap is 0.00017–0.00022 mm³.
- `G-LINK-B-LOWER-ARM` FAILS by construction, with a Hausdorff distance of 0.6000 mm. §4 moves the B apex from 1.55 to 2.15, while §7 asks for a lower arm identical to N10. This is for the lead and does not decide anything.
- **G-WIDTH v2 + control** (finishing run):
  - Run on `d9x/m1v2s`, the same geometry built and sliced (G1A a860a3faa850), with `d9x/m1v2_width2.py`. Output: `d9x/m1v2s.width2.out`.
  - `GATE G-WIDTH-LINK-v2` **FAILS on the BR upper arm only**: 0.432 at f 0.575 over Z 0.32–0.68. At that station the deposit is two beads with a 0.002 mm seam on the arm axis (outer extent 0.933; `d9x/m1v2s.width2.probe-BR.out`).
  - The other widened arms pass: WR upper 0.705 / lower 0.850, WL 0.715 / 0.845, BL upper 0.761. The B lower arms read 0.697 / 0.702 (INFO, not gated).
  - `CONTROL K-N10-UPPER-B` (the r9/e 0.70 upper arm) fails as required: BR 0.693, BL 0.671.
- **G-VIS ≥ 2.0 per gear FAILS on all four gears.** It was re-measured at all 6 G-VIS cameras (`renders/gvis-d9-m1v2-c6.txt`). The finishing run added gear-nose and table-side; the 4 earlier cameras give exactly the same values.

| Gear | gear-wing | gear-body | gear626 (rear-low) | gearside (rear-low) | gear-nose | table-side | Best (mm²) |
|---|---|---|---|---|---|---|---|
| WR | 0 | 0 | 0 | 0 | 0 | 1.187 | **1.187 FAIL** |
| WL | 0 | 0 | 0 | 1.080 | 0 | 1.187 | **1.187 FAIL** |
| BR | 0.248 | 0 | 0 | 0.838 | 0 | 1.124 | **1.124 FAIL** |
| BL | 0 | 0 | 0 | 0.886 | 0 | 1.124 | **1.124 FAIL** |

**Missed-camera check:**
- The ruling's §4 owner gear cameras are gear-nose-ams, gear-wing-ams, gear-body-ams and the rear-low bogie close-up (gearside plus gear626).
- Gear-nose was the only one not yet rendered for M1-v2. It shows 0 px on all four gears.
- Boards: `renders/d9/gvis-m1v2c6-{WR,WL,BR,BL}.png`; the earlier boards are `renders/d9/gvis-m1v2-*.png`.

**Disposition:**
- No gear passes both the sweep and G-VIS, so there is no d9b.
- The amendment's "W keeps M1-v2" needs W to pass G-VIS, and it does not. **Both W and B keep the N10 links. This is disclosed.**
- d9/prod's 4 leg-lower STLs (body and plate) are byte-identical to r9/e.
- INFO: had M1-v2 shipped, P6 would have cost +5 s, +0.01 g and +0 colour changes (`d9x/slice_m1v2s.log`).

### No-regression (d9/prod; all PASS in `d9/gate-lines.txt`)
- **N-leg** (byte-identical to r9/e; CAD re-run labelled r9-n11-d9): DIA 1.70, FLARE 44.84°, TLINK 0.5248, BRACE (a)–(e) 0.8488 / 0.1900 / 1.1257 / 38.00° / 0.1900, STRESS PASS (its control fails). NLG brace deposited 0.7944.
- **G-SEAT** WR / WL / BR / BL: 8.82e-7 / 9.82e-7 / 8.97e-7 / 9.02e-7 (≤ 1e-6).
- **G-GLAND-DEP** WR / WL / BR / BL: 0.00088 / 0.00093 / 0.00061 / 0.00039 (≤ 0.001), the same as d8.
- **C02 W (W-FALLBACK):** 0.7340 (WL 0.7304), ≤ 0.75.
- **KEY:** 180° turn 0.312 on all four gears (≥ 0.30).
- **G-JOINT:** clearances 0.100–0.105.
- **G-STOP v2 / G-REARLOW** at pitch 14.88: world −11.30 / −11.28 / −11.15 / −11.24 (−12…−9).
- **G-FREE:** changes against r8/h2 ≤ 0.06.
- **T-STANCE:** tyre gaps max 0.0185; pitch +0.0377°, roll +0.0040°.
- **G-INSTALL d9:** 0 pairs over 810 poses, gap 0.02790 (the same as d8). Its K3 5.0° control gives 5040 pairs and fails.
- **G-COLOUR:** 28 parts, no foreign-tool deposits.
- **BYTE-ID N11 / G-FROZEN N11:** PASS (25 identical STLs, 60 differ, all allow-listed).
  - The controls "without m2 and g1v2" (56 outside) and "without g1v2" (32 outside) fail as required, as does the P6 same-paths detector.
  - The first chain run's "without m2" control could not fail, because m2's allow-list is a subset of g1v2's. It was fixed to drop co-covering items and re-run. The old logs are kept as `d9/g_r9e.log.m2only-ctl` and `d9/g_ridge_r9e.log.m2only-ctl`.

### Costs (`d9/cost.txt`; ruling §5 caps)
| Plate | d9 | r9/e | Delta (h / g / changes) | sha (d9 / r9/e) |
|---|---|---|---|---|
| P5 = G1W (plate 1) | 1.355 h / 15.81 g / 39 changes | 1.346 h / 15.86 g / 39 | +0.009 h (+0.5 min) / −0.05 g / **+0** | a6b8766a40fb / b65caa3c6802 |
| P6 = G1A (plate 2) | 1.147 h / 12.12 g / 19 changes | 1.130 h / 12.06 g / 19 | +0.017 h (+1.0 min) / +0.06 g / **+0** | db943c6ecabc / 9c0e950b7a89 |
| P3 = C1 controls (plate 3, kit P8) | 0.376 h / 1.79 g / 0 | 0.375 h / 1.79 g / 0 | +0.001 h / 0 / +0 (same paths) | 44a9b87e6397 / bfff1d5718da |
| Gear total | 2.878 h / 29.72 g | 2.851 h / 29.71 g | +0.027 h / +0.01 g / +0 | — |

`GATE COST-CAPS d9 PASS`: G1A +0 changes (≤ +12) and +1.0 min (≤ +5); G1W +0 changes (cap 0).

### Boards (`renders/d9`; before = r9/e in the published N10 blend, after = d9/prod; same cameras and settings; `renders/d9/gvis-d9-boards.txt`)
| Board | Camera | Changed area |
|---|---|---|
| `renders/d9/board-gear626.png` | rear-low bogie close-up | 57.787 mm² |
| `renders/d9/board-gearside.png` | rear-low bogie close-up, side | 22.840 mm² |
| `renders/d9/board-gear-nose.png` | gear-nose-ams | 13.668 mm² |
| `renders/d9/board-gear-wing.png` | gear-wing-ams | 44.125 mm² |
| `renders/d9/board-gear-body.png` | gear-body-ams | 33.628 mm² |
| `renders/d9/board-table-side.png` | table-side | 50.968 mm² |

- `GATE G-VIS N11-d9-gear-ams PASS`: best camera gear626, 57.787 mm².
- Control: `renders/d9/board-ctl-n10.png`, N10 against N10, 0.000 mm² at all 6 cameras; it fails as required.
- Per-item boards: `gvis-g1v2.png`, `gvis-m2-*.png`, `gvis-m1v2-*.png`, `gvis-m1v2c6-*.png`.
- All 7 board PNGs were checked to exist (900 px wide).
- The older `renders/N11-*.png` boards are d8 (12:58).

### Handoffs and files
**Handoffs:**
- **Kit repack:** P6 is replaced by the d9 plate above. P5 is unchanged from d8. P3 (kit P8) has the same paths as r9/e.
- **S-STAND and G-LIFT:** stand- and airframe-owned, and not run here. They run on s3a with `d9/prod` as the final gear directory.
- **G-INSTALL:** read-only, already PASS on d9.

**Finishing files:**
- `d9/m1v2_cams6.sh`
- `d9x/m1v2_width2.py`, `d9x/m1v2_width2_probe.py`
- `d9x/m1v2s/`
- `renders/item-m1v2c6-*`
- `d9/*.pre-fin` (backups of the line files before the finishing lines were added)

## G3c

**Ruling:** `N11-lead-fixes.md` F3 (binding): one bounded G3 try, visibility first. Step 1 is a G-VIS screen of the existing d6 bar; below 2.0 mm² means STOP, with no build and no collar lip.

**Result: STOP.** The best camera reads **1.700 mm²** at gear-nose-ams, below 2.0. G3 stays dropped. There is no G3c build and no d10, so d9 ships unchanged (P5 `a6b8766a40fb`, P6 `db943c6ecabc`). F3.5 allows no further G3 tries in N11. Digitally measured only.

**What was rendered (G3 parts only):**
- d6 (`N11_ITEMS=g2,g3,g5,m2`, `N11_G3_FLOORS=0 N11_G3_VZ=1 N11_G3_K=1.5 N11_G3_WV=0.60`) and d7 (`g2,g5,m2`) differ in **one** body STL: `N-leg__fixed__white`, d6 `bddd3e5817b3` against d7 `f1fd558c9333`. The other 19 d6-changed body STLs, including `N-leg__fixed__alloy` (`6ff3ef2509f5`), are sha-identical.
- So the d6 − d7 difference is exactly the G3 bar: front face 2.40 × 0.95, pockets at ±0.60 (0.55 × 0.30, diamond tops), white floors, the 45° lower bevel and the body-Z side bevel (k 1.5).
- **Before:** the published N10 blend plus all 20 d6-changed body STLs taken from d7.
- **After:** the same 20 STLs taken from d6.
- The bar is therefore occluded by the rest of the d6 assembly: the G5 N-leg alloy, the r9/e N-wheels and the G2/M2 main gear. The `swap.json` shas were checked in both folders.

**Counting:** the d9 method, using `gvis.py` and `swap_render.py` at the N10 settings with headless `baseline/AirbusA380.blend`, never saved.
- A pixel counts as changed when max |ΔRGB| > 10/255.
- Area = px × footprint². The PERSP depth is the bbox centre of the swapped `N-leg__fixed__white` objects: 72.7 mm at gear-nose, the same depth as G5's `gvis-d7` line.

| Camera | gear-nose | gear-wing | gear-body | gearside (rear-low) | gear626 (rear-low close-up) | table-side | Best |
|---|---|---|---|---|---|---|---|
| G3 d6, d6 context | 1.700 (3115 px) | 0 | 0 | 0 | 0 | 0.625 (10 px) | **1.700 FAIL** |
| G3 d6, d9 context (INFO) | 1.700 (3115 px) | 0 | 0 | 0 | 0 | 0.625 (10 px) | 1.700 |
| d6 N-leg (G3 + G5) vs N10, the lead's literal form (INFO) | 1.726 (3163 px) | 0 | 0 | 0 | 0 | 0.687 (11 px) | 1.726 |

- `GATE G-VIS G3-d6-only FAIL`: best camera gear-nose-ams, 1.700 mm² (≥ 2.0 required).
- `CONTROL G-VIS G3-pre-vs-pre`: 0.000 mm² at all 6 cameras. NEGATIVE CONTROL OK, so the counting adds no noise.
- **d9 context:** the N10 blend plus all 38 d9-changed body STLs (including the G1v2 N-wheels), with the d7 N-leg before and the d6 N-leg white after. G5 cancels. The reading is identical (3115 px), so the G1v2 nose wheels do not change the occlusion.
- **Depth check (INFO, `renders/g3c-bar-depth.txt`):**
  - The bar's own centroid lies at 72.45 mm, against 72.68 mm for the leg's bbox centre. Its 1716 new vertices span 70.77–73.34 mm.
  - At the bar depth the area is 1.700 × 0.994 = 1.690 mm².
  - table-side is ORTHO, so it is unaffected.
  - The verdict does not depend on the depth convention.
- **Board** (viewed): `renders/gvis-g3c-d6.png`. The magenta pixels at gear-nose are the bar, its two diamond-topped pockets and its bevels; nothing else changes. The panel captions are `gvis.py`'s fixed wording: "N10 r9e (left)" is in fact the d7-context before.
- **Not done, per the ruling:** the critic's 0.35 collar lip (pooling, A4 precedent). G3c's steeper lower faces (≤ 35° from vertical) are a printability change; the screen on the d6 bar decides.
- **Disclosure line for the README:** "G3 NLG lamp bar: dropped. The d6 bar reads 1.70 mm² at gear-nose-ams, below the 2.0 mm² visibility floor, and it failed the deposited-support gate in d5 and d6."

**Files:**
- `renders/scripts-g3c/`: copies of `swap_render.py`, `render_views.py` and `gvis.py`. The `gvis.py` copy adds only `--depth-stl`, which selects the depth objects; the pixel counting is unchanged. Also `g3c_vis_d6.sh`, `g3c_vis_d9ctx.sh` and `g3c_bar_depth.py`.
- Renders: `renders/g3c-d6-{pre,post,nleg}/` and `renders/g3c-d9ctx-{pre,post}/`, each with a `.log`. The d9-context sources are symlink folders, `renders/g3c-src-d9{pre,post}/`.
- Lines: `renders/gvis-g3c-d6.txt`, `renders/gvis-g3c-d9ctx.txt`, `renders/g3c-bar-depth.txt`.
- Boards: `renders/gvis-g3c-d6.png`, `renders/gvis-g3c-d9ctx.png`.
- Log: `progress.log` (g3c 15:05).

## d8 (base round record)

**Base round:** `d8/prod`, which is the published N10 gear r9/e plus items **G2 and M2**.

**Evidence file:** `d8/gate-lines.txt`
- 256 GATE lines by the gather rule (192 lines start with `GATE`), **0 FAIL**.
- 166 CONTROL/CTL lines, **0 not failing or missing**.
- The grep counts are the last line of the file.

**Plates (full sha256 of the plate G-code in `d8/prod/sliced.3mf`; the 3MF file's sha is a3cebb17e486…):**
- **P5 (G1W):** `a6b8766a40fb575ddf26ddd70d91072bb948c0f72db2ecd05e43bb5f9d2610c0`
- **P6 (G1A):** `be9e82f06fb114dd7a163c570310b19c4a539dc952943c3c1057e11fbdcb5e11`

| Item | Result | Round | Deciding evidence |
|---|---|---|---|
| G1 wheel dish | **DROPPED** after fallback 1 | d1, d2 | G-RIM FAIL 0/22 on both rounds; fallback 2 cannot fix the 20 main wheels |
| G2 W leg doors | **IN** | d8 | G-DOOR-W, G-DOOR-W+ and G-VIS (wing 22.227 mm², side 2.488 mm²) PASS; 3 + 1 controls fail |
| G3 N lamp bar | **DROPPED** after 2 fallbacks | d4, d5, d6 | deposited unsupported area 0.0970 mm² > 0.05 |
| G4 steering barrels | **DROPPED** (§6: drop G4 first) | d4 | unsupported area 1.10 mm² per barrel |
| G5 N torque link | **WITHDRAWN** by G-VIS (§4) | d6 | the deposited gate passes, but the best owner camera shows only 0.062 mm² (< 2.0) |
| G6 | **WITHDRAWN** by addendum A4 | — | — |
| M2 brake discs | **IN** | d8 | G-BRAKE 16/16 braked and 4/4 aft clear; G-VIS 23.094 mm², and each gear ≥ 5.153 mm²; 2 controls fail |
| M1, M3.3 | **NOT STARTED** (time box) | — | see "Not done" |

## Layout and how to rebuild

**Item modules.** Each item is one module in `items/`. Each module has `build(parts, cfg)` (it registers GEOM hooks), its deposited-path gate and its control (`python -m items.<module> gate …`):
- `g1_wheels.py`, `g2_wdoor.py`, `g3_lamp.py`, `g4_steer.py`, `g5_ntl.py`, `m2_brakes.py`.
- The registry (`MODULES`) and the shared per-item STL allow-lists (used by BYTE-ID and G-FROZEN) are in `items/__init__.py`.
- Ruled fallback levels are set through `N11_<ITEM>_FB`.
- To add G7+, add a module and a `MODULES` entry. No other module changes.

**Build and gates:**
- Build: `g1/r9/n11/build_n11.sh OUTDIR N11_ITEMS=g2,m2` (`NOSLICE=1` builds CAD only). It uses the r9/e production arguments and the pinned r9/e layout.
- Full no-regression chain: `g1/r9/n11/chain_n11.sh` (gathered by `gather_lines_r9e.py`).
- N11 sections: `tools/n11_lines.py <round>` (idempotent).
- Costs: `tools/cost.py`.
- P3 path comparison: `tools/gcode_canon.py`.
- Logs: `tools/plog.py`, writing to `progress.log`.

**Rounds.** Each round is a fresh folder:
- d0/off: no items. 0 STLs differ from r9/e prod, which proves the hooks are inert.
- d1, d2: G1.
- d3: G2 with the ruling's 4.2 taper, kept as the control.
- d4: g2, g3, g4, g5, m2.
- d5: g2, g3 (fallback 1), g5, m2.
- d5c: M2 aft-braked control.
- d6: g2, g3 (fallback 2), g5, m2.
- d7: g2, g5, m2.
- **d8: g2, m2.**

## Per item

### G2: wing leg doors (IN)
**Built** (`items/g2_wdoor.py`, WR and WL as mirrors):
- The brick becomes a door: thickness 1.00 → **0.65**. The inner plane stays at Y 31.815; the outer face is at Y 32.465.
- The outer face has 45° chamfers on its fore and aft edges. The deposited inset is 0.27.
- Addendum taper: over the lower 5.30 (Z 7.674 → 12.974) the door tapers from **5.00 to 3.60** wide. It is symmetric about X 168.10 (bottom edge X 166.30–169.90).
- No stand-off arms.

**Gates** (d8, `d8/g_door.log`):
- `GATE G-DOOR-W WR/WL PASS`:
  - CAD thickness 0.6500 over 9506 stations;
  - chamfer 0.27;
  - free edges within 0.0000 of the taper;
  - deposited minimum width **0.6271 / 0.6269** (≥ 0.55).
- `GATE G-DOOR-W+ WR/WL PASS`: bottom width 3.6026 (expected 3.6026), width 5.0000 over 34 rows.
- `GATE G-VIS G2 PASS`: best camera gear-wing-ams, **22.227 mm²**.
- `GATE G-VIS G2-side PASS`: gearside-ams **2.488 mm²**. This is the addendum's "G-VIS side ≥ 2.0".

**Controls (each fails as required):**
- the N10 1.00 brick;
- the door squeezed to 0.40 (CAD040);
- the ruling's 4.2 taper (d3), for G-DOOR-W+;
- `CONTROL G-VIS G2-d3-4.2taper-side`: 1.573 mm² < 2.0.

**Fallbacks:** none used. The binding C02 W check stays at max **0.7340 ≤ 0.75** (WR; WL 0.7304), so no taper fallback was needed.

**Deviation (disclosed):** the addendum's text says "aft edge only", but its numbers give a symmetric taper. I built to the numbers.

**Re-base:** the measured MEMBER W door slab replaces the constant MIN-MEMBER line:
- CAD 0.6499996 against ≥ 0.65, with a 1e-6 float32 STL tolerance (disclosed);
- deposited WR 0.4754 and WL 0.4755 (≥ 0.45);
- free edges ±0.12 (≤ 0.21);
- the thinned-copy controls fail.

### M2: brake discs (IN)
**Built** (`items/m2_brakes.py`):
- On every braked axle: an alloy disc, coaxial with the wheel, R 2.30, at print Z 2.65–3.25 on the tyre's inner face. It is merged into the bogie-half alloy.
- Braked: both W axles and B axles xa[0] and xa[1], so **16 braked wheels**.
- The B aft axle stays unbraked (4 wheels).

**Gates** (d8, `d8/g_brake.log`, on the deposited G1A):
- `GATE G-BRAKE PASS`: 16/16 braked wheels carry the disc on ≥ 4 band layers (minimum 5); 4/4 aft wheels are clear (maximum hit fraction 0.03 ≤ 0.25).
- `GATE G-VIS M2 PASS`: gear626-ams **23.094 mm²**.
- Per gear, at gear626 (the rear-low bogie close-up camera):
  - `GATE G-VIS M2-BL` 6.285
  - `GATE G-VIS M2-BR` 6.336
  - `GATE G-VIS M2-WL` 5.295
  - `GATE G-VIS M2-WR` 5.153

**Controls (each fails):**
- the N10 G1A (0/16);
- the B-aft-braked variant d5c (0/4 aft clear).

**Fallbacks:** none used.

**Note:** at gear-body-ams, WR and BL show 0 px because they are on the far side of that camera. The addendum allows gear-body-ams or the rear-low close-up, and the per-gear gate uses the close-up.

### G1: wheel dish (DROPPED)
**d1, as ruled:** `G-RIM FAIL 0/22`.
- The layer-1 lip is not deposited.
- First-layer alloy reaches R 0.639–0.716; the flank is 70.9°.

**d2, fallback 1 (depth and half-width 0.36):** `G-RIM FAIL 0/22`.
- The deposited flank is 46.4–54.7°, above 45°.
- 6 hubcaps cover only 0.69–0.86.

**Fallback 2 not run:** it only keeps the N-wheels flat, so it would leave the 20 failing main wheels unchanged. The item was dropped.

**Controls:** the N10 flat disc and the filled groove both fail, which confirms the gate is live.

**Evidence:** `d1/g_rim.log`, `d2/g_rim.log`.

### G3: N lamp bar (DROPPED after 2 fallbacks)
| Round | Variant | Result |
|---|---|---|
| d4 | as ruled | bar 3.6868 (> 2.40 ± 0.05); alloy floors on only 1 layer |
| d5 | fallback 1: white floors | unsupported 0.0988 mm² (≤ 0.05 required) |
| d6 | fallback 2: body-Z side bevel | unsupported **0.0970 mm²** (worst 0.0685 at Z 7.545), with width 2.4000 and pockets 0.279 / 0.281 passing |

**Cause:** in the shallow bevel layers, Arachne lays one centreline bead and switches to a two-bead loop only deeper.

**Recommendation:** bevel layers ≥ 0.8 deep, or a gusset.

**Evidence:** `d4/`, `d5/`, `d6/g_nlg.log`.

### G4: N steering barrels (DROPPED)
- d4: unsupported **1.10 mm² per barrel** (worst 0.74 at Z 7.305); the 1.08 height passes.
- Per §6 ("G3–G5: drop G4 first"), G4 was dropped.

**Evidence:** `d4/g_nlg.log`.

### G5: N torque link (WITHDRAWN by G-VIS)
- d6: `G-NLG-DETAIL/G5 PASS`: CAD link 0.6126 mm² (≥ 0.60), apex boss on 7 layers, unsupported 0.0126 mm².
- G-VIS best camera: table-side **0.062 mm²** (gear-nose 0.026), below 2.0, so it was withdrawn per §4.
- The N-leg in d8 is **byte-identical to r9/e**, so TLINK stays at 0.5248.

**Evidence:** `renders/gvis-d7.txt`, `renders/gvis-g5.png`.

### G6
Withdrawn by lead addendum A4.

### Not done: M1 and M3.3
Not started because of the time box. They come after M2 in the addendum's order.

**Risk for whoever picks them up:** the addendum requires a per-gear G-VIS at gear-wing or gear-body. In d8, WR and BL are 0 px at those cameras for M2. M1 and M3.3 would therefore likely need the rear-low close-up camera, or a mirror camera by ruling, to pass for the far-side gears.

## No-regression set (d8; the full r9/e chain re-run on d8/prod, `d8/chain.out`)
Every line below is PASS in `d8/gate-lines.txt`. Thin margins are listed first.

| Gate | Threshold | r9/e | d8 |
|---|---|---|---|
| NLG torque link (CAD) | ≥ 0.50 | 0.5248 | 0.5248 (N-leg byte-identical) |
| NLG brace (deposited) | ≥ 0.75 | 0.7944 | 0.7944 |
| BL brace v3: overlap | ≥ 0.21 | 0.2578 | 0.2578 |
| BL brace v3: aft advance | ≤ 0.21 | 0.1802 | 0.1802 |
| G-SEAT WR / WL / BR / BL | ≤ 1e-6 | 9.92e-7 / 9.30e-7 / 9.85e-7 / 8.40e-7 | 8.69e-7 / 9.74e-7 / 9.60e-7 / 9.10e-7 |
| **G-GLAND-DEP WL / WR** | ≤ 0.001 | 0.00085 / 0.00052 | **0.00093 / 0.00088** (thinner; disclosed) |
| C02 W (G-CONCEAL v3 W-FALLBACK) | ≤ 0.75 | 0.734 | 0.7340 (WL 0.7304) |
| KEY WR, 180° turn | ≥ 0.30 | 0.312 | 0.312 |
| G-INSTALL lateral gap | ≥ 0.02 | 0.0279 (N10) | 0.02790 |
| G-NLG-STRESS worst along the leg | ≤ 8 MPa | 7.88 | 7.88 |

**G-GLAND-DEP note:** the G2 door's bottom (Zg 7.674) now meets the gland plane, which narrows the margin. The peak is at Z 7.677 on both W gears.

**Other gates, all PASS:**
- **Swing / G-FREE:** changes ≤ 0.06 against r8/h2.
- **G-STOP v2 and G-REARLOW** at the §0 s3a / b10 pitch **14.88**: world −11.30 / −11.28 / −11.15 / −11.24 (in −12…−9).
- **T-STANCE, 22 down:** tyre gaps max 0.0185 against the ruled ≤ 0.02 (r9/e 0.0186). N share 15.19 % (15 ± 1).
- **Joints:**
  - G-JOINT, G-JOINT-KEY (8.5° N-leg and WR/WL/BR/BL; KEY 0.312) and G-INSERT-REG, bound to P5 `a6b8766a40fb`;
  - the G-INSTALL air reader, run read-only on `d8/prod/sliced.3mf:1` against the f139c host: 0 pairs over 810 poses, seated gap 0.03269;
  - its K3 5.0° shear control fails (5040 pairs).
- **Stops; C01, C02, C03 and C06:** pass, except the C02 items listed under "Pre-existing r9/e exit-1 items".
- **ASM-INTERFERENCE r6:** allow-list.
- **G-BLG-BRACE v3:** pass.
- **N-leg CAD re-run, label r9-n11-d8:**
  - DIA 1.70 and FLARE 44.84°;
  - TLINK;
  - BRACE (a)–(e): 0.8488, gap 0.1900, clearance 1.1257, lean 38.00°, sweep 0.1900;
  - STRESS, and its control fails.
- **G-COLOUR:** 28 parts, no foreign-tool deposits. Masses: model parts 3.7866 g (r9/e 3.7858); fixed 0.7569 (−0.052, the thinner door); bogies 3.0297 (+0.053, the discs).
- **G-RIDGE / G-FROZEN, BYTE-ID:** see the re-bases below.

**Pre-existing r9/e exit-1 items (not regressions):**
- The "gates EXIT 1" lines are the superseded G-JOINT, G-JOINT-KEY and G-MOUTH lines; gather reads the current ones.
- "mg C02 / C02 seat EXIT 1" lines: the G-CONCEAL v3 W primary lines read "-> FAIL" exactly as in r9/e. The binding W-FALLBACK GATE passes.

**Re-bases (each with a failing control; no threshold changed):**
- **BYTE-ID N11:**
  - 57 STLs are byte-identical and 28 differ, all inside the items' allow-lists (g2: 4, m2: 24).
  - P3 C1 has the same paths: 57/57 layers, 59840/59840 moves. Its sha changes only because the slicer re-orders the objects (`tools/gcode_canon.py`).
  - Controls: the allow-list without m2, and the same-paths detector on P6.
- **G-FROZEN N11:** the allow-list without m2 fails as required.
- **MEMBER:** described under G2.
- **INFO text fix in `g_r9e.py`:** the old r9/e INFO line printed a false "P2 9c0e… = be9e…". It now prints "=" or "->" from the actual sha comparison. The GATE and CONTROL lines are unchanged.

## G-VIS and renders (ruling §4)

**Method:**
- Cameras: the owner cameras at the N10 settings.
- Before: the published N10 blend.
- After: the same blend with the item meshes swapped.
- Counting: a pixel counts as changed when max |ΔRGB| > 10/255. Area = px × footprint² in model mm.
- Control: N10 vs N10 gives **0.000 mm²** at all 6 cameras.

**Provenance:**
- The G2 and M2 item renders swap d5 STLs; these are sha256-identical to the d8 STLs (2/2 and 16/16).
- The per-gear M2 renders and the after-d8 render swap d8 STLs (46/46).

**Boards, matched before (r9/e) and after (d8) at the same scale, viewed:**
- `renders/N11-gear-ams.png`: gear-nose, gear-wing and gear-body; 26.198 mm² at gear-wing.
- `renders/N11-rearlow.png`: rear-low bogie close-up (gearside plus gear626); 36.495 mm².
- `renders/N11-table.png`: table-side; 3.810 mm².
- Per item and control: `renders/gvis-g2.png`, `gvis-m2*.png`, `gvis-g5.png`, `gvis-ctl.png`.

**Lines:** `renders/gvis-d7.txt`, `gvis-d8.txt`, `gvis-d8-boards.txt`, `gvis-g2-side.txt`.
- `gvis-d8.txt` holds a traceback from a first board attempt: `swap_render.py` had overwritten `render-cams.json` with a subset of the cameras.
- The boards were re-measured in `gvis-d8-boards.txt`, and `render-cams.json` was restored from `render-cams.6cams.json`.

## Costs (`tools/cost.py`, `d8/cost.txt`; ruling §5 caps)

| Plate | d8 | r9/e | Delta | Cap | sha (d8 / r9/e) |
|---|---|---|---|---|---|
| P5 = G1W (plate 1) | 1.355 h / 15.81 g / 39 changes | 1.346 h / 15.86 g / 39 | +0.5 min / −0.05 g / **+0** | 0 changes | a6b8766a40fb / b65caa3c6802 |
| P6 = G1A (plate 2) | 1.138 h / 12.11 g / 19 changes | 1.130 h / 12.06 g / 19 | +0.5 min / +0.05 g / **+0** | ≤ +12 changes, ≤ +5 min | be9e82f06fb1 / 9c0e950b7a89 |
| P3 C1 (controls, untouched) | 0.376 h / 1.79 g / 0 | 0.375 h / 1.79 g / 0 | same paths | — | 219ca38c8d67 / bfff1d5718da |
| Gear total | 2.869 h / 29.71 g | 2.851 h / 29.71 g | +0.018 h / 0 g / +0 | kit 68 h / 920 g / 800 | — |

`GATE COST-CAPS d8 PASS`

## Handoffs (ruling §7 "Then")
- **S-STAND and G-LIFT:** these are stand- and airframe-owned. They run on s3a with `d8/prod` as the final gear directory. They were not run here: S-STAND took about 80 minutes on s3a.
- **Kit repack:** replace P5 and P6 with the d8 plates above. P3 is unchanged in content.
- **G-INSTALL:** run with the airframe's reader in read-only mode. It needs no airframe change.

## Files
- `d8/gate-lines.txt`, plus `gate-lines.gathered.txt` and `gate-lines.chain.txt` (backups before the N11 sections).
- `d8/chain.out`.
- `d8/g_door.log`, `d8/g_brake.log`.
- `d8/g_install*.log`.
- `d8/nleg_cad_b.log`. The first run used label `d8`, which the tool treats as control mode; that log is kept as `nleg_cad_b.label-d8-ctlmode.log`.
- `d8/cost.txt`.
- `renders/`.
- `progress.log`.
