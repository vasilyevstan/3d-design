# N6 scripts (MERIDIAN 380, take-off bogie sets)

N6 changes only plate P4, the main bogies. Plates P1, P2, P3, P5 and P6 stay byte-identical to N5 (`193ca60`).

- **Imports:** the scripts import each other from this folder and the earlier helpers from `../` and `../n5/`.
- **Working folder:** set `A380_WORK` to the folder that holds the `n5/` and `n6/` build folders and the frozen N5 inputs. The default is `AirbusA380/work`.
- **Memory guard:** run every heavy step under `../n5/memguard.py`.
- **Tools:** Python 3.12 with `manifold3d`, `trimesh`, `shapely` and `scipy`; the Bambu Studio CLI; Blender for the views.

Run order for the shipped k16 (fallback 2, lead amendment A4):

1. **Pivot test** (failed, kept as evidence): `n6a3.py` builds the A3 gravity-pivot test plate. G4 failed on both journals: WR-V1 0.050, WR-V2 0.237 and BR-V2 0.231 mm, against the 0.06–0.20 mm band.
2. **Bogie sets:** `n6opt2.py` builds the level set and the take-off set (-T) on the N5 key bar. A4 thins the BR/BL-T lug to 1.10 mm above the bar.
3. **Fit check:** `n6fb2_g4f.py` checks the glue-notch clearance and the floor tilt on the sliced P4.
4. **Stand check:** `n6fb2_g7s2e.py FB_DIR FB3_DIR` seats each take-off bogie on the deposited bar over the full bar footprint. It then checks the leg (≥ 0.15 mm), belly and wing (≥ 0.50 mm) clearances and the seated angles, and runs 8 negative controls.
   - `n6fb2_g7s2*.py` and `n6fb4_penloc.py` are the earlier versions and diagnostics, kept with their logs in `../../data/`.
5. **Table check:** `n6_g7t16.py` checks the level-set table stance: all 22 treads, both centre-of-gravity estimates, nose share ≥ 5 %.
6. **Kit:** `n6_kit16.py` builds the gear project, then run `n6_splice.py`, `n6_b0.py`, `n5_sliced_check.py` and `n5_g13.py`. The B0 byte-equality check proves P1/P2/P3/P5/P6 are unchanged.
7. **Views:** `n6_scene16.py` renders the scene (stand views use the take-off set, table views the level set); `n6_closeups.py` renders the gear close-ups.
8. **Blend pose:** `blender -b AirbusA380.blend --python n6_blend_pose.py -- OUT.blend` saves the inspection file in its display attitude. The scene **Stand (take-off)** has the stand base level and the aircraft 15° nose-up, and its cameras move with it, so the renders are unchanged. The scene **Table (level set)** rests the aircraft on the level set. The file opens through the camera in print colours.

The snap-lug attempt (`n6sl_geo.py`, `n6sl_gx.py`) failed its fit check and is kept only as evidence.
