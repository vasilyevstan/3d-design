"""Wheel windows and rear track (C2 packet H, RULING §1 H1/H1r and Addendum A "H1 v2").

H1 v2: the five windows of every wheel face run out to the rim lip as in the owner's side photograph: spoke sides
straight and parallel (2.93 mm apart) from the inner chord (r 3.98 geometric, reads 4.02-4.09) to the outer edge
(r 6.03 geometric, at the disc's own rim seat; reads 6.03-6.07 against the lip step at 6.11), corners r 0.30 / 0.10.
`disc_F/R` keep their topology, materials and UVs. In each face's (x, z) plane every vertex of a window (walls, chamfer,
both edge loops) is carried by a star map from the window centroid onto the target outline; on the outer arc the wall is
re-laid at a 35° draft from the axis (opening outboard, existing 'Wheel silver wall' material) so it faces the camera.
The free face vertices follow two thin-plate fields (outboard and back layer), hub (r <= hub_r) and the disc's outer
cylinder (r >= rim_r) anchored; the face band squeezed between the enlarged windows and the rim seat is remapped
monotonically (radius by one linear map, angle by the edge loops' own angular shift) so nothing folds. F3: a cone band
of the silver-wall material (r 5.6-6.1, 35° from the axis) on the backing behind the windows stands for the lit rim
barrel seen in the photo; the inner two-thirds of each window stay black. Rim, lip, tyre and hub are untouched.
H1r: every part of each rear wheel moves rigidly 0.375 mm outboard in y, so the rear track is the factory 47.42 mm.

    Blender -b IN.blend --python-exit-code 1 -P wheelform.py -- build OUT.blend [cand|ctlflat|ctl065|trackonly]
    Blender -b X.blend  --python-exit-code 1 -P wheelform.py -- measure OUT.json
    Blender -b X.blend  --python-exit-code 1 -P wheelform.py -- render DIR TAG
    python3 wheelform.py gates DIR TAG CAND.json BASE.json CTL_TAG ...

`render` uses the model's own look (Workbench STUDIO paint.sl) in photo-side, photo-front and photo-rear-left. `gates`
traces the window outline on the photo-side render of both wheels (window_outline: outer edge, lip step, face ring,
inner end, spoke width at 0.62/0.70/0.78/0.84 R, outer-band bright share), the same way on the photo; the dark-pocket
fraction (0.55-0.80 R, L < 95) is secondary and reported. Controls (renders in DIR by tag) must fail their gates as
listed in agents/ref/wheelform.json gate.ctl_must_fail. ctlflat = the v2 outline, undrafted, walls black, no band.
"""
import json, math, sys
from pathlib import Path
import numpy as np
try:
    import bpy
except ImportError:
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'wheelform.json').read_text())
AXLES = ('F', 'R')
SHAPE_OVERRIDE = {}


# ----------------------------------------------------------------------------------------------------- geometry ----
def outline_v2(shape):
    """v2 window outline in the window frame (u radial, v tangential): inner chord u = r_in, outer arc r = r_out, sides
    parallel to the neighbouring spoke centrelines (at +-180/n deg) at `spoke_half` from them, so every spoke is a
    parallel-sided bar; corner radii rc_in (chord) and rc_out (arc)."""
    b = math.pi / CFG['windows']; sb, cb = math.sin(b), math.cos(b); s0 = shape['spoke_half']
    d = np.array([cb, sb]); n0 = np.array([sb, -cb])            # side direction; unit normal into the window
    ri, ro, ci, co = shape['r_in'], shape['r_out'], shape['rc_in'], shape['rc_out']
    def line_pt(e, u):                                           # point on side line offset e at radial u
        t = (u - e * n0[0]) / d[0]; return t * d + e * n0
    C1 = line_pt(s0 + ci, ri + ci)                               # chord fillet centre
    e = s0 + co; a = e * n0; pb = 2 * (a @ d); pc = a @ a - (ro - co) ** 2
    C2 = ((-pb + math.sqrt(pb * pb - 4 * pc)) / 2) * d + a       # arc fillet centre (|C2| = ro - co)
    def arc(C, rad, a0, a1, k=24):
        t = np.linspace(a0, a1, k); return C + rad * np.c_[np.cos(t), np.sin(t)]
    am = lambda v: math.atan2(v[1], v[0])
    f1 = arc(C1, ci, math.pi, am(-n0))                           # from the chord tangent to the side tangent
    f2 = arc(C2, co, am(-n0), am(C2))                            # from the side tangent to the arc tangent
    g = am(C2); big = ro * np.c_[np.cos(np.linspace(g, -g, 120)), np.sin(np.linspace(g, -g, 120))]
    up = np.r_[[[ri, 0.0]], f1, f2]
    K = np.r_[up, big[1:-1], (up * [1, -1])[::-1][:-1]]
    return K[np.r_[True, np.linalg.norm(np.diff(K, axis=0), axis=1) > 1e-9]]


def target_rho(shape, ctr, phis):
    if 'spoke_half' in shape:
        K = outline_v2(shape); return ray_poly(K, ctr, phis), K
    return target_rho_radial(shape, ctr, phis)


