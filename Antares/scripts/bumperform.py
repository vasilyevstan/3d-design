"""Rear bumper section (R65 R2, RULING.md): one script owns the rear bumper (`bumper_rear_skin`, `strip_rear`) after
the rear end's plan warp. It replaces `bumperplan.py` in the chain: the plan move is bumperplan's own field (imported,
unchanged, checked to reproduce the Step 174 skin and strip hashes), then the section is rebuilt on top of it in the same
run, so nothing is stacked on a saved warp.

Section (agents/ref/bumperform.json):
- Directions. Each vertex moves along its own plan direction: +x on the run (|y| <= Yc), radial from (xc, Yc) in the
  corner, outward in |y| on the side return (x < xc). tau is the position along the bumper (|y| on the run, the angle
  times rho0 in the corner, the distance forward of xc on the side), r the distance along the direction. One ray field
  r_o(tau, z) of the outer face is cast along these directions.
- Face flat and vertical. For each tau the crest is the outermost point of the face below the bright strip (its height
  smoothed along the bumper). Below it, the outer face moves to the crest's r: delta(tau, z) = r_crest - r_face(z),
  blended in over `blend` under the crest, 0 above it (top, ledge, strip seat and the plan outline unchanged). The bottom
  h_arris keeps its own arris: there the face line is extrapolated from above, so the underside is translated whole and
  the lower arris stays as crisp as the run's. delta is applied equally through the shell (outer, inner face and
  underside at the same tau and z move together), so no face folds; it fades in over the side return's first
  front_fade mm at the arch.
- Side-wrap lower edge. From the arch to the plan corner (|y| >= y_full) the bottom moves down `drop.mm`, blended to 0
  along the run by |y| y_zero (smoothstep in tau); the face above stretches up to z_hinge. The centre lower edge stays.
- The strip is only plan-moved (its seat is above the crest, unchanged).

    Blender -b BASE.blend --python-exit-code 1 -P bumperform.py -- build OUT.blend WARP.json [cand|ctl_lean|ctl_fold|plan]
    Blender -b X.blend    --python-exit-code 1 -P bumperform.py -- probe OUT.npz
    python3 bumperform.py gates S174.npz CAND.npz [CTL.npz ...]      # exit 3 on any FAIL of the candidate

BASE is the chain's blend before this step (bootwarp, lamplift, quarternormals), its bumper still Step 170's (build
refuses anything else). WARP is the plan-warp file bumperplan.py used (r63/boot/plan_warp.json). `plan` = the plan move
only (= Step 174's bumper, the control); ctl_lean = the candidate with the lower face pushed forward again (lean);
ctl_fold = the candidate with the inner face's delta faded out one blend below the crest (a crease on the inner face).
Run `paint2.py build cand3` after it.
Gates (vs the Step 174 probe): G-R2 lean (crest-to-foot) <= lean_max and bulge (face max - min, foot to strip) <=
bulge_max at every station; lower arris radius <= arris_r_max (corner-to-surface gap on the 45-degree ray / 0.414);
P7 side-return lower edge within p7_edge_tol of the photo; ledge (bumperplan's probe) within ledge_tol of 174;
centre lower edge and face height at the centre unchanged; plan outline (whole section max x) unchanged; L unchanged;
no face turned > turn_deg; no edge between real faces (>= fold_area_min) sharper than 174 by > fold_deg; symmetric; no new
penetration of the body, exhaust or wheels; strip seat unchanged; every other object hash-identical.
Controls that must fail: Step 174 (lean, bulge, P7 edge), ctl_lean (lean), ctl_fold (fold), the R63 preview-1 straight run
(0006d16: ledge).
"""
import json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bumperplan as BP                                     # noqa: E402  the plan field and section tools
try:
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:
    bpy = None

REF = HERE.parent / 'agents' / 'ref'
CFG = json.loads((REF / 'bumperform.json').read_text())
SKIN, STRIP = BP.SKIN, BP.STRIP
sstep = BP.sstep


