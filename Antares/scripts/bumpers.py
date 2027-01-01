"""Fair the painted bumper mouldings (owner remark R48: smooth, taut body-colour bumpers).

    Blender -b BASE.blend --python-exit-code 1 -P bumpers.py -- build OUT.blend [--report OUT.json]
    Blender -b X.blend    --python-exit-code 1 -P bumpers.py -- metrics OUT.json

Each bumper is a sweep: a cross-section carried along a plan curve round the car end. Vertices get a
station s (arc length along the smoothed plan footprint) and a plan offset. The fairing moves are smooth
functions of the station, so no new noise can appear:
  edge  the lower edge height z_low(s) is fitted with a robust Gaussian-weighted quadratic along s
        (sigma SIG); the band within EDGE_UP mm above the edge moves vertically by the difference;
  face  per 0.25 mm height row, the outer plan offset o(s) is fitted the same way; the outer layer moves
        along the plan normal by the difference (features that differ by more than ~1 mm, such as lamp
        recesses, are outliers and stay);
  slot  the top edge of the front lower intake is fitted with one robust quadratic across the slot, so
        it runs straight and parallel to the bottom edge; the edge band moves vertically.
Long curves (corner wrap, the lower-edge sweep) are kept because a quadratic follows them. Vertices near
the rubbing strips do not move (strips stay seated); any move toward another object stops CLEAR short;
moves are capped at CAP (CAP_SLOT for the slot edge). Everything is chosen by coordinates.
"""
import json
import sys

import numpy as np

SIG = 8.0          # mm, Gaussian width along the plan curve
BIN = 0.5          # mm station bins
ZBIN = 0.25        # mm height rows (face)
EDGE_UP = 2.5      # mm above the lower edge that follows it
CAP = 0.35         # mm, largest move (edge, face)
CAP_SLOT = 0.55    # mm, largest move of the slot top edge
CLEAR = 0.05       # mm left toward other objects
STRIPS = ('strip_front', 'strip_rear', 'strip_side')
STRIP_FREE = (0.5, 1.5)   # mm from a strip: frozen below, free above

# region: host object, plan-curve centre x, end sign, coordinate weight box, operations
REGIONS = {
    # the skin's own lower edge is already fair; face fairing of it printed a highlight line at its
    # lower fold and a saw on the rim, so it is measured only
    'rear_skin': dict(obj='bumper_rear_skin', cx=45.0, end=+1, ops=()),
    'rear_apron': dict(obj='body', cx=45.0, end=+1, box=dict(x=(46.0, 48.0), z=(13.0, 12.4)), ops=('edge',)),
    'front_chin': dict(obj='spoiler_front', cx=-45.0, end=-1, ops=('edge', 'face')),
    'front_slot': dict(obj='body', cx=-45.0, end=-1, box=dict(x=(-72.0, -72.8), z=(12.2, 11.8), y=(11.8, 11.0)),
                       ops=('slot',), slot=dict(z_ledge=(10.2, 11.4), z_top_fade=(11.35, 11.0))),
}


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def chin_return(points, cfg):
    """Roll the five exposed flange rows between the original body contacts."""
    from scipy.interpolate import CubicSpline

    sections = points.copy().reshape(709, 26, 3)
    k = np.arange(601, 644)

    def curve(key):
        stations, offsets = np.asarray(cfg[key]).T
        return CubicSpline(stations, offsets, bc_type='clamped')(k)

    depth = curve('tuck_mm')
    depth[k >= 640] = 0  # the flange runs out and turns back on itself
    depth += .082 * smoothstep(600, 602, k) * smoothstep(612, 604, k)
    lift = curve('lift_mm')
    roll = smoothstep(600, 613, k) * smoothstep(636, 624, k)

    def axis(v):
        n = v[:, 13, :2] - v[:, 15, :2]
        return n / np.linalg.norm(n, axis=1)[:, None]

    for side in (k, 708 - k):
        v = sections[side]
        n = axis(v)
        run = np.einsum('kij,kj->ki', v[:, :, :2] - v[:, 9:10, :2], n)
        weights = np.tile([.44, .945, 1., 1., 1.], (len(k), 1))
        weights[:, 4] = (run[:, 14] - run[:, 15]) / (run[:, 13] - run[:, 15])
        v[:, 10:15, :2] -= n[:, None, :] * depth[:, None, None] * weights[:, :, None]
        v[:, 10:15, 2] += lift[:, None] * [.66, .95, 1., 1., 1.]

        # Construct the underside from the seated, mesh-precision tip, not the old shelf.
        v = v.astype('f').astype(float)
        n = axis(v)
        width = np.maximum(np.einsum('ij,ij->i', v[:, 12, :2] - v[:, 9, :2], n), 0)
        for row, inset, fraction in ((10, .055, 0.), (11, .018, .56)):
            target = v[:, 12].copy()
            target[:, :2] -= np.minimum(inset, .27 * width)[:, None] * n
            target[:, 2] = v[:, 9, 2] + fraction * (v[:, 12, 2] - v[:, 9, 2])
            v[:, row] += roll[:, None] * (target - v[:, row])
        sections[side] = v
    return sections.reshape(-1, 3).astype('f')


