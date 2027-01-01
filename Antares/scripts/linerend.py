"""Wheelhouse liner ends.

    Blender -b STEP220.blend --python-exit-code 1 -P linerend.py -- front OUT.blend
    Blender -b STEP223.blend --python-exit-code 1 -P linerend.py -- leading OUT.blend
    Blender -b STEP224.blend --python-exit-code 1 -P linerend.py -- rear-return OUT.blend  (set ANTARES_BPYLIB)

At the sill, only the front liner's outer edge changes. At the leading end,
the last six sections follow the tyre and taper under the bumper.
The rear return covers the painted fold behind the tyre without lowering the end.

Rear liner aft end behind the rear tyre (Catalogue 60, P66 / C08, D66).

In the owner's side photograph the rear wheelhouse liner ends level with the bumper bottom; the model's `liner_R` /
`liner_wall_R` aft tongue hangs ~49 px (2.47 mm projected) below the bumper as a black flap over open ground.

    Blender -b X.blend --python-exit-code 1 -P linerend.py -- prove OUTDIR TAG [variant]   # coverage survey (in memory)
    Blender -b X.blend --python-exit-code 1 -P linerend.py -- build OUT.blend [variant]     # taper_aft (+ controls)
    Blender -b X.blend --python-exit-code 1 -P linerend.py -- render OUTDIR TAG [variant]   # saved look, IDs, masks, cov
    python3 linerend.py check OUTDIR BASE TAG                                               # check_end rows (plain python)

`prove_coverage` casts every pixel of the frozen S crop through the whole liner stack to the first non-liner hit
(object, face, material, depth, xyz) with 4x sub-samples on owner boundaries, and records first-hit owners over the
r<=14 mm rear opening boxes of arch.py (c01/c03/c09/c11, S, L, Q, both mirrored sides, extended to the frame bottom)
plus AA-off first-hit ID renders of every listed view and its mirror.  `taper_aft` shortens the aft end of `liner_R`
station by station: each end vertex keeps its |y| and its own face (inner, outer or end cap) and slides back along
that face's base polyline about the rear axle, re-spaced over [theta_keep, end]; the coincident `liner_wall_R`
vertices follow.  The outboard truncation is the smallest .25 deg step that brings the S trailing row to the target,
with the other stations graded by the frozen seed proportions.  Numbers live in ../agents/ref/linerend.json.
"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'linerend.json').read_text())
AX = tuple(CFG['axle_xz'])
LIN = tuple(CFG['objects'])
try:
    import bpy
    from mathutils import Vector, Matrix, Quaternion
except ImportError:
    bpy = None
if bpy is not None:
    sys.path.insert(0, str(HERE))
    import arch                                    # noqa: E402  (opening_boxes / opening_owners / see_through_gate)
    import welldepth                               # noqa: E402  (saved-look render, IDs, face-class masks, coverage)


# ------------------------------------------------------------------ geometry helpers
def verts(o):
    a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def set_verts(o, V):
    o.data.vertices.foreach_set('co', np.asarray(V, np.float64).ravel()); o.data.update()


def polar(V):
    return np.degrees(np.arctan2(V[:, 2] - AX[1], V[:, 0] - AX[0])), np.hypot(V[:, 0] - AX[0], V[:, 2] - AX[1])


def face_polylines(V):
    """inner (wheel) and outer face polylines of the band in (theta, x, z) from the untouched inboard station"""
    t, r = polar(V)
    k = np.where((np.abs(V[:, 1] + 15.5) < 1e-3) & (V[:, 0] > 40) & (t > -20) & (t < 40))[0]
    k = k[np.argsort(t[k])]
    pairs = [k[i:i + 2] for i in range(0, len(k) - 1, 2)]
    inner = np.array([p[np.argmin(r[p])] for p in pairs]); outer = np.array([p[np.argmax(r[p])] for p in pairs])
    return {f: (t[ix], V[ix, 0], V[ix, 2]) for f, ix in (('in', inner), ('out', outer))}


def seg_dist(q, P):
    best = (1e9, 0.0)
    for a_, b_ in zip(P[:-1], P[1:]):
        ab = b_ - a_; u = float(np.clip((q - a_) @ ab / (ab @ ab), 0, 1)); d = float(np.linalg.norm(a_ + u * ab - q))
        if d < best[0]: best = (d, u)
    return best


def at_theta(poly, th):
    tt, xx, zz = poly; return float(np.interp(th, tt, xx)), float(np.interp(th, tt, zz))


def classify(V0, poly):
    """moving vertices of liner_R: (index, face, theta on face or cap lambda, |y| station)"""
    t, r = polar(V0); tk = CFG['theta_keep_deg']; z = CFG['zone']
    sel = np.where((V0[:, 0] > z['x'][0]) & (t < tk) & (t > -20) & (np.abs(V0[:, 1]) >= z['abs_y'][0]) & (np.abs(V0[:, 1]) <= z['abs_y'][1]))[0]
    ends = {f: (poly[f][0][0], np.array(at_theta(poly[f], poly[f][0][0]))) for f in poly}
    out = []
    for i in sel:
        q = V0[i, [0, 2]]
        d = {f: seg_dist(q, np.c_[poly[f][1], poly[f][2]])[0] for f in poly}
        cap = seg_dist(q, np.array([ends['in'][1], ends['out'][1]]))
        f = min(d, key=d.get)
        if cap[0] < d[f] - 1e-6 and cap[0] < 0.01:
            out.append((int(i), 'cap', cap[1], round(abs(float(V0[i, 1])), 3), cap[0]))
        else:
            out.append((int(i), f, float(t[i]), round(abs(float(V0[i, 1])), 3), d[f]))
    return out


def station_dt(dt_out):
    """graded truncation (deg) per station from the frozen seed proportions"""
    return {ys: dt_out * f for ys, f in GRADE.items()}


GRADE = {}


def solve_grade(poly):
    """seed truncation per station: terminal z (min of inner/outer end) reaches the seed z"""
    g = {}
    for ys in CFG['stations_abs_y']:
        zt = CFG['seed_terminal_z'][f'{ys:g}' if f'{ys:g}' in CFG['seed_terminal_z'] else str(ys)]
        for d in np.arange(0, 25, 0.01):
            zz = min(at_theta(poly[f], poly[f][0][0] + d)[1] for f in poly)
            if zz >= zt: g[ys] = float(d); break
    top = g[max(g)]
    return {ys: v / top for ys, v in g.items()}, g


def apply_taper(V0, poly, moving, dts, spike=0.0, collapse=False, extend=0.0):
    """new liner_R vertices: truncation dts[|y|] (deg) at each station; returns V and per-vertex displacement"""
    V = V0.copy(); tk = CFG['theta_keep_deg']; newend = {}
    for i, f, p, ys, _ in moving:
        d = dts.get(ys, 0.0)
        if f == 'cap': continue
        te = poly[f][0][0]
        if extend:
            dz = -extend * (tk - p) / (tk - te); V[i, 2] += dz; continue
        tn = tk - (tk - p) * (tk - (te + d)) / (tk - te)
        V[i, 0], V[i, 2] = at_theta(poly[f], tn)
    for ys in set(m[3] for m in moving):
        d = dts.get(ys, 0.0); e = {}
        for f in ('in', 'out'):
            te = poly[f][0][0]; e[f] = np.array(at_theta(poly[f], te + d)) if not extend else np.array(at_theta(poly[f], te)) + [0, -extend]
        if collapse: e['out'] = e['in'].copy()
        newend[ys] = e
    for i, f, p, ys, _ in moving:
        if f == 'cap':
            e = newend[ys]; V[i, [0, 2]] = (1 - p) * e['in'] + p * e['out']
        elif collapse and f == 'out' and abs(p - poly['out'][0][0]) < 1e-3:
            V[i, [0, 2]] = newend[ys]['out']
    if spike:
        cand = [m for m in moving if m[1] == 'in' and dts.get(m[3], 0) > 0 and m[2] > poly['in'][0][0] + 1]
        i = cand[0][0]; t, r = polar(V[i:i + 1]); a = math.radians(float(t[0]))
        V[i, 0] -= spike * math.cos(a); V[i, 2] -= spike * math.sin(a)
    return V


# ------------------------------------------------------------------ cameras
def cam_json(name):
    if name in CFG['extra_cameras']:
        return CFG['extra_cameras'][name]
    return welldepth.cam_json(name)


MW = np.diag([1.0, -1.0, 1.0, 1.0]); MX = np.diag([-1.0, 1.0, 1.0, 1.0])


def bcamera(name, mirror=False):
    """Blender camera for a view; mirror = the same camera reflected through y=0 (image flipped back afterwards)"""
    S = bpy.context.scene; j = cam_json(name)
    for m in list(S.timeline_markers):                 # camera-bound markers would override S.camera
        S.timeline_markers.remove(m)
    cd = bpy.data.cameras.new('le_' + name); co = bpy.data.objects.new('le_' + name, cd); S.collection.objects.link(co)
    cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36; cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0; cd.clip_start = 1 if name in CFG['extra_cameras'] else 10; cd.clip_end = 3000
    co.location = j['location']
    if 'target' in j:
        d = Vector(j['target']) - Vector(j['location']); co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    else:
        co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    bpy.context.view_layer.update()
    if mirror:
        M = np.array(co.matrix_world); co.matrix_world = Matrix((MW @ M @ MX).tolist()); cd.shift_x = -cd.shift_x
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']
    return co


def ray_fn(name, mirror=False):
    """pixel-centre ray of a registered view (cameras/*.json), optionally reflected through y=0"""
    j = cam_json(name); q = Quaternion(j['rotation_quat_wxyz']); f = j['lens_mm'] / j.get('sensor_width_mm', 36) * j['width']
    L = Vector(j['location']); W, H = j['width'], j['height']; sx, sy = j.get('shift_x', 0), j.get('shift_y', 0)

    def ray(x, y):
        d = (q @ Vector(((x + .5 - W * (.5 - sx)) / f, -(y + .5 - H / 2 - W * sy) / f, -1))).normalized()
        p = L.copy()
        if mirror: p.y, d.y = -p.y, -d.y
        return p, d
    return ray


# ------------------------------------------------------------------ ownership survey
class Stack:
    def __init__(self, liners=LIN):
        self.S = bpy.context.scene; bpy.context.view_layer.update(); self.DG = bpy.context.evaluated_depsgraph_get()
        self.liners = set(liners); self.names = sorted(o.name for o in bpy.data.objects if o.type == 'MESH')
        self.code = {n: i for i, n in enumerate(self.names)}
        self.mats = {}

    def mat(self, ob, idx):
        me = ob.evaluated_get(self.DG).data
        mi = me.polygons[idx].material_index; m = me.materials[mi] if mi < len(me.materials) else None
        return m.name if m else ''

    def cast(self, p, d):
        """(first obj, face, material, depth, xyz), (first non-liner obj, face, xyz) through the liner stack"""
        first = None; o0 = p.copy(); n_lin = 0
        for _ in range(60):
            ok, loc, no, idx, ob, _m = self.S.ray_cast(self.DG, p, d, distance=3000)
            if not ok:
                return first, None, n_lin
            rec = (ob.name, int(idx), self.mat(ob, idx), float((loc - o0).length), tuple(loc))
            if first is None: first = rec
            if ob.name not in self.liners:
                return first, rec, n_lin
            n_lin += 1; p = loc + d * 1e-4
        return first, ('?', -1, '', 0.0, (0, 0, 0)), n_lin


def survey_S(st, out):
    """every pixel of the frozen S crop through the liner stack, plus 2x2 sub-samples on owner boundaries"""
    x0, y0, x1, y1 = CFG['S']['crop']; W, H = x1 - x0, y1 - y0; ray = ray_fn('photo-side')
    names = st.names + ['?']; code = {n: i for i, n in enumerate(names)}
    first = np.full((H, W), -1, np.int16); fface = np.full((H, W), -1, np.int32); depth = np.full((H, W), np.nan, np.float32)
    xyz = np.full((H, W, 3), np.nan, np.float32); nxt = np.full((H, W), -1, np.int16); nface = np.full((H, W), -1, np.int32)
    nxyz = np.full((H, W, 3), np.nan, np.float32); nlin = np.zeros((H, W), np.int8); mats = {}; fmat = np.full((H, W), -1, np.int16)
    for v in range(H):
        for u in range(W):
            a, b, n = st.cast(*ray(x0 + u, y0 + v))
            nlin[v, u] = n
            if a:
                first[v, u] = code[a[0]]; fface[v, u] = a[1]; depth[v, u] = a[3]; xyz[v, u] = a[4]
                fmat[v, u] = mats.setdefault(a[2], len(mats))
            if b:
                nxt[v, u] = code[b[0]]; nface[v, u] = b[1]; nxyz[v, u] = b[4]
    # 4x boundary samples: pixels whose 8-neighbourhood owners differ
    pad = np.pad(first, 1, mode='edge'); bnd = np.zeros_like(first, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            bnd |= pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] != first
    lin_codes = [code[n] for n in st.liners if n in code]
    sub = np.full((H, W), np.nan, np.float32); sub_bg = np.full((H, W), np.nan, np.float32)
    jr = ray_fn('photo-side')
    for v, u in zip(*np.nonzero(bnd)):
        nl = nb = 0
        for oy in (-.25, .25):
            for ox in (-.25, .25):
                a, b, _ = st.cast(*jr(x0 + u + ox, y0 + v + oy))
                nl += bool(a and a[0] in st.liners); nb += a is None
        sub[v, u] = nl / 4; sub_bg[v, u] = nb / 4
    np.savez_compressed(out, first=first, face=fface, depth=depth, xyz=xyz, next=nxt, next_face=nface, next_xyz=nxyz,
                        n_liner=nlin, mat=fmat, boundary=bnd, sub_liner=sub, sub_bg=sub_bg, crop=np.array(CFG['S']['crop']))
    return names, mats


class MirrorCam(arch.Cam if bpy is not None else object):
    def __init__(self, view, mirror):
        super().__init__(view); self.mirror = mirror

    def ray(self, u, v):
        p, d = super().ray(u, v)
        if self.mirror: p = Vector((p.x, -p.y, p.z)); d = Vector((d.x, -d.y, d.z))
        return p, d


def survey_openings(st, out):
    """arch.py opening boxes (r<=14 mm about the rear wheel, both wheelhouse faces) per view and its mirror,
    extended down to the frame bottom; first-hit owner codes"""
    B = arch.opening_boxes(); res = {}
    for view, (cam, (u0, v0, u1, v1)) in B.items():
        for mir in (False, True):
            c = MirrorCam(view, mir); vb = c.h - 1
            a = np.full((vb - v0 + 1, u1 - u0 + 1), -1, np.int16); hy = np.full(a.shape, np.nan, np.float32)
            for v in range(v0, vb + 1):
                for u in range(u0, u1 + 1):
                    nm, loc = arch.Tracer.hit(st_tr, *c.ray(u + 0.5, v + 0.5))
                    a[v - v0, u - u0] = st.code[nm] if nm else -1
                    if nm: hy[v - v0, u - u0] = loc[1]
            k = f'{view}{"~m" if mir else ""}'
            res[k] = dict(box=[int(u0), int(v0), int(u1), int(v1)], frame_h=int(c.h), owners=a, hit_y=hy,
                          near=int(np.sign(c.M.translation.y) * (-1 if mir else 1)))
    np.savez_compressed(out, **{k: v['owners'] for k, v in res.items()}, **{k + '#y': v['hit_y'] for k, v in res.items()},
                        meta=json.dumps({k: dict(box=v['box'], frame_h=v['frame_h'], near=v['near']) for k, v in res.items()}))
    return list(res)


st_tr = None


def linear(v):
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4


def id_renders(outdir, tag, views, names):
    """AA-off first-hit object IDs (exact per pixel) for each view and its mirror (flipped back to the view's frame)"""
    S = bpy.context.scene; sh = S.display.shading
    keep = dict(light=sh.light, ct=sh.color_type, spec=sh.show_specular_highlight, bg=sh.background_type, bc=tuple(sh.background_color),
                aa=S.display.render_aa, vt=S.view_settings.view_transform, cm=S.render.image_settings.color_mode,
                col={o.name: tuple(o.color) for o in bpy.data.objects if o.type == 'MESH'})
    sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_specular_highlight = False; sh.background_type = 'VIEWPORT'
    sh.background_color = (0, 0, 0); S.display.render_aa = 'OFF'; S.view_settings.view_transform = 'Standard'
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.render.resolution_percentage = 100
    for i, n in enumerate(names):
        o = bpy.data.objects.get(n)
        if o: o.color = tuple(linear(v / 255) for v in [4 * (i % 60 + 1), 40 + 40 * (i // 60), 80]) + (1,)
    for v in views:
        for mir in (False, True):
            bcamera(v, mir); f = f'{outdir}/{tag}_{v}{"~m" if mir else ""}_aaoff.png'; S.render.filepath = f
            bpy.ops.render.render(write_still=True)
    sh.light = keep['light']; sh.color_type = keep['ct']; sh.show_specular_highlight = keep['spec']; sh.background_type = keep['bg']
    sh.background_color = keep['bc']; S.display.render_aa = keep['aa']; S.view_settings.view_transform = keep['vt']
    for n, c in keep['col'].items():
        bpy.data.objects[n].color = c


# ------------------------------------------------------------------ variants (in memory)
def s_last_row(st, cols=None):
    """S trailing liner last row over every column of the crop right of the tyre"""
    x0, y0, x1, y1 = CFG['S']['crop']; ray = ray_fn('photo-side'); last = {}
    for x in (cols or range(CFG['photo_line']['x0'], 2831)):
        lr = None
        for y in range(1340, 1471):
            a, _, _ = st.cast(*ray(x, y))
            if a and a[0] in LIN: lr = y
        last[x] = lr
    return last


def taper_state():
    o = bpy.data.objects['liner_R']; V0 = verts(o).copy(); poly = face_polylines(V0); moving = classify(V0, poly)
    w = bpy.data.objects['liner_wall_R']; W0 = verts(w).copy()
    join = []                                         # designed joints: wall vertices coincident with liner_R vertices
    for k, p in enumerate(W0):
        d = np.linalg.norm(V0 - p, axis=1); i = int(np.argmin(d))
        if d[i] < 1e-4: join.append((k, i))
    return dict(o=o, V0=V0, poly=poly, moving=moving, w=w, W0=W0, join=join)


def set_taper(T, dt_out, carry_wall=True, only=None, **kw):
    dts = station_dt(dt_out)
    if only is not None: dts = {ys: (v if ys in only else 0.0) for ys, v in dts.items()}
    V = apply_taper(T['V0'], T['poly'], T['moving'], dts, **kw); set_verts(T['o'], V)
    W = T['W0'].copy()
    if carry_wall:
        for k, i in T['join']: W[k] = V[i]
    set_verts(T['w'], W); bpy.context.view_layer.update()
    return V, W, dts


def search_dt(T, log):
    """smallest outboard truncation (.25 deg steps) with the S trailing last row <= target and no new background
    above the frozen photo line; geometry caps checked per step"""
    tgt = CFG['S']['target_last_row']; line = photo_line(); tried = []
    for dt in np.arange(0, 25.01, CFG['dt_step_deg']):
        V, W, dts = set_taper(T, float(dt)); st = Stack()
        last = s_last_row(st); lr = max(v for v in last.values() if v is not None)
        caps = geometry_caps(T['V0'], V)
        tried.append((round(float(dt), 2), lr, caps['dz_max'], caps['dx_max']))
        log('dt', tried[-1])
        if caps['dz_max'] > CFG['caps']['dz_max'] + 1e-9 or caps['dx_max'] > CFG['caps']['abs_dx_max'] + 1e-9:
            return None, tried
        if lr <= tgt:
            return float(dt), tried
    return None, tried


def geometry_caps(V0, V):
    d = V - V0; mv = np.abs(d).max(1) > 0
    zf = CFG['caps']['z_frozen_from']
    return dict(moved=int(mv.sum()), dz_max=float(d[:, 2].max(initial=0)), dz_min=float(d[:, 2].min(initial=0)),
                dx_max=float(np.abs(d[:, 0]).max(initial=0)), dy_max=float(np.abs(d[:, 1]).max(initial=0)),
                moved_at_or_above_zfrozen=int((mv & (V0[:, 2] >= zf - 1e-9)).sum()))


def photo_line():
    pl = CFG['photo_line']; return {pl['x0'] + i: r for i, r in enumerate(pl['rows'])}


def apply_variant(variant, log):
    """in-memory state for a variant; returns info"""
    info = dict(variant=variant)
    if variant in ('base', None):
        return info
    if variant == 'hidden':                            # diagnostic only: liners removed from view
        for n in LIN:
            bpy.data.objects[n].hide_viewport = True; bpy.data.objects[n].hide_render = True
        bpy.context.view_layer.update(); return info
    if variant == 'noliner':
        for n in LIN:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
        bpy.context.view_layer.update(); return info
    T = taper_state(); g, seed = solve_grade(T['poly']); GRADE.clear(); GRADE.update(g)
    info.update(grade=g, seed_deg=seed, moving=len(T['moving']), joints=len(T['join']))
    if variant in ('extend', 'wedge2'):
        V = apply_taper(T['V0'], T['poly'], T['moving'], {ys: 0 for ys in g}, extend=1.5 if variant == 'extend' else 2.0); set_verts(T['o'], V)
        W = T['W0'].copy()
        for k, i in T['join']: W[k] = V[i]
        set_verts(T['w'], W); bpy.context.view_layer.update(); info['caps'] = geometry_caps(T['V0'], V); return info
    dt = CFG.get('chosen_dt')
    if variant == 'search' or dt is None:
        dt, tried = search_dt(T, log); info['tried'] = tried
        if dt is None:
            info['stop'] = 'no truncation within caps reaches the S target'; return info
    info['dt_out'] = dt
    kw = {}
    if variant == 'slit': kw = dict(only={27.213})
    if variant == 'spike': kw = dict(spike=0.20)
    if variant == 'collapse': kw = dict(collapse=True)
    V, W, dts = set_taper(T, dt, carry_wall=(variant != 'nowall'), **kw)
    info['dts'] = dts; info['caps'] = geometry_caps(T['V0'], V)
    if variant == 'hole':                              # 1 mm opening in liner_R behind the tyre
        import bmesh
        o = bpy.data.objects['liner_R']; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        kill = []
        for f in bm.faces:
            c = f.calc_center_median(); t = math.degrees(math.atan2(c.z - AX[1], c.x - AX[0]))
            if 20 <= t <= 26 and 15.5 < abs(c.y) < 26.2 and c.y < 0 and c.x > AX[0]: kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update(); info['hole_faces'] = len(kill)
    if variant == 'glow':                              # P47 bad: light private liner finish
        for ax in 'FR':
            m = bpy.data.materials[welldepth.CFG['material'][ax]]; m.diffuse_color = (0.6, 0.6, 0.6, 1.0); m.metallic = 0.0
    if variant == 'seam':                              # P47 bad: walls back on plain Graphite
        for n in ('liner_wall_F', 'liner_wall_R'):
            o = bpy.data.objects[n]; nm = [x.material.name if x.material else '' for x in o.material_slots]
            if 'Graphite' not in nm: o.data.materials.append(bpy.data.materials['Graphite']); nm.append('Graphite')
            slot = nm.index('Graphite')
            o.data.polygons.foreach_set('material_index', np.full(len(o.data.polygons), slot, np.int32)); o.data.update()
    if variant == 'tyreblack':                         # P47 bad: tyres repainted
        C = welldepth.CFG['controls']['tyreblack']; m = welldepth.private('Rubber', 'Rubber control', C['factor']); m.metallic = C['metallic']
        for ax in 'FR':
            o = bpy.data.objects['tyre_' + ax]; n = len(o.data.polygons); o.data.materials.append(m)
            o.data.polygons.foreach_set('material_index', np.full(n, len(o.material_slots) - 1, np.int32)); o.data.update()
    if variant == 'remote':
        b = bpy.data.objects['body'].data; P = np.empty(len(b.vertices) * 3); b.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
        b.vertices[int(np.argmax(P[:, 2]))].co.z += 0.01; b.update()
    if variant == 'flange':
        o = bpy.data.objects['liner_R']; names = [s.material.name if s.material else '' for s in o.material_slots]
        g_ = names.index('Graphite')
        for fi in (3, 9, 803, 811): o.data.polygons[fi].material_index = g_
        o.data.update()
    bpy.context.view_layer.update()
    return info


# ------------------------------------------------------------------ signatures (geometry gates)
def mesh_sig(o):
    import bmesh
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    V = verts(o); n = len(me.polygons); nrm = np.empty(n * 3); me.polygons.foreach_get('normal', nrm)
    area = np.empty(n); me.polygons.foreach_get('area', area); mi = np.empty(n, np.int32); me.polygons.foreach_get('material_index', mi)
    mats = [m.name if m else '' for m in me.materials]
    r = dict(v=len(bm.verts), f=len(bm.faces), boundary=sum(e.is_boundary for e in bm.edges),
             nonmanifold=sum(not e.is_manifold for e in bm.edges), degenerate=int((area < 1e-8).sum()))
    loops = [list(p.vertices) for p in me.polygons]; bm.free()
    return r, V, nrm.reshape(-1, 3), area, np.array([mats[i] if i < len(mats) else '' for i in mi]), loops


def obj_hash(o):
    h = hashlib.sha256()
    if o.type == 'MESH':
        V = verts(o); h.update(V.tobytes())
        mi = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('material_index', mi); h.update(mi.tobytes())
        h.update(json.dumps([m.name if m else '' for m in o.data.materials]).encode())
        for uv in o.data.uv_layers:
            a = np.empty(len(o.data.loops) * 2); uv.data.foreach_get('uv', a); h.update(a.tobytes())
    h.update(np.array(o.matrix_world).tobytes()); h.update(str((o.hide_render, o.hide_viewport)).encode())
    return h.hexdigest()


def mat_hash(m):
    vals = [tuple(m.diffuse_color), m.metallic, m.roughness]
    if m.node_tree:
        for nd in m.node_tree.nodes:
            for i in nd.inputs:
                if hasattr(i, 'default_value'):
                    try: vals.append((nd.name, i.name, tuple(i.default_value)))
                    except TypeError: vals.append((nd.name, i.name, i.default_value))
            if getattr(nd, 'image', None): vals.append((nd.name, nd.image.name))
    return hashlib.sha256(repr(vals).encode()).hexdigest()


def signature(out):
    sig = dict(objects={o.name: obj_hash(o) for o in bpy.data.objects}, materials={m.name: mat_hash(m) for m in bpy.data.materials},
               images={i.name: hashlib.sha256(bytes(np.asarray(i.pixels[:], np.float32).tobytes())).hexdigest() if i.size[0] else '' for i in bpy.data.images})
    arrays = {}
    for n in LIN:
        o = bpy.data.objects.get(n)
        if o is None: sig[n] = None; continue
        r, V, N, A, M, loops = mesh_sig(o); sig[n] = r
        arrays.update({f'V_{n}': V, f'N_{n}': N, f'A_{n}': A, f'M_{n}': M.astype(str), f'L_{n}': np.array([len(l) for l in loops]),
                       f'I_{n}': np.concatenate([np.array(l) for l in loops])})
    try:
        sig['crossings'] = arch.crossings(bpy)
    except Exception as e:                          # noqa: BLE001  (a deleted liner has no zone)
        sig['crossings'] = repr(e)
    sig['pierced'] = cross_pairs()
    np.savez_compressed(out + '.npz', **arrays); Path(out).write_text(json.dumps(sig, indent=0))


def cross_pairs():
    """strictly crossing (moving object face, frozen object face) index pairs inside arch.crossings' box"""
    from mathutils.bvhtree import BVHTree
    lo, hi = np.array((24, -29, 5)), np.array((54, 29, 25)); T = {}
    for n in ('arch_lip_R', 'body', 'liner_R', 'liner_wall_R', 'shut_arch', 'tyre_R', 'tub'):
        o = bpy.data.objects.get(n)
        if o is None: continue
        V = verts(o); polys = [list(p.vertices) for p in o.data.polygons]
        sel = [i for i, p in enumerate(polys) if np.all((V[p[0]] >= lo) & (V[p[0]] <= hi))]
        T[n] = (BVHTree.FromPolygons(V.tolist(), [polys[i] for i in sel]), sel, V, polys)
    out = {}
    for a in ('liner_R', 'liner_wall_R'):
        for b in ('arch_lip_R', 'body', 'shut_arch', 'tyre_R', 'tub', 'liner_wall_R'):
            if a not in T or b not in T or a == b: continue
            A, B = T[a], T[b]
            out[f'{a}|{b}'] = sorted([A[1][i], B[1][j]] for i, j in A[0].overlap(B[0])
                                     if arch.strictly_crossing(A[2][A[3][A[1][i]]], B[2][B[3][B[1][j]]]))
    return out


# ------------------------------------------------------------------ commands (Blender)
def front_return(v, faces, sharp, cfg):
    """Follow the sill in |y|, retaining the wheel-facing and backing profiles in x,z."""
    rows = cfg['abs_y']
    if v.shape != (328, 3) or not np.array_equal(v[:164] * [1, -1, 1], v[164:]):
        raise ValueError('Expected the mirrored 41-station front liner')
    q = v.copy()
    faces = faces.copy()
    sharp = set(sharp)
    for start, sign in ((0, -1), (164, 1)):
        for i, y in enumerate(rows):
            q[start + 4 * i:start + 4 * i + 2, 1] = sign * y
        rings = [[start, start + 1]]
        for fraction, wheel, sill in cfg['return']:
            pair = v[start:start + 2] + fraction * (v[start + 4:start + 6] - v[start:start + 2])
            pair[:, 1] = (sign * wheel, sign * sill)
            ring = [len(q), len(q) + 1]
            q = np.vstack((q, pair))
            for k in (0, 1):
                a, b = rings[-1][k], start + 4 + k
                edge = tuple(sorted((a, b)))
                sharp.remove(edge)
                sharp.update(tuple(sorted((i, ring[k]))) for i in edge)
                split = np.flatnonzero((faces == a).any(1) & (faces == b).any(1))
                if len(split) != 2:
                    raise ValueError('Expected two incident faces on each liner edge')
                old = faces[split]
                faces[split] = np.where(old == a, ring[k], old)
                faces = np.vstack((faces, np.where(old == b, ring[k], old)))
            rings.append(ring)
        # The old diagonal must not bridge the new cross-sections.
        rings.append([start + 4, start + 5])
        outer = np.isin(faces, rings).all(1)
        band = []
        for (a, b), (c, d) in zip(rings, rings[1:]):
            band.extend([[a, b, d], [a, d, c]] if sign < 0 else [[a, c, d], [a, d, b]])
        faces[outer] = band
    return q, faces, sharp


def cmd_front(out):
    from mathutils.bvhtree import BVHTree
    dest = Path(out).resolve()
    cfg = CFG['front']
    if dest.suffix != '.blend' or dest.exists() or hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() != cfg['source']:
        raise ValueError('Use Step 220 and a new output file')
    obj = bpy.data.objects['liner_F']
    m = obj.data
    if m.has_custom_normals or m.uv_layers or not all(f.use_smooth for f in m.polygons):
        raise ValueError('Unexpected front liner finish')
    v = verts(obj)
    faces = np.array([list(f.vertices) for f in m.polygons], np.int32)
    sharp = {tuple(sorted(e.vertices)) for e in m.edges if e.use_edge_sharp}
    mat = [f.material_index for f in m.polygons]
    q, tris, sharp = front_return(v, faces, sharp, cfg)
    body = BVHTree.FromObject(bpy.data.objects['body'], bpy.context.evaluated_depsgraph_get())
    # The intermediate wheel-facing vertices lie in the open arch, not above sill metal.
    for i in np.flatnonzero((q[:, 0] > -41) & (q[:, 2] < 9.6) & (np.abs(q[:, 1]) > 20)):
        x, y, z = q[i].astype('f')
        side = 1 if y > 0 else -1
        hit = body.ray_cast((x, 34 * side, z), (0, -side, 0), 34)[0]
        if hit is None and i >= len(v) and i % 2 == 0:
            continue
        if hit is None or abs(y) - abs(hit.y) > .05:
            raise ValueError(f'Front liner outside the sill at vertex {i}')
    changed = np.flatnonzero((tris[:len(faces)] != faces).any(1))
    added = {mat[i] for i in changed}
    if len(added) != 1 or m.materials[next(iter(added))].name != 'Graphite well depth F':
        raise ValueError('The return must stay wholly on the dark inner liner')
    m.clear_geometry()
    m.from_pydata(q.tolist(), [], tris.tolist())
    m.update()
    m.polygons.foreach_set('material_index', np.array(mat + [added.pop()] * (len(tris) - len(faces)), np.int32))
    for f in m.polygons:
        f.use_smooth = True
    for e in m.edges:
        e.use_edge_sharp = tuple(sorted(e.vertices)) in sharp
    m.update()
    if m.validate() or {tuple(sorted(e.vertices)) for e in m.edges if e.use_edge_sharp} != sharp:
        raise ValueError('Invalid front liner topology or edge path')
    topo, actual, _, _, _, _ = mesh_sig(obj)
    if any(topo[k] for k in ('boundary', 'nonmanifold', 'degenerate')) or not np.array_equal(actual, q.astype('f')):
        raise ValueError('Invalid front liner shells')
    print('Front liner', topo, 'peak inset', np.max(np.abs(actual[:len(v)] - v)), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)


def leading_return(v, sections):
    if v.shape != (336, 3) or len(sections) != 6 or not np.array_equal(v[:164] * [1, -1, 1], v[164:328]):
        raise ValueError('Expected the Step 223 front liner')
    q = v.copy()
    for start, sign in ((0, -1), (164, 1)):
        for i, (x, depth, edge) in enumerate(sections, 35):
            if depth <= 0:
                raise ValueError('Inverted front liner section')
            j = start + 4 * i
            q[j:j + 4, 0] = (x, x - depth, x - depth, x)
            q[j:j + 2, 1] = sign * edge
    return q.astype(np.float32)


def cmd_leading(out):
    from mathutils.bvhtree import BVHTree
    dest = Path(out).resolve()
    cfg = CFG['leading']
    if dest.suffix != '.blend' or dest.exists() or hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() != cfg['source']:
        raise ValueError('Use Step 223 and a new output file')
    obj = bpy.data.objects['liner_F']
    m = obj.data
    if not obj.matrix_world.is_identity or m.has_custom_normals or m.uv_layers or len(m.polygons) != 664:
        raise ValueError('Unexpected front liner geometry or finish')
    v = verts(obj)
    q = leading_return(v, cfg['sections'])
    if not np.isfinite(q).all() or not np.array_equal(np.flatnonzero(np.any(v != q, axis=1)), np.r_[140:164, 304:328]):
        raise ValueError('Unexpected reach of leading return')
    faces = np.array([tuple(f.vertices) for f in m.polygons])

    def normals(points):
        a, b, c = points[faces].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    n = normals(q.astype(float))
    if np.any(np.einsum('ij,ij->i', normals(v), n) <= 0) or np.linalg.norm(n, axis=1).min() < .002:
        raise ValueError('Folded or collapsed front liner')
    set_verts(obj, q)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    liner = BVHTree.FromObject(obj, dg)
    for name in ('tyre_F', 'tub', 'arch_lip_F', 'spoiler_front', 'bumper_front_skin'):
        if liner.overlap(BVHTree.FromObject(bpy.data.objects[name], dg)):
            raise ValueError(f'Front liner crosses {name}')
    print('Leading return peak mm', np.linalg.norm(q - v, axis=1).max(), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)


def rear_return(v, cfg):
    from scipy.interpolate import PchipInterpolator
    # The split rail at |y| = 26.2 has a different vertex order on the two sides.
    inner = np.array([[331, 333, 336, 337, 340, 341, 344, 345],
                      [495, 496, 500, 501, 504, 505, 508, 509]])
    outer = np.array([[8, 12, 16], [172, 176, 180]])
    q = v.copy()
    for rail, key in ((inner, 'inner'), (outer, 'outer')):
        left, right = rail
        if not np.array_equal(v[left] * [1, -1, 1], v[right]):
            raise ValueError('Expected mirrored rear liner sections')
        height, reach = np.asarray(cfg[key]).T
        if key == 'outer':
            height[-1] = v[left[-1], 2]
        q[rail, 0] -= PchipInterpolator(height, reach)(v[left, 2])
    q[outer[:, -1], 1] += np.array([1, -1]) * cfg['inset']
    return q.astype(np.float32)


def cmd_rear_return(out):
    import os
    from mathutils.bvhtree import BVHTree
    dest = Path(out).resolve()
    cfg = CFG['rear_return']
    if dest.suffix != '.blend' or dest.exists() or hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() != cfg['source']:
        raise ValueError('Use Step 224 and a new output file')
    sys.path.insert(0, os.environ['ANTARES_BPYLIB'])
    obj = bpy.data.objects['liner_R']
    m = obj.data
    if not obj.matrix_world.is_identity or m.has_custom_normals or m.uv_layers or len(m.vertices) != 656:
        raise ValueError('Unexpected rear liner geometry or finish')
    v = verts(obj)
    q = rear_return(v, cfg)
    if not np.isfinite(q).all() or np.count_nonzero(np.any(q != v, axis=1)) != 22:
        raise ValueError('Unexpected reach of rear return')
    faces = np.array([tuple(t.vertices) for t in m.loop_triangles])
    moved = faces[np.any(q != v, axis=1)[faces].any(1)]

    def normals(points):
        a, b, c = points[moved].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    n = normals(q.astype(float))
    if np.any(np.einsum('ij,ij->i', normals(v), n) <= 0) or np.linalg.norm(n, axis=1).min() < .002:
        raise ValueError('Folded or collapsed rear return')
    set_verts(obj, q)
    bpy.context.view_layer.update()
    if not np.array_equal(faces, [tuple(t.vertices) for t in m.loop_triangles]):
        raise ValueError('Rear liner triangulation changed')
    liner = BVHTree.FromPolygons(q.tolist(), faces.tolist(), all_triangles=True)
    if any(not set(faces[i]).intersection(faces[j]) for i, j in liner.overlap(liner)):
        raise ValueError('Rear liner intersects itself')
    dg = bpy.context.evaluated_depsgraph_get()
    for name in ('tyre_R', 'tub', 'arch_lip_R', 'bumper_rear_skin'):
        if liner.overlap(BVHTree.FromObject(bpy.data.objects[name], dg)):
            raise ValueError(f'Rear liner crosses {name}')
    print('Rear return peak mm', np.linalg.norm(q - v, axis=1).max(), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)


def check_file(expect=None):
    fp = Path(bpy.data.filepath).resolve()
    assert '/3d_design/' not in str(fp) + '/', fp
    return str(fp), hashlib.sha256(fp.read_bytes()).hexdigest()


def cmd_prove(outdir, tag, variant=None):
    global st_tr
    Path(outdir).mkdir(parents=True, exist_ok=True); log = lambda *a: print('P66', *a, flush=True)
    fp, sha = check_file(); log('file', fp, sha)
    info = apply_variant(variant or 'base', log); info.update(file=fp, sha256=sha, tag=tag)
    if info.get('stop'):
        Path(f'{outdir}/{tag}_info.json').write_text(json.dumps(info, indent=1)); log('STOP', info['stop']); return
    st = Stack(); st_tr = arch.Tracer()
    names, mats = survey_S(st, f'{outdir}/{tag}_S.npz'); info['names'] = names; info['mats'] = mats
    info['openings'] = survey_openings(st, f'{outdir}/{tag}_open.npz')
    views = CFG['views'] + list(CFG['extra_cameras'])
    id_renders(outdir, tag, views, st.names); info['id_names'] = st.names; info['id_views'] = views
    signature(f'{outdir}/{tag}_sig.json')
    Path(f'{outdir}/{tag}_info.json').write_text(json.dumps(info, indent=1, default=str)); log('PROVE_DONE', tag)


def cmd_render(outdir, tag, variant=None):
    """saved look (welldepth.cmd_render: textures, IDs, face classes) + AA16 liner coverage + c09/underbody"""
    Path(outdir).mkdir(parents=True, exist_ok=True); log = lambda *a: print('P66', *a, flush=True)
    fp, sha = check_file(); log('file', fp, sha); info = apply_variant(variant or 'base', log)
    S = bpy.context.scene
    S.display.render_aa = '16'; S.render.dither_intensity = 0; S.render.resolution_percentage = 100
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    for v in list(CFG['extra_cameras']) + ['c09']:
        if v == 'c09':
            c = json.loads((REF / 'arch-cameras.json').read_text())['cameras']['c09']; P = c['projection']
            cd = bpy.data.cameras.new('le_c09'); co = bpy.data.objects.new('le_c09', cd); S.collection.objects.link(co)
            cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = P[0][0] * 18; cd.shift_x = P[0][2] / 2
            cd.shift_y = P[1][2] / 2 * c['wh'][1] / c['wh'][0]; cd.clip_start = 10; cd.clip_end = 3000
            for m in list(S.timeline_markers): S.timeline_markers.remove(m)
            co.matrix_world = Matrix(c['matrix']); S.camera = co; S.render.resolution_x, S.render.resolution_y = c['wh']
        else:
            bcamera(v)
        S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
    welldepth.cmd_render(outdir, tag, 'full')         # 8 P47 views: texture, _ids, _mask (destroys materials: last)
    S.display.render_aa = '16'; S.render.film_transparent = False; S.render.image_settings.color_mode = 'RGB'   # mask pass left AA off
    welldepth.cmd_coverage(outdir, tag, welldepth.VIEWS)
    Path(f'{outdir}/{tag}_rinfo.json').write_text(json.dumps(dict(info, file=fp, sha256=sha), indent=1, default=str))
    log('RENDER_DONE', tag)


def cmd_dlook(outdir, tag, variant=None):
    """catalogue-60 render look (D66's C08 baseline): Workbench texture, paint.sl studio, AA16, world background"""
    Path(outdir).mkdir(parents=True, exist_ok=True); log = lambda *a: print('P66', *a, flush=True)
    info = apply_variant(variant or 'base', log); S = bpy.context.scene
    S.render.engine = 'BLENDER_WORKBENCH'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.view_settings.view_transform = 'Standard'
    S.display.render_aa = '16'; sh = S.display.shading; sh.color_type = 'TEXTURE'; sh.light = 'STUDIO'; sh.studio_light = 'paint.sl'
    sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = True; sh.background_type = 'WORLD'
    for v in ('photo-side', 'photo-rear-left'):
        bcamera(v); S.render.filepath = f'{outdir}/{tag}_{v}_dlook.png'; bpy.ops.render.render(write_still=True)
    log('DLOOK_DONE', tag, json.dumps(dict(moving=info.get('moving'), dt=info.get('dt_out'))))


def cmd_tangent(outdir, tag, variant=None):
    """RULING6_P66b witness probe: full-stack pixel-centre rays from the exact render camera (original and mirrored)
    down the witness, step and inboard columns of every frozen tangency site, to the frame bottom"""
    Path(outdir).mkdir(parents=True, exist_ok=True); log = lambda *a: print('P66', *a, flush=True)
    info = apply_variant(variant or 'base', log); S = bpy.context.scene; bpy.context.view_layer.update()
    DG = bpy.context.evaluated_depsgraph_get(); out = {}; meta = []
    for k, s in enumerate(CFG['tangent_witnesses']['sites']):
        co = bcamera(s['view'], s['mirror']); bpy.context.view_layer.update(); W, H = S.render.resolution_x, S.render.resolution_y
        tr, br, bl, tl = [Vector(p) for p in co.data.view_frame(scene=S)]; M = co.matrix_world; o = M.translation.copy()
        near = int(np.sign(o.y)); cols = [s['x'] - s['step'], s['x'], s['x'] + s['step']]; y0 = s['rows'][0]
        hits = np.full((3, H - y0, 8), -1, np.int16); xyz = np.full((3, H - y0, 8, 3), np.nan, np.float32); dep = np.full((3, H - y0, 8), np.nan, np.float32)
        names = sorted(o2.name for o2 in bpy.data.objects if o2.type == 'MESH')
        for ci, x in enumerate(cols):
            for y in range(y0, H):
                p = tl + (tr - tl) * ((x + .5) / W) + (bl - tl) * ((y + .5) / H); d = (M.to_3x3() @ p).normalized(); q = o.copy()
                for n in range(8):
                    ok, loc, _no, _i, ob, _m = S.ray_cast(DG, q, d, distance=3000)
                    if not ok: break
                    hits[ci, y - y0, n] = names.index(ob.name); xyz[ci, y - y0, n] = tuple(loc); dep[ci, y - y0, n] = (loc - o).length; q = loc + d * 1e-3
        out[f's{k}_hits'], out[f's{k}_xyz'], out[f's{k}_depth'] = hits, xyz, dep
        meta.append(dict(s, cols=cols, y0=y0, H=H, W=W, near=near, cam=[round(v, 4) for v in o]))
        bpy.data.objects.remove(co, do_unlink=True)
    np.savez_compressed(f'{outdir}/{tag}_tangent.npz', meta=json.dumps(dict(sites=meta, names=names, variant=variant)), **out)
    log('TANGENT_DONE', tag)


def cmd_build(out, variant=None):
    log = lambda *a: print('P66', *a, flush=True); fp, sha = check_file(); log('file', fp, sha)
    info = apply_variant(variant or 'cand', log)
    if info.get('stop'):
        log('STOP', info['stop']); sys.exit(4)
    for o in bpy.data.objects:
        if o.name.startswith('le_'): bpy.data.objects.remove(o, do_unlink=True)
    log('INFO', json.dumps(info, default=str))
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); log('SAVED', out)



# ------------------------------------------------------------------ check (plain python)
def _rows():
    R = {}

    def row(k, v, ok):
        R[k] = dict(value=v, pass_=bool(ok)); print('ROW', k, 'PASS' if ok else 'FAIL', '|', json.dumps(v, default=str)[:400], flush=True)
    return R, row


def decode_ids(f):
    from PIL import Image
    ii = np.asarray(Image.open(f).convert('RGB')).astype(int); g = np.rint((ii[..., 1] - 40) / 40).astype(int)
    k = np.rint((ii[..., 0] + .5) / 4).astype(int) - 1 + 60 * g
    k[(np.abs(ii[..., 1] - (40 + 40 * g)) > 2) | (np.abs(ii[..., 2] - 80) > 2) | (ii[..., 0] < 2)] = -1
    return k


def largest(m):
    from scipy.ndimage import label
    lab, n = label(m, np.ones((3, 3))); c = np.bincount(lab.ravel()); c[0] = 0
    return int(c.max()) if n else 0


def check_prove(pdir, tag, base='base', mislabel=False, inject=False, control=None):
    """§1 coverage / ownership and §2 geometry rows of TAG against BASE from `prove` outputs"""
    from collections import Counter
    pdir = Path(pdir); R, row = _rows()
    bi, ti = (json.loads((pdir / f'{t}_info.json').read_text()) for t in (base, tag))
    N = bi['names']; L = [N.index(n) for n in LIN if n in N]

    def remap(a, src, dst):                            # tag indices -> base namespace (noliner deletes objects)
        if src == dst: return a
        lut = np.array([dst.index(n) for n in src] + [-1]); a = np.asarray(a); return np.where(a < 0, a, lut[np.clip(a, 0, len(src))])
    b = np.load(pdir / f'{base}_S.npz'); t0 = np.load(pdir / f'{tag}_S.npz')
    t = {k: (remap(t0[k], ti['names'], N) if k in ('first', 'next') else t0[k]) for k in t0.files}
    tid = lambda f: remap(decode_ids(f), ti['id_names'], bi['id_names'])
    x0, y0, x1, y1 = CFG['S']['crop']; line = photo_line()
    nm = lambda i: N[i] if i >= 0 else None
    # S ownership: survey labels agree with the exact first-hit ID render on every liner-labelled pixel
    idn = bi['id_names']; ids_b = decode_ids(pdir / f'{base}_photo-side_aaoff.png')[y0:y1, x0:x1]
    first = b['first'].copy()
    if mislabel: first[first == N.index('tyre_R')] = N.index('liner_R')
    lab_lin = np.isin(first, L); id_lin = np.isin(ids_b, [idn.index(n) for n in LIN])
    mis = lab_lin != id_lin; tie = mis & b['boundary'] & (b['sub_liner'] > 0) & (b['sub_liner'] < 1)
    row(f'{tag}: S ownership - every ray-labelled liner pixel is a liner in the exact ID render (and back; only mixed 4x-subsample edge ties excused)',
        dict(labelled=int(lab_lin.sum()), id_liner=int(id_lin.sum()), mismatch=int(mis.sum()), edge_ties=int(tie.sum())), not (mis & ~tie).any())
    # release rays
    rel = np.isin(b['first'], L) & ~np.isin(t['first'], L)
    ys, xs = np.nonzero(rel); tr = Counter((nm(b['first'][i]), nm(t['first'][i]), nm(b['next'][i])) for i in zip(ys, xs))
    perm = all(tf is None and bn is None for _, tf, bn in tr)
    row(f'{tag}: S release rays all rear-liner owned, next hit = background, released to background', {'n': int(rel.sum()), 'transitions': {str(k): v for k, v in tr.items()}}, perm)
    enc = [(int(x + x0), int(y + y0)) for y, x in zip(ys, xs) if (x + x0) not in line or (y + y0) <= line[x + x0]]
    row(f'{tag}: S released pixels all below the frozen photo foreground line (no encroachment into the return)', dict(n_above=len(enc), sample=enc[:8]), not enc)
    other = (b['first'] != t['first']) & ~rel; tro = Counter((nm(b['first'][i]), nm(t['first'][i])) for i in zip(*np.nonzero(other)))
    row(f'{tag}: S no other first-hit changes except liner face hand-over (liner -> liner)', {str(k): v for k, v in tro.items()},
        all(a in LIN and c in LIN for a, c in tro))
    # connected exterior: every released pixel's column below it (crop bottom) is background in TAG
    col_ok = all((t['first'][y:, x] == -1).all() for y, x in zip(ys, xs))
    row(f'{tag}: S released pixels open to the ground (all below to crop bottom background)', dict(n=int(rel.sum())), col_ok)
    # arch openings, both sides, to frame bottom
    bo, to = np.load(pdir / f'{base}_open.npz'), np.load(pdir / f'{tag}_open.npz'); meta = json.loads(str(bo['meta']))
    val = {}; ok = True
    for k, m in meta.items():
        a, c = bo[k], remap(to[k], ti['names'], N); ch = a != c; cy = to[k + '#y'] if k + '#y' in to.files else None
        newbg = ch & (c == -1); bad = []
        for v, u in zip(*np.nonzero(newbg)):
            if a[v, u] not in L or not (c[v:, u] == -1).all(): bad.append((int(u + m['box'][0]), int(v + m['box'][1])))
        expo = ch & (c != -1); kinds = Counter()
        for v, u in zip(*np.nonzero(expo)):
            on = nm(c[v, u]); far = cy is not None and np.sign(cy[v, u]) == -m['near']
            kinds[(nm(a[v, u]), on, 'far' if far else 'near')] += 1
        lost = {f'{x[0]}->{x[1]}/{x[2]}': n for x, n in kinds.items() if not (x[0] in LIN and (x[1] in LIN or (x[1] == 'tyre_R' and x[2] == 'near')))}
        val[k] = dict(new_bg=int(newbg.sum()), slit=len(bad), slit_bbox=[min(p[0] for p in bad), min(p[1] for p in bad), max(p[0] for p in bad), max(p[1] for p in bad)] if bad else None,
                      revealed={f'{x[0]}->{x[1]}/{x[2]}': n for x, n in kinds.items()}, forbidden=lost)
        ok &= not bad and not lost
    row(f'{tag}: arch openings r<=14 (c01/03/09/11, S, L, Q, both sides) to frame bottom - 0 daylight/slit, 0 lost backing, 0 far/tub exposure', val, ok)
    # exact first-hit ID renders: every view and its mirror
    val = {}; ok = ok2 = True; insp = {}; resid = {}
    for v in bi['id_views']:
        for mm in ('', '~m'):
            a = decode_ids(pdir / f'{base}_{v}{mm}_aaoff.png'); c = tid(pdir / f'{tag}_{v}{mm}_aaoff.png')
            if inject and v == 'photo-rear-left' and not mm:     # known visible 1-px slit: a liner pixel with liner below opened
                LR = idn.index('liner_R'); cand = np.argwhere((c == LR) & np.roll(c == LR, -1, 0) & np.roll(c == LR, 1, 0))
                yy, xx = cand[len(cand) // 2]; c = c.copy(); c[yy - 1:yy + 2, xx] = -1; c[yy + 3, xx] = LR
                print('INJECT', v, int(xx), int(yy - 1), int(yy + 1))
            ts0 = CFG['tangent_witnesses']['sites'][0]
            if control == 'block' and v == ts0['view'] and not mm:   # one foreground pixel in the clear descent; x+2s stays open (8-conn detour)
                c = c.copy(); c[ts0['rows'][1] + 3, ts0['x'] + ts0['step']] = idn.index('body')
            ch = a != c
            tr = Counter((idn[a[i]] if a[i] >= 0 else None, idn[c[i]] if c[i] >= 0 else None) for i in zip(*np.nonzero(ch)))
            open_ = ch & (c == -1); bad = [(int(x), int(y)) for y, x in zip(*np.nonzero(open_)) if a[y, x] < 0 or idn[a[y, x]] not in LIN or not (c[y:, x] == -1).all()]
            forb = {f'{p}->{q}': n for (p, q), n in tr.items() if q is not None and not (p in LIN and q in LIN) and not (p in LIN and q == 'tyre_R')
                    and not (n <= 3 and {p, q} <= set(LIN) | {'body'})}
            # D1 (disputed form): released pixel lies in the 8-connected exterior that reaches the frame bottom, and its column
            # below holds only background or the same-side tyre_R (convex tyre rear edge), never liner/body/tub/far wheel
            from scipy.ndimage import label as _lab
            lab, _ = _lab(c == -1, np.ones((3, 3))); ext = set(np.unique(lab[-1][lab[-1] > 0]).tolist()); TR = idn.index('tyre_R')
            bad2 = [(x, y) for x, y in bad if a[y, x] < 0 or idn[a[y, x]] not in LIN or lab[y, x] not in ext or not np.isin(c[y:, x], [-1, TR]).all()]
            rec = dict(changed=int(ch.sum()), transitions={f'{p}->{q}': n for (p, q), n in tr.items()}, slit=len(bad), forbidden=forb,
                       slit_px=bad[:12], d1_bad=len(bad2))
            if v in CFG['extra_cameras']:
                insp[v + mm] = rec; continue
            val[v + mm] = rec; ok &= not bad and not forb; ok2 &= not bad2 and not forb; resid[v + mm] = (bad, a, c)
    row(f'{tag}: [raw diagnostic, not binding] exact ID renders, {len(val) // 2} views x both sides - liner->background only with empty column to frame bottom', val, ok)
    R['inspect_d1_8conn'] = {k: dict(d1_bad=v['d1_bad']) for k, v in val.items()} | {'all_pass': ok2}
    tv, tok = tangent_classify(pdir, tag, base, resid, idn, control)
    row(f'{tag}: exact ID residuals (18 views) - every raw residual is one of the 32 frozen tyre-tangency witnesses (RULING6_P66b), each proved: '
        f'horizontal step to a column empty to frame bottom, one contiguous unchanged same-side tyre_R run, inboard tyre, no through-well ray, '
        f'no new backing gap; 0 unexplained, 0 forbidden', dict(tangent=tv, forbidden={k: v['forbidden'] for k, v in val.items() if v['forbidden']}),
        tok and all(not v['forbidden'] for v in val.values()))
    print('INSPECT', tag, json.dumps(insp)[:600]); R['inspect_id'] = insp
    return R


def tangent_classify(pdir, tag, base, resid, idn, control=None):
    """RULING6_P66b: classify each raw exact-ID residual separately against the frozen tangency witnesses"""
    TW = CFG['tangent_witnesses']; E = {}
    for s in TW['sites']:
        E.setdefault(s['view'] + ('~m' if s['mirror'] else ''), set()).update((s['x'], y) for y in range(s['rows'][0], s['rows'][1] + 1))
    got = {k: {(int(x), int(y)) for x, y in v[0]} for k, v in resid.items()}
    unexplained = {k: sorted(v - E.get(k, set()))[:12] for k, v in got.items() if v - E.get(k, set())}
    n_unexpl = sum(len(v - E.get(k, set())) for k, v in got.items())
    missing = {k: len(v - got.get(k, set())) for k, v in E.items() if v - got.get(k, set())}
    n_wit = sum(len(v & E.get(k, set())) for k, v in got.items())
    out = dict(raw_residuals=sum(len(v) for v in got.values()), witnesses=n_wit, expected=TW['count'], unexplained=n_unexpl,
               unexplained_px=unexplained, missing=missing, sites={})
    ok = n_unexpl == 0 and not missing and n_wit == TW['count']
    fb, ft = Path(pdir) / f'{base}_tangent.npz', Path(pdir) / f'{tag}_tangent.npz'
    if not (fb.exists() and ft.exists()):
        out['probe'] = 'missing'; return out, False
    B, T = np.load(fb), np.load(ft); mb, mt = json.loads(str(B['meta'])), json.loads(str(T['meta']))
    if not got or n_wit == 0:
        return out, False
    for k, s in enumerate(mt['sites']):
        key = s['view'] + ('~m' if s['mirror'] else ''); y0 = s['y0']; H = s['H']; st = s['step']; x = s['x']
        nmT, nmB = mt['names'], mb['names']
        hT = T[f's{k}_hits'].copy(); xT = T[f's{k}_xyz'].copy(); dT = T[f's{k}_depth']; hB = B[f's{k}_hits']; xB = B[f's{k}_xyz']
        if control == 'farside' and k == 0:                  # same ID 69 object, hit moved to the far wheel (y -> -y)
            r = s['tyre'][0] - y0 + 2; xT[1, r, 0, 1] = -xT[1, r, 0, 1]
        if control == 'block' and k == 0:                    # the same foreground pixel as the ID mutation in check_prove
            hT[2, s['rows'][1] + 3 - y0, 0] = nmT.index('body')
        nameT = lambda a: np.array([nmT[i] if i >= 0 else '' for i in a.ravel()]).reshape(a.shape)
        nameB = lambda a: np.array([nmB[i] if i >= 0 else '' for i in a.ravel()]).reshape(a.shape)
        fT, fB = nameT(hT[..., 0]), nameB(hB[..., 0])
        bad_ids, a_img, c_img = resid[key]
        idT = np.array([[idn[i] if i >= 0 else '' for i in c_img[y0:, xx]] for xx in s['cols']])
        idB = np.array([[idn[i] if i >= 0 else '' for i in a_img[y0:, xx]] for xx in s['cols']])
        ray_id = dict(tag=int((idT != fT).sum()), base=int((idB != fB).sum()))
        w0, w1 = s['rows'][0] - y0, s['rows'][1] - y0; t0, t1 = s['tyre'][0] - y0, s['tyre'][1] - y0
        col, inb, stp = 1, 0, 2
        released = all(fB[col, r] in LIN and hT[col, r, 0] < 0 for r in range(w0, w1 + 1))
        step_empty = bool((idT[stp, w0:] == '').all() and (hT[stp, w0:, 0] < 0).all())
        step_from = {f'{p}->': int(n) for p, n in zip(*np.unique(fB[stp, w0:][fB[stp, w0:] != ''], return_counts=True))}
        step_clean = all(p[:-2] in LIN for p in step_from)
        run = idT[col, w1 + 1:]; nz = np.nonzero(run != '')[0]
        contiguous = bool(len(nz) and (nz == np.arange(nz[0], nz[-1] + 1)).all() and nz[0] == 0)
        run_ok = contiguous and bool((run[nz] == TW['tyre']).all()) and (w1 + 1 + nz[0], w1 + 1 + nz[-1]) == (t0, t1) and bool((hT[col, t1 + 1:, 0] < 0).all())
        unchanged = bool((fB[col, t0:t1 + 1] == fT[col, t0:t1 + 1]).all() and np.allclose(xB[col, t0:t1 + 1, 0], xT[col, t0:t1 + 1, 0], atol=1e-4))
        ys = xT[col, t0:t1 + 1, 0, 1]; same = bool((np.sign(ys) == s['near']).all())
        inboard = bool((idT[inb, w0:w1 + 1] == TW['tyre']).all())
        ch = fB != fT; gap = [(int(s['cols'][c]), int(r + y0), fB[c, r], fT[c, r]) for c, r in zip(*np.nonzero(ch)) if not (fB[c, r] in LIN and fT[c, r] == '')]
        hity = xT[..., 0, 1]; through = int(((hT[..., 0] >= 0) & np.isfinite(hity) & (np.sign(hity) != s['near'])).sum())   # any first hit beyond the y=0 plane
        site_ok = released and step_empty and step_clean and run_ok and unchanged and same and inboard and not gap and through == 0 and ray_id['tag'] == 0 and ray_id['base'] == 0
        out['sites'][f'{key} x{x}'] = dict(rows=s['rows'], released=released, step_col=x + st, step_empty_to_bottom=step_empty, step_base=step_from,
                                         tyre_run=[int(w1 + 1 + nz[0] + y0), int(w1 + 1 + nz[-1] + y0)] if len(nz) else None, tyre_px=int(len(nz)),
                                         run_contiguous_tyre_only=run_ok, unchanged_from_base=unchanged, near=s['near'],
                                         tyre_hit_y=[round(float(ys.min()), 2), round(float(ys.max()), 2)], same_side=same,
                                         tyre_depth=[round(float(np.nanmin(dT[col, t0:t1 + 1, 0])), 2), round(float(np.nanmax(dT[col, t0:t1 + 1, 0])), 2)],
                                         inboard_tyre=inboard, new_backing_gap=gap[:6], through_well=through, ray_vs_id_mismatch=ray_id, pass_=site_ok)
        ok &= site_ok
    return out, bool(ok)


def check_geometry(pdir, tag, base='base'):
    R, row = _rows(); pdir = Path(pdir)
    bs, ts = (json.loads((pdir / f'{t}_sig.json').read_text()) for t in (base, tag))
    bz, tz = (np.load(pdir / f'{t}_sig.json.npz') for t in (base, tag))
    other = {k: v for k, v in bs['objects'].items() if k not in LIN and not k.startswith('le_')}
    diff = [k for k, v in other.items() if ts['objects'].get(k) != v]
    row(f'{tag}: hash lock - every object other than liner_R/liner_wall_R, all materials and images unchanged',
        dict(objects=diff, materials=[k for k in bs['materials'] if ts['materials'].get(k) != bs['materials'][k]],
             images=[k for k in bs['images'] if ts['images'].get(k) != bs['images'][k]]),
        not diff and bs['materials'] == ts['materials'] and bs['images'] == ts['images'])
    if ts.get('liner_R') is None:
        row(f'{tag}: liner present', None, False); return R
    for n in LIN:
        row(f'{tag}: {n} topology/material lock (same verts, faces, loops, face materials; 0 new open/nonmanifold edges, 0 collapsed faces)',
            dict(base=bs[n], trial=ts[n], mat_changed=int((bz[f'M_{n}'] != tz[f'M_{n}']).sum()) if bz[f'M_{n}'].shape == tz[f'M_{n}'].shape else 'shape'),
            bs[n] == ts[n] and bz[f'M_{n}'].shape == tz[f'M_{n}'].shape and (bz[f'M_{n}'] == tz[f'M_{n}']).all() and (bz[f'I_{n}'] == tz[f'I_{n}']).all())
        if bz[f'N_{n}'].shape == tz[f'N_{n}'].shape:
            dots = (bz[f'N_{n}'] * tz[f'N_{n}']).sum(1); mv = np.abs(bz[f'A_{n}'] - tz[f'A_{n}']) > 1e-12
            row(f'{tag}: {n} no inverted faces (normal dot base > 0 on every face)', dict(inverted=int((dots <= 0).sum()), changed_faces=int(mv.sum())), (dots > 0).all())
    V0, V = bz['V_liner_R'], tz['V_liner_R']; d = V - V0; mv = np.abs(d).max(1) > 1e-9
    z = CFG['zone']; c = CFG['caps']
    inbox = (V0[:, 0] >= z['x'][0]) & (np.abs(V0[:, 1]) >= z['abs_y'][0]) & (np.abs(V0[:, 1]) <= z['abs_y'][1]) & (V0[:, 2] >= z['z'][0]) & (V0[:, 2] <= z['z'][1])
    t0, r0 = polar(V0); t1, r1 = polar(V)
    caps = dict(moved=int(mv.sum()), outside_box=int((mv & ~inbox).sum()), dz_max=round(float(d[:, 2].max()), 4), dz_min=round(float(d[:, 2].min()), 4),
                dx_abs=round(float(np.abs(d[:, 0]).max()), 4), dy_abs=float(np.abs(d[:, 1]).max()),
                moved_from_z_ge_frozen=int((mv & (V0[:, 2] >= c['z_frozen_from'])).sum()), nearer_axle=round(float((r0 - r1)[mv].max(initial=0)), 5))
    row(f'{tag}: caps - box only, dz<=+{c["dz_max"]}, |dx|<={c["abs_dx_max"]}, dy=0, 0 motion from z{c["z_frozen_from"]}, no motion nearer the tyre',
        caps, caps['outside_box'] == 0 and caps['dz_max'] <= c['dz_max'] + 1e-9 and caps['dz_min'] >= -1e-9 and caps['dx_abs'] <= c['abs_dx_max'] + 1e-9
        and caps['dy_abs'] == 0 and caps['moved_from_z_ge_frozen'] == 0 and caps['nearer_axle'] <= 1e-6)
    # band thickness and turning per station
    poly = face_polylines(V0); mvg = classify(V0, poly); th = {}; turn = {}
    for ys in sorted(set(m[3] for m in mvg)):
        for sgn in (-1, 1):
            k = [m for m in mvg if m[3] == ys]; vv = lambda A, f: np.array(sorted([A[i, [0, 2]] for i, f_, p, y_, _ in k if f_ == f and np.sign(A[i, 1]) == sgn],
                                                                                   key=lambda q: math.atan2(q[1] - AX[1], q[0] - AX[0])))
            for A, key in ((V0, 'base'), (V, 'trial')):
                I_, O_ = vv(A, 'in'), vv(A, 'out')
                if not len(I_) or not len(O_): continue
                tt = min(seg_dist(o, I_)[0] if len(I_) > 1 else float(np.linalg.norm(o - I_[0])) for o in O_)
                th.setdefault(f'{ys}{"+" if sgn > 0 else "-"}', {})[key] = round(tt, 4)
                tu = 0.0
                for P in (I_, O_):
                    for a_, b_, c_ in zip(P[:-2], P[1:-1], P[2:]):
                        u1, u2 = b_ - a_, c_ - b_
                        if np.linalg.norm(u1) < 1e-9 or np.linalg.norm(u2) < 1e-9: tu = 180.0; continue
                        tu = max(tu, math.degrees(math.acos(np.clip(u1 @ u2 / np.linalg.norm(u1) / np.linalg.norm(u2), -1, 1))))
                turn.setdefault(f'{ys}{"+" if sgn > 0 else "-"}', {})[key] = round(tu, 3)
    row(f'{tag}: band thickness >= {c["band_min_mm"]} mm and >= local base minimum at every moved station end', th,
        all(v['trial'] >= c['band_min_mm'] and v['trial'] >= min(w['base'] for w in th.values()) - 1e-6 for v in th.values()))
    row(f'{tag}: smooth turn per station face <= base + {c["turn_extra_deg"]} deg', turn, all(v['trial'] <= v['base'] + c['turn_extra_deg'] for v in turn.values()))
    # designed joints liner_wall_R <-> liner_R and crossings
    W0, W = bz['V_liner_wall_R'], tz['V_liner_wall_R']
    jb = sum(np.linalg.norm(V0 - p, axis=1).min() < 1e-4 for p in W0); jt = sum(np.linalg.norm(V - p, axis=1).min() < 1e-4 for p in W)
    row(f'{tag}: designed joints - every liner_wall_R vertex still coincident with liner_R', dict(base=int(jb), trial=int(jt)), jt == jb)
    pb, pt = bs.get('pierced', {}), ts.get('pierced', {}); newp = {}
    for k in set(pb) | set(pt):
        a_ = {tuple(x) for x in pb.get(k, [])}; b_ = {tuple(x) for x in pt.get(k, [])}
        newp[k] = dict(base=len(a_), trial=len(b_), new_pairs=len(b_ - a_), new_frozen_faces=len({j for _, j in b_} - {j for _, j in a_}))
    row(f'{tag}: 0 new crossings - arch.crossings counts unchanged and 0 newly pierced faces on any other object', dict(arch=dict(base=bs['crossings'], trial=ts['crossings']), pairs=newp),
        bs['crossings'] == ts['crossings'] and all(v['new_frozen_faces'] == 0 for v in newp.values()))
    return R


def _img(f):
    from PIL import Image
    return np.asarray(Image.open(f).convert('RGB'))


def lum(a):
    a = np.asarray(a, np.float64)[..., :3]; return a[..., 0] * .2126 + a[..., 1] * .7152 + a[..., 2] * .0722


def resize(a, s, box=False):
    from PIL import Image
    a = np.asarray(a); im = Image.fromarray(a.astype(np.uint8) if a.ndim == 3 else a.astype(np.float32))
    m = Image.Resampling.BOX if box else Image.Resampling.LANCZOS
    return np.asarray(im.resize((round(a.shape[1] * s), round(a.shape[0] * s)), m))


def poly_mask(poly, shape, s=1.0):
    from PIL import Image, ImageDraw
    a = Image.new('1', (shape[1], shape[0])); ImageDraw.Draw(a).polygon([((x + .5) * s - .5, (y + .5) * s - .5) for x, y in poly], fill=1)
    return np.asarray(a, bool)


def photo_S(photos):
    from PIL import Image, ImageOps
    return np.asarray(ImageOps.exif_transpose(Image.open(Path(photos) / 'photo-side.png')).convert('RGB'))


def ground_mask(shape):
    g = CFG['ground']; m = poly_mask(CFG['c08_polygon'], shape); yy, xx = np.mgrid[:shape[0], :shape[1]]; line = photo_line()
    lim = np.full(shape[1], 10 ** 6); [lim.__setitem__(x, r + g['below_line']) for x, r in line.items()]
    ex = CFG['ground']['exclude_box']
    return m & (xx >= g['x_min']) & (yy >= lim[None, :]) & ~((xx >= ex[0]) & (xx <= ex[2]) & (yy >= ex[1]) & (yy <= ex[3]))


def fg_line(fg, x, y0=1340):
    """last foreground row of the run starting at y0 in column x (first background row - 1)"""
    col = fg[y0:, x]; z = np.flatnonzero(~col); return int(y0 + z[0] - 1) if len(z) else int(fg.shape[0] - 1)


def c08_tone(model_png, photos):
    """measure6.py C08 tone operator verbatim (lines 49-59): native and LANCZOS whole, baseline-relative difference"""
    from PIL import Image, ImageOps
    p = ImageOps.exif_transpose(Image.open(Path(photos) / 'photo-side.png')).convert('RGB'); m = Image.open(model_png).convert('RGB')
    assert p.size == m.size; s0 = CFG['whole_scale']['photo-side']; out = {}
    for whole in (False, True):
        ims = (p, m) if not whole else tuple(i.resize((round(i.width * s0), round(i.height * s0)), Image.Resampling.LANCZOS) for i in (p, m))
        s = ims[0].width / p.width; pm = poly_mask(CFG['c08_polygon'], (ims[0].height, ims[0].width), s)
        bm = poly_mask(CFG['c08_baseline'], (ims[0].height, ims[0].width), s); ph, mo = (lum(np.asarray(i, np.float32)) for i in ims)
        dif = (ph - np.median(ph[bm])) - (mo - np.median(mo[bm]))
        out['whole' if whole else 'native'] = dict(largest_abs_over15=largest(pm & (np.abs(dif) > 15)), median_abs_error=round(float(np.median(np.abs(dif[pm]))), 4),
                                                   mask_pixels=int(pm.sum()), model_baseline=round(float(np.median(mo[bm])), 4))
    mo = lum(np.asarray(m, np.float32)); ends = []
    for x in range(*CFG['S']['bumper_cols']):
        ys = np.flatnonzero(mo[1310:1440, x] < 100) + 1310
        if len(ys): ends.append(int(ys[-1]))
    out['bumper_median'] = float(np.median(ends)); return out


def check_premise(rdir, photos, ddef, tag='base'):
    R, row = _rows(); f = Path(rdir) / f'{tag}_photo-side_dlook.png'
    d = int(np.abs(_img(f).astype(int) - _img(Path(ddef) / 'photo-side.png').astype(int)).max()); t = c08_tone(f, photos); D = CFG['S']['d66']
    row(f'{tag}: D66 premise - catalogue look render = D photo-side (0 diff), C08 largest |dL|>15 {D["N"]}/{D["W"]}, model bumper median {D["bumper_median"]}',
        dict(max_rgb_diff_to_D=d, **t), d == 0 and t['native']['largest_abs_over15'] == D['N'] and t['whole']['largest_abs_over15'] == D['W']
        and t['bumper_median'] == D['bumper_median'])
    return R


def check_end(rdir, pdir, tag, photos, p47, ddef, base='base'):
    """§3 rows of TAG against BASE: rdir = `render` outputs, pdir = `prove` outputs (exact IDs), photos = owner photo dir,
    p47 = P47 work dir (frozen subset/eroded masks), ddef = D's def dir (D render + stations)"""
    from scipy.ndimage import binary_dilation, label
    rdir, pdir, p47, ddef = map(Path, (rdir, pdir, p47, ddef)); R, row = _rows(); M = {}
    pi = json.loads((pdir / f'{base}_info.json').read_text()); idn = pi['id_names']; LI = [idn.index(n) for n in LIN]
    ib, it = decode_ids(pdir / f'{base}_photo-side_aaoff.png'), decode_ids(pdir / f'{tag}_photo-side_aaoff.png')
    P = photo_S(photos); Lp = lum(P); Lb, Lt = lum(_img(rdir / f'{base}_photo-side.png')), lum(_img(rdir / f'{tag}_photo-side.png'))
    s = CFG['whole_scale']['photo-side']; line = photo_line(); xs = sorted(line)
    # trailing liner last row (dense, unskipped) and D's sampled columns
    def lastrow(ids, cols):
        out = {}
        for x in cols:
            yy = np.flatnonzero(np.isin(ids[1340:1471, x], LI)); out[x] = int(yy[-1] + 1340) if len(yy) else None
        return out
    cols = list(range(xs[0], 2831)); lb, lt = lastrow(ib, cols), lastrow(it, cols)
    D = json.loads((ddef / 'probes6.json').read_text())['liner_boundary']; dcols = sorted({r['x'] for rr in D.values() for r in rr})
    ld = lastrow(it, dcols); mb, mt = max(v for v in lb.values() if v), max(v for v in lt.values() if v)
    row(f'{tag}: S trailing liner last row <= {CFG["S"]["target_last_row"]} (dense x{cols[0]}-{cols[-1]} and D columns), recovery >= 37 px',
        dict(base=mb, trial=mt, recovery=mb - mt, D_cols_max=max([v for v in ld.values() if v] or [0])),
        mt <= CFG['S']['target_last_row'] and mb - mt >= 37 and max([v for v in ld.values() if v] or [0]) <= CFG['S']['target_last_row'])
    # tooth / sliver
    x0, y0, x1, y1 = CFG['S']['crop']; cb, ct = np.isin(ib[y0:y1, x0:x1], LI), np.isin(it[y0:y1, x0:x1], LI)
    nb, nt = label(cb, np.ones((3, 3)))[1], label(ct, np.ones((3, 3)))[1]
    prof = [lt[x] for x in cols if lt[x]]; tooth = max(prof[i] - np.median(prof[max(0, i - 3):i + 4]) for i in range(len(prof)))
    row(f'{tag}: no replacement tooth or disconnected sliver (liner components in S crop <= base; trailing profile spike <= 3 px)',
        dict(components_base=int(nb), components_trial=int(nt), max_spike=float(tooth)), nt <= nb and tooth <= 3)
    # silhouette error against the frozen photo foreground line
    fb, ft = ib >= 0, it >= 0; eb = {x: abs(fg_line(fb, x) - line[x]) for x in xs}; et = {x: abs(fg_line(ft, x) - line[x]) for x in xs}
    imp = [eb[x] - et[x] for x in xs]; run = best = 0
    for v in imp:
        run = run + 1 if v >= CFG['gain']['col_gain_native'] else 0; best = max(best, run)
    Wb, Wt = resize(fb.astype(np.float32), s), resize(ft.astype(np.float32), s)
    wl = {}
    from PIL import Image
    Pw = np.asarray(Image.fromarray(P).resize((round(P.shape[1] * s), round(P.shape[0] * s)), Image.Resampling.LANCZOS)); Lpw = lum(Pw)
    for xw in range(int((xs[0] + .5) * s), int((xs[-1] + .5) * s) + 1):
        c = Lpw[int(1340 * s):, xw]; ok = [i for i in range(len(c) - 2) if (c[i:i + 2] > 100).all()]
        pl = int(1340 * s) + ok[0] - 1 if ok else None
        mb_, mt_ = fg_line(Wb > .5, xw, int(1340 * s)), fg_line(Wt > .5, xw, int(1340 * s))
        if pl is not None: wl[xw] = dict(photo=pl, base=mb_, trial=mt_, gain=abs(mb_ - pl) - abs(mt_ - pl))
    wcols = [k for k, v in wl.items() if v['gain'] >= CFG['gain']['col_gain_whole']]
    worse = [x for x, v in zip(xs, imp) if v < 0]
    row(f'{tag}: silhouette error vs frozen photo line - >= {CFG["gain"]["cols_consecutive"]} consecutive native columns improve >= 20 px; >= 5 whole columns improve >= 8; none worse',
        dict(native_best_run=best, native_cols_ge20=int(sum(v >= 20 for v in imp)), native_worse=worse[:20], whole_cols_ge8=wcols, whole=wl),
        best >= CFG['gain']['cols_consecutive'] and len(wcols) >= CFG['gain']['whole_cols'] and not worse)
    # 8-connected >15 L directed gain inside verified ground, against local ground in each image
    G = ground_mask(Lp.shape); bgt = G & (it < 0); mg = float(np.median(Lt[bgt])) if bgt.any() else float(np.median(Lb[G & (ib < 0)]))
    pg = float(np.median(Lp[G])); pr = Lp - pg; rb, rt = Lb - mg, Lt - mg
    gm = G & (Lt - Lb > CFG['gain']['dl']) & (pr - rb > 0) & (np.abs(pr - rt) < np.abs(pr - rb)); nat = largest(gm)
    Gw = resize(G.astype(np.float32), s, box=True) > .999
    Lbw, Ltw = lum(resize(_img(rdir / f'{base}_photo-side.png'), s)), lum(resize(_img(rdir / f'{tag}_photo-side.png'), s))
    prw = Lpw - pg
    gw = Gw & (Ltw - Lbw > CFG['gain']['dl']) & (prw - (Lbw - mg) > 0) & (np.abs(prw - (Ltw - mg)) < np.abs(prw - (Lbw - mg))); wh = largest(gw)
    err = dict(base=float(np.median(np.abs(pr - rb)[G])), trial=float(np.median(np.abs(pr - rt)[G])))
    row(f'{tag}: directed 8-conn >15 L gain inside verified ground (local ground each image) >= {CFG["gain"]["min_native"]} native / {CFG["gain"]["min_whole"]} whole, local error falls',
        dict(native=nat, whole=wh, ground_px=int(G.sum()), ground_whole_px=int(Gw.sum()), photo_ground=round(pg, 2), model_ground=round(mg, 2), median_abs_err=err),
        nat >= CFG['gain']['min_native'] and wh >= CFG['gain']['min_whole'] and err['trial'] < err['base'])
    M['S'] = dict(last_base=lb, last_trial=lt, imp=dict(zip(xs, imp)))
    # P47 well rows (frozen subset IDs; removed area separate) and isolation over the 8 P47 views
    names = json.loads((pdir / f'{base}_info.json').read_text())['id_names']   # exact AA-off first-hit IDs (AA ID renders mix codes at edges)
    ids8 = lambda t, v: decode_ids(pdir / f'{t}_{v}_aaoff.png')
    sub = {a: np.load(p47 / f'subset_{a}.npy') for a in 'FR'}; er = {a: np.load(p47 / f'eroded_{a}.npy') for a in 'FR'}
    LIa = {'F': [names.index('liner_F'), names.index('liner_wall_F')], 'R': [names.index(n) for n in LIN]}
    kt = ids8(tag, 'photo-side'); sv = {}
    for a in 'FR':
        keep = sub[a] & np.isin(kt, LIa[a]); sv[a] = dict(base_all=round(float(np.median(Lb[sub[a]])), 2), trial_retained=round(float(np.median(Lt[keep])), 2),
                                                          removed=int((sub[a] & ~keep).sum()), eroded=round(float(np.median(Lt[er[a] & np.isin(kt, LIa[a])])), 2),
                                                          eroded_removed=int((er[a] & ~np.isin(kt, LIa[a])).sum()))
    row(f'{tag}: P47 retained medians 12.07 F / 15.93 R on frozen retained subset IDs, all eroded <= 22 (removed area reported)', sv,
        sv['F']['trial_retained'] == 12.07 and sv['R']['trial_retained'] == 15.93 and all(sv[a]['eroded'] <= 22 for a in 'FR'))
    chg, outside, tyre, graph, halo, front, ids_out, halo_rel = {}, {}, {}, {}, {}, {}, {}, {}
    for v in ('photo-side', 'photo-front', 'photo-rear-left', 'photo-rear-right', 'silver-front-left', 'green-side', 'wing_FL', 'quarter_L'):
        b0, c0 = _img(rdir / f'{base}_{v}.png').astype(int), _img(rdir / f'{tag}_{v}.png').astype(int); diff = np.abs(b0 - c0).max(-1) > 0
        kb, kc = ids8(base, v), ids8(tag, v)
        cv = _img(rdir / f'{base}_{v}_cov.png').max(-1); lm = cv > 0
        ct = _img(rdir / f'{tag}_{v}_cov.png').max(-1)
        relv = binary_dilation(cv > ct, iterations=2)          # released end: base coverage lost, + AA filter radius
        sup = binary_dilation(lm, iterations=1)
        chg[v] = int(diff.sum()); outside[v] = int((diff & ~sup).sum())
        ids_out[v] = int(((kb != kc) & ~sup).sum())
        tyre[v] = int((diff & np.isin(kb, [names.index('tyre_F'), names.index('tyre_R')]) & ~sup).sum())
        fm = np.asarray(__import__('PIL.Image', fromlist=['Image']).open(rdir / f'{tag}_{v}_mask.png').convert('RGBA')).astype(int)
        graph[v] = int(((fm[..., 3] > 127) & (fm[..., 1] > 200) & (fm[..., 0] < 50)).sum())
        edge = ((cv > 0) & (cv < cv.max())) | (sup & ~lm); halo[v] = int((edge & ~relv & (lum(c0) - lum(b0) > 2)).sum())
        halo_rel[v] = int((edge & relv & (lum(c0) - lum(b0) > 2)).sum())
        front[v] = int((diff & np.isin(kb, LIa['F'])).sum())
    row(f'{tag}: 0 changes (RGB and IDs) outside actual rear liner coverage +1 px AA, 0 front-well changes, 8 P47 views', dict(changed=chg, outside=outside, ids_outside=ids_out, front=front),
        all(outside[v] == 0 and ids_out[v] == 0 and front[v] == 0 for v in outside))
    row(f'{tag}: tyre-only pixels unchanged, 8 views', tyre, all(x == 0 for x in tyre.values()))
    row(f'{tag}: zero visible plain Graphite on liners, 8 views', graph, all(x == 0 for x in graph.values()))
    row(f'{tag}: no light halo (base coverage AA band brighter > 2 L away from the released end + 2 px), 8 views', dict(halo=halo, released_end_band=halo_rel),
        all(x == 0 for x in halo.values()))
    relS = binary_dilation(_img(rdir / f'{base}_photo-side_cov.png').max(-1) > _img(rdir / f'{tag}_photo-side_cov.png').max(-1), iterations=2)
    blob = lambda a, ex: largest(er[a] & np.isin(kt, LIa[a]) & ex & (Lt > np.median(Lt[er[a] & np.isin(kt, LIa[a])]) + 15))
    ring = {a: blob(a, ~relS) for a in 'FR'}; ring_end = {a: blob(a, relS) for a in 'FR'}
    row(f'{tag}: no new shiny ring (largest blob > median + 15 L in retained eroded liner, away from the released end AA band, < 12 px)',
        dict(ring=ring, released_end_aa_band=ring_end), all(x < 12 for x in ring.values()))
    # plate 08 (photo-rear-left w1 crop)
    cx0, cy0, cx1, cy1 = CFG['p47']['plate08_crop']; wx0, wy0, wx1, wy1 = CFG['p47']['wedge_crop_xy']
    pl = {}
    for t in (base, tag):
        k = ids8(t, 'photo-rear-left')[cy0:cy1, cx0:cx1]; L_ = lum(_img(rdir / f'{t}_photo-rear-left.png'))[cy0:cy1, cx0:cx1]
        lin = np.isin(k, LIa['R']); from scipy.ndimage import binary_erosion
        edge_ = [int(np.flatnonzero(lin[r])[0]) if lin[r].any() else -1 for r in range(60, 231)]
        pl[t] = dict(wedge=int(lin[wy0:wy1, wx0:wx1].sum()), wall_L=round(float(np.median(L_[binary_erosion(lin, iterations=2)])), 2), edge=edge_,
                     wedge_bg=int((k[wy0:wy1, wx0:wx1] < 0).sum()))
    xa, xb = decode_ids(pdir / f'{base}_photo-rear-left_aaoff.png'), decode_ids(pdir / f'{tag}_photo-rear-left_aaoff.png')
    if xb.shape == xa.shape and pl[tag]['wedge'] < pl[base]['wedge']:
        idn_ = json.loads((pdir / f'{base}_info.json').read_text())['id_names']; cb_ = xa[cy0:cy1, cx0:cx1]; ct_ = xb[cy0:cy1, cx0:cx1]
        newbg = int(((ct_ == -1) & (cb_ != -1)).sum()); repl = {}
        for q in ct_[(cb_ != ct_)]: repl[idn_[q] if q >= 0 else None] = repl.get(idn_[q] if q >= 0 else None, 0) + 1
    else:
        newbg, repl = None, {}
    p8 = dict(wedge=(pl[base]['wedge'], pl[tag]['wedge']), wall_L=(pl[base]['wall_L'], pl[tag]['wall_L']), new_background_exact=newbg, replaced_by=repl,
              edge_rows_changed=int(sum(a_ != b_ for a_, b_ in zip(pl[base]['edge'], pl[tag]['edge']))))
    row(f'{tag}: plate 08 - wedge not grown (smaller only with continuous near-tyre backing, 0 new background), 3.1 L wall, notch/foot edge rows 60-230 unchanged', p8,
        pl[tag]['wedge'] <= pl[base]['wedge'] and (pl[tag]['wedge'] == pl[base]['wedge'] or (newbg == 0 and set(repl) <= {'tyre_R', 'liner_wall_R', 'liner_R'}))
        and abs(pl[tag]['wall_L'] - pl[base]['wall_L']) <= 0.05 and p8['edge_rows_changed'] == 0)
    return R, M


if __name__ == '__main__' and bpy is not None and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'prove': cmd_prove(a[1], a[2], a[3] if len(a) > 3 else None)
    elif a[0] == 'render': cmd_render(a[1], a[2], a[3] if len(a) > 3 else None)
    elif a[0] == 'dlook': cmd_dlook(a[1], a[2], a[3] if len(a) > 3 else None)
    elif a[0] == 'tangent': cmd_tangent(a[1], a[2], a[3] if len(a) > 3 else None)
    elif a[0] == 'build': cmd_build(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'front': cmd_front(a[1])
    elif a[0] == 'leading': cmd_leading(a[1])
    elif a[0] == 'rear-return': cmd_rear_return(a[1])
    else: sys.exit(__doc__)
