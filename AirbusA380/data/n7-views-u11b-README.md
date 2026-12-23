# N7 views, u11b (BR/BL-stand units, as-seated)

This is the `views-u11/` pipeline re-run on 2026-12-23 at 07:33 for A13 ("Views: as in A12 §3, including the u9 | u10 | u11b
strip at the BLG top"). The scripts are u11b copies of the u11 ones.

**Status of the units, from the marker** (`u11b/units-final.ok`, written 07:30:38): "u11b units (A13 = u11 + B brace gap 0.23,
tenon-slot fill, flat clip plane Z 8.97, cylinder extension trimmed at |Y| >= 10.000); STATUS: final units built; G-JOINT PASS
(seats.json == u10 8ca81365), G-WIDTH exit 0; remaining gates running - report-u11b.md is authoritative". These views show the
u11b units as seated. They do not rule on the remaining unit gates; `u11b/report-u11b.md` does.

## Inputs
- **Stand units:** `R/u11b/units`. The marker's P4 is `u11b/p4/sliced.3mf`, sha256 023eb863….
  - All 43 sha256 rows in the marker were re-checked against the files before use (`marker.log`): 40 npz, units.json,
    seats.json and the P4 3mf. There were 0 mismatches.
  - **Control:** the same marker checked against `R/u11/units` gives 5 mismatches, rc 1 (`marker-ctl-u11.log`):
    BR/BL-stand-white npz, the merged BR/BL-stand npz and units.json.
- **As-seated:** `views-u11b/u11b-seated` = `n7_a6_seated.py R/u11b/units views-u11b/u11b-seated R/u11b/gates/gjoint/seats.json`.
  - That seats.json is the one the marker names.
  - **Placement uses `absolute_offset`**, the plain `stand` keys: N -0.025, WR/WL -0.005, BR/BL -0.075 mm along body z. It is
    applied once.
  - **The u11b seats equal the u10 seats** (sha256 8ca81365…, as for u11), so every u10 → u11b pixel change below is
    geometry alone.
  - `deviation_from_design` (N 0.000, WR/WL -0.005, BR/BL -0.023) is recorded in `seats-used.json` and on the boards for
    comparison only.
- **P1 body:** "N6 P1" = `n7/t1/handoff/N6-P1-TF5/Fuselage-1..4.stl`. It is identical to the published N6 mesh after the
  Rz(-45°) plate-frame registration (`p1-register.json`). Control: turning each part back +45° moves y-mid by 198 to 356 mm
  (NEGATIVE CONTROL OK).
- **Table:** the N6 fb4 table set, unchanged. **Stand:** P6 run5 at D5. **Cameras:** `review-N7/cams.json` plus the published
  cameras, as in views-u11. Renders use Workbench with paint.sl and cavity, shadows OFF, in AMS colours and in grey 0.62.

## Commands (`R = n7/r1`, headless Blender only)
```
python3 R/src/scripts/n7_views_u11b_marker.py R/u11b/units-final.ok
bash R/src/scripts/n7_views_u11b_run.sh R/u11b/gates/gjoint/seats.json "u11b G-JOINT seats (u11b/gates/gjoint/seats.json, == u10 seats 8ca81365; A13 u11b, marker 07:30:38)" R/u11b/units
```
The steps are those of views-u11 (its README, "Commands"), with u11 → u11b in every folder and file name:
- `u11b-seated/`, `iso-u11b/`, `iso-mut/`, `diff-u10/`, `diff-u10-at-u11b-seats/`;
- the boards `diff-u10-u11b-*` and `strip-u9-u10-u11b-blg-top-*`.

**u11b scripts** (`R/src/scripts/n7_views_u11b_{run.sh,marker.py,render.py,compose.py,diff.py}`):
- They are sed copies of the u11 scripts (u11 → u11b, `V11` → `V11B`). The compose label is "u11b as-seated", and the
  ruling citations name A13.
- The u11 scripts are untouched: `u11-scripts-before.sha256.txt` still checks OK after the run.
- The shared scripts are unchanged: `n7_views_u9_seats.py`, `n7_a6_seated.py`, `n7_blend_pose.py`, `n7_views_u7_angles.py`,
  `n7_views_u7_render.py` and `n7_views_u9_verify.py`.
- The repo and its blend were only read. The owner's interactive Blender was not touched.

**Dry run before the marker was used:** the whole pipeline ran with the u11 units standing in for "u11b", in a scratch folder
that was then deleted.
- All 19 steps gave rc 0.
- The 60 raw renders and the 16 iso/mut renders equal views-u11 (0 px).
- Every gate PASSES and every control fails.

