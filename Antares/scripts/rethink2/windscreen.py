"""r20 windscreen step (RULING Amendment 5): moves the windscreen aperture corners to the ruled targets.

Applies to ANY input .blend (it chains after the panels step). It only moves vertices of the windscreen packet
objects (body aft of the bonnet rear shut, front surround, tub, win_return, wipers) by one smooth (C2) displacement
field: one compact bump per aperture corner (left corners from agents/ref/windscreen.json, right corners mirrored).
Every object sees the same field, so nothing that touched stays apart and nothing that was apart is pushed through.
The input .blend is never written; every run writes a new .blend.

    python3 Antares/scripts/windscreen.py all OUT [BLEND] [PHOTO_DIR]   # build, measure, controls, renders, gates
    python3 Antares/scripts/windscreen.py gates OUT                     # fail-closed gate runner (exit 1 on FAIL/missing)
    Blender -b IN.blend --python-exit-code 1 -P Antares/scripts/windscreen.py -- build OUT.blend [VARIANT] [BAND_PLAN.npz]

Blender-side steps (build, ids, sil, render, gt) are run by the python3 driver as
    Blender -b BLEND --python-exit-code 1 -P windscreen.py -- STEP OUT [args]
Python3 (numpy + scipy + PIL) does the corner, width, header, A-post, band and G-L1 maths.
"""
import os, sys, json, hashlib, subprocess, time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANT = os.path.dirname(HERE)
CFG = json.load(open(os.path.join(ANT, 'agents', 'ref', 'windscreen.json')))
BLEND = os.path.join(ANT, CFG['source']['blend'])
CAMS = os.path.join(ANT, 'agents', 'ref', 'cameras')
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
PHOTOS = os.environ.get('ANTARES_PHOTOS', os.path.join(os.path.dirname(os.path.dirname(ANT)), '3d_design-antares',
                                                         'Antares', 'agents', 'ref', 'photos'))
try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def log(out, msg):
    print(msg, flush=True)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'windscreen.log'), 'a') as f:
        f.write(time.strftime('%H:%M:%S ') + msg + '\n')


# ------------------------------------------------------------------------------------------------ displacement field
def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * t * (10 - 15 * t + 6 * t * t)


def frame(c):
    """corner frame: a along the A-post away from the corner, b along the base/header edge towards the screen centre
    (left corners: +y), n the outward glass normal"""
    n = np.array(CFG['field']['normal'], float)
    n /= np.linalg.norm(n)
    a = np.array(CFG['field']['apost'], float) * c['a_sign']
    a -= a.dot(n) * n
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    if b[1] < 0:
        b = -b
    return a, b, n


def plateau(s, lo, hi, dlo, dhi):
    t = np.where(s < lo, 1.0 - (lo - s) / dlo, np.where(s > hi, 1.0 - (s - hi) / dhi, 1.0))
    return ramp(t, CFG['field'].get('ramp_r', 0.3))


_RT = {}


def ramp(t, r):
    """C2 monotone ramp 0 -> 1 on [0, 1] with the least peak slope for its smoothness: the integral of a plateau
    whose ends rise over a fraction r (quintic), peak slope 1 / (1 - r)"""
    if r not in _RT:
        x = np.linspace(0, 1, 4001)
        sl = np.minimum(smooth(x / r), smooth((1 - x) / r))
        g = np.concatenate([[0], np.cumsum((sl[1:] + sl[:-1]) / 2)])
        _RT[r] = (x, g / g[-1])
    x, g = _RT[r]
    return np.interp(np.clip(t, 0, 1), x, g)


def shut_x(absy):
    """x of the aft edge of the bonnet rear shut groove at |y| (config polyline)"""
    S = np.array(CFG['edit']['shut_line'], float)
    return np.interp(absy, S[:, 0], S[:, 1])


def corner_set(variant='C'):
    """the left corner bumps from the config; variant WD swaps the top target for the withdrawn Sec. 5 point
    (negative control), N0 is the identity. Right corners are evaluated on the mirrored point set."""
    out = []
    for k, c in CFG['corners'].items():
        d = np.array(c['target'], float) - np.array(c['c0'], float) + np.array(c.get('trim', [0, 0, 0]), float)
        if variant == 'WD' and k == 'TL':
            d = np.array(CFG['withdrawn_TL'], float) - np.array(c['c0'], float)
        if variant == 'N0':
            d = d * 0
        out.append((k, c, d))
    return out


def weight(P, c):
    """per-component weights (x, y, z) of one corner bump at points P"""
    a, b, n = frame(c)
    Q = P - np.array(c['c0'], float)
    w = (plateau(Q @ a, *c['pa'], *c['da']) * plateau(Q @ b, *c['pb'], *c['db']) *
         plateau(Q @ n, *c['pn'], *c['dn']))
    r = CFG['field'].get('ramp_r', 0.3)
    if 'wing' in c:
        # outboard of the seam line the bump also ends before the wing (x < wing x0 at |y| > wing y1)
        y0, y1, x0, x1 = c['wing']
        h = ramp((np.abs(P[:, 1]) - y0) / (y1 - y0), r)
        w = w * (1.0 - h * (1.0 - ramp((P[:, 0] - x0) / (x1 - x0), r)))
    W3 = np.repeat(w[:, None], 3, axis=1)
    if 'xfade' in c:
        # towards the bonnet: zero at the rear shut groove + margin. The horizontal part fades over the long ramp
        # to x_one (it compresses the cowl, so it needs length); the vertical part over z_len only (a shear), so
        # the cowl drops behind the fixed bonnet rear edge as it does on the photos
        f = c['xfade']
        x0 = shut_x(np.abs(P[:, 1])) + f['margin']
        W3[:, :2] *= ramp((P[:, 0] - x0) / (f['x_one'] - x0), f['r'])[:, None]
        W3[:, 2] *= ramp((P[:, 0] - x0) / f.get('z_len', f['x_one'] - x0), f['r'])
    return W3


def field(P, variant='C'):
    D = np.zeros_like(P)
    m = np.array([1.0, -1.0, 1.0])
    for k, c, d in corner_set(variant):
        D += weight(P, c) * d
        D += weight(P * m, c) * (d * m)
    return D


# ------------------------------------------------------------------------------------------------ Blender helpers
def b_world(o):
    n = len(o.data.vertices)
    co = np.empty(n * 3, np.float64)
    o.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    M = np.array(o.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3], M


def b_tris(o):
    o.data.calc_loop_triangles()
    t = np.empty(len(o.data.loop_triangles) * 3, np.int64)
    o.data.loop_triangles.foreach_get('vertices', t)
    return t.reshape(-1, 3)


