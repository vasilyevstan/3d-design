"""Door-mirror housing (R65 cycle 3, RULING Packet H, H3 mirror, Addendum E).

The housing `mirror` (both sides, a = |y|) is rebuilt as a loft of section rings along x, from a wedge tip at the
window-frame corner to the aft rim, and `mirror_glass` is refitted into the rim opening. Nothing else changes.
  - Length: forward of x_a the Step 180 sections are stretched so the tip lands at `tip` (-28.80, 2.7 mm = 8.5 cm
    forward, the photo-side tip), with the top and bottom kept `gap` inside the chrome inner edge of the frame corner
    (chrome_upper / chrome_lower) and the outboard face leaning in toward the tip (`lean`), so the front grows along the
    frame corner and not outboard. Top, bottom and the outer face aft of the taper stay at Step 180 (dz_top = dy_out = 0).
  - Crown: the outer-top quarter of every section is a rounded corner of radius min(half width, half height) and the
    inner-top quarter an ellipse (n = [0, 3.2, 2.0, 3.6]), so the top has no flat strip; the top line is rolled along x
    (Gaussian `zt_sigma`) where it meets the frame-corner diagonal. The high point stays at Step 180's z.
  - Aft: a lip ring and a recess ring (Graphite, sharp) at the glass plane, then a cap; the glass is scaled to fill the
    opening and clipped radially into the crowned lip.
Variants (agents/ref/mirrorform.json): cand, f2 (+2.0 forward), fwd (forward only, no crown: fallback 3), and the
controls ctl_tall (the first ruled +0.7 top / +0.4 out), ctl_longout (forward growth that also grows outboard),
ctl_narrow (outer face 0.4 inboard), ctl_box (square section), ctl_stalk06 (neck squeezed to 0.6), ctl_sail01 (sail
moved 0.1).

Chain position: ... exhaustplace -> wheelform -> mirrorform -> finish4 -> paint2 cand3.
    Blender -b STEP219.blend --python-exit-code 1 -P mirrorform.py -- aft-join OUT.blend
    The aft join uses the same loft with the original scaled glass plane. ctl_s218 preserves the old ramp;
    ctl_outeronly rounds the outer wall but leaves the sharp turn in the centre line.
    Blender -b IN.blend --python-exit-code 1 -P mirrorform.py -- build OUT.blend [variant]
    Blender -b X.blend  --python-exit-code 1 -P mirrorform.py -- measure DIR/meas_TAG.json
    Blender -b X.blend  --python-exit-code 1 -P mirrorform.py -- render DIR/TAG [views]
    ANTARES_PHOTOS=... python3 mirrorform.py gates DIR CAND BASE CTL...
"""
import json, math, sys, hashlib
from pathlib import Path
import numpy as np
try:
    import bpy
except ImportError:
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'mirrorform.json').read_text())


