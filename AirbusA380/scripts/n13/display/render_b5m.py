"""B5 masked z-fight flicker reader. Blender -b <blend> -P render_b5.py -- <outdir> <tag>
Owner camera (critic owner_n13_cam.json), Workbench SOLID material colour, shadows/cavity/AA off, clip_end 1000.
Renders at clip_start 1.0 and 1.2 mm; region masks = silhouette of each colour-patch object group rendered alone
(red fin, charcoal titles/windows, nacelle colour); counts differing pixels inside each mask."""
import bpy, sys, os, json, re
import numpy as np
from mathutils import Matrix
A = sys.argv[sys.argv.index("--") + 1:]; OUT, TAG = A[0], A[1]
C0, C1 = (float(A[2]), float(A[3])) if len(A) > 3 else (1.0, 1.2)
os.makedirs(OUT, exist_ok=True)
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "critic", "owner_n13_cam.json")))
sc = bpy.data.scenes["Stand"]
cd = bpy.data.cameras.new("owner"); cam = bpy.data.objects.new("owner", cd); sc.collection.objects.link(cam)
cam.matrix_world = Matrix(J["cam_world_matrix"]); cd.lens = J["lens_mm"]; cd.shift_x = J["shift_x"]; cd.shift_y = J["shift_y"]
sc.camera = cam; cd.clip_end = 1000.0
r = sc.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_x, r.resolution_y = J["W"], J["H"]; r.resolution_percentage = 100
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = False
sh.show_specular_highlight = False
sc.display.render_aa = "OFF"
sc.view_layers[0].update()


def visible(o):
    return o.type == "MESH" and o.visible_get(view_layer=sc.view_layers[0])


def rend(path):
    r.filepath = path; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path); a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4); bpy.data.images.remove(im)
    return a


vis = [o for o in sc.objects if visible(o)]
base = lambda o: re.sub(r" \[.*$", "", o.name)
REG = {"red-fin": lambda n: n == "aft-red",
       "charcoal-titles-windows": lambda n: n in ("fore-charcoal", "aft-charcoal"),
       "nacelle-colour": lambda n: n.startswith("GP7270-") and not n.endswith("-1")}
img = []
for k, cs in enumerate((C0, C1)):
    cd.clip_start = cs
    img.append(rend(os.path.join(OUT, "%s-%d-clip%g.png" % (TAG, k, cs)))[:, :, :3])
diff = np.abs(img[0] - img[1]).max(2) > 0.5 / 255
# masks: render each region's objects alone, flat single colour, on transparent film
sh.color_type = "SINGLE"; sh.single_color = (1, 1, 1); r.film_transparent = True; cd.clip_start = 1.0
res = dict(tag=TAG, file=bpy.data.filepath, frame_diff=int(diff.sum()), regions={})
hid = {o.name: o.hide_render for o in vis}
for rg, f in REG.items():
    sel = [o for o in vis if f(base(o))]
    for o in vis:
        o.hide_render = o not in sel
    m = rend(os.path.join(OUT, "%s-mask-%s.png" % (TAG, rg)))[:, :, 3] > 0.5
    res["regions"][rg] = dict(objects=[o.name for o in sel], mask_px=int(m.sum()), diff_px=int((diff & m).sum()))
for o in vis:
    o.hide_render = hid[o.name]
res["masked_diff_total"] = sum(v["diff_px"] for v in res["regions"].values())
np.save(os.path.join(OUT, "%s-diff.npy" % TAG), diff)
for rg in REG: np.save(os.path.join(OUT, "%s-mask-%s.npy" % (TAG, rg)), rend(os.path.join(OUT, "%s-maskx-%s.png" % (TAG, rg)))[:, :, 3] > 0.5) if False else None
json.dump(res, open(os.path.join(OUT, "%s-b5.json" % TAG), "w"), indent=1)
print("B5 %s: frame diff %d | %s | masked total %d" % (TAG, res["frame_diff"],
      "; ".join("%s mask %d diff %d" % (k, v["mask_px"], v["diff_px"]) for k, v in res["regions"].items()), res["masked_diff_total"]))
