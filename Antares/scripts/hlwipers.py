"""Headlamp wash-wiper arms (R50-03) - WITHDRAWN (REVIEW.md Step 140).

The owner's rule is no headlamp wipers (README "Headlamps: no headlamp wipers"; his trim sheet in
agents/OWNER_REMARKS.md; Step 8 and c6 Item 0). His word wins over photographs of cars that have them. `build`
therefore refuses to run, and `remove` deletes the arms that Step 128 added:

    Blender -b X.blend --python-exit-code 1 -P hlwipers.py -- remove OUT.blend

`remove` deletes every object named like a headlamp wiper, prints GATE lines (none left, every other object
unchanged) and exits non-zero if a gate fails. The rest of this docstring records the withdrawn build.

Former build: two dark arms lying along the lower part of each headlamp lens.

Read from the owner photo (photo-front, registered camera): each arm has its pivot post at the OUTBOARD-lower corner,
below the lens bottom edge; the arm rises inboard onto the lens and runs as a blade across its lower part, with a small
step (raised, thinner blade head) on the inboard end. Both lamps show the same, mirrored.

The near (+y) arm is built from the photo trace: each trace pixel is cast from the photo camera onto the model and the
arm centre is placed on that ray at its standoff in front of the surface (parallax). The far (-y) arm is the mirror and is
checked independently against the far-lamp trace. Each arm is one closed swept solid (rectangular section, mitred
corners): the blade and elbow keep GAP air to the lens, ledge and frames; the post is seated SEAT mm into `body`
(a designed contact pad). Material: existing dark matt `Rubber`.

    Blender -b BASE.blend --python-exit-code 1 -P hlwipers.py -- build OUT.blend [missing|thin|top ...]
    Blender -b X.blend    --python-exit-code 1 -P hlwipers.py -- measure

Controls: missing = delete hlwiper_L (must fail the pair check); thin = 0.2 mm arm depth (must fail the 0.4 mm print
floor); top = arms moved to the top of the lens (must fail the photo centre-line gate; the blind must-lose control).
`build` writes OUT.blend and OUT.gates.json and prints one GATE line per gate. Idempotent: existing arms are replaced.
"""
import json, math, re, sys
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

REF = Path(__file__).resolve().parents[1] / 'agents' / 'ref'
NAMES = {'L': 'hlwiper_L', 'R': 'hlwiper_R'}        # front faces -x: car left is -y (far lamp in photo-front), right +y
MAT = 'Rubber'                                       # existing dark matt material
CLEAR = ('headlamp', 'lamp_ledge', 'lamp_frame_low', 'lamp_frame_in', 'lamp_frame_top', 'indicator', 'ind_frame_low')
SEATS = ('body', 'bumper_front_skin')
GAP, SEAT = 0.15, 0.20                               # blade air to lens; post contact pad depth into body
T_ARM, POST_FRONT = 0.50, -72.30                     # arm depth (x); post front plane
H_POST, H_ELBOW, H_BLADE, H_HEAD, HEAD_RAISE = 0.90, 0.60, 0.62, 0.45, 0.22   # photo: arm 23 px, head 16 px tall
PRINT_FLOOR, AIR_MIN, SEAT_MAX, CL_TOL, BB_TOL, MIRROR_TOL = 0.40, 0.10, 0.30, 0.40, 0.30, 0.01
# Photo trace, photo-front full-res px (3410 x 2274), arm centre line, read on 4x gridded crops (p13/work/grid_*.png).
NEAR = [('post0', 2040, 1503), ('pivot', 2047, 1478), ('elbow', 2063, 1456), ('blade0', 2084, 1439),
        ('step', 2158, 1435), ('end', 2211, 1429)]
