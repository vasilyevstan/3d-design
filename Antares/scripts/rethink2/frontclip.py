"""P3 front-clip packet (r20 Amendment 6): one continuous master surface over the bonnet, wing tops and lamp corners,
swages as fitted curvature bands, shut grooves and lips re-cut along smoothed curves.

Deterministic: reads any input .blend (RQ81 or a previous packet), moves body vertices only inside the front-clip
region and fade (topology unchanged, so everything outside is hash-identical), writes a new .blend.
Parameters: agents/ref/panels.json["fc"].

    python3 Antares/scripts/frontclip.py all OUT [BLEND]     # export, fit, recut, build, gates, renders
    python3 Antares/scripts/frontclip.py gates OUT           # fail-closed gate runner (exit 1 on any FAIL/missing)
"""
import os, sys, json, time, subprocess

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import panels as P  # noqa: E402

CFG = P.CFG
FC = CFG.get('fc', {})


def W(out, *a):
    return os.path.join(out, 'work', *a)


def log(out, msg):
    P.log(out, msg)


def progress(out, msg):
    with open(os.path.join(out, 'PROGRESS.md'), 'a') as f:
        f.write(time.strftime('%H:%M ') + msg + '\n')
    log(out, 'PROGRESS ' + msg)


# --------------------------------------------------------------------------------------------- smooth curves
def smooth_curve(C, tol, key=0, deg_max=12):
    """least-squares polynomial in one coordinate (key) for the other two, lowest degree within tol (mm)"""
    C = np.asarray(C, float)
    t = C[:, key]
    oth = [i for i in range(3) if i != key]
    t0, t1 = t.min(), t.max()
    u = (t - t0) / (t1 - t0) * 2 - 1
    for deg in range(1, deg_max + 1):
        cf = [np.polynomial.chebyshev.chebfit(u, C[:, i], deg) for i in oth]
        R = np.stack([np.polynomial.chebyshev.chebval(u, c) for c in cf], 1)
        res = np.linalg.norm(R - C[:, oth], axis=1)
        if res.max() <= tol:
            break
    return dict(key=key, oth=oth, t0=float(t0), t1=float(t1), cf=[c.tolist() for c in cf], deg=deg,
                resid_max=float(res.max()))


def eval_curve(sc, t, der=0):
    u = (np.asarray(t, float) - sc['t0']) / (sc['t1'] - sc['t0']) * 2 - 1
    out = np.zeros((len(u), 3))
    out[:, sc['key']] = t if der == 0 else (1.0 if der == 1 else 0.0)
    for i, c in zip(sc['oth'], sc['cf']):
        c = np.array(c)
        if der:
            c = np.polynomial.chebyshev.chebder(c, der) * (2 / (sc['t1'] - sc['t0'])) ** der
        out[:, i] = np.polynomial.chebyshev.chebval(u, c)
    return out


# --------------------------------------------------------------------------------------------- B-spline basis
def bspl(u):
    """uniform cubic B-spline basis values for local parameter u in [0,1): 4 weights"""
    u2, u3 = u * u, u * u * u
    return np.stack([(1 - u) ** 3 / 6, (3 * u3 - 6 * u2 + 4) / 6, (-3 * u3 + 3 * u2 + 3 * u + 1) / 6, u3 / 6], 1)


def bspl_d(u, k):
    if k == 1:
        return np.stack([-(1 - u) ** 2 / 2, (3 * u * u - 4 * u) / 2, (-3 * u * u + 2 * u + 1) / 2, u * u / 2], 1)
    return np.stack([1 - u, 3 * u - 2, -3 * u + 1, u], 1)


class Grid2:
    """tensor uniform bicubic B-spline height field z(x, y) on knots h"""

    def __init__(self, x0, x1, y0, y1, h):
        self.x0, self.y0, self.h = x0, y0, h
        self.nx = int(np.ceil((x1 - x0) / h)) + 3
        self.ny = int(np.ceil((y1 - y0) / h)) + 3

    def basis(self, x, y, dx=0, dy=0):
        import scipy.sparse as sp
        gx, gy = (x - self.x0) / self.h, (y - self.y0) / self.h
        ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int)
        ux, uy = gx - ix, gy - iy
        bx = bspl(ux) if dx == 0 else bspl_d(ux, dx) / self.h ** dx
        by = bspl(uy) if dy == 0 else bspl_d(uy, dy) / self.h ** dy
        rows, cols, vals = [], [], []
        n = len(x)
        for a in range(4):
            for b in range(4):
                rows.append(np.arange(n))
                cols.append((ix + a) * self.ny + (iy + b))
                vals.append(bx[:, a] * by[:, b])
        return sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                             shape=(n, self.nx * self.ny))

    def penalty(self):
        import scipy.sparse as sp
        def d2(n):
            return sp.diags([np.ones(n - 2), -2 * np.ones(n - 2), np.ones(n - 2)], [0, 1, 2], shape=(n - 2, n))
        Ix, Iy = sp.identity(self.nx), sp.identity(self.ny)
        return sp.vstack([sp.kron(d2(self.nx), Iy), sp.kron(Ix, d2(self.ny))]).tocsr()


class Grid1:
    def __init__(self, t0, t1, h):
        self.t0, self.h = t0, h
        self.n = int(np.ceil((t1 - t0) / h)) + 3

    def basis(self, t):
        import scipy.sparse as sp
        g = (np.clip(t, self.t0, self.t0 + (self.n - 3) * self.h - 1e-9) - self.t0) / self.h
        i = np.floor(g).astype(int)
        b = bspl(g - i)
        rows = np.repeat(np.arange(len(t)), 4)
        cols = (i[:, None] + np.arange(4)[None]).ravel()
        return sp.csr_matrix((b.ravel(), (rows, cols)), shape=(len(t), self.n))


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------------------------- inputs
def load(out):
    d = np.load(W(out, 'rq81_body.npz'))
    names = list(d['names'])
    mm = np.unique(names, return_inverse=True)[1][d['mat']]
    paint = list(np.unique(names)).index(CFG['source']['paint_material'])
    V, F = d['co'].astype(np.float64), d['tri'].astype(np.int64)
    pv = np.zeros(len(V), bool)
    pv[F[mm == paint].ravel()] = True
    npv = np.zeros(len(V), bool)
    npv[F[mm != paint].ravel()] = True
    return V, F, mm, paint, pv & ~npv, npv


def curves(out):
    return json.load(open(W(out, 'c2_curves.json')))


def frozen_dist(out, V, npv):
    """distance of every body vertex to the nearest frozen trim vertex or non-paint body vertex"""
    from scipy.spatial import cKDTree
    T = np.load(W(out, 'trims.npz'))
    pts = [V[npv]]
    for n in FC['frozen_trims']:
        if 'v_' + n in T:
            pts.append(T['v_' + n].astype(float))
    pts = np.concatenate(pts)
    R = FC['region']
    pts = pts[(pts[:, 0] > R['x_min'] - 5) & (pts[:, 0] < R['x_max'] + 5) & (pts[:, 2] > R['z_min'] - 5)]
    return cKDTree(pts)


