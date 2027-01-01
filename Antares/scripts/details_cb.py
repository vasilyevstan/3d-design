"""R41 C-B "roof and glasshouse" on BASE (ed0c724): continuous window chrome (B1), flush black B-pillar (B2), thin
quarter-light divider (B3), body-colour C-pillar band (B4), rear-screen header (B5) and the local re-fair (B6), all
from the d8X design curves; plus the C-B gates. Blender side:

  Blender -b BASE.blend -P details_cb.py -- build ITEMS SAVE.blend      ITEMS: b1,b2,b3,cage (comma list)
  Blender -b STEP222.blend -P details_cb.py -- post-corners SAVE.blend  upper B2 returns (set ANTARES_BPYLIB)
  Blender -b X.blend -P details_cb.py -- probe OUT.json                   3-D gate probes (B1, B3, B4, B5, B6 crown, GB7)
  Blender -b X.blend -P details_cb.py -- hash OUT.json [ctrl]             GC6 receipt (all objects outside the write set)
  Blender -b X.blend -P details_cb.py -- raymap OUTDIR views              (details_p1.ca_raymap)

The judging (photo rows, colour cells, kinks, M2) runs in system python: cb_gates.py."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import details_p1 as P1  # noqa: E402

DSG = os.environ.get('ANTARES_DESIGN', os.path.join(HERE, '..', 'agents', 'ref', 'design.json'))
B2_TOP = float(os.environ.get('CB_B2_TOP', 0.40)); B2_ROWFIT = int(os.environ.get('CB_B2_ROWFIT', 0)); B2_FOOT = float(os.environ.get('CB_B2_FOOT', 0.0))   # plate top under dlo_top: clears the bead's 0.35 base
BEAD_FAIR_IT, BEAD_FAIR_S = int(os.environ.get('CB_FAIR_IT', 3)), float(os.environ.get('CB_FAIR_S', 1.2))
RMIN = float(os.environ.get('CB_RMIN', 0.8))
RAIL_DZ, CORNER_R, CORNER_IT = float(os.environ.get('CB_RAIL_DZ', 0.35)), float(os.environ.get('CB_CORNER_R', 1.2)), int(os.environ.get('CB_CORNER_IT', 300))
JOIN_D, JOIN_OV = float(os.environ.get('CB_JOIN_D', 0.0)), float(os.environ.get('CB_JOIN_OV', 1.0))   # m3L4 A-top merge
BEAD_W, BEAD_H, BEAD_LIFT = 0.35, 0.25, float(os.environ.get('CB_BEAD_LIFT', 0.01))       # B1 section: width along the skin, proud, base clear of the skin
DIV_W, DIV_D = 0.30, 0.15                           # B3 (Addendum 1.4): bar width in the glass plane, depth
QPLANE = (0.5611, -41.384)                          # quarter-glass plane y = a z + b (d8X divider 'fixed')
CB_WRITE = ('body', 'dlo_chrome', 'b_pillar', 'divider', 'quarter_panel')
MASKS = {'M1': dict(x=(-17, -11), ay=(0, 20), z=(40.5, 99)), 'M2': dict(x=(-12, 30), ay=(15, 20), z=(41, 45.2)),
         'M3': dict(x=(24, 49), ay=(8, 99), z=(31, 99))}
if os.environ.get('CB_M3C') == '1':                # proposed screen-top extension (asked of the lead, 00:38)
    MASKS['M3c'] = dict(x=(26, 31), ay=(0, 8), z=(42, 99))


def dz_curves():
    import design as dz
    D = dz.jload(DSG); dz.CURVES.clear(); dz.CURVES.update(D['curves']); return dz, D['curves']


CURVE_NAMES = ('dlo_top', 'ws_header', 'rs_header', 'c_inner', 'divider', 'b_top', 'belt', 'crown_glass')
_CACHE = os.environ.get('CB_CURVES', os.path.join(os.path.dirname(DSG), 'cb_curves_eval.json'))


def curve(name, m=400):
    """Evaluated design curve; inside Blender (no scipy) from the cache written by 'python3 details_cb.py curves OUT'."""
    try:
        dz, C = dz_curves(); return dz.evaluate(C[name], m)
    except ImportError:
        return np.array(json.load(open(_CACHE))[name][str(m)])


def resample(P, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.linspace(0, d[-1], max(2, int(d[-1] / step) + 1))
    return np.c_[[np.interp(s, d, P[:, k]) for k in range(3)]].T


def in_mask(P, names=None):
    P = np.atleast_2d(P); m = np.zeros(len(P), bool)
    for k, M in MASKS.items():
        if names and k not in names: continue
        m |= ((P[:, 0] >= M['x'][0]) & (P[:, 0] <= M['x'][1]) & (np.abs(P[:, 1]) >= M['ay'][0]) & (np.abs(P[:, 1]) <= M['ay'][1])
              & (P[:, 2] >= M['z'][0]) & (P[:, 2] <= M['z'][1]))
    return m


# ---------------------------------------------------------------- hosts
def skin_host():
    """The body's outer skin only (Solidify, its inner smooth and the Booleans off), at render level."""
    bpy = P1._bl()[0]; body = bpy.data.objects['body']; saved = P1._set_levels('render')
    dis = ('BOOLEAN',) if os.environ.get('CB_HOST_FULL') == '1' else ('SOLIDIFY', 'SMOOTH', 'BOOLEAN')   # full: the rendered outer surface
    V, T, N = P1.eval_mesh(body, disable=dis)
    for m, v in saved: m.levels = v
    c = V - np.c_[V[:, 0], np.zeros(len(V)), np.full(len(V), 18.0)]
    if (np.einsum('ij,ij->i', N, c) < 0).mean() > 0.5: N = -N
    return P1.Host('skin', V, T, N)


def full_host(names=('body',)):
    bpy = P1._bl()[0]; saved = P1._set_levels('render'); VV, TT, n0 = [], [], 0
    for nm in names:
        V, T, _ = P1.eval_world(bpy.data.objects[nm]); VV.append(V); TT.append(T + n0); n0 += len(V)
    for m, v in saved: m.levels = v
    V = np.concatenate(VV); T = np.concatenate(TT)
    return V, T, P1._bvh(V, T)


def ray_y(H, p, side=-1, ymin=10.0):
    """Hit of a ray along +y (left side, from y = -45) at p's (x, z) on the outer skin, |y| > ymin; None if it misses."""
    Vector = P1._bl()[2]; o = Vector((p[0], 45.0 * side, p[2])); d = Vector((0, -side, 0))
    loc, nor, ti, dist = H.bvh.ray_cast(o, d, 40.0)
    if loc is None or abs(loc[1]) < ymin: return None, None
    q = np.array(loc); return q, ti


def nearest(H, p):
    loc, nor, ti, dist = H.bvh.find_nearest(P1._bl()[2](p)); return np.array(loc), ti


