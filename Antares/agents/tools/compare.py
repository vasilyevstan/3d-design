#!/usr/bin/env python3
"""Antares comparison tool: the arbiter of shape disputes (no votes, no medians; the tool and the images decide).

Formats (cameras, traced 2D lines, 3D curves, line names) and units follow the shared FORMATS.md of the reference pack:
final mm, 1 Blender unit = 1 mm, nose toward -x, y = 0 mirror (left is -y), z = 0 ground. Image pixels are continuous
coordinates with the origin at the top-left corner of the image (pixel (i, j) spans [i, i+1) x [j, j+1)).

Subcommands. Each writes its images, report.json and report.md into --out and exits 0 on PASS, 1 on FAIL, 2 on a tool error.
  extract --blend F.blend --out model_lines.json [--names bonnet_front_edge centreline plan_halfwidth outline_side ...]
      Model lines from a blend. Lines embedded in the blend (text block "exterior_lines.json" or scene property
      "antares_lines" / "exterior_lines", a JSON string) are preferred; the rest are measured on the evaluated meshes:
        bonnet_front_edge  per y station (|y| 0..22, 0.5 mm, both sides): section of the objects named "*bonnet*" with the
                           plane y = const; x = frontmost section point with x < -55, z = highest section point within
                           1 mm behind it
        centreline         z(x) of the top surface at y = 0 (vertical ray, 0.5 mm stations)
        plan_halfwidth     max |y| of the body (mirrors excluded) over x (0.5 mm stations), stored at +|y|
        outline_side / outline_front / outline_top   silhouette of the ortho view at 0.05 mm/px (x-z, y-z, x-y)
      The report goes next to the json (<out>.report.json / .md).
  curves --model model_lines.json --ref curves.json --out DIR
      3D line against reference line, for every name in both: symmetric distance p95 / max (mm), component profiles
      (e.g. bonnet_front_edge x(y), z(y); centreline z(x)), straightness of the MODEL line when the reference says
      straight. Gates: outline class (outline*, roof, centreline, plan_halfwidth, belt_*, sill_*, profile*) p95 <= 0.3
      and max <= 0.5 mm; other (interior) lines max <= 0.4 mm; straightness <= 0.1 mm. A reference entry may override
      with "tol": {"p95": .., "max": .., "straight": ..}.
  views --blend F.blend [--cameras CAM ...] [--lines traced.json ...] [--model-lines model_lines.json] [--ref curves.json]
        [--mode symmetric|one-sided] [--line-map MAP.json]
      CAM is a camera json (FORMATS.md) or a built-in: side_L side_R front rear top (ORTHO, --mm-per-px, default 0.05)
      or front34 rear34 side_persp (PERSP). Default: the five ORTHO views. Renders silhouette mask + shaded image at the
      camera's full resolution and compares (a) silhouette contour vs traced "outline", (b) each projected model line vs
      the traced line of the same name, (c) straightness of traced lines with "straight": true (photo deviation vs
      projected model deviation; the model fails if it exceeds the photo's by more than the camera residual).
      Gates: ORTHO in mm as in curves; PERSP p95 <= R and max <= 2R px, R = worst fit.holdout err_px (default 1 px).
      Without --model-lines the lines are extracted from the blend. --ref projects the reference curves as well.
      --mode one-sided: per traced sample the distance to the nearest projected model line (or silhouette); model parts
      outside the trace's extent are ignored (for partial traces). Symmetric is the default. A traced line with
      "coverage": "partial" is one-sided and "coverage": "full" symmetric whatever --mode says.
      --line-map MAP.json: {"lines": {"<trace line>" or "<view>/<trace line>": entry}} (the view-specific key wins):
        {"model": "<model line>" | ["<a>", "<b>", "silhouette"], "slice": {"x": [lo, hi], "y": [..], "z": [..]},
         "coverage": "partial" | "full", "drop": [{"u": [lo, hi], "v": [lo, hi], "reason": ".."}], "reason": ".."}
        compares the trace with the union of those model lines (each cut to the slice box, world mm) and/or the
        silhouette, ignoring traced samples inside the drop boxes (image px); or {"exclude": "<reason>"} skips the line.
        Every entry, mapping and exclusion is printed with its reason in report.md (nothing is dropped silently).
      Each compared line reports the worst traced samples: model point (x, y, z mm; silhouette points by ray cast) and the
      move, in the image plane at that point, that brings the model onto the trace.
      Overlays: reference image (or the shaded render) at 50 %, traced lines orange, model silhouette blue, model lines
      cyan, reference curves green, best-fit straight lines yellow; plus a zoomed crop per named line.
  zebra --blend F.blend [--cameras CAM ...] [--samples 16] [--res-scale 100]
      Cycles zebra stripes (emission driven by the world reflection vector) and glossy almost-black dark-green paint
      renders at the given cameras plus the built-in front34, rear34 and side_persp.

Every image is stamped with a 4-character code by tools/stamp.py (stamped/ folder, key in stamp_key.json).
Blender: $BLENDER or /Applications/Blender.app/Contents/MacOS/Blender, always headless with --factory-startup.
"""
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")

OUTLINE_RE = re.compile(r"^(outline.*|roof|centreline|plan_halfwidth|belt(_[LR])?|sill(_[LR])?|profile.*)$")
GATE_OUTLINE = {"p95": 0.3, "max": 0.5}
GATE_INTERIOR = {"p95": None, "max": 0.4}
GATE_STRAIGHT_MM = 0.1
# Comparison dimensions per line (the coordinates the line constrains); default all three.
DIMS = {"centreline": (0, 2), "plan_halfwidth": (0, 1), "outline_side": (0, 2), "outline_front": (1, 2),
        "outline_top": (0, 1)}
AXES = "xyz"
ORTHO_BUILTINS = {  # direction from the car to the camera, image up
    "side_L": ((0, -1, 0), (0, 0, 1)), "side_R": ((0, 1, 0), (0, 0, 1)),
    "front": ((-1, 0, 0), (0, 0, 1)), "rear": ((1, 0, 0), (0, 0, 1)), "top": ((0, 0, 1), (-1, 0, 0)),
}
PERSP_BUILTINS = {"front34": (215.0, 25.0), "rear34": (325.0, 20.0), "side_persp": (270.0, 5.0)}  # azimuth, elevation
BUILTINS = list(ORTHO_BUILTINS) + list(PERSP_BUILTINS)
OUTLINE_VIEWS = {"outline_side": "side_L", "outline_front": "front", "outline_top": "top"}
DEFAULT_EXTRACT = ["bonnet_front_edge", "centreline", "plan_halfwidth", "outline_side", "outline_front", "outline_top"]
EXCLUDE_DEFAULT = r"(?i)shadow floor|not for print"

# ----------------------------------------------------------------------------------------------- camera maths (numpy)


