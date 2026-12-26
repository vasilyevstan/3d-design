"""Roof-header slot backing (S06) and right-hand flush fuel flap (S09) on the current exterior study.

    Blender -b COPY.blend --python-exit-code 1 -P roofslot_fuel.py -- build OUT.blend [s06] [s09]

Everything is measured from the loaded file, so it re-runs on later mains. Writes OUT.blend and OUT.json
(numbers, gates and negative controls). Exits non-zero if any gate fails or any control passes.

S06: a separate closed strip `header_return` (paint) under the roof lip on both sides, filling the air between the
body roof underside and the dlo_chrome top from the A-pillar top to the C-pillar top, embedded EMBED into both.
It ends at the chrome's inner edge (plus enough to make 0.45 mm stock) and never reaches below the chrome, so the
window opening is untouched.
S09: a flush circular shut cut into `body` on the right flank only (+y): the faces inside R_DEL are replaced by a
re-projected disc with an annular groove (outer diameter FLAP_D, GROOVE_W wide, GROOVE_D deep); the flap skin and
the surround stay on the original surface.
"""
import bpy, bmesh, json, math, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# S06
X0, X1, DX = -12.5, 27.5, 0.25     # header run (stations); ends where the chrome turns down the pillars
Y_SCAN = (-19.0, -16.8, 0.05)       # |y| scan across the lip
EMBED = 0.06                        # into roof underside and chrome top
STOCK = 0.50                        # minimum width (>= 0.45 by design)
NY = 8
# S09
FLAP_C = (51.2, 27.45, 22.9)
FLAP_D = 5.30
GROOVE_W = 0.45
GROOVE_D = 0.22
R_DEL = 4.2
SEG = 96


def mesh_arrays(me):
    co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def topo(me):
    """open (1-face) and non-manifold (>2-face) edge counts"""
    ne = len(me.edges); nl = len(me.loops)
    ei = np.empty(nl, np.int64); me.loops.foreach_get('edge_index', ei)
    c = np.bincount(ei, minlength=ne)
    return dict(open=int((c == 1).sum()), nonmanifold=int((c > 2).sum()), wire=int((c == 0).sum()),
                verts=len(me.vertices), faces=len(me.polygons))


def self_overlaps(verts, polys):
    if not polys: return 0
    t = BVHTree.FromPolygons([tuple(v) for v in verts], polys, all_triangles=False)
    return len(t.overlap(t))


def region_polys(me, centre, radius):
    co = mesh_arrays(me)
    pc = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
    sel = np.where(np.linalg.norm(pc - np.array(centre), axis=1) < radius)[0]
    polys = [tuple(me.polygons[i].vertices) for i in sel]
    used = sorted({v for p in polys for v in p}); m = {v: k for k, v in enumerate(used)}
    return co[used], [tuple(m[v] for v in p) for p in polys]


# ---------------------------------------------------------------- S06
def header_sections(bb, bc, side):
    """per station: list of (y, chrome_top_z, roof_bottom_z) over the lip interval"""
    st = []
    for x in np.arange(X0, X1 + 1e-6, DX):
        rows = []
        for a in np.arange(*Y_SCAN):
            y = -side * a
            p = bc.ray_cast(Vector((x, y, 46)), Vector((0, 0, -1)))[0]
            if p is None or p.z < 39: rows.append(None); continue
            q = bb.ray_cast(Vector((x, y, p.z - 0.3)), Vector((0, 0, 1)))[0]
            rows.append((y, p.z, q.z) if (q is not None and q.z - p.z < 1.2) else (y, p.z, None))
        st.append((float(x), rows))
    return st


