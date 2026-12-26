"""Tail packet P5: lamp-seat shelf (S05), boot-lip second shelf (S03), rear-shoulder roll (S04).

    Blender -b COPY.blend --python-exit-code 1 -P tail.py -- build OUT.blend [s05] [s03] [s04]

Everything is measured from the loaded file, so it re-runs on later mains. Writes OUT.blend and OUT.json (numbers,
gates and negative controls). An item whose gates fail (or whose control passes) is reverted and not saved.

S05: `body` faces carrying 'Alloy' behind the tail lamps (x > 60) are the exposed seat shelf; they take the seat's
'Graphite'. Geometry is not moved.
S03: per |y| column the lid profile x(z) is sampled; the lip nose is the rear-most point under the deck. Between the
anchor z_a = z_n - L on the straight tail face and the nose, x is replaced by a monotone cubic (value and slope of
the tail face at z_a, the nose with a vertical tangent at z_n). The deck and the nose above z_n are untouched, so the
single crisp break stays where it is. Fill only (no vertex moves inward). The edit runs full strength to |y| = Y0 and fades out over RUNOUT. Only x moves.
S04 (only after S03 ships): per x station over the quarter shoulder the top profile z(y) is smoothed along y with
a Gaussian (linear parts are invariant) and the difference applied in z, fading in x and |y|; spreads the roll.
"""
import bpy, json, math, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

Y0, RUNOUT = 18.5, 3.0
L0, LMAX = 2.0, 2.6
DY, DZ = 0.05, 0.01
Z_LO, Z_HI = 27.8, 31.4
EXC_MAX = 0.05
SIL_TOL = 0.25


def arr(me, attr, n, k=3, dt=np.float64):
    a = np.empty(n * k, dt); getattr(me, attr).foreach_get('co' if attr == 'vertices' else attr, a)
    return a.reshape(-1, k) if k > 1 else a


def verts(me):
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def set_verts(me, co):
    me.vertices.foreach_set('co', co.ravel()); me.update()


def topo(me):
    ne = len(me.edges); ei = np.empty(len(me.loops), np.int64); me.loops.foreach_get('edge_index', ei)
    c = np.bincount(ei, minlength=ne)
    return dict(open=int((c == 1).sum()), nonmanifold=int((c > 2).sum()), verts=len(me.vertices), faces=len(me.polygons))


def bvh_of(o):
    return BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())


def profile(bvh, y, zs):
    xs = np.full(len(zs), np.nan); nz = np.full(len(zs), np.nan)
    for i, z in enumerate(zs):
        h = bvh.ray_cast(Vector((90, y, z)), Vector((-1, 0, 0)))
        if h[0] is not None: xs[i] = h[0].x; nz[i] = h[1].z
    return xs, nz


def lip_metrics(bvh, y):
    """principal lip = first deck point (nz > 0.7) scanning up; excursion = largest outward return below it,
    scanning up from the tail face (running-min reversal, as in the catalogue)."""
    zs = np.arange(28.6, 31.4, DZ); xs, nz = profile(bvh, y, zs)
    k = np.where((nz > 0.7) & (zs > 29.9))[0]; top = k[0] if len(k) else len(zs) - 1
    m = np.minimum.accumulate(xs[:top]); exc = xs[:top] - m
    i = int(np.nanargmax(xs[max(top - 40, 0):top])) + max(top - 40, 0)
    # crispness: z span from nz < 0.35 to nz > 0.85 around the break
    lo = np.where(nz[:top + 30] < 0.35)[0]; hi = np.where((nz > 0.85) & (zs > zs[top]))[0]
    span = float(zs[hi[0]] - zs[lo[lo < hi[0]][-1]]) if len(lo) and len(hi) and (lo < hi[0]).any() else None
    return dict(y=y, lip_z=float(zs[top]), nose_z=float(zs[i]), nose_x=float(xs[i]),
                excursion=float(np.nanmax(exc)), exc_z=float(zs[int(np.nanargmax(exc))]), break_span=span)


