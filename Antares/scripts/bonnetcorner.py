"""R55 C02: fair the front bonnet/wing corner locally, both sides (body paint skin only).

    Blender -b BASE.blend --python-exit-code 1 -P bonnetcorner.py -- build OUT.blend noswage     (publish command)
    Blender -b BASE.blend --python-exit-code 1 -P bonnetcorner.py -- build OUT.blend [noswage] [ridge|hole|repaint|flatswage]
    Blender -b ANY.blend  --python-exit-code 1 -P bonnetcorner.py -- measure OUT.json
    Blender -b ANY.blend  --python-exit-code 1 -P bonnetcorner.py -- render OUTDIR
    Blender -b STEP216.blend --python-exit-code 1 -P bonnetcorner.py -- wing-roll OUT.blend
    Blender -b STEP217.blend --python-exit-code 1 -P bonnetcorner.py -- wing-foot OUT.blend
    python3 bonnetcorner.py closeups BASE.json BASE_RENDER_DIR CAND_RENDER_DIR CLOSEUPS.json
    python3 bonnetcorner.py gates BASE.json CAND.json REPORT.json [CLOSEUPS.json]

Publish = `build OUT.blend noswage`: the zipper only. The swage-end taper was tried and lost blind (R55 P31 v2: the
tapered end read as a hook / curled fold in both swage photo triplets, b02/b03, 2/2 ballots), so the swage site is
skipped entirely (no correction, no sharp-flag clearing); its gate rows report "not applied" and a swage-untouched
row requires zero moved vertices inside the swage patches. `gates` exits 0 only when every row passes except the
rows under `known_fail` in the json, and those may not exceed their recorded values (any worsening fails).

Numbers live in agents/ref/bonnetcorner.json. Two sites, each scored per side on frozen world sections:
  zipper  the raised saw-tooth ridge on the wing roll outboard of the bonnet shut, above the indicator frame;
  swage   the pinch where the inner bonnet swage ends above the inner headlamp; the end is tapered, not removed.
Method. In each site's frozen frame (p0, normal n, section direction t, v = n x t; the other side is its mirror
image) a first-hit height field of `body` is read along -n on a regular (u, v) grid. The defect is re-surfaced
inside bands that follow the creases (zipper: A, the audit ridge, and B, the lower row toward the arch; swage: the
end) minus a guard ring around every non-paint cell (bonnet shut, lamp and indicator seams), so the skin is faired
on each side of the shut and never across it. Inside the region the height is a G1 biharmonic fill (minimum
squared Laplacian; fill_order 3 = triharmonic, tried and rejected) of the surrounding base skin: value and slope match at the border, so no fold forms there.
On-skin body vertices are projected along n onto the filled surface (this also removes sub-grid teeth); sharp-edge
flags left inside the moved skin are cleared. No vertex, face or material is added or removed; no other object
changes.
Variants (negative controls, must fail a gate): ridge  a 0.10 mm moulded ridge at a frozen zipper site;
  hole  the faces under one frozen core ray deleted;  repaint  the same faces painted Graphite;
  flatswage  the whole swage flattened (must fail the retained-path guard).
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

REF = Path(__file__).resolve().parent.parent / 'agents' / 'ref' / 'bonnetcorner.json'
CFG = json.loads(REF.read_text())
STEP216 = '39d466e06151e701d55903d4b7b9318a7c2c945443b4480871416d6d155a1d02'
STEP217 = 'bc705b2f8a9e1c6408e3c948ab176df27099cfd5638bef4c7fd0d0359e3564a2'


def wing_crest(p, normals, sharp, edges):
    """Fair the interrupted wing ridge above each front wheel (Step 205 input)."""
    from scipy.interpolate import CubicSpline
    from deckwindow import ease

    x, y, z = p[edges].mean(axis=1).T
    strip = sharp & (x > -57.4) & (x < -54.4) & (np.abs(y) > 26.6) & (z > 23) & (z < 23.8)
    marks = np.unique(edges[strip])
    x, y, z = p.T
    left, right = (marks[side * y[marks] > 0] for side in (-1, 1))
    left, right = (p[i[np.argsort(x[i])]] for i in (left, right))
    if strip.sum() != 20 or len(right) != 11 or not np.array_equal(left, right * [1, -1, 1]):
        raise ValueError('Expected the two isolated ten-edge wing creases')
    sharp[strip] = False

    # Continue the undamaged rail through the split segment, carrying the roll with it.
    guide = np.array([[-58.5725, 26.6025, 22.8204], [-57.8871, 26.7121, 23.0072],
                      [-53.209, 27.016, 23.630], [-52.086, 27.013, 23.692]])
    control = np.vstack((guide[:2], right, [-54.22, 27.016, 23.57], [-53.745, 27.016, 23.594], guide[2:]))
    ridge = CubicSpline(guide[:, 0], guide[:, 1:], bc_type='natural')
    old = CubicSpline(control[:, 0], control[:, 1:], bc_type='natural')
    ids = np.flatnonzero((x > guide[1, 0]) & (x < guide[2, 0]) & (np.abs(y) > 25) &
                         (z > 21) & (z < 26) & (y * normals[:, 1] > 5))
    u = x[ids]
    d = np.linalg.norm(np.c_[np.abs(y[ids]), z[ids]] - old(u), axis=1)
    w = ease(1.55, .2, d) * ease(guide[1, 0], -57.05, u) * ease(guide[2, 0], -54.15, u)
    q = p.copy()
    q[ids, 1:] += (ridge(u) - old(u)) * w[:, None] * np.c_[np.sign(y[ids]), np.ones_like(u)]
    return q


def wing_sections(x, u, height, triangles, stations, offsets):
    """Sample the outer envelope independently of the spacing of the wing mesh."""
    lo = x[triangles].min(1)
    hi = x[triangles].max(1)
    grid = np.full((len(stations), len(offsets)), -np.inf)
    for row, station in enumerate(stations):
        a = triangles[(lo <= station) & (hi > station)]
        b = np.roll(a, 1, axis=1)
        cut = (x[a] > station) != (x[b] > station)
        a, b = a[cut], b[cut]
        w = (station - x[a]) / (x[b] - x[a])
        left, right = (u[a] + w * (u[b] - u[a])).reshape(-1, 2).T
        h0, h1 = (height[a] + w * (height[b] - height[a])).reshape(-1, 2).T
        i, j = np.where((left[:, None] > offsets) != (right[:, None] > offsets))
        h = h0[i] + (offsets[j] - left[i]) * (h1[i] - h0[i]) / (right[i] - left[i])
        np.maximum.at(grid[row], j, h)
    if not np.isfinite(grid).all():
        raise ValueError('Incomplete wing section')
    return grid


def fade(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def wing_roll(p, faces):
    from scipy.interpolate import RectBivariateSpline
    from scipy.ndimage import gaussian_filter

    # Follow the rise of the crest. Its normal is about 22 degrees above horizontal.
    x, y, z = p.T
    s, c = np.sin(np.deg2rad(22)), np.cos(np.deg2rad(22))
    dz, dy = z - 23.73 - .102 * (x + 52), np.abs(y) - 26.96
    u, height = c * dz - s * dy, c * dy + s * dz
    stations = np.arange(-57.995, -40., .05)
    offsets = np.arange(-1.795, 1.81, .01)
    skin = (x > -60) & (x < -38) & (y > 24) & (height > -.9) & (abs(u) < 3)
    grid = wing_sections(x, u, height, faces[skin[faces].any(1)], stations, offsets)
    roll = gaussian_filter(grid, (.87 / .05, .30 / .01), mode='nearest')
    field = RectBivariateSpline(stations, offsets, roll)
    weight = fade(-57.9, -55.6, x) * fade(-42, -46, x) * fade(1.56, .68, abs(u))
    ids = np.flatnonzero((weight > 0) & (height >= -.86) & (abs(y) >= 24.9))
    d = weight[ids] * (field.ev(x[ids], u[ids]) - height[ids])
    # Blend from the crisper leading roll into the broader one above the wheel.
    target = p[ids, 1:] + np.column_stack((c * np.sign(y[ids]) * d, s * d))
    strength = .40 + .27 * fade(-54.65, -51., x[ids])
    q = p.copy()
    q[ids, 1:] += strength[:, None] * (target.astype(np.float32) - p[ids, 1:])
    return q.astype(np.float32).astype(float)


def wing_foot(p, faces, normals):
    """Ease the bend ahead of the front doors, stopping two rows before the joint."""
    from scipy.interpolate import CubicHermiteSpline, RectBivariateSpline
    from scipy.ndimage import gaussian_filter1d

    x, y, z = p.T
    stations = np.arange(-39.995, -32.21, .025)
    heights = np.arange(23.005, 28.61, .01)
    skin = (x > -44) & (x < -20) & (y > 22) & (z > 19) & (z < 33)
    grid = wing_sections(x, z, y, faces[skin[faces].any(1)], stations, heights)
    start, end = -37., -32.96
    anchors = [np.argmin(abs(stations - s)) for s in (start, end)]
    skin_y = gaussian_filter1d(grid, .08 / .01, axis=1)
    slopes = np.gradient(gaussian_filter1d(skin_y, .2 / .025, axis=0), .025, axis=0)
    loft = CubicHermiteSpline(stations[anchors], skin_y[anchors], slopes[anchors])
    gap = RectBivariateSpline(stations, heights, loft(stations) - skin_y)

    ids = np.flatnonzero((x > start) & (x < end) & (z > 23.85) & (z < 28.3) &
                         (abs(y) > 24.5) & (normals[:, 1] * np.sign(y) > .56))
    u, v = x[ids], z[ids]
    weight = fade(start, start + .8, u) * fade(end, end - .75, u) * fade(23.85, 24.75, v) * fade(28.3, 27.2, v)
    # Fill only the hollow, then carry the lower roll into the wider upper section.
    target = (abs(y[ids]) + weight * .31 * gap.ev(u, v)).astype(np.float32)
    roll = fade(start, -34.1, u) * fade(end, -33.95, u) * fade(23.85, 24.8, v) * fade(28.3, 26.8, v)
    q = p.copy()
    q[ids, 1] = np.sign(y[ids]) * (np.maximum(abs(y[ids]), target) +
                                   .024 * roll * np.exp(-.5 * ((v - 25.75) / .87) ** 2))
    return q.astype(np.float32).astype(float)


def finish_wings(out, foot=False):
    import hashlib
    sys.path.insert(0, str(Path(__file__).parent))
    from backlight import arr, studio_mask, update_paint, write_normals
    from lidfinish import area_vectors, unit

    bpy = bl()
    src = Path(bpy.data.filepath)
    expected = STEP217 if foot else STEP216
    if src.resolve() == Path(out).resolve() or hashlib.sha256(src.read_bytes()).hexdigest() != expected:
        raise ValueError(f'Use Step {217 if foot else 216} and a separate output file')
    body = bpy.data.objects['body']
    m = body.data
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    faces = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    q = wing_foot(p, faces, arr(m, 'vertices', 'normal', len(p), k=3)) if foot else wing_roll(p, faces)
    moved = (p != q).any(1)
    t = faces[moved[faces].any(1)]
    edges = arr(m, 'edges', 'vertices', len(m.edges), np.int32, 2)
    sharp = arr(m, 'edges', 'use_edge_sharp', len(m.edges), bool)
    peak = np.linalg.norm(q[moved] - p[moved], axis=1).max()
    if moved.sum() != (406 if foot else 1004) or peak > .04 or moved[edges[sharp]].any():
        raise ValueError('Unexpected wing roll footprint')
    if foot and (np.isin(t, edges[sharp]).any() or p[moved, 0].max() > -33.3):
        raise ValueError('Wing correction reached the door joint')
    a, b = (unit(area_vectors(v, t)) for v in (p, q))
    tilt = np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1)))
    if np.percentile(tilt, 99) >= 5 or tilt.max() >= 8:
        raise ValueError('Excessive wing triangle rotation')

    n = len(m.loops)
    lv = arr(m, 'loops', 'vertex_index', n, np.int32)
    active = np.isin(lv, np.unique(t))
    cn = arr(m, 'corner_normals', 'vector', n, k=3)
    enc = arr(m.attributes['custom_normal'], 'data', 'value', n, np.int16, 2)
    m.vertices.foreach_set('co', q.astype(np.float32).ravel())
    m.update()
    cn[active] = arr(m, 'vertices', 'normal', len(p), k=3)[lv[active]]
    write_normals(m, cn, enc, active)
    starts = arr(m, 'polygons', 'loop_start', len(m.polygons), np.int32)
    sizes = arr(m, 'polygons', 'loop_total', len(m.polygons), np.int32)
    update_paint(body, studio_mask(), np.repeat(np.logical_or.reduceat(active, starts), sizes))
    log('wing roll', moved.sum(), 'peak mm', peak, 'max tilt', tilt.max())
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)


def log(*a):
    print('BCORNER', *a, flush=True)


def ramp(t):
    t = np.clip(t, 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * t)


def frame(site, side):
    s = CFG['sites'][site]
    p0, n, t = (np.array(s[k], float) for k in ('p0', 'n', 't'))
    v = np.cross(n, t)
    v /= np.linalg.norm(v)
    if np.sign(p0[1]) != side:
        # mirror image of the native frame: a reflection reverses the cross product, so v is mirrored, not recomputed
        # (v1 recomputed it, which put the asymmetric zone_v in different places on the two sides)
        p0[1] *= -1
        n[1] *= -1
        t[1] *= -1
        v[1] *= -1
    return p0, n, t, v


# ---------------------------------------------------------------- Blender side
def bl():
    import bpy
    return bpy


def scene_cast(S, dg, origin, d):
    from mathutils import Vector
    h, p, no, k, ob, _ = S.ray_cast(dg, Vector(origin), Vector(d))
    if not h:
        return None
    me = ob.evaluated_get(dg).data
    mi = me.polygons[k].material_index
    mat = me.materials[mi].name if mi < len(me.materials) and me.materials[mi] else ''
    return ob.name, mat, np.array(p), k, ob


class Smooth:
    """First-hit smooth normal from corner normals (barycentric on the fan triangle that contains the point)."""

    def __init__(self, bpy, dg):
        self.dg = dg
        self.cache = {}

    def __call__(self, ob, k, p):
        if ob.name not in self.cache:
            me = ob.evaluated_get(self.dg).data
            ns = np.empty(len(me.corner_normals) * 3, np.float32)
            me.corner_normals.foreach_get('vector', ns)
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get('co', co)
            self.cache[ob.name] = (me, ns.reshape(-1, 3), co.reshape(-1, 3), np.array(ob.matrix_world))
        me, ns, co, M = self.cache[ob.name]
        Mi = np.linalg.inv(M)
        q = Mi[:3, :3] @ p + Mi[:3, 3]
        pol = me.polygons[k]
        ls = list(pol.loop_indices)
        vi = [me.loops[l].vertex_index for l in ls]
        best, bn = -9, None
        for j in range(1, len(ls) - 1):
            a, b, c = co[vi[0]], co[vi[j]], co[vi[j + 1]]
            v0, v1, v2 = b - a, c - a, q - a
            aa, ab, bb = v0 @ v0, v0 @ v1, v1 @ v1
            d = aa * bb - ab * ab
            if d < 1e-23:
                continue
            w1 = (bb * (v0 @ v2) - ab * (v1 @ v2)) / d
            w2 = (aa * (v1 @ v2) - ab * (v0 @ v2)) / d
            w = (1 - w1 - w2, w1, w2)
            if min(w) > best:
                best = min(w)
                bn = w[0] * ns[ls[0]] + w[1] * ns[ls[j]] + w[2] * ns[ls[j + 1]]
        if bn is None:
            return None
        bn = M[:3, :3] @ bn
        return bn / np.linalg.norm(bn)


def field(S, dg, site, side):
    s = CFG['sites'][site]
    U, V, st = s['patch']
    p0, n, t, v = frame(site, side)
    us = np.arange(-U, U + 1e-9, st)
    vs = np.arange(-V, V + 1e-9, st)
    H = np.full((len(vs), len(us)), np.nan)
    ok = np.zeros(H.shape, bool)
    for i, b in enumerate(vs):
        for j, a in enumerate(us):
            r = scene_cast(S, dg, p0 + t * a + v * b + n * 3, -n)
            if r is None:
                continue
            H[i, j] = (r[2] - p0) @ n
            ok[i, j] = r[0] == 'body' and r[1] == 'Matte'
    return us, vs, H, ok


def chamfer(frozen, st, maxd):
    """Approximate Euclidean distance (mm) from each cell to the nearest frozen cell (3x3 chamfer)."""
    big = 1e9
    d = np.where(frozen, 0.0, big)
    steps = [(0, 1, st), (1, 0, st), (1, 1, st * 2 ** .5), (1, -1, st * 2 ** .5)]
    for _ in range(int(math.ceil(maxd / st)) + 2):
        P = np.pad(d, 1, constant_values=big)
        m = d.copy()
        for dy, dx, w in steps:
            for sy, sx in ((dy, dx), (-dy, -dx)):
                m = np.minimum(m, P[1 + sy:1 + sy + d.shape[0], 1 + sx:1 + sx + d.shape[1]] + w)
        d = m
    return d


def region(s, us, vs, ok):
    """Cells to re-surface: union of bands that follow the creases, minus the guard ring of the frozen
    (non-paint) cells. Band: |c - (c0 + c1 v)| <= w, v0 <= v <= v1, with c = u + skew v."""
    st = us[1] - us[0]
    dist = chamfer(~ok, st, s['guard_dist'] + 2 * st)
    U, Vv = np.meshgrid(us, vs)
    c = U + s.get('skew', 0.0) * Vv
    R = np.zeros(ok.shape, bool)
    for b in s['bands']:
        R |= (np.abs(c - (b['c0'] + b['c1'] * Vv)) <= b['w']) & (Vv >= b['v'][0]) & (Vv <= b['v'][1])
    edge = np.zeros(ok.shape, bool)
    edge[:2, :] = edge[-2:, :] = edge[:, :2] = edge[:, -2:] = True
    return R & (dist > s['guard_dist']) & ~edge


def lap(h):
    P = np.pad(h, 1)
    return P[2:, 1:-1] + P[:-2, 1:-1] + P[1:-1, 2:] + P[1:-1, :-2] - 4 * h


def nlap(y, m):
    """Graph Laplacian of y restricted to the cells in m (Neumann at the mask edge)."""
    P = np.pad(np.where(m, y, 0.0), 1)
    M = np.pad(m, 1).astype(float)
    nb = P[2:, 1:-1] + P[:-2, 1:-1] + P[1:-1, 2:] + P[1:-1, :-2]
    cnt = M[2:, 1:-1] + M[:-2, 1:-1] + M[1:-1, 2:] + M[1:-1, :-2]
    return np.where(m, nb - cnt * y, 0.0)


def inpaint(H, R, order=3, iters=200000, tol=1e-13):
    """Polyharmonic fill of the R cells, every cell outside R fixed at the base height.
    order 2: minimise the summed squared Laplacian (biharmonic, value and slope continuous at the border, G1).
    order 3: minimise the summed squared gradient of the Laplacian (triharmonic, three fixed rings: value, slope
    and curvature continuous at the border, G2). Matrix-free conjugate gradient on the SPD normal equations."""
    fin = np.isfinite(H)
    ok = fin | R
    rows = dilate(R, 1)
    for dy, dx in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        rows = rows & np.roll(np.roll(ok, dy, 0), dx, 1)
    H0 = np.where(R | ~fin, 0.0, H)
    if order == 2:
        def E(x):
            return np.where(R, lap(np.where(rows, lap(x), 0.0)), 0.0)
    else:
        rows2 = dilate(R, 2)
        rows2[[0, -1], :] = False
        rows2[:, [0, -1]] = False
        for dy, dx in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            rows2 = rows2 & np.roll(np.roll(ok, dy, 0), dx, 1)

        def E(x):
            return np.where(R, lap(np.where(rows2, -nlap(np.where(rows2, lap(x), 0.0), rows2), 0.0)), 0.0)

    def A(x):
        return E(np.where(R, x, 0.0))
    b = -E(H0)
    x = np.where(R, np.nan_to_num(H), 0.0)
    r = b - A(x)
    p = r.copy()
    rr = (r * r).sum()
    it = 0
    for it in range(iters):
        if rr < tol:
            break
        Ap = A(p)
        al = rr / (p * Ap).sum()
        x += al * p
        r -= al * Ap
        rn = (r * r).sum()
        p = r + (rn / rr) * p
        rr = rn
    return np.where(R, x, H), it, float(rr)


def erode(mask, cells):
    return ~dilate(~mask, cells)


def dilate(mask, cells):
    m = mask.copy()
    for _ in range(cells):
        m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m


def correction(S, dg, site, side, override=None):
    s = dict(CFG['sites'][site])
    if override:
        s.update(override)
    us, vs, H, ok = field(S, dg, site, side)
    Hm = np.where(ok, H, np.nan)
    R = region(s, us, vs, ok)
    Hn, it, rr = inpaint(Hm, R, CFG.get('fill_order', 2))
    log('inpaint', site, side, 'cells', int(R.sum()), 'cg iters', it, 'residual %.1e' % rr,
        'max |dH| %.4f' % float(np.nanmax(np.abs(Hn - Hm)[R])) if R.any() else '')
    return us, vs, H, ok, np.nan_to_num(Hn, nan=-99), R.astype(float)


def bilinear(us, vs, A, a, b):
    st = us[1] - us[0]
    fx = (a - us[0]) / st
    fy = (b - vs[0]) / st
    j0 = np.clip(np.floor(fx).astype(int), 0, len(us) - 2)
    i0 = np.clip(np.floor(fy).astype(int), 0, len(vs) - 2)
    tx = np.clip(fx - j0, 0, 1)
    ty = np.clip(fy - i0, 0, 1)
    return (A[i0, j0] * (1 - tx) * (1 - ty) + A[i0, j0 + 1] * tx * (1 - ty)
            + A[i0 + 1, j0] * (1 - tx) * ty + A[i0 + 1, j0 + 1] * tx * ty)


def apply(co, us, vs, H, ok, Hn, W, site, side, tol=0.15):
    """Move on-skin body vertices along n: h' = h + D(Hfair - Hbase) + Ws (Hbase_grid - h).
    The first term is the grid fill, exactly zero outside the region (G1 at its border by construction). The second
    pulls sub-grid teeth onto the grid surface, ramped in from the region border over sub_ramp mm so the
    teeth at the border are not half-moved into a new step."""
    p0, n, t, v = frame(site, side)
    q = co - p0
    a, b, h = q @ t, q @ v, q @ n
    U, V = us[-1], vs[-1]
    cand = np.nonzero((np.abs(a) <= U) & (np.abs(b) <= V) & (np.abs(h) < 1.5))[0]
    Hf = bilinear(us, vs, np.nan_to_num(H, nan=-99), a[cand], b[cand])
    okf = bilinear(us, vs, ok.astype(float), a[cand], b[cand]) > 0.999
    R = W > 0
    st = us[1] - us[0]
    r = CFG['sub_ramp']
    Ws = ramp(np.clip(chamfer(~R, st, r) / r, 0, 1))
    w = bilinear(us, vs, W, a[cand], b[cand])
    on = (np.abs(h[cand] - Hf) < tol) & okf
    D = np.where(R, np.nan_to_num(Hn - H), 0.0)
    d = (bilinear(us, vs, D, a[cand], b[cand]) + bilinear(us, vs, Ws, a[cand], b[cand]) * (Hf - h[cand])) * on
    k = np.abs(d) > 1e-7
    idx = cand[k]
    co[idx] += np.outer(d[k], n)
    sup = (w > 0) & okf
    dev = np.abs(h[cand] - Hf)[sup]
    diag = dict(support_verts=int(sup.sum()), rejected_by_tol=int((sup & ~on).sum()),
                dev_hist={'<.05': int((dev < .05).sum()), '.05-.15': int(((dev >= .05) & (dev < .15)).sum()),
                          '.15-.5': int(((dev >= .15) & (dev < .5)).sum()), '>.5': int((dev >= .5).sum())},
                worst_rejected=round(float(np.max(np.abs(h[cand] - Hf)[sup & ~on], initial=0)), 4),
                sub_grid_dev=round(float(np.max(np.abs(h[cand] - Hf)[sup & on], initial=0)), 4))
    return idx, float(d.max(initial=0)), float(d.min(initial=0)), diag


def build(out, ctl):
    bpy = bl()
    t0 = time.time()
    S = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    b = bpy.data.objects['body']
    me = b.data
    assert not b.modifiers and np.allclose(np.array(b.matrix_world), np.eye(4))
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    new = co.copy()
    moved = set()
    per = {}
    log('custom split normals', me.has_custom_normals)
    sites = ('zipper',) if 'noswage' in ctl else ('zipper', 'swage')
    S['bonnetcorner_sites'] = ','.join(sites)
    log('sites applied', sites)
    for side in (-1, 1):
        for site in sites:
            ov = None
            if 'flatswage' in ctl and site == 'swage':
                c = CFG['controls']['flatswage']
                ov = dict(bands=c['bands'])
            us, vs, H, ok, Hn, W = correction(S, dg, site, side, ov)
            idx, dmax, dmin, diag = apply(new, us, vs, H, ok, Hn, W, site, side)
            moved.update(idx.tolist())
            per[(site, side)] = idx
            log('site', site, 'side', side, 'moved', len(idx), 'max %.4f min %.4f' % (dmax, dmin), json.dumps(diag))
    from mathutils.kdtree import KDTree
    kd = KDTree(len(co))
    for i, p in enumerate(co):
        kd.insert(p, i)
    kd.balance()
    for site in sites:
        a, b = set(per[(site, -1)].tolist()), set(per[(site, 1)].tolist())
        mirror = set()
        for i in a:
            p = co[i].copy()
            p[1] *= -1
            _, j, d = kd.find(p)
            if d < 1e-4:
                mirror.add(j)
        log('symmetry', site, 'moved -1', len(a), '+1', len(b), 'mirror of -1 found', len(mirror), 'in +1', len(mirror & b))
    if 'ridge' in ctl:
        c = CFG['controls']['ridge']
        for side in (-1, 1):
            p0, n, t, v = frame(c['site'], side)
            q = new - p0
            a, bb, h = q @ t, q @ v, q @ n
            sel = np.nonzero((np.abs(a - c['u']) < 0.6) & (np.abs(bb - c['v']) < 1.2) & (np.abs(h) < 0.4))[0]
            sg = c['width'] / 2.3548
            d = c['height'] * np.exp(-0.5 * ((a[sel] - c['u']) / sg) ** 2) * ramp((0.9 - np.abs(bb[sel] - c['v'])) / 0.3)
            new[sel] += np.outer(d, n)
            log('control ridge side', side, 'verts', len(sel), 'max', round(float(d.max()), 4))
    me.vertices.foreach_set('co', new.ravel())
    # Smooth-shading continuity inside the faired skin: a sharp flag on an edge whose two ends both moved is a
    # leftover of the zipper's crease; seams are guarded (their cells never move), so their flags stay.
    sh = np.zeros(len(me.edges), bool)
    me.attributes['sharp_edge'].data.foreach_get('value', sh)
    ev = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get('vertices', ev)
    ev = ev.reshape(-1, 2)
    mv = np.zeros(len(co), bool)
    mv[list(moved)] = True
    clear = sh & mv[ev[:, 0]] & mv[ev[:, 1]]
    sh[clear] = False
    me.attributes['sharp_edge'].data.foreach_set('value', sh)
    log('sharp edges cleared inside the faired skin', int(clear.sum()))
    me.update()
    if 'hole' in ctl or 'repaint' in ctl:
        dg = bpy.context.evaluated_depsgraph_get()
        faces = set()
        for side in (-1, 1):
            p0, n, t, v = frame('zipper', side)
            for da in (-0.03, 0.0, 0.03):
                r = scene_cast(S, dg, p0 + t * da + n * 3, -n)
                assert r and r[0] == 'body'
                faces.add(r[3])
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        fl = [bm.faces[i] for i in faces]
        if 'hole' in ctl:
            bmesh.ops.delete(bm, geom=fl, context='FACES_ONLY')
        else:
            gi = [m.name for m in me.materials].index('Graphite')
            for f in fl:
                f.material_index = gi
        bm.to_mesh(me)
        bm.free()
        me.update()
        log('control', ctl, 'faces', len(faces))
    log('moved total', len(moved), 'time %.1fs' % (time.time() - t0))
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
    log('saved', out)


def topology(me):
    ne = len(me.edges)
    use = np.zeros(ne, int)
    le = np.empty(len(me.loops), int)
    me.loops.foreach_get('edge_index', le)
    np.add.at(use, le, 1)
    return dict(verts=len(me.vertices), faces=len(me.polygons), edges=ne,
                open=int((use == 1).sum()), nonmanifold=int((use > 2).sum()), loose=int((use == 0).sum()))


def crossings(bpy, zone_pad=0.4):
    """Self-intersections of body faces inside the two site boxes (pairs sharing a vertex are ignored)."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    me = bpy.data.objects['body'].data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    ls = np.empty(len(me.polygons), int)
    lt = np.empty(len(me.polygons), int)
    me.polygons.foreach_get('loop_start', ls)
    me.polygons.foreach_get('loop_total', lt)
    lv = np.empty(len(me.loops), int)
    me.loops.foreach_get('vertex_index', lv)
    out = {}
    for site in ('zipper', 'swage'):
        for side in (-1, 1):
            p0, n, t, v = frame(site, side)
            U, V, _ = CFG['sites'][site]['patch']
            q = co - p0
            inside = (np.abs(q @ t) <= U + zone_pad) & (np.abs(q @ v) <= V + zone_pad) & (np.abs(q @ n) < 2)
            sel = np.nonzero(inside[lv[ls]])[0]
            polys = [lv[ls[i]:ls[i] + lt[i]].tolist() for i in sel]
            used = sorted({i for p in polys for i in p})
            remap = {o: i for i, o in enumerate(used)}
            verts = [Vector(co[i]) for i in used]
            fl = [[remap[i] for i in p] for p in polys]
            tr = BVHTree.FromPolygons(verts, fl, all_triangles=False, epsilon=0.0)
            pairs = tr.overlap(tr)
            bad = 0
            for a, b in pairs:
                if a < b and not (set(fl[a]) & set(fl[b])):
                    bad += 1
            out[f'{site}{side:+d}'] = [len(fl), bad]
    return out