def smooth1d(y, s):
    s = int(round(s))
    if s <= 0: return y
    k = np.arange(-3 * s, 3 * s + 1); w = np.exp(-0.5 * (k / s) ** 2); w /= w.sum()
    yp = np.r_[np.full(len(k) // 2, y[0]), y, np.full(len(k) // 2, y[-1])]
    return np.convolve(yp, w, 'valid')


def wv(o):
    M = np.array(o.matrix_world); V = np.array([tuple(v.co) for v in o.data.vertices])
    return V @ M[:3, :3].T + M[:3, 3], M


def setv(o, W, M):
    Mi = np.linalg.inv(M); L = W @ Mi[:3, :3].T + Mi[:3, 3]
    o.data.vertices.foreach_set('co', L.ravel()); o.data.update()


def chrome_z(x, gap):
    """Frame-corner limits at station x: (z_low, z_high) the housing may occupy inside the chrome inner edge."""
    up = np.array(CFG['chrome_upper']); lo = np.array(CFG['chrome_lower'])
    zu = np.interp(x, up[:, 0], up[:, 1], left=-1e9) - gap
    zl = np.interp(x, lo[:, 0], lo[:, 1], left=1e9) + gap
    return zl, zu


def fit_plane(G):
    c = G.mean(0); n = np.linalg.svd(G - c)[2][2]
    return c, n * np.sign(n[0])                                  # unit normal facing aft (+x)


def bounds_raw(x, P, plane):
    """Section bounds (a_in, a_out, z_bot, z_top) at station x (arrays)."""
    O = np.array(CFG['old']); AF = CFG['aft']; xa, tip = CFG['x_a'], P['tip']
    K = (tip - xa) / (CFG['k_stretch_from'] - xa)
    xo = np.where(x < xa, xa + (x - xa) / K, xa)
    ao, zbo, zto = (np.interp(xo, O[:, 0], O[:, i]) for i in (1, 3, 4))
    f = np.clip((xa - x) / (xa - tip), 0, 1)
    A = np.array(CFG['a_in_fwd']); ai = np.interp(x, A[:, 0], A[:, 1])
    h = np.clip((x - xa) / 0.6, 0, 1)                           # aft of x_a: hold the aft section
    ao = ao * (1 - h) + AF['a_out'] * h; zbo = zbo * (1 - h) + AF['z_bot'] * h; zto = zto * (1 - h) + AF['z_top'] * h
    if P.get('longout'):
        aout = np.where(f > 0, np.maximum(ao, AF['a_out'] + P['longout']), ao) + P['dy_out']
    else:
        aout = ai + (ao - ai) * (1 - P['lean'] * f ** 2) + P['dy_out'] * (1 - f)
    zt = zto + P['dz_top'] * (1 - 0.5 * f)
    zl, zu = chrome_z(x, CFG['gap'])
    zt = np.minimum(zt, zu); zb = np.maximum(zbo, zl)
    return ai, aout, zb, zt


def bounds(x, P, plane=None):
    """bounds_raw with the top line z_top(x) rolled: a Gaussian of sigma `zt_sigma` mm along x turns the corner where
    the housing top meets the frame-corner diagonal into a roll (top-front R >= 1.0); the average of the concave
    min() never rises above either line, so the top stays inside the chrome and the high point stays."""
    ai, ao, zb, zt = bounds_raw(x, P, plane)
    sg = P.get('zt_sigma', 0)
    if sg > 0:
        xg = np.linspace(P['tip'], CFG['x_a'] + 2.0, 1201); dx = xg[1] - xg[0]
        zg = smooth1d(bounds_raw(xg, P, plane)[3], sg / dx)
        zl, zu = chrome_z(x, CFG['gap'])
        zt = np.where(x <= xg[-1], np.minimum(np.interp(x, xg, zg), zu), zt)
    return ai, ao, zb, zt


def quad_round(wa, wz, t):
    """Quarter section (t 0 at the side vertex .. pi/2 at the top vertex) as a rounded corner of radius r = min(wa, wz)
    joined by straight runs: the crown's corner radius is the largest the section allows."""
    r = np.minimum(wa, wz); L1, L2, L3 = wz - r, 0.5 * np.pi * r, wa - r; s = (t / (0.5 * np.pi)) * (L1 + L2 + L3)
    ph = np.clip((s - L1) / np.maximum(L2, 1e-12), 0, 1) * 0.5 * np.pi
    a = np.where(s <= L1, wa, np.where(s <= L1 + L2, wa - r + r * np.cos(ph), wa - r - (s - L1 - L2)))
    z = np.where(s <= L1, s, np.where(s <= L1 + L2, wz - r + r * np.sin(ph), wz))
    return a, z


def ring(ac, wa, zc, wz, n, m, wa_out=None):
    """Section ring: per quadrant (outer-top, outer-bottom, inner-top, inner-bottom) a superellipse of exponent n, or
    with n == 0 a rounded corner (quad_round)."""
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    if wa_out is not None:
        wa = np.where(c > 1e-12, wa_out, wa)
    q = np.where(c >= 0, np.where(s >= 0, n[0], n[1]), np.where(s >= 0, n[2], n[3])).astype(float)
    qs = np.where(q > 0, q, 2.0)
    ra = wa * np.abs(c) ** (2 / qs); rz = wz * np.abs(s) ** (2 / qs)
    if (q == 0).any():
        tq = np.arctan2(np.abs(s), np.abs(c)); a0, z0 = quad_round(wa, wz, tq)
        ra = np.where(q == 0, a0, ra); rz = np.where(q == 0, z0, rz)
    return ac + np.sign(c) * ra, zc + np.sign(s) * rz


def loft(P, G):
    """New left housing (columns x, a, z): vertices, quads/tris, per-face material ('M' matte, 'G' graphite), sharp
    edge rings; G is the (scaled) glass that defines the aft plane."""
    if G is None:
        plane = CFG['scaled_glass_plane']
        c, nrm = np.array(plane['centre']), np.array(plane['normal'])
    else:
        c, nrm = fit_plane(G)
    GL = CFG['glass']
    def xplane(a, z, off):                                      # x on the plane offset `off` along the normal
        return c[0] + (off - nrm[1] * (a - c[1]) - nrm[2] * (z - c[2])) / nrm[0]
    AF = CFG['aft']; xa, tip = CFG['x_a'], P['tip']
    acA = 0.5 * (AF['a_in'] + AF['a_out'] + P['dy_out']); zcA = 0.5 * (AF['z_bot'] + AF['z_top'] + P['dz_top'])
    x_end = xplane(acA, zcA, GL['rim_out'])
    ns, m, n = CFG['stations'], CFG['ring'], P['n']
    u = np.linspace(0, 1, ns + 1)[1:]
    xs = tip + (x_end - tip) * (u ** 1.6)
    ai, ao, zb, zt = bounds(xs, P, None)
    L = CFG['nose_len']; g = np.sqrt(1 - (1 - np.clip((xs - tip) / L, 0, 1)) ** 2)
    ac, wa = 0.5 * (ai + ao), 0.5 * (ao - ai) * g
    zc, wz = 0.5 * (zb + zt), np.maximum(0.5 * (zt - zb), 0) * g
    wa_out = wa
    if join := P.get('aft_join'):
        # Tangent from the start of the full-width section to the forward flank.
        xr, ar, w = xa + .6, AF['a_out'] + P['dy_out'], join['w']
        grid = np.linspace(tip + .5, xa, 4001)
        slopes = (ar - bounds(grid, P)[1]) / (xr - grid)
        k = np.argmin(slopes)
        slope = slopes[k]
        outer = np.where(xs <= grid[k], ao, ar - slope * (xr - xs))
        outer = np.where(xs >= xr - w, ar - slope * np.maximum(xr + w - xs, 0) ** 2 / (4 * w), outer)
        if not join.get('outer_only'):
            # Carry the incoming centre slope to zero without shifting the inner mounting line.
            step = 1e-4
            inner, flank, _, _ = bounds(np.array([xa - step, xa]), P)
            prev, start = (inner + flank) / 2
            gradient = (start - prev) / step
            length = 2 * (acA - start) / gradient
            dx = np.clip(xs - xa, 0, length)
            ac = np.where(xs <= xa, ac, start + gradient * dx * (1 - dx / (2 * length)))
            wa = np.where(xs <= xa, wa, (ac - ai) * g)
        wa_out = (outer - ac) * g
    b = np.clip((xs - (xa - 1.2)) / (x_end - (xa - 1.2)), 0, 1) ** 2
    V, rings = [], []
    for i in range(ns):
        ra, rz = ring(ac[i], wa[i], zc[i], wz[i], n, m, wa_out[i])
        rx = xs[i] + b[i] * (xplane(ra, rz, GL['rim_out']) - xplane(ac[i], zc[i], GL['rim_out']))
        rings.append(len(V)); V.extend(zip(rx, ra, rz))
    lip = GL['lip']
    for off in (GL['rim_out'], GL['recess']):
        ra, rz = ring(ac[-1], wa[-1] - lip, zc[-1], wz[-1] - lip, n, m)
        rings.append(len(V)); V.extend(zip(xplane(ra, rz, off), ra, rz))
    tipc = len(V); V.append((tip, ac[0], zc[0]))
    capc = len(V); V.append((xplane(ac[-1], zc[-1], GL['recess']), ac[-1], zc[-1]))
    F, Mt = [], []
    for j in range(m):
        F.append((tipc, rings[0] + (j + 1) % m, rings[0] + j)); Mt.append('M')
    for r in range(len(rings) - 1):
        for j in range(m):
            j1 = (j + 1) % m
            F.append((rings[r] + j, rings[r] + j1, rings[r + 1] + j1, rings[r + 1] + j))
            Mt.append('G' if r >= ns - 1 else 'M')
    for j in range(m):
        F.append((capc, rings[-1] + j, rings[-1] + (j + 1) % m)); Mt.append('G')
    V = np.array(V)
    sharp = [rings[ns - 1], rings[ns], rings[ns + 1]]
    return V, F, Mt, sharp, rings, m, (ac[-1], wa[-1], zc[-1], wz[-1])


def join_metrics(V):
    """Largest concave and convex turns in plan, and the deepest hollow at the aft join."""
    ns, m = CFG['stations'], CFG['ring']
    grid = V[:ns * m].reshape(ns, m, 3)
    band = grid[55:, np.arange(-19, 25)]
    angle = np.arctan2(np.diff(band[:, :, 1], axis=0), np.diff(band[:, :, 0], axis=0))
    step = np.degrees(np.diff(angle, axis=0))
    x, a = grid[56:68, [0, 6, 12], :2].transpose(2, 0, 1)
    chord = a[0] + (a[-1] - a[0]) * (x - x[0]) / (x[-1] - x[0])
    return float(step.max()), float(-step.min()), float((a - chord).min())


def cmd_aft_join(out):
    sys.path.insert(0, str(HERE))
    from backlight import arr, studio_mask, update_paint

    src = Path(bpy.data.filepath)
    if Path(out).exists() or hashlib.sha256(src.read_bytes()).hexdigest() != 'd56f5783b32921803ad03c17779b10f54f6790d5eca13c572aa24dafde610153':
        raise ValueError('Use Step 219 and a fresh output file')
    obj = bpy.data.objects['mirror']
    me = obj.data
    assert obj.matrix_world.is_identity and not me.has_custom_normals
    shapes = {}
    for tag in ('ctl_s218', 'ctl_outeronly', 'cand'):
        v = loft(CFG['params'][tag], None)[0].astype(np.float32)
        rise, turn, waist = join_metrics(v.astype(float))
        print('G95', tag, 'rise, turn, waist', rise, turn, waist, flush=True)
        if tag == 'ctl_s218':
            assert rise > 2.5 and turn > 4 and waist < -.01
        elif tag == 'ctl_outeronly':
            assert turn > 4
        else:
            assert rise <= 2.5 and turn <= 4 and waist >= -.01
        shapes[tag] = np.vstack((v * [1, -1, 1], v))
    p, q = shapes['ctl_s218'], shapes['cand']
    assert np.array_equal(p, arr(me, 'vertices', 'co', len(me.vertices), k=3))
    moved = np.any(q != p, axis=1)
    r, t = np.divmod(np.arange(len(p)) % (len(p) // 2), CFG['ring'])
    fixed = (r < 51) | (r >= 71) | ((r <= 63) & (t >= 24) & (t <= 72))
    assert not moved[fixed].any() and abs(np.max(q[:, 1]) - 29.8) <= .001
    sharp = arr(me, 'edges', 'use_edge_sharp', len(me.edges), bool)
    edges = arr(me, 'edges', 'vertices', len(me.edges), np.int32, 2)
    assert sharp.sum() == 960 and not moved[edges[sharp]].any()
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int32)
    starts = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int32)
    sizes = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int32)

    def whole_faces(mask):
        return np.repeat(np.logical_or.reduceat(mask, starts), sizes)

    neighbours = lv[whole_faces(moved[lv])]
    paint = whole_faces(np.isin(lv, neighbours))
    me.vertices.foreach_set('co', q.astype(np.float32).ravel())
    me.update()
    update_paint(obj, studio_mask(), paint)
    print('Aft join', moved.sum(), 'vertices, peak mm', np.linalg.norm(q - p, axis=1).max(), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)


def scale_glass(G, P):
    """The glass fills the rim opening (lip + `glass_gap`), as in the rear-left photograph; affine in a and z, so it
    stays a flat plate."""
    AF, GL = CFG['aft'], CFG['glass']; e = GL['lip'] + GL['glass_gap']
    G = G.copy()
    for col, lo, hi in ((1, AF['a_in'] + e, AF['a_out'] + P['dy_out'] - e), (2, AF['z_bot'] + e, AF['z_top'] + P['dz_top'] - e)):
        g0, g1 = G[:, col].min(), G[:, col].max(); G[:, col] = lo + (G[:, col] - g0) * (hi - lo) / (g1 - g0)
    return G


def clip_glass(G, sec, n):
    """Keep the glass inside the rim opening when the section is crowned: any vertex outside the lip ring (inset `lip`
    + `glass_gap`) is pulled radially onto it in (a, z); x follows the glass plane, so the plate stays flat and keeps
    its thickness."""
    GL = CFG['glass']; e = GL['lip'] + GL['glass_gap']; ac, wa, zc, wz = sec
    ra, rz = ring(ac, wa - e, zc, wz - e, n, 4096); thb = np.arctan2(rz - zc, ra - ac); rb = np.hypot(ra - ac, rz - zc)
    o = np.argsort(thb); thb, rb = thb[o], rb[o]
    c, nrm = fit_plane(G); G = G.copy()
    th = np.arctan2(G[:, 2] - zc, G[:, 1] - ac); r = np.hypot(G[:, 1] - ac, G[:, 2] - zc)
    rmax = np.interp(th, thb, rb, period=2 * np.pi); k = np.where(r > rmax, rmax / np.maximum(r, 1e-9), 1.0)
    a2, z2 = ac + (G[:, 1] - ac) * k, zc + (G[:, 2] - zc) * k
    G[:, 0] -= (nrm[1] * (a2 - G[:, 1]) + nrm[2] * (z2 - G[:, 2])) / nrm[0]
    G[:, 1], G[:, 2] = a2, z2
    return G, int((k < 1).sum())


def cmd_build(out, variant):
    import bmesh
    P = dict(CFG['params'][variant])
    oh, og = bpy.data.objects['mirror'], bpy.data.objects['mirror_glass']
    mats = [m.name if m else '' for m in oh.data.materials]
    iM = next(i for i, nm in enumerate(mats) if nm.startswith('Matte')); iG = next(i for i, nm in enumerate(mats) if nm.startswith('Graphite'))
    WG, MG = wv(og); MH = np.array(oh.matrix_world)
    allV, allF, allM, allS, rep = [], [], [], [], {}
    for s in (-1, 1):
        ig = np.where(np.sign(WG[:, 1]) == s)[0]
        G = np.c_[WG[ig, 0], s * WG[ig, 1], WG[ig, 2]]; G2 = scale_glass(G, P)
        V, F, Mt, sharp, rings, m, sec = loft(P, G2)
        G2, nclip = clip_glass(G2, sec, P['n'])
        WG[ig] = np.c_[G2[:, 0], s * G2[:, 1], G2[:, 2]]
        o0 = len(allV); allV.extend(np.c_[V[:, 0], s * V[:, 1], V[:, 2]].tolist())
        for f in F:
            allF.append(tuple(i + o0 for i in (f if s < 0 else f[::-1])))
        allM.extend(Mt); allS.append([(o0 + r, m) for r in sharp])
        rep['L' if s < 0 else 'R'] = {'tip_x': float(V[:, 0].min()), 'a_out_max': float(V[:, 1].max()),
                                       'z_top': float(V[:, 2].max()), 'z_bot': float(V[:, 2].min()), 'verts': len(V),
                                       'glass_clipped': nclip}
    setv(og, WG, MG)
    Mi = np.linalg.inv(MH); LV = np.array(allV) @ Mi[:3, :3].T + Mi[:3, 3]
    me = oh.data; bm = bmesh.new()
    vs = [bm.verts.new(tuple(v)) for v in LV]; bm.verts.ensure_lookup_table()
    for f, mt in zip(allF, allM):
        fa = bm.faces.new([vs[i] for i in f]); fa.material_index = iG if mt == 'G' else iM; fa.smooth = mt == 'M'
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sharpset = set()
    for side in allS:
        for r0, m in side:
            sharpset.update(range(r0, r0 + m))
    bm.edges.ensure_lookup_table()
    sharp_edges = [e.index for e in bm.edges if e.verts[0].index in sharpset and e.verts[1].index in sharpset]
    bm.to_mesh(me); bm.free()
    attr = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
    vals = [False] * len(me.edges)
    for i in sharp_edges: vals[i] = True
    attr.data.foreach_set('value', vals); me.update()
    if P.get('probe_stalk'):
        o = bpy.data.objects['mirror_neck']; W, M = wv(o); zc = 0.5 * (W[:, 2].min() + W[:, 2].max())
        W[:, 2] = zc + (W[:, 2] - zc) * P['probe_stalk'] / (W[:, 2].max() - W[:, 2].min()); setv(o, W, M)
    if P.get('probe_sail'):
        o = bpy.data.objects['sail_base']; W, M = wv(o); W[:, 0] += P['probe_sail']; setv(o, W, M)
    print('MIRRORFORM', variant, json.dumps(rep), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()))



