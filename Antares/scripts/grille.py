"""Grille openings for the body (R50-04), v3.

Keeps the base grille exactly as it reads from the front: the opening outline
(the Step 120 intake), the two thin bright rods and the two slender uprights are
not moved. Only the flat dark panel behind the rods is recessed: everything
inside the opening, except the upright ridges, is cut back to a dark floor
about 1.0 mm behind the old panel face, so the grille reads as thin bright rails
over deep dark openings, as in the owner's photograph. The photograph shows three
slats over two openings, so a third rail with the rods' own cross-section is
added along the bottom edge of the opening, at the lower rod's stand-off from the
panel so it runs unbroken in front of the uprights; its ends stop 0.08 mm past
the outline, inside the solid around it. The cavity walls and floor are
dark (Shadow); the only bright elements are the rails. Everything is done with
EXACT booleans on the whole ``body`` mesh, inside the projection of the opening,
so the result stays one closed shell. ``bumper_front_skin`` is never touched.

Run headless on the study blend (one Blender process at a time):

  Blender -b base.blend --python-exit-code 1 -P grille.py -- build OUT.blend [controls...]
  Blender -b any.blend  --python-exit-code 1 -P grille.py -- gate SCRATCH_DIR
  Blender -b base.blend --python-exit-code 1 -P grille.py -- fit

``build`` gates the candidate against the input file (renders go next to OUT).
``gate`` gates the open file against the repo's Exterior-study.blend. ``fit``
prints the panel-face coefficients below from the base panel.

Controls: ``base`` (gate the input file as it is), ``shallow`` (0.2 mm recess),
``norods`` (the candidate with the rods and the rail removed, a blank dark
recess; saved next to OUT as the blind set's must-lose). Shallow is built on a
copy of the body, gated and discarded.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
REPO_BASE = HERE.parent / 'Exterior-study.blend'
PF_CAM = HERE.parent / 'agents' / 'ref' / 'cameras' / 'photo-front.json'

# Panel = body faces of these materials inside BOX; its boundary against the body
# colour is the opening outline, kept exactly.
PANEL_MATS = ('Graphite', 'Steel')
BOX = (-73.0, -69.0, 10.5, 16.5, 20.6)          # x0, x1, |y|, z0, z1

# Panel face S(y, z): smooth fit of the base panel front (``fit``), moved just
# behind every old panel point.
S_COEF = (-71.683049, 0.158924, 0.007992, 0.711193, -0.406850, -0.613027, 0.191091, 0.315805)
S_OFFSET = 0.0623

DEPTH = 1.00             # floor at S + DEPTH (old face + 1.04..1.10)
INSET = 0.012            # cut stays this far inside the opening outline
CUT_FRONT = -0.15        # cutter front: ahead of the old panel, well behind the rods' backs
PLUG_FRONT = 0.02        # plug front inside the old panel shell (behind its front face)
PLUG_BACK = 1.20         # floor backing
PLUG_OUT = 0.10          # plug reaches this far outside the outline, so the cut walls stay closed
UP_PAD = 0.0125          # upright bands: ridge base widened by this on each side
RAIL_ZC = 17.30          # bottom rail axis, clear above the opening bottom edge
RAIL_END = 0.08          # rail ends run this far past the outline into the solid around it
RAIL_SEG = 24
RAIL_FWD = True          # rail at the rods' stand-off (in front of the uprights) instead of flush with S

DEPTH_LO, DEPTH_HI = 0.80, 1.20
OUTLINE_TOL_PX = 1
SMEAR_MAX = 1            # 8-bit luma levels
LEDGE_PCT = 0.995        # bright = above the base's 99.5th percentile between the rails
RAIL_K = 1.6             # pixel is "rail" when its hit lies inside 1.6x the rail ellipse


def S(y, z):
    zz = z - 18.5
    Y = y * y / 81.0
    b = (1.0, zz, zz * zz, Y, Y * zz, Y * Y, Y * Y * zz, Y * Y * Y)
    return sum(c * v for c, v in zip(S_COEF, b)) + S_OFFSET


def in_box(co, pad=0.0):
    x0, x1, yh, z0, z1 = BOX
    return x0 - pad <= co.x <= x1 + pad and abs(co.y) <= yh + pad and z0 - pad <= co.z <= z1 + pad


def mat_names(ob):
    return [s.material.name if s.material else None for s in ob.material_slots]


# ---------------------------------------------------------------- outline
def outline(ob):
    """The opening outline: (y, z) of the panel's boundary loop against the body colour."""
    names = mat_names(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    pan = {f.index for f in bm.faces
           if names[f.material_index] in PANEL_MATS and in_box(f.calc_center_median())}
    adj = {}
    for e in bm.edges:
        lf = [f.index in pan for f in e.link_faces]
        if any(lf) and not all(lf):
            a, b = e.verts[0].index, e.verts[1].index
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
    bm.verts.ensure_lookup_table()
    start = next(iter(adj))
    loop, seen, cur = [start], {start}, start
    while True:
        nx = [n for n in adj[cur] if n not in seen]
        if not nx:
            break
        cur = nx[0]
        seen.add(cur)
        loop.append(cur)
    pts = [(bm.verts[i].co.y, bm.verts[i].co.z) for i in loop]
    xs = [bm.verts[i].co.x for i in loop]
    bm.free()
    if len(seen) != len(adj):
        raise RuntimeError('opening outline is not a single loop')
    return pts, xs


def poly_inside(pts, y, z):
    c = False
    n = len(pts)
    for i in range(n):
        y1, z1 = pts[i]
        y2, z2 = pts[(i + 1) % n]
        if (z1 > z) != (z2 > z) and y < y1 + (z - z1) * (y2 - y1) / (z2 - z1):
            c = not c
    return c


def half_width(pts, z):
    ys = []
    n = len(pts)
    for i in range(n):
        y1, z1 = pts[i]
        y2, z2 = pts[(i + 1) % n]
        if (z1 - z) * (z2 - z) <= 0 and z1 != z2:
            ys.append(y1 + (z - z1) * (y2 - y1) / (z2 - z1))
    return min(-min(ys), max(ys))


def inset_outline(pts, d):
    """Outline inset by ``d`` (straight top / bottom, sides follow the taper)."""
    zb = min(p[1] for p in pts)
    zt = max(p[1] for p in pts)
    zs = [zb + d + (zt - zb - 2 * d) * k / 120 for k in range(121)]
    side = []
    for z in zs:
        w = half_width(pts, z)
        dw = (half_width(pts, min(z + 0.03, zt - 1e-4)) - half_width(pts, max(z - 0.03, zb + 1e-4))) / 0.06
        side.append((w - d * math.sqrt(1 + dw * dw), z))
    right = side
    left = [(-y, z) for y, z in reversed(side)]
    return right + left          # counter-clockwise in (y, z)


def outset_outline(pts, d):
    """Outline grown by ``d`` (straight top / bottom, sides follow the taper)."""
    zb = min(p[1] for p in pts)
    zt = max(p[1] for p in pts)
    zs = [zb + 0.01 + (zt - zb - 0.02) * k / 120 for k in range(121)]

    def hw(z):
        ys = []
        n = len(pts)
        for i in range(n):
            y1, z1 = pts[i]
            y2, z2 = pts[(i + 1) % n]
            if (z1 - z) * (z2 - z) <= 0 and z1 != z2:
                ys.append(y1 + (z - z1) * (y2 - y1) / (z2 - z1))
        return max(-min(ys), max(ys))
    side = []
    for z in zs:
        dw = (hw(min(z + 0.03, zt - 0.005)) - hw(max(z - 0.03, zb + 0.005))) / 0.06
        side.append((hw(z) + d * math.sqrt(1 + dw * dw), z))
    right = [(side[0][0], zb - d)] + side + [(side[-1][0], zt + d)]
    left = [(-y, z) for y, z in reversed(right)]
    return right + left


# ---------------------------------------------------------------- mesh builders
def _new_obj(name, bm, mats):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.material_index = 1      # Graphite in the body's slot list
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.hide_render = True
    return ob


def slab(name, F, B, y0, y1, z0, z1, mats, ny=96, nz=40):
    """Closed solid between surfaces x = F(y, z) (front) and x = B(y, z) over a (y, z) rectangle."""
    bm = bmesh.new()
    ys = [y0 + (y1 - y0) * i / ny for i in range(ny + 1)]
    zs = [z0 + (z1 - z0) * k / nz for k in range(nz + 1)]
    fr = [[bm.verts.new((F(y, z), y, z)) for z in zs] for y in ys]
    bk = [[bm.verts.new((B(y, z), y, z)) for z in zs] for y in ys]
    for g in (fr, bk):
        for i in range(ny):
            for k in range(nz):
                bm.faces.new((g[i][k], g[i + 1][k], g[i + 1][k + 1]))
                bm.faces.new((g[i][k], g[i + 1][k + 1], g[i][k + 1]))
    ring = [(i, 0) for i in range(ny)] + [(ny, k) for k in range(nz)] + \
           [(i, nz) for i in range(ny, 0, -1)] + [(0, k) for k in range(nz, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        bm.faces.new((fr[a[0]][a[1]], fr[b[0]][b[1]], bk[b[0]][b[1]], bk[a[0]][a[1]]))
    return _new_obj(name, bm, mats)


def prism(name, pts, x0, x1, mats):
    """Planar (y, z) outline extruded along x from x0 to x1."""
    bm = bmesh.new()
    fr = [bm.verts.new((x0, y, z)) for y, z in pts]
    bk = [bm.verts.new((x1, y, z)) for y, z in pts]
    bm.faces.new(fr)
    bm.faces.new(bk[::-1])
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fr[i], fr[j], bk[j], bk[i]))
    return _new_obj(name, bm, mats)


def boolean(ob, cutter, op):
    m = ob.modifiers.new('g_' + op, 'BOOLEAN')
    m.operation = op
    m.solver = 'EXACT'
    m.operand_type = 'OBJECT'
    m.object = cutter
    m.material_mode = 'INDEX'
    m.use_self = False
    m.use_hole_tolerant = False
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.modifier_apply(modifier=m.name)


def drop(*obs):
    for o in obs:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)