def region_and_fade(out, V, F, okv, npv, vn):
    """region vertices (moved set candidates) and their fade weight (1 = master, 0 = input geometry)"""
    from scipy.spatial import cKDTree
    R, fd = FC['region'], FC['fade']
    cur = curves(out)
    reg = okv & (V[:, 0] > R['x_min']) & (V[:, 0] < R['x_max']) & (np.abs(V[:, 1]) < R['y_abs_max']) & (V[:, 2] > R['z_min'])
    i = np.flatnonzero(reg)
    kd = frozen_dist(out, V, npv)
    dfz = kd.query(V[i])[0]
    f_trim = smoothstep((dfz - fd['trim_clear_mm']) / fd['trim_mm'])
    f_nz = smoothstep((vn[i, 2] - fd['nz_lo']) / fd['nz_mm'])
    wc = np.array(cur['wing_crease'])[:, :3]
    wc = np.r_[wc, wc * [1, -1, 1]]
    wl = wc[wc[:, 1] < 0]
    o = np.argsort(wl[:, 0])
    yc = np.interp(V[i, 0], wl[o, 0], -wl[o, 1])
    out_side = np.abs(V[i, 1]) > yc
    dcr = cKDTree(wc).query(V[i])[0]
    f_side = np.where(out_side, 1 - smoothstep(dcr / fd['side_mm']), 1.0)
    f_rear = smoothstep((R['x_max'] - V[i, 0]) / fd['rear_mm'])
    # lip band: the lamp / grille lips through the corners stay the input's (plan distance to the smoothed lip curve)
    _, Cl, _, _ = lip_curve(out)
    dl = cKDTree(np.r_[Cl, Cl * [1, -1]]).query(V[i, :2])[0]
    f_lip = smoothstep((dl - fd['lip_keep_mm']) / fd['lip_mm'])
    w = f_trim * f_nz * f_side * f_rear * f_lip
    return i, w, dict(f_trim=f_trim, f_nz=f_nz, f_side=f_side, f_rear=f_rear, f_lip=f_lip, dfz=dfz)


# --------------------------------------------------------------------------------------------- master fit
def swage_d(sw, x, y):
    """signed distance (mm, + inboard) from the frozen swage centre-line, in plan"""
    ys = P.swage_y(sw, x)
    dy = (P.swage_y(sw, x + 0.05) - P.swage_y(sw, x - 0.05)) / 0.1
    return (ys - np.abs(y)) / np.sqrt(1 + dy * dy)


def master_design(G, g1, x, y, dsw, w):
    import scipy.sparse as sp
    sb = FC['swage_band']
    s = 0.5 * np.tanh(dsw / w) * smoothstep((x - sb['win_x0']) / sb['win_mm'])
    Bs = g1.basis(x).multiply(s[:, None]).tocsr()
    return sp.hstack([G.basis(x, y), Bs]).tocsr()


def fc_fit(out):
    """master = bicubic B-spline height field (3 mm knots, the level-3 limit of a 3 mm cage on a regular grid) plus a
    swage curvature band A(x) * tanh(d / w) / 2 on the frozen swage line, fitted jointly to the input skin"""
    import scipy.sparse as sp
    import scipy.sparse.linalg as sl
    t0 = time.time()
    V, F, mm, paint, okv, npv = load(out)
    vn = P.vertex_normals(V, F)
    cur = curves(out)
    sw = cur['swage']
    ri, w, parts = region_and_fade(out, V, F, okv, npv, vn)
    M, SB = FC['master'], FC['swage_band']
    di = np.flatnonzero(okv & (V[:, 0] > M['box'][0]) & (V[:, 0] < M['box'][1]) & (V[:, 2] > FC['region']['z_min'])
                        & (vn[:, 2] > M['data_nz_min']))
    kd = frozen_dist(out, V, npv)
    di = di[kd.query(V[di])[0] > M['data_trim_clear_mm']]
    x, y, z = V[di, 0], V[di, 1], V[di, 2]
    G = Grid2(*M['box'], M['knot_mm'])
    g1 = Grid1(SB['x_from'], SB['x_to'], SB['knot_mm'])
    dsw = swage_d(sw, x, y)
    near_sw = np.abs(dsw) < 2.0
    Rg = G.penalty()
    d1 = sp.diags([np.ones(g1.n - 2), -2 * np.ones(g1.n - 2), np.ones(g1.n - 2)], [0, 1, 2], shape=(g1.n - 2, g1.n))
    Rp = sp.block_diag([np.sqrt(M['lambda']) * Rg, np.sqrt(SB['lambda_A']) * d1]).tocsr()
    best = None
    for wd in SB['widths_mm']:
        A = master_design(G, g1, x, y, dsw, wd)
        Mx = (A.T @ A + Rp.T @ Rp + 1e-9 * sp.identity(A.shape[1])).tocsc()
        c = sl.spsolve(Mx, A.T @ z)
        r = A @ c - z
        rs = float(np.sqrt((r[near_sw] ** 2).mean()))
        log(out, f'fc_fit w {wd}: rms {np.sqrt((r ** 2).mean()):.4f} swage-band rms {rs:.4f} p99 {np.percentile(np.abs(r), 99):.4f}')
        if best is None or rs < best[0]:
            best = (rs, wd, c)
    rs, wd, c = best
    xr, yr = V[ri, 0], V[ri, 1]
    zf = master_design(G, g1, xr, yr, swage_d(sw, xr, yr), wd) @ c
    # outer skin only: vertices under or inside the skin (lamp recess floors, inner faces) keep the input position
    fd = FC['fade']
    f_skin = 1 - smoothstep((np.abs(zf - V[ri, 2]) - fd['skin_res_lo_mm']) / fd['skin_res_mm'])
    w = w * f_skin
    parts['f_skin'] = f_skin
    Vf = V.copy()
    Vf[ri, 2] = V[ri, 2] + w * (zf - V[ri, 2])
    np.save(W(out, 'V_fit.npy'), Vf.astype(np.float32))
    np.savez(W(out, 'fit.npz'), ri=ri, w=w, zf=zf, c=c, wd=wd, di=di, **parts)
    mv = np.abs(Vf[ri, 2] - V[ri, 2])
    log(out, f'fc_fit: swage w {wd} mm, region {len(ri)} verts, moved {int((mv > 0).sum())}, |dz| p95 '
             f'{np.percentile(mv, 95):.4f} max {mv.max():.4f} ({time.time() - t0:.0f}s); A = '
             f'{np.round(c[-g1.n:], 3).tolist()}')
    return Vf


# --------------------------------------------------------------------------------------------- sections
def section(V, F, c, n, ss, zlo=10.0, box=8.0):
    """outer profile z(s) of the vertical section through point c (x, y) along plan direction n at offsets ss"""
    t = np.array([-n[1], n[0]])
    sel = np.all(np.abs(V[F][:, :, :2] - c[None, None]).max(-1) < box, 1)
    Fs = F[sel]
    u = np.unique(Fs.ravel())
    Vl = np.zeros((len(V), 3))
    d = V[u, :2] - c
    Vl[u, 0] = d @ t
    Vl[u, 1] = d @ n
    Vl[u, 2] = V[u, 2]
    return P.top_profile(Vl, Fs, 0.0, ss, zlo=zlo)


def swage_depth(V, F, sw, x0, side=-1, half=4.0):
    """A6: swage depth = height of the section above the +-half chord, section perpendicular to the swage line"""
    ys = P.swage_y(sw, np.array([x0]))[0]
    dy = (P.swage_y(sw, np.array([x0 + 0.05]))[0] - P.swage_y(sw, np.array([x0 - 0.05]))[0]) / 0.1
    n = np.array([-dy, 1.0]) / np.hypot(1, dy)  # +|y| direction
    if side < 0:
        n = np.array([n[0], -n[1]])
    c = np.array([x0, side * ys])
    ss = np.linspace(-half, half, 161)
    z = section(V, F, c, n, ss)
    ch = z[0] + (z[-1] - z[0]) * (ss - ss[0]) / (ss[-1] - ss[0])
    return float(np.nanmax(z - ch)), z


