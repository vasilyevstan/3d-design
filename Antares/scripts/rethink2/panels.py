"""Per-panel P-spline refit of the body, projected onto the existing mesh (r20 cycle 1).

Source of truth for the cycle-1 bonnet and wing refit. Parameters live in agents/ref/panels.json.
The read-only Exterior-study.blend is never written; every run writes a new .blend into OUT.

    python3 Antares/scripts/panels.py all OUT [BLEND] [PHOTO_DIR]   # export, fit, build, render, gates, sheets
    python3 Antares/scripts/panels.py gates OUT        # fail-closed gate runner only (exit 1 on any FAIL/missing)

Blender-side steps (export, build, rays, render, sil) are run by the python3 driver as
    Blender -b BLEND -P panels.py -- STEP OUT [args]
Python3 (numpy + scipy) does the parametrisation, the fit and the gate maths.
"""
import os, sys, json, hashlib, subprocess, time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANT = os.path.dirname(HERE)
CFG = json.load(open(os.path.join(ANT, 'agents', 'ref', 'panels.json')))
BLEND = os.path.join(ANT, CFG['source']['blend'])
CAMS = os.path.join(ANT, 'agents', 'ref', 'cameras')
LINES = os.path.join(ANT, 'agents', 'ref', 'lines')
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
    with open(os.path.join(out, 'panels.log'), 'a') as f:
        f.write(time.strftime('%H:%M:%S ') + msg + '\n')


# ----------------------------------------------------------------------------------------------- mesh helpers (numpy)
def load_body(out):
    d = np.load(os.path.join(out, 'work', 'rq81_body.npz'))
    names = list(d['names'])
    mm = np.unique(names, return_inverse=True)[1][d['mat']]
    paint = list(np.unique(names)).index(CFG['source']['paint_material'])
    return d['co'].astype(np.float64), d['tri'].astype(np.int64), mm, paint


def face_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.linalg.norm(n, axis=1)
    return n / (a[:, None] + 1e-30), a / 2


def vertex_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for c in range(3):
        np.add.at(vn, F[:, c], n)
    return vn / (np.linalg.norm(vn, axis=1)[:, None] + 1e-30)


def edges(V, F):
    """unique edges, manifold flag, the two faces of manifold edges and their dihedral angle (deg)"""
    nv = len(V)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    fi = np.tile(np.arange(len(F)), 3)
    Es = np.sort(E, 1)
    key = Es[:, 0] * nv + Es[:, 1]
    o = np.argsort(key, kind='stable')
    uniq, start, cnt = np.unique(key[o], return_index=True, return_counts=True)
    ev = np.stack([uniq // nv, uniq % nv], 1)
    m2 = cnt == 2
    f1 = fi[o[start[m2]]]
    f2 = fi[o[start[m2] + 1]]
    fn, _ = face_normals(V, F)
    ang = np.degrees(np.arccos(np.einsum('ij,ij->i', fn[f1], fn[f2]).clip(-1, 1)))
    return ev, cnt, m2, f1, f2, ang


def mirror_map(V):
    from scipy.spatial import cKDTree
    d, i = cKDTree(V).query(V * [1, -1, 1])
    return i, float(d.max())


def adjacency(F, nv):
    import scipy.sparse as sp
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(nv, nv)).tocsr()
    return ((A + A.T) > 0).astype(np.float64).tocsr()


# ------------------------------------------------------------------------------------------------------ P-spline
def bspl_basis(t, t0, h, n):
    u = (t - t0) / h
    i = np.floor(u).astype(int)
    f = u - i
    w = np.stack([(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6,
                  f ** 3 / 6], 1)
    return np.clip(i[:, None] + np.arange(4)[None, :], 0, n - 1), w


def design(A, B, a0, b0, h, na, nb):
    import scipy.sparse as sp
    ca, wa = bspl_basis(A, a0, h, na)
    cb, wb = bspl_basis(B, b0, h, nb)
    rows = np.repeat(np.arange(len(A)), 16)
    cols = (ca[:, :, None] * nb + cb[:, None, :]).reshape(-1)
    vals = (wa[:, :, None] * wb[:, None, :]).reshape(-1)
    return sp.csr_matrix((vals, (rows, cols)), shape=(len(A), na * nb))


def diff(n, k):
    import scipy.sparse as sp
    if k == 1:
        return sp.diags([-np.ones(n - 1), np.ones(n - 1)], [0, 1], shape=(n - 1, n))
    return sp.diags([np.ones(n - 2), -2 * np.ones(n - 2), np.ones(n - 2)], [0, 1, 2], shape=(n - 2, n))


def pspline_fit(uv, X, w, h, lam):
    """vector-valued cubic tensor P-spline S(u,v) fitted to X with row weights w; returns S at the samples"""
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    lo = uv.min(0) - 3 * h
    na, nb = (np.ceil((uv.max(0) - uv.min(0) + 6 * h) / h).astype(int) + 4)
    Bm = design(uv[:, 0], uv[:, 1], lo[0], lo[1], h, na, nb)
    Ia, Ib = sp.identity(na), sp.identity(nb)
    Da, Db = diff(na, 2), diff(nb, 2)
    Dab = sp.kron(diff(na, 1), diff(nb, 1))
    P = sp.kron(Da.T @ Da, Ib) + sp.kron(Ia, Db.T @ Db) + 2 * Dab.T @ Dab
    lam_s = lam * len(uv) / (na * nb)
    W = sp.diags(w)
    lu = spl.splu((Bm.T @ W @ Bm + lam_s * P + 1e-8 * sp.identity(na * nb)).tocsc())
    C = lu.solve(np.asarray(Bm.T @ (W @ X)))
    return Bm @ C, int(na * nb)


def lscm(Vp, Fp):
    """free-boundary least-squares conformal map (two pins), scaled to 3D area, principal axis along u"""
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    n, m = len(Vp), len(Fp)
    p0, p1, p2 = Vp[Fp[:, 0]], Vp[Fp[:, 1]], Vp[Fp[:, 2]]
    e1 = p1 - p0
    l1 = np.linalg.norm(e1, axis=1)
    e1 /= l1[:, None]
    nn = np.cross(p1 - p0, p2 - p0)
    a2 = np.linalg.norm(nn, axis=1)
    nn /= a2[:, None]
    e2 = np.cross(nn, e1)
    q = np.zeros((m, 3, 2))
    q[:, 1, 0] = l1
    q[:, 2, 0] = np.einsum('ij,ij->i', p2 - p0, e1)
    q[:, 2, 1] = np.einsum('ij,ij->i', p2 - p0, e2)
    s = 1 / np.sqrt(a2)
    rows, cols, wr, wi = [], [], [], []
    for j, k, l in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        rows.append(np.arange(m))
        cols.append(Fp[:, j])
        wr.append((q[:, k, 0] - q[:, l, 0]) * s)
        wi.append((q[:, k, 1] - q[:, l, 1]) * s)
    rows, cols, wr, wi = map(np.concatenate, (rows, cols, wr, wi))
    Mr = sp.csr_matrix((wr, (rows, cols)), shape=(m, n))
    Mi = sp.csr_matrix((wi, (rows, cols)), shape=(m, n))
    A = sp.bmat([[Mr, -Mi], [Mi, Mr]]).tocsc()
    c = Vp - Vp.mean(0)
    ax = np.linalg.svd(c, full_matrices=False)[2][0]
    t = c @ ax
    ia, ib = int(np.argmin(t)), int(np.argmax(t))
    L = float(np.linalg.norm(Vp[ib] - Vp[ia]))
    pins = np.array([ia, ib, n + ia, n + ib])
    pv = np.array([0.0, L, 0.0, 0.0])
    free = np.setdiff1d(np.arange(2 * n), pins)
    Af, Ap = A[:, free], A[:, pins]
    x = spl.spsolve((Af.T @ Af).tocsc(), -(Af.T @ (Ap @ pv)))
    z = np.zeros(2 * n)
    z[free] = x
    z[pins] = pv
    uv = np.c_[z[:n], z[n:]]
    auv = 0.5 * np.abs((uv[Fp[:, 1], 0] - uv[Fp[:, 0], 0]) * (uv[Fp[:, 2], 1] - uv[Fp[:, 0], 1])
                       - (uv[Fp[:, 2], 0] - uv[Fp[:, 0], 0]) * (uv[Fp[:, 1], 1] - uv[Fp[:, 0], 1]))
    uv *= np.sqrt((a2.sum() / 2) / auv.sum())
    uv -= uv.mean(0)
    R = np.linalg.svd(uv, full_matrices=False)[2]
    uv = uv @ R.T
    # metric distortion of the map (area-scaled conformal factor), reported
    scale = np.sqrt(auv / (a2 / 2) * ((a2.sum() / 2) / auv.sum()))
    return uv, scale


# ------------------------------------------------------------------------------------------------- masks and features
def flood(c, fn, ok_face, f1, f2, barrier, seed):
    import scipy.sparse as sp
    import scipy.sparse.csgraph as cg
    nf = len(c)
    k = ~barrier & ok_face[f1] & ok_face[f2]
    G = sp.coo_matrix((np.ones(k.sum()), (f1[k], f2[k])), shape=(nf, nf))
    _, lab = cg.connected_components(G, directed=False)
    i = int(np.argmin(((c - np.asarray(seed)) ** 2).sum(1) + 1e6 * (~ok_face)))
    return lab == lab[i]


def in_box(P, box):
    x0, x1, y0, y1, z0, z1 = box
    return (P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 1] > y0) & (P[:, 1] < y1) & (P[:, 2] > z0) & (P[:, 2] < z1)


def top_profile(V, F, x0, ys, zlo=20.0):
    """outer (max z) section profile z(y) of the body at station x0"""
    P = V[F]
    s = P[:, :, 0] - x0
    sel = (s.min(1) < 0) & (s.max(1) > 0) & (P[:, :, 2].max(1) > zlo)
    P, s = P[sel], s[sel]
    A, B = [], []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        c = (s[:, a] * s[:, b]) < 0
        t = np.where(c, s[:, a] / np.where(c, s[:, a] - s[:, b], 1), 0)
        A.append(P[:, a] + t[:, None] * (P[:, b] - P[:, a]))
        B.append(c)
    A, B = np.stack(A, 1), np.stack(B, 1)
    k = B.sum(1) == 2
    seg = A[k][B[k]].reshape(-1, 2, 3)[:, :, 1:]
    y0, y1, z0, z1 = seg[:, 0, 0], seg[:, 1, 0], seg[:, 0, 1], seg[:, 1, 1]
    lo, hi = np.minimum(y0, y1), np.maximum(y0, y1)
    out = np.full(len(ys), np.nan)
    for i, y in enumerate(ys):
        m = (lo <= y) & (hi >= y) & (hi > lo)
        if m.any():
            out[i] = (z0[m] + (y - y0[m]) / (y1[m] - y0[m]) * (z1[m] - z0[m])).max()
    return out


def swage_station(V, F, x, ylo, yhi, dy=0.02):
    """step swage at station x: kink = slope drop below the flank baseline; centre = centroid of that drop"""
    ys = np.arange(ylo, yhi, dy)
    z = top_profile(V, F, x, ys)
    s = np.gradient(z, ys)
    i = int(np.nanargmin(s))
    y = ys[i]
    base = np.nanmedian(np.r_[s[(ys > y - 2.0) & (ys < y - 1.0)], s[(ys > y + 1.0) & (ys < y + 2.0)]])
    w = np.clip(base - s, 0, None) * (np.abs(ys - y) < 0.8)
    w = np.where(np.isfinite(w), w, 0)
    yc = float((w * ys).sum() / max(w.sum(), 1e-12))
    return yc, float(base - s[i]), float(s[i])


def trace_swage(V, F):
    """swage centre-line on the left... both sides are mirror images; y here is |y|"""
    sw = CFG['swage']
    xs = np.arange(sw['x_from'], sw['x_to'] + 1e-9, sw['step'])
    mid = (xs > -66) & (xs < -44)
    R0 = np.array([swage_station(V, F, x, sw['y_lo'], sw['y_hi']) for x in xs[mid]])
    line = np.polyfit(xs[mid], R0[:, 0], 1)
    rows = []
    for x in xs:
        yp = np.polyval(line, x)
        rows.append((x,) + swage_station(V, F, x, yp - 1.5, yp + 1.5))
    R = np.array(rows)
    ok = R[:, 2] > 0.2
    for deg in range(1, 8):
        cf = np.polyfit(R[ok, 0], R[ok, 1], deg)
        res = np.abs(np.polyval(cf, R[ok, 0]) - R[ok, 1])
        if res.max() <= sw['spline_resid_max_mm']:
            break
    return dict(stations=R.tolist(), used=ok.tolist(), poly=cf.tolist(), deg=deg, resid_max=float(res.max()),
                x_first=float(R[ok, 0].min()), x_last=float(R[ok, 0].max()))


def grow(mask_v, A, rings, within):
    m = mask_v.copy()
    for _ in range(rings):
        m = m | ((A @ m.astype(np.float64)) > 0) & within
    return m


def swage_y(tr, x):
    """|y| of the swage centre-line; linear continuation beyond the traced span"""
    cf = np.array(tr['poly'])
    a, b = tr['x_first'], tr['x_last']
    xc = np.clip(x, a, b)
    d = np.polyder(cf)
    return np.polyval(cf, xc) + np.polyval(d, xc) * (x - xc)


# ------------------------------------------------------------------------------------------------------------ fit
def panel_masks(V, F, MM, PAINT, E, trimd, tr):
    ev, cnt, m2, f1, f2, ang = E
    fn, _ = face_normals(V, F)
    c = V[F].mean(1)
    fe = CFG['features']
    near = trimd < fe['trim_clear_mm']
    clean = (MM == PAINT) & ~near[F].any(1)
    barrier = (ang > fe['dihedral_deg']) | (MM[f1] != MM[f2])
    bc, wc = CFG['bonnet'], CFG['wing']
    bon = flood(c, fn, clean & in_box(c, bc['box']) & (fn[:, 2] > bc['nz_min']), f1, f2, barrier, bc['seed'])
    wing = flood(c, fn, clean & in_box(c, wc['box']) & (fn[:, 1] < wc['ny_max']), f1, f2, barrier, wc['seed'])
    wing &= ~bon
    # swage bands split the bonnet; a face belongs to a sub-panel only if all three vertices are clear of the band
    ay = np.abs(V[:, 1]) - swage_y(tr, V[:, 0])
    band_v = np.abs(ay) < CFG['swage']['band_mm']
    fy = ay[F]
    centre = bon & (fy < 0).all(1) & ~band_v[F].any(1)
    sideL = bon & (fy > 0).all(1) & ~band_v[F].any(1) & (c[:, 1] < 0)
    wingL = wing & (c[:, 1] < 0)
    sh = trace_shoulder(V, F, wingL)
    masks = dict(bonnet_centre=centre, bonnet_side_L=sideL)
    extra_joint = wingL.copy()
    if sh['split']:
        dz = V[:, 2] - np.polyval(sh['poly'], V[:, 0])
        sband = np.abs(dz) < CFG['wing']['shoulder_band_mm']
        fz = dz[F]
        masks['wing_top_L'] = wingL & (fz > 0).all(1) & ~sband[F].any(1)
        masks['wing_side_L'] = wingL & (fz < 0).all(1) & ~sband[F].any(1)
        inw = np.zeros(len(V), bool)
        inw[F[wing].ravel()] = True
        band_v = band_v | (sband & inw)
    else:
        masks['wing_L'] = wingL
    return masks, dict(bonnet=bon, band_v=band_v, shoulder=sh, wing_joint=extra_joint)


def trace_shoulder(V, F, wmask):
    """Wing shoulder: z where the section normal angle atan2(-ny, nz) crosses the mid-turn angle, per x station.
    The ruling splits the wing there only if the turn is a ridge above shoulder_split_deg."""
    wc = CFG['wing']
    vid = np.unique(F[wmask].ravel())
    vn = vertex_normals(V, F)[vid]
    P = V[vid]
    th = np.degrees(np.arctan2(-vn[:, 1], vn[:, 2]))
    lo, hi, mid = wc['shoulder_top_deg'], wc['shoulder_side_deg'], 0.5 * (wc['shoulder_top_deg'] + wc['shoulder_side_deg'])
    xs, zs, turns, widths = [], [], [], []
    for x0 in np.arange(P[:, 0].min() + 1.0, P[:, 0].max() - 1.0, 0.5):
        s = np.abs(P[:, 0] - x0) < 0.15
        if s.sum() < 30:
            continue
        z, t = P[s, 2], th[s]
        o = np.argsort(-z)
        z, t = z[o], np.maximum.accumulate(t[o])
        if t[0] > lo or t[-1] < hi:
            continue
        za, zb = np.interp(lo, t, z), np.interp(hi, t, z)
        xs.append(x0); zs.append(float(np.interp(mid, t, z)))
        turns.append(hi - lo); widths.append(float(za - zb))
    xs, zs, w = np.array(xs), np.array(zs), np.array(widths)
    keep = np.ones(len(xs), bool)
    for _ in range(5):
        cf = np.polyfit(xs[keep], zs[keep], 3)
        r = np.abs(np.polyval(cf, xs) - zs)
        keep = r < max(0.3, 2.5 * np.median(r[keep]))
    res = float(r[keep].max())
    xs, w = xs[keep], w[keep]
    # ridge strength: turn per mm of section across the shoulder (deg / mm), compared with the ruled 3 deg
    split = bool(len(xs) >= 10 and np.median(w) < 2.0 and (hi - lo) > wc['shoulder_split_deg'])
    return dict(poly=cf.tolist(), stations=len(xs), x_first=float(xs.min()), x_last=float(xs.max()),
                stations_dropped=int((~keep).sum()), resid_max=res, turn_deg=hi - lo, width_mm_p50=float(np.median(w)), width_mm_max=float(w.max()),
                split=split)


def fit_panel(V, F, vn, fmask, E, A, h, lam, lim=None):
    ev, cnt, m2, f1, f2, ang = E
    fe = CFG['features']
    nv = len(V)
    Fp = F[fmask]
    inP = np.zeros(nv, bool)
    inP[Fp.ravel()] = True
    outside = np.zeros(nv, bool)
    outside[F[~fmask].ravel()] = True
    bnd = inP & outside
    # internal features inside the panel (dihedral above the threshold) are boundary rows too
    k = fmask[f1] & fmask[f2] & (ang > fe['dihedral_deg'])
    bnd[ev[m2][k].ravel()] = True
    bnd = grow(bnd, A, fe['rings'], inP)
    vids = np.flatnonzero(inP)
    loc = np.full(nv, -1)
    loc[vids] = np.arange(len(vids))
    t0 = time.time()
    uv, scale = lscm(V[vids], loc[Fp])
    t1 = time.time()
    w = np.where(bnd[vids], fe['boundary_weight'], 1.0)
    S, ncoef = pspline_fit(uv, V[vids], w, h, lam)
    dn = np.einsum('ij,ij->i', S - V[vids], vn[vids])
    # printability as part of the fit (active set): a vertex whose inward move would thin the wall under thin_min is
    # pinned at its limit with the boundary weight and the panel is solved again, so the surface bends smoothly round it
    act = np.zeros(len(vids), bool)
    tgt = V[vids].astype(float).copy()
    nact = []
    if lim is not None:
        lv = lim[vids]
        for _ in range(CFG['gt']['thin_active_iters']):
            new = (dn < lv - 1e-4) & ~act
            if not new.any():
                break
            act |= new
            tgt[act] = V[vids][act] + lv[act, None] * vn[vids][act]
            S, ncoef = pspline_fit(uv, tgt, np.where(act, fe['boundary_weight'], w), h, lam)
            dn = np.einsum('ij,ij->i', S - V[vids], vn[vids])
            nact.append(int(act.sum()))
    t2 = time.time()
    bm = fe['boundary_move_max_mm']
    clipped = int((np.abs(dn[bnd[vids]]) > bm).sum())
    dn[bnd[vids]] = np.clip(dn[bnd[vids]], -bm, bm)
    rep = dict(verts=int(len(vids)), faces=int(fmask.sum()), boundary_rows=int(bnd[vids].sum()),
               boundary_clipped=clipped, thin_active=nact, coeffs=ncoef, h=h, lam=lam,
               map_scale_p5_p95=[float(np.percentile(scale, 5)), float(np.percentile(scale, 95))],
               tangential_p95=float(np.percentile(np.linalg.norm((S - V[vids]) - dn[:, None] * vn[vids], axis=1), 95)),
               lscm_s=round(t1 - t0, 1), fit_s=round(t2 - t1, 1))
    return vids, dn, bnd, rep


def fit(out, variant='0'):
    from scipy.spatial import cKDTree  # noqa: F401
    if variant == 'D':
        fb = dict(CFG['deviation'])
    elif variant.startswith('D'):
        fb = dict(CFG['deviation'], **CFG['deviation_fallbacks'][int(variant[1:]) - 1])
    else:
        fb = dict(CFG['fallbacks'][int(variant)])
    fb.setdefault('lam_bonnet', CFG['bonnet']['lam'] * fb.get('lam_mult', 1.0))
    fb.setdefault('lam_wing', CFG['wing']['lam'] * fb.get('lam_mult', 1.0))
    V32 = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['co']
    V, F, MM, PAINT = load_body(out)
    nv = len(V)
    trimd = np.load(os.path.join(out, 'work', 'trimdist.npz'))['dist']
    E = edges(V, F)
    A = adjacency(F, nv)
    vn = vertex_normals(V, F)
    mi, mdev = mirror_map(V)
    assert mdev < 1e-6, f'body is not mirror-symmetric ({mdev})'
    tr = trace_swage(V, F)
    masks, extra = panel_masks(V, F, MM, PAINT, E, trimd, tr)
    D = np.zeros(nv)
    label = np.zeros(nv, np.int8)
    bnd_all = np.zeros(nv, bool)
    rep = dict(variant=fb, swage=tr, shoulder=extra['shoulder'], panels={})
    codes = dict(bonnet_centre=1, bonnet_side_L=2, wing_L=4, wing_top_L=4, wing_side_L=6)
    t0 = np.load(os.path.join(out, 'work', 'thick0.npz'))['t']
    lim = -np.maximum(t0 - CFG['gt']['thin_min_mm'], 0.0)
    lim = np.maximum(lim, lim[mi])
    for name, fm in masks.items():
        h = fb['h_bonnet'] if name.startswith('bonnet') else fb['h_wing']
        lam = fb['lam_bonnet'] if name.startswith('bonnet') else fb['lam_wing']
        vids, dn, bnd, r = fit_panel(V, F, vn, fm, E, A, h, lam, lim)
        if name == 'bonnet_centre':
            full = np.zeros(nv)
            full[vids] = dn
            dn = 0.5 * (dn + full[mi[vids]])
            label[vids] = 1
        else:
            label[vids] = codes[name]
            label[mi[vids]] = codes[name] + 1
            D[mi[vids]] = dn
        D[vids] = dn
        bnd_all[vids] |= bnd[vids]
        bnd_all[mi[vids]] |= bnd[vids]
        r['move_p99'] = float(np.percentile(np.abs(dn), 99))
        r['move_max'] = float(np.abs(dn).max())
        rep['panels'][name] = r
        log(out, f'fit {name}: ' + json.dumps({k: v for k, v in r.items()}))
    # printability: an inward move may not take the wall under thin_min (nor thin a wall that is already under it)
    nclip = int(((D < lim - 1e-9) & (label > 0)).sum())
    D = np.maximum(D, lim)
    D = np.maximum(D, D[mi])  # keep the pair symmetric: take the less inward of a vertex and its mirror
    rep['thin_clipped'] = nclip
    Vn = V32.copy()
    moved = label > 0
    Vn[moved] = (V[moved] + D[moved, None] * vn[moved]).astype(np.float32)
    mv = np.abs(D[moved])
    rep['move'] = dict(p99=float(np.percentile(mv, 99)), max=float(mv.max()), verts=int(moved.sum()),
                       sym_err=float(np.abs(Vn[mi] * [1, -1, 1] - Vn).max()))
    np.save(os.path.join(out, 'work', f'V_var{variant}.npy'), Vn)
    np.save(os.path.join(out, 'work', 'V_cand.npy'), Vn)
    np.savez(os.path.join(out, 'work', 'labels.npz'), label=label, boundary=bnd_all, band=extra['band_v'],
             bonnet=extra['bonnet'], vn=vn.astype(np.float32), D=D.astype(np.float32),
             **{'f_' + k: v for k, v in masks.items()})
    json.dump(rep, open(os.path.join(out, 'work', f'fit_var{variant}.json'), 'w'), indent=1)
    json.dump(rep, open(os.path.join(out, 'work', 'fit.json'), 'w'), indent=1)
    log(out, 'fit move ' + json.dumps(rep['move']))


# ------------------------------------------------------------------------- A2.1: released boundaries (cycle 1b)
def pspline1d(x, y, h, lam):
    """1-D cubic P-spline (knots h, 2nd-difference penalty) evaluated at x"""
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    x0 = x.min() - 3 * h
    n = int(np.ceil((x.max() - x.min() + 6 * h) / h)) + 4
    ci, w = bspl_basis(x, x0, h, n)
    Bm = sp.csr_matrix((w.ravel(), (np.repeat(np.arange(len(x)), 4), ci.ravel())), shape=(len(x), n))
    D2 = diff(n, 2)
    C = spl.spsolve((Bm.T @ Bm + lam * len(x) / n * (D2.T @ D2) + 1e-9 * sp.identity(n)).tocsc(), Bm.T @ y)
    return Bm @ C


def cot_laplacian(V, F):
    import scipy.sparse as sp
    nv = len(V)
    I, J, W = [], [], []
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        u, v = V[F[:, a]] - V[F[:, c]], V[F[:, b]] - V[F[:, c]]
        cot = np.einsum('ij,ij->i', u, v) / (np.linalg.norm(np.cross(u, v), axis=1) + 1e-30)
        I += [F[:, a], F[:, b]]
        J += [F[:, b], F[:, a]]
        W += [0.5 * cot, 0.5 * cot]
    Wm = sp.coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), shape=(nv, nv)).tocsr()
    return (sp.diags(np.asarray(Wm.sum(1)).ravel()) - Wm).tocsr()


def geodesic_from(V, F, src, limit, region):
    """graph geodesic (edge lengths) from the src vertex set, over faces with all vertices in region; inf beyond limit"""
    import scipy.sparse as sp
    import scipy.sparse.csgraph as cg
    fs = F[region[F].all(1)]
    E = np.concatenate([fs[:, [0, 1]], fs[:, [1, 2]], fs[:, [2, 0]]])
    w = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
    vid = np.unique(fs.ravel())
    loc = np.full(len(V), -1)
    loc[vid] = np.arange(len(vid))
    G = sp.coo_matrix((w, (loc[E[:, 0]], loc[E[:, 1]])), shape=(len(vid), len(vid))).tocsr()
    G = G.maximum(G.T)
    s = loc[np.flatnonzero(src)]
    s = s[s >= 0]
    d = cg.dijkstra(G, directed=False, indices=s, min_only=True, limit=limit)
    out = np.full(len(V), np.inf)
    out[vid] = d
    out[src] = 0.0
    return out


def band_faces(V, F, fmask, allowed, f1, f2, barrier, width):
    """sample band: faces outside the panel, reachable from it without crossing a barrier edge, all three vertices
    within `width` of the panel's boundary vertices"""
    from scipy.spatial import cKDTree
    import scipy.sparse as sp
    import scipy.sparse.csgraph as cg
    nv, nf = len(V), len(F)
    inP = np.zeros(nv, bool)
    inP[F[fmask].ravel()] = True
    out_ = np.zeros(nv, bool)
    out_[F[~fmask].ravel()] = True
    bv = np.flatnonzero(inP & out_)
    near = np.zeros(nv, bool)
    cand_v = np.unique(F[allowed & ~fmask].ravel())
    d = cKDTree(V[bv]).query(V[cand_v], distance_upper_bound=width)[0]
    near[cand_v[np.isfinite(d)]] = True
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    # sliver faces (area under 1e-3 of the panel median) overflow the conformal map; they are not used as samples
    cand = allowed & ~fmask & near[F].all(1) & (ar > 1e-3 * np.median(ar[fmask]))
    use = cand | fmask
    k = ~barrier & use[f1] & use[f2]
    G = sp.coo_matrix((np.ones(k.sum()), (f1[k], f2[k])), shape=(nf, nf))
    _, lab = cg.connected_components(G, directed=False)
    keep = np.isin(lab, np.unique(lab[fmask]))
    return cand & keep


def fit_panel_released(V, F, vn, fmask, sample, E, h, lam, lim):
    """A2.1 panel fit: panel + 2 mm sample band in one LSCM patch; panel-edge rows soft (weight 10, cap 0.15 mm), no
    ring hold; thickness active set as cycle 1. Returns panel vertex ids, their normal move, the boundary rows."""
    ev, cnt, m2, f1, f2, ang = E
    fe, a2 = CFG['features'], CFG['a2']
    nv = len(V)
    inP = np.zeros(nv, bool)
    inP[F[fmask].ravel()] = True
    outside = np.zeros(nv, bool)
    outside[F[~fmask].ravel()] = True
    bnd = inP & outside
    k = fmask[f1] & fmask[f2] & (ang > fe['dihedral_deg'])
    bnd[ev[m2][k].ravel()] = True
    patch = fmask | sample
    vids = np.unique(F[patch].ravel())
    loc = np.full(nv, -1)
    loc[vids] = np.arange(len(vids))
    t0 = time.time()
    uv, scale = lscm(V[vids], loc[F[patch]])
    w = np.where(bnd[vids], a2['boundary_weight'], 1.0)
    S, ncoef = pspline_fit(uv, V[vids], w, h, lam)
    dn = np.einsum('ij,ij->i', S - V[vids], vn[vids])
    pan = inP[vids]
    act = np.zeros(len(vids), bool)
    tgt = V[vids].astype(float).copy()
    nact = []
    lv = lim[vids]
    cap = a2['boundary_cap_mm']
    br = bnd[vids] & pan
    # the 0.15 mm row cap is enforced inside the fit (rows over the cap are pinned at the cap and the patch refitted),
    # so the surface stays smooth; a hard clip of the rows alone leaves a step to the next row
    capd = np.zeros(len(vids))
    for _ in range(CFG['gt']['thin_active_iters'] + 4):
        new = pan & (dn < lv - 1e-4) & ~act
        newc = br & (np.abs(dn) > cap + 1e-4) & ~act
        if not (new.any() or newc.any()):
            break
        capd[newc] = np.sign(dn[newc]) * cap
        act |= new | newc
        off = np.where(br & (capd != 0), np.maximum(capd, lv), lv)
        tgt[act] = V[vids][act] + off[act, None] * vn[vids][act]
        S, ncoef = pspline_fit(uv, tgt, np.where(act, fe['boundary_weight'], w), h, lam)
        dn = np.einsum('ij,ij->i', S - V[vids], vn[vids])
        nact.append(int(act.sum()))
    clipped = int((np.abs(dn[br]) > cap).sum())
    dn[br] = np.clip(dn[br], -cap, cap)
    rep = dict(verts=int(pan.sum()), sample_band_verts=int((~pan).sum()), faces=int(fmask.sum()),
               sample_faces=int(sample.sum()), boundary_rows=int(br.sum()), boundary_clipped=clipped,
               boundary_move_max=float(np.abs(dn[br]).max()), thin_active=nact, coeffs=ncoef, h=h, lam=lam,
               map_scale_p5_p95=[float(np.percentile(scale, 5)), float(np.percentile(scale, 95))],
               fit_s=round(time.time() - t0, 1))
    return vids[pan], dn[pan], bnd, rep


