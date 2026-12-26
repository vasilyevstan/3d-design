"""R51-01 rear glass: narrow the dark ring round the rear screen (`seal`); roof header band (`header`, dropped).

The ring is the `rear surround` bead: one swept tube, 1440 rings x 16 profile vertices (vertex = ring*16 + k; see
agents/ref/rearglass.json). `seal` repaints the bead's visible bands outside seal_dark_bands [lo, hi] (of 0..11) in the body
paint; the bands lo..hi and the hidden underside keep the seal paint. Shipped: top edge [2, 5], side and deck edges
[2, 6] (seal_dark_sides): the lip roll stays dark; the inner wall (bands 0-1, seen face-on from every view across the
glass) and the outer slope go body colour. [2, 6] on the top edge reads > 0.35 mm at c09 (0.383); [2, 5] everywhere
leaves the sides and deck at 0.08-0.10 mm, thinner than the photograph.
No vertex moves and no face is added: the bead stays flush with the body, with no new step.

`header` is dropped: on the owner's photograph (photo-rear-left, registered) the crease-to-glass band is 1.4-2.0 mm, not
the 2-2.5 mm the catalogue asked for (numbers in rearglass.json "premise"); a >= 2 mm band would over-build it.

`flush` (REVIEW Step 133, run on the Step 132 file) reshapes the bead so its body-colour part meets the roof, pillar
and deck skin flush and tangent, with no raised lip or second contour beside the seam (flush_geometry; data in
rearglass.json "flush"), and repaints the dark range at flush.dark_bands / dark_sides. The glass, the crown and every
other object stay put; no top vertex rises.

    Blender -b BASE.blend --python-exit-code 1 -P rearglass.py -- build OUT.blend <seal|cand|ctl_ring|ctl_break|flush|ctl_lip|ctl_dark1>
    Blender -b X.blend    --python-exit-code 1 -P rearglass.py -- measure OUT.json
    python3 rearglass.py compare BASE.json X.json OUT.gates.json [seal|flush]

cand = seal (the header is dropped). Controls: ctl_ring = the whole bead dark (the shipped ring), must fail the
width gate; ctl_break = crown bump, one deleted bead triangle, bead pushed into the body and a hole in the boot deck,
must fail the static, manifold, intersection and see-through gates. `measure` writes OUT.json and, beside it,
OUT.<cam>.bg.npy (background mask) and OUT.<cam>.bead.npy (bead-alone mask) for every camera.
`compare ... flush` gates the visible seam width (median in flush.gates.seal_median_mm), the lip (lip_steps) and lets
the outline retreat where the base bead stood proud (new background only inside the base bead mask, connected to the
base background). Flush controls: ctl_lip = flush with the bead from k<proud_from> outward ctl_lip_mm proud (must fail
the lip gate); ctl_dark1 = flush with every visible band dark (must fail the width gate).
"""
import hashlib, json, math, os, sys
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / 'agents' / 'ref'
CFG = json.loads((REF / 'rearglass.json').read_text())
G = CFG['gates']
N_RING, N_PROF = CFG['rings'], CFG['profile']


# ---------------------------------------------------------------- build
def slot(o, name):
    for i, s in enumerate(o.material_slots):
        if s.material and s.material.name == name:
            return i
    raise SystemExit(f'{o.name}: no material slot {name}')


def bead_bands(o):
    import numpy as np
    me = o.data
    assert len(me.vertices) == N_RING * N_PROF, 'rear surround layout changed'
    pv = np.zeros(len(me.polygons) * 3, dtype=np.int64)
    me.polygons.foreach_get('vertices', pv)
    k = pv.reshape(-1, 3) % N_PROF
    lo = k.min(1); hi = k.max(1)
    return np.where((lo == 0) & (hi == N_PROF - 1), N_PROF - 1, lo)  # band index k of face (k, k+1)


def paint_seal(o, dark_all=False, reset=False):
    import numpy as np
    band = bead_bands(o)
    mi = np.zeros(len(o.data.polygons), dtype=np.int32)
    o.data.polygons.foreach_get('material_index', mi)
    seal, body = slot(o, CFG['seal_mat']), slot(o, CFG['body_mat'])
    if dark_all:
        mi[:] = seal
    else:
        lo, hi = (int(x) for x in os.environ.get('SEAL_DARK', '%d,%d' % tuple(CFG['seal_dark_bands'])).split(','))
        S = CFG.get('seal_dark_sides')
        slo, shi, ra, rb = (int(x) for x in os.environ.get('SEAL_SIDES', '%d,%d,%d,%d' % (*S['bands'], *S['rings']) if S else '%d,%d,0,-1' % (lo, hi)).split(','))
        pv = np.zeros(len(o.data.polygons) * 3, dtype=np.int64)
        o.data.polygons.foreach_get('vertices', pv)
        ring = pv.reshape(-1, 3).min(1) // N_PROF  # no face spans the ring-0 seam inside [ra, rb]
        side = (ring >= ra) & (ring < rb)  # side and deck edges; the rest is the top edge
        L = np.where(side, slo, lo); H = np.where(side, shi, hi)
        if reset:  # repaint over an already sealed bead (flush): the dark range goes back to the seal colour first
            mi[band <= CFG['body_bands_last']] = seal
        sel = (band <= CFG['body_bands_last']) & ((band < L) | (band > H))  # visible bands outside the dark range
        mi[sel] = body
    o.data.polygons.foreach_set('material_index', mi)
    o.data.update()
    return int((mi == body).sum())