# --------------------------------------------------------------------------------------------- re-cut: bonnet shut
def surf_z(V, F, pts, k=24):
    """outer z of the surface (V, F) straight above/below plan points pts (x, y); nan where not covered"""
    from scipy.spatial import cKDTree
    c = V[F][:, :, :2].mean(1)
    kd = cKDTree(c)
    _, J = kd.query(pts, k=k)
    A, B, C = V[F[J, 0]], V[F[J, 1]], V[F[J, 2]]
    p = pts[:, None, :]
    v0, v1, v2 = B[..., :2] - A[..., :2], C[..., :2] - A[..., :2], p - A[..., :2]
    den = v0[..., 0] * v1[..., 1] - v1[..., 0] * v0[..., 1]
    den = np.where(np.abs(den) < 1e-18, 1e-18, den)
    b1 = (v2[..., 0] * v1[..., 1] - v1[..., 0] * v2[..., 1]) / den
    b2 = (v0[..., 0] * v2[..., 1] - v2[..., 0] * v0[..., 1]) / den
    b0 = 1 - b1 - b2
    inside = (b0 >= -1e-7) & (b1 >= -1e-7) & (b2 >= -1e-7)
    z = b0 * A[..., 2] + b1 * B[..., 2] + b2 * C[..., 2]
    z = np.where(inside, z, -np.inf).max(1)
    return np.where(np.isfinite(z), z, np.nan)


def seam_tris(V, F, vn):
    fn = vn[F].mean(1)
    c = V[F].mean(1)
    m = (fn[:, 2] > 0.2) & (c[:, 0] > -71) & (c[:, 0] < -30) & (np.abs(np.abs(c[:, 1]) - 24) < 2.0) & (c[:, 2] > 18)
    return F[m]


def fc_recut(out, Vpath=None, mode='recut', tag='recut'):
    """shut_bonnet re-cut: the strip is re-swept along its smoothed centre-line at the median width and at the median
    height over the new master surface; unchanged aft of the region (same rear fade as the body)"""
    from scipy.interpolate import UnivariateSpline
    V0, F, mm, paint, okv, npv = load(out)
    Vn = np.load(Vpath or W(out, 'V_fit.npy')).astype(float)
    vn = P.vertex_normals(V0, F)
    Ft = seam_tris(V0, F, vn)
    T = np.load(W(out, 'trims.npz'))
    tv = T['v_shut_bonnet'].astype(float)
    sc = FC['seam']
    new = tv.copy()
    rep = {}
    for side in (-1, 1):
        k = np.flatnonzero(np.sign(tv[:, 1]) == side)
        p = tv[k]
        z0 = surf_z(V0, Ft, p[:, :2])
        h = p[:, 2] - z0
        xs = np.arange(p[:, 0].min(), p[:, 0].max() + 1e-9, sc['station_mm'])
        bi = np.clip(np.round((p[:, 0] - xs[0]) / sc['station_mm']).astype(int), 0, len(xs) - 1)
        cy = np.array([p[bi == j, 1].mean() if (bi == j).any() else np.nan for j in range(len(xs))])
        wd = np.array([np.ptp(p[bi == j, 1]) if (bi == j).sum() > 1 else np.nan for j in range(len(xs))])
        hb = np.array([np.nanmean(h[bi == j]) if (bi == j).any() else np.nan for j in range(len(xs))])
        ok = np.isfinite(cy) & np.isfinite(wd) & np.isfinite(hb)
        xs, cy, wd, hb = xs[ok], cy[ok], wd[ok], hb[ok]
        # end stations carry the end caps; width/height there are not section values
        core = (xs > xs.min() + 0.3) & (xs < xs.max() - 0.3)
        wmed, hmed = float(np.median(wd[core])), float(np.median(hb[core]))
        best = None
        for s_ in np.geomspace(1e-4, 10, 60):
            spl = UnivariateSpline(xs, cy, s=s_, k=3)
            r = np.abs(spl(xs) - cy).max()
            if r <= sc['smooth_resid_max_mm']:
                best = (s_, spl, r)
        s_, spl, r = best
        cyv = np.interp(p[:, 0], xs, cy)
        wv = np.interp(p[:, 0], xs, np.where(core, wd, wmed))
        hv = np.interp(p[:, 0], xs, hb)
        if mode == 'recut':
            ynew = spl(p[:, 0]) + (p[:, 1] - cyv) * (wmed / wv)
            zb = surf_z(Vn, Ft, np.c_[p[:, 0], ynew])
            # never below the vertex's own input clearance (the input strip crosses nothing)
            znew = np.maximum(zb + h - hv + hmed, zb + h)
        else:  # follow: the strip only follows the surface under it (fit-only build)
            ynew = p[:, 1]
            znew = surf_z(Vn, Ft, p[:, :2]) + h
        fr = smoothstep((FC['region']['x_max'] - p[:, 0]) / FC['fade']['rear_mm'])
        pn = p.copy()
        pn[:, 1] = p[:, 1] + fr * (ynew - p[:, 1])
        pn[:, 2] = p[:, 2] + fr * (znew - p[:, 2])
        bad = ~np.isfinite(pn).all(1)
        pn[bad] = p[bad]
        new[k] = pn
        d2 = np.diff(spl(xs), 2)
        rep['L' if side < 0 else 'R'] = dict(width_med=wmed, height_med=hmed, smooth_s=float(s_), resid_max=float(r),
                                            centre_2nd_diff_p95_before=float(np.percentile(np.abs(np.diff(cy, 2)), 95)),
                                            centre_2nd_diff_p95_after=float(np.percentile(np.abs(d2), 95)),
                                            width_range_before=[float(wd[core].min()), float(wd[core].max())],
                                            height_range_before=[float(hb[core].min()), float(hb[core].max())],
                                            unprojected=int(bad.sum()), moved_max=float(np.abs(pn - p).max()))
    np.savez(W(out, f'trims_{tag}.npz'), v_shut_bonnet=new.astype(np.float32))
    json.dump(rep, open(W(out, f'seam_{tag}.json'), 'w'), indent=1)
    log(out, 'fc_recut shut_bonnet ' + json.dumps(rep))
    return new


# --------------------------------------------------------------------------------------------- Blender side
def b_apply(Vpath='', trimpath=''):
    import bpy
    from mathutils import Matrix
    s = bpy.context.scene
    b = s.objects[CFG['source']['body']]
    if Vpath:
        V = np.load(Vpath)
        if Vpath.endswith('.npz'):  # control candidates on their own topology (C2) with their reseat json
            P.b_apply_cand(Vpath, trimpath)
            bpy.context.view_layer.update()
            return ['cand ' + os.path.basename(Vpath)]
        assert len(V) == len(b.data.vertices), 'vertex count differs from the input body'
        b.data.vertices.foreach_set('co', np.asarray(V, np.float32).ravel())
        b.data.update()
    done = []
    if trimpath:
        T = np.load(trimpath)
        for k in T.files:
            n = k[2:]
            o = s.objects[n]
            assert not o.modifiers, f'{n} has modifiers'
            v = T[k].astype(np.float64)
            assert len(v) == len(o.data.vertices)
            mi = np.array(o.matrix_world.inverted())
            loc = v @ mi[:3, :3].T + mi[:3, 3]
            o.data.vertices.foreach_set('co', loc.astype(np.float32).ravel())
            o.data.update()
            done.append(n)
    bpy.context.view_layer.update()
    return done


def b_check_input(out):
    """the input .blend's body and trims equal the exported arrays the fit used"""
    import bpy
    s = bpy.context.scene
    b = s.objects[CFG['source']['body']]
    co, tri, _ = P.b_mesh_arrays(b)
    d = np.load(W(out, 'rq81_body.npz'))
    T = np.load(W(out, 'trims.npz'))
    dv = float(np.abs(co - d['co'].astype(float)).max()) if len(co) == len(d['co']) else float('inf')
    dt = 0.0
    for n in FC['recut_trims'] + FC['frozen_trims']:
        if 'v_' + n in T.files and n in s.objects:
            v, _, _ = P.b_mesh_arrays(s.objects[n])
            dt = max(dt, float(np.abs(v - T['v_' + n].astype(float)).max()))
    return dv, dt


