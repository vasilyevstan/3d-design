"""C31 display blend: Boeing747.blend opens ON THE 15-degree STAND with the four main trucks resting on their climb stops.

Owner, 2026-12-23: "the gear is parallel to the body". The sealed C31 blend (c31z9views.py --save-blend) is saved in the installed
(table) frame: the aircraft level on its tyres, the trucks level and the stand drawn in the aircraft frame. Only the cover render
(views/c31-z9-cover.png) showed the stand pose. This step turns that blend into the display file:
  - scene "Stand" (opens first): aircraft and stand as ONE rigid motion about the stand pivot (data/geometry.json 'stand31', pitch
    15 deg nose up, stand base on z 0, the same TAKEOFF as c31z9views.py). Each main truck rests on its climb stop as gravity sets
    it on the stand: the pin axis is the truck's cheek-hole centre (the steel pin is glued in the truck), the pin hangs on the
    bottom of the leg eye / slot in the world-down direction, and the truck turns front-wheels-up about the pin until it first
    touches its leg (BVH triangle overlap, 0.25-degree scan, bisection to 0.01 degree); it is set on the free side. The script
    stops if a truck touches the airframe, the stand or another part anywhere between level and its stop.
  - scene "Table": linked copies (the same mesh data) in the table frame, trucks level, no stand.
  - the 3D viewports look through the scene camera (the cover view in "Stand").
Mesh data are not changed: only object transforms, the Table scene and the viewport.

usage: Blender -b Boeing747.blend --python-exit-code 1 -P c31stand_blend.py -- GEOMETRY_JSON OUT.blend
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:]
GEO, OUT = Path(a[0]), Path(a[1])
# Search centres for the pin holes: c31geo.unit_info at C31_K 1.25 (X = mid-tandem - 0.45, Z0 = the pin datum). Blender's Python
# has no shapely, so the values are listed here; every hole is then measured on the mesh and checked below.
UNITS = {"Gear_L_Wing": (198.4001, -34.3753, 1.0647), "Gear_R_Wing": (198.4001, 34.3753, 1.0647),
         "Gear_L_Body": (217.6116, -12.0017, 1.1647), "Gear_R_Body": (217.6116, 12.0017, 1.1647)}
PIN_R = 0.50                 # c31geo PIN_D 1.00 (OD1 assumption)
EYE_R = 0.625                # leg eye half-width: body BORE_D 1.25, wing SLOT_WH (1.25, 1.60)
HOLE_R = 0.525               # truck cheek hole, c31geo CHEEK_HOLE_D 1.05
COVER_BACK = (-1.18, -1.85, .42)   # c31z9views VIEWS["cover"] camera direction (towards the camera)

s = bpy.context.scene
objs = {o.name: o for o in s.objects if o.type == "MESH"}
cam = s.camera
assert cam is not None and all(o.matrix_world == Matrix.Identity(4) for o in objs.values()), \
    "input must be the sealed table-frame blend (identity transforms, scene camera at the cover view)"
st = json.loads(GEO.read_text())["stand31"]
pv, pitch = Vector(st["pivot"]), st["pitch_deg"]


def arrays(o):
    me = o.data
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", V)
    T = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", T)
    return V.reshape(-1, 3), T.reshape(-1, 3)


D = {n: arrays(o) for n, o in objs.items()}


def tree(V, T):
    return BVHTree.FromPolygons(V.tolist(), T.tolist())


def xf(M, V):
    A = np.array(M)
    return V @ A[:3, :3].T + A[:3, 3]


def circle_xz(P):
    """Kasa least-squares circle in the x-z plane: centre x, centre z, radius"""
    A = np.c_[2 * P[:, 0], 2 * P[:, 2], np.ones(len(P))]
    cx, cz, c = np.linalg.lstsq(A, (P[:, [0, 2]] ** 2).sum(1), rcond=None)[0]
    return cx, cz, math.sqrt(c + cx * cx + cz * cz)


M = Matrix.Rotation(math.radians(pitch), 4, "Y") @ Matrix.Translation(-pv)
stand = [n for n in objs if n.startswith("Stand")]
zmin = min(xf(M, D[n][0])[:, 2].min() for n in stand)
TAKEOFF = Matrix.Translation((pv.x, 0, -zmin)) @ M                                    # = c31z9views.TAKEOFF (stand31)
down = Matrix.Rotation(math.radians(pitch), 3, "Y").transposed() @ Vector((0, 0, -1))  # world-down in the aircraft frame

trucks = {}
for u, (X, Y, Z0) in UNITS.items():
    mem = [n for n in objs if n.startswith(u + "_")]
    leg = max((n for n in mem if n.endswith("_Porcelain")), key=lambda n: D[n][0][:, 2].max())   # as c31z9views.truck_objects
    trk = [n for n in mem if n != leg]
    Tw = np.vstack([D[n][0] for n in trk if n.endswith("_Porcelain")])
    dy, r = np.abs(Tw[:, 1] - Y), np.hypot(Tw[:, 0] - X, Tw[:, 2] - Z0)
    cx, cz, cr = circle_xz(Tw[(dy > 0.78) & (dy < 2.14) & (r > 0.30) & (r < 0.75)])
    assert abs(cr - HOLE_R) < 0.01 and math.hypot(cx - X, cz - Z0) < 0.2, (u, "pin hole", cx, cz, cr)
    L = D[leg][0]
    rl = np.hypot(L[:, 0] - cx, L[:, 2] - cz)
    E = L[(np.abs(L[:, 1] - Y) < 0.66) & (rl > 0.35) & (rl < 1.05)]
    x0, x1 = E[:, 0].min(), E[:, 0].max()
    assert abs((x1 - x0) - 2 * EYE_R) < 0.01, (u, "eye width", x1 - x0)
    ex = (x0 + x1) / 2
    zb = E[np.abs(E[:, 0] - ex) < 0.08][:, 2].min()                     # bottom of the eye / slot on its centreline
    P = Vector((ex, Y, zb + EYE_R)) + (EYE_R - PIN_R) * down             # the pin centre, hanging on the eye bottom
    C = Vector((cx, Y, cz))
    others = [n for n in objs if n not in mem]
    Vo = np.vstack([D[n][0] for n in others])
    off = np.cumsum([0] + [len(D[n][0]) for n in others])[:-1]
    t_oth = tree(Vo, np.vstack([D[n][1] + o for n, o in zip(others, off)]))
    t_leg = tree(*D[leg])

    def pose_m(th, P=P, C=C):
        return Matrix.Translation(P) @ Matrix.Rotation(math.radians(th), 4, "Y") @ Matrix.Translation(-C)

    def hits(th, trk=trk, t_leg=t_leg, t_oth=t_oth, pose_m=pose_m):
        hl = ho = False
        for n in trk:
            t2 = tree(xf(pose_m(th), D[n][0]), D[n][1])
            hl = hl or bool(t2.overlap(t_leg))
            ho = ho or bool(t2.overlap(t_oth))
        return hl, ho

    assert hits(0.0) == (False, False), (u, "contact when hanging level")
    hi = next((t for t in np.arange(0.25, 90.01, 0.25) if hits(t)[0]), None)
    assert hi is not None, (u, "no climb stop within 90 deg")
    lo = hi - 0.25
    while hi - lo > 0.01:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if hits(mid)[0] else (mid, hi)
    bad = [round(float(t), 2) for t in list(np.arange(0.0, lo, 0.25)) + [lo] if hits(t)[1]]
    assert not bad and not hits(lo)[0], (u, "contact on the way to the stop", bad)
    trucks[u] = (trk, pose_m(lo))
    print("C31 STAND-BLEND %s: pin (truck hole) x %.4f z %.4f r %.4f; eye bottom z %.4f; hanging pin x %.4f z %.4f; rests on its "
          "climb stop at %.2f deg to the airframe = %.2f deg to the ground (first leg contact %.2f)"
          % (u, cx, cz, cr, zb, P.x, P.z, lo, lo + pitch, hi), flush=True)

# scene "Stand": the aircraft on the stand, trucks on their stops
s.name = "Stand"
for o in objs.values():
    o.matrix_world = TAKEOFF
    o.hide_render = False
for trk, Mt in trucks.values():
    for n in trk:
        objs[n].matrix_world = TAKEOFF @ Mt

# scene "Table": linked copies in the table frame, trucks level, no stand
tsc = bpy.data.scenes.new("Table")
tsc.render.engine = s.render.engine
tsc.render.resolution_x, tsc.render.resolution_y = s.render.resolution_x, s.render.resolution_y
tsc.render.resolution_percentage = s.render.resolution_percentage
tsc.render.image_settings.file_format = s.render.image_settings.file_format
tsc.render.image_settings.color_mode = s.render.image_settings.color_mode
tsc.display.render_aa = s.display.render_aa
for k in ("light", "color_type", "show_shadows", "show_cavity", "cavity_type", "show_specular_highlight", "show_object_outline"):
    setattr(tsc.display.shading, k, getattr(s.display.shading, k))
tsc.view_settings.view_transform = s.view_settings.view_transform
tsc.world = s.world
for n, o in objs.items():
    if n in stand:
        continue
    t = o.copy()
    t.name = "Table " + n
    t.matrix_world = Matrix.Identity(4)
    tsc.collection.objects.link(t)
tcam = cam.copy()
tcam.data = cam.data.copy()
tcam.name = tcam.data.name = "cam_table"
tsc.collection.objects.link(tcam)
tsc.camera = tcam
# frame every table-pose vertex from the cover direction, 24 px margin (the c31z9views.place_fit iteration)
back = Vector(COVER_BACK).normalized()
right = Vector((0, 0, 1)).cross(back).normalized()
up = back.cross(right).normalized()
tcam.rotation_euler = Matrix((right, up, back)).transposed().to_euler()
cd = tcam.data
cd.type, cd.sensor_fit, cd.shift_x, cd.shift_y = "PERSP", "HORIZONTAL", 0.0, 0.0
rx, ry, aim = tsc.render.resolution_x, tsc.render.resolution_y, 24.0
Pt = np.vstack([D[n][0] for n in objs if n not in stand])
R_, U_, B_ = (np.array(v) for v in (right, up, back))
c = Pt.mean(axis=0)
rad = float(np.linalg.norm(Pt - c, axis=1).max())
loc = c + B_ * rad * 3.0
f = cd.lens / cd.sensor_width * rx
for _ in range(60):
    d = Pt - loc
    zc = -(d @ B_)
    q = np.column_stack([rx / 2 + f * (d @ R_) / zc, ry / 2 - f * (d @ U_) / zc])
    lo_, hi_ = q.min(axis=0), q.max(axis=0)
    mid, depth = (lo_ + hi_) / 2, float(np.median(zc))
    loc = loc + R_ * (mid[0] - rx / 2) * depth / f - U_ * (mid[1] - ry / 2) * depth / f
    loc = loc - B_ * depth * (1.0 - max((hi_[0] - lo_[0]) / (rx - 2 * aim), (hi_[1] - lo_[1]) / (ry - 2 * aim)))
tcam.location = Vector(loc.tolist())
dist = float(np.linalg.norm(loc - c))
cd.clip_start, cd.clip_end = max(1.0, dist - 2 * rad), dist + 2 * rad
# the Table scene is not the context scene: evaluate it before reading matrix_world, then cross-check with Blender's projection
from bpy_extras.object_utils import world_to_camera_view
tsc.view_layers[0].update()
qb = np.array([world_to_camera_view(tsc, tcam, Vector(p.tolist()))[:2] for p in Pt[::25]])
assert (qb >= 0).all() and (qb <= 1).all(), "Table camera does not frame the aircraft"
print("C31 STAND-BLEND Table camera %s: every sampled vertex inside the frame (x %.3f..%.3f, y %.3f..%.3f)"
      % (tcam.name, qb[:, 0].min(), qb[:, 0].max(), qb[:, 1].min(), qb[:, 1].max()), flush=True)
s.view_layers[0].update()

for sc in bpy.data.screens:                       # open looking through the scene camera
    for ar in sc.areas:
        for sp in ar.spaces:
            if sp.type == "VIEW_3D":
                sp.region_3d.view_perspective = "CAMERA"

bpy.context.preferences.filepaths.save_version = 0
OUT.parent.mkdir(parents=True, exist_ok=True)
if OUT.exists():
    OUT.unlink()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
print("C31 STAND-BLEND ->", OUT, "scenes", [x.name for x in bpy.data.scenes], "active", bpy.context.scene.name, flush=True)
