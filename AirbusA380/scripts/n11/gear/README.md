# N11 gear scripts: how d9 was built, gated and published

`scripts/n11/gear/d9/` holds copies of the scripts that built and gated gear **d9** (N10 gear r9e plus items G2, M2 and G1v2), rebuilt P0 from it, and fed the publish. `d9/sources.tsv` lists each copy with its source path and sha256. Paths below `d9/` mirror `n11/gear/`. The one exception is `d9/air/work/g_install.py`, which comes from `n11/air/work/`.

Only files are copied: no STLs, 3MFs, logs or caches. The scripts use the absolute scratch paths of the run, so run them in place under `RR`, not from this copy.
- `RR = /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012`
- `PY = ~/.copilot/session-state/12735012-…/files/stand-env/bin/python` (numpy, shapely, trimesh, manifold3d, PIL)
- G-VIS renders need Blender 4.x (`blender -b --factory-startup`).

## Inputs (scratch, read only)

| Input | Path under RR | sha256 |
| --- | --- | --- |
| Kit (gcode 3MF) | `n11/air/a3/kit-b18.gcode.3mf` | `a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73` |
| Kit print STLs | `n11/air/a3/stl-b18/` | per file in the handoff |
| Kit handoff (STL rows and shas) | `n11/air/a3/kit-b18-handoff.txt` | — |
| Kit totals | `n11/air/a3/kit-b18-totals.json` | `0cf22d323109238ccfa5a0e67b872c4ead5f11964d4cd56a79861511bd4a7c9c` |
| N10 gear r9e (pinned layout, reference STLs) | `n10/gear/g1/r9/e/prod`, `n10/gear/g1/r9/d/prod/parts.json` | — |
| N10 air inputs for the gates | `n10/air/a2/b12b/n10v6.npz`, `n10/air/a2/b15/f136j`, `n10/gear/g1/r6/pin` | — |
| N10 P0 layout | `n10/air/g3/p0r9d/plates.json` | — |
| Stand s3c | `n11/air/b10/s3c/sliced.3mf` | plate G-code `587561695031…` |

## Run order (from `RR/n11/gear` unless stated)

1. **Build d9** (CAD, STLs, slice of the G1W, G1A and C1 plates):
   ```
   bash g1/r9/n11/build_n11.sh $RR/n11/gear/d9/prod N11_ITEMS=g2,m2,g1v2
   ```
   `build_n11.sh` runs `srcp/n10_g1_build.py` and `srcp/n10_g1_slice.py` with the r9e production environment (`d9/config.json` via `tools/cfg.py`). The layout is pinned to r9e, so every part the items do not touch keeps its r9e bytes. Log: `d9/build_prod.log`.
2. **Item gates** (each item module in `items/`, with its controls):
   ```
   $PY -m items.g1v2_wheels gate d9/prod --json       # G-RIM-v2 22/22 and the controls
   $PY -m items.g1v2_wheels byte d9/prod d8/prod      # G-BYTE-WHEEL against d8 (= d9 without g1v2)
   $PY -m items.g2_wdoor gate d9/prod --json          # G-DOOR-W, G-DOOR-W+ (--ctl-taper for the taper control)
   $PY -m items.m2_brakes gate d9/prod --json         # G-BRAKE 16/16, 4/4 aft clear (--ctl-aft for the aft control)
   ```
   Logs: `d9/items/g1v2.*.out`, `d9/g_door.log`, `d9/g_brake.log`.
3. **G-VIS** (changed projected area at the owner cameras, gate ≥ 2.0 mm²):
   - Render before and after with Blender: `blender -b --factory-startup <N10 blend> -P renders/scripts/swap_render.py -- OUT SRC NAMES CAM ...`. This uses `render_views.py` and `render-cams.json`.
   - Then measure: `$PY renders/scripts/gvis.py BEFORE_DIR AFTER_DIR TAG [--cams a,b] [--board OUT.png] [--control]`.
   - Output: `renders/d9/gvis-*.txt` and the boards.
4. **Full gear chain** (the N10 no-regression gates on d9) and the gather:
   ```
   bash g1/r9/n11/chain_n11.sh $RR/n11/gear/d9 N11_ITEMS=g2,m2,g1v2
   bash d9/rerun_g_r9e.sh; bash d9/rerun_ridge.sh     # d9 re-runs (co-cover-aware BYTE-ID controls)
   $PY tools/n11_lines.py d9                          # -> d9/gate-lines.txt (257 GATE, 0 FAIL; 174 controls)
   $PY d9/make_extra.py
   $PY tools/cost.py d9/prod                          # -> d9/cost.txt (P5 / P6 / P3 against r9e)
   ```
   - The chain drivers are in `g1/r9/n11`, `g1/r9/c` and `g1/r9/work`. Their libraries are `g1/r9/n11/val`, `review-N10` and `src`.
   - G-INSTALL for the nose leg is `air/work/g_install.py`.
5. **Rebuild P0 from d9, then G-P0-ID and the pivot gates:**
   ```
   $PY p0id/p0_rebuild.py p0id/p0d9      # -> p0id/p0d9/sliced.3mf 6b9c4fad…, 46m 56s, 3.77 + 6.59 g
   $PY p0id/p0id_gate.py                 # G-P0-ID: kit-b16 P0 vs d9 (FAIL 2/10, the reason for the rebuild) -> p0id/gate-lines.txt
   $PY p0id/p0_pivot.py                  # DEPOSIT-ID + G-FIT/G-CAP/G-R/G-STOP/G-FREE on the new P0 -> p0id/pivot-lines.txt
   ```
   The air side then packs the kit (kit-b18, with P0 = `p0id/p0d9`).
6. **Publish** (from RR):
   ```
   bash n11/gear/tools/final_run.sh n11/air/a3/kit-b18.gcode.3mf n11/air/a3/stl-b18 n11/air/a3/kit-b18-handoff.txt
   $PY n11/gear/tools/final/publish/make_data_n11.py n11/publish/gear
   cd n11/publish/gear/scripts/n11/gear/publish && $PY stage_publish_n11.py $RR/n11/publish/gear && $PY verify_publish_n11.py $RR/n11/publish/gear
   cd $RR/n11/publish/gear && shasum -a 256 -c SHA256SUMS
   ```
   - `final_run.sh` builds the blend and views and stages the set. Its scripts are in `publish/` and `tools/`.
   - `make_data_n11.py` adds `data/`, these script copies, this README and `ASSEMBLY-gear.md`.
   - The restage lists the new files in `publish-files.txt` and `SHA256SUMS`. The verify must print `PUBLISH-SET PASS` and `CONTROLS 3/3 caught`.
