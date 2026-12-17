"""c21 G2, open-window cabin (ruling-c21 item 2): first-hit ray classes in frozen owner-view crops (stride 3 px), and the
exterior silhouette with the cabin roster hidden vs shown (Workbench flat masks, same blend, XOR must be 0 px).
  blender -b <blend> --factory-startup --python c21g2.py -- <out.json> <roster.json> <state> [--masks <dir>] [--find]
state: asis (the blend as saved) | show (un-exclude the hidden interior and show only the roster's names) | hide (hide the
roster's names). Classes: tub = '* wheel tub', flange = '* arch flange', cabin = roster names, other, background."""
import bpy, sys, json, re
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare as C
a = sys.argv[sys.argv.index("--") + 1:]
OUT, ROSTER, STATE = Path(a[0]).resolve(), set(json.loads(Path(a[1]).read_text())), a[2]
MASKS = Path(a[a.index("--masks") + 1]) if "--masks" in a else None
CAMS = HERE.parent / "ref/cameras"
# Frozen before the c21 builds (on c20): owner-front34-high is the challenger's crop (35 x 67 = 2345 rays); owner-high-front
# is the 126 px box holding the most c20 tub/flange hits above z 14 (c21 work/g2/c20_find.json).
CROPS = {"owner-front34-high": (645, 844, 330, 435), "owner-high-front": (537, 663, 584, 710)}
EXC = re.compile(C.EXCLUDE_DEFAULT)


def save_png(arr, path):
    h, w = arr.shape[:2]; im = bpy.data.images.new("g2png", w, h, alpha=True)
    px = np.ones((h, w, 4), np.float32); px[..., :3] = arr[::-1] / 255.0; im.pixels.foreach_set(px.ravel())
    im.filepath_raw = str(path); im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)


def load_alpha(path):
    im = bpy.data.images.load(str(path)); w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
    bpy.data.images.remove(im); return px.reshape(h, w, 4)[::-1, :, 3] > 0.5


def filled(m):   # outline only: background reachable from the frame border is outside; window holes count as body
    out = np.zeros_like(m); out[0, :] = ~m[0, :]; out[-1, :] = ~m[-1, :]; out[:, 0] = ~m[:, 0]; out[:, -1] = ~m[:, -1]
    while True:
        g = out.copy(); g[1:] |= out[:-1]; g[:-1] |= out[1:]; g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]; g &= ~m
        if (g == out).all(): return ~out
        out = g


def set_state():
    vl = bpy.context.view_layer
    if STATE == "show":
        def walk(lc):
            if lc.collection.name.startswith("Interior"):
                lc.exclude = False; lc.hide_viewport = False; lc.collection.hide_render = False; lc.collection.hide_viewport = False
            for ch in lc.children: walk(ch)
        walk(vl.layer_collection)
        for o in bpy.data.objects:
            if any(c.name.startswith("Interior") for c in o.users_collection):
                o.hide_render = o.name not in ROSTER; o.hide_viewport = o.name not in ROSTER
    elif STATE == "hide":
        for n in ROSTER:
            o = bpy.data.objects.get(n)
            if o: o.hide_render = True; o.hide_viewport = True
    vl.update()


def body():
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get() and not o.hide_render and not EXC.search(o.name)]


def bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get(); V, F, owner = [], [], []
    for k, o in enumerate(objs):
        e = o.evaluated_get(dg); me = e.to_mesh(); me.transform(o.matrix_world); me.calc_loop_triangles(); n0 = len(V)
        V.extend(v.co.copy() for v in me.vertices)
        for t in me.loop_triangles: F.append([n0 + i for i in t.vertices]); owner.append(k)
        e.to_mesh_clear()
    return BVHTree.FromPolygons(V, F), owner


def cls(name):
    if name is None: return "background"
    if re.search(r"wheel tub", name): return "tub"
    if re.search(r"arch flange", name): return "flange"
    if name in ROSTER: return "cabin"
    return "other"