# ---------------------------------------------------------------- directions
def polar(x, Y):
    P = CFG['polar']; xc, Yc, k = P['xc'], P['Yc'], P['rho0']
    run = Y <= Yc; side = ~run & (x < xc); cor = ~run & ~side
    phi = np.arctan2(Y - Yc, x - xc)
    tau = np.where(run, Y, np.where(cor, Yc + k * phi, Yc + k * np.pi / 2 + (xc - x)))
    r = np.where(run, x - xc, np.where(cor, np.hypot(x - xc, Y - Yc), Y - Yc))
    ux = np.where(run, 1.0, np.where(cor, np.cos(phi), 0.0))
    uY = np.where(run, 0.0, np.where(cor, np.sin(phi), 1.0))
    return tau, r, ux, uY


def unpolar(tau, r):
    P = CFG['polar']; xc, Yc, k = P['xc'], P['Yc'], P['rho0']; t1 = Yc + k * np.pi / 2
    phi = np.clip((tau - Yc) / k, 0, np.pi / 2)
    x = np.where(tau <= Yc, xc + r, np.where(tau < t1, xc + r * np.cos(phi), xc - (tau - t1)))
    Y = np.where(tau <= Yc, tau, np.where(tau < t1, Yc + r * np.sin(phi), Yc + r))
    ux = np.where(tau <= Yc, 1.0, np.where(tau < t1, np.cos(phi), 0.0))
    uY = np.where(tau <= Yc, 0.0, np.where(tau < t1, np.sin(phi), 1.0))
    return x, Y, ux, uY


def tau_x(tau):
    """x of a side-return tau (the arch fade)"""
    P = CFG['polar']; return P['xc'] - (tau - P['Yc'] - P['rho0'] * np.pi / 2)


def gsmooth(a, sigma_steps, w=None):
    """Gaussian along axis 0, NaN/weight aware, edges reflected"""
    if sigma_steps <= 0:
        return a.copy()
    n = int(4 * sigma_steps) + 1; g = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma_steps) ** 2)
    w = np.isfinite(a).astype(float) if w is None else w
    a0 = np.where(np.isfinite(a), a, 0.0)
    pad = lambda q: np.pad(q, [(n, n)] + [(0, 0)] * (q.ndim - 1), mode='reflect')
    conv = lambda q: np.apply_along_axis(lambda c: np.convolve(c, g, mode='valid'), 0, pad(q))
    return conv(a0 * w) / np.maximum(conv(w), 1e-12)


# ---------------------------------------------------------------- Blender helpers
def bvh(V, T):
    return BVHTree.FromPolygons(V.tolist(), T.tolist())


def ray_field(tree, taus, zs, rf):
    x0, Y0, ux, uY = unpolar(taus, rf); R = np.full((len(taus), len(zs)), np.nan)
    for i in range(len(taus)):
        d = Vector((-ux[i], uY[i], 0.0))
        for j, z in enumerate(zs):
            h = tree.ray_cast(Vector((x0[i], -Y0[i], z)), d, rf + 5)
            if h[0] is not None:
                R[i, j] = rf - h[3]
    return R