def mesh_arrays(o):
    me = o.data
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V)
    N = np.empty(len(me.vertices) * 3); me.vertex_normals.foreach_get('vector', N)
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', T)
    return V.reshape(-1, 3), N.reshape(-1, 3), T.reshape(-1, 3)


def region_weight(V, reg):
    w = np.ones(len(V))
    b = reg.get('box')
    if b:
        w *= smoothstep(*b['x'], V[:, 0]) * smoothstep(*b['z'], V[:, 2])
        if 'y' in b:
            w *= smoothstep(*b['y'], np.abs(V[:, 1]))
    return w


def plan_curve(P2, cx, end):
    """outer plan footprint as a smooth mirror-symmetric polyline (resampled at 0.2 mm)"""
    d = P2 - np.array([cx, 0.0])
    phi = np.arctan2(np.abs(d[:, 1]), end * d[:, 0])          # 0 on the centreline, + toward the sides
    r = np.hypot(d[:, 0], d[:, 1])
    bins = np.radians(np.arange(0.0, 100.5, 0.5))
    rb = np.full(len(bins), np.nan)
    k = np.clip(np.round(np.degrees(phi) / 0.5).astype(int), 0, len(bins) - 1)
    np.fmax.at(rb, k, r)
    ok = ~np.isnan(rb)
    last = np.flatnonzero(ok).max()
    rb = np.interp(bins, bins[ok], rb[ok])[:last + 1]; bins = bins[:last + 1]
    full_phi = np.concatenate([-bins[:0:-1], bins]); full_r = np.concatenate([rb[:0:-1], rb])
    g = np.exp(-0.5 * (np.arange(-24, 25) / 8.0) ** 2); g /= g.sum()          # ~4 deg Gaussian
    pad = np.pad(full_r, 24, mode='edge'); full_r = np.convolve(pad, g, mode='valid')
    C = np.stack([cx + end * full_r * np.cos(full_phi), full_r * np.sin(full_phi)], 1)
    seg = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    s = np.arange(0.0, seg[-1], 0.2)
    C = np.stack([np.interp(s, seg, C[:, 0]), np.interp(s, seg, C[:, 1])], 1)
    Tg = np.gradient(C, axis=0); Tg /= np.linalg.norm(Tg, axis=1)[:, None]
    Nc = np.stack([Tg[:, 1], -Tg[:, 0]], 1)
    if np.mean(np.sum(Nc * (C - np.array([cx, 0.0])), 1)) < 0:
        Nc = -Nc
    return s, C, Nc


def project(P2, s, C, Nc):
    """station (arc length) and plan offset of each point"""
    j = np.empty(len(P2), np.int64)
    for a in range(0, len(P2), 4000):
        q = P2[a:a + 4000]
        j[a:a + 4000] = np.argmin(((q[:, None, :] - C[None]) ** 2).sum(2), 1)
    Tg = np.stack([-Nc[:, 1], Nc[:, 0]], 1)
    rel = P2 - C[j]
    return s[j] + np.sum(rel * Tg[j], 1), np.sum(rel * Nc[j], 1)


def loess(x, y, ok, sigma, deg=2, iters=3, tuk=1.0):
    """robust (Tukey, zero beyond tuk mm) Gaussian-weighted local polynomial; nan where data are thin"""
    y0 = np.where(ok, y, 0.0)
    rob = ok.astype(float)
    dx = x[None, :] - x[:, None]
    G = np.exp(-0.5 * (dx / sigma) ** 2) * (np.abs(dx) <= 3 * sigma)
    P = np.stack([dx ** k for k in range(deg + 1)], 2)
    for _ in range(iters):
        W = G * rob[None, :]
        M = np.einsum('ij,ijk,ijl->ikl', W, P, P) + np.eye(deg + 1) * 1e-9
        fit = np.linalg.solve(M, np.einsum('ij,ijk,j->ik', W, P, y0)[..., None])[:, 0, 0]
        rob = ok * np.clip(1 - (np.where(ok, y - fit, 0.0) / tuk) ** 2, 0, 1) ** 2
    cover = (G * ok[None, :]).sum(1) / G.sum(1)
    fit[cover < 0.35] = np.nan
    return fit, rob


