"""Round 19 standing gates S1-S6 and the C21 repairs of the review37 lead ruling (sections 2 and P0).
Imported by checks.py after its own rows; everything is measured on the evaluated scene at RENDER subdivision.

S1 body strict self-crossings, whole body (<= 234, may only go down) and per packet box (0)
S2 non-feature chord departure: two orthogonal pairs of 2 mm in-surface chords per outer body vertex and triangle centroid in a box; a chord
   whose centre lies within the exclusion of a named crease (cage edges with a crease weight), an opening
   rim (0.5) or a recess groove (0.4 from its line) is not counted. Value = max |sag| (mm)
S3 seat air at designed attachments: ray sections every 1 mm (air = host hit - innermost feature hit along the ray), or
   for sweeps the distance from each 1 mm path bin to the host
S4 path continuity of the boot shut: section centroids, split into legs at corners (> 45 deg), deviation step between
   samples 0.25 mm apart along each leg (<= 0.30) and shared endpoints between objects (<= 0.02)
S5 strict crossings between visible trim and its host (0)
S6 near-coplanar visible pairs: feature triangle centroids < 0.01 mm from the host with |dot| > 0.999 (0)

Scope (GATES_SCOPE): 'all' (default) = every row is hard, so iteration 37 FAILs; a packet list such as 'A' makes that
packet's rows and the '*' rows hard and reports the others as OPEN, which FAIL only when worse than the
iteration-37 baseline (agents/ref/gates-37.json; GATES_WRITE_BASE=1 writes it from the open blend)."""
import bpy, json, math, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
BASEF = os.path.join(HERE, '..', 'agents', 'ref', 'gates-37.json')
SCOPE = os.environ.get('GATES_SCOPE', 'all')
OBJ = bpy.data.objects
# packet boxes: (packet, x0, x1, |y|0, |y|1, z0, z1, S2 limit, named-crease exclusion mm)
BOX = {
    'A2_deck_corner': ('A2', 64, 70, 18, 26, 28, 32, 0.25, 0.6),
    'A3_C_foot': ('A3', 38, 50, 15, 25, 30, 36, 0.25, 0.5),
    'A3_x25_49': ('A', 25, 49, 0, 40, -5, 60, None, None),
    'B1_front_header': ('B', -17, -11, 14, 20, 40, 44, 0.25, 0.5),
    'B2_rear_header': ('B', 24, 30, 14, 20, 40, 44, 0.25, 0.5),
    'B3_A_shoulder': ('B', -34, -28, 20, 25, 28, 31, 0.25, 0.0),      # ruling B3 excludes only the shut groove
    'B3_B_shoulder': ('B', 1, 7, 22, 25, 28.5, 30.5, 0.25, 0.0),
    'C1_bonnet': ('C', -66, -35, 0, 21, 20, 32, 0.15, 1.0),
    'C2_wing_front': ('C', -70, -62, 19, 26, 20, 24, 0.25, 0.5),
    'C2_wing_arch': ('C', -50, -44, 22, 26, 26, 29, 0.25, 0.5),
}
CUTTERS = ('cut_shut_front', 'cut_shut_mid', 'cut_shut_rear', 'cut_grille', 'cut_fog', 'cut_intake', 'cut_plate')
CUT_EX = 0.2        # from the cutter surface: the grooves are 0.4 wide, so +-0.4 from the groove line


def evmesh(ob, dg):
    """World-space vertices, triangles, triangle normals and vertex normals of the evaluated object."""
    ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    M = np.array(ob.matrix_world); n = len(me.vertices)
    v = np.empty(n*3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    vn = np.empty(n*3); me.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
    vn /= np.maximum(1e-12, np.linalg.norm(vn, axis=1))[:, None]
    t = np.empty(len(me.loop_triangles)*3, np.int64); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    grp = {}
    names = [g.name for g in ob.vertex_groups]
    if names and len(me.vertices):
        for nm in ('g_feat', 'g_rim', 'inner'):
            if nm in names:
                gi = names.index(nm)
                grp[nm] = np.array([max((g.weight for g in vx.groups if g.group == gi), default=0.0) for vx in me.vertices])
    ev.to_mesh_clear()
    e1, e2 = v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]; fn = np.cross(e1, e2)
    area = np.linalg.norm(fn, axis=1)/2; fn /= np.maximum(1e-12, 2*area)[:, None]
    return dict(v=v, t=t, fn=fn, vn=vn, area=area, grp=grp,
                tree=BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True) if len(t) else None)


def segtri(P, Q):
    """Strict test: an edge of triangle P, shrunk off its ends, pierces the interior of triangle Q."""
    V0 = Q[:, 0]; E1 = Q[:, 1] - V0; E2 = Q[:, 2] - V0; out = np.zeros(len(Q), bool)
    for i in range(3):
        O = P[:, i]; d = P[:, (i + 1) % 3] - O; H = np.cross(d, E2)
        a = (H*E1).sum(1); ok = abs(a) > 1e-10; inv = np.divide(1., a, out=np.zeros_like(a), where=ok)
        S = O - V0; u = inv*(S*H).sum(1); K = np.cross(S, E1); w = inv*(d*K).sum(1); l = inv*(E2*K).sum(1)
        e = 1e-4; out |= ok & (u > e) & (w > e) & (u + w < 1 - e) & (l > e) & (l < 1 - e)
    return out