**Log note:** the `progress.log` line "u11bv 07:31 marker absent" is wrong. The marker had been written at 07:30:38. The
07:33 CORRECTION line says so.

## Results (every step rc 0, 07:33:49 to 07:35:49; step list in `run.log`)
- **POSE GATE PASS** (`pose.log`):
  - Rig at D5, 5.000° nose-up.
  - Stand base level on z 0.
  - stand and stand-side pinned.
  - 15 unit meshes.
  - owner-cam, z04-main and r04-full equal D5 @ body.
  - Table scene unchanged.
  - Saved `AirbusA380-N7.blend`.
- **VERIFY PASS** (`verify-blend.log`, an independent re-open of the saved blend):
  - Rig equals D5 (dev 0), pitch 5.0000.
  - Base min z 0.00001, peak-to-peak 0 over 96 verts.
  - All 15 unit meshes equal the `u11b-seated` npz to ≤ 7.6e-6.
  - Blend minus the u11b design npz equals (0, 0, dz) to ≤ 7.6e-6 for every unit.
  - **Control:** the sign-reversed seat misses by 0.010 to 0.150 mm, so it fails (NEGATIVE CONTROL OK).
  - Collection "Gear | N7 stand set (u11b-seated, D5, glued)". P1 and READ FIRST say "N6 P1". Shadows off in both scenes.
- **GATE ANGLES PASS** (`angles.json`):
  - World front-low: WR/WL **+14.000°** (expected +14.00), BR/BL **+5.000°** (expected +5.00), pitch 5.0000.
  - The controls fail, as they must (NEGATIVE CONTROL OK): D15 re-pose (W +4.0, B -5.0), D8 re-pose (W +11.0, B +2.0) and
    sign reversed (W -14.0, B -5.0).
- **COMPOSE PASS** (`compose.json`):
  - 30 boards `<shot>-{ams,grey}.png`, each with before (published N6) on the left and after (u11b) on the right, same camera
    and crop.
  - All 15 camera pairs PASS (deviation ≤ 6.1e-5).
  - Registration against `review-N7/model-*.png` is the same as in u10 and u11:
    - owner-cam: NCC 0.342 at (4, -4) px, limit 8.0;
    - z04-main: 0.179 at (-6, -2), limit 22.1;
    - r04-full: 0.443 at (-4, 0), limit 10.8.
    - Each 80 px-shift control is lower (0.060 / 0.017 / 0.031).
- **A12 §3 set:** owner-cam, owner-cam-world, z04-main-world (canonical z04), r04-full, stand-side, stand-blg and
  stand-blg-side, each in AMS and grey.
  - Also rendered: stand-wlg / -nlg and their -side views, z04-main (body frame, not canonical), stand-gear-side-ortho,
    table-side and table-gear-side-ortho.

## Differences (pixels differing by more than 8/255)
- **GATE BEFORE PASS:** the 30 published-N6 `before` renders equal views-u10 (0 px each).
- **GATE U10-CONTROL PASS:** the 30 `diff-u10/raw` renders equal views-u10 `after` (0 px each), so the boards' left side is
  the u10 in views-u10.
- **Detector control:** owner-cam before vs after differs by 214560 px (NEGATIVE CONTROL OK).
- **GATE SEAT-ZERO PASS:** the seats are equal, so the seat-only render (`diff-u10-at-u11b-seats`) does not change. In every
  shot, seat = 0 and geometry = total (`diff-split.json`).
- **After vs views-u10** (`diff-u10.log`):

| shot | seat | u11b geometry, AMS | grey |
|---|---|---|---|
| owner-cam | 0 | 1265 | 1210 |
| owner-cam-world | 0 | 1264 | 1200 |
| z04-main-world | 0 | 1052 | 990 |
| r04-full | 0 | 119 | 109 |
| stand-side | 0 | 23 | 21 |
| stand-gear-side-ortho | 0 | 745 | 684 |
| stand-blg / -side | 0 | 4238 / 1933 | 4002 / 1777 |
| stand-wlg / -side | 0 | 2374 / 1935 (the BLG is in frame; 0 with it hidden) | 2272 / 1755 |
| stand-nlg / -side | 0 | 0 / 0 | 0 / 0 |
| z04-main (body frame), table-side, table-gear-side-ortho | 0 | 0 | 0 |

