"""R65 rear pillar region (builder P): the rear-window side edge, the rear pillar panel, its foot and the upper rear
quarter forward of x 54, regenerated from straight lines, planes and one fair surface (left numbers, mirrored).

Region (each side): `body` outer skin with 30 < x < 54, above z 25.6, outboard of the rear-window edge; plus the
`rear surround` bead and the body's window wall along the side edge. Everything is selected by position.
 1. Edge: the painted side edge (outer edge of the bead) becomes the straight chord between its end stations
    (x 31 and x 47); the bead and the body's window wall move with it (in y and z, faded at the corners).
 2. Pillar: the panel between the edge and the door-frame seat is the ruled surface of straight sections from the
    edge line to the frame guide line (extrapolated past the frame corner).
 3. Foot: the deck plane (fitted on the deck aft of the pillar) is continued forward as the pillar-foot shelf; the
    pillar rises out of it in one crisp concave line (smooth max, k_foot), the shoulder rolls off it (smooth min).
 4. Shoulder: the rest of the zone is replaced by a fair tensor B-spline r(x, theta) about a fixed axis (strong
    bending weight along x), faded to Step 175 at x 54 (zero value and slope) and at the rear door shut.
The body's inner skin under a moved outer vertex follows any inward move, so the shell keeps its thickness; the `tub`
recess wall follows the edge and its hidden flange under the pillar follows the nearest moved body vertex.
 5. Fairing: the outer-skin move itself is faired (Jacobi on the displacement, `disp_fair`), holding the window-edge
    line and every unmoved vertex, so the blend of field, edge shift and fades leaves no fold line across the pillar.
Custom split normals on moved corners are reset to the geometry normals (quarternormals' shading is dropped there).
 6. Quarter shoulder (rear door shut x0(z) to x 54, waist z 24 up to the pillar foot, `quarter`): the shoulder's
    reflection band stepped up by ~2 mm over x 42-47. Two stiff sections r(theta) are fitted (left side, used mirrored):
    at the shut and at x 54 (value and slope). The skin gets the difference between a feature-aligned blend of them
    (each end section sampled through a smooth angle map that carries the band's angle, th_band, along x linearly plus
    one sine term band_s) and the plain blend, so only the band's position moves (<= 0.2 mm), fading to zero at the
    shut, at x 54, at the waist and above th_warp[0]; corner normals there are carried with the geometry.


    python3 pillarform.py fit DUMPDIR OUT.json            # rejection test on the dumped base meshes (no Blender)
    Blender -b IN.blend --python-exit-code 1 -P pillarform.py -- build OUT.blend cand --report R.json
    Blender -b X.blend  --python-exit-code 1 -P pillarform.py -- dump DIR          # meshes for the gates
    Blender -b X.blend  --python-exit-code 1 -P pillarform.py -- views DIR TAG     # the 11 study views
    python3 pillarform.py gates BASEDIR CANDDIR OUT.txt [FOLDS.json]   # FOLDS.json feeds lamplift.py foldvis
    python3 pillarform.py rgate RNDDIR BASETAG TAG [TAG ...]           # render gate on the pillar patch (P6, P2)
    Blender -b X.blend  --python-exit-code 1 -P pillarform.py -- proj PJ.npz       # quarter vertices in P2/P5
    python3 pillarform.py bgate PJ.npz RNDDIR BASETAG TAG [TAG ...]    # shoulder band gate (P2, P5)
Data in agents/ref/pillarform.json. Chain: ... quarternormals, rearform, pillarform, bumperform, exhaustplace,
paint2 cand3. BASE for the gates is the chain without pillarform (Step 177); the control is the first build (c1).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, '..', 'agents', 'ref', 'pillarform.json')))


# ------------------------------------------------------------------ maths
def sstep(a, b, v):
    """C2 smootherstep, 0 at a and 1 at b (a > b allowed)."""
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return b + (a - b) * h + k * h * (1 - h)


def smin(a, b, k):
    return -smax(-a, -b, k)


def bsp(t, n):
    i = np.clip(np.floor(t).astype(int), 0, n - 4)
    u = t - i
    w = np.stack([(1 - u) ** 3 / 6, (3 * u ** 3 - 6 * u ** 2 + 4) / 6, (-3 * u ** 3 + 3 * u ** 2 + 3 * u + 1) / 6, u ** 3 / 6], 1)
    return i[:, None] + np.arange(4), w


class Spline:
    """Uniform cubic tensor B-spline f(a, b), least squares with second-difference penalties."""

    def __init__(s, a0, a1, b0, b1, ha, hb):
        s.a0, s.b0, s.ha, s.hb = a0, b0, ha, hb
        s.na = int(np.ceil((a1 - a0) / ha)) + 3
        s.nb = int(np.ceil((b1 - b0) / hb)) + 3

    def basis(s, a, b):
        ia, wa = bsp((a - s.a0) / s.ha, s.na)
        ib, wb = bsp((b - s.b0) / s.hb, s.nb)
        idx = (ia[:, :, None] * s.nb + ib[:, None, :]).reshape(len(a), 16)
        return idx, (wa[:, :, None] * wb[:, None, :]).reshape(-1, 16)

    def fit(s, a, b, f, lam_a, lam_b):
        n = s.na * s.nb
        idx, w = s.basis(a, b)
        A = np.zeros(n * n); r = np.zeros(n)
        for k in range(16):
            r += np.bincount(idx[:, k], w[:, k] * f, n)
            for l in range(16):
                A += np.bincount(idx[:, k] * n + idx[:, l], w[:, k] * w[:, l], n * n)
        A = A.reshape(n, n)
        D = []
        for i in range(s.na):
            for j in range(s.nb):
                if i + 2 < s.na:
                    D.append(((i * s.nb + j, (i + 1) * s.nb + j, (i + 2) * s.nb + j), lam_a))
                if j + 2 < s.nb:
                    D.append(((i * s.nb + j, i * s.nb + j + 1, i * s.nb + j + 2), lam_b))
        R = np.zeros((len(D), n))
        for q, (ii, lam) in enumerate(D):
            R[q, list(ii)] = np.array([1, -2, 1]) * lam
        s.c = np.linalg.solve(A + (len(a) / n) * (R.T @ R) + 1e-9 * np.eye(n), r)
        return s

    def ev(s, a, b):
        idx, w = s.basis(a, b)
        return (w * s.c[idx]).sum(1)


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def vertex_normals(co, tris):
    fn = np.cross(co[tris[:, 1]] - co[tris[:, 0]], co[tris[:, 2]] - co[tris[:, 0]])
    vn = np.zeros_like(co)
    for k in range(3):
        np.add.at(vn, tris[:, k], fn)
    return unit(vn)


# ------------------------------------------------------------------ the region definition (left side, y < 0)
class Region:
    def __init__(s, cfg=CFG):
        s.c = cfg
        s.y0, s.z0 = cfg['axis_yz']
        e = cfg['edge']
        s.bx, s.by, s.bz = (np.array(e[k]) for k in ('bead_x', 'bead_y', 'bead_z'))
        i0, i1 = np.argmin(np.abs(s.bx - e['x0'])), np.argmin(np.abs(s.bx - e['x1']))
        s.E0 = np.array([s.bx[i0], s.by[i0], s.bz[i0]]); s.E1 = np.array([s.bx[i1], s.by[i1], s.bz[i1]])
        g = cfg['guide']
        gx = np.array(g['x'])
        s.gy = np.polyfit(gx, g['y'], 1); s.gz = np.polyfit(gx, g['z'], 1)
        d = cfg['deck_plane']
        s.dn = np.array([-d['b'], -d['c'], 1.0]); s.dd = d['a']          # z - b x - c y = a

    # straight edge line E(x) and its offset from Step 175's edge
    def edge_line(s, x):
        t = (x - s.E0[0]) / (s.E1[0] - s.E0[0])
        return s.E0[1] + t * (s.E1[1] - s.E0[1]), s.E0[2] + t * (s.E1[2] - s.E0[2])

    def edge_shift(s, x):
        ly, lz = s.edge_line(x)
        e = s.c['edge']
        w = sstep(*e['fade_lo'], x) * sstep(*e['fade_hi'][::-1], x)
        return (ly - np.interp(x, s.bx, s.by)) * w, (lz - np.interp(x, s.bx, s.bz)) * w, w

    def edge_skin(s, x):
        """The new edge on the skin: the Step 175 bead edge moved along the skin (radial part dropped) to the chord."""
        x = np.clip(x, s.bx[0], s.bx[-1])
        by = np.interp(x, s.bx, s.by); bz = np.interp(x, s.bx, s.bz)
        dy, dz, _ = s.edge_shift(x)
        u = s.ray(s.polar(by, bz)[0]); dn = dy * u[:, 0] + dz * u[:, 1]
        return by + dy - dn * u[:, 0], bz + dz - dn * u[:, 1]

    def guide(s, x):
        return np.polyval(s.gy, x), np.polyval(s.gz, x)

    def polar(s, y, z):
        dy, dz = s.y0 - y, z - s.z0
        return np.arctan2(dy, dz), np.hypot(dy, dz)

    def ray(s, th):
        return np.stack([-np.sin(th), np.cos(th)], -1)            # (dy, dz) per unit r

    def r_line(s, x, th, ay, az, by_, bz):
        """Distance along the polar ray to the line through (ay, az)-(by, bz) in the x section."""
        u = s.ray(th); ox, oz = s.y0, s.z0
        dy, dz = by_ - ay, bz - az
        # ox + r u0 = ay + t dy ; oz + r u1 = az + t dz
        det = u[:, 0] * (-dz) - u[:, 1] * (-dy)
        r = ((ay - ox) * (-dz) - (az - oz) * (-dy)) / det
        t = (u[:, 0] * (az - oz) - u[:, 1] * (ay - ox)) / det
        return r, t

    def r_plane(s, x, th):
        u = s.ray(th)
        n = s.dn
        num = s.dd - n[0] * x - n[1] * s.y0 - n[2] * s.z0
        den = n[1] * u[:, 0] + n[2] * u[:, 1]
        return np.where(den > 0.05, num / np.where(den > 0.05, den, 1.0), 1e3)

    def targets(s, x, th, F):
        """Target radius per vertex: smooth max of the pillar plane and the shelf-clamped fair surface F."""
        cr = s.c['crease']
        ey, ez = s.edge_skin(x); gy, gz = s.guide(x)
        rP, t = s.r_line(x, th, ey, ez, gy, gz)
        rD = s.r_plane(x, th)
        # the pillar line meets the shelf plane at tD; beyond tD + 0.15 (outboard of the foot line) the plane is dropped
        n = s.dn
        tD = (s.dd - n[0] * x - n[1] * ey - n[2] * ez) / (n[1] * (gy - ey) + n[2] * (gz - ez))
        tcut = np.minimum(tD + 0.15, 1.05)
        rP = np.where((t > -0.2) & (t < tcut), rP, -1e3)
        # above the door-frame corner the pillar is only faired (the frame bounds it); the flat foot panel ramps in aft of it
        wD = sstep(*s.c['deck_plane']['fade_x'][::-1], x)
        rS = wD * smin(F, rD, cr['k_shelf']) + (1 - wD) * F
        thE = s.polar(ey, ez)[0]
        # the pillar exists only aft of / below the edge line and fore of the c_inner foot
        T = smax(rS, rP, cr['k_foot'])
        a = sstep(*cr['plane_x'], x)
        T = a * T + (1 - a) * F
        return T, rP, rD, rS, thE

    def masks(s, x, y, z, th, r):
        """Zone weights for outer-skin vertices (left numbers)."""
        c = s.c['region']
        ey, ez = s.edge_skin(x)
        thE = s.polar(ey, ez)[0]
        gy, gz = s.guide(x); thG = s.polar(gy, gz)[0]
        lid_y = np.interp(x, s.c['lid_shut_y']['x'], s.c['lid_shut_y']['y'])
        thL = s.polar(lid_y - s.c['lid_shut_y']['margin'], np.full_like(x, 32.5))[0]
        inz = (x > c['x'][0]) & (x < c['x'][1]) & (z > c['z_lo'][0]) & (th > thE + 0.002)
        inz &= ~((x < 41.6) & (th > thG - 0.002) & (z > 29.0) & (z < 33.0))           # quarter-light / frame seat
        inz &= ~((x < 41.6) & (z < 31.2) & (th < thG))                              # under the frame corner
        rf = np.hypot(x - c['filler'][0], z - c['filler'][1])
        w = sstep(*c['x_fade_lo'], x) * sstep(*c['x_fade_hi'][::-1], x) * sstep(*c['z_lo'], z) * sstep(c['filler'][2], c['filler'][3], rf)
        door = np.maximum(sstep(*c['door_fade'], x), sstep(30.6, 31.4, z))
        w = w * door * inz
        w = w * (1.0 - sstep(45.6, 47.8, x) * sstep(thL + 0.14, thL - 0.01, th))                             # lid and its side shut slit
        w = w * np.maximum(sstep(41.6, 43.0, x), sstep(31.2, 31.9, z))               # belt seat under the frame corner
        # frame seat band: keep the body under the door-frame chrome
        dG = np.hypot(y - gy, z - gz)
        kb = sstep(*s.c['guide']['keep_band'], dG)
        w *= kb + (1.0 - kb) * sstep(41.0, 43.0, x)
        # lip band: next to the window edge the edge shift owns the skin; the radial move fades in outboard of it
        thB = s.polar(np.interp(x, s.bx, s.by), np.interp(x, s.bx, s.bz))[0]
        dl = np.minimum(th - thB, th - thE) * r
        e = s.c['edge']
        w *= np.where(x < e['x1'] + 1.5, sstep(0.0, e['band_out'], dl), 1.0)
        return w, inz, thE, thG, thL


# ------------------------------------------------------------------ the core: new positions for one side
def solve_side(R, co, vn, side, fit_mask_extra=None):
    """co, vn: world coordinates/normals of body vertices (all). Returns (index, new_co, info) for the outer skin moves."""
    y = co[:, 1] * side; ny = vn[:, 1] * side
    x, z = co[:, 0], co[:, 2]
    yl = -y                                            # left numbers: y < 0
    pre = (x > 29.5) & (x < 54.5) & (yl < -11.5) & (z > 25.0) & (z < 43.5)
    ii = np.nonzero(pre)[0]
    xs, ys, zs = x[ii], yl[ii], z[ii]
    th, r = R.polar(ys, zs)
    u = R.ray(th)
    nrad = (-ny[ii]) * u[:, 0] + vn[ii, 2] * u[:, 1]   # normal . outward ray (left numbers: ny_left = -ny)
    outer = nrad > 0.35
    w, inz, thE, thG, thL = R.masks(xs, ys, zs, th, r)
    w = w * outer
    fz = inz & outer & (xs > 29.6) & (xs < 54.3)
    fa = R.c['fair']
    S = Spline(29.0, 55.0, -0.6, 1.75, fa['hx'], np.radians(fa['hth_deg'])).fit(xs[fz], th[fz], r[fz], fa['lam_x'], fa['lam_th'])
    F = S.ev(xs, th)
    T, rP, rD, rS, _ = R.targets(xs, th, F)
    dr = (T - r) * w
    new = co[ii].copy()
    ny_new = ys - dr * np.sin(th) * 1.0
    new[:, 1] = (-(ys + (-np.sin(th)) * dr)) * side
    new[:, 2] = zs + np.cos(th) * dr
    mv = np.abs(dr) > 1e-6
    info = dict(fit_pts=int(fz.sum()), fit_rms=float(np.sqrt(np.mean((F - r)[fz] ** 2))), moved=int(mv.sum()),
                dr_min=float(dr.min()), dr_max=float(dr.max()))
    return ii, new, dr, dict(info=info, th=th, r=r, w=w, T=T, F=F, rP=rP, rD=rD, S=S, outer=outer)


def nearest(a, b, chunk=4000):
    """Index into b of the nearest point and its distance, for each point of a (numpy only)."""
    idx = np.empty(len(a), int); dist = np.empty(len(a))
    bb = (b * b).sum(1)
    for k in range(0, len(a), chunk):
        q = a[k:k + chunk]
        d2 = bb[None, :] - 2 * q @ b.T + (q * q).sum(1)[:, None]
        j = np.argmin(d2, 1); idx[k:k + chunk] = j; dist[k:k + chunk] = np.sqrt(np.maximum(d2[np.arange(len(j)), j], 0))
    return idx, dist


def full_field(R, co, vn, side):
    """Radial move dr for every body vertex: outer skin from solve_side, every other vertex in the box takes the move of
    the nearest moved outer vertex (the shell, window wall and shut-line walls travel with their skin)."""
    ii, new, dr, D = solve_side(R, co, vn, side)
    out = D['outer']
    drf = np.zeros(len(co)); drf[ii] = dr
    src = ii[out & (np.abs(dr) > 1e-6)]
    tgt = ii[~out]
    if len(src) and len(tgt):
        j, dist = nearest(co[tgt], co[src])
        dm = R.c['follow']['dmax']
        fw = sstep(dm, 0.7 * dm, dist) * sstep(R.c['region']['x_fade_hi'][1], R.c['region']['x_fade_hi'][0], co[tgt, 0])
        drf[tgt] = drf[src[j]] * fw
    wf = np.zeros(len(co)); wf[ii] = D['w']
    if len(src) and len(tgt):
        wf[tgt] = wf[src[j]] * fw
    D['wf'] = wf
    yl = co[:, 1] * side * -1.0
    th, _ = R.polar(yl, co[:, 2])
    newc = co.copy()
    m = np.abs(drf) > 1e-7
    newc[m, 1] = -(yl[m] - np.sin(th[m]) * drf[m]) * side
    newc[m, 2] = co[m, 2] + np.cos(th[m]) * drf[m]
    return drf, newc, D, ii


def outer_mask(R, co, vn):
    om = np.zeros(len(co), bool)
    for side in (-1, 1):
        yl = -co[:, 1] * side
        th, _ = R.polar(yl, co[:, 2]); u = R.ray(th)
        om |= (yl < -11.5) & (((-vn[:, 1] * side) * u[:, 0] + vn[:, 2] * u[:, 1]) > 0.35)
    return om


def field_steps(co, tris, drf, region_mask=None):
    """Border step (|dr| across moved/unmoved edges) and max shading change from the move (|d dr| / edge length, deg)."""
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    if region_mask is not None:
        e = e[region_mask[e[:, 0]] & region_mask[e[:, 1]]]
    mv = np.abs(drf) > 1e-5
    b = mv[e[:, 0]] != mv[e[:, 1]]
    step = np.abs(drf[e[b]]).max() if b.any() else 0.0
    L = np.linalg.norm(co[e[:, 0]] - co[e[:, 1]], axis=1)
    g = np.abs(drf[e[:, 0]] - drf[e[:, 1]]) / np.maximum(L, 1e-4)
    k = (mv[e[:, 0]] | mv[e[:, 1]]) & (L > 0.05)
    return float(step), float(np.degrees(np.arctan(g[k].max()))) if k.any() else 0.0, e[b], e[k][np.argsort(-g[k])[:50]]


def edge_shift_side(R, co, idx_pool, side, band_out, band_in, band_fade):
    """In-plane (y, z) shift of the window wall/edge vertices of `body` (or all bead vertices) towards the straight line."""
    x, y, z = co[:, 0], co[:, 1] * side, co[:, 2]
    yl = -y
    sel = idx_pool & (x > 29.5) & (x < 48.6) & (yl < -12.0)
    i = np.nonzero(sel)[0]
    dy, dz, we = R.edge_shift(x[i])
    by = np.interp(x[i], R.bx, R.by); bz = np.interp(x[i], R.bx, R.bz)
    # only the part of the shift along the skin moves the edge: the radial part (into/out of the panel) is dropped
    u = R.ray(R.polar(by, bz)[0]); dn = dy * u[:, 0] + dz * u[:, 1]
    dy, dz = dy - dn * u[:, 0], dz - dn * u[:, 1]
    # signed plan distance from the Step 175 edge: + outboard (onto the pillar face), - inboard (wall, bead, glass side)
    d = (by - yl[i])
    wb = np.where(d > 0, sstep(band_out, band_out - band_fade, d), sstep(-band_in, -band_in + band_fade, d))
    wb *= (np.abs(z[i] - bz) < 2.5)
    return i, dy * wb, dz * wb


# ------------------------------------------------------------------ fit mode (no Blender): rejection test
def load_npz(p):
    d = np.load(p)
    co, ls, lt, lv = d['co'], d['ls'], d['lt'], d['lv']
    t3 = lt == 3
    tris = np.stack([lv[ls[t3]], lv[ls[t3] + 1], lv[ls[t3] + 2]], 1)
    q = lt == 4
    if q.any():
        a = np.stack([lv[ls[q]], lv[ls[q] + 1], lv[ls[q] + 2]], 1); b = np.stack([lv[ls[q]], lv[ls[q] + 2], lv[ls[q] + 3]], 1)
        tris = np.concatenate([tris, a, b])
    return co, tris, d


def third_diff(R, S_eval, x0, x1, th0, th1, h=0.1):
    """Max third difference of a surface r(x, th) on a regular grid of step h (mm) along x and along the section."""
    xs = np.arange(x0, x1, h)
    rmid = 11.0
    ths = np.arange(th0, th1, h / rmid)
    X, TH = np.meshgrid(xs, ths, indexing='ij')
    Rr = S_eval(X.ravel(), TH.ravel()).reshape(X.shape)
    return np.abs(np.diff(Rr, 3, axis=0)), np.abs(np.diff(Rr, 3, axis=1)), X, TH


def cmd_fit(dump, out):
    R = Region()
    co, tris, _ = load_npz(os.path.join(dump, 'body.npz'))
    vn = vertex_normals(co, tris)
    rep = {}
    for side, nm in ((-1, 'L'), (1, 'R')):
        ii, new, dr, D = solve_side(R, co, vn, side)
        th, r, w = D['th'], D['r'], D['w']
        x = co[ii, 0]
        S = D['S']

        def Tev(X, TH):
            T = R.targets(X, TH, S.ev(X, TH))[0]
            return T
        # rejection numbers on the bare target surface: fair zone (shoulder) and the pillar/foot, crease band excluded
        dx3, dt3, X, TH = third_diff(R, Tev, 36.0, 53.5, 0.30, 1.45)
        Tg = Tev(X.ravel(), TH.ravel()).reshape(X.shape)
        rP = R.targets(X.ravel(), TH.ravel(), S.ev(X.ravel(), TH.ravel()))[1].reshape(X.shape)
        rS = R.targets(X.ravel(), TH.ravel(), S.ev(X.ravel(), TH.ravel()))[3].reshape(X.shape)
        rD = R.targets(X.ravel(), TH.ravel(), S.ev(X.ravel(), TH.ravel()))[2].reshape(X.shape)
        Fg = S.ev(X.ravel(), TH.ravel()).reshape(X.shape)
        crease = (np.abs(rS - rP) < 3 * CFG['crease']['k_foot']) | (np.abs(Fg - rD) < 3 * CFG['crease']['k_shelf'])
        uu = R.ray(TH.ravel()); gy_ = (R.y0 + uu[:, 0] * Tg.ravel()); gz_ = (R.z0 + uu[:, 1] * Tg.ravel())
        wg = R.masks(X.ravel(), gy_, gz_, TH.ravel(), Tg.ravel())[0].reshape(X.shape)
        crease |= wg < 0.999
        cx = crease[:-3, :] | crease[1:-2, :] | crease[2:-1, :] | crease[3:, :]
        ct = crease[:, :-3] | crease[:, 1:-2] | crease[:, 2:-1] | crease[:, 3:]
        sx = np.abs(np.diff(Fg, 3, axis=0))[~cx]; st = np.abs(np.diff(Fg, 3, axis=1))[~ct]
        rep[nm] = dict(D['info'],
                       third_diff_fair_x=float(sx.max()), third_diff_fair_th=float(st.max()),
                       third_diff_target_x_outside_crease=float(dx3[~cx].max()), third_diff_target_th_outside_crease=float(dt3[~ct].max()),
                       moved_p99=float(np.percentile(np.abs(dr[np.abs(dr) > 1e-6]), 99)), w1=int((w > 0.999).sum()))
        # border step: |dr| on moved vertices adjacent (in mesh) to unmoved ones
        mvset = np.zeros(len(co), bool); mvset[ii[np.abs(dr) > 1e-5]] = True
        drfull = np.zeros(len(co)); drfull[ii] = dr
        e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
        b = mvset[e[:, 0]] != mvset[e[:, 1]]
        rep[nm]['border_step_outer_only'] = float(np.abs(drfull[e[b]]).max()) if b.any() else 0.0
        drf, newc, _, _ = full_field(R, co, vn, side)
        st, ang, be, worst = field_steps(co, tris, drf, outer_mask(R, co, vn))
        rep[nm]['border_step_max'] = st; rep[nm]['max_move_slope_deg'] = ang
        wv = np.unique(worst[:10].ravel()); rep[nm]['worst_slope_at'] = co[wv].round(2).tolist()[:6]
        bb = be[np.argsort(-np.abs(drf[be]).max(1))[:6]]
        rep[nm]['worst_step_at'] = [[*co[q[np.argmax(np.abs(drf[q]))]].round(2).tolist(), round(float(np.abs(drf[q]).max()), 3)] for q in bb]
        np.save(os.path.join(dump, f'drf_{nm}.npy'), drf)
        # foot swell before/after at x 43-46: height of the existing and target above the pillar/shelf envelope
        m = (x > 42.5) & (x < 46.5) & (w > 0.99)
        env = smax(smin(D['F'], D['rD'], 1e-3), D['rP'], 1e-3)
        rep[nm]['foot_swell_175'] = float((r - env)[m].max()); rep[nm]['foot_swell_new'] = float((D['T'] - env)[m].max())
        np.savez_compressed(os.path.join(dump, f'fit_{nm}.npz'), ii=ii, new=new, dr=dr, X=X, TH=TH, Tg=Tg, Fg=Fg)
    # crossings: outer moved inwards vs the inner skin under it (gap after the move)
    json.dump(rep, open(out, 'w'), indent=1)
    print(json.dumps(rep, indent=1))


# ------------------------------------------------------------------ gates (no Blender): measured on dumps
def _load(dd, nm):
    co, tris, _ = load_npz(os.path.join(dd, nm + '.npz'))
    return co, tris


def bead_edge(R, bead, x0=30.5, x1=48.6, h=0.25):
    """outer (pillar-side) edge of the left `rear surround` bead: the max-theta vertex per x station"""
    L = bead[bead[:, 1] < -12.0]
    out = []
    for xb in np.arange(x0, x1 + 1e-9, h):
        m = np.abs(L[:, 0] - xb) < 0.09
        if m.sum() < 3:
            continue
        th, _ = R.polar(L[m, 1], L[m, 2]); k = np.argmax(th)
        out.append(L[m][k])
    return np.array(out)


def edge_bow(R, E, xa=31.0, xb=46.5):
    """straightness of the edge: tangential deviation (along the skin, radial part dropped) from its best-fit 3D line
    over x xa-xb (the straight run up to the foot corner)"""
    P = E[(E[:, 0] >= xa) & (E[:, 0] <= xb)]
    c = P.mean(0); v = np.linalg.svd(P - c)[2][0]
    d = (P - c) - ((P - c) @ v)[:, None] * v[None, :]
    d = d[:, 1:]
    u = R.ray(R.polar(P[:, 1], P[:, 2])[0]); dn = (d * u).sum(1)
    dt = d - dn[:, None] * u
    return float(np.linalg.norm(dt, axis=1).max()), float(np.abs(dn).max())


def corner_radius(E, xa=46.0, xb=48.6, span=0.5):
    """smallest circumradius of edge triplets (stations span apart) around the foot corner"""
    P = E[(E[:, 0] >= xa - span) & (E[:, 0] <= xb + span)]
    k = max(1, int(round(span / 0.25))); best = 1e9
    for i in range(k, len(P) - k):
        a, b, c = P[i - k], P[i], P[i + k]
        A = np.linalg.norm(b - c); Bq = np.linalg.norm(a - c); C = np.linalg.norm(a - b)
        ar = np.linalg.norm(np.cross(b - a, c - a)) / 2
        if ar > 1e-9 and xa <= b[0] <= xb:
            best = min(best, A * Bq * C / (4 * ar))
    return float(best)


def foot_metrics(R, co, tris, E, xs):
    """ray height of the outer skin above the ruled fit (straight pillar section from the measured edge to the
    door-frame seat line, then the deck plane), per x station"""
    vn = vertex_normals(co, tris)
    L = (co[:, 1] < -11.5) & (co[:, 0] > xs[0] - 0.2) & (co[:, 0] < xs[-1] + 0.2) & (co[:, 2] > 26)
    th, r = R.polar(co[:, 1], co[:, 2]); u = R.ray(th)
    outer = L & ((-vn[:, 1]) * u[:, 0] + vn[:, 2] * u[:, 1] > 0.35)
    hmax = {}
    for xb in xs:
        m = outer & (np.abs(co[:, 0] - xb) < 0.06)
        x = co[m, 0]; t_ = th[m]; rr = r[m]
        ey = np.interp(x, E[:, 0], E[:, 1]); ez = np.interp(x, E[:, 0], E[:, 2])
        gy, gz = R.guide(x)
        rL, t = R.r_line(x, t_, ey, ez, gy, gz)
        rD = R.r_plane(x, t_)
        sel = (t > 0.1) & (t < 0.95)
        flat = np.maximum(rL, np.minimum(rD, 1e2))
        hmax[float(xb)] = float((rr - flat)[sel].max()) if sel.any() else float('nan')
    return hmax


def folds(co0, co1, tris, deg=4.0, keep_faces=None, min_alt=0.01):
    fn0 = unit(np.cross(co0[tris[:, 1]] - co0[tris[:, 0]], co0[tris[:, 2]] - co0[tris[:, 0]]))
    fn1 = unit(np.cross(co1[tris[:, 1]] - co1[tris[:, 0]], co1[tris[:, 2]] - co1[tris[:, 0]]))
    moved = np.abs(co1 - co0).max(1) > 1e-7
    keep = moved[tris].any(1)
    if keep_faces is not None:
        keep &= keep_faces
    # sliver triangles (min altitude < min_alt) carry no visible shading; their dihedral is noise
    cr = np.linalg.norm(np.cross(co0[tris[:, 1]] - co0[tris[:, 0]], co0[tris[:, 2]] - co0[tris[:, 0]]), axis=1)
    le = np.stack([np.linalg.norm(co0[tris[:, i]] - co0[tris[:, (i + 1) % 3]], axis=1) for i in range(3)], 1).max(1)
    keep &= cr / np.maximum(le, 1e-12) >= min_alt
    fi = np.nonzero(keep)[0]
    e = np.concatenate([np.sort(tris[fi][:, [0, 1]], 1), np.sort(tris[fi][:, [1, 2]], 1), np.sort(tris[fi][:, [2, 0]], 1)])
    f = np.concatenate([fi, fi, fi])
    key = e[:, 0].astype(np.int64) * (len(co0) + 1) + e[:, 1]
    o = np.argsort(key, kind='stable'); key, e, f = key[o], e[o], f[o]
    same = key[1:] == key[:-1]
    a, b = f[:-1][same], f[1:][same]; ee = e[:-1][same]
    d0 = np.degrees(np.arccos(np.clip((fn0[a] * fn0[b]).sum(1), -1, 1)))
    d1 = np.degrees(np.arccos(np.clip((fn1[a] * fn1[b]).sum(1), -1, 1)))
    grow = d1 - d0
    bad = grow > deg
    mid = (co1[ee[bad, 0]] + co1[ee[bad, 1]]) / 2
    return float(grow.max()), int(bad.sum()), mid


def cmd_gates(base, cand, out, folds_json=None):
    R = Region(); lines = []; res = {}
    for tag, dd in (('base', base), ('cand', cand)):
        bead, _ = _load(dd, 'rear_surround')
        E = bead_edge(R, bead)
        co, tris = _load(dd, 'body')
        bow_t, bow_n = edge_bow(R, E)
        hm = foot_metrics(R, co, tris, E, np.arange(43.0, 47.01, 0.25))
        res[tag] = dict(bow=bow_t, bow_radial=bow_n, corner=corner_radius(E), bump=max(hm.values()), kink46=hm[46.0],
                        hmax=hm, edge=E.tolist())
    b, c = res['base'], res['cand']
    def g(name, lim, kb, kc, ok, unit='mm', ctl=True):
        st = 'PASS' if ok(kc) else 'FAIL'
        cs = ('control FAILS as required' if not ok(kb) else 'CONTROL PASSES (gate not discriminating)') if ctl else ''
        lines.append(f'{name:<44} Step176 {kb:7.3f} | new {kc:7.3f} {unit} (lim {lim})  {st}   {cs}')
    g('G-R1c side edge bow (vs best line, x31-46.5)', '<= 0.15', b['bow'], c['bow'], lambda v: v <= 0.15)
    g('G-R1c foot corner radius (bead outer edge)', '<= 0.3', b['corner'], c['corner'], lambda v: v <= 0.3)
    lines.append(f'{"foot bump, max ray height x43-47 (report)":<44} Step176 {b["bump"]:7.3f} | new {c["bump"]:7.3f} mm  '
                 f'not a gate: Step 176 already meets 0.3; replaced by the fold and render gates')
    lines.append(f'{"height at x 46 (report)":<44} Step176 {b["kink46"]:7.3f} | new {c["kink46"]:7.3f} mm  not a gate (control passes)')
    Eb, Ec = np.array(b['edge']), np.array(c['edge'])
    dE = np.linalg.norm(Ec[:, 1:] - np.array([np.interp(Ec[:, 0], Eb[:, 0], Eb[:, k]) for k in (1, 2)]).T, axis=1)
    lines.append(f'{"side edge moved along the skin (pillar width)":<44} max {dE.max():.3f} mm ({dE.max() * 3.16:.1f} cm real) at x {Ec[np.argmax(dE), 0]:.1f}')
    # outline / moves outside the region, all objects
    A0 = np.load(os.path.join(base, 'allco.npz')); A1 = np.load(os.path.join(cand, 'allco.npz'))
    worst, changed, hreg = 0.0, [], 0
    for k in A0.files:
        p0, p1 = A0[k], A1[k]
        if p0.shape != p1.shape:
            changed.append(k + '(topology!)'); continue
        d = np.abs(p1 - p0).max(1)
        if d.max() > 1e-6:
            changed.append(k)
        inr = (p0[:, 0] > 28.5) & (p0[:, 0] < 54.0) & (p0[:, 2] > 23.0) & (np.abs(p0[:, 1]) > 11.0)
        if (~inr).any():
            worst = max(worst, float(d[~inr].max()))
        hreg += int(((d > 1e-6) & (p0[:, 0] >= 54) & (p0[:, 2] >= 27.6)).sum())
    lines.append(f'{"outline: max vertex move outside region":<44} {worst:.4f} mm (<= 0.05) {"PASS" if worst <= 0.05 else "FAIL"}; '
                 f'H region (x>=54, z>=27.6) moved {hreg} {"PASS" if hreg == 0 else "FAIL"}; objects changed: {changed}')
    co0, tris = _load(base, 'body'); co1, _ = _load(cand, 'body')
    f0 = np.cross(co0[tris[:, 1]] - co0[tris[:, 0]], co0[tris[:, 2]] - co0[tris[:, 0]])
    f1 = np.cross(co1[tris[:, 1]] - co1[tris[:, 0]], co1[tris[:, 2]] - co1[tris[:, 0]])
    inv = int(((f0 * f1).sum(1) < 0).sum())
    lines.append(f'{"inverted faces (body)":<44} {inv} {"PASS" if inv == 0 else "FAIL"}')
    vn0 = vertex_normals(co0, tris); outer = outer_mask(R, co0, vn0)
    E = np.array(c['edge']); Em = np.concatenate([E, E * [1, -1, 1]])
    gmax, nf, mid = folds(co0, co1, tris, keep_faces=outer[tris].all(1))
    _, dE = nearest(mid, Em, 300) if nf else (None, np.zeros(0))
    nfo = int((dE > 1.0).sum()); n06 = int((dE > 0.6).sum())
    lines.append(f'{"new folds on the outer skin (growth > 4 deg)":<44} {nfo} edges > 1.0 mm from the window edge {"PASS" if nfo == 0 else "FAIL"} '
                 f'({n06} > 0.6 mm; {nf - n06} within 0.6 mm = the crisp edge); max growth {gmax:.1f} deg; sliver faces (altitude < 0.01 mm) ignored')
    res['folds'] = dict(out_1mm=nfo, out_06mm=n06, band=nf - n06, gmax=gmax)
    mid = mid[dE > 1.0] if nf else mid; nf = nfo
    if folds_json:
        json.dump(dict(folds=dict(body=dict(added=nf, where=np.round(mid[np.linspace(0, len(mid) - 1, min(len(mid), 300)).astype(int)], 3).tolist() if nf else []))),
                  open(folds_json, 'w'))
    # seal / glass fit: distance of bead and tub vertices to the body skin, before vs after
    for nm in ('rear_surround', 'tub'):
        p0, _ = _load(base, nm); p1, _ = _load(cand, nm)
        box = (p0[:, 0] > 29) & (p0[:, 0] < 49) & (np.abs(p0[:, 1]) > 12)
        bb = (co0[:, 0] > 28) & (co0[:, 0] < 50) & (np.abs(co0[:, 1]) > 11) & (co0[:, 2] > 30)
        lo, hi = p0[box].min(0) - 0.5, p0[box].max(0) + 0.5
        bb &= (co0 > lo).all(1) & (co0 < hi).all(1)
        _, d0 = nearest(p0[box], co0[bb], 300); _, d1 = nearest(p1[box], co1[bb], 300)
        near = d0 < 0.3
        dd = d1[near] - d0[near]
        okc = np.abs(dd).max() <= 0.05 and d1[near].min() >= d0[near].min() - 1e-4
        lines.append(f'{"fit " + nm + " to body (verts within 0.3)":<44} n {int(near.sum())}, change in clearance {dd.min():+.3f} .. {dd.max():+.3f} mm, '
                     f'min clearance {d0[near].min():.3f} -> {d1[near].min():.3f} (|change| <= 0.05 and min not below base: {"PASS" if okc else "FAIL"})')
    same = []
    for k in ('bumper_rear_skin', 'strip_rear', 'exhaust'):
        if k in A0.files:
            same.append(f'{k} {"=" if A0[k].shape == A1[k].shape and np.array_equal(A0[k], A1[k]) else "DIFFERS"}')
    apr = (A0['body'][:, 0] >= 66) & (A0['body'][:, 2] < 14)
    same.append(f'body apron (x>=66, z<14, {int(apr.sum())} v) {"=" if np.array_equal(A0["body"][apr], A1["body"][apr]) else "DIFFERS"}')
    lines.append(f'{"untouched (B / exhaust) vs base":<44} ' + ', '.join(same) + (' PASS' if 'DIFFERS' not in ' '.join(same) else ' FAIL'))
    txt = '\n'.join(lines)
    print(txt)
    json.dump(res, open(out.replace('.txt', '.json'), 'w'), indent=1, default=float)
    open(out, 'w').write(txt + '\n')


RG_PATCH = {'photo-rear-right': (864, 140, 905, 290), 'photo-rear-left-2': (770, 235, 818, 370)}


def cmd_rgate(rnd, base, tags, lim=3.0):
    """render gate on the pillar patch (between the window edge and the door frame, in the photo-registered beauty
    renders `paint2.py shots`): the change against BASE, blurred 1 px, minus a cubic fit (smooth shading change), 99.5th
    percentile of |residual| in 8-bit grey levels; a fold line across the patch shows as a residual line"""
    from PIL import Image, ImageFilter
    def lum(t, cam, b):
        im = Image.open(os.path.join(rnd, f'{t}_{cam}.png')).convert('L').filter(ImageFilter.GaussianBlur(1.0))
        return np.asarray(im, float)[b[1]:b[3], b[0]:b[2]]
    out = []
    for cam, b in RG_PATCH.items():
        for t in tags:
            d = lum(t, cam, b) - lum(base, cam, b); H, W = d.shape; yy, xx = np.mgrid[0:H, 0:W]; u, v = xx / W - .5, yy / H - .5
            A = np.stack([u ** i * v ** j for i in range(4) for j in range(4 - i)], -1).reshape(-1, 10)
            r = d.ravel() - A @ np.linalg.lstsq(A, d.ravel(), rcond=None)[0]
            q = float(np.percentile(np.abs(r), 99.5))
            out.append(f'render gate {cam:<18} {t:<6} {q:5.2f} grey levels (<= {lim}) {"PASS" if q <= lim else "FAIL"}')
    print('\n'.join(out))


def band_ridge(pj, png, cam, thr=150.0):
    """height z of the shoulder band's centre line per x station (x 37-53, 0.5 mm): the render's grey level at the
    visible left-quarter vertices binned to (x, z), the longest run >= thr in z, its centre"""
    from PIL import Image
    D = np.load(pj); uv, vis, (W, H), co = D[cam + '_uv'], D[cam + '_vis'], D[cam + '_res'], D['co']
    im = np.asarray(Image.open(png).convert('L'), float)
    u = (uv[:, 0] * W).astype(int); v = ((1 - uv[:, 1]) * H).astype(int)
    ok = vis & (u >= 0) & (u < W) & (v >= 0) & (v < H) & (co[:, 1] < -24)
    lum = im[np.clip(v, 0, H - 1), np.clip(u, 0, W - 1)]
    xs = np.arange(37.0, 53.01, 0.5); zb = np.arange(25.0, 31.0, 0.125); out = []
    for x0 in xs:
        row = np.array([lum[ok & (np.abs(co[:, 0] - x0) < 0.3) & (np.abs(co[:, 2] - z0) < 0.125)].mean()
                        if (ok & (np.abs(co[:, 0] - x0) < 0.3) & (np.abs(co[:, 2] - z0) < 0.125)).any() else np.nan for z0 in zb])
        m = ~np.isnan(row); b = np.interp(zb, zb[m], row[m]) >= thr
        best, j = (0, 0, 0), 0
        while j < len(b):
            if b[j]:
                k = j
                while k < len(b) and b[k]:
                    k += 1
                best = max(best, (k - j, j, k - 1)); j = k
            else:
                j += 1
        out.append(0.5 * (zb[best[1]] + zb[best[2]]) if best[0] else np.nan)
    return xs, np.array(out)


def cmd_bgate(pj, rnd, base, tags, lim=0.3):
    """band gate: the shoulder band's centre line between the rear door shut and x 53 (band_ridge) must depart from its
    best quadratic in x by <= lim mm in the left photo cameras; BASE (Step 177) is the control and must fail"""
    out = []
    for cam in BAND_CAMS:
        for t in [base] + list(tags):
            xs, c = band_ridge(pj, os.path.join(rnd, f'{t}_{cam}.png'), cam); m = ~np.isnan(c)
            d = float(np.abs(c[m] - np.polyval(np.polyfit(xs[m], c[m], 2), xs[m])).max()) if m.sum() > 5 else 9.9
            st = 'PASS' if d <= lim and m.all() else 'FAIL'
            ctl = '' if t != base else ('control FAILS as required' if st == 'FAIL' else 'CONTROL PASSES')
            out.append(f'band gate {cam:<24} {t:<6} ridge departure {d:.2f} mm (<= {lim}), stations {int(m.sum())}/{len(m)} {st} {ctl}')
    print('\n'.join(out))

# ------------------------------------------------------------------ the quarter's shoulder (rear door shut to x 54)
def _bt(t, t0, h, n):
    """cubic B-spline basis matrix in one variable"""
    i, w = bsp((t - t0) / h, n)
    B = np.zeros((len(t), n)); np.add.at(B, (np.repeat(np.arange(len(t)), 4), i.ravel()), w.ravel())
    return B


def _fit1(B, cols, f, lam):
    """least squares for f = sum_k cols[k] * (B @ c_k) with second-difference penalties"""
    n = B.shape[1]; A = np.concatenate([B * c[:, None] for c in cols], 1)
    D = np.zeros((n - 2, n)); D[np.arange(n - 2), np.arange(n - 2)] = 1; D[np.arange(n - 2), np.arange(1, n - 1)] = -2; D[np.arange(n - 2), np.arange(2, n)] = 1
    P = np.zeros((len(cols) * (n - 2), len(cols) * n))
    for k in range(len(cols)):
        P[k * (n - 2):(k + 1) * (n - 2), k * n:(k + 1) * n] = D * lam
    c = np.linalg.lstsq(np.concatenate([A, P]), np.concatenate([f, np.zeros(len(P))]), rcond=None)[0]
    return [c[k * n:(k + 1) * n] for k in range(len(cols))]


def quarter_side(R, cur, om, side, fit=None):
    """New positions for the quarter's shoulder (outer skin, x0(z) < x < 54, waist to the pillar foot): the move is
    (feature-aligned blend - plain blend) of the shut and x 54 sections, so the reflection band runs as one line from
    the shut to x 54. Returns idx, new positions (world), unit normals of the aligned blend, their weight (0 above the
    waist fade z_hi: normals are carried with the geometry), info, the fitted sections."""
    q = R.c['quarter']
    yl = -cur[:, 1] * side; x, z = cur[:, 0], cur[:, 2]
    th, r = R.polar(yl, z)
    pool = om & (yl < -20) & (x > 34.5) & (x < 56.0) & (z > q['z_lo'][0] - 0.5) & (z < q['z_top'])
    ii = np.nonzero(pool)[0]; X, TH, RR, Z = x[ii], th[ii], r[ii], z[ii]
    x1 = q['x1']; t0, t1, ht = q['th_range'][0], q['th_range'][1], q['th_knot']
    nk = int(np.ceil((t1 - t0) / ht)) + 3
    X0 = np.interp(Z, q['x0_z'], q['x0_x'])
    if fit is None:                     # the sections are fitted on the left side and used for both (mirror)
        s1 = (X > x1 - q['win1']) & (X < x1 + q['win1'])
        dx = X[s1] - x1; B1 = _bt(TH[s1], t0, ht, nk)
        cR1, cS1, _ = _fit1(B1, [np.ones(s1.sum()), dx, dx * dx], RR[s1], q['lam'])
        s0 = (X > X0) & (X < X0 + q['win0'])
        d0 = X[s0] - X0[s0]; B0 = _bt(TH[s0], t0, ht, nk)
        cR0, _ = _fit1(B0, [np.ones(s0.sum()), d0], RR[s0], q['lam'])
        fit = (cR1, cS1, cR0)
    cR1, cS1, cR0 = fit

    ta, tb = q['th_warp']; tf0, tf1 = q['th_band']

    def T(xv, tv, zv, aligned=True):
        # feature-aligned blend: the band's angle moves from tf0 (door shut) to tf1 (x 54) with u(x); each end section is
        # sampled through a smooth monotone angle map that carries the band to its own angle, so the band runs as one line
        xa = np.interp(zv, q['x0_z'], q['x0_x']); L = x1 - xa; sv = np.clip((xv - xa) / L, 0, 1); u = sv * sv * (3 - 2 * sv)
        # the band's angle runs along x linearly plus one sine term that cancels the skin's own S (the step at x 42-47)
        tf = tf0 + (tf1 - tf0) * (sv + q['band_s'] * np.sin(2 * np.pi * sv)) if aligned else None
        h = lambda t: np.sin(np.pi * np.clip((t - ta) / (tb - ta), 0, 1)) ** 2   # zero value and slope at both ends
        if aligned:
            hf = h(tf); m0 = tv + (tf0 - tf) / hf * h(tv); m1 = tv + (tf1 - tf) / hf * h(tv)
        else:
            m0 = m1 = tv
        B0 = _bt(m0, t0, ht, nk); B1 = _bt(m1, t0, ht, nk)
        return (1 - u) * (B0 @ cR0) + u * (B1 @ cR1) + (sv ** 3 - sv ** 2) * L * (B1 @ cS1)
    zone = (X > X0) & (X < x1) & (Z > q['z_lo'][0]) & (TH > ta)
    k = np.nonzero(zone)[0]; xk, tk, zk = X[k], TH[k], Z[k]
    Tk = T(xk, tk, zk); Tp = T(xk, tk, zk, False)
    wa = sstep(*q['z_lo'], zk) * sstep(X0[k], X0[k] + q['x0_fade'], xk) * sstep(x1, x1 - q['x1_fade'], xk)
    w = wa * sstep(*q['z_hi'], zk)
    # the band shift (aligned - plain) vanishes by itself above th_warp[0]; the plain fair blend replaces the skin only
    # below z_hi, so the stiff sections' fit error at the pillar foot never reaches the skin
    dr = wa * (Tk - Tp) + w * (Tp - RR[k])
    u = R.ray(tk)
    ny = yl[ii[k]] + u[:, 0] * dr; nz = zk + u[:, 1] * dr
    new = cur[ii[k]].copy(); new[:, 1] = -ny * side; new[:, 2] = nz
    # analytic normal of the target surface (x, theta) -> (x, y0 - r sin, z0 + r cos)
    e = 1e-3
    rx = (T(xk + e, tk, zk) - T(xk - e, tk, zk)) / (2 * e)
    zt = R.z0 + Tk * np.cos(tk)
    rt = (T(xk, tk + e, zt) - T(xk, tk - e, zt)) / (2 * e)
    Px = np.stack([np.ones_like(xk), -rx * np.sin(tk), rx * np.cos(tk)], 1)
    Pt = np.stack([np.zeros_like(xk), -(rt * np.sin(tk) + Tk * np.cos(tk)), rt * np.cos(tk) - Tk * np.sin(tk)], 1)
    nn = unit(np.cross(Px, Pt))
    sg = np.sign(nn[:, 1] * u[:, 0] + nn[:, 2] * u[:, 1]); nn *= sg[:, None]
    nn[:, 1] *= -side
    return ii[k], new, nn, w, dict(pts=int(len(k)), dr_min=float(dr.min()), dr_max=float(dr.max())), fit


# ------------------------------------------------------------------ Blender
def mesh_arrays(me):
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    nf = len(me.polygons); ls = np.empty(nf, int); lt = np.empty(nf, int)
    me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt)
    lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
    return co, ls, lt, lv


def tris_of(ls, lt, lv):
    out = []
    for k in range(3, int(lt.max()) + 1):
        q = lt == k
        for j in range(1, k - 1):
            out.append(np.stack([lv[ls[q]], lv[ls[q] + j], lv[ls[q] + j + 1]], 1))
    return np.concatenate(out)


def corner_normals(me):
    cn = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); return cn.reshape(-1, 3).astype(float)


def write_moved(me, co_new, wv, keep_custom, nov=None, wn=None):
    """Write positions. Corners of moved vertices get the true geometry normal where the move is real (weight wv times
    |move| / 0.05 mm); elsewhere the old custom normal is carried along by the change of the geometry normal, so a
    hair-thin move does not swap the old shading for the facet shading."""
    if not keep_custom:
        me.vertices.foreach_set('co', co_new.astype(np.float32).ravel()); me.update()
        return 0
    NL = len(me.loops)
    co0 = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co0); co0 = co0.reshape(-1, 3)
    cn0 = corner_normals(me)
    me.normals_split_custom_set([(0.0, 0.0, 0.0)] * NL); me.update()
    an0 = corner_normals(me)
    me.vertices.foreach_set('co', co_new.astype(np.float32).ravel()); me.update()
    an1 = corner_normals(me)
    lv = np.empty(NL, int); me.loops.foreach_get('vertex_index', lv)
    mv = np.linalg.norm(co_new - co0, axis=1)
    a = (np.clip(wv, 0, 1) * np.clip(mv / 0.05, 0, 1))[lv][:, None]
    cn = unit(a * an1 + (1 - a) * unit(cn0 + an1 - an0))
    if nov is not None:
        b = np.clip(wn, 0, 1)[lv][:, None]
        cn = unit(b * nov[lv] + (1 - b) * cn)
    me.normals_split_custom_set(cn.tolist()); me.update()
    return int((a[:, 0] > 0).sum())


def build_all(cfg_variant='cand'):
    import bpy
    R = Region()
    rep = {}
    body = bpy.data.objects['body']; me = body.data
    assert np.allclose(np.array(body.matrix_world), np.eye(4))
    co, ls, lt, lv = mesh_arrays(me)
    tris = tris_of(ls, lt, lv); vn = vertex_normals(co, tris)
    new = co.copy(); wv = np.zeros(len(co)); drall = np.zeros(len(co))
    for side in (-1, 1):
        drf, newc, D, ii = full_field(R, co, vn, side)
        m = np.abs(drf) > 1e-7
        new[m] = newc[m]; wv = np.maximum(wv, D['wf'] * (np.abs(drf) > 1e-7)); drall[m] = drf[m]
        rep['radial_%s' % ('L' if side < 0 else 'R')] = dict(D['info'], moved_all=int(m.sum()))
    # edge shift (window wall, lip, bead, recess) towards the straight chord
    e = R.c['edge']
    def shift(cw, pool, band_in=e['band_in'], band_fade=e['band_fade']):
        sh = np.zeros_like(cw); we = np.zeros(len(cw))
        for side in (-1, 1):
            i, dy, dz = edge_shift_side(R, cw, pool & ((cw[:, 1] * side) > 0), side, e['band_out'], band_in, band_fade)
            sh[i, 1] += -dy * side
            sh[i, 2] += dz
            we[i] = np.maximum(we[i], (np.abs(dy) + np.abs(dz)) > 1e-6)
        return sh, we
    sh, we = shift(new, np.ones(len(co), bool))
    new = new + sh; wv = np.maximum(wv, we)
    # thin channels (rear door shut, belt seat under the frame corner): where a face would flip, its non-outer
    # vertices and their one-ring keep their place (repeat until none flips)
    om = outer_mask(R, co, vn)
    # the hidden side of the shell (inner skin, window wall, channel walls): its move is relaxed (Jacobi, outer skin and
    # unmoved far vertices held) so the copied moves do not shear thin features
    ed = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    box = (co[:, 0] > 28.5) & (co[:, 0] < 53.9) & (co[:, 2] > 23.0)
    ed = ed[box[ed[:, 0]] & box[ed[:, 1]]]
    Dm = new - co
    # fair the outer-skin move itself (Jacobi on the displacement; the window-edge line and every unmoved vertex held)
    # so the blend of radial field, edge shift and fades leaves no kink lines across the pillar
    fs = R.c.get('disp_fair', {})
    if fs.get('iter', 0):
        # distance to the window edge as built: the bead's outer edge (incl. the foot corner), moved by the same edge shift
        so = bpy.data.objects['rear surround']; Ms = np.array(so.matrix_world)
        sc_, _, _, _ = mesh_arrays(so.data); sc_ = sc_ @ Ms[:3, :3].T + Ms[:3, 3]
        Eb = bead_edge(R, sc_, h=0.05)
        Eb = np.concatenate([Eb, Eb * [1, -1, 1]])
        Eb = Eb + shift(Eb, np.ones(len(Eb), bool))[0]
        dedge = np.full(len(co), 99.0)
        cand_ = np.nonzero(box & (co[:, 0] < 49.5) & (np.abs(co[:, 1]) > 15) & (co[:, 2] > 30))[0]
        dedge[cand_] = nearest(new[cand_], Eb, 2000)[1]
        mv0 = np.abs(Dm).max(1) > 1e-7
        grow = mv0.copy()
        for _ in range(int(fs.get('grow', 6))):
            grow[ed[grow[ed[:, 0]], 1]] = True; grow[ed[grow[ed[:, 1]], 0]] = True
        fr = grow & om & (dedge > fs.get('hold_edge', 0.3)) & box & ~((co[:, 0] >= 54) & (co[:, 2] >= 27.6))
        oe = ed[om[ed[:, 0]] & om[ed[:, 1]]]
        dg = np.zeros(len(co)); np.add.at(dg, oe[:, 0], 1); np.add.at(dg, oe[:, 1], 1)
        D0 = Dm.copy()
        for _ in range(int(fs['iter'])):
            acc = np.zeros_like(Dm); np.add.at(acc, oe[:, 0], Dm[oe[:, 1]]); np.add.at(acc, oe[:, 1], Dm[oe[:, 0]])
            Dm[fr] = 0.5 * Dm[fr] + 0.5 * acc[fr] / np.maximum(dg[fr], 1)[:, None]
        # full fairing away from the edge; the window-foot corner (bead turning inboard) keeps its built move
        wb = sstep(fs['hold_edge'], fs['blend_to'], dedge) * (1 - sstep(*fs['corner_x'], co[:, 0]) * sstep(fs['corner_d'], fs['hold_edge'], dedge))
        Dm = D0 + (Dm - D0) * wb[:, None]
        Dm[np.abs(Dm).max(1) < 1e-6] = 0
        new = co + Dm
        wv[fr] = np.maximum(wv[fr], (np.abs(Dm[fr]).max(1) > 1e-7) * 1.0)
        rep['disp_fair'] = dict(free=int(fr.sum()), moved_after=int((np.abs(Dm).max(1) > 1e-7).sum()))
    # the quarter's shoulder: one fair band from the rear door shut to x 54 (positions and shading normals)
    nov = np.zeros((len(co), 3)); wn = np.zeros(len(co))
    if R.c.get('quarter', {}).get('on', 0):
        rep['quarter'] = {}
        qfit = None
        for side in (-1, 1):
            iq, pq, nq, wq, inf, qfit = quarter_side(R, new, om, side, qfit)
            new[iq] = pq; nov[iq] = nq; wn[iq] = wq
            rep['quarter']['L' if side < 0 else 'R'] = inf
        Dm = new - co
    moved = np.abs(Dm).max(1) > 1e-7
    near = moved.copy()
    for _ in range(3):
        near[ed[near[ed[:, 0]], 1]] = True; near[ed[near[ed[:, 1]], 0]] = True
    free = near & ~om
    deg = np.zeros(len(co)); np.add.at(deg, ed[:, 0], 1); np.add.at(deg, ed[:, 1], 1)
    for _ in range(int(R.c['follow'].get('relax_iter', 40))):
        acc = np.zeros_like(Dm); np.add.at(acc, ed[:, 0], Dm[ed[:, 1]]); np.add.at(acc, ed[:, 1], Dm[ed[:, 0]])
        Dm[free] = 0.5 * Dm[free] + 0.5 * acc[free] / np.maximum(deg[free], 1)[:, None]
    new = co + Dm
    wv[free] = np.maximum(wv[free], (np.abs(Dm[free]).max(1) > 1e-7) * 1.0)
    f0 = np.cross(co[tris[:, 1]] - co[tris[:, 0]], co[tris[:, 2]] - co[tris[:, 0]])
    ed = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    rep['flip_repair'] = []
    for it in range(8):
        f1 = np.cross(new[tris[:, 1]] - new[tris[:, 0]], new[tris[:, 2]] - new[tris[:, 0]])
        bad = (f0 * f1).sum(1) <= 0
        bad &= (np.abs(new - co).max(1) > 1e-7)[tris].any(1)
        rep['flip_repair'].append(int(bad.sum()))
        if not bad.any():
            break
        v = np.zeros(len(co), bool); v[tris[bad].ravel()] = True
        ring = v.copy(); ring[ed[v[ed[:, 0]], 1]] = True; ring[ed[v[ed[:, 1]], 0]] = True
        fix = ring & (~om | v)
        new[fix] = co[fix]; wv[fix] = 0
    # inverted faces
    f0 = np.cross(co[tris[:, 1]] - co[tris[:, 0]], co[tris[:, 2]] - co[tris[:, 0]])
    f1 = np.cross(new[tris[:, 1]] - new[tris[:, 0]], new[tris[:, 2]] - new[tris[:, 0]])
    aff = (np.abs(new - co).max(1) > 1e-7)[tris].any(1)
    cosang = (f0 * f1).sum(1) / np.maximum(np.linalg.norm(f0, axis=1) * np.linalg.norm(f1, axis=1), 1e-30)
    rep['body'] = dict(moved=int((np.abs(new - co).max(1) > 1e-7).sum()), faces_affected=int(aff.sum()),
                       inverted=int((cosang[aff] < 0).sum()), max_face_turn_deg=float(np.degrees(np.arccos(np.clip(cosang[aff].min(), -1, 1)))),
                       edge_shift_max=float(np.linalg.norm(sh, axis=1).max()), x_max_moved=float(co[np.abs(new - co).max(1) > 1e-7, 0].max()),
                       inverted_at=np.round((co[tris[aff & (cosang < 0)]].mean(1))[:40], 2).tolist(),
                       moved_in_H_region=int(((np.abs(new - co).max(1) > 1e-7) & (co[:, 0] >= 54) & (co[:, 2] >= 27.6)).sum()))
    rep['body']['custom_corners_reset'] = write_moved(me, new, wv, me.has_custom_normals, nov, wn)
    for nm in ('rear surround', 'tub'):
        o = bpy.data.objects.get(nm)
        if o is None: continue
        M = np.array(o.matrix_world); Mi = np.linalg.inv(M)
        c, _, _, _ = mesh_arrays(o.data); cw = c @ M[:3, :3].T + M[:3, 3]
        if nm == 'tub':
            # the glass recess only follows at its wall under the bead; the glass field stays
            s2, w2 = shift(cw, np.ones(len(cw), bool), e['tub_band_in'], e['tub_band_fade'])
            # its hidden flange under the pillar (outboard of the edge) travels with the nearest moved body vertex
            Db = new - co; mvb = np.nonzero((np.abs(Db).max(1) > 1e-6) & (co[:, 2] > 29.0))[0]
            for side in (-1, 1):
                yl = -cw[:, 1] * side
                ey, ez = R.edge_skin(cw[:, 0]); thE = R.polar(ey, ez)[0]
                cand = np.nonzero((yl < -12.0) & (cw[:, 0] > 29.5) & (cw[:, 0] < 53.9) & (R.polar(yl, cw[:, 2])[0] > thE + 0.01))[0]
                src = mvb[(-co[mvb, 1] * side) < -11.5]
                if len(cand) and len(src):
                    j, dist = nearest(cw[cand], co[src], 300)
                    fw = sstep(0.6, 0.3, dist)[:, None]
                    s2[cand] = s2[cand] * (1 - fw) + Db[src[j]] * fw
                    w2[cand] = np.maximum(w2[cand], fw[:, 0])
        else:
            s2, w2 = shift(cw, np.ones(len(cw), bool))
        nw = cw + s2
        nl = nw @ Mi[:3, :3].T + Mi[:3, 3]
        rep[nm] = dict(moved=int((np.abs(s2).max(1) > 1e-7).sum()), shift_max=float(np.linalg.norm(s2, axis=1).max()))
        rep[nm]['custom_corners_reset'] = write_moved(o.data, nl, w2, o.data.has_custom_normals)
    return rep


def cmd_dump(outdir):
    """world coordinates of every mesh object (allco.npz) and full meshes of body, rear surround and tub"""
    import bpy
    os.makedirs(outdir, exist_ok=True)
    allco = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not len(o.data.vertices):
            continue
        M = np.array(o.matrix_world)
        co, ls, lt, lv = mesh_arrays(o.data); w = co @ M[:3, :3].T + M[:3, 3]
        allco[o.name] = w.astype(np.float32)
        if o.name in ('body', 'rear surround', 'tub'):
            np.savez_compressed(os.path.join(outdir, o.name.replace(' ', '_') + '.npz'), co=w, ls=ls, lt=lt, lv=lv)
    np.savez_compressed(os.path.join(outdir, 'allco.npz'), **allco)


BAND_CAMS = ('photo-rear-left-2', 'photo-rear-left-refined')


def cmd_proj(out, cams=BAND_CAMS):
    """image position and visibility (ray cast from the camera) of the left quarter's skin vertices (x 34-56, z 20-33)
    in the photo cameras, for the band gate"""
    import bpy
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import paint2
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    S = bpy.context.scene; o = bpy.data.objects['body']; M = np.array(o.matrix_world)
    co, _, _, _ = mesh_arrays(o.data); W = co @ M[:3, :3].T + M[:3, 3]
    sel = np.nonzero((W[:, 0] > 34) & (W[:, 0] < 56) & (W[:, 2] > 20) & (W[:, 2] < 33) & (W[:, 1] < -23))[0]
    res = {'co': W[sel]}
    for c in cams:
        paint2.camera(c); bpy.context.view_layer.update(); cam = S.camera; L = cam.matrix_world.translation.copy()
        dg = bpy.context.evaluated_depsgraph_get(); uv = np.zeros((len(sel), 3)); vis = np.zeros(len(sel), bool)
        for k, i in enumerate(sel):
            p = Vector(W[i]); uv[k] = world_to_camera_view(S, cam, p); d = p - L; dist = d.length
            vis[k] = not S.ray_cast(dg, L, d / dist, distance=dist - 0.02)[0]
        res[c + '_uv'] = uv; res[c + '_vis'] = vis; res[c + '_res'] = np.array([S.render.resolution_x, S.render.resolution_y])
    np.savez(out, **res)

def cmd_views(outdir, tag):
    """the study's timeline cameras (one render per marker), scene render settings, clip 1-2000"""
    import bpy
    S = bpy.context.scene; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    os.makedirs(outdir, exist_ok=True)
    for m in sorted(S.timeline_markers, key=lambda m: m.frame):
        if not m.camera:
            continue
        S.frame_set(m.frame); S.camera = m.camera
        m.camera.data.clip_start, m.camera.data.clip_end = 1.0, 2000.0
        S.render.filepath = os.path.join(outdir, '%s_view%d.png' % (tag, m.frame)); bpy.ops.render.render(write_still=True)


if __name__ == '__main__' and 'bpy' in sys.modules:
    import bpy
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'build':
        rep = build_all(a[2] if len(a) > 2 and not a[2].startswith('--') else 'cand')
        print(json.dumps(rep, indent=1))
        if '--report' in a:
            json.dump(rep, open(a[a.index('--report') + 1], 'w'), indent=1)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=True)
        print('saved', a[1])
    elif a[0] == 'dump':
        cmd_dump(a[1])
    elif a[0] == 'views':
        cmd_views(a[1], a[2])
    elif a[0] == 'proj':
        cmd_proj(a[1])


if __name__ == '__main__' and 'bpy' not in sys.modules:
    a = sys.argv[1:]
    if a[0] == 'fit':
        cmd_fit(a[1], a[2])
    elif a[0] == 'gates':
        cmd_gates(a[1], a[2], a[3], a[4] if len(a) > 4 else None)
    elif a[0] == 'rgate':
        cmd_rgate(a[1], a[2], a[3:])
    elif a[0] == 'bgate':
        cmd_bgate(a[1], a[2], a[3], a[4:])