def cross_mid(a, b=None):
    """Midpoints of strict crossing triangle pairs between meshes a and b (self-crossings when b is None)."""
    if a['tree'] is None or (b is not None and b['tree'] is None):
        return np.zeros((0, 3))
    s = b is None; b = a if s else b
    O = np.array(a['tree'].overlap(b['tree']), int).reshape(-1, 2)
    if s:
        O = O[O[:, 0] < O[:, 1]]; A, B = a['t'][O[:, 0]], a['t'][O[:, 1]]
        O = O[~(A[:, :, None] == B[:, None, :]).any(axis=(1, 2))]
    if not len(O):
        return np.zeros((0, 3))
    P, Q = a['v'][a['t'][O[:, 0]]], b['v'][b['t'][O[:, 1]]]; k = segtri(P, Q) | segtri(Q, P)
    return (P[k].mean(1) + Q[k].mean(1))/2


def folds(a, b):
    """Centroids of edge-adjacent triangle pairs folded back on each other (normal turn > 120 deg) in box b."""
    t = a['t']; E = np.sort(np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]], axis=1); f = np.tile(np.arange(len(t)), 3)
    o = np.lexsort(E.T[::-1]); E, f = E[o], f[o]; same = (E[1:] == E[:-1]).all(1)
    i, j = f[:-1][same], f[1:][same]; k = (a['fn'][i]*a['fn'][j]).sum(1) < -0.5
    c = (a['v'][t[i[k]]].mean(1) + a['v'][t[j[k]]].mean(1))/2
    return c[inbox(c, b)] if len(c) else c


def inbox(p, b):
    _, x0, x1, y0, y1, z0, z1 = b[:7]; ay = np.abs(p[:, 1])
    return (p[:, 0] >= x0) & (p[:, 0] <= x1) & (ay >= y0) & (ay <= y1) & (p[:, 2] >= z0) & (p[:, 2] <= z1)


def tag_features(body):
    """Vertex groups on the body cage (not saved): g_feat = vertices of named crease edges (crease weight > 0, not a
    rim), g_rim = vertices of opening rims (boundary edges off the centreline)."""
    me = body.data; cr = me.attributes.get('crease_edge'); cnt = {}
    for p in me.polygons:
        for ek in p.edge_keys:
            cnt[ek] = cnt.get(ek, 0) + 1
    feat, rim = set(), set()
    for e in me.edges:
        a, b = e.vertices
        if cnt.get(e.key, 0) == 1:
            if not (abs(me.vertices[a].co.y) < 1e-9 and abs(me.vertices[b].co.y) < 1e-9):
                rim |= {a, b}
        elif cr and cr.data[e.index].value > 0.05:
            feat |= {a, b}
    for nm, s in (('g_feat', feat), ('g_rim', rim)):
        g = body.vertex_groups.get(nm) or body.vertex_groups.new(name=nm)
        g.add(sorted(s), 1.0, 'REPLACE')


def first_hit(tree, o, d, far=200.0):
    loc, nrm, i, dist = tree.ray_cast(Vector(o), Vector(d), far)
    return (None, None, None) if loc is None else (np.array(loc), np.array(nrm), dist)


def all_hits(tree, o, d, far=200.0):
    o = Vector(o); d = Vector(d); out, t0 = [], 0.0
    for _ in range(16):
        loc, _, _, dist = tree.ray_cast(o, d, far - t0)
        if loc is None:
            break
        t0 += dist; out.append(t0); o = loc + d*1e-4; t0 += 1e-4
    return out


