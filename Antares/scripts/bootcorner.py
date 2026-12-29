"""Boot corner facet and lid lip (R63 BOOT preview 5, T7 and T8), run after bootedge.py and bootfacet.py.

    Blender -b IN.blend --python-exit-code 1 -P bootcorner.py -- build OUT.blend [VARIANT] [--report OUT.json]
    Blender -b IN.blend --python-exit-code 1 -P bootcorner.py -- verify [VARIANT] [--report OUT.json] [--dump X.npz]

The owner's boot photos (P3, P5) show a flat dark facet above each lamp: its upper boundary is a convex line running
diagonally from the shut top (at the lid-edge height) down to the lamp collar's top outer corner, and the quarter top
rolls over it. On each side the corner is a true planar cut: one plane through the shut top A and the collar's top
outer corner C (numbers in agents/ref/bootcorner.json; tilt about A-C from ref projected normal to A-C). Every body
vertex outside the plane is put on it (the body is intersected with the half-space) and the facet boundary is rounded
convexly by a smooth min of half-width k_round (narrowing to k_min at the collar, so the facet meets the fixed collar
with no rounding into it). The plane passes through C, so the cut is 0 at the collar: no step, no knot. A sits just
outside the shut-top round so the plane does not cut at the shut (the lid, shut, seam_core and shut_gap stay; a_fade).

The outer skin moves along N (horizontally near the collar, ring_z, so the wall's bottom ring does not drop below the
ledge); the ring of sliver faces lying flat over the collar ledge takes the linear move ring_lam * phi (affine, no
flip, < 0.01 mm proud); the inner skin follows the table cut blurred by inner_blur, faded out over shell_depth and in
from the collar (foot_in) and the shut (a_in). The wall gate compares the new wall with Step 169's along the same
normal: no sampled outer vertex thinner than min(Step 169, wall_min) - wall_tol.

Lip (T8): the rear-facing outer skin of the lid face bulges out along +x by a Gaussian ridge (lip: h, s) centred dz
below the face top, faded out before the shuts: a second highlight line under the edge. Outward only.
Preview 7: the lip centreline is a least-squares even polynomial in y (lip.fit: |y| range, degree/2) fitted to the face
top and extended to the shuts, so there is no section-vertex bend at the centre and no flick at a shut.

Gates: audit as bootedge.py (inverted, degenerate, folds, overlaps with tub and lamp lenses); wall; flatness (RMS of
the new height over the plane at the facet's interior outer vertices <= flat_tol); concavity (the concave curvature
the cut adds, second difference at stride conc_h on every u and v slice of the moved cells, <= conc_tol); dent (the
concavity gain over Step 169 under the concave majorant <= dent_tol); lip (height >= h_min); lip fairness (the built
crest per y bin within lip.straight tol of its own even fair curve); face angle (the built facet's least-squares
normal elevation within face_angle[0] +- face_angle[1] deg: the target is the lid rear face's elevation at the shut,
which the photos P3/P5 show equally dark as the facet). Controls (never shipped):
ctl_dish (the rejected preview 4 soft cut, p4_dish: must fail concavity), ctl_offset (the plane ctl_offset mm inside:
a step at the collar, must fail dent), ctl_dent (a 0.12 mm dent pressed in), ctl_flip (30 moved faces inverted),
ctl_wall (only the outer skin moved, twice as deep: the wall thins), ctl_nolip (no lip), ctl_lip170 (Step 170's
Gaussian-smoothed lip: must fail fairness), ctl_face170 (Step 170's tilt ctl_face_tilt: must fail face angle).
"""
import json
import sys
from pathlib import Path

import numpy as np
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bootedge as BE  # noqa: E402  (helpers, audit)

CFG = json.loads((HERE.parent / 'agents' / 'ref' / 'bootcorner.json').read_text())
P = CFG['design']
SQ = np.sqrt(0.5)


def ucm(x, y):
    h = []
    for i in range(len(x)):
        while len(h) >= 2:
            i0, i1 = h[-2], h[-1]
            if (y[i1] - y[i0]) * (x[i] - x[i0]) <= (y[i] - y[i0]) * (x[i1] - x[i0]):
                h.pop()
            else:
                break
        h.append(i)
    return np.interp(x, x[h], y[h])


def frame(s, variant='cand'):
    """side s: hip line start A, along-hip axis U, across axis V (outboard-forward) and the plane normal N (out of
    the body), all 3-D (y mirrored for s = -1). Plane mode: U along A-C, N = ref projected normal to U, turned by
    tilt_deg about U; A is shifted by -offset N (ctl_offset: the plane 0.2 mm inside, a step at the collar)"""
    m = np.array([1.0, s, 1.0])
    A = np.array(P['A']) * m
    if P.get('mode') == 'plane':
        C = np.array(P['C']) * m; U = (C - A) / np.linalg.norm(C - A)
        r = np.array(P['ref'], float) * m; e1 = r - (r @ U) * U; e1 /= np.linalg.norm(e1)
        e2 = np.cross(U, e1)
        t = np.radians((P['ctl_face_tilt'] if variant == 'ctl_face170' else P['tilt_deg']) * s)
        N = np.cos(t) * e1 + np.sin(t) * e2
        A = A - (P['ctl_offset'] if variant == 'ctl_offset' else P['offset']) * N
    else:
        B = np.array(P['B']) * m; n = np.array(P['n'], float) * m
        U = (B - A) / np.linalg.norm(B - A)
        N = n - (n @ U) * U; N /= np.linalg.norm(N)
    V = np.cross(N, U)
    if V @ np.array([-1.0, s, 0.0]) < 0:
        V = -V
    return A, U, V, N