def target_rho_radial(shape, ctr, phis):
    """Distance from `ctr` to the rounded window outline along each direction `phis` (window frame: u radial, v tangential).
    Outline = eroded convex window (radial sides at +-half, chord u = r_in, arc r = r_out) dilated by rc."""
    h = math.radians(shape['half_deg']); rc = shape['rc']; ro = shape['r_out'] - rc; ri = shape['r_in'] + rc
    sh, ch = math.sin(h), math.cos(h)
    # eroded shape boundary: side lines offset inward by rc: v*cos(h) - u*sin(h) = -rc (upper side mirrored)
    def side_u(t):  # point on offset upper side at distance t along the side direction
        return np.c_[t * ch + rc * sh, t * sh - rc * ch]
    # corner with chord u = ri: t*ch + rc*sh = ri
    t0 = (ri - rc * sh) / ch
    # corner with arc: |p| = ro
    a, b = rc * sh, -rc * ch                    # p = t*(ch, sh) + (a, b); |p|^2 = ro^2
    pb = 2 * (a * ch + b * sh); pc = a * a + b * b - ro * ro; t1 = (-pb + math.sqrt(pb * pb - 4 * pc)) / 2
    up = side_u(np.linspace(t0, t1, 120))
    ang1 = math.atan2(up[-1, 1], up[-1, 0])
    arc = ro * np.c_[np.cos(np.linspace(ang1, -ang1, 160)), np.sin(np.linspace(ang1, -ang1, 160))]
    lo = up[::-1] * [1, -1]
    chord = np.c_[np.full(40, ri), np.linspace(-up[0, 1], up[0, 1], 40)]
    K = np.r_[up, arc[1:-1], lo, chord[1:-1]]
    K = K[np.r_[True, np.linalg.norm(np.diff(K, axis=0), axis=1) > 1e-9]]
    S0, S1 = K, np.roll(K, -1, 0)

    def dist(p):                                 # p (n,2) -> distance to convex K (0 inside)
        d = S1 - S0; w = p[:, None, :] - S0[None]; t = np.clip((w * d).sum(2) / (d * d).sum(1), 0, 1)
        q = S0[None] + t[..., None] * d[None]; dd = np.sqrt(((p[:, None, :] - q) ** 2).sum(2)).min(1)
        inside = (p[:, 0] >= ri - 1e-9) & (np.hypot(p[:, 0], p[:, 1]) <= ro + 1e-9) & \
                 (np.abs(p[:, 1]) * ch - p[:, 0] * sh <= -rc + 1e-9)
        return np.where(inside, 0.0, dd)
    d = np.c_[np.cos(phis), np.sin(phis)]
    lo_t, hi_t = np.zeros(len(phis)), np.full(len(phis), 5.0)
    for _ in range(40):
        m = (lo_t + hi_t) / 2; out = dist(ctr + m[:, None] * d) > rc
        hi_t = np.where(out, m, hi_t); lo_t = np.where(out, lo_t, m)
    return (lo_t + hi_t) / 2, K


def target_centroid(shape):
    phis = np.linspace(-math.pi, math.pi, 720, endpoint=False)
    c = np.array([(shape['r_in'] + shape['r_out']) / 2, 0.0])
    for _ in range(3):                           # centroid of the star polygon
        rho, _ = target_rho(shape, c, phis); P = c + rho[:, None] * np.c_[np.cos(phis), np.sin(phis)]
        x, y = P[:, 0], P[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1); cr = x * y1 - x1 * y; A = cr.sum() / 2
        c = np.array([((x + x1) * cr).sum(), ((y + y1) * cr).sum()]) / (6 * A)
    return c


def ray_poly(P, ctr, phis):
    """distance from ctr to closed polygon P along directions phis (farthest hit)"""
    d = np.c_[np.cos(phis), np.sin(phis)]; A = P; B = np.roll(P, -1, 0); out = np.zeros(len(phis))
    e = B - A
    for i, di in enumerate(d):
        den = di[0] * (-e[:, 1]) - di[1] * (-e[:, 0])
        w = A - ctr
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (w[:, 0] * (-e[:, 1]) - w[:, 1] * (-e[:, 0])) / den
            s = (di[0] * w[:, 1] - di[1] * w[:, 0]) / den
        ok = (np.abs(den) > 1e-12) & (s >= 0) & (s <= 1) & (t > 0)
        out[i] = t[ok].max() if ok.any() else np.nan
    return out


def tps_solve(X, D, reg=1e-9):
    n = len(X); r2 = ((X[:, None] - X[None]) ** 2).sum(2)
    K = np.where(r2 > 0, 0.5 * r2 * np.log(np.maximum(r2, 1e-30)), 0.0)
    P = np.c_[np.ones(n), X]; A = np.zeros((n + 3, n + 3)); A[:n, :n] = K + reg * np.eye(n); A[:n, n:] = P; A[n:, :n] = P.T
    rhs = np.zeros((n + 3, D.shape[1])); rhs[:n] = D
    return np.linalg.solve(A, rhs)


def tps_eval(X, W, Y):
    out = np.zeros((len(Y), W.shape[1]))
    for i in range(0, len(Y), 2000):
        y = Y[i:i + 2000]; r2 = ((y[:, None] - X[None]) ** 2).sum(2)
        K = np.where(r2 > 0, 0.5 * r2 * np.log(np.maximum(r2, 1e-30)), 0.0)
        out[i:i + 2000] = K @ W[:-3] + np.c_[np.ones(len(y)), y] @ W[-3:]
    return out


def mesh(o):
    me = o.data; n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    nf = len(me.polygons); ls = np.empty(nf, np.int64); lt = np.empty(nf, np.int64); mi = np.empty(nf, np.int64)
    me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt); me.polygons.foreach_get('material_index', mi)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    return v, ls, lt, mi, lv


def face_normals(v, ls, lt, lv):
    nrm = np.zeros((len(ls), 3))
    for k in np.unique(lt):
        f = np.nonzero(lt == k)[0]; idx = lv[ls[f][:, None] + np.arange(k)[None]]; P = v[idx]
        nrm[f] = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    return nrm


def windows(o, ax, side):
    """per window: (vertex ids of the walls, ids of the outboard edge loop in angular order, centre angle)"""
    v, ls, lt, mi, lv = mesh(o); c = np.array(CFG['centre_xz'][ax])
    slots = [s.material.name if s.material else '' for s in o.material_slots]
    wmi = slots.index(CFG['wall_material']); nrm = face_normals(v, ls, lt, lv)
    nn = nrm / (np.linalg.norm(nrm, axis=1)[:, None] + 1e-30)
    fsel = [np.unique(lv[ls[f]:ls[f] + lt[f]]) for f in range(len(ls))]
    sideok = np.array([np.all(np.sign(v[f, 1]) == side) for f in fsel])
    cen = np.array([v[f].mean(0) for f in fsel]); rc_ = np.hypot(cen[:, 0] - c[0], cen[:, 2] - c[1])
    wall = sideok & (mi == wmi)
    flat = sideok & (nn[:, 1] * side > CFG['flat_ny'])            # the outboard face of the disc (slightly dished)
    cand = sideok & ~wall & (np.abs(nn[:, 1]) < CFG['flat_ny']) & (rc_ > 3.0) & (rc_ < CFG['field']['rim_r'] - 0.05)
    region = wall.copy(); vw = np.zeros(len(v), bool)
    for _ in range(6):                                           # walls plus the chamfers on both edges
        vw[:] = False
        for f in np.nonzero(region)[0]: vw[fsel[f]] = True
        grow = cand & ~region & np.array([vw[f].any() for f in fsel])
        if not grow.any(): break
        region |= grow
    vw[:] = False
    for f in np.nonzero(region)[0]: vw[fsel[f]] = True
    # reference edge = where the dark window wall meets the outboard chamfer (the edge of the dark pocket)
    chamf = region & ~wall & (nn[:, 1] * side > 0)
    vf = np.zeros(len(v), bool); vwall = np.zeros(len(v), bool)
    for f in np.nonzero(chamf)[0]: vf[fsel[f]] = True
    for f in np.nonzero(wall)[0]: vwall[fsel[f]] = True
    vf &= vwall
    p = v[:, [0, 2]] - c; th = np.arctan2(p[:, 1], p[:, 0])
    ids = np.nonzero(vw)[0]; n = CFG['windows']
    # cluster by angle (n-fold)
    z = np.exp(1j * n * th[ids]); base = np.angle(z.mean()) / n
    k = np.round(((th[ids] - base) / (2 * math.pi / n))) % n
    out = []
    for j in range(n):
        wid = ids[k == j]; cang = np.angle(np.exp(1j * th[wid]).mean())
        loop = wid[vf[wid]]
        q = p[loop]; cc = q.mean(0); ordr = np.argsort(np.arctan2(q[:, 1] - cc[1], q[:, 0] - cc[0]))
        out.append((wid, loop[ordr], cang))
    return v, out, c