def section_field(V, T, SV, ST, inner_early=0.0):
    """delta(tau, z) (outward, along each tau's direction) and drop(tau) weights on the grid"""
    G, P, F = CFG['grid'], CFG['polar'], CFG['face']
    t_max = P['Yc'] + P['rho0'] * np.pi / 2 + (P['xc'] - P['x_front'])
    taus = np.arange(0, t_max + 1e-9, G['dtau']); zs = np.arange(G['z0'], G['z1'] + 1e-9, G['dz'])
    R = ray_field(bvh(V, T), taus, zs, P['r_far'])
    ks = zs >= 14.0; RS = ray_field(bvh(SV, ST), taus, zs[ks], P['r_far'])
    n = len(taus); zb = np.full(n, np.nan); zcr = np.full(n, np.nan); zsb = np.full(n, F['strip_fallback_z'])
    for i in range(n):
        hit = np.isfinite(R[i])
        if hit.sum() < 20:
            continue
        zb[i] = zs[hit].min()
        sh = np.isfinite(RS[i])
        if sh.any():
            zsb[i] = zs[ks][sh].min()
        band = hit & (zs >= zb[i] + F['h_arris']) & (zs <= zsb[i] - F['crest_below_strip'])
        if band.any():
            zcr[i] = zs[band][np.argmax(R[i, band])]
    zcs = gsmooth(zcr, F['crest_sigma'] / G['dtau'])
    D = np.zeros((n, len(zs))); rc = np.full(n, np.nan)
    for i in range(n):
        hit = np.isfinite(R[i])
        if not np.isfinite(zb[i]) or not np.isfinite(zcs[i]):
            continue
        zh = zs[hit]; rh = R[i, hit]
        rr = np.interp(zs, zh, rh)                                  # fills interior gaps
        a0 = zb[i] + F['h_arris']; m = (zs >= a0) & (zs <= a0 + F['fit_dz'])
        sl = np.polyfit(zs[m], rr[m], 1)[0] if m.sum() > 2 else 0.0
        lo = zs < a0; rr[lo] = np.interp(a0, zs, rr) + sl * (zs[lo] - a0)
        rc[i] = np.interp(zcs[i], zh, rh)
        D[i] = np.where(zs <= zcs[i], (rc[i] - rr) * (1 - sstep(zcs[i] - F['blend'], zcs[i], zs)), 0.0)
    side = taus > P['Yc'] + P['rho0'] * np.pi / 2
    D *= np.where(side, sstep(P['x_front'], P['x_front'] + F['front_fade'], tau_x(taus)), 1.0)[:, None]
    D = np.minimum(gsmooth(D, F['delta_sigma'] / G['dtau'], np.ones_like(D)), D + F['smooth_overshoot'])   # never past the crest line
    zb = np.interp(taus, taus[np.isfinite(zb)], zb[np.isfinite(zb)])
    Dz = gsmooth(D.T, F['inner_sigma_z'] / G['dz'], np.ones_like(D.T)).T          # the inner face follows a z-smoothed delta,
    Dz *= np.array([1 - sstep(c - F['blend'] - inner_early, c - inner_early, zs) if np.isfinite(c) else np.ones(len(zs)) for c in zcs])   # faded like D
    Rf = np.array([np.interp(zs, zs[np.isfinite(r)], r[np.isfinite(r)]) if np.isfinite(r).sum() > 1 else np.full(len(zs), -9.0) for r in R])
    return dict(taus=taus, zs=zs, D=D, Dz=Dz, Rf=Rf, zb=zb, zcs=zcs, rc=rc, R=R)


def bilinear(taus, zs, A, t, z):
    fi = np.clip((t - taus[0]) / (taus[1] - taus[0]), 0, len(taus) - 1.000001)
    fj = np.clip((z - zs[0]) / (zs[1] - zs[0]), 0, len(zs) - 1.000001)
    i = fi.astype(int); j = fj.astype(int); a = fi - i; b = fj - j
    return (A[i, j] * (1 - a) * (1 - b) + A[i + 1, j] * a * (1 - b) + A[i, j + 1] * (1 - a) * b + A[i + 1, j + 1] * a * b)


def set_co(o, V):
    o.data.vertices.foreach_set('co', V.ravel()); o.data.update()


