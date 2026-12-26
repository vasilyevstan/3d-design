"""R52-05 A-pillar seal turn and roof silhouette kink.  Two flags, each ships on its own; cand = sil + arc.

    Blender -b Exterior-study.blend --python-exit-code 1 -P apillar.py -- build OUT.blend MODE

MODE: base | sil | arc | cand | ctl_slit | ctl_see | ctl_out | ctl_open | ctl_spike

sil: the body crest crease of each A-pillar (the outer Seal|Matte edge that is the silhouette at marker 7) has a
0.25 mm ridge where its run along the windscreen normal n jumps 14 deg (x = -18, the row-96 facet).  The crest's n is
re-fitted over the vendored span by a cubic Hermite that keeps position and slope at both ends; every body vertex
moves along n by that correction times a smoothstep of its distance from the crest (full to D_FULL, none past
D_ZERO), so the pillar's outer face and seal flank follow and nothing else moves.

arc: at the pillar-to-header turn the glass, seal tube, body seal flank and crest all turn on a ~0.5 mm mitred corner
(the row-43 silhouette kink and the stepped seal boundary at marker 7).  Per listed object, in the windscreen-corner
frame (n kept, so the parts move together and no slit opens):
  1. warp: skew corner coordinates round the square corner of the two edge tangents to radius R (arc_warp);
  2. remap: every point at signed distance c from the measured glass edge G goes to T(s) + c * nT(s), T being G
     Gaussian-smoothed inside the turn WINDOW (arc_map);
  3. glass snap: vertices used only by glass faces go back onto the original glass sheet along n, same-side faces
     only, at most SNAP_MAX (the glass is double-faced; a longer ray lands on the other face);
  4. fillet: the 3D crest ridge polyline is smoothed at the roof corner and its shift spread to the body by distance.
REFINE (subdivide + grid fill at the corner) is off: its thin faces fold under the warp.  y > 0 is the mirror image.

Gates (all measured from the loaded file): silhouette (m7 slope change per 10 px window over the turn rows, and the
rest rows not worse than base), seal_facet (m7 glass/seal boundary facet step), radius (glass-edge circle fit, ortho
along -n), outside_zero, topology, overlaps (self-intersections near the corner), background (see-through), slit
(Step 134's roof-edge glass islands).  Controls: ctl_slit (Step 134's 14 tub faces back to glass), ctl_see (tub
hidden), ctl_out (a far body vertex nudged), ctl_open (a corner face deleted), ctl_spike (corner vertex 2 mm in).

Data: ../agents/ref/apillar.json.  Writes OUT.blend and OUT.gates.json.  Gates listed under `known_fail` in the json
(seal_facet, REVIEW.md Step 142) still print FAIL but do not set the exit code.
Ship modes exit non-zero if any gate fails; controls exit non-zero if their target gate passes.
"""
import bpy, json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

REF = Path(__file__).resolve().parent.parent / 'agents' / 'ref'
CFG = json.loads((REF / 'apillar.json').read_text())
CAMS = REF / 'cameras'
FR = CFG['frame']; O_ = np.array(FR['O']); U_ = np.array(FR['u']); V_ = np.array(FR['v']); N_ = np.array(FR['n'])
ZN = CFG['zone']; SL = CFG['sil']; AR = CFG['arc']


def smooth(t):
    t = np.clip(t, 0.0, 1.0); return t * t * (3 - 2 * t)


def in_zone(co, pad=0.0):
    return ((co[:, 0] >= ZN['x'][0] - pad) & (co[:, 0] <= ZN['x'][1] + pad) & (np.abs(co[:, 1]) >= ZN['y_abs'][0] - pad) &
            (np.abs(co[:, 1]) <= ZN['y_abs'][1] + pad) & (co[:, 2] >= ZN['z'][0] - pad) & (co[:, 2] <= ZN['z'][1] + pad))


def far(co):
    """mirror y > 0 onto the measured far side; returns the folded points and the sign"""
    s = np.where(co[:, 1] > 0, -1.0, 1.0); f = co.copy(); f[:, 1] *= s; return f, s


def uvn(p):
    q = p - O_; return q @ U_, q @ V_, q @ N_


def crest_target():
    """dense crest samples (3D) with their n-correction"""
    P = np.array(SL['crest']); _, v, n = uvn(P); o = np.argsort(v); P, v, n = P[o], v[o], n[o]
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); t = np.r_[0, np.cumsum(seg)]
    ts = np.arange(0, t[-1], 0.01); D = np.c_[[np.interp(ts, t, P[:, k]) for k in range(3)]].T
    _, vs, ns = uvn(D); a, b = SL['v_span']; L = b - a
    f = lambda x: np.interp(x, v, n)
    na, nb = f(a), f(b); sa = (f(a) - f(a - 0.5)) / 0.5; sb = (f(b + 0.5) - f(b)) / 0.5
    x = (vs - a) / L
    H = (2 * x**3 - 3 * x**2 + 1) * na + (x**3 - 2 * x**2 + x) * L * sa + (-2 * x**3 + 3 * x**2) * nb + (x**3 - x**2) * L * sb
    dn = np.where((vs >= a) & (vs <= b), H - ns, 0.0)
    return D, dn


def sil_disp(co, frac=1.0):
    """displacement for body vertices (world)"""
    from mathutils.kdtree import KDTree
    D, dn = crest_target(); f, s = far(co); out = np.zeros_like(co)
    z = in_zone(co)
    if not z.any(): return out
    kd = KDTree(len(D))
    for i, p in enumerate(D): kd.insert(p, i)
    kd.balance(); r = [kd.find(p) for p in f[z]]
    d = np.array([x[2] for x in r]); k = np.array([x[1] for x in r]); w = 1 - smooth((d - SL['d_full']) / (SL['d_zero'] - SL['d_full']))
    m = frac * (w * dn[k])[:, None] * N_[None, :]; m[:, 1] *= s[z]; out[z] = m
    return out


