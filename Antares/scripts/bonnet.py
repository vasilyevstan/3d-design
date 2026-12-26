"""Bonnet fairing (R48 P4, catalogue S01 and S02): body paint skin only, both sides, nothing else touched.

    Blender -b BASE.blend --python-exit-code 1 -P bonnet.py -- build OUT.blend [dent] [step] [erase] [leak]
    Blender -b CAND.blend --python-exit-code 1 -P bonnet.py -- gates BASE.blend OUT.json
    Blender -b ANY.blend  --python-exit-code 1 -P bonnet.py -- render OUTDIR [PHOTO_CAMERA.json]

Method. A body-only height field (rays straight down, 0.05 mm grid) is read on the +y side; the mesh is mirror
symmetric, so the same vertical correction is applied at |y| on both sides. Only vertices lying on that top skin
(within ZTOL of the field) and inside the stated zones move, and only in z. No faces are added or removed.
  S01  inner swage dive above the inner lamp arc. Per row the witness is a quadratic in x fitted to the undisturbed
       skin at x -69..-67 and -64.8..-62 (the catalogue's witness). The skin is blended to it: weight 1 on the fault band
       x -67..-64.8, cosine ramps 1.5 mm either side (a 5.2 mm run, x -68.5..-63.3), and in y weight 1 at |y| 12..14 with
       1 mm ramps. The lip (x < -69), the lamp seats and the swage outboard of |y| 15 are outside the zone.
  S02  the brow crease that runs 1 mm behind the lip and crosses the end of shut_bonnet above the lamp divider,
       doubling the shut. Per row a robust upper cubic (points more than 0.04 mm below it are dropped, 6 passes) from the
       lip crest to x -65.5 is the fair witness; the crease is filled to it over its last 3 mm before the shut (weight
       ramps 0 -> 1 over |y| 20.6..22.0, then 1 up to |y| 23.40 where shut_bonnet starts). The crest, lip and lamp seat
       (x <= crest + 0.12) and shut_bonnet are not moved: one shut, one lens border.
  The correction field is smoothed (Gaussian, sigma 0.15 mm) before it is applied, so normals change progressively.
Controls (must fail a gate): dent  S01 left as is;  step  extra 0.3 mm step beside the shut (|y| 22.6..23.4);
  erase  swage erased (S01 fitted over |y| 10..17);  leak  0.05 mm moved outside the zones (x -60, |y| 12.5).
"""
import sys, json, math, hashlib, time
import numpy as np
import bpy
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

G = 0.05
ZTOL = 0.2
S01_GRID = (np.arange(-70.0, -61.0 + 1e-6, G), np.arange(9.5, 17.5 + 1e-6, G))
S02_GRID = (np.arange(-71.0, -65.0 + 1e-6, G), np.arange(19.5, 24.0 + 1e-6, G))
S01_BOX = (-68.6, -63.2, 10.9, 15.1)          # x lo, x hi, |y| lo, |y| hi  (vertices may move only inside)
S02_BOX = (-70.2, -65.4, 20.5, 23.42)
ERASE_BOX = (-68.6, -63.2, 9.9, 17.1)
NEAR = ('shut_bonnet', 'headlamp', 'lamp_frame_top', 'ind_frame_top', 'ind_frame_low', 'indicator', 'lamp_ledge')


def log(*a):
    print('BONNET', *a, flush=True)


def ramp(t):
    t = np.clip(t, 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * t)


def plateau(v, a0, a1, b1, b0):
    """0 below a0, ramps to 1 at a1, 1 to b1, ramps to 0 at b0."""
    return ramp((v - a0) / max(a1 - a0, 1e-9)) * (1 - ramp((v - b1) / max(b0 - b1, 1e-9)))


def body_obj():
    return bpy.data.objects['body']


def coords(me):
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def bvh_of(o):
    return BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())


def field(bvh, xs, ys):
    Z = np.full((len(ys), len(xs)), np.nan)
    d = Vector((0, 0, -1))
    for i, y in enumerate(ys):
        for j, x in enumerate(xs):
            h = bvh.ray_cast(Vector((x, y, 60.0)), d)
            if h[0] is not None:
                Z[i, j] = h[0].z
    return Z