def quat_to_mat(q):
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def mat_to_quat(R):
    R = np.asarray(R, float)
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        q = [(R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s]
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        q = [(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s]
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        q = [(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    return (q / np.linalg.norm(q)).tolist()


def look_rotation(view_dir_to_cam, up):
    """Camera rotation whose local +Z points toward the camera (it looks along -Z) and local +Y is image up."""
    Z = np.asarray(view_dir_to_cam, float); Z /= np.linalg.norm(Z)
    X = np.cross(np.asarray(up, float), Z)
    if np.linalg.norm(X) < 1e-9:
        X = np.cross((0, 1, 0), Z)
    X /= np.linalg.norm(X)
    Y = np.cross(Z, X)
    return np.column_stack([X, Y, Z])


def camera_dict(view, W, H, ctype, loc, R, lens=50.0, ortho_scale=None, image=None, status="BUILTIN"):
    return {"view": view, "image": image, "width": int(W), "height": int(H), "type": ctype,
            "location": [float(c) for c in loc], "rotation_quat_wxyz": mat_to_quat(R),
            "lens_mm": float(lens), "sensor_width_mm": 36.0, "sensor_fit": "HORIZONTAL", "shift_x": 0.0, "shift_y": 0.0,
            "ortho_scale": None if ortho_scale is None else float(ortho_scale),
            "fit": {"points_used": [], "rms_px": 0.0, "rms_mm": 0.0, "holdout": [], "status": status,
                    "reason": "built-in exact camera"}}


def look_at_camera(view, target, az_deg, el_deg, dist, lens=85.0, W=1800, H=1200, image=None, status="BUILTIN"):
    a, e = math.radians(az_deg), math.radians(el_deg)
    d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    loc = np.asarray(target, float) + d * dist
    return camera_dict(view, W, H, "PERSP", loc, look_rotation(d, (0, 0, 1)), lens=lens, image=image, status=status)


def builtin_camera(name, bmin, bmax, mm_per_px=0.05, margin=6.0):
    bmin, bmax = np.asarray(bmin, float), np.asarray(bmax, float)
    c = (bmin + bmax) / 2
    if name in ORTHO_BUILTINS:
        d, up = ORTHO_BUILTINS[name]
        R = look_rotation(d, up)
        corners = np.array([[x, y, z] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])])
        loc_ = (corners - c) @ R
        W = int(math.ceil((np.ptp(loc_[:, 0]) + 2 * margin) / mm_per_px))
        H = int(math.ceil((np.ptp(loc_[:, 1]) + 2 * margin) / mm_per_px))
        return camera_dict(name, W, H, "ORTHO", c + np.asarray(d, float) * 1000.0, R, ortho_scale=W * mm_per_px)
    az, el = PERSP_BUILTINS[name]
    radius = float(np.linalg.norm(bmax - bmin)) / 2
    lens = 85.0
    return look_at_camera(name, c, az, el, 1.15 * radius / (18.0 / lens), lens=lens)


def _fit(cam):
    W, H = cam["width"], cam["height"]
    fit = (cam.get("sensor_fit") or "AUTO").upper()
    if fit == "AUTO":
        return (W if W >= H else H), "AUTO"
    return (W if fit == "HORIZONTAL" else H), fit


def px_scale(cam):
    """Focal length in px (PERSP) or px per mm (ORTHO)."""
    vf, fit = _fit(cam)
    if cam["type"] == "ORTHO":
        return vf / float(cam["ortho_scale"])
    sensor = cam.get("sensor_height_mm", 24.0) if fit == "VERTICAL" else cam.get("sensor_width_mm", 36.0)
    return float(cam["lens_mm"]) / float(sensor) * vf


def project(cam, P):
    """World mm points (N,3) -> image px (N,2) and depth along the view axis (N,)."""
    P = np.atleast_2d(np.asarray(P, float))
    R = quat_to_mat(cam["rotation_quat_wxyz"])
    with np.errstate(all="ignore"):
        Pc = (P - np.asarray(cam["location"], float)) @ R
    depth = -Pc[:, 2]
    k = px_scale(cam)
    vf, _ = _fit(cam)
    if cam["type"] == "ORTHO":
        xs, ys = Pc[:, 0] * k, Pc[:, 1] * k
    else:
        with np.errstate(divide="ignore", invalid="ignore"):
            xs, ys = Pc[:, 0] / depth * k, Pc[:, 1] / depth * k
    u = cam["width"] / 2 + xs - cam.get("shift_x", 0.0) * vf  # a positive shift moves the frame, so the scene moves left
    v = cam["height"] / 2 - ys + cam.get("shift_y", 0.0) * vf
    return np.column_stack([u, v]), depth


def unproject_ortho(cam, uv):
    """Image px of an ORTHO camera -> world points on the plane through the camera axis origin (depth 0)."""
    k = px_scale(cam)
    vf, _ = _fit(cam)
    uv = np.asarray(uv, float)
    xl = (uv[:, 0] - cam["width"] / 2 + cam.get("shift_x", 0.0) * vf) / k
    yl = (cam["height"] / 2 - uv[:, 1] + cam.get("shift_y", 0.0) * vf) / k
    R = quat_to_mat(cam["rotation_quat_wxyz"])
    with np.errstate(all="ignore"):  # numpy/Accelerate raises spurious matmul warnings on macOS
        return np.asarray(cam["location"], float) + np.column_stack([xl, yl, np.zeros(len(uv))]) @ R.T


def mm_per_px(cam, depth):
    k = px_scale(cam)
    return 1.0 / k if cam["type"] == "ORTHO" else float(depth) / k


def camera_residual_px(cam):
    ho = (cam.get("fit") or {}).get("holdout") or []
    errs = [float(h.get("err_px", 0.0)) for h in ho if h.get("err_px") is not None]
    return max(errs) if errs else 1.0


# ------------------------------------------------------------------------------------------------ Blender worker side


def _w_tris(obj, dg):
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    try:
        me.calc_loop_triangles()
        n = len(me.vertices)
        if n == 0 or len(me.loop_triangles) == 0:
            return np.zeros((0, 3, 3))
        co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(obj.matrix_world)
        co = co @ M[:3, :3].T + M[:3, 3]
        lt = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get("vertices", lt)
        return co[lt.reshape(-1, 3)]
    finally:
        eo.to_mesh_clear()


def _w_body(bpy, exclude):
    rx = re.compile(exclude) if exclude else None
    body, hidden = [], []
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        cols = " ".join(c.name for c in o.users_collection)
        big = max(o.dimensions) > 2000.0
        if big or (rx and (rx.search(o.name) or rx.search(cols))):
            hidden.append(o)
        else:
            body.append(o)
    return body, hidden


def section_points(T, axis, val, lo, hi):
    sel = (lo <= val) & (hi >= val)
    t = T[sel]
    out = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        A, B = t[:, a], t[:, b]
        da, db = A[:, axis] - val, B[:, axis] - val
        both0 = (da == 0) & (db == 0)
        m = (da * db <= 0) & ~both0
        s = da[m] / (da[m] - db[m])
        out += [A[m] + (B[m] - A[m]) * s[:, None], A[both0], B[both0]]
    return np.concatenate(out) if out else np.zeros((0, 3))


def top_z(T, xy, lo, hi):
    """Highest surface z under (x, y) (vertical ray from above), or None."""
    x, y = xy
    m = (lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y)
    t = T[m]
    if not len(t):
        return None
    a, b, c = t[:, 0], t[:, 1], t[:, 2]

    def cr(p, q):
        return (q[:, 0] - p[:, 0]) * (y - p[:, 1]) - (q[:, 1] - p[:, 1]) * (x - p[:, 0])
    w0, w1, w2 = cr(b, c), cr(c, a), cr(a, b)
    area = w0 + w1 + w2
    eps = 1e-12
    inside = (np.abs(area) > eps) & (((w0 >= -eps) & (w1 >= -eps) & (w2 >= -eps)) | ((w0 <= eps) & (w1 <= eps) & (w2 <= eps)))
    if not inside.any():
        return None
    z = (w0 * a[:, 2] + w1 * b[:, 2] + w2 * c[:, 2])[inside] / area[inside]
    return float(z.max())


def _w_extract(names, body, dg, bmin, bmax):
    lines = {}
    tris = {o.name: _w_tris(o, dg) for o in body}
    allT = np.concatenate([t for t in tris.values() if len(t)]) if tris else np.zeros((0, 3, 3))
    if "bonnet_front_edge" in names:
        T = [t for n, t in tris.items() if "bonnet" in n.lower() and len(t)]
        if T:
            T = np.concatenate(T)
            lo, hi = T[:, :, 1].min(1), T[:, :, 1].max(1)
            pts = []
            for y0 in np.round(np.arange(-22.0, 22.0001, 0.5), 3):
                s = section_points(T, 1, y0, lo, hi)
                s = s[s[:, 0] < -55.0]
                if not len(s):
                    continue
                xf = s[:, 0].min()
                zt = s[s[:, 0] < xf + 1.0][:, 2].max()
                pts.append([float(xf), float(y0), float(zt)])
            if pts:
                lines["bonnet_front_edge"] = {"pts": pts, "closed": False, "straight": False,
                                              "note": "x = frontmost section point (x < -55), z = highest point within 1 mm "
                                                      "behind it, per y station (sections of *bonnet* objects)"}
    if "centreline" in names and len(allT):
        lo, hi = allT.min(1), allT.max(1)
        pts = []
        for x0 in np.arange(math.floor(bmin[0]) + 0.25, bmax[0], 0.5):
            z = top_z(allT, (x0, 0.0), lo, hi)
            if z is not None:
                pts.append([float(x0), 0.0, z])
        lines["centreline"] = {"pts": pts, "closed": False, "straight": False, "note": "top surface z at y = 0"}
    if "plan_halfwidth" in names:
        T = [t for n, t in tris.items() if "mirror" not in n.lower() and len(t)]
        T = np.concatenate(T)
        lo, hi = T[:, :, 0].min(1), T[:, :, 0].max(1)
        pts = []
        for x0 in np.arange(math.floor(bmin[0]) + 0.25, bmax[0], 0.5):
            s = section_points(T, 0, x0, lo, hi)
            if len(s):
                i = int(np.argmax(np.abs(s[:, 1])))
                pts.append([float(x0), float(abs(s[i, 1])), float(s[i, 2])])
        lines["plan_halfwidth"] = {"pts": pts, "closed": False, "straight": False,
                                   "note": "max |y| of the body over x (mirrors excluded), stored at +|y|"}
    return lines


def _w_embedded(bpy):
    for t in bpy.data.texts:
        if re.search(r"(?i)exterior_lines|lines.*\.json", t.name):
            try:
                return json.loads(t.as_string()), f"text block {t.name}"
            except ValueError:
                pass
    sc = bpy.context.scene
    for k in ("antares_lines", "exterior_lines"):
        if k in sc.keys():
            try:
                return json.loads(sc[k]), f"scene property {k}"
            except (ValueError, TypeError):
                pass
    return {}, None


def _w_set_camera(bpy, cam_obj, cam):
    from mathutils import Quaternion, Vector
    d = cam_obj.data
    cam_obj.rotation_mode = "QUATERNION"
    cam_obj.rotation_quaternion = Quaternion(cam["rotation_quat_wxyz"])
    cam_obj.location = Vector(cam["location"])
    d.type = cam["type"]
    d.sensor_fit = (cam.get("sensor_fit") or "AUTO").upper()
    d.sensor_width = float(cam.get("sensor_width_mm", 36.0))
    d.sensor_height = float(cam.get("sensor_height_mm", 24.0))
    d.lens = float(cam.get("lens_mm") or 50.0)
    if cam["type"] == "ORTHO":
        d.ortho_scale = float(cam["ortho_scale"])
    d.shift_x, d.shift_y = float(cam.get("shift_x", 0.0)), float(cam.get("shift_y", 0.0))
    d.clip_start, d.clip_end = 1.0, 5000.0
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = int(cam["width"]), int(cam["height"])
    sc.render.pixel_aspect_x = sc.render.pixel_aspect_y = 1.0
    bpy.context.view_layer.update()


def _w_check_points(bpy, cam_obj, bmin, bmax):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    sc = bpy.context.scene
    pts = [[x, y, z] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])]
    pts.append(list((np.asarray(bmin) + np.asarray(bmax)) / 2))
    uv = []
    for p in pts:
        c = world_to_camera_view(sc, cam_obj, Vector(p))
        uv.append([c.x * sc.render.resolution_x, (1 - c.y) * sc.render.resolution_y])
    return {"pts": [list(map(float, p)) for p in pts], "uv": uv}


