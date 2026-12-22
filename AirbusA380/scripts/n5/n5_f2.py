"""F2 supplemental close-ups: render the gear-body and gear-wing cameras of a saved scene with the table hidden.

    Blender -b SCENE.blend --python-exit-code 1 -P n5_f2.py -- OUT_DIR

Shows only Airframe + 'Gear down*' collections (no table, no stand, no stowed gear); same camera objects, resolution and
Workbench shading (shadows off) as the scene scripts. No mesh is changed."""
import sys
from pathlib import Path
import os
import bpy
from mathutils import Vector

# shape-critic fix 2: move the two cameras clear of the foreground tyre, identically on both sides (offsets in published
# model units x F2_SCALE: 1 for the published blend, K = 1.45460 for N5). Old offsets as in c3_gear_scene / n5_scene.
SC = float(os.environ.get("F2_SCALE", "1"))
OLD = {"gear-body": (-26, -36, -2), "gear-wing": (-24, -34, -2)}
NEW = {k: (tuple(float(q) for q in os.environ["F2_" + k.replace("-", "_").upper()].split(",")) if "F2_" + k.replace("-", "_").upper() in os.environ else None)
       for k in OLD}

out = Path(sys.argv[sys.argv.index("--")+1]).resolve()
out.mkdir(parents=True, exist_ok=False)
s = bpy.context.scene
shown = []
for c in s.collection.children:
    vis = c.name == "Airframe" or c.name.startswith("Gear down") or c.name == "Cameras"
    c.hide_render = not vis
    if vis:
        shown.append(c.name)
print("F2 collections rendered:", shown, flush=True)
sh = s.display.shading
s.render.engine = "BLENDER_WORKBENCH"
sh.light = "STUDIO"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
for cam in ("gear-body", "gear-wing"):
    c = s.objects[cam]
    if NEW[cam] is not None:
        anchor = c.matrix_world.translation - SC*Vector(OLD[cam])
        loc = anchor + SC*Vector(NEW[cam][:3]); tgt = anchor + SC*Vector(NEW[cam][3:6])
        c.matrix_world = (Vector(tgt-loc).to_track_quat("-Z", "Y").to_matrix().to_4x4())
        c.matrix_world.translation = loc
        print("F2 camera", cam, "moved: offset", NEW[cam][:3], "target", NEW[cam][3:6], "x", SC, flush=True)
    s.camera = c
    s.render.resolution_x, s.render.resolution_y = c["res"]
    print("F2 camera", cam, "location", tuple(round(v, 3) for v in c.matrix_world.translation), flush=True)
    for mode in ("ams", "grey"):
        sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"
        sh.single_color = (.5, .5, .5)
        sh.studio_light = "paint.sl" if mode == "ams" else "rim.sl"
        s.view_settings.exposure = 0. if mode == "ams" else .65
        s.render.filepath = str(out/f"{cam}-{mode}.png")
        bpy.ops.render.render(write_still=True)
print("F2 done", out, flush=True)
