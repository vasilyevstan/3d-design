"""Front bumper (R65 catalogue C65-08 and C65-10, plus the gloss ripples): the number plate no longer pokes out past
the bumper corner, the plate's dark bezel is a thin edge, and the bumper's lip, plate slot and lower corner are faired.

C65-08: `plate_front_p1_lens` is narrowed to the photo's width (y scaled about its centre) and moved `shift_x_mm` back (+x)
so its face sits just behind the bumper face in a shallow recess cut into `body` and `bumper_front_skin` (see recess); its end no longer
stands out past the bumper corner as a black boss and pale sliver in the side view, and the bumper strip runs round
the corner unbroken.
C65-10: the plate's front-face vertices are moved towards its outer edge so the dark frame is `bezel_mm` wide (the
white field grows into it; face materials unchanged, so the border stays a clean loop). No characters.
Ripples (on `body`, paint faces only, every other material's vertices pinned):
  lip    - the body surface under `bumper_front_skin` is moved just behind the skin so the two no longer z-fight
           (smoothed offset field along the vertex normal, see lipfix);
  slot   - Taubin fairing of the slot below the plate (box `slot`), feature vertices and one ring round them pinned;
  corner - the crumpled lower corner above the spoiler (box `corner`): sharp flags between faces of one material and
           under `sharp_max_deg` are cleared and the patch is Taubin-faired with material boundaries pinned.
Numbers and the base check are in agents/ref/frontbumper.json. Bumpers keep their body-colour materials.

    Blender -b STEP221.blend --python-exit-code 1 -P frontbumper.py -- lower-join OUT.blend
    Blender -b BASE.blend --python-exit-code 1 -P frontbumper.py -- build OUT.blend [cand|ctl_sliver|ctl_bezel|ctl_ripple|ctl_outline|ctl_floor|ctl_rim|ctl_rear]
    Blender -b X.blend    --python-exit-code 1 -P frontbumper.py -- render OUTDIR TAG
    Blender -b X.blend    --python-exit-code 1 -P frontbumper.py -- manifest OUT.json
    Blender -b X.blend    --python-exit-code 1 -P frontbumper.py -- hash
    python3 frontbumper.py gates BASEDIR BASETAG CANDDIR CANDTAG BASE_MANIFEST CAND_MANIFEST

build refuses a base whose plate or front bumper skin do not hash to Step 162's, or whose body differs from Step 162's
in front of x = base_region.body (positions, topology, face materials, sharp flags of the faces there; UV maps such as
Step 164's `paintgloss` are ignored), so Steps 165-167 (which edit only the boot and tail) are accepted.
render writes, per view: TAG_<view>.png (the saved Workbench look; look views), TAG_<view>_ms.png (car-paint matcap,
grey), TAG_<view>_obj.png (flat object-id pass, colours in TAG_objkey.json).
Controls (each must fail a gate): ctl_sliver (plate not narrowed or moved), ctl_bezel (bezel 0.75 mm), ctl_ripple (no fairing),
ctl_outline (corner faired 800 iterations, which pulls the corner in); B1.1: ctl_floor (rim not sharp and the skin cut only
on its forward faces, as R60: the skin's bottom face is drawn across the plate), ctl_rim (roll_r 0: the hard rectangular
recess edge), ctl_rear (one body vertex at the tail nudged 0.01 mm).
B1.1 gates: plate_occluded and floor_spike (photo-front, silver-front-left look renders), the lip drop by ray cast
(manifest `lip`), front ripple sum <= ripple_sum_max, body vertices behind rear_x unchanged (manifest `rear`).
B1.1 fairness (gates.fair): render also writes TAG_<view>_x3.png (the look at 300 % in the `fair` boxes); the paint /
recess edge is traced on each side (top, bot, left, right; corners included) and the RMS of its 2nd difference must be
<= rms_ratio x Step 167's on every side, with no point more than dev_max_px from a smooth fit.
G-SIDE (gates.side): render also writes TAG_side_g.png, the look in the photo-side camera with the owner's viewport clip
(1-2000), full frame at 100 %; the gate crops `crop`, scales it 3x (Lanczos) and high-passes the luma (L - Gaussian sigma
2 px). Over the bumper/body paint (body and front skin in both object passes, eroded `erode` px, so the chrome strip,
the lamp and every silhouette are left out) the RMS (waviness) must be <= Step 167's and the max |high-pass| <= 167's +
max_add. The lip's body-behind-skin move (fair.lip) tapers to zero over `y_feather` mm at the box's |y| limit, so the
side end keeps Step 167's surface.
"""
import hashlib, json, os, sys
from pathlib import Path
import numpy as np
try:
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:                     # gates run in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REF = ROOT / 'agents' / 'ref'
CFG = json.loads((REF / 'frontbumper.json').read_text())
BODY, PLATE, SKIN = 'body', 'plate_front_p1_lens', 'bumper_front_skin'
PAINT = ('Matte', 'Shadow')


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def geo_hash(o):
    me = o.data; h = hashlib.sha256()
    h.update(arr(me, 'vertices', 'co', len(me.vertices), np.float32, 3).tobytes())
    h.update(arr(me, 'loops', 'vertex_index', len(me.loops), np.int64).tobytes())
    h.update(arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64).tobytes())
    h.update(arr(me, 'polygons', 'material_index', len(me.polygons), np.int64).tobytes())
    sh = np.zeros(len(me.edges), bool)
    if 'sharp_edge' in me.attributes:
        me.attributes['sharp_edge'].data.foreach_get('value', sh)
    h.update(sh.tobytes()); h.update(np.array(o.matrix_world, np.float64).tobytes())
    return h.hexdigest()


def region_hash(o, x_max):
    """Hash of the part of a mesh in front of x < x_max: vertex positions (rounded to 1e-4 mm, sorted), the faces wholly
    inside (as rank tuples, with their material names) and the sharp edges inside. Independent of vertex order, so
    later steps that edit other parts of the same object (boot end, shut lines, UV maps) do not change it."""
    me = o.data; nv = len(me.vertices); co = arr(me, 'vertices', 'co', nv, k=3)
    idx = np.nonzero(co[:, 0] < x_max)[0]; q = np.round(co[idx] * 1e4).astype(np.int64)
    order = np.lexsort(q.T[::-1]); rank = np.full(nv, -1, np.int64); rank[idx[order]] = np.arange(len(idx))
    h = hashlib.sha256(); h.update(q[order].tobytes())
    nf = len(me.polygons); ls = arr(me, 'polygons', 'loop_start', nf, np.int64); lt = arr(me, 'polygons', 'loop_total', nf, np.int64)
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64); mi = arr(me, 'polygons', 'material_index', nf, np.int64)
    mats = [m.name if m else '' for m in me.materials]; lr = rank[lv]
    fin = np.minimum.reduceat(lr, ls) >= 0
    F = []
    for i in np.nonzero(fin)[0]:
        r = lr[ls[i]:ls[i] + lt[i]].tolist(); k = r.index(min(r)); F.append(tuple(r[k:] + r[:k]) + (-1, mats[mi[i]]))
    F.sort(); h.update(repr(F).encode())
    ev = arr(me, 'edges', 'vertices', len(me.edges), np.int64, 2); sh = np.zeros(len(me.edges), bool)
    if 'sharp_edge' in me.attributes:
        me.attributes['sharp_edge'].data.foreach_get('value', sh)
    er = rank[ev]; E = np.sort(er[sh & (er >= 0).all(1)], 1); E = E[np.lexsort(E.T[::-1])]
    h.update(E.tobytes()); h.update(np.array(o.matrix_world, np.float64).tobytes())
    return h.hexdigest()


def base_hashes():
    out = {}
    for n in CFG['base']:
        x = CFG['base_region'].get(n)
        out[n] = region_hash(bpy.data.objects[n], x) if x is not None else geo_hash(bpy.data.objects[n])
    return out


# ---------------------------------------------------------------- fairing
def smooth_field(f, mask, ev, it):
    m = mask[ev[:, 0]] & mask[ev[:, 1]]; i, j = ev[m, 0], ev[m, 1]; n = len(mask)
    cnt = np.bincount(i, minlength=n) + np.bincount(j, minlength=n); f = f.copy()
    for _ in range(it):
        s = np.bincount(i, f[j], n) + np.bincount(j, f[i], n); avg = np.where(cnt > 0, s / np.maximum(cnt, 1), f)
        f = np.where(mask, 0.5 * f + 0.5 * avg, f)
    return f