def _w_zebra_material(bpy, stripes=7):
    m = bpy.data.materials.new("compare zebra")
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    n = nt.nodes
    tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ")
    asn = n.new("ShaderNodeMath"); asn.operation = "ARCSINE"
    mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = stripes * 2 / math.pi
    fr = n.new("ShaderNodeMath"); fr.operation = "FRACT"
    gt = n.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
    em = n.new("ShaderNodeEmission"); out = n.new("ShaderNodeOutputMaterial")
    L = nt.links.new
    L(tc.outputs["Reflection"], sep.inputs[0]); L(sep.outputs["Z"], asn.inputs[0]); L(asn.outputs[0], mul.inputs[0])
    L(mul.outputs[0], fr.inputs[0]); L(fr.outputs[0], gt.inputs[0]); L(gt.outputs[0], em.inputs["Color"])
    L(em.outputs[0], out.inputs["Surface"])
    return m


def _w_paint_material(bpy):
    m = bpy.data.materials.new("compare glossy dark green")
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (0.004, 0.02, 0.009, 1.0)
    p.inputs["Roughness"].default_value = 0.18
    for k, v in (("Coat Weight", 1.0), ("Coat Roughness", 0.03)):
        if k in p.inputs:
            p.inputs[k].default_value = v
    return m


def _w_world(bpy, kind):
    w = bpy.data.worlds.new("compare " + kind)
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background")
    if kind == "black":
        bg.inputs["Color"].default_value = (0, 0, 0, 1)
        return w
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    # dark studio with an overhead softbox: crisp highlight edges show the form on the almost-black paint
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.45, 0.7
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.02, 1.8
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bg.inputs["Color"])
    return w


def worker_main(job_path):
    import bpy
    job = json.loads(Path(job_path).read_text())
    out = Path(job["out"]); out.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    body, hidden = _w_body(bpy, job.get("exclude", EXCLUDE_DEFAULT))
    for o in hidden:
        o.hide_render = True
    bmin, bmax = np.full(3, 1e9), np.full(3, -1e9)
    for o in body:
        from mathutils import Vector
        for c in o.bound_box:
            w = np.array(o.matrix_world @ Vector(c))
            bmin, bmax = np.minimum(bmin, w), np.maximum(bmax, w)
    res = {"bbox": [bmin.tolist(), bmax.tolist()], "body_objects": len(body),
           "hidden": [o.name for o in hidden], "cameras": [], "lines": {}, "line_source": {}}
    if job.get("raycast") is not None:  # rays [ox, oy, oz, dx, dy, dz] -> first hit on the rendered body (world mm) or None
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        T = [t for t in (_w_tris(o, dg) for o in body) if len(t)]
        T = np.concatenate(T) if T else np.zeros((0, 3, 3))
        bvh = BVHTree.FromPolygons(T.reshape(-1, 3).tolist(), np.arange(len(T) * 3).reshape(-1, 3).tolist())
        res["hits"] = []
        for r in job["raycast"]:
            loc = bvh.ray_cast(Vector(r[:3]), Vector(r[3:]))[0]
            res["hits"].append(None if loc is None else list(loc))
        Path(job["result"]).write_text(json.dumps(res))
        return
    want = job.get("extract") or []
    if want:
        emb, where = _w_embedded(bpy)
        for k, v in emb.items():
            if k in want:
                res["lines"][k] = v; res["line_source"][k] = where
        rest = [n for n in want if n not in res["lines"]]
        for k, v in _w_extract(rest, body, dg, bmin, bmax).items():
            res["lines"][k] = v; res["line_source"][k] = "measured"
        for n in rest:
            if n in OUTLINE_VIEWS:
                res["line_source"][n] = "rendered"
    cams = []
    for spec in job.get("cameras", []):
        if "builtin" in spec:
            cam = builtin_camera(spec["builtin"], bmin, bmax, job.get("mm_per_px", 0.05))
        else:
            cam = dict(spec["json"])
        cam["_name"] = spec["name"]
        cams.append(cam)
    if not cams:
        Path(job["result"]).write_text(json.dumps(res))
        return
    cam_obj = sc.camera
    if cam_obj is None:
        cam_obj = bpy.data.objects.new("compare camera", bpy.data.cameras.new("compare camera"))
        sc.collection.objects.link(cam_obj); sc.camera = cam_obj
    r = sc.render
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    mode = job["render"]
    for cam in cams:
        name = cam["_name"]
        _w_set_camera(bpy, cam_obj, cam)
        cam["_check"] = _w_check_points(bpy, cam_obj, bmin, bmax)
        if mode == "views":
            r.engine = "BLENDER_WORKBENCH"
            shd = sc.display.shading
            shd.show_cavity = False; shd.show_shadows = False; shd.show_object_outline = False
            sc.view_settings.view_transform = "Standard"
            # silhouette mask: exact, no anti-aliasing
            sc.display.render_aa = "OFF"; shd.light = "FLAT"; shd.color_type = "SINGLE"; shd.single_color = (1, 1, 1)
            r.film_transparent = True; r.image_settings.color_mode = "RGBA"
            r.filepath = str(out / f"mask_{name}.png"); bpy.ops.render.render(write_still=True)
            # shaded
            sc.display.render_aa = "8"; shd.light = "STUDIO"; shd.color_type = "MATERIAL"
            r.film_transparent = False; r.image_settings.color_mode = "RGB"
            if sc.world is None:
                sc.world = bpy.data.worlds.new("compare grey")
            sc.world.color = (0.45, 0.46, 0.48)
            r.filepath = str(out / f"shade_{name}.png"); bpy.ops.render.render(write_still=True)
        else:
            sc.render.resolution_percentage = int(job.get("res_scale", 100))
            r.engine = "CYCLES"
            sc.cycles.device = "CPU"
            r.film_transparent = False; r.image_settings.color_mode = "RGB"
            for o in sc.objects:
                if o.type == "LIGHT":
                    o.hide_render = True
            vl = bpy.context.view_layer
            # zebra: emission stripes from the world reflection vector, no lights
            sc.world = _w_world(bpy, "black"); vl.material_override = _w_zebra_material(bpy)
            sc.view_settings.view_transform = "Standard"
            sc.cycles.samples = int(job.get("samples", 16)); sc.cycles.use_denoising = False
            r.filepath = str(out / f"zebra_{name}.png"); bpy.ops.render.render(write_still=True)
            # glossy almost-black dark green under a studio gradient and two suns
            sc.world = _w_world(bpy, "studio"); vl.material_override = _w_paint_material(bpy)
            if "compare sun A" not in bpy.data.objects:
                for nm, rot, e in (("compare sun A", (0.75, 0.0, -0.9), 2.5), ("compare sun B", (1.1, 0.0, 2.3), 1.0)):
                    ld = bpy.data.lights.new(nm, "SUN"); ld.energy = e; ld.angle = math.radians(8)
                    lo = bpy.data.objects.new(nm, ld); lo.rotation_euler = rot; sc.collection.objects.link(lo)
            sc.view_settings.view_transform = "AgX"
            sc.cycles.samples = int(job.get("samples", 16)) * 2; sc.cycles.use_denoising = True
            r.filepath = str(out / f"glossy_{name}.png"); bpy.ops.render.render(write_still=True)
            vl.material_override = None
        res["cameras"].append(cam)
    Path(job["result"]).write_text(json.dumps(res))


