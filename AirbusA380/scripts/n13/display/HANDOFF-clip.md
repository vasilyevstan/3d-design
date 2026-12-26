# HANDOFF: B6 viewport/camera clip (for the final-blend builder)

Ruling: N13-lead-amend2.md B6. A view setting only; no geometry change; not an A7 try. Run it as the LAST step on the final blend, after every geometry/kit step.

Scripts are in this folder (`n13/display/`); 1 BU = 1 mm (scale_length 0.001), values are converted from the unit scale.

```bash
D=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13/display
B=/Applications/Blender.app/Contents/MacOS/Blender
IN=<final>.blend; OUT=<fresh dir>/AirbusA380.blend; G=<fresh dir>/gclip
# 1. apply: every SpaceView3D in every screen -> clip 1.0/2000; every camera -> 1.0/2000;
#    views with the eye inside the model are re-framed; ortho cameras out of range are dollied along their axis
"$B" -b --factory-startup --python-exit-code 1 "$IN" -P $D/apply_clip.py -- "$OUT"           # prints APPLY-CLIP ...
# 2. G-CLIP (i)+(ii): reopens with Load UI on
"$B" -b --factory-startup --python-exit-code 1 -P $D/gate_clip.py -- "$OUT" $G-final.json      # need (i) PASS, (ii) PASS
# 3. G-CLIP (iii): flicker reader, owner camera, b5 masks (threshold 40 px masked total, never retune)
"$B" -b "$OUT" --python-exit-code 1 -P $D/render_b5m.py -- $G cand 1.0 1.2 && python3 $D/blob_b6.py $G cand
"$B" -b "$OUT" --python-exit-code 1 -P $D/render_b5m.py -- $G repeat 1.0 1.0 && python3 $D/blob_b6.py $G repeat   # must be 0 px
# 4. controls
"$B" -b --factory-startup --python-exit-code 1 "$OUT" -P $D/ctl_one_view.py -- $G-ctl.blend
"$B" -b --factory-startup --python-exit-code 1 -P $D/gate_clip.py -- $G-ctl.blend $G-ctl.json  # (i) must FAIL
# N12 as saved (cee0dadf) must FAIL (i) and (iii) 8013 px: already in clip/gclip-AirbusA380.json and clip/ctlN12-b5.json
# 5. no geometry change: verify_objects.py + kit_match.py (scripts/n12/gear/publish, stand-env python) -> 115/115;
#    digest_clip.py on IN and OUT -> 0 differing objects
```
Notes:
- `render_b5m.py` reads the owner camera from `../critic/owner_n13_cam.json` relative to itself; run it from this folder's copy.
- If the final blend adds objects, the masks still come from names (aft-red, fore/aft-charcoal, GP7270-*-2/-3).
- If (iii) fails, ship the setting anyway (B6.5) and report the per-mask numbers.
- README/REVIEW disclosure (B6.4): "Viewport flicker on the coincident colour patches is suppressed by clip_start 1 mm; the coincident display faces remain (next cycle)." and "If you open with Load UI off or open a new 3D view, set View ▸ Clip Start to 1 mm." No pass for G-NO-ZFIGHT.
- Proof on N12: clip/N12-clip.blend (b2879afd…): (i) PASS, (ii) PASS, (iii) 30 px PASS; controls OK; KIT-MATCH 115/115; mesh digest 0 differing. See N13-display.md "B6 result".