def vnormals(P, T):
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    vn = np.zeros_like(P)
    for k in range(3):
        np.add.at(vn, T[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]


def wall_thickness(P, T, idx, N):
    """G-T wall instrument (as panels.wall_thickness): from each vertex along -n to the first opposite-facing wall of
    the same mesh, same-side hits skipped; inf where none within 5 mm"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    bb = BVHTree.FromPolygons(P.tolist(), T.tolist(), epsilon=0.0)
    th = np.full(len(idx), np.inf)
    for k, (p, n) in enumerate(zip(P[idx].tolist(), N.tolist())):
        d = -Vector(n)
        o = Vector(p) + d * 1e-3
        tt = 1e-3
        while True:
            h = bb.ray_cast(o, d, 5.0)
            if h[0] is None:
                break
            tt += h[3]
            if h[1].dot(Vector(n)) < 0 or tt > 5.0:
                th[k] = tt
                break
            o = h[0] + d * 1e-4
            tt += 1e-4
    return th


def _adj_mean(T, n):
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0)
    deg = np.bincount(E.ravel(), minlength=n).astype(float)

    def f(v):
        s = np.zeros(n)
        np.add.at(s, E[:, 0], v[E[:, 1]])
        np.add.at(s, E[:, 1], v[E[:, 0]])
        return np.where(deg > 0, s / np.maximum(deg, 1), v)
    return f


def wall_partner(P, T, idx, N):
    """G-T wall instrument with its partner: distance along -n to the first opposite-facing wall of the same mesh,
    the triangle hit and the barycentric weights of the hit point (inf / -1 where none within 5 mm)"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    bb = BVHTree.FromPolygons(P.tolist(), T.tolist(), epsilon=0.0)
    th = np.full(len(idx), np.inf)
    tri = np.full(len(idx), -1)
    Q = np.zeros((len(idx), 3))
    for k, (p, n) in enumerate(zip(P[idx].tolist(), N.tolist())):
        d = -Vector(n)
        o = Vector(p) + d * 1e-3
        tt = 1e-3
        while True:
            h = bb.ray_cast(o, d, 5.0)
            if h[0] is None:
                break
            tt += h[3]
            if h[1].dot(Vector(n)) < 0 or tt > 5.0:
                th[k], tri[k], Q[k] = tt, h[2], h[0]
                break
            o = h[0] + d * 1e-4
            tt += 1e-4
    B = np.zeros((len(idx), 3))
    ok = tri >= 0
    a, b, c = (P[T[tri[ok], j]] for j in range(3))
    v0, v1, v2 = b - a, c - a, Q[ok] - a
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.where(np.abs(d00 * d11 - d01 * d01) > 1e-18, d00 * d11 - d01 * d01, 1e-18)
    w1 = (d11 * d20 - d01 * d21) / den
    w2 = (d00 * d21 - d01 * d20) / den
    B[ok] = np.clip(np.stack([1 - w1 - w2, w1, w2], 1), 0, 1)
    B[ok] /= np.maximum(B[ok].sum(1), 1e-12)[:, None]
    return th, tri, B, Q


_DIRS = None


def exposure(BV, p, n):
    """fraction of the outward hemisphere (cos > 1/3) from which p is seen from outside the model (rays escaping
    every visible mesh)"""
    from mathutils import Vector
    global _DIRS
    if _DIRS is None:
        r = np.random.default_rng(0).normal(size=(64, 3))
        _DIRS = r / np.linalg.norm(r, axis=1)[:, None]
    n = np.asarray(n) / max(np.linalg.norm(n), 1e-12)
    k = m = 0
    for d in _DIRS:
        if d @ n < 0.34:
            continue
        m += 1
        k += BV.ray_cast(Vector(p + 2e-3 * n + 1e-3 * d), Vector(d), 300.0)[0] is None
    return k / max(m, 1)


def wall_repair(P, T, D, BV, name, OB):
    """G-T walls (A4: >= thin_min or >= the input wall), measured with the G-T instrument itself (candidate wall
    along the input vertex normal): where the move thins a wall, its two skins move back apart along that normal -
    the vertex and the partner triangle the ray hits. The less exposed skin takes the shortfall (hidden skins follow
    visible ones; equally exposed skins split it); a skin the field does not move, or that would run into another
    object or into its own mesh within block_mm, never moves; damped, iterated"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    g = CFG['gt']
    sup = np.linalg.norm(D, axis=1) > 1e-9
    rep = dict(start=0, left=0, moved=0, max_mm=0.0, iters=0)
    if not sup.any():
        return rep
    idx = np.flatnonzero(sup)
    N = vnormals(P, T)[idx]
    t0 = wall_partner(P, T, idx, N)[0]
    req = np.minimum(t0, g['thin_min_mm']) - g['thin_tol_mm'] + g['repair_margin_mm']
    vis = {}

    def v_at(p, n):
        k = tuple(np.round(p, 4))
        if k not in vis:
            vis[k] = min(1.0, exposure(BV, p, n) / 0.05)
        return vis[k]
    tot = np.zeros(len(P))
    for it in range(g['repair_iters'] + 1):
        t1, tri, B, _ = wall_partner(P + D, T, idx, N)
        short = np.where(np.isfinite(t1), req - t1, 0.0)
        cnt = int((short > g['repair_margin_mm']).sum())
        if it == 0:
            rep['start'] = cnt
        rep['left'] = cnt
        bad = np.flatnonzero(short > 0)
        if it == g['repair_iters'] or not len(bad):
            break
        num = np.zeros_like(P)
        den = np.zeros(len(P))
        P1 = P + D
        SB = BVHTree.FromPolygons(P1.tolist(), T.tolist(), epsilon=0.0)

        def blocked(x, d, L):
            return any(bv.ray_cast(Vector(x + 1e-3 * d), Vector(d), L + g['block_mm'])[0] is not None for bv in (OB, SB))
        for k in bad:
            tv = T[tri[k]]
            dp = min(g['repair_damp'] * short[k], g['repair_step_mm'])
            pfree = not blocked(P1[idx[k]], N[k], dp)
            fq = float(B[k] @ sup[tv]) * (not blocked(B[k] @ P1[tv], -N[k], dp))
            q0 = B[k] @ P[tv]
            if not pfree and fq < 1e-6:
                continue
            sh = 1.0 if fq < 1e-6 else 0.0 if not pfree else 0.5 * (1.0 + v_at(q0, -N[k]) - v_at(P[idx[k]], N[k]))
            num[idx[k]] += sh * dp * N[k]
            den[idx[k]] += 1.0
            wq = B[k] * sup[tv]
            if sh < 1 and wq @ wq > 0:
                for v, w in zip(tv, wq):
                    # the partner's free vertices carry its share (least-norm split); requests on one vertex average
                    num[v] -= w * (1 - sh) * dp * fq / (wq @ wq) * w * N[k]
                    den[v] += w
        C = num / np.maximum(den, 1e-12)[:, None]
        C[~sup] = 0.0
        D += C
        tot += np.linalg.norm(C, axis=1)
        rep['iters'] = it + 1
    rep.update(moved=int((tot > 0).sum()), max_mm=float(tot.max()), exposure_evals=len(vis))
    return rep


def trim_lift(Pb, Tb, Db, Pt, Tt, Dt, ref_pairs):
    """G-T crossings of a trim lying on the body (gaps of a few um): trim triangles that newly cross the body are
    lifted off it along the body normal in steps, the lift spread over every trim vertex within lift_rho_mm (both
    skins, so the trim keeps its wall) with a smooth falloff, until no new crossing pair is left"""
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    from mathutils import Vector
    g = CFG['gt']
    kd = KDTree(len(Pt))
    for i, p in enumerate(Pt.tolist()):
        kd.insert(p, i)
    kd.balance()
    bref = BVHTree.FromPolygons(Pb.tolist(), Tb.tolist(), epsilon=0.0)
    L = np.zeros(len(Pt))
    U = np.zeros((len(Pt), 3))
    seed = np.zeros(len(Pt))
    rep = dict(iters=0, left=None, lifted=0, max_mm=0.0)
    for it in range(g['lift_iters'] + 1):
        bb = BVHTree.FromPolygons((Pb + Db).tolist(), Tb.tolist(), epsilon=0.0)
        bt = BVHTree.FromPolygons((Pt + Dt + L[:, None] * U).tolist(), Tt.tolist(), epsilon=0.0)
        new = [pr for pr in bb.overlap(bt) if pr not in ref_pairs]
        rep['left'] = len(new)
        if not new or it == g['lift_iters']:
            break
        for v in np.unique(Tt[[pr[1] for pr in new]].ravel()):
            if not seed[v]:
                h = bref.find_nearest(Vector(Pt[v]), 1.0)
                if h[0] is None:
                    continue
                nb = np.array(h[1])
                U[v] = nb if (Pt[v] - np.array(h[0])) @ nb >= -1e-9 else -nb
            seed[v] += g['lift_step_mm']
        for v in np.flatnonzero(seed):
            for _, j, dist in kd.find_range(Pt[v], g['lift_rho_mm']):
                w = seed[v] * (1.0 - smooth(dist / g['lift_rho_mm']))
                if w > L[j]:
                    L[j], U[j] = w, U[v]
        rep['iters'] = it + 1
    Dt += L[:, None] * U
    rep.update(lifted=int((L > 0).sum()), max_mm=float(L.max()))
    return rep


def band_disp(P, plan, tub_bvh, fs_bvh):
    """frame-band widening of the front surround (positions P after the corner field): each vertex follows its nearest
    inner-edge point q of the plan (per side) and moves inward in the ortho plane by delta(q) x ramp(1 - d/w), d its
    distance into the band of width w (the outer edge stays). The bead overhangs the glass roll-off, so it is lifted
    only where the glass at its new inner edge (q + delta) would come within clearance_mm of its underside (bead
    underside: second hit of a ray down through the bead just outside q), then by the clearance pass below until
    no visible bead vertex comes closer to the glass than clearance_mm. Faded to zero inside the glass (inside_fade)
    and outside the bead's depth window above its underside (depth)"""
    from mathutils import Vector
    B = CFG['band']
    r = CFG['field'].get('ramp_r', 0.3)
    s = ramp((P[:, 1] + 0.5) / 1.0, r)
    diag = dict(lift_max=0.0, lifted=0, no_underside=0)
    sides = []
    for side, sel, ws in (('L', P[:, 1] < 0.5, 1.0 - s), ('R', P[:, 1] > -0.5, s)):
        c, R, U, N = plan[f'{side}_frame']
        xy, nin, dl, w = plan[f'{side}_xy'], plan[f'{side}_nin'], plan[f'{side}_delta'], plan[f'{side}_w']
        live = np.flatnonzero(dl > 1e-6)
        h1, zb = np.full(len(xy), np.nan), np.full(len(xy), np.nan)
        for i in live:
            q1 = xy[i] + dl[i] * nin[i]
            hit = tub_bvh.ray_cast(Vector(c + q1[0] * R + q1[1] * U + 50.0 * N), Vector(-N))
            if hit[0] is not None:
                h1[i] = float(np.dot(np.array(hit[0]) - c, N))
            q0 = xy[i] - 0.02 * nin[i]
            o = c + q0[0] * R + q0[1] * U + 50.0 * N
            top = fs_bvh.ray_cast(Vector(o), Vector(-N))
            if top[0] is not None:
                bot = fs_bvh.ray_cast(Vector(np.array(top[0]) - 1e-4 * N), Vector(-N), 3.0)
                if bot[0] is not None:
                    zb[i] = float(np.dot(np.array(bot[0]) - c, N))
        ell = plan[f'{side}_ell']
        ok_pt = np.isfinite(h1) & np.isfinite(zb)
        diag['no_underside'] += int(len(live) - ok_pt[live].sum())
        # fill the few misses along the edge, then smooth the lift along it
        for a in (h1, zb):
            g = np.isfinite(a)
            a[~g] = np.interp(ell[~g], ell[g], a[g])
        lift = np.maximum(0.0, h1 + B['clearance_mm'] - zb)
        lift = np.where(dl > 1e-6, _gsmooth(lift, ell, B['lift_smooth_mm'], dl > 1e-6), 0.0)
        idx = np.flatnonzero(sel)
        if not len(idx):
            continue
        Q = np.c_[(P[idx] - c) @ R, (P[idx] - c) @ U]
        j = np.empty(len(idx), int)
        for k0 in range(0, len(idx), 512):
            j[k0:k0 + 512] = ((Q[k0:k0 + 512, None, :] - xy[None]) ** 2).sum(-1).argmin(1)
        d = -((Q - xy[j]) * nin[j]).sum(1)
        f0, f1 = B['inside_fade']
        wt = ramp(1.0 - d / w[j], r) * (1.0 - ramp((-d - f0) / (f1 - f0), r))
        z = (P[idx] - c) @ N - zb[j]
        z0, z1, zf = B['depth']
        wt *= (1.0 - ramp((z0 - z) / zf, r)) * (1.0 - ramp((z - z1) / zf, r))
        k = wt * ws[idx] > 1e-4
        sides.append(dict(idx=idx[k], j=j[k], wt=(wt * ws[idx])[k], dl=dl, nin=nin, R=R, U=U, N=N, lift=lift, ell=ell))

    def assemble():
        D = np.zeros_like(P)
        for S in sides:
            j = S['j']
            D[S['idx']] += ((S['dl'][j, None] * (S['nin'][j, 0:1] * S['R'] + S['nin'][j, 1:2] * S['U'])
                             + S['lift'][j, None] * S['N']) * S['wt'][:, None])
        return D

    def gap(Q, N):
        # height of each point above the glass (tub) along N; NaN where no tub surface within 1 mm
        g = np.full(len(Q), np.nan)
        for i, q in enumerate(Q.tolist()):
            h = tub_bvh.ray_cast(Vector(np.array(q) + N), Vector(-N), 2.0)
            if h[0] is not None:
                g[i] = h[3] - 1.0
        return g

    # clearance pass: the visible bead (vertices at or above the glass before the band) must keep min(its old gap,
    # clearance_mm) above the glass at its new position; any deficit raises the lift of its edge stations (max-dilated
    # then smoothed along the edge, so the smoothed lift still covers it) until none is left
    cl = B['clearance_mm']
    for S in sides:
        S['g0'] = gap(P[S['idx']], S['N'])
    diag['clear_iters'] = 0
    for it in range(B['clear_iters'] + 1):
        D = assemble()
        worst = 0.0
        for S in sides:
            ii = S['idx']
            g1 = gap(P[ii] + D[ii], S['N'])
            vis = ~np.isfinite(S['g0']) | (S['g0'] > -1e-4)
            req = np.where(np.isfinite(S['g0']), np.minimum(S['g0'], cl), cl)
            dfc = np.where(vis & np.isfinite(g1), req - g1, 0.0)
            worst = max(worst, float(dfc.max()) if len(dfc) else 0.0)
            if it == 0 and os.environ.get('WS_DBG'):
                o_ = np.argsort(-dfc)[:12]
                diag.setdefault('dbg', []).extend([[*np.round(P[ii][q], 3).tolist(), round(float(S['g0'][q]), 3),
                                                    round(float(g1[q]), 3), round(float(S['wt'][q]), 3)] for q in o_])
            if it == B['clear_iters'] or not (dfc > 1e-5).any():
                continue
            need = np.zeros(len(S['ell']))
            m = dfc > 1e-5
            np.maximum.at(need, S['j'][m], dfc[m] / np.maximum(S['wt'][m], 0.25) + 1e-3)
            sg = B['lift_smooth_mm']
            ell = S['ell']
            dil = np.array([need[np.abs(ell - e) <= 2.5 * sg].max() for e in ell])
            S['lift'] = S['lift'] + _gsmooth(dil, ell, sg)
        diag['clear_deficit_mm'] = worst
        if worst <= 1e-5:
            break
        diag['clear_iters'] = it + 1
    diag['lift_max'] = max(float(S['lift'].max()) for S in sides) if sides else 0.0
    diag['lifted'] = int(sum((S['lift'] > 0).sum() for S in sides))
    return D, diag


def trim_field(name, P, T, variant):
    """the field on a packet object; on the thin trims in gt.smooth_objects it is low-passed over the trim's own mesh
    (smooth_passes[name] neighbour averages) so each cross-section moves nearly as one and the trim keeps its walls
    through the cowl shear; vertices the field leaves still stay still"""
    D = field(P, variant)
    k = CFG['gt']['smooth_objects'].get(name, 0) if variant != 'N0' else 0
    if k:
        fix = np.linalg.norm(D, axis=1) <= 1e-9
        am = _adj_mean(T, len(P))
        for _ in range(k):
            D = np.stack([am(D[:, c]) for c in range(3)], 1)
            D[fix] = 0.0
    return D


def b_build(out_blend, variant='C', plan=''):
    """apply the field to the packet objects; fail if any other object, the bonnet/wing side of x_min or the
    keep-out shell around the mirror, sail and door-glass trims would move"""
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    e = CFG['edit']
    s = bpy.context.scene
    allowed = set(e['objects'])
    fv = 'C' if variant in ('NT', 'NR') else variant
    man = dict(variant=variant, input=bpy.data.filepath, objects={}, plan=plan or None,
               delta={k: d.round(4).tolist() for k, c, d in corner_set(fv)})
    band = None
    if plan:
        # frame band (applied on top of the corner field, against the field-moved glass)
        pl = dict(np.load(plan))
        Pt, _ = b_world(s.objects['tub'])
        Pt = Pt + trim_field('tub', Pt, b_tris(s.objects['tub']), fv)
        tub_bvh = BVHTree.FromPolygons(Pt.tolist(), b_tris(s.objects['tub']).tolist(), epsilon=0.0)
        Pf, _ = b_world(s.objects['front surround'])
        Pf = Pf + trim_field('front surround', Pf, b_tris(s.objects['front surround']), fv)
        fs_bvh = BVHTree.FromPolygons(Pf.tolist(), b_tris(s.objects['front surround']).tolist(), epsilon=0.0)
        band, man['band_diag'] = band_disp(Pf, pl, tub_bvh, fs_bvh)
        man['band_max_mm'] = float(np.linalg.norm(band, axis=1).max())
        man['band_moved'] = int((np.linalg.norm(band, axis=1) > 1e-9).sum())
    # field on every mesh; only the packet objects may take it
    Dd, Pd, Md, objs = {}, {}, {}, {}
    for o in s.objects:
        if o.type != 'MESH':
            continue
        P, M = b_world(o)
        if o.name not in allowed:
            if (np.linalg.norm(field(P, fv), axis=1) > 1e-9).any():
                raise SystemExit(f'BUILD FAIL: field reaches foreign object {o.name}')
            continue
        T = b_tris(o)
        D = trim_field(o.name, P, T, fv)
        if band is not None and o.name == 'front surround':
            D = D + band
        Dd[o.name], Pd[o.name], Md[o.name], objs[o.name] = D, P, M, (P, T)
    g = CFG['gt']
    if variant == 'NT':
        # G-T control: the trims stay where they are (the skin moves alone)
        for n in Dd:
            if n != 'body':
                Dd[n][:] = 0.0
    elif variant != 'N0':
        if variant != 'NR':
            Vs, Ts, off = [], [], 0
            for o in s.objects:
                if o.type == 'MESH' and o.visible_get():
                    P, _ = b_world(o)
                    Vs.append(P)
                    Ts.append(b_tris(o) + off)
                    off += len(P)
            BV = BVHTree.FromPolygons(np.concatenate(Vs).tolist(), np.concatenate(Ts).tolist(), epsilon=0.0)
            man['wall_repair'] = {}
            for n in g['repair']:
                if n not in Dd:
                    continue
                Vs, Ts, off = [], [], 0
                for o in s.objects:
                    if o.type == 'MESH' and o.visible_get() and o.name != n:
                        P = Pd[o.name] + Dd[o.name] if o.name in Dd else b_world(o)[0]
                        Vs.append(P)
                        Ts.append(b_tris(o) + off)
                        off += len(P)
                OB = BVHTree.FromPolygons(np.concatenate(Vs).tolist(), np.concatenate(Ts).tolist(), epsilon=0.0)
                man['wall_repair'][n] = wall_repair(*objs[n], Dd[n], BV, n, OB)
        Pb, Tb = objs['body']
        man['trim_lift'] = {}
        for n in g['lift']:
            if n not in Dd:
                continue
            Pt, Tt = objs[n]
            r0 = set(BVHTree.FromPolygons(Pb.tolist(), Tb.tolist(), epsilon=0.0).overlap(
                BVHTree.FromPolygons(Pt.tolist(), Tt.tolist(), epsilon=0.0)))
            man['trim_lift'][n] = trim_lift(Pb, Tb, Dd['body'], Pt, Tt, Dd[n], r0)
    moved = {}
    for name in Dd:
        P, D, M = Pd[name], Dd[name], Md[name]
        mv = np.linalg.norm(D, axis=1) > 1e-9
        if not mv.any():
            continue
        if (P[mv, 0] < e['x_min']).any() or (P[mv, 0] < shut_x(np.abs(P[mv, 1])) + 1e-6).any():
            raise SystemExit(f'BUILD FAIL: {name} moves vertices forward of the bonnet rear shut line (bonnet side)')
        wing = mv & (P[:, 0] < e['wing_x']) & (np.abs(P[:, 1]) > e['wing_y'])
        if wing.any():
            raise SystemExit(f'BUILD FAIL: {name} moves {int(wing.sum())} vertices on the wing side of the seam')
        moved[name] = (P, D, mv, M)
    # contact rule against trims outside the packet: a moved vertex may approach a trim by at most contact_ratio x
    # its distance to it, and a vertex within contact_mm of one (touching it) may move at most contact_move_mm
    ko = []
    for n in e['keepout_objects']:
        if n in s.objects:
            P, _ = b_world(s.objects[n])
            tri = [tuple(p.vertices) for p in s.objects[n].data.polygons]
            ko.append((n, BVHTree.FromPolygons(P.tolist(), tri, epsilon=0.0)))
    worst = []
    for name, (P, D, mv, M) in moved.items():
        for n, bv in ko:
            for p, dd in zip(P[mv].tolist(), D[mv].tolist()):
                r = bv.find_nearest(Vector(p), 4.0)
                if r[0] is None:
                    continue
                dist = r[3]
                u = (np.array(r[0]) - p) / max(dist, 1e-9)
                app = float(np.dot(dd, u))
                dl = float(np.linalg.norm(dd))
                if app > e['contact_ratio'] * dist or (dist < e['contact_mm'] and dl > e['contact_move_mm']):
                    raise SystemExit(f'BUILD FAIL: {name} vertex {p} moves {dl:.3f} mm (approach {app:.3f}) at '
                                     f'{dist:.3f} mm from {n}')
                worst.append((app / max(dist, 1e-9), n))
    man['contact_worst_ratio'] = max(worst)[0] if worst else 0.0
    man['contact_ratio'] = e['contact_ratio']
    for name, (P, D, mv, M) in moved.items():
        o = s.objects[name]
        Dl = D @ np.linalg.inv(M[:3, :3]).T
        co = np.empty(len(o.data.vertices) * 3, np.float64)
        o.data.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) + Dl
        o.data.vertices.foreach_set('co', co.astype(np.float32).ravel())
        o.data.update()
        man['objects'][name] = dict(moved=int(mv.sum()), max_mm=float(np.linalg.norm(D, axis=1).max()),
                                    bbox=[P[mv].min(0).round(3).tolist(), P[mv].max(0).round(3).tolist()])
    np.savez(out_blend[:-6] + '_moved.npz', **{f'P_{n}': v[0][v[2]] for n, v in moved.items()},
             **{f'D_{n}': v[1][v[2]] for n, v in moved.items()}, **{f'i_{n}': np.flatnonzero(v[2]) for n, v in moved.items()})
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_blend, copy=True, compress=True)
    man['output'] = out_blend
    json.dump(man, open(out_blend[:-6] + '_build.json', 'w'), indent=1)
    print('BUILD', json.dumps(man['objects']))