def run_worker(blend, job, out_dir, log_name="blender.log"):
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    job = dict(job, result=str(out_dir / "worker_result.json"))
    jp = out_dir / "worker_job.json"
    jp.write_text(json.dumps(job))
    cmd = [BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", str(HERE), "--", "_worker", str(jp)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    (out_dir / log_name).write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not Path(job["result"]).exists():
        sys.stderr.write((p.stdout + p.stderr)[-4000:])
        raise SystemExit(f"compare.py: Blender worker failed (exit {p.returncode}); log {out_dir / log_name}")
    return json.loads(Path(job["result"]).read_text())


# ----------------------------------------------------------------------------------------------------- geometry metrics


def densify(P, step, closed=False):
    P = np.asarray(P, float)
    if closed and len(P) > 2:
        P = np.vstack([P, P[:1]])
    if len(P) < 2:
        return P.copy()
    out = []
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        out.append(a + (b - a) * (np.arange(n)[:, None] / n))
    out.append(P[-1:])
    return np.vstack(out)


def dist_to_poly(A, B, step, closed=False):
    from scipy.spatial import cKDTree
    d, _ = cKDTree(densify(B, step, closed)).query(np.asarray(A, float))
    return d


def sym_dist(A, B, sample, fine, closed_a=False, closed_b=False):
    a, b = densify(A, sample, closed_a), densify(B, sample, closed_b)
    d1, d2 = dist_to_poly(a, B, fine, closed_b), dist_to_poly(b, A, fine, closed_a)
    i1, i2 = int(np.argmax(d1)), int(np.argmax(d2))
    worst = (a[i1], "model") if d1[i1] >= d2[i2] else (b[i2], "reference")
    return {"p95": float(max(np.percentile(d1, 95), np.percentile(d2, 95))), "max": float(max(d1.max(), d2.max())),
            "model_to_ref": {"p95": float(np.percentile(d1, 95)), "max": float(d1.max())},
            "ref_to_model": {"p95": float(np.percentile(d2, 95)), "max": float(d2.max())},
            "worst_at": [round(float(c), 3) for c in worst[0]], "worst_on": worst[1]}


def densify_carry(P, Q, step, closed=False):
    """densify() of the 2D polyline P that carries the rows of Q (e.g. the 3D source points) along by linear interpolation."""
    P, Q = np.asarray(P, float), np.asarray(Q, float)
    if closed and len(P) > 2:
        P, Q = np.vstack([P, P[:1]]), np.vstack([Q, Q[:1]])
    if len(P) < 2:
        return P.copy(), Q.copy()
    op, oq = [], []
    for a, b, qa, qb in zip(P[:-1], P[1:], Q[:-1], Q[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        t = (np.arange(n) / n)[:, None]
        op.append(a + (b - a) * t); oq.append(qa + (qb - qa) * t)
    op.append(P[-1:]); oq.append(Q[-1:])
    return np.vstack(op), np.vstack(oq)


def match_dist(polys, T, closed_t, one_sided, sample=0.5, fine=0.1, keep=None):
    """Traced polyline T against a set of model polylines [(uv, closed, P3 or None), ...] (image px).
    one_sided: only traced samples -> nearest model sample (model parts outside the trace's extent are ignored);
    otherwise symmetric (max of both directions, as sym_dist). keep(uv) -> bool mask of the traced samples to judge.
    Also returns per-sample data for locating failures: traced uv, nearest model uv and its 3D point (nan if unknown)."""
    from scipy.spatial import cKDTree
    mu, m3 = [], []
    for uv, closed, P3 in polys:
        q = np.full((len(uv), 3), np.nan) if P3 is None else P3
        a, b = densify_carry(uv, q, fine, closed)
        mu.append(a); m3.append(b)
    mu, m3 = np.vstack(mu), np.vstack(m3)
    b = densify(T, sample, closed_t)
    n_all = len(b)
    if keep is not None:
        b = b[keep(b)]
    if len(b) < 2:
        return None
    d2, i2 = cKDTree(mu).query(b)
    res = {"ref_to_model": {"p95": float(np.percentile(d2, 95)), "max": float(d2.max())},
           "samples": len(b), "samples_dropped": n_all - len(b),
           "_trace_uv": b, "_d": d2, "_model_uv": mu[i2], "_model_3d": m3[i2]}
    if one_sided:
        res.update({"p95": res["ref_to_model"]["p95"], "max": res["ref_to_model"]["max"], "model_to_ref": None,
                    "worst_on": "reference"})
        return res
    a = np.vstack([densify(uv, sample, closed) for uv, closed, _ in polys])
    d1, _ = cKDTree(densify(b, fine)).query(a)
    res.update({"p95": float(max(np.percentile(d1, 95), res["ref_to_model"]["p95"])), "max": float(max(d1.max(), d2.max())),
                "model_to_ref": {"p95": float(np.percentile(d1, 95)), "max": float(d1.max())},
                "worst_on": "model" if d1.max() > d2.max() else "reference"})
    return res


def line_dev(P):
    """Max distance of the points from their best-fit straight line (total least squares)."""
    P = np.asarray(P, float)
    c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c)
    d = vt[0]
    r = (P - c) - np.outer((P - c) @ d, d)
    n = np.linalg.norm(r, axis=1)
    return float(n.max()), c, d


def _mono(s):
    d = np.diff(s)
    return len(s) > 1 and (np.all(d > 0) or np.all(d < 0))


def profile(model, ref, dims):
    """Component deviations model - reference as functions of the reference's dominant axis (open monotonic lines)."""
    ax = dims[int(np.argmax([np.ptp(ref[:, i]) for i in dims]))]
    if not (_mono(ref[:, ax]) and _mono(model[:, ax])):
        return None
    rs, ms = ref[np.argsort(ref[:, ax])], model[np.argsort(model[:, ax])]
    lo, hi = max(rs[0, ax], ms[0, ax]), min(rs[-1, ax], ms[-1, ax])
    if hi <= lo:
        return None
    g = np.linspace(lo, hi, max(2, int((hi - lo) / 0.25) + 1))
    comps = {}
    for c in dims:
        if c == ax:
            continue
        mv, rv = np.interp(g, ms[:, ax], ms[:, c]), np.interp(g, rs[:, ax], rs[:, c])
        dev = mv - rv
        i = int(np.argmax(np.abs(dev)))
        comps[AXES[c]] = {"max_abs": float(np.abs(dev).max()), "p95_abs": float(np.percentile(np.abs(dev), 95)),
                          "mean": float(dev.mean()), "at": float(g[i]), "model_range": [float(mv.min()), float(mv.max())],
                          "ref_range": [float(rv.min()), float(rv.max())]}
    return {"param": AXES[ax], "overlap": [float(lo), float(hi)],
            "model_span": [float(ms[0, ax]), float(ms[-1, ax])], "ref_span": [float(rs[0, ax]), float(rs[-1, ax])],
            "components": comps, "_plot": (ax, ms, rs)}


def gate_for(name, entry):
    g = dict(GATE_OUTLINE if OUTLINE_RE.match(name) else GATE_INTERIOR)
    g["straight"] = GATE_STRAIGHT_MM
    g["class"] = "outline" if OUTLINE_RE.match(name) else "interior"
    for k, v in ((entry or {}).get("tol") or {}).items():
        g[k] = v
    return g


# ------------------------------------------------------------------------------------------------------- image output


def _font(n):
    from PIL import ImageFont
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        try:
            return ImageFont.truetype(p, n)
        except OSError:
            pass
    return ImageFont.load_default()


def stamp_all(out, images):
    images = [Path(p) for p in images if Path(p).exists()]
    if not images:
        return {}
    sd, key = Path(out) / "stamped", Path(out) / "stamp_key.json"
    cmd = [sys.executable, str(HERE.parent / "stamp.py"), str(sd), str(key)] + [f"{p.stem}={p}" for p in images]
    subprocess.run(cmd, check=True, capture_output=True, env=dict(os.environ, STAMP_KEEP="1"))
    return {k: v["code"] for k, v in json.loads(key.read_text()).items()}


def write_report(out, title, rep, rows_md, failing):
    out = Path(out)
    rep["result"] = "PASS" if not failing else "FAIL"
    rep["failing"] = failing
    (out / "report.json").write_text(json.dumps(rep, indent=1, default=float))
    md = [f"# {title}", ""] + rows_md + [""]
    md.append("RESULT: PASS" if not failing else f"RESULT: FAIL ({len(failing)} lines: {', '.join(failing)})")
    (out / "report.md").write_text("\n".join(md) + "\n")
    print(md[-1])
    return 0 if not failing else 1


def _f(v, n=3):
    return "-" if v is None else f"{v:.{n}f}"


# ---------------------------------------------------------------------------------------------------------- commands


def cmd_curves(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    model, ref = json.loads(Path(a.model).read_text()), json.loads(Path(a.ref).read_text())
    common = sorted(set(model) & set(ref))
    rep = {"command": "curves", "model": str(a.model), "ref": str(a.ref), "lines": {},
           "not_in_model": sorted(set(ref) - set(model)), "not_in_ref": sorted(set(model) - set(ref))}
    failing, plots = [], []
    rows = ["| line | class | p95 mm | max mm | gate (p95/max) | straightness of model mm (gate) | components (max abs mm) | verdict |",
            "|---|---|---|---|---|---|---|---|"]
    for n in common:
        r_e, m_e = ref[n], model[n]
        dims = DIMS.get(n, (0, 1, 2))
        R = np.asarray(r_e["pts"], float); M = np.asarray(m_e["pts"], float)
        if len(R) < 2 or len(M) < 2:
            rep["lines"][n] = {"error": "fewer than two points"}; failing.append(n); continue
        Rd, Md = R[:, dims], M[:, dims]
        g = gate_for(n, r_e)
        st = sym_dist(Md, Rd, 0.05, 0.01, m_e.get("closed", False), r_e.get("closed", False))
        why = []
        if g.get("p95") is not None and st["p95"] > g["p95"]:
            why.append(f"p95 {st['p95']:.3f} > {g['p95']}")
        if st["max"] > g["max"]:
            why.append(f"max {st['max']:.3f} > {g['max']}")
        res = {"class": g["class"], "dims": "".join(AXES[i] for i in dims), "gate": g, **st}
        if r_e.get("straight"):
            dev, c, d = line_dev(M)
            res["straightness"] = {"model_max_dev": dev, "ref_max_dev": line_dev(R)[0], "gate": g["straight"],
                                   "pass": dev <= g["straight"]}
            if dev > g["straight"]:
                why.append(f"model not straight: {dev:.3f} > {g['straight']}")
        pr = profile(M, R, dims) if not (m_e.get("closed") or r_e.get("closed")) else None
        if pr:
            ax, ms, rs = pr.pop("_plot")
            res["profile"] = pr
            for cn, cv in pr["components"].items():
                if cv["max_abs"] > g["max"]:
                    why.append(f"{cn}({pr['param']}) dev {cv['max_abs']:.3f} at {pr['param']}={cv['at']:.2f}")
            plots.append(_plot_profile(out, n, ax, dims, ms, rs, pr))
        res["pass"] = not why
        res["why"] = why
        rep["lines"][n] = res
        if why:
            failing.append(n)
        sd = res.get("straightness")
        comp = ", ".join(f"{k}({pr['param']}) {v['max_abs']:.3f}" for k, v in pr["components"].items()) if pr else "-"
        rows.append(f"| {n} | {g['class']} | {st['p95']:.3f} | {st['max']:.3f} | {_f(g.get('p95'), 1)}/{g['max']} | "
                    f"{_f(sd['model_max_dev']) + ' (' + str(sd['gate']) + ')' if sd else '-'} | {comp} | "
                    f"{'PASS' if not why else 'FAIL: ' + '; '.join(why)} |")
    if not common:
        failing.append("no common lines")
    codes = stamp_all(out, plots)
    rep["images"] = {p.name: str(out / "stamped" / p.name) for p in plots}
    rep["stamp_codes"] = codes
    rows += ["", f"Not in model: {', '.join(rep['not_in_model']) or 'none'}. Only in model: {', '.join(rep['not_in_ref']) or 'none'}.",
             "", "Images (stamped): " + (", ".join(f"stamped/{p.name}" for p in plots) or "none")]
    return write_report(out, "compare.py curves", rep, rows, failing)


def _plot_profile(out, name, ax, dims, ms, rs, pr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    comps = [c for c in dims if c != ax]
    fig, axs = plt.subplots(len(comps), 1, figsize=(11, 3.6 * len(comps)), squeeze=False)
    for k, c in enumerate(comps):
        p = axs[k][0]
        p.plot(rs[:, ax], rs[:, c], "-", color="#d04000", lw=2.2, label="reference")
        p.plot(ms[:, ax], ms[:, c], "-", color="#0070d0", lw=1.6, label="model")
        cv = pr["components"][AXES[c]]
        p.set_title(f"{name}: {AXES[c]}({AXES[ax]})   max |model - ref| = {cv['max_abs']:.3f} mm at "
                    f"{AXES[ax]} = {cv['at']:.2f}")
        p.set_xlabel(f"{AXES[ax]} mm"); p.set_ylabel(f"{AXES[c]} mm"); p.grid(alpha=0.4); p.legend()
    fig.tight_layout()
    path = Path(out) / f"profile_{name}.png"
    fig.savefig(path, dpi=110); plt.close(fig)
    return path


def _contours(mask):
    import contourpy
    from scipy.ndimage import binary_fill_holes
    filled = binary_fill_holes(mask)
    z = np.pad(filled.astype(float), 1)
    lines = contourpy.contour_generator(z=z).lines(0.5)
    return [np.column_stack([L[:, 0] - 1 + 0.5, L[:, 1] - 1 + 0.5]) for L in lines if len(L) > 2], filled


def _load_mask(p):
    from PIL import Image
    im = Image.open(p)
    a = np.asarray(im.convert("RGBA"))[:, :, 3]
    return a > 127


def cmd_extract(a):
    names = a.names or DEFAULT_EXTRACT
    outp = Path(a.out); outp.parent.mkdir(parents=True, exist_ok=True)
    raw = outp.parent / (outp.stem + "_extract")
    cams = [{"name": OUTLINE_VIEWS[n], "builtin": OUTLINE_VIEWS[n]} for n in names if n in OUTLINE_VIEWS]
    res = run_worker(a.blend, {"extract": names, "cameras": cams, "render": "views", "out": str(raw),
                               "mm_per_px": a.mm_per_px, "exclude": a.exclude}, raw)
    lines = res["lines"]
    for n in names:
        if n in OUTLINE_VIEWS and n not in lines:
            cam = next(c for c in res["cameras"] if c["_name"] == OUTLINE_VIEWS[n])
            cs, _ = _contours(_load_mask(raw / f"mask_{cam['_name']}.png"))
            if not cs:
                continue
            P = unproject_ortho(cam, max(cs, key=len))
            drop = {"outline_side": 1, "outline_front": 0, "outline_top": 2}[n]
            P[:, drop] = 0.0
            lines[n] = {"pts": np.round(P, 4).tolist(), "closed": True, "straight": False,
                        "note": f"silhouette of the {cam['_name']} ortho view at {a.mm_per_px} mm/px; "
                                f"{AXES[drop]} set to 0"}
    outp.write_text(json.dumps(lines))
    missing = [n for n in names if n not in lines]
    rep = {"command": "extract", "blend": str(a.blend), "out": str(outp), "bbox": res["bbox"],
           "source": res["line_source"], "counts": {k: len(v["pts"]) for k, v in lines.items()}, "missing": missing}
    rows = ["| line | points | source |", "|---|---|---|"] + [
        f"| {k} | {len(v['pts'])} | {res['line_source'].get(k, '?')} |" for k, v in lines.items()]
    rdir = outp.parent
    rc = write_report(rdir, "compare.py extract", rep, rows, missing)
    for s in ("json", "md"):
        (rdir / f"report.{s}").rename(rdir / f"{outp.stem}.report.{s}")
    return rc


def _draw_poly(d, pts, col, w, closed=False):
    pts = [tuple(map(float, p)) for p in pts]
    if len(pts) >= 2:
        d.line(pts + ([pts[0]] if closed else []), fill=col, width=w, joint="curve")


def _label(d, xy, text, col, f):
    d.text(xy, text, fill=col, font=f, stroke_width=max(2, f.size // 8), stroke_fill=(0, 0, 0))


COL = {"traced": (255, 120, 0), "sil": (40, 110, 255), "model": (0, 230, 255), "ref": (60, 220, 60),
       "fit": (255, 235, 0)}

MAP_KEYS = {"model", "slice", "coverage", "drop", "exclude", "reason", "note"}


def die(msg):
    sys.stderr.write(f"compare.py: {msg}\n")
    raise SystemExit(2)


def load_line_map(path):
    """--line-map json: {"lines": {"<trace line>" | "<view>/<trace line>": entry}}. An entry either excludes the trace line
    ({"exclude": "<reason>"}) or redirects it ({"model": name | [names] | "silhouette", "slice": {"x": [lo, hi], ...},
    "coverage": "partial" | "full", "drop": [{"u": [lo, hi], "v": [lo, hi], "reason": ".."}], "reason": ".."})."""
    if not path:
        return {}
    try:
        lm = json.loads(Path(path).read_text()).get("lines")
    except (OSError, ValueError, AttributeError) as ex:
        die(f"--line-map {path}: {ex}")
    if not isinstance(lm, dict):
        die(f"--line-map {path}: needs an object \"lines\"")
    for k, e in lm.items():
        bad = set(e) - MAP_KEYS if isinstance(e, dict) else {"(not an object)"}
        if bad:
            die(f"--line-map entry {k}: unknown keys {sorted(bad)}")
        if "exclude" in e:
            if not (isinstance(e["exclude"], str) and e["exclude"].strip()):
                die(f"--line-map entry {k}: \"exclude\" must be the reason (non-empty text)")
            continue
        if not (isinstance(e.get("reason"), str) and e["reason"].strip()):
            die(f"--line-map entry {k}: a \"reason\" is required")
        m = e.get("model")
        if m is not None and not (isinstance(m, str) or (isinstance(m, list) and m and all(isinstance(x, str) for x in m))):
            die(f"--line-map entry {k}: \"model\" must be a name or a list of names")
        if e.get("coverage") not in (None, "partial", "full"):
            die(f"--line-map entry {k}: coverage must be \"partial\" or \"full\"")
        for ax, r in (e.get("slice") or {}).items():
            if ax not in AXES or len(r) != 2:
                die(f"--line-map entry {k}: slice needs {{\"x\"|\"y\"|\"z\": [lo, hi]}}")
        for dbox in e.get("drop") or []:
            if not (isinstance(dbox.get("reason"), str) and dbox["reason"].strip()) or not ({"u", "v"} & set(dbox)):
                die(f"--line-map entry {k}: every drop box needs \"u\" and/or \"v\" ranges and a \"reason\"")
    return lm


def slice_runs(P, closed, rng):
    """Split a 3D polyline into the runs of points inside the box rng {"x": [lo, hi], ...} (no bridging across gaps)."""
    if not rng:
        return [(P, closed)]
    m = np.ones(len(P), bool)
    for ax, (lo, hi) in rng.items():
        c = P[:, AXES.index(ax)]
        m &= (c >= lo) & (c <= hi)
    if m.all():
        return [(P, closed)]
    if closed:
        k = int(np.argmin(m))
        P, m = np.roll(P, -k, 0), np.roll(m, -k)
    runs, cur = [], []
    for p, ok in zip(P, m):
        if ok:
            cur.append(p)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    return [(np.asarray(r), False) for r in runs if len(r) >= 2]


def cam_ray(cam, uv):
    """World ray (origin, unit direction) through image point uv."""
    R = quat_to_mat(cam["rotation_quat_wxyz"])
    if cam["type"] == "ORTHO":
        return unproject_ortho(cam, [uv])[0], -R[:, 2]
    k = px_scale(cam)
    vf, _ = _fit(cam)
    xl = (uv[0] - cam["width"] / 2 + cam.get("shift_x", 0.0) * vf) / k
    yl = (cam["height"] / 2 - uv[1] + cam.get("shift_y", 0.0) * vf) / k
    d = R @ np.array([xl, yl, -1.0])
    return np.asarray(cam["location"], float), d / np.linalg.norm(d)


def move_vec(cam, trace_uv, model_uv, p3, mmpp):
    """World vector (mm) that moves the model point onto the traced point within the image plane at that point."""
    R = quat_to_mat(cam["rotation_quat_wxyz"])
    s = mmpp
    if cam["type"] != "ORTHO" and p3 is not None and np.all(np.isfinite(p3)):
        s = float(project(cam, p3)[1][0]) / px_scale(cam)
    du, dv = np.asarray(trace_uv, float) - np.asarray(model_uv, float)
    return (du * R[:, 0] - dv * R[:, 1]) * s


def move_text(v, p3):
    parts = []
    for i in np.argsort(-np.abs(v)):
        if abs(v[i]) < 0.02:
            continue
        if i == 0:
            w = "rearward" if v[i] > 0 else "forward"
        elif i == 2:
            w = "up" if v[i] > 0 else "down"
        elif p3 is not None and np.isfinite(p3[1]) and abs(p3[1]) > 1.0:
            w = "outboard" if np.sign(v[i]) == np.sign(p3[1]) else "inboard"
        else:
            w = "to car right" if v[i] > 0 else "to car left"
        parts.append(f"{AXES[i]} {v[i]:+.2f} ({w})")
    return ", ".join(parts) or "< 0.02 mm"


def locate_failures(cam, st, mmpp, thr_mm, filled=None, queries=None):
    """Runs of traced samples farther than thr_mm from the model: worst point, span, model 3D point, move vector.
    Silhouette points (no 3D) get a ray-cast query through the nearest pixel inside the silhouette (filled later)."""
    d_mm = st["_d"] * mmpp
    over = d_mm > thr_mm
    runs, i = [], 0
    while i < len(over):
        if over[i]:
            j = i
            while j + 1 < len(over) and over[j + 1]:
                j += 1
            runs.append((i, j)); i = j + 1
        else:
            i += 1
    out = []
    for i, j in sorted(runs, key=lambda r: -d_mm[r[0]:r[1] + 1].max())[:3]:
        k = i + int(np.argmax(d_mm[i:j + 1]))
        f = {"d_mm": float(d_mm[k]), "samples": int(j - i + 1), "trace_uv": st["_trace_uv"][k].round(2).tolist(),
             "model_uv": st["_model_uv"][k].round(2).tolist()}
        pts = {"at": k, "from": i, "to": j}
        for key, idx in pts.items():
            p = st["_model_3d"][idx]
            f[key] = [round(float(c), 2) for c in p] if np.all(np.isfinite(p)) else None
            if f[key] is None and queries is not None and filled is not None:
                uv = st["_model_uv"][idx]
                H, W = filled.shape
                c0, r0 = int(np.floor(uv[0])), int(np.floor(uv[1]))
                best = None
                for r in range(max(0, r0 - 3), min(H, r0 + 4)):
                    for c in range(max(0, c0 - 3), min(W, c0 + 4)):
                        if filled[r, c]:
                            dd = (c + 0.5 - uv[0]) ** 2 + (r + 0.5 - uv[1]) ** 2
                            if best is None or dd < best[0]:
                                best = (dd, (c + 0.5, r + 0.5))
                if best:
                    o, dv = cam_ray(cam, best[1])
                    queries.append((f, key, o.tolist() + dv.tolist()))
        f["move_mm"] = move_vec(cam, st["_trace_uv"][k], st["_model_uv"][k], st["_model_3d"][k], mmpp).round(3).tolist()
        out.append(f)
    return out


def _where_text(fails):
    if not fails:
        return ""
    s = []
    for f in fails:
        at = "(" + ", ".join(f"{c:.1f}" for c in f["at"]) + ")" if f.get("at") else f"px {f['trace_uv']}"
        span = ""
        if f.get("from") and f.get("to") and f["samples"] > 1:
            span = f" over ({', '.join(f'{c:.1f}' for c in f['from'])})..({', '.join(f'{c:.1f}' for c in f['to'])})"
        s.append(f"{f['d_mm']:.2f} mm at {at}{span}; move {move_text(np.asarray(f['move_mm']), f.get('at') and np.asarray(f['at']))}")
    return " / ".join(s)


def cmd_views(a):
    from PIL import Image, ImageDraw
    from scipy.ndimage import binary_dilation, binary_erosion
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    raw = out / "raw"
    specs, used = [], set()
    for c in a.cameras or list(ORTHO_BUILTINS):
        if c in BUILTINS:
            nm, sp = c, {"builtin": c}
        else:
            cj = json.loads(Path(c).read_text())
            nm, sp = re.sub(r"[^A-Za-z0-9_-]", "_", str(cj.get("view") or Path(c).stem)), {"json": cj, "path": str(Path(c).resolve())}
        while nm in used:
            nm += "_b"
        used.add(nm); sp["name"] = nm; specs.append(sp)
    traced = []
    for lp in a.lines or []:
        t = json.loads(Path(lp).read_text()); t["_path"] = str(lp); traced.append(t)
    model_lines = json.loads(Path(a.model_lines).read_text()) if a.model_lines else None
    ref = json.loads(Path(a.ref).read_text()) if a.ref else {}
    line_map, used_map, ray_queries = load_line_map(a.line_map), set(), []
    job = {"cameras": specs, "render": "views", "out": str(raw), "mm_per_px": a.mm_per_px, "exclude": a.exclude,
           "extract": [] if model_lines is not None else ["bonnet_front_edge", "centreline", "plan_halfwidth"]}
    res = run_worker(a.blend, job, raw)
    if model_lines is None:
        model_lines = res["lines"]
    bctr = (np.asarray(res["bbox"][0]) + np.asarray(res["bbox"][1])) / 2
    (out / "cameras").mkdir(exist_ok=True)
    rep = {"command": "views", "blend": str(a.blend), "bbox": res["bbox"], "cameras": {}}
    rows, failing, images = [], [], []
    for cam in res["cameras"]:
        name = cam["_name"]
        spec = next(s for s in specs if s["name"] == name)
        chk = cam.pop("_check"); cam.pop("_name")
        (out / "cameras" / f"{name}.json").write_text(json.dumps(cam, indent=1))
        uvn, _ = project(cam, chk["pts"])
        proj_err = float(np.abs(uvn - np.asarray(chk["uv"])).max())
        W, H = cam["width"], cam["height"]
        ortho = cam["type"] == "ORTHO"
        resid = camera_residual_px(cam)
        mask = _load_mask(raw / f"mask_{name}.png")
        cs, filled = _contours(mask)
        sil = np.vstack(cs) if cs else np.zeros((0, 2))
        d_ctr = float(project(cam, bctr)[1][0])
        crep = {"type": cam["type"], "size": [W, H], "residual_px": resid, "projection_check_px": proj_err,
                "mm_per_px_at_car": mm_per_px(cam, d_ctr), "lines": {}, "straightness": {}}
        why_cam, bad = [], set()
        if proj_err > 0.5:
            why_cam.append(f"projection check {proj_err:.2f} px"); bad.add("projection_check")
        tr = {}
        for t in traced:
            cp = t.get("camera")
            if (spec.get("path") and cp and Path(cp).resolve() == Path(spec["path"])) or t.get("view") in (cam.get("view"), name):
                tr.update(t.get("lines", {}))
        # projected model and reference lines
        proj = {}
        for n, e in model_lines.items():
            if n.startswith("outline"):
                continue
            uv, dep = project(cam, e["pts"])
            ok = dep > 0
            if ok.sum() >= 2:
                proj[n] = (uv[ok], float(np.median(dep[ok])), e, np.asarray(e["pts"], float)[ok])
        rproj = {}
        for n, e in ref.items():
            if n.startswith("outline"):
                continue
            uv, dep = project(cam, e["pts"])
            if (dep > 0).sum() >= 2:
                rproj[n] = uv[dep > 0]
        for n, e in tr.items():
            T = np.asarray(e["pts"], float)
            if len(T) < 2:
                continue
            cls = gate_for(n, {})
            me = line_map.get(f"{name}/{n}") or line_map.get(f"{cam.get('view')}/{n}") or line_map.get(n)
            if me is not None:
                used_map.add(next(k for k in (f"{name}/{n}", f"{cam.get('view')}/{n}", n) if k in line_map))
            if me and "exclude" in me:
                crep["lines"][n] = {"compared": False, "excluded": True, "why": f"excluded by line map: {me['exclude']}"}
                continue
            cov = (me or {}).get("coverage") or e.get("coverage")
            if cov not in (None, "partial", "full"):
                die(f"trace {n} ({name}): coverage must be \"partial\" or \"full\"")
            one_sided = cov == "partial" or (cov is None and a.mode == "one-sided")
            st = None
            if me is None and not one_sided:  # unchanged symmetric path
                if n == "outline":
                    if not len(sil):
                        continue
                    st = sym_dist(sil, T, 0.5, 0.1, False, e.get("closed", False))
                    mmpp = mm_per_px(cam, d_ctr)
                elif n in proj:
                    st = sym_dist(proj[n][0], T, 0.5, 0.1, proj[n][2].get("closed", False), e.get("closed", False))
                    mmpp = mm_per_px(cam, proj[n][1])
                else:
                    crep["lines"][n] = {"compared": False, "why": "no model line of that name"}
                    continue
                target, mode_s = ("silhouette" if n == "outline" else n), "symmetric"
                loc_polys = [(c, True, None) for c in cs] if n == "outline" else \
                    [(proj[n][0], proj[n][2].get("closed", False), proj[n][3])]
            if st is None:
                names = (me or {}).get("model") or ("silhouette" if n == "outline" else n)
                names = [names] if isinstance(names, str) else list(names)
                polys, deps, missing = [], [], []
                for mn in names:
                    if mn == "silhouette":
                        polys += [(c, True, None) for c in cs]
                        deps.append(d_ctr)
                        continue
                    if mn not in model_lines:
                        missing.append(mn); continue
                    ml = model_lines[mn]
                    for P3, cl in slice_runs(np.asarray(ml["pts"], float), ml.get("closed", False), (me or {}).get("slice")):
                        uv, dep = project(cam, P3)
                        ok = dep > 0
                        if ok.sum() >= 2:
                            polys.append((uv[ok], cl and ok.all(), P3[ok])); deps.append(float(np.median(dep[ok])))
                if missing and me:
                    die(f"--line-map entry for {name}/{n}: model line(s) {missing} not in the model lines")
                if not polys:
                    crep["lines"][n] = {"compared": False, "why": "no model line of that name" if not me else
                                        f"mapped model {names} not visible in this camera"}
                    continue
                drops = (me or {}).get("drop") or []

                def keep(b, drops=drops):
                    k = np.ones(len(b), bool)
                    for dbx in drops:
                        inb = np.ones(len(b), bool)
                        for ax, i in (("u", 0), ("v", 1)):
                            if ax in dbx:
                                inb &= (b[:, i] >= dbx[ax][0]) & (b[:, i] <= dbx[ax][1])
                        k &= ~inb
                    return k
                st = match_dist(polys, T, e.get("closed", False), one_sided, keep=keep if drops else None)
                if st is None:
                    crep["lines"][n] = {"compared": False, "why": "fewer than two traced samples left after the drop boxes"}
                    continue
                mmpp = mm_per_px(cam, float(np.median(deps)))
                target, mode_s = "+".join(names), ("one-sided" if one_sided else "symmetric")
                if (me or {}).get("slice"):
                    target += " [" + ", ".join(f"{k} {v[0]}..{v[1]}" for k, v in me["slice"].items()) + "]"
            st["p95_mm"], st["max_mm"], st["mm_per_px"] = st["p95"] * mmpp, st["max"] * mmpp, mmpp
            st.update({"model": target, "mode": mode_s, "coverage": cov})
            if me:
                st["map"] = {"reason": me["reason"], "drop": [dict(dbx) for dbx in me.get("drop") or []]}
            why = []
            if ortho:
                if cls.get("p95") is not None and st["p95_mm"] > cls["p95"]:
                    why.append(f"p95 {st['p95_mm']:.3f} mm > {cls['p95']}")
                if st["max_mm"] > cls["max"]:
                    why.append(f"max {st['max_mm']:.3f} mm > {cls['max']}")
            else:
                if st["p95"] > resid:
                    why.append(f"p95 {st['p95']:.1f} px > residual {resid:.2f}")
                if st["max"] > 2 * resid:
                    why.append(f"max {st['max']:.1f} px > 2 x residual {2 * resid:.2f}")
            loc = st if "_d" in st else match_dist(loc_polys, T, e.get("closed", False), True)
            if loc is not None:  # where the traced samples are off (traced side; the symmetric metric may add model-side error)
                thr = cls["p95"] if cls.get("p95") is not None else cls["max"]
                st["fail_regions"] = locate_failures(cam, loc, mmpp, thr, filled, ray_queries)
            for k in [k for k in st if k.startswith("_")]:
                st.pop(k)
            st.update({"compared": True, "class": cls["class"], "pass": not why, "why": why})
            crep["lines"][n] = st
            if why:
                why_cam.append(f"{n}: " + "; ".join(why)); bad.add(n)
            if e.get("straight"):
                pdv = line_dev(T)[0]
                s = {"photo_dev_px": pdv, "photo_dev_mm": pdv * mmpp, "residual_px": resid}
                sm = n if n in proj else next((x for x in ([(me or {}).get("model")] if isinstance((me or {}).get("model"), str)
                                                          else (me or {}).get("model") or []) if x in proj), None)
                if sm:
                    mdv = line_dev(proj[sm][0])[0]
                    s.update({"model_dev_px": mdv, "model_dev_mm": mdv * mmpp, "pass": mdv <= pdv + resid})
                    if mdv > pdv + resid:
                        bad.add(n)
                        why_cam.append(f"{n}: model not straight in this view: {mdv:.1f} px > photo {pdv:.1f} + {resid:.2f}")
                else:
                    s.update({"model_dev_px": None, "pass": None})
                crep["straightness"][n] = s
        # overlay
        img = cam.get("image")
        if img and Path(img).exists():
            bg = Image.open(img).convert("RGB")
            if bg.size != (W, H):
                crep["note"] = f"reference image {bg.size} resized to {W}x{H}"
                bg = bg.resize((W, H), Image.LANCZOS)
            bgsrc = "reference image"
        else:
            bg = Image.open(raw / f"shade_{name}.png").convert("RGB"); bgsrc = "shaded render"
        ov = Image.blend(bg, Image.new("RGB", (W, H), (255, 255, 255)), 0.5)
        lw = max(2, round(max(W, H) / 600))
        fnt = _font(max(16, max(W, H) // 80))
        arr = np.asarray(ov).copy()
        edge = filled & ~binary_erosion(filled)
        arr[binary_dilation(edge, iterations=max(0, lw // 2))] = COL["sil"]
        ov = Image.fromarray(arr)
        d = ImageDraw.Draw(ov)
        for n, uv in rproj.items():
            _draw_poly(d, uv, COL["ref"], lw, ref[n].get("closed", False))
        for n, (uv, _, e, _) in proj.items():
            _draw_poly(d, uv, COL["model"], lw, e.get("closed", False))
        for n, e in tr.items():
            _draw_poly(d, e["pts"], COL["traced"], lw, e.get("closed", False))
            if e.get("straight") and len(e["pts"]) >= 2:
                T = np.asarray(e["pts"], float); _, c, dv = line_dev(T)
                t = (T - c) @ dv
                d.line([tuple(c + dv * t.min()), tuple(c + dv * t.max())], fill=COL["fit"], width=max(1, lw // 2))
        labelled = set()
        for n, uv in [(n, np.asarray(e["pts"], float)) for n, e in tr.items()] + [(n, v[0]) for n, v in proj.items()] + list(rproj.items()):
            if n in labelled:
                continue
            m = uv[len(uv) // 2]
            if 0 <= m[0] < W and 0 <= m[1] < H:
                _label(d, (m[0] + 6 * lw, m[1] + 6 * lw), n, (255, 255, 255), fnt); labelled.add(n)
        leg = [("traced (reference image)", COL["traced"]), ("model silhouette", COL["sil"]), ("model lines", COL["model"]),
               ("reference curves", COL["ref"]), ("best-fit straight line of a straight trace", COL["fit"])]
        x0, y0 = 12, 12
        title = f"{name}  {cam['type']}  background: {bgsrc} 50%"
        lgw = max(d.textlength(t, font=fnt) for t in [title] + [t for t, _ in leg]) + fnt.size + 24
        d.rectangle((x0 - 6, y0 - 6, x0 + lgw, y0 + len(leg) * (fnt.size + 8) + 4 + fnt.size + 8), fill=(0, 0, 0))
        _label(d, (x0, y0), title, (255, 255, 255), fnt)
        for i, (t, col) in enumerate(leg, 1):
            yy = y0 + i * (fnt.size + 8)
            d.rectangle((x0, yy + 3, x0 + fnt.size, yy + fnt.size - 3), fill=col)
            _label(d, (x0 + fnt.size + 8, yy), t, (255, 255, 255), fnt)
        op = out / f"{name}__overlay.png"; ov.save(op); images.append(op)
        sh = out / f"{name}__shaded.png"; Image.open(raw / f"shade_{name}.png").save(sh); images.append(sh)
        # zoomed crops per named line
        groups = {}
        for n, e in tr.items():
            groups.setdefault(n, []).append(np.asarray(e["pts"], float))
        for n, v in proj.items():
            groups.setdefault(n, []).append(v[0])
        for n, uv in rproj.items():
            groups.setdefault(n, []).append(uv)
        for n, arrs in groups.items():
            P = np.vstack(arrs)
            P = P[(P[:, 0] >= 0) & (P[:, 0] < W) & (P[:, 1] >= 0) & (P[:, 1] < H)]
            if len(P) < 2:
                continue
            lo, hi = P.min(0), P.max(0)
            mg = max(40, 0.15 * float(np.max(hi - lo)))
            box = (int(max(0, lo[0] - mg)), int(max(0, lo[1] - mg)), int(min(W, hi[0] + mg)), int(min(H, hi[1] + mg)))
            cr = ov.crop(box)
            s = 1200 / max(cr.size)
            cr = cr.resize((max(1, int(cr.size[0] * s)), max(1, int(cr.size[1] * s))), Image.LANCZOS)
            dc = ImageDraw.Draw(cr)
            _label(dc, (8, 8), f"{name}: {n}  (x{s:.2f})", (255, 255, 255), _font(26))
            cp = out / f"{name}__crop_{re.sub(r'[^A-Za-z0-9_-]', '_', n)}.png"; cr.save(cp); images.append(cp)
        crep["pass"] = not why_cam; crep["why"] = why_cam
        rep["cameras"][name] = crep
        failing += [f"{name}/{n}" for n in sorted(bad)]
    if ray_queries:  # 3D points of silhouette failures: ray cast through the nearest pixel inside the silhouette
        hits = run_worker(a.blend, {"raycast": [q[2] for q in ray_queries], "exclude": a.exclude, "out": str(raw)}, raw,
                          "blender_raycast.log")["hits"]
        for (f, key, _), h in zip(ray_queries, hits):
            f[key] = None if h is None else [round(float(c), 2) for c in h]
    if line_map:
        rows += ["## Line map", "", f"{a.line_map}", ""]
        for k, e in line_map.items():
            what = f"EXCLUDED: {e['exclude']}" if "exclude" in e else (
                f"model {e.get('model', '(same name)')}" + (f", slice {e['slice']}" if e.get("slice") else "") +
                (f", coverage {e['coverage']}" if e.get("coverage") else "") + f": {e['reason']}" +
                "".join(f"; drop traced samples in u {d.get('u', 'all')} v {d.get('v', 'all')}: {d['reason']}"
                        for d in e.get("drop") or []))
            rows.append(f"- {k}: {what}" + ("" if k in used_map else " (not used: no such traced line in these views)"))
        rows.append("")
    for name, crep in rep["cameras"].items():
        W, H = crep["size"]
        rows.append(f"## {name} ({crep['type']}, {W}x{H}, {crep['mm_per_px_at_car']:.4f} mm/px at the car, residual "
                    f"{crep['residual_px']:.2f} px, projection check {crep['projection_check_px']:.3f} px)")
        rows.append("")
        rows.append("| line | model | mode | p95 px | max px | p95 mm | max mm | verdict | worst traced samples (x, y, z mm) and model move |")
        rows.append("|---|---|---|---|---|---|---|---|---|")
        for n, s in crep["lines"].items():
            if s.get("compared"):
                drop = f", {s['samples_dropped']} samples dropped" if s.get("samples_dropped") else ""
                rows.append(f"| {n} | {s['model']} | {s['mode']}{drop} | {s['p95']:.2f} | {s['max']:.2f} | {s['p95_mm']:.3f} | "
                            f"{s['max_mm']:.3f} | {'PASS' if s['pass'] else 'FAIL: ' + '; '.join(s['why'])} | "
                            f"{_where_text(s.get('fail_regions')) or '-'} |")
            else:
                rows.append(f"| {n} | - | - | - | - | - | - | {'EXCLUDED' if s.get('excluded') else 'not compared'}: {s['why']} | - |")
        for n, s in crep["straightness"].items():
            rows.append(f"| {n} straightness | | | photo {s['photo_dev_px']:.2f} | model {_f(s['model_dev_px'], 2)} | "
                        f"photo {s['photo_dev_mm']:.3f} | model {_f(s.get('model_dev_mm'))} | "
                        f"{'-' if s['pass'] is None else ('PASS' if s['pass'] else 'FAIL')} | |")
        if not crep["lines"]:
            rows.append("| (no traced lines for this camera) | | | | | | | | |")
        rows.append("")
    codes = stamp_all(out, images)
    rep["stamp_codes"] = codes
    rep["images"] = [f"stamped/{p.name}" for p in images]
    rows.append("Images (stamped): " + ", ".join(rep["images"]))
    ncmp = sum(1 for c in rep["cameras"].values() for s in c["lines"].values() if s.get("compared"))
    rep["lines_compared"] = ncmp
    rows += ["", f"Lines compared: {ncmp}" + (" (no traced lines: renders and overlays only, nothing was judged)" if not ncmp else "")]
    return write_report(out, "compare.py views", rep, rows, failing)


def cmd_zebra(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    raw = out / "raw"
    specs, names = [], []
    for c in (a.cameras or []) + ["front34", "rear34", "side_persp"]:
        if c in BUILTINS:
            nm, sp = c, {"builtin": c}
        else:
            cj = json.loads(Path(c).read_text())
            nm, sp = re.sub(r"[^A-Za-z0-9_-]", "_", str(cj.get("view") or Path(c).stem)), {"json": cj}
        if nm in names:
            continue
        names.append(nm); sp["name"] = nm; specs.append(sp)
    res = run_worker(a.blend, {"cameras": specs, "render": "zebra", "out": str(raw), "samples": a.samples,
                               "res_scale": a.res_scale, "exclude": a.exclude}, raw)
    images, missing = [], []
    for nm in names:
        for kind in ("zebra", "glossy"):
            p = raw / f"{kind}_{nm}.png"
            (images if p.exists() else missing).append(p if p.exists() else f"{kind}_{nm}")
    renamed = []
    for p in images:
        q = out / p.name; q.write_bytes(p.read_bytes()); renamed.append(q)
    codes = stamp_all(out, renamed)
    rep = {"command": "zebra", "blend": str(a.blend), "cameras": names, "images": [f"stamped/{p.name}" for p in renamed],
           "stamp_codes": codes, "missing": missing}
    for cam in res["cameras"]:
        cam.pop("_check", None); n = cam.pop("_name")
        (raw / f"camera_{n}.json").write_text(json.dumps(cam, indent=1))
    rows = ["Zebra: emission stripes from the world reflection vector (bands of equal reflection elevation). "
            "Glossy: almost-black dark-green clear-coated paint under a studio gradient.", "",
            "| image | code |", "|---|---|"] + [f"| stamped/{k} | {v} |" for k, v in codes.items()]
    return write_report(out, "compare.py zebra", rep, rows, [str(m) for m in missing])


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(prog="compare.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract", help="extract model lines from a blend")
    e.add_argument("--blend", required=True); e.add_argument("--out", required=True)
    e.add_argument("--names", nargs="*"); e.add_argument("--mm-per-px", type=float, default=0.05)
    c = sub.add_parser("curves", help="3D model lines against reference curves")
    c.add_argument("--model", required=True); c.add_argument("--ref", required=True); c.add_argument("--out", required=True)
    v = sub.add_parser("views", help="silhouette and projected lines against traced lines per camera")
    v.add_argument("--blend", required=True); v.add_argument("--cameras", nargs="*")
    v.add_argument("--lines", nargs="*"); v.add_argument("--model-lines"); v.add_argument("--ref")
    v.add_argument("--mm-per-px", type=float, default=0.05); v.add_argument("--out", required=True)
    v.add_argument("--mode", choices=("symmetric", "one-sided"), default="symmetric",
                   help="symmetric (default) or one-sided: traced samples -> nearest model line only (partial traces); "
                        "a trace line's \"coverage\": \"partial\" | \"full\" overrides it per line")
    v.add_argument("--line-map", help="json that redirects trace lines to other / sliced model lines or the silhouette, "
                                      "or excludes them with a reason (see the views help above)")
    z = sub.add_parser("zebra", help="zebra and glossy renders")
    z.add_argument("--blend", required=True); z.add_argument("--cameras", nargs="*")
    z.add_argument("--samples", type=int, default=16); z.add_argument("--res-scale", type=int, default=100)
    z.add_argument("--out", required=True)
    for s in (e, v, z):
        s.add_argument("--exclude", default=EXCLUDE_DEFAULT, help="regex of object/collection names not rendered or measured")
    a = p.parse_args(argv)
    return {"extract": cmd_extract, "curves": cmd_curves, "views": cmd_views, "zebra": cmd_zebra}[a.cmd](a)


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1:][:1] == ["_worker"]:
        worker_main(sys.argv[sys.argv.index("--") + 2])
    else:
        sys.exit(main())
