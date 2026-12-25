# N12 air scripts (kit-n12)

The scripts actually used for the N12 stand, the charcoal P3 starters and the kit pack, copied from the run tree. Superseded
backups (`*.n10`, `*.s3a`, `*_pre*`) are left out. The airframe plates P1F, P1A and P2 are byte-identical to kit-b18, so their
chains stay in `scripts/n11/air/` and `scripts/n10/air/`.

## Layout and run order

| Step | Script | Notes |
|---|---|---|
| Stand s4a build (10.00° CAD on the P1F socket axis, head re-lofted in the print frame) | `stand/g2_build_b10.py` (+ `g2_common.py`) | the s3c builder with the N12 pitch and head |
| Slice | `stand/slice_b10.py` | Bambu Studio CLI, kit preset |
| Socket gates: PEG-FIT, S-AXIS, S-YAW | `stand/g2_gates_b10_sock.py` | log `data/n12/air/stand/s4a-gates-sock.log` |
| Hung-gear inputs | `stand/mk_gear_pred.py` (r8-predicted hangs), `stand/mk_gear_dep.py` (the gear builder's deposited hangs) | |
| World gates: S-FLEX, S-AXIS, STRESS, MASS, TIP, S-HEIGHT, G-STAND-PROP, S-STAND, S-PRINT | `stand/g2_gates_b10_world.py` | logs `s4a-gates-world.log` (predicted hangs), `s4a-gates-world-dep.log` (deposited) |
| S-PRINT C08 scan | `stand/sprint_scan.py` (the N11 C08 reader, unchanged) | `s4a-scan.log` |
| Head-rotation control (a rigid rotation of the s3c head must fail S-PRINT) | `stand/ctl_rothead.py` | `s4a-rothead.log` |
| G-LIFT (peg, ribs, every other part over 4 poses × the bogie swing; L1, L2, K-BUMP controls) | `stand/g_lift_v4.py` → `mk_v4b.py` (lossless segment pre-filter) → `mk_v4d.py` (voxel pre-filter for the K-NECK search) | logs `s4a-glift-{b,c,d}-{pred,dep}.log`; `g_lift_v3.py` is the N11 base they patch |
| P3 charcoal starter | `p3/mk_p3.py` | splits each spinner-tip starter (Ø1.455, Z 0–2.600) into its own part on extruder 2; only P3 is re-sliced |
| G-START (landing, overlap, 0 white starter pixels; N11 P3, one-starter revert and bare-trim controls) | `p3/g_start.py`, `p3/g_start_render.py` | `data/n12/air/p3/` |
| Kit spec | `kit/mkspec.py` | writes `kit-inputs-n12.json` and `kit-inputs-n12rl.json` |
| Pack and chain | `kit/a3_kit.py SPEC OUT.gcode.3mf`, `kit/kit_chain.py SPEC KIT GATED PACKREC [--freeze]` | the N11 tools, unchanged; set `KC_STALE_STAND=<n11>/air/b10/s3c/sliced.3mf` for the stale-stand control |
| BYTE-ID (P1F, P1A, P2 = kit-b18; one flipped byte must fail) | `kit/byte_id.py` | `data/n12/kit/byteid-n12.log` |
| Docs helpers | `conductor/mk_slotmap_n12.py`, `conductor/mk_assembly_n12.py`, `conductor/stage-air-n12.sh`, `conductor/copy-n12.sh` | slot map, assembly guide, staging and repo copy |

The airframe builder's tail-strike reader (`air/ts/g_tailstrike.py`) was withdrawn by the lead (amendment 2) and is not
published. The tail-strike record is the challenger's deposit replay (`data/n12/rulings/N12-chal-val.md`) and the gear chain's
final-blend reader (`scripts/n12/gear/`).

Python: the stand-env venv (numpy, scipy, trimesh, shapely, PIL); Blender 5.x for renders; Bambu Studio CLI for slicing.

## Inputs (absolute paths)

The scripts address their inputs by absolute path under `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012`
(`n12/air`, `n12/gear`, `n11/air`, `n10`). `ABSOLUTE-PATHS.txt` lists every file that contains one; point them at a copy to rerun
elsewhere.