FAR = [('pivot', 3071, 1330), ('elbow', 3056, 1308), ('blade0', 3040, 1305), ('mid', 3000, 1313), ('end', 2930, 1319)]
# Lens bottom edge in the photo at arm-free columns (last bright row, same px space; p13/REPORT.md). The model edge is
# found the same way by ray (last row that still hits `headlamp`); the mean difference is the local registration.
NEAR_EDGE = [(1990, 1468), (2030, 1459), (2230, 1435), (2250, 1431)]
FAR_EDGE = [(2860, 1345), (2880, 1339), (2900, 1336)]
# Photo-read target bbox for the +y arm: the near photo trace ray-cast onto the lens plus standoff (y/z from the photo,
# x from the lens surface + GAP + depth); frozen from the accepted build so later edits that move the arm fail; +-BB_TOL
TARGET = {'x': (-72.37, -71.38), 'y': (12.15, 17.73), 'z': (16.44, 18.50)}
CATALOGUE = {'x': (-72.5, -71.9), 'y': (13.0, 19.5), 'z': (18.0, 18.9)}  # R50-03 text; post side and y span disagree with photo

CAM = json.load(open(REF / 'cameras' / 'photo-front.json'))
W, H = CAM['width'], CAM['height']
F = CAM['lens_mm'] / CAM['sensor_width_mm'] * W
Q = Quaternion(CAM['rotation_quat_wxyz']); QI = Q.inverted(); C = Vector(CAM['location'])

_bvh = {}


def bvh(name):
    if name not in _bvh:
        o = bpy.data.objects[name]; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
        bm = bmesh.new(); bm.from_mesh(ev.to_mesh()); bm.transform(o.matrix_world); ev.to_mesh_clear()
        _bvh[name] = BVHTree.FromBMesh(bm)
    return _bvh[name]


def raydir(u, v):
    return (Q @ Vector(((u - W / 2) / F, -(v - H / 2) / F, -1))).normalized()


def project(p):
    c = QI @ (Vector(p) - C)
    return np.array((W / 2 + F * c.x / -c.z, H / 2 - F * c.y / -c.z))


def first_hit(o, d, names):
    best = None
    for n in names:
        loc, nrm, i, dist = bvh(n).ray_cast(o, d)
        if loc is not None and (best is None or dist < best[1]):
            best = (loc, dist, n)
    return best


def frontmost(y, z, names=CLEAR + SEATS, dy=0.15, dz=0.10):
    xs = []
    for yy in (y - dy, y, y + dy):
        for zz in (z - dz, z, z + dz):
            for sy in (1, -1):                        # both lamps: the mirrored arm must clear the other side too
                h = first_hit(Vector((-90, sy * yy, zz)), Vector((1, 0, 0)), names)
                if h: xs.append(h[0].x)
    return min(xs)


def trace_point(u, v, standoff):
    """Arm centre on the camera ray through (u, v), `standoff` mm in front (-x) of the surface the ray hits."""
    d = raydir(u, v); h = first_hit(C, d, CLEAR + SEATS)
    t = (h[0].x - standoff - C.x) / d.x
    return C + d * t, h[2]


def near_path():
    pts = {}
    for k, u, v in NEAR:
        s = 0.45 if k in ('post0', 'pivot') else GAP + T_ARM / 2
        pts[k] = trace_point(u, v, s)[0]
    yz = {k: np.array((p.y, p.z)) for k, p in pts.items()}
        # the arm bar is rigid: one straight line through blade0 and step; the head (step..end) sits HEAD_RAISE above it
    (y0, z0), (y1, z1) = yz['blade0'], yz['step']
    yz['end'] = np.array((yz['end'][0], z0 + (yz['end'][0] - y0) * (z1 - z0) / (y1 - y0)))
    yp = 0.5 * (yz['post0'][0] + yz['pivot'][0])     # post is vertical at the pivot's y
    return yz, yp, pts