def b_cam(s, name, mirror=False):
    """a camera at a registered photo pose (mirror: reflected across y = 0, image flipped left-right)"""
    import bpy
    from mathutils import Matrix, Quaternion
    d = json.load(open(os.path.join(CAMS, name + '.json')))
    cd = bpy.data.cameras.new('ws_' + name)
    co = bpy.data.objects.new('ws_' + name, cd)
    s.collection.objects.link(co)
    R = np.array(Quaternion(d['rotation_quat_wxyz']).to_matrix())
    L = np.array(d['location'], float)
    sx = d['shift_x']
    if mirror:
        S = np.diag([1.0, -1.0, 1.0])
        R = S @ R @ np.diag([-1.0, 1.0, 1.0])
        L = S @ L
        sx = -sx
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = L
    co.matrix_world = Matrix(M.tolist())
    cd.lens, cd.sensor_width, cd.sensor_fit = d['lens_mm'], d['sensor_width_mm'], 'HORIZONTAL'
    cd.shift_x, cd.shift_y = sx, d['shift_y']
    cd.clip_start, cd.clip_end = 1.0, 1e5
    return co, d


ID_VIEWS = ['silver-front-left', 'white-4', 'photo-front', 'green-side', 'silver-front-left~M', 'white-4~M', 'photo-front~M']


