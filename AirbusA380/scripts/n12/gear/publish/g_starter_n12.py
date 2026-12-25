"""N12 A2.4.3 starter pixel check (chal C02/C04 method of n12/air/p3/g_start_render.py, on the chain's blends; read-only, in memory):
  Blender -b BLEND --factory-startup -P g_starter_n12.py -- RENDER_CAMS_JSON OUT_DIR TAG OUT_JSON
Scene 'Table'. Every GP7270-<E>-<n> object (n 1 white, 2 charcoal, 3 alloy) is split into loose parts; the starter of each engine is
the one part with sorted world extents <= 2.7 / 1.5 / 1.5 (exactly one per engine over its three objects, else stop). It becomes its own
object coloured by its HOST object's assigned colour (ams_colour and material): ID SW if white, SC if charcoal, SX otherwise.
Every other object gets its own assigned-colour ID (W / C / A / O). Workbench FLAT, OBJECT colour, AA off, no cavity / shadow /
outline / specular, Standard view transform, black world: every pixel is an exact ID. Cameras: the chain's 'engine' camera exactly
as views/render-cams.json (= views/engine-ams.png) and its Y-mirror (starboard pair). Per starter: projected pixel box, SW / SC / SX
pixels in it. Also returns the engine-ams pixel box of the InL nacelle (crop box of the lit N11-vs-N12 board)."""
import sys, bpy, bmesh, json, math
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

a = sys.argv[sys.argv.index("--") + 1:]
CJ, OUT, TAG, OJ = a[0], Path(a[1]), a[2], a[3]
OUT.mkdir(parents=True, exist_ok=True)
s = bpy.data.scenes["Table"]
ID = dict(W=(1, 1, 1), C=(0, 0, 1), A=(0, 1, 0), SW=(1, 0, 0), SC=(1, 0, 1), SX=(0, 1, 1), O=(1, 1, 0), BG=(0, 0, 0))
ENG = ("InL", "InR", "OutL", "OutR")
vl = s.view_layers[0]
objs = [o for o in s.objects if o.type == "MESH" and o.visible_get(view_layer=vl)]
base = lambda o: o.name.split(" [")[0]


def colour_of(o):
    c = o.get("ams_colour")
    mats = [sl.material.name for sl in o.material_slots if sl.material]
    if c is None:
        t = (" ".join(mats) + " " + o.name).lower()
        c = "charcoal" if "charcoal" in t else "alloy" if "alloy" in t else "white" if "white" in t else "other"
    return str(c), mats


def loose_parts(me):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen = set(); parts = []
    for v in bm.verts:
        if v.index in seen:
            continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index); st.append(y)
        parts.append(comp)
    return bm, parts


starters, rec = {}, {}
for E in ENG:
    hits = []
    for n in (1, 2, 3):
        o = [x for x in objs if base(x) == "GP7270-%s-%d" % (E, n)]
        assert len(o) == 1, ("GP7270-%s-%d" % (E, n), [x.name for x in o])
        o = o[0]
        bm, parts = loose_parts(o.data)
        M = np.array(o.matrix_world)
        P = np.array([v.co[:] for v in bm.verts]); Wd = P @ M[:3, :3].T + M[:3, 3]
        for comp in parts:
            ext = sorted((Wd[comp].max(0) - Wd[comp].min(0)).tolist(), reverse=True)
            if ext[0] <= 2.7 and ext[1] <= 1.5 and ext[2] <= 1.5:
                hits.append((o, n, comp, ext, len(parts)))
        bm.free()
    assert len(hits) == 1, ("engine %s: %d starter candidates" % (E, len(hits)), [(h[0].name, h[3]) for h in hits])
    o, n, comp, ext, npart = hits[0]
    col, mats = colour_of(o)
    me = o.data.copy(); o.data = me
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    sv = set(comp)
    bm2 = bm.copy()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index in sv], context="VERTS"); bm.to_mesh(me); bm.free()
    bm2.verts.ensure_lookup_table()
    bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if v.index not in sv], context="VERTS")
    m2 = bpy.data.meshes.new("GP7270-%s-starter" % E); bm2.to_mesh(m2); bm2.free()
    so = bpy.data.objects.new("GP7270-%s-starter" % E, m2); so.matrix_world = o.matrix_world.copy()
    for c in o.users_collection:
        c.objects.link(so)
    starters[E] = so
    Q = np.array([(so.matrix_world @ v.co)[:] for v in m2.vertices])
    rec[E] = dict(host=base(o), host_n=n, host_colour=col, host_materials=mats, host_parts=npart, starter_verts=len(sv),
                  ext_sorted=[round(x, 5) for x in ext], world_min=Q.min(0).round(5).tolist(), world_max=Q.max(0).round(5).tolist(),
                  host_source_path=str(o.get("source_path")), host_source_sha256=str(o.get("source_sha256")), host_stl=str(o.get("stl")))
    print("STARTER %s %s: host %s (n %d, colour %s, materials %s), %d verts, extents %s, world box %s..%s, host source %s %s"
          % (TAG, E, base(o), n, col, mats, len(sv), rec[E]["ext_sorted"], rec[E]["world_min"], rec[E]["world_max"], rec[E]["host_source_path"],
             rec[E]["host_source_sha256"][:12]), flush=True)