def arc_warp(co, R, frac=1.0):
    """corner warp in the windscreen-corner frame: skew corner coordinates (alpha down the pillar edge EA, beta along
    the header edge EB from the sharp corner C of the two local edge tangents); p = (R' - alpha, R' - beta) becomes
    p * |p|_K / |p|_2 in the corner quadrant (offset curves of the square corner -> round ones), identity on both edge
    lines; full weight to |p|_K = R' + D_IN outside the glass, none past R' + D_OUT, and along n past N_FULL..N_ZERO"""
    W_ = CFG['warp']; out = np.zeros_like(co); z = in_zone(co)
    if not z.any(): return out
    f, sg = far(co[z]); u, v, n = uvn(f)
    C = np.array(W_['corner_uv']); ea = np.array(W_['ea']); eb = np.array(W_['eb']); M = np.c_[ea, eb]
    ab = np.linalg.solve(M, np.c_[u - C[0], v - C[1]].T).T
    Rp = R / math.sqrt(1 - (ea @ eb) ** 2)
    p = Rp - ab; q = (p[:, 0] > 0) & (p[:, 1] > 0); K = W_['k']
    pk = np.zeros(len(p)); e = np.hypot(p[:, 0], p[:, 1])
    pk[q] = (p[q, 0] ** K + p[q, 1] ** K) ** (1.0 / K)
    sc = np.ones(len(p)); ok = q & (e > 1e-9); sc[ok] = pk[ok] / e[ok]
    w = 1 - smooth((pk - Rp - W_['d_in']) / (W_['d_out'] - W_['d_in']))
    nf, nz = W_['n_full'], W_['n_zero']
    w *= np.where(n < nf[0], 1 - smooth((nf[0] - n) / (nf[0] - nz[0])), np.where(n > nf[1], 1 - smooth((n - nf[1]) / (nz[1] - nf[1])), 1.0))
    w = np.where(q, w * frac, 0.0)
    dab = p * (w * (1 - sc))[:, None]  # alpha' - alpha, beta' - beta
    duv = dab @ M.T
    d3 = duv[:, :1] * U_[None, :] + duv[:, 1:] * V_[None, :]; d3[:, 1] *= sg
    out[z] = d3; return out


def gsmooth(x, sig, ds):
    h = int(4 * sig / ds); t = np.arange(-h, h + 1) * ds; w = np.exp(-t * t / 2 / sig / sig); w /= w.sum()
    xp = np.r_[2 * x[0] - x[h:0:-1], x, 2 * x[-1] - x[-2:-h - 2:-1]]  # odd reflection keeps the ends straight
    return np.convolve(xp, w, 'valid')


def edge_curves(sig=None):
    """glass-edge curve G (uv, measured) and its target T: G smoothed with a Gaussian of SIGMA (arc length) inside
    the turn window [s0, s1], blended back to G over RAMP at both ends; plus unit normals pointing out of the glass"""
    G = np.array(AR['edge_uv'])
    if CFG['warp'].get('on'):  # the edge as the warp leaves it
        P3 = O_ + G[:, :1] * U_ + G[:, 1:] * V_; P3 = P3 + arc_warp(P3, CFG['warp']['radius'])
        G = np.c_[(P3 - O_) @ U_, (P3 - O_) @ V_]
    d = np.hypot(*np.diff(G, axis=0).T); s = np.r_[0, np.cumsum(d)]
    ds = AR['ds']; ss = np.arange(0, s[-1], ds); G = np.c_[np.interp(ss, s, G[:, 0]), np.interp(ss, s, G[:, 1])]
    sm = np.c_[gsmooth(G[:, 0], sig or AR['sigma'], ds), gsmooth(G[:, 1], sig or AR['sigma'], ds)]
    s0, s1 = AR['window']; r = AR['ramp']
    b = smooth((ss - s0 + r) / r) * smooth((s1 + r - ss) / r)
    T = G + b[:, None] * (sm - G)

    def normals(P):
        t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
        return np.c_[t[:, 1], -t[:, 0]]  # the glass is on the left walking header -> pillar
    return ss, G, T, normals(G), normals(T), b


def radius_min(P, ds, win):
    """smallest circle-fit radius over windows of WIN mm along a polyline sampled every DS"""
    h = max(2, int(win / ds / 2)); best = np.inf
    for i in range(h, len(P) - h):
        x, y = P[i - h:i + h + 1].T; A = np.c_[2 * x, 2 * y, np.ones_like(x)]
        c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; best = min(best, math.sqrt(c[2] + c[0] ** 2 + c[1] ** 2))
    return best