# ---------------------------------------------------------------- measurement (G-M4g crown, G-M5 print, G-M6 hashes)
def slice_segs(V, T, axis, val):
    """Segments where the plane coordinate[axis] == val cuts the triangles T of V (returns k x 2 x 3)."""
    D = (V[:, axis] - val)[T]
    s = np.sign(D); cut = ~((s >= 0).all(1) | (s <= 0).all(1)); T, D = T[cut], D[cut]
    P = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = D[:, i], D[:, j]; m = (a * b) < 0
        t = np.where(m, a / np.where(m, a - b, 1), 0)
        P.append((V[T[:, i]] + (V[T[:, j]] - V[T[:, i]]) * t[:, None], m))
    out = []
    for k in range(len(T)):
        pts = [p[k] for p, m in P if m[k]]
        if len(pts) == 2: out.append(pts)
    return np.array(out).reshape(-1, 2, 3)


def contour(seg2, nang=1440, ds=0.02):
    """Outer contour of 2-D segments, CCW, by the farthest hit of rays from the centroid; resampled every ds mm."""
    c = seg2.reshape(-1, 2).mean(0); p, e = seg2[:, 0] - c, seg2[:, 1] - seg2[:, 0]
    th = np.linspace(0, 2 * np.pi, nang, endpoint=False); dv = np.c_[np.cos(th), np.sin(th)]
    den = dv[:, None, 0] * e[None, :, 1] - dv[:, None, 1] * e[None, :, 0]
    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    sr = (p[None, :, 0] * e[None, :, 1] - p[None, :, 1] * e[None, :, 0]) / den
    tt = (p[None, :, 0] * dv[:, None, 1] - p[None, :, 1] * dv[:, None, 0]) / den
    sr = np.where((tt >= 0) & (tt <= 1) & (sr > 0), sr, -1); r = sr.max(1); ok = r > 0
    C = c + dv[ok] * r[ok, None]; C = np.r_[C, C[:1]]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    u = np.arange(0, L[-1], ds)
    return np.c_[np.interp(u, L, C[:, 0]), np.interp(u, L, C[:, 1])], c


