# AirbusA380.blend: rebuild from a kit

Every kit object of the blend (scenes Stand and Table) is its kit print STL registered rigidly into the body frame. There are no display
parts: the blend and the views show exactly what prints (conductor decision). This replaces the swap-row rebuild (`rebuild_swap.sh`,
`swap_rows.json`) of the earlier N11 stagings. What the printed parts add over N10's display parts is in `DISCLOSURE-kitmatch.md`.

## The command

```
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
bash n11/gear/tools/final_run.sh n11/air/a3/kit-b18.gcode.3mf n11/air/a3/stl-b18 n11/air/a3/kit-b18-handoff.txt
```

`scripts/n11/gear/tools/final_run.sh` is the published copy of the driver; it runs the master scripts in `n11/gear/tools/final/publish`.
A new kit needs only its three files: the `.gcode.3mf`, the print-frame STL directory (with its `SHA256SUMS`) and the handoff (its
`kit <file> sha256 <64 hex>` line and the body-frame rows). Options: `--out DIR` (default `n11/publish/gear`) and `--no-render` (dry run:
every gate, no views or boards).

## What it runs

It stops at the first failure.
1. **KIT-SHA.** The kit's sha256 must equal the handoff's. The current OUT then moves to `<OUT>-superseded-YYYYMMDD-HHMM`. An unfinished
   OUT (no `SHA256SUMS`) is not a publish set: it is parked in `n11/gear/finalwork/<tag>/unfinished-*`. The master scripts are copied to
   `scripts/n11/gear/publish` and run there, with their logs next to them.
2. **Inputs.** `mk_inputs.py` (`inputs.json` for the kit), `mk_swap.py` (handoff rows re-hashed: HANDOFF), `prep_pose.py` (THETA CHECK:
   bogies rear-low at the d9 seat-solved stops), `check_stand.py`, `check_table.py`, `mk_display_inputs.py --refs`.
3. **KIT-ROWS.** `kit_rows.py` registers each print part onto its body-frame reference (rotation det +1, then ICP) and writes it into
   the body frame (`n11/gear/kitrows/<tag>`). Each row must be a rigid copy of the print STL (same facets, Kabsch det +1, residual
   ≤ 1e-4 mm), and the reference must lie on it (median ≤ 1e-4 mm, ≥ 75 % within 1e-3 mm). Each part is then SAME as its reference
   (≤ 1e-3 mm both ways) or DIFFERS (the blend takes the print; logged in mm and mm³). It has 4 controls, which must fail.
4. **Blend.** `verify_inputs.py` (INPUT SHA CHECK), `mk_display_inputs.py`, `build_display.py` → `AirbusA380.blend`:
   - Stand: pitch 14.88 on the b10 s3c stand, bogies rear-low at the d9 stops. The blend opens here.
   - Table: pitch 0, 22 tyres down.
5. **G-BLEND-CLEAN.** `verify_display.py`, `verify_display_post.py` and `run_controls.sh` (8 planted controls on the saved blend).
6. **VERIFY-OBJECTS.** `verify_objects.py`, with its controls.
7. **KIT-MATCH.** `kit_match.py` writes `kit-match.txt` and `data/kit-match.json`. Every object's source must be its registered kit row,
   and its geometry must equal the kit print part. It must PASS on every object with all its controls. A control whose premise is void
   (its "wrong" input has the same geometry as the kit) is logged as `CONTROL PREMISE` and not counted.
8. **Stand heights.** `stand_heights.py` on the N11 blend and the N10 blend.
9. **Renders** (skipped with `--no-render`):
   - `render_views.py` makes the 48 views (Workbench, shadows off).
   - The N10 published blend is re-rendered read-only into `views/n11/_src/n10`. These files are not published; each must match the
     published N10 view (identity 0).
   - `render_shadow.py` and `shadow_lum.py` make `views/rear-ams-shadow.png`.
   - `make_boards_n11.py` makes the 6 boards and `make_critic_pair.py` the critic tail pair (N10 against N11 at 100 %).
10. **Publish set.** `stage_publish_n11.py` (`manifest.json`, `publish-files.txt`, `SHA256SUMS`), `verify_publish_n11.py` (PUBLISH-SET
   and 3 controls) and `shasum -a 256 -c SHA256SUMS`.

The gate lines go to `n11/gear/finalwork/<tag>/gates.txt` (`<tag>-dry` with `--no-render`). The stage, publish-set and `shasum -c`
logs are written after `SHA256SUMS`, so they are kept there too. kit-b18 took 23 min, of which KIT-MATCH was 13 min.