def gsmooth(v, m, sig_bins, axis=0):
    """normalised Gaussian smoothing of v with mask m along one axis"""
    r = int(3 * sig_bins) + 1
    g = np.exp(-0.5 * (np.arange(-r, r + 1) / sig_bins) ** 2)
    f = lambda a: np.apply_along_axis(lambda q: np.convolve(q, g, 'same'), axis, a)
    num, den = f(v * m), f(m.astype(float))
    return np.where(den > 1e-9, num / np.maximum(den, 1e-9), 0.0), den / g.sum()


def bins_of(st, s0, n):
    return np.clip(((st - s0) / BIN).astype(int), 0, n - 1)


def op_edge(st, off, z, sb, R):
    n = len(sb); k = bins_of(st, sb[0], n)
    o_out = np.full(n, -np.inf); np.maximum.at(o_out, k, off)
    ok = np.isfinite(o_out)
    o_fit, _ = loess(sb, np.where(ok, o_out, 0), ok, 3.0, tuk=5.0)
    o_fit = np.where(np.isnan(o_fit), np.where(ok, o_out, 0), o_fit)
    band = off > o_fit[k] - 3.0
    zl = np.full(n, np.inf); np.minimum.at(zl, k[band], z[band])
    ok = np.isfinite(zl)
    fit, rob = loess(sb, np.where(ok, zl, 0), ok, SIG, tuk=1.0)
    good = ok & ~np.isnan(fit)
    dz = np.where(good, np.clip(np.nan_to_num(fit) - np.where(ok, zl, 0), -CAP, CAP), 0.0)
    dz, cov = gsmooth(dz, good, 2.0)
    dz *= smoothstep(0.5, 0.9, cov)
    # smooth reference edge for the falloff (raw per-bin minima jitter bin to bin and would print a saw)
    zs, _ = loess(sb, np.where(ok, zl, 0), ok, 1.5, deg=1, iters=1, tuk=9.0)
    zs = np.where(np.isnan(zs), np.interp(sb, sb[ok], zl[ok]), zs)
    zlv = np.interp(st, sb, zs)
    of = np.interp(st, sb, o_fit)
    f = (1 - smoothstep(0.0, EDGE_UP, z - zlv)) * smoothstep(of - 4.0, of - 3.0, off)
    R['edge_rms_before'] = round(float(np.sqrt(np.mean((zl[good] - fit[good]) ** 2))), 4)
    return np.interp(st, sb, dz) * f


def op_face(st, off, z, Nh, sb, R):
    n = len(sb); k = bins_of(st, sb[0], n)
    zb = np.arange(z.min(), z.max() + ZBIN, ZBIN); nz = len(zb)
    kz = np.clip(((z - zb[0]) / ZBIN).astype(int), 0, nz - 1)
    O = np.full((n, nz), -np.inf); np.maximum.at(O, (k, kz), off)
    ok = np.isfinite(O)
    D = np.zeros((n, nz)); M = np.zeros((n, nz), bool); res = []
    for j in range(nz):
        if ok[:, j].sum() < 8:
            continue
        fit, rob = loess(sb, np.where(ok[:, j], O[:, j], 0), ok[:, j], SIG, tuk=1.0)
        g = ok[:, j] & ~np.isnan(fit) & (rob > 0.3)
        D[g, j] = np.clip(fit[g] - O[g, j], -CAP, CAP); M[g, j] = True
        res.append(fit[g] - O[g, j])
    D, cov = gsmooth(D, M, 2.0, 0)
    D, cov2 = gsmooth(D, M, 1.5, 1)
    D *= smoothstep(0.5, 0.9, cov) * smoothstep(0.5, 0.9, cov2)
    Os, _ = gsmooth(np.where(ok, O, 0.0), ok, 1.0, 0)
    Os, _ = gsmooth(Os, ok, 1.0, 1)
    ov = bilerp(Os, (st - sb[0]) / BIN - 0.5, (z - zb[0]) / ZBIN - 0.5)
    # outer skin only, and only where it faces outward: the rim that turns under stays put
    f = smoothstep(ov - 0.8, ov - 0.3, off) * smoothstep(0.6, 0.9, Nh)
    r = np.concatenate(res) if res else np.zeros(1)
    R['face_rms_before'] = round(float(np.sqrt(np.mean(r ** 2))), 4)
    return bilerp(D, (st - sb[0]) / BIN - 0.5, (z - zb[0]) / ZBIN - 0.5) * f


