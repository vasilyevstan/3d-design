"""Rear opening, finish, pillars, lined sightline and quarter-window returns."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from deckwindow import ease, edit, studio_mask
from paint2 import arr
from scipy.interpolate import CubicHermiteSpline, CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix, diags, vstack
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree


SOURCE = '0de711841b33f26b91e3606f32e7c632c5afcfb803595a9b44952d7043f0c04c'
STEP197 = '1822558b2baeb3baefd7acf7a5242b44a0b1ca742d26ee945ceb9723c546372a'
STEP198 = 'd9b6defa37d05fc11c917b4b27d1ae83ed85893e5d57432fb3ca0d6a43cc94fe'
STEP199 = '58054a86aebbf192bff17a32b0fd91ba30ab19b08f3f37b2a353410e324a710e'
STEP201 = '801632b448faab6030634633c52da7599e95848048f09c81fda6ea75204c611b'
STEP202 = 'eb955bf51ab376012b690c94ad086ef64de7931d86a24cfc3b05716346a0ec02'
STEP203 = '25a6d672c77d0fde97f05de31c517e69959d738a1f7070990aa0f9ce8cd0ce22'
STEP204 = '3c28863cf2f7aa07538cf71d1bd59c50062af675dabc170944b3fb647ff664c8'
STEP205 = 'e6ff6f412b6e92bb6404f470f960cd4deb78128df41f46eca7930f80c758d6b5'
STEP206 = '843960edc5c0fa2f26d7ee49fe292dbc392ff705b140bb287f12f94142e1a3d1'
STEP207 = '147348c4cbcd606f3ebde88055c178a8c3c8329c1d8b7b43407a6660576ef2f5'
STEP208 = 'e1c4acf3ba3f02b687ae396801e52e856de1c52453b376842f7aa82e169e358e'
STEP210 = '42859dd9f1e4b4a8ba37d82df93cc9c3e01044d31f7ba83bc6fb39dbbdd2845d'
STEP227 = '90d3b8cb0063f68a05eed8ff5b9a3c136b22f93b0fa4d33d6815e704ed4dc77d'
STEP228 = '37dfec622d8c5c4d1fd3ecdd98a37f2c6bddbd747cbd944279dacae0d49b0e59'
STEP229 = 'd853378595bbeb1783f4ff96415b9390476018e5122c8c34ad1b4d59e866adb2'
FRAME = ('body', 'dlo_chrome', 'header_return_L', 'header_return_R', 'quarter_panel', 'rear surround', 'tub')
REAR_ROLL = {
    'body': (5966, (24.4, 15.45, 31.3), (45, 25, 44), .28),
    'boot_skin': (7048, (46.6, 23.55, 30.5), (55.5, 26.25, 33), .12),
}
ROOF_EDGE = (3480, (17, 16.3, 42.6), (23.5, 18.1, 44), .10)


def opening(mesh):
    ring = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3).reshape(1440, 16, 3)
    h = ring[:181:10, 6]
    header = CubicSpline(np.r_[-h[:0:-1, 1], h[:, 1]], np.r_[h[:0:-1, 2], h[:, 2]])

    def crown(p, part):
        x, y, z = p.T
        a = np.abs(y)
        # Carry the first strip of painted metal with the seal, then blend to the fixed chrome.
        d = a - (15.04 + .338 * (x - 30.65))
        strip = .7 + .85 * ease(30.5, 33, x)
        edge = 3.6 + .32 * ease(31.5, 33, x) + .58 * ease(33, 36, x)
        # A nearly linear approach avoids a concentrated change of slope above the turn.
        ramp = (np.clip(x - 23, 0, 7) - .75) / 5.5
        end = np.clip(np.minimum(x - 23, 30 - x) / 1.5, 0, 1)
        cap = 1.5 / 5.5 * end ** 3 * (1 - .5 * end)
        roof = np.where(x < 24.5, cap, np.where(x > 28.5, 1 - cap, ramp))
        roof += .10 * ease(23, 25.4, x) * (1 - ease(25.4, 29.6, x))
        w = (1 - ease(strip, edge, d)) * roof * ease(31.5, 34, z)
        w *= 1 - .27 * ease(30, 39, x) - .73 * ease(37.5, 42, x)
        dx = -.055 + .615 * ease(12, 14.8, a)
        dy = .48 * ease(6, 14.8, a) * np.sign(y)
        dz = .01925 + (.375 - .01925) * ease(3, 14.5, a)
        q = p + w[:, None] * np.column_stack((dx, dy, dz))

        # One symmetric header arch, blending into the turns before the seal changes direction.
        lane = np.minimum(a, 15)
        arch = (np.hypot(lane, .6) ** 1.32 - .6 ** 1.32) / (np.hypot(14.6, .6) ** 1.32 - .6 ** 1.32)
        lift = 42.729 - .56 * arch - header(lane)
        m = (1 - ease(12, 14.6, a)) * roof * (1 - ease(31, 39, x))
        m *= ease(33, 37, z)
        q[:, 2] += m * (lift - (q[:, 2] - z))
        q[:, 0] -= .035 * m * ease(2, 8, a)
        if part == 'rear surround':
            seat = (1 - ease(30.34, 30.54, x)) * (1 - ease(.23, .62, np.abs(a - 12.65)))
            q[:, 2] += .014 * seat
        return q

    def station(p):
        x, y, z = p.T
        return x + .3 * (np.abs(y) - 15) - .5 * (z - 42)

    rail = crown(ring[:456, 6], 'rear surround')
    target = rail.copy()
    # Absolute half-width and height fitted to the two projected rails.
    run = np.arange(255, 455)
    t = rail[run, 0] - 40
    target[run, 1:] = np.polynomial.polynomial.polyval(t, [
        [18.52250587, 37.75297406], [.31468127, -.59240126],
        [-.00220582, -.00629188], [-.00065826, .00070209],
        [-.00001549, .00003882], [.000001828, -.000001465]]).T
    turn = CubicHermiteSpline([185, 255], target[[185, 255]],
                              [(rail[185] - rail[182]) / 3, (target[258] - target[255]) / 3])
    target[185:255] = turn(np.arange(185, 255))
    target[run, 1] -= .032 * ease(252, 278, run) * (1 - ease(305, 345, run))
    # Correct the oblique trace nearly along the rear sightline.
    target[run] += (ease(295, 311, run) * (1 - ease(311, 329, run)))[:, None] * [-.12, .016, .004]
    i = np.arange(165, 456)
    delta = (target[i] - rail[i]) * (1 - ease(436, 454, i))[:, None]
    delta = gaussian_filter1d(delta, 2, axis=0)
    delta += (1 - ease(194, 220, i))[:, None] * (gaussian_filter1d(delta, 9, axis=0) - delta)
    s = station(rail[i])
    section = CubicSpline(s, np.column_stack((rail[i, 1:], delta, i)))
    underside = cKDTree(ring[np.r_[400:443, 998:1041], 14])

    def shape(p, part):
        q = crown(p, part)
        u = station(q)
        keep = (u > s[0]) & (u < s[-1]) & (q[:, 2] > 30)
        x, y, z = q[keep].T
        width, height, dx, dy, dz, j = section(u[keep]).T
        d = np.abs(y) - width
        h = z - height
        lower = ease(35, 40, x)
        w = ease(-5, -.6, d) * (1 - ease(1.35 + .3 * lower, 3.12 + 1.35 * lower, d))
        # Follow the foot of the pillar rather than cutting it off across the paint.
        w *= ease(-3.5, -.5, h) * (1 - ease(.4, 2, h))
        w *= ease(30, 32.6, z) * ease(165, 177, j) * (1 - ease(47, 47.7, x))
        w *= 1 - ease(43, 46, x) * ease(20.6, 22.25, np.abs(y))
        if part == 'rear surround':
            # Carry the hidden return down to the glass, leaving the visible rail fixed.
            # Include the 0.001 mm normal-transport probes around each source vertex.
            lip = underside.query(p[keep], distance_upper_bound=.002)[0] < .002
            ramp = ease(43.85, 44.05, x) * (1 - ease(46.65, 47.16, x))
            drop = .95 * lip * ramp * np.minimum(.425, dz + .107)
            dx -= .22 * drop
            dy += .18 * drop
            dz -= drop
        if part == 'tub':
            w *= 1 - ease(41, 44, x) * (1 - ease(-.18, 0, h))
        # Fair the painted strip between the lip and the fixed chrome.
        shoulder = ease(36, 39, x) * (1 - ease(40, 41.6, x))
        dz += .024 * (40.2 - x) * shoulder * ease(.45, 1.15, d) * (1 - ease(1.6, 3, d))
        q[keep] += w[:, None] * np.column_stack((dx, dy * np.sign(y), dz))
        return q

    return shape


def upper_opening(p, part):
    x, y, z = p.T
    a = np.abs(y)
    # Across the sail, fill the trough and release the high shoulder behind it.
    u = .82 * (x - 31.1) - .57 * (a - 18.65)
    w = ease(16.97, 18.02, a) * ease(20.19, 18.35, a) * ease(37, 40, z) * ease(29.25, 30.52, x)
    h = (.285 * np.exp(-((u + .61) / 1.52)**2) - .182 * np.exp(-((u - 1.85) / 1.85)**2))
    h *= w * ease(-3, -1.6, u) * ease(6, 4, u)

    # Use one affine slope through the interleaved chrome and body triangles.
    def roll(start):
        t = np.clip((x - start) / .6, 0, 1)
        return np.maximum(x - start - .6, 0) + .6 * t**3 * (1 - .5 * t)

    flat = (ease(18.04, 18.97, a) * ease(20.7, 19.78, a) * ease(38.4, 40, z)
            * ease(28.9, 29.16, x) * ease(34.6, 32.85, x))
    slope = .089 * (roll(29.09) - roll(31.68)) * ease(34.7, 32.1, x)
    h += flat * (slope - h)
    h += (.17 * np.exp(-((x - 31.34) / 1.16)**2 - ((a - 18.81) / .72)**2)
          * ease(30.63, 31.34, x) * ease(35, 33, x) * ease(38, 40, z))

    rail = 15.55 + .308 * (x - 31)
    edge = rail + 4.25 + .43 * ease(32, 37, x)
    fade = (ease(22.8, 30.15, x) * ease(46.5, 29.5, x) * ease(33.72, 35.6, z)
            * ease(45.70, 44.6, x))
    lock = (1 - ease(16.65, 18, a) * ease(30.5, 29.1, x)) * (1 - flat)
    dy = .745 * ease(3, 14.35, a) * ease(edge, rail - .52, a) * fade * lock
    dz = ((.25 + .081 * ease(6, 13, a)) * ease(22.5, 30.4, x) * ease(43, 32, x)
          * ease(34, 39, z) * ease(rail + 2.95, rail - 1.35, a) * lock)
    dz -= dy * .33 * ease(rail - .6, rail + 1.9, a)
    dz += (.14 * np.exp(-((x - 28.68) / 1.66)**2) * ease(23, 25, x) * ease(36, 39, z)
           * ease(15.4, 16.9, a) * ease(18.06, 17.47, a))
    return p + np.column_stack((.3 * h, np.sign(y) * (.55 * h + dy), .81 * h + dz))


def finish(mask):
    import bootskin
    import rearglass

    seal = bpy.data.objects['rear surround']
    me = seal.data

    def ring():
        return arr(me, 'vertices', 'co', len(me.vertices), k=3).reshape(1440, 16, 3)

    original = ring()
    bands = rearglass.bead_bands(seal)
    mi = arr(me, 'polygons', 'material_index', len(bands), np.int32)
    station = arr(me, 'polygons', 'vertices', len(bands), np.int32, 3).min(1) // 16
    upper = (station < 423) | (station >= 1017)
    change = upper & (bands <= 7) & (mi == rearglass.slot(seal, rearglass.CFG['body_mat']))
    mi[change] = rearglass.slot(seal, rearglass.CFG['seal_mat'])
    me.polygons.foreach_set('material_index', mi)
    me.update()
    result = {name: edit(bpy.data.objects[name], mask, upper_opening, preserve_encoding=True)
              for name in ('body', 'tub', 'rear surround', 'dlo_chrome')}
    if not np.array_equal(original[423:1018], ring()[423:1018]):
        raise ValueError('Lower rear window moved')
    result['rubber_faces'] = int(change.sum())
    result['quarters'] = bootskin.finish_quarters(mask)
    return result


def outer_pillar(p, part):
    x, y, z = p.T
    a = np.abs(y)

    def roll(v, width):
        t = np.clip(v / width, 0, 1)
        return np.maximum(v - width, 0) + width * t**3 * (1 - .5 * t)

    # Sloping section datum outside the fixed tub and rear seal.
    s = a + .51 * (z - 39) - .075 * (x - 33) - 19.16
    start = .883 + .158 * ease(33.45, 32.1, x) + .30 * ease(35.95, 34.2, z)
    # Carry both outer edges around the turn without pulling in the thin lower return.
    start -= .21 * ease(72.58, 73.18, x + z) * ease(38.65, 39.28, x) * ease(31.60, 33.46, z)
    band = .265 + .14 * ease(39.4, 35.2, z)
    strip = .74 * (roll(s - start, .085) - roll(s - start - band / .74, .085))
    foot = ease(30.04, 33.8, z) * ease(45.7, 42.5, x)
    # One affine landing across the interleaved upper body and trim faces.
    joint = .18 * roll(s - .936 - .105 * ease(30.8, 31.54, x), .04) * ease(27.62, 28.32, x)
    top = ease(30.79, 32.54, x)
    inset = foot * ((1 - top) * joint + top * strip)
    crown = roll(a + .48 * (z - 41) - 19.49 - .055 * ease(29.15, 29.78, x), .055)
    seat = .68 * crown * ease(23.1, 24.45, x) * ease(30.6, 28.0, x) * ease(39.05, 40.1, z)
    return p - np.column_stack((0 * x, np.sign(y) * (inset + seat), 0 * z))


def lower_pillar(p, part):
    x, y, z = p.T
    s = np.abs(y) + .51 * (z - 35)
    # Carry the thin inner skin slightly farther than the outer face. The
    # outermost band translates as one piece with the silver and its backing.
    t = np.clip((22.68 - s) / .36, 0, 1)
    bias = np.maximum(22.32 - s, 0) + .36 * t**3 * (1 - .5 * t)
    # Finish the roll earlier on the painted face than on either return.
    outer = ease(22.2, 22.65, s)
    end = 41.65 + 1.65 * ease(22.03, 20.84, s) + 2 * outer
    weight = ease(31.5, 36.6, x) * ease(end, 38.25 + 1.8 * outer, x + 1.30 * (z - 34))
    weight *= ease(31, 33.72, z) * ease(38.15 + .55 * bias, 34.15, z)
    weight *= ease(19.30, 20.50, s) * ease(25.16, 23.52, s) * ease(45, 42, x)
    q = p.copy()
    q[:, 1] -= np.sign(y) * .24 * weight * (1 + .14 * bias)
    return q


def knee(d, radius):
    t = np.clip(d / radius, 0, 1)
    return radius * t**3 * (1 - .5 * t) + np.maximum(0, d - radius)


def ramp(a, b, value, radius):
    length = abs(b - a)
    s = (value - a) * np.sign(b - a)
    return (knee(s, radius) - knee(s - length + radius, radius)) / (length - radius)


def upper_frame(p, part):
    """One oblique section through the roof, turn, upper seal and lining."""
    x, y, z = p.T
    station = x + .59 * (np.abs(y) - 19.5) + .09 * (z - 41.05)
    w = ramp(10, 22.5, x, 1.5) * ramp(30.2, 24.45, station, .65)
    w *= ramp(34.5, 40.2, z, 1.1) * ease(11, 17.75, np.abs(y))
    q = p.copy()
    q[:, 1] -= np.sign(y) * .398 * w
    return q


def roof_turn(p, part):
    """Roll the header, roof skin and seal together, fading out above the lower chrome."""
    x, y, z = p.T
    u = np.abs(y)
    v = 18.3 - u + .1 * (x - 27.5)
    w = ramp(25, 27.15, x, 1) * ramp(30.1, 27.55, x + .78 * (u - 18.55), .6)
    w *= ramp(38.2, 41.55, z, .9) * ramp(-3.7, -1, v, .6) * ramp(5, 1.34, v, .95)
    line = v - .2 + knee(-.6 - v, .8) - knee(v - .84, 1)
    seal = ramp(28.3, 30.85, x, .75) * ramp(35, 31.5, x, .9) * ramp(18.05, 16.2, u, .5)
    q = p.copy()
    q[:, 2] += ramp(12, 15, u, .8) * .077 * line * w
    q[:, 2] -= .034 * seal * ramp(12, 15, u, 1) * ramp(38.5, 41.7, z, 1)
    if part in ('header_return_L', 'header_return_R'):
        # Independent float32 rounding makes collinear cap points non-collinear
        # and Blender then cuts different diagonals through the flat 16-gon.
        cap = np.flatnonzero(x == 27.5)
        if cap.size:
            for row in cap.reshape(2, 8):
                a, b = q[row[[0, -1]], 1:]
                unit = np.spacing(np.abs(a).astype(np.float32)).astype(float)
                step = np.rint((b - a) / (7 * unit)) * unit
                q[row, 1:] = a + np.arange(8)[:, None] * step
    return q


def header_roll(p, part):
    x, y, z = p.T
    w = ramp(29.65, 28, x, .42) * ramp(26.8, 27.95, x, .24)
    w *= ramp(15.75, 17.45, np.abs(y), .55) * ramp(20.6, 19.1, np.abs(y), .4) * ramp(40, 41.85, z, .5)
    q = p.copy()
    q[:, 2] -= .029 * w
    return q


def update_paint(o, mask, active):
    import paint2

    m = o.data
    old = arr(m.uv_layers[paint2.CFG['uv']], 'data', 'uv', len(m.loops), np.float32, 2)
    paint2.paint_uvs([o], True, len(mask), paint2.CFG['studio3']['uv_grid'], mask)
    layer = m.uv_layers[paint2.CFG['uv']]
    uv = arr(layer, 'data', 'uv', len(m.loops), np.float32, 2)
    uv[~active] = old[~active]
    layer.data.foreach_set('uv', uv.ravel())
    m.update()


def seat_header(o, mask):
    m = o.data
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    rows = np.arange(len(p) - 176, len(p)).reshape(11, 16)
    if not np.all(p[rows, 0] == np.arange(25, 27.51, .25)[:, None]):
        raise ValueError('Unexpected terminal header section')
    # Only the upper run pierced the roof. Keep the underside on the chrome.
    # A binary-exact drop preserves the straight rows on both end caps.
    q = p.copy()
    q[rows[:, 8:], 2] -= 29 / 512
    f = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    check_surface(p, q, f)
    m.vertices.foreach_set('co', q.astype(np.float32).ravel())
    m.update()
    if not np.array_equal(f, arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)):
        raise ValueError('Header cap triangulation changed')
    update_paint(o, mask, arr(m, 'loops', 'vertex_index', len(m.loops), np.int32) >= rows[0, 0])
    return dict(moved=rows[:, 8:].size, drop_mm=29 / 512)


def pillar_surface(body, p, normals, faces, refine=False):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from quarternormals import Spline

    # Height above an inclined plane, with the second parameter following the rail.
    x, y, z = p.T
    side = np.sign(y)
    h = .8 * np.abs(y) + .6 * z
    v = .6 * np.abs(y) - .8 * z - .69 * (x - 34) + 20
    region = ((x > 23) & (x < 44) & (np.abs(y) > 14) & (np.abs(y) < 25) &
              (z > 32) & (z < 44) & (np.abs(v) < 6))
    up = .8 * side * normals[:, 1] + .6 * normals[:, 2]

    def visible(i):
        axis = Vector((0, side[i] * .8, .6))
        ok, point, _, _ = body.ray_cast(Vector(p[i]) + 6 * axis, -axis, distance=6.1)
        return ok and abs(point.dot(axis) - h[i]) < .0002

    ids = np.array([i for i in np.flatnonzero(region & (up > .45)) if visible(i)])
    fixed = np.zeros(len(p), bool)
    local = faces[region[faces].any(1)]
    skin = BVHTree.FromPolygons(p.tolist(), local.tolist(), all_triangles=True)
    dist = np.full(len(p), 10.)
    dg = bpy.context.evaluated_depsgraph_get()
    for name in ('rear surround', 'dlo_chrome', 'quarter_panel', 'tub',
                 'header_return_L', 'header_return_R', 'boot_skin'):
        other = BVHTree.FromObject(bpy.data.objects[name], dg)
        hits = skin.overlap(other)
        if hits:
            fixed[local[[i for i, _ in hits]]] = True
        for i in ids:
            d = other.find_nearest(p[i], 1.4)[3]
            if d is not None:
                dist[i] = min(d, dist[i])
        if name == 'rear surround':
            seal = dist[ids].copy()

    # Reject return walls from the fit. Both sides use the same physical surface.
    good = ids[(y[ids] > 0) & (dist[ids] > .085) & (up[ids] > .75)]
    spacing = (3.15, 2.1) if refine else (2.4, 1.65)
    bend = (.23, .18) if refine else (.16, .12)
    spline = Spline([23, 44, -6, 6], *spacing)
    for _ in range(3):
        spline.fit(x[good], v[good], h[good], *bend)
        good = good[np.abs(spline.ev(x[good], v[good]) - h[good]) < .21]
    a, b = x[ids], v[ids]
    if refine:
        w = ease(28, 30.5, a) * ease(42.6, 41.35, z[ids])
        w *= ease(.11, .65, dist[ids]) * ease(.52, .90, seal)
    else:
        w = ease(25.5, 29, a) * ease(43.65, 42, z[ids])
        w *= ease(.16, .86, dist[ids]) * ease(.52, 1.02, seal)
    w *= ease(42.7, 39.4, a) * ease(33, 35, z[ids])
    w *= ease(.54, .84, up[ids]) * ease(5.85, 4.7, np.abs(b))
    w[fixed[ids]] = 0
    dh = w * .14 * np.tanh((spline.ev(a, b) - h[ids]) / .14)
    direction = np.column_stack((np.zeros(len(ids)), .8 * side[ids], np.full(len(ids), .6)))
    q = fair_patch(p, local, ids, w, dh, direction, 4.5, 4.3)
    dx = (spline.ev(a + .001, b) - spline.ev(a - .001, b)) / .002
    dv = (spline.ev(a, b + .001) - spline.ev(a, b - .001)) / .002
    target = np.c_[.69 * dv - dx, side[ids] * (.8 - .6 * dv), .6 + .8 * dv]
    target /= np.linalg.norm(target, axis=1)[:, None]
    return q, ids, w, target


def fair_patch(p, faces, ids, w, dh, direction, limit, settle):
    # A shallow triangle can amplify a small displacement at its apex.
    # Limit the change of slope on the actual triangles, not a sampling grid.
    from lidfinish import area_vectors
    free = np.zeros(len(p), bool)
    free[ids] = w > 0
    patch = faces[free[faces].any(1)]
    old = area_vectors(p, patch)
    q = p.copy()
    for _ in range(42):
        q[ids] = p[ids] + dh[:, None] * direction
        new = area_vectors(q, patch)
        angle = np.arctan2(np.linalg.norm(np.cross(old, new), axis=1), (old * new).sum(axis=1))
        if angle.max() < np.radians(limit):
            return q
        scale = np.ones(len(p))
        np.minimum.at(scale, patch, (np.radians(settle) / np.maximum(angle, 1e-9))[:, None])
        dh *= scale[ids]
    raise ValueError('Cannot fair the skin without a local crease')


def roof_surface(body, p, normals, faces):
    from mathutils.bvhtree import BVHTree
    from quarternormals import Spline

    def height(a, b):
        ok, point, normal, _ = body.ray_cast((a, b, 50), (0, 0, -1), distance=9)
        return point.z if ok and normal.z > .72 else 0

    x, y, z = p.T
    u = np.abs(y)
    region = (x > 19) & (x < 30.75) & (u > 7) & (u < 17.3) & (z > 42) & (normals[:, 2] > .72)
    ids = np.array([i for i in np.flatnonzero(region) if abs(z[i] - height(x[i], y[i])) < .0002])
    # A regular grid prevents the dense roof-rail returns from dominating the sparse crown.
    a, b = np.mgrid[18:30.6:.24, 6:17.41:.24].reshape(2, -1)
    samples = np.array([height(s, t) for s, t in zip(a, b)])
    keep = samples > 42
    fit = Spline([18, 31, 6, 17.5], 3.15, 2.6)
    fit.fit(a[keep], b[keep], samples[keep], .12, .24)
    a, b = x[ids], u[ids]
    seal = BVHTree.FromObject(bpy.data.objects['rear surround'], bpy.context.evaluated_depsgraph_get())
    d = np.array([seal.find_nearest(p[i])[3] for i in ids])
    w = ease(19, 24, a) * ease(30.75, 28.6, a) * ease(7, 11, b) * ease(17.3, 15.4, b)
    w *= ease(.42, 1.35, d) * ease(42.6, 43.04, z[ids])
    dh = w * .105 * np.tanh((fit.ev(a, b) - z[ids]) / .105)
    q = fair_patch(p, faces, ids, w, dh, (0, 0, 1), 4.35, 4.1)
    dx = (fit.ev(a + .001, b) - fit.ev(a - .001, b)) / .002
    dy = (fit.ev(a, b + .001) - fit.ev(a, b - .001)) / .002
    target = np.c_[-dx, -np.sign(y[ids]) * dy, np.ones(len(a))]
    target /= np.linalg.norm(target, axis=1)[:, None]
    return q, ids, w, target


def lining_section(inner, flared=False):
    """Clockwise half-arches mirrored about the centreline, in transverse (y, z) mm."""
    def side(z):
        y = 19.22 - .45 * (z - 33) if inner else 19.56 - .51 * (z - 33)
        return np.array([y, z])

    def turn(a, b, c):
        t = np.linspace(0, 1, 17)[:, None]
        return a * (1 - t)**2 + 2 * b * t * (1 - t) + c * t**2

    y = np.linspace(0, 14.4, 25)
    if inner:
        z = 40.795 - .175 * (y / 10)**2 - .115 * (y / 10)**4 - .015 * (y / 10)**6
        z += .075 * ease(7.5, 12, y) * ease(14.7, 12.3, y)
    else:
        z = 41.18 - .76 * (y / 15.8)**2
    roof = np.column_stack((y, z))
    corner = turn(roof[-1], side(39.28 if inner else 40.42), side(38.4 if inner else 39.15))
    foot = turn(side(33.45), side(32.32), np.array([18.42, 32.32]))
    if inner and flared:
        roof[:, 1] += .045 * ease(7, 12, y)
        t = np.linspace(0, 1, len(corner))
        corner[:, 1] += .045 * (1 - t**2) + .10 * np.sin(np.pi * t)**2
    half = np.concatenate([roof, corner[1:], foot])
    if inner and flared:
        half[:, 0] += .035 * ease(14.4, 16.55, half[:, 0]) * ease(32.32, 33.45, half[:, 1])
    return np.r_[half, half[:0:-1] * [-1, 1]]


def cabin_walls():
    from mathutils.bvhtree import BVHTree

    vertices, triangles = [], []
    offset = 0
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
        mat = np.array(obj.matrix_world)
        p = np.einsum('ij,kj->ik', p, mat[:3, :3]) + mat[:3, 3]
        n = len(mesh.loop_triangles)
        f = arr(mesh, 'loop_triangles', 'vertices', n, np.int32, 3)
        if obj.name == 'tub':
            f = f[arr(mesh, 'loop_triangles', 'material_index', n, np.int32) != 3]
        keep = (p[f, 0].max(1) > -40) & (p[f, 0].min(1) < 29) & (p[f, 2].max(1) > 32)
        if not keep.any():
            continue
        ids, local = np.unique(f[keep], return_inverse=True)
        vertices.append(p[ids])
        triangles.append(offset + local.reshape(-1, 3))
        offset += len(ids)
    return BVHTree.FromPolygons(np.vstack(vertices).tolist(), np.vstack(triangles).tolist(), all_triangles=True)


def envelope_cutter(sections, walls, t_A=.25):
    """Loft the registered clear contour, keeping the existing shelf and aft lining."""
    from scipy.interpolate import PchipInterpolator
    from scipy.ndimage import gaussian_filter, maximum_filter

    front, inner = sections[1][1], sections[2][1]
    # Half-width and row in the 626 by 480 rear camera, including the half-pixel reveal.
    u = np.linspace(0, 118, 120)
    arc = np.linspace(.025, np.arctan(1 / .8), 30)
    contour = np.vstack([np.c_[u, 66 + 1.5 * (u / 118)**2],
                         np.c_[117.8 + 8 * np.sin(arc), 75.5 - 8 * np.cos(arc)],
                         [[129.5, 75], [133.5, 80], [138.5, 90], [142.5, 100],
                          [147, 110], [149.5, 120], [149.5, 121]]])
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(contour, axis=0), axis=1))]
    u, v = [np.interp(np.linspace(0, length[-1], 41), length, axis) for axis in contour.T]
    f, k = 626 * 147.4 / 36, 12.65 / 310
    slope = (239.5 - v) / f
    dz = (slope - k) / (1 + slope * k)
    dy = u * (1 - k * dz) / (f * np.sqrt(1 + k * k))
    xs = np.r_[-39., np.arange(-16., 28.5, .5)]
    cone = np.array([0, 32.45]) + (310 - xs[:, None, None]) * np.c_[dy, dz]
    tangent = np.gradient(cone, axis=1)
    normal = np.stack([-tangent[:, :, 1], tangent[:, :, 0]], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    normal[:, 0] = [0, 1]
    pull = np.zeros(cone.shape[:2])
    for i, x in enumerate(xs):
        for j, point in enumerate(cone[i]):
            for side in (-1, 1):
                for _ in range(24):
                    y, z = point - pull[i, j] * normal[i, j]
                    distance = walls.find_nearest((x, side * y, z))[3]
                    if distance >= t_A + .025 or not t_A:
                        break
                    pull[i, j] += max(.01, t_A + .025 - distance)
    spread = gaussian_filter(maximum_filter(pull, 3), 1, radius=2)
    cone -= np.maximum(pull, spread)[:, :, None] * normal
    cone[:, :, 1] = np.minimum.accumulate(cone[:, :, 1], axis=1)

    # The open windscreen's top return is also the side silhouette.
    cap = PchipInterpolator([0, 5.5, 8, 10, 11.5, 13, 14.5, 16.5],
                            [41.17, 41.15, 41.03, 40.86, 40.69, 40.48, 40.23, 39.71])
    result = []
    for x, target in zip(xs, cone):
        y, z = target.T
        limit = cap(np.minimum(y, 16.5)) + cap(16.5, 1) * np.maximum(y - 16.5, 0)
        z -= ease(-14, -16, x) * np.maximum(z - limit, 0)
        a = inner + np.clip((-14 - x) / 2, 0, 1) * (front - inner)
        # Both half-arches run monotonically in y-z. Moving along (1,1)
        # takes their outer envelope without changing the bottom return.
        h = target[:, 0] - target[:, 1]
        old = a[:42, 0] - a[:42, 1]
        if np.any(np.diff(h) <= 0):
            raise ValueError(f'Folded sightline at {x}')
        h = np.minimum(h, old[-1] - .01)
        h += ease(16, 28, x) * (old[:41] - h)
        h[0] = min(h[0], old[0])
        z = np.maximum(np.interp(h, old, a[:42, 1]),
                       np.interp(h, target[:, 0] - target[:, 1], target[:, 1], right=33.45))
        half = a[:len(a) // 2 + 1].copy()
        half[:41] = np.c_[h + z, z]
        half[0, 0] = 0
        result.append((x, np.r_[half, half[:0:-1] * [-1, 1]]))
    return result + sections[3:]


def open_sightline(flared=False, walls=None):
    import bmesh

    tub = bpy.data.objects['tub']
    old = tub.data
    inner, rear = lining_section(True, flared), lining_section(False)
    front = rear + .64 * (inner - rear)
    if flared:
        y = np.abs(front[:, 0])
        front[:, 1] -= .032 * ease(7, 12, y) * ease(15.4, 13, y)
        spread = np.interp(front[:, 1], [32.32, 33.45, 38.4], [0, .065, .255])
        front[:, 0] += np.sign(front[:, 0]) * ease(14.5, 16.9, y) * spread
    sections = [(-39, front), (-16, front), (-14, inner), (30, inner), (32, rear), (55, rear)]
    if walls is not None:
        sections = envelope_cutter(sections, walls)
    verts = [(x, y, z) for x, section in sections for y, z in section]
    n = len(inner)
    faces = [tuple(range(n)), tuple(reversed(range(len(verts) - n, len(verts))))]
    for start in range(0, len(verts) - n, n):
        for k in range(n):
            i, j = start + k, start + (k + 1) % n
            faces.append((i, i + n, j + n, j))

    if flared:
        lining = bpy.data.materials['Window lining']
    else:
        lining = bpy.data.materials.new('Window lining')
        lining.diffuse_color = (.031, .036, .041, 1)
    slot = len(old.materials)
    old.materials.append(lining)
    mesh = bpy.data.meshes.new('Sightline')
    mesh.from_pydata(verts, [], faces)
    for material in old.materials:
        mesh.materials.append(material)
    for face in mesh.polygons:
        face.material_index = slot
    mesh.update()
    cutter = bpy.data.objects.new('Sightline', mesh)
    bpy.context.scene.collection.objects.link(cutter)
    mod = tub.modifiers.new('Cabin opening', 'BOOLEAN')
    try:
        mod.object = cutter
        mod.operation = 'DIFFERENCE'
        mod.solver = 'FLOAT'
        mod.double_threshold = 1e-6
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        result = bpy.data.meshes.new_from_object(tub.evaluated_get(dg))
    finally:
        tub.modifiers.remove(mod)
        bpy.data.objects.remove(cutter, do_unlink=True)
        bpy.data.meshes.remove(mesh)

    # The long cut faces have near-collinear rim samples. Default triangulation
    # can cross the header; fan each wall from its own centre instead.
    bm = bmesh.new()
    try:
        bm.from_mesh(result)
        walls = [f for f in bm.faces if f.material_index == slot and len(f.verts) > 4]
        bmesh.ops.poke(bm, faces=walls, center_mode='BOUNDS')
        bm.to_mesh(result)
    finally:
        bm.free()
    result.update()

    def euler(m):
        return len(m.vertices) - len(m.edges) + len(m.polygons)

    if euler(old) - euler(result) != 2:
        raise ValueError('Expected one passage between the window openings')
    count = len(result.polygons)
    x, y, z = arr(result, 'polygons', 'center', count, k=3).T
    ny = arr(result, 'polygons', 'normal', count, k=3)[:, 1]
    mi = arr(result, 'polygons', 'material_index', count, np.int32)
    # Keep the side recess beside the windscreen pillar on its original finish.
    back = (x > 28) & (x < 51) & (z > 31.4) & (abs(y) < 21 - .45 * (z - 33))
    screen = (x < -25.9 + 1.48 * (z - 32)) & (x > -36) & (z > 29.8)
    screen &= (abs(y) < 22 - .47 * (z - 31)) & ((abs(ny) < .68) | ((z > 39.6) & (x < -14.65)))
    mi[(mi == result.materials.find('Recess')) & (back | screen)] = slot
    result.polygons.foreach_set('material_index', mi)
    result.update()
    name = old.name
    tub.data = result
    if not old.users:
        bpy.data.meshes.remove(old)
    result.name = name
    return dict(vertices=len(result.vertices), faces=count, lined=int((mi == slot).sum()))


def quarter_returns(mesh):
    from lidfinish import area_vectors

    # Step 201: the inboard graphite vertex of each 11-point trim section.
    # Minimum insets covering the daylight slit in both registered rear views.
    inset = np.array([.0055, .0176, .0310, .0439, .0497, .0416, .0340, .0252, .0184])
    left = 5027 + 11 * np.arange(len(inset))
    right = 15796 + 11 * np.arange(len(inset))
    p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
    if not np.array_equal(p[left], p[right] * [1, -1, 1]):
        raise ValueError('Asymmetric quarter-window returns')
    faces = arr(mesh, 'loop_triangles', 'vertices', len(mesh.loop_triangles), np.int32, 3)
    active = np.isin(faces, np.r_[left, right]).any(1)
    if any(mesh.materials[mesh.loop_triangles[i].material_index].name != 'Graphite'
           for i in np.flatnonzero(active)):
        raise ValueError('Unexpected bright trim on the inner return')
    q = p.copy()
    q[left, 1] += inset
    q[right, 1] -= inset
    q = q.astype(np.float32)
    f = faces[active]
    if not np.all((area_vectors(p, f) * area_vectors(q, f)).sum(1) > 0):
        raise ValueError('Folded or collapsed quarter-window return')
    mesh.vertices.foreach_set('co', q.ravel())
    mesh.update()
    return dict(moved=2 * len(inset), max_mm=float(np.abs(q - p).max()))


def recut_sightline(uncut, envelope=False):
    # A second Boolean through the old cut would leave the original corner fans.
    tub = bpy.data.objects['tub']
    old = tub.data
    walls = cabin_walls() if envelope else None
    with bpy.data.libraries.load(str(uncut), link=False) as (_, data):
        data.objects = ['tub']
    source = data.objects[0]
    for i in range(len(source.data.materials)):
        source.data.materials[i] = old.materials[i]
    tub.data = source.data
    bpy.data.objects.remove(source, do_unlink=True)
    name = old.name
    bpy.data.meshes.remove(old)
    tub.data.name = name
    bpy.context.view_layer.update()
    result = open_sightline(flared=True, walls=walls)
    if envelope:
        result['backing'] = edit(tub, studio_mask(), lower_pillar, preserve_encoding=True)
    return result


def check_surface(p, q, faces):
    from lidfinish import area_vectors
    moved = np.any(p != q, axis=1)
    changed = faces[moved[faces].any(axis=1)]
    if not np.all((area_vectors(p, changed) * area_vectors(q, changed)).sum(axis=1) > 0):
        raise ValueError('Folded or collapsed surface triangle')
    return moved


def shoulder_samples(body, seal, trim):
    from mathutils import Vector

    # Measure the skin uniformly, not according to the much denser seal mesh.
    axis = Vector((0, .8, .6))
    x, v = np.mgrid[27:48:.08, -6:6:.08]
    samples = []
    for a, b in zip(x.ravel(), v.ravel()):
        if a >= 46 or abs(b) >= 3.6:
            continue
        u = b + .69 * (a - 34) - 20
        start = Vector((a, .8 * 48 + .6 * u, .6 * 48 - .8 * u))
        hit, point, normal, _ = body.ray_cast(start, -axis, distance=15)
        if (hit and point.z > 32.1 and normal.dot(axis) > .60 and
                seal.find_nearest(point)[3] > .28 and trim.find_nearest(point)[3] > .21):
            samples.append((a, b, point.dot(axis)))
    return np.array(samples)


def shoulder_slopes(samples, centres):
    # A local quadratic keeps the crosswise crown while following the longer
    # run down the pillar. Only its derivatives enter the position solve.
    scale = np.array([1.55, .78])
    tree = cKDTree(samples[:, :2] / scale)
    slopes = np.empty_like(centres)
    count = min(len(samples), int(28 * scale.prod() / .08**2))
    for chunk in np.array_split(np.arange(len(centres)), 1 + len(centres) // 256):
        points = centres[chunk]
        distance, ids = tree.query(points / scale, k=count, distance_upper_bound=3)
        near = samples[np.minimum(ids, len(samples) - 1)]
        x, v = ((near[:, :, :2] - points[:, None]) / scale).transpose(2, 0, 1)
        basis = np.stack((np.ones_like(x), x, v, x*x, x*v, v*v), axis=2)
        weighted = basis.transpose(0, 2, 1) * np.exp(-.5 * distance**2)[:, None]
        lhs = np.einsum('ijk,ikl->ijl', weighted, basis)
        rhs = np.einsum('ijk,ikl->ijl', weighted, near[:, :, 2:])
        coeff = np.linalg.solve(lhs + 1.e-10 * np.eye(6), rhs)
        slopes[chunk] = coeff[:, 1:3, 0] / scale
    slopes[:, 0] -= .69 * slopes[:, 1]
    return slopes


def shoulder_weights(body, p, faces, h, v):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    x, y, z = p.T
    side = np.sign(y)
    normals = arr(body.data, 'vertices', 'normal', len(p), k=3)
    up = .8 * side * normals[:, 1] + .6 * normals[:, 2]
    region = ((x > 29) & (x < 47.5) & (np.abs(y) > 15) & (np.abs(y) < 26) &
              (z > 31) & (z < 42) & (np.abs(v) < 4) & (up > .48))
    visible = np.zeros(len(p), bool)
    for i in np.flatnonzero(region):
        axis = Vector((0, .8 * side[i], .6))
        hit, point, _, _ = body.ray_cast(Vector(p[i]) + axis * 6, -axis, distance=6.1)
        visible[i] = hit and abs(point.dot(axis) - h[i]) < .00025
    local = faces[region[faces].any(1)]
    skin = BVHTree.FromPolygons(p.tolist(), local.tolist(), all_triangles=True)
    fixed = np.zeros(len(p), bool)
    distance = np.full(len(p), 2.)
    dg = bpy.context.evaluated_depsgraph_get()
    trees = {name: BVHTree.FromObject(bpy.data.objects[name], dg)
             for name in ('rear surround', 'dlo_chrome', 'boot_skin', 'quarter_panel', 'tub')}
    for name, tree in trees.items():
        hits = skin.overlap(tree)
        if hits:
            fixed[local[[i for i, _ in hits]]] = True
        for i in np.flatnonzero(visible):
            d = tree.find_nearest(p[i], 2.)[3]
            if d is not None:
                distance[i] = min(distance[i], d)
        if name == 'rear surround':
            seal = distance.copy()
            fixed[local[(seal[local] < .16).any(1)]] = True
    w = ease(38, 42, x) * ease(46.6, 43, x) * ease(32, 34.4, z) * ease(41.6, 39.4, z)
    w *= ease(.18, .85, distance) * ease(.35, .87, seal) * ease(3.5, 2.22, np.abs(v)) * ease(.56, .85, up)
    w[fixed | ~visible | (w < .01)] = 0
    return w, shoulder_samples(body, trees['rear surround'], trees['dlo_chrome'])


def shoulder_roll(body, p, faces):
    x, y, z = p.T
    side = np.sign(y)
    u = .6 * np.abs(y) - .8 * z
    h = .8 * np.abs(y) + .6 * z
    v = u - .69 * (x - 34) + 20
    w, samples = shoulder_weights(body, p, faces, h, v)
    tri = faces[(w[faces] > 0).any(1)]
    a, b, c = np.c_[x, u, h][tri].transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    area = np.linalg.norm(cross, axis=1)
    # Folding both sides into the same section reverses the left winding.
    w[tri[(cross[:, 2] * side[tri[:, 0]] < .54 * area) | (area < 1.e-8)]] = 0
    active = w > 0
    keep = active[tri].any(1)
    tri, cross, area = tri[keep], cross[keep], area[keep]
    a, b, c = a[keep], b[keep], c[keep]
    old = -cross[:, :2] / cross[:, 2, None]
    target = shoulder_slopes(samples, np.c_[x, v][tri].mean(1))

    # Mirror mates share a single unknown height. The two sparse operators
    # differentiate the triangles themselves, including faces along the fade.
    key = np.round(np.c_[x, np.abs(y), z][active], 4)
    _, group = np.unique(key, axis=0, return_inverse=True)
    group = group.ravel()
    col = np.full(len(p), -1)
    col[active] = group
    basis = np.stack((b - c, c - a, a - b), axis=1) / cross[:, 2, None, None]
    i, j = np.where(active[tri])
    shape = (len(tri), group.max() + 1)
    gradients = [coo_matrix((g[i, j], (i, col[tri[i, j]])), shape=shape).tocsr()
                 for g in (basis[:, :, 1], -basis[:, :, 0])]
    resistance = np.zeros(shape[1])
    np.maximum.at(resistance, group, 1 / w[active])
    strength = w[tri].mean(1)
    wt = np.clip(area / np.median(area), .08, 4)
    rhs = sum(g.T @ (wt * strength * (target - old)[:, k]) for k, g in enumerate(gradients))
    lhs = diags((.20 * resistance)**2) + sum(g.T @ diags(wt) @ g for g in gradients)

    def directions(slopes):
        n = np.c_[-slopes, np.ones(len(slopes))]
        return n / np.linalg.norm(n, axis=1)[:, None]

    original = directions(old)
    penalty = np.zeros(len(tri))
    for _ in range(32):
        matrix = lhs + sum(g.T @ diags(penalty) @ g for g in gradients)
        change = spsolve(matrix.tocsc(), rhs)
        now = old + np.column_stack([g @ change for g in gradients])
        tilt = np.degrees(np.arccos(np.clip((original * directions(now)).sum(1), -1, 1)))
        if tilt.max() < 7.75 and np.percentile(tilt, 99) < 4.9:
            break
        high = tilt > 4.76
        penalty[high] = (penalty[high] + .06 * wt[high]) * (tilt[high] / 4.56)**2
    else:
        raise ValueError('Shoulder slope limit not reached')
    q = p.copy()
    q[active, 1] += .8 * side[active] * change[group]
    q[active, 2] += .6 * change[group]
    return q.astype(np.float32).astype(float), w


def shoulder_directions(q, faces, ids):
    # Integrate the rebuilt metal over the same physical radius everywhere.
    # Three samples per triangle avoid bias towards the dense seal-side rows.
    points = q[ids]
    region = ((q > points.min(0) - 2.5) & (q < points.max(0) + 2.5)).all(1)
    tri = faces[region[faces].any(1)]
    a, b, c = q[tri].transpose(1, 0, 2)
    vector = np.cross(b - a, c - a)
    area = np.linalg.norm(vector, axis=1)
    ref = np.zeros_like(q)
    for j in range(3):
        np.add.at(ref, tri[:, j], vector)
    axis = ref[ids] / np.linalg.norm(ref[ids], axis=1)[:, None]
    normal = vector / np.maximum(area, 1.e-14)[:, None]
    samples = (q[tri] + q[tri].mean(1)[:, None, :]) * .5
    tree = cKDTree(samples.reshape(-1, 3))
    result = np.empty_like(points)
    for chunk in np.array_split(np.arange(len(ids)), 1 + len(ids) // 192):
        pairs = cKDTree(points[chunk]).sparse_distance_matrix(tree, 1.5, output_type='coo_matrix')
        i, j = pairs.row, pairs.col // 3
        same = (normal[j] * axis[chunk][i]).sum(1) >= np.cos(np.pi / 6)
        wt = np.exp(-.5 * (pairs.data / .5)**2) * same
        for k in range(3):
            result[chunk, k] = np.bincount(i, wt * vector[j, k], minlength=len(chunk))
    return result / np.linalg.norm(result, axis=1)[:, None]


def rear_roll(obj, p, fit, limits=None):
    name = obj.name
    prefix = name + '_' if limits is None else ''
    ids, before, after, weight = (fit[prefix + key] for key in ('ids', 'before', 'after', 'weight'))
    count, lower, upper, limit = REAR_ROLL[name] if limits is None else limits
    if (ids.shape != (count,) or ids.dtype.kind not in 'iu' or ids[0] < 0 or ids[-1] >= len(p)
            or not np.all(ids[1:] > ids[:-1])
            or not np.array_equal(p[ids], before) or after.shape != before.shape
            or weight.shape != ids.shape or not np.all((weight > 0) & (weight <= 1))):
        raise ValueError('Unexpected rear roll input: ' + name)
    travel = np.linalg.norm(after.astype(float) - before, axis=1)
    if (not np.all((travel > 0) & (travel <= limit)) or not np.array_equal(before[:, 0], after[:, 0])
            or not np.all((abs(before) >= lower) & (abs(before) <= upper))):
        raise ValueError('Rear roll out of bounds: ' + name)
    # Moving even the outer vertices of these triangles cuts the rear seal.
    seat = [74370, 74467, 74568, 74624, 418156, 418253, 418354, 418410]
    if name == 'body' and np.isin(ids, seat).any():
        raise ValueError('Rear roll crossed the seal seat')
    m = obj.data
    edges = arr(m, 'edges', 'vertices', len(m.edges), np.int32, 2)
    sharp = arr(m, 'edges', 'use_edge_sharp', len(edges), bool)
    if np.isin(edges[sharp], ids).any():
        raise ValueError('Rear roll crossed an intentional edge')
    if limits == ROOF_EDGE:
        chain = fit['chain']
        if (name != 'body' or chain.shape != (2, 46) or chain.dtype.kind not in 'iu'
                or chain.min() < 0 or chain.max() >= len(p) or np.unique(chain).size != chain.size
                or not np.array_equal(chain[:, [0, -1]], [[878888, 848712], [879111, 849527]])):
            raise ValueError('Unexpected roof crease path')
        mirror = np.array([1, -1, 1])
        distance, mate = cKDTree(before).query(before * mirror)
        delta = after.astype(float) - before
        if (distance.max() > .0008 or not np.array_equal(mate[mate], np.arange(count))
                or np.linalg.norm(p[chain[0]] * mirror - p[chain[1]], axis=1).max() > .0008
                or np.linalg.norm(delta * mirror - delta[mate], axis=1).max() > 1.e-6
                or not np.array_equal(weight, weight[mate])):
            raise ValueError('Asymmetric roof strip')
    q, w = p.copy(), np.zeros(len(p))
    q[ids], w[ids] = after, weight
    return q, w


def finish_shoulders(body, mask, fit=None, limits=None):
    m = body.data
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    faces = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    q, w = shoulder_roll(body, p, faces) if fit is None else rear_roll(body, p, fit, limits)
    moved = check_surface(p, q, faces)
    patch = moved.copy()
    patch[faces[moved[faces].any(1)]] = True
    lv = arr(m, 'loops', 'vertex_index', len(m.loops), np.int32)
    cn = arr(m, 'corner_normals', 'vector', len(lv), k=3)
    enc = arr(m.attributes['custom_normal'], 'data', 'value', len(lv), np.int16, 2)
    active = patch[lv]
    starts = arr(m, 'polygons', 'loop_start', len(m.polygons), np.int32)
    sizes = arr(m, 'polygons', 'loop_total', len(m.polygons), np.int32)
    m.vertices.foreach_set('co', q.astype(np.float32).ravel())
    m.update()
    loops = active if fit is None else moved[lv]
    ids, group = np.unique(lv[loops], return_inverse=True)
    if fit is not None:
        bpy.context.view_layer.update()
        if not np.array_equal(faces, arr(m, 'loop_triangles', 'vertices', len(faces), np.int32, 3)):
            raise ValueError('Rear roll changed triangulation')
    if body.name == 'boot_skin':
        from lidfinish import roll_normals
        actual = roll_normals(body, q[ids])[group.ravel()]
    else:
        actual = shoulder_directions(q, faces, ids)[group.ravel()]
    fade = w[lv[loops], None]
    if fit is not None:
        # Preserve the split at the folded returns; measure the finish on the rebuilt metal.
        fade *= ((actual * cn[loops]).sum(1) > .84)[:, None]
    blend = cn[loops] + fade * (actual - cn[loops])
    cn[loops] = blend / np.linalg.norm(blend, axis=1)[:, None]
    if not np.isfinite(cn[active]).all():
        raise ValueError('Undefined shoulder normal')
    write_normals(m, cn, enc, active)
    update_paint(body, mask, np.repeat(np.logical_or.reduceat(active, starts), sizes))
    return dict(moved=int(moved.sum()), max_mm=float(np.linalg.norm(q - p, axis=1).max()))


def trim_equations(size, index):
    columns = np.full((size, 3), -1)
    columns[index] = np.arange(index.size * 3).reshape(-1, 3)
    blocks = []

    def add(ids, coeff, weight, value=0.):
        col = columns[ids].reshape(len(ids), -1)
        i, j = np.where(col >= 0)
        values = np.broadcast_to(coeff, (*ids.shape, 3)).reshape(col.shape)[i, j]
        matrix = coo_matrix((values, (i, col[i, j])), shape=(len(ids), 3 * len(index)))
        blocks.append((matrix.tocsr() * weight, np.broadcast_to(value, len(ids)) * weight))

    return blocks, add


def lower_trim_arc(p, q, faces, left, right):
    # Only the lower run beyond both rear silhouettes is free. Solve the
    # visible profiles together, leaving both backing rails on their seats.
    index = left[55:89, 2:].ravel()
    blocks, add = trim_equations(len(q), index)
    lines = left[53:91, 2:]
    triples = np.stack([lines[:-2], lines[1:-1], lines[2:]], axis=-1).reshape(-1, 3)
    for axis in np.eye(3):
        coeff = np.array([[1.], [-2.], [1.]]) * axis
        add(triples, coeff, 1., -(q[triples] * coeff).sum((1, 2)))
        add(index[:, None], axis, .022)
    pair = left[:, [3, 7]]
    width = q[pair[:, 1]] - q[pair[:, 0]]
    width /= np.linalg.norm(width, axis=1)[:, None]
    add(pair, np.stack([-width, width], axis=1), .9)
    for j in range(1, 10):
        for axis in np.eye(3):
            add(left[:, j:j + 2], np.array([[1.], [-1.]]) * axis, .02 if j < 9 else 1.)
    matrix = vstack([a for a, _ in blocks]).tocsr()
    lhs = matrix.T @ matrix
    rhs = matrix.T @ np.concatenate([b for _, b in blocks])

    # Bound rotations against the input, including the anchor correction.
    tri = faces[np.isin(faces, index).any(1)]
    a, b, c = p[tri].transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    area = np.linalg.norm(cross, axis=1)
    normal = cross / area[:, None]
    basis = np.cross(normal[:, None], np.stack([c - b, a - c, b - a], axis=1)) / area[:, None, None]
    blocks.clear()
    for j in range(3):
        coeff = basis[:, :, j, None] * normal[:, None, :]
        add(tri, coeff, 1., -((q[tri] - p[tri]) * coeff).sum((1, 2)))
    penalty = np.full(len(tri), .014**2)
    for _ in range(24):
        matrix = lhs + sum(m.T @ diags(penalty) @ m for m, _ in blocks)
        target = rhs + sum(m.T @ (penalty * b) for m, b in blocks)
        delta = spsolve(matrix.tocsc(), target).reshape(-1, 3)
        result = q.copy()
        result[index] += delta
        result[right[55:89, 2:].ravel()] += delta * [1, -1, 1]
        a, b, c = result[tri].transpose(1, 0, 2)
        n = np.cross(b - a, c - a)
        tilt = np.degrees(np.arccos(np.clip((n * normal).sum(1) / np.linalg.norm(n, axis=1), -1, 1)))
        if tilt.max() < 7.8 and np.percentile(tilt, 99) < 4.9:
            return result.astype(np.float32)
        high = tilt > 4.65
        penalty[high] *= np.maximum(1.35, (tilt[high] / 4.45)**2)
    raise ValueError('Lower trim rotation limit not reached')


def upper_trim_arc(mesh):
    from lidfinish import area_vectors, unit

    p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
    faces = arr(mesh, 'loop_triangles', 'vertices', len(mesh.loop_triangles), np.int32, 3)
    left = 4257 + np.arange(96)[:, None] * 11 + np.arange(11)
    # Leave both seats and the buried fold (10) in place. These additional
    # spans, not just the two anchor points, set the outline in the rear views.
    fixed = np.r_[left[12:23, 2:5].ravel(), left[12:24, 5], left[12:51, 6], left[48:55, 8]]
    index = np.setdiff1d(left[12:55, 2:10], fixed)
    if mesh.has_custom_normals or not np.array_equal(p[index] * [1, -1, 1], p[index + 10769]):
        raise ValueError('Expected symmetric trim with geometric normals')
    blocks, add = trim_equations(len(p), index)

    # Penalise changes in tangent per unit distance, not uneven station
    # spacing. Give the sideways kink more weight than the roofward bend.
    for j in range(2, 10):
        rail = left[10:57, j]
        triples = np.column_stack([rail[:-2], rail[1:-1], rail[2:]])
        edge = np.diff(p[rail], axis=0)
        inv = .17 / np.linalg.norm(edge, axis=1)
        coeff = np.column_stack([inv[:-1], -inv[:-1] - inv[1:], inv[1:]])
        tangent = unit(unit(edge[:-1]) + unit(edge[1:]))
        lateral = unit(np.cross(tangent, [0., 0., 1.]))
        for axis, weight in ((lateral, 4.), (np.cross(lateral, tangent), 1.)):
            c = coeff[:, :, None] * axis[:, None]
            add(triples, c, weight * (.22 if j == 2 else 1.), -(c * p[triples]).sum((1, 2)))
    for axis in np.eye(3):
        add(index[:, None], axis, .09)
        for j in range(1, 10):
            add(left[:, j:j + 2], np.array([[1.], [-1.]]) * axis, 2. if j == 9 else .19)
    pair = left[:, [3, 7]]
    width = unit(p[pair[:, 1]] - p[pair[:, 0]])
    add(pair, np.stack([-width, width], axis=1), 3.)
    rail = left[:, 6]
    normal = unit(np.cross(np.gradient(p[rail], axis=0), [1., 0., 0.]))
    add(rail[:, None], normal[:, None], 8.)
    matrix = vstack([m for m, _ in blocks]).tocsr()
    rhs = matrix.T @ np.concatenate([v for _, v in blocks])
    lhs = matrix.T @ matrix

    tri = faces[np.isin(faces, index).any(1)]
    a, b, c = p[tri].transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    normal = unit(cross)
    basis = np.cross(normal[:, None], np.stack([c - b, a - c, b - a], axis=1))
    basis /= np.linalg.norm(cross, axis=1)[:, None, None]
    blocks.clear()
    for j in range(3):
        add(tri, basis[:, :, j, None] * normal[:, None, :], 1.)
    penalty = np.full(len(tri), .024**2)
    resist = np.zeros(len(index))
    for _ in range(36):
        matrix = lhs + diags(np.repeat(resist, 3)) + sum(m.T @ diags(penalty) @ m for m, _ in blocks)
        delta = spsolve(matrix.tocsc(), rhs).reshape(-1, 3)
        q = p.copy()
        q[index] += delta
        q[index + 10769] += delta * [1, -1, 1]
        q = q.astype(np.float32).astype(float)
        tilt = np.degrees(np.arccos(np.clip((normal * unit(area_vectors(q, tri))).sum(1), -1, 1)))
        move = np.linalg.norm(delta, axis=1)
        if move.max() < .015 and tilt.max() < 7.8 and np.percentile(tilt, 99) < 4.9:
            break
        high = move > .015 * .94
        resist[high] = (resist[high] + .003) * (move[high] / (.91 * .015))**2
        high = tilt > 4.53
        penalty[high] *= np.maximum(1.35, (tilt[high] / 4.31)**2)
    else:
        raise ValueError('Upper trim movement or rotation limit not reached')

    moved = check_surface(p, q, faces)
    for ids in (left, left + 10769):
        widths = [np.linalg.norm(v[ids[:, 3]] - v[ids[:, 7]], axis=1) for v in (p, q)]
        if moved[ids[:, [0, 1, 10]]].any() or np.abs(widths[1] - widths[0]).max() > .01:
            raise ValueError('Upper trim seat, fold or silver width changed')
    mesh.vertices.foreach_set('co', q.astype(np.float32).ravel())
    mesh.update()
    return dict(moved=int(moved.sum()), max_mm=float(np.linalg.norm(q - p, axis=1).max()))


def fair_leg(mesh, fit):
    from lidfinish import area_vectors, unit

    p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
    faces = arr(mesh, 'loop_triangles', 'vertices', len(mesh.loop_triangles), np.int32, 3)
    if (hashlib.sha256(p.astype('<f4').tobytes()).hexdigest() != '6fe3ce65e7eecdf9561899eb4f0a5f3c32e508dd6beeb5d3d3627510e36d803a'
            or hashlib.sha256(faces.astype('<i4').tobytes()).hexdigest() != '6a9a0d9c5b1d26c2c65bb315371368b9a6c84d234195b6936f263d0425c6174b'):
        raise ValueError('Unexpected Step 229 window frame')
    # The same section continues for sixteen stations above the old rear leg.
    # Keep the backing (0, 1), buried fold (10), contact and outline points.
    right = 15026 + np.arange(-16, 92)[:, None] * 11 + np.arange(11)
    fixed = np.r_[right[:4, 9], right[18, 2], right[20:23, 9],
                  right[35, 4], right[36:38, 5], right[54, 6]]
    ids = np.setdiff1d(right[:, 2:10], fixed)
    mate = ids - 10769
    mirror = np.array([1, -1, 1])
    after = fit['after']
    if (mesh.has_custom_normals or fit['ids'].dtype.kind not in 'iu' or not np.array_equal(fit['ids'], ids)
            or not np.array_equal(fit['before'], p[ids]) or not np.array_equal(p[ids] * mirror, p[mate])
            or after.shape != (len(ids), 3) or after.dtype != np.float32 or not np.isfinite(after).all()):
        raise ValueError('Unexpected quarter-window section')
    q = p.copy()
    q[ids], q[mate] = after, after * mirror
    travel = np.linalg.norm(q[ids] - p[ids], axis=1)
    widths = [np.linalg.norm(v[right[:, 3]] - v[right[:, 7]], axis=1) for v in (p, q)]
    if travel.min() <= 0 or travel.max() > .10 or np.abs(widths[1] - widths[0]).max() >= .01:
        raise ValueError('Quarter-window displacement or width out of bounds')
    moved = check_surface(p, q, faces)
    tri = faces[moved[faces].any(1)]
    a, b = area_vectors(p, tri), area_vectors(q, tri)
    ratio = np.linalg.norm(b, axis=1) / np.linalg.norm(a, axis=1)
    tilt = np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(1), -1, 1)))
    if np.abs(ratio - 1).max() > .19 or np.percentile(tilt, 99) >= 4.9 or tilt.max() >= 7.8:
        raise ValueError('Quarter-window return stretched or twisted')
    mesh.vertices.foreach_set('co', q.astype(np.float32).ravel())
    mesh.update()
    if not np.array_equal(faces, arr(mesh, 'loop_triangles', 'vertices', len(faces), np.int32, 3)):
        raise ValueError('Quarter-window triangulation changed')
    return dict(moved=int(moved.sum()), max_mm=float(travel.max()))


def fair_trim(mesh, refine=False, anchored=False):
    # Each row runs from the inner backing, across the silver, to the outer return.
    p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
    right = 15026 + np.arange(96)[:, None] * 11 + np.arange(11)
    left = right - 10769
    x = p[right[:, 5], 0]
    if anchored:
        r = np.arange(len(right))
        lower = ease(50, 62, r)
        w = ease(12, 19, r) * ease(86, 78, r) * (.42 + .28 * lower)
    elif refine:
        r = np.arange(len(right))
        w = ease(19, 28, r) * ease(87, 78, r) * (1 - .51 * ease(49, 63, r))
        lower = ease(47, 63, r)
    else:
        w = ease(30.9, 32.1, x) * ease(40.45, 39.5, x)
        w *= .5 + .5 * ease(37.5, 38.65, x)
    if not np.array_equal(p[right[w > 0]] * [1, -1, 1], p[left[w > 0]]):
        raise ValueError('Asymmetric quarter trim')
    # Keep both backing points fixed, including the nine slit repairs. Carry
    # the close pairs on the return equally to avoid twisting the thin wall.
    q = p.copy()
    for ids, side in ((left, -1), (right, 1)):
        if refine or anchored:
            # Fair the two silver borders independently. Retain the broad arc
            # in the rear view by taking most of the middle correction along X.
            rail = p[ids]
            delta = gaussian_filter1d(rail, 2. if anchored else 2.1, axis=0) - rail
            if anchored:
                delta -= (1 - .2 * lower)[:, None, None] * gaussian_filter1d(delta, 2.6, axis=0)
                fore, across = .8 - .56 * lower, .22 + .62 * lower
                profile = np.array([0, 0, .3, .82, .91, 1, 1, 1, 1, 1, 1])
            else:
                delta -= (1 - ease(45, 60, r))[:, None, None] * gaussian_filter1d(delta, 1.42, axis=0)
                fore, across = .95 - .55 * lower, .25 + .51 * lower
                profile = np.array([0, 0, .27, .85, .9, 1, 1, 1, 1, 1, 1])
            delta[:, :3] = delta[:, 3:4]
            delta[:, 10] = delta[:, 9]
            delta[:, :, 0] -= side * fore[:, None] * delta[:, :, 1]
            delta[:, :, 1:] *= across[:, None, None]
        else:
            rail = p[ids[:, 5]]
            delta = (gaussian_filter1d(rail, 2.5, axis=0) - rail)[:, None, :]
            profile = np.array([0, 0, .1, .46, .53, .75, .85, .85, .74, .68, .68])
        q[ids] += w[:, None, None] * delta * profile[None, :, None]
        if anchored:
            # These two points set the lower outline in the two rear cameras.
            # Carry their correction across the section rather than pinching it.
            offset = q[ids].astype(np.float32) - p[ids]
            for row, col in ((19, 4), (38, 6)):
                fade = ease(9, 0, np.abs(r - row))
                offset -= fade[:, None, None] * (profile / profile[col])[None, :, None] * offset[row, col]
            q[ids] = (p[ids] + offset).astype(np.float32)
    q = q.astype(np.float32)
    faces = arr(mesh, 'loop_triangles', 'vertices', len(mesh.loop_triangles), np.int32, 3)
    if anchored:
        q = lower_trim_arc(p, q.astype(float), faces, left, right)
        for ids in (left, right):
            widths = [np.linalg.norm(v[ids[:, 3]] - v[ids[:, 7]], axis=1) for v in (p, q)]
            anchors = ids[[19, 38], [4, 6]]
            if (not np.array_equal(q[ids[:, :2]], p[ids[:, :2]]) or
                    not np.array_equal(q[anchors], p[anchors]) or np.abs(widths[1] - widths[0]).max() > .01):
                raise ValueError('Trim backing, outline anchor or silver width changed')
    moved = check_surface(p, q.astype(float), faces)
    mesh.vertices.foreach_set('co', q.ravel())
    mesh.update()
    return dict(moved=int(moved.sum()), max_mm=float(np.linalg.norm(q - p, axis=1).max()))


def finish_panels(mask, refine=False):
    from bonnetcorner import wing_crest

    body = bpy.data.objects['body']
    m = body.data
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    n = arr(m, 'vertices', 'normal', len(p), k=3)
    faces = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    edges = arr(m, 'edges', 'vertices', len(m.edges), np.int32, 2)
    sharp = arr(m.attributes['sharp_edge'], 'data', 'value', len(edges), bool)
    lv = arr(m, 'loops', 'vertex_index', len(m.loops), np.int32)
    cn = arr(m, 'corner_normals', 'vector', len(lv), k=3)
    enc = arr(m.attributes['custom_normal'], 'data', 'value', len(lv), np.int16, 2)
    q, ids, w, target = pillar_surface(body, p, n, faces, refine)
    if refine:
        crown, rows, weight, tangent = roof_surface(body, p, n, faces)
        a, b = w > 0, weight > 0
        if np.intersect1d(ids[a], rows[b]).size:
            raise ValueError('Overlapping pillar and roof corrections')
        q[rows[b]] = crown[rows[b]]
        ids, w = np.r_[ids[a], rows[b]], np.r_[w[a], weight[b]]
        target = np.vstack((target[a], tangent[b]))
    else:
        q = wing_crest(q, n, sharp, edges)
    q = q.astype(np.float32)
    moved = check_surface(p, q.astype(float), faces)
    m.vertices.foreach_set('co', q.ravel())
    m.attributes['sharp_edge'].data.foreach_set('value', sharp)
    m.update()

    # Weld the split highlight on the wing; on the sail use the surface tangents
    # with the same fade as the metal. A full reset exposes the folded return.
    active = moved[lv]
    fore = active & (p[lv, 0] < 0)
    cn[fore] = arr(m, 'vertices', 'normal', len(p), k=3)[lv[fore]]
    lookup = np.full(len(p), -1, np.int32)
    lookup[ids] = np.arange(len(ids))
    rear = active & ~fore
    j = lookup[lv[rear]]
    if np.any(j < 0):
        raise ValueError('Missing pillar fit')
    blend = cn[rear] + w[j, None] * (target[j] - cn[rear])
    cn[rear] = blend / np.linalg.norm(blend, axis=1)[:, None]
    write_normals(m, cn, enc, active)
    update_paint(body, mask, active)
    groups = [('roof', moved & (p[:, 2] > 42.6)), ('pillars', moved & (p[:, 2] <= 42.6))] if refine else [
        ('wings', moved & (p[:, 0] < 0)), ('pillars', moved & (p[:, 0] > 0))]
    return {tag: dict(moved=int(k.sum()), max_mm=float(np.linalg.norm(q[k] - p[k], axis=1).max()))
            for tag, k in groups}


def write_normals(m, normals, encoded, active):
    m.normals_split_custom_set(normals.tolist())
    layer = m.attributes['custom_normal']
    updated = arr(layer, 'data', 'value', len(active), np.int16, 2)
    updated[~active] = encoded[~active]
    layer.data.foreach_set('value', updated.ravel())
    m.update()


def local_tangents(points, directions):
    # Average the mirrors once per location, then once per 0.20 mm cell.
    # Otherwise the dense rows beside the seal dominate the open panel.
    points, group = np.unique(np.round(points, 4), axis=0, return_inverse=True)
    source = np.zeros_like(points)
    np.add.at(source, group, directions)
    source /= np.linalg.norm(source, axis=1)[:, None]
    _, cell, count = np.unique(np.round(points / .20), axis=0, return_inverse=True, return_counts=True)
    centres = np.zeros((len(count), 3))
    normals = np.zeros_like(centres)
    np.add.at(centres, cell, points)
    centres /= count[:, None]
    np.add.at(normals, cell, source)
    normals /= np.linalg.norm(normals, axis=1)[:, None]

    tree = cKDTree(centres)
    target = .25 * source
    for chunk in np.array_split(np.arange(len(points)), max(1, len(points) // 512)):
        distance, ids = tree.query(points[chunk], k=128)
        offset = centres[ids] - points[chunk, None]
        height = np.einsum('ijk,ik->ij', offset, source[chunk])
        agreement = np.einsum('ijk,ik->ij', normals[ids], source[chunk])
        w = np.exp(-.5 * (distance / .89)**2) * ease(.72, .93, agreement) * ease(.35, .07, np.abs(height))
        target[chunk] += np.einsum('ij,ijk->ik', w, normals[ids])
    target /= np.linalg.norm(target, axis=1)[:, None]
    return target[group]


def pillar_reflections(body, mask):
    m = body.data
    lv = arr(m, 'loops', 'vertex_index', len(m.loops), np.int32)
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)[lv]
    cn = arr(m, 'corner_normals', 'vector', len(lv), k=3)
    x, y, z = p.T
    side = np.sign(y)
    v = .6 * np.abs(y) - .8 * z - .69 * (x - 34) + 20
    up = .8 * side * cn[:, 1] + .6 * cn[:, 2]
    # A vertex on the fold also has inward-facing corners. Do not weld them.
    ids = np.flatnonzero((x > 26) & (x < 46) & (np.abs(y) > 14) & (np.abs(y) < 24.5) &
                         (z > 32) & (z < 43) & (up > .55) & (cn[:, 2] > .21) & (np.abs(v) < 5))
    points, n = p[ids], cn[ids]
    points[:, 1] *= side[ids]
    n[:, 1] *= side[ids]
    delta = local_tangents(points, n) - n
    w = ease(26, 30, x[ids]) * ease(46, 42, x[ids]) * ease(32, 35, z[ids]) * ease(43, 41.45, z[ids])
    w *= ease(.55, .79, up[ids]) * ease(.21, .42, n[:, 2]) * ease(5, 3.25, np.abs(v[ids]))
    w *= ease(.58, .31, np.linalg.norm(delta, axis=1))
    n += w[:, None] * delta
    n /= np.linalg.norm(n, axis=1)[:, None]
    n[:, 1] *= side[ids]
    changed = np.linalg.norm(n - cn[ids], axis=1) > .0001
    active = np.zeros(len(lv), bool)
    active[ids[changed]] = True
    cn[ids[changed]] = n[changed]
    enc = arr(m.attributes['custom_normal'], 'data', 'value', len(lv), np.int16, 2)
    write_normals(m, cn, enc, active)
    # paint2 chooses the azimuth mapping per polygon, not per corner.
    starts = arr(m, 'polygons', 'loop_start', len(m.polygons), np.int32)
    sizes = arr(m, 'polygons', 'loop_total', len(m.polygons), np.int32)
    affected = np.logical_or.reduceat(active, starts)
    update_paint(body, mask, np.repeat(affected, sizes))
    return dict(loops=int(active.sum()), faces=int(affected.sum()))


def main(out, report, uncut=None):
    source = Path(bpy.data.filepath)
    paths = [source, Path(out), Path(report)]
    if uncut is not None:
        paths.append(Path(uncut))
    if len({p.resolve() for p in paths}) != len(paths):
        raise ValueError('Use separate input, output and report files')
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest in (STEP202, STEP204):
        if not uncut or hashlib.sha256(Path(uncut).read_bytes()).hexdigest() != STEP199:
            raise ValueError('Supply the uncut Step 199 study after the report path')
        result = {'tub': recut_sightline(uncut, envelope=digest == STEP204)}
    elif uncut is not None:
        raise ValueError('Only the Step 202 and 204 studies take an uncut shell')
    elif digest == STEP229:
        if Path(out).exists() or Path(report).exists():
            raise ValueError('Use new output and report paths for the quarter-window arc')
        with np.load(Path(__file__).resolve().parents[1] / 'agents/ref/dlo-leg.npz') as fit:
            result = {'trim': fair_leg(bpy.data.objects['dlo_chrome'].data, fit)}
    elif digest == STEP228:
        if Path(out).exists() or Path(report).exists():
            raise ValueError('Use new output and report paths for the roof edge')
        with np.load(Path(__file__).resolve().parents[1] / 'agents/ref/roof-edge.npz') as fit:
            result = {'body': finish_shoulders(bpy.data.objects['body'], studio_mask(), fit, ROOF_EDGE)}
    elif digest == STEP227:
        if Path(out).exists() or Path(report).exists():
            raise ValueError('Use new output and report paths for the rear roll')
        mask = studio_mask()
        with np.load(Path(__file__).resolve().parents[1] / 'agents/ref/rear-roll.npz') as fit:
            result = {name: finish_shoulders(bpy.data.objects[name], mask, fit) for name in ('body', 'boot_skin')}
    elif digest == STEP210:
        result = {'trim': upper_trim_arc(bpy.data.objects['dlo_chrome'].data)}
    elif digest == STEP208:
        result = {'shoulders': finish_shoulders(bpy.data.objects['body'], studio_mask()),
                  'trim': fair_trim(bpy.data.objects['dlo_chrome'].data, anchored=True)}
    elif digest == STEP207:
        mask = studio_mask()
        result = {name: edit(bpy.data.objects[name], mask, header_roll, preserve_encoding=True)
                  for name in FRAME}
        result['paint'] = pillar_reflections(bpy.data.objects['body'], mask)
        result['seats'] = {name: seat_header(bpy.data.objects[name], mask)
                           for name in ('header_return_L', 'header_return_R')}
    elif digest in (STEP205, STEP206):
        refine = digest == STEP206
        mask = studio_mask()
        section = roof_turn if refine else upper_frame
        result = {name: edit(bpy.data.objects[name], mask, section, preserve_encoding=True, start_x=10)
                  for name in FRAME}
        result['trim'] = fair_trim(bpy.data.objects['dlo_chrome'].data, refine)
        bpy.context.view_layer.update()
        result.update(finish_panels(mask, refine))
    elif digest == STEP203:
        mask = studio_mask()
        result = {name: edit(bpy.data.objects[name], mask, lower_pillar, preserve_encoding=True)
                  for name in ('body', 'dlo_chrome', 'quarter_panel', 'tub')}
    elif digest == STEP201:
        result = {'dlo_chrome': quarter_returns(bpy.data.objects['dlo_chrome'].data)}
    elif digest == STEP199:
        result = {'tub': open_sightline()}
    elif digest == STEP198:
        mask = studio_mask()
        result = {name: edit(bpy.data.objects[name], mask, outer_pillar, preserve_encoding=True)
                  for name in ('body', 'dlo_chrome', 'quarter_panel')}
    elif digest == STEP197:
        result = finish(studio_mask())
    elif digest == SOURCE:
        shape = opening(bpy.data.objects['rear surround'].data)
        mask = studio_mask()
        result = {name: edit(bpy.data.objects[name], mask, shape, preserve_encoding=True)
                  for name in ('body', 'tub', 'rear surround')}
    else:
        raise ValueError('Use the unmodified Step 195, 197, 198, 199, 201, 202, 203, 204, 205, 206, 207, 208, 210, 227, 228 or 229 study')
    print('OPENING', result)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    Path(report).write_text(json.dumps(result, indent=2))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
