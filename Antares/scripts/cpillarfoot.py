"""C-pillar panel fairing (owner R55, critic R48 S05). The panel between the rear-window seal and the rear door frame,
from the roof to its foot on the rear quarter, is refitted on both sides as one fair surface.

Ruling A (Step 146, the current method; numbers in cpillarfoot.json "warp"):

    Blender -b BASE.blend --python-exit-code 1 -P cpillarfoot.py -- buildA OUT.blend [cand|ctl_dent|ctl_step]
    Blender -b ANY.blend  --python-exit-code 1 -P cpillarfoot.py -- measureA OUT.json WARP.npz
    Blender -b ANY.blend  --python-exit-code 1 -P cpillarfoot.py -- renders OUTDIR TAG:CAMERA:solid|zebra|sil:SCALE,...
    python3 cpillarfoot.py gatesA BASE.json CAND.json BASE_RENDERS CAND_RENDERS WARP.npz OUT.gates.json TAG

The panel's twist is evened out by moving its two seal edges along the +y frame normal (door-frame edge <= .30 mm,
rear-window edge <= .10 mm; C2 B-splines along the panel axis s times a quintic value / cubic tilt profile across), and
the panel interior R is the G1 biharmonic fill (bonnetcorner Step 143 operator) of the moved ring. The ring is taken
on the skin only: cells that drop into the door gap and unpainted seal-lip cells are continued from the skin. Every
mesh vertex in the slab around the skin (body, seal, door-frame chrome, glass tub, rear surround) moves with the same
field along the normal, so the seals and the door frame stay seated. The -y side receives the mirrored field.

v1 (local section patches, superseded by ruling A; body skin only, no faces added or removed):

    Blender -b BASE.blend --python-exit-code 1 -P cpillarfoot.py -- build OUT.blend [cand|ctl_bump|ctl_tear|ctl_cross|ctl_leak]
    Blender -b ANY.blend  --python-exit-code 1 -P cpillarfoot.py -- measure OUT.json
    Blender -b ANY.blend  --python-exit-code 1 -P cpillarfoot.py -- render OUT.png CAMERA [solid|zebra] [scale]
    python3 cpillarfoot.py gates BASE.json CAND.json OUT.gates.json

Method. In a local frame per side (agents/ref/cpillarfoot.json; the -y side mirrors the +y frame) the body skin is read
as a height field along the frame normal on a 0.1 mm grid. A cell is valid when it hits the body first (nothing else
lies on it), and its normal is within slope_max_deg of the frame normal; rebates, the seal and the frame are invalid.
The zone weight W is a cosine plateau along and across the panel axis, times a ramp from edge_keep_mm[0] to [1] away
from any invalid cell. All cells with W > 0 are solved as a smoothing spline (data term 1, bending term length_mm^4
times the squared Laplacian); every other cell is held. The new field is H + W (spline - H), and each body vertex on
the skin moves along the frame normal to it.

Cameras: owner55 is the owner's R55 viewport (fitted, +y pillar); NAME-M is NAME mirrored to the other side; cNN are
the blend's timeline markers; anything else is agents/ref/cameras/NAME.json.
"""
import sys, json, math, hashlib, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
REF = HERE.parent / 'agents' / 'ref'
CFG = json.loads((REF / 'cpillarfoot.json').read_text())
SIDES = ('P', 'N')


def log(*a):
    print('CPF', *a, flush=True)


def ramp(t):
    t = np.clip(t, 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * t)


def plateau(x, a0, a1, b1, b0):
    return ramp((x - a0) / (a1 - a0)) * (1 - ramp((x - b1) / (b0 - b1)))


def frame(side):
    s = 1.0 if side == 'P' else -1.0
    c0 = np.array(CFG['frame']['origin'], float) * [1, s, 1]
    n0 = np.array(CFG['frame']['normal'], float) * [1, s, 1]
    n0 /= np.linalg.norm(n0)
    eu = np.array([1.0, 0, 0]) - n0 * n0[0]; eu /= np.linalg.norm(eu)
    ev = np.cross(n0, eu) * s      # mirrored, so (u, v) name the same point on both sides
    return c0, n0, eu, ev


def grid():
    F = CFG['field']; g = F['grid_mm']
    return np.arange(F['u'][0], F['u'][1] + 1e-9, g), np.arange(F['v'][0], F['v'][1] + 1e-9, g)


def axis_st(u, v):
    Z = CFG['zone']; a = math.radians(Z['axis_deg']); u0, v0 = Z['axis_origin_uv']
    du, dv = u - u0, v - v0
    return du * math.cos(a) + dv * math.sin(a), -du * math.sin(a) + dv * math.cos(a)


def zone_box(u, v):
    Z = CFG['zone']; s, t = axis_st(u, v)
    return plateau(s, *Z['s']) * plateau(t, *Z['t'])


def dist_cells(invalid, nmax):
    d = np.full(invalid.shape, float(nmax)); cur = invalid.copy(); d[cur] = 0
    for k in range(1, nmax + 1):
        p = np.pad(cur, 1); nxt = cur.copy()
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                if dj * dj + di * di == 2 and k % 2:
                    continue        # alternate 4- and 8-neighbour steps: an octagonal (near-Euclidean) distance
                nxt |= p[1 + dj:1 + dj + cur.shape[0], 1 + di:1 + di + cur.shape[1]]
        d[nxt & ~cur] = k; cur = nxt
    return d


def lap(h, g):
    out = np.zeros_like(h)
    out[1:-1, 1:-1] = (h[2:, 1:-1] + h[:-2, 1:-1] + h[1:-1, 2:] + h[1:-1, :-2] - 4 * h[1:-1, 1:-1]) / (g * g)
    return out


def lapT(r, g):
    out = -4 * r.copy()
    out[1:, :] += r[:-1, :]; out[:-1, :] += r[1:, :]; out[:, 1:] += r[:, :-1]; out[:, :-1] += r[:, 1:]
    return out / (g * g)


def fair(H, valid, W, wd=None, g=None, length=None):
    """smoothing spline on cells with W > 0, others held: (D + lam P L'L P) e = -lam P L'L H, D = data weight
    (1, or wd: 0 inside a hole, which is then filled as a thin plate from its rim)"""
    F = CFG['fair']; g = g or CFG['field']['grid_mm']; lam = (length or F['length_mm']) ** 4
    v = valid.astype(bool)
    rows = np.zeros_like(v)
    rows[1:-1, 1:-1] = v[1:-1, 1:-1] & v[2:, 1:-1] & v[:-2, 1:-1] & v[1:-1, 2:] & v[1:-1, :-2]
    free = (W > 0) & v
    H0 = np.where(v, H, 0.0)
    D = 1.0 if wd is None else np.maximum(wd, 1e-6)
    A = lambda e: np.where(free, D * e + lam * lapT(np.where(rows, lap(e, g), 0), g), 0)
    b = np.where(free, -lam * lapT(np.where(rows, lap(H0, g), 0), g), 0)
    e = np.zeros_like(H0); r = b - A(e); p = r.copy(); rr = (r * r).sum(); b2 = max((b * b).sum(), 1e-30)
    it = 0
    for it in range(F['cg_iters']):
        Ap = A(p); al = rr / (p * Ap).sum(); e += al * p; r -= al * Ap
        rn = (r * r).sum()
        if rn / b2 < F['cg_tol']:
            break
        p = r + (rn / rr) * p; rr = rn
    return H0 + e, dict(iters=it + 1, rel_res=float(math.sqrt(rn / b2)), free=int(free.sum()))


def bilinear(us, vs, A, u, v):
    g = us[1] - us[0]
    fi = (u - us[0]) / g; fj = (v - vs[0]) / g
    i0 = np.clip(np.floor(fi).astype(int), 0, len(us) - 2); j0 = np.clip(np.floor(fj).astype(int), 0, len(vs) - 2)
    ti = np.clip(fi - i0, 0, 1); tj = np.clip(fj - j0, 0, 1)
    return (A[j0, i0] * (1 - ti) * (1 - tj) + A[j0, i0 + 1] * ti * (1 - tj) +
            A[j0 + 1, i0] * (1 - ti) * tj + A[j0 + 1, i0 + 1] * ti * tj)


# ---------------------------------------------------------------- Blender side

def patch_frame(P, side):
    """Site frame of one local patch: origin, outward normal n, section direction t, b = n x t (mirrored for -y)."""
    m = np.array([1, 1 if side == 'P' else -1, 1], float)
    c0 = np.array(P['origin'], float) * m; n = np.array(P['normal'], float) * m; n /= np.linalg.norm(n)
    t = np.array(P['t'], float) * m; t -= t.dot(n) * n; t /= np.linalg.norm(t)
    b = np.cross(n, t) * m[1]
    return c0, n, t, b


def patch_axes(P):
    g = P['grid_mm']; X = np.arange(P['x'][0], P['x'][3] + 1e-9, g); Y = np.arange(P['y'][0], P['y'][3] + 1e-9, g)
    return X, Y


def in_patch(co, P, side, pad=0.0):
    c0, n, t, b = patch_frame(P, side); r = co - c0
    x, y, h = r @ t, r @ b, r @ n
    return (x > P['x'][0] - pad) & (x < P['x'][3] + pad) & (y > P['y'][0] - pad) & (y < P['y'][3] + pad) & (np.abs(h) < 1.5 + pad)


def in_zone(co, side, pad=0.0):
    k = np.zeros(len(co), bool)
    for P in CFG['patches']:
        k |= in_patch(co, P, side, pad)
    return k