def bilerp(G, u, v):
    """bilinear lookup of grid G at fractional cell indices (u, v)"""
    u = np.clip(u, 0, G.shape[0] - 1.001); v = np.clip(v, 0, G.shape[1] - 1.001)
    i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    return (G[i, j] * (1 - a) * (1 - b) + G[i + 1, j] * a * (1 - b) + G[i, j + 1] * (1 - a) * b + G[i + 1, j + 1] * a * b)


def op_slot(st, off, z, N, sb, reg, R):
    sl = reg['slot']
    n = len(sb); k = bins_of(st, sb[0], n)
    led = (N[:, 2] < -0.6) & (z > sl['z_ledge'][0]) & (z < sl['z_ledge'][1])
    ze = np.full(n, np.nan)
    for i in np.unique(k[led]):
        ze[i] = np.median(z[led & (k == i)])
    ok = ~np.isnan(ze)
    cur, _ = loess(sb, np.nan_to_num(ze), ok, 1.0, iters=1, tuk=9.0)
    tgt, _ = loess(sb, np.nan_to_num(ze), ok, 40.0, deg=0, tuk=0.25)
    good = ok & ~np.isnan(cur) & ~np.isnan(tgt)
    dz = np.where(good, np.clip(np.nan_to_num(tgt) - np.nan_to_num(cur), -CAP_SLOT, CAP_SLOT), 0.0)
    dz, cov = gsmooth(dz, good, 2.0)
    dz *= smoothstep(0.5, 0.9, cov)
    zc = np.interp(st, sb[good], cur[good])
    f = 1 - smoothstep(0.5, 1.2, np.abs(z - zc))
    f *= smoothstep(sl['z_top_fade'][0], sl['z_top_fade'][1], z)
    R['slot_edge_before'] = dict(min=round(float(np.nanmin(cur[good])), 3), max=round(float(np.nanmax(cur[good])), 3),
                                 target=round(float(np.nanmedian(tgt[good])), 3))
    return np.interp(st, sb, dz) * f


def fair_region(bpy, name, reg, R):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    o = bpy.data.objects[reg['obj']]
    if not reg['ops']:
        R[name] = dict(object=o.name, moved=0, note='measured only')
        return
    V, N, T = mesh_arrays(o)
    wreg = region_weight(V, reg)
    idx = np.flatnonzero(wreg > 0)
    P = V[idx]; Nv = N[idx]
    lo, hi = P.min(0) - 1, P.max(0) + 1
    s, C, Nc = plan_curve(P[:, :2], reg['cx'], reg['end'])
    st, off = project(P[:, :2], s, C, Nc)
    sb = np.arange(s[0], s[-1] + BIN, BIN)
    Rr = {}
    move = np.zeros((len(P), 3))
    jn = np.clip(np.round(st / 0.2).astype(int), 0, len(s) - 1)
    for op in reg['ops']:
        if op == 'edge':
            move[:, 2] += op_edge(st, off, P[:, 2], sb, Rr)
        elif op == 'face':
            Nh = (Nv[:, :2] * Nc[jn]).sum(1)
            d = op_face(st, off, P[:, 2], Nh, sb, Rr)
            move[:, :2] += d[:, None] * Nc[jn]
        elif op == 'slot':
            move[:, 2] += op_slot(st, off, P[:, 2], Nv, sb, reg, Rr)
    w = wreg[idx]
    # strips stay seated: no move near them; other objects: stop CLEAR short
    strips, others = [], []
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.name == o.name or not ob.visible_get():
            continue
        Vo, _, To = mesh_arrays(ob)
        keep = ((Vo[To] >= lo) & (Vo[To] <= hi)).all(2).any(1)
        if keep.any():
            t = BVHTree.FromPolygons(Vo.tolist(), To[keep].tolist(), epsilon=0.0)
            (strips if ob.name in STRIPS else others).append(t)
    act = np.flatnonzero(np.linalg.norm(move, axis=1) * w > 1e-6)
    if strips:
        dmin = np.full(len(P), 1e9)
        for t in strips:
            for i in act:
                h = t.find_nearest(P[i].tolist(), STRIP_FREE[1] + 0.1)
                if h[0] is not None:
                    dmin[i] = min(dmin[i], h[3])
        w = w * smoothstep(STRIP_FREE[0], STRIP_FREE[1], dmin)
    move *= w[:, None]
    mag = np.linalg.norm(move, axis=1)
    lim = 0
    for i in np.flatnonzero(mag > 1e-6):
        dirn = Vector(move[i] / mag[i]); p = Vector(P[i].tolist())
        best = mag[i]
        for t in others:
            h = t.ray_cast(p, dirn, best + CLEAR)
            if h[0] is not None:
                best = min(best, max(0.0, h[3] - CLEAR))
        if best < mag[i] - 1e-9:
            lim += 1
            move[i] *= best / mag[i]
    mag = np.linalg.norm(move, axis=1)
    Vn = V.copy(); Vn[idx] += move
    o.data.vertices.foreach_set('co', Vn.ravel())
    o.data.update()
    Rr.update(object=o.name, region_verts=int(len(idx)), moved=int((mag > 1e-3).sum()),
              max_move=round(float(mag.max()), 4), p99_move=round(float(np.percentile(mag[mag > 1e-3], 99)) if (mag > 1e-3).any() else 0.0, 4),
              limited_by_clearance=int(lim))
    R[name] = Rr
    print('FAIR', name, json.dumps(Rr))