def ctl_break():
    import bmesh
    import numpy as np
    from mathutils import Vector
    B = CFG['break']
    body = bpy.data.objects['body']; me = body.data
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    cx, cy, r = B['crown']
    d = np.hypot(co[:, 0] - cx, co[:, 1] - cy)
    top = (d < r) & (co[:, 2] > 40)
    co[top, 2] += B['bump'] * (1 - d[top] / r)
    me.vertices.foreach_set('co', co.ravel()); me.update()
    hx, hy, hs = B['hole']
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [f for f in bm.faces if abs(f.calc_center_median().x - hx) < hs / 2 and abs(f.calc_center_median().y - hy) < hs / 2
            and f.calc_center_median().z > 30 and f.normal.z > 0.8]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free()
    s = bpy.data.objects[CFG['surround']]; sm = s.data
    a, b = B['rings']
    for v in sm.vertices[a * N_PROF:b * N_PROF]:
        v.co.z -= B['push']
    bm = bmesh.new(); bm.from_mesh(sm); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[len(bm.faces) // 2]], context='FACES_ONLY'); bm.to_mesh(sm); bm.free()
    print('ctl_break: crown verts', int(top.sum()), 'deck faces deleted', len(kill))


def bead_frames(co):
    """Per-ring profile frame (world): tangent t, outward in-profile direction u (lip -> outer edge), normal n (up out of
    the skin). Profile coordinates of a point p: s = (p - lip).u, h = (p - lip).n."""
    import numpy as np
    t = np.roll(co[:, 5], -1, 0) - np.roll(co[:, 5], 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]
    d = co[:, CFG['outer_vertex'] - 1] - co[:, CFG['lip_vertex']]
    n = np.cross(t, d); n /= np.linalg.norm(n, axis=1)[:, None]; n[n[:, 2] < 0] *= -1
    u = np.cross(n, t); u[(u * d).sum(1) < 0] *= -1
    return t, u, n


def world_bvh(o):
    import numpy as np
    from mathutils.bvhtree import BVHTree
    me = o.data; v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', v)
    M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    return BVHTree.FromPolygons([tuple(x) for x in v], [tuple(p.vertices) for p in me.polygons])


def heights(bvh, lip, u, n, ss, top=3.0, depth=8.0):
    """Height h (along n) of the first surface of bvh under profile positions s (rays straight down -n); nan = no hit."""
    import numpy as np
    from mathutils import Vector
    out = np.full(len(ss), np.nan); idx = np.full(len(ss), -1)
    for i, s in enumerate(ss):
        p = lip + u * s + n * top
        loc, _, fi, _ = bvh.ray_cast(Vector(p), Vector(-n), depth)
        if loc is not None:
            out[i] = (np.array(loc) - lip) @ n; idx[i] = fi
    return out, idx


def skin_fit(body, lip, u, n, s_edge, F):
    """The body skin outside the bead, fitted as a polynomial h(s) over s_edge + [from, to] and extrapolated inward."""
    import numpy as np
    ss = s_edge + np.arange(F['from'], F['to'] + 1e-9, F['step'])
    h, _ = heights(body, lip, u, n, ss)
    ok = ~np.isnan(h)
    if ok.sum() < 4:
        return None
    return np.polyfit(ss[ok], h[ok], F['deg'] if ok.sum() >= 6 else 1)


def flush_legal(h, h0, s, hb, hg, F, proud):
    """Make one ring profile h (16 heights at in-profile positions s) a valid bead over the body heights hb (sampled
    on F['grid']): the top polyline k2..k10 stays at least eps_top above the body and never rises above its Step 132
    height (+proud); the underside k11 -> k12 -> k13 stays at least eps_bot above the body and t_min under the top,
    sitting as low as it may (so the top can lie flat on the skin); k13 stays eps_bot above the glass or body under
    it (hg, the glass tub) and t_min above k14, which keeps its Step 132 height over the tub rim; the inner wall k1 keeps its gap
    under the lip and stays above k0, k14 and k15. The top is raised only where no underside fits. Returns h."""
    import numpy as np
    lk, k11 = CFG['lip_vertex'], CFG['outer_vertex']; g = F['grid']; ET, EB, TM = F['eps_top'], F['eps_bot'], F['t_min']
    ok = ~np.isnan(hb); top = list(range(lk, k11)); st = s[top]
    hg = np.fmax(hb, hg); okg = ~np.isnan(hg)
    def lift(ks, eps):  # raise a polyline until it clears the body by eps
        for a_, b_ in zip(ks[:-1], ks[1:]):
            lo, hi = sorted((s[a_], s[b_]))
            m = ok & (g >= lo) & (g <= hi)
            if not m.any() or hi - lo < 1e-6:
                continue
            d = (hb[m] + eps - np.interp(g[m], [lo, hi], [h[a_], h[b_]] if s[a_] < s[b_] else [h[b_], h[a_]])).max()
            if d > 0:
                h[a_] += d; h[b_] += d
    def low_end(a_, b_, ps, ph):  # lowest h[b_] keeping the line a_ -> b_ at or above the points (ps, ph)
        w = (ps - s[a_]) / (s[b_] - s[a_]) if abs(s[b_] - s[a_]) > 1e-6 else np.zeros_like(ps)
        m = (w > 0.02) & (w <= 1 + 1e-9)
        return (h[a_] + (ph[m] - h[a_]) / w[m]).max() if m.any() else -np.inf
    def high_end(a_, b_, ps, ph):  # highest h[b_] keeping the line a_ -> b_ at or below the points
        w = (ps - s[a_]) / (s[b_] - s[a_]) if abs(s[b_] - s[a_]) > 1e-6 else np.zeros_like(ps)
        m = (w > 0.02) & (w <= 1 + 1e-9)
        return (h[a_] + (ph[m] - h[a_]) / w[m]).min() if m.any() else np.inf
    def raise_top(ps, need):  # raise the top polyline to at least need at ps (the vertex there, or the two bracketing it)
        for x, y in zip(np.atleast_1d(ps), np.atleast_1d(need)):
            d = y - np.interp(x, st, h[top])
            if d > 0:
                j = np.flatnonzero(np.abs(st - x) < 1e-9)
                if not len(j):
                    i = np.searchsorted(st, x); j = [max(i - 1, 0), min(i, len(st) - 1)]
                h[np.array(top)[j]] += d
    for _ in range(8):
        lift(top, ET)
        h[top] = np.minimum(h[top], h0[top] + proud)
        T = lambda x: np.interp(x, st, h[top])
        h[k11] = max(min(h[k11], h[k11 - 1] - (ET - EB)), np.interp(s[k11], g[ok], hb[ok]) + EB if ok.any() else -np.inf)
        raise_top(s[k11], h[k11] + (ET - EB))
        for a_, b_, floor in ((k11, 12, -np.inf), (12, 13, max(np.interp(s[13], g[okg], hg[okg]) + EB, h0[14] + TM))):
            lo_, hi_ = sorted((s[a_], s[b_]))
            mb = ok & (g >= lo_) & (g <= hi_); mt = (st >= lo_) & (st <= hi_)
            lo = max(low_end(a_, b_, g[mb], hb[mb] + EB), floor)
            hi = min(T(s[b_]) - TM, high_end(a_, b_, st[mt], h[top][mt] - TM))
            h[b_] = max(min(h[b_], hi), lo)
            if lo > hi:  # no underside fits under this top: raise the top over the chord
                ch = h[a_] + (h[b_] - h[a_]) * (st[mt] - s[a_]) / (s[b_] - s[a_])
                h[np.array(top)[mt]] = np.maximum(h[top][mt], ch + TM); raise_top(s[b_], h[b_] + TM)
        h[14] = min(h0[14], h[13] - TM)  # k14 keeps its Step 132 height over the tub rim (finer than the grid)
    for k in (14, 15):
        h[k] = min(h[k], np.interp(s[k], st, h[top]) - TM)
    h[1] = max(h[lk] - max(h0[lk] - h0[1], 0.01), h[0] + 0.01, h[14] + TM, h[15] + TM)
    h[lk] = max(h[lk], h[1] + 0.005)
    return h


def flush_geometry(o, proud=0.0):
    """Bring the bead's top down flush and tangent onto the skin (REVIEW Step 133). Each profile vertex moves only along
    its ring's normal n (its in-profile position s is kept); the glass-side vertex k0 never moves, and no top vertex
    rises. Per ring the skin outside the bead is fitted (skin_fit). The new top is a cubic (Hermite) from the lip to the
    outer edge: at the lip the skin continued inward (+eps_top) but never above Step 132's lip and at least lip_clear
    over the glass, level; at the outer edge eps_top over the skin with the skin's own slope, so the bead ends on the
    skin tangent, with no step. It takes the smooth minimum (radius smin) with the old top, so on the steep pillar sides
    the old flat top is kept near the lip and rolls down onto the skin. The underside follows only as far as it must.
    The change is smoothed along the rings (Gaussian, smooth_rings) and each ring made valid again (flush_legal); rings
    whose faces still cross anything in 3-D ease back toward Step 132 (backoff). proud then lifts the part from
    k<proud_from> outward by that much: the ctl_lip control."""
    import numpy as np
    F = dict(CFG['flush']); F['grid'] = np.arange(-0.1, 1.6, 0.01); ET, KS = F['eps_top'], F['smin']
    me = o.data; M = np.array(o.matrix_world)
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    co = (co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).reshape(N_RING, N_PROF, 3)
    t, u, n = bead_frames(co)
    body, glass = world_bvh(bpy.data.objects['body']), world_bvh(bpy.data.objects[CFG['glass_obj']])
    lk, k11 = CFG['lip_vertex'], CFG['outer_vertex']; TOP = slice(lk, k11)
    S, H, H0 = (np.zeros((N_RING, N_PROF)) for _ in range(3)); HB, HG = (np.zeros((N_RING, len(F['grid']))) for _ in range(2)); held = 0
    for r in range(N_RING):
        lip = co[r, lk]; rel = co[r] - lip; s = rel @ u[r]; h = rel @ n[r]; H0[r] = h; S[r] = s
        se = s[k11 - 1]
        HB[r] = heights(body, lip, u[r], n[r], F['grid'])[0]; HG[r] = heights(glass, lip, u[r], n[r], F['grid'])[0]
        c = skin_fit(body, lip, u[r], n[r], se, F['skin_fit'])
        if c is None:
            raise SystemExit(f'flush: ring {r}: no skin outside the bead')
        g0 = heights(glass, lip, u[r], n[r], [-F['glass_probe']])[0][0]
        L = min(np.polyval(c, 0) + ET, 0.0)
        if not np.isnan(g0) and L < g0 + F['lip_clear']:
            L = min(g0 + F['lip_clear'], 0.0); held += 1
        he, m1 = np.polyval(c, se) + ET, np.polyval(np.polyder(c), se)
        st, ht = s[TOP], h[TOP]; q = np.clip(st / se, 0, 1)
        ext = L * (2 * q ** 3 - 3 * q ** 2 + 1) + he * (3 * q ** 2 - 2 * q ** 3) + se * m1 * (q ** 3 - q ** 2)
        w = np.clip(0.5 + 0.5 * (ext - ht) / KS, 0, 1)  # polynomial smooth minimum
        new = h.copy(); new[TOP] = np.minimum(ext * (1 - w) + ht * w - KS * w * (1 - w), ht)
        H[r] = flush_legal(new, h, s, HB[r], HG[r], F, 0.0)
    D = H - H0; D[:, 0] = 0
    sg = F['smooth_rings']; m = 3 * sg; ker = np.exp(-0.5 * (np.arange(-m, m + 1) / sg) ** 2); ker /= ker.sum()
    D = np.stack([np.convolve(np.concatenate([D[-m:, k], D[:, k], D[:m, k]]), ker, 'valid') for k in range(N_PROF)], 1)
    Hf = np.stack([flush_legal(H0[r] + D[r], H0[r], S[r], HB[r], HG[r], F, 0.0) for r in range(N_RING)])
    Mi = np.linalg.inv(M)
    def put(Hx):
        loc = (co + (Hx - H0)[:, :, None] * n[:, None, :]).reshape(-1, 3) @ Mi[:3, :3].T + Mi[:3, 3]
        me.vertices.foreach_set('co', loc.ravel()); me.update()
    others = [bpy.data.objects[x] for x in ('body', CFG['glass_obj'], 'quarter_panel', 'dlo_chrome')]
    oth = [tri_bvh(x)[0] for x in others]; alpha = np.ones(N_RING); Hn = Hf; it = 0
    UND = [1, k11, 12, 13, 14, 15]; CH = [13, 12]  # underside; its chord under the top, by s ascending
    sb = F['backoff_taper_rings']; mb = 3 * sb; kb = np.exp(-0.5 * (np.arange(-mb, mb + 1) / sb) ** 2); kb /= kb.sum()
    for it in range(F['backoff_iter']):  # 3-D check: rings whose bead faces cross anything ease back toward Step 132
        put(Hn); b, sv = tri_bvh(o)
        bad = {min(sv[i]) // N_PROF for i, j in b.overlap(b) if i < j and not set(sv[i]) & set(sv[j])}
        bad |= {min(sv[i]) // N_PROF for t2 in oth for i, _ in b.overlap(t2)}
        if not bad:
            break
        alpha[np.array(sorted(bad))] *= F['backoff']
        q = np.fmax.reduce([np.roll(1 - alpha, j) for j in range(-2 * sb, 2 * sb + 1)])  # taper the easing over
        q = np.convolve(np.concatenate([q[-mb:], q, q[:mb]]), kb, 'valid')  # neighbouring rings: no step, no notch
        a_ = 1 - np.maximum(q, 1 - alpha)  # the underside eases first; the top only once the underside is spent
        au, at = np.clip(2 * a_ - 1, 0, 1), np.clip(2 * a_, 0, 1)
        A = np.where(np.isin(np.arange(N_PROF), UND), au[:, None], at[:, None])
        Hn = H0 + A * (Hf - H0)
        for r in np.flatnonzero(a_ < 1):  # the top stays t_min over the eased underside chord
            ch = np.interp(S[r, TOP], S[r, CH], Hn[r, CH]) + F['t_min']
            Hn[r, TOP] = np.minimum(np.maximum(Hn[r, TOP], ch), H0[r, TOP])
            Hn[r, k11 - 1] = max(Hn[r, k11 - 1], Hn[r, k11] + ET - F['eps_bot'])
    else:
        raise SystemExit(f'flush: bead still crosses on {len(bad)} rings after {F["backoff_iter"]} back-offs')
    if proud:
        Hn = Hn.copy(); Hn[:, F['proud_from']:k11 + 3] += proud
    put(Hn)
    dh = (Hn - H0)[:, TOP]
    print(f'flush: top moved {dh.min():+.3f}..{dh.max():+.3f} mm (median {np.median(dh):+.3f}); lip held above the '
          f'glass on {held} rings; {int((alpha < 1).sum())} rings eased back (min alpha {alpha.min():.2f}, tapered over {sb} rings) in {it} passes')
    return Hn - H0


def build(out, mode):
    o = bpy.data.objects[CFG['surround']]
    if mode in ('header', 'ctl_noheader'):
        raise SystemExit(f'{mode}: dropped, the header premise fails on the owner photograph (rearglass.json premise)')
    if mode in ('seal', 'cand'):
        print('seal: faces repainted body', paint_seal(o))
    elif mode in ('flush', 'ctl_lip', 'ctl_dark1'):
        F = CFG['flush']
        flush_geometry(o, proud=F['ctl_lip_mm'] if mode == 'ctl_lip' else 0.0)
        os.environ.setdefault('SEAL_DARK', '%d,%d' % tuple(F['dark_bands']))
        os.environ.setdefault('SEAL_SIDES', '%d,%d,%d,%d' % (*F['dark_sides']['bands'], *F['dark_sides']['rings']))
        if mode == 'ctl_dark1':  # the whole visible bead dark on the flush shape
            os.environ['SEAL_DARK'] = '%d,%d' % tuple(F['ctl_dark1_bands'])
            os.environ['SEAL_SIDES'] = '%d,%d,0,%d' % (*F['ctl_dark1_bands'], N_RING)
        print(f'{mode}: faces painted body', paint_seal(o, reset=True))
    elif mode == 'ctl_ring':
        paint_seal(o, dark_all=True); print('ctl_ring: whole bead in', CFG['seal_mat'])
    elif mode == 'ctl_break':
        ctl_break()
    else:
        raise SystemExit('mode: seal|cand|ctl_ring|ctl_break|flush|ctl_lip|ctl_dark1')
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
    print('saved', out)


# ---------------------------------------------------------------- measure
def edge_counts(me):
    import numpy as np
    le = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('edge_index', le)
    c = np.bincount(le, minlength=len(me.edges))
    return int((c == 1).sum()), int((c > 2).sum()) + int((c == 0).sum())


def digest(me, attr, n, dtype):
    import numpy as np
    a = np.zeros(n * (3 if attr == 'co' else 1), dtype=dtype)
    (me.vertices if attr == 'co' else me.polygons).foreach_get(attr, a)
    return hashlib.sha256(a.tobytes()).hexdigest()[:16]


def tri_bvh(o):
    import bmesh
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    t = BVHTree.FromBMesh(bm); vs = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    return t, vs


def intersections():
    s, sv = tri_bvh(bpy.data.objects[CFG['surround']])
    self_pairs = sum(1 for i, j in s.overlap(s) if i < j and not set(sv[i]) & set(sv[j]))
    out = {'surround_self': self_pairs}
    for n in ('body', CFG['glass_obj'], 'quarter_panel', 'dlo_chrome'):
        t, _ = tri_bvh(bpy.data.objects[n]); out['surround_x_' + n] = len(s.overlap(t))
    return out


def crown():
    from mathutils import Vector
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); st = CFG['crown_stations']; h = {}
    for x in st['x']:
        for y in st['y']:
            hit, loc, *_ = S.ray_cast(dg, Vector((x, y, 100)), Vector((0, 0, -1)))
            h[f'{x},{y}'] = round(loc.z, 5) if hit else None
    return h


def camera(name):
    from mathutils import Quaternion
    S = bpy.context.scene
    marks = {f'c{m.frame:02d}': m.camera for m in S.timeline_markers}
    if name in marks:
        return marks[name], S.render.resolution_x, S.render.resolution_y
    j = json.loads((REF / 'cameras' / (name + '.json')).read_text())
    d = bpy.data.cameras.new(name); c = bpy.data.objects.new(name, d); S.collection.objects.link(c)
    c.location = j['location']; c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Quaternion(j['rotation_quat_wxyz'])
    d.type = j['type']; d.lens = j['lens_mm']; d.sensor_width = j.get('sensor_width_mm') or 36
    for k in ('sensor_fit', 'shift_x', 'shift_y'):
        if j.get(k) is not None:
            setattr(d, k, j[k])
    if j.get('ortho_scale'):
        d.ortho_scale = j['ortho_scale']
    d.clip_start = 10; d.clip_end = 2000
    return c, j['width'], j['height']


CLS = {'bg': 0, 'body': 1, 'glass': 2, 'dark': 3, 'other': 4}
PAL = {1: (0, 1, 0), 2: (0, 0, 1), 3: (1, 0, 0), 4: (1, 1, 1)}


def id_setup():
    S = bpy.context.scene
    for m in list(S.timeline_markers):  # bound markers would override S.camera at render time
        S.timeline_markers.remove(m)
    for m in bpy.data.materials:
        k = 1 if m.name == CFG['body_mat'] else 2 if m.name == CFG['glass_mat'] else 3 if m.name in CFG['dark_mats'] else 4
        m.diffuse_color = (*PAL[k], 1)
    sh = S.display.shading
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = False
    sh.show_specular_highlight = False; sh.show_object_outline = False
    S.display.render_aa = 'OFF'; S.render.film_transparent = True
    S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'
    S.view_settings.exposure = 0; S.view_settings.gamma = 1
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
    S.render.resolution_percentage = 100


def id_render(cam, w, h, path):
    import numpy as np
    S = bpy.context.scene
    S.camera = cam; S.render.resolution_x = w; S.render.resolution_y = h
    bpy.context.view_layer.update()
    S.render.filepath = path; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path); px = np.zeros(w * h * 4, dtype=np.float32); im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    px = px.reshape(h, w, 4)[::-1]
    cls = np.full((h, w), CLS['other'], dtype=np.uint8)
    rgb = px[..., :3] > 0.5
    for k, c in PAL.items():
        cls[(rgb == np.array(c, bool)).all(-1)] = k
    cls[px[..., 3] < 0.5] = CLS['bg']
    return cls


def bead_mask(cam, w, h, path):
    """Pixels the bead alone covers (every other object hidden): where a flush bead may give way to background."""
    keep = {o.name: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name != CFG['surround']
    try:
        return id_render(cam, w, h, path) != CLS['bg']
    finally:
        for o in bpy.data.objects:
            o.hide_render = keep[o.name]


def seal_widths(cam, w, h, cls):
    """Visible dark-ring width per sampled ring -> (ring, visible_mm, valid, chord_mm).
    visible_mm (the gate metric, the brief's "visible width"): the dark run through the lip, walked perpendicular to
    the projected ring tangent, in px divided by the isotropic px per mm at the lip's depth - how a photograph is read.
    Valid only if the walk leaves the run into glass (or the body-colour wall) on the inside and body on the outside (no dark run: width 0, valid
    if glass and body meet there). chord_mm (diagnostic): the same run walked along the projected lip->outer chord and
    divided by the chord's own foreshortened px per mm (a surface width; it over-reads walls seen face-on)."""
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    S = bpy.context.scene; o = bpy.data.objects[CFG['surround']]; me = o.data; M = o.matrix_world
    li, ou = CFG['lip_vertex'], CFG['outer_vertex']
    Mi = cam.matrix_world.inverted()
    def px(p):
        v = world_to_camera_view(S, cam, p); return np.array([v.x * w, (1 - v.y) * h]), v.z
    def run(a, d, lo, hi):
        ts = np.arange(lo, hi, 0.25)
        pts = a[None] + ts[:, None] * d[None]
        ix = np.clip(pts[:, 0].astype(int), 0, w - 1); iy = np.clip(pts[:, 1].astype(int), 0, h - 1)
        c = cls[iy, ix]; dark = c == CLS['dark']
        i0 = int(np.argmin(np.abs(ts)))
        near = np.where(dark & (np.abs(ts) <= 3))[0]
        if not len(near):  # no dark: glass must meet body within 3 px of the lip
            gl = np.where((c == CLS['glass']) & (np.abs(ts) <= 3) & (ts <= 0))[0]
            bo = np.where((c == CLS['body']) & (np.abs(ts) <= 3))[0]
            return 0.0, bool(len(gl) and len(bo))
        i0 = near[np.argmin(np.abs(ts[near]))]; i, j = i0, i0
        while i > 0 and dark[i - 1]: i -= 1
        while j < len(ts) - 1 and dark[j + 1]: j += 1
        # inside: the glass, or the body-colour wall when the wall is repainted; outside: the body
        ok = c[max(i - 4, 0)] in (CLS['glass'], CLS['body']) and c[min(j + 4, len(ts) - 1)] == CLS['body']
        return ts[j] - ts[i] + 0.25, bool(ok)
    res = []
    for r in range(0, N_RING, G['seal_ring_step']):
        P2 = M @ me.vertices[r * N_PROF + li].co; P11 = M @ me.vertices[r * N_PROF + ou].co
        a, za = px(P2); b, _ = px(P11)
        L = np.linalg.norm(b - a); chord = (P11 - P2).length
        face_on = cam.data.lens / cam.data.sensor_width * w / -(Mi @ P2).z
        scale = L / chord
        if za <= 0 or scale < 0.3 * face_on:  # behind the camera, or the bead seen edge-on
            continue
        d = (b - a) / L
        q, _ = px(M @ me.vertices[((r + 1) % N_RING) * N_PROF + li].co)
        p_, _ = px(M @ me.vertices[((r - 1) % N_RING) * N_PROF + li].co)
        t = q - p_; t = t / (np.linalg.norm(t) or 1); nrm = np.array([-t[1], t[0]])
        if nrm @ d < 0:
            nrm = -nrm  # point outward, from glass to body
        n2, ok = run(a, nrm, -16, L + 16)
        n1, ok1 = run(a, d, -16, L + 16)
        res.append((r, float(n2 / face_on), ok, float(n1 / scale) if ok1 else None))
    return res


def lip_steps():
    """Lip per ring (REVIEW Step 133): [step, bump] in mm over the body-colour samples of the bead's outer lip_band.
    step: the bead's height above the skin continued inward from outside the bead (fitted over lip_fit, wider than
    the build's window), max over the outer junction_mm, where a height step reads as a second contour. bump: the
    bead's height over the skin above the chord from 0 at chord_out_mm outside the edge to its value at lip_band
    inside it, max over the band: a crest or shoulder beside the seam (the skin's own curvature taken out). A concave
    ramp up to glass that stands proud of the skin (deck) lies under the chord and is no lip. Rays straight down the
    ring normal, bead and body separately."""
    import numpy as np
    o = bpy.data.objects[CFG['surround']]; me = o.data; M = np.array(o.matrix_world)
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    co = (co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).reshape(N_RING, N_PROF, 3)
    t, u, n = bead_frames(co)
    body, bead = world_bvh(bpy.data.objects['body']), world_bvh(o)
    mi = np.zeros(len(me.polygons), dtype=np.int32); me.polygons.foreach_get('material_index', mi)
    is_body = mi == slot(o, CFG['body_mat']); L = CFG['flush']['gates']; out = {}
    for r in range(0, N_RING, L['lip_ring_step']):
        lip = co[r, CFG['lip_vertex']]; se = (co[r, CFG['outer_vertex'] - 1] - lip) @ u[r]
        c = skin_fit(body, lip, u[r], n[r], se, L['lip_fit'])
        ss = np.arange(se - L['lip_band_mm'], se + 0.02, 0.01)
        hv, fi = heights(bead, lip, u[r], n[r], ss)
        ok = (fi >= 0) & is_body[np.maximum(fi, 0)]
        if not ok.any() or c is None:
            out[r] = None; continue
        sk = np.polyval(c, ss); j = ok & (ss >= se - L['junction_mm'])
        step = (hv[j] - sk[j]).max() if j.any() else (hv[ok] - sk[ok]).max()
        d = hv[ok] - sk[ok]; s0, s1 = ss[ok][0], se + L['chord_out_mm']  # height over the skin; the skin there is 0
        bump = (d - d[0] * (s1 - ss[ok]) / (s1 - s0)).max()
        out[r] = [round(float(step), 4), round(float(bump), 4)]
    return out


def measure(out):
    import numpy as np
    out = Path(out).resolve(); S = bpy.context.scene
    R = {'file_sha256': hashlib.file_digest(open(bpy.data.filepath, 'rb'), 'sha256').hexdigest(), 'objects': {}}
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type != 'MESH':
            continue
        me = o.data; op, nm = edge_counts(me)
        R['objects'][o.name] = {'v': len(me.vertices), 'f': len(me.polygons), 'open': op, 'nonmanifold': nm,
                                'co': digest(me, 'co', len(me.vertices), np.float32),
                                'mat': digest(me, 'material_index', len(me.polygons), np.int32),
                                'matrix': [round(x, 6) for row in o.matrix_world for x in row]}
    R['crown'] = crown()
    R['intersections'] = intersections()
    R['lip'] = lip_steps()
    cams = {n: camera(n) for n in CFG['cams']}
    id_setup()
    R['bg'] = {}; R['seal'] = {}
    for n, (cam, w, h) in cams.items():
        k = G['seal_scale'] if n in G['seal_cams'] + G.get('seal_report_cams', []) else CFG['cam_scale']
        cls = id_render(cam, w * k, h * k, str(out.with_suffix(f'.{n}.id.png')))
        bg = cls == CLS['bg']; np.save(out.with_suffix(f'.{n}.bg.npy'), np.packbits(bg))
        R['bg'][n] = {'shape': list(bg.shape), 'count': int(bg.sum())}
        np.save(out.with_suffix(f'.{n}.bead.npy'), np.packbits(bead_mask(cam, w * k, h * k, str(out.with_suffix(f'.{n}.bead.png')))))
        if n in G['seal_cams'] + G.get('seal_report_cams', []):
            sw = seal_widths(cam, w * k, h * k, cls)
            v = [x for _, x, ok, _ in sw if ok]
            va = [x for _, x, _, _ in sw]
            v2 = [y for _, _, _, y in sw if y is not None]
            R['seal'][n] = {'samples': len(sw), 'valid': len(v), 'median': float(np.median(v)) if v else None,
                            'p90': float(np.percentile(v, 90)) if v else None, 'max': float(max(v)) if v else None,
                            'chord_median': float(np.median(v2)) if v2 else None, 'chord_p90': float(np.percentile(v2, 90)) if v2 else None,
                            'chord_valid': len(v2), 'all_p90': float(np.percentile(va, 90)) if va else None,
                            'all_max': float(max(va)) if va else None,
                            'widths': [[r, round(x, 4) if ok else None, None if y is None else round(y, 4), round(x, 4)] for r, x, ok, y in sw]}
            print(f'SEAL {n}: valid {len(v)}/{len(sw)} median {R["seal"][n]["median"]} p90 {R["seal"][n]["p90"]} | chord (diagnostic) median {R["seal"][n]["chord_median"]} p90 {R["seal"][n]["chord_p90"]}')
    out.write_text(json.dumps(R, indent=1))
    print('measured', out)


# ---------------------------------------------------------------- compare (plain python)
def compare(base, cand, out, mode='seal'):
    import numpy as np
    B = json.loads(Path(base).read_text()); C = json.loads(Path(cand).read_text()); gates = []
    FG = CFG['flush']['gates'] if mode == 'flush' else None
    def gate(name, ok, line):
        gates.append({'gate': name, 'pass': bool(ok), 'detail': line}); print(f'GATE {name}: {"PASS" if ok else "FAIL"} {line}')
    for n in G['seal_cams']:
        s, b = C['seal'][n], B['seal'][n]
        okv = s['valid'] >= G['valid_min_fraction'] * s['samples']
        val = s[G['seal_stat']]
        if FG:
            lo, hi = FG['seal_median_mm']; md = s['median']
            gate(f'seal_width_{n}', okv and md is not None and lo <= md <= hi and val <= FG['seal_p90_max_mm'],
                 f'visible median {md:.3f} mm in [{lo}, {hi}], p90 {val:.3f} <= {FG["seal_p90_max_mm"]} (max {s["max"]:.3f}; '
                 f'valid {s["valid"]}/{s["samples"]}); base median {b["median"]:.3f}, p90 {b["p90"]:.3f}')
            continue
        gate(f'seal_width_{n}', okv and val is not None and val <= G['seal_max_mm'],
             f'visible {G["seal_stat"]} {val:.3f} mm (median {s["median"]:.3f}, max {s["max"]:.3f}; valid {s["valid"]}/{s["samples"]}; '
             f'all samples p90 {s["all_p90"]:.3f}; chord-walk diagnostic p90 {s["chord_p90"]:.3f}) '
             f'<= {G["seal_max_mm"]}; base {b[G["seal_stat"]]:.3f}')
    surround = CFG['surround']
    if FG:
        lipv = lambda x: max(x) if isinstance(x, list) else x  # [step, bump]; a pre-Step 133 file holds the step only
        v = np.array([lipv(x) for x in C['lip'].values() if x is not None]); vb = np.array([lipv(x) for x in B['lip'].values() if x is not None])
        zones = {z: np.array([lipv(x) for r, x in C['lip'].items() if x is not None and any(a <= int(r) < b for a, b in rr)])
                 for z, rr in FG['lip_zones'].items()}
        p95 = lambda a: np.percentile(a, 95) if len(a) else 0.0  # no body-colour bead left: no lip
        gate('lip_step', p95(v) <= FG['lip_p95_max_mm'] and all(p95(z) <= FG['lip_p95_max_mm'] for z in zones.values()),
             f'p95 {p95(v):.3f} mm (max {v.max() if len(v) else 0:.3f}, rings {len(v)}; ' +
             ', '.join(f'{z} p95 {p95(a):.3f}' for z, a in zones.items()) +
             f') <= {FG["lip_p95_max_mm"]}; base p95 {p95(vb):.3f}, max {vb.max():.3f}')
    moved = [k for k in B['objects'] if k not in C['objects'] or C['objects'][k]['co'] != B['objects'][k]['co']
             or C['objects'][k]['matrix'] != B['objects'][k]['matrix']]
    if FG:  # the bead itself may move (flush); only its own shape changes
        moved = [k for k in moved if k != surround]
    repaint = [k for k in B['objects'] if k != surround and k in C['objects'] and C['objects'][k]['mat'] != B['objects'][k]['mat']]
    extra = [k for k in C['objects'] if k not in B['objects']]
    gate('static_outside_zone', not moved and not repaint and not extra,
         f'objects moved {moved or 0}, repainted outside the bead {repaint or 0}, added {extra or 0}')
    dz = [abs((C['crown'][k] or 0) - (B['crown'][k] or 0)) for k in B['crown']]
    gate('crown', max(dz) == 0, f'max |dz| {max(dz):.5f} mm at {len(dz)} stations')
    bad = [k for k in B['objects'] if k in C['objects'] and
           (C['objects'][k]['open'], C['objects'][k]['nonmanifold']) != (B['objects'][k]['open'], B['objects'][k]['nonmanifold'])]
    gate('manifold', not bad, 'open/non-manifold counts changed: ' + (', '.join(
        f'{k} {B["objects"][k]["open"]}/{B["objects"][k]["nonmanifold"]}->{C["objects"].get(k, {}).get("open")}/'
        f'{C["objects"].get(k, {}).get("nonmanifold")}' for k in bad) or 'none'))
    up = {k: (B['intersections'][k], C['intersections'][k]) for k in B['intersections'] if C['intersections'][k] > B['intersections'][k]}
    gate('intersections', not up, f'{C["intersections"]} (base {B["intersections"]})')
    new = {}
    retreat = {}
    for n in B['bg']:
        bb = np.unpackbits(np.load(Path(base).with_suffix(f'.{n}.bg.npy')))
        cb = np.unpackbits(np.load(Path(cand).with_suffix(f'.{n}.bg.npy')))
        k = int((cb & (1 - bb)).sum())
        if FG and k:  # a flush bead may only give way at the outline, where the base bead stood (silhouette retreat)
            sh = B['bg'][n]['shape']; N = sh[0] * sh[1]
            bb2, nw = bb[:N].reshape(sh).astype(bool), (cb & (1 - bb))[:N].reshape(sh).astype(bool)
            bead = np.unpackbits(np.load(Path(base).with_suffix(f'.{n}.bead.npy')))[:N].reshape(sh).astype(bool)
            reach = bb2.copy()
            while True:
                g = reach.copy(); g[1:] |= reach[:-1]; g[:-1] |= reach[1:]; g[:, 1:] |= reach[:, :-1]; g[:, :-1] |= reach[:, 1:]
                g &= nw | bb2
                if (g == reach).all():
                    break
                reach = g
            bad = int((nw & ~(reach & bead)).sum())
            retreat[n] = k - bad
            k = bad
        if k:
            new[n] = k
    gate('no_see_through', not new, f'new background px per camera: {new or 0} ({len(B["bg"])} cameras)' +
         (f'; outline retreat where the base bead stood (allowed): {retreat}' if FG else ''))
    Path(out).write_text(json.dumps({'base': B['file_sha256'], 'cand': C['file_sha256'], 'gates': gates,
                                     'all_pass': all(g['pass'] for g in gates)}, indent=1))
    print('ALL', 'PASS' if all(g['pass'] for g in gates) else 'FAIL')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'compare':
        compare(*a[1:5])
    else:
        import bpy
        {'build': lambda: build(a[1], a[2]), 'measure': lambda: measure(a[1])}[a[0]]()