# ---------------------------------------------------------------- B1 chrome bead
def bead_path(H):
    """The bead's outer edge on the skin: dlo_top (rear tip at the belt -> C top -> roof side -> A-pillar -> A-foot), the
    side part projected along y (photo-side fixes x, z), plus the windscreen header ws_header (projected to the nearest
    skin point) joined to the dlo_top bead at the A-pillar top by a tangent blend. Returns [(name, P, inside_fn)]."""
    dl = resample(curve('dlo_top', 3000), 0.08); Q = []
    for p in dl:
        q, ti = ray_y(H, p)
        Q.append(q if q is not None else None)
    miss = [i for i, q in enumerate(Q) if q is None]
    hit = [k for k in range(len(Q)) if Q[k] is not None]
    hy = np.array([Q[k][1] for k in hit])
    for i in miss:            # dlo_top's (x, z) lies just inside the skin's opening edge (<= 0.3): y interpolated between
        Q[i] = nearest(H, np.r_[dl[i][0], np.interp(i, hit, hy), dl[i][2]])[0]   # the flanking hits, then nearest skin
    Q = np.array(Q); print('B1 dlo_top samples', len(Q), 'y-ray misses', len(miss))
    Q = smooth_path(Q, 6)
    for _ in range(BEAD_FAIR_IT):   # fair: wide Gaussian in 3-D (sigma BEAD_FAIR_S mm), re-seated on the skin
        Q = np.array([nearest(H, p)[0] for p in gsmooth(Q, BEAD_FAIR_S / 0.08)])
    ws = resample(curve('ws_header', 600), 0.08); W = np.array([nearest(H, p)[0] for p in ws])
    # join: from the header's end, tangent-continuous, to the nearest dlo_top bead point
    e, te = W[-1], W[-1] - W[-4]; te /= np.linalg.norm(te); k = np.argmin(np.linalg.norm(Q - e, axis=1)); g = Q[k]
    L = np.linalg.norm(g - e); s = np.linspace(0, 1, max(8, int(L / 0.08)))[1:, None]
    tg = (Q[min(k + 3, len(Q) - 1)] - Q[max(k - 3, 0)]); tg /= np.linalg.norm(tg)
    tg = tg if tg @ (g - e) > 0 else -tg
    hp = (2 * s**3 - 3 * s**2 + 1) * e + (s**3 - 2 * s**2 + s) * L * te + (-2 * s**3 + 3 * s**2) * g + (s**3 - s**2) * L * (0.3 * tg)
    dlo_in = lambda S: np.array([5.0, S[1], 35.5])          # side-view DLO centroid: inside is toward it in x, z
    ws_in = lambda S: np.array([S[0] - 3.0, S[1], S[2] - 2.0])  # windscreen: forward and down
    if JOIN_D > 0:   # m3L4: tangent merge JOIN_D down the A-pillar bead, full-strength tangents, section blended, overlap
        cq = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        k2 = int(np.searchsorted(cq, cq[k] + JOIN_D)); k2 = min(k2, len(Q) - 4); g = Q[k2]
        tg = Q[k2 + 3] - Q[k2 - 3]; tg /= np.linalg.norm(tg)
        L = np.linalg.norm(g - e); s = np.linspace(0, 1, max(8, int(L / 0.08)))[1:, None]
        hp = (2 * s**3 - 3 * s**2 + 1) * e + (s**3 - 2 * s**2 + s) * L * te + (-2 * s**3 + 3 * s**2) * g + (s**3 - s**2) * L * tg
        hp = np.array([nearest(H, p)[0] for p in hp])
        Wj = smooth_path(np.r_[W, hp], 4, lock_start=True); Wj[-3:] = hp[-3:]
        k3 = int(np.searchsorted(cq, cq[k2] + JOIN_OV)); ov = Q[k2 + 1:k3 + 1]
        Wj = np.r_[Wj, ov]; nW = len(W)
        tt = np.clip((np.arange(len(Wj)) - (nW - 1)) / max(1, len(hp)), 0, 1); tt = tt * tt * (3 - 2 * tt)
        IN = []
        for p, t_ in zip(Wj, tt):
            a = ws_in(p) - p; b = dlo_in(p) - p; a /= np.linalg.norm(a); b /= np.linalg.norm(b)
            IN.append(p + (1 - t_) * a + t_ * b)
        print('B1 header join (tangent)', np.round(e, 3).tolist(), '->', np.round(g, 3).tolist(), 'len', round(L, 3), 'overlap', len(ov))
        global JOIN_TT, JOIN_WS_IN; JOIN_TT, JOIN_WS_IN = tt, ws_in
        return [('dlo', Q, dlo_in), ('ws', Wj, np.array(IN))]
    hp = np.array([nearest(H, p)[0] for p in hp]); Wj = smooth_path(np.r_[W, hp], 4, lock_start=True)
    print('B1 header join', np.round(e, 3).tolist(), '->', np.round(g, 3).tolist(), 'len', round(L, 3))
    return [('dlo', Q, dlo_in), ('ws', Wj, ws_in)]


def gsmooth(P, sig):
    n = int(3 * sig); k = np.exp(-0.5 * (np.arange(-n, n + 1) / sig) ** 2); k /= k.sum()
    Pp = np.r_[np.repeat(P[:1], n, 0), P, np.repeat(P[-1:], n, 0)]
    return np.array([np.convolve(Pp[:, q], k, mode='valid') for q in range(3)]).T