def sections(S, dg, sm):
    res = {}
    for site, s in CFG['sites'].items():
        st = 0.03 if site == 'zipper' else 0.06
        ss = np.round(np.arange(s['shoulder'][0], s['shoulder'][1] + 1e-9, st), 4)
        offs = [(o, 'gate') for o in s['offsets_v']]
        if site == 'swage':
            offs += [(o, 'path') for o in CFG['retained_paths']['swage_crest_v']]
        for side in (-1, 1):
            p0, n, t, v = frame(site, side)
            for o, kind in offs:
                c = p0 + v * o
                rows = []
                for x in ss:
                    r = scene_cast(S, dg, c + t * x + n * 3, -n)
                    if r is None:
                        rows.append([float(x), '', '', None, None])
                        continue
                    sn = sm(r[4], r[3], r[2]) if r[1] == 'Matte' else None
                    ang = None if sn is None else float(np.degrees(np.arctan2(-sn @ t, sn @ n)))
                    rows.append([float(x), r[0], r[1], float((r[2] - c) @ n), ang])
                res[f'{site}|{side:+d}|{o:+.2f}|{kind}'] = rows
    return res


def foldgrid(S, dg, sm):
    """Smooth normals on a fold_step grid over each patch, plus the paint mask on the build grid (for the weights)."""
    out = {}
    fs = CFG['fold']['step']
    for site, s in CFG['sites'].items():
        U, V, st = s['patch']
        for side in (-1, 1):
            p0, n, t, v = frame(site, side)
            us, vs, H, ok = field(S, dg, site, side)
            fu = np.arange(-U, U + 1e-9, fs)
            fv = np.arange(-V, V + 1e-9, fs)
            N = np.full((len(fv), len(fu), 3), np.nan)
            for i, b in enumerate(fv):
                for j, a in enumerate(fu):
                    r = scene_cast(S, dg, p0 + t * a + v * b + n * 3, -n)
                    if r and r[0] == 'body' and r[1] == 'Matte':
                        sn = sm(r[4], r[3], r[2])
                        if sn is not None:
                            N[i, j] = sn
            out[f'{site}{side:+d}'] = dict(ok=''.join('1' if x else '0' for x in ok.ravel()), shape=list(ok.shape),
                                           N=np.round(N, 6).tolist())
    return out


