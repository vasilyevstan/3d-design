# N14 copy of scripts/n12/gear/publish/render_views.py (camera refs read from the N12 folder)
"""N12 PUBLISH views (Blender -b --factory-startup AirbusA380.blend -P render_views.py -- OUT_DIR [name ...]); the N11 publish
render_views.py (git AirbusA380/scripts/n11/gear/publish) with the board inputs in OUT/n12/_src; the same file re-renders the N11 blend.
Renders the shipped blend (in memory, never saved) in the repo views look (scripts/n9/n9_views_table.py: Workbench, aa 16, world
.93 grey, studio light, cavity BOTH, shadows off, AgX; '<name>-ams.png' = MATERIAL colour, paint.sl, exposure 0; '<name>-grey.png' =
SINGLE .5 grey, rim.sl, exposure .65). Table-scene views use the repo camera definitions (n9_views_table.py / c3_gear_scene.py, kit-11
units) mapped to the N10 body frame (nose x 0, +X aft, port -Y, tyres on z 0) by A(p) = (k x, k y, k z + DZ), k = 363.65 / 200, with
the repo's 320 x 260 (x k) grey table plate (.62, .62, .6) under the tyres, hidden for belly-down like the repo and for the gear
close-ups (camera at tyre level; the repo gear views show no plate); gear close-ups are centred on the N10 gear (table pose). Stand-scene views (stand, liftoff: repo directions, distance x k, aimed at the aircraft centre;
stand-side = the owner side626 camera from the blend) show the stand pose (N12: the stand builder's settled S-AXIS pitch, bogies at the deposited hang). table-side = the owner
'table' camera; table-q34 = the owner q34low direction and lens on the table pose. Board inputs (gearside, gear626) go to OUT/n12/_src.
Writes OUT/render-cams.json (every camera, look, plate)."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector

A_ = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(A_[0]); OUT.mkdir(parents=True, exist_ok=True)
ONLY = set(A_[1:])
K = 363.65 / 200.0
DZ = 0.0
A = lambda p: Vector((K * p[0], K * p[1], K * p[2] + DZ))
SC = {n: bpy.data.scenes[n] for n in ("Stand", "Table")}


def bbox(scene, filt=lambda o: True):
    lo = Vector((1e9, 1e9, 1e9)); hi = -lo
    for o in scene.objects:
        if o.type != "MESH" or not filt(o):
            continue
        M = o.matrix_basis
        for c in o.bound_box:
            w = M @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


def centroid(scene, prefix, colour="charcoal"):
    lo, hi = bbox(scene, lambda o: o.name.startswith(prefix) and o.get("ams_colour") == colour)
    return (lo + hi) / 2


T = SC["Table"]; S = SC["Stand"]
air = lambda o: o.get("kit_group") != "stand"
slo, shi = bbox(S, air); sctr = (slo + shi) / 2
tlo, thi = bbox(T); tctr = (tlo + thi) / 2
T_air = Matrix(next(o for o in S.objects if o.name == "fore-white [Stand]").matrix_basis)
gN = centroid(T, "N-wheel"); gBL = centroid(T, "BL-bogie"); gWL = centroid(T, "WL-bogie")
CAMS = {}


def cam(name, scene, loc, tgt=None, ortho=None, lens=None, res=(1600, 1000), plate=True, rot=None, shift=(0, 0), out=None, note=""):
    CAMS[name] = dict(scene=scene, location=[round(x, 4) for x in loc], target=[round(x, 4) for x in tgt] if tgt is not None else None,
                      rotation_euler_deg=[round(x, 4) for x in rot] if rot else None, type="ORTHO" if ortho else "PERSP",
                      ortho_scale=round(ortho, 4) if ortho else None, lens=round(lens, 4) if lens else None, shift=list(shift),
                      res=list(res), table_plate=bool(plate and scene == "Table"), out=out or name, note=note)


# table pose (Table scene), repo camera definitions (kit-11 units) mapped to N10
R9 = "repo scripts/n9/n9_views_table.py (kit-11) mapped A(p)"
cam("side", "Table", A((100, -400, 22)), A((100, 0, 22)), ortho=215 * K, note=R9)
cam("plan", "Table", A((100, 0, 400)), A((100, 0, 17)), ortho=235 * K, res=(1600, 1600), note=R9)
cam("front", "Table", A((-400, 0, 20)), A((100, 0, 20)), ortho=232 * K, note=R9)
cam("rear", "Table", A((600, 0, 24)), A((100, 0, 24)), ortho=232 * K, note=R9)
cam("belly-down", "Table", A((100, 0, -400)), A((100, 0, 17)), ortho=235 * K, res=(1600, 1600), plate=False, note=R9 + "; plate hidden as the repo")
cam("q34-low", "Table", A((-120, -150, 14)), A((100, 0, 12)), lens=45, note=R9)
cam("cockpit", "Table", A((-28, -34, 24)), A((14, 0, 19)), lens=85, note=R9)
cam("cockpit-front", "Table", A((-300, 0, 18)), A((0, 0, 18)), ortho=36 * K, note=R9)
cam("cockpit-side", "Table", A((12, -300, 19)), A((12, 0, 19)), ortho=30 * K, note=R9)
cam("engine", "Table", A((-20, -85, 8)), A((72, -42, 11)), lens=48, note=R9)
cam("wingroot", "Table", A((55, -75, 32)), A((92, -14, 14)), lens=60, note=R9)
cam("wingtip", "Table", A((150, -190, 30)), A((120, -88, 22)), lens=60, note=R9)
cam("wing-le", "Table", A((40, -95, 26)), A((110, -60, 20)), lens=50, note=R9)
cam("wing-te", "Table", A((190, -95, 30)), A((115, -55, 20)), lens=50, note=R9)
cam("tail", "Table", A((245, -95, 62)), A((185, 0, 40)), lens=60, note=R9)
cam("tail-stbd", "Table", A((245, 95, 62)), A((185, 0, 40)), lens=60, note="N11 addendum M5: tail camera mirrored to +Y (starboard)")
G = "repo c3_gear_scene.py gear camera (offsets x k) centred on the N10 %s (table pose)"
cam("gear-nose", "Table", gN + K * Vector((-26, -30, -1)), gN + K * Vector((0, 0, 3)), lens=70, plate=False, note=G % "nose wheels")
cam("gear-body", "Table", gBL + K * Vector((-26, -36, -2)), gBL + K * Vector((0, 0, 2)), lens=70, plate=False, note=G % "BL bogie")
cam("gear-wing", "Table", gWL + K * Vector((-24, -34, -2)), gWL + K * Vector((0, 0, 2)), lens=70, plate=False, note=G % "WL bogie")
# stand pose (Stand scene)
D = lambda loc, tgt: (Vector(loc) - Vector(tgt)) * K
ac = T_air @ Vector((K * 95, 0, 31))
cam("stand", "Stand", ac + D((-165, -285, 118), (95, 0, 37)), ac, lens=85, note="repo c3_gear_scene.py stand direction, distance x k, at the aircraft centre")
cam("liftoff", "Stand", ac + D((-150, -240, 20), (95, 0, 40)), ac, lens=70, note="repo c3_gear_scene.py liftoff direction, distance x k, at the aircraft centre (stand pose)")
OC = {c.get("view"): c for c in bpy.data.objects if c.type == "CAMERA"}


def owner(name, scene, key, note):
    c = OC[key]; d = c.data
    cam(name, scene, c.location, None, ortho=d.ortho_scale if d.type == "ORTHO" else None, lens=d.lens if d.type != "ORTHO" else None,
        res=tuple(c["res"]), rot=[math.degrees(a) for a in c.rotation_euler], shift=(d.shift_x, d.shift_y), note=note)


owner("stand-side", "Stand", "side626", "owner camera side626 (626d075 stand-side scaled to length), from the blend")
owner("table-side", "Table", "table", "owner camera 'table' (pitch 0 side), from the blend")
q = OC["q34low"]; fwd = q.matrix_world.to_3x3() @ Vector((0, 0, -1))
dq = (q.location - sctr).length
cam("table-q34", "Table", tctr - fwd * dq * 1.12, tctr, lens=q.data.lens, note="owner q34low direction and lens, distance x 1.12 (fits the port wingtip), aimed at the table-pose aircraft centre")
owner("gearside", "Stand", "gearside", "owner camera gearside (main gear port side, ortho) - board input")
owner("gear626", "Stand", "gear626", "owner camera gear626 (626d075 liftoff zoom) - board input")
# N11/N12: the owner gear cameras were set on the N10 s2c stand (M world z 51.000, stand-heights-n10.json = the N11 publish copy); raise
# them by the stand-height change so the gear stays framed (the stand-side camera stays fixed in the world to show the height change).
HERE = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/scripts/n12/gear/publish")  # N12 camera refs (stand-heights-n10, pose.json)
MZ_REF = json.loads((HERE / "stand-heights-n10.json").read_text())["M_world"][2]
MZ = (T_air @ Vector(json.loads((HERE / "pose.json").read_text())["M_body"])).z
for b in ("gearside", "gear626"):
    CAMS[b]["out"] = "n12/_src/" + b
    CAMS[b]["location"][2] = round(CAMS[b]["location"][2] + MZ - MZ_REF, 4)
    CAMS[b]["note"] += "; raised by the stand-height change M world z %.3f - %.3f (N10 s2c) = %+.3f" % (MZ, MZ_REF, MZ - MZ_REF)

# in-memory table plate (repo c3_gear_scene.py: 320 x 260 kit-11 mm, (.62, .62, .6)), never saved
pm = bpy.data.meshes.new("views table plate")
cx, hx, hy = K * 100, K * 160, K * 130
pm.from_pydata([(cx - hx, -hy, -0.02), (cx + hx, -hy, -0.02), (cx + hx, hy, -0.02), (cx - hx, hy, -0.02)], [], [(0, 1, 2, 3)])
pmat = bpy.data.materials.new("views table plate"); pmat.diffuse_color = (.62, .62, .6, 1.); pm.materials.append(pmat)
plate = bpy.data.objects.new("views table plate", pm); T.collection.objects.link(plate)

for s in SC.values():
    s.render.engine = "BLENDER_WORKBENCH"; s.display.render_aa = "16"
    w = bpy.data.worlds.new("views world"); w.color = (.93, .93, .93); s.world = w
    sh = s.display.shading; sh.light = "STUDIO"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "None"; s.render.resolution_percentage = 100
    s.render.film_transparent = False

done = []
for name, c in CAMS.items():
    if ONLY and name not in ONLY:
        continue
    s = SC[c["scene"]]
    cd = bpy.data.cameras.new("views-" + name); co = bpy.data.objects.new("views-" + name, cd); s.collection.objects.link(co)
    cd.clip_start, cd.clip_end = .5, 8000; cd.sensor_fit = "AUTO"
    co.location = Vector(c["location"])
    if c["rotation_euler_deg"]:
        co.rotation_euler = [math.radians(a) for a in c["rotation_euler_deg"]]
    else:
        co.rotation_euler = (Vector(c["target"]) - Vector(c["location"])).to_track_quat("-Z", "Y").to_euler()
        c["rotation_euler_deg"] = [round(math.degrees(a), 4) for a in co.rotation_euler]
    if c["type"] == "ORTHO":
        cd.type = "ORTHO"; cd.ortho_scale = c["ortho_scale"]
    else:
        cd.lens = c["lens"]
    cd.shift_x, cd.shift_y = c["shift"]
    plate.hide_render = not c["table_plate"]
    s.camera = co; s.render.resolution_x, s.render.resolution_y = c["res"]
    (OUT / c["out"]).parent.mkdir(parents=True, exist_ok=True)
    sh = s.display.shading
    for mode in ("ams", "grey"):
        if c["out"].startswith("n12/_src/") and mode == "grey":
            continue
        sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"; sh.single_color = (.5, .5, .5)
        sh.studio_light = "paint.sl" if mode == "ams" else "rim.sl"; s.view_settings.exposure = 0. if mode == "ams" else .65
        s.render.filepath = str(OUT / ("%s-%s.png" % (c["out"], mode)))
        bpy.ops.render.render(write_still=True, scene=s.name)
        done.append(s.render.filepath)
        print("RENDER", name, mode, s.render.filepath, flush=True)
info = dict(blend=bpy.data.filepath, k=K, dz=DZ, stand_aircraft_bbox=[list(slo), list(shi)], table_bbox=[list(tlo), list(thi)],
            gear_centres=dict(N=list(gN), BL=list(gBL), WL=list(gWL)), table_plate=dict(size_mm=[2 * hx, 2 * hy], centre_x=cx, z=-0.02, colour=[.62, .62, .6]),
            look=dict(engine="BLENDER_WORKBENCH", render_aa="16", world=[.93, .93, .93], light="STUDIO", cavity="BOTH", shadows=False, view_transform="AgX",
                      ams=dict(color_type="MATERIAL", studio_light="paint.sl", exposure=0.0), grey=dict(color_type="SINGLE", single_color=[.5, .5, .5], studio_light="rim.sl", exposure=0.65)),
            cameras=CAMS, rendered=len(done))
(OUT / "render-cams.json").write_text(json.dumps(info, indent=1))
print("RENDERED", len(done), flush=True)