def smooth_path(P, it, lock_start=False):
    P = P.copy()
    for _ in range(it):
        Q = P.copy(); Q[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
        if lock_start: Q[:3] = P[:3]
        P = Q
    return P


def sweep_closed(H, P, inside, w, h, lift, closed=True, sig=4.0, cap=(True, True)):
    """m3L4: rect tube like sweep_rect, but the normal frame is Gaussian-smoothed along the path (sig samples; wraps when
    closed) so consecutive rings cannot rock across each other, and a closed path joins its last ring to the first."""
    N = np.array([H.smooth_n(*nearest(H, p)) for p in P])
    n_ = int(3 * sig); k = np.exp(-0.5 * (np.arange(-n_, n_ + 1) / sig) ** 2); k /= k.sum()
    Np = np.r_[N[-n_:], N, N[:n_]] if closed else np.r_[np.repeat(N[:1], n_, 0), N, np.repeat(N[-1:], n_, 0)]
    N = np.array([np.convolve(Np[:, q], k, mode='valid') for q in range(3)]).T; N /= np.linalg.norm(N, axis=1)[:, None]
    V, F, m = [], [], len(P)
    for i, p in enumerate(P):
        n = N[i]; a, b_ = (P[(i + 1) % m], P[i - 1]) if closed else (P[min(i + 1, m - 1)], P[max(i - 1, 0)])
        t = a - b_; t -= (t @ n) * n; t /= np.linalg.norm(t)
        b = np.cross(n, t); c = (inside[i] if isinstance(inside, np.ndarray) else inside(p)) - p; c -= (c @ n) * n
        if closed or i == 0 or os.environ.get('CB_BCONT') == '0':
            if b @ c < 0: b = -b
        elif b @ bp < 0: b = -b                              # open strand: side kept continuous (no flip mid-turn)
        bp = b
        o0 = p + lift * n; i0 = o0 + w * b; V += [o0, i0, i0 + h * n, o0 + h * n]
    if not closed: c = (inside[-1] if isinstance(inside, np.ndarray) else inside(P[-1])) - P[-1]; print('sweep end side vs inside', round(float(b @ (c - (c @ n) * n)), 3))
    for i in range(1, m + (1 if closed else 0)):
        a, c_ = 4 * (i - 1), 4 * (i % m)
        for q in range(4): F.append((a + q, a + (q + 1) % 4, c_ + (q + 1) % 4, c_ + q))
    if not closed:
        if cap[0]: F.append((3, 2, 1, 0))
        if cap[1]: e = 4 * (m - 1); F.append((e, e + 1, e + 2, e + 3))
    return np.array(V), F


def sweep_centred(H, P, ins_a, ins_b, tt, w, h, lift, sig=4.0):
    """Header strand: section centred on P + (1-tt) w/2 b_a + tt w/2 b_b (b_a, b_b: the strip directions toward ins_a /
    ins_b), across-direction kept continuous, so the strip slides from the header's side onto the loop's side without a flip."""
    N = np.array([H.smooth_n(*nearest(H, p)) for p in P]); n_ = int(3 * sig); k = np.exp(-0.5 * (np.arange(-n_, n_ + 1) / sig) ** 2); k /= k.sum()
    Np = np.r_[np.repeat(N[:1], n_, 0), N, np.repeat(N[-1:], n_, 0)]
    N = np.array([np.convolve(Np[:, q], k, mode='valid') for q in range(3)]).T; N /= np.linalg.norm(N, axis=1)[:, None]
    V, F, m = [], [], len(P); bp = None
    for i, p in enumerate(P):
        n = N[i]; t = P[min(i + 1, m - 1)] - P[max(i - 1, 0)]; t -= (t @ n) * n; t /= np.linalg.norm(t); b = np.cross(n, t)
        def side(f):
            c = f(p) - p; c -= (c @ n) * n; return b if b @ c >= 0 else -b
        ba, bb = side(ins_a), side(ins_b); cen = p + 0.5 * w * ((1 - tt[i]) * ba + tt[i] * bb) + (lift[i] if np.ndim(lift) else lift) * n
        if bp is not None and b @ bp < 0: b = -b
        bp = b; V += [cen - 0.5 * w * b, cen + 0.5 * w * b, cen + 0.5 * w * b + h * n, cen - 0.5 * w * b + h * n]
    for i in range(1, m):
        a, c_ = 4 * (i - 1), 4 * i
        for q in range(4): F.append((a + q, a + (q + 1) % 4, c_ + (q + 1) % 4, c_ + q))
    F += [(3, 2, 1, 0), (4 * (m - 1), 4 * (m - 1) + 1, 4 * (m - 1) + 2, 4 * (m - 1) + 3)]
    V = np.array(V)
    if F and np.cross(V[1] - V[0], V[3] - V[0]) @ (P[1] - P[0]) < 0: F = [f[::-1] for f in F]   # outward winding
    return V, F


def loop_path(H, Q):
    """Closed DLO loop: the dlo_top bead path Q (rear tip -> A-foot) then the lower rail (belt - RAIL_DZ, projected along y
    like dlo_top) from the A-foot back to the rear tip, the two corners rounded by a local fade-weighted smoothing."""
    b = curve('belt', 3000); b = b[(b[:, 0] > Q[-1, 0] + 0.6) & (b[:, 0] < Q[0, 0] - 0.6)]; R = []
    for p in resample(b, 0.08):
        q, _ = ray_y(H, p - [0, 0, RAIL_DZ]); R.append(q if q is not None else nearest(H, p - [0, 0, RAIL_DZ])[0])
    R = smooth_path(np.array(R), 6); L = np.r_[Q, R]
    for _ in range(3): L = np.r_[[nearest(H, p)[0] for p in gsmooth(np.r_[L[-60:], L, L[:60]], BEAD_FAIR_S / 0.08)[60:-60]]]
    jn = [len(Q) - 1, len(Q), len(L) - 1, 0]
    for _ in range(CORNER_IT):
        D = 0.5 * (np.roll(L, 1, 0) + np.roll(L, -1, 0)); idx = np.arange(len(L))
        dist = np.min([np.minimum(np.abs(idx - j), len(L) - np.abs(idx - j)) for j in jn], axis=0) * 0.08
        w = np.exp(-0.5 * (dist / CORNER_R) ** 2)[:, None]; L = L + 0.5 * w * (D - L)
    L = np.array([nearest(H, p)[0] for p in L])
    apex = None
    if os.environ.get('CB_CEND_PUSH'):   # m4G C-end: push the rear round turn outward (x-z, away from the DLO centroid) to cover the opening corner
        win = np.r_[np.arange(len(L) - 40, len(L)), np.arange(0, 40)]; P = L[win]
        u_ = P[2:] - P[1:-1]; v_ = P[1:-1] - P[:-2]
        cs = (u_ * v_).sum(1) / (np.linalg.norm(u_, axis=1) * np.linalg.norm(v_, axis=1)); ja = win[1 + int(np.argmin(cs))]
        apex = L[ja].copy(); push, sg = float(os.environ['CB_CEND_PUSH']), float(os.environ.get('CB_CEND_S', 1.0))
        d = np.linalg.norm(L - apex, axis=1); w = np.exp(-0.5 * (d / sg) ** 2); w[d > 4 * sg] = 0
        o = L - np.c_[np.full(len(L), 5.0), L[:, 1], np.full(len(L), 35.5)]; o[:, 1] = 0; o /= np.linalg.norm(o, axis=1)[:, None]
        L2 = L + push * w[:, None] * o
        for i in np.where(w > 0)[0]:
            q, _ = ray_y(H, L2[i]); L[i] = q if q is not None else nearest(H, L2[i])[0]
        print('B1 C-end push', push, 'apex', np.round(apex, 3).tolist(), 'moved', int((w > 0).sum()))
    L = resample(np.r_[L, L[:1]], 0.1)[:-1]
    RMIN_C = float(os.environ.get('CB_RMIN_C', RMIN)); rmin = np.full(len(L), RMIN)
    if apex is not None: rmin[np.linalg.norm(L - apex, axis=1) < 4.0] = RMIN_C
    for it in range(4000):   # fillet: smooth (no re-seat) wherever the turn radius over +-2 samples is under RMIN
        a, b, c = np.roll(L, 2, 0), L, np.roll(L, -2, 0); u = b - a; v = c - b
        cs = (u * v).sum(1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1)); th = np.arccos(np.clip(cs, -1, 1))
        rad = 0.5 * (np.linalg.norm(u, axis=1) + np.linalg.norm(v, axis=1)) / np.maximum(th, 1e-9)
        bad = rad < rmin
        if not bad.any(): break
        m = np.convolve(np.r_[bad[-12:], bad, bad[:12]].astype(float), np.ones(25), 'valid') > 0
        L[m] = L[m] + 0.5 * (0.5 * (np.roll(L, 1, 0) + np.roll(L, -1, 0))[m] - L[m])
        if it % 200 == 199:
            L = resample(np.r_[L, L[:1]], 0.1)[:-1]; rmin = np.full(len(L), RMIN)
            if apex is not None: rmin[np.linalg.norm(L - apex, axis=1) < 4.0] = RMIN_C
    print('B1 fillet iterations', it, 'min radius', round(float(rad.min()), 3))
    L = resample(np.r_[L, L[:1]], 0.1)[:-1]
    if os.environ.get('CB_DUMP'): np.save(os.environ['CB_DUMP'], L)
    print('B1 loop', len(Q), 'upper +', len(R), 'rail ->', len(L), 'samples; rail z', round(float(R[:, 2].min()), 2), round(float(R[:, 2].max()), 2))
    return L


def fillet_open(P):
    """Open-path fillet (header strand): smooth interior samples, end samples fixed, until turn radius >= RMIN."""
    P = P.copy()
    for it in range(4000):
        u = P[2:-2] - P[:-4]; v = P[4:] - P[2:-2]
        th = np.arccos(np.clip((u * v).sum(1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1)), -1, 1))
        rad = 0.5 * (np.linalg.norm(u, axis=1) + np.linalg.norm(v, axis=1)) / np.maximum(th, 1e-9); bad = np.r_[False, False, rad < RMIN, False, False]
        if not bad.any(): break
        m = np.convolve(bad.astype(float), np.ones(25), 'same') > 0; m[:3] = False; m[-3:] = False
        P[1:-1][m[1:-1]] += 0.5 * (0.5 * (P[:-2] + P[2:])[m[1:-1]] - P[1:-1][m[1:-1]])
    print('B1 header fillet iterations', it, 'min radius', round(float(rad.min()), 3)); return P


def boolean_union(VA, FA, VB, FB):
    bpy = P1._bl()[0]; obs = []
    for nm, V, F in (('cb_tmp_a', VA, FA), ('cb_tmp_b', VB, FB)):
        me = bpy.data.meshes.new(nm); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.validate(); me.update()
        o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o); obs.append(o)
    md = obs[0].modifiers.new('u', 'BOOLEAN'); md.operation = 'UNION'; md.solver = 'EXACT'; md.object = obs[1]
    dg = bpy.context.evaluated_depsgraph_get(); ev = obs[0].evaluated_get(dg); m = ev.to_mesh()
    V = np.array([v.co[:] for v in m.vertices]); F = [tuple(p.vertices) for p in m.polygons]; ev.to_mesh_clear()
    for o in obs: me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    return V, F


