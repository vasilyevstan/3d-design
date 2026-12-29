"""Boot hip facet (R63 BOOT, item 1): the quarter corner above each tail lamp made convex, run after bootedge.py.

    Blender -b BOOTEDGE_OUT.blend --python-exit-code 1 -P bootfacet.py -- build OUT.blend [VARIANT] [--report OUT.json]
    Blender -b BOOTEDGE_OUT.blend --python-exit-code 1 -P bootfacet.py -- verify [VARIANT] [--report OUT.json]

Step 168 has a concave crumple between the quarter top edge and the lamp's top outer corner (a valley in plan at
about |y| 23 and one under the edge as it falls to the side). The owner's photos show a clean convex corner: the
edge, then a dark near-vertical facet down to the lamp corner. On each side the outer skin of `body` outboard of the
side shut is tabulated as depth t(z, w) along the plan diagonal d = (1, +-1, 0)/sqrt 2 (w across it, in plan), and
first given a crisp plan corner (the rear face and side lines
united with the outline, rounded to corner.R; see plan_corner) and then replaced by its least concave majorant, first along w in each horizontal slice, then along z in each column: every
concave dip is bridged by straight runs (flat facets), the convex parts are untouched, and the surface only moves
outward. The window starts 0.35 mm outboard of the shut groove (lid, shut, seam_core and shut_gap not touched), ends
at w_max (the side below the shoulder is not touched), and fades in z from the lamp collar top (z_lo .. z_lo +
z_ramp, a 2 mm run: with the column majorant from z_col the foot is a straight run into the collar, no pocket) and out under the edge (z_hi0 .. z_hi1, bootedge owns the edge).
Body vertices within skin_depth of the outer skin are moved along d by the fill; the inner skin is not moved.
Numbers in agents/ref/bootfacet.json.

Audit as bootedge.py (inverted, degenerate, folds, overlaps with tub and lamp lenses); no vertex moves inward by
construction. Dent gate: every new column t + f must lie on its concave majorant within dent_tol over the full-weight
z band (a dent pressed into an outward fill does not move anything inward, so the audit alone cannot see it). Controls (never shipped): ctl_dent (a 0.12 mm dent pressed into the facet), ctl_flip (30 moved faces
inverted), ctl_foot (the foot ramp cut to ctl_foot_ramp: a hard knee over the collar; trips the foot gates).
"""
import json
import sys
from pathlib import Path

import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bootedge as BE  # noqa: E402  (helpers only)

CFG = json.loads((HERE.parent / 'agents' / 'ref' / 'bootfacet.json').read_text())
P = CFG['design']
SQ = np.sqrt(0.5)


def ucm(x, y):
    """least concave majorant of y(x) (x ascending)"""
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


def frame(s):
    """side s (-1: y < 0): plan origin, outward diagonal d and across-axis e, both 3-D"""
    c0 = np.array([P['c0'][0], s * P['c0'][1], 0.0])
    d = np.array([SQ, s * SQ, 0.0])
    e = np.array([-SQ, s * SQ, 0.0])
    return c0, d, e


def table(s, bvh_body, bvh_seam):
    c0, d, e = frame(s)
    zs = np.round(np.arange(P['z0'], P['z1'] + 1e-9, P['dz']), 6)
    ws = np.round(np.arange(P['w0'], P['w1'] + 1e-9, P['dw']), 6)
    T = np.full((len(zs), len(ws)), np.nan); K = np.zeros(T.shape, int)
    dn = Vector((-d).tolist())
    for i, z in enumerate(zs):
        for j, w in enumerate(ws):
            o = c0 + w * e + 60.0 * d; o[2] = z
            hb = bvh_body.ray_cast(Vector(o.tolist()), dn, 120.0)
            hs = bvh_seam.ray_cast(Vector(o.tolist()), dn, 120.0)
            if hb[0] is not None:
                T[i, j] = 60.0 - hb[3]
                if hs[0] is not None and hs[3] < hb[3] + 0.05:
                    K[i, j] = 2
    return zs, ws, T, K


