"""C31 E4 G-HID-b, stage 2 (Blender renders + BVH depth): FINAL-F F3(a) G-HID-b and F3(b) G-HID-base (depth-gain px).

FINAL-F metric (F1c/F3a): the datum is the BASE twin (no-stop truck + base_channel; no-stop leg). Per view, besides the cut-face
(magenta) count below, a DEPTH-GAIN count: orthographic rays through the same 400 x 400 pixel centres as the render, first hit in the
full scene (airframe, wing units, both body units); a pixel counts when the candidate's first hit is > 0.02 mm deeper than the twin's,
or the twin hits and the candidate misses ('changed' = |dt| > 0.02 either way, INFO). Rays are cast only inside the projected
bbox (+2 px) of the removal set R = (twin - candidate) of both body units: a depth gain needs the point just behind the twin's first
hit to lie in twin - candidate, so no pixel outside R's footprint can gain depth (R empty -> 0 by construction, still reported).
Comparisons: design (FB1 vs base twin: G-HID-b, all views, PASS 0 gain px and 0 cut-face px); base (base twin vs the un-channelled
no-stop truck: G-HID-base <= 760 px per view and 0 at |az| >= 45 with el <= 15, full table; it is also the METRIC CONTROL (3),
>= 600 gain px at az 0 el 5); ctl (slot run 0.50 aft, control (1), az 180 el 0-15); arm (primary-arm trial-2 mesh vs the base twin,
control (2), a view subset).

Usage: Blender -b --factory-startup --python-exit-code 1 -P c31ghidb_render.py -- OUT [--ctl-only]
Needs OUT/hidb/hidb.json from c31ghidb.py.

ID faces: every face of a body STOP truck that is off its no-stop twin's surface (any of 4 sample points per face > 0.003 mm from
the twin, BVH nearest). Inside the twin's solid = a REMOVAL face (slot, channel, pocket): magenta, the gate (ruled 'slot faces').
Outside = an ADDED stop solid: cyan, reported as INFO (additions are gated by G-HID-a). Everything else grey. Workbench FLAT, Material colour, AA off, Standard view transform, no shadow/cavity/
outline/specular, so an ID pixel is exactly (1, 0, 1).
Views (E4): table pose (trucks level) and stand pose (aircraft at the stand pitch about the stand pivot, trucks at climb);
orthographic, 0.05 mm pixels, 20 x 20 mm crop centred on each body truck; azimuth 0..345 step 15 (az 0 = camera ahead of the nose,
az 90 = camera on the +y side), elevation 0/15/30/45 above the horizon; the full airframe as occluder.
PASS: 0 ID pixels in all 2 x 2 x 96 views. Control (E4): the slot run 0.50 aft through the brake-pack aft face -> pixels > 0 at
az 180 over el 0-15 (0/5/10/15; at el 0 the slot faces are edge-on and at el 15 the aft fuselage
hides the body trucks, so the range is sampled), both poses and hands -> must FAIL -> NEGATIVE CONTROL OK.
Views: the ruled el 0/15/30/45 plus 5/10 (stricter).
"""
import json
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(argv[0])
CTL_ONLY = "--ctl-only" in argv
HD = OUT / "hidb"
META = json.loads((HD / "hidb.json").read_text())
PX, CROP = 0.05, 20.0
RES = int(round(CROP / PX))
TOL = 0.003
AZ = list(range(0, 360, 15))
EL = (0, 5, 10, 15, 30, 45)                       # ruled 0/15/30/45 + 5/10 (the control range "el 0-15"; stricter)
EL_CTL = (0, 5, 10, 15)
BODY = ("Gear_L_Body", "Gear_R_Body")

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
s = bpy.context.scene
grey = bpy.data.materials.new("grey")
grey.diffuse_color = (0.5, 0.5, 0.5, 1.0)
mag = bpy.data.materials.new("ID")
mag.diffuse_color = (1.0, 0.0, 1.0, 1.0)
cyan = bpy.data.materials.new("ADD")
cyan.diffuse_color = (0.0, 1.0, 1.0, 1.0)


def imp(path, name):
    bpy.ops.wm.stl_import(filepath=str(path))
    ob = bpy.context.selected_objects[0]
    ob.name = name
    ob.data.materials.clear()
    ob.data.materials.append(grey)
    ob.data.materials.append(mag)
    ob.data.materials.append(cyan)
    for p in ob.data.polygons:
        p.material_index = 0
    return ob


def bvh_of(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


RAY_DIRS = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (-0.577, 0.577, 0.577), (0.577, -0.577, -0.577))