def header_rings(bb, bc, side):
    rings = []; prev = None
    for x, rows in header_sections(bb, bc, side):
        ok = [r for r in rows if r and r[2] is not None]
        if ok:
            # contiguous run (in scan order) with the largest roof-over-chrome gap
            best = max(ok, key=lambda r: r[2] - r[1]); i = rows.index(best); a = b = i
            while a - 1 >= 0 and rows[a - 1] and rows[a - 1][2] is not None: a -= 1
            while b + 1 < len(rows) and rows[b + 1] and rows[b + 1][2] is not None: b += 1
            run = rows[a:b + 1]
            ya, yb = abs(run[0][0]), abs(run[-1][0])          # outer, inner |y|
            ys = np.array([abs(r[0]) for r in run]); ct = np.array([r[1] for r in run]); rb = np.array([r[2] for r in run])
            prev = (ya, yb, ys, ct, rb)
        else:   # no roof underside over the chrome (B-pillar seat): close this run, start the next one after it
            if rings and rings[-1] is not None: rings.append(None)
            continue
        yb2 = min(yb, ya - STOCK)                               # |y| decreases inward
        Y = np.linspace(ya, yb2, NY)
        cti = np.interp(-Y, -ys, ct); rbi = np.interp(-Y, -ys, rb)
        bot = np.minimum(cti, rbi) - EMBED
        top = np.maximum(rbi, cti) + EMBED
        rings.append((x, side * Y, bot, top))
    runs, cur = [], []
    for r in rings + [None]:
        if r is None:
            if len(cur) >= 4: runs.append(cur)
            cur = []
        else: cur.append(r)
    return runs


def loft(rings, name, mat):
    verts, faces = [], []
    for x, Y, bot, top in rings:
        # closed section: bottom from outer to inner, then top back
        for y, z in zip(Y, bot): verts.append((x, y, z))
        for y, z in zip(Y[::-1], top[::-1]): verts.append((x, y, z))
    n = 2 * NY; k = len(rings)
    for s in range(k - 1):
        for i in range(n):
            a, b = s * n + i, s * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range(n))[::-1]); faces.append(tuple(range((k - 1) * n, k * n)))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = p.index < len(me.polygons) - 2      # caps flat
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def build_s06(rep):
    dv = bpy.context.evaluated_depsgraph_get()
    body, ch = bpy.data.objects['body'], bpy.data.objects['dlo_chrome']
    bb, bc = BVHTree.FromObject(body, dv), BVHTree.FromObject(ch, dv)
    obs = []
    for side, nm in ((-1, 'L'), (1, 'R')):
        runs = header_rings(bb, bc, side)
        parts = [loft(r, f'header_return_{nm}{k}', bpy.data.materials['Matte']) for k, r in enumerate(runs)]
        bpy.ops.object.select_all(action='DESELECT')
        for q in parts: q.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = parts[0]; o.name = f'header_return_{nm}'
        obs.append(o); rings = [r for run in runs for r in run]
        w = [abs(r[1][0] - r[1][-1]) for r in rings]; h = [float((r[3] - r[2]).min()) for r in rings]
        rep[f'header_{nm}'] = dict(stations=len(rings), runs=[[r[0][0], r[-1][0]] for r in runs], width_min=min(w),
                                   height_min=h and min(h), lowest_z=float(min(r[2].min() for r in rings)),
                                   topo=topo(o.data), self_overlaps=self_overlaps([tuple(v.co) for v in o.data.vertices],
                                                                                   [tuple(p.vertices) for p in o.data.polygons]))
    return obs


def seat_air(obs):
    """max air between the strip and roof underside / chrome top over a fine grid inside the strip footprint"""
    dv = bpy.context.evaluated_depsgraph_get()
    body, ch = bpy.data.objects['body'], bpy.data.objects['dlo_chrome']
    bb, bc = BVHTree.FromObject(body, dv), BVHTree.FromObject(ch, dv)
    worst = {}
    for o in obs:
        bt = BVHTree.FromObject(o, dv); side = 1 if o.name.endswith('R') else -1
        air = []
        for x in np.arange(X0 + 0.05, X1, 0.1):
            for a in np.arange(*Y_SCAN):
                y = -side * a
                tt = bt.ray_cast(Vector((x, y, 46)), Vector((0, 0, -1)))[0]
                if tt is None: continue
                tb = bt.ray_cast(Vector((x, y, 30)), Vector((0, 0, 1)))[0]
                p = bc.ray_cast(Vector((x, y, 46)), Vector((0, 0, -1)))[0]
                if p is None or p.z < 39: continue
                q = bb.ray_cast(Vector((x, y, p.z - 0.3)), Vector((0, 0, 1)))[0]
                up = max(0.0, q.z - tt.z) if (q is not None and q.z - p.z < 1.2) else 0.0
                dn = max(0.0, tb.z - p.z)
                air.append(max(up, dn))
        worst[o.name] = float(max(air)) if air else None
    return worst


