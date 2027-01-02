"""Rebuild the lid perimeter, finish the lamp returns or fair the deck and shoulders."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from deckwindow import ease, edit, studio_mask
from paint2 import arr
from scipy.interpolate import BSpline, CubicHermiteSpline, CubicSpline, RectBivariateSpline
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, median_filter
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree


SOURCE = '714ba44fe5bf798f6485260f9ede2e8fb9bb974e02534698bff30c33d23900b5'
STEP200 = '0aa1258ed1929c44ec10e34966f4ecc356de4b3b18c3e6f885982f517df01f16'
STEP209 = 'f4182b5d3008d050e80f09d1d9f36da95e46b5edf01a01a95428486a137fd059'
STEP211 = 'bd9d67a5e27620153472917d3165c78bd78c51e15ecf9156e9a4ffbc93d61f6b'
STEP212 = '4e1224b3cc0f8febf3ff1645a91d9de68974763848a6157bb3d73ac309c76a9b'
STEP213 = 'abac47280b60257df46e29b16e0bae5f3ba052ad49aa54fb33becd832034eefa'
STEP215 = '0a25eb3213024b1048c7415d7c7bd1f1b38a2b1dfcc999d42a1e2d76a7f29b61'
STEP231 = 'c5adcdd9e80a3a2a7d4afddb7363da110a2fc9d61d675bc9c543b35bbb8bf46f'
ROLL_COS = np.sqrt(.5)


def shoulder_field(skin):
    tree = BVHTree.FromObject(skin, bpy.context.evaluated_depsgraph_get())
    xs = np.linspace(55, 69, 281)
    ys = np.linspace(19.8, 24.5, 189)
    fields = {}
    for sign in (-1, 1):
        # Limit the sampling kernel to the upper sheet, not the vertical end face.
        def height(x, y):
            hit = tree.ray_cast((x, sign * y, 55), (0, 0, -1))[0]
            return max(hit.z, 31.5) if hit else 31.5

        h = np.array([[height(x, y) for y in ys] for x in xs])
        target = gaussian_filter1d(h, .34 / .025, axis=1, truncate=3)
        fields[sign] = RectBivariateSpline(xs, ys, gaussian_filter1d(target, 2, axis=0))

    def fair(p, part):
        x, y, z = p.T
        a = np.abs(y)
        end = 23.1 - .54 * ease(65, 68, x)
        w = ease(55, 56, x) * (1 - ease(68, 69, x)) * ease(31.5, 31.9, z)
        w *= ease(20.95, 21.42, a) * (1 - ease(end - .6, end, a))
        q = p.copy()
        for sign, field in fields.items():
            keep = (w > 0) & (sign * y > 0)
            # Leave the buried return alone and retain a positive thickness derivative.
            delta = field.ev(x[keep], a[keep]) - z[keep]
            q[keep, 2] += .98 * w[keep] * (1 - ease(.025, .065, np.abs(delta))) * delta
        return q

    return fair


def ribbon(mesh):
    p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
    edges = arr(mesh, 'edges', 'vertices', len(mesh.edges), np.int32, 2)
    # The source has two open strips and unused vertices. Only crossbars exceed
    # 0.2 mm, including the two terminal crossbars on each strip.
    a, b = edges.T
    bars = edges[np.linalg.norm(p[a] - p[b], axis=1) > .2]
    if len(bars) != 1018 or not np.array_equal(np.sort(bars.ravel()), np.unique(edges)):
        raise ValueError('Not the two continuous source ribbons')
    centre = p[bars].mean(1)
    scale = 1 - (1 - .125 / .26) * ease(52.9, 54, centre[:, 0])
    q = p.copy()
    q[bars] = centre[:, None] + (p[bars] - centre[:, None]) * scale[:, None, None]
    q = q.astype(np.float32).astype(float)
    drift = np.linalg.norm(q[bars].mean(1) - centre, axis=1).max()
    faces = arr(mesh, 'loop_triangles', 'vertices', len(mesh.loop_triangles), np.int32, 3)
    check_faces(p, q, faces)
    if drift > .01:
        raise ValueError('Lid centreline moved')
    mesh.vertices.foreach_set('co', q.astype(np.float32).ravel())
    mesh.update()
    return dict(bars=len(bars), drift=float(drift), moved=int(np.any(p != q, axis=1).sum()))


def area_vectors(p, faces):
    a, b, c = p[faces].transpose(1, 0, 2)
    return np.cross(b - a, c - a)


def check_faces(p, q, faces):
    if not np.all((area_vectors(p, faces) * area_vectors(q, faces)).sum(1) > 0):
        raise ValueError('Folded or collapsed lid triangle')


def shut_sweep(section, across, drop):
    # Arc length zero is the rear tangent. The two straight legs share one
    # 0.8 mm bend; height and bank follow the metal on either side of the gap.
    s, height, bank = section.T
    angle = np.arctan(-.069)
    radius = .8
    bend = np.clip(s, radius * (np.radians(-21.52218744) - angle), 0)
    a = angle + bend / radius
    forward = np.column_stack((np.cos(a), np.sin(a)))
    left = np.column_stack((-np.sin(a), np.cos(a)))
    centre = np.array([50.568, 20.652208]) + radius * np.array([-np.sin(angle), np.cos(angle)])
    xy = centre + forward * (s - bend)[:, None] - radius * left
    xy = xy[:, None] + left[:, None] * across[None, :, None]
    z = height[:, None] + bank[:, None] * across - drop
    return np.concatenate((xy, z[:, :, None]), axis=2)


def shut_points(name, p, fit):
    def smooth(u):
        t = np.clip(u, 0., 1.)
        return t * t * (3 - 2 * t)

    half = .183 / 2
    mirror = np.array([1, -1, 1])
    for key, size in [('top', 23), ('back', 23), ('side', 107)]:
        a = fit[key]
        if (a.shape != (size, 3) or not np.isfinite(a).all() or not np.all(np.diff(a[:, 0]) > 0)
                or not np.all((a[:, 1] > 32.7) & (a[:, 1] < 32.9)) or np.max(abs(a[:, 2])) > .2):
            raise ValueError('Invalid shut section')
    if name == 'seam_core':
        # Twenty-two closed sections, then six paired points at the cut end.
        d = np.interp(np.arange(22), [0, 7, 8, 13, 14, 21],
                      [-.205, -half, -.88 * half, .88 * half, half, .205])
        drop = .004 * smooth((abs(d) - half) / (.205 - half)) + .008 * (abs(d) < half)
        top = shut_sweep(fit['top'], d, drop)
        back = shut_sweep(fit['back'], d, drop + .003)
        strip = np.concatenate((top[:-1], back[:-1, ::-1]), axis=1)
        side = np.vstack((strip.reshape(-1, 3), top[-1, 8:14], back[-1, 13:7:-1]))
        q = np.vstack((side * mirror, side))
    elif name == 'boot_shut':
        # The original ribbon has unused vertices. The inner and outer rails
        # exchange order on the other side. Keep the aft splice in place.
        bars = np.arange(107)[:, None] + [0, 518]
        x = p[bars, 0].mean(1)
        blend = smooth((x - 54.44) / (55.535 - 54.44))[:, None, None]
        drop = .016 * (1 - smooth((fit['side'][:, 0] - .102) / .24))
        side = shut_sweep(fit['side'], np.array([-half, half]), drop[:, None])
        q = p.copy()
        for ids, target in [(bars, side), (bars[:, ::-1] + 1036, side * mirror)]:
            q[ids] = target + blend * (p[ids] - target)
    else:
        raise ValueError('Unexpected shut part')
    return q.astype(np.float32).astype(float)


def shut_corner():
    from backlight import update_paint

    path = Path(__file__).resolve().parents[1] / 'agents/ref/shut-section.npz'
    if hashlib.sha256(path.read_bytes()).hexdigest() != 'd8000ab3bad064c582a11602f43bcf72a01e867ff032b139448fd4ab203dfdcc':
        raise ValueError('Unexpected shut section table')
    with np.load(path) as table:
        fit = dict(table)
    result = {}
    for name, slots, count, limit in [('seam_core', ['Matte', 'Shadow'], 1960, .44),
                                      ('boot_shut', ['Shut gap'], 428, .27)]:
        obj = bpy.data.objects[name]
        m = obj.data
        if not obj.matrix_world.is_identity or m.has_custom_normals or [s.name for s in m.materials] != slots:
            raise ValueError('Unexpected shut transform, normals or materials')
        p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
        faces = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
        q = shut_points(name, p, fit)
        check_faces(p, q, faces)
        travel = np.linalg.norm(q - p, axis=1)
        if np.count_nonzero(travel) != count or travel.max() > limit:
            raise ValueError('Unexpected shut footprint or travel')
        m.vertices.foreach_set('co', q.astype(np.float32).ravel())
        m.update()
        if not np.array_equal(faces, arr(m, 'loop_triangles', 'vertices', len(faces), np.int32, 3)):
            raise ValueError('Shut triangulation changed')
        if name == 'seam_core':
            m.materials[1] = bpy.data.objects['boot_shut'].data.materials[0]
            bpy.context.view_layer.update()
            update_paint(obj, studio_mask(), np.ones(len(m.loops), bool))
        result[name] = dict(moved=count, max_mm=float(travel.max()))
    return result


def returns(mesh):
    # Two buried folds under the front of the lid. IDs belong to the digest above.
    ids = np.array([122178, 122222, 122464, 122527, 122599, 122717, 122750, 122842,
                    122907, 123007, 123046, 123103, 123157, 123292, 123355, 465940,
                    465984, 466225, 466288, 466359, 466477, 466509, 466601, 466665,
                    466765, 466804, 466860, 466914, 467049, 467111])
    p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
    f = arr(mesh, 'loop_triangles', 'vertices', len(mesh.loop_triangles), np.int32, 3)
    f = f[np.isin(f, ids).any(1)]
    fixed = ~np.isin(f, ids)
    neighbours = [np.unique(f[(f == i).any(1)]) for i in ids]
    normals = area_vectors(p, f)
    area = np.linalg.norm(normals, axis=1)
    normals /= area[:, None]
    q = p.copy()
    for _ in range(5):
        q[ids] = [.8 * q[i] + .2 * q[ring].mean(0) for i, ring in zip(ids, neighbours)]
        # Enforce a positive projected area while relaxing the crumpled return.
        for _ in range(16):
            gap = .25 * area - (normals * area_vectors(q, f)).sum(1)
            if gap.max() < 1e-8:
                break
            a, b, c = q[f].transpose(1, 0, 2)
            for j in np.flatnonzero(gap > 0):
                grad = np.cross(normals[j], [c[j] - b[j], a[j] - c[j], b[j] - a[j]])
                grad[fixed[j]] = 0
                q[f[j]] += gap[j] * grad / (grad * grad).sum()
    q = q.astype(np.float32).astype(float)
    check_faces(p, q, f)
    for i in ids:
        mesh.vertices[int(i)].co = q[i]
    mesh.update()
    return dict(moved=len(ids), max_mm=float(np.linalg.norm(q[ids] - p[ids], axis=1).max()))


def deck_field(skin):
    body = bpy.data.objects['body']
    xs = np.arange(49.25, 58.01, .0625)
    ys = np.arange(-13, 13.01, .125)

    def height(x, y):
        hits = (o.ray_cast((x, y, 36), (0, 0, -1), distance=5) for o in (skin, body))
        return max(p.z for ok, p, _, _ in hits if ok)

    h = np.array([[height(x, y) for y in ys] for x in xs])
    end = xs.searchsorted(56)
    slope = h[end + 8] - h[end - 8]
    front = 33.42 + .018 * ease(1, 9, np.abs(ys))
    secant = (h[end] - front) / 5.5
    target = CubicSpline([50.5, 56], np.array([front, h[end]]),
                         bc_type=((1, secant), (1, slope)))(xs)
    field = RectBivariateSpline(xs, ys, gaussian_filter(target - h, (.96, .85)))

    def fair(p, part):
        q = p.copy()
        x, y, z = p.T
        a = np.abs(y)
        i = (x > 49.97) & (x < 57.5) & (z > 33) & (a < 11.6)
        x, y, z, a = x[i], y[i], z[i], a[i]
        # The open centre seam reaches farther back than the rest of the flange.
        begin = 50.94 - .97 * ease(.35, 4.5, a)
        w = ease(begin, begin + .38, x) * ease(57.5, 55, x)
        w *= ease(11.6, 9.85, a) * ease(33, 33.15, z)
        q[i, 2] += w * field.ev(x, y)
        return q

    return fair


def lamp_returns(mesh, skin, seat=False):
    p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
    x, y, z = p.T
    ids = np.flatnonzero((x > 65.9) & (x < 67.33) & (abs(y) > 25) & (abs(z - 27.27) < .0001))
    q = p.copy()
    if seat:
        # Carry the end of the horizontal return down the short vertical joint.
        end = ids[x[ids] < 65.94]
        lower = np.flatnonzero((abs(x - 65.93315) < .0001) & (abs(abs(y) - 25.9594) < .0001)
                               & (abs(z - 27.09718) < .0001))
        if len(end) != 2 or len(lower) != 2:
            raise ValueError('Missing lamp return corners')
        q[ids, 1] += np.sign(y[ids]) * .0043
        q[end, 0] -= .016
        q[end, 1] = y[end] + np.sign(y[end]) * .014
        q[lower, 0] -= .0165
        q[lower, 1] += np.sign(y[lower]) * .0185
        ids = np.r_[ids, lower]
    else:
        for j in ids:
            side = np.sign(y[j])
            hit, v, _, _ = skin.ray_cast((x[j], side * 30, 27.271), (0, -side, 0), distance=6)
            if not hit:
                raise ValueError('Missing lid edge over lamp return')
            q[j, 1] = v.y - side * .003
    move = float(np.linalg.norm(q[ids] - p[ids], axis=1).max())
    if len(ids) != (30 if seat else 28) or move > (.025 if seat else .21):
        raise ValueError('Unexpected lamp return profile')
    faces = arr(mesh, 'loop_triangles', 'vertices', len(mesh.loop_triangles), np.int32, 3)
    faces = faces[np.isin(faces, ids).any(1)]
    check_faces(p, q.astype(np.float32).astype(float), faces)

    # Keep the established flank tangent and paint UVs as the local face frames turn.
    n = len(mesh.loops)
    normals = arr(mesh, 'corner_normals', 'vector', n, k=3)
    encoded = arr(mesh.attributes['custom_normal'], 'data', 'value', n, np.int16, 2)
    affected = np.isin(arr(mesh, 'loops', 'vertex_index', n, np.int32), np.unique(faces))
    mesh.vertices.foreach_set('co', q.astype(np.float32).ravel())
    mesh.update()
    mesh.normals_split_custom_set(normals.tolist())
    mesh.update()
    layer = mesh.attributes['custom_normal']
    encoded[affected] = arr(layer, 'data', 'value', n, np.int16, 2)[affected]
    layer.data.foreach_set('value', encoded.ravel())
    mesh.update()
    return dict(moved=len(ids), max_mm=move)


def shoulder_grid():
    deps = bpy.context.evaluated_depsgraph_get()
    trees = [BVHTree.FromObject(bpy.data.objects[key], deps) for key in ('body', 'boot_skin')]
    xs, ys = np.arange(46, 60.01, .05), np.arange(11, 26.01, .05)

    def sample(x, y):
        hits = (tree.ray_cast((x, y, 36), (0, 0, -1), 6) for tree in trees)
        return max(((p.z, *n) for p, n, _, _ in hits if p is not None), default=(0.,) * 4)

    return np.array([[[sample(x, side * y) for y in ys] for x in xs] for side in (-1, 1)])


def on_grid(grid, p):
    side = (p[:, 1] > 0).astype(int)
    return map_coordinates(grid, [side, (p[:, 0] - 46) * 20, (abs(p[:, 1]) - 11) * 20],
                           order=1, mode='nearest')


def deck_slopes(grid, p, along, across):
    # Integrate over projected area, excluding the recessed shut and buried returns.
    h, nx, ny, nz = grid.transpose(3, 0, 1, 2)
    valid = (nz > .85) & (h > 31.6) & (h < 33.6) & (h >= median_filter(h, (1, 5, 11)) - .032)

    def smooth(a):
        return gaussian_filter(a * valid, (0, along * 20, across * 20), truncate=3)

    denominator = np.maximum(smooth(1.), 1.e-12)
    return np.column_stack([on_grid(-smooth(n / np.maximum(nz, .7)) / denominator, p)
                            for n in (nx, ny)])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1.e-16)


def deck_weights(p, faces, grid):
    x, y, z = p.T
    w = ease(49.27, 50.44, x) * ease(58.2, 54.1, x) * ease(24.5, 22.45, abs(y))
    w *= ease(.055, .012, abs(on_grid(grid[..., 0], p) - z)) * ease(32, 32.42, z)
    for name in ('boot_shut', 'seam_core'):
        m = bpy.data.objects[name].data
        pts = arr(m, 'vertices', 'co', len(m.vertices), k=3)
        tri = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
        samples = np.vstack((pts[np.unique(tri)], pts[tri].mean(1)))
        w *= ease(.32, 1.15, cKDTree(samples).query(p)[0])
    w[w < .015] = 0
    tri = faces[(w[faces] > 0).any(1)]
    n = area_vectors(p, tri)
    w[tri[(unit(n)[:, 2] < .82) | (n[:, 2] < 2.e-7)]] = 0
    w *= ease(20.92, 21.67, abs(y))
    # Loose duplicates must not inherit the height of a coincident mirror mate.
    used = np.zeros(len(p), bool)
    used[tri] = True
    w[~used | (w < .015)] = 0
    return w


def shoulder_heights(p, tri, w, grid):
    centres = p[tri].mean(1)
    x, y, _ = centres.T
    before = area_vectors(p, tri)
    old = -before[:, :2] / before[:, 2, None]
    target = deck_slopes(grid, centres, 1.8, 1.05)
    # Pull the longitudinal valley towards the chord, retaining the transverse roll.
    ends = [on_grid(grid[..., 0], np.column_stack((np.full_like(y, end), y))) for end in (49.5, 56.5)]
    fade = ease(49.5, 50, x) * ease(56.5, 55.5, x) * ease(20.95, 21.75, abs(y)) * ease(24.3, 23.25, abs(y))
    target[:, 0] += 1.05 * fade * ((ends[1] - ends[0]) / 7 - old[:, 0])
    return fit_slopes(p, tri, w, p, target - old)


def fit_slopes(p, tri, w, coords, correction, roll=False):
    before = area_vectors(coords, tri)
    physical = area_vectors(p, tri) if roll else before

    # Each pair of mirror mates shares one height change. Differentiate the
    # triangle interpolants with the fixed boundary included in their stencils.
    active = w > 0
    key = coords[active] if roll else abs(p[active])
    _, group = np.unique(key.round(4), axis=0, return_inverse=True)
    group = group.ravel()
    col = np.full(len(p), -1)
    col[active] = group
    a, b, c = coords[tri].transpose(1, 0, 2)
    basis = np.stack((b - c, c - a, a - b), axis=1) / before[:, 2, None, None]
    i, j = np.where(active[tri])
    shape = (len(tri), group.max() + 1)
    gradients = [coo_matrix((g[i, j], (i, col[tri[i, j]])), shape=shape).tocsr()
                 for g in (basis[:, :, 1], -basis[:, :, 0])]
    projected = abs(before[:, 2])
    wt = np.clip(projected / np.median(projected), .04, 6.)
    resistance = np.zeros(shape[1])
    np.maximum.at(resistance, group, 1 / w[active])
    rhs = sum(g.T @ (wt * w[tri].mean(1) * correction[:, k]) for k, g in enumerate(gradients))
    penalty = np.zeros(len(tri))
    q = p.copy()
    hold = (.22 if roll else .175) * resistance
    for _ in range(24):
        matrix = diags(hold**2) + sum(g.T @ diags(wt + penalty) @ g for g in gradients)
        change = spsolve(matrix.tocsc(), rhs)
        if roll:
            side = np.sign(p[active, 1])
            delta = ROLL_COS * change[group, None] * np.column_stack([side, np.ones(len(side))])
            q[active, 1:] = (p[active, 1:] + delta).astype(np.float32)
        else:
            q[active, 2] = (p[active, 2] + change[group]).astype(np.float32)
        dot = (unit(physical) * unit(area_vectors(q, tri))).sum(1)
        angle = np.degrees(np.arccos(np.clip(dot, -1., 1.)))
        if roll:
            if np.percentile(angle, 99) < 4.9 and angle.max() < 7.85:
                return q
            high = angle > 4.65
            penalty[high] = (penalty[high] + .06 * wt[high]) * (angle[high] / 4.3)**2
        elif np.percentile(angle, 99) <= 4.95 and angle.max() < 7.9:
            return q
        else:
            high = angle > 4.75
            penalty[high] = (penalty[high] + .06 * wt[high]) * (angle[high] / 4.4)**2
    raise ValueError('Deck shoulder rotation limit not reached')


def roll_coords(p):
    x, y, z = p.T
    return np.column_stack([x, ROLL_COS * (abs(y) - z + 8), ROLL_COS * (abs(y) + z - 56)])


def roll_grid(skin):
    # The lamp-side shoulder is steep. Sample across the roll at 45 degrees
    # rather than foreshortening the lower half with vertical deck rays.
    tree = BVHTree.FromObject(skin, bpy.context.evaluated_depsgraph_get())
    c = ROLL_COS

    def sample(x, u, side):
        origin = (x, side * (24 + c * (6 + u)), 32 + c * (6 - u))
        v, n, _, _ = tree.ray_cast(origin, (0, -side * c, -c), 10)
        if v is None:
            return -10., 0., 0., 0.
        return c * (abs(v.y) + v.z - 56), n.x, c * (side * n.y - n.z), c * (side * n.y + n.z)

    xs, us = np.arange(44, 67.01, .06), np.arange(-3, 6.01, .06)
    return xs, us, np.array([[[sample(x, u, side) for u in us] for x in xs] for side in (-1, 1)])


def roll_weights(p, faces, coords, front=False):
    x, u, h = coords.T
    if front:
        w = ease(46.34, 46.85, x) * ease(52., 51.1, x) * ease(1.44, 2.6, u) * ease(4.10, 3.30, u)
        w *= ease(27.48, 28.13, p[:, 2]) * ease(1.3, .8, abs(h))
    else:
        w = ease(46.55, 49.7, x) * ease(64.12, 60.65, x) * ease(1.32, 2.7, u) * ease(5.28, 4.13, u)
        w *= ease(27.5, 28.4, p[:, 2]) * ease(1.3, .88, abs(h))
    tri = faces[(w[faces] >= .01).any(1)]
    used = np.zeros(len(p), bool)
    used[tri] = True
    w[~used | (w < .01)] = 0
    n = area_vectors(p, tri)
    normal = unit(n)
    up = ROLL_COS * (normal[:, 2] + normal[:, 1] * np.sign(p[tri[:, 0], 1]))
    w[tri[(up < .73) | (np.linalg.norm(n, axis=1) < 1.e-7)]] = 0
    return w


def roll_heights(p, tri, w, coords, grid):
    xs, us, data = grid
    a, b = np.meshgrid(xs, us, indexing='ij')
    valid = (data[..., 3].min(0) > .74) & (a > 46.44) & (a < 64.3) & (b >= 1.32) & (b <= 5.22)
    basis = np.polynomial.chebyshev.chebvander2d((a - 55) / 9, (b - 3.3) / 2, (4, 4))
    coeff = np.linalg.lstsq(basis[valid], data[..., 0].mean(0)[valid], rcond=None)[0]
    surface = RectBivariateSpline(xs, us, np.einsum('ijk,k->ij', basis, coeff))

    # Take the longitudinal slope from the whole panel. Across it, turn at
    # a steady rate between the two measured tangents either side of the flat.
    x, u, _ = coords[tri].mean(1).T
    span = (xs > 46.75) & (xs < 64.2)
    angles = []
    for edge in (1.95, 4.45):
        band = abs(us - edge) < .15
        theta = np.arctan2(data[:, :, band, 2], data[:, :, band, 3]).mean((0, 2))
        angles.append(np.polynomial.Polynomial.fit(xs[span], theta[span], 3)(x))
    t = (u - 1.95) / 2.5
    target = np.column_stack([surface.ev(x, u, dx=1), -np.tan((1 - t) * angles[0] + t * angles[1])])
    n = area_vectors(coords, tri)
    return fit_slopes(p, tri, w, coords, target + n[:, :2] / n[:, 2, None], roll=True)


def front_roll(p, w, coords, grid):
    xs, us, data = grid
    rows, cols = (xs > 46.33) & (xs <= 53), (us >= 1.18) & (us <= 5.5)
    xs, us = xs[rows], us[cols]
    height = data[..., 0].mean(0)[rows][:, cols]
    if height.min() < -1.5:
        raise ValueError('Missing front shoulder section')

    # Join the slopes on the pillar and lamp sides of the brief reversal.
    start, end = 46.4, 51.56
    ends, slopes = [], []
    for edge, sign in ((start, 1), (end, -1)):
        t = xs - edge
        band = (t * sign >= -.04) & (t * sign <= .48)
        z = np.polynomial.polynomial.polyfit(t[band], height[band], 2)
        ends.append(z[0])
        slopes.append(z[1])
    bridge = CubicHermiteSpline([start, end], ends, slopes)
    delta = bridge(xs.clip(start, end)) - height
    fit = RectBivariateSpline(xs, us, gaussian_filter(delta, (.095 / .06, .14 / .06)))

    # Subtract the common lift at u=3.8 so the lower roll stays in place.
    active = w > 0
    x, u, _ = coords[active].T
    radial = fit.ev(x, u) - .78 * fit.ev(x, np.full_like(x, 3.8))
    radial *= ease(1.42, 3.20, u)
    shift = radial * w[active] * 1.42 * ease(end, end - .36, x)
    q = p.copy()
    q[active, 1:] += ROLL_COS * shift[:, None] * np.column_stack((np.sign(p[active, 1]), np.ones(len(x))))
    return q.astype(np.float32).astype(float)


def roll_normals(skin, p):
    _, _, data = roll_grid(skin)
    valid = data[..., 3] > .7
    x, u, _ = roll_coords(p).T
    side = np.sign(p[:, 1])

    def smooth(v):
        return gaussian_filter(v, (0, .32 / .06, .19 / .06), truncate=3)

    denominator = np.maximum(smooth(valid.astype(float)), 1.e-10)
    sample = [(side > 0).astype(int), (x - 44) / .06, (u + 3) / .06]
    a, b = [map_coordinates(smooth(valid * data[..., i] / np.maximum(.6, data[..., 3])) / denominator,
                            sample, order=1, mode='nearest') for i in (1, 2)]
    return unit(np.column_stack([a, ROLL_COS * side * (b + 1), ROLL_COS * (1 - b)]))


def crown_weights(p, faces, grid):
    x, y, z = p.T
    w = ease(50.36, 50.91, x) * ease(59.21, 58.25, x)
    w *= ease(16.3, 17.4, abs(y)) * ease(20.37, 20.315, abs(y))
    w *= ease(.04, .012, abs(on_grid(grid[..., 0], p) - z))
    w[w < .01] = 0

    # Every edge incident on a candidate has both of its triangles in this
    # subset, except at the open perimeter overlapping the fixed body.
    tri = faces[(w[faces] > 0).any(1)]
    used = np.zeros(len(p), bool)
    used[tri] = True
    w[~used] = 0
    edges = np.sort(tri[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    edge, count = np.unique(edges, axis=0, return_counts=True)
    w[edge[count == 1]] = 0
    n = area_vectors(p, tri)
    w[tri[(unit(n)[:, 2] < .89) & (np.linalg.norm(n, axis=1) > 1.e-6)]] = 0
    return w


def crown_field(p, w):
    net = json.loads((Path(__file__).resolve().parents[1] / 'agents/ref/lid-crown.json').read_text())
    heights = np.array(net['height_change_mm'])

    def basis(x, span, count):
        knots = np.linspace(*span, count - 2)
        return BSpline(np.pad(knots, 3, mode='edge'), np.eye(count), 3, extrapolate=False)(x)

    active = w > 0
    x, y, _ = abs(p[active]).T
    u = basis(x, net['x_mm'], heights.shape[0])
    v = basis(y, net['abs_y_mm'], heights.shape[1])
    # The body overlap turns inboard at the corner. Start each section
    # behind that turn, and come back to the original metal before the groove.
    corner = 50.66 - .42 * ease(17.78, 18.43, y) - .4 * ease(18.43, 19, y)
    fade = ease(corner + .04, corner + .78, x) * ease(59.18, 58.1, x)
    fade *= ease(15.52, 16.76, y) * ease(20.37, 19.88, y)
    delta = np.zeros(len(p))
    delta[active] = np.einsum('ij,jk,ik->i', u, heights, v) * fade * w[active]
    if not np.isfinite(delta).all():
        raise ValueError('Lid crown outside fitted sections')
    return delta


def crown_heights(p, faces, w):
    delta = crown_field(p, w)
    active = abs(delta) > 1.e-8
    tri = faces[active[faces].any(1)]
    before = area_vectors(p, tri)
    # The old tessellation includes edges shorter than a float32 height
    # increment. Give their endpoints one displacement before rounding.
    edges = np.roll(p[tri], -1, axis=1) - p[tri]
    i, j = np.where(np.linalg.norm(edges, axis=2) < .00008)
    graph = coo_matrix((np.ones(len(i)), (tri[i, j], tri[i, (j + 1) % 3])), shape=(len(p), len(p)))
    _, group = connected_components(graph, directed=False)
    move = (np.bincount(group, delta) / np.bincount(group))[group]
    q = p.copy()
    q[active, 2] = (p[active, 2] + move[active]).astype(np.float32)

    # Relax rotations on the two rings around any remaining sliver, with
    # the rest of the spline and the perimeter held fixed.
    def rotation():
        dot = (unit(before) * unit(area_vectors(q, tri))).sum(1)
        return np.degrees(np.arccos(np.clip(dot, -1., 1.)))

    angle = rotation()
    high = angle > 7.5
    if high.any():
        free = np.zeros(len(p), bool)
        free[tri[high]] = True
        for _ in range(2):
            free[tri[free[tri].any(1)]] = True
        free = np.isin(group, group[free]) & active
        local = free[tri].any(1)
        t = tri[local]
        a, b, c = p[t].transpose(1, 0, 2)
        basis = np.stack((b - c, c - a, a - b), axis=1)
        basis /= np.maximum(np.linalg.norm(before[local], axis=1), 1.e-13)[:, None, None]
        _, col = np.unique(group[free], return_inverse=True)
        index = np.full(len(p), -1)
        index[free] = col.ravel()
        i, j = np.where(free[t])
        shape = (len(t), col.max() + 1)
        penalty = np.where(high[local], .3 * (angle[local] / 6.8)**2, 0.)
        matrix = diags(np.full(shape[1], 30.))
        rhs = np.zeros(shape[1])
        for v in (basis[:, :, 1], -basis[:, :, 0]):
            g = coo_matrix((v[i, j], (i, index[t[i, j]])), shape=shape).tocsr()
            matrix += g.T @ diags(1 + penalty) @ g
            rhs -= g.T @ (penalty * np.sum(v * move[t], axis=1))
        change = spsolve(matrix.tocsc(), rhs)
        q[free, 2] = (p[free, 2] + move[free] + change[col.ravel()]).astype(np.float32)
        angle = rotation()
    if np.percentile(angle, 99) > 5 or angle.max() > 8:
        raise ValueError('Lid crown rotation limit exceeded')
    return q


def finish_shoulders(skin, source):
    from backlight import update_paint, write_normals

    m = skin.data
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    faces = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    roll = source in (STEP211, STEP213)
    grid = roll_grid(skin) if roll else shoulder_grid()
    if roll:
        coords = roll_coords(p)
        w = roll_weights(p, faces, coords, front=source == STEP213)
    elif source == STEP212:
        w = crown_weights(p, faces, grid)
    else:
        w = deck_weights(p, faces, grid)
    tri = faces[(w[faces] > 0).any(1)]
    if source == STEP213:
        q = front_roll(p, w, coords, grid)
    elif roll:
        q = roll_heights(p, tri, w, coords, grid)
    elif source == STEP212:
        q = crown_heights(p, tri, w)
    else:
        q = shoulder_heights(p, tri, w, grid)
    check_faces(p, q, tri)
    peak = float(np.linalg.norm(q - p, axis=1).max())
    if peak > (.02 if roll else .075):
        raise ValueError('Excessive deck shoulder displacement')

    lv = arr(m, 'loops', 'vertex_index', len(m.loops), np.int32)
    normals = arr(m, 'corner_normals', 'vector', len(lv), k=3)
    encoded = arr(m.attributes['custom_normal'], 'data', 'value', len(lv), np.int16, 2)
    m.vertices.foreach_set('co', q.astype(np.float32).ravel())
    m.update()
    bpy.context.view_layer.update()

    # Measure the finished triangles again; the target slopes are not paint normals.
    target = np.zeros_like(q)
    active = np.isin(lv, tri)
    if roll:
        target[w > 0] = roll_normals(skin, q[w > 0])
        outward = (normals[active] * target[lv[active]]).sum(1) > .84
    else:
        along, across = (.32, .23) if source == STEP212 else (.46, .46)
        slopes = deck_slopes(shoulder_grid(), q[w > 0], along, across)
        target[w > 0] = unit(np.column_stack((-slopes, np.ones(len(slopes)))))
        outward = normals[active, 2] > .8
    mix = w[lv[active], None] * outward[:, None]
    normals[active] = unit(normals[active] + mix * (target[lv[active]] - normals[active]))
    write_normals(m, normals, encoded, active)
    starts = arr(m, 'polygons', 'loop_start', len(m.polygons), np.int32)
    sizes = arr(m, 'polygons', 'loop_total', len(m.polygons), np.int32)
    update_paint(skin, studio_mask(), np.repeat(np.logical_or.reduceat(active, starts), sizes))
    return dict(moved=int(np.any(q != p, axis=1).sum()), max_mm=peak)


def main(out, report):
    source = Path(bpy.data.filepath)
    if len({Path(s).resolve() for s in (source, out, report)}) != 3:
        raise ValueError('Use separate input, output and report files')
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    skin = bpy.data.objects['boot_skin']
    if digest == STEP231:
        result = shut_corner()
    elif digest == STEP215:
        result = dict(body=lamp_returns(bpy.data.objects['body'].data, skin, seat=True))
    elif digest in (STEP209, STEP211, STEP212, STEP213):
        result = dict(boot_skin=finish_shoulders(skin, digest))
    elif digest == STEP200:
        deck = edit(skin, studio_mask(), deck_field(skin), preserve_encoding=True)
        if max(deck['max_mm']) > .05:
            raise ValueError('Deck displacement exceeded 0.05 mm')
        result = dict(boot_skin=deck, body=lamp_returns(bpy.data.objects['body'].data, skin))
    elif digest == SOURCE:
        result = dict(body=returns(bpy.data.objects['body'].data),
                      boot_shut=ribbon(bpy.data.objects['boot_shut'].data),
                      boot_skin=edit(skin, studio_mask(), shoulder_field(skin), preserve_encoding=True))
        if max(result['boot_skin']['max_mm']) > .15:
            raise ValueError('Shoulder displacement exceeded 0.15 mm')
    else:
        raise ValueError('Use the unmodified Step 194, 200, 209, 211, 212, 213, 215 or 231 study')
    print('LID', result)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    Path(report).write_text(json.dumps(result, indent=2))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
