"""R47 D1 small details, each item separable by flag (no lettering, logos or plate characters anywhere).

    Blender -b BASE.blend -P details.py -- build OUT.blend ITEMS        # ITEMS: comma list or 'all'
    Blender -b X.blend    -P details.py -- render DIR TAG [ITEMS]       # whole-car paint + per-item close-ups
    Blender -b X.blend    -P details.py -- check BASE.blend OUT.json    # per-object change, open edges, crossings
    Blender -b X.blend    -P details.py -- photo DIR TAG CAMS           # registered photo cameras (ref/cameras)

Items:
  b7  tail-lamp recolour: red lens dim, smoke lens, pale strips to smoke (slot materials only, geometry untouched)
  c1  sunroof outline: rounded rectangle x -6.3..7.2, y +-12.1, R 3, groove 0.4 wide x 0.2 deep on the roof
  c2  headlamp internals: two soft-grey reflector bowls + light bulb discs + clear rim as colour boundaries; flute noise smoothed
  c4  front-door lock dot 1.4 mm (colour dot, handle-recess black) aft of the front handle
  c5  oval exhaust tip 3.6 x 2.4 with a 0.4 lip, silver, replacing the round tube end
  c6  plate colours: front white, rear yellow, 0.4 dark frame; plain field
  c8  fog lamp: smooth pale-smoke lens disc with a 0.4 dark ring over the slotted grille
"""
import json, os, re, sys, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(os.path.dirname(HERE), 'agents', 'ref', 'cameras')
ALL = ('b7', 'c1', 'c2', 'c4', 'c5', 'c6', 'c8')
WIDE_CAMS = (11, 2, 1)
CLOSE_W = 1400
# item -> (camera marker frame, world box lo, hi) for the close-up crop
CLOSE = {
    'b7': (9, (63.0, -27.0, 17.0), (73.5, 27.0, 28.0)),
    'c1': (2, (-9.0, -14.5, 41.0), (10.0, 14.5, 46.0)),
    'c2': (2, (-73.0, -27.0, 16.5), (-63.0, -8.0, 23.0)),
    'c4': (3, (-7.0, -28.5, 21.5), (3.5, -26.0, 26.5)),
    'c5': (9, (62.0, -20.5, 6.5), (73.0, -11.0, 13.0)),
    'c6': (10, (-76.0, -12.0, 8.0), (-70.0, 12.0, 17.0)),
    'c6r': (9, (69.0, -12.0, 17.0), (74.0, 12.0, 28.0)),
    'c8': (10, (-73.5, -23.0, 8.0), (-69.0, -15.0, 12.0)),
}


def srgb2lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# ---------------------------------------------------------------- blender helpers
def arrays(o):
    me = o.data
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    M = np.array(o.matrix_world)
    return V @ M[:3, :3].T + M[:3, 3]


def faces(o):
    me = o.data
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', T)
    return T.reshape(-1, 3)


def mat(name, srgb, rough=0.32, metal=0.0):
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*srgb2lin(srgb).tolist(), 1.0)
    m.roughness, m.metallic = rough, metal
    return m


def slot(o, m):
    mats = o.data.materials
    for i, x in enumerate(mats):
        if x == m:
            return i
    mats.append(m)
    return len(mats) - 1


def hash_obj(o):
    me = o.data
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V)
    fm = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', fm)
    h = hashlib.sha256(V.tobytes()).hexdigest()[:16]
    mats = [re.sub(r'\.\d{3}$', '', x.name) if x else '' for x in me.materials]
    hm = hashlib.sha256(fm.tobytes() + json.dumps(mats).encode() + json.dumps(
        [[round(c, 4) for c in x.diffuse_color] if x else 0 for x in me.materials]).encode()).hexdigest()[:16]
    return h, hm


# ---------------------------------------------------------------- items
def item_b7(R):
    """slot materials of the two tail-lamp meshes swapped; material indices and vertices untouched"""
    import bpy
    red = mat('Lamp red', (40, 13, 18))      # catalogue (48,16,22) measured 25.8 on white-5; this gives 23.1 (target 14-20 +-5)
    red_hi = mat('Lamp red tier', (50, 15, 21))
    smoke = mat('Lamp smoke', (15, 15, 17))
    MAP = {'Garnet': red, 'Wine': red, 'Glint': red_hi, 'Ruby': red_hi,
           'Quartz': smoke, 'Mist': smoke, 'Smoke': smoke, 'Alloy': smoke, 'Steel': smoke,
           'Outer diffuser': smoke, 'Insert diffuser': smoke}
    out = {}
    for n in ('tail_lamp_p1_lens', 'tail_panel_p1_lens'):
        me = bpy.data.objects[n].data
        assert me.users == 1, n
        for i, m in enumerate(me.materials):
            if m and m.name in MAP:
                out[f'{n}:{m.name}'] = MAP[m.name].name
                me.materials[i] = MAP[m.name]
    R['b7'] = dict(slots=out)


