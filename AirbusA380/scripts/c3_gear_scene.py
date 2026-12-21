"""Blender inspection scene for the printed aircraft with SG01 gear.

    Blender -b --factory-startup --python-exit-code 1 -P c3_gear_scene.py -- POSE_DIR STAND_DIR OUT_DIR

POSE_DIR is c3_gear_pose.py output (aircraft coordinates). Builds collections Airframe,
Gear down, Gear stowed, Table (resting plane from stance.json) and Stand (stand.json seat),
checks every object against its NPZ, renders grey and AMS views of the table, stand and
liftoff states, animates the rear gear folding on the stand (motion.json) and saves
OUT_DIR/AirbusA380.blend on the stand with the gear down."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from c2_storage import read
from c2r_scene import fastmesh

AMS = {1: ("AMS 1 warm white", "F3F1E9"), 2: ("AMS 2 charcoal", "383C42"),
       3: ("AMS 3 alloy", "A9ADB2"), 4: ("AMS 4 red", "CF263B")}


def linear(hexa):
    c = np.array([int(hexa[i:i+2], 16)/255 for i in (0, 2, 4)])
    return (*np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4), 1.)


def material(name, rgba):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgba
    return m


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def obj(coll, name, v, f, mat, matrix=None):
    data = fastmesh(name, v, f)
    data.materials.append(mat)
    data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), bool))
    data.set_sharp_from_angle(angle=np.deg2rad(30.))
    o = bpy.data.objects.new(name, data)
    coll.objects.link(o)
    if matrix is not None:
        o.matrix_world = Matrix(matrix)
    return o


def load(path):
    with np.load(path, allow_pickle=False) as m:
        return m["v"], m["f"]


def camera(coll, name, loc, target, scale=None, lens=85, frame=None, res=(1600, 1000)):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    coll.objects.link(c)
    c.data.clip_start, c.data.clip_end = .5, 5000
    c.location = loc
    c.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if scale:
        c.data.type, c.data.ortho_scale = "ORTHO", scale
    else:
        c.data.lens = lens
    if frame is not None:
        bpy.context.view_layer.update()
        c.matrix_world = Matrix(frame) @ c.matrix_world
    c["res"] = list(res)
    return c


def ease(t):
    return t*t*(3.-2.*t)


def track_deg(track, f):
    """Hinge angle at frame f; eased between the track's keys, held outside them."""
    if f <= track[0][0]:
        return track[0][1]
    for (f0, d0), (f1, d1) in zip(track, track[1:]):
        if f0 <= f <= f1:
            return d0 if f1 == f0 else d0+(d1-d0)*ease((f-f0)/(f1-f0))
    return track[-1][1]


def hinge_matrix(point, axis, deg):
    p = Vector(point)
    return Matrix.Translation(p) @ Matrix.Rotation(np.deg2rad(deg), 4, Vector(axis)) @ Matrix.Translation(-p)


def world(o):
    v = np.empty(len(o.data.vertices)*3, "f4"); o.data.vertices.foreach_get("co", v)
    m = np.array(o.matrix_world)
    return v.reshape(-1, 3)@m[:3, :3].T+m[:3, 3]


def animate(s, mo, parts):
    """Bake the rear-gear hand retraction and deployment (pose motion.json) onto the gear-down objects.
    The retracted frame must reproduce the stowed pose and the first and last frames the gear-down pose."""
    f0, f1 = mo["frames"]
    s.frame_start, s.frame_end, s.render.fps = f0, f1, mo["fps"]
    objs = {}
    for name, row in mo["parts"].items():
        o = s.objects[f"{name} | down"]
        o.rotation_mode = "QUATERNION"
        for f in range(f0, f1+1):
            m = hinge_matrix(row["point"], row["axis"], track_deg(row["track"], f))
            o.location, o.rotation_quaternion = m.to_translation(), m.to_quaternion()
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_quaternion", frame=f)
        objs[name] = o
    err = {}
    for f, key in ((f0, "down"), (mo["retracted_at"], "stowed"), (f1, "down")):
        s.frame_set(f)
        for name, o in objs.items():
            v, _ = load(parts[name][key])
            err[(f, name)] = float(abs(world(o)-v).max())
    worst = max(err.items(), key=lambda t: t[1])
    if worst[1] > 2e-3:
        raise ValueError(("animated pose differs from the posed NPZ", worst))
    s.frame_set(f0)
    print("ANIMATION rear gear", len(objs), "parts, frames", f0, f1, "| retracted frame", mo["retracted_at"],
          "matches stowed; ends match gear down; max error %.1e mm" % worst[1], flush=True)