def plan_corner(zs, ws, T, K):
    """plan corner: per slice the rear face line and the side line (plan, (x, a)) are fitted on the old outline
    (slopes smoothed in z, each lifted to touch the outline in its fit window, offsets smoothed in z); the new outline
    is the old one united with their intersection rounded to R. Outward only, faded to zero inboard (a_fade, the lid
    shut) and forward along the side (w_fade, inside w_max: the side below the shoulder stays Step 168)."""
    c0 = np.array(P['c0']); d = np.array([SQ, SQ]); e = np.array([-SQ, SQ])
    C = P['corner']
    rows = []
    for i, z in enumerate(zs):
        m = ~np.isnan(T[i]) & (K[i] == 0)
        p = c0 + ws[m, None] * e + T[i, m, None] * d
        fm = (p[:, 1] > C['face_a'][0]) & (p[:, 1] < C['face_a'][1])
        sm = (p[:, 0] > C['side_x'][0]) & (p[:, 0] < C['side_x'][1])
        if fm.sum() < 5 or sm.sum() < 5 or z < C['z'][0] or z > C['z'][1]:
            rows.append(None); continue
        rows.append((p, np.polyfit(p[fm, 1], p[fm, 0], 1), np.polyfit(p[sm, 0], p[sm, 1], 1)))
    ii = [i for i, r in enumerate(rows) if r is not None]
    zf = zs[ii]
    kf = np.polyval(np.polyfit(zf, [rows[i][1][0] for i in ii], 2), zs)
    ks = np.polyval(np.polyfit(zf, [rows[i][2][0] for i in ii], 2), zs)
    # supporting offsets per slice (window near the corner), then a smooth envelope over them
    of, os_ = np.full(len(zs), np.nan), np.full(len(zs), np.nan)
    for i in ii:
        p = rows[i][0]
        fm = (p[:, 1] > C['face_a'][0]) & (p[:, 1] < C['face_a'][1])
        sm = (p[:, 0] > C['side_x'][0]) & (p[:, 0] < C['side_x'][1])
        of[i] = np.max(p[fm, 0] - kf[i] * p[fm, 1])
        os_[i] = np.max(p[sm, 1] - ks[i] * p[sm, 0])
    def env(v):
        c = np.polyfit(zf, v[ii], 2); r = v[ii] - np.polyval(c, zf)
        return np.polyval(c, zs) + r.max()
    of, os_ = env(of), env(os_)
    Tn = T.copy(); R = C['R']
    for i in ii:
        nf = np.array([1.0, -kf[i]]) / np.hypot(1.0, kf[i])      # face: x - kf a <= of
        ns = np.array([-ks[i], 1.0]) / np.hypot(1.0, ks[i])      # side: a - ks x <= os
        A = np.array([[1.0, -kf[i]], [-ks[i], 1.0]]); Cc = np.linalg.solve(A, [of[i], os_[i]])
        Nm = np.array([nf, ns]); cc = Cc - np.linalg.solve(Nm, [R, R]); Ninv = np.linalg.inv(Nm.T)
        m = ~np.isnan(T[i]) & (K[i] == 0)
        w = ws[m]

        def g(t):
            p = c0 + w[:, None] * e + t[:, None] * d
            fa = (p - Cc) @ nf; fb = (p - Cc) @ ns
            r = p - cc; al = r @ Ninv[0]; be = r @ Ninv[1]
            return np.where((al >= 0) & (be >= 0), np.hypot(r[:, 0], r[:, 1]) - R, np.maximum(fa, fb))
        lo, hi = T[i, m] - 3.0, T[i, m] + 3.0
        ok = (g(lo) <= 0) & (g(hi) >= 0)
        for _ in range(40):
            mid = 0.5 * (lo + hi); gm = g(mid)
            hi = np.where(gm > 0, mid, hi); lo = np.where(gm > 0, lo, mid)
        p = c0 + w[:, None] * e + lo[:, None] * d
        wa = BE.sstep(C['a_fade'][0], C['a_fade'][1], p[:, 1]) * (1 - BE.sstep(C['w_fade'][0], C['w_fade'][1], w)) * \
            (1 - BE.sstep(C['z_fade'][0], C['z_fade'][1], zs[i]))
        Tn[i, m] = T[i, m] + wa * np.where(ok, np.maximum(lo - T[i, m], 0.0), 0.0)
    return Tn


