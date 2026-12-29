"""Rear bumper plan (R63, bump preview 2): `bumper_rear_skin` and its bright strip `strip_rear` follow the rear end's plan
warp (the boot builder's bootwarp field, which straightens the tail panel and lamps in plan), so the bumper keeps its
shape, ledge and gap to the body and only its plan line changes, towards the owner's photo line.

Move (plan only, y and z unchanged, every vertex of both objects, equal through the shell's thickness):
    dx(x, y) = (Tf(|y|) - T(0) Fy(|y|) + c(|y|)) * Wx(x)
T: the field's dx at bumper height (`bumper_dx` of the warp file, Fy included; else its z-24 tail-panel table),
Fy = 1 - smoothstep(y_fade), Wx = smoothstep(x_fade) (the field's corner and side fades). Tf: T faired along the run
(`fair`: Gaussian sigma, minus k x its overshoot so the bumper never moves further rearward than the body; blended back
to T over run_end), since the field's ramp corners (|y| 10.4, 17.2) read as kinks on the glossy bumper. T(0) is taken off so the
bumper centre stays (the car's rearmost point, the side photo). c: a smooth corner correction towards the photo line,
c = A smoothstep(corr.y_on)(1 - smoothstep(corr.y_off)), A = clip(-r - corr.target, 0, corr.cap) with r the predicted
residual (bumper line - photo line) at corr.y_at; 0 when the field alone is within corr.target.

    Blender -b BASE.blend --python-exit-code 1 -P bumperplan.py -- build OUT.blend WARP.json [cand|ctl_dent|ctl_sag|ctl_fold|ctl_in|ctl_step|ctl_kink]
    Blender -b X.blend    --python-exit-code 1 -P bumperplan.py -- probe OUT.npz [BODY.blend]   # BODY: take `body` from it
    Blender -b X.blend    --python-exit-code 1 -P bumperplan.py -- hash
    Blender -b Exterior-study.blend --python-exit-code 1 -P bumperplan.py -- expect OUT.npz BASE.npz BUILD.json
    python3 bumperplan.py gates BASE.npz CAND.npz BUILD.json EXPECT.npz   # BUILD.json: the candidate build report; exit 3 on FAIL

BASE is the boot builder's blend (its body warped, the bumper objects still Step 170's: build refuses other bumper
geometry or any object transform); run paint2.py build after it. The base probe is Step 170 on its own body.
Gates (agents/ref/bumperplan.json `gates`): centre kept; bumper line (skin plan outline relative to its centre) within
photo.tol of the photo line at photo.y_check; ledge depth (outer top edge to the body 0.3 mm above the bumper top)
within ledge_tol of Step 170's at ledge_y; gap to the body: no new penetration and the gap within gap_tol of the gap
`expect` predicts (Step 170's body moved by T Wx, its bumper by the candidate's move: the shared field, nearest points
re-found); exhaust clearance; follows the field (the outline of every z band moved by m Wx within follow_tol: no dent,
the corner only translated); lower-edge step (low band moved as the mid band beyond the x fade, within follow_tol);
plan kink (plan curvature of the move along the run <= kink_max, never rearward of the body field); no inverted,
turned or collapsed faces; strip band unchanged; symmetric.
Controls (each must fail): Step 170 (photo line at the corners), the straight run of preview 1 (0006d16: ledge, gap,
follows, lower edge), ctl_dent (0.4 mm press of the outer face at |y| 15: follows), ctl_sag (strip lowered 0.3 mm
at |y| 12: band), ctl_fold (outer face pushed 2 mm in at |y| 10: inverted faces), ctl_in (0.6 mm forward: centre, gap),
ctl_step (lower edge pushed back step_mm beyond step_y: lower-edge step), ctl_kink (the raw field, unfaired: plan kink).
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
try:
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:                     # gates run in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parent / 'agents' / 'ref'
CFG = json.loads((REF / 'bumperplan.json').read_text())
SKIN, STRIP, BODY, EXH = 'bumper_rear_skin', 'strip_rear', 'body', 'exhaust'
EPS = 1.3e-4                            # section planes off the vertex grid (the centre seam sits on y = 0)


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def geo_hash(o):
    me = o.data; h = hashlib.sha256()
    h.update(arr(me, 'vertices', 'co', len(me.vertices), np.float32, 3).tobytes())
    h.update(arr(me, 'loops', 'vertex_index', len(me.loops), np.int64).tobytes())
    h.update(arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64).tobytes())
    h.update(arr(me, 'polygons', 'material_index', len(me.polygons), np.int64).tobytes())
    h.update(np.array(o.matrix_world, np.float64).tobytes())
    return h.hexdigest()


def mesh(o):
    me = o.data; me.calc_loop_triangles()
    V = arr(me, 'vertices', 'co', len(me.vertices), np.float64, 3)
    T = arr(me, 'loop_triangles', 'vertices', len(me.loop_triangles), np.int64, 3)
    M = np.array(o.matrix_world)
    return V @ M[:3, :3].T + M[:3, 3], T


def sstep(e0, e1, v):
    t = np.clip((np.asarray(v, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- plan outline (exact sections)
def section_points(a, y):
    """(x, z) of the section of triangles a (n, 3, 3) by the plane y = c"""
    ymin, ymax = a[:, :, 1].min(1), a[:, :, 1].max(1)
    t = a[(ymin < y) & (ymax > y)]; s = t[:, :, 1] - y; out = []
    for p, q in ((0, 1), (1, 2), (2, 0)):
        sp, sq = s[:, p], s[:, q]; mm = sp * sq < 0
        w = (sp[mm] / (sp[mm] - sq[mm]))[:, None]
        out.append(t[mm, p][:, [0, 2]] + w * (t[mm, q][:, [0, 2]] - t[mm, p][:, [0, 2]]))
    return np.concatenate(out) if out else np.zeros((0, 2))


def outline(V, T, ys, zb=None):
    """max x of the section y = c (whole section, or per z band zb[k]..zb[k+1])"""
    a = V[T]; nb = 1 if zb is None else len(zb) - 1; out = np.full((len(ys), nb), np.nan)
    for i, y in enumerate(ys):
        p = section_points(a, y)
        if not len(p):
            continue
        if zb is None:
            out[i, 0] = p[:, 0].max(); continue
        for k in range(nb):
            m = (p[:, 1] >= zb[k]) & (p[:, 1] < zb[k + 1])
            if m.any():
                out[i, k] = p[m, 0].max()
    return out[:, 0] if zb is None else out


# ---------------------------------------------------------------- the move
def load_field(path):
    """T(|y|) (Fy included), y_fade, x_fade from the boot builder's plan-warp file"""
    W = json.loads(Path(path).read_text()); F = CFG['field']; fld = W.get('field', {})
    yf = W.get('y_fade') or fld.get('Fy_smoothstep_out') or F['y_fade']
    xf = W.get('x_fade') or fld.get('Wx_smoothstep_in') or F['x_fade']
    for k in F['table_keys']:
        if k in W:
            tab = np.array(W[k], float); break
    else:
        sys.exit(f'REFUSED: no dx table in {path}')
    if tab[-1, 0] < yf[1]:
        tab = np.r_[tab, [[yf[1], 0.0]]]
    return dict(key=k, rows=len(tab), y=tab[:, 0], dx=tab[:, 1], y_fade=list(yf), x_fade=list(xf),
                note=W.get('note', ''))