def fit_released(out, variant='E', bonnet_lam=''):
    """Amendment 2.1 candidate: released boundaries, faired swage curves, joint wing (shoulder is a non-crease join),
    cotangent-harmonic fade of the boundary move into the kept geometry over 4 mm geodesic, nothing beyond it moves"""
    from scipy.spatial import cKDTree
    a2, fe = dict(CFG['a2']), CFG['features']
    if bonnet_lam:
        a2['bonnet_lam'] = float(bonnet_lam)
    V32 = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['co']
    V, F, MM, PAINT = load_body(out)
    nv = len(V)
    trimd = np.load(os.path.join(out, 'work', 'trimdist.npz'))['dist']
    E = edges(V, F)
    ev, cnt, m2, f1, f2, ang = E
    A = adjacency(F, nv)
    vn = vertex_normals(V, F)
    mi, mdev = mirror_map(V)
    assert mdev < 1e-6, f'body is not mirror-symmetric ({mdev})'
    tr = trace_swage(V, F)
    masks, extra = panel_masks(V, F, MM, PAINT, E, trimd, tr)
    barrier = (ang > fe['dihedral_deg']) | (MM[f1] != MM[f2])
    # swage crease band (where the swage is traced) blocks the sample band; its faded ends do not
    ay = np.abs(V[:, 1]) - swage_y(tr, V[:, 0])
    sw_band = np.abs(ay) < CFG['swage']['band_mm']
    crease_x = (V[:, 0] >= tr['x_first']) & (V[:, 0] <= tr['x_last'])
    sw_crease_v = sw_band & crease_x
    allowed = (MM == PAINT) & ~sw_crease_v[F].any(1)
    t0 = np.load(os.path.join(out, 'work', 'thick0.npz'))['t']
    lim = -np.maximum(t0 - CFG['gt']['thin_min_mm'], 0.0)
    lim = np.maximum(lim, lim[mi])
    import scipy.sparse.linalg as spl
    detail = a2.get('bonnet_detail_joint', False)
    if detail:
        # the bonnet sub-panels are fitted as one smooth base under the swage: the swage band (|ay| < band_mm) is
        # filled harmonically to give the base data, the move (base fit - base data) is applied to RQ81, so the swage
        # keeps its RQ81 cross-section and the move is smooth across it (separate sub-panel fits changed it 6 deg)
        bm = extra['bonnet']
        inb = np.zeros(nv, bool)
        inb[F[bm].ravel()] = True
        outb = np.zeros(nv, bool)
        outb[F[~bm].ravel()] = True
        fillv = sw_band & inb & ~outb
        Lb = cot_laplacian(V, F[bm])
        fi = np.flatnonzero(fillv)
        H = V.copy()
        H[fi] = spl.splu(Lb[fi][:, fi].tocsc()).solve(-np.asarray(Lb[fi] @ np.where(fillv[:, None], 0.0, V)))
        fits = dict(bonnet=bm, wing_L=extra['wing_joint'])
    else:
        H = V
        fits = dict(bonnet_centre=masks['bonnet_centre'], bonnet_side_L=masks['bonnet_side_L'], wing_L=extra['wing_joint'])
    D = np.full(nv, np.nan)
    rep = dict(variant=variant, a2=a2, swage=tr, shoulder=extra['shoulder'], panels={})
    for name, fm in fits.items():
        h = CFG['deviation']['h_bonnet'] if name.startswith('bonnet') else CFG['deviation']['h_wing']
        lam = a2.get('bonnet_lam', CFG['deviation']['lam_bonnet']) if name.startswith('bonnet') else a2['wing_joint_lam']
        smp = band_faces(V, F, fm, allowed, f1, f2, barrier, a2['sample_band_mm'])
        if name == 'bonnet' and detail:
            vids, dn, bnd, r = fit_panel_released(H, F, vn, fm, smp, edges(H, F), h, lam, lim)
            r['swage_fill_verts'] = int(fillv.sum())
            r['swage_fill_dev_max'] = float(np.linalg.norm(H - V, axis=1).max())
        elif name == 'wing_L' and detail:
            # the shoulder (a 24 deg roll over ~1.5 mm) is kept as RQ81 detail over the joint base the same way: a
            # 2 mm-knot spline through it changed its at-scale fold by 13 deg (median)
            inw = np.zeros(nv, bool)
            inw[F[fm].ravel()] = True
            outw = np.zeros(nv, bool)
            outw[F[~fm].ravel()] = True
            fw = extra['band_v'] & ~sw_band & inw & ~outw
            Lw = cot_laplacian(V, F[fm])
            fi = np.flatnonzero(fw)
            Hw = V.copy()
            Hw[fi] = spl.splu(Lw[fi][:, fi].tocsc()).solve(-np.asarray(Lw[fi] @ np.where(fw[:, None], 0.0, V)))
            vids, dn, bnd, r = fit_panel_released(Hw, F, vn, fm, smp, edges(Hw, F), h, lam, lim)
            r['shoulder_fill_verts'] = int(fw.sum())
            r['shoulder_fill_dev_max'] = float(np.linalg.norm(Hw - V, axis=1).max())
        else:
            vids, dn, bnd, r = fit_panel_released(V, F, vn, fm, smp, E, h, lam, lim)
        if name in ('bonnet_centre', 'bonnet'):
            full = np.zeros(nv)
            full[vids] = dn
            dn = 0.5 * (dn + full[mi[vids]])
        else:
            D[mi[vids]] = dn
        D[vids] = dn
        r['move_max'] = float(np.abs(dn).max())
        rep['panels'][name] = r
        log(out, f'fit1b {name}: ' + json.dumps(r))
    fitted = np.isfinite(D)
    if detail:
        # 1-D fairing of the swage crest of the candidate (knots 3 mm), applied as a gaussian (sigma 2.5 mm) across
        # the swage so the cross-section moves as a whole (a sharp crest-line move changes the crease dihedral)
        xs = np.arange(tr['x_first'], tr['x_last'] + 1e-9, a2['curve_step_mm'])
        ys = swage_y(tr, xs)
        Vc = V + np.nan_to_num(D)[:, None] * vn
        zc = np.array([top_profile(Vc, F, x, np.array([y]))[0] for x, y in zip(xs, ys)])
        ok = np.isfinite(zc)
        zf = pspline1d(xs[ok], zc[ok], a2['curve_knot_mm'], a2['curve_lam'])
        dzx = np.interp(V[:, 0], xs[ok], zf - zc[ok])
        tx = np.clip(np.minimum(V[:, 0] - tr['x_first'], tr['x_last'] - V[:, 0]) / a2['curve_taper_mm'] + 0.5, 0, 1)
        g = np.exp(-ay ** 2 / (2 * a2['curve_sigma_mm'] ** 2)) * tx
        c = dzx * g / np.maximum(vn[:, 2], 0.3)
        sel = fitted & inb & (V[:, 2] > 20.0)
        c = np.clip(c, -a2['curve_move_max_mm'], a2['curve_move_max_mm'])
        D[sel] += c[sel]
        cv_detail = sel & (np.abs(c) > 1e-6)
        cv = cv_detail
        rep['curve'] = dict(stations=int(ok.sum()), z_fair_move_max=float(np.abs(zf - zc[ok]).max()),
                            y_fair_resid_max=float(np.abs(swage_y(tr, xs) - pspline1d(xs, ys, a2['curve_knot_mm'], a2['curve_lam'])).max()),
                            verts=int(cv.sum()), move_max=float(np.abs(c[sel]).max()), sigma_mm=a2['curve_sigma_mm'])
    if not detail:
        # 1-D fairing of the swage centre-lines (knots 3 mm), applied as Dirichlet values on the centre-line vertices
        xs = np.arange(tr['x_first'], tr['x_last'] + 1e-9, a2['curve_step_mm'])
        ys = swage_y(tr, xs)
        zc = np.array([top_profile(V, F, x, np.array([y]))[0] for x, y in zip(xs, ys)])
        ok = np.isfinite(zc)
        zf = pspline1d(xs[ok], zc[ok], a2['curve_knot_mm'], a2['curve_lam'])
        yf = pspline1d(xs, ys, a2['curve_knot_mm'], a2['curve_lam'])
        dz = np.interp(V[:, 0], xs[ok], zf - zc[ok])
        curve_v = (np.abs(ay) < a2['curve_line_mm']) & crease_x & ~fitted
        curve_v &= np.isin(np.arange(nv), np.unique(F[extra['bonnet']].ravel())) | sw_band
        curve_v &= V[:, 2] > 20.0
        rep['curve'] = dict(stations=int(ok.sum()), z_fair_move_max=float(np.abs(zf - zc[ok]).max()),
                            y_fair_resid_max=float(np.abs(yf - ys).max()), verts=int(curve_v.sum()))
    else:
        dz = np.zeros(nv)
        curve_v = np.zeros(nv, bool)
    # harmonic fade: Dirichlet = fitted values (+ faired curve), 0 at >= 4 mm geodesic from the fitted set
    lo, hi = V[fitted].min(0) - a2['fade_mm'] - 2, V[fitted].max(0) + a2['fade_mm'] + 2
    box = (V >= lo).all(1) & (V <= hi).all(1)
    geo = geodesic_from(V, F, fitted, a2['fade_mm'] + 0.5, box)
    free = ~fitted & (geo < a2['fade_mm'])
    import scipy.sparse.linalg as spl
    fsel = free[F].any(1)
    L = cot_laplacian(V, F[fsel])

    def harmonic(Dfix, free_):
        fi = np.flatnonzero(free_)
        Lff = L[fi][:, fi].tocsc()
        lu = spl.splu(Lff)
        Dn = Dfix.copy()
        Dn[fi] = lu.solve(-np.asarray(L[fi] @ np.where(free_[:, None], 0.0, Dfix)))
        return Dn
    # the boundary displacement is extended as a vector (dn * n at the boundary): a scalar move along each kept
    # vertex's own normal shears the small faces at the shut and arch creases (dihedral changes up to 176 deg seen)
    Dfix = np.where(fitted[:, None], np.nan_to_num(D)[:, None] * vn, 0.0)
    Dh = harmonic(Dfix, free)
    dcur = np.clip(dz / np.maximum(vn[:, 2], 0.3), -a2['curve_move_max_mm'], a2['curve_move_max_mm'])
    cv = curve_v & free
    Dfix2 = Dfix.copy()
    cm = np.einsum('ij,ij->i', Dh[cv], vn[cv]) + dcur[cv]
    cm = np.clip(cm, -a2['curve_move_max_mm'], a2['curve_move_max_mm'])
    Dfix2[cv] = Dh[cv] + (cm - np.einsum('ij,ij->i', Dh[cv], vn[cv]))[:, None] * vn[cv]
    Dall = harmonic(Dfix2, free & ~cv)
    Dall = 0.5 * (Dall + Dall[mi] * [1, -1, 1])
    if not detail:
        rep['curve']['move_max'] = float(np.linalg.norm(Dall[cv], axis=1).max()) if cv.any() else 0.0
    else:
        cv = cv_detail
    # printability clip on the normal component (inward moves may not thin a wall under thin_min)
    dnv = np.einsum('ij,ij->i', Dall, vn)
    cl = dnv < lim - 1e-9
    nclip = int(cl.sum())
    Dall[cl] += (lim[cl] - dnv[cl])[:, None] * vn[cl]
    Dall = np.where((cl | cl[mi])[:, None], np.where(cl[:, None], Dall, Dall[mi] * [1, -1, 1]), Dall)
    mag = np.linalg.norm(Dall, axis=1)
    moved = (mag > 0) & (fitted | free)
    Vn = V32.copy()
    Vn[moved] = (V[moved] + Dall[moved]).astype(np.float32)
    fade_max = float(mag[free].max()) if free.any() else 0.0
    rep['fade'] = dict(free_verts=int(free.sum()), fade_mm=a2['fade_mm'], fade_move_max=fade_max,
                       fitted_bnd_max=float(np.abs(D[fitted]).max()), thin_clipped=nclip)
    mv = mag[moved]
    rep['move'] = dict(p99=float(np.percentile(mv, 99)), max=float(mv.max()), verts=int(moved.sum()),
                       sym_err=float(np.abs(Vn[mi] * [1, -1, 1] - Vn).max()))
    # label codes as cycle 1 (G-R2 panel masks unchanged)
    label = np.zeros(nv, np.int8)
    codes = dict(bonnet_centre=1, bonnet_side_L=2, wing_L=4, wing_top_L=4, wing_side_L=6)
    for name, fm in masks.items():
        vids = np.unique(F[fm].ravel())
        label[vids] = codes[name]
        if name != 'bonnet_centre':
            label[mi[vids]] = codes[name] + 1
    np.save(os.path.join(out, 'work', f'V_var{variant}.npy'), Vn)
    np.savez(os.path.join(out, 'work', 'labels.npz'), label=label, boundary=np.zeros(nv, bool), band=extra['band_v'],
             bonnet=extra['bonnet'], vn=vn.astype(np.float32), D=np.einsum('ij,ij->i', Dall, vn).astype(np.float32),
             Dvec=Dall.astype(np.float32), fitted=fitted | fitted[mi],
             free=free, curve=cv, geo=geo.astype(np.float32), moved=moved, sw_band=sw_band, crease_x=crease_x,
             **{'f_' + k: v for k, v in masks.items()}, wing_joint=extra['wing_joint'])
    json.dump(rep, open(os.path.join(out, 'work', f'fit_var{variant}.json'), 'w'), indent=1)
    log(out, f'fit1b {variant} move ' + json.dumps(rep['move']) + ' fade ' + json.dumps(rep['fade']) + ' curve ' + json.dumps(rep['curve']))


def side_jumps(V0, Vv, VN, pts, cand_idx, line_pts, r_line=1.0, s_in=0.15, s_out=1.0, t_half=0.6):
    """normal jump across a line at scale: at each line point a local frame from RQ81 (line direction by PCA of
    nearby line points, surface normal by PCA of nearby surface points), a quadric h(s, t) fitted on each side over
    s_in < |s| < s_out, |t| < t_half; jump = angle between the two side normals at the line point. A smooth surface
    gives ~0 whatever its curvature; a fold gives its angle. Returns (jump RQ81, jump candidate) per point (deg)."""
    from scipy.spatial import cKDTree
    tl = cKDTree(line_pts)
    tv = cKDTree(V0[cand_idx])
    out = []
    for p in pts:
        nb = line_pts[tl.query_ball_point(p, r_line)]
        if len(nb) < 3:
            out.append((np.nan, np.nan))
            continue
        u = np.linalg.svd(nb - nb.mean(0), full_matrices=False)[2][0]
        ids = cand_idx[tv.query_ball_point(p, s_out + 0.3)]
        if len(ids) < 20:
            out.append((np.nan, np.nan))
            continue
        # the outer skin only: the shell's inner wall is within 1.3 mm, so points are kept whose vertex normal agrees
        # with the normal of the nearest vertex (within 60 deg, folds up to 60 deg keep both sides)
        n0 = VN[ids[np.argmin(np.linalg.norm(V0[ids] - p, axis=1))]]
        ids = ids[VN[ids] @ n0 > 0.5]
        q = V0[ids] - p
        n = np.linalg.svd(q - q.mean(0), full_matrices=False)[2][2]
        n = n if n @ n0 > 0 else -n
        n = n - u * (n @ u)
        n /= np.linalg.norm(n)
        d = np.cross(u, n)
        res = []
        for Vm in (V0, Vv):
            qq = Vm[ids] - p
            sc, tc, hc = qq @ d, qq @ u, qq @ n
            nr = []
            for sg in (-1, 1):
                k = (sg * sc > s_in) & (sg * sc < s_out) & (np.abs(tc) < t_half)
                if k.sum() < 12:
                    break
                A = np.stack([np.ones(k.sum()), sc[k], tc[k], sc[k] ** 2, sc[k] * tc[k], tc[k] ** 2], 1)
                c = np.linalg.lstsq(A, hc[k], rcond=None)[0]
                g = np.array([-c[1], -c[2], 1.0])
                nr.append(g / np.linalg.norm(g))
            res.append(np.degrees(np.arccos(np.clip(nr[0] @ nr[1], -1, 1))) if len(nr) == 2 else np.nan)
        out.append(tuple(res))
    return np.array(out)


def voxel_pick(P, size):
    k = np.floor(P / size).astype(np.int64)
    _, i = np.unique(k, axis=0, return_index=True)
    return P[np.sort(i)]


def a3_stations(out, edit_variant='G'):
    """Amendment 3 stations, frozen from RQ81 before any candidate is measured: every 2 mm along the RQ81 feature
    curves near the edit (within 1.5 mm of a vertex the candidate moves), 2 mm skipped at each curve end.
    Curves: swages (traced, faired 3 mm-knot P-spline), swage fade ends and the wing shoulder (joins), and the crease
    curves (dihedral > 20 deg or material border, well-shaped faces only) as a 2 mm Poisson set along the crease
    edges with a local line fit (the faired point and tangent). Writes work/a3_stations.npz."""
    from scipy.spatial import cKDTree
    a3 = CFG['a3']
    B = np.load(os.path.join(out, 'work', 'rq81_body.npz'))
    V, F = B['co'].astype(float), B['tri'].astype(np.int64)
    _, _, MM, PAINT = load_body(out)
    Vv = np.load(os.path.join(out, 'work', f'V_var{edit_variant}.npy')).astype(float)
    movedv = np.any(Vv != V, axis=1)
    tm = cKDTree(V[movedv])
    fn, ar = face_normals(V, F)
    fc = V[F].mean(1)
    tf = cKDTree(fc)
    tr = trace_swage(V, F)
    L = np.load(os.path.join(out, 'work', 'labels.npz'))
    sh = json.load(open(os.path.join(out, 'work', f'fit_var{edit_variant}.json')))['shoulder']
    st = a3['step_mm']
    pts, tans, cls, cid = [], [], [], []

    def surf_point(p, nrm_hint):
        # nearest face centroid on the outer skin
        ids = tf.query_ball_point(p, 0.6)
        ids = [i for i in ids if fn[i] @ nrm_hint > 0.5]
        if not ids:
            return None
        i = ids[int(np.argmin(np.linalg.norm(fc[ids] - p, axis=1)))]
        return fc[i]

    def add_curve(P, kind, c):
        P = np.asarray(P, float)
        if len(P) < 4:
            return
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        sarc = np.r_[0, np.cumsum(seg)]
        if sarc[-1] < 2 * st + 1e-9:
            return
        for sa in np.arange(st, sarc[-1] - st + 1e-9, st):
            q = np.array([np.interp(sa, sarc, P[:, k]) for k in range(3)])
            t = np.array([np.interp(sa + 0.25, sarc, P[:, k]) - np.interp(sa - 0.25, sarc, P[:, k]) for k in range(3)])
            pts.append(q); tans.append(t / np.linalg.norm(t)); cls.append(kind); cid.append(c)
    # swages: faired y(x) and crest z(x) on the RQ81 surface, both sides
    bx = CFG['bonnet']['box']
    for kind, x0, x1 in (('swage', tr['x_first'], tr['x_last']), ('join_fade_front', bx[0] + 1.0, tr['x_first'] + st),
                         ('join_fade_rear', tr['x_last'] - st, bx[1] - 0.2)):
        xs = np.arange(x0, x1 + 1e-9, 0.25)
        if len(xs) < 4:
            continue
        ys = swage_y(tr, xs)
        zc = np.array([top_profile(V, F, x, np.array([y]))[0] for x, y in zip(xs, ys)])
        ok = np.isfinite(zc)
        if ok.sum() < 4:
            continue
        zf = pspline1d(xs[ok], zc[ok], CFG['a2']['curve_knot_mm'], CFG['a2']['curve_lam'])
        yf = pspline1d(xs[ok], ys[ok], CFG['a2']['curve_knot_mm'], CFG['a2']['curve_lam'])
        for sg in (1, -1):
            add_curve(np.c_[xs[ok], sg * yf, zf], kind if kind == 'swage' else 'join_swage_fade', kind + ('R' if sg > 0 else 'L'))
    # shoulder (join): z(x) from the trace, y = outer wing surface at that z
    xs = np.arange(sh['x_first'], sh['x_last'] + 1e-9, 0.25)
    wv = np.unique(F[L['wing_joint']].ravel())
    tw = cKDTree(V[wv][:, [0, 2]])
    P = []
    for x in xs:
        z = np.polyval(sh['poly'], x)
        ids = tw.query_ball_point([x, z], 0.3)
        if len(ids) < 1:
            continue
        P.append([x, float(np.min(V[wv][ids, 1])), z])
    P = np.array(P)
    if len(P) >= 4:
        yf = pspline1d(P[:, 0], P[:, 1], CFG['a2']['curve_knot_mm'], CFG['a2']['curve_lam'])
        zf = pspline1d(P[:, 0], P[:, 2], CFG['a2']['curve_knot_mm'], CFG['a2']['curve_lam'])
        for sg in (-1, 1):
            add_curve(np.c_[P[:, 0], sg * yf, zf], 'join_shoulder', 'shoulder' + ('R' if sg > 0 else 'L'))
    # crease boundaries of the edit (shuts, arch lip, bonnet front edge, bumper top): the edges of the fitted bonnet
    # and wing masks (per-edge dihedral > 20 deg on this mesh is a broad noisy band, not a line: 1 mm PCA ratio p50 0.63)
    Ms = []
    for fm in (L['bonnet'], L['wing_joint']):
        inP = np.zeros(len(V), bool)
        inP[F[fm].ravel()] = True
        outP = np.zeros(len(V), bool)
        outP[F[~fm].ravel()] = True
        sub = F[fm]
        e = np.sort(np.concatenate([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]]), axis=1)
        u, c = np.unique(e, axis=0, return_counts=True)
        be = u[c == 1]
        Mb = V[be].mean(1)
        Ms.append(Mb)
        if fm is L['wing_joint']:
            Ms.append(Mb * [1, -1, 1])
    # each mask edge is its own curve set (the bonnet and wing lips run 0.3-1 mm apart across the shut)
    other = np.array(pts)
    ncr = 0
    for M in Ms:
        # drop crease points on the swage / shoulder curves (measured as their own class)
        if len(other):
            dsw = cKDTree(other).query(M)[0]
            M = M[dsw > 1.5]
        tcm = cKDTree(M)
        order = np.random.default_rng(0).permutation(len(M))
        taken = np.zeros(len(M), bool)
        blocked = np.zeros(len(M), bool)
        for i in order:
            if blocked[i]:
                continue
            nb = tcm.query_ball_point(M[i], 1.0)
            if len(nb) < a3['crease_min_pts']:
                blocked[i] = True
                continue
            Q = M[nb]
            c0 = Q.mean(0)
            sv = np.linalg.svd(Q - c0, full_matrices=False)
            if sv[1][1] / sv[1][0] > a3['crease_line_ratio']:
                blocked[i] = True
                continue
            t = sv[2][0]
            q = c0 + t * ((M[i] - c0) @ t)
            # 2 mm skip at curve ends: crease points must continue 2 mm both ways along t
            fw = tcm.query_ball_point(q + 2.0 * t, 0.6)
            bw = tcm.query_ball_point(q - 2.0 * t, 0.6)
            blocked[tcm.query_ball_point(M[i], st * 0.999)] = True
            if not fw or not bw:
                continue
            pts.append(q); tans.append(t); cls.append('crease'); cid.append('crease')
        ncr += len(M)
    pts, tans = np.array(pts), np.array(tans)
    # keep stations whose 1.5 mm neighbourhood contains a moved vertex
    d = tm.query(pts, distance_upper_bound=a3['near_edit_mm'])[0]
    keep = np.isfinite(d)
    # RQ81 normal: area-weighted face normals within 1 mm; b = t x n
    N = np.zeros_like(pts)
    for i, q in enumerate(pts):
        ids = tf.query_ball_point(q, 1.0)
        if not ids:
            keep[i] = False
            continue
        nn = (fn[ids] * ar[ids, None])
        # outer skin: the faces facing the same way as the area-weighted majority of the faces nearest the point
        i0 = ids[int(np.argmin(np.linalg.norm(fc[ids] - q, axis=1)))]
        nn = nn[fn[ids] @ fn[i0] > 0]
        n = nn.sum(0)
        n -= tans[i] * (n @ tans[i])
        N[i] = n / np.linalg.norm(n)
    np.savez(os.path.join(out, 'work', 'a3_stations.npz'), p=pts[keep], t=tans[keep], n=N[keep],
             cls=np.array(cls)[keep], cid=np.array(cid)[keep])
    log(out, 'a3_stations ' + json.dumps({k: int((np.array(cls)[keep] == k).sum()) for k in sorted(set(cls))}) +
        ' before edit filter ' + json.dumps({k: int((np.array(cls) == k).sum()) for k in sorted(set(cls))}) + f' crease pts {ncr}')


def a3_section(V, F, tf, fc, p, t, n):
    """exact plane section (plane through p, normal t) of the faces near p; returns the connected section points of
    the component nearest p, in plane coordinates (along b = t x n, along n) relative to the anchor"""
    b = np.cross(t, n)
    ids = np.array(tf.query_ball_point(p, 2.2), int)
    if len(ids) == 0:
        return None
    T = F[ids]
    sd = (V[T] - p) @ t
    cross = (np.sign(sd).min(1) < 0) & (np.sign(sd).max(1) > 0)
    T, sd = T[cross], sd[cross]
    if not len(T):
        return None
    keys, P, segs = {}, [], []
    for f, s_ in zip(T, sd):
        ends = []
        for a_, c_ in ((0, 1), (1, 2), (2, 0)):
            if (s_[a_] < 0) != (s_[c_] < 0):
                k = (min(f[a_], f[c_]), max(f[a_], f[c_]))
                if k not in keys:
                    sa, sc = (s_[a_], s_[c_]) if f[a_] < f[c_] else (s_[c_], s_[a_])
                    va, vc = V[k[0]], V[k[1]]
                    w = sa / (sa - sc)
                    keys[k] = len(P)
                    P.append(va + w * (vc - va))
                ends.append(keys[k])
        if len(ends) == 2:
            segs.append(ends)
    P = np.array(P)
    if len(P) < 3:
        return None
    import scipy.sparse as sp
    import scipy.sparse.csgraph as cg
    sg = np.array(segs)
    G = sp.coo_matrix((np.ones(len(sg)), (sg[:, 0], sg[:, 1])), shape=(len(P), len(P)))
    _, lab = cg.connected_components(G, directed=False)
    i0 = int(np.argmin(np.linalg.norm(P - p, axis=1)))
    Pc = P[lab == lab[i0]]
    a = P[i0]
    return np.c_[(Pc - a) @ b, (Pc - a) @ n]


def a3_angle(Q, lo, hi, rms_max, min_pts):
    """two TLS lines either side of the anchor (sign of the b coordinate), points lo..hi mm from it; theta between
    the directions pointing away from the anchor (flat = 180); None when a side is invalid"""
    r = np.linalg.norm(Q, axis=1)
    dirs = []
    for sg in (-1, 1):
        k = (np.sign(Q[:, 0]) == sg) & (r >= lo) & (r <= hi)
        if k.sum() < min_pts:
            return None
        X = Q[k]
        c = X.mean(0)
        u, sv, vt = np.linalg.svd(X - c, full_matrices=False)
        d = vt[0]
        rms = sv[1] / np.sqrt(len(X))
        if rms > rms_max:
            return None
        if d @ c < 0:
            d = -d
        dirs.append(d)
    return float(np.degrees(np.arccos(np.clip(dirs[0] @ dirs[1], -1, 1)))), dirs


def a3_measure(out, tag, Vpath=''):
    """Amendment 3 instrument on a variant: per station theta (RQ81 and variant), delta, validity; verdict per class"""
    from scipy.spatial import cKDTree
    a3 = CFG['a3']
    B = np.load(os.path.join(out, 'work', 'rq81_body.npz'))
    V0, F = B['co'].astype(float), B['tri'].astype(np.int64)
    if tag == 'rq81':
        Vv = V0
    else:
        Vv = np.load(Vpath or os.path.join(out, 'work', f'V_var{tag}.npy')).astype(float)
    S = np.load(os.path.join(out, 'work', 'a3_stations.npz'))
    tf0 = cKDTree(V0[F].mean(1))
    tfv = cKDTree(Vv[F].mean(1))
    th0, th1 = np.full(len(S['p']), np.nan), np.full(len(S['p']), np.nan)
    for i, (p, t, n) in enumerate(zip(S['p'], S['t'], S['n'])):
        for Vm, tf, th in ((V0, tf0, th0), (Vv, tfv, th1)):
            Q = a3_section(Vm, F, tf, None, p, t, n)
            if Q is None:
                continue
            r = a3_angle(Q, a3['band_lo_mm'], a3['band_hi_mm'], a3['rms_max_mm'], a3['min_pts'])
            if r is not None:
                th[i] = r[0]
    d = th1 - th0
    res = dict(tag=tag, classes={})
    for c in sorted(set(S['cls'])):
        m = S['cls'] == c
        v0, v1 = np.isfinite(th0[m]), np.isfinite(th1[m])
        both = v0 & v1
        lim = a3['tol_join_deg'] if c.startswith('join') else a3['tol_crease_deg']
        p95 = float(np.percentile(np.abs(d[m][both]), 95)) if both.any() else None
        valid = bool(v0.mean() >= a3['valid_min'] and v1.mean() >= a3['valid_min'])
        res['classes'][c] = dict(stations=int(m.sum()), valid_rq81=float(v0.mean()), valid_cand=float(v1.mean()),
                                 valid=valid, p95=p95, max=float(np.abs(d[m][both]).max()) if both.any() else None,
                                 limit=lim, ok=bool(valid and p95 is not None and p95 <= lim),
                                 worst_at=S['p'][m][both][np.argmax(np.abs(d[m][both]))].tolist() if both.any() else None)
    np.savez(os.path.join(out, 'work', f'a3_{tag}.npz'), th0=th0, th1=th1)
    json.dump(res, open(os.path.join(out, 'work', f'a3_{tag}.json'), 'w'), indent=1)
    for c, r in res['classes'].items():
        print('A3 %-8s %-16s n %4d valid %.2f/%.2f p95 %s max %s lim %.1f %s' % (
            tag, c, r['stations'], r['valid_rq81'], r['valid_cand'], None if r['p95'] is None else round(r['p95'], 3),
            None if r['max'] is None else round(r['max'], 3), r['limit'], 'ok' if r['ok'] else 'FAIL'))
    return res


def a3_controls(out):
    """A3 controls: RQ81 offset 0.1 mm along vertex normals (OFF01), 30% flattened crease (FLAT30)"""
    from scipy.spatial import cKDTree
    a3 = CFG['a3']
    B = np.load(os.path.join(out, 'work', 'rq81_body.npz'))
    V0, F = B['co'].astype(float), B['tri'].astype(np.int64)
    vn = vertex_normals(V0, F)
    np.save(os.path.join(out, 'work', 'V_varOFF01.npy'), (V0 + 0.1 * vn).astype(np.float32))
    S = np.load(os.path.join(out, 'work', 'a3_stations.npz'))
    tf0 = cKDTree(V0[F].mean(1))
    Vf = V0.copy()
    tp = cKDTree(S['p'])
    # per station: the flattening plane through the anchor, spanned by t and the bisector of the two side lines
    # that lies across the fold (d1 - d2); vertices within 2 mm of the curve move 30% of the way to it
    planes = {}
    for i, (p, t, n) in enumerate(zip(S['p'], S['t'], S['n'])):
        Q = a3_section(V0, F, tf0, None, p, t, n)
        if Q is None:
            continue
        r = a3_angle(Q, a3['band_lo_mm'], a3['band_hi_mm'], 1e9, a3['min_pts'])
        if r is None:
            continue
        b = np.cross(t, n)
        d1, d2 = [dd[0] * b + dd[1] * n for dd in r[1]]
        w = d1 - d2
        w /= np.linalg.norm(w)
        pn = np.cross(t, w)
        a = Q[np.argmin(np.linalg.norm(Q, axis=1))]
        planes[i] = (p + a[0] * b + a[1] * n, pn / np.linalg.norm(pn))
    d, j = tp.query(V0, distance_upper_bound=2.0)
    for v in np.flatnonzero(np.isfinite(d)):
        if j[v] in planes:
            o, pn = planes[j[v]]
            Vf[v] -= 0.3 * ((V0[v] - o) @ pn) * pn
    np.save(os.path.join(out, 'work', 'V_varFLAT30.npy'), Vf.astype(np.float32))
    log(out, f'a3_controls: OFF01, FLAT30 ({len(planes)} station planes)')


def a2_checks(out, variant='E', path=''):
    """A2.1 checks on the candidate: crease dihedral within 2 deg of RQ81 (edge creases and swage profiles), normal jump
    <= 0.5 deg at the non-crease joins, curve move and boundary cap, and hash-identical beyond the 4 mm fade"""
    a2, fe, sw = CFG['a2'], CFG['features'], CFG['swage']
    B = np.load(os.path.join(out, 'work', 'rq81_body.npz'))
    V0, F = B['co'], B['tri'].astype(np.int64)
    Vv = np.load(path or os.path.join(out, 'work', f'V_var{variant}.npy'))
    L = np.load(os.path.join(out, 'work', 'labels.npz'))
    _, _, MM, PAINT = load_body(out)
    moved = np.any(Vv != V0, axis=1)
    near = moved | (L['geo'] < a2['fade_mm'] + 1.0)
    fs = np.flatnonzero(near[F].any(1))
    sub = F[fs]
    ev, cnt, m2, f1, f2, ang0 = edges(V0.astype(float), sub)
    _, _, _, _, _, ang1 = edges(Vv.astype(float), sub)
    e2 = ev[m2]
    _, ar = face_normals(V0.astype(float), sub)
    le = np.max([np.linalg.norm(V0[sub[:, i]] - V0[sub[:, (i + 1) % 3]], axis=1) for i in range(3)], 0)
    hg = 2 * ar / le
    # sliver faces (height under 0.02 mm, a fifth of the median edge) have no meaningful normal: a 0.002 mm relative
    # move flips them; they are reported separately (D has 72 such flips, all under 0.02 mm high)
    solid = np.minimum(hg[f1], hg[f2]) >= CFG['a2']['sliver_height_mm']
    touch = moved[e2].any(1) & solid
    res_sliver = float(np.abs(ang1 - ang0)[moved[e2].any(1) & ~solid].max()) if (moved[e2].any(1) & ~solid).any() else 0.0
    crease = touch & ((ang0 > fe['dihedral_deg']) | (MM[fs][f1] != MM[fs][f2]))
    dA = np.abs(ang1 - ang0)
    res = dict(variant=variant)
    res['crease_edges'] = dict(n=int(crease.sum()), max_deg=float(dA[crease].max()) if crease.any() else 0.0,
                               at=V0[e2[crease][np.argmax(dA[crease])]].mean(0).tolist() if crease.any() else None)
    # non-crease joins: shoulder band of the joint wing fit and the faded swage ends, all edges inside them
    sband = L['band'] & ~L['sw_band']
    bx = CFG['bonnet']['box']
    fade_end = L['sw_band'] & ~L['crease_x'] & (V0[:, 2] > 20.0) & (V0[:, 0] > bx[0]) & (V0[:, 0] < bx[1])
    for nm, jm in (('shoulder', sband), ('swage_fade_ends', fade_end)):
        sel = touch & jm[e2].all(1)
        res['join_' + nm] = dict(n=int(sel.sum()), max_deg=float(dA[sel].max()) if sel.any() else 0.0)
    # at-scale measurement (the gate): per-edge dihedrals on this 0.1 mm triangulation are dominated by facet noise
    # that the smooth fit removes (thousands of in-panel edges with no join change > 5 deg), so creases and joins are
    # measured as the normal jump between quadrics fitted either side of the line over 0.15-1.0 mm
    Vd = V0.astype(float)
    Vc = Vv.astype(float)
    cidx = np.flatnonzero(near)
    cm = V0[e2[crease]].mean(1).astype(float)
    cpts = voxel_pick(cm, 0.5)
    J = side_jumps(Vd, Vc, L['vn'].astype(float), cpts, cidx, cm)
    okc = np.isfinite(J).all(1)
    dj = np.abs(J[okc, 1] - J[okc, 0])
    res['crease_scale'] = dict(points=int(okc.sum()), max_change_deg=float(dj.max()), p99=float(np.percentile(dj, 99)),
                               at=cpts[okc][np.argmax(dj)].tolist(), rq81_jump_median=float(np.median(J[okc, 0])))
    lines = {}
    lines['shoulder'] = Vd[sband & moved]
    lines['swage_fade_ends'] = Vd[fade_end & moved & (np.abs(np.abs(Vd[:, 1]) - swage_y(json.load(open(os.path.join(out, 'work', f'fit_var{variant}.json')))['swage'], Vd[:, 0])) < 0.15)]
    for nm, lp in lines.items():
        if len(lp) < 3:
            res['jscale_' + nm] = dict(points=0)
            continue
        pts = voxel_pick(lp, 0.5)
        J = side_jumps(Vd, Vc, L['vn'].astype(float), pts, cidx, lp)
        ok_ = np.isfinite(J).all(1)
        dj_ = np.abs(J[ok_, 1] - J[ok_, 0])
        res['jscale_' + nm] = dict(points=int(ok_.sum()), change_max_deg=float(dj_.max()), change_p50=float(np.median(dj_)),
                                   change_at=pts[ok_][np.argmax(dj_)].tolist(), cand_max_deg=float(J[ok_, 1].max()), cand_p99=float(np.percentile(J[ok_, 1], 99)),
                                   rq81_max_deg=float(J[ok_, 0].max()), rq81_median=float(np.median(J[ok_, 0])),
                                   at=pts[ok_][np.argmax(J[ok_, 1])].tolist())
    # other edges touching moved vertices (informational): the largest normal-jump anywhere in the edit
    res['all_moved_edges_max_deg'] = float(dA[touch].max())
    res['sliver_edges_max_deg'] = res_sliver
    w = np.argmax(np.where(touch, dA, -1))
    res['all_moved_edges_at'] = V0[e2[w]].mean(0).tolist()
    # swage profile dihedral: angle between the flank slopes 0.8-1.2 mm either side of the centre (RQ81 vs candidate)
    rows = []
    tr = json.load(open(os.path.join(out, 'work', f'fit_var{variant}.json')))['swage'] if os.path.exists(
        os.path.join(out, 'work', f'fit_var{variant}.json')) else None
    for x in np.arange(tr['x_first'], tr['x_last'] + 1e-9, 1.0):
        for side in (1, -1):
            A0, A1 = V0.astype(float) * [1, side, 1], Vv.astype(float) * [1, side, 1]
            yc, k0, _ = swage_station(A0, F, x, sw['y_lo'], sw['y_hi'])
            ys = np.arange(yc - 1.3, yc + 1.3, 0.02)
            out_ = []
            for Aa in (A0, A1):
                z = top_profile(Aa, F, x, ys)
                s_ = np.gradient(z, ys)
                lo, hi = (ys > yc - 1.2) & (ys < yc - 0.8), (ys > yc + 0.8) & (ys < yc + 1.2)
                out_.append(np.degrees(np.arctan(np.nanmean(s_[lo])) - np.arctan(np.nanmean(s_[hi]))))
            rows.append(dict(x=float(x), side='L' if side < 0 else 'R', dihedral_rq81=out_[0], dihedral=out_[1], d=out_[1] - out_[0]))
    res['swage_profile'] = dict(max_deg=float(max(abs(r['d']) for r in rows)), rows=rows)
    fit = json.load(open(os.path.join(out, 'work', f'fit_var{variant}.json')))
    res['curve_move_max'] = fit['curve']['move_max']
    res['boundary_move_max'] = max(p['boundary_move_max'] for p in fit['panels'].values())
    beyond = ~(L['fitted'] | L['free'])
    res['beyond_fade_identical'] = bool(np.array_equal(Vv[beyond].view(np.uint32), V0[beyond].view(np.uint32)))
    res['beyond_fade_verts'] = int(beyond.sum())
    res['moved_outside_fade'] = int((moved & beyond).sum())
    res['ok'] = dict(crease=res['crease_scale']['max_change_deg'] <= a2['crease_tol_deg'] and res['swage_profile']['max_deg'] <= a2['crease_tol_deg'],
                     join=max(res['jscale_' + k].get('change_max_deg', 0.0) for k in lines) <= a2['join_jump_deg'],
                     curve=res['curve_move_max'] <= a2['curve_move_max_mm'] + 1e-9,
                     boundary=res['boundary_move_max'] <= a2['boundary_cap_mm'] + 1e-9,
                     hash=res['beyond_fade_identical'])
    json.dump(res, open(os.path.join(out, 'work', f'a2_{variant}.json'), 'w'), indent=1)
    print('A2', variant, json.dumps({k: v for k, v in res.items() if k != 'swage_profile'}), 'swage max', res['swage_profile']['max_deg'])
    return res


# ------------------------------------------------------------------------------------------------ Blender: export
def b_mesh_arrays(o, world=True):
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float64)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    if world:
        mw = np.array(o.matrix_world)
        co = co @ mw[:3, :3].T + mw[:3, 3]
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get('vertices', t)
    tp = np.empty(len(me.loop_triangles), np.int64)
    me.loop_triangles.foreach_get('polygon_index', tp)
    return co, t.reshape(-1, 3), tp