def silhouette(o):
    co = verts(o.data); x, z = co[:, 0], co[:, 2]
    xb = np.round(x / 0.05).astype(int); zb = np.round(z / 0.05).astype(int)
    def env(keys, vals, red):
        order = np.argsort(keys); k = keys[order]; v = vals[order]
        u, s = np.unique(k, return_index=True); return dict(zip(u.tolist(), red.reduceat(v, s).tolist()))
    sel = x > 40
    return env(xb[sel], z[sel], np.maximum), env(zb[sel], x[sel], np.maximum), env(xb[sel], z[sel], np.minimum)


def sil_diff(a, b, skip=None):
    worst = 0.0; where = None
    for i, d in enumerate(a):
        for k in set(d) & set(b[i]):
            if skip and ((i == 1 and skip[0] <= k * 0.05 <= skip[1]) or (i != 1 and skip[0] <= d[k] <= skip[1])):
                continue
            e = abs(d[k] - b[i][k])
            if e > worst: worst, where = e, (i, k * 0.05)
    return worst, where


def overlaps(me, co, face_idx, region_idx):
    def tree(idx):
        P = [tuple(me.polygons[i].vertices) for i in idx]
        used = sorted({v for p in P for v in p}); m = {v: j for j, v in enumerate(used)}
        return BVHTree.FromPolygons([tuple(co[v]) for v in used], [tuple(m[v] for v in p) for p in P]), used, P
    ta, ua, pa = tree(face_idx); tb, ub, pb = tree(region_idx)
    n = 0
    for i, j in ta.overlap(tb):
        if set(pa[i]) & set(pb[j]): continue   # neighbours sharing a vertex
        n += 1
    return n


