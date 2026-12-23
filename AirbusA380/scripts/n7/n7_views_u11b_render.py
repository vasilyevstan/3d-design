"""N7 u7 views: render the matched before/after shots (Workbench, published studio light + cavity, shadows OFF; AMS colours
and grey single colour 0.62). Nothing is saved.
usage: Blender -b --factory-startup BLEND --python-exit-code 1 -P n7_views_u7_render.py -- RAW_DIR TAG CAMS_JSON [angles.json]
BLEND = published N6 AirbusA380.blend (TAG before, rig D15) or views-u7/AirbusA380-N7.blend (TAG after, rig D5).
Every camera is derived the same way on both blends (in memory):
- owner-cam / z04-main / r04-full: rig.matrix_world @ cams.json matrix_body_frame (same body-frame camera; the world horizon
  turns 10 deg between the halves); owner-cam-world: cams.json matrix_world (world-fixed, stand base fixed in frame);
  resolution / lens / sensor from cams.json.
- stand-side: the published 'stand-side' WORLD matrix (pinned in the N7 blend; checked equal); stand-gear-side-ortho and
  table-gear-side-ortho: cams.json matrix_world.
- stand-nlg / -wlg / -blg: the published rig-parented gear-nose / gear-wing / gear-body cameras (ride with the airframe).
- stand-<u>-side: world-level port ortho (scale 40) centred on the same body point of each unit through the scene rig.
- table-side: the published 'side (table)' camera.
Writes RAW_DIR/meta-TAG.json (camera matrices and projected points for the overlays).
u11b copy of n7_views_u11_render.py (views-u11b WLG/NLG zero-diff check; code unchanged). Without the environment variables below it renders exactly as
n7_views_u7_render.py. In memory only (nothing is saved):
  N7_ONLY=shot,shot            render only these shots;
  N7_HIDE=BR,BL                hide_render the 'N7 <u>-stand white/alloy/charcoal' meshes of these units;
  N7_MUTATE=WL:white:0.05,...  move the 'N7 <u>-stand <colour>' mesh vertices by dz mm along body z (negative control)."""
import os
import sys, json
from pathlib import Path
import bpy
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

a = sys.argv[sys.argv.index("--")+1:]
OUT, TAG, CJ = Path(a[0]), a[1], json.load(open(a[2]))["cameras"]
WA = json.load(open(a[3])) if len(a) > 3 else None
OUT.mkdir(parents=True, exist_ok=True)
SC, TB = bpy.data.scenes["Stand (take-off)"], bpy.data.scenes["Table (level set)"]
for s in (SC, TB):
    s.view_layers[0].update()
RIG = bpy.data.objects["Display rig (stand base level)"].matrix_world.copy()
dev = lambda A, B: max(abs(A[i][j]-B[i][j]) for i in range(4) for j in range(4))


def new_cam(name, sc, M, typ="PERSP", lens=None, ortho=None, sensor=36.0, fit="AUTO"):
    cd = bpy.data.cameras.new(name + " [mem]")
    cd.type, cd.sensor_width, cd.sensor_fit, cd.clip_start, cd.clip_end = typ, sensor, fit, 0.5, 3000
    if typ == "ORTHO":
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    ob = bpy.data.objects.new(name + " [mem]", cd)
    sc.collection.objects.link(ob)
    ob.matrix_world = M
    return ob


def from_json(name, sc, M):
    c = CJ[name]
    return new_cam(name, sc, M, c["type"], c.get("lens_mm"), c.get("ortho_scale"), c.get("sensor_width_mm", 36.0),
                   c.get("sensor_fit", "HORIZONTAL")), tuple(c["resolution"])


def published(name, sc):
    src = bpy.data.objects[name]
    d = src.data
    return new_cam(name, sc, src.matrix_world.copy(), d.type, d.lens, d.ortho_scale, d.sensor_width, d.sensor_fit), None


ss_w = bpy.data.objects["stand-side"].matrix_world.copy()  # N7 blend: pinned to the published world matrix (compose checks)
UNITS = {"nlg": (19.1, 0.0, 9.0), "wlg": (134.58, -24.912, 7.5), "blg": (148.36, -10.528, 4.5)}
SHOTS = [("owner-cam", SC, lambda: from_json("owner-cam", SC, RIG @ Matrix(CJ["owner-cam"]["matrix_body_frame"]))),
         ("owner-cam-world", SC, lambda: from_json("owner-cam", SC, Matrix(CJ["owner-cam"]["matrix_world"]))),
         ("z04-main-world", SC, lambda: from_json("z04-main", SC, Matrix(CJ["z04-main"]["matrix_world"]))),
         ("z04-main", SC, lambda: from_json("z04-main", SC, RIG @ Matrix(CJ["z04-main"]["matrix_body_frame"]))),
         ("r04-full", SC, lambda: from_json("r04-full", SC, RIG @ Matrix(CJ["r04-full"]["matrix_body_frame"]))),
         ("stand-side", SC, lambda: published("stand-side", SC)),
         ("stand-gear-side-ortho", SC, lambda: from_json("stand-gear-side-ortho", SC, Matrix(CJ["stand-gear-side-ortho"]["matrix_world"]))),
         ("stand-nlg", SC, lambda: published("gear-nose", SC)),
         ("stand-wlg", SC, lambda: published("gear-wing", SC)),
         ("stand-blg", SC, lambda: published("gear-body", SC))]
