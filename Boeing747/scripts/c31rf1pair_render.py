"""C31 FINAL-G / FINAL-J J-13 R-F1 matched render pairs (stage 2, Blender) and gate RF1-SHEET. Reads OUT/rf1pair/rf1pair.json.

J-13 (S04) changes against FINAL-G:
- Gear_Nose (c31geo.nose31, stage 1) replaces the airframe's own nose STL; every airframe Gear_* STL is skipped.
- Gate views: table az 15 el 5 (FINAL-F worst front view; replaces table az 0 el 10, hidden by the radome), table az 240 el 30,
  stand az 195 el 10. INFO: table az 0 el 5.
- Cyan marks the CUT faces of 'after' with the G-HID-b ray-parity classifier (c31ghidb_render.mark_new: a face with a sample point
  off the before truck's surface by > TOL and INSIDE the before solid by 5-ray parity majority). Added faces are NOT marked.
- Gate RF1-SHEET per gate sheet: (1) gear_visible_px (Gear_* object-ID pass: Workbench FLAT, object colour white on Gear_*,
  black elsewhere, AA off) >= 5000 per 800 x 600 panel scaled by area = 5000 * 800*800 / (800*600) = 6667 px on these 800 x 800
  panels; (2) cyan_px > 0 exactly when the G-HID-base cut-face count for that view (ghidb_base.json 'newf_h', Gear_L_Body, the
  same pose / az / el, the same geometry) is > 0. cyan_px is counted on a FLAT, AA-off ID render of the marked scene (exact
  (0, 1, 1)); the STUDIO-lit marked panel is only the picture (its shaded cyan falls below any fixed RGB threshold: run67rf1).
- Controls (must FAIL): (A) table az 0 el 10 (gear_visible ~0); (B2, FINAL-J3 J3-4) the addition-only fixture: after = before U a
  0.40 cube glued to the outer face of a body-truck cheek (stage 1: 16 candidates, 2 faces x 8 angles, each an addition of exactly
  0.064 mm3 that stays one body), rendered at table az 240 el 30 and stand az 195 el 10 with the candidate whose box object-ID px
  (that box alone) is largest; INVALID if < 50 px. Its G-HID cut count is 0, so the design ray-parity classifier must read cyan 0
  (CHECK, PASS) and the old mark_added (FINAL-G l.94-108 of the pre-J-13 file) paints the box (cyan > 0 with count 0) -> FAIL.
  The old ctl B (mark_added on the real pair) is RETIRED as non-discriminating.
  Identity check (must PASS): after == before (the before truck in both) gives cyan 0 on every gate view.

FINAL-G text (unchanged method): Camera: orthographic 20 x 20 mm crop centred on the
Gear_L_Body truck (800 x 800 px, 0.025 mm px), as the c31hpair / G-HID crop; az 0 = ahead of the nose, az 90 = starboard, el above the
horizon (stand pose: the aircraft is pitched about the stand pivot as in c31ghidb_render). Workbench STUDIO light, shadows / cavity /
outline / specular OFF, AA 8, Standard view transform. Only the two body trucks differ between 'before' (closed fork) and 'after'
(shipped, with the base channel).

For each view: plain before / after renders, an 'after marked' render (faces of the after truck off the before truck's surface by
> 0.003 mm in cyan), the changed-pixel count (RGB differs by > 2/255), a depth-gain map (camera rays over the central 12 x 12 mm: the
after scene's first hit lies > 0.01 mm deeper than the before scene's, or misses = see-through; magenta = deeper, red = see-through,
painted on the after render) and one side-by-side sheet (before | after | depth gain | marked). Flat Workbench shading colours a face
by its normal only, so a deeper face with the same normal renders the same RGB: the depth-gain panel is what shows the window.

Usage: Blender -b --factory-startup --python-exit-code 1 -P c31rf1pair_render.py -- OUT
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(argv[0])
HD = OUT / "rf1pair"
META = json.loads((HD / "rf1pair.json").read_text())
CROP, RES = 20.0, 800
PX = CROP / RES
TOL = 0.003
UNITS = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing")          # main units (stage 1 writes Gear_Nose separately)
GATE_VIEWS = (("table", 15, 5), ("table", 240, 30), ("stand", 195, 10))           # J-13 gate sheets
INFO_VIEWS = (("table", 0, 5),)                                                  # INFO: G-HID-base worst gain view (736 px)
CTL_VIEW_A = ("table", 0, 10)                                                    # control (A): radome-hidden FINAL-G view
VIEWS = GATE_VIEWS + INFO_VIEWS
GV_MIN = int(math.ceil(5000 * RES * RES / (800 * 600)))                          # 6667 px on 800 x 800
GHID = json.loads(Path(META["ghid"]).read_text()) if META.get("ghid") else None

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
s = bpy.context.scene
grey = bpy.data.materials.new("grey")
grey.diffuse_color = (0.6, 0.6, 0.6, 1.0)
cyan = bpy.data.materials.new("ADD")
cyan.diffuse_color = (0.0, 1.0, 1.0, 1.0)
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.show_shadows = False
sh.show_cavity = False
sh.show_object_outline = False
sh.show_specular_highlight = False
s.display.render_aa = "8"
s.view_settings.view_transform = "Standard"
s.render.film_transparent = False
s.render.resolution_x = s.render.resolution_y = RES
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
s.collection.objects.link(cam)
s.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = CROP
cam.data.clip_start = 0.1
cam.data.clip_end = 3000.0

st = META.get("stand") or {}
pv = Vector(st["pivot"])
TAKEOFF = (Matrix.Translation((pv.x, 0, -st["base_bottom_mm"])) @ Matrix.Rotation(math.radians(st["pitch_deg"]), 4, "Y")
           @ Matrix.Translation(-pv))


def imp(path, name):
    bpy.ops.wm.stl_import(filepath=str(path))
    ob = bpy.context.selected_objects[0]
    ob.name = name
    ob.data.materials.clear()
    ob.data.materials.append(grey)
    ob.data.materials.append(cyan)
    for p in ob.data.polygons:
        p.material_index = 0
    return ob


def look(target, az, el, dist=900.0):
    d = Vector((-math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)),
                math.sin(math.radians(el))))
    cam.location = target + dist * d
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def _tree(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def mark_added(ob, before):
    """CONTROL (B) only: the FINAL-G classifier (pre-J-13 l.94-108): any face with a sample point off 'before' by > TOL."""
    tree = _tree(before)
    n = 0
    vs = ob.data.vertices
    for p in ob.data.polygons:
        c = p.center
        for q in [c] + [c + 0.6 * (vs[i].co - c) for i in p.vertices]:
            hit = tree.find_nearest(q)
            if hit[0] is None or hit[3] > TOL:
                p.material_index = 1
                n += 1
                break
    return n


RAY_DIRS = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (-0.577, 0.577, 0.577), (0.577, -0.577, -0.577))


def inside_parity(tree, q):
    """c31ghidb_render.inside_parity (G-HID-b): point-in-solid of the closed 'before' truck by ray parity, majority of 5 rays."""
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


def mark_cut(ob, before):
    """J-13: the G-HID-b cut classifier (c31ghidb_render.mark_new): a face of 'after' with a sample point off the before
    surface by > TOL that lies INSIDE the before solid (a removal face: the channel walls) -> cyan; added faces stay grey."""
    tree = _tree(before)
    n = [0, 0]
    vs = ob.data.vertices
    for p in ob.data.polygons:
        c = p.center
        off = None
        for q in [c] + [c + 0.6 * (vs[i].co - c) for i in p.vertices]:
            hit = tree.find_nearest(q)
            if hit[0] is None or hit[3] > TOL:
                off = q
                break
        if off is not None:
            inside = inside_parity(tree, off)
            if inside:
                p.material_index = 1
            n[0 if inside else 1] += 1
    return n[0], n[1]


def scene(pose, variant, mark=None, before="before"):
    """mark: None | 'cut' (J-13 classifier) | 'added' (control B, the FINAL-G mark_added)."""
    for ob in list(bpy.data.objects):
        if ob.type == "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)
    obs = []
    af = Path(META["airframe"])
    for f in sorted(af.glob("*.stl")):
        if f.name.startswith("Gear_") or (f.name.startswith("Stand") and pose != "stand"):
            continue
        obs.append(imp(f, f.stem))
    F = META["files"]
    nmark = [0, 0]
    for k in ("leg", "tyres"):
        obs.append(imp(F[f"{pose}|Gear_Nose_{k}"], f"Gear_Nose_{k}"))
    for g in UNITS:
        obs.append(imp(F[f"{pose}|{g}_leg"], f"{g}_leg"))
        k = variant if "Body" in g else "after"
        if f"{pose}|{g}_{k}" not in F:                  # J3-4 ctl B2: the fixture variant exists on Gear_L_Body only
            k = "before"
        t = imp(F[f"{pose}|{g}_{k}"], f"{g}_truck")
        if mark and "Body" in g:
            tb = imp(F[f"{pose}|{g}_{before}"], f"{g}_before_twin")
            if mark == "cut":
                a, b = mark_cut(t, tb)
                nmark[0] += a
                nmark[1] += b
            else:
                nmark[0] += mark_added(t, tb)
            bpy.data.objects.remove(tb, do_unlink=True)
        obs.append(t)
    M = TAKEOFF if pose == "stand" else Matrix.Identity(4)
    for ob in obs:
        ob.matrix_world = M @ ob.matrix_world
    bpy.context.view_layer.update()
    return M, nmark


def gear_mask(fn):
    """Gear_* object-ID pass: FLAT light, object colour (white on Gear_*, black elsewhere), AA off -> count of gear pixels."""
    keep = (sh.light, sh.color_type, s.display.render_aa)
    sh.light, sh.color_type, s.display.render_aa = "FLAT", "OBJECT", "OFF"
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            ob.color = (1.0, 1.0, 1.0, 1.0) if ob.name.startswith("Gear_") else (0.0, 0.0, 0.0, 1.0)
    a = render(fn)
    sh.light, sh.color_type, s.display.render_aa = keep
    return int(((a[:, :, 0] > 0.5) & (a[:, :, 1] > 0.5) & (a[:, :, 2] > 0.5)).sum())


def cyan_count(mk):
    return int(((mk[:, :, 0] < 0.25) & (mk[:, :, 1] > 0.6) & (mk[:, :, 2] > 0.6)).sum())


def ghid_count(pose, az, el):
    v = GHID.get(f"{pose}|Gear_L_Body|{az}|{el}") if GHID else None
    if v is None:
        raise SystemExit(f"RF1-SHEET: no G-HID-base entry for {pose} az {az} el {el} in {META.get('ghid')}")
    return int(v["newf_h"])


def judge(gv, cyan, cnt):
    return dict(gear_ok=gv >= GV_MIN, cyan_ok=(cyan > 0) == (cnt > 0))


def render(fn):
    s.render.filepath = str(fn)
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(str(fn))
    a = np.array(img.pixels[:], dtype=np.float32).reshape(RES, RES, -1)
    bpy.data.images.remove(img)
    return a


DG = 12.0                                         # depth-gain window (mm, centred)


def depth_map(M_cam_target):
    """first-hit distance along the camera axis for the central DG x DG mm (np.inf = miss); rows bottom-up as Blender pixels."""
    dg = bpy.context.evaluated_depsgraph_get()
    mw = cam.matrix_world
    rot = mw.to_3x3()
    right, up, back = rot.col[0].normalized(), rot.col[1].normalized(), rot.col[2].normalized()
    n = int(round(DG / PX))
    i0 = (RES - n) // 2
    D = np.full((RES, RES), np.nan, dtype=np.float64)
    for r in range(i0, i0 + n):
        y = (r + 0.5) * PX - CROP / 2
        for c in range(i0, i0 + n):
            x = (c + 0.5) * PX - CROP / 2
            o = mw.translation + right * x + up * y
            hit, loc, _, _, _, _ = s.ray_cast(dg, o, -back)
            D[r, c] = (loc - o).length if hit else np.inf
    return D


def sheet(fn, arrs):
    gap = 8
    w = RES * len(arrs) + gap * (len(arrs) - 1)
    out = np.ones((RES, w, 4), dtype=np.float32)
    for i, a in enumerate(arrs):
        x0 = i * (RES + gap)
        out[:, x0:x0 + RES, :3] = a[:, :, :3]
    img = bpy.data.images.new(fn.stem, w, RES)
    img.pixels = out.ravel().tolist()
    img.filepath_raw = str(fn)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


od = HD / "renders"
od.mkdir(parents=True, exist_ok=True)


def pair(pose, az, el, vb="before", va="after", sfx="", depth=True, mark="cut", keep_sheet=True):
    tag = f"{pose}_az{az:03d}_el{el:02d}{sfx}"
    imgs, dep, gv = {}, {}, 0
    for v0, v in (("before", vb), ("after", va)):
        M, _ = scene(pose, v)
        look(M @ Vector(META["centre"][f"{pose}|Gear_L_Body"]), az, el)
        bpy.context.view_layer.update()
        imgs[v0] = render(od / f"Gear_L_Body_{tag}_{v0}.png")
        if v0 == "after":
            gv = gear_mask(od / f"Gear_L_Body_{tag}_gearid.png")
        if depth:
            dep[v0] = depth_map(None)
    r = {}
    if depth:
        fin = ~np.isnan(dep["before"])
        see = fin & np.isfinite(dep["before"]) & ~np.isfinite(dep["after"])
        deeper = fin & np.isfinite(dep["before"]) & np.isfinite(dep["after"]) & (dep["after"] - dep["before"] > 0.01)
        gmax = float(np.max((dep["after"] - dep["before"])[deeper])) if deeper.any() else 0.0
        gimg = imgs["after"].copy()
        gimg[deeper, 0], gimg[deeper, 1], gimg[deeper, 2] = 1.0, 0.0, 1.0
        gimg[see, 0], gimg[see, 1], gimg[see, 2] = 1.0, 0.0, 0.0
        r.update(deeper_px=int(deeper.sum()), deeper_mm2=round(float(deeper.sum()) * PX * PX, 4), deeper_max_mm=round(gmax, 3),
                 see_px=int(see.sum()), see_mm2=round(float(see.sum()) * PX * PX, 4))
    M, nmark = scene(pose, va, mark=mark, before=vb)
    look(M @ Vector(META["centre"][f"{pose}|Gear_L_Body"]), az, el)
    bpy.context.view_layer.update()
    mk = render(od / f"Gear_L_Body_{tag}_after_marked.png")
    keep = (sh.light, s.display.render_aa)                     # cyan is COUNTED on a FLAT, AA-off ID render (exact (0, 1, 1)):
    sh.light, s.display.render_aa = "FLAT", "OFF"              # STUDIO shading darkens the cyan below any fixed threshold
    mid = render(od / f"Gear_L_Body_{tag}_after_marked_id.png")
    sh.light, s.display.render_aa = keep
    cyan = int(((mid[:, :, 0] < 0.1) & (mid[:, :, 1] > 0.9) & (mid[:, :, 2] > 0.9)).sum())
    cyan_studio = cyan_count(mk)
    diff = np.abs(imgs["after"][:, :, :3] - imgs["before"][:, :, :3]).max(axis=2) > 2.0 / 255.0
    ch = int(diff.sum())
    bbox = None
    if ch:
        ys, xs = np.nonzero(diff)
        bbox = [int(xs.min()), int(RES - 1 - ys.max()), int(xs.max()), int(RES - 1 - ys.min())]
    if keep_sheet and depth:
        sheet(od / f"rf1_{tag}_sheet.png", [imgs["before"], imgs["after"], gimg, mk])
    r.update(changed_px=ch, changed_mm2=round(ch * PX * PX, 4), changed_bbox_px=bbox, cyan_px=cyan,
             cyan_mm2=round(cyan * PX * PX, 4), cyan_px_studio_threshold=cyan_studio, marked_cut_faces=nmark[0],
             off_surface_not_inside_faces=nmark[1],
             gear_visible_px=gv, classifier=mark, pair=[vb, va])
    return tag, r


res = {"gate": {}, "info": {}, "controls": {}, "identity": {}, "gv_min": GV_MIN, "ghid": META.get("ghid"),
       "manifest_sha256": __import__("os").environ.get("C31_CASE_SHA")}
fails, broken = [], []
for pose, az, el in GATE_VIEWS:
    tag, r = pair(pose, az, el)
    cnt = ghid_count(pose, az, el)
    j = judge(r["gear_visible_px"], r["cyan_px"], cnt)
    r.update(ghid_cut_px=cnt, **j, verdict="PASS" if all(j.values()) else "FAIL")
    res["gate"][tag] = r
    if r["verdict"] != "PASS":
        fails.append(tag)
    print(f"RF1-SHEET {tag}: gear_visible {r['gear_visible_px']} px (>= {GV_MIN}) {'ok' if j['gear_ok'] else 'OUT'}; cyan (cut "
          f"faces) {r['cyan_px']} px = {r['cyan_mm2']} mm2, G-HID-base cut-face count {cnt} -> (cyan > 0) == (count > 0) "
          f"{'ok' if j['cyan_ok'] else 'OUT'}; RGB changed {r['changed_px']} px; depth gain {r['deeper_px']} px (max "
          f"{r['deeper_max_mm']} mm); see-through {r['see_px']} px; cut faces {r['marked_cut_faces']} -> {r['verdict']}", flush=True)
for pose, az, el in INFO_VIEWS:
    tag, r = pair(pose, az, el)
    cnt = ghid_count(pose, az, el)
    r.update(ghid_cut_px=cnt, **judge(r["gear_visible_px"], r["cyan_px"], cnt))
    res["info"][tag] = r
    print(f"RF1-SHEET INFO {tag}: gear_visible {r['gear_visible_px']} px; cyan {r['cyan_px']} px; G-HID cut-face count {cnt}; "
          f"depth gain {r['deeper_px']} px; see-through {r['see_px']} px", flush=True)
# control (A): the radome-hidden FINAL-G front view
pose, az, el = CTL_VIEW_A
tag, r = pair(pose, az, el, sfx="_CTL_A", depth=False, keep_sheet=False)
cnt = ghid_count(pose, az, el)
j = judge(r["gear_visible_px"], r["cyan_px"], cnt)
okc = not all(j.values())
r.update(ghid_cut_px=cnt, **j, verdict="FAIL" if okc else "PASS")
res["controls"]["A_" + tag] = r
broken += [] if okc else ["A"]
print(f"CONTROL RF1-SHEET (A) table az 0 el 10 (FINAL-G view, radome): gear_visible {r['gear_visible_px']} px (>= {GV_MIN}) "
      f"{'ok' if j['gear_ok'] else 'OUT'}; cyan {r['cyan_px']} / count {cnt} -> "
      f"{'FAIL -> NEGATIVE CONTROL OK' if okc else 'PASS -> CONTROL BROKEN'}", flush=True)
# control (B) RETIRED (FINAL-J3 J3-4: non-discriminating - the real pair shows no additions in the G-HID-0 views, and in az15 el5
# both classifiers paint cyan). Replaced by ctl B2, the addition-only fixture.
print("INFO RF1-SHEET ctl B (old mark_added on the real pair) RETIRED as non-discriminating (FINAL-J3 J3-4); replaced by ctl B2",
      flush=True)
B2_MIN = 50


def b2_box_px(pose, az, el, keys):
    """object-ID passes of the before scene + ONE candidate box at a time (others hidden; box white, everything else black,
    FLAT, AA off: exact colours, as gear_mask) -> box px per candidate (the validity count of that box alone)."""
    M, _ = scene(pose, "before")
    boxes = {}
    for kb in keys:
        ob = imp(META["files"][f"{pose}|Gear_L_Body_{kb}_box"], f"B2BOX_{kb}")
        ob.matrix_world = M @ ob.matrix_world
        boxes[kb] = ob
    look(M @ Vector(META["centre"][f"{pose}|Gear_L_Body"]), az, el)
    bpy.context.view_layer.update()
    keep = (sh.light, sh.color_type, s.display.render_aa)
    sh.light, sh.color_type, s.display.render_aa = "FLAT", "OBJECT", "OFF"
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            ob.color = (0.0, 0.0, 0.0, 1.0)
    out = {}
    for kb, ob in boxes.items():
        for o2 in boxes.values():
            o2.hide_render = o2 is not ob
        ob.color = (1.0, 1.0, 1.0, 1.0)
        a = render(od / f"Gear_L_Body_{pose}_az{az:03d}_el{el:02d}_CTL_B2_boxid_{kb}.png")
        out[kb] = int(((a[:, :, 0] > 0.5) & (a[:, :, 1] > 0.5) & (a[:, :, 2] > 0.5)).sum())
    sh.light, sh.color_type, s.display.render_aa = keep
    return out


for pose, az, el in [tuple(v) for v in META.get("b2_views", [])]:
    keys = [kb for kb in META["b2"] if META["b2"][kb]["valid"] and f"{pose}|Gear_L_Body_{kb}_box" in META["files"]]
    allpx = b2_box_px(pose, az, el, keys)
    best = max(allpx, key=allpx.get) if allpx else None
    px1 = allpx[best] if best else 0                                  # validity: the chosen box alone
    tagv = f"{pose}_az{az:03d}_el{el:02d}"
    rec = dict(candidates_px=allpx, chosen=best, chosen_meta=META["b2"].get(best), box_id_px=px1, valid=px1 >= B2_MIN,
               ghid_cut_px_fixture=0, ghid_cut_px_view=ghid_count(pose, az, el))
    if px1 < B2_MIN:
        rec["verdict"] = "INVALID"
        broken.append("B2 INVALID " + tagv)
        res["controls"]["B2_" + tagv] = rec
        print(f"CONTROL RF1-SHEET (B2) addition-only fixture on {tagv}: box object-ID px {px1} < {B2_MIN} -> INVALID "
              f"(candidates {allpx})", flush=True)
        continue
    # design (ray-parity) classifier: the fixture adds only, so its G-HID cut count is 0 and the design must read cyan 0 (PASS)
    tg, rd = pair(pose, az, el, vb="before", va=best, sfx="_CTL_B2_design", depth=False, mark="cut", keep_sheet=False)
    jd = judge(rd["gear_visible_px"], rd["cyan_px"], 0)
    # the old mark_added on the same fixture: it paints the box (cyan > 0 with G-HID 0) -> FAIL = the control
    tg2, ra = pair(pose, az, el, vb="before", va=best, sfx="_CTL_B2_mark_added", depth=False, mark="added", keep_sheet=False)
    ja = judge(ra["gear_visible_px"], ra["cyan_px"], 0)
    design_ok = all(jd.values())
    okc = not all(ja.values())
    rec.update(design=dict(cyan_px=rd["cyan_px"], marked_cut_faces=rd["marked_cut_faces"],
                           off_surface_not_inside_faces=rd["off_surface_not_inside_faces"], gear_visible_px=rd["gear_visible_px"],
                           **jd, verdict="PASS" if design_ok else "FAIL"),
               mark_added=dict(cyan_px=ra["cyan_px"], marked_faces=ra["marked_cut_faces"], gear_visible_px=ra["gear_visible_px"],
                               **ja, verdict="FAIL" if okc else "PASS"),
               changed_px=rd["changed_px"], verdict="FAIL" if (okc and design_ok) else "BROKEN")
    res["controls"]["B2_" + tagv] = rec
    if not design_ok:
        broken.append("B2 design " + tagv)
    if not okc:
        broken.append("B2 " + tagv)
    print(f"CHECK RF1-SHEET (B2) design ray-parity classifier on the addition-only fixture {tagv} (box {best}, box ID {px1} px >= "
          f"{B2_MIN}): cyan {rd['cyan_px']} px, G-HID cut count 0 -> {'PASS' if design_ok else 'FAIL -> CHECK BROKEN'}", flush=True)
    print(f"CONTROL RF1-SHEET (B2) old mark_added on the addition-only fixture {tagv}: cyan {ra['cyan_px']} px (faces "
          f"{ra['marked_cut_faces']}), G-HID cut count 0, gear_visible {ra['gear_visible_px']} -> "
          f"{'FAIL -> NEGATIVE CONTROL OK' if okc else 'PASS -> CONTROL BROKEN'}", flush=True)
# identity check: after == before must give cyan 0 and pass
for pose, az, el in GATE_VIEWS:
    tag, r = pair(pose, az, el, vb="before", va="before", sfx="_ID", depth=False, keep_sheet=False)
    j = judge(r["gear_visible_px"], r["cyan_px"], 0)
    r.update(ghid_cut_px=0, **j, verdict="PASS" if all(j.values()) else "FAIL")
    res["identity"][tag] = r
    if r["verdict"] != "PASS":
        broken.append("ID " + tag)
    print(f"CHECK RF1-SHEET identity (after == before) {tag}: cyan {r['cyan_px']} px, gear_visible {r['gear_visible_px']} -> "
          f"{r['verdict']} {'-> IDENTITY CHECK OK' if r['verdict'] == 'PASS' else '-> CHECK BROKEN'}", flush=True)
res["verdict"] = "PASS" if not fails and not broken else "FAIL"     # FINAL-N N-4 (c): a broken control fails the step
res["fails"], res["broken_controls"] = fails, broken
(HD / "rf1pair_result.json").write_text(json.dumps(res, indent=1))
print(f"RF1-SHEET {res['verdict']} ({len(GATE_VIEWS)} gate sheets; fails {fails or 'none'}); broken controls {broken or 'none'}")
print("c31rf1pair renders ->", od)
sys.exit(1 if (fails or broken) else 0)
