
## R3-S v3 (A14, evidence-only re-gate on f0eaf62e)

The builder helper ran this from 08:13 to 08:30 on 2026-12-23 under `files/A380-c3/review-N7/N7-lead-amendment-A14.md`. Outputs are in `u11b/r3s-v3/`. It is evidence only: no geometry, G-code, kit, registration, repo or `challenger-r3` file was changed.

### Verdict: **STOP** (A14 §7)

Two independent stop triggers:
1. **R3-S v3 FAILS on the u11b bytes.** BR fails §3 (i): 16 filtered flange-class witnesses per phase are wider than 0.02 (max **0.0215**). BL passes.
2. **Control C3 does not fail.** It reads PASSED (BAD). The challenger measures both kit-19 pins outside the ruled 0.30 / 1.00 domain (BR 0.670, BL 0.090 mm), and the script reports `in_domain False` for both, so the in-domain C3 row has no paired column (`required_control_failures_observed` C3 False on both hands).

- C1, C2, C4 and C5 fail as required.
- Agreement under A14 §6: this run is **byte-identical** to the challenger's `challenger-r3/full/kit21-a14.json` (sha256 `638cac4a…`, 64,791,582 bytes), so there is no adverse disagreement.
- Consequences under A14 §7:
  - N7 stops, N6 stays live and there is no geometry pass;
  - kit-21 `eee1ed38…` must not go to publish.
- Nothing was tuned.

### Run

- **Script:** `challenger-r3/r3_stock.py`, unchanged; it imports `r3_full.py` and compiles `solid_ray.cpp`.
  - Hashes logged in the JSON and in `sha-*.txt`: r3_stock.py `40247de5…`, r3_full.py `253f0646…`, solid_ray.cpp `4cc26df2…`, README `a49bc82b…`.
- **Python:** the README's `stand-env/bin/python`.
- **Command:** the exact README `--full` command (`run.sh`, `main.cmd`), run from `R`, with one change: `--output u11b/r3s-v3/kit21-builder.json` replaces `challenger-r3/full/kit21-builder.json`, as tasked.
  - Arguments: `u11b/kit21/out/AirbusA380.gcode.3mf --host (same) --units u11b/units --layout u11b/kit21/p4gates/p4-u11b-reopened/layout.json --seats u11b/kit21/p4gates/gjoint/seats.json --gjoint-log u11b/kit21/p4gates/gjoint.log --expect-p4 f0eaf62e --full --full-controls --historical-p4 u9/kit19/out/AirbusA380.gcode.3mf --old-disc-audit --summary`.
  - Environment: `TMPDIR=u11b/r3s-v3/tmp` holds the script's own compile temp dir, which the script removed. `PYTHONDONTWRITEBYTECODE=1` was set. Neither changes the script or the measurement.
- **Exit codes:**
  - Main run: **exit 0**, 652 s (08:15:20 to 08:26:12). The measured FAIL is in the JSON.
  - **C5:** the same command plus `--outer-band 0 --window-depth .22` gave **exit 2** in 1 s with no output written. The diagnostic text is identical to the challenger's `c5.json`.
- **JSON configuration:**
  - `outer_band_mm 0.3`, `window_depth_mm 1.0`, cap 0.6, xy step 0.005, A12 radius 0.025, mode "A14 R3-S v3";
  - `absolute_offset_z` −0.075 on both hands;
  - P4 `f0eaf62e…`, P1 `db980900…`, kit-19 P4 `4da44efc…`;
  - layout `896ab8b0…`, seats `8ca81365…`, gjoint.log `cb963e0f…`.

### Same bytes, no geometry change (SHA-256 before and after)

The before snapshot `sha-before.txt` (08:15:14, taken before any run) and the after snapshot `sha-after.txt` (taken after the run) have **624 / 624 identical rows**; `sha-diff.txt` is empty. They cover:
- kit `eee1ed3838b8cad8…` and all 7 plate G-codes, including **P4 `f0eaf62ebf76a73f…`** and P1 `db980900…`;
- all 93 files in `u11b/units` and `units-final.ok`;
- the gate P4 `u11b/p4` (39 files) and the reopened P4 staging (39 files);
- the R3 inputs (88 rows): seats, gjoint.log, the k13 P1 source and its plate 1, the kit-19 3MF and its P4 `4da44efc…`, the u9 layout and the u9 units;
- the 4 `challenger-r3` sources;
- the 352 `src/scripts/*.py` files.

### Gate and control summary

| Item | BR | BL |
|---|---|---|
| Stock §3 (i)–(iii), phase 1 / phase 2 | **FAIL / FAIL**: filtered witnesses > 0.02 = **16 / 16** (max 0.0215 / 0.0215); stable over cap 0 / 0; crossings 0 / 0; out-of-mouth host misses 0 / 0 | **PASS / PASS**: all blockers 0; 30 / 0 filtered runs, all 0.000 wide |
| Raw max R3 (all filtered) | 2.0804 at [147.6893, 9.3645] / 2.0535 at [147.8418, 9.3620]; raw over cap 604 / 676 | 0.8614 at [147.797, −9.344] / 0.5207 at [147.5745, −9.3515]; raw over cap 30 / 0 |
| C1, flange-only drop 0.40 | FAIL: 121 stable, stable max 0.7992 → **OK** | FAIL: 116 stable, 0.8001 → **OK** |
| C2, flange-only drop 0.80 | FAIL: 121 stable, 1.1992, empty 0 → **OK** | FAIL: 121 stable, 1.2001, empty 0 → **OK** |
| C3, kit-19 pins | Pin 0.670 outside the domain, 0 domain columns, gate PASS → **PASSED (BAD)** | Pin 0.090 outside, 114 domain columns, 0 paired, gate PASS → **PASSED (BAD)** |
| C4, 0.30 × 0.30 planted pad | FAIL: 23 own-pad stable at 0.700 → **OK** | FAIL: 23 own-pad stable at 0.700 → **OK** |
| C5, configuration 0.0 / 0.22 | exit 2, nothing written → **OK** | (one run) |
| `stock_verdict` / `stock_and_C1_to_C4_verdict` | **FAIL / FAIL** | |

