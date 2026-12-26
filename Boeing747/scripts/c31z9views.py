"""C31 FINAL-J J-9(e) Z9 views: cover, profile, plan, front and rear-3/4 rendered at 1:160 from the sealed kit meshes.

Input RUN/stl/*.stl (the installed frame, as c30g10_render; 'mod' modifiers are not parts). Colours by filename suffix (the four
AMS filaments). Workbench STUDIO, shadows OFF, Standard view transform. Table pose (gear on the table, no stand) for profile, plan,
front and rear-3/4 (orthographic, framed on the aircraft's bounds); the cover is the stand pose (the aircraft pitched about the stand
pivot, geometry.json 'stand', as c31rf1pair_render.TAKEOFF), perspective 85 mm from front-left, a little above.
Each orthographic view also gets a silhouette ID pass (FLAT, object colour white, background black, AA off) whose pixel extent
times the mm-per-pixel gives the measured length (profile) and span (plan) for the Z9 gate (c31z9gate.py).

usage: Blender -b --factory-startup --python-exit-code 1 -P c31z9views.py -- RUN OUTDIR [--only profile,plan] [--tag NAME]
Writes OUTDIR/c31-z9-<view>.png, OUTDIR/c31-z9-<view>-sil.png and OUTDIR/z9views.json (per view: camera, ortho scale, mm/px,
measured extents, PNG SHA-256; the SHA-256 of every input STL; the kit's geometry.json scale and G2 nominal L / span).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1:]
RUN, OUT = Path(a[0]), Path(a[1])
ONLY = a[a.index("--only") + 1].split(",") if "--only" in a else None
TAG = a[a.index("--tag") + 1] if "--tag" in a else "c31-z9"
# FINAL-N N-10: per-truck climb-stop pose for the stand cover.  --units FILE = {unit: {X, Y, Z0, fam, climb}} from
# c31geo.unit_info (written by c31z9gate.py --units-json; Blender's Python has no shapely); --save-blend PATH saves the scene.
UNITS = json.loads(Path(a[a.index("--units") + 1]).read_text()) if "--units" in a else None
SAVE_BLEND = Path(a[a.index("--save-blend") + 1]) if "--save-blend" in a else None
MARGIN_AIM = 24.0          # px; G-COVER needs >= 12 on every side
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
COL = {"Porcelain": "F3F1E9", "Evergreen": "267156", "Alloy": "A6ACB0", "Blue black": "243542"}
mats = {}
for n, c in COL.items():
    m = bpy.data.materials.new(n)
    m.diffuse_color = tuple(((int(c[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)) + (1,)
    mats[n] = m


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


inputs = {}
objs = {}
STLDIR = RUN / "stl" if (RUN / "stl").is_dir() else RUN   # C30 run folders keep the STLs at the top level (control input)
for p in sorted(STLDIR.glob("*.stl")):
    inputs[p.name] = sha(p)
    bpy.ops.wm.stl_import(filepath=str(p))
    o = bpy.context.selected_objects[0]
    o.name = p.stem
    o.data.materials.clear()
    o.data.materials.append(mats[p.stem.rsplit("_", 1)[1]])
    objs[p.stem] = o
geo = json.loads((RUN / "geometry.json").read_text()) if (RUN / "geometry.json").exists() else {}
st = geo.get("stand") or {}

s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.show_shadows = False
sh.show_cavity = True
sh.cavity_type = "WORLD"
sh.show_specular_highlight = True
sh.show_object_outline = False
s.display.render_aa = "8"
s.view_settings.view_transform = "Standard"
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.resolution_percentage = 100
if s.world is None:
    s.world = bpy.data.worlds.new("W")
s.world.color = (.068, .082, .097)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
s.collection.objects.link(cam)
s.camera = cam

TAKEOFF = Matrix.Identity(4)
ST31 = geo.get("stand31")
if ST31:
    # F8-LIFT Z12 stand (c31stand.py): the Stand STL is modelled in the aircraft frame (post axis AX tilted 15 deg); the display pose
    # is ONE rigid motion for aircraft AND stand: rotate +pitch about Y around the pivot (AX -> +Z), base bottom lifted to z 0.
    pv = Vector(ST31["pivot"])
    M = Matrix.Rotation(math.radians(ST31["pitch_deg"]), 4, "Y") @ Matrix.Translation(-pv)
    zmin = min((M @ v.co).z for n, o in objs.items() if n.startswith("Stand") for v in o.data.vertices)
    TAKEOFF = Matrix.Translation((pv.x, 0, -zmin)) @ M
elif st:
    pv = Vector(st["pivot"])
    TAKEOFF = (Matrix.Translation((pv.x, 0, -st["base_bottom_mm"])) @ Matrix.Rotation(math.radians(st["pitch_deg"]), 4, "Y")
               @ Matrix.Translation(-pv))


def truck_objects():
    """{object name: unit} for the main-truck objects: every object of a main unit except its leg (the highest-top porcelain
    piece, as c31stance.read_kit), so 2 per unit: the white truck and the black tyre set."""
    out = {}
    for u in ("Gear_L_Wing", "Gear_R_Wing", "Gear_L_Body", "Gear_R_Body"):
        mem = [n for n in objs if n.startswith(u + "_")]
        white = [n for n in mem if n.endswith("_Porcelain")]
        leg = max(white, key=lambda n: max(Vector(c).z for c in objs[n].bound_box))
        for n in mem:
            if n != leg:
                out[n] = u
    return out


def truck_matrix(u, sign=1.0, swap=False):
    """N-10: TAKEOFF @ T(p) @ R_y(theta) @ T(-p) about the unit's pin axis p = (X, Y, Z0); theta + = front wheels up."""
    d = UNITS[u]
    th = d["climb"]
    if swap:
        th = UNITS[next(k for k, v in UNITS.items() if v["fam"] != d["fam"])]["climb"]
    p = Vector((d["X"], d["Y"], d["Z0"]))
    return TAKEOFF @ Matrix.Translation(p) @ Matrix.Rotation(math.radians(sign * th), 4, "Y") @ Matrix.Translation(-p)