def s2_box(B, b, ex_named, cut_tree):
    """Max non-feature chord sag in box b on the -y side; returns (value, location, samples)."""
    tree, t = B['tree'], B['t']
    cn = B['vn'][t].sum(1); cn /= np.maximum(1e-12, np.linalg.norm(cn, axis=1))[:, None]
    v = np.r_[B['v'], B['v'][t].mean(1)]; vn = np.r_[B['vn'], cn]       # vertices and triangle centroids
    inn = B['grp'].get('inner', np.zeros(len(B['v']))); inn = np.r_[inn, inn[t].mean(1)]
    idx = np.flatnonzero(inbox(v, b) & (v[:, 1] <= 0) & (inn < 0.5))   # Solidify inner skin is never visible
    F = KDTree(max(1, int((B['grp']['g_feat'] > 0.99).sum()))); fp = B['v'][B['grp']['g_feat'] > 0.99]
    for i, p in enumerate(fp):
        F.insert(p, i)
    F.balance()
    R = KDTree(max(1, int((B['grp']['g_rim'] > 0.99).sum()))); rp = B['v'][B['grp']['g_rim'] > 0.99]
    for i, p in enumerate(rp):
        R.insert(p, i)
    R.balance()

    def excluded(q):
        if len(fp) and F.find(q)[2] < ex_named:
            return True
        if len(rp) and R.find(q)[2] < 0.5:
            return True
        return cut_tree is not None and cut_tree.find_nearest(Vector(q))[3] < CUT_EX
    def crosses(p, n, t):
        for f in np.arange(-1.0, 1.01, 0.0625):
            q = first_hit(tree, p + f*t + 3*n, -n, 6.0)[0]
            if q is not None and F.find(q)[2] < 0.3:      # crease vertices lie <= 0.5 apart at render level
                return True
        return False
    best, where, ns, nk = 0.0, None, 0, 0
    for i in idx:
        p, n = v[i], vn[i]
        h, hn, _ = first_hit(tree, p + 5*n, -n)
        if h is None or np.linalg.norm(h - p) > 0.02:
            continue                                        # not on the outer skin
        a = np.cross(n, (0, 0, 1.0)); a = a if np.linalg.norm(a) > 0.2 else np.cross(n, (1.0, 0, 0))
        a /= np.linalg.norm(a); c = np.cross(n, a)
        for ang in (0, 45, 90, 135):
            t = math.cos(math.radians(ang))*a + math.sin(math.radians(ang))*c
            if excluded(p):
                continue                                    # chord centre inside an exclusion
            E = []
            for s in (-1.0, 1.0):
                q, qn, _ = first_hit(tree, p + s*t + 3*n, -n, 6.0)
                if q is None or np.dot(qn, n) < 0.35 or np.linalg.norm(q - (p + s*t)) > 1.5:
                    break
                E.append(q)
            if len(E) < 2:
                continue
            if ex_named > 0 and crosses(p, n, t):
                nk += 1; continue                           # chord runs over a named crease: a feature, not a departure
            ns += 1; sag = abs(np.dot((E[0] + E[1])/2 - p, n))
            if sag > best:
                best, where = sag, p
    return best, where, ns, nk


def inner_visible(B, Bo, b):
    """Solidify inner-shell samples in box b poking out of the Solidify-off skin by > 0.02 and seen from outside."""
    t = B['t']; cn = B['vn'][t].sum(1); cn /= np.maximum(1e-12, np.linalg.norm(cn, axis=1))[:, None]
    v = np.r_[B['v'], B['v'][t].mean(1)]; inn = B['grp']['inner']; inn = np.r_[inn, inn[t].mean(1)]
    n = 0
    for p in v[inbox(v, b) & (v[:, 1] <= 0) & (inn >= 0.5)]:
        q, nq, _, _ = Bo['tree'].find_nearest(Vector(p)); nq = np.array(nq)
        if np.dot(p - np.array(q), nq) > 0.02:
            h = first_hit(B['tree'], p + 5*nq, -nq)[0]
            n += h is not None and np.linalg.norm(h - p) < 0.02
    return int(n)


def ridge_control(B, cut_tree):
    """Permanent control (lead ruling A, 1b): a crease-parallel ridge 0.30 high (sigma 0.35) at 0.8/1.0/1.2 mm above
    the row-8 crease, x 42..47, must still read >= 0.30 in the A3 box with the crease-crossing skip on."""
    fp = B['v'][B['grp']['g_feat'] > 0.99]
    cr = fp[(fp[:, 0] > 41) & (fp[:, 0] < 48) & (fp[:, 1] < -20) & (fp[:, 2] > 30) & (fp[:, 2] < 36)]
    if not len(cr):
        return 0.0
    K = KDTree(len(cr))
    for i, p in enumerate(cr):
        K.insert(p, i)
    K.balance(); b = BOX['A3_C_foot']; out = []
    for off in (0.8, 1.0, 1.2):
        v2 = B['v'].copy(); inn = B['grp']['inner']
        for i, p in enumerate(B['v']):
            if inn[i] >= 0.5 or p[1] > -15 or not (42 <= p[0] <= 47):
                continue
            _, j, d = K.find(p)
            if d < 2.5 and p[2] > cr[j][2]:
                v2[i] = p + B['vn'][i]*0.30*math.exp(-((d - off)**2)/(2*0.35**2))
        B2 = dict(B, v=v2, tree=BVHTree.FromPolygons(v2.tolist(), B['t'].tolist(), all_triangles=True))
        out.append(s2_box(B2, b, b[8], cut_tree)[0])
    return min(out)


def seat_rays(F, H, axis, sign, u_rng, v_rng, du=1.0, dv=0.25, start=-45.0, extra=()):
    """Ray sections along +sign*axis from coordinate `start`; grid over the two other axes. Air per ray =
    host first hit - innermost feature hit before it (0 if the feature reaches or enters the host)."""
    ax = [k for k in range(3) if k != axis]; d = np.zeros(3); d[axis] = sign; worst, wp, n, unhosted = 0.0, None, 0, 0
    us = np.unique(np.r_[np.arange(u_rng[0], u_rng[1] + 1e-6, du), list(extra)])
    for u in us:
        for w in np.arange(v_rng[0], v_rng[1] + 1e-6, dv):
            o = np.zeros(3); o[ax[0]] = u; o[ax[1]] = w; o[axis] = start
            hb = first_hit(H['tree'], o, d)[2]
            fh = all_hits(F['tree'], o, d)
            if hb is None or not fh:
                continue
            loc = [t for t in fh if t < hb + 1.0]
            if not loc:
                continue
            air = 0.0 if max(loc) >= hb - 1e-4 else hb - max(loc)
            if air > 3.0:
                unhosted += 1; continue
            n += 1
            if air > worst:
                worst, wp = air, o.copy(); wp[axis] = start + sign*hb
    return worst, wp, n, unhosted


