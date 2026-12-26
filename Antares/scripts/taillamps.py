"""Tail-lamp bands (S12a) and lower side-wrap edge (S12b) as material boundaries on the seated lenses.

    Blender -b COPY.blend --python-exit-code 1 -P taillamps.py -- build OUT.blend [a] [b] [ctl_uniform] [ctl_rigid]

Writes OUT.blend and OUT.json (numbers and geometric gates). No existing vertex moves; new boundaries are exact
plane cuts (bmesh bisect) of the lens faces, so the lens silhouette, seat and topology class stay as they were.
Everything is measured from the loaded file, so it re-runs on later mains.

a: on `tail_lamp_p1_lens` and `tail_panel_p1_lens` the lower red / smoke boundary (measured, ~z 21.56) rises by
   RAISE, and one RIDGE-wide band of the new 'Lamp ridge' tone (a lighter, low-chroma smoke) sits on top of it,
   so the order down the lamp is red, smoke, ridge, red. The upper red boundary is not touched.
b: on both outer side faces of `tail_lamp_p1_lens` the forward edge of the lens colour moves rearward by SHIFT
   for z <= Z_FULL, easing (cosine) to zero at Z_ZERO; the strip takes the lens border 'Graphite'.
Controls (negative): ctl_uniform repaints the whole middle band in the ridge tone; ctl_rigid moves both lenses
   0.9 mm rearward as a rigid body instead of b.
"""
import bpy, bmesh, json, math, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

LENSES = ('tail_lamp_p1_lens', 'tail_panel_p1_lens')
RAISE, RIDGE = 0.28, 0.50
RIDGE_RGB = (46, 40, 42)            # sRGB 0-255; low chroma so palette segmentation reads it as not-red
SHIFT, Z_FULL, Z_ZERO = 0.75, 22.3, 25.0
SEAT_AIR = 0.05


def srgb(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def ridge_material():
    m = bpy.data.materials.get('Lamp ridge') or bpy.data.materials.new('Lamp ridge')
    m.diffuse_color = (*[srgb(c) for c in RIDGE_RGB], 1.0)
    m.roughness = bpy.data.materials['Lamp smoke'].roughness
    m.metallic = bpy.data.materials['Lamp smoke'].metallic
    return m


def slot(me, mat):
    for i, m in enumerate(me.materials):
        if m == mat: return i
    me.materials.append(mat); return len(me.materials) - 1


def topo(me):
    ei = np.empty(len(me.loops), np.int64); me.loops.foreach_get('edge_index', ei)
    c = np.bincount(ei, minlength=len(me.edges))
    return dict(open=int((c == 1).sum()), nonmanifold=int((c > 2).sum()), verts=len(me.vertices), faces=len(me.polygons))


def self_overlaps(o, box=((64, -27, 18.5), (73.5, 27, 27.5))):
    me = o.data; lo, hi = Vector(box[0]), Vector(box[1])
    idx = [p.index for p in me.polygons if all(lo[k] <= p.center[k] <= hi[k] for k in range(3))]
    P = [tuple(me.polygons[i].vertices) for i in idx]
    used = sorted({v for p in P for v in p}); m = {v: j for j, v in enumerate(used)}
    t = BVHTree.FromPolygons([tuple(me.vertices[v].co) for v in used], [tuple(m[v] for v in p) for p in P])
    return sum(1 for i, j in t.overlap(t) if i < j and not (set(P[i]) & set(P[j])))


def kinds(me):
    names = [m.name if m else '' for m in me.materials]
    red = {i for i, n in enumerate(names) if n.startswith('Lamp red')}
    smoke = {i for i, n in enumerate(names) if n == 'Lamp smoke'}
    graph = names.index('Graphite')
    return names, red, smoke, graph


def cut(bm, faces, co, no):
    if not faces: return 0
    geom = list({e for f in faces for e in f.edges}) + list(faces) + list({v for f in faces for v in f.verts})
    r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    bm.faces.ensure_lookup_table()
    return len([e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)])


