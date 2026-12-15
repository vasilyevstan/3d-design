#!/usr/bin/env python3
"""G-edge and G-lamp (round 18, c2; rows per lead rulings L2.1.4 §4-§6, L2.3-a, L2.3-b): the bonnet front edge and the
front lamp outlines.

  face.py --blend F.blend --targets T.json --lamp-read lamp_read.json --out DIR [--camera CAM.json] [--lines LINES.json]
          [--controls --base-blend BASE.blend --ycs-neg-blend YCS2.blend]

Targets (T.json, finished-car mm): X_E, Z_E (edge plan x and height at the centre), y_in and r_c (lamp inner end at Z_E
and its corner radius: the frozen L/R plane means), YCS (the bonnet corner's construction start), X_IN (the lens's x at
its inner end), front_dv_u (the photo's bank, lead L2.1 ruling R2: dv(u) = a + b u px of the bonnet_front_edge trace minus
the projected level line (X_E, y, Z_E), subtracted from the trace and every photo mask polygon per column), and the fences
of the lamp re-read. A targets file with a non-empty `pending` list is not final.
Lamp re-read (lamp.py, lamp_read.json; refused when missing, made from another blend, or outside a fence): the lens top
T(|y|) = a + b |y|, and the corner y_c, z_c, y_e derived from y_in, r_c and T.
Construction C_f(|y|) (L2.3-a §2): Z_E to y_f; a fillet of radius 1.0 (centre (y_f, Z_E + 1.0)) tangent to the arc of
radius r_c + 0.45 about (y_c, z_c), that arc to y_c; T + 0.45 over [y_c, YCS].

G-edge, model space, `Bonnet skin` only (exact name). Per 0.5 mm y station over +-22.5 (compare.edge_sections):
x = frontmost section point (x < -55), z = the LIP: the lowest section point within 1.0 mm behind it, the photo-visible
lower boundary (L2.3-a §1); the top (highest within 1.0) is recorded, the lip's thickness belongs to G-print.
  span     |y| <= 9.0: z range <= 0.15, x range <= 0.30; centre witness (y 0): x = X_E +-0.15, lip z = Z_E +-0.15
  guard    lip front: at every station lowest within 0.3 >= lowest within 1.0 - 0.05 (a lower point behind the lip
           front is not the visible edge; fail closed)
  constr.  per side, every station with |y| in (9.0, YCS]: yz normal distance to C_f <= 0.15 (<= 0.35 within y_e +-0.8);
           a missing station FAILs
  monotone per side, z non-decreasing in |y| over [0, y_c] (0.02 noise allowance)
  band     per side over [y_c, YCS]: peak-to-peak of (z - T - 0.45) <= 0.15
  corner   per side over (YCS, 22.57]: max (z - T - 0.45) <= 0.15 (no overshoot)
  no bow   per side, lip station x non-decreasing in |y| over [0, 22.57] (every 0.5 step >= -0.02) (L2.3-a §9)
  G-plan   YCS_model (lamp.py line read) in [YCS + 0.20, YCS + 0.80]; build.py's recorded edge_plan y_c = the read's
           y_c +-0.10 (missing FAILs closed; L2.3-b). Recorded: the plan's ease start y_f, its end y_e = 2 y_in - y_f and
           y_f against C_f's fillet start (L2.3-d; build.py asserts the interval)
  photo-front, object masks by first-hit ray cast at the frozen camera (every rendered object is an occluder): per pixel
           column of the traced bonnet_front_edge, rays every 0.5 px over +-120 px: the lower end of the first `Bonnet
           skin` run lies within +-0.35 mm of the bank-corrected trace (+ = model higher; mm at the hit depth);
           peak-to-peak of those offsets <= 0.10 mm, over the columns mapped (plane X_E, Z_E) to |y| <= 9.0; the columns
           beyond are recorded (L2.3-a §10), with the 3D hit y at the trace's R and L ends (L2.3-d §2). A column
           without the skin FAILs.
  proxy    per side, at every trace column with a boundary: |lip station z (section at the boundary's y) - boundary z|
           <= 0.05: the model-space reading is the photo-visible edge (over the trace columns only, |y| <~ 11).
These rows certify the edge's yz shape against a photo-front outline re-read at the candidate's depth; they are not
depth-independent and do not stand for the owner's acceptance.
G-lamp:
  IoU      2 px grid: the lamp unit mask (headlamp, indicator, lamp surround, both top landings) with lamp_opening_R /
           lamp_opening_L >= 0.80; the Grille* mask with grille_opening >= 0.80; visible grille top in [Z_E - 0.45, Z_E]
  lens     model space, the exact-named lenses `R/L headlamp` (+ `R/L indicator` for the top), plane sections:
    top    per side, per 0.25 station over [y_c, 22.0], the highest lens z at that |y|: |z - T| <= 0.20, peak-to-peak <= 0.20
    circle per side, per 0.1 z level over [Z_E, T(y_c)], the headlamp's innermost |y|: normal distance to the circle
           (y_c, z_c, r_c) <= 0.20 (a level with no section within 0.20 below T(y_c) is above the lens: the top row
           governs it; lower, it FAILs)
    inner  per side, the headlamp's innermost |y| at z = Z_E = y_in +-0.30
    X_IN   per side, the headlamp's frontmost x at z = Z_E, |y| = y_in + 0.30: X_IN +-0.30. It certifies that the lens's
           inner end stands on the face; the photo-front depth stays open.
Projected-line numbers of the plan-review probe (reported, not gated): the 0.1 mm stations projected into the camera
minus the trace at 0.0277 mm/px (+ = model higher); peak-to-peak spread of the 0.5 mm stations; the y 0 and y 8 stations.
--controls (lead rulings L2.1.4 §8, L2.3-a §5/§9/§10, L2.3-b): the base blend must FAIL G-edge and G-lamp. A
synthetic candidate, its lip stations on C_f with the top 0.86 above (photo points: C_f projected at the trace columns'
y on the plane x = X_E) and its lens on T and on the circle, must PASS; the same stations read as tops must FAIL the
construction, proxy and centre-witness rows; C_f moved 1.0 inboard must FAIL the photo rows; the candidate's stations with
x at |y| 12 moved 0.3 forward must FAIL no-bow; a unit section with a flange 0.3 lower 0.8 behind the lip must FAIL the
guard (without it PASS); a build edge_plan y_c 0.3 off must FAIL (equal PASS); the `Bonnet skin` moved -0.40 z must
drop every lip station 0.40 +-0.01 and FAIL the centre witness. Also FAIL as required: that edge with +0.5 at |y| 3.5-4.5, shifted +0.6 in z, banked -0.0374 about y 0, with a level band at
z_LT + 0.45, with the r16 S-ramp from |y| y_in - r_c, or built with r_c 2.0; its lens raised 0.5, moved +1.0 in y, 0.5 aft
(X_IN) or with a level top at z_LT. On the candidate: both lamp units raised 0.5 or moved +1.0 in y (the inner-end row),
the lenses moved 0.5 aft (the X_IN row, whose reading must move +0.5 +-0.02), every skin triangle ahead of X_E + 1.5
deleted with a dummy (lowest point) on the centre witness, a photo lamp mask shifted 1 mm down; the YCS row on the lamp.py
read of the blend built with YCS + 2.0; lamp_read.json missing, stale or outside a fence must be refused. The YCS row on
the candidate's own read is recorded here; its positives are lamp.py --controls on the candidate's field (L2.3-b).
--guard ref/guard.json (c3 final ruling, Item 5): the protected-row delta roster against the frozen base report. Every
base row must be present once (stable ID: the row name with the numbers inside parentheses replaced by #); every
protected row must stay within its tolerance of the base value (central lip 0.01, the others 1e-4), or within the
authorised tolerance of a `changed` entry while its condition object exists, measured from the entry's own `base_value`
when it has one (ruling-i4c: the wiper entries against x66u; `hi` null = no upper bound, the recorded lens L photo-u cap).
The lip row is G-edge, the others G-lamp.
--drop-row ID (control only) removes that row before the guard; packet_check refuses a report made with it.
Exit 0 PASS (with --controls: every control as required), 1 FAIL, 2 tool error.
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import compare as C  # noqa: E402

REF = HERE.parent.parent / "ref"
LEAD_MM_PER_PX = 0.0277
# `headlamp wiper` is the blade only: the anchored names leave `<s> headlamp wiper arm` (arm + pivot) out (ruling-i4c §3)
GROUPS = {"lamp_opening_R": r"^R (headlamp|indicator|lamp surround|headlamp top landing|indicator top landing|headlamp wiper)$",
          "lamp_opening_L": r"^L (headlamp|indicator|lamp surround|headlamp top landing|indicator top landing|headlamp wiper)$",
          "grille_opening": r"^Grille( bar(\.\d+)?| oval)?$"}
TARGET_KEYS = ("X_E", "Z_E", "y_in", "r_c", "YCS", "X_IN", "front_dv_u", "z_LT_ref", "T_ref", "bottom_ref")
LAMP_UNIT = r"^[LR] (headlamp|indicator|lamp surround|lamp chin|headlamp top landing|indicator top landing)$"   # c2 L2.5 item 2: the chin is the surround's lower part, green
LENS = ("R headlamp", "L headlamp", "R indicator", "L indicator")
KEEP25 = LENS + tuple(f"{s} {n}" for s in "RL" for n in ("lamp surround", "lamp chin", "headlamp top landing",
                                                           "indicator top landing")) + ("Grille", "Grille bar", "Grille bar.001")
GAP = 0.45            # the edge stands GAP above the lens top (shut-line gap), lead L2.1.4 §4
SPAN_Y = 9.0          # level span |y| <= 9.0 (lead L2.1.4 §4)
CORNER_Y = 22.57      # the bonnet corner's finished half-width
FILLET = 1.0          # C_f: radius of the fillet between the level line and the offset arc (lead L2.3-a §2)
PROXY_TOL = 0.05      # |lip station z - photo mask boundary z| per trace column (lead L2.3-a §1)
BAND_PX, STEP_PX, GRID_PX = 120.0, 0.5, 2.0


# ------------------------------------------------------------------------------------------------------ Blender worker
def worker(job_path):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    job = json.loads(Path(job_path).read_text())
    dg = bpy.context.evaluated_depsgraph_get()
    body, _ = C._w_body(bpy, job["exclude"])
    names, T, M = [], [], []
    for o in body:
        t = C._w_tris(o, dg)
        if len(t):
            names.append(o.name); T.append(t); M.append(_w_tri_mats(o, dg))
    if C.BONNET_SKIN not in names:
        raise SystemExit(f"no rendered mesh named {C.BONNET_SKIN!r} (fail closed)")
    m = job.get("mutate")
    for op in (m or {}).get("ops", []):  # L2.5 controls: delete / dimple / extend named objects before the rays
        _w_mutate(op, names, T, M)
    if m and "ops" in m:
        m = {k: v for k, v in m.items() if k != "ops"} or None
    k = names.index(C.BONNET_SKIN)
    if m and "move" in m:  # control: named objects moved rigidly
        rx = re.compile(m["move"]["regex"])
        moved = [i for i, n in enumerate(names) if rx.search(n)]
        if not moved:
            raise SystemExit(f"move control: no object matches {m['move']['regex']!r}")
        for i in moved:
            T[i] = T[i] + np.asarray(m["move"]["d"], float)
        m = None
    if m:  # control: leading rows deleted, a dummy witness left at the centre
        t = T[k]
        t = t[t[:, :, 0].min(1) >= m["drop_x_below"]]
        c, h = np.asarray(m["dummy"], float), 0.3   # a vertical quad whose lowest point is the dummy (the lip reading)
        q = [c + (0, -h, 0), c + (0, h, 0), c + (0, h, 2 * h), c + (0, -h, 2 * h)]
        T[k] = np.concatenate([t, np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])])
    np.save(job["skin"], T[k])
    own = np.concatenate([np.full(len(t), i, np.int32) for i, t in enumerate(T)])
    mtab = sorted({x for mm in M for x in mm})
    tmat = np.concatenate([np.array([mtab.index(x) for x in mm], np.int32) for mm in M])
    TT = np.concatenate(T)
    bvh = BVHTree.FromPolygons(TT.reshape(-1, 3).tolist(), np.arange(len(TT) * 3).reshape(-1, 3).tolist())

    def cast(rays):
        obj = np.full(len(rays), -1, np.int32)
        pt = np.full((len(rays), 3), np.nan)
        mat = np.full(len(rays), -1, np.int32)
        for i, r in enumerate(rays.tolist()):
            loc, _, idx, _ = bvh.ray_cast(Vector(r[:3]), Vector(r[3:]))
            if loc is not None:
                obj[i] = own[idx]; pt[i] = loc; mat[i] = tmat[idx]
        return obj, pt, mat
    obj, pt, mat = cast(np.load(job["rays"]))
    np.save(job["obj"], obj); np.save(job["pt"], pt)
    wd = Path(job["result"]).parent
    np.save(wd / "mat.npy", mat)
    if job.get("xrays"):  # fixed extra ray sets (grille floor, chin interface): same scene, same BVH
        xo, xp, xm = cast(np.load(job["xrays"]))
        np.save(wd / "xobj.npy", xo); np.save(wd / "xpt.npy", xp); np.save(wd / "xmat.npy", xm)
    missing = []
    want = list(job.get("keep") or [])
    for rx in job.get("keep_rx") or []:
        r_ = re.compile(rx)
        want += [n for n in names if r_.search(n) and n not in want]
    for n in want:  # triangles of exact-named objects, after any mutation (the lens rows); a missing one is reported
        if n not in names:
            missing.append(n)
            np.save(str(wd / f"keep_{n.replace(' ', '_')}.npy"), np.zeros((0, 3, 3)))
            continue
        np.save(str(wd / f"keep_{n.replace(' ', '_')}.npy"), T[names.index(n)])
    bbox = {}
    for n in job.get("bbox", []):
        o = bpy.data.objects.get(n)
        if o is None:
            raise SystemExit(f"bbox: no object named {n!r} (fail closed)")
        c = [o.matrix_world @ Vector(q) for q in o.bound_box]
        bbox[n] = [[min(v[i] for v in c) for i in range(3)], [max(v[i] for v in c) for i in range(3)]]
    Path(job["result"]).write_text(json.dumps({"names": names, "bbox": bbox, "materials": mtab, "kept": want,
                                               "missing": missing}))


def _w_tri_mats(o, dg):
    """Material name per loop triangle, in _w_tris order (the print colour is the slot's material)."""
    eo = o.evaluated_get(dg)
    me = eo.to_mesh()
    try:
        me.calc_loop_triangles()
        if len(me.vertices) == 0 or len(me.loop_triangles) == 0:
            return []
        mi = np.empty(len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get("material_index", mi)
        slots = [s.material.name if s.material else "" for s in eo.material_slots] or [""]
        return [slots[min(i, len(slots) - 1)] for i in mi.tolist()]
    finally:
        eo.to_mesh_clear()


def _w_mutate(op, names, T, M):
    """L2.5 control mutations on the triangle soups (a shared vertex moves by the same amount in every triangle, so a
    closed part stays closed). delete: drop the named objects. dimple: front-face vertices of the named objects within r
    (y-z) of (y, z) move aft by depth*(1-(d/r)^2). extend: vertices at |y| >= y0 move outboard by d. relabel: no-op here."""
    rx = re.compile(op["regex"])
    hit = [i for i, n in enumerate(names) if rx.search(n)]
    if not hit:
        raise SystemExit(f"mutate {op['op']}: no object matches {op['regex']!r}")
    if op["op"] == "delete":
        for i in sorted(hit, reverse=True):
            del names[i], T[i], M[i]
        return
    for i in hit:
        t = T[i].copy()
        P = t.reshape(-1, 3)
        if op["op"] == "dimple":
            yc, zc, r, dep = op["y"], op["z"], op["r"], op["depth"]
            d = np.hypot(P[:, 1] - yc, P[:, 2] - zc)
            near = d < r
            if not near.any():  # the nearest vertex, if none lies within
                near = d == d.min()
            xf = P[near, 0].min()
            front = near & (P[:, 0] <= xf + op.get("front_band", 0.2))
            P[front, 0] += dep * np.clip(1 - (d[front] / r) ** 2, 0, 1)
        elif op["op"] == "extend":
            s = np.sign(op["y0"])
            out = s * P[:, 1] >= abs(op["y0"])
            P[out, 1] += s * op["d"]
        elif op["op"] == "clamp":   # L2.5-a D-a2: the outer end cut back, |y| > max|y| - cut set to max|y| - cut
            ay = np.abs(P[:, 1]); lim = ay.max() - op["cut"]
            P[ay > lim, 1] = np.sign(P[ay > lim, 1]) * lim
        else:
            raise SystemExit(f"mutate: unknown op {op['op']!r}")
        T[i] = P.reshape(-1, 3, 3)


def run_worker(blend, out, rays, mutate=None, tag="main", bbox=None, keep=None, exclude=None, keep_rx=None, xrays=None):
    w = Path(out) / f"worker_{tag}"
    w.mkdir(parents=True, exist_ok=True)
    np.save(w / "rays.npy", rays)
    job = {"exclude": exclude or C.EXCLUDE_DEFAULT, "rays": str(w / "rays.npy"), "skin": str(w / "skin.npy"),
           "obj": str(w / "obj.npy"), "pt": str(w / "pt.npy"), "result": str(w / "result.json"), "mutate": mutate,
           "bbox": list(bbox or []), "keep": list(keep or []), "keep_rx": list(keep_rx or [])}
    if xrays is not None:
        np.save(w / "xrays.npy", xrays)
        job["xrays"] = str(w / "xrays.npy")
    (w / "job.json").write_text(json.dumps(job))
    cmd = [C.BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", str(HERE), "--", "_worker",
           str(w / "job.json")]
    p = subprocess.run(cmd, capture_output=True, text=True)
    (w / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not (w / "result.json").exists():
        sys.stderr.write((p.stdout + p.stderr)[-3000:])
        C.die(f"face.py: Blender worker failed (exit {p.returncode}); log {w / 'blender.log'}")
    names = json.loads((w / "result.json").read_text())["names"]
    return names, np.load(w / "skin.npy"), np.load(w / "obj.npy"), np.load(w / "pt.npy")


# ------------------------------------------------------------------------------------------------------- camera maths
def rays_for(cam, uv):
    if cam["type"] != "PERSP":
        C.die("face.py needs a perspective photo camera")
    R = C.quat_to_mat(cam["rotation_quat_wxyz"])
    k, (vf, _) = C.px_scale(cam), C._fit(cam)
    xl = (uv[:, 0] - cam["width"] / 2 + cam.get("shift_x", 0.0) * vf) / k
    yl = (cam["height"] / 2 - uv[:, 1] + cam.get("shift_y", 0.0) * vf) / k
    with np.errstate(all="ignore"):  # numpy/Accelerate raises spurious matmul warnings on macOS
        d = np.column_stack([xl, yl, -np.ones(len(uv))]) @ R.T
    d /= np.linalg.norm(d, axis=1)[:, None]
    return np.column_stack([np.broadcast_to(np.asarray(cam["location"], float), d.shape), d])


def on_plane_x(cam, uv, x0):
    r = rays_for(cam, uv)
    s = (x0 - r[:, 0]) / r[:, 3]
    return r[:, :3] + r[:, 3:] * s[:, None]


def inside_poly(P, poly):
    x, y = P[:, 0], P[:, 1]
    ins = np.zeros(len(P), bool)
    for (x1, y1), (x2, y2) in zip(poly, np.roll(poly, -1, axis=0)):
        c = (y1 > y) != (y2 > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
        ins ^= c & (x < xi)
    return ins


def depth_of(cam, P):
    return C.project(cam, P)[1]


def level_line(cam, t, u):
    """(X_E, y, Z_E) points whose projections fall on the image columns u, and their projected v."""
    ys = np.arange(-30, 30.0001, 0.01)
    uv, _ = C.project(cam, np.column_stack([np.full(len(ys), t["X_E"]), ys, np.full(len(ys), t["Z_E"])]))
    s = np.argsort(uv[:, 0])
    y = np.interp(u, uv[s, 0], ys[s])
    return np.column_stack([np.full(len(u), t["X_E"]), y, np.full(len(u), t["Z_E"])]), np.interp(u, uv[s, 0], uv[s, 1])


def front_dv(cam, t, tu, tv):
    """Lead L2.1 ruling R2: the photo-front image is banked (dz/dy -0.0374, a registration property, not the car's).
    dv(u) = linear fit over the bonnet_front_edge trace of (trace v - projected v of the level line (X_E, y, Z_E)), px.
    It is recomputed here and must equal the value recorded in the targets (fail closed if they disagree)."""
    _, vl = level_line(cam, t, tu)
    b, a = np.polyfit(tu, tv - vl, 1)
    rec = t["front_dv_u"]
    for u in (tu.min(), tu.max()):
        if abs((a + b * u) - (rec["a_px"] + rec["b_px_per_px"] * u)) > 1e-3:
            C.die(f"front_dv_u in the targets disagrees with the trace and X_E/Z_E at u {u:.0f} (recompute the targets)")
    return lambda u: a + b * np.asarray(u, float)


# ------------------------------------------------------------------------------------------------------------- checks
def T_of(rd, y):
    return rd["T"]["a"] + rd["T"]["b"] * np.asarray(y, float)


def construction(t, rd, step=0.005, fillet=FILLET):
    """C_f(|y|) as a dense (|y|, z) polyline: Z_E to y_f, a fillet of radius `fillet` (centre (y_f, Z_E + fillet),
    tangent to the arc), the arc r_c + 0.45 about (y_c, z_c) to y_c, T + 0.45 to YCS. fillet 0: the sharp C (y_f = y_e)."""
    ye, yc, zc, R, ZE = rd["y_e"], rd["y_c"], rd["z_c"], t["r_c"] + GAP, t["Z_E"]
    parts = []
    if fillet:
        Rf, h = R + fillet, ZE + fillet - zc
        if h >= Rf:
            C.die(f"construction: no fillet of radius {fillet} fits (Z_E + {fillet} - z_c {h:.3f} >= {Rf:.3f})")
        yf = yc - math.sqrt(Rf * Rf - h * h)
        ux, uz = (yf - yc) / Rf, h / Rf
        q0 = math.atan2(uz, ux)
        y1 = np.arange(0.0, yf, step)
        parts.append(np.column_stack([y1, np.full(len(y1), ZE)]))
        a1 = math.atan2(-uz, -ux)
        f = np.linspace(-math.pi / 2, a1, max(2, math.ceil(fillet * abs(a1 + math.pi / 2) / step)))
        parts.append(np.column_stack([yf + fillet * np.cos(f), ZE + fillet + fillet * np.sin(f)]))
    else:
        y1 = np.arange(0.0, ye, step)
        parts.append(np.column_stack([y1, np.full(len(y1), ZE)]))
        q0 = math.atan2(ZE - zc, ye - yc)
    q = np.linspace(q0, math.pi / 2, max(2, math.ceil(R * abs(math.pi / 2 - q0) / step)))
    parts.append(np.column_stack([yc + R * np.cos(q), zc + R * np.sin(q)]))
    y3 = np.arange(yc, t["YCS"] + step, step)
    parts.append(np.column_stack([y3, T_of(rd, y3) + GAP]))
    return np.vstack(parts)


def c_f(t, rd, ay, fillet=FILLET):
    """z of C_f at |y| (T + 0.45 past YCS)."""
    Cp = construction(t, rd, fillet=fillet)
    ay = np.asarray(ay, float)
    return np.where(ay <= t["YCS"], np.interp(ay, Cp[:, 0], Cp[:, 1]), T_of(rd, ay) + GAP)


def stations(skin, ys):
    """Lip stations (lead L2.3-a §1): rows [x_front, y, lip z (lowest within 1.0 behind), top z (recorded), lowest within 0.3]."""
    r = np.array([p for p in C.edge_sections(skin, ys) if p])
    return r[:, [0, 1, 3, 2, 4]] if len(r) else r.reshape(0, 5)


def model_checks(st, t, rd):
    """st: (N,5) stations (x, y, lip z, top z, lowest within 0.3) with y on the 0.5 mm grid (a 3-column st has no
    lip-front guard row); rd: the lamp re-read. Returns (rows, failures)."""
    rows, bad = [], []
    ay = np.abs(st[:, 1])
    a = st[ay <= SPAN_Y + 1e-9]
    need = np.round(np.arange(-SPAN_Y, SPAN_Y + 1e-9, 0.5), 3)
    missing = sorted(set(np.round(need, 3)) - set(np.round(a[:, 1], 3)))
    if missing:
        bad.append(f"span stations missing at y {missing[:6]}")
    zr, xr = float(np.ptp(a[:, 2])), float(np.ptp(a[:, 0]))
    c = st[np.argmin(np.abs(st[:, 1]))]
    rows.append((f"span |y| <= {SPAN_Y} z range", zr, "<= 0.15", zr <= 0.15))
    rows.append((f"span |y| <= {SPAN_Y} x range", xr, "<= 0.30", xr <= 0.30))
    rows.append(("centre x - X_E", c[0] - t["X_E"], "+-0.15", abs(c[0] - t["X_E"]) <= 0.15))
    # Gated again (lead L2.3-a §1): the stations read the lip bottom, the photo-visible boundary Z_E is measured on.
    rows.append(("centre lip z - Z_E", c[2] - t["Z_E"], "+-0.15", abs(c[2] - t["Z_E"]) <= 0.15))
    if st.shape[1] >= 5:
        g = float((st[:, 4] - st[:, 2]).max())
        rows.append(("lip-front guard: max (lowest within 0.3 - lowest within 1.0)", g, "<= 0.05", g <= 0.05))
        th = st[:, 3] - st[:, 2]
        rows.append(("top - lip over every station, min (recorded; G-print judges the lip)", float(th.min()), "recorded", None))
        rows.append(("top - lip over every station, max (recorded)", float(th.max()), "recorded", None))
    Cp = construction(t, rd)
    yc, ycs = rd["y_c"], t["YCS"]
    for side, sg in (("R", 1), ("L", -1)):
        S = st[sg * st[:, 1] >= -1e-9]
        S = S[np.argsort(sg * S[:, 1])]
        y, z = sg * S[:, 1], S[:, 2]
        need = np.round(np.arange(SPAN_Y + 0.5, ycs + 1e-9, 0.5), 3)
        miss = sorted(set(need) - set(np.round(y, 3)))
        if miss:
            bad.append(f"construction {side}: stations missing at |y| {miss[:6]}")
        k = (y > SPAN_Y + 1e-9) & (y <= ycs + 1e-9)
        d = np.array([np.hypot(Cp[:, 0] - yy, Cp[:, 1] - zz).min() for yy, zz in zip(y[k], z[k])])
        tol = np.where(np.abs(y[k] - rd["y_e"]) <= 0.8, 0.35, 0.15)
        worst = float((d - tol).max()) if len(d) else float("nan")
        rows.append((f"construction {side}: max (normal distance to C_f - tol), tol 0.15 (0.35 within y_e +-0.8)", worst,
                     "<= 0", bool(len(d)) and not miss and worst <= 0.0))
        m = y <= yc + 1e-9
        dz = float(np.diff(z[m]).min()) if m.sum() >= 2 else float("nan")
        rows.append((f"monotone {side}: smallest step over [0, y_c]", dz, ">= -0.02", dz >= -0.02))
        b = (y >= yc - 1e-9) & (y <= ycs + 1e-9)
        r = z[b] - T_of(rd, y[b]) - GAP
        pb = float(np.ptp(r)) if len(r) else float("nan")
        rows.append((f"band {side}: ptp(z - T - 0.45) over [y_c, YCS]", pb, "<= 0.15", bool(len(r)) and pb <= 0.15))
        cr = (y > ycs + 1e-9) & (y <= CORNER_Y)
        if cr.any():
            ov = float((z[cr] - T_of(rd, y[cr]) - GAP).max())
            rows.append((f"corner {side}: max (z - T - 0.45) over (YCS, {CORNER_Y}]", ov, "<= 0.15", ov <= 0.15))
        nb = (y >= -1e-9) & (y <= CORNER_Y)
        xs = S[nb, 0]
        dxm = float(np.diff(xs).min()) if nb.sum() >= 2 else float("nan")
        rows.append((f"no bow {side}: smallest x step over |y| [0, {CORNER_Y}]", dxm, ">= -0.02", dxm >= -0.02))
    rows += ycs_rows(t, rd) + plan_rows(rd, t)
    bad += [r[0] for r in rows if r[3] is not None and not r[3]]
    return rows, bad


def ycs_rows(t, rd):
    lo, hi = t["YCS"] + 0.20, t["YCS"] + 0.80
    v = float(rd["YCS_model"])
    why = (rd.get("ycs_fit") or {}).get("why")
    return [(f"G-plan: YCS_model in [YCS + 0.20, YCS + 0.80]" + (f" ({why})" if why else ""), v, f"in [{lo:.2f}, {hi:.2f}]",
             lo <= v <= hi)]


def plan_rows(rd, t=None):
    """L2.3-b §1.2 as amended by L2.3-d §1.2: build.py's recorded edge_plan y_c = the read's y_c +-0.10 (missing FAILs
    closed). Recorded: the plan's ease start y_f and end y_e (= 2 y_in - y_f), and y_f against C_f's fillet start."""
    ep = rd.get("edge_plan") or {}
    v = float(ep["y_c"]) - rd["y_c"] if "y_c" in ep else float("nan")
    rows = [("G-plan: build edge_plan y_c - read y_c" + ("" if ep else " (no edge_plan recorded in the blend)"), v, "+-0.10",
             abs(v) <= 0.10)]
    for k, what in (("y_f", "ease start y_f"), ("y_e", "ease end y_e = 2 y_in - y_f"), ("y_c", "y_c")):
        if k in ep:
            rows.append((f"G-plan: build edge_plan {what} (recorded)", float(ep[k]), "recorded", None))
    if t is not None and "y_f" in ep:
        Rf, h = t["r_c"] + GAP + FILLET, t["Z_E"] + FILLET - rd["z_c"]
        if h < Rf:
            rows.append(("G-plan: build edge_plan y_f - C_f fillet start (recorded)",
                         float(ep["y_f"]) - (rd["y_c"] - math.sqrt(Rf * Rf - h * h)), "recorded", None))
    return rows


def proxy_rows(y, zs, zb):
    """L2.3-a §1 proxy: per trace column with a mask boundary, |lip station z at that y - boundary z| <= 0.05, per side."""
    rows = []
    for side, k in (("R", y >= 0), ("L", y < 0)):
        d = np.abs(np.asarray(zs)[k] - np.asarray(zb)[k])
        v = float(d.max()) if len(d) else float("nan")
        rows.append((f"proxy {side}: max |lip station z - photo mask boundary z| over the trace columns", v,
                     f"<= {PROXY_TOL}", bool(len(d)) and v <= PROXY_TOL))
    return rows


def plane_segments(T, axis, val):
    """(M, 2, 3) segments where the triangles T cross the plane axis = val."""
    d = T[:, :, axis] - val
    P = np.full((len(T), 3, 3), np.nan)
    for e, (a, b) in enumerate(((0, 1), (1, 2), (2, 0))):
        m = (d[:, a] * d[:, b] < 0) | ((d[:, a] == 0) & (d[:, b] != 0))
        s = d[m, a] / (d[m, a] - d[m, b])
        P[m, e] = T[m, a] + (T[m, b] - T[m, a]) * s[:, None]
    Q = P[(~np.isnan(P[:, :, 0])).sum(1) == 2]
    return Q[~np.isnan(Q[:, :, 0])].reshape(-1, 2, 3)


def lens_measure(lens, t, rd):
    """Per side, from the exact-named lens triangles: the top z per 0.25 station over [y_c, 22.0] (headlamp + indicator,
    plane y), the headlamp's innermost |y| per 0.1 z level over [Z_E, T(y_c)] and at Z_E (plane z), and its frontmost x
    at z Z_E, |y| y_in + 0.30."""
    sec = lambda T, ax, v: C.section_points(T, ax, v, T[:, :, ax].min(1), T[:, :, ax].max(1))
    ys = np.round(np.arange(math.ceil(rd["y_c"] * 4) / 4, 22.0 + 1e-9, 0.25), 3)
    zs = (np.asarray(rd["circle_zs"]) if "circle_zs" in rd   # L2.5-a D-a3: fixed stations
          else np.round(np.arange(t["Z_E"], float(T_of(rd, rd["y_c"])) + 1e-9, 0.1), 3))
    out = {}
    for side, s in (("R", 1), ("L", -1)):
        H = lens[f"{side} headlamp"]
        U = np.concatenate([H, lens[f"{side} indicator"]])
        top = []
        for y in ys:
            p = sec(U, 1, s * y)
            top.append(float(p[:, 2].max()) if len(p) else None)
        inner = []
        for z in list(zs) + [t["Z_E"]]:
            p = sec(H, 2, z)
            p = p[s * p[:, 1] > 0]
            inner.append(float(np.abs(p[:, 1]).min()) if len(p) else None)
        g = plane_segments(H, 2, t["Z_E"])
        yq = s * (t["y_in"] + 0.30)
        da, db = g[:, 0, 1] - yq, g[:, 1, 1] - yq
        m = (da * db <= 0) & (da != db)
        x = g[m, 0, 0] + (g[m, 1, 0] - g[m, 0, 0]) * (da[m] / (da[m] - db[m]))
        out[side] = {"top_y": ys.tolist(), "top_z": top, "inner_z": zs.tolist(), "inner_y": inner[:-1],
                     "y_in": inner[-1], "x_in": float(x.min()) if len(x) else None}
    return out


def lens_rows(meas, t, rd):
    """G-lamp lens rows (lead L2.1.4 §3, §5). Returns (rows, failures)."""
    rows = []
    yc, zc, r = rd.get("circle", (rd["y_c"], rd["z_c"], t["r_c"]))
    ztop = float(T_of(rd, rd["y_c"]))
    for side in "RL":
        m = meas[side]
        miss = [y for y, z in zip(m["top_y"], m["top_z"]) if z is None]
        d = np.array([z - float(T_of(rd, y)) for y, z in zip(m["top_y"], m["top_z"]) if z is not None])
        dev = float(np.abs(d).max()) if len(d) else float("nan")
        pp = float(np.ptp(d)) if len(d) else float("nan")
        rows.append((f"lens top {side}: max |z - T| over [y_c, 22.0]" + (f" ({len(miss)} stations empty)" if miss else ""),
                     dev, "<= 0.20", bool(len(d)) and not miss and dev <= 0.20))
        rows.append((f"lens top {side}: ptp(z - T)", pp, "<= 0.20", bool(len(d)) and pp <= 0.20))
        dist, low = [], []
        for z, yi in zip(m["inner_z"], m["inner_y"]):
            if yi is None:
                if z < ztop - 0.20:
                    low.append(z)
                continue
            dist.append(abs(math.hypot(yi - yc, z - zc) - r))
        dv_ = float(max(dist)) if dist else float("nan")
        rows.append((f"lens inner end {side}: max normal distance to the circle (y_c, z_c, r_c)"
                     + (f" ({len(low)} levels empty)" if low else ""), dv_, "<= 0.20",
                     bool(dist) and not low and dv_ <= 0.20))
        if "read" in rd:   # L2.5-a D-a3: the candidate's own lamp re-read, recorded beside the frozen rows
            q = rd["read"]
            dq = [z - float(T_of(q, y)) for y, z in zip(m["top_y"], m["top_z"]) if z is not None]
            rows.append((f"lens top {side}: max |z - T| vs the candidate's lamp re-read (recorded)",
                         float(np.abs(dq).max()) if dq else float("nan"), "recorded", None))
        yi = m["y_in"]
        rows.append((f"lens inner end |y| at Z_E - y_in ({side} headlamp section)", float("nan") if yi is None else yi - t["y_in"],
                     "+-0.30", yi is not None and abs(yi - t["y_in"]) <= 0.30))
        xi = m["x_in"]
        rows.append((f"X_IN {side}: frontmost x at Z_E, |y| y_in + 0.30 - X_IN", float("nan") if xi is None else xi - t["X_IN"],
                     "+-0.30", xi is not None and abs(xi - t["X_IN"]) <= 0.30))
    return rows, [r_[0] for r_ in rows if r_[3] is not None and not r_[3]]


def column_y(cam, t, u):
    """|y| of image columns u mapped on the plane x = X_E at Z_E (the level line), the photo rows' |y| (lead L2.3-a §10)."""
    return np.abs(level_line(cam, t, np.asarray(u, float))[0][:, 1])


def photo_edge_checks(cam, tu, tv, buv, depth, ay=None):
    """buv: (N,2) boundary points (nan where missing) per trace column; depth per point; tv is the bank-corrected trace;
    ay: the columns' mapped |y| (column_y). The offset rows read |y| <= SPAN_Y; the columns beyond are recorded."""
    rows, bad = [], []
    miss = np.isnan(buv[:, 1])
    if miss.any():
        bad.append(f"{int(miss.sum())} trace columns without a `Bonnet skin` boundary")
    ok = ~miss
    mmpp = np.array([C.mm_per_px(cam, d) for d in depth[ok]])
    off_all = (np.interp(buv[ok, 0], tu, tv) - buv[ok, 1]) * mmpp
    inner = np.ones(len(off_all), bool) if ay is None else np.asarray(ay)[ok] <= SPAN_Y + 1e-9
    if ay is not None and (~inner).any():
        rows.append((f"photo edge offset max beyond |y| {SPAN_Y} (recorded, {int((~inner).sum())} columns)",
                     float(np.abs(off_all[~inner]).max()), "recorded", None))
    off = off_all[inner]
    mmpp = mmpp[inner]
    spread = float(np.ptp(off)) if ok.sum() >= 2 else float("inf")
    rows.append(("photo edge offset min (bank-corrected)", float(off.min()) if len(off) else float("nan"), ">= -0.35",
                 bool(len(off)) and off.min() >= -0.35))
    rows.append(("photo edge offset max (bank-corrected)", float(off.max()) if len(off) else float("nan"), "<= +0.35",
                 bool(len(off)) and off.max() <= 0.35))
    rows.append(("photo edge spread (peak-to-peak of the corrected offsets)", spread, "<= 0.10", spread <= 0.10))
    if inner.sum() >= 2:
        rows.append(("boundary straightness in the image (recorded)", C.line_spread(buv[ok][inner]) * float(np.median(mmpp)),
                     "recorded", None))
    bad += [r[0] for r in rows if r[3] is not None and not r[3]]
    return rows, bad, off_all


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0


# --------------------------------------------------------------------------------------------------------- main parts
def build_rays(cam, L, t):
    tr = np.asarray(L["bonnet_front_edge"]["pts"], float)
    o = np.argsort(tr[:, 0])
    tu, tv_raw = tr[o, 0], tr[o, 1]
    dv = front_dv(cam, t, tu, tv_raw)
    tv = tv_raw - dv(tu)
    cols = np.arange(math.floor(tu.min()) + 0.5, tu.max(), 1.0)
    cols = cols[cols >= tu.min()]
    off = np.arange(-BAND_PX, BAND_PX + 1e-9, STEP_PX)
    edge_uv = np.column_stack([np.repeat(cols, len(off)), (np.interp(cols, tu, tv)[:, None] + off[None]).ravel()])
    grids = {}
    for n in GROUPS:
        P = np.asarray(L[n]["pts"], float).copy()
        P[:, 1] -= dv(P[:, 0])  # the same per-column correction, extended linearly over the lamp span (R2)
        lo, hi = P.min(0), P.max(0)
        mg = max(80.0, 0.3 * float((hi - lo).max()))
        ex = GRID_PX * math.ceil(mg / GRID_PX)   # c2: the leaned-back lamp landing reached past mg; the grid grows by whole steps, same lattice
        gu = np.arange(math.floor(lo[0] - mg) + 1.0 - ex, hi[0] + mg + ex, GRID_PX)
        gv = np.arange(math.floor(lo[1] - mg) + 1.0 - ex, hi[1] + mg + ex, GRID_PX)
        U, V = np.meshgrid(gu, gv)
        grids[n] = {"uv": np.column_stack([U.ravel(), V.ravel()]), "shape": U.shape, "poly": P}
    uv = np.vstack([edge_uv] + [g["uv"] for g in grids.values()])
    return tu, tv, cols, len(off), edge_uv, grids, uv, tv_raw


def edge_boundary(cols, nper, edge_uv, obj, pt, skin_i):
    E = obj[: len(edge_uv)].reshape(len(cols), nper) == skin_i
    P = pt[: len(edge_uv)].reshape(len(cols), nper, 3)
    V = edge_uv[:, 1].reshape(len(cols), nper)
    buv, b3 = np.full((len(cols), 2), np.nan), np.full((len(cols), 3), np.nan)
    buv[:, 0] = cols
    for i in range(len(cols)):
        idx = np.flatnonzero(E[i])
        if not len(idx):
            continue
        j = idx[0]
        while j + 1 < nper and E[i, j + 1]:
            j += 1
        buv[i, 1] = V[i, j] + STEP_PX / 2
        b3[i] = P[i, j]
    return buv, b3


def lamp_checks(cam, grids, names, obj, pt, start, t, shift_px=None):
    rows, bad, masks = [], [], {}
    for n, g in grids.items():
        rx = re.compile(GROUPS[n])
        ids = [i for i, nm in enumerate(names) if rx.search(nm)]
        if not ids:
            C.die(f"{n}: no object matches {GROUPS[n]} (fail closed)")
        m = len(g["uv"])
        o, p = obj[start: start + m], pt[start: start + m]
        start += m
        mod = np.isin(o, ids).reshape(g["shape"])
        if mod[0].any() or mod[-1].any() or mod[:, 0].any() or mod[:, -1].any():
            C.die(f"{n}: model mask touches the grid border; widen the grid")
        ph = inside_poly(g["uv"], g["poly"]).reshape(g["shape"])
        if shift_px is not None:
            ph2 = inside_poly(g["uv"] - [0, shift_px], g["poly"]).reshape(g["shape"])
            masks[n] = (iou(ph, ph), iou(ph2, ph))
            continue
        v = iou(mod, ph)
        rows.append((f"IoU {n} (unit, recorded; L2.5 item 6)", v, "recorded", None))
        P = p.reshape(g["shape"] + (3,))
        zc = np.where(mod, P[..., 2], -np.inf).max(0)
        cu = np.flatnonzero(np.isfinite(zc))
        if n == "grille_opening" and len(cu):  # the lamp tops are the lens rows (lead L2.1.4 §5)
            a, b = cu.min(), cu.max()
            mid = cu[(cu >= a + 0.2 * (b - a)) & (cu <= b - 0.2 * (b - a))]
            top = float(np.median(zc[mid]))
            rows.append(("grille top z - Z_E", top - t["Z_E"], "in [-0.45, 0]", -0.45 <= top - t["Z_E"] <= 0.0))
        masks[n] = (mod, ph)
    bad += [r[0] for r in rows if r[3] is not None and not r[3]]
    return rows, bad, masks


def projected_line_numbers(cam, skin, tu, tv):
    out = {}
    F = np.array([p for p in C.edge_stations(skin, np.round(np.arange(-10, 10.0001, 0.1), 3), "lip") if p])
    uv, _ = C.project(cam, F)
    inn = (uv[:, 0] >= tu.min()) & (uv[:, 0] <= tu.max())
    d = (np.interp(uv[inn, 0], tu, tv) - uv[inn, 1]) * LEAD_MM_PER_PX
    Y = F[inn, 1]
    near = int(np.argmax(Y))
    out["offset_centre_y_le_2"] = [float(d[np.abs(Y) <= 2].min()), float(d[np.abs(Y) <= 2].max())]
    out["offset_y_+6"] = float(d[np.argmin(np.abs(Y - 6))])
    out["offset_near_jamb"] = {"y": float(Y[near]), "mm": float(d[near])}
    H = np.array([p for p in C.edge_stations(skin, np.round(np.arange(-10, 10.0001, 0.5), 3), "lip") if p])
    uh, _ = C.project(cam, H)
    ih = (uh[:, 0] >= tu.min()) & (uh[:, 0] <= tu.max())
    out["spread_0.5mm_stations"] = C.line_spread(uh[ih]) * LEAD_MM_PER_PX
    S = np.array([p for p in C.edge_stations(skin, np.round(np.arange(0, 8.0001, 0.5), 3), "lip") if p])
    out["y0_row"], out["y8_row"] = S[0].round(4).tolist(), S[-1].round(4).tolist()
    out["y0_to_y8_endpoint_diff_xz"] = [float(abs(S[-1, 0] - S[0, 0])), float(abs(S[-1, 2] - S[0, 2]))]
    out["y0..8_range_xz"] = [float(np.ptp(S[:, 0])), float(np.ptp(S[:, 2]))]
    out["mm_per_px"] = LEAD_MM_PER_PX
    return out


def evaluate(blend, out, cam, L, t, rd, tag="main", mutate=None, rays=None, relabel=0, unsplit_ref=None):
    import face_l25 as L25
    tu, tv, cols, nper, edge_uv, grids, uv, _ = rays or build_rays(cam, L, t)
    xr, xmeta = L25.xrays()
    names, skin, obj, pt = run_worker(blend, out, rays_for(cam, uv), mutate, tag, keep=KEEP25, keep_rx=L25.KEEP_RX, xrays=xr)
    w = Path(out) / f"worker_{tag}"
    res = json.loads((w / "result.json").read_text())
    K = {n: np.load(w / f"keep_{n.replace(' ', '_')}.npy") for n in res["kept"]}
    lens = {n: K[n] for n in LENS}
    st = stations(skin, np.round(np.arange(-22.5, 22.5001, 0.5), 3))
    r1, b1 = model_checks(st, t, rd)
    buv, b3 = edge_boundary(cols, nper, edge_uv, obj, pt, names.index(C.BONNET_SKIN))
    dep = np.where(np.isnan(b3[:, 0]), np.nan, depth_of(cam, np.nan_to_num(b3)))
    r2, b2, off = photo_edge_checks(cam, tu, tv, buv, dep, column_y(cam, t, buv[:, 0]))
    hb = ~np.isnan(b3[:, 0])
    if hb.any():
        ju = np.where(hb)[0][np.argsort(buv[hb, 0])]
        for side, j in (("R", ju[0]), ("L", ju[-1])):
            r2.append((f"photo edge trace {side} end: 3D hit y (recorded, L2.3-d §2; u {buv[j, 0]:.0f})",
                       float(b3[j, 1]), "recorded", None))
    sec = C.edge_sections(skin, b3[hb, 1])
    zs = np.array([np.nan if q is None else q[3] for q in sec])
    rp = proxy_rows(b3[hb, 1], zs, b3[hb, 2])
    r2, b2 = r2 + rp, b2 + [r[0] for r in rp if not r[3]]
    r3, b3_, masks = lamp_checks(cam, grids, names, obj, pt, len(edge_uv), t)
    rd0 = L25.frozen_read(rd)
    meas = lens_measure(lens, t, rd0)
    r4, b4 = lens_rows(meas, t, rd0)
    ctx = {"K": K, "names": names, "obj": obj, "pt": pt, "mat": np.load(w / "mat.npy"), "mtab": res["materials"],
           "xobj": np.load(w / "xobj.npy"), "xpt": np.load(w / "xpt.npy"), "xmat": np.load(w / "xmat.npy"), "xmeta": xmeta, "grids": grids,
           "slices": L25.grid_slices(grids, len(edge_uv)), "inside_poly": inside_poly, "iou": iou, "cam": cam, "t": t,
           "rd": rd0, "T_of": T_of, "skin": skin, "meas": meas, "missing": res["missing"], "groups": GROUPS}
    r5, rec5 = L25.evaluate_l25(ctx, L25.load_frozen(), relabel, unsplit_ref)
    b5 = [r_[0] for r_ in r5 if r_[3] is not None and not r_[3]]
    return {"rows": r1 + r2 + r3 + r4 + r5, "edge_bad": b1 + b2, "lamp_bad": b3_ + b4 + b5, "stations": st, "buv": buv,
            "b3": b3, "off": off, "masks": masks, "skin": skin, "grids": grids, "tu": tu, "tv": tv,
            "names": names, "obj": obj, "pt": pt, "edge_n": len(edge_uv), "lens": meas, "l25": rec5, "ctx": ctx}


def synthetic(cam, t, rd, cols, dy=0.0):
    """A candidate on the targets: lip stations on C_f at x = X_E (T + 0.45 past YCS), the top 0.86 above, its photo
    points C_f projected from (X_E, y, C_f(|y|)) at the trace columns' y (lead L2.3-a §10); lens top on T, inner end on
    the circle, X_IN on its target. dy: C_f (y_e and the fillet) moved dy inboard."""
    ys = np.round(np.arange(-22.5, 22.5001, 0.5), 3)
    z = c_f(t, rd, np.abs(ys) + dy)
    st = np.column_stack([np.full(len(ys), t["X_E"]), ys, z, z + 0.86, z])
    P, _ = level_line(cam, t, cols)
    P[:, 2] = c_f(t, rd, np.abs(P[:, 1]) + dy)
    return st, P, synthetic_lens(t, rd)


def synthetic_lens(t, rd, r_c=None):
    yc, zc, r = rd["y_c"], rd["z_c"], t["r_c"] if r_c is None else r_c
    ys = np.round(np.arange(math.ceil(rd["y_c"] * 4) / 4, 22.0 + 1e-9, 0.25), 3)
    zs = np.round(np.arange(t["Z_E"], float(T_of(rd, rd["y_c"])) + 1e-9, 0.1), 3)
    inner = [float(yc - math.sqrt(max(r * r - (z - zc) ** 2, 0.0))) for z in zs]
    yin = float(yc - math.sqrt(max(r * r - (t["Z_E"] - zc) ** 2, 0.0)))
    one = {"top_y": ys.tolist(), "top_z": T_of(rd, ys).tolist(), "inner_z": zs.tolist(), "inner_y": inner,
           "y_in": yin, "x_in": t["X_IN"]}
    return {"R": dict(one), "L": dict(one)}


def overlay(out, cam, ev, L):
    from PIL import Image, ImageDraw
    from scipy.ndimage import binary_erosion
    img = cam.get("image")
    W, H = cam["width"], cam["height"]
    bg = Image.open(img).convert("RGB").resize((W, H)) if img and Path(img).exists() else Image.new("RGB", (W, H), (90, 90, 90))
    ov = Image.blend(bg, Image.new("RGB", (W, H), (255, 255, 255)), 0.45)
    d = ImageDraw.Draw(ov)
    lw = max(2, round(max(W, H) / 900))
    for n, g in ev["grids"].items():
        mod, ph = ev["masks"][n]
        edge = mod & ~binary_erosion(mod)
        for p in g["uv"][edge.ravel()]:
            d.rectangle([p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1], fill=(40, 110, 255))
        P = [tuple(q) for q in g["poly"]]
        d.line(P + [P[0]], fill=(255, 140, 0), width=lw)
    tr = [tuple(q) for q in np.column_stack([ev["tu"], ev["tv"]])]
    d.line(tr, fill=(255, 140, 0), width=lw)
    b = ev["buv"][~np.isnan(ev["buv"][:, 1])]
    d.line([tuple(q) for q in b], fill=(0, 220, 255), width=lw)
    allp = np.vstack([g["poly"] for g in ev["grids"].values()])
    lo, hi = allp.min(0) - 120, allp.max(0) + 120
    crop = ov.crop((int(max(0, lo[0])), int(max(0, lo[1])), int(min(W, hi[0])), int(min(H, hi[1]))))
    p = Path(out) / "face_photo-front.png"
    crop.save(p)
    return p


def stable_id(name):
    return re.sub(r"\(([^()]*)\)", lambda m: "(" + re.sub(r"\d+(?:\.\d+)?", "#", m.group(1)) + ")", name)


def guard_rows(rows, names, g):
    """Item 5 roster rows: (rows, edge_bad, lamp_bad, missing)."""
    have = {}
    for n, v, _, _ in rows:
        have.setdefault(stable_id(n), []).append(v)
    base = {r["id"]: r for r in g["face"]["rows"]}
    missing = sorted(i for i in base if len(have.get(i, [])) != 1)
    out = [("guard: base rows missing or repeated in this report", float(len(missing)), "== 0", not missing)]
    for i, tol in g["face"]["protected"].items():
        ch = g["face"].get("changed", {}).get(i)
        ch = ch if isinstance(ch, list) else [ch] if ch else []
        # first matching entry governs: `when_object` present in the blend, or no `when_object` (otherwise; ruling-i4 §4)
        ch = next((e for e in ch if not e.get("when_object") or e["when_object"] in names), None)
        # ruling-i4c §3: an entry may carry its own base (`base_value`, `base_label`: x66u = c2 + Item 3) and an open top
        # (`hi` null: the recorded lens L photo-u with its no-drift cap)
        bl = ch.get("base_label", g["base"]) if ch else g["base"]
        b, c = ch.get("base_value", base[i]["value"]) if ch else base[i]["value"], have.get(i, [])
        d = c[0] - b if len(c) == 1 and c[0] is not None and math.isfinite(c[0]) else float("nan")
        if ch:   # a ruled band for an item that moves the row (addendum A one-sided; ruling-i4 §3 two-sided, §4 Item 3)
            why = f"{ch['when_object']} present" if ch.get("when_object") else f"item {ch['item']}"
            why += "; recorded, cap" if ch.get("recorded") else ""
            hi = math.inf if ch["hi"] is None else ch["hi"]
            gate = f"in [{ch['lo']}, {'inf' if ch['hi'] is None else ch['hi']}]"
            ok = bool(ch["lo"] <= d <= hi)
            nw = ch.get("no_worse_than")
            if nw:   # lead-fixes C3 / c4 Item 0: executed, not only recorded (exact witness of the named candidate)
                gate += f" and >= {nw['label']} {nw['delta']!r}"
                ok = ok and d >= nw["delta"] - 1e-12
            out.append((f"guard {i}: value - {bl} ({bl} {b:.5f}; {why})", d, gate, ok))
        else:
            out.append((f"guard {i}: |value - {g['base']}| ({g['base']} {b:.5f})", abs(d), f"<= {tol}", bool(abs(d) <= tol)))
    edge = [r[0] for r in out if not r[3] and r[0].startswith("guard centre lip")]
    lamp = [r[0] for r in out if not r[3] and not r[0].startswith("guard centre lip")]
    return out, edge, lamp, missing


def fmt(rows):
    return ["| check | value | gate | verdict |", "|---|---|---|---|"] + [
        f"| {n} | {v:+.3f} | {g} | {'recorded' if ok is None else 'PASS' if ok else 'FAIL'} |" for n, v, g, ok in rows]


def cmd(a):
    import lamp as LR
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cam = C._cam_image(json.loads(Path(a.camera).read_text()), a.camera)
    L = json.loads(Path(a.lines).read_text())["lines"]
    t = json.loads(Path(a.targets).read_text())
    miss = [k for k in TARGET_KEYS if k not in t]
    if miss:
        C.die(f"targets {a.targets}: missing {miss}")
    if t.get("pending"):
        C.die(f"targets {a.targets}: pending {t['pending']} (not final)")
    rd = LR.load_read(a.lamp_read, a.blend, t)
    rays = build_rays(cam, L, t)
    mut = json.loads(Path(a.mutate).read_text() if a.mutate and Path(a.mutate).exists() else a.mutate) if a.mutate else None
    ev = evaluate(a.blend, out, cam, L, t, rd, rays=rays, mutate=mut, relabel=a.relabel_grille, unsplit_ref=a.unsplit_ref)
    guard = None
    if a.drop_row:
        ev["rows"] = [r for r in ev["rows"] if stable_id(r[0]) != a.drop_row]
    if a.guard:
        import hashlib
        g = json.loads(Path(a.guard).read_text())
        gr, ge, gl, gmiss = guard_rows(ev["rows"], ev["names"], g)
        ev["rows"] += gr; ev["edge_bad"] += ge; ev["lamp_bad"] += gl
        guard = {"path": str(Path(a.guard).resolve()), "sha256": hashlib.sha256(Path(a.guard).read_bytes()).hexdigest(),
                 "base": g["base"], "missing": gmiss, "protected": len(g["face"]["protected"])}
    if a.freeze:
        import face_l25 as L25
        L25.freeze(ev["ctx"], a.blend)
    if a.freeze_ref1:
        import face_l25 as L25
        L25.freeze_ref1(ev["ctx"], a.blend, a.build_py)
    proj = projected_line_numbers(cam, ev["skin"], ev["tu"], rays[7])
    ov = overlay(out, cam, ev, L)
    codes = C.stamp_all(out, [ov])
    rk = ("z_LT", "bottom", "T", "y_c", "z_c", "y_e", "YCS_model", "ycs_fit", "edge_plan", "blend_sha256")
    rep = {"blend": str(Path(a.blend).resolve()), "camera": a.camera, "targets": t, "lamp_read": str(Path(a.lamp_read).resolve()),
           "read": {k: rd.get(k) for k in rk},
           "checks": [{"check": n, "value": v, "gate": g, "pass": None if ok is None else bool(ok)} for n, v, g, ok in ev["rows"]],
           "g_edge": "PASS" if not ev["edge_bad"] else "FAIL", "g_lamp": "PASS" if not ev["lamp_bad"] else "FAIL",
           "edge_failures": ev["edge_bad"], "lamp_failures": ev["lamp_bad"], "projected_line": proj, "lens": ev["lens"],
           "stations": ev["stations"].round(4).tolist(), "l25": ev["l25"], "mutate": mut, "relabel_grille": a.relabel_grille,
           "provenance": provenance(a.blend, a.build_py, ev["names"]), "guard": guard, "dropped_rows": a.drop_row,
           "photo_edge_offset_by_y": [[float(y), float(o)] for y, o in
                                      zip(ev["b3"][~np.isnan(ev["buv"][:, 1]), 1], ev["off"])][::10],
           "images": codes}
    md = [f"blend `{rep['blend']}`; targets `{a.targets}`" + (" (PROVISIONAL)" if t.get("provisional") else ""),
          f"lamp re-read `{a.lamp_read}`: T(|y|) = {rd['T']['a']:.4f} + {rd['T']['b']:.4f} |y|, z_LT {rd['z_LT']:.3f}, "
          f"bottom {rd['bottom']:.3f}; corner y_c {rd['y_c']:.3f} z_c {rd['z_c']:.3f} y_e {rd['y_e']:.3f}; "
          f"YCS_model {rd['YCS_model']:.2f}", ""]
    md += fmt(ev["rows"])
    md += ["", f"G-edge: {rep['g_edge']}  G-lamp: {rep['g_lamp']}", "",
           "Projected-line numbers (plan-review probe, not gated): " + json.dumps(proj), "",
           "Image (stamped): face_photo-front.png. Orange: photo traces (lamp_opening_R/L, grille_opening, "
           "bonnet_front_edge); blue: outlines of the model object masks; cyan: lower boundary of the `Bonnet skin` mask."]
    failing = [f"G-edge: {b}" for b in ev["edge_bad"]] + [f"G-lamp: {b}" for b in ev["lamp_bad"]]
    if a.controls:
        ctl = controls(a, out, cam, L, t, rd, rays, ev)
        rep["controls"] = ctl
        rep["controls_ok"] = all(c["ok"] for c in ctl)
        md += ["", "## Controls", "", "| control | required | result | as required | why (first rows) |", "|---|---|---|---|---|"]
        md += [f"| {c['name']} | {c['required']} | {c['result']} | {'yes' if c['ok'] else 'NO'} | {'; '.join(c['why'][:3])} |"
               for c in ctl]
        return C.write_report(out, "G-edge / G-lamp controls", rep, md, [f"control {c['name']}" for c in ctl if not c["ok"]])
    return C.write_report(out, "G-edge / G-lamp (photo-front)", rep, md, failing)


def provenance(blend, build_py, names):
    import hashlib
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest() if p and Path(p).exists() else None
    return {"variant": "full" if "R front wing" in names else "shell", "blend_sha256": sha(blend),
            "build_py": str(build_py) if build_py else None, "build_py_sha256": sha(build_py)}


def unit_section(t, flange):
    """Unit-level skin, extruded over y +-1: a lip front 0.5 high at X_E, its bottom at Z_E running aft, and with
    `flange` a step 0.3 lower 0.8 behind the front (lead L2.3-a §5)."""
    x0, z0 = t["X_E"], t["Z_E"]
    P = [(x0 + 3, z0 + 0.5), (x0, z0 + 0.5), (x0, z0)]
    P += [(x0 + 0.8, z0), (x0 + 0.8, z0 - 0.3), (x0 + 1.5, z0 - 0.3)] if flange else [(x0 + 1.5, z0)]
    T = []
    for (xa, za), (xb, zb) in zip(P, P[1:]):
        a0, a1, b0, b1 = (xa, -1.0, za), (xa, 1.0, za), (xb, -1.0, zb), (xb, 1.0, zb)
        T += [[a0, b0, b1], [a0, b1, a1]]
    return stations(np.array(T, float), [-0.5, 0.0, 0.5])


def guard_fail(st):
    g = float((st[:, 4] - st[:, 2]).max())
    return [] if g <= 0.05 else [f"lip-front guard {g:.3f} > 0.05"]


def controls(a, out, cam, L, t, rd, rays, ev):
    import lamp as LR
    tu, tv, cols = rays[0], rays[1], rays[2]
    res = []

    def add(name, required, failures):
        r = "FAIL" if failures else "PASS"
        res.append({"name": name, "required": required, "result": r, "ok": required == "recorded" or r == required,
                    "why": [str(f) for f in failures[:6]]})

    def closed(fn):
        try:
            fn()
        except SystemExit as e:
            return [f"refused: exit {e.code}"]
        return []

    try:
        eb = evaluate(a.base_blend, out, cam, L, t, rd, tag="base", rays=rays)
        add("base blend G-edge", "FAIL", eb["edge_bad"])
        add("base blend G-lamp", "FAIL", eb["lamp_bad"])
    except SystemExit as e:
        add("base blend (refused, fail closed)", "FAIL", [f"exit {e.code}"])
    add("candidate G-edge (rows recorded in the main table)", "recorded", ev["edge_bad"])
    add("candidate G-lamp (rows recorded in the main table)", "recorded", ev["lamp_bad"])
    st, P, lz = synthetic(cam, t, rd, cols)

    def photo(Pz):
        uv, dep = C.project(cam, Pz)
        return photo_edge_checks(cam, tu, tv, uv, dep, column_y(cam, t, uv[:, 0]))[1]

    # Proxy stations at the trace's own y, as evaluate() sections the skin at each boundary point's y (no interpolation
    # across the fillet, where C_f climbs 0.43 over 0.5 mm).
    zP = c_f(t, rd, np.abs(P[:, 1]))
    stP = np.column_stack([np.full(len(P), t["X_E"]), P[:, 1], zP, zP + 0.86, zP])

    def proxy(sp_, Pz, col=2):
        return [r[0] for r in proxy_rows(Pz[:, 1], sp_[:, col], Pz[:, 2]) if not r[3]]

    def edge(s_, P_=None, sp_=None):
        # G-plan rows read the candidate's lamp field, not these stations: their positives are lamp.py --controls (the
        # candidate's own field, L2.3-b) and the edge_plan pair below; they are left out of the synthetic cases.
        return [b for b in model_checks(s_, t, rd)[1] if not b.startswith("G-plan")] + (
            photo(P_) + proxy(sp_, P_) if P_ is not None else [])

    def lensf(m):
        return lens_rows(m, t, rd)[1]

    add("synthetic candidate: lip on C_f (top 0.86 above, read as lip), lens on T and the circle (positive)", "PASS",
        edge(st, P, stP) + lensf(lz))
    st_t = st.copy(); st_t[:, 2] = st[:, 3]
    ft = model_checks(st_t, t, rd)[1]
    add("the same stations read as tops: construction rows", "FAIL", [b for b in ft if b.startswith("construction")])
    add("the same stations read as tops: proxy rows", "FAIL", proxy(stP, P, col=3))
    add("the same stations read as tops: centre witness", "FAIL", [b for b in ft if b.startswith("centre lip z")])
    _, P_in, _ = synthetic(cam, t, rd, cols, dy=1.0)
    add("C_f with y_e and the fillet moved 1.0 inboard (photo rows)", "FAIL", photo(P_in))
    st_nb = ev["stations"].copy(); st_nb[np.isclose(np.abs(st_nb[:, 1]), 12.0), 0] -= 0.3
    add("candidate stations, x at |y| 12 moved 0.3 forward (no-bow rows)", "FAIL",
        [b for b in model_checks(st_nb, t, rd)[1] if b.startswith("no bow")])
    add("unit section: lip front, no flange (lip-front guard, positive)", "PASS", guard_fail(unit_section(t, False)))
    add("unit section: lip plus a flange 0.3 lower, 0.8 behind (lip-front guard)", "FAIL", guard_fail(unit_section(t, True)))
    add("build edge_plan y_c = read y_c (positive)", "PASS",
        [r[0] for r in plan_rows(dict(rd, edge_plan={"y_c": rd["y_c"]})) if r[3] is not None and not r[3]])
    add("build edge_plan y_c = read y_c + 0.3", "FAIL",
        [r[0] for r in plan_rows(dict(rd, edge_plan={"y_c": rd["y_c"] + 0.3})) if r[3] is not None and not r[3]])
    ed = evaluate(a.blend, out, cam, L, t, rd, tag="skin_down", mutate={"move": {"regex": r"^Bonnet skin$", "d": [0, 0, -0.4]}},
                  rays=rays)
    s0, s1 = ev["stations"], ed["stations"]
    dz = np.array([s1[np.isclose(s1[:, 1], y), 2][0] - z for y, z in zip(s0[:, 1], s0[:, 2]) if np.isclose(s1[:, 1], y).any()])
    add("`Bonnet skin` translated -0.40 z: every lip station drops 0.40 +-0.01 (positive)", "PASS",
        [] if len(dz) == len(s0) and np.abs(dz + 0.40).max() <= 0.01 else [f"drops {dz.min():+.3f}..{dz.max():+.3f} ({len(dz)}/{len(s0)})"])
    add("`Bonnet skin` translated -0.40 z: centre witness", "FAIL", [b for b in ed["edge_bad"] if b.startswith("centre lip z")])
    st_r = st.copy(); st_r[(np.abs(st[:, 1]) >= 3.5) & (np.abs(st[:, 1]) <= 4.5), 2] += 0.5
    P_r = P.copy(); P_r[(np.abs(P[:, 1]) >= 3.5) & (np.abs(P[:, 1]) <= 4.5), 2] += 0.5
    sp_r = stP.copy(); sp_r[:, 2] = P_r[:, 2]
    add("+0.5 rise at |y| 3.5-4.5", "FAIL", edge(st_r, P_r, sp_r))
    st_s = st.copy(); st_s[:, 2] += 0.6
    P_s = P.copy(); P_s[:, 2] += 0.6
    sp_s = stP.copy(); sp_s[:, 2] += 0.6
    add("edge shifted +0.6 in z", "FAIL", edge(st_s, P_s, sp_s))
    bank = float(t.get("front_bank_dzdy", -0.0374))
    st_b = st.copy(); st_b[:, 2] += bank * st[:, 1]
    P_b = P.copy(); P_b[:, 2] += bank * P[:, 1]
    span_b = [r[0] for r in model_checks(st_b, t, rd)[0] if r[0].startswith("span ") and r[0].endswith("z range") and not r[3]]
    uv_b, dep_b = C.project(cam, P_b)
    spread_b = [r[0] for r in photo_edge_checks(cam, tu, tv, uv_b, dep_b, column_y(cam, t, uv_b[:, 0]))[0]
                if r[0].startswith("photo edge spread") and not r[3]]
    add(f"edge banked by {bank} about y 0 (fails span z)", "FAIL", span_b)
    add(f"edge banked by {bank} about y 0 (fails the corrected photo spread)", "FAIL", spread_b)
    ay = np.abs(st[:, 1])
    st_l = st.copy(); k = ay >= rd["y_c"]; st_l[k, 2] = rd["z_LT"] + GAP
    add("level band at z_LT + 0.45 over |y| >= y_c", "FAIL", edge(st_l))
    a0, a1 = t["y_in"] - t["r_c"], t["y_in"] + t["r_c"]
    sm = np.clip((ay - a0) / (a1 - a0), 0, 1)
    top = T_of(rd, np.maximum(ay, a1)) + GAP
    st_q = st.copy(); st_q[:, 2] = t["Z_E"] + (top - t["Z_E"]) * sm * sm * (3 - 2 * sm)
    add(f"r16 S-ramp from |y| {a0:.2f} to {a1:.2f}", "FAIL", edge(st_q))
    t2 = dict(t, r_c=2.0)
    yc2, zc2, ye2 = LR.corner(t2, rd["T"]["a"], rd["T"]["b"])
    rd2 = dict(rd, y_c=yc2, z_c=zc2, y_e=ye2)
    Cp2 = construction(t2, rd2)
    st_c = st.copy(); k = ay <= t["YCS"]; st_c[k, 2] = np.interp(ay[k], Cp2[:, 0], Cp2[:, 1])
    add("corner built with r_c 2.0 (edge)", "FAIL", edge(st_c))
    add("corner built with r_c 2.0 (lens inner end)", "FAIL", lensf(synthetic_lens(t2, rd2)))
    up = lambda z: float(rd["y_c"] - math.sqrt(max(t["r_c"] ** 2 - (z - 0.5 - rd["z_c"]) ** 2, 0.0)))
    lz_z = {s_: dict(m, top_z=[z + 0.5 for z in m["top_z"]], inner_y=[up(z) for z in m["inner_z"]], y_in=up(t["Z_E"]))
            for s_, m in lz.items()}
    add("synthetic lens raised 0.5", "FAIL", lensf(lz_z))
    lz_y = {"R": dict(lz["R"], top_z=T_of(rd, np.array(lz["R"]["top_y"]) - 1.0).tolist(),
                      inner_y=[v + 1.0 for v in lz["R"]["inner_y"]], y_in=lz["R"]["y_in"] + 1.0),
            "L": dict(lz["L"], top_z=T_of(rd, np.array(lz["L"]["top_y"]) + 1.0).tolist(),
                      inner_y=[v - 1.0 for v in lz["L"]["inner_y"]], y_in=lz["L"]["y_in"] - 1.0)}
    add("synthetic lens moved +1.0 in y (inner-end row)", "FAIL",
        [b for b in lensf(lz_y) if b.startswith("lens inner end |y|")])
    add("synthetic lens 0.5 aft (X_IN row)", "FAIL",
        [b for b in lensf({s_: dict(m, x_in=m["x_in"] + 0.5) for s_, m in lz.items()}) if b.startswith("X_IN")])
    add("synthetic lens top level at z_LT", "FAIL",
        lensf({s_: dict(m, top_z=[rd["z_LT"]] * len(m["top_z"])) for s_, m in lz.items()}))
    for what, d, pick in (("both lamp units raised 0.5", [0, 0, 0.5], None),
                          ("both lamp units moved +1.0 in y (inner-end row)", [0, 1.0, 0], "lens inner end |y|")):
        el = evaluate(a.blend, out, cam, L, t, rd, tag=re.sub(r"\W+", "_", what), mutate={"move": {"regex": LAMP_UNIT, "d": d}},
                      rays=rays)
        add(what, "FAIL", [b for b in el["lamp_bad"] if pick is None or b.startswith(pick)])
    ea = evaluate(a.blend, out, cam, L, t, rd, tag="lens_aft", mutate={"move": {"regex": r"^[LR] (headlamp|indicator)$", "d": [0.5, 0, 0]}},
                  rays=rays)
    add("lenses moved 0.5 aft (X_IN row)", "FAIL", [b for b in ea["lamp_bad"] if b.startswith("X_IN")])
    sh_bad = []
    for s_ in "RL":
        x0, x1 = ev["lens"][s_]["x_in"], ea["lens"][s_]["x_in"]
        if x0 is None or x1 is None or abs((x1 - x0) - 0.5) > 0.02:
            sh_bad.append(f"{s_} X_IN reading moved {None if x0 is None or x1 is None else round(x1 - x0, 3)}")
    add("  ... its X_IN reading moves +0.5 +-0.02 (positive)", "PASS", sh_bad)
    em = evaluate(a.blend, out, cam, L, t, rd, tag="rows_deleted",
                  mutate={"drop_x_below": t["X_E"] + 1.5, "dummy": [t["X_E"], 0.0, t["Z_E"]]}, rays=rays)
    cw = [r for r in em["rows"] if r[0].startswith("centre ")]
    add("skin ahead of X_E + 1.5 deleted, dummy witness at the centre", "FAIL", em["edge_bad"])
    add("  ... its dummy satisfies the centre witness (positive)", "PASS", [r[0] for r in cw if r[3] is not None and not r[3]])
    sh = 1.0 / C.mm_per_px(cam, float(np.nanmedian(depth_of(cam, np.nan_to_num(ev["b3"])))))
    _, _, m = lamp_checks(cam, ev["grids"], ev["names"], ev["obj"], ev["pt"], ev["edge_n"], t, shift_px=sh)
    for n, (same, shifted) in m.items():
        add(f"{n} photo mask vs itself (positive)", "PASS", [] if same >= 0.80 else [f"IoU {same:.3f}"])
        add(f"{n} photo mask shifted 1 mm down", "FAIL", [] if shifted >= 0.80 else [f"IoU {shifted:.3f}"])
    # L2.3-b §1.3/§1.5: the YCS positives are lamp.py --controls on the candidate's own field; here the row is recorded.
    add(f"YCS row on the candidate's read (recorded: YCS_model {rd['YCS_model']:.2f})", "recorded",
        [r[0] for r in ycs_rows(t, rd) if not r[3]])
    rn, _ = LR.read(a.ycs_neg_blend, _mk(Path(out) / "ycs_neg_lamp"), t)
    add(f"YCS row on the blend built with YCS + 2.0 (YCS_model {rn['YCS_model']:.2f})", "FAIL",
        [r[0] for r in ycs_rows(t, rn) if not r[3]])
    add("lamp_read.json missing (refused)", "FAIL", closed(lambda: LR.load_read(Path(out) / "no_such_read.json", a.blend, t)))
    stale = dict(rd, blend_sha256="0" * 64)
    (Path(out) / "stale_read.json").write_text(json.dumps(stale))
    add("lamp_read.json stale: another blend's hash (refused)", "FAIL",
        closed(lambda: LR.load_read(Path(out) / "stale_read.json", a.blend, t)))
    hi = dict(rd, z_LT=t["z_LT_ref"]["fence"][1] + 0.5)
    (Path(out) / "fence_read.json").write_text(json.dumps(hi))
    add("lamp_read.json outside the z_LT fence (refused)", "FAIL",
        closed(lambda: LR.load_read(Path(out) / "fence_read.json", a.blend, t)))
    return res


# ---------------------------------------------------------------------------------------- lamp optics (c3 Item 1, read)
# Frozen by the lead's Item 1 ruling (amendment 1.1): the 3x3 +-seed_sens seed grid, the agree_px radius and the votes
# threshold are part of the target (canon(OPT) is bound in the payload); changing any of them needs a lead ruling.
OPT = {  # c3 final ruling Item 1: native photo-front pixels; the seed only guides the trace (its sensitivity is recorded)
    "photo": "photos/photo-front.png", "camera": "cameras/photo-front.json",
    "near": {"window": [1780, 2340, 1220, 1520], "seed": [2190.0, 1365.0], "theta": [90.0, 240.0], "r_px": [55.0, 115.0]},
    "far_window": [2780, 3200, 1050, 1400], "far_r_scale": [0.6, 1.4],
    "dtheta": 2.0, "dr": 0.5, "dr_max": 3, "blur": 1.5,
    "occ_dark": 130.0, "occ_r": 4, "weak": 5.0, "glare": 250, "glare_off": 4.0, "seed_sens": 10.0,
    "agree_px": 4.0, "votes": 5,
    "divider": [[1807.0, 1298.0], [1855.0, 1467.0]], "div_band": 12, "div_step": 4,
    "blade_u": [2085, 2213, 4], "blade_v": [1412, 1434], "blade_h": [10, 34],
    "arm_v": [1440, 1456, 2], "arm_u": [2040, 2085], "arm_w": [10, 35], "arm_track": 6, "wiper_dil": 4.0,
    # c3 ruling-i4b §4: below row 1456 the arm runs on the dark bumper (no edges); its pivot is the bright bolt on a black
    # boss: centre = the bolt's luminance-weighted centroid over `bright`, SURE when >= n_min pixels and the read arm's
    # centre line, extended, passes within `miss` px; the arm is extended from its lowest read row to the pivot every 2 px
    "pivot": {"window": [2030, 2070, 1462, 1492], "bright": 200.0, "n_min": 12, "miss": 6.0, "ext_step": 2},
    "cam_px": 11.64, "behind": 1.8, "dx": 0.50,
    "support": {"n": 12, "span": 90.0, "gap": 30.0, "p95": 0.30, "closed_span": 180.0, "closed_gap": 90.0},
    "far": {"dc": 0.60, "dr": 0.30}, "lamp": {"R": "R headlamp", "L": "L headlamp"},
    # c3 ruling-i4 §1: every photo pixel is cast at (u, v - dv(u)), the L2.1 R2 bank correction (targets front_dv_u) that
    # build_rays applies to every photo polygon, so the read and the face grids share one frame
    "registration": "front_dv_u",
}


def optics_dv(cam):
    """ruling-i4 §1: dv(u) of the face grids (front_dv over the bonnet_front_edge trace, checked against the targets)."""
    t = json.loads((REF / "face_targets.json").read_text())
    tr = np.asarray(json.loads((REF / "lines" / "photo-front.json").read_text())["lines"]["bonnet_front_edge"]["pts"], float)
    o = np.argsort(tr[:, 0])
    return front_dv(cam, t, tr[o, 0], tr[o, 1]), t["front_dv_u"]


def optics_reg(dv, uv):
    uv = np.asarray(uv, float).reshape(-1, 2)
    return np.column_stack([uv[:, 0], uv[:, 1] - dv(uv[:, 0])])


def canon(o):
    import hashlib
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _rd(x, n=4):
    if isinstance(x, dict):
        return {k: _rd(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_rd(v, n) for v in x]
    if isinstance(x, (float, np.floating)):
        return round(float(x), n) if math.isfinite(x) else None
    if isinstance(x, np.integer):
        return int(x)
    return x


_PHOTO = {}


def _photo(path):
    from PIL import Image
    key = str(Path(path).resolve())
    if key not in _PHOTO:
        im = np.asarray(Image.open(path).convert("RGB")).astype(np.float64)
        _PHOTO.clear()
        _PHOTO[key] = (im[..., 0] * 0.299 + im[..., 1] * 0.587 + im[..., 2] * 0.114, im.max(axis=2))
    return _PHOTO[key]


def _blur(a, s):
    k = np.arange(-int(3 * s), int(3 * s) + 1)
    g = np.exp(-k ** 2 / (2 * s * s)); g /= g.sum()
    a = np.apply_along_axis(lambda r: np.convolve(r, g, "same"), 1, a)
    return np.apply_along_axis(lambda c: np.convolve(c, g, "same"), 0, a)


class _Win:
    """A blurred luminance window with bilinear sampling in native photo pixels."""

    def __init__(self, L, win, s):
        self.u0, self.u1, self.v0, self.v1 = win
        self.L = L
        self.B = _blur(L[self.v0:self.v1, self.u0:self.u1], s)

    def at(self, u, v):
        B = self.B
        x, y = np.asarray(u, float) - self.u0, np.asarray(v, float) - self.v0
        x0 = np.clip(np.floor(x).astype(int), 0, B.shape[1] - 2); y0 = np.clip(np.floor(y).astype(int), 0, B.shape[0] - 2)
        fx, fy = np.clip(x - x0, 0, 1), np.clip(y - y0, 0, 1)
        return (B[y0, x0] * (1 - fx) * (1 - fy) + B[y0, x0 + 1] * fx * (1 - fy) + B[y0 + 1, x0] * (1 - fx) * fy
                + B[y0 + 1, x0 + 1] * fx * fy)


def _dp_trace(W, cu, cv, th0, th1, r0, r1):
    """Polar dynamic-programming edge trace: the path of largest |dI/dr| with |delta r| <= dr_max samples per station."""
    th = np.arange(th0, th1 + 1e-9, OPT["dtheta"]) if th1 >= th0 else np.arange(th0, th1 - 1e-9, -OPT["dtheta"])
    R = np.arange(r0, r1 + 1e-9, OPT["dr"])
    t = np.radians(th)
    U = cu + R[None] * np.cos(t)[:, None]; V = cv - R[None] * np.sin(t)[:, None]
    G = np.gradient(W.at(U, V), OPT["dr"], axis=1)
    cost = -np.abs(G)
    n, m, w = len(th), len(R), OPT["dr_max"]
    D, P = cost[0].copy(), np.zeros((n, m), int)
    for i in range(1, n):
        best, arg = np.full(m, np.inf), np.zeros(m, int)
        for k in range(-w, w + 1):  # previous index j + k, first (lowest) index wins a tie
            src = np.full(m, np.inf)
            j = np.arange(m); ok = (j + k >= 0) & (j + k < m)
            src[ok] = D[(j + k)[ok]]
            better = src < best
            best[better], arg[better] = src[better], (j + k)[better]
        D, P[i] = best + cost[i], arg
    j = int(np.argmin(D)); path = [j]
    for i in range(n - 1, 0, -1):
        j = P[i, j]; path.append(j)
    path = path[::-1]
    ii = np.arange(n)
    return th, U[ii, path], V[ii, path], R[path], np.abs(G[ii, path])


def _consensus(W, cu, cv, th0, th1, r0, r1):
    """The trace from a 3 x 3 grid of seeds (+-seed_sens px): per station ray of the centre seed, the median radius of
    the nine traces and the number of traces within agree_px of it (a station the seed decides is not the boundary)."""
    th = np.arange(th0, th1 + 1e-9, OPT["dtheta"]) if th1 >= th0 else np.arange(th0, th1 - 1e-9, -OPT["dtheta"])
    rs, d = [], OPT["seed_sens"]
    for du in (-d, 0.0, d):
        for dv in (-d, 0.0, d):
            _, U, V, _, _ = _dp_trace(W, cu + du, cv + dv, th0, th1, r0, r1)
            a = np.degrees(np.arctan2(-(V - cv), U - cu)) % 360.0
            r = np.hypot(U - cu, V - cv)
            o = np.argsort(a)
            rs.append(np.interp(th % 360.0, a[o], r[o], left=np.nan, right=np.nan))
    rs = np.array(rs)
    with np.errstate(all="ignore"):
        med = np.nanmedian(rs, 0)
        votes = (np.abs(rs - med[None]) <= OPT["agree_px"]).sum(0)
    t = np.radians(th)
    U, V = cu + med * np.cos(t), cv - med * np.sin(t)
    h = OPT["dr"]
    g = np.abs(W.at(cu + (med + h) * np.cos(t), cv - (med + h) * np.sin(t))
               - W.at(cu + (med - h) * np.cos(t), cv - (med - h) * np.sin(t))) / (2 * h)
    return th, U, V, med, g, votes, rs


def _edge(p, lo, hi, sign):
    """Sub-pixel index of the strongest gradient of the given sign within [lo, hi] of profile p (index into p)."""
    g = np.gradient(p)
    seg = sign * g[lo:hi + 1]
    k = int(np.argmax(seg)) + lo
    if 0 < k < len(g) - 1:
        a, b, c = sign * g[k - 1], sign * g[k], sign * g[k + 1]
        den = a - 2 * b + c
        if den < 0:
            return k + 0.5 * (a - c) / den, float(b)
    return float(k), float(sign * g[k])


def _wiper_px(W):
    """Wiper blade (per column: top and bottom edge) and arm (per row, from the lowest row up, each row searched within
    arm_track px of the row below: both edges), native pixels. An edge weaker than `weak` grey levels/px is flagged and
    left out of the occlusion polygons."""
    blade, arm = [], []
    u0, u1, du = OPT["blade_u"]
    vv = np.arange(W.v0, W.v1, 1.0)
    for u in range(u0, u1 + 1, du):
        p = W.at(np.full(len(vv), float(u)), vv)
        top, st = _edge(p, OPT["blade_v"][0] - W.v0, OPT["blade_v"][1] - W.v0, -1)
        lo, hi = int(round(top)) + OPT["blade_h"][0], int(round(top)) + OPT["blade_h"][1]
        bot, sb = _edge(p, lo, hi, +1)
        blade.append({"u": float(u), "top": top + W.v0, "bottom": bot + W.v0, "s_top": st, "s_bottom": sb,
                      "weak": bool(min(st, sb) < OPT["weak"])})
    v0, v1, dv = OPT["arm_v"]
    uu = np.arange(W.u0, W.u1, 1.0)
    prev = None
    for v in range(v1, v0 - 1, -dv):
        p = W.at(uu, np.full(len(uu), float(v)))
        a0, a1 = OPT["arm_u"] if prev is None else (prev - OPT["arm_track"], prev + OPT["arm_track"])
        left, sl = _edge(p, int(round(a0)) - W.u0, int(round(a1)) - W.u0, -1)
        rt, sr = _edge(p, int(round(left)) + OPT["arm_w"][0], int(round(left)) + OPT["arm_w"][1], -1)
        weak = bool(min(sl, sr) < OPT["weak"])
        arm.append({"v": float(v), "left": left + W.u0, "right": rt + W.u0, "s_left": sl, "s_right": sr, "weak": weak})
        if not weak or prev is None:
            prev = left + W.u0
    arm = arm[::-1]
    pivot, ext = _pivot_px(W.L, arm)
    d = OPT["wiper_dil"]
    bs = [b for b in blade if not b["weak"]]
    bp = [[bs[0]["u"] - d, bs[0]["top"] - d]] + [[b["u"], b["top"] - d] for b in bs] + [[bs[-1]["u"] + d, bs[-1]["top"] - d],
          [bs[-1]["u"] + d, bs[-1]["bottom"] + d]] + [[b["u"], b["bottom"] + d] for b in bs[::-1]] + [[bs[0]["u"] - d, bs[0]["bottom"] + d]]
    a_ = [a for a in arm if not a["weak"]]
    ap = [[a_[0]["left"] - d, a_[0]["v"] - d]] + [[a["left"] - d, a["v"]] for a in a_] + [[a_[-1]["left"] - d, a_[-1]["v"] + d],
          [a_[-1]["right"] + d, a_[-1]["v"] + d]] + [[a["right"] + d, a["v"]] for a in a_[::-1]] + [[a_[0]["right"] + d, a_[0]["v"] - d]]
    return blade, arm, [bp, ap], pivot, ext


def _pivot_px(L, arm):
    """c3 ruling-i4b §4: the wiper pivot (native pixels) and the arm's run from its lowest read row to it."""
    P = OPT["pivot"]
    u0, u1, v0, v1 = P["window"]
    w = np.clip(L[v0:v1, u0:u1] - P["bright"], 0, None)
    a_ = [a for a in arm if not a["weak"]]
    if not w.any() or len(a_) < 2:
        return {"u": None, "v": None, "n_bright": int((w > 0).sum()), "line_miss_px": None, "verdict": "UNSURE"}, []
    vv, uu = np.mgrid[v0:v1, u0:u1]
    u, v = float((w * uu).sum() / w.sum()), float((w * vv).sum() / w.sum())
    k = np.polyfit([a["v"] for a in a_], [(a["left"] + a["right"]) / 2 for a in a_], 1)
    miss = float(np.polyval(k, v) - u)
    n = int((w > 0).sum())
    ok = n >= P["n_min"] and abs(miss) <= P["miss"]
    lo = a_[-1]; cu, cv = (lo["left"] + lo["right"]) / 2, lo["v"]
    ext = [{"u": cu + (u - cu) * (e - cv) / (v - cv), "v": float(e)}
           for e in np.arange(cv + P["ext_step"], v, P["ext_step"])]
    return {"u": u, "v": v, "n_bright": n, "line_miss_px": miss, "verdict": "SURE" if ok else "UNSURE"}, ext


def _divider_px(W):
    (ua, va), (ub, vb) = OPT["divider"]
    out = []
    for v in range(int(va), int(vb) + 1, OPT["div_step"]):
        uc = ua + (ub - ua) * (v - va) / (vb - va)
        uu = np.arange(uc - OPT["div_band"], uc + OPT["div_band"] + 0.01, 1.0)
        p = W.at(uu, np.full(len(uu), float(v)))
        k = int(np.argmin(p))
        du = 0.0
        if 0 < k < len(p) - 1:
            den = p[k - 1] - 2 * p[k] + p[k + 1]
            du = 0.5 * (p[k - 1] - p[k + 1]) / den if den > 0 else 0.0
        out.append({"v": float(v), "u": float(uu[k] + du), "dip": float(np.median(p) - p[k])})
    return out


def _classify(L, M, th, U, V, R, S, cu, cv, polys, votes):
    """Occlusion class per station: wiper (inside the dilated wiper polygons), frame (dark within occ_r px), glare
    (both sides of the edge saturated), split (fewer than `votes` of the nine seed traces agree), weak (|dI/dr| < weak),
    ok."""
    cls = []
    k, sat, off = OPT["occ_r"], OPT["glare"], OPT["glare_off"]
    for t, u, v, r, s, nv in zip(th, U, V, R, S, votes):
        ui, vi = int(round(u)), int(round(v))
        dark = L[vi - k:vi + k + 1, ui - k:ui + k + 1].min()
        P = np.array([[u, v]])
        if any(inside_poly(P, np.asarray(p))[0] for p in polys):
            cls.append("wiper"); continue
        if dark < OPT["occ_dark"]:
            cls.append("frame"); continue
        c, sn = math.cos(math.radians(t)), math.sin(math.radians(t))
        mi = M[int(round(cv - (r - off) * sn)), int(round(cu + (r - off) * c))]
        mo = M[int(round(cv - (r + off) * sn)), int(round(cu + (r + off) * c))]
        if mi >= sat and mo >= sat:
            cls.append("glare"); continue
        if nv < OPT["votes"]:
            cls.append("split"); continue
        cls.append("weak" if s < OPT["weak"] else "ok")
    return cls


def optics_trace(photo=None, far_seed=None):
    """Image-only part of the Item 1 read (deterministic from the photo and OPT): the near reflector consensus trace
    with its occlusion classes and seed votes, the wiper and the divider; with far_seed (cu, cv, r0, r1) the far trace."""
    L, M = _photo(photo or REF / OPT["photo"])
    nr = OPT["near"]
    W = _Win(L, nr["window"], OPT["blur"])
    blade, arm, polys, pivot, ext = _wiper_px(W)

    def stations(Wn, cu, cv, t0, t1, r0, r1, pl):
        th, U, V, R, S, nv, rs = _consensus(Wn, cu, cv, t0, t1, r0, r1)
        cls = _classify(L, M, th, U, V, R, S, cu, cv, pl, nv)
        return [{"theta": float(a), "u": float(u), "v": float(v), "r_px": float(r), "grad": float(g), "votes": int(n),
                 "r_seeds": [float(x) if math.isfinite(x) else None for x in rr], "class": c}
                for a, u, v, r, g, n, rr, c in zip(th, U, V, R, S, nv, rs.T, cls)]
    (cu, cv), (t0, t1), (r0, r1) = nr["seed"], nr["theta"], nr["r_px"]
    raw = {"near": {"seed": [cu, cv], "stations": stations(W, cu, cv, t0, t1, r0, r1, polys)},
           "wiper_px": {"blade": blade, "arm": arm, "polygons": polys, "pivot": pivot, "arm_ext": ext},
           "divider_px": _divider_px(W)}
    if far_seed is not None:
        fu, fv, fr0, fr1 = far_seed
        Wf = _Win(L, OPT["far_window"], OPT["blur"])
        raw["far"] = {"seed": [fu, fv, fr0, fr1], "stations": stations(Wf, fu, fv, 180.0 - t0, 180.0 - t1, fr0, fr1, [])}
    return _rd(raw)


def circle_fit(y, z):
    """Least-squares circle in (y, z): algebraic (Kasa) start, geometric Gauss-Newton refinement."""
    y, z = np.asarray(y, float), np.asarray(z, float)
    with np.errstate(all="ignore"):
        A = np.column_stack([y, z, np.ones_like(y)])
        s = np.linalg.lstsq(A, y * y + z * z, rcond=None)[0]
        p = np.array([s[0] / 2, s[1] / 2, 0.0]); p[2] = math.sqrt(s[2] + p[0] ** 2 + p[1] ** 2)
        for _ in range(100):
            d = np.hypot(y - p[0], z - p[1])
            J = np.column_stack([-(y - p[0]) / d, -(z - p[1]) / d, -np.ones_like(d)])
            step = np.linalg.lstsq(J, -(d - p[2]), rcond=None)[0]
            p += step
            if np.abs(step).max() < 1e-12:
                break
    res = np.abs(np.hypot(y - p[0], z - p[1]) - p[2])
    return float(p[0]), float(p[1]), float(p[2]), res


def arc_support(y, z, yc, zc):
    """Angular span and largest internal gap (deg) of the samples about the centre; the largest gap is the outside."""
    a = np.sort(np.degrees(np.arctan2(np.asarray(z) - zc, np.asarray(y) - yc)) % 360.0)
    if len(a) < 2:
        return 0.0, 360.0, [None, None]
    g = np.diff(np.concatenate([a, [a[0] + 360.0]]))
    k = int(np.argmax(g))
    inner = np.delete(g, k)
    return float(360.0 - g[k]), float(inner.max()) if len(inner) else 0.0, [float(a[(k + 1) % len(a)]), float(a[k])]


def support_verdict(fit):
    S = OPT["support"]
    n, span, gap, p95 = fit["n"], fit["span_deg"], fit["max_gap_deg"], fit["residual_p95"]
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (n, span, gap, p95)):
        return "UNSURE", ["non-finite fit"]
    why = []
    if span >= S["closed_span"] and gap <= S["closed_gap"] and n >= S["n"] and p95 <= S["p95"]:
        return "closed_circle", why
    if n < S["n"]: why.append(f"{n} points < {S['n']}")
    if span < S["span"]: why.append(f"span {span:.1f} < {S['span']}")
    if gap > S["gap"]: why.append(f"gap {gap:.1f} > {S['gap']}")
    if p95 > S["p95"]: why.append(f"residual p95 {p95:.3f} > {S['p95']}")
    return ("open_arc" if not why else "UNSURE"), why


def fit_record(samples):
    P = np.asarray(samples, float).reshape(-1, 2)
    if len(P) < 3:
        return {"n": int(len(P)), "centre_yz": [None, None], "r": None, "residual_p95": None, "span_deg": None,
                "max_gap_deg": None, "arc_deg": [None, None]}
    yc, zc, r, res = circle_fit(P[:, 0], P[:, 1])
    span, gap, arc = arc_support(P[:, 0], P[:, 1], yc, zc)
    return {"n": int(len(P)), "centre_yz": [yc, zc], "r": r, "residual_p95": float(np.percentile(res, 95)),
            "residual_max": float(res.max()), "span_deg": span, "max_gap_deg": gap, "arc_deg": arc}


def read_lamp_optics(base_blend, out, photo=None, camera=None):
    """c3 Item 1: read the reflector boundary, divider and wiper on the photo and project them onto the immutable c2
    cover (the cover-surface projection: what the camera sees; the parallax to a plane behind it is recorded)."""
    from PIL import Image, ImageDraw
    out = _mk(Path(out))
    photo, camera = Path(photo or REF / OPT["photo"]), Path(camera or REF / OPT["camera"])
    gj = json.loads((REF / "guard.json").read_text())
    import lamp as LR
    bsha = LR.sha256(base_blend)
    if bsha != gj["base_blend_sha256"]:
        C.die(f"read_lamp_optics: {base_blend} is not the guard base {gj['base']} (sha {bsha[:12]}; fail closed)")
    cam = C._cam_image(json.loads(camera.read_text()), str(camera))
    dv, dv_rec = optics_dv(cam)
    reg = lambda uv: optics_reg(dv, uv)
    raw = optics_trace(photo)
    st = raw["near"]["stations"]
    uv_st = np.array([[s["u"], s["v"]] for s in st])
    okm = np.array([s["class"] == "ok" for s in st])
    blade, arm = raw["wiper_px"]["blade"], raw["wiper_px"]["arm"]
    uv_bl = np.array([[b["u"], b["top"]] for b in blade] + [[b["u"], b["bottom"]] for b in blade]
                     + [[b["u"], (b["top"] + b["bottom"]) / 2] for b in blade])
    uv_arm = np.array([[a["left"], a["v"]] for a in arm] + [[a["right"], a["v"]] for a in arm]
                      + [[(a["left"] + a["right"]) / 2, a["v"]] for a in arm])
    uv_div = np.array([[d["u"], d["v"]] for d in raw["divider_px"]])
    piv, ext = raw["wiper_px"]["pivot"], raw["wiper_px"]["arm_ext"]
    uv_ext = np.array([[e["u"], e["v"]] for e in ext]).reshape(-1, 2)
    uv_piv = np.array([[piv["u"], piv["v"]]]) if piv["u"] is not None else np.zeros((0, 2))
    c = OPT["cam_px"]
    pert = [(c, 0), (-c, 0), (0, c), (0, -c)]
    uv_ok = uv_st[okm]
    xr = np.concatenate([rays_for(cam, reg(uv_ok + np.array(d))) for d in pert]) if len(uv_ok) else np.zeros((0, 6))
    groups = [("near", uv_st), ("blade", uv_bl), ("arm", uv_arm), ("divider", uv_div), ("arm_ext", uv_ext), ("pivot", uv_piv)]
    shift = {g: [round(float(dv(uv[:, 0]).min()), 3), round(float(dv(uv[:, 0]).max()), 3)] for g, uv in groups if len(uv)}
    rays = np.concatenate([rays_for(cam, reg(g)) for _, g in groups])
    names, _, obj, pt = run_worker(base_blend, out, rays, tag="optics", xrays=xr)
    w = out / "worker_optics"
    xobj, xpt = np.load(w / "xobj.npy"), np.load(w / "xpt.npy")
    nm = lambda i: names[i] if i >= 0 else None
    hits, k = {}, 0
    for g, uv in groups:
        hits[g] = [{"obj": nm(int(obj[k + i])), "pt": pt[k + i].tolist()} for i in range(len(uv))]
        k += len(uv)
    lampR = OPT["lamp"]["R"]
    sel = [i for i, s in enumerate(st) if s["class"] == "ok" and hits["near"][i]["obj"] == lampR]
    misses = [{"theta": st[i]["theta"], "obj": hits["near"][i]["obj"]} for i, s in enumerate(st)
              if s["class"] == "ok" and hits["near"][i]["obj"] != lampR]
    Pn = np.round(np.array([hits["near"][i]["pt"] for i in sel]).reshape(-1, 3), 4)  # the frozen samples, fitted as stored
    if len(Pn) and np.median(Pn[:, 1]) < 0:
        C.die("read_lamp_optics: the near lamp hits lie at y < 0; the R side convention is broken (fail closed)")
    fitR = fit_record(Pn[:, 1:].tolist())
    verdict, why = support_verdict(fitR)
    # sensitivities: a plane behind the cover, +-dx along the ray, the camera perturbation (recast on the cover)
    dirs = rays_for(cam, reg(uv_st[sel]))[:, 3:] if sel else np.zeros((0, 3))
    sens = {}
    if len(Pn) >= 3:
        x0 = float(Pn[:, 0].mean()) + OPT["behind"]
        Pb = Pn + dirs * ((x0 - Pn[:, 0]) / dirs[:, 0])[:, None]
        fb = fit_record(Pb[:, 1:].tolist())
        sens["plane_behind"] = {"x": x0, "fit": fb, "parallax_centre": float(np.hypot(
            fb["centre_yz"][0] - fitR["centre_yz"][0], fb["centre_yz"][1] - fitR["centre_yz"][1])),
            "dr": fb["r"] - fitR["r"], "expected_parallax": [1.0, 1.3]}
        for sg in (1, -1):
            Px = Pn + dirs * (sg * OPT["dx"] / dirs[:, 0])[:, None]
            fx = fit_record(Px[:, 1:].tolist())
            sens[f"x{'+' if sg > 0 else '-'}{OPT['dx']}"] = {"fit": fx, "shift_centre": float(np.hypot(
                fx["centre_yz"][0] - fitR["centre_yz"][0], fx["centre_yz"][1] - fitR["centre_yz"][1])),
                "dr": fx["r"] - fitR["r"]}
        n_ok = len(uv_ok)
        camfits = []
        for j, d in enumerate(pert):
            o, p = xobj[j * n_ok:(j + 1) * n_ok], xpt[j * n_ok:(j + 1) * n_ok]
            m = np.array([nm(int(q)) == lampR for q in o])
            fc = fit_record(p[m][:, 1:].tolist())
            camfits.append({"duv_px": list(d), "n": int(m.sum()), "fit": fc,
                            "shift_centre": float(np.hypot(fc["centre_yz"][0] - fitR["centre_yz"][0],
                                                           fc["centre_yz"][1] - fitR["centre_yz"][1]))
                            if fc["r"] is not None else None, "dr": (fc["r"] - fitR["r"]) if fc["r"] is not None else None})
        sens["camera"] = {"px": OPT["cam_px"], "runs": camfits,
                          "max_shift_centre": max(cf["shift_centre"] or 0 for cf in camfits)}
    unan = [i for i in sel if st[i]["votes"] == 9]
    sens["seed_unanimous"] = {"n": len(unan), "fit": fit_record([hits["near"][i]["pt"][1:] for i in unan]),
                              "theta": [st[i]["theta"] for i in unan]}
    # far lamp check: seed at the projection of the mirrored near fit, radius range scaled by the projected px/mm
    far = {"verdict": "not run"}
    if fitR["r"] is not None:
        xm = float(Pn[:, 0].mean())
        Cn = np.array([[xm, fitR["centre_yz"][0], fitR["centre_yz"][1]], [xm, fitR["centre_yz"][0], fitR["centre_yz"][1] + 1],
                       [xm, -fitR["centre_yz"][0], fitR["centre_yz"][1]], [xm, -fitR["centre_yz"][0], fitR["centre_yz"][1] + 1]])
        uvc, _ = C.project(cam, Cn)
        uvc = uvc + np.column_stack([np.zeros(len(uvc)), dv(uvc[:, 0])])  # the seed in native photo pixels
        kn, kf = np.linalg.norm(uvc[1] - uvc[0]), np.linalg.norm(uvc[3] - uvc[2])
        rr = fitR["r"] * kf
        fs = [round(float(x), 4) for x in (uvc[2][0], uvc[2][1], rr * OPT["far_r_scale"][0], rr * OPT["far_r_scale"][1])]
        raw = dict(raw, **{k_: v_ for k_, v_ in optics_trace(photo, fs).items() if k_ == "far"})
        fst = raw["far"]["stations"]
        fo = [s for s in fst if s["class"] == "ok"]
        if fo:
            fuv = np.array([[s["u"], s["v"]] for s in fo])
            shift["far"] = [round(float(dv(fuv[:, 0]).min()), 3), round(float(dv(fuv[:, 0]).max()), 3)]
            _, _, fobj, fpt = run_worker(base_blend, out, rays_for(cam, reg(fuv)), tag="optics_far")
            fm = [i for i in range(len(fo)) if nm(int(fobj[i])) == OPT["lamp"]["L"]]
            ff = fit_record(fpt[fm][:, 1:].tolist())
        else:
            ff = fit_record([])
        mir = [-fitR["centre_yz"][0], fitR["centre_yz"][1]]
        dcen = (float(np.hypot(ff["centre_yz"][0] - mir[0], ff["centre_yz"][1] - mir[1]))
                if ff["r"] is not None else None)
        drr = abs(ff["r"] - fitR["r"]) if ff["r"] is not None else None
        okf = dcen is not None and dcen <= OPT["far"]["dc"] and drr <= OPT["far"]["dr"]
        far = {"seed_px": fs, "px_per_mm_near_far": [kn, kf], "fit": ff, "mirrored_near_centre": mir, "d_centre": dcen,
               "d_r": drr, "classes": {c_: sum(s["class"] == c_ for s in fst) for c_ in ("ok", "weak", "split", "glare", "frame", "wiper")},
               "verdict": "consistent" if okf else "UNSURE (foreshortened)"}
    raw_sha = canon(raw)
    cls_count = {c_: sum(s["class"] == c_ for s in st) for c_ in ("ok", "weak", "split", "glare", "frame", "wiper")}
    side_R = dict(fitR, samples_xyz=Pn.tolist(), trace_uv=uv_st[sel].tolist(), trace_theta=[st[i]["theta"] for i in sel],
                  x_mean=float(Pn[:, 0].mean()) if len(Pn) else None, misses=misses, classes=cls_count, measured=True)
    side_L = dict(fitR, centre_yz=[-fitR["centre_yz"][0], fitR["centre_yz"][1]] if fitR["r"] is not None else [None, None],
                  arc_deg=[(180.0 - fitR["arc_deg"][1]) % 360, (180.0 - fitR["arc_deg"][0]) % 360]
                  if fitR["arc_deg"][0] is not None else [None, None],
                  samples_xyz=[[x, -y, z] for x, y, z in Pn.tolist()], x_mean=side_R["x_mean"], measured=False,
                  mirrored="R", far_check=far["verdict"])
    w_obj = lambda g: [h["obj"] for h in hits[g]]
    nb = len(blade)
    wip = {"blade": [{"u": b["u"], "top_uv": [b["u"], b["top"]], "bottom_uv": [b["u"], b["bottom"]], "dv_px": float(dv(b["u"])),
                      "top": hits["blade"][i], "bottom": hits["blade"][nb + i], "centre": hits["blade"][2 * nb + i]}
                     for i, b in enumerate(blade)],
           "arm": [{"v": a["v"], "left_uv": [a["left"], a["v"]], "right_uv": [a["right"], a["v"]],
                    "dv_px": [float(dv(a["left"])), float(dv(a["right"]))],
                    "left": hits["arm"][i], "right": hits["arm"][len(arm) + i], "centre": hits["arm"][2 * len(arm) + i]}
                   for i, a in enumerate(arm)],
           # c3 ruling-i4b §4: the arm's run on the bumper from its lowest read row to the pivot, and the pivot centre
           "arm_ext": [{"v": e["v"], "uv": [e["u"], e["v"]], "dv_px": float(dv(e["u"])), "centre": hits["arm_ext"][i]}
                       for i, e in enumerate(ext)],
           "pivot": dict(piv, uv=[piv["u"], piv["v"]], dv_px=float(dv(piv["u"])) if piv["u"] is not None else None,
                         centre=hits["pivot"][0] if hits["pivot"] else None),
           "objects": sorted({o for o in w_obj("blade") + w_obj("arm") + w_obj("arm_ext") + w_obj("pivot") if o}),
           "misses": sum(o is None for o in w_obj("blade") + w_obj("arm") + w_obj("arm_ext") + w_obj("pivot"))}
    payload = _rd({
        "ruling": "c3 final ruling Item 1: reflector boundary on the immutable c2 cover (cover-surface projection)",
        "inputs": {"photo_sha256": LR.sha256(photo), "camera_sha256": LR.sha256(camera), "base_blend_sha256": bsha,
                   "base": gj["base"], "raw_trace_sha256": raw_sha, "opt_sha256": canon(OPT)},
        "registration": {"rule": "c3 ruling-i4 §1: cast at (u, v - dv(u)); *_uv fields are native photo pixels",
                         "front_dv_u": dv_rec, "front_dv_u_sha256": canon(dv_rec), "shift_px": shift},
        "verdict": verdict, "why": why, "support_rule": OPT["support"],
        "R": side_R, "L": side_L,
        "masks": {"wiper_polygons_px": raw["wiper_px"]["polygons"],
                  "glare_theta": [s["theta"] for s in st if s["class"] == "glare"],
                  "frame_theta": [s["theta"] for s in st if s["class"] == "frame"],
                  "wiper_theta": [s["theta"] for s in st if s["class"] == "wiper"],
                  "weak_theta": [s["theta"] for s in st if s["class"] == "weak"],
                  "split_theta": [s["theta"] for s in st if s["class"] == "split"]},
        "divider": [dict(uv=[d["u"], d["v"]], **hits["divider"][i]) for i, d in enumerate(raw["divider_px"])],
        "wiper": wip, "sensitivity": sens, "far": far}, 4)
    receipt = {"payload_sha256": canon(payload), "raw": raw, "near_hits": hits["near"],
               "names_hit": sorted({h["obj"] for g in hits for h in hits[g] if h["obj"]})}
    (out / "lamp_optics.json").write_text(json.dumps(payload, indent=1))
    (out / "lamp_optics_receipt.json").write_text(json.dumps(receipt, indent=1))
    # overlay: near window x3 with the classes, the fit and the wiper
    k3, (u0, u1, v0, v1) = 3, OPT["near"]["window"]
    img = Image.open(photo).convert("RGB").crop((u0, v0, u1, v1)).resize(((u1 - u0) * k3, (v1 - v0) * k3), Image.LANCZOS)
    dr = ImageDraw.Draw(img)
    col = {"ok": (255, 0, 0), "weak": (255, 200, 0), "split": (255, 120, 0), "glare": (255, 0, 255), "frame": (0, 160, 255),
           "wiper": (0, 200, 0)}
    for s in st:
        x, y = (s["u"] - u0) * k3, (s["v"] - v0) * k3
        dr.ellipse([x - 4, y - 4, x + 4, y + 4], outline=col[s["class"]], width=2)
    for poly in raw["wiper_px"]["polygons"]:
        dr.polygon([((p[0] - u0) * k3, (p[1] - v0) * k3) for p in poly], outline=(0, 200, 0))
    for d in raw["divider_px"]:
        x, y = (d["u"] - u0) * k3, (d["v"] - v0) * k3
        dr.ellipse([x - 3, y - 3, x + 3, y + 3], outline=(0, 255, 255), width=2)
    if fitR["r"] is not None:
        a = np.radians(np.arange(0, 360, 2.0))
        Pc = np.column_stack([np.full(len(a), side_R["x_mean"]), fitR["centre_yz"][0] + fitR["r"] * np.cos(a),
                              fitR["centre_yz"][1] + fitR["r"] * np.sin(a)])
        uvc, _ = C.project(cam, Pc)
        uvc = uvc + np.column_stack([np.zeros(len(uvc)), dv(uvc[:, 0])])
        dr.line([((p[0] - u0) * k3, (p[1] - v0) * k3) for p in uvc] + [((uvc[0][0] - u0) * k3, (uvc[0][1] - v0) * k3)],
                fill=(255, 255, 0), width=2)
    img.save(out / "optics_near_x3.png")
    return payload, receipt


def freeze_optics(payload, receipt, ref=None, targets=None):
    """Write the receipt into ref/ and bind it and the payload into the face targets (c3 Item 1)."""
    import lamp as LR
    ref = Path(ref or REF)
    tp = Path(targets or ref / "face_targets.json")
    rp = ref / "lamp_optics_receipt.json"
    rp.write_text(json.dumps(receipt, indent=1) + "\n")
    t = json.loads(tp.read_text())
    t["lamp_optics"] = payload
    t["lamp_optics_receipt"] = {"path": rp.name, "sha256": LR.sha256(rp)}
    tp.write_text(json.dumps(t, indent=1) + "\n")
    return t


def optics_controls(out, blend, lamp_read):
    """c3 Item 1 negative controls: each mutation of the frozen binding must make lamp.py::load_read refuse with the
    named row. Mutations 3-6 are forged consistently (payload, receipt and targets shas regenerated) so that only the
    binding under test can catch them."""
    import copy, io, os, shutil
    import lamp as LR
    out = _mk(Path(out))
    t0 = json.loads((REF / "face_targets.json").read_text())
    rec0 = json.loads((REF / t0["lamp_optics_receipt"]["path"]).read_text())

    def ref_copy(name):
        d = out / f"ref_{name}"
        if d.exists():
            shutil.rmtree(d)
        d.mkdir()
        for e in REF.iterdir():
            if e.name not in ("cameras", "face_targets.json", t0["lamp_optics_receipt"]["path"]):
                os.symlink(e.resolve(), d / e.name)
        shutil.copytree(REF / "cameras", d / "cameras")
        return d

    def forge(d, t, rec):  # regenerate the payload sha in the receipt and the receipt sha in the targets
        rec["payload_sha256"] = canon(t["lamp_optics"])
        rp = d / t["lamp_optics_receipt"]["path"]
        rp.write_text(json.dumps(rec, indent=1) + "\n")
        t["lamp_optics_receipt"]["sha256"] = LR.sha256(rp)
        return t

    def refit(o, P):
        f = _rd(fit_record(np.asarray(P)[:, 1:].tolist()), 4)
        for side, sg in (("R", 1), ("L", -1)):
            if side in o:
                o[side].update({k: f[k] for k in ("n", "r", "residual_p95", "residual_max", "span_deg", "max_gap_deg")})
                o[side]["centre_yz"] = [sg * f["centre_yz"][0], f["centre_yz"][1]]
                o[side]["samples_xyz"] = [[x, sg * y, z] for x, y, z in P]
        o["verdict"] = support_verdict(f)[0]

    def run(name, expect, mutate):
        d = ref_copy(name)
        t, rec = copy.deepcopy(t0), copy.deepcopy(rec0)
        (d / t["lamp_optics_receipt"]["path"]).write_text(json.dumps(rec0, indent=1) + "\n")
        t = mutate(d, t, rec) or t
        err, old = io.StringIO(), sys.stderr
        sys.stderr, code = err, 0
        try:
            LR.load_read(lamp_read, blend, t, ref=d)
        except SystemExit as e:
            code = e.code
        finally:
            sys.stderr = old
        rows = LR.optics_check(t, d)
        ok = code not in (0, None) and any(expect in r for r in rows)
        return {"control": name, "expect_row": expect, "exit": code, "rows": rows, "message": err.getvalue().strip(),
                "result": "FAIL as required" if ok else "DID NOT FAIL"}

    def c1(d, t, rec):  # target y +0.50, the old receipt kept
        o = t["lamp_optics"]
        o["R"]["centre_yz"][0] += 0.5
        o["R"]["samples_xyz"] = [[x, y + 0.5, z] for x, y, z in o["R"]["samples_xyz"]]

    def c2(d, t, rec):  # the camera file changed
        cp = d / OPT["camera"]
        cj = json.loads(cp.read_text()); cj["location"][0] += 0.01
        cp.write_text(json.dumps(cj, indent=1))

    def c3(d, t, rec):  # read from another base blend (the L2.4 base), everything else regenerated
        t["lamp_optics"]["inputs"]["base_blend_sha256"] = "f" * 64
        return forge(d, t, rec)

    def c4(d, t, rec):  # one side removed
        del t["lamp_optics"]["L"]
        return forge(d, t, rec)

    def c5(d, t, rec):  # regenerated from the old input hashes with a different value (samples y +0.50, refitted)
        o = t["lamp_optics"]
        refit(o, [[x, y + 0.5, z] for x, y, z in o["R"]["samples_xyz"]])
        return forge(d, t, rec)

    def c6(d, t, rec):  # the open arc cut to 11 points, the receipt's hits cut to match
        o = t["lamp_optics"]
        keep = o["R"]["trace_theta"][:11]
        st = rec["raw"]["near"]["stations"]
        for i, s_ in enumerate(st):
            if s_["theta"] not in keep:
                rec["near_hits"][i]["obj"] = None
        o["R"]["trace_uv"], o["R"]["trace_theta"] = o["R"]["trace_uv"][:11], keep
        refit(o, o["R"]["samples_xyz"][:11])
        o["verdict"] = "open_arc"
        return forge(d, t, rec)

    def c7(d, t, rec):  # ruling-i4 §1: the raw (native-pixel) Item 1 read, frozen consistently as it was at 3a28eb6
        arc = json.loads((REF / "lamp_optics_raw_i1.json").read_text())
        t["lamp_optics"] = arc["payload"]
        rec.clear(); rec.update(arc["receipt"])
        rp = d / t["lamp_optics_receipt"]["path"]
        rp.write_text(json.dumps(rec, indent=1) + "\n")
        t["lamp_optics_receipt"]["sha256"] = LR.sha256(rp)
        return t

    res = [run("y+0.50 old receipt", "payload sha256 differs from the receipt", c1),
           run("camera sha changed", "camera sha256 changed", c2),
           run("c2 base blend sha changed", "base blend sha256 is not the guard base", c3),
           run("one side removed", "side L trace missing", c4),
           run("payload regenerated, different value", "R samples do not project onto the re-traced stations", c5),
           run("open arc cut to 11 points", "support rule UNSURE", c6),
           run("raw (unshifted) read", "read constants (face.OPT) changed", c7)]
    base = LR.optics_check(t0)
    rep = {"baseline_rows": base, "controls": res,
           "pass": not base and all(r["result"] == "FAIL as required" for r in res)}
    (out / "optics_controls.json").write_text(json.dumps(rep, indent=1))
    for r in res:
        print(f"{r['result']:17s} exit {r['exit']}  {r['control']}: {[x for x in r['rows'] if r['expect_row'] in x] or r['rows']}")
    print("baseline rows:", base, "PASS" if rep["pass"] else "FAIL")
    return 0 if rep["pass"] else 1


def _mk(p):
    p.mkdir(parents=True, exist_ok=True)
    return p


def main(argv=None):
    import argparse
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["optics-controls"]:  # c3 Item 1 controls: python3 face.py optics-controls --blend B --lamp-read R --out D
        q = argparse.ArgumentParser(prog="face.py optics-controls")
        q.add_argument("--blend", required=True)
        q.add_argument("--lamp-read", required=True)
        q.add_argument("--out", required=True)
        b = q.parse_args(argv[1:])
        return optics_controls(b.out, b.blend, b.lamp_read)
    if argv[:1] == ["optics"]:  # c3 Item 1: python3 face.py optics --base-blend c2.blend --out DIR
        q = argparse.ArgumentParser(prog="face.py optics")
        q.add_argument("--base-blend", required=True)
        q.add_argument("--out", required=True)
        q.add_argument("--freeze", action="store_true", help="write ref/lamp_optics_receipt.json and the targets' lamp_optics")
        b = q.parse_args(argv[1:])
        pl, rec = read_lamp_optics(b.base_blend, b.out)
        if b.freeze:
            freeze_optics(pl, rec)
        print(json.dumps({k: pl[k] for k in ("verdict", "why")}), json.dumps({k: pl["R"][k] for k in (
            "n", "centre_yz", "r", "residual_p95", "span_deg", "max_gap_deg", "arc_deg", "classes")}), pl["far"]["verdict"])
        return 0
    p = argparse.ArgumentParser(prog="face.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True)
    p.add_argument("--targets", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--camera", default=str(REF / "cameras" / "photo-front.json"))
    p.add_argument("--lines", default=str(REF / "lines" / "photo-front.json"))
    p.add_argument("--lamp-read", required=True, help="lamp.py's lamp_read.json for this blend")
    p.add_argument("--controls", action="store_true")
    p.add_argument("--mutate", help="L2.5 control: worker mutation, JSON text or a JSON file ({ops: [...]} or {move: ...})")
    p.add_argument("--relabel-grille", type=int, default=0, help="L2.5 control: relabel N correct near-grille sites")
    p.add_argument("--unsplit-ref", help="worker dir of the same-stage unsplit control build (chin XOR rows)")
    p.add_argument("--freeze", action="store_true", help="write ref/frozen_l24.* from this blend (the L2.4 base only)")
    p.add_argument("--freeze-ref1", action="store_true", help="write ref/frozen_ind_ref1.* (D-a1 ref-1 blend only)")
    p.add_argument("--build-py", help="the build.py the blend was built from (provenance)")
    p.add_argument("--guard", help="ref/guard.json: the protected-row delta roster against the frozen base (c3 Item 5)")
    p.add_argument("--drop-row", help="control only: drop the row with this stable ID before the guard")
    p.add_argument("--base-blend")
    p.add_argument("--ycs-neg-blend", help="the candidate built with YCS + 2.0 (control)")
    a = p.parse_args(argv)
    if a.controls and not (a.base_blend and a.ycs_neg_blend):
        C.die("--controls needs --base-blend (the previous candidate's blend) and --ycs-neg-blend")
    return cmd(a)


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1:][:1] == ["_worker"]:
        worker(sys.argv[sys.argv.index("--") + 2])
    else:
        sys.exit(main())