# ---------------------------------------------------------------- S05
def s05(o, rep):
    me = o.data; mats = [m.name if m else None for m in me.materials]
    n = len(me.polygons); mi = np.empty(n, np.int32); me.polygons.foreach_get('material_index', mi)
    pc = np.empty(n * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
    alloy = [i for i, m in enumerate(mats) if m == 'Alloy']; g = mats.index('Graphite')
    sel = np.where(np.isin(mi, alloy) & (pc[:, 0] > 60))[0]
    P = pc[sel]
    sym = bool(len(P)) and np.allclose(np.sort(P[P[:, 1] > 0][:, 1]), np.sort(-P[P[:, 1] < 0][:, 1]), atol=1e-4)
    rep['s05'] = dict(faces=int(len(sel)), symmetric=sym, from_='Alloy', to='Graphite',
                      box=[P.min(0).round(3).tolist(), P.max(0).round(3).tolist()] if len(P) else None)
    mi[sel] = g; me.polygons.foreach_set('material_index', mi); me.update()
    return sel


def seat_depth(bvh, box):
    (x0, y0, z0), (x1, y1, z1) = box; out = []
    for y in np.linspace(y0, y1, 15):
        for z in np.linspace(z0, z1, 6):
            for s in (1, -1):
                h = bvh.ray_cast(Vector((90, s * y, z)), Vector((-1, 0, 0)))
                out.append(h[0].x if h[0] is not None else np.nan)
    return np.array(out)


def border_map(o, side, z0=24.9, z1=26.1):
    """rays along the lamp's outer side face: x of the Graphite/red border per z row"""
    me = o.data; mats = [m.name for m in me.materials]; b = bvh_of(o); xs = np.arange(65.80, 66.70, 0.005); out = []
    for z in np.arange(z0, z1, 0.02):
        last = None
        for x in xs:
            h = b.ray_cast(Vector((x, side * 35, z)), Vector((0, -side, 0)))
            if h[0] is None: continue
            m = mats[me.polygons[h[2]].material_index]
            if m == 'Graphite': last = x
            elif 'red' in m and last is not None: out.append((z, (last + x) / 2)); break
    a = np.array(out); c = np.polyfit(a[:, 0], a[:, 1], 2); r = a[:, 1] - np.polyval(c, a[:, 0])
    return dict(rows=len(a), resid_max=float(np.abs(r).max()), row_step_max=float(np.abs(np.diff(a[:, 1])).max()))


def s05_border(rep, z0=24.85, z1=26.15):
    """one clean outer lens border: on the outer side face of `tail_lamp_p1_lens` (both sides) the Graphite/red
    split follows the lens triangles and saws. Fit the border line x = a + b z, bisect the border faces exactly on
    that plane and re-seat the existing materials by side of the line. No vertex moves; colours stay the approved ones."""
    import bmesh
    o = bpy.data.objects['tail_lamp_p1_lens']; me = o.data; mats = [m.name for m in me.materials]
    gset = [i for i, m in enumerate(mats) if m == 'Graphite']; rset = [i for i, m in enumerate(mats) if m.startswith('Lamp red')]
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); info = []
    for s in (1, -1):
        F = [f for f in bm.faces if f.normal.y * s > 0.7 and f.calc_center_median().y * s > 24.5
             and z0 < f.calc_center_median().z < z1 and f.material_index in gset + rset]
        mid = []
        for z in np.arange(z0, z1, 0.1):
            g = [f.calc_center_median().x for f in F if f.material_index in gset and z <= f.calc_center_median().z < z + 0.1]
            r = [f.calc_center_median().x for f in F if f.material_index in rset and z <= f.calc_center_median().z < z + 0.1]
            if g and r: mid.append((z + 0.05, 0.5 * (max(g) + min(r))))
        mid = np.array(mid); b_, a_ = np.polyfit(mid[:, 0], mid[:, 1], 1)
        line = lambda z: a_ + b_ * z
        band = [f for f in F if abs(f.calc_center_median().x - line(f.calc_center_median().z)) < 0.15]
        gidx = max(gset, key=lambda i: sum(f.material_index == i for f in F))
        ridx = max(rset, key=lambda i: sum(f.material_index == i for f in band))
        geom = list({e for f in band for e in f.edges}) + band + list({v for f in band for v in f.verts})
        nrm = Vector((1, 0, -b_)).normalized(); co = Vector((a_, 0, 0))
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=nrm)
        bm.faces.ensure_lookup_table()
        n = 0
        for f in bm.faces:
            c = f.calc_center_median()
            if f.normal.y * s > 0.7 and c.y * s > 24.5 and z0 < c.z < z1 and f.material_index in gset + rset \
                    and abs(c.x - line(c.z)) < 0.15:
                want = gidx if c.x < line(c.z) else ridx
                if f.material_index != want: f.material_index = want; n += 1
        info.append(dict(side=s, line=[float(a_), float(b_)], fit_resid=float(np.abs(mid[:, 1] - line(mid[:, 0])).max()),
                         reclassified=n, cut_edges=len([e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)])))
    bm.to_mesh(me); bm.free(); me.update()
    rep['s05_border'] = dict(sides=info)


# ---------------------------------------------------------------- S03
def s03_target(o, rep):
    bvh = bvh_of(o); zs = np.arange(Z_LO, Z_HI, DZ)
    ys = np.arange(0, Y0 + RUNOUT + DY, DY); cols = []
    for y in ys:
        xs, nz = profile(bvh, y, zs)
        k = np.where((nz > 0.7) & (zs > 29.9))[0]; top = k[0] if len(k) else None
        cols.append((xs, nz, top))
    # nose z from shelf columns, smoothed and extrapolated in y (quadratic fit)
    zn, yy = [], []
    for y, (xs, nz, top) in zip(ys, cols):
        if top is None or y > Y0: continue
        w = slice(top - 40, top); i = int(np.nanargmax(xs[w])) + top - 40
        zn.append(zs[i]); yy.append(y)
    c = np.polyfit(yy, zn, 2); P = []
    for y, (xs, nz, top) in zip(ys, cols):
        z_n = float(np.polyval(c, y)); x_n = float(np.interp(z_n, zs, xs))
        L = L0
        while True:
            z_a = z_n - L; x_a = float(np.interp(z_a, zs, xs))
            s_a = float((np.interp(z_a + 0.05, zs, xs) - np.interp(z_a - 0.05, zs, xs)) / 0.1)
            ch = (x_n - x_a) / L
            alpha = s_a / ch if ch != 0 else 9
            if (ch < 0 and 0 <= alpha <= 2.8) or L >= LMAX: break
            L += 0.1
        P.append((z_a, x_a, s_a, z_n, x_n, L, alpha))
    P = np.array(P)
    rep['s03_fit'] = dict(nose_z_poly=c.tolist(), L_range=[float(P[:, 5].min()), float(P[:, 5].max())],
                          alpha_max=float(P[:, 6].max()), alpha_min=float(P[:, 6].min()))
    return ys, P, bvh