- **WLG / NLG unchanged** (`wn-zero.log`, `wn-zero.json`):
  - **GATE WN-UNITS-ZERO PASS.** For each of N, WR and WL: all 8 parts npz are sha256-identical to u10, the units.json
    -stand/-table entries are equal, the seat dz is equal, and the as-seated white, alloy and charcoal v+f are equal.
    - **Control:** the same comparator on u9 vs u11b WR/WL-stand white (changed by A10 STAY 1) reports a change (NEGATIVE
      CONTROL OK).
  - **GATE WN-PIXEL-ZERO PASS.** With the BLG hidden, stand-wlg, stand-wlg-side, stand-nlg and stand-nlg-side give 0 px u10 vs
    u11b, in AMS and grey. The full stand-nlg and stand-nlg-side renders also give 0 px against views-u10.
    - **Control:** with WL-stand white and N-stand white moved +0.05 mm, every one of the 8 renders differs by 1180 to 8148
      px (NEGATIVE CONTROL OK).
- **What changed in the units** (`units-vs-u10.log` plus the design npz; u11b vs u10, body frame, x increasing aft; "|y|"
  means both sides, mirrored):
  - **N, WR and WL:** identical (above). All table units are identical.
  - **BR/BL-stand white:** 1017 → 3131 verts (u11 had 5189). Only the bbox x max changes, 150.068 → 150.049; z 5.516..11.668
    is unchanged.
    - u10-only: 60 verts at x 147.01..150.07, |y| 10.00..11.63, z 8.00..8.54.
    - u11b-only: 2153 verts at x 146.97..150.05, |y| 10.00..11.63, z 7.70..9.04.
    - Both sets lie at |y| ≥ 10.00, the A13 trim line. In u11 they reached in to |y| 9.50 (u11-only) and 9.86 (u10-only).
  - **BR/BL-stand alloy:** the geometry is identical to u10. As in u11, the npz bytes differ only in face order.
  - **BR/BL-stand charcoal:** identical.
  - The merged BR/BL-stand npz follow the white change: 21528 → 23642 and 21556 → 23670 verts (u11: 25700 and 25728).
- **u11b vs u11, for information only** (`u11b-vs-u11.log`, `after` renders against views-u11):
  - The changes are small and lie at the BLG top: stand-blg 345 / 330 px (AMS / grey), stand-blg-side 177 / 161, owner-cam
    170 / 154, z04-main-world 113 / 105.
  - NLG, z04-main (body frame) and the table shots: 0 px.
- **Boards** (`diff-boards.json`):
  - `diff-u10-u11b-blg-{ams,grey}.png`: rows are the close-up and side close-up; columns are u10 as-seated | u11b as-seated |
    difference (red over the dimmed u11b). BLG 4238 / 1933 px (grey 4002 / 1777). The change is confined to the top of the
    BLG. No `diff-u10s11b-*` boards were made; they are only needed when the seats differ.
  - `diff-u10-u11b-wlg-nlg-zero-{ams,grey}.png`: four rows (stand-wlg, stand-wlg-side, stand-nlg, stand-nlg-side). The
    columns are u10 with the BLG hidden | u11b with the BLG hidden | u10 vs u11b (0 px each) | the +0.05 mm control (> 0 px).
  - `strip-u9-u10-u11b-blg-top-{ams,grey}.png` (A13, as A12 §3): u9 | u10 | u11b as-seated at the BLG top, in the same crop,
    shown at 2x nearest-neighbour. The crop is the top of the u10 → u11b change box plus 60 px: stand-blg [704, 275, 960, 575]
    and stand-blg-side [693, 256, 941, 556]. These are the same crops as in u11.
- **Checked by eye:** the BLG diff board, the WLG/NLG zero board, the strip and owner-cam. The red is only at the BLG top, and
  the zero board's third column has no red.

## Files
- `AirbusA380-N7.blend` (posed, stand base level, D5). sha256 0887f36411be20042d64820f945a638dfa83518c1272eaecd879385cf6e7f6c8.
- The 30 boards, the 4 diff boards and the 2 strips.
- `raw/`: 60 renders and `meta-{before,after}.json`.
- `iso-u11b/` and `iso-mut/`: the BLG-hidden renders and their +0.05 mm control.
- Control renders: `diff-u10/raw/` and `diff-u10/iso/` (u10 as-seated), and `diff-u10-at-u11b-seats/raw/` (seat split).
- `u11b-seated/`: the as-seated units.
- `seats-used.json`, `angles.json`, `compose.json`, `p1-register.json`, `diff-u10.json`, `diff-split.json`, `wn-zero.json`,
  `diff-boards.json`, `units-vs-u10.log`, `u11b-vs-u11.log`, `marker.log`, `marker-ctl-u11.log`, the other `*.log` files,
  `u11-scripts-before.sha256.txt` and this README.