def b_export(out):
    import bpy
    s = bpy.context.scene
    b = s.objects[CFG['source']['body']]
    assert not b.modifiers, 'body has modifiers'
    co, tri, tp = b_mesh_arrays(b)
    assert np.allclose(np.array(b.matrix_world), np.eye(4)), 'body matrix_world is not identity'
    assert len(b.data.polygons) == len(tri) and (tp == np.arange(len(tri))).all(), 'body is not a pure triangle mesh'
    mat = np.empty(len(b.data.polygons), np.int64)
    b.data.polygons.foreach_get('material_index', mat)
    names = np.array([m.name if m else '' for m in b.data.materials])
    np.savez(os.path.join(out, 'work', 'rq81_body.npz'), co=co.astype(np.float32), tri=tri.astype(np.int32), mat=mat,
             names=names)
    T = {}
    for o in s.objects:
        if o.type == 'MESH' and o.name != b.name and o.visible_get():
            v, t, _ = b_mesh_arrays(o)
            T['v_' + o.name] = v.astype(np.float32)
            T['t_' + o.name] = t.astype(np.int32)
    np.savez(os.path.join(out, 'work', 'trims.npz'), **T)
    dist, oid, names_t = b_trim_distance(co, T, 1.5)
    np.savez(os.path.join(out, 'work', 'trimdist.npz'), dist=dist, oid=oid, names=np.array(names_t))
    print('EXPORT verts', len(co), 'tris', len(tri), 'trims', len(T) // 2)


def b_trim_distance(P, T, bound):
    """distance from points P to the nearest trim surface (inf beyond bound) and that trim's index"""
    from mathutils.bvhtree import BVHTree
    names_t = sorted(k[2:] for k in T if k.startswith('v_'))
    vs, ts, own, off = [], [], [], 0
    for i, n in enumerate(names_t):
        v, t = T['v_' + n], T['t_' + n]
        vs.append(v)
        ts.append(t + off)
        own.append(np.full(len(t), i))
        off += len(v)
    vs, ts, own = np.concatenate(vs), np.concatenate(ts), np.concatenate(own)
    bvh = BVHTree.FromPolygons(vs.tolist(), ts.tolist(), epsilon=0.0)
    dist = np.full(len(P), np.inf)
    oid = np.full(len(P), -1)
    for i, p in enumerate(P.tolist()):
        r = bvh.find_nearest(p, bound)
        if r[0] is not None:
            dist[i] = r[3]
            oid[i] = own[r[2]]
    return dist, oid, names_t


# ------------------------------------------------------------------------------------------- Blender: rays (G-R)
def b_set_body(Vnew):
    import bpy
    b = bpy.context.scene.objects[CFG['source']['body']]
    b.data.vertices.foreach_set('co', np.asarray(Vnew, np.float32).ravel())
    b.data.update()


def b_camera_rays(s, cam, W, H, px, py):
    """world ray origin and unit directions through pixel centres (px, py from the upper left)"""
    fr = cam.data.view_frame(scene=s)  # TR, BR, BL, TL in camera space
    tr, br, bl, tl = [np.array(v) for v in fr]
    mw = np.array(cam.matrix_world)
    u = ((px + 0.5) / W)[:, None]
    v = ((py + 0.5) / H)[:, None]
    d = tl + u * (tr - tl) + v * (bl - tl)
    d = d @ mw[:3, :3].T
    d /= np.linalg.norm(d, axis=1)[:, None]
    return mw[:3, 3].copy(), d


def b_rays(out, *specs):
    """specs: tag=path.npy|tag=scene ; casts first-hit rays on the G-R grids for every frame and phase"""
    import bpy
    s = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    gr = CFG['gr']
    W, H = gr['res']
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
    lab = np.load(os.path.join(out, 'work', 'labels.npz'))['label']
    V0 = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['co']
    body = s.objects[CFG['source']['body']]
    markers = {m.frame: m.camera for m in s.timeline_markers}
    fmap = None
    for spec in specs:
        tag, src = spec.split('=')
        if src.endswith('.npz'):
            assert spec == specs[-1], 'a candidate-topology spec must be the last one'
            b_set_cand(src)
            body = s.objects[CFG['source']['body']]
            fmap = _CAND_MAP['map']
        elif src != 'scene':
            b_set_body(np.load(src))
        dg.update()
        for f, step in gr['frames'].items():
            f = int(f)
            s.frame_set(f)
            cam = markers[f]
            s.camera = cam
            dg = bpy.context.evaluated_depsgraph_get()
            org, _ = b_camera_rays(s, cam, W, H, np.zeros(1), np.zeros(1))
            # pixel bbox of the panels, from RQ81 vertex positions
            from bpy_extras.object_utils import world_to_camera_view
            P = V0[lab > 0][::7]
            uv = np.array([world_to_camera_view(s, cam, __import__('mathutils').Vector(p))[:2] for p in P.tolist()])
            x0 = max(int(np.floor(uv[:, 0].min() * W)) - 16, 0)
            x1 = min(int(np.ceil(uv[:, 0].max() * W)) + 16, W - 1)
            y0 = max(int(np.floor((1 - uv[:, 1].max()) * H)) - 16, 0)
            y1 = min(int(np.ceil((1 - uv[:, 1].min()) * H)) + 16, H - 1)
            for ph in sorted({0, step // 2}):
                gx = np.arange(ph, W, step)
                gy = np.arange(ph, H, step)
                gx = gx[(gx >= x0) & (gx <= x1)]
                gy = gy[(gy >= y0) & (gy <= y1)]
                PX, PY = np.meshgrid(gx, gy)
                org, D = b_camera_rays(s, cam, W, H, PX.ravel().astype(float), PY.ravel().astype(float))
                n = len(D)
                loc = np.full((n, 3), np.nan)
                face = np.full(n, -1)
                isbody = np.zeros(n, bool)
                o = __import__('mathutils').Vector(org)
                Vec = __import__('mathutils').Vector
                t = time.time()
                for i, d in enumerate(D.tolist()):
                    hit, l, nrm, fi, ob, _ = s.ray_cast(dg, o, Vec(d))
                    if hit:
                        loc[i] = l
                        if ob.name == body.name:
                            isbody[i] = True
                            face[i] = fi if fmap is None else fmap[fi]
                np.savez(os.path.join(out, 'work', f'rays_{tag}_f{f}_p{ph}.npz'), gx=gx, gy=gy, loc=loc, face=face,
                         isbody=isbody, org=np.array(org), step=step, phase=ph)
                print(f'RAYS {tag} f{f} p{ph} {len(gx)}x{len(gy)} body {isbody.sum()} {time.time() - t:.1f}s', flush=True)
        if src != 'scene' and not src.endswith('.npz'):
            b_set_body(V0)


# ------------------------------------------------------------------------------------------ Blender: renders
def b_render(out, tag='rq81', Vpath='', reseat_path='', width='', frames='', modes='paint,zebra'):
    """paint and zebra (matcap check_reflection_horizontal) at the review cameras, native camera crop -> render/<tag>/;
    a candidate .npz replaces the body (b_apply_cand); width rescales the camera aspect"""
    import bpy
    s = bpy.context.scene
    if Vpath.endswith('.npz'):
        b_apply_cand(Vpath, reseat_path)
    elif Vpath:
        b_apply(Vpath, reseat_path)
    if width:
        r_ = s.render.resolution_y / s.render.resolution_x
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = int(width), int(round(int(width) * r_)), 100
    frs = [int(x) for x in frames.split(',')] if frames else CFG['renders']['frames']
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


# --------------------------------------------------------------------------------------- Blender: G-L masks
def b_mask(out, tag='rq81', Vpath='', reseat_path='', hide=''):
    """silhouette masks (all rendered objects, flat) at the registered photo cameras (native size) and at the scene's
    cam 11 at 600 px wide -> work/mask_<tag>_<view>.png"""
    import bpy
    from mathutils import Quaternion
    s = bpy.context.scene
    if Vpath.endswith('.npz'):
        b_apply_cand(Vpath, reseat_path)
    elif Vpath:
        b_apply(Vpath, reseat_path)
    for n in [x for x in hide.split(',') if x]:
        s.objects[n].hide_render = True
    s.render.film_transparent = True
    s.render.resolution_percentage = 100
    sh = s.display.shading
    sh.light, sh.color_type, sh.single_color = 'FLAT', 'SINGLE', (1, 1, 1)
    sh.show_cavity = sh.show_object_outline = sh.show_shadows = False
    s.display.render_aa = 'OFF'
    gl = CFG['gl']
    cd = bpy.data.cameras.new('gl_cam')
    co = bpy.data.objects.new('gl_cam', cd)
    s.collection.objects.link(co)
    cam11 = [m.camera for m in s.timeline_markers if m.frame == gl['cam11_frame']][0]
    s.timeline_markers.clear()  # marker-bound cameras take over the render (this file is never saved)
    for v in gl['photos']:
        d = json.load(open(os.path.join(ANT, 'agents', 'ref', 'cameras', v + '.json')))
        co.location = d['location']
        co.rotation_mode = 'QUATERNION'
        co.rotation_quaternion = Quaternion(d['rotation_quat_wxyz'])
        cd.lens, cd.sensor_width, cd.sensor_fit = d['lens_mm'], d['sensor_width_mm'], 'HORIZONTAL'
        cd.shift_x, cd.shift_y = d['shift_x'], d['shift_y']
        cd.clip_start, cd.clip_end = 1.0, 1e5
        s.camera = co
        s.render.resolution_x, s.render.resolution_y = d['width'], d['height']
        s.render.filepath = os.path.join(out, 'work', f'mask_{tag}_{v}.png')
        # the traced side outline runs over the arches (body only), so the wheels are left out of that mask
        wh = [o for o in s.objects if v in gl['body_only_views'] and o.name.split('_')[0] in gl['wheel_prefixes']
              and not o.hide_render]
        for o in wh:
            o.hide_render = True
        bpy.ops.render.render(write_still=True)
        for o in wh:
            o.hide_render = False
    s.camera = cam11
    W0, H0 = 1500, 930
    s.render.resolution_x, s.render.resolution_y = gl['cam11_width'], int(round(gl['cam11_width'] * H0 / W0))
    s.render.filepath = os.path.join(out, 'work', f'mask_{tag}_cam11.png')
    bpy.ops.render.render(write_still=True)
    log(out, f'mask {tag} hide={hide}')


def b_sil(out, tag='rq81', Vpath='', reseat_path='', hide='', proj=''):
    """A2.3 G-L1 silhouettes: all rendered objects flat white on transparent, anti-aliased, at the scene cameras
    1, 2, 3, 11 at 1500 px -> work/sil_<tag>_f<f>.png. With proj=1 also the pixel projection of every edited vertex
    (moved body vertices and the vertices of the reseated trims) with its mm per pixel -> work/proj_<tag>_f<f>.npy"""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    g = CFG['gl1']
    cand = Vpath.endswith('.npz')
    rs = (b_apply_cand(Vpath, reseat_path) if cand else b_apply(Vpath, reseat_path)) if Vpath else {}
    for n in [x for x in hide.split(',') if x]:
        s.objects[n].hide_render = True
    s.render.engine = 'BLENDER_WORKBENCH'
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = g['res'][0], g['res'][1], 100
    sh = s.display.shading
    sh.light, sh.color_type, sh.single_color = 'FLAT', 'SINGLE', (1, 1, 1)
    sh.show_cavity = sh.show_object_outline = sh.show_shadows = False
    s.display.render_aa = g['aa']
    markers = {m.frame: m.camera for m in s.timeline_markers}
    W, H = g['res']
    if proj:
        if cand:
            # edited set of a candidate topology: every vertex of a panel or zipper face (lab > 0)
            dc = np.load(Vpath)
            P = [dc['co'][np.unique(dc['tri'][dc['lab'] > 0].ravel())].astype(float)]
        else:
            V0 = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['co']
            Vv = np.load(Vpath)
            P = [Vv[np.any(Vv != V0, axis=1)].astype(float)]
        for n in rs:
            o = s.objects[n]
            a = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get('co', a)
            M = np.array(o.matrix_world)
            P.append(a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        P = np.concatenate(P)[::int(g['proj_stride'])]
    for f in g['frames']:
        s.frame_set(f)
        cam = markers[f]
        s.camera = cam
        s.render.filepath = os.path.join(out, 'work', f'sil_{tag}_f{f}.png')
        bpy.ops.render.render(write_still=True)
        if proj:
            Mi = np.array(cam.matrix_world.inverted())
            Pc = P @ Mi[:3, :3].T + Mi[:3, 3]
            depth = -Pc[:, 2]
            cd = cam.data
            fpx = cd.lens / cd.sensor_width * W
            Kp = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=W, y=H))
            hc = np.c_[Pc, np.ones(len(Pc))] @ Kp.T
            u = (hc[:, 0] / hc[:, 3] + 1) / 2 * W
            v = (1 - (hc[:, 1] / hc[:, 3] + 1) / 2) * H
            fpx = Kp[0, 0] * W / 2
            u0 = world_to_camera_view(s, cam, __import__('mathutils').Vector(P[0].tolist()))
            assert abs(u0[0] * W - u[0]) < 0.5 and abs((1 - u0[1]) * H - v[0]) < 0.5, (u0, u[0], v[0])
            np.save(os.path.join(out, 'work', f'proj_{tag}_f{f}.npy'), np.c_[u, v, depth / fpx, P[:, 0]].astype(np.float32))
    log(out, f'sil {tag} hide={hide} proj={bool(proj)}')


def b_anchors(out, tag='D', Vpath='', reseat_path=''):
    """P1-P4 protected anchors: world vertex drift of every anchor object between RQ81 and the variant as placed"""
    import bpy
    s = bpy.context.scene

    def grab():
        dg = bpy.context.evaluated_depsgraph_get()
        res = {}
        for n in CFG['gl']['anchor_objects']:
            o = s.objects[n]
            me = o.evaluated_get(dg).to_mesh()
            a = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get('co', a)
            o.to_mesh_clear()
            M = np.array(o.matrix_world)
            res[n] = a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        return res
    A0 = grab()
    b_apply(Vpath, reseat_path)
    A1 = grab()
    d = {n: float(np.linalg.norm(A1[n] - A0[n], axis=1).max()) for n in A0}
    json.dump(dict(tag=tag, drift=d, worst=max(d.values())), open(os.path.join(out, 'work', f'anchors_{tag}.json'), 'w'), indent=1)
    print('ANCHORS', tag, max(d.values()))


# --------------------------------------------------------------------------------------- Blender: build and G-T
def b_apply(Vpath, reseat_path, skip=()):
    import bpy
    s = bpy.context.scene
    b_set_body(np.load(Vpath))
    rs = json.load(open(reseat_path)) if reseat_path else {}
    for n, r in rs.items():
        if n in skip:
            continue
        o = s.objects[n]
        o.matrix_world.translation += __import__('mathutils').Vector(r['vec'])
    bpy.context.view_layer.update()
    return rs


def b_build(out, variant='D', name=''):
    import bpy
    rs = b_apply(os.path.join(out, 'work', f'V_var{variant}.npy'), os.path.join(out, 'work', f'reseat_{variant}.json'))
    dst = os.path.join(out, name or CFG['build']['blend_name'])
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True, compress=False)
    log(out, f'build {variant}: saved {dst} sha {sha256(dst)} reseated {len(rs)} trims')
    print('BUILD', dst)


def b_gt(out, tag, Vpath, reseat_path='', skip=''):
    """G-T on the candidate as placed: crossings, trim gap change, wall thickness, non-manifold edges"""
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    s = bpy.context.scene
    gt, tr = CFG['gt'], CFG['trim']
    V0 = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['co'].astype(float)
    F = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['tri']
    td = np.load(os.path.join(out, 'work', 'trimdist.npz'))
    body = s.objects[CFG['source']['body']]

    def measure(Vb):
        moved = np.linalg.norm(Vb - V0, axis=1) > 0
        fs = np.flatnonzero(moved[F].any(1))
        vb = Vb[np.unique(F[fs].ravel())]
        bv = BVHTree.FromPolygons(Vb.tolist(), F[fs].tolist(), epsilon=0.0)
        cross, gaps = {}, {}
        near = moved & (td['dist'] < tr['reseat_within_mm'])
        for i, n in enumerate(td['names']):
            m = near & (td['oid'] == i)
            if not m.any():
                continue
            o = s.objects[str(n)]
            me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            mw = o.matrix_world
            tv = [tuple(mw @ v.co) for v in me.vertices]
            tp = [tuple(p.vertices) for p in me.polygons]
            o.to_mesh_clear()
            bt = BVHTree.FromPolygons(tv, tp, epsilon=0.0)
            cross[str(n)] = len(bv.overlap(bt))
            gaps[str(n)] = np.array([bt.find_nearest(Vector(p))[3] for p in Vb[m].tolist()])
        # wall thickness along the inward normal, moved vertices only
        # along the RQ81 normals, the direction the fit moved each vertex in, so t1 and t0 are the same chord
        vn = vertex_normals(V0, F)
        bb = BVHTree.FromPolygons(Vb.tolist(), F.tolist(), epsilon=0.0)
        return cross, gaps, wall_thickness(bb, Vb[moved], vn[moved]), moved

    Vb = np.load(Vpath).astype(float)
    b_apply(Vpath, reseat_path, tuple(x for x in skip.split(',') if x))
    c1, g1, t1, moved = measure(Vb)
    # RQ81 reference with the trims back in place
    res = dict(tag=tag)
    b_set_body(V0)
    rs = json.load(open(reseat_path)) if reseat_path else {}
    for n, r in rs.items():
        if n not in skip.split(','):
            s.objects[n].matrix_world.translation -= Vector(r['vec'])
    bpy.context.view_layer.update()
    c0, g0, _, _ = measure_ref(s, V0, F, moved, td, tr)
    th0 = ref_thickness(V0, F, moved)
    new_cross = {n: c1[n] - c0.get(n, 0) for n in c1 if c1[n] > c0.get(n, 0)}
    gap = {n: float(np.abs(g1[n] - g0[n]).max()) for n in g1}
    thin_new = int((t1 < np.minimum(gt['thin_min_mm'], th0) - gt['thin_tol_mm']).sum())
    np.savez(os.path.join(out, 'work', f'gt_{tag}_thick.npz'), vid=np.flatnonzero(moved), t1=t1, t0=th0)
    # the refit moves vertices only, so the candidate's edge topology is the body's
    ek = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64), axis=1)
    nonman = int((np.unique(ek[:, 0] * (int(ek.max()) + 1) + ek[:, 1], return_counts=True)[1] != 2).sum())
    res.update(new_crossings=new_cross, gap_change_max=gap, gap_worst=max(gap.values()) if gap else 0.0,
               thin_new=thin_new, thin_min=float(t1.min()) if len(t1) else None,
               thin_min_rq81=float(th0.min()) if len(th0) else None, nonmanifold=nonman)
    res['ok'] = bool(not new_cross and res['gap_worst'] <= tr['gap_change_max_mm'] and thin_new == 0
                     and nonman <= gt['nonmanifold_max'])
    json.dump(res, open(os.path.join(out, 'work', f'gt_{tag}.json'), 'w'), indent=1)
    print('GT', json.dumps(res))


def measure_ref(s, V0, F, moved, td, tr):
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    fs = np.flatnonzero(moved[F].any(1))
    bv = BVHTree.FromPolygons(V0.tolist(), F[fs].tolist(), epsilon=0.0)
    cross, gaps = {}, {}
    near = moved & (td['dist'] < tr['reseat_within_mm'])
    for i, n in enumerate(td['names']):
        m = near & (td['oid'] == i)
        if not m.any():
            continue
        o = s.objects[str(n)]
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        mw = o.matrix_world
        tv = [tuple(mw @ v.co) for v in me.vertices]
        tp = [tuple(p.vertices) for p in me.polygons]
        o.to_mesh_clear()
        bt = BVHTree.FromPolygons(tv, tp, epsilon=0.0)
        cross[str(n)] = len(bv.overlap(bt))
        gaps[str(n)] = np.array([bt.find_nearest(Vector(p))[3] for p in V0[m].tolist()])
    return cross, gaps, None, None


def ref_thickness(V0, F, moved):
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    vn = vertex_normals(V0, F)
    bb = BVHTree.FromPolygons(V0.tolist(), F.tolist(), epsilon=0.0)
    return wall_thickness(bb, V0[moved], vn[moved])


def wall_thickness(bb, P, N):
    """distance along -n to the first opposite-facing wall (hit normal against n); same-side grazing hits skipped"""
    from mathutils import Vector
    th = []
    for p, n in zip(P.tolist(), N.tolist()):
        d = -Vector(n)
        o = Vector(p) + d * 1e-3
        t = 1e-3
        while True:
            h = bb.ray_cast(o, d, 5.0)
            if h[0] is None:
                th.append(np.inf)
                break
            t += h[3]
            if h[1].dot(Vector(n)) < 0 or t > 5.0:
                th.append(t)
                break
            o = h[0] + d * 1e-4
            t += 1e-4
    return np.array(th)


def b_thick(out):
    """RQ81 wall thickness along -n for every vertex in the bonnet and wing boxes (both sides); fit clips inward moves"""
    from mathutils.bvhtree import BVHTree
    V0 = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['co'].astype(float)
    F = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['tri']
    vn = vertex_normals(V0, F)
    g = lambda b: [b[0] - 1, b[1] + 1, b[2] - 1, b[3] + 1, b[4] - 1, b[5] + 1]
    wb = g(CFG['wing']['box'])
    wbR = [wb[0], wb[1], -wb[3], -wb[2], wb[4], wb[5]]
    sel = in_box(V0, g(CFG['bonnet']['box'])) | in_box(V0, wb) | in_box(V0, wbR)
    bb = BVHTree.FromPolygons(V0.tolist(), F.tolist(), epsilon=0.0)
    t = np.full(len(V0), np.inf)
    t[sel] = wall_thickness(bb, V0[sel], vn[sel])
    np.savez(os.path.join(out, 'work', 'thick0.npz'), t=t)
    print('THICK', int(sel.sum()), 'under', CFG['gt']['thin_min_mm'], int((t < CFG['gt']['thin_min_mm']).sum()))


# ------------------------------------------------------------------- G-R2 (Amendment 1): reflection residual vs own fit
def b_rays2(out, *specs):
    """G-R2 rays: every native pixel (step 1) at the G-R2 cameras; files rays_r2_<tag>_f<frame>_p0.npz"""
    g = dict(CFG['gr'])
    CFG['gr'] = dict(g, frames={str(f): 1 for f in CFG['gr2']['frames']})
    try:
        b_rays(out, *['r2_' + sp for sp in specs])
    finally:
        CFG['gr'] = g


def quad_variant(out):
    """positive controls: every panel replaced by an analytic quadric height field in its own frame (Q), and Q + 0.3 mm"""
    L = np.load(os.path.join(out, 'work', 'labels.npz'))
    lab, vn = L['label'], L['vn'].astype(float)
    V0 = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['co'].astype(float)
    Vq = V0.copy()
    Nq = vertex_normals(V0, np.load(os.path.join(out, 'work', 'rq81_body.npz'))['tri'].astype(np.int64))
    rep = {}
    for k in sorted(set(lab[lab > 0])):
        m = lab == k
        P, N = V0[m], vn[m]
        c = P.mean(0)
        nz = N.mean(0)
        nz /= np.linalg.norm(nz)
        ax = np.linalg.svd((P - c) - np.outer((P - c) @ nz, nz), full_matrices=False)[2][0]
        ay = np.cross(nz, ax)

        def basis(Q):
            a, b = (Q - c) @ ax, (Q - c) @ ay
            return np.c_[np.ones_like(a), a, b, a * a, a * b, b * b]
        cf = np.linalg.lstsq(basis(P), (P - c) @ nz, rcond=None)[0]
        t = np.zeros(len(P))
        for _ in range(8):
            g = lambda tt: ((P + tt[:, None] * N) - c) @ nz - basis(P + tt[:, None] * N) @ cf
            d = (g(t + 1e-4) - g(t)) / 1e-4
            t = t - g(t) / d
        Vq[m] = P + t[:, None] * N
        Pq = Vq[m] - c
        a, b = Pq @ ax, Pq @ ay
        ga = cf[1] + 2 * cf[3] * a + cf[4] * b
        gb = cf[2] + cf[4] * a + 2 * cf[5] * b
        nn = nz[None] - ga[:, None] * ax[None] - gb[:, None] * ay[None]
        nn /= np.linalg.norm(nn, axis=1)[:, None]
        Nq[m] = nn * np.sign((nn * N).sum(1))[:, None]
        rep[PANEL_NAMES[int(k)]] = dict(move_p95=float(np.percentile(np.abs(t), 95)), move_max=float(np.abs(t).max()))
    np.save(os.path.join(out, 'work', 'V_varQ.npy'), Vq.astype(np.float32))
    # the offset is applied to the whole body along the analytic normals, so no step is made at a panel edge
    np.save(os.path.join(out, 'work', 'V_varQ_n.npy'), Nq.astype(np.float32))
    np.save(os.path.join(out, 'work', 'V_varQ03.npy'), (Vq + CFG['gr2']['quad_offset_mm'] * Nq).astype(np.float32))
    np.save(os.path.join(out, 'work', 'V_varQ03_n.npy'), Nq.astype(np.float32))
    # A2.2 Q_mesh: the same quadric positions shaded with mesh normals (no _n file); + 0.3 mm along its mesh normals
    np.save(os.path.join(out, 'work', 'V_varQM.npy'), Vq.astype(np.float32))
    Fq = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['tri'].astype(np.int64)
    np.save(os.path.join(out, 'work', 'V_varQM03.npy'), (Vq + CFG['gr2']['quad_offset_mm'] * vertex_normals(Vq, Fq)).astype(np.float32))
    log(out, 'quad_variant ' + json.dumps(rep))


def ripple_variant(out, base='D', prefix='RIP'):
    """negative controls: the base variant plus the C03 ripple (0.12 mm and 0.03 mm, 3.2 mm wave) on the bonnet
    centre, along the base's own mesh normals; files V_var<prefix><amp*100>.npy"""
    L = np.load(os.path.join(out, 'work', 'labels.npz'))
    lab = L['label']
    Vv = np.load(os.path.join(out, 'work', f'V_var{base}.npy')).astype(float)
    vn = vertex_normals(Vv, np.load(os.path.join(out, 'work', 'rq81_body.npz'))['tri'].astype(np.int64))
    rp = CFG['gr']['ripple']
    m = lab == 1
    cx, cy = Vv[m, 0].mean(), 0.0
    x, y = Vv[:, 0] - cx, Vv[:, 1] - cy
    for amp in CFG['gr2']['ripple_amps_mm']:
        d = amp * np.cos(2 * np.pi * (rp['kx'] * x + rp['ky'] * y) / rp['wavelength_mm']) * np.exp(-(x * x + y * y) / rp['sigma2_mm2'])
        Vr = Vv.copy()
        Vr[m] += d[m, None] * vn[m]
        np.save(os.path.join(out, 'work', f'V_var{prefix}{int(round(amp * 100)):02d}.npy'), Vr.astype(np.float32))
    log(out, f'ripple_variant {prefix} on {base} centre x {cx:.2f}')


def _topo(out, tag):
    """(V, F, vertex label, normal override, topology key) of a G-R2 tag: RQ81 topology (V_var<tag>.npy) or a cycle-2
    candidate topology (work/cand_<tag>.npz with the C2 vertex labels work/vlab_C2.npz)"""
    W = lambda f: os.path.join(out, 'work', f)
    if tag != 'rq81' and os.path.exists(W(f'cand_{tag}.npz')):
        d = np.load(W(f'cand_{tag}.npz'))
        lab = np.load(W('vlab_C2.npz'))['label']
        assert len(lab) == len(d['co']), f'{tag} is not on the C2 topology'
        nf = W(f'cand_{tag}_n.npy')
        return (d['co'].astype(float), d['tri'].astype(np.int64), lab, np.load(nf).astype(float) if os.path.exists(nf) else None, 'C2')
    B = np.load(W('rq81_body.npz'))
    src = W(f'V_var{tag}.npy')
    Vv = B['co'] if tag == 'rq81' else np.load(src)
    nf = W(f'V_var{tag}_n.npy')
    return (Vv.astype(float), B['tri'].astype(np.int64), np.load(W('labels.npz'))['label'],
            np.load(nf).astype(float) if os.path.exists(nf) else None, 'rq81')


def gr2_frozen(out, f, tag='rq81', Vv=None):
    """per-pixel panel label from the variant's own hits: all three face vertices in the panel and the hit >= band from
    the panel edge on the variant's own surface (an RQ81-frozen mask slides off a panel at grazing cameras when the
    surface is offset: 0.3 mm normal offset moves the f11 hits 1.3-5 mm along the bonnet)"""
    from scipy.spatial import cKDTree
    Vt, F, lab, _, _ = _topo(out, tag)
    r = np.load(os.path.join(out, 'work', f'rays_r2_{tag}_f{f}_p0.npz'))
    if Vv is None:
        Vv = Vt
    face = r['face']
    lv = lab[F[np.maximum(face, 0)]]
    fz = np.where(r['isbody'] & (lv[:, 0] > 0) & (lv == lv[:, :1]).all(1), lv[:, 0], 0)
    fl = lab[F]
    for k in sorted(set(fz[fz > 0])):
        edge = np.unique(F[(fl == k).any(1) & (fl != k).any(1)].ravel())
        edge = edge[lab[edge] == k]
        sel = fz == k
        d = cKDTree(Vv[edge]).query(r['loc'][sel])[0]
        fz[np.flatnonzero(sel)[d < CFG['gr2']['band_mm']]] = 0
    return fz.reshape(len(r['gy']), len(r['gx']))


_UV = {}


def gr2_uv(out, k, tag='rq81'):
    """LSCM (u,v) of a wing panel on the base vertices of the tag's topology (RQ81 or C2, frozen), for the R fit"""
    _, F, lab, _, key = _topo(out, tag)
    if (key, k) not in _UV:
        V0 = _topo(out, 'rq81' if key == 'rq81' else 'C2')[0]
        fm = (lab[F] == k).all(1)
        vids = np.unique(F[fm].ravel())
        loc = np.full(len(V0), -1)
        loc[vids] = np.arange(len(vids))
        uv, _ = lscm(V0[vids], loc[F[fm]])
        full = np.full((len(V0), 2), np.nan)
        full[vids] = uv
        _UV[(key, k)] = full
    return _UV[(key, k)]


def gr2_eval(out, tag, Vv, f, frozen, vn_override=None):
    g2, gr = CFG['gr2'], CFG['gr']
    _, F, lab, _, _ = _topo(out, tag)
    r = np.load(os.path.join(out, 'work', f'rays_r2_{tag}_f{f}_p0.npz'))
    ny, nx = len(r['gy']), len(r['gx'])
    face = r['face']
    fl = np.where(face >= 0, face, 0)
    fz = frozen.ravel()
    good = r['isbody'] & (lab[F[fl]] == fz[:, None]).any(1) & (fz > 0)
    loc = r['loc']
    Vd = np.where(good[:, None], r['org'][None] - loc, np.nan)
    Vd /= np.linalg.norm(Vd, axis=1)[:, None]
    vn = vertex_normals(Vv, F) if vn_override is None else vn_override
    a, b, c = Vv[F[fl, 0]], Vv[F[fl, 1]], Vv[F[fl, 2]]
    v0, v1, v2 = b - a, c - a, loc - a
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01
    bv = (d11 * d20 - d01 * d21) / den
    bw = (d00 * d21 - d01 * d20) / den
    bu = 1 - bv - bw
    Nb = bu[:, None] * vn[F[fl, 0]] + bv[:, None] * vn[F[fl, 1]] + bw[:, None] * vn[F[fl, 2]]
    Nb /= np.linalg.norm(Nb, axis=1)[:, None]
    P = loc.reshape(ny, nx, 3)
    lg = np.where(good, fz, 0).reshape(ny, nx)
    Ng = np.full((ny, nx, 3), np.nan)
    same = (lg[1:-1, 1:-1] > 0) & (lg[1:-1, 2:] == lg[1:-1, 1:-1]) & (lg[1:-1, :-2] == lg[1:-1, 1:-1]) & \
           (lg[2:, 1:-1] == lg[1:-1, 1:-1]) & (lg[:-2, 1:-1] == lg[1:-1, 1:-1])
    n = np.cross(P[1:-1, 2:] - P[1:-1, :-2], P[2:, 1:-1] - P[:-2, 1:-1])
    n /= np.linalg.norm(n, axis=2)[..., None]
    Ng[1:-1, 1:-1] = np.where(same[..., None], n, np.nan)
    Ng = Ng.reshape(-1, 3)
    Ng *= np.sign((Ng * Vd).sum(1))[:, None]
    res, cover = {}, {}
    for k in sorted(set(fz[fz > 0])):
        cover[int(k)] = float(good[fz == k].mean())
    for nname, N in (('grid', Ng), ('bary', Nb)):
        Rf = 2 * (N * Vd).sum(1)[:, None] * N - Vd
        for k in sorted(cover):
            sel = (fz == k) & good & np.isfinite(Rf).all(1)
            if sel.sum() < g2['min_fit_px']:
                res[(nname, k)] = dict(p95=None, tile_p90=None, n=int(sel.sum()))
                continue
            if PANEL_NAMES[k].startswith('bonnet'):
                uv = loc[sel, :2]
            else:
                U = gr2_uv(out, k, tag)
                tri = F[fl[sel]]
                uv = (bu[sel, None] * U[tri[:, 0]] + bv[sel, None] * U[tri[:, 1]] + bw[sel, None] * U[tri[:, 2]])
            ok = np.isfinite(uv).all(1)
            Rs = np.full((sel.sum(), 3), np.nan)
            Rs[ok], _ = pspline_fit(uv[ok], Rf[sel][ok], np.ones(ok.sum()), g2['knot_mm'], g2['lam'])
            Rs /= np.linalg.norm(Rs, axis=1)[:, None]
            w = np.degrees(np.arccos(np.clip((Rs * Rf[sel]).sum(1), -1, 1)))
            W = np.full(ny * nx, np.nan)
            W[np.flatnonzero(sel)] = w
            W = W.reshape(ny, nx)
            tiles = []
            T, S = gr['tile'], gr['tile_stride']
            for y0 in range(0, max(ny - T, 0) + 1, S):
                for x0 in range(0, max(nx - T, 0) + 1, S):
                    q = W[y0:y0 + T, x0:x0 + T]
                    q = q[np.isfinite(q)]
                    if len(q) >= gr['tile_min_valid']:
                        tiles.append((float(np.percentile(q, 90)), int(r['gx'][x0]), int(r['gy'][y0])))
            tm = max(tiles) if tiles else (None, -1, -1)
            res[(nname, k)] = dict(p95=float(np.nanpercentile(w, 95)), tile_p90=tm[0], tile_at=[tm[1], tm[2]],
                                   n=int(np.isfinite(w).sum()))
            if os.environ.get('GR_MAPS'):
                np.save(os.path.join(out, 'work', f'gr2map_{tag}_f{f}_{nname}_{k}.npy'),
                        np.stack([np.broadcast_to(r['gx'][None], (ny, nx)), np.broadcast_to(r['gy'][:, None], (ny, nx)), W]))
    return res, cover


def gr2_variant(out, tag, Vv, vn=None):
    rows = []
    for f in CFG['gr2']['frames']:
        frozen = gr2_frozen(out, f, tag, Vv)
        ref = gr2_frozen(out, f)
        res, cover = gr2_eval(out, tag, Vv, f, frozen, vn)
        for (nname, k), m in sorted(res.items()):
            npx, n0 = int((frozen == k).sum()), int((ref == k).sum())
            rows.append(dict(frame=int(f), normals=nname, panel=PANEL_NAMES[k], pixels=npx, pixels_rq81=n0,
                             coverage=cover.get(k, 0),
                             in_view=bool(n0 >= CFG['gr']['min_panel_px'] and m['p95'] is not None), **m))
    return rows


def gr2_rows(out, t):
    Vv, _, _, vn, _ = _topo(out, t)
    return gr2_variant(out, t, Vv, vn)


def gr2_freeze(out, ref='QM', cand_tags=''):
    """A2.2: limits max(1.0, 2 Q_mesh p95) and max(1.5, 2 Q_mesh tile p90) per frame, normal type and panel, written
    to work/gr2_limits.json BEFORE any candidate ray file exists (gr2_gate2 checks the order by file times)"""
    g2 = CFG['gr2']
    ct = cand_tags.split(',') if cand_tags else g2['candidate_tags']
    cands = [f for f in os.listdir(os.path.join(out, 'work')) if f.startswith('rays_r2_') and f.split('_')[2] in ct]
    assert not cands, f'candidate rays exist before the limits are frozen: {cands}'
    rows = gr2_rows(out, ref)
    lim = {}
    for r in rows:
        if r['in_view']:
            lim['%d|%s|%s' % (r['frame'], r['normals'], r['panel'])] = dict(
                p95=max(g2['p95_floor_deg'], 2 * r['p95']), tile=max(g2['tile_floor_deg'], 2 * r['tile_p90']),
                ref_p95=r['p95'], ref_tile=r['tile_p90'], ref_cov=r['coverage'])
    p = os.path.join(out, 'work', 'gr2_limits.json')
    json.dump(dict(ref=ref, frozen_at=time.time(), limits=lim), open(p, 'w'), indent=1)
    log(out, f'gr2_freeze {ref}: {len(lim)} limits, sha {sha256(p)}')