def fill(zs, ws, T, K, variant):
    T0 = T
    if P.get('corner'):
        T = plan_corner(zs, ws, T, K)
    F1 = np.zeros_like(T)
    for i, z in enumerate(zs):
        sc = np.where(K[i] == 2)[0]
        w0 = max(ws[sc.max()] + P['groove_margin'], P['w_min']) if len(sc) else P['w_min']
        m = (ws >= w0) & (ws <= P['w_max']) & ~np.isnan(T[i]) & (K[i] == 0)
        if m.sum() >= 10:
            F1[i, m] = ucm(ws[m], T[i, m]) - T[i, m]
    zr = P['ctl_foot_ramp'] if variant == 'ctl_foot' else P['z_ramp']  # control: a short, hard-kneed foot
    W = BE.sstep(P['z_lo'], P['z_lo'] + zr, zs)[:, None] * (1 - BE.sstep(P['z_hi0'], P['z_hi1'], zs))[:, None]
    T1 = T0 + np.nan_to_num(T + F1 - T0) * W
    # the column majorant runs from the lamp collar top (z_col) up: it carries the plan fill down to the collar in
    # straight runs (no valley at the seat) and is anchored at both window ends
    F2 = np.zeros_like(T)
    for j, w in enumerate(ws):
        m = ~np.isnan(T1[:, j]) & (K[:, j] == 0)
        m &= (zs >= P['z_col']) & (zs <= P['z_hi1'])
        if w < P['w_min'] or w > P['w_max'] or m.sum() < 10:
            continue
        F2[m, j] = ucm(zs[m], T1[m, j]) - T1[m, j]
    F = np.nan_to_num(T1 + F2 - T0)
    if variant == 'ctl_dent':
        c = P['ctl_dent']
        zz, ww = np.meshgrid(zs, ws, indexing='ij')
        r = np.hypot(zz - c['z'], ww - c['w'])
        F = F - c['depth'] * np.clip(1 - r / c['r'], 0, 1)
    return F


def dent_z(zs, ws, T, K, F):
    """dent gate on the design: largest gap under the concave majorant of each new column t + f (w_min..w_max) over
    z_col + 0.2 .. z_hi0 (the foot run included); 0 by construction for the fill, > 0 for any dent pressed into it"""
    Tn = T + F; worst, at = 0.0, None
    zm = (zs >= P['z_col'] + 0.2) & (zs <= P['z_hi0'])
    for j, w in enumerate(ws):
        m = zm & ~np.isnan(Tn[:, j]) & (K[:, j] == 0)
        if w < P['w_min'] or w > P['w_max'] or m.sum() < 10:
            continue
        r = ucm(zs[m], Tn[m, j]) - Tn[m, j]; k = int(r.argmax())
        if r[k] > worst:
            worst, at = float(r[k]), [round(float(zs[m][k]), 2), round(float(w), 2)]
    return worst, at


def foot(zs, ws, T, K, F):
    """foot gates (the run from the lamp collar top up must not overhang into a dark pocket, normals must vary
    smoothly) over z_col + 0.15 .. z_lo + z_ramp, columns w_min .. w_max: the outward lean dt/dz gained over the input
    surface (over vertical where the input leans back), where the fill is > 0; and the largest |d2t/dz2| new vs old"""
    fb = (zs >= P['z_col'] + 0.15) & (zs <= P['z_lo'] + P['z_ramp'])
    wm = (ws >= P['w_min']) & (ws <= P['w_max'])
    ok = (K == 0) & ~np.isnan(T); Tn = T + F
    g0 = np.gradient(T, zs, axis=0); g1 = np.gradient(Tn, zs, axis=0)
    c0 = np.abs(np.gradient(g0, zs, axis=0)); c1 = np.abs(np.gradient(g1, zs, axis=0))
    m = fb[:, None] & wm[None, :] & ok & (F > 1e-3)
    m0 = fb[:, None] & wm[None, :] & ok
    return dict(foot_lean_gain=round(float(np.nanmax(np.where(m, g1 - np.maximum(g0, 0.0), -9))), 3),
                foot_curv_old=round(float(np.nanmax(np.where(m0, c0, 0))), 3),
                foot_curv_new=round(float(np.nanmax(np.where(m0, c1, 0))), 3))


def interp2(zs, ws, F, z, w):
    fz = np.clip((z - zs[0]) / (zs[1] - zs[0]), 0, len(zs) - 1.000001)
    fw = np.clip((w - ws[0]) / (ws[1] - ws[0]), 0, len(ws) - 1.000001)
    i = fz.astype(int); j = fw.astype(int); a = fz - i; b = fw - j
    return (1 - a) * (1 - b) * F[i, j] + a * (1 - b) * F[i + 1, j] + (1 - a) * b * F[i, j + 1] + a * b * F[i + 1, j + 1]


