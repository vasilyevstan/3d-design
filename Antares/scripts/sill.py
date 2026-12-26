"""Sill break line (R50-05): a crisp character crease below the door hem seam where the lower door/sill turns in.

The crease is a change of surface angle, not a groove. It runs parallel to the existing hem seam (whose lower edge
is z 9.75 + 0.0087 x) on the plane z = Z0 + 0.0087 x, from the front wheel opening to the rear one, on both sides and
across the front-door shut channel. Below it the skin turns in by DEG degrees more, holds that angle as a narrow facet,
then rolls back onto the old tuck-under with a C2 blend (closure solved per station, so the old sill bottom is kept).
Above the crease nothing moves. The body is bisected on the crease plane so the kink sits on one edge, which is marked
sharp. The ends fade (amplitude smoothstep) into the wheel openings; nothing ends abruptly.

    Blender -b COPY.blend -P sill.py -- build OUT.blend [cand|gap|groove] [DEG] [Z0]   # build (+ controls)
    Blender -b X.blend    -P sill.py -- gates BASE.blend [render_dir tag]            # geometry (+ image) gates
    Blender -b X.blend    -P sill.py -- render OUTDIR TAG [views]                    # renders + crease projection
Controls: `gap` = the candidate with a 3 mm gap at the front-door shut; `groove` = the catalogue's 0.35 x 0.5 groove
with abrupt ends (x -34 to 26).
"""
import json, math, sys, warnings
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

REF = Path(__file__).resolve().parents[1] / 'agents' / 'ref'
BODY = 'body'
SLOPE = 0.0087                     # dz/dx of the hem seam and of the crease
Z0_DEF, DEG_DEF = 9.2, 12.0        # crease height at x 0; extra inward turn below it (degrees)
X_LO, X_HI = -38.6, 29.1           # stations (front opening to rear opening)
FADE = ((-37.6, -35.0), (25.5, 28.0))   # amplitude 0 -> 1 and 1 -> 0
SHUT_X = -30.6                     # front-door shut channel crossing the sill
SPAN = (-35.0, 25.5)               # full-amplitude span checked by the gates
OUTER_TOL = 0.35                   # a vertex is outer skin when |y| >= probed skin - this
DX, DZ = 0.25, 0.01
ZG = np.arange(6.4, 10.6 + 1e-9, DZ)
XG = np.arange(X_LO, X_HI + 1e-9, DX)
TG = np.arange(0.0, 3.0 + 1e-9, 0.005)


def zc(x, z0=Z0_DEF):
    return z0 + SLOPE * np.asarray(x)


def amp(x):
    x = np.asarray(x, float)
    (a0, a1), (b0, b1) = FADE
    s = lambda u: (lambda v: v * v * v * (10 - 15 * v + 6 * v * v))(np.clip(u, 0, 1))
    return s((x - a0) / (a1 - a0)) * s((b1 - x) / (b1 - b0))


def S5(u):
    u = np.clip(u, 0, 1)
    return u ** 3 * (10 - 15 * u + 6 * u * u)


def arrays(o):
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def probe(o, xs, zs, side=-1):
    """|y| of the first hit from outside on the given side, on an (x, z) grid (object space = world, checked)."""
    assert np.allclose(np.array(o.matrix_world), np.eye(4)), 'body must have identity transform'
    me = o.data
    bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons], epsilon=0.0)
    Y = np.full((len(xs), len(zs)), np.nan); d = Vector((0, -side, 0))
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            h = bvh.ray_cast(Vector((x, side * 40, z)), d, 30)
            if h[0] is not None:
                Y[i, j] = h[0].y * side
    return Y


