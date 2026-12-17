"""c16 G1 condition 1 -- no slot between the A-pillar skin and the lowered front frame trim (first-hit rays through a BVH of
every rendered mesh, glass and the shadow floor excluded; the c15gates ray model).
Per column u1255-1610 on photo-side (1 px) and the matching owner-side span (the photo-side trim hits re-projected):
scan v (0.25 px) from above the pillar down, take the trim's top run and the pillar skin's bottom run above it, and count
the samples between them that are background (no hit) or a foreign first hit (anything other than the pillar, the frame,
the trim or the mirror). A mirror first hit is allowed and named. Gate (ruling c16 G1-1): zero background samples in both
views, and no column where the trim is hidden by anything but the mirror; foreign first hits are listed, not gated.
Mask PNGs: pillar blue, frame cyan, trim yellow, mirror green, background red, other grey.
  blender -b <blend> --python c16slot.py -- <out.json> <mask_dir>"""
import bpy, sys, json
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = Path(__file__).resolve().parent; sys.path.insert(0, str(T0)); import compare as C
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; md = Path(a[1]); md.mkdir(parents=True, exist_ok=True)
dg = bpy.context.evaluated_depsgraph_get()
V, F, OWN = [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or "shadow floor" in o.name.lower() or o.name.lower().endswith("glass"): continue
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
    b = len(V); V += [M @ v.co for v in me.vertices]; F += [tuple(i + b for i in t.vertices) for t in me.loop_triangles]
    OWN += [o.name] * len(me.loop_triangles); e.to_mesh_clear()
B = BVHTree.FromPolygons(V, F, epsilon=0.0)
PIL, FR, TR = "L A-pillar", "L front frame", "L front frame trim"
def cls(n):
    if n is None: return "bg"
    if n == PIL: return "pillar"
    if n == TR: return "trim"
    if n == FR: return "frame"
    if "L mirror" in n: return "mirror"
    return "other"
COL = {"pillar": (.1, .3, 1), "frame": (0, .8, .8), "trim": (1, .9, 0), "mirror": (0, .7, 0), "bg": (1, 0, 0), "other": (.5, .5, .5)}
def first(cam, u, v):
    o, d = C.cam_ray(cam, (u, v)); h = B.ray_cast(Vector(o), Vector(d))
    return (OWN[h[2]], np.array(h[0])) if h[0] is not None else (None, None)
def column(cam, u, v0, v1):
    vs = np.arange(v0, v1, .25); hs = [first(cam, u, v) for v in vs]; cs = [cls(h[0]) for h in hs]
    t = [i for i, c in enumerate(cs) if c == "trim"]
    if not t:
        mir = [hs[i][0] for i, c in enumerate(cs) if c == "mirror"]
        return {"u": u, "trim": False, "mirror_first_hit": mir[0] if mir else None, "bad": 0, "bg": 0, "bad_kinds": []}
    tt = t[0]; p = [i for i in range(tt) if cs[i] == "pillar"]
    if not p: return {"u": u, "trim": True, "trim_top_v": float(vs[tt]), "pillar": False, "bad": None, "bg": 0, "bad_kinds": []}
    pb = p[-1]; mid = cs[pb + 1:tt]; badi = [pb + 1 + i for i, c in enumerate(mid) if c in ("bg", "other")]
    return {"u": u, "trim": True, "trim_top_v": float(vs[tt]), "pillar_bottom_v": float(vs[pb]), "between": len(mid),
            "bad": len(badi), "bg": sum(1 for c in mid if c == "bg"), "bad_kinds": sorted({hs[i][0] or "background" for i in badi}),
            "mirror_between": sorted({hs[pb + 1 + i][0] for i, c in enumerate(mid) if c == "mirror"}),
            "trim_xyz": [round(c, 3) for c in hs[tt][1]]}
def mask(cam, box, name):
    u0, v0, u1, v1 = box; W, H = u1 - u0, v1 - v0; px = np.zeros((H, W, 4), np.float32); px[..., 3] = 1
    for j in range(H):
        for i in range(W):
            px[H - 1 - j, i, :3] = COL[cls(first(cam, u0 + i + .5, v0 + j + .5)[0])]
    im = bpy.data.images.new(name, W, H); im.pixels = px.ravel(); im.filepath_raw = str(md / (name + ".png"))
    im.file_format = "PNG"; im.save()
R = {}
ps = json.load(open(T0.parent / "ref/cameras/photo-side.json"))
rows = [column(ps, u, 560., 1010.) for u in range(1255, 1611)]
R["photo-side"] = rows
# matching owner-side span: the photo-side trim's top hits re-projected
osd = json.load(open(T0.parent / "ref/cameras/owner-side.json"))
P = [r["trim_xyz"] for r in rows if r.get("trim_xyz")]
uv = C.project(osd, np.array(P))[0]; ou0, ou1 = int(np.floor(uv[:, 0].min())), int(np.ceil(uv[:, 0].max()))
ov0, ov1 = float(uv[:, 1].min()) - 60, float(uv[:, 1].max()) + 20
R["owner-side span"] = [ou0, ou1, ov0, ov1]
R["owner-side"] = [column(osd, u, ov0, ov1) for u in range(ou0, ou1 + 1)]
for k in ("photo-side", "owner-side"):
    rr = R[k]; bad = sum(r["bad"] or 0 for r in rr); badc = [r["u"] for r in rr if r["bad"]]
    nop = [r["u"] for r in rr if r["trim"] and r.get("pillar") is False]; mir = [r["u"] for r in rr if not r["trim"]]
    mn = sorted({r["mirror_first_hit"] for r in rr if not r["trim"] and r["mirror_first_hit"]})
    unk = [r["u"] for r in rr if not r["trim"] and not r["mirror_first_hit"]]
    kinds = sorted({x for r in rr for x in r["bad_kinds"]})
    bg = sum(r["bg"] for r in rr); bgc = [r["u"] for r in rr if r["bg"]]
    R[k + " summary"] = {"bad_samples": bad, "bad_columns": badc, "no_trim_columns": mir, "mirror_first_hit": mn,
                         "no_trim_no_mirror": unk, "no_pillar_above_trim": nop, "kinds": kinds, "background_samples": bg, "background_columns": bgc}
    print("C16SLOT %s u%d-%d: %d columns, background/foreign samples between skin and trim %d in %d columns %s %s; "
          "trim hidden at %d columns (first hit %s; unexplained %d); no pillar above trim %d"
          % (k, rr[0]["u"], rr[-1]["u"], len(rr), bad, len(badc), (badc[:3] + ["..."] + badc[-3:]) if len(badc) > 6 else badc,
             kinds, len(mir), mn, len(unk), len(nop)))
    print("C16SLOT %s background (the gated colour) %d samples in %d columns %s; foreign first hits %d (reported, not gated)"
          % (k, bg, len(bgc), (bgc[:3] + ["..."] + bgc[-3:]) if len(bgc) > 6 else bgc, bad - bg))
ok = all(R[k + " summary"]["background_samples"] == 0 and not R[k + " summary"]["no_trim_no_mirror"] for k in ("photo-side", "owner-side"))
R["pass"] = ok
print("C16SLOT no-slot %s" % ("PASS" if ok else "FAIL"))
mask(ps, (1230, 640, 1640, 1000), "slot_photo-side")
mask(osd, (ou0 - 15, int(ov0), ou1 + 15, int(ov1)), "slot_owner-side")
# mirror-to-frame clearance (3D): min distance from mirror vertices to the L front frame / trim surfaces
def obj_bvh(n):
    o = bpy.data.objects[n]; e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
    vv = [M @ v.co for v in me.vertices]; ff = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(vv, ff, epsilon=0.0), vv
cl = {}
for m in ("L mirror housing", "L mirror arm", "L mirror face"):
    if m not in bpy.data.objects: continue
    _, mv = obj_bvh(m)
    for f in (FR, TR):
        fb, _ = obj_bvh(f); d = min(fb.find_nearest(v)[3] for v in mv); cl[m + " -> " + f] = round(d, 4)
R["mirror_clearance"] = cl
print("C16SLOT mirror clearance to the frame/trim (min vertex distance, fin):", cl, "min %.4f" % min(cl.values()))
json.dump(R, open(out, "w"), default=float)