def herm(t, x0, m0, x1, m1, h):
    t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * x0 + (t3 - 2 * t2 + t) * h * m0 + (-2 * t3 + 3 * t2) * x1 + (t3 - t2) * h * m1


def s03_apply(o, rep, ys, P, bvh):
    me = o.data; co = verts(me); ay = np.abs(co[:, 1])
    za = np.interp(ay, ys, P[:, 0]); zn = np.interp(ay, ys, P[:, 3])
    cand = np.where((co[:, 0] > 68.5) & (ay <= Y0 + RUNOUT) & (co[:, 2] > za - 1e-6) & (co[:, 2] < zn - 1e-6))[0]
    # only vertices on the outer (first-hit) skin
    on = []
    for v in cand:
        h = bvh.ray_cast(Vector((90, co[v, 1], co[v, 2])), Vector((-1, 0, 0)))
        if h[0] is not None and abs(h[0].x - co[v, 0]) < 0.01: on.append(v)
    on = np.array(on, int)
    y = ay[on]; z = co[on, 2]
    g = lambda k: np.interp(y, ys, P[:, k])
    z_a, x_a, s_a, z_n, x_n = g(0), g(1), g(2), g(3), g(4)
    h = z_n - z_a; t = np.clip((z - z_a) / h, 0, 1)
    xt = herm(t, x_a, s_a, x_n, 0.0, h)
    u = np.clip((y - Y0) / RUNOUT, 0, 1); w = 1 - u * u * (3 - 2 * u)
    new = co.copy(); new[on, 0] = co[on, 0] + w * np.maximum(xt - co[on, 0], 0.0)   # fill only: nothing recedes
    d = new[on, 0] - co[on, 0]
    rep['s03'] = dict(moved=int((np.abs(d) > 1e-6).sum()), skipped_hidden=int(len(cand) - len(on)),
                      dx_max=float(d.max()), dx_min=float(d.min()), full_to=Y0, runout=RUNOUT)
    return co, new, on


# ---------------------------------------------------------------- S04
S04_X = (64.5, 66.5, 68.5, 69.5)      # run-in, full, full, run-out
S04_Y = (21.1, 21.6, 24.9, 25.4)      # |y| run-in, full, full, run-out
S04_SIGMA = 0.45                     # Gaussian along y (mm): spreads the roll, linear parts are invariant