for u, pb in UNITS.items():
    c = RIG @ Vector(pb)
    SHOTS.append(("stand-%s-side" % u, SC, (lambda c=c: (new_cam("unit-side", SC, Matrix.Translation((c.x, c.y-400, c.z)) @
                                                                 Euler((1.5707963267948966, 0, 0)).to_matrix().to_4x4(), "ORTHO", ortho=40), None))))
SHOTS += [("table-side", TB, lambda: published("side (table)", TB)),
          ("table-gear-side-ortho", TB, lambda: from_json("table-gear-side-ortho", TB, Matrix(CJ["table-gear-side-ortho"]["matrix_world"])))]
ONLY = [s for s in os.environ.get("N7_ONLY", "").split(",") if s]
HIDE = [s for s in os.environ.get("N7_HIDE", "").split(",") if s]
MUT = [s.split(":") for s in os.environ.get("N7_MUTATE", "").split(",") if s]
if ONLY and set(ONLY) - {k for k, _, _ in SHOTS}:
    raise RuntimeError("N7_ONLY: unknown shots %s" % (set(ONLY) - {k for k, _, _ in SHOTS}))
hidden, mutated = [], []
for u in HIDE:
    for col in ("white", "alloy", "charcoal"):
        ob = bpy.data.objects["N7 %s-stand %s" % (u, col)]
        ob.hide_render = True
        hidden.append(ob.name)
for u, col, dz in MUT:
    ob = bpy.data.objects["N7 %s-stand %s" % (u, col)]
    if ob.parent is None or ob.parent.name != "Display rig (stand base level)" or dev(ob.matrix_basis, Matrix.Identity(4)) > 1e-9:
        raise RuntimeError("%s is not a rig child at identity (body frame)" % ob.name)
    for v in ob.data.vertices:
        v.co.z += float(dz)
    ob.data.update()
    mutated.append("%s body z %+.3f mm" % (ob.name, float(dz)))
if hidden or mutated:
    for s in (SC, TB):
        s.view_layers[0].update()
    print("U11B ONLY %s HIDE %s MUTATE %s" % (ONLY or "all", hidden, mutated))
meta = dict(tag=TAG, blend=bpy.data.filepath, rig=[list(r) for r in RIG], stand_side_world=[list(r) for r in ss_w], shots={},
            only=ONLY or None, hidden=hidden or None, mutated=mutated or None)
for key, sc, mk in SHOTS:
    if ONLY and key not in ONLY:
        continue
    cam, res = mk()
    W, H = res if res else (1600, 1000)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.view_layers[0].update()
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    sc.display.render_aa = "16"
    sh = sc.display.shading
    sh.light, sh.studio_light, sh.show_shadows = "STUDIO", "paint.sl", False
    sh.show_cavity, sh.cavity_type = True, "BOTH"
    for mode in ("ams", "grey"):
        sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"
        sh.single_color = (.62, .62, .62)
        sc.render.filepath = str(OUT/("%s-%s-%s.png" % (key, TAG, mode)))
        bpy.ops.render.render(write_still=True, scene=sc.name, layer=sc.view_layers[0].name)
    px = lambda p: (lambda q: [round(q.x*W, 2), round((1-q.y)*H, 2)])(world_to_camera_view(sc, cam, Vector(p)))
    m = dict(camera=cam.name, scene=sc.name, type=cam.data.type, lens=cam.data.lens, ortho_scale=cam.data.ortho_scale, res=[W, H],
             cam_world=[list(r) for r in cam.matrix_world])
    c = cam.matrix_world.translation
    if sc is SC and (key in ("stand-side", "stand-gear-side-ortho") or key.endswith("-side")):
        m["ground_z0"] = [px((c.x-300, 0.0, 0.0)), px((c.x+300, 0.0, 0.0))]
    if sc is TB:
        m["ground_z0"] = [px((c.x-300, 0.0, 0.0)), px((c.x+300, 0.0, 0.0))]
    if sc is SC and key in ("stand-side",):
        # body x-axis datum through the body point (0, 0, 9) and (290, 0, 9): reads the airframe pitch against the horizon
        m["body_axis"] = [px(RIG @ Vector((0, 0, 9.0))), px(RIG @ Vector((290, 0, 9.0)))]
    if sc is SC and WA and TAG == "after" and key in ("stand-side", "stand-wlg-side", "stand-blg-side", "stand-gear-side-ortho"):
        us = ("WL", "BL") if key in ("stand-side", "stand-gear-side-ortho") else (("WL",) if "wlg" in key else ("BL",))
        m["axles"] = {u: [px(r["mesh_world"]) for r in WA["bogies"][u]["axles"]] for u in us}
        m["hline"] = key != "stand-side"
    meta["shots"][key] = m
json.dump(meta, open(OUT/("meta-%s.json" % TAG), "w"), indent=1)
print("RENDERED", TAG, len(meta["shots"])*2)