def measure_boundary(me, red, smoke):
    """lower red top / smoke bottom on the outer faces (normal x > 0.3), median over columns"""
    zr, zs, zu = [], [], []
    pc = [(p.center.copy(), p.normal.copy(), p.material_index) for p in me.polygons]
    for c, n, mi in pc:
        if n.x <= 0.3 or not (20.5 < c.z < 26): continue
        if mi in red and c.z < 23: zr.append(c.z)
        if mi in smoke and c.z < 23: zs.append(c.z)
        if mi in smoke and c.z > 23: zu.append(c.z)
    return max(zr), min(zs), max(zu)


# ---------------------------------------------------------------- a
def item_a(rep, uniform=False):
    rid = ridge_material(); out = {}
    for n in LENSES:
        o = bpy.data.objects[n]; me = o.data
        names, red, smoke, graph = kinds(me); r_slot = slot(me, rid)
        zr_top, zs_bot, zu_top = measure_boundary(me, red, smoke)
        z_old = round(0.5 * (zr_top + zs_bot), 2)          # existing lower red / smoke boundary
        z_red = z_old + RAISE; z_rdg = z_red + RIDGE
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        col = red | smoke
        cuts = {}
        for zc in ((z_red, z_rdg) if not uniform else (z_red,)):
            F = [f for f in bm.faces if f.material_index in col and
                 min(v.co.z for v in f.verts) < zc - 1e-6 and max(v.co.z for v in f.verts) > zc + 1e-6]
            cuts[round(zc, 3)] = cut(bm, F, Vector((0, 0, zc)), Vector((0, 0, 1)))
        # lower red material per column: nearest red face just under the old boundary
        kd_src = [(f.calc_center_median(), f.material_index) for f in bm.faces
                  if f.material_index in red and z_old - 0.35 < f.calc_center_median().z < z_old]
        kd = KDTree(len(kd_src))
        for i, (c, _) in enumerate(kd_src): kd.insert(Vector((c.x, c.y, 0)), i)
        kd.balance()
        moved = dict(to_red=0, to_ridge=0)
        for f in bm.faces:
            if f.material_index not in col and f.material_index != r_slot: continue
            z = f.calc_center_median().z
            if not (z_old - 0.05 < z < 24.0): continue
            if z < z_red:
                if f.material_index in smoke:
                    c = f.calc_center_median(); f.material_index = kd_src[kd.find(Vector((c.x, c.y, 0)))[1]][1]; moved['to_red'] += 1
            elif z < z_rdg or uniform:
                if f.material_index in smoke: f.material_index = r_slot; moved['to_ridge'] += 1
        bm.to_mesh(me); bm.free(); me.update()
        out[n] = dict(z_old=z_old, z_red=round(z_red, 3), z_ridge_top=round(z_rdg, 3), upper_smoke_top=round(zu_top, 3),
                      cut_edges=cuts, **moved)
    rep['a'] = dict(raise_mm=RAISE, ridge_mm=RIDGE, ridge_rgb=RIDGE_RGB, uniform_control=uniform, lenses=out)


# ---------------------------------------------------------------- b
def colour_edge(me, side, col):
    """forward x of the lens colour on the outer side face, per z bin; quadratic fit"""
    pts = {}
    for p in me.polygons:
        if p.material_index not in col or p.normal.y * side < 0.6 or p.center.y * side < 24.5: continue
        zb = round(p.center.z / 0.1) * 0.1
        pts[zb] = min(pts.get(zb, 99), min(me.vertices[v].co.x for v in p.vertices))
    a = np.array(sorted(pts.items())); a = a[(a[:, 0] > 19.4) & (a[:, 0] < 26.8)]
    c = np.polyfit(a[:, 0], a[:, 1], 2)
    return c, float(np.abs(a[:, 1] - np.polyval(c, a[:, 0])).max())


def d_of(z):
    if z <= Z_FULL: return SHIFT
    if z >= Z_ZERO: return 0.0
    t = (z - Z_FULL) / (Z_ZERO - Z_FULL); return SHIFT * 0.5 * (1 + math.cos(math.pi * t))