def radii(C, w=0.2, ds=0.02):
    """Windowed radius of curvature (circle through s-w, s, s+w) and outward unit normal at each sample of a closed
    CCW contour."""
    k = max(1, int(round(w / ds))); A, B, Cc = np.roll(C, k, 0), C, np.roll(C, -k, 0)
    a, b, c = (np.linalg.norm(x, axis=1) for x in (B - A, Cc - B, Cc - A))
    cr = np.abs((B - A)[:, 0] * (Cc - A)[:, 1] - (B - A)[:, 1] * (Cc - A)[:, 0])
    R = np.where(cr > 1e-12, a * b * c / (2 * np.maximum(cr, 1e-12)), np.inf)
    t = Cc - A; t /= np.linalg.norm(t, axis=1)[:, None]
    return R, np.c_[t[:, 1], -t[:, 0]]


def longest_run(mask, ds=0.02):
    best = cur = 0
    for v in np.r_[mask, mask]:
        cur = cur + 1 if v else 0; best = max(best, cur)
    return min(best, len(mask)) * ds


def crown_metrics(V, T):
    """G-M4g on the left housing (a = -y): at 25/50/75 % of its length, the widest flat span (windowed radius > 10 mm)
    across the top (normal within 45 deg of up) and the smallest top-to-outer roll radius (normal 10..80 deg from
    outboard toward up); in the vertical x-z section through the 50 % station's centre, the smallest top-front roll
    radius (normal 8..35 deg from up toward forward: the turn from the top onto the frame-corner diagonal, before the
    wedge tip)."""
    G = CFG['gate']; x0, x1 = V[:, 0].min(), V[:, 0].max(); res = {'x0': float(x0), 'x1': float(x1), 'stations': []}
    for f in G['crown_at']:
        xs = x0 + f * (x1 - x0); sg = slice_segs(V, T, 0, xs)[:, :, 1:]
        C, c = contour(sg); R, N = radii(C); ph = np.degrees(np.arctan2(N[:, 1], N[:, 0]))
        top = (ph >= 45) & (ph <= 135)
        flat = longest_run(top & (R > G['flat_R']))
        rr = R[(ph >= 10) & (ph <= 80)]
        res['stations'].append({'f': f, 'x': float(xs), 'flat_mm': flat, 'R_top_out': float(rr.min()) if len(rr) else None,
                                'z_top': float(C[:, 1].max())})
        if f == 0.5: amid = float(c[0])
    sg = slice_segs(V, T, 1, amid)[:, :, [0, 2]]
    C, c = contour(sg); R, N = radii(C); ps = np.degrees(np.arctan2(-N[:, 0], N[:, 1]))
    rr = R[(ps >= 8) & (ps <= 35) & (N[:, 1] > 0)]
    res['R_top_front'] = float(rr.min()) if len(rr) else None; res['a_mid'] = amid
    return res