def fair(T, ys, sigma, k, run_end):
    """the field faired along the run: Gaussian (sigma) minus k x the smoothed overshoot, so the bumper never moves
    further rearward than the body's field; unchanged beyond run_end (the corner fade and the correction)"""
    if sigma <= 0:
        return T.copy()
    dy = ys[1] - ys[0]; f = np.r_[T[:0:-1], T]; n = int(4 * sigma / dy)
    g = np.exp(-0.5 * (np.arange(-n, n + 1) * dy / sigma) ** 2); g /= g.sum()
    G = lambda a: np.convolve(np.pad(a, n, mode='edge'), g, mode='valid')
    S = G(f); S = S - k * G(np.maximum(S - f, 0))
    return T + (S[len(T) - 1:] - T) * (1 - sstep(*run_end, ys))


def plan_move(Fd, Sx_rel, ys, variant='cand'):
    """the bumper move m(|y|) (before Wx) on the grid ys, and the correction parameters"""
    P, C, Fa = CFG['photo'], CFG['corr'], CFG['fair']
    T = np.interp(ys, Fd['y'], Fd['dx']); Fy = 1 - sstep(*Fd['y_fade'], ys)
    Tf = fair(T, ys, 0.0 if variant == 'ctl_kink' else Fa['sigma'], Fa['k'], Fa['run_end'])
    Tb = Tf - float(np.interp(0.0, Fd['y'], Fd['dx'])) * Fy
    pl = np.interp(C['y_at'], *zip(*P['line']))
    r = float(np.interp(C['y_at'], ys, Sx_rel + Tb)) - pl
    A = float(np.clip(-r - C['target'], 0, C['cap']))
    c = A * sstep(*C['y_on'], ys) * (1 - sstep(*C['y_off'], ys))
    fd = Tf - T
    return Tb + c, T, c, dict(residual_field_only=round(r, 3), A=round(A, 3), q0=round(float(T[0] - Tb[0]), 4),
                              fair_above=round(float(fd.max()), 4), fair_below=round(float(-fd.min()), 4),
                              fair_below_at=round(float(ys[np.argmin(fd)]), 2))


