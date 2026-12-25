"""N12 G-START pixel clause (lead R4, chal C04): zero starter-white pixels at engine-ams, unlit material-ID, in memory only.
Opens the N11 blend read-only, scene 'Table (level set)', engine camera (n9_views_table.py definition, K x kit-11) plus its
Y-mirror for the starboard pair (disclosed). Each GP7270-*-1 (white) object is split into loose parts in memory; the detached
starter (part with extent <= 2.7 axial, <= 1.5 radial) becomes its own object. Workbench FLAT, OBJECT colour, AA off, no
cavity/shadow/outline: every pixel is an exact material-ID. Colours: white parts (1,1,1)->ID W, charcoal ID C, alloy ID A,
starter ID SW (if white) or SC (if charcoal), red/other ID O, background ID BG.
usage: Blender -b BLEND -P g_start_render.py -- OUT_DIR VARIANT   (VARIANT: n11 | cand | revert-InL | trim)
"""
import sys, bpy, bmesh, json
import numpy as np
from pathlib import Path
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(a[0]); OUT.mkdir(parents=True, exist_ok=True); VAR = a[1]
s = bpy.data.scenes["Table"]
K = 1.45460; k = lambda p: tuple(K * x for x in p)
ID = dict(W=(1, 1, 1), C=(0, 0, 1), A=(0, 1, 0), SW=(1, 0, 0), SC=(1, 0, 1), O=(1, 1, 0), BG=(0, 0, 0))
objs = [o for o in s.objects if o.type == "MESH" and o.visible_get(view_layer=s.view_layers[0])]
eng1 = [o for o in objs if o.name.startswith("GP7270-") and o.name.split(" [")[0].endswith("-1")]
assert len(eng1) == 4, [o.name for o in eng1]
rec = {}
starters = {}
for o in eng1:
    me = o.data.copy(); o.data = me
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    # loose parts
    seen = set(); parts = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        parts.append(comp)
    P = np.array([v.co[:] for v in bm.verts])
    cand = []
    for comp in parts:
        q = P[comp]; ext = q.max(0) - q.min(0)
        if ext[0] <= 2.7 and ext[1] <= 1.5 and ext[2] <= 1.5: cand.append((comp, ext))
    assert len(cand) == 1, (o.name, len(parts), [c[1] for c in cand])
    sv = set(cand[0][0])
    bm2 = bm.copy()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index in sv], context="VERTS"); bm.to_mesh(me); bm.free()
    bm2.verts.ensure_lookup_table()
    bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if v.index not in sv], context="VERTS")
    m2 = bpy.data.meshes.new(o.name + "-starter"); bm2.to_mesh(m2); bm2.free()
    so = bpy.data.objects.new(o.name.split(" [")[0] + "-starter", m2); so.matrix_world = o.matrix_world.copy()
    for c in o.users_collection: c.objects.link(so)
    nm = o.name.split(" [")[0].split("-")[1]
    starters[nm] = so
    w = so.matrix_world; Q = np.array([(w @ v.co)[:] for v in m2.vertices])
    rec[nm] = dict(parts=len(parts), starter_verts=len(sv), world_min=Q.min(0).round(4).tolist(), world_max=Q.max(0).round(4).tolist())


def cid(o):
    n = o.name
    if n.endswith("-starter"): return None
    base = n.split(" [")[0]
    if base.startswith("GP7270-"): return {"1": "W", "2": "C", "3": "A"}[base.split("-")[-1]]
    mats = [sl.material.name.lower() for sl in o.material_slots if sl.material]
    t = " ".join(mats) + " " + n.lower()
    if "charcoal" in t or "black" in t or "tyre" in t: return "C"
    if "alloy" in t or "grey" in t or "silver" in t: return "A"
    if "white" in t: return "W"
    return "O"


for o in objs:
    c = cid(o)
    if c: o.color = (*ID[c], 1)
