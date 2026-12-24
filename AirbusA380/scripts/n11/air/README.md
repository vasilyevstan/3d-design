# N11 air scripts (kit-b18)

The n11/air scripts actually used for kit-b18, copied verbatim from the run tree (superseded backups `*_pre*`, `*_v1`,
`*_v2_wskin10` are left out). Layout mirrors the run tree: `air/t1/` tail details and gates, `air/t1/ws/` deposited-path
readers, `air/b10/` stand s3c, `air/work/` shared helpers and the kit pack/chain.

## Key entry points

| Gate / step | Script | Usage (from its docstring) |
|---|---|---|
| Tail CAD build (T1, T3, T5, T6, T7, M5) | `air/work/tail_detail.py`, `air/t1/ws/swap_mesh.py`; M5 checks `air/t1/f1/*` | per-variant build + mesh swap into the N10 plate projects |
| G-WALL (clauses 1/2a/2b'/2c/3; K-RUN, K-BOTH, K-GAP, K-MERGE, K-RUN-RIM) | `air/t1/ws/g_wall.py` | `g_wall.py P1A|P2 DUMP.npz CAD.npz LINES.json LABEL [--ctl K-GAP] [--n10-as-cand] [--t5end L1,L2] [--drop T6L-71.5,T6R-71.5]` (env GW_MIDFIX, GW_KR_Z1, GW_KM_ITEM, GW_KM_FIRST) |
| any-role deposit cache | `air/t1/ws/anyrole.py` | `anyrole.py GCODE3MF:PLATE DUMP.npz WHICH(C|R) OUT.npz` |
| INSIDE-P v3 (+ K-RIM, K-SKIN-FID, K-INOUT-S, K-ITEM) | `air/t1/ws/pmask3.py` (pmask2.py = v2 base it imports) | `pmask3.py DUMP.npz CAD.npz V7.json OUT.npz LABEL [--ctl K-INOUT|K-ITEM|K-INOUT-S] [--n10-as-cand]` |
| G-REROUTE v3 (R1/R2/R3; K-BUMP2, K-DENT3, K-SHIFT, K-R1LOC, K-MISS-80, K-MISS-RIM-80) | `air/t1/ws/g_reroute.py` | `g_reroute.py DUMP.npz CAD.npz PM3.npz V7.json LABEL [--ctl NAME --at x,y,z] [--upper] [--n10-as-cand]` |
| evvis v3 (INFO) / crops | `air/t1/ws/evvis.py`, `air/t1/ws/crops.py` | |
| G-VIS | `air/t1/vis/gvis.py` | `gvis.py BEFORE_DIR AFTER_DIR TAG [--cams a,b] [--board OUT.png] [--control]` |
| G-CORE / G-POS / G-APU / G-NOTCH (CAD) | `air/t1/g_cad.py` | |
| SUP | `air/t1/g_sup.py` | |
| G-BYTE v3 | `air/t1/c02/g_byte_v3.py` (`run_ctl.sh` controls) | |
| G-SPAR-JOINT | `air/t1/c05/g_spar_joint.py` | |
| Stand s3c build/gates, G-LIFT v3 | `air/b10/src/*` (`g_lift_v3.py RUN --gear DIR --out DIR`; env `GL_BELLY`, `GL_R`), `air/b10/c08/*` (G-DIFF, C08 reader) | |
| Kit pack / chain | `air/work/a3_kit.py` (`SPEC.json OUT.gcode.3mf [--fore FORE]`, SPEC = data/kit-b18/kit-inputs-b18.json), `air/work/kit_chain.py` (`SPEC KIT GATED PACKREC [--freeze]`) | |
| Publish re-slice check / finalize | `air/pub_reslice_check.sh`, `air/mk_slotmap.py`, `air/pub_finalize.sh` (gate-line index + MANIFEST) | |

Python: the stand-env venv (numpy, scipy, trimesh, shapely, PIL); Blender 4.x for renders; Bambu Studio CLI for slicing.

## Documented inputs (absolute paths)

Scripts address their inputs by absolute path. These roots are the documented inputs; to rerun elsewhere, point them at a copy:
- `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air` — the N11 air run tree (`R`): slices, dumps, CAD npz, logs.
- `.../A380-C3-12735012/n10/air`, `.../n10/gear`, `.../n10` — the N10 baseline (published N10 plate projects and dumps used as the "N10" reference in every gate).
- `.../A380-C3-12735012/n11/gear` (relative `../../gear/d9/prod`) — the gear d9 release the stand and P0 gates read.
- `/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/` — the repo's published N10 kit, STLs and n9 scripts (G-BYTE baseline).
- `/Users/stanvasilyev/.copilot/session-state/<session>/files/stand-env` — the Python venv (interpreter only), and `.../files/A380-c3` (rulings, read-only).
- `/Volumes/Data` — appears only in comments / dead defaults.

Files containing absolute paths:
- `b10/c08/g_diff_v2.py`
- `b10/c08/mk_krib.py`
- `b10/c08/run-s3c-gates.sh`
- `b10/c08/sprint_c08.py`
- `b10/c08/sprint_scan.py`
- `b10/run-s2c.sh`
- `b10/src/g2_belly_dep2.py`
- `b10/src/g2_build_b10.py`
- `b10/src/g2_common.py`
- `b10/src/slice_b10_inf100.py`
- `b10/src/slice_b10.py`
- `mk_slotmap.py`
- `t1/c02/g_byte_v3.py`
- `t1/c02/run_ctl.sh`
- `t1/c02/run_f1.sh`
- `t1/c04/run.sh`
- `t1/c05/g_spar_joint.py`
- `t1/c05/run_joint.sh`
- `t1/c05/run_joint10.sh`
- `t1/c05/wskin6_aft.py`
- `t1/f1/g_port_clean.py`
- `t1/f1/run.sh`
- `t1/f1/run2.sh`
- `t1/g_apu_open_v2.py`
- `t1/g_apu_open.py`
- `t1/g_apu_v2.py`
- `t1/g_apu.py`
- `t1/g_byte_v2.py`
- `t1/g_byte.py`
- `t1/g_cad.py`
- `t1/g_core.py`
- `t1/g_notch.py`
- `t1/slice-run2.sh`
- `t1/ws/wskin_fid.py`
- `t1/ws/wskin7.py`
- `work/a0_build_b12b.py`
- `work/a0_build.py`
- `work/a0_parse.py`
- `work/a1_plates.py`
- `work/a3_kit.py`
- `work/a3_manifest.py`
- `work/air3mf.py`
- `work/binv.py`
- `work/bslice.sh`
- `work/chamfer.py`
- `work/gndoor.py`
- `work/memguard.py`
- `work/n9orient.py`
- `work/ncg.py`
- `work/ndoor_panel.py`
- `work/run_inst.sh`
- `work/sock_dep_w.py`
- `work/sock_probe.py`
- `work/sockets_final.py`
- `work/sockets.py`
- `work/wsock_sup.py`