def seat_near(F, H, key):
    """Sweeps: air per 1 mm bin of the path parameter = max(0, min signed distance of the bin's vertices to the host)."""
    v = F['v'][F['v'][:, 1] <= 0]; k = key(v); worst, wp = 0.0, None
    for b in np.unique(np.floor(k)):
        sel = v[np.floor(k) == b]; sd = []
        for p in sel:
            h, nn, _, d = H['tree'].find_nearest(Vector(p)); sd.append(d if (Vector(p) - h).dot(nn) >= 0 else -d)
        a = max(0.0, min(sd))
        if a > worst:
            worst, wp = a, sel[int(np.argmin(sd))]
    return worst, wp


def centreline(ob, m):
    """Section centroids of a sweep (m vertices per section) or patch rows (m vertices per row), base mesh, -y side."""
    M = np.array(ob.matrix_world); v = np.array([M[:3, :3] @ x.co + M[:3, 3] for x in ob.data.vertices])
    return v[:len(v)//m*m].reshape(-1, m, 3).mean(1)


def legs(C, corner_deg=45.0, win=1.5):
    """Split a path into straight legs at corners: a turn > corner_deg between segment directions at most win mm
    apart along the path (a fold rounded within 1.5 mm is still a corner); the cut goes at the sharpest vertex."""
    d = np.diff(C, axis=0); ln = np.linalg.norm(d, axis=1); d /= np.maximum(1e-12, ln)[:, None]
    s = np.r_[0.0, np.cumsum(ln)]; cut = [0]; k = 0
    while k < len(d) - 1:
        m = k + 1
        while m < len(d) and s[m] - s[k + 1] <= win and math.degrees(math.acos(np.clip(d[k] @ d[m], -1, 1))) <= corner_deg:
            m += 1
        if m < len(d) and s[m] - s[k + 1] <= win:
            tw = [math.acos(np.clip(d[j] @ d[j + 1], -1, 1)) for j in range(k, m)]
            c = k + 1 + int(np.argmax(tw))
            if c > cut[-1]:
                cut.append(c)
            k = m
        else:
            k += 1
    cut.append(len(C) - 1)
    return [C[a:b + 1] for a, b in zip(cut[:-1], cut[1:]) if b > a]


def leg_step(L, h=0.25):
    """Largest change of the perpendicular deviation between samples h apart along the leg's chord direction."""
    d = L[-1] - L[0]; ln = np.linalg.norm(d)
    if ln < 1e-6:
        return 0.0, L[0]
    d /= ln; s = (L - L[0]) @ d; perp = L - L[0] - s[:, None]*d
    order = np.argsort(s); s, perp, P = s[order], perp[order], L[order]
    if np.any(np.diff(s) <= 1e-9):
        return float('inf'), L[0]                       # the leg folds back on itself
    q = np.arange(s[0], s[-1] + 1e-9, h)
    pp = np.c_[[np.interp(q, s, perp[:, k]) for k in range(3)]].T
    st = np.linalg.norm(np.diff(pp, axis=0), axis=1)
    # a jump between adjacent stored sections (the paths are sampled every ~0.5 mm, so ds <= 0.6) counts in full
    raw = np.linalg.norm(np.diff(perp, axis=0), axis=1)*np.maximum(1.0, h/np.maximum(np.diff(s), 1e-9))
    j = int(np.argmax(st)) if len(st) else 0
    val = max(float(st.max()) if len(st) else 0.0, float((raw*(np.diff(s) <= 0.6)).max()) if len(raw) else 0.0)
    return val, P[min(j, len(P) - 1)]


def run(dg, line_fn, ctrl=''):
    body = OBJ['body']; tag_features(body)
    keep = {}
    for ob in OBJ:
        for m in ob.modifiers:
            if m.type == 'SUBSURF':
                keep[(ob.name, m.name)] = m.levels; m.levels = m.render_levels
    dg.update()
    E = {}

    def M(name):
        if name not in E:
            E[name] = evmesh(OBJ[name], dg) if name in OBJ else None
        return E[name]
    rows = []

    def gate(gid, pk, val, lim, msg, worse=None):
        rows.append(dict(id=gid, pk=pk, val=val, lim=lim, msg=msg))
    B = M('body')
    # ---- S1
    X = cross_mid(B)
    gate('S1_whole', '*', int(len(X)), (None, 234), f'{len(X)} strict body self-crossings at render level (<= 234, '
         'may only go down)')
    for k, b in BOX.items():
        n = int(inbox(X, b).sum()) if len(X) else 0
        gate('S1_' + k, b[0], n, (None, 128 if k == 'A3_x25_49' else 0), f'{n} in box x {b[1]}..{b[2]} |y| {b[3]}..'
             f'{b[4]} z {b[5]}..{b[6]}' + (' (ruling A3: inner-offset crossings deferred to E, max 128)' if k == 'A3_x25_49' else ''))
    sm = body.modifiers.get('Solidify'); n = nc = -1; Bo = None; b = BOX['A3_x25_49']
    if sm:
        sm.show_viewport = False; dg.update(); Bo = evmesh(body, dg)
        sm.show_viewport = True; dg.update()
        Xo = cross_mid(Bo); n = (int(inbox(Xo, b).sum()) if len(Xo) else 0) + len(folds(Bo, b))
        # control (lead ruling A, 1c): the skin vertex nearest (40, -24.5, 32) folded (+2, 0, 0) - 1.0 n must cross
        k = int(np.argmin(np.linalg.norm(Bo['v'] - (40.0, -24.5, 32.0), axis=1))); vc = Bo['v'].copy()
        vc[k] += np.array((2.0, 0, 0)) - Bo['vn'][k]
        e1, e2 = vc[Bo['t'][:, 1]] - vc[Bo['t'][:, 0]], vc[Bo['t'][:, 2]] - vc[Bo['t'][:, 0]]; fc = np.cross(e1, e2)
        Bc = dict(Bo, v=vc, fn=fc/np.maximum(1e-12, np.linalg.norm(fc, axis=1))[:, None],
                  tree=BVHTree.FromPolygons(vc.tolist(), Bo['t'].tolist(), all_triangles=True))
        Xc = cross_mid(Bc); nc = (int(inbox(Xc, b).sum()) if len(Xc) else 0) + len(folds(Bc, b))
    gate('S1_A3_x25_49_skin', 'A', n, (0, 0), f'{n} crossings + folds (> 120 deg) in box x 25..49 with the Solidify off (the deferral to E '
         'holds only when the inner offset causes them all)')
    gate('CTRL_S1_skin', '*', nc, (1, None), f'control: one skin vertex folded at (40, -24.5, 32) -> {nc} crossings (>= 1)')
    # ---- S2
    cuts = [evmesh(OBJ[c], dg) for c in CUTTERS if c in OBJ]
    cut_tree = None
    if cuts:
        V, T, n0 = [], [], 0
        for c in cuts:
            V.append(c['v']); T.append(c['t'] + n0); n0 += len(c['v'])
        cut_tree = BVHTree.FromPolygons(np.vstack(V).tolist(), np.vstack(T).tolist(), all_triangles=True)
    for k, b in BOX.items():
        if b[7] is None:
            continue
        val, p, ns, nk = s2_box(B, b, b[8], cut_tree)
        at = f' at ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})' if p is not None else ''
        gate('S2_' + k, b[0], round(val, 3) if ns else float('inf'), (None, b[7]),
             f'max chord sag {val:.3f}{at} over {ns} chords, {nk} skipped as crease-crossing (<= {b[7]}; crease excl '
             f'{b[8]}, rim 0.5, groove {CUT_EX})')
        if Bo is not None:
            nv = inner_visible(B, Bo, b)
            gate('S2_inner_visible_' + k, b[0], nv, (None, 0), f'{nv} inner-shell samples proud of the skin and visible')
    rc = ridge_control(B, cut_tree)
    gate('CTRL_S2_A3_ridge', '*', round(rc, 3), (0.30, None), f'control: 0.30 ridge 0.8/1.0/1.2 off the row-8 crease in '
         f'box A3 reads min {rc:.3f} (>= 0.30)')
    t_ = B['t']; c_ = B['v'][t_].mean(1); nzmin, nzp = 1.0, None
    for i in np.flatnonzero((c_[:, 0] >= 67.5) & (c_[:, 0] <= 70.5) & (c_[:, 1] <= -21) & (c_[:, 1] >= -26)
                            & (c_[:, 2] >= 28.0) & (c_[:, 2] <= 29.5) & (B['grp']['inner'][t_].mean(1) < 0.5)):
        h = first_hit(B['tree'], c_[i] + 5*B['fn'][i], -B['fn'][i])[0]
        if h is not None and np.linalg.norm(h - c_[i]) < 0.02 and B['fn'][i][2] < nzmin:
            nzmin, nzp = float(B['fn'][i][2]), c_[i]
    gate('A2_corner_nz', 'A2', round(nzmin, 3), (-0.05, None), f'tail plan corner under the lid: lowest outer normal z '
         f'{nzmin:.3f}' + (f' at ({nzp[0]:.2f}, {nzp[1]:.2f}, {nzp[2]:.2f})' if nzp is not None else '') + ' (>= -0.05, no undercut)')
    # ---- S3
    def s3(gid, pk, feat, host, how):
        F, H = M(feat), M(host)
        if F is None or H is None:
            gate(gid, pk, float('inf'), (None, 0.10), f'{feat} or {host} missing'); return
        if how[0] == 'ray':
            w, wp, n, un = seat_rays(F, H, *how[1:])
            info = f'{n} rays, {un} unhosted'
        else:
            w, wp = seat_near(F, H, how[1]); n = 1; info = 'path bins 1 mm'
        at = f' at ({wp[0]:.1f}, {wp[1]:.2f}, {wp[2]:.2f})' if wp is not None else ''
        gate(gid, pk, round(w, 3) if n else float('inf'), (None, 0.10), f'{feat} on {host}: max air {w:.3f}{at} ({info})')
    rs = M('bumper_rear_skin'); fs = M('bumper_front_skin')
    s3('S3_rear_skin', 'D', 'bumper_rear_skin', 'body', ('ray', 1, 1, (50, 74), (rs['v'][:, 2].min() if rs else 0,
       rs['v'][:, 2].max() if rs else 0)))
    s3('S3_front_skin', 'D', 'bumper_front_skin', 'body', ('ray', 1, 1, (fs['v'][:, 0].min() if fs else 0, -50),
       (fs['v'][:, 2].min() if fs else 0, fs['v'][:, 2].max() if fs else 0)))
    ss = M('strip_side')
    s3('S3_side_strip', 'D', 'strip_side', 'body', ('ray', 1, 1, (ss['v'][:, 0].min() if ss else 0, ss['v'][:, 0].max() if ss else 0),
       (ss['v'][:, 2].min() if ss else 0, ss['v'][:, 2].max() if ss else 0), 1.0, 0.1, -45.0, (-32.1, 3.2)))
    for lamp in ('headlamp', 'indicator'):
        L = M(lamp)
        if L is not None:
            lv = L['v'][L['v'][:, 1] < 0]
            s3('S3_' + lamp, 'C', lamp, 'body', ('ray', 0, 1, (lv[:, 1].min(), lv[:, 1].max()), (lv[:, 2].min(), lv[:, 2].max()),
                                                 0.25, 0.25, -95.0))
        else:
            gate('S3_' + lamp, 'C', float('inf'), (None, 0.10), f'{lamp} missing')
    s3('S3_boot_shut_top', 'A1', 'shut_boot', 'body', ('near', lambda v: v[:, 0] + np.maximum(0.0, 30.6 - v[:, 2])))  # path parameter round the L
    if 'shut_boot_end' in OBJ:
        s3('S3_boot_shut_leg', 'A1', 'shut_boot_end', 'body', ('near', lambda v: v[:, 2]))
    s3('S3_arch_lip_R', 'A4', 'arch_lip_R', 'body', ('near', lambda v: np.degrees(np.arctan2(v[:, 2] - 9.264, v[:, 0] - 38.322))/2.0))
    # ---- S4: boot shut, one side
    parts = [(n, 4 if n == 'shut_boot' else 2) for n in ('shut_boot', 'shut_boot_end') if n in OBJ]
    if parts:
        Cs = [centreline(OBJ[n], m) for n, m in parts]
        Cs = [c[c[:, 1] <= 0] if (c[:, 1] <= 0).any() else c for c in Cs]
        if len(Cs) == 2 and Cs[1][0, 2] < Cs[1][-1, 2]:
            Cs[1] = Cs[1][::-1]                             # the vertical leg runs down from the lid corner
        step, sp, joints, nleg, extra = 0.0, None, [], 0, []
        for C in Cs:
            Ls = legs(C); nleg += len(Ls); extra += [tuple(round(float(c), 2) for c in L[0]) for L in Ls[1:]]
            for L in Ls:
                s_, p_ = leg_step(L)
                if s_ > step:
                    step, sp = s_, p_
            if len(Ls) > 1 and abs(Ls[-1][-1, 2] - Ls[-1][0, 2]) > 1.0:   # A1: the vertical leg drops at the corner's y
                c0 = len(C) - len(Ls[-1]); yr = C[max(c0 - 1, 0), 1]       # the station before the drop
                k = int(np.argmax(abs(Ls[-1][:, 1] - yr))); s_ = float(abs(Ls[-1][k, 1] - yr))
                if s_ > step:
                    step, sp = s_, Ls[-1][k]
        for a, b in zip(Cs[:-1], Cs[1:]):
            joints.append(float(np.linalg.norm(a[-1] - b[0])))
        if nleg > 2:    # the designed L has 2 legs per side (top, vertical); any further corner is a fault
            step, sp = 99.0, np.array(extra[-1])
        gate('S4_boot_shut_step', 'A1', round(step, 3), (None, 0.30),
             f'{nleg} legs' + (f' (> 2: corners at {extra})' if nleg > 2 else '') +
             f'; max deviation step {step:.3f} per 0.25 mm at ({sp[0]:.2f}, {sp[1]:.2f}, {sp[2]:.2f}); top z '
             f'{Cs[0][0, 2]:.2f} -> {Cs[0][-1, 2]:.2f} over x {Cs[0][0, 0]:.1f}..{Cs[0][-1, 0]:.1f}')
        gap = 0.0
        if len(parts) == 2:
            A_, B_ = M(parts[0][0]), M(parts[1][0])
            gap = min(A_['tree'].find_nearest(Vector(p))[3] for p in B_['v'])
        jm = max(joints) if joints else 0.0
        gate('S4_boot_shut_joint', 'A1', round(max(gap, jm if len(parts) == 2 else 0.0), 3), (None, 0.02),
             f'{len(parts)} object(s); centreline end-to-start {", ".join(f"{j:.3f}" for j in joints) or "-"}; '
             f'surface gap {gap:.3f} (shared endpoint <= 0.02)')
    else:
        gate('S4_boot_shut_step', 'A1', float('inf'), (None, 0.30), 'boot shut missing')
    # ---- S5
    for gid, pk, a, b in (('S5_front_strip', 'D', 'strip_front', 'bumper_front_skin'),
                          ('S5_divider_applique', 'D', 'divider', 'quarter_panel'),
                          ('S5_headlamp_body', 'C', 'headlamp', 'body'), ('S5_indicator_body', 'C', 'indicator', 'body'),
                          ('S5_arch_lip_inlay', 'A4', 'arch_lip_R', 'shut_arch')):
        if M(a) is None or M(b) is None:
            gate(gid, pk, float('inf'), (None, 0), f'{a} or {b} missing'); continue
        Xc = cross_mid(M(a), M(b))
        at = f' first at ({Xc[0][0]:.1f}, {Xc[0][1]:.1f}, {Xc[0][2]:.1f})' if len(Xc) else ''
        gate(gid, pk, int(len(Xc)), (None, 0), f'{len(Xc)} strict {a}/{b} crossings{at}')
    # headlamp ring self-crossings (C21): every frame of the lamp and indicator surround
    fr = [n for n in OBJ.keys() if n.startswith(('lamp_frame', 'ind_frame')) and not OBJ[n].hide_render]
    n = sum(len(cross_mid(M(k))) for k in fr)
    gate('C21_lamp_ring_self', 'C', n, (None, 0), f'{n} strict self-crossings in {len(fr)} lamp/indicator frames')
    # ---- S6
    for gid, pk, a in (('S6_rear_skin', 'D', 'bumper_rear_skin'), ('S6_front_skin', 'D', 'bumper_front_skin')):
        F = M(a)
        if F is None:
            gate(gid, pk, float('inf'), (None, 0), f'{a} missing'); continue
        P = F['v'][F['t']].mean(1); cop = 0
        for p, fn in zip(P, F['fn']):
            h, nn, _, d = B['tree'].find_nearest(Vector(p))
            if d < 0.01 and abs(np.dot(fn, nn)) > 0.999:
                cop += 1
        gate(gid, pk, cop, (None, 0), f'{cop} near-coplanar {a}/body triangles (< 0.01 mm, |dot| > 0.999)')
    # ---- packet A item gates (ruling A2, A3, A4)
    def topz_b(x, y, z0=60.0):
        h = first_hit(B['tree'], (x, y, z0), (0, 0, -1))[0]; return None if h is None else float(h[2])
    rise, rp = 0.0, None
    for x in (66.0, 67.0, 68.0, 68.6, 69.0):
        zmin = None
        for y in np.arange(0.0, 26.0 + 1e-6, 0.1):     # transverse section until it falls down the quarter
            z = topz_b(x, -y)
            if z is None or z < 28.0:
                break
            zmin = z if zmin is None else min(zmin, z)
            if z - zmin > rise:
                rise, rp = z - zmin, (x, round(float(y), 2))
    gate('A2_lid_rise', 'A2', round(rise, 3), (None, 0.05), f'lid top section z(y) reversal (rise above the running '
         f'minimum, |y| 0 outward) at x 66..69: '
         f'max {rise:.3f}' + (f' at x {rp[0]}, |y| {rp[1]:.2f}' if rp else '') + ' (<= 0.05)')
    b = BOX['A3_C_foot']; t = B['t']; v = B['v']; c = v[t].mean(1)
    sel = np.flatnonzero(inbox(c, b) & (c[:, 1] <= 0) & (B['grp']['inner'][t].mean(1) < 0.5))
    outer = [i for i in sel if (lambda h: h is not None and np.linalg.norm(h - c[i]) < 0.02)(
        first_hit(B['tree'], c[i] + 5*B['fn'][i], -B['fn'][i])[0])]
    ed = {}
    for i in outer:
        for k in range(3):
            ed.setdefault(tuple(sorted((t[i][k], t[i][(k + 1) % 3]))), []).append(i)
    ex = B['v'][(B['grp']['g_feat'] > 0.99) | (B['grp']['g_rim'] > 0.99)]
    K = KDTree(max(1, len(ex)))
    for i, q in enumerate(ex):
        K.insert(q, i)
    K.balance()
    turn, tp = 0.0, None
    for e, fs in ed.items():
        if len(fs) != 2:
            continue
        m = (v[e[0]] + v[e[1]])/2
        if len(ex) and K.find(m)[2] < 0.5:
            continue
        a = math.degrees(math.acos(float(np.clip(np.dot(B['fn'][fs[0]], B['fn'][fs[1]]), -1, 1))))
        if a > turn:
            turn, tp = a, m
    gate('A3_normal_turn', 'A3', round(turn, 2), (None, 20.0), f'max normal turn between adjacent outer render faces in '
         f'box A3 (rim/creases +-0.5 excluded) {turn:.2f} deg' + (f' at ({tp[0]:.2f}, {tp[1]:.2f}, {tp[2]:.2f})' if tp is not None else '') + ' (<= 20)')
    xc, zc = 38.73, 11.0        # rear arch lip circle (shell P['arch_r'])
    rr = None
    if 'arch_lip_R' in OBJ:
        L_ = M('arch_lip_R')['v']; L_ = L_[L_[:, 1] < 0]
        rr = float(np.min(np.hypot(L_[:, 0] - xc, L_[:, 2] - zc)))     # opening radius at the lip's inner edge
    worst, wp = 0.0, None
    for nm in ('liner_R', 'liner_wall_R'):
        Lv = M(nm)
        if Lv is None or rr is None:
            continue
        for q in Lv['v'][Lv['v'][:, 1] < 0]:
            d = (math.hypot(q[0] - xc, q[2] - zc) if q[2] >= zc else abs(q[0] - xc)) - rr   # round top, straight legs
            if d <= 0.05:
                continue                                    # inside the opening: seen through the arch, by design
            h = first_hit(B['tree'], (q[0], -45.0, q[2]), (0, 1, 0))[0]
            if h is None or h[1] > q[1] - 1e-3:            # nothing of the body in front of it: visible from the side
                if d > worst:
                    worst, wp = d, q
    gate('A4_liner_ends', 'A4', round(worst, 3), (None, 0.05), f'rear liner vertices visible outside the arch opening '
         f'(r {rr if rr is None else round(rr, 2)}): max {worst:.3f}' + (f' at ({wp[0]:.1f}, {wp[1]:.1f}, {wp[2]:.1f})' if wp is not None else '') + ' (<= 0.05)')
    # ---- standing protected P03 / P10 and the C21 two-sided BFE scan
    bt = B['tree']

    def topz(x, y, z0=60.0):
        h = first_hit(bt, (x, y, z0), (0, 0, -1))[0]; return None if h is None else float(h[2])

    def bfe(y):
        xs = np.arange(-74.5, -63.0, 0.02); zt = [topz(x, y, 40.0) for x in xs]
        ok = [(x, z) for x, z in zip(xs, zt) if z is not None and z > 18.0]
        x, z = np.array(ok).T[:, ::-1]; g = np.gradient(z, x); k = int(np.argmax(g >= 1.0)) if (g >= 1.0).any() else 0
        return float(x[k]), float(z[k])
    w = [(s*y, *bfe(s*y)) for y in (0.0, 4.7, 9.4) for s in (-1, 1)]
    dv = max(max(abs(x + 71.70), abs(z - 20.30)) for _, x, z in w)
    gate('P03_bfe_centre', '*', round(dv, 3), (None, 0.03),
         'bonnet edge (y, x, z) ' + ' '.join(f'({y:+.1f},{x:.2f},{z:.2f})' for y, x, z in w[::2]) + ' vs (-71.70, 20.30) +-0.03')
    apex = float(B['v'][:, 2].max())
    gate('P10_roof_apex', '*', round(abs(apex - 45.142), 3), (None, 0.05), f'roof apex {apex:.3f} vs 45.142 +-0.05')
    ys = np.arange(0.0, 23.86 + 1e-6, 0.5); prof = {s: [bfe(s*y) for y in ys] for s in (-1, 1)}
    asym = max(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(prof[-1], prof[1]))
    rev = 0.0; rp = None
    for s in (-1, 1):
        Z = np.array([z for _, z in prof[s]]); Xb = np.array([x for x, _ in prof[s]])
        for k in range(1, len(Z) - 1):     # notch: a local dip or set-back between both neighbours
            dz = min(Z[k - 1], Z[k + 1]) - Z[k]; dx = Xb[k] - max(Xb[k - 1], Xb[k + 1])
            r = max(dz, dx/3.0)
            if r > rev:
                rev, rp = r, (s*ys[k], Xb[k], Z[k])
    gate('C21_bfe_scan', 'C', round(max(rev, asym), 3), (None, 0.10),
         f'two-sided 0.5 mm scan |y| 0..23.86: worst notch {rev:.3f}' + (f' at y {rp[0]:+.1f} (x {rp[1]:.2f}, z {rp[2]:.2f})' if rp else '')
         + f'; left/right {asym:.3f} (<= 0.10)')
    for (on, mn), lv in keep.items():
        OBJ[on].modifiers[mn].levels = lv
    body.vertex_groups.remove(body.vertex_groups['g_feat']); body.vertex_groups.remove(body.vertex_groups['g_rim'])
    dg.update()
    # ---- status
    base = json.load(open(BASEF)) if os.path.exists(BASEF) else {}
    if os.environ.get('GATES_WRITE_BASE'):
        json.dump({r['id']: r['val'] for r in rows}, open(BASEF, 'w'), indent=1); print('wrote', BASEF)
        base = {r['id']: r['val'] for r in rows}
    scope = SCOPE.split(',')
    ok_all = True
    for r in rows:
        lo, hi = r['lim']; v = r['val']
        ok = (lo is None or v >= lo) and (hi is None or v <= hi)
        hard = 'all' in scope or r['pk'] == '*' or r['pk'] in scope
        if ok:
            st = 'PASS'
        elif hard:
            st = 'FAIL'
        else:
            b = base.get(r['id'])
            st = 'OPEN' if b is not None and v <= b + (0 if isinstance(v, int) else 0.02) else 'FAIL'
            r['msg'] += f' [inherited OPEN, base {b}]' if st == 'OPEN' else f' [OPEN row WORSE than base {b}]'
        line_fn(st, f"{r['id']} ({r['pk']})", r['msg'])
        ok_all &= st != 'FAIL'
    return rows, ok_all