def sweep_rect(H, P, inside, w, h, lift, cap=(True, True)):
    """Rect tube of constant section along P on the skin: base corners at the outer edge and w toward 'inside' in the
    tangent plane, lift above the skin, top h higher along the normal. Rings of 4: (outer-base, inner-base, inner-top,
    outer-top)."""
    V, F, R = [], [], []
    for i, p in enumerate(P):
        q, ti = nearest(H, p); n = H.smooth_n(q, ti)
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t -= (t @ n) * n; t /= np.linalg.norm(t)
        b = np.cross(n, t); c = (inside[i] if isinstance(inside, np.ndarray) else inside(p)) - p; c -= (c @ n) * n
        if b @ c < 0: b = -b
        o0 = p + lift * n; i0 = o0 + w * b
        if os.environ.get('CB_BEAD_SEAT') == '1':     # seat the inner base corner on the skin too (no float over convex edges)
            qi, tj = nearest(H, p + w * b); i0 = qi + lift * H.smooth_n(qi, tj)
        R.append((o0, i0, i0 + h * n, o0 + h * n))
    for i, r in enumerate(R):
        V += list(r)
        if i:
            a, c_ = 4 * (i - 1), 4 * i
            for k in range(4): F.append((a + k, a + (k + 1) % 4, c_ + (k + 1) % 4, c_ + k))
    if cap[0]: F.append((3, 2, 1, 0))
    if cap[1]: m = 4 * (len(R) - 1); F.append((m, m + 1, m + 2, m + 3))
    sk = float(os.environ.get('CB_BEAD_SKIRT', 0.0))   # skirt under both base edges, down toward the skin by sk (< lift):
    if sk > 0:                                          # closes the see-through slit the lift leaves at the silhouette
        n0 = len(V); NN = [None] * len(R)
        for i, p in enumerate(P): q, ti = nearest(H, p); NN[i] = H.smooth_n(q, ti)
        HF = None
        if os.environ.get('CB_SKIRT_FULL') == '1':      # skirt foot on the rendered outer surface (Booleans off), sk above it
            bpy = P1._bl()[0]; sv = P1._set_levels('render'); Vf, Tf, Nf = P1.eval_mesh(bpy.data.objects['body'], disable=('BOOLEAN',))
            for m_, v_ in sv: m_.levels = v_
            HF = P1.Host('full', Vf, Tf, Nf)
        for i, r in enumerate(R):
            if HF is None: V += [r[0] - sk * NN[i], r[1] - sk * NN[i]]; continue
            for c in (r[0], r[1]):
                q, _ = nearest(HF, c); d = c - q; L_ = np.linalg.norm(d)
                V.append(q + d / L_ * sk if L_ > sk else c)
        for i in range(1, len(R)):
            a, c_ = 4 * (i - 1), 4 * i; sa, sc_ = n0 + 2 * (i - 1), n0 + 2 * i
            F.append((a, c_, sc_, sa)); F.append((a + 1, sa + 1, sc_ + 1, c_ + 1))
    return np.array(V), F


def set_mesh(name, V, F):
    """Replace an object's mesh data in place (modifiers, materials and visibility kept)."""
    bpy = P1._bl()[0]; o = bpy.data.objects[name]; old = o.data
    me = bpy.data.meshes.new(name + '_cb'); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.validate(); me.update()
    for m in old.materials: me.materials.append(m)
    mi = np.linalg.inv(np.array(o.matrix_world))
    for v in me.vertices: v.co = (mi[:3, :3] @ np.array(v.co) + mi[:3, 3]).tolist()
    o.data = me; o['cb_item'] = True; print('SET', name, len(V), 'verts', len(F), 'faces')


def build_b1_loop(H):
    """m3L4: one closed DLO loop (upper bead + lower rail, round turns) unioned with the capped header strand; the header's
    centre cap (y = 0) is removed after the union and the Mirror welds it."""
    (_, Q, dlo_in), (_, Wj, IN) = bead_path(H)
    L = loop_path(H, Q); VL, FL = sweep_closed(H, L, dlo_in, BEAD_W, BEAD_H, BEAD_LIFT, closed=True)
    Wj = fillet_open(Wj)
    wl = float(os.environ.get('CB_WS_LIFT', BEAD_LIFT)); lift = wl + (BEAD_LIFT - wl) * JOIN_TT   # m4G: header strand lift, fading to the loop's at the join
    VW, FW = sweep_centred(H, Wj, JOIN_WS_IN, dlo_in, JOIN_TT, BEAD_W, BEAD_H, lift)
    VW[:4, 1] = 0.0
    nov = int(round(JOIN_OV / 0.08)) + 6                     # overlap rings (+ the last link samples) sit strictly inside the loop
    for r in range(len(Wj) - nov, len(Wj)):
        R = VW[4 * r:4 * r + 4]; c = R.mean(0); VW[4 * r:4 * r + 4] = c + 0.8 * (R - c)
    V, F = boolean_union(VL, FL, VW, FW)
    F = [f for f in F if not (np.abs(V[list(f), 1]) < 1e-5).all()]
    used = sorted({i for f in F for i in f}); rm = {o: n for n, o in enumerate(used)}
    V = V[used]; F = [tuple(rm[i] for i in f) for f in F]
    set_mesh('dlo_chrome', V, F)
    md = [m for m in P1._bl()[0].data.objects['dlo_chrome'].modifiers if m.type == 'MIRROR'][0]
    if os.environ.get('CB_CEND_FILL') == '1': build_cend_fill(H, L)
    md.use_mirror_merge = True; md.merge_threshold = 0.002; print('B1 loop chrome', len(V), 'verts', len(F), 'faces; mirror merge on')


def build_cend_fill(H, L):
    """m4G C-end: a paint plug 0.04 under the skin, outside the bead's outer path, closing the opening's acute rear tip that
    the 1.2 round turn no longer covers (the dark tab). Hidden by the body wherever the skin exists; mirrored in y."""
    bpy = P1._bl()[0]; x0, x1, z0, z1, st = 38.5, 42.6, 29.8, 34.0, 0.1
    Ln = L[L[:, 1] < 0][:, [0, 2]]
    xs, zs = np.arange(x0, x1 + 1e-6, st), np.arange(z0, z1 + 1e-6, st); nx, nz = len(xs), len(zs)
    Y = np.full((nz, nx), np.nan)
    for j, z in enumerate(zs):
        for i, x in enumerate(xs):
            q, _ = ray_y(H, np.r_[x, 0, z])
            if q is not None and q[1] < -20.0: Y[j, i] = q[1]
    hit = ~np.isnan(Y); hj, hi = np.nonzero(hit)
    for j, i in zip(*np.nonzero(~hit)):   # inverse-distance fill from the skin hits
        d = np.hypot(hj - j, hi - i) + 1e-9; k = np.argsort(d)[:12]; w = 1 / d[k] ** 2; Y[j, i] = (w * Y[hj[k], hi[k]]).sum() / w.sum()
    Y = Y + float(os.environ.get('CB_FILL_DEPTH', 0.04))
    cen = np.array([[x + st / 2, z + st / 2] for z in zs[:-1] for x in xs[:-1]]); a, b = Ln, np.roll(Ln, -1, 0); inside = np.zeros(len(cen), bool)
    for (ax, az), (bx, bz) in zip(a, b):
        c_ = ((az > cen[:, 1]) != (bz > cen[:, 1])) & (cen[:, 0] < (bx - ax) * (cen[:, 1] - az) / (bz - az + 1e-12) + ax); inside ^= c_
    dmin = np.array([np.min(np.hypot(Ln[:, 0] - c[0], Ln[:, 1] - c[1])) for c in cen])
    keep = ~inside & (dmin < float(os.environ.get('CB_FILL_BAND', 9.0))) & (cen[:, 0] > float(os.environ.get('CB_FILL_X0', 38.5)))
    V, F, vid = [], [], {}
    def v(j, i, sgn):
        k = (j, i, sgn)
        if k not in vid: vid[k] = len(V); V.append((xs[i], sgn * Y[j, i], zs[j]))
        return vid[k]
    for c in np.nonzero(keep)[0]:
        j, i = divmod(int(c), nx - 1)
        for sgn in (1, -1):
            f = (v(j, i, sgn), v(j, i + 1, sgn), v(j + 1, i + 1, sgn), v(j + 1, i, sgn)); F.append(f if sgn > 0 else f[::-1])
    me = bpy.data.meshes.new('body_cend'); me.from_pydata(V, [], F); me.update()
    body = bpy.data.objects['body']; me.materials.append(body.data.materials[0])
    o = bpy.data.objects.new('body_cend', me); (body.users_collection[0]).objects.link(o); o['cb_item'] = True
    print('B1 C-end fill', len(V), 'verts', len(F), 'faces, skin hits', int(hit.sum()), 'of', hit.size)


def build_b1(H):
    if os.environ.get('CB_LOOP') == '1': return build_b1_loop(H)
    VV, FF, n0 = [], [], 0
    for nm, P, inside in bead_path(H):
        V, F = sweep_rect(H, P, inside, BEAD_W, BEAD_H, BEAD_LIFT, cap=(True, nm == 'dlo'))
        if nm == 'ws': F = [f for f in F if f != (3, 2, 1, 0)]          # the header's centre end is welded by the mirror
        VV.append(V); FF += [tuple(np.array(f) + n0) for f in F]; n0 += len(V)
    lip = json.loads(os.environ.get('CB_KEEP_LIP', 'null'))   # keep BASE's chrome lip over the tub top (x range, z min)
    if lip:
        bpy = P1._bl()[0]; o = bpy.data.objects['dlo_chrome']; M = np.array(o.matrix_world)
        Vb = np.array([M[:3, :3] @ np.array(v.co) + M[:3, 3] for v in o.data.vertices]); keep = {}
        for pf in o.data.polygons:
            idx = list(pf.vertices); P = Vb[idx]
            if (P[:, 0] > lip[0]).all() and (P[:, 0] < lip[1]).all() and (P[:, 2] > lip[2]).all():
                FF.append(tuple(keep.setdefault(i, n0 + len(keep)) for i in idx))
        VV.append(Vb[sorted(keep, key=keep.get)]); print('B1 kept BASE lip faces', len(keep), 'verts')
    set_mesh('dlo_chrome', np.concatenate(VV), FF)