def click_frames(s, C, states, out, names, parts, pose):
    """N3: BR/BL beam + rotors moving between the level click (gear-down pose) and the take-off click about the
    pitch axis (with the deposited play shift interpolated), rendered at the body gear and on the stand.
    The end frame must reproduce the posed take-off NPZ."""
    st = read(pose/"n3-state.json")
    (p0, d0), (p1, d1) = st["table"], st["takeoff"]
    O = Vector(st["axis_point"])
    objs = [s.objects[f"{n} | down"] for n in names]
    def m_at(t):
        phi, du, dw = p0+(p1-p0)*t, d0[0]+(d1[0]-d0[0])*t, d0[1]+(d1[1]-d0[1])*t
        # relative to the gear-down pose: undo (rot p0 + d0), apply (rot phi + d); +phi about -y. The y mirror commutes
        # with a rotation about a y-parallel line and keeps (du, 0, dw), so port and starboard share the matrix.
        ax = Vector((0., -1., 0.))
        R0 = Matrix.Translation(O) @ Matrix.Rotation(np.deg2rad(p0), 4, ax) @ Matrix.Translation(-O)
        R1 = Matrix.Translation(O) @ Matrix.Rotation(np.deg2rad(phi), 4, ax) @ Matrix.Translation(-O)
        T0 = Matrix.Translation(Vector((d0[0], 0., d0[1]))); T1 = Matrix.Translation(Vector((du, 0., dw)))
        return T1 @ R1 @ R0.inverted() @ T0.inverted()
    def place(t):
        for o in objs:
            o.matrix_world = m_at(t)
    place(1.)
    bpy.context.view_layer.update()
    err = max(float(abs(world(o)-load(parts[o.name.split(" | ")[0]]["takeoff"])[0]).max()) for o in objs)
    if err > 2e-3:
        raise ValueError(("click end pose differs from the take-off NPZ", err))
    print("CLICK frames: BR/BL level %.2f -> take-off %.2f deg; end frame matches the take-off NPZ, max error %.1e mm" % (p0, p1, err), flush=True)
    for k, coll in C.items():
        coll.hide_render = k != "Cameras" and k not in states["takeoff-nostand"][:2]
    sh = s.display.shading
    sh.color_type = "MATERIAL"; sh.studio_light = "paint.sl"; s.view_settings.exposure = 0.
    s.camera = s.objects["gear-body"]
    s.render.resolution_x, s.render.resolution_y = 1000, 625
    d = out/"click-frames"; d.mkdir()
    seq = [0.]*6+[ease(i/18) for i in range(1, 19)]+[1.]*8+[ease(1-i/18) for i in range(1, 19)]+[0.]*2
    for i, t in enumerate(seq):
        place(t)
        s.render.filepath = str(d/f"{i:04d}.png")
        bpy.ops.render.render(write_still=True)
    place(0.)
    for o in objs:
        o.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()