def reshape_disc(o, ax, shape, report):
    """Star-map every window onto the target outline (each vertex keeps its offset from the edge loop along the ray),
    optionally draft the outer wall, then carry the rest of the plate by two thin-plate fields (outboard and back
    layer separately, so the drafted wall's two edges can move in opposite directions)."""
    global FIXED_ALL
    F = CFG['field']; v, ls, lt, mi, lv = mesh(o); v0 = v.copy(); c = np.array(CFG['centre_xz'][ax])
    FIXED_ALL = np.zeros(len(v), bool)
    tc = target_centroid(shape); phis = np.linspace(-math.pi, math.pi, 1440, endpoint=False)
    rho_t, _ = target_rho(shape, tc, phis)
    Pt = tc + rho_t[:, None] * np.c_[np.cos(phis), np.sin(phis)]; rt = np.hypot(Pt[:, 0], Pt[:, 1])
    dr = shape.get('draft_deg', 0.0); tdr = math.tan(math.radians(dr))
    # draft weight along the outline: 1 on the outer arc, 0 on the sides, smooth through the corners
    wd = np.clip((rt - (shape['r_out'] - shape.get('draft_band', 0.6))) / (shape.get('draft_band', 0.6) - shape.get('draft_end', 0.15)), 0, 1)
    wd = wd * wd * (3 - 2 * wd)
    for side in (-1, 1):
        _, W, _ = windows(o, ax, side)
        sel = np.sign(v0[:, 1]) == side
        p = v0[:, [0, 2]] - c; r = np.hypot(p[:, 0], p[:, 1])
        newp = p.copy(); fixed = np.zeros(len(v), bool); loops = []
        for wid, loop, cang in W:
            loops.append(loop)
            R = np.array([[math.cos(cang), math.sin(cang)], [-math.sin(cang), math.cos(cang)]])   # world -> window frame
            q = p[wid] @ R.T; L = p[loop] @ R.T
            x, y = L[:, 0], L[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1); cr = x * y1 - x1 * y; A = cr.sum() / 2
            lc = np.array([((x + x1) * cr).sum(), ((y + y1) * cr).sum()]) / (6 * A)
            rho_r = ray_poly(L, lc, phis)
            d = q - lc; rho = np.hypot(d[:, 0], d[:, 1]); ph = np.arctan2(d[:, 1], d[:, 0])
            off = rho - np.interp(ph, phis, rho_r, period=2 * math.pi)
            if dr:
                # depth below the outboard edge loop (|y| of the nearest loop vertex) and the wall's own offset at
                # that depth; the outer wall is re-laid at the draft angle, chamfers keep their width
                yl = np.abs(v0[loop, 1]); nl = np.argmin(((q[:, None] - L[None]) ** 2).sum(2), 1)
                dep = np.clip(yl[nl] - np.abs(v0[wid, 1]), 0, None)
                ww = np.interp(ph, phis, wd, period=2 * math.pi)
                isw = WALLV[wid]
                dw, ow = dep[isw], off[isw]; o_ = np.argsort(dw)
                off_ref = np.interp(dep, dw[o_], ow[o_])                 # wall offset at this depth (clamped beyond)
                off = np.where(dep > 1e-3, off - ww * (dep * tdr + off_ref), off)   # loop and outboard chamfer stay
            rho_v = np.interp(ph, phis, rho_t, period=2 * math.pi)
            qn = tc + (rho_v + off)[:, None] * np.c_[np.cos(ph), np.sin(ph)]
            if F.get('outer_remap'):
                # outboard of the loop (chamfer and face) the window may not pass the disc's own rim seat: those
                # vertices slide back along their ray towards the loop point until they sit inside rim_r - seat_gap
                lim = F['rim_r'] - F.get('seat_gap', 0.012)
                Pv = tc + rho_v[:, None] * np.c_[np.cos(ph), np.sin(ph)]; dv = qn - Pv
                k = (off > 0) & (np.hypot(qn[:, 0], qn[:, 1]) > lim)
                if k.any():
                    a2 = (dv[k] ** 2).sum(1); b2 = 2 * (Pv[k] * dv[k]).sum(1); c2 = (Pv[k] ** 2).sum(1) - (lim - 0.002) ** 2
                    t = (-b2 + np.sqrt(np.maximum(b2 * b2 - 4 * a2 * c2, 0))) / (2 * a2)
                    qn[k] = Pv[k] + np.clip(t, 0.05, 1)[:, None] * dv[k]
            newp[wid] = qn @ R; fixed[wid] = True
        anchor = sel & ((r <= F['hub_r']) | (r >= F['rim_r'])) & ~fixed
        FIXED_ALL[fixed] = True
        free = sel & ~anchor & ~fixed
        ymid = np.median(np.abs(v0[sel, 1]))
        lay = np.abs(v0[:, 1]) > F.get('layer_y', ymid)                     # outboard layer vs back layer
        rep = {}
        for nm, lm in (('front', lay), ('back', ~lay)):
            cons = np.nonzero(sel & fixed & lm)[0]
            anc = np.nonzero(anchor & lm & (r > F['hub_r'] - 0.6) & (r < F['rim_r'] + 0.3))[0]
            key = lambda ii: np.round(p[ii], 5)
            Xa, ia = np.unique(key(anc), axis=0, return_index=True)
            if len(Xa) > F['max_anchor']:
                Xa = Xa[np.linspace(0, len(Xa) - 1, F['max_anchor']).astype(int)]
            Xc, ic = np.unique(key(cons), axis=0, return_index=True)
            Dc = (newp[cons] - p[cons])[ic]
            X = np.r_[Xc, Xa]; D = np.r_[Dc, np.zeros((len(Xa), 2))]
            Wt = tps_solve(X, D)
            fi = np.nonzero(free & lm)[0]; disp = tps_eval(X, Wt, p[fi])
            newp[fi] = p[fi] + disp
            if nm == 'front' and F.get('outer_remap'):
                # outer annulus (window envelope .. rim anchor): monotone radial remap per azimuth, so the face band
                # squeezed between the enlarged windows and the rim stays ordered (a TPS overshoots there)
                Ra = F['rim_r']; th0 = np.arctan2(p[:, 1], p[:, 0]); tn = np.arctan2(newp[:, 1], newp[:, 0])
                rn = np.hypot(newp[:, 0], newp[:, 1])
                fw = np.nonzero(sel & fixed & lm)[0]
                B0 = F['band_r0']; B1 = min(rn[fw].max(), Ra - F.get('seat_gap', 0.012)) + 0.001
                m = (r[fi] > B0) & (r[fi] < Ra)
                rr = B1 + (r[fi][m] - B0) * (Ra - B1) / (Ra - B0)
                # angle: monotone map taken from the outer part of the window edge loops (orig angle -> new angle)
                la = np.concatenate(loops); la = la[r[la] > F.get('angle_map_r', 5.3)]
                a0 = th0[la]; da = (np.arctan2(newp[la, 1], newp[la, 0]) - a0 + math.pi) % (2 * math.pi) - math.pi
                o_ = np.argsort(a0); t = th0[fi][m] + np.interp(th0[fi][m], a0[o_], da[o_], period=2 * math.pi)
                newp[fi[m]] = np.c_[rr * np.cos(t), rr * np.sin(t)]
                rep['remapped'] = int(m.sum())
            rep[nm] = dict(constraints=int(len(Xc)), anchors=int(len(Xa)), free=int(len(fi)),
                           max_free_move=float(np.abs(disp).max()) if len(fi) else 0.0)
        v[sel, 0] = newp[sel, 0] + c[0]; v[sel, 2] = newp[sel, 1] + c[1]
        report.setdefault(o.name, {})['side%+d' % side] = rep
    n0 = face_normals(v0, ls, lt, lv); big = np.linalg.norm(n0, axis=1) > 1e-10
    if F.get('untangle'):
        # where the squeezed outer band folds over at a window corner, move the free vertices of the folded faces
        # to the mean of their neighbours (in the face plane only), a few sweeps; fixed loop and anchors stay
        movable = np.zeros(len(v), bool)
        rr0 = np.hypot(v0[:, 0] - c[0], v0[:, 2] - c[1])
        movable = (rr0 > F['hub_r']) & (rr0 < F['rim_r']) & ~FIXED_ALL
        nbr = [[] for _ in range(len(v))]
        for f in range(len(ls)):
            idx = lv[ls[f]:ls[f] + lt[f]]
            for i in range(len(idx)):
                nbr[idx[i]] += [idx[i - 1], idx[(i + 1) % len(idx)]]
        nsweep = 0
        for it in range(200):
            n1 = face_normals(v, ls, lt, lv); bad = np.nonzero((((n0 * n1).sum(1) <= 0) & big))[0]
            if not len(bad): break
            vs = np.unique(np.concatenate([lv[ls[f]:ls[f] + lt[f]] for f in bad])); vs = vs[movable[vs]]
            if not len(vs): break
            for i in vs:
                nb = list(set(nbr[i])); v[i, [0, 2]] = v[nb][:, [0, 2]].mean(0)
            nsweep += 1
        report[o.name]['untangle_sweeps'] = nsweep
    o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
    n1 = face_normals(v, ls, lt, lv)
    inv = int(((n0 * n1).sum(1) <= 0)[big].sum())
    report[o.name]['inverted'] = inv
    return inv