def design(y, z0, deg, w=0.5):
    """Per-station inward displacement D(t), t = depth below the crease; None if the station cannot be designed.
    Below the crease the skin turns in by `deg` (a flat facet at angle a = phi(0) + deg); where the old roll
    reaches that angle (t1) the facet blends back into the old roll over `w` (C2 quintic).  From there the old
    shape continues, held in by the depth reached (D stays constant to the bottom lip): no closure, so no
    extra curvature anywhere below the crease."""
    ok = ~np.isnan(y)
    if ok.sum() < 50:
        return None
    zb = ZG[ok].min()
    m = (ZG > zb + 0.15) & (ZG < z0 + 0.42) & ok
    if m.sum() < 60 or ZG[ok].max() < z0 + 0.42:
        return None
    t = z0 - ZG[m]; Y = y[m]
    p = np.polyfit(t, Y, 8); dp = np.polyder(p)
    if np.abs(Y - np.polyval(p, t)).max() > 0.02:
        return None
    phi = lambda tt: np.arctan(-np.polyval(dp, tt))
    a = phi(0.0) + math.radians(deg)
    tg = np.linspace(0, z0 - zb - 0.15, 2000); po = phi(tg)
    if not (po > a).any():
        return None
    t1 = tg[np.argmax(po > a)]; ta = max(0.24, t1 - w / 2); tb = t1 + w / 2
    tt = np.linspace(0, TG[-1], 3000); pn = a + (phi(tt) - a) * S5((tt - ta) / (tb - ta))
    f = np.tan(pn) - np.tan(phi(tt))
    D = np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(tt))])
    D = np.where(tt > tb, D[np.searchsorted(tt, tb)], D)     # held below the blend (old shape, shifted in)
    if D.min() < -1e-6:
        return None
    return np.interp(TG, tt, D), dict(phiA=math.degrees(phi(0.0)), t1=t1, t2=tb, Dend=float(D[-1]))