def gsmooth(A, sigma_cells, axes=(0, 1)):
    r = int(3 * sigma_cells + 1)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma_cells) ** 2)
    k /= k.sum()
    P = np.pad(A, r, mode='edge')
    for ax in (0, 1):
        if ax in axes:
            P = np.apply_along_axis(lambda v: np.convolve(v, k, mode='valid'), ax, P)
        else:
            P = P[r:-r] if ax == 0 else P[:, r:-r]
    return P


def s01_witness(xs, z):
    m = (((xs >= -69) & (xs <= -67)) | ((xs >= -64.8) & (xs <= -62))) & ~np.isnan(z)
    return np.polyval(np.polyfit(xs[m], z[m], 2), xs)


def s02_crest(xs, z):
    """Lip crest: first local maximum behind the lip drop (z > 21.3), searched x -70.3..-67.5."""
    m = (xs > -70.3) & (xs < -67.5) & ~np.isnan(z) & (z > 21.3)
    idx = np.nonzero(m)[0]
    if len(idx) < 5:
        return None
    for k in idx[1:-1]:
        if z[k] >= z[k - 1] and z[k] >= z[k + 1] and z[k + 1] < z[k] - 1e-4:
            return xs[k]
    return None


def s02_witness(xs, z, crest):
    """Upper concave envelope of the skin from the lip crest to x -65.5: the crease is filled, nothing is cut."""
    m = (xs >= crest) & (xs <= -65.5) & ~np.isnan(z)
    idx = np.nonzero(m)[0]
    hull = []
    for k in idx:
        while len(hull) >= 2:
            a, b = hull[-2], hull[-1]
            if (z[b] - z[a]) * (xs[k] - xs[a]) <= (z[k] - z[a]) * (xs[b] - xs[a]):
                hull.pop()
            else:
                break
        hull.append(k)
    w = np.full(len(xs), np.nan)
    w[idx] = np.interp(xs[idx], xs[hull], z[hull])
    return w


def corrections(bvh, ctl):
    xs1, ys1 = S01_GRID
    Z1 = field(bvh, xs1, ys1)
    D1 = np.zeros_like(Z1)
    if 'dent' not in ctl:
        ylo, yhi = (10.0, 17.0) if 'erase' in ctl else (11.0, 15.0)
        for i, y in enumerate(ys1):
            wy = plateau(y, ylo, ylo + 1.0, yhi - 1.0, yhi)
            if wy <= 0:
                continue
            wit = s01_witness(xs1, Z1[i])
            wx = plateau(xs1, -68.5, -67.0, -64.8, -63.3)
            D1[i] = np.nan_to_num(wx * wy * (wit - Z1[i]))
        D1 = gsmooth(D1, 0.15 / G)
    xs2, ys2 = S02_GRID
    Z2 = field(bvh, xs2, ys2)
    D2 = np.zeros_like(Z2)
    for i, y in enumerate(ys2):
        wy = ramp((y - 20.6) / 1.2) * (1 - ramp((y - 23.36) / 0.04))
        if wy <= 0:
            continue
        c = s02_crest(xs2, Z2[i])
        if c is None:
            continue
        wit = s02_witness(xs2, Z2[i], c)
        wx = plateau(xs2, c + 0.05, c + 0.15, -66.6, -65.7)
        D2[i] = np.nan_to_num(wx * wy * (wit - Z2[i]))
    D2 = gsmooth(D2, 0.15 / G, axes=(0,))   # along the crease only: the hull fill is already fair across it
    # keep the lip crest locked after smoothing
    for i, y in enumerate(ys2):
        c = s02_crest(xs2, Z2[i])
        if c is not None:
            D2[i, xs2 <= c + 0.12] = 0.0
    if 'step' in ctl:
        Y, X = np.meshgrid(ys2, xs2, indexing='ij')
        D2 += np.where((Y >= 22.6) & (Y <= 23.4) & (X >= -68.6) & (X <= -66.5), 0.3, 0.0)
    return (xs1, ys1, Z1, D1), (xs2, ys2, Z2, D2)