def item_b(rep):
    o = bpy.data.objects['tail_lamp_p1_lens']; me = o.data
    names, red, smoke, graph = kinds(me)
    rid = bpy.data.materials.get('Lamp ridge'); rs = {i for i, m in enumerate(me.materials) if rid and m == rid}
    col = red | smoke | rs; info = []
    for side in (-1, 1):
        c, res = colour_edge(me, side, col)
        xb = lambda z: float(np.polyval(c, z)) + d_of(z)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); ncut = 0
        zs = np.arange(18.9, Z_ZERO + 0.001, 0.2)
        for z0, z1 in zip(zs[:-1], zs[1:]):
            x0, x1 = xb(z0), xb(z1); no = Vector((z1 - z0, 0, -(x1 - x0))).normalized()
            F = [f for f in bm.faces if f.material_index in col and f.normal.y * side > 0.6 and
                 z0 - 0.05 <= f.calc_center_median().z <= z1 + 0.05 and abs(f.calc_center_median().x - xb(f.calc_center_median().z)) < 0.25]
            F = [f for f in F if min((v.co - Vector((x0, 0, z0))).dot(no) for v in f.verts) < -1e-6 < max((v.co - Vector((x0, 0, z0))).dot(no) for v in f.verts)]
            ncut += cut(bm, F, Vector((x0, 0, z0)), no)
        n = 0
        for f in bm.faces:
            if f.material_index not in col or f.normal.y * side < 0.6 or f.calc_center_median().y * side < 24.0: continue
            cc = f.calc_center_median()
            if cc.z < Z_ZERO and cc.x < xb(cc.z): f.material_index = graph; n += 1
        bm.to_mesh(me); bm.free(); me.update()
        info.append(dict(side=side, edge_fit=[float(x) for x in c], fit_resid=res, cut_edges=ncut, repainted=n))
    rep['b'] = dict(shift_mm=SHIFT, z_full=Z_FULL, z_zero=Z_ZERO, to='Graphite', sides=info)


def ctl_rigid(rep):
    for n in LENSES: bpy.data.objects[n].location.x += 0.9
    rep['ctl_rigid'] = 'both lenses +0.9 mm x (rearward), rigid'


# ---------------------------------------------------------------- geometric gates
def side_edges(rows=(19.6, 20.12, 21.23, 22.82, 24.41, 25.75)):
    """lens-colour forward edge x on each outer side face by rays along -y (world), per z row"""
    o = bpy.data.objects['tail_lamp_p1_lens']; dg = bpy.context.evaluated_depsgraph_get()
    eo = o.evaluated_get(dg); me = eo.data; names = [m.name if m else '' for m in me.materials]
    bvh = BVHTree.FromObject(o, dg); M = o.matrix_world; Mi = M.inverted()
    out = {}
    for side in (-1, 1):
        for z in rows:
            x_hit = None
            for x in np.arange(64.8, 68.5, 0.01):
                p = Mi @ Vector((x, side * 35, z)); d = (Mi.to_3x3() @ Vector((0, -side, 0))).normalized()
                h = bvh.ray_cast(p, d)
                if h[0] is None: continue
                if names[me.polygons[h[2]].material_index] != 'Graphite': x_hit = float(x); break
            out[f'{side},{z}'] = x_hit
    return out