def s04_grid(bvh):
    xs = np.arange(S04_X[0], S04_X[3] + 1e-6, 0.05); ys = np.arange(-26.0, -20.0, 0.02)
    Z = np.full((len(xs), len(ys)), np.nan)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            h = bvh.ray_cast(Vector((x, y, 50)), Vector((0, 0, -1)))
            if h[0] is not None and h[1].z > 0.1 and h[0].z > 27.0: Z[i, j] = h[0].z
    k = np.arange(-int(4 * S04_SIGMA / 0.02), int(4 * S04_SIGMA / 0.02) + 1) * 0.02
    g = np.exp(-0.5 * (k / S04_SIGMA) ** 2); g /= g.sum(); D = np.zeros_like(Z)
    for i in range(len(xs)):
        z = Z[i]; ok = ~np.isnan(z)
        if ok.sum() < len(k): continue
        zz = np.interp(np.arange(len(z)), np.where(ok)[0], z[ok])
        pad = np.concatenate([2 * zz[0] - zz[len(k) // 2:0:-1], zz, 2 * zz[-1] - zz[-2:-len(k) // 2 - 2:-1]])
        sm = np.convolve(pad, g, mode='valid')[:len(z)]
        D[i] = np.where(ok, sm - zz, 0.0)
    return xs, ys, D


def ramp(v, a, b, c, d):
    u0 = np.clip((v - a) / (b - a), 0, 1); u1 = np.clip((d - v) / (d - c), 0, 1)
    return (u0 * u0 * (3 - 2 * u0)) * (u1 * u1 * (3 - 2 * u1))


def s04_apply(o, rep):
    me = o.data; co = verts(me); bvh = bvh_of(o); xs, ys, D = s04_grid(bvh)
    ay = np.abs(co[:, 1])
    cand = np.where((co[:, 0] > S04_X[0]) & (co[:, 0] < S04_X[3]) & (ay > S04_Y[0]) & (ay < S04_Y[3]) & (co[:, 2] > 27.5))[0]
    on = []
    for v in cand:
        h = bvh.ray_cast(Vector((co[v, 0], co[v, 1], 50)), Vector((0, 0, -1)))
        if h[0] is not None and abs(h[0].z - co[v, 2]) < 0.01: on.append(v)
    on = np.array(on, int)
    fi = (co[on, 0] - xs[0]) / 0.05; fj = (-ay[on] - ys[0]) / 0.02
    i0 = np.clip(fi.astype(int), 0, len(xs) - 2); j0 = np.clip(fj.astype(int), 0, len(ys) - 2)
    ti = fi - i0; tj = fj - j0
    d = (D[i0, j0] * (1 - ti) * (1 - tj) + D[i0 + 1, j0] * ti * (1 - tj) + D[i0, j0 + 1] * (1 - ti) * tj + D[i0 + 1, j0 + 1] * ti * tj)
    w = ramp(co[on, 0], *S04_X) * ramp(ay[on], *S04_Y)
    new = co.copy(); new[on, 2] += w * d
    k = int(np.argmax(np.abs(w * d)))
    rep['s04'] = dict(moved=int((np.abs(w * d) > 1e-6).sum()), dz_min=float((w * d).min()), dz_max=float((w * d).max()),
                      worst_at=co[on[k]].round(3).tolist(),
                      sigma=S04_SIGMA, x=S04_X, y=S04_Y)
    return co, new, on


def roll_metrics(bvh, x, side=-1):
    """section at x: profile from above over |y| 20.5-25.6; max normal turn in any 0.9 mm arc window, and the
    arc length carrying the middle 80 % of the turn between the side wall and the top"""
    P = []
    for a in np.arange(20.5, 25.6, 0.01):
        h = bvh.ray_cast(Vector((x, side * a, 50)), Vector((0, 0, -1)))
        if h[0] is not None and h[1].z > 0.1 and h[0].z > 27.0: P.append((a, h[0].z))
    P = np.array(P)[::-1]   # outboard -> inboard
    t = np.diff(P, axis=0); s = np.concatenate([[0], np.cumsum(np.hypot(t[:, 0], t[:, 1]))])
    ang = np.degrees(np.arctan2(t[:, 1], -t[:, 0])); sm = 0.5 * (s[1:] + s[:-1])
    worst = 0.0
    for k in range(len(sm)):
        m = (sm >= sm[k]) & (sm <= sm[k] + 0.9)
        worst = max(worst, float(ang[m].max() - ang[m].min()))
    # roll width: arc over which the turn rate (deg/mm, 0.3 mm running mean) exceeds half its peak
    u = np.arange(sm[0], sm[-1], 0.01); au = np.interp(u, sm, ang); kap = -np.gradient(au, 0.01)
    kap = np.convolve(kap, np.ones(30) / 30, mode='same'); pk = int(np.argmax(kap)); half = kap[pk] / 2
    lo = pk; hi = pk
    while lo > 0 and kap[lo] > half: lo -= 1
    while hi < len(kap) - 1 and kap[hi] > half: hi += 1
    return dict(x=x, worst_turn_09=worst, peak_rate=float(kap[pk]), roll_width=float(u[hi] - u[lo]),
                peak_at=[float(np.interp(u[pk], s, P[:, 0])), float(np.interp(u[pk], s, P[:, 1]))])


def rear_outline(o):
    co = verts(o.data); sel = co[:, 0] > 55
    zb = np.round(co[sel, 2] / 0.05).astype(int); ay = np.abs(co[sel, 1])
    order = np.argsort(zb); k = zb[order]; v = ay[order]; u, i = np.unique(k, return_index=True)
    return dict(zip(u.tolist(), np.maximum.reduceat(v, i).tolist()))


def lip_report(bvh):
    return [lip_metrics(bvh, y) for y in (0, 8, -8, 16, -16, 18, -18, 19, -19)]


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    assert a[0] == 'build'; out = a[1]; items = set(a[2:]) or {'s05', 's03'}
    o = bpy.data.objects['body']; me = o.data
    rep = dict(items=sorted(items), gates={}, controls={}, shipped=[])
    t0 = topo(me); sil0 = silhouette(o); co_base = verts(me)
    bvh0 = bvh_of(o)
    G, C = rep['gates'], rep['controls']

    if 's05' in items:
        sel = s05(o, rep)
        box = rep['s05']['box']
        bx = [[box[0][0] - 0.2, 10.0, box[0][2] - 0.05], [box[1][0] + 0.2, 18.5, box[1][2] + 0.05]]
        # material-only change: seat depth identical; lifted-border control must fail
        d0 = seat_depth(bvh0, bx); d1 = seat_depth(bvh_of(o), bx)
        G['s05_seat_depth'] = dict(max_dx=float(np.nanmax(np.abs(d1 - d0))), ok=bool(np.nanmax(np.abs(d1 - d0)) <= 0.05))
        vs = sorted({v for i in sel for v in me.polygons[i].vertices})
        lift = co_base.copy(); lift[vs, 0] += 0.15; set_verts(me, lift)
        dl = seat_depth(bvh_of(o), bx); set_verts(me, co_base)
        C['s05_lifted_015'] = dict(max_dx=float(np.nanmax(np.abs(dl - d0))), fails=bool(np.nanmax(np.abs(dl - d0)) > 0.05))
        mats = [m.name if m else None for m in me.materials]; mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('material_index', mi)
        left = int(np.isin(mi[sel], [i for i, m in enumerate(mats) if m == 'Alloy']).sum())
        G['s05_alloy_faces_left'] = dict(n=left, base=len(sel), ok=left == 0, control_base_fails=len(sel) > 0)
        ok = G['s05_seat_depth']['ok'] and C['s05_lifted_015']['fails'] and left == 0 and len(sel) > 0
        lens = bpy.data.objects['tail_lamp_p1_lens']
        b0 = [border_map(lens, s) for s in (1, -1)]
        mi0 = np.empty(len(lens.data.polygons), np.int32); lens.data.polygons.foreach_get('material_index', mi0)
        lt0 = topo(lens.data); lens_me0 = lens.data.copy()
        s05_border(rep)
        b1 = [border_map(lens, s) for s in (1, -1)]; lt1 = topo(lens.data)
        G['s05_lens_topology'] = dict(base=lt0, cand=lt1, ok=lt0['open'] == lt1['open'] and lt0['nonmanifold'] == lt1['nonmanifold'])
        G['s05_outer_border'] = dict(base=b0, cand=b1, ok=all(b['row_step_max'] <= 0.03 for b in b1) and G['s05_lens_topology']['ok'])
        C['s05_border_base'] = dict(fails=any(b['row_step_max'] > 0.03 for b in b0))
        if not (G['s05_outer_border']['ok'] and C['s05_border_base']['fails']):
            lens.data = lens_me0; rep['s05_border']['reverted'] = True
        if ok: rep['shipped'].append('s05')

    if 's03' in items:
        before = lip_report(bvh0)
        ys, P, bvh = s03_target(o, rep)
        co, new, on = s03_apply(o, rep, ys, P, bvh)
        set_verts(me, new); bvh1 = bvh_of(o); after = lip_report(bvh1)
        rep['s03_lip_before'] = before; rep['s03_lip_after'] = after
        key = lambda L: [m for m in L if abs(m['y']) in (0, 8, 16)]
        G['s03_excursion'] = dict(max=max(m['excursion'] for m in key(after)), ok=all(m['excursion'] <= EXC_MAX for m in key(after)))
        C['s03_base_excursion'] = dict(max=max(m['excursion'] for m in key(before)), fails=any(m['excursion'] > EXC_MAX for m in key(before)))
        nose = max(abs(a_['nose_x'] - b_['nose_x']) for a_, b_ in zip(key(after), key(before)))
        crisp = [m['break_span'] for m in key(after)]
        G['s03_nose_pinned'] = dict(max_dx=nose, ok=nose <= 0.03)
        G['s03_crisp_break'] = dict(spans=crisp, base=[m['break_span'] for m in key(before)],
                                    ok=all(s is not None and s <= 0.25 for s in crisp))
        sym = max(abs(a_['excursion'] - b_['excursion']) + abs(a_['nose_x'] - b_['nose_x'])
                  for a_ in after for b_ in after if b_['y'] == -a_['y'] and a_['y'] > 0)
        G['s03_symmetric'] = dict(max=sym, ok=sym <= 0.01)
        # softened, swollen lip control: round the nose out by 0.15 over +-0.5 mm
        zn = np.interp(np.abs(new[on, 1]), ys, P[:, 3]); ctl = new.copy()
        allv = np.where((new[:, 0] > 68.5) & (np.abs(new[:, 1]) <= Y0) & (np.abs(new[:, 2] - np.interp(np.abs(new[:, 1]), ys, P[:, 3])) < 0.5))[0]
        dzv = new[allv, 2] - np.interp(np.abs(new[allv, 1]), ys, P[:, 3])
        ctl[allv, 0] += 0.15 * np.cos(np.pi / 2 * dzv / 0.5) ** 2
        set_verts(me, ctl); cl = lip_report(bvh_of(o)); set_verts(me, new)
        cn = max(abs(a_['nose_x'] - b_['nose_x']) for a_, b_ in zip(key(cl), key(before)))
        cs = [m['break_span'] for m in key(cl)]
        C['s03_swollen_lip'] = dict(nose_dx=cn, spans=cs, fails=cn > 0.03 or not all(s is not None and s <= 0.25 for s in cs))
        # topology, self-intersection, silhouette
        mv = set(on[np.abs(new[on, 0] - co[on, 0]) > 1e-6].tolist())
        n = len(me.polygons); pc = np.empty(n * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
        reg = np.where((pc[:, 0] > 68.0) & (np.abs(pc[:, 1]) < Y0 + RUNOUT + 1) & (pc[:, 2] > 27.5) & (pc[:, 2] < 31.6))[0]
        fa = [i for i in reg if any(v in mv for v in me.polygons[i].vertices)]
        ov0 = overlaps(me, co, fa, reg); ov1 = overlaps(me, new, fa, reg)
        G['s03_self_intersections'] = dict(base=ov0, cand=ov1, ok=ov1 <= ov0)
        zlo, zhi = float(P[:, 0].min()) - 0.05, float(P[:, 3].max()) + 0.05
        sw, where = sil_diff(sil0, silhouette(o), skip=(zlo, zhi))
        sl, _ = sil_diff(sil0, silhouette(o))
        G['s03_silhouette'] = dict(max_outside_lip=sw, at=where, max_at_lip=sl, lip_band_z=[zlo, zhi], ok=sw <= SIL_TOL)
        ok = all(G[k]['ok'] for k in G if k.startswith('s03')) and C['s03_base_excursion']['fails'] and C['s03_swollen_lip']['fails']
        if ok: rep['shipped'].append('s03')
        else: set_verts(me, co)

    if 's04' in items:
        cl = 's03' in rep['shipped']
        bv = bvh_of(o); r0 = [roll_metrics(bv, x, sd) for x in (67, 68) for sd in (-1, 1)]; ro0 = rear_outline(o); sil1 = silhouette(o)
        co, new, on = s04_apply(o, rep)
        set_verts(me, new); bv1 = bvh_of(o); r1 = [roll_metrics(bv1, x, sd) for x in (67, 68) for sd in (-1, 1)]
        rep['s04_roll_before'] = r0; rep['s04_roll_after'] = r1
        G['s04_turn'] = dict(after=[m['worst_turn_09'] for m in r1], ok=all(m['worst_turn_09'] <= 30 for m in r1))
        C['s04_base_turn'] = dict(before=[m['worst_turn_09'] for m in r0], fails=any(m['worst_turn_09'] > 30 for m in r0))
        G['s04_spread'] = dict(after=[m['roll_width'] for m in r1], before=[m['roll_width'] for m in r0],
                              ok=all(1.6 <= m['roll_width'] <= 2.2 for m in r1))
        ro1 = rear_outline(o); fz = (27.5, 32.0)
        o_out = max((abs(ro0[k] - ro1[k]) for k in ro0 if k in ro1 and not (fz[0] <= k * 0.05 <= fz[1])), default=0.0)
        ins = max((abs(ro0[k] - ro1[k]) for k in ro0 if k in ro1), default=0.0)
        sw, where = sil_diff(sil1, silhouette(o))
        G['s04_outline'] = dict(rear_outside_edit=o_out, rear_in_edit=ins, side_max=sw, side_at=where, ok=o_out <= SIL_TOL and ins <= SIL_TOL and sw <= SIL_TOL)
        mv = set(on[np.abs(new[on, 2] - co[on, 2]) > 1e-6].tolist())
        n = len(me.polygons); pc = np.empty(n * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
        reg = np.where((pc[:, 0] > S04_X[0] - 1) & (pc[:, 0] < S04_X[3] + 1) & (np.abs(pc[:, 1]) > 19.5) & (pc[:, 2] > 26.5) & (pc[:, 2] < 32.5))[0]
        fa = [i for i in reg if any(v in mv for v in me.polygons[i].vertices)]
        ov0 = overlaps(me, co, fa, reg); ov1 = overlaps(me, new, fa, reg)
        G['s04_self_intersections'] = dict(base=ov0, cand=ov1, ok=ov1 <= ov0)
        sym = max(abs(a_['worst_turn_09'] - b_['worst_turn_09']) for a_, b_ in zip(r1[0::2], r1[1::2]))
        G['s04_symmetric'] = dict(max_turn_diff=sym, ok=sym <= 0.5)
        ok = cl and all(G[k]['ok'] for k in G if k.startswith('s04')) and C['s04_base_turn']['fails']
        if ok: rep['shipped'].append('s04')
        else: set_verts(me, co); rep['s04']['reverted'] = True

    t1 = topo(me)
    G['topology'] = dict(base=t0, cand=t1, ok=t0['open'] == t1['open'] and t0['nonmanifold'] == t1['nonmanifold'])
    if 's05' in items and 's05' not in rep['shipped']:
        print('S05 FAILED; reverting not implemented for materials -> abort'); sys.exit(1)
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
    json.dump(rep, open(out.replace('.blend', '.json'), 'w'), indent=1, default=float)
    print(json.dumps({k: v.get('ok', v.get('fails')) for k, v in {**G, **C}.items()}), 'shipped', rep['shipped'])
    if not G['topology']['ok']: sys.exit(1)


main()