def stations(variant):
    """Arm sweep (centre yz, height, normal offset) from the pivot to the inboard end, and the post box, for the +y arm."""
    yz, yp, _ = near_path()
    dz = 3.2 if variant == 'top' else 0.0             # control: whole arm lifted to the top of the lens
    pv = np.array((yp, yz['pivot'][1] + dz))
    el, b0, st, en = (yz[k] + (0, dz) for k in ('elbow', 'blade0', 'step', 'end'))

    def toward(a, b, d):                              # point d mm from a toward b (short size transitions)
        return a + (b - a) * d / np.linalg.norm(b - a)
    root = pv - 0.2 * (el - pv) / np.linalg.norm(el - pv)    # arm root starts inside the post
    path = [(root, H_ELBOW, 0.0), (pv, H_ELBOW, 0.0), (el, H_ELBOW, 0.0), (0.5 * (el + b0), 0.5 * (H_ELBOW + H_BLADE), 0.0), (b0, H_BLADE, 0.0)]
    path += [(b0 + f * (st - b0), H_BLADE, 0.0) for f in (0.25, 0.5, 0.75)]
    path += [(st, H_BLADE, 0.0), (toward(st, en, 0.12), H_HEAD, HEAD_RAISE)]
    path += [(st + f * (en - st), H_HEAD, HEAD_RAISE) for f in (0.4, 0.7)] + [(en, H_HEAD, HEAD_RAISE)]
    post = dict(y=(yp - H_POST / 2, yp + H_POST / 2), z=(yz['post0'][1] - 0.2 + dz, yz['pivot'][1] + 0.3 + dz))
    return path, post


def sweep(path, t_arm):
    P = [p[0] for p in path]; sec = []
    for i, (c, h, rz) in enumerate(path):
        tin = (c - P[i - 1]) / np.linalg.norm(c - P[i - 1]) if i > 0 else None
        tout = (P[i + 1] - c) / np.linalg.norm(P[i + 1] - c) if i < len(P) - 1 else None
        t = tin if tout is None else tout if tin is None else (tin + tout) / np.linalg.norm(tin + tout)
        n = np.array((-t[1], t[0]))                   # in-plane normal (+90 deg in y-z); mitred at joints
        sc = 1.0 if tin is None or tout is None else 1.0 / float(np.dot(np.array((-tin[1], tin[0])), n))
        cs = []
        for q in (c + (0, rz) - n * h / 2 * sc, c + (0, rz) + n * h / 2 * sc):   # rz: head raised in world z
            y, z = float(q[0]), float(q[1]); back = frontmost(y, z) - GAP
            cs.append(((back, y, z), (back - t_arm, y, z)))
        sec.append((cs[0][0], cs[1][0], cs[1][1], cs[0][1]))   # back-lo, back-hi, front-hi, front-lo
    verts = [v for s in sec for v in s]; faces = []
    for i in range(len(sec) - 1):
        a, b = 4 * i, 4 * (i + 1)
        faces += [(a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k) for k in range(4)]
    faces += [(3, 2, 1, 0), (4 * len(sec) - 4, 4 * len(sec) - 3, 4 * len(sec) - 2, 4 * len(sec) - 1)]
    return verts, faces


def post_box(post, seated):
    """Hexahedron: bottom corners seated SEAT mm into body (contact pad), top corners GAP clear; flat front."""
    (y0, y1), (z0, z1) = post['y'], post['z']; v = []
    for z in (z0, z1):
        for y in (y0, y1):
            # top corners sit 0.08 mm deeper than the arm rule so the arm's root is enclosed by the post
            back = frontmost(y, z, SEATS, dz=0.0) + SEAT if (seated and z == z0) else frontmost(y, z) - GAP + 0.08
            v += [(back, y, z), (POST_FRONT, y, z)]
    # v: 0 b(y0,z0) 1 f(y0,z0) 2 b(y1,z0) 3 f(y1,z0) 4 b(y0,z1) 5 f(y0,z1) 6 b(y1,z1) 7 f(y1,z1)
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return v, faces


def mesh_from(name, verts, faces):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return me


def build_arm(variant):
    """+y arm: swept arm unioned (exact boolean) with the post box; returns a new mesh and the post box."""
    path, post = stations(variant)
    sv, sf = sweep(path, 0.20 if variant == 'thin' else T_ARM)
    pv, pf = post_box(post, variant != 'top')
    oa = bpy.data.objects.new('_hl_arm', mesh_from('_hl_arm', sv, sf)); ob = bpy.data.objects.new('_hl_post', mesh_from('_hl_post', pv, pf))
    bpy.context.scene.collection.objects.link(oa); bpy.context.scene.collection.objects.link(ob)
    m = oa.modifiers.new('u', 'BOOLEAN'); m.operation = 'UNION'; m.solver = 'EXACT'; m.object = ob
    dg = bpy.context.evaluated_depsgraph_get(); ev = oa.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    for o in (oa, ob):
        d = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(d)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return me, post


