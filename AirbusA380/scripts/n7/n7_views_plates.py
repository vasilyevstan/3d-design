"""N7 R7 views: P4 / P5 plate previews in AMS colours (STLs listed in plates.json, coloured by filament slot).
usage: Blender -b --factory-startup --python-exit-code 1 -P n7_views_plates.py -- PLATES_DIR VIEWS_DIR
Workbench, studio light, shadows OFF. Bed 256 x 256 drawn as a light plate at z = 0 (P2S). Nothing is saved."""
import sys, json, math, struct
from pathlib import Path
import numpy as np, bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--")+1:]
PL, OUT = Path(a[0]), Path(a[1]); OUT.mkdir(parents=True, exist_ok=True)
SLOT = {1: ("AMS 1 warm white", (0.896, 0.88, 0.815, 1)), 2: ("AMS 2 charcoal", (0.04, 0.045, 0.054, 1)),
        3: ("AMS 3 alloy", (0.397, 0.418, 0.445, 1)), 4: ("AMS 4 red", (0.624, 0.019, 0.044, 1))}


def read_stl(p):
    b = p.read_bytes()
    n = struct.unpack("<I", b[80:84])[0]
    if 84+50*n == len(b):
        d = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
        tri = d["v"].astype(float)
    else:
        vs = [list(map(float, l.split()[1:4])) for l in b.decode().splitlines() if l.strip().startswith("vertex")]
        tri = np.array(vs).reshape(-1, 3, 3)
    v, inv = np.unique(tri.reshape(-1, 3).round(6), axis=0, return_inverse=True)
    return v, inv.reshape(-1, 3)


def mat(slot):
    n, c = SLOT[slot]; m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.diffuse_color = c; return m


summary = {}
for plate in ("p4-r1", "p5-r1"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    J = json.load(open(PL/plate/"plates.json"))
    lo, hi, objs = np.full(3, 1e9), np.full(3, -1e9), []
    for pj in J["plates"]:
        for o in pj["objects"]:
            p = Path(o["path"]); slot = o["filaments"][0]
            v, f = read_stl(p)
            me = bpy.data.meshes.new(p.stem); me.from_pydata(v.tolist(), [], f.tolist()); me.update(); me.materials.append(mat(slot))
            ob = bpy.data.objects.new(p.stem, me); sc.collection.objects.link(ob)
            lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0)); objs.append((p.name, slot, len(f)))
    bed = bpy.data.meshes.new("bed"); bed.from_pydata([(0, 0, -0.02), (256, 0, -0.02), (256, 256, -0.02), (0, 256, -0.02)], [], [(0, 1, 2, 3)])
    bm = bpy.data.materials.new("bed"); bm.diffuse_color = (0.30, 0.31, 0.33, 1); bed.materials.append(bm)
    sc.collection.objects.link(bpy.data.objects.new("bed", bed))
    c = (lo+hi)/2; span = float(max(hi[0]-lo[0], (hi[1]-lo[1])*1.6))*1.15
    sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.view_settings.view_transform = "Standard"
    sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = False
    if sc.world is None: sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.54, 0.54, 0.54)
    for view in ("top", "q34"):
        cd = bpy.data.cameras.new(view); cam = bpy.data.objects.new(view, cd); sc.collection.objects.link(cam); sc.camera = cam
        if view == "top":
            cd.type = "ORTHO"; cd.ortho_scale = span; cam.location = (c[0], c[1], 200); cam.rotation_euler = (0, 0, 0)
        else:
            cd.lens = 50; d = span*1.25
            loc = Vector((c[0], c[1], c[2])) + Vector((-0.35*d, -0.80*d, 0.50*d)); cam.location = loc
            cam.rotation_euler = (Vector(c.tolist())-loc).to_track_quat("-Z", "Y").to_euler()
            dg = bpy.context.evaluated_depsgraph_get()
            box = [lo[0]-6, lo[1]-6, 0, hi[0]+6, hi[1]+6, hi[2]+2]
            pts = [box[i] for xx in (0, 3) for yy in (1, 4) for zz in (2, 5) for i in (xx, yy, zz)]
            fl, _ = cam.camera_fit_coords(dg, pts); cam.location = fl
        cd.clip_end = 5000
        sc.render.filepath = str(OUT/("plate-%s-%s-ams.png" % (plate.split("-")[0].upper(), view)))
        bpy.ops.render.render(write_still=True)
    summary[plate] = dict(bbox_lo=lo.round(3).tolist(), bbox_hi=hi.round(3).tolist(), objects=objs)
    print("PLATE", plate, lo.round(2), hi.round(2), len(objs))
json.dump(summary, open(OUT/"plates-preview.json", "w"), indent=1)