# ---------------------------------------------------------------- B3 divider, B2 B-pillar
def qy(z): return QPLANE[0] * z + QPLANE[1]


def bar(P, nplane, w, d, ext=(0.0, 0.0)):
    """Straight-section bar along P: width w across P in the plane (normal nplane), depth d along nplane."""
    t0 = P[1] - P[0]; t1 = P[-1] - P[-2]
    if ext[0] or ext[1]: P = np.r_[P[:1] - ext[0] * t0 / np.linalg.norm(t0), P, P[-1:] + ext[1] * t1 / np.linalg.norm(t1)]
    V, F = [], []
    for i, p in enumerate(P):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t); b = np.cross(nplane, t); b /= np.linalg.norm(b)
        V += [p - w / 2 * b - d / 2 * nplane, p + w / 2 * b - d / 2 * nplane, p + w / 2 * b + d / 2 * nplane, p - w / 2 * b + d / 2 * nplane]
        if i:
            a, c = 4 * (i - 1), 4 * i
            for k in range(4): F.append((a + k, a + (k + 1) % 4, c + (k + 1) % 4, c + k))
    m = 4 * (len(P) - 1); F += [(3, 2, 1, 0), (m, m + 1, m + 2, m + 3)]
    return np.array(V), F


def build_b3():
    """Addendum 1.4: a black bar 0.30 wide on the d8X divider centreline in the quarter-glass plane, from under the
    chrome bead to the belt (no door-glass channel)."""
    P = resample(curve('divider', 400), 0.1); n = np.array([0.0, 1.0, -QPLANE[0]]); n /= np.linalg.norm(n)
    fr = os.environ.get('CB_DIV_FRONT')
    if fr is not None:   # m3L4: outer face DIV_FRONT outboard of quarter_panel's outer surface at every station (+-w/2), ends included
        t0 = P[1] - P[0]; t1 = P[-1] - P[-2]
        P = np.r_[P[:1] - 0.45 * t0 / np.linalg.norm(t0), P, P[-1:] + float(os.environ.get('CB_DIV_EXT1', 0.6)) * t1 / np.linalg.norm(t1)]
        bpy, Vector = P1._bl()[0], P1._bl()[2]; qp = bpy.data.objects['quarter_panel']; Vq, Tq, Nq = P1.eval_mesh(qp); Hq = P1.Host('qp', Vq, Tq, Nq)
        sh = []
        for i, p in enumerate(P):
            t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; b = np.cross(n, t); b /= np.linalg.norm(b); d = 0.0
            for o in (-DIV_W / 2, 0.0, DIV_W / 2):
                loc, *_ = Hq.bvh.ray_cast(Vector(p + o * b - 3.0 * n), Vector(n), 6.0)
                if loc is not None: d = max(d, float((p + o * b - np.array(loc)) @ n) - DIV_D / 2 + float(fr))
            sh.append(d)
        sh = np.array([max(sh[max(0, i - 3):i + 4]) for i in range(len(sh))])
        dirn = np.array([0.0, n[1], 0.0]) / n[1] if os.environ.get('CB_DIV_FRONT_Y') == '1' else n   # pure-y move: same normal offset, no in-view drift
        P = P - sh[:, None] * dirn; print('B3 divider outboard shift', round(float(sh.min()), 3), round(float(sh.max()), 3), 'stations', len(P))
        V, F = bar(P, n, DIV_W, DIV_D); set_mesh('divider', V, F); return
    V, F = bar(P, n, DIV_W, DIV_D, ext=(0.45, 0.6)); set_mesh('divider', V, F)


def build_b2(H):
    """A flush black plate over the B-pillar: x 1.9-5.7 (photo-side pillar width; covers the light sliver ahead of
    b_top), from 0.3 below the belt up to 0.15 under the bead's outer edge (dlo_top), flared over the top 1.3 by 1.6 a
    side so the window-corner wedges are black. Its plane is fitted to the pillar skin, 0.05 outboard of every skin
    point under it."""
    X0, X1, FL, FH = 1.9, 5.7, 1.6, 1.3
    dl = curve('dlo_top', 3000); top = dl[dl[:, 2] > 42.0]; o = np.argsort(top[:, 0]); top = top[o]
    ztop = lambda x: np.interp(x, top[:, 0], top[:, 2]) - B2_TOP
    zb = curve('belt', 800); zbelt = np.interp(0.5 * (X0 + X1), zb[:, 0], zb[:, 2]) - 0.3
    BF = os.environ.get('CB_B2_BELTFIT')   # m3L4: plate foot trimmed to the fitted belt z(x) + BF (no drop below it)
    zbf = lambda x: float(np.interp(x, zb[:, 0], zb[:, 2])) + float(BF or 0)
    S = []
    for x in np.linspace(X0 - B2_FOOT, X1 + B2_FOOT, 11):
        for z in np.linspace(zbelt, ztop(x) - 0.3, 30):
            q, _ = ray_y(H, (x, 0, z))
            if q is not None and abs(q[1]) > 15: S.append(q)
    S = np.array(S); A = np.c_[np.ones(len(S)), S[:, 0], S[:, 2]]; c = np.linalg.lstsq(A, S[:, 1], rcond=None)[0]
    r = S[:, 1] - A @ c; off = r.min() - 0.05
    zb_ = np.linspace(S[:, 2].min(), S[:, 2].max(), 12)       # per-height offset: the sill bulge must not cover the plate's foot
    ob_ = np.array([r[np.abs(S[:, 2] - z) < 0.6].min() if (np.abs(S[:, 2] - z) < 0.6).any() else r.min() for z in zb_]) - 0.05
    yp = lambda x, z: c[0] + c[1] * x + c[2] * z + (float(np.interp(z, zb_, ob_)) if B2_ROWFIT else off)
    nx, nz = 10, 40; V, F = [], []
    for j in range(nz + 1):
        u = j / nz
        for i in range(nx + 1):
            v = i / nx; zb0 = zbf(X0 - B2_FOOT + (X1 - X0 + 2 * B2_FOOT) * v) if BF is not None else zbelt
            zz = zb0 + (ztop(X0 + (X1 - X0) * v) - zb0) * u
            ft = B2_FOOT * np.clip(1 - (zz - zb0) / float(os.environ.get('CB_B2_FOOT_H', 2.5)), 0, 1)   # foot tabs over the sill, tapering out by belt + FOOT_H
            x_top = X0 - FL + (X1 - X0 + 2 * FL) * v; x_low = X0 - ft + (X1 - X0 + 2 * ft) * v
            if BF is not None: zb0 = zbf(x_low)
            zt = ztop(x_top); z = zb0 + (zt - zb0) * u
            f = np.clip((z - (zt - FH)) / FH, 0, 1)         # 0 below the flare, 1 at the top edge
            x = x_low + f * (x_top - x_low); z = min(z, ztop(x)); V.append((x, yp(x, z), z))
    for j in range(nz):
        for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    V = np.array(V); nV = len(V); Vb = V + [0, 0.25, 0]
    F2 = F + [tuple(np.array(f[::-1]) + nV) for f in F]
    ring = [j * (nx + 1) for j in range(nz + 1)] + [nz * (nx + 1) + i for i in range(1, nx + 1)] + \
           [j * (nx + 1) + nx for j in range(nz - 1, -1, -1)] + list(range(nx - 1, 0, -1))
    for a, b in zip(ring, ring[1:] + ring[:1]): F2.append((b, a, a + nV, b + nV))
    print('B2 plate x', X0, X1, 'flare', FL, FH, 'z', round(zbelt, 3), round(float(ztop(0.5 * (X0 + X1))), 3), 'skin pts', len(S), 'off', round(off, 3))
    set_mesh('b_pillar', np.r_[V, Vb], F2)


