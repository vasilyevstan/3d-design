"""Boot skin (REVIEW.md Steps 184-186): the boot end, both rear quarters and the lid's rear face get one clean new skin
over the old body.

    Blender -b IN.blend --python-exit-code 1 -P scripts/bootskin.py -- build OUT.blend [a|s185|s184|ctl_none] [--report OUT.json]

Needs scipy and scikit-image in Blender's Python: set ANTARES_BPYLIB to a directory made once with
    <Blender's python3> -m pip install --target DIR --no-deps scipy scikit-image lazy_loader

Target solid T: the deck between the lid shut lines; on each rear quarter a convex rolled shoulder (Step 185, round 21
R67) that leaves the deck tangent at U (|y| 23.4, z 32.4-32.55 over x 50-60, falling to 30.8 at x 72) and turns down as
one cubic into a crisp crease C at lamp-top height (z 27.4, radius 0.26, entry slope -3.2); a straight flank from the skin
at z 24 to C; and a rear face x <= x_r(|y|) whose straight hip runs from the lid corner (70.6, 21.5, 31.1) over the knee
(70.5, 23.4, 31.0) to the lamp's outer top corner (69.8, 25.6, 27.6). Variant s184 is Step 184's flat shoulder facet
(chord U-C, about 52 deg) with the sky lobe in the paint. The old body had a 4-10 mm chamfer there (rear face at z 31:
x 66.3 at |y| 23, 60.8 at |y| 24). The deck is the old deck, fitted per |y| column by one quadratic aft of x 60, so the
lid's rear edge is T's own 1.0 mm rounding and runs straight across. Step 186 (variant a): aft of x 68 the deck runs on
straight at its own slope (deck_lin) instead of the quadratic's droop, and the centre rounding of the rear edge is 0.35 mm
(rH_in), so the lid ends in a crisp edge over a taller rear face; tailwarp.py then sets its height and position.
Variant s185 is Step 185.
Field F = (1 - w) D_old + w D_T on a 0.1 mm grid per side (|y| 0-29.5); the patch is its zero level (marching cubes) where
w > w_min, with shading normals from grad F. w is 1 on the quarters, the hips and the whole rear face of the lid; it fades
to the old body over x 45.5-54 on the shoulder, over |y| 13-18.5 and x 62-68 on the deck and over z 23.6-24.4 on the
flank, and the patch is cut at the lamp tops. Where w is small the patch takes the old skin's own shading normals
(nblend) and the old skin is sunk under it gradually (sink_k), so the hand-off shows no ridge and no outline on the lid.
The old skin under the patch is removed; under its fading edges it is sunk below F (at most 0.5 mm). The lid shut-line
strips are laid straight in plan (|y| from 20.74 at x 54 to 20.7 at x 70, Step 189; 21.4 before) and onto the new surface. Variant ctl_none is the no-op
control. Run after finish5.py and before paint2.py; Step 186 runs tailwarp.py after paint2.py.
"""
import json, math, os, sys
if os.environ.get('ANTARES_BPYLIB'):
    sys.path.insert(0, os.environ['ANTARES_BPYLIB'])
import bpy
import numpy as np
import mathutils
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from skimage.measure import find_contours
import bmesh
from skimage.measure import marching_cubes