def obj_world(name, side=-1):
    o = bpy.data.objects[name]; dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    me.calc_loop_triangles(); M = np.array(o.matrix_world)
    V = np.array([tuple(v.co) for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
    T = np.array([tuple(t.vertices) for t in me.loop_triangles])
    oe.to_mesh_clear()
    if side:
        keep = (np.sign(V[T, 1]) == side).all(1); T = T[keep]
    V = V * np.array([1, -1 if side == -1 else 1, 1])
    if side:
        u, inv = np.unique(T, return_inverse=True); V, T = V[u], inv.reshape(T.shape)
    return V, T


def cmd_measure(out):
    import bmesh
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    V, T = obj_world('mirror'); rep = {'crown': crown_metrics(V, T)}
    rep['tip_x'] = float(V[:, 0].min()); rep['z_top'] = float(V[:, 2].max()); rep['z_bot'] = float(V[:, 2].min())
    rep['a_out'] = float(V[:, 1].max())
    xs = np.arange(V[:, 0].min() + 0.05, V[:, 0].max() - 0.3, 0.05); th = []
    for x in xs:
        sg = slice_segs(V, T, 0, x)
        if len(sg) == 0: continue
        P = sg.reshape(-1, 3); th.append((float(x), float(np.ptp(P[:, 1])), float(np.ptp(P[:, 2]))))
    th = np.array(th); thick = np.minimum(th[:, 1], th[:, 2]); ok = thick >= CFG['gate']['wall_min']
    rep['wall'] = {'x_first_ge_min': float(th[ok, 0].min()), 'min_aft_of_that': float(thick[th[:, 0] >= th[ok, 0].min()].min()),
                   'tip_x': float(V[:, 0].min())}
    Nv, Nt = obj_world('mirror_neck'); am = 0.5 * (Nv[:, 1].min() + Nv[:, 1].max())
    sg = slice_segs(Nv, Nt, 1, am).reshape(-1, 3)                  # the stalk spans door -> housing along y
    sec = [float(np.ptp(sg[:, 0])), float(np.ptp(sg[:, 2]))] if len(sg) else [0.0, 0.0]
    hz = V[:, 2].min()
    rep['stalk'] = {'section_xz': sec, 'a_mid': float(am), 'neck_z_top': float(Nv[:, 2].max()), 'housing_z_bot': float(hz),
                    'reaches_housing': bool(Nv[:, 2].max() >= hz)}
    man = {}
    for nm in ('mirror', 'mirror_glass'):
        bm = bmesh.new(); bm.from_mesh(bpy.data.objects[nm].data)
        man[nm] = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    rep['nonmanifold'] = man
    o = bpy.data.objects['mirror']; dg = bpy.context.evaluated_depsgraph_get()
    me = o.data; M = o.matrix_world; down = 0.0; unsup = 0.0
    for p in me.polygons:
        nw = (M.to_3x3() @ p.normal).normalized(); c = M @ p.center
        if c.y > 0 or nw.z > -np.cos(np.radians(30)): continue
        down += p.area
        hit = bpy.context.scene.ray_cast(dg, c + Vector((0, 0, -0.02)), Vector((0, 0, -1)), distance=CFG['gate']['support_gap'])
        if not hit[0] or hit[4].name == 'mirror': unsup += p.area
    rep['down_area'] = down; rep['down_unsupported'] = unsup
    H = obj_world('mirror')[0]; Hw = H * np.array([1, -1, 1]); cl = {}
    for nm in CFG['clear_to']:
        ob = bpy.data.objects.get(nm)
        if not ob: continue
        t = BVHTree.FromObject(ob, dg); Mi = ob.matrix_world.inverted()
        cl[nm] = float(min(t.find_nearest(Mi @ Vector(tuple(p)))[3] for p in Hw[::2]))
    rep['clearance'] = cl
    hs = {}
    for ob in sorted(bpy.data.objects, key=lambda o: o.name):
        nm = ob.name
        if ob.type != 'MESH' or nm in ('mirror', 'mirror_glass'): continue
        W, _ = wv(ob)
        hs[nm] = hashlib.sha256(np.round(W, 5).tobytes()).hexdigest()[:16]
    rep['hash'] = hs
    Path(out).write_text(json.dumps(rep, indent=1)); print('MEASURE', json.dumps(rep), flush=True)


def cmd_render(outdir, views=('photo-side', 'photo-front', 'photo-rear-left-2')):
    """Registered cameras, the model's own look (Workbench STUDIO paint.sl, TEXTURE, AA16) to DIR/look-VIEW.png, a
    flat mask (mirror 255, mirror_glass 128, rest 0, occlusion kept) to DIR/mask-VIEW.png, and the same mask with only the
    housing's top faces (world normal z >= top_nz) to DIR/top-VIEW.png. Nothing is saved."""
    cams = REF / 'cameras'; outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    for mk in list(sc.timeline_markers): sc.timeline_markers.remove(mk)
    sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'; sc.view_settings.view_transform = 'Standard'
    sh = sc.display.shading; cols = {o.name: tuple(o.color) for o in sc.objects}
    import bmesh
    oh = bpy.data.objects['mirror']; me_full = oh.data; me_top = me_full.copy(); bm = bmesh.new(); bm.from_mesh(me_top)
    R3 = oh.matrix_world.to_3x3()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (R3 @ f.normal).normalized().z < CFG['gate']['top_nz']], context='FACES')
    bm.to_mesh(me_top); bm.free()
    for name in views:
        d = json.loads((cams / (name + '.json')).read_text())
        cd = bpy.data.cameras.new('mf-' + name); co = bpy.data.objects.new('mf-' + name, cd); sc.collection.objects.link(co)
        co.location = d['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = d['rotation_quat_wxyz']
        cd.lens = d.get('lens_mm') or 50; cd.sensor_width = d.get('sensor_width_mm') or 36
        cd.sensor_fit = d.get('sensor_fit') or 'HORIZONTAL'; cd.shift_x = d.get('shift_x') or 0; cd.shift_y = d.get('shift_y') or 0
        cd.clip_start = 10.0; cd.clip_end = 3000
        sc.camera = co; sc.render.resolution_x = d['width']; sc.render.resolution_y = d['height']
        for mode in ('look', 'mask', 'top'):
            sc.render.engine = 'BLENDER_WORKBENCH'
            if mode == 'look':
                sc.display.render_aa = '16'; sh.light = 'STUDIO'; sh.studio_light = 'paint.sl'
                sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = True
                sh.background_type = 'WORLD'; sh.color_type = 'TEXTURE'
                for o in sc.objects: o.color = cols.get(o.name, tuple(o.color))
            else:
                oh.data = me_top if mode == 'top' else me_full
                sc.display.render_aa = '8'; sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.background_type = 'VIEWPORT'
                sh.background_color = (0, 0, 0); sh.show_specular_highlight = False; sh.show_object_outline = False
                for o in sc.objects:
                    o.color = (1, 1, 1, 1) if o.name == 'mirror' else ((0.5, 0.5, 0.5, 1) if o.name == 'mirror_glass' else (0, 0, 0, 1))
            sc.render.filepath = str(outdir / ('%s-%s.png' % (mode, name))); bpy.ops.render.render(write_still=True)
        oh.data = me_full
        print('MF_RENDER', name, flush=True)


# ---------------------------------------------------------------- gates (plain python3 with numpy, scipy, PIL)
def _lstar(a):
    c = a / 255.0; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    Y = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    return np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)