def base_hashes():
    return {n: geo_hash(bpy.data.objects[n]) for n in (SKIN, STRIP)}


def cmd_build(out, warp, variant='cand'):
    got = base_hashes()
    for n, hx in CFG['base'].items():
        if got[n] != hx:
            sys.exit(f'REFUSED: {n} is not the Step 170 object (hash {got[n][:12]})')
    skin, strip = bpy.data.objects[SKIN], bpy.data.objects[STRIP]
    for o in (skin, strip):
        if not np.allclose(np.array(o.matrix_world), np.eye(4)):
            sys.exit(f'REFUSED: {o.name} has a transform')
    Fd = load_field(warp); C = CFG['controls']; g = CFG['grid']
    V, T = mesh(skin)
    ys = np.arange(0, g['y_max'] + 1e-9, g['dy'])
    Sx = outline(V, T, ys + EPS); Sx_rel = Sx - Sx[0]
    m, Tf, c, info = plan_move(Fd, Sx_rel, ys, variant)
    rep = dict(variant=variant, field=dict((k, v) for k, v in Fd.items() if k not in ('y', 'dx')), **info,
               ys=ys.round(4).tolist(), move=m.round(5).tolist(), corr=c.round(5).tolist(), T=Tf.round(5).tolist(),
               move_at={str(y): round(float(np.interp(y, ys, m)), 3) for y in (0, 8, 10.4, 12, 15, 16, 17.2, 18, 20, 22, 23, 24, 25, 26, 27, 28)},
               line_pred={str(y): round(float(np.interp(y, ys, Sx_rel + m)), 3) for y in (0, 15, 20, 22, 23)})

    def dxv(P):
        return np.interp(np.abs(P[:, 1]), ys, m) * sstep(*Fd['x_fade'], P[:, 0])
    Vn = V.copy(); Vn[:, 0] += dxv(V)
    outer = V[:, 0] > np.interp(np.abs(V[:, 1]), ys, Sx) - C['outer_depth']
    gy = lambda P, y0, s: np.exp(-0.5 * ((np.abs(P[:, 1]) - y0) / s) ** 2)
    if variant == 'ctl_dent':
        Vn[:, 0] -= C['dent_mm'] * gy(V, C['dent_y'], C['dent_sigma']) * outer
    if variant == 'ctl_fold':
        Vn[:, 0] -= C['fold_mm'] * gy(V, C['fold_y'], C['fold_sigma']) * outer
    if variant == 'ctl_in':
        Vn[:, 0] -= C['in_mm']
    if variant == 'ctl_step':
        Vn[:, 0] += C['step_mm'] * ((np.abs(V[:, 1]) > C['step_y']) & (V[:, 2] < C['step_z']))
    skin.data.vertices.foreach_set('co', Vn.ravel()); skin.data.update()
    SV, ST = mesh(strip)
    SVn = SV.copy(); SVn[:, 0] += dxv(SV)
    if variant == 'ctl_in':
        SVn[:, 0] -= C['in_mm']
    if variant == 'ctl_sag':
        SVn[:, 2] -= C['sag_mm'] * gy(SV, C['sag_y'], C['sag_sigma']) * (SV[:, 2] < np.median(SV[:, 2]))
    strip.data.vertices.foreach_set('co', SVn.ravel()); strip.data.update()
    rep['skin_moved_max'] = float(np.abs(Vn - V).max()); rep['strip_moved_max'] = float(np.abs(SVn - SV).max())
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
    Path(out).with_suffix('.json').write_text(json.dumps(rep, indent=1))
    print('BUILD', json.dumps({k: rep[k] for k in ('variant', 'residual_field_only', 'A', 'fair_above', 'fair_below', 'fair_below_at', 'move_at', 'line_pred')}), flush=True)