def table(Y, z0, deg):
    rows = []; info = {}
    for i, x in enumerate(XG):
        r = None if abs(x - SHUT_X) < 0.9 else design(Y[i], float(zc(x, z0)), deg)
        rows.append(None if r is None else r[0])
        if r is not None:
            info[round(float(x), 2)] = r[1]
    good = np.array([r is not None for r in rows])
    T = np.zeros((len(XG), len(TG)))
    gi = np.nonzero(good)[0]
    for k in range(len(TG)):
        T[:, k] = np.interp(XG, XG[gi], np.array([rows[i][k] for i in gi]))
    # light smoothing along x (sigma 0.75 mm) so the facet edge and depth vary smoothly
    s = 0.75 / DX; kx = np.arange(-int(3 * s), int(3 * s) + 1); w = np.exp(-0.5 * (kx / s) ** 2); w /= w.sum()
    Tp = np.pad(T, ((len(kx) // 2, len(kx) // 2), (0, 0)), mode='edge')
    T = np.stack([np.convolve(Tp[:, k], w, mode='valid') for k in range(len(TG))], 1)
    return T, good, info


def interp2(T, x, t):
    fx = np.clip((x - XG[0]) / DX, 0, len(XG) - 1.0001); ft = np.clip(t / 0.005, 0, len(TG) - 1.0001)
    i = fx.astype(int); j = ft.astype(int); u = fx - i; v = ft - j
    return (T[i, j] * (1 - u) * (1 - v) + T[i + 1, j] * u * (1 - v) + T[i, j + 1] * (1 - u) * v + T[i + 1, j + 1] * u * v)


def skin(Y, x, z):
    fx = np.clip((x - XG[0]) / DX, 0, len(XG) - 1.0001); fz = np.clip((z - ZG[0]) / DZ, 0, len(ZG) - 1.0001)
    i = fx.astype(int); j = fz.astype(int); u = fx - i; v = fz - j
    return (Y[i, j] * (1 - u) * (1 - v) + Y[i + 1, j] * u * (1 - v) + Y[i, j + 1] * (1 - u) * v + Y[i + 1, j + 1] * u * v)


def outer_mask(p, Y, zlo, zhi):
    x, z, ay = p[:, 0], p[:, 2], np.abs(p[:, 1])
    m = (x > X_LO) & (x < X_HI) & (ay > 24.0) & (z > zlo) & (z < zhi)
    idx = np.nonzero(m)[0]
    ys = skin(Y, x[idx], z[idx])
    for dz in (0.03, 0.06, 0.1, 0.15):      # the bottom lip sits just below the lowest probe hit
        nn = np.isnan(ys)
        ys[nn] = skin(Y, x[idx][nn], z[idx][nn] + dz)
    ok = ~np.isnan(ys) & (ay[idx] >= ys - OUTER_TOL)
    out = np.zeros(len(p), bool); out[idx[ok]] = True
    return out


def build(out, mode='cand', deg=DEG_DEF, z0=Z0_DEF):
    o = bpy.data.objects[BODY]
    Y = probe(o, XG, ZG, -1)
    T, good, info = table(Y, z0, deg)
    print('DESIGN stations %d of %d designed; blend end %.2f..%.2f; phiA %.1f..%.1f deg; Dmax %.3f mm' % (
        good.sum(), len(XG), min(v['t2'] for v in info.values()), max(v['t2'] for v in info.values()),
        min(v['phiA'] for v in info.values()), max(v['phiA'] for v in info.values()), T.max()), flush=True)
    p = arrays(o)
    nz = np.array((-SLOPE, 0.0, 1.0)); nz /= np.linalg.norm(nz)
    zlim = lambda q: zc(q[:, 0], z0)
    # 1. bisect the outer skin on the crease plane (both sides)
    sel = outer_mask(p, Y, 8.2, 10.2)
    sel &= np.abs(p[:, 2] - zlim(p)) < 0.8
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    nv0 = len(bm.verts)
    faces = [f for f in bm.faces if all(sel[v.index] for v in f.verts)]
    geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
    r = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-4, plane_co=Vector((0, 0, z0)), plane_no=Vector(nz))
    cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    nsharp = 0
    if mode in ('cand', 'gap'):
        for e in cut:
            xm = (e.verts[0].co.x + e.verts[1].co.x) / 2
            if amp(xm) >= 0.25 and not (mode == 'gap' and abs(xm - SHUT_X) < 1.5):
                e.smooth = False; nsharp += 1
    bm.to_mesh(o.data); bm.free(); o.data.update()
    p = arrays(o)
    print('BISECT faces %d, new verts %d, cut edges %d, sharp %d' % (len(faces), len(p) - nv0, len(cut), nsharp), flush=True)
    # 2. displacement below the crease
    t = zlim(p) - p[:, 2]
    if mode == 'groove':
        m = outer_mask(p, Y, 7.5, 10.2) & (np.abs(t) < 0.25)
        x = p[m, 0]; ends = np.clip(np.maximum(x - 26.0, -34.0 - x), 0, None)
        cap = np.sqrt(np.clip(1 - (ends / 0.5) ** 2, 0, 1)) * ((x > -34.5) & (x < 26.5))
        d = 0.35 * np.cos(np.pi * t[m] / 0.5) ** 2 * cap
    else:
        m = outer_mask(p, Y, 6.4, 10.2) & (t > 1e-6) & (t < 2.99)
        x = p[m, 0]; a = amp(x)
        if mode == 'gap':
            a = np.where(np.abs(x - SHUT_X) < 1.5, 0.0, a)
        d = a * interp2(T, x, t[m])
    p[m, 1] -= np.sign(p[m, 1]) * d
    o.data.vertices.foreach_set('co', p.ravel()); o.data.update()
    print('MOVED %d vertices, max %.4f mm, mode %s, deg %.1f, z0 %.2f' % ((d > 1e-7).sum(), d.max(), mode, deg, z0), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


# ---------------------------------------------------------------- gates
GX = np.arange(-38.5, 29.0 + 1e-9, 0.1)
GZ = np.arange(6.5, 10.4 + 1e-9, 0.01)


def crease_scan(y, x):
    """Strongest angle jump (deg) between line fits 0.04-0.22 mm below and above z, for z in the crease window."""
    zs_hi = 9.75 + SLOPE * x - 0.27
    best = (0.0, np.nan, 0.0, 0.0)
    for j, z in enumerate(GZ):
        if z < 8.55 or z > zs_hi:
            continue
        lo = (GZ >= z - 0.22) & (GZ <= z - 0.04); hi = (GZ >= z + 0.04) & (GZ <= z + 0.22)
        if np.isnan(y[lo]).any() or np.isnan(y[hi]).any():
            continue
        sl = np.polyfit(GZ[lo], y[lo], 1)[0]; sh = np.polyfit(GZ[hi], y[hi], 1)[0]
        J = math.degrees(math.atan(sl) - math.atan(sh))
        if J > best[0]:
            best = (J, z, math.degrees(math.atan(sh)), math.degrees(math.atan(sl)))
    return best


def notch(y, z):
    """Groove depth: how far the skin dips inside the chord over the 0.6 mm below and 0.3 mm above the line."""
    m = (GZ >= z - 0.6) & (GZ <= z + 0.3)
    if np.isnan(y[m]).any():
        return np.nan
    zz, yy = GZ[m], y[m]
    ch = np.interp(zz, [zz[0], zz[-1]], [yy[0], yy[-1]])
    up = (zz >= z)
    return float(max(0.0, (ch - yy)[~up].max() if (~up).any() else 0, (ch - yy)[up].max()))


def topo(me):
    bm = bmesh.new(); bm.from_mesh(me)
    r = (sum(e.is_boundary for e in bm.edges), sum(not e.is_manifold for e in bm.edges))
    bm.free(); return r


def selfx(me, box=((-39.5, 29.8), (23.0, 29.0), (6.0, 10.6))):
    bm = bmesh.new(); bm.from_mesh(me)
    dele = [f for f in bm.faces if not all(box[0][0] < v.co.x < box[0][1] and box[1][0] < abs(v.co.y) < box[1][1]
                                           and box[2][0] < v.co.z < box[2][1] for v in f.verts)]
    bmesh.ops.delete(bm, geom=dele, context='FACES_ONLY')
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    t = BVHTree.FromBMesh(bm, epsilon=0.0)
    vs = [set(v.index for v in f.verts) for f in bm.faces]
    n = sum(1 for a, b in t.overlap(t) if a < b and not (vs[a] & vs[b]))
    bm.free(); return n


def G(name, ok, msg):
    print('GATE %-26s %s  %s' % (name, 'PASS' if ok else 'FAIL', msg), flush=True)
    return bool(ok)


def gates(base_path, rdir=None, tag=None):
    o = bpy.data.objects[BODY]
    with bpy.data.libraries.load(base_path) as (src, dst):
        dst.meshes = ['body']
    bme = dst.meshes[0]
    tmp = bpy.data.objects.new('_base_body', bme)
    res = {}
    # geometry probes, both sides
    Yc = {s: probe(o, GX, GZ, s) for s in (-1, 1)}
    Yb = {s: probe(tmp, GX, GZ, s) for s in (-1, 1)}
    span = (GX >= SPAN[0] - 1e-9) & (GX <= SPAN[1] + 1e-9)
    allok = True
    for s, nm in ((-1, 'L'), (1, 'R')):
        # door-shut channel stations (a gap in the base skin): not measurable, counted as undetected
        # (the channel leans, so a station is a channel station when the base skin dips anywhere in the measured window)
        win = np.lib.stride_tricks.sliding_window_view(np.pad(Yb[s], ((10, 10), (0, 0)), mode='edge'), 21, axis=0)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            dev = np.abs(Yb[s] - np.nanmedian(win, axis=2)) > 0.05
        zsh = 9.75 + SLOPE * GX - 0.27
        chan = np.array([dev[i, (GZ >= 8.33) & (GZ <= zsh[i] + 0.22)].any() for i in range(len(GX))])
        chank = np.array([dev[i, (GZ >= zc(GX[i]) - 1.85) & (GZ <= zc(GX[i]) + 0.07)].any() for i in range(len(GX))])
        det = np.zeros(len(GX), bool); zst = np.full(len(GX), np.nan); jmp = np.zeros(len(GX))
        for i in np.nonzero(span & ~chan)[0]:
            J, z, _, _ = crease_scan(Yc[s][i], GX[i])
            jmp[i] = J
            if J >= 6.0:
                det[i] = True; zst[i] = z
        xi = GX[span]; di = det[span]
        run = 0; worst = 0
        for k in range(len(xi)):
            run = 0 if di[k] else run + 1; worst = max(worst, run)
        gapmm = worst * 0.1
        zz = zst[span][di]; xx = xi[di]
        if len(zz) > 3:
            fit = np.polyfit(xx, zz, 1); resid = np.abs(zz - np.polyval(fit, xx)).max()
            zlo, zhi = zz.min(), zz.max()
        else:
            resid = np.inf; zlo = zhi = np.nan
        allok &= G('G1 height %s' % nm, len(zz) > 3 and zlo >= 8.8 and zhi <= 9.6,
                   'crease z %.2f..%.2f over x %.1f..%.1f (target 9.2 +/- 0.4), detected %d/%d stations' % (
                       zlo, zhi, SPAN[0], SPAN[1], di.sum(), len(di)))
        allok &= G('G1 continuity %s' % nm, resid <= 0.15 and gapmm <= 0.5,
                   'max |z - line fit| %.3f mm (<= 0.15), longest undetected run %.1f mm (<= 0.5; shut channel x %s counted as undetected)' % (
                       resid, gapmm, ','.join('%.1f' % v for v in GX[span & chan])))
        for x0 in (-30.0, 0.0, 20.0):
            i = int(np.argmin(np.abs(GX - x0)))
            J, z, ph, pl = crease_scan(Yc[s][i], GX[i]); Jb, zb_, _, _ = crease_scan(Yb[s][i], GX[i])
            nd = notch(Yc[s][i], z) if not np.isnan(z) else np.nan
            allok &= G('G2 section x%+.0f %s' % (x0, nm), J >= 6.0 and 8.8 <= z <= 9.6 and nd <= 0.03,
                       'z %.2f: skin %.1f deg above, %.1f deg below, jump %.1f deg (>= 6); groove dip %.3f mm (<= 0.03); base jump %.1f' % (
                           z, ph, pl, J, nd, Jb))
            res['sec_%s_%+.0f' % (nm, x0)] = dict(z=z, above=ph, below=pl, jump=J, base_jump=Jb, dip=nd)
        # smoothness: displacement field vs base
        dY = Yb[s] - Yc[s]                         # inward displacement
        valid = ~np.isnan(dY)
        dYz = np.where(valid, dY, 0.0)
        gx = np.abs(np.diff(dYz, axis=0)) / 0.1
        vx = valid[1:] & valid[:-1]
        gxm = np.nanmax(np.where(vx, gx, 0))
        out_band = np.zeros_like(valid)
        zcg = zc(GX)[:, None]
        out_band = (GZ[None, :] > zcg + 0.02)          # above the crease
        upmax = np.nanmax(np.abs(np.where(valid & out_band, dY, 0)))
        allok &= G('G4 smooth along x %s' % nm, gxm <= 0.15,
                   'max |d(displacement)/dx| %.3f mm/mm (<= 0.15; abrupt ends/gaps fail)' % gxm)
        allok &= G('G4 above crease still %s' % nm, upmax <= 0.002, 'max |displacement| above the crease %.4f mm' % upmax)
        # no new kinks below the crease: slope-angle jump vs base, windows kept clear of the crease line (upper fit ends 0.08 below it)
        kc = []; kb = []
        for i in np.nonzero(span & ~chank)[0]:
            for Yd, acc in ((Yc[s], kc), (Yb[s], kb)):
                y = Yd[i]; z0 = zc(GX[i])
                best = 0.0
                for z in np.arange(z0 - 1.6, z0 - 0.30 + 1e-9, 0.05):
                    lo = (GZ >= z - 0.22) & (GZ <= z - 0.04); hi = (GZ >= z + 0.04) & (GZ <= z + 0.22)
                    if np.isnan(y[lo]).any() or np.isnan(y[hi]).any():
                        continue
                    J = math.degrees(math.atan(np.polyfit(GZ[lo], y[lo], 1)[0]) - math.atan(np.polyfit(GZ[hi], y[hi], 1)[0]))
                    best = max(best, abs(J))
                acc.append(best)
        kc = np.array(kc); kb = np.array(kb)
        allok &= G('G4 no new kink below %s' % nm, (kc - kb).max() <= 3.0 and kc.max() <= kb.max() + 1.0,
                   'max local angle jump in the band below the crease %.1f deg (base %.1f); worst station increase %.1f deg at x %.1f (<= 3); shut channel stations skipped %d' % (
                       kc.max(), kb.max(), (kc - kb).max(), GX[span & ~chank][int(np.argmax(kc - kb))], (span & chank).sum()))
        res['G1_%s' % nm] = dict(zlo=zlo, zhi=zhi, resid=resid, gap=gapmm, n=int(di.sum()))
    # topology / self-intersection / nothing moves outside the band
    tc, tb = topo(o.data), topo(bme)
    allok &= G('G5 open/non-manifold', tc == tb, 'body boundary/non-manifold edges %s (base %s)' % (tc, tb))
    sc, sb = selfx(o.data), selfx(bme)
    allok &= G('G5 self-intersections', sc <= sb, 'band-box face crossings %d (base %d)' % (sc, sb))
    pc = arrays(o); pb = np.empty(len(bme.vertices) * 3); bme.vertices.foreach_get('co', pb); pb = pb.reshape(-1, 3)
    n0 = len(pb); mv = np.linalg.norm(pc[:n0] - pb, axis=1) > 1e-6
    q = pb[mv]
    inband = (q[:, 0] > X_LO) & (q[:, 0] < X_HI) & (np.abs(q[:, 1]) > 24) & (q[:, 2] <= zc(q[:, 0]) + 0.26) & (q[:, 2] > 6.4)
    new = pc[n0:]
    newok = (np.abs(new[:, 2] - zc(new[:, 0])) < 0.3) & (new[:, 0] > X_LO) & (new[:, 0] < X_HI) if len(new) else np.array([True])
    others = []
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and ob.name not in (BODY, '_base_body'):
            others.append(ob.name)
    allok &= G('G5 band only', inband.all() and newok.all(),
               '%d moved vertices, %d outside band; %d new vertices, %d off the crease plane' % (
                   mv.sum(), (~inband).sum(), len(new), (~newok).sum() if len(new) else 0))
    if rdir:
        allok &= imggates(Path(rdir), tag, res)
    print('GATES', 'ALL PASS' if allok else 'SOME FAIL', flush=True)
    bpy.data.objects.remove(tmp)
    return allok


# ---------------------------------------------------------------- renders
def cam_ref(S, name):
    j = json.load(open(REF / 'cameras' / (name + '.json')))
    c = bpy.data.objects.new('r_' + name, bpy.data.cameras.new('r_' + name)); S.collection.objects.link(c)
    c.location = j['location']; c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Quaternion(j['rotation_quat_wxyz'])
    c.data.type = j['type']; c.data.lens = j['lens_mm']; c.data.sensor_width = j.get('sensor_width_mm') or 36
    c.data.clip_start = 1; c.data.clip_end = 2000
    for k in ('sensor_fit', 'shift_x', 'shift_y'):
        if j.get(k) is not None:
            setattr(c.data, k, j[k])
    return c, 1440, round(1440 * j['height'] / j['width'])


def aim(S, name, loc, target, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); S.collection.objects.link(c)
    c.location = loc; c.rotation_mode = 'QUATERNION'
    c.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    c.data.lens = lens; c.data.clip_start = 1; c.data.clip_end = 2000
    return c, 1440, 893


def shots(S):
    mk = {m.frame: m.camera for m in S.timeline_markers}
    out = [(nm, mk[f], 1440, 893) for f, nm in ((1, 'c01'), (2, 'c02'), (3, 'c03'), (11, 'c11'))]
    c, w, h = cam_ref(S, 'photo-side'); out.append(('photo-side', c, w, h))
    c, w, h = aim(S, 'close-sillL', (-5, -180, 12), (-5, -26, 8.6), 120); out.append(('close-sillL', c, w, h))
    c, w, h = aim(S, 'close-shutL', (-40, -110, 16), (-32, -26, 8.4), 200); out.append(('close-shutL', c, w, h))
    c, w, h = aim(S, 'close-rearL', (22, -110, 16), (25, -26, 8.4), 200); out.append(('close-rearL', c, w, h))
    c, w, h = aim(S, 'close-sillR', (0, 180, 12), (0, 26, 8.6), 120); out.append(('close-sillR', c, w, h))
    return out


def zebra_matcap(outdir):
    """A striped matcap (horizontal reflection bands) for a zebra render in Workbench."""
    p = Path(outdir) / 'zebra_matcap.png'
    n = 256; img = bpy.data.images.new('zeb', n, n)
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    band = (np.sin(yy * np.pi * 9) > 0).astype(float) * 0.8 + 0.1
    px = np.stack([band, band, band, np.ones_like(band)], -1).astype(np.float32)
    img.pixels.foreach_set(px.ravel()); img.filepath_raw = str(p); img.file_format = 'PNG'; img.save()
    sl = bpy.context.preferences.studio_lights.load(str(p), 'MATCAP')
    return sl.name


def render(outdir, tag, want=None):
    S = bpy.context.scene; outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    S.render.resolution_percentage = 100; S.render.image_settings.file_format = 'PNG'
    sh = S.display.shading
    proj = {}
    SH = shots(S)
    for m in list(S.timeline_markers):   # bound markers would override S.camera at render time (not saved)
        S.timeline_markers.remove(m)
    for nm, c, w, h in SH:
        if want and nm not in want and nm.replace('zebra-', '') not in want:
            continue
        S.camera = c; S.render.resolution_x = w; S.render.resolution_y = h
        S.render.filepath = str(outdir / f'{tag}_{nm}.png'); bpy.ops.render.render(write_still=True)
        print('RENDERED', nm, flush=True)
        proj[nm] = project(S, c, w, h)
    # zebra (matcap stripes) on the sill close-ups
    saved = (sh.light, sh.studio_light, sh.color_type)
    try:
        sh.light = 'MATCAP'; sh.studio_light = zebra_matcap(outdir); sh.color_type = 'SINGLE'
        for nm, c, w, h in SH:
            if not nm.startswith('close-') and nm != 'photo-side':
                continue
            S.camera = c; S.render.resolution_x = w; S.render.resolution_y = h
            S.render.filepath = str(outdir / f'{tag}_zebra-{nm}.png'); bpy.ops.render.render(write_still=True)
            print('RENDERED zebra', nm, flush=True)
    finally:
        sh.light, sh.studio_light, sh.color_type = saved
    json.dump(proj, open(outdir / f'{tag}_proj.json', 'w'))


def project(S, c, w, h):
    from bpy_extras.object_utils import world_to_camera_view
    o = bpy.data.objects[BODY]
    me = o.data
    bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons], epsilon=0.0)
    side = -1 if (c.matrix_world.translation.y < 0) else 1
    pts = []
    for x in np.arange(SPAN[0], SPAN[1] + 1e-9, 0.1):
        z = float(zc(x)); hit = bvh.ray_cast(Vector((x, side * 40, z)), Vector((0, -side, 0)), 30)
        if hit[0] is None:
            continue
        q = world_to_camera_view(S, c, hit[0] + Vector((0, side * 0.002, 0)))
        # visible from the camera?
        org = c.matrix_world.translation; dv = (hit[0] - org); L = dv.length
        h2 = bvh.ray_cast(org, dv.normalized(), L + 1)
        vis = h2[0] is not None and (h2[0] - hit[0]).length < 0.05
        pts.append([float(x), float(q.x * w), float((1 - q.y) * h), bool(vis)])
    return pts


def imggates(rdir, tag, res):
    ok = True
    proj = json.load(open(rdir / f'{tag}_proj.json'))
    for nm in ('photo-side', 'c03'):
        im = bpy.data.images.load(str(rdir / f'{tag}_{nm}.png'))
        w, h = im.size; px = np.array(im.pixels[:]).reshape(h, w, 4)[::-1, :, :3]
        Lm = (0.299 * px[..., 0] + 0.587 * px[..., 1] + 0.114 * px[..., 2]) * 255
        cols = {}
        for x, u, v, vis in proj[nm]:
            if vis:
                cols.setdefault(int(round(u)), []).append((x, v))
        steps = []
        for u in sorted(cols):
            x, v = cols[u][0]
            rows = np.arange(math.floor(v) - 4, math.ceil(v) + 5)
            prof = Lm[rows, u]
            r = rows - v
            # the line is sub-pixel: let the step sit at any of the row boundaries within +/-1 px of the projection
            c = 0.0
            for off in (-1.0, -0.5, 0.0, 0.5, 1.0):
                A = np.stack([np.ones_like(r), r, (r > off).astype(float)], 1)
                keep = (r >= off - 2.2) & (r <= off + 3.2)
                cc = np.linalg.lstsq(A[keep], prof[keep], rcond=None)[0][2]
                c = cc if abs(cc) > abs(c) else c
            steps.append((x, u, c))
        st = np.array(steps)
        vis = np.abs(st[:, 2]) >= 3.0
        # longest run of invisible columns in mm along the line
        run = 0.0; worst = 0.0
        for k in range(len(st)):
            if vis[k]:
                run = 0.0
            else:
                run += (st[k, 0] - st[k - 1, 0]) if k else 0.0; worst = max(worst, run)
        frac = vis.mean()
        ok &= G('G3 render %s' % nm, frac >= 0.9 and worst <= 1.5,
                'luminance step at the line: median %.1f levels, %.0f%% of %d columns >= 3, longest invisible run %.1f mm (<= 1.5)' % (
                    np.median(np.abs(st[:, 2])), 100 * frac, len(st), worst))
        res['G3_' + nm] = dict(median=float(np.median(np.abs(st[:, 2]))), frac=float(frac), worst=worst)
        bpy.data.images.remove(im)
    return ok


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'build':
        build(Path(a[1]), a[2] if len(a) > 2 else 'cand', float(a[3]) if len(a) > 3 else DEG_DEF,
              float(a[4]) if len(a) > 4 else Z0_DEF)
    elif a[0] == 'gates':
        ok = gates(a[1], a[2] if len(a) > 2 else None, a[3] if len(a) > 3 else None)
        sys.exit(0 if ok else 3)
    elif a[0] == 'render':
        render(a[1], a[2], a[3].split(',') if len(a) > 3 else None)


main()
