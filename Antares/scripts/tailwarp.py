"""Tail warp (REVIEW.md Steps 186-188): moves the boot end and the rear bumper to the owner's photographs after
bootskin.py and paint2.py.

    Blender -b IN.blend --python-exit-code 1 -P scripts/tailwarp.py -- OUT.blend [a|s189|s186|ctl_none] [--report OUT.json]

Every tail object above the bumper (MOVE) is warped vertex by vertex; the bumper, exhaust and wheels stay fixed.
1. Rake: x' = x - d(z) * w(x, z). d is a monotone cubic (PCHIP) over the rows RAKE: 0 at the bumper's top line, 1.90 mm at
   the lamp bottom (z 19), about 1.0 mm at the lamp top, 1.20 mm on the lid. The faces (z <= 28.5) ramp in over x 65-70; the
   deck (z >= 30) ramps in over x 58-74, so the lid is not squeezed into a slope wave; between the two the ramps blend.
2. Level edge: before the rake the lid end is lifted by LIFT(|y|) * smoothstep(60, 72, x) above z 30 (faded in over
   z 28.5-30 and out over |y| 20-23.5). The lift is PCHIP across |y| and puts the rear edge level at z ~31.33 out to
   |y| 15, then rolls it into the unchanged hip at |y| 21.
   Step 190 (variant a): the lift is one value per lane (agents/ref/tailwarp_lift.json, 167 lanes |y| 0-20.7, measured
   on the finished edge and fed back twice) faded out over |y| 20.7-23.5; every lane's rear edge then reaches its 65 deg
   point at z 31.32-31.34.
3. The old body's centreline fin (0.005-0.018 mm proud of the lid skin at x 63-67 since Step 184) is sunk 0.05 mm under the
   skin, only inside the patch. Step 190: every old-body vertex on the deck (x 50.5-70, |y| < 20.3, z > 31) within
   -0.03..+0.10 mm of the skin goes 0.05 mm under it.
4. Bumper (Step 187): the rear bumper skin, its bright strip, the body behind and above it and the boot's inner tub
   (x > 56, z 11-19)
   move forward by BUMPER(z) * smoothstep(56, 68, x): 0.90 mm at z 12, 1.30 at z 13, 1.45 over z 14-17.8 (the strip's band
   moves rigidly, so its seat on the skin is unchanged), then 0.55 at z 18 and 0 at the lamp bottom (z 19) on the shelf.
   Outboard the move grows by up to 0.18 mm (smoothstep over |y| 0-22, Step 188), so the bumper is rounder in plan; the
   wide window keeps the coarse skin and the body under it from crossing. The arch end, the lamps, the boot and the exhaust stay.
Variant a is Step 190 (1-4), s189 is Steps 188-189 (1-4), s186 is Step 186 (1-3) and ctl_none is the no-op control.
"""
import json, sys
from pathlib import Path
import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree

A = sys.argv[sys.argv.index('--') + 1:]
OUT, VAR = A[0], (A[1] if len(A) > 1 and not A[1].startswith('--') else 'a')
REP = A[A.index('--report') + 1] if '--report' in A else None
RAKE = ([19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0, 30.0, 31.0],
        [1.90, 1.85, 1.655, 1.55, 1.43, 1.23, 1.085, 0.96, 0.98, 1.05, 1.10, 1.18, 1.20])
FACE_X, DECK_X, BLEND_Z = (65.0, 70.0), (58.0, 74.0), (28.5, 30.0)
LIFT_Y = [0, 4, 8, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22]
LIFT = [0.12, 0.08, 0.01, 0.0, 0.08, 0.13, 0.16, 0.19, 0.19, 0.14, 0.06, 0.015, 0.0]
LIFT_X, LIFT_YFADE = (60.0, 72.0), (20.0, 23.5)
LANES = None
if VAR == 'a':   # Step 190: per-lane lift table
    _lf = json.loads((Path(__file__).resolve().parent.parents[0] / 'agents' / 'ref' / 'tailwarp_lift.json').read_text())
    LANES = (np.array(_lf['y'], float), np.array(_lf['lift'], float)); LIFT_YFADE = (20.7, 23.5)