# ---------------------------------------------------------------- probe (measurements for the gates)
def bvh_of(V, T, keep=None):
    T = T if keep is None else T[keep]
    return BVHTree.FromPolygons([tuple(p) for p in V], [tuple(t) for t in T])


def cmd_probe(out, other=None):
    G = CFG['gates']; skin, strip = bpy.data.objects[SKIN], bpy.data.objects[STRIP]
    V, T = mesh(skin); SV, ST = mesh(strip)
    ys = np.arange(-G['y_span'], G['y_span'] + 1e-9, G['y_step'])
    R = dict(ys=ys, skin_x=outline(V, T, ys + EPS), strip_x=outline(SV, ST, ys + EPS),
             skin_xz=outline(V, T, ys + EPS, np.array(G['z_bands'])))
    zt, zb = np.full(len(ys), np.nan), np.full(len(ys), np.nan)
    for i, y in enumerate(ys):
        m = np.abs(SV[:, 1] - y) < G['band_dy']
        if m.sum() > 2:
            zt[i], zb[i] = SV[m, 2].max(), SV[m, 2].min()
    R['strip_zt'], R['strip_zb'] = zt, zb
    a = V[T]; R['skin_fn'] = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]).astype(np.float32)
    a = SV[ST]; R['strip_fn'] = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]).astype(np.float32)
    body = bpy.data.objects[BODY]
    if other:
        with bpy.data.libraries.load(other, link=False) as (src, dst):
            dst.objects = [BODY]
        body = dst.objects[0]
    BV, BT = mesh(body)
    keep = (BV[BT][:, :, 0].max(1) > G['body_x_min']) & (BV[BT][:, :, 2].min(1) < G['body_z_max'])
    bb = bvh_of(BV, BT, keep); bk = bvh_of(V, T)
    for nm, P in (('skin', V), ('strip', SV)):
        gap = np.full(len(P), np.inf); near = np.full((len(P), 3), np.nan)
        for i, p in enumerate(P):
            loc, nrm, idx, dist = bb.find_nearest(Vector(p), G['gap_reach'])
            if loc is not None:
                gap[i] = dist if (Vector(p) - loc).dot(nrm) >= 0 else -dist; near[i] = loc
        R[f'gap_{nm}'] = gap.astype(np.float32); R[f'near_{nm}'] = near; R[f'pos_{nm}'] = P
    EV, ET = mesh(bpy.data.objects[EXH]); be = bvh_of(EV, ET)
    R['exhaust_min'] = min(be.find_nearest(Vector(p), 5.0)[3] or 9.0 for p in V[V[:, 2] < G['exhaust_z']])
    led = []
    for y in G['ledge_y_all']:
        row = []
        for sd in (-1, 1):
            m = (np.abs(V[:, 1] - sd * y) < 0.2) & (V[:, 0] > 60); z = V[m, 2].max()
            h = bk.ray_cast(Vector((95, sd * y, z - 0.25)), Vector((-1, 0, 0)))
            hb = bb.ray_cast(Vector((95, sd * y, z + 0.3)), Vector((-1, 0, 0)))
            row += [z, h[0].x if h[0] else np.nan, hb[0].x if hb[0] else np.nan]
        led.append(row)
    R['ledge'] = np.array(led); R['ledge_y'] = np.array(G['ledge_y_all'], float)
    R['skin_y'] = V[:, 1].astype(np.float32); R['strip_y'] = SV[:, 1].astype(np.float32)
    np.savez_compressed(out, **R); print('PROBE', out, flush=True)


