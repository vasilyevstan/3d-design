"""N15 Amendment 19 (A19.3 'Kit and evidence'): close-{W,B}-{side,oblique}-n15 renders at the SAME present-cams.json cameras,
for the c994 gear and the A19 (run_v01) gear, on the published AirbusA380.blend (opened read-only, never saved).
Look = present_a380.py (Workbench, aa 16, world .93, STUDIO paint.sl, MATERIAL, cavity BOTH, shadows OFF, AgX); plate hidden,
N12 gear hidden (the N15 close-up state of present_a380.py). Cameras: present-cams.json stores an identity matrix for the
close-* cameras (present_a380.py recorded co.matrix_world before the depsgraph applied loc/rot), so the cameras are rebuilt
with present_a380.py's own construction (union bbox of the N12 and c994 port unit, Table scene; side ortho ext*1.25 from
-Y 300k; oblique lens 70 at k*(-24,-34,-2)); ortho/lens/res/shift are checked against the json and the c994 render must
equal gear/run6/present/close-*-n15.png (CAM-MATCH in fig_v01.py).
usage: Blender -b AirbusA380.blend --python-exit-code 1 -P present_a19.py -- OUT CAMS_JSON GEAR_C994 GEAR_A19
Writes OUT/close-<u>-<view>-{c994,n15}.png and OUT/present-a19-cams.json (the camera records used)."""
import bpy, sys, os, json, math
from mathutils import Matrix, Vector

A_ = sys.argv[sys.argv.index("--") + 1:]
OUT, CAMJ, G994, GA19 = A_[0], A_[1], A_[2], A_[3]
os.makedirs(OUT, exist_ok=True)
CJ = json.load(open(CAMJ))["cameras"]
GEARP = ("-bogie-", "-leg-", "N-leg", "N-wheel")
S = bpy.data.scenes["Table"]


def is_gear(o): return o.type == "MESH" and any(k in o.name for k in GEARP)


M = next(o for o in S.objects if o.name.startswith("fore-white")).matrix_world.copy()
MATS = {}
for o in bpy.data.objects:
    if o.type == "MESH" and o.active_material is not None:
        MATS.setdefault(o.name.split(" [")[0].split("-")[-1], o.active_material)
for o in S.objects:
    if is_gear(o): o.hide_render = True
S.render.engine = "BLENDER_WORKBENCH"; S.display.render_aa = "16"
w = bpy.data.worlds.new("present world"); w.color = (.93, .93, .93); S.world = w
sh = S.display.shading; sh.light = "STUDIO"; sh.studio_light = "paint.sl"; sh.color_type = "MATERIAL"
sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
S.view_settings.view_transform = "AgX"; S.view_settings.look = "None"; S.view_settings.exposure = 0.0
S.render.resolution_percentage = 100; S.render.film_transparent = False


def import_gear(gdir, tag):
    out = []
    for f in sorted(os.listdir(os.path.join(gdir, "stl/body"))):
        nm, pose, col = f[:-4].split("__")
        if pose not in ("table", "fixed"): continue
        bpy.ops.wm.stl_import(filepath=os.path.join(gdir, "stl/body", f))
        o = bpy.context.selected_objects[0]
        for c in list(o.users_collection): c.objects.unlink(o)
        S.collection.objects.link(o)
        o.name = "%s-%s-%s" % (tag, nm, col); o.matrix_world = M
        mm = MATS.get(col) or MATS.get("white")
        if mm: o.data.materials.append(mm)
        o.hide_render = True
        out.append(o)
    return out


G = {"c994": import_gear(G994, "C994"), "n15": import_gear(GA19, "A19")}
USED = {}
K = 363.65 / 200.0
N12T = [o for o in S.objects if is_gear(o)]


def wbbox(objs):
    lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


for u in ("W", "B"):
    sel = lambda n: ("%sL-" % u) in n
    o12 = [o for o in N12T if sel(o.name.split(" [")[0])]
    o15 = [o for o in G["c994"] if sel(o.name[5:])]
    lo, hi = wbbox(o12 + o15); c = (lo + hi) / 2; ext = max(hi.x - lo.x, hi.z - lo.z)
    spec = {"side": dict(loc=c + Vector((0, -300 * K, 0)), tgt=c, ortho=ext * 1.25),
            "oblique": dict(loc=c + K * Vector((-24, -34, -2)), tgt=c + K * Vector((0, 0, 2)), lens=70)}
    for v in ("side", "oblique"):
        nm = "close-%s-%s" % (u, v); r = CJ[nm]; k_ = spec[v]
        cd = bpy.data.cameras.new("a19-" + nm); co = bpy.data.objects.new("a19-" + nm, cd); S.collection.objects.link(co)
        cd.clip_start, cd.clip_end = .5, 8000; cd.sensor_fit = "AUTO"
        co.location = k_["loc"]; q = (k_["tgt"] - k_["loc"]).to_track_quat("-Z", "Y"); co.rotation_euler = q.to_euler()
        if k_.get("ortho"):
            cd.type = "ORTHO"; cd.ortho_scale = k_["ortho"]
        else:
            cd.lens = k_["lens"]
        cd.shift_x, cd.shift_y = 0.0, 0.0
        chk = dict(type=cd.type == r["type"], ortho=(cd.type != "ORTHO") or abs(cd.ortho_scale - r["ortho"]) < 1e-4,
                   lens=(cd.type == "ORTHO") or abs(cd.lens - r["lens"]) < 1e-6, shift=list(r["shift"]) == [0.0, 0.0], res=list(r["res"]) == [1400, 1000])
        print("CAM", nm, "json-check", chk, "ortho %.6f (json %.6f)" % (cd.ortho_scale, r["ortho"]), "lens", cd.lens, flush=True)
        if not all(chk.values()): raise SystemExit("camera %s does not match present-cams.json: %s" % (nm, chk))
        S.camera = co; S.render.resolution_x, S.render.resolution_y = 1400, 1000
        for tag, objs in G.items():
            for t2, o2 in G.items():
                for o in o2: o.hide_render = (t2 != tag)
            S.render.filepath = os.path.join(OUT, "%s-%s.png" % (nm, tag))
            bpy.ops.render.render(write_still=True, scene=S.name)
            print("RENDER", nm, tag, S.render.filepath, flush=True)
        mw = Matrix.Translation(co.location) @ co.rotation_euler.to_matrix().to_4x4()
        USED[nm] = dict(type=cd.type, ortho=cd.ortho_scale, lens=cd.lens, shift=[0.0, 0.0], res=[1400, 1000], matrix=[list(x) for x in mw],
                        union_centre=list(c), ext=ext, n12_objs=len(o12), c994_objs=len(o15), source=CAMJ + " (type/ortho/lens/res/shift checked)")
json.dump(dict(blend=bpy.data.filepath, cams=CAMJ, gear_c994=G994, gear_a19=GA19, cameras=USED), open(os.path.join(OUT, "present-a19-cams.json"), "w"),
          indent=1, default=str)
print("PRESENT-A19 DONE", flush=True)
