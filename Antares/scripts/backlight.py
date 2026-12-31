"""Shape the rear opening and both pillars from the Step 195 study."""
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
from scipy.spatial import cKDTree


SOURCE = '0de711841b33f26b91e3606f32e7c632c5afcfb803595a9b44952d7043f0c04c'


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


def main(out, report):
    source = Path(bpy.data.filepath)
    if len({source.resolve(), Path(out).resolve(), Path(report).resolve()}) != 3:
        raise ValueError('Use separate input, output and report files')
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE:
        raise ValueError('Use the unmodified Step 195 study')
    shape = opening(bpy.data.objects['rear surround'].data)
    mask = studio_mask()
    result = {name: edit(bpy.data.objects[name], mask, shape, preserve_encoding=True)
              for name in ('body', 'tub', 'rear surround')}
    print('OPENING', result)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    Path(report).write_text(json.dumps(result, indent=2))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