def run(variant, out, report):
    body = bpy.data.objects['body']; me = body.data
    assert not body.modifiers and np.allclose(np.array(body.matrix_world), np.eye(4))
    co = BE.world_co(body)
    ls, lt, lv = BE.topo(me)
    sc = bpy.data.objects['seam_core']; scc = BE.world_co(sc); sls, slt, slv = BE.topo(sc.data)
    before = co.copy(); dd_all = np.zeros(len(co)); rep = dict(variant=variant, sides={})
    for s in (-1, 1):
        reg = (co[:, 0] >= P['x_min']) & (s * co[:, 1] >= P['a_min']) & (co[:, 2] >= P['z0'] - 0.5) & \
              (co[:, 2] <= P['z1'] + 0.5)
        fm = np.maximum.reduceat(reg[lv].astype(np.int8), ls).astype(bool)
        sreg = (scc[:, 0] >= P['x_min']) & (s * scc[:, 1] >= P['a_min'] - 2) & (scc[:, 2] >= P['z0'] - 0.5)
        sfm = np.maximum.reduceat(sreg[slv].astype(np.int8), sls).astype(bool)
        zs, ws, T, K = table(s, BE.sub_bvh(co, ls, lt, lv, np.where(fm)[0]),
                             BE.sub_bvh(scc, sls, slt, slv, np.where(sfm)[0]))
        F = fill(zs, ws, T, K, variant)
        if CFG.get('dump'):
            np.savez(CFG['dump'].replace('.npz', '_%d.npz' % s), zs=zs, ws=ws, T=T, K=K, F=F)
        c0, d, e = frame(s)
        idx = np.where(reg)[0]; p = co[idx] - c0
        w = p @ e; t = p @ d; z = co[idx, 2]
        inside = (w >= ws[0]) & (w <= ws[-1]) & (z >= zs[0]) & (z <= zs[-1])
        f = np.where(inside, interp2(zs, ws, F, z, w), 0.0)
        depth = interp2(zs, ws, np.nan_to_num(T, nan=-1e3), z, w) - t
        f = np.where(depth < P['skin_depth'], f, 0.0)
        k = np.abs(f) > 1e-6
        co[idx[k]] += f[k, None] * d[None, :]
        dd_all[idx[k]] = f[k]
        dz, dat = dent_z(zs, ws, T, K, F)
        fl = foot(zs, ws, T, K, F)
        rep['sides'][str(s)] = dict(moved=int(k.sum()), fill_max=round(float(F.max()), 4), dent=round(dz, 4), dent_at=dat, **fl,
                                    fill_p99=round(float(np.percentile(F[F > 1e-4], 99)), 4) if (F > 1e-4).any() else 0)
    me.vertices.foreach_set('co', co.ravel()); me.update()
    idx = np.where(np.abs(dd_all) > 1e-6)[0]
    moved = {'body': dict(idx=idx, before=before, dd=dd_all[idx])}
    if variant == 'ctl_flip':
        moved['body']['topo0'] = BE.topo(me)
        mv = np.zeros(len(co), bool); mv[idx] = True; n = 0
        for f in me.polygons:
            if n >= 30:
                break
            if mv[f.vertices[0]] and f.index % 97 == 0:
                f.flip(); n += 1
        me.update(); rep['ctl_flipped'] = n
    rep['moved_body'] = int(len(idx))
    rep['move_range_body'] = [round(float(dd_all[idx].min()), 4), round(float(dd_all[idx].max()), 4)] if len(idx) else [0, 0]
    BE.audit(rep, moved)
    for sk, sv in rep['sides'].items():
        if sv['dent'] > P['dent_tol']:
            rep['fail'].append('side %s: dent %.3f mm at (z, w) %s' % (sk, sv['dent'], sv['dent_at']))
        if sv['foot_lean_gain'] > P['foot_lean_tol']:
            rep['fail'].append('side %s: foot leans out %.3f more than Step 168' % (sk, sv['foot_lean_gain']))
        if sv['foot_curv_new'] > sv['foot_curv_old'] + P['foot_curv_tol']:
            rep['fail'].append('side %s: foot curvature %.2f > old %.2f + tol' % (sk, sv['foot_curv_new'], sv['foot_curv_old']))
    print('BOOTFACET', json.dumps(rep))
    if report:
        Path(report).write_text(json.dumps(rep, indent=1))
    if rep['fail'] and variant == 'cand':
        sys.exit('bootfacet audit failed: ' + '; '.join(rep['fail']))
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