def build(out, report=None):
    import bpy
    R = dict(sig=SIG, cap=CAP, cap_slot=CAP_SLOT)
    for name, reg in REGIONS.items():
        fair_region(bpy, name, reg, R)
    if report:
        json.dump(R, open(report, 'w'), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)


def metrics(out):
    """lower-edge and face waviness along each bumper (residual from a 12 mm-wide quadratic trend)"""
    import bpy
    res = {}
    for name, reg in REGIONS.items():
        o = bpy.data.objects[reg['obj']]
        V, N, _ = mesh_arrays(o)
        sel = region_weight(V, reg) > 0.99
        if 'box' in reg:   # keep the selection fixed when a fairing move crosses the box edge
            sel &= V[:, 2] < min(reg['box']['z']) - 0.5
        P = V[sel]
        s, C, Nc = plan_curve(P[:, :2], reg['cx'], reg['end'])
        st, off = project(P[:, :2], s, C, Nc)
        bins = np.arange(s[0] + 3, s[-1] - 3, 0.5)
        k = np.digitize(st, bins)
        zlow = np.full(len(bins) + 1, np.nan); outer = np.full(len(bins) + 1, np.nan)
        np.fmin.at(zlow, k, P[:, 2]); np.fmax.at(outer, k, off)
        out_r = {}
        for lab, prof in (('lower_edge_z', zlow[1:-1]), ('plan_outer', outer[1:-1])):
            ok = ~np.isnan(prof)
            x, y = bins[:-1][ok], prof[ok]
            r = []
            for i in range(len(x)):
                m = np.abs(x - x[i]) <= 6
                cf = np.polyfit(x[m] - x[i], y[m], 2)
                r.append(y[i] - cf[-1])
            r = np.array(r)
            out_r[lab] = dict(rms_wave=round(float(np.sqrt(np.mean(r ** 2))), 4),
                              max_wave=round(float(np.abs(r).max()), 4),
                              sign_changes_slope=int(np.sum(np.diff(np.sign(np.diff(np.convolve(y, np.ones(3) / 3, 'valid')))) != 0)))
        if 'slot' in reg:
            led = (N[sel][:, 2] < -0.6) & (P[:, 2] > reg['slot']['z_ledge'][0]) & (P[:, 2] < reg['slot']['z_ledge'][1])
            ze = [np.median(P[led & (np.abs(P[:, 1] - y) < 0.25), 2]) for y in np.arange(-10, 10.01, 0.5)
                  if (led & (np.abs(P[:, 1] - y) < 0.25)).any()]
            out_r['slot_top_edge_z'] = dict(min=round(float(np.min(ze)), 3), max=round(float(np.max(ze)), 3),
                                            range=round(float(np.ptp(ze)), 3))
        res[name] = out_r
    json.dump(res, open(out, 'w'), indent=1)
    print('METRICS', json.dumps(res))


def main(argv):
    if argv[0] == 'build':
        build(argv[1], argv[argv.index('--report') + 1] if '--report' in argv else None)
    elif argv[0] == 'metrics':
        metrics(argv[1])
    else:
        raise SystemExit('usage: build OUT.blend [--report OUT.json] | metrics OUT.json')


if __name__ == '__main__' and '--' in sys.argv:
    main(sys.argv[sys.argv.index('--') + 1:])
