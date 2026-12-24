"""B14i/B14j visibility gate: owner cameras (View 1 stand side 626, View 3 stand 3/4 low front-left (nose), View 4 table side) in
gear/owner/final/N10-display.blend (= b15F: fore f136j + gear r9d). Variant = b15G: fore-white <- f139c fore-body-1, N-leg-white <- r9e.
Workbench STUDIO, no shadows/cavity/AA noise (filter 0), object colours from materials. Changed pixel = any channel |d| > 6/255.
Area per changed pixel in model mm2 from the ray-cast hit depth (persp) or ortho_scale (ortho). PASS <= 0.50 mm2 per view.
Control (must FAIL): b15G + a +0.5 mm exterior bump (cone-sphere cap r 1.5, h 0.5) on the fore-white skin facing the camera."""
import bpy, sys, os, math, numpy as np, json, hashlib
from mathutils import Vector
R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10"
OUT = R + "/air/a3/vis"
NEW = {"fore-white": R + "/air/a2/b15/f139c/fore-body-1.stl", "N-leg-white": R + "/gear/g1/r9/e/prod/stl/body/N-leg__fixed__white.stl"}
VIEWS = [("Stand", "View 1 stand side (626d075 camera)"), ("Stand", "View 3 stand 3-4 low front-left"), ("Table", "View 4 table side pitch 0")]
TH = 6 / 255.0

def setup(sc):
    sc.render.engine = "BLENDER_WORKBENCH"; s = sc.display.shading
    s.light = "STUDIO"; s.color_type = "MATERIAL"; s.show_shadows = False; s.show_cavity = False; s.show_object_outline = False
    sc.display.render_aa = "OFF"; sc.render.film_transparent = False; sc.render.image_settings.file_format = "PNG"

def render(sc, cam, tag):
    sc.camera = cam; bpy.context.window.scene = sc if bpy.context.window else None
    p = "%s/%s-%s.png" % (OUT, tag, cam.name.split(" ")[1]); sc.render.filepath = p
    with bpy.context.temp_override(scene=sc): bpy.ops.render.render(write_still=True, scene=sc.name)
    im = bpy.data.images.load(p); W, H = im.size; a = np.array(im.pixels[:], np.float32).reshape(H, W, 4)[:, :, :3]; bpy.data.images.remove(im)
    return a, p

def swap(sc, name, path):
    o = [x for x in sc.objects if x.name.startswith(name + " [")][0]
    before = set(bpy.data.objects); bpy.ops.wm.stl_import(filepath=path); n = [x for x in bpy.data.objects if x not in before][0]
    for c in list(n.users_collection): c.objects.unlink(n)
    o.users_collection[0].objects.link(n); n.matrix_world = o.matrix_world.copy(); n.data.materials.clear()
    for m in o.data.materials: n.data.materials.append(m)
    o.hide_render = True; n.name = name + " NEW"; return n

def area(sc, cam, ys, xs, W, H):
    dg = bpy.context.evaluated_depsgraph_get(); cd = cam.data; tot = 0.0; miss = 0
    if cd.type == "ORTHO":
        return len(ys) * (cd.ortho_scale / max(W, H)) ** 2, 0
    from bpy_extras.view3d_utils import region_2d_to_vector_3d
    M = cam.matrix_world; fr = [M @ v for v in cd.view_frame(scene=sc)]   # tr, br, bl, tl
    org = M.translation; fwd = (M.to_quaternion() @ Vector((0, 0, -1))).normalized()
    pxw = (fr[0] - fr[3]).length / W
    dist_plane = abs((fr[0] - org).dot(fwd))
    for y, x in zip(ys, xs):
        u, v = (x + 0.5) / W, (y + 0.5) / H   # rows bottom-up (Blender pixels)
        pt = fr[2] + (fr[1] - fr[2]) * u + (fr[3] - fr[2]) * v
        d = (pt - org).normalized(); hit, loc, *_ = sc.ray_cast(dg, org, d)
        if not hit: miss += 1; continue
        depth = (loc - org).dot(fwd); tot += (pxw * depth / dist_plane) ** 2
    return tot, miss