def main(pose, stand_dir, out):
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    mats = {i: material(n, linear(h)) for i, (n, h) in AMS.items()}
    parts = read(pose/"parts.json")
    stance = read(pose/"stance.json")
    seat = read(stand_dir/"stand.json")

    C = {k: collection(k) for k in ("Airframe", "Gear down | table and liftoff", "Gear stowed | stand",
                                     "Table | resting plane", "Stand | display seat", "Cameras")}
    # N3: BR/BL beams + rotors clicked to take-off (pose "takeoff" set); shown instead of their level twins.
    takeoff = sorted(n for n, r in parts["parts"].items() if "takeoff" in r)
    if takeoff:
        C["Gear take-off | BR/BL"] = collection("Gear take-off | BR/BL")
    checks = []
    for name, row in parts["air"].items():
        v, f = load(row["air"])
        checks.append((obj(C["Airframe"], name, v, f, mats[row["slot"]]), v, f))
    for name, row in parts["parts"].items():
        for p, key in (("down", "Gear down | table and liftoff"), ("stowed", "Gear stowed | stand"), ("takeoff", "Gear take-off | BR/BL")):
            if p not in row:
                continue
            v, f = load(row[p])
            checks.append((obj(C[key], f"{name} | {p}", v, f, mats[row["slot"]]), v, f))
    sv, sf = load(read(stand_dir/"stand.json")["mesh"][0])
    inv = np.linalg.inv(np.array(seat["display"]))
    stand = obj(C["Stand | display seat"], "Stand", sv, sf, mats[1], inv)

    # Table: a 320 x 260 mm plate on the resting plane under the aircraft.
    n = np.array(stance["resting_normal"]); p0 = np.array(stance["resting_point"])
    e1 = np.cross([0, 1, 0], n); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    c0 = p0+((np.array([100., 0, p0[2]])-p0)@e1)*e1+((np.array([0, 0., 0])-p0)@e2)*e2
    corners = np.array([c0+a*160*e1+b*130*e2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    obj(C["Table | resting plane"], "Table", corners, np.array([[0, 1, 2], [0, 2, 3]]),
        material("Table", (.62, .62, .6, 1.)))

    bpy.context.view_layer.update()
    for o, v, f in checks:
        mv = np.empty(len(o.data.vertices)*3, "f4"); o.data.vertices.foreach_get("co", mv)
        if len(o.data.polygons) != len(f) or abs(mv.reshape(-1, 3)-v).max() > 1e-4:
            raise ValueError(("changed mesh", o.name))
    print("SCENE objects", len(checks)+2, "mesh checks", len(checks), flush=True)

    t = p0[2]
    g = {k: np.mean([np.array(o.matrix_world.translation)+np.mean([v.co for v in o.data.vertices], 0)
                     for o, _, _ in checks if o.name.startswith(k) and o.name.endswith("| down")], 0)
         for k in ("N1", "BL2", "WL1")}
    cam = C["Cameras"]
    shots = {  # name: (camera, state)
        "side": (camera(cam, "side", (100, -400, 22), (100, 0, 22), 215), "table"),
        "plan": (camera(cam, "plan", (100, 0, 400), (100, 0, 17), 235, res=(1600, 1600)), "table"),
        "front": (camera(cam, "front", (-400, 0, 20), (100, 0, 20), 232), "table"),
        "rear": (camera(cam, "rear", (600, 0, 24), (100, 0, 24), 232), "table"),
        "belly-down": (camera(cam, "belly", (100, 0, -400), (100, 0, 17), 235, res=(1600, 1600)), "liftoff-nostand"),
        "belly-stowed": (s.objects["belly"], "stowed-nostand"),
        "q34-low": (camera(cam, "q34-low", (-120, -150, t+14), (100, 0, t+12), lens=45), "table"),
        "cockpit": (camera(cam, "cockpit", (-28, -34, 24), (14, 0, 19), lens=85), "table"),
        "engine": (camera(cam, "engine", (-20, -85, 8), (72, -42, 11), lens=48), "table"),
        "wingroot": (camera(cam, "wingroot", (55, -75, 32), (92, -14, 14), lens=60), "table"),
        "tail": (camera(cam, "tail", (245, -95, 62), (185, 0, 40), lens=60), "table"),
        "gear-nose": (camera(cam, "gear-nose", tuple(g["N1"]+(-26, -30, -1)), tuple(g["N1"]+(0, 0, 3)), lens=70), "table"),
        "gear-body": (camera(cam, "gear-body", tuple(g["BL2"]+(-26, -36, -2)), tuple(g["BL2"]+(0, 0, 2)), lens=70), "table"),
        "gear-wing": (camera(cam, "gear-wing", tuple(g["WL1"]+(-24, -34, -2)), tuple(g["WL1"]+(0, 0, 2)), lens=70), "table"),
        "stand": (camera(cam, "stand", (-165, -285, 118), (95, 0, 37), lens=85, frame=inv), "stand"),
        "stand-side": (camera(cam, "stand-side", (100, -420, 45), (100, 0, 45), 250, frame=inv), "stand"),
        "liftoff": (camera(cam, "liftoff", (-150, -240, 20), (95, 0, 40), lens=70, frame=inv), "liftoff"),
        # N3 wing views (matched before/after: the same cameras render the published pose)
        "wingtip": (camera(cam, "wingtip", (150, -190, 30), (120, -88, 22), lens=60), "table"),
        "wing-le": (camera(cam, "wing-le", (40, -95, 26), (110, -60, 20), lens=50), "table"),
        "wing-te": (camera(cam, "wing-te", (190, -95, 30), (115, -55, 20), lens=50), "table"),
        # N4 cockpit views (matched before/after: rendered for the published and the N4 pose with this script)
        "cockpit-front": (camera(cam, "cockpit-front", (-300, 0, 18), (0, 0, 18), 36), "table"),
        "cockpit-side": (camera(cam, "cockpit-side", (12, -300, 19), (12, 0, 19), 30), "table"),
    }
    if takeoff:   # N3: BR/BL clicked to take-off on the stand (extra labelled view) and at the body gear
        shots["liftoff-takeoff"] = (s.objects["liftoff"], "liftoff-takeoff")
        shots["gear-body-takeoff"] = (s.objects["gear-body"], "takeoff-nostand")
    states = {"table": ("Airframe", "Gear down | table and liftoff", "Table | resting plane"),
              "stand": ("Airframe", "Gear stowed | stand", "Stand | display seat"),
              "liftoff": ("Airframe", "Gear down | table and liftoff", "Stand | display seat"),
              "liftoff-nostand": ("Airframe", "Gear down | table and liftoff"),
              "stowed-nostand": ("Airframe", "Gear stowed | stand"),
              "liftoff-takeoff": ("Airframe", "Gear down | table and liftoff", "Stand | display seat", "Gear take-off | BR/BL"),
              "takeoff-nostand": ("Airframe", "Gear down | table and liftoff", "Gear take-off | BR/BL")}
    level_twins = [s.objects[f"{n} | down"] for n in takeoff]

    s.render.engine = "BLENDER_WORKBENCH"
    s.display.render_aa = "16"
    s.world = bpy.data.worlds.new("World"); s.world.color = (.93, .93, .93)
    sh = s.display.shading
    sh.light = "STUDIO"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
    views = out/"views"; views.mkdir()
    for name, (c, state) in shots.items():
        for k, coll in C.items():
            coll.hide_render = k != "Cameras" and k not in states[state]
        for o in level_twins:
            o.hide_render = "Gear take-off | BR/BL" in states[state]
        s.camera = c
        s.render.resolution_x, s.render.resolution_y = c["res"]
        for mode in ("ams", "grey"):
            sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"
            sh.single_color = (.5, .5, .5)
            sh.studio_light = "paint.sl" if mode == "ams" else "rim.sl"
            s.view_settings.exposure = 0. if mode == "ams" else .65
            s.render.filepath = str(views/f"{name}-{mode}.png")
            bpy.ops.render.render(write_still=True)
    for o in level_twins:
        o.hide_render = False
    if takeoff:
        click_frames(s, C, states, out, takeoff, parts["parts"], pose)
    # Rear gear folded and unfolded by hand on the stand (pose motion.json, gated in c3_gear_pose).
    animate(s, read(pose/"motion.json"), parts["parts"])
    for k, coll in C.items():
        coll.hide_render = k != "Cameras" and k not in states["liftoff"]
    sh.color_type = "MATERIAL"; sh.studio_light = "paint.sl"; s.view_settings.exposure = 0.
    gear_cam = camera(cam, "stand-gear", (30, -150, 34), (100, 0, 30), lens=60, frame=inv)
    s.camera = gear_cam
    s.render.resolution_x, s.render.resolution_y = gear_cam["res"]
    for name, f in (("stand-folding-body", 45), ("stand-folding-wing", 130)):
        s.frame_set(f)
        s.render.filepath = str(views/f"{name}-ams.png")
        bpy.ops.render.render(write_still=True)
    frames = out/"motion-frames"; frames.mkdir()
    s.render.resolution_x, s.render.resolution_y = 800, 500
    for f in range(s.frame_start, s.frame_end+1, 4):
        s.frame_set(f)
        s.render.filepath = str(frames/f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    s.frame_set(s.frame_start)
    for k, coll in C.items():
        coll.hide_render = False
        coll.hide_viewport = k in ("Gear stowed | stand", "Table | resting plane")
    s.camera = shots["stand"][0]
    note = bpy.data.texts.new("READ FIRST")
    note.write("MERIDIAN 380 (A380-861 shape), 200 mm, SG01 gear. Shown on the stand with the gear down.\n"
               + ("N3: the body bogies (BR/BL) click between level and +13.5 deg take-off; show 'Gear take-off | BR/BL' and hide their\n"
                  "'| down' twins for the take-off display. The wing bogies are fixed level.\n" if takeoff else
                  "The body (BR/BL) and wing (WR/WL) bogies are fixed level.\n") +
               "Press Space to play: the rear (body and wing) gear folds and unfolds by hand on the stand (frames 1-379).\n"
               "Show 'Gear stowed | stand' (hide 'Gear down') for the stowed display; show 'Table' for the table stance.\n"
               "Inspection scene only; print from AirbusA380-P2S.3mf and AirbusA380-gear-P2S.3mf.")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"AirbusA380.blend"), compress=True)
    print("SCENE saved", out/"AirbusA380.blend", flush=True)


if __name__ == "__main__":
    main(*(Path(a).resolve() for a in sys.argv[sys.argv.index("--")+1:]))