def _mask(d, view):
    from PIL import Image
    from scipy import ndimage
    m = np.asarray(Image.open(Path(d) / ('mask-%s.png' % view)).convert('L')); anyp = m > 60
    lab, _ = ndimage.label(anyp); sz = np.bincount(lab.ravel()); sz[0] = 0; big = lab == np.argmax(sz)
    return big, (m > 200) & big


def top_band(d, view, photos):
    """The housing's top (faces within 45 deg of up, as rendered in top-VIEW.png and visible in the housing mask) minus
    the rest of the housing, CIE L*, on the render and, through the same masks, on the photo."""
    from PIL import Image
    from scipy import ndimage
    big, hous = _mask(d, view); hous = ndimage.binary_erosion(hous, iterations=2)
    top = (np.asarray(Image.open(Path(d) / ('top-%s.png' % view)).convert('L')) > 200) & hous
    top = ndimage.binary_erosion(top, iterations=1); rest = hous & ~ndimage.binary_dilation(top, iterations=2)
    r = _lstar(np.asarray(Image.open(Path(d) / ('look-%s.png' % view)).convert('RGB')).astype(float))
    ph = Image.open(photos / CFG['gate']['photo_files'][view]).convert('RGB').resize(big.shape[::-1])
    p = _lstar(np.asarray(ph).astype(float))
    return float(r[top].mean() - r[rest].mean()), float(p[top].mean() - p[rest].mean()), int(top.sum())