def post_corners(points):
    """Round the two window returns on each post, keeping the middle shut and cap fixed."""
    from scipy.interpolate import PchipInterpolator

    grid = points.reshape(2, 199, 20, 3).copy()
    front = [(179, 2.669), (182, 2.61), (184, 2.50), (186, 2.332), (188, 2.123),
             (190, 1.99), (192, 1.94), (193, 2.22), (194, 2.70), (195, 2.99)]
    rear = [(184, 5.943), (186, 6.05), (188, 6.235), (190, 6.403), (192, 6.538),
            (194, 6.69), (195, 6.01), (196, 5.935), (197, 5.885)]
    for edge, bevel, start, stop, knots in ((9, [7, 8, 9, 10, 11, 12], 175, 196, front),
                                            (0, [0, 1, 2, 17, 18, 19], 180, 198, rear)):
        base = grid[0, :, edge, 0]
        rows, x = np.array(knots).T
        anchors = np.r_[start - 1, start, rows, stop:min(stop + 2, len(base))]
        profile = PchipInterpolator(anchors, np.r_[base[start - 1:start + 1], x, base[stop:stop + 2]])
        ix = np.arange(start + 1, stop)
        shift = profile(ix) - base[ix]
        for col in bevel:
            grid[:, ix, col, 0] += shift

    # Taper the inside of the front return behind the header to clear the chrome.
    grid = grid.astype(np.float32).astype(float)
    for row, x in enumerate((2.40, 2.89, 3.07), start=193):
        grid[:, row, 10:13, 0] += x - grid[0, row, 10, 0]
    return grid.reshape(-1, 3).astype(np.float32)


def cmd_post_corners(out):
    import hashlib
    from pathlib import Path
    from paint2 import arr

    bpy = P1._bl()[0]
    dest = Path(out).resolve()
    source = 'ba3f250bca1c15a5fc82d4127eafddddc10bbb3dca480e490790041e6ddb63b5'
    if dest.suffix != '.blend' or dest.exists() or hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() != source:
        raise ValueError('Use Step 222 and a new output file')
    obj = bpy.data.objects['b_pillar']
    m = obj.data
    if (not obj.matrix_world.is_identity or len(m.vertices) != 7960 or len(m.polygons) != 15912
            or len(m.loops) != 3 * len(m.polygons) or m.has_custom_normals or m.uv_layers):
        raise ValueError('Unexpected B-pillar sections')
    sys.path.insert(0, os.environ['ANTARES_BPYLIB'])
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    q = post_corners(p)
    moved = np.flatnonzero(np.any(p != q, axis=1))
    if (len(moved) != 444 or not np.isfinite(q).all() or np.abs(q - p).max() > 1.041
            or not np.array_equal(p[:, 1:], q[:, 1:]) or not np.array_equal(q[:3980], q[3980:] * [1, -1, 1])
            or np.any(np.isin(moved % 20, [3, 4, 5, 6, 13, 14, 15, 16]))
            or not np.all(np.isin(moved // 20 % 199, np.arange(176, 198)))):
        raise ValueError('Unexpected reach of B-pillar returns')
    tri = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    local = tri[np.isin(tri, moved).any(axis=1)]

    def normals(points):
        a, b, c = points[local].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    old, new = normals(p), normals(q.astype(float))
    if np.any(np.einsum('ij,ij->i', old, new) <= 0) or np.linalg.norm(new, axis=1).min() < .002:
        raise ValueError('Folded or collapsed B-pillar face')
    m.vertices.foreach_set('co', q.ravel())
    m.update()
    bpy.context.view_layer.update()
    print('B-pillar returns', len(moved), 'peak mm', np.abs(q - p).max(), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)


def build(items, save):
    bpy = P1._bl()[0]
    if 'cage' in items or 'top' in items or 'side' in items:
        off = json.loads(os.environ.get('CB_EDGE_OFF', '[0,0,0]'))
        cage_edit(top='cage' in items or 'top' in items, side='cage' in items or 'side' in items, edge_off=off)
    if os.environ.get('CB_REFAIR'): refair(json.loads(os.environ['CB_REFAIR']), int(os.environ.get('CB_REFAIR_IT', 2)))
    H = skin_host()
    if 'b1' in items: build_b1(H)
    if 'b3' in items: build_b3()
    if 'b2' in items: build_b2(H)
    for o in bpy.data.objects:
        if o.type == 'CAMERA': bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=save); print('SAVED', save)


def refair(sites, it):
    """B6 local re-fair (m3L4): cage vertices within r of a kink site move toward their 1-ring average, weight a at the
    site fading linearly to 0 at r (r ~ one vertex: the corner alone; r + 3 mm: fallback 1's faded collar)."""
    bpy = P1._bl()[0]; me = bpy.data.objects['body'].data
    C = np.array([v.co for v in me.vertices]); nb = {}
    for f in me.polygons:
        vs = list(f.vertices)
        for i in range(len(vs)): nb.setdefault(vs[i], set()).update((vs[i - 1], vs[(i + 1) % len(vs)]))
    for _ in range(it):
        D = C.copy()
        for x, y, z, r, a in sites:
            d = np.linalg.norm(C - np.array([x, y, z]), axis=1)
            for i in np.where(d < r)[0]:
                if int(i) in json.loads(os.environ.get('CB_REFAIR_PIN', '[]')): continue   # pinned (B4's screen corner)
                w = a * (1 - d[i] / r) if r > 2.6 else a
                D[i] = C[i] + w * (C[list(nb[i])].mean(0) - C[i])
        C = D
    C0 = np.array([v.co for v in me.vertices])
    for i in np.where(np.linalg.norm(C - C0, axis=1) > 1e-6)[0]:
        me.vertices[i].co = C[i].tolist(); print('REFAIR', i, np.round(C0[i], 3).tolist(), '->', np.round(C[i], 3).tolist(), 'd', round(float(np.linalg.norm(C[i] - C0[i])), 3))
    me.update()


TOP_ROW = (405, 404, 403, 402)                       # rear-screen top boundary row (x 27.4), 405 on the centreline
CORNER = 401
SIDE_ROW = (416, 423, 430, 437, 444, 451, 458, 465, 476)   # rear-screen side edge (C-pillar inner edge)
HEEL_COLLAR = {458: 457, 465: 464, 476: 475}         # interior collar vertices (all in M3) of the side row
SCREEN_LOOP = (489, 488, 487, 476, 465, 458, 451, 444, 437, 430, 423, 416, 401, 402, 403, 404, 405)
MOVE_CAP = 2.0                                       # Addendum 3: every moved M3c vertex |delta| <= 2.0


def body_section_edge(y0, xr=(20.0, 34.0), slope=-1.5):
    """Visible rear-screen top edge at station y = y0: the full-stack body (Booleans off, render levels) cut by the plane
    y = y0; the top envelope z(x) over 0.02 bins; the edge is the first x past the crown where dz/dx < slope."""
    bpy = P1._bl()[0]; body = bpy.data.objects['body']; saved = P1._set_levels('render')
    V, T, _ = P1.eval_mesh(body, disable=('BOOLEAN',))
    for m, v in saved: m.levels = v
    return _section_edge(V, T, y0, xr, slope)


def _section_edge(V, T, y0, xr=(20.0, 34.0), slope=-1.5):
    A = V[T]; d = A[:, :, 1] - y0; s = np.sign(d); cut = (s.min(1) < 0) & (s.max(1) > 0); A, d = A[cut], d[cut]; pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        m = d[:, a] * d[:, b] < 0; t = d[m, a] / (d[m, a] - d[m, b]); pts.append(A[m, a] + (A[m, b] - A[m, a]) * t[:, None])
    P = np.concatenate(pts)
    if not len(P): return None
    P = P[(P[:, 0] > xr[0]) & (P[:, 0] < xr[1]) & (P[:, 2] > 38)]
    bins = np.arange(xr[0], xr[1], 0.02); idx = np.digitize(P[:, 0], bins); zt = np.full(len(bins), np.nan)
    for k in np.unique(idx):
        if 0 < k < len(bins): zt[k] = P[idx == k, 2].max()
    ok = ~np.isnan(zt); bx, bz = bins[ok], zt[ok]; pk = np.argmax(bz)
    for k in range(pk, len(bx) - 1):           # the roof skin ends where the envelope breaks (x gap or z drop)
        if bx[k + 1] - bx[k] > 1.2 or (bz[k] - bz[k + 1]) > 1.5 * (bx[k + 1] - bx[k]) + 0.2: return np.array([bx[k], y0, bz[k]])
    return None


def boundary_limit(C, loop, i):
    k = loop.index(i); a = C[loop[k - 1]] if k > 0 else C[loop[1]] * [1, -1, 1]
    b = C[loop[k + 1]] if k + 1 < len(loop) else C[loop[k - 1]] * [1, -1, 1]
    return (a + 4 * C[i] + b) / 6.0


def cage_edit(top=True, side=True, collar=0.5, edge_off=None):
    # top: M3c rows (403-405) plus 402; side: corner 401 and the side row (M3). m3 variant = side only.
    """Move the screen-loop cage vertices so the boundary limit curve meets the design: top row (M3c) to rs_header plus
    edge_off (the measured cage-to-visible-edge offset), capped at MOVE_CAP; side row (M3) to c_inner; heel collar by
    'collar' x its boundary vertex's move."""
    bpy = P1._bl()[0]; body = bpy.data.objects['body']; me = body.data
    C = np.array([v.co for v in me.vertices]); C0 = C.copy(); loop = list(SCREEN_LOOP)
    rs = curve('rs_header', 400); ci = curve('c_inner', 400); T = {}
    off = np.zeros(3) if edge_off is None else np.array(edge_off)
    if top:
        for i in TOP_ROW:
            j = np.argmin(np.abs(np.abs(rs[:, 1]) - abs(C[i, 1]))); T[i] = rs[j] + off
            T[i][1] = C[i, 1]                                 # keep each vertex's y station: the row moves in x and z only
            T[i][2] += float(os.environ.get('CB_EDGE_TILT', 0.0)) * abs(C[i, 1]) / 10.0   # outboard z bias (cap-bound rows droop)
        for i, dz in zip(TOP_ROW, json.loads(os.environ.get('CB_ROW_DZ', '[0,0,0,0]'))): T[i][2] += dz   # per-row z trim (m3c2)
    if side:
        d = np.linalg.norm(ci[:, None] - rs[None], axis=2); a, b = np.unravel_index(d.argmin(), d.shape)
        T[CORNER] = 0.5 * (ci[a] + rs[b])
        # side row: along c_inner from the corner's meeting point to the heel, spaced as BASE's row (arc length)
        cl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ci, axis=0), axis=1))]; ka = a
        jend = np.argmin(np.abs(ci[:, 0] - C[SIDE_ROW[-1], 0]))
        chain = [CORNER] + list(SIDE_ROW); bl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C0[chain], axis=0), axis=1))]
        for k, i in enumerate(SIDE_ROW, 1):
            sk = cl[ka] + (cl[jend] - cl[ka]) * bl[k] / bl[-1]
            T[i] = np.array([np.interp(sk, cl, ci[:, q]) for q in range(3)])
        lift = float(os.environ.get('CB_SIDE_LIFT', 0.0))   # outward lift of the side row (keeps the widened pillar clear of the tub)
        for i in [CORNER] + list(SIDE_ROW):
            r = T[i] - np.array([T[i][0], 0.0, 30.0]); T[i] = T[i] + lift * r / np.linalg.norm(r)
        T[CORNER][2] += float(os.environ.get('CB_CORNER_DZ', 0.0))   # corner lift: keeps the header from drooping at the corner
    if side:   # m3L4: partial corner / first side-row move (the full corner move covers the far header corner)
        for i, k in ((CORNER, 'CB_CORNER_A'), (SIDE_ROW[0], 'CB_SIDE_A1')):
            al = float(os.environ.get(k, 1.0)); T[i] = C0[i] + al * (T[i] - C0[i])
        T[CORNER][1] = C0[CORNER][1] + float(os.environ.get('CB_CORNER_AY', 1.0)) * (T[CORNER][1] - C0[CORNER][1])   # inboard share only
        T[CORNER][0] = C0[CORNER][0] + float(os.environ.get('CB_CORNER_AX', 1.0)) * (T[CORNER][0] - C0[CORNER][0])   # rearward share only
    ids = list(T); direct = [i for i in ids if i not in TOP_ROW]
    for i in direct: C[i] = T[i]           # side row and corner: cage on the curve (no inverse: it zig-zags the row)
    for _ in range(60):
        for i in [i for i in ids if i in TOP_ROW]:
            C[i] += 0.8 * (T[i] - boundary_limit(C, loop, i))
        for i in TOP_ROW:
            if i in T and (os.environ.get('CB_CAP_M3C_ONLY') != '1' or abs(C0[i, 1]) < 8.0):   # cap binds the M3c verts
                dv = C[i] - C0[i]; n = np.linalg.norm(dv)
                if n > MOVE_CAP: C[i] = C0[i] + dv * (MOVE_CAP - 1e-4) / n
        C[405, 1] = 0.0
    if side and collar:
        for i, c in HEEL_COLLAR.items(): C[c] = C0[c] + collar * (C[i] - C0[i])
    for i in sorted(set(ids) | (set(HEEL_COLLAR.values()) if side and collar else set())):
        me.vertices[i].co = C[i].tolist()
        print('CAGE', i, np.round(C0[i], 3).tolist(), '->', np.round(C[i], 3).tolist(), 'd', round(float(np.linalg.norm(C[i] - C0[i])), 3),
              'limit', np.round(boundary_limit(C, loop, i), 3).tolist() if i in loop else '', 'target', np.round(T[i], 3).tolist() if i in T else 'collar')
    me.update(); return C0, C