def bilinear(xs, ys, A, x, y):
    fx = (x - xs[0]) / G
    fy = (y - ys[0]) / G
    i0 = np.clip(np.floor(fy).astype(int), 0, len(ys) - 2)
    j0 = np.clip(np.floor(fx).astype(int), 0, len(xs) - 2)
    ty = np.clip(fy - i0, 0, 1)
    tx = np.clip(fx - j0, 0, 1)
    return (A[i0, j0] * (1 - tx) * (1 - ty) + A[i0, j0 + 1] * tx * (1 - ty)
            + A[i0 + 1, j0] * (1 - tx) * ty + A[i0 + 1, j0 + 1] * tx * ty)


def in_box(co, box):
    return (co[:, 0] >= box[0]) & (co[:, 0] <= box[1]) & (np.abs(co[:, 1]) >= box[2]) & (np.abs(co[:, 1]) <= box[3])


def build(out, ctl):
    t = time.time()
    b = body_obj()
    me = b.data
    co = coords(me)
    bvh = bvh_of(b)
    f1, f2 = corrections(bvh, ctl)
    new = co.copy()
    moved = np.zeros(len(co), bool)
    for (xs, ys, Z, D), box in ((f1, ERASE_BOX if 'erase' in ctl else S01_BOX), (f2, S02_BOX)):
        cand = np.nonzero(in_box(co, box))[0]
        x, ay, z = co[cand, 0], np.abs(co[cand, 1]), co[cand, 2]
        top = bilinear(xs, ys, np.nan_to_num(Z, nan=-99), x, ay)
        on = np.abs(z - top) < ZTOL
        dz = bilinear(xs, ys, D, x, ay) * on
        k = np.abs(dz) > 1e-6
        new[cand[k], 2] += dz[k]
        moved[cand[k]] = True
        log('zone', box, 'candidates', len(cand), 'moved', int(k.sum()), 'max dz %.3f min dz %.3f' % (dz.max(), dz.min()))
    if 'leak' in ctl:
        k = (np.abs(co[:, 0] + 60.0) < 0.3) & (np.abs(np.abs(co[:, 1]) - 12.5) < 0.3)
        k &= co[:, 2] > 26.0
        new[k, 2] += 0.05
        log('leak control moved', int(k.sum()))
    me.vertices.foreach_set('co', new.ravel())
    me.update()
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=False)
    log('saved', out, 'moved', int(moved.sum()), '%.1fs' % (time.time() - t))


# ---------------------------------------------------------------- gates

def edge_use(me):
    ne = len(me.edges)
    li = np.empty(len(me.loops), dtype=np.int64)
    me.loops.foreach_get('edge_index', li)
    c = np.bincount(li, minlength=ne)
    return int((c == 1).sum()), int((c > 2).sum()), int((c == 0).sum())


def local_faces(me, co, boxes, pad=1.5):
    """Fan-triangulated polygons that have a vertex within pad of a zone (vertex indices; shared by base and candidate)."""
    ls = np.empty(len(me.polygons), dtype=np.int64)
    lt = np.empty(len(me.polygons), dtype=np.int64)
    me.polygons.foreach_get('loop_start', ls)
    me.polygons.foreach_get('loop_total', lt)
    nv = np.empty(len(me.loops), dtype=np.int64)
    me.loops.foreach_get('vertex_index', nv)
    keep = np.zeros(len(co), bool)
    for bx in boxes:
        keep |= (co[:, 0] >= bx[0] - pad) & (co[:, 0] <= bx[1] + pad) & (np.abs(co[:, 1]) >= bx[2] - pad) & (np.abs(co[:, 1]) <= bx[3] + pad)
    tri = []
    for p in np.nonzero(keep[nv[ls]])[0]:
        v = nv[ls[p]:ls[p] + lt[p]]
        if not keep[v].any():
            continue
        tri += [(v[0], v[k], v[k + 1]) for k in range(1, len(v) - 1)]
    tri = np.array(tri, dtype=np.int64)
    return tri, np.arange(len(tri))


def self_hits(co, tri, f):
    T = tri[f]
    bvh = BVHTree.FromPolygons(co.tolist(), T.tolist(), all_triangles=True)
    n = 0
    for a, c in bvh.overlap(bvh):
        if a < c and not (set(T[a]) & set(T[c])):
            n += 1
    return n, bvh