# ---------------------------------------------------------------- geometry helpers (curves are 2D in a projection plane)
def rrect(c, h, R, step=0.12):
    """CCW rounded rectangle, centre c, half sizes h, corner radius R"""
    R = min(R, h[0], h[1])
    pts = []
    for (sx, sy, a0) in ((1, 1, 0.0), (-1, 1, 90.0), (-1, -1, 180.0), (1, -1, 270.0)):
        cx, cy = c[0] + sx * (h[0] - R), c[1] + sy * (h[1] - R)
        n = max(3, int(np.ceil(np.pi / 2 * R / step)))
        for t in np.linspace(np.radians(a0), np.radians(a0 + 90), n + 1)[:-1]:
            pts.append((cx + R * np.cos(t), cy + R * np.sin(t)))
        # straight run to the next corner is one segment
    return np.array(pts)


def sdf_rrect(p, c, h, R):
    q = np.abs(p - np.asarray(c)) - (np.asarray(h) - R)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(np.maximum(q[:, 0], q[:, 1]), 0) - R


def area2(P):
    return 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])


def resample(P, step):
    Q = np.vstack([P, P[:1]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    n = max(8, int(round(L[-1] / step)))
    t = np.linspace(0, L[-1], n + 1)[:-1]
    return np.c_[np.interp(t, L, Q[:, 0]), np.interp(t, L, Q[:, 1])]


def smooth_loop(P, sigma, step=0.05):
    Q = resample(P, step)
    k = max(1, int(round(3 * sigma / step)))
    w = np.exp(-0.5 * (np.arange(-k, k + 1) * step / sigma) ** 2); w /= w.sum()
    return np.c_[[np.convolve(np.r_[Q[-k:, i], Q[:, i], Q[:k, i]], w, 'valid') for i in (0, 1)]].T


def seg_dist(Q, P):
    """distance from each point of Q to the closed polyline P"""
    A, B = P, np.roll(P, -1, 0)
    AB = B - A; L2 = np.maximum((AB ** 2).sum(1), 1e-18)
    out = np.empty(len(Q))
    for a in range(0, len(Q), 500):
        q = Q[a:a + 500, None, :]
        t = np.clip(((q - A) * AB).sum(2) / L2, 0, 1)
        out[a:a + 500] = np.linalg.norm(q - (A + t[..., None] * AB), axis=2).min(1)
    return out


def offset_loop(P, d):
    """d > 0 moves a CCW loop inward; swallowtails at tight corners are dropped (points nearer than d to P)"""
    P = resample(P, 0.05)
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    Q = P + d * np.c_[-t[:, 1], t[:, 0]]
    keep = seg_dist(Q, P) >= abs(d) * 0.98
    return resample(Q[keep], 0.05)


def inside(pts, poly):
    out = np.zeros(len(pts), bool)
    x0, y0 = poly[:, 0][None], poly[:, 1][None]
    x1, y1 = np.roll(poly[:, 0], -1)[None], np.roll(poly[:, 1], -1)[None]
    for a in range(0, len(pts), 4000):
        x, y = pts[a:a + 4000, :1], pts[a:a + 4000, 1:2]
        c = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / np.where(y1 == y0, 1e-30, y1 - y0) + x0)
        out[a:a + 4000] = c.sum(1) % 2 == 1
    return out


def bm_of(o):
    import bmesh
    assert np.allclose(np.array(o.matrix_world), np.eye(4)), o.name
    assert o.data.users == 1, o.name
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    return bm


def bm_put(bm, o):
    import bmesh
    tri = [f for f in bm.faces if len(f.verts) > 3]
    if tri:
        bmesh.ops.triangulate(bm, faces=tri)
    bm.to_mesh(o.data); o.data.update(); bm.free()


def fsel(o, pred):
    """indices of polygons for which pred(centre, normal, material_index) holds (numpy)"""
    me = o.data; n = len(me.polygons)
    cen = np.empty(n * 3); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
    nor = np.empty(n * 3); me.polygons.foreach_get('normal', nor); nor = nor.reshape(-1, 3)
    fm = np.empty(n, int); me.polygons.foreach_get('material_index', fm)
    return np.flatnonzero(pred(cen, nor, fm))


def uv(co, ax):
    return np.array([co[ax[0]], co[ax[1]]])


def cut_loop(bm, faces, P, ax):
    """split every face of `faces` along the closed 2D polyline P (plane coords ax); returns the updated face list"""
    import bmesh
    from bmesh.types import BMFace
    box = {}

    def bb(f):
        c = np.array([uv(v.co, ax) for v in f.verts])
        return c.min(0), c.max(0)
    faces = [f for f in faces if f.is_valid]
    for f in faces:
        box[f] = bb(f)
    n = len(P)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        lo, hi = np.minimum(a, b) - 1e-4, np.maximum(a, b) + 1e-4
        cand = [f for f in faces if (box[f][0] <= hi).all() and (box[f][1] >= lo).all()]
        if not cand:
            continue
        d = b - a; d /= np.linalg.norm(d)
        no = [0.0, 0.0, 0.0]; no[ax[0]], no[ax[1]] = -d[1], d[0]
        co = [0.0, 0.0, 0.0]; co[ax[0]], co[ax[1]] = a[0], a[1]
        edges = list({e for f in cand for e in f.edges}); verts = list({v for f in cand for v in f.verts})
        ret = bmesh.ops.bisect_plane(bm, geom=cand + edges + verts, dist=1e-5, plane_co=co, plane_no=no)
        cs = set(cand)
        newf = [g for g in ret['geom'] if isinstance(g, BMFace)]
        faces = [f for f in faces if f.is_valid and f not in cs] + newf
        for f in newf:
            box[f] = bb(f)
    return faces


def region_loop(fset, ax, sigma):
    """longest boundary loop of a face set, smoothed, CCW, as 2D plane coords"""
    cnt = {}
    for f in fset:
        for e in f.edges:
            cnt[e] = cnt.get(e, 0) + 1
    be = [e for e, c in cnt.items() if c == 1]
    adj = {}
    for e in be:
        for v in e.verts:
            adj.setdefault(v, []).append(e)
    used, loops = set(), []
    for e0 in be:
        if e0 in used:
            continue
        loop, e, v = [], e0, e0.verts[0]
        while True:
            used.add(e); loop.append(v)
            v = e.other_vert(v)
            nxt = [x for x in adj[v] if x not in used]
            if not nxt:
                break
            e = nxt[0]
        if len(loop) > 8:
            loops.append(np.array([uv(x.co, ax) for x in loop]))
    L = max(loops, key=lambda q: np.abs(area2(q)))
    if area2(L) < 0:
        L = L[::-1]
    return smooth_loop(L, sigma)


def fcen2(faces, ax):
    return np.array([uv(f.calc_center_median(), ax) for f in faces])


def slot_idx(o, name):
    for i, m in enumerate(o.data.materials):
        if m and m.name == name:
            return i
    raise KeyError(name)


# ---------------------------------------------------------------- C1 sunroof
SUN = dict(c=(0.45, 0.0), h=(6.75, 12.1), R=3.0, w=0.4, depth=0.2)


def item_c1(R):
    import bpy
    o = bpy.data.objects['body']
    c, h, Rr, hw = SUN['c'], SUN['h'], SUN['R'], SUN['w'] / 2
    paint = [i for i, m in enumerate(o.data.materials) if m and m.name == 'Matte']
    idx = fsel(o, lambda cen, nor, fm: np.isin(fm, paint) & (nor[:, 2] > 0.5) &
               (np.abs(sdf_rrect(cen[:, :2], c, h, Rr)) < 1.2))
    bm = bm_of(o)
    faces = [bm.faces[i] for i in idx]
    ax = (0, 1)
    for off in (-hw, -hw / 2, hw / 2, hw):
        faces = cut_loop(bm, faces, rrect(c, (h[0] + off, h[1] + off), Rr + off, 0.15), ax)
    bm.normal_update()
    vs = list({v for f in faces for v in f.verts})
    p = np.array([[v.co.x, v.co.y] for v in vs])
    d = np.abs(sdf_rrect(p, c, h, Rr))
    dep = SUN['depth'] * np.clip((hw - d) / (hw / 2), 0, 1)
    moved = 0
    for v, z in zip(vs, dep):
        if z > 1e-7:
            v.co.z -= float(z); moved += 1      # straight down: the xy projection is unchanged, so nothing can fold
    g = slot_idx(o, 'Graphite')
    fc = fcen2(faces, ax)
    band = np.abs(sdf_rrect(fc, c, h, Rr)) < hw - 1e-4
    for f, k in zip(faces, band):
        if k:
            f.material_index = g
    bm_put(bm, o)
    R['c1'] = dict(faces_cut=len(faces), verts_moved=moved, groove_faces=int(band.sum()), depth=SUN['depth'], width=SUN['w'])


# ---------------------------------------------------------------- C4 door lock dot
LOCK = dict(d=1.4, gap=1.5, depth=0.2, wall=0.15)


def item_c4(R):
    import bpy
    o = bpy.data.objects['body']
    hv = arrays(bpy.data.objects['handle_front'])
    out = {}
    g = slot_idx(o, 'Graphite')
    r1 = LOCK['d'] / 2; r0 = r1 - LOCK['wall']
    sides = []
    for sgn in (1, -1):
        hs = hv[np.sign(hv[:, 1]) == sgn]
        cx, cz = float(hs[:, 0].max() + LOCK['gap']), float(0.5 * (hs[:, 2].min() + hs[:, 2].max()))
        idx = fsel(o, lambda cen, nor, fm: (nor[:, 1] * sgn > 0.7) & (np.hypot(cen[:, 0] - cx, cen[:, 2] - cz) < 1.6))
        sides.append((sgn, cx, cz, idx))
    bm = bm_of(o)
    sides = [(sgn, cx, cz, [bm.faces[i] for i in idx]) for sgn, cx, cz, idx in sides]
    for sgn, cx, cz, faces in sides:
        ax = (0, 2)
        for r in (r0, r1):
            t = np.linspace(0, 2 * np.pi, 49)[:-1]
            faces = cut_loop(bm, faces, np.c_[cx + r * np.cos(t), cz + r * np.sin(t)], ax)
        bm.normal_update()
        vs = list({v for f in faces for v in f.verts})
        rr = np.array([np.hypot(v.co.x - cx, v.co.z - cz) for v in vs])
        dep = LOCK['depth'] * np.clip((r1 - rr) / (r1 - r0), 0, 1)
        for v, z in zip(vs, dep):
            if z > 1e-7:
                v.co.y -= sgn * float(z)        # straight inboard: the xz projection is unchanged, so nothing can fold
        fc = fcen2(faces, ax)
        k = np.hypot(fc[:, 0] - cx, fc[:, 1] - cz) < r1
        for f, q in zip(faces, k):
            if q:
                f.material_index = g
        out['y+' if sgn > 0 else 'y-'] = dict(centre_xz=[round(cx, 3), round(cz, 3)], dot_faces=int(k.sum()), verts_moved=int((dep > 1e-7).sum()))
    bm_put(bm, o)
    R['c4'] = out


# ---------------------------------------------------------------- C6 plates (front white, rear yellow, 0.4 dark frame, plain)
PLATE = dict(frame=0.4, front=(236, 236, 230), rear=(242, 196, 30), frame_rgb=(24, 24, 26))


def plate_region(o, pred, colour, R, key):
    idx = fsel(o, pred)
    bm = bm_of(o)
    faces = [bm.faces[i] for i in idx]
    ax = (1, 2)
    outer = region_loop(faces, ax, 0.08)
    inner = smooth_loop(offset_loop(outer, PLATE['frame']), 0.05)
    inner = resample(inner, 0.12)
    faces = cut_loop(bm, faces, inner, ax)
    fld = slot(o, mat(colour[0], colour[1], rough=0.4))
    frm = slot(o, mat('Plate frame', PLATE['frame_rgb']))
    k = inside(fcen2(faces, ax), inner)
    for f, q in zip(faces, k):
        f.material_index = fld if q else frm
    bm_put(bm, o)
    w, h = outer.max(0) - outer.min(0)
    R[key] = dict(field_faces=int(k.sum()), frame_faces=int((~k).sum()), outer_wh=[round(float(w), 2), round(float(h), 2)])


def item_c6(R):
    import bpy
    pf = bpy.data.objects['plate_front_p1_lens']
    a = slot_idx(pf, 'Alloy')
    plate_region(pf, lambda cen, nor, fm: (fm == a) & (nor[:, 0] < -0.5), ('Plate white', PLATE['front']), R, 'c6_front')
    b = bpy.data.objects['body']
    a = slot_idx(b, 'Alloy')
    plate_region(b, lambda cen, nor, fm: (fm == a) & (nor[:, 0] > 0.5) & (cen[:, 0] > 71.5), ('Plate yellow', PLATE['rear']), R, 'c6_rear')


# ---------------------------------------------------------------- C2 headlamp internals
# photo: two reflector bowls (outboard dipped, inboard main) behind a clear lens, each with a bulb; the lens rim stays clear
HL = dict(rim=0.35, bowls=((0.28, 0.205), (0.72, 0.205)), bowl_h=0.36, zc=0.53, bulb=0.9, smooth_it=80, cap=0.12, wrap=-0.25,
          cup=(170, 176, 182), bulb_rgb=(232, 232, 226))


def ellipse(c, a, b, n=72):
    t = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    return np.c_[c[0] + a * np.cos(t), c[1] + b * np.sin(t)]


def item_c2(R):
    import bpy
    o = bpy.data.objects['headlamp']
    cr = slot_idx(o, 'Crystal')
    cup = slot(o, mat('Reflector', HL['cup'], rough=0.3))
    blb = slot(o, mat('Bulb', HL['bulb_rgb'], rough=0.3))
    bm = bm_of(o)
    out = {}
    ax = (1, 2)
    for sgn in (1, -1):
        bm.faces.ensure_lookup_table()
        bm.normal_update()
        wrap = [f for f in bm.faces if f.material_index == cr and f.normal.x < HL['wrap'] and f.calc_center_median().y * sgn > 0]
        faces = [f for f in wrap if f.normal.x < -0.5]
        # lens flute noise: x-only Laplacian on interior vertices (outline pinned), capped
        fs = set(wrap)
        vin = [v for v in {v for f in wrap for v in f.verts} if all(f in fs for f in v.link_faces)]
        nb = [[e.other_vert(v) for e in v.link_edges] for v in vin]
        x0 = np.array([v.co.x for v in vin])
        for _ in range(HL['smooth_it']):
            nx = np.array([np.mean([u.co.x for u in q]) for q in nb])
            cur = np.array([v.co.x for v in vin])
            new = np.clip(cur + 0.5 * (nx - cur), x0 - HL['cap'], x0 + HL['cap'])
            for v, x in zip(vin, new):
                v.co.x = float(x)
        dx = np.abs(np.array([v.co.x for v in vin]) - x0)
        outer = region_loop(faces, ax, 0.15)
        lim = resample(smooth_loop(offset_loop(outer, HL['rim']), 0.2), 0.12)
        lo, hi = outer.min(0), outer.max(0)
        W, H = hi - lo
        # u runs outboard -> inboard on both sides
        cs, loops = [], []
        for fu, fa in HL['bowls']:
            u = lo[0] + (fu if sgn < 0 else 1 - fu) * W
            c = (u, lo[1] + HL['zc'] * H)
            cs.append(c)
            loops.append(ellipse(c, fa * W, HL['bowl_h'] * H))
        faces = cut_loop(bm, faces, lim, ax)
        for L in loops:
            faces = cut_loop(bm, faces, L, ax)
        for c in cs:
            faces = cut_loop(bm, faces, ellipse(c, HL['bulb'] / 2, HL['bulb'] / 2, 40), ax)
        fc = fcen2(faces, ax)
        kin = inside(fc, lim)
        kc = kin & np.any([inside(fc, L) for L in loops], axis=0)
        kb = np.any([np.hypot(fc[:, 0] - c[0], fc[:, 1] - c[1]) < HL['bulb'] / 2 for c in cs], axis=0)
        for f, a_, b_ in zip(faces, kc, kb):
            f.material_index = blb if b_ else (cup if a_ else cr)
        A = abs(area2(outer))
        out['y+' if sgn > 0 else 'y-'] = dict(lens_wh=[round(float(W), 2), round(float(H), 2)], lens_area=round(A, 2),
                                              bowl_faces=int((kc & ~kb).sum()), bulb_faces=int(kb.sum()),
                                              bulb_centres=[[round(float(x), 2) for x in c] for c in cs],
                                              smooth_verts=len(vin), smooth_dx_max=round(float(dx.max()), 4), smooth_dx_p50=round(float(np.median(dx)), 4))
    bm_put(bm, o)
    R['c2'] = out


# ---------------------------------------------------------------- C8 fog lens (new smooth lens over the slats)
FOG = dict(inset=0.05, ring=0.4, rings=(0.0, 0.1, 0.2, 0.3, 0.4, 0.55, 0.7), thick=0.12, ahead=0.06, lens=(176, 182, 186), ring_rgb=(22, 22, 24))


def item_c8(R):
    import bpy, bmesh
    src = bpy.data.objects['foglamp_p1_lens']
    gr = slot_idx(src, 'Graphite')
    bs = bm_of(src)
    me = bpy.data.meshes.new('fog_lens')
    ob = bpy.data.objects.new('fog_lens', me)
    for c in src.users_collection:
        c.objects.link(ob)
    me.materials.append(mat('Fog lens', FOG['lens'], rough=0.25))
    me.materials.append(mat('Fog ring', FOG['ring_rgb']))
    bm = bmesh.new()
    out = {}
    ax = (1, 2)
    for sgn in (1, -1):
        faces = [f for f in bs.faces if f.material_index != gr and f.normal.x < -0.5 and f.calc_center_median().y * sgn > 0]
        P = resample(smooth_loop(offset_loop(region_loop(faces, ax, 0.15), FOG['inset']), 0.1), 0.1)
        V = np.array([v.co[:] for v in {v for f in faces for v in f.verts}])
        A = np.c_[np.ones(len(V)), V[:, 1], V[:, 2], V[:, 1] ** 2, V[:, 1] * V[:, 2], V[:, 2] ** 2]
        cf = np.linalg.lstsq(A, V[:, 0], rcond=None)[0]
        back = float((V[:, 0] - A @ cf).min()) - FOG['ahead']
        f2x = lambda y, z: float(np.array([1, y, z, y * y, y * z, z * z]) @ cf) + back
        # nested rings = per-axis scaled copies of the outline about its box centre (inset d is exact on the straight
        # sides, never folds for a convex outline) -> quad strips + convex centre cap
        lo, hi = P.min(0), P.max(0); C = 0.5 * (lo + hi); hw = 0.5 * (hi - lo)
        rings = [C + (P - C) * ((hw - d) / hw) for d in FOG['rings']]
        fx = lambda y, z: f2x(y, z) - FOG['thick']
        RV = [[bm.verts.new((fx(y, z), float(y), float(z))) for y, z in r] for r in rings]
        n = len(P); sheet = []
        for k in range(len(RV) - 1):
            m = 0 if FOG['rings'][k] >= FOG['ring'] - 1e-9 else 1
            for i in range(n):
                j = (i + 1) % n
                f = bm.faces.new((RV[k][i], RV[k][j], RV[k + 1][j], RV[k + 1][i])); f.material_index = m
                sheet.append(f)
        cap = bm.faces.new(RV[-1]); cap.material_index = 0
        sheet += bmesh.ops.triangulate(bm, faces=[cap], quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
        k = np.array([f.material_index == 0 for f in sheet])
        ext = bmesh.ops.extrude_face_region(bm, geom=sheet, use_keep_orig=True)
        nv = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
        for v in nv:
            v.co.x = f2x(v.co.y, v.co.z)
        for g in ext['geom']:
            if isinstance(g, bmesh.types.BMFace):
                g.material_index = 1
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        out['y+' if sgn > 0 else 'y-'] = dict(outline_pts=len(P), lens_faces=int(k.sum()), ring_faces=int((~k).sum()),
                                              front_ahead_of_slats=round(FOG['ahead'] + FOG['thick'], 3))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    tri = [f for f in bm.faces if len(f.verts) > 3]
    if tri:
        bmesh.ops.triangulate(bm, faces=tri)
    bm.to_mesh(me); bm.free(); bs.free()
    for p in me.polygons:
        p.use_smooth = False
    R['c8'] = out


# ---------------------------------------------------------------- C5 oval exhaust tip
EXH = dict(a=1.8, b=1.2, lip=0.4, lip_len=0.45, wall=0.25, bore=2.6, n=72)


def item_c5(R):
    import bpy, bmesh
    o = bpy.data.objects['exhaust']
    V = arrays(o)
    x0, x1 = float(V[:, 0].min()), float(V[:, 0].max())
    cy, cz = float(0.5 * (V[:, 1].min() + V[:, 1].max())), float(0.5 * (V[:, 2].min() + V[:, 2].max()))
    a, b, L, ll, w = EXH['a'], EXH['b'], EXH['lip'], EXH['lip_len'], EXH['wall']
    t = np.linspace(0, 2 * np.pi, EXH['n'] + 1)[:-1]
    # outer profile stations (x, grow), inner bore stations
    outer = [(x0, 0.0), (x1 - ll, 0.0)] + [(x1 - ll + ll * s, L * np.sin(0.5 * np.pi * s) ** 2) for s in np.linspace(0.2, 1.0, 5)]
    inner = [(x1, 0.0), (x1 - EXH['bore'], 0.0)]
    bm = bmesh.new()

    def ring(x, da, db):
        return [bm.verts.new((x, cy + (a + da) * np.cos(q), cz + (b + db) * np.sin(q))) for q in t]
    ro = [ring(x, g, g) for x, g in outer]
    ri = [ring(x, -w, -w) for x, g in inner]
    n = len(t)
    sil, blk = 0, 1

    def band(r0, r1, m, flip=False):
        for i in range(n):
            j = (i + 1) % n
            q = (r0[i], r0[j], r1[j], r1[i])
            f = bm.faces.new(q[::-1] if flip else q); f.material_index = m
    for k in range(len(ro) - 1):
        band(ro[k], ro[k + 1], sil)
    band(ro[-1], ri[0], sil)            # end annulus: lip -> bore mouth
    band(ri[0], ri[1], blk)             # bore wall
    c0 = bm.verts.new((x1 - EXH['bore'], cy, cz)); c1 = bm.verts.new((x0, cy, cz))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ri[1][i], ri[1][j], c0)).material_index = blk
        bm.faces.new((ro[0][j], ro[0][i], c1)).material_index = blk
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = o.data
    me.clear_geometry()
    me.materials.clear()
    me.materials.append(bpy.data.materials['Wheel silver'])
    me.materials.append(bpy.data.materials['Graphite'])
    fmi = [f.material_index for f in bm.faces]
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('material_index', fmi)
    for p in me.polygons:
        p.use_smooth = True
    R['c5'] = dict(x=[round(x0, 2), round(x1, 2)], centre_yz=[round(cy, 2), round(cz, 2)], outer=[2 * a, 2 * b], lip=L,
                   faces=len(me.polygons))