def patch_field(P, side):
    """Body skin as heights along the site normal; valid = first hit is body, within slope_max_deg, near the site."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    S = bpy.context.scene; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(bpy.data.objects['body'], dg)
    c0, n, t, b = patch_frame(P, side); X, Y = patch_axes(P); up = P['ray_up_mm']
    H = np.full((len(Y), len(X)), np.nan); C = np.zeros_like(H); first = np.zeros(H.shape, bool); nd = Vector(-n)
    for j, y in enumerate(Y):
        for i, x in enumerate(X):
            o = Vector(c0 + t * x + b * y + n * up)
            loc, nor, idx, d = bvh.ray_cast(o, nd, 2 * up)
            if loc is None:
                continue
            H[j, i] = np.dot(np.array(loc) - c0, n); C[j, i] = np.dot(np.array(nor), n)
            h2, l2, n2, i2, ob, _ = S.ray_cast(dg, o, nd, distance=2 * up)
            first[j, i] = h2 and ob.name == 'body' and (l2 - loc).length < 1e-4
    valid = ~np.isnan(H) & (C >= math.cos(math.radians(P['slope_max_deg']))) & first
    return X, Y, H, valid


def patch_weights(P, X, Y, valid):
    """window W (plateau in x and y times a ramp away from invalid cells) and data weight wd (0 inside the hole)"""
    g = P['grid_mm']; ek = P['edge_keep_mm']
    d = dist_cells(~valid, int(math.ceil(ek[1] / g)) + 2) * g
    U, V = np.meshgrid(X, Y)
    W = np.where(valid, plateau(U, *P['x']) * plateau(V, *P['y']) * ramp((d - ek[0]) / (ek[1] - ek[0])), 0.0)
    hc = P['hole']; e = np.hypot((U - hc['centre'][0]) / hc['radii'][0], (V - hc['centre'][1]) / hc['radii'][1])
    wd = ramp((e - 1.0) / hc['soft'])
    return W, wd


def patch_apply(co, P, side, gain=1.0):
    """Fill the hole of one patch as a thin plate from its rim (data held outside at the patch's spline length)."""
    import bpy
    X, Y, H, valid = patch_field(P, side)
    W, wd = patch_weights(P, X, Y, valid)
    if P.get('mode') == 'poly':
        # target = the skin's own quadratic-in-x (along the section) x quadratic-in-y fit over the shoulder band
        Q = P['poly']; xc, yc = Q['centre']; U, V = np.meshgrid(X, Y)
        band = valid & (np.abs(U - xc) >= Q['fit_x'][0]) & (np.abs(U - xc) <= Q['fit_x'][1]) & (np.abs(V - yc) <= Q['fit_y'])
        basis = lambda x, y: np.stack([(x - xc) ** i * (y - yc) ** j for i in range(3) for j in range(Q['deg_y'] + 1)], -1)
        cf = np.linalg.lstsq(basis(U[band], V[band]), H[band], rcond=None)[0]
        Hf = np.where(valid, basis(U, V) @ cf, H)
        W = W * plateau(U - xc, -Q['blend_x'][1], -Q['blend_x'][0], Q['blend_x'][0], Q['blend_x'][1])
        info = dict(fit_cells=int(band.sum()), fit_rms=round(float(np.sqrt(np.mean((basis(U[band], V[band]) @ cf - H[band]) ** 2))), 4))
    else:
        Hf, info = fair(H, valid, W, wd=wd, g=P['grid_mm'], length=P['length_mm'])
    c0, n, t, b = patch_frame(P, side)
    k = np.nonzero(in_patch(co, P, side))[0]
    r = co[k] - c0; x, y, h = r @ t, r @ b, r @ n
    top = bilinear(X, Y, np.nan_to_num(H, nan=-99.0), x, y)
    okc = bilinear(X, Y, valid.astype(float), x, y) > 1 - 1e-9
    Wv = np.where(okc & (np.abs(h - top) < P['on_skin_mm']), bilinear(X, Y, W, x, y), 0.0)
    dz = np.nan_to_num(Wv * (bilinear(X, Y, np.nan_to_num(Hf), x, y) - h) * gain)
    m = np.abs(dz) > 1e-7
    co[k[m]] += dz[m, None] * n[None, :]
    me = bpy.data.objects['body'].data; me.vertices.foreach_set('co', co.ravel()); me.update()
    return dict(info, moved=int(m.sum()), max_mm=round(float(np.abs(dz).max()), 4) if len(dz) else 0,
                up_mm=round(float(dz.max()), 4) if len(dz) else 0, down_mm=round(float(dz.min()), 4) if len(dz) else 0)



def lip_profile(rg, body, bead, is_body, co, u, n, r):
    """rearglass.lip_steps for one ring: (step, bump, bead height at the edge junction, edge s)."""
    L = rg.CFG['flush']['gates']; lip = co[r, rg.CFG['lip_vertex']]; se = (co[r, rg.CFG['outer_vertex'] - 1] - lip) @ u[r]
    c = rg.skin_fit(body, lip, u[r], n[r], se, L['lip_fit'])
    ss = np.arange(se - L['lip_band_mm'], se + 0.02, 0.01)
    hv, fi = rg.heights(bead, lip, u[r], n[r], ss)
    ok = (fi >= 0) & is_body[np.maximum(fi, 0)]
    if c is None or not ok.any():
        return None
    sk = np.polyval(c, ss); j = ok & (ss >= se - L['junction_mm'])
    jj = j if j.any() else ok
    step = (hv[jj] - sk[jj]).max()
    d = hv[ok] - sk[ok]; s0, s1 = ss[ok][0], se + L['chord_out_mm']
    bump = (d - d[0] * (s1 - ss[ok]) / (s1 - s0)).max()
    return float(step), float(bump), float(hv[jj].max()), float(se)


def bead_seat():
    """Seat the rear-window bead's outer edge on the skin at each pillar foot (R55 audit: at the deck corners the
    bead's outer wall stands proud of the skin). Per ring of the foot zones (+ pad), weighted along the rings by the
    ring's base lip (none at <= lip_from_mm, full at >= lip_full_mm, smoothed over smooth_rings): the underside
    vertices (lower_under) drop to eps_bot_mm above the skin under them; the outer top edge (outer_vertex - 1) drops
    to eps_top_mm above the skin and t_min_mm above the new underside; the top vertices lower_from.. between lip and
    edge drop by the edge's drop times their in-profile position over the edge's, each capped by its own skin and
    underside clearance. The lip vertex, the glass side and the body do not move; nothing goes into the paint."""
    import bpy
    sys.path.insert(0, str(HERE))
    import rearglass as rg
    rg.bpy = bpy
    C = CFG['bead']['seat']; ov = rg.CFG['outer_vertex']; lk = rg.CFG['lip_vertex']; ke = ov - 1
    o = bpy.data.objects[rg.CFG['surround']]; me = o.data; M = np.array(o.matrix_world); Rm, Tm = M[:3, :3], M[:3, 3]
    lo = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', lo)
    co = (lo.reshape(-1, 3) @ Rm.T + Tm).reshape(rg.N_RING, rg.N_PROF, 3)
    t, u, n = rg.bead_frames(co)
    mi = np.zeros(len(me.polygons), dtype=np.int32); me.polygons.foreach_get('material_index', mi)
    is_body = mi == rg.slot(o, rg.CFG['body_mat'])
    body, bead = rg.world_bvh(bpy.data.objects['body']), rg.world_bvh(o)
    rings = np.array(sorted({r % rg.N_RING for a, b in CFG['bead']['foot_rings'].values()
                             for r in range(a - C['pad_rings'], b + C['pad_rings'] + 1)}))
    lipv = np.zeros(rg.N_RING)
    for r in rings:
        p = lip_profile(rg, body, bead, is_body, co, u, n, r)
        lipv[r] = max(p[0], p[1]) if p else 0.0
    g = np.exp(-0.5 * (np.arange(-3 * C['smooth_rings'], 3 * C['smooth_rings'] + 1) / C['smooth_rings']) ** 2); g /= g.sum()
    bl = np.clip((lipv - C['lip_from_mm']) / (C['lip_full_mm'] - C['lip_from_mm']), 0, 1)
    bl = np.convolve(np.r_[bl[-len(g):], bl, bl[:len(g)]], g, 'same')[len(g):-len(g)]
    clr0 = lambda p, r: -rg.heights(body, p, u[r], n[r], np.zeros(1), top=1.0, depth=2.0)[0][0]  # skin below p, mm

    def clr(r, k):
        # skin clearance of vertex (r, k) and of its half-edges to the profile and ring neighbours (the faces must clear)
        c = [clr0(co[r, k], r)]
        for r2, k2 in ((r, k - 1), (r, k + 1), ((r - 1) % rg.N_RING, k), ((r + 1) % rg.N_RING, k)):
            if 0 <= k2 < rg.N_PROF and C.get('seg_samples', 0):
                for f in np.linspace(0, 0.5, C['seg_samples'] + 1)[1:]:
                    p = co[r, k] + f * (co[r2, k2] - co[r, k]); h0 = (p - co[r, k]) @ n[r]
                    c.append(clr0(p, r) + h0)
        c = [x for x in c if not np.isnan(x)]
        return min(c) if c else np.nan
    edge_drop = np.zeros(rg.N_RING); edge_cap = np.zeros(rg.N_RING); under = {}
    for r in rings:
        if bl[r] < 1e-3:
            continue
        du = {}
        for k in C['lower_under']:
            c = clr(r, k); du[k] = bl[r] * max(0.0, c - C['eps_bot_mm']) if not np.isnan(c) else 0.0
        under[r] = du
        c = clr(r, ke); hu = min(((co[r, k] - co[r, ke]) @ n[r]) - du[k] for k in C['lower_under'])  # new underside, rel. edge
        cap = min(c - C['eps_top_mm'] if not np.isnan(c) else 9.0, -hu - C['t_min_mm'])
        edge_cap[r] = max(0.0, cap); edge_drop[r] = bl[r] * edge_cap[r]
    sm = np.convolve(np.r_[edge_drop[-len(g):], edge_drop, edge_drop[:len(g)]], g, 'same')[len(g):-len(g)]
    edge_drop = np.minimum(np.maximum(sm, 0), edge_cap)
    moved = 0; top = 0.0
    for r in under:
        lip = co[r, lk]; se = (co[r, ke] - lip) @ u[r]; d0 = edge_drop[r]
        for k, d in under[r].items():
            co[r, k] -= n[r] * d
        # underside line (lip side k13 .. edge side k12), heights along n
        ul = [(float((co[r, k] - lip) @ u[r]), float((co[r, k] - lip) @ n[r])) for k in C['underside_line']]
        us_, uh = zip(*sorted(ul))
        for k in range(C['lower_from'], ke + 1):
            s_k = float((co[r, k] - lip) @ u[r]); a = float(np.clip(s_k / se, 0, 1)); dk = d0 * a
            c = clr(r, k)
            if not np.isnan(c):
                dk = min(dk, max(0.0, c - C['eps_top_mm']))
            hk = float((co[r, k] - lip) @ n[r]); dk = min(dk, max(0.0, hk - np.interp(s_k, us_, uh) - C['t_min_mm']))
            co[r, k] -= n[r] * dk; moved += dk > 1e-6; top = max(top, dk)
    lo = (co.reshape(-1, 3) - Tm) @ np.linalg.inv(Rm).T
    me.vertices.foreach_set('co', lo.ravel()); me.update()
    rep = dict(rings=len(under), moved=int(moved), edge_drop_max=round(float(edge_drop.max()), 4),
               worst=int(edge_drop.argmax()), lip_base_max=round(float(lipv.max()), 4))
    log('bead_seat', rep)
    return rep


def body_field(side):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    b = bpy.data.objects['body']; bvh = BVHTree.FromObject(b, dg)
    c0, n0, eu, ev = frame(side); F = CFG['field']
    us, vs = grid()
    H = np.full((len(vs), len(us)), np.nan); C = np.zeros_like(H); first = np.zeros(H.shape, bool)
    nn = Vector(-n0)
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            o = Vector(c0 + eu * u + ev * v + n0 * F['ray_up_mm'])
            loc, nor, idx, d = bvh.ray_cast(o, nn, F['ray_len_mm'])
            if loc is None:
                continue
            H[j, i] = np.dot(np.array(loc) - c0, n0); C[j, i] = abs(np.dot(np.array(nor), n0))
            h2, l2, n2, i2, ob, _ = S.ray_cast(dg, o, nn, distance=F['ray_len_mm'])
            first[j, i] = h2 and ob.name == 'body' and (l2 - loc).length < 1e-4
    valid = ~np.isnan(H) & (C >= math.cos(math.radians(F['slope_max_deg']))) & first
    return us, vs, H, valid


def weights(us, vs, valid):
    g = CFG['field']['grid_mm']; ek = CFG['zone']['edge_keep_mm']
    d = dist_cells(~valid, int(math.ceil(ek[1] / g)) + 2) * g
    U, V = np.meshgrid(us, vs)
    return np.where(valid, zone_box(U, V) * ramp((d - ek[0]) / (ek[1] - ek[0])), 0.0)


def coords(me):
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def build(out, var):
    import bpy, bmesh
    from mathutils import Vector
    t0 = time.time()
    b = bpy.data.objects['body']; me = b.data
    assert b.matrix_world == b.matrix_world.Identity(4) and not b.modifiers
    co = coords(me); new = co.copy(); rep = {}
    gain = {'ctl_bump': -2.0}.get(var, 1.0)
    for P in CFG['patches']:
        for side in SIDES:
            rep[P['id'] + '/' + side] = patch_apply(new, P, side, gain)
            log(P['id'], side, rep[P['id'] + '/' + side])
    new[:] = coords(me)
    rep['bead_seat'] = bead_seat() if CFG['bead']['seat'].get('enabled', True) and var != 'noseat' else 'off'
    K = CFG['controls']
    if var == 'ctl_cross':
        c = K['ctl_cross']; P = CFG['patches'][1]; _, n, _, _ = patch_frame(P, 'P')
        k = np.linalg.norm(co - np.array(c['centre']), axis=1) < c['radius_mm']
        new[k] += c['push_mm'] * n; log('ctl_cross moved', int(k.sum()))
    if var == 'ctl_leak':
        k = (np.abs(co[:, 0] + 40.0) < 0.4) & (co[:, 2] > 25)
        assert not (in_zone(co[k], 'P') | in_zone(co[k], 'N')).any()
        new[k, 2] += 0.05; log('ctl_leak moved', int(k.sum()))
    if var == 'ctl_shoulder':
        c = K['ctl_shoulder']; n = np.array(c['normal']); c0 = np.array(c['centre'])
        d = np.linalg.norm(co - c0, axis=1); r0, r1 = c['radius_mm']
        w = 1 - ramp((d - r0) / (r1 - r0)); k = (w > 0) & (np.abs((co - c0) @ n) < 0.5)
        new[k] += c['push_mm'] * w[k, None] * n; log('ctl_shoulder moved', int(k.sum()))
    me.vertices.foreach_set('co', new.ravel()); me.update()
    if var == 'ctl_normals':
        cn = np.empty(len(me.corner_normals) * 3); me.corner_normals.foreach_get('vector', cn)
        me.vertices.foreach_set('co', co.ravel()); me.update()
        me.normals_split_custom_set(cn.reshape(-1, 3).tolist()); me.update()
        log('ctl_normals: base positions, candidate corner normals')
    if var == 'ctl_tear':
        c = K['ctl_tear']; bm = bmesh.new(); bm.from_mesh(me); cen = Vector(c['centre'])
        fs = [f for f in bm.faces if (f.calc_center_median() - cen).length < c['radius_mm']]
        bmesh.ops.delete(bm, geom=fs, context='FACES_ONLY')
        bm.to_mesh(me); bm.free(); me.update(); log('ctl_tear deleted', len(fs))
    bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=False)
    Path(out).with_suffix('.build.json').write_text(json.dumps(dict(variant=var, sides=rep), indent=1))
    log('saved', out, '%.1fs' % (time.time() - t0))