def bump(sc, cam, obj):
    """+0.5 mm spherical-cap bump on the fore-white skin nearest the image point of the nose bay region facing the camera"""
    dg = bpy.context.evaluated_depsgraph_get(); M = cam.matrix_world; org = M.translation
    me = obj.evaluated_get(dg).data; mw = obj.matrix_world
    best = None
    for i in range(0, len(me.vertices), 97):
        v = me.vertices[i]
        w = mw @ v.co; nrm = (mw.to_3x3() @ v.normal).normalized(); d = (org - w).normalized()
        if nrm.dot(d) < 0.8: continue
        hit, loc, *_ = sc.ray_cast(dg, org, (w - org).normalized())
        if not hit or (loc - w).length > 0.05: continue
        lb = obj.matrix_world.inverted() @ w
        if not (25 <= lb.x <= 60): continue
        if best is None or nrm.dot(d) > best[0]: best = (nrm.dot(d), w.copy(), nrm.copy())
    _, w, nrm = best; rb = 1.5; h = 0.5; rs = (rb * rb + h * h) / (2 * h)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=rs, location=w + nrm * (h - rs), segments=64, ring_count=32)
    s = bpy.context.active_object
    for c in list(s.users_collection): c.objects.unlink(s)
    obj.users_collection[0].objects.link(s); s.data.materials.append(obj.data.materials[0]); s.name = "BUMP"
    return s, list(w), list(nrm)

res = {}
for scn, camname in VIEWS:
    sc = bpy.data.scenes[scn]; setup(sc); bpy.context.window.scene = sc if bpy.context.window else None
    cam = bpy.data.objects[camname]; W, H = sc.render.resolution_x, sc.render.resolution_y
    a, pa = render(sc, cam, "b15F-" + scn)
    news = [swap(sc, k, p) for k, p in NEW.items()] if not any(o.name.endswith(" NEW") for o in sc.objects) else [o for o in sc.objects if o.name.endswith(" NEW")]
    b, pb = render(sc, cam, "b15G-" + scn)
    d = np.abs(a - b).max(2) > TH; ys, xs = np.nonzero(d)      # pixels[] rows are bottom-up, as area() expects
    ar, miss = area(sc, cam, ys, xs, W, H)
    fw = [o for o in news if o.name.startswith("fore-white")][0]
    s, w, n = bump(sc, cam, fw)
    c, pc = render(sc, cam, "ctlbump-" + scn)
    dc = np.abs(a - c).max(2) > TH; yc, xc = np.nonzero(dc)
    ac, missc = area(sc, cam, yc, xc, W, H)
    bpy.data.objects.remove(s)
    r = dict(scene=scn, camera=camname, res=[W, H], changed_px=int(d.sum()), area_mm2=ar, rays_missed=miss, ctl_px=int(dc.sum()), ctl_area_mm2=ac, ctl_bump_at=w, ctl_normal=n, png=[pa, pb, pc])
    res[camname] = r
    print("GATE VIS %s %s: b15F vs b15G changed %d px = %.4f mm2 (<= 0.50) -> %s" % (scn, camname, d.sum(), ar, "PASS" if ar <= 0.50 else "FAIL"), flush=True)
    print("CONTROL VIS-bump %s %s: +0.5 mm bump at %s: changed %d px = %.4f mm2 (<= 0.50) -> %s" % (scn, camname, [round(x, 2) for x in w], dc.sum(), ac,
          "FAIL (as required) NEGATIVE CONTROL OK" if ac > 0.50 else "CONTROL DID NOT FAIL"), flush=True)
    m = np.zeros((H, W, 3), np.float32); m[..., :] = b * 0.35; m[np.nonzero(np.abs(a - b).max(2) > TH)] = (1, 0, 1)
json.dump(res, open(OUT + "/vis-b15.json", "w"), indent=1)
