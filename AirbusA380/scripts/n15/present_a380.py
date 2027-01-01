"""N15 F14 step 5 presentation renders on the published AirbusA380.blend (opened read-only, never saved).
Locked airframe-only registration: every camera is fixed to the airframe (fore-white world matrix of its scene); only the gear
(and, for the image-only +3.10 alternative, the stand column / table plate) changes between the N12 and N15 images.
Look: Workbench, aa 16, world .93, STUDIO paint.sl, MATERIAL colour, cavity BOTH, **shadows OFF**, AgX (render_views_n14 'ams').

usage: Blender -b AirbusA380.blend --python-exit-code 1 -P present_a380.py -- OUT GEAR15 DROP15 [GEAR310 DROP310 COLUMN]
  GEARxx = mk_gear15.py output (stl/body/<name>__<table|hang|fixed>__<colour>.stl, N12 body frame, N12 table Z 0)
Renders (OUT/<name>.png) and OUT/present-cams.json:
  A6-stand-n15                 owner camera A6 (n14/critic/owner_n14_cam.json), Stand scene, N15 gear at the solved hang
  table-side-n15               owner camera 'table' (blend), Table scene, N15 gear table pose, plate at body Z -DROP15
  table-front-n15              ortho front (render_views_n14 'front'), same pose
  close-{N,W,B}-{side,oblique}-{n12,n15}   matched pairs: N12 = the blend's own gear, N15 = imported; same camera per pair
  A6-stand-alt310 / table-side-alt310      image-only +3.10 alternative (stand column +COLUMN, plate at -DROP310)"""
import bpy, sys, os, json, math
from mathutils import Matrix, Vector

A_ = sys.argv[sys.argv.index("--") + 1:]
OUT = A_[0]; os.makedirs(OUT, exist_ok=True)
GEAR15, DROP15 = A_[1], float(A_[2])
ALT = (A_[3], float(A_[4]), float(A_[5])) if len(A_) > 5 else None
CAMJ = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14/critic/owner_n14_cam.json"
J = json.load(open(CAMJ))
K = 363.65 / 200.0
GEARP = ("-bogie-", "-leg-", "N-leg", "N-wheel")
SC = {n: bpy.data.scenes[n] for n in ("Stand", "Table")}
CAMS = {}


def is_gear(o): return o.type == "MESH" and any(k in o.name for k in GEARP)


def fore(s): return next(o for o in s.objects if o.name.startswith("fore-white"))


M = {n: fore(s).matrix_world.copy() for n, s in SC.items()}
MATS = {}
for o in bpy.data.objects:
    if o.type == "MESH" and o.active_material is not None:
        MATS.setdefault(o.name.split(" [")[0].split("-")[-1], o.active_material)
N12G = {n: [o for o in s.objects if is_gear(o)] for n, s in SC.items()}
print("M fore-white", {n: [list(map(lambda x: round(x, 4), r)) for r in m] for n, m in M.items()}, flush=True)


def set_n12(scene, on):
    for o in N12G[scene]: o.hide_render = not on


IMP = {}


def import_gear(scene, gdir, poses, tag):
    key = (scene, gdir, poses)
    if key in IMP: return IMP[key]
    s = SC[scene]; out = []
    win_scene = bpy.context.window.scene if bpy.context.window else None
    for f in sorted(os.listdir(os.path.join(gdir, "stl/body"))):
        nm, pose, col = f[:-4].split("__")
        if pose not in poses: continue
        bpy.ops.wm.stl_import(filepath=os.path.join(gdir, "stl/body", f))
        o = bpy.context.selected_objects[0]
        for c in list(o.users_collection): c.objects.unlink(o)
        s.collection.objects.link(o)
        o.name = "%s-%s-%s" % (tag, nm, col); o.matrix_world = M[scene]
        mm = MATS.get(col) or MATS.get("white")
        if mm: o.data.materials.append(mm)
        out.append(o)
    IMP[key] = out
    return out


def show(objs, on):
    for o in objs: o.hide_render = not on


def wbbox(objs):
    lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


def body2world(scene, p): return M[scene] @ Vector(p)