# ---------------------------------------------------------------- cameras, rays

def camera(name):
    import bpy
    from mathutils import Vector, Quaternion, Matrix
    S = bpy.context.scene
    mirror = name.endswith('-M'); base = name[:-2] if mirror else name
    if 'cpf_cam' in bpy.data.objects:
        O = bpy.data.objects['cpf_cam']; C = O.data
    else:
        C = bpy.data.cameras.new('cpf_cam'); O = bpy.data.objects.new('cpf_cam', C); S.collection.objects.link(O)
    if base[0] == 'c' and base[1:].isdigit():
        f = int(base[1:]); S.frame_set(f)
        src = [m.camera for m in S.timeline_markers if m.frame == f][0]
        j = dict(location=list(src.matrix_world.translation), rotation_quat_wxyz=list(src.matrix_world.to_quaternion()),
                 type=src.data.type, lens_mm=src.data.lens, ortho_scale=src.data.ortho_scale, shift_x=src.data.shift_x,
                 shift_y=src.data.shift_y, sensor_width_mm=src.data.sensor_width, sensor_fit=src.data.sensor_fit,
                 width=1440, height=893)
    elif base == 'owner55':
        j = CFG['owner_camera']
    elif base == 'owner55foot':
        j = CFG['owner_camera_foot']
    else:
        j = json.loads((REF / 'cameras' / (base + '.json')).read_text())
    loc = Vector(j['location']); q = Quaternion(j['rotation_quat_wxyz']); sx = j.get('shift_x') or 0
    if mirror:
        loc.y *= -1; q = (Matrix.Diagonal(Vector((1, -1, 1))) @ q.to_matrix() @ Matrix.Diagonal(Vector((-1, 1, 1)))).to_quaternion(); sx = -sx
    O.location = loc; O.rotation_mode = 'QUATERNION'; O.rotation_quaternion = q
    C.type = j['type']; C.shift_x = sx; C.shift_y = j.get('shift_y') or 0
    C.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'; C.sensor_width = j.get('sensor_width_mm') or 36
    if C.type == 'PERSP':
        C.lens = j['lens_mm']
    else:
        C.ortho_scale = j['ortho_scale']
    C.clip_start = .1; C.clip_end = 2000
    S.camera = O; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']; S.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    return O, j['width'], j['height']


def projector(O, w, h):
    M = np.array(O.matrix_world); R = M[:3, :3]; T = M[:3, 3]; C = O.data
    f = C.lens / C.sensor_width
    def proj(P):
        c = (P - T) @ R; x = c[:, 0] / -c[:, 2]; y = c[:, 1] / -c[:, 2]
        return np.c_[w / 2 + w * (f * x - C.shift_x), h / 2 - w * (f * y - C.shift_y)]
    return proj


def caster(O, w, h):
    import bpy
    from mathutils import Vector
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    fr = O.data.view_frame(scene=S)
    xmin = min(v.x for v in fr); xmax = max(v.x for v in fr); ymin = min(v.y for v in fr); ymax = max(v.y for v in fr); z = fr[0].z
    M = O.matrix_world; R = M.to_3x3(); P0 = M.translation.copy()
    def cast(px, py):
        x = xmin + (xmax - xmin) * (px + .5) / w; y = ymax - (ymax - ymin) * (py + .5) / h
        return P0, S.ray_cast(dg, P0, (R @ Vector((x, y, z))).normalized())
    return cast


def shading_normals(me, fidx, loc):
    """interpolated (smooth-shading) normals at hits on triangles of the body"""
    ls = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_start', ls)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    cn = np.empty(len(me.corner_normals) * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    co = coords(me)
    L = ls[fidx][:, None] + np.arange(3)[None, :]
    A, B, Cc = co[lv[L[:, 0]]], co[lv[L[:, 1]]], co[lv[L[:, 2]]]
    v0 = B - A; v1 = Cc - A; v2 = loc - A
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-30)
    bv = (d11 * d20 - d01 * d21) / den; bw = (d00 * d21 - d01 * d20) / den; bu = 1 - bv - bw
    n = bu[:, None] * cn[L[:, 0]] + bv[:, None] * cn[L[:, 1]] + bw[:, None] * cn[L[:, 2]]
    return n / np.linalg.norm(n, axis=1, keepdims=True)


def ang(a, b):
    return np.degrees(np.arccos(np.clip((a * b).sum(-1), -1, 1)))


def section_pixels(site, side):
    """Pixel line of one C01 section (R55 audit readsection): +y side at the listed pixel, -y on the mirrored camera."""
    O, w, h = camera(site['camera'])
    if site.get('px'):
        cx, cy = site['px']
    else:
        p = projector(O, w, h)(np.array([site['xyz']], float))[0] - 0.5
        cx, cy = int(round(p[0])), int(round(p[1]))
    dx, dy = np.asarray(site['heading'], float) / np.linalg.norm(site['heading'])
    if side == 'N':
        cx, dx = w - 1 - cx, -dx
    k = np.arange(-int(site['length_px']), int(site['length_px']) + 1)
    px = np.round(cx + k * dx).astype(int); py = np.round(cy + k * dy).astype(int)
    ok = (px >= 0) & (py >= 0) & (px < w) & (py < h); px, py, k = px[ok], py[ok], k[ok]
    take = np.r_[True, (np.diff(px) != 0) | (np.diff(py) != 0)]
    return px[take], py[take], k[take]


def sections(me):
    """First-hit samples along every C01 section, both sides: position, face normal, corner normal, object, paint."""
    import bpy
    out = {}
    slots = [m.name if m else '' for m in bpy.data.objects['body'].data.materials]
    mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mi)
    for site in CFG['sections']['sites']:
        for side in SIDES:
            cam = site['camera'] + ('-M' if side == 'N' else '')
            px, py, k = section_pixels(site, side)
            O, w, h = camera(cam); cast = caster(O, w, h)
            n = len(px); P = np.full((n, 3), np.nan); FN = P.copy(); CN = P.copy(); obj = [''] * n; paint = [False] * n
            fis = np.full(n, -1)
            for i in range(n):
                _, (hit, l, nn, fi, ob, M) = cast(int(px[i]), int(py[i]))
                if not hit:
                    continue
                P[i] = l; FN[i] = nn; obj[i] = ob.name
                if ob.name == 'body':
                    fis[i] = fi; paint[i] = slots[mi[fi]] == 'Matte'
                else:
                    sl = ob.data.materials[ob.data.polygons[fi].material_index] if len(ob.data.materials) else None
                    paint[i] = bool(sl and sl.name == 'Matte'); CN[i] = nn
            b = fis >= 0
            if b.any():
                CN[b] = shading_normals(me, fis[b], P[b])
            out[site['id'] + '/' + side] = dict(px=px.tolist(), py=py.tolist(), k=k.tolist(), P=P.tolist(), FN=FN.tolist(),
                                                CN=CN.tolist(), obj=obj, paint=paint)
    return out


def lip_rings():
    """rearglass.lip_steps (the bead's lip [step, bump] per sampled ring, REVIEW Step 133) plus the lip vertex."""
    import bpy
    sys.path.insert(0, str(HERE))
    import rearglass as rg
    rg.bpy = bpy
    o = bpy.data.objects[rg.CFG['surround']]; ve = o.data.vertices
    out = {}
    for r, v in rg.lip_steps().items():
        out[str(r)] = dict(v=v, lip=list(o.matrix_world @ ve[int(r) * rg.N_PROF + rg.CFG['lip_vertex']].co))
    return out