MOVE = ('body', 'boot_shut', 'boot_skin', 'lid_foot_trim', 'tail_lamp_p1_lens', 'tail_lamp_side_trim', 'tail_panel_p1_lens', 'tub')
BUMPER = ([11.0, 12.0, 12.5, 13.0, 14.0, 17.8, 18.0, 18.5, 19.0], [0.0, 0.90, 1.10, 1.30, 1.45, 1.45, 0.55, 0.50, 0.0])
BUMPER_X, HIDDEN = (56.0, 68.0), (56.0, 11.0, 19.0)
BUMPER_OBJ = ('bumper_rear_skin', 'strip_rear')
BUMPER_WRAP = (0.0, 22.0, 0.18)


def pchip(xk, Y, xq):
    """Monotone cubic Hermite (Fritsch-Carlson slopes, as scipy's PCHIP); Y is (n,) or (n, N) with one data column per query."""
    xk = np.asarray(xk, float); Y = np.asarray(Y, float); xq = np.asarray(xq, float)
    if Y.ndim == 1: Y = np.repeat(Y[:, None], len(xq), axis=1)
    h = np.diff(xk)[:, None]; dl = np.diff(Y, axis=0) / h; m = np.zeros_like(Y)
    a, b = dl[:-1], dl[1:]; w1 = 2 * h[1:] + h[:-1]; w2 = h[1:] + 2 * h[:-1]; ok = a * b > 0
    m[1:-1] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1.0) + w2 / np.where(ok, b, 1.0)), 0.0)

    def edge(h0, h1, d0, d1):
        e = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1); e = np.where(np.sign(e) != np.sign(d0), 0.0, e)
        return np.where((np.sign(d0) != np.sign(d1)) & (np.abs(e) > np.abs(3 * d0)), 3 * d0, e)
    m[0] = edge(h[0], h[1], dl[0], dl[1]); m[-1] = edge(h[-1], h[-2], dl[-1], dl[-2])
    i = np.clip(np.searchsorted(xk, xq, side='right') - 1, 0, len(xk) - 2); c = np.arange(len(xq))
    hh = xk[i + 1] - xk[i]; t = np.clip((xq - xk[i]) / hh, 0.0, 1.0)
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * Y[i, c] + (t ** 3 - 2 * t ** 2 + t) * hh * m[i, c]
            + (-2 * t ** 3 + 3 * t ** 2) * Y[i + 1, c] + (t ** 3 - t ** 2) * hh * m[i + 1, c])


def sstep(a, b, v):
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def world(o):
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); return M, np.c_[co, np.ones(len(co))] @ M.T


def lift(w):
    ay = np.abs(w[:, 1]); ly = np.array(LIFT_Y, float); lv = np.array(LIFT, float)
    if LANES is not None:
        out = np.interp(np.clip(ay, 0.0, LANES[0][-1]), LANES[0], LANES[1]) * sstep(*LIFT_X, w[:, 0])
        return out * (1 - sstep(*LIFT_YFADE, ay)) * sstep(*BLEND_Z, w[:, 2])
    out = pchip(np.r_[-ly[::-1], ly[1:]], np.r_[lv[::-1], lv[1:]], np.clip(ay, 0.0, ly[-1])) * sstep(*LIFT_X, w[:, 0])
    return out * (1 - sstep(*LIFT_YFADE, ay)) * sstep(*BLEND_Z, w[:, 2])


zt = []
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.lower().startswith('bumper'):
        s = world(o)[1]; s = s[(s[:, 0] > 68.0) & (np.abs(s[:, 1]) < 20.0)]
        if len(s): zt.append(np.percentile(s[:, 2], 99))