def gr2_gate2(out, tags, cand_tags=''):
    """A2.2 verdict per variant and panel against the frozen Q_mesh limits"""
    p = os.path.join(out, 'work', 'gr2_limits.json')
    Lm = json.load(open(p))
    tfrz = os.path.getmtime(p)
    order = {}
    for t in (cand_tags.split(',') if cand_tags else CFG['gr2']['candidate_tags']):
        fs = [os.path.join(out, 'work', f'rays_r2_{t}_f{f}_p0.npz') for f in CFG['gr2']['frames']]
        order[t] = bool(all(os.path.exists(f) and os.path.getmtime(f) > tfrz for f in fs))
    out_rows, verdict = [], {}
    for t in tags.split(','):
        for r in gr2_rows(out, t):
            q = Lm['limits'].get('%d|%s|%s' % (r['frame'], r['normals'], r['panel']))
            if not r['in_view'] or q is None:
                continue
            ok = bool(r['coverage'] >= 1.0 and r['p95'] is not None and r['p95'] <= q['p95'] and r['tile_p90'] <= q['tile'])
            out_rows.append(dict(variant=t, limit_p95=q['p95'], limit_tile=q['tile'], ok=ok, **r))
            v = verdict.setdefault(t, {})
            v[r['panel']] = v.get(r['panel'], True) and ok
    json.dump(dict(rows=out_rows, verdict=verdict, limits_sha=sha256(p), frozen_before_candidate=order),
              open(os.path.join(out, 'work', 'gr2.json'), 'w'), indent=1)
    for r in out_rows:
        print('%-7s f%-2d %-4s %-14s px %6d cov %.3f p95 %5.2f/%5.2f tile %5.2f/%5.2f %s' % (
            r['variant'], r['frame'], r['normals'], r['panel'], r['pixels'], r['coverage'], r['p95'], r['limit_p95'],
            r['tile_p90'], r['limit_tile'], 'ok' if r['ok'] else 'FAIL'))
    print(json.dumps(verdict), 'frozen_before_candidate', order)
    return out_rows, verdict


def gr2_gate(out, tags='D,rq81,Q,Q03,RIP12,RIP03'):
    """G-R2 limits from the analytic quadric (Q) per panel, frame and normal type; verdict per variant and panel"""
    g2 = CFG['gr2']
    R = {}
    for t in tags.split(','):
        src = os.path.join(out, 'work', 'rq81_body.npz' if t == 'rq81' else f'V_var{t}.npy')
        Vv = (np.load(src)['co'] if src.endswith('npz') else np.load(src)).astype(float)
        nf = os.path.join(out, 'work', f'V_var{t}_n.npy')
        R[t] = gr2_variant(out, t, Vv, np.load(nf).astype(float) if os.path.exists(nf) else None)
    key = lambda r: (r['frame'], r['normals'], r['panel'])
    Q = {key(r): r for r in R['Q']}
    out_rows, verdict = [], {}
    for t, rows in R.items():
        for r in rows:
            q = Q.get(key(r))
            if not r['in_view'] or q is None or not q['in_view']:
                continue
            lp, lt = max(g2['p95_floor_deg'], 2 * q['p95']), max(g2['tile_floor_deg'], 2 * q['tile_p90'])
            ok = bool(r['coverage'] >= 1.0 and r['p95'] is not None and r['p95'] <= lp and r['tile_p90'] <= lt)
            out_rows.append(dict(variant=t, limit_p95=lp, limit_tile=lt, ok=ok, **r))
            v = verdict.setdefault(t, {})
            v[r['panel']] = v.get(r['panel'], True) and ok
    json.dump(dict(rows=out_rows, verdict=verdict), open(os.path.join(out, 'work', 'gr2.json'), 'w'), indent=1)
    for r in out_rows:
        print('%-6s f%-2d %-4s %-14s px %6d cov %.3f p95 %5.2f/%5.2f tile %5.2f/%5.2f %s' % (
            r['variant'], r['frame'], r['normals'], r['panel'], r['pixels'], r['coverage'], r['p95'], r['limit_p95'],
            r['tile_p90'], r['limit_tile'], 'ok' if r['ok'] else 'FAIL'))
    print(json.dumps(verdict))
    return out_rows, verdict


# ------------------------------------------------------------------------------------------------------ trim reseat
def reseat(out, variant='D'):
    """rigid move per trim = mean normal move of the body vertices within reseat_within_mm of that trim"""
    L = np.load(os.path.join(out, 'work', 'labels.npz'))
    V0 = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['co'].astype(float)
    Vv = np.load(os.path.join(out, 'work', f'V_var{variant}.npy')).astype(float)
    td = np.load(os.path.join(out, 'work', 'trimdist.npz'))
    near = td['dist'] < CFG['trim']['reseat_within_mm']
    disp = Vv - V0
    moved = np.linalg.norm(disp, axis=1) > 0
    rs = {}
    for i, n in enumerate(td['names']):
        m = near & (td['oid'] == i)
        if not (m & moved).any():
            continue
        rs[str(n)] = dict(vec=disp[m].mean(0).tolist(), verts=int(m.sum()), moved=int((m & moved).sum()),
                          body_move_max=float(np.abs(L['D'][m]).max()))
    json.dump(rs, open(os.path.join(out, 'work', f'reseat_{variant}.json'), 'w'), indent=1)
    log(out, f'reseat {variant}: ' + json.dumps({k: [round(x, 4) for x in v['vec']] for k, v in rs.items()}))
    return rs


def ctl_repeater(out, base='D'):
    """G-T control input: the left host skin under the repeater pushed 0.1 mm outward (the repeater left in place)"""
    td = np.load(os.path.join(out, 'work', 'trimdist.npz'))
    L = np.load(os.path.join(out, 'work', 'labels.npz'))
    V0 = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['co'].astype(float)
    Vv = np.load(os.path.join(out, 'work', f'V_var{base}.npy')).astype(float)
    i = list(td['names']).index('repeater')
    m = (td['oid'] == i) & (td['dist'] < CFG['trim']['reseat_within_mm']) & (V0[:, 1] < 0)
    Vv[m] += CFG['gt']['ctl_bump_mm'] * L['vn'][m]
    np.save(os.path.join(out, 'work', 'V_varCTLREP.npy'), Vv.astype(np.float32))
    reseat(out, 'CTLREP')
    log(out, f'ctl_repeater: bumped {int(m.sum())} verts')


# ------------------------------------------------------------------------------------------------------- G-S swages
def gs_eval(out, Vv):
    """kink and centre of the bonnet swages at the ruled stations, both sides, against RQ81"""
    g = CFG['gs']
    V0, F, _, _ = load_body(out)
    sw = CFG['swage']
    rows, ok_all = [], True
    for x in g['stations_x']:
        for side in (1, -1):
            A0 = V0 * [1, side, 1]
            A1 = Vv * [1, side, 1]
            ys = np.arange(sw['y_lo'], sw['y_hi'], 0.02)
            z0, z1 = top_profile(A0, F, x, ys), top_profile(A1, F, x, ys)
            yc0, k0, _ = swage_station(A0, F, x, sw['y_lo'], sw['y_hi'])
            yc0, k0, _ = swage_station(A0, F, x, yc0 - 1.5, yc0 + 1.5)
            row = dict(x=x, side='L' if side < 0 else 'R', y_rq81=yc0, kink_rq81=k0)
            if k0 < g['kink_min']:
                same = bool(np.nanmax(np.abs(z1 - z0)) < 1e-6)
                row.update(applicable=False, profile_identical=same, ok=same,
                           note='no swage at this station in RQ81 (kink below kink_min); section must be unchanged')
            else:
                yc1, k1, _ = swage_station(A1, F, x, yc0 - 1.5, yc0 + 1.5)
                ok = abs(k1 / k0 - 1) <= g['kink_tol_frac'] and abs(yc1 - yc0) <= g['pos_tol_mm']
                row.update(applicable=True, y=yc1, kink=k1, kink_ratio=k1 / k0, dpos=yc1 - yc0, ok=bool(ok))
            ok_all &= row['ok']
            rows.append(row)
    return rows, bool(ok_all)


def gs(out, tag='D', path=''):
    """G-S for one variant (V_var<tag>.npy, or an explicit path for the control inputs) -> work/gs_<tag>.json"""
    src = path or os.path.join(out, 'work', 'rq81_body.npz' if tag == 'rq81' else f'V_var{tag}.npy')
    if not os.path.isabs(src):
        src = os.path.join(out, src)
    Vv = (np.load(src)['co'] if src.endswith('.npz') else np.load(src)).astype(float)
    rows, ok = gs_eval(out, Vv)
    json.dump(dict(tag=tag, src=src, rows=rows, ok=ok), open(os.path.join(out, 'work', f'gs_{tag}.json'), 'w'), indent=1)
    print('GS', tag, ok)


# ------------------------------------------------------------------------------------------------ G-L (python3)
def _contour(path, shift=0):
    from PIL import Image
    from scipy import ndimage
    a = np.array(Image.open(path))[..., 3] > 127
    if shift:
        a = np.roll(a, shift, axis=1)
    a = ndimage.binary_fill_holes(a)
    e = a & ~ndimage.binary_erosion(a)
    yx = np.argwhere(e)
    return yx[:, ::-1].astype(float) + 0.5


def _photo_outline(v, W):
    """photo outline polylines in photo pixels: traced lines/<view>.json 'outline' where it exists, else the manual
    outline (stored at 1000 px wide)"""
    ref = os.path.join(ANT, 'agents', 'ref')
    d = json.load(open(os.path.join(ref, 'lines', v + '.json')))
    if 'outline' in d['lines']:
        segs, src = [np.array(d['lines']['outline']['pts'], float)], 'lines/' + v + '.json outline (traced)'
    else:
        m = json.load(open(os.path.join(ref, 'photo_outlines_manual.json')))
        segs, src = [np.array(q, float) * W / 1000.0 for q in m[v.replace('photo-', '')]], 'photo_outlines_manual.json (unverified)'
    dense = []
    for q in segs:
        for a, b in zip(q[:-1], q[1:]):
            n = max(int(np.ceil(np.linalg.norm(b - a))), 1)
            t = np.linspace(0, 1, n, endpoint=False)[:, None]
            dense.append(a + t * (b - a))
        dense.append(q[-1:])
    return np.vstack(dense), src


def _mm_per_px(v):
    sys.path.insert(0, os.path.dirname(__file__))
    d = json.load(open(os.path.join(ANT, 'agents', 'ref', 'cameras', v + '.json')))
    R = np.array(_quat(d['rotation_quat_wxyz']))
    depth = -((np.array([0.0, 0.0, 20.0]) - np.array(d['location'])) @ R)[2]
    return depth / (d['lens_mm'] / d['sensor_width_mm'] * d['width'])


def _quat(q):
    w, x, y, z = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def gl_eval(out, tag='D', mask_tag=None, shift_px=0, anchors_tag=None):
    """G-L: two-sided outline against the three photos, change against RQ81, cam 11 silhouette, P1-P4 anchors"""
    from scipy.spatial import cKDTree
    gl = CFG['gl']
    mt = mask_tag or tag
    shift_px = int(shift_px)
    res = dict(tag=tag, photos={}, ok=True)
    for v in gl['photos']:
        W = json.load(open(os.path.join(ANT, 'agents', 'ref', 'cameras', v + '.json')))['width']
        sh = int(round(shift_px * W / gl['cam11_width']))
        O, src = _photo_outline(v, W)
        k = _mm_per_px(v)
        row = dict(outline=src, mm_per_px=k)
        per, cs = {}, {}
        for t, path, s_ in (('cand', f'mask_{mt}_{v}.png', sh), ('rq81', f'mask_rq81_{v}.png', 0)):
            C = _contour(os.path.join(out, 'work', path), s_)
            d_pm = cKDTree(C).query(O)[0] * k
            dist, idx = cKDTree(O).query(C)
            # model side: contour points whose nearest outline point is inside the traced span and within 40 px
            ends = np.zeros(len(O), bool)
            ends[:3] = ends[-3:] = True
            sel = (dist < 40) & ~ends[idx]
            d_mp = dist[sel] * k
            per[t] = d_pm
            cs[t] = C
            row[t] = dict(p90=float(max(np.percentile(d_pm, 90), np.percentile(d_mp, 90))),
                          max=float(max(d_pm.max(), d_mp.max())), p90_photo_to_model=float(np.percentile(d_pm, 90)),
                          p90_model_to_photo=float(np.percentile(d_mp, 90)))
        row['worse_max_mm'] = float((per['cand'] - per['rq81']).max())
        # diagnostic, not gating: how far the silhouette moved against RQ81 in either direction
        row['moved_max_mm'] = float(max(cKDTree(cs['rq81']).query(cs['cand'])[0].max(),
                                        cKDTree(cs['cand']).query(cs['rq81'])[0].max()) * k)
        row['ok'] = bool(row['cand']['p90'] <= gl['p90_max_mm'] and row['cand']['max'] <= gl['max_mm']
                         and row['worse_max_mm'] <= gl['worse_max_mm'])
        res['photos'][v] = row
        res['ok'] &= row['ok']
    A = _contour(os.path.join(out, 'work', f'mask_{mt}_cam11.png'), shift_px)
    B = _contour(os.path.join(out, 'work', 'mask_rq81_cam11.png'))
    ab, ba = cKDTree(B).query(A)[0], cKDTree(A).query(B)[0]
    res['cam11'] = dict(p90_px=float(max(np.percentile(ab, 90), np.percentile(ba, 90))), max_px=float(max(ab.max(), ba.max())))
    res['cam11']['ok'] = bool(res['cam11']['p90_px'] <= gl['cam11_px_max'])
    res['ok'] &= res['cam11']['ok']
    ap = os.path.join(out, 'work', f'anchors_{anchors_tag or tag}.json')
    an = json.load(open(ap)) if os.path.exists(ap) else None
    res['anchors'] = dict(worst_mm=an['worst'] if an else None, ok=bool(an and an['worst'] <= gl['anchor_max_mm']))
    res['ok'] &= res['anchors']['ok']
    json.dump(res, open(os.path.join(out, 'work', f'gl_{tag}.json'), 'w'), indent=1)
    print('GL', tag, json.dumps(res))
    return res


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
        if ax == 1:
            pts.append(np.c_[x + t + 0.5, y + 0.5])
        else:
            pts.append(np.c_[x + 0.5, y + t + 0.5])
    return np.vstack(pts)


def gl1_eval(out, tag='G', proj_tag='G', shift_px=0, ref='rq81'):
    """A2.3 G-L1: two-sided silhouette distance model vs RQ81 at cams 1, 2, 3, 11. Outside the edited projection
    dilated 10 px: p99 <= 1 px and max <= 2 px; inside: max <= 0.15 mm (pixel distance x mm/px of the nearest
    projected edited vertex)"""
    from scipy.spatial import cKDTree
    from scipy import ndimage
    g = CFG['gl1']
    W, H = g['res']
    res = dict(tag=tag, frames={}, ok=True)
    for f in g['frames']:
        A = _iso(os.path.join(out, 'work', f'sil_{tag}_f{f}.png'), int(shift_px))
        B = _iso(os.path.join(out, 'work', f'sil_{ref}_f{f}.png'))
        pr = np.load(os.path.join(out, 'work', f'proj_{proj_tag}_f{f}.npy'))
        m = np.zeros((H, W), bool)
        ix, iy = np.clip(pr[:, 0].astype(int), 0, W - 1), np.clip(pr[:, 1].astype(int), 0, H - 1)
        inb = (pr[:, 0] >= 0) & (pr[:, 0] < W) & (pr[:, 1] >= 0) & (pr[:, 1] < H)
        m[iy[inb], ix[inb]] = True
        m = ndimage.binary_dilation(m, iterations=int(g['dilate_px']))
        tp = cKDTree(pr[inb, :2]) if inb.any() else None
        dA, dB = cKDTree(B).query(A)[0], cKDTree(A).query(B)[0]
        P = np.vstack([A, B])
        d = np.r_[dA, dB]
        ins = m[np.clip(P[:, 1].astype(int), 0, H - 1), np.clip(P[:, 0].astype(int), 0, W - 1)]
        row = dict(points=int(len(d)), inside_points=int(ins.sum()))
        o = d[~ins]
        row['out_p99_px'] = float(np.percentile(o, 99)) if len(o) else 0.0
        row['out_max_px'] = float(o.max()) if len(o) else 0.0
        if ins.any() and tp is not None:
            j = tp.query(P[ins])[1]
            mm = d[ins] * pr[inb, 2][j]
            row['in_max_mm'] = float(mm.max())
            row['in_max_at_px'] = P[ins][np.argmax(mm)].tolist()
        else:
            row['in_max_mm'] = 0.0
        w = np.argmax(np.where(~ins, d, -1)) if (~ins).any() else 0
        row['out_max_at_px'] = P[w].tolist()
        row['ok'] = bool(row['out_p99_px'] <= g['out_p99_px'] and row['out_max_px'] <= g['out_max_px'] and row['in_max_mm'] <= g['in_max_mm'])
        res['frames'][str(f)] = row
        res['ok'] &= row['ok']
    json.dump(res, open(os.path.join(out, 'work', f'gl1_{tag}.json'), 'w'), indent=1)
    print('GL1', tag, json.dumps({k: (v['out_p99_px'], v['out_max_px'], v['in_max_mm'], v['ok']) for k, v in res['frames'].items()}), res['ok'])
    return res


def gl2_eval(out, tag='G', mask_tag=None):
    """A2.3 G-L2: photo not worse than RQ81 by > 0.1 mm, on the verified trace (lines/photo-side.json) only"""
    from scipy.spatial import cKDTree
    gl = CFG['gl']
    res = dict(tag=tag, photos={}, ok=True)
    for v in CFG['gl1']['photo_views']:
        W = json.load(open(os.path.join(ANT, 'agents', 'ref', 'cameras', v + '.json')))['width']
        O, src = _photo_outline(v, W)
        k = _mm_per_px(v)
        per = {}
        for t, path in (('cand', f'mask_{mask_tag or tag}_{v}.png'), ('rq81', f'mask_rq81_{v}.png')):
            per[t] = cKDTree(_contour(os.path.join(out, 'work', path))).query(O)[0] * k
        row = dict(outline=src, worse_max_mm=float((per['cand'] - per['rq81']).max()),
                   cand_p90=float(np.percentile(per['cand'], 90)), rq81_p90=float(np.percentile(per['rq81'], 90)))
        row['ok'] = bool(row['worse_max_mm'] <= gl['worse_max_mm'])
        res['photos'][v] = row
        res['ok'] &= row['ok']
    json.dump(res, open(os.path.join(out, 'work', f'gl2_{tag}.json'), 'w'), indent=1)
    print('GL2', tag, json.dumps(res))
    return res


def ctl_droop(out, base='D'):
    """G-L control input: the bonnet and wing front lowered, 0.5 mm at the front edge ramping to 0 at x -40"""
    L = np.load(os.path.join(out, 'work', 'labels.npz'))
    Vv = np.load(os.path.join(out, 'work', f'V_var{base}.npy')).astype(float)
    m = L['label'] > 0
    Vv[m, 2] -= CFG['gl']['ctl_droop_mm'] * np.clip((-Vv[m, 0] - 40.0) / 30.0, 0, 1)
    np.save(os.path.join(out, 'work', 'V_varCTLDROOP.npy'), Vv.astype(np.float32))


# ----------------------------------------------------------------------------------------------- G-R maths (python3)
PANEL_NAMES = {1: 'bonnet_centre', 2: 'bonnet_side_L', 3: 'bonnet_side_R', 4: 'wing_top_L', 5: 'wing_top_R',
               6: 'wing_side_L', 7: 'wing_side_R'}
DIRS = [(1, 0), (0, 1), (1, 1), (1, -1)]


def gr_frozen(out, f, ph):
    """frozen per-pixel panel labels from the RQ81 first hits: whole panel interiors, boundary bands excluded"""
    L = np.load(os.path.join(out, 'work', 'labels.npz'))
    lab, bnd = L['label'], L['boundary']
    F = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['tri']
    r = np.load(os.path.join(out, 'work', f'rays_rq81_f{f}_p{ph}.npz'))
    fl = np.where(r['face'] >= 0, r['face'], 0)
    lv = lab[F[fl]]
    ok = r['isbody'] & (lv[:, 0] > 0) & (lv == lv[:, :1]).all(1) & ~bnd[F[fl]].any(1)
    return np.where(ok, lv[:, 0], 0).reshape(len(r['gy']), len(r['gx']))


def gr_eval(out, tag, Vv, f, ph, frozen):
    gr = CFG['gr']
    L = np.load(os.path.join(out, 'work', 'labels.npz'))
    lab = L['label']
    F = np.load(os.path.join(out, 'work', 'rq81_body.npz'))['tri'].astype(np.int64)
    r = np.load(os.path.join(out, 'work', f'rays_{tag}_f{f}_p{ph}.npz'))
    ny, nx = len(r['gy']), len(r['gx'])
    face = r['face']
    fl = np.where(face >= 0, face, 0)
    lv = lab[F[fl]]
    fz = frozen.ravel()
    good = r['isbody'] & (lv == fz[:, None]).any(1) & (fz > 0)
    cover = {}
    for k in np.unique(fz[fz > 0]):
        cover[int(k)] = float(good[fz == k].mean())
    loc = r['loc']
    Vd = np.where(good[:, None], r['org'][None] - loc, np.nan)
    Vd /= np.linalg.norm(Vd, axis=1)[:, None]
    # barycentric interpolated vertex normals
    vn = vertex_normals(Vv, F)
    a, b, c = Vv[F[fl, 0]], Vv[F[fl, 1]], Vv[F[fl, 2]]
    v0, v1, v2 = b - a, c - a, loc - a
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01
    bv = (d11 * d20 - d01 * d21) / den
    bw = (d00 * d21 - d01 * d20) / den
    bu = 1 - bv - bw
    Nb = bu[:, None] * vn[F[fl, 0]] + bv[:, None] * vn[F[fl, 1]] + bw[:, None] * vn[F[fl, 2]]
    Nb /= np.linalg.norm(Nb, axis=1)[:, None]
    # central grid cross-product normals
    P = loc.reshape(ny, nx, 3)
    lg = np.where(good, fz, 0).reshape(ny, nx)
    Ng = np.full((ny, nx, 3), np.nan)
    same = (lg[1:-1, 1:-1] > 0) & (lg[1:-1, 2:] == lg[1:-1, 1:-1]) & (lg[1:-1, :-2] == lg[1:-1, 1:-1]) & \
           (lg[2:, 1:-1] == lg[1:-1, 1:-1]) & (lg[:-2, 1:-1] == lg[1:-1, 1:-1])
    n = np.cross(P[1:-1, 2:] - P[1:-1, :-2], P[2:, 1:-1] - P[:-2, 1:-1])
    n /= np.linalg.norm(n, axis=2)[..., None]
    Ng[1:-1, 1:-1] = np.where(same[..., None], n, np.nan)
    Ng = Ng.reshape(-1, 3)
    Ng *= np.sign((Ng * Vd).sum(1))[:, None]
    res = {}
    for nname, N in (('grid', Ng), ('bary', Nb)):
        Rf = 2 * (N * Vd).sum(1)[:, None] * N - Vd
        R = Rf.reshape(ny, nx, 3)
        val = np.isfinite(R).all(2) & (lg > 0)
        for k in sorted(set(lg[lg > 0].ravel())):
            per = []
            cmax = np.full((ny, nx), np.nan)
            for dx, dy in DIRS:
                for off in gr['offsets']:
                    ox, oy = dx * off, dy * off
                    ys, xs = np.mgrid[0:ny, 0:nx]
                    ok = val & (lg == k)
                    for t in range(1, off + 1):
                        for sg in (1, -1):
                            yy, xx = ys + sg * dy * t, xs + sg * dx * t
                            inside = (yy >= 0) & (yy < ny) & (xx >= 0) & (xx < nx)
                            yy, xx = np.clip(yy, 0, ny - 1), np.clip(xx, 0, nx - 1)
                            ok &= inside & (lg[yy, xx] == k)
                    yy, xx = np.clip(ys + oy, 0, ny - 1), np.clip(xs + ox, 0, nx - 1)
                    y2, x2 = np.clip(ys - oy, 0, ny - 1), np.clip(xs - ox, 0, nx - 1)
                    ok &= val[yy, xx] & val[y2, x2]
                    m = R[yy, xx] + R[y2, x2]
                    m /= np.linalg.norm(m, axis=2)[..., None]
                    ang = np.degrees(np.arccos(np.clip((m * R).sum(2), -1, 1)))
                    ang = np.where(ok, ang, np.nan)
                    nvld = int(ok.sum())
                    per.append(dict(d=[dx, dy], off=off, n=nvld,
                                    p95=float(np.nanpercentile(ang, 95)) if nvld >= gr['dir_min_valid'] else None))
                    cmax = np.fmax(cmax, ang)
            tiles = []
            T, S = gr['tile'], gr['tile_stride']
            for y0 in range(0, max(ny - T, 0) + 1, S):
                for x0 in range(0, max(nx - T, 0) + 1, S):
                    q = cmax[y0:y0 + T, x0:x0 + T]
                    q = q[np.isfinite(q)]
                    if len(q) >= gr['tile_min_valid']:
                        tiles.append((float(np.percentile(q, 90)), y0, x0))
            p95s = [p['p95'] for p in per if p['p95'] is not None]
            tmax = max(tiles) if tiles else (None, -1, -1)
            if os.environ.get('GR_MAPS'):
                np.save(os.path.join(out, 'work', f'grmap_{tag}_f{f}_p{ph}_{nname}_{int(k)}.npy'),
                        np.stack([np.broadcast_to(r['gx'][None], (ny, nx)), np.broadcast_to(r['gy'][:, None], (ny, nx)),
                                  cmax], 0))
            res[(nname, int(k))] = dict(p95_max=max(p95s) if p95s else None, n_dirs=len(p95s),
                                        tile_p90_max=tmax[0], tile_at_px=[int(r['gx'][tmax[2]]) if tiles else -1,
                                                                          int(r['gy'][tmax[1]]) if tiles else -1],
                                        tiles=len(tiles), centres=int(np.isfinite(cmax).sum()))
    return res, cover