# ---------------------------------------------------------------- 3-D probes (B1, B3, B6 crown/eaves, GB7, GC6)
GB7_BOXES = {'M1': (-17.0, -11.0, 20.0, 40.5, 99.0), 'M2': (-12.0, 30.0, 20.0, 41.0, 45.2), 'M3': (24.0, 49.0, 99.0, 31.0, 99.0)}
CAM_SIDE_Q = None


def _polar_outer(P, c, ang_step=0.25):
    """Outer envelope of a section point cloud about centre c (2-D), ordered by angle."""
    d = P - c; a = np.degrees(np.arctan2(d[:, 1], d[:, 0])); r = np.linalg.norm(d, axis=1); b = np.round(a / ang_step).astype(int); out = {}
    for k in np.unique(b):
        m = b == k; j = np.argmax(np.where(m, r, -1)); out[k] = P[j]
    return np.array([out[k] for k in sorted(out)])


def _section_x(V, T, x0):
    A = V[T]; d = A[:, :, 0] - x0; s = np.sign(d); cut = (s.min(1) < 0) & (s.max(1) > 0); A, d = A[cut], d[cut]; pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        m = d[:, a] * d[:, b] < 0; t = d[m, a] / (d[m, a] - d[m, b]); pts.append(A[m, a] + (A[m, b] - A[m, a]) * t[:, None])
    return np.concatenate(pts)


def eave_chord(V, T, x0, ys=(16.9, 17.3), L=2.0):
    """Max departure of the outer section at x = x0 from its 2 mm chords centred at |y| in ys (left side)."""
    P = _section_x(V, T, x0); P = P[(P[:, 1] < -12) & (P[:, 1] > -21) & (P[:, 2] > 38)][:, 1:]
    Q = _polar_outer(P, np.array([0.0, 30.0]), 0.1); Q = Q[np.argsort(np.arctan2(Q[:, 1] - 30, Q[:, 0]))]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; worst = 0.0
    for yc in np.linspace(-ys[1], -ys[0], 9):
        k = np.argmin(np.abs(Q[:, 0] - yc)); s0 = s[k]; m = (s >= s0 - L / 2) & (s <= s0 + L / 2)
        a = np.array([np.interp(s0 - L / 2, s, Q[:, q]) for q in range(2)]); b = np.array([np.interp(s0 + L / 2, s, Q[:, q]) for q in range(2)])
        u = (b - a) / np.linalg.norm(b - a); dd = np.abs(np.cross(u, Q[m] - a)); worst = max(worst, float(dd.max()))
    return worst