set_state()
objs = body(); T, owner = bvh(objs)
res = {"state": STATE, "visible_objects": len(objs), "roster_visible": sorted(o.name for o in objs if o.name in ROSTER), "crops": {}}
for cam_name, (u0, u1, v0, v1) in CROPS.items():
    cam = json.loads((CAMS / f"{cam_name}.json").read_text()); cnt = {}; names = {}
    img = np.zeros(((v1 - v0 + 2) // 3, (u1 - u0 + 2) // 3, 3), np.uint8)
    col = {"tub": (230, 120, 40), "flange": (240, 160, 60), "cabin": (60, 170, 170), "other": (120, 120, 120), "background": (225, 226, 222)}
    for j, v in enumerate(range(v0, v1, 3)):
        for i, u in enumerate(range(u0, u1, 3)):
            o_, d = C.cam_ray(cam, [u + .5, v + .5])
            hit = T.ray_cast(Vector(o_), Vector(d))
            nm = objs[owner[hit[2]]].name if hit[0] is not None else None
            c = cls(nm); cnt[c] = cnt.get(c, 0) + 1; img[j, i] = col[c]
            if c in ("tub", "flange"): names[nm] = names.get(nm, 0) + 1
    n = sum(cnt.values())
    res["crops"][cam_name] = {"box": [u0, u1, v0, v1], "rays": n, "counts": cnt, "tub_flange": cnt.get("tub", 0) + cnt.get("flange", 0),
                              "tub_flange_frac": (cnt.get("tub", 0) + cnt.get("flange", 0)) / n, "tub_flange_names": names}
    save_png(np.repeat(np.repeat(img, 3, 0), 3, 1), OUT.with_name(OUT.stem + f"_{cam_name}.png"))
    print(f"G2 {STATE} {cam_name}: rays {n} tub+flange {res['crops'][cam_name]['tub_flange']} "
          f"({100 * res['crops'][cam_name]['tub_flange_frac']:.1f} %) counts {cnt}")
if "--find" in a:   # where c20's tub/flange first hits are visible, whole frame at stride 3
    for cam_name in ("owner-high-front", "owner-front34-high"):
        cam = json.loads((CAMS / f"{cam_name}.json").read_text()); pts = []
        for v in range(0, cam["height"], 3):
            for u in range(0, cam["width"], 3):
                o_, d = C.cam_ray(cam, [u + .5, v + .5]); hit = T.ray_cast(Vector(o_), Vector(d))
                if hit[0] is not None and cls(objs[owner[hit[2]]].name) in ("tub", "flange") and hit[0].z > 14:
                    pts.append((u, v, objs[owner[hit[2]]].name))
        res.setdefault("find", {})[cam_name] = pts
        print("FIND", cam_name, len(pts), sorted({p[2] for p in pts}))
if MASKS is not None:   # flat Workbench silhouette, roster hidden vs shown, same blend
    MASKS.mkdir(parents=True, exist_ok=True); sc = bpy.context.scene; r = sc.render
    cam_obj = bpy.data.objects.new("g2 camera", bpy.data.cameras.new("g2 camera")); sc.collection.objects.link(cam_obj); sc.camera = cam_obj
    r.engine = "BLENDER_WORKBENCH"; shd = sc.display.shading; shd.light = "FLAT"; shd.color_type = "SINGLE"; shd.single_color = (1, 1, 1)
    shd.show_cavity = False; shd.show_shadows = False; shd.show_object_outline = False; sc.display.render_aa = "OFF"
    r.film_transparent = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.resolution_percentage = 100
    for o in sc.objects:
        if o.type == "MESH" and EXC.search(o.name): o.hide_render = True
    ro = [bpy.data.objects[n] for n in ROSTER if n in bpy.data.objects]
    res["xor"] = {}
    for cam_name in ("owner-front34-high", "owner-high-front", "owner-side", "photo-front", "photo-side"):
        cam = json.loads((CAMS / f"{cam_name}.json").read_text()); C._w_set_camera(bpy, cam_obj, cam); al = []
        for tag, hidden in (("hidden", True), ("shown", False)):
            for o in ro: o.hide_render = hidden
            r.filepath = str(MASKS / f"mask_{cam_name}_{tag}.png"); bpy.ops.render.render(write_still=True)
            al.append(load_alpha(r.filepath))
        x = int((filled(al[0]) ^ filled(al[1])).sum()); raw = int((al[0] ^ al[1]).sum()); res["xor"][cam_name] = {"outline": x, "raw_alpha": raw}
        print(f"G2 silhouette {cam_name}: roster hidden vs shown outline XOR {x} px (raw alpha incl. window holes {raw} px)")
OUT.write_text(json.dumps(res, indent=1))
