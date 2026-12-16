"""dispute7 §3 shade check worker (owner-scoped): Workbench STUDIO MATERIAL renders (glance.py settings) at photo-side (L door)
and R raking (R door), a flat ID pass of the rear door skin, and the door-skin triangles above z 24.99 design projected to
pixels (kerf band excluded). Optional control: a 2 x 2 door-material patch tilted 5 deg off the door surface.
  Blender -b <blend> -P c7d7shade.py -- <camdir> <outdir> <patch 0|1>"""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.object_utils import world_to_camera_view

a = sys.argv[sys.argv.index("--") + 1:]; camdir, out, patch = a[0], a[1], a[2] in ("1", "2"); TILT_AX = "v" if a[2] == "2" else "u"
sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading
sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
co.rotation_mode = "QUATERNION"
Z = 24.99 * 1.0200238725679893
dg = bpy.context.evaluated_depsgraph_get()
info = {"patches": {}}


def door(L):
    o = bpy.data.objects[f"{L} rear door skin"]; ev = o.evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world
    me.calc_loop_triangles()
    V = np.array([tuple(M @ v.co) for v in me.vertices]); T = np.array([tuple(t.vertices) for t in me.loop_triangles])
    ev.to_mesh_clear()
    return o, V, T


def add_patch(L):
    o, V, T = door(L); s = -1 if L == "L" else 1
    up = V[:, 2] > Z + 1.0; x = 0.5 * (V[up, 0].min() + V[up, 0].max()); z = Z + 2.0
    org = Vector((x, s * 40.0, z)); hit = o.evaluated_get(dg).ray_cast(o.matrix_world.inverted() @ org,
                                                                        o.matrix_world.inverted().to_3x3() @ Vector((0, -s, 0)))
    p = o.matrix_world @ hit[1]; n = (o.matrix_world.to_3x3() @ hit[2]).normalized()
    if n.y * s < 0:
        n = -n
    u = Vector((1, 0, 0)); u = (u - n * u.dot(n)).normalized(); v = n.cross(u).normalized()
    R = Matrix.Rotation(math.radians(5.0), 3, u if TILT_AX == "u" else v); n2 = R @ n; v2 = R @ v; u2 = R @ u
    c = p + n * 0.09
    vs = [c + u2 * i + v2 * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    me = bpy.data.meshes.new("patch"); me.from_pydata([tuple(q) for q in vs], [], [(0, 1, 2, 3) if n2.dot((vs[1] - vs[0]).cross(vs[2] - vs[0])) > 0 else (3, 2, 1, 0)])
    me.materials.append(o.material_slots[0].material)
    ob = bpy.data.objects.new(f"{L} d7 tilted patch", me); sc.collection.objects.link(ob)
    info["patches"][L] = {"centre": list(c), "normal_door": list(n), "normal_patch": list(n2), "tilt_deg": 5.0, "tilt_axis": TILT_AX}


if patch:
    add_patch("L"); add_patch("R")
    dg = bpy.context.evaluated_depsgraph_get()


def set_cam(view):
    if view == "photo-side":
        j = json.load(open(f"{camdir}/photo-side.json"))
        sc.render.resolution_x, sc.render.resolution_y = j["width"] // 2, j["height"] // 2
        co.location = j["location"]; co.rotation_quaternion = Quaternion(j["rotation_quat_wxyz"])
        cam.type = j.get("type", "PERSP"); cam.lens = j["lens_mm"]; cam.sensor_width = j["sensor_width_mm"]
        cam.sensor_fit = j.get("sensor_fit", "HORIZONTAL"); cam.shift_x = j.get("shift_x", 0); cam.shift_y = j.get("shift_y", 0)
        cam.clip_start = 1; cam.clip_end = 5000
        sh.studio_light = "Default" if "Default" in [s.name for s in bpy.context.preferences.studio_lights] else sh.studio_light
    else:
        cam.shift_x = cam.shift_y = 0; cam.sensor_fit = "AUTO"; cam.sensor_width = 36; cam.lens = 85
        sc.render.resolution_x, sc.render.resolution_y = 1400, 900
        loc, tgt = Vector((-20, 95, 22)), Vector((36, 27, 18))
        co.location = loc; co.rotation_quaternion = (tgt - loc).to_track_quat('-Z', 'Y')
        sh.studio_light = "paint.sl" if "paint.sl" in [s.name for s in bpy.context.preferences.studio_lights] else sh.studio_light
    bpy.context.view_layer.update()


def project_mask(L):
    o, V, T = door(L); W, H = sc.render.resolution_x, sc.render.resolution_y
    xmax = V[V[:, 2] > Z, 0].max()
    keep = np.all(V[T][:, :, 2] > Z, 1) & np.all(V[T][:, :, 0] < xmax - 0.6, 1)
    P = np.array([tuple(world_to_camera_view(sc, co, Vector(p))) for p in V])
    img = np.zeros((H, W), bool)
    yy, xx = np.mgrid[0:H, 0:W]
    for t in T[keep]:
        q = P[t][:, :2] * [W, H]; q[:, 1] = H - q[:, 1]
        x0, x1 = int(max(0, q[:, 0].min())), int(min(W - 1, q[:, 0].max()) + 1)
        y0, y1 = int(max(0, q[:, 1].min())), int(min(H - 1, q[:, 1].max()) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        X, Y = xx[y0:y1, x0:x1] + .5, yy[y0:y1, x0:x1] + .5
        (ax, ay), (bx, by), (cx, cy) = q
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-12:
            continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d; l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
        img[y0:y1, x0:x1] |= (l1 >= 0) & (l2 >= 0) & (1 - l1 - l2 >= 0)
    return img, float(xmax)


for view, L in (("photo-side", "L"), ("R_raking", "R")):
    set_cam(view)
    sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True
    sc.render.filepath = f"{out}/{view}.png"; bpy.ops.render.render(write_still=True)
    # flat ID pass: the rear door skin white, everything else black
    sh.light = "FLAT"; sh.color_type = "OBJECT"; sh.show_cavity = False
    keep_col = {o.name: tuple(o.color) for o in bpy.data.objects}
    for o in bpy.data.objects:
        o.color = (1, 1, 1, 1) if o.name == f"{L} rear door skin" else (0, 0, 0, 1)
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = f"{out}/{view}-id.png"; bpy.ops.render.render(write_still=True)
    for o in bpy.data.objects:
        o.color = keep_col[o.name]
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else sc.view_settings.view_transform
    m, xmax = project_mask(L)
    np.save(f"{out}/{view}-proj.npy", m)
    W, H = sc.render.resolution_x, sc.render.resolution_y
    o, V, T = door(L)
    up = V[:, 2] > Z + 1.0; tgt = np.array([0.5 * (V[up, 0].min() + V[up, 0].max()), 0, Z + 2.0])
    p0 = V[np.argmin(np.abs(V[:, 0] - tgt[0]) + np.abs(V[:, 2] - tgt[2]))]
    c2 = np.array([tuple(world_to_camera_view(sc, co, Vector(p))) for p in (p0, p0 + np.array([1.0, 0, 0]), p0 + np.array([0, 0, 1.0]))])
    ex, ez = (c2[1, :2] - c2[0, :2]) * [W, H], (c2[2, :2] - c2[0, :2]) * [W, H]
    info[view] = {"door": L, "xmax_above_z": xmax, "px_per_mm": float(math.sqrt(abs(ex[0] * ez[1] - ex[1] * ez[0]))),
                  "px_per_mm_x": float(np.linalg.norm(ex)), "px_per_mm_z": float(np.linalg.norm(ez)), "at": list(p0), "size": [W, H]}
json.dump(info, open(f"{out}/info.json", "w"), indent=1)