z_bt = float(max(zt)) if zt else 18.0
ZR = np.array([z_bt] + RAKE[0]); DR = np.array([0.0] + RAKE[1])
R = {'variant': VAR, 'z_bumper_top': round(z_bt, 3), 'objects': {}}
done = set()
for o in bpy.data.objects:
    if VAR not in ('a', 's189', 's186') or o.type != 'MESH' or o.hide_render or o.name not in MOVE: continue
    M, w = world(o)
    dz = lift(w); z1 = w[:, 2] + dz
    bz = sstep(*BLEND_Z, z1); wx = (1 - bz) * sstep(*FACE_X, w[:, 0]) + bz * sstep(*DECK_X, w[:, 0])
    dx = pchip(ZR, DR, np.clip(z1, ZR[0], ZR[-1])) * (z1 > ZR[0]) * wx
    if not ((dx > 1e-6) | (np.abs(dz) > 1e-6)).any(): continue
    R['objects'][o.name] = {'verts': len(w), 'max_dx': round(float(dx.max()), 3), 'max_dz': round(float(dz.max()), 3)}
    if o.data.name in done: continue
    done.add(o.data.name)
    w[:, 2] = z1; w[:, 0] -= dx
    o.data.vertices.foreach_set('co', (w @ np.linalg.inv(M).T)[:, :3].ravel()); o.data.update()
if VAR in ('a', 's189', 's186'):
    bpy.context.view_layer.update(); sk = bpy.data.objects['boot_skin']; bd = bpy.data.objects['body']
    tb = BVHTree.FromObject(sk, bpy.context.evaluated_depsgraph_get()); Ms = sk.matrix_world; iMs = Ms.inverted()
    dn = (iMs.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized()
    M, w = world(bd); n = 0
    deck = (np.abs(w[:, 1]) < 20.3) & (w[:, 0] > 50.5) if VAR == 'a' else (np.abs(w[:, 1]) < 0.5) & (w[:, 0] > 62.4)
    for i in np.where(deck & (w[:, 0] < 70.0) & (w[:, 2] > 31.0))[0]:
        h = tb.ray_cast(iMs @ mathutils.Vector((w[i, 0], w[i, 1], w[i, 2] + 1.0)), dn)[0]
        if h is None or tb.ray_cast(iMs @ mathutils.Vector((w[i, 0] - 0.6, w[i, 1], w[i, 2] + 1.0)), dn)[0] is None: continue
        zs = (Ms @ h).z
        if (zs - 0.03 < w[i, 2] < zs + 0.10) if VAR == 'a' else (w[i, 2] > zs - 0.03): w[i, 2] = zs - 0.05; n += 1
    bd.data.vertices.foreach_set('co', (w @ np.linalg.inv(M).T)[:, :3].ravel()); bd.data.update()
    R['fin_sunk'] = n
if VAR in ('a', 's189'):
    R['bumper'] = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name not in BUMPER_OBJ + ('body', 'tub'): continue
        M, w = world(o); z = w[:, 2]
        dx = pchip(BUMPER[0], BUMPER[1], np.clip(z, BUMPER[0][0], BUMPER[0][-1])) * ((z > BUMPER[0][0]) & (z < BUMPER[0][-1]))
        dx = dx * (1.0 + BUMPER_WRAP[2] * sstep(BUMPER_WRAP[0], BUMPER_WRAP[1], np.abs(w[:, 1])) / 1.45) * sstep(*BUMPER_X, w[:, 0])
        if o.name in ('body', 'tub'): dx = np.where((w[:, 0] > HIDDEN[0]) & (z > HIDDEN[1]) & (z < HIDDEN[2]), dx, 0.0)
        R['bumper'][o.name] = {'moved': int((dx > 1e-6).sum()), 'max_dx': round(float(dx.max()), 3)}
        w[:, 0] -= dx; o.data.vertices.foreach_set('co', (w @ np.linalg.inv(M).T)[:, :3].ravel()); o.data.update()
print('TAILWARP', json.dumps(R), flush=True)
if REP: json.dump(R, open(REP, 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