def evaluate(d, meas, photos):
    G = CFG['gate']; out = {}
    big, _ = _mask(d, 'photo-side'); u = np.nonzero(big.any(0))[0]
    lo, hi = G['photo_tip_u']; tu = int(u.min()); e = max(lo - tu, tu - hi, 0) / G['px_mm']['photo-side']
    out['G-M1'] = (e <= G['tip_tol_mm'], 'tip u %d (photo %d..%d) off %.2f mm' % (tu, lo, hi, e))
    big, _ = _mask(d, 'photo-front'); v, u = np.nonzero(big); pf = G['px_mm']['photo-front']; T = G['front_near']
    vals = {'top': (int(v.min()), T['top'], pf[1]), 'bottom': (int(v.max()), T['bottom'], pf[1]), 'outer': (int(u.min()), T['outer'], pf[0])}
    oks, txt = [], []
    for k, (val, (a, b), sc) in vals.items():
        e = max(a - val, val - b, 0) / sc; oks.append(e <= G['front_tol_mm']); txt.append('%s %d (photo %d..%d) %.2f mm' % (k, val, a, b, e))
    out["G-M2'"] = (all(oks), '; '.join(txt))
    big, _ = _mask(d, 'photo-rear-left-2'); u = np.nonzero(big.any(0))[0]; w = int(u.max() - u.min())
    out["G-M3'"] = (w >= G['rl2_width_min_px'], 'width %d px (>= %d)' % (w, G['rl2_width_min_px']))
    if photos is not None:
        tb = {vw: top_band(d, vw, photos) for vw in ('photo-side', 'photo-front')}
        out['G-M4'] = (all(abs(m) <= G['band_tol_L'] for m, _, _ in tb.values()),
                       '; '.join('%s top-housing %+.1f L over %d px (photo %+.1f)' % (vw, m, n, p) for vw, (m, p, n) in tb.items()))
    c = meas['crown']; st = c['stations']
    ok = all(x['flat_mm'] <= G['flat_max'] and x['R_top_out'] >= G['R_top_out_min'] for x in st) and c['R_top_front'] >= G['R_top_front_min']
    out['G-M4g'] = (ok, 'flat %s mm, R top-outer %s, R top-front %.2f' % ('/'.join('%.2f' % x['flat_mm'] for x in st),
                                                                       '/'.join('%.2f' % x['R_top_out'] for x in st), c['R_top_front']))
    return out


