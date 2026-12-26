# N13 display set: R8 → A7, builder report (deadline reached, NOT shippable)

Work dir: `/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13/display`. Input: N12 `AirbusA380/AirbusA380.blend` (cee0dadf…). The repo is untouched.

Deliverable: `apply_display_set.py <in.blend> -- <out.blend> <log.json>`.
- Default is the A7 split. `--offset` selects the R8 fallback; `apply_display_set_offset.py` is a snapshot of that version.
- Helpers: `split_helper.py` (stand-env shapely 2.2), `zfight.py`. Gates: `gate_display.py`, `gate_split.py`.
- It works from the materials and coincidence actually found in the blend, with no N12 object list. It finds per-scene objects by collection and mesh type.
- It builds "print [Scene]" collections (hidden with the view-layer eye plus `hide_render`; `Collection.hide_viewport` would leave stale matrices) and "display [Scene]" collections.
- Display copies share mesh data unless the object is a base under a colour patch.
- Window scene: Stand.

## Result: neither method passes G-NO-ZFIGHT. Nothing ships.

### Gates and controls common to both methods

| Check | Line | Result |
|---|---|---|
| G-NO-ZFIGHT negative control (N12) | `SCENE Stand: zfight faces 529666 (co-normal only 1742)` | FAIL as required |
| Critic % reproduction | fore-charcoal 73.5 / aft-red 59.3 / aft-charcoal 61.3 / InL-3 17.8 / OutL-3 26.2 | — |
| Print collection identical to N12 | `PRINT-VS-REF same {'Stand': 58, 'Table': 57} differing {[], []}` | PASS (run2, run3, run4) |
| Kit-match (run2 print rows) | `KIT-MATCH PASS kit-n12 e62fb58e (115/115 objects, 58 print parts, controls 11/11, 316 s)` | PASS |
| Pose | Stand window scene; stand-base min z ≈ −2.6e-6; print matrix_world == basis | PASS |

Kit-match note: A7 requires counting the actual N13 packed manifest, so this must be rerun on the final N13 blend.

### A7 split (primary): run4, 465 s

Exact shapely split per base triangle: tri ∩ union(coplanar colour tris), remainder by constrained Delaunay. No original vertex moves.

| Gate or control | Line | Result |
|---|---|---|
| Area bookkeeping | Per job, `lost` is −2e-6 to +2e-5 mm². Fore-white: covered 4357.556, remainder 1093.5 mm². | Per patch ≤ 1e-6 not proven |
| ORIG | `orig_moved 0` on all 25 copies | PASS |
| G-NO-ZFIGHT | `SCENE Stand: zfight faces 34254 (co-normal only 7787) pairs 64`; Table 45254. Largest residual: fore-white vs fore-charcoal, 13148 faces, 0.457 mm² | **FAIL** |
| Critic % (down from 73.5 / 59.3) | fore-charcoal 2.5 / aft-red 0.4 / aft-charcoal 0.9 / InL-3 0.6 / OutL-3 1.2 | — |
| Hausdorff | `SPLIT-DERIVATION FAIL copies 25` | **FAIL** |
| CONTROL whole-triangle rule | `H_p_to_U_bad 285146 max 0.5009 mm -> FAIL (caught)` | Control OK |
| CONTROL new vertex moved 0.01 mm | `-> FAIL (caught)` | Control OK |
| CONTROL original vertex moved | `orig_moved 1 -> FAIL (caught)` | Control OK |
| CONTROL reversed normal | Covered by the either-sign detector: N12 opposed contacts read 529666 | Not built as a separate in-memory control |

G-NO-ZFIGHT residual detail:
- Boundary sliver faces that the 4-sample, 0.005 mm detector still catches next to the colour edges.
- Colour/colour contacts: OutL-1/OutL-3, bogie charcoal/alloy and fore-white/fore-alloy.
- Some contacts are co-normal (7787 faces). The splitter is not catching these.

Hausdorff detail:
- New vertices lie off the print surface by up to 3.5e-4 mm. That is above float32 resolution at 400 mm (about 3e-5).
- Display→print reaches 0.031 mm on fore-white and 0.015 mm on aft-white. Print→(display ∪ colour) reaches 0.027 mm.
- So some remainder triangles leave the old surface. A suspected cause is the 1e-7 vertex-key merge across neighbouring base triangles, or set_precision snapping. This is not yet debugged.

### R8 fallback (+0.02 mm outward offset, levels 0.02/0.04, viewport clip_start 1 mm): run3