def pose(stand, trucks=False):
    for n, o in objs.items():
        o.matrix_world = TAKEOFF if (stand and (ST31 or not n.startswith("Stand"))) else Matrix.Identity(4)
        o.hide_render = (n.startswith("Stand") and not stand)
    if stand and trucks:
        for n, u in truck_objects().items():
            objs[n].matrix_world = truck_matrix(u)
    bpy.context.view_layer.update()


def all_verts():
    """world coordinates of every vertex of every render-visible object (numpy, N x 3)"""
    out = []
    for n, o in objs.items():
        if o.hide_render:
            continue
        me = o.data
        co = np.empty(len(me.vertices) * 3, np.float64)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        M = np.array(o.matrix_world)
        out.append(co @ M[:3, :3].T + M[:3, 3])
    return np.vstack(out)


def project(P, loc, right, up, back, lens, sw, res):
    """pixel coords (x right, y down from the top row) of world points P for a PERSP camera, sensor fit HORIZONTAL, no shift"""
    d = P - np.asarray(loc)
    xc, yc, zc = d @ np.asarray(right), d @ np.asarray(up), -(d @ np.asarray(back))
    f = lens / sw * res[0]
    return np.column_stack([res[0] / 2 + f * xc / zc, res[1] / 2 - f * yc / zc])


def place_fit(back, upw, res, lens=85.0, aim=MARGIN_AIM):
    """N-10: frame ALL visible vertices (stand included), centred, with `aim` px on the binding side; same view direction as
    the shipped cover.  Iterates camera translation (lateral to centre, along `back` to fit); returns the camera record."""
    right, up, back = basis(back, upw)
    rx, ry = res
    s.render.resolution_x, s.render.resolution_y = rx, ry
    cam.rotation_euler = Matrix((right, up, back)).transposed().to_euler()
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.shift_x = cam.data.shift_y = 0.0
    sw = cam.data.sensor_width
    P = all_verts()
    R_, U_, B_ = (np.array(v) for v in (right, up, back))
    c = P.mean(axis=0)
    rad = float(np.linalg.norm(P - c, axis=1).max())
    loc = c + B_ * rad * 3.0
    for _ in range(60):
        q = project(P, loc, R_, U_, B_, lens, sw, res)
        lo, hi = q.min(axis=0), q.max(axis=0)
        mid = (lo + hi) / 2
        depth = float(np.median(-((P - loc) @ B_)))
        f = lens / sw * rx
        loc = loc + R_ * (mid[0] - rx / 2) * depth / f - U_ * (mid[1] - ry / 2) * depth / f
        need = max((hi[0] - lo[0]) / (rx - 2 * aim), (hi[1] - lo[1]) / (ry - 2 * aim))
        loc = loc - B_ * depth * (1.0 - need)
    q = project(P, loc, R_, U_, B_, lens, sw, res)
    cam.location = Vector(loc.tolist())
    dist_ = float(np.linalg.norm(loc - c))
    cam.data.clip_start, cam.data.clip_end = max(1.0, dist_ - 2 * rad), dist_ + 2 * rad
    bpy.context.view_layer.update()
    # cross-check the numpy projection against Blender's own camera projection on a sample
    from bpy_extras.object_utils import world_to_camera_view
    idx = np.linspace(0, len(P) - 1, 200).astype(int)
    bq = np.array([[(v := world_to_camera_view(s, cam, Vector(P[i].tolist()))).x * rx, (1 - v.y) * ry] for i in idx])
    xchk = float(np.abs(bq - q[idx]).max())
    assert xchk < 0.05, ("projection cross-check", xchk)
    marg = dict(left=float(q[:, 0].min()), right=float(rx - q[:, 0].max()), top=float(q[:, 1].min()),
                bottom=float(ry - q[:, 1].max()))
    return dict(type="PERSP", lens=lens, sensor_width=sw, sensor_fit="HORIZONTAL", shift=[0.0, 0.0], location=loc.tolist(),
                right=list(right), up=list(up), back=list(back), target=c.tolist(), distance=dist_, n_vertices=int(len(P)),
                margin_px=marg, min_margin_px=min(marg.values()), blender_projection_check_px=xchk)


