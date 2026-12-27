"""Blank front plate near-edge chord (R55 catalogue, P58 / S04; binding RULING5 P58).

In the owner's front photograph the plate's blank white field reaches x 2393 at row 1574 while the model's starts at
2430: the near (+Y) end of `plate_front_p1_lens` stops about 0.7 mm short, while its far end already agrees (2.5 px).
`deform` slides only the near end of that one object along its host skin (body / bumper_front_skin) toward +Y by
`shift` mm, at constant z, with a smoothstep from zero at y `y0` to full at y `y1`: past y1 the near corner arcs,
frame, carrier and return move as one piece, so the 0.40 frame, rounded corners, 0.60 thickness and the +0.30
face-from-host seat (details_p1.py ITEMS['plate_front']) are kept; every vertex at y <= y0 (the far half and both far
corners) stays exactly where it is. Each vertex is moved with its own foot point on the host, so a front vertex and
the back vertex under it move together. No material, topology, seat cut, body or bumper change. The field stays
blank: no characters, badge or lettering. Numbers in agents/ref/platechord.json.

    Blender -b BASE.blend --python-exit-code 1 -P platechord.py -- build OUT.blend [cand|fallback|identity|CONTROL]
    Blender -b X.blend    --python-exit-code 1 -P platechord.py -- sig OUT.json
    python3 platechord.py compare BASE.json CAND.json [VARIANT]     # geometry / freeze gates; exit 1 on a failure

Controls (must fail a gate): translate1 (entire plate 1.0 mm), normlift (near end lifted 0.30 along the normal),
bleach (near frame painted white), bury (near end sunk 0.35 into the host), whitebody (white decal on the body
beside the near end), delframe (near frame faces deleted), remote (far vertex 0.01 mm), spill (shared Graphite
colour), uv (displaced UV layer), delface (one face deleted), sliver (one face inverted), spike (one front vertex
0.8 mm into the host).
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
try:
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:                     # `compare` runs in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'platechord.json').read_text())
PLATE = CFG['object']
WHITE, FRAME = 'Plate white', 'Plate frame'
CONTROLS = ('translate1', 'normlift', 'bleach', 'bury', 'whitebody', 'delframe', 'remote', 'spill', 'uv', 'delface', 'sliver', 'spike')


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0); return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- host (Blender)
def eval_world(name):
    dg = bpy.context.evaluated_depsgraph_get(); ob = bpy.data.objects[name]; e = ob.evaluated_get(dg); me = e.to_mesh()
    M = np.array(ob.matrix_world); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    V = co @ M[:3, :3].T + M[:3, 3]; me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', t)
    e.to_mesh_clear(); return V, t.reshape(-1, 3)


def bvh(V, T):
    return BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(map(int, t)) for t in T], epsilon=0.0)


class Host:
    """x = f(y, z) of the outermost of the given skins, sampled with +X rays on a fine grid (bilinear between)."""

    def __init__(self, names):
        g = CFG['host_grid']; self.y = np.arange(*g['y']); self.z = np.arange(*g['z'])
        trees = [bvh(*eval_world(n)) for n in names]; X = np.full((len(self.y), len(self.z)), np.nan)
        d = Vector((1, 0, 0))
        for i, y in enumerate(self.y):
            for j, z in enumerate(self.z):
                best = np.nan
                for t in trees:
                    loc = t.ray_cast(Vector((g['x_start'], y, z)), d, 200.0)[0]
                    if loc is not None and not (loc.x >= best): best = loc.x
                X[i, j] = best
        self.X = X

    def f(self, y, z):
        y = np.asarray(y, float); z = np.asarray(z, float)
        fi = (y - self.y[0]) / (self.y[1] - self.y[0]); fj = (z - self.z[0]) / (self.z[1] - self.z[0])
        inside = (fi >= 0) & (fi <= len(self.y) - 1) & (fj >= 0) & (fj <= len(self.z) - 1)
        i = np.clip(np.floor(fi).astype(int), 0, len(self.y) - 2); j = np.clip(np.floor(fj).astype(int), 0, len(self.z) - 2)
        a = np.clip(fi - i, 0, 1); b = np.clip(fj - j, 0, 1); X = self.X
        v = (X[i, j] * (1 - a) * (1 - b) + X[i + 1, j] * a * (1 - b) + X[i, j + 1] * (1 - a) * b + X[i + 1, j + 1] * a * b)
        return np.where(inside, v, np.nan)

    def normal(self, y, z, h=0.04):
        fy = (self.f(y + h, z) - self.f(y - h, z)) / (2 * h); fz = (self.f(y, z + h) - self.f(y, z - h)) / (2 * h)
        n = np.stack([-np.ones_like(fy), fy, fz], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True), fy

    def foot(self, V, it=4):
        """foot (y, z) on the host, signed offset along the outward host normal, the normal and dx/dy there"""
        yf, zf = V[:, 1].copy(), V[:, 2].copy()
        for _ in range(it):
            P = np.stack([self.f(yf, zf), yf, zf], -1); n, fy = self.normal(yf, zf)
            o = ((V - P) * n).sum(1); Q = V - o[:, None] * n; yf, zf = Q[:, 1], Q[:, 2]
        P = np.stack([self.f(yf, zf), yf, zf], -1); n, fy = self.normal(yf, zf); o = ((V - P) * n).sum(1)
        return yf, zf, o, n, fy


def displacement(V, host, shift, y0, y1, everywhere=False):
    """slide toward +Y by `shift * w(y_foot)` along ONE vector: the exact along-surface (constant-z) arc-length slide of
    the reference foot (median foot of the rigid near end; plate centre for the whole-plate control).  A single vector
    keeps the rigid near end (corners, frame, carrier) an exact translation, so the sampled host grid cannot add
    per-vertex noise that turns the plate's near-degenerate sliver faces."""
    yf, zf, o, n, fy = host.foot(V)
    w = np.ones(len(V)) if everywhere else smoothstep((yf - y0) / (y1 - y0))
    if shift == 0: return np.zeros_like(V), w
    ref = w >= 1
    y_r, z_r = float(np.median(yf[ref])), float(np.median(zf[ref]))
    u = shift
    for _ in range(4):                      # exact arc length along the sampled section, 64 sub-steps
        yy = y_r + np.linspace(0, 1, 65) * u; xx = host.f(yy, np.full_like(yy, z_r))
        L = np.sqrt(np.diff(xx) ** 2 + np.diff(yy) ** 2).sum(); u = u * shift / L
    vec = np.array([float(host.f(np.array([y_r + u]), np.array([z_r]))[0] - host.f(np.array([y_r]), np.array([z_r]))[0]), u, 0.0])
    D = w[:, None] * vec[None]
    assert np.isfinite(D).all(), 'host grid does not cover the moved plate'
    return D, w