def cmd_expect(out, base, build):
    """run on Step 170: the gaps the shared field predicts - this body moved by T Wx, the Step 170 bumper by its move"""
    G = CFG['gates']; B = np.load(base); rep = json.loads(Path(build).read_text())
    gy, gm, gT = (np.array(rep[k]) for k in ('ys', 'move', 'T')); xf = rep['field']['x_fade']
    BV, BT = mesh(bpy.data.objects[BODY]); BV = BV.copy()
    BV[:, 0] += np.interp(np.abs(BV[:, 1]), gy, gT) * sstep(*xf, BV[:, 0])
    keep = (BV[BT][:, :, 0].max(1) > G['body_x_min']) & (BV[BT][:, :, 2].min(1) < G['body_z_max'])
    bb = bvh_of(BV, BT, keep); R = {}
    for nm in ('skin', 'strip'):
        P = B[f'pos_{nm}'].copy(); P[:, 0] += np.interp(np.abs(P[:, 1]), gy, gm) * sstep(*xf, P[:, 0])
        gap = np.full(len(P), np.inf)
        for i, p in enumerate(P):
            loc, nrm, idx, dist = bb.find_nearest(Vector(p), G['gap_reach'])
            if loc is not None:
                gap[i] = dist if (Vector(p) - loc).dot(nrm) >= 0 else -dist
        R[f'gap_exp_{nm}'] = gap.astype(np.float32)
    np.savez_compressed(out, **R); print('EXPECT', out, flush=True)