| Gate or control | Line | Result |
|---|---|---|
| G-NO-ZFIGHT | `SCENE Stand: zfight faces 247 (co-normal only 5) pairs 16`; Table 245 | **FAIL** |
| Critic % | fore-charcoal 0.0 / aft-red 0.0 / aft-charcoal 0.0 / InL-3 0.1 / OutL-3 0.1 | — |
| Derivation | `Wing-R (display): offset length 0.0000..0.0800 outside 0.02..0.08` | **FAIL** |
| DERIVATION CONTROL one extra face deleted | `display 4041 != print 4042` | Control OK (caught) |
| DERIVATION CONTROL one vertex moved 0.01 mm | `1 vertices differ` | Control OK (caught) |

The remaining contacts are:
- nacelle -1 white against -3 alloy;
- N-wheel co-normal alloy/charcoal;
- sharp edges clamped by MD_FLOOR.

Wing-R has a used vertex in a zero-normal neighbourhood, which is why its offset length reads 0.

### Not done (deadline)
- Matched before/after renders at the owner camera (`n13/critic/owner_n13_cam.json`) with depth jitter.

## Deviations
1. The gate counts contacts of either normal sign (|cos| ≥ 0.99).
   - The real N12 contacts are opposed-normal; co-normal ones total only 0.55 mm².
   - A co-normal-only gate would falsely pass N12. A7 now says either sign.
2. The offset fallback uses levels: the smaller object of a colour/colour pair gets 0.04 mm.
3. The clip_start change to 1 mm applies only in offset mode.