def gr_variant(out, tag, Vv):
    """G-R over every frame, phase, normal type and visible panel; returns rows and an overall pass flag"""
    gr = CFG['gr']
    rows, ok_all = [], True
    for f, step in gr['frames'].items():
        for ph in sorted({0, step // 2}):
            frozen = gr_frozen(out, f, ph)
            res, cover = gr_eval(out, tag, Vv, f, ph, frozen)
            for (nname, k), m in sorted(res.items()):
                npx = int((frozen == k).sum())
                # a panel is in view when RQ81 shows it on at least min_panel_px grid samples (frozen, candidate-free);
                # stencils that do not fit (fewer than dir_min_valid centres) are skipped, as C03 specifies
                inview = npx >= gr['min_panel_px']
                ok = (m['p95_max'] is not None and m['p95_max'] <= gr['p95_max_deg'] and m['tile_p90_max'] is not None
                      and m['tile_p90_max'] <= gr['tile_p90_max_deg'] and cover.get(k, 0) >= gr['coverage_min']
                      and m['n_dirs'] >= 1)
                if inview:
                    ok_all &= ok
                rows.append(dict(frame=int(f), phase=ph, normals=nname, panel=PANEL_NAMES[k], coverage=cover.get(k, 0),
                                 pixels=npx, in_view=bool(inview), ok=bool(ok) if inview else None, **m))
    return rows, ok_all


# ================================================================================================================ main
# ------------------------------------------------------------------------------------------------ fail-closed runner
GATE_PANELS = ['bonnet_centre', 'bonnet_side_L', 'bonnet_side_R', 'wing_top_L', 'wing_side_L', 'wing_top_R', 'wing_side_R']


# ------------------------------------------------------------------------------------------------------------ sheets
def sheets(out, photo_dir='', tag='D', cycle='1'):
    """before/after sheets from render/{rq81,<tag>}: model-only (repo-safe) and, if photo_dir is given, a photo-beside sheet
    that must stay outside the repo"""
    from PIL import Image, ImageDraw, ImageFont
    C = out.rstrip('/') + '/'
    P = photo_dir.rstrip('/') + '/'
    PH = CFG['sheets']['photo_for_frame']
    os.makedirs(C + 'sheets', exist_ok=True)
    F = lambda s_: ImageFont.truetype(CFG['sheets']['font'], s_)
    gj = json.load(open(C + 'work/gr2.json'))
    rows = gj['rows']
    lim = 'frozen max(1.0, 2 Q_mesh)' if 'limits_sha' in gj else '1.0'

    def num(v, f):
        o = []
        for p in GATE_PANELS:
            r = [x for x in rows if x['variant'] == v and x['frame'] == f and x['panel'] == p and x['normals'] == 'grid']
            if r:
                o.append((p, r[0]['p95'], r[0]['tile_p90']))
        return o
    tw, th = 520, 322

    def sheet(photo):
        cols = (['photo'] if photo else []) + ['before paint', 'after paint', 'before zebra', 'after zebra']
        hdr, lab = 70, 84
        W = len(cols) * tw; H = hdr + 4 * (th + lab)
        S = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(S)
        d.text((10, 8), f'Cycle {cycle}: bonnet and wings refit (variant {tag}). Before = RQ81, after = {tag}. Same camera and crop per row.', fill='black', font=F(22))
        d.text((10, 38), f'G-R2 waviness, grid normals, p95 / tile p90 in degrees, before -> after (limit p95 {lim}). All panels still OPEN.', fill='black', font=F(18))
        for j, fr in enumerate(('11', '02', '01', '04')):
            y = hdr + j * (th + lab)
            for i, c in enumerate(cols):
                if c == 'photo':
                    im = Image.open(P + PH[fr]).convert('RGB'); im.thumbnail((tw, th))
                    S.paste(im, (i * tw + (tw - im.width) // 2, y + (th - im.height) // 2))
                else:
                    t_ = 'rq81' if c.startswith('before') else tag
                    im = Image.open(C + f'render/{t_}/{c.split()[1]}_{fr}.png').convert('RGB').resize((tw, th))
                    S.paste(im, (i * tw, y))
                d.text((i * tw + 6, y + 4), c, fill='black', font=F(16))
            f = int(fr)
            b, a = {p: (x, t) for p, x, t in num('rq81', f)}, {p: (x, t) for p, x, t in num(tag, f)}
            txt = 'cam %d: ' % f + ('  '.join('%s %.1f/%.1f -> %.1f/%.1f' % (p.replace('bonnet_', 'b.').replace('wing_', 'w.'), *b[p], *a[p]) for p in a) if a else 'target camera, no G-R2')
            words, line, ly = txt.split('  '), '', y + th + 4
            for w_ in words:
                if d.textlength(line + '  ' + w_, font=F(15)) > W - 20:
                    d.text((10, ly), line, fill='black', font=F(15)); ly += 20; line = w_
                else:
                    line = (line + '  ' + w_) if line else w_
            d.text((10, ly), line, fill='black', font=F(15))
        return S
    sheet(False).save(C + f'sheets/cycle-{cycle}_model.jpg', quality=88)
    if photo_dir:
        sheet(True).save(C + f'sheets/cycle-{cycle}_photo_beside_NOT_FOR_REPO.jpg', quality=85)
    # bonnet zoom: same native crop before/after, zebra and paint
    crops = {'11': (120, 330, 720, 650), '02': (450, 280, 1350, 700)}
    tiles = []
    for fr, box in crops.items():
        for mode in ('zebra', 'paint'):
            tiles.append([Image.open(C + f'render/{t}/{mode}_{fr}.png').convert('RGB').crop(box) for t in ('rq81', tag)] + [f'cam {int(fr)} {mode}'])
    wz = 900
    Z = []
    for a, b, lab in tiles:
        h = int(a.height * wz / a.width)
        row = Image.new('RGB', (2 * wz + 10, h + 30), 'white'); dd = ImageDraw.Draw(row)
        row.paste(a.resize((wz, h)), (0, 30)); row.paste(b.resize((wz, h)), (wz + 10, 30))
        dd.text((6, 4), lab + ', before (RQ81)', fill='black', font=F(20)); dd.text((wz + 16, 4), lab + f', after ({tag})', fill='black', font=F(20))
        Z.append(row)
    S = Image.new('RGB', (2 * wz + 10, sum(r.height for r in Z)), 'white'); y = 0
    for r in Z:
        S.paste(r, (0, y)); y += r.height
    S.save(C + f'sheets/cycle-{cycle}_model_bonnet_zoom.jpg', quality=88)


def blind(out, a='rq81', b='G', seed='1'):
    """blind paint-only pairs cropped to the changed region per camera (pixel-difference bbox + 40 px), sides
    shuffled, plus two identical null pairs; key -> blind_key_PRIVATE.json, pairs -> blind/pairN.png"""
    from PIL import Image
    bc = CFG['blind']
    rng = np.random.default_rng(int(seed))
    d = os.path.join(out, 'blind')
    os.makedirs(d, exist_ok=True)
    items = []
    for f in CFG['renders']['frames']:
        A = np.asarray(Image.open(os.path.join(out, 'render', a, f'paint_{f:02d}.png')).convert('RGB')).astype(int)
        Bm = np.asarray(Image.open(os.path.join(out, 'render', b, f'paint_{f:02d}.png')).convert('RGB')).astype(int)
        diff = np.abs(A - Bm).max(2) > bc['diff_thresh']
        if not diff.any():
            items.append(dict(cam=f'{f:02d}', changed_px=0))
            continue
        ys, xs = np.nonzero(diff)
        m = bc['margin_px']
        box = [max(xs.min() - m, 0), max(ys.min() - m, 0), min(xs.max() + m + 1, A.shape[1]), min(ys.max() + m + 1, A.shape[0])]
        items.append(dict(cam=f'{f:02d}', changed_px=int(diff.sum()), box=[int(v) for v in box], kind='pair'))
    pairs = [it for it in items if it.get('kind')]
    for k in range(2):
        it = dict(pairs[k % len(pairs)])
        it['kind'] = 'null'
        pairs.append(it)
    order = rng.permutation(len(pairs))
    key = {}
    for n, i in enumerate(order, 1):
        it = pairs[i]
        x0, y0, x1, y1 = it['box']
        imA = Image.open(os.path.join(out, 'render', a, f"paint_{int(it['cam']):02d}.png")).convert('RGB').crop((x0, y0, x1, y1))
        imB = Image.open(os.path.join(out, 'render', b, f"paint_{int(it['cam']):02d}.png")).convert('RGB').crop((x0, y0, x1, y1))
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
    json.dump(dict(pairs=key, cameras=items, a=a, b=b, seed=int(seed)), open(os.path.join(out, 'blind_key_PRIVATE.json'), 'w'), indent=1)
    log(out, 'blind ' + json.dumps([(it['cam'], it.get('changed_px'), it.get('box')) for it in items]))


def gates(out):
    """fail-closed gate runner: every gate and control line must exist and hold, else exit 1; writes gates.json"""
    W = lambda f: os.path.join(out, 'work', f)
    lines = []

    def add(gate, item, expect, got, detail):
        lines.append(dict(gate=gate, item=item, expect=expect, got=got,
                          ok=None if got is None else (expect in ('WITHDRAWN', 'info') or got == expect), detail=detail))

    def load(f):
        try:
            return json.load(open(W(f)))
        except Exception:
            return None

    gr = load('gr2.json')
    for t, exp, kind in [('D', 'pass', 'gate'), ('Q', 'pass', 'control'), ('Q03', 'pass', 'control'),
                         ('rq81', 'fail', 'control'), ('RIP12', 'fail', 'control'), ('RIP03', 'fail', 'control')]:
        for p in GATE_PANELS:
            v = None if gr is None else gr['verdict'].get(t, {}).get(p)
            rows = [] if gr is None else [r for r in gr['rows'] if r['variant'] == t and r['panel'] == p]
            det = ''
            if rows:
                w = max(rows, key=lambda r: r['p95'] - r['limit_p95'])
                wt = max(rows, key=lambda r: r['tile_p90'] - r['limit_tile'])
                det = 'worst p95 %.2f/%.2f (f%d %s) tile %.2f/%.2f (f%d %s)' % (
                    w['p95'], w['limit_p95'], w['frame'], w['normals'], wt['tile_p90'], wt['limit_tile'], wt['frame'], wt['normals'])
            add('G-R2' if kind == 'gate' else 'G-R2 ctl', f'{t} {p}', exp, None if v is None else ('pass' if v else 'fail'), det)
    # ripple must be seen on top of the candidate, not only because the candidate already fails
    if gr is not None:
        # informational: how much each ripple raises the bonnet-centre statistics over the same candidate (matched rows)
        key = lambda r: (r['frame'], r['normals'])
        base = {key(r): r for r in gr['rows'] if r['variant'] == 'D' and r['panel'] == 'bonnet_centre'}
        for t in ('RIP12', 'RIP03'):
            rr = [r for r in gr['rows'] if r['variant'] == t and r['panel'] == 'bonnet_centre' and key(r) in base]
            dp = max((r['p95'] - base[key(r)]['p95'] for r in rr), default=None)
            dt = max((r['tile_p90'] - base[key(r)]['tile_p90'] for r in rr), default=None)
            add('G-R2 info', f'{t} rise over D on bonnet_centre', 'info', None if dp is None else 'info',
                'max p95 rise %.3f deg, max tile rise %.2f deg' % (dp, dt) if dp is not None else '')

    for t, exp, kind in [('D', 'pass', 'G-S'), ('pb', 'fail', 'G-S ctl')]:
        g = load(f'gs_{t}.json')
        add(kind, f'{t} swages x -65..-35', exp, None if g is None else
            ('pass' if all(r['ok'] for r in g['rows'] if r.get('applicable', True)) else 'fail'),
            '' if g is None else '; '.join('x%d%s r%.3f d%.3f' % (r['x'], r['side'], r.get('kink_ratio') or 0, r.get('dpos') or 0)
                                           for r in g['rows'] if r['side'] == 'R'))

    for t, exp, kind in [('D', 'pass', 'G-T'), ('ctlrep', 'fail', 'G-T ctl')]:
        g = load(f'gt_{t}.json')
        add(kind, f'{t} trim and print', exp, None if g is None else ('pass' if g['ok'] else 'fail'),
            '' if g is None else 'crossings %s gap %.4f thin_new %d nonmanifold %d' % (
                g['new_crossings'], g['gap_worst'], g['thin_new'], g['nonmanifold']))

    c = CFG['gl']
    sub = lambda g: {**{f'{v} abs': r['cand']['p90'] <= c['p90_max_mm'] and r['cand']['max'] <= c['max_mm'] for v, r in g['photos'].items()},
                     **{f'{v} worse': r['worse_max_mm'] <= c['worse_max_mm'] for v, r in g['photos'].items()},
                     'cam11': g['cam11']['ok'], 'anchors': g['anchors']['ok']}
    gD = load('gl_D.json')
    sD = None if gD is None else sub(gD)
    if gD is not None:
        for v, r in gD['photos'].items():
            add('G-L', f'D {v} two-sided p90/max', 'pass', 'pass' if sD[f'{v} abs'] else 'fail',
                'p90 %.3f max %.3f (RQ81 %.3f/%.3f) %s' % (r['cand']['p90'], r['cand']['max'], r['rq81']['p90'], r['rq81']['max'], r['outline']))
            add('G-L', f'D {v} worse than RQ81', 'pass', 'pass' if sD[f'{v} worse'] else 'fail', 'max %.3f mm' % r['worse_max_mm'])
        add('G-L', 'D cam 11 at 600 px', 'pass', 'pass' if sD['cam11'] else 'fail', 'p90 %.1f max %.1f px' % (gD['cam11']['p90_px'], gD['cam11']['max_px']))
        add('G-L', 'D anchors P1-P4', 'pass', 'pass' if sD['anchors'] else 'fail', 'worst %.4f mm' % gD['anchors']['worst_mm'])
    else:
        add('G-L', 'D', 'pass', None, 'gl_D.json missing')
    gR = load('gl_rq81.json')
    add('G-L validity', 'RQ81 meets absolute outline limits (else gate cannot be met by any likeness-preserving change)', 'pass',
        None if gR is None else ('pass' if all(sub(gR)[f'{v} abs'] for v in gR['photos']) else 'fail'),
        '' if gR is None else '; '.join('%s p90 %.2f max %.2f' % (v, r['cand']['p90'], r['cand']['max']) for v, r in gR['photos'].items()))
    for t in ('CTLSHIFT', 'CTLTYRE', 'CTLDROOP'):
        g = load(f'gl_{t}.json')
        if g is None or sD is None:
            add('G-L ctl', t, 'fail', None, 'missing')
            continue
        s_ = sub(g)
        # non-vacuous: the control must fail a sub-check that the candidate passes
        hit = [k for k, v in sD.items() if v and not s_[k]]
        add('G-L ctl', f'{t} fails a check D passes', 'fail', 'fail' if hit else 'pass',
            ('caught by ' + ', '.join(hit)) if hit else 'not caught: ' + '; '.join(
                '%s moved %.3f worse %.3f' % (v, r['moved_max_mm'], r['worse_max_mm']) for v, r in g['photos'].items()))
    add('G-E', 'lid edge', 'WITHDRAWN', 'withdrawn', 'Amendment 1.2: lid item withdrawn from cycle 1; cycle-2 targets')

    for L_ in lines:
        print('%-4s %-12s %-62s expect %-9s got %-9s %s' % (
            'ok' if L_['ok'] else ('MISS' if L_['ok'] is None else 'FAIL'), L_['gate'], L_['item'][:62], L_['expect'], L_['got'], L_['detail']))
    bad = [L_ for L_ in lines if not L_['ok']]
    json.dump(dict(lines=lines, ok=not bad, n_bad=len(bad)), open(os.path.join(out, 'gates.json'), 'w'), indent=1)
    print('GATES', 'PASS' if not bad else f'FAIL ({len(bad)} of {len(lines)} lines)')
    if bad:
        sys.exit(1)


def gates1b(out, tag='G'):
    """cycle-1b fail-closed gate runner (Amendments 2 and 3): every gate and control line must exist and hold, else
    exit 1; writes gates.json"""
    W = lambda f: os.path.join(out, 'work', f)
    lines = []

    def add(gate, item, expect, got, detail=''):
        lines.append(dict(gate=gate, item=item, expect=expect, got=got,
                          ok=None if got is None else got == expect, detail=detail))

    def load(f):
        try:
            return json.load(open(W(f)))
        except Exception:
            return None
    pf = lambda b: 'pass' if b else 'fail'

    fv = load(f'fit_var{tag}.json')
    a2 = CFG['a2']
    mv = None if fv is None else fv['move']
    add('move', f'{tag} body move p99 <= 0.35, max <= 0.6 mm', 'pass', None if mv is None else pf(mv['p99'] <= 0.35 and mv['max'] <= 0.6),
        '' if mv is None else 'p99 %.3f max %.3f' % (mv['p99'], mv['max']))
    c2 = load(f'a2_{tag}.json')
    for k, lim, det in (('curve', a2['curve_move_max_mm'], 'curve_move_max'), ('boundary', a2['boundary_cap_mm'], 'boundary_move_max')):
        add('A2.1', f'{tag} {k} move <= {lim} mm', 'pass', None if c2 is None else pf(c2[det] <= lim + 1e-6),
            '' if c2 is None else '%.4f mm' % c2[det])
    add('A2.1', f'{tag} hash-identical beyond the 4 mm fade', 'pass', None if c2 is None else pf(c2['beyond_fade_identical'] and c2['moved_outside_fade'] == 0),
        '' if c2 is None else '%d verts beyond, %d moved outside' % (c2['beyond_fade_verts'], c2['moved_outside_fade']))

    # Amendment 3: crease / swage / join instrument and its controls
    A = {t: load(f'a3_{t}.json') for t in (tag, 'rq81', 'OFF01', 'pb', 'FLAT30')}
    classes = ('crease', 'swage', 'join_shoulder', 'join_swage_fade')
    for c in classes:
        r = None if A[tag] is None else A[tag]['classes'].get(c)
        add('A3', f'{tag} {c} p95 |dtheta|', 'pass', None if r is None else pf(r['ok']),
            '' if r is None else 'p95 %.2f / %.1f deg, %d stations, valid rq81 %.2f cand %.2f' % (r['p95'], r['limit'], r['stations'], r['valid_rq81'], r['valid_cand']))
        add('A3 validity', f'{c} stations >= 90% valid (RQ81 and {tag})', 'pass', None if r is None else pf(r['valid']),
            '' if r is None else 'rq81 %.2f cand %.2f' % (r['valid_rq81'], r['valid_cand']))
        r = None if A['rq81'] is None else A['rq81']['classes'].get(c)
        add('A3 ctl', f'RQ81 self {c} reads 0', 'pass', None if r is None else pf(r['max'] == 0.0), '' if r is None else 'max %.3f' % r['max'])
        r = None if A['OFF01'] is None else A['OFF01']['classes'].get(c)
        add('A3 ctl', f'RQ81 + 0.1 mm offset {c} p95 <= 0.5', 'pass', None if r is None else pf(r['p95'] <= 0.5), '' if r is None else 'p95 %.2f' % r['p95'])
    r = None if A['pb'] is None else A['pb']['classes'].get('swage')
    add('A3 ctl', 'spike pb at the swage stations must fail', 'fail', None if r is None else pf(r['p95'] <= r['limit']), '' if r is None else 'swage p95 %.2f' % r['p95'])
    for c in classes:
        r = None if A['FLAT30'] is None else A['FLAT30']['classes'].get(c)
        add('A3 ctl', f'30% flattened crease must fail ({c})', 'fail', None if r is None else pf(r['p95'] <= r['limit']), '' if r is None else 'p95 %.2f' % r['p95'])

    # A2.2 G-R2 against the frozen Q_mesh limits
    gr = load('gr2.json')
    fr = {} if gr is None else gr.get('frozen_before_candidate', {})
    add('G-R2 order', f'limits frozen before the {tag} rays', 'pass', None if gr is None else pf(fr.get(tag, False)),
        '' if gr is None else 'limits sha %s' % gr.get('limits_sha', '')[:12])
    exp = [(tag, 'pass', 'G-R2', GATE_PANELS), ('Q', 'pass', 'G-R2 ctl', GATE_PANELS), ('QM', 'pass', 'G-R2 ctl', GATE_PANELS),
           ('QM03', 'pass', 'G-R2 ctl', GATE_PANELS), ('rq81', 'fail', 'G-R2 ctl', GATE_PANELS),
           ('RIP12', 'fail', 'G-R2 ctl', GATE_PANELS), ('QMRIP03', 'fail', 'G-R2 ctl', ['bonnet_centre'])]
    for t, e, kind, panels in exp:
        for p in panels:
            v = None if gr is None else gr['verdict'].get(t, {}).get(p)
            rows = [] if gr is None else [r for r in gr['rows'] if r['variant'] == t and r['panel'] == p]
            det = ''
            if rows:
                w = max(rows, key=lambda r: r['p95'] - r['limit_p95'])
                wt = max(rows, key=lambda r: r['tile_p90'] - r['limit_tile'])
                det = 'worst p95 %.2f/%.2f (f%d %s) tile %.2f/%.2f (f%d %s)' % (
                    w['p95'], w['limit_p95'], w['frame'], w['normals'], wt['tile_p90'], wt['limit_tile'], wt['frame'], wt['normals'])
            add(kind, f'{t} {p}', e, None if v is None else pf(v), det)

    # A2.3 G-L1 model vs RQ81 silhouette, G-L2 photo not worse
    for t, e, kind in ((tag, 'pass', 'G-L1'), ('rq81', 'pass', 'G-L1 ctl'), ('CTLDROOP', 'fail', 'G-L1 ctl'),
                       ('CTLSHIFT', 'fail', 'G-L1 ctl'), ('CTLTYRE', 'fail', 'G-L1 ctl')):
        g = load(f'gl1_{t}.json')
        add(kind, f'{t} cams 1/2/3/11 at 1500 px' + (' (self)' if t == 'rq81' else ''), e, None if g is None else pf(g['ok']),
            '' if g is None else '; '.join('f%s out p99 %.2f max %.2f px in %.3f mm' % (f, r['out_p99_px'], r['out_max_px'], r['in_max_mm'])
                                           for f, r in g['frames'].items()))
    for t, e, kind in ((tag, 'pass', 'G-L2'), ('CTLDROOP', 'fail', 'G-L2 ctl')):
        g = load(f'gl2_{t}.json')
        add(kind, f'{t} photo-side not worse than RQ81 by > 0.1 mm', e, None if g is None else pf(g['ok']),
            '' if g is None else '; '.join('%s worse %.3f' % (v, r['worse_max_mm']) for v, r in g['photos'].items()))

    for t, e, kind in ((tag, 'pass', 'G-S'), ('rq81', 'pass', 'G-S ctl'), ('pb', 'fail', 'G-S ctl')):
        g = load(f'gs_{t}.json')
        add(kind, f'{t} swages x -65..-35', e, None if g is None else
            pf(all(r['ok'] for r in g['rows'] if r.get('applicable', True))),
            '' if g is None else '; '.join('x%d r%.3f d%.3f' % (r['x'], r.get('kink_ratio') or 0, r.get('dpos') or 0)
                                           for r in g['rows'] if r['side'] == 'R'))
    for t, e, kind in ((tag, 'pass', 'G-T'), ('ctlrep', 'fail', 'G-T ctl')):
        g = load(f'gt_{t}.json')
        add(kind, f'{t} trim and print', e, None if g is None else pf(g['ok']),
            '' if g is None else 'crossings %s gap %.4f thin_new %d nonmanifold %d' % (
                sum(g['new_crossings'].values()), g['gap_worst'], g['thin_new'], g['nonmanifold']))
    if load(f'gt_{tag}.json') is not None and load('gt_ctlrep.json') is not None:
        a, b = load(f'gt_{tag}.json'), load('gt_ctlrep.json')
        # the repeater control must be caught at the repeater, not only because the candidate already fails
        add('G-T ctl', 'ctlrep caught at the repeater (gap or crossing beyond the candidate)', 'pass',
            pf(b['gap_change_max'].get('repeater', 0) > max(a['gap_change_max'].get('repeater', 0), CFG['trim']['gap_change_max_mm'])
               or b['new_crossings'].get('repeater', 0) > a['new_crossings'].get('repeater', 0)),
            'repeater gap %.4f vs %.4f' % (b['gap_change_max'].get('repeater', 0), a['gap_change_max'].get('repeater', 0)))
    add('G-E', 'lid edge', 'withdrawn', 'withdrawn', 'Amendment 1.2: lid item withdrawn; cycle-2 target')

    for L_ in lines:
        print('%-4s %-12s %-62s expect %-6s got %-6s %s' % (
            'ok' if L_['ok'] else ('MISS' if L_['ok'] is None else 'FAIL'), L_['gate'], L_['item'][:62], L_['expect'], L_['got'], L_['detail']))
    bad = [L_ for L_ in lines if not L_['ok']]
    json.dump(dict(lines=lines, ok=not bad, n_bad=len(bad)), open(os.path.join(out, 'gates.json'), 'w'), indent=1)
    print('GATES', 'PASS' if not bad else f'FAIL ({len(bad)} of {len(lines)} lines)')
    if bad:
        sys.exit(1)


def run_all1b(out, blend='', photo_dir=''):
    """full cycle-1b pipeline (Amendments 2 and 3) into OUT (fresh folder) from the read-only BLEND; ends with the
    fail-closed gate runner"""
    here = os.path.abspath(__file__)
    blend = blend or os.path.join(os.path.dirname(os.path.dirname(here)), 'Exterior-study.blend')
    W = lambda f: os.path.join(out, 'work', f)
    os.makedirs(W(''), exist_ok=True)

    def B(*a):
        subprocess.run([CFG['blender'], '-b', blend, '--python-exit-code', '1', '-P', here, '--', a[0], out, *a[1:]], check=True,
                       stdout=subprocess.DEVNULL)
    import shutil
    g = CFG['gs']
    shutil.copy(g['ctl_pb_src'], W('V_pb.npy'))
    assert sha256(W('V_pb.npy')) == g['ctl_pb_sha256'], 'pb control input changed'
    B('export')
    B('thick')
    t = 'G'
    fit_released(out, t, str(CFG['a2']['bonnet_lam']))
    a2_checks(out, t)
    reseat(out, t)
    ctl_repeater(out, t)
    # A2.2: controls rendered and limits frozen before any candidate ray file exists
    quad_variant(out)
    ripple_variant(out, 'QM', 'QMRIP')
    B('rays2', 'rq81=scene', *[f'{x}={W(f"V_var{x}.npy")}' for x in ('Q', 'QM', 'QM03', 'QMRIP12', 'QMRIP03')])
    gr2_freeze(out, 'QM')
    ripple_variant(out, t, 'RIP')
    B('rays2', *[f'{x}={W(f"V_var{x}.npy")}' for x in (t, 'RIP12', 'RIP03')])
    gr2_gate2(out, ','.join([t, 'rq81', 'Q', 'QM', 'QM03', 'QMRIP03', 'RIP12']))
    # A3
    a3_stations(out, t)
    a3_controls(out)
    for x, pth in (('rq81', ''), ('OFF01', W('V_varOFF01.npy')), ('pb', W('V_pb.npy')), ('FLAT30', W('V_varFLAT30.npy')), (t, W(f'V_var{t}.npy'))):
        a3_measure(out, x, pth)
    gs(out, t)
    gs(out, 'rq81')
    gs(out, 'pb', g['ctl_pb_path'])
    B('gt', t, W(f'V_var{t}.npy'), W(f'reseat_{t}.json'))
    B('gt', 'ctlrep', W('V_varCTLREP.npy'), W('reseat_CTLREP.json'), 'repeater')
    B('build', t, CFG['build']['blend_name_1b'])
    B('render', 'rq81')
    B('render', t, W(f'V_var{t}.npy'), W(f'reseat_{t}.json'))
    # A2.3
    ctl_droop(out, t)
    B('sil', 'rq81')
    B('sil', t, W(f'V_var{t}.npy'), W(f'reseat_{t}.json'), '', '1')
    B('sil', 'CTLDROOP', W('V_varCTLDROOP.npy'), W(f'reseat_{t}.json'))
    B('sil', 'CTLTYRE', W(f'V_var{t}.npy'), W(f'reseat_{t}.json'), CFG['gl']['ctl_tyre'])
    for f in CFG['gl1']['frames']:
        shutil.copy(W(f'sil_{t}_f{f}.png'), W(f'sil_CTLSHIFT_f{f}.png'))
    gl1_eval(out, 'rq81', t)
    gl1_eval(out, t, t)
    gl1_eval(out, 'CTLDROOP', t)
    gl1_eval(out, 'CTLTYRE', t)
    gl1_eval(out, 'CTLSHIFT', t, CFG['gl']['ctl_shift_px'])
    B('mask', 'rq81')
    B('mask', t, W(f'V_var{t}.npy'), W(f'reseat_{t}.json'))
    B('mask', 'CTLDROOP', W('V_varCTLDROOP.npy'), W(f'reseat_{t}.json'))
    gl2_eval(out, t)
    gl2_eval(out, 'CTLDROOP')
    blind(out, 'rq81', t)
    sheets(out, photo_dir, t, '1b')
    gates1b(out, t)


# ========================================================================= cycle 2 (Amendment 4): cage per panel
def _c2(out, f):
    return os.path.join(out, 'work', f)


def _bins(t, P, step):
    """mean of P per bin of t (bins with points only), sorted by t"""
    k = np.floor(t / step).astype(int)
    u, inv = np.unique(k, return_inverse=True)
    n = np.bincount(inv)
    return np.c_[[np.bincount(inv, P[:, j]) / n for j in range(P.shape[1])]].T, (u + 0.5) * step


def _resample(P, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, d[-1], 1 + max(1, int(np.ceil(d[-1] / step))))
    return np.c_[[np.interp(s, d, P[:, k]) for k in range(P.shape[1])]].T


def _smooth_poly(t, P, deg, tt):
    return np.c_[[np.polyval(np.polyfit(t, P[:, j], deg), tt) for j in range(P.shape[1])]].T


def c2_trace(out):
    """frozen RQ81 feature curves of the left half (y < 0; the body is mirror-exact): bonnet-to-wing seam (shut_bonnet
    trim line on the skin), front beads (lamp / indicator frame lines on the skin), grille groove (lip, floor), bonnet
    rear shut groove (lip, centre), door shut groove (lip, centre), wing side crease, swage -> work/c2_curves.json"""
    from scipy.spatial import cKDTree
    c2 = CFG['c2']
    V, F, MM, PAINT = load_body(out)
    names = list(np.unique(list(np.load(os.path.join(out, 'work', 'rq81_body.npz'))['names'])))
    GRA = names.index('Graphite')
    T = np.load(os.path.join(out, 'work', 'trims.npz'))
    vp = np.zeros(len(V), bool)
    vg = np.zeros(len(V), bool)
    vp[F[MM == PAINT].ravel()] = True
    vg[F[MM == GRA].ravel()] = True
    vb = vp & vg
    vn = vertex_normals(V, F)
    C = {}
    # seam: the shut_bonnet trim line, snapped to the outer skin
    box = (V[:, 0] > -72.2) & (V[:, 0] < -30) & (V[:, 1] < -8.5) & (V[:, 1] > -28) & (V[:, 2] > 18) & (vn[:, 2] > 0.2) & vp
    bi = np.flatnonzero(box)
    kd = cKDTree(V[bi])
    s = T['v_' + c2['seam_trim']].astype(float)
    s = s[s[:, 1] < 0]
    m, xc = _bins(s[:, 0], s, 0.25)
    j = kd.query(m)[1]
    seam = np.c_[m[:, 0], m[:, 1], V[bi[j], 2]]
    C['seam'] = seam.tolist()
    # beads: contact line of the lamp and indicator frames on the skin
    bead = []
    for n in c2['beads']:
        v = T['v_' + n].astype(float)
        v = v[v[:, 1] < 0]
        d, j = kd.query(v)
        bead.append(V[bi[j[d < 0.12]]])
    bead = np.vstack(bead)
    lf = T['v_' + c2['beads'][0]].astype(float)      # bonnet front: the lamp-frame bead centre line in plan, on the skin
    lf = lf[lf[:, 1] < 0]
    bb, _ = _bins(-lf[:, 1], lf, 0.2)
    bb = bb[(bb[:, 1] > seam[:, 1].max() - 0.6) & (-bb[:, 1] > c2['bonnet']['grille_ymax'] - 0.1)]
    vt = np.flatnonzero(vp & (V[:, 0] > -72.5) & (V[:, 0] < -67) & (V[:, 1] < -8.5) & (V[:, 1] > -25) & (vn[:, 2] > 0.3))
    j = cKDTree(V[vt, :2]).query(bb[:, :2])[1]
    bb[:, 2] = V[vt[j], 2]
    C['bead_bonnet'] = bb.tolist()
    bw, _ = _bins(bead[:, 0], bead, 0.2)           # by x on the wing front (below the seam)
    C['bead_wing'] = bw[(bw[:, 1] < -23.4) & (bw[:, 0] <= c2['wing']['bead_switch_x'] + 0.3)].tolist()
    # grille groove: floor = paint/graphite edge, lip = top of the short paint wall above it
    g = CFG['c2']['bonnet']
    gb = vb & in_box(V, g['grille_box']) & (V[:, 1] < 0.5)
    fl, _ = _bins(-V[gb, 1], V[gb], 0.2)
    C['grille_floor'] = fl.tolist()
    lip = []
    wv = np.flatnonzero(vp & in_box(V, [-72.3, -71.0, -9.6, 0.5, 19.5, 21.0]))
    for p in fl:
        q = V[wv]
        k = (np.abs(q[:, 1] - p[1]) < 0.1) & (q[:, 0] < p[0] + 0.35) & (q[:, 2] > p[2])
        lip.append(q[k][np.argmax(q[k, 2])].tolist() if k.any() else p.tolist())
    C['grille_lip'] = lip
    # bonnet rear shut: lip = the bonnet-side paint edge, centre = mid groove
    rb = np.flatnonzero(vb & in_box(V, g['rear_box']) & (V[:, 1] < 0.5))
    k = np.floor(-V[rb, 1] / 0.2).astype(int)
    L, M = [], []
    for u in np.unique(k):
        q = V[rb[k == u]]
        if len(q) < 2:
            continue
        a, b = q[np.argmin(q[:, 0])], q[np.argmax(q[:, 0])]
        if b[0] - a[0] < 0.1:
            continue
        L.append(a)
        M.append((a + b) / 2)
    C['rear_lip'] = np.array(L)[np.argsort(-np.array(L)[:, 1])].tolist()
    C['rear_centre'] = np.array(M)[np.argsort(-np.array(M)[:, 1])].tolist()
    # door shut on the wing top: lip = the wing-side paint edge, centre = mid groove
    w = CFG['c2']['wing']
    db = np.flatnonzero(vb & in_box(V, w['door_box']) & (V[:, 0] < -32.1))
    k = np.floor(-V[db, 1] / 0.1).astype(int)
    L, M = [], []
    for u in np.unique(k):
        q = V[db[k == u]]
        a = q[np.argmax(q[:, 2])]
        L.append(a)
        M.append(a + [0.09, 0, 0])
    C['door_lip'] = L and np.array(L)[np.argsort(-np.array(L)[:, 1])].tolist()
    C['door_centre'] = M and np.array(M)[np.argsort(-np.array(M)[:, 1])].tolist()
    # wing side crease: the sharpest corner of the convex outer profile per x station
    from scipy.spatial import ConvexHull
    P3 = V[F]
    cr = []
    for x in np.arange(w['crease_x'][0], w['crease_x'][1] + 1e-9, 0.25):
        sx = P3[:, :, 0] - x
        sel = (sx.min(1) < 0) & (sx.max(1) > 0) & (P3[:, :, 1].max(1) < -23.0) & (P3[:, :, 2].min(1) > 17.0)
        Q = P3[sel]
        t = sx[sel]
        pts = []
        for a_, b_ in ((0, 1), (1, 2), (2, 0)):
            c = t[:, a_] * t[:, b_] < 0
            tt = t[c, a_] / (t[c, a_] - t[c, b_])
            pts.append(Q[c, a_] + tt[:, None] * (Q[c, b_] - Q[c, a_]))
        pts = np.vstack(pts)[:, 1:]
        h = ConvexHull(pts)
        hv = pts[h.vertices]
        nh = len(hv)
        best = None
        for i in range(nh):
            p = hv[i]
            if not (w['crease_z'][0] < p[1] < w['crease_z'][1] and p[0] < -24.6):
                continue
            # turning over +-0.3 mm of the hull
            a0 = hv[(i - 1) % nh]
            b0 = hv[(i + 1) % nh]
            ia, ib = (i - 1) % nh, (i + 1) % nh
            while np.linalg.norm(hv[ia] - p) < 0.3:
                ia = (ia - 1) % nh
            while np.linalg.norm(hv[ib] - p) < 0.3:
                ib = (ib + 1) % nh
            u1, u2 = p - hv[ia], hv[ib] - p
            ang = np.degrees(np.arccos(np.clip(u1 @ u2 / np.linalg.norm(u1) / np.linalg.norm(u2), -1, 1)))
            if best is None or ang > best[0]:
                best = (ang, p)
        cr.append([x, best[1][0], best[1][1], best[0]])
    C['wing_crease'] = cr
    # swage (A2 frozen trace)
    C['swage'] = trace_swage(V, F)
    json.dump(C, open(_c2(out, 'c2_curves.json'), 'w'))
    log(out, 'c2_trace: ' + ', '.join(f'{k} {len(v) if isinstance(v, list) else ""}' for k, v in C.items()))


def _rmed(a, k):
    """rolling median (odd window k, shrinking at the ends)"""
    h = k // 2
    return np.array([np.median(a[max(0, i - h):i + h + 1]) for i in range(len(a))])


def _smooth_fn(t, P, k=7, s_per=0.002):
    """robust smoothing spline P(t) (rolling median, then a cubic smoothing spline); returns a vector callable"""
    from scipy.interpolate import UnivariateSpline
    o = np.argsort(t)
    t, P = np.asarray(t, float)[o], np.asarray(P, float)[o]
    t, iu = np.unique(t, return_index=True)
    P = P[iu]
    fs = [UnivariateSpline(t, _rmed(P[:, j], k), k=3, s=s_per * len(t)) for j in range(P.shape[1])]
    return lambda q: np.stack([f(np.asarray(q, float)) for f in fs], -1)


def _curve_fns(C):
    """smooth frozen RQ81 curves (left half; bonnet functions of |y|, wing functions of x)"""
    c2 = CFG['c2']
    a = np.array(C['seam'])
    seam = _smooth_fn(a[:, 0], a[:, 1:])                                  # x -> (y, z)
    g = np.array(C['grille_floor'])
    gl = np.array(C['grille_lip'])
    b = np.array(C['bead_bonnet'])
    b = b[-b[:, 1] > c2['bonnet']['grille_ymax'] - 0.05]
    floor = _smooth_fn(-g[:, 1], g[:, [0, 2]], 5, 0.0005)              # |y| -> (x, z)
    lip = _smooth_fn(-gl[:, 1], gl[:, [0, 2]], 5, 0.0005)
    bead = _smooth_fn(-b[:, 1], b[:, [0, 2]], 9, 0.004)
    r = np.array(C['rear_centre'])
    rl = np.array(C['rear_lip'])
    rear = _smooth_fn(-r[:, 1], r[:, [0, 2]], 5, 0.0005)
    rlip = _smooth_fn(-rl[:, 1], rl[:, [0, 2]], 5, 0.0005)
    bw = np.array(C['bead_wing'])
    beadw = _smooth_fn(bw[:, 0], bw[:, 1:], 5, 0.001)                    # x -> (y, z)
    cr = np.array(C['wing_crease'])
    crease = _smooth_fn(cr[:, 0], cr[:, 1:3], 9, 0.01)                   # x -> (y, z)
    dl = np.array(C['door_lip'])
    door = _smooth_fn(-dl[:, 1], dl[:, [0, 2]], 3, 0.0005)              # |y| -> (x, z)
    return dict(seam=seam, floor=floor, lip=lip, bead=bead, rear=rear, rlip=rlip, beadw=beadw, crease=crease, door=door,
                ymax_g=float(c2['bonnet']['grille_ymax']), ymax_r=float(-r[:, 1].min()), y_r0=float(-r[:, 1].max()),
                door_y=(float(-dl[:, 1].max()), float(-dl[:, 1].min())), seam_x=(float(a[:, 0].min()), float(a[:, 0].max())))


def _front_x(cf, ay):
    """bonnet front cut x at |y| (grille floor inboard, bead line outboard)"""
    ay = np.asarray(ay, float)
    return np.where(ay <= cf['ymax_g'], cf['floor'](np.minimum(ay, cf['ymax_g']))[..., 0], cf['bead'](ay)[..., 0] + _front_off(cf, ay))


def _front_off(cf, ay):
    """A4 deviation: the bonnet front joint over the lamps sits front_offset_mm aft of the bead line, on the top skin,
    so the tight bead roll stays RQ81 (a 3 mm cage cannot follow it); ramped in over 1 mm from the grille end"""
    d = CFG['c2']['bonnet'].get('front_offset_mm', 0.0)
    return d * np.clip((np.asarray(ay, float) - cf['ymax_g']) / 1.0, 0, 1)


def _rear_x(cf, ay):
    """bonnet rear cut x at |y|: rear shut groove centre to its end, then a straight extension to the seam"""
    ay = np.asarray(ay, float)
    y1 = cf['ymax_r']
    x1 = cf['rear'](y1)[0]
    sl = (x1 - cf['rear'](y1 - 2.0)[0]) / 2.0
    return np.where(ay <= y1, cf['rear'](np.minimum(ay, y1))[..., 0], x1 + sl * (ay - y1))


def _poly_dist(P, Q):
    """distance of points P to the polyline Q (both n x d)"""
    from scipy.spatial import cKDTree
    Qd = _resample(Q, 0.02)
    return cKDTree(Qd).query(P)[0]


def _order_loops(E):
    """closed vertex loops from an undirected edge list"""
    from collections import defaultdict
    nb = defaultdict(list)
    for a, b in E:
        nb[a].append(b)
        nb[b].append(a)
    seen, loops = set(), []
    for s0 in list(nb):
        if s0 in seen:
            continue
        L = [s0]
        seen.add(s0)
        prev, cur = None, s0
        while True:
            nx = [v for v in nb[cur] if v != prev and (v not in seen or (v == s0 and len(L) > 2))]
            if not nx:
                break
            nxt = nx[0]
            if nxt == s0:
                break
            L.append(nxt)
            seen.add(nxt)
            prev, cur = cur, nxt
        loops.append(np.array(L))
    return sorted(loops, key=len, reverse=True)


def _clean_regions(V, F, reg, ev, m2, f1, f2, allowed, out):
    """one disk per region: fill notches (a free face with >= 2 region neighbours joins) and drop ears (a region face
    with <= 1 region neighbour leaves) until stable, then open pinch vertices by adding their free fan"""
    import scipy.sparse as sp
    nf = len(F)
    for it in range(50):
        ch = 0
        for k in (1, 2, 3):
            inr = (reg == k).astype(np.float64)
            A = sp.coo_matrix((np.ones(m2.sum() * 2), (np.r_[f1, f2], np.r_[f2, f1])), shape=(nf, nf)).tocsr()
            nb = A @ inr
            add = (reg == 0) & allowed & (nb >= 2)
            rem = (reg == k) & (nb <= 1)
            reg[add] = k
            reg[rem] = 0
            ch += int(add.sum() + rem.sum())
        if not ch:
            break
    for it in range(20):
        npin = 0
        for k in (1, 2, 3):
            inr = reg == k
            bm = np.zeros(len(ev), bool)
            bm[m2] = inr[f1] != inr[f2]
            deg = np.bincount(ev[bm].ravel(), minlength=len(V))
            pin = np.flatnonzero(deg > 2)
            npin += len(pin)
            if len(pin):
                fan = np.isin(F, pin).any(1) & (reg == 0) & allowed
                reg[fan] = k
        if not npin:
            break
    log(out, f'c2_regions clean: {it} pinch passes, pinches left {npin}')
    return reg


def _split_levelset(V, F, mat, mask, phi, eps=1e-5):
    """split the masked faces along phi = 0 (linear on each edge); faces outside the mask that share a split edge are fanned
    so the mesh stays conforming. Returns V, F, mat (new vertices appended)"""
    ph = phi.copy()
    ph[np.abs(ph) < eps] = 0.0
    s_ = np.sign(ph)
    Fm = F[mask]
    sm = s_[Fm]
    cut = (sm.max(1) > 0) & (sm.min(1) < 0)
    ekey = {}
    newV = []
    nv = len(V)

    def emid(a, b):
        k = (min(a, b), max(a, b))
        if k not in ekey:
            t = ph[a] / (ph[a] - ph[b])
            newV.append(V[a] + t * (V[b] - V[a]))
            ekey[k] = nv + len(newV) - 1
        return ekey[k]
    out_f, out_m = [], []
    keep = np.ones(len(F), bool)
    fi = np.flatnonzero(mask)[cut]
    for f in fi:
        tri = F[f]
        ss = s_[tri]
        keep[f] = False
        # rotate so the lone-sign vertex is first
        if (ss == 0).any():
            z = int(np.flatnonzero(ss == 0)[0])
            a, b, c = tri[z], tri[(z + 1) % 3], tri[(z + 2) % 3]
            m = emid(b, c)
            out_f += [[a, b, m], [a, m, c]]
            out_m += [mat[f]] * 2
            continue
        lone = [i for i in range(3) if (ss == ss[i]).sum() == 1][0]
        a, b, c = tri[lone], tri[(lone + 1) % 3], tri[(lone + 2) % 3]
        mab, mca = emid(a, b), emid(c, a)
        P_ = lambda i: V[i] if i < nv else newV[i - nv]
        if np.linalg.norm(P_(mab) - P_(c)) <= np.linalg.norm(P_(b) - P_(mca)):
            out_f += [[a, mab, mca], [mab, b, c], [mab, c, mca]]
        else:
            out_f += [[a, mab, mca], [mab, b, mca], [b, c, mca]]
        out_m += [mat[f]] * 3
    # conforming fan on the other faces that hold a split edge
    E = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), 2)
    ks = set(ekey)
    for f in np.flatnonzero(keep):
        hits = [k for k in range(3) if (int(E[f, k, 0]), int(E[f, k, 1])) in ks]
        if not hits:
            continue
        keep[f] = False
        tri = list(F[f])
        poly = []
        for k in range(3):
            a, b = tri[k], tri[(k + 1) % 3]
            poly.append(a)
            kk = (min(a, b), max(a, b))
            if kk in ekey:
                poly.append(ekey[kk])
        # fan from an inserted vertex chosen by mirror-invariant geometry so both sides triangulate alike
        Vn = np.array(newV)
        ins = [i for i in range(len(poly)) if poly[i] >= nv]
        r0 = min(ins, key=lambda i: (round(Vn[poly[i] - nv][0], 6), round(Vn[poly[i] - nv][2], 6)))
        poly = poly[r0:] + poly[:r0]
        for k in range(1, len(poly) - 1):
            out_f.append([poly[0], poly[k], poly[k + 1]])
            out_m.append(mat[f])
    V2 = np.r_[V, np.array(newV).reshape(-1, 3)]
    F2 = np.r_[F[keep], np.array(out_f, F.dtype).reshape(-1, 3)]
    m2_ = np.r_[mat[keep], np.array(out_m, mat.dtype)]
    return V2, F2, m2_, len(fi)


def c2_split(out):
    """split the RQ81 skin along the wing side crease (the cut where the wing top meets the kept side): the tall side
    triangles would leave a jagged cut. Planar splits only (shape unchanged). -> work/c2_body.npz"""
    d = np.load(_c2(out, 'rq81_body.npz'))
    V, F, mat = d['co'].astype(np.float64), d['tri'].astype(np.int64), d['mat']
    C = json.load(open(_c2(out, 'c2_curves.json')))
    cf = _curve_fns(C)
    w = CFG['c2']['wing']
    x0, x1 = w['bead_switch_x'], cf['door'](cf['door_y'][1])[0]
    yz = cf['crease'](V[:, 0])
    phi = V[:, 2] - yz[:, 1]
    c = V[F].mean(1)
    ycr = cf['crease'](c[:, 0])
    mask = ((c[:, 0] > x0 - 0.3) & (c[:, 0] < x1 - 0.02) & (np.abs(c[:, 1]) > -ycr[:, 0] - 0.4) & (np.abs(c[:, 2] - ycr[:, 1]) < 1.5))
    V2, F2, m2_, n = _split_levelset(V, F, mat, mask, phi)
    nb_ = 0
    if CFG['c2']['bonnet'].get('front_offset_mm', 0.0) > 0:
        # bonnet front joint line on the top skin (mirror-symmetric: phi uses |y|)
        ayv = np.abs(V2[:, 1])
        phi = V2[:, 0] - (cf['bead'](ayv)[:, 0] + _front_off(cf, ayv))
        c = V2[F2].mean(1)
        fn_, _ = face_normals(V2, F2)
        ayc = np.abs(c[:, 1])
        bxc = cf['bead'](ayc)[:, 0] + _front_off(cf, ayc)
        ys_ = -cf['seam'](c[:, 0])[:, 0]
        mask = ((ayc > cf['ymax_g']) & (ayc < ys_ + 0.5) & (np.abs(c[:, 0] - bxc) < 1.5) & (fn_[:, 2] > 0.3) & (c[:, 2] > 20))
        V2, F2, m2_, nb_ = _split_levelset(V2, F2, m2_, mask, phi)
    nw_ = 0
    if w.get('rear', 'door') == 'shut':
        # A4.4: the wings end on the bonnet rear shut line continued across the wing (nothing aft of it is touched)
        ayv = np.abs(V2[:, 1])
        phi = V2[:, 0] - _rear_x(cf, ayv)
        c = V2[F2].mean(1)
        fn_, _ = face_normals(V2, F2)
        ayc = np.abs(c[:, 1])
        mask = ((ayc > cf['ymax_r'] + 0.3) & (ayc < 28.0) & (np.abs(c[:, 0] - _rear_x(cf, ayc)) < 1.5) & (fn_[:, 2] > 0.2) & (c[:, 2] > 22))
        V2, F2, m2_, nw_ = _split_levelset(V2, F2, m2_, mask, phi)
    ev, cnt, m2e, f1, f2, ang = edges(V2, F2)
    ev0, cnt0 = edges(V, F)[:2]
    np.savez(_c2(out, 'c2_body.npz'), co=V2, tri=F2, mat=m2_, names=d['names'])
    log(out, f'c2_split: {n} faces split on the crease, {nb_} on the bonnet front line, {nw_} on the wing rear line, {len(V2) - len(V)} new vertices; open edges {int((cnt == 1).sum())} '
             f'(RQ81 {int((cnt0 == 1).sum())}), non-manifold {int((cnt > 2).sum())} (RQ81 {int((cnt0 > 2).sum())})')


def load_c2body(out):
    d = np.load(_c2(out, 'c2_body.npz'))
    names = list(d['names'])
    mm = np.unique(names, return_inverse=True)[1][d['mat']]
    paint = list(np.unique(names)).index(CFG['source']['paint_material'])
    return d['co'].astype(np.float64), d['tri'].astype(np.int64), mm, paint


def c2_regions(out):
    """A4.1 removal sets on RQ81: bonnet (both halves), left wing, right wing (mirror). Faces are chosen by the frozen
    curves (cut at the groove floor where there is a groove, on the feature line where there is none), paint only plus
    the panel's own groove wall, flooded from a seed. -> work/c2_regions.npz"""
    import scipy.sparse as sp
    import scipy.sparse.csgraph as cg
    c2 = CFG['c2']
    V, F, MM, PAINT = load_c2body(out)
    names = list(np.unique(list(np.load(_c2(out, 'rq81_body.npz'))['names'])))
    GRA = names.index('Graphite')
    C = json.load(open(_c2(out, 'c2_curves.json')))
    cf = _curve_fns(C)
    fn, _ = face_normals(V, F)
    c = V[F].mean(1)
    x, y, z = c[:, 0], c[:, 1], c[:, 2]
    ay = np.abs(y)
    paint = MM == PAINT
    gra = MM == GRA
    ev, cnt, m2, f1, f2, ang = edges(V, F)
    # bonnet
    sy = cf['seam'](x)[:, 0]
    rlp = np.c_[cf['rlip'](np.linspace(0, cf['ymax_r'], 400))]
    near_rl = _poly_dist(np.c_[x, ay], np.c_[rlp[:, 0], np.linspace(0, cf['ymax_r'], 400)]) < 0.4
    fz = cf['floor'](np.minimum(ay, cf['ymax_g']))[:, 1]
    okb = ((paint | (gra & near_rl)) & (x > _front_x(cf, ay)) & (x < _rear_x(cf, ay)) & (-ay > sy) & (z > 15)
           & ((ay > cf['ymax_g'] + 0.3) | (z > fz - 0.03))
           & (x > -73) & (x < -38))
    bon = flood(c, fn, okb, f1, f2, np.zeros(len(f1), bool), c2['bonnet']['seed'])
    # left wing
    by = cf['beadw'](x)[:, 0]
    cz = cf['crease'](x)[:, 1]
    xb0, xb1 = float(np.array(C['bead_wing'])[:, 0].min()), c2['wing']['bead_switch_x']
    yD, xD = cf['seam'](cf['seam_x'][1])[0], cf['seam_x'][1]
    yG = -cf['door_y'][0]
    xG = cf['door'](cf['door_y'][0])[0]
    xl = np.where(y > yG, xD + (xG - xD) * (y - yD) / (yG - yD), -32.10)
    wall = gra & (np.abs(fn[:, 0]) > 0.7) & (x < -32.10) & (x > -32.3) & (y < yG + 0.05)
    okw = ((paint | wall) & (y < 0) & (y < sy) & (x > xb0) & (x < np.maximum(xl, -32.10) + 0.0) & (z > 17)
           & np.where(x < xb1, y > by, z > cz) & ~bon)
    okw &= np.where(paint, x < np.minimum(xl, -32.19 + 0.0 * x) + (y > yG) * 10, True) | ~paint
    if c2['wing'].get('rear', 'door') == 'shut':
        okw = (paint & (y < 0) & (y < sy) & (x > xb0) & (x < _rear_x(cf, ay)) & (z > 17) & np.where(x < xb1, y > by, z > cz) & ~bon)
    wl = flood(c, fn, okw, f1, f2, np.zeros(len(f1), bool), c2['wing']['seed'])
    mi, md = mirror_map(V)
    assert md < 1e-6
    key = lambda T: np.sort(T, 1) @ np.array([1, len(V), len(V) ** 2], dtype=object)
    fk = {tuple(sorted(t)): i for i, t in enumerate(F[wl].tolist())}
    allk = {}
    Fm = np.sort(mi[F], 1)
    wr = np.zeros(len(F), bool)
    S = np.sort(F, 1)
    order = np.lexsort(S.T[::-1])
    Ss = S[order]
    q = np.sort(mi[F[wl]], 1)
    lo = np.searchsorted(Ss[:, 0], q[:, 0])
    hit = []
    for r_, l0 in zip(q, lo):
        j = l0
        while j < len(Ss) and Ss[j, 0] == r_[0]:
            if (Ss[j] == r_).all():
                hit.append(order[j])
                break
            j += 1
    wr[np.array(hit)] = True
    assert wr.sum() == wl.sum(), 'wing mirror mismatch'
    reg = np.zeros(len(F), np.int8)
    reg[bon] = 1
    reg[wl] = 2
    reg[wr] = 3
    reg = _clean_regions(V, F, reg, ev, m2, f1, f2, paint | gra, out)
    loops = {}
    for k in (1, 2, 3):
        inr = reg == k
        bm = np.zeros(len(ev), bool)
        bm[m2] = inr[f1] != inr[f2]
        # open edges (one face) inside the region would be a hole in the shell
        E = ev[bm]
        L = _order_loops(E.tolist())
        loops[k] = L
        log(out, f'c2_regions {k}: {int(inr.sum())} faces, loops {[len(l) for l in L]}')
    np.savez(_c2(out, 'c2_regions.npz'), reg=reg, **{f'loop{k}': loops[k][0] for k in loops},
             **{f'hole{k}_{i}': l for k in loops for i, l in enumerate(loops[k][1:])})
    json.dump({k: (np.asarray(v).tolist() if not callable(v) else None) for k, v in cf.items() if not callable(v)},
              open(_c2(out, 'c2_curvefns.json'), 'w'))


def _arc(P):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]


def _at_frac(P, t):
    """points at arc-length fractions t along polyline P"""
    d = _arc(P)
    q = np.asarray(t, float) * d[-1]
    return np.c_[[np.interp(q, d, P[:, k]) for k in range(P.shape[1])]].T


def _coons(B, T, L, R, s, t):
    """2D Coons patch: B(t) bottom (s=0), T(t) top (s=1), L(s) left (t=0), R(s) right (t=1); polylines; grid [s, t]"""
    ev_ = lambda P, q: P(q) if callable(P) else _at_frac(P, q)
    b, tp = ev_(B, t), ev_(T, t)
    l, r = ev_(L, s), ev_(R, s)
    B, T = ev_(B, np.r_[0.0, 1.0]), ev_(T, np.r_[0.0, 1.0])
    S, Tt = np.meshgrid(s, t, indexing='ij')
    G = ((1 - S)[..., None] * b[None] + S[..., None] * tp[None] + (1 - Tt)[..., None] * l[:, None] + Tt[..., None] * r[:, None]
         - ((1 - S) * (1 - Tt))[..., None] * B[0] - ((1 - S) * Tt)[..., None] * B[-1]
         - (S * (1 - Tt))[..., None] * T[0] - (S * Tt)[..., None] * T[-1])
    return G


def c2_cage(out):
    """A4.1 cages: bonnet (full, mirror of a half: centre and side sub-patches split on the swage loop) and the left
    wing, regular quad grids at about 3 mm with a 0.3 mm ring at every edge; the lip ring carries crease 1.0 on the
    groove parts, the swage loop crease 0.5 over the traced RQ81 swage. Targets: kept-cut loop (boundary), lip curves,
    RQ81 panel vertices less 0.5 mm at the shut lips. -> work/c2_cage_{bonnet,wing}.npz"""
    from scipy.spatial import cKDTree
    c2 = CFG['c2']
    V, F, MM, PAINT = load_c2body(out)
    names = list(np.unique(list(np.load(_c2(out, 'rq81_body.npz'))['names'])))
    GRA = names.index('Graphite')
    vg = np.zeros(len(V), bool)
    vg[F[MM == GRA].ravel()] = True
    C = json.load(open(_c2(out, 'c2_curves.json')))
    cf = _curve_fns(C)
    R = np.load(_c2(out, 'c2_regions.npz'))
    reg = R['reg']
    tr = C['swage']
    ring = c2['wall_mm']

    def lifter(k):
        vi = np.unique(F[reg == k].ravel())
        vi = vi[~vg[vi]]
        kd = cKDTree(V[vi, :2])
        return lambda P: np.concatenate([P[..., :2], V[vi[kd.query(P[..., :2].reshape(-1, 2))[1]], 2].reshape(P.shape[:-1] + (1,))], -1)

    def ladder(n, d0, d1):
        """0, d0, (n interior steps), 1-d1, 1"""
        return np.r_[0, d0 + (1 - d0 - d1) * np.arange(n + 1) / n, 1]

    # ------------------------------------------------------------------ bonnet half (left), columns centre -> seam
    b = c2['bonnet']
    yg, yr = cf['ymax_g'], cf['ymax_r']
    ys = np.linspace(0, 1, 200)
    # seam crossing of the front (bead) and rear (extension) cuts
    yy = np.linspace(yg, 26, 4000)
    fxx = _front_x(cf, yy)
    i = np.argmin(np.abs(-yy - cf['seam'](fxx)[:, 0]))
    yFs, xFs = yy[i], fxx[i]
    rxx = _rear_x(cf, yy)
    i = np.argmin(np.abs(-yy - cf['seam'](rxx)[:, 0]))
    yRs, xRs = yy[i], rxx[i]
    Bc = np.c_[_front_x(cf, ys * yg), -ys * yg]                     # front centre part (floor)
    Tc = np.c_[_rear_x(cf, ys * yr), -ys * yr]                      # rear centre part (groove centre)
    xs_sw = np.linspace(Bc[-1, 0], Tc[-1, 0], 300)
    swy = swage_y(tr, xs_sw)
    swy = swy + (yg - swy[0]) * (1 - np.linspace(0, 1, 300)) + (yr - swy[-1]) * np.linspace(0, 1, 300)
    Sw = np.c_[xs_sw, -swy]
    Lc = np.c_[np.linspace(Bc[0, 0], Tc[0, 0], 300), np.zeros(300)]
    Bs = np.c_[_front_x(cf, yg + ys * (yFs - yg)), -(yg + ys * (yFs - yg))]
    Ts = np.c_[_rear_x(cf, yr + ys * (yRs - yr)), -(yr + ys * (yRs - yr))]
    xs_se = np.linspace(xFs, xRs, 300)
    Se = np.c_[xs_se, cf['seam'](xs_se)[:, 0]]
    Se[0, 1], Se[-1, 1] = -yFs, -yRs
    nu, ncn, nsd = b['nu'], b['n_centre'], b['n_side']
    Lb = np.median(_arc(Lc)[-1:])
    s = ladder(nu, ring / Lb, ring / Lb)
    tc = np.arange(ncn + 1) / ncn
    Wd = np.linalg.norm(Sw[150] - Se[150])
    tsd = np.r_[np.arange(nsd + 1) / nsd * (1 - ring / Wd), 1.0]
    tsd = np.unique(np.r_[tsd, np.array(b.get('side_extra', []), float) * (1 - ring / Wd)])   # local column at the grille-end riser
    G1 = _coons(Bc, Tc, Lc, Sw, s, tc)
    G2 = _coons(Bs, Ts, Sw, Se, s, tsd)
    G = np.concatenate([G1, G2[:, 1:]], 1)                          # [rows, cols] 2D, col 0 = centre
    NRb, NJb = G.shape[0] - 1, G.shape[1] - 1
    lift = lifter(1)
    G3 = lift(G)
    # groove rows: front centre part ring0 = floor, ring1 = lip; rear centre part ring0 = groove centre, ring1 = lip
    for j in range(ncn + 1):
        ay = -G[0, j, 1]
        G3[0, j] = [cf['floor'](ay)[0], -ay, cf['floor'](ay)[1]]
        G3[1, j] = [cf['lip'](ay)[0], -ay, cf['lip'](ay)[1]]
        ay = -G[-1, j, 1]
        G3[-1, j] = [cf['rear'](ay)[0], -ay, cf['rear'](ay)[1]]
        G3[-2, j] = [cf['rlip'](ay)[0], -ay, cf['rlip'](ay)[1]]
    # seam ring0 on the seam line
    G3[:, -1, 2] = cf['seam'](G3[:, -1, 0])[:, 1]
    if CFG['c2']['bonnet'].get('front_offset_mm', 0.0) == 0:
        G3[0, ncn:, 2] = cf['bead'](-G3[0, ncn:, 1])[:, 1]
    crease = []
    gid = lambda i, j: i * (NJb + 1) + j
    for j in range(ncn):
        crease += [(gid(1, j), gid(1, j + 1), c2['lip_crease']), (gid(NRb - 1, j), gid(NRb - 1, j + 1), c2['lip_crease'])]
    swc = []
    for i in range(NRb):
        x0, x1 = G3[i, ncn, 0], G3[i + 1, ncn, 0]
        if x0 >= tr['x_first'] - 1e-6 and x1 <= tr['x_last'] + 1e-6:
            swc.append((gid(i, ncn), gid(i + 1, ncn)))
    half = dict(G=G3, ncn=ncn, crease=crease, swc=swc)
    # full bonnet: mirror columns (centre column shared)
    NJf = 2 * NJb
    Gf = np.concatenate([G3[:, ::-1][:, :-1] * [1, -1, 1], G3], 1)     # col 0 = right seam ... col NJb = centre ... col 2NJb = left seam
    Gf[:, NJb, 1] = 0.0
    fid = lambda i, j: i * (NJf + 1) + j
    jm = lambda jh: NJb + jh                                            # left half column
    jr = lambda jh: NJb - jh                                            # right half column
    cr = []
    for a, b_, w in crease:
        ia, ja = divmod(a, NJb + 1)
        ib, jb = divmod(b_, NJb + 1)
        cr += [(fid(ia, jm(ja)), fid(ib, jm(jb)), w), (fid(ia, jr(ja)), fid(ib, jr(jb)), w)]
    for a, b_ in swc:
        ia, ja = divmod(a, NJb + 1)
        ib, jb = divmod(b_, NJb + 1)
        cr += [(fid(ia, jm(ja)), fid(ib, jm(jb)), -1.0), (fid(ia, jr(ja)), fid(ib, jr(jb)), -1.0)]   # -1: swage weight set per run
    # lip lines (grid rows, full-width index ranges) for the lip term
    lips = [dict(axis='row', idx=1, j0=jr(ncn), j1=jm(ncn), curve='lip'),
            dict(axis='row', idx=NRb - 1, j0=jr(ncn), j1=jm(ncn), curve='rlip')]
    # boundary corners (vertex crease 1.0) where the cut turns: grille floor -> bead riser, rear groove -> extension
    corners = [fid(0, jm(ncn)), fid(0, jr(ncn)), fid(NRb, jm(ncn)), fid(NRb, jr(ncn))]
    _save_cage(out, 'bonnet', V, F, reg, 1, vg, cf, Gf, cr, lips, mirror=True, corners=corners)
    # ------------------------------------------------------------------ left wing, rows front -> rear, cols seam -> crease
    w = c2['wing']
    xA = cf['seam_x'][0]
    bwa = np.array(C['bead_wing'])
    xB = w['bead_switch_x']
    xbw = np.linspace(xA, xB, 200)
    Bw = np.c_[xbw, cf['beadw'](xbw)[:, 0]]
    Bw[0] = [xA, cf['seam'](xA)[0]]
    rear_shut = w.get('rear', 'door') == 'shut'
    xD = cf['seam_x'][1]
    yD = cf['seam'](xD)[0]
    dy = np.linspace(cf['door_y'][0], cf['door_y'][1], 200)
    xC = cf['door'](cf['door_y'][1])[0]
    Tw = np.r_[[[xD, yD]], np.c_[cf['door'](dy)[:, 0], -dy]]
    if rear_shut:
        xD, yD = xRs, -yRs
        xc = xRs
        for _ in range(30):
            xc = float(_rear_x(cf, -cf['crease'](np.array([xc]))[0, 0]))
        ay_ = np.linspace(yRs, -cf['crease'](np.array([xc]))[0, 0], 200)
        Tw = np.c_[_rear_x(cf, ay_), -ay_]
    xse = np.linspace(xA, xD, 400)
    Lw = np.c_[xse, cf['seam'](xse)[:, 0]]
    xcr = np.linspace(xB, Tw[-1, 0], 400)
    Rw = np.c_[xcr, cf['crease'](xcr)[:, 0]]
    Rw[0] = Bw[-1]
    Rw[-1] = Tw[-1]
    nuw, nvw = w['nu'], w['nv']
    Lw_len = _arc(Lw)[-1]
    sw_ = ladder(nuw, ring / Lw_len, ring / Lw_len)
    Ww = 3.0
    tw = ladder(nvw, ring / Ww, ring / Ww)
    tg = tw[2]                                                         # rear: cols 0..2 from the seam end to the groove start
    TwD, TwG = Tw[:2], Tw[1:]

    def Tw_f(q):
        q = np.asarray(q, float)
        a = _at_frac(TwD, np.clip(q / tg, 0, 1))
        b_ = _at_frac(TwG, np.clip((q - tg) / (1 - tg), 0, 1))
        return np.where((q <= tg)[:, None], a, b_)
    Gw = _coons(Bw, Tw if rear_shut else Tw_f, Lw, Rw, sw_, tw)
    NRw, NJw = Gw.shape[0] - 1, Gw.shape[1] - 1
    Gw3 = lifter(2)(Gw)
    Gw3[:, 0, 2] = cf['seam'](Gw3[:, 0, 0])[:, 1]
    Gw3[:, -1, 1:] = cf['crease'](Gw3[:, -1, 0])
    Gw3[0, :, 2] = cf['beadw'](Gw3[0, :, 0])[:, 1]
    Gw3[0, 0, 2] = cf['seam'](xA)[1]
    # rear rows: door groove part (|y| >= door start): ring1 = lip, ring0 = 0.3 mm down the wall
    wid = lambda i, j: i * (NJw + 1) + j
    crw, gro = [], []
    for j in range(NJw + 1):
        ay = -Gw[-1, j, 1]
        if j >= 2 and not rear_shut:
            gro.append(j)
            p = np.r_[cf['door'](ay)[0], -ay, cf['door'](ay)[1]]
            Gw3[-2, j] = p
            nrm = np.r_[0.0, -0.7071, 0.7071]
            dn = -nrm
            dn[0] = 0
            Gw3[-1, j] = p + ring * dn / np.linalg.norm(dn)
    for a, b_ in zip(gro[:-1], gro[1:]):
        crw.append((wid(NRw - 1, a), wid(NRw - 1, b_), c2['lip_crease']))
    lipsw = [dict(axis='row', idx=NRw - 1, j0=gro[0], j1=gro[-1], curve='door')] if gro else []
    # boundary corner (vertex crease) where the rear cut turns from the seam-end diagonal into the door groove
    _save_cage(out, 'wing', V, F, reg, 2, vg, cf, Gw3, crw, lipsw, mirror=False, door_cols=gro,
               corners=[wid(NRw, gro[0]), wid(NRw - 1, gro[0])] if (gro and w.get('corner_door', 0)) else [])
    log(out, f'c2_cage: bonnet {Gf.shape[0]}x{Gf.shape[1]} verts, wing {Gw3.shape[0]}x{Gw3.shape[1]} verts; '
             f'bonnet seam corners front ({xFs:.2f},{-yFs:.2f}) rear ({xRs:.2f},{-yRs:.2f}); door groove cols {gro}')


def _lip_pts(cf, name, n=400):
    if name == 'lip':
        ay = np.linspace(0, cf['ymax_g'], n)
        P = np.c_[cf['lip'](ay)[:, 0], -ay, cf['lip'](ay)[:, 1]]
    elif name == 'rlip':
        ay = np.linspace(0, cf['ymax_r'], n)
        P = np.c_[cf['rlip'](ay)[:, 0], -ay, cf['rlip'](ay)[:, 1]]
    else:
        ay = np.linspace(cf['door_y'][0], cf['door_y'][1], n)
        P = np.c_[cf['door'](ay)[:, 0], -ay, cf['door'](ay)[:, 1]]
    return P


def _save_cage(out, name, V, F, reg, k, vg, cf, G, cr, lips, mirror, door_cols=(), corners=()):
    from scipy.spatial import cKDTree
    c2 = CFG['c2']
    NR, NJ = G.shape[0] - 1, G.shape[1] - 1
    co = G.reshape(-1, 3)
    idx = np.arange(len(co)).reshape(NR + 1, NJ + 1)
    Q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    # data: RQ81 vertices of the panel (left half for the bonnet the mirror is exact), no groove wall, 0.5 mm off the lips
    vi = np.unique(F[reg == k].ravel())
    vi = vi[~vg[vi]]
    D = V[vi]
    if lips:
        lipP = np.vstack([_lip_pts(cf, l['curve']) for l in lips])
        if mirror:
            lipP = np.r_[lipP, lipP * [1, -1, 1]]
        dl = cKDTree(lipP).query(D)[0]
        keep = dl > c2['shut_data_clear_mm']
    else:
        keep = np.ones(len(D), bool)
    # boundary targets: the kept-cut loop; door groove floor replaced by the 0.3 mm-deep wall line
    L = R_ = None
    loop = np.load(_c2(out, 'c2_regions.npz'))[f'loop{k}']
    BT = V[loop]
    if len(door_cols):
        flo = vg[loop] & (BT[:, 0] > -32.3) & (BT[:, 1] < -cf['door_y'][0] + 0.05)
        dp = _lip_pts(cf, 'door')
        dn = np.r_[0.0, 0.7071, -0.7071]
        BT = np.r_[BT[~flo], dp + c2['wall_mm'] * dn]
    np.savez(_c2(out, f'c2_cage_{name}.npz'), co=co, quads=Q, NR=NR, NJ=NJ, crease=np.array(cr, float).reshape(-1, 3),
             data=D[keep], data_all=D, bt=BT, loop=loop, mirror=mirror, corners=np.array(corners, int),
             **{f'lip{i}_line': np.r_[0 if l['axis'] == 'row' else 1, l['idx'], l['j0'], l['j1']] for i, l in enumerate(lips)},
             **{f'lip{i}_pts': (np.r_[_lip_pts(cf, l['curve']), _lip_pts(cf, l['curve']) * [1, -1, 1]] if mirror else _lip_pts(cf, l['curve']))
                for i, l in enumerate(lips)})
    log(out, f'c2_cage {name}: cage {len(co)} verts {len(Q)} quads, crease edges {len(cr)}, data {int(keep.sum())}/{len(D)}, '
             f'boundary targets {len(BT)}')


def b_c2stencil(out, name, swage_w='0.5', level=''):
    """Blender: the cage as a mesh with its crease_edge attribute, SUBSURF limit (PRESERVE_CORNERS, creases, quality 3),
    stencils at the level -> work/c2_st_{name}.npz (S rows/cols/vals, limit co, limit quads, cage grid coords)"""
    import bpy
    sys.path.insert(0, HERE)
    import body
    lv = int(level or CFG['c2']['level'])
    d = np.load(_c2(out, f'c2_cage_{name}.npz'))
    co, Q = d['co'], d['quads']
    me = body.mesh_from_arrays('cage_' + name, co, Q)
    ek = {tuple(sorted(e.vertices)): e.index for e in me.edges}
    cw = np.zeros(len(me.edges))
    for a, b_, w in d['crease']:
        cw[ek[tuple(sorted((int(a), int(b_))))]] = float(swage_w) if w < 0 else w
    at = me.attributes.new('crease_edge', 'FLOAT', 'EDGE')
    at.data.foreach_set('value', cw)
    if 'corners' in d and len(d['corners']) and CFG['c2'].get('corner_crease', 0) > 0:
        cv = np.zeros(len(me.vertices))
        cv[d['corners']] = CFG['c2']['corner_crease']
        me.attributes.new('crease_vert', 'FLOAT', 'POINT').data.foreach_set('value', cv)
    ob = bpy.data.objects.new('cage_' + name, me)
    bpy.context.scene.collection.objects.link(ob)
    ss = ob.modifiers.new('ss', 'SUBSURF')
    ss.levels = ss.render_levels = 1
    ss.quality = 3
    ss.use_limit_surface = True
    ss.boundary_smooth = 'PRESERVE_CORNERS'
    ss.use_creases = True
    ss.use_custom_normals = False
    r, c, v, Lc, fvL = body.limit_stencils(ob, lv, lambda *a: log(out, ' '.join(map(str, a))))
    NR, NJ = int(d['NR']), int(d['NJ'])
    IJ = np.c_[np.repeat(np.arange(NR + 1), NJ + 1), np.tile(np.arange(NJ + 1), NR + 1)].astype(float)
    uv = np.zeros((len(Lc), 2))
    for k in range(2):
        np.add.at(uv[:, k], r, v * IJ[c, k])
    np.savez(_c2(out, f'c2_st_{name}.npz'), r=r, c=c, v=v, Lc=Lc, fvL=fvL, uv=uv, ncage=len(co), swage_w=float(swage_w), level=lv)
    log(out, f'c2stencil {name}: {len(Lc)} limit verts, {len(fvL)} limit quads, uv range {uv.min(0)}..{uv.max(0)}')


def _closest_tris(P, Vt, T, k=8):
    """closest points of P on the triangle mesh (Vt, T): face index, barycentric, distance"""
    from scipy.spatial import cKDTree
    sys.path.insert(0, HERE)
    from body import closest_on_tris
    cen = Vt[T].mean(1)
    _, cand = cKDTree(cen).query(P, k=k)
    best_d = np.full(len(P), np.inf)
    best_f = np.zeros(len(P), int)
    best_b = np.zeros((len(P), 3))
    for j in range(k):
        f = cand[:, j]
        b, d2 = closest_on_tris(P, Vt[T[f, 0]], Vt[T[f, 1]], Vt[T[f, 2]])
        m = d2 < best_d
        best_d[m], best_f[m], best_b[m] = d2[m], f[m], b[m]
    return best_f, best_b, np.sqrt(best_d)


def _closest_poly(P, Lp):
    """closest points of P on the polyline Lp: segment index, t, distance"""
    from scipy.spatial import cKDTree
    A, B = Lp[:-1], Lp[1:]
    _, cand = cKDTree((A + B) / 2).query(P, k=min(6, len(A)))
    cand = cand.reshape(len(P), -1)
    best = (np.full(len(P), np.inf), np.zeros(len(P), int), np.zeros(len(P)))
    for j in range(cand.shape[1]):
        i = cand[:, j]
        ab = B[i] - A[i]
        t = np.clip(((P - A[i]) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-20), 0, 1)
        d = np.linalg.norm(A[i] + t[:, None] * ab - P, axis=1)
        m = d < best[0]
        best[0][m], best[1][m], best[2][m] = d[m], i[m], t[m]
    return best[1], best[2], best[0]


def _limit_struct(st, NR, NJ):
    lv = int(st['level'])
    n = 2 ** lv
    g = np.rint(st['uv'] * n).astype(int)
    LG = -np.ones((NR * n + 1, NJ * n + 1), int)
    LG[g[:, 0], g[:, 1]] = np.arange(len(g))
    assert (LG >= 0).all(), 'limit grid not complete'
    border = np.r_[LG[0, :], LG[1:, -1], LG[-1, -2::-1], LG[-2:0:-1, 0]]
    fv = st['fvL']
    T = np.r_[fv[:, [0, 1, 2]], fv[:, [0, 2, 3]]]
    return LG, n, border, T


def c2_fit(out, name, lam, swage_w='0.5'):
    """python3: cage fit for one panel: min sum w|S(u)X - d|^2 / sum w + lam |D2 X|^2 / n_D2 with footpoints refreshed
    (data = RQ81 panel vertices, boundary = kept-cut loop, lip = lip curves on the crease-1.0 ring); D2 along the cage rows
    and columns, dropped across creases and over the 0.3 mm ring cells; the bonnet is symmetrised (mirror-exact data).
    -> work/c2_fit_{name}_{lam}.npz (cage, limit) + json stats"""
    import scipy.sparse as sp
    from scipy.sparse.linalg import lsqr
    c2 = CFG['c2']
    lam = float(lam)
    d = np.load(_c2(out, f'c2_cage_{name}.npz'))
    st = np.load(_c2(out, f'c2_st_{name}.npz'))
    assert abs(float(st['swage_w']) - float(swage_w)) < 1e-9, 'stencils built for another swage crease'
    NR, NJ = int(d['NR']), int(d['NJ'])
    nC = len(d['co'])
    S = sp.csr_matrix((st['v'], (st['r'], st['c'])), shape=(len(st['Lc']), nC))
    LG, n, border, T = _limit_struct(st, NR, NJ)
    border_c = np.r_[border, border[:1]]
    lips = []
    i = 0
    while f'lip{i}_line' in d:
        ax, idx, j0, j1 = d[f'lip{i}_line']
        line = LG[idx * n, j0 * n:j1 * n + 1] if ax == 0 else LG[j0 * n:j1 * n + 1, idx * n]
        lips.append((line, d[f'lip{i}_pts']))
        i += 1
    # D2 rows
    gid = lambda i_, j_: i_ * (NJ + 1) + j_
    ce = d['crease']
    crv = {}
    for a, b_, w in ce:
        ia, ja = divmod(int(a), NJ + 1)
        ib, jb = divmod(int(b_), NJ + 1)
        dirn = 'i' if ja == jb else 'j'                       # crease line running along i (a column) or j (a row)
        for v_ in (int(a), int(b_)):
            crv.setdefault(v_, set()).add(dirn)
    rows, cols, vals = [], [], []
    r_ = 0
    for i_ in range(NR + 1):
        for j_ in range(NJ + 1):
            v_ = gid(i_, j_)
            if 1 < i_ < NR - 1 and 'j' not in crv.get(v_, ()):       # D2 along i (across a row crease is dropped)
                rows += [r_] * 3; cols += [gid(i_ - 1, j_), v_, gid(i_ + 1, j_)]; vals += [1, -2, 1]; r_ += 1
            if 1 < j_ < NJ - 1 and 'i' not in crv.get(v_, ()):
                rows += [r_] * 3; cols += [gid(i_, j_ - 1), v_, gid(i_, j_ + 1)]; vals += [1, -2, 1]; r_ += 1
    D2 = sp.csr_matrix((vals, (rows, cols)), shape=(r_, nC))
    # ring term: the 0.3 mm ring edges (border row/col to the next) keep their initial vector, so the lip loop and the
    # loop 0.3 mm deeper cannot cross (no D2 runs over the ring cells)
    rr, rc, rv = [], [], []
    rn = nring_ = 0
    wr_ = float(c2.get('w_ring', 1.0))
    we_ = float(c2[name].get('w_membrane', c2.get('w_membrane', 0.0)))
    for i_ in range(NR + 1):
        for j_ in range(NJ + 1):
            if we_ > 0:
                # membrane: every cage edge keeps its length along its initial direction (tangential layout, no folds)
                for b_ in ((i_ + 1, j_), (i_, j_ + 1)):
                    if b_[0] <= NR and b_[1] <= NJ and not (i_ in (0, NR - 1) and b_[0] == i_ + 1) and not (j_ in (0, NJ - 1) and b_[1] == j_ + 1):
                        rr += [rn, rn]; rc += [gid(i_, j_), gid(*b_)]; rv += [np.sqrt(we_ / wr_), -np.sqrt(we_ / wr_)]; rn += 1
            for a_, b_ in (((i_, j_), (1, j_)) if i_ == 0 else ((i_, j_), (NR - 1, j_)) if i_ == NR else (None, None),
                           ((i_, j_), (i_, 1)) if j_ == 0 else ((i_, j_), (i_, NJ - 1)) if j_ == NJ else (None, None)):
                if a_ is None:
                    continue
                rr += [rn, rn]; rc += [gid(*a_), gid(*b_)]; rv += [1, -1]; rn += 1; nring_ += 1
    RG = sp.csr_matrix((rv, (rr, rc)), shape=(rn, nC))
    RG0 = RG @ d['co']
    rl0 = np.linalg.norm(RG0, axis=1)
    e0 = RG0 / np.maximum(rl0, 1e-9)[:, None]
    # rows carry their own scale (membrane rows sqrt(w_membrane / w_ring)); e0 is direction only, rl0 the scaled target
    # the ring width along the edge's own initial direction only (e0 . (Xa - Xb) = |X0a - X0b|): x, y, z coupled
    RG3 = sp.hstack([sp.diags(e0[:, k]) @ RG for k in range(3)]).tocsr()
    wr_ = float(c2.get('w_ring', 1.0))
    X = d['co'].copy()
    D, BT = d['data'], d['bt']
    wb, wl = c2['w_boundary'], c2['w_lip']
    tp_ = _c2(out, f'c2_thin_{name}.npy')
    dw = np.load(tp_) if os.path.exists(tp_) else np.ones(len(D))
    tb_ = _c2(out, f'c2_thinbias_{name}.npy')
    D = D + np.load(tb_) if os.path.exists(tb_) else D
    for it in range(c2['iters']):
        L = S @ X
        f, bary, _ = _closest_tris(D, L, T)
        Bd = sp.csr_matrix((bary.ravel(), (np.repeat(np.arange(len(D)), 3), T[f].ravel())), shape=(len(D), len(L)))
        blocks, rhs, wts = [Bd @ S], [D], [dw]
        si, tt, _ = _closest_poly(BT, L[border_c])
        Bb = sp.csr_matrix((np.r_[1 - tt, tt], (np.r_[np.arange(len(BT)), np.arange(len(BT))], np.r_[border_c[si], border_c[si + 1]])),
                           shape=(len(BT), len(L)))
        blocks.append(Bb @ S); rhs.append(BT); wts.append(np.full(len(BT), wb))
        for line, P in lips:
            si, tt, _ = _closest_poly(P, L[line])
            Bl = sp.csr_matrix((np.r_[1 - tt, tt], (np.r_[np.arange(len(P)), np.arange(len(P))], np.r_[line[si], line[si + 1]])),
                               shape=(len(P), len(L)))
            blocks.append(Bl @ S); rhs.append(P); wts.append(np.full(len(P), wl))
        w = np.concatenate(wts)
        sw = np.sqrt(w / w.sum())
        A = sp.vstack(blocks).tocsr()
        Rh = np.vstack(rhs)
        sr = np.sqrt(wr_ / max(nring_, 1))
        K = sp.vstack([sp.diags(sw) @ A, np.sqrt(lam / max(D2.shape[0], 1)) * D2]).tocsr()
        K3 = sp.vstack([sp.block_diag([K, K, K]), sr * RG3]).tocsr()
        r3 = np.r_[np.concatenate([np.r_[sw * Rh[:, k], np.zeros(D2.shape[0])] for k in range(3)]), sr * rl0]
        x0 = X.T.ravel()
        sol = lsqr(K3, r3 - K3 @ x0, damp=1e-2 / np.sqrt(nC), atol=1e-12, btol=1e-12, iter_lim=200000)
        X1 = (x0 + sol[0]).reshape(3, nC).T
        if bool(d['mirror']):
            G = X1.reshape(NR + 1, NJ + 1, 3)
            G = (G + G[:, ::-1] * [1, -1, 1]) / 2
            G[:, NJ // 2, 1] = 0
            X1 = G.reshape(-1, 3)
        mv = np.abs(X1 - X).max()
        X = X1
        log(out, f'c2_fit {name} lam {lam:g} it {it}: cage step max {mv:.4f} mm')
    L = S @ X
    _, _, dd = _closest_tris(d['data_all'], L, T)
    _, _, db = _closest_poly(BT, L[border_c])
    lr = [float(np.quantile(_closest_poly(P, L[line])[2], 0.99)) for line, P in lips]
    res = dict(name=name, lam=lam, swage_w=float(swage_w), dev_p50=float(np.median(dd)), dev_p99=float(np.quantile(dd, 0.99)),
               dev_max=float(dd.max()), bnd_p99=float(np.quantile(db, 0.99)), bnd_max=float(db.max()), lip_p99=lr,
               n_data=int(len(d['data_all'])))
    np.savez(_c2(out, f'c2_fit_{name}_{lam:g}.npz'), X=X, L=L, T=T, border=border, dev=dd)
    json.dump(res, open(_c2(out, f'c2_fit_{name}_{lam:g}.json'), 'w'), indent=1)
    log(out, f'c2_fit {name} lam {lam:g}: deviation p50 {res["dev_p50"]:.3f} p99 {res["dev_p99"]:.3f} max {res["dev_max"]:.3f} mm; '
             f'boundary p99 {res["bnd_p99"]:.3f} max {res["bnd_max"]:.3f}; lip p99 {[round(x, 3) for x in lr]}')
    return res



def _ray_wall(P, N, V, Fin):
    """wall: ray along -N from P to the first face of (V, Fin) whose normal opposes N (Moller-Trumbore, 96 nearby faces)"""
    from scipy.spatial import cKDTree
    cen_in = V[Fin].mean(1)
    fn_in, _ = face_normals(V, Fin)
    tree = cKDTree(cen_in)
    best = np.full(len(P), np.inf)
    for c0 in range(0, len(P), 20000):
        Pp, Nn = P[c0:c0 + 20000], N[c0:c0 + 20000]
        _, ii = tree.query(Pp - 0.6 * Nn, k=96, distance_upper_bound=4.0)
        for j in range(ii.shape[1]):
            ok = ii[:, j] < len(Fin)
            f = ii[ok, j]
            A, B_, C_ = V[Fin[f, 0]], V[Fin[f, 1]], V[Fin[f, 2]]
            dvec = -Nn[ok]
            e1, e2 = B_ - A, C_ - A
            pv = np.cross(dvec, e2)
            det = np.einsum('ij,ij->i', e1, pv)
            inv = 1 / np.where(np.abs(det) < 1e-14, np.nan, det)
            tv = Pp[ok] - A
            u = np.einsum('ij,ij->i', tv, pv) * inv
            qv = np.cross(tv, e1)
            v = np.einsum('ij,ij->i', dvec, qv) * inv
            t = np.einsum('ij,ij->i', e2, qv) * inv
            hit = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0.02) & (np.einsum('ij,ij->i', fn_in[f], Nn[ok]) < -0.3)
            w = np.full(len(Pp), np.inf)
            w[np.flatnonzero(ok)[hit]] = t[hit]
            best[c0:c0 + 20000] = np.minimum(best[c0:c0 + 20000], w)
    return best


def c2_thin(out, name):
    """RQ81 wall at each fit data point; points with wall < thin_mm get thin_weight in the fit (walls >= 0.4 or >= RQ81)
    -> work/c2_thin_{name}.npy (per data point weight)"""
    from scipy.spatial import cKDTree
    c2 = CFG['c2']
    V, F, _, _ = load_c2body(out)
    R = np.load(_c2(out, 'c2_regions.npz'))
    d = np.load(_c2(out, f'c2_cage_{name}.npz'))
    D = d['data']
    vn = vertex_normals(V, F)
    _, iv = cKDTree(V).query(D)
    w = _ray_wall(D, vn[iv], V, F[R['reg'] == 0])
    wt = np.where(w < c2.get('thin_mm', 0.45), c2.get('thin_weight', 10.0), 1.0)
    np.save(_c2(out, f'c2_thin_{name}.npy'), wt)
    np.save(_c2(out, f'c2_thinbias_{name}.npy'), np.where((wt > 1)[:, None], c2.get('thin_bias_mm', 0.03) * vn[iv], 0.0))
    log(out, f'c2_thin {name}: {int((wt > 1).sum())} of {len(D)} data points on walls < {c2.get("thin_mm", 0.45)} mm')


def _zip(A, PA, B, PB):
    """zipper triangles between two closed loops (vertex ids A over positions PA, B over PB) by the arc parameter of
    A's footpoints on B (monotone); returns triangles (ids) unoriented"""
    Bc = np.r_[PB, PB[:1]]
    sl = np.linalg.norm(np.diff(Bc, axis=0), axis=1)
    cum = np.r_[0, np.cumsum(sl)]
    Lt = cum[-1]
    si, tt, _ = _closest_poly(PA, Bc)
    sA = cum[si] + tt * sl[si]
    dA = np.diff(np.r_[sA, sA[:1]])
    dA = (dA + Lt / 2) % Lt - Lt / 2
    if np.median(dA) < 0:
        A, PA, sA = A[::-1], PA[::-1], sA[::-1]
        dA = np.diff(np.r_[sA, sA[:1]])
        dA = (dA + Lt / 2) % Lt - Lt / 2
    st = int(np.argmin(sA))
    A, sA = np.roll(A, -st), np.roll(sA, -st)
    s_ = sA[0] + np.r_[0, np.cumsum(((np.diff(sA) + Lt / 2) % Lt - Lt / 2))]
    s_ = np.maximum.accumulate(s_)
    s_ = np.minimum(s_, sA[0] + Lt - 1e-9)
    Ae = np.r_[A, A[:1]]
    sAe = np.r_[s_, sA[0] + Lt]
    Be = np.r_[B, B, B[:1]]
    sBe = np.r_[cum[:-1], cum[:-1] + Lt, 2 * Lt]
    j = int(np.searchsorted(sBe, sA[0], side='right') - 1)
    j0 = j
    i = 0
    tris = []
    nA, nB = len(A), len(B)
    while i < nA or j < j0 + nB:
        ca = sAe[i + 1] if i < nA else np.inf
        cb = sBe[j + 1] if j < j0 + nB else np.inf
        if ca <= cb:
            tris.append((Ae[i], Be[j], Ae[i + 1]))
            i += 1
        else:
            tris.append((Ae[i], Be[j], Be[j + 1]))
            j += 1
    return np.array(tris)


def c2_assemble(out, lam_b='0.01', lam_w='0.01', tag='C2'):
    """python3: candidate = kept RQ81 faces + triangulated cage limit (bonnet, left wing, mirrored right wing) + zipper
    bridges to the kept-cut loops. Checks open/non-manifold edges, orientation, steps (normal and tangential), walls,
    deviation. -> work/cand_{tag}.npz (co, tri, mat, names, lab) + work/assemble_{tag}.json"""
    from scipy.spatial import cKDTree
    c2 = CFG['c2']
    d0 = np.load(_c2(out, 'c2_body.npz'))
    V, F, mat, names = d0['co'].astype(np.float64), d0['tri'].astype(np.int64), d0['mat'], d0['names']
    R = np.load(_c2(out, 'c2_regions.npz'))
    reg = R['reg']
    cf = _curve_fns(json.load(open(_c2(out, 'c2_curves.json'))))
    fnV, _ = face_normals(V, F)
    keepF = reg == 0
    Vs, Fs, Ms, Ls = [V], [F[keepF]], [mat[keepF]], [np.zeros(keepF.sum(), np.int8)]
    nv = len(V)
    rep = dict(tag=tag, lam_bonnet=float(lam_b), lam_wing=float(lam_w), panels={})
    steps_all = {}
    sharp_new = []
    for k, name, lam, mir in ((1, 'bonnet', lam_b, False), (2, 'wing', lam_w, False), (3, 'wing', lam_w, True)):
        fz = np.load(_c2(out, f'c2_fit_{name}_{float(lam):g}.npz'))
        L, T, border = fz['L'].copy(), fz['T'].copy(), fz['border']
        if mir:
            L[:, 1] *= -1
            T = T[:, ::-1]
        # orient the limit against the removed RQ81 faces
        rf = np.flatnonzero(reg == k)
        cen = V[F[rf]].mean(1)
        tn, _ = face_normals(L, T)
        _, nf = cKDTree(cen).query(L[T].mean(1))
        if (np.einsum('ij,ij->i', tn, fnV[rf[nf]]) > 0).mean() < 0.5:
            T = T[:, ::-1]
            tn = -tn
        agree = float((np.einsum('ij,ij->i', tn, fnV[rf[nf]]) > 0).mean())
        lm = mat[rf[nf]]
        vn = vertex_normals(L, T)
        # border direction: the limit faces must hold the reversed border edges, so the strip fits both sides
        TE = set(map(tuple, np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]).tolist()))
        bfw = sum((int(border[(i + 1) % len(border)]), int(border[i])) in TE for i in range(len(border)))
        if bfw < len(border) / 2:
            border = border[::-1].copy()
        loop = R[f'loop{k}']
        A = loop
        Bg = border + nv
        Z = _zip(A, V[A], Bg, L[border])
        # orient bridges by the limit normal at their limit vertex
        Pz = np.concatenate(Vs + [L])
        zn = np.cross(Pz[Z[:, 1]] - Pz[Z[:, 0]], Pz[Z[:, 2]] - Pz[Z[:, 0]])
        bi = np.where(Z[:, 1] >= nv, Z[:, 1], np.where(Z[:, 2] >= nv, Z[:, 2], Z[:, 0])) - nv
        zflip = float((np.einsum('ij,ij->i', zn, vn[bi]) < 0).mean())
        zc = Pz[Z].mean(1)
        _, nzf = cKDTree(V[F[rf]].mean(1)).query(zc)
        # steps: kept loop vertex against the limit border polyline
        P = V[A]
        bc = np.r_[border, border[:1]]
        si, tt, dist = _closest_poly(P, L[bc])
        q = L[bc[si]] * (1 - tt[:, None]) + L[bc[si + 1]] * tt[:, None]
        nq = vn[bc[si]] * (1 - tt[:, None]) + vn[bc[si + 1]] * tt[:, None]
        nq /= np.linalg.norm(nq, axis=1)[:, None]
        dn = np.abs(np.einsum('ij,ij->i', P - q, nq))
        dt = np.linalg.norm((P - q) - np.einsum('ij,ij->i', P - q, nq)[:, None] * nq, axis=1)
        ay, x = np.abs(P[:, 1]), P[:, 0]
        if name == 'bonnet':
            groove = ((ay <= cf['ymax_g'] + 0.3) & (x < -65)) | ((x > -50) & (ay <= cf['ymax_r'] + 0.05))
        else:
            groove = (x > -32.6) & (ay >= cf['door_y'][0] - 0.05)
        steps_all[k] = dict(A=A, L=L, bc=bc, vn=vn, groove=groove, T=T)
        # sharp: limit border, the lip lines (crease 1.0) and the kept cut loop
        dc = np.load(_c2(out, f'c2_cage_{name}.npz'))
        st = np.load(_c2(out, f'c2_st_{name}.npz'))
        LG, n_, _, _ = _limit_struct(st, int(dc['NR']), int(dc['NJ']))
        sp_new = [np.c_[bc[:-1], bc[1:]] + nv, np.c_[A, np.roll(A, -1)]]
        i_ = 0
        while f'lip{i_}_line' in dc:
            ax, idx, j0, j1 = dc[f'lip{i_}_line']
            line = LG[idx * n_, j0 * n_:j1 * n_ + 1] if ax == 0 else LG[j0 * n_:j1 * n_ + 1, idx * n_]
            sp_new.append(np.c_[line[:-1], line[1:]] + nv)
            i_ += 1
        sharp_new += sp_new
        rep['panels'][str(k)] = dict(name=name, mirrored=mir, limit_verts=len(L), limit_tris=len(T), bridges=len(Z),
                                     orient_agree=agree, bridge_normal_disagree=zflip,
                                     pre_snap=dict(groove_max=float(dn[groove].max()) if groove.any() else 0,
                                                   nogroove_max=float(dn[~groove].max()), tangential_max=float(dt.max())))
        Vs.append(L)
        Fs += [T + nv, Z]
        Ms += [lm, mat[rf[nzf]]]
        Ls += [np.full(len(T), k, np.int8), np.full(len(Z), 10 + k, np.int8)]
        nv += len(L)
    # joint blend (panel side): each limit border vertex goes onto the kept cut loop (no groove: onto the loop, the joint
    # on the crease; groove: the normal offset to the groove-floor loop is taken out); the move fades linearly to zero
    # over fade_mm into the panel. The kept RQ81 mesh is not moved.
    fade = float(c2.get('joint_fade_mm', 1.0))
    Vk = V
    jb = {}
    for k, S_ in steps_all.items():
        Lk, bc, A = S_['L'], S_['bc'], S_['A']
        bv = bc[:-1]
        Pb = Lk[bv]
        Ac = np.r_[A, A[:1]]
        si, tt, _ = _closest_poly(Pb, V[Ac])
        q = V[Ac[si]] * (1 - tt[:, None]) + V[Ac[si + 1]] * tt[:, None]
        nb = S_['vn'][bv]
        # groove class of each border vertex from its nearest loop vertex
        gq = np.where(tt < 0.5, S_['groove'][si % len(A)], S_['groove'][(si + 1) % len(A)])
        # normal-only move (the step is the normal offset; the zipper strip bridges the tangential gap), so the blend
        # cannot fold the 0.3 mm ring cells
        m = np.einsum('ij,ij->i', q - Pb, nb)[:, None] * nb
        # corner pins: where the kept loop turns sharply (> corner_deg over +-3 vertices), the nearest border vertex goes
        # fully onto the loop corner, so the border chord follows the corner
        KA = V[A]
        t1 = np.roll(KA, -3, 0) - KA
        t0 = KA - np.roll(KA, 3, 0)
        ca = np.einsum('ij,ij->i', t0, t1) / (np.linalg.norm(t0, axis=1) * np.linalg.norm(t1, axis=1) + 1e-12)
        cn = np.flatnonzero(ca < np.cos(np.radians(float(c2.get('corner_deg', 50)))))
        if len(cn):
            # one pin per corner cluster: the sharpest vertex within 0.5 mm
            order = cn[np.argsort(ca[cn])]
            pins = []
            for v_ in order:
                if all(np.linalg.norm(KA[v_] - KA[p_]) > 0.5 for p_ in pins):
                    pins.append(v_)
            ib = cKDTree(Pb).query(KA[pins])[1]
            m[ib] = KA[pins] - Pb[ib]
            jb_pins = len(pins)
        else:
            jb_pins = 0
        # smooth field: Gaussian-weighted mean of the k nearest border moves (no shear where the nearest border vertex
        # switches at a corner), times the linear fade
        kn = int(c2.get('joint_blend_k', 12))
        dk, ik = cKDTree(Pb).query(Lk, k=kn)
        ok = dk[:, 0] < fade
        gw = np.exp(-(dk[ok] / max(float(c2.get('joint_blend_sigma_mm', 0.15)), 1e-6)) ** 2 / 2 + (dk[ok, :1] / 0.15) ** 2 / 2)
        mf = np.einsum('ij,ijk->ik', gw, m[ik[ok]]) / gw.sum(1)[:, None]
        w = 1 - dk[ok, 0] / fade
        Lk[ok] += w[:, None] * mf
        Lk[bv] = Pb + m
        jb[str(k)] = dict(border_move_max=float(np.linalg.norm(m, axis=1).max()),
                          border_move_p99=float(np.quantile(np.linalg.norm(m, axis=1), 0.99)), faded_limit_verts=int(ok.sum()),
                          corner_pins=jb_pins)
    rep['joint_blend'] = dict(fade_mm=fade, panels=jb)
    for k, S_ in steps_all.items():
        # folds after the blend: adjacent limit faces whose normals oppose (n1 . n2 < -0.5)
        Tk = S_['T']
        fnk, _ = face_normals(S_['L'], Tk)
        Ek = np.sort(np.concatenate([Tk[:, [0, 1]], Tk[:, [1, 2]], Tk[:, [2, 0]]]), 1)
        fk = np.tile(np.arange(len(Tk)), 3)
        o = np.lexsort(Ek.T[::-1])
        Es, fs = Ek[o], fk[o]
        same = (Es[1:] == Es[:-1]).all(1)
        dd = np.einsum('ij,ij->i', fnk[fs[:-1][same]], fnk[fs[1:][same]])
        fold = dd < -0.5
        fc_ = S_['L'][Es[:-1][same][fold]].mean(1)
        rep['panels'][str(k)]['folds'] = dict(n=int(fold.sum()), at=np.unique(np.round(fc_[:, :2]), axis=0).tolist()[:12])
        np.save(_c2(out, f'folds_{tag}_{k}.npy'), fc_)
    li = np.unique(np.concatenate([S_['A'] for S_ in steps_all.values()]))
    for k, S_ in steps_all.items():
        P = Vk[S_['A']]
        si, tt, _ = _closest_poly(P, S_['L'][S_['bc']])
        q = S_['L'][S_['bc'][si]] * (1 - tt[:, None]) + S_['L'][S_['bc'][si + 1]] * tt[:, None]
        nq = S_['vn'][S_['bc'][si]] * (1 - tt[:, None]) + S_['vn'][S_['bc'][si + 1]] * tt[:, None]
        nq /= np.linalg.norm(nq, axis=1)[:, None]
        dn = np.abs(np.einsum('ij,ij->i', P - q, nq))
        dt = np.linalg.norm((P - q) - np.einsum('ij,ij->i', P - q, nq)[:, None] * nq, axis=1)
        g = S_['groove']
        np.save(_c2(out, f'steps_{tag}_{k}.npy'), np.c_[P, dn, g, dt])
        rep['panels'][str(k)].update(
            step_groove=dict(n=int(g.sum()), p99=float(np.quantile(dn[g], 0.99)) if g.any() else 0, max=float(dn[g].max()) if g.any() else 0),
            step_nogroove=dict(n=int((~g).sum()), p99=float(np.quantile(dn[~g], 0.99)), max=float(dn[~g].max())),
            gap_tangential=dict(p99=float(np.quantile(dt, 0.99)), max=float(dt.max())))
    Vc = np.concatenate(Vs)
    Fc = np.concatenate(Fs)
    Mc = np.concatenate(Ms)
    Lc = np.concatenate(Ls)
    # drop orphan vertices (removed-region interior)
    used = np.zeros(len(Vc), bool)
    used[Fc.ravel()] = True
    remap = -np.ones(len(Vc), np.int64)
    remap[used] = np.arange(used.sum())
    Vc, Fc = Vc[used], remap[Fc]
    sh0 = np.load(_c2(out, 'rq81_sharp.npy'))
    SH = np.concatenate([sh0] + sharp_new)
    SH = remap[SH]
    SH = SH[(SH >= 0).all(1)]
    orig = np.full(len(remap), -1, np.int64)
    n_rq = len(np.load(_c2(out, 'rq81_body.npz'))['co'])
    orig[:n_rq] = np.arange(n_rq)
    orig = orig[used]
    ev, cnt, m2, f1, f2, ang = edges(Vc, Fc)
    ev0, cnt0 = edges(V, F)[:2]
    # orientation consistency: each manifold edge used once in each direction
    E = np.concatenate([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]])
    key = E[:, 0] * len(Vc) + E[:, 1]
    dup = int(len(key) - len(np.unique(key)))
    rep.update(open_edges=int((cnt == 1).sum()), open_edges_rq81=int((cnt0 == 1).sum()), nonmanifold=int((cnt > 2).sum()),
               nonmanifold_rq81=int((cnt0 > 2).sum()), orient_conflicts=dup, verts=len(Vc), tris=len(Fc))
    # walls: outer limit vertex to the nearest inner-skin point below it (RQ81 kept/inner verts), against RQ81 on the same panel
    inner_ok = np.zeros(len(V), bool)
    inner_ok[F[keepF].ravel()] = True
    wall = lambda P, N: _ray_wall(P, N, V, F[keepF])
    vn0 = vertex_normals(V, F)
    vnc = vertex_normals(Vc, Fc)
    walls = {}
    for k in (1, 2, 3):
        pv = np.unique(Fc[Lc == k].ravel())
        pv = pv[cKDTree(Vk[li]).query(Vc[pv])[0] > 0.5]                    # panel interior: joints are RQ81 shut geometry
        wc = wall(Vc[pv], vnc[pv])
        bad_w = Vc[pv][wc < 0.4]
        rv = np.unique(F[reg == k].ravel())
        top = rv
        w0 = wall(V[top], vn0[top])
        f0, fc = np.isfinite(w0), np.isfinite(wc)
        _, nn0 = cKDTree(V[top][f0]).query(Vc[pv][fc])
        w0n = w0[f0][nn0]
        wfm = (wc[fc] < 0.4) & (wc[fc] < w0n - 0.02)
        wfail = int(wfm.sum())
        np.save(_c2(out, f'wallfail_{tag}_{k}.npy'), np.c_[Vc[pv][fc][wfm], wc[fc][wfm], w0n[wfm]])
        walls[str(k)] = dict(cand_min=float(wc[fc].min()), cand_p01=float(np.quantile(wc[fc], 0.01)), cand_found=float(fc.mean()),
                             rq81_min=float(w0[f0].min()), rq81_p01=float(np.quantile(w0[f0], 0.01)),
                             fail_below_04_and_rq81=wfail)
    rep['walls'] = walls
    for k in (1, 2):
        js = json.load(open(_c2(out, f'c2_fit_{"bonnet" if k == 1 else "wing"}_{float(lam_b if k == 1 else lam_w):g}.json')))
        rep['panels'][str(k)]['deviation'] = dict(p50=js['dev_p50'], p99=js['dev_p99'], max=js['dev_max'])
    np.savez(_c2(out, f'cand_{tag}.npz'), co=Vc.astype(np.float32), tri=Fc.astype(np.int32), mat=Mc, names=names, lab=Lc,
             sharp=SH.astype(np.int32), orig=orig)
    json.dump(rep, open(_c2(out, f'assemble_{tag}.json'), 'w'), indent=1)
    log(out, f'c2_assemble {tag}: {len(Vc)} verts {len(Fc)} tris; open edges {rep["open_edges"]} (RQ81 {rep["open_edges_rq81"]}), '
             f'non-manifold {rep["nonmanifold"]} (RQ81 {rep["nonmanifold_rq81"]}), orientation conflicts {dup}')
    for k, p in rep['panels'].items():
        log(out, f'  panel {k} {p["name"]}{" (mirror)" if p["mirrored"] else ""}: orient {p["orient_agree"]:.3f}; step groove p99 '
                 f'{p["step_groove"]["p99"]:.3f} max {p["step_groove"]["max"]:.3f} (n {p["step_groove"]["n"]}); no-groove p99 '
                 f'{p["step_nogroove"]["p99"]:.3f} max {p["step_nogroove"]["max"]:.3f} (n {p["step_nogroove"]["n"]}); folds {p["folds"]["n"]} {p["folds"]["at"][:4]}; tangential gap '
                 f'max {p["gap_tangential"]["max"]:.3f}; walls cand min {walls[k]["cand_min"]:.3f} p01 {walls[k]["cand_p01"]:.3f} '
                 f'(RQ81 min {walls[k]["rq81_min"]:.3f}); wall fails {walls[k]["fail_below_04_and_rq81"]}')
    return rep



