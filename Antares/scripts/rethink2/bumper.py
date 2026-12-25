"""N2: rear-bumper top-rear shoulder (Amendment 8b). Base-agnostic, deterministic.

Moves the upper rear face of `bumper_rear_skin` forward at |y| 8-16 (fade to the base by |y| 6 and 18),
carries `strip_rear` rigidly per section, rolls the top-rear edge to R 1.6 and lets the body move inward
only where it is hidden inside the bumper footprint. Every other object is left untouched.

    python3 Antares/scripts/bumper.py all OUT BASE.blend      # build candidate + controls, measure, render, gates, sheets
    python3 Antares/scripts/bumper.py gates OUT               # fail-closed gate runner only (exit 1 on any FAIL/missing)

Blender-side steps run as  Blender -b BLEND -P bumper.py -- STEP OUT [args].
"""
import os, sys, json, hashlib, subprocess

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANT = os.path.dirname(HERE)
CAMS = os.path.join(ANT, 'agents', 'ref', 'cameras')
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
PHOTOS = os.environ.get('ANTARES_PHOTOS', os.path.join(os.path.dirname(os.path.dirname(ANT)), '3d_design-antares',
                                                         'Antares', 'agents', 'ref', 'photos'))
try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

BUMPER, STRIP, BODY = 'bumper_rear_skin', 'strip_rear', 'body'
C = dict(
    # Amendment 8b section 1: outline move (mm) per band, measured from the lamp top in the registered side camera
    target=dict(strip=1.15, mid=0.60, lower=0.30, tol=0.25),
    a_knots_z=[11.8, 13.2, 14.5, 15.2, 16.1, 18.6], a_knots=[0.0, 0.30, 0.60, 0.60, 1.15, 1.15],
    w_fade=[6.0, 8.0, 16.0, 18.0],
    roll_R=1.6, roll_tol=0.2, roll_on=False, seat_z=16.0, fix_iter=7, fix_target=0.18, roll_y=[-14.0, -12.0, -10.0, 10.0, 12.0, 14.0],
    # section 2: body
    body_box=dict(y=[7.0, 17.0], z=[12.5, 18.0], x_min=66.0), body_max=0.6, body_fade=2.0, body_wall=1.2,
    # section 3: gap
    gap_min=0.15, gap_open=0.10, gap_vis=0.05, gap_work=0.20, slab_min=0.60, vis_body=0.05,
    grid=dict(y=[-27.0, 27.0, 0.2], z=[10.8, 18.6, 0.1]),
    side_box=[2950, 950, 3350, 1450], lamp_rows=[1008, 1080],
    renders=dict(width=2000, frames=[1, 3, 4, 9], vis_frames=[1, 4]),
    blind=dict(margin_px=40, diff_thresh=6, gap_px=24),
)