def measure(out_json, quick=False):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    t0 = time.time()
    b = bpy.data.objects['body']; me = b.data; co = coords(me)
    G = CFG['gates']; res = {}; arrays = {}
    res['sections'] = sections(me); log('sections', '%.1fs' % (time.time() - t0))
    res['lip'] = lip_rings(); log('lip', '%.1fs' % (time.time() - t0))
    # S05 line (critic's ray.py metric, flat normals, any body-body pair within 0.5 mm)
    L = G['s05_line']; O, w, h = camera(L['camera']); cast = caster(O, w, h)
    for tag, cam in (('s05_N', L['camera']), ('s05_P', L['camera'] + '-M')):
        O, w, h = camera(cam); cast = caster(O, w, h); prev = None; steps = []
        for x in range(L['x_px'][0], L['x_px'][1] + 1, L['step_px']):
            o, (hit, l, n, fi, ob, _) = cast(w - 1 - x if cam.endswith('-M') else x, L['y_px'])
            cur = (ob.name if hit else None, l, n)
            if prev and cur[0] == 'body' and prev[0] == 'body' and (l - prev[1]).length < 0.5:
                steps.append((x, round(math.degrees(n.angle(prev[2])), 2)))
            prev = cur
        res[tag] = dict(max_deg=max(s[1] for s in steps), n=len(steps), worst=sorted(steps, key=lambda s: -s[1])[:4])
        log(tag, res[tag])
    # topology
    li = np.empty(len(me.loops), np.int64); me.loops.foreach_get('edge_index', li)
    cnt = np.bincount(li, minlength=len(me.edges))
    res['open_edges'] = int((cnt == 1).sum()); res['nonmanifold_edges'] = int((cnt > 2).sum())
    # crossings near the zone
    ls = np.empty(len(me.polygons), np.int64); lt = np.empty(len(me.polygons), np.int64)
    me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    keep = in_zone(co, 'P', 0.6) | in_zone(co, 'N', 0.6)
    sur = bpy.data.objects[CFG['bead']['object']]; sm = sur.data
    sco = np.empty(len(sm.vertices) * 3); sm.vertices.foreach_get('co', sco)
    sco = sco.reshape(-1, 3) @ np.array(sur.matrix_world)[:3, :3].T + np.array(sur.matrix_world)[:3, 3]
    np_ = CFG['bead']['profile']; pad = CFG['bead']['seat']['pad_rings']
    fr = np.zeros(len(sco) // np_, bool)
    for a_, b_ in CFG['bead']['foot_rings'].values():
        fr[np.arange(a_ - pad, b_ + pad + 1) % len(fr)] = True
    fv = sco[np.repeat(fr, np_)]
    from mathutils.kdtree import KDTree
    kd = KDTree(len(fv))
    for i, v in enumerate(fv):
        kd.insert(v, i)
    kd.balance()
    keep |= np.array([kd.find(v)[2] < 1.5 for v in co]) if len(fv) else False
    sp_ = np.empty(len(sm.loops), np.int64); sm.loops.foreach_get('vertex_index', sp_)
    sls = np.empty(len(sm.polygons), np.int64); slt = np.empty(len(sm.polygons), np.int64)
    sm.polygons.foreach_get('loop_start', sls); sm.polygons.foreach_get('loop_total', slt)
    stri = []
    for q_ in range(len(sm.polygons)):
        vv = sp_[sls[q_]:sls[q_] + slt[q_]]
        if fr[vv // np_].any():
            stri += [(vv[0], vv[k], vv[k + 1]) for k in range(1, len(vv) - 1)]
    stri = np.array(stri, np.int64); sbvh = BVHTree.FromPolygons(sco.tolist(), stri.tolist(), all_triangles=True)
    res['bead_self_cross'] = sum(1 for a_, c_ in sbvh.overlap(sbvh) if a_ < c_ and not (set(stri[a_]) & set(stri[c_])))
    np.save(str(Path(out_json).with_suffix('.bead.npy')), sco)
    tri = []
    for p in np.nonzero(keep[lv[ls]])[0]:
        vv = lv[ls[p]:ls[p] + lt[p]]
        tri += [(vv[0], vv[k], vv[k + 1]) for k in range(1, len(vv) - 1)]
    tri = np.array(tri, np.int64)
    bvh = BVHTree.FromPolygons(co.tolist(), tri.tolist(), all_triangles=True)
    n = 0
    for a, c in bvh.overlap(bvh):
        if a < c and not (set(tri[a]) & set(tri[c])):
            n += 1
    res['self_cross'] = n; res['zone_tris'] = len(tri)
    res['bead_body_cross'] = len(bvh.overlap(sbvh))
    dg = bpy.context.evaluated_depsgraph_get(); lo = co[keep].min(0) - 1; hi = co[keep].max(0) + 1; oth = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name == 'body':
            continue
        bb = np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box])
        if ((bb.min(0) < hi) & (bb.max(0) > lo)).all():
            oth[o.name] = len(bvh.overlap(BVHTree.FromObject(o, dg)))
    res['other_cross'] = oth
    hs = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name != 'body':
            a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', a)
            hs[o.name] = hashlib.sha1(a.tobytes() + np.array(o.matrix_world).tobytes()).hexdigest()
    res['other_hash'] = hs
    log('topology', res['open_edges'], res['nonmanifold_edges'], 'cross', res['self_cross'], res['other_cross'], 'bead', res['bead_self_cross'], res['bead_body_cross'], '%.1fs' % (time.time() - t0))
    if quick:
        np.save(str(Path(out_json).with_suffix('.co.npy')), co)
        Path(out_json).write_text(json.dumps(res)); return
    for nm, side in (('P', 'P'), ('N', 'N')):
        us, vs, H, valid = body_field(side)
        arrays['W_' + side] = weights(us, vs, valid)
    us, vs = grid()
    for cam in G['cameras']:
        O, w, h = camera(cam)
        proj = projector(O, w, h); cast = caster(O, w, h)
        # pixel box: the projected zone of both sides
        pts = []
        for side in SIDES:
            c0, n0, eu, ev = frame(side); W = arrays['W_' + side]
            jj, ii = np.nonzero(W > 0)
            pts.append(c0 + eu * us[ii][:, None] + ev * vs[jj][:, None])
        P = proj(np.vstack(pts))
        x0, y0 = np.floor(P.min(0)).astype(int) - 4; x1, y1 = np.ceil(P.max(0)).astype(int) + 4
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, w - 1), min(y1, h - 1)
        if x1 <= x0 or y1 <= y0:
            res[cam] = dict(box=None); continue
        nx, ny = x1 - x0 + 1, y1 - y0 + 1
        LOC = np.full((ny, nx, 3), np.nan); NF = np.zeros((ny, nx, 3)); FI = np.full((ny, nx), -1); OBJ = np.zeros((ny, nx), '<U24')
        DEP = np.full((ny, nx), -1.0)
        for j in range(ny):
            for i in range(nx):
                o, (hit, l, n, fi, ob, _) = cast(x0 + i, y0 + j)
                if hit:
                    OBJ[j, i] = ob.name; DEP[j, i] = (l - o).length
                    if ob.name == 'body':
                        LOC[j, i] = l; NF[j, i] = n; FI[j, i] = fi
        body = FI >= 0
        NS = np.zeros_like(NF); NS[body] = shading_normals(me, FI[body], LOC[body])
        Wh = np.zeros((ny, nx))
        for side in SIDES:
            c0, n0, eu, ev = frame(side); r = LOC[body] - c0
            Wh[body] = np.maximum(Wh[body], bilinear(us, vs, arrays['W_' + side], r @ eu, r @ ev) * (np.abs(r @ n0) < 3))
        mask = body & (Wh >= 0.25)
        def pair(d, axis):
            a = [slice(None)] * 2; c = [slice(None)] * 2
            a[axis] = slice(0, -d); c[axis] = slice(d, None)
            ok = mask[tuple(a)] & mask[tuple(c)] & (np.linalg.norm(np.nan_to_num(LOC[tuple(a)] - LOC[tuple(c)]), axis=-1) < 0.5)
            return a, c, ok
        sp = G['flat_step']['step_px']; flat = []
        for axis in (0, 1):
            a, c, ok = pair(sp, axis); flat.append(ang(NF[tuple(a)], NF[tuple(c)])[ok])
        flat = np.concatenate(flat)
        zp = G['zebra']['step_px']; zeb = []; zmap = np.zeros((ny, nx))
        for axis in (0, 1):
            m = [slice(None)] * 2; lo = [slice(None)] * 2; hi = [slice(None)] * 2
            m[axis] = slice(zp, -zp); lo[axis] = slice(0, -2 * zp); hi[axis] = slice(2 * zp, None)
            m, lo, hi = tuple(m), tuple(lo), tuple(hi)
            ok = mask[m] & mask[lo] & mask[hi] & (np.linalg.norm(np.nan_to_num(LOC[lo] - LOC[hi]), axis=-1) < 1.0)
            dd = np.degrees(np.linalg.norm(NS[hi] - 2 * NS[m] + NS[lo], axis=-1))
            zeb.append(dd[ok]); zm = np.zeros((ny, nx)); zm[m] = np.where(ok, dd, 0); zmap = np.maximum(zmap, zm)
        zeb = np.concatenate(zeb)
        q = lambda a, p: round(float(np.percentile(a, p)), 3) if len(a) else 0.0
        res[cam] = dict(box=[int(x0), int(y0), int(x1), int(y1)], mask_px=int(mask.sum()),
                        flat_max=round(float(flat.max()), 3) if len(flat) else 0, flat_p99=q(flat, 99),
                        flat_over2=int((flat > G['flat_step']['max_deg']).sum()),
                        zebra_max=round(float(zeb.max()), 3) if len(zeb) else 0, zebra_p99=q(zeb, 99))
        arrays['obj_' + cam] = OBJ; arrays['dep_' + cam] = DEP; arrays['zeb_' + cam] = zmap; arrays['mask_' + cam] = mask
        log(cam, res[cam], '%.1fs' % (time.time() - t0))
    np.save(str(Path(out_json).with_suffix('.co.npy')), co)
    np.savez_compressed(str(Path(out_json).with_suffix('.arr.npz')), **arrays)
    Path(out_json).write_text(json.dumps(res, indent=1))
    log('done', '%.1fs' % (time.time() - t0))


def render(out_png, cam, kind='solid', scale=1.0):
    import bpy
    S = bpy.context.scene
    O, w, h = camera(cam)
    for m in list(S.timeline_markers):      # a marker would switch the render camera back
        S.timeline_markers.remove(m)
    S.camera = O
    S.render.engine = 'BLENDER_WORKBENCH'; S.render.resolution_x = round(w * float(scale)); S.render.resolution_y = round(h * float(scale))
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    S.display.render_aa = '16'; S.render.film_transparent = False
    S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'; S.view_settings.exposure = 0; S.view_settings.gamma = 1
    sh = S.display.shading; sh.show_cavity = sh.show_shadows = False; sh.show_specular_highlight = True
    if kind == 'zebra':
        sh.light = 'MATCAP'; sh.studio_light = 'check_reflection_horizontal.exr'; sh.color_type = 'SINGLE'; sh.single_color = (.8, .8, .8)
    else:
        sh.light = 'STUDIO'; sh.studio_light = 'paint.sl'; sh.color_type = 'MATERIAL'
    S.render.filepath = str(out_png); bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- gates (plain python)

def section_base(B):
    """Frozen base frame of one section (R55 audit readsection): contiguous first-visible paint run through the centre,
    origin p0 and outward normal nn at the centre, in-plane direction t, core and shoulder masks, shoulder quadratic."""
    P = np.array(B['P'], float); CN = np.array(B['CN'], float); obj = np.array(B['obj']); paint = np.array(B['paint'])
    k = np.array(B['k']); ii = int(np.argmin(np.abs(k)))
    if not paint[ii]:
        raise ValueError('centre not paint')
    valid = (obj == obj[ii]) & paint
    jump = np.linalg.norm(np.diff(P, axis=0), axis=1)
    native = np.nanmedian(jump[valid[1:] & valid[:-1]]); limit = max(.15, min(.60, 2.8 * native))
    lo = hi = ii
    while lo > 0 and valid[lo - 1] and jump[lo - 1] < limit: lo -= 1
    while hi < len(k) - 1 and valid[hi + 1] and jump[hi] < limit: hi += 1
    p0 = P[ii]; nn = CN[ii].copy(); t = P[hi] - P[lo]; t -= t.dot(nn) * nn; t /= np.linalg.norm(t)
    return dict(lo=lo, hi=hi, ii=ii, p0=p0, nn=nn, t=t, obj=obj[ii], limit=limit)


def section_score(F, X, site, base_z=None):
    """[pass, max |z - fit| mm, max corner-normal angle off the fit deg, max shoulder move mm] of samples X in the frozen
    base frame F; coverage fails if any core/shoulder pixel is not a first hit on the same painted object."""
    sl = slice(F['lo'], F['hi'] + 1)
    P = np.array(X['P'], float)[sl]; CN = np.array(X['CN'], float)[sl]
    obj = np.array(X['obj'])[sl]; paint = np.array(X['paint'])[sl]
    s = (P - F['p0']) @ F['t']; z = (P - F['p0']) @ F['nn']
    a = np.degrees(np.arctan2(-CN @ F['t'], CN @ F['nn']))
    m, sh, fit = F['m'], F['sh'], F['fit']
    cov = (obj == F['obj']) & paint & np.isfinite(s) & np.isfinite(z)
    if not cov[m | sh].all() or not np.isfinite(a[m]).all():
        return [False, 'coverage', int((~cov[m | sh]).sum())]
    dh = float(np.max(np.abs(z[m] - fit(s[m]))))
    da = float(np.max(np.abs(a[m] - np.degrees(np.arctan(fit.deriv()(s[m]))))))
    dc = float(np.max(np.abs(z[sh] - (F['z'][sh] if base_z is None else base_z[sh]))))
    ok = dh <= site['max_mm'] and da <= site['max_deg'] and dc <= CFG['sections']['shoulder_move_max_mm']
    return [ok, round(dh, 4), round(da, 3), round(dc, 4)]


def section_gates(Bs, Cs):
    out = {}
    for site in CFG['sections']['sites']:
        for side in SIDES:
            key = site['id'] + '/' + side; B, C = Bs[key], Cs[key]
            F = section_base(B); sl = slice(F['lo'], F['hi'] + 1)
            P = np.array(B['P'], float)[sl]; s = (P - F['p0']) @ F['t']; z = (P - F['p0']) @ F['nn']
            c = site['core_mm']; br = site['shoulder_mm']
            m = np.abs(s) <= c; sh = (s >= br[0]) & (s <= br[1]) & ~m
            n = [int((sh & (s < 0)).sum()), int(m.sum()), int((sh & (s > 0)).sum())]
            if min(n) < 4:
                out[key] = dict(ok=False, why='insufficient shoulder/core samples %s' % n); continue
            F.update(m=m, sh=sh, z=z, fit=np.polynomial.Polynomial.fit(s[sh], z[sh], 2))
            r = section_score(F, C, site); rb = section_score(F, B, site)
            out[key] = dict(ok=r[0], cand=r[1:], base=rb[1:], n=n, limits=[site['max_mm'], site['max_deg'],
                            CFG['sections']['shoulder_move_max_mm']], xyz0=[round(float(x), 3) for x in F['p0']])
    return out