def arc_map(co, frac=1.0, sig=None):
    """offset-coordinate remap in the windscreen-corner frame: a point at signed distance c from the measured glass
    edge G (nearest point s) goes to T(s) + c * nT(s); full weight for -C_IN <= c <= D_IN, fading to none at
    -C_ZERO and D_OUT, and along n past N_FULL..N_ZERO.  n is kept."""
    out = np.zeros_like(co); z = in_zone(co)
    if not z.any(): return out
    f, sg = far(co[z]); u, v, n = uvn(f); X = np.c_[u, v]
    ss, G, T, nG, nT, b = edge_curves(sig)
    lo, hi = 0, len(G)
    A = G[lo:hi - 1]; B = G[lo + 1:hi]; AB = B - A; L2 = (AB ** 2).sum(1)
    best = np.full(len(X), np.inf); seg = np.zeros(len(X), int); tt = np.zeros(len(X))
    for k in range(len(A)):
        t = np.clip(((X - A[k]) @ AB[k]) / L2[k], 0, 1); d = np.linalg.norm(X - (A[k] + t[:, None] * AB[k]), axis=1)
        m = d < best; best[m] = d[m]; seg[m] = k; tt[m] = t[m]
    i0 = lo + seg; w0 = 1 - tt
    P = w0[:, None] * G[i0] + tt[:, None] * G[i0 + 1]
    nP = w0[:, None] * nG[i0] + tt[:, None] * nG[i0 + 1]; nP /= np.linalg.norm(nP, axis=1)[:, None]
    c = ((X - P) * nP).sum(1)
    Q = w0[:, None] * T[i0] + tt[:, None] * T[i0 + 1]
    nQ = w0[:, None] * nT[i0] + tt[:, None] * nT[i0 + 1]; nQ /= np.linalg.norm(nQ, axis=1)[:, None]
    disp = (Q - P) + c[:, None] * (nQ - nP)  # the remap of the offset coordinates; tangential residue kept
    w = np.where(c >= 0, 1 - smooth((c - AR['d_in']) / (AR['d_out'] - AR['d_in'])),
                 1 - smooth((-c - AR['c_in']) / (AR['c_zero'] - AR['c_in'])))
    nf, nz = AR['n_full'], AR['n_zero']
    w *= np.where(n < nf[0], 1 - smooth((nf[0] - n) / (nf[0] - nz[0])), np.where(n > nf[1], 1 - smooth((n - nf[1]) / (nz[1] - nf[1])), 1.0))
    w *= frac
    d3 = (w * disp[:, 0])[:, None] * U_[None, :] + (w * disp[:, 1])[:, None] * V_[None, :]; d3[:, 1] *= sg
    out[z] = d3; return out


def verts(me):
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def apply(obj, disp_fn):
    me = obj.data; mw = np.array(obj.matrix_world); co = verts(me) @ mw[:3, :3].T + mw[:3, 3]
    d = disp_fn(co)
    if not np.abs(d).any(): return 0, 0.0
    new = (co + d - mw[:3, 3]) @ np.linalg.inv(mw[:3, :3]).T
    me.vertices.foreach_set('co', new.astype(np.float32).ravel()); me.update()
    return int((np.abs(d).max(axis=1) > 0).sum()), float(np.linalg.norm(d, axis=1).max())


def fillet_disp(co, frac=1.0, R=None):
    """displacement rounding the 3D ridge polyline (pillar crest -> header crest) at the roof corner: the ridge is first
    carried through sil and the arc warp, resampled, Gaussian-smoothed (SIGMA, arc length) inside a window round the
    corner vertex with RAMP blends; every vertex takes its nearest ridge sample's shift times a smoothstep of its
    distance from the ridge (full to D_FULL, none past D_ZERO)"""
    from mathutils.kdtree import KDTree
    FL = CFG['fillet']; P = np.array(FL['ridge'])
    P = P + sil_disp(P, frac)
    if R is not None:
        if CFG['warp'].get('on'): P = P + arc_warp(P, CFG['warp']['radius'], frac)
        P = P + arc_map(P, frac)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); t = np.r_[0, np.cumsum(seg)]; ds = 0.01
    ts = np.arange(0, t[-1], ds); G = np.c_[[np.interp(ts, t, P[:, k]) for k in range(3)]].T
    T = np.c_[[gsmooth(G[:, k], FL['sigma'], ds) for k in range(3)]].T
    tc = t[FL['corner_index']]; h = FL['half']; r = FL['ramp']
    b = 1 - smooth((np.abs(ts - tc) - (h - r)) / r)
    D = (T - G) * b[:, None] * frac
    out = np.zeros_like(co); z = in_zone(co)
    if not z.any(): return out
    f, sg = far(co[z]); kd = KDTree(len(G))
    for i, p in enumerate(G): kd.insert(p, i)
    kd.balance(); q = [kd.find(p) for p in f]
    dd = np.array([x[2] for x in q]); k = np.array([x[1] for x in q])
    w = 1 - smooth((dd - FL['d_full']) / (FL['d_zero'] - FL['d_full']))
    m = w[:, None] * D[k]; m[:, 1] *= sg; out[z] = m
    return out


def junc_smooth(obj, frac=1.0):
    """Taubin (lambda|mu) smoothing of the mesh vertices near the pillar-crest / header corner of each side: rounds
    the corner tip without shrinking the surface; weight 1 inside R_FULL of the corner point, 0 past R_ZERO"""
    J = CFG['junc']; me = obj.data; mw = np.array(obj.matrix_world)
    co = verts(me) @ mw[:3, :3].T + mw[:3, 3]; f, _ = far(co)
    d = np.linalg.norm(f - np.array(J['corner']), axis=1)
    w = frac * (1 - smooth((d - J['r_full']) / (J['r_zero'] - J['r_full'])))
    _, _, n = uvn(f); w *= smooth((n - J['n_zero']) / (J['n_full'] - J['n_zero']))
    act = np.where(w > 0)[0]
    if not len(act): return 0, 0.0
    ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
    m = (w[ev[:, 0]] > 0) | (w[ev[:, 1]] > 0); ev = ev[m]
    x = co.copy()
    for it in range(J['iters'] * 2):
        k = J['lambda'] if it % 2 == 0 else J['mu']
        S = np.zeros_like(x); c = np.zeros(len(x))
        np.add.at(S, ev[:, 0], x[ev[:, 1]]); np.add.at(S, ev[:, 1], x[ev[:, 0]])
        np.add.at(c, ev[:, 0], 1); np.add.at(c, ev[:, 1], 1)
        L = np.where(c[:, None] > 0, S / np.maximum(c, 1)[:, None] - x, 0.0)
        x[act] += (k * w[act])[:, None] * L[act]
    dd = x - co
    new = (x - mw[:3, 3]) @ np.linalg.inv(mw[:3, :3]).T
    me.vertices.foreach_set('co', new.astype(np.float32).ravel()); me.update()
    return int((np.abs(dd).max(axis=1) > 0).sum()), float(np.linalg.norm(dd, axis=1).max())