def cmd_build(out, warp, variant='cand'):
    got = BP.base_hashes()
    for nm, hx in BP.CFG['base'].items():
        if got[nm] != hx:
            sys.exit(f'REFUSED: {nm} is not the Step 170 object (hash {got[nm][:12]})')
    skin, strip = bpy.data.objects[SKIN], bpy.data.objects[STRIP]
    for o in (skin, strip):
        if not np.allclose(np.array(o.matrix_world), np.eye(4)):
            sys.exit(f'REFUSED: {o.name} has a transform')
    others = {o.name: BP.geo_hash(o) for o in bpy.data.objects if o.type == 'MESH' and o.name not in (SKIN, STRIP)}
    # 1. the plan move: bumperplan's field, exactly as bumperplan.py build cand
    Fd = BP.load_field(warp); g = BP.CFG['grid']
    V, T = BP.mesh(skin); SV, ST = BP.mesh(strip)
    ys = np.arange(0, g['y_max'] + 1e-9, g['dy'])
    Sx = BP.outline(V, T, ys + BP.EPS)
    m, _, _, info = BP.plan_move(Fd, Sx - Sx[0], ys, 'cand')
    dxv = lambda P: np.interp(np.abs(P[:, 1]), ys, m) * sstep(*Fd['x_fade'], P[:, 0])
    V = V.copy(); V[:, 0] += dxv(V); SV = SV.copy(); SV[:, 0] += dxv(SV)
    set_co(skin, V); set_co(strip, SV)
    h = BP.base_hashes()
    for nm in (SKIN, STRIP):
        if h[nm] != CFG['step174'][nm]:
            sys.exit(f'REFUSED: the plan move does not reproduce Step 174 ({nm} {h[nm][:12]})')
    rep = dict(variant=variant, plan=dict(info, reproduces_step174=True))
    if variant != 'plan':
        V, T = BP.mesh(skin)
        F0 = CFG['face']; S = section_field(V, T, SV, ST, inner_early=F0['blend'] if variant == 'ctl_fold' else 0.0)
        F, Dr = CFG['face'], CFG['drop']
        Y = np.abs(V[:, 1]); tv, rv, ux, uY = polar(V[:, 0], Y)
        # outer face: the full delta (fills the old step and lean); vertices inside the shell (inner face) take the z-smoothed
        # delta, so the outer face's step is not printed onto the inner face as a crease
        win = sstep(F['inner_depth'][0], F['inner_depth'][1], bilinear(S['taus'], S['zs'], S['Rf'], tv, V[:, 2]) - rv)
        dv = bilinear(S['taus'], S['zs'], S['D'], tv, V[:, 2]) * (1 - win) + bilinear(S['taus'], S['zs'], S['Dz'], tv, V[:, 2]) * win
        xo = BP.outline(V, T, np.array([Dr['y_zero']]) + BP.EPS)[0]
        Ys = Y[np.abs(V[:, 0] - Dr['x_full']) < 0.3].max()
        ta, tb = polar(np.array([xo, Dr['x_full']]), np.array([Dr['y_zero'], Ys]))[0]
        zbv = np.interp(tv, S['taus'], S['zb'])
        dz = Dr['mm'] * sstep(ta, tb, tv) * (1 - sstep(zbv + Dr['arris_keep'], Dr['z_hinge'], V[:, 2]))
        if variant == 'ctl_lean':
            dv = dv - CFG['controls']['lean_mm'] * (1 - np.clip((V[:, 2] - zbv) / 3.0, 0, 1)) * (V[:, 2] < 15.0)
        Vn = V.copy(); Vn[:, 0] += dv * ux; Yn = Y + dv * uY
        Vn[:, 1] = np.sign(V[:, 1]) * Yn; Vn[:, 2] -= dz
        set_co(skin, Vn)
        i0 = np.argmin(np.abs(S['taus'] - 0)); rep.update(
            tau_corner=[round(float(ta), 3), round(float(tb), 3)],
            delta_max=round(float(dv.max()), 3), delta_min=round(float(dv.min()), 3), drop_max=round(float(dz.max()), 3),
            crest_z={f'{t:g}': round(float(np.interp(t, S['taus'], S['zcs'])), 3) for t in (0, 10, 18, 22, 24, 26, 28, 32, 36, 40)},
            zbot={f'{t:g}': round(float(np.interp(t, S['taus'], S['zb'])), 3) for t in (0, 10, 18, 22, 24, 26, 28, 32, 36, 40)},
            delta_at_bottom={f'{t:g}': round(float(np.interp(t, S['taus'], S['D'][:, max(0, int((S['zb'][i0] - S['zs'][0]) / (S['zs'][1] - S['zs'][0])))])), 3)
                             for t in (0, 10, 18, 22, 24, 26, 28, 32, 36, 40)})
    after = {o.name: BP.geo_hash(o) for o in bpy.data.objects if o.type == 'MESH' and o.name not in (SKIN, STRIP)}
    rep['others_identical'] = after == others
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
    Path(out).with_suffix('.json').write_text(json.dumps(rep, indent=1))
    print('BUILD', json.dumps(rep), flush=True)