def b_fc_build(out, Vpath, trimpath, name):
    import bpy
    dv, dt = b_check_input(out)
    log(out, f'input check: body max|d| {dv:.2e} mm, trims max|d| {dt:.2e} mm')
    assert dv < 1e-5 and dt < 1e-5, 'input .blend differs from the exported arrays'
    done = b_apply(Vpath, trimpath)
    dst = os.path.join(out, name)
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True, compress=False)
    log(out, f'build: saved {dst} sha {P.sha256(dst)} (body + {done})')


def _closeup_border(s, cam, V0):
    """fixed bonnet / lamp close-up window (fraction of frame) from the input geometry; identical for every tag"""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    m = (V0[:, 0] > -74) & (V0[:, 0] < -52) & (np.abs(V0[:, 1]) < 27.5) & (V0[:, 2] > 14)
    Pp = V0[m][::25]
    uv = np.array([world_to_camera_view(s, cam, Vector(p))[:2] for p in Pp.tolist()])
    x0, x1 = uv[:, 0].min(), uv[:, 0].max()
    y0, y1 = uv[:, 1].min(), uv[:, 1].max()
    pad = 0.02
    return max(x0 - pad, 0), min(x1 + pad, 1), max(y0 - pad, 0), min(y1 + pad, 1)


def b_fc_render(out, tag, Vpath='', trimpath='', frames='2,11,10', modes='paint,zebra', closeup='1'):
    """paint and zebra at 2000 px (whole camera) and a 2000 px bonnet/lamp close-up -> render/<tag>/"""
    import bpy
    s = bpy.context.scene
    V0 = np.load(W(out, 'rq81_body.npz'))['co'].astype(float)
    b_apply(Vpath, trimpath)
    R = FC['renders']
    frs = [int(x) for x in frames.split(',')]
    d = os.path.join(out, 'render', tag)
    os.makedirs(d, exist_ok=True)
    W0, H0 = s.render.resolution_x, s.render.resolution_y
    sh = s.display.shading
    markers = {m.frame: m.camera for m in s.timeline_markers}
    for mode in modes.split(','):
        if mode == 'zebra':
            sh.light, sh.studio_light, sh.color_type = 'MATCAP', 'check_reflection_horizontal.exr', 'SINGLE'
            sh.single_color, sh.show_cavity, sh.show_object_outline = (0.8, 0.8, 0.8), False, False
        else:
            sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
        for f in frs:
            s.frame_set(f)
            s.camera = markers[f]
            s.render.use_border = False
            s.render.resolution_x, s.render.resolution_y = R['width'], int(round(R['width'] * H0 / W0))
            s.render.resolution_percentage = 100
            s.render.filepath = os.path.join(d, f'{mode}_{f:02d}.png')
            bpy.ops.render.render(write_still=True)
            if closeup == '1':
                x0, x1, y0, y1 = _closeup_border(s, markers[f], V0)
                k = min(R['closeup_width'] / ((x1 - x0) * W0), 6.0)
                s.render.resolution_x, s.render.resolution_y = int(round(W0 * k)), int(round(H0 * k))
                s.render.use_border, s.render.use_crop_to_border = True, True
                s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = x0, x1, y0, y1
                s.render.filepath = os.path.join(d, f'{mode}_{f:02d}_close.png')
                bpy.ops.render.render(write_still=True)
                s.render.use_border = False
    log(out, f'render {tag} -> {d}')


def b_fc_gt(out, tag, Vpath='', trimpath=''):
    """triangle-triangle overlap pairs between the region's body faces and every trim (and within the body region),
    for the input and for the candidate; topology is unchanged so the pair sets compare one to one"""
    import bpy
    from mathutils.bvhtree import BVHTree
    s = bpy.context.scene
    d = np.load(W(out, 'rq81_body.npz'))
    V0, F = d['co'].astype(float), d['tri'].astype(np.int64)
    R = FC['region']
    c = V0[F].mean(1)
    fs = np.flatnonzero((c[:, 0] > R['x_min'] - 2) & (c[:, 0] < R['x_max'] + 2) & (c[:, 2] > R['z_min'] - 2))
    names = [n for n in FC['recut_trims'] + FC['frozen_trims'] if n in s.objects]

    def trim_tree(n):
        o = s.objects[n]
        v, t, _ = P.b_mesh_arrays(o)
        return BVHTree.FromPolygons(v.tolist(), t.tolist(), epsilon=0.0)

    def pairs(Vb):
        bt = BVHTree.FromPolygons(Vb.tolist(), F[fs].tolist(), epsilon=0.0)
        res = {}
        for n in names:
            res[n] = set((int(a), int(b)) for a, b in bt.overlap(trim_tree(n)))
        res['_self'] = set((int(min(a, b)), int(max(a, b))) for a, b in bt.overlap(bt)
                           if len(set(F[fs[a]]) & set(F[fs[b]])) == 0)
        return res

    base = pairs(V0)
    b_apply(Vpath, trimpath)
    Vc = np.load(Vpath).astype(float) if Vpath else V0
    cand = pairs(Vc)
    rep = {n: dict(base=len(base[n]), cand=len(cand[n]), new=len(cand[n] - base[n])) for n in base}
    json.dump(rep, open(W(out, f'gt_{tag}.json'), 'w'), indent=1)
    log(out, f'gt {tag}: new crossings ' + json.dumps({n: r['new'] for n, r in rep.items() if r['new']}))


def _topo(F):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    _, c = np.unique(E[:, 0].astype(np.int64) * (F.max() + 1) + E[:, 1], return_counts=True)
    return int((c == 1).sum()), int((c > 2).sum())


def b_fc_verify(out, built):
    """re-open check on the saved candidate: body = V_fit, frozen trims identical to the input, topology counts"""
    import bpy
    s = bpy.context.scene
    co, tri, _ = P.b_mesh_arrays(s.objects[CFG['source']['body']])
    d = np.load(W(out, 'rq81_body.npz'))
    T = np.load(W(out, 'trims.npz'))
    Vc = np.load(W(out, 'V_fit.npy')).astype(float)
    rep = dict(blend=built, sha=P.sha256(built), body_vs_Vfit=float(np.abs(co - Vc).max()),
               tri_equal=bool(np.array_equal(tri, d['tri'])), topo_cand=_topo(tri), topo_rq81=_topo(d['tri'].astype(np.int64)))
    fz = {}
    for n in FC['frozen_trims']:
        if 'v_' + n in T.files and n in s.objects:
            v, _, _ = P.b_mesh_arrays(s.objects[n])
            fz[n] = float(np.abs(v - T['v_' + n].astype(float)).max())
    rep['frozen_maxd'] = fz
    json.dump(rep, open(W(out, 'verify.json'), 'w'), indent=1)
    log(out, 'verify ' + json.dumps({k: v for k, v in rep.items() if k != 'frozen_maxd'}) + f' frozen max {max(fz.values()):.2e} over {len(fz)}')


def blender_main(argv):
    step, out, args = argv[0], argv[1], argv[2:]
    {'build': b_fc_build, 'render': b_fc_render, 'gt': b_fc_gt, 'verify': b_fc_verify}[step](out, *args)


def run_blender(out, blend, *args):
    cmd = [P.BLENDER, '-b', blend, '--python-exit-code', '1', '-P', os.path.abspath(__file__), '--'] + list(args)
    log(out, 'RUN ' + ' '.join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    with open(os.path.join(out, 'blender.log'), 'a') as f:
        f.write(r.stdout[-20000:] + r.stderr[-5000:])
    if r.returncode:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f'blender step failed: {args}')


