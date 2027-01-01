"""Straight lower rear opening and adjoining deck, from Step 196."""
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
from scipy.interpolate import CubicSpline, RectBivariateSpline


SOURCE = '91904a426f5afaa5687e011c44efc72b8f840faa322a9a4bd9ba5a21bc00b03a'


def surround():
    mesh = bpy.data.objects['rear surround'].data
    return arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3).reshape(1440, 16, 3)


def deck_grid():
    deps = bpy.context.evaluated_depsgraph_get()
    trees = [BVHTree.FromObject(bpy.data.objects[name], deps) for name in ('boot_skin', 'body')]
    xs = np.arange(47, 69.51, .125)
    ys = np.arange(0, 19.51, .25)

    def height(x, y):
        hits = (tree.ray_cast((x, y, 55), (0, 0, -1))[0] for tree in trees)
        return max((p.z for p in hits if p is not None), default=np.nan)

    h = np.array([[height(x, y) for y in ys] for x in xs])
    i, j = np.nonzero(np.isfinite(h))
    return ys, j, np.column_stack((xs[i], ys[j], h[i, j]))


def opening(ring):
    tx, tz = 49., 33.4
    line = ring[720:966, 6]
    spline = CubicSpline(-line[:, 1], line[:, [0, 2]], bc_type=((1, np.zeros(2)), 'not-a-knot'))
    opposite = ring[720:474:-1, 6]
    other = CubicSpline(opposite[:, 1], opposite[:, [0, 2]])
    release = CubicSpline([0, 2, 5, 8, 11, 13, 16], [0, .168, .42, .673, .865, .964, 1],
                          bc_type=((1, .084), (1, 0)))

    def seat(p):
        x, y, z = p.T
        a = np.abs(y)
        # Carry the narrow centre flange rigidly behind the glass.
        lane = a * (1 - (1 - ease(.3, .85, a)) * ease(52.1, 52.65, x))
        bx, bz = spline(np.minimum(lane, 19.1)).T
        dx, dz = tx - bx, tz - bz
        across = 1 - ease(17.28, 19.16, a)
        front = ease(34.4 + 8 * ease(12, 17, a), 47.9, x)
        w = front * across * ease(28.5, 32.5, z)
        v = np.clip((x - 51.3) / 1.2, 0, 1)
        ramp = np.maximum(x - 52.5, 0) + 1.2 * v ** 3 * (1 - .5 * v)
        inner = dz * (1 - release(np.clip(ramp, 0, 16)))
        outer = dz * (1 - ease(49.5, 54.5, x))
        join = inner + (outer - inner) * ease(11, 17, a)
        fade = 1 - ease(.05, .85, x - bx)
        join += (dz - join) * fade
        # The two original half-rings have slightly different heights.
        idx = (y > 0) & (a < 19.1) & (x < bx + .85)
        offset = spline(a[idx]) - other(a[idx])
        dx[idx] += offset[:, 0] * fade[idx]
        join[idx] += offset[:, 1] * fade[idx]
        q = p.copy()
        q[:, 0] += w * dx * (1 - ease(54.25, 66, x))
        q[:, 2] += w * join
        # Use a common tangent through the thin, overlapping flange triangles.
        band = (1 - ease(.24, .72, abs(a - 11.09))) * ease(51.48, 51.92, x)
        band *= (1 - ease(52.4, 52.95, x)) * ease(30.5, 32.5, z)
        ax, az = (spline(11.09) + np.outer(a - 11.09, spline(11.09, 1))).T
        q[:, 0] += band * (x + tx - ax - q[:, 0])
        q[:, 2] += band * (z + tz - az - q[:, 2])
        return q

    # Recover a convex crown from the existing shoulder height and crossfall.
    yy, lanes, grid = deck_grid()
    moved = seat(grid)
    xx = np.arange(49.25, 68.01, .25)
    surface = np.array([np.interp(xx, moved[lanes == i, 0], moved[lanes == i, 2])
                        for i in range(len(yy))]).T
    center = CubicSpline([50, 51, 54, 58, 61, 64, 66, 68],
                         [33.445, 33.412, 33.3, 33.143, 33.006, 32.83, 32.656, 32.405])(xx)
    fall = center - surface[:, 77]
    slope = (surface[:, 75] - surface[:, 78]) / .75
    power = np.clip(19.25 * slope / fall, 2, 6)
    t = yy[None, :] / 19.25
    target = center[:, None] - fall[:, None] * (t ** 2 + (t ** 6 - t ** 2) * (power[:, None] - 2) / 4)
    correction = RectBivariateSpline(xx, yy, target - surface)

    def crown(p):
        q = seat(p)
        x, y, z = q.T
        a = np.abs(y)
        start = 51.12 - 1.05 * ease(3, 11, a) - .68 * ease(11.4, 13, a)
        w = ease(start, start + 3.3 + 1.35 * ease(15, 18, a), x) * (1 - ease(63, 67.8, x))
        w *= (1 - ease(18.55, 19.25, a)) * ease(29, 32, z)
        i = w > 0
        q[i, 2] += w[i] * correction.ev(x[i], a[i])
        return q

    # Straightening the seal centre alone leaves a flared paint-side lip.
    lip = crown(ring[497:944, 10])[::-1]
    span = CubicSpline(lip[:, 1], lip[:, [0, 2]] - [tx, tz])

    def shape(p, part):
        q = crown(p)
        x, y, z = q.T
        d = x - tx
        m = (d > -.52) & (d < .65) & (abs(y) < 18.8) & (z > 33.12)
        w = ease(-.52, -.15, d[m]) * (1 - ease(.56, .65, d[m]))
        w *= (1 - ease(17.26, 18.8, abs(y[m]))) * ease(33.12, 33.34, z[m])
        a, b = span(np.clip(y[m], -17.25, 17.25)).T
        t = w * d[m] / a
        q[m, 0] += t * (.32 - a)
        q[m, 2] += t * (-.01 - b)
        return q

    return shape


def main(out, report):
    source = Path(bpy.data.filepath)
    if len({source.resolve(), Path(out).resolve(), Path(report).resolve()}) != 3:
        raise ValueError('Use separate input, output and report files')
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE:
        raise ValueError('Use the unmodified Step 196 study')
    shape = opening(surround())
    mask = studio_mask()
    result = {name: edit(bpy.data.objects[name], mask, shape, preserve_encoding=True)
              for name in ('body', 'tub', 'rear surround', 'boot_skin')}
    edges = surround()[505:936, [6, 10]]
    if np.ptp(edges[:, :, [0, 2]], axis=0).max() > .00001:
        raise RuntimeError('Lower rear opening is not straight')
    print('SILL', result)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    Path(report).write_text(json.dumps(result, indent=2))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