def seams(S, dg):
    """Path of the shut/lamp boundaries in each zipper patch row: u of the first change body -> neighbour."""
    out = {}
    for site in ('zipper', 'swage'):
        for side in (-1, 1):
            p0, n, t, v = frame(site, side)
            U, V, _ = CFG['sites'][site]['patch']
            rows = []
            for b in np.arange(-V, V + 1e-9, 0.1):
                prev = None
                hits = []
                for a in np.arange(-U, U + 1e-9, 0.01):
                    r = scene_cast(S, dg, p0 + t * a + v * b + n * 3, -n)
                    name = r[0] if r else ''
                    if prev is not None and name != prev:
                        hits.append([round(float(a), 3), prev, name])
                    prev = name
                rows.append([round(float(b), 2), hits])
            out[f'{site}{side:+d}'] = rows
    return out


def project_views(bpy, S):
    """Projected 2D boxes of both site patches in the C02 cameras, for the see-through and diff-zone gates."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector, Quaternion
    cams = Path(__file__).resolve().parent.parent / 'agents' / 'ref' / 'cameras'
    C = bpy.data.cameras.new('bc_cam')
    O = bpy.data.objects.new('bc_cam', C)
    S.collection.objects.link(O)
    out = {}
    for name in CFG['views']:
        j = json.loads((cams / f'{name}.json').read_text())
        O.location = j['location']
        O.rotation_mode = 'QUATERNION'
        O.rotation_quaternion = Quaternion(j['rotation_quat_wxyz'])
        C.type = j['type']
        C.shift_x = j.get('shift_x') or 0
        C.shift_y = j.get('shift_y') or 0
        C.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
        C.sensor_width = j.get('sensor_width_mm') or 36
        if C.type == 'PERSP':
            C.lens = j['lens_mm']
        else:
            C.ortho_scale = j['ortho_scale']
        C.clip_start, C.clip_end = 0.1, 2000
        w, h = j['width'], j['height']
        if w > 1800:
            w, h = 1800, round(1800 * h / w)
        S.camera = O
        S.render.resolution_x, S.render.resolution_y = w, h
        S.render.resolution_percentage = 100
        bpy.context.view_layer.update()
        boxes = {}
        for site in ('zipper', 'swage'):
            for side in (-1, 1):
                p0, n, t, v = frame(site, side)
                U, V, _ = CFG['sites'][site]['patch']
                pts = [world_to_camera_view(S, O, Vector(p0 + t * a + v * b)) for a in (-U, U) for b in (-V, V)]
                if min(p.z for p in pts) <= 0:
                    continue
                xs = [p.x * w for p in pts]
                ys = [(1 - p.y) * h for p in pts]
                boxes[f'{site}{side:+d}'] = [min(xs), min(ys), max(xs), max(ys)]
        out[name] = dict(w=w, h=h, boxes=boxes)
    return out, O


def raygrid(bpy, S, dg, O, view, box, step=1):
    fr = O.data.view_frame(scene=S)
    xmin = min(p.x for p in fr); xmax = max(p.x for p in fr)
    ymin = min(p.y for p in fr); ymax = max(p.y for p in fr); z = fr[0].z
    M = np.array(O.matrix_world)
    w, h = view['w'], view['h']
    x0, y0, x1, y1 = (int(round(c)) for c in box)
    out = []
    for py in range(max(0, y0 - 6), min(h, y1 + 7), step):
        for px in range(max(0, x0 - 6), min(w, x1 + 7), step):
            x = xmin + (xmax - xmin) * (px + .5) / w
            y = ymax - (ymax - ymin) * (py + .5) / h
            if O.data.type == 'ORTHO':
                o = M[:3, :3] @ np.array([x, y, 0]) + M[:3, 3]
                d = M[:3, :3] @ np.array([0, 0, -1.0])
            else:
                o = M[:3, 3]
                d = M[:3, :3] @ np.array([x, y, z])
                d /= np.linalg.norm(d)
            r = scene_cast(S, dg, o, d)
            out.append([px, py, r[0] if r else '', float(np.linalg.norm(r[2] - o)) if r else None])
    return out


def measure(out):
    bpy = bl()
    S = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    sm = Smooth(bpy, dg)
    body = bpy.data.objects['body']
    co = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get('co', co)
    import hashlib
    others = {}
    for o in S.objects:
        if o.type == 'MESH' and o.name != 'body':
            me = o.data
            c = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', c)
            m = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get('material_index', m)
            others[o.name] = hashlib.sha256(c.tobytes() + m.tobytes() + np.array(o.matrix_world).tobytes()).hexdigest()
    bm = np.empty(len(body.data.polygons), np.int32)
    body.data.polygons.foreach_get('material_index', bm)
    res = dict(file=bpy.data.filepath, applied=S.get('bonnetcorner_sites', 'zipper,swage').split(','), topology=topology(body.data), sections=sections(S, dg, sm), seams=seams(S, dg),
               crossings=crossings(bpy), others=others, fold=foldgrid(S, dg, sm), body_mat=hashlib.sha256(bm.tobytes()).hexdigest())
    views, O = project_views(bpy, S)
    dg = bpy.context.evaluated_depsgraph_get()
    res['views'] = views
    res['rays'] = {}
    for name, vw in views.items():
        # re-aim the camera for this view
        project_one(bpy, S, O, name)
        dg = bpy.context.evaluated_depsgraph_get()
        for key, box in vw['boxes'].items():
            res['rays'][f'{name}|{key}'] = raygrid(bpy, S, dg, O, vw, box, step=2)
    np.save(Path(out).with_suffix('.co.npy'), co.reshape(-1, 3).astype(np.float64))
    Path(out).write_text(json.dumps(res))
    log('measured', out)


def project_one(bpy, S, O, name):
    from mathutils import Quaternion
    cams = Path(__file__).resolve().parent.parent / 'agents' / 'ref' / 'cameras'
    j = json.loads((cams / f'{name}.json').read_text())
    C = O.data
    O.location = j['location']
    O.rotation_mode = 'QUATERNION'
    O.rotation_quaternion = Quaternion(j['rotation_quat_wxyz'])
    C.type = j['type']
    C.shift_x = j.get('shift_x') or 0
    C.shift_y = j.get('shift_y') or 0
    C.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    C.sensor_width = j.get('sensor_width_mm') or 36
    if C.type == 'PERSP':
        C.lens = j['lens_mm']
    else:
        C.ortho_scale = j['ortho_scale']
    w, h = j['width'], j['height']
    if w > 1800:
        w, h = 1800, round(1800 * h / w)
    S.camera = O
    S.render.resolution_x, S.render.resolution_y = w, h
    bpy.context.view_layer.update()


def zebra_material(bpy):
    m = bpy.data.materials.new('bc_zebra')
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 40.0
    sin = nt.nodes.new('ShaderNodeMath'); sin.operation = 'SINE'
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.0
    em = nt.nodes.new('ShaderNodeEmission')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    # stripes keyed to the normal's Z: any slope break shows as a kink in the stripes
    nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mul.inputs[0])
    nt.links.new(mul.outputs[0], sin.inputs[0])
    nt.links.new(sin.outputs[0], gt.inputs[0])
    nt.links.new(gt.outputs[0], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def render(outdir):
    """Evidence renders: dark-green and clay Workbench, zebra (EEVEE), at the C02 views and 1:1 site close-ups."""
    bpy = bl()
    S = bpy.context.scene
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    for m in S.timeline_markers:  # markers bind the scene camera at render time; unbind in memory only
        m.camera = None
    views, O = project_views(bpy, S)
    zm = zebra_material(bpy)
    vl = bpy.context.view_layer

    def shot(path, look):
        if look == 'zebra':
            S.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
            vl.material_override = zm
        else:
            vl.material_override = None
            S.render.engine = 'BLENDER_WORKBENCH'
            sh = S.display.shading
            sh.light = 'STUDIO'
            sh.color_type = 'SINGLE'
            sh.single_color = (0.04, 0.16, 0.07) if look == 'green' else (0.72, 0.70, 0.66)
            sh.show_specular_highlight = True
            sh.show_cavity = False
            sh.show_shadows = False
        S.render.film_transparent = False
        S.render.image_settings.file_format = 'PNG'
        S.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)

    for name in views:
        project_one(bpy, S, O, name)
        for look in ('green', 'clay', 'zebra'):
            shot(outdir / f'{name}-{look}.png', look)
    # 1:1 close-ups: orthographic along the frozen site normal, 6 mm square at 200 px/mm
    from mathutils import Matrix, Vector
    C = O.data
    C.type = 'ORTHO'; C.ortho_scale = 6.0; C.shift_x = C.shift_y = 0
    S.render.resolution_x = S.render.resolution_y = 1200
    for site in ('zipper', 'swage'):
        for side in (-1, 1):
            p0, n, t, v = frame(site, side)
            x = np.cross(n, (0, 0, 1.0)); x /= np.linalg.norm(x); y = np.cross(n, x)
            Rm = Matrix([list(x), list(y), list(n)]).transposed()
            O.rotation_mode = 'QUATERNION'
            O.rotation_quaternion = Rm.to_quaternion()
            O.location = Vector(p0 + n * 40)
            vl.update()
            for look in ('green', 'clay', 'zebra'):
                shot(outdir / f'close-{site}{side:+d}-{look}.png', look)
    log('rendered', outdir)


# ---------------------------------------------------------------- gates (plain Python)
def score(rows, base_rows, s):
    lim = s['limits']
    ss = np.array([r[0] for r in rows])
    core = np.abs(ss) <= s['core']
    sh = ~core
    expected = [r[0] for r in base_rows if r[1] == 'body' and r[2] == 'Matte']
    have = [r[0] for r in rows if r[1] == 'body' and r[2] == 'Matte' and r[3] is not None and r[4] is not None]
    if expected != [r[0] for r in base_rows] or have != expected:
        return dict(ok=False, why='coverage', missing=len(set(expected) - set(have)) + len(set(r[0] for r in base_rows) - set(expected)))
    z = np.array([r[3] for r in rows])
    a = np.array([r[4] for r in rows])
    zb = np.array([r[3] for r in base_rows])
    p = np.polynomial.Polynomial.fit(ss[sh], z[sh], 2)
    dh = float(np.max(np.abs(z[core] - p(ss[core]))))
    da = float(np.max(np.abs(a[core] - np.degrees(np.arctan(p.deriv()(ss[core]))))))
    dc = float(np.max(np.abs(z[sh] - zb[sh])))
    return dict(ok=dh <= lim['h'] and da <= lim['a'] and dc <= lim['collar'], h=round(dh, 4), a=round(da, 3), collar=round(dc, 4))


def gates(basef, candf, outf=None, closef=None):
    B = json.loads(Path(basef).read_text())
    C = json.loads(Path(candf).read_text())
    applied = C.get('applied', list(CFG['sites']))
    G = {}
    for site, s in CFG['sites'].items():
        for side in (-1, 1):
            worst = None
            per = {}
            for o in s['offsets_v']:
                k = f'{site}|{side:+d}|{o:+.2f}|gate'
                r = score(C['sections'][k], B['sections'][k], s)
                per[f'{o:+.2f}'] = r
                if worst is None or not r['ok'] or (r.get('h', 0) > worst.get('h', 0)):
                    worst = r if (worst is None or worst['ok']) else worst
            ok = all(r['ok'] for r in per.values())
            G[f'{site}{side:+d}'] = dict(ok=ok, sections=per)
    # retained swage path: crest runs behind the edit keep their heights; the crest position along t keeps its path
    lim = CFG['retained_paths']['collar']
    for side in (-1, 1):
        worst, crest, ok = 0.0, 0.0, True
        for o in CFG['retained_paths']['swage_crest_v']:
            k = f'swage|{side:+d}|{o:+.2f}|path'
            rb, rc = B['sections'][k], C['sections'][k]
            if [r[1:3] for r in rb] != [r[1:3] for r in rc] or any(r[3] is None for r in rc):
                ok = False
                continue
            zb = np.array([r[3] for r in rb]); zc = np.array([r[3] for r in rc]); ss = np.array([r[0] for r in rb])
            worst = max(worst, float(np.max(np.abs(zc - zb))))
            # crest = max of the height above the chord between the run ends
            def cr(z):
                return ss[int(np.argmax(z - np.interp(ss, [ss[0], ss[-1]], [z[0], z[-1]])))]
            crest = max(crest, abs(cr(zc) - cr(zb)))
        G[f'swage-path{side:+d}'] = dict(ok=ok and worst <= lim and crest <= lim, max_dh=round(worst, 4), crest_shift=round(crest, 4))
    # seams: shut, lamp and indicator boundaries keep their paths
    for key in B['seams']:
        worst, ok = 0.0, True
        for (b, hb), (_, hc) in zip(B['seams'][key], C['seams'][key]):
            nb = [h for h in hb if 'body' in h[1:]]
            nc = [h for h in hc if 'body' in h[1:]]
            if [h[1:] for h in nb] != [h[1:] for h in nc]:
                ok = False
                continue
            for x, y in zip(nb, nc):
                worst = max(worst, abs(x[0] - y[0]))
        G[f'seams-{key}'] = dict(ok=ok and worst <= lim, max_shift=round(worst, 3))
    # fold: new slope breaks in the transition band (soft guard ring and zone border) - the normal-angle step
    # between neighbouring fold samples may not grow by more than fold.limit over the base (frozen basis: base mask)
    for site, s in CFG['sites'].items():
        U, V, st = s['patch']
        us = np.arange(-U, U + 1e-9, st); vs = np.arange(-V, V + 1e-9, st)
        for side in (-1, 1):
            k = f'{site}{side:+d}'
            fb, fc = B['fold'][k], C['fold'][k]
            okb = np.array([c == '1' for c in fb['ok']]).reshape(fb['shape'])
            R = region(s, us, vs, okb)
            Nb = np.array(fb['N'], float); Nc = np.array(fc['N'], float)
            fs = CFG['fold']['step']
            fu = np.arange(-U, U + 1e-9, fs); fv = np.arange(-V, V + 1e-9, fs)
            jj = np.clip(np.round((fu + U) / st).astype(int), 0, len(us) - 1)
            ii = np.clip(np.round((fv + V) / st).astype(int), 0, len(vs) - 1)
            sup = R[np.ix_(ii, jj)]
            k2 = int(round(CFG['fold']['border'] / fs))
            band = dilate(sup, k2) & ~erode(sup, k2)
            worst, where, core_worst = -99.0, None, -99.0
            for ax in (0, 1):
                def step(N):
                    M = np.roll(N, -1, ax)
                    return np.degrees(np.arccos(np.clip((N * M).sum(-1), -1, 1)))
                sb, sc = step(Nb), step(Nc)
                inc = sc - sb
                valid = np.isfinite(inc)
                if ax == 0:
                    valid[-1, :] = False
                else:
                    valid[:, -1] = False
                inc = np.where(valid, inc, -99)
                m = np.where(band, inc, -99)
                if m.max() > worst:
                    worst = float(m.max())
                    i, j = np.unravel_index(np.argmax(m), m.shape)
                    where = [round(float(fu[j]), 2), round(float(fv[i]), 2)]
                core_worst = max(core_worst, float(np.where(sup & ~band, inc, -99).max()))
            G[f'fold-{k}'] = dict(ok=worst <= CFG['fold']['limit'], max_inc_deg=round(worst, 2), at_uv=where,
                                  band_samples=int(band.sum()), info_core_max_inc=round(core_worst, 2))
    tb, tc = B['topology'], C['topology']
    G['topology'] = dict(ok=tb == tc and tc['nonmanifold'] <= tb['nonmanifold'] and tc['open'] <= tb['open'], base=tb, cand=tc)
    G['crossings'] = dict(ok=all(C['crossings'][k][1] <= B['crossings'][k][1] for k in B['crossings']), base=B['crossings'], cand=C['crossings'])
    G['materials'] = dict(ok=B['body_mat'] == C['body_mat'])
    G['others'] = dict(ok=B['others'] == C['others'], changed=[k for k in B['others'] if B['others'][k] != C['others'].get(k)])
    # see-through: a ray that hit body paint inside the base surface (all 8 neighbours body too) and now
    # passes the skin (background or a hit > 0.5 mm deeper). Edge pixels are silhouette, counted separately.
    see = hidden = sil = 0
    for k, rb in B['rays'].items():
        rc = C['rays'][k]
        bmap = {(a[0], a[1]): a[2] for a in rb}
        for a, b in zip(rb, rc):
            if a[2] == 'body' and b[2] != 'body':
                inner = all(bmap.get((a[0] + dx, a[1] + dy)) == 'body' for dx in (-2, 0, 2) for dy in (-2, 0, 2))
                if not inner:
                    sil += 1
                elif b[2] == '' or (b[3] is not None and b[3] - a[3] > 0.5):
                    see += 1
                else:
                    hidden += 1
    G['see_through'] = dict(ok=see == 0 and hidden == 0, pixels=see, other_object_in_front=hidden, silhouette_px=sil)
    cb = np.load(Path(basef).with_suffix('.co.npy'))
    cc = np.load(Path(candf).with_suffix('.co.npy'))
    if cb.shape == cc.shape:
        mv = np.nonzero(np.linalg.norm(cc - cb, axis=1) > 1e-6)[0]
        outside = 0
        inside = {site: 0 for site in CFG['sites']}
        for i in mv:
            p = cb[i]
            inz = False
            for site, s in CFG['sites'].items():
                for side in (-1, 1):
                    p0, n, t, v = frame(site, side)
                    q = p - p0
                    if abs(q @ t) <= s['patch'][0] and abs(q @ v) <= s['patch'][1]:
                        inside[site] += 1
                        inz = inz or site in applied
            outside += not inz
        for site in CFG['sites']:
            if site not in applied:
                G[f'{site}-untouched'] = dict(ok=inside[site] == 0, moved_in_patch=inside[site])
        G['zone'] = dict(ok=outside == 0, moved=int(len(mv)), outside=int(outside),
                         max_move=round(float(np.max(np.linalg.norm(cc - cb, axis=1))), 4))
    else:
        G['zone'] = dict(ok=False, why='vertex count changed')
    if closef:
        G.update({k: v for k, v in json.loads(Path(closef).read_text()).items() if isinstance(v, dict)})
    else:
        G['closeups'] = dict(ok=False, why='close-up report not supplied')
    for site in CFG['sites']:
        if site not in applied:
            for k in list(G):
                if k.startswith((f'{site}+', f'{site}-', f'{site}-path', f'seams-{site}', f'fold-{site}', f'closeup-{site}')) \
                        and not k.endswith('untouched'):
                    G[k] = dict(ok=None, status='not applied')
    known = CFG.get('known_fail', {})
    G['known_fail'] = {}
    for k, v in G.items():
        if k in known and isinstance(v, dict) and v.get('ok') is False:
            cap = known[k]
            within = all(v.get(m, float('inf')) <= cap[m] for m in cap if m != 'why')
            G['known_fail'][k] = dict(within_recorded=within, recorded={m: cap[m] for m in cap if m != 'why'})
    unexpected = [k for k, v in G.items() if isinstance(v, dict) and 'ok' in v and v['ok'] is False
                  and not G['known_fail'].get(k, {}).get('within_recorded')]
    G['ALL_PASS'] = not unexpected
    G['unexpected_fail'] = unexpected
    for k, v in G.items():
        if k in ('known_fail', 'unexpected_fail', 'ALL_PASS'):
            continue
        st = 'N/A ' if v.get('ok') is None else ('PASS' if v['ok'] else ('KNOWN FAIL' if k in G['known_fail'] and
                                                                         G['known_fail'][k]['within_recorded'] else 'FAIL'))
        log('GATE', k, st, json.dumps({a: b for a, b in v.items() if a not in ('sections',)}))
        if 'sections' in v:
            for o, r in v['sections'].items():
                log('     ', k, o, r)
    for k in G['known_fail']:
        log('KNOWN FAIL %s (agents/ref/bonnetcorner.json known_fail): %s' % (k, known[k].get('why', '')))
    log('GATE ALL_PASS', G['ALL_PASS'], 'unexpected', unexpected)
    if outf:
        Path(outf).write_text(json.dumps(G, indent=1))
    return G


def closeups(basej, based, candd, outf=None):
    """No new zebra feature outside the faired core at the four 1:1 close-ups. Stripe-edge density (box
    `win` px) of the candidate may not exceed the base's local maximum (`nbhd` px) by more than `excess` edge
    pixels on more than `area` pixels, outside the re-surfaced core (region eroded by fold.border, base mask) and on paint inside the patch."""
    from PIL import Image
    c = CFG['closeups']
    B = json.loads(Path(basej).read_text())
    G = {}

    def box(A, r):
        P = np.pad(np.pad(A, r), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        n = 2 * r + 1
        return P[n:, n:] - P[:-n, n:] - P[n:, :-n] + P[:-n, :-n]

    def mx(A, r):
        M = A.copy()
        P = np.pad(A, r, constant_values=0)
        for dy in range(-r, r + 1, 2):
            for dx in range(-r, r + 1, 2):
                M = np.maximum(M, P[r + dy:r + dy + A.shape[0], r + dx:r + dx + A.shape[1]])
        return M
    for site in ('zipper', 'swage'):
        s = CFG['sites'][site]
        U, V, st = s['patch']
        us = np.arange(-U, U + 1e-9, st); vs = np.arange(-V, V + 1e-9, st)
        for side in (-1, 1):
            k = f'{site}{side:+d}'
            fb = B['fold'][k]
            okb = np.array([ch == '1' for ch in fb['ok']]).reshape(fb['shape'])
            core = erode(region(s, us, vs, okb), int(round(CFG['fold']['border'] / st)))
            imgs = []
            for d in (based, candd):
                im = np.asarray(Image.open(Path(d) / f'close-{k}-zebra.png').convert('L')).astype(int)
                imgs.append(im > 128)
            res = imgs[0].shape[0]
            p0, n, t, v = frame(site, side)
            x = np.cross(n, (0, 0, 1.0)); x /= np.linalg.norm(x); y = np.cross(n, x)
            px = (np.arange(res) + .5 - res / 2) * c['scale_mm'] / res
            X, Y = np.meshgrid(px, -px)
            pu = X * (x @ t) + Y * (y @ t)
            pv = X * (x @ v) + Y * (y @ v)
            jj = np.round((pu + U) / st).astype(int); ii = np.round((pv + V) / st).astype(int)
            inside = (jj >= 0) & (jj < len(us)) & (ii >= 0) & (ii < len(vs))
            jj = np.clip(jj, 0, len(us) - 1); ii = np.clip(ii, 0, len(vs) - 1)
            region_px = inside & okb[ii, jj] & ~core[ii, jj]
            dens = []
            for z in imgs:
                e = np.zeros(z.shape, int)
                e[:, :-1] |= z[:, :-1] != z[:, 1:]
                e[:-1, :] |= z[:-1, :] != z[1:, :]
                dens.append(box(e, c['win'] // 2))
            new = (dens[1] - mx(dens[0], c['nbhd'] // 2) > c['excess']) & region_px
            if outf:
                ov = np.stack([imgs[1] * 200] * 3, -1).astype(np.uint8)
                ov[~region_px] //= 3
                ov[new] = (255, 0, 0)
                Image.fromarray(ov).save(f'{outf[:-5]}-{k}.png')
            G[f'closeup-{k}'] = dict(ok=int(new.sum()) <= c['area'], new_feature_px=int(new.sum()), region_px=int(region_px.sum()))
    G['ALL_PASS'] = all(g['ok'] for g in G.values())
    for k, g in G.items():
        log('GATE', k, 'PASS' if (g['ok'] if isinstance(g, dict) else g) else 'FAIL', json.dumps(g) if isinstance(g, dict) else '')
    if outf:
        Path(outf).write_text(json.dumps(G, indent=1))
    return G


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    mode = argv[0]
    if mode in ('wing-roll', 'wing-foot'):
        finish_wings(argv[1], foot=mode == 'wing-foot')
    elif mode == 'build':
        build(argv[1], set(argv[2:]))
    elif mode == 'measure':
        measure(argv[1])
    elif mode == 'render':
        render(argv[1])
    elif mode == 'closeups':
        closeups(*argv[1:5])
        sys.exit(0)
    elif mode == 'gates':
        g = gates(*argv[1:5])
        sys.exit(0 if g['ALL_PASS'] else 1)
    else:
        raise SystemExit(__doc__)