**Every BR witness wider than 0.02** (`witnesses.txt`; the full list of filtered runs is `filtered_runs_xy_width` in the JSON):
- **Phase 1:** Y 9.3445–9.346 at X 147.58928, 147.59428, …, 147.65428 (14 at 0.005 pitch), 147.67928 and 147.68428. Widths 0.0205, 0.0215, 0.0215, 0.021 ×5, 0.0205 ×8.
- **Phase 2:** Y 9.3445–9.345 at X 147.59178, …, 147.65678 (14), 147.68178 and 147.68678. Widths 0.0215 ×2, 0.021 ×6, 0.0205 ×8.
- **Where they are:** the challenger puts the X 147.67928 witness at r 1.2457 → 1.2257 from the P1 socket axis, inside the 1.605 mouth radius. A14 §3 (iii) says that radius applies to the host-missing class only; lip intervals inside it are still measured, so these count.
- **Challenger's finer check:** `spot-checks.json`, at 0.00025 spacing, covers 8 X lines from 147.67928 to 147.71428 and gives widths of 0.02025–0.02075. Two of those lines (147.67928 and 147.68428) are witnesses above. On the other six this grid reads exactly 0.0200, so the finer lattice is more adverse.

**INFO**
- **§3 members, intervals and max (host − bottom), BR ph1 / BR ph2 / BL ph1 / BL ph2:**

  | Member | BR ph1 | BR ph2 | BL ph1 | BL ph2 |
  |---|---|---|---|---|
  | flange | 20637 (2.0804) | 20554 (2.0535) | 21146 (0.8614) | 21248 (0.5207) |
  | cylinder | 58454 (2.2170) | 58167 (2.5770) | 57598 (2.0970) | 57380 (2.0970) |
  | tenon_fill | 21173 | 21283 | 21250 | 21009 |
  | brace | 1908 (1.4982) | 1871 (1.4987) | 1817 (1.4986) | 1807 (1.4982) |
  | bta | 0 | 0 | 0 | 0 |
  | unattributed (judged as flange) | 0 | 136 | 4 | 0 |
  | mouth | 9940 | 9976 | 10541 | 10718 |

- **§3 (iv) empty columns:** BR 55,411 / 55,387, BL 54,859 / 54,816. The JSON lists the XY, CAD lip thickness and edge distance of each.
- **§4 unattributed count before and after §2** (old-disc audit, formerly unattributed → after 3D attribution):

  | Hand / phase | Formerly unattributed | Cylinder | Brace | In domain | Still unattributed |
  |---|---|---|---|---|---|
  | BR 1 | 86 | 72 | 14 | 58 | 0 |
  | BR 2 | 85 | 73 | 12 | 58 | 0 |
  | BL 1 | 75 | 64 | 11 | 49 | 0 |
  | BL 2 | 72 | 64 | 8 | 43 | 0 |

- **C3 supplement** (kit-19 stock over the whole frozen domain, not the ruled pin control): FAIL, with crossings BR 1752 / 1738 and BL 1786 / 1753.
- **Off-domain local C3 diagnostic:** BR raw max 0.5318, BL no paired column. A14's cited 0.904 / 0.891 is not reproduced.

### Agreement with the challenger (A14 §6; tolerance 0.005)

- **`challenger-r3/full/kit21-a14.json`** (same three script hashes):
  - byte-identical; leaf compare 1,667,144 leaves, **0 mismatches, max delta 0**;
  - class counts identical;
  - its 126 tabled pairs below all have delta 0.
- **`development/kit21.json`:** this challenger run records the earlier script hashes `20a35973` / `1e68bda4`.
  - 1,667,131 leaves were compared and only 2 differ: the script hash strings.
  - The max numeric delta is 0.0005, at `/units/BR-stand/historical_control/whole_frozen_domain_supplement[0]/filtered_runs_xy_width[91][2]`, a kit-19 supplement run width.
  - It lacks 13 keys that ours has: the `required_control_failures_observed` keys and `stock_and_C1_to_C4_verdict`.
- **`development/kit21-initial.json`:** this run used an older script (`fb82e2cf` / `c5d44b17`).
  - 887,025 leaves were compared and 94 differ:
    - 86 BR refined run widths;
    - BR `filtered_span_gt_0p02`, which is 0 there and 16 here, on both phases;
    - 2 phase verdicts and 1 unit verdict (PASS there, FAIL here);
    - 1 `filtered_y_sample_span_mm`;
    - the 2 script hashes.
  - 780,119 leaves exist only in ours, because the older script did not write them.
  - The more adverse result binds: FAIL, which is also the challenger's current result.
- **Pairs table (`pairs-cited.md`):** 221 pairs, **0 over 0.005**.
  - 2 pairs are not computable: A14's C3 0.904 / 0.891, because there is no paired column at the pins inside the ruled domain.
  - The A14 C1 "about 0.78 or more" is a threshold and is met: 0.79919 / 0.80007.
  - The spot-check widths differ by 0.00025–0.0005 (0.0005 vs 0.00025 lattice), and the finer lattice is more adverse.