def table(s, bvh_body, bvh_seam, variant):
    """outer skin as height h(u, v) over the hip plane along N (rays cast along -N)"""
    A, U, V, N = frame(s, variant)
    us = np.round(np.arange(P['u0'], P['u1'] + 1e-9, P['du']), 6)
    vs = np.round(np.arange(P['v0'], P['v1'] + 1e-9, P['dv']), 6)
    H = np.full((len(us), len(vs)), np.nan); K = np.zeros(H.shape, int)
    X = np.zeros(H.shape + (3,))
    dn = Vector((-N).tolist())
    for i, u in enumerate(us):
        for j, v in enumerate(vs):
            o = A + u * U + v * V + 8.0 * N
            hb = bvh_body.ray_cast(Vector(o.tolist()), dn, 16.0)
            hs = bvh_seam.ray_cast(Vector(o.tolist()), dn, 16.0)
            if hb[0] is not None:
                H[i, j] = 8.0 - hb[3]; X[i, j] = np.array(hb[0]); X[i, j, 1] = abs(X[i, j, 1])
                if hs[0] is not None and hs[3] < hb[3] + 0.05:
                    K[i, j] = 2
    return us, vs, H, K, X


def normals_x(us, vs, X):
    """x component of the unit outward normal of the outer skin at each cell"""
    Xu = np.gradient(X, us, axis=0); Xv = np.gradient(X, vs, axis=1)
    n = np.cross(Xu, Xv); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    n *= np.sign(n[..., 0] + n[..., 1] + n[..., 2] + 1e-9)[..., None]
    return n[..., 0]


def design(us, vs, H, K, X, variant):
    """new height: smooth min of the old height and the plane (h = 0), with blend half-width k (crisp on the rear
    facet, soft on the side and the quarter top), faded in from the lamp collar top and outboard of the shut"""
    H0 = np.nan_to_num(H, nan=-50.0)
    if P.get('mode') == 'plane':
        F = -BE.ramp(H0, kplane(X[..., 2])) * wplane(X[..., 2], X[..., 1])
        z = X[..., 2]; rl = P['ring_lam']
        F = np.where((z < rl[0]) & (z >= rl[2]) & (X[..., 1] > P['a_fade'][1]), -rl[1] * np.maximum(H0, 0), F)
        F = np.where(np.isnan(H) | (K > 0), 0.0, F)
        if variant == 'ctl_dent':
            c = CFG['p4_dish']['ctl_dent']
            uu, vv = np.meshgrid(us, vs, indexing='ij')
            F = F - c['depth'] * np.clip(1 - np.hypot(uu - c['u'], vv - c['v']) / c['r'], 0, 1)
        return F
    nx = np.nan_to_num(normals_x(us, vs, X), nan=0.0)
    if variant == 'ctl_soft':
        k = np.full(H.shape, P['k_soft'])
    else:
        k = P['k_soft'] + (P['k_crisp'] - P['k_soft']) * BE.sstep(P['kx'][0], P['kx'][1], nx)
    cut = BE.ramp(H0, k)
    uu = np.broadcast_to(us[:, None], H.shape)
    W = BE.sstep(P['z_lo'], P['z_lo'] + P['z_ramp'], X[..., 2]) * BE.sstep(P['a_fade'][0], P['a_fade'][1], X[..., 1]) * \
        (1 - BE.sstep(P['u_fade'][0], P['u_fade'][1], uu))
    F = np.where(np.isnan(H) | (K > 0), 0.0, -cut * W)
    if variant == 'ctl_dent':
        c = P['ctl_dent']
        uu, vv = np.meshgrid(us, vs, indexing='ij')
        r = np.hypot(uu - c['u'], vv - c['v'])
        F = F - c['depth'] * np.clip(1 - r / c['r'], 0, 1)
    return F


def wplane(z, a):
    """plane mode: the cut acts fully above the collar's foot band and outboard of the shut (the collar below foot[0]
    and the lid inboard of a_fade[0] are fixed)"""
    return BE.sstep(P['foot'][0], P['foot'][1], z) * BE.sstep(P['a_fade'][0], P['a_fade'][1], np.abs(a))


def kplane(z):
    """rounding half-width: k_round, narrowing to k_min at the collar (the facet meets the fixed collar without
    rounding into it, so the wall above the lamp housing keeps its thickness)"""
    return P['k_min'] + (P['k_round'] - P['k_min']) * BE.sstep(P['kz'][0], P['kz'][1], z)


def concav(us, vs, H, K, F):
    """largest concave curvature (1/mm, second difference at stride conc_h) the cut adds to the new height h + f along
    u and v slices at the cells it moves (|f| > 1e-3) and within conc_h of them; also Step 169's largest there"""
    Hn = H + F
    act = np.abs(F) > 1e-3
    best, at, base = 0.0, None, 0.0
    for ax, d in ((0, us[1] - us[0]), (1, vs[1] - vs[0])):
        n = int(round(CFG['design']['conc_h'] / d)); hh = n * d
        def k2(G):
            G1 = np.roll(G, n, axis=ax); G2 = np.roll(G, -n, axis=ax)
            return (G1 + G2 - 2 * G) / hh ** 2
        kn = k2(Hn); ko = k2(H)
        ok = act.copy()
        for g in (np.roll(act, n, axis=ax), np.roll(act, -n, axis=ax)):
            ok |= g
        okk = np.ones(H.shape, bool)
        for sh in (n, -n, 0):
            okk &= ~np.isnan(np.roll(Hn, sh, axis=ax)) & (np.roll(K, sh, axis=ax) == 0)
        sl = [slice(None)] * 2; sl[ax] = slice(n, -n); m = np.zeros(H.shape, bool); m[tuple(sl)] = True
        sel = ok & okk & m
        if not sel.any():
            continue
        # concave curvature the cut adds: on old-convex or flat cells all of it, on a concave feature Step 169
        # already has (the collar ledge under the foot) only the excess over it
        v = np.where(sel, kn - np.maximum(ko, 0), -np.inf); j = np.unravel_index(int(v.argmax()), v.shape)
        if v[j] > best:
            best = float(v[j]); at = [round(float(us[j[0]]), 2), round(float(vs[j[1]]), 2), ax]
        base = max(base, float(np.where(sel, ko, -np.inf).max()))
    return best, at, base