def b_sharpexp(out):
    """RQ81 body sharp edges (vertex pairs) -> work/rq81_sharp.npy"""
    import bpy
    me = bpy.context.scene.objects[CFG['source']['body']].data
    ev = np.empty(len(me.edges) * 2, np.int64)
    me.edges.foreach_get('vertices', ev)
    ev = ev.reshape(-1, 2)
    a = me.attributes.get('sharp_edge')
    sh = np.zeros(len(me.edges), bool)
    if a:
        a.data.foreach_get('value', sh)
    np.save(os.path.join(out, 'work', 'rq81_sharp.npy'), ev[sh])
    log(out, f'sharpexp: {int(sh.sum())} sharp edges of {len(sh)}')


_CAND_MAP = {}


def b_set_cand(path):
    """replace the body mesh by a candidate npz (co, tri, mat slot index, sharp vertex pairs); the object, its material
    slots and transform are kept"""
    import bpy
    d = np.load(path)
    co, tri, mat = d['co'].astype(np.float32), d['tri'].astype(np.int32), d['mat'].astype(np.int32)
    b = bpy.context.scene.objects[CFG['source']['body']]
    old = b.data
    me = bpy.data.meshes.new(old.name + '_cand')
    me.vertices.add(len(co))
    me.vertices.foreach_set('co', co.ravel())
    me.loops.add(len(tri) * 3)
    me.loops.foreach_set('vertex_index', tri.ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set('loop_start', np.arange(0, len(tri) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    for m in old.materials:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', mat)
    me.polygons.foreach_set('use_smooth', np.ones(len(tri), bool))
    ev = np.empty(len(me.edges) * 2, np.int64)
    me.edges.foreach_get('vertices', ev)
    ev = np.sort(ev.reshape(-1, 2), 1)
    sp_ = np.sort(d['sharp'].astype(np.int64), 1) if 'sharp' in d else np.zeros((0, 2), np.int64)
    n = len(co)
    sh = np.isin(ev[:, 0] * n + ev[:, 1], sp_[:, 0] * n + sp_[:, 1])
    at = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
    at.data.foreach_set('value', sh)
    me.validate(verbose=False)
    # validate() drops duplicate/degenerate faces and so renumbers polygons: keep polygon -> npz tri index for rays
    pv = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get('vertex_index', pv)
    ls = np.empty(len(me.polygons), np.int64)
    me.polygons.foreach_get('loop_total', ls)
    assert (ls == 3).all(), 'candidate polygons are not all triangles after validate'
    key = lambda T: (lambda S: (S[:, 0] * n + S[:, 1]) * n + S[:, 2])(np.sort(T, 1))
    kt = key(tri.astype(np.int64))
    order = np.argsort(kt, kind='stable')
    pos = np.searchsorted(kt[order], key(pv.reshape(-1, 3)))
    _CAND_MAP['map'] = order[np.minimum(pos, len(order) - 1)]
    assert (kt[_CAND_MAP['map']] == key(pv.reshape(-1, 3))).all()
    b.data = me
    bpy.data.meshes.remove(old)
    bpy.context.view_layer.update()
    return int(sh.sum())



def _kabsch(P, Q):
    cp, cq = P.mean(0), Q.mean(0)
    U, _, Wt = np.linalg.svd((P - cp).T @ (Q - cq))
    dd = np.sign(np.linalg.det(Wt.T @ U.T))
    R = Wt.T @ np.diag([1, 1, dd]) @ U.T
    return R, cq - R @ cp


def _signed_foot(P, V, F, sub):
    """closest point on the faces F[sub] of (V, F): signed normal distance, foot normal"""
    T = F[sub]
    f, b, d = _closest_tris(P, V, T)
    fn, _ = face_normals(V, T)
    c = np.einsum('ij,ijk->ik', b, V[T[f]])
    n = fn[f]
    return np.einsum('ij,ij->i', P - c, n), n, d


def c2_reseat(out, tag='C2'):
    """A4.1 trims follow the skin by footprint: per trim, footprint = trim vertices within foot_mm of the RQ81 skin; skin
    move there = change of the signed normal distance (RQ81 -> candidate). Rigid least-squares fit to that move; if the
    residual exceeds rigid_res_mm the 1 mm band deforms with the skin (linear blend to the rigid move over 1-1.5 mm).
    -> work/reseat_{tag}.json (+ work/trimv_{tag}_<name>.npy world vertices for band-deformed trims)"""
    from scipy.spatial import cKDTree
    c2 = CFG['c2']
    foot, res_max, band, blend = c2.get('foot_mm', 0.15), c2.get('rigid_res_mm', 0.03), 1.0, 1.5
    d0 = np.load(_c2(out, 'rq81_body.npz'))
    V0, F0 = d0['co'].astype(float), d0['tri'].astype(np.int64)
    dc = np.load(_c2(out, f'cand_{tag}.npz'))
    Vc, Fc, orig = dc['co'].astype(float), dc['tri'].astype(np.int64), dc['orig']
    mv = np.zeros(len(Vc), bool)
    mv[orig < 0] = True
    o_ = orig >= 0
    mv[o_] = np.linalg.norm(Vc[o_] - V0[orig[o_]], axis=1) > 1e-7
    lo, hi = Vc[mv].min(0) - 2.0, Vc[mv].max(0) + 2.0
    inb = lambda P: ((P > lo) & (P < hi)).all(1)
    sub0 = np.flatnonzero(inb(V0[F0].mean(1)))
    subc = np.flatnonzero(inb(Vc[Fc].mean(1)))
    T = np.load(_c2(out, 'trims.npz'))
    rs = {}
    for key in sorted(k for k in T if k.startswith('v_')):
        name = key[2:]
        P = T[key].astype(float)
        m = inb(P)
        if not m.any():
            continue
        idx = np.flatnonzero(m)
        s0, n0, dist0 = _signed_foot(P[idx], V0, F0, sub0)
        near = dist0 <= blend
        if not near.any():
            continue
        idx, s0, n0, dist0 = idx[near], s0[near], n0[near], dist0[near]
        s1, _, _ = _signed_foot(P[idx], Vc, Fc, subc)
        d = (s0 - s1)[:, None] * n0                                  # keeps each vertex's signed gap
        fp = dist0 <= foot
        if not fp.any() or np.abs(d[fp]).max() < 1e-6:
            continue
        R, t = _kabsch(P[idx[fp]], P[idx[fp]] + d[fp])
        res = np.linalg.norm(P[idx[fp]] @ R.T + t - (P[idx[fp]] + d[fp]), axis=1).max()
        ent = dict(R=R.tolist(), t=t.tolist(), footprint=int(fp.sum()), skin_move_max=float(np.linalg.norm(d[fp], axis=1).max()),
                   rigid_residual=float(res), mode='rigid')
        if res > res_max:
            Pn = P @ R.T + t
            w = np.clip((blend - dist0) / (blend - band), 0, 1)
            Q = P[idx] + d
            for _ in range(int(c2.get('reseat_iters', 4))):          # converge the signed gap on the candidate skin
                s1, n1, _ = _signed_foot(Q, Vc, Fc, subc)
                Q = Q + (s0 - s1)[:, None] * n1
            for _ in range(60):                                      # damped fix-up where the nearest sheet switches (groove corners)
                s1, n1, _ = _signed_foot(Q, Vc, Fc, subc)
                bad = ((np.sign(s1) != np.sign(s0)) & (np.abs(s0) > 1e-4)) | (np.abs(s1 - s0) > 0.04)
                if not bad.any():
                    break
                Q[bad] += 0.6 * (s0 - s1)[bad, None] * n1[bad]
            s1, _, _ = _signed_foot(Q, Vc, Fc, subc)
            bad = np.flatnonzero(((np.sign(s1) != np.sign(s0)) & (np.abs(s0) > 1e-4)) | (np.abs(s1 - s0) > 0.04))
            if len(bad):                                             # last resort: 1-D search along the RQ81 normal
                ts = np.linspace(-0.3, 0.3, 241)
                cost = np.full((len(bad), len(ts)), np.inf)
                for j, tt in enumerate(ts):
                    Qt = P[idx[bad]] + tt * n0[bad]
                    st, _, _ = _signed_foot(Qt, Vc, Fc, subc)
                    ok = (np.sign(st) == np.sign(s0[bad])) & (np.abs(st) > 1e-5)
                    cost[:, j] = np.where(ok, np.abs(st - s0[bad]), np.inf)
                jb = cost.argmin(1)
                okb = np.isfinite(cost[np.arange(len(bad)), jb])
                Q[bad[okb]] = P[idx[bad[okb]]] + ts[jb[okb], None] * n0[bad[okb]]
            Pn[idx] = w[:, None] * Q + (1 - w[:, None]) * Pn[idx]
            np.save(_c2(out, f'trimv_{tag}_{name}.npy'), Pn)
            ent.update(mode='band', band_verts=int((w > 0).sum()), path=_c2(out, f'trimv_{tag}_{name}.npy'))
        rs[name] = ent
    json.dump(rs, open(_c2(out, f'reseat_{tag}.json'), 'w'), indent=1)
    log(out, f'c2_reseat {tag}: ' + '; '.join(f'{k} {v["mode"]} move {v["skin_move_max"]:.3f} res {v["rigid_residual"]:.3f}'
                                             for k, v in rs.items()))
    return rs


def b_apply_cand(cand, reseat_path, skip=()):
    """body = candidate npz; trims moved per reseat json (rigid world delta or band-deformed world vertices)"""
    import bpy
    from mathutils import Matrix
    s = bpy.context.scene
    b_set_cand(cand)
    rs = json.load(open(reseat_path)) if reseat_path else {}
    for n, r in rs.items():
        if n in skip:
            continue
        o = s.objects[n]
        if r['mode'] == 'band':
            if o.data.users > 1:
                o.data = o.data.copy()
            Pw = np.load(r['path'])
            Mi = np.array(o.matrix_world.inverted())
            Pl = Pw @ Mi[:3, :3].T + Mi[:3, 3]
            o.data.vertices.foreach_set('co', Pl.astype(np.float32).ravel())
            o.data.update()
        else:
            D = np.eye(4)
            D[:3, :3], D[:3, 3] = np.array(r['R']), np.array(r['t'])
            o.matrix_world = Matrix(D.tolist()) @ o.matrix_world
    bpy.context.view_layer.update()
    return rs



def c2_gt(out, tag='C2'):
    """G-T (A4.1) in numpy: for every reseated trim, footprint gap change (signed normal distance, RQ81 skin + RQ81 trim
    -> candidate skin + reseated trim) and side flips of every trim vertex within 1.5 mm of the skin. The BVH face
    overlaps come from the Blender build step (work/c2_overlap_{tag}.json). -> work/gt_{tag}.json"""
    c2 = CFG['c2']
    foot = c2.get('foot_mm', 0.15)
    d0 = np.load(_c2(out, 'rq81_body.npz'))
    V0, F0 = d0['co'].astype(float), d0['tri'].astype(np.int64)
    dc = np.load(_c2(out, f'cand_{tag}.npz'))
    Vc, Fc, orig = dc['co'].astype(float), dc['tri'].astype(np.int64), dc['orig']
    rs = json.load(open(_c2(out, f'reseat_{tag}.json')))
    T = np.load(_c2(out, 'trims.npz'))
    mv = np.ones(len(Vc), bool)
    o_ = orig >= 0
    mv[o_] = np.linalg.norm(Vc[o_] - V0[orig[o_]], axis=1) > 1e-7
    lo, hi = Vc[mv].min(0) - 2.0, Vc[mv].max(0) + 2.0
    inb = lambda P: ((P > lo) & (P < hi)).all(1)
    sub0 = np.flatnonzero(inb(V0[F0].mean(1)))
    subc = np.flatnonzero(inb(Vc[Fc].mean(1)))
    res = dict(tag=tag, trims={})
    for name, r in rs.items():
        P0 = T['v_' + name].astype(float)
        P1 = np.load(r['path']) if r['mode'] == 'band' else P0 @ np.array(r['R']).T + np.array(r['t'])
        m = np.flatnonzero(inb(P0))
        s0, _, d0_ = _signed_foot(P0[m], V0, F0, sub0)
        s1, _, _ = _signed_foot(P1[m], Vc, Fc, subc)
        near = d0_ <= 1.5
        fp = d0_ <= foot
        flips = int(((np.sign(s0) != np.sign(s1)) & near & (np.abs(s0) > 1e-4)).sum())
        dg = s1[fp] - s0[fp]
        res['trims'][name] = dict(mode=r['mode'], footprint=int(fp.sum()), gap_change_max=float(np.abs(dg).max()),
                                  gap_change_min_signed=float(dg.min()), gap_change_max_signed=float(dg.max()), side_flips=flips)
    ov = _c2(out, f'c2_overlap_{tag}.json')
    ovd = json.load(open(ov)) if os.path.exists(ov) else None
    res['overlaps'] = ovd
    lim = c2.get('gt_gap_max_mm', 0.05)
    res['gap_worst'] = max(t['gap_change_max'] for t in res['trims'].values())
    res['flips'] = sum(t['side_flips'] for t in res['trims'].values())
    newx = None if ovd is None else sum(max(0, v['cand'] - v['rq81']) for v in ovd.values())
    res['new_overlaps'] = newx
    res['ok'] = bool(res['gap_worst'] <= lim and res['flips'] == 0 and newx == 0)
    json.dump(res, open(_c2(out, f'gt_{tag}.json'), 'w'), indent=1)
    log(out, f'c2_gt {tag}: gap change max {res["gap_worst"]:.4f} (limit {lim}), side flips {res["flips"]}, new overlaps {newx} -> '
             f'{"PASS" if res["ok"] else "FAIL"}')
    return res


def b_c2build(out, tag='C2', save='1'):
    """apply the candidate (body + reseated trims), count BVH overlaps of the panel faces with every reseated trim against
    RQ81 (removed faces vs the trim in place), save work/../<blend_name> -> work/c2_overlap_{tag}.json"""
    import bpy
    from mathutils.bvhtree import BVHTree
    s = bpy.context.scene
    rs = json.load(open(_c2(out, f'reseat_{tag}.json')))
    R = np.load(_c2(out, 'c2_regions.npz'))
    db = np.load(_c2(out, 'c2_body.npz'))
    dc = np.load(_c2(out, f'cand_{tag}.npz'))

    def bvh_trim(o):
        dg = bpy.context.evaluated_depsgraph_get()
        me = o.evaluated_get(dg).to_mesh()
        mw = o.matrix_world
        tv = [tuple(mw @ v.co) for v in me.vertices]
        tp = [tuple(p.vertices) for p in me.polygons]
        o.to_mesh_clear()
        return BVHTree.FromPolygons(tv, tp, epsilon=0.0)
    Fb = db['tri'][R['reg'] > 0]
    b0 = BVHTree.FromPolygons(db['co'].astype(float).tolist(), Fb.tolist(), epsilon=0.0)
    ov = {}
    for n in rs:
        ov[n] = dict(rq81=len(b0.overlap(bvh_trim(s.objects[n]))))
    b_apply_cand(_c2(out, f'cand_{tag}.npz'), _c2(out, f'reseat_{tag}.json'))
    Fc = dc['tri'][dc['lab'] > 0]
    b1 = BVHTree.FromPolygons(dc['co'].astype(float).tolist(), Fc.tolist(), epsilon=0.0)
    for n in rs:
        ov[n]['cand'] = len(b1.overlap(bvh_trim(s.objects[n])))
    json.dump(ov, open(_c2(out, f'c2_overlap_{tag}.json'), 'w'), indent=1)
    log(out, f'c2build overlaps {tag}: {ov}')
    if save == '1':
        dst = os.path.join(out, CFG['c2']['blend_name'])
        bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True, compress=False)
        log(out, f'c2build {tag}: saved {dst} sha {sha256(dst)}')


# ------------------------------------------------------------------------------------------------------- orchestrator
# ============================================================== cycle 2 gates (Amendment 4.2) and the chained entry
def c2_labels(out):
    """G-R2 panel labels on the input body by the 1b mask code path (panel_masks), without the 1b fit -> work/labels.npz"""
    V, F, MM, PAINT = load_body(out)
    trimd = np.load(os.path.join(out, 'work', 'trimdist.npz'))['dist']
    E = edges(V, F)
    mi, mdev = mirror_map(V)
    assert mdev < 1e-6, f'body is not mirror-symmetric ({mdev})'
    masks, extra = panel_masks(V, F, MM, PAINT, E, trimd, trace_swage(V, F))
    label = np.zeros(len(V), np.int8)
    codes = dict(bonnet_centre=1, bonnet_side_L=2, wing_L=4, wing_top_L=4, wing_side_L=6)
    for name, fm in masks.items():
        vids = np.unique(F[fm].ravel())
        label[vids] = codes[name]
        if name != 'bonnet_centre':
            label[mi[vids]] = codes[name] + 1
    np.savez(os.path.join(out, 'work', 'labels.npz'), label=label, vn=vertex_normals(V, F).astype(np.float32))
    log(out, 'c2_labels ' + json.dumps({PANEL_NAMES[k]: int((label == k).sum()) for k in PANEL_NAMES}))


def _cand_like(out, base, tag, co, n=None):
    d = dict(np.load(_c2(out, f'cand_{base}.npz')))
    d['co'] = np.asarray(co, np.float32)
    np.savez(_c2(out, f'cand_{tag}.npz'), **d)
    if n is not None:
        np.save(_c2(out, f'cand_{tag}_n.npy'), np.asarray(n, np.float32))


def c2_variants(out, tag='C2'):
    """candidate-topology references and controls.
    vlab_C2: G-R2 panel label of every candidate vertex (kept vertices keep theirs, new ones take the nearest RQ81 one).
    QMC (A4.2 'Q_mesh on the cage limit mesh'): every labelled candidate vertex moved along its own normal onto its
    panel's analytic quadric (fitted to the RQ81 panel exactly as quad_variant), shaded with mesh normals.
    QMC03 = QMC + 0.3 mm along its mesh normals (must pass); QMCRIP03 = QMC + the 0.03 mm C03 ripple on the bonnet centre
    and <tag>RIP12 = candidate + the 0.12 mm ripple (must fail); CTLDROOP = the candidate's edited set lowered 0.5 mm at
    the front ramping to 0 at x -40 (G-L1 and bonnet-front control)."""
    from scipy.spatial import cKDTree
    L = np.load(_c2(out, 'labels.npz'))
    lab0, vn0 = L['label'], L['vn'].astype(float)
    V0 = np.load(_c2(out, 'rq81_body.npz'))['co'].astype(float)
    d = np.load(_c2(out, f'cand_{tag}.npz'))
    Vc, Fc, orig = d['co'].astype(float), d['tri'].astype(np.int64), d['orig']
    lab = np.zeros(len(Vc), np.int8)
    o_ = orig >= 0
    lab[o_] = lab0[orig[o_]]
    # new vertices: the label of the nearest RQ81 face when all three of its vertices carry it (else 0), so lip rings
    # and groove vertices next to a labelled panel stay unlabelled as on RQ81
    F0 = np.load(_c2(out, 'rq81_body.npz'))['tri'].astype(np.int64)
    nw = np.flatnonzero(~o_)
    fl0 = lab0[F0]
    lf = np.where((fl0 == fl0[:, :1]).all(1), fl0[:, 0], 0)
    fi, _, dd = _closest_tris(Vc[nw], V0, F0)
    lab[nw] = np.where(dd <= CFG['c2'].get('vlab_dist_mm', 0.6), lf[fi], 0)
    np.savez(_c2(out, 'vlab_C2.npz'), label=lab)
    Nc = vertex_normals(Vc, Fc)
    Vq = Vc.copy()
    rep = {}
    for k in sorted(set(lab0[lab0 > 0])):
        m0 = lab0 == k
        P, N = V0[m0], vn0[m0]
        c = P.mean(0)
        nz = N.mean(0)
        nz /= np.linalg.norm(nz)
        ax = np.linalg.svd((P - c) - np.outer((P - c) @ nz, nz), full_matrices=False)[2][0]
        ay = np.cross(nz, ax)

        def basis(Q):
            a, b = (Q - c) @ ax, (Q - c) @ ay
            return np.c_[np.ones_like(a), a, b, a * a, a * b, b * b]
        cf = np.linalg.lstsq(basis(P), (P - c) @ nz, rcond=None)[0]
        m = lab == k
        Pc, Ncm = Vc[m], Nc[m]
        t = np.zeros(len(Pc))
        g = lambda tt: ((Pc + tt[:, None] * Ncm) - c) @ nz - basis(Pc + tt[:, None] * Ncm) @ cf
        for _ in range(8):
            t = t - g(t) / ((g(t + 1e-4) - g(t)) / 1e-4)
        Vq[m] = Pc + t[:, None] * Ncm
        rep[PANEL_NAMES[int(k)]] = dict(verts=int(m.sum()), move_p95=float(np.percentile(np.abs(t), 95)), move_max=float(np.abs(t).max()))
    _cand_like(out, tag, 'QMC', Vq)
    Nq = vertex_normals(Vq, Fc)
    _cand_like(out, tag, 'QMC03', Vq + CFG['gr2']['quad_offset_mm'] * Nq)
    rp = CFG['gr']['ripple']

    def ripple(Vb, amp):
        nb = vertex_normals(Vb, Fc)
        m = lab == 1
        x, y = Vb[:, 0] - Vb[m, 0].mean(), Vb[:, 1]
        dd = amp * np.cos(2 * np.pi * (rp['kx'] * x + rp['ky'] * y) / rp['wavelength_mm']) * np.exp(-(x * x + y * y) / rp['sigma2_mm2'])
        Vr = Vb.copy()
        Vr[m] += dd[m, None] * nb[m]
        return Vr
    _cand_like(out, tag, 'QMCRIP03', ripple(Vq, 0.03))
    _cand_like(out, tag, f'{tag}RIP12', ripple(Vc, 0.12))
    ed = np.unique(Fc[d['lab'] > 0].ravel())
    Vd = Vc.copy()
    Vd[ed, 2] -= CFG['gl']['ctl_droop_mm'] * np.clip((-Vd[ed, 0] - 40.0) / 30.0, 0, 1)
    _cand_like(out, tag, 'CTLDROOP', Vd)
    log(out, f'c2_variants {tag}: ' + json.dumps(rep))


def _alpha(path):
    from PIL import Image
    return np.asarray(Image.open(path))[..., 3].astype(float) / 255.0


def _bilin(a, P):
    x, y = np.clip(P[:, 0] - 0.5, 0, a.shape[1] - 1.001), np.clip(P[:, 1] - 0.5, 0, a.shape[0] - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)


def c2_front(out, tag='C2', proj_tag='C2', ref='rq81'):
    """A4.2 bonnet-front silhouette check: in the side (cam 3) and cam 2 silhouettes, every silhouette point (both
    contours) within dilate_px of a projected edited vertex whose world x is in x_range: distance to the other contour
    in mm (mm/px of that vertex), signed + where the candidate lies outside RQ81. Pass: max |d| <= max_mm and
    |mean signed| <= mean_mm on every frame -> work/front_<tag>.json"""
    from scipy.spatial import cKDTree
    fc, g = CFG['c2']['front_check'], CFG['gl1']
    res = dict(tag=tag, frames={}, ok=True)
    for f in fc['frames']:
        pa, pb_ = _c2(out, f'sil_{tag}_f{f}.png'), _c2(out, f'sil_{ref}_f{f}.png')
        A, B = _iso(pa), _iso(pb_)
        aA, aB = _alpha(pa), _alpha(pb_)
        pr = np.load(_c2(out, f'proj_{proj_tag}_f{f}.npy'))
        sel = (pr[:, 3] >= fc['x_range'][0]) & (pr[:, 3] <= fc['x_range'][1])
        tp = cKDTree(pr[sel, :2])
        dA, dB = cKDTree(B).query(A)[0], cKDTree(A).query(B)[0]
        sA = np.where(_bilin(aB, A) < 0.5, 1.0, -1.0)
        sB = np.where(_bilin(aA, B) >= 0.5, 1.0, -1.0)
        P, dd = np.vstack([A, B]), np.r_[dA * sA, dB * sB]
        q, j = tp.query(P)
        near = q <= g['dilate_px']
        mm = dd[near] * pr[sel, 2][j[near]]
        row = dict(points=int(near.sum()))
        if near.any():
            row.update(max_abs_mm=float(np.abs(mm).max()), mean_signed_mm=float(mm.mean()), p95_abs_mm=float(np.percentile(np.abs(mm), 95)))
            im = int(np.argmax(np.abs(mm)))
            row.update(max_at_px=P[near][im].tolist(), max_at_x=float(pr[sel, 3][j[near]][im]), over_max=int((np.abs(mm) > fc['max_mm']).sum()))
            row['ok'] = bool(row['max_abs_mm'] <= fc['max_mm'] and abs(row['mean_signed_mm']) <= fc['mean_mm'])
        else:
            row['ok'] = False
        res['frames'][str(f)] = row
        res['ok'] &= row['ok']
    json.dump(res, open(_c2(out, f'front_{tag}.json'), 'w'), indent=1)
    log(out, f'c2_front {tag}: ' + json.dumps(res))
    return res


def c2_scope(out, tag='C2'):
    """A4.4: no edited vertex (any vertex of a panel or zipper face) aft of the bonnet rear shut groove: x <= groove
    centre + (centre - bonnet lip), the groove's aft lip mirrored from RQ81, continued along the cut extension
    -> work/scope_<tag>.json"""
    cf = _curve_fns(json.load(open(_c2(out, 'c2_curves.json'))))
    d = np.load(_c2(out, f'cand_{tag}.npz'))
    P = d['co'][np.unique(d['tri'][d['lab'] > 0].ravel())].astype(float)
    ay = np.abs(P[:, 1])
    ac = np.minimum(ay, cf['ymax_r'])
    half = np.abs(cf['rear'](ac)[..., 0] - cf['rlip'](ac)[..., 0])
    ex = P[:, 0] - (_rear_x(cf, ay) + half)
    i = int(np.argmax(ex))
    r = dict(tag=tag, verts=int(len(P)), max_aft_mm=float(ex[i]), at=P[i].tolist(), groove_half_mm=float(np.median(half)), ok=bool(ex[i] <= 0))
    json.dump(r, open(_c2(out, f'scope_{tag}.json'), 'w'), indent=1)
    log(out, 'c2_scope ' + json.dumps(r))
    return r


def c2_blind(out, tag='C2', seed='2'):
    """A4.2 G-C / A4.3 blind set: paint crops of the changed region (pixel-difference bbox + margin) per camera, sides
    shuffled: RQ81 vs candidate at 2000 px cams 2 and 11 and at review size cams 1 and 4, the spike pb vs RQ81 at
    2000 px cams 2 and 11 (positive control), two identical null pairs. Pairs -> blind/pairN.png, question ->
    blind/QUESTION.txt, key -> blind_key_PRIVATE.json"""
    from PIL import Image
    bc = CFG['blind']
    rng = np.random.default_rng(int(seed))
    d = os.path.join(out, 'blind')
    os.makedirs(d, exist_ok=True)
    R = lambda t, f: os.path.join(out, 'render', t, f'paint_{f:02d}.png')
    specs = [('rq81_2k', f'{tag}_2k', 2, 'pair'), ('rq81_2k', f'{tag}_2k', 11, 'pair'), ('rq81', tag, 1, 'pair'),
             ('rq81', tag, 4, 'pair'), ('rq81_2k', 'pb_2k', 2, 'control_pb'), ('rq81_2k', 'pb_2k', 11, 'control_pb')]
    items = []
    for a, b, f, kind in specs:
        A = np.asarray(Image.open(R(a, f)).convert('RGB')).astype(int)
        B_ = np.asarray(Image.open(R(b, f)).convert('RGB')).astype(int)
        diff = np.abs(A - B_).max(2) > bc['diff_thresh']
        if not diff.any():
            items.append(dict(a=a, b=b, cam=f, kind=kind, changed_px=0))
            continue
        ys, xs = np.nonzero(diff)
        m = bc['margin_px']
        box = [max(xs.min() - m, 0), max(ys.min() - m, 0), min(xs.max() + m + 1, A.shape[1]), min(ys.max() + m + 1, A.shape[0])]
        items.append(dict(a=a, b=b, cam=f, kind=kind, changed_px=int(diff.sum()), box=[int(v) for v in box]))
    pairs = [it for it in items if 'box' in it]
    for k in range(2):
        it = dict(pairs[k])
        it['kind'] = 'null'
        pairs.append(it)
    key = {}
    for n, i in enumerate(rng.permutation(len(pairs)), 1):
        it = pairs[i]
        imA = Image.open(R(it['a'], it['cam'])).convert('RGB').crop(it['box'])
        imB = Image.open(R(it['b'], it['cam'])).convert('RGB').crop(it['box'])
        if it['kind'] == 'null':
            L_, R_, ln, rn = imA, imA, it['a'], it['a']
        elif rng.random() < 0.5:
            L_, R_, ln, rn = imA, imB, it['a'], it['b']
        else:
            L_, R_, ln, rn = imB, imA, it['b'], it['a']
        w, h = L_.size
        sc = max(1, int(np.ceil(bc['min_width_px'] / w)))
        L_, R_ = L_.resize((w * sc, h * sc), Image.NEAREST), R_.resize((w * sc, h * sc), Image.NEAREST)
        im = Image.new('RGB', (2 * w * sc + bc['gap_px'], h * sc), (255, 255, 255))
        im.paste(L_, (0, 0))
        im.paste(R_, (w * sc + bc['gap_px'], 0))
        im.save(os.path.join(d, f'pair{n}.png'))
        key[f'pair{n}'] = dict(cam=it['cam'], left=ln, right=rn, kind=it['kind'], box=it['box'], changed_px=it['changed_px'], scale=sc)
    open(os.path.join(d, 'QUESTION.txt'), 'w').write(
        'Each image shows the same part of a car body twice, left and right, rendered from the same camera.\n'
        'For every pair answer: are the character lines - the two swage lines on the bonnet, the bonnet shut line, the\n'
        'bonnet-to-wing seam and the front-door shut line - continuous and equally distinct on both sides?\n'
        'Answer per pair: LEFT weaker / RIGHT weaker / SAME, with one sentence naming the line and the place.\n')
    json.dump(dict(pairs=key, cameras=items, seed=int(seed)), open(os.path.join(out, 'blind_key_PRIVATE.json'), 'w'), indent=1)
    log(out, 'c2_blind ' + json.dumps([(it['a'], it['b'], it['cam'], it.get('changed_px'), it.get('box')) for it in items]))


def gates2(out, tag='C2'):
    """cycle-2 fail-closed gate runner (Amendment 4): every gate and control line must exist and hold, else exit 1;
    writes gates.json. G-C needs the blind verdict in work/gc_<tag>.json (written from the reviewers' answers)."""
    c2 = CFG['c2']
    lines = []

    def add(gate, item, expect, got, detail=''):
        lines.append(dict(gate=gate, item=item, expect=expect, got=got, ok=None if got is None else got == expect, detail=detail))

    def load(f):
        try:
            return json.load(open(_c2(out, f)))
        except Exception:
            return None
    pf = lambda b: 'pass' if b else 'fail'
    a = load(f'assemble_{tag}.json')
    add('A4.1', 'no new open edges', 'pass', None if a is None else pf(a['open_edges'] <= a['open_edges_rq81']),
        '' if a is None else '%d (RQ81 %d)' % (a['open_edges'], a['open_edges_rq81']))
    add('A4.1', 'non-manifold <= 156', 'pass', None if a is None else pf(a['nonmanifold'] <= 156), '' if a is None else str(a['nonmanifold']))
    if a is not None:
        for k, p in a['panels'].items():
            nm = p['name'] + ('' if k == '1' else (' L' if k == '2' else ' R'))
            # a mirrored panel is the mirror image of its partner's fit: same deviation from the mirrored RQ81 data
            dv = p['deviation'] if 'deviation' in p else a['panels']['2']['deviation']
            add('A4.1', f'{nm} deviation p99 <= {c2["dev_p99_mm"]}, max <= {c2["dev_max_mm"]}', 'pass',
                pf(dv['p99'] <= c2['dev_p99_mm'] and dv['max'] <= c2['dev_max_mm']),
                'p99 %.3f max %.3f%s' % (dv['p99'], dv['max'], '' if 'deviation' in p else ' (mirror of wing L)'))
            sg, sn = p['step_groove'], p['step_nogroove']
            add('A4.1', f'{nm} hidden step at the groove floor <= {c2["step_groove_max_mm"]}', 'pass',
                pf(sg['max'] <= c2['step_groove_max_mm']), 'n %d max %.3f' % (sg['n'], sg['max']))
            add('A4.1', f'{nm} joint step without groove <= {c2["step_joint_max_mm"]}', 'pass',
                pf(sn['max'] <= c2['step_joint_max_mm']), 'n %d max %.3f' % (sn['n'], sn['max']))
            w = a['walls'][k]
            add('A4.1', f'{nm} walls >= 0.4 or >= RQ81 (-0.02)', 'pass', pf(w['fail_below_04_and_rq81'] == 0),
                'fails %d, min %.3f (RQ81 min %.3f)' % (w['fail_below_04_and_rq81'], w['cand_min'], w['rq81_min']))
    sc = load(f'scope_{tag}.json')
    add('A4.4', 'nothing edited aft of the bonnet rear shut groove', 'pass', None if sc is None else pf(sc['ok']),
        '' if sc is None else 'max aft %.3f mm at %s' % (sc['max_aft_mm'], np.round(sc['at'], 2).tolist()))
    gt = load(f'gt_{tag}.json')
    if gt is not None:
        add('G-T', f'{tag} footprint gap change <= {c2.get("gt_gap_max_mm", 0.05)} mm', 'pass', pf(gt['gap_worst'] <= c2.get('gt_gap_max_mm', 0.05)),
            '; '.join('%s %s %.4f' % (n, t['mode'], t['gap_change_max']) for n, t in gt['trims'].items()))
        add('G-T', f'{tag} zero side flips', 'pass', pf(gt['flips'] == 0), str(gt['flips']))
        add('G-T', f'{tag} zero new trim/skin face crossings (BVH)', 'pass', pf(gt['new_overlaps'] == 0),
            '; '.join('%s %d' % (n, v['cand'] - v['rq81']) for n, v in (gt['overlaps'] or {}).items()))
    else:
        add('G-T', f'{tag} trims', 'pass', None)
    gr = load('gr2.json')
    fr = {} if gr is None else gr.get('frozen_before_candidate', {})
    add('G-R2 order', f'Q_mesh limits frozen before the {tag} rays', 'pass', None if gr is None else pf(fr.get(tag, False)),
        '' if gr is None else 'limits sha %s' % gr.get('limits_sha', '')[:12])
    exp = [(tag, 'pass', 'G-R2', GATE_PANELS), ('QMC', 'pass', 'G-R2 ctl', GATE_PANELS), ('QMC03', 'pass', 'G-R2 ctl', GATE_PANELS),
           ('rq81', 'fail', 'G-R2 ctl', GATE_PANELS), (f'{tag}RIP12', 'fail', 'G-R2 ctl', GATE_PANELS),
           ('QMCRIP03', 'fail', 'G-R2 ctl', ['bonnet_centre'])]
    for t, e, kind, panels in exp:
        for p in panels:
            v = None if gr is None else gr['verdict'].get(t, {}).get(p)
            rows = [] if gr is None else [r for r in gr['rows'] if r['variant'] == t and r['panel'] == p]
            det = ''
            if rows:
                w = max(rows, key=lambda r: r['p95'] - r['limit_p95'])
                wt = max(rows, key=lambda r: r['tile_p90'] - r['limit_tile'])
                det = 'worst p95 %.2f/%.2f (f%d %s) tile %.2f/%.2f (f%d %s)' % (
                    w['p95'], w['limit_p95'], w['frame'], w['normals'], wt['tile_p90'], wt['limit_tile'], wt['frame'], wt['normals'])
            add(kind, f'{t} {p}', e, None if v is None else pf(v), det)
    for t, e, kind in ((tag, 'pass', 'G-L1'), ('rq81', 'pass', 'G-L1 ctl'), ('CTLDROOP', 'fail', 'G-L1 ctl'),
                       ('CTLSHIFT', 'fail', 'G-L1 ctl'), ('CTLTYRE', 'fail', 'G-L1 ctl')):
        g = load(f'gl1_{t}.json')
        add(kind, f'{t} cams 1/2/3/11 at 1500 px' + (' (self)' if t == 'rq81' else ''), e, None if g is None else pf(g['ok']),
            '' if g is None else '; '.join('f%s out p99 %.2f max %.2f px in %.3f mm' % (f, r['out_p99_px'], r['out_max_px'], r['in_max_mm'])
                                           for f, r in g['frames'].items()))
    for t, e, kind in ((tag, 'pass', 'G-L1 front'), ('rq81', 'pass', 'G-L1 front ctl'), ('CTLDROOP', 'fail', 'G-L1 front ctl')):
        g = load(f'front_{t}.json')
        add(kind, f'{t} bonnet front x -76..-60, cams 3 and 2: max|d| <= 0.15, |mean| <= 0.05', e, None if g is None else pf(g['ok']),
            '' if g is None else '; '.join('f%s max %.3f mean %+.3f mm (%d pts)' % (f, r.get('max_abs_mm', -1), r.get('mean_signed_mm', 0), r['points'])
                                           for f, r in g['frames'].items()))
    g = load(f'gl2_{tag}.json')
    add('G-L2 (report)', f'{tag} photo-side vs RQ81', 'reported', None if g is None else 'reported',
        '' if g is None else '; '.join('%s worse %.3f mm (%s)' % (v, r['worse_max_mm'], pf(r['ok'])) for v, r in g['photos'].items()))
    gc = load(f'gc_{tag}.json')
    add('G-C', f'{tag} lines not judged weaker by any valid reviewer in >= 2 of 4', 'pass', None if gc is None else pf(gc['ok']),
        'blind set in blind/, key blind_key_PRIVATE.json' if gc is None else gc.get('detail', ''))
    add('G-C ctl', 'spike pb flagged (swages lost) by every valid reviewer', 'pass', None if gc is None else pf(gc.get('pb_flagged', False)), '')
    for L_ in lines:
        print('%-4s %-15s %-70s expect %-8s got %-8s %s' % (
            'ok' if L_['ok'] else ('MISS' if L_['ok'] is None else 'FAIL'), L_['gate'], L_['item'][:70], L_['expect'], L_['got'], L_['detail']))
    bad = [L_ for L_ in lines if not L_['ok']]
    json.dump(dict(lines=lines, ok=not bad, n_bad=len(bad)), open(os.path.join(out, 'gates.json'), 'w'), indent=1)
    print('GATES', 'PASS' if not bad else f'FAIL ({len(bad)} of {len(lines)} lines)')
    if bad:
        sys.exit(1)


def panels2(out, blend='', photo_dir='', lam_b='', lam_w=''):
    """Amendment 4 step on ANY input .blend (RQ81, or the output of another packet): export, trace, split, regions,
    cages, stencils, per-panel cage fits, assembly, trim reseat, build -> OUT/<c2.blend_name>. Nothing aft of the bonnet
    rear shut groove is touched, so packets chain by disjoint union (RQ81 -> panels -> windscreen)."""
    here = os.path.abspath(__file__)
    blend = os.path.abspath(blend or os.path.join(os.path.dirname(os.path.dirname(here)), 'Exterior-study.blend'))
    os.makedirs(_c2(out, ''), exist_ok=True)
    c2 = CFG['c2']
    lam_b, lam_w = lam_b or str(c2['lams'][0]), lam_w or str(c2['lams'][0])

    def B(*a):
        subprocess.run([BLENDER, '-b', blend, '--python-exit-code', '1', '-P', here, '--', a[0], out, *a[1:]], check=True,
                       stdout=subprocess.DEVNULL)
    log(out, f'panels2 input {blend} sha {sha256(blend)}')
    B('export')
    B('sharpexp')
    c2_trace(out)
    c2_split(out)
    c2_regions(out)
    c2_cage(out)
    for nm in ('bonnet', 'wing'):
        B('c2stencil', nm, str(c2['swage_crease']))
        c2_thin(out, nm)
    c2_fit(out, 'bonnet', lam_b, str(c2['swage_crease']))
    c2_fit(out, 'wing', lam_w, str(c2['swage_crease']))
    c2_assemble(out, lam_b, lam_w, 'C2')
    c2_reseat(out, 'C2')
    B('c2build', 'C2', '1')
    c2_gt(out, 'C2')
    return B


def run_all2(out, blend='', photo_dir='', lam_b='', lam_w=''):
    """full cycle-2 pipeline into OUT (fresh folder): panels2 on BLEND, then every A4.2 gate with its controls, renders,
    blind set, sheets and the fail-closed runner (gates2)"""
    import shutil
    B = panels2(out, blend, photo_dir, lam_b, lam_w)
    W = lambda f: _c2(out, f)
    t = 'C2'
    g = CFG['gs']
    shutil.copy(g['ctl_pb_src'], W('V_pb.npy'))
    assert sha256(W('V_pb.npy')) == g['ctl_pb_sha256'], 'pb control input changed'
    rsj = W(f'reseat_{t}.json')
    c2_labels(out)
    c2_variants(out, t)
    c2_scope(out, t)
    # A2.2 frozen limits: references and controls cast and frozen before any candidate ray file exists
    B('rays2', 'rq81=scene')
    for x in ('QMC', 'QMC03', 'QMCRIP03'):
        B('rays2', f'{x}={W(f"cand_{x}.npz")}')
    gr2_freeze(out, 'QMC', f'{t},{t}RIP12')
    for x in (t, f'{t}RIP12'):
        B('rays2', f'{x}={W(f"cand_{x}.npz")}')
    gr2_gate2(out, f'{t},rq81,QMC,QMC03,QMCRIP03,{t}RIP12', f'{t},{t}RIP12')
    # A2.3 G-L1 + bonnet front, G-L2
    B('sil', 'rq81')
    B('sil', t, W(f'cand_{t}.npz'), rsj, '', '1')
    B('sil', 'CTLDROOP', W('cand_CTLDROOP.npz'), rsj)
    B('sil', 'CTLTYRE', W(f'cand_{t}.npz'), rsj, CFG['gl']['ctl_tyre'])
    for f in CFG['gl1']['frames']:
        shutil.copy(W(f'sil_{t}_f{f}.png'), W(f'sil_CTLSHIFT_f{f}.png'))
    for x, sh in (('rq81', 0), (t, 0), ('CTLDROOP', 0), ('CTLTYRE', 0), ('CTLSHIFT', CFG['gl']['ctl_shift_px'])):
        gl1_eval(out, x, t, sh)
    for x in ('rq81', t, 'CTLDROOP'):
        c2_front(out, x, t)
    B('mask', 'rq81')
    B('mask', t, W(f'cand_{t}.npz'), rsj)
    gl2_eval(out, t)
    # renders (review size, then 2000 px for G-C) and the blind set
    B('render', 'rq81')
    B('render', t, W(f'cand_{t}.npz'), rsj)
    B('render', 'rq81_2k', '', '', '2000', '2,11', 'paint')
    B('render', f'{t}_2k', W(f'cand_{t}.npz'), rsj, '2000', '2,11', 'paint')
    B('render', 'pb_2k', W('V_pb.npy'), '', '2000', '2,11', 'paint')
    c2_blind(out, t)
    sheets(out, photo_dir, t, '2')
    gates2(out, t)


def run_all(out, blend='', photo_dir=''):
    """full cycle-1 pipeline into OUT (fresh folder): every Blender step as a subprocess on the read-only BLEND,
    the maths in this python3; ends with the fail-closed gate runner (its exit code is returned)"""
    here = os.path.abspath(__file__)
    blend = blend or os.path.join(os.path.dirname(os.path.dirname(here)), 'Exterior-study.blend')
    W = lambda f: os.path.join(out, 'work', f)

    def B(*a):
        subprocess.run([CFG['blender'], '-b', blend, '--python-exit-code', '1', '-P', here, '--', a[0], out, *a[1:]], check=True,
                       stdout=subprocess.DEVNULL)
    B('export')
    B('thick')
    fit(out, 'D')
    reseat(out, 'D')
    ctl_repeater(out)
    quad_variant(out)
    ripple_variant(out, 'D')
    B('rays2', 'rq81=scene', *[f'{t}={W(f"V_var{t}.npy")}' for t in ('D', 'Q', 'Q03', 'RIP12', 'RIP03')])
    gr2_gate(out, 'D,rq81,Q,Q03,RIP12,RIP03')
    gs(out, 'D')
    gs(out, 'rq81', W('rq81_body.npz'))
    gs(out, 'pb', CFG['gs']['ctl_pb_path'])
    B('gt', 'D', W('V_varD.npy'), W('reseat_D.json'))
    B('gt', 'ctlrep', W('V_varCTLREP.npy'), W('reseat_CTLREP.json'), 'repeater')
    B('build', 'D')
    B('render', 'rq81')
    B('render', 'D', W('V_varD.npy'), W('reseat_D.json'))
    ctl_droop(out)
    B('mask', 'rq81')
    B('mask', 'D', W('V_varD.npy'), W('reseat_D.json'))
    B('mask', 'CTLTYRE', W('V_varD.npy'), W('reseat_D.json'), CFG['gl']['ctl_tyre'])
    B('mask', 'CTLDROOP', W('V_varCTLDROOP.npy'))
    B('anchors', 'D', W('V_varD.npy'), W('reseat_D.json'))
    gl_eval(out, 'D')
    gl_eval(out, 'rq81', 'rq81', 0, 'D')
    gl_eval(out, 'CTLSHIFT', 'D', CFG['gl']['ctl_shift_px'], 'D')
    gl_eval(out, 'CTLTYRE', 'CTLTYRE', 0, 'D')
    gl_eval(out, 'CTLDROOP', 'CTLDROOP', 0, 'D')
    sheets(out, photo_dir)
    gates(out)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    step, out = argv[0], os.path.abspath(argv[1])
    os.makedirs(os.path.join(out, 'work'), exist_ok=True)
    fn = {'export': 'b_export', 'rays': 'b_rays', 'build': 'b_build', 'gt': 'b_gt', 'render': 'b_render', 'thick': 'b_thick', 'rays2': 'b_rays2', 'mask': 'b_mask', 'anchors': 'b_anchors', 'sil': 'b_sil', 'all': 'run_all', 'all1b': 'run_all1b', 'c2stencil': 'b_c2stencil', 'sharpexp': 'b_sharpexp', 'c2build': 'b_c2build', 'all2': 'run_all2'}.get(step, step)
    globals()[fn](out, *argv[2:])


if __name__ == '__main__':
    main()