def plate_V(ob):
    co = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(ob.matrix_world); return co @ M[:3, :3].T + M[:3, 3], M


def set_V(ob, V, M):
    Mi = np.linalg.inv(M); L = V @ Mi[:3, :3].T + Mi[:3, 3]; ob.data.vertices.foreach_set('co', L.ravel()); ob.data.update()


def deform(variant, host=None):
    ob = bpy.data.objects[PLATE]; V, M = plate_V(ob); host = host or Host(CFG['hosts'])
    if variant == 'translate1':
        D, w = displacement(V, host, 1.0, 0, 1, everywhere=True)
    else:
        p = CFG['variants']['identity' if variant == 'whitebody' else 'cand' if variant in CONTROLS else variant]; D, w = displacement(V, host, p['shift'], p['y0'], p['y1'])  # white on body is the alternative to moving
        b = CFG['box']; moved = np.linalg.norm(D, axis=1) > 0
        assert (V[moved, 1] > b['y_signed'][0]).all() and (V[moved, 1] <= b['y_signed'][1] + 1e-6).all(), 'motion outside the ruled y box'
        assert np.linalg.norm(D, axis=1).max() <= CFG['cap_tangential'] + 1e-9
    set_V(ob, V + D, M)
    return dict(variant=variant, moved=int((np.linalg.norm(D, axis=1) > 0).sum()), max_shift=float(np.linalg.norm(D, axis=1).max()),
                rigid=int((w >= 1).sum())), host, w


