"""Front optics coarse read (S10): one inboard field under the headlamp fluting, grouped indicator bands.

Lens-only, same palette, no geometry moved (bands are bisected onto the existing indicator surface), so both lens
silhouettes are unchanged. `flat` and `eye` are the must-lose controls (flat white lenses; a bright recessed bowl).

    Blender -b COPY.blend -P optics.py -- build OUT.blend [flat|eye]   # build candidate or control, print gates
    Blender -b X.blend    -P optics.py -- render OUTDIR TAG             # cams 2/10/11 at 1440 px + lamp pixel boxes
    Blender -b BASE.blend -P optics.py -- check CAND.blend              # silhouette / topology / self-intersection gates
"""
import json, math, sys
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

LAMP, IND = 'headlamp', 'indicator'
# inboard field (|y|, z) rounded rectangle, 3.6 x 2.3 mm, inside the lens by >= 0.3 mm
FIELD_Y, FIELD_Z, FIELD_R = (10.9, 14.5), (18.6, 20.9), 0.8
EDGE_W = 0.45                       # intermediate-tone step inside the field outline (soft edge, no dark ring)
BAND_W, BAND_PITCH, BAND_N, BAND_ZC = 0.50, 0.90, 4, 19.80
EYE_R, EYE_DEPTH, EYE_RING = 1.7, 0.6, 0.35

COL = {'Optic field': (0.76, 0.80, 0.81, 1), 'Optic field edge': (0.70, 0.75, 0.76, 1),
       'Optic band': (0.56, 0.61, 0.625, 1), 'Optic flat': (0.80, 0.82, 0.82, 1),
       'Optic eye': (1.0, 1.0, 1.0, 1)}


def mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = COL[name]; m.roughness = 0.32; m.metallic = 0.0
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    if b: b.inputs['Base Color'].default_value = COL[name]
    return m


def slot(o, m):
    names = [s.material.name if s.material else None for s in o.material_slots]
    if m.name not in names:
        o.data.materials.append(m); names.append(m.name)
    return names.index(m.name)


def rr_dist(y, z):
    """Signed distance to the field rounded rectangle (negative inside)."""
    cy, cz = sum(FIELD_Y) / 2, sum(FIELD_Z) / 2
    hy, hz = (FIELD_Y[1] - FIELD_Y[0]) / 2 - FIELD_R, (FIELD_Z[1] - FIELD_Z[0]) / 2 - FIELD_R
    qy, qz = abs(abs(y) - cy) - hy, abs(z - cz) - hz
    return math.hypot(max(qy, 0), max(qz, 0)) + min(max(qy, qz), 0) - FIELD_R


def lit(o, i):
    return o.material_slots[o.data.polygons[i].material_index].material.name


def build_field(o):
    f, e = slot(o, mat('Optic field')), slot(o, mat('Optic field edge'))
    n = 0
    for p in o.data.polygons:
        if o.material_slots[p.material_index].material.name != 'Crystal':
            continue                                         # flute faces (Frost/Prism) stay continuous over the field
        d = rr_dist(p.center.y, p.center.z)
        if d < 0:
            p.material_index = e if d > -EDGE_W else f; n += 1
    return n


def outer(c, nrm):
    s = 1 if c.y >= 0 else -1
    return (-nrm.x + s * nrm.y) > 0.3 and abs(nrm.z) < 0.8


def build_bands(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    zs = [BAND_ZC + (k - (BAND_N - 1) / 2) * BAND_PITCH for k in range(BAND_N)]
    for zc in zs:
        for z in (zc - BAND_W / 2, zc + BAND_W / 2):
            g = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-5)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    b = slot(o, mat('Optic band')); n = 0
    for p in o.data.polygons:
        if outer(p.center, p.normal) and any(abs(p.center.z - zc) < BAND_W / 2 for zc in zs):
            p.material_index = b; n += 1
    return n, zs


def build_flat(lamp, ind):
    w = mat('Optic flat')
    for o in (lamp, ind):
        k = slot(o, w)
        for p in o.data.polygons:
            if o.material_slots[p.material_index].material.name in ('Crystal', 'Frost', 'Prism'):
                p.material_index = k


def build_eye(o):
    cy, cz = sum(FIELD_Y) / 2, sum(FIELD_Z) / 2
    me = o.data
    front = {v for p in me.polygons if p.normal.x < -0.3 for v in p.vertices}
    for i in front:
        v = me.vertices[i].co
        r = math.hypot(abs(v.y) - cy, v.z - cz)
        if r < EYE_R:
            v.x += EYE_DEPTH * (1 - (r / EYE_R) ** 2)
    me.update()
    ew, g = slot(o, mat('Optic eye')), slot(o, bpy.data.materials['Graphite'])
    for p in me.polygons:
        r = math.hypot(abs(p.center.y) - cy, p.center.z - cz)
        if r < EYE_R:
            p.material_index = ew if r < EYE_R - EYE_RING else g