def inside_parity(tree, q):
    """Point-in-solid of the (closed) twin by ray parity, majority over 5 directions (the nearest-face normal is ambiguous at
    edges and misclassified added floor faces lying on the twin's cylinder extension)."""
    from mathutils import Vector
    votes = 0
    for d in RAY_DIRS:
        d = Vector(d).normalized()
        o = Vector(q)
        k = 0
        for _ in range(200):
            hit = tree.ray_cast(o, d)
            if hit[0] is None:
                break
            k += 1
            o = hit[0] + d * 1e-5
        votes += k % 2
    return votes >= 3


def mark_new(ob, twin):
    """Faces with a sample point off the twin's surface by > TOL: inside the twin's solid (a REMOVAL face: slot, channel, pocket)
    -> material 1 (magenta, the gate); outside (an ADDED stop solid) -> material 2 (cyan, INFO; additions are G-HID-a's)."""
    tree = bvh_of(twin)
    me = ob.data
    vs = me.vertices
    n = [0, 0]
    for p in me.polygons:
        c = p.center
        pts = [c] + [c + 0.6 * (vs[i].co - c) for i in p.vertices]
        off = None
        for q in pts:
            hit = tree.find_nearest(q)
            if hit[0] is None or hit[3] > TOL:
                off = q if hit[0] is None else (q, hit)
                break
        if off is not None:
            inside = inside_parity(tree, off[0] if isinstance(off, tuple) else off)
            p.material_index = 1 if inside else 2
            n[0 if inside else 1] += 1
    return n


s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.light = "FLAT"
sh.color_type = "MATERIAL"
sh.show_shadows = False
sh.show_cavity = False
sh.show_object_outline = False
sh.show_specular_highlight = False
s.display.render_aa = "OFF"
s.view_settings.view_transform = "Standard"
s.view_settings.look = "None"
s.render.film_transparent = True
s.render.resolution_x = s.render.resolution_y = RES
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGBA"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
s.collection.objects.link(cam)
s.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = CROP
cam.data.clip_start = 0.1
cam.data.clip_end = 3000.0

st = META.get("stand") or {}
if st:
    pv = Vector(st["pivot"])
    TAKEOFF = (Matrix.Translation((pv.x, 0, -st["base_bottom_mm"])) @ Matrix.Rotation(math.radians(st["pitch_deg"]), 4, "Y")
               @ Matrix.Translation(-pv))
else:
    TAKEOFF = Matrix.Identity(4)


def count_id(path):
    img = bpy.data.images.load(str(path))
    px = list(img.pixels)
    bpy.data.images.remove(img)
    n = 0
    for i in range(0, len(px), 4):
        if px[i + 3] > 0.5 and px[i] > 0.9 and px[i + 1] < 0.1 and px[i + 2] > 0.9:
            n += 1
    return n


def count_id_fast(path, add=False):
    import numpy as np
    img = bpy.data.images.load(str(path))
    a = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    a = a.reshape(-1, 4)
    m = int(((a[:, 3] > 0.5) & (a[:, 0] > 0.9) & (a[:, 1] < 0.1) & (a[:, 2] > 0.9)).sum())
    c = int(((a[:, 3] > 0.5) & (a[:, 0] < 0.1) & (a[:, 1] > 0.9) & (a[:, 2] > 0.9)).sum())
    return (m, c) if add else m