def apply_glass(obj, disp_fn):
    """apply a displacement, then put every vertex used only by glass faces (material GLASS_MAT) back onto the
    original glass sheet along the windscreen normal, so the edge moves but the sheet keeps its curvature (no
    shading dent)"""
    me = obj.data; mw = np.array(obj.matrix_world); co = verts(me) @ mw[:3, :3].T + mw[:3, 3]
    d = disp_fn(co)
    if not np.abs(d).any(): return 0, 0.0
    tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot)
    st = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', st)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    gi = [i for i, m in enumerate(me.materials) if m and m.name == AR['glass_mat']]
    pf = np.repeat(np.arange(len(tot)), tot); isg = np.isin(mi, gi)[pf]
    other = np.zeros(len(co), bool); other[lv[~isg]] = True
    sheet = np.zeros(len(co), bool); sheet[lv[isg]] = True; sheet &= ~other
    polys = [lv[a:a + b].tolist() for a, b in zip(st, tot)]
    bvh = BVHTree.FromPolygons([Vector(p) for p in co], polys)
    vn = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3) @ mw[:3, :3].T
    new = co + d; mov = np.where(sheet & (np.abs(d).max(axis=1) > 0))[0]
    for i in mov:  # nearest hit along +-n on a face of the same side (the glass has two faces)
        p = Vector(new[i]); best = None; nv = Vector(vn[i]).normalized()
        n = Vector(N_) if new[i, 1] <= 0 else Vector(N_ * np.array([1, -1, 1]))
        for h in (bvh.ray_cast(p, n, AR['snap_max']), bvh.ray_cast(p, -n, AR['snap_max'])):
            if h[0] is not None and h[1].dot(nv) > 0.5 and (best is None or (h[0] - p).length < (best - p).length): best = h[0]
        if best is not None: new[i] = np.array(best)
    d = new - co
    loc = (new - mw[:3, 3]) @ np.linalg.inv(mw[:3, :3]).T
    me.vertices.foreach_set('co', loc.astype(np.float32).ravel()); me.update()
    return int((np.abs(d).max(axis=1) > 0).sum()), float(np.linalg.norm(d, axis=1).max())


def refine(obj):
    """split the body edges round each pillar/header corner (CUTS new points per edge, grid fill, n-gons
    triangulated) so the rounded ridge is carried by enough vertices; existing vertices keep index and place"""
    import bmesh
    RF = CFG['refine']; me = obj.data; bm = bmesh.new(); bm.from_mesh(me)
    mw = np.array(obj.matrix_world); C = np.array(RF['corner']); n0 = len(bm.verts)
    def near(v):
        p = mw[:3, :3] @ np.array(v.co) + mw[:3, 3]; p[1] = -abs(p[1]); return np.linalg.norm(p - C) < RF['radius']
    bm.verts.ensure_lookup_table(); nv = {v.index for v in bm.verts if near(v)}
    es = [e for e in bm.edges if e.verts[0].index in nv and e.verts[1].index in nv]
    r = bmesh.ops.subdivide_edges(bm, edges=es, cuts=RF['cuts'], use_grid_fill=True)
    fs = {f for e in r['geom_inner'] + r['geom_split'] if isinstance(e, (bmesh.types.BMEdge, bmesh.types.BMVert)) for f in e.link_faces}
    big = [f for f in fs if len(f.verts) > 4]
    if big: bmesh.ops.triangulate(bm, faces=big)
    bm.to_mesh(me); bm.free(); me.update()
    return len(es), len(me.vertices) - n0


def deform(mode_sil, mode_arc, frac=1.0, sig=None, R=None):
    info = {}
    if mode_sil:
        info['sil'] = apply(bpy.data.objects[SL['object']], lambda c: sil_disp(c, frac))
    if mode_arc:
        for n in AR['objects']:
            if n in bpy.data.objects:
                if CFG['warp'].get('on') and n in CFG['warp']['objects']: info['warp:' + n] = (apply_glass if n in AR['glass_objects'] else apply)(bpy.data.objects[n], lambda c: arc_warp(c, CFG['warp']['radius'], frac))
                if AR.get('remap', True): info['remap:' + n] = (apply_glass if n in AR['glass_objects'] else apply)(bpy.data.objects[n], lambda c: arc_map(c, frac, sig))
    if mode_sil and CFG['refine'].get('on'): info['refine'] = refine(bpy.data.objects[SL['object']])  # after the warp: its thin grid-fill faces would fold
    if mode_sil and CFG['fillet'].get('on'):
        Rw = 1.0 if mode_arc else None
        info['fillet'] = apply(bpy.data.objects[SL['object']], lambda c: fillet_disp(c, frac, Rw))
    if mode_sil and CFG['junc'].get('on'):
        for n in CFG['junc']['objects']: info['junc:' + n] = junc_smooth(bpy.data.objects[n], frac)
    return info