# ---------------------------------------------------------------- probe
def station_rays(tree, stations, kind, zs, far=85.0):
    """r(z) along -x (run, at y = -Y) or -|y| (side, at x): NaN where no hit"""
    R = np.full((len(stations), len(zs)), np.nan)
    for i, s in enumerate(stations):
        for j, z in enumerate(zs):
            if kind == 'run':
                h = tree.ray_cast(Vector((far, -s, z)), Vector((-1, 0, 0)), 40)
                R[i, j] = h[0].x if h[0] is not None else np.nan
            else:
                h = tree.ray_cast(Vector((s, -40.0, z)), Vector((0, 1, 0)), 20)
                R[i, j] = -h[0].y if h[0] is not None else np.nan
    return R


def arris(tree, s, kind, rface, zb):
    """corner-to-surface gap on the 45-degree ray into the lower arris (r, z plane) -> radius of a 90-degree fillet"""
    d = 1.5
    if kind == 'run':
        h0 = tree.ray_cast(Vector((rface - 0.25, -s, zb - 3)), Vector((0, 0, 1)), 6)
        zu = h0[0].z if h0[0] is not None else zb
        h = tree.ray_cast(Vector((rface + d, -s, zu - d)), Vector((-1, 0, 1)).normalized(), 5)
    else:
        h0 = tree.ray_cast(Vector((s, -(rface - 0.25), zb - 3)), Vector((0, 0, 1)), 6)
        zu = h0[0].z if h0[0] is not None else zb
        h = tree.ray_cast(Vector((s, -(rface + d), zu - d)), Vector((0, 1, 1)).normalized(), 5)
    gap = (h[3] - d * np.sqrt(2)) if h[0] is not None else np.nan
    return zu, gap, gap / (np.sqrt(2) - 1)