def main():
    if P.IN_BLENDER:
        argv = sys.argv[sys.argv.index('--') + 1:]
        return blender_main(argv)
    step, out = sys.argv[1], sys.argv[2]
    args = sys.argv[3:]
    os.makedirs(W(out), exist_ok=True)
    if step == 'fit':
        fc_fit(out)
    elif step == 'recut':
        fc_recut(out, W(out, 'V_fit.npy'), 'follow', 'fit')
        fc_recut(out, W(out, 'V_fit.npy'), 'recut', 'recut')
    elif step == 'all':
        sys.exit(fc_all(out, *args))
    elif step == 'retrace':
        retrace_swage(out)
    elif step == 'measure':
        fc_measure(out)
    elif step == 'gates':
        sys.exit(fc_gates(out))
    elif step == 'blind':
        fc_blind(out)
    elif step == 'blender':
        run_blender(out, args[0], *args[1:])
    else:
        raise SystemExit('unknown step ' + step)


# --------------------------------------------------------------------------------------------- gate instruments
def lip_curve(out):
    """bonnet front lip through the lamp corner (bonnet bead -> wing bead), plan polyline smoothed by arc length"""
    from scipy.interpolate import UnivariateSpline
    cu = curves(out)
    L = np.r_[np.array(cu['bead_bonnet']), np.array(cu['bead_wing'])][:, :2]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    tol = FC['lip']['smooth_resid_max_mm']
    best = None
    for s_ in np.geomspace(1e-3, 50, 60):
        sx, sy = UnivariateSpline(s, L[:, 0], s=s_), UnivariateSpline(s, L[:, 1], s=s_)
        r = np.hypot(sx(s) - L[:, 0], sy(s) - L[:, 1]).max()
        if r <= tol:
            best = (sx, sy, r)
    sx, sy, r = best
    st = np.arange(1.0, s[-1] - 0.5, FC['lip']['station_mm'])
    C = np.c_[sx(st), sy(st)]
    T = np.c_[sx(st, 1), sy(st, 1)]
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.c_[T[:, 1], -T[:, 0]]
    N[N[:, 0] > 0] *= -1  # outward = forward / outboard over the lamp
    return st, C, N, float(r)


def lip_measure(V, F, out, side=-1):
    st, C, N, _ = lip_curve(out)
    lp = FC['lip']
    if side > 0:
        C = C * [1, -1]
        N = N * [1, -1]
    ss = np.arange(-1.5, 2.001, 0.02)
    drop, edge = np.full(len(st), np.nan), np.full(len(st), np.nan)
    for i in range(len(st)):
        z = section(V, F, C[i], N[i], ss, zlo=12.0)
        zi = np.interp(lp['s_in'], ss, z)
        zo = np.interp(lp['s_out'], ss, z)
        drop[i] = zi - zo
        ref = np.interp(-1.0, ss, z) - lp['edge_drop_mm']
        k = np.flatnonzero((ss > -1.0) & (z < ref))
        if len(k):
            j = k[0]
            edge[i] = ss[j - 1] + (ss[j] - ss[j - 1]) * (z[j - 1] - ref) / (z[j - 1] - z[j])
    return st, drop, edge


def lip_check(meas, ref):
    """A6 gate 5 (lip): lip present at every corner station (drop >= frac x input) and its edge on a smooth line within
    the tolerance of the input's smoothed edge line"""
    lp = FC['lip']
    st, d, e = meas
    _, d0, e0 = ref
    ok0 = np.isfinite(d0) & np.isfinite(e0)
    cf = np.polyfit(st[ok0], e0[ok0], 5)
    e_s = np.polyval(cf, st)
    present = np.isfinite(d) & (d >= lp['drop_frac_min'] * d0) & np.isfinite(e)
    dev = np.abs(np.where(np.isfinite(e), e, 99) - e_s)
    ee = np.where(np.isfinite(e), e, 99)
    d2 = np.abs(np.diff(ee, 2))
    res = dict(stations=int(ok0.sum()), missing=int((~present & ok0).sum()), dev_max=float(dev[ok0].max()),
               d2_max=float(d2[ok0[1:-1]].max()), drop_ratio_min=float(np.nanmin(np.where(ok0, d / d0, np.inf))))
    res['pass'] = bool(res['missing'] == 0 and res['dev_max'] <= lp['edge_dev_max_mm'] and res['d2_max'] <= lp['edge_d2_max_mm'])
    return res


def shut_measure(out, Vb, F, tv):
    """seam strip: per 0.25 mm station from its front end to x_to: centre |y|, mean height over the body"""
    vn = P.vertex_normals(Vb, F)
    Ft = seam_tris(Vb, F, vn)
    sh = FC['shut']
    k = np.flatnonzero(tv[:, 1] < 0)
    p = tv[k]
    h = p[:, 2] - surf_z(Vb, Ft, p[:, :2])
    x0 = p[:, 0].min()
    xs = np.arange(x0 + 0.3, sh['x_to'], 0.25)
    cy = np.array([p[np.abs(p[:, 0] - x) < 0.07, 1].mean() if (np.abs(p[:, 0] - x) < 0.07).any() else np.nan for x in xs])
    hb = np.array([np.nanmean(h[np.abs(p[:, 0] - x) < 0.07]) if (np.abs(p[:, 0] - x) < 0.07).any() else np.nan for x in xs])
    return xs, cy, hb


# --------------------------------------------------------------------------------------------- input swage re-trace
def retrace_swage(out):
    """the swage centre-line of THIS input: steepest point of the outboard step in y-sections within +-2 mm of the
    previous trace, both sides averaged, polynomial as before; previous trace kept as swage_prev"""
    V, F, *_ = load(out)
    cu = curves(out)
    old = cu.get('swage_prev', cu['swage'])
    xs = np.arange(max(old['x_first'], -69.0), -41.9, 0.5)
    ss = np.arange(-2.0, 2.001, 0.05)
    Fs = _prefilter(V, F, np.array([-76, -30]), np.array([-36, 30]), 12.0)
    ys = []
    for x in xs:
        y0 = P.swage_y(old, np.array([x]))[0]
        r = []
        for side in (-1, 1):
            z = section(V, Fs, np.array([x, side * y0]), np.array([0.0, float(side)]), ss)
            sl = np.gradient(z, ss)
            r.append(y0 + ss[np.nanargmin(sl)] if np.isfinite(sl).sum() > 20 else np.nan)
        ys.append(np.nanmean(r))
    ys = np.array(ys)
    ok = np.isfinite(ys)
    cf = np.polyfit(xs[ok], ys[ok], old['deg'])
    res = float(np.abs(np.polyval(cf, xs[ok]) - ys[ok]).max())
    cu['swage_prev'] = old
    cu['swage'] = dict(stations=np.c_[xs, ys].tolist(), used=int(ok.sum()), poly=cf.tolist(), deg=old['deg'], resid_max=res,
                       x_first=float(xs[ok][0]), x_last=float(xs[ok][-1]))
    json.dump(cu, open(W(out, 'c2_curves.json'), 'w'))
    sh = np.polyval(cf, xs) - P.swage_y(old, xs)
    log(out, f'retrace_swage: {ok.sum()} stations, resid {res:.3f}, shift vs previous trace min {np.nanmin(sh):+.2f} max {np.nanmax(sh):+.2f} mm')


# --------------------------------------------------------------------------------------------- A6 gate measures
def _prefilter(V, F, lo, hi, zlo=10.0):
    c = V[F].mean(1)
    return F[(c[:, 0] > lo[0]) & (c[:, 0] < hi[0]) & (c[:, 1] > lo[1]) & (c[:, 1] < hi[1]) & (c[:, 2] > zlo)]