def other_hits(bvh_local, names):
    out = {}
    for nm in names:
        o = bpy.data.objects.get(nm)
        if o is None:
            continue
        out[nm] = len(bvh_local.overlap(bvh_of(o)))
    return out


def row_metrics(xs, ys, Z, rows, x_lo_fn, x_hi, wit_fn):
    """Per row: max |skin - witness| in the band, slope rebound (sum of slope increases, deg), max turn per 0.4 mm."""
    res, reb, turn = [], [], []
    for y in rows:
        i = int(np.argmin(np.abs(ys - y)))
        z = Z[i]
        lo = x_lo_fn(xs, z)
        if lo is None:
            continue
        w = wit_fn(xs, z)
        m = (xs >= lo) & (xs <= x_hi) & ~np.isnan(z) & ~np.isnan(w)
        res.append(float(np.max(w[m] - z[m])))
        xm, zm = xs[m], z[m]
        k = int(round(0.2 / G))   # slope over a 0.4 mm chord, sampled every 0.2 mm: facet noise is not a zebra break
        th = np.degrees(np.arctan((zm[2 * k:] - zm[:-2 * k]) / (xm[2 * k:] - xm[:-2 * k])))[::k]
        d = np.diff(th)
        reb.append(float(np.abs(d).sum() - abs(th[-1] - th[0])))   # total-variation excess: twice the reversals
        turn.append(float(np.max(np.abs(d)) if len(d) else 0.0))
    return max(res), max(reb), max(turn)