# ---------------------------------------------------------------- gates (plain python)
def cmd_gates(base, cand, build, expect):
    G, P = CFG['gates'], CFG['photo']; B, C, E = np.load(base), np.load(cand), np.load(expect); rows = []
    rep = json.loads(Path(build).read_text()); gy, gm, gc = (np.array(rep[k]) for k in ('ys', 'move', 'corr'))
    ys = C['ys']; i0 = np.argmin(np.abs(ys)); ay = np.abs(ys)
    for nm in ('skin', 'strip'):
        d = C[f'{nm}_x'][i0] - B[f'{nm}_x'][i0]
        rows.append((f'centre_kept_{nm}', f'centre x moved {d:+.3f} (|.| <= {G["centre_tol"]})', abs(d) <= G['centre_tol']))
    L = C['skin_x'] - C['skin_x'][i0]; pl = lambda y: float(np.interp(y, *zip(*P['line'])))
    res = {y: float(np.mean([np.interp(s * y, ys, L) for s in (-1, 1)])) - pl(y) for y in P['y_check']}
    worst = max(abs(v) for v in res.values())
    rows.append(('photo_line', 'bumper line - photo line ' + ', '.join(f'y {y:g}: {v:+.2f}' for y, v in res.items())
                 + f' (|.| <= {P["tol"]})', worst <= P['tol']))
    lb, lc = B['ledge'], C['ledge']; ly = list(B['ledge_y']); dl = []
    for y in G['ledge_y']:
        k = ly.index(y)
        for j in (0, 3):
            dl.append(((lc[k, j + 1] - lc[k, j + 2]) - (lb[k, j + 1] - lb[k, j + 2]), y))
    wd = max(dl, key=lambda t: abs(t[0]))
    rows.append(('ledge', 'ledge depth vs Step 170 ' + ', '.join(
        f'y {y:g}: {np.mean([d for d, yy in dl if yy == y]):+.2f}' for y in G['ledge_y']) + f'; worst {wd[0]:+.3f} at y {wd[1]:g} (|.| <= {G["ledge_tol"]})',
        abs(wd[0]) <= G['ledge_tol']))
    xf = rep['field']['x_fade']; q0 = rep['q0']
    for nm in ('skin', 'strip'):
        s0, s1, se = (X[k].astype(float) for X, k in ((B, f'gap_{nm}'), (C, f'gap_{nm}'), (E, f'gap_exp_{nm}')))
        g0, g1, ge = np.abs(s0), np.abs(s1), np.abs(se)
        pen0, pen1 = int(((s0 < 0) & (g0 < G['pen_reach'])).sum()), int(((s1 < 0) & (g1 < G['pen_reach'])).sum())
        p0 = B[f'pos_{nm}']; ok = np.isfinite(g0) & np.isfinite(g1) & np.isfinite(ge) & (g0 < G['gap_cap'])
        dev = (g1 - ge)[ok]; k = np.argmax(np.abs(dev)); raw = (g1 - g0)[ok]; kr = np.argmin(raw)
        rows.append((f'gap_body_{nm}', f'penetrating {pen1} (Step 170 {pen0}); gap - gap the shared field predicts: max |.| {abs(dev[k]):.3f} '
                     f'at y {p0[ok][k, 1]:+.1f} z {p0[ok][k, 2]:.1f} (<= {G["gap_tol"]}); raw change vs Step 170 {raw.min():+.3f} '
                     f'(y {p0[ok][kr, 1]:+.1f}, from {g0[ok][kr]:.2f})..{raw.max():+.3f}, centre {np.median(raw[np.abs(p0[ok][:, 1]) < 5]):+.3f} (q0 {q0:.3f} kept)',
                     pen1 <= pen0 and abs(dev[k]) <= G['gap_tol']))
    e0, e1 = float(B['exhaust_min']), float(C['exhaust_min'])
    rows.append(('exhaust', f'skin to exhaust min {e1:.3f} (Step 170 {e0:.3f}; >= {G["exhaust_min"]})', e1 >= min(e0, G['exhaust_min'])))
    zx0, zx1 = B['skin_xz'], C['skin_xz']; mv = np.interp(ay, gy, gm)[:, None]
    sel = (ay <= G['follow_y'])
    dz = zx1 - zx0 - mv * sstep(*xf, zx0); dev = dz[sel]
    fdev = np.nanmax(np.abs(dev)); k = np.unravel_index(np.nanargmax(np.abs(dev)), dev.shape)
    sdev = np.nanmax(np.abs((C['strip_x'] - B['strip_x']) - mv[:, 0] * sstep(*xf, B['strip_x']))[sel])
    rows.append(('follows_field', f'z-band outline move - field (m Wx): max {fdev:.3f} (at y {ys[sel][k[0]]:+.2f}, band {k[1]}); strip {sdev:.3f} (<= {G["follow_tol"]})',
                 fdev <= G['follow_tol'] and sdev <= G['follow_tol']))
    lo_b, mid_b = G['low_band'], G['mid_band']; sel2 = (ay >= G['step_y'][0]) & (ay <= G['step_y'][1])
    st = np.nanmax(np.abs(dz[:, lo_b] - dz[:, mid_b])[sel2])
    raw = np.nanmax(np.abs((zx1[:, lo_b] - zx0[:, lo_b]) - (zx1[:, mid_b] - zx0[:, mid_b]))[sel2])
    rows.append(('lower_edge_step', f'lower edge vs mid-height move beyond the field fade, |y| {G["step_y"][0]}..{G["step_y"][1]}: max {st:.3f} '
                 f'(raw low-mid {raw:.3f}, from the x fade) (<= {G["follow_tol"]})', st <= G['follow_tol']))
    ky = (ay >= G['kink_y'][0]) & (ay <= G['kink_y'][1]); dy = ys[1] - ys[0]
    d2 = np.abs(np.diff(zx1 - zx0, 2, axis=0)) / dy ** 2; d2s = np.abs(np.diff(C['strip_x'] - B['strip_x'], 2)) / dy ** 2
    kk = ky[1:-1]; kn = np.nanmax(d2[kk]); ks = np.nanmax(d2s[kk]); j = np.unravel_index(np.nanargmax(np.where(kk[:, None], d2, -1)), d2.shape)
    rows.append(('plan_kink', f'plan curvature added along the run |y| {G["kink_y"][0]}..{G["kink_y"][1]}: skin bands max {kn:.3f}/mm (y {ys[1:-1][j[0]]:+.2f}, band {j[1]}), '
                 f'strip {ks:.3f}/mm (<= {G["kink_max"]}); field fairing: never rearward of the body field (+{rep["fair_above"]:.3f}), '
                 f'lags it by <= {rep["fair_below"]:.3f} (y {rep["fair_below_at"]:g})',
                 kn <= G['kink_max'] and ks <= G['kink_max'] and rep['fair_above'] <= 0.005))
    for nm in ('skin', 'strip'):
        f0, f1 = B[f'{nm}_fn'].astype(float), C[f'{nm}_fn'].astype(float)
        a0, a1 = np.linalg.norm(f0, axis=1), np.linalg.norm(f1, axis=1); ok = a0 > 1e-12
        ca = np.einsum('ij,ij->i', f0[ok], f1[ok]) / np.maximum(a0[ok] * a1[ok], 1e-30)
        inv = int((ca < 0).sum()); turn = int((ca < np.cos(np.radians(G['fold_turn_deg']))).sum()); col = int((a1[ok] < G['collapse'] * a0[ok]).sum())
        rows.append((f'no_fold_{nm}', f'inverted {inv}, turned > {G["fold_turn_deg"]} deg {turn}, collapsed {col}', inv == 0 and turn == 0 and col == 0))
    h0 = B['strip_zt'] - B['strip_zb']; h1 = C['strip_zt'] - C['strip_zb']; m = np.isfinite(h0) & np.isfinite(h1) & (ay <= G['band_y_max'])
    hd = np.max(np.abs(h1[m] - h0[m])); zd = np.max(np.abs(C['strip_zt'][m] - B['strip_zt'][m]))
    rows.append(('strip_band', f'strip height change max {hd:.3f}, top z change max {zd:.3f} (<= {G["band_tol"]})', hd <= G['band_tol'] and zd <= G['band_tol']))
    sym = np.nanmax(np.abs(C['skin_x'] - C['skin_x'][::-1]))
    rows.append(('symmetric', f'max |x(y) - x(-y)| {sym:.3f} (<= {G["centre_tol"]})', sym <= G['centre_tol']))
    lk0, lk1 = lower_kink(B), lower_kink(C)
    bad = [k for k in lk1 if lk1[k][0] > lk0[k][0] + G['lower_kink_tol']]
    rows.append(('lower_edge_kink', f'lower-edge plan dent (depth below the concave hull of the band outline, |y| {G["lower_kink_y"][0]:g}..{G["lower_kink_y"][1]:g}): '
                 + ', '.join(f'band {b} {"+" if s > 0 else "-"}y {lk1[(b, s)][0]:.3f} at {lk1[(b, s)][1]:.2f} (Step 170 {lk0[(b, s)][0]:.3f})' for b, s in lk1)
                 + f' (<= Step 170 + {G["lower_kink_tol"]})', not bad))
    return rows