CFG = dict(
    tx=[44, 50, 55, 60, 65, 68, 72], zU=[32.4, 32.4, 32.2, 31.8, 31.4, 31.15, 30.8], yC=[27.2, 27.2, 27.2, 26.9, 26.3, 25.5, 24.9],
    yU=23.4, zC=27.4, z_foot=24.0, y_deck=19.0, rU=0.72, rC=0.26, rH=1.0,
    xr_y=[0, 15, 19, 21.5, 23.4, 25.6, 28.0], xr_x=[72.25, 71.8, 71.1, 70.6, 70.5, 69.8, 69.0],
    xs0=54.0, ys1=21.4, h=0.1, box=(43.0, 74.5, 0.0, 29.5, 22.5, 35.5), wr=(66.0, 68.0), lf_xr=(66.6, 67.4),
    wx=(48.6, 53.0), wy=(14.5, 17.5), wz=(23.6, 24.4), pin=(0.02, 0.15), zl_lamp=27.27, xl=(66.15, 66.4), fin_dot=0.3, lf_x=(64.5, 66.2), lf_z=(27.25, 27.75), zl_trim=27.62, dt_cut=(1.2, 2.2), w_min=0.03, sink=0.25,
    outer_dot=0.25, lift=0.05, lobe=(42.0, 72.5, 0.40), lobe_bins=64, lobe_x=(48.6, 58.0), lean=-0.2, z_lean=28.6, rH_in=1.0, xs_line=48.6, roll=None, sink_k=2.0, nblend=0.0, line_hw=0.13, sink0=0.03, band=1.2, sur=(0.3, 2.5), sink_cap=0.5, cover_w=0.5,
    lines=['seam_core', 'shut_gap'], lamps=['tail_lamp_p1_lens', 'tail_panel_p1_lens', 'tail_lamp_side_trim'])
S185 = dict(roll=(1.0, 3.2), zU=[32.4, 32.4, 32.55, 32.40, 32.06, 31.56, 30.8], lobe=(42.0, 72.5, 0.0), wx=(45.5, 54.0), w_min=0.005,
            wr=(62.0, 68.0), wy=(13.0, 18.5), sink_k=6.0, nblend=0.35)
S186 = dict(S185, rH_in=0.35, deck_lin=68.0)
S189 = dict(S186, ys1_line=20.7)
VARIANTS = {'a': S189, 's186': S186, 's185': S185, 's184': {}, 'ctl_none': dict(off=True)}


def sstep(a, b, v):
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def arr(me, coll, attr, n, k=3, dt=np.float64):
    a = np.zeros(n * k, dt); getattr(me, coll).foreach_get(attr, a); return a.reshape(-1, k) if k > 1 else a


