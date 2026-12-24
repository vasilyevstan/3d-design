# N10 gear (r9e) and the N10 display blend, views and boards

These scripts build the A380 1:200 N10 landing gear round r9e and gate it. They also produce the published
`AirbusA380.blend`, the `views/` grey and AMS pairs, the `views/n10/` boards and the `data/n10-gear-*` files from the
kit-b15G ship set.

## Ship set

| Item | Value |
|---|---|
| Kit | `kit-b15G.gcode.3mf`, sha256 `3a9b9d6b8b80532d617771a3b51d34fecda71a5126f4448251025b614e058861` |
| Airframe | f139c |
| Gear | r9e prod. G1W `b65caa3c` is the re-slice; G1A and C1 are identical to r9d. |
| Stand | b10 s2c |
| Ship list and hashes | `air/a3/SHA256SUMS-b15G` (21 files) |

## Layout and provenance

The files are verbatim copies. Each one keeps its scratch path relative to `R/gear`, where
`R = /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10`. `sources.tsv` lists every file with its
original path and sha256.

| Folder | Contents |
|---|---|
| `g1/r9/e/` | The r9e round: `build_e.sh` (build and slice), `chain_e.sh` (all gates), the r9e gate scripts (`g_r9e.py`, `g_r9e_seat.py`, `g_ridge_r9e.py`, `g_insert_reg.py`), `gather_lines_r9e.py` (gate lines), `r9e_shas.py` (plate shas) and `n10_g1_asmcheck_r6.py` |
| `g1/r9/e/srcp/` | Gear sources: build, geometry, slice, gates, colour, tyres, masses, ready. r9e is r9d with the N-leg tenon sheared to the ruled 8.5° stroke above Z_L 19.935 (`n_tenon_shear` in `n10_g1_geom.py`). |
| `g1/r9/e/val/` | Frozen challenger deposit readers |
| `g1/r9/src/` | Imports of the `chain_e.sh` gate step |
| `g1/r9/work/` | Imports of the `chain_e.sh` gate step and `mg_b13.py` |
| `g1/r9/c/` | Imports of the `chain_e.sh` gate step and `asm-allow.json` / `asm_probe.json` |
| `g1/r8/work/` | Imports of the `chain_e.sh` gate step |
| `src/` | `R/gear/src` (`RR/src` in srcp) |
| `review-N10/` | The challenger validation modules, read from `N10_VAL` (the session's `files/A380-c3/review-N10`) |
| `publish/` | The display blend, verify, planted controls, views, boards, data and staging scripts |

The import closure was checked statically: every local import of every staged file resolves to a staged file.

## Scratch inputs (not in the repo)

These come from `R`:
- `air/a2/b12b/n10v6.npz` (`G1_AIR_NPZ`), `gear/g1/r6/pin` (`G1_SOCK_DIR`) and `gear/g1/r9/d/prod/parts.json` (`G1_LAYOUT_REF`).
- `air/a2/b15/sock/n10v7.npz` and `gear/g1/r9/e/sock-f136j`.
- The control rounds `gear/g1/r9/{c/prod,d/prod,d/prod-pre-rodtop,d/alt-rodtop,k3pad,t1pad}` and `gear/g1/r8/{f,g,c2_lift,c2_top1,ctl_x190h}`.
- `gear/g1/r2`.
- The ship-set STLs: f139c in `air/a2/b15/f139c` and `air/a3/blend/airframe`, r9e in `gear/g1/r9/e/prod/stl/body`, and s2c in `air/b10/s2c`.
- The s2c S-AXIS socket seat, `air/b10/gates-s2c/gates-sock.json`.

Tools:
- `PY` is the stand-env Python, with numpy, trimesh, scipy, shapely and PIL.
- `BL` is Blender 5.2.3, always run with `-b --factory-startup`.

Paths are absolute in `build_e.sh`, `chain_e.sh` and `publish/inputs.json` (`R`, `out_blend`). Edit those to rebuild elsewhere.

## Rebuild, in order

### 1. Build and slice the gear

Run from `R/gear/g1`:

```
bash g1/r9/e/build_e.sh prod 14.28 8.14 G1_NFLAT_M=0.45
```

- It writes `prod/` with STLs, then slices to `prod/sliced.3mf` with `srcp/n10_g1_slice.py`.
- It refuses to overwrite an existing round.
- `NOSLICE=1` builds CAD only.
- Build the controls the same way:
  - `ctl_z1980` with `G1_NTEN_Z0=19.80`
  - `ctl_k5deg` with `G1_NTEN_K=0.0875`

The kit (`kit-b15G.gcode.3mf`, P5 = G1W) is assembled by the air/a3 kit chain, which is not in this folder.

### 2. Run the gates

```
bash g1/r9/e/chain_e.sh
```

It runs the full r9d gate chain on `r9/e/prod`:
- joint (on the `jshadow` round)
- insert-reg, mouth, nleg-dep, asmcheck r5/r6
- `n10_g1_gates.py` (writes `prod/deposits.pkl` and `g1-gates.json`)
- rear-low, C01–C06, brace v3, ridge, colour, tyres, masses
- the seat shadow `g_r9e_seat.py`, then G-REARLOW at the S-AXIS pitch 14.88 (`seat/g-rearlow-b10.json`)
- ready

Then run, in `g1/r9/e`:

```
$PY -B g_r9e.py prod ../d/prod ctl_z1980 ctl_k5deg SOCKDIR g_r9e.json
$PY r9e_shas.py . prod
$PY gather_lines_r9e.py
```

`SOCKDIR` is the B14h fore socket folder, which holds `sockets.json` and `v3/`. The exact folder used was not
recorded in the r9e logs.

`gather_lines_r9e.py` writes `gate-lines.txt`, published as `data/n10-gear-gate-lines.txt`.

### 3. Display blend

Work from a copy of `publish/` with `inputs.json` pointing at `R`. Run `export B14R9D_OUT=$PWD` first.

1. `$PY prep_pose.py`. It reads θ_w from the r9e seat-solved G-REARLOW / G-STOP v2 lines (`inputs.json` `gate_lines`) and
   writes `pose.json`. Then `$PY check_stand.py` and `$PY check_table.py`, which checks that all 22 tyres are down at pitch 0.
2. `$PY mk_display_inputs.py`. It re-hashes all 74 source STLs against `SHA256SUMS-b15G`, the r9e `SHA256SUMS` and the
   owner/final sums, and writes `source-check.json`, `display-inputs.json` and `objects-manifest.json`.
3. `$BL -b --factory-startup -P build_display.py -- display-inputs.json` writes `AirbusA380.blend`:
   - Scenes "Stand" (pitch 14.88, bogies rear-low on the seat-solved stops) and "Table" (pitch 0).
   - Four AMS materials.
   - Workbench in the repo views look.
   - The file opens in the Stand scene.
4. Verify:
   1. `$BL -b --factory-startup AirbusA380.blend -P verify_display.py -- display-inputs.json verify-blend.json display-geo.npz`
   2. `$PY verify_display_post.py`, which checks θ_w from the saved meshes, the table tyres and the stand base, and writes
      `display-verify.json` with the blend sha256.
   3. `$BL -b --factory-startup AirbusA380.blend -P verify_objects.py -- objects-manifest.json objects-verify.json`
5. `bash run_controls.sh AirbusA380.blend` runs six planted defects:
   - ghost cube
   - orphan mesh
   - hidden kit object
   - bogie moved 0.3 mm
   - "Display floor" helper plane
   - window opening in the Table scene

   Each must FAIL; see `run_controls.log`.

### 4. Views, boards, data

1. `$BL -b --factory-startup AirbusA380.blend -P render_views.py -- <views dir>` renders 23 views as grey and AMS pairs
   (`<name>-grey.png`, `<name>-ams.png`), plus the board inputs `n10/_src/`.
   - Workbench settings: aa 16, world 0.93, STUDIO light, cavity, no shadows, AgX.
   - AMS uses MATERIAL colour with `paint.sl`. Grey uses SINGLE colour 0.5 with `rim.sl` at exposure 0.65.
   - Cameras: the repo `present.py` cameras scaled by k = 363.65/200, plus the owner cameras in `cams.json`.
   - The table plate exists in memory only.
   - Camera data goes to `render-cams.json`.
2. `$PY make_boards.py <views dir>` writes `n10/626d075-vs-N10-side.png`, `n10/stand-vs-table.png` and
   `n10/rear-low-bogie-closeup.png`.
3. `$PY make_data.py <publish dir>` writes `data/n10-gear-totals.json`, `data/n10-gear-render-manifest.json` and verbatim
   copies of the r9e gate lines, the masses and the s2c stand world gates.
4. `$PY stage_scripts.py <publish dir>/scripts/n10/gear` re-stages this folder and writes `sources.tsv`.
