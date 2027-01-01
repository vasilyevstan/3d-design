"""N15 A19.5 D02: airframe-only render of the published Stand scene at a given owner camera, plus the 3D airframe landmarks
(world frame of the Stand scene) and their projections. The blend is opened read-only and never saved.
Landmarks (body frame of fore-white; all airframe, 0 gear): nose_tip (fore-white min X), fin_top_le / fin_top_te (aft-red verts
within 0.05 of max Z: min / max X), apu_tip (aft-alloy max X = tail-cone tip), stabL_tip_le / stabL_tip_te (Stabilizer-L-3 verts
within 0.05 of min Y: min / max X), fence_top / fence_bot / fence_le (Wing-L verts within 1.0 of min Y: max Z / min Z / min X),
{outL,inL}_lip_{top,bot} (GP7270-{OutL,InL}-1 verts within 0.5 of min X: max / min Z).
Gear (bogies, legs, nose leg / wheels, N-doors), the stand and the spars are hidden in the render.
usage: Blender -b AirbusA380.blend -P d02_render.py -- OUTDIR CAMJ TAG"""
import bpy, sys, json, os
import numpy as np
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, CAMJ, TAG = argv[0], argv[1], argv[2]
J = json.load(open(CAMJ))
sc = bpy.data.scenes["Stand"]
try:
    bpy.context.window.scene = sc
except Exception:
    pass
cd = bpy.data.cameras.new("D02"); cam = bpy.data.objects.new("D02", cd); sc.collection.objects.link(cam)
cam.matrix_world = Matrix(J["cam_world_matrix"]); cd.lens = J["lens_mm"]; cd.sensor_width = J["sensor_width"]
cd.shift_x = J["shift_x"]; cd.shift_y = J["shift_y"]; cd.clip_start = 0.5; cd.clip_end = 2000.0; sc.camera = cam
r = sc.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_x = J["W"]; r.resolution_y = J["H"]; r.resolution_percentage = 100
r.film_transparent = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = False
GEARP = ("-bogie-", "-leg-", "N-leg", "N-wheel", "N-doors")
FULL = os.environ.get("D02_FULL") == "1"   # FULL: gear + stand visible (used only to build the gear/stand exclusion mask)
for o in sc.objects:
    if o.type == "MESH" and (("spar" in o.name) or (not FULL and (any(k in o.name for k in GEARP) or "stand" in o.name))):
        o.hide_render = True
fw = next(o for o in sc.objects if o.name.startswith("fore-white"))
M_wb = np.array(fw.matrix_world.inverted())


def ob(prefix): return next(o for o in sc.objects if o.name.split(" [")[0] == prefix)


def wv(o):
    m = np.array(o.matrix_world); v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    return v @ m[:3, :3].T + m[:3, 3]


def bv(w): return w @ M_wb[:3, :3].T + M_wb[:3, 3]


L = {}
w = wv(fw); b = bv(w); L["nose_tip"] = w[np.argmin(b[:, 0])]
w = wv(ob("aft-red")); b = bv(w); m = b[:, 2] > b[:, 2].max() - 0.05
L["fin_top_le"] = w[m][np.argmin(b[m, 0])]; L["fin_top_te"] = w[m][np.argmax(b[m, 0])]
w = wv(ob("aft-alloy")); b = bv(w); L["apu_tip"] = w[np.argmax(b[:, 0])]
w = wv(ob("Stabilizer-L-3")); b = bv(w); m = b[:, 1] < b[:, 1].min() + 0.05
L["stabL_tip_le"] = w[m][np.argmin(b[m, 0])]; L["stabL_tip_te"] = w[m][np.argmax(b[m, 0])]
w = wv(ob("Wing-L")); b = bv(w); m = b[:, 1] < b[:, 1].min() + 1.0
L["fence_top"] = w[m][np.argmax(b[m, 2])]; L["fence_bot"] = w[m][np.argmin(b[m, 2])]; L["fence_le"] = w[m][np.argmin(b[m, 0])]
zm = 0.5 * (b[m, 2].max() + b[m, 2].min()); wu, bu = w[m][b[m, 2] >= zm], b[m][b[m, 2] >= zm]; wl, bl = w[m][b[m, 2] < zm], b[m][b[m, 2] < zm]
L["fence_te_top"] = wu[np.argmax(bu[:, 0])]; L["fence_bot_te"] = wl[np.argmax(bl[:, 0])]   # v2: upper / lower fence aft corners
for nm, key in (("GP7270-OutL-1", "outL"), ("GP7270-InL-1", "inL")):
    w = wv(ob(nm)); b = bv(w); m = b[:, 0] < b[:, 0].min() + 0.5
    L[key + "_lip_top"] = w[m][np.argmax(b[m, 2])]; L[key + "_lip_bot"] = w[m][np.argmin(b[m, 2])]
P = {}
for k, p in L.items():
    c = world_to_camera_view(sc, cam, Vector(p)); P[k] = [c.x * J["W"], (1 - c.y) * J["H"]]
os.makedirs(OUT, exist_ok=True)
png = os.path.join(OUT, "render_%s_%s.png" % (TAG, "full" if FULL else "airframe"))
r.filepath = png
bpy.ops.render.render(write_still=True)
if FULL:
    print("D02 RENDER", png); raise SystemExit(0)
json.dump(dict(camj=CAMJ, tag=TAG, png=png, landmarks_world={k: [float(x) for x in v] for k, v in L.items()},
               landmarks_body={k: [float(x) for x in bv(np.asarray(v)[None])[0]] for k, v in L.items()}, proj_px=P),
          open(os.path.join(OUT, "lm_%s.json" % TAG), "w"), indent=1)
print("D02 RENDER", png, "landmarks", len(L))