ITEMS = {'b7': item_b7, 'c1': item_c1, 'c2': item_c2, 'c4': item_c4, 'c5': item_c5, 'c6': item_c6, 'c8': item_c8}



def build(out_blend, items):
    import bpy
    R = {}
    for it in items:
        ITEMS[it](R)
    bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=False)
    print('BUILD', json.dumps(R))
    json.dump(R, open(out_blend + '.json', 'w'), indent=1)


# ---------------------------------------------------------------- renders
def border(s, cam, lo, hi):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    P = [world_to_camera_view(s, cam, Vector((x, y, z))) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    u = np.array([[p.x, p.y] for p in P])
    return np.clip(u.min(0), 0, 1), np.clip(u.max(0), 0, 1)


def render(d, tag, items):
    import bpy
    s = bpy.context.scene
    os.makedirs(d, exist_ok=True)
    W0, H0 = s.render.resolution_x, s.render.resolution_y
    markers = {m.frame: m.camera for m in s.timeline_markers}
    W = 2000
    for f in WIDE_CAMS:
        s.frame_set(f); s.camera = markers[f]
        s.render.use_border = False
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, int(round(W * H0 / W0)), 100
        s.render.filepath = os.path.join(d, f'{tag}_cam{f:02d}.png')
        bpy.ops.render.render(write_still=True)
    for it in items:
        f, lo, hi = CLOSE[it]
        s.frame_set(f); s.camera = markers[f]
        a, b = border(s, markers[f], lo, hi)
        k = min(CLOSE_W / ((b[0] - a[0]) * W0), 15000.0 / max(W0, H0))
        s.render.resolution_x, s.render.resolution_y = int(round(W0 * k)), int(round(H0 * k))
        s.render.use_border, s.render.use_crop_to_border = True, True
        s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = a[0], b[0], a[1], b[1]
        s.render.filepath = os.path.join(d, f'{tag}_{it}.png')
        bpy.ops.render.render(write_still=True)
        s.render.use_border = False


def photo(d, tag, names):
    import bpy
    s = bpy.context.scene
    os.makedirs(d, exist_ok=True)
    for n in names:
        c = json.load(open(os.path.join(REF, n + '.json')))
        cd = bpy.data.cameras.new('c_' + n); co = bpy.data.objects.new('c_' + n, cd)
        s.collection.objects.link(co)
        co.location = c['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = c['rotation_quat_wxyz']
        cd.lens, cd.sensor_width, cd.sensor_fit = c['lens_mm'], c['sensor_width_mm'], 'HORIZONTAL'
        cd.shift_x, cd.shift_y, cd.clip_start, cd.clip_end = c['shift_x'], c['shift_y'], 1, 5000
        for m in list(s.timeline_markers):
            s.timeline_markers.remove(m)
        s.camera = co
        s.render.use_border = False
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 2000, int(round(2000 * c['height'] / c['width'])), 100
        s.render.film_transparent = True
        s.render.filepath = os.path.join(d, f'{tag}_{n}.png')
        bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- self-check
def check(base_path, out_json):
    import bpy
    from mathutils.bvhtree import BVHTree
    cur = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    with bpy.data.libraries.load(base_path, link=False) as (src, dst):
        names = list(src.objects)
        dst.objects = list(names)
    base = {n: o for n, o in zip(names, dst.objects) if o is not None and o.type == 'MESH'}
    rep = dict(changed_geometry=[], changed_colour=[], added=[], removed=sorted(set(base) - set(cur)))
    trees = {}

    def tri(o):
        V = arrays(o); T = faces(o)
        return V, T

    for n, o in cur.items():
        if n not in base:
            rep['added'].append(n); continue
        g1, c1 = hash_obj(o)
        g0, c0 = hash_obj(base[n])
        if g1 != g0 or len(o.data.polygons) != len(base[n].data.polygons):
            rep['changed_geometry'].append(n)
        elif c1 != c0:
            rep['changed_colour'].append(n)
    touched = rep['changed_geometry'] + rep['added']

    def open_edges(o):
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data)
        r = (sum(1 for e in bm.edges if len(e.link_faces) == 1), sum(1 for e in bm.edges if len(e.link_faces) > 2))
        bm.free()
        return r
    rep['topology'] = {}
    for n in touched:
        oe1 = open_edges(cur[n]); oe0 = open_edges(base[n]) if n in base else (0, 0)
        rep['topology'][n] = dict(open=[oe0[0], oe1[0]], nonmanifold=[oe0[1], oe1[1]])

    def pairs(objs, other):
        """triangle-overlap pair count between object and every other mesh (current state)"""
        V, T = tri(objs)
        t = BVHTree.FromPolygons(V.tolist(), T.tolist(), epsilon=0.0)
        out = {}
        for m, q in other.items():
            if m == objs.name:
                continue
            Vq = arrays(q)
            lo, hi = V.min(0) - 0.1, V.max(0) + 0.1
            if (Vq.max(0) < lo).any() or (Vq.min(0) > hi).any():
                continue
            Tq = faces(q)
            keep = ((Vq[Tq] >= lo).all(2) & (Vq[Tq] <= hi).all(2)).any(1)
            if not keep.any():
                continue
            tq = BVHTree.FromPolygons(Vq.tolist(), Tq[keep].tolist(), epsilon=0.0)
            k = len(t.overlap(tq))
            if k:
                out[m] = k
        return out
    def new_face_self(o, ob):
        """triangle overlaps among faces of o that are not in its base ob (by vertex coordinates), vs all faces of o nearby"""
        V, T = tri(o)
        V0 = arrays(ob)
        key0 = set(map(tuple, np.round(V0, 6).tolist()))
        isnew = np.array([tuple(r) not in key0 for r in np.round(V, 6).tolist()])
        fn = np.flatnonzero(isnew[T].any(1))
        if len(fn) == 0:
            return dict(new_faces=0, self_pairs=0)
        lo, hi = V[T[fn]].reshape(-1, 3).min(0) - 0.2, V[T[fn]].reshape(-1, 3).max(0) + 0.2
        near = np.flatnonzero(((V[T] >= lo).all(2) & (V[T] <= hi).all(2)).any(1))
        ta = BVHTree.FromPolygons(V.tolist(), T[fn].tolist(), epsilon=0.0)
        tb = BVHTree.FromPolygons(V.tolist(), T[near].tolist(), epsilon=0.0)
        pr = np.array(ta.overlap(tb), dtype=np.int64).reshape(-1, 2)
        if len(pr):
            a, b = T[fn[pr[:, 0]]], T[near[pr[:, 1]]]
            pr = pr[~(a[:, :, None] == b[:, None, :]).any((1, 2))]
        return dict(new_faces=int(len(fn)), self_pairs=int(len(pr)))
    rep['self'] = {n: new_face_self(cur[n], base[n]) for n in rep['changed_geometry'] if n in base}
    rep['crossings'] = {}
    for n in touched:
        c1 = pairs(cur[n], cur)
        c0 = pairs(base[n], base) if n in base else {}
        new = {m: c1[m] - c0.get(m, 0) for m in c1 if c1[m] > c0.get(m, 0)}
        rep['crossings'][n] = dict(base=c0, cand=c1, new=new)
    json.dump(rep, open(out_json, 'w'), indent=1)
    print('CHECK', json.dumps(rep))


def main(argv):
    step = argv[0]
    if step == 'build':
        items = ALL if argv[2] == 'all' else tuple(x for x in argv[2].split(',') if x)
        build(argv[1], items)
    elif step == 'render':
        render(argv[1], argv[2], tuple(x for x in (argv[3] if len(argv) > 3 else '').split(',') if x))
    elif step == 'photo':
        photo(argv[1], argv[2], argv[3].split(','))
    elif step == 'check':
        check(argv[1], argv[2])


if __name__ == '__main__' and '--' in sys.argv:
    main(sys.argv[sys.argv.index('--') + 1:])