def lip_profiles(V, F, out, side=-1):
    """lip sections every station along the smoothed lip curve (both sides): z(s), s in [-1.5, 1] mm (outward +)"""
    st, C, N, _ = lip_curve(out)
    if side > 0:
        C, N = C * [1, -1], N * [1, -1]
    Fs = _prefilter(V, F, C.min(0) - 6, C.max(0) + 6, 11.0)
    ss = np.arange(-1.5, 1.0001, 0.05)
    return st, np.array([section(V, Fs, C[i], N[i], ss, zlo=12.0) for i in range(len(st))]), ss


def swage_series(V, F, sw, xs, side=-1):
    Fs = _prefilter(V, F, np.array([-77, -35 if side > 0 else -30]), np.array([-35, 30]), 12.0)
    return [swage_depth(V, Fs, sw, x, side)[0] for x in xs]


def fc_measure(out):
    """every A6 gate measure for the candidate, RQ81 self and the negative controls -> work/measures.npz/json"""
    t0 = time.time()
    V0, F, mm, paint, okv, npv = load(out)
    Vc = np.load(W(out, 'V_fit.npy')).astype(float)
    Vpb = np.load(W(out, 'V_pb.npy')).astype(float)
    Fpb = F if len(Vpb) == len(V0) else np.load(W(out, 'pb_base_body.npz'))['tri'].astype(np.int64)  # control on its own topology
    C2 = np.load(W(out, 'cand_C2.npz'))
    V2, F2 = C2['co'].astype(float), C2['tri'].astype(np.int64)
    sc = FC['swage_check']
    sw = curves(out)['swage']
    lp = FC['lip']
    st, C, N, _ = lip_curve(out)
    # controls built on RQ81 (gate must fail): filled lip, missing lip, 0.35 mm bump, sunk / gapped shut strip
    a, b = lp['ctl_span_mm']
    i_sp = np.flatnonzero((st >= a) & (st <= b))
    from scipy.spatial import cKDTree
    kd = cKDTree(C[i_sp])

    def lipctl(sign):
        V = V0.copy()
        for side in (-1, 1):
            q = V[:, :2] * [1, side * -1]
            d, j = kd.query(q)
            s_ = np.einsum('ij,ij->i', q - C[i_sp][j], N[i_sp][j])
            m = (d < 1.6) & (V[:, 2] > 12) & (V[:, 0] < -55) & okv
            if sign > 0:  # filled: outward band raised to the inner level
                V[m & (s_ > -0.3) & (s_ < 1.0), 2] += 0.6 * (1 - smoothstep((s_[m & (s_ > -0.3) & (s_ < 1.0)] - 0.6) / 0.4))
            else:  # missing: edge cut down
                k = m & (s_ > -0.8) & (s_ < 0.4)
                V[k, 2] -= 0.4 * smoothstep((s_[k] + 0.8) / 0.4)
        return V
    ctl = dict(lip_filled=lipctl(1), lip_missing=lipctl(-1))
    Vb = V0.copy()
    r2 = (V0[:, 0] + 62) ** 2 + (V0[:, 1] + 6) ** 2
    Vb[:, 2] += FC['gates']['dev_ctl_bump_mm'] * np.exp(-r2 / 4.0) * (V0[:, 2] > 15) * okv
    ctl['dev_bump'] = Vb
    M = {}
    # deviation (two-way) and identity outside the region
    for tag, V in (('cand', Vc), ('dev_bump', Vb), ('rq81', V0)):
        mv = np.flatnonzero(np.any(V != V0, 1))
        R = FC['region']
        outside = ~((V0[:, 0] > R['x_min']) & (V0[:, 0] < R['x_max']) & (np.abs(V0[:, 1]) < R['y_abs_max']) & (V0[:, 2] > R['z_min']))
        e = dict(moved=len(mv), moved_outside=int(outside[mv].sum()),
                 sha_outside=__import__("hashlib").sha256(V[outside].astype(np.float32).tobytes()).hexdigest()[:16])
        if len(mv):
            box = (V0[:, 0] > V0[mv, 0].min() - 3) & (V0[:, 0] < V0[mv, 0].max() + 3)
            fb = F[np.all(box[F], 1)]
            _, _, d1 = P._closest_tris(V[mv], V0, fb)
            _, _, d2 = P._closest_tris(V0[mv], V, fb)
            e.update(dev_fwd=float(d1.max()), dev_back=float(d2.max()), dz_max=float(np.abs(V[mv, 2] - V0[mv, 2]).max()))
        else:
            e.update(dev_fwd=0.0, dev_back=0.0, dz_max=0.0)
        M['dev_' + tag] = e
    log(out, 'measure dev ' + json.dumps({k: v for k, v in M.items()}))
    # swage depth at the ruled stations and continuity series (both sides)
    xs_c = np.arange(sc['cont_x'][0], sc['cont_x'][1] + 1e-6, sc['cont_step_mm'])
    for tag, V, FF in (('rq81', V0, F), ('cand', Vc, F), ('pb', Vpb, Fpb), ('C2', V2, F2)):
        for side in (-1, 1):
            M[f'swage_{tag}_{side:+d}'] = dict(x=sc['x'], d=swage_series(V, FF, sw, sc['x'], side),
                                               cont=swage_series(V, FF, sw, xs_c, side))
    log(out, 'measure swage ' + json.dumps({k: np.round(v['d'], 3).tolist() for k, v in M.items() if k.startswith('swage')}))
    # lip sections (both sides)
    L = {}
    for tag, V, FF in (('rq81', V0, F), ('cand', Vc, F), ('C2', V2, F2), ('pb', Vpb, Fpb),
                       ('lip_filled', ctl['lip_filled'], F), ('lip_missing', ctl['lip_missing'], F)):
        for side in (-1, 1):
            L[f'{tag}_{side:+d}'] = lip_profiles(V, FF, out, side)[1]
    # shut strip continuity: input strip on RQ81, re-cut strip on the candidate, controls sunk 0.1 mm / 2 mm gap
    T0 = np.load(W(out, 'trims.npz'))['v_shut_bonnet'].astype(float)
    Tc = np.load(W(out, 'trims_recut.npz'))['v_shut_bonnet'].astype(float)
    Tf = np.load(W(out, 'trims_fit.npz'))['v_shut_bonnet'].astype(float)
    sunk = T0 - [0, 0, 0.1]
    xg = T0[T0[:, 1] < 0, 0].min() + 3.0
    gap = T0.copy()
    gap[np.abs(T0[:, 0] - xg) < 1.0] = np.nan
    S = {}
    for tag, V, tv in (('rq81', V0, T0), ('cand', Vc, Tc), ('fitonly', Vc, Tf), ('C2', V2, None), ('sunk', V0, sunk), ('gap', V0, gap)):
        if tv is None:
            continue
        tv2 = tv[np.isfinite(tv[:, 0])]
        xs, cy, hb = shut_measure(out, V, F, tv2)
        S[tag] = dict(xs=xs.tolist(), cy=cy.tolist(), hb=hb.tolist())
    np.savez(W(out, 'lip_profiles.npz'), st=st, **L)
    json.dump(dict(M=M, S=S), open(W(out, 'measures.json'), 'w'), indent=1)
    log(out, f'fc_measure done ({time.time() - t0:.0f}s)')