def rnd_int(a, b, r):
    return np.minimum(-r, np.maximum(a, b)) + np.hypot(np.maximum(r + a, 0), np.maximum(r + b, 0))


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    rep = a[a.index('--report') + 1] if '--report' in a else None
    a = [x for i, x in enumerate(a) if x != '--report' and (i == 0 or a[i - 1] != '--report')]
    out = a[1]; var = a[2] if len(a) > 2 else 'a'
    C = dict(CFG); C.update(VARIANTS[var]); R = {'variant': var}
    if C.get('off'):
        bpy.ops.wm.save_as_mainfile(filepath=out); print('BOOTSKIN off'); return
    body = bpy.data.objects['body']; me = body.data
    co = arr(me, 'vertices', 'co', len(me.vertices)); nv = arr(me, 'vertices', 'normal', len(me.vertices))
    if C['nblend'] > 0:   # the old skin's rendered normals per vertex, for the patch's hand-off shading
        cnl = arr(me, 'corner_normals', 'vector', len(me.loops)); lvi = arr(me, 'loops', 'vertex_index', len(me.loops), k=1, dt=np.int64)
        ncv = np.zeros((len(me.vertices), 3)); np.add.at(ncv, lvi, cnl); ncv /= np.maximum(np.linalg.norm(ncv, axis=1), 1e-9)[:, None]
    me.calc_loop_triangles(); tri = arr(me, 'loop_triangles', 'vertices', len(me.loop_triangles), dt=np.int64)
    zb = (co[:, 0] > 38) & (co[:, 2] > 22.0)
    bvh = BVHTree.FromPolygons(co.tolist(), tri[zb[tri].all(1)].tolist())
    # deck height S(x,|y|) for |y| <= y_deck (rays from above, both sides averaged), and its smoothed edge s_d(x)
    hx = 0.2; xs = np.arange(40.0, 76.0 + hx, hx); ys = np.arange(0, C['y_deck'] + 0.25, 0.25)
    S = np.full((len(xs), len(ys)), np.nan)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            v = [h[0].z for h in (bvh.ray_cast(mathutils.Vector((x, sy * y, 80)), mathutils.Vector((0, 0, -1))) for sy in (1, -1)) if h[0] is not None]
            if v: S[i, j] = np.mean(v)
    # the deck is one smooth quadratic per |y| column aft of x 60 (the old rear-edge rounding and its ripples stay out of T)
    fq = (xs >= 58.0) & (xs <= 68.0); bl_ = sstep(58.0, 60.0, xs)
    for j in range(len(ys)):
        ok = fq & ~np.isnan(S[:, j])
        if ok.sum() > 10:
            S[:, j] = np.where(bl_ > 0, (1 - bl_) * np.nan_to_num(S[:, j]) + bl_ * np.polyval(np.polyfit(xs[ok], S[ok, j], 2), xs), S[:, j])
    if C.get('deck_lin'):   # Step 186: the deck runs straight (its own slope at x_l) into the rear edge instead of the quadratic's droop
        xl = float(C['deck_lin']); il = int(round((xl - xs[0]) / hx)); m = xs > xl; R['deck_lin'] = {}
        for j in range(len(ys)):
            if np.isnan(S[il - 2:il + 1, j]).any(): continue
            sl = (S[il, j] - S[il - 2, j]) / (2 * hx); old = S[m, j].copy()
            S[m, j] = S[il, j] + sl * (xs[m] - xl)
            if j % 8 == 0: R['deck_lin'][str(ys[j])] = {'slope': round(float(sl), 3), 'lift_x72': round(float(np.interp(72.0, xs[m], S[m, j] - old)), 3)}
    s_d = S[:, -1].copy(); ok = ~np.isnan(s_d); s_d = np.interp(xs, xs[ok], s_d[ok])
    kk = np.exp(-0.5 * (np.arange(-8, 9) * hx / 0.5) ** 2); kk /= kk.sum()
    s_d = np.convolve(np.pad(s_d, 8, mode='edge'), kk, mode='valid')
    for j in range(len(ys)):
        S[:, j] = np.where(np.isnan(S[:, j]), s_d, S[:, j])
    y24 = np.array([(lambda h: h[0].y if h[0] is not None else np.nan)(bvh.ray_cast(mathutils.Vector((x, 60, C['z_foot'])), mathutils.Vector((0, -1, 0)))) for x in xs])
    ok = ~np.isnan(y24); y24 = np.interp(xs, xs[ok], y24[ok])
    TX = np.array(C['tx']); XR = np.array(C['xr_y'])
    fzU = PchipInterpolator(TX, C['zU'], extrapolate=True); fyC = PchipInterpolator(TX, C['yC'], extrapolate=True)
    fxr = PchipInterpolator(XR, C['xr_x'], extrapolate=True)
    zU_ = lambda x: fzU(np.clip(x, TX[0], TX[-1])); yC_ = lambda x: fyC(np.clip(x, TX[0], TX[-1])); xr_ = lambda ay: fxr(np.clip(ay, XR[0], XR[-1]))

    def ztop(x, ay):
        fx = np.clip((x - xs[0]) / hx, 0, len(xs) - 1.001); i = fx.astype(int); u = fx - i
        fy = np.clip(ay / 0.25, 0, len(ys) - 1.001); j = fy.astype(int); v = fy - j
        sin = S[i, j] * (1 - u) * (1 - v) + S[i + 1, j] * u * (1 - v) + S[i, j + 1] * (1 - u) * v + S[i + 1, j + 1] * u * v
        sd0 = s_d[i] * (1 - u) + s_d[i + 1] * u
        t = (ay - C['y_deck']) / (C['yU'] - C['y_deck'])
        return np.where(ay <= C['y_deck'], sin, sd0 + (zU_(x) - sd0) * t)

    def sdf_T(x, ay, z):
        d1 = z - ztop(x, ay)
        uy, uz = C['yU'], zU_(x); cy, cz = yC_(x), C['zC']
        ny, nz = uz - cz, cy - uy; nn = np.hypot(ny, nz); d2 = (ny * (ay - uy) + nz * (z - uz)) / nn
        fy0 = np.interp(x, xs, y24); fz0 = C['z_foot']
        my, mz = cz - fz0, -(cy - fy0); mm = np.hypot(my, mz); d3 = (my * (ay - fy0) + mz * (z - fz0)) / mm
        d4 = x - xr_(ay) - C['lean'] * (z - C['z_lean']) * (1 - sstep(17.0, 21.0, ay))
        rH = C['rH_in'] + (C['rH'] - C['rH_in']) * sstep(15.0, 19.5, ay)
        if C['roll']:   # convex shoulder: one cubic from U (tangent to the deck) into the crease at slope -end_slope
            amount, end_slope = C['roll']; wid = cy - uy; drop = uz - cz; t = (ay - uy) / wid
            slope0 = np.maximum(0, (ztop(x, np.zeros_like(ay) + uy - .05) - uz) / .05)
            m0 = np.clip(slope0 * wid / drop, 0, .35); m1 = np.clip(end_slope * wid / drop, 1.65, 2.90 - 2 * m0)
            a2 = 3 - 2 * m0 - m1; a3 = 1 - m0 - a2; tt = np.clip(t, 0, 1)
            eta = m0 * tt + a2 * tt ** 2 + a3 * tt ** 3 + m1 * np.maximum(t - 1, 0); der = m0 + 2 * a2 * tt + 3 * a3 * tt ** 2
            q = amount * eta + (1 - amount) * t; slope = drop / wid * (amount * der + (1 - amount))
            roll = (z - (uz - drop * q)) / np.hypot(1, slope)
            upper = np.where(t < 0, d1, roll) if amount >= 1 else rnd_int(d1, roll, C['rU'])
            return rnd_int(rnd_int(upper, d3, C['rC']), d4, rH)
        return rnd_int(rnd_int(rnd_int(d1, d2, C['rU']), d3, C['rC']), d4, rH)

    # outer skin of the zone (normals agree with T's outward gradient), grooves excluded
    lines = [bpy.data.objects[n] for n in C['lines'] if n in bpy.data.objects]
    lpts = np.vstack([arr(o.data, 'vertices', 'co', len(o.data.vertices)) for o in lines])
    lpts = lpts[(lpts[:, 0] > 40) & (lpts[:, 2] > 26)]
    zone = (co[:, 0] > C['box'][0] - 3) & (np.abs(co[:, 1]) > C['box'][2] - 3) & (co[:, 2] > C['box'][4] - 2)
    zi = np.nonzero(zone)[0]; p = co[zi]
    e = 0.02; f0 = sdf_T(p[:, 0], np.abs(p[:, 1]), p[:, 2])
    g = np.stack([(sdf_T(p[:, 0] + e * (k == 0), np.abs(p[:, 1] + e * (k == 1)), p[:, 2] + e * (k == 2)) - f0) / e for k in range(3)], 1)
    g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
    dln = cKDTree(lpts).query(p)[0]
    outer = ((nv[zi] * g).sum(1) > C['outer_dot']) | ((dln < 0.6) & ((nv[zi] * g).sum(1) > -0.3))
    op, on = p[outer], nv[zi][outer]
    on_r = ncv[zi][outer] if C['nblend'] > 0 else None
    kd_o = cKDTree(op); R['outer_pts'] = int(len(op))
    okeep = np.zeros(len(co), bool); okeep[zi[outer]] = True
    otri = tri[okeep[tri].all(1)]
    bvh_o = BVHTree.FromPolygons(co.tolist(), otri.tolist()); R['outer_tris'] = int(len(otri))
    so = bpy.data.objects.get('rear surround')
    sp = arr(so.data, 'vertices', 'co', len(so.data.vertices)) if so else np.zeros((1, 3)) + 999
    kd_s = cKDTree(sp[(sp[:, 0] > 40) & (sp[:, 2] < 36)])
    lamp = np.vstack([arr(bpy.data.objects[n].data, 'vertices', 'co', len(bpy.data.objects[n].data.vertices)) for n in C['lamps'] if n in bpy.data.objects])
    kd_l = cKDTree(lamp[lamp[:, 2] > 18.5])
    h = C['h']; x0, x1, y0, y1, z0, z1 = C['box']
    gx = np.arange(x0, x1 + h / 2, h); gy = np.arange(y0, y1 + h / 2, h); gz = np.arange(z0, z1 + h / 2, h)
    patches = []; Fs = {}

    def fields(P, sg):
        ay = np.abs(P[:, 1])
        dT = sdf_T(P[:, 0], ay, P[:, 2])
        dd, ii = kd_o.query(P, k=1)
        dO = ((P - op[ii]) * on[ii]).sum(1)
        dO = np.where(dd > 0.6, np.sign(dO) * np.maximum(np.abs(dO), dd), dO)
        bi = np.nonzero(np.abs(dO) < C['band'])[0]
        fn = bvh_o.find_nearest; ex = np.empty(len(bi))
        for k_, pp in enumerate(P[bi].tolist()):
            q_, n_, _, d_ = fn(pp)
            ex[k_] = d_ if (pp[0] - q_[0]) * n_[0] + (pp[1] - q_[1]) * n_[1] + (pp[2] - q_[2]) * n_[2] >= 0 else -d_
        dO[bi] = ex
        zl = C['zl_lamp'] + (C['zl_trim'] - C['zl_lamp']) * (1 - sstep(17.6, 18.2, ay))
        zlo = C['wz'][0] + (zl - 0.6 - C['wz'][0]) * sstep(*C['xl'], P[:, 0])
        zhi = C['wz'][1] + (zl - 0.3 - C['wz'][1]) * sstep(*C['xl'], P[:, 0])
        wyr = np.maximum(sstep(*C['wy'], ay), sstep(*C['wr'], P[:, 0]))
        w = sstep(*C['wx'], P[:, 0]) * wyr * sstep(zlo, zhi, P[:, 2]) * (1 - sstep(*C['dt_cut'], dT))
        dl = kd_l.query(P, distance_upper_bound=C['pin'][1] + 0.1)[0]; dl[~np.isfinite(dl)] = 9
        w *= sstep(*C['pin'], dl)
        lf = 1 - sstep(*C['lf_x'], P[:, 0]) * (1 - sstep(*C['lf_z'], P[:, 2])) * (1 - sstep(*C['lf_xr'], P[:, 0]) * (1 - sstep(23.0, 24.5, ay)))
        w *= lf
        ds = kd_s.query(P, distance_upper_bound=C['sur'][1] + 0.1)[0]; ds[~np.isfinite(ds)] = 9
        w *= sstep(*C['sur'], ds)
        return dT, dO, w

    for sg in (1, -1):
        X, Y, Z = np.meshgrid(gx, sg * gy, gz, indexing='ij'); P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1); del X, Y, Z
        parts_ = [fields(P[i_:i_ + 2000000], sg) for i_ in range(0, len(P), 2000000)]; del P
        dT, dO, w = (np.concatenate([p_[k_] for p_ in parts_]) for k_ in range(3)); del parts_; sh = (len(gx), len(gy), len(gz))
        W = w.reshape(sh)
        F = ((1 - w) * dO + w * dT).reshape(sh)
        Fs[sg] = (F, W)
        vv, ff, _, _ = marching_cubes(F, 0.0, spacing=(h, h, h))
        vv = vv + np.array([x0, y0, z0]); vv[:, 1] *= sg
        if sg < 0: ff = ff[:, ::-1]
        idx = (vv - np.array([x0, y0 * sg, z0])) / h; idx[:, 1] *= sg
        wv = map_coordinates(W, idx.T, order=1)
        keep = (wv[ff] > C['w_min']).all(1)
        gF0 = np.stack([map_coordinates(np.gradient(F, axis=k), idx.T, order=1) for k in range(3)], 1); gF0[:, 1] *= sg
        gF0 /= np.maximum(np.linalg.norm(gF0, axis=1), 1e-9)[:, None]
        fn0 = np.cross(vv[ff[:, 1]] - vv[ff[:, 0]], vv[ff[:, 2]] - vv[ff[:, 0]]); fn0 /= np.maximum(np.linalg.norm(fn0, axis=1), 1e-12)[:, None]
        al = np.abs((fn0 * gF0[ff].mean(1)).sum(1)); keep &= al > C['fin_dot']; R['fins_%+d' % sg] = int((al <= C['fin_dot']).sum())
        cen = vv[ff].mean(1); acy = np.abs(cen[:, 1])
        zl_c = C['zl_lamp'] + (C['zl_trim'] - C['zl_lamp']) * (acy < 18.0)
        keep &= ~((cen[:, 0] > C['xl'][0]) & (cen[:, 2] < zl_c))
        ff = ff[keep]
        nf = len(ff); A_ = coo_matrix((np.ones(nf * 3), (np.repeat(np.arange(nf), 3), ff.ravel())), shape=(nf, len(vv))).tocsr()
        ncomp, lab = connected_components(A_ @ A_.T, directed=False)
        big = np.bincount(lab).argmax(); R['islands_%+d' % sg] = int(ncomp - 1); ff = ff[lab == big]
        used = np.unique(ff); remap = -np.ones(len(vv), np.int64); remap[used] = np.arange(len(used))
        vv = vv[used]; ff = remap[ff]; idx = idx[used]
        gF = np.stack([map_coordinates(np.gradient(F, axis=k), idx.T, order=1) for k in range(3)], 1); gF[:, 1] *= sg
        nrm = gF / np.maximum(np.linalg.norm(gF, axis=1), 1e-9)[:, None]
        if C['nblend'] > 0:
            sb = sstep(0.0, C['nblend'], map_coordinates(W, idx.T, order=1))[:, None]
            nrm = (1 - sb) * on_r[kd_o.query(vv)[1]] + sb * nrm; nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
        fn = np.cross(vv[ff[:, 1]] - vv[ff[:, 0]], vv[ff[:, 2]] - vv[ff[:, 0]])
        if (fn * nrm[ff].mean(1)).sum(1).mean() < 0: ff = ff[:, ::-1]
        patches.append((vv, ff, nrm)); R['faces_%+d' % sg] = int(len(ff))

    def sample(Pq, what):
        res = np.zeros(len(Pq)); gres = np.zeros((len(Pq), 3))
        for sg in (1, -1):
            m = (np.sign(Pq[:, 1]) == sg) | ((Pq[:, 1] == 0) & (sg == 1))
            if not m.any(): continue
            F, W = Fs[sg]; idx = ((Pq[m] - np.array([x0, y0 * sg, z0])) / h); idx[:, 1] *= sg
            inb = (idx >= 0).all(1) & (idx[:, 0] < F.shape[0] - 1) & (idx[:, 1] < F.shape[1] - 1) & (idx[:, 2] < F.shape[2] - 1)
            src = F if what == 'F' else W
            v = np.where(inb, map_coordinates(src, idx.T, order=1, mode='nearest'), 0.0 if what == 'W' else 9.0)
            res[m] = v
            if what == 'F':
                gg = np.stack([map_coordinates(np.gradient(F, axis=k), idx.T, order=1, mode='nearest') for k in range(3)], 1); gg[:, 1] *= sg
                gres[m] = gg
        return res, gres

    # sink the old skin under the patch
    inz = (co[:, 0] > x0) & (co[:, 0] < x1) & (np.abs(co[:, 1]) > y0) & (np.abs(co[:, 1]) < y1) & (co[:, 2] > z0) & (co[:, 2] < z1)
    vi = np.nonzero(inz)[0]; q = co[vi].copy()
    Wq = sample(q, 'W')[0]; need = np.where(Wq > C['w_min'], C['sink0'] * sstep(C['w_min'], C['sink_k'] * C['w_min'], Wq) + C['sink'] * sstep(0.0, 0.2, Wq), 0.0)
    moved = np.zeros(len(vi), bool)
    for it in range(3):
        Fq, gq = sample(q, 'F'); gn = gq / np.maximum(np.linalg.norm(gq, axis=1), 1e-9)[:, None]
        d = Fq + need; m = (need > 0) & (d > 0)
        q[m] -= gn[m] * d[m][:, None]; moved |= m
    dq = q - co[vi]; ln = np.linalg.norm(dq, axis=1); q = co[vi] + dq * np.minimum(1.0, C['sink_cap'] / np.maximum(ln, 1e-9))[:, None]
    co2 = co.copy(); co2[vi] = q; me.vertices.foreach_set('co', co2.ravel()); me.update()
    R['sunk'] = int(moved.sum()); R['sink_max'] = float(np.linalg.norm(co2 - co, axis=1).max())
    # where the patch fully covers it, the old skin is removed (no z-fighting, no old crumple poking through)
    Fq = sample(q, 'F')[0]; zl_v = C['zl_lamp'] + (C['zl_trim'] - C['zl_lamp']) * (np.abs(q[:, 1]) < 18.0)
    cov = (Wq > C['cover_w']) & (Fq > -3.0) & ~((q[:, 0] > C['xl'][0]) & (q[:, 2] < zl_v + 0.15))
    flag = np.zeros(len(co), bool); flag[vi[cov]] = True
    cv = arr(me, 'loops', 'vertex_index', len(me.loops), k=1, dt=np.int64); ls_ = arr(me, 'polygons', 'loop_start', len(me.polygons), k=1, dt=np.int64)
    allf = np.logical_and.reduceat(flag[cv], ls_)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    dead = [bm.faces[i] for i in np.nonzero(allf)[0]]
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY'); bm.to_mesh(me); bm.free(); me.update()
    R['covered_faces_removed'] = len(dead)
    # old lid shut-line pieces under the patch are removed; a new dark ribbon runs on the new surface
    for o in lines:
        lm = o.data; lc = arr(lm, 'vertices', 'co', len(lm.vertices)); act = sample(lc, 'W')[0] > 0.5 * C['w_min']
        act &= (lc[:, 0] > C['xs_line']) & (np.abs(lc[:, 1]) > C['wy'][0])
        bm = bmesh.new(); bm.from_mesh(lm); bm.verts.ensure_lookup_table()
        dead = [f for f in bm.faces if any(act[v.index] for v in f.verts)]
        bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(lm); bm.free(); lm.update()
        R['deleted_' + o.name] = len(dead)
    RV, RF = [], []
    for sg in (1, -1):
        xa, xb = C['xs_line'], 72.8; ya, yb = 20.74, C.get('ys1_line') or C['ys1']
        d2 = np.array([16.0, yb - ya]); d2 /= np.linalg.norm(d2)
        p0 = np.array([C['xs0'], ya]); s0 = (xa - C['xs0']) / d2[0]; s1 = (xb - C['xs0']) / d2[0]
        ss = np.arange(s0, s1, 0.02); zz = np.arange(27.3, 34.5, 0.02)
        SS, ZZ = np.meshgrid(ss, zz, indexing='ij')
        xy = p0[None] + SS.ravel()[:, None] * d2[None]
        yy = np.where(xy[:, 0] < C['xs0'], np.interp(xy[:, 0], [48.0, 54.0], [20.98, 20.74]), xy[:, 1])
        Pq = np.stack([xy[:, 0], sg * yy, ZZ.ravel()], 1)
        Fq = sample(Pq, 'F')[0].reshape(SS.shape)
        cs = max(find_contours(Fq, 0.0), key=len)
        cpt = np.stack([np.interp(cs[:, 0], np.arange(len(ss)), ss), np.interp(cs[:, 1], np.arange(len(zz)), zz)], 1)
        xy_ = p0[None] + cpt[:, :1] * d2[None]
        yy_ = np.where(xy_[:, 0] < C['xs0'], np.interp(xy_[:, 0], [48.0, 54.0], [20.98, 20.74]), xy_[:, 1])
        pts = np.stack([xy_[:, 0], sg * yy_, cpt[:, 1]], 1)
        pts = pts[(pts[:, 2] > C['zC'] + 0.08) & (pts[:, 0] >= xa - 0.3)]
        if pts[0, 0] > pts[-1, 0]: pts = pts[::-1]
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        su = np.arange(0, seg[-1], 0.05); pts = np.stack([np.interp(su, seg, pts[:, k]) for k in range(3)], 1)
        Fp, gp = sample(pts, 'F'); nn_ = gp / np.maximum(np.linalg.norm(gp, axis=1), 1e-9)[:, None]
        tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
        bn = np.cross(tg, nn_); bn /= np.maximum(np.linalg.norm(bn, axis=1), 1e-9)[:, None]
        base = len(RV) and sum(len(v) for v in RV)
        L = pts + nn_ * C['lift'] + bn * C['line_hw']; Rr = pts + nn_ * C['lift'] - bn * C['line_hw']
        RV.append(np.vstack([L, Rr])); n_ = len(pts)
        RF += [[base + k, base + k + 1, base + n_ + k + 1, base + n_ + k] for k in range(n_ - 1)]
        R['line_len_%+d' % sg] = float(seg[-1]); R['line_x_%+d' % sg] = [float(pts[0, 0]), float(pts[-1, 0]), float(pts[-1, 2])]
    rm = bpy.data.meshes.new('boot_shut'); rm.from_pydata(np.vstack(RV).tolist(), [], RF); rm.update()
    sgm = bpy.data.objects['shut_gap'].data.materials
    rm.materials.append(sgm.get('Shut gap') if hasattr(sgm, 'get') else next(m for m in sgm if m and m.name == 'Shut gap'))
    ro = bpy.data.objects.new('boot_shut', rm)
    for c in body.users_collection: c.objects.link(ro)
    # the patch object: body paint, shading from grad F
    mat = next(m for m in me.materials if m and m.name == 'Matte')
    V = np.vstack([p_[0] for p_ in patches]); off = np.cumsum([0] + [len(p_[0]) for p_ in patches])[:-1]
    Fc = np.vstack([p_[1] + o_ for p_, o_ in zip(patches, off)]); N = np.vstack([p_[2] for p_ in patches])
    pm = bpy.data.meshes.new('boot_skin'); pm.from_pydata(V.tolist(), [], Fc.tolist()); pm.update()
    nb = C['lobe_bins']
    for k in range(nb):
        bm_ = bpy.data.materials.get('Matte boot %d' % k) or mat.copy(); bm_.name = 'Matte boot %d' % k
        bm_['paint2_gain'] = 1.0; t_ = k / (nb - 1); bm_['paint2_lobe'] = [C['lobe'][0], C['lobe'][1], C['lobe'][2] * t_ * t_ * (3 - 2 * t_)]
        pm.materials.append(bm_)
    pm.polygons.foreach_set('use_smooth', np.ones(len(pm.polygons), bool))
    fx = V[Fc].mean(1)[:, 0]
    mi = np.clip(((fx - C['lobe_x'][0]) / (C['lobe_x'][1] - C['lobe_x'][0]) * nb).astype(int), 0, nb - 1)
    yl = np.interp(fx, [48.0, 54.0, 72.8], [20.98, 20.74, 20.74 + (C['ys1'] - 20.74) * 18.8 / 16.0])
    mi[np.abs(V[Fc].mean(1)[:, 1]) < yl - 0.05] = 0     # the lid inside the shut lines keeps the plain paint; the lobe is for the quarter facets
    pm.polygons.foreach_set('material_index', mi)
    pm.normals_split_custom_set_from_vertices(N.tolist())
    po = bpy.data.objects.new('boot_skin', pm)
    for c in body.users_collection: c.objects.link(po)
    po.matrix_world = body.matrix_world
    R['patch_verts'] = int(len(V)); R['patch_faces'] = int(len(Fc))
    bpy.ops.wm.save_as_mainfile(filepath=out)
    if rep: json.dump(R, open(rep, 'w'), indent=1)
    print('BOOTSKIN', json.dumps(R))


main()
