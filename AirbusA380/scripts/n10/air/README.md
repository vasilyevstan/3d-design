# N10 airframe scripts (kit-b15G)

These are the scripts that built, sliced, gated and packed the N10 airframe plates (P1F fore, P1A aft) and the stand
(b10 s2c), and that packed kit-b15G (`AirbusA380.gcode.3mf`, sha256 3a9b9d6b…861). The gear plates (G1W, G1A, C1, P0)
come from the gear builder's r9e scripts.

**Paths.** The scripts carry the build machine's absolute paths:
- `AIR` = the N10 scratch folder; `P` = the stand-env Python (Blender bpy, trimesh, shapely, scipy);
- the Bambu Studio CLI is called from `bslice.sh` and `stand/slice_b10.py`.

Edit these paths before rerunning anywhere else. The build inputs (the N9 loft `air-prep/work/n9x125.npz` and the
repo's `scripts/n9/l2_probe.py`) are not redistributed here; they are in the repo's N9 tree.

Run every heavy step under memguard: `$P memguard.py --max-gb N -- $P -u <script> …`.

## Build and slice (fore body f139c)
```bash
bash runs/runf139c.sh        # env: NTONGUE_TRIM (B14i), NSOCK_SHEAR (8.5° void, B14h), NSOCK_XPLUS 0.040 (B14j), LANDFILL, NBAY_BLKBOX
                             #  -> runs/build22n.sh -> a0_build.py (+ landfill, nbay_fill, legcut, tongue_trim, chamfer, ndoor_close, nlg_move)
                             #  -> air3mf.py (Bambu project, object overrides) -> bslice.sh (Bambu CLI) -> fore.gcode.3mf
```
P1A (aft, `a2/ncg`), P2 (`a2/b10/P2`) and P3 (`a1/P3`) use the same `a0_build.py`, `air3mf.py` and `bslice.sh` chain.
Their geometry is unchanged since b15F.

## Fore-body gates (on the sliced G-code)
```bash
bash runs/gates139c-run.sh   # land_seat_v2 (production: --cad-fill landfill.stl, no --ctl), ring_v2, nbay_gates_v2 (SUP/CLR/MOUTH),
                             # nstock2 (+ --hole K-hole control), gfitn, gkey_f139, wskin6, land_diff (LAND-ID, INFO)
bash runs/run-ls.sh          # final2: land-seat release run + separate mutated controls (--ctl-del-below, no --cad-fill)
bash runs/run-wskin.sh       # final2: W-SKIN v6, per-edge; the bay/void masks never hide exterior-facing edges; challenger reproducer control
bash run_inst.sh NAME --male <gear sliced.3mf>:1 --host fore.gcode.3mf:1 --deg 8.5 …   # G-INSTALL (g_install.py, dep_read.py); K1–K4 the same with other inputs
python3 nlg_traj.py …        # the trajectory reader that reproduces the K1/K2 witnesses
```

## Stand (b10 s2c)
```bash
bash stand/run-s2c.sh        # g2_build_b10.py + slice_b10.py; then g2_gates_b10_world.py / _sock.py / g2_gate_swan.py
```

## Kit
```bash
$P a3_kit.py a3/kit-inputs-b15G.json a3/kit-b15G.gcode.3mf      # packer (G-code byte for byte, print-only, no model objects)
$P kit_chain.py a3/kit-inputs-b15G.json a3/kit-b15G.gcode.3mf a3/kit-b15G-gated-v2.json a3/kit-b15G-packrec.json [--freeze]
                                                               # K-PLATE / K-RECIPE (source digest) / K-PACK (packed plate index,
                                                               # filament maps, objects, filament records), 6 controls must FAIL
$P pcost.py a3/kit-b15G.gcode.3mf a3/kit-b15G-totals.json      # P-COST: margins >= 3.0, <= 4 colours, stand <= 80 g, caps
$P plate_margin.py …                                           # per-plate XY margin helper
$P vis_b15.py                                                  # B14i visibility check (owner display blend, Blender; <= 0.50 mm²)
$P pub_extract.py …  / bash runs/extract.sh                    # the publish stl/ extraction from the plate projects
```

## Notes
- The packed `AirbusA380.gcode.3mf` is print-only and carries no editable object overrides. The object and modifier
  settings exist only in the per-plate source projects (`editable-3mf/`).
- `land_seat_v2.py` (d) fails closed with no `--cad-fill`. `--ctl` and `--ctl-del-below` are mutated controls only, never the release run.
- `wskin6.py` counts an edge inside a mask box as exterior when it lies on the layer's deposit hull, faces out of it, and
  does not face the designed nose-bay cavity (`nbay-env.stl`) or a socket void. `--mask-exterior-too` restores the
  pre-final2 behaviour; it is used only as the K-old control, which reproduces the blind spot.
- N-STOCK guards the internal socket wall with its K-hole control. The 0.60 collar around the void covers internal stock, about 13 mm from the shell.