def aim_cam(name, loc, target, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(c)
    c.location = loc; c.rotation_mode = 'QUATERNION'
    c.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y'); c.data.lens = lens
    c.data.clip_start = 1; c.data.clip_end = 2000; bpy.context.view_layer.update(); return c


def slot_pixels(extra=()):
    """diagnostic header cameras (catalogue 'history-roof-underside' and its mirror), proxy `tub` excluded: count
    see-through pixels between a near-side roof hit above and the dlo_chrome hit below, per column"""
    dv = bpy.context.evaluated_depsgraph_get()
    trees = [('body', BVHTree.FromObject(bpy.data.objects['body'], dv)),
             ('dlo_chrome', BVHTree.FromObject(bpy.data.objects['dlo_chrome'], dv))]
    trees += [('b_pillar', BVHTree.FromObject(bpy.data.objects['b_pillar'], dv))]
    trees += [(o.name, BVHTree.FromObject(o, dv)) for o in extra]
    res = {}
    for side in (-1, 1):
        cam = aim_cam('diag', (9, 81 * side, 54), (0, 16 * side, 42), 108); w, h = 1440, 893
        mx = cam.calc_matrix_camera(dv, x=w, y=h).inverted(); m = cam.matrix_world
        cnt = 0; cols = 0
        for u in range(150, 1351):
            state = 0; run = 0
            for vv in range(370, 500):
                nn = mx @ Vector((2 * u / w - 1, 1 - 2 * vv / h, -1, 1)); ff = mx @ Vector((2 * u / w - 1, 1 - 2 * vv / h, 1, 1))
                o = m @ Vector([z / nn.w for z in nn[:3]]); d = (m @ Vector([z / ff.w for z in ff[:3]]) - o).normalized()
                best = None
                for nm, t in trees:
                    hit = t.ray_cast(o, d)
                    if hit[0] is not None and (best is None or hit[3] < best[1]): best = (nm, hit[3], hit[0])
                near = best is not None and best[2].y * side > 16.5 and best[2].z > 40
                if state == 0 and near and best[0] == 'body': state = 1
                elif state == 1:
                    if near and best[0] == 'dlo_chrome': cnt += run; cols += run > 0; break
                    if not near: run += 1
                    elif best[0] == 'body': run = 0
        bpy.data.objects.remove(cam)
        res['L' if side < 0 else 'R'] = dict(pixels=cnt, columns=cols)
    return res


# ---------------------------------------------------------------- S09
def frame(bvh, c):
    p, n, _, _ = bvh.find_nearest(Vector(c))
    n = n.normalized(); u = (Vector((1, 0, 0)) - n * n.x).normalized(); v = n.cross(u)
    return p, n, u, v


def surf(bvh, c, n, u, v, r, t):
    q = c + (u * math.cos(t) + v * math.sin(t)) * r
    h = bvh.ray_cast(q + n * 2, -n)[0]
    return h


def build_s09(rep, side=1):
    body = bpy.data.objects['body']; me = body.data
    bvh = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    cen = (FLAP_C[0], side * FLAP_C[1], FLAP_C[2])
    c, n, u, v = frame(bvh, cen)
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()

    def rel(co):
        d = co - c; return d.dot(u), d.dot(v), d.dot(n)
    dead = []
    for f in bm.faces:
        if f.normal.dot(n) < 0.3: continue          # outer skin only (an inner layer lies ~1 mm under the flank)
        ok = True
        for vv in f.verts:
            a, b, h = rel(vv.co)
            if a * a + b * b > R_DEL ** 2 or not -0.85 < h < 0.6: ok = False; break
        if ok: dead.append(f)
    dset = set(dead)
    mat = dead[0].material_index; smooth = dead[0].smooth
    # boundary: edges of dead faces shared with a kept face
    bedges = [e for f in dead for e in f.edges if any(g not in dset for g in e.link_faces)]
    # orientation of the kept neighbour along each boundary edge
    nxt = {}
    for e in bedges:
        kept = [g for g in e.link_faces if g not in dset][0]
        for l in kept.loops:
            if l.edge == e: nxt[l.link_loop_next.vert] = l.vert      # reverse direction for the new face
    loop = [next(iter(nxt))]
    while True:
        w = nxt[loop[-1]]
        if w == loop[0]: break
        loop.append(w)
    assert len(loop) == len(nxt), ('boundary is not one simple loop', len(loop), len(nxt))
    kept_normal = [g for g in bedges[0].link_faces if g not in dset][0].normal.dot(n)
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    loose_e = [e for e in bm.edges if not e.link_faces]
    bmesh.ops.delete(bm, geom=loose_e, context='EDGES'); bm.verts.ensure_lookup_table()
    loose = [vv for vv in bm.verts if not vv.link_edges]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')

    ro, ri = FLAP_D / 2, FLAP_D / 2 - GROOVE_W
    T = [2 * math.pi * i / SEG for i in range(SEG)]

    def ring(r, depth=0.0):
        out = []
        for t in T:
            h = surf(bvh, c, n, u, v, r, t)
            out.append(bm.verts.new(h - n * depth))
        return out
    rb = [math.hypot((x.co - c).dot(u), (x.co - c).dot(v)) for x in loop]
    r_sur = min(3.0, min(rb) - 0.15)
    assert r_sur > ro + 0.1, ('hole boundary too close to the shut', min(rb))
    centre = bm.verts.new(bvh.ray_cast(c + n * 2, -n)[0])
    rings = [ring(0.75), ring(1.5), ring(ri), ring(ri, GROOVE_D), ring(ro, GROOVE_D), ring(ro), ring(r_sur)]
    new = []
    for i in range(SEG):
        new.append(bm.faces.new((centre, rings[0][i], rings[0][(i + 1) % SEG])))
    for A, B in zip(rings, rings[1:]):
        for i in range(SEG):
            j = (i + 1) % SEG
            new.append(bm.faces.new((A[i], B[i], B[j], A[j])))
    # orient so the flap skin faces +n
    probe = new[SEG // 2]; probe.normal_update()
    if probe.normal.dot(n) < 0:
        for f in new: f.normal_flip()
    # strip between the outer ring and the hole boundary (two-pointer by polar angle)
    outer = rings[-1]
    ang = lambda vv: math.atan2((vv.co - c).dot(v), (vv.co - c).dot(u)) % (2 * math.pi)
    L = list(loop)
    # boundary loop direction: make its angle increase like the ring
    s = sum(((ang(L[(k + 1) % len(L)]) - ang(L[k]) + math.pi) % (2 * math.pi)) - math.pi for k in range(len(L)))
    if s < 0: L = L[::-1]
    k0 = min(range(len(L)), key=lambda k: ang(L[k])); L = L[k0:] + L[:k0]
    i = j = 0; nI, nJ = SEG, len(L); strip = []
    unwrap = lambda a, base: a + 2 * math.pi if a < base - 1e-9 else a
    aI = [T[k] for k in range(SEG)] + [2 * math.pi]
    aJ = [ang(x) for x in L]; aJ = [aJ[0]] + [unwrap(a, aJ[0]) for a in aJ[1:]] + [aJ[0] + 2 * math.pi]
    while i < nI or j < nJ:
        if j >= nJ or (i < nI and aI[i + 1] <= aJ[j + 1]):
            strip.append(bm.faces.new((outer[i % nI], L[j % nJ], outer[(i + 1) % nI]))); i += 1
        else:
            strip.append(bm.faces.new((outer[i % nI], L[j % nJ], L[(j + 1) % nJ]))); j += 1
    for f in strip:
        f.normal_update()
        if f.normal.dot(n) < 0: f.normal_flip()
    for f in new + strip:
        f.material_index = mat; f.smooth = smooth
    for f in new[SEG * 3: SEG * 6]:         # groove walls and floor: flat, so the shut reads as a crisp line
        f.smooth = False
    for R_ in (rings[2], rings[5]):
        for i in range(SEG):
            e = bm.edges.get((R_[i], R_[(i + 1) % SEG]))
            if e: e.smooth = False
    bm.to_mesh(me); me.update(); bm.free()
    rep['flap'] = dict(centre=list(c), normal=list(n), outer_d=FLAP_D, groove_w=GROOVE_W, depth=GROOVE_D,
                       deleted_faces=len(dead), boundary_verts=len(L), boundary_r=[min(rb), max(rb)], r_surround=r_sur, new_faces=len(new) + len(strip),
                       kept_normal_dot=kept_normal)
    return c, n, u, v


def flap_probe(bvh, c, n, u, v, side=1):
    """radial heights relative to the parent surface (taken from the base at the same points)"""
    res = {}
    for r in (0.0, 1.0, 2.0, FLAP_D / 2 - GROOVE_W / 2, 2.95, 3.3):
        hs = []
        for k in range(24):
            t = 2 * math.pi * k / 24; q = c + (u * math.cos(t) + v * math.sin(t)) * r
            h = bvh.ray_cast(q + n * 2, -n)[0]
            hs.append(None if h is None else (h - q).dot(n))
        res[round(r, 3)] = hs
    return res


def flap_gate(probe, base_probe):
    rg = round(FLAP_D / 2 - GROOVE_W / 2, 3)
    dev = lambda r: [a - b for a, b in zip(probe[r], base_probe[r])]
    groove = dev(rg)
    skin = [d for r in probe if r != rg for d in dev(r)]
    depth_ok = all(-0.25 - 1e-3 <= d <= -0.20 + 1e-3 for d in groove)
    skin_ok = all(abs(d) <= 0.08 for d in skin)
    return dict(groove_min=min(groove), groove_max=max(groove), skin_dev_max=max(abs(d) for d in skin),
                depth_ok=depth_ok, skin_ok=skin_ok, pass_=depth_ok and skin_ok)


def local_bvh(me, centre, radius, mirror=False):
    vs, ps = region_polys(me, centre, radius)
    if mirror: vs = vs * np.array([1, -1, 1]); ps = [p[::-1] for p in ps]
    return BVHTree.FromPolygons([tuple(x) for x in vs], ps, all_triangles=False)


# ---------------------------------------------------------------- driver
def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    assert a[0] == 'build', a
    out = a[1]; items = [x.lower() for x in a[2:]] or ['s06', 's09']
    rep = dict(items=items, controls={}, gates={})
    body = bpy.data.objects['body']
    rep['body_topo_before'] = topo(body.data)
    co_before = mesh_arrays(body.data)
    fails = []
    if 's06' in items:
        rep['slot_base'] = slot_pixels()
        obs = build_s06(rep)
        air = seat_air(obs); rep['seat_air'] = air
        g = dict(seat_air_ok=all(v is not None and v <= 0.05 for v in air.values()),
                 manifold=all(rep[f'header_{s}']['topo']['open'] == 0 and rep[f'header_{s}']['topo']['nonmanifold'] == 0 for s in 'LR'),
                 self_overlaps=all(rep[f'header_{s}']['self_overlaps'] == 0 for s in 'LR'),
                 stock=all(rep[f'header_{s}']['width_min'] >= 0.45 for s in 'LR'))
        rep['gates']['s06_mesh'] = g; fails += [f's06.{k}' for k, v in g.items() if not v]
        rep['controls']['s06_base_no_strip'] = dict(pix=rep.get('slot_base'), failed=sum(v['pixels'] for v in rep['slot_base'].values()) > 0)
        pc = slot_pixels(obs); rep['gates']['s06_slot_pixels'] = pc
        if sum(v['pixels'] for v in pc.values()) > 0: fails.append('s06 slot pixels')
        if not rep['controls']['s06_base_no_strip']['failed']: fails.append('control s06 base passed')
        # must-fail control: lower the strip top 0.3 mm over 6 mm (x -6..0), left side
        o = obs[0]; me = o.data; saved = [tuple(vv.co) for vv in me.vertices]
        n2 = 2 * NY
        for idx in range(len(me.vertices)):
            vv = me.vertices[idx]
            if -6.0 <= vv.co.x <= 0.0 and (idx % n2) >= NY: vv.co.z -= 0.3
        me.update()
        ctl = seat_air([o]); cpx = slot_pixels(obs)
        rep['controls']['s06_erase_0p3_over_6mm'] = dict(seat_air=ctl, pix=cpx, must_fail=True,
                                                         failed=ctl[o.name] > 0.05 and cpx['L']['pixels'] > 0)
        for vv, s in zip(me.vertices, saved): vv.co = s
        me.update()
        if not rep['controls']['s06_erase_0p3_over_6mm']['failed']: fails.append('control s06 erase passed')
    if 's09' in items:
        before_l = local_bvh(body.data, (FLAP_C[0], -FLAP_C[1], FLAP_C[2]), 8)
        before_r = local_bvh(body.data, FLAP_C, 8)
        ov_before = self_overlaps(*region_polys(body.data, FLAP_C, 6))
        c, n, u, v = build_s09(rep)
        cl, nl_, ul, vl = c * 1, n * 1, u * 1, v * 1; cl.y *= -1; nl_.y *= -1; ul.y *= -1; vl.y *= -1
        after_r = local_bvh(body.data, FLAP_C, 8)
        after_l = local_bvh(body.data, (FLAP_C[0], -FLAP_C[1], FLAP_C[2]), 8)
        base_r = flap_probe(before_r, c, n, u, v); base_l = flap_probe(before_l, cl, nl_, ul, vl)
        gr = flap_gate(flap_probe(after_r, c, n, u, v), base_r)
        gl = flap_gate(flap_probe(after_l, cl, nl_, ul, vl), base_l)
        left_clean = gl['skin_dev_max'] <= 0.02 and gl['groove_min'] > -0.02
        ov_after = self_overlaps(*region_polys(body.data, FLAP_C, 6))
        rep['gates']['s09'] = dict(right=gr, left=gl, left_clean=left_clean, overlaps_before=ov_before,
                                   overlaps_after=ov_after)
        if not gr['pass_']: fails.append('s09 right')
        if not left_clean: fails.append('s09 left loop present')
        if ov_after > ov_before: fails.append('s09 new self-intersections')
        # controls (all must fail): no door, 0.4 mm proud puck, mirrored duplicate
        g0 = flap_gate(base_r, base_r); g0['pass_'] = g0['pass_'] and g0['groove_min'] < -0.2
        pk_v, pk_f = [], []
        for k in range(SEG):
            t = 2 * math.pi * k / SEG
            q = before_r.ray_cast(c + (u * math.cos(t) + v * math.sin(t)) * (FLAP_D / 2 - GROOVE_W) + n * 2, -n)[0]
            pk_v.append(tuple(q + n * 0.4)); pk_v.append(tuple(q - n * 0.1))
        pk_v.append(tuple(c + n * 0.4))
        for k in range(SEG):
            j = (k + 1) % SEG; pk_f.append((2 * SEG, 2 * k, 2 * j)); pk_f.append((2 * k, 2 * k + 1, 2 * j + 1, 2 * j))
        puck = BVHTree.FromPolygons(pk_v, pk_f)

        class Union:
            def __init__(s, *t): s.t = t
            def ray_cast(s, o, d):
                hs = [t.ray_cast(o, d) for t in s.t]; hs = [h for h in hs if h[0] is not None]
                return min(hs, key=lambda h: h[3]) if hs else (None, None, None, None)
        g1 = flap_gate(flap_probe(Union(after_r, puck), c, n, u, v), base_r)
        mir = local_bvh(body.data, FLAP_C, 8, mirror=True)
        g2 = flap_gate(flap_probe(mir, cl, nl_, ul, vl), base_l)
        g2_clean = g2['skin_dev_max'] <= 0.02 and g2['groove_min'] > -0.02
        rep['controls']['s09_no_door'] = dict(gate=g0, failed=not g0['pass_'])
        rep['controls']['s09_proud_puck_0p4'] = dict(gate=g1, failed=not g1['pass_'])
        rep['controls']['s09_mirrored_duplicate'] = dict(gate=g2, failed=not g2_clean)
        for k in ('s09_no_door', 's09_proud_puck_0p4', 's09_mirrored_duplicate'):
            if not rep['controls'][k]['failed']: fails.append('control passed: ' + k)
        # geometry outside the flap footprint unchanged
        co_after = mesh_arrays(body.data)
        far = np.linalg.norm(co_before - np.array(c), axis=1) > R_DEL + 0.6
        far_a = np.linalg.norm(co_after - np.array(c), axis=1) > R_DEL + 0.6
        A, B = co_before[far], co_after[far_a]
        A = A[np.lexsort(A.T[::-1])]; B = B[np.lexsort(B.T[::-1])]
        rep['outside_unchanged'] = bool(A.shape == B.shape and np.array_equal(A, B))
        if not rep['outside_unchanged']: fails.append('s09 outside footprint changed')
    rep['body_topo_after'] = topo(body.data)
    tb, ta = rep['body_topo_before'], rep['body_topo_after']
    rep['gates']['body_topo_unchanged'] = tb['open'] == ta['open'] and tb['nonmanifold'] == ta['nonmanifold']
    if not rep['gates']['body_topo_unchanged']: fails.append('body topology changed')
    rep['fails'] = fails
    json.dump(rep, open(out.replace('.blend', '.json'), 'w'), indent=1, default=float)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('REPORT', json.dumps(rep['gates'], default=float)); print('FAILS', fails)
    if fails: sys.exit(1)


if __name__ == '__main__':
    main()