objs = [o for o in s.objects if o.type == "MESH" and o.visible_get(view_layer=vl)]
for o in objs:
    if o.name.startswith("GP7270-") and o.name.endswith("-starter"):
        col = rec[o.name.split("-")[1]]["host_colour"]
        o.color = (*ID["SW" if col == "white" else "SC" if col == "charcoal" else "SX"], 1)
    else:
        col = colour_of(o)[0]
        o.color = (*ID["W" if col == "white" else "C" if col == "charcoal" else "A" if col == "alloy" else "O"], 1)
s.render.engine = "BLENDER_WORKBENCH"; s.display.render_aa = "OFF"
sh = s.display.shading; sh.light = "FLAT"; sh.color_type = "OBJECT"; sh.show_cavity = False; sh.show_shadows = False
sh.show_object_outline = False; sh.show_specular_highlight = False; sh.show_xray = False
s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.view_settings.exposure = 0; s.view_settings.gamma = 1
w = bpy.data.worlds.new("g-starter world"); w.color = (0, 0, 0); s.world = w
s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGB"; s.render.dither_intensity = 0
s.render.film_transparent = False; s.render.resolution_percentage = 100
C = json.load(open(CJ))["cameras"]["engine"]
assert C["scene"] == "Table" and C["type"] == "PERSP" and C["target"] is not None, C


def cam(name, loc, tgt):
    cd = bpy.data.cameras.new(name); co = bpy.data.objects.new(name, cd); s.collection.objects.link(co)
    cd.clip_start, cd.clip_end = .5, 8000; cd.sensor_fit = "AUTO"; cd.lens = C["lens"]; cd.shift_x, cd.shift_y = C["shift"]
    co.location = Vector(loc)
    co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return co


cams = {"engine-ams": cam("g-starter engine", C["location"], C["target"]),
        "engine-ams-stbd-mirror": cam("g-starter engine mirror", [C["location"][0], -C["location"][1], C["location"][2]],
                                      [C["target"][0], -C["target"][1], C["target"][2]])}
rot_ok = max(abs(math.degrees(x) - y) for x, y in zip(cams["engine-ams"].rotation_euler, C["rotation_euler_deg"]))
s.render.resolution_x, s.render.resolution_y = C["res"]
vl.update()


def pbox(c, pts, W_, H_, pad=2):
    Q = [world_to_camera_view(s, c, Vector(p)) for p in pts]
    xs = [q.x * W_ for q in Q]; ys = [(1 - q.y) * H_ for q in Q]
    cl = lambda v, hi: int(min(hi, max(0, v)))
    return [cl(min(xs) - pad, W_), cl(max(xs) + pad + 1, W_), cl(min(ys) - pad, H_), cl(max(ys) + pad + 1, H_)], min(q.z for q in Q) > 0


res = {}
for cn, c in cams.items():
    s.camera = c; f = OUT / ("%s-%s-id.png" % (cn, TAG)); s.render.filepath = str(f)
    bpy.ops.render.render(write_still=True, scene=s.name)
    im = bpy.data.images.load(str(f)); W_, H_ = im.size
    px = np.array(im.pixels[:]).reshape(H_, W_, 4)[::-1, :, :3]
    q = np.round(px).astype(int); exact = float((np.abs(px - q) < 1e-3).all(-1).mean())
    cnt = {k: int((q == np.array(v)).all(-1).sum()) for k, v in ID.items()}
    per = {}
    for E, so in starters.items():
        bx, front = pbox(c, [so.matrix_world @ v.co for v in so.data.vertices], W_, H_)
        x0, x1, y0, y1 = bx
        box = q[y0:y1, x0:x1]
        per[E] = dict(box=bx, in_front=bool(front), in_frame=bool(front and x1 > x0 and y1 > y0),
                      white=int((box == np.array(ID["SW"])).all(-1).sum()), charcoal=int((box == np.array(ID["SC"])).all(-1).sum()),
                      other=int((box == np.array(ID["SX"])).all(-1).sum()))
    inb = [(E, p["box"]) for E, p in per.items() if p["in_frame"]]
    ov = [(e1, e2) for i, (e1, b1) in enumerate(inb) for e2, b2 in inb[i + 1:]
          if min(b1[1], b2[1]) > max(b1[0], b2[0]) and min(b1[3], b2[3]) > max(b1[2], b2[2])]
    res[cn] = dict(file=str(f), size=[W_, H_], exact_id_fraction=exact, counts=cnt, per_starter=per, box_overlaps=ov)
    print("RENDER %s %s: starter-white px %d, starter-charcoal px %d, starter-other px %d, exact-ID %.5f; per starter (white, charcoal, other, in frame) %s"
          % (TAG, cn, cnt["SW"], cnt["SC"], cnt["SX"], exact, {E: (p["white"], p["charcoal"], p["other"], p["in_frame"]) for E, p in per.items()}), flush=True)
c = cams["engine-ams"]
nac = [o for o in objs if base(o).startswith("GP7270-InL-") or o.name == "GP7270-InL-starter"]
pts = [o.matrix_world @ v.co for o in nac for v in o.data.vertices]
crop, _ = pbox(c, pts, *res["engine-ams"]["size"], pad=24)
json.dump(dict(blend=bpy.data.filepath, tag=TAG, camera=C, camera_rotation_maxdiff_deg=rot_ok, starters=rec, renders=res,
               crop_inl_engine_ams=crop, ids=ID), open(OJ, "w"), indent=1)
print("WROTE %s (camera rotation vs render-cams.json max diff %.2e deg; InL nacelle crop at engine-ams %s)" % (OJ, rot_ok, crop), flush=True)
