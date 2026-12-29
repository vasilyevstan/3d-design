"""Rear-end plan warp (R63 BOOT preview 8), run after bootcorner.py and before paint2.py.

    Blender -b IN.blend --python-exit-code 1 -P bootwarp.py -- build OUT.blend [VARIANT] [--report OUT.json]
    Blender -b IN.blend --python-exit-code 1 -P bootwarp.py -- verify [VARIANT] [--report OUT.json]

The owner's photos (P2, P5, P6) show the lid's rear edge and the tail panel as STRAIGHT lines from shut to shut; the
model's rear end was bowed about 2 mm in plan (the centre further rearward), which reads as a pillow. One smooth plan
warp moves every rear-end object above the bumper's top (body, seam_core, shut_gap, tub, lamp and panel lenses;
never the bumper objects) rearward to straight target lines, keeping the centre (x_centre, the side photo, so the car
length is unchanged). Nothing moves inward in plan.

    dx(x, y, z) = D(|y|, z) * Fy(|y|) * Wx(x) * Wb(z)
    D: the measured bow of the lid edge (45 deg support point, even polynomial edge_fit) above z_mix[1], of the tail
       panel (support max x over panel_z, even polynomial panel_fit; blended to the edge's over panel_to_edge in |y|)
       below z_mix[0], linear in z between; |y| is clamped at y_shut, so outboard of the shut (the corner facet and
       the quarter tops) the shift is constant in y and z and the facet moves rigidly (stays flat, same face angle).
    Fy: 1 - smoothstep over y_fade (the rounded corner into the quarter sides).  Wx: smoothstep over x_fade (>= 12 mm,
       the quarters and deck stretch without a kink).  Wb: smoothstep over z_bottom (0 at the bumper's top).
    dz: the edge is also made level at z_edge (one height fitting the side photo's centre and the shut triangulation):
       dz = A(|y|) * ramp(z_lift)(z) * Fy * Wx, A chosen so the measured edge lands on z_edge; 0 at the tail panel.

The target lines (lid edge x = x_centre at z_edge; tail panel x = its measured centre) and the dx table are written
to the report for the bumper builder.

Gates: edge straightness (45 deg edge point per y over |y| <= edge_y within edge_tol of the target line in x and z);
centre change <= centre_tol; tail-panel straightness (support max x over |y| <= panel_y within panel_tol of its
centre); facet flatness (the corner facet's outer vertices: RMS to their own plane <= facet_tol) and face angle
(normal turn <= face_tol deg); no inverted faces; no new overlaps with the bumper objects (BVH overlap pairs
must not increase) and none between the moved objects that were apart; wall (nearest body-to-tub distance of the
moved outer vertices not below min(before, wall_min) - wall_tol).
Controls (never shipped): ctl_170 (no warp: Step 170's bowed edge and panel must fail both straightness gates),
ctl_overlap (the bumper left at Step 170 under the warped body: must add overlaps), ctl_wall (the tub moved twice as far, the body not: the
wall must thin), ctl_flip (30 moved faces inverted).

Preview 8c: the lamps are rigid. Each tail lamp (the lens object's island per side), each inset lamp of the tail panel
lens (its red faces per side) and the plate move by one translation + yaw, least-squares fitted to the field's dx at
the part's (y, z) outline; every other vertex within rigid.d0 of a part follows that part's rigid motion, blended back
to the field over rigid.blend (the seats, collar ledge and facet foot meet the lamp exactly). Gates: each part's shape
after best rigid alignment to before <= rigid.shape_tol; seat gap (outline vertex to nearest seat surface) not wider
than before + rigid.gap_tol. Control ctl_8b (the field alone on the lamps, preview 8b) must fail the shape gate.
"""
import json
import sys
from pathlib import Path

import numpy as np
import bpy
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE.parent / 'agents' / 'ref' / 'bootwarp.json').read_text())
P = CFG['design']


