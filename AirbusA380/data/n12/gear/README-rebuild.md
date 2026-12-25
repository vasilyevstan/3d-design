# AirbusA380.blend (N12): rebuild with one command

Every kit object of the blend (scenes Stand and Table) is its print STL registered rigidly into the body frame. There are no display
parts: the blend and the views show exactly what prints. What the printed parts add over N10's display parts is in
`DISCLOSURE-kitmatch.md`.

## The command

```
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
bash n12/gear/scripts/n12/gear/publish/final_run_n12.sh --stand n12/air/s4/s4a --p3 kit-b18
```

`scripts/n12/gear/publish/final_run_n12.sh` is the published copy of the driver. It runs the master scripts in
`n12/gear/scripts/n12/gear/publish`. The stand and the P3 rows can be swapped, and the final kit can be dropped in:

- `--stand DIR`: a stand deposit with `stand-body.stl`, `stand-world.stl` and `sliced.3mf`. The default is `n12/air/s4/s4a`.
- `--p3 kit-b18 | SLICED.3mf[:PLATE]`: the P3 nacelle rows. The default `kit-b18` uses the stl-b18 bytes. A sliced P3 plate (for
  example the charcoal starter, once it passes CAPS P3) is extracted part by part; its names must equal the kit-b18 P3 names.
- `--pitch DEG --pitch-src TEXT`: overrides the Stand pitch. By default the pitch is the stand's settled S-AXIS, read from
  `<stand>-gates-world.log`, first `GATE S-AXIS` line, `shipping-wc ... seat 10.00 -> P`.
- `--kit KIT.gcode.3mf STL-DIR HANDOFF.txt`: the final kit. Its print set (STL-DIR) is built with `mk_printset_n12.py --kit`, which
  takes every plate from exactly the kit's plate sources; its log `<STL-DIR>.log` must end `PRINTSET ... kit <sha8> ... -> PASS`. When
  the kit sits in a conductor pack (`kit-inputs-<n>.json` and `<tag>-packrec.json` beside it), `kit_plates_n12.py` first checks every
  kit plate G-code against its source 3MF plate (KIT-PLATES, sha256 + md5; P1F/P1A/P2 == kit-b18; 3 controls); any mismatch stops
  the run. Without `--kit`, `mk_printset_n12.py` first builds the N12 pre-kit print set
  `n12/gear/printset/n12-<stand>-p3<p3>` from the deposits:
  - P1F, P1A, P2, C1 and G1W are the kit-b18 bytes (`n11/air/a3/stl-b18`, through `kit-b18-handoff.txt`);
  - G1A comes from `n12/gear/e1/prod/sliced.3mf` plate 2;
  - P0 comes from `n12/gear/p0/p0n12/sliced.3mf`;
  - Stand-1 comes from `<stand>/sliced.3mf` plate 1;
  - P3 is as above.
  The extractor is checked on kit-b18 first (EXTRACT-CHECK, with a control).
- `--out DIR`: the default is `n12/publish/gear`. The run refuses n10, n11 and n12/air.
- `--no-render`: a dry run. Every gate runs; no views or boards are made.

## What it runs

It stops at the first failure. Every Blender step runs headless with `--python-exit-code 1`.

1. **KIT-SHA.** The kit's sha256 must equal the handoff's. The current OUT moves to `<OUT>-superseded-YYYYMMDD-HHMM`. An unfinished
   OUT (no `SHA256SUMS`) is parked in `n12/gear/finalwork/<tag>/unfinished-*`. The master scripts are copied to
   `scripts/n12/gear/publish` and run there, with their logs next to them.
2. **Inputs.** These scripts run in turn:
   - `mk_inputs.py` writes `inputs.json` (kit, stand, pitch and its source line);
   - `mk_swap.py` re-hashes the handoff rows (HANDOFF);
   - `prep_pose.py` puts the bogies at the deposited hangs (`n12/gear/handoff/hang.json`) and runs HANG CHECK and THETA CHECK, with
     controls;
   - `check_stand.py`, `check_table.py` and `mk_display_inputs.py --refs`.
