"""R71 rear opening and deck. Set ANTARES_BPYLIB before running.

    blender -b STEP191.blend --python-exit-code 1 -P deckwindow.py -- OUT.blend REPORT.json

The published Step 191 input builds Step 192. The published Step 192 input
selects only the lower corner and mid-deck correction for Step 193.
Append --sides to rebuild the opening and lower turn together from Step 191.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path[:0] = [str(Path(__file__).parent), os.environ['ANTARES_BPYLIB']]
from scipy.interpolate import RectBivariateSpline
import paint2


SOURCE = '9909999e20d0e1dc9609b4936a3c1fb06710080f974f271013224186f201e6d7'
STEP192 = '25d2cf2581a097804964a85bc577d801039247ed6f197c511a79d3dfeb0c9c41'
PARTS = ('body', 'tub', 'rear surround', 'boot_skin', 'boot_shut', 'seam_core')


def ease(a, b, u):
    t = np.clip((u - a) / (b - a), 0, 1)
    return t ** 3 * (10 + t * (6 * t - 15))


# Step 191 upper sections sampled forward from the 65-degree crest, not from the bumper.
LANE = np.array([0, 6, 10, 14, 16, 18, 20, 21.5])
RUN = np.array([.8, 1.5, 2, 3, 4, 6, 8, 10, 12, 14, 16, 18])
HEIGHT = np.array([
    [31.849, 32.039, 32.161, 32.404, 32.666, 33.132, 33.485, 33.706, 33.899, 34.070, 34.214, 34.330],
    [31.845, 32.031, 32.152, 32.391, 32.641, 33.081, 33.405, 33.600, 33.770, 33.916, 34.019, 34.128],
    [31.840, 32.019, 32.140, 32.374, 32.604, 32.998, 33.276, 33.426, 33.556, 33.662, 33.720, 33.822],
    [31.825, 31.997, 32.123, 32.361, 32.563, 32.895, 33.107, 33.199, 33.274, 33.327, 33.348, 33.470],
    [31.787, 31.964, 32.104, 32.356, 32.544, 32.841, 33.016, 33.076, 33.121, 33.145, 33.150, 33.285],
    [31.742, 31.932, 32.089, 32.358, 32.529, 32.790, 32.925, 32.954, 32.970, 32.965, 32.943, 33.043],
    [31.720, 31.919, 32.091, 32.372, 32.526, 32.750, 32.844, 32.845, 32.832, 32.797, 32.746, 32.795],
    [31.718, 31.920, 32.098, 32.384, 32.542, 32.735, 32.794, 32.775, 32.742, 32.679, 32.591, 32.666],
])


def lid_height(y, d):
    u = d - .8
    q = (y / 21.5) ** 2
    return 32.17 - .115 * q + (.134 - .056 * q) * u - .00085 * u ** 2


def deck_loft():
    delta = lid_height(LANE[:, None], RUN) - HEIGHT
    # Extend the two end displacements across the round and under the lower window seal.
    d = np.c_[np.full((len(LANE), 2), .305), delta, delta[:, -1], delta[:, -1]]
    return RectBivariateSpline(np.r_[-LANE[:0:-1], LANE], np.r_[-.6, .2, RUN, 20., 22.],
                               np.vstack([d[:0:-1], d]), s=.012)


LOFT = deck_loft()


def shape(p, part):
    x, y, z = p.T
    a = np.abs(y)
    edge = 70.575 - .00174 * y ** 2 - .00000112 * y ** 4
    d = np.clip(edge - x, -.6, 22.)
    deck = LOFT.ev(y, d)
    deck *= ease(48, 58, x) * (1 - ease(21.5, 26.5, a)) * ease(27.9, 31.3, z)
    # Refit the single-sheet crown through the inherited x=62 section break.
    # Keep the offset loft at the ribbon, opening and rolled edge.
    if part == 'boot_skin':
        fit = ease(55, 60, x) * ease(.85, 2.5, d) * (1 - ease(14, 20, a)) * ease(30, 31.8, z)
        deck += .96 * fit * (lid_height(y, d) - z - deck)

    # Follow the opening, leaving the rear door frame and roof sides stationary.
    side = 15.2 + .34 * (x - 30)
    window = ease(23, 29, x) * ease(28., 30.5, z)
    window *= (1 - ease(-.25, 3.75, a - side)) * (1 - ease(21., 24.8, a))
    upper = 1 - ease(30, 44, x)
    lower = ease(37, 48, x) * (1 - ease(50, 66, x))
    h = a / 15.3
    w = a / 20.8
    dx = window * (upper * (.90 - 1.04 * h ** 2) + lower * (-.38 + 1.54 * w ** 5))
    taper = 1.36 - .101 * (x - 30)
    shift = taper * (1 - ease(43, 50, x)) - .41 * ease(43, 50, x) * (1 - ease(48, 70, x))
    dy = window * y / np.maximum(side, 15.) * shift
    dz = deck + window * (upper * (-.54 + .68 * h ** 2) - .12 * lower * w ** 5)
    if part == 'rear surround':
        # Seat the underside clear of the differently triangulated lower return.
        dz += .008 * ease(46, 48, x) * ease(15, 18, a) * (1 - ease(19.5, 20.8, a))
    return p + np.column_stack((dx, dy, dz))


def keep_orientation(p, f, index, old):
    # Thin flange triangles can straddle a curved displacement or round onto an edge
    # in float32. Project along the signed area gradient of each affected face.
    area = np.linalg.norm(old, axis=1)
    pending = np.arange(len(f))
    for _ in range(48):
        a, b, c = p[f[pending]].transpose(1, 0, 2)
        signed = (np.cross(b - a, c - a) * old[pending]).sum(1)
        bad = pending[(area[pending] > 0) & (signed <= 0)]
        if not len(bad):
            return
        touched = []
        for k in bad:
            tri = f[k]
            a, b, c = p[tri]
            n = old[k] / area[k]
            grad = np.cross(n, [c - b, a - c, b - a])
            grad[index[tri] < 0] = 0
            scale = (grad * grad).sum()
            target = max(4e-6 * np.sqrt(scale), .25 * area[k])
            diff = target - n @ np.cross(b - a, c - a)
            if scale and diff > 0:
                p[tri] = (p[tri] + grad * (diff / scale)).astype(np.float32)
                touched.extend(tri)
        if not touched:
            return
        pending = np.flatnonzero(np.isin(f, touched).any(axis=1))


def landing(p, part):
    """Shorten the glass-side turn while carrying the thin flange as one affine patch."""
    x, y, z = p.T
    a = np.abs(y)
    cross = ease(13, 17.3, a) * (1 - ease(21.1, 23.8, a))
    shoulder = ease(39, 43.1, x) * (1 - ease(35.6, 38, z))
    pillar = ease(33, 43.1, x) * (1 - ease(36, 40.5, z))
    blend = ease(34.3, 35.5, z) * (1 - ease(19.25, 20.12, a))
    foot = cross * (shoulder + blend * (pillar - shoulder)) * (1 - ease(51, 60, x))
    foot *= ease(28, 30.8, z)
    dx = .27 * foot * (a - 16.75)
    rise = np.maximum(0, 47.9 - x)
    rise = np.where(rise < .6, rise ** 2 / 1.2, rise - .3)
    dz = .52 * foot * (33.10 - .122 * (a - 18) + .40 * rise - z)
    if part == 'boot_skin':
        # The retained quarter overlaps the body by less than one micron at the handoff.
        dz += .005 * ease(21.6, 21.95, a) * (1 - ease(22.7, 23.5, a)) * (1 - ease(47.5, 49, x)) * ease(31, 32, z)
    dz += .086 * ease(49, 55, x) * (1 - ease(54, 68, x)) * (1 - ease(8, 21, a)) * ease(29, 32, z)
    return p + np.column_stack((dx, np.zeros_like(y), dz))


def sides(p, part, stored=False):
    first = shape(p, part)
    if stored:
        # Match the intermediate precision of the two published passes.
        first = first.astype(np.float32).astype(float)
    q = landing(first, part)
    x, y, z = q.T
    a = np.abs(y)
    # Move the entire lower turn together, not individual seal strips.
    t = np.clip(49.25 - x, 0, 11)
    k = 1 - t / 11
    limit = 15.2 + .34 * (x - 30)
    # Keep both overlapping returns on locally rigid parts of the field.
    outer = ease(17, 19.2, a)
    fade = 1 - ease(49 + 1.25 * outer, 51.55 - .45 * outer, x)
    weight = (1 - ease(limit, limit + 4, a)) * ease(28, 32, z) * fade
    shear = np.column_stack((-k, (.56 - .11 * t) * np.clip(y / 18.5, -1, 1), .12 * k))
    lower = q + weight[:, None] * shear
    # Seat the thin skins above the differently triangulated body.
    if part == 'rear surround':
        upper_seat = ease(38, 39.5, x) * (1 - ease(41, 42, x))
        sill_seat = ease(49.55, 50.25, x) * (1 - ease(51.25, 51.55, x))
        lower[:, 2] += .005 * (upper_seat + sill_seat)
    if part == 'boot_skin':
        lower[:, 2] += .006 * ease(47.5, 49, x) * (1 - ease(51.2, 51.55, x)) * ease(30, 32, z)
    # Keep the header's flatter crown but recover the original side line.
    upper = first.copy()
    upper[:, 1] = p[:, 1]
    return lower + (1 - ease(34, 41, x))[:, None] * (upper - lower)


def edit(o, azdep, transform, preserve_encoding=False, start_x=23):
    me = o.data
    assert np.allclose(np.array(o.matrix_world), np.eye(4)) and not o.modifiers, o.name
    p = paint2.arr(me, 'vertices', 'co', len(me.vertices), k=3)
    if transform is landing:
        zone = (p[:, 0] > 33) & (p[:, 0] < 68) & (p[:, 2] > 28)
    else:
        zone = (p[:, 0] > start_x) & (np.abs(p[:, 1]) < 26.5) & (p[:, 2] > 27.9)
    ids = np.flatnonzero(zone)
    q = sides(p[ids], o.name, stored=True) if transform is sides else transform(p[ids], o.name)
    moved = np.any(q.astype(np.float32) != p[ids].astype(np.float32), axis=1)
    ids, q = ids[moved], q[moved]
    if not len(ids):
        return dict(moved=0)
    src = p[ids]
    delta = q - src
    step = np.eye(3) * .001
    jac = np.stack([(transform(src + e, o.name) - transform(src - e, o.name)) / .002 for e in step], axis=2)
    det = np.linalg.det(jac)
    if not np.isfinite(det).all() or det.min() <= 0:
        raise RuntimeError(f'{o.name} folded at {src[det.argmin()]}')
    lv = paint2.arr(me, 'loops', 'vertex_index', len(me.loops), np.int32)
    index = np.full(len(p), -1, np.int32)
    index[ids] = np.arange(len(ids))
    active = index[lv] >= 0
    if me.has_custom_normals:
        if preserve_encoding:
            encoded = paint2.arr(me.attributes['custom_normal'], 'data', 'value', len(lv), np.int16, 2)
        normals = paint2.arr(me, 'corner_normals', 'vector', len(lv), k=3)
        inv = np.linalg.inv(jac)
        tn = np.einsum('ni,nij->nj', normals[active], inv[index[lv[active]]])
        normals[active] = tn / np.maximum(np.linalg.norm(tn, axis=1, keepdims=True), 1e-12)
    me.calc_loop_triangles()
    f = paint2.arr(me, 'loop_triangles', 'vertices', len(me.loop_triangles), np.int32, 3)
    f = f[(index[f] >= 0).any(axis=1)]
    def cross():
        a, b, c = p[f].transpose(1, 0, 2)
        return np.cross(b - a, c - a)
    old = cross()
    p[ids] = q.astype(np.float32)
    keep_orientation(p, f, index, old)
    repair = float(np.linalg.norm(p[ids] - q, axis=1).max())
    new = cross()
    valid = np.linalg.norm(old, axis=1) > 0
    collapsed = np.count_nonzero(valid & (np.linalg.norm(new, axis=1) == 0))
    reversed_faces = np.count_nonzero(valid & ((old * new).sum(1) <= 0))
    if collapsed or reversed_faces:
        raise RuntimeError(f'{o.name}: {collapsed} new collapsed, {reversed_faces} reversed triangles')
    me.vertices.foreach_set('co', p.astype(np.float32).ravel())
    me.update()
    if me.has_custom_normals:
        me.normals_split_custom_set(normals.tolist())
        if preserve_encoding:
            # Blender requantizes even untouched corners when setting split normals.
            layer = me.attributes['custom_normal']
            updated = paint2.arr(layer, 'data', 'value', len(lv), np.int16, 2)
            updated[~active] = encoded[~active]
            layer.data.foreach_set('value', updated.ravel())
        me.update()
    uv = me.uv_layers.get(paint2.CFG['uv'])
    if uv:
        prev = paint2.arr(uv, 'data', 'uv', len(lv), np.float32, 2)
        paint2.paint_uvs([o], True, azdep.shape[0], paint2.CFG['studio3']['uv_grid'], azdep)
        layer = me.uv_layers[paint2.CFG['uv']]
        updated = paint2.arr(layer, 'data', 'uv', len(lv), np.float32, 2)
        updated[~active] = prev[~active]
        layer.data.foreach_set('uv', updated.ravel())
        me.update()
    return dict(moved=len(ids), min_det=float(det.min()), max_mm=np.abs(delta).max(0).tolist(), repair=repair,
                collapsed=int(collapsed), reversed=int(reversed_faces))


def studio_mask():
    px, _ = paint2.studio_image('cand3')
    mask = np.any(px[..., :3] != px[:, :1, :3], axis=2)
    for _ in range(2):
        mask = mask | np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
    return mask


def main(out, report, option=None):
    if len({Path(s).resolve() for s in (bpy.data.filepath, out, report)}) != 3:
        raise ValueError('Use separate source, output and report files')
    digest = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    if option == '--sides' and digest == SOURCE:
        transform = sides
    elif option is not None:
        raise ValueError('Only --sides on the unmodified Step 191 study is supported')
    elif digest in (SOURCE, STEP192):
        transform = shape if digest == SOURCE else landing
    else:
        raise RuntimeError('Use the unmodified Step 191 or Step 192 study')
    mask = studio_mask()
    result = {}
    for name in PARTS:
        result[name] = edit(bpy.data.objects[name], mask, transform)
        print(name, result[name], flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    Path(report).write_text(json.dumps(result, indent=2))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