GT = CFG['gate']; GS = GT['sliver']
SHK = ('show_shadows', 'show_cavity', 'show_object_outline', 'show_specular_highlight', 'show_xray')
CONTROLS = {  # mode -> gates that must fail
    'base': ['silhouette', 'seal_facet', 'radius'], 'ctl_slit': ['slit'], 'ctl_see': ['background'],
    'ctl_out': ['outside_zero'], 'ctl_open': ['topology'], 'ctl_spike': ['overlaps'],
}
FLAG_GATES = {'sil': ['silhouette'], 'arc': ['seal_facet', 'radius']}
COMMON = ['outside_zero', 'topology', 'overlaps', 'background', 'slit']
MODES = ['base', 'sil', 'arc', 'cand'] + [m for m in CONTROLS if m.startswith('ctl_')]


def topo(me):
    ei = np.empty(len(me.loops), np.int64); me.loops.foreach_get('edge_index', ei); c = np.bincount(ei, minlength=len(me.edges))
    return dict(open=int((c == 1).sum()), nonmanifold=int((c > 2).sum()), verts=len(me.vertices), faces=len(me.polygons))


def overlaps(obj):
    """self-intersecting face pairs of OBJ within 4 mm of the corner (either side)"""
    me = obj.data; mw = np.array(obj.matrix_world); co = verts(me) @ mw[:3, :3].T + mw[:3, 3]
    pc = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    f, _ = far(pc); sel = np.where(np.linalg.norm(f - np.array(CFG['refine']['corner']), axis=1) < 4.0)[0]
    polys = [tuple(me.polygons[i].vertices) for i in sel]
    used = sorted({v for q in polys for v in q}); m = {v: k for k, v in enumerate(used)}
    t = BVHTree.FromPolygons([tuple(v) for v in co[used]], [tuple(m[v] for v in q) for q in polys], all_triangles=False)
    return len(t.overlap(t))


def cameras(S):
    out = []
    for mk in sorted(S.timeline_markers, key=lambda m: m.frame):
        if mk.camera: out.append(('marker:%d' % mk.frame, mk.camera, 1440, 893))
    for fj in sorted(CAMS.glob('*.json')):
        j = json.loads(fj.read_text()); d = bpy.data.cameras.new('p26_' + fj.stem); c = bpy.data.objects.new('p26_' + fj.stem, d)
        S.collection.objects.link(c); c.location = j['location']; c.rotation_mode = 'QUATERNION'
        c.rotation_quaternion = Quaternion(j['rotation_quat_wxyz']); d.type = j['type']
        if d.type == 'PERSP': d.lens = j['lens_mm']
        else: d.ortho_scale = j['ortho_scale']
        for k in ('sensor_fit', 'shift_x', 'shift_y'):
            if j.get(k) is not None: setattr(d, k, j[k])
        d.sensor_width = j.get('sensor_width_mm') or 36; d.clip_start = 1; d.clip_end = 5000
        out.append((fj.stem, c, j['width'], j['height']))
    return out


def render(S, cam, w, h, scratch):
    S.camera = cam; S.render.resolution_x = w; S.render.resolution_y = h
    S.render.filepath = str(scratch); bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(str(scratch)); a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1].copy()
    bpy.data.images.remove(img); return a


def flat_render(S, cam, w, h, scratch, colours, aa='OFF'):
    """flat material render, linear (Raw): COLOURS maps material name -> rgb, the rest black"""
    sh = S.display.shading; keep = dict(light=sh.light, ct=sh.color_type, vt=S.view_settings.view_transform,
                                        aa=S.display.render_aa, **{k: getattr(sh, k) for k in SHK})
    dc = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; S.view_settings.view_transform = 'Raw'; S.display.render_aa = aa
    for k in SHK: setattr(sh, k, False)
    for m in bpy.data.materials: m.diffuse_color = tuple(colours.get(m.name, (0, 0, 0))) + (1,)
    try: return render(S, cam, w, h, scratch)
    finally:
        for m in bpy.data.materials: m.diffuse_color = dc[m.name]
        sh.light = keep['light']; sh.color_type = keep['ct']; S.view_settings.view_transform = keep['vt']; S.display.render_aa = keep['aa']
        for k in SHK: setattr(sh, k, keep[k])


def outer(bg):
    """background pixels 4-connected to the image border (everything else is see-through)"""
    from collections import deque
    h, w = bg.shape; seen = np.zeros_like(bg); dq = deque()
    for r, c in [(r, c) for r in range(h) for c in (0, w - 1)] + [(r, c) for c in range(w) for r in (0, h - 1)]:
        if bg[r, c] and not seen[r, c]: seen[r, c] = True; dq.append((r, c))
    while dq:
        r, c = dq.popleft()
        for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= rr < h and 0 <= cc < w and bg[rr, cc] and not seen[rr, cc]: seen[rr, cc] = True; dq.append((rr, cc))
    return seen


def ray_hit(S, cam, w, h, r, c):
    dg = bpy.context.evaluated_depsgraph_get()
    tr, br, bl, tl = [cam.matrix_world @ v for v in cam.data.view_frame(scene=S)]; o = cam.matrix_world.translation
    p = tl + (tr - tl) * ((c + 0.5) / w) + (bl - tl) * ((r + 0.5) / h)
    return S.ray_cast(dg, o, (p - o).normalized())


