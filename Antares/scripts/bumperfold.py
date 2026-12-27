"""Fair the false second moulding on the painted rear bumper skin (R55 catalogue S61-12, owner remark R55).

    Blender -b BASE.blend --python-exit-code 1 -P bumperfold.py -- build OUT.blend [--report OUT.json] [--fallback] [--dry]
    Blender -b X.blend    --python-exit-code 1 -P bumperfold.py -- check OUT.json

The side face of `bumper_rear_skin` carries a small inward step (a riser ~0.1-0.35 mm high over ~0.25 mm of
height) a little below the rubbing strip. Its downward-facing riser renders as a dark second moulding that the
photographs do not show. Inside a coordinate box on both sides, x and z of every vertex are held and only |y|
moves. At stations every `station_dx` mm along x the outer profile |y|(z) is ray-sampled, the concave fold
(largest positive curvature) is traced, and across +-`window_half` mm of the fold the profile is replaced by the
discrete minimum integrated squared curvature curve that keeps `pin_samples` samples at each end (value, slope
and curvature match the untouched surface). Outward |dy| is limited to `cap`; inward |dy| to `cap` too, except in
the rear `zone`, where the riser is deepest and the inward limit rises with a C2 quintic to `zone.cap_in`. The
correction is scaled per station to those limits, smoothed along x (and rescaled so smoothing cannot carry it
past a limit), interpolated between stations with a natural cubic spline (C2), faded to zero with a quintic
between `full_x` and the box ends, and held at zero within `pin_neighbour` of contact seats with other objects,
boundary loops and the rubbing strip. Nothing outside the box moves. `--fallback` widens the window to
`window_half_fallback` and solves the minimum-curvature curve under the limits as a constrained problem.
The build stops on an open boundary inside the box, a missing station or window sample, or any limit exceeded.
All inputs come from agents/ref/bumperfold.json and agents/ref/cameras/.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REF = HERE.parent / 'agents' / 'ref'
CFG = json.loads((REF / 'bumperfold.json').read_text())


def quintic(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mesh_arrays(o):
    me = o.data
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V)
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', T)
    E = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get('vertices', E)
    return V.reshape(-1, 3), T.reshape(-1, 3), E.reshape(-1, 2)


def cap_in(x):
    """inward |dy| limit: `cap` outside the rear zone, rising with a C2 quintic over `ramp` mm to `cap_in` inside it"""
    z = CFG['zone']
    return CFG['cap'] + (z['cap_in'] - CFG['cap']) * quintic((np.asarray(x, float) - z['x'][0]) / z['ramp'])


def spline_coef(xs, Y):
    """natural cubic spline second derivatives along axis 0 (C2 interpolation between stations)"""
    n = len(xs); h = np.diff(xs)
    A = np.zeros((n, n)); r = np.zeros((n,) + Y.shape[1:])
    A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = (h[i - 1], 2 * (h[i - 1] + h[i]), h[i])
        r[i] = 6 * ((Y[i + 1] - Y[i]) / h[i] - (Y[i] - Y[i - 1]) / h[i - 1])
    return np.linalg.solve(A, r.reshape(n, -1)).reshape(Y.shape)


def spline_eval(xs, Y, M, x):
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2); h = xs[i + 1] - xs[i]
    a = (xs[i + 1] - x) / h; b = (x - xs[i]) / h
    ex = (slice(None),) + (None,) * (Y.ndim - 1)
    a, b, h = a[ex], b[ex], h[ex]
    return a * Y[i] + b * Y[i + 1] + ((a ** 3 - a) * M[i] + (b ** 3 - b) * M[i + 1]) * h * h / 6


def fade_x(x):
    (b0, b1), (f0, f1) = CFG['box']['x'], CFG['full_x']
    return quintic((x - b0) / (f0 - b0)) * quintic((b1 - x) / (b1 - f1))


def profile(bvh, side, x, zs):
    """outer |y| and face normal of the skin at (x, z), ray from outside toward the centre plane"""
    from mathutils import Vector
    Y = np.full(len(zs), np.nan); N = np.full((len(zs), 3), np.nan)
    ry = CFG['ray_y']
    for i, z in enumerate(zs):
        p, n, _, _ = bvh.ray_cast(Vector((x, side * ry, z)), Vector((0.0, -side, 0.0)), 2 * ry)
        if p is not None:
            Y[i] = abs(p.y); N[i] = (n.x, n.y, n.z)
    return Y, N


def fold_z(zs, Y):
    lo, hi = CFG['fold_search_z']
    k = max(1, int(round(0.015 / CFG['profile_dz'])))
    g = np.exp(-0.5 * (np.arange(-3 * k, 3 * k + 1) / k) ** 2); g /= g.sum()
    Ys = np.convolve(np.pad(Y, 3 * k, mode='edge'), g, 'valid')
    d2 = np.gradient(np.gradient(Ys, zs), zs)
    m = (zs >= lo) & (zs <= hi)
    return float(zs[m][np.argmax(d2[m])]), float(d2[m].max())


def min_curvature(y0, npin, cap=None, iters=2000):
    """discrete minimum sum of squared second differences; npin samples fixed at each end.
    With cap=(inward, outward): the same objective under -inward <= y - y0 <= outward, solved exactly by a primal
    active-set method (feasible start y0, blocking-step additions, release on a wrong-sign multiplier)."""
    n = len(y0)
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = (1.0, -2.0, 1.0)
    pin = np.zeros(n, bool); pin[:npin] = pin[-npin:] = True

    def solve(fixed, val):
        free = ~fixed
        y = val.copy(); y[free] = np.linalg.lstsq(D[:, free], -D[:, fixed] @ val[fixed], rcond=None)[0]
        return y
    if cap is None:
        return solve(pin, y0.copy())
    lo, hi = y0 - cap[0], y0 + cap[1]
    y = y0.copy(); act = np.zeros(n, np.int8)            # -1 at lower bound, +1 at upper bound
    for _ in range(iters):
        fixed = pin | (act != 0)
        val = np.where(act > 0, hi, np.where(act < 0, lo, y))
        ys = solve(fixed, val)
        step = ys - y
        with np.errstate(divide='ignore', invalid='ignore'):
            tu = np.where(step > 1e-15, (hi - y) / step, np.inf); tl = np.where(step < -1e-15, (lo - y) / step, np.inf)
        t = np.minimum(tu, tl); t[fixed] = np.inf
        k = int(np.argmin(t))
        if t[k] < 1.0:
            y = y + max(t[k], 0.0) * step
            act[k] = 1 if tu[k] <= tl[k] else -1
            y[k] = hi[k] if act[k] > 0 else lo[k]
            continue
        y = ys
        g = D.T @ (D @ y)                                  # gradient (half) of the objective
        wrong = np.where(act > 0, g, np.where(act < 0, -g, -np.inf))   # >0: the bound pushes the wrong way
        k = int(np.argmax(wrong))
        if wrong[k] <= 1e-12 * max(1.0, np.abs(g).max()):
            return y
        act[k] = 0
    raise SystemExit('STOP: constrained minimum-curvature solve did not settle')


def solve_side(bvh, side, fallback, R):
    dz = CFG['profile_dz']
    hw = CFG['window_half_fallback'] if fallback else CFG['window_half']
    x0, x1 = CFG['box']['x']
    xs = np.arange(x0, x1 + 1e-9, CFG['station_dx'])
    zs = np.arange(CFG['box']['z'][0], CFG['box']['z'][1] + 1e-9, dz)
    u = np.arange(-hw, hw + dz / 2, dz)
    zf = np.zeros(len(xs)); C = np.zeros((len(xs), len(u))); raw_max = np.zeros(len(xs)); alpha = np.ones(len(xs))
    for i, x in enumerate(xs):
        Y, _ = profile(bvh, side, x, zs)
        ylo, yhi = CFG['box']['abs_y']
        if not np.isfinite(Y).all() or (Y < ylo).any() or (Y > yhi).any():
            raise SystemExit('STOP: missing or nonfinite station x=%.2f side %d' % (x, side))
        zf[i], _ = fold_z(zs, Y)
    # the traced fold, lightly de-jittered (median of 3) before the window is placed
    zfm = zf.copy(); zfm[1:-1] = np.median(np.stack([zf[:-2], zf[1:-1], zf[2:]]), 0)
    for i, x in enumerate(xs):
        zw = zfm[i] + u
        if zw[0] < CFG['box']['z'][0] or zw[-1] > CFG['box']['z'][1]:
            raise SystemExit('STOP: fold window leaves the box at x=%.2f' % x)
        y0, _ = profile(bvh, side, x, zw)
        if not np.isfinite(y0).all():
            raise SystemExit('STOP: missing window sample x=%.2f side %d' % (x, side))
        cin, cout = cap_in(x) * CFG['solve_margin'], CFG['cap'] * CFG['solve_margin']
        if fallback:
            y = min_curvature(y0, CFG['pin_samples'], cap=(cin, cout))
        else:
            y = min_curvature(y0, CFG['pin_samples'])
        c = y - y0
        raw_max[i] = np.abs(c).max()
        alpha[i] = min(1.0, cin / max(-c.min(), 1e-12), cout / max(c.max(), 1e-12))
        C[i] = c * alpha[i]
    sig = CFG['smooth_x_sigma'] / CFG['station_dx']
    r = int(3 * sig) + 1
    g = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2)
    num = np.array([np.convolve(C[:, j], g, 'same') for j in range(len(u))]).T
    den = np.convolve(np.ones(len(xs)), g, 'same')[:, None]
    Cs = num / den
    # smoothing can carry the larger zone correction past the zone start: rescale by a min-filtered, smoothed
    # factor (each smoothed value is bounded by the station's own factor, so the limit holds and stays smooth)
    cin_s, cout_s = cap_in(xs) * CFG['solve_margin'], CFG['cap'] * CFG['solve_margin']
    ex = np.maximum((-Cs).max(1) / cin_s, Cs.max(1) / cout_s)
    a0 = np.minimum(1.0, 1.0 / np.maximum(ex, 1e-12))
    amin = np.array([a0[max(0, k - r):k + r + 1].min() for k in range(len(xs))])
    beta = np.convolve(amin, g, 'same') / np.convolve(np.ones(len(xs)), g, 'same')
    Cs = Cs * beta[:, None]
    R['side%+d' % side] = dict(stations=len(xs), fold_z=[round(float(v), 4) for v in zfm],
                               station_x=[round(float(v), 3) for v in xs],
                               raw_max_correction=[round(float(v), 4) for v in raw_max],
                               cap_scale=[round(float(v), 4) for v in alpha], smooth_scale=[round(float(v), 4) for v in beta],
                               cap_in=[round(float(v), 4) for v in cap_in(xs)], window_half=hw)
    return xs, zfm, u, Cs


def sample_grid(xs, zf, u, Cs, x, z):
    """C2 (natural cubic spline) in x for the fold line and the correction rows, linear in the .005 mm u grid"""
    x = np.clip(x, xs[0], xs[-1])
    zfx = spline_eval(xs, zf, spline_coef(xs, zf), x)
    Cx = spline_eval(xs, Cs, spline_coef(xs, Cs), x)
    uu = z - zfx
    inside = np.abs(uu) <= u[-1]
    fu = np.clip((uu - u[0]) / (u[1] - u[0]), 0, len(u) - 1 - 1e-9)
    j = fu.astype(int); b = fu - j
    k = np.arange(len(x))
    c = Cx[k, j] * (1 - b) + Cx[k, j + 1] * b
    return np.where(inside, c, 0.0)


def outer_mask(bvh, V, side):
    from mathutils import Vector
    ry = CFG['ray_y']
    out = np.zeros(len(V), bool)
    for k, v in enumerate(V):
        p, _, _, _ = bvh.ray_cast(Vector((v[0], side * ry, v[2])), Vector((0.0, -side, 0.0)), 2 * ry)
        out[k] = p is not None and abs(abs(p.y) - abs(v[1])) < 2e-4
    return out


def build(out, report=None, fallback=False, dry=False):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    o = bpy.data.objects[CFG['object']]
    assert np.allclose(np.array(o.matrix_world), np.eye(4)), 'skin must have identity transform'
    assert not o.modifiers, 'skin must have no modifiers'
    V, T, E = mesh_arrays(o)
    bvh = BVHTree.FromPolygons(V.tolist(), T.tolist(), epsilon=0.0)
    bx, by, bz = CFG['box']['x'], CFG['box']['abs_y'], CFG['box']['z']
    inbox = ((V[:, 0] > bx[0]) & (V[:, 0] < bx[1]) & (np.abs(V[:, 1]) > by[0]) & (np.abs(V[:, 1]) < by[1])
             & (V[:, 2] > bz[0]) & (V[:, 2] < bz[1]))
    R = dict(fallback=bool(fallback), cfg=CFG)
    # pins: boundary loops, contact seats with any other mesh (strip included) and their neighbours
    cnt = np.zeros(len(V), np.int64)
    ekey = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    _, inv, ec = np.unique(ekey, axis=0, return_inverse=True, return_counts=True)
    bverts = np.unique(ekey[ec[inv.ravel()] == 1].ravel()) if (ec == 1).any() else np.zeros(0, np.int64)
    if inbox[bverts].any():
        raise SystemExit('STOP: open boundary inside the box (missing faces or station), %d vertices' % int(inbox[bverts].sum()))
    near = np.flatnonzero(((V[:, 0] > bx[0] - 1) & (V[:, 0] < bx[1] + 1) & (np.abs(V[:, 1]) > by[0] - 1)
                           & (V[:, 2] > bz[0] - 1) & (V[:, 2] < bz[1] + 1)))
    lo, hi = V[near].min(0) - 1, V[near].max(0) + 1
    seat = np.zeros(len(V), bool); seat[bverts] = True
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.name == o.name or not ob.visible_get():
            continue
        me = ob.evaluated_get(dg).to_mesh()
        W = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', W)
        M = np.array(ob.matrix_world); W = W.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        me.calc_loop_triangles()
        To = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', To)
        To = To.reshape(-1, 3)
        ob.evaluated_get(dg).to_mesh_clear()
        keep = ((W[To] >= lo) & (W[To] <= hi)).all(2).any(1)
        if not keep.any():
            continue
        t = BVHTree.FromPolygons(W.tolist(), To[keep].tolist(), epsilon=0.0)
        for k in near:
            h = t.find_nearest(Vector(V[k].tolist()), CFG['contact'])
            if h[0] is not None:
                seat[k] = True
                cnt[k] += 1
    S = V[seat]
    dseat = np.full(len(V), np.inf)
    for k in near:
        if len(S):
            dseat[k] = np.sqrt(((S - V[k]) ** 2).sum(1)).min()
    pin_w = smoothstep(CFG['pin_neighbour'], 2 * CFG['pin_neighbour'], dseat)
    R['seats_near_box'] = int(seat[near].sum()); R['boundary_verts'] = int(len(bverts))
    Vn = V.copy()
    moved_tot = 0
    for side in (-1, 1):
        xs, zf, u, Cs = solve_side(bvh, side, fallback, R)
        sel = inbox & (np.sign(V[:, 1]) == side)
        idx = np.flatnonzero(sel)
        outer = outer_mask(bvh, V[idx], side)
        idx = idx[outer]
        c = sample_grid(xs, zf, u, Cs, V[idx, 0], V[idx, 2]) * fade_x(V[idx, 0]) * pin_w[idx]
        if (c > CFG['cap'] + 1e-9).any() or (-c > cap_in(V[idx, 0]) + 1e-9).any() or (-c[V[idx, 0] < CFG['zone']['x'][0]] > CFG['cap'] + 1e-9).any():
            raise SystemExit('STOP: cap exceeded out %.4f in %.4f' % (c.max(), -c.min()))
        Vn[idx, 1] = side * (np.abs(V[idx, 1]) + c)
        m = np.abs(c) > 1e-6
        moved_tot += int(m.sum())
        pinned_active = int(((pin_w[idx] < 1) & (np.abs(sample_grid(xs, zf, u, Cs, V[idx, 0], V[idx, 2])) > 1e-6)).sum())
        R['side%+d' % side].update(outer_verts=int(len(idx)), moved=int(m.sum()), max_abs_dy=round(float(np.abs(c).max()), 5),
                                   max_out=round(float(c.max()), 5), max_in=round(float(-c.min()), 5),
                                   max_in_below_zone=round(float(-c[V[idx, 0] < CFG['zone']['x'][0]].min(initial=0)), 5),
                                   p99_abs_dy=round(float(np.percentile(np.abs(c[m]), 99)), 5) if m.any() else 0.0,
                                   moved_x=[round(float(V[idx][m, 0].min()), 3), round(float(V[idx][m, 0].max()), 3)] if m.any() else None,
                                   moved_z=[round(float(V[idx][m, 2].min()), 3), round(float(V[idx][m, 2].max()), 3)] if m.any() else None,
                                   pinned_in_window=pinned_active)
        R['side%+d' % side]['moved_index'] = [int(v) for v in idx[m]]
    a = R['side-1']; b = R['side+1']
    R['mirror_max_fold_z_diff'] = round(float(np.abs(np.array(a['fold_z']) - np.array(b['fold_z'])).max()), 4)
    o.data.vertices.foreach_set('co', Vn.ravel())
    o.data.update()
    R['moved_total'] = moved_tot
    print('BUMPERFOLD', json.dumps({k: v for k, v in R.items() if k not in ('cfg', 'side-1', 'side+1')}),
          json.dumps({s: {k: v for k, v in R[s].items() if k in ('outer_verts', 'moved', 'max_out', 'max_in', 'max_in_below_zone', 'moved_x', 'moved_z', 'pinned_in_window')}
                      for s in ('side-1', 'side+1')}), flush=True)
    if report:
        Path(report).write_text(json.dumps(R, indent=1))
    if not dry:
        bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    return R


def check(out):
    """geometric facts for check_fold: D camera-ray sections, mesh integrity, arrays for base/trial comparison"""
    import bpy
    from mathutils import Vector, Quaternion
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    sec = CFG['sections']
    j = json.loads((REF / 'cameras' / (sec['camera'] + '.json')).read_text())
    q = Quaternion(j['rotation_quat_wxyz']); f = j['lens_mm'] / j['sensor_width_mm'] * j['width']
    R = dict(file=bpy.data.filepath, sections={})
    for col, dp in zip(sec['columns'], CFG['d_sections']['points']):
        rows = []
        for y in range(sec['rows'][0], sec['rows'][1]):
            d = q @ Vector(((col + .5 - j['width'] * (.5 - j.get('shift_x', 0))) / f,
                            -(y + .5 - j['height'] / 2 - j['width'] * j.get('shift_y', 0)) / f, -1))
            ok, p, n, k, ob, _ = sc.ray_cast(dg, Vector(j['location']), d.normalized(), distance=3000)
            if not ok:
                raise SystemExit('STOP: section miss')
            me = ob.evaluated_get(dg).data
            rows.append(dict(uv=[col, y], object=ob.name, face=k, material=me.materials[me.polygons[k].material_index].name,
                             point_mm=list(p), face_normal=list(n)))
        n = np.array([r['face_normal'] for r in rows]); p = np.array([r['point_mm'] for r in rows])
        turn = np.degrees(np.arccos(np.clip((n[1:] * n[:-1]).sum(1), -1, 1)))
        zmid = (p[1:, 2] + p[:-1, 2]) / 2
        brk = np.abs(zmid - dp[2]) <= sec['break_half']
        R['sections']['x%d' % col] = dict(rows=rows, turns=turn.tolist(), max_turn_deg=float(turn.max()),
                                         max_turn_break_deg=float(turn[brk].max()),
                                         max_turn_z=float(zmid[np.argmax(turn)]),
                                         objects=sorted({r['object'] for r in rows}))
    o = bpy.data.objects[CFG['object']]
    V, T, E = mesh_arrays(o)
    P = V[T]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(cr, axis=1) / 2
    ekey = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    _, ec = np.unique(ekey, axis=0, return_counts=True)
    bvh = BVHTree.FromPolygons(V.tolist(), T.tolist(), epsilon=0.0)
    selfx = bvh.overlap(bvh)
    tv = [set(t) for t in T.tolist()]
    selfx = [(a, b) for a, b in selfx if a < b and not (tv[a] & tv[b])]
    inter = {}
    lo, hi = V.min(0) - 1, V.max(0) + 1
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.name == o.name or not ob.visible_get():
            continue
        me = ob.evaluated_get(dg).to_mesh()
        W = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', W)
        M = np.array(ob.matrix_world); W = W.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        me.calc_loop_triangles()
        To = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', To)
        To = To.reshape(-1, 3); ob.evaluated_get(dg).to_mesh_clear()
        keep = ((W[To] >= lo) & (W[To] <= hi)).all(2).any(1)
        if not keep.any():
            continue
        t = BVHTree.FromPolygons(W.tolist(), To[keep].tolist(), epsilon=0.0)
        inter[ob.name] = sorted(set(a for a, _ in bvh.overlap(t)))
    R['mesh'] = dict(verts=len(V), tris=len(T), open_edges=int((ec == 1).sum()), nonmanifold_edges=int((ec > 2).sum()),
                     collapsed_tris=int((area < 1e-9).sum()), min_area=float(area.min()),
                     self_crossing_pairs=len(selfx), self_crossing_faces=sorted(set([a for a, _ in selfx] + [b for _, b in selfx])),
                     crossing_faces_by_object={k: v for k, v in inter.items()})
    np.savez_compressed(str(Path(out).with_suffix('.npz')), V=V, T=T, N=cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-30)[:, None], area=area)
    Path(out).write_text(json.dumps(R, indent=1))
    print('BUMPERFOLD CHECK', json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ('rows', 'turns')} for k, v in R['sections'].items()}),
          json.dumps({k: v for k, v in R['mesh'].items() if k not in ('self_crossing_faces', 'crossing_faces_by_object')}),
          json.dumps({k: len(v) for k, v in inter.items()}), flush=True)


def main(argv):
    if argv[0] == 'build':
        build(argv[1], argv[argv.index('--report') + 1] if '--report' in argv else None, '--fallback' in argv, '--dry' in argv)
    elif argv[0] == 'check':
        check(argv[1])
    else:
        raise SystemExit('usage: build OUT.blend [--report OUT.json] [--fallback] | check OUT.json')


if __name__ == '__main__' and '--' in sys.argv:
    main(sys.argv[sys.argv.index('--') + 1:])