def lip_gate(B, C):
    """Bead lip per foot (rearglass.lip_steps [step, bump], every sampled ring covered): max over each foot's rings."""
    L = CFG['bead']; out = {}
    cov = all(C['lip'][r]['v'] is not None for r in C['lip']) and len(C['lip']) == L['rings_sampled']
    for side, (a, b) in L['foot_rings'].items():
        rr = [r for r in C['lip'] if a <= int(r) < b]
        cv = [max(C['lip'][r]['v']) for r in rr if C['lip'][r]['v'] is not None]
        bv = [max(B['lip'][r]['v']) for r in rr if B['lip'][r]['v'] is not None]
        worst = max(rr, key=lambda r: max(C['lip'][r]['v']) if C['lip'][r]['v'] else 9)
        out[side] = dict(cand_max=round(max(cv), 4), base_max=round(max(bv), 4), worst_ring=int(worst), rings=len(rr),
                         ok=cov and len(cv) == len(rr) and max(cv) <= L['foot_max_mm'])
    allv = [max(x['v']) for x in C['lip'].values() if x['v'] is not None]
    out['coverage'] = dict(rings=len(allv), of=L['rings_sampled'], ok=cov)
    out['ok'] = all(v['ok'] for v in out.values() if isinstance(v, dict))
    return out