def wall_vertices(o):
    v, ls, lt, mi, lv = mesh(o)
    slots = [s.material.name if s.material else '' for s in o.material_slots]; wmi = slots.index(CFG['wall_material'])
    m = np.zeros(len(v), bool)
    for f in np.nonzero(mi == wmi)[0]: m[lv[ls[f]:ls[f] + lt[f]]] = True
    return m


def flat_black_walls(o):
    """control ctl-v2flat: the window walls take the black 'Shadow' material"""
    slots = [s.material.name if s.material else '' for s in o.material_slots]
    wmi, bmi = slots.index(CFG['wall_material']), slots.index('Shadow')
    me = o.data; mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mi)
    mi[mi == wmi] = bmi; me.polygons.foreach_set('material_index', mi); me.update()


def track_move(report):
    T = CFG['track']; dy = T['move_y']
    for name in T['objects']:
        o = bpy.data.objects[name]; v, *_ = mesh(o)
        v[:, 1] += np.sign(v[:, 1]) * dy
        o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
    report['track_moved'] = T['objects']


def floor_band(ax, report):
    """F3 (Addendum A): a lit band of the silver-wall material on the window floor (the wheel backing's outboard
    face), r0..r1, so the outer third of each window reads as the photo's lit barrel; the inner two-thirds stay black.
    The band is a cone (r0 on the backing face + proud, r1 draft_deg from the axis further outboard, still inboard
    of the disc's back face), so it shades like the barrel wall it stands for; the backing's own faces are untouched."""
    import bmesh
    B = CFG['floor_band']; o = bpy.data.objects[B['object'] % ax]; me = o.data; c = np.array(CFG['centre_xz'][ax])
    slots = [s.material.name if s.material else '' for s in o.material_slots]
    if CFG['wall_material'] not in slots: o.data.materials.append(bpy.data.materials[CFG['wall_material']])
    mi = [s.material.name if s.material else '' for s in o.material_slots].index(CFG['wall_material'])
    if B['uv'] not in me.uv_layers: me.uv_layers.new(name=B['uv'], do_init=False)
    v = np.array([q.co[:] for q in me.vertices])
    bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv[B['uv']]; n = B['segments']; nf = 0
    for side in (-1, 1):
        y = side * (np.abs(v[np.sign(v[:, 1]) == side, 1]).max() + B['proud'])
        th = np.linspace(0, 2 * math.pi, n, endpoint=False)
        # a cone like the rim barrel seen through the window: r0 on the floor, r1 rising outboard at draft_deg from the axis
        h = (B['r1'] - B['r0']) / math.tan(math.radians(B['draft_deg']))
        ring = [[bm.verts.new((c[0] + rr * math.cos(t), yy, c[1] + rr * math.sin(t))) for t in th]
                for rr, yy in ((B['r0'], y), (B['r1'], y + side * h))]
        for i in range(n):
            j = (i + 1) % n; q = [ring[0][i], ring[0][j], ring[1][j], ring[1][i]]
            if side < 0: q = q[::-1]
            f = bm.faces.new(q); f.material_index = mi; nf += 1
            for l in f.loops: l[uv].uv = (B['u'], 0.5)
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    fn_ = np.array([f.normal[1] for f in me.polygons[-nf:]])
    report['floor_' + ax] = dict(faces=nf, r=[B['r0'], B['r1']], facing_out=int((np.sign(fn_) == np.sign([f.center[1] for f in me.polygons[-nf:]])).sum()))