def print_checks(meas, base):
    G = CFG['gate']; out = {}
    w = meas['wall']; sx, sz = meas['stalk']['section_xz']; cl = meas['clearance']
    fused = cl.get('dlo_chrome', 9) <= CFG['gap']
    new_down = meas['down_unsupported'] - base['down_unsupported']
    ok = (w['min_aft_of_that'] >= G['wall_min'] and fused and max(sx, sz) >= G['stalk_min'][0] and min(sx, sz) >= G['stalk_min'][1]
          and not any(meas['nonmanifold'].values()) and cl.get('body', 0) >= G['door_clear_min'] and new_down <= G['new_down_max'])
    out['G-M5'] = (ok, 'wall %.2f aft of x %.2f (tip sliver on the frame, gap %.3f); stalk %.2f x %.2f; non-manifold %s; '
                       'body clearance %.2f (no door object in the file); new down-facing (>60 deg) unsupported %+.1f mm2 vs base' % (
                       w['min_aft_of_that'], w['x_first_ge_min'], cl.get('dlo_chrome', 9), sx, sz, meas['nonmanifold'],
                       cl.get('body', 0), new_down))
    diff = sorted(k for k in set(meas['hash']) | set(base['hash']) if meas['hash'].get(k) != base['hash'].get(k))
    out['G-M6'] = (not diff, 'objects changed outside the write set: %s' % (diff or 'none'))
    return out


def cmd_gates(d, cand, base, ctls):
    """python3 mirrorform.py gates DIR CAND BASE CTL...: DIR holds TAG/ (render) and meas_TAG.json for every tag."""
    import os
    d = Path(d); photos = Path(os.environ.get('ANTARES_PHOTOS', HERE.parent / 'agents' / 'ref' / 'photos'))
    if not (photos / CFG['gate']['photo_files']['photo-side']).exists(): photos = None
    M = {t: json.loads((d / ('meas_%s.json' % t)).read_text()) for t in [cand, base] + ctls}
    def all_gates(t):
        r = evaluate(d / t, M[t], photos) if (d / t).exists() else {}
        r.update(print_checks(M[t], M[base])); return r
    res = {t: all_gates(t) for t in [cand, base] + ctls}
    must_fail = CFG['gate']['controls']; lines = []; good = True
    for g in sorted(res[cand]):
        ok, txt = res[cand][g]; good &= ok; lines.append('%s %s %s: %s' % (g, 'PASS' if ok else 'FAIL', cand, txt))
        for t in [base] + ctls:
            if g not in res[t] or t not in must_fail.get(g, []): continue
            okc, txtc = res[t][g]; good &= not okc
            lines.append('    control %s must FAIL: %s  (%s)' % (t, 'FAILS ok' if not okc else 'PASSES - control broken', txtc))
    lines.append('MIRRORFORM GATES %s: %s' % (cand, 'ALL PASS' if good else 'NOT ALL PASS'))
    print('\n'.join(lines))
    (d / ('GATES_%s.txt' % cand)).write_text('\n'.join(lines) + '\n')
    return good

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    cmd = argv[0]
    if cmd == 'build':
        cmd_build(argv[1], argv[2] if len(argv) > 2 else 'cand')
    elif cmd == 'aft-join':
        cmd_aft_join(argv[1])
    elif cmd == 'measure':
        cmd_measure(argv[1])
    elif cmd == 'gates':
        sys.exit(0 if cmd_gates(argv[1], argv[2], argv[3], argv[4:]) else 1)
    elif cmd == 'render':
        cmd_render(argv[1], *([argv[2].split(',')] if len(argv) > 2 else []))
    else:
        raise SystemExit('unknown command ' + cmd)
