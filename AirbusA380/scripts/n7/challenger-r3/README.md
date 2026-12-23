# R3 packed-stock probe

## A14 release measurement: kit-21 and controls

Run from the existing `n7/r1` run directory. Keep `r3_stock.py`, `r3_full.py` and
`solid_ray.cpp` together. The probe compiles the helper with the local `c++` into
a temporary directory, and records the three source hashes and input hashes.

```bash
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
P=u11b/kit21/p4gates
K=u11b/kit21/out/AirbusA380.gcode.3mf
H=u9/kit19/out/AirbusA380.gcode.3mf
"$PY" challenger-r3/r3_stock.py "$K" --host "$K" \
  --units u11b/units --layout "$P/p4-u11b-reopened/layout.json" \
  --seats "$P/gjoint/seats.json" --gjoint-log "$P/gjoint.log" \
  --expect-p4 f0eaf62e --full --full-controls --historical-p4 "$H" \
  --old-disc-audit --output challenger-r3/full/kit21-builder.json --summary
```

For C5, append `--outer-band 0 --window-depth .22` to the same command:
it must exit 2 before opening or writing any measurement inputs/outputs.
The historical C3 diagnostic outside the production domain is labelled
separately; do not promote it to a valid in-domain control.

For the kit-20 comparison, change `P=u10/kit20/p4gates`,
`K=u10/kit20/out/AirbusA380.gcode.3mf`, the layout subdirectory to
`p4-u10-reopened`, the hash to `9160ed9d`, and the output filename.
Use `--units u11b/units --source-units u10/units --full` and omit
`--full-controls --historical-p4 "$H" --old-disc-audit`. This compares the two
P4 deposits with identical frozen member solids and each kit's as-seated
registration. For the builder comparison use identical class counts, compare
the raw and stable maxima per hand/phase to within 0.005 mm, and retain the
worse result. A measured `FAIL` is in JSON; an invalid configuration is a
non-zero process exit.

The full mode measures sliced stock with 3D attribution. It projects the
clipped inboard CAD lip, adds exactly 0.30 mm, searches 1.00 mm below the
underside, and classifies intervals before erosion. At least 90% of a run must
be contained in a member's exact Euclidean 0.12 mm dilation; ties use
undilated overlap and then class order (lip first). The leg continuity test
requires the same stock run to overlap the CAD leg below Z 7.923.
Unattributed white counts as flange. The `mouth` row is a non-exclusive
count of otherwise-unpaired flange/unattributed intervals within radius
1.605 mm. Empty rows list XY, nominal lip thickness, and unsigned distance
from the CAD lip edge; empties are informational under A14, whereas crossings
and out-of-mouth host misses fail. `filtered_runs_xy_width` lists contiguous
transverse runs, refined near the 0.020 mm limit. Erosion tests two finite XY
lattices and repeats surviving discs at half pitch; it is not a continuous
proof for arbitrarily small holes. No geometry, G-code, or registration is
changed.

## Legacy reproduction (not a release gate)

Run from the existing `n7/r1` run directory:

```bash
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
P=u10/kit20/p4gates
K=u10/kit20/out/AirbusA380.gcode.3mf
"$PY" challenger-r3/r3_stock.py "$K" --host "$K" \
  --units u10/units --layout "$P/p4-u10-reopened/layout.json" \
  --seats "$P/gjoint/seats.json" --gjoint-log "$P/gjoint.log" \
  --expect-p4 9160ed9d --a12
```

The positional input accepts packed P4 G-code, the kit 3MF (`--plate 4`, default), or a single-plate 3MF (`--plate 1`). `--units` supplies the exact unit print matrices, white meshes and seat meshes; `--layout`, `--seats` and `--gjoint-log` must come from the corresponding slice. `--host` supplies packed P1; its G-code must match the named Fuselage source archive (`--host-registration`, defaults to frozen k13). The script reuses the run's `src/scripts` bead parser, capsule builder and frozen airframe CAD.

JSON goes to stdout; progress goes to stderr. Distances are mm, XY is in the unit's body frame before its reported seat shift, and heights include the frozen Z offset. `c01_c05_replay` reports the two fixed historical points, both exact within the capsule model and snapped to the original 0.0005 mm Z samples (`r3_original_z_sampling_mm`). `phases` reports raw and counted maxima, column counts, missing host, lower-window crossings and a transverse width for the strongest filtered witness.

Without `--full`, the C01 CAD-valid interior mask and 0.22 mm depth remain
the defaults. Historical `--outer-band .30 --window-depth 1` diagnostics
lacked 3D member attribution and the mouth exception; use `--full` for A14.

Without `--a12`, every measured paired point above the cap counts. With it, a point counts only if all sampled points within a **0.025 mm radius** also exceed the cap, with surviving discs rechecked on a half-pitch lattice. Two XY phases default to 0.005 mm pitch (`--xy-step` can tighten it). Z intervals are intersected against the bead polygons and actual layer slabs, not sampled in Z. The neighbourhood test is a finite XY scan, not a continuous proof for sub-grid holes. The script does not alter the G-code, geometry, or registration files.