def fc_gates(out):
    """A6 fail-closed gate runner: every line must exist and hold (controls must FAIL their check), else exit 1"""
    G, lp, sc, sh = FC['gates'], FC['lip'], FC['swage_check'], FC['shut']
    lines = []

    def add(gate, item, expect, got, detail=''):
        lines.append(dict(gate=gate, item=item, expect=expect, got=got, ok=None if got is None else got == expect, detail=detail))

    def ld(f, npz=False):
        try:
            return np.load(W(out, f)) if npz else json.load(open(W(out, f)))
        except Exception:
            return None
    pf = lambda b: 'pass' if b else 'fail'
    m = ld('measures.json')
    M, S = (m['M'], m['S']) if m else ({}, {})
    # gate 2: deviation and identity outside region
    for tag, exp in (('cand', 'pass'), ('rq81', 'pass'), ('dev_bump', 'fail')):
        e = M.get('dev_' + tag)
        add('A6.2 deviation', f'{tag}: two-way max <= {G["dev_max_mm"]} mm', exp,
            None if e is None else pf(max(e['dev_fwd'], e['dev_back']) <= G['dev_max_mm']),
            '' if e is None else 'fwd %.4f back %.4f dz %.4f moved %d' % (e['dev_fwd'], e['dev_back'], e['dz_max'], e['moved']))
    e, e0 = M.get('dev_cand'), M.get('dev_rq81')
    add('A6.2 identity', 'cand: 0 moved outside region, outside hash = base', 'pass',
        None if e is None else pf(e['moved_outside'] == 0 and e['sha_outside'] == e0['sha_outside']),
        '' if e is None else f"moved outside {e['moved_outside']}, sha {e['sha_outside']} vs {e0['sha_outside']}")
    # gate 3/4: topology, crossings, protected trims (built .blend)
    v = ld('verify.json')
    add('A6.3 topology', 'cand open edges <= RQ81, non-manifold <= %d' % G['nonmanifold_max'], 'pass',
        None if v is None else pf(v['tri_equal'] and v['topo_cand'][0] <= v['topo_rq81'][0] and v['topo_cand'][1] <= G['nonmanifold_max']),
        '' if v is None else f"open {v['topo_cand'][0]} (RQ81 {v['topo_rq81'][0]}), non-manifold {v['topo_cand'][1]}")
    add('A6.4 protected trim', 'every frozen trim max|d| = 0 in the saved .blend', 'pass',
        None if v is None else pf(max(v['frozen_maxd'].values()) == 0.0 and len(v['frozen_maxd']) > 10),
        '' if v is None else '%d trims, max %.1e' % (len(v['frozen_maxd']), max(v['frozen_maxd'].values())))
    add('A6.4 saved body', 'saved body = V_fit', 'pass', None if v is None else pf(v['body_vs_Vfit'] < 1e-5),
        '' if v is None else '%.1e' % v['body_vs_Vfit'])
    for tag, exp in (('recut', 'pass'), ('rq81self', 'pass'), ('sunk', 'fail')):
        g = ld(f'gt_{tag}.json')
        add('A6.3 crossings', f'{tag}: 0 new trim/body crossings', exp,
            None if g is None else pf(sum(r['new'] for r in g.values()) == 0),
            '' if g is None else json.dumps({n: r['new'] for n, r in g.items() if r['new']}))
    # gate 5a: swage depth at ruled stations + continuity
    for tag, exp in (('cand', 'pass'), ('rq81', 'pass'), ('pb', 'fail'), ('C2', None)):
        oks, det = [], []
        for side in (-1, 1):
            a, r = M.get(f'swage_{tag}_{side:+d}'), M.get(f'swage_rq81_{side:+d}')
            if a is None:
                oks.append(None)
                continue
            d, d0 = np.array(a['d']), np.array(r['d'])
            oks.append(bool(np.all(d >= d0 - sc['tol_mm'])))
            det.append('%+d: %s (min %s)' % (side, np.round(d, 3).tolist(), np.round(d0 - sc['tol_mm'], 3).tolist()))
        got = None if None in oks else pf(all(oks))
        add('A6.5 swage depth', f'{tag}: depth at x {sc["x"]} >= base - {sc["tol_mm"]}', exp or 'report', got if exp else got and 'report',
            '; '.join(det) + ('' if exp else f' [report: {got}]'))
        oks, det = [], []
        for side in (-1, 1):
            a, r = M.get(f'swage_{tag}_{side:+d}'), M.get(f'swage_rq81_{side:+d}')
            if a is None:
                oks.append(None)
                continue
            c, c0 = np.array(a['cont']), np.array(r['cont'])
            oks.append(bool(np.all(c >= c0 - sc['tol_mm'])))
            det.append('%+d: min margin %.3f' % (side, (c - c0 + sc['tol_mm']).min()))
        got = None if None in oks else pf(all(oks))
        add('A6.5 swage continuity', f'{tag}: every {sc["cont_step_mm"]} mm x {sc["cont_x"]} >= base - {sc["tol_mm"]}',
            exp or 'report', got if exp else got and 'report', '; '.join(det) + ('' if exp else f' [report: {got}]'))
    # gate 5b: lip sections through the corner vs RQ81
    L = ld('lip_profiles.npz', True)
    for tag, exp in (('cand', 'pass'), ('rq81', 'pass'), ('C2', 'fail'), ('lip_filled', 'fail'), ('lip_missing', 'fail'), ('pb', None)):
        if L is None:
            add('A6.5 lip', tag, exp or 'report', None)
            continue
        dd = []
        for side in ('-1', '+1'):
            Z, Z0 = L[f'{tag}_{side}'], L[f'rq81_{side}']
            dd.append(np.nanmax(np.abs(Z - Z0), 1))
        dd = np.concatenate(dd)
        val = np.isfinite(dd)
        frac = float((dd[val] <= lp['sect_tol_mm']).mean()) if val.any() else 0.0
        ok = val.mean() >= 0.9 and frac >= lp['sect_frac_min'] and np.nanmax(dd) <= lp['sect_max_mm']
        got = pf(ok)
        add('A6.5 lip', f'{tag}: lip sections within {lp["sect_tol_mm"]} mm of base at >= {lp["sect_frac_min"]:.0%} stations, max <= {lp["sect_max_mm"]}',
            exp or 'report', got if exp else 'report', f'valid {val.mean():.0%}, within {frac:.1%}, p95 {np.nanpercentile(dd, 95):.3f}, max {np.nanmax(dd):.3f}'
            + ('' if exp else f' [report: {got}]'))
    # gate 5c: shut strip continuity through the corner
    r0 = S.get('rq81')
    for tag, exp in (('cand', 'pass'), ('fitonly', 'pass'), ('rq81', 'pass'), ('sunk', 'fail'), ('gap', 'fail')):
        s_ = S.get(tag)
        if s_ is None or r0 is None:
            add('A6.5 shut', tag, exp, None)
            continue
        n = min(len(s_['xs']), len(r0['xs']))
        cy, hb = np.array(s_['cy'][:n], float), np.array(s_['hb'][:n], float)
        cy0, hb0 = np.array(r0['cy'][:n], float), np.array(r0['hb'][:n], float)
        cont = bool(np.isfinite(cy).all() and np.isfinite(hb).all())
        dc = float(np.nanmax(np.abs(cy - cy0))) if cont else float('nan')
        d2 = float(np.nanmax(np.abs(np.diff(cy, 2)))) if cont else float('nan')
        dh = float(np.nanmax(np.abs(hb - hb0))) if cont else float('nan')
        ok = cont and dc <= sh['centre_dev_max_mm'] and dh <= sh['height_tol_mm']
        add('A6.5 shut', f'{tag}: strip continuous, centre within {sh["centre_dev_max_mm"]}, height within {sh["height_tol_mm"]} of base',
            exp, pf(ok), f'continuous {cont}, centre dev {dc:.3f}, height dev {dh:.3f}, stations {n}')
        if tag in ('cand', 'fitonly', 'rq81'):
            e2 = 'pass' if tag == 'cand' else 'report'
            g2 = pf(cont and d2 <= sh['centre_d2_max_mm'])
            add('A6.5 shut re-cut', f'{tag}: centre-line |2nd diff| max <= {sh["centre_d2_max_mm"]} (smoothed, no inherited jag)',
                e2, g2 if e2 == 'pass' else 'report', f'd2 {d2:.4f}' + ('' if e2 == 'pass' else f' [report: {g2}]'))
    # gate 1: blind set exists (verdict is the conductor's)
    k = ld('../blind_key_PRIVATE.json')
    add('A6.1 blind set', 'pairs + 2 nulls + controls written (verdict: conductor)', 'pass',
        None if k is None else pf(sum(p['kind'] == 'null' for p in k['pairs'].values()) == 2), '' if k is None else f"{len(k['pairs'])} pairs")
    json.dump(lines, open(os.path.join(out, 'gates.json'), 'w'), indent=1)
    bad = [l for l in lines if l['ok'] is not True]
    for l in lines:
        print('%-4s %-24s %-90s exp %-6s got %-6s %s' % ('OK' if l['ok'] else 'FAIL', l['gate'], l['item'][:90], l['expect'], l['got'], l['detail']))
    print(f'{len(lines)} lines, {len(bad)} failing/missing')
    return 1 if bad else 0