def gates(base_json, cand_json, out):
    B = json.loads(Path(base_json).read_text()); C = json.loads(Path(cand_json).read_text())
    G = CFG['gates']; R = {}
    fm = G['flat_step']['max_deg']; zm = G['zebra']['max_deg']; zp = G['zebra']['p99_deg']
    R['flat_step'] = dict({k: C[k]['flat_max'] for k in G['cameras'] if C[k].get('box')},
                          ok=all(C[k]['flat_max'] <= fm for k in G['cameras'] if C[k].get('box')))
    R['zebra'] = dict({k: (C[k]['zebra_max'], C[k]['zebra_p99']) for k in G['cameras'] if C[k].get('box')},
                      ok=all(C[k]['zebra_max'] <= zm and C[k]['zebra_p99'] <= zp for k in G['cameras'] if C[k].get('box')))
    lm = G['s05_line']['max_deg']
    R['s05_line'] = dict(N=C['s05_N']['max_deg'], P=C['s05_P']['max_deg'], ok=max(C['s05_N']['max_deg'], C['s05_P']['max_deg']) <= lm)
    R['topology'] = dict(open=(B['open_edges'], C['open_edges']), nonmanifold=(B['nonmanifold_edges'], C['nonmanifold_edges']),
                         ok=C['open_edges'] <= B['open_edges'] and C['nonmanifold_edges'] <= B['nonmanifold_edges'])
    oc = {k: (B['other_cross'].get(k, 0), v) for k, v in C['other_cross'].items() if v > B['other_cross'].get(k, 0)}
    R['crossing'] = dict(self=(B['self_cross'], C['self_cross']), other_new=oc,
                         bead_self=(B['bead_self_cross'], C['bead_self_cross']), bead_body=(B['bead_body_cross'], C['bead_body_cross']),
                         ok=C['self_cross'] <= B['self_cross'] and not oc and C['bead_self_cross'] <= B['bead_self_cross']
                         and C['bead_body_cross'] <= B['bead_body_cross'])
    R['sections'] = section_gates(B['sections'], C['sections']); R['sections']['ok'] = all(v['ok'] for v in R['sections'].values())
    R['bead_lip'] = lip_gate(B, C)
    BA = np.load(str(Path(base_json).with_suffix('.arr.npz'))); CA = np.load(str(Path(cand_json).with_suffix('.arr.npz')))
    dmm = G['seethrough_depth_mm']; bad = {}
    for k in G['cameras']:
        if 'obj_' + k not in BA or 'obj_' + k not in CA:
            continue
        bo, bd, co_, cd = BA['obj_' + k], BA['dep_' + k], CA['obj_' + k], CA['dep_' + k]
        if bo.shape != co_.shape:
            bad[k] = 'box changed'; continue
        n = int(((bo == 'body') & ((co_ != 'body') | (cd > bd + dmm))).sum())
        if n:
            bad[k] = n
    R['seethrough'] = dict(bad=bad, ok=not bad)
    cb = np.load(str(Path(base_json).with_suffix('.co.npy'))); cc = np.load(str(Path(cand_json).with_suffix('.co.npy')))
    if cb.shape != cc.shape:
        R['diff_zone'] = dict(ok=False, why='vertex count %d -> %d' % (len(cb), len(cc)))
    else:
        zone = in_zone(cb, 'P') | in_zone(cb, 'N'); dv = np.linalg.norm(cc - cb, axis=1)
        oh = [k for k, v in C['other_hash'].items() if B['other_hash'].get(k) != v and k != CFG['bead']['object']]
        sb = np.load(str(Path(base_json).with_suffix('.bead.npy'))); sc = np.load(str(Path(cand_json).with_suffix('.bead.npy')))
        np_ = CFG['bead']['profile']; pad = CFG['bead']['seat']['pad_rings']; fr = np.zeros(len(sb) // np_, bool)
        for a_, b_ in CFG['bead']['foot_rings'].values():
            fr[np.arange(a_ - pad, b_ + pad + 1) % len(fr)] = True
        bm_ = np.linalg.norm(sc - sb, axis=1) > 0 if sb.shape == sc.shape else np.ones(len(sb), bool)
        bead_out = int((bm_ & ~np.repeat(fr, np_)).sum())
        R['diff_zone'] = dict(moved_in=int((dv[zone] > 0).sum()), max_in_mm=round(float(dv[zone].max()), 4),
                              moved_out=int((dv[~zone] > 0).sum()), max_out_mm=round(float(dv[~zone].max()), 4),
                              bead_moved_foot=int((bm_ & np.repeat(fr, np_)).sum()), bead_moved_outside=bead_out,
                              other_objects_changed=oh, ok=not (dv[~zone] > 0).any() and not oh and bead_out == 0)
    R['ALL_PASS'] = all(g['ok'] for g in R.values())
    Path(out).write_text(json.dumps(R, indent=1))
    print(json.dumps({k: (v if k == 'ALL_PASS' else v['ok']) for k, v in R.items()}))
    return R


# ---------------------------------------------------------------- ruling A (Step 146): even the twist, then a G1 fill

WA = CFG.get('warp', {})


def bc():
    sys.path.insert(0, str(HERE))
    import bonnetcorner
    return bonnetcorner


def wgrid():
    g = WA['grid_mm']
    return np.arange(WA['u'][0], WA['u'][1] + 1e-9, g), np.arange(WA['v'][0], WA['v'][1] + 1e-9, g)


def panel_axes():
    us, vs = wgrid(); U, V = np.meshgrid(us, vs); a = math.radians(WA['axis_deg'])
    return U, V, U * math.cos(a) + V * math.sin(a), -U * math.sin(a) + V * math.cos(a)


def skin_cast(side):
    """Per grid cell, along -n0: H first hit (any object), Hb the body below it, paint = first hit is body paint."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    b = bpy.data.objects['body']; bvh = BVHTree.FromObject(b, dg)
    mi = np.empty(len(b.data.polygons), np.int64); b.data.polygons.foreach_get('material_index', mi)
    pm = [i for i, m in enumerate(b.data.materials) if m is not None and m.name == WA['paint_material']]
    c0, n0, eu, ev = frame(side); us, vs = wgrid(); nn = Vector(-n0); up = WA['ray_up_mm']; ln = WA['ray_len_mm']
    H = np.full((len(vs), len(us)), np.nan); Hb = H.copy(); paint = np.zeros(H.shape, bool)
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            o = Vector(c0 + eu * u + ev * v + n0 * up)
            h, l, n, k, ob, _ = S.ray_cast(dg, o, nn, distance=ln)
            if not h:
                continue
            H[j, i] = np.dot(np.array(l) - c0, n0); paint[j, i] = ob.name == 'body' and mi[k] in pm
            loc, nor, idx, d = bvh.ray_cast(o, nn, ln)
            if loc is not None:
                Hb[j, i] = np.dot(np.array(loc) - c0, n0)
    return H, Hb, paint


def inpoly(P, x, y):
    ins = np.zeros(x.shape, bool)
    for i in range(len(P)):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % len(P)]
        ins ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1)
    return ins


def panel_region(paint):
    """R: painted cells inside the quad, guard_mm clear of anything that is not paint; the component at seed_uv."""
    BC = bc(); U, V, S, T = panel_axes(); g = WA['grid_mm']; gd = WA['guard_mm']
    R = inpoly(WA['quad_uv'], U, V) & paint & (BC.chamfer(~paint, g, gd + 0.3) > gd)
    R &= BC.dilate(BC.erode(R, 1), 1)  # open: no one-cell spurs, whose fill value would sit on a lone grid cell
    su, sv = WA['seed_uv']; lab = np.zeros_like(R)
    lab[np.unravel_index(np.argmin(np.where(R, (U - su) ** 2 + (V - sv) ** 2, 1e9)), R.shape)] = True
    while True:
        n = (lab | np.roll(lab, 1, 0) | np.roll(lab, -1, 0) | np.roll(lab, 1, 1) | np.roll(lab, -1, 1)) & R
        if (n == lab).all():
            return lab
        lab = n


def t_centre(R, S, T):
    q = np.arange(-12, 12.01, 0.5)
    tc = np.array([np.median(T[R & (np.abs(S - x) < 0.25)]) if (R & (np.abs(S - x) < 0.25)).any() else np.nan for x in q])
    g = np.isfinite(tc)
    return np.interp(S, q[g], tc[g])


def bspl(x):
    x = np.abs(x)
    return np.where(x < 1, 2 / 3 - x * x + x ** 3 / 2, np.where(x < 2, (2 - x) ** 3 / 6, 0.))


def lapfill(Hm, R):
    """G1 biharmonic fill of R: value and slope held on the ring around R (bonnetcorner Step 143 operator)."""
    BC = bc(); fin = np.isfinite(Hm); okk = fin | R; rows = BC.dilate(R, 1)
    for dy, dx in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        rows &= np.roll(np.roll(okk, dy, 0), dx, 1)
    H0 = np.where(R | ~fin, 0., Hm)
    E = lambda x: np.where(R, BC.lap(np.where(rows, BC.lap(x), 0.)), 0.)
    A = lambda x: E(np.where(R, x, 0.))
    b = -E(H0); x = np.where(R, np.nan_to_num(Hm), 0.); r = b - A(x); p = r.copy(); rr = (r * r).sum()
    for it in range(40000):
        if rr < 1e-14:
            break
        Ap = A(p); al = rr / (p * Ap).sum(); x += al * p; r -= al * Ap; rn = (r * r).sum(); p = r + (rn / rr) * p; rr = rn
    return np.where(R, x, Hm), it


def warp_field(H, paint):
    """D (mm along n0) on the grid: outside R the edge band (door and window seal edges, value + tilt, C2 B-splines in s
    times a quintic/cubic profile in the distance from R); inside R the G1 fill of the moved ring minus the base."""
    BC = bc(); U, V, S, T = panel_axes(); g = WA['grid_mm']; P = WA['profile']
    Hm = np.where(paint, H, np.nan); R = panel_region(paint); tc = t_centre(R, S, T)
    dR = BC.chamfer(R, g, P['reach_mm'])
    x = np.clip((dR - P['t_full_mm']) / P['ramp_mm'], 0, 1); pv = 1 - (10 * x ** 3 - 15 * x ** 4 + 6 * x ** 5)
    x = np.clip(dR / P['tilt_len_mm'], 0, 1); pt = dR * (1 - x) ** 3
    band = np.zeros(H.shape); kn = WA['knot_mm']; edge = {}
    for side, sm in (('door', (T > tc) & ~R), ('win', (T < tc) & ~R)):
        E = WA['edges'][side]; knots = np.arange(E['span_s'][0] + 2 * kn, E['span_s'][1] - 2 * kn + 1e-9, kn)
        for kind, pr in (('val', pv), ('tilt', pt)):
            assert len(E[kind]) == len(knots), (side, kind, len(knots))
            f = sum(c * bspl((S - k) / kn) for c, k in zip(E[kind], knots))
            band += np.where(sm, f * pr, 0.)
        edge[side] = float(np.abs(np.where(sm, band, 0)).max())
    G = np.where(np.isfinite(Hm), Hm + band, np.nan)
    # the G1 ring must lie on the skin: a ring cell that drops deeper than ring_cliff_mm below a 4-neighbour is the
    # door-gap or seal wall (the base cast falls ~1 mm into the door gap at the foot) and would bend the fill toward the
    # wall; such cells and unpainted seal-lip cells are continued from the skin instead
    ring = BC.dilate(R, 2) & ~R; Hp = np.pad(Hm, 1, constant_values=np.nan); cl = WA['ring_cliff_mm']
    nbmax = np.nanmax(np.stack([Hp[2:, 1:-1], Hp[:-2, 1:-1], Hp[1:-1, 2:], Hp[1:-1, :-2]]), 0)
    wall = ring & np.isfinite(Hm) & (nbmax - Hm > cl)
    G = np.where(wall, np.nan, G); ring &= ~np.isfinite(G)
    G = np.where(ring, fill_nan(np.where(R, np.nan, G), 3), G)
    Hf, it = lapfill(G, R)
    D = np.where(R, Hf - Hm, band)
    log('warp field: ring wall cells %d, continued %d' % (wall.sum(), ring.sum()))
    log('warp field: R cells %d, CG %d, D %+.3f..%+.3f, door |d| %.3f, window |d| %.3f' % (R.sum(), it, D.min(), D.max(), edge['door'], edge['win']))
    return dict(D=D, R=R, tc=tc, dR=dR, edge=edge)


def fill_nan(A, n=60):
    A = A.copy()
    for _ in range(n):
        m = np.isnan(A)
        if not m.any():
            break
        P = np.pad(A, 1, constant_values=np.nan)
        nb = np.stack([P[2:, 1:-1], P[:-2, 1:-1], P[1:-1, 2:], P[1:-1, :-2]])
        A = np.where(m, np.nanmean(np.where(np.isnan(nb), np.nan, nb), 0), A)
    return A


def warp_apply(D, Href, names):
    """move every vertex of the named mesh objects by w(h - Href) D(u, v) n0 on its own side (y > 0: P, y < 0: N)"""
    import bpy
    us, vs = wgrid(); sl = WA['slab_mm']; rep = {}
    for nm in names:
        o = bpy.data.objects[nm]; me = o.data
        assert o.matrix_world == o.matrix_world.Identity(4) and not o.modifiers, nm
        co = coords(me); new = co.copy()
        for side in SIDES:
            c0, n0, eu, ev = frame(side); sel = co[:, 1] > 0 if side == 'P' else co[:, 1] < 0
            r = co[sel] - c0; u = r @ eu; v = r @ ev; h = r @ n0
            inside = (u > us[0]) & (u < us[-1]) & (v > vs[0]) & (v < vs[-1])
            d = np.where(inside, bilinear(us, vs, D, u, v), 0.)
            w = np.nan_to_num(plateau(h - bilinear(us, vs, Href[side], u, v), *sl))
            new[sel] += (d * w)[:, None] * n0
        dv = np.linalg.norm(new - co, axis=1)
        if (dv > 0).any():
            me.vertices.foreach_set('co', new.ravel()); me.update()
            rep[nm] = dict(moved=int((dv > 1e-9).sum()), max_mm=round(float(dv.max()), 4))
    return rep


def build_a(out, var):
    import bpy
    t0 = time.time(); casts = {s: skin_cast(s) for s in SIDES}
    F = warp_field(casts['P'][0], casts['P'][2]); D = F['D'].copy()
    if var == 'ctl_dent':
        c = WA['controls']['ctl_dent']; BC = bc(); U, V, S, T = panel_axes(); R = F['R']
        u0, v0 = U[R].mean(), V[R].mean(); ramp_in = ramp(BC.chamfer(~R, WA['grid_mm'], c['edge_ramp_mm'] + .3) / c['edge_ramp_mm'])
        D += np.where(R, c['depth_mm'] * np.exp(-((U - u0) ** 2 + (V - v0) ** 2) / (2 * c['sigma_mm'] ** 2)) * ramp_in, 0.)
        log('ctl_dent at uv (%.2f, %.2f)' % (u0, v0))
    Href = {s: fill_nan(casts[s][0]) for s in SIDES}
    names = ['body'] if var == 'ctl_step' else [o.name for o in bpy.data.objects if o.type == 'MESH']
    rep = warp_apply(D, Href, names)
    for k, v in rep.items():
        log('moved', k, v)
    us, vs = wgrid()
    np.savez_compressed(str(Path(out).with_suffix('.warp.npz')), D=D, R=F['R'], tc=F['tc'], dR=F['dR'], us=us, vs=vs,
                        Href_P=Href['P'], Href_N=Href['N'], **{k + '_' + s: casts[s][i] for s in SIDES for i, k in enumerate(('H', 'Hb', 'paint'))})
    bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=False)
    Path(out).with_suffix('.build.json').write_text(json.dumps(dict(variant=var, edge=F['edge'], moved=rep), indent=1))
    log('saved', out, '%.1fs' % (time.time() - t0))


def warp_zone(W, co, side, pad_cells=3):
    """vertices the field may move: (u, v) on the dilated support of D and inside the slab under Href"""
    BC = bc(); us, vs = W['us'], W['vs']; c0, n0, eu, ev = frame(side)
    sup = BC.dilate(np.abs(W['D']) > 1e-9, pad_cells).astype(float)
    r = co - c0; u = r @ eu; v = r @ ev; h = r @ n0
    inside = (u > us[0]) & (u < us[-1]) & (v > vs[0]) & (v < vs[-1]) & ((co[:, 1] > 0) if side == 'P' else (co[:, 1] < 0))
    hr = bilinear(us, vs, W['Href_' + side], u, v); sl = WA['slab_mm']
    return inside & (bilinear(us, vs, sup, u, v) > 0) & (h - hr > sl[0] - 0.2) & (h - hr < sl[3] + 0.2)


def tri_of(me, keep):
    ls = np.empty(len(me.polygons), np.int64); lt = np.empty(len(me.polygons), np.int64)
    me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    tri = []
    for p in np.nonzero(keep[lv[ls]])[0]:
        vv = lv[ls[p]:ls[p] + lt[p]]
        tri += [(vv[0], vv[k], vv[k + 1]) for k in range(1, len(vv) - 1)]
    return np.array(tri, np.int64).reshape(-1, 3)


def measure_a(out_json, warp_npz):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    t0 = time.time(); W = dict(np.load(warp_npz)); res = {}; arrays = {}
    b = bpy.data.objects['body']; me = b.data
    # topology, with a negative control (one face dropped from the loop count)
    li = np.empty(len(me.loops), np.int64); me.loops.foreach_get('edge_index', li)
    cnt = np.bincount(li, minlength=len(me.edges)); res['open_edges'] = int((cnt == 1).sum()); res['nonmanifold_edges'] = int((cnt > 2).sum())
    lt0 = me.polygons[0].loop_total; c2 = np.bincount(li[lt0:], minlength=len(me.edges))
    res['ctl_topology_open_edges'] = int((c2 == 1).sum())
    # crossings: every pair of mesh objects (and each with itself) over the tris with a vertex in the zone
    allco = {}; tris = {}; bvhs = {}
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        co = coords(o.data); allco[o.name] = co
        keep = warp_zone(W, co, 'P') | warp_zone(W, co, 'N')
        if keep.any():
            t = tri_of(o.data, keep); tris[o.name] = t
            bvhs[o.name] = BVHTree.FromPolygons(co.tolist(), t.tolist(), all_triangles=True)
    pairs = {}
    names = sorted(bvhs)
    for i, a_ in enumerate(names):
        for c_ in names[i:]:
            ov = bvhs[a_].overlap(bvhs[c_])
            if a_ == c_:
                n = sum(1 for p, q in ov if p < q and not (set(tris[a_][p]) & set(tris[a_][q])))
            else:
                n = len(ov)
            pairs[a_ + '|' + c_] = n
    res['cross_pairs'] = pairs; res['zone_tris'] = {k: len(v) for k, v in tris.items()}
    log('topology', res['open_edges'], res['nonmanifold_edges'], 'cross', {k: v for k, v in pairs.items() if v}, '%.1fs' % (time.time() - t0))
    # crossing negative control: push the body 2 mm out along n0 within 1 mm of the seal cell with the largest door move
    us, vs = W['us'], W['vs']; U, V = np.meshgrid(us, vs)
    seal = ~W['paint_P'] & (W['dR'] > 0) & (W['dR'] < 1.0) & np.isfinite(W['Hb_P']) & (W['H_P'] - W['Hb_P'] > 0.02)
    j = np.unravel_index(np.argmax(np.where(seal, np.abs(W['D']), -1)), seal.shape)
    c0, n0, eu, ev = frame('P'); p0 = c0 + eu * U[j] + ev * V[j] + n0 * W['Hb_P'][j]
    co = allco['body'].copy(); k = np.linalg.norm(co - p0, axis=1) < 1.0; co[k] += 2.0 * n0
    cb = BVHTree.FromPolygons(co.tolist(), tris['body'].tolist(), all_triangles=True)
    top = None
    for nm in names:
        if nm != 'body':
            n = len(cb.overlap(bvhs[nm]))
            if n > pairs.get('body|' + nm, pairs.get(nm + '|body', 0)):
                top = (nm, n); break
    res['ctl_cross'] = dict(point=[round(float(x), 3) for x in p0], moved=int(k.sum()), first_new=top)
    hs = {nm: hashlib.sha1(co.tobytes()).hexdigest() for nm, co in allco.items()}
    res['hash'] = hs
    np.savez_compressed(str(Path(out_json).with_suffix('.allco.npz')), **allco)
    # grid casts (gap, chord, convexity)
    for side in SIDES:
        H, Hb, paint = skin_cast(side); arrays['H_' + side] = H; arrays['Hb_' + side] = Hb; arrays['paint_' + side] = paint
    log('casts', '%.1fs' % (time.time() - t0))
    # S05 line (informative since ruling A)
    L = CFG['gates']['s05_line']
    for tag, cam in (('s05_N', L['camera']), ('s05_P', L['camera'] + '-M')):
        O, w, h = camera(cam); cast = caster(O, w, h); prev = None; steps = []
        for x in range(L['x_px'][0], L['x_px'][1] + 1, L['step_px']):
            o, (hit, l, n, fi, ob, _) = cast(w - 1 - x if cam.endswith('-M') else x, L['y_px'])
            cur = (ob.name if hit else None, l, n)
            if prev and cur[0] == 'body' and prev[0] == 'body' and (l - prev[1]).length < 0.5:
                steps.append((x, round(math.degrees(n.angle(prev[2])), 2)))
            prev = cur
        res[tag] = dict(max_deg=max(s[1] for s in steps) if steps else 0, n=len(steps))
    # camera boxes over R (both sides)
    G = CFG['gates']; Rm = W['R'].astype(float)
    for cam in WA['gates']['box_cameras']:
        O, w, h = camera(cam); proj = projector(O, w, h); cast = caster(O, w, h)
        pts = []
        for side in SIDES:
            c0, n0, eu, ev = frame(side); jj, ii = np.nonzero(W['R'])
            pts.append(c0 + eu * us[ii][:, None] + ev * vs[jj][:, None] + n0 * W['Href_' + side][jj, ii][:, None])
        P = proj(np.vstack(pts))
        x0, y0 = np.floor(P.min(0)).astype(int) - 6; x1, y1 = np.ceil(P.max(0)).astype(int) + 6
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, w - 1), min(y1, h - 1)
        if x1 <= x0 or y1 <= y0:
            res[cam] = dict(box=None); continue
        nx, ny = x1 - x0 + 1, y1 - y0 + 1
        LOC = np.full((ny, nx, 3), np.nan); NF = np.zeros((ny, nx, 3)); FI = np.full((ny, nx), -1); OBJ = np.zeros((ny, nx), '<U24')
        DEP = np.full((ny, nx), -1.0)
        for jy in range(ny):
            for ix in range(nx):
                o, (hit, l, n, fi, ob, _) = cast(x0 + ix, y0 + jy)
                if hit:
                    OBJ[jy, ix] = ob.name; DEP[jy, ix] = (l - o).length; LOC[jy, ix] = l
                    if ob.name == 'body':
                        NF[jy, ix] = n; FI[jy, ix] = fi
        body = FI >= 0
        NS = np.zeros_like(NF); NS[body] = shading_normals(me, FI[body], LOC[body])
        inR = np.zeros((ny, nx))
        for side in SIDES:
            c0, n0, eu, ev = frame(side); r = LOC[body] - c0
            inR[body] = np.maximum(inR[body], bilinear(us, vs, Rm, r @ eu, r @ ev) * (np.abs(r @ n0) < 3) * ((LOC[body][:, 1] > 0) == (side == 'P')))
        mask = body & (inR >= 0.5)
        sp = G['flat_step']['step_px']; flat = []
        for axis in (0, 1):
            a = [slice(None)] * 2; c = [slice(None)] * 2; a[axis] = slice(0, -sp); c[axis] = slice(sp, None); a, c = tuple(a), tuple(c)
            ok = mask[a] & mask[c] & (np.linalg.norm(np.nan_to_num(LOC[a] - LOC[c]), axis=-1) < 0.5)
            flat.append(ang(NF[a], NF[c])[ok])
        flat = np.concatenate(flat)
        zp = G['zebra']['step_px']; zeb = []
        for axis in (0, 1):
            m = [slice(None)] * 2; lo = [slice(None)] * 2; hi = [slice(None)] * 2
            m[axis] = slice(zp, -zp); lo[axis] = slice(0, -2 * zp); hi[axis] = slice(2 * zp, None)
            m, lo, hi = tuple(m), tuple(lo), tuple(hi)
            ok = mask[m] & mask[lo] & mask[hi] & (np.linalg.norm(np.nan_to_num(LOC[lo] - LOC[hi]), axis=-1) < 1.0)
            zeb.append(np.degrees(np.linalg.norm(NS[hi] - 2 * NS[m] + NS[lo], axis=-1))[ok])
        zeb = np.concatenate(zeb)
        q = lambda a, p: round(float(np.percentile(a, p)), 3) if len(a) else 0.0
        res[cam] = dict(box=[int(x0), int(y0), int(x1), int(y1)], size=[w, h], mask_px=int(mask.sum()),
                        flat_max=round(float(flat.max()), 3) if len(flat) else 0, flat_p99=q(flat, 99),
                        zebra_max=round(float(zeb.max()), 3) if len(zeb) else 0, zebra_p99=q(zeb, 99))
        arrays['obj_' + cam] = OBJ; arrays['dep_' + cam] = DEP; arrays['loc_' + cam] = LOC.astype(np.float32); arrays['mask_' + cam] = mask
        log(cam, res[cam], '%.1fs' % (time.time() - t0))
    np.savez_compressed(str(Path(out_json).with_suffix('.arr.npz')), **arrays)
    Path(out_json).write_text(json.dumps(res, indent=1))
    log('done', '%.1fs' % (time.time() - t0))


def renders(outdir, specs):
    """many renders in one process: specs 'TAG:CAMERA:KIND:SCALE', KIND solid | zebra | sil (object colours: glass
    white, everything else black, flat, no AA, transparent film; alpha is the outline)"""
    import bpy
    S = bpy.context.scene; Path(outdir).mkdir(parents=True, exist_ok=True)
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    glass = WA['gates']['outline']['glass_object']
    for sp in specs.split(','):
        tag, cam, kind, scale = sp.split(':')
        O, w, h = camera(cam); S.camera = O
        S.render.engine = 'BLENDER_WORKBENCH'; S.render.resolution_x = round(w * float(scale)); S.render.resolution_y = round(h * float(scale))
        S.render.image_settings.file_format = 'PNG'
        S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'; S.view_settings.exposure = 0; S.view_settings.gamma = 1
        sh = S.display.shading; sh.show_cavity = sh.show_shadows = False
        if kind == 'sil':
            for o in bpy.data.objects:
                o.color = (1, 1, 1, 1) if o.name == glass else (0, 0, 0, 1)
            S.display.render_aa = 'OFF'; S.render.film_transparent = True; S.render.image_settings.color_mode = 'RGBA'
            sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_specular_highlight = False
        else:
            S.display.render_aa = '16'; S.render.film_transparent = False; S.render.image_settings.color_mode = 'RGB'
            sh.show_specular_highlight = True
            if kind == 'zebra':
                sh.light = 'MATCAP'; sh.studio_light = 'check_reflection_horizontal.exr'; sh.color_type = 'SINGLE'; sh.single_color = (.8, .8, .8)
            else:
                sh.light = 'STUDIO'; sh.studio_light = 'paint.sl'; sh.color_type = 'MATERIAL'
        S.render.filepath = str(Path(outdir) / (tag + '.png')); bpy.ops.render.render(write_still=True)
        log('render', tag)


# ------------------------------------------------ ruling A gates (plain python; scipy for labels and distances)

def luma(p):
    from PIL import Image
    return np.asarray(Image.open(p).convert('L')).astype(float)


def pix_st(LOC):
    """panel axes (s, t) of camera-box hits, each on its own side's frame"""
    U = np.full(LOC.shape[:2], np.nan); V = U.copy(); a = math.radians(WA['axis_deg'])
    for side in SIDES:
        c0, n0, eu, ev = frame(side); m = np.isfinite(LOC[..., 0]) & ((LOC[..., 1] > 0) == (side == 'P'))
        r = LOC[m] - c0; U[m] = r @ eu; V[m] = r @ ev
    return U * math.cos(a) + V * math.sin(a), -U * math.sin(a) + V * math.cos(a)


def qresid(L, M):
    yy, xx = np.nonzero(M); Q = np.c_[np.ones(len(xx)), xx, yy, xx * xx, xx * yy, yy * yy].astype(float)
    c = np.linalg.lstsq(Q, L[M], rcond=None)[0]; r = np.full(M.shape, np.nan); r[M] = L[M] - Q @ c
    return r


def blob_rms(r, m):
    from scipy import ndimage
    rs = ndimage.uniform_filter(np.where(m, r, 0), 5) / np.maximum(ndimage.uniform_filter(m.astype(float), 5), 1e-9)
    e = ndimage.binary_erosion(m, iterations=2)
    return float(np.sqrt(np.mean(r[m] ** 2))), float(np.abs(rs[e]).max())


def band_depth(r, m, S, T, strip, bins, minn=8):
    """deepest interior minimum of the residual luma along s (per t strip) and along t (per s strip)"""
    from scipy import ndimage
    e = ndimage.binary_erosion(m, iterations=2); out = {}

    def depth(p):
        return max([0.] + [min(p[:i].max(), p[i + 1:].max()) - p[i] for i in range(1, len(p) - 1)])
    for A, B, name in ((S, T, 'along_s'), (T, S, 'along_t')):
        worst = (0., None)
        for b0 in np.arange(B[e].min(), B[e].max(), strip):
            q = e & (B >= b0) & (B < b0 + strip)
            if q.sum() < 50:
                continue
            a = A[q]; v = r[q]; ed = np.arange(a.min(), a.max() + bins, bins); idx = np.digitize(a, ed)
            prof = [v[idx == k].mean() for k in range(1, len(ed)) if (idx == k).sum() >= minn]
            if len(prof) < 5:
                continue
            d = depth(ndimage.uniform_filter1d(np.array(prof), 3, mode='nearest'))
            if d > worst[0]:
                worst = (round(float(d), 2), round(float(b0 + strip / 2), 2))
        out[name] = worst
    return out


def photo_rev(L, M, S, T, s_lim):
    """per 0.5 mm s slice, luma across t: largest reversal against the slice's overall gradient (levels)"""
    acc = []
    for s0 in np.arange(s_lim[0], s_lim[1], 0.5):
        q = M & (np.abs(S - s0) < 0.25)
        if q.sum() < 20:
            continue
        t = T[q]; l = L[q]; ed = np.arange(t.min(), t.max() + 0.25, 0.25); idx = np.digitize(t, ed)
        p = np.array([l[idx == k].mean() for k in range(1, len(ed)) if (idx == k).sum() >= 3])
        if len(p) < 4:
            continue
        pm = p * np.sign(p[-1] - p[0]); acc.append((float(s0), float(np.max(np.maximum.accumulate(pm) - pm))))
    return acc


def gauss_nan(h, sig, g):
    k = int(3 * sig / g) + 1; x = np.arange(-k, k + 1) * g; w = np.exp(-x ** 2 / (2 * sig ** 2)); w /= w.sum()
    m = np.isfinite(h); hh = np.where(m, h, 0.)
    cv = lambda a, ax: np.apply_along_axis(lambda r: np.convolve(r, w, 'same'), ax, a)
    return np.where(m, cv(cv(hh, 0), 1) / np.maximum(cv(cv(m.astype(float), 0), 1), 1e-9), np.nan)


def shift(h, dy, dx):
    o = np.full_like(h, np.nan); Hh, Ww = h.shape
    ys = slice(max(dy, 0), Hh + min(dy, 0)); yd = slice(max(-dy, 0), Hh + min(-dy, 0))
    xs = slice(max(dx, 0), Ww + min(dx, 0)); xd = slice(max(-dx, 0), Ww + min(-dx, 0))
    o[yd, xd] = h[ys, xs]
    return o


def k_across(Hm, R, S, T):
    from scipy import ndimage
    Gg = WA['gates']; g = WA['grid_mm']; a = math.radians(WA['axis_deg']); c, s = math.cos(a), math.sin(a)
    Hs = gauss_nan(Hm, Gg['convex_sigma_mm'], g)
    huu = (shift(Hs, 0, 1) - 2 * Hs + shift(Hs, 0, -1)) / g ** 2; hvv = (shift(Hs, 1, 0) - 2 * Hs + shift(Hs, -1, 0)) / g ** 2
    huv = (shift(Hs, 1, 1) - shift(Hs, 1, -1) - shift(Hs, -1, 1) + shift(Hs, -1, -1)) / (4 * g ** 2)
    k = s * s * huu - 2 * c * s * huv + c * c * hvv
    Re = ndimage.binary_erosion(R, iterations=Gg['convex_erode_cells'])
    return [(float(s0), float(np.nanmean(k[Re & (np.abs(S - s0) < 0.5)])))
            for s0 in np.arange(Gg['convex_s'][0], Gg['convex_s'][1] + 1e-9, 0.5) if (Re & (np.abs(S - s0) < 0.5)).any()]


def chord_dev(Hm, R, paint, S, T, tc):
    BC = bc(); Gg = WA['gates']; ring = BC.dilate(R, Gg['chord_ring_cells']) & ~R & paint & np.isfinite(Hm); out = []
    for s0 in np.arange(Gg['chord_s'][0], Gg['chord_s'][1] + 0.01, 0.5):
        q = ring & (np.abs(S - s0) < 0.25); w = q & (T < tc); d = q & (T > tc)
        out.append((s0, math.degrees(math.atan((Hm[d].mean() - Hm[w].mean()) / (T[d].mean() - T[w].mean())))))
    a = np.array(out); dv = a[:, 1] - np.polyval(np.polyfit(a[:, 0], a[:, 1], 2), a[:, 0])
    return a, dv


def hausdorff(A, B):
    from scipy import ndimage
    ea = A & ~ndimage.binary_erosion(A); eb = B & ~ndimage.binary_erosion(B)
    if not ea.any() and not eb.any():
        return 0.0
    if not ea.any() or not eb.any():
        return 1e9
    da = ndimage.distance_transform_edt(~eb); db = ndimage.distance_transform_edt(~ea)
    return float(max(da[ea].max(), db[eb].max()))


def gates_a(base_json, cand_json, base_rnd, cand_rnd, warp_npz, out, rnd_tag='cand'):
    from scipy import ndimage
    from PIL import Image
    B = json.loads(Path(base_json).read_text()); C = json.loads(Path(cand_json).read_text())
    BA = np.load(str(Path(base_json).with_suffix('.arr.npz'))); CA = np.load(str(Path(cand_json).with_suffix('.arr.npz')))
    W = dict(np.load(warp_npz)); Gg = WA['gates']; G = CFG['gates']; R_ = {}; CTL = {}
    U, V, S, T = panel_axes(); Rg = W['R']; tc = W['tc']
    br = Path(base_rnd); cr = Path(cand_rnd)
    # luma at the owner's camera (and mirrored): residual after a quadratic, band / blob / rms
    lum = {}
    for cam in Gg['luma_cameras']:
        x0, y0, x1, y1 = B[cam]['box']; M = BA['mask_' + cam] & (CA['obj_' + cam] == 'body')
        Sp, Tp = pix_st(BA['loc_' + cam]); r = {}
        for tag, d in (('base', br / ('base-' + cam + '.png')), ('cand', cr / (rnd_tag + '-' + cam + '.png'))):
            L = luma(d)[y0:y1 + 1, x0:x1 + 1]; res = qresid(L, M); rms, bl = blob_rms(res, M)
            bd = band_depth(res, M, Sp, Tp, Gg['band_strip_mm'], Gg['band_bin_mm'])
            r[tag] = dict(band=max(bd['along_s'][0], bd['along_t'][0]), where=bd, blob=round(bl, 2), rms=round(rms, 2), px=int(M.sum()))
        r['ok'] = r['cand']['band'] <= Gg['band_max'] and r['cand']['blob'] <= Gg['blob_max'] and r['cand']['rms'] <= Gg['rms_max']
        r['base_fails'] = not (r['base']['band'] <= Gg['band_max'] and r['base']['blob'] <= Gg['blob_max'] and r['base']['rms'] <= Gg['rms_max'])
        lum[cam] = r
    R_['luma'] = dict(lum, ok=all(v['ok'] for v in lum.values()))
    # visibility at owner55: cand vs base >= levels over one coherent area
    vz = Gg['visibility']; x0, y0, x1, y1 = B[vz['camera']]['box']
    Lb = luma(br / ('base-' + vz['camera'] + '.png'))[y0:y1 + 1, x0:x1 + 1]; Lc = luma(cr / (rnd_tag + '-' + vz['camera'] + '.png'))[y0:y1 + 1, x0:x1 + 1]
    dd = np.abs(Lc - Lb); lab, n = ndimage.label((dd >= vz['levels']) & BA['mask_' + vz['camera']], np.ones((3, 3)))
    big = int(np.bincount(lab.ravel())[1:].max()) if n else 0
    R_['visibility'] = dict(max_levels=float(dd[BA['mask_' + vz['camera']]].max()), px_over=int(((dd >= vz['levels']) & BA['mask_' + vz['camera']]).sum()),
                            largest_area_px=big, ok=big >= vz['min_px'])
    # photo cameras: monotone gradient across the pillar
    ph = {}
    for cam in Gg['photo_cameras']:
        x0, y0, x1, y1 = C[cam]['box']; M = BA['mask_' + cam] & (CA['obj_' + cam] == 'body'); Sp, Tp = pix_st(BA['loc_' + cam])
        for tag, d in (('base', br / ('base-' + cam + '.png')), ('cand', cr / (rnd_tag + '-' + cam + '.png'))):
            L = luma(d)[y0:y1 + 1, x0:x1 + 1]; a = photo_rev(L, M, Sp, Tp, Gg['photo_s'])
            ph.setdefault(cam, {})[tag] = round(max(v for _, v in a), 2) if a else None
            if tag == 'cand':
                Lx = L.copy(); stripe = M & (np.abs(Tp - np.nanmedian(Tp[M])) < 0.4); Lx[stripe] -= 12
                ax = photo_rev(Lx, M, Sp, Tp, Gg['photo_s']); CTL['photo_stripe_' + cam] = round(max(v for _, v in ax), 2)
        ph[cam]['ok'] = ph[cam]['cand'] is not None and ph[cam]['cand'] <= Gg['photo_rev_max']
    R_['photo_monotone'] = dict(ph, ok=all(v['ok'] for v in ph.values()))
    CTL['photo_stripe_fails'] = all(v > Gg['photo_rev_max'] for k, v in CTL.items() if k.startswith('photo_stripe_'))
    # grid gates from the cand's own casts: chord, convexity, gap
    CAd = dict(CA); paint0 = W['paint_P']
    for side in SIDES:
        Hm = np.where(CAd['paint_' + side], CAd['H_' + side], np.nan)
        a, dv = chord_dev(Hm, Rg, paint0, S, T, tc)
        kk = k_across(Hm, Rg, S, T); kmax = max(v for _, v in kk)
        R_['chord_' + side] = dict(dev_max_deg=round(float(np.abs(dv).max()), 3), ok=bool(np.abs(dv).max() <= Gg['chord_dev_max_deg']))
        R_['convex_' + side] = dict(k_max=round(kmax, 4), at_s=[s for s, v in kk if v == kmax][0], ok=kmax <= Gg['convex_kmax'])
        if side == 'P':
            Hx = Hm.copy(); ring = bc().dilate(Rg, 3) & ~Rg & (T > tc); Hx[ring] += 0.2 * np.exp(-(S[ring] - 0.0) ** 2 / (2 * 1.5 ** 2))
            CTL['chord_bump_P'] = round(float(np.abs(chord_dev(Hx, Rg, paint0, S, T, tc)[1]).max()), 3)
        seal = (~BA['paint_' + side]) & (W['dR'] > 0) & (W['dR'] <= Gg['gap_reach_mm']) & (np.abs(W['D']) >= Gg['gap_min_field_mm']) \
            & (BA['H_' + side] - BA['Hb_' + side] > 0.02)
        g0 = BA['H_' + side] - BA['Hb_' + side]; g1 = CAd['H_' + side] - CAd['Hb_' + side]; dg = np.abs(g1 - g0)[seal]
        R_['gap_' + side] = dict(cells=int(seal.sum()), max_change_mm=round(float(np.nanmax(dg)), 4) if seal.any() else None,
                                 p99=round(float(np.nanpercentile(dg, 99)), 4) if seal.any() else None,
                                 ok=bool(seal.sum() > 100 and np.nanmax(dg) <= Gg['gap_max_mm']))
    # flat-step / zebra in the panel mask (owner camera, c01, photo-rear-left, both sides)
    fm = G['flat_step']['max_deg']; zm = G['zebra']['max_deg']; zp = G['zebra']['p99_deg']; cams = G['cameras']
    R_['flat_step'] = dict({k: (C[k]['flat_max'], B[k]['flat_max']) for k in cams}, ok=all(C[k]['flat_max'] <= fm for k in cams))
    R_['zebra'] = dict({k: (C[k]['zebra_max'], C[k]['zebra_p99'], B[k]['zebra_max'], B[k]['zebra_p99']) for k in cams},
                       ok=all(C[k]['zebra_max'] <= zm and C[k]['zebra_p99'] <= zp for k in cams))
    # topology, crossings
    R_['topology'] = dict(open=(B['open_edges'], C['open_edges']), nonmanifold=(B['nonmanifold_edges'], C['nonmanifold_edges']),
                          ok=C['open_edges'] <= B['open_edges'] and C['nonmanifold_edges'] <= B['nonmanifold_edges'])
    CTL['topology_drop_face_fails'] = C['ctl_topology_open_edges'] > B['open_edges']
    new = {k: (B['cross_pairs'].get(k, 0), v) for k, v in C['cross_pairs'].items() if v > B['cross_pairs'].get(k, 0)}
    R_['crossing'] = dict(new=new, ok=not new and set(C['cross_pairs']) >= set(B['cross_pairs']))
    CTL['crossing_push_fails'] = C['ctl_cross']['first_new'] is not None
    # see-through: a base body pixel may not become something else or deeper
    dmm = G['seethrough_depth_mm']; bad = {}; brk = {}
    for k in WA['gates']['box_cameras']:
        bo, bd, co_, cd = BA['obj_' + k], BA['dep_' + k], CA['obj_' + k], CA['dep_' + k]
        if bo.shape != co_.shape:
            bad[k] = 'box changed'; continue
        n = int(((bo == 'body') & ((co_ != 'body') | (cd > bd + dmm))).sum())
        if n:
            bad[k] = n
            bk = (bo == 'body') & (co_ != 'body')
            brk[k] = dict(background=int((bk & (co_ == '')).sum()), other={o: int((bk & (co_ == o)).sum()) for o in set(co_[bk]) if o},
                          body_deeper=int(((bo == 'body') & (co_ == 'body') & (cd > bd + dmm)).sum()))
        if k == 'owner55':
            cx = co_.copy(); cx[np.nonzero(bo == 'body')[0][:1], np.nonzero(bo == 'body')[1][:1]] = 'x'
            CTL['seethrough_one_px_fails'] = int(((bo == 'body') & ((cx != 'body') | (cd > bd + dmm))).sum()) > 0
    R_['seethrough'] = dict(bad=bad, ok=not bad)
    R_['seethrough_breakdown_info'] = dict(brk, ok=True)
    # diff zone: every moved vertex of every object lies in the field's zone
    Ab = np.load(str(Path(base_json).with_suffix('.allco.npz'))); Ac = np.load(str(Path(cand_json).with_suffix('.allco.npz'))); dz = {}
    for nm in Ab.files:
        if nm not in Ac.files or Ab[nm].shape != Ac[nm].shape:
            dz[nm] = 'vertex count changed'; continue
        mv = np.linalg.norm(Ac[nm] - Ab[nm], axis=1) > 0
        if not mv.any():
            continue
        z = warp_zone(W, Ab[nm], 'P') | warp_zone(W, Ab[nm], 'N')
        dz[nm] = dict(moved=int(mv.sum()), outside=int((mv & ~z).sum()), max_mm=round(float(np.linalg.norm(Ac[nm] - Ab[nm], axis=1).max()), 4))
        if nm == 'body':
            far = np.nonzero(~z)[0][0]; mv2 = mv.copy(); mv2[far] = True; CTL['diffzone_one_vertex_fails'] = bool((mv2 & ~z).any())
    R_['diff_zone'] = dict(dz, ok=all(isinstance(v, dict) and v['outside'] == 0 for v in dz.values()))
    # outlines: car silhouette (alpha) and glass, every registered camera
    O_ = Gg['outline']; ol = {}; ctl_ol = []
    for cam in O_['side_cameras'] + O_['other_cameras']:
        lim = O_['side_px'] if cam in O_['side_cameras'] else O_['other_px']
        if not (cr / ('sil-' + rnd_tag + '-' + cam + '.png')).exists():
            ol[cam] = dict(ok=False, why='not rendered'); continue
        ib = np.asarray(Image.open(br / ('sil-base-' + cam + '.png'))); ic = np.asarray(Image.open(cr / ('sil-' + rnd_tag + '-' + cam + '.png')))
        sb, sc = ib[..., 3] > 127, ic[..., 3] > 127
        gb = sb & (ib[..., :3].min(-1) > 127); gc = sc & (ic[..., :3].min(-1) > 127)
        hs, hg = hausdorff(sb, sc), hausdorff(gb, gc)
        ol[cam] = dict(sil_px=round(hs, 2), glass_px=round(hg, 2), ok=hs <= lim and hg <= O_['glass_px'])
        k = O_['control_shift_px']
        ctl_ol.append(hausdorff(sb, np.roll(sb, k, 1)) > lim and (not gb.any() or hausdorff(gb, np.roll(gb, k, 1)) > O_['glass_px']))
    R_['outline'] = dict(ol, ok=all(v['ok'] for v in ol.values()))
    CTL['outline_shift_fails_all'] = bool(ctl_ol) and all(ctl_ol)
    R_['s05_line_info'] = dict(N=(B['s05_N']['max_deg'], C['s05_N']['max_deg']), P=(B['s05_P']['max_deg'], C['s05_P']['max_deg']), ok=True)
    R_['ALL_PASS'] = all(g['ok'] for k, g in R_.items() if isinstance(g, dict))
    R_['negative_controls_in_memory'] = CTL
    Path(out).write_text(json.dumps(R_, indent=1, default=float))
    print(json.dumps({k: (v if k in ('ALL_PASS', 'negative_controls_in_memory') else v['ok']) for k, v in R_.items()}))
    return R_


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'buildA':
        build_a(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'measureA':
        measure_a(a[1], a[2])
    elif a[0] == 'renders':
        renders(a[1], a[2])
    elif a[0] == 'gatesA':
        gates_a(*a[1:])
    elif a[0] == 'build':
        build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'measure':
        measure(a[1], len(a) > 2 and a[2] == 'quick')
    elif a[0] == 'render':
        render(a[1], a[2], *(a[3:]))
    elif a[0] == 'gates':
        gates(a[1], a[2], a[3])
    else:
        raise SystemExit(__doc__)