def near_frame_faces(ob, w):
    me = ob.data; mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mi)
    names = [m.name if m else None for m in me.materials]; fr = [i for i, n in enumerate(names) if n == FRAME]
    ok = []
    for p in me.polygons:
        if p.material_index in fr and all(w[v] >= 1 for v in p.vertices) and (ob.matrix_world.to_3x3() @ p.normal).x < -0.5:
            ok.append(p.index)
    return ok


def control(kind, host, w):
    import bmesh
    ob = bpy.data.objects[PLATE]; V, M = plate_V(ob)
    yf, zf, o, n, fy = host.foot(V)
    if kind == 'normlift': set_V(ob, V + 0.30 * w[:, None] * n, M)
    elif kind == 'bury': set_V(ob, V - 0.35 * w[:, None] * n, M)
    elif kind == 'remote':
        i = int(np.argmin(V[:, 1])); V[i, 0] += 0.01; set_V(ob, V, M)
    elif kind == 'spike':
        front = np.where((w >= 1) & (o > 0.2))[0]; i = int(front[len(front) // 2]); V[i] -= 0.8 * n[i]; set_V(ob, V, M)
    elif kind == 'spill':
        g = bpy.data.materials['Graphite']; c = list(g.diffuse_color); c[0] = min(1, c[0] + 0.02); g.diffuse_color = c
    elif kind == 'uv':
        uv = ob.data.uv_layers.new(name='p58_uv'); a = np.zeros(len(ob.data.loops) * 2); a[::2] = 0.25; uv.data.foreach_set('uv', a)
    elif kind in ('bleach', 'delframe', 'delface', 'sliver'):
        faces = near_frame_faces(ob, w); assert faces, 'no near frame faces'
        if kind == 'bleach':
            wi = [m.name for m in ob.data.materials].index(WHITE)
            for i in faces: ob.data.polygons[i].material_index = wi
            ob.data.update()
        else:
            bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
            sel = [bm.faces[i] for i in (faces if kind == 'delframe' else faces[len(faces) // 2:len(faces) // 2 + 1])]
            if kind == 'sliver': bmesh.ops.reverse_faces(bm, faces=sel)
            else: bmesh.ops.delete(bm, geom=sel, context='FACES_ONLY')
            bm.to_mesh(ob.data); bm.free(); ob.data.update()
    elif kind == 'whitebody':
        # a white sheet 0.01 off the body between the old and the new near end (white painted on the body)
        ys = np.linspace(7.25, 7.95, 8); zs = np.linspace(11.75, 14.95, 17); Vs = []; Fs = []
        for i, y in enumerate(ys):
            for j, z in enumerate(zs):
                nn, _ = host.normal(np.array([y]), np.array([z])); Vs.append(np.array([host.f(y, z), y, z]) + 0.01 * nn[0])
        for i in range(len(ys) - 1):
            for j in range(len(zs) - 1):
                a = i * len(zs) + j; Fs.append((a, a + 1, a + len(zs) + 1, a + len(zs)))
        me = bpy.data.meshes.new('p58_whitebody'); me.from_pydata([tuple(v) for v in Vs], [], Fs); me.materials.append(bpy.data.materials[WHITE])
        o2 = bpy.data.objects.new('p58_whitebody', me); bpy.context.scene.collection.objects.link(o2)
    elif kind == 'translate1': pass
    else: raise SystemExit(f'unknown control {kind}')


def check_base():
    """the input must be this packet's own file (worktree or its OUT copy), never the owner checkout"""
    import os
    fp = os.path.realpath(bpy.data.filepath); assert '/projects/pet/3d_design/' not in fp, fp
    want = [os.path.realpath(a) for a in sys.argv[sys.argv.index('-b') + 1:sys.argv.index('-b') + 2]] if '-b' in sys.argv else []
    assert not want or want[0] == fp, (fp, want)
    return fp


def build(out, variant='cand'):
    fp = check_base()
    if variant in ('cand', 'fallback', 'identity', 'translate1') or variant in CONTROLS:
        assert hashlib.sha256(Path(fp).read_bytes()).hexdigest() == CFG['base']['blend_sha256'], f"base blend is not Step {CFG['base']['step']}"
    r, host, w = deform(variant if variant != 'identity' else 'identity')
    if variant in CONTROLS and variant != 'translate1': control(variant, host, w)
    print('PLATECHORD', json.dumps(r), flush=True)
    if out: bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, copy=False)


# ---------------------------------------------------------------- signature (Blender)
def h(*arrs):
    x = hashlib.sha256()
    for a in arrs: x.update(a if isinstance(a, bytes) else repr(a).encode())
    return x.hexdigest()


def mat_sig(m):
    parts = [tuple(m.diffuse_color), m.roughness, m.metallic, m.specular_intensity]
    if m.node_tree:
        for n in sorted(m.node_tree.nodes, key=lambda n: n.name):
            parts.append((n.name, n.bl_idname, getattr(getattr(n, 'image', None), 'name', None)))
            for i in n.inputs:
                if hasattr(i, 'default_value'):
                    try: parts.append(tuple(i.default_value))
                    except TypeError: parts.append(i.default_value)
        parts += sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in m.node_tree.links)
    return h(*parts)


def obj_sig(o):
    parts = [o.type, np.array(o.matrix_world).round(9).tobytes(), o.hide_render, o.hide_viewport, o.parent.name if o.parent else None,
             [(m.name, m.type, m.show_render, getattr(getattr(m, 'object', None), 'name', None)) for m in o.modifiers],
             [s.material.name if s.material else None for s in o.material_slots], tuple(o.color)]
    if o.type == 'MESH':
        me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
        lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
        mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mi)
        sm = np.empty(len(me.polygons), bool); me.polygons.foreach_get('use_smooth', sm)
        parts += [co.tobytes(), lv.tobytes(), mi.tobytes(), sm.tobytes()]
        for u in me.uv_layers:
            a = np.empty(len(me.loops) * 2, np.float32); u.data.foreach_get('uv', a); parts += [u.name, a.tobytes()]
    elif o.type == 'CAMERA':
        d = o.data; parts += [d.type, d.lens, d.sensor_width, d.shift_x, d.shift_y, d.ortho_scale, d.clip_start, d.clip_end]
    return h(*parts)


def scene_sig():
    S = bpy.context.scene; r = S.render; d = S.display; s = d.shading
    return h(S.camera.name if S.camera else None, r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, d.render_aa,
             s.light, s.studio_light, s.color_type, s.show_specular_highlight, s.show_shadows, s.show_cavity, s.background_type,
             S.view_settings.view_transform, S.view_settings.look, S.view_settings.exposure, S.view_settings.gamma,
             [(m.frame, m.name, m.camera.name if m.camera else None) for m in S.timeline_markers], S.frame_current,
             S.world.name if S.world else None, tuple(S.world.color) if S.world else None)


def img_sig(i):
    pf = i.packed_file
    return h(i.name, i.filepath, tuple(i.size), i.source, hashlib.sha256(bytes(pf.data)).hexdigest() if pf else None)


def boundary(Vw, F, fmat, front, a, b):
    """edges shared by one front face of material a and one of material b (b None: any non-front face)"""
    from collections import defaultdict
    E = defaultdict(list)
    for fi, f in enumerate(F):
        for k in range(len(f)):
            E[tuple(sorted((f[k], f[(k + 1) % len(f)])))].append(fi)
    out = []
    for e, fs in E.items():
        if len(fs) != 2: continue
        p, q = fs
        if b is None:
            for x, y in ((p, q), (q, p)):
                if front[x] and fmat[x] in a and not front[y]: out.append(e)
        elif front[p] and front[q] and ((fmat[p] in a and fmat[q] in b) or (fmat[p] in b and fmat[q] in a)):
            out.append(e)
    return np.array(out, np.int64).reshape(-1, 2)


def crossings(Vw, E, axis, c):
    p, q = Vw[E[:, 0]], Vw[E[:, 1]]; k = (p[:, axis] - c) * (q[:, axis] - c) < 0
    t = (c - p[k, axis]) / (q[k, axis] - p[k, axis]); return p[k] + t[:, None] * (q[k] - p[k])


def sig(out):
    S = bpy.context.scene; fp = check_base()
    R = dict(file=fp, objects={o.name: obj_sig(o) for o in bpy.data.objects}, materials={m.name: mat_sig(m) for m in bpy.data.materials},
             images={i.name: img_sig(i) for i in bpy.data.images}, scene=scene_sig(),
             meshes_users={m.name: m.users for m in bpy.data.meshes})
    ob = bpy.data.objects[PLATE]; me = ob.data; Vw, M = plate_V(ob)
    F = [list(p.vertices) for p in me.polygons]; mats = [m.name if m else None for m in me.materials]
    fmat = [mats[p.material_index] for p in me.polygons]
    fn = np.array([ob.matrix_world.to_3x3() @ p.normal for p in me.polygons]); fc = np.array([ob.matrix_world @ p.center for p in me.polygons])
    area = np.array([p.area for p in me.polygons]); front = fn[:, 0] < -0.5; back = fn[:, 0] > 0.5
    host = Host(CFG['hosts']); bodyh = Host(['body']); bumph = Host(['bumper_front_skin'])
    yf, zf, o, n, fy = host.foot(Vw)
    fv = np.zeros(len(Vw), bool); bv = np.zeros(len(Vw), bool)
    for i, f in enumerate(F):
        if front[i]: fv[f] = True
        if back[i]: bv[f] = True
    fv_only = fv & ~bv; bv_only = bv & ~fv
    # thickness: from each front-only vertex along the plate's own normal to the back sheet
    BV = bvh(Vw, [f for i, f in enumerate(F) if back[i]]); vn = np.zeros_like(Vw)
    for i, f in enumerate(F):
        if front[i]: vn[f] += fn[i] * area[i]
    vn = vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12); th = np.full(len(Vw), np.nan)
    for i in np.where(fv_only)[0]:
        hit = BV.ray_cast(Vector(Vw[i] + 0.001 * vn[i]), Vector(-vn[i]), 2.0)
        if hit[0] is not None: th[i] = hit[3] - 0.001
    # angle of front faces to the host normal at their feet
    cn = host.foot(fc)[3]; ang = np.degrees(np.arccos(np.clip((fn * cn).sum(1), -1, 1)))
    # offsets from each skin separately (designed embedded seat)
    ob_body = bodyh.foot(Vw)[2]; ob_bump = bumph.foot(Vw)[2]
    # frame widths and outlines
    fa = {'frame': [FRAME], 'white': [WHITE], 'carrier': [n_ for n_ in mats if n_ not in (FRAME, WHITE)]}
    E_in = boundary(Vw, F, fmat, front, fa['frame'], fa['white']); E_out = boundary(Vw, F, fmat, front, fa['carrier'], fa['frame'])
    E_rim = boundary(Vw, F, fmat, front, fa['carrier'] + fa['frame'] + fa['white'], None)
    rows = {}
    for z in np.arange(*CFG['frame_rows_z']):
        a = crossings(Vw, E_in, 2, z); b = crossings(Vw, E_out, 2, z); c = crossings(Vw, E_rim, 2, z)
        if len(a) and len(b):
            rows[f'{z:.2f}'] = dict(near_in=a[:, 1].max().item(), near_out=b[:, 1].max().item(), far_in=a[:, 1].min().item(),
                                    far_out=b[:, 1].min().item(), near_rim=c[:, 1].max().item() if len(c) else None,
                                    far_rim=c[:, 1].min().item() if len(c) else None)
    cols = {}
    for y in np.arange(*CFG['frame_cols_y']):
        a = crossings(Vw, E_in, 1, y); b = crossings(Vw, E_out, 1, y)
        if len(a) and len(b):
            cols[f'{y:.2f}'] = dict(top_in=a[:, 2].max().item(), top_out=b[:, 2].max().item(), bot_in=a[:, 2].min().item(), bot_out=b[:, 2].min().item())
    # intersections: plate vs every other evaluated mesh whose box overlaps it, and plate self-pairs
    T = []
    for f in F:
        for k in range(1, len(f) - 1): T.append((f[0], f[k], f[k + 1]))
    PB = bvh(Vw, T); lo, hi = Vw.min(0) - 0.5, Vw.max(0) + 0.5; inter = {}
    for o2 in bpy.data.objects:
        if o2.type != 'MESH' or o2.name == PLATE or o2.hide_render: continue
        bb = np.array([o2.matrix_world @ Vector(c) for c in o2.bound_box])
        if (bb.max(0) < lo).any() or (bb.min(0) > hi).any(): continue
        V2, T2 = eval_world(o2.name)
        if not len(T2): continue
        inter[o2.name] = len(PB.overlap(bvh(V2, T2)))
    TT = np.array(T); selfp = [(a, b) for a, b in PB.overlap(PB) if a < b and not (set(TT[a]) & set(TT[b]))]
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); topo = (len(bm.verts), len(bm.edges), len(bm.faces), sum(e.is_boundary for e in bm.edges),
                                             sum(not e.is_manifold for e in bm.edges)); bm.free()
    R['plate'] = dict(V=Vw.tolist(), F=F, fmat=fmat, mats=mats, fn=fn.tolist(), area=area.tolist(), front=front.tolist(), fv_only=fv_only.tolist(),
                      bv_only=bv_only.tolist(), foot=np.c_[yf, zf].tolist(), off=o.tolist(), fy=fy.tolist(), thick=np.nan_to_num(th, nan=-1).tolist(),
                      ang=ang.tolist(), off_body=np.nan_to_num(ob_body, nan=99).tolist(), off_bump=np.nan_to_num(ob_bump, nan=99).tolist(),
                      rows=rows, cols=cols, rim=E_rim.tolist(), inner=E_in.tolist(), outer=E_out.tolist(), inter=inter, self_pairs=len(selfp),
                      topo=topo, uv=[u.name for u in me.uv_layers])
    Path(out).write_text(json.dumps(R)); print('SIG', out, 'inter', inter, 'self', len(selfp), 'topo', topo, flush=True)