def crown(V, T):
    A = V[T]; d = A[:, :, 1] + 0.01; s = np.sign(d); cut = (s.min(1) < 0) & (s.max(1) > 0); A, d = A[cut], d[cut]; pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        m = d[:, a] * d[:, b] < 0; t = d[m, a] / (d[m, a] - d[m, b]); pts.append(A[m, a] + (A[m, b] - A[m, a]) * t[:, None])
    P = np.concatenate(pts); P = P[(P[:, 2] > 38) & (P[:, 0] > -20) & (P[:, 0] < 33)]
    zat = {}
    for x in (-12, -10, 0, 10, 20, 29.2):
        m = np.abs(P[:, 0] - x) < 0.06; zat[str(x)] = float(P[m, 2].max()) if m.any() else None
    return dict(peak=float(P[:, 2].max()), peak_x=float(P[np.argmax(P[:, 2]), 0]), z=zat)


def path_gap(bvh, P, thr=0.30):
    """Longest run along the path P whose nearest chrome surface is farther than thr (a break in the bead)."""
    Vector = P1._bl()[2]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; far = []
    for p in P:
        loc, n, i, d = bvh.find_nearest(Vector(p)); far.append(d is None or d > thr)
    far = np.array(far); best, where, k = 0.0, None, 0
    while k < len(P):
        if far[k]:
            j = k
            while j + 1 < len(P) and far[j + 1]: j += 1
            L = s[min(j + 1, len(P) - 1)] - s[max(k - 1, 0)]
            if L > best: best, where = float(L), (np.round(P[k], 2).tolist(), np.round(P[j], 2).tolist())
            k = j + 1
        else: k += 1
    return best, where


def ring_widths(me_V):
    n = len(me_V) // 4; R = me_V[:4 * n].reshape(n, 4, 3)
    sides = np.stack([np.linalg.norm(R[:, k] - R[:, (k + 1) % 4], axis=1) for k in range(4)], 1); return sides.max(1)


def proj_width(V, view_dir, axis_pts, nb=30):
    """Visible width of a thin bar seen along view_dir: per slab along its projected axis, the spread across it."""
    vd = view_dir / np.linalg.norm(view_dir); e1 = np.cross(vd, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, vd)
    p2 = lambda X: np.c_[X @ e1, X @ e2]; A = p2(axis_pts); t = A[-1] - A[0]; L = np.linalg.norm(t); t /= L; nrm = np.array([-t[1], t[0]])
    Q = p2(V) - A[0]; u = Q @ t; w = Q @ nrm; out = []
    for k in range(nb):
        m = (u > L * (0.1 + 0.8 * k / nb)) & (u <= L * (0.1 + 0.8 * (k + 1) / nb))
        if m.sum() >= 2: out.append(float(w[m].max() - w[m].min()))
    return out


def cam_dir(view):
    import json as _j
    C = _j.load(open(os.path.join(os.path.dirname(DSG), 'cameras', view + '.json'))); w, x, y, z = C['rotation_quat_wxyz']
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return -R[:, 2]


def probe(out, ctrl=None):
    import hashlib
    bpy = P1._bl()[0]; body = bpy.data.objects['body']; R = {}
    if ctrl == 'bump':           # B6 NC: +0.2 crown bump (cage verts near x 0, |y| < 6, top)
        for v in body.data.vertices:
            if abs(v.co[0]) < 4.5 and abs(v.co[1]) < 6 and v.co[2] > 44: v.co[2] += 0.2
        body.data.update()
    if ctrl == 'fold':           # GB7 NC: a fold injected into M3 (one cage vertex carried past its farthest neighbour)
        C = np.array([v.co for v in body.data.vertices]); k = int(np.argmin(np.linalg.norm(C - [40.0, -21.0, 34.0], axis=1)))
        nb = [e.vertices[1] if e.vertices[0] == k else e.vertices[0] for e in body.data.edges if k in e.vertices]
        j = max(nb, key=lambda j: np.linalg.norm(C[j] - C[k]))
        body.data.vertices[k].co = (C[k] + 2.5 * (C[j] - C[k])).tolist(); body.data.update(); R['fold_vertex'] = [k, int(j)]
    if ctrl == 'outside':        # GC6 NC (Addendum 3): a cage vertex at |y| < 8, x < 26 moved 0.05
        C = np.array([v.co for v in body.data.vertices]); k = int(np.argmin(np.linalg.norm(C - [23.15, -2.31, 44.88], axis=1)))
        body.data.vertices[k].co = (C[k] + [0, 0, 0.05]).tolist(); body.data.update(); R['moved_vertex'] = k
    C = np.array([v.co for v in body.data.vertices]); R['cage'] = C.tolist()
    saved = P1._set_levels('render'); V, T, _ = P1.eval_mesh(body, disable=('BOOLEAN',))
    for m, v in saved: m.levels = v
    R['crown'] = crown(V, T); R['eave'] = {str(x): eave_chord(V, T, x) for x in (0.0, 20.0)}
    R['body_eval_nv'] = int(len(V))
    print('CROWN', R['crown'], 'EAVE', R['eave'])
    ch = bpy.data.objects['dlo_chrome']; Vc, Tc, _ = P1.eval_world(ch); bvh = P1._bvh(Vc, Tc)
    Hs = skin_host(); paths = {}
    for nm, P, _ in bead_path(Hs): paths[nm] = P
    R['b1_gap'] = {nm: path_gap(bvh, P) for nm, P in paths.items()}
    mv = np.array([v.co for v in ch.data.vertices]); rw = ring_widths(mv)
    R['b1_width'] = dict(p5=float(np.quantile(rw, 0.05)), p95=float(np.quantile(rw, 0.95)), ratio=float(np.quantile(rw, 0.95) / np.quantile(rw, 0.05)), n=int(len(rw)))
    print('B1', R['b1_gap'], R['b1_width'])
    dv = bpy.data.objects['divider']; Vd, _, _ = P1.eval_world(dv); Vd = Vd[Vd[:, 1] < 0]
    w = proj_width(Vd, cam_dir('photo-side'), curve('divider', 200)); R['b3_width'] = dict(median=float(np.median(w)), p90=float(np.quantile(w, 0.9)), n=len(w))
    print('B3', R['b3_width'])
    R['gb7'] = {k: P1.gc4_counts(new=('dlo_chrome', 'b_pillar', 'divider', 'quarter_panel'), levels=('viewport', 'render'), box=b) for k, b in GB7_BOXES.items()}
    H = {}
    for lv in ('viewport', 'render'):
        saved = P1._set_levels(lv)
        for o in bpy.data.objects:
            if o.name in CB_WRITE or o.type == 'CAMERA': continue
            r = H.setdefault(o.name, dict(type=o.type, hide_render=o.hide_render, hide_viewport=o.hide_viewport, hide=o.hide_get(),
                                          mats=[(m.name if m else None) for m in getattr(o.data, 'materials', [])] if o.data else [],
                                          parent=o.parent.name if o.parent else None, mw=np.round(np.array(o.matrix_world), 6).tolist()))
            if o.type != 'MESH': continue
            Vo, To, _ = P1.eval_world(o)
            r[lv] = dict(pos=P1.mesh_hash(Vo), faces=hashlib.sha1(np.asarray(To, np.int64).tobytes()).hexdigest()[:16], nv=len(Vo))
        for m, v in saved: m.levels = v
    R['hash'] = H; R['body_mods'] = [(m.name, m.type, m.show_viewport, m.show_render) for m in body.modifiers]
    R['body_mats'] = [m.name if m else None for m in body.data.materials]
    json.dump(R, open(out, 'w')); print('PROBE ->', out)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'curves':
        json.dump({n: {str(m): curve(n, m).tolist() for m in (100, 200, 400, 600, 800, 3000)} for n in CURVE_NAMES}, open(a[1], 'w'))
    if a[0] == 'build': build(a[1].split(','), a[2])
    elif a[0] == 'post-corners': cmd_post_corners(a[1])
    elif a[0] == 'edge':
        bpy = P1._bl()[0]; sv = P1._set_levels('render'); V, T, _ = P1.eval_mesh(bpy.data.objects['body'], disable=('BOOLEAN',))
        for y0 in (0.01, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0): print('EDGE', y0, _section_edge(V, T, -y0))
    elif a[0] == 'probe': probe(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'raymap': P1.ca_raymap(a[1], a[2].split(','))
