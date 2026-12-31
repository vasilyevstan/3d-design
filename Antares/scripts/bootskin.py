"""Boot skin (REVIEW.md Steps 184-186, 189 and 190): the boot end, both rear quarters and the lid's rear face get one clean new skin
over the old body.

    Blender -b IN.blend --python-exit-code 1 -P scripts/bootskin.py -- build OUT.blend [a|s189|f0|s186|s185|s184|ctl_none] [--report OUT.json]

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
Step 190 (variant a; s189 rebuilds Step 189): the patch covers the whole deck aft of x 50.5-53 (wy_x); the deck is fitted
(deck_fit) with its rear edge levelled per |y| column (edge_face, edge_corr) and the old shut-line groove left out
(groove_fill, its coefficients smoothed along x, groove_sigma); ahead of x 52-57 the deck is f0's and ahead of x 50.5-53
Step 189's own (x_fade, T_x0), so nothing ahead of x 50.5 changes. The lid's rear-face rounding grows from rH_in at the
centre to rH outboard (rH_in_out), and outboard of the shut line the rear corner's round grows by 0.85 mm over |y|
22.6-23.9 (rH_corner) so the corner rolls down towards the lamp. tailwarp.py levels the edge lane by lane and lidroll.py
then sets the lid's outer band and the rear corner.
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
F1 = dict(S189, deck_fit=dict(x=(47.0, 67.5), deg=(6, 4), x_apply=68.2), shelf_blend=1.5, wy=(-2.0, -1.0))
F0 = dict(S189, shelf_blend=1.5)
E2 = dict(S189, deck_fit=dict(x=(50.5, 68.0), deg=(6, 4), x_apply=68.2), shelf_blend=0.8, wy=(-2.0, -1.0), y_deck=21.5,
          edge_face=(1.0, 12.0), rH_y=(20.7, 23.0))
E3 = dict(E2, deck_fit=dict(x=(50.5, 68.0), deg=(6, 4), x_apply=68.2, keep_centre=True),
          edge_corr=([-0.07691145, 0.79215143, -0.76487107, 0.28790767], 20.7))
E4 = dict(E3, deck_fit=dict(x=(52.0, 68.0), deg=(6, 4), x_apply=68.2, keep_centre='visible', x_blend=(54.0, 56.0)))
E5 = dict(E4, x_fade=dict(base='s189', x=(53.0, 59.0)))
E6 = dict(E4, x_fade=dict(base='s189', x=(52.5, 56.0)))
E7 = dict(E4, groove_fill=(15.0, 44.0, 58.0, 0.015))
E9 = dict(E7, x_fade=dict(base='s189', x=(52.0, 55.5)))
E10 = dict(E9, zU_follow=(52.0, 55.0, 66.0, 68.0))
E11 = dict(E7, x_fade=dict(base='f0', x=(53.0, 59.0)))
E12 = dict(E11, zU_follow=(48.0, 56.0, 66.0, 68.0))
E13 = dict(E11, hip_drop=([20.5, 21.0, 21.5, 22.0, 22.5, 23.0, 23.5, 24.0, 24.5, 25.0, 25.5], [0.0, 0.01, 0.03, 0.17, 0.29, 0.41, 0.53, 0.50, 0.31, 0.10, 0.0], (53.5, 58.0, 62.0, 67.5)))
F2 = dict(E11, wy=(13.0, 18.5), wy_x=(50.5, 53.0), groove_sigma=7.5, x_fade=dict(base='f0', x=(52.0, 57.0), base0='s189', x0=(50.5, 53.0)))
F10G = dict(F2, rH_in_out=(0.10, 18.0, 19.5), hip_roll=dict(mode='ramp0', K=-0.004, k=0.03, lift=0.12, m=(50.5, 57.0, 66.11, 68.36), b=(18.5, 20.75, 25.0, 25.75), fit=(15.0, 19.0)))
F10H = dict(F10G, hip_roll=dict(F10G['hip_roll'], lift=0.1854))
F10I = dict(F10H, T_x0=dict(base='s189', x=(50.5, 53.0)))
F10F = dict(F2, rH_in_out=(0.10, 18.0, 19.5), hip_roll=dict(K=-0.003, k=0.25, m=(50.5, 57.0, 65.5, 67.5), b=(18.5, 20.75, 25.0, 25.75), fit=(15.0, 19.0)))
F10LB = dict({k_: v_ for k_, v_ in F10I.items() if k_ != 'hip_roll'}, rH_corner=(0.85, 22.6, 23.9))
VARIANTS = {'a': F10LB, 'f10i': F10I, 'f10h': F10H, 'f10g': F10G, 'f10f': F10F, 'f2': F2, 'e13': E13, 'e12': E12, 'e11': E11, 'e10': E10, 'e9': E9, 'e7': E7, 'e6': E6, 'e5': E5, 'e4': E4, 'e3': E3, 'e2': E2, 'f1': F1, 'f0': F0, 's189': S189, 's186': S186, 's185': S185, 's184': {}, 'ctl_none': dict(off=True)}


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
    def make_deck(C):
        # deck height S(x,|y|) for |y| <= y_deck (rays from above, both sides averaged), and its smoothed edge s_d(x)
        hx = 0.2; xs = np.arange(40.0, 76.0 + hx, hx); ys = np.arange(0, C['y_deck'] + 0.25, 0.25)
        S = np.full((len(xs), len(ys)), np.nan)
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                v = [h[0].z for h in (bvh.ray_cast(mathutils.Vector((x, sy * y, 80)), mathutils.Vector((0, 0, -1))) for sy in (1, -1)) if h[0] is not None]
                if v: S[i, j] = np.mean(v)
        S_raw = S.copy()
        if C.get('groove_fill'):   # C10e7: the old shut-line groove is not copied into T (robust quadratic per x row, dips lifted onto it)
            gy0, gx0, gx1, tol = C['groove_fill']; mj = ys >= gy0; nf = 0; yy = ys[mj]
            rows = np.nonzero((xs >= gx0) & (xs <= gx1))[0]; cf = np.full((len(rows), 3), np.nan)
            for r_, i in enumerate(rows):
                z = S[i, mj]; ok = ~np.isnan(z)
                if ok.sum() < 8: continue
                keep = ok.copy()
                for _ in range(4):
                    c2 = np.polyfit(yy[keep], z[keep], 2); f = np.polyval(c2, yy); keep = ok & (z > f - tol)
                cf[r_] = c2
            if C.get('groove_sigma'):   # Step 190 (LEAD11 item 2): the fill's quadratic coefficients smoothed along x
                gk = np.exp(-0.5 * (np.arange(-30, 31) / C['groove_sigma']) ** 2); gk /= gk.sum(); okr = ~np.isnan(cf[:, 0])
                for c_ in range(3):
                    v_ = np.interp(np.arange(len(rows)), np.nonzero(okr)[0], cf[okr, c_])
                    cf[:, c_] = np.convolve(np.pad(v_, 30, mode='edge'), gk, mode='valid')
            for r_, i in enumerate(rows):
                z = S[i, mj]; ok = ~np.isnan(z)
                if np.isnan(cf[r_, 0]) or ok.sum() < 8: continue
                f = np.polyval(cf[r_], yy); low = ok & (z < f - tol); z[low] = f[low]; S[i, mj] = z; nf += int(low.sum())
            R['groove_fill'] = nf
        # the deck is one smooth quadratic per |y| column aft of x 60 (the old rear-edge rounding and its ripples stay out of T)
        fq = (xs >= 58.0) & (xs <= 68.0); bl_ = sstep(58.0, 60.0, xs)
        for j in range(len(ys)):
            ok = fq & ~np.isnan(S[:, j])
            if ok.sum() > 10:
                S[:, j] = np.where(bl_ > 0, (1 - bl_) * np.nan_to_num(S[:, j]) + bl_ * np.polyval(np.polyfit(xs[ok], S[ok, j], 2), xs), S[:, j])
        if C.get('deck_fit'):   # one fair deck: Chebyshev in x times an even polynomial in y, least squares on the old deck heights
            fx0, fx1 = C['deck_fit']['x']; dgx, dgy = C['deck_fit']['deg']
            XX, YY = np.meshgrid(xs, ys, indexing='ij')

            def basis(x, y):
                Tx = np.polynomial.chebyshev.chebvander((2 * x - fx0 - fx1) / (fx1 - fx0), dgx)
                Py = np.stack([(y / C['y_deck']) ** (2 * k) for k in range(dgy + 1)], -1)
                return (Tx[..., :, None] * Py[..., None, :]).reshape(*x.shape, -1)
            ok = ~np.isnan(S) & (XX >= fx0) & (XX <= fx1)
            coef = np.linalg.lstsq(basis(XX[ok], YY[ok]), S[ok], rcond=None)[0]
            Sf = basis(XX, YY) @ coef; res = S[ok] - Sf[ok]
            if C['deck_fit'].get('keep_centre'):   # the centre column keeps its own profile; every column takes the same per-x offset
                tc = S[:, 0]
                if C['deck_fit'].get('keep_centre') == 'visible':   # what Step 189 showed: the old body ahead of x 62, blended into T by x 68
                    W62 = sstep(62.0, 68.0, xs); tc = np.where(np.isnan(S_raw[:, 0]), S[:, 0], S_raw[:, 0] * (1 - W62) + S[:, 0] * W62)
                dc = tc - Sf[:, 0]; Sf = Sf + np.where(np.isnan(dc), 0.0, dc)[:, None]
            R['deck_fit'] = {'rms': round(float(np.sqrt((res ** 2).mean())), 4), 'max': round(float(np.abs(res).max()), 4), 'n': int(ok.sum())}
            xb0, xb1 = C['deck_fit'].get('x_blend', (fx0, fx0 + 2.0)); bx = sstep(xb0, xb1, XX) * (XX <= C['deck_fit']['x_apply'])
            S = np.where(bx > 0, bx * Sf + (1 - bx) * np.nan_to_num(S, nan=0.0), S)
        if C.get('deck_lin'):   # Step 186: the deck runs straight (its own slope at x_l) into the rear edge instead of the quadratic's droop
            xl = float(C['deck_lin']); il = int(round((xl - xs[0]) / hx)); m = xs > xl; R['deck_lin'] = {}
            for j in range(len(ys)):
                if np.isnan(S[il - 2:il + 1, j]).any(): continue
                sl = (S[il, j] - S[il - 2, j]) / (2 * hx); old = S[m, j].copy()
                S[m, j] = S[il, j] + sl * (xs[m] - xl)
                if j % 8 == 0: R['deck_lin'][str(ys[j])] = {'slope': round(float(sl), 3), 'lift_x72': round(float(np.interp(72.0, xs[m], S[m, j] - old)), 3)}
        if C.get('edge_face'):   # C10e2: equal deck height a fixed distance forward of the swept rear face, so the lid edge is level to the shut lines
            se, L = C['edge_face']; XR0 = np.array(C['xr_y']); fx_ = PchipInterpolator(XR0, C['xr_x'])
            xf = fx_(np.clip(ys, XR0[0], XR0[-1])) + C['lean'] * (31.7 - C['z_lean']) * (1 - sstep(17.0, 21.0, ys))
            ze = np.array([np.interp(xf[j] - se, xs[~np.isnan(S[:, j])], S[~np.isnan(S[:, j]), j]) for j in range(len(ys))])
            R['edge_face'] = {'z_ref': round(float(ze[0]), 4), 'dz': {str(ys[j]): round(float(ze[0] - ze[j]), 3) for j in range(0, len(ys), 4)}}
            for j in range(len(ys)):
                sv = xf[j] - se - xs
                phi = np.where(sv >= L, 0.0, np.where(sv >= 0, (1 - np.clip(sv, 0, L) / L) ** 3, 1 + 3 * (-sv) / L))
                corr = 0.0
                if C.get('edge_corr'):   # measured residual of the finished edge (z65 over |y|), fed back once
                    cc, yc = C['edge_corr']; v = min(ys[j], yc) / 20.0; corr = -sum(c_ * v ** (2 * (k + 1)) for k, c_ in enumerate(cc))
                S[:, j] = S[:, j] + (ze[0] - ze[j] + corr) * phi
            mx = (xs >= 54.0) & (xs <= 69.0); dS = np.diff(S[mx], axis=0) / hx
            R['deck_uphill_max'] = round(float(np.nanmax(dS)), 4)
        s_d = S[:, -1].copy(); ok = ~np.isnan(s_d); s_d = np.interp(xs, xs[ok], s_d[ok])
        kk = np.exp(-0.5 * (np.arange(-8, 9) * hx / 0.5) ** 2); kk /= kk.sum()
        s_d = np.convolve(np.pad(s_d, 8, mode='edge'), kk, mode='valid')
        for j in range(len(ys)):
            S[:, j] = np.where(np.isnan(S[:, j]), s_d, S[:, j])
        sl_d = (S[:, -1] - S[:, -5]) / (ys[-1] - ys[-5])
        y24 = np.array([(lambda h: h[0].y if h[0] is not None else np.nan)(bvh.ray_cast(mathutils.Vector((x, 60, C['z_foot'])), mathutils.Vector((0, -1, 0)))) for x in xs])
        ok = ~np.isnan(y24); y24 = np.interp(xs, xs[ok], y24[ok])
        TX = np.array(C['tx']); XR = np.array(C['xr_y'])
        fzU = PchipInterpolator(TX, C['zU'], extrapolate=True); fyC = PchipInterpolator(TX, C['yC'], extrapolate=True)
        fxr = PchipInterpolator(XR, C['xr_x'], extrapolate=True)
        zU_ = lambda x: fzU(np.clip(x, TX[0], TX[-1])); yC_ = lambda x: fyC(np.clip(x, TX[0], TX[-1])); xr_ = lambda ay: fxr(np.clip(ay, XR[0], XR[-1]))
        if C.get('zU_follow'):   # C10e10: the quarter shoulder no higher than the lid's outer deck edge (no trough outboard of the shut line)
            za0, za1, zb0, zb1 = C['zU_follow']; zU0_ = zU_
            zU_ = lambda x, zU0_=zU0_: zU0_(x) - sstep(za0, za1, x) * (1 - sstep(zb0, zb1, x)) * np.maximum(0.0, zU0_(x) - np.interp(x, xs, s_d))

        def ztop(x, ay):
            fx = np.clip((x - xs[0]) / hx, 0, len(xs) - 1.001); i = fx.astype(int); u = fx - i
            fy = np.clip(ay / 0.25, 0, len(ys) - 1.001); j = fy.astype(int); v = fy - j
            sin = S[i, j] * (1 - u) * (1 - v) + S[i + 1, j] * u * (1 - v) + S[i, j + 1] * (1 - u) * v + S[i + 1, j + 1] * u * v
            sd0 = s_d[i] * (1 - u) + s_d[i + 1] * u
            t = (ay - C['y_deck']) / (C['yU'] - C['y_deck'])
            ramp = sd0 + (zU_(x) - sd0) * t
            if C.get('shelf_blend'):   # the deck's crown runs into the shoulder shelf without a slope kink at y_deck
                bw = C['shelf_blend']; sl0 = sl_d[i] * (1 - u) + sl_d[i + 1] * u
                dext = np.where(ay <= C['y_deck'], sin, sd0 + sl0 * (ay - C['y_deck']))
                b = sstep(C['y_deck'] - bw, C['y_deck'] + bw, ay)
                return (1 - b) * dext + b * ramp
            return np.where(ay <= C['y_deck'], sin, ramp)
        return ztop, xs, y24, zU_, yC_, xr_

    ztop_b = None
    if C.get('x_fade'):   # C10e5: the base variant's deck ahead of the levelling zone, this variant's aft of it (window corner unchanged)
        Cb = dict(CFG); Cb.update(VARIANTS[C['x_fade']['base']]); ztop_b = make_deck(Cb)[0]; xf0, xf1 = C['x_fade']['x']
        ztop_b0 = None
        if C['x_fade'].get('base0'):   # Step 190 (LEAD11 item 4): Step 189's own deck ahead of x0, so nothing ahead of x 50.5 changes
            Cb0 = dict(CFG); Cb0.update(VARIANTS[C['x_fade']['base0']]); ztop_b0 = make_deck(Cb0)[0]; xg0, xg1 = C['x_fade']['x0']
    ztop_v, xs, y24, zU_, yC_, xr_ = make_deck(C)

    def ztop(x, ay):
        if ztop_b is None: return ztop_v(x, ay)
        b = sstep(xf0, xf1, x); zt = ztop_b(x, ay) * (1 - b) + ztop_v(x, ay) * b
        if ztop_b0 is None: return zt
        b0 = sstep(xg0, xg1, x); return ztop_b0(x, ay) * (1 - b0) + zt * b0

    def mk_sdf(C, ztop, zU_, yC_, xr_, xs, y24):
      def sdf_T(x, ay, z):
          if C.get('hip_drop'):   # C10e13: the quarter top outboard of the shut line comes down (convex roll across the line)
              hy, hz, (ha0, ha1, hb0, hb1) = C['hip_drop']
              z = z + sstep(ha0, ha1, x) * (1 - sstep(hb0, hb1, x)) * PchipInterpolator(hy, hz)(np.clip(ay, hy[0], hy[-1]))
          d1 = z - ztop(x, ay)
          uy, uz = C['yU'], zU_(x); cy, cz = yC_(x), C['zC']
          ny, nz = uz - cz, cy - uy; nn = np.hypot(ny, nz); d2 = (ny * (ay - uy) + nz * (z - uz)) / nn
          fy0 = np.interp(x, xs, y24); fz0 = C['z_foot']
          my, mz = cz - fz0, -(cy - fy0); mm = np.hypot(my, mz); d3 = (my * (ay - fy0) + mz * (z - fz0)) / mm
          d4 = x - xr_(ay) - C['lean'] * (z - C['z_lean']) * (1 - sstep(17.0, 21.0, ay))
          rHi = C['rH_in'] + (C['rH_in_out'][0] * sstep(C['rH_in_out'][1], C['rH_in_out'][2], ay) if C.get('rH_in_out') else 0.0)
          rH = rHi + (C['rH'] - rHi) * sstep(*C.get('rH_y', (15.0, 19.5)), ay)
          if C.get('rH_corner'): rH = rH + C['rH_corner'][0] * sstep(C['rH_corner'][1], C['rH_corner'][2], ay)   # Step 190 (LEAD12 item 2): larger rear-corner round outboard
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
      return sdf_T

    sdf_v = mk_sdf(C, ztop, zU_, yC_, xr_, xs, y24)
    if C.get('T_x0'):   # Step 190 (LEAD11 item 4): Step 189's whole target field ahead of x 50.5, this variant's aft of x 53
        C0 = dict(CFG); C0.update(VARIANTS[C['T_x0']['base']]); zt0, xs0, y240, zU0, yC0, xr0 = make_deck(C0)
        sdf_0 = mk_sdf(C0, zt0, zU0, yC0, xr0, xs0, y240); tx0, tx1 = C['T_x0']['x']

        def sdf_T(x, ay, z):
            x = np.asarray(x, float); ay = np.broadcast_to(ay, x.shape).astype(float); z = np.broadcast_to(z, x.shape).astype(float)
            b = sstep(tx0, tx1, x); d = sdf_v(x, ay, z); k = b < 1
            if k.any(): d = np.array(d, float); d[k] = (1 - b[k]) * sdf_0(x[k], ay[k], z[k]) + b[k] * d[k]
            return d
    else:
        sdf_T = sdf_v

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
    patches = []; Fs = {}; DL = {}

    def hip_shift(F):
        hr = C['hip_roll']; nz = F.shape[2]; neg = F <= 0
        top = nz - 1 - np.argmax(neg[:, :, ::-1], axis=2); ok = neg.any(2) & (top < nz - 1)
        t0 = np.clip(top, 0, nz - 2); I, J = np.indices(top.shape); f0 = F[I, J, t0]; f1 = F[I, J, t0 + 1]
        hz = np.where(ok, z0 + (t0 + (-f0) / np.where(f1 - f0 == 0, 1e-9, f1 - f0)) * h, np.nan)
        mj = (gy >= hr['fit'][0]) & (gy <= hr['fit'][1]); z19 = np.full(len(gx), np.nan); s19 = np.full(len(gx), np.nan)
        for i in range(len(gx)):
            zz = hz[i, mj]; g_ = ~np.isnan(zz)
            if g_.sum() > 10:
                pp = np.polyfit(gy[mj][g_], zz[g_], 2); z19[i] = np.polyval(pp, hr['fit'][1]); s19[i] = np.polyval(np.polyder(pp), hr['fit'][1])
        gk = np.exp(-0.5 * (np.arange(-30, 31) / 10.0) ** 2); gk /= gk.sum(); okx = ~np.isnan(z19)
        z19 = np.convolve(np.pad(np.interp(np.arange(len(gx)), np.nonzero(okx)[0], z19[okx]), 30, mode='edge'), gk, mode='valid')
        s19 = np.convolve(np.pad(np.interp(np.arange(len(gx)), np.nonzero(okx)[0], s19[okx]), 30, mode='edge'), gk, mode='valid')
        a = gy[None, :] - hr['fit'][1]; c = z19[:, None] + s19[:, None] * a + 0.5 * hr['K'] * a * a
        if hr.get('lift'):   # tailwarp lifts the lid by L(x) and fades it out over |y| 20.7-23.5 afterwards: aim at the lifted line
            s3 = lambda a_, b_, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a_) / (b_ - a_), 0, 1))
            c = c + hr['lift'] * s3(60.0, 72.0, gx)[:, None] * s3(20.7, 23.5, gy)[None, :]
        if hr.get('mode') == 'ramp0':   # C1 ramp onto c: no move where the lid already lies on its tangent line, c beyond
            k_ = hr['k']; dd = hz - c + k_; Dr = np.where(dd <= 0, 0.0, np.where(dd < 2 * k_, dd * dd / (4 * k_), dd - k_)); Th = hz - Dr
        else:
            hh = np.clip(0.5 + 0.5 * (hz - c) / hr['k'], 0, 1); Th = hz * (1 - hh) + c * hh - hr['k'] * hh * (1 - hh)
        m_ = sstep(hr['m'][0], hr['m'][1], gx) * (1 - sstep(hr['m'][2], hr['m'][3], gx))
        b_ = sstep(hr['b'][0], hr['b'][1], gy) * (1 - sstep(hr['b'][2], hr['b'][3], gy))
        guard = 1 - sstep(0.05, 0.15, hz - z19[:, None])
        Dl = np.clip(np.nan_to_num(hz - Th) * np.nan_to_num(guard), 0.0, hr.get('cap', 0.8)) * m_[:, None] * b_[None, :]
        R['hip_max'] = max(R.get('hip_max', 0.0), round(float(Dl.max()), 4))
        kk = np.arange(nz)[None, None, :] + (Dl / h)[:, :, None]; k0 = np.clip(np.floor(kk).astype(np.int64), 0, nz - 1)
        fr = np.clip(kk - k0, 0, 1); k1 = np.clip(k0 + 1, 0, nz - 1)
        return np.take_along_axis(F, k0, 2) * (1 - fr) + np.take_along_axis(F, k1, 2) * fr, Dl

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
        if C.get('wy_x'): wyr = np.maximum(wyr, sstep(*C['wy_x'], P[:, 0]))   # Step 190: the whole deck, taken in over x 50.5-53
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
        if C.get('hip_roll'):   # Step 190 (LEAD11 item 1): after the blend, the quarter top comes down into one convex roll across the shut line
            F, DL[sg] = hip_shift(F)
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
    cap = np.full(len(q), C['sink_cap'])
    if DL:   # under the lowered hip the old skin may go down by the move + 0.15
        for sg in (1, -1):
            m_ = np.sign(q[:, 1]) == sg
            if m_.any():
                ix = (q[m_, 0] - x0) / h; iy = (np.abs(q[m_, 1]) - y0) / h
                cap[m_] = np.maximum(cap[m_], map_coordinates(DL[sg], [ix, iy], order=1, mode='nearest') + 0.15)
    dq = q - co[vi]; ln = np.linalg.norm(dq, axis=1); q = co[vi] + dq * np.minimum(1.0, cap / np.maximum(ln, 1e-9))[:, None]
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