def b_ids(out, tag, views='', hide='', mat='', aa=''):
    """object-ID masks (flat OBJECT colour, critic encoding) at the registered photo cameras at native size and the
    mirrored silver/white-4 cameras -> work/ids_<tag>_<view>.png; plus an orthographic view along the glass normal
    at 0.01 mm/px in object IDs and in material IDs (frame band) -> work/ids_<tag>_ortho[_mat].png. hide: objects
    left out of the render (edging control); mat: also material IDs at the perspective views (_mat); aa: anti-aliasing
    of the perspective views (default: the scene's, as the corner instrument was calibrated; OFF for the edging check
    so no blended colour decodes as a wrong ID)"""
    import bpy
    from mathutils import Matrix
    s = bpy.context.scene
    for n in (hide.split(',') if hide else []):
        s.objects[n].hide_render = True
    s.timeline_markers.clear()
    s.render.engine = 'BLENDER_WORKBENCH'
    s.render.film_transparent = True
    sh = s.display.shading
    sh.light, sh.color_type = 'FLAT', 'OBJECT'
    sh.show_object_outline = sh.show_cavity = sh.show_shadows = False
    s.view_settings.view_transform = 'Standard'
    s.display_settings.display_device = 'sRGB'
    s.render.image_settings.file_format, s.render.image_settings.color_mode = 'PNG', 'RGBA'
    s.render.resolution_percentage = 100
    if aa:
        s.display.render_aa = aa
    idmap = {}
    for i, o in enumerate([o for o in bpy.data.objects if o.type == 'MESH']):
        k = i + 1
        o.color = ((k % 16) / 15.0, ((k // 16) % 16) / 15.0, 0.0, 1.0)
        idmap[o.name] = k
    os.makedirs(os.path.join(out, 'work'), exist_ok=True)
    json.dump(idmap, open(os.path.join(out, 'work', f'idmap_{tag}.json'), 'w'))
    if 'tub' in s.objects:
        np.save(os.path.join(out, 'work', f'tub_{tag}.npy'), b_world(s.objects['tub'])[0])
    for v in (views.split(',') if views else ID_VIEWS):
        if v.startswith('ortho'):
            continue
        co, d = b_cam(s, v.split('~')[0], v.endswith('~M'))
        s.camera = co
        s.render.resolution_x, s.render.resolution_y = d['width'], d['height']
        s.render.filepath = os.path.join(out, 'work', f'ids_{tag}_{v}.png')
        bpy.ops.render.render(write_still=True)
    matmap = {m.name: j + 1 for j, m in enumerate(bpy.data.materials)}
    json.dump(matmap, open(os.path.join(out, 'work', f'matmap_{tag}.json'), 'w'))
    if mat:
        for m in bpy.data.materials:
            k = matmap[m.name]
            m.diffuse_color = ((k % 16) / 15.0, ((k // 16) % 16) / 15.0, 0.0, 1.0)
        sh.color_type = 'MATERIAL'
        for v in (views.split(',') if views else ID_VIEWS):
            if v.startswith('ortho'):
                continue
            co, d = b_cam(s, v.split('~')[0], v.endswith('~M'))
            s.camera = co
            s.render.resolution_x, s.render.resolution_y = d['width'], d['height']
            s.render.filepath = os.path.join(out, 'work', f'ids_{tag}_{v}_mat.png')
            bpy.ops.render.render(write_still=True)
        sh.color_type = 'OBJECT'
    ov = [v for v in (views.split(',') if views else ['ortho', 'ortho~M']) if v.startswith('ortho')]
    if not ov:
        return
    g = CFG['ortho']
    s.display.render_aa = 'OFF'
    for v in ov:
        S = np.diag([1.0, -1.0, 1.0]) if v.endswith('~M') else np.eye(3)
        cd = bpy.data.cameras.new('ws_' + v)
        co = bpy.data.objects.new('ws_' + v, cd)
        s.collection.objects.link(co)
        n = S @ np.array(g['normal'], float)
        n /= np.linalg.norm(n)
        up = S @ np.array(g['up'], float)
        up -= up.dot(n) * n
        up /= np.linalg.norm(up)
        c = S @ np.array(g['centre'], float)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2] = np.cross(up, n), up, n
        M[:3, 3] = c + 200 * n
        co.matrix_world = Matrix(M.tolist())
        cd.type, cd.ortho_scale, cd.sensor_fit = 'ORTHO', g['scale_mm'], 'HORIZONTAL'
        cd.clip_start, cd.clip_end = 1.0, 1000.0
        s.camera = co
        s.render.resolution_x, s.render.resolution_y = g['px'][0], g['px'][1]
        sh.color_type = 'OBJECT'
        s.render.filepath = os.path.join(out, 'work', f'ids_{tag}_{v}.png')
        bpy.ops.render.render(write_still=True)
        for m in bpy.data.materials:
            k = matmap[m.name]
            m.diffuse_color = ((k % 16) / 15.0, ((k // 16) % 16) / 15.0, 0.0, 1.0)
        json.dump(dict(matmap=matmap, centre=c.tolist(), normal=n.tolist(), up=up.tolist(), right=M[:3, 0].tolist(),
                       mm_per_px=g['scale_mm'] / g['px'][0], px=g['px'], mirror=v.endswith('~M')),
                  open(os.path.join(out, 'work', f'ortho_{tag}{v[5:]}.json'), 'w'))
        sh.color_type = 'MATERIAL'
        s.render.filepath = os.path.join(out, 'work', f'ids_{tag}_{v}_mat.png')
        bpy.ops.render.render(write_still=True)
    log(out, f'ids {tag}')


def b_render(out, tag, frames='7,2,11', modes='paint,zebra'):
    """paint and zebra (matcap check_reflection_horizontal) at scene cameras 7, 2, 11 -> render/<tag>/"""
    import bpy
    s = bpy.context.scene
    frs = [int(x) for x in frames.split(',')]
    d = os.path.join(out, 'render', tag)
    os.makedirs(d, exist_ok=True)
    sh = s.display.shading
    for mode in modes.split(','):
        if mode == 'zebra':
            sh.light, sh.studio_light, sh.color_type = 'MATCAP', 'check_reflection_horizontal.exr', 'SINGLE'
            sh.single_color, sh.show_cavity, sh.show_object_outline = (0.8, 0.8, 0.8), False, False
            sh.show_xray = False
        else:
            sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
        for m in s.timeline_markers:
            if m.frame not in frs:
                continue
            s.frame_set(m.frame)
            s.camera = m.camera
            s.render.filepath = os.path.join(d, f'{mode}_{m.frame:02d}.png')
            bpy.ops.render.render(write_still=True)
    log(out, f'render {tag} -> {d}')


def b_sil(out, tag, moved_npz=''):
    """G-L1 silhouettes (all rendered objects flat white, AA 8) at scene cameras 1, 2, 3, 11 at 1500 x 930 ->
    work/sil_<tag>_f<f>.png; with moved_npz also the projection of every moved vertex and its mm per pixel"""
    import bpy
    s = bpy.context.scene
    g = CFG['gl1']
    s.render.engine = 'BLENDER_WORKBENCH'
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = g['res'][0], g['res'][1], 100
    sh = s.display.shading
    sh.light, sh.color_type, sh.single_color = 'FLAT', 'SINGLE', (1, 1, 1)
    sh.show_cavity = sh.show_object_outline = sh.show_shadows = False
    s.display.render_aa = g['aa']
    markers = {m.frame: m.camera for m in s.timeline_markers}
    W, H = g['res']
    P = None
    if moved_npz:
        z = np.load(moved_npz)
        # both the old and the new position of every moved vertex count as edited
        P = np.concatenate([np.r_[z[k], z[k] + z['D_' + k[2:]]] for k in z.files if k.startswith('P_')])
    for f in g['frames']:
        s.frame_set(f)
        cam = markers[f]
        s.camera = cam
        s.render.filepath = os.path.join(out, 'work', f'sil_{tag}_f{f}.png')
        bpy.ops.render.render(write_still=True)
        if P is not None:
            Mi = np.array(cam.matrix_world.inverted())
            Pc = P @ Mi[:3, :3].T + Mi[:3, 3]
            Kp = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=W, y=H))
            hc = np.c_[Pc, np.ones(len(Pc))] @ Kp.T
            u = (hc[:, 0] / hc[:, 3] + 1) / 2 * W
            v = (1 - (hc[:, 1] / hc[:, 3] + 1) / 2) * H
            fpx = Kp[0, 0] * W / 2
            np.save(os.path.join(out, 'work', f'proj_{tag}_f{f}.npy'), np.c_[u, v, -Pc[:, 2] / fpx].astype(np.float32))
    log(out, f'sil {tag}')


def b_gt(out, tag, ref_blend, moved_npz):
    """G-T: new triangle-triangle crossing pairs (by triangle index, candidate against input) between every packet
    object and every visible mesh near the edit, itself included; wall thickness of every moved vertex of every
    packet object - the gate is the panels G-T instrument (candidate wall along the input vertex normal, the same
    chord as the input wall), the wall along the candidate's own normal is reported beside it; new open edges;
    body non-manifold edges"""
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    z = np.load(moved_npz)
    names = [k[2:] for k in z.files if k.startswith('P_')]
    allP = np.concatenate([np.r_[z['P_' + n], z['P_' + n] + z['D_' + n]] for n in names])
    lo, hi = allP.min(0) - 1.0, allP.max(0) + 1.0

    def meshes(cand):
        res = {}
        for o in bpy.context.scene.objects:
            if o.type != 'MESH' or not o.visible_get():
                continue
            P, _ = b_world(o)
            P0 = P.copy()
            if cand and o.name in names:
                P0[z['i_' + o.name]] = z['P_' + o.name]
            tri = b_tris(o)
            inb = np.all((P0 >= lo) & (P0 <= hi), axis=1)
            sel = np.flatnonzero(inb[tri].any(1))
            if len(sel):
                res[o.name] = (P, sel, tri, P0)
        return res

    def pairs(ms):
        bv = {n: BVHTree.FromPolygons(P.tolist(), tri[sel].tolist(), epsilon=0.0) for n, (P, sel, tri, _) in ms.items()}
        c = {}
        for a in sorted(bv):
            for b in sorted(bv):
                if (a in names or b in names) and (a < b or a == b):
                    sa, sb = ms[a][1], ms[b][1]
                    c[f'{a}|{b}'] = {(int(sa[i]), int(sb[j])) for i, j in bv[a].overlap(bv[b])}
        return c

    def walls(ms, N0=None):
        out_ = {}
        for n in names:
            P, _, tri, P0 = ms[n]
            i = z['i_' + n]
            N = vnormals(P0 if N0 else P, tri)[i]
            out_[n] = wall_thickness(P, tri, i, N)
        return out_

    def edges(o):
        me = o.data
        ek = np.array([e.vertices[:] for e in me.edges], np.int64).reshape(-1, 2)
        cnt = np.zeros(len(ek), int)
        key = {tuple(sorted(e)): i for i, e in enumerate(ek.tolist())}
        for p in me.polygons:
            for e in p.edge_keys:
                cnt[key[tuple(sorted(e))]] += 1
        return int((cnt == 1).sum()), int((cnt != 2).sum())

    cand = meshes(True)
    c1, w1, w1o = pairs(cand), walls(cand, True), walls(cand)
    e1 = {n: edges(bpy.context.scene.objects[n]) for n in names}
    bpy.ops.wm.open_mainfile(filepath=ref_blend)
    ref = meshes(False)
    c0, w0 = pairs(ref), walls(ref)
    e0 = {n: edges(bpy.context.scene.objects[n]) for n in names}
    g = CFG['gt']
    new, new_at = {}, []
    for k in c1:
        d = c1[k] - c0.get(k, set())
        if d:
            new[k] = len(d)
            a, b = k.split('|')
            for ti, tj in sorted(d)[:5]:
                Pa, _, ta, _ = cand[a]
                new_at.append([k, *Pa[ta[ti]].mean(0).round(3).tolist()])
    thin, thin_own, thin_at = {}, {}, []
    for n in names:
        t0, t1, t1o = w0[n], w1[n], w1o[n]
        lim = np.minimum(g['thin_min_mm'], t0) - g['thin_tol_mm']
        m = t1 < lim
        thin[n] = int(m.sum())
        thin_own[n] = int((t1o < lim).sum())
        P = z['P_' + n]
        thin_at += [[n, *P[k].round(3).tolist(), round(float(t0[k]), 4), round(float(t1[k]), 4)]
                    for k in np.flatnonzero(m)[np.argsort((t1 - t0)[m])][:10]]
    open_new = {n: e1[n][0] - e0[n][0] for n in names if e1[n][0] > e0[n][0]}
    nonman = e1['body'][1] if 'body' in e1 else None
    res = dict(tag=tag, crossings_new=new, crossings_new_at=new_at,
               crossings_cand={k: len(v) for k, v in c1.items()}, crossings_ref={k: len(v) for k, v in c0.items()},
               thin_new=thin, thin_new_total=int(sum(thin.values())), thin_at=thin_at,
               thin_new_own_normal_report=thin_own, open_new=open_new, nonmanifold_body=nonman,
               nonmanifold_body_ref=e0['body'][1] if 'body' in e0 else None,
               thin_min={n: float(w1[n].min()) for n in names if len(w1[n])},
               thin_min_ref={n: float(w0[n].min()) for n in names if len(w0[n])})
    res['ok'] = bool(not new and res['thin_new_total'] == 0 and not open_new
                     and (nonman is None or nonman <= g['nonmanifold_max']))
    json.dump(res, open(os.path.join(out, 'work', f'gt_{tag}.json'), 'w'), indent=1)
    print('GT', json.dumps(dict(new=new, thin_new=thin, thin_own=thin_own, open_new=open_new, nonmanifold=nonman,
                                ok=res['ok'])))


def b_dump(out_npz, names=''):
    """world-space vertices, loop triangles and material slots of the packet objects (and named neighbours)"""
    import bpy
    s = bpy.context.scene
    if names == 'ALL':
        names = [o.name for o in s.objects if o.type == 'MESH']
    else:
        names = names.split(',') if names else CFG['edit']['objects'] + ['dlo_chrome', 'sail_base']
    d = {}
    for n in names:
        if n not in s.objects:
            continue
        o = s.objects[n]
        P, _ = b_world(o)
        me = o.data
        me.calc_loop_triangles()
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get('vertices', T)
        M = np.empty(len(me.loop_triangles), np.int32)
        me.loop_triangles.foreach_get('material_index', M)
        k = n.replace(' ', '_')
        d[f'V_{k}'], d[f'T_{k}'], d[f'M_{k}'] = P, T.reshape(-1, 3), M
        d[f'mats_{k}'] = np.array([m.name if m else '' for m in me.materials])
    np.savez_compressed(out_npz, **d)


# ------------------------------------------------------------------------------------------------ python3: instrument
def _srgb(x):
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def load_ids(path, kmax=255):
    """decode a flat ID render: the nearest ID colour within an L1 distance of 12 (8-bit) where alpha > 200
    (same acceptance as the critic's idtools.load_ids), else 0"""
    from PIL import Image
    im = np.asarray(Image.open(path).convert('RGBA')).astype(np.int16)
    lut = np.full((16, 16), 0, np.int16)
    k = np.arange(1, kmax + 1)
    cols = np.stack([_srgb((k % 16) / 15.0), _srgb(((k // 16) % 16) / 15.0)], 1) * 255
    # per channel nearest level, then check the full distance
    lv = _srgb(np.arange(16) / 15.0) * 255
    r = np.abs(im[..., 0:1] - lv[None, None, :]).argmin(-1)
    g = np.abs(im[..., 1:2] - lv[None, None, :]).argmin(-1)
    ids = (r + 16 * g).astype(np.int16)
    d = np.abs(im[..., 0] - lv[r]) + np.abs(im[..., 1] - lv[g]) + np.abs(im[..., 2])
    ids[(d >= 12) | (im[..., 3] <= 200)] = 0
    return ids


def _quat_R(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


class Cam:
    """registered photo camera (same projection as the critic's proj.py); mirror: the camera reflected across
    y = 0, whose image is the left-right flip of this camera's image of the reflected scene"""

    def __init__(self, name, mirror=False):
        d = json.load(open(os.path.join(CAMS, name + '.json')))
        self.name, self.mirror = name + ('~M' if mirror else ''), mirror
        self.R, self.loc = _quat_R(d['rotation_quat_wxyz']), np.array(d['location'], float)
        self.k = d['lens_mm'] / d['sensor_width_mm']
        self.sx, self.sy, self.W, self.H = d['shift_x'], d['shift_y'], d['width'], d['height']

    def project(self, P):
        P = np.asarray(P, float).reshape(-1, 3).copy()
        if self.mirror:
            P[:, 1] *= -1
        pc = (P - self.loc) @ self.R
        x, y = pc[:, 0] / -pc[:, 2], pc[:, 1] / -pc[:, 2]
        u = self.W * (0.5 - self.sx + x * self.k)
        v = self.H * 0.5 - self.W * (y * self.k - self.sy)
        if self.mirror:
            u = self.W - u
        return np.c_[u, v], -pc[:, 2]

    def pxmm(self, depth):
        return depth / (self.k * self.W)


def _tls(P):
    c = P.mean(0)
    return c, np.linalg.svd(P - c)[2][0]


def _inter(l1, l2):
    (c1, d1), (c2, d2) = l1, l2
    t = np.linalg.solve(np.array([d1, -d2]).T, c2 - c1)
    return c1 + t[0] * d1


def corner_uv(fill, wip, cn, guess, it=40):
    """aperture corner: intersection of TLS lines through the A-post outer edge (outer fill column per row, rows
    g..g+L away from the corner) and the base/header edge (lowest/highest fill row per column, columns h..h+M towards
    the screen centre); windows move with the estimate to a fixed point. Left corners as seen in front views (A-post
    edge = max column); right corners use the min column."""
    g, L, h, M = CFG['instrument']['window']
    top = cn in ('TL', 'TR')
    side = 'max' if cn in ('BL', 'TL') else 'min'
    cdir = -1 if cn in ('BL', 'TL') else 1
    u0, v0 = guess
    H, W = fill.shape
    for _ in range(it):
        ui, vi = int(round(u0)), int(round(v0))
        rows = range(vi + g, vi + g + L + 1) if top else range(vi - g - L, vi - g + 1)
        A = []
        for v in rows:
            lo, hi = max(0, ui - 200), min(W, ui + 200)
            r = np.flatnonzero(fill[v, lo:hi])
            if not len(r):
                continue
            u = lo + (r.max() if side == 'max' else r.min())
            if wip[v, u - 1:u + 2].any():
                continue
            A.append((u, v))
        cols = range(ui - h - M, ui - h + 1) if cdir < 0 else range(ui + h, ui + h + M + 1)
        B = []
        for u in cols:
            lo, hi = max(0, vi - 200), min(H, vi + 200)
            r = np.flatnonzero(fill[lo:hi, u])
            if not len(r):
                continue
            v = lo + (r.min() if top else r.max())
            if wip[v - 1:v + 2, u].any():
                continue
            B.append((u, v))
        if len(A) < 8 or len(B) < 8:
            raise RuntimeError(f'{cn}: too few edge points ({len(A)}, {len(B)})')
        c = _inter(_tls(np.array(A, float) + 0.5), _tls(np.array(B, float) + 0.5))
        done = np.hypot(c[0] - u0, c[1] - v0) < 0.01
        u0, v0 = c
        if done:
            break
    return np.array([u0, v0])


def fill_of(ids, idmap, seed):
    from scipy import ndimage as ndi
    cand = (ids == idmap['front surround']) | (ids == idmap['tub'])
    cand = ndi.binary_closing(cand, iterations=2)
    lab, _ = ndi.label(cand)
    k = lab[seed[1], seed[0]]
    if k == 0:
        raise RuntimeError('seed not in the screen fill')
    wip = ndi.binary_dilation((ids == idmap['wiper_l']) | (ids == idmap['wiper_r']), iterations=4)
    return lab == k, wip


def triangulate(obs, P0):
    P = np.array(P0, float)
    for _ in range(50):
        J, r = [], []
        for cam, uv in obs:
            p0 = cam.project(P)[0][0]
            Jc = np.zeros((2, 3))
            for i in range(3):
                e = np.zeros(3)
                e[i] = 1e-4
                Jc[:, i] = (cam.project(P + e)[0][0] - p0) / 1e-4
            J.append(Jc)
            r.append(np.asarray(uv) - p0)
        d = np.linalg.lstsq(np.vstack(J), np.concatenate(r), rcond=None)[0]
        P += d
        if np.linalg.norm(d) < 1e-9:
            break
    return P


# views in which each corner is measured (mirrored views: flipped, measured as the left corner, triangulated with
# the source camera, y negated); BL is hidden by the wiper pivot in photo-front
MEAS = {'silver-front-left': ('BL', 'TL'), 'white-4': ('BL', 'TL'), 'photo-front': ('TL', 'BR', 'TR'),
        'silver-front-left~M': ('BL', 'TL'), 'white-4~M': ('BL', 'TL'), 'photo-front~M': ('TL',)}
# same-definition triangulation (ws1 targets.json): base corners from silver + white-4, top corners from all three
TRI = {'BL': ('silver-front-left', 'white-4'), 'TL': ('silver-front-left', 'white-4', 'photo-front')}


def measure_corners(work, tag):
    """per-view aperture corners (raw), the critic-calibrated uv (raw + critic RQ81 uv - this instrument's RQ81 uv),
    image residuals to the photo corners in mm (pxmm at the target depth), same-definition triangulated corners and
    widths"""
    I = CFG['instrument']
    im = json.load(open(os.path.join(work, f'idmap_{tag}.json')))
    uv = {}
    for view, cns in MEAS.items():
        ids = load_ids(os.path.join(work, f'ids_{tag}_{view}.png'))
        if view.endswith('~M'):
            ids = ids[:, ::-1]
        fill, wip = fill_of(ids, im, I['seeds'][view.split('~')[0]])
        base = view.split('~')[0]
        for cn in cns:
            g = I['critic_rq81_uv'].get(cn, {}).get(base) or I['photo_uv'][cn][base]
            uv[f'{cn}@{view}'] = corner_uv(fill, wip, cn, g)
    off = {}
    for k in uv:
        cn, view = k.split('@')
        base = view.split('~')[0]
        crit, mine = I['critic_rq81_uv'].get(cn, {}).get(base), I['my_rq81_uv'].get(f'{cn}@{base}')
        off[k] = (np.array(crit) - np.array(mine)) if (crit is not None and mine is not None) else np.zeros(2)
    cal = {k: uv[k] + off[k] for k in uv}
    res = {}
    for cn, views in I['photo_uv'].items():
        T = np.array(CFG['corners'][cn.replace('R', 'L')]['target'], float) * ([1, -1, 1] if cn[1] == 'R' else 1)
        for view, ph in views.items():
            cam = Cam(view)
            pm = cam.pxmm(cam.project(T)[1][0])
            k = f'{cn}@{view}'
            res[k] = dict(cal_mm=float(np.hypot(*(cal[k] - ph)) * pm), raw_mm=float(np.hypot(*(uv[k] - ph)) * pm),
                          calibrated=bool(np.any(off[k] != 0)), uv=uv[k].round(2).tolist(), cal_uv=cal[k].round(2).tolist(),
                          photo_uv=list(ph), d_cal_px=(cal[k] - ph).round(2).tolist())
    tri = {}
    for cn, views in TRI.items():
        P0 = CFG['corners'][cn]['c0']
        L = triangulate([(Cam(v), cal[f'{cn}@{v}']) for v in views], P0)
        R = triangulate([(Cam(v), cal[f'{cn}@{v}~M']) for v in views], P0) * [1, -1, 1]
        tri[cn], tri[cn.replace('L', 'R')] = L.round(4).tolist(), R.round(4).tolist()
    widths = dict(base=abs(tri['BL'][1]) + abs(tri['BR'][1]), top=abs(tri['TL'][1]) + abs(tri['TR'][1]))
    return dict(uv={k: v.round(2).tolist() for k, v in uv.items()}, res=res, tri=tri, widths=widths)


def glass_pitch(work, tag):
    """glass-plane pitch: angle (deg) of the TLS plane through the windscreen glass vertices (tub, |y| < 15, between
    the base and header) to the horizontal, in the x-z plane"""
    V = np.load(os.path.join(work, f'tub_{tag}.npy'))
    m = (np.abs(V[:, 1]) < 15) & (V[:, 0] > -27) & (V[:, 0] < -16)
    c, n = V[m].mean(0), np.linalg.svd(V[m] - V[m].mean(0))[2][2]
    return float(np.degrees(np.arctan2(abs(n[0]), abs(n[2])))), int(m.sum())


# ------------------------------------------------------------------------------------------------ python3: frame band
def _band_view(work, tag, view):
    """ortho frame, inner glass (largest tub Recess component) and front-surround Graphite masks of one ortho view"""
    from scipy import ndimage as ndi
    o = json.load(open(os.path.join(work, f'ortho_{tag}{view[5:]}.json')))
    im = json.load(open(os.path.join(work, f'idmap_{tag}.json')))
    mat = load_ids(os.path.join(work, f'ids_{tag}_{view}_mat.png'))
    obj = load_ids(os.path.join(work, f'ids_{tag}_{view}.png'))
    glass = (obj == im['tub']) & (mat == o['matmap']['Recess'])
    lab, _ = ndi.label(glass)
    glass = lab == np.bincount(lab.ravel())[1:].argmax() + 1
    # the visible dark band: Graphite of any object (the body's own Graphite edge shows through at the bead's foot)
    gr = (mat == o['matmap']['Graphite']) & (obj != im['wiper_l']) & (obj != im['wiper_r'])
    if o.get('mirror'):
        # mirrored view: its right axis is the reflection of the left view's left; flip so both read the same way
        glass, gr = glass[:, ::-1], gr[:, ::-1]
        o = dict(o, right=(-np.array(o['right'])).tolist())
    return o, glass, gr


def _plane(o, P):
    """model points -> ortho plane coordinates (mm; x along the view's right, y along its up)"""
    d = np.asarray(P, float).reshape(-1, 3) - np.array(o['centre'])
    return np.c_[d @ np.array(o['right']), d @ np.array(o['up'])]


def _gsmooth(v, ell, sigma, mask=None):
    """Gaussian smoothing of v over arclength ell (only samples where mask), evaluated at every ell"""
    m = np.ones(len(v), bool) if mask is None else mask
    out = np.empty(len(v))
    for i0 in range(0, len(v), 2000):
        e = ell[i0:i0 + 2000, None]
        k = np.exp(-0.5 * ((e - ell[None, m]) / sigma) ** 2)
        out[i0:i0 + 2000] = (k * v[None, m]).sum(1) / np.maximum(k.sum(1), 1e-12)
    return out


def band_contour(work, tag, view):
    """the bead's inner edge in one ortho view: glass boundary pixels next to front-surround Graphite, ordered from
    the base corner up the A-post and along the header; per point the band width (EDT across the Graphite to the first
    pixel that is neither Graphite nor inner glass, minus one pixel), the inward unit normal and the arclength.
    Segments: 0 base side of BL, 1 A-post, 2 header (corner zones of 1.5 mm around the ruled corners are flagged)"""
    from scipy import ndimage as ndi
    o, glass, gr = _band_view(work, tag, view)
    H, W = glass.shape
    mmpp = o['mm_per_px']
    other = ~(glass | gr)
    d_other = ndi.distance_transform_edt(~other)
    edge = glass & ~ndi.binary_erosion(glass) & ndi.binary_dilation(gr, structure=np.ones((3, 3), bool))
    edge[:6], edge[-6:], edge[:, :6], edge[:, -6:] = False, False, False, False
    vv, uu = np.nonzero(edge)
    xy = np.c_[(uu + 0.5 - W / 2) * mmpp, (H / 2 - vv - 0.5) * mmpp]
    w = (d_other[vv, uu] - 1.0) * mmpp
    S = np.diag([1.0, -1.0, 1.0]) if o.get('mirror') else np.eye(3)
    TL = _plane(o, S @ np.array(CFG['corners']['TL']['target'], float))[0]
    BL = _plane(o, S @ np.array(CFG['corners']['BL']['target'], float))[0]
    ctr = (TL + BL) / 2 - np.array([6.0, 0.0])
    ang = np.arctan2(xy[:, 1] - ctr[1], xy[:, 0] - ctr[0])
    keep = (ang > np.radians(-75)) & (ang < np.radians(150))
    xy, w, ang = xy[keep], w[keep], ang[keep]
    k = np.argsort(ang)
    xy, w, ang = xy[k], w[k], ang[k]
    # smooth the pixel staircase along the order, then arclength
    idx = np.arange(len(xy), dtype=float)
    xs = np.c_[_gsmooth(xy[:, 0], idx, 4.0), _gsmooth(xy[:, 1], idx, 4.0)]
    ell = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xs, axis=0), axis=1))])
    t = np.gradient(xs, ell, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    nin = np.c_[-t[:, 1], t[:, 0]]
    flip = np.sign(((ctr - xs) * nin).sum(1))
    nin *= np.where(flip == 0, 1, flip)[:, None]
    ang_BL, ang_TL = [np.arctan2(p[1] - ctr[1], p[0] - ctr[0]) for p in (BL, TL)]
    seg = np.where(ang < ang_BL, 0, np.where(ang <= ang_TL, 1, 2))
    near = (np.linalg.norm(xs - TL, axis=1) < 1.5) | (np.linalg.norm(xs - BL, axis=1) < 1.5)
    # the header ends at the screen centre line y = 0 (beyond it the view sees the other side)
    yw = np.array(o['centre'])[1] + xs[:, 0] * o['right'][1] + xs[:, 1] * o['up'][1]
    seg = np.where((seg == 2) & (np.sign(yw) != np.sign(o['centre'][1])), 3, seg)
    return dict(xy=xs, w=w, nin=nin, ell=ell, seg=seg, near=near, TL=TL, BL=BL, o=o)


def band_stations(c, step=0.5):
    """per 0.5 mm station (arclength) of the A-post and header: median band width, excluding the corner zones"""
    out = {}
    for name, sg in (('apost', 1), ('header', 2)):
        m = (c['seg'] == sg) & ~c['near']
        if not m.any():
            out[name] = []
            continue
        e, w = c['ell'][m], c['w'][m]
        st = []
        for e0 in np.arange(e.min(), e.max(), step):
            q = (e >= e0) & (e < e0 + step)
            if q.sum() >= 10:
                st.append((float(e0 + step / 2), float(np.median(w[q])), int(q.sum())))
        out[name] = st
    return out


def band_measure(work, tag):
    """frame band gate values: per side and segment the station medians (min, median, max, count)"""
    res = {}
    for view, side in (('ortho', 'L'), ('ortho~M', 'R')):
        c = band_contour(work, tag, view)
        st = band_stations(c)
        for name, v in st.items():
            ws = np.array([x[1] for x in v]) if v else np.array([np.nan])
            res[f'{name}_{side}'] = dict(min=float(np.min(ws)), median=float(np.median(ws)), max=float(np.max(ws)),
                                         stations=len(v), per_station=[[round(a, 2), round(b, 4)] for a, b, _ in v])
    return res


def band_plan(work, tag, out_npz):
    """widening plan from a build's ortho renders: per inner-edge point the in-plane inward move delta (mm) that brings
    the station width to the target (A-post apost_mm, header header_mm; a negative delta narrows), smoothed along the edge, interpolated through
    the top corner zone and ramped to zero across the base corner zone; saved per side with its ortho frame"""
    B = CFG['band']
    d = {}
    for view, side in (('ortho', 'L'), ('ortho~M', 'R')):
        c = band_contour(work, tag, view)
        ell, seg, near = c['ell'], c['seg'], c['near']
        st = band_stations(c)
        tgt = {'apost': B['apost_mm'], 'header': B['header_mm']}
        # per edge point (outside the corner zones): width lightly smoothed along the edge -> delta; the corner zones
        # are interpolated between their neighbours
        lo = {'apost': 0.0, 'header': -B['narrow_max_mm']}
        live = np.zeros(len(ell), bool)
        dpt = np.zeros(len(ell))
        for n, sg in (('apost', 1), ('header', 2)):
            m = (seg == sg) & ~near
            ws_ = _gsmooth(c['w'], ell, B['width_smooth_mm'], m)
            dpt[m] = np.maximum(lo[n], tgt[n] - ws_[m])
            live |= m
        delta = np.interp(ell, ell[live], dpt[live])
        delta = _gsmooth(delta, ell, B['smooth_mm'])
        # base corner: ramp from the first A-post station down to zero at the contour point nearest BL
        a0 = min(x[0] for x in st['apost']) - 0.25
        eBL = ell[np.argmin(np.linalg.norm(c['xy'] - c['BL'], axis=1))]
        delta *= ramp((ell - eBL) / max(a0 - eBL, 1e-6), CFG['field'].get('ramp_r', 0.3))
        delta[seg == 0] = 0.0
        w = _gsmooth(c['w'], ell, B['smooth_mm'])
        o = c['o']
        d.update({f'{side}_xy': c['xy'], f'{side}_nin': c['nin'], f'{side}_delta': delta, f'{side}_w': w, f'{side}_ell': ell,
                  f'{side}_frame': np.array([o['centre'], o['right'], o['up'], o['normal']], float)})
    np.savez(out_npz, **d)
    return d


# ------------------------------------------------------------------------------------------------ python3: header, A-post, edging
def _gray(photo_dir, view):
    from PIL import Image
    from scipy import ndimage as ndi
    for ext in ('png', 'jpg'):
        p = os.path.join(photo_dir, f'{view}.{ext}')
        if os.path.exists(p):
            return ndi.gaussian_filter(np.asarray(Image.open(p).convert('L')).astype(float), 1.5)
    raise FileNotFoundError(f'photo {view} not in {photo_dir}')


def _view_ids(work, tag, view):
    im = json.load(open(os.path.join(work, f'idmap_{tag}.json')))
    ids = load_ids(os.path.join(work, f'ids_{tag}_{view}.png'))
    return (ids[:, ::-1] if view.endswith('~M') else ids), im


def _fill(work, tag, view):
    ids, im = _view_ids(work, tag, view)
    b = view.split('~')[0]
    return fill_of(ids, im, CFG['instrument']['seeds'].get(b) or CFG['apost']['seeds'][b])


def _target(cn):
    T = np.array(CFG['corners'][cn.replace('R', 'L')]['target'], float)
    return T * ([1, -1, 1] if cn[1] == 'R' else 1)


def header_eval(work, tag, ref, photo_dir):
    """A5 header gate per camera (see CFG['header'])"""
    H = CFG['header']
    res = dict(tag=tag, ref=ref, views={}, ok=True)
    for view, ur in H['ur'].items():
        cam = Cam(view)
        uvc, dep = cam.project(H['centre'])
        pm = cam.pxmm(dep[0])
        fb, fc = _fill(work, ref, view)[0], _fill(work, tag, view)[0]
        cols = np.arange(ur[0], ur[1] + 1)

        def top(f):
            v = np.full(len(cols), np.nan)
            for i, u in enumerate(cols):
                r = np.flatnonzero(f[:, u])
                if len(r):
                    v[i] = r.min()
            return v
        vb, vc = top(fb), top(fc)
        gs, half = _gray(photo_dir, view), H['half'][view]
        vp = np.full(len(cols), np.nan)
        for i, u in enumerate(cols):
            if np.isfinite(vb[i]):
                v = int(vb[i])
                vp[i] = v - half + int(np.argmax(-np.gradient(gs[v - half:v + half + 1, u])))
        rb, rc = (vb - vp) * pm, (vc - vp) * pm
        ok_ = np.isfinite(rb) & np.isfinite(rc)
        worse = np.abs(rc[ok_]) - np.abs(rb[ok_])
        k = np.abs(cols - uvc[0, 0]) <= 5
        dcen = float(np.nanmean(vc[k] - vb[k]) * pm)
        w = int(np.argmax(worse))
        row = dict(mm_per_px=pm, columns=int(ok_.sum()), worse_max_mm=float(worse.max()), worse_at_u=int(cols[ok_][w]),
                   moved_max_mm=float(np.nanmax(np.abs(vc - vb)) * pm), centre_u=float(uvc[0, 0]), centre_delta_mm=dcen,
                   res_ref_median_mm=float(np.median(rb[ok_])), res_cand_median_mm=float(np.median(rc[ok_])),
                   res_ref_centre_mm=float(np.nanmean(rb[k])), res_cand_centre_mm=float(np.nanmean(rc[k])))
        row['ok'] = bool(row['worse_max_mm'] <= H['worse_mm'] and abs(dcen) <= H['centre_mm'])
        res['views'][view] = row
        res['ok'] &= row['ok']
    json.dump(res, open(os.path.join(work, f'header_{tag}.json'), 'w'), indent=1)
    return res


def apost_eval(work, tag, ref, photo_dir):
    """A5 A-post outer edge per camera and side: no row more than worse_mm worse than the input (see CFG['apost'])"""
    A = CFG['apost']
    res = dict(tag=tag, ref=ref, views={}, ok=True)
    for view, sides in A['views'].items():
        cam = Cam(view)
        gs = _gray(photo_dir, view)
        fb, wb = _fill(work, ref, view)
        fc, wc = _fill(work, tag, view)
        H_, W_ = fb.shape
        for side in sides:
            top, bot = _target('T' + side), _target('B' + side)
            (ut, vt), (ub, vb_) = cam.project(np.r_[[top], [bot]])[0]
            dep = cam.project(np.r_[[top], [bot]])[1]
            mt, mb = A['margin_mm'] / cam.pxmm(dep[0]), A['margin_mm'] / cam.pxmm(dep[1])
            mx = 'max' if side == 'L' else 'min'
            rows = np.arange(int(np.ceil(vt + mt)), int(np.floor(vb_ - mb)) + 1)
            out_ = []
            for v in rows:
                if not (0 <= v < H_):
                    continue
                uu = ut + (ub - ut) * (v - vt) / (vb_ - vt)
                lo, hi = max(0, int(uu) - 200), min(W_, int(uu) + 200)
                e = []
                for f, wp in ((fb, wb), (fc, wc)):
                    r = np.flatnonzero(f[v, lo:hi])
                    if not len(r):
                        break
                    u = lo + (r.max() if mx == 'max' else r.min())
                    if wp[v, max(0, u - 2):u + 3].any():
                        break
                    e.append(u)
                if len(e) < 2:
                    continue
                h = A['half']
                seg = gs[v, e[0] - h:e[0] + h + 1]
                if len(seg) < 2 * h + 1:
                    continue
                pm = cam.pxmm(dep[0] + (dep[1] - dep[0]) * (v - vt) / (vb_ - vt))
                up = e[0] - h + int(np.argmax(np.abs(np.gradient(seg))))
                out_.append((v, e[0], e[1], up, pm))
            if not out_:
                res['views'][f'{view}:{side}'] = dict(rows=0, ok=False)
                res['ok'] = False
                continue
            a = np.array(out_, float)
            sgn = 1.0 if mx == 'max' else -1.0
            rb, rc = (a[:, 3] - a[:, 1]) * a[:, 4] * sgn, (a[:, 3] - a[:, 2]) * a[:, 4] * sgn
            worse = np.abs(rc) - np.abs(rb)
            w = int(np.argmax(worse))
            mb, mc = float(np.median(rb)), float(np.median(rc))
            # distance (mm) of each worse-than-limit row from the nearer corner target along the image A-post
            dc = np.minimum(np.abs(a[:, 0] - vt), np.abs(a[:, 0] - vb_)) * a[:, 4] / max(abs(vb_ - vt), 1) * np.hypot(ub - ut, vb_ - vt)
            bad = worse > A['worse_mm']
            row = dict(rows=len(a), v_range=[int(a[0, 0]), int(a[-1, 0])], worse_max_mm=float(worse.max()),
                       median_worse_mm=abs(mc) - abs(mb), rows_worse=int(bad.sum()),
                       rows_worse_max_from_corner_mm=float(dc[bad].max()) if bad.any() else 0.0,
                       worse_at_v=int(a[w, 0]), moved_max_mm=float(np.abs(a[:, 2] - a[:, 1]).max() * a[:, 4].max()),
                       photo_minus_model_outboard_ref_median_mm=float(np.median(rb)),
                       photo_minus_model_outboard_cand_median_mm=float(np.median(rc)))
            row['ok_median'] = bool(row['median_worse_mm'] <= A['worse_mm'])
            row['ok'] = bool(row['worse_max_mm'] <= A['worse_mm'])
            res['views'][f'{view}:{side}'] = row
            res['ok'] &= row['ok']
    json.dump(res, open(os.path.join(work, f'apost_{tag}.json'), 'w'), indent=1)
    return res


def edging_measure(work, tag):
    """per view and corner: holes (background - alpha < 128 - inside the filled silhouette) and the exposed glass
    edge (glass-boundary neighbours that are background, or a surface that is neither a dark trim nor a wiper) within
    r_mm of the projected corner target. Anti-aliased mixed pixels (no clean ID, opaque) are stepped over (up to 3 px
    along the same direction) so object borders do not count as background"""
    from PIL import Image
    from scipy import ndimage as ndi
    E = CFG['edging']
    out_ = {}
    for view in E['views']:
        path = os.path.join(work, f'ids_{tag}_{view}.png')
        ids = load_ids(path)
        bg = np.asarray(Image.open(path).convert('RGBA'))[..., 3] < 128
        im = json.load(open(os.path.join(work, f'idmap_{tag}.json')))
        cam = Cam(view.split('~')[0], view.endswith('~M'))
        holes = ndi.binary_fill_holes(~bg) & bg
        mm = json.load(open(os.path.join(work, f'matmap_{tag}.json')))
        mids = load_ids(os.path.join(work, f'ids_{tag}_{view}_mat.png'))
        glass = ids == im['tub']
        dark = np.isin(mids, [mm[n] for n in E['dark_materials'] if n in mm])
        wip = np.isin(ids, [im[n] for n in E['wipers'] if n in im])
        mixed = ((ids == 0) | (mids == 0)) & ~bg
        H_, W_ = ids.shape
        for cn in ('BL', 'BR', 'TL', 'TR'):
            uv, dep = cam.project(_target(cn))
            u, v = uv[0]
            if not (0 <= u < W_ and 0 <= v < H_):
                continue
            r = E['r_mm'] / cam.pxmm(dep[0])
            y0, y1, x0, x1 = int(max(0, v - r - 2)), int(min(H_, v + r + 3)), int(max(0, u - r - 2)), int(min(W_, u + r + 3))
            yy, xx = np.mgrid[y0:y1, x0:x1]
            disc = (xx + 0.5 - u) ** 2 + (yy + 0.5 - v) ** 2 <= r * r
            g = glass[y0:y1, x0:x1]
            if g[disc].sum() < 20:
                continue
            exp_bg = exp_other = edge = 0
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                y1_, x1_ = np.clip(yy + dy, 0, H_ - 1), np.clip(xx + dx, 0, W_ - 1)
                b = g & disc & ~glass[y1_, x1_]
                ys, xs = y1_[b], x1_[b]
                for _ in range(3):
                    m = mixed[ys, xs]
                    ys = np.where(m, np.clip(ys + dy, 0, H_ - 1), ys)
                    xs = np.where(m, np.clip(xs + dx, 0, W_ - 1), xs)
                clean = ~mixed[ys, xs] & ~glass[ys, xs]
                edge += int(clean.sum())
                exp_bg += int((clean & bg[ys, xs]).sum())
                exp_other += int((clean & ~bg[ys, xs] & ~dark[ys, xs] & ~wip[ys, xs]).sum())
            out_[f'{cn}@{view}'] = dict(holes=int(holes[y0:y1, x0:x1][disc].sum()), exposed_bg=exp_bg,
                                        exposed_other=exp_other, glass_edge=edge, dark_px=int(dark[y0:y1, x0:x1][disc].sum()),
                                        glass_px=int(g[disc].sum()), r_px=round(float(r), 1))
    return out_


def edging_eval(work, tag, ref):
    E = CFG['edging']
    a, b = edging_measure(work, ref), edging_measure(work, tag)
    res = dict(tag=tag, ref=ref, corners={}, ok=True)
    for k in a:
        if k not in b:
            res['corners'][k] = dict(ok=False, missing=True)
            res['ok'] = False
            continue
        row = dict(ref=a[k], cand=b[k])
        row['ok'] = bool(b[k]['holes'] <= a[k]['holes'] + E['tol_px'] and b[k]['exposed_bg'] <= a[k]['exposed_bg'] + E['tol_px']
                         and b[k]['exposed_other'] <= a[k]['exposed_other'] + E['tol_px'])
        res['corners'][k] = row
        res['ok'] &= row['ok']
    json.dump(res, open(os.path.join(work, f'edging_{tag}.json'), 'w'), indent=1)
    return res


# ------------------------------------------------------------------------------------------------ python3: G-L1, identity
def _iso(path, shift=0):
    """sub-pixel 0.5 alpha iso points (linear interpolation between horizontally and vertically adjacent pixels)"""
    from PIL import Image
    a = np.asarray(Image.open(path))[..., 3].astype(float) / 255.0
    if shift:
        a = np.roll(a, shift, axis=1)
    pts = []
    for ax in (1, 0):
        a0 = a[:, :-1] if ax == 1 else a[:-1, :]
        a1 = a[:, 1:] if ax == 1 else a[1:, :]
        k = (a0 - 0.5) * (a1 - 0.5) < 0
        y, x = np.nonzero(k)
        t = (0.5 - a0[k]) / (a1[k] - a0[k])
        pts.append(np.c_[x + t + 0.5, y + 0.5] if ax == 1 else np.c_[x + 0.5, y + t + 0.5])
    return np.vstack(pts)


def gl1_eval(work, tag, ref, shift_px=0, name=None):
    """G-L1: two-sided silhouette distance candidate vs the input at scene cams 1, 2, 3, 11. Outside the edited
    projection dilated dilate_px: p99 <= out_p99_px and max <= out_max_px; inside: max <= in_max_mm"""
    from scipy.spatial import cKDTree
    from scipy import ndimage
    g = CFG['gl1']
    W, H = g['res']
    res = dict(tag=tag, ref=ref, shift_px=shift_px, frames={}, ok=True)
    for f in g['frames']:
        A = _iso(os.path.join(work, f'sil_{tag}_f{f}.png'), int(shift_px))
        B = _iso(os.path.join(work, f'sil_{ref}_f{f}.png'))
        pr = np.load(os.path.join(work, f'proj_{tag}_f{f}.npy'))
        m = np.zeros((H, W), bool)
        inb = (pr[:, 0] >= 0) & (pr[:, 0] < W) & (pr[:, 1] >= 0) & (pr[:, 1] < H)
        m[pr[inb, 1].astype(int), pr[inb, 0].astype(int)] = True
        m = ndimage.binary_dilation(m, iterations=int(g['dilate_px']))
        tp = cKDTree(pr[inb, :2]) if inb.any() else None
        P = np.vstack([A, B])
        d = np.r_[cKDTree(B).query(A)[0], cKDTree(A).query(B)[0]]
        ins = m[np.clip(P[:, 1].astype(int), 0, H - 1), np.clip(P[:, 0].astype(int), 0, W - 1)]
        o = d[~ins]
        row = dict(points=int(len(d)), inside_points=int(ins.sum()),
                   out_p99_px=float(np.percentile(o, 99)) if len(o) else 0.0, out_max_px=float(o.max()) if len(o) else 0.0)
        if ins.any() and tp is not None:
            mm = d[ins] * pr[inb, 2][tp.query(P[ins])[1]]
            row['in_max_mm'] = float(mm.max())
        else:
            row['in_max_mm'] = 0.0
        row['ok'] = bool(row['out_p99_px'] <= g['out_p99_px'] and row['out_max_px'] <= g['out_max_px']
                         and row['in_max_mm'] <= g['in_max_mm'])
        res['frames'][str(f)] = row
        res['ok'] &= row['ok']
    json.dump(res, open(os.path.join(work, f'gl1_{name or tag}.json'), 'w'), indent=1)
    return res


def ident_eval(work, tag, ref):
    """outside-region identity: every non-packet mesh bit-identical (vertices, triangles, material slots and indices);
    packet meshes keep their topology and move only aft of the bonnet rear shut, at x >= x_min and off the wing;
    two-way deviation outside the edit region (must be <= 0.30 mm by A6.2; here it must be exactly 0)"""
    e = CFG['edit']
    A, B = np.load(os.path.join(work, f'dump_{ref}.npz')), np.load(os.path.join(work, f'dump_{tag}.npz'))
    names = sorted({k[2:] for k in A.files if k.startswith('V_')})
    res = dict(tag=tag, ref=ref, objects=len(names), identical=[], changed={}, problems=[])
    for n in names:
        if 'V_' + n not in B.files:
            res['problems'].append(f'{n} missing')
            continue
        same_topo = all(np.array_equal(A[p + n], B[p + n]) for p in ('T_', 'M_', 'mats_'))
        Va, Vb = A['V_' + n], B['V_' + n]
        if Va.shape == Vb.shape and same_topo and np.array_equal(Va.view(np.uint8), Vb.view(np.uint8)):
            res['identical'].append(n)
            continue
        if n.replace('_', ' ') not in e['objects'] and n not in e['objects']:
            res['problems'].append(f'{n} changed but not a packet object')
            continue
        if not same_topo or Va.shape != Vb.shape:
            res['problems'].append(f'{n} topology/material changed')
            continue
        dv = np.linalg.norm(Vb - Va, axis=1)
        mv = dv > 0
        P = Va[mv]
        bad = (P[:, 0] < e['x_min']) | (P[:, 0] < shut_x(np.abs(P[:, 1]))) | ((P[:, 0] < e['wing_x']) & (np.abs(P[:, 1]) > e['wing_y']))
        res['changed'][n] = dict(moved=int(mv.sum()), max_mm=float(dv.max()), outside_region_moved=int(bad.sum()),
                                 outside_region_dev_mm=float(dv[mv][bad].max()) if bad.any() else 0.0,
                                 bbox=[P.min(0).round(3).tolist(), P.max(0).round(3).tolist()])
        if bad.any():
            res['problems'].append(f'{n}: {int(bad.sum())} vertices moved outside the region')
    res['outside_dev_mm'] = max([0.0] + [c['outside_region_dev_mm'] for c in res['changed'].values()])
    res['ok'] = not res['problems']
    json.dump(res, open(os.path.join(work, f'ident_{tag}.json'), 'w'), indent=1)
    return res


# ------------------------------------------------------------------------------------------------ python3: driver
PERSP = 'silver-front-left,white-4,photo-front,silver-front-left~M,white-4~M,photo-front~M'
PROTECT = {'bonnet folds (RQ116)': 'x + z <= -16 on body', 'rear lenses (RQ119)': ['tail_lamp_p1_lens', 'tail_panel_p1_lens']}


def blender(out, blend, step, *args):
    """one headless Blender step; its console goes to work/blender_<step>_<tag>.log; raises on a non-zero exit"""
    tag = os.path.basename(str(args[1] if step in ('ids', 'render', 'sil', 'gt') and len(args) > 1 else args[0])).replace('.', '_')
    lp = os.path.join(out, 'work', f'blender_{step}_{tag}.log')
    t0 = time.time()
    with open(lp, 'w') as f:
        r = subprocess.run([BLENDER, '-b', blend, '--python-exit-code', '1', '-P', os.path.abspath(__file__), '--', step,
                            *[str(a) for a in args]], stdout=f, stderr=subprocess.STDOUT)
    log(out, f'blender {step} {" ".join(str(a) for a in args)} on {os.path.basename(blend)}: exit {r.returncode} '
             f'({time.time() - t0:.0f} s)')
    if r.returncode:
        raise RuntimeError(f'Blender step {step} {args} failed, see {lp}')


def _par(jobs, n=4):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(n) as ex:
        for f in [ex.submit(*j) for j in jobs]:
            f.result()


def _ns_control(work, src='C_e', tag='NS_e'):
    """synthetic sky control: the candidate's AA-off edging renders with every pixel within 3 px outside the glass made
    transparent (background) - the sky check must see it"""
    from PIL import Image
    from scipy import ndimage as ndi
    for k in ('idmap', 'matmap'):
        json.dump(json.load(open(os.path.join(work, f'{k}_{src}.json'))), open(os.path.join(work, f'{k}_{tag}.json'), 'w'))
    tub = json.load(open(os.path.join(work, f'idmap_{src}.json')))['tub']
    for v in CFG['edging']['views']:
        ids = load_ids(os.path.join(work, f'ids_{src}_{v}.png'))
        ring = ndi.binary_dilation(ids == tub, iterations=3) & (ids != tub)
        for suf in ('', '_mat'):
            a = np.array(Image.open(os.path.join(work, f'ids_{src}_{v}{suf}.png')).convert('RGBA'))
            a[ring, 3] = 0
            Image.fromarray(a).save(os.path.join(work, f'ids_{tag}_{v}{suf}.png'))


def _ident_controls(work):
    """synthetic identity controls on the candidate dump: a protected lens moved 1 um, and a body vertex forward of the
    bonnet rear shut moved 1 um - the identity gate must fail on both"""
    z = dict(np.load(os.path.join(work, 'dump_C.npz')))
    a = dict(z)
    k = 'V_' + PROTECT['rear lenses (RQ119)'][0]
    a[k] = a[k].copy(); a[k][0, 2] += 1e-3
    np.savez_compressed(os.path.join(work, 'dump_ICL.npz'), **a)
    b = dict(z)
    V = b['V_body'].copy()
    i = int(np.argmin(np.abs(V[:, 0] - (CFG['edit']['x_min'] - 5)) + np.abs(V[:, 1])))
    V[i, 2] += 1e-3; b['V_body'] = V
    np.savez_compressed(os.path.join(work, 'dump_ICB.npz'), **b)


def evaluate(out, photo_dir):
    """every python3 measure of the candidate C and the controls against the input (tag base)"""
    W_ = os.path.join(out, 'work')
    j = lambda n, d: json.dump(d, open(os.path.join(W_, n), 'w'), indent=1)
    for t in ('base', 'C', 'N0', 'WD'):
        j(f'corners_{t}.json', measure_corners(W_, t))
    for t in ('C', 'N0'):
        j(f'band_{t}.json', band_measure(W_, t))
    pb, pc = glass_pitch(W_, 'base'), glass_pitch(W_, 'C')
    # control: the candidate glass tilted by 0.6 deg about its centre (y axis)
    V = np.load(os.path.join(W_, 'tub_C.npy'))
    a = np.radians(0.6)
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    c = V.mean(0)
    np.save(os.path.join(W_, 'tub_PT.npy'), (V - c) @ R.T + c)
    j('pitch.json', dict(base=pb, C=pc, PT=glass_pitch(W_, 'PT')))
    for t in ('C', 'WD'):
        header_eval(W_, t, 'base', photo_dir)
        apost_eval(W_, t, 'base', photo_dir)
    _ns_control(W_)
    for t in ('C_e', 'NE_e', 'NS_e'):
        edging_eval(W_, t, 'base_e')
    gl1_eval(W_, 'C', 'base')
    gl1_eval(W_, 'C', 'base', shift_px=CFG['gl1']['shift_ctl_px'], name='C_shift')
    _ident_controls(W_)
    for t in ('C', 'ICL', 'ICB'):
        ident_eval(W_, t, 'base')
    log(out, 'evaluate done')


def run_all(out, blend='', photo_dir=''):
    """build the candidate and every control from BLEND (default: the worktree Exterior-study.blend), render, measure,
    blind pairs, sheets, gates. OUT must not exist (fresh) or be empty"""
    blend, photo_dir = os.path.abspath(blend or BLEND), photo_dir or PHOTOS
    if os.path.exists(out) and os.listdir(out):
        sys.exit(f'{out} is not empty; the driver writes a fresh output folder')
    W_ = os.path.join(out, 'work')
    os.makedirs(W_, exist_ok=True)
    cand = os.path.join(out, 'windscreen_candidate.blend')
    plan = os.path.join(W_, 'plan_C.npz')
    ev = ','.join(CFG['edging']['views'])
    hide = ','.join(CFG['edging']['ctl_hide'])
    json.dump(dict(input=blend, input_sha256=sha256(blend), script_sha256=sha256(os.path.abspath(__file__)),
                   config_sha256=sha256(os.path.join(ANT, 'agents', 'ref', 'windscreen.json')), photo_dir=photo_dir,
                   started=time.strftime('%Y-%m-%d %H:%M:%S')), open(os.path.join(out, 'input.json'), 'w'), indent=1)
    log(out, f'all: input {blend}')
    B = lambda *a: (blender, out, *a)
    # 1: the input (renders, ids, silhouettes, dump) and the no-plan builds
    _par([B(blend, 'dump', os.path.join(W_, 'dump_base.npz'), 'ALL'),
          B(blend, 'ids', out, 'base', 'ortho,ortho~M,' + PERSP + ',green-side'),
          B(blend, 'ids', out, 'base_e', ev, '', '1', 'OFF'),
          B(blend, 'sil', out, 'base'),
          B(blend, 'render', out, 'base'),
          B(blend, 'build', os.path.join(W_, 'C_0.blend'), 'C'),
          B(blend, 'build', os.path.join(W_, 'N0.blend'), 'N0'),
          B(blend, 'build', os.path.join(W_, 'WD.blend'), 'WD')])
    # 2: ortho of the no-plan build -> band plan; control ids
    _par([B(os.path.join(W_, 'C_0.blend'), 'ids', out, 'C_0', 'ortho,ortho~M'),
          B(os.path.join(W_, 'N0.blend'), 'ids', out, 'N0', 'ortho,ortho~M,' + PERSP),
          B(os.path.join(W_, 'WD.blend'), 'ids', out, 'WD', PERSP + ',green-side')])
    band_plan(W_, 'C_0', plan)
    # 3: the candidate and the G-T controls with the plan
    _par([B(blend, 'build', cand, 'C', plan),
          B(blend, 'build', os.path.join(W_, 'NT.blend'), 'NT', plan),
          B(blend, 'build', os.path.join(W_, 'NR.blend'), 'NR', plan)])
    # 4: measure renders of the candidate and controls
    _par([B(cand, 'gt', out, 'C', blend, cand[:-6] + '_moved.npz'),
          B(os.path.join(W_, 'NT.blend'), 'gt', out, 'NT', blend, os.path.join(W_, 'NT_moved.npz')),
          B(os.path.join(W_, 'NR.blend'), 'gt', out, 'NR', blend, os.path.join(W_, 'NR_moved.npz')),
          B(cand, 'ids', out, 'C', 'ortho,ortho~M,' + PERSP + ',green-side'),
          B(cand, 'ids', out, 'C_e', ev, '', '1', 'OFF'),
          B(cand, 'ids', out, 'NE_e', ev, hide, '1', 'OFF'),
          B(cand, 'sil', out, 'C', cand[:-6] + '_moved.npz'),
          B(cand, 'dump', os.path.join(W_, 'dump_C.npz'), 'ALL'),
          B(cand, 'render', out, 'C')])
    evaluate(out, photo_dir)
    blind(out, 'base', 'C')
    sheets(out, photo_dir)
    return gates(out)


def blind(out, a='base', b='C', seed='1'):
    """blind paint-only pairs cropped to the changed region per camera (pixel-difference bbox + margin), sides
    shuffled, plus two identical null pairs; pairs -> blind/pairN.png, key -> ../blind_key_PRIVATE.json (outside OUT)"""
    from PIL import Image
    bc = CFG['blind']
    rng = np.random.default_rng(int(seed))
    d = os.path.join(out, 'blind')
    os.makedirs(d, exist_ok=True)
    rp = lambda t, f: os.path.join(out, 'render', t, f'paint_{int(f):02d}.png')
    items = []
    for f in CFG['renders']['frames']:
        A = np.asarray(Image.open(rp(a, f)).convert('RGB')).astype(int)
        Bm = np.asarray(Image.open(rp(b, f)).convert('RGB')).astype(int)
        diff = np.abs(A - Bm).max(2) > bc['diff_thresh']
        if not diff.any():
            items.append(dict(cam=f'{f:02d}', changed_px=0))
            continue
        ys, xs = np.nonzero(diff)
        m = bc['margin_px']
        box = [max(xs.min() - m, 0), max(ys.min() - m, 0), min(xs.max() + m + 1, A.shape[1]), min(ys.max() + m + 1, A.shape[0])]
        items.append(dict(cam=f'{f:02d}', changed_px=int(diff.sum()), box=[int(v) for v in box], kind='pair'))
    pairs = [it for it in items if it.get('kind')]
    for k in range(bc['nulls']):
        it = dict(pairs[k % len(pairs)])
        it['kind'] = 'null'
        pairs.append(it)
    order = rng.permutation(len(pairs))
    key = {}
    for n, i in enumerate(order, 1):
        it = pairs[i]
        imA, imB = (Image.open(rp(t, it['cam'])).convert('RGB').crop(tuple(it['box'])) for t in (a, b))
        if it['kind'] == 'null':
            L_, R_, ln, rn = imA, imA, a, a
        elif rng.random() < 0.5:
            L_, R_, ln, rn = imA, imB, a, b
        else:
            L_, R_, ln, rn = imB, imA, b, a
        w, h = L_.size
        sc = max(1, int(np.ceil(bc['min_width_px'] / w)))
        L_, R_ = L_.resize((w * sc, h * sc), Image.NEAREST), R_.resize((w * sc, h * sc), Image.NEAREST)
        g = bc['gap_px']
        im = Image.new('RGB', (2 * w * sc + g, h * sc), (255, 255, 255))
        im.paste(L_, (0, 0))
        im.paste(R_, (w * sc + g, 0))
        im.save(os.path.join(d, f'pair{n}.png'))
        key[f'pair{n}'] = dict(cam=it['cam'], left=ln, right=rn, kind=it['kind'], box=it['box'], changed_px=it['changed_px'], scale=sc)
    kp = os.path.join(os.path.dirname(os.path.abspath(out)), 'blind_key_PRIVATE.json')
    json.dump(dict(out=os.path.abspath(out), pairs=key, cameras=items, a=a, b=b, seed=int(seed)), open(kp, 'w'), indent=1)
    json.dump(dict(pairs=sorted(key), n_pairs=len(key), n_nulls=bc['nulls'], key='../blind_key_PRIVATE.json (kept outside this folder)',
                   cameras=[dict(cam=it['cam'], changed_px=it['changed_px'], box=it.get('box')) for it in items]),
              open(os.path.join(d, 'blind.json'), 'w'), indent=1)
    log(out, 'blind ' + json.dumps([(it['cam'], it.get('changed_px'), it.get('box')) for it in items]))


def sheets(out, photo_dir='', a='base', b='C'):
    """before/after sheets from render/{base,C}: model-only (repo-safe, in OUT/sheets) and, with photo_dir, a
    photo-beside sheet written next to OUT (never inside it); plus a model-only changed-region zoom"""
    from PIL import Image, ImageDraw, ImageFont
    PH = CFG['sheets']['photo_for_frame']
    sd = os.path.join(out, 'sheets')
    os.makedirs(sd, exist_ok=True)
    F = lambda s_: ImageFont.truetype(CFG['sheets']['font'], s_)
    rp = lambda t, m, f: os.path.join(out, 'render', t, f'{m}_{f}.png')
    c = json.load(open(os.path.join(out, 'work', 'corners_C.json')))['res']
    cb = json.load(open(os.path.join(out, 'work', 'corners_base.json')))['res']
    tw, th = 560, 350
    frs = [f'{f:02d}' for f in CFG['renders']['frames']]

    def sheet(photo):
        cols = (['photo'] if photo else []) + ['before paint', 'after paint', 'before zebra', 'after zebra']
        hdr, lab = 74, 30
        S = Image.new('RGB', (len(cols) * tw, hdr + len(frs) * (th + lab)), 'white')
        d = ImageDraw.Draw(S)
        d.text((10, 8), 'Windscreen corners to Amendment 5 targets. Before = input, after = candidate C. Same camera per row.', fill='black', font=F(22))
        d.text((10, 40), 'corner residuals mm, before -> after: ' + '  '.join(
            '%s %.2f->%.2f' % (k.replace('silver-front-left', 'silver').replace('photo-front', 'pf'), cb[k]['cal_mm'], c[k]['cal_mm'])
            for k in c), fill='black', font=F(13))
        for j, fr in enumerate(frs):
            y = hdr + j * (th + lab)
            for i, col in enumerate(cols):
                if col == 'photo':
                    im = Image.open(os.path.join(photo_dir, PH[fr])).convert('RGB')
                    im.thumbnail((tw, th))
                    S.paste(im, (i * tw + (tw - im.width) // 2, y + (th - im.height) // 2))
                else:
                    t_ = a if col.startswith('before') else b
                    S.paste(Image.open(rp(t_, col.split()[1], fr)).convert('RGB').resize((tw, th)), (i * tw, y))
                d.text((i * tw + 6, y + th + 4), f'cam {int(fr)} {col}', fill='black', font=F(16))
        return S
    sheet(False).save(os.path.join(sd, 'windscreen_model.jpg'), quality=88)
    if photo_dir:
        sheet(True).save(os.path.join(os.path.dirname(os.path.abspath(out)), 'windscreen_photo_beside_NOT_FOR_REPO.jpg'), quality=85)
    bj = json.load(open(os.path.join(out, 'blind', 'blind.json')))
    wz, Z = 900, []
    for it in bj['cameras']:
        if not it.get('box'):
            continue
        for mode in ('paint', 'zebra'):
            A_, B_ = (Image.open(rp(t, mode, it['cam'])).convert('RGB').crop(tuple(it['box'])) for t in (a, b))
            h = int(A_.height * wz / A_.width)
            row = Image.new('RGB', (2 * wz + 10, h + 30), 'white')
            dd = ImageDraw.Draw(row)
            row.paste(A_.resize((wz, h)), (0, 30))
            row.paste(B_.resize((wz, h)), (wz + 10, 30))
            dd.text((6, 4), f"cam {int(it['cam'])} {mode}, before (input)", fill='black', font=F(20))
            dd.text((wz + 16, 4), f"cam {int(it['cam'])} {mode}, after (C)", fill='black', font=F(20))
            Z.append(row)
    S = Image.new('RGB', (2 * wz + 10, sum(r.height for r in Z)), 'white')
    y = 0
    for r in Z:
        S.paste(r, (0, y))
        y += r.height
    S.save(os.path.join(sd, 'windscreen_model_zoom.jpg'), quality=88)
    log(out, 'sheets done')


def gates(out):
    """fail-closed gate runner: every gate and control line must exist and hold, else exit 1; writes gates.json"""
    Wd = lambda f: os.path.join(out, 'work', f)
    lines = []
    pf = lambda x: 'pass' if x else 'fail'
    I = CFG['instrument']

    def add(gate, item, expect, got, detail=''):
        lines.append(dict(gate=gate, item=item, expect=expect, got=got, ok=None if got is None else got == expect, detail=detail))

    def load(f):
        try:
            return json.load(open(Wd(f)))
        except Exception:
            return None
    I = CFG['instrument']
    lim = I['corner_max_mm']
    cr = {t: load(f'corners_{t}.json') for t in ('base', 'C', 'N0', 'WD')}
    for cn, views in I['gates'].items():
        for v in views:
            k = f'{cn}@{v}'
            r = None if cr['C'] is None else cr['C']['res'].get(k)
            add('G-C', f'C {cn} {v} <= {lim} mm', 'pass', None if r is None else pf(r['cal_mm'] <= lim),
                '' if r is None else '%.3f mm (input %.3f)' % (r['cal_mm'], cr['base']['res'][k]['cal_mm'] if cr['base'] else float('nan')))
    for cn, views in I['report_only'].items():
        for v in views:
            r = None if cr['C'] is None else cr['C']['res'].get(f'{cn}@{v}')
            add('G-C report', f'C {cn} {v} (report-only) <= {I["tl_photo_front_report_mm"]} mm', 'pass',
                None if r is None else pf(r['cal_mm'] <= I['tl_photo_front_report_mm']), '' if r is None else '%.3f mm' % r['cal_mm'])
    for t, what in (('N0', 'unchanged seal'), ('WD', 'withdrawn top move')):
        g = cr[t]
        cns = list(I['gates']) if t == 'N0' else ['TL']
        bad = None if g is None else [f'{cn}@{v} %.2f' % g['res'][f'{cn}@{v}']['cal_mm'] for cn in cns for v in I['gates'][cn]
                                      if g['res'][f'{cn}@{v}']['cal_mm'] > lim]
        add('G-C ctl', f'{t} ({what}) fails a corner gate', 'fail', None if g is None else pf(not bad), ', '.join(bad or []))
    wt = I['widths']
    for t, exp in (('C', 'pass'), ('N0', 'fail')):
        g = cr[t]
        w = None if g is None else g['widths']
        add('G-W' if t == 'C' else 'G-W ctl', f'{t} widths {wt["base"]}/{wt["top"]} +-{wt["tol"]}', exp,
            None if w is None else pf(abs(w['base'] - wt['base']) <= wt['tol'] and abs(w['top'] - wt['top']) <= wt['tol']),
            '' if w is None else 'base %.3f top %.3f' % (w['base'], w['top']))
    p = load('pitch.json')
    for t, exp in (('C', 'pass'), ('PT', 'fail')):
        add('G-P' if t == 'C' else 'G-P ctl', f'{t} glass pitch within {I["pitch_tol_deg"]} deg of the input', exp,
            None if p is None else pf(abs(p[t][0] - p['base'][0]) <= I['pitch_tol_deg']),
            '' if p is None else '%.3f vs input %.3f deg' % (p[t][0], p['base'][0]))
    bd = CFG['band']
    for t, exp in (('C', 'pass'), ('N0', 'fail')):
        g = load(f'band_{t}.json')
        oks = []
        for s_ in 'LR':
            if g is None:
                add('G-B' if t == 'C' else 'G-B ctl', f'{t} band {s_}', exp, None)
                continue
            a_, h_ = g[f'apost_{s_}'], g[f'header_{s_}']
            ok_a = a_['min'] >= bd['gate_apost_min']
            ok_h = bd['gate_header'][0] <= h_['min'] and h_['max'] <= bd['gate_header'][1]
            if t == 'C':
                add('G-B', f'C A-post band {s_} >= {bd["gate_apost_min"]}', 'pass', pf(ok_a), 'min %.3f max %.3f (%d stations)' % (a_['min'], a_['max'], a_['stations']))
                add('G-B', f'C header band {s_} in {bd["gate_header"]}', 'pass', pf(ok_h), 'min %.3f max %.3f (%d stations)' % (h_['min'], h_['max'], h_['stations']))
            oks += [ok_a, ok_h]
        if t == 'N0' and g is not None:
            add('G-B ctl', 'N0 (input band) fails a band gate', 'fail', pf(all(oks)),
                '; '.join('%s %.3f-%.3f' % (k, v['min'], v['max']) for k, v in g.items()))
    for t in ('C', 'WD'):
        h = load(f'header_{t}.json')
        if t == 'C':
            for v, r in ({} if h is None else h['views']).items():
                add('G-H', f'C header {v} centre within {CFG["header"]["centre_mm"]} mm', 'pass', pf(abs(r['centre_delta_mm']) <= CFG['header']['centre_mm']),
                    'centre delta %.3f mm' % r['centre_delta_mm'])
                add('G-H', f'C header {v} no column > {CFG["header"]["worse_mm"]} mm worse', 'pass', pf(r['worse_max_mm'] <= CFG['header']['worse_mm']),
                    'worst %.3f at u%d; median residual %.3f -> %.3f' % (r['worse_max_mm'], r['worse_at_u'], r['res_ref_median_mm'], r['res_cand_median_mm']))
            if h is None:
                add('G-H', 'C header', 'pass', None, 'header_C.json missing')
        else:
            add('G-H ctl', 'WD (withdrawn top move) fails the header gate', 'fail', None if h is None else pf(h['ok']),
                '' if h is None else '; '.join('%s worst %.3f' % (v, r['worse_max_mm']) for v, r in h['views'].items()))
    wm = CFG['apost']['worse_mm']
    for t in ('C', 'WD'):
        a_ = load(f'apost_{t}.json')
        if t == 'C':
            for k, r in ({} if a_ is None else a_['views']).items():
                if not r.get('rows'):
                    add('G-A', f'C A-post {k}', 'pass', None, 'no rows')
                    continue
                add('G-A', f'C A-post {k} median offset not > {wm} mm worse', 'pass', pf(r['median_worse_mm'] <= wm),
                    'median |offset| %.3f -> %.3f (photo - model outboard)' % (abs(r['photo_minus_model_outboard_ref_median_mm']), abs(r['photo_minus_model_outboard_cand_median_mm'])))
                add('G-A', f'C A-post {k} no row > {wm} mm worse', 'pass', pf(r['worse_max_mm'] <= wm),
                    'worst %.3f at v%d; %d of %d rows worse, all within %.1f mm of a moved corner' % (
                        r['worse_max_mm'], r['worse_at_v'], r['rows_worse'], r['rows'], r['rows_worse_max_from_corner_mm']))
            if a_ is None:
                add('G-A', 'C A-post', 'pass', None, 'apost_C.json missing')
        else:
            add('G-A ctl', 'WD (withdrawn top move) fails the A-post gate', 'fail', None if a_ is None else pf(a_['ok']),
                '' if a_ is None else '; '.join('%s %.3f' % (k, r.get('worse_max_mm', float('nan'))) for k, r in a_['views'].items()))
    e = {t: load(f'edging_{t}.json') for t in ('C_e', 'NE_e', 'NS_e')}
    sky = lambda r: r['cand']['holes'] <= r['ref']['holes'] and r['cand']['exposed_bg'] <= r['ref']['exposed_bg']
    dark = lambda r: r['cand']['exposed_other'] <= r['ref']['exposed_other'] + CFG['edging']['tol_px']
    for k, r in ({} if e['C_e'] is None else e['C_e']['corners']).items():
        if r.get('missing'):
            add('G-E', f'C {k}', 'pass', None, 'missing')
            continue
        add('G-E sky', f'C {k} no sky (holes, background at the glass edge) beyond the input', 'pass', pf(sky(r)),
            'holes %d -> %d, background %d -> %d px' % (r['ref']['holes'], r['cand']['holes'], r['ref']['exposed_bg'], r['cand']['exposed_bg']))
        add('G-E dark', f'C {k} dark edging kept (non-dark glass-edge px <= input)', 'pass', pf(dark(r)),
            '%d -> %d px of %d edge px' % (r['ref']['exposed_other'], r['cand']['exposed_other'], r['cand']['glass_edge']))
    if e['C_e'] is None:
        add('G-E', 'C edging', 'pass', None, 'edging_C_e.json missing')
    for t, f_, what in (('NE_e', dark, 'surround and win_return hidden: dark edging lost'), ('NS_e', sky, 'synthetic 3 px sky ring')):
        g = e[t]
        add('G-E ctl', f'{t[:2]} ({what}) fails', 'fail', None if g is None else pf(all(f_(r) for r in g['corners'].values() if not r.get('missing'))),
            '' if g is None else 'failing corners %d of %d' % (sum(not f_(r) for r in g['corners'].values()), len(g['corners'])))
    # A5 asks for G-L1 outside the edit only (the ruled corner moves are 0.9-1.2 mm, so the A2.3 inside limit of the
    # bonnet refit cannot apply); the inside maximum is reported
    gc = CFG['gl1']
    out_ok = lambda g: all(r['out_p99_px'] <= gc['out_p99_px'] and r['out_max_px'] <= gc['out_max_px'] for r in g['frames'].values())
    for t, exp in (('C', 'pass'), ('C_shift', 'fail')):
        g = load(f'gl1_{t}.json')
        add('G-L1' if t == 'C' else 'G-L1 ctl', f'{t} silhouette vs input outside the edit (cams 1,2,3,11): p99 <= {gc["out_p99_px"]}, max <= {gc["out_max_px"]} px', exp,
            None if g is None else pf(out_ok(g)), '' if g is None else '; '.join(
                'f%s p99 %.2f max %.2f px' % (f, r['out_p99_px'], r['out_max_px']) for f, r in g['frames'].items()))
    g = load('gl1_C.json')
    add('G-L1 info', 'C silhouette move inside the edit (report)', 'info', None if g is None else 'info',
        '' if g is None else '; '.join('f%s max %.3f mm' % (f, r['in_max_mm']) for f, r in g['frames'].items()))
    gt = {t: load(f'gt_{t}.json') for t in ('C', 'NT', 'NR')}
    g = gt['C']
    add('G-T', 'C new trim/body crossings = 0', 'pass', None if g is None else pf(not g['crossings_new']), '' if g is None else json.dumps(g['crossings_new']))
    add('G-T', 'C new open edges = 0', 'pass', None if g is None else pf(not g['open_new']), '' if g is None else json.dumps(g['open_new']))
    add('G-T', f'C body non-manifold <= {CFG["gt"]["nonmanifold_max"]}', 'pass', None if g is None else pf(g['nonmanifold_body'] <= CFG['gt']['nonmanifold_max']),
        '' if g is None else '%s (input %s)' % (g['nonmanifold_body'], g['nonmanifold_body_ref']))
    for n in CFG['edit']['objects']:
        add('G-T', f'C {n}: no moved wall newly < {CFG["gt"]["thin_min_mm"]} mm', 'pass', None if g is None else pf(g['thin_new'].get(n, 0) == 0),
            '' if g is None else '%d vertices; min wall %.3f (input %.3f)' % (g['thin_new'].get(n, 0), g['thin_min'].get(n, float('nan')), g['thin_min_ref'].get(n, float('nan'))))
    h = gt['NT']
    add('G-T ctl', 'NT (trims not lifted) crosses', 'fail', None if h is None else pf(not h['crossings_new']), '' if h is None else json.dumps(h['crossings_new']))
    h = gt['NR']
    worse = None if (h is None or g is None) else {n: (g['thin_new'].get(n, 0), h['thin_new'].get(n, 0)) for n in h['thin_new'] if h['thin_new'][n] > g['thin_new'].get(n, 0)}
    add('G-T ctl', 'NR (no wall repair) thins walls the candidate keeps', 'fail', None if worse is None else pf(not worse),
        '' if worse is None else ', '.join('%s %d -> %d' % (n, a_, b_) for n, (a_, b_) in worse.items()))
    for t, exp in (('C', 'pass'), ('ICL', 'fail'), ('ICB', 'fail')):
        g = load(f'ident_{t}.json')
        add('G-I' if t == 'C' else 'G-I ctl', {'C': 'C: non-packet meshes bit-identical, packet moves only in the region',
                                                'ICL': 'ICL (lens moved 1 um) fails', 'ICB': 'ICB (body forward of the shut moved 1 um) fails'}[t], exp,
            None if g is None else pf(g['ok'] and g['outside_dev_mm'] == 0), '' if g is None else '%d identical; problems: %s' % (len(g['identical']), '; '.join(g['problems'][:3])))
    g = load('ident_C.json')
    if g is not None:
        add('G-I', 'C rear lenses (RQ119) identical', 'pass', pf(all(n in g['identical'] for n in PROTECT['rear lenses (RQ119)'])), ', '.join(PROTECT['rear lenses (RQ119)']))
        bb = g['changed'].get('body', {}).get('bbox')
        z = np.load(Wd('dump_C.npz')), np.load(Wd('dump_base.npz'))
        mv = np.linalg.norm(z[0]['V_body'] - z[1]['V_body'], axis=1) > 0
        xz = (z[1]['V_body'][mv, 0] + z[1]['V_body'][mv, 2]).min() if mv.any() else float('inf')
        add('G-I', 'C bonnet folds (RQ116, body x+z <= -16) untouched', 'pass', pf(xz > -16), 'smallest x+z of a moved body vertex %.2f; body moved bbox %s' % (xz, bb))
        xm = z[1]['V_body'][mv, 0].max() if mv.any() else -float('inf')
        add('G-I', 'C boot-lid tail roll (RQ121) and everything aft of the roof untouched (no moved body vertex at x > 0)', 'pass', pf(xm <= 0),
            'largest x of a moved body vertex %.2f' % xm)
    else:
        add('G-I', 'C protected', 'pass', None, 'ident_C.json missing')
    bj = None
    try:
        bj = json.load(open(os.path.join(out, 'blind', 'blind.json')))
    except Exception:
        pass
    kp = os.path.join(os.path.dirname(os.path.abspath(out)), 'blind_key_PRIVATE.json')
    add('blind', f'pairs + {CFG["blind"]["nulls"]} nulls written, key outside OUT', 'pass',
        None if bj is None else pf(os.path.exists(kp) and not os.path.exists(os.path.join(out, 'blind_key_PRIVATE.json'))
                                   and bj['n_pairs'] == sum(1 for c_ in bj['cameras'] if c_['changed_px']) + CFG['blind']['nulls']),
        '' if bj is None else '%d pairs; changed px per cam %s' % (bj['n_pairs'], [c_['changed_px'] for c_ in bj['cameras']]))
    for L_ in lines:
        print('%-4s %-10s %-70s expect %-5s got %-5s %s' % ('ok' if L_['ok'] else ('MISS' if L_['ok'] is None else 'FAIL'),
                                                             L_['gate'], L_['item'][:70], L_['expect'], L_['got'], L_['detail']))
    bad = [L_ for L_ in lines if not L_['ok']]
    json.dump(dict(lines=lines, ok=not bad, n_bad=len(bad), n=len(lines)), open(os.path.join(out, 'gates.json'), 'w'), indent=1)
    print('GATES', 'PASS' if not bad else f'FAIL ({len(bad)} of {len(lines)} lines)')
    return not bad


# ------------------------------------------------------------------------------------------------ entry (Blender)
if IN_BLENDER and __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    step, rest = argv[0], argv[1:]
    {'build': b_build, 'ids': b_ids, 'render': b_render, 'sil': b_sil, 'gt': b_gt, 'dump': b_dump}[step](*rest)


# ------------------------------------------------------------------------------------------------ entry (python3)
if not IN_BLENDER and __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        sys.exit(0 if run_all(*args) else 1)
    elif cmd == 'gates':
        sys.exit(0 if gates(*args) else 1)
    elif cmd == 'evaluate':
        evaluate(*args)
    elif cmd == 'blind':
        blind(*args)
    elif cmd == 'sheets':
        sheets(*args)
    else:
        sys.exit(f'unknown command {cmd}')
