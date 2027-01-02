"""R52-05 A-pillar seal turn and roof silhouette kink.  Three flags, each ships on its own; cand = sil + arc.

    Blender -b Exterior-study.blend --python-exit-code 1 -P apillar.py -- build OUT.blend MODE
    Blender -b STEP226.blend --python-exit-code 1 -P apillar.py -- terminal OUT.blend
    Blender -b STEP230.blend --python-exit-code 1 -P apillar.py -- pressing OUT.blend

terminal: fair the two painted ends of the roof shut on the open-window study, without replaying the glass work.
pressing: rebuild both windscreen posts and their upper paint transitions from the fitted section.

MODE: base | sil | arc | cand | rim | ctl_slit | ctl_see | ctl_out | ctl_open | ctl_spike
      | ctl_rimbase | ctl_rimvert | ctl_rimface | ctl_rimcov | ctl_rimstep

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

rim (P36, on the shipped Step 142 file; no deform): the windscreen glass (tub, glass material) at the top corner of
each A-pillar is re-meshed evenly in the (s, c) frame of the arc target.  The glass sheet is fitted from the interior
glass plus the measured edge roll (rim_state); the patch's glass faces are replaced by an outline C_OUT, a row L just
inside it (edges sharp) and a sheet grid, constrained-Delaunay against the patch boundary, every vertex on the sheet;
seal-side boundary vertices near the outline that stand above the sheet go onto it (BSNAP), the deeper seal-side
boundary and the channel faces stay put.  Mirror-exact on +-y.  Rim gates: seal_facet becomes
the coverage-aware m7 boundary trace (rim_cover: every planned row on each side, frame-plane spacing <= .05 mm;
rim_facet), rim_normal (each glass face vs the sheet), rim_shade (owner-viewport Workbench close cameras, no pixel
> SHADE_MAX levels from its local median), rim_hole (rays along -n), rim_front (glass in front of the seal),
rim_cross (triangle crossings), rim_moved (only snapped tub vertices move, no other object), rim_bsnap (no seal-side
boundary vertex left above the sheet), rim_step (owner-look across-rim luma profiles: no step or line > STEP_MAX).

Gates (all measured from the loaded file): silhouette (m7 slope change per 10 px window over the turn rows, and the
rest rows not worse than base), seal_facet (m7 glass/seal boundary facet step), radius (glass-edge circle fit, ortho
along -n), outside_zero, topology, overlaps (self-intersections near the corner), background (see-through), slit
(Step 134's roof-edge glass islands).  Controls: ctl_slit (Step 134's 14 tub faces back to glass), ctl_see (tub
hidden), ctl_out (a far body vertex nudged), ctl_open (a corner face deleted), ctl_spike (corner vertex 2 mm in),
ctl_rimbase (rim gates on the unchanged file), ctl_rimvert (one rim vertex raised CTL_RAISE_MM), ctl_rimface (one open-sheet rim
face deleted), ctl_rimcov (rim trace rows CTL_DROP_ROWS dropped: the coverage check must fail), ctl_rimstep (the shipped rim
rebuild, seal-side boundary left above the sheet: rim_bsnap and rim_step must fail).

Data: ../agents/ref/apillar.json.  Writes OUT.blend and OUT.gates.json.  Gates listed under `known_fail` in the json
(seal_facet, rim_step) still print FAIL but do not set the exit code unless their KEY value exceeds the recorded AT[mode].
Flag bsnap (after the mode, opt-in, not shipped): rim BSNAP (seal-side boundary vertices onto the sheet) + gate rim_bsnap.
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
    'ctl_rimbase': ['seal_facet', 'rim_normal'], 'ctl_rimvert': ['rim_normal'], 'ctl_rimface': ['rim_hole', 'topology'],
    'ctl_rimcov': ['rim_cover'], 'ctl_rimstep': ['rim_step', 'rim_bsnap'],
}
RIM_GATES = ['seal_facet', 'rim_cover', 'rim_normal', 'rim_shade', 'rim_hole', 'rim_front', 'rim_cross', 'rim_moved', 'rim_bsnap', 'rim_step']
FLAG_GATES = {'sil': ['silhouette'], 'arc': ['seal_facet', 'radius'], 'rim': ['silhouette', 'radius'] + RIM_GATES}
COMMON = ['outside_zero', 'topology', 'overlaps', 'background', 'slit']
MODES = ['base', 'sil', 'arc', 'cand', 'rim'] + [m for m in CONTROLS if m.startswith('ctl_')]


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


# ---- rim (P36, R55 C06): the windscreen-glass rim at the top of each A-pillar ----
RM = CFG.get('rim', {})


def ext_T(T, ss, L, ds):
    """T extended L mm along its end tangents (so s, c exist past both ends); returns points, arc length, unit normals"""
    t0 = T[1] - T[0]; t0 /= np.linalg.norm(t0); t1 = T[-1] - T[-2]; t1 /= np.linalg.norm(t1); k = int(L / ds)
    TT = np.r_[T[0] - t0 * ds * np.arange(k, 0, -1)[:, None], T, T[-1] + t1 * ds * np.arange(1, k + 1)[:, None]]
    s2 = np.r_[ss[0] - ds * np.arange(k, 0, -1), ss, ss[-1] + ds * np.arange(1, k + 1)]
    t = np.gradient(TT, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    return TT, s2, np.c_[t[:, 1], -t[:, 0]]


def seg_sc(uv, TT, s2, NN, chunk=4000):
    """(s, c) of folded uv points: arc length along TT and signed distance (c > 0 = glass side)"""
    out = np.zeros((len(uv), 2))
    for a in range(0, len(uv), chunk):
        q = uv[a:a + chunk]; k = np.clip(((q[:, None, :] - TT[None]) ** 2).sum(2).argmin(1), 1, len(TT) - 2); res = []
        for kk in (k - 1, k):
            A_ = TT[kk]; AB = TT[kk + 1] - A_; t = np.clip(((q - A_) * AB).sum(1) / (AB ** 2).sum(1), 0, 1); P = A_ + t[:, None] * AB
            res.append((np.linalg.norm(q - P, axis=1), s2[kk] + t * (s2[kk + 1] - s2[kk]), P, NN[kk] * (1 - t[:, None]) + NN[kk + 1] * t[:, None]))
        m = res[0][0] <= res[1][0]
        s = np.where(m, res[0][1], res[1][1]); P = np.where(m[:, None], res[0][2], res[1][2]); N = np.where(m[:, None], res[0][3], res[1][3])
        out[a:a + chunk] = np.c_[s, ((q - P) * N).sum(1)]
    return out


def uv_of(s, c, TT, s2, NN):
    return np.c_[np.interp(s, s2, TT[:, 0]) + c * np.interp(s, s2, NN[:, 0]), np.interp(s, s2, TT[:, 1]) + c * np.interp(s, s2, NN[:, 1])]


def basis(u, v, deg=4): return np.stack([u ** i * v ** j for i in range(deg + 1) for j in range(deg + 1 - i)], 1)


def c_out_fn():
    K = np.array(RM['c_out']); sg = np.arange(K[0, 0], K[-1, 0] + 1e-9, 0.01)
    cg = gsmooth(np.interp(sg, K[:, 0], K[:, 1]), RM['c_sig'], 0.01); return lambda s: np.interp(s, sg, cg)


def rim_state(obj):
    """per vertex: folded (u, v, n), side (+1 = y <= 0), (s, c) near the corner, glass-only flags, and the glass sheet
    n = H = h(u, v) + r(s, c): h (degree 4 in u, v) fitted to the far side's interior glass-only vertices (FIT_C x FIT_S),
    never to the rim; r the measured edge roll (the glass rises towards its edge down the pillar, up to 0.17 mm),
    r = sum_i s^i (b_i w^2 + d_i w^3), w = max(0, ROLL_C - c) (no kink where it starts), fitted robustly (3 rounds,
    residuals past 3 MAD dropped, so the corner's crumpled facets do not count) to the far side's glass-only
    vertices in ROLL_S x [ROLL_C0, ROLL_C]; returns DEP = H - n (> 0: below the sheet) for zone vertices"""
    me = obj.data; mw = np.array(obj.matrix_world); co = verts(me) @ mw[:3, :3].T + mw[:3, 3]
    fv, sd = far(co); u, v, n = uvn(fv); UVN = np.c_[u, v, n]; ss, G, T, *_ = edge_curves(); TT, s2, NN = ext_T(T, ss, RM['t_ext'], AR['ds'])
    zv = (np.abs(u) < 9) & (np.abs(v) < 10) & (np.abs(n) < 3) & in_zone(co, 1.0)
    SC = np.full((len(co), 2), np.nan); SC[zv] = seg_sc(UVN[zv, :2], TT, s2, NN)
    tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    gi = [i for i, m in enumerate(me.materials) if m and m.name == AR['glass_mat']]
    isg = np.isin(mi, gi)[np.repeat(np.arange(len(tot)), tot)]
    vgl = np.zeros(len(co), bool); vgl[lv[isg]] = True; vot = np.zeros(len(co), bool); vot[lv[~isg]] = True
    with np.errstate(invalid='ignore'):
        fit = zv & vgl & ~vot & (sd > 0) & (n > -1) & (SC[:, 1] > RM['fit_c'][0]) & (SC[:, 1] < RM['fit_c'][1]) & \
            (SC[:, 0] > RM['fit_s'][0]) & (SC[:, 0] < RM['fit_s'][1])
    B = basis(u[fit], v[fit]); coef = np.linalg.lstsq(B, n[fit], rcond=None)[0]; r = n[fit] - B @ coef
    d0 = np.full(len(co), np.nan); d0[zv] = basis(u[zv], v[zv]) @ coef - n[zv]
    with np.errstate(invalid='ignore'):
        rf = np.where(zv & vgl & ~vot & (sd > 0) & (SC[:, 1] > RM['roll_c0']) & (SC[:, 1] < RM['roll_c']) &
                      (SC[:, 0] > RM['roll_s'][0]) & (SC[:, 0] < RM['roll_s'][1]) & (np.abs(d0) < 0.5))[0]
    keep = np.ones(len(rf), bool)
    for _ in range(3):
        rc = np.linalg.lstsq(roll_basis(SC[rf[keep], 0], SC[rf[keep], 1]), -d0[rf[keep]], rcond=None)[0]
        res = -d0[rf] - roll_basis(SC[rf, 0], SC[rf, 1]) @ rc; mad = 1.4826 * np.median(np.abs(res[keep] - np.median(res[keep])))
        keep = np.abs(res) <= max(3 * mad, 0.01)
    H = lambda uv, s_, c_: basis(uv[:, 0], uv[:, 1]) @ coef + roll_basis(s_, c_) @ rc
    dep = np.full(len(co), np.nan); dep[zv] = H(UVN[zv, :2], SC[zv, 0], SC[zv, 1]) - n[zv]
    return dict(co=co, sd=sd, UVN=UVN, SC=SC, zv=zv, vgl=vgl, vot=vot, coef=coef, rc=rc, H=H, dep=dep, TT=TT, s2=s2, NN=NN, gi=gi,
                fit=dict(n=int(fit.sum()), rms=round(float(np.sqrt((r ** 2).mean())), 4), max=round(float(np.abs(r).max()), 4),
                         roll_n=int(keep.sum()), roll_of=len(rf), roll_rms=round(float(np.sqrt((res[keep] ** 2).mean())), 4)))


def roll_basis(s, c):
    w = np.maximum(0.0, RM['roll_c'] - np.asarray(c, float)); s = np.asarray(s, float) / 5.0
    return np.stack([s ** i * w ** p for i in range(RM['roll_deg'] + 1) for p in (2, 3)], 1)


def to_world(uv, nn, side):
    p = O_ + uv[:, :1] * U_ + uv[:, 1:2] * V_ + nn[:, None] * N_; p[:, 1] *= side; return p


def rim_rebuild(obj):
    """Per side: the glass faces (material GLASS) of the corner patch (centroid S in (SA, SB), C < CIN, mean depth
    below the sheet < DEEP_KEEP, flood-filled from sheet-height seeds; enclosed islands and branch fans included) are
    replaced by an even remesh on the fitted sheet:
    an outline L at C_OUT(s) every DS_L, a sheet grid every DS_G x DC_G, constrained Delaunay in the unrolled (s, t)
    plane (t = c - depth below the sheet) against the patch's own boundary, whose seal-side vertices stay put; the
    glass-only boundary vertices above L go onto the sheet; the edges of L are marked sharp.  New points are computed on
    the far side and mirrored.  BSNAP: the seal-side boundary vertices (c > BSNAP_C, s > BSNAP_S0) that stand
    BSNAP_MIN..BSNAP_MAX above the sheet go onto it too (they made a creased strip between the seal and L), ramped in
    over BSNAP_RAMP mm; their seal edges are marked sharp."""
    import bmesh
    from mathutils.geometry import delaunay_2d_cdt
    from collections import defaultdict
    st_ = rim_state(obj); SC, UVN, sd, zv, DEP, H = st_['SC'], st_['UVN'], st_['sd'], st_['zv'], st_['dep'].copy(), st_['H']
    TT, s2, NN = st_['TT'], st_['s2'], st_['NN']; cout = c_out_fn(); gi = st_['gi'][0]
    me = obj.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bsn = {}
    lay = bm.verts.layers.int.new('p36_old')
    for v in bm.verts: v[lay] = v.index + 1  # new vertices read 0
    fmat = np.array([f.material_index for f in bm.faces]); isg = np.isin(fmat, st_['gi'])
    fvs = [[v.index for v in f.verts] for f in bm.faces]
    cen = np.array([SC[i].mean(0) if zv[i].all() else (np.nan, np.nan) for i in fvs]); fside = sd[[i[0] for i in fvs]]
    hd = np.array([abs(DEP[i].mean()) if zv[i].all() else 9.0 for i in fvs])

    def loops_of(Pt):
        half = []
        for i in Pt:
            for l in bm.faces[i].loops:
                if sum(g.index in Pt for g in l.edge.link_faces) == 1: half.append((l.vert.index, l.link_loop_next.vert.index, l.edge))
        nx = defaultdict(list)
        for a, b, e in half: nx[a].append((b, e))
        br = [a for a, x in nx.items() if len(x) > 1]
        if br: return None, br
        used = set(); out = []
        for a, _, _ in half:
            if a in used: continue
            L = []; cur = a
            while cur not in used: used.add(cur); L.append((cur, nx[cur][0][1])); cur = nx[cur][0][0]
            out.append(L)
        return sorted(out, key=len, reverse=True), []

    plan = {}; newst = None; info = {}
    for side in (1.0, -1.0):
        with np.errstate(invalid='ignore'):
            cand = isg & (fside == side) & (cen[:, 0] > RM['sa']) & (cen[:, 0] < RM['sb']) & (cen[:, 1] < RM['cin']) & (hd < RM['deep_keep'])
        seeds = np.where(cand & (cen[:, 1] > RM['cin'] - RM['seed_band']) & (hd < RM['seed_tol']))[0].tolist()
        Pt = set(seeds); stack = list(seeds)
        while stack:
            for e in bm.faces[stack.pop()].edges:
                for g in e.link_faces:
                    if cand[g.index] and g.index not in Pt: Pt.add(g.index); stack.append(g.index)
        fans = 0; isl = []
        while True:
            loops, br = loops_of(Pt)
            if loops is None:
                for a in br:
                    for g in bm.verts[a].link_faces:
                        if isg[g.index] and fside[g.index] == side and g.index not in Pt: Pt.add(g.index); fans += 1
                continue
            if len(loops) == 1: break
            for L in loops[1:]:
                for _, e in L:
                    for g in e.link_faces:
                        if g.index not in Pt: isl.append(g.index); Pt.add(g.index)
        Bv = [a for a, _ in loops[0]]; Be = [e for _, e in loops[0]]
        seal = np.array([not all(isg[g.index] for g in e.link_faces) for e in Be])
        lift = [vi for vi in Bv if RM['bsnap'] and zv[vi] and RM['bsnap_s0'] < SC[vi, 0] < RM['sb'] and SC[vi, 1] > RM['bsnap_c'] and
                -RM['bsnap_max'] <= DEP[vi] < -RM['bsnap_min']]  # seal-side boundary vertices standing above the sheet
        lift_mm = float(-DEP[lift].min()) if lift else 0.0
        bw = {vi: min(1.0, (SC[vi, 0] - RM['bsnap_s0']) / RM['bsnap_ramp']) for vi in lift}  # ramp in from BSNAP_S0
        for vi in lift: DEP[vi] *= 1 - bw[vi]  # the plan sees them where they go
        bsn.update({vi: (side, bw[vi], float(-st_['dep'][vi])) for vi in lift})

        def st_of(ii): ii = np.asarray(ii); return np.c_[SC[ii, 0], SC[ii, 1] - DEP[ii]]
        def area(q): return 0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        sg = np.sign([area(st_of(fvs[i])) for i in Pt]); wind = np.sign(sg.sum())
        Bst = st_of(Bv)
        if newst is None:  # far side: L and the sheet grid
            lo, hi = Bst[:, 0].min() + RM['end_gap'], Bst[:, 0].max() - RM['end_gap']
            sl = np.arange(lo, hi, RM['ds_L']); sq = Bst[seal]
            tmax = np.array([sq[np.abs(sq[:, 0] - s) < 0.06, 1].max(initial=-9.0) for s in sl])
            sl = sl[cout(sl) > tmax + RM['margin']]; Lst = np.c_[sl, cout(sl)]
            grid = np.array([(s, c) for s in np.arange(lo, hi, RM['ds_G']) for c in np.arange(cout(s) + RM['dc_G'], RM['cin'] + 0.2, RM['dc_G'])])
            newst = (Lst, grid)
        Lst, grid = newst
        Q = Bst; R_ = np.roll(Q, -1, 0)

        def inside(X):
            x, y = X[:, :1], X[:, 1:]
            cr = ((Q[None, :, 1] > y) != (R_[None, :, 1] > y)) & (x < (R_[None, :, 0] - Q[None, :, 0]) * (y - Q[None, :, 1]) / (R_[None, :, 1] - Q[None, :, 1] + 1e-300) + Q[None, :, 0])
            return cr.sum(1) % 2 == 1

        def dseg(X):
            AB = R_ - Q; t = np.clip(((X[:, None] - Q[None]) * AB[None]).sum(2) / (AB ** 2).sum(1)[None], 0, 1)
            return np.linalg.norm(X[:, None] - (Q[None] + t[..., None] * AB[None]), axis=2).min(1)
        Lin = Lst[inside(Lst) & (dseg(Lst) > RM['clear'])]
        gin = grid[inside(grid) & (dseg(grid) > RM['clear'])]
        gin = gin[np.abs(gin[:, None, :] - Lin[None]).max(2).min(1) > RM['clear']]
        pts = np.r_[Bst, Lin, gin]; nb = len(Bst)
        cons = [(i, (i + 1) % nb) for i in range(nb)] + [(nb + k, nb + k + 1) for k in range(len(Lin) - 1) if Lin[k + 1, 0] - Lin[k, 0] < 1.5 * RM['ds_L']]
        vo, eo, fo, ov, oe, of = delaunay_2d_cdt([Vector(p) for p in pts], cons, [list(range(nb))], 1, 1e-7, True)
        if len(vo) != len(pts) or any(len(x) != 1 or x[0] != i for i, x in enumerate(ov)): raise RuntimeError('rim: CDT added or merged points')
        uvN = uv_of(pts[nb:, 0], pts[nb:, 1], TT, s2, NN); W = to_world(uvN, H(uvN, pts[nb:, 0], pts[nb:, 1]), side)
        cl = cout(SC[Bv, 0])
        snap = [vi for vi in Bv if st_['vgl'][vi] and not st_['vot'][vi] and SC[vi, 1] > cl[Bv.index(vi)] + 0.1 and
                abs(DEP[vi]) < RM['snap_tol']]
        ls = set(lift); Se = [e for e, f in zip(Be, seal) if f and any(v.index in ls for v in e.verts)]
        plan[side] = dict(Pt=Pt, Bv=Bv, fo=fo, W=W, pts=pts, wind=wind, snap=snap + lift, Se=Se, Lc=[(a, b) for a, b in cons if a >= nb])
        info['far' if side > 0 else 'near'] = dict(patch_faces=len(Pt), island_faces=[(i, me.materials[fmat[i]].name) for i in isl], fan_faces=fans,
                                                     loop=len(Bv), seal_edges=int(seal.sum()), L=len(Lin), grid=len(gin), tris=len(fo), snapped=len(snap),
                                                     bsnap=len(lift), bsnap_max_mm=round(lift_mm, 3),
                                                     winding_agree=round(float((sg == wind).mean()), 3))
    for side, p in plan.items():
        for vi in p['snap']:
            q = UVN[[vi], :2]; hh = H(q, SC[[vi], 0], SC[[vi], 1])
            if vi in bsn: hh = hh + (1 - bsn[vi][1]) * bsn[vi][2]  # ramp: keep (1 - w) of the height above the sheet
            bm.verts[vi].co = Vector(to_world(q, hh, side)[0])
    for p in plan.values(): p['vm'] = [bm.verts[i] for i in p['Bv']]
    kill = [bm.faces[i] for p in plan.values() for i in p['Pt']]; oldv = {v for f in kill for v in f.verts}
    for p in plan.values(): p['vm'] += [bm.verts.new(Vector(w)) for w in p['W']]
    bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
    for p in plan.values():
        for f in p['fo']:
            q = p['pts'][list(f)]; f = list(f) if np.sign(0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])) == p['wind'] else list(f)[::-1]
            nf = bm.faces.new([p['vm'][i] for i in f]); nf.material_index = gi; nf.smooth = True
        for a, b in p['Lc']:  # the outline is a crease: the sheet's normals do not average with the faces turning into the channel
            e = bm.edges.get((p['vm'][a], p['vm'][b]))
            if e: e.smooth = False
        for e in p['Se']:  # the snapped seal-side boundary: the glass normals do not average with the seal flank
            if e.is_valid: e.smooth = False
    loose = [v for v in oldv if v.is_valid and not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()
    old = np.empty(len(me.vertices), np.int32); me.attributes['p36_old'].data.foreach_get('value', old); me.attributes.remove(me.attributes['p36_old'])
    old -= 1  # surviving vertex -> its index before the rebuild; new -> -1
    info.update(fit=st_['fit'], loose_removed=len(loose), new_verts=int((old < 0).sum()))
    return info, old, sorted(vi for p in plan.values() for vi in p['snap'])


def rim_faces(obj, st_):
    """tub glass faces of the rim region (both sides): centroid s in S_GATE, mean unrolled t = c - DEP <= CIN, every
    vertex t >= C_OUT(s) + T_TOL (the faces that turn down into the seal channel are not sheet); returns face indices,
    folded unit normals (u, v, n), the unit normal of the same triangle put on the sheet H, and min t - C_OUT"""
    me = obj.data; SC, UVN, sd = st_['SC'], st_['UVN'], st_['sd']; cout = c_out_fn()
    tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot); st0 = np.r_[0, np.cumsum(tot)[:-1]]
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    fn = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3)
    cand = np.where(np.isin(mi, st_['gi']) & st_['zv'][lv[st0]])[0]
    z = st_['zv']; t = SC[:, 1] - st_['dep']
    keep, nrm, cuv, tmin = [], [], [], []
    for f in cand:
        ii = lv[st0[f]:st0[f] + tot[f]]
        if not z[ii].all() or len(set(sd[ii])) > 1: continue
        s = SC[ii, 0].mean(); tt = t[ii]
        if not (RM['s_gate'][0] < s < RM['s_gate'][1]) or tt.mean() > RM['cin'] or (tt - cout(SC[ii, 0])).min() < RM['t_tol'] or \
                np.abs(st_['dep'][ii]).max() > RM['dep_gate']: continue
        nw = fn[f].copy(); nw[1] *= sd[ii[0]]; keep.append(f); nrm.append([nw @ U_, nw @ V_, nw @ N_])
        q = np.c_[UVN[ii, :2], UVN[ii, 2] + st_['dep'][ii]]; m = np.cross(q[1] - q[0], q[2] - q[0]); cuv.append(m / np.linalg.norm(m))
        tmin.append((tt - cout(SC[ii, 0])).min())
    return np.array(keep), np.array(nrm), np.array(cuv), np.array(tmin)


def rim_normal_gate(obj):
    """rim-region glass faces against the same triangle with its vertices put on the sheet H (along n): <= NORMAL_MAX_DEG"""
    st_ = rim_state(obj); F, nr, sn, _ = rim_faces(obj, st_)
    ang = np.degrees(np.arccos(np.clip(np.abs((sn * nr).sum(1)), 0, 1)))
    k = int(ang.argmax())
    return dict(faces=len(F), max_deg=round(float(ang.max()), 3), p99_deg=round(float(np.percentile(ang, 99)), 3), over=int((ang > RM['normal_max_deg']).sum()),
                worst_face=int(F[k]), sheet_fit=st_['fit'], ok=bool(ang.max() <= RM['normal_max_deg']))


def rim_hole_gate(S, obj):
    """rays along -n onto a (s, c) grid of the rebuilt sheet (C_OUT + HOLE_C0 .. CIN) must land on tub glass at the
    sheet (a missing face or a slit lets them through to the seal, the far skin or nothing).  The glass under the seal
    lip (c < C_OUT) is hidden by the lip and covered by the topology gate (open edges), not by rays"""
    st_ = rim_state(obj); dg = bpy.context.evaluated_depsgraph_get(); cout = c_out_fn()
    gi = set(st_['gi']); me = obj.evaluated_get(dg).data; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    ss = np.arange(RM['sa'] + RM['end_gap'], RM['sb'] - RM['end_gap'], RM['hole_ds'])
    P = np.array([(s, cc) for s in ss for cc in np.arange(cout(s) + RM['hole_c0'], RM['cin'], RM['hole_ds'])])
    uv = uv_of(P[:, 0], P[:, 1], st_['TT'], st_['s2'], st_['NN']); hh = st_['H'](uv, P[:, 0], P[:, 1]); bad = []
    for side in (1.0, -1.0):
        W = to_world(uv, hh + RM['hole_lift'], side); d = N_.copy(); d[1] *= side
        for k, p in enumerate(W):
            r = S.ray_cast(dg, Vector(p), Vector(-d))
            if not (r[0] and r[4].name == obj.name and mi[r[3]] in gi and abs((Vector(p) - r[1]).length - RM['hole_lift']) < RM['hole_tol']):
                bad.append([round(side), round(float(P[k, 0]), 2), round(float(P[k, 1]), 2), r[4].name if r[0] else None])
    return dict(rays=2 * len(P), misses=len(bad), first=bad[:4], ok=not bad)


def rim_cross_gate(obj):
    """intersecting face pairs of the rim region (both sides; adjacent faces count when they overlap, i.e. a fold)"""
    st_ = rim_state(obj); me = obj.data; co = st_['co']; SC, z = st_['SC'], st_['zv']
    tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot); st0 = np.r_[0, np.cumsum(tot)[:-1]]
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    sel = []
    for f in range(len(tot)):
        ii = lv[st0[f]:st0[f] + tot[f]]
        if z[ii].all() and RM['s_gate'][0] - 0.5 < SC[ii, 0].mean() < RM['s_gate'][1] + 0.5 and SC[ii, 1].mean() < RM['cin'] + 0.5: sel.append(tuple(ii))
    used = sorted({v for q in sel for v in q}); m = {v: k for k, v in enumerate(used)}
    t = BVHTree.FromPolygons([tuple(v) for v in co[used]], [tuple(m[v] for v in q) for q in sel], all_triangles=False)
    pr = [(a, b) for a, b in t.overlap(t) if a != b]
    return dict(faces=len(sel), crossings=len(pr) // 2 if pr else 0, ok=not pr)


def rim_shade_gate(S, obj, scratch):
    """owner-viewport look (Workbench STUDIO, single colour) at the close cameras of RIM.CAMS: on pixels whose ray
    lands on a rim-region glass face (eroded ERODE px), no pixel more than SHADE_MAX levels from its SHADE_WIN median"""
    st_ = rim_state(obj); F = set(rim_faces(obj, st_)[0].tolist()); dg = bpy.context.evaluated_depsgraph_get()
    FV = st_['co'][sorted({v for f in F for v in obj.data.polygons[f].vertices})]
    sh = S.display.shading; keep = dict(eng=S.render.engine, vt=S.view_settings.view_transform, light=sh.light, ct=sh.color_type,
                                        sc=tuple(sh.single_color), sd=sh.show_shadows, cv=sh.show_cavity, ft=S.render.film_transparent)
    S.render.engine = 'BLENDER_WORKBENCH'; S.view_settings.view_transform = 'Standard'; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'
    sh.single_color = RM['shade_colour']; sh.show_shadows = False; sh.show_cavity = False; S.render.film_transparent = False
    out = {}; ok = True; hw = RM['shade_win'] // 2; er = RM['shade_erode']
    try:
        for name, cfg in RM['cams'].items():
            cd = bpy.data.cameras.new('p26_' + name); cam = bpy.data.objects.new('p26_' + name, cd); S.collection.objects.link(cam)
            cd.lens = cfg['lens']; cd.sensor_width = 36; cd.clip_start = 0.1; cd.clip_end = 2000
            cam.location = cfg['loc']; cam.rotation_mode = 'QUATERNION'
            cam.rotation_quaternion = (Vector(cfg['target']) - Vector(cfg['loc'])).to_track_quat('-Z', 'Y'); dg.update()
            w, h = cfg['size']; img = render(S, cam, w, h, scratch)[..., :3].mean(2) * 255
            tr, br, bl, tl = [cam.matrix_world @ v for v in cd.view_frame(scene=S)]; o = cam.matrix_world.translation
            m = np.zeros((h, w), bool); pc = [world_to_camera_view(S, cam, Vector(p)) for p in FV]
            c0 = max(0, int(min(p.x for p in pc) * w) - 3); c1 = min(w, int(max(p.x for p in pc) * w) + 4)
            r0 = max(0, int((1 - max(p.y for p in pc)) * h) - 3); r1 = min(h, int((1 - min(p.y for p in pc)) * h) + 4)
            for r in range(r0, r1):
                for c in range(c0, c1):
                    p = tl + (tr - tl) * ((c + 0.5) / w) + (bl - tl) * ((r + 0.5) / h); hit = S.ray_cast(dg, o, (p - o).normalized())
                    m[r, c] = hit[0] and hit[4].name == obj.name and hit[3] in F
            for _ in range(er):  # out of frame counts as off-mask, so the frame border is eroded too
                q = np.pad(m, 1); m = q[1:-1, 1:-1] & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
            dev = np.zeros((h, w)); rr, cc = np.nonzero(m)
            for r, c in zip(rr, cc):
                win = img[max(0, r - hw):r + hw + 1, max(0, c - hw):c + hw + 1][m[max(0, r - hw):r + hw + 1, max(0, c - hw):c + hw + 1]]
                dev[r, c] = abs(img[r, c] - np.median(win))
            n_over = int((dev > RM['shade_max']).sum()); ok &= n_over == 0
            inf = sum(0 <= p.x <= 1 and 0 <= p.y <= 1 for p in pc) / max(1, len(pc))
            out[name] = dict(px=int(m.sum()), in_frame=round(inf, 3), max_dev=round(float(dev.max()), 2), p99=round(float(np.percentile(dev[m], 99)), 2) if m.any() else None, over=n_over)
            bpy.data.objects.remove(cam)
    finally:
        S.render.engine = keep['eng']; S.view_settings.view_transform = keep['vt']; sh.light = keep['light']; sh.color_type = keep['ct']
        sh.single_color = keep['sc']; sh.show_shadows = keep['sd']; sh.show_cavity = keep['cv']; S.render.film_transparent = keep['ft']
    return dict(per_camera=out, max_dev=max(v['max_dev'] for v in out.values()), ok=bool(ok and all(v['px'] > 0 for v in out.values())))


def rim_bsnap_gate(obj):
    """no seal-side glass boundary vertex past the ramp (s in (BSNAP_S0 + BSNAP_RAMP, SB), c > BSNAP_C, glass and another
    material) stands more than BSNAP_TOL above the sheet"""
    st_ = rim_state(obj); me = obj.data; SC, DEP = st_['SC'], st_['dep']; gi = set(st_['gi'])
    tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); isg = np.isin(mi, list(gi))[np.repeat(np.arange(len(tot)), tot)]
    both = np.zeros(len(SC), bool); both[np.intersect1d(lv[isg], lv[~isg])] = True
    with np.errstate(invalid='ignore'):
        sel = np.where(both & st_['zv'] & (SC[:, 0] > RM['bsnap_s0'] + RM['bsnap_ramp']) & (SC[:, 0] < RM['sb']) & (SC[:, 1] > RM['bsnap_c']))[0]
    up = -DEP[sel]; k = int(up.argmax()) if len(sel) else 0
    return dict(verts=len(sel), max_above_mm=round(float(up.max()), 4) if len(sel) else None, over=int((up > RM['bsnap_tol']).sum()),
                worst=[round(float(x), 3) for x in SC[sel[k]]] if len(sel) else None, ok=bool(len(sel)) and bool((up <= RM['bsnap_tol']).all()))


def rim_step_gate(S, obj, scratch):
    """owner look (Workbench STUDIO, single colour, AA 16) at STEP_CAMS: for s in S_GATE every STEP_DS the sheet line
    c = STEP_C0 .. CIN is projected and resampled every 0.5 px; samples whose camera ray lands on a tub glass face of
    the zone no more than STEP_DIVE below the sheet (the channel fold is the glass edge) make runs; inside a run (STEP_EDGE px clear of its ends) no step (difference of the STEP_WIN px means on
    either side, the linear trend of the next windows removed) and no line (1 px mean against the STEP_WIN px windows
    beside it) over STEP_MAX levels"""
    st_ = rim_state(obj); dg = bpy.context.evaluated_depsgraph_get(); SC = st_['SC']; me = obj.data
    tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot); st0 = np.r_[0, np.cumsum(tot)[:-1]]
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    with np.errstate(invalid='ignore'):
        fc = np.add.reduceat(SC[lv], st0) / tot[:, None]
        fz = np.isin(mi, st_['gi']) & (fc[:, 0] > RM['sa'] - 0.3) & (fc[:, 0] < RM['sb'] + 0.3) & (fc[:, 1] > RM['step_c0'] - 0.3) & (fc[:, 1] < RM['cin'] + 0.3)
    sh = S.display.shading; keep = dict(eng=S.render.engine, vt=S.view_settings.view_transform, light=sh.light, ct=sh.color_type, aa=S.display.render_aa,
                                        sc=tuple(sh.single_color), sd=sh.show_shadows, cv=sh.show_cavity, ft=S.render.film_transparent)
    S.render.engine = 'BLENDER_WORKBENCH'; S.view_settings.view_transform = 'Standard'; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'
    sh.single_color = RM['shade_colour']; sh.show_shadows = False; sh.show_cavity = False; S.render.film_transparent = False; S.display.render_aa = '16'
    k = 2 * RM['step_win_px']; E = 2 * RM['step_edge_px']; out = {}; ok = True
    cams = {**RM['cams'], **RM['own_cams']}
    try:
        for name in RM['step_cams']:
            cfg = cams[name]; side = 1.0 if cfg['target'][1] <= 0 else -1.0
            cd = bpy.data.cameras.new('p36_' + name); cam = bpy.data.objects.new('p36_' + name, cd); S.collection.objects.link(cam)
            cd.lens = cfg['lens']; cd.sensor_width = 36; cd.clip_start = 0.1; cd.clip_end = 2000
            cam.location = cfg['loc']; cam.rotation_mode = 'QUATERNION'
            cam.rotation_quaternion = (Vector(cfg['target']) - Vector(cfg['loc'])).to_track_quat('-Z', 'Y'); dg.update()
            w, h = cfg['size']; img = render(S, cam, w, h, scratch)[..., :3].mean(2) * 255
            tr, br, bl, tl = [cam.matrix_world @ v for v in cd.view_frame(scene=S)]; o = cam.matrix_world.translation
            best = dict(step=0.0, line=0.0); nprof = 0; nsamp = 0; over = 0; worst = None
            for s in np.arange(RM['s_gate'][0] + RM['step_ds'] / 2, RM['s_gate'][1], RM['step_ds']):
                cs = np.arange(RM['step_c0'], RM['cin'], 0.01); sv = np.full(len(cs), s)
                uv = uv_of(sv, cs, st_['TT'], st_['s2'], st_['NN']); W = to_world(uv, st_['H'](uv, sv, cs), side)
                pc = np.array([tuple(world_to_camera_view(S, cam, Vector(p))) for p in W])
                if (pc[:, 2] <= 0).any(): continue
                xy = np.c_[pc[:, 0] * w - 0.5, (1 - pc[:, 1]) * h - 0.5]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
                t = np.arange(0, L[-1], 0.5)
                if len(t) < 2 * (2 * k + E): continue
                X = np.interp(t, L, xy[:, 0]); Y = np.interp(t, L, xy[:, 1]); C = np.interp(t, L, cs)
                inf = (X >= 0) & (X <= w - 1) & (Y >= 0) & (Y <= h - 1); val = np.zeros(len(t), bool); lum = np.zeros(len(t))
                hits = []
                for i in np.where(inf)[0]:
                    p = tl + (tr - tl) * ((X[i] + 0.5) / w) + (bl - tl) * ((Y[i] + 0.5) / h); r = S.ray_cast(dg, o, (p - o).normalized())
                    if r[0] and r[4].name == obj.name and fz[r[3]]: hits.append((i, tuple(r[1])))
                if hits:  # glass on or above the sheet; the channel fold (glass diving below it) is the edge, not a crease
                    fv_, _ = far(np.array([q for _, q in hits])); hu, hv, hn = uvn(fv_)
                    hsc = seg_sc(np.c_[hu, hv], st_['TT'], st_['s2'], st_['NN']); hd = st_['H'](np.c_[hu, hv], hsc[:, 0], hsc[:, 1]) - hn
                    for (i, _), dd in zip(hits, hd):
                        if dd > RM['step_dive']: continue
                        x0, y0 = int(X[i]), int(Y[i]); x1, y1 = min(x0 + 1, w - 1), min(y0 + 1, h - 1); fx, fy = X[i] - x0, Y[i] - y0
                        lum[i] = (img[y0, x0] * (1 - fx) + img[y0, x1] * fx) * (1 - fy) + (img[y1, x0] * (1 - fx) + img[y1, x1] * fx) * fy; val[i] = True
                d = np.diff(np.r_[0, val.astype(int), 0]); a0s, a1s = np.where(d == 1)[0], np.where(d == -1)[0]
                used = False
                for a0, a1 in zip(a0s, a1s):
                    v = lum[a0 + E:a1 - E]
                    if len(v) < 4 * k + 3: continue
                    cu = np.r_[0, np.cumsum(v)]; m = lambda i0, i1: (cu[i1] - cu[i0]) / (i1 - i0)
                    ii = np.arange(2 * k + 1, len(v) - 2 * k - 1)
                    L1, R1, L2, R2 = m(ii - k, ii), m(ii, ii + k), m(ii - 2 * k, ii - k), m(ii + k, ii + 2 * k)
                    stp = np.abs((R1 - L1) - ((R2 - R1) + (L1 - L2)) / 2)
                    M = m(ii - 1, ii + 2); lin = np.abs(M - (m(ii - 1 - k, ii - 1) + m(ii + 2, ii + 2 + k)) / 2)
                    nsamp += len(ii); used = True; mx = np.maximum(stp, lin); over += int((mx > RM['step_max']).sum())
                    j = int(mx.argmax())
                    if mx[j] > max(best.values()): worst = dict(s=round(float(s), 2), c=round(float(C[a0 + E + ii[j]]), 3), px=[round(float(X[a0 + E + ii[j]])), round(float(Y[a0 + E + ii[j]]))])
                    best['step'] = max(best['step'], float(stp.max())); best['line'] = max(best['line'], float(lin.max()))
                nprof += used
            out[name] = dict(profiles=nprof, samples=nsamp, max_step=round(best['step'], 2), max_line=round(best['line'], 2), over=over, worst=worst)
            ok &= nprof > 0 and over == 0
            bpy.data.objects.remove(cam)
    finally:
        S.render.engine = keep['eng']; S.view_settings.view_transform = keep['vt']; sh.light = keep['light']; sh.color_type = keep['ct']; S.display.render_aa = keep['aa']
        sh.single_color = keep['sc']; sh.show_shadows = keep['sd']; sh.show_cavity = keep['cv']; S.render.film_transparent = keep['ft']
    return dict(per_camera=out, max=max(max(v['max_step'], v['max_line']) for v in out.values()), ok=bool(ok))


def rim_trace(S, cam, w, h, rows, xs, mirror):
    """m7 glass->non-glass boundary per row (float pixel rows; the near side by the y-mirrored camera): the last
    glass ray left of the silhouette, bisected to 0.01 px; returns [col, glass point, (obj, material, point), the
    boundary ray's point on the frame plane (n = 0; continuous in the image, unlike the hits at a T-junction)] or None"""
    dg = bpy.context.evaluated_depsgraph_get(); SY = np.array([1.0, -1.0, 1.0]); S.render.resolution_x = w; S.render.resolution_y = h
    tr, br, bl, tl = [np.array(cam.matrix_world @ v) for v in cam.data.view_frame(scene=S)]; o = np.array(cam.matrix_world.translation)
    cache = {}

    def ray(r, c):
        p = tl + (tr - tl) * (c / w) + (bl - tl) * (r / h); oo = o.copy()
        if mirror: p = p * SY; oo = oo * SY
        d = p - oo; hit, loc, _, idx, ob, _ = S.ray_cast(dg, Vector(oo), Vector(d / np.linalg.norm(d)))
        if not hit: return None
        if ob.name not in cache:
            me = ob.evaluated_get(dg).data; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
            cache[ob.name] = (mi, [m.name if m else '' for m in me.materials])
        mi, nm = cache[ob.name]; return ob.name, nm[mi[idx]] if nm else '', np.array(loc)
    isg = lambda x: x is not None and x[0] == RM['glass_object'] and x[1] == AR['glass_mat']
    out = []
    for r in rows:
        hi = min(GT['cols'][1], xs(r)); c = np.floor(hi) - 0.5; found = None
        while c >= GT['cols'][0]:
            x = ray(r, c)
            if isg(x): found = (c, x); break
            c -= 1.0
        if found is None: out.append(None); continue
        a, ga = found; b = a + 1.0; gb = ray(r, b)
        while b - a > 0.01:
            mm = 0.5 * (a + b); x = ray(r, mm)
            if isg(x): a, ga = mm, x
            else: b, gb = mm, x
        cb = 0.5 * (a + b); d = tl + (tr - tl) * (cb / w) + (bl - tl) * (r / h) - o; pp = o + d * ((O_ - o) @ N_) / (d @ N_)
        out.append([cb, ga[2], gb, pp])
    return out


def rim_cover(S, cam, R, sil, drop=None):
    """coverage-aware m7 rim trace, both sides: the uniform RIM.ROWS grid, then rows bisected wherever consecutive
    boundary samples (on the frame plane) are more than COVER_GAP_MM apart (down to COVER_MIN_ROW); every integer row
    of RIM.REQ_ROWS must hold a point.  DROP (control) blanks a row range before the check."""
    w = GT['width']; h = round(w * 893 / 1440); xs = lambda r: np.interp(r, R + 0.5, sil) - 1
    rows = np.arange(RM['rows'][0], RM['rows'][1] + 1e-9, RM['rows'][2]); res = {}
    for side, mir in (('far', False), ('near', True)):
        tr = dict(zip(rows.tolist(), rim_trace(S, cam, w, h, rows, xs, mir)))
        for _ in range(12):
            ks = sorted(tr); add = []
            for a, b in zip(ks[:-1], ks[1:]):
                if tr[a] and tr[b] and b - a > RM['cover_min_row'] and np.linalg.norm(tr[a][3] - tr[b][3]) > RM['cover_gap_mm']: add.append(0.5 * (a + b))
            if not add: break
            tr.update(zip(add, rim_trace(S, cam, w, h, add, xs, mir)))
        if drop: tr = {k: (None if drop[0] <= k < drop[1] + 1 else v) for k, v in tr.items()}
        res[side] = tr
    return res


def rim_cover_gate(TRc):
    out = {}; ok = True; req = list(range(*RM['req_rows']))
    for side, tr in TRc.items():
        ks = np.array(sorted(tr)); have = sum(1 for k in req if tr.get(float(k)) is not None)
        P = np.array([tr[k][3] for k in ks if tr[k] is not None]); g = np.linalg.norm(np.diff(P, axis=0), axis=1) if len(P) > 1 else np.array([np.inf])
        Q = np.array([tr[k][1] for k in ks if tr[k] is not None]); jq = np.linalg.norm(np.diff(Q, axis=0), axis=1) if len(Q) > 1 else np.zeros(1)
        miss = [float(k) for k in ks if tr[k] is None]
        out[side] = dict(rows=have, need=len(req), samples=len(ks), missing=len(miss), first_missing=miss[:3], gap_max_mm=round(float(g.max()), 4),
                         glass_jumps=int((jq > RM['cover_gap_mm']).sum()), glass_jump_max_mm=round(float(jq.max()), 3))
        ok &= have == len(req) and not miss and g.max() <= RM['cover_gap_mm']
    return dict(**out, ok=bool(ok))


def rim_facet(TRc):
    """seal_facet on the trace: 10-row angle change minus that of its SEAL_SIGMA_ROWS Gaussian smooth, on the uniform
    grid (the legacy m7 facet drops empty rows; here an empty row fails coverage first)"""
    rows = np.arange(RM['rows'][0], RM['rows'][1] + 1e-9, RM['rows'][2]); out = {}; step = RM['rows'][2]; win = GT['win_px']; sig = GT['seal_sigma_rows']
    for side, tr in TRc.items():
        x = np.array([np.nan if tr.get(float(r)) is None else tr[float(r)][0] for r in rows])
        if not np.isfinite(x).all(): out[side] = dict(deg=None, why='coverage'); continue
        A = np.full(len(rows), np.nan)
        for i in range(len(rows)):
            m = np.abs(rows - rows[i]) <= win / 2 + 1e-9; A[i] = np.degrees(np.arctan(np.polyfit(rows[m], x[m], 1)[0]))
        n = int(round(win / step)); hs = int(round(3 * sig / step)); t = np.arange(-hs, hs + 1) * step; g = np.exp(-t * t / 2 / sig / sig); g /= g.sum()
        s = np.convolve(np.r_[A[hs:0:-1], A, A[-2:-hs - 2:-1]], g, 'valid'); d = (A[n:] - A[:-n]) - (s[n:] - s[:-n]); k = int(np.argmax(np.abs(d)))
        out[side] = dict(deg=round(float(abs(d[k])), 3), row=round(float(rows[k] + win / 2), 2))
    v = [o['deg'] for o in out.values()]
    return dict(**out, facet_deg=None if None in v else max(v), ok=None not in v and max(v) < GT['seal_max_deg'])


def rim_front_gate(TRc):
    """glass in front of its m7 occluder (seal tube, body) along the windscreen normal (folded): min over rows >= FRONT_MIN_MM"""
    out = {}; ok = True
    for side, tr in TRc.items():
        g = []
        for v in tr.values():
            if v and v[2] and v[2][0] != RM['glass_object']:  # a tub occluder is the glass's own seal margin, not a standoff
                p = v[1].copy(); q = v[2][2].copy(); p[1] = -abs(p[1]); q[1] = -abs(q[1]); g.append(float((p - q) @ N_))
        g = np.array(g); out[side] = dict(min_mm=round(float(g.min()), 3), median_mm=round(float(np.median(g)), 3)); ok &= g.min() >= RM['front_min_mm']
    return dict(**out, ok=bool(ok))


def terminal_fair(obj):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from backlight import arr, studio_mask, update_paint

    m = obj.data
    cfg = CFG['terminal69']
    rows = np.asarray(cfg['points'], dtype=np.float32)
    ids = rows[:, :2].T.astype(np.int32).ravel()
    if len(np.unique(ids)) != 40 or np.isin(ids, cfg['pinned']).any() or not obj.matrix_world.is_identity:
        raise ValueError('Unexpected roof terminal footprint')

    def mirror(xyz):
        return np.vstack((xyz, xyz * [1, -1, 1])).astype(np.float32)

    p = arr(m, 'vertices', 'co', len(m.vertices), np.float32, 3)
    before, after = mirror(rows[:, 2:5]), mirror(rows[:, 5:])
    travel = np.linalg.norm(after - before, axis=1)
    if not np.array_equal(p[ids], before) or not np.all((travel > 0) & (travel <= .06)):
        raise ValueError('Unexpected roof terminal positions')

    faces = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    moved = np.zeros(len(p), bool)
    moved[ids] = True
    hit = moved[faces].any(1)
    mat = arr(m, 'loop_triangles', 'material_index', len(faces), np.int32)
    if hit.sum() != 116 or any(m.materials[i].name != 'Matte' for i in np.unique(mat[hit])):
        raise ValueError('Roof terminal reached a protected face')
    t = faces[hit]
    p[ids] = after
    a, b, c = p[t].astype(float).transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    outward = -.22 * normal[:, 0] + .60 * np.sign(a[:, 1]) * normal[:, 1] + .77 * normal[:, 2]
    if not np.all(outward > 0):
        raise ValueError('Folded roof terminal')

    # A moved triangle affects the normals at all three vertices, not just the moved ones.
    lv = arr(m, 'loops', 'vertex_index', len(m.loops), np.int32)
    starts = arr(m, 'polygons', 'loop_start', len(m.polygons), np.int32)
    sizes = arr(m, 'polygons', 'loop_total', len(m.polygons), np.int32)
    active = np.isin(lv, np.unique(t))
    fan = np.repeat(np.logical_or.reduceat(active, starts), sizes)
    m.vertices.foreach_set('co', p.ravel())
    m.update()
    update_paint(obj, studio_mask(), fan)
    bpy.context.view_layer.update()
    print('Roof terminals: moved', len(ids), 'peak mm', travel.max(), flush=True)


def pressing_data(obj, fit):
    from backlight import arr, check_surface

    m = obj.data
    body = obj.name == 'body'
    if not obj.matrix_world.is_identity or m.has_custom_normals != body:
        raise ValueError('Unexpected pillar transform or normal layer')
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    faces = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    material = arr(m, 'polygons', 'material_index', len(m.polygons), np.int32)
    q = p.copy()
    mirror = np.array([1, -1, 1])
    if body:
        ids = fit['body']
        if (ids.shape != (64, 2) or ids.dtype.kind not in 'iu' or ids.min() < 0 or ids.max() >= len(p)
                or np.unique(ids).size != ids.size or fit['crown'].shape != (64, 2, 3)):
            raise ValueError('Unexpected pillar crown pairs')
        q[ids] = fit['crown']
        d = q[ids] - p[ids]
        if (np.linalg.norm(p[ids[:, 0]] * mirror - p[ids[:, 1]], axis=1).max() > .001
                or not np.array_equal(d[:, 0] * mirror, d[:, 1]) or q[ids, 2].max() >= 40.04):
            raise ValueError('Asymmetric pillar or protected header')
        poly, target = fit['wall'], 11
        count, limit, ntri = 128, .12, 346
    else:
        # Two skins of 17 rails and a folded channel; the clipped vertices
        # on the two sides have different parents, not a fixed mirror offset.
        grid = np.arange(8602).reshape(17, 253, 2)[:, :156]
        ids = np.r_[grid.ravel(), 8602:8914]
        edge, w = fit['edge'], fit['weight']
        if (obj.name != 'win_return' or len(p) != 19012 or fit['shell'].shape != (len(ids), 3)
                or not np.array_equal(p[ids] * mirror, p[ids + 9108])
                or edge.shape != (796, 2) or edge.dtype.kind not in 'iu' or edge.min() < 0 or edge.max() >= 18216
                or w.shape != (796,) or not np.all((w > 0) & (w < 1))):
            raise ValueError('Unexpected windscreen return section')
        a, b = edge.T
        if np.linalg.norm(p[a] + w[:, None] * (p[b] - p[a]) - p[18216:], axis=1).max() > .000003:
            raise ValueError('Clipped return no longer on its parent edge')
        q[ids] = fit['shell']
        q[ids + 9108] = q[ids] * mirror
        q[18216:] = (q[a] + w[:, None] * (q[b] - q[a])).astype(np.float32)
        poly, target = fit['channel'], fit['material']
        if target.shape != poly.shape or not np.isin(target, [2, 17]).all():
            raise ValueError('Invalid return material')
        count, limit, ntri = 12028, 1.37, 24124
    if (poly.shape != (1631 if body else 3490,) or poly.dtype.kind not in 'iu'
            or poly[0] < 0 or poly[-1] >= len(material) or not (poly[1:] > poly[:-1]).all()
            or not np.isin(material[poly], [0] if body else [1, 17]).all() or np.any(material[poly] == target)):
        raise ValueError('Invalid pillar seal boundary')
    material[poly] = target
    moved = check_surface(p, q, faces)
    peak = np.linalg.norm(q[moved] - p[moved], axis=1).max(initial=0)
    if moved.sum() != count or moved[faces].any(1).sum() != ntri or not 0 < peak <= limit:
        raise ValueError('Unexpected pillar footprint or travel')
    return q, faces, moved, material, poly, peak


def pressing(obj, data):
    from backlight import arr, shoulder_directions, studio_mask, update_paint, write_normals

    q, faces, moved, material, poly, peak = data
    m = obj.data
    lv = arr(m, 'loops', 'vertex_index', len(m.loops), np.int32)
    starts = arr(m, 'polygons', 'loop_start', len(m.polygons), np.int32)
    sizes = arr(m, 'polygons', 'loop_total', len(m.polygons), np.int32)
    if m.has_custom_normals:
        cn = arr(m, 'corner_normals', 'vector', len(lv), np.float32, 3)
        enc = arr(m.attributes['custom_normal'], 'data', 'value', len(lv), np.int16, 2)
    m.vertices.foreach_set('co', q.astype(np.float32).ravel())
    m.update()
    bpy.context.view_layer.update()
    if not np.array_equal(faces, arr(m, 'loop_triangles', 'vertices', len(faces), np.int32, 3)):
        raise ValueError('Pillar triangulation changed')
    if m.has_custom_normals:
        use = moved[lv]
        ids, ix = np.unique(lv[use], return_inverse=True)
        measured = shoulder_directions(q, faces, ids)[ix.ravel()]
        keep = (cn[use] * measured).sum(1) > .84
        cn[use] = np.where(keep[:, None], measured, cn[use])
        write_normals(m, cn, enc, use)
    m.polygons.foreach_set('material_index', material)
    m.update()
    # A moved corner affects the normal at every corner of its polygon,
    # including the opposite corner of a quad across the tessellation diagonal.
    fan = moved.copy()
    fan[lv[np.repeat(np.logical_or.reduceat(moved[lv], starts), sizes)]] = True
    paint = np.logical_or.reduceat(fan[lv], starts)
    paint[poly] = True
    update_paint(obj, studio_mask(), np.repeat(paint, sizes))
    bpy.context.view_layer.update()
    print('Pillar', obj.name, 'moved', moved.sum(), 'peak mm', peak, flush=True)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[:1] in (['terminal'], ['pressing']):
        import hashlib

        if len(a) != 2:
            raise SystemExit(__doc__)
        out = Path(a[1]).resolve()
        source = {'terminal': '606fd37aa5b7473f647a71945c24dea6f89a0d94621327a49a70998be6b5ca14',
                  'pressing': '63a68bf95134f6beb9c5aa64c55fd2ee1b4e936f4f5b40fa37d8d220ce271ae1'}[a[0]]
        if out.suffix != '.blend' or out.exists() or hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() != source:
            raise ValueError('Use the specified input study and a new output file')
        if a[0] == 'terminal':
            terminal_fair(bpy.data.objects['body'])
        else:
            import os
            sys.path[:0] = [str(Path(__file__).resolve().parent), os.environ['ANTARES_BPYLIB']]
            path = REF / 'pillar-section.npz'
            if hashlib.sha256(path.read_bytes()).hexdigest() != 'ab64e86b3702b31d5972e63555078a85fc95d42503640cb8f46233b58c5993d9':
                raise ValueError('Unexpected pillar section table')
            with np.load(path) as fit:
                parts = [bpy.data.objects[key] for key in ('body', 'win_return')]
                data = [pressing_data(obj, fit) for obj in parts]
            for obj, patch in zip(parts, data):
                pressing(obj, patch)
        bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
        return
    if a[0] != 'build': raise SystemExit(__doc__)
    out = Path(a[1]).resolve(); mode = a[2]; flags = set(a[3:])
    if mode not in MODES: raise SystemExit('unknown mode ' + mode)
    if flags - {'bsnap'}: raise SystemExit('unknown flag ' + ' '.join(sorted(flags - {'bsnap'})))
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

    info = {}; rimm = mode == 'rim' or mode.startswith('ctl_rim'); old = snapped = None; tub = bpy.data.objects[RM['glass_object']]
    if mode in ('sil', 'arc', 'cand') or (mode.startswith('ctl_') and not rimm):
        info = deform(mode in ('sil', 'cand') or mode.startswith('ctl_'), mode in ('arc', 'cand') or mode.startswith('ctl_'))
    body = bpy.data.objects[SL['object']]
    RM['bsnap'] = 'bsnap' in flags  # opt-in, not shipped (P36 v3: it breaks rim_cover rows 43-43.75 and darkens the seal edge)
    if rimm and mode != 'ctl_rimbase': info['rim'], old, snapped = rim_rebuild(tub)
    if mode in ('ctl_rimvert', 'ctl_rimface'):  # one new rim vertex raised CTL_RAISE_MM along n / one new face deleted
        st_ = rim_state(tub); new = np.where(old < 0)[0]; side1 = new[st_['sd'][new] > 0]
        cq = c_out_fn()(np.array([RM['ctl_s']])) + (RM['ctl_face_dc'] if mode == 'ctl_rimface' else 0.0)  # face: on the open sheet
        quv = uv_of(np.array([RM['ctl_s']]), cq, st_['TT'], st_['s2'], st_['NN'])[0]
        k = int(side1[np.argmin(np.linalg.norm(st_['UVN'][side1, :2] - quv, axis=1))])
        if mode == 'ctl_rimvert': tub.data.vertices[k].co += Vector(N_.tolist()) * RM['ctl_raise_mm']; tub.data.update()
        else:
            import bmesh
            bm = bmesh.new(); bm.from_mesh(tub.data); bm.verts.ensure_lookup_table()
            gf = [f for f in bm.verts[k].link_faces if f.material_index in set(st_['gi'])]  # a glass face, not the channel
            bmesh.ops.delete(bm, geom=[max(gf, key=lambda f: f.calc_area())], context='FACES_ONLY')
            bm.to_mesh(tub.data); bm.free(); tub.data.update()
        info['ctl_vertex'] = [k, np.round(st_['co'][k], 3).tolist()]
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
    mv_out = 0; moved = 0; mv_obj = {}; rim_mv = {}
    for o in meshes:
        mw = np.array(o.matrix_world); c1 = verts(o.data) @ mw[:3, :3].T + mw[:3, 3]; n0 = len(co0[o.name])
        if o is tub and old is not None:  # rim rebuild: survivors by their old index, removed and new vertices in the zone
            sv = old >= 0; gone = np.setdiff1d(np.arange(n0), old[sv]); d = np.abs(c1[sv] - co0[o.name][old[sv]]).max(axis=1) > 0
            moved += int(d.sum()); mv_out += int((d & ~in_zone(co0[o.name][old[sv]])).sum()) + int((~in_zone(co0[o.name][gone])).sum()) + int((~in_zone(c1[~sv])).sum())
            rim_mv = dict(tub_moved=int(d.sum()), not_snapped=sorted(set(old[sv][d].tolist()) - set(snapped))[:5], removed=len(gone), new=int((~sv).sum()))
            continue
        if len(c1) < n0: mv_out += 10 ** 9; continue
        d = np.abs(c1[:n0] - co0[o.name]).max(axis=1) > 0; moved += int(d.sum()); mv_obj[o.name] = int(d.sum())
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
    if rimm:  # the trace-based facet replaces the legacy one (kept in the line as legacy_deg)
        TRc = rim_cover(S, m7, R, sil, RM['ctl_drop_rows'] if mode == 'ctl_rimcov' else None)
        g['seal_facet'] = dict(**rim_facet(TRc), legacy_deg=fc[0], legacy_row=fc[1])
        g['rim_cover'] = rim_cover_gate(TRc); g['rim_front'] = rim_front_gate(TRc)
        g['rim_normal'] = rim_normal_gate(tub); g['rim_hole'] = rim_hole_gate(S, tub); g['rim_cross'] = rim_cross_gate(tub)
        g['rim_shade'] = rim_shade_gate(S, tub, scratch)
        if RM['bsnap'] or mode == 'ctl_rimstep': g['rim_bsnap'] = rim_bsnap_gate(tub)
        g['rim_step'] = rim_step_gate(S, tub, scratch)
        others = {k: v for k, v in mv_obj.items() if v}
        g['rim_moved'] = dict(**rim_mv, other_objects=others, ok=not others and not rim_mv.get('not_snapped'))
        out.with_suffix('.trace.json').write_text(json.dumps({sd: [[k] + ([None] if v is None else [v[0], v[1].tolist(), v[2] and [v[2][0], v[2][1], v[2][2].tolist()], v[3].tolist()])
                                                                for k, v in sorted(tr.items())] for sd, tr in TRc.items()}))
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
    need = [k for k in COMMON + sum((FLAG_GATES[f] for f in FLAG_GATES if mode in (f, 'cand')), []) if k in g]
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
        known = []
        for k in res['failed']:
            kf = CFG.get('known_fail', {}).get(k)
            if kf is None: continue
            if isinstance(kf, str): kf = dict(reason=kf)
            lim = kf.get('at', {}).get(mode); val = g[k].get(kf.get('key')) if lim is not None else None
            if lim is not None and (val is None or val > lim):  # a known fail may not get worse
                print('KNOWN FAIL WORSE %s: %s = %s > %s' % (k, kf['key'], val, lim)); continue
            known.append(k); print('KNOWN FAIL %s (%s %s <= %s): %s' % (k, kf.get('key', ''), val, lim, kf['reason']))
        if set(res['failed']) - set(known): print('FAILED', sorted(set(res['failed']) - set(known))); sys.exit(1)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if a and a[0] == 'preview':
        print('INFO', deform(a[1] in ('sil', 'cand'), a[1] in ('arc', 'cand'))); bpy.ops.wm.save_as_mainfile(filepath=a[2], compress=True)
    else: main()
