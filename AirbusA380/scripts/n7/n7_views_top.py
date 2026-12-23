"""N7 top-level views: re-render the published views/ stand, stand-side, liftoff, gear-nose, gear-body and gear-wing
(*-ams.png, *-grey.png) from the posed N7 AirbusA380.blend, in the published look of scripts/n6/n6_scene16.py.
Nothing is saved (run it on a copy of the blend; the file is opened read-only in memory).

    Blender -b --factory-startup AirbusA380.blend --python-exit-code 1 -P n7_views_top.py -- OUT_DIR D5_JSON [N6_PROBE_JSON]

Look (n6_scene16.py): Workbench, render_aa 16, world colour 0.93, AgX (the factory default the published renders used),
studio light, cavity BOTH, shadows OFF; ams = material colours, paint.sl, exposure 0; grey = single colour 0.5, rim.sl,
exposure 0.65; 1600 x 1000 at 100 %. All shots in the scene "Stand (take-off)" (N7 stand gear set, P6 stand, rig D5).
Cameras:
- stand, stand-side: the blend's cameras (pinned to the published N6 world matrices by n7_blend_pose.py);
- liftoff: rebuilt from its n6_scene16.py definition in the stand (display) frame, which is the world frame of the posed
  blends (Stand at world identity): K * (-150, -240, 20) looking at K * (95, 0, 40), lens 70. In the N7 blend the
  'liftoff' camera rides the rig, which drops it below the floor at D5; the published camera is stand-fixed like the
  other two stand views;
- gear-nose, gear-body, gear-wing: the blend's rig-riding cameras (the published body-frame cameras), now showing the
  N7 stand units instead of the N6 table set.
Checks (exit 1 on failure): Stand at world identity; stand / stand-side / rebuilt liftoff equal the published N6 world
matrices and gear-* equal the published body-frame matrices (N6_PROBE_JSON: camera matrix_world read from the published
blend, D15 from D5_JSON); the blend's rig-riding liftoff differs from the published one (control); every scene
collection renders."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--")+1:]
OUT = Path(a[0])
DJ = json.load(open(a[1]))
PROBE = json.load(open(a[2]))["cameras"] if len(a) > 2 else None
OUT.mkdir(parents=True, exist_ok=True)
K = 1.45460
SC = bpy.data.scenes["Stand (take-off)"]
SC.view_layers[0].update()
dev = lambda A, B: max(abs(A[i][j]-B[i][j]) for i in range(4) for j in range(4))
errs = []
rig = bpy.data.objects["Display rig (stand base level)"].matrix_world.copy()
if dev(rig, Matrix(DJ["D5"])) > 1e-4:
    errs.append("rig is not D5")
if dev(bpy.data.objects["Stand"].matrix_world, Matrix.Identity(4)) > 1e-4:
    errs.append("Stand is not at world identity")


def liftoff():
    """n6_scene16.py: cm('liftoff', k((-150, -240, 20)), k((95, 0, 40)), lens=70, frame=inv); c3_gear_scene.camera()."""
    loc, tgt = Vector((-150*K, -240*K, 20*K)), Vector((95*K, 0, 40*K))
    cd = bpy.data.cameras.new("liftoff [published, stand frame]")
    cd.clip_start, cd.clip_end, cd.lens = .5, 8000, 70
    ob = bpy.data.objects.new("liftoff [published, stand frame]", cd)
    SC.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (tgt-loc).to_track_quat("-Z", "Y").to_euler()
    SC.view_layers[0].update()
    return ob


SHOTS = {"stand": bpy.data.objects["stand"], "stand-side": bpy.data.objects["stand-side"], "liftoff": liftoff(),
         "gear-nose": bpy.data.objects["gear-nose"], "gear-body": bpy.data.objects["gear-body"],
         "gear-wing": bpy.data.objects["gear-wing"]}
checks = {}
if PROBE:
    D15 = Matrix(DJ["D15"])
    for k, c in SHOTS.items():
        pub = Matrix(PROBE[k]["matrix_world"])
        if k.startswith("gear-"):
            d = dev(rig.inverted() @ c.matrix_world, D15.inverted() @ pub)
            checks[k] = ("body frame = published", d)
        else:
            d = dev(c.matrix_world, pub)
            checks[k] = ("world = published", d)
        if d > 1e-3:
            errs.append("%s camera differs from the published one (%.5f)" % (k, d))
    d = dev(bpy.data.objects["liftoff"].matrix_world, Matrix(PROBE["liftoff"]["matrix_world"]))
    checks["control: blend 'liftoff' (rig-riding) vs published world"] = ("must differ", d)
    if d < 1.0:
        errs.append("control: the blend's rig-riding liftoff equals the published world camera")
for k, (what, d) in checks.items():
    print("CHECK %-55s %-22s dev %.6f" % (k, what, d))
hidden = [c.name for c in SC.collection.children_recursive if c.hide_render or c.hide_viewport]
hidden += [o.name for o in SC.objects if o.type == "MESH" and (o.hide_render or o.hide_get())]
if hidden:
    errs.append("hidden in the stand scene: %s" % hidden)
if errs:
    raise RuntimeError("N7 VIEWS-TOP CHECK FAIL: %s" % errs)
print("COLLECTIONS", [c.name for c in SC.collection.children_recursive])

s = SC
s.render.engine = "BLENDER_WORKBENCH"
s.render.image_settings.file_format = "PNG"
s.display.render_aa = "16"
s.world.color = (.93, .93, .93)
s.view_settings.view_transform, s.view_settings.look = "AgX", "None"
sh = s.display.shading
sh.light = "STUDIO"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
for name, c in SHOTS.items():
    c.data.clip_end = 8000
    s.camera = c
    s.render.resolution_x, s.render.resolution_y = c.get("res", (1600, 1000))
    s.render.resolution_percentage = 100
    for mode in ("ams", "grey"):
        sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"
        sh.single_color = (.5, .5, .5)
        sh.studio_light = "paint.sl" if mode == "ams" else "rim.sl"
        s.view_settings.exposure = 0. if mode == "ams" else .65
        s.render.filepath = str(OUT/f"{name}-{mode}.png")
        bpy.ops.render.render(write_still=True, scene=s.name, layer=s.view_layers[0].name)
        print("RENDERED", s.render.filepath, c.name, flush=True)
json.dump(dict(blend=bpy.data.filepath, checks={k: [w, d] for k, (w, d) in checks.items()},
               cameras={k: dict(object=c.name, matrix_world=[list(r) for r in c.matrix_world]) for k, c in SHOTS.items()}),
          open(OUT/"views-top.json", "w"), indent=1)
print("N7 VIEWS-TOP DONE", len(SHOTS)*2)