def cmd_build(out, variant):
    report = {'variant': variant}
    for n in [CFG['disc'][a] for a in AXLES] + CFG['track']['objects']:
        o = bpy.data.objects[n]
        assert np.allclose(np.array(o.matrix_world), np.eye(4)), n + ' has a transform'
    if variant in ('cand', 'ctl065', 'ctlflat'):
        shape = dict(CFG['shape'][variant])
        if SHAPE_OVERRIDE: shape.update(SHAPE_OVERRIDE)                # exploration only (--shape k=v,...)
        report['shape'] = shape
        for ax in AXLES:
            global WALLV
            o = bpy.data.objects[CFG['disc'][ax]]; WALLV = wall_vertices(o)
            inv = reshape_disc(o, ax, shape, report)
            if inv: print('WHEELFORM_REFUSED inverted faces', ax, inv)
            if variant == 'ctlflat': flat_black_walls(o)
    if variant in ('cand', 'trackonly'):
        track_move(report)
    if variant == 'cand' and CFG.get('floor_band'):
        for ax in AXLES: floor_band(ax, report)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('WHEELFORM_BUILD', json.dumps(report), flush=True)


# ------------------------------------------------------------------------------------------------------ measure ----
def cmd_measure(out):
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    res = {}
    R = CFG['R']; r07 = 0.7 * R
    for ax in AXLES:
        o = bpy.data.objects[CFG['disc'][ax]]
        for side in (-1, 1):
            v, W, c = windows(o, ax, side)
            p = v[:, [0, 2]] - c
            if ax == 'R':
                pass
            wins = []
            for wid, loop, cang in W:
                L = p[loop]; rr = np.hypot(L[:, 0], L[:, 1]); th = np.arctan2(L[:, 1], L[:, 0])
                rel = np.angle(np.exp(1j * (th - cang)))
                # crossings with r = 0.7R
                rL = np.r_[rr, rr[:1]]; aL = np.r_[rel, rel[:1]]; hits = []
                for i in range(len(rr)):
                    if (rL[i] - r07) * (rL[i + 1] - r07) < 0:
                        t = (r07 - rL[i]) / (rL[i + 1] - rL[i]); hits.append(aL[i] + t * (aL[i + 1] - aL[i]))
                hits = sorted(hits)
                x, y = L[:, 0], L[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1); area = abs((x * y1 - x1 * y).sum()) / 2
                wins.append(dict(cang=math.degrees(cang), r_min=float(rr.min()), r_max=float(rr.max()),
                                 az_deg=float(math.degrees(hits[-1] - hits[0])) if len(hits) >= 2 else None,
                                 lo=float(math.degrees(hits[0])), hi=float(math.degrees(hits[-1])), area=float(area)))
            wins.sort(key=lambda w: w['cang'] % 360)
            spokes = []
            for i, w in enumerate(wins):
                nx = wins[(i + 1) % len(wins)]
                gap = ((nx['cang'] + nx['lo']) - (w['cang'] + w['hi'])) % 360
                spokes.append(r07 * math.radians(gap))
            rim = bpy.data.objects['rim_' + ax]; rv, *_ = mesh(rim); rv = rv[np.sign(rv[:, 1]) == side]
            res['%s%+d' % (ax, side)] = dict(
                az_deg=float(np.mean([w['az_deg'] for w in wins])), spoke_mm=float(np.mean(spokes)),
                r_out=float(np.mean([w['r_max'] for w in wins])), r_in=float(np.mean([w['r_min'] for w in wins])),
                area=float(np.sum([w['area'] for w in wins])),
                rim_d=float(2 * np.hypot(rv[:, 0] - c[0], rv[:, 2] - c[1]).max()))
    # track and clearance
    for ax in AXLES:
        t = bpy.data.objects['tyre_' + ax]; tv, *_ = mesh(t)
        mids = [(tv[np.sign(tv[:, 1]) == s, 1].min() + tv[np.sign(tv[:, 1]) == s, 1].max()) / 2 for s in (-1, 1)]
        res['track_' + ax] = float(mids[1] - mids[0])
    dg = bpy.context.evaluated_depsgraph_get()
    tv_all = {}
    for ax in AXLES:
        t = bpy.data.objects['tyre_' + ax]; tv, *_ = mesh(t); tv_all[ax] = tv
    clear = {}
    for name in CFG['track']['arch_objects'] + ['liner_F']:
        if name not in bpy.data.objects: continue
        ob = bpy.data.objects[name]; bvh = BVHTree.FromObject(ob, dg)
        for ax in AXLES:
            tv = tv_all[ax]; best = 1e9; inside = 0
            for q in tv:
                hit = bvh.find_nearest(Vector(q), 3.0)
                if hit[0] is None: continue
                d = hit[3]; best = min(best, d)
            # penetration: rays from tyre centre outward hitting the object before the tyre surface are not tested here;
            # nearest distance is the clearance (a crossing surface would give ~0)
            clear['%s:%s' % (ax, name)] = float(best)
    res['clearance'] = clear
    # tyre vs arch, swept by the tyre's own outline (rotating wheel): radial distance of arch points inside the tyre
    # cylinder band of each rear/front wheel
    body = bpy.data.objects['body']; bv, *_ = mesh(body)
    for ax in AXLES:
        tv = tv_all[ax]; c = np.array(CFG['centre_xz'][ax])
        for s in (-1, 1):
            t = tv[np.sign(tv[:, 1]) == s]; rt = np.hypot(t[:, 0] - c[0], t[:, 2] - c[1])
            ylo, yhi = np.abs(t[:, 1]).min(), np.abs(t[:, 1]).max()
            # tyre outer radius profile as a function of |y|
            yb = np.linspace(ylo, yhi, 40); prof = np.array([rt[np.abs(np.abs(t[:, 1]) - yy) < 0.2].max(initial=0) for yy in yb])
            m = (np.sign(bv[:, 1]) == s) & (np.abs(bv[:, 1]) > ylo - 0.5) & (np.abs(bv[:, 1]) < yhi + 0.5)
            b = bv[m]; rb = np.hypot(b[:, 0] - c[0], b[:, 2] - c[1]); k = rb < 12
            b = b[k]; rb = rb[k]
            pr = np.interp(np.abs(b[:, 1]), yb, prof)
            inb = (np.abs(b[:, 1]) >= ylo) & (np.abs(b[:, 1]) <= yhi)
            res['radial_gap_%s%+d' % (ax, s)] = float((rb - pr)[inb].min()) if inb.any() else None
    Path(out).write_text(json.dumps(res, indent=1)); print('WHEELFORM_MEASURE', json.dumps(res), flush=True)