def log(out, msg):
    print(msg, flush=True)
    with open(os.path.join(out, 'run.log'), 'a') as f:
        f.write(msg + '\n')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def ss(e0, e1, t):
    t = np.clip((np.asarray(t, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def w_y(y, f=None):
    a, b, c, e = f or C['w_fade']
    y = np.abs(y)
    return ss(a, b, y) * (1 - ss(c, e, y))


def a_z(z, add=0.0):
    k = np.array(C['a_knots']) + add * (np.array(C['a_knots']) > 0)
    return np.interp(z, C['a_knots_z'], k)


def bmax_yz(y, z):
    by, bz, f = C['body_box']['y'], C['body_box']['z'], C['body_fade']
    y = np.abs(y)
    return C['body_max'] * ss(by[0], by[0] + f, y) * (1 - ss(by[1] - f, by[1], y)) * ss(bz[0], bz[0] + f, z) * (1 - ss(bz[1] - f, bz[1], z))


def cam_json(name):
    return json.load(open(os.path.join(CAMS, name + '.json')))


def quat_m(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def projector(name):
    """pinhole of a registered camera (Blender HORIZONTAL fit with shift) -> image px"""
    d = cam_json(name)
    R, L, W_, H_ = quat_m(d['rotation_quat_wxyz']), np.array(d['location']), d['width'], d['height']
    f = d['lens_mm'] / d['sensor_width_mm'] * W_

    def proj(P):
        c = (np.atleast_2d(P) - L) @ R
        return np.c_[W_ / 2 + c[:, 0] / (-c[:, 2]) * f - d['shift_x'] * W_, H_ / 2 - c[:, 1] / (-c[:, 2]) * f + d['shift_y'] * W_]
    return proj


def topo(F):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1).astype(np.int64)
    _, c = np.unique(E[:, 0] * (int(F.max()) + 1) + E[:, 1], return_counts=True)
    return int((c == 1).sum()), int((c > 2).sum())


# ----------------------------------------------------------------------------------------------- Blender side
def b_arrays(o):
    me = o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    mw = np.array(o.matrix_world)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get('vertices', t)
    nv = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('normal', nv)
    return co, t.reshape(-1, 3), nv.reshape(-1, 3) @ mw[:3, :3].T


def b_set(o, co):
    mw = np.array(o.matrix_world)
    loc = (co - mw[:3, 3]) @ np.linalg.inv(mw[:3, :3]).T
    o.data.vertices.foreach_set('co', loc.ravel())
    o.data.update()


def b_tree(V, F, sel=None):
    from mathutils.bvhtree import BVHTree
    if sel is not None:
        F = F[sel]
    return BVHTree.FromPolygons(V.tolist(), F.tolist(), epsilon=0.0)


def body_sel(Vb, Fb):
    c = Vb[Fb].mean(1)
    return np.flatnonzero((c[:, 0] > 62) & (np.abs(c[:, 1]) < 30) & (c[:, 2] > 9) & (c[:, 2] < 21))


def column_grid(Vk, Fk, Vb, Fb):
    """per (y, z) column along -x: bumper rear face xr, front face xf, body face behind xb"""
    from mathutils import Vector
    g = C['grid']
    ys = np.round(np.arange(g['y'][0], g['y'][1] + 1e-9, g['y'][2]), 4)
    zs = np.round(np.arange(g['z'][0], g['z'][1] + 1e-9, g['z'][2]), 4)
    tk = b_tree(Vk, Fk)
    tb = b_tree(Vb, Fb, body_sel(Vb, Fb))
    xr, xf, xb = (np.full((len(ys), len(zs)), np.nan) for _ in range(3))
    d = Vector((-1, 0, 0))
    for i, y in enumerate(ys):
        for j, z in enumerate(zs):
            h = tk.ray_cast(Vector((82.0, y, z)), d, 40.0)
            if h[0] is None or h[0].x < 60:
                continue
            xr[i, j] = h[0].x
            h2 = tk.ray_cast(Vector((h[0].x - 1e-4, y, z)), d, 6.0)
            if h2[0] is None:
                continue
            xf[i, j] = h2[0].x
            h3 = tb.ray_cast(Vector((h2[0].x - 1e-4, y, z)), d, 6.0)
            if h3[0] is not None:
                xb[i, j] = h3[0].x
    return ys, zs, xr, xf, xb


def fill_z(a):
    """fill NaN along z by the nearest valid value in the same y column (0 if the column is empty)"""
    a = a.copy()
    for i in range(a.shape[0]):
        ok = np.flatnonzero(np.isfinite(a[i]))
        if not len(ok):
            a[i] = 0.0
            continue
        idx = np.arange(a.shape[1])
        near = ok[np.abs(idx[:, None] - ok[None, :]).argmin(1)]
        a[i] = a[i, near]
    return a


def gsmooth(a, sy, sz):
    def k1(s):
        r = max(int(3 * s), 1)
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / max(s, 1e-6)) ** 2)
        return k / k.sum()
    ky, kz = k1(sy), k1(sz)
    p = np.pad(a, ((len(ky) // 2,) * 2, (0, 0)), mode='edge')
    a = np.stack([np.convolve(p[:, j], ky, 'valid') for j in range(a.shape[1])], 1)
    p = np.pad(a, ((0, 0), (len(kz) // 2,) * 2), mode='edge')
    return np.stack([np.convolve(p[i], kz, 'valid') for i in range(a.shape[0])], 0)


def interp2(ys, zs, A, y, z):
    fy = np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.000001)
    fz = np.clip((z - zs[0]) / (zs[1] - zs[0]), 0, len(zs) - 1.000001)
    i, j = fy.astype(int), fz.astype(int)
    u, v = fy - i, fz - j
    return (A[i, j] * (1 - u) * (1 - v) + A[i + 1, j] * u * (1 - v) + A[i, j + 1] * (1 - u) * v + A[i + 1, j + 1] * u * v)


def fields(ys, zs, xr, xf, xb, variant, cut=None, bcap=None):
    Y, Z = np.meshgrid(ys, zs, indexing='ij')
    add = 0.5 if variant == 'ctl_fwd05' else 0.0
    if variant == 'ctl_y0':
        Wy = np.exp(-0.5 * (Y / 0.15) ** 2)          # a slice at y = 0 only
    else:
        Wy = w_y(Y)
    Ar = a_z(Z, add) * Wy
    if variant == 'ctl_uniform':                     # the whole bumper 1.0 mm forward, nothing else
        one = np.ones_like(Ar)
        return dict(Ar=one, F=one, B=0 * one, Ars=one[:, 0] * 0 + 1.0)
    Bm = bmax_yz(Y, Z)
    if bcap is not None:
        Bm = np.minimum(Bm, bcap)
    have = np.isfinite(xf)
    g = np.where(np.isfinite(xf - xb), xf - xb, 5.0)
    gw = C['gap_work']
    # rigid slab translation D (front and rear faces move together): limited by the hidden body move
    D = np.clip(np.minimum(Ar, Bm + g - gw), 0, None)
    D = np.where(have, D, Ar)
    D = gsmooth(fill_z(D), 2.0, 3.0)
    D = np.minimum(D, np.where(have, np.clip(Bm + g - gw, 0, None), D))
    # the strip seat (z >= 16.0) moves as one per section: plateau at the band minimum
    seat = Z >= C['seat_z']
    band = (zs >= C['seat_z']) & (zs <= 17.7)
    Ds = D[:, band].min(1)
    Ds = np.convolve(np.pad(Ds, 5, mode='edge'), np.ones(11) / 11, 'valid')
    D = np.where(seat, Ds[:, None], np.minimum(D, Ds[:, None] + (C['seat_z'] - Z) * 10.0))
    D = gsmooth(D, 1.0, 2.0)
    D = np.where(seat, Ds[:, None], D)
    D = np.minimum(D, np.where(have, np.clip(Bm + g - gw, 0, None), D))
    if cut is not None:
        D = np.clip(D - cut, 0, None)
        Ds = np.minimum(Ds, D[:, band].min(1))
        D = np.where(seat, Ds[:, None], D)
    Ds = np.minimum(Ds, D[:, band].min(1))
    D = np.where(seat, Ds[:, None], D)
    need = np.where(have, D - g + gw, 0.0)
    B = np.clip(gsmooth(np.clip(need, 0, None), 1.0, 1.0), 0, Bm)
    B = np.minimum(B, np.clip(need, 0, None))
    B = np.maximum(B, np.clip(np.minimum(need, Bm), 0, None))
    return dict(Ar=D, F=D, B=B, Ars=Ds)


def roll_bumper(V, N, w):
    """section-wise R roll of the top-rear edge: circle tangent to the rear face and through the front-top point;
    material outside the circle in the corner sector is projected onto it, blended by w(y)"""
    R = C['roll_R']
    V = V.copy()
    m0 = (V[:, 0] > 64) & (V[:, 2] > 14.5) & (w > 0)
    ybins = np.arange(-18.0, 18.0001, 0.2)
    par = []
    for yb in ybins:
        if w_y(yb) <= 0:
            par.append(None)
            continue
        s = m0 & (np.abs(V[:, 1] - yb) < 0.25)
        P, Nn = V[s], N[s]
        rear = P[(Nn[:, 0] > 0.6) & (P[:, 2] > 15.4) & (P[:, 2] < 16.4)]
        top = P[(Nn[:, 2] > 0.5)]
        if len(rear) < 4 or len(top) < 3:
            par.append(None)
            continue
        b, a = np.polyfit(rear[:, 2], rear[:, 0], 1)          # x = a + b z
        ztop = top[:, 2].max()
        front = top[top[:, 2] > ztop - 0.6]
        Ft = front[front[:, 0].argmin()][[0, 2]]
        dvec = np.array([b, 1.0]) / np.hypot(b, 1.0)
        nin = np.array([-1.0, b]) / np.hypot(b, 1.0)
        # centre c(tau) = (a + b tau, tau) + R nin ; |c - Ft| = R
        p0 = np.array([a, 0.0]) + R * nin
        q = p0 - Ft
        A2, B2, C2 = dvec @ dvec, 2 * (q @ dvec), q @ q - R * R
        disc = B2 * B2 - 4 * A2 * C2
        if disc < 0:
            par.append(None)
            continue
        s1 = (-B2 - np.sqrt(disc)) / (2 * A2)
        s2 = (-B2 + np.sqrt(disc)) / (2 * A2)
        cands = []
        for sv in (s1, s2):
            c = p0 + sv * dvec
            tp = c - R * nin
            if tp[1] < Ft[1]:
                cands.append((tp[1], c, tp))
        if not cands:
            par.append(None)
            continue
        _, c, tp = max(cands, key=lambda k: k[0])
        par.append(np.r_[c, tp, Ft])
    ok = np.array([p is not None for p in par])
    if not ok.any():
        return V, dict(sections=0)
    Pa = np.array([p if p is not None else np.full(6, np.nan) for p in par])
    for k in range(6):
        Pa[:, k] = np.interp(ybins, ybins[ok], Pa[ok, k])
    Ps = np.stack([np.convolve(np.pad(Pa[:, k], 3, mode='edge'), np.ones(7) / 7, 'valid') for k in range(6)], 1)
    idx = np.flatnonzero(m0)
    yy = V[idx, 1]
    cc = np.stack([np.interp(yy, ybins, Ps[:, k]) for k in range(6)], 1)
    c, tp, Ft = cc[:, 0:2], cc[:, 2:4], cc[:, 4:6]
    p = V[idx][:, [0, 2]]
    r = p - c
    dist = np.linalg.norm(r, axis=1)
    a_t = np.arctan2((tp - c)[:, 1], (tp - c)[:, 0])
    a_f = np.arctan2((Ft - c)[:, 1], (Ft - c)[:, 0])
    a_p = np.arctan2(r[:, 1], r[:, 0])
    insec = ((a_p - a_t) % (2 * np.pi)) <= ((a_f - a_t) % (2 * np.pi))
    mv = insec & (dist > R) & (p[:, 1] > tp[:, 1] - 1e-6)
    new = c + R * r / np.maximum(dist, 1e-9)[:, None]
    ww = w[idx]
    dp = np.where(mv[:, None], (new - p) * ww[:, None], 0.0)
    V[idx, 0] += dp[:, 0]
    V[idx, 2] += dp[:, 1]
    return V, dict(sections=int(ok.sum()), moved=int(mv.sum()), max_move=float(np.abs(dp).max()) if len(dp) else 0.0)


def cam_sees(s, cam, P, obj_name):
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    dg = bpy.context.evaluated_depsgraph_get()
    org = np.array(cam.matrix_world.translation)
    vis = np.zeros(len(P), bool)
    for k, p in enumerate(P):
        uv = world_to_camera_view(s, cam, Vector(p))
        if not (0 <= uv.x <= 1 and 0 <= uv.y <= 1 and uv.z > 0):
            continue
        dvec = p - org
        L = np.linalg.norm(dvec)
        h = s.ray_cast(dg, Vector(org), Vector(dvec / L), distance=L + 0.05)
        vis[k] = bool(h[0]) and h[4] is not None and h[4].name == obj_name and abs((h[1] - Vector(p)).length) < 0.03
    return vis


def b_build(out, variant):
    import bpy
    s = bpy.context.scene
    ob = {n: s.objects[n] for n in (BUMPER, STRIP, BODY)}
    for o in ob.values():
        assert not o.modifiers and o.data.users == 1, o.name
    Vk, Fk, Nk = b_arrays(ob[BUMPER])
    Vs, Fs, _ = b_arrays(ob[STRIP])
    Vb, Fb, _ = b_arrays(ob[BODY])
    rep = dict(variant=variant)
    if variant != 'base':
        ys, zs, xr, xf, xb = column_grid(Vk, Fk, Vb, Fb)
        bx = C['body_box']
        mb = (np.abs(Vb[:, 1]) > bx['y'][0]) & (np.abs(Vb[:, 1]) < bx['y'][1]) & (Vb[:, 2] > bx['z'][0]) & (Vb[:, 2] < bx['z'][1]) & (Vb[:, 0] > bx['x_min'])
        sel = body_sel(Vb, Fb)
        near = np.flatnonzero((Vk[:, 0] > 62) & (np.abs(Vk[:, 1]) < 27))
        from mathutils import Vector
        cut = np.zeros((len(ys), len(zs)))
        bcap = np.full_like(cut, 9.0)
        markers = {m.frame: m.camera for m in s.timeline_markers}
        fix = C['fix_iter'] if variant in ('cand', 'ctl_fwd05', 'ctl_nostrip') else 0
        for it in range(fix + 1):
            fd = fields(ys, zs, xr, xf, xb, variant, cut, bcap)
            y, z = Vk[:, 1], Vk[:, 2]
            Vk2 = Vk.copy()
            Vk2[:, 0] -= interp2(ys, zs, fd['F'], y, z)
            Vb2 = Vb.copy()
            Vb2[mb, 0] -= interp2(ys, zs, fd['B'], Vb[mb, 1], Vb[mb, 2])
            if it == fix:
                break
            tr = b_tree(Vb2, Fb, sel)
            cl = np.array([(h[3] if h[0] is not None else 8.0) for h in (tr.find_nearest(Vector(q), 2.0) for q in Vk2[near].tolist())])
            moved = np.abs(Vk2[near, 0] - Vk[near, 0]) > 1e-6
            dfc = np.where(moved, np.clip(C['fix_target'] - cl, 0, None), 0.0)
            rep.setdefault('fix', []).append(dict(it=it, n=int((dfc > 0).sum()), worst=float(cl[moved].min()) if moved.any() else None))
            # body vertices moved > vis_body that a render camera (1, 4) sees: cap the hidden-body move there
            b_set(ob[BUMPER], Vk2)
            b_set(ob[BODY], Vb2)
            bpy.context.view_layer.update()
            big = np.flatnonzero(np.abs(Vb2[:, 0] - Vb[:, 0]) > C['vis_body'] * 0.8)
            seen = np.zeros(len(big), bool)
            for f in C['renders']['vis_frames']:
                seen |= cam_sees(s, markers[f], Vb2[big], BODY)
            b_set(ob[BUMPER], Vk)
            b_set(ob[BODY], Vb)
            rep['fix'][-1]['body_seen'] = int(seen.sum())
            if seen.any():
                jy = np.clip(np.round((Vb[big[seen], 1] - ys[0]) / (ys[1] - ys[0])).astype(int), 0, len(ys) - 1)
                jz = np.clip(np.round((Vb[big[seen], 2] - zs[0]) / (zs[1] - zs[0])).astype(int), 0, len(zs) - 1)
                hit = np.zeros(cut.shape, bool)
                hit[jy, jz] = True
                from numpy.lib.stride_tricks import sliding_window_view as swv
                hit = swv(np.pad(hit, ((5, 5), (5, 5))), (11, 11)).any((2, 3))
                bcap = np.where(hit, 0.03, bcap)
            if not (dfc > 0).any() and not seen.any():
                break
            iy = np.clip(np.round((Vk[near, 1] - ys[0]) / (ys[1] - ys[0])).astype(int), 0, len(ys) - 1)
            iz = np.clip(np.round((Vk[near, 2] - zs[0]) / (zs[1] - zs[0])).astype(int), 0, len(zs) - 1)
            dg = np.zeros_like(cut)
            np.maximum.at(dg, (iy, iz), dfc * 1.6)
            from numpy.lib.stride_tricks import sliding_window_view as swv
            dg = swv(np.pad(dg, ((3, 3), (3, 3)), mode='edge'), (7, 7)).max((2, 3))
            cut = cut + dg
        rep['cut_max'] = float(cut.max())
        if C['roll_on'] and variant in ('cand', 'ctl_fwd05', 'ctl_nostrip'):
            Vk2, rr = roll_bumper(Vk2, Nk, w_y(Vk[:, 1]))
            rep['roll'] = rr
        Vs2 = Vs.copy()
        if variant != 'ctl_nostrip':
            Vs2[:, 0] -= np.interp(Vs[:, 1], ys, fd['Ars'])
        b_set(ob[BUMPER], Vk2)
        b_set(ob[STRIP], Vs2)
        if np.abs(Vb2 - Vb).max() > 0:
            b_set(ob[BODY], Vb2)
        rep.update(bumper_max=float(np.abs(Vk2 - Vk).max()), strip_max=float(np.abs(Vs2 - Vs).max()),
                   body_max=float(np.abs(Vb2 - Vb).max()), body_moved=int((np.abs(Vb2 - Vb).max(1) > 0).sum()))
        np.savez_compressed(os.path.join(out, 'work', f'grid_{variant}.npz'), ys=ys, zs=zs, xr=xr, xf=xf, xb=xb, **{k: v for k, v in fd.items()})
    dst = os.path.join(out, f'{variant}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True, compress=False)
    rep['blend'], rep['sha'] = dst, sha256(dst)
    json.dump(rep, open(os.path.join(out, 'work', f'build_{variant}.json'), 'w'), indent=1)
    log(out, 'build ' + json.dumps(rep))


def b_export(out, tag):
    """vertex arrays of every mesh object (for hash identity), plus tris of the three edited objects"""
    import bpy
    s = bpy.context.scene
    arr, hs = {}, {}
    for o in s.objects:
        if o.type != 'MESH':
            continue
        co, t, n = b_arrays(o)
        hs[o.name] = hashlib.sha256(np.ascontiguousarray(co).tobytes()).hexdigest()
        if o.name in (BUMPER, STRIP, BODY):
            arr['v_' + o.name], arr['t_' + o.name], arr['n_' + o.name] = co, t, n
    np.savez(os.path.join(out, 'work', f'arr_{tag}.npz'), **arr)
    json.dump(hs, open(os.path.join(out, 'work', f'hash_{tag}.json'), 'w'), indent=1)
    log(out, f'export {tag}: {len(hs)} meshes')


def _cam_obj(s, name):
    import bpy
    d = cam_json(name)
    cd = bpy.data.cameras.new('reg_' + name)
    co = bpy.data.objects.new('reg_' + name, cd)
    s.collection.objects.link(co)
    co.location = d['location']
    co.rotation_mode = 'QUATERNION'
    co.rotation_quaternion = d['rotation_quat_wxyz']
    cd.lens, cd.sensor_width, cd.sensor_fit = d['lens_mm'], d['sensor_width_mm'], 'HORIZONTAL'
    cd.shift_x, cd.shift_y, cd.clip_start, cd.clip_end = d['shift_x'], d['shift_y'], 1, 5000
    return co, d


def b_side(out, tag):
    """registered photo-side alpha mask (full photo pixel grid, side box only) and paint crops for the pairs"""
    import bpy
    s = bpy.context.scene
    for m in list(s.timeline_markers):
        s.timeline_markers.remove(m)
    d = os.path.join(out, 'render', tag)
    os.makedirs(d, exist_ok=True)
    for cam, box, alpha in (('photo-side', C['side_box'], True), ('photo-side', [3058, 1079, 3358, 1339], False),
                            ('silver-rear-left', None, False)):
        co, cj = _cam_obj(s, cam)
        s.camera = co
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = cj['width'], cj['height'], 100
        if box is None:
            box = rear_box(cam, out)
        s.render.use_border, s.render.use_crop_to_border = True, not alpha
        s.render.border_min_x, s.render.border_max_x = box[0] / cj['width'], box[2] / cj['width']
        s.render.border_min_y, s.render.border_max_y = 1 - box[3] / cj['height'], 1 - box[1] / cj['height']
        s.render.film_transparent = alpha
        sh = s.display.shading
        sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
        s.render.filepath = os.path.join(d, ('mask_side.png' if alpha else f'pair_{cam}.png'))
        bpy.ops.render.render(write_still=True)
    s.render.film_transparent = False
    s.render.use_border = False
    log(out, f'side {tag}')


def rear_box(cam, out):
    """fixed crop around the rear bumper corner in a registered camera (from the base bumper geometry)"""
    a = np.load(os.path.join(out, 'work', 'arr_base.npz'))
    V = a['v_' + BUMPER]
    V = V[(V[:, 0] > 60)]
    p = projector(cam)(V)
    cj = cam_json(cam)
    x0, y0 = np.clip(p.min(0) - 60, 0, None)
    x1, y1 = p.max(0) + 60
    return [int(x0), int(y0), int(min(x1, cj['width'])), int(min(y1, cj['height']))]


def b_render(out, tag):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    s = bpy.context.scene
    R = C['renders']
    d = os.path.join(out, 'render', tag)
    os.makedirs(d, exist_ok=True)
    W0, H0 = s.render.resolution_x, s.render.resolution_y
    sh = s.display.shading
    markers = {m.frame: m.camera for m in s.timeline_markers}
    a = np.load(os.path.join(out, 'work', 'arr_base.npz'))
    Vc = a['v_' + BUMPER]
    Vc = Vc[(Vc[:, 0] > 62) & (Vc[:, 2] > 11)][::10]
    for mode in ('paint', 'zebra'):
        if mode == 'zebra':
            sh.light, sh.studio_light, sh.color_type = 'MATCAP', 'check_reflection_horizontal.exr', 'SINGLE'
            sh.single_color, sh.show_cavity, sh.show_object_outline = (0.8, 0.8, 0.8), False, False
        else:
            sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
        for f in R['frames']:
            s.frame_set(f)
            cam = markers[f]
            s.camera = cam
            s.render.use_border = False
            s.render.resolution_x, s.render.resolution_y = R['width'], int(round(R['width'] * H0 / W0))
            s.render.resolution_percentage = 100
            s.render.filepath = os.path.join(d, f'{mode}_{f:02d}.png')
            bpy.ops.render.render(write_still=True)
            uv = np.array([world_to_camera_view(s, cam, Vector(p))[:2] for p in Vc.tolist()])
            x0, x1 = max(uv[:, 0].min() - 0.03, 0), min(uv[:, 0].max() + 0.03, 1)
            y0, y1 = max(uv[:, 1].min() - 0.03, 0), min(uv[:, 1].max() + 0.03, 1)
            k = min(R['width'] / ((x1 - x0) * W0), 8.0)
            s.render.resolution_x, s.render.resolution_y = int(round(W0 * k)), int(round(H0 * k))
            s.render.use_border, s.render.use_crop_to_border = True, True
            s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = x0, x1, y0, y1
            s.render.filepath = os.path.join(d, f'{mode}_{f:02d}_close.png')
            bpy.ops.render.render(write_still=True)
            s.render.use_border = False
    s.render.resolution_x, s.render.resolution_y = W0, H0
    log(out, f'render {tag} -> {d}')


def b_measure(out, tag):
    """geometry measures of a built variant vs the base arrays: clearance, crossings, wall, visibility, sections"""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    s = bpy.context.scene
    base = np.load(os.path.join(out, 'work', 'arr_base.npz'))
    ob = {n: s.objects[n] for n in (BUMPER, STRIP, BODY)}
    cur = {n: b_arrays(o) for n, o in ob.items()}
    Vk0, Fk = base['v_' + BUMPER], base['t_' + BUMPER]
    Vs0, Fs = base['v_' + STRIP], base['t_' + STRIP]
    Vb0, Fb = base['v_' + BODY], base['t_' + BODY]
    Vk, Vs, Vb = cur[BUMPER][0], cur[STRIP][0], cur[BODY][0]
    sel = body_sel(Vb0, Fb)
    rep = dict(tag=tag)
    # clearance bumper -> body (base and cand, same vertices)
    tb0, tb1 = b_tree(Vb0, Fb, sel), b_tree(Vb, Fb, sel)
    near = np.flatnonzero((Vk0[:, 0] > 62) & (np.abs(Vk0[:, 1]) < 27))

    def clear(tree, V):
        r = [tree.find_nearest(Vector(p), 8.0) for p in V[near].tolist()]
        return np.array([h[3] if h[0] is not None else 8.0 for h in r])
    c0, c1 = clear(tb0, Vk0), clear(tb1, Vk)
    np.savez(os.path.join(out, 'work', f'clear_{tag}.npz'), idx=near, c0=c0, c1=c1)
    # crossings: triangle overlap pairs, new = cand - base
    def pairs(Va, Fa, Vb_, Fb_, sb=None):
        return set((int(i), int(j)) for i, j in b_tree(Va, Fa).overlap(b_tree(Vb_, Fb_, sb)))
    rep['cross'] = {}
    for nm, (A0, A1, FA), (B0, B1, FB, sb) in (
            ('bumper-body', (Vk0, Vk, Fk), (Vb0, Vb, Fb, sel)),
            ('strip-body', (Vs0, Vs, Fs), (Vb0, Vb, Fb, sel)),
            ('strip-bumper', (Vs0, Vs, Fs), (Vk0, Vk, Fk, None))):
        p0, p1 = pairs(A0, FA, B0, FB, sb), pairs(A1, FA, B1, FB, sb)
        rep['cross'][nm] = dict(base=len(p0), cand=len(p1), new=len(p1 - p0))
    # other objects near the rear vs the moved three
    others = [o for o in s.objects if o.type == 'MESH' and o.name not in ob and o.visible_get()]
    newo = {}
    trees = [(b_tree(Vk0, Fk), b_tree(Vk, Fk)), (b_tree(Vs0, Fs), b_tree(Vs, Fs)), (tb0, tb1)]
    for o in others:
        vo, fo, _ = b_arrays(o)
        if vo[:, 0].max() < 60:
            continue
        to = b_tree(vo, fo)
        n_new = 0
        for t0_, t1_ in trees:
            n_new += len(set(t1_.overlap(to)) - set(t0_.overlap(to)))
        if n_new:
            newo[o.name] = n_new
    rep['cross_other_new'] = newo
    # topology
    rep['topo'] = {n: topo(cur[n][1]) for n in ob}
    rep['topo_base'] = {n: topo(base['t_' + n]) for n in ob}
    # body: moved vertices, footprint, wall
    db = np.abs(Vb - Vb0).max(1)
    mv = np.flatnonzero(db > 0)
    bx = C['body_box']
    inbox = (np.abs(Vb0[:, 1]) >= bx['y'][0]) & (np.abs(Vb0[:, 1]) <= bx['y'][1]) & (Vb0[:, 2] >= bx['z'][0]) & (Vb0[:, 2] <= bx['z'][1])
    rep['body'] = dict(moved=int(len(mv)), max=float(db.max()), outside_box=int((~inbox[mv]).sum()) if len(mv) else 0)
    Nb0 = base['n_' + BODY]
    wv = mv[(Nb0[mv, 0] > 0.3)] if len(mv) else mv
    tf0, tf1 = b_tree(Vb0, Fb, sel), tb1

    def wall(tree, V, i):
        o = Vector(V[i] - Nb0[i] * 0.005)
        h = tree.ray_cast(o, Vector(-Nb0[i]), 6.0)
        return h[3] + 0.005 if h[0] is not None else np.nan
    w0 = np.array([wall(tf0, Vb0, i) for i in wv])
    w1 = np.array([wall(tf1, Vb, i) for i in wv])
    rep['wall'] = dict(n=int(len(wv)), base_min=float(np.nanmin(w0)) if len(wv) else None,
                       cand_min=float(np.nanmin(w1)) if len(wv) else None,
                       worst_vs_req=float(np.nanmin(w1 - np.minimum(C['body_wall'], w0))) if len(wv) else None)
    # visibility at cams 1 and 4 of moved body vertices (>0.05) and of the bumper gap edge
    markers = {m.frame: m.camera for m in s.timeline_markers}
    dg = bpy.context.evaluated_depsgraph_get()
    from bpy_extras.object_utils import world_to_camera_view

    def visible(cam, P, obj_name):
        org = np.array(cam.matrix_world.translation)
        vis = np.zeros(len(P), bool)
        for k, p in enumerate(P):
            uv = world_to_camera_view(s, cam, Vector(p))
            if not (0 <= uv.x <= 1 and 0 <= uv.y <= 1 and uv.z > 0):
                continue
            dvec = p - org
            L = np.linalg.norm(dvec)
            h = s.ray_cast(dg, Vector(org), Vector(dvec / L), distance=L + 0.05)
            vis[k] = bool(h[0]) and h[4] is not None and h[4].name == obj_name and abs((h[1] - Vector(p)).length) < 0.03
        return vis
    big = np.flatnonzero(db > C['vis_body'])
    rep['vis'] = {}
    gapedge = np.flatnonzero(c0 < 1.0)
    for f in C['renders']['vis_frames']:
        cam = markers[f]
        vb = visible(cam, Vb[big], BODY) if len(big) else np.zeros(0, bool)
        ge = near[gapedge]
        vk = visible(cam, Vk[ge], BUMPER)
        dgap = (c1[gapedge] - c0[gapedge])[vk]
        rep['vis'][str(f)] = dict(body_moved_gt005=int(len(big)), body_visible=int(vb.sum()),
                                  gap_edge_visible=int(vk.sum()), gap_open_max=float(dgap.max()) if len(dgap) else 0.0)
    json.dump(rep, open(os.path.join(out, 'work', f'meas_{tag}.json'), 'w'), indent=1)
    log(out, f'measure {tag}: ' + json.dumps(rep))


def blender_main(argv):
    step, out, args = argv[0], argv[1], argv[2:]
    os.makedirs(os.path.join(out, 'work'), exist_ok=True)
    {'build': b_build, 'export': b_export, 'side': b_side, 'render': b_render, 'measure': b_measure}[step](out, *args)


def run_blender(out, blend, *args):
    cmd = [BLENDER, '-b', blend, '--python-exit-code', '1', '-P', os.path.abspath(__file__), '--'] + list(args)
    log(out, 'RUN ' + ' '.join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    with open(os.path.join(out, 'blender.log'), 'a') as f:
        f.write(r.stdout[-20000:] + r.stderr[-5000:])
    if r.returncode:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f'blender step failed: {args}')


# ----------------------------------------------------------------------------------------------- python3 side
VARIANTS = ['cand', 'base', 'ctl_nostrip', 'ctl_y0', 'ctl_uniform', 'ctl_fwd05']


def mask_edges(path, box, rows):
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGBA'))[..., 3].astype(float) / 255
    out = []
    for v in rows:
        row = a[v, box[0]:box[2]]
        i = np.flatnonzero(row > 0.5)
        if not len(i):
            out.append(np.nan)
            continue
        i = i.max()
        nx = row[i + 1] if i + 1 < len(row) else 0.0
        out.append(box[0] + i + (row[i] - 0.5) / max(row[i] - nx, 1e-6))
    return np.array(out)


def photo_edges(rows):
    from PIL import Image
    ph = np.asarray(Image.open(os.path.join(PHOTOS, 'photo-side.png')).convert('L')).astype(float)
    out = []
    for v in rows:
        row = ph[v, 2960:3400]
        bg = np.median(row[-50:])
        i = len(row) - 1
        while i > 0 and row[i] > bg - 40:
            i -= 1
        dk = row[max(i - 8, 0):i + 1].min()
        thr = (bg + dk) / 2
        j = i
        while j < len(row) - 1 and row[j + 1] < thr:
            j += 1
        out.append(2960 + j + (thr - row[j]) / (row[j + 1] - row[j] + 1e-9))
    return np.array(out)


def stations(out):
    """rows of each band from the base outline generator (max-u vertex per row in the registered side camera)"""
    a = np.load(os.path.join(out, 'work', 'arr_base.npz'))
    proj = projector('photo-side')
    rows = np.arange(1150, 1330)
    best = {}
    for n in (BUMPER, STRIP):
        V = a['v_' + n]
        V = V[V[:, 0] > 60]
        P = proj(V)
        for r in rows:
            m = np.abs(P[:, 1] - r) < 0.6
            if m.any():
                i = np.argmax(np.where(m, P[:, 0], -1e9))
                if r not in best or P[i, 0] > best[r][0]:
                    best[r] = (P[i, 0], n, V[i])
    # other (unchanged) objects can own the row too
    st = dict(strip=[], mid=[], lower=[])
    scale = {}
    for r, (u, n, p) in sorted(best.items()):
        q = proj(np.array([p, p + [1, 0, 0]]))
        scale[int(r)] = float(q[1, 0] - q[0, 0])
        if n == STRIP and 16.3 <= p[2] <= 17.7:
            st['strip'].append(int(r))
        elif n == BUMPER and 14.5 <= p[2] <= 16.0:
            st['mid'].append(int(r))
        elif n == BUMPER and 13.0 <= p[2] <= 13.4:
            st['lower'].append(int(r))
    return st, scale, {int(r): (n, [float(x) for x in p]) for r, (u, n, p) in best.items()}


def outline(out):
    st, scale, gen = stations(out)
    box = C['side_box']
    lam = list(range(C['lamp_rows'][0], C['lamp_rows'][1] + 1))
    allrows = sorted(set(sum(st.values(), [])) | set(lam))
    ub = mask_edges(os.path.join(out, 'render', 'base', 'mask_side.png'), box, allrows)
    up = photo_edges(allrows) if os.path.exists(os.path.join(PHOTOS, 'photo-side.png')) else None
    res = dict(stations=st, generator=gen)
    sc = lambda r: scale.get(r, 19.6)
    for v in VARIANTS:
        p = os.path.join(out, 'render', v, 'mask_side.png')
        if not os.path.exists(p):
            continue
        uc = mask_edges(p, box, allrows)
        mv = {r: (b - c) / sc(r) for r, b, c in zip(allrows, ub, uc)}
        lamp = float(np.median([mv[r] for r in lam]))
        rr = dict(lamp=lamp)
        for k, rows in st.items():
            rr[k] = float(np.median([mv[r] for r in rows]) - lamp) if rows else None
            rr[k + '_min'] = float(min(mv[r] for r in rows) - lamp) if rows else None
            rr[k + '_max'] = float(max(mv[r] for r in rows) - lamp) if rows else None
        if up is not None:
            resid = {r: (c - p_) / sc(r) for r, c, p_ in zip(allrows, uc, up)}
            rl = float(np.median([resid[r] for r in lam]))
            for k, rows in st.items():
                rr['photo_resid_' + k] = float(np.median([resid[r] for r in rows]) - rl) if rows else None
        res[v] = rr
    json.dump(res, open(os.path.join(out, 'work', 'outline.json'), 'w'), indent=1)
    return res


def roll_measure(out, tag):
    a = np.load(os.path.join(out, 'work', 'arr_base.npz'))
    p = os.path.join(out, 'work', f'arr_{tag}.npz')
    if os.path.exists(p):
        a = np.load(p)
    V, N = a['v_' + BUMPER], a['n_' + BUMPER]
    res = {}
    for y0 in C['roll_y']:
        m = (np.abs(V[:, 1] - y0) < 0.15) & (V[:, 0] > 64) & (V[:, 2] > 15.0)
        P, Nn = V[m][:, [0, 2]], N[m][:, [0, 2]]
        th = np.degrees(np.arctan2(Nn[:, 1], Nn[:, 0]))
        k = (th > 15) & (th < 75) & (np.linalg.norm(Nn, axis=1) > 0.7)
        P = P[k]
        if len(P) < 5:
            res[str(y0)] = dict(n=int(len(P)), R=None)
            continue
        A_ = np.c_[2 * P, np.ones(len(P))]
        b = (P ** 2).sum(1)
        sol = np.linalg.lstsq(A_, b, rcond=None)[0]
        R = float(np.sqrt(sol[2] + sol[0] ** 2 + sol[1] ** 2))
        rms = float(np.sqrt(np.mean((np.linalg.norm(P - sol[:2], axis=1) - R) ** 2)))
        res[str(y0)] = dict(n=int(len(P)), R=R, rms=rms, span_deg=float(np.ptp(th[k])))
    return res


def hash_check(out, tag):
    h0 = json.load(open(os.path.join(out, 'work', 'hash_base.json')))
    h1 = json.load(open(os.path.join(out, 'work', f'hash_{tag}.json')))
    diff = sorted(n for n in h0 if h1.get(n) != h0[n])
    missing = sorted(set(h0) ^ set(h1))
    return diff, missing


def gates(out):
    res, lines = [], []

    def add(gate, item, expect, got, ok, detail=''):
        res.append(ok)
        lines.append(f"{'PASS' if ok else 'FAIL'} | {gate} | {item} | expect {expect} | got {got} | {detail}")

    T = C['target']
    ol = json.load(open(os.path.join(out, 'work', 'outline.json')))
    meas = {v: json.load(open(os.path.join(out, 'work', f'meas_{v}.json'))) for v in VARIANTS
            if os.path.exists(os.path.join(out, 'work', f'meas_{v}.json'))}
    clr = {v: np.load(os.path.join(out, 'work', f'clear_{v}.npz')) for v in meas}

    def eval_variant(v):
        """returns list of (gate, item, expect, got, ok)"""
        r = []
        o = ol.get(v)
        for k in ('strip', 'mid', 'lower'):
            g = o.get(k) if o else None
            r.append(('G-O', f'outline {k} (median of {len(ol["stations"][k])} rows, from lamp top)', f'{T[k]:.2f}±{T["tol"]}',
                      None if g is None else round(g, 3), g is not None and abs(g - T[k]) <= T['tol']))
        rm = roll_measure(out, v)
        for y0, q in rm.items():
            R = q.get('R')
            r.append(('G-R', f'roll R at y {y0}', f"{C['roll_R']}±{C['roll_tol']}", None if R is None else round(R, 3),
                      R is not None and abs(R - C['roll_R']) <= C['roll_tol']))
        diff, missing = hash_check(out, v)
        bad = [n for n in diff if n not in (BUMPER, STRIP, BODY)]
        r.append(('G-H', 'objects other than bumper/strip/body hash-identical', '[]', bad + missing, not bad and not missing))
        m = meas[v]
        r.append(('G-H', 'body moved only inside the footprint', 0, m['body']['outside_box'], m['body']['outside_box'] == 0))
        r.append(('G-B', 'body inward move max (mm)', f"<={C['body_max']}", round(m['body']['max'], 4), m['body']['max'] <= C['body_max'] + 1e-6))
        w = m['wall']
        r.append(('G-B', 'body wall >= min(1.2, base) at moved outer vertices (worst margin mm)', '>=0',
                  None if w['worst_vs_req'] is None else round(w['worst_vs_req'], 3), w['worst_vs_req'] is None or w['worst_vs_req'] >= -1e-3))
        c = clr[v]
        dmv = np.abs(np.load(os.path.join(out, 'work', f'arr_{v}.npz'))['v_' + BUMPER] - np.load(os.path.join(out, 'work', 'arr_base.npz'))['v_' + BUMPER]).max(1)[c['idx']] if os.path.exists(os.path.join(out, 'work', f'arr_{v}.npz')) else np.zeros(len(c['idx']))
        ed = (dmv > 1e-6)
        cmin = float(c['c1'][ed].min()) if ed.any() else float(c['c1'].min())
        r.append(('G-G', 'clearance of moved bumper vertices to body (min mm)', f">={C['gap_min']}", round(cmin, 3), cmin >= C['gap_min']))
        gf = c['c0'] < 1.0
        op = float((c['c1'] - c['c0'])[gf].max()) if gf.any() else 0.0
        r.append(('G-G', 'gap opening vs base (max mm, base gap <1 mm)', f"<={C['gap_open']}", round(op, 3), op <= C['gap_open'] + 1e-9))
        for nm, q in m['cross'].items():
            r.append(('G-X', f'new crossings {nm}', 0, q['new'], q['new'] == 0))
        r.append(('G-X', 'new crossings with any other object', '{}', m['cross_other_new'], not m['cross_other_new']))
        for n in m['topo']:
            r.append(('G-X', f'open / non-manifold edges {n}', tuple(m['topo_base'][n]), tuple(m['topo'][n]), tuple(m['topo'][n]) == tuple(m['topo_base'][n])))
        for f, q in m['vis'].items():
            r.append(('G-V', f'cam {f}: visible body vertices moved >{C["vis_body"]} mm', 0, q['body_visible'], q['body_visible'] == 0))
            r.append(('G-V', f'cam {f}: visible gap widening (max mm)', f"<={C['gap_vis']}", round(q['gap_open_max'], 3), q['gap_open_max'] <= C['gap_vis']))
        return r

    for g, i, e, got, ok in eval_variant('cand'):
        add(g, i, e, got, ok)
    ctl = dict(base='outline at base (no move)', ctl_nostrip='strip rows (strip left in place)', ctl_y0='outline (slice at y=0 only)',
               ctl_uniform='gap / crossings (uniform 1.0 mm move)', ctl_fwd05='outline (0.5 mm too far forward)')
    clines = []
    for v, why in ctl.items():
        if v not in meas:
            add('G-C', f'control {v}', 'FAIL', 'missing', False)
            continue
        rv = eval_variant(v)
        failed = [f'{g}:{i}' for g, i, e, got, ok in rv if not ok]
        key = {'base': ['G-O'], 'ctl_nostrip': ['G-O|outline strip', 'G-X'], 'ctl_y0': ['G-O'],
               'ctl_uniform': ['G-G', 'G-X'], 'ctl_fwd05': ['G-O']}[v]
        hit = [f for f in failed if any(f.startswith(k.split('|')[0]) and (len(k.split('|')) == 1 or k.split('|')[1] in f) for k in key)]
        add('G-C', f'control {v} must fail ({why})', 'FAIL', 'FAIL' if hit else 'PASS', bool(hit), '; '.join(hit[:4]))
        clines.append(dict(variant=v, failed=failed))
    # photo residual (report-only) and diagnostics
    rep = dict(lines=lines, controls=clines, outline=ol, roll={v: roll_measure(out, v) for v in VARIANTS},
               meas=meas)
    json.dump(rep, open(os.path.join(out, 'gates.json'), 'w'), indent=1, default=str)
    open(os.path.join(out, 'GATES.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    n_fail = sum(1 for k in res if not k)
    print(f'gates: {len(res)} lines, {n_fail} FAIL')
    return 1 if n_fail or not res else 0


def sheets(out):
    """model-only before/after sheet (repo-safe) and photo-beside pairs (kept in OUT only)"""
    from PIL import Image, ImageDraw
    rd = lambda t, f: os.path.join(out, 'render', t, f)
    rows = []
    for f in C['renders']['frames']:
        for mode in ('paint', 'zebra'):
            rows.append(f'{mode}_{f:02d}_close.png')
    tiles = []
    for f in rows:
        a, b = Image.open(rd('base', f)).convert('RGB'), Image.open(rd('cand', f)).convert('RGB')
        w = 700
        a, b = a.resize((w, int(a.height * w / a.width))), b.resize((w, int(b.height * w / b.width)))
        im = Image.new('RGB', (2 * w + 10, a.height + 22), 'white')
        im.paste(a, (0, 22))
        im.paste(b, (w + 10, 22))
        ImageDraw.Draw(im).text((4, 4), f'{f}   left: base   right: candidate', fill=(0, 0, 0))
        tiles.append(im)
    H = sum(t.height for t in tiles)
    sh = Image.new('RGB', (tiles[0].width, H), 'white')
    y = 0
    for t in tiles:
        sh.paste(t, (0, y))
        y += t.height
    sh.save(os.path.join(out, 'sheet_model_only.png'))
    # photo pairs
    for cam, box in (('photo-side', [3058, 1079, 3358, 1339]), ('silver-rear-left', None)):
        ext = 'png' if os.path.exists(os.path.join(PHOTOS, cam + '.png')) else 'jpg'
        php = os.path.join(PHOTOS, f'{cam}.{ext}')
        if not os.path.exists(php):
            continue
        if box is None:
            from importlib import reload  # noqa: F401
            a = np.load(os.path.join(out, 'work', 'arr_base.npz'))
            V = a['v_' + BUMPER]
            p = projector(cam)(V[V[:, 0] > 60])
            cj = cam_json(cam)
            x0, y0 = np.clip(p.min(0) - 60, 0, None)
            x1, y1 = p.max(0) + 60
            box = [int(x0), int(y0), int(min(x1, cj['width'])), int(min(y1, cj['height']))]
        ph = Image.open(php).convert('RGB').crop(box)
        ims = [ph] + [Image.open(rd(t, f'pair_{cam}.png')).convert('RGB') for t in ('base', 'cand')]
        w = 600
        ims = [i.resize((w, int(i.height * w / i.width))) for i in ims]
        im = Image.new('RGB', (3 * w + 20, ims[0].height + 22), 'white')
        for k, i in enumerate(ims):
            im.paste(i, (k * (w + 10), 22))
        ImageDraw.Draw(im).text((4, 4), f'{cam}: photo | base | candidate   (PHOTO - never commit)', fill=(0, 0, 0))
        im.save(os.path.join(out, f'pair_{cam}_PHOTO_DO_NOT_COMMIT.png'))
        mo = Image.new('RGB', (2 * w + 10, ims[1].height + 22), 'white')
        mo.paste(ims[1], (0, 22))
        mo.paste(ims[2], (w + 10, 22))
        ImageDraw.Draw(mo).text((4, 4), f'{cam} camera: base | candidate (model only)', fill=(0, 0, 0))
        mo.save(os.path.join(out, f'pair_{cam}_model_only.png'))
    log(out, 'sheets written')


def blind(out):
    from PIL import Image
    bc = C['blind']
    rng = np.random.default_rng(8)
    d = os.path.join(out, 'blind')
    os.makedirs(d, exist_ok=True)
    rd = lambda t, f: os.path.join(out, 'render', t, f)
    items = []
    for f in C['renders']['frames']:
        for suf in ('', '_close'):
            fn = f'paint_{f:02d}{suf}.png'
            A = np.asarray(Image.open(rd('base', fn)).convert('RGB')).astype(int)
            B = np.asarray(Image.open(rd('cand', fn)).convert('RGB')).astype(int)
            diff = np.abs(A - B).max(2) > bc['diff_thresh']
            if not diff.any():
                items.append(dict(f=fn, changed_px=0))
                continue
            ys, xs = np.nonzero(diff)
            mg = bc['margin_px']
            box = [max(xs.min() - mg, 0), max(ys.min() - mg, 0), min(xs.max() + mg + 1, A.shape[1]), min(ys.max() + mg + 1, A.shape[0])]
            items.append(dict(f=fn, changed_px=int(diff.sum()), box=[int(v) for v in box], kind='pair'))
    pairs = [it for it in items if 'box' in it]
    for k in range(min(2, len(pairs))):
        it = dict(pairs[k])
        it['kind'] = 'null'
        pairs.append(it)
    key = {}
    for n, i in enumerate(rng.permutation(len(pairs)), 1):
        it = pairs[i]
        a = Image.open(rd('base', it['f'])).convert('RGB').crop(it['box'])
        b = Image.open(rd('cand', it['f'])).convert('RGB').crop(it['box'])
        if it['kind'] == 'null':
            L, R_, ln, rn = a, a, 'base', 'base'
        elif rng.random() < 0.5:
            L, R_, ln, rn = a, b, 'base', 'cand'
        else:
            L, R_, ln, rn = b, a, 'cand', 'base'
        w, h = L.size
        im = Image.new('RGB', (2 * w + bc['gap_px'], h), (255, 255, 255))
        im.paste(L, (0, 0))
        im.paste(R_, (w + bc['gap_px'], 0))
        im.save(os.path.join(d, f'pair{n}.png'))
        key[f'pair{n}'] = dict(file=it['f'], left=ln, right=rn, kind=it['kind'], box=it['box'], changed_px=it['changed_px'])
    open(os.path.join(d, 'QUESTION.txt'), 'w').write(
        'Each image shows the same part of a car rear twice, left and right, rendered from the same camera.\n'
        'For every pair answer: which side has the more natural rear-bumper top corner (a rounded shoulder that\n'
        'runs cleanly into the bright strip, no step, slit or kink against the body)?\n'
        'Answer per pair: LEFT better / RIGHT better / SAME, with one sentence naming the place.\n')
    json.dump(dict(pairs=key, items=items, seed=8), open(os.path.join(out, 'blind_key_PRIVATE.json'), 'w'), indent=1)
    log(out, 'blind ' + json.dumps([(it['f'], it.get('changed_px')) for it in items]))


def run_all(out, base):
    os.makedirs(os.path.join(out, 'work'), exist_ok=True)
    log(out, f'base {base} sha {sha256(base)}')
    for v in VARIANTS:
        run_blender(out, base, 'build', out, v)
        bl = os.path.join(out, f'{v}.blend')
        run_blender(out, bl, 'export', out, v)
        if v == 'base':
            pass
    for v in VARIANTS:
        bl = os.path.join(out, f'{v}.blend')
        run_blender(out, bl, 'measure', out, v)
        run_blender(out, bl, 'side', out, v)
    for v in ('base', 'cand'):
        run_blender(out, os.path.join(out, f'{v}.blend'), 'render', out, v)
    outline(out)
    sheets(out)
    blind(out)
    return gates(out)


def main():
    if IN_BLENDER:
        return blender_main(sys.argv[sys.argv.index('--') + 1:])
    step, out = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.join(out, 'work'), exist_ok=True)
    if step == 'all':
        sys.exit(run_all(out, sys.argv[3]))
    elif step == 'gates':
        outline(out)
        sys.exit(gates(out))
    elif step == 'sheets':
        sheets(out)
        blind(out)
    elif step == 'blender':
        run_blender(out, sys.argv[3], *sys.argv[4:])
    else:
        raise SystemExit('unknown step ' + step)


if __name__ == '__main__':
    main()