def look(target, az, el, dist=900.0):
    d = Vector((-math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)),
                math.sin(math.radians(el))))
    cam.location = target + dist * d
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def read_stl(path):
    import numpy as np
    b = Path(path).read_bytes()
    n = int(np.frombuffer(b, np.uint32, 1, 80)[0])
    rec = np.frombuffer(b, dtype=np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return rec["v"].reshape(-1, 3).astype(np.float64)


def np_pts(paths, M):
    import numpy as np
    vs = [read_stl(p) for p in paths]
    v = np.vstack(vs) if vs else np.zeros((0, 3))
    Mn = np.array([list(r) for r in M])
    return v @ Mn[:3, :3].T + Mn[:3, 3]


def bvh_np(paths, M):
    import numpy as np
    v = np_pts(paths, M)
    nt = len(v) // 3
    return BVHTree.FromPolygons(v.tolist(), np.arange(3 * nt).reshape(nt, 3).tolist(), epsilon=0.0)


COMP = {   # name: (candidate truck key, candidate leg key, twin truck key, twin leg key, removal key, colour render)
    "design": ("truck", "leg", "twin", "leg0", "rem_design", True),
    "base": ("twin", "leg0", "raw", "leg0", "rem_base", False),
    "ctl": ("ctl", "leg", "twin", "leg0", "rem_ctl", True),
    "arm": ("arm", "armleg", "twin", "leg0", "rem_arm", True),
    # FINAL-G G-HID-base-px controls (table pose): (S1-c) both meshes stripped |v - v_c| > 1.72; (S2a-c) cheek-top notch;
    # (S2b-c) through-cheek window; (S2c-c) CAD control (1) channel |v| <= 1.00. Datum = the un-channelled (raw) truck.
    "s1c": ("stwin", "leg0", "sraw", "leg0", "rem_base", False),
    "s2a": ("s2a", "leg0", "raw", "leg0", "rem_s2a", False),
    "s2b": ("s2b", "leg0", "raw", "leg0", "rem_s2b", False),
    "s2c": ("s2c", "leg0", "raw", "leg0", "rem_s2c", False),
    # FINAL-G1 G1-1 NEW (S2c-c1): only Gear_L_Body widened |v| <= 1.00, Gear_R_Body nominal (base twin)
    "s2c1": ("s2c1", "leg0", "raw", "leg0", "rem_s2c1", False),
}
POSES = {"s1c": ("table",), "s2a": ("table",), "s2b": ("table",), "s2c": ("table",), "s2c1": ("table",)}
VIEWS = {"design": [(a, e) for a in AZ for e in EL], "base": [(a, e) for a in AZ for e in EL],
         "ctl": [(180, e) for e in EL_CTL],
         "arm": [(0, 5), (0, 30), (180, 5), (180, 15), (90, 15), (270, 15), (285, 15), (45, 15)]}
for _k in ("s1c", "s2a", "s2b", "s2c", "s2c1"):
    VIEWS[_k] = VIEWS["base"]


def sector(az):
    """FINAL-G sectors on |az| (az 0 = ahead of the nose): front < 45, pure side 45-90, rear quarter > 90."""
    a = min(az % 360, 360 - az % 360)
    return "front" if a < 45 else ("side" if a <= 90 else "rear")


def setup(pose, comp):
    """Colour scene: airframe + wing units + both body units (candidate truck marked against the twin truck, candidate leg)."""
    ct, cl, tt, tl, rk, colour = COMP[comp]
    for ob in list(bpy.data.objects):
        if ob.type == "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)
    af = Path(META["airframe"])
    skip = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing")
    obs = []
    for f in sorted(af.glob("*.stl")):
        if f.name.startswith(skip) or (f.name.startswith("Stand") and pose != "stand"):
            continue
        obs.append(imp(f, f.stem))
    files = META["files"][pose]
    marked = {}
    for g in skip:
        if "Body" in g:
            obs.append(imp(files[f"{g}_{cl}"], f"{g}_{cl}"))
            t = imp(files[f"{g}_{ct}"], f"{g}_{ct}")
            tw = imp(files[f"{g}_{tt}"], f"{g}_{tt}_twin")
            marked[g] = mark_new(t, tw)
            bpy.data.objects.remove(tw, do_unlink=True)
            obs.append(t)
        else:
            obs.append(imp(files[f"{g}_leg"], f"{g}_leg"))
            obs.append(imp(files[f"{g}_truck"], f"{g}_truck"))
    M = TAKEOFF if pose == "stand" else Matrix.Identity(4)
    for ob in obs:
        ob.matrix_world = M @ ob.matrix_world
    bpy.context.view_layer.update()
    return M, marked


def depth_scene(pose, comp):
    ct, cl, tt, tl, rk, colour = COMP[comp]
    M = TAKEOFF if pose == "stand" else Matrix.Identity(4)
    af = Path(META["airframe"])
    skip = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing")
    files = META["files"][pose]
    rest = [f for f in sorted(af.glob("*.stl")) if not (f.name.startswith(skip) or (f.name.startswith("Stand") and pose != "stand"))]
    rest += [files[f"{g}_{k}"] for g in skip if "Wing" in g for k in ("truck", "leg")]
    body = [g for g in skip if "Body" in g]
    T = bvh_np([files[f"{g}_{k}"] for g in body for k in (tt, tl)], M)
    X = bvh_np([files[f"{g}_{k}"] for g in body for k in (ct, cl)], M)
    R = [np_pts([files[f"{g}_{rk}"]], M) for g in body if f"{g}_{rk}" in files]      # removal vertices per hand
    return bvh_np(rest, M), T, X, R


def depth_gain(rest, T, X, R):
    """(gain px, changed px, max gain mm, rays) for the current camera."""
    import numpy as np
    if not R or all(len(r) == 0 for r in R):
        return 0, 0, 0.0, 0, dict(see=0, newf=0, old=0, hand=[])
    mw = cam.matrix_world
    rot3 = mw.to_3x3()
    right, up, back = rot3.col[0].normalized(), rot3.col[1].normalized(), rot3.col[2].normalized()
    loc = mw.translation
    f = lambda x: x / CROP * RES + RES / 2 - 0.5                           # noqa: E731  coordinate -> pixel index
    pix = set()
    foot = []                                                              # per-hand footprints (FINAL-G per-hand INFO counts)
    for r in R:                                                            # projected bbox (+2 px) of each hand's removal set
        if len(r) == 0:
            foot.append(set())
            continue
        rel = r - np.array(loc)
        xs, ys = rel @ np.array(right), rel @ np.array(up)
        i0, i1 = max(int(math.floor(f(xs.min()))) - 2, 0), min(int(math.ceil(f(xs.max()))) + 2, RES - 1)
        j0, j1 = max(int(math.floor(f(ys.min()))) - 2, 0), min(int(math.ceil(f(ys.max()))) + 2, RES - 1)
        fh = {(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)}
        foot.append(fh)
        pix.update(fh)
    d = -back
    inf = float("inf")
    n = nc = rays = 0
    mx = 0.0
    cls = dict(see=0, newf=0, old=0)
    hand = [dict(gain=0, see=0, newf=0) for _ in foot]
    for i, j in sorted(pix):
            x = ((i + 0.5) / RES - 0.5) * CROP
            y = ((j + 0.5) / RES - 0.5) * CROP
            o = loc + x * right + y * up
            rays += 1
            h = rest.ray_cast(o, d)
            tr = h[3] if h[0] is not None else inf
            h = T.ray_cast(o, d)
            t_t = min(tr, h[3]) if h[0] is not None else tr
            h = X.ray_cast(o, d)
            t_x = min(tr, h[3]) if h[0] is not None else tr
            if t_t == inf and t_x == inf:
                continue
            if t_t < inf and (t_x == inf or t_x - t_t > 0.02):
                n += 1
                mx = max(mx, 99.0 if t_x == inf else t_x - t_t)
                # FINAL-G classes: see-through (the candidate ray misses the whole scene); new cut face (candidate first hit
                # > 0.005 from the un-channelled scene, BVH nearest over the rest + the datum body units); else an old face deeper
                if t_x == inf:
                    c = "see"
                else:
                    p = o + t_x * d
                    dn = min((x for x in (rest.find_nearest(p)[3], T.find_nearest(p)[3]) if x is not None), default=inf)
                    c = "newf" if dn > 0.005 else "old"
                cls[c] += 1
                for h, fh in enumerate(foot):
                    if (i, j) in fh:
                        hand[h]["gain"] += 1
                        if c != "old":
                            hand[h][c] += 1
            if (t_t == inf) != (t_x == inf) or abs(t_x - t_t) > 0.02:
                nc += 1
    cls["hand"] = hand
    return n, nc, mx, rays, cls


def run(comp):
    res = {}
    views = VIEWS[comp]
    colour = COMP[comp][5]
    od = HD / f"renders_{comp}"
    od.mkdir(parents=True, exist_ok=True)
    for pose in POSES.get(comp, ("table", "stand")):
        t0 = time.time()
        M, marked = setup(pose, comp) if colour else (TAKEOFF if pose == "stand" else Matrix.Identity(4), {})
        rest, T, X, R = depth_scene(pose, comp)
        print(f"  {comp} {pose}: ID faces {marked}; removal pts per hand {[len(r) for r in R]}", flush=True)
        for g in BODY:
            c = M @ Vector(META["units"][pose][g]["centre"])
            for az, el in views:
                look(c, az, el)
                bpy.context.view_layer.update()
                m = nc_add = 0
                if colour:
                    fn = od / f"{pose}_{g}_az{az:03d}_el{el:02d}.png"
                    s.render.filepath = str(fn)
                    bpy.ops.render.render(write_still=True)
                    m, nc_add = count_id_fast(fn, add=True)
                gn, ch, mx, rays, cls = depth_gain(rest, T, X, R)
                hd = cls.pop("hand")
                own = hd[BODY.index(g)] if len(hd) == len(BODY) else dict(gain=gn, see=cls["see"], newf=cls["newf"])
                res[(pose, g, az, el)] = dict(cut=m, gain=gn, changed=ch, max_gain=round(mx, 3), rays=rays, add=nc_add, **cls,
                                              gain_h=own["gain"], see_h=own["see"], newf_h=own["newf"])
                if colour and m == 0 and nc_add == 0 and comp == "design" and not (az in (0, 90, 180, 270) and el in (0, 15)):
                    fn.unlink()                           # keep the cardinal views and every view with ID pixels as evidence
        print(f"  {comp} {pose}: {len(views) * len(BODY)} views in {time.time() - t0:.0f} s; cut-face px "
              f"{sum(v['cut'] for k, v in res.items() if k[0] == pose)}; depth-gain px "
              f"{sum(v['gain'] for k, v in res.items() if k[0] == pose)}", flush=True)
    (HD / f"ghidb_{comp}.json").write_text(json.dumps({"|".join(map(str, k)): v for k, v in res.items()}, indent=0))
    return res


def worst(r, key, n=6):
    return sorted(((k, v[key]) for k, v in r.items() if v[key] > 0), key=lambda kv: -kv[1])[:n]


def table576(r, key="gain"):
    """Compact full table: per pose/hand, rows el, columns az."""
    out = []
    for pose in ("table", "stand"):
        for g in BODY:
            out.append(f"    {pose} {g}  az " + " ".join(f"{a:4d}" for a in AZ))
            for e in EL:
                out.append(f"      el {e:2d}      " + " ".join(f"{r[(pose, g, a, e)][key]:4d}" for a in AZ))
    return "\n".join(out)


DIAG = [a.split("=", 1)[1].split(":") for a in argv if a.startswith("--diag=")]
if DIAG:
    # evidence dump for one view: every depth-gain pixel with the object first hit in the twin and candidate scenes and the points
    import numpy as np
    comp, pose, g, az, el = DIAG[0]
    az, el = int(az), int(el)
    ct, cl, tt, tl, rk, colour = COMP[comp]
    M = TAKEOFF if pose == "stand" else Matrix.Identity(4)
    files = META["files"][pose]
    rest, T, X, R = depth_scene(pose, comp)
    named = {k: bvh_np([files[f"{h}_{k2}"]], M) for h in BODY for k, k2 in ((f"{h}:twin_truck", tt), (f"{h}:twin_leg", tl),
                                                                            (f"{h}:cand_truck", ct), (f"{h}:cand_leg", cl))}
    rem = {h: bvh_np([files[f"{h}_{rk}"]], M) for h in BODY if f"{h}_{rk}" in files}
    look(M @ Vector(META["units"][pose][g]["centre"]), az, el)
    bpy.context.view_layer.update()
    mw = cam.matrix_world
    rot3 = mw.to_3x3()
    right, up, back = rot3.col[0].normalized(), rot3.col[1].normalized(), rot3.col[2].normalized()
    loc = mw.translation
    rows = []
    for i in range(RES):
        x = ((i + 0.5) / RES - 0.5) * CROP
        for j in range(RES):
            y = ((j + 0.5) / RES - 0.5) * CROP
            o = loc + x * right + y * up
            hr = rest.ray_cast(o, -back)
            best_t, best_x = ("rest", hr[3], hr[0]) if hr[0] is not None else ("miss", float("inf"), None), None
            hits = {k: t.ray_cast(o, -back) for k, t in named.items()}
            tw = min([best_t] + [(k, h[3], h[0]) for k, h in hits.items() if h[0] is not None and "twin" in k], key=lambda z: z[1])
            cx = min([best_t] + [(k, h[3], h[0]) for k, h in hits.items() if h[0] is not None and "cand" in k], key=lambda z: z[1])
            if tw[1] < float("inf") and (cx[1] == float("inf") or cx[1] - tw[1] > 0.02):
                p = tw[2]
                dr = min((rem[h].find_nearest(p)[3] for h in rem), default=None)
                rows.append(dict(px=(i, j), twin=tw[0], t_twin=round(tw[1], 4), p_twin=[round(c, 3) for c in p],
                                 cand=cx[0], dt=None if cx[1] == float("inf") else round(cx[1] - tw[1], 3),
                                 p_cand=None if cx[2] is None else [round(c, 3) for c in cx[2]], d_twinhit_to_removal=dr))
    fn = HD / f"diag_{comp}_{pose}_{g}_az{az:03d}_el{el:02d}.json"
    fn.write_text(json.dumps(rows, indent=0))
    print(f"DIAG {comp} {pose} {g} az {az} el {el}: full-frame gain px {len(rows)} -> {fn}")
    from collections import Counter
    print("  twin first-hit objects", Counter(r["twin"] for r in rows), "candidate first-hit objects", Counter(r["cand"] for r in rows))
    print("  twin hit distance to the removal set: max", max((r["d_twinhit_to_removal"] or 0) for r in rows) if rows else None)
    for r in rows[:: max(1, len(rows) // 12)]:
        print("   ", r)
    sys.exit(0)

PAIR = [a.split("=", 1)[1] for a in argv if a.startswith("--pair=")]
if PAIR:
    # R-F1 owner evidence: matched before/after renders (same camera, same crop). before = the un-channelled no-stop truck (raw),
    # after = the channelled base twin (the R-F1 window; FB1 removes nothing more). Grey plain + magenta-marked versions.
    COMP["raw"] = ("raw", "leg0", "raw", "leg0", None, True)
    COMP["after"] = ("twin", "leg0", "raw", "leg0", None, True)
    s.render.resolution_x = s.render.resolution_y = 2 * RES
    sh.light = "STUDIO"                               # owner render: studio light shows depth; shadows stay OFF
    s.display.render_aa = "8"
    od = HD / "rf1_pair"
    od.mkdir(parents=True, exist_ok=True)
    for spec in PAIR[0].split(";"):
        pose, g, az, el = spec.split(":")
        az, el = int(az), int(el)
        for comp in ("raw", "after"):
            M, marked = setup(pose, comp)
            look(M @ Vector(META["units"][pose][g]["centre"]), az, el)
            bpy.context.view_layer.update()
            for tag in ("marked", "plain"):
                if tag == "plain":
                    for ob in bpy.data.objects:
                        if ob.type == "MESH":
                            for p in ob.data.polygons:
                                p.material_index = 0
                fn = od / f"{pose}_{g}_az{az:03d}_el{el:02d}_{comp}_{tag}.png"
                s.render.filepath = str(fn)
                bpy.ops.render.render(write_still=True)
                print(f"RF1 PAIR {pose} {g} az {az} el {el} {comp} {tag}: marked faces {marked}; magenta px "
                      f"{count_id_fast(fn)} -> {fn.name}", flush=True)
    sys.exit(0)

fails, bad_ctl = [], []
COMPS = [a.split("=", 1)[1].split(",") for a in argv if a.startswith("--comps=")]
COMPS = COMPS[0] if COMPS else (["ctl", "arm"] if CTL_ONLY else ["design", "base", "ctl", "arm"])
R = {}
LOAD = [a.split("=", 1)[1].split(",") for a in argv if a.startswith("--load=")]
LOADFROM = [a.split("=", 1)[1] for a in argv if a.startswith("--loadfrom=")]
for comp in (LOAD[0] if LOAD else []):          # FINAL-G1: re-read stored per-view results (no re-render) on the ruled basis
    src = Path(LOADFROM[0] if LOADFROM else HD) / f"ghidb_{comp}.json"
    R[comp] = {(lambda p: (p[0], p[1], int(p[2]), int(p[3])))(k.split("|")): v for k, v in json.loads(src.read_text()).items()}
    print(f"  loaded {comp} from {src} ({len(R[comp])} views)", flush=True)
for comp in COMPS:
    R[comp] = run(comp)
if "design" in R:
    r = R["design"]
    bc, bg = {k: v for k, v in r.items() if v["cut"] > 0}, {k: v for k, v in r.items() if v["gain"] > 0}
    ok = not bc and not bg
    print(f"G-HID-b body {'PASS' if ok else 'FAIL'}: {len(r)} views (2 poses x 2 hands x {len(AZ)} az x {len(EL)} el, {PX} mm px, "
          f"{CROP} mm crop; datum base twin); cut-face px total {sum(v['cut'] for v in r.values())} in {len(bc)} views; "
          f"depth-gain px total {sum(v['gain'] for v in r.values())} in {len(bg)} views (rays cast {sum(v['rays'] for v in r.values())}"
          f"; changed INFO {sum(v['changed'] for v in r.values())}); worst cut {worst(r, 'cut')} gain {worst(r, 'gain')}")
    if not ok:
        fails.append("G-HID-b body")
    ad = {k: v["add"] for k, v in r.items() if v["add"] > 0}
    print(f"INFO G-HID-b added stop solids (cyan; G-HID-a): views with pixels {len(ad)}, total {sum(ad.values())}")
def px_clauses(r, h=""):
    """FINAL-G G-HID-base-px: (S0) front |az| < 45 <= 760 gain px per view; (S1) pure side 45-90 0 px (all el); (S2) rear quarter
    |az| > 90: (S2a) <= 150 gain px per view, (S2b) see-through px 0 at the table / <= 32 per view at the stand, (S2c) new cut-face
    px <= 24 per view. FINAL-G1 G1-2: S2b/S2c are REAR-QUARTER clauses (90 < |az| <= 180); the front is S0.
    Count basis (FINAL-G1 G1-1): S0 / S2a / S2b on the UNION footprint (h = ''), S2c PER BODY TRUCK (its own footprint, the
    '*_h' fields) at <= 24; the S2c union value is INFO. h = '_h' reads every clause per truck (INFO)."""
    sec = {"front": [], "side": [], "rear": []}
    for k, v in r.items():
        sec[sector(k[2])].append((k, v))
    mxs = {n: max((v["gain" + h] for _, v in L), default=0) for n, L in sec.items()}
    see_t = max((v["see" + h] for k, v in sec["rear"] if k[0] == "table"), default=0)
    see_s = max((v["see" + h] for k, v in sec["rear"] if k[0] == "stand"), default=0)
    newf = max((v["newf_h"] for k, v in sec["rear"]), default=0)                # S2c: per truck (FINAL-G1)
    newf_u = max((v["newf" + h] for k, v in sec["rear"]), default=0)              # INFO (union when h == '')
    side_v = sorted(((k, v["gain" + h]) for k, v in sec["side"] if v["gain" + h] > 0), key=lambda kv: -kv[1])
    ok = dict(S0=mxs["front"] <= 760, S1=not side_v, S2a=mxs["rear"] <= 150, S2b=see_t == 0 and see_s <= 32, S2c=newf <= 24)
    info = dict(newf_union=newf_u, front_see=max((v["see" + h] for _, v in sec["front"]), default=0),
                front_newf=max((v["newf" + h] for _, v in sec["front"]), default=0))
    wr = lambda key: sorted(((k, v[key + h]) for k, v in sec["rear"] if v[key + h] > 0), key=lambda kv: -kv[1])[:4]  # noqa: E731
    wrn = sorted(((k, v["newf_h"]) for k, v in sec["rear"] if v["newf_h"] > 0), key=lambda kv: -kv[1])[:4]
    return ok, dict(max=mxs, side_views=side_v, see_table=see_t, see_stand=see_s, newf=newf, info=info, worst_see=wr("see"),
                    worst_newf=wrn, worst_newf_union=wr("newf"), worst_gain=wr("gain"), n_side=len(sec["side"]), n_front=len(sec["front"]),
                    n_rear=len(sec["rear"]))


def px_line(ok, c):
    return (f"(S0) front max {c['max']['front']} (<= 760) {'ok' if ok['S0'] else 'OUT'}; (S1) pure side views > 0: "
            f"{len(c['side_views'])} of {c['n_side']} {c['side_views'][:3]} (== 0) {'ok' if ok['S1'] else 'OUT'}; (S2a) rear max "
            f"{c['max']['rear']} (<= 150) {'ok' if ok['S2a'] else 'OUT'} {c['worst_gain'][:2]}; (S2b) rear see-through max table "
            f"{c['see_table']} (== 0) stand {c['see_stand']} (<= 32) {'ok' if ok['S2b'] else 'OUT'} {c['worst_see'][:2]}; (S2c) rear "
            f"new cut-face max PER TRUCK {c['newf']} (<= 24) {'ok' if ok['S2c'] else 'OUT'} {c['worst_newf'][:3]}; INFO S2c union "
            f"{c['info']['newf_union']} {c['worst_newf_union'][:2]}; INFO front see-through max {c['info']['front_see']}, front new-face max {c['info']['front_newf']} (the R-F1 window, gated by S0)")


if "base" in R:
    r = R["base"]
    ok, c = px_clauses(r)
    okh, ch = px_clauses(r, "_h")
    allok = all(ok.values())
    print(f"G-HID-base-px {'PASS' if allok else 'FAIL'} (FINAL-G + G1: S0/S2a/S2b union footprint, S2c per truck): {len(r)} views; " + px_line(ok, c)
          + f"; max depth gain {max(v['max_gain'] for v in r.values())} mm")
    print(f"  INFO per-hand footprint: {'all clauses pass' if all(okh.values()) else 'fails ' + str([k for k, v in okh.items() if not v])}"
          f"; " + px_line(okh, ch))
    print("  full 576-view depth-gain table (px, union):\n" + table576(r))
    print("  full 576-view see-through table (px, union):\n" + table576(r, "see"))
    print("  full 576-view new-cut-face table (px, union):\n" + table576(r, "newf"))
    print("  full 576-view new-cut-face table (px, per hand):\n" + table576(r, "newf_h"))
    if not allok:
        fails.append("G-HID-base-px " + ",".join(k for k, v in ok.items() if not v))
CTLS = {"s1c": ("S1", "(S1-c) truck triangles |v - v_c| > 1.72 stripped (raw and channelled)", "lead 26 of 96 pure-side views, max 301"),
        "s2a": ("S2a", "(S2a-c) cheek-top notch u 1.30-2.10, 0.80 <= |v| <= 1.70, w 2.006-2.506", "lead 203 px at az 240/120 el 30"),
        "s2b": ("S2b", "(S2b-c) through-cheek window u 1.526-1.80, |v| <= 1.75, w 1.236-2.406", "lead 27 see-through px"),
        "s2c": ("S2c", "(S2c-c) CAD control (1) channel |v| <= 1.00, BOTH body trucks", "lead 29 per truck, union 59 INFO"),
        "s2c1": ("S2c", "(S2c-c1, FINAL-G1) channel |v| <= 1.00 on Gear_L_Body ONLY, Gear_R_Body nominal",
                 "must read >= 25 on Gear_L_Body; union INFO (<= 48 confirms (b) rejected)")}
for k, (cl, name, lead) in CTLS.items():
    if k not in R:
        continue
    ok, c = px_clauses(R[k])
    val = {"S1": f"pure-side views > 0: {len(c['side_views'])} of {c['n_side']}, max {c['side_views'][0][1] if c['side_views'] else 0}",
           "S2a": f"rear max {c['max']['rear']} (<= 150); worst {c['worst_gain']}",
           "S2b": f"rear see-through max table {c['see_table']} (== 0); worst {c['worst_see']}",
           "S2c": f"rear new cut-face max PER TRUCK {c['newf']} (<= 24); worst {c['worst_newf']}; INFO union "
                  f"{c['info']['newf_union']} {c['worst_newf_union'][:2]}"}[cl]
    broken = ok[cl]
    if k == "s2c1":
        pt = {g: max((v["newf_h"] for kk, v in R[k].items() if kk[1] == g and sector(kk[2]) == "rear"), default=0) for g in BODY}
        val += f"; per truck rear max {pt}"
        if pt["Gear_L_Body"] < 25:
            broken = True
            val += " -> L per truck <= 24: per-hand attribution WRONG -> DISPUTE (FINAL-G1)"
        val += (f"; union {c['info']['newf_union']} {'<= 48: confirms (b) rejected' if c['info']['newf_union'] <= 48 else '> 48'}")
    print(f"CONTROL G-HID-base-px {name}, table pose: clause {cl} {val} ({lead}); other clauses "
          f"{ {kk: vv for kk, vv in ok.items() if kk != cl} } -> {'PASS -> CONTROL BROKEN' if broken else 'FAIL -> NEGATIVE CONTROL OK'}")
    if broken:
        bad_ctl.append("G-HID-base-px " + k)
if "base" in R:
    r = R["base"]
    a0 = {(k[0], k[1]): v["gain"] for k, v in r.items() if k[2] == 0 and k[3] == 5}
    good = all(n >= 600 for n in a0.values())
    print(f"CONTROL G-HID-b (3) METRIC: the bare base_channel vs the un-channelled no-stop truck, depth-gain px at az 0 el 5 {a0} "
          f"(>= 600 each, lead 744) -> G-HID-b FAIL" + (" -> NEGATIVE CONTROL OK" if good else " -> METRIC UNDER-READS -> CONTROL BROKEN"))
    if not good:
        bad_ctl.append("G-HID-b (3) metric")
if "ctl" in R:
    r = R["ctl"]
    shown = sum(v["cut"] + v["gain"] for v in r.values())
    print(f"CONTROL G-HID-b (1) slot run 0.50 aft through the brake-pack aft face: az 180 el {EL_CTL} (cut, gain) "
          f"{[(k[0], k[1], k[3], v['cut'], v['gain']) for k, v in r.items()]} -> {'FAIL -> NEGATIVE CONTROL OK' if shown else 'PASS -> CONTROL BROKEN'}")
    if not shown:
        bad_ctl.append("G-HID-b (1)")
if "arm" in R:
    r = R["arm"]
    shown = sum(v["cut"] + v["gain"] for v in r.values())
    print(f"CONTROL G-HID-b (2) primary-arm trial-2 mesh vs the base twin: {len(r)} views, cut px {sum(v['cut'] for v in r.values())}, "
          f"gain px {sum(v['gain'] for v in r.values())}; worst gain {worst(r, 'gain', 4)} -> "
          f"{'FAIL -> NEGATIVE CONTROL OK' if shown else 'PASS -> CONTROL BROKEN'}")
    if not shown:
        bad_ctl.append("G-HID-b (2)")
print(f"SUMMARY c31ghidb {COMPS}: gate fails {fails or 'none'}; broken controls {bad_ctl or 'none'}")
sys.exit(1 if (fails or bad_ctl) else 0)