def sstep(e0, e1, v):
    t = np.clip((np.asarray(v, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def lin(e0, e1, v):
    return np.clip((np.asarray(v, float) - e0) / (e1 - e0), 0, 1)


def world_co(ob):
    me = ob.data; M = np.array(ob.matrix_world)
    c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
    return c @ M[:3, :3].T + M[:3, 3]


def set_world_co(ob, c):
    M = np.array(ob.matrix_world); Mi = np.linalg.inv(M)
    loc = c @ Mi[:3, :3].T + Mi[:3, 3]
    ob.data.vertices.foreach_set('co', loc.ravel()); ob.data.update()


def topo(me):
    nf = len(me.polygons)
    ls = np.empty(nf, np.int64); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(nf, np.int64); me.polygons.foreach_get('loop_total', lt)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    return ls, lt, lv


def face_normals(ls, lt, lv, co):
    c = np.add.reduceat(co[lv], ls) / lt[:, None]
    nxt = np.arange(len(lv)) + 1; end = ls + lt; nxt[end - 1] = ls
    a = co[lv] - np.repeat(c, lt, 0); b = co[lv[nxt]] - np.repeat(c, lt, 0)
    n = np.add.reduceat(np.cross(a, b), ls)
    L = np.linalg.norm(n, axis=1)
    return n / np.maximum(L, 1e-30)[:, None], L


def sub_bvh(co, ls, lt, lv, faces):
    if len(faces) == 0:
        return None
    pl = [lv[ls[f]:ls[f] + lt[f]].tolist() for f in faces]
    vv = np.unique(np.concatenate(pl)); rm = np.full(len(co), -1); rm[vv] = np.arange(len(vv))
    return BVHTree.FromPolygons(co[vv].tolist(), [[int(rm[v]) for v in p] for p in pl])


def face_mats(ob):
    mi = np.empty(len(ob.data.polygons), np.int64); ob.data.polygons.foreach_get('material_index', mi)
    names = np.array([(sl.material.name if sl.material else '') for sl in ob.material_slots] + [''])
    return names[np.minimum(mi, len(names) - 1)]


def lamp_parts(obs, before, topos):
    """rigid assemblies: each tail lamp (its whole lens object island per side: lenses, collar, optics, smoke, bars),
    each inset lamp of the tail panel lens (its red faces per side) and the plate (body plate faces); rows
    (name, object, vertex indices)"""
    R = P['rigid']; parts = []
    for n, mats, sides in ((R['lamp_obj'], None, (-1, 1)), (R['panel_obj'], R['panel_mats'], (-1, 1)),
                           ('body', R['plate_mats'], (0,))):
        co = before[n]; ls, lt, lv = topos[n]
        if mats is None:
            vs = np.arange(len(co))
        else:
            fm = face_mats(obs[n]); f = np.where(np.isin(fm, mats))[0]
            cen = np.add.reduceat(co[lv], ls)[f] / lt[f, None]; f = f[cen[:, 0] > R['x_min']]
            vs = np.unique(np.concatenate([lv[ls[i]:ls[i] + lt[i]] for i in f]))
        if sd_cut := (R.get('plate_zcut') if n == 'body' else None):
            # 8d: the recess frame above the plate (up to the lid shut) is regenerated with the lid, not rigid
            vs = vs[co[vs, 2] < sd_cut]
        for sd in sides:
            v = vs if sd == 0 else vs[co[vs, 1] * sd > 0]
            if len(v):
                parts.append(('%s%s' % (n, {-1: '_R', 1: '_L', 0: ''}[sd]), n, v))
    return parts


def outline(c, h=0.25):
    """vertices on the (y, z) outline of a part: per h-row of z its min/max y, per h-column of y its min/max z"""
    out = set()
    for a, b in ((2, 1), (1, 2)):
        k = np.round(c[:, a] / h).astype(int)
        for u in np.unique(k):
            m = np.where(k == u)[0]; out.add(int(m[c[m, b].argmin()])); out.add(int(m[c[m, b].argmax()]))
    return np.array(sorted(out))


def rigid_motion(c, d, c0=None, tz=None):
    """least-squares translation + yaw (about z through c0, default the points' centroid) to the field's displacement
    d at points c; dx = tx - th * (y - yc), dz = tz"""
    c0 = c.mean(0) if c0 is None else c0; A = np.stack([np.ones(len(c)), -(c[:, 1] - c0[1])], 1)
    tx, th = np.linalg.lstsq(A, d[:, 0], rcond=None)[0]; tz = float(d[:, 2].mean()) if tz is None else tz
    return dict(c0=c0, t=np.array([tx, 0.0, tz]), th=float(th))


def inset_flat(c, Qline, Uc, fdx):
    """Step 172: an inset lamp regenerated flat in plan (no yaw, no rigid motion). Its Step 170 lens is curved in plan:
    at every height z the lens's plan line (max x per 0.25 |y| bin) is fitted x = b0 + b1 |y|, b1 smoothed over z
    (rigid.inset_flat.k_deg). dx = a + k(z) (|y| - inset[0]), k = -b1, flattens every row onto a line parallel to the
    straight rear; a = panel_Q's mean over the span minus the flattening's mean (the lens sits on the Step 171 panel
    line on average). Over the lens top (inset_flat.z_top) dx blends to the lid's U(|y|) so the lens top and the panel
    strip above it stay where Step 170 had them against the lid foot (no stair). y and z are kept: the rear-view outline
    and ribs are Step 170's."""
    F = P['rigid']['inset_flat']; i0, i1 = P['rigid']['inset']; ya = np.abs(c[:, 1]); q0, sl = Qline
    zs, ks, ws = [], [], []
    for z in np.arange(c[:, 2].min(), c[:, 2].max(), F['dz']):
        s = (c[:, 2] >= z) & (c[:, 2] < z + F['dz']); rows = []
        for y in np.arange(i0 + 0.2, i1 - 0.2, 0.25):
            t = s & (ya >= y) & (ya < y + 0.25)
            if t.any():
                rows.append([y + 0.125, c[t, 0].max()])
        if len(rows) >= F['min_rows']:
            rows = np.array(rows); zs.append(z + F['dz'] / 2); ks.append(-np.polyfit(rows[:, 0], rows[:, 1], 1)[0]); ws.append(len(rows))
    kp = np.polyfit(zs, ks, F['k_deg'], w=ws); kz = lambda z: np.polyval(kp, np.clip(z, min(zs), max(zs)))
    kbar = float(np.average(ks, weights=ws)); a = q0 + (sl - kbar) * (i1 - i0) / 2
    # the level at every height: the field's mean over the lens at that height (its seat keeps a zero mean residual)
    za, aa = [], []
    for z in np.arange(c[:, 2].min(), c[:, 2].max(), F['dz']):
        s = (c[:, 2] >= z) & (c[:, 2] < z + F['dz'])
        if s.sum() >= 4:
            za.append(z + F['dz'] / 2); aa.append(float(np.mean(fdx[s] - kz(c[s, 2]) * (ya[s] - i0))))
    ap = np.polyfit(za, aa, F['a_deg'])
    if F.get('level') == 'outer':
        # the outer end meets the rigid tail lamp's translation at every height (no step at the junction)
        ap = np.array([0.0] * F['a_deg'] + [0.0]); ap[-1] = 0.0
        ap = np.polyfit(za, [TLV[0] - float(kz(z)) * (i1 - i0) for z in za], F['a_deg'])
    fx0 = lambda p: np.polyval(ap, np.clip(p[:, 2], min(za), max(za))) + kz(p[:, 2]) * (np.clip(np.abs(p[:, 1]), i0, i1) - i0)
    et = F.get('end_tl')
    if et:
        # the outer end blends from the flat line into the tail lamp's rigid translation over |y| in end_tl, so the
        # inset's end wall and its seat meet the tail lamp's inner end (no fold, notch or sliver at the junction); the
        # straightness gate's span ends before it. Seats follow (part of fxy)
        fxy = lambda p: fx0(p) + sstep(et[0], et[1], np.abs(p[:, 1])) * (TLV[0] - fx0(p))
    else:
        fxy = fx0
    dx = fxy(c)
    # beyond the red span (end walls, rim) the lens blends back to the field the neighbouring seats take
    ew = endw(ya); dx = dx + ew * (fdx - dx)
    if Uc is not None and F.get('z_top'):
        t = sstep(*F['z_top'], c[:, 2]); dx = (1 - t) * dx + t * np.interp(ya, *Uc)
    return dict(c0=c.mean(0), t=np.zeros(3), th=0.0, flat=dict(a=a, kp=kp, Uc=Uc), dx=dx, fxy=fxy,
                info=dict(a=round(a, 4), a_z=[[round(z, 2), round(v, 4)] for z, v in zip(za[::4], aa[::4])], k_mean=round(kbar, 4), k_z=[[round(z, 2), round(k, 4)] for z, k in zip(zs, ks)]))


def endw(ya):
    """0 over the inset lens's red span, 1 at rigid.inset_flat.end_w outside either end (C1)"""
    i0, i1 = P['rigid']['inset']; w = P['rigid']['inset_flat'].get('end_w')
    if not w:
        return np.zeros(len(ya))
    if isinstance(w, list):
        # outer end only: over [w0, w1] the lens and its seat blend from flat into the field the tail lamp's seat takes
        return sstep(w[0], w[1], ya)
    return np.maximum(sstep(i1, i1 + w, ya), 1 - sstep(i0 - w, i0, ya))


def inset_straight(c):
    """per gate band (rigid.inset_flat.gate_z): the lens's plan line (max x per 0.25 |y| bin over the span less 0.3 at
    each end, running median of 3) against a line parallel to the straight rear (constant x): max |x - median x|"""
    F = P['rigid']['inset_flat']; i0, i1 = P['rigid']['inset']; ya = np.abs(c[:, 1]); out = []
    for z0, z1 in F['gate_z']:
        s = (c[:, 2] >= z0) & (c[:, 2] < z1); x = []
        for y in np.arange(i0 + 0.3, i1 - 0.3, 0.25):
            t = s & (ya >= y) & (ya < y + 0.25)
            if t.any():
                x.append(c[t, 0].max())
        x = np.array(x); xm = np.array([np.median(x[max(0, i - 1):i + 2]) for i in range(len(x))])
        out.append(round(float(np.abs(xm - np.median(xm)).max()), 4))
    return out


def apply_rigid(m, p):
    if 'dx' in m:
        return p + np.stack([m['dx'], np.zeros(len(p)), np.zeros(len(p))], 1)
    ct, st = np.cos(m['th']), np.sin(m['th']); q = p - m['c0']
    return m['c0'] + m['t'] + np.stack([ct * q[:, 0] - st * q[:, 1], st * q[:, 0] + ct * q[:, 1], q[:, 2]], 1)


def rigidify(obs, before, topos, disp, variant, TL, Qline=None):
    """lamps rigid (preview 8c, ruling E). Each tail lamp translates by TL (no yaw), the panel's bow at the lamp's
    inner end; the field already equals TL at every height over and outboard of the lamps (sections). The inset lamps
    and the plate move by the least-squares translation + yaw to the field at their outline. Every other vertex within
    d0 of a part moves with it, blended back to the field over [d0, d0 + blend] by a partition of unity over the parts."""
    from mathutils.kdtree import KDTree
    R = P['rigid']; parts = lamp_parts(obs, before, topos); mot = []; info = {}
    for name, n, v in parts:
        c = before[n][v]; o = v[outline(c)]
        if n == R['lamp_obj'] and TL is not None:
            m = dict(c0=c.mean(0), t=np.array([TL, 0.0, 0.0]), th=0.0)
        elif TL is not None:
            # the inset lamps and the plate take panel_Q exactly: the plate its constant, the insets its line
            q0, sl = Qline; i0 = R['inset'][0]; c0 = c.mean(0)
            if n == R['panel_obj'] and R.get('inset_flat') and variant != 'ctl_171':
                m = inset_flat(c, Qline, FLAT_U[0], disp[n][v, 0])
            elif n == R['panel_obj'] and UE[0] is not None and R.get('inset_to_U'):
                # 8d: the inset lamps follow the regenerated lid's shift U along their top (linear fit over their span)
                sd = np.sign(c0[1]); yy = np.linspace(R['inset'][0], R['inset'][1], 40)
                b1, a1 = np.polyfit(yy, np.interp(yy, *UE[0]), 1)
                m = dict(c0=c0, t=np.array([a1 + b1 * abs(c0[1]), 0.0, 0.0]), th=float(-sd * np.arcsin(b1)))
            elif n == R['panel_obj']:
                sd = np.sign(c0[1]); th = -sd * np.arcsin(sl)
                m = dict(c0=c0, t=np.array([q0 + sl * (abs(c0[1]) - i0), 0.0, 0.0]), th=float(th))
            else:
                m = dict(c0=c0, t=np.array([q0, 0.0, 0.0]), th=0.0)
        else:
            m = rigid_motion(before[n][o], disp[n][o])
        mot.append(m)
        info[name] = dict(n=int(len(v)), fit_points=int(len(o)), yaw_deg=round(float(np.degrees(m['th'])), 3),
                          t=m['t'].round(3).tolist(), centroid=m['c0'].round(2).tolist())
        if 'dx' in m:
            info[name].update(flat=m['info'], dx_range=[round(float(m['dx'].min()), 3), round(float(m['dx'].max()), 3)])
    if variant == 'ctl_8b':
        return parts, info
    fd = {n: disp[n].copy() for n in disp}
    own = {n: np.zeros(len(before[n]), bool) for n in disp}
    for (name, n, v), m in zip(parts, mot):
        disp[n][v] = apply_rigid(m, before[n][v]) - before[n][v]; own[n][v] = True
    kds = []
    for _, n, v in parts:
        kd = KDTree(len(v))
        for i, p in enumerate(before[n][v]):
            kd.insert(p.tolist(), i)
        kd.balance(); kds.append(kd)
    allp = np.concatenate([before[n][v] for _, n, v in parts])
    lo = allp.min(0) - R['d0'] - R['blend']; hi = allp.max(0) + R['d0'] + R['blend']
    for n in disp:
        c = before[n]; idx = np.where(np.all((c > lo) & (c < hi), 1) & ~own[n])[0]
        if not len(idx):
            continue
        # the part's plan residual against the field (rigid minus field in plan, averaged over the k_near nearest part
        # vertices: a yaw is not extrapolated) is carried into its surroundings, in full within d0 (the seat meets the part) and faded to 0
        # over [d0, d0 + blend]; partition of unity over the parts
        W = np.zeros((len(idx), len(parts))); RD = np.zeros((len(parts), len(idx), 3)); DK = np.full((len(idx), len(parts)), 1e3)
        for k, (kd, (_, pn, pv)) in enumerate(zip(kds, parts)):
            res = disp[pn][pv, :2] - fd[pn][pv, :2]; kn = R['k_near']; fx = mot[k].get('fxy')
            for r, p in enumerate(c[idx]):
                f = kd.find_n(p.tolist(), kn); d = np.array([q[2] for q in f]); j = np.array([q[1] for q in f])
                g = np.exp(-((d - d[0]) / R['k_sigma']) ** 2)
                W[r, k] = 1 - sstep(R['d0'], R['d0'] + R['blend'], d[0]); DK[r, k] = d[0]; RD[k, r, :2] = (g[:, None] * res[j]).sum(0) / g.sum()
            if fx is not None:
                # Step 172: a flat inset lamp's seat takes the lamp's own dx(y, z) (a smooth field, not a neighbour average)
                RD[k, :, 0] = (fx(c[idx]) - fd[n][idx, 0]) * (1 - endw(np.abs(c[idx, 1]))); RD[k, :, 1] = 0
            # the plan dy of a yawed part is carried only within its own width (outboard it would push the seat into the next part)
            ym = np.abs(before[pn][pv, 1]).max(); RD[k, :, 1] *= 1 - sstep(ym, ym + 0.3, np.abs(c[idx, 1]))
        W *= (1 - sstep(*P['panel_to_face'], c[idx, 2]))[:, None]  # the lid face keeps the field
        S = W.sum(1); sel = S > 0; idx, W, S, RD, DK = idx[sel], W[sel], S[sel], RD[:, sel], DK[sel]
        Wn = W / np.maximum(S, 1)[:, None]
        if R.get('near_tau'):
            # where two parts' seats meet (inset lamp beside the plate or the tail lamp) the nearer part dominates, so
            # each seat takes its own part's motion instead of the average; a lone part's seat is unchanged
            DB = DK.copy()
            if R.get('inset_bias'):
                # the body backing and pocket wall at a flat inset lamp's ends follow the inset (its lens sits on them)
                for k, mk in enumerate(mot):
                    if mk.get('fxy') is not None:
                        DB[:, k] -= R['inset_bias'] * (c[idx, 2] < R.get('inset_bias_z', 1e9))
            tau = R.get('near_tau_obj', {}).get(n, R['near_tau'])  # the lens's own housing between two parts blends smoothly (no folds)
            sh = W * np.exp(-(DB - DB.min(1, keepdims=True)) / tau); sh /= np.maximum(sh.sum(1, keepdims=True), 1e-12)
            Wn = np.minimum(S, 1)[:, None] * sh
        disp[n][idx] = fd[n][idx] + (Wn.T[:, :, None] * RD).sum(0)
    return parts, info


def kabsch_dev(a, b):
    """worst residual (mm) of b after its best rigid alignment to a"""
    ca, cb = a.mean(0), b.mean(0); U, _, Vt = np.linalg.svd((b - cb).T @ (a - ca))
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]); Rm = U @ D @ Vt
    return float(np.linalg.norm((b - cb) @ Rm + ca - a, axis=1).max())


def seat_gaps(parts, before, after, topos, n_max=3000):
    """per part: distance from each outline vertex to the nearest seat surface (moved faces near the part, not the
    part's own), before and after"""
    out = {}
    for name, n, v in parts:
        own = np.zeros(len(before[n]), bool); own[v] = True
        c = before[n][v]; o = v[outline(c)][::max(1, len(v[outline(c)]) // n_max)]
        lo = c.min(0) - 1.5; hi = c.max(0) + 1.5; g = []
        for src in (before, after):
            trees = []
            for m in ('body', n) if n != 'body' else ('body',):
                ls, lt, lv = topos[m]; cen = np.add.reduceat(before[m][lv], ls) / lt[:, None]
                f = np.where(np.all((cen > lo) & (cen < hi), 1))[0]
                if m == n:
                    f = f[~np.array([own[lv[ls[i]:ls[i] + lt[i]]].any() for i in f], bool)]
                t = sub_bvh(src[m], ls, lt, lv, f)
                if t:
                    trees.append(t)
            g.append(np.array([min(t.find_nearest(src[n][i].tolist())[3] for t in trees) for i in o]))
        out[name] = g + [before[n][o]]
    return out


def evenfit(y, v, rng, deg):
    m = np.abs(y) <= rng
    A = np.stack([y[m] ** (2 * k) for k in range(deg + 1)], 1)
    c = np.linalg.lstsq(A, v[m], rcond=None)[0]
    return lambda q: sum(ck * np.asarray(q, float) ** (2 * k) for k, ck in enumerate(c))


def edge_points(objs):
    """45 deg support point (max x + z) of the lid edge per 0.5 mm y bin: rows (y, x, z)."""
    co = objs['body']; m = (co[:, 0] > 64) & (co[:, 2] > 29) & (co[:, 2] < 32.6) & (np.abs(co[:, 1]) <= 20.0)
    c = co[m]; out = []
    for y in np.arange(-19.5, 19.51, 0.5):
        s = np.abs(c[:, 1] - y) < 0.2
        if s.any():
            i = np.argmax(c[s, 0] + c[s, 2]); out.append([y, c[s][i, 0], c[s][i, 2]])
    return np.array(out)


def panel_points(objs, zr=None):
    zr = zr or P['panel_z']
    pts = [objs['body']] + [objs[k] for k in objs if 'lens' in k]
    c = np.concatenate(pts); m = (c[:, 2] >= zr[0]) & (c[:, 2] <= zr[1]) & (c[:, 0] > 64) & \
        (np.abs(c[:, 1]) <= 20.0)
    c = c[m]; out = []
    for y in np.arange(-19.5, 19.51, 0.5):
        s = np.abs(c[:, 1] - y) < 0.2
        if s.any():
            out.append([y, c[s, 0].max()])
    return np.array(out)


def lamp_blend(ya):
    """0 inboard, 1 from the inset lamps' outer end (rigid.lamp_blend[1]) outboard: C1 over >= 3 mm in |y|"""
    return sstep(*P['rigid']['lamp_blend'], ya)


def sections(objs, Pf, TL=None, raw=False, fit=None):
    """Plan bow of every horizontal section above the tail panel (below panel_to_face the panel envelope's bow, z-constant): D(|y|, z) = x_fit(0, z) - x_fit(|y|, z) (support max x per y bin, even
    polynomial sec_fit), smoothed along z (sec_sigma levels); outboard of the shut the facet's z band takes the
    mean of D(y_shut, z) over the facet band at every z, so the corner end translates rigidly (stays flat, does not turn)."""
    c = np.concatenate([objs['body']] + [objs[k] for k in objs if 'lens' in k])
    c = c[(c[:, 0] > 64) & (np.abs(c[:, 1]) <= P['y_shut'] + 0.3)]
    zl = np.arange(*P['sec_z']); yg = np.arange(0, P['y_shut'] + 1e-6, 0.1); D = np.zeros((len(zl), len(yg)))
    for i, z in enumerate(zl):
        cz = c[np.abs(c[:, 2] - z) < 0.12]; pts = []
        for y in np.arange(-19.5, 19.51, 0.5):
            m = np.abs(cz[:, 1] - y) < 0.2
            if m.any():
                pts.append([y, cz[m, 0].max()])
        pts = np.array(pts); f = evenfit(pts[:, 0], pts[:, 1], *(fit or P['sec_fit']))
        D[i] = f(0) - f(yg) if raw else np.maximum(f(0) - f(yg), 0)
    k = np.exp(-0.5 * (np.arange(-3, 4) / P['sec_sigma']) ** 2); k /= k.sum()
    Dp = np.pad(D, ((3, 3), (0, 0)), mode='edge'); D = sum(k[j] * Dp[j:j + len(zl)] for j in range(7))
    if raw:
        return D
    t = sstep(*P2F[0], zl)[:, None]
    if TL is None:
        D = (1 - t) * np.maximum(Pf(0) - Pf(yg), 0)[None, :] + t * D
        fz = P['facet_z']; m = (zl >= fz[0]) & (zl <= fz[1])
        R = D[:, -1] - D[m, -1].mean()
        D = D - np.outer(R, sstep(*P['panel_to_edge'], yg))
    else:
        s = lamp_blend(yg)[None, :]
        D = (1 - t) * panel_Q(yg, Pf, TL)[None, :] + t * ((1 - s) * D + s * TL)
    return zl, yg, D


def panel_Q(y, Pf, TL):
    """the tail panel's plan shift under rigid lamps: the plate's translation (the panel bow's mean) over the plate
    (|y| <= inset[0]), linear across
    the inset lamps (one rigid yaw) to TL at their outer end (inset[1]), TL over the tail lamps; corners rounded
    over +-q_round mm (C1)"""
    i0, i1 = P['rigid']['inset']; yy = np.linspace(0, i0, 30)
    q0 = float(np.mean(np.maximum(Pf(0) - Pf(yy), 0))); sl = (TL - q0) / (i1 - i0)  # = run()'s Qline
    y = np.abs(np.asarray(y, float)); bow = np.full(len(y), q0)
    lin_ = q0 + sl * (y - i0)
    rr = P['rigid']['q_round']; a = sstep(i0 - rr, i0 + rr, y); b = sstep(i1 - rr, i1 + rr, y)
    return (1 - a) * bow + a * ((1 - b) * lin_ + b * TL)


def interp_D(S, ya, z):
    zl, yg, D = S
    zi = np.clip((z - zl[0]) / (zl[1] - zl[0]), 0, len(zl) - 1.000001); i0 = zi.astype(int); tz = zi - i0
    yi = np.clip(ya / (yg[1] - yg[0]), 0, len(yg) - 1.000001); j0 = yi.astype(int); ty = yi - j0
    i1 = np.minimum(i0 + 1, len(zl) - 1); j1 = np.minimum(j0 + 1, len(yg) - 1)
    return ((1 - tz) * ((1 - ty) * D[i0, j0] + ty * D[i0, j1]) + tz * ((1 - ty) * D[i1, j0] + ty * D[i1, j1]))


LOW = None
P2F = [None]
UE = [None]
FLAT_U = [None]
TLV = [None]
VAR = [None]
PANEL = [None]


def low_line(c, zr, ymax=28.0, dy=0.25):
    m = (c[:, 2] > zr[0]) & (c[:, 2] < zr[1]) & (c[:, 0] > 60); out = []
    for y in np.arange(0, ymax + 1e-9, dy):
        q = m & (np.abs(np.abs(c[:, 1]) - y) < 0.5)
        if q.any():
            out.append([y, c[q, 0].max()])
    return np.array(out)


def low_shift(body, TL):
    """the plan shift of the low band: the body line at low.z_line straightened to its centre, smoothed (local
    quadratic, low.sigma), soft-capped at the tail lamps' translation TL (soft min, low.k) so it meets the upper
    bands' plateau with no hump"""
    L = P['low']; ln = low_line(body, L['z_line']); y, x = ln[:, 0], ln[:, 1]
    xs = np.empty(len(y))
    for t in range(len(y)):
        w = np.sqrt(np.exp(-0.5 * ((y - y[t]) / L['sigma']) ** 2)); B = np.stack([np.ones_like(y), y - y[t], (y - y[t]) ** 2], 1)
        xs[t] = np.linalg.lstsq(B * w[:, None], x * w, rcond=None)[0][0]
    bow = np.maximum(xs[0] - xs, 0); k = L['k']
    D = -k * np.logaddexp(-bow / k, -TL / k) + k * np.log1p(np.exp(-TL / k))
    yg = np.arange(0, P['y_shut'] + 1e-9, 0.05)
    return yg, np.interp(yg, y, np.maximum(D, 0))


def field(c, S, Zf, variant, cx=None, cz=None):
    ya = np.minimum(np.abs(c[:, 1]), P['y_shut'])
    D = interp_D(S, ya, c[:, 2])
    if PANEL[0] is not None:
        # 8d: the panel's outer rows (up to its top at z <= 27.40) keep the panel's own shift exactly; the 0.25 section
        # grid smeared the panel-to-face blend down over them and sheared them into downward-facing slivers at |y| 8-13
        t = sstep(*P['regen']['p2f'], c[:, 2]); D = (1 - t) * np.interp(ya, *PANEL[0]) + t * D
    if cx and variant == 'ctl_8b':
        w = lin(*P['z_lift'], c[:, 2]); w = w + sstep(*P['panel_to_edge'], ya) * (1 - w)
        D = D + cx(ya) * w
    elif cx:
        D = D + cx(np.minimum(ya, P['edge_y'])) * lin(*P['z_lift'], c[:, 2]) * (1 - lamp_blend(ya))
    if LOW is not None:
        # 8d: at and above the bumper ledge (z <= low.z[0]) the body's own plan line (low.z_line) is straightened,
        # blended C1 in z into the upper bands over low.z
        wl = 1 - sstep(*P['low']['z'], c[:, 2]); D = (1 - wl) * D + wl * np.interp(ya, *LOW)
    D = np.maximum(D, 0)
    Fy = 1 - sstep(*P['y_fade'], np.abs(c[:, 1]))
    Wx = sstep(*P['x_fade'], c[:, 0])
    # 8c: no fade in z (the field runs down to the bumper top; the bumper builder applies the same field)
    Wb = sstep(*P['z_bottom'], c[:, 2]) if variant == 'ctl_8b' else np.ones(len(c))
    dx = D * Fy * Wx * Wb
    ez = Zf(ya); A = (P['z_edge'] - ez + (cz(ya) if cz else 0)) / np.maximum(lin(*P['z_lift'], ez), 1e-3)
    dz = A * lin(*P['z_lift'], c[:, 2]) * Fy * Wx
    return dx, dz


def overlaps(cos, topos, a, b, box, where=None):
    def bv(k):
        co = cos[k]; ls, lt, lv = topos[k]
        cen = np.add.reduceat(co[lv], ls) / lt[:, None]
        f = np.where((cen[:, 0] > box[0]) & (cen[:, 2] > box[1]) & (cen[:, 2] < box[2]))[0]
        return sub_bvh(co, ls, lt, lv, f), cen[f]
    (A, ca), (B, cb) = bv(a), bv(b)
    if A is None or B is None:
        return 0
    pr = A.overlap(B)
    if where is not None and pr:
        where.extend(ca[[p[0] for p in pr[:4]]].round(2).tolist())
        if CFG.get('debug'):
            ua = sorted(set(p[0] for p in pr)); ub = sorted(set(p[1] for p in pr))
            where.append(dict(na=len(ua), nb=len(ub), ca=ca[ua][:6].round(3).tolist(), cb_min=cb[ub].min(0).round(3).tolist(), cb_max=cb[ub].max(0).round(3).tolist()))
    return len(pr)


def measure(objs):
    E = edge_points(objs); Pp = panel_points(objs)
    me_ = np.abs(E[:, 0]) <= P['edge_y']; mp = np.abs(Pp[:, 0]) <= P['panel_y']
    xc = float(np.interp(0, E[:, 0], E[:, 1]))
    dxe = E[me_, 1] - P['x_centre']; dze = E[me_, 2] - P['z_edge']
    pc = float(np.interp(0, Pp[:, 0], Pp[:, 1])); dp = Pp[mp, 1] - pc
    fd = []; FX = []; FP = []
    for z in P['face_z']:
        Fp = panel_points(objs, (z - 0.12, z + 0.12)); mf = np.abs(Fp[:, 0]) <= P['edge_y']
        fd.append(np.abs(Fp[mf, 1] - float(np.interp(0, Fp[:, 0], Fp[:, 1]))).max())
        FX.append(np.interp(P['lean_y'], Fp[:, 0], Fp[:, 1]))
        FP.append(Fp.round(3).tolist())
    FX = np.array(FX); zf = np.array(P['face_z'])
    lean = [float(np.degrees(np.arctan(np.polyfit(zf, FX[:, j], 1)[0]))) for j in range(len(P['lean_y']))]
    # lid edge shortfall outboard of the straight span: target line minus edge x (rolled back = positive)
    mo = (np.abs(E[:, 0]) > P['edge_y']) & (np.abs(E[:, 0]) <= P['y_shut'] - 0.8)
    sf = P['x_centre'] - E[mo, 1]
    po = (np.abs(Pp[:, 0]) > P['panel_y']); pe = Pp[po, 1] - pc
    return dict(edge_centre_x=round(xc, 3), edge_dx_max=round(float(np.abs(dxe).max()), 3),
                edge_dx_at=float(E[me_, 0][np.argmax(np.abs(dxe))]), edge_dz_max=round(float(np.abs(dze).max()), 3),
                edge_dz_at=float(E[me_, 0][np.argmax(np.abs(dze))]), panel_centre_x=round(pc, 3),
                panel_dev_max=round(float(np.abs(dp).max()), 3), face_dev=[round(float(v), 3) for v in fd], panel_dev_at=float(Pp[mp, 0][np.argmax(np.abs(dp))]),
                lean_deg=[round(v, 2) for v in lean], edge_shortfall_max=round(float(sf.max()), 3),
                edge_shortfall=np.stack([E[mo, 0], sf], 1).round(3).tolist(),
                panel_end_dev=[round(float(pe.min()), 3), round(float(pe.max()), 3)],
                face_prof=FP, edge=E.round(3).tolist(), panel=Pp.round(3).tolist())


def facet_sel(co, s):
    b = P['facet_box']
    m = np.where((co[:, 0] > b[0]) & (co[:, 0] < b[1]) & (s * co[:, 1] > b[2]) & (s * co[:, 1] < b[3]) &
                 (co[:, 2] > b[4]) & (co[:, 2] < b[5]))[0]
    key = np.round(co[m, 1] / 0.25).astype(int) * 1000 + np.round(co[m, 2] / 0.25).astype(int)
    mx = {}
    for k, x in zip(key, co[m, 0]):
        mx[k] = max(mx.get(k, -1e9), x)
    m = m[co[m, 0] > np.array([mx[k] for k in key]) - 0.03]
    for _ in range(4):
        c0 = co[m].mean(0); n = np.linalg.svd(co[m] - c0)[2][2]
        r = np.abs((co[m] - c0) @ n); m = m[r < max(0.03, 3 * np.sqrt((r ** 2).mean()))]
    return m


def plane(co, m):
    c0 = co[m].mean(0); n = np.linalg.svd(co[m] - c0)[2][2]
    n = n if n[0] > 0 else -n
    return n, float(np.sqrt((((co[m] - c0) @ n) ** 2).mean()))


def regen_lid(before, disp, obs, rep, topos=None):
    """preview 8d: the lid's rear face, lip, edge and deck are regenerated as one fair surface instead of being warped
    section by section: every lid vertex (above the lower shut groove, inboard of the side shuts) takes
    dx = U(|y|) * Wx(x), one C2-smooth plan curve U for the whole lid, so each lid section keeps Step 170's section
    exactly (lean, curvature, lip and edge roll translate as a whole); dz stays the field's (smooth, level edge).
    U is the field's dx at the edge band, Gaussian-smoothed in |y|, then corrected so the 45 deg edge point lands on
    the straight target over |y| <= edge_y (the end roll-back is the field's). The shear against the tail panel,
    plate and inset tops (rigid) goes into the shut groove: the lid weight is smoothstep over regen.z_groove, so the
    lid foot stands proud of the panel by U - panel shift (reported as shut_step)."""
    R = dict(P['regen']); yg = np.arange(0, R['y_end'][1] + 0.5, R['dy'])
    if VAR[0] in R.get('variants', {}):
        R.update(R['variants'][VAR[0]])  # a control's regen settings (ctl_171: Step 171's band)
    nb = before['body']; d = disp['body']
    m = (nb[:, 0] > 64) & (nb[:, 2] > R['edge_band'][0]) & (nb[:, 2] < R['edge_band'][1]) & (np.abs(nb[:, 1]) <= yg[-1])
    ya = np.abs(nb[m, 1]); bi = np.minimum((ya / R['dy']).astype(int), len(yg) - 1)
    sm = np.bincount(bi, d[m, 0], len(yg)); ct = np.bincount(bi, None, len(yg)); ok = ct > 0
    raw = np.interp(yg, yg[ok], sm[ok] / ct[ok])

    def gsm(v, sig):
        k = np.arange(-int(4 * sig / R['dy']), int(4 * sig / R['dy']) + 1) * R['dy']; k = np.exp(-0.5 * (k / sig) ** 2)
        vp = np.concatenate([v[1:len(k) // 2 + 1][::-1], v, np.full(len(k) // 2, v[-1])])  # even in y at 0
        return np.convolve(vp, k / k.sum(), 'valid')
    U = gsm(raw, R['sigma'])
    Wx_b = sstep(*P['x_fade'], nb[:, 0])
    depth = np.zeros(len(nb))
    if R.get('slit_z'):
        # depth behind the outer surface: the max x of the body in the same (y, z) cell (0.2 x 0.3 mm) minus x
        q = (nb[:, 0] > 60) & (nb[:, 2] > 26.8) & (nb[:, 2] < 28.6)
        ky = np.floor(nb[:, 1] / 0.2).astype(int); kz = np.floor(nb[:, 2] / 0.3).astype(int)
        key = ky * 100000 + kz; mx = {}
        for k_, x_ in zip(key[q], nb[q, 0]):
            if x_ > mx.get(k_, -1e9):
                mx[k_] = x_
        depth[q] = np.array([mx[k_] for k_ in key[q]]) - nb[q, 0]

    lidw = None
    if R.get('flood') and topos is not None:
        # the lid's own vertices: flood over the outer surface (depth < slit_depth) from the lid face down to its foot;
        # the shut slit (interior) stops it, so the label follows the foot's real height at every y (27.44-27.66)
        ls, lt, lv = topos['body']; nxt = np.arange(len(lv)) + 1; nxt[ls + lt - 1] = ls
        e = np.unique(np.sort(np.stack([lv, lv[nxt]], 1), 1), axis=0)
        ok = (nb[:, 0] > 60) & (np.abs(nb[:, 1]) < R['y_end'][1] + 0.5) & (nb[:, 2] > R['flood'][0]) & \
             ((depth < R['slit_depth']) | (nb[:, 2] > R['flood'][1]))
        lab = ok & (nb[:, 2] > R['flood'][1])
        ee = e[ok[e[:, 0]] & ok[e[:, 1]]]
        for _ in range(400):
            new = lab.copy(); new[ee[lab[ee[:, 0]], 1]] = True; new[ee[lab[ee[:, 1]], 0]] = True
            if new.sum() == lab.sum():
                break
            lab = new
        lidw = lab.astype(float); deg = np.bincount(e.ravel(), minlength=len(nb)).astype(float)
        for _ in range(R['flood_smooth']):
            acc = np.bincount(e[:, 0], lidw[e[:, 1]], len(nb)) + np.bincount(e[:, 1], lidw[e[:, 0]], len(nb))
            lidw = np.where(nb[:, 2] > R['flood'][1], lidw, (lidw + acc) / (1 + deg))
        rep.setdefault('regen_dbg', {})['flood'] = [int(lab.sum()), int((ok & (nb[:, 2] < 27.7)).sum())]

    def apply(Ut):
        out = {}
        for n in disp:
            if 'lens' in n and not (R['band'].get('z_full_inset') and n == P['rigid']['panel_obj']):
                continue
            c = before[n]; ya_ = np.abs(c[:, 1])
            w = sstep(*R['z_groove'], c[:, 2])
            if R.get('band'):
                # 8d: the panel's top band and the recess frame above the plate/inset tops are regenerated with the
                # lid: U at the shut, blended down to the rigid parts' tops (band.z_plate / band.z_inset)
                bd = R['band']; zlo = bd['z_plate'] + (bd['z_inset'] - bd['z_plate']) * sstep(*bd['y_sw'], ya_)
                zhi = R['z_groove'][0]
                if bd.get('z_full_inset'):
                    # Step 172: over the flat inset lamps the strip from their top tier up to the panel top takes the
                    # lid's U fully by z_full_inset (the lid foot and the panel top above the lamps move together)
                    zp = bd.get('z_full_plate', zhi); zhi = zp + (bd['z_full_inset'] - zp) * sstep(*bd['y_sw'], ya_)
                    if bd.get('y_out'):
                        # outboard of the inset lamps (the tail lamp's top and its seat) the band is Step 171's again
                        yo = sstep(*bd['y_out'][:2], ya_); zlo = zlo + (bd['y_out'][2] - zlo) * yo
                        zhi = zhi + (R['z_groove'][0] - zhi) * yo; zhi = np.maximum(zhi, zlo + 0.05)
                w = np.maximum(w, sstep(0, 1, (c[:, 2] - zlo) / (zhi - zlo)))
                if 'lens' in n:
                    w = np.where(c[:, 2] > zlo, w, 0.0)
            if n == 'body' and R.get('slit_z'):
                # the slit's hidden back wall and the lid's inner skin (deeper than slit_depth behind the outer
                # surface) take the shear over a taller band, so the wall leans instead of folding over
                if lidw is not None:
                    w = np.where(c[:, 2] < R['flood'][1], lidw, w)
                w = np.where(depth > R['slit_depth'], sstep(*R['slit_z'], c[:, 2]), w)
            w = w * (1 - sstep(*R['y_end'], ya_)) * (c[:, 0] > 60)
            dn = disp[n].copy()
            tgt = np.interp(ya_, yg, Ut)
            if R.get('flush') and PANEL[0] is not None:
                # variant: the lid foot stays flush with the panel (its shift Q) and the face leans to the edge
                qy = np.interp(ya_, *PANEL[0]); tgt = qy + (tgt - qy) * sstep(*R['flush'], c[:, 2])
            dn[:, 0] = (1 - w) * dn[:, 0] + w * tgt * sstep(*P['x_fade'], c[:, 0])
            dn[:, 1] = (1 - w) * dn[:, 1]
            out[n] = dn
        return out
    for _ in range(R['iter']):
        sel = (nb[:, 0] > 64) & (nb[:, 2] > 28.5)
        q = nb[sel] + apply(U)['body'][sel]
        E = edge_points({'body': q}); e = np.abs(E[:, 0])
        r = P['x_centre'] - E[:, 1]
        ro = np.interp(yg, np.sort(np.unique(e)), [r[e == v].mean() for v in np.sort(np.unique(e))])
        U = U + gsm(ro * (1 - sstep(P['edge_y'], P['edge_y'] + R['corr_fade'], yg)), R['sigma'])
    if R.get('tail_sigma'):
        # a final wider fairing: the lip and the lower shut follow U, and the edge has headroom for it
        U = gsm(U, R['tail_sigma'])
    new = apply(U)
    fb = R.get('band', {}).get('follow_body')
    if fb and topos is not None and P['rigid']['panel_obj'] in new:
        # Step 172: the coarse body face over the inset lens top interpolates its corners' dx linearly; the lens top
        # under it follows that face (barycentric on Step 170's face, within follow_body[4] of it) over follow_body[0:2] in z, fading
        # out over [2:4] where the band's U takes over, so it stays under it
        from mathutils.bvhtree import BVHTree
        from mathutils.interpolate import poly_3d_calc
        from mathutils import Vector
        ln = P['rigid']['panel_obj']; c = before[ln]; t = sstep(*fb[:2], c[:, 2]) * (1 - sstep(*fb[2:4], c[:, 2]))
        fr = R['band'].get('follow_rim')
        if fr:
            # the housing/rim (every face but the red lens's) in the body's pocket also follows the body's faces, faded in
            # from the red lens over follow_rim[1:3] (the red lens itself stays flat)
            from mathutils.kdtree import KDTree
            me = obs[ln].data; red = set(i for i, m in enumerate(me.materials) if m and 'red' in m.name.lower())
            rv = sorted({v for p_ in me.polygons if p_.material_index in red for v in p_.vertices})
            kd = KDTree(len(rv))
            for j, v in enumerate(rv):
                kd.insert(c[v].tolist(), j)
            kd.balance(); dr = np.array([kd.find(p_.tolist())[2] for p_ in c])
            t = np.maximum(t, sstep(fr[1], fr[2], dr) * (c[:, 0] > 68)); fb = list(fb[:4]) + [max(fb[4], fr[0])] + list(fb[5:])
        et = P['rigid'].get('inset_flat', {}).get('end_tl')
        if et:
            # over the outer-end blend into the tail lamp the whole lens follows the body's faces too (their corners take
            # the blend; the lens's fine chords would otherwise cut the coarse faces)
            t = np.maximum(t, sstep(et[0] - 0.2, et[0], np.abs(c[:, 1])) * (c[:, 0] > 68))
        sel = np.where(t > 0)[0]
        ls, lt, lv = topos['body']; cen = np.add.reduceat(nb[lv], ls) / lt[:, None]
        fs = np.where((cen[:, 0] > 68) & (np.abs(cen[:, 1]) < 19) & (cen[:, 2] > 17.5))[0]
        polys = [lv[ls[f]:ls[f] + lt[f]].tolist() for f in fs]
        bvh = BVHTree.FromPolygons([Vector(v) for v in nb.tolist()], polys)
        na = nb + new['body']; bva = BVHTree.FromPolygons([Vector(v) for v in na.tolist()], polys)
        for i in sel:
            # x-ray through the body's face at the vertex's (y, z), before and after: the vertex keeps its x offset from
            # the face (in front stays in front, whatever the face's triangulation)
            o = Vector((c[i, 0] + 3.0, c[i, 1], c[i, 2])); hb = bvh.ray_cast(o, Vector((-1, 0, 0)), 6.0)
            if hb[0] is None or abs(c[i, 0] - hb[0].x) > fb[4]:
                continue
            o2 = Vector((c[i, 0] + 5.0, c[i, 1], c[i, 2])); ha = bva.ray_cast(o2, Vector((-1, 0, 0)), 10.0)
            if ha[0] is None:
                continue
            off = c[i, 0] - hb[0].x
            if len(fb) > 5 and off > 0:
                # a trim standing proud of the body stands follow_body[5] further out (faded in over its first 0.02 so
                # the order in x is kept; not on the end wall outboard of the lens): the coarse body's band crease bends outward under the fine trim, whose chords
                # would otherwise cut it
                off = off + fb[5] * float(sstep(0.0, 0.02, np.array([off]))[0]) * (abs(c[i, 1]) < P['rigid']['inset'][1] + 0.2)
            bx = ha[0].x + off - c[i, 0]
            new[ln][i, 0] = (1 - t[i]) * new[ln][i, 0] + t[i] * bx
    for n in new:
        disp[n] = new[n]
    rep['regen'] = dict(U=np.stack([yg, U], 1)[::5].round(4).tolist(),
                        U_smooth_dev=round(float(np.abs(U - gsm(U, R['sigma'])).max()), 4))
    return yg, U


def recess_hidden(before, disp, topos, rep):
    """Step 172b: the inset lens's housing keeps its own smooth flat dx (no coarse-body facets printed on it); the body
    skin hidden right behind it (an x-ray from the body vertex rearward meets the lens within rigid.recess[1]) steps
    forward so it stays rigid.recess[0] behind the lens at every vertex, so its coarse chords never cut the fine lens"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    mg, reach = P['rigid']['recess'][:2]; fl = (P['rigid']['recess'][2:] or [-0.05])[0]; ln = P['rigid']['panel_obj']
    la = before[ln] + disp[ln]; ls, lt, lv = topos[ln]
    bvh = BVHTree.FromPolygons([Vector(v) for v in la.tolist()], np.split(lv, ls[1:]))
    ba = before['body'] + disp['body']
    sel = np.where((ba[:, 0] > 68) & (np.abs(ba[:, 1]) > 5) & (np.abs(ba[:, 1]) < 18.6) & (ba[:, 2] > 18) & (ba[:, 2] < 27.8))[0]
    n = 0; dmax = 0.0
    for i in sel:
        h = bvh.ray_cast(Vector((ba[i, 0] - 0.5, ba[i, 1], ba[i, 2])), Vector((1, 0, 0)), reach + 0.5)
        if h[0] is None:
            continue
        gap = h[0].x - ba[i, 0]
        if fl < gap < mg:
            disp['body'][i, 0] -= mg - gap; n += 1; dmax = max(dmax, mg - gap)
    rep['recess'] = dict(n=n, max=round(dmax, 4))


def lid_gates(before, after, topos, rep, U=None):
    """8d gates: added crease over Step 170 on the lid face patch; lip fairness (crest x per y bin against its own
    Gaussian-smoothed line); lower shut line (lid foot x per y bin against its smoothed line)"""
    R = P['regen']; g = {}
    ls, lt, lv = topos['body']; b, a = before['body'], after['body']
    n0, _ = face_normals(ls, lt, lv, b); n1, _ = face_normals(ls, lt, lv, a)
    cen = np.add.reduceat(b[lv], ls) / lt[:, None]
    pb = R['patch']
    sel = (cen[:, 0] > 64) & (np.abs(cen[:, 1]) <= pb[0]) & (cen[:, 2] > pb[1]) & (cen[:, 2] < pb[2]) & (n0[:, 0] > 0.5)
    nxt = np.arange(len(lv)) + 1; nxt[ls + lt - 1] = ls; fi = np.repeat(np.arange(len(ls)), lt)
    e = np.sort(np.stack([lv, lv[nxt]], 1), 1); key = e[:, 0] * 10 ** 7 + e[:, 1]
    o = np.argsort(key); k = key[o]; f = fi[o]; same = k[1:] == k[:-1]; f1 = f[:-1][same]; f2 = f[1:][same]
    mm = sel[f1] & sel[f2]; f1, f2 = f1[mm], f2[mm]
    d0 = np.degrees(np.arccos(np.clip((n0[f1] * n0[f2]).sum(1), -1, 1)))
    d1 = np.degrees(np.arccos(np.clip((n1[f1] * n1[f2]).sum(1), -1, 1)))
    add = d1 - d0; j = int(np.argmax(add))
    g['crease_added_max'] = round(float(add[j]), 2); g['crease_added_at'] = cen[f1[j]].round(2).tolist()
    g['crease_abs_max'] = [round(float(d0.max()), 2), round(float(d1.max()), 2)]
    if add[j] > R['crease_tol']:
        rep['fail'].append('lid face fairness: crease added %.1f deg at %s (> %.1f)' % (add[j], g['crease_added_at'], R['crease_tol']))

    def line(c, zr, ym, nx=None):
        # the same material points before and after: the band is selected on Step 170's z
        mk = (b[:, 0] > 64) & (b[:, 2] > zr[0]) & (b[:, 2] < zr[1]) & (np.abs(c[:, 1]) <= ym)
        yb = np.arange(-ym, ym + 1e-9, R['line_dy']); out = []
        for y in yb:
            s = mk & (np.abs(c[:, 1] - y) < R['line_dy'] / 2)
            if s.any():
                # the crest vertex at its own y, not the bin centre (the line slopes ~0.2 near the shuts)
                iv = np.flatnonzero(s)[int(c[s, 0].argmax())]; out.append([c[iv, 1], c[iv, 0]])
        out = np.array(out); y_, x_ = out[:, 0], out[:, 1]
        # its own fair line: a local quadratic (Gaussian-weighted, line_sigma) at every bin, exact at the ends
        xs = np.empty(len(y_))
        for t in range(len(y_)):
            wq = np.sqrt(np.exp(-0.5 * ((y_ - y_[t]) / R['line_sigma']) ** 2)); B = np.stack([np.ones_like(y_), y_ - y_[t], (y_ - y_[t]) ** 2], 1)
            xs[t] = np.linalg.lstsq(B * wq[:, None], x_ * wq, rcond=None)[0][0]
        r = x_ - xs; i = int(np.abs(r).argmax())
        return round(float(abs(r[i])), 4), round(float(y_[i]), 2), out
    for nm, zr, ym, tol in (('lip', R['lip_z'], R['lip_y'], R['lip_tol']), ('shut', R['shut_z'], R['shut_y'], R['shut_tol'])):
        dv0, _, _ = line(b, zr, ym); dv, at, ln = line(a, zr, ym)
        g[nm + '_dev'] = [dv0, dv]; g[nm + '_at'] = at; g[nm + '_line'] = ln.round(3).tolist()
        if dv > tol:
            rep['fail'].append('%s line fairness: %.4f at y %.2f (> %.3f)' % (nm, dv, at, tol))
    if R.get('stair'):
        # Step 172: lid foot (max x in shut_z) minus panel top (max x of body + lenses in stair.panel_z), after minus
        # before, per line_dy bin over stair.y; the same material points (selected on the input's z)
        St = R['stair']; lens = [k for k in before if 'lens' in k]
        def prof(src, zr, objs):
            c = np.concatenate([src[k] for k in objs]); c0 = np.concatenate([before[k] for k in objs])
            mk = (c0[:, 0] > 64) & (c0[:, 2] > zr[0]) & (c0[:, 2] < zr[1])
            yb = np.concatenate([-np.arange(St['y'][1], St['y'][0] - 1e-9, -R['line_dy']), np.arange(St['y'][0], St['y'][1] + 1e-9, R['line_dy'])]); o = []
            for y in yb:
                s_ = mk & (np.abs(c0[:, 1] - y) < R['line_dy'] / 2)
                o.append(c[s_, 0].max() if s_.any() else np.nan)
            return yb, np.array(o)
        yb, f0 = prof(before, R['shut_z'], ['body']); _, f1 = prof(after, R['shut_z'], ['body'])
        _, p0 = prof(before, St['panel_z'], ['body'] + lens); _, p1 = prof(after, St['panel_z'], ['body'] + lens)
        st = (f1 - p1) - (f0 - p0); ok = ~np.isnan(st); i = int(np.nanargmax(np.abs(st)))
        g['stair_max'] = round(float(abs(st[i])), 3); g['stair_at'] = float(yb[i])
        g['stair'] = np.stack([yb[ok], st[ok]], 1)[::2].round(3).tolist()
        if abs(st[i]) > St['tol']:
            rep['fail'].append('lid foot stair-step: %.3f at y %.2f (> %.2f)' % (abs(st[i]), yb[i], St['tol']))
    rep['lid_gates'] = g


def run(variant, out, report):
    names = [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name not in P['skip']]
    obs = {}
    for n in names:
        o = bpy.data.objects[n]; c = world_co(o)
        if len(c) and c[:, 0].max() > P['x_fade'][0] and c[:, 2].max() > P['z_select']:
            obs[n] = o
    before = {n: world_co(o) for n, o in obs.items()}
    for b in P['bumpers']:
        before[b] = world_co(bpy.data.objects[b])
    topos = {n: topo(bpy.data.objects[n].data) for n in before}
    rep = dict(variant=variant, objects=sorted(obs), fail=[]); VAR[0] = variant
    rep['before'] = measure(before)
    E = np.array(rep['before']['edge']); Pp = np.array(rep['before']['panel'])
    Zf = evenfit(E[:, 0], E[:, 2], *P['edge_fit']); Pf = evenfit(Pp[:, 0], Pp[:, 1], *P['panel_fit'])
    ie = P['rigid']['inner_span']; TL = None
    if variant != 'ctl_8b':
        yy = np.linspace(ie[0], ie[1], 22); TL = float(np.mean(Pf(0) - Pf(yy)))
    rep['TL'] = TL; Qline = None
    if TL is not None:
        i0, i1 = P['rigid']['inset']; q0 = float(np.mean(np.maximum(Pf(0) - Pf(np.linspace(0, i0, 30)), 0)))
        Qline = (q0, (TL - q0) / (i1 - i0)); rep['Qline'] = Qline
    # 8d: the panel-to-face blend of the field sits in the shut groove (above the panel's outer rows, which it sheared
    # into downward-facing slivers at |y| 8-13); the lid above it is regenerated anyway
    P2F[0] = P['panel_to_face']
    S = sections(before, Pf, TL)
    PANEL[0] = None
    if P.get('regen') and TL is not None and variant not in ('ctl_8c', 'ctl_8b', 'ctl_170'):
        PANEL[0] = (S[1], panel_Q(S[1], Pf, TL))
    global LOW
    LOW = low_shift(before['body'], TL) if (P.get('low') and TL is not None and variant != 'ctl_8c') else None
    if TL is not None:
        # the face sections straighten to their own fit; correct each level by the bow left after the field
        # (straight span only: (1 - lamp_blend); above the panel: panel_to_face)
        zl, yg, D = S; lens = [k for k in before if 'lens' in k]
        wz = sstep(*P2F[0], zl)[:, None] * (1 - sstep(P['edge_y'] - 2, P['rigid']['lamp_blend'][0], yg))[None, :]
        for _ in range(P['rigid']['face_iter']):
            q = {}
            for k in ['body'] + lens:
                q[k] = before[k].copy(); q[k][:, 0] += field(before[k], (zl, yg, D), Zf, variant)[0]
            D = D + wz * sections(q, Pf, raw=True, fit=(P['edge_y'], P['sec_fit'][1]))
        S = (zl, yg, D)
    yt = np.array([0, 4, 8, 12, 16, 18, 19.5, 20.3, 22, 24, 25.5, 26.5, 27.5, 28.2])
    # the 45 deg point shifts with dz and the fits leave a ripple: correct the edge field by the measured residual
    cx = cz = None; nb = before['body']; ib = np.where((nb[:, 0] > 64) & (nb[:, 2] > 28.5))[0]
    for _ in range(P['corr'][0]):
        q = nb[ib].copy(); dx, dz = field(q, S, Zf, variant, cx, cz); q[:, 0] += dx; q[:, 2] += dz
        Ea = edge_points({'body': q})
        rx = evenfit(Ea[:, 0], Ea[:, 1] - P['x_centre'], 19.5 if variant == 'ctl_8b' else P['edge_y'], P['corr'][1])
        rz = evenfit(Ea[:, 0], Ea[:, 2] - P['z_edge'], 19.5, P['corr'][1])
        cx = (lambda a, b: lambda y: (a(y) if a else 0) - b(y))(cx, rx)
        cz = (lambda a, b: lambda y: (a(y) if a else 0) - b(y))(cz, rz)
    disp = {}
    for n in obs:
        if variant != 'ctl_170' and not (variant == 'ctl_wall' and n == 'body'):
            dx, dz = field(before[n], S, Zf, variant, cx, cz)
            disp[n] = np.stack([2 * dx if variant == 'ctl_wall' else dx, np.zeros_like(dx), dz], 1)
    parts = []
    UE[0] = None
    if P.get('regen', {}).get('band') and variant not in ('ctl_170', 'ctl_wall', 'ctl_8b', 'ctl_8c', 'dbg_norigid'):
        yq = np.arange(0, 21.0, 0.05); q = np.stack([np.full_like(yq, 72.0), yq, np.full_like(yq, 30.65)], 1)
        UE[0] = (yq, field(q, S, Zf, variant, cx, cz)[0])
    FLAT_U[0] = None; TLV[0] = TL
    if P['rigid'].get('inset_flat') and UE[0] is not None:
        # Step 172: the lid's final U (a dry run of the regeneration) for the flat inset lamps' tops
        FLAT_U[0] = regen_lid(before, {n: disp[n].copy() for n in disp}, obs, {}, topos)
    if variant not in ('ctl_170', 'ctl_wall', 'dbg_norigid'):
        parts, rep['rigid'] = rigidify(obs, before, topos, disp, variant, TL, Qline)
    if P.get('regen') and variant not in ('ctl_170', 'ctl_wall', 'ctl_8b', 'ctl_8c', 'dbg_norigid'):
        regen_lid(before, disp, obs, rep, topos)
        if P['rigid'].get('recess') and variant != 'ctl_171':
            recess_hidden(before, disp, topos, rep)
    after = {}
    for n in before:
        c = before[n].copy()
        if n in disp:
            c = c + disp[n]
            set_world_co(obs[n], c)
        elif n in P['bumpers'] and variant not in ('ctl_overlap', 'ctl_170', 'ctl_8b'):
            # gates only, never saved: the bumper as the bumper builder moves it (the same field)
            c[:, 0] += field(c, S, Zf, variant, cx, cz)[0]
        after[n] = c
    for z in (24.0, 30.8):
        q = np.stack([np.full(len(yt), 70.0), yt, np.full(len(yt), z)], 1)
        rep['dx_table_z%.1f' % z] = np.stack([yt, field(q, S, Zf, 'cand', cx, cz)[0]], 1).round(3).tolist()
    # the field per height band (x 70, Wx = 1, Fy included) for the bumper builder; bumper_dx dense at the bumper height
    yb = np.round(np.arange(0, 29.5001, 0.5), 3); rep['dx_bands'] = {}
    for z in (16.0, 17.7, 20.0, 22.0, 24.0, 26.0, 27.3, 28.0, 28.6, 29.4, 30.2, 30.8):
        q = np.stack([np.full(len(yb), 70.0), yb, np.full(len(yb), z)], 1)
        rep['dx_bands']['%.1f' % z] = np.stack([yb, field(q, S, Zf, 'cand', cx, cz)[0]], 1).round(4).tolist()
    yd = np.round(np.arange(0, 29.5001, 0.05), 3); q = np.stack([np.full(len(yd), 70.0), yd, np.full(len(yd), 16.0)], 1)
    rep['bumper_dx'] = np.stack([yd, field(q, S, Zf, 'cand', cx, cz)[0]], 1).round(4).tolist()
    rep['target'] = dict(edge_line=dict(x=P['x_centre'], z=P['z_edge']),
                         panel_line=dict(x=round(float(Pf(0)), 3), z=P['panel_z']),
                         panel_fit_x=[round(float(Pf(y)), 3) for y in (0, 8, 16, 19.5)])
    if variant == 'ctl_flip':
        me = obs['body'].data; mv = np.abs(after['body'] - before['body']).sum(1) > 1e-4; k = 0
        for fc in me.polygons:
            if k >= 30:
                break
            if mv[fc.vertices[0]] and fc.index % 97 == 0:
                fc.flip(); k += 1
        me.update(); topos['body_flipped'] = topo(me)
    rep['after'] = measure(after)
    a = rep['after']
    if a['edge_dx_max'] > P['edge_tol'] or a['edge_dz_max'] > P['edge_tol']:
        rep['fail'].append('edge straightness: dx %.3f at y %s, dz %.3f at y %s (> %.2f)' % (
            a['edge_dx_max'], a['edge_dx_at'], a['edge_dz_max'], a['edge_dz_at'], P['edge_tol']))
    if abs(a['edge_centre_x'] - rep['before']['edge_centre_x']) > P['centre_tol']:
        rep['fail'].append('centre moved %.3f' % (a['edge_centre_x'] - rep['before']['edge_centre_x']))
    if P.get('rigid') and variant != 'ctl_8b':
        if a['edge_shortfall_max'] > P['rigid']['shortfall_tol']:
            rep['fail'].append('lid edge end shortfall %.3f (> %.2f)' % (a['edge_shortfall_max'], P['rigid']['shortfall_tol']))
        dl = np.abs(np.array(a['lean_deg']) - np.array(rep['before']['lean_deg']))
        if dl.max() > P['rigid']['lean_tol']:
            rep['fail'].append('face lean changed %.2f deg at y %s (> %.1f)' % (dl.max(), P['lean_y'][int(dl.argmax())], P['rigid']['lean_tol']))
    if max(a['face_dev']) > P['panel_tol']:
        rep['fail'].append('lid face straightness: %s at z %s (> %.2f)' % (a['face_dev'], P['face_z'], P['panel_tol']))
    if a['panel_dev_max'] > P['panel_tol']:
        rep['fail'].append('panel straightness: %.3f at y %s (> %.2f)' % (a['panel_dev_max'], a['panel_dev_at'], P['panel_tol']))
    # rigid lamps: shape after best rigid alignment, seat gaps
    if parts:
        sg = seat_gaps(parts, before, after, topos)
        for name, n, v in parts:
            dev = kabsch_dev(before[n][v], after[n][v]); g0, g1, go = sg[name]; j = int((g1 - g0).argmax())
            rep['rigid'][name].update(shape_dev=round(dev, 4), gap_before_max=round(float(g0.max()), 3),
                                      gap_after_max=round(float(g1.max()), 3), gap_worst_change=round(float(g1[j] - g0[j]), 3),
                                      gap_worst_at=go[j].round(2).tolist())
            if n == P['rigid']['panel_obj'] and P['rigid'].get('inset_flat'):
                # Step 172: a regenerated inset lamp is judged on its plan straightness, not on rigid shape
                st0, st1 = inset_straight(before[n][v]), inset_straight(after[n][v])
                rep['rigid'][name].update(straight_before=st0, straight_after=st1)
                if dev > P['rigid']['shape_tol'] and 'flat' not in rep['rigid'][name]:
                    rep['fail'].append('lamp shape %s: %.3f after rigid alignment (> %.2f)' % (name, dev, P['rigid']['shape_tol']))
                if max(st1) > P['rigid']['inset_flat']['tol']:
                    rep['fail'].append('inset lens plan straightness %s: %s (> %.2f)' % (name, st1, P['rigid']['inset_flat']['tol']))
            elif dev > P['rigid']['shape_tol']:
                rep['fail'].append('lamp shape %s: %.3f after rigid alignment (> %.2f)' % (name, dev, P['rigid']['shape_tol']))
            if g1[j] - g0[j] > P['rigid']['gap_tol'] and n != 'body':
                rep['fail'].append('seat gap %s: +%.3f (> %.2f)' % (name, g1[j] - g0[j], P['rigid']['gap_tol']))
    if P.get('regen'):
        lid_gates(before, after, topos, rep)
    if P.get('low'):
        L = P['low']; g = {}
        for k_, src in (('before', before), ('after', after)):
            ln = low_line(src['body'], L['z_line']); x0 = ln[0, 1]; st = np.abs(ln[:, 0]) <= L['y_straight']
            g[k_] = dict(dev=round(float(np.abs(ln[st, 1] - x0).max()), 3), hump=round(float((ln[:, 1] - x0).max()), 3),
                         line=ln[::4].round(3).tolist())
        rep['low_line'] = g
        if g['after']['dev'] > L['tol'] or g['after']['hump'] > L['tol']:
            rep['fail'].append('low body line z %s: dev %.3f, hump %.3f (> %.2f)' % (L['z_line'], g['after']['dev'], g['after']['hump'], L['tol']))
    # inverted faces / folds over all moved objects
    inv = 0
    for n in obs:
        ls, lt, lv = topos[n]
        n1, L1 = face_normals(ls, lt, lv, before[n]); n2, L2 = face_normals(ls, lt, lv, after[n])
        if n == 'body' and variant == 'ctl_flip':
            n2, L2 = face_normals(*topos['body_flipped'], after[n])
        nxt = np.arange(len(lv)) + 1; nxt[ls + lt - 1] = ls
        el = np.maximum.reduceat(np.linalg.norm(before[n][lv[nxt]] - before[n][lv], axis=1), ls)
        needle = L1 < P['needle'] * el ** 2
        ok = (L1 > 1e-12) & ~needle
        fl = np.where(needle & ((n1 * n2).sum(1) < 0))[0]
        if len(fl):
            rep.setdefault('needles_flipped', {})[n] = [int(len(fl)), round(float((L1[fl] / el[fl]).max()), 5)]
        bad = np.where(ok & ((n1 * n2).sum(1) < 0))[0]; inv += len(bad)
        if len(bad):
            cen = np.add.reduceat(before[n][lv], ls)[bad] / lt[bad, None]
            rep.setdefault('inverted_at', {})[n] = [cen[:5].round(2).tolist(), L1[bad][:5].tolist()]
            if CFG.get('debug'):
                rep.setdefault('inv_dbg', {})[n] = [[before[n][lv[ls[f]:ls[f] + lt[f]]].round(4).tolist(),
                                                     after[n][lv[ls[f]:ls[f] + lt[f]]].round(4).tolist(),
                                                     n1[f].round(3).tolist(), n2[f].round(3).tolist()] for f in bad[3:8]]
    rep['inverted'] = inv
    if inv:
        rep['fail'].append('%d inverted faces' % inv)
    # facet
    for s in (-1, 1):
        m = facet_sel(before['body'], s)
        n0, r0 = plane(before['body'], m); n1_, r1 = plane(after['body'], m)
        ang = float(np.degrees(np.arccos(np.clip(n0 @ n1_, -1, 1))))
        rep['facet_%d' % s] = dict(n=int(len(m)), rms_before=round(r0, 4), rms_after=round(r1, 4), turn_deg=round(ang, 3))
        if r1 > P['facet_tol'] or ang > P['face_tol']:
            rep['fail'].append('facet side %d: rms %.4f, turn %.2f deg' % (s, r1, ang))
    # overlaps
    ov = {}
    pairs = [(n, b) for n in obs for b in P['bumpers']] + [('body', n) for n in obs if 'lens' in n] + [('body', 'tub')]
    for a_, b_ in pairs:
        o0 = overlaps(before, topos, a_, b_, (62, 12, 22) if b_ in P['bumpers'] else (62, 17, 33))
        wh = []
        o1 = overlaps(after, topos, a_, b_, (62, 12, 22) if b_ in P['bumpers'] else (62, 17, 33), wh)
        if o1 > o0:
            rep.setdefault('overlap_at', {})['%s|%s' % (a_, b_)] = wh
        ov['%s|%s' % (a_, b_)] = [o0, o1]
        if o1 > o0:
            rep['fail'].append('new overlaps %s/%s: %d -> %d' % (a_, b_, o0, o1))
    rep['overlaps'] = ov
    # wall
    ls, lt, lv = topos['tub']; tb0 = BVHTree.FromPolygons(before['tub'].tolist(), np.split(lv, ls[1:]))
    tb1 = BVHTree.FromPolygons(after['tub'].tolist(), np.split(lv, ls[1:]))
    mv = np.where((before['body'][:, 0] > 60) & (before['body'][:, 2] > 18) & (np.abs(before['body'][:, 1]) < 28))[0]
    mv = mv[::max(1, len(mv) // 6000)]

    r0 = [tb0.find_nearest(p.tolist()) for p in before['body'][mv]]
    keep = [i for i, q in enumerate(r0) if q[3] > 0.05]
    mv = mv[keep]; r0 = [r0[i] for i in keep]
    w0 = np.array([q[3] for q in r0]); w1 = np.empty(len(mv))
    for k, (i, q) in enumerate(zip(mv, r0)):
        p = after['body'][i]; d = (np.array(q[0]) - before['body'][i]) / q[3]
        f = tb1.ray_cast(p.tolist(), d.tolist(), 10.0); b = tb1.ray_cast(p.tolist(), (-d).tolist(), 10.0)
        df = f[3] if f[0] is not None else 1e9; db = b[3] if b[0] is not None else 1e9
        w1[k] = df if df <= db else -db
    thin = (w1 < np.minimum(w0, P['wall_min']) - P['wall_tol'])
    rep['wall'] = dict(n=int(len(mv)), min_before=round(float(w0.min()), 3), min_after=round(float(w1.min()), 3),
                       thinned=int(thin.sum()))
    if thin.any():
        rep['fail'].append('wall: %d sampled vertices thinner (min %.3f)' % (thin.sum(), w1.min()))
    # bumper clearance for agent B: body rear x vs bumper top x just above the bumper
    bb = before['bumper_rear_skin']; cl = []
    for y in (0, 8, 16, 19.5, 22, 24, 26):
        sb = (np.abs(bb[:, 1] - y) < 0.3) & (bb[:, 2] > 17.0)
        for nm, src in (('before', before['body']), ('after', after['body'])):
            sbody = (np.abs(src[:, 1] - y) < 0.3) & (src[:, 2] > 17.7) & (src[:, 2] < 19.0)
            cl.append(dict(y=y, src=nm, body_x=round(float(src[sbody, 0].max()), 3) if sbody.any() else None,
                           bumper_top_x=round(float(bb[sb, 0].max()), 3) if sb.any() else None))
    rep['bumper_clearance'] = cl
    for k in ('edge', 'panel'):
        rep['before'].pop(k + '_pts', None)
    slim = {k: v for k, v in rep.items() if k not in ('before', 'after')}
    slim.update({k: {kk: vv for kk, vv in rep[k].items() if kk not in ('edge', 'panel')} for k in ('before', 'after')})
    print('BOOTWARP', json.dumps(slim))
    if report:
        Path(report).write_text(json.dumps(rep, indent=1))
    if rep['fail'] and variant == 'cand' and not CFG.get('keep'):
        sys.exit('bootwarp audit failed: ' + '; '.join(rep['fail']))
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=out)


def main(argv):
    rep = None
    if '--report' in argv:
        rep = argv[argv.index('--report') + 1]
    CFG['debug'] = '--debug' in argv
    CFG['keep'] = '--keep' in argv  # save a candidate with its failing gates reported (Step 171 was built with it; since Step 172 every gate passes and it is not used)
    argv = [a for i, a in enumerate(argv) if not a.startswith('--') and (i == 0 or not argv[i - 1].startswith('--'))]
    if argv[0] == 'build':
        run(argv[2] if len(argv) > 2 else 'cand', argv[1], rep)
    elif argv[0] == 'verify':
        run(argv[1] if len(argv) > 1 else 'cand', None, rep)
    else:
        sys.exit('unknown command ' + argv[0])


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:])