def solid(name, F, B, outline_pts, mats, yz=None):
    """Slab between F and B, cut to a (y, z) outline (EXACT intersect)."""
    ys = [p[0] for p in outline_pts]
    zs = [p[1] for p in outline_pts]
    y0, y1, z0, z1 = yz or (min(ys) - 0.2, max(ys) + 0.2, min(zs) - 0.2, max(zs) + 0.2)
    s = slab(name, F, B, y0, y1, z0, z1, mats)
    p = prism(name + '_o', outline_pts, -80.0, -60.0, mats)
    boolean(s, p, 'INTERSECT')
    drop(p)
    return s


def union_all(obs):
    head = obs[0]
    for o in obs[1:]:
        boolean(head, o, 'UNION')
        drop(o)
    return head


# ---------------------------------------------------------------- base features
def face_key(vs, ids):
    return tuple(sorted(tuple(round(x, 5) for x in vs[i].co) for i in ids))


def base_features(ob):
    """Rods (Steel tubes across the opening), upright ridges, and what must not move."""
    names = mat_names(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    steel = {f.index for f in bm.faces if names[f.material_index] == 'Steel' and in_box(f.calc_center_median())}
    bm.faces.ensure_lookup_table()
    seen, rods = set(), []
    for f0 in steel:
        if f0 in seen:
            continue
        st, comp = [f0], []
        seen.add(f0)
        while st:
            f = bm.faces[st.pop()]
            comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index in steel and g.index not in seen:
                        seen.add(g.index)
                        st.append(g.index)
        vs = {v for f in comp for v in f.verts}
        ys = [v.co.y for v in vs]
        if max(ys) - min(ys) > 10:
            zs = [v.co.z for v in vs]
            mid = [v.co for v in vs if abs(v.co.y) < 0.3]
            ax = (max(c.x for c in mid) - min(c.x for c in mid)) / 2
            az = (max(zs) - min(zs)) / 2
            axis = []
            for i in range(-36, 37):
                yb = i * 0.25
                sl = [v.co.x for v in vs if abs(v.co.y - yb) < 0.08]
                if sl:
                    axis.append((yb, (max(sl) + min(sl)) / 2))
            rods.append(dict(faces=[f.index for f in comp], zc=(max(zs) + min(zs)) / 2, ax=ax, az=az, axis=axis,
                             y=(min(ys), max(ys))))
    ridges = []
    for sg in (-1, 1):
        side = [f for f in bm.faces if names[f.material_index] == 'Graphite' and in_box(f.calc_center_median())
                and abs(f.normal.y) > 0.3 and 3.5 < sg * f.calc_center_median().y < 5.0]
        ys = [v.co.y for f in side for v in f.verts]
        ridges.append((min(ys), max(ys)))
    rfaces = [f.index for f in bm.faces if names[f.material_index] == 'Graphite' and in_box(f.calc_center_median())
              and any(all(y0 - 1e-5 <= v.co.y <= y1 + 1e-5 for v in f.verts) for y0, y1 in ridges)]
    bm.free()
    vs = ob.data.vertices
    polys = ob.data.polygons
    keys = {face_key(vs, polys[i].vertices) for r in rods for i in r['faces']} | \
           {face_key(vs, polys[i].vertices) for i in rfaces}
    kverts = {tuple(vs[i].co) for r in rods for fi in r['faces'] for i in polys[fi].vertices} | \
             {tuple(vs[i].co) for fi in rfaces for i in polys[fi].vertices}
    print(f'FEATURES rods={len(rods)} ' + ' '.join(
        f'rod(z={r["zc"]:.3f} ax={r["ax"]:.3f} az={r["az"]:.3f} faces={len(r["faces"])})' for r in rods)
        + f' ridges={[(round(a, 4), round(b, 4)) for a, b in ridges]} ridge_faces={len(rfaces)}', flush=True)
    return dict(rods=rods, ridges=ridges, keys=keys, verts=kverts, nrod_faces=sum(len(r['faces']) for r in rods),
                nridge_faces=len(rfaces))


def rail_axis(feats):
    low = min(feats['rods'], key=lambda r: r['zc'])
    if not RAIL_FWD:
        return dict(zc=RAIL_ZC, ax=low['ax'], az=low['az'],
                    axis=[(i * 0.25, S(i * 0.25, RAIL_ZC) + low['ax']) for i in range(-40, 41)])
    # Same stand-off from the panel as the lower rod, so the rail passes in front of the uprights.
    off = {yb: x - S(yb, low['zc']) for yb, x in low['axis']}
    ys = sorted(off)
    def o(y):
        y = min(max(y, ys[0]), ys[-1])
        return off[min(ys, key=lambda k: abs(k - y))]
    return dict(zc=RAIL_ZC, ax=low['ax'], az=low['az'],
                axis=[(i * 0.25, S(i * 0.25, RAIL_ZC) + o(i * 0.25)) for i in range(-40, 41)])


def axis_x(r, y):
    a = r['axis']
    if y <= a[0][0]:
        return a[0][1]
    if y >= a[-1][0]:
        return a[-1][1]
    for (y0, x0), (y1, x1) in zip(a, a[1:]):
        if y0 <= y <= y1:
            return x0 + (x1 - x0) * (y - y0) / (y1 - y0)


def on_rail(axes, p, k=RAIL_K):
    for r in axes:
        if ((p.x - axis_x(r, p.y)) / r['ax']) ** 2 + ((p.z - r['zc']) / r['az']) ** 2 <= k * k:
            return True
    return False


# ---------------------------------------------------------------- build
def rail_obj(name, feats, pts, mats):
    """Tube of the lower rod's cross-section along the bottom edge; ends buried in the solid."""
    ra = rail_axis(feats)
    ye = max(half_width(pts, RAIL_ZC + s * ra['az'] * 0.5) for s in (-1, 0, 1)) + RAIL_END
    bm = bmesh.new()
    n = 160
    rings = []
    for i in range(n + 1):
        y = -ye + 2 * ye * i / n
        xc = axis_x(ra, y)
        rings.append([bm.verts.new((xc + ra['ax'] * math.cos(2 * math.pi * k / RAIL_SEG), y,
                                    RAIL_ZC + ra['az'] * math.sin(2 * math.pi * k / RAIL_SEG)))
                      for k in range(RAIL_SEG)])
    for a, b in zip(rings, rings[1:]):
        for k in range(RAIL_SEG):
            bm.faces.new((a[k], a[(k + 1) % RAIL_SEG], b[(k + 1) % RAIL_SEG], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    ob = _new_obj(name, bm, mats)
    steel = mat_names(bpy.data.objects['body']).index('Steel')
    for p in ob.data.polygons:
        p.material_index = steel
        p.use_smooth = True
    return ob


def make_cutters(feats, pts, o_in, mats, depth):
    plug = solid('_g_plug', lambda y, z: S(y, z) + PLUG_FRONT, lambda y, z: S(y, z) + PLUG_BACK,
                 outset_outline(pts, PLUG_OUT), mats)
    (l0, l1), (r0, r1) = sorted(feats['ridges'])
    zs = [p[1] for p in o_in]
    z0, z1 = min(zs) - 0.2, max(zs) + 0.2
    ys = [(-12.0, l0 - UP_PAD), (l1 + UP_PAD, r0 - UP_PAD), (r1 + UP_PAD, 12.0)]
    pieces = [solid(f'_g_c{i}', lambda y, z: S(y, z) + CUT_FRONT, lambda y, z, d=depth: S(y, z) + d, o_in, mats,
                    yz=(a, b, z0, z1)) for i, (a, b) in enumerate(ys)]
    return plug, union_all(pieces)


def box_verts(ob):
    return {tuple(round(c, 4) for c in v.co) for v in ob.data.vertices if in_box(v.co, 2.0)}


def finish_shading(ob, pts, depth, keep, old, ra=None):
    """Floor and cut walls -> Shadow (dark, no lit ledge), hidden plug faces -> body colour,
    the rail stays Steel, old faces keep their material; sharp new rims only."""
    names = [m.name if m else None for m in keep]
    steel, shadow, cavity = names.index('Steel'), names.index('Shadow'), names.index('Matte')
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)

    def new(f):
        return any(tuple(round(c, 4) for c in v.co) not in old for v in f.verts)

    newf = [f for f in bm.faces if in_box(f.calc_center_median(), 0.6) and new(f)]
    for f in newf:
        c = f.calc_center_median()
        # Rail = every vertex on the tube and a radial normal; cut fin walls the rail pierces stay dark.
        if ra and abs(f.normal.y) < 0.9 and all(on_rail([ra], v.co, 1.05) for v in f.verts):
            f.material_index = steel
            continue
        r = [v.co.x - S(v.co.y, v.co.z) for v in f.verts]
        if f.normal.x < -0.5 and all(abs(v - depth) < 2e-3 for v in r):
            f.material_index = shadow
        elif poly_inside(pts, c.y, c.z) and min(r) >= CUT_FRONT - 1e-3 and max(r) <= depth + 2e-3 \
                and abs(f.normal.x) < 0.7:
            f.material_index = shadow
        elif min(r) > PLUG_FRONT - 0.005:
            f.material_index = cavity
    ngons = [f for f in newf if len(f.verts) > 4]
    res = bmesh.ops.triangulate(bm, faces=ngons, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    newf = [f for f in newf if f.is_valid] + list(res['faces'])
    for f in newf:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2 and all(tuple(round(k, 4) for k in v.co) not in old for v in e.verts):
            if e.calc_face_angle(0) > math.radians(30):
                e.smooth = False     # bmesh maps this flag to the sharp_edge attribute
    bm.to_mesh(me)
    bm.free()


def build(ob, feats, pts, o_in, depth=DEPTH, rail=True):
    keep = list(ob.data.materials)
    old = box_verts(ob)
    plug, cut = make_cutters(feats, pts, o_in, keep, depth)
    boolean(ob, plug, 'UNION')
    boolean(ob, cut, 'DIFFERENCE')
    drop(plug, cut)
    if rail:
        r = rail_obj('_g_rail', feats, pts, keep)
        boolean(ob, r, 'UNION')
        drop(r)
    # the boolean collapses the duplicate Matte slot in the list (indices stay put)
    for i, m in enumerate(keep):
        ob.data.materials[i] = m
    finish_shading(ob, pts, depth, keep, old, rail_axis(feats) if rail else None)


def remove_rails(ob, feats):
    """Must-lose control: delete the rods and the rail, close the holes dark."""
    names = mat_names(ob)
    steel, shadow = names.index('Steel'), names.index('Shadow')
    axes = feats['rods'] + [rail_axis(feats)]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    dead = [f for f in bm.faces if f.material_index == steel and in_box(f.calc_center_median())
            and on_rail(axes, f.calc_center_median(), 1.3)]
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    res = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    for f in res['faces']:
        f.material_index = shadow
    bm.to_mesh(ob.data)
    bm.free()
    print(f'CONTROL norods removed_faces={len(dead)} filled_holes={len(res["faces"])}', flush=True)


# ---------------------------------------------------------------- geometry gates
def bvh(ob):
    return BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())


def hit_x(t, y, z):
    h = t.ray_cast(Vector((-90.0, y, z)), Vector((1, 0, 0)), 40)
    return h[0].x if h[0] else None


def thick(t, p, d):
    h = t.ray_cast(p + d * 1e-4, d, 10)
    return (h[0] - p).length if h[0] else None


def runs(vals, keyf):
    out = []
    cur = None
    for i, v in enumerate(vals):
        k = keyf(v)
        if cur and cur[0] == k:
            cur[2] = i
        else:
            cur = [k, i, i]
            out.append(cur)
    return out


class Lines:
    def __init__(self, label):
        self.label = label
        self.ok = True
        self.lines = []

    def __call__(self, name, ok, msg):
        self.ok &= ok
        s = f'GATE {self.label} {name} {"PASS" if ok else "FAIL"} {msg}'
        print(s, flush=True)
        self.lines.append(s)


def ref_geometry(ob):
    t = bvh(ob)
    grid = {}
    for z in DEPTH_ROWS:
        for y in depth_ys(None, z):
            x = hit_x(t, y, z)
            if x is not None:
                grid[(y, z)] = x
    return grid


# rows inside the openings: top strip, upper opening, lower opening (between the rails)
DEPTH_ROWS = (19.83, 19.15, 18.85, 18.55, 17.85, 17.60)


def depth_ys(feats, z):
    return [round(-8.6 + 0.1 * i, 2) for i in range(173)]


def geo_gate(ob, feats, grid, label, pts):
    t = bvh(ob)
    line = Lines(label)
    # 1. rods and uprights moved 0: every old face (by its exact vertex positions) is still there
    vs = ob.data.vertices
    cand_keys = {face_key(vs, p.vertices) for p in ob.data.polygons if in_box(p.center, 0.6)}
    missing = len(feats['keys'] - cand_keys)
    kd = KDTree(len(vs))
    for i, v in enumerate(vs):
        if in_box(v.co, 0.6):
            kd.insert(v.co, i)
    kd.balance()
    dmax = max((kd.find(Vector(c))[2] if kd.find(Vector(c))[0] else 9.0) for c in feats['verts'])
    line('rods_uprights_moved_0', missing == 0 and dmax <= 1e-6,
         f'rod_faces={feats["nrod_faces"]} upright_faces={feats["nridge_faces"]} faces_missing={missing} '
         f'max_vertex_move_mm={dmax:.1e} (must be 0)')
    # 2. opening depth behind the rails: floor x minus old panel face x, in the openings
    o_in = inset_outline(pts, 0.25)
    (l0, l1), (r0, r1) = sorted(feats['ridges'])
    dep, none, rows = [], 0, {}
    for (y, z), x0 in grid.items():
        if not poly_inside(o_in, y, z) or (l0 - 0.3 < y < l1 + 0.3) or (r0 - 0.3 < y < r1 + 0.3):
            continue
        x = hit_x(t, y, z)
        if x is None:
            none += 1
            continue
        dep.append(x - x0)
        rows.setdefault(z, []).append(x - x0)
    ok = len(dep) > 500 and none == 0 and all(DEPTH_LO <= v <= DEPTH_HI for v in dep)
    srt = sorted(dep)
    line('opening_depth', ok,
         f'n={len(dep)} min={srt[0]:.3f} median={srt[len(srt) // 2]:.3f} max={srt[-1]:.3f} mm '
         f'rows={{{", ".join(f"{z}:{sorted(v)[len(v) // 2]:.2f}" for z, v in sorted(rows.items()))}}} '
         f'no_hit={none} (all in {DEPTH_LO}..{DEPTH_HI})')
    return line


# ---------------------------------------------------------------- render gates
def cameras():
    sc = bpy.context.scene
    j = json.loads(PF_CAM.read_text())
    cam = bpy.data.objects.new('_g_pf', bpy.data.cameras.new('_g_pf'))
    sc.collection.objects.link(cam)
    cam.location = j['location']
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = j['rotation_quat_wxyz']
    cam.data.type = j['type']
    cam.data.lens = j['lens_mm']
    cam.data.sensor_width = j.get('sensor_width_mm') or 36
    cam.data.sensor_fit = j.get('sensor_fit') or 'AUTO'
    cam.data.clip_start = 1
    cam.data.clip_end = 2000
    bpy.context.view_layer.update()
    c02 = {m.frame: m.camera for m in sc.timeline_markers}[2]
    return [('pf', cam, 1440, 960), ('c02', c02, 1440, 893)]


def region(cam, w, h, pad=40):
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    x0, x1, yh, z0, z1 = -72.6, -71.0, 9.6, 16.9, 20.2
    px = []
    for x in (x0, x1):
        for y in (-yh, yh):
            for z in (z0, z1):
                p = world_to_camera_view(sc, cam, Vector((x, y, z)))
                px.append((p.x * w, (1 - p.y) * h))
    return (max(0, int(min(p[0] for p in px)) - pad), min(w, int(max(p[0] for p in px)) + pad),
            max(0, int(min(p[1] for p in px)) - pad), min(h, int(max(p[1] for p in px)) + pad))


def set_res(w, h):
    r = bpy.context.scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1


def opening_classes(cam, w, h, reg, axes):
    """Per pixel: 'out' (not the grille), 'mask' (grille: any non-body-colour body face in BOX),
    'rail' (grille pixel whose hit lies on a rod / rail), 'bg' (no hit, or another object)."""
    sc = bpy.context.scene
    set_res(w, h)
    dg = bpy.context.evaluated_depsgraph_get()
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]
    tr, br, bl, tl = fr
    o = cam.matrix_world.translation
    body = bpy.data.objects['body']
    names = mat_names(body)
    m = {}
    for py in range(reg[2], reg[3]):
        for px in range(reg[0], reg[1]):
            u, v = (px + 0.5) / w, (py + 0.5) / h
            p = tl + (tr - tl) * u + (bl - tl) * v
            hit, loc, _, idx, hob, _ = sc.ray_cast(dg, o, (p - o).normalized())
            if not hit or hob.name != 'body':
                m[(px, py)] = 'bg'
            elif names[body.data.polygons[idx].material_index] != 'Matte' and in_box(loc):
                m[(px, py)] = 'rail' if on_rail(axes, loc) else 'mask'
            else:
                m[(px, py)] = 'out'
    return m


def render_luma(cam, w, h, reg, path):
    sc = bpy.context.scene
    r = sc.render
    saved = (sc.camera, r.use_border, r.use_crop_to_border, r.filepath, r.image_settings.file_format,
             r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y)
    marks = [(mk.name, mk.frame, mk.camera) for mk in sc.timeline_markers]
    for mk in list(sc.timeline_markers):
        sc.timeline_markers.remove(mk)
    set_res(w, h)
    sc.camera = cam
    r.use_border = True
    r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = reg[0] / w, reg[1] / w
    r.border_min_y, r.border_max_y = 1 - reg[3] / h, 1 - reg[2] / h
    r.image_settings.file_format = 'PNG'
    r.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    for name, fr, c in marks:
        mk = sc.timeline_markers.new(name, frame=fr)
        mk.camera = c
    (sc.camera, r.use_border, r.use_crop_to_border, r.filepath, r.image_settings.file_format,
     r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y) = saved
    img = bpy.data.images.load(str(path), check_existing=False)
    iw, ih = img.size
    px = list(img.pixels)
    bpy.data.images.remove(img)
    lum = {}
    for j in range(ih):
        for i in range(iw):
            k = 4 * (j * iw + i)
            lum[(reg[0] + i, reg[3] - 1 - j)] = round(255 * (0.299 * px[k] + 0.587 * px[k + 1] + 0.114 * px[k + 2]))
    return lum


def snapshot(scratch, tag, axes):
    """Pixel classes and luma crops at pf and c02 for the open file."""
    out = {}
    cams = cameras()
    for nm, cam, w, h in cams:
        set_res(w, h)
        reg = region(cam, w, h)
        print('REGION', nm, reg, flush=True)
        out[nm] = (reg, opening_classes(cam, w, h, reg, axes),
                   render_luma(cam, w, h, reg, Path(scratch) / f'{tag}_{nm}.png'))
    cam = cams[0][1]
    data = cam.data
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(data)
    return out


N8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def render_gates(ref, cur, label):
    line = Lines(label)
    for nm in ref:
        reg, c0, l0 = ref[nm]
        _, c1, l1 = cur[nm]
        m0 = {k: c0[k] in ('mask', 'rail') for k in c0}
        m1 = {k: c1[k] in ('mask', 'rail') for k in c1}
        # outline: the opening silhouette is the base's within 1 px
        edge = {k for k, v in m0.items() if any(m0.get((k[0] + dx, k[1] + dy), v) != v for dx, dy in N8)}
        diff = [k for k in m0 if m0[k] != m1[k]]
        bad = [k for k in diff if k not in edge]
        line(f'outline_{nm}', not bad and sum(m0.values()) > 500,
             f'opening_px base={sum(m0.values())} cand={sum(m1.values())} differing={len(diff)} '
             f'beyond_1px={len(bad)} (must be 0)')
        # smear: bumper luma outside the opening unchanged
        near = {(k[0] + dx, k[1] + dy) for k, v in m0.items() if v for dx in range(-2, 3) for dy in range(-2, 3)}
        keys = [k for k in l0 if k not in near and k in l1]
        dl = [abs(l1[k] - l0[k]) for k in keys]
        nbad = sum(1 for v in dl if v > SMEAR_MAX)
        line(f'smear_{nm}', nbad == 0 and len(keys) > 1000,
             f'bumper_px={len(keys)} max_dluma={max(dl) if dl else -1} px_over_{SMEAR_MAX}={nbad} (must be 0)')
        # no new background: every base opening pixel still hits the body
        nbg = sum(1 for k, v in m0.items() if v and c1[k] == 'bg')
        line(f'no_new_background_{nm}', nbg == 0, f'opening_px_seeing_background_or_other_object={nbg} (must be 0)')
        # ledge: between the rails (opening interior, rods / rail and their 1 px fringe excluded)
        # no more pixels brighter than the base's 99.5th percentile there than the base has
        rail = {k for k in c0 if c0[k] == 'rail' or c1[k] == 'rail'}
        fringe = rail | {(k[0] + dx, k[1] + dy) for k in rail for dx, dy in N8}
        inner = [k for k, v in m0.items() if v and all(m0.get((k[0] + dx, k[1] + dy)) for dx, dy in N8)
                 and k not in fringe and k in l1]
        if len(inner) < 500:
            line(f'ledge_luma_{nm}', False, f'between_rails_px={len(inner)} (too few)')
            continue
        v0 = sorted(l0[k] for k in inner)
        thr = v0[int(LEDGE_PCT * len(v0))]
        n0 = sum(1 for k in inner if l0[k] > thr)
        n1 = sum(1 for k in inner if l1[k] > thr)
        line(f'ledge_luma_{nm}', n1 <= n0,
             f'between_rails_px={len(inner)} thr_luma={thr} (base p{LEDGE_PCT * 100:.1f}) bright_px base={n0} '
             f'cand={n1} cand_max_luma={max(l1[k] for k in inner)} base_max_luma={v0[-1]} (cand <= base)')
    return line


# ---------------------------------------------------------------- checks
def topo(ob, where=False):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    nme = [e for e in bm.edges if not e.is_manifold]
    nm = len(nme)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    if where:
        locs = sorted({tuple(round(c, 1) for c in (e.verts[0].co + e.verts[1].co) / 2) for e in nme
                       if in_box((e.verts[0].co + e.verts[1].co) / 2, 2.0)})
        print('NONMANIFOLD_NEAR_GRILLE', len(locs), locs[:20])
    bm.free()
    return nm, bd


def _crossing(A, B, eps=1e-5):
    """True when triangles A and B pierce each other (not mere contact along an edge or vertex)."""
    def side(T, P):
        n = (T[1] - T[0]).cross(T[2] - T[0])
        if n.length < 1e-12:
            return None
        n.normalize()
        return n, [n.dot(p - T[0]) for p in P]
    sa, sb = side(A, B), side(B, A)
    if sa is None or sb is None:
        return False
    for _, d in (sa, sb):
        if max(d) < eps or min(d) > -eps:
            return False
    L = sa[0].cross(sb[0])
    if L.length < 1e-12:
        return False

    def interval(T, d):
        t = []
        for i in range(3):
            j = (i + 1) % 3
            if (d[i] > 0) != (d[j] > 0) and abs(d[i] - d[j]) > 1e-15:
                p = T[i] + (T[j] - T[i]) * (d[i] / (d[i] - d[j]))
                t.append(L.dot(p))
        return (min(t), max(t)) if t else None
    ia, ib = interval(A, sb[1]), interval(B, sa[1])
    if ia is None or ib is None:
        return False
    return min(ia[1], ib[1]) - max(ia[0], ib[0]) > eps


def self_hits(ob):
    """Triangle pairs near the grille that pierce each other (sharing no vertex).
    Returns (piercing pairs, raw BVH contacts); contacts include vertex-on-edge touches."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    keep = [f for f in bm.faces if in_box(f.calc_center_median(), 0.6)]
    sub = bmesh.new()
    vmap = {}
    for f in keep:
        vs = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = sub.verts.new(v.co)
            vs.append(vmap[v.index])
        sub.faces.new(vs)
    bm.free()
    bmesh.ops.triangulate(sub, faces=sub.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    sub.verts.index_update()
    sub.faces.ensure_lookup_table()
    t = BVHTree.FromBMesh(sub)
    raw = 0
    bad = 0
    locs = set()
    for i, j in t.overlap(t):
        fi, fj = sub.faces[i], sub.faces[j]
        if i < j and not ({v.index for v in fi.verts} & {v.index for v in fj.verts}):
            raw += 1
            if _crossing([v.co for v in fi.verts], [v.co for v in fj.verts]):
                bad += 1
                locs.add(tuple(round(c, 1) for c in fi.calc_center_median()))
    sub.free()
    print('SELF_HIT_LOCS', sorted(locs)[:30])
    return bad, raw


def on_outline(pts, co, tol=1e-4):
    n = len(pts)
    for i in range(n):
        (y1, z1), (y2, z2) = pts[i], pts[(i + 1) % n]
        dy, dz = y2 - y1, z2 - z1
        L = dy * dy + dz * dz
        t = 0 if L == 0 else max(0, min(1, ((co.y - y1) * dy + (co.z - z1) * dz) / L))
        if math.hypot(co.y - (y1 + t * dy), co.z - (z1 + t * dz)) < tol:
            return True
    return False


def mat_outside(ob, pts):
    """Material name of every face outside the opening, keyed by its vertex positions."""
    names = mat_names(ob)
    vs = ob.data.vertices
    out = {}
    for p in ob.data.polygons:
        c = p.center
        if not (in_box(c, 0.6) and poly_inside(pts, c.y, c.z)):
            k = tuple(sorted(tuple(round(x, 5) for x in vs[i].co) for i in p.vertices))
            out[k] = names[p.material_index]
    return out


def vhash(ob):
    return sorted(tuple(round(c, 6) for c in v.co) for v in ob.data.vertices)


def copy_body(src):
    ob = src.copy()
    ob.data = src.data.copy()
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- fit
def fit():
    import numpy as np
    ob = bpy.data.objects['body']
    names = mat_names(ob)
    t = bvh(ob)
    rows, xs = [], []
    for i in range(-43, 44):
        for k in range(0, 52):
            y, z = i * 0.2, 17.30 + k * 0.05
            h = t.ray_cast(Vector((-90.0, y, z)), Vector((1, 0, 0)), 40)
            if h[0] and names[ob.data.polygons[h[2]].material_index] == 'Graphite' and h[1].x < -0.9:
                zz, Y = z - 18.5, y * y / 81.0
                rows.append((1.0, zz, zz * zz, Y, Y * zz, Y * Y, Y * Y * zz, Y * Y * Y))
                xs.append(h[0].x)
    A, b = np.array(rows), np.array(xs)
    c = np.linalg.lstsq(A, b, rcond=None)[0]
    res = b - A @ c
    print('FIT n=%d rms=%.4f max_ahead=%.4f max_behind=%.4f' % (len(b), res.std(), -res.min(), res.max()))
    print('S_COEF = (' + ', '.join('%.6f' % v for v in c) + ')')
    print('S_OFFSET = %.4f' % (res.max() + 0.04))


# ---------------------------------------------------------------- main
def reference(scratch):
    """Base data from the open file (the base)."""
    body = bpy.data.objects['body']
    feats = base_features(body)
    pts, _ = outline(body)
    axes = feats['rods'] + [rail_axis(feats)]
    return feats, pts, ref_geometry(body), snapshot(scratch, 'base', axes)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    cmd = argv[0] if argv else 'gate'
    if cmd == 'fit':
        fit()
        return
    if cmd == 'gate':
        scratch = Path(argv[1])
        scratch.mkdir(parents=True, exist_ok=True)
        path = bpy.data.filepath
        bpy.ops.wm.open_mainfile(filepath=str(REPO_BASE))
        feats, pts, grid, ref = reference(scratch)
        bpy.ops.wm.open_mainfile(filepath=path)
        body = bpy.data.objects['body']
        g = geo_gate(body, feats, grid, 'file', pts)
        cur = snapshot(scratch, 'file', feats['rods'] + [rail_axis(feats)])
        r = render_gates(ref, cur, 'file_vs_repo_base')
        print('OVERALL', 'PASS' if g.ok and r.ok else 'FAIL', flush=True)
        return
    out = Path(argv[1])
    controls = argv[2:]
    scratch = out.parent / (out.stem + '_gate')
    scratch.mkdir(parents=True, exist_ok=True)
    body = bpy.data.objects['body']
    feats, pts, grid, ref = reference(scratch)
    o_in = inset_outline(pts, INSET)
    if 'base' in controls:
        g = geo_gate(body, feats, grid, 'ctl_base(present file, must fail depth)', pts)
        f = any('opening_depth' in s and 'FAIL' in s for s in g.lines)
        print('CONTROL ctl_base', 'OK (fails as required)' if f else 'BROKEN (passes)', flush=True)
    if 'shallow' in controls:
        ob = copy_body(body)
        build(ob, feats, pts, o_in, depth=0.2)
        g = geo_gate(ob, feats, grid, 'ctl_shallow(0.2mm recess, must fail depth)', pts)
        f = any('opening_depth' in s and 'FAIL' in s for s in g.lines)
        print('CONTROL ctl_shallow', 'OK (fails as required)' if f else 'BROKEN', flush=True)
        drop(ob)

    m0 = mat_outside(body, pts)
    nm0, bd0 = topo(body, where=True)
    sk = bpy.data.objects.get('bumper_front_skin')
    sk0 = vhash(sk) if sk else None
    t0 = bvh(body)
    ov_base = {o: len(t0.overlap(bvh(bpy.data.objects[o]))) for o in ('tub', 'bumper_front_skin')
               if bpy.data.objects.get(o)}
    sh0 = self_hits(body)
    # rods' backs must stay clear of the cutter front
    clear = min(S(c[1], c[2]) + CUT_FRONT - c[0] for r in feats['rods'] for c in
                (tuple(body.data.vertices[i].co) for fi in r['faces'] for i in body.data.polygons[fi].vertices)
                if poly_inside(o_in, c[1], c[2]))
    print(f'CHECK rods_clear_of_cut min_gap_mm={clear:.3f}', 'PASS' if clear > 0.02 else 'FAIL', flush=True)
    build(body, feats, pts, o_in)
    g = geo_gate(body, feats, grid, 'cand', pts)
    cur = snapshot(scratch, 'cand', feats['rods'] + [rail_axis(feats)])
    r = render_gates(ref, cur, 'cand_vs_base')
    m1 = mat_outside(body, pts)
    names1 = mat_names(body)
    vco = body.data.vertices
    full = {face_key(vco, p.vertices): names1[p.material_index] for p in body.data.polygons if in_box(p.center, 2.0)}
    full.update(m1)
    lost = [k for k in m0 if k not in full]
    recol = [k for k in m0 if k in full and full[k] != m0[k]]
    extra = {}
    for k in m1:
        if k not in m0:
            extra[m1[k]] = extra.get(m1[k], 0) + 1
    print(f'CHECK materials_outside_opening old_faces={len(m0)} missing_or_split={len(lost)} recoloured={len(recol)} '
          f'new_faces_outside={extra}', 'PASS' if not recol else 'FAIL', flush=True)
    nm1, bd1 = topo(body, where=True)
    print(f'CHECK topology nonmanifold {nm0}->{nm1} boundary {bd0}->{bd1}',
          'PASS' if nm1 <= nm0 and bd1 == 0 else 'FAIL', flush=True)
    if sk:
        print('CHECK bumper_front_skin_untouched', 'PASS' if vhash(sk) == sk0 else 'FAIL')
    t1 = bvh(body)
    for o in ('tub', 'bumper_front_skin'):
        if bpy.data.objects.get(o):
            ov = len(t1.overlap(bvh(bpy.data.objects[o])))
            print(f'CHECK {o}_overlap pairs base={ov_base[o]} cand={ov}', 'PASS' if ov <= ov_base[o] else 'FAIL')
    sh = self_hits(body)
    print(f'CHECK self_intersections_near_grille piercing base={sh0[0]} cand={sh[0]} '
          f'(touching contacts base={sh0[1]} cand={sh[1]})', 'PASS' if sh[0] <= sh0[0] else 'FAIL', flush=True)
    print('OVERALL', 'PASS' if g.ok and r.ok else 'FAIL', flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=False)
    print('SAVED', out, flush=True)
    if 'norods' in controls:
        remove_rails(body, feats)
        g = geo_gate(body, feats, grid, 'ctl_norods(rods and rail removed, must fail rods_moved)', pts)
        f = any('rods_uprights_moved_0' in s and 'FAIL' in s for s in g.lines)
        print('CONTROL ctl_norods', 'OK (fails as required)' if f else 'BROKEN', flush=True)
        p = out.parent / (out.stem + '_ctl_norods.blend')
        bpy.ops.wm.save_as_mainfile(filepath=str(p), copy=True)
        print('SAVED', p, flush=True)


main()