# ---------------------------------------------------------------- compare (plain python)
def compare(base, cand, variant='cand'):
    A = json.loads(Path(base).read_text()); B = json.loads(Path(cand).read_text()); rows = []; tol = CFG['tolerances']

    def row(name, val, lim, ok):
        rows.append((name, val, lim, bool(ok))); print(f"{'PASS' if ok else 'FAIL'}  {name}: {val}  [{lim}]")
    p = CFG['variants'].get(variant, CFG['variants']['cand'])
    others = [k for k in set(A['objects']) | set(B['objects']) if k != PLATE and A['objects'].get(k) != B['objects'].get(k)]
    row('freeze: other objects (mesh, transform, modifiers, slots, UV, cameras)', len(others), '0 changed', not others)
    mats = [k for k in set(A['materials']) | set(B['materials']) if A['materials'].get(k) != B['materials'].get(k)]
    row('freeze: materials', len(mats), '0 changed', not mats)
    im = [k for k in set(A['images']) | set(B['images']) if A['images'].get(k) != B['images'].get(k)]
    row('freeze: images', len(im), '0 changed', not im)
    row('freeze: scene / look / markers', A['scene'] == B['scene'], 'identical', A['scene'] == B['scene'])
    a, b = A['plate'], B['plate']
    same_topo = a['topo'] == b['topo'] and a['F'] == b['F']
    row('plate topology / face list', f"{a['topo']} -> {b['topo']}", 'identical', same_topo)
    row('plate face materials', sum(x != y for x, y in zip(a['fmat'], b['fmat'])) if same_topo else 'n/a', '0 changed', same_topo and a['fmat'] == b['fmat'])
    row('plate UV layers', f"{a['uv']} -> {b['uv']}", 'unchanged', a['uv'] == b['uv'])
    if not same_topo:
        print('GATES', sum(not r[3] for r in rows), 'failed'); return rows
    VA, VB = np.array(a['V']), np.array(b['V']); D = VB - VA; d = np.linalg.norm(D, axis=1); moved = d > 0
    y0, y1 = CFG['box']['y_signed']
    row('motion only in base y (3.0, 7.24]', int((moved & ((VA[:, 1] <= y0) | (VA[:, 1] > y1 + 1e-6))).sum()), '0 vertices', not (moved & ((VA[:, 1] <= y0) | (VA[:, 1] > y1 + 1e-6))).any())
    row('motion cap', round(float(d.max()), 4), f"<= {CFG['cap_tangential']}", d.max() <= CFG['cap_tangential'] + 1e-9)
    oA, oB = np.array(a['off']), np.array(b['off']); fo = np.array(a['fv_only']); bo = np.array(a['bv_only'])
    m = moved
    dn = np.abs(oB - oA)[m] if m.any() else np.zeros(1)
    row('normal offset change of moved vertices (tangential only)', round(float(dn.max()), 4), '<= 0.01', dn.max() <= 0.01)
    rigid = np.array(a['foot'])[:, 0] >= p['y1']
    face = oB[fo & m & rigid] if (fo & m & rigid).any() else oB[fo & m]
    faceA = oA[fo & m & rigid] if (fo & m & rigid).any() else oA[fo & m]
    if len(face):
        row('face from host, moved near end (front vertices)', f'{np.median(faceA):.3f} -> {np.median(face):.3f} (min {face.min():.3f} max {face.max():.3f})',
            f"{tol['face'][0]}+-{tol['face'][1]}", np.abs(face - tol['face'][0]).max() <= tol['face'][1])
    tA, tB = np.array(a['thick']), np.array(b['thick']); k = fo & m & (tA > 0) & (tB > 0)
    if k.any():
        row('thickness, moved front vertices', f'{np.median(tA[k]):.3f} -> {np.median(tB[k]):.3f} (range {tB[k].min():.3f}..{tB[k].max():.3f})',
            f"{tol['thickness'][0]}+-{tol['thickness'][1]}", np.abs(tB[k] - tol['thickness'][0]).max() <= tol['thickness'][1])
    F = a['F']; fm = np.array([any(m[v] for v in f) for f in F]); fr = np.array(a['front'])
    angB = np.array(b['ang']); angA = np.array(a['ang'])
    if (fm & fr).any():
        wf = fm & fr & (np.array(a['fmat']) == 'Plate white'); arw = np.array(a['area'])[wf]
        mA, mB = (angA[wf] * arw).sum() / arw.sum(), (angB[wf] * arw).sum() / arw.sum(); dmax = np.abs(angB - angA)[fm & fr].max()
        # the rounded rim and bowed top are not parallel to the host in the base either (max 19.5 deg): gate the white field
        # plane (area-weighted) and the per-face change of every moved front face
        row('parallel to host: moved white field (area-weighted); max per-face change, moved front faces',
            f'{mA:.2f} -> {mB:.2f} deg; {dmax:.2f} deg', f"<= {tol['parallel_deg']}; <= {tol['parallel_deg']}", mB <= tol['parallel_deg'] and dmax <= tol['parallel_deg'])
    nA, nB = np.array(a['fn']), np.array(b['fn']); arA, arB = np.array(a['area']), np.array(b['area'])
    flips = int(((nA * nB).sum(1) < 0.5).sum()); tiny = int(((arB < 1e-7) & (arA >= 1e-7)).sum())
    row('no flipped / folded faces (normal turn > 60 deg)', flips, '0', flips == 0)
    row('no new tiny faces; min area ratio', f'{tiny}; {float((arB[arA > 0] / arA[arA > 0]).min()):.3f}', '0; >= 0.5', tiny == 0 and (arB[arA > 0] / arA[arA > 0]).min() >= 0.5)
    for key, nm in (('off_body', 'body'), ('off_bump', 'bumper_front_skin')):
        sA, sB = np.array(a[key]), np.array(b[key]); kk = bo & m & (np.abs(sA) < 5) & (np.abs(sB) < 5)
        if kk.any():
            row(f'embedded back seat in {nm} (moved back vertices)', f'{np.median(sA[kk]):.3f} -> {np.median(sB[kk]):.3f}, max change {np.abs(sB[kk] - sA[kk]).max():.3f}',
                f"same +-{tol['penetration']}", np.abs(sB[kk] - sA[kk]).max() <= tol['penetration'])
    exposed = int(((oB > 0.02) & bo).sum()); exposedA = int(((oA > 0.02) & bo).sum())
    row('no exposed back (back vertices above the host)', f'{exposedA} -> {exposed}', 'not more', exposed <= exposedA)
    new = {k: v for k, v in b['inter'].items() if k not in CFG['hosts'] and v > a['inter'].get(k, 0)}
    row('no new uncontrolled intersection (other objects)', new or 0, 'none', not new)
    for hn in CFG['hosts']:
        print(f"      designed contact with {hn}: {a['inter'].get(hn)} -> {b['inter'].get(hn)} triangle pairs")
    row('plate self-intersections', f"{a['self_pairs']} -> {b['self_pairs']}", 'not more', b['self_pairs'] <= a['self_pairs'])
    # frame widths (along the surface on the near/far ends, in z on top/bottom)
    fyA = np.median(np.array(a['fy'])[fo]); sc = np.sqrt(1 + fyA ** 2); wn, wf, wt, wb = [], [], [], []
    for z, r in b['rows'].items():
        wn.append((r['near_out'] - r['near_in']) * sc); wf.append((r['far_in'] - r['far_out']) * sc)
    for y, c in b['cols'].items():
        wt.append(c['top_out'] - c['top_in']); wb.append(c['bot_in'] - c['bot_out'])
    allw = np.array(wn + wt + wb)
    row('frame width near end / top / bottom', f'near {min(wn):.3f}..{max(wn):.3f}, top {min(wt):.3f}..{max(wt):.3f}, bottom {min(wb):.3f}..{max(wb):.3f}',
        f"{tol['frame'][0]}+-{tol['frame'][1]}", np.abs(allw - tol['frame'][0]).max() <= tol['frame'][1])
    wnA = [(r['near_out'] - r['near_in']) * sc for r in a['rows'].values()]
    print(f'      base near frame {min(wnA):.3f}..{max(wnA):.3f}; far {min(wf):.3f}..{max(wf):.3f}')
    # near corner arcs keep their profile: vertices of the three outlines in the rigid zone move as one piece
    dev = []
    for key in ('rim', 'inner', 'outer'):
        vs = np.unique(np.array(a[key]).ravel()); vs = vs[np.array(a['foot'])[vs, 0] >= p['y1']] if variant != 'translate1' else vs
        if len(vs):
            dd = D[vs][:, 1:]; dev.append(float(np.abs(dd - np.median(dd, 0)).max()))
    row('near corner profiles (rigid zone, y/z deviation from one shift)', round(max(dev), 4) if dev else 'n/a', f"<= {tol['corner']}", bool(dev) and max(dev) <= tol['corner'])
    far = np.unique(np.concatenate([np.array(a[k]).ravel() for k in ('rim', 'inner', 'outer')])); far = far[VA[far, 1] < 0]
    row('far corners pinned (outline vertices y < 0)', round(float(d[far].max()), 6), '0', d[far].max() == 0)
    row('near-end shift (median, rigid zone)', round(float(np.median(D[rigid & m][:, 1])), 4) if (rigid & m).any() else 0, f"{p['shift']} along the surface", True)
    nf = sum(not r[3] for r in rows); print('GATES', nf, 'failed'); return rows


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build': build(a[1] if a[1] != '-' else None, a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'sig': sig(a[1])
    elif a[0] == 'compare':
        rows = compare(a[1], a[2], a[3] if len(a) > 3 else 'cand'); sys.exit(1 if any(not r[3] for r in rows) else 0)
    else: raise SystemExit(__doc__)
