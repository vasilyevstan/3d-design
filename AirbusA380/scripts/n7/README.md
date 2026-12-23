# N7 scripts: u11b stand units, P4, gates, kit-21 and views

These are the scripts that built and gated the published N7. The 5° D5 stand is plate P6. The u11b stand units for the N, WR, WL, BR and BL legs are plate P4. The airframe (P1–P3), the table set (P5) and the legs (P7) are the published N6 bytes, so they are not rebuilt here.

**Tools:**
- Python 3 with manifold3d, trimesh, shapely, numpy and scipy;
- the Bambu Studio CLI (P2S, 0.4 mm nozzle);
- Blender (`/Applications/Blender.app`) for the views.

Run the heavy steps under `memguard.py`.

**Paths:** the shell scripts expect `R` (the run root) and `src/scripts` (this folder). Set both before running.

The N5 and N6 modules these scripts import (`c3_*`, `coupon_*`, `airframe_plates`, `c2*`) are byte-identical to the copies in `../`, so they are not duplicated here. `n5_c03.py` and `n5_gear.py` are included because their bytes differ.

## Run order

1. **Build u11b.**
   - `fb.sh` sources `u11env.sh` (the u11 env) and runs `build.sh` → `n7_units_u11b.py` with `N7_U11B_BGAP=0.23 N7_U11B_FILL=1 N7_U11B_CLIP=plane N7_U11_ZCLIP=8.97 N7_U11B_TRIM=10.000`.
   - It writes the N, WR, WL, BR and BL stand units and `seats.json`.
   - The stand itself, `Stand-1.stl` at pitch 5° (P6 D5), comes from `n7_stand.py`. It needs `n7_peg_expected_1057.json`.
2. **P4 slice.**
   - `slice_p4.sh` slices the five units on P4.
   - Then G-JOINT (`n7_gjoint_u10.py`), G-WIDTH (`n7_gwidth.py`) and G-COLOUR (`n7_gcolour.py`) run on that P4.
3. **Gates.**
   - `gates2.sh` runs the SEAT-D off06 twin, the G-JOINT seat/yaw controls, SEAT-MAP, A1/A2, G-STAND, the A10-S2 end gaps, the CAD gate set and G-V4-D.
   - T-CLIP: `n7_u11_tclip.py`, then `n7_u11_tclip_verdict.py`.
   - LIP-ID: `lipfaces.py`.
   - G-INSERT-D: `ins.sh` and `wave2.sh` (`n7_u11_insert.py`, ZC 0.004, fixed datum), including the B and W cap controls.
   - R3-S: `r3_stock.py --a12` (it needs `r3_full.py`, `solid_ray.cpp` and `n7_u10_insert.py`), then `r3s_list.py`.
   - R3-S v3 (A14, the release measure): `r3_stock.py --full --full-controls` on the kit-21 print file, with C5 (`--outer-band 0 --window-depth .22`) refused by exit 2. The exact commands are in `../../data/n7-r3s-v3-main.cmd` and `n7-r3s-v3-c5.cmd`; the result is `n7-r3s-v3-kit21.json.gz`.
   - `collect.sh` gathers the logs.
4. **Kit.**
   - `run_kit21.sh`, then `run_kit21b.sh` (`kit21_*.py`, `mk_kit21.py`).
   - These assemble the 7-plate `AirbusA380.gcode.3mf` and the two editable projects, then run K-BYTES, B0, G-SLOTS, G-COST, K-PROJ, K-RESLICE and the P4 gates on the reopened kit P4.
   - **Do not re-slice P4.** The shipped P4 is the reopened fixpoint `f0eaf62e…`. A fresh slice of `u11b/p4` gives different deposits on 20 layers.
5. **Views.**
   - `n7_views_u11b_marker.py` (`marker.py`), then `n7_views_u11b_run.sh`.
   - These pose the blend at 5° and check it: pitch 5.000°, WR/WL +14.000°, BR/BL +5.000°.
   - They render the stand-side, owner-cam, BLG and diff boards.
   - `n7_views_top.py` renders the top-level `views/` stand, stand-side, liftoff and gear-nose/body/wing images (`-ams`, `-grey`) from the posed N7 blend in the published look of `../n6/n6_scene16.py` (Workbench, AgX, world 0.93, cavity, shadows off, 1600 × 1000). The liftoff camera is rebuilt in the stand frame as published; the gear cameras ride with the aircraft and now show the stand units. Run it on a copy of the blend: `Blender -b --factory-startup COPY.blend -P n7_views_top.py -- OUT_DIR d5.json [N6_CAMS.json]`; the optional camera dump of the published blend checks that every camera matches it.

`tmpclean.py` removes this run's own exited Bambu temporary folders only.

## Challenger R3-S probe (A14 v3)

- `r3_stock.py`, `r3_full.py` and `solid_ray.cpp` in this folder are the challenger's probe, byte-identical to its `n7/r1/challenger-r3/` copies (`40247de5…`, `253f0646…`, `4cc26df2…`). Keep the three together; `r3_full.py` compiles `solid_ray.cpp` with the local `c++`.
- `challenger-r3/README.md` is the challenger's own run guide. Its `challenger-r3/…` paths are relative to the `n7/r1` run directory, where the three files sat in `challenger-r3/`.
- `challenger-r3/br_strip.py` measures the connected BR over-cap strip (the witness anatomy behind the lead final §1) and the in-domain C3′ patch (§2). It imports `r3_stock` and `r3_full` from this folder, runs from `n7/r1`, and writes `br-strip-and-c3.json` next to itself (published as `data/n7-r3s-v3-challenger-br-strip-and-c3.json`).
- The challenger's findings are `data/n7-r3s-v3-challenger-RESULTS.md`.