# ---------------------------------------------------------------- look
for s in SC.values():
    s.render.engine = "BLENDER_WORKBENCH"; s.display.render_aa = "16"
    w = bpy.data.worlds.new("present world"); w.color = (.93, .93, .93); s.world = w
    sh = s.display.shading; sh.light = "STUDIO"; sh.studio_light = "paint.sl"; sh.color_type = "MATERIAL"
    sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "None"; s.view_settings.exposure = 0.0
    s.render.resolution_percentage = 100; s.render.film_transparent = False

# ---------------------------------------------------------------- table plate (body Z -drop, in the Table scene)
pm = bpy.data.meshes.new("present table plate")
pm.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)])
pmat = bpy.data.materials.new("present table plate"); pmat.diffuse_color = (.62, .62, .6, 1.); pm.materials.append(pmat)
plate = bpy.data.objects.new("present table plate", pm); SC["Table"].collection.objects.link(plate)


def set_plate(drop, on=True):
    # render_views_n14 plate (320 x 260 kit-11 x k, centre x k*100), its height at body Z -drop of the Table pose
    z = (M["Table"] @ Vector((100.0, 0.0, -drop))).z - 0.02
    cx, hx, hy = K * 100, K * 160, K * 130
    x0, x1, y0, y1 = cx - hx, cx + hx, -hy, hy
    for i, (x, y) in enumerate(((x0, y0), (x1, y0), (x1, y1), (x0, y1))): pm.vertices[i].co = (x, y, z)
    pm.update(); plate.hide_render = not on
    return z


# ---------------------------------------------------------------- cameras
OC = {c.get("view"): c for c in bpy.data.objects if c.type == "CAMERA"}


def mkcam(name, scene, **kw):
    s = SC[scene]
    cd = bpy.data.cameras.new("present-" + name); co = bpy.data.objects.new("present-" + name, cd); s.collection.objects.link(co)
    cd.clip_start, cd.clip_end = .5, 8000; cd.sensor_fit = "AUTO"
    if "matrix" in kw:
        co.matrix_world = Matrix(kw["matrix"])
    else:
        co.location = Vector(kw["loc"])
        if kw.get("rot"): co.rotation_euler = [math.radians(a) for a in kw["rot"]]
        else: co.rotation_euler = (Vector(kw["tgt"]) - Vector(kw["loc"])).to_track_quat("-Z", "Y").to_euler()
    if kw.get("ortho"): cd.type = "ORTHO"; cd.ortho_scale = kw["ortho"]
    else: cd.lens = kw["lens"]
    if "sensor" in kw: cd.sensor_width = kw["sensor"]
    cd.shift_x, cd.shift_y = kw.get("shift", (0, 0))
    CAMS[name] = dict(scene=scene, matrix=[list(r) for r in co.matrix_world], type=cd.type, lens=cd.lens, ortho=cd.ortho_scale,
                      shift=[cd.shift_x, cd.shift_y], res=list(kw["res"]), note=kw.get("note", ""))
    return co


def render(name, scene, co, res):
    s = SC[scene]; s.camera = co; s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True, scene=s.name)
    CAMS.setdefault(name, {})["file"] = s.render.filepath
    print("RENDER", name, s.render.filepath, flush=True)


A6 = mkcam("A6", "Stand", matrix=J["cam_world_matrix"], lens=J["lens_mm"], sensor=J["sensor_width"], shift=(J["shift_x"], J["shift_y"]),
           res=(J["W"], J["H"]), note="owner camera A6 = n14/critic/owner_n14_cam.json (airframe-locked world matrix, Stand scene)")
ot = OC["table"]; d = ot.data
TS = mkcam("table-side", "Table", loc=ot.location, rot=[math.degrees(a) for a in ot.rotation_euler],
           ortho=d.ortho_scale if d.type == "ORTHO" else None, lens=d.lens, shift=(d.shift_x, d.shift_y), res=tuple(ot["res"]),
           note="owner camera 'table' from the blend")
Av = lambda p: Vector((K * p[0], K * p[1], K * p[2]))
TF = mkcam("table-front", "Table", loc=Av((-400, 0, 20)), tgt=Av((100, 0, 20)), ortho=232 * K, res=(1600, 1000),
           note="render_views_n14 'front' (repo n9_views_table.py, kit-11 x k), ortho")