def fc_blind(out):
    """A6.1 blind set: changed-region crops (2000 px paint, cams 2 / 11 / 10 + close-ups) base (RQ116) vs candidate,
    controls (erased swage pb, ragged-lip C2) vs RQ81, their own base, two identical nulls; key private"""
    from PIL import Image
    bc = CFG['blind']
    rng = np.random.default_rng(6)
    d = os.path.join(out, 'blind')
    os.makedirs(d, exist_ok=True)
    R = lambda t, f: os.path.join(out, 'render', t, f)
    specs = []
    for f in ('paint_02.png', 'paint_11.png', 'paint_10.png', 'paint_02_close.png', 'paint_11_close.png'):
        specs.append((FC['base_tag'], 'fitrecut', f, 'pair'))
    for f in ('paint_02_close.png', 'paint_11_close.png'):
        specs += [('rq81', 'pb', f, 'control_erased_swage'), ('rq81', 'C2', f, 'control_ragged_lip')]
    items = []
    for a, b, f, kind in specs:
        if not (os.path.exists(R(a, f)) and os.path.exists(R(b, f))):
            continue
        A = np.asarray(Image.open(R(a, f)).convert('RGB')).astype(int)
        B_ = np.asarray(Image.open(R(b, f)).convert('RGB')).astype(int)
        if A.shape != B_.shape:
            continue
        diff = np.abs(A - B_).max(2) > bc['diff_thresh']
        if not diff.any():
            items.append(dict(a=a, b=b, f=f, kind=kind, changed_px=0))
            continue
        ys, xs = np.nonzero(diff)
        mg = bc['margin_px']
        box = [max(xs.min() - mg, 0), max(ys.min() - mg, 0), min(xs.max() + mg + 1, A.shape[1]), min(ys.max() + mg + 1, A.shape[0])]
        items.append(dict(a=a, b=b, f=f, kind=kind, changed_px=int(diff.sum()), box=[int(v) for v in box]))
    pairs = [it for it in items if 'box' in it]
    for k in range(2):
        it = dict(pairs[k])
        it['kind'] = 'null'
        pairs.append(it)
    key = {}
    for n, i in enumerate(rng.permutation(len(pairs)), 1):
        it = pairs[i]
        imA = Image.open(R(it['a'], it['f'])).convert('RGB').crop(it['box'])
        imB = Image.open(R(it['b'], it['f'])).convert('RGB').crop(it['box'])
        if it['kind'] == 'null':
            L_, R_, ln, rn = imA, imA, it['a'], it['a']
        elif rng.random() < 0.5:
            L_, R_, ln, rn = imA, imB, it['a'], it['b']
        else:
            L_, R_, ln, rn = imB, imA, it['b'], it['a']
        w, h = L_.size
        im = Image.new('RGB', (2 * w + bc['gap_px'], h), (255, 255, 255))
        im.paste(L_, (0, 0))
        im.paste(R_, (w + bc['gap_px'], 0))
        im.save(os.path.join(d, f'pair{n}.png'))
        key[f'pair{n}'] = dict(file=it['f'], left=ln, right=rn, kind=it['kind'], box=it['box'], changed_px=it['changed_px'])
    open(os.path.join(d, 'QUESTION.txt'), 'w').write(
        'Each image shows the same part of a car body twice, left and right, rendered from the same camera.\n'
        'For every pair answer: which side has the smoother, cleaner bonnet and wing surface with the two bonnet swage\n'
        'lines, the bonnet-to-wing seam and the lamp/grille lips continuous and crisp through the lamp corners?\n'
        'Answer per pair: LEFT better / RIGHT better / SAME, with one sentence naming the line and the place.\n')
    json.dump(dict(pairs=key, items=items, seed=6), open(os.path.join(out, 'blind_key_PRIVATE.json'), 'w'), indent=1)
    log(out, 'fc_blind ' + json.dumps([(it['a'], it['b'], it['f'], it.get('changed_px')) for it in items]))


def fc_all(out, base, ctl_blend, prev_out):
    """whole packet on ANY input .blend: export, swage re-trace, fit, re-cut, build + verify, crossings, renders
    (base, candidate; controls pb / C2 on their own blend), measures, blind set, gates. prev_out supplies the frozen
    curves and control inputs (c2_curves.json, V_pb.npy, pb_base_body.npz, cand_C2.npz, reseat_C2.json)"""
    import shutil
    wk = W(out)
    os.makedirs(wk, exist_ok=True)
    for f in ('c2_curves.json', 'V_pb.npy', 'pb_base_body.npz', 'cand_C2.npz', 'reseat_C2.json'):
        if not os.path.exists(os.path.join(wk, f)):
            shutil.copy(os.path.join(prev_out, 'work', f), wk)
    log(out, f'fc_all input {base} sha {P.sha256(base)}')
    subprocess.run([P.BLENDER, '-b', base, '--python-exit-code', '1', '-P', os.path.join(HERE, 'panels.py'), '--', 'export', out],
                   check=True, stdout=subprocess.DEVNULL)
    retrace_swage(out)
    fc_fit(out)
    fc_recut(out, W(out, 'V_fit.npy'), 'follow', 'fit')
    fc_recut(out, W(out, 'V_fit.npy'), 'recut', 'recut')
    T = np.load(W(out, 'trims.npz'))
    v = T['v_shut_bonnet'].copy()
    v[:, 2] -= 0.1
    np.savez(W(out, 'trims_sunk.npz'), v_shut_bonnet=v)
    Vf, tr = W(out, 'V_fit.npy'), W(out, 'trims_recut.npz')
    built = os.path.join(out, 'fc1_candidate.blend')
    if os.path.exists(built):
        os.remove(built)
    run_blender(out, base, 'build', out, Vf, tr, os.path.basename(built))
    run_blender(out, built, 'verify', out, built)
    run_blender(out, base, 'gt', out, 'recut', Vf, tr)
    run_blender(out, base, 'gt', out, 'fitonly', Vf, W(out, 'trims_fit.npz'))
    run_blender(out, base, 'gt', out, 'rq81self')
    run_blender(out, base, 'gt', out, 'sunk', '', W(out, 'trims_sunk.npz'))
    run_blender(out, base, 'render', out, FC['base_tag'])
    run_blender(out, base, 'render', out, 'fitrecut', Vf, tr)
    run_blender(out, ctl_blend, 'render', out, 'rq81')
    run_blender(out, ctl_blend, 'render', out, 'pb', W(out, 'V_pb.npy'))
    run_blender(out, ctl_blend, 'render', out, 'C2', W(out, 'cand_C2.npz'), W(out, 'reseat_C2.json'))
    fc_measure(out)
    fc_blind(out)
    return fc_gates(out)


if __name__ == '__main__':
    main()