# ------------------------------------------------------------------------------------------------------- render ----
def cmd_render(outdir, tag, views=('photo-side', 'photo-front', 'photo-rear-left')):
    cams = REF / 'cameras'; outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    for m in list(scene.timeline_markers): scene.timeline_markers.remove(m)
    scene.render.engine = 'BLENDER_WORKBENCH'; scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'; scene.display.render_aa = '16'
    sh = scene.display.shading; sh.light = 'STUDIO'; sh.studio_light = 'paint.sl'
    sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = True
    sh.background_type = 'WORLD'; sh.color_type = 'TEXTURE'
    for name in views:
        d = json.loads((cams / (name + '.json')).read_text())
        cd = bpy.data.cameras.new('wf-' + name); co = bpy.data.objects.new('wf-' + name, cd); scene.collection.objects.link(co)
        co.location = d['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = d['rotation_quat_wxyz']
        cd.type = d.get('type', 'PERSP'); cd.lens = d.get('lens_mm') or 50
        cd.sensor_width = d.get('sensor_width_mm') or 36; cd.sensor_fit = d.get('sensor_fit') or 'HORIZONTAL'
        cd.shift_x = d.get('shift_x') or 0; cd.shift_y = d.get('shift_y') or 0
        cd.clip_start = 10.0 if d.get('image') else 0.1; cd.clip_end = 3000
        scene.camera = co; scene.render.resolution_x = d['width']; scene.render.resolution_y = d['height']
        scene.render.filepath = str(outdir / ('%s_%s.png' % (tag, name)))
        bpy.ops.render.render(write_still=True); print('WHEELFORM_RENDER', name, flush=True)


# -------------------------------------------------------------------------------------------------------- gates ----
def dark_fraction(img, box, model, ellipse=False):
    from scipy import ndimage as ndi
    L = img.mean(2); sat = img.max(2) - img.min(2); mk = (L > 140) & (sat < 45)
    if model: mk &= (np.abs(img - img[3, 3]).sum(2) > 25)
    x0, y0, x1, y1 = box; sub = ndi.binary_closing(mk[y0:y1, x0:x1], iterations=2)
    lab, n = ndi.label(sub); sz = ndi.sum(sub, lab, range(1, n + 1))
    blob = ndi.binary_fill_holes(lab == int(np.argmax(sz)) + 1)
    b = blob & ~ndi.binary_erosion(blob, iterations=1); ys, xs = np.nonzero(b); xs = xs + x0; ys = ys + y0
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    if not ellipse:
        A = np.c_[2 * xs, 2 * ys, np.ones_like(xs)]; s = np.linalg.lstsq(A, xs ** 2 + ys ** 2, rcond=None)[0]
        cx, cy = s[0], s[1]; r = math.sqrt(s[2] + cx * cx + cy * cy); rr = np.hypot(xx - cx, yy - cy) / r; geo = (cx, cy, r, r, 0)
    else:                                         # conic fit a x^2 + b xy + c y^2 + d x + e y = 1
        mx, my = xs.mean(), ys.mean(); X, Y = xs - mx, ys - my
        s = np.linalg.lstsq(np.c_[X * X, X * Y, Y * Y, X, Y], np.ones_like(X, float), rcond=None)[0]
        a, bq, c, d, e = s; M = np.array([[a, bq / 2], [bq / 2, c]]); ctr = np.linalg.solve(2 * M, [-d, -e])
        k = 1 + ctr @ M @ ctr
        dx, dy = xx - mx - ctr[0], yy - my - ctr[1]
        rr = np.sqrt((a * dx * dx + bq * dx * dy + c * dy * dy) / k)
        ev = np.linalg.eigvalsh(M / k); geo = (ctr[0] + mx, ctr[1] + my, 1 / math.sqrt(ev.min()), 1 / math.sqrt(ev.max()), 0)
    lo, hi = CFG['gate']['fraction_band']; ring = (rr >= lo) & (rr < hi)
    return float((L[ring] < CFG['gate']['dark_L']).mean()), geo


def window_outline(img, box, model):
    """Image outline of the five windows in one photo-side wheel (photo or render), in model mm (rim R = G['rim_mm']).
    Rim circle fitted to the silver blob; polar unwrap at 0.5 deg x 0.005 R. Spoke centres from the 0.64 R silver runs.
    - spoke width at r: angular distance between the two edge peaks either side of each spoke centre (median);
    - outer edge: last r (from 0.74 R out) where the edge strength at the predicted parallel spoke edges stays >= 3x the
      row median (the window side still exists), i.e. where the window ends at its outer edge;
    - lip step: darkest line in 0.82-0.96 R on spoke centres; ring = lip step - outer edge;
    - inner end: strongest radial gradient in 0.50-0.64 R on window centres;
    - outer-band bright share: fraction of L > 140 pixels inside the windows (between the measured spoke edges) at
      0.76-0.88 R and inside the measured outer edge."""
    from scipy import ndimage as ndi
    G = CFG['gate']; RMM = G['rim_mm']
    L0 = img.mean(2); sat = img.max(2) - img.min(2); mk = (L0 > 140) & (sat < 45)
    if model: mk &= (np.abs(img - img[3, 3]).sum(2) > 25)
    x0, y0, x1, y1 = box; sub = ndi.binary_closing(mk[y0:y1, x0:x1], iterations=2)
    lab, n = ndi.label(sub); sz = ndi.sum(sub, lab, range(1, n + 1)); blob = ndi.binary_fill_holes(lab == int(np.argmax(sz)) + 1)
    b = blob & ~ndi.binary_erosion(blob, iterations=1); ys, xs = np.nonzero(b); xs = xs + x0; ys = ys + y0
    sv = np.linalg.lstsq(np.c_[2 * xs, 2 * ys, np.ones_like(xs)], xs ** 2 + ys ** 2, rcond=None)[0]
    cx, cy = sv[0], sv[1]; r = math.sqrt(sv[2] + cx * cx + cy * cy)
    TH = np.radians(np.arange(0, 360, 0.5)); RR = np.arange(0.20, 1.30, 0.005); N = len(TH)
    X = cx + np.outer(RR, np.cos(TH)) * r; Y = cy + np.outer(RR, np.sin(TH)) * r
    L = np.mean([ndi.map_coordinates(img[..., k], [Y, X], order=1) for k in range(3)], 0)
    ri = lambda rv: int(round((rv - RR[0]) / 0.005))
    sil = L[ri(0.64)] > 140; lab, n = ndi.label(sil)
    if lab[0] and lab[-1] and lab[0] != lab[-1]: lab[lab == lab[-1]] = lab[0]
    cents = []
    for k in np.unique(lab[lab > 0]):
        idx = np.nonzero(lab == k)[0]
        if len(idx) < 10: continue
        a = TH[idx]; cents.append(math.degrees(math.atan2(np.sin(a).mean(), np.cos(a).mean())) % 360)
    out = {'n_spokes': len(cents)}
    G1 = np.abs(np.gradient(ndi.gaussian_filter1d(L, 1.2, axis=1, mode='wrap'), axis=1))
    edges = {}
    for rv in sorted(set(G['spoke_at_R'] + [round(x, 2) for x in np.arange(0.62, 0.90, 0.02)])):
        g = G1[ri(rv) - 1:ri(rv) + 2].mean(0); thr = max(12, 0.35 * np.percentile(g, 99)); ws = []; ed = []
        for c in cents:
            ci = int(round(c / 0.5)); lo = hi = None
            for dd in range(3, 60):
                if lo is None and g[(ci - dd) % N] > thr: lo = dd
                if hi is None and g[(ci + dd) % N] > thr: hi = dd
            if lo is None or hi is None: continue
            lo = max(range(lo, lo + 6), key=lambda q: g[(ci - q) % N]); hi = max(range(hi, hi + 6), key=lambda q: g[(ci + q) % N])
            ws.append((lo + hi) * 0.5); ed.append((ci - lo, ci + hi))
        edges[rv] = ed
        if rv in G['spoke_at_R']:
            out['spoke_mm_%.2f' % rv] = float(math.radians(np.median(ws)) * rv * RMM) if len(ws) >= 3 else float('nan')
    G2 = np.abs(np.gradient(ndi.gaussian_filter1d(L, 1.0, axis=1, mode='wrap'), axis=1)); hw = G['spoke_mm'] / 2 / RMM
    oe = 0.74
    for rv in np.arange(0.74, 0.95, 0.005):
        g = G2[ri(rv) - 1:ri(rv) + 2].mean(0); med = np.median(g) + 1; vals = []
        for c in cents:
            for sg in (-1, 1):
                k = int(round((c + sg * math.degrees(math.asin(min(1, hw / rv)))) / 0.5)); vals.append(max(g[(k + dd) % N] for dd in range(-6, 7)))
        if np.median(vals) / med < G['edge_ratio']: break
        oe = rv
    out['outer_mm'] = float(oe * RMM)
    dips = []; ins = []
    for c in cents:
        ci = int(round(c / 0.5)); prof = ndi.gaussian_filter1d(L[:, [(ci + dd) % N for dd in range(-2, 3)]].mean(1), 0.8)
        m = (RR >= 0.82) & (RR <= 0.96); dips.append(RR[np.nonzero(m)[0][np.argmin(prof[m])]])
        wi = int(round(((c + 36) % 360) / 0.5)); prof = ndi.gaussian_filter1d(L[:, [(wi + dd) % N for dd in range(-6, 7)]].mean(1), 1.0)
        gg = np.gradient(prof); m = (RR >= 0.50) & (RR <= 0.64); ins.append(RR[np.nonzero(m)[0][np.argmax(np.abs(gg[m]))]])
    out['lip_mm'] = float(np.median(dips) * RMM); out['inner_mm'] = float(np.median(ins) * RMM)
    out['ring_mm'] = out['lip_mm'] - out['outer_mm']
    # bright share inside the windows in the outer band
    bb = []; ed = {}
    for rv in np.arange(0.76, min(0.88, oe) + 1e-9, 0.005):
        row = L[ri(rv)]; ksp = sorted(edges, key=lambda q: abs(q - rv))[0]; e = edges[ksp]
        if len(e) < 3: continue
        e = sorted(e); spk = np.zeros(N, bool)
        for a, bq in e:
            for q in range(a, bq + 1): spk[q % N] = True
        win = ~spk; bb.append((row[win] > 140).mean())
    out['bright_share'] = float(np.mean(bb)) if bb else 0.0
    return out


def cmd_gates(d, tag, cand_json, base_json, ctls):
    """Addendum A gates. Primary, on the photo-side render, both wheels (window_outline): (b) outer edge, (b2) face ring,
    (c) inner end, (d) spoke width at spoke_at_R, (e) outer-band bright share. Secondary: (a) dark fraction (side and
    photo-front), reported. rim_d unchanged; H1r rear track. Each control must fail its listed gates."""
    from PIL import Image
    import os
    G = CFG['gate']; photos = Path(os.environ.get('ANTARES_PHOTOS', HERE.parent / 'agents' / 'ref' / 'photos'))   # not in git
    def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(float)
    S = load(photos / 'photo-side.png'); Fp = load(photos / 'photo-front.png')
    bx = G['boxes']['photo-side']; fbox = G['boxes']['photo-front']
    phf = dark_fraction(Fp, fbox, False, ellipse=True)[0]
    def evaluate(img, imgf, model):
        res = {}; txt = []
        for wh in ('front', 'rear'):
            o = window_outline(img, bx[wh], model)
            sp = [o['spoke_mm_%.2f' % rv] for rv in G['spoke_at_R']]
            ok = {'b': abs(o['outer_mm'] - G['outer_mm']) <= G['outer_tol'], 'b2': o['ring_mm'] <= G['ring_max'],
                  'c': abs(o['inner_mm'] - G['inner_mm']) <= G['inner_tol'],
                  'd': all(np.isfinite(x) and abs(x - G['spoke_mm']) <= G['spoke_tol'] for x in sp),
                  'e': o['bright_share'] >= G['bright_min']}
            for k, v in ok.items(): res[k] = res.get(k, True) and v
            txt.append('%s: outer %.2f lip %.2f ring %.2f inner %.2f spoke %s bright %.2f'
                       % (wh, o['outer_mm'], o['lip_mm'], o['ring_mm'], o['inner_mm'], '/'.join('%.2f' % x for x in sp), o['bright_share']))
        if model:
            f = {k: dark_fraction(img, bx[k], True)[0] for k in ('front', 'rear')}; ff = dark_fraction(imgf, fbox, True, ellipse=True)[0]
            res['a'] = (abs(f['front'] - G['photo_side']['front']) <= G['tol_side'] and abs(f['rear'] - G['photo_side']['rear']) <= G['tol_side']
                        and abs(ff - phf) <= G['tol_front'])
            txt.append('dark side %.3f/%.3f front %.3f' % (f['front'], f['rear'], ff))
        return res, '; '.join(txt)
    def flag(r): return ' '.join('%s:%s' % (k, 'ok' if r[k] else 'FAIL') for k in ('b', 'b2', 'c', 'd', 'e', 'a') if k in r)
    rp, tp = evaluate(S, Fp, False)
    lines = ['photo   %s | %s; photo-front dark %.3f' % (flag(rp), tp, phf)]
    M = load(Path(d) / ('%s_photo-side.png' % tag)); MF = load(Path(d) / ('%s_photo-front.png' % tag))
    rc, tc = evaluate(M, MF, True)
    prim = all(rc[k] for k in ('b', 'b2', 'c', 'd', 'e'))
    lines.append('H1v2 %s (primary b b2 c d e) %s | %s' % ('PASS' if prim else 'FAIL', flag(rc), tc))
    lines.append('  (a) dark fraction is secondary: %s' % ('within tolerance' if rc['a'] else 'outside tolerance (reported, not chased)'))
    res = {'H1v2': prim, 'a': rc['a']}
    for ct in ctls:
        need = G['ctl_must_fail'][ct]
        r, t = evaluate(load(Path(d) / ('%s_photo-side.png' % ct)), load(Path(d) / ('%s_photo-front.png' % ct)), True)
        okc = all(not r[k] for k in need)
        lines.append('  ctl %-8s must FAIL %-12s: %s  %s | %s' % (ct, ','.join(need), 'FAIL ok' if okc else 'PASSED (bad)', flag(r), t))
        res['ctl_' + ct] = okc
    A = json.loads(Path(cand_json).read_text()); B = json.loads(Path(base_json).read_text())
    rd = [(k, A[k]['rim_d'], B[k]['rim_d']) for k in ('F-1', 'F+1', 'R-1', 'R+1')]
    okr = all(abs(a - b) <= 1e-6 for _, a, b in rd)                     # rim untouched (as Step 178)
    lines.append('rim_d %s %s' % ('PASS' if okr else 'FAIL', ' '.join('%s %.3f (was %.3f)' % x for x in rd)))
    res['rim_d'] = okr
    T = CFG['track']
    # Only the rear wheel moves: its arch (body) and swept radial gap must keep clear_min, and the liner gap must not
    # shrink vs the base (the liner's forward end sits 0.18 mm ahead of the tyre in Step 178 already, independent of y).
    # Front values are reported, not gated (front wheel is not moved).
    def trk(J):
        okr = abs(J['track_R'] - T['target']) <= T['tol']
        gr = min(J['radial_gap_R%+d' % s] for s in (-1, 1))
        cb, cl = J['clearance']['R:body'], J['clearance']['R:liner_R']
        okc = gr >= T['clear_min'] and cb >= T['clear_min'] and cl >= B['clearance']['R:liner_R'] - 0.01
        return okr and okc, ('track F %.3f R %.3f; rear radial gap %.3f, tyre-arch %.3f, tyre-liner %.3f (base %.3f) | '
                             'front (not moved, not gated): radial %.3f, body %.3f, liner_F %.3f'
                             % (J['track_F'], J['track_R'], gr, cb, cl, B['clearance']['R:liner_R'],
                                min(J['radial_gap_F%+d' % s] for s in (-1, 1)), J['clearance']['F:body'], J['clearance']['F:liner_F']))
    okt, st = trk(A); okb, sb = trk(B)
    lines.append('H1r %s %s' % ('PASS' if okt else 'FAIL', st)); lines.append('  ctl Step178 must FAIL: %s %s' % ('FAIL ok' if not okb else 'PASSED (bad)', sb))
    res['H1r'] = okt; res['ctl_track'] = not okb
    print('\n'.join(lines)); Path(d, '%s_gates.txt' % tag).write_text('\n'.join(lines) + '\n' + json.dumps(res) + '\n')


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    cmd = argv[0]
    SHAPE_OVERRIDE = {}
    if '--shape' in argv:
        i = argv.index('--shape'); SHAPE_OVERRIDE = {k: float(x) for k, x in (kv.split('=') for kv in argv[i + 1].split(','))}
        argv = argv[:i] + argv[i + 2:]
    if cmd == 'build': cmd_build(argv[1], argv[2] if len(argv) > 2 else 'cand')
    elif cmd == 'measure': cmd_measure(argv[1])
    elif cmd == 'render': cmd_render(argv[1], argv[2], tuple(argv[3].split(',')) if len(argv) > 3 else ('photo-side', 'photo-front', 'photo-rear-left'))
    elif cmd == 'gates': cmd_gates(argv[1], argv[2], argv[3], argv[4], argv[5:])
    else: raise SystemExit('unknown command ' + cmd)