def make_object(name, me, post, mirror):
    me.name = name
    if mirror:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.scale(bm, vec=(1, -1, 1), verts=bm.verts)
        bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(bpy.data.materials[MAT])
    for p in me.polygons: p.material_index = 0
    sgn = -1 if mirror else 1
    y0, y1 = sorted((sgn * post['y'][0], sgn * post['y'][1]))
    tag = [bool((y0 - 1e-3 <= p.center.y <= y1 + 1e-3) and (post['z'][0] - 1e-3 <= p.center.z <= post['z'][1] + 1e-3))
           for p in me.polygons]
    if 'hl_post' in me.attributes: me.attributes.remove(me.attributes['hl_post'])
    lay = me.attributes.new('hl_post', 'BOOLEAN', 'FACE'); lay.data.foreach_set('value', tag)
    o = bpy.data.objects.new(name, me)
    bpy.data.objects['headlamp'].users_collection[0].objects.link(o)
    return o


def remove_arms():
    for n in NAMES.values():
        o = bpy.data.objects.get(n)
        if o:
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me.users == 0: bpy.data.meshes.remove(me)
        _bvh.pop(n, None)


def build(variants):
    remove_arms()
    v = next((x for x in variants if x in ('thin', 'top')), 'cand')
    me, post = build_arm(v)
    make_object(NAMES['R'], me, post, False)
    make_object(NAMES['L'], me.copy(), post, True)
    if 'missing' in variants:
        o = bpy.data.objects[NAMES['L']]; bpy.data.objects.remove(o, do_unlink=True)