# ---------------------------------------------------------------- N15 renders
g15_hang = import_gear("Stand", GEAR15, ("hang", "fixed"), "N15")
g15_tab = import_gear("Table", GEAR15, ("table", "fixed"), "N15")
show(g15_tab, False)
set_n12("Stand", False); show(g15_hang, True)
render("A6-stand-n15", "Stand", A6, (J["W"], J["H"]))
set_n12("Table", False); show(g15_tab, True)
zt = set_plate(DROP15)
render("table-side-n15", "Table", TS, tuple(ot["res"]))
render("table-front-n15", "Table", TF, (1600, 1000))
# ---------------------------------------------------------------- matched N12 / N15 close-ups (Table scene, plate hidden: camera at tyre level)
plate.hide_render = True
port = {"N": lambda n: n.startswith("N"), "W": lambda n: "WL-" in n, "B": lambda n: "BL-" in n}
for u, sel in port.items():
    o12 = [o for o in N12G["Table"] if sel(o.name.split(" [")[0]) or (u == "N" and ("N-leg" in o.name or "N-wheel" in o.name))]
    o15 = [o for o in g15_tab if sel(o.name[4:])]
    lo, hi = wbbox(o12 + o15); c = (lo + hi) / 2; ext = max(hi.x - lo.x, hi.z - lo.z)
    cs = mkcam("close-%s-side" % u, "Table", loc=c + Vector((0, -300 * K, 0)), tgt=c, ortho=ext * 1.25, res=(1400, 1000),
               note="side-on ortho from port, centred on the union of the N12 and N15 %s gear (table pose)" % u)
    off = Vector((-26, -30, -1)) if u == "N" else Vector((-24, -34, -2))
    co_ = mkcam("close-%s-oblique" % u, "Table", loc=c + K * off, tgt=c + K * Vector((0, 0, 2)), lens=70, res=(1400, 1000),
                note="render_views_n14 gear camera offsets (x k) about the union centre")
    for tag, on12 in (("n12", True), ("n15", False)):
        set_n12("Table", on12); show(g15_tab, not on12)
        render("close-%s-side-%s" % (u, tag), "Table", cs, (1400, 1000))
        render("close-%s-oblique-%s" % (u, tag), "Table", co_, (1400, 1000))
# ---------------------------------------------------------------- +3.10 image-only alternative
if ALT:
    g310, drop310, col = ALT
    show(g15_hang, False); show(g15_tab, False); set_n12("Stand", False); set_n12("Table", False)
    ah = import_gear("Stand", g310, ("hang", "fixed"), "ALT")
    stand_objs = [o for o in SC["Stand"].objects if o.type == "MESH" and ("stand" in o.name.lower() or o.get("kit_group") == "stand")]
    up = Vector((0, 0, 1)) * (M["Stand"].to_3x3() @ Vector((0, 0, 1))).length
    saved = {o.name: o.location.copy() for o in stand_objs}
    for o in stand_objs: o.location = o.location - up * col  # airframe-locked: column +col raises the airframe = lowers the stand
    bpy.context.view_layer.update()
    render("A6-stand-alt310", "Stand", A6, (J["W"], J["H"]))
    for o in stand_objs: o.location = saved[o.name]
    at = import_gear("Table", g310, ("table", "fixed"), "ALT")
    set_plate(drop310)
    render("table-side-alt310", "Table", TS, tuple(ot["res"]))
    CAMS["alt310"] = dict(gear=g310, drop=drop310, column=col, stand_objects=[o.name for o in stand_objs])
json.dump(dict(blend=bpy.data.filepath, gear15=GEAR15, drop15=DROP15, plate_z15=zt, k=K, n12_gear_objects={k: len(v) for k, v in N12G.items()},
               look=dict(engine="BLENDER_WORKBENCH", aa="16", world=[.93] * 3, light="STUDIO paint.sl", color="MATERIAL", cavity="BOTH",
                         shadows=False, view="AgX"), cameras=CAMS), open(os.path.join(OUT, "present-cams.json"), "w"), indent=1, default=str)
print("PRESENT DONE", len([c for c in CAMS.values() if "file" in c]), flush=True)