def project(P, cam):
    q = np.array(cam['rotation_quat_wxyz'], float); w, x, y, z = q / np.linalg.norm(q)
    Rm = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                   [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                   [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    pc = (P - np.array(cam['location'])) @ Rm; Wd, Ht = cam['width'], cam['height']
    f = cam['lens_mm'] / (cam.get('sensor_width_mm') or 36.0)
    u = Wd * (0.5 + f * pc[:, 0] / -pc[:, 2] - (cam.get('shift_x') or 0))
    v = Ht / 2 - Wd * (f * pc[:, 1] / -pc[:, 2] - (cam.get('shift_y') or 0))
    return u, v


def cmd_probe(out):
    St, Pc = CFG['stations'], CFG['p7']
    skin, strip = bpy.data.objects[SKIN], bpy.data.objects[STRIP]
    V, T = BP.mesh(skin); SV, ST = BP.mesh(strip); tr = bvh(V, T); st = bvh(SV, ST)
    zs = np.arange(9.0, 18.3, St['dz']); R = dict(zs=zs, V=V.astype(np.float32), T=T.astype(np.int32))
    rows = []
    for kind, ss in (('run', St['run_y']), ('side', St['side_x'])):
        A = station_rays(tr, ss, kind, zs); B = station_rays(st, ss, kind, zs)
        R['prof_' + kind] = A
        for i, s in enumerate(ss):
            hit = np.isfinite(A[i]); zb = zs[hit].min(); zt = zs[hit].max()
            zsb = zs[np.isfinite(B[i])].min() if np.isfinite(B[i]).any() else zt - 2.2
            f0, f1 = zb + St['foot'], zsb - St['top_below_strip']
            m = hit & (zs >= f0) & (zs <= f1); r = A[i]
            lean = float(np.interp(f1, zs[hit], r[hit]) - np.interp(f0, zs[hit], r[hit]))
            bulge = float(r[m].max() - r[m].min())
            rface = float(np.interp(zb + 0.6, zs[hit], r[hit]))
            zu, gap, rad = arris(tr, s, kind, rface, zb)
            rows.append([0 if kind == 'run' else 1, s, zb, zsb, zt, lean, bulge, rface, zu, gap, rad])
    R['stations'] = np.array(rows, float)
    cam = json.loads((REF / 'cameras' / Pc['camera']).read_text()); u, v = project(V, cam)
    sel = V[:, 1] < -26.0; edge = []
    for uc in Pc['u']:
        k = sel & (np.abs(u - uc) <= 4)
        edge.append(v[k].max() if k.any() else np.nan)
    R['p7_edge'] = np.array(edge)
    ys = np.arange(0, 28.01, 0.25); R['plan'] = BP.outline(V, T, ys + BP.EPS); R['plan_y'] = ys
    allx = [(o.matrix_world @ Vector(c)).x for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() for c in o.bound_box]
    R['L'] = np.array([max(allx), min(allx)])
    R['skin_z'] = np.array([V[:, 2].min(), V[:, 2].max()])
    # outer-face vertices (first hit of a ray coming in along each vertex's own direction), for the fold report
    _, _, ux, uY = polar(V[:, 0], np.abs(V[:, 1])); outer = np.zeros(len(V), bool)
    for i, p in enumerate(V):
        d = Vector((ux[i], np.sign(p[1]) * uY[i], 0.0)); h = tr.ray_cast(Vector(p) + 3.0 * d, -d, 3.2)
        outer[i] = h[0] is not None and abs(h[3] - 3.0) < 0.03
    R['outer'] = outer
    # strip seat: signed distance of every strip vertex to the skin (the strip is not moved, so it must not change)
    seat = np.full(len(SV), np.nan)
    for i, p in enumerate(SV):
        h = tr.find_nearest(Vector(p), 1.0)
        if h[0] is not None:
            seat[i] = h[3] if (Vector(p) - h[0]).dot(h[1]) >= 0 else -h[3]
    R['strip_seat'] = seat
    # symmetry
    neg = V[:, 1] < -0.05; dm = [tr.find_nearest(Vector((p[0], -p[1], p[2])))[3] for p in V[neg][::7]]
    R['sym'] = np.array([max(dm)])
    # penetration: skin vertices inside body, exhaust or wheels (nearest point within 0.6 mm, behind its face)
    pen = {}
    names = [o.name for o in bpy.data.objects if o.type == 'MESH' and (o.name in ('body', 'exhaust') or 'wheel' in o.name.lower() or 'tyre' in o.name.lower() or 'tire' in o.name.lower())]
    for nm in names:
        Vo, To = BP.mesh(bpy.data.objects[nm]); to = bvh(Vo, To); c = 0
        for p in V:
            h = to.find_nearest(Vector(p), 0.6)
            if h[0] is not None and (Vector(p) - h[0]).dot(h[1]) < 0:
                c += 1
        pen[nm] = c
    R['pen'] = np.array(json.dumps(pen))
    R['hashes'] = np.array(json.dumps({o.name: BP.geo_hash(o) for o in bpy.data.objects if o.type == 'MESH'}))
    np.savez_compressed(out, **R)
    led = str(Path(out).with_suffix('')) + '_bp.npz'
    BP.cmd_probe(led)
    print('PROBE', out, flush=True)


# ---------------------------------------------------------------- gates (plain python)
def tri_normals(V, T):
    a = V[T]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)


def evaluate(base, cand):
    G, Pc = CFG['gates'], CFG['p7']
    B, C = np.load(base), np.load(cand)
    Bl = np.load(base.replace('.npz', '_bp.npz')); Cl = np.load(cand.replace('.npz', '_bp.npz'))
    rows = []; sc = C['stations']; sb = B['stations']
    nm = lambda r: ('y %g' if r[0] == 0 else 'side x %g') % r[1]
    wl = np.argmax(np.abs(sc[:, 5])); wb = np.argmax(sc[:, 6])
    rows.append(('lean', 'G-R2 face lean (strip foot - lower foot) ' + ', '.join(f'{nm(r)}: {r[5]:+.2f}' for r in sc) +
                 f'; worst {sc[wl, 5]:+.3f} at {nm(sc[wl])} (|.| <= {G["lean_max"]})', np.abs(sc[:, 5]).max() <= G['lean_max']))
    rows.append(('bulge', 'G-R2 face bulge ' + ', '.join(f'{nm(r)}: {r[6]:.2f}' for r in sc) +
                 f'; worst {sc[wb, 6]:.3f} at {nm(sc[wb])} (<= {G["bulge_max"]})', sc[:, 6].max() <= G['bulge_max']))
    ra = sc[:, 10]; wa = np.nanargmax(ra)
    rows.append(('arris', 'lower arris radius ' + ', '.join(f'{nm(r)}: {r[10]:.2f}' for r in sc) +
                 f'; worst {ra[wa]:.2f} at {nm(sc[wa])} (<= {G["arris_r_max"]})', np.nanmax(ra) <= G['arris_r_max']))
    ph = np.array(Pc['photo_lower_edge_v'], float); e = (ph - C['p7_edge']) / Pc['px_per_mm']; eb = (ph - B['p7_edge']) / Pc['px_per_mm']
    rows.append(('p7_edge', 'P7 side-return lower edge, photo - model (mm, + = model high) ' + ', '.join(f'u {u}: {x:+.2f}' for u, x in zip(Pc['u'], e)) +
                 f'; worst {np.abs(e).max():.3f} (<= {G["p7_edge_tol"]}); Step 174 was {eb.min():+.2f}..{eb.max():+.2f}', np.abs(e).max() <= G['p7_edge_tol']))
    dep = lambda L: np.c_[L[:, 1] - L[:, 2], L[:, 4] - L[:, 5]]      # bumper outer top edge - body above it, both sides
    lb, lc = dep(Bl['ledge']), dep(Cl['ledge']); ly = Bl['ledge_y']; d = lc - lb; k = np.unravel_index(np.nanargmax(np.abs(d)), d.shape)
    rows.append(('ledge', f'ledge depth vs Step 174, worst {d[k]:+.3f} at y {ly[k[0]]:g}; '
                 f'Step 174 {np.nanmin(lb):.2f}..{np.nanmax(lb):.2f}, this {np.nanmin(lc):.2f}..{np.nanmax(lc):.2f} (|.| <= {G["ledge_tol"]})',
                 np.nanmax(np.abs(d)) <= G['ledge_tol']))
    rows.append(('exhaust', f'skin below z {BP.CFG["gates"]["exhaust_z"]:g} to the exhaust min {float(Cl["exhaust_min"]):.3f} (Step 174 {float(Bl["exhaust_min"]):.3f}; >= min(174, {BP.CFG["gates"]["exhaust_min"]}))',
                 float(Cl['exhaust_min']) >= min(float(Bl['exhaust_min']), BP.CFG['gates']['exhaust_min']) - 1e-6))
    c0, b0 = sc[(sc[:, 0] == 0) & (sc[:, 1] == 0)][0], sb[(sb[:, 0] == 0) & (sb[:, 1] == 0)][0]
    rows.append(('centre_bottom', f'centre lower edge z {c0[8]:.3f} vs Step 174 {b0[8]:.3f} (|.| <= {G["centre_bottom_tol"]})', abs(c0[8] - b0[8]) <= G['centre_bottom_tol']))
    fh, fb = c0[4] - c0[8], b0[4] - b0[8]
    rows.append(('face_h_centre', f'face height at the centre {fh:.3f} vs Step 174 {fb:.3f} (|.| <= {G["face_h_tol"]}); '
                 f'whole skin z extent (direct-rear outline incl. the side wrap) {np.ptp(C["skin_z"]):.2f} vs {np.ptp(B["skin_z"]):.2f}', abs(fh - fb) <= G['face_h_tol']))
    dp = np.abs(C['plan'] - B['plan']); rows.append(('plan', f'plan outline (whole-section max x) vs Step 174 max {np.nanmax(dp):.4f} (<= {G["plan_tol"]})', np.nanmax(dp) <= G['plan_tol']))
    rows.append(('L', f'overall length {C["L"][0] - C["L"][1]:.3f} vs Step 174 {B["L"][0] - B["L"][1]:.3f} (|.| <= {G["L_tol"]})', abs((C['L'][0] - C['L'][1]) - (B['L'][0] - B['L'][1])) <= G['L_tol']))
    same_topo = C['T'].shape == B['T'].shape and np.array_equal(C['T'], B['T'])
    if same_topo:
        cosang = (tri_normals(C['V'].astype(float), C['T']) * tri_normals(B['V'].astype(float), B['T'])).sum(1)
        turned = int((cosang < np.cos(np.radians(G['turn_deg']))).sum()); mt = float(np.degrees(np.arccos(np.clip(cosang.min(), -1, 1))))
    else:
        turned, mt = -1, float('nan')
    rows.append(('inverted', f'faces turned > {G["turn_deg"]:g} deg vs Step 174: {turned} (max turn {mt:.1f} deg)', turned == 0))
    if same_topo:
        (E, db, ab), (_, dc, ac) = edge_dihedrals(B['V'].astype(float), B['T']), edge_dihedrals(C['V'].astype(float), C['T'])
        ok = (ab >= G['fold_area_min']) & (ac >= G['fold_area_min']); inc = np.where(ok, dc - db, -np.inf); w = np.argmax(inc)
        fold = f'max {inc[w]:.1f} deg at {np.round(C["V"][E[w]].astype(float).mean(0), 2).tolist()} ({db[w]:.1f} -> {dc[w]:.1f}), {int((inc > G["fold_deg"]).sum())} edges over'
        fold_ok = inc[w] <= G['fold_deg']
    else:
        fold, fold_ok = 'topology differs', False
    rows.append(('fold', f'edge dihedral increase vs Step 174 (edges between faces >= {G["fold_area_min"]:g} mm2): {fold} (<= {G["fold_deg"]:g})', fold_ok))
    sb_, sc_ = B['strip_seat'], C['strip_seat']; ok = np.isfinite(sb_) & np.isfinite(sc_)
    ds = np.abs(sc_ - sb_)[ok] if ok.any() else np.array([np.inf]); lost = int((np.isfinite(sb_) & ~np.isfinite(sc_)).sum())
    rows.append(('strip_seat', f'strip-to-skin seat (signed, {ok.sum()} strip vertices within 1 mm) change vs Step 174 max {ds.max():.4f}, '
                 f'lost {lost}; this min {np.nanmin(sc_):+.3f} vs 174 {np.nanmin(sb_):+.3f} (change <= {G["seat_tol"]}, none lost)',
                 ds.max() <= G['seat_tol'] and lost == 0))
    rows.append(('symmetric', f'mirror distance max {float(C["sym"][0]):.4f} vs Step 174 {float(B["sym"][0]):.4f} (its tessellation is not mirrored; <= 174 + {G["sym_tol"]})',
                 float(C['sym'][0]) <= float(B['sym'][0]) + G['sym_tol']))
    pb, pc = json.loads(str(B['pen'])), json.loads(str(C['pen']))
    rows.append(('penetration', 'skin vertices inside ' + ', '.join(f'{k}: {pc[k]} (174 {pb.get(k)})' for k in pc), all(pc[k] <= pb.get(k, 0) for k in pc)))
    hb, hc = json.loads(str(B['hashes'])), json.loads(str(C['hashes']))
    diff = sorted(k for k in hc if hc[k] != hb.get(k))
    rows.append(('others', 'objects differing from Step 174: ' + (', '.join(diff) or 'none') + ' (only bumper_rear_skin allowed)', set(diff) <= {SKIN}))
    return rows


def edge_dihedrals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); ar = np.linalg.norm(n, axis=1) / 2; n = n / (2 * ar[:, None] + 1e-30)
    e = np.sort(np.stack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1).reshape(-1, 2), 1); f = np.repeat(np.arange(len(T)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; i = np.nonzero((e[1:] == e[:-1]).all(1))[0]; f0, f1 = f[i], f[i + 1]
    return e[i], np.degrees(np.arccos(np.clip((n[f0] * n[f1]).sum(1), -1, 1))), np.minimum(ar[f0], ar[f1])


def cmd_gates(base, cand, *ctls):
    rows = evaluate(base, cand); bad = 0
    for k, v, ok in rows:
        print('GATE', 'PASS' if ok else 'FAIL', k, '|', v); bad += not ok
    for c in ctls:
        fails = [k for k, v, ok in evaluate(base, c) if not ok]
        print('CONTROL', Path(c).stem, 'fails:', ', '.join(fails) or 'NOTHING')
    sys.exit(3 if bad else 0)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2], a[3] if len(a) > 3 else 'cand')
    elif a[0] == 'probe':
        cmd_probe(a[1])
    elif a[0] == 'gates':
        cmd_gates(*a[1:])