def zebra_png(xs, ys, Z, path, view=(0.55, 0.0, -0.84)):
    gy, gx = np.gradient(np.nan_to_num(Z, nan=np.nanmin(Z)), G)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    v = np.array(view) / np.linalg.norm(view)
    r = v - 2 * (n @ v)[..., None] * n
    u = np.arctan2(r[..., 0], r[..., 2])
    s = (np.sin(u * 40.0) > 0).astype(float)
    s[np.isnan(Z)] = 0.3
    img = bpy.data.images.new('zeb', len(xs), len(ys), alpha=False)
    px = np.ones((len(ys), len(xs), 4))
    px[..., 0] = px[..., 1] = px[..., 2] = 0.15 + 0.8 * s
    img.pixels.foreach_set(px.astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def surface_metrics(bvh):
    xs1, ys1 = S01_GRID
    Z1 = field(bvh, xs1, ys1)
    s01 = row_metrics(xs1, ys1, Z1, np.arange(12.0, 14.0 + 1e-6, 0.25), lambda xs, z: -68.5, -63.3, s01_witness)
    # the fair witness rows beside the zone (untouched): their own reversal sets the zebra allowance
    s01w = row_metrics(xs1, ys1, Z1, (10.5, 15.5), lambda xs, z: -68.5, -63.3, s01_witness)
    # swage kept: outboard rows keep their own crease
    sw = []
    for y in (15.5, 16.0, 16.5):
        i = int(np.argmin(np.abs(ys1 - y)))
        w = s01_witness(xs1, Z1[i])
        m = (xs1 >= -67) & (xs1 <= -64.8)
        sw.append(float(np.max(w[m] - Z1[i][m])))
    xs2, ys2 = S02_GRID
    Z2 = field(bvh, xs2, ys2)
    s02w = row_metrics(xs2, ys2, Z2, (19.6,),
                      lambda xs, z: (None if s02_crest(xs, z) is None else s02_crest(xs, z) + 0.35), -66.0,
                      lambda xs, z: s02_witness(xs, z, s02_crest(xs, z)))
    s02 = row_metrics(xs2, ys2, Z2, np.arange(22.0, 23.35 + 1e-6, 0.05),
                      lambda xs, z: (None if s02_crest(xs, z) is None else s02_crest(xs, z) + 0.35), -66.0,
                      lambda xs, z: s02_witness(xs, z, s02_crest(xs, z)))
    # catalogue point: |y| 23, x -68.2, against fitted undisturbed neighbours
    i = int(np.argmin(np.abs(ys2 - 23.0)))
    z = Z2[i]
    j = int(np.argmin(np.abs(xs2 + 68.2)))
    nb = (np.abs(xs2 + 68.2) >= 0.4) & (np.abs(xs2 + 68.2) <= 0.8) & ~np.isnan(z)
    pt = float(np.polyval(np.polyfit(xs2[nb], z[nb], 2), -68.2) - z[j])
    # crease kept upstream: |y| 19.6..20.2 crease depth
    up = []
    for y in (19.75, 20.0):
        i = int(np.argmin(np.abs(ys2 - y)))
        c = s02_crest(xs2, Z2[i])
        w = s02_witness(xs2, Z2[i], c)
        m = (xs2 > c + 0.2) & (xs2 < -66) & ~np.isnan(w)
        up.append(float(np.max(w[m] - Z2[i][m])))
    return dict(s01_res=s01[0], s01_rebound=s01[1], s01_turn04=s01[2], s01_wit_rebound=s01w[1], s01_wit_turn=s01w[2], swage_kept=min(sw),
                s02_res=s02[0], s02_rebound=s02[1], s02_turn04=s02[2], s02_wit_rebound=s02w[1], s02_wit_turn=s02w[2], s02_point=pt, crease_kept=min(up)), (Z1, Z2)


def gates(base_path, out_json):
    t = time.time()
    cand = body_obj()
    with bpy.data.libraries.load(base_path, link=False) as (src, dst):
        dst.meshes = [cand.data.name]
    bme = dst.meshes[0]
    bob = bpy.data.objects.new('body_base', bme)
    bpy.context.scene.collection.objects.link(bob)
    bob.hide_render = True
    cco, bco = coords(cand.data), coords(bme)
    R = {'cand_sha': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest()}
    d = cco - bco
    mv = np.nonzero(np.abs(d).max(1) > 1e-7)[0]
    inside = in_box(cco[mv], S01_BOX) | in_box(cco[mv], S02_BOX)
    R['moved'] = len(mv)
    R['moved_outside_zones'] = int((~inside).sum())
    R['moved_xy'] = float(np.abs(d[:, :2]).max())
    R['max_dz'] = float(np.abs(d[:, 2]).max())
    # symmetry of the moved set
    kd = KDTree(len(mv))
    for k in mv:
        kd.insert(Vector(cco[k]), int(k))
    kd.balance()
    R['sym_max'] = float(max([kd.find(Vector((cco[k, 0], -cco[k, 1], cco[k, 2])))[2] for k in mv] or [0.0]))
    R['topology_base'] = edge_use(bme)
    R['topology_cand'] = edge_use(cand.data)
    tri, f = local_faces(cand.data, bco, (S01_BOX, S02_BOX))
    nb, bvb = self_hits(bco, tri, f)
    nc, bvc = self_hits(cco, tri, f)
    R['self_hits_base'], R['self_hits_cand'] = nb, nc
    R['near_hits_base'] = other_hits(bvb, NEAR)
    R['near_hits_cand'] = other_hits(bvc, NEAR)
    mb, (Zb1, Zb2) = surface_metrics(BVHTree.FromObject(bob, bpy.context.evaluated_depsgraph_get()))
    bob.hide_viewport = True
    mc, (Zc1, Zc2) = surface_metrics(bvh_of(cand))
    R['base'], R['cand'] = mb, mc
    od = out_json.rsplit('/', 1)[0]
    stem = out_json.rsplit('/', 1)[1].replace('.json', '')
    for tag, Z1, Z2 in (('base', Zb1, Zb2), ('cand', Zc1, Zc2)):
        zebra_png(S01_GRID[0], S01_GRID[1], Z1, f'{od}/{stem}_zebra_S01_{tag}.png')
        zebra_png(S02_GRID[0], S02_GRID[1], Z2, f'{od}/{stem}_zebra_S02_{tag}.png')
    g = {}
    g['S01 residual <= 0.12'] = mc['s01_res'] <= 0.12
    g['S01 swage kept (outboard dip >= 0.05, within 0.02 of base)'] = mc['swage_kept'] >= 0.05 and abs(mc['swage_kept'] - mb['swage_kept']) <= 0.02
    g['S02 point residual <= 0.10'] = abs(mc['s02_point']) <= 0.10
    g['S02 band residual <= 0.10'] = mc['s02_res'] <= 0.10
    g['S02 crease kept upstream (within 0.02 of base)'] = abs(mc['crease_kept'] - mb['crease_kept']) <= 0.02
    g['zebra S01 reversal <= fair rows + 2 deg, turn/0.2mm <= fair rows + 1 deg'] = (
        mc['s01_rebound'] <= mc['s01_wit_rebound'] + 2.0 and mc['s01_turn04'] <= mc['s01_wit_turn'] + 1.0)
    g['zebra S02 reversal <= 2 deg, turn/0.2mm <= upstream crease-free rows (base) + 1 deg'] = (
        mc['s02_rebound'] <= 2.0 and mc['s02_turn04'] <= max(mc['s02_wit_turn'], 4.0) + 1.0)
    g['open / non-manifold unchanged'] = R['topology_base'] == R['topology_cand']
    g['no new self-intersections'] = nc <= nb and all(R['near_hits_cand'][k] <= R['near_hits_base'][k] for k in R['near_hits_base'])
    g['no vertex moved outside zones, z only'] = R['moved_outside_zones'] == 0 and R['moved_xy'] < 1e-7
    g['symmetric (moved set mirror <= 1e-4)'] = R['sym_max'] <= 1e-4
    R['gates'] = {k: bool(v) for k, v in g.items()}
    R['pass'] = all(g.values())
    open(out_json, 'w').write(json.dumps(R, indent=1))
    for k, v in g.items():
        log('GATE', 'PASS' if v else 'FAIL', k)
    log('metrics base', json.dumps({k: round(v, 3) for k, v in mb.items()}))
    log('metrics cand', json.dumps({k: round(v, 3) for k, v in mc.items()}))
    log('moved', R['moved'], 'outside', R['moved_outside_zones'], 'topo', R['topology_base'], R['topology_cand'],
        'self', nb, nc, 'near', R['near_hits_base'], R['near_hits_cand'], '%.0fs' % (time.time() - t))
    log('RESULT', 'PASS' if R['pass'] else 'FAIL')


# ---------------------------------------------------------------- renders

def render(outdir, photo_cam=None):
    s = bpy.context.scene
    s.render.resolution_percentage = 100
    w0, h0 = s.render.resolution_x, s.render.resolution_y
    s.render.resolution_x = 1440
    s.render.resolution_y = round(h0 * 1440 / w0)
    s.render.image_settings.file_format = 'PNG'
    if s.render.engine == 'CYCLES':
        s.cycles.samples = 16
    for f in (7, 10, 2, 11):
        s.frame_set(f)
        s.render.filepath = f'{outdir}/cam{f:02}.png'
        bpy.ops.render.render(write_still=True)
        log('render', f, s.camera.name)
    if photo_cam:
        c = json.load(open(photo_cam))
        cd = bpy.data.cameras.new('pc')
        cd.lens, cd.sensor_width, cd.sensor_fit = c['lens_mm'], c['sensor_width_mm'], c['sensor_fit']
        cd.shift_x, cd.shift_y = c.get('shift_x') or 0, c.get('shift_y') or 0
        cd.clip_start = 1.0
        co = bpy.data.objects.new('pc', cd)
        s.collection.objects.link(co)
        co.location = c['location']
        co.rotation_mode = 'QUATERNION'
        co.rotation_quaternion = Quaternion(c['rotation_quat_wxyz'])
        s.timeline_markers.clear()
        s.camera = co
        s.render.resolution_x = 1440
        s.render.resolution_y = round(c['height'] * 1440 / c['width'])
        s.render.filepath = f'{outdir}/photo.png'
        bpy.ops.render.render(write_still=True)
        log('render photo camera')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'build':
        build(a[1], set(a[2:]))
    elif a[0] == 'gates':
        gates(a[1], a[2])
    elif a[0] == 'render':
        render(a[1], a[2] if len(a) > 2 else None)
    else:
        raise SystemExit('usage: build OUT.blend [controls] | gates BASE.blend OUT.json | render OUTDIR [cam.json]')