def corners(only_aircraft=True):
    pts = []
    for n, o in objs.items():
        if o.hide_render or (only_aircraft and n.startswith("Stand")):
            continue
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    return pts


def basis(back, upw):
    back = Vector(back).normalized()
    right = Vector(upw).cross(back).normalized()
    up = back.cross(right).normalized()
    return right, up, back


def place(back, upw, res, persp=False, lens=85.0, pad=1.06, stand=False):
    right, up, back = basis(back, upw)
    pts = corners(only_aircraft=not stand)
    pr = [p.dot(right) for p in pts]
    pu = [p.dot(up) for p in pts]
    pb = [p.dot(back) for p in pts]
    cr, cu = (min(pr) + max(pr)) / 2, (min(pu) + max(pu)) / 2
    er, eu = max(pr) - min(pr), max(pu) - min(pu)
    rx, ry = res
    s.render.resolution_x, s.render.resolution_y = rx, ry
    R = Matrix((right, up, back)).transposed()
    cam.rotation_euler = R.to_euler()
    if not persp:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = max(er, eu * rx / ry) * pad if rx >= ry else max(eu, er * ry / rx) * pad
        dist = max(pb) - min(pb) + 200.0
        cam.location = right * cr + up * cu + back * (max(pb) + 200.0)
        cam.data.clip_start, cam.data.clip_end = 1.0, dist + 400.0
        return dict(type="ORTHO", ortho_scale=cam.data.ortho_scale, mm_per_px=cam.data.ortho_scale / max(rx, ry),
                    right=list(right), up=list(up), back=list(back), extent_rb_mm=[er, eu])
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.sensor_fit = "HORIZONTAL"
    fov = 2 * math.atan(cam.data.sensor_width / 2 / lens)
    c = sum(pts, Vector()) / len(pts)
    rad = max((p - c).length for p in pts)
    dist = rad / math.sin(fov / 2) * 0.82
    cam.location = c + back * dist
    cam.data.clip_start, cam.data.clip_end = max(1.0, dist - 2 * rad), dist + 2 * rad
    return dict(type="PERSP", lens=lens, distance=dist, target=list(c), back=list(back))


def render(fn):
    s.render.filepath = str(fn)
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(str(fn))
    arr = np.array(img.pixels[:], dtype=np.float32).reshape(img.size[1], img.size[0], -1)
    bpy.data.images.remove(img)
    return arr


def silhouette(fn, mmpx):
    keep = (sh.light, sh.color_type, s.display.render_aa, sh.show_cavity, sh.show_specular_highlight, tuple(s.world.color))
    sh.light, sh.color_type, s.display.render_aa, sh.show_cavity, sh.show_specular_highlight = "FLAT", "OBJECT", "OFF", False, False
    s.world.color = (0, 0, 0)
    for o in objs.values():
        o.color = (1, 1, 1, 1)
    arr = render(fn)
    sh.light, sh.color_type, s.display.render_aa, sh.show_cavity, sh.show_specular_highlight = keep[:5]
    s.world.color = keep[5]
    m = arr[:, :, 0] > 0.5
    ys, xs = np.nonzero(m)
    return dict(px=int(m.sum()), w_px=int(xs.max() - xs.min() + 1), h_px=int(ys.max() - ys.min() + 1),
                w_mm=round(float(xs.max() - xs.min() + 1) * mmpx, 3), h_mm=round(float(ys.max() - ys.min() + 1) * mmpx, 3))