3. **KIT-ROWS.** `kit_rows.py` registers each print part onto its body-frame reference and writes it into the body frame
   (`n12/gear/kitrows/<tag>`). Each row must be a rigid copy of its print STL, with det +1 and a residual ≤ 1e-4 mm. Each part is then
   either SAME as its reference or DIFFERS; when it differs, the blend takes the print. There are 4 controls, and each must fail.
4. **Blend.** `verify_inputs.py` (INPUT SHA CHECK), `mk_display_inputs.py`, then `build_display.py` writes `AirbusA380.blend`:
   - Stand: the settled pitch on the stand, with the bogies at the deposited hangs. The blend opens here.
   - Table: pitch 0, 22 tyres down.
5. **G-BLEND-CLEAN, VERIFY-OBJECTS, KIT-MATCH.**
   - `verify_display.py`, `verify_display_post.py` and `run_controls.sh` run 8 planted controls on the saved blend.
   - `verify_objects.py` runs with its controls.
   - `kit_match.py` must PASS on every object, with 11 controls.
6. **Stand heights, G-BOGIE-DIR, G-TAILSTRIKE.** These read the saved blend, with the N11 blend copy as the control.
   - `stand_heights.py` measures the stand heights.
   - `blend_read_n12.py` and `g_bogie_dir_n12.py` check the world bogie angles: W +7.0..+10.0 and B +0.5..+3.0 on all four hands.
     - Controls: N11 and level must FAIL; the reading must not change under a +10 shift.
   - `g_tailstrike_n12.py` is the A2.3 final-blend reader: `blend_read_n12.py` reads the actual Stand-scene objects (posed bogies as
     placed; every exterior object of P1F/P1A/P2/P3), reposes them over pitch 9.70..10.25 (step 0.005) x hang -0.5/0/+0.5 about the
     rear outer-tread cut recomputed per state. Pass: Δ ≥ +2.00 mm and |blend − deposit replay| ≤ 0.20 mm at the worst state (the
     challenger's replay +2.37659 at 10.25 / −0.5); the gate result is min(deposit replay, final blend), with its witness.
     - Controls: the N11 scene (−5.47) and the final blend reposed at 11.25° must FAIL; +10 mm Z invariance ≤ 1e-3.
     - A gap > 0.20 or a FAIL stops the run (A2.3: stop and report).
7. **Renders** (skipped with `--no-render`):
   - `render_views.py` makes the 48 views (grey + AMS) and `render_shadow.py` makes `rear-ams-shadow.png`.
   - The N11 blend is re-rendered read-only into `views/n12/_src/n11`. These files are not published; each must equal the GIT N11
     view (identity 0).
   - `pnp_cams_n12.py` re-fits the critic's PnP cameras on the model (PNP-CAMCHECK).
   - `owner_cam_n12.py` solves the owner camera on the N11 blend.
   - `render_pnp.py` renders the photo pairs, the runway side view and the owner camera.
   - `run_gvis_n12.sh` runs G-VIS for the d9 items.
   - `proportions_n12.py` reads both blends.
   - `g_starter_n12.py` + `g_starter_gate_n12.py` (A2.4.3 G-STARTER): ID renders of the Table scene at the engine-ams camera and its
     starboard mirror; each of the four P3 starters must sit in GP7270-<E>-2 (charcoal) with 0 white starter pixels at both cameras;
     the N11 blend is the control and must FAIL (plus 3 in-memory controls). It also writes the lit matched crop
     `views/n12/engine-ams-N11-vs-N12.png` (the N11 engine view re-rendered with the same `render_views.py`) and
     `data/g-starter-n12.txt`.
   - `make_boards_n12.py` writes the boards in `views/n12` (R2.6-1..4 and the N11-vs-N12 boards), with its CHECK lines.
8. **Publish set.** `stage_publish_n12.py` writes `manifest.json`, `publish-files.txt` and `SHA256SUMS`. Then `verify_publish_n12.py`
   runs PUBLISH-SET and 3 controls, and `shasum -a 256 -c SHA256SUMS` runs last.

The gate lines go to `n12/gear/finalwork/<tag>/gates.txt` (`<tag>-dry` with `--no-render`). The stage, publish-set and `shasum -c` logs
are written after `SHA256SUMS`, so they are kept there too.