def blur(F, sz, sw):
    """separable Gaussian (sigma in cells) of the cut field, for the inner skin: it follows the cut without the hip
    crease, so no face of the shell's underside is sheared"""
    def k1(sig):
        r = int(3 * sig) + 1; x = np.arange(-r, r + 1); g = np.exp(-0.5 * (x / sig) ** 2); return g / g.sum()
    G = np.apply_along_axis(lambda v: np.convolve(np.pad(v, len(k1(sz)) // 2, mode='edge'), k1(sz), 'valid'), 0, F)
    return np.apply_along_axis(lambda v: np.convolve(np.pad(v, len(k1(sw)) // 2, mode='edge'), k1(sw), 'valid'), 1, G)


def dent(us, vs, H, K, F):
    """largest gap under the concave majorant of the new height h + f along each v slice and each u slice where the
    cut acts (|f| > 1e-3), less the same on Step 169 (the gate is on the gain: no dent or crumple added)"""
    worst, at, base = 0.0, None, 0.0
    Hn = H + F
    for ax in (0, 1):
        xs = vs if ax == 0 else us
        for i in range(H.shape[ax]):
            h0 = H[i] if ax == 0 else H[:, i]; h1 = Hn[i] if ax == 0 else Hn[:, i]
            f = F[i] if ax == 0 else F[:, i]; kk = K[i] if ax == 0 else K[:, i]
            m = ~np.isnan(h0) & (kk == 0)
            act = m & (f < -1e-3)
            if act.sum() < 5:
                continue
            lo, hi = xs[act].min() - 0.5, xs[act].max() + 0.5
            mm = m & (xs >= lo) & (xs <= hi)
            g = (ucm(xs[mm], h1[mm]) - h1[mm]) - (ucm(xs[mm], h0[mm]) - h0[mm])
            j = int(g.argmax())
            if g[j] > worst:
                worst = float(g[j])
                at = [round(float(us[i] if ax == 0 else us[mm][j]), 2), round(float(vs[mm][j] if ax == 0 else vs[i]), 2)]
            base = max(base, float((ucm(xs[mm], h0[mm]) - h0[mm]).max()))
    return worst, at, base


def hip_turn(us, vs, H, F, A, U):
    """crispness: the largest turn of the new v slice within hip_w at the row where the hip line is at z = hip_z"""
    i = int(np.argmin(np.abs(us - (P['hip_z'] - A[2]) / U[2])))
    h = H[i] + F[i]; m = ~np.isnan(h)
    v, h, f = vs[m], h[m], F[i][m]
    ang = np.degrees(np.arctan(np.gradient(h, v)))
    k = int(np.round(P['hip_w'] / (vs[1] - vs[0])))
    best = 0.0
    for j in np.where(f < -1e-3)[0]:
        j0, j1 = max(j - k, 0), min(j + k, len(v) - 1)
        best = max(best, float(ang[j0:j1 + 1].max() - ang[j0:j1 + 1].min()))
    return best


def lip(co, nb, variant):
    """T8: a small lip along the lid's rear edge (the photos' double highlight): the rear-facing outer skin of the lid
    face (normal x > nx_min, |y| <= y faded out before the shut) bulges out along +x by a Gaussian ridge of height h and
    sigma s, centred dz below the face top (the highest rear-facing skin point of each y bin, smoothed over y)"""
    c = CFG['design']['lip']
    a = np.abs(co[:, 1])
    m = (nb[:, 0] > c['nx_min']) & (co[:, 0] > c['x_min']) & (co[:, 2] > c['z_min']) & (co[:, 2] < c['z_max']) & \
        (a <= c['a_fade'][1])
    yb = np.round(np.arange(-c['a_fade'][1], c['a_fade'][1] + 1e-9, c['dy']), 6)
    top = np.full(len(yb), np.nan)
    bi = np.clip(np.round((co[m, 1] - yb[0]) / c['dy']).astype(int), 0, len(yb) - 1)
    zt = np.full(len(yb), -np.inf); np.maximum.at(zt, bi, co[m, 2]); top[np.isfinite(zt)] = zt[np.isfinite(zt)]
    ok = ~np.isnan(top)
    sm = np.array([np.sum(np.exp(-0.5 * ((yb[ok] - y) / c['y_smooth']) ** 2) * top[ok]) /
                   np.sum(np.exp(-0.5 * ((yb[ok] - y) / c['y_smooth']) ** 2)) for y in yb])
    if c.get('fit') and variant != 'ctl_lip170':
        # faired centreline: an even polynomial in y (1, y^2, y^4) fitted to the face top inside |y| <= fit[0] and
        # extended to the shut (no section-vertex bend at the centre, no flick where the face top turns up at the shut)
        fm = ok & (np.abs(yb) <= c['fit'][0])
        Bm = lambda y: np.c_[[np.asarray(y) ** (2 * k) for k in range(c['fit'][1] + 1)]].T
        sm = Bm(yb) @ np.linalg.lstsq(Bm(yb[fm]), top[fm], rcond=None)[0]
    zl = np.interp(co[:, 1], yb, sm) - c['dz']
    h = 0.0 if variant == 'ctl_nolip' else c['h']
    dx = m * h * np.exp(-0.5 * ((co[:, 2] - zl) / c['s']) ** 2) * (1 - BE.sstep(c['a_fade'][0], c['a_fade'][1], a))
    co[:, 0] += dx
    j = np.argmin(np.abs(yb))
    return co, dict(lip_max=round(float(dx.max()), 4), lip_centre_z_y0=round(float(sm[j] - c['dz']), 3),
                    face_top_z=[round(float(sm[0]), 3), round(float(sm[j]), 3)], moved=int((dx > 1e-6).sum()),
                    straight=lip_straight(co, dx, c))


def lip_straight(co, dx, c):
    """lip fairness gate: the built crest (per straight[0] y bin, from the vertices' own displacements over
    |y| <= straight[1]) against its least-squares even polynomial in y of degree 2 straight[3]; worst deviation (mm) and where (a bend at the
    centre or a flick at the shut shows as a deviation)"""
    bw, ym = c['straight'][0], c['straight'][1]
    m = (dx > 0.2 * c['h']) & (np.abs(co[:, 1]) <= ym)
    if m.sum() < 20:
        return dict(max_dev=0.0, at=None, n=0)
    yb = np.arange(-ym, ym + 1e-9, bw)
    bi = np.clip(np.round((co[m, 1] - yb[0]) / bw).astype(int), 0, len(yb) - 1)
    # the crest of each bin from the built displacements: log dx + z^2 / 2s^2 is linear in z with slope zc / s^2
    zz = co[m, 2]; g = np.log(dx[m]) + zz ** 2 / (2 * c['s'] ** 2)
    zc = np.full(len(yb), np.nan)
    for b in np.unique(bi):
        q = bi == b
        if q.sum() >= 3 and np.ptp(zz[q]) > 0.05:
            zc[b] = np.polyfit(zz[q], g[q], 1)[0] * c['s'] ** 2
    ok = ~np.isnan(zc); yb, zc = yb[ok], zc[ok]
    B = np.c_[[yb ** (2 * k) for k in range(c['straight'][3] + 1)]].T
    r = zc - B @ np.linalg.lstsq(B, zc, rcond=None)[0]
    j = int(np.abs(r).argmax())
    return dict(max_dev=round(float(abs(r[j])), 4), at=round(float(yb[j]), 2), n=int(ok.sum()),
                crest=[[round(float(a), 2), round(float(b), 3)] for a, b in zip(yb, zc)])


def wall(co, ls, lt, lv, idx, n_out):
    """wall along -normal from each given outer-skin vertex (9 where no inner hit within 5 mm)"""
    bvh = BE.sub_bvh(co, ls, lt, lv, np.arange(len(ls)))
    out = np.full(len(idx), 9.0)
    for q, v in enumerate(idx):
        nn = Vector(n_out[v].tolist())
        h = bvh.ray_cast(Vector(co[v].tolist()) - nn * 0.01, -nn, 5.0)
        if h[0] is not None:
            out[q] = h[3] + 0.01
    return out


def vert_normals(me):
    me.update()
    n = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', n)
    return n.reshape(-1, 3)


def clean_foot(me, c):
    """regenerate the foot band's sliver faces: the overhang's bottom edge over the lamp collar carries needle
    triangles (three nearly collinear vertices) that any non-rigid move flips. Within the box c['box'] (x_min, |y|
    range, z range) vertices closer than c['merge'] are merged and degenerate faces/edges dissolved (moves < merge)"""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    x0, a0, a1, z0, z1 = c['box']
    vs = [v for v in bm.verts if v.co.x >= x0 and a0 <= abs(v.co.y) <= a1 and z0 <= v.co.z <= z1]
    n0v, n0f = len(bm.verts), len(bm.faces)
    bmesh.ops.remove_doubles(bm, verts=vs, dist=c['merge'])
    fs = [f for f in bm.faces if all(v.is_valid for v in f.verts) and f.calc_center_median().x >= x0 and
          a0 <= abs(f.calc_center_median().y) <= a1 and z0 <= f.calc_center_median().z <= z1]
    es = list({e for f in fs for e in f.edges})
    bmesh.ops.dissolve_degenerate(bm, edges=es, dist=c['merge'])
    # the merged faces become ngons, some concave: triangulate the box (ear clipping) so they render and audit as drawn
    fs = [f for f in bm.faces if len(f.verts) > 3 and f.calc_center_median().x >= x0 and
          a0 <= abs(f.calc_center_median().y) <= a1 and z0 <= f.calc_center_median().z <= z1]
    bmesh.ops.triangulate(bm, faces=fs, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    # the band's wall is a fan of 0.5 mm triangles: subdivide it so the smooth move field (and the facet) is held
    # without a sawtooth; the touched neighbours are triangulated
    if c.get('sub'):
        zb0, zb1, nc = c['sub']
        fb = [f for f in bm.faces if f.calc_center_median().x >= x0 and a0 <= abs(f.calc_center_median().y) <= a1 and
              zb0 <= f.calc_center_median().z <= zb1]
        eb = list({e for f in fb for e in f.edges})
        bmesh.ops.subdivide_edges(bm, edges=eb, cuts=nc, use_grid_fill=True)
        fs = [f for f in bm.faces if len(f.verts) > 3 and f.calc_center_median().x >= x0 - 0.5 and
              a0 - 0.5 <= abs(f.calc_center_median().y) <= a1 + 0.5 and zb0 - 0.5 <= f.calc_center_median().z <= zb1 + 0.5]
        bmesh.ops.triangulate(bm, faces=fs, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    # merged faces keep the material of one source face: in the box, faces that do not face down take the material of
    # the wall above the box (the merge must not bring the underside's material onto the visible wall)
    up = [f for f in bm.faces if f.calc_center_median().x >= x0 and a0 <= abs(f.calc_center_median().y) <= a1 and
          z1 < f.calc_center_median().z < z1 + 0.3 and f.normal.z > -0.5]
    from collections import Counter
    wm = Counter(f.material_index for f in up).most_common(1)[0][0]
    nre = 0
    for f in bm.faces:
        cc = f.calc_center_median()
        if cc.x >= x0 and a0 <= abs(cc.y) <= a1 and z0 <= cc.z <= z1 and f.normal.z > -0.5 and \
                cc.z > c['mat_z'] and f.material_index != wm:
            f.material_index = wm; nre += 1
    # the merge/triangulation makes new edges smooth: the foot's ~90 deg crease (wall over the underside) is sharp in
    # Step 169; unmarked, the underside's downward normal is smeared up the wall's coarse fan (a sawtooth in the gloss)
    nsh = 0
    if c.get('sharp_deg'):
        import math
        for e in bm.edges:
            m_ = (e.verts[0].co + e.verts[1].co) / 2
            if m_.x >= x0 - 0.3 and a0 <= abs(m_.y) <= a1 and z0 <= m_.z <= z1 and len(e.link_faces) == 2 and \
                    e.smooth and e.calc_face_angle() > math.radians(c['sharp_deg']):
                e.smooth = False; nsh += 1
    bm.to_mesh(me); bm.free(); me.update()
    return dict(verts_added=len(me.vertices) - n0v, faces_removed=n0f - len(me.polygons), material_reset=nre,
                wall_material=int(wm), sharp_restored=nsh)


def tangency(me, before, co, moved, outer, frames):
    """tangency gate: the largest normal turn (deg) between nearby outer-skin faces of the corner patch (facing out of
    the corner, from tang[4] mm inside the design plane outwards, above the foot band z > tang[0]) away from the diagonal (old height over the DESIGN plane within
    k_round + tang[1]) and the shut line (|y| < a_fade[1] + tang[2]); count over tang[3] deg"""
    d = CFG['design']; t = d['tang']
    ls, lt, lv = BE.topo(me)
    n2, L2 = BE.face_normals(ls, lt, lv, co)
    fi = np.repeat(np.arange(len(ls)), lt)
    cen = np.add.reduceat(before[lv], ls) / lt[:, None]
    fm = np.zeros(len(ls), bool)
    # exempt: the foot band, the shut line, and the kept lid/quarter-top rear edge line (bootedge, above tang[6])
    ex = (cen[:, 2] < t[0]) | (np.abs(cen[:, 1]) < d['a_fade'][1] + t[2]) | (cen[:, 0] < d['x_min']) | (cen[:, 2] > t[6])
    for s, (A, N) in frames.items():
        ph = (cen - A) @ N; sd = np.sign(cen[:, 1]) == s
        # the patch: outer skin (facing out of the corner) within tang[4] inside the design plane or outside it
        fm |= sd & (ph > -t[4]) & (n2 @ N > 0.2)
        ex |= sd & (np.abs(ph) < d['k_round'] + t[1])
    fm &= ~ex & (L2 > 1e-12)
    # crease = the normal turn between patch faces whose centres are within tang[5] of each other (scale-aware: a roll
    # of radius R turns tang[5] / R; a crease or a tight blend turns more), hashed on a tang[5] grid
    f = np.where(fm)[0]
    if not len(f):
        return dict(faces=0, max_deg=0.0, over=0, at=None)
    c = cen[f]; nn = n2[f]; r = t[5]
    key = np.floor(c / r).astype(np.int64)
    best = np.zeros(len(f)); order = np.lexsort(key.T[::-1]); ks = key[order]
    from collections import defaultdict
    cells = defaultdict(list)
    for q, kk in zip(order, map(tuple, ks)):
        cells[kk].append(q)
    cells = {k: np.array(v) for k, v in cells.items()}
    for k, mem in cells.items():
        nb = [cells.get((k[0] + a, k[1] + b, k[2] + e)) for a in (-1, 0, 1) for b in (-1, 0, 1) for e in (-1, 0, 1)]
        nb = np.concatenate([x for x in nb if x is not None])
        dd = np.linalg.norm(c[mem][:, None] - c[nb][None], axis=-1) <= r
        cs = np.where(dd, nn[mem] @ nn[nb].T, 1.0)
        best[mem] = np.degrees(np.arccos(np.clip(cs.min(1), -1, 1)))
    j = int(best.argmax())
    return dict(faces=int(len(f)), max_deg=round(float(best[j]), 2), over=int((best > t[3]).sum()),
                at=[round(float(x), 2) for x in c[j]],
                over_at=[[round(float(x), 2) for x in c[q]] for q in np.argsort(-best)[:6]])


def run(variant, out, report):
    global P
    P = CFG['p4_dish'] if variant == 'ctl_dish' else CFG['p5_chamfer'] if variant == 'ctl_chamfer' else CFG['design']
    plane = P.get('mode') == 'plane'
    body = bpy.data.objects['body']; me = body.data
    assert not body.modifiers and np.allclose(np.array(body.matrix_world), np.eye(4))
    if plane and P.get('clean'):
        rep_clean = clean_foot(me, P['clean'])
    co = BE.world_co(body)
    ls, lt, lv = BE.topo(me)
    sc = bpy.data.objects['seam_core']; scc = BE.world_co(sc); sls, slt, slv = BE.topo(sc.data)
    nb = vert_normals(me)
    before = co.copy(); dd_all = np.zeros(len(co)); outer = np.zeros(len(co), bool)
    rep = dict(variant=variant, sides={})
    if plane and P.get('clean'):
        rep['clean'] = rep_clean
    for s in (-1, 1):
        reg = (co[:, 0] >= P['x_min']) & (s * co[:, 1] >= P['a_min']) & (co[:, 2] >= P['z_min']) & \
              (co[:, 2] <= P['z_max'])
        fm = np.maximum.reduceat(reg[lv].astype(np.int8), ls).astype(bool)
        sreg = (scc[:, 0] >= P['x_min']) & (s * scc[:, 1] >= P['a_min'] - 2) & (scc[:, 2] >= P['z_min'])
        sfm = np.maximum.reduceat(sreg[slv].astype(np.int8), sls).astype(bool)
        us, vs, H, K, X = table(s, BE.sub_bvh(co, ls, lt, lv, np.where(fm)[0]),
                                BE.sub_bvh(scc, sls, slt, slv, np.where(sfm)[0]), variant)
        F = design(us, vs, H, K, X, 'dev' if variant == 'ctl_dish' else variant)
        if CFG.get('dump'):
            np.savez(CFG['dump'].replace('.npz', '_%d.npz' % s), us=us, vs=vs, H=H, K=K, F=F, X=X)
        A, U, V, N = frame(s, variant)
        idx = np.where(reg)[0]; q = co[idx] - A
        u = q @ U; v = q @ V; hn = q @ N
        inside = (u >= us[0]) & (u <= us[-1]) & (v >= vs[0]) & (v <= vs[-1])
        f = np.where(inside, BE.interp2(us, vs, F, u, v), 0.0)
        depth = np.where(inside, BE.interp2(us, vs, np.nan_to_num(H, nan=-1e3), u, v), -1e3) - hn
        # the shell moves as a whole along N. Outer skin (normal towards N, on the column's outer surface): the cut of
        # its own height above the plane, phi = (p - A).N, with k from its own normal (exact, no table interpolation).
        # Inner skin (every other body vertex of the column (u, v) within shell_depth): the cut blurred by inner_blur,
        # faded out over shell_depth and up from the collar over inner_ramp. ctl_wall moves the outer skin only.
        nv = nb[idx]
        osk = (nv @ N > 0.0) & ((np.abs(depth) < P['skin_depth']) | ~inside)
        # blend width from the table's outer-skin normal (smooth across the foot, where vertex normals of the old
        # mesh scatter and a per-vertex k would zigzag the crease)
        if not plane:
            nxt = np.nan_to_num(normals_x(us, vs, X), nan=1.0)
            kt = blur(P['k_soft'] + (P['k_crisp'] - P['k_soft']) * BE.sstep(P['kx'][0], P['kx'][1], nxt),
                      P['k_blur'] / P['du'], P['k_blur'] / P['dv'])
            kv = np.where(inside, BE.interp2(us, vs, kt, u, v), P['k_soft'])
        if plane:
            # every outer vertex outside the plane is put on it; the boundary rounds convexly (smooth min, k_round)
            fo = -BE.ramp(hn, kplane(co[idx, 2])) * wplane(co[idx, 2], co[idx, 1])
        else:
            if variant == 'ctl_soft':
                kv = np.full(len(idx), P['k_soft'])
            Wv = BE.sstep(P['z_lo'], P['z_lo'] + P['z_ramp'], co[idx, 2]) * \
                BE.sstep(P['a_fade'][0], P['a_fade'][1], np.abs(co[idx, 1])) * (1 - BE.sstep(P['u_fade'][0], P['u_fade'][1], u))
            fo = -BE.ramp(hn, kv) * Wv
        if variant == 'ctl_wall':
            fi = np.zeros(len(idx))
        else:
            fi = np.where(inside, BE.interp2(us, vs, blur(F, P['inner_blur'] / P['du'], P['inner_blur'] / P['dv']), u, v), 0.0)
            fi = np.where(depth > -0.05, fi * (1 - BE.sstep(P['shell_depth'][0], P['shell_depth'][1], depth)), 0.0)
            if plane:
                fi *= BE.sstep(P['foot_in'][0], P['foot_in'][1], co[idx, 2]) * \
                    BE.sstep(P['a_in'][0], P['a_in'][1], np.abs(co[idx, 1]))
            else:
                fi *= BE.sstep(P['z_lo'], P['z_lo'] + P['inner_ramp'], co[idx, 2]) * (1 - BE.sstep(P['u_fade'][0], P['u_fade'][1], u))
        f = np.where(osk, fo, fi)
        if plane and P.get('horiz'):
            # every vertex outside the plane is put on it by the same monotone map of its height (a shear along the
            # horizontal plane normal: Jacobian det 1 - ramp' >= 0, so no face flips); the inner skin may go deeper
            f = np.where(osk, fo, np.minimum(fo, fi))
            # the overhang's underside over the lamp collar (downward faces at the foot) is compressed, not collapsed:
            # along each u bin its height over the plane is scaled linearly from phi_in (fixed) to the outer corner
            # (onto the plane), so its faces narrow and none folds; lam is smoothed along u
            und = (nv[:, 2] < -0.5) & (co[idx, 2] < P['under'][1]) & (np.abs(co[idx, 1]) > P['a_fade'][1])
            if und.any():
                pin = P['under'][0]; bw = P['under'][2]
                ub = np.arange(u[und].min() - bw, u[und].max() + 2 * bw, bw)
                bi = np.clip(((u[und] - ub[0]) / bw).astype(int), 0, len(ub) - 1)
                pc = np.full(len(ub), -np.inf); np.maximum.at(pc, bi, hn[und])
                ok = np.isfinite(pc)
                pc = np.interp(ub, ub[ok], pc[ok])
                lam = np.clip(-pin / np.maximum(pc - pin, 1e-6), 0, 1)
                g = np.exp(-0.5 * ((ub[:, None] - ub[None, :]) / P['under'][3]) ** 2)
                lam = (g @ np.minimum(lam, 1)) / g.sum(1)
                lv_ = np.interp(u[und], ub, lam)
                # every vertex of the foot band (wall bottom and underside) takes the same compression, blended into
                # the cut above it over under[4] in z
                ft = (co[idx, 2] < P['under'][1]) & (np.abs(co[idx, 1]) > P['a_fade'][1]) & (u >= ub[0]) & (u <= ub[-1])
                if P.get('under_only'):
                    ft &= und
                lf = np.interp(u[ft], ub, lam)
                fu = np.where(hn[ft] > pin, (hn[ft] - pin) * (lf - 1), 0.0)
                wz = 1 - BE.sstep(P['under'][1] - P['under'][4], P['under'][1], co[idx[ft], 2])
                f[ft] = wz * fu + (1 - wz) * f[ft]
                if variant == 'ctl_wall':
                    f = np.where(osk, f, 0.0)
                rep.setdefault('under', {})[str(s)] = dict(n=int(und.sum()), lam_min=round(float(lam.min()), 3),
                                                          phi_c_max=round(float(pc.max()), 3))
        if variant == 'ctl_wall':
            # an over-deep cut (twice the design's) of the outer skin with the inner skin left in place
            f = np.where(osk, 2 * f, 0.0)
        if variant == 'ctl_dent':
            c = CFG['p4_dish']['ctl_dent']
            f = f - osk * c['depth'] * np.clip(1 - np.hypot(u - c['u'], v - c['v']) / c['r'], 0, 1)
        if plane and not P.get('horiz'):
            # the wall's bottom ring over the collar ledge (below ring_lam[0]) is a row of sliver faces lying flat:
            # projecting it onto the plane collapses them to a line, so it takes the linear move lam * phi (an affine
            # map, orientation kept), leaving (1 - lam) phi < 0.01 mm proud
            rg = (hn > 0) & (co[idx, 2] < P['ring_lam'][0]) & (co[idx, 2] >= P['ring_lam'][2]) & \
                (np.abs(co[idx, 1]) > P['a_fade'][1])
            f = np.where(rg, -P['ring_lam'][1] * hn, f)
        if CFG.get('dump'):
            np.savez(CFG['dump'].replace('.npz', '_v%d.npz' % s), idx=idx, hn=hn, u=u, f=f, osk=osk)
        k = np.abs(f) > 1e-6
        D = np.broadcast_to(N, (len(idx), 3)).copy()
        if plane:
            # near the collar the outer skin moves horizontally onto the plane (a move along N would drop the wall's
            # bottom ring, a row of sliver faces over the collar ledge, below the ledge and flip it)
            Nh = N * np.array([1.0, 1.0, 0.0]); Nh /= Nh @ N
            rg = np.zeros(len(idx), bool) if P.get('horiz') else rg
            t = ((osk | rg | bool(P.get('horiz'))) * (1 - BE.sstep(P['ring_z'][0], P['ring_z'][1], co[idx, 2])))[:, None]
            D = (1 - t) * D + t * Nh[None, :]; D /= (D @ N)[:, None]
        co[idx[k]] += f[k, None] * D[k]
        dd_all[idx[k]] = f[k]
        outer[idx[k & osk]] = True
        ii = idx[k & ~osk]
        dz, dat, d0 = dent(us, vs, H, K, F)
        cz, cat, c0 = concav(us, vs, H, K, F)
        # facet flatness: outer vertices whose old height over the plane exceeds k_round + flat_margin, in the full cut
        fl = osk & (hn > P.get('k_round', 0) + P.get('flat_margin', 0)) & (co[idx, 2] > P.get('foot', [0, 0])[1]) & \
            (np.abs(co[idx, 1]) > P.get('a_fade', [0, 0])[1])
        rms = float(np.sqrt(np.mean(((co[idx[fl]] - A) @ N) ** 2))) if fl.any() else 0.0
        # face angle: the built facet's own least-squares plane, its normal's elevation and plan angle (deg)
        fel = fpl = None
        if plane and fl.sum() >= 3:
            q = co[idx[fl]]; nq = np.linalg.svd(q - q.mean(0))[2][-1]; nq = nq if nq @ N > 0 else -nq
            fel = round(float(np.degrees(np.arcsin(nq[2]))), 2)
            fpl = round(float(np.degrees(np.arctan2(abs(nq[1]), abs(nq[0])))), 2)
        rep['sides'][str(s)] = dict(moved=int(k.sum()), moved_inner=int(len(ii)), cut_max=round(float(-F.min()), 4),
                                    dent_gain=round(dz, 4), dent_at=dat, dent_step169=round(d0, 4),
                                    concave_max=round(cz, 3), concave_at=cat, concave_step169=round(c0, 3),
                                    facet_rms=round(rms, 4), facet_n=int(fl.sum()),
                                    face_elev_deg=fel, face_plan_deg=fpl,
                                    hip_turn_deg=round(hip_turn(us, vs, H, F, A, U), 1) if not plane else None,
                                    N=[round(float(x), 4) for x in N], A=[round(float(x), 3) for x in A])
        if plane:
            # seam_core and shut_gap vertices outside the plane go onto it too (the same smooth min)
            for on in ('seam_core', 'shut_gap'):
                ob = bpy.data.objects.get(on)
                if ob is None:
                    continue
                oc = BE.world_co(ob); hq = (oc - A) @ N
                g = -BE.ramp(hq, kplane(oc[:, 2])) * wplane(oc[:, 2], oc[:, 1]) * (oc[:, 0] >= P['x_min']) * \
                    (s * oc[:, 1] > 0)
                kk = np.abs(g) > 1e-6
                if kk.any():
                    assert np.allclose(np.array(ob.matrix_world), np.eye(4)) and not ob.modifiers
                    oc[kk] += g[kk, None] * N[None, :]
                    ob.data.vertices.foreach_set('co', oc.ravel()); ob.data.update()
                rep['sides'][str(s)]['moved_' + on] = int(kk.sum())
    pp = P; P = CFG['design']
    dfr = {s: (frame(s, 'cand')[0], frame(s, 'cand')[3]) for s in (-1, 1)}
    P = pp
    c0 = co.copy()
    co, rep['lip'] = lip(co, nb, variant)
    sm = np.abs(co[:, 0] - c0[:, 0]) > 1e-6
    dd_all[sm] += co[sm, 0] - c0[sm, 0]
    outer |= sm
    io = np.where(outer)[0][::P['wall_sample']]
    me.vertices.foreach_set('co', co.ravel()); me.update()
    n1 = vert_normals(me)
    # Step 169's wall is measured along the same (new) normal as the new wall, so a facet that turns the normal
    # towards the lamp housing compares like with like
    w0 = np.maximum(wall(before, ls, lt, lv, io, nb), 0) if not plane else wall(before, ls, lt, lv, io, n1)
    w1 = wall(co, ls, lt, lv, io, n1)
    thin = w1 < np.minimum(w0, P['wall_min']) - P['wall_tol']
    rep.update(wall_min_before=round(float(w0.min()), 3), wall_min_after=round(float(w1.min()), 3),
               wall_thinned=int(thin.sum()), wall_sampled=int(len(io)),
               wall_thin_at=[[round(float(x), 2) for x in before[v]] + [round(float(w0[q]), 3), round(float(w1[q]), 3)]
                             for q, v in enumerate(io) if thin[q]][:8])
    idx = np.where(np.abs(dd_all) > 1e-6)[0]
    # the audit's inward check is replaced by the wall gate (the whole shell moves): pass the move magnitude
    moved = {'body': dict(idx=idx, before=before, dd=np.abs(dd_all[idx]))}
    if variant == 'ctl_flip':
        moved['body']['topo0'] = BE.topo(me)
        mv = np.zeros(len(co), bool); mv[idx] = True; n = 0
        for fc in me.polygons:
            if n >= 30:
                break
            if mv[fc.vertices[0]] and fc.index % 97 == 0:
                fc.flip(); n += 1
        me.update(); rep['ctl_flipped'] = n
    if 'tang' in CFG['design']:
        mvm = np.zeros(len(co), bool); mvm[idx] = True
        rep['tangency'] = tangency(me, before, co, mvm, outer, dfr)
    rep['moved_body'] = int(len(idx))
    rep['move_range_body'] = [round(float(dd_all[idx].min()), 4), round(float(dd_all[idx].max()), 4)] if len(idx) else [0, 0]
    BE.audit(rep, moved)
    if CFG.get('dump'):
        n1, _ = BE.face_normals(ls, lt, lv, before); n2, _ = BE.face_normals(ls, lt, lv, co)
        vm = np.zeros(len(co), bool); vm[idx] = True
        fm = np.maximum.reduceat(vm[lv].astype(np.int8), ls).astype(bool)
        bad = np.where(fm & ((n1 * n2).sum(1) < 0.5))[0]
        cen = np.add.reduceat(before[lv], ls)[bad] / lt[bad, None]
        np.savez(CFG['dump'].replace('.npz', '_bad.npz'), cen=cen, n1=n1[bad], n2=n2[bad], dd=dd_all, outer=outer)
    if rep['wall_thinned']:
        rep['fail'].append('wall: %d sampled outer vertices thinner than min(Step 169, %.1f) - %.2f (min %.3f)' % (
            rep['wall_thinned'], P['wall_min'], P['wall_tol'], rep['wall_min_after']))
    if rep['lip']['lip_max'] < CFG['design']['lip']['h_min']:
        rep['fail'].append('lip: height %.3f < %.3f' % (rep['lip']['lip_max'], CFG['design']['lip']['h_min']))
    ls_ = rep['lip'].get('straight') or {}
    if ls_.get('max_dev', 0) > CFG['design']['lip']['straight'][2]:
        rep['fail'].append('lip fairness: crest %.3f mm off its even fair curve at y %s (> %.3f)' % (
            ls_['max_dev'], ls_['at'], CFG['design']['lip']['straight'][2]))
    if rep.get('tangency') and rep['tangency']['over']:
        rep['fail'].append('tangency: %d patch faces turn > %.0f deg within the window (max %.1f at %s)' % (
            rep['tangency']['over'], CFG['design']['tang'][3], rep['tangency']['max_deg'], rep['tangency']['at']))
    for sk, sv in rep['sides'].items():
        if sv['dent_gain'] > P['dent_tol']:
            rep['fail'].append('side %s: dent %.3f mm at (z, w) %s' % (sk, sv['dent_gain'], sv['dent_at']))
        if sv['concave_max'] > CFG['design']['conc_tol']:
            rep['fail'].append('side %s: concave %.3f /mm > %.2f at (u, v, axis) %s' % (
                sk, sv['concave_max'], CFG['design']['conc_tol'], sv['concave_at']))
        fa = P.get('face_angle')
        if plane and fa and (sv['face_elev_deg'] is None or abs(sv['face_elev_deg'] - fa[0]) > fa[1]):
            rep['fail'].append('side %s: face elevation %s deg not within %.1f +- %.1f' % (
                sk, sv['face_elev_deg'], fa[0], fa[1]))
        if plane and sv['facet_rms'] > P['flat_tol']:
            rep['fail'].append('side %s: facet rms %.4f > %.3f' % (sk, sv['facet_rms'], P['flat_tol']))
        if not plane and sv['hip_turn_deg'] < P['hip_min_deg']:
            rep['fail'].append('side %s: hip turn %.1f deg < %.1f (not crisp)' % (sk, sv['hip_turn_deg'], P['hip_min_deg']))
    print('BOOTCORNER', json.dumps(rep))
    if report:
        Path(report).write_text(json.dumps(rep, indent=1))
    if rep['fail'] and variant == 'cand':
        sys.exit('bootcorner audit failed: ' + '; '.join(rep['fail']))
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=out)


def main(argv):
    rep = None
    if '--report' in argv:
        rep = argv[argv.index('--report') + 1]
    if '--dump' in argv:
        CFG['dump'] = argv[argv.index('--dump') + 1]
    argv = [a for i, a in enumerate(argv) if not a.startswith('--') and (i == 0 or not argv[i - 1].startswith('--'))]
    if argv[0] == 'build':
        run(argv[2] if len(argv) > 2 else 'cand', argv[1], rep)
    elif argv[0] == 'verify':
        run(argv[1] if len(argv) > 1 else 'cand', None, rep)
    else:
        sys.exit('unknown command ' + argv[0])


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:])