# ---------------------------------------------------------------- gates
def arm_bm(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.faces.ensure_lookup_table()
    return bm


def manifold(o):
    bm = arm_bm(o)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bad_v = sum(1 for v in bm.verts if not v.is_manifold)
    vol = bm.calc_volume(signed=True)
    t = BVHTree.FromBMesh(bm)
    pairs = [(a, b) for a, b in t.overlap(t) if a < b and not
             (set(v.index for v in bm.faces[a].verts) & set(v.index for v in bm.faces[b].verts))]
    bm.free()
    return nm, bad_v, vol, len(pairs)


def thickness(o):
    """Local wall: from every face centre a ray inward along -normal to the opposite face; minimum over faces."""
    bm = arm_bm(o); t = BVHTree.FromBMesh(bm); mn = 1e9
    for f in bm.faces:
        if f.calc_area() < 1e-4: continue
        c = f.calc_center_median(); n = f.normal
        loc, _, i, d = t.ray_cast(c - n * 1e-4, -n)
        if loc is not None and i != f.index and d + 1e-4 < mn:
            mn = d + 1e-4; where = tuple(round(x, 2) for x in c)
    bm.free(); print('THIN_AT', o.name, round(mn, 3), where); return mn


def samples(bm, mask=None):
    pts = []
    for f in bm.faces:
        if mask is not None and not mask[f.index]: continue
        vs = [v.co for v in f.verts]
        for a in np.linspace(0, 1, 6):
            for b in np.linspace(0, 1, 6):
                pts.append(vs[0].lerp(vs[1], a).lerp(vs[3].lerp(vs[2], a), b) if len(vs) == 4 else vs[0])
    return pts


def clearance(o):
    bm = arm_bm(o); post = [bool(x.value) for x in o.data.attributes['hl_post'].data]
    t = BVHTree.FromBMesh(bm)
    out = {'overlap_clear': 0, 'overlap_body_nonpost': 0, 'air_min': 1e9, 'air_blade_max': 0.0, 'seat_depth_max': 0.0}
    for n in CLEAR:
        out['overlap_clear'] += len(t.overlap(bvh(n)))
    for n in SEATS:
        out['overlap_body_nonpost'] += sum(1 for a, b in t.overlap(bvh(n)) if not post[a])
    nonpost = [not p for p in post]
    for p in samples(bm, nonpost):
        d, n = min((bvh(n).find_nearest(p)[3], n) for n in CLEAR)
        if d < out['air_min']:
            out['air_min'] = d; out['air_min_at'] = (tuple(round(c, 2) for c in p), n)
    # blade back face: seated against the lens (air at most 0.3 mm), so a small lens change keeps it close
    back = [f for f in bm.faces if not post[f.index] and f.normal.x > 0.9]
    for f in back:
        d = min(bvh(n).find_nearest(f.calc_center_median())[3] for n in CLEAR)
        out['air_blade_max'] = max(out['air_blade_max'], d)
    for p in samples(bm, post):
        for n in SEATS:
            loc, nrm, i, d = bvh(n).find_nearest(p)
            if loc is not None and (Vector(p) - loc).dot(nrm) < 0:
                out['seat_depth_max'] = max(out['seat_depth_max'], d)
    bm.free(); return out


def footprint(o, u):
    """Rows (photo-front px) where the arm itself is hit by the camera ray at column u: (top, bottom) or None."""
    t = arm_tree(o); rows = [v for v in np.arange(1200, 1560, 0.25) if t.ray_cast(C, raydir(u, v))[0] is not None]
    return (min(rows), max(rows)) if rows else None


_arm_t = {}


def arm_tree(o):
    if o.name not in _arm_t:
        bm = arm_bm(o); _arm_t[o.name] = BVHTree.FromBMesh(bm); bm.free()
    return _arm_t[o.name]


def poly_row(poly, u):
    for a, b in zip(poly[:-1], poly[1:]):
        if min(a[0], b[0]) <= u <= max(a[0], b[0]) and abs(b[0] - a[0]) > 1e-6:
            return a[1] + (u - a[0]) / (b[0] - a[0]) * (b[1] - a[1])
    return float('nan')


def model_edge_v(u, side):
    """Lowest row at column u whose ray from the photo camera still hits the lens first (model lens bottom edge)."""
    names = CLEAR + SEATS
    for v in np.arange(1250 if side == 'L' else 1380, 1520, 0.5):
        h = first_hit(C, raydir(u, v), names)
        if h and h[2] != 'headlamp':
            prev = first_hit(C, raydir(u, v - 0.5), names)
            if prev and prev[2] == 'headlamp': return v - 0.25
    return float('nan')


def photo_gate(o, side):
    """Centre line of the arm's own footprint in the photo-front camera vs the photo trace, column by column from the
    elbow to the inboard end (post excluded), plus the inboard end column. Vertical px -> mm at the arm."""
    tr = np.array([(u, v) for _, u, v in (NEAR if side == 'R' else FAR)], float)
    trc = tr[2:] if side == 'R' else tr[1:]            # elbow onward (near list starts post0, pivot)
    trc = trc[np.argsort(trc[:, 0])]
    vs = [o.matrix_world @ v.co for v in o.data.vertices]; mid = sum(vs, Vector()) / len(vs)
    pxv = abs(project(mid + Vector((0, 0, 1)))[1] - project(mid)[1])
    pxh = np.linalg.norm(project(mid + Vector((0, 1, 0))) - project(mid))
    # columns: elbow..end on the near arm; blade only on the far arm. Its post and elbow sit behind the blade in this
    # oblique view and the far lamp is ~0.6 mm horizontally out of register (see the inboard-end info), so the window
    # stops 24 px (~0.7 mm) short of the photo blade start.
    u0, u1 = (trc[0, 0] + 5, trc[-1, 0] - 3) if side == 'R' else (trc[0, 0] + 3, FAR[2][1] - 24)
    reg = []
    for u, ve in (NEAR_EDGE if side == 'R' else FAR_EDGE):
        reg.append(ve - model_edge_v(u, side))
    reg = float(np.mean(reg))
    dev, rel = [], []
    for u in np.arange(u0, u1 + 0.1, 2.0):
        fp = footprint(o, u)
        mc = 0.5 * (fp[0] + fp[1]) if fp else float('inf')
        pr = poly_row(trc, u)
        dev.append(abs(mc - pr) / pxv); rel.append(abs(mc + reg - pr) / pxv)
    # inboard end: the outermost column the arm reaches vs the photo end (horizontal mm)
    end_ph = tr[-1, 0]
    us = np.arange(end_ph - 40, end_ph + 40, 0.5)
    hit = [u for u in us if footprint_any(o, u)]
    end_m = (max(hit) if side == 'R' else min(hit)) if hit else float('inf')
    end_mm = abs(end_m - end_ph) / pxh
    return {'abs_mm': float(max(dev)), 'end_mm': float(end_mm), 'px_per_mm_v': float(pxv), 'px_per_mm_h': float(pxh),
            'edge_rel_mm': float(max(rel)), 'edge_registration_mm': reg / pxv, 'columns': [float(u0), float(u1)]}


def footprint_any(o, u):
    t = arm_tree(o)
    return any(t.ray_cast(C, raydir(u, v))[0] is not None for v in np.arange(1250, 1530, 0.5))


def bbox(o):
    vs = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    return {k: (float(vs[:, i].min()), float(vs[:, i].max())) for i, k in enumerate('xyz')}


def measure():
    G, lines = {}, []

    def gate(name, ok, msg):
        G[name] = {'pass': bool(ok), 'detail': msg}; lines.append(f"GATE {name}: {'PASS' if ok else 'FAIL'} {msg}")
    oL, oR = bpy.data.objects.get(NAMES['L']), bpy.data.objects.get(NAMES['R'])
    gate('pair_present', oL is not None and oR is not None, f"L={'yes' if oL else 'MISSING'} R={'yes' if oR else 'MISSING'}")
    arms = [(s, o) for s, o in (('L', oL), ('R', oR)) if o is not None]
    if oL and oR:
        a = np.array([tuple(v.co) for v in oL.data.vertices]); b = np.array([tuple(v.co) for v in oR.data.vertices])
        md = float(np.abs(a - b * (1, -1, 1)).max()) if a.shape == b.shape else float('inf')
        gate('pair_mirrored', md <= MIRROR_TOL, f"max |L - mirror(R)| = {md:.4f} mm (<= {MIRROR_TOL})")
    else:
        gate('pair_mirrored', False, 'one arm missing')
    for s, o in arms:
        nm, bv, vol, si = manifold(o)
        gate(f'{s}_closed_manifold', nm == 0 and bv == 0 and vol > 0 and si == 0,
             f"non-manifold edges {nm}, bad verts {bv}, volume {vol:.3f} mm3, self-intersections {si}")
        bb = bbox(o); tgt = {k: (v if s == 'R' else (v if k != 'y' else (-v[1], -v[0]))) for k, v in TARGET.items()}
        dev = max(abs(bb[k][i] - tgt[k][i]) for k in 'xyz' for i in (0, 1))
        gate(f'{s}_bbox', dev <= BB_TOL, 'bbox ' + ' '.join(f"{k} {bb[k][0]:.2f}..{bb[k][1]:.2f}" for k in 'xyz') +
             f"; max dev from photo target {dev:.3f} mm (<= {BB_TOL})")
        cat = {k: (v if s == 'R' else (v if k != 'y' else (-v[1], -v[0]))) for k, v in CATALOGUE.items()}
        G[f'{s}_catalogue_bbox_dev'] = {k: (round(bb[k][0] - cat[k][0], 2), round(bb[k][1] - cat[k][1], 2)) for k in 'xyz'}
        th = thickness(o)
        gate(f'{s}_print_floor', th >= PRINT_FLOOR, f"min local wall {th:.3f} mm (>= {PRINT_FLOOR})")
        cl = clearance(o)
        gate(f'{s}_seat', cl['overlap_clear'] == 0 and cl['overlap_body_nonpost'] == 0 and cl['air_min'] >= AIR_MIN
             and cl['seat_depth_max'] <= SEAT_MAX + 0.05,
             f"tri overlaps lens/ledge/frames {cl['overlap_clear']}, body overlaps outside post {cl['overlap_body_nonpost']}, "
             f"air min {cl['air_min']:.3f} mm (>= {AIR_MIN}) at {cl.get('air_min_at')}, blade back air max {cl['air_blade_max']:.3f} mm, "
             f"post seat depth max {cl['seat_depth_max']:.3f} mm (<= {SEAT_MAX + 0.05})")
        pg = photo_gate(o, s)
        if s == 'R':
            ok = pg['abs_mm'] <= CL_TOL and pg['end_mm'] <= CL_TOL
            gate('R_centre_line_photo', ok, f"near arm centre line vs photo trace max {pg['abs_mm']:.3f} mm, inboard end "
                 f"{pg['end_mm']:.3f} mm (both <= {CL_TOL}); lens-edge-relative {pg['edge_rel_mm']:.3f} mm; "
                 f"{pg['px_per_mm_v']:.1f} px/mm")
        else:
            ok = pg['edge_rel_mm'] <= CL_TOL
            gate('L_centre_line_photo', ok, f"far arm blade vs photo trace, lens-bottom-edge registered, max {pg['edge_rel_mm']:.3f} mm "
                 f"(<= {CL_TOL}); info: inboard end {pg['end_mm']:.3f} mm (horizontal, unregistered), absolute {pg['abs_mm']:.3f} mm with far lens-edge "
                 f"registration {pg['edge_registration_mm']:+.3f} mm; {pg['px_per_mm_v']:.1f} px/mm")
        G[f'{s}_photo'] = pg
    for l in lines: print(l, flush=True)
    G['all_pass'] = all(v['pass'] for k, v in G.items() if isinstance(v, dict) and 'pass' in v)
    print(f"GATE ALL: {'PASS' if G['all_pass'] else 'FAIL'}", flush=True)
    return G


WIPER = re.compile(r'hlwiper|headlamp[ _]?wiper', re.I)


def remove(out):
    """Delete the headlamp wiper arms; gate that none is left and that no other object changes."""
    def state():
        return {o.name: (o.type, len(o.data.vertices) if o.type == 'MESH' else 0,
                         tuple(round(v, 6) for v in o.matrix_world.translation)) for o in bpy.data.objects}
    before = state()
    gone = [o.name for o in bpy.data.objects if WIPER.search(o.name)]
    for name in gone:
        o = bpy.data.objects[name]; me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    after = state()
    left = [n for n in after if WIPER.search(n)]
    changed = [n for n in after if after[n] != before.get(n)]
    ok_none, ok_rest = not left, not changed and set(after) == set(before) - set(gone)
    print(f"GATE removed {gone}", flush=True)
    print(f"GATE no headlamp wiper left: {'PASS' if ok_none else 'FAIL ' + str(left)}", flush=True)
    print(f"GATE other objects unchanged ({len(after)}): {'PASS' if ok_rest else 'FAIL ' + str(changed)}", flush=True)
    if not (ok_none and ok_rest):
        raise SystemExit('remove: gate failed')
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'remove':
        remove(Path(a[1]))
    elif a[0] == 'build':
        raise SystemExit('withdrawn: the owner\'s rule is no headlamp wipers (README, OWNER_REMARKS.md); see REVIEW.md Step 140')
        out = Path(a[1]); build(a[2:])
        G = measure(); G['variant'] = a[2:] or ['cand']
        bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
        json.dump(G, open(out.with_suffix('.gates.json'), 'w'), indent=1, default=float)
    elif a[0] == 'measure':
        measure()
    elif a[0] == 'path':
        yz, yp, pts = near_path()
        for k, v in yz.items(): print('PATH', k, v.round(3), pts[k].x.__round__(3))
    else:
        raise SystemExit('usage: remove OUT.blend | measure | path  (build is withdrawn)')


main()