def islands(S, cam, obj, gl):
    """glass slits (Step 134's measure): glass components of at most ISLAND_MAX_PX, not cut by the frame, lying
    1..EDGE_PX below the top silhouette where that silhouette is the roof (surface z >= ROOF_Z_MIN)"""
    from collections import deque
    h, w = gl.shape; lab = np.zeros(gl.shape, np.int32); top = np.where(obj.any(0), obj.argmax(0), h); out = []
    for r0, c0 in zip(*np.nonzero(gl)):
        if lab[r0, c0]: continue
        lab[r0, c0] = 1; dq = deque([(r0, c0)]); px = []
        while dq and len(px) <= GS['island_max_px']:
            r, c = dq.popleft(); px.append((r, c))
            for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= rr < h and 0 <= cc < w and gl[rr, cc] and not lab[rr, cc]: lab[rr, cc] = 1; dq.append((rr, cc))
        if dq:  # a window: label the rest
            while dq:
                r, c = dq.popleft()
                for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if 0 <= rr < h and 0 <= cc < w and gl[rr, cc] and not lab[rr, cc]: lab[rr, cc] = 1; dq.append((rr, cc))
            continue
        px = np.array(px); dt = px[:, 0] - top[px[:, 1]]; k = int(dt.argmin())
        if px[:, 0].min() == 0 or px[:, 0].max() == h - 1 or px[:, 1].min() == 0 or px[:, 1].max() == w - 1 or \
                not 1 <= dt.min() <= GS['edge_px']: continue
        hit = ray_hit(S, cam, w, h, top[px[k, 1]], px[k, 1])
        if not hit[0] or hit[1].z < GS['roof_z_min']: continue
        out.append([int(px[:, 1].mean()), int(px[:, 0].mean()), len(px)])
    return out


def row_edge(cov, rows, cols, xmax=None):
    """per row: subpixel column of the last coverage >= 0.5 crossing (right edge) inside COLS, left of XMAX"""
    c0, c1 = cols; X = np.full(rows[1] - rows[0], np.nan)
    for i, r in enumerate(range(*rows)):
        hi = c1 if xmax is None or np.isnan(xmax[i]) else min(c1, int(xmax[i]))
        row = cov[r, c0:hi]; idx = np.where(row >= 0.5)[0]
        if not len(idx): continue
        k = idx[-1]; X[i] = c0 + k + ((row[k] - 0.5) / max(row[k] - row[k + 1], 1e-6) if k + 1 < len(row) else 0)
    return X