def lipfix(body, skin, p):
    """Move body vertices that sit within a hair of the skin to `gap` behind it, through a smoothed offset field."""
    me = body.data; nv = len(me.vertices)
    co = arr(me, 'vertices', 'co', nv, k=3); no = arr(me, 'vertices', 'normal', nv, k=3)
    ev = arr(me, 'edges', 'vertices', len(me.edges), np.int64, 2)
    sel = np.ones(nv, bool)
    for ax, (lo, hi) in enumerate(p['box']):
        sel &= (co[:, ax] > lo) & (co[:, ax] < hi)
    T = BVHTree.FromObject(skin, bpy.context.evaluated_depsgraph_get())
    d = np.zeros(nv); hit = np.zeros(nv, bool)
    for v in np.nonzero(sel)[0]:
        q = Vector(co[v]); n = Vector(no[v]); h = T.ray_cast(q + n * 1.0, -n, 2.0)
        if h[0] is None or h[1].dot(n) < 0.5:
            continue
        hit[v] = True; d[v] = (q - h[0]).dot(n)
    ds = smooth_field(d, hit, ev, p['it']); b0, b1 = p['band']; gap, k = p['gap'], p['k']
    a = np.clip((np.abs(d) - b0) / (b1 - b0), 0, 1); wb = 1 - a * a * (3 - 2 * a)
    du = wb * ds + (1 - wb) * d
    dn = 0.5 * (du - gap + np.sqrt((du + gap) ** 2 + k * k))           # smooth max(du, -gap)
    W = smooth_field(hit.astype(float), sel, ev, p['it'] // 2); W = np.clip((W - 0.5) * 2, 0, 1); W = W * W * (3 - 2 * W) * hit
    delta = (dn - d) * W
    if p.get('y_feather'):                      # taper to zero at the box's |y| limit so the side end keeps its Step 167 surface
        delta *= _ss((p['box'][1][1] - np.abs(co[:, 1])) / p['y_feather'])
    me.vertices.foreach_set('co', (co + no * delta[:, None]).ravel()); me.update()
    return dict(hit=int(hit.sum()), max=round(float(np.abs(delta).max()), 4))


def _ss(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def lower_return(points, cfg):
    """Carry the painted corner down to the lip without filling the lamp recess."""
    from scipy.interpolate import PchipInterpolator

    x, y, z = points.T
    ids = np.flatnonzero((x > -73) & (x < -66) & (np.abs(y) > 17) & (z > 8.05) & (z < 10.2))
    ids = np.setdiff1d(ids, cfg['body_contact_vertices'])
    xy = points[ids, :2] + [45, 0]
    radius = np.hypot(*xy.T)
    a = np.degrees(np.arctan2(np.abs(xy[:, 1]), -xy[:, 0]))
    z = z[ids]

    def ramp(v, start, end):
        return _ss((v - start) / (end - start))

    def profile(key):
        angles = cfg['angle_deg']
        return PchipInterpolator(angles, cfg[key])(np.clip(a, angles[0], angles[-1]))

    foot = profile('foot_z_mm')
    side = ramp(a, 39.8, 42)
    rise = np.clip((z - foot) / (.25 + .18 * side), 0, 1)
    top = 8.833 + 1.35 * ramp(a, 40.97, 42.3)
    weight = rise * (2 - rise) * ramp(z, top, foot + .29 + .2 * side)
    fill = .69 * ramp(radius, 32.65, 33.25) * profile('hollow_mm') * weight
    cage = (points[ids, :2] + fill[:, None] * xy / radius[:, None]).astype('f').astype(float)

    # Ease the two outward folds into the new metal, leaving the inner wall alone.
    edge = 33.78 - (a - 43.5) * .128
    roll = -.096 * ramp(a, 42.45, 43.5) * ramp(a, 43.99, 43.55) * ramp(radius - edge, -.04, .095) * ramp(z, 8.33, 8.184)
    roll += .035 * ramp(a, 42.1, 43.1) * ramp(a, 44.1, 43.4) * ramp(z, 8.19, 8.31) * ramp(z, 8.78, 8.36)
    roll += .046 * ramp(a, 46.1, 46.8) * ramp(a, 47.63, 46.8) * ramp(z, 8.17, 8.30) * ramp(z, 8.61, 8.32)
    outer = ramp(radius, 33.18, 33.59) * ramp(a, 45.65, 44.9) + ramp(radius, 32.77, 32.95) * ramp(a, 45.65, 46.18)
    depth = (np.hypot(cage[:, 0] + 45, cage[:, 1]) - radius + .84 * roll) * np.maximum(outer, ramp(a, 39.8, 38.5))
    result = points.copy()
    result[ids, :2] += depth[:, None] * xy / radius[:, None]
    return result.astype('f')


def cmd_lower_join(out):
    dest = Path(out).resolve()
    cfg = CFG['lower_join']
    if dest.suffix != '.blend' or dest.exists() or hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() != cfg['source']:
        raise ValueError('Use Step 221 and a new output file')
    sys.path.insert(0, str(HERE))
    from backlight import studio_mask, update_paint
    from bumpers import chin_return

    mask = studio_mask()
    for name, shape, count in ((BODY, lower_return, 568), ('spoiler_front', chin_return, 430)):
        obj = bpy.data.objects[name]
        m = obj.data
        p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
        q = shape(p, cfg)
        moved = np.any(p != q, axis=1)
        lv = arr(m, 'loops', 'vertex_index', len(m.loops), np.int32)
        start = arr(m, 'polygons', 'loop_start', len(m.polygons), np.int32)
        size = arr(m, 'polygons', 'loop_total', len(m.polygons), np.int32)
        faces = np.logical_or.reduceat(moved[lv], start)
        if moved.sum() != count or not np.isfinite(q).all() or not obj.matrix_world.is_identity:
            raise ValueError(f'Unexpected lower join on {name}')
        if name == BODY:
            mats = arr(m, 'polygons', 'material_index', len(m.polygons), np.int32)
            if any(m.materials[i].name not in PAINT for i in np.unique(mats[faces])):
                raise ValueError('Lower return reached the lamp surround')
        tri = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
        local = tri[moved[tri].any(1)]

        def normals(v):
            a, b, c = v[local].transpose(1, 0, 2)
            return np.cross(b - a, c - a)

        if not np.all(np.einsum('ij,ij->i', normals(p), normals(q.astype(float))) > 0):
            raise ValueError(f'Folded face on {name}')
        # Retain the split normal codes at the lamp edge. Only the incident paint fan changes.
        fan = np.isin(lv, lv[np.repeat(faces, size)])
        m.vertices.foreach_set('co', q.ravel())
        m.update()
        update_paint(obj, mask, np.repeat(np.logical_or.reduceat(fan, start), size))
        bpy.context.view_layer.update()
        if not np.array_equal(tri, arr(m, 'loop_triangles', 'vertices', len(tri), np.int32, 3)):
            raise ValueError(f'Triangulation changed on {name}')
        print('Lower join', name, count, 'peak mm', np.linalg.norm(q - p, axis=1).max(), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)


def region_w(co, box, f):
    (x0, x1), (y0, y1), (z0, z1) = box; ay = np.abs(co[:, 1])
    return (_ss((co[:, 0] - x0) / f) * _ss((x1 - co[:, 0]) / f) * (_ss((ay - y0) / f) if y0 > 0 else 1.0)
            * _ss((y1 - ay) / f) * _ss((co[:, 2] - z0) / f) * _ss((z1 - co[:, 2]) / f))


def edge_faces(me):
    nf, nl, ne = len(me.polygons), len(me.loops), len(me.edges)
    le = arr(me, 'loops', 'edge_index', nl, np.int64); lt = arr(me, 'polygons', 'loop_total', nf, np.int64)
    lf = np.repeat(np.arange(nf), lt); o = np.argsort(le, kind='stable'); les, lfs = le[o], lf[o]
    first = np.searchsorted(les, np.arange(ne)); cnt = np.bincount(le, minlength=ne)
    return lfs[np.minimum(first, nl - 1)], lfs[np.minimum(first + 1, nl - 1)], cnt, lf


def clear_sharp(me, box, maxdeg):
    co = arr(me, 'vertices', 'co', len(me.vertices), k=3); ev = arr(me, 'edges', 'vertices', len(me.edges), np.int64, 2)
    sh = np.zeros(len(me.edges), bool); me.attributes['sharp_edge'].data.foreach_get('value', sh)
    fn = arr(me, 'polygons', 'normal', len(me.polygons), k=3); mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
    fa, fb, cnt, _ = edge_faces(me)
    ang = np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', fn[fa], fn[fb]), -1, 1)))
    inb = region_w((co[ev[:, 0]] + co[ev[:, 1]]) / 2, box, 1e-6) > 0.5
    k = sh & inb & (cnt == 2) & (mi[fa] == mi[fb]) & (ang < maxdeg)
    sh[k] = False; me.attributes['sharp_edge'].data.foreach_set('value', sh); me.update()
    return int(k.sum())


def taubin(me, box, f, it, dil, lam=0.5, mu=-0.53):
    """Taubin fairing of paint vertices inside `box` (smoothstep falloff f mm). Pinned: vertices of non-paint faces,
    feature vertices (sharp, open or non-manifold edges, paint/shadow material boundaries) and `dil` rings round them."""
    nv = len(me.vertices); co = arr(me, 'vertices', 'co', nv, k=3); w = region_w(co, box, f); act = w > 1e-6
    ev = arr(me, 'edges', 'vertices', len(me.edges), np.int64, 2)
    sh = np.zeros(len(me.edges), bool); me.attributes['sharp_edge'].data.foreach_get('value', sh)
    mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
    paint = np.array([(m is not None and m.name in PAINT) for m in me.materials])
    fa, fb, cnt, lf = edge_faces(me); lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
    pin = np.zeros(nv, bool); pin[lv[~paint[mi[lf]]]] = True
    feat = sh | (cnt != 2) | ((cnt >= 2) & (mi[fa] != mi[fb]))
    ek = act[ev[:, 0]] | act[ev[:, 1]]; E = ev[ek]
    pin |= np.bincount(ev[ek & feat].ravel(), minlength=nv) > 0
    for _ in range(dil):
        pe = pin[E[:, 0]] | pin[E[:, 1]]; pin = pin.copy(); pin[E[pe].ravel()] = True
    I = np.concatenate([E[:, 0], E[:, 1]]); J = np.concatenate([E[:, 1], E[:, 0]])
    c = np.maximum(np.bincount(I, minlength=nv), 1); ww = (w * ~pin)[:, None]; P = co.copy()

    def lap(P):
        return np.stack([np.bincount(I, P[J, a], nv) for a in range(3)], 1) / c[:, None] - P
    for _ in range(it):
        P = P + lam * ww * lap(P); P = P + mu * ww * lap(P)
    d = np.linalg.norm(P - co, axis=1); me.vertices.foreach_set('co', P.ravel()); me.update()
    return dict(active=int(act.sum()), pinned=int((pin & act).sum()), max=round(float(d.max()), 4))


# ---------------------------------------------------------------- plate
def plate_fix(o, body, shift, yscale, bezel):
    me = o.data; nf = len(me.polygons)
    co = arr(me, 'vertices', 'co', len(me.vertices), k=3); yc = 0.5 * (co[:, 1].min() + co[:, 1].max())
    co[:, 0] += shift; co[:, 1] = yc + (co[:, 1] - yc) * yscale
    me.vertices.foreach_set('co', co.ravel()); me.update()
    fn = arr(me, 'polygons', 'normal', nf, k=3); fc = arr(me, 'polygons', 'center', nf, k=3)
    mi = arr(me, 'polygons', 'material_index', nf, np.int64)
    names = [s.material.name if s.material else '' for s in o.material_slots]
    white = names.index('Plate white')
    front = fn[:, 0] < -0.7
    fa, fb, cnt, _ = edge_faces(me); ev = arr(me, 'edges', 'vertices', len(me.edges), np.int64, 2)
    bnd = ((cnt == 1) & front[fa]) | ((cnt == 2) & (front[fa] != front[fb]))
    # keep the outer loop only (the white field sits in a shallow step whose rim is a boundary loop too)
    be = ev[bnd]; par = np.arange(len(me.vertices))

    def root(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for a_, b_ in be:
        ra, rb = root(a_), root(b_)
        if ra != rb:
            par[ra] = rb
    lab = np.array([root(a_) for a_ in be[:, 0]])
    co = arr(me, 'vertices', 'co', len(me.vertices), k=3); mid = co[be].mean(1)
    span = {l: np.ptp(mid[lab == l, 1]) * np.ptp(mid[lab == l, 2]) for l in set(lab.tolist())}
    seg = co[be[lab == max(span, key=span.get)]][:, :, 1:]; bp = seg.mean(1)
    # thin the frame by moving the front vertices towards the outer edge (faces keep their materials, so the
    # white/frame border stays a clean loop): distance d to the outer edge maps to d*bezel/W0 inside the frame
    # (W0 = present frame width) and blends back to d over the next `R` mm of the white field
    fv = np.unique(np.array([v for i in np.nonzero(front)[0] for v in me.polygons[i].vertices]))
    q = co[fv, 1:]; A, B = seg[:, 0], seg[:, 1]; AB = B - A; L2 = np.maximum((AB ** 2).sum(1), 1e-12)
    dmin = np.full(len(q), np.inf); near = np.zeros((len(q), 2))
    for s0 in range(0, len(q), 256):
        Q_ = q[s0:s0 + 256, None, :]; t = np.clip(((Q_ - A) * AB).sum(-1) / L2, 0, 1)
        P_ = A + t[..., None] * AB; d = np.sqrt(((Q_ - P_) ** 2).sum(-1)); k = d.argmin(1)
        dmin[s0:s0 + 256] = d[np.arange(len(k)), k]; near[s0:s0 + 256] = P_[np.arange(len(k)), k]
    wv = set(v for i in np.nonzero(front & (mi == white))[0] for v in me.polygons[i].vertices)
    fvv = set(v for i in np.nonzero(front & (mi != white))[0] for v in me.polygons[i].vertices)
    inner = np.array([v in wv and v in fvv for v in fv]); W0 = float(np.median(dmin[inner])); R = 0.8
    dn = np.where(dmin <= W0, dmin * bezel / W0, np.where(dmin < W0 + R, bezel + (dmin - W0) * (W0 + R - bezel) / R, dmin))
    u = (q - near) / np.maximum(dmin, 1e-9)[:, None]
    co[fv, 1:] = near + u * dn[:, None]
    me.vertices.foreach_set('co', co.ravel()); me.update()
    return seg, dict(loops=len(span), outer_yz=[round(float(bp[:, 0].min()), 2), round(float(bp[:, 0].max()), 2), round(float(bp[:, 1].min()), 2), round(float(bp[:, 1].max()), 2)],
                front_verts=len(fv), frame_w0=round(W0, 3), moved=int((np.abs(dn - dmin) > 1e-6).sum()))


def plate_gap(o, body):
    """Gap between the plate face and the body behind it (rays along +x at every 7th front-face centre)."""
    me = o.data; nf = len(me.polygons); fn = arr(me, 'polygons', 'normal', nf, k=3)
    T = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get()); fc = arr(me, 'polygons', 'center', nf, k=3)
    prot = []
    for c in fc[fn[:, 0] < -0.7][::7]:
        h = T.ray_cast(Vector((-95.0, c[1], c[2])), Vector((1, 0, 0)), 60.0)
        if h[0] is not None:
            prot.append(h[0].x - c[0])
    return dict(min=round(float(min(prot)), 3), p50=round(float(np.median(prot)), 3))


def recess(objs, plate, p, seg, variant='cand'):
    """Seat the plate in a shallow recess in the bumper face (body and front skin), with a fair rolled lip (B1.1).
    Outline: a fitted rounded rectangle (the plate's extents grown by `gap`, one corner radius for all four corners, the
    largest that keeps the plate `corner_gap_min` inside), not the raw plate loop.
    Body: paint faces near the outline are subdivided (`band_*`), every face with a vertex within Dc = outline + roll_r +
    `ring_out` is removed, and a structured ring takes their place: `ring_n` columns even in arc length along the fitted
    outline (analytic normals) by `roll_rows` even-angle rows across the quarter circle of radius `roll_r`, then rows every
    `ring_ds` mm out to Dc. Each ring vertex sits on the old surface (ray cast along +x) and the rows inside roll_r move
    back (+x) onto the circle, so the lip is a smooth function of distance from the fitted outline. The roll is a smooth
    minimum (soft by `roll_soft`) of the circle and the room in front of the stop (`roll_clear` in front of the plate's
    front within `roll_reach`, at most `roll_max` so the lip never turns to face up or down at the rim and catch the light),
    the room smoothed along the outline (running minimum over `clamp_win` mm, then a Gaussian), so the plate never shows
    past the bumper in profile and the band has no kink where the stop bites.
    The ring's outer row is zipped to the hole edge with triangles (`zip_min`, `zip_dx`); round the plate, zero-area faces
    (under `degen_mm`) are collapsed and edges and vertices left without faces are dropped.
    Skin (a coarse overlay just in front of the body): with `skin_ring` false it gets no ring; every skin face in front of
    the plate's back or with a vertex within Dc is removed, whatever way it faces, so the body ring shows through and no
    skin ledge crosses the plate.
    On the body the ring's row 0 (the rim) becomes a funnel wall: each rim vertex is pulled `tuck` mm inside the plate
    outline and `behind` mm behind the plate front (never in front of the rim), so wall and floor sit inside the plate and
    only the even rim gap shows, in `wall_material` (the plate frame's black). The rim edges are marked sharp so the paint
    corners at the lip keep the lip's own normals: otherwise they average in the up-facing black wall and the gloss paints
    a jagged pale sliver along the floor under the plate."""
    import bmesh
    pm = plate.data; pc = arr(pm, 'vertices', 'co', len(pm.vertices), k=3)
    fn = arr(pm, 'polygons', 'normal', len(pm.polygons), k=3); fc = arr(pm, 'polygons', 'center', len(pm.polygons), k=3)
    Q = lambda y, z: np.stack([np.ones(len(y)), y, z, y * y, y * z, z * z], 1)
    ff = fc[fn[:, 0] < -0.7]; cff = np.linalg.lstsq(Q(ff[:, 1], ff[:, 2]), ff[:, 0], rcond=None)[0]
    bk = fc[fn[:, 0] > 0.7]; cfb = np.linalg.lstsq(Q(bk[:, 1], bk[:, 2]), bk[:, 0], rcond=None)[0]
    g = p['gap']; y0, y1, z0, z1 = pc[:, 1].min(), pc[:, 1].max(), pc[:, 2].min(), pc[:, 2].max()
    A, B = seg[:, 0], seg[:, 1]; AB = B - A; L2 = np.maximum((AB ** 2).sum(1), 1e-12)
    # B1.1 fair band: the outline is a fitted rounded rectangle (sides on the plate's extents grown by `gap`, one corner
    # radius for all four corners), not the raw plate loop. rho: the largest radius that keeps the plate at least
    # `corner_gap_min` inside the outline at every corner.
    cy_, cz_ = 0.5 * (y0 + y1), 0.5 * (z0 + z1); hy, hz = 0.5 * (y1 - y0) + g, 0.5 * (z1 - z0) + g

    def sdf(y, z, rho):                       # signed distance outside the rounded rectangle (inside < 0)
        qy, qz = np.abs(np.asarray(y, float) - cy_) - (hy - rho), np.abs(np.asarray(z, float) - cz_) - (hz - rho)
        return np.hypot(np.maximum(qy, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qy, qz), 0) - rho

    def outline(rho, n=2400):                 # points on the rounded rectangle, even in arc length, anticlockwise
        ly, lz, ca = 2 * (hy - rho), 2 * (hz - rho), np.pi * rho / 2; per = 2 * ly + 2 * lz + 4 * ca; u = np.linspace(0, per, n, endpoint=False)
        pts = []
        for s_ in u:
            for (ln, f) in ((lz, lambda t: (cy_ + hy, cz_ - (hz - rho) + t)), (ca, lambda t: (cy_ + hy - rho + rho * np.cos(t / rho), cz_ + hz - rho + rho * np.sin(t / rho))),
                            (ly, lambda t: (cy_ + hy - rho - t, cz_ + hz)), (ca, lambda t: (cy_ - hy + rho - rho * np.sin(t / rho), cz_ + hz - rho + rho * np.cos(t / rho))),
                            (lz, lambda t: (cy_ - hy, cz_ + hz - rho - t)), (ca, lambda t: (cy_ - hy + rho - rho * np.cos(t / rho), cz_ - hz + rho - rho * np.sin(t / rho))),
                            (ly, lambda t: (cy_ - hy + rho + t, cz_ - hz)), (ca, lambda t: (cy_ + hy - rho + rho * np.sin(t / rho), cz_ - hz + rho - rho * np.cos(t / rho)))):
                if s_ <= ln:
                    pts.append(f(s_)); break
                s_ -= ln
        return np.array(pts)

    def plate_gap_min(P):
        t = np.clip(((P[:, None] - A) * AB).sum(-1) / L2, 0, 1); return float(np.sqrt(((P[:, None] - (A + t[..., None] * AB)) ** 2).sum(-1)).min())
    rho = g
    for r_ in np.arange(g + 0.01, min(hy, hz), 0.01):
        P_ = outline(r_, 600); P_ = P_[(np.abs(P_[:, 0] - cy_) > hy - r_ - 1e-9) & (np.abs(P_[:, 1] - cz_) > hz - r_ - 1e-9)]
        if plate_gap_min(P_) < p['corner_gap_min']:
            break
        rho = float(r_)
    corners = dict(rho=round(rho, 3), gap_min=round(plate_gap_min(outline(rho)), 4))

    def ring_base(n):                         # outline samples (even in arc length) and their outward unit normals
        P_ = outline(rho, n); qy, qz = np.abs(P_[:, 0] - cy_) - (hy - rho), np.abs(P_[:, 1] - cz_) - (hz - rho)
        N_ = np.stack([np.sign(P_[:, 0] - cy_) * np.maximum(qy, 0), np.sign(P_[:, 1] - cz_) * np.maximum(qz, 0)], 1)
        side = (qy <= 1e-9) | (qz <= 1e-9)
        N_[side & (qy > qz)] = np.c_[np.sign(P_[:, 0] - cy_), 0 * qy][side & (qy > qz)]
        N_[side & (qy <= qz)] = np.c_[0 * qz, np.sign(P_[:, 1] - cz_)][side & (qy <= qz)]
        return P_, N_ / np.linalg.norm(N_, axis=1, keepdims=True)
    xf = lambda y, z: float(Q(np.array([y]), np.array([z])) @ cff); xb = lambda y, z: float(Q(np.array([y]), np.array([z])) @ cfb)
    R = 0.0 if variant == 'ctl_rim' else p['roll_r']
    Dc = R + p['ring_out']                    # the ring replaces every band face that comes within Dc of the outline
    rows = ([float(R * (1 - np.cos(a_))) for a_ in np.linspace(0, np.pi / 2, p['roll_rows'] + 1)] if R > 0 else [0.0])
    rows += [float(t) for t in np.arange(R + p['ring_ds'], Dc - p['ring_ds'] / 2, p['ring_ds'])]
    roll = lambda d: R - np.sqrt(max(R * R - (R - d) ** 2, 0.0))              # depth behind the face at distance d
    OL, ON = ring_base(p['ring_n']); per = float(np.hypot(*(np.roll(OL, -1, 0) - OL).T).sum())
    rep = dict(corner_r=corners, roll_r=R, ring=dict(n=len(OL), ds=round(per / len(OL), 4), rows=[round(t, 4) for t in rows]))
    from mathutils import Vector, kdtree
    from mathutils.bvhtree import BVHTree
    kd = kdtree.KDTree(len(pc))
    for i, q in enumerate(pc):
        kd.insert((0.0, q[1], q[2]), i)
    kd.balance()
    xmin = lambda y, z: min([pc[i][0] for _, i, _ in kd.find_range((0.0, y, z), p['roll_reach'])] or [np.inf])
    w_ = max(1, int(round(p['clamp_win'] / (per / len(OL)))))
    kg = np.exp(-0.5 * (np.arange(-w_, w_ + 1) / (w_ / 4)) ** 2); kg /= kg.sum()
    for o in objs:
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        paint = [mt is not None and mt.name in PAINT for mt in me.materials]
        skin = o.name == SKIN and variant != 'ctl_floor'

        def near(fc_):
            c = fc_.calc_center_median()
            return (paint[fc_.material_index] and y0 - 1 < c.y < y1 + 1 and z0 - 1 < c.z < z1 + 1
                    and (skin or fc_.normal.x < -0.2) and xf(c.y, c.z) - 1.5 < c.x < xb(c.y, c.z) + p['reach'])
        reg = [fc_ for fc_ in bm.faces if near(fc_)]      # bm.faces order, so the build is repeatable
        # dense band: split the edges of the faces round the outline (centre within band_in inside to R + band_out
        # outside) until none is longer than band_edge, so the cut loops and the roll have no long facets
        n_sub = 0
        for _ in range(p['band_iter']):
            band = [fc_ for fc_ in reg if -p['band_in'] < sdf(fc_.calc_center_median().y, fc_.calc_center_median().z, rho) < R + p['band_out']]
            es = sorted({e for fc_ in band for e in fc_.edges if e.calc_length() > p['band_edge']}, key=lambda e: e.index)
            if not es:
                break
            bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True); n_sub += len(es)
            bm.verts.index_update(); bm.edges.index_update(); bm.faces.index_update(); bm.faces.ensure_lookup_table()
            reg = [fc_ for fc_ in bm.faces if near(fc_)]
        # B1.1 fair ring: every band face within Dc of the outline is replaced by a structured ring, columns at the
        # outline samples (normals of the rounded rectangle), rows at even roll angles across R then every ring_ds to
        # Dc; each ring vertex sits on the old surface (ray along +x) and rolls back by the quarter circle, so the lip
        # is one fair band with no cut slivers; the ring's outer row is bridged to the remaining mesh
        bm.faces.ensure_lookup_table(); bvh = BVHTree.FromBMesh(bm)
        mi_pt = max({fc_.material_index for fc_ in reg}, key=lambda m: sum(fc_.material_index == m for fc_ in reg))
        nr_ = len(rows) if (o.name == BODY or p['skin_ring']) else 0
        X = np.zeros((len(rows), len(OL))); LIM = np.full((len(rows), len(OL)), np.inf); YZ = np.zeros((len(rows), len(OL), 2))
        ok = np.zeros((len(rows), len(OL)), bool); MI = np.full(len(OL), mi_pt)
        for k, t in enumerate(rows[:nr_]):
            for i, (q, n_) in enumerate(zip(OL, ON)):
                y, z = q + n_ * t; YZ[k, i] = y, z; hit = bvh.ray_cast(Vector((-95.0, y, z)), Vector((1, 0, 0)), 60.0)
                if hit[0] is None or not paint[bm.faces[hit[2]].material_index]:
                    continue                  # no paint of this object here (the skin stops above the plate's bottom)
                X[k, i] = hit[0].x; ok[k, i] = True
                if k == 0:
                    MI[i] = bm.faces[hit[2]].material_index
                if t < R:               # the stop: `roll_clear` in front of the plate's front-most point within `roll_reach`
                    LIM[k, i] = max(X[k, i], min(xf(y, z), xmin(y, z)) - p['roll_clear'])
        # roll room per vertex: CAP = stop - surface (at most `roll_max`, so the lip never turns to face up or down
        # at the rim and catch the light as a pale line), made smooth along the outline on every row (a running minimum
        # over clamp_win, then a Gaussian of clamp_win/4, so it never exceeds the room at any vertex), and the roll is a smooth minimum of the quarter circle and CAP
        # (soft by `roll_soft` mm), so the lip goes as deep as the plate allows with no kink where the stop bites,
        # along or across the band; the per-vertex stop stays as a last guard (`stop_hits` counts it)
        rl = np.array([roll(t) if t < R else 0.0 for t in rows])
        CAP = np.where(ok & np.isfinite(LIM), np.clip(LIM - X, 0.0, p['roll_max']), p['roll_max'])
        CAP = np.min([np.roll(CAP, k, 1) for k in range(-w_, w_ + 1)], 0)
        CAP = np.array([np.convolve(np.r_[c_[-w_:], c_, c_[:w_]], kg, 'valid') for c_ in CAP])
        e_ = p['roll_soft']; sm = 0.5 * (rl[:, None] + CAP - np.sqrt((rl[:, None] - CAP) ** 2 + e_ * e_))
        sm = np.clip(sm, 0.0, rl[:, None]); sc = np.divide(sm, rl[:, None], out=np.zeros_like(sm), where=rl[:, None] > 0)[0]
        Xn = X + sm; stop = ok & (Xn > LIM + 1e-9); Xn = np.minimum(Xn, LIM)
        G = [[(Xn[k, i], *YZ[k, i]) for i in range(len(OL))] for k in range(len(rows))]
        nroll = int((ok & (rl[:, None] > 0)).sum())
        preb = {e for e in bm.edges if e.is_boundary}
        S_ = np.array([[v.co.y, v.co.z] for v in bm.verts]); SD = sdf(S_[:, 0], S_[:, 1], rho)
        dele = [fc_ for fc_ in reg if any(SD[v.index] < Dc for v in fc_.verts)]
        bmesh.ops.delete(bm, geom=dele, context='FACES_ONLY')
        hb = [e for e in bm.edges if e.is_boundary and e not in preb and all(SD[v.index] >= Dc - 1e-6 for v in e.verts)]
        bm.verts.index_update()
        n = len(OL); V = [[bm.verts.new(G[k][i]) if ok[k, i] else None for i in range(n)] for k in range(len(rows))]
        ring = []; q_ok = np.zeros((len(rows) - 1, n), bool)
        for k in range(len(rows) - 1):
            for i in range(n):
                j = (i + 1) % n
                if ok[k, i] and ok[k, j] and ok[k + 1, i] and ok[k + 1, j]:
                    f_ = bm.faces.new((V[k][i], V[k + 1][i], V[k + 1][j], V[k][j])); q_ok[k, i] = True
                    f_.material_index = int(MI[i]); f_.smooth = True; ring.append(f_)
        loose = [v for row in V for v in row if v is not None and not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.normal_update()
        if ring and np.mean([f_.normal.x for f_ in ring]) > 0:
            bmesh.ops.reverse_faces(bm, faces=ring)
        # zip the ring's outer row to the hole's edge: both are walked in the outline's arc order (each hole vertex
        # takes the parameter of its nearest outline sample) and joined by a strip of triangles
        ko = kdtree.KDTree(n)
        for i, q in enumerate(OL):
            ko.insert((0.0, q[0], q[1]), i)
        ko.balance()
        adj = {}
        for e in hb:
            a_, b_ = e.verts; adj.setdefault(a_, []).append(b_); adj.setdefault(b_, []).append(a_)
        seen = set(); chains = []
        for st in sorted(adj, key=lambda v: (len(adj[v]) != 1, v.index)):
            if st in seen:
                continue
            ch = [st]; seen.add(st)
            while True:
                nx = [w for w in adj[ch[-1]] if w not in seen]
                if not nx:
                    break
                ch.append(nx[0]); seen.add(nx[0])
            chains.append((ch, len(adj[st]) == 2 and ch[0] in adj[ch[-1]] and len(ch) > 2))
        ro = [i for i in range(n) if V[-1][i] is not None and V[-1][i].is_valid and V[-1][i].link_faces]
        br = []; ring_x = np.array([V[-1][i].co.x if V[-1][i] is not None and V[-1][i].is_valid else np.nan for i in range(n)])
        zipped = []
        for ch, cyc in chains:
            # only the hole's own edge: long chains at the ring's depth (not skin pieces behind or elsewhere)
            iu = [ko.find((0.0, v.co.y, v.co.z))[1] for v in ch]
            if len(ch) < p['zip_min'] or np.nanmedian(np.abs(np.array([v.co.x for v in ch]) - ring_x[iu])) > p['zip_dx']:
                continue
            ua = np.unwrap(np.array([ko.find((0.0, v.co.y, v.co.z))[1] for v in ch], float) * 2 * np.pi / n) * n / (2 * np.pi)
            if ua[-1] < ua[0]:
                ch, ua = ch[::-1], ua[::-1]
            if cyc and ua[-1] - ua[0] < 0.9 * n:      # a closed loop that does not go round the plate is not the hole's edge
                continue
            zipped.append(len(ch))
            if cyc:
                ch = ch + ch[:1]; ua = np.r_[ua, ua[0] + n]
            ub = np.array([ua[0] + ((i - ua[0]) % n) for i in ro]); od = np.argsort(ub); B = [V[-1][ro[k]] for k in od]; ub = ub[od]
            if cyc:
                B = B + B[:1]; ub = np.r_[ub, ub[0] + n]
            else:
                m_ = (ub >= ua[0] - 2) & (ub <= ua[-1] + 2); B = [B_ for B_, k in zip(B, m_) if k]; ub = ub[m_]
            if len(B) < 2:
                continue
            i = j = 0
            while i < len(ch) - 1 or j < len(B) - 1:
                if j == len(B) - 1 or (i < len(ch) - 1 and ua[i + 1] < ub[j + 1]):
                    tri = (ch[i], ch[i + 1], B[j]); i += 1
                else:
                    tri = (ch[i], B[j + 1], B[j]); j += 1
                if len(set(tri)) == 3 and bm.faces.get(tri) is None:
                    br.append(bm.faces.new(tri))
        for f_ in br:
            f_.material_index = mi_pt; f_.smooth = True
        bm.normal_update()
        flip = [f_ for f_ in br if f_.normal.x > 0]   # the bridge winds by its loops: every bridge face faces forward
        bmesh.ops.reverse_faces(bm, faces=flip)
        # tidy round the plate: zero-area faces (the band split of doubled vertices) take a vertex normal that
        # points nowhere and shade as a pale fleck; collapse them, then drop the edges and vertices left without faces
        box = lambda v: y0 - 1.5 < v.co.y < y1 + 1.5 and z0 - 1.5 < v.co.z < z1 + 1.5 and v.co.x < xb(v.co.y, v.co.z) + 1.0
        rv = [v for v in bm.verts if box(v)]; nv0 = len(bm.verts)
        bmesh.ops.dissolve_degenerate(bm, dist=p['degen_mm'], edges=list({e for v in rv for e in v.link_edges}))
        wire = [e for e in bm.edges if not e.link_faces and all(box(v) for v in e.verts)]
        bmesh.ops.delete(bm, geom=wire, context='EDGES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces and box(v)], context='VERTS')
        n_tidy = (len(wire), nv0 - len(bm.verts)); br = [f_ for f_ in br if f_.is_valid]; ring = [f_ for f_ in ring if f_.is_valid]
        bm.normal_update()
        rim = [bm.edges.get((V[0][i], V[0][(i + 1) % n])) for i in range(n) if q_ok[0, i]]
        r_chains = [(len(c_), bool(cy_)) for c_, cy_ in chains]
        bl_ = [e.calc_length() for f_ in br for e in f_.edges]
        r_ = dict(removed=len(dele), tidy_wire_verts=n_tidy, band_split=n_sub, hole_edges=len(hb), ring_faces=len(ring), ring_cols=int(q_ok[0].sum()),
                  chains=r_chains, zipped=zipped, bridge=len(br), bridge_flipped=len(flip), bridge_edge_max=round(max(bl_), 3) if bl_ else None,
                  ring_back=sum(f_.normal.x > 0 for f_ in ring), rolled=nroll, stop_hits=int(stop.sum()),
                  depth_scale=[round(float(np.percentile(sc, q_)), 3) for q_ in (0, 10, 50, 100)] if nr_ else None,
                  rim=len(rim),
                  open_edges=sum(1 for e in bm.edges if e.is_boundary and e not in preb and e not in set(rim)))
        bm.verts.index_update(); bm.edges.index_update(); bm.faces.index_update()
        if o.name == BODY:
            ex = bmesh.ops.extrude_edge_only(bm, edges=rim)
            nv = sorted([g_ for g_ in ex['geom'] if isinstance(g_, bmesh.types.BMVert)], key=lambda v: v.index)
            for v in nv:
                x_rim = v.co.x
                q = np.array([v.co.y, v.co.z]); t = np.clip(((q - A) * AB).sum(-1) / L2, 0, 1); P_ = A + t[:, None] * AB
                d = np.hypot(*(q - P_).T); k = int(d.argmin()); u = (P_[k] - q) / max(d[k], 1e-9)
                w = P_[k] + u * p['tuck']; v.co.y, v.co.z = w; v.co.x = max(xf(*w) + p['behind'], x_rim + p['wall_min'])
            nvs = set(nv); ne = [g_ for g_ in ex['geom'] if isinstance(g_, bmesh.types.BMEdge) and g_.is_boundary and all(v in nvs for v in g_.verts)]
            fl = bmesh.ops.holes_fill(bm, edges=ne, sides=0)['faces']
            wall = sorted(set(fl) | {f_ for e in ne for f_ in e.link_faces}, key=lambda f_: f_.index)
            bm.faces.index_update(); bmesh.ops.recalc_face_normals(bm, faces=wall)
            wi = [s.name if s else '' for s in me.materials].index(p['wall_material'])
            for f_ in wall:
                f_.material_index = wi
            if variant != 'ctl_floor':
                for e in rim:
                    e.smooth = False
            r_.update(floor=len(fl), wall=len(wall), rim_sharp=variant != 'ctl_floor')
        bm.to_mesh(me); bm.free(); me.update(); rep[o.name] = r_
    return rep


# ---------------------------------------------------------------- build
def cmd_build(out, variant='cand'):
    got = base_hashes()
    for n, hx in CFG['base'].items():
        if got[n] != hx:
            sys.exit(f'REFUSED: {n} is not the Step 162-167 object (hash {got[n][:12]})')
    F = CFG['fair']; body, plate, skin = (bpy.data.objects[n] for n in (BODY, PLATE, SKIN)); me = body.data
    rep = dict(variant=variant)
    if variant != 'ctl_ripple':
        c = F['corner']; rep['corner_sharp_cleared'] = clear_sharp(me, c['box'], c['sharp_max_deg'])
        rep['corner'] = taubin(me, c['box'], c['f'], 800 if variant == 'ctl_outline' else c['it'], 0)
        s = F['slot']; rep['slot'] = taubin(me, s['box'], s['f'], s['it'], s['dil'])
        rep['lip'] = lipfix(body, skin, F['lip'])
    P = CFG['plate']
    sl = variant == 'ctl_sliver'
    seg, rep['plate'] = plate_fix(plate, body, 0.0 if sl else P['shift_x_mm'], 1.0 if sl else P['y_scale'],
                             CFG['controls']['bezel_mm'] if variant == 'ctl_bezel' else P['bezel_mm'])
    if not sl:
        rep['recess'] = recess((body, skin), plate, P['recess'], seg, variant)
    rep['plate_to_body_gap'] = plate_gap(plate, body)
    if variant == 'ctl_rear':                       # control: one rear body vertex nudged 0.01 mm
        v = max(me.vertices, key=lambda v: v.co.x); v.co.z += 0.01; me.update(); rep['ctl_rear'] = v.index
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
    Path(out).with_suffix('.json').write_text(json.dumps(rep, indent=1)); print('BUILD', json.dumps(rep), flush=True)


# ---------------------------------------------------------------- render
def camera(view):
    S = bpy.context.scene
    if view == 'owner':
        S.camera = bpy.data.objects['Owner angle']; S.render.resolution_x, S.render.resolution_y = 2880, 1786; return
    d = json.loads((REF / 'cameras' / f'{view}.json').read_text())
    cd = bpy.data.cameras.new('fb-' + view); o = bpy.data.objects.new('fb-' + view, cd); S.collection.objects.link(o)
    o.location = d['location']; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d['rotation_quat_wxyz']
    cd.type = d.get('type', 'PERSP'); cd.lens = d.get('lens_mm') or 50; cd.sensor_width = d.get('sensor_width_mm') or 36
    cd.sensor_fit = d.get('sensor_fit') or 'HORIZONTAL'; cd.shift_x = d.get('shift_x') or 0; cd.shift_y = d.get('shift_y') or 0
    if d.get('ortho_scale'):
        cd.ortho_scale = d['ortho_scale']
    cd.clip_start = 10.0 if d.get('image') else 0.1; cd.clip_end = 3000
    S.camera = o; S.render.resolution_x, S.render.resolution_y = d['width'], d['height']


def objkey():
    names = sorted(o.name for o in bpy.data.objects if o.type == 'MESH')
    return {n: [(i * 37 + 4) % 256, (i * 91 + 4) % 256, (i * 53 + 4) % 256] for i, n in enumerate(names)}


def cmd_render(outdir, tag):
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True); outdir = str(Path(outdir).resolve())
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.render.image_settings.color_depth = '8'
    S.display.render_aa = '16'
    for v in CFG['look_views']:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
    F = CFG['gates']['fair']                          # B1.1 edge fairness: 3x look renders of the plate's surroundings
    for v, (x0, y0, x1, y1) in F['views'].items():
        camera(v); r = S.render; W, H = r.resolution_x, r.resolution_y
        r.resolution_percentage = F['scale_pct']; r.use_border = True; r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H
        r.filepath = f'{outdir}/{tag}_{v}_x3.png'; bpy.ops.render.render(write_still=True)
        r.resolution_percentage = 100; r.use_border = False
    G = CFG['gates']['side']; camera(G['view']); S.camera.data.clip_start, S.camera.data.clip_end = G['clip']
    S.render.filepath = f'{outdir}/{tag}_side_g.png'; bpy.ops.render.render(write_still=True)
    key = objkey(); Path(f'{outdir}/{tag}_objkey.json').write_text(json.dumps(key))
    for o in S.objects:
        if o.name in key:
            c = key[o.name]; o.color = (c[0] / 255, c[1] / 255, c[2] / 255, 1)
    S.view_settings.look = 'None'; S.view_settings.exposure = 0; S.view_settings.gamma = 1
    for v in CFG['gate_views']:
        camera(v)
        S.display.render_aa = '16'; sh.light = 'MATCAP'; sh.color_type = 'SINGLE'; sh.single_color = (0.8, 0.8, 0.8)
        sh.studio_light = 'metal_carpaint.exr'; sh.show_specular_highlight = True; S.view_settings.view_transform = 'Standard'
        S.render.filepath = f'{outdir}/{tag}_{v}_ms.png'; bpy.ops.render.render(write_still=True)
        sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_specular_highlight = False; S.display.render_aa = 'OFF'
        S.view_settings.view_transform = 'Raw'
        S.render.filepath = f'{outdir}/{tag}_{v}_obj.png'; bpy.ops.render.render(write_still=True)
    print('RENDER DONE', tag, flush=True)


def cmd_manifest(out):
    rows = {}
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data; h = hashlib.sha256()
        h.update(arr(me, 'vertices', 'co', len(me.vertices), np.float32, 3).tobytes())
        h.update(arr(me, 'loops', 'vertex_index', len(me.loops), np.int64).tobytes())
        h.update(np.array(o.matrix_world, np.float64).tobytes())
        mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
        slots = [s.material.name if s.material else '' for s in o.material_slots]
        used = sorted({slots[i] if i < len(slots) else '' for i in np.unique(mi).tolist()})
        rows[o.name] = dict(geo=h.hexdigest(), mat=used, verts=len(me.vertices), faces=len(me.polygons))
    colours = {m.name: [round(x, 6) for x in m.diffuse_color] for m in bpy.data.materials}
    me = bpy.data.objects[BODY].data; co = arr(me, 'vertices', 'co', len(me.vertices), k=3)
    rear = co[co[:, 0] > CFG['gates']['rear_x']]; rear = rear[np.lexsort(rear.T[::-1])]
    rear_h = hashlib.sha256((np.round(rear, 4) + 0.0).astype(np.float32).tobytes()).hexdigest()   # + 0.0: -0.0 -> 0.0
    Path(out).write_text(json.dumps(dict(objects=rows, materials=colours, rear=dict(hash=rear_h, verts=len(rear)), lip=lip_profile()),
                                    indent=1)); print('MANIFEST', len(rows), flush=True)


def lip_profile():
    """How far the bumper paint drops back (+x) at the recess edge, by rays along +x onto body and skin paint: per side of
    the plate (top, bottom, left, right; middle 60% of the side), the paint x at `lip_d0` mm outside the plate outline minus
    the straight line through the paint at `lip_fit` mm, median over the side. A hard rectangle drops ~0, a rolled lip by
    about the roll's depth there."""
    G = CFG['gates']; dg = bpy.context.evaluated_depsgraph_get(); hit = {}
    for n in (BODY, SKIN):
        o = bpy.data.objects[n]; ev = o.evaluated_get(dg); me = ev.to_mesh()
        mats = [m.name if m else '' for m in o.data.materials]
        hit[n] = (BVHTree.FromObject(o, dg), [mats[pl.material_index] in PAINT for pl in me.polygons]); ev.to_mesh_clear()
    pc = arr(bpy.data.objects[PLATE].data, 'vertices', 'co', len(bpy.data.objects[PLATE].data.vertices), k=3)
    y0, y1, z0, z1 = pc[:, 1].min(), pc[:, 1].max(), pc[:, 2].min(), pc[:, 2].max(); g = CFG['plate']['recess']['gap']

    def px(y, z):
        best = None
        for n, (bvh, paint) in hit.items():
            loc, nrm, fi, _ = bvh.ray_cast(Vector((-90.0, y, z)), Vector((1, 0, 0)))
            if loc is not None and paint[fi] and (best is None or loc.x < best):
                best = loc.x
        return best
    out = {}
    for side in ('top', 'bot', 'left', 'right'):
        drops = []
        for u in np.linspace(0.2, 0.8, 13):
            if side in ('top', 'bot'):
                y = y0 + u * (y1 - y0); e = z1 + g if side == 'top' else z0 - g; sg = 1 if side == 'top' else -1
                pt = lambda d: (y, e + sg * d)
            else:
                z = z0 + u * (z1 - z0); e = y0 - g if side == 'left' else y1 + g; sg = -1 if side == 'left' else 1
                pt = lambda d: (e + sg * d, z)
            ds = np.array(G['lip_fit']); xs = [px(*pt(d)) for d in ds]; x0 = px(*pt(G['lip_d0']))
            if x0 is None or any(x is None for x in xs):
                continue
            k = np.polyfit(ds, xs, 1); drops.append(x0 - np.polyval(k, G['lip_d0']))
        out[side] = round(float(np.median(drops)), 4) if drops else None
    return out


# ---------------------------------------------------------------- plain-python gates
def img(p, mode='RGB'):
    from PIL import Image
    return np.asarray(Image.open(p).convert(mode)).astype(np.float64)


def masks(d, tag, view, names):
    key = json.loads(Path(f'{d}/{tag}_objkey.json').read_text()); im = img(f'{d}/{tag}_{view}_obj.png')
    m = np.zeros(im.shape[:2], bool)
    for n in names:
        m |= np.abs(im - np.array(key[n])).max(-1) <= 3
    bg = np.abs(im - im[0, 0]).max(-1) <= 3
    return m, bg


def plate_on_silhouette(d, tag, view):
    """Plate pixels with a background pixel among their 8 neighbours: the plate standing out past the bumper."""
    p, bg = masks(d, tag, view, [PLATE]); nb = np.zeros_like(bg)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            nb |= np.roll(np.roll(bg, dy, 0), dx, 1)
    return int((p & nb).sum())


def bezel_px(d, tag, view):
    """Dark run (luma < half way between the plate's dark and pale) from the plate's outer edge inwards, along the
    middle row (left and right ends) and the middle column (top and bottom), mean of the four, in the look render."""
    p, _ = masks(d, tag, view, [PLATE]); L = img(f'{d}/{tag}_{view}.png', 'L')
    ys, xs = np.nonzero(p); yc, xc = int(np.median(ys)), int(np.median(xs))
    vals = L[p]; thr = 0.5 * (np.percentile(vals, 5) + np.percentile(vals, 95)); runs = []
    for line, mline in ((L[yc], p[yc]), (L[yc][::-1], p[yc][::-1]), (L[:, xc], p[:, xc]), (L[:, xc][::-1], p[:, xc][::-1])):
        i = int(np.argmax(mline)); n = 0
        while i + n < len(line) and mline[i + n] and line[i + n] < thr:
            n += 1
        runs.append(n)
    return float(np.mean(runs)), runs


def plate_zone(dirs_tags, view, grow):
    """Pixels of the plate (in any of the given renders) grown by `grow` px: the plate and its recess, left out of
    the ripple measure so the recess wall is not counted as a ripple (the same zone is used for 162 and candidate)."""
    from scipy import ndimage as nd
    z = None
    for d, t in dirs_tags:
        p, _ = masks(d, t, view, [PLATE]); z = p if z is None else z | p
    return nd.binary_dilation(z, iterations=grow)


def ripple(d, tag, view, rois, excl=None):
    from scipy import ndimage as nd
    L = img(f'{d}/{tag}_{view}_ms.png', 'L'); hp = np.abs(L - nd.gaussian_filter1d(L, 6, axis=1))
    m, _ = masks(d, tag, view, [BODY, SKIN]); m = nd.binary_erosion(m, iterations=4)
    if excl is not None:
        m &= ~excl
    return {k: round(float(hp[y0:y1, x0:x1][m[y0:y1, x0:x1]].mean()), 3) for k, (x0, y0, x1, y1) in rois.items()}


def cmd_gates(bdir, btag, cdir, ctag, bman, cman):
    rows = []; G = CFG['gates']
    for v in G['sliver_views']:
        b, c = plate_on_silhouette(bdir, btag, v), plate_on_silhouette(cdir, ctag, v)
        rows.append((f'{v} plate pixels on the silhouette <= {G["sliver_px"]}', f'162 {b} -> cand {c}', c <= G['sliver_px']))
    v = G['bezel_view']; b, br = bezel_px(bdir, btag, v); c, cr = bezel_px(cdir, ctag, v); t = G['bezel_photo_px']
    rows.append((f'{v} plate dark edge within {G["bezel_tol_px"]} px of the photo\'s {t} px', f'162 {b:.1f} {br} -> cand {c:.1f} {cr}',
                 abs(c - t) <= G['bezel_tol_px'] and c >= 1))
    tot = {}
    for v, rois in G['ripple_rois'].items():
        z = plate_zone(((bdir, btag), (cdir, ctag)), v, G['ripple_plate_grow_px'])
        rb, rc = ripple(bdir, btag, v, rois, z), ripple(cdir, ctag, v, rois, z)
        tot[v] = (sum(rb.values()), sum(rc.values()))
        rows.append((f'{v} ripple (matcap horizontal high-pass, plate and recess left out) summed over {list(rois)} down >= {G["ripple_drop"]:.0%}',
                     f'162 {rb} -> cand {rc}', tot[v][1] <= (1 - G['ripple_drop']) * tot[v][0]))
        rows.append((f'{v} no ripple ROI worse by > {G["ripple_roi_worse"]:.0%}', '',
                     all(rc[k] <= (1 + G['ripple_roi_worse']) * rb[k] for k in rois)))
    for v in G['outline_views']:
        mb, _ = masks(bdir, btag, v, [BODY, SKIN]); mc, _ = masks(cdir, ctag, v, [BODY, SKIN])
        z = plate_zone(((bdir, btag), (cdir, ctag)), v, G['ripple_plate_grow_px'])   # plate, recess and boss left out
        x = int(((mb ^ mc) & ~z).sum()); lim = G['outline_xor_px'][v]
        rows.append((f'{v} bumper paint outline (plate zone left out): XOR vs 162 <= {lim} px', f'{x} px of {int(mb.sum())}', x <= lim))
    B = json.loads(Path(bman).read_text()); C = json.loads(Path(cman).read_text())
    geo = [k for k in B['objects'] if B['objects'][k]['geo'] != C['objects'].get(k, {}).get('geo')]
    mat = [k for k in B['objects'] if B['objects'][k]['mat'] != C['objects'].get(k, {}).get('mat')]
    rows.append(('geometry changes only on body, front skin and plate', f'differ {geo}', set(geo) <= {BODY, SKIN, PLATE} and set(B['objects']) == set(C['objects'])))
    rows.append(('materials in use change only on the plate (bumpers keep body colour)', f'differ {mat}', set(mat) <= {PLATE}))
    chg = sorted(k for k in set(B['materials']) | set(C['materials']) if B['materials'].get(k) != C['materials'].get(k))
    rows.append(('no material colour changed or added', str(chg), not chg))
    rows.append((f'body vertices behind x {G["rear_x"]} unchanged (sorted positions)', f'{B["rear"]["verts"]} -> {C["rear"]["verts"]}',
                 B['rear']['hash'] == C['rear']['hash']))
    # B1.1 gloss defects
    v = 'photo-front'; rb = ripple(bdir, btag, v, G['ripple_rois'][v], plate_zone(((bdir, btag), (cdir, ctag)), v, G['ripple_plate_grow_px']))
    rc = ripple(cdir, ctag, v, G['ripple_rois'][v], plate_zone(((bdir, btag), (cdir, ctag)), v, G['ripple_plate_grow_px']))
    rows.append((f'{v} ripple sum <= {G["ripple_sum_max"]}', f'cand {rc} sum {sum(rc.values()):.3f}', sum(rc.values()) <= G['ripple_sum_max']))
    for v in G['floor_views']:
        c = plate_occluded(cdir, ctag, v); rows.append((f'{v} paint drawn across the plate (non-plate px inside its columns) <= {G["occluded_px"]}',
                                                        f'162 {plate_occluded(bdir, btag, v)} -> cand {c}', c <= G['occluded_px']))
        c = floor_spike(cdir, ctag, v); rows.append((f'{v} floor spike under the plate (p99 |L - median15|, look render) <= {G["spike_max"]}',
                                                     f'162 {floor_spike(bdir, btag, v)} -> cand {c}', c <= G['spike_max']))
    lb, lc = B.get('lip', {}), C['lip']; ok = all(lc[k] is not None and lc[k] >= G['lip_drop_min'] for k in G['lip_sides'])
    rows.append((f'recess lip rolled: paint {G["lip_d0"]} mm outside the outline drops >= {G["lip_drop_min"]} mm on {G["lip_sides"]}',
                 f'162 {lb} -> cand {lc}', ok))
    F = G['fair']
    for v in F['views']:
        b, _, _ = edge_trace(f'{bdir}/{btag}_{v}_x3.png'); c, _, _ = edge_trace(f'{cdir}/{ctag}_{v}_x3.png')
        rows.append((f'{v} 3x paint/recess edge fair: 2nd-difference RMS <= {F["rms_ratio"]} x 167 on every side',
                     ' '.join(f'{k} {b[k][0]}->{c[k][0]}' for k in b), all(c[k][0] <= F['rms_ratio'] * b[k][0] for k in b)))
        rows.append((f'{v} 3x paint/recess edge: no point > {F["dev_max_px"]} px from a smooth fit on any side',
                     ' '.join(f'{k} {b[k][1]}->{c[k][1]}' for k in b), all(c[k][1] <= F['dev_max_px'] for k in b)))
    S_ = G['side']; (bw, bm), (cw, cm) = side_wave(bdir, btag, ((bdir, btag), (cdir, ctag))), side_wave(cdir, ctag, ((bdir, btag), (cdir, ctag)))
    rows.append((f'G-SIDE {S_["view"]} 3x crop waviness (RMS high-pass sigma {S_["sigma"]} px, paint only) <= 167',
                 f'167 {bw:.4f} -> cand {cw:.4f}', cw <= bw))
    rows.append((f'G-SIDE no new edge: max |high-pass| <= 167 + {S_["max_add"]}', f'167 {bm:.2f} -> cand {cm:.2f}', cm <= bm + S_['max_add']))
    for v in G['floor_views']:
        b, c, ph = outline_peak(bdir, btag, v), outline_peak(cdir, ctag, v), outline_peak(cdir, ctag, v, photo=True)
        rows.append((f'{v} INFO outline peak |dL| top,bot,left,right (photo / 162 / cand)', f'{ph} / {b} / {c}', True))
    return rows


def side_wave(d, tag, both):
    """G-SIDE: (RMS, max) of |L - gauss(L, sigma)| on the 3x photo-side crop of TAG_side_g.png over the paint mask: body or
    front skin in the photo-side object pass of every render in `both`, each eroded `erode` px (1x)."""
    from PIL import Image
    from scipy import ndimage as nd
    G = CFG['gates']['side']; x0, y0, x1, y1 = G['crop']; k = G['scale']; m = np.ones((y1 - y0, x1 - x0), bool)
    for dd, tt in both:
        key = json.loads(Path(f'{dd}/{tt}_objkey.json').read_text())
        o = np.asarray(Image.open(f'{dd}/{tt}_{G["view"]}_obj.png').convert('RGB'))[y0:y1, x0:x1].astype(int)
        mm = np.zeros(m.shape, bool)
        for n in (BODY, SKIN):
            mm |= np.abs(o - np.array(key[n][:3])).sum(-1) <= G['tol']
        m &= nd.binary_erosion(mm, iterations=G['erode'])
    M = np.repeat(np.repeat(m, k, 0), k, 1)
    a = np.asarray(Image.open(f'{d}/{tag}_side_g.png').convert('RGB').crop((x0, y0, x1, y1)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.LANCZOS), np.float64)
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]; h = np.abs(L - nd.gaussian_filter(L, G['sigma']))[M]
    return float(np.sqrt((h ** 2).mean())), float(h.max())


def edge_trace(path):
    """Paint/recess edge in a 3x look render: rays from the plate's centre (largest field with luma > 150) at `rays`
    even angles; on each, the first point after leaving the plate (luma < 120) from which the paint's green cast
    (G - R >= `paint_gr`) holds for `run_px` px, to 1/4 px by linear interpolation. The closed edge is resampled every
    `step_px` px of arc. Per side (outward normal within 45 deg of up, down, left, right; the corners split between
    their two sides): RMS of |P[i-1] - 2 P[i] + P[i+1]| (px) and the largest normal distance from a smooth fit
    (periodic quadratic Savitzky-Golay, +-`sg_half` samples)."""
    from PIL import Image
    from scipy import ndimage as nd
    F = CFG['gates']['fair']; a = np.asarray(Image.open(path).convert('RGB')).astype(np.float64)
    L = a.mean(2); s = a[..., 1] - a[..., 0]
    w = L > 150; lab, k = nd.label(w); pl = nd.binary_fill_holes(lab == 1 + int(np.argmax(nd.sum(w, lab, range(1, k + 1)))))
    ys, xs = np.nonzero(pl); cy, cx = ys.mean(), xs.mean(); r = np.arange(0, max(a.shape), 0.25); run = int(F['run_px'] * 4)
    pts = []
    for t in np.linspace(0, 2 * np.pi, F['rays'], endpoint=False):
        yy, xx = cy - r * np.sin(t), cx + r * np.cos(t); ok = (yy >= 0) & (yy < a.shape[0] - 1) & (xx >= 0) & (xx < a.shape[1] - 1)
        yy, xx, rr = yy[ok], xx[ok], r[ok]
        lv = nd.map_coordinates(L, [yy, xx], order=1); sv = nd.map_coordinates(s, [yy, xx], order=1)
        i = int(np.argmax(lv < 120)); cs = np.r_[0, np.cumsum(sv >= F['paint_gr'])]; good = (cs[run:] - cs[:-run]) == run; good[:i + 1] = False
        if not good.any():
            continue
        j = int(np.argmax(good)); f = (F['paint_gr'] - sv[j - 1]) / max(sv[j] - sv[j - 1], 1e-9); q = rr[j - 1] + np.clip(f, 0, 1) * 0.25
        pts.append((cx + q * np.cos(t), cy - q * np.sin(t)))
    P = np.vstack([pts, pts[:1]]); sl = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    u = np.arange(0, sl[-1], F['step_px']); C = np.c_[np.interp(u, sl, P[:, 0]), np.interp(u, sl, P[:, 1])]
    d2 = np.hypot(*(np.roll(C, -1, 0) - 2 * C + np.roll(C, 1, 0)).T)
    T = np.roll(C, -1, 0) - np.roll(C, 1, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.hypot(*N.T)[:, None]
    N *= np.sign((N * (C - [cx, cy])).sum(1))[:, None]
    tt = np.arange(-F['sg_half'], F['sg_half'] + 1); h = np.linalg.pinv(np.c_[np.ones_like(tt), tt, tt ** 2])[0]
    Sm = np.c_[nd.correlate1d(C[:, 0], h, mode='wrap'), nd.correlate1d(C[:, 1], h, mode='wrap')]
    dev = np.abs(((C - Sm) * N).sum(1)); ang = np.degrees(np.arctan2(-N[:, 1], N[:, 0]))
    side = np.where(np.abs(ang - 90) <= 45, 'top', np.where(np.abs(ang + 90) <= 45, 'bot', np.where(np.abs(ang) < 45, 'right', 'left')))
    return {sd: (round(float(np.sqrt((d2[side == sd] ** 2).mean())), 3), round(float(dev[side == sd].max()), 2)) for sd in ('top', 'bot', 'left', 'right')}, C, dev


def plate_occluded(d, tag, view):
    """Non-plate pixels between the top and bottom plate pixel of each column: a skin face drawn across the plate."""
    p, _ = masks(d, tag, view, [PLATE]); n = 0
    for c in np.nonzero(p.any(0))[0]:
        ys = np.nonzero(p[:, c])[0]; n += int((~p[ys[0]:ys[-1] + 1, c]).sum())
    return n


def floor_spike(d, tag, view):
    """Jagged luminance on the recess floor under the plate: body/skin pixels within `spike_band_px` below the plate's
    middle row (middle 80% of its width), p99 of |L - horizontal median over 15 px| in the look (gloss) render."""
    from scipy import ndimage as nd
    G = CFG['gates']; p, _ = masks(d, tag, view, [PLATE]); bs, _ = masks(d, tag, view, [BODY, SKIN])
    ys, xs = np.nonzero(p); x0, x1 = np.percentile(xs, [10, 90]).astype(int)
    z = nd.binary_dilation(p, iterations=G['spike_band_px']) & ~p & bs; z[:int(np.median(ys))] = False; z[:, :x0] = False; z[:, x1:] = False
    L = img(f'{d}/{tag}_{view}.png', 'L'); hp = np.abs(L - nd.median_filter(L, size=(1, 15)))
    return round(float(np.percentile(hp[z], 99)), 1)


def outline_peak(d, tag, view, photo=False, skip=2, n=14):
    """Median peak |dL| (1 px) on profiles from `skip` px outside the plate outward, per side (top, bottom, left, right).
    Info only: a 0.15 mm roll is ~4 px at 1:1 and the photos' lighting differs, so it does not separate a rolled lip from
    a hard one (ctl_rim measures lower than the candidate). photo: the photo instead of the render, its plate = the
    largest white (> 150) field within 25 px of the render's plate, closed and holes filled."""
    from scipy import ndimage as nd
    p, _ = masks(d, tag, view, [PLATE])
    if not photo:
        return _peaks(img(f'{d}/{tag}_{view}.png', 'L'), p, skip, n)
    ph = {'photo-front': 'photo-front.png', 'silver-front-left': 'silver-front-left.jpg'}[view]
    L = img(str(Path(os.environ.get('ANTARES_PHOTOS', REF / 'photos')) / ph), 'L'); w = (L > 150) & nd.binary_dilation(p, iterations=25)
    lab, k = nd.label(w); q = lab == 1 + int(np.argmax(nd.sum(w, lab, range(1, k + 1))))
    return _peaks(L, nd.binary_fill_holes(nd.binary_closing(nd.binary_fill_holes(q), iterations=6)), skip, n)


def _peaks(L, p, skip, n):
    ys, xs = np.nonzero(p); out = []
    for side in ('top', 'bot', 'left', 'right'):
        r = []
        if side in ('top', 'bot'):
            for c in range(*np.percentile(xs, [20, 80]).astype(int)):
                yy = np.nonzero(p[:, c])[0]
                if len(yy):
                    pr = L[yy[0] - skip - n:yy[0] - skip, c] if side == 'top' else L[yy[-1] + 1 + skip:yy[-1] + 1 + skip + n, c]
                    r.append(np.abs(np.diff(pr)).max())
        else:
            for rr in range(*np.percentile(ys, [30, 70]).astype(int)):
                xx = np.nonzero(p[rr])[0]
                if len(xx):
                    pr = L[rr, xx[0] - skip - n:xx[0] - skip] if side == 'left' else L[rr, xx[-1] + 1 + skip:xx[-1] + 1 + skip + n]
                    r.append(np.abs(np.diff(pr)).max())
        out.append(round(float(np.median(r)), 1))
    return out


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'lower-join':
        cmd_lower_join(a[1])
    elif a[0] == 'render':
        cmd_render(a[1], a[2])
    elif a[0] == 'hash':
        print('HASH', json.dumps(base_hashes()), flush=True)
    elif a[0] == 'manifest':
        cmd_manifest(a[1])
    elif a[0] == 'gates':
        rows = cmd_gates(*a[1:7])
        for n, v, k in rows:
            print('GATE', 'PASS' if k else 'FAIL', n, '|', v)
        sys.exit(0 if all(k for *_, k in rows) else 3)
    else:
        sys.exit(__doc__)