if "--window-pair" in a:
    # Fixed in aircraft coordinates, never refit to a candidate. The crop
    # rolls the stripe up to the right as in the owner's side screenshot.
    pose(False)
    for label, centre, width, height, back, up in (
        ("side", (221,0,59), 465, 480, (0,-1,0), (0,0,1)),
        ("crop", (39.6*geo["scale"],-20,16.5*geo["scale"]), 57, 344, (-.08,-1,.06), (.088,0,1)),
    ):
        axes=basis(back,up)
        cam.rotation_euler=Matrix(axes).transposed().to_euler()
        cam.location=Vector(centre)+axes[2]*500
        cam.data.type="ORTHO"
        cam.data.ortho_scale=width
        cam.data.clip_end=1000
        s.render.resolution_x,s.render.resolution_y=1800,height
        for mode in ("MATERIAL","SINGLE"):
            sh.color_type=mode
            render(OUT/f"{TAG}-{label}-{mode}.png")
    sys.exit(0)

VIEWS = {   # name: (stand pose, camera back vector (towards the camera), world up, resolution, perspective)
    "cover": (True, (-1.18, -1.85, .42), (0, 0, 1), (1420, 860), True),
    "profile": (False, (0, -1, 0), (0, 0, 1), (1800, 560), False),
    "plan": (False, (0, 0, 1), (0, 1, 0), (1600, 1400), False),
    "front": (False, (-1, 0, 0), (0, 0, 1), (1600, 560), False),
    "rear34": (False, (1, -.8, .25), (0, 0, 1), (1600, 900), False),
}
rec = {"run": str(RUN), "inputs_stl_sha256": inputs, "scale": geo.get("scale"), "views": {}}
JP = OUT / f"{TAG}-views.json"
if ONLY and JP.exists():                  # N-10: re-render some views only; keep the other views' records (and bytes) as they are
    old_rec = json.loads(JP.read_text())
    assert old_rec["inputs_stl_sha256"] == inputs, "kept views were rendered from other STLs"
    rec["views"] = old_rec["views"]
for name, (stand, back, upw, res, persp) in VIEWS.items():
    if ONLY and name not in ONLY:
        continue
    cover_n10 = (name == "cover" and UNITS is not None)
    pose(stand, trucks=cover_n10)
    if cover_n10:
        cfg = place_fit(back, upw, res)
        cfg["takeoff"] = [list(r) for r in TAKEOFF]
        cfg["units"] = UNITS
        cfg["trucks"] = truck_objects()
        cfg["matrix_world"] = {n: [list(r) for r in o.matrix_world] for n, o in objs.items()}
    else:
        cfg = place(back, upw, res, persp=persp, stand=stand)
    fn = OUT / f"{TAG}-{name}.png"
    render(fn)
    v = dict(file=fn.name, sha256=sha(fn), stand_pose=stand, resolution=list(res), camera=cfg)
    if not persp:
        sfn = OUT / f"{TAG}-{name}-sil.png"
        v["silhouette"] = silhouette(sfn, cfg["mm_per_px"])
        v["silhouette"]["sha256"] = sha(sfn)
    rec["views"][name] = v
    print(f"Z9 VIEW {name}: {fn.name} {res[0]}x{res[1]} {cfg['type']}"
          + (f" {cfg['mm_per_px']:.4f} mm/px; silhouette {v['silhouette']['w_mm']} x {v['silhouette']['h_mm']} mm" if not persp else "")
          + f"; sha {v['sha256'][:12]}", flush=True)
JP.write_text(json.dumps(rec, indent=1))
if SAVE_BLEND:
    # N-11 deliverable .blend: the sealed kit meshes in the installed (table) frame, identity transforms (mesh data = STL bytes'
    # geometry), stand shown, four AMS materials, the scene camera at the cover view
    pose(True, trucks=UNITS is not None)
    place_fit(*VIEWS["cover"][1:4])
    pose(False)
    for n, o in objs.items():
        o.hide_render = False
    SAVE_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0          # no .blend1 backup next to the deliverable
    if SAVE_BLEND.exists():
        SAVE_BLEND.unlink()
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVE_BLEND), compress=True)
    print("c31z9views blend ->", SAVE_BLEND, sha(SAVE_BLEND))
print("c31z9views ->", OUT)
