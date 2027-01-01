"""N15 F2 G-DAYLIGHT (+ A6 render) on the unchanged Stand scene of the published AirbusA380.blend (opened read-only, never saved).
Owner camera A6 = n14/critic/owner_n14_cam.json (world matrix in the Stand scene = airframe-locked: the airframe objects carry
the stand pose; the 12-point fit residual is reported, its airframe-only subset separately).
B rear-tyre daylight = in the image columns of the port (camera-side) B truck's rearmost axle tyres, the smallest vertical pixel gap
between the tyre top and the lowest airframe edge above it, converted to mm by the projected length of a 1.00 mm body-Z vector at
the tyre top. Positive = daylight. Also the 3D nearest distance tyre -> airframe.
usage: Blender -b AirbusA380.blend -P daylight_a380.py -- OUTDIR GEARDIR|n12 LABEL [render.png]"""
import bpy, sys, json, math, os
import numpy as np
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, GEAR, LABEL = argv[0], argv[1], argv[2]
PNG = argv[3] if len(argv) > 3 else None
CAMJ = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14/critic/owner_n14_cam.json"
J = json.load(open(CAMJ))
sc = bpy.data.scenes["Stand"]
try:
    bpy.context.window.scene = sc
except Exception:
    pass
cd = bpy.data.cameras.new("A6"); cam = bpy.data.objects.new("A6", cd); sc.collection.objects.link(cam)
cam.matrix_world = Matrix(J["cam_world_matrix"]); cd.lens = J["lens_mm"]; cd.sensor_width = J["sensor_width"]
cd.shift_x = J["shift_x"]; cd.shift_y = J["shift_y"]; cd.clip_start = 0.5; cd.clip_end = 2000.0; sc.camera = cam
r = sc.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_x = J["W"]; r.resolution_y = J["H"]; r.resolution_percentage = 100
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = False
dg = bpy.context.evaluated_depsgraph_get()

GEARP = ("-bogie-", "-leg-", "N-leg", "N-wheel")
fw = next(o for o in sc.objects if o.name.startswith("fore-white"))
M_bw = fw.matrix_world.copy()
AIRF = [o for o in sc.objects if o.type == "MESH" and not any(k in o.name for k in GEARP) and "stand" not in o.name and "spar" not in o.name]
mats = {}
for o in sc.objects:
    if o.type == "MESH" and o.active_material is not None: mats[o.name.split(" [")[0].split("-")[-1]] = o.active_material


def wverts(o):
    m = np.array(o.matrix_world); v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    return v @ m[:3, :3].T + m[:3, 3]


def proj(P):
    W, H = J["W"], J["H"]; out = np.empty((len(P), 2))
    for i, p in enumerate(P):
        c = world_to_camera_view(sc, cam, Vector(p)); out[i] = (c.x * W, (1 - c.y) * H)
    return out


tyres = []  # (name, world verts, body verts)
if GEAR == "n12":
    for o in sc.objects:
        n = o.name.split(" [")[0]
        if n.startswith("BL-bogie-") and n.endswith("charcoal"):
            wv = wverts(o); bv = (np.array(M_bw.inverted()) @ np.c_[wv, np.ones(len(wv))].T).T[:, :3]; tyres.append((n, wv, bv))
else:
    for o in list(sc.objects):
        if o.type == "MESH" and any(k in o.name for k in GEARP): o.hide_render = True; o.hide_viewport = True
    for f in sorted(os.listdir(os.path.join(GEAR, "stl/body"))):
        nm, pose, col = f[:-4].split("__")
        if pose == "table": continue
        bpy.ops.wm.stl_import(filepath=os.path.join(GEAR, "stl/body", f))
        o = bpy.context.selected_objects[0]; o.name = "N15-%s-%s" % (nm, col); o.matrix_world = M_bw
        mm = mats.get(col) or mats.get("white")
        if mm: o.data.materials.append(mm)
        if nm.startswith("BL-bogie-") and col == "charcoal":
            bv = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", bv); bv = bv.reshape(-1, 3)
            tyres.append((nm, wverts(o), bv))
bpy.context.view_layer.update()
WV = np.vstack([t[1] for t in tyres]); BV = np.vstack([t[2] for t in tyres])
rear = BV[:, 0] > BV[:, 0].max() - 4.0
TW = WV[rear]
AW = np.vstack([wverts(o) for o in AIRF])
# airframe near the rear tyre only (body X within the tyre +-6, port half)
AB = (np.array(M_bw.inverted()) @ np.c_[AW, np.ones(len(AW))].T).T[:, :3]
near = (AB[:, 0] > BV[rear, 0].min() - 6) & (AB[:, 0] < BV[rear, 0].max() + 6) & (AB[:, 1] < 2.0)
AWn = AW[near]
pt = proj(TW); pa = proj(AWn)
cols = np.arange(math.floor(pt[:, 0].min()), math.ceil(pt[:, 0].max()) + 1)
best = None
for c in cols:
    mt = np.abs(pt[:, 0] - c) <= 0.5; ma = np.abs(pa[:, 0] - c) <= 0.5
    if not mt.any() or not ma.any(): continue
    vt = pt[mt, 1].min()
    above = pa[ma, 1][pa[ma, 1] < vt + 200]
    if not len(above): continue
    vb = above.max()
    g = vt - vb
    if best is None or g < best[0]: best = (g, c, vt, vb)
ti = np.argmin(np.abs(pt[:, 0] - best[1]) + 1e3 * (np.abs(pt[:, 0] - best[1]) > 0.5) + 1e-3 * pt[:, 1])
p0 = TW[ti]; zb = np.array(M_bw)[:3, 2]
q = proj(np.array([p0, p0 + zb * 1.0]))
s = float(np.hypot(*(q[1] - q[0])))
day = best[0] / s
from mathutils.kdtree import KDTree
kd = KDTree(len(AWn))
for i, v in enumerate(AWn): kd.insert(Vector(v), i)
kd.balance()
g3 = min(kd.find(Vector(v))[2] for v in TW[::3])
air_res = {k: v for k, v in J["residuals_px"].items() if not any(x in k for x in ("hub",))}
res = dict(label=LABEL, gear=GEAR, daylight_mm=float(day), gap_px=float(best[0]), col=int(best[1]), px_per_mm=s, gap3d=float(g3),
           reg_rms_px=J["rms_px"], reg_airframe_only_rms_px=float(np.sqrt(np.mean(np.square(list(air_res.values()))))), n_rear_verts=int(rear.sum()))
print("DAYLIGHT %s: B rear-tyre daylight at A6 %+.3f mm (%.2f px at %.3f px/mm, column %d); 3D tyre->airframe %.3f; registration rms %.2f px (airframe-only %.2f px)" % (
    LABEL, day, best[0], s, best[1], g3, res["reg_rms_px"], res["reg_airframe_only_rms_px"]))
json.dump(res, open(os.path.join(OUT, "daylight-%s.json" % LABEL), "w"), indent=1)
if PNG:
    r.filepath = PNG; bpy.ops.render.render(write_still=True)
