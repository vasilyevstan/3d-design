# N9 scripts: the tail cone, APU nozzle and kit-23c

These scripts built and gated the published N9 body (plate P1, rung **V1b**). Plates P2–P7 are the published N7 kit-21 bytes and are not rebuilt here.

**Tools:**
- Python 3 with manifold3d, trimesh, shapely, numpy and scipy;
- the Bambu Studio CLI (P2S, 0.4 mm nozzle);
- Blender for the blend and views.

**Inputs:** the N6 P1 STLs and the held t1r2d tail (the THS fairing, rudder groove and fin), read from a working folder that is not redistributed. `t1_common.py` holds the body frame and the STL I/O.

## Run order

1. **Build:** `n9_build.py`.
   - **Zone at X 269.50:** t1r2d forward of it, the N6 cone aft of it to the native ring at X 278.9985.
   - **Dome:** quadratic per meridian, smoothed circumferentially (σ 3 meridians), ring pitch 0.05, ending at r 1.30 at X 281.40.
   - **Nozzle:** tube OD 2.60 / ID 1.60 to X 282.45 (protrusion 1.05).
   - **Colour and bore:** all material at X ≥ 281.00 is the alloy part. The bore floor is at X 280.20.
   - **Port:** side port Ø 0.85.
2. **CAD gates:** `n9_gates.py` runs Z0, K1–K4 and G-ZONE, each with its control.
3. **P1 project and slice:** `n9_3mf.py` writes the P1 project with the `P1-Blocker-APU` support blocker; slice it with the Bambu CLI.
4. **Deposited gates:**
   - `n9_paths.py`: P-COL″, P-BORE, P-SUP, P-ISO′, P-PORT and P-COST.
   - `n9_l2.py` with `l2_probe.py` (the challenger's): L2′(a)(b).
   - `n9_l2cov.py`: a coverage diagnostic.
5. **Kit:**
   - `kit18_sliced.py` with `kit18_spec.py` builds kit-23 (kit-21 with only P1 swapped).
   - `kit23_check.py` runs K-BYTES/B0.
   - `kit23b_repack.py` restores the kit-21 plate records.
   - `n9_plate_name.py` renames the P1 plate and nothing else, producing the published kit-23c.
6. **Final gates (lead final2) on the packed P1:**
   - `n9f2_gates.py`: P-NOZ-W, P-NOZ-E (same component) and P-NOZ-G (exit band 0.35 at Ø ≤ 0.12, else Ø ≤ 0.10, enclosed-void rule), K-BYTES and P-COST.
   - `n9f2_l2ctl.py`: L2′(c′) with the seated-gap metric and the BR +X control.
   - The challenger's independent probes are `pnoz_probe.py` and `n9_final_probe.py`.
   - The earlier kit-23 passes are `n9f_pnoz.py`, `n9f_l2.py` and `n9f_cost.py`.
7. **Blend and views:**
   - `n9_blend.py` and `n9_blend_fix.py` swap Fuselage-1…4 in both scenes.
   - `n9_views_table.py` re-renders the top-level views.
   - `n9_boards.py`, `n9f_boards.py` and `n9f_macros.py` make the boards in `views/n9/`. Their docstrings say "t1r2d", but the published boards compare N6 with N9 V1b.

The gate outputs are in `../../data/n9-*`, and the full builder record is `../../data/n9-report.md`.