def topo(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    r = (sum(e.is_boundary for e in bm.edges), sum(not e.is_manifold for e in bm.edges))
    bm.free(); return r


def selfx(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:])
    t = BVHTree.FromBMesh(bm, epsilon=0.0)
    vs = [set(v.index for v in f.verts) for f in bm.faces]
    n = sum(1 for a, b in t.overlap(t) if a < b and not (vs[a] & vs[b]))
    bm.free(); return n


def sil_dev(base, cand, tol=0.25):
    """Max distance of candidate lens vertices from the base lens surface and of base bbox to candidate bbox."""
    bm = bmesh.new(); bm.from_mesh(base.data); t = BVHTree.FromBMesh(bm); bm.free()
    d = max(t.find_nearest(v.co)[3] for v in cand.data.vertices)
    bb = lambda o: [f(v.co[i] for v in o.data.vertices) for f in (min, max) for i in range(3)]
    db = max(abs(a - b) for a, b in zip(bb(base), bb(cand)))
    return max(d, db), max(d, db) <= tol


def cmd_build(out, variant):
    lamp, ind = bpy.data.objects[LAMP], bpy.data.objects[IND]
    for o in (lamp, ind):
        assert o.matrix_world.is_identity, o.name
    t0 = {o.name: topo(o) for o in (lamp, ind)}
    if variant == 'flat':
        build_flat(lamp, ind)
    else:
        nb, zs = build_bands(ind)
        print('BAND faces', nb, 'centres', [round(z, 3) for z in zs], 'width', BAND_W, flush=True)
        if variant == 'eye':
            build_eye(lamp)
        else:
            print('FIELD faces', build_field(lamp), 'y', FIELD_Y, 'z', FIELD_Z,
                  'size %.2f x %.2f' % (FIELD_Y[1] - FIELD_Y[0], FIELD_Z[1] - FIELD_Z[0]), flush=True)
    for o in (lamp, ind):
        print('GATE topo', o.name, 'open/nonmanifold before', t0[o.name], 'after', topo(o),
              'PASS' if topo(o) == t0[o.name] else 'FAIL', flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, flush=True)


def cmd_check(cand_path):
    base = {n: bpy.data.objects[n] for n in (LAMP, IND)}
    with bpy.data.libraries.load(cand_path) as (src, dst):
        dst.objects = [n for n in src.objects if n in (LAMP, IND)]
    cand = {o.name.split('.')[0]: o for o in dst.objects}
    res = {}
    for n in (LAMP, IND):
        d, ok = sil_dev(base[n], cand[n])
        tb, tc = topo(base[n]), topo(cand[n])
        sb, sc = selfx(base[n]), selfx(cand[n])
        res[n] = dict(sil_mm=d, sil_pass=ok, topo_base=tb, topo_cand=tc, topo_pass=tb == tc,
                      selfx_base=sb, selfx_cand=sc, selfx_pass=sc <= sb)
        print('GATE', n, json.dumps(res[n]), flush=True)
    # negative control: the same lens moved 0.30 mm must fail the silhouette gate
    ctl = cand[IND].copy(); ctl.data = cand[IND].data.copy()
    for v in ctl.data.vertices: v.co.z += 0.30
    d, ok = sil_dev(base[IND], ctl)
    print('CONTROL silhouette +0.30 mm', round(d, 3), 'FAIL (good)' if not ok else 'PASS (gate broken)', flush=True)
    res['control_shift'] = dict(sil_mm=d, sil_pass=ok)
    print('CHECKJSON', json.dumps(res), flush=True)


def cmd_render(outdir, tag):
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    s.render.resolution_percentage = 100
    w0, h0 = s.render.resolution_x, s.render.resolution_y
    s.render.resolution_x = 1440; s.render.resolution_y = round(h0 * 1440 / w0)
    s.render.image_settings.file_format = 'PNG'
    W, H = s.render.resolution_x, s.render.resolution_y
    pts = {'field': [(-71.3, 12.7, 19.75)], 'lens_mid': [(-71.0, 18.5, 19.8)], 'frame': [(-71.8, 16.0, 17.4)],
           'ind': [(-67.65, 25.29, 19.83)], 'lamp_box': [(-72.0, 9.6, 17.2), (-69.1, 23.5, 22.6), (-63.6, 26.2, 17.2),
                                                       (-72.0, 9.6, 22.6), (-63.6, 26.2, 22.6)]}
    meta = {}
    for f in (2, 10, 11):
        s.frame_set(f)
        px = {}
        for k, ps in pts.items():
            px[k] = []
            for sgn in (1, -1):
                for p in ps:
                    c = world_to_camera_view(s, s.camera, Vector((p[0], sgn * p[1], p[2])))
                    px[k].append((round(c.x * W, 1), round((1 - c.y) * H, 1), sgn))
        meta[f] = px
        s.render.filepath = f'{outdir}/{tag}_c{f:02}.png'
        bpy.ops.render.render(write_still=True)
        print('RENDER', tag, f, flush=True)
    with open(f'{outdir}/{tag}_px.json', 'w') as fh:
        json.dump(meta, fh)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'check':
        cmd_check(a[1])
    elif a[0] == 'render':
        cmd_render(a[1], a[2])
    else:
        sys.exit('usage: build OUT.blend [flat|eye] | render OUTDIR TAG | check CAND.blend')