for nm, so in starters.items():
    if VAR == "trim": so.hide_render = True; continue
    white = VAR == "n11" or (VAR.startswith("revert-") and VAR.split("-")[1] == nm)
    so.color = (*(ID["SW"] if white else ID["SC"]), 1)
s.render.engine = "BLENDER_WORKBENCH"; s.display.render_aa = "OFF"
sh = s.display.shading; sh.light = "FLAT"; sh.color_type = "OBJECT"; sh.show_cavity = False; sh.show_shadows = False
sh.show_object_outline = False; sh.show_specular_highlight = False; sh.show_xray = False
s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.view_settings.exposure = 0; s.view_settings.gamma = 1
w = bpy.data.worlds.new("gsw"); w.color = (0, 0, 0); s.world = w
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1600, 1000, 100
s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGB"; s.render.dither_intensity = 0
s.render.film_transparent = False


def cam(name, loc, tgt, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); s.collection.objects.link(c)
    c.data.clip_start, c.data.clip_end = .5, 8000; c.location = loc; c.data.lens = lens
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return c


cams = {"engine-ams": cam("engine", k((-20, -85, 8)), k((72, -42, 11)), 48),
        "engine-ams-stbd-mirror": cam("engine-m", k((-20, 85, 8)), k((72, 42, 11)), 48)}
s.view_layers[0].update()
res = {}
for cn, c in cams.items():
    s.camera = c; f = OUT / ("%s-%s.png" % (cn, VAR)); s.render.filepath = str(f)
    bpy.ops.render.render(write_still=True, scene=s.name)
    im = bpy.data.images.load(str(f)); px = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[..., :3]
    q = np.round(px).astype(int); exact = float((np.abs(px - q) < 1e-3).all(-1).mean())
    cnt = {key: int((q == np.array(v)).all(-1).sum()) for key, v in ID.items()}
    # per-starter: project each starter's world verts to find its pixel box (register which starter owns which pixels)
    from bpy_extras.object_utils import world_to_camera_view
    per = {}
    for nm, so in starters.items():
        Q = [world_to_camera_view(s, c, so.matrix_world @ v.co) for v in so.data.vertices]
        xs = [p.x * im.size[0] for p in Q]; ys = [p.y * im.size[1] for p in Q]
        x0, x1, y0, y1 = int(max(0, min(xs) - 2)), int(min(im.size[0], max(xs) + 3)), int(max(0, min(ys) - 2)), int(min(im.size[1], max(ys) + 3))
        box = q[y0:y1, x0:x1]
        per[nm] = dict(box=[x0, x1, y0, y1], in_frame=bool(min(p.z for p in Q) > 0 and x1 > x0 and y1 > y0),
                       starter_white=int((box == np.array(ID["SW"])).all(-1).sum()), starter_charcoal=int((box == np.array(ID["SC"])).all(-1).sum()))
    res[cn] = dict(file=str(f), exact_id_fraction=exact, counts=cnt, per_starter=per)
    print("RENDER %s %s: starter-white px %d, starter-charcoal px %d, exact-ID %.5f; per starter %s" % (VAR, cn, cnt["SW"], cnt["SC"], exact,
          {n: (p["starter_white"], p["starter_charcoal"], p["in_frame"]) for n, p in per.items()}))
tot_w = sum(r["counts"]["SW"] for r in res.values())
vis = {n: sum(r["per_starter"][n]["starter_white"] + r["per_starter"][n]["starter_charcoal"] for r in res.values()) for n in starters}
print("GATE G-START-PIX %s: starter-white px total %d (engine-ams %d, stbd-mirror %d); starter visible px per engine %s -> %s" % (
    VAR, tot_w, res["engine-ams"]["counts"]["SW"], res["engine-ams-stbd-mirror"]["counts"]["SW"], vis, "PASS" if tot_w == 0 else "FAIL"))
json.dump(dict(variant=VAR, split=rec, renders=res, starter_white_total=tot_w), open(OUT / ("gstart-pix-%s.json" % VAR), "w"), indent=1)