def seat_air(contact_idx=None):
    """lens vertices that touch the host (body) in the base: their max distance to the host now"""
    dg = bpy.context.evaluated_depsgraph_get(); body = bpy.data.objects['body']; bm = body.data
    lo, hi = Vector((60, -29, 16)), Vector((76, 29, 30))
    idx = [p.index for p in bm.polygons if all(lo[k] <= p.center[k] <= hi[k] for k in range(3))]
    P = [tuple(bm.polygons[i].vertices) for i in idx]; used = sorted({v for p in P for v in p}); m = {v: j for j, v in enumerate(used)}
    t = BVHTree.FromPolygons([tuple(body.matrix_world @ bm.vertices[v].co) for v in used], [tuple(m[v] for v in p) for p in P])
    res = {}; new_idx = {}
    for n in LENSES:
        o = bpy.data.objects[n]; me = o.data; Mw = o.matrix_world
        if contact_idx is None:
            ids = [v.index for v in me.vertices if (t.find_nearest(Mw @ v.co)[3] or 9) <= SEAT_AIR]
        else:
            ids = contact_idx[n]
        d = [t.find_nearest(Mw @ me.vertices[i].co)[3] for i in ids]
        res[n] = dict(contacts=len(ids), max_air=float(max(d)) if d else None)
        new_idx[n] = ids
    return res, new_idx


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    assert a[0] == 'build', a
    out = a[1]; flags = set(a[2:]); rep = dict(flags=sorted(flags))
    base_v = {n: np.array([tuple(v.co) for v in bpy.data.objects[n].data.vertices]) for n in LENSES}
    rep['topo_before'] = {n: topo(bpy.data.objects[n].data) for n in LENSES}
    rep['overlap_before'] = {n: self_overlaps(bpy.data.objects[n]) for n in LENSES}
    rep['side_before'] = side_edges()
    air0, ids = seat_air()
    rep['seat_before'] = air0
    if 'a' in flags or 'ctl_uniform' in flags: item_a(rep, uniform='ctl_uniform' in flags)
    if 'b' in flags: item_b(rep)
    if 'ctl_rigid' in flags: ctl_rigid(rep)
    bpy.context.view_layer.update()
    rep['topo_after'] = {n: topo(bpy.data.objects[n].data) for n in LENSES}
    rep['overlap_after'] = {n: self_overlaps(bpy.data.objects[n]) for n in LENSES}
    rep['side_after'] = side_edges()
    rep['seat_after'], _ = seat_air(ids)
    rep['orig_vert_move_max'] = {n: float(np.abs(np.array([tuple(bpy.data.objects[n].matrix_world @ v.co) for v in
                                 bpy.data.objects[n].data.vertices[:len(base_v[n])]]) - base_v[n]).max()) for n in LENSES}
    sb, sa = rep['side_before'], rep['side_after']
    rep['side_shift'] = {k: (round(sa[k] - sb[k], 3) if sa[k] is not None and sb[k] is not None else None) for k in sb}
    g = {}
    g['open_nonmanifold_unchanged'] = all(rep['topo_after'][n]['open'] == rep['topo_before'][n]['open'] and
                                          rep['topo_after'][n]['nonmanifold'] == rep['topo_before'][n]['nonmanifold'] for n in LENSES)
    g['no_new_self_intersections'] = all(rep['overlap_after'][n] <= rep['overlap_before'][n] for n in LENSES)
    g['seat_air_le_0.05'] = all((rep['seat_after'][n]['max_air'] or 0) <= SEAT_AIR for n in LENSES)
    g['silhouette_pinned'] = all(v <= 1e-6 for v in rep['orig_vert_move_max'].values())
    sh = rep['side_shift']
    g['b_lower_shift_0.6_0.9'] = all(sh[f'{s},{z}'] is not None and 0.6 <= sh[f'{s},{z}'] <= 0.9 for s in (-1, 1) for z in (20.12, 21.23))
    g['b_upper_held_le_0.2'] = all(sh[f'{s},25.75'] is not None and abs(sh[f'{s},25.75']) <= 0.2 for s in (-1, 1))
    g['b_symmetric'] = all(abs((sh[f'-1,{z}'] or 0) - (sh[f'1,{z}'] or 0)) <= 0.05 for z in (19.6, 20.12, 21.23, 22.82, 24.41, 25.75))
    rep['gates'] = g
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    json.dump(rep, open(out.rsplit('.', 1)[0] + '.json', 'w'), indent=1)
    print('GATES', json.dumps(g)); print('SIDE_SHIFT', json.dumps(sh))
    print('A', json.dumps(rep.get('a'))); print('B', json.dumps(rep.get('b')))
    print('SEAT', json.dumps(rep['seat_before']), json.dumps(rep['seat_after']))
    print('TOPO', json.dumps(rep['topo_before']), json.dumps(rep['topo_after']), json.dumps(rep['overlap_before']), json.dumps(rep['overlap_after']))


if __name__ == '__main__':
    main()