def angles(R, X, win):
    A = np.full(len(R), np.nan)
    for i in range(len(R)):
        s = slice(max(0, i - win // 2), min(len(R), i + win // 2 + 1)); ok = ~np.isnan(X[s])
        if ok.sum() >= win // 2: A[i] = np.degrees(np.arctan(np.polyfit(R[s][ok], X[s][ok], 1)[0]))
    return A


def step_max(R, A, lo, hi, win):
    m = (R >= lo) & (R <= hi); a = A[m]; r = R[m]; d = np.abs(a[win:] - a[:-win])
    if not np.isfinite(d).any(): return float('nan'), None
    k = int(np.nanargmax(d)); return round(float(d[k]), 3), int(r[k] + win // 2)


def facet(R, A, lo, hi, sig, win):
    """seal facet: 10-row angle change minus that of the Gaussian-smoothed (SIG rows) angle profile"""
    m = (R >= lo) & (R <= hi) & ~np.isnan(A); r = R[m]; a = A[m]
    h = int(3 * sig); t = np.arange(-h, h + 1); w = np.exp(-t * t / 2 / sig / sig); w /= w.sum()
    s = np.convolve(np.r_[a[h:0:-1], a, a[-2:-h - 2:-1]], w, 'valid')
    d = (a[win:] - a[:-win]) - (s[win:] - s[:-win]); k = int(np.argmax(np.abs(d)))
    return round(float(abs(d[k])), 3), int(r[k] + win // 2)


def m7_profiles(S, cam, scratch):
    w = GT['width']; h = round(w * 893 / 1440); R = np.arange(*GT['rows']); win = GT['win_px']
    aa = S.display.render_aa; S.display.render_aa = '32'
    try: al = render(S, cam, w, h, scratch)[..., 3]
    finally: S.display.render_aa = aa
    sil = row_edge(al, GT['rows'], GT['cols'])
    gl = flat_render(S, cam, w, h, scratch, {GS['glass']: (1, 1, 1)}, aa='16')[..., 0]
    seal = row_edge(gl, GT['rows'], GT['cols'], sil - 1)
    return R, sil, angles(R, sil, win), seal, angles(R, seal, win)


def radius_gate(S, scratch):
    """Seal tube inner edge at the turn, ortho along -n (far side): min circle-fit radius over RADIUS_WIN_MM"""
    from mathutils import Matrix
    W = GT['radius_px']; sz = GT['radius_size_mm']; ppm = W / sz; X = -U_; Y = -V_; Z = np.cross(X, Y)
    cd = bpy.data.cameras.new('p26_ortho'); cd.type = 'ORTHO'; cd.ortho_scale = sz; cd.clip_start = 0.1; cd.clip_end = 1000
    co = bpy.data.objects.new('p26_ortho', cd); S.collection.objects.link(co)
    c = O_ + GT['radius_center_uv'][0] * U_ + GT['radius_center_uv'][1] * V_
    M = Matrix([[X[0], Y[0], Z[0], 0], [X[1], Y[1], Z[1], 0], [X[2], Y[2], Z[2], 0], [0, 0, 0, 1]]); M.translation = Vector(c + Z * 100)
    co.matrix_world = M
    a = flat_render(S, co, W, W, scratch, {GS['glass']: (1, 1, 1), 'Seal tube': (1, 0, 0)}, aa='16')
    red = (a[..., 0] > 0.5) & (a[..., 1] < 0.4) & (a[..., 3] > 0.5)
    Q = np.array(GT['radius_probe_rc'], float); P = []
    for t in np.linspace(np.radians(-20), np.radians(100), 6000):
        L = np.arange(0, 1600, 0.25); rr = Q[0] - L * np.cos(t); cc = Q[1] + L * np.sin(t)
        ok = (rr >= 0) & (rr < W) & (cc >= 0) & (cc < W); rr, cc = rr[ok], cc[ok]; hit = red[rr.astype(int), cc.astype(int)]
        if hit.any(): k = hit.argmax(); P.append((-(cc[k] - W / 2) / ppm, (rr[k] - W / 2) / ppm))
    P = np.array(P); d = np.hypot(*np.diff(P, axis=0).T); s = np.r_[0, np.cumsum(d)]; ds = 0.01
    ss = np.arange(0, s[-1], ds); sm = GT['radius_smooth_mm']
    Q2 = np.c_[gsmooth(np.interp(ss, s, P[:, 0]), sm, ds), gsmooth(np.interp(ss, s, P[:, 1]), sm, ds)]
    h = int(GT['radius_win_mm'] / ds / 2); best = (np.inf, 0.0)
    for i in range(h + 50, len(Q2) - h - 50, 5):
        x, y = Q2[i - h:i + h + 1].T; A = np.c_[2 * x, 2 * y, np.ones_like(x)]; cc_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]
        r = math.sqrt(cc_[2] + cc_[0] ** 2 + cc_[1] ** 2)
        if r < best[0]: best = (r, ss[i])
    bpy.data.objects.remove(co)
    return dict(min_radius_mm=round(best[0], 3), at_s_mm=round(best[1], 2), edge_len_mm=round(float(s[-1]), 2), ok=best[0] >= GT['radius_min_mm'])


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] != 'build': raise SystemExit(__doc__)
    out = Path(a[1]).resolve(); mode = a[2]
    if mode not in MODES: raise SystemExit('unknown mode ' + mode)
    S = bpy.context.scene; scratch = out.with_suffix('.scratch.png')
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.modifiers and o.name in AR['objects']: raise SystemExit(o.name + ' has modifiers')
    keep = dict(ft=S.render.film_transparent, cm=S.render.image_settings.color_mode, rx=S.render.resolution_x,
                ry=S.render.resolution_y, fp=S.render.filepath, cam=S.camera, aa=S.display.render_aa)
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
    S.render.resolution_percentage = 100; S.render.film_transparent = True; S.display.render_aa = '16'
    cams = cameras(S); camd = {n: c for n, c, _, _ in cams}
    binds = [(mk, mk.camera) for mk in S.timeline_markers]
    for mk, _ in binds: mk.camera = None  # a camera-bound marker overrides S.camera at render time
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    co0 = {o.name: verts(o.data) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3] for o in meshes}
    topo0 = {o.name: topo(o.data) for o in meshes}
    ov0 = {n: overlaps(bpy.data.objects[n]) for n in CFG['gate']['overlap_objects']}
    m7 = camd['marker:%d' % GT['marker']]
    R0, sil0, A0, _, _ = m7_profiles(S, m7, scratch)
    bg0 = {n: render(S, c, 1440, round(1440 * hh / ww), scratch)[..., 3] < 0.5 for n, c, ww, hh in cams}
    gw = GS['width']; isl0 = {}
    for n, c, ww, hh in cams:
        if n not in GS['gate_cameras']: continue
        f = flat_render(S, c, gw, round(gw * hh / ww), scratch, {GS['glass']: (1, 1, 1)})
        isl0[n] = islands(S, c, f[..., 3] > 0.5, (f[..., 3] > 0.5) & (f[..., 0] > 0.5))

    info = {}
    if mode in ('sil', 'arc', 'cand') or mode.startswith('ctl_'):
        info = deform(mode in ('sil', 'cand') or mode.startswith('ctl_'), mode in ('arc', 'cand') or mode.startswith('ctl_'))
    body = bpy.data.objects[SL['object']]
    if mode == 'ctl_out':  # one body vertex far outside the zone nudged 0.01 mm
        co = verts(body.data); i = int(np.argmin(np.linalg.norm(co - np.array(GT['ctl_out_point']), axis=1)))
        body.data.vertices[i].co.z += 0.01; body.data.update()
    if mode == 'ctl_open':  # one body face at the corner deleted
        import bmesh
        bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table()
        f = min(bm.faces, key=lambda f: (f.calc_center_median() - Vector(CFG['refine']['corner'])).length)
        bmesh.ops.delete(bm, geom=[f], context='FACES_ONLY'); bm.to_mesh(body.data); bm.free(); body.data.update()
    if mode == 'ctl_spike':  # the body corner vertex pushed CTL_SPIKE_MM inward along n, through the inner skin
        co = verts(body.data); i = int(np.argmin(np.linalg.norm(co - np.array(CFG['refine']['corner']), axis=1)))
        body.data.vertices[i].co -= Vector(N_.tolist()) * GT['ctl_spike_mm']; body.data.update()
    if mode == 'ctl_slit':  # Step 134 undone: its 14 tub faces (Recess -> Seal) recoloured back to glass
        me = bpy.data.objects['tub'].data; gi = [i for i, m in enumerate(me.materials) if m and m.name == GS['glass']][0]
        for i in GT['ctl_slit']['tub_faces']: me.polygons[i].material_index = gi
        me.update()

    g = {}
    mv_out = 0; moved = 0
    for o in meshes:
        mw = np.array(o.matrix_world); c1 = verts(o.data) @ mw[:3, :3].T + mw[:3, 3]; n0 = len(co0[o.name])
        if len(c1) < n0: mv_out += 10 ** 9; continue
        d = np.abs(c1[:n0] - co0[o.name]).max(axis=1) > 0; moved += int(d.sum())
        mv_out += int((d & ~in_zone(co0[o.name])).sum())
        if len(c1) > n0: mv_out += int((~in_zone(c1[n0:])).sum())  # refine adds vertices only inside the zone
    g['outside_zero'] = dict(moved_in_zone=moved, moved_outside=mv_out, ok=mv_out == 0)
    t1 = {o.name: topo(o.data) for o in meshes}
    bad = {n: [topo0[n], t1[n]] for n in t1 if t1[n]['open'] > topo0[n]['open'] or t1[n]['nonmanifold'] > topo0[n]['nonmanifold']}
    g['topology'] = dict(changed=bad, body=[topo0['body'], t1['body']], ok=not bad)
    ov1 = {n: overlaps(bpy.data.objects[n]) for n in GT['overlap_objects']}
    g['overlaps'] = dict(base=ov0, now=ov1, ok=all(ov1[n] <= ov0[n] for n in ov1))
    R, sil, A, seal, B = m7_profiles(S, m7, scratch)
    turn = step_max(R, A, *GT['sil_rows'], GT['win_px']); rest = step_max(R, A, *GT['sil_rest_rows'], GT['win_px'])
    rest0 = step_max(R0, A0, *GT['sil_rest_rows'], GT['win_px'])
    g['silhouette'] = dict(turn_max_deg=turn[0], turn_row=turn[1], rest_max_deg=rest[0], rest_row=rest[1], rest_base_deg=rest0[0],
                           ok=bool(turn[0] < GT['sil_max_deg'] and rest[0] <= rest0[0] + GT['sil_rest_tol_deg']))
    fc = facet(R, B, *GT['seal_rows'], GT['seal_sigma_rows'], GT['win_px'])
    raw = step_max(R, B, *GT['seal_rows'], GT['win_px'])
    g['seal_facet'] = dict(facet_deg=fc[0], row=fc[1], raw_step_deg=raw[0], raw_row=raw[1], ok=fc[0] < GT['seal_max_deg'])
    g['radius'] = radius_gate(S, scratch)
    if mode == 'ctl_see': bpy.data.objects['tub'].hide_render = True  # after the m7 profiles: the interior goes
    nb = {}; edge = {}
    for n, c, ww, hh in cams:
        b1 = render(S, c, 1440, round(1440 * hh / ww), scratch)[..., 3] < 0.5
        new_ = b1 & ~bg0[n]; holes = new_ & ~outer(b1); nb[n] = int(holes.sum()); edge[n] = int((new_ & ~holes).sum())
    g['background'] = dict(see_through_px=sum(nb.values()), per_camera={k: v for k, v in nb.items() if v},
                           silhouette_edge_px=sum(edge.values()), ok=sum(nb.values()) == 0)
    isl = {}
    for n, c, ww, hh in cams:
        if n not in GS['gate_cameras']: continue
        f = flat_render(S, c, gw, round(gw * hh / ww), scratch, {GS['glass']: (1, 1, 1)})
        isl[n] = islands(S, c, f[..., 3] > 0.5, (f[..., 3] > 0.5) & (f[..., 0] > 0.5))
    px0 = sum(v[2] for l in isl0.values() for v in l); px1 = sum(v[2] for l in isl.values() for v in l)
    g['slit'] = dict(base_islands=sum(len(v) for v in isl0.values()), islands=sum(len(v) for v in isl.values()), base_px=px0, px=px1,
                     where={k: v for k, v in isl.items() if v},
                     ok=all(len(isl[n]) <= len(isl0[n]) for n in isl) and px1 <= px0)
    if scratch.exists(): scratch.unlink()
    for o in list(bpy.data.objects):
        if o.name.startswith('p26_'): bpy.data.objects.remove(o)
    S.render.film_transparent = keep['ft']; S.render.image_settings.color_mode = keep['cm']
    S.render.resolution_x = keep['rx']; S.render.resolution_y = keep['ry']; S.render.filepath = keep['fp']
    S.camera = keep['cam']; S.display.render_aa = keep['aa']
    for mk, c in binds: mk.camera = c
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    want = CONTROLS.get(mode)
    need = COMMON + sum((FLAG_GATES[f] for f in FLAG_GATES if mode in (f, 'cand')), [])
    res = dict(mode=mode, deform={k: list(v) if isinstance(v, tuple) else v for k, v in info.items()}, gates=g, required=need,
               failed=[k for k in need if not g[k]['ok']], failed_any=[k for k, v in g.items() if not v['ok']],
               profile=dict(rows=R.tolist(), sil_x=np.round(sil, 3).tolist(), seal_x=np.round(seal, 3).tolist()))
    if want: res['control'] = dict(must_fail=want, ok=all(not g[k]['ok'] for k in want))
    out.with_suffix('.gates.json').write_text(json.dumps(res, indent=1, default=float))
    for k, v in g.items(): print('GATE %-12s %s %s' % (k, 'PASS' if v['ok'] else 'FAIL', {kk: vv for kk, vv in v.items() if kk not in ('ok', 'per_camera', 'where', 'changed')}))
    if want:
        print('CONTROL %s must fail %s -> %s' % (mode, want, 'OK' if res['control']['ok'] else 'NOT FAILING'))
        if not res['control']['ok']: sys.exit(1)
    else:
        known = [k for k in res['failed'] if k in CFG.get('known_fail', {})]
        for k in known: print('KNOWN FAIL %s (agents/ref/apillar.json known_fail): %s' % (k, CFG['known_fail'][k]))
        if set(res['failed']) - set(known): print('FAILED', sorted(set(res['failed']) - set(known))); sys.exit(1)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if a and a[0] == 'preview':
        print('INFO', deform(a[1] in ('sil', 'cand'), a[1] in ('arc', 'cand'))); bpy.ops.wm.save_as_mainfile(filepath=a[2], compress=True)
    else: main()