## Blocker and next step
The split covers about 99 % of the area (the critic's percentages drop from 59–74 % to 0.4–2.5 %). It still fails on two counts:
- **Hausdorff:** 0.03 mm, fore-white and aft-white.
- **G-NO-ZFIGHT:** 34254 residual sliver and colour/colour faces.

Fixes, in order:
1. Lift the new vertices with per-triangle barycentric coordinates and stop sharing them across triangles by 3D key. Drop the set_precision snapping.
2. Include co-normal and colour/colour pairs in `cand_pairs`.
3. Replace the 4-sample face detector with an exact area-overlap gate, keeping the N12 control.
4. Run the renders.

---

## Continuation (A7 try, 30 min, 00:44–01:14): fixes applied, still NOT shippable

No gate was edited. The ruled sampled G-NO-ZFIGHT, Hausdorff and derivation gates are unchanged. `gate_area.py` was ADDED as a second reader.

### Changes
- `split_helper.py`:
  - each new vertex is lifted with its own triangle's barycentric coordinates and keyed per base triangle, with no merging across triangles;
  - `set_precision` snapping removed;
  - colour triangles that straddle the plane are no longer dropped: they are clipped to the |d| ≤ 0.005 mm band;
  - counter `cdt-outside` added.
  - Pre-fix copy: `split_helper_run4.py`.
- `apply_display_set.py` `cand_pairs`: keeps straddling colour triangles. Pair planning was already either-sign, including colour-to-colour (larger area = base).
- `zfight.offset_vectors`: zero-length vertex normal falls back to the area-weighted face normal, then to any adjacent face normal. Pre-fix copy: `zfight_run4.py`.

### Split, run5 (868 s)

| Gate or control | Line | Result |
|---|---|---|
| Area bookkeeping | Per job, `lost` ≤ 5.1e-14 mm²; `cdt-outside` 0–392 per job | Exact area; derivation still fails below |
| G-NO-ZFIGHT (sampled, as ruled) | `SCENE Stand: zfight faces 26959 (co-normal only 8151) pairs 65`; Table 35639. Largest: fore-white vs fore-charcoal, 12802 faces, 0.293 mm² | **FAIL** |
| Critic % | 0.5–2.5 | — |
| Hausdorff | `SPLIT-DERIVATION FAIL`: 0 of 25 copies pass. Fore-white d→p 0.036 mm, p→U 0.030 mm. Small copies 1e-5 to 9e-3 mm | **FAIL** |
| Whole-triangle control | `H_p_to_U_bad 289341 max 0.5009 mm -> FAIL (caught)` | Control OK |
| Vertex-moved controls | new and original vertex: both `FAIL (caught)` | Control OK |
| Print collection | `PRINT-VS-REF same {'Stand': 58, 'Table': 57} differing {[], []}`; window Stand | PASS |

Probe of the worst triangles (`probe_split.py`):
- They are about 38 mm long slivers that span y −19 to +19 at z ≈ 20 inside fore-white.
- Each new triangle uses two corners of one print triangle and a new vertex that lies on a different, fan-adjacent print triangle (for example, corners of 1815415 with the new vertex on 1815417).
- So the fault sits in the triangle/corner bookkeeping (helper T index ↔ polygon index, or the corner snap), not in the vertex lift or the merge.
- Root cause not found within the time box.

### Offset fallback, run6 (48 s)

| Gate or control | Line | Result |
|---|---|---|
| Derivation | `DERIVATION Stand: problems 0 []`, Table 0 | **PASS** (Wing-R fixed) |
| Derivation controls | extra face `display 4041 != print 4042`; moved vertex `1 vertices differ` | Both caught |
| G-NO-ZFIGHT | `SCENE Stand: zfight faces 247 (co-normal only 5) pairs 16`; Table 245 | **FAIL** (unchanged) |
| Print collection | same 58/57 | PASS |

### Added exact area-overlap reader (`gate_area.py` + `measure_helper.py`)
- The N12 control and the run5 run both crashed inside shapely: `tp.intersection(cu)` hits a topology exception without precision snapping.
- No reading yet, so there is no area-versus-sampled comparison to give the lead.

### Owner-camera renders (`renders/`)
Setup (`render_owner.py`): Workbench Solid, material colour, shadows/cavity/AA off, critic camera 1517×345, clip_start 0.010 vs 0.012 mm, clip_end 1000.

| Blend | Line |
|---|---|
| N12 | `JITTER N12-before: differing pixels 9096 of 523365` |
| run5 split | `JITTER run5-split: differing pixels 8363` |
| run6 offset | `JITTER run6-offset: differing pixels 9193` |

The whole-frame count does not tell the three apart. The target-region masks (title, fin, "380", cowls, aft-charcoal) were not cut. A7's zero-differing-pixel gate is therefore **not evaluated**. PNGs and `*-diff.npy` are in `renders/`.

### Ship decision
Nothing ships: no method passes every gate. The published blend stays N12.

Blockers:
1. The split's triangle/corner index mismatch on fore-white and aft-white (Hausdorff 0.036 mm).
2. The sampled G-NO-ZFIGHT reads about 27k boundary faces on the split, while the area residual is only 0.29 mm² per pair. The area reader that would show whether this is a lateral-tolerance artefact still crashes.
3. Offset: 247 z-fight faces remain (nacelle -1/-3, N-wheel co-normal, sharp edges).

---

## Ruling B5 check (01:12–01:20): FAIL, nothing ships, the N12 display set stays

Reader: `render_b5.py` (outputs in `n13/display/b5/`).
- Camera and settings: the critic's owner camera, 1517×345; Workbench Solid with material colour; shadows, cavity, specular and AA off; clip_end 1000.
- Renders: one at viewport clip_start 1.0 mm and one at 1.2 mm.
- Masks: each region's visible objects rendered alone as an alpha silhouette at clip 1.0.
  - red fin: aft-red;
  - charcoal titles and windows: fore-charcoal and aft-charcoal;
  - nacelle colour: GP7270-*-2/-3, every nacelle part except the -1 shells.
- Count: pixels that differ between the two renders (> 0.5/255) inside each mask.

| Blend | red fin | charcoal titles/windows | nacelle colour | masked total | whole frame |
|---|---|---|---|---|---|
| N12 (control) | 7 of 45944 | 15 of 21343 | 8 of 44634 | **30** (> 0, control OK) | 43 |
| run6 offset | 13 of 46054 | 16 of 22256 | 7 of 45250 | **36** (≠ 0, **FAIL**) | 47 |

Per ruling B5:
- run6 is not shipped. No clip_start change was saved to the viewports.
- G-NO-ZFIGHT stays FAIL: offset 247/245, split 26959/35639.
- apply_display_set.py is **not** handed to the gear builder.

The flicker is small at clip 1.0 mm in both blends. That matches the depth-precision mechanism: the 0.01 mm owner viewport clip is the main amplifier.

---

## Saved-viewport clip measurement (01:13–01:22, measurement only, nothing shipped)

**Saved viewport clip in N12 (cee0dadf):** every 3D view in all 9 screens is clip_start 0.01 mm / clip_end 1000, perspective (Animation ×2, Geometry Nodes, Layout, Modeling, Scripting, Sculpting, Shading, Texture Paint, UV Editing). Reader: `read_clip.py`.

**Flicker reader:** same b5 masks and owner camera (`render_b5m.py`, outputs in `clipm/`).

| N12 renders compared | red fin | charcoal titles/windows | nacelle colour | masked total | whole frame |
|---|---|---|---|---|---|
| 0.01 vs 0.012 mm (saved clip) | 4383 | 1641 | 1989 | **8013** | 9348 |
| 1.0 vs 1.2 mm | 7 | 15 | 8 | **30** | 43 |

**Side by side:** `clipm/side-red-fin.png` and `clipm/side-charcoal-titles-windows.png`, N12 at 0.01 mm (left) against 1.0 mm (right).
- At 0.01 mm: "MERIDIAN", the window rows and the nacelle cowls are speckled and torn, the same pattern as owner-N13.png. The fin also shows torn edge streaks.
- At 1.0 mm: the same crops are clean.

**Reading:** the masked flicker at the saved 0.01 mm clip is about 270× the 1.0 mm figure. The owner's streaks come from the saved viewport clip_start, and a saved clip_start of 1.0 mm removes almost all of them with no geometry change. For the lead to decide.

---

## B6 result (resumed 14:21–14:40): G-CLIP PASS on N12-clip; controls OK; no geometry change

Script: `n13/display/apply_clip.py` (sha 52030ca1…); gate: `gate_clip.py` (c1a563a0…) for (i)+(ii), `render_b5m.py` + `blob_b6.py` for (iii).
Input: published N12 `AirbusA380/AirbusA380.blend` (cee0dadf…, unchanged). Output: `n13/display/clip/N12-clip.blend` (b2879afd…).
The predecessor's 01:17 outputs are archived in `clip/run1/`; that run failed (i) (two cameras saved at clip_end 3300) and (ii).

Apply line:
`APPLY-CLIP views 10 (re-framed 10, centre [17.7, 0.0, 63.3] radius 221.1) cameras: View 1 stand side (626d075 camera) 1/2000 (in-frame depth 2801..3199 ortho dolly +2000.0 mm); View 2 main gear (626d075 liftoff zoom) 1/2000 (in-frame depth 526..760); View 2b main gear port side ortho 1/2000 (in-frame depth 2862..3138 ortho dolly +2000.0 mm); View 3 stand 3-4 low front-left 1/2000 (in-frame depth 966..1294); View 4 table side pitch 0 1/2000 (in-frame depth 2801..3199 ortho dolly +2000.0 mm)`

Gate lines (fresh Blender, `wm.open_mainfile(load_ui=True)`):
- `[N12-clip] G-CLIP (i) PASS: 10 views, 5 cameras`
- `[N12-clip] G-CLIP (ii) PASS` (views: depth 348.5..760.1 inside 1..2000; cameras in-frame near/far: View 1 800.6/1199.4, View 2 525.8/760.2, View 2b 862.1/1137.9, View 3 965.6/1293.6, View 4 800.6/1199.4)
- `G-CLIP (iii) cand: red-fin 7 px (largest blob 1); charcoal-titles-windows 15 px (largest blob 1); nacelle-colour 8 px (largest blob 1) | masked total 30 -> PASS` (1.0 vs 1.2 mm, owner camera, b5 masks; threshold 40 not retuned)

Controls:
- N12 as saved (i): `[AirbusA380] G-CLIP (i) FAIL: 10 views, 5 cameras | view Animation 0.01/1000; …` (all 10 views 0.01/1000, all 5 cameras 1/20000) — NEGATIVE CONTROL OK. It also fails (ii): eye inside the model, depth -199.6..151.1.
- N12 as saved (iii): `G-CLIP (iii) ctlN12: red-fin 4383 px (largest blob 925); charcoal-titles-windows 1641 px (largest blob 32); nacelle-colour 1989 px (largest blob 594) | masked total 8013 -> FAIL` — NEGATIVE CONTROL OK.
- One view left at 0.01 (`ctl-one-view.blend`, Animation): `[ctl-one-view] G-CLIP (i) FAIL: 10 views, 5 cameras | view Animation 0.01/2000` — NEGATIVE CONTROL OK.
- Same-clip repeat: `G-CLIP (iii) repeat: red-fin 0 px …; charcoal-titles-windows 0 px …; nacelle-colour 0 px … | masked total 0` — reader is deterministic, gate valid.

No geometry change:
- `VERIFY-OBJECTS PASS objects 120 listed 120 … {'MESH': 115, 'CAMERA': 5}`; `KIT-MATCH PASS kit-n12 e62fb58e (115/115 objects, 58 print parts, controls 11/11, 384 s)` (`clip/kitmatch/`).
- `MESH-DIGEST 115 objects in N12, 115 in clip, differing 0` (vertex coords, loops, matrix, materials per object).

Deviations (display only, reported):
1. All 10 saved views had the eye inside the model (depth −222..+190 mm). To keep the model inside 1..2000 they are re-framed: view_location = mesh bbox centre, view_distance = 2.5 × bounding radius (553 mm), rotation kept.
2. The three ORTHO cameras (View 1, 2b, 4) sat 2800–3200 mm from the geometry, beyond clip_end 2000. Each is dollied +2000 mm along its own view axis; an ortho image does not depend on distance, so the renders are unchanged. Perspective cameras (View 2, 3) are not moved.
3. Gate fixes, both stricter: (a) Table-scene `matrix_world` is stale in background until `view_layer.update()`; without it View 4 read as at the origin. (b) Camera (ii) now uses all mesh vertices in the frame; ortho counts both sides of the camera; a camera seeing nothing fails.