def hull_dent(y, x):
    """depth of the plan line x(y) below its least concave majorant (an inward dent / notch in plan), and where"""
    ok = np.isfinite(x); y, x = y[ok], x[ok]; H = []
    for p in zip(y, x):
        while len(H) >= 2 and (H[-1][0] - H[-2][0]) * (p[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) >= 0:
            H.pop()
        H.append(p)
    d = np.interp(y, [h[0] for h in H], [h[1] for h in H]) - x; i = int(np.argmax(d)); return float(d[i]), float(y[i])


def lower_kink(P):
    G = CFG['gates']; ys = P['ys']; y0, y1 = G['lower_kink_y']; out = {}
    for b in G['lower_kink_bands']:
        for sd in (-1, 1):
            m = (sd * ys >= y0) & (sd * ys <= y1); yy = sd * ys[m]; o = np.argsort(yy)
            out[(b, sd)] = hull_dent(yy[o], P['skin_xz'][m, b][o])
    return out


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2], a[3] if len(a) > 3 else 'cand')
    elif a[0] == 'probe':
        cmd_probe(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'hash':
        print('HASH', json.dumps(base_hashes()), flush=True)
    elif a[0] == 'expect':
        cmd_expect(a[1], a[2], a[3])
    elif a[0] == 'gates':
        rows = cmd_gates(a[1], a[2], a[3], a[4])
        for n, v, k in rows:
            print('GATE', 'PASS' if k else 'FAIL', n, '|', v)
        sys.exit(0 if all(k for *_, k in rows) else 3)
    else:
        sys.exit(__doc__)
