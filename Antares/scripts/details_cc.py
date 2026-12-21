"""R41 C-C "tail corner" (Phase A): lid corner roll, spoiler lip, shut_boot_end, rear strip sweep, plate pocket, lens bezel.

Headless Blender, same style as details_cb.py:
  Blender -b IN.blend -P details_cc.py -- build ITEMS OUT.blend     items: cc1,cc2,cc3,cc4,cc5,cc6 (CC_* env knobs)
  Blender -b IN.blend -P details_cc.py -- probe OUT.json [ctrl]      K1 kink/chord, strip turn, spoiler, shut end,
                                                                     GC4/GB7 counts, crown, GC6 receipt
  Blender -b IN.blend -P details_cc.py -- raymap OUTDIR views         ray maps (CC_HIDE=obj,... hidden; never saved)
Controls (probe ctrl): outside (one body cage vertex outside K1 moved 0.05), mat (a protected material swapped).
"""
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import details_p1 as P1  # noqa: E402

K1 = (62.0, 73.5, 17.0, 27.6, 27.4, 31.7)          # x0, x1, |y| lo, |y| hi, z0, z1 (CC1 write box, body cage)
if os.environ.get('CC_K1'): K1 = tuple(json.loads(os.environ['CC_K1']))   # measurement-only override (reference boxes)
TAIL = (60.0, 99.0, 0.0, 99.0, -99.0, 31.7)        # C-C region: x >= 60, z <= 31.7
CC_WRITE = ('spoiler', 'shut_boot_end', 'strip_rear_chrome', 'plate_pocket', 'cut_plate', 'plate_rim')   # C09: lamp lens and bezel protected again (CC6 dropped)
GB7_BOXES = {'M1': (-17.0, -11.0, 20.0, 40.5, 99.0), 'M2': (-12.0, 30.0, 20.0, 41.0, 45.2), 'M3': (24.0, 49.0, 99.0, 31.0, 99.0)}


class _KD:
    """mathutils KDTree with the two cKDTree calls used here (Blender's python has no scipy)."""
    def __init__(self, P):
        from mathutils.kdtree import KDTree
        self.P = np.asarray(P, float); self.t = KDTree(len(self.P))
        for i, p in enumerate(self.P): self.t.insert(p.tolist(), i)
        self.t.balance()
    def dist(self, Q): return np.array([self.t.find(q.tolist())[2] for q in np.asarray(Q, float)])
    def ball(self, q, r): return [i for _, i, _ in self.t.find_range(q.tolist(), r)]


def in_k1(P, pad=0.0):
    x0, x1, y0, y1, z0, z1 = K1; ay = np.abs(P[:, 1])
    return (P[:, 0] >= x0 - pad) & (P[:, 0] <= x1 + pad) & (ay >= y0 - pad) & (ay <= y1 + pad) & (P[:, 2] >= z0 - pad) & (P[:, 2] <= z1 + pad)


def body_eval(level='render', booleans=False, disable=None):
    bpy = P1._bl()[0]; body = bpy.data.objects['body']; saved = P1._set_levels(level)
    V, T, _ = P1.eval_mesh(body, disable=disable if disable is not None else (('SOLIDIFY',) if booleans else ('BOOLEAN', 'SOLIDIFY')))   # outer skin
    for m, v in saved: m.levels = v
    return V, T


def vert_normals(V, T):
    A = V[T]; fn = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, T[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def k1_kink(V, T, r=1.0, shut=None, shut_d=0.6):
    """3-D kink: the largest angle between a vertex normal and any vertex normal within r mm, over evaluated body
    vertices in K1 (left side), the lid shut groove excluded (booleans off, plus vertices within shut_d of shut_boot)."""
    N = vert_normals(V, T); k = np.where(in_k1(V) & (V[:, 1] < 0))[0]
    if shut is not None and len(shut): k = k[_KD(shut).dist(V[k]) > shut_d]
    near = np.where(in_k1(V, pad=r + 0.1))[0]; tr = _KD(V[near]); worst, at = 0.0, None; per = []
    for i in k:
        nb = near[tr.ball(V[i], r)]; a = np.degrees(np.arccos(np.clip(N[nb] @ N[i], -1, 1))).max()
        per.append(a)
        if a > worst: worst, at = float(a), np.round(V[i], 2).tolist()
    per = np.array(per)
    return dict(max=round(worst, 2), at=at, n=int(len(k)), n_over12=int((per > 12).sum()), p99=round(float(np.quantile(per, 0.99)), 2) if len(per) else None)


CREASE_EDGES = {'quarter_top': (993, 999, 1022, 1028, 1051, 1057), 'lid_edge': (1058, 1060, 1062)}
CREASE_LIM = {'quarter_top': 44.7, 'lid_edge': 47.9, 'off': 25.27}


def kink_per_crease(V, T, body, r=1.0, tube=1.0, shut=None, shut_d=0.6):
    """Addendum 2a: K1 kink split per traced crease. Each crease = its cage edges (BASE edge ids, evaluated left side),
    sampled every 0.2 mm and snapped to the evaluated skin. A K1 vertex belongs to the nearest crease within tube mm;
    'off' = beyond tube + r from every crease (its r-ball cannot reach a crease tube). Between = transition, reported."""
    N = vert_normals(V, T); k = np.where(in_k1(V) & (V[:, 1] < 0))[0]
    if shut is not None and len(shut): k = k[_KD(shut).dist(V[k]) > shut_d]
    me = body.data; C = np.array([v.co for v in me.vertices]); skin = _KD(V); dist = {}
    for name, eids in CREASE_EDGES.items():
        S = []
        for e in eids:
            a, b = C[list(me.edges[e].vertices)]; n = max(2, int(np.linalg.norm(b - a) / 0.2))
            S += [a + (b - a) * t for t in np.linspace(0, 1, n)]
        S = np.array(S); S = S[S[:, 1] < 0]; S = V[[skin.t.find(q.tolist())[1] for q in S]]
        dist[name] = _KD(S).dist(V[k])
    near = np.where(in_k1(V, pad=r + 0.1))[0]; tr = _KD(V[near]); per = np.array([np.degrees(np.arccos(np.clip(N[near[tr.ball(V[i], r)]] @ N[i], -1, 1))).max() for i in k])
    D = np.c_[[dist[n] for n in CREASE_EDGES]].T; names = list(CREASE_EDGES); lab = np.where(D.min(1) <= tube, D.argmin(1), np.where(D.min(1) > tube + r, -1, -2))
    out = {}
    for j, n in [(i, n) for i, n in enumerate(names)] + [(-1, 'off'), (-2, 'transition')]:
        m = lab == j
        if not m.any(): out[n] = dict(n=0); continue
        w = int(np.argmax(np.where(m, per, -1)))
        out[n] = dict(n=int(m.sum()), max=round(float(per[w]), 2), at=np.round(V[k[w]], 2).tolist(), n_over12=int((per[m] > 12).sum()))
    out['PASS'] = bool(all(out[n].get('max', 0) <= CREASE_LIM[n] for n in CREASE_LIM))
    return out


def _section(V, T, ax, c):
    A = V[T]; d = A[:, :, ax] - c; s = np.sign(d); cut = (s.min(1) < 0) & (s.max(1) > 0); A, d = A[cut], d[cut]; pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        m = d[:, a] * d[:, b] < 0; t = d[m, a] / (d[m, a] - d[m, b]); pts.append(A[m, a] + (A[m, b] - A[m, a]) * t[:, None])
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def _outer_chain(P2, centre, step_deg=0.5):
    """Outermost point per polar angle about centre (the visible outer skin of a section)."""
    a = np.degrees(np.arctan2(P2[:, 1] - centre[1], P2[:, 0] - centre[0])); r = np.linalg.norm(P2 - centre, axis=1)
    bins = np.round(a / step_deg).astype(int); out = {}
    for b, rr, p in zip(bins, r, P2):
        if b not in out or rr > out[b][0]: out[b] = (rr, p)
    return np.array([out[b][1] for b in sorted(out)])


def chord_dev(Q, L=2.0, gap=0.5):
    """Max departure of a polyline Q (n x 2) from its own L-mm chords, every 0.1 mm of arc. The chain is split where
    consecutive points are > gap apart (an excluded shut groove is not skin; no chord across it)."""
    if len(Q) >= 2:
        cut = np.where(np.linalg.norm(np.diff(Q, axis=0), axis=1) > gap)[0]
        if len(cut):
            parts = [chord_dev(q, L, gap=1e9) for q in np.split(Q, cut + 1)]; parts = [p for p in parts if p[0] is not None]
            return max(parts, key=lambda p: p[0]) if parts else (None, None)
    if len(Q) < 4: return None, None
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; worst, at = 0.0, None
    for s0 in np.arange(L / 2, s[-1] - L / 2, 0.1):
        m = (s >= s0 - L / 2) & (s <= s0 + L / 2)
        a = np.array([np.interp(s0 - L / 2, s, Q[:, q]) for q in range(2)]); b = np.array([np.interp(s0 + L / 2, s, Q[:, q]) for q in range(2)])
        u = (b - a) / max(np.linalg.norm(b - a), 1e-9); dd = np.abs(u[0] * (Q[m, 1] - a[1]) - u[1] * (Q[m, 0] - a[0]))
        if len(dd) and dd.max() > worst: worst, at = float(dd.max()), float(s0)
    return worst, at


def k1_chord(V, T, shut=None, shut_d=0.6):
    """2 mm chord over the K1 roll: x-z sections at y = -17.5 .. -27 (deck to tail face) and x-y sections at z = 27.6 ..
    31.5 (side to tail face), outer skin only, points inside K1 only, shut groove vicinity dropped."""
    kd = _KD(shut) if shut is not None and len(shut) else None; res = []
    for y in np.arange(-17.5, -27.01, -0.5):
        P = _section(V, T, 1, y); P = P[in_k1(P)]
        if kd is not None and len(P): P = P[kd.dist(P) > shut_d]
        if len(P) < 6: continue
        Q = _outer_chain(P[:, [0, 2]], np.array([60.0, 20.0])); w, s0 = chord_dev(Q)
        if w is not None: res.append(('y', round(float(y), 2), round(w, 4), s0))
    for z in np.arange(27.6, 31.51, 0.3):
        P = _section(V, T, 2, z); P = P[in_k1(P) & (P[:, 1] < 0)]
        if kd is not None and len(P): P = P[kd.dist(P) > shut_d]
        if len(P) < 6: continue
        Q = _outer_chain(P[:, [0, 1]], np.array([60.0, -10.0])); w, s0 = chord_dev(Q)
        if w is not None: res.append(('z', round(float(z), 2), round(w, 4), s0))
    worst = max(res, key=lambda r: r[2]) if res else None
    return dict(max=worst[2] if worst else None, at=worst, rows=res)


TAIL_TOP = (578, 577, 576, 575)     # cage tail-top edge, lid centre side -> quarter corner (Addendum 2 (a))


def cc1_cage(body, twist_max=30.0):
    """Addendum 2 (a): tail-top edge 578 -> 575 monotone in z (largest reversal), and the twist of every cage quad in K1
    (largest angle between the two triangle normals over both diagonal splits; > twist_max = twisted)."""
    C = np.array([v.co for v in body.data.vertices]); z = C[list(TAIL_TOP), 2]; d = np.diff(z)
    rev = float(max(0.0, -d.min())) if (d.sum() >= 0) else float(max(0.0, d.max()))
    ok = in_k1(C); tw = []
    for f in body.data.polygons:
        vs = list(f.vertices)
        if len(vs) != 4 or not ok[vs].any(): continue
        P = C[vs]; a = 0.0
        for i in (0, 1):
            p0, p1, p2, p3 = P[i], P[i + 1], P[(i + 2) % 4], P[(i + 3) % 4]
            n1 = np.cross(p1 - p0, p2 - p0); n2 = np.cross(p2 - p0, p3 - p0)
            a = max(a, float(np.degrees(np.arccos(np.clip(n1 @ n2 / max(np.linalg.norm(n1) * np.linalg.norm(n2), 1e-12), -1, 1)))))
        tw.append((round(a, 1), f.index, vs))
    tw.sort(reverse=True)
    return dict(tail_top_z=np.round(z, 3).tolist(), reversal=round(rev, 3), twist_max=tw[0][0] if tw else None, twist_top=tw[:3],
                n_twisted=sum(t[0] > twist_max for t in tw), PASS=bool(rev <= 0.05 and (not tw or tw[0][0] <= twist_max)))


def chord_y(V, T, ys, box, shut=None, shut_d=0.6):
    """Deck-to-tail-face 2 mm chord on x-z sections at the given y (outer skin, points in the x/z box only)."""
    x0, x1, z0, z1 = box; kd = _KD(shut) if shut is not None and len(shut) else None; out = []
    for y in ys:
        P = _section(V, T, 1, y); P = P[(P[:, 0] >= x0) & (P[:, 0] <= x1) & (P[:, 2] >= z0) & (P[:, 2] <= z1)]
        if kd is not None and len(P): P = P[kd.dist(P) > shut_d]
        if len(P) < 6: continue
        w, _ = chord_dev(_outer_chain(P[:, [0, 2]], np.array([60.0, 20.0])))
        if w is not None: out.append((round(float(y), 2), round(w, 4)))
    return out


def strip_turn(name='strip_rear_chrome', lo=0.0, hi=60.0):
    """CC4: largest dihedral between adjacent evaluated faces below hi degrees (section corners excluded), left side."""
    bpy = P1._bl()[0]; o = bpy.data.objects.get(name)
    if o is None: return None
    saved = P1._set_levels('render'); V, T, _ = P1.eval_world(o)
    for m, v in saved: m.levels = v
    A = V[T]; fn = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); ar = np.linalg.norm(fn, axis=1); ok = ar > 1e-12
    fn = fn / np.maximum(ar, 1e-12)[:, None]; E = {}
    for f, t in enumerate(T):
        if not ok[f]: continue
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E.setdefault((min(a, b), max(a, b)), []).append(f)
    best, at, n_over = 0.0, None, 0
    for (a, b), fs in E.items():
        if len(fs) != 2: continue
        ang = float(np.degrees(np.arccos(np.clip(fn[fs[0]] @ fn[fs[1]], -1, 1))))
        if ang >= hi: continue
        mid = 0.5 * (V[a] + V[b])
        if mid[1] > 0: continue
        if ang > 12: n_over += 1
        if ang > best: best, at = ang, np.round(mid, 2).tolist()
    return dict(max=round(best, 2), at=at, n_over12=n_over)


def spoiler_lip(thr=0.01):
    """CC2: per station (y rows of the evaluated spoiler, left side) the exposed z-span: spoiler vertices seen from above
    (+z ray) or from behind (+x ray) without hitting the body. BASE reads 1.73 (the ruling's 1.7). Presence: object
    exists. PASS: every row 0.9 +/- 0.1."""
    bpy = P1._bl()[0]; o = bpy.data.objects.get('spoiler')
    if o is None: return dict(present=False, PASS=False)
    from mathutils import Vector
    bvh, _ = _body_bvh(); V0, T0, _ = P1.eval_world(o); A = V0[T0]; g = 6
    bc = np.array([(i / g, j / g, 1 - (i + j) / g) for i in range(g + 1) for j in range(g + 1 - i)])
    V = np.einsum('kc,tcd->tkd', bc, A).reshape(-1, 3); V = V[V[:, 1] <= 0.0]
    V = V[np.isin(np.round(V[:, 1], 2), np.round(np.unique(np.round(V0[:, 1], 2)), 2))]; ex = np.zeros(len(V), bool)   # station planes
    for i, p in enumerate(V):
        q = Vector(p.tolist())
        ex[i] = any(bvh.ray_cast(q + d * thr, d, 60.0)[0] is None for d in (Vector((0, 0, 1)), Vector((1, 0, 0))))
    rows = []
    for y in np.unique(np.round(V[:, 1], 2)):
        m = np.abs(V[:, 1] - y) < 0.006; e = m & ex
        rows.append((float(y), round(float(V[e, 2].max() - V[e, 2].min()), 3) if e.any() else 0.0))
    h = np.array([r[1] for r in rows]); steps, rear = [], []
    for y in np.unique(np.round(V0[V0[:, 1] <= 0, 1], 2)):       # front step (top at the front edge minus deck) and rear edge vs deck end
        S = V0[np.abs(V0[:, 1] - y) < 0.006]; xf, xr = S[:, 0].min(), S[:, 0].max()
        f = S[S[:, 0] < xf + 0.02]; dz = _deck_z(bvh, xf + 0.02, y); steps.append(float(f[:, 2].max() - dz) if dz else None)
        r = S[S[:, 0] > xr - 0.02]; dr = _deck_z(bvh, xr - 0.03, y); rear.append(float(r[:, 2].min() - dr) if dr else None)
    st = max(abs(v) for v in steps if v is not None); rr = max(abs(v) for v in rear if v is not None)
    # end taper (conductor 06:2x): height above the deck over the last 1 mm of the span <= 0.2; profile per 0.25 mm
    L0 = V0[V0[:, 1] <= 0]; yend = float(np.abs(L0[:, 1]).max()); hab = {}
    for p in V:
        k = round((yend - abs(p[1])) / 0.25) * 0.25
        if k <= 8.0:
            dz = _deck_z(bvh, p[0], p[1]); hab[k] = max(hab.get(k, -9), float(p[2] - dz) if dz is not None else -9)
    Le = [p for p in L0 if yend - abs(p[1]) <= 1.0]; he = max(float(p[2] - (_deck_z(bvh, p[0], p[1]) or 99)) for p in Le)
    # C05: descent length measured directly: from the end to the first station (inboard) at >= 95% of the plateau height
    prof = sorted(hab.items()); hp = float(np.median([h_ for k_, h_ in prof if k_ >= 4.5])); desc = None
    for k_, h_ in sorted(prof, reverse=True):
        if h_ < 0.95 * hp: desc = k_ + 0.25; break
    descent = dict(plateau=round(hp, 3), length=desc, PASS=bool(desc is not None and desc >= 3.0))
    TL = float(os.environ.get('CC2_TAPER', '3.5')); body_rows = h[np.array([abs(r[0]) < yend - TL - 0.01 for r in rows])]
    return dict(present=True, span_max=float(h.max()), span_min=float(h.min()), rows=rows, box=obj_box('spoiler'),
                front_step_max=round(st, 3), rear_edge_off_max=round(rr, 3), yend=round(yend, 3),
                rows_in=[float(body_rows.min()), float(body_rows.max())], end_h_last1mm=round(he, 3), end_profile=sorted(hab.items()),
                end_vface=end_vface(o), descent=descent, end_PASS=bool(he <= 0.2 and end_vface(o) <= 0.2 and descent['PASS']),
                PASS=bool((body_rows.max() <= 1.0) and (body_rows.min() >= 0.8) and st <= 0.15 and he <= 0.2 and end_vface(o) <= 0.2 and descent['PASS']))


def end_vface(o):
    """Addendum 2b: tallest outboard-facing (|n.y| >= 0.7) face of the evaluated spoiler, left side: z extent, merged over
    edge-connected outboard faces (a square end cap reads its full lip height)."""
    V, T, _ = P1.eval_world(o); A = V[T]; n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    m = (np.abs(n[:, 1]) >= 0.7) & (A[:, :, 1].mean(1) < 0) & (np.sign(n[:, 1]) == np.sign(A[:, :, 1].mean(1)))
    if not m.any(): return 0.0
    P = A[m].reshape(-1, 3); yo = np.abs(P[:, 1]).max(); P = P[np.abs(P[:, 1]) > yo - 0.5]
    # local height: z extent per 0.1 mm x bin (the cap rides the sloping deck; its height is top - bottom at one x)
    b = np.round(P[:, 0] / 0.1).astype(int); return round(float(max(np.ptp(P[b == k, 2]) for k in np.unique(b))), 3)


def obj_box(name):
    bpy = P1._bl()[0]; o = bpy.data.objects.get(name)
    if o is None: return None
    V, _, _ = P1.eval_world(o); return dict(min=np.round(V.min(0), 3).tolist(), max=np.round(V.max(0), 3).tolist(), nv=len(V))


def crown(V, T):
    A = V[T]; d = A[:, :, 1] + 0.01; s = np.sign(d); cut = (s.min(1) < 0) & (s.max(1) > 0); A, d = A[cut], d[cut]; pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        m = d[:, a] * d[:, b] < 0; t = d[m, a] / (d[m, a] - d[m, b]); pts.append(A[m, a] + (A[m, b] - A[m, a]) * t[:, None])
    P = np.concatenate(pts); P = P[(P[:, 2] > 38) & (P[:, 0] > -20) & (P[:, 0] < 33)]; zat = {}
    for x in (-12, -10, 0, 10, 20):
        m = np.abs(P[:, 0] - x) < 0.15; zat[str(x)] = float(P[m, 2].max()) if m.any() else None
    return dict(peak=float(P[:, 2].max()), z=zat)


def gc6_receipt(collar=()):
    """GC6 (C-C §3): every object outside the write set hashed (evaluated positions and faces at viewport and render
    level, visibility, material slots and their settings); body as (a) its cage outside K1 and the collar ids and
    (b) its evaluated vertex set outside K1 padded 3 mm, at both levels."""
    bpy = P1._bl()[0]; H = {}
    def mat_sig(m):
        if m is None: return None
        sig = [m.name, list(np.round(m.diffuse_color, 5))]
        if m.node_tree:
            for n in m.node_tree.nodes:
                for i in n.inputs:
                    if hasattr(i, 'default_value'):
                        try: sig.append((n.name, i.name, np.round(np.array(i.default_value, float), 5).tolist()))
                        except Exception: pass
        return hashlib.sha1(json.dumps(sig, default=str).encode()).hexdigest()[:12]
    for lv in ('viewport', 'render'):
        saved = P1._set_levels(lv)
        for o in bpy.data.objects:
            if o.name in CC_WRITE or o.type == 'CAMERA': continue
            r = H.setdefault(o.name, dict(type=o.type, hide_render=o.hide_render, hide_viewport=o.hide_viewport, hide=o.hide_get(),
                                          mats=[(m.name if m else None, mat_sig(m)) for m in getattr(o.data, 'materials', [])] if o.data else [],
                                          mods=[(m.name, m.type, m.show_viewport, m.show_render) for m in o.modifiers],
                                          mw=np.round(np.array(o.matrix_world), 6).tolist(),
                                          colls=sorted(c.name for c in o.users_collection),           # C09 (cc3): membership
                                          in_scene=o.name in bpy.context.scene.objects,
                                          eff_vis=P1.eff_visible(o)))   # C-D step 0: view-layer collection paths
            if o.type != 'MESH': continue
            if 'fmat' not in r:                       # C09: per-face material assignment
                fm = np.zeros(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('material_index', fm)
                r['fmat'] = hashlib.sha1(fm.tobytes()).hexdigest()[:16]
            V, T, _ = P1.eval_world(o)
            if o.name == 'body':
                C = np.array([v.co for v in o.data.vertices]); keep = ~in_k1(C); keep[list(collar)] = False
                Cw = np.round(C[keep], 5); r['cage_out'] = dict(n=int(keep.sum()), pos=hashlib.sha1(Cw.tobytes()).hexdigest()[:16])
                k = ~in_k1(V, pad=3.0); W = np.round(V[k], 4); W = W[np.lexsort(W.T[::-1])]
                r[lv] = dict(n_out=int(k.sum()), pos=hashlib.sha1(W.tobytes()).hexdigest()[:16])
            else:
                r[lv] = dict(pos=P1.mesh_hash(V), faces=hashlib.sha1(np.asarray(T, np.int64).tobytes()).hexdigest()[:16], nv=len(V))
        for m, v in saved: m.levels = v
    return H


def probe(out, ctrl=None):
    bpy = P1._bl()[0]; body = bpy.data.objects['body']; R = {}
    if ctrl == 'outside':      # GC6 NC: one body cage vertex just outside K1 moved 0.05
        C = np.array([v.co for v in body.data.vertices]); cand = np.where(~in_k1(C) & (C[:, 0] > 55))[0]
        k = int(cand[np.argmin(np.linalg.norm(C[cand] - [61.0, -22.0, 30.0], axis=1))])
        body.data.vertices[k].co = (C[k] + [0, 0, 0.05]).tolist(); body.data.update(); R['moved_vertex'] = [k, C[k].tolist()]
    if ctrl == 'mat':          # GC6 NC: a protected material changed (lens_red specular)
        m = bpy.data.materials['lens_red']; b = m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Roughness'].default_value = b.inputs['Roughness'].default_value + 0.1; R['mat_ctrl'] = 'lens_red roughness +0.1'
    if ctrl == 'hide':         # C09 NC: the protected lamp lens hidden from render
        bpy.data.objects['tail_lamp_p1_lens'].hide_render = True; R['gc6_ctrl'] = 'tail_lamp_p1_lens hide_render True'
    if ctrl == 'missing':      # C09 NC: a protected object deleted
        nm = 'lens_bezel' if 'lens_bezel' in bpy.data.objects else 'plate_rear'
        bpy.data.objects.remove(bpy.data.objects[nm]); R['gc6_ctrl'] = nm + ' deleted'
    if ctrl == 'facemat':      # C09 NC: one face of a protected multi-material mesh reassigned
        ob = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name not in CC_WRITE and o.name != 'body' and len(o.data.materials) > 1)
        f = ob.data.polygons[0]; f.material_index = (f.material_index + 1) % len(ob.data.materials); ob.data.update(); R['gc6_ctrl'] = 'face 0 of %s -> slot %d' % (ob.name, f.material_index)
    if ctrl == 'unlink':       # C09 NC (cc3): plate_rear unlinked from its collections, datablock kept
        ob = bpy.data.objects['plate_rear']
        for c in list(ob.users_collection): c.objects.unlink(ob)
        ob.use_fake_user = True; R['gc6_ctrl'] = 'plate_rear unlinked (datablock kept)'
    if ctrl == 'sedan_hide':   # C-D step 0 NC: the Sedan collection hidden from render (objects untouched)
        bpy.data.collections['Sedan'].hide_render = True; R['gc6_ctrl'] = 'Sedan collection hide_render True'
    if ctrl == 'notch':        # CC1 NC (Addendum 2): a 2 mm notch re-injected at cage 576
        body.data.vertices[576].co.z -= 2.0; body.data.update(); R['notch_ctrl'] = '576 z -2.0'
    collar = json.loads(os.environ.get('CC_COLLAR', '[]'))
    sh = bpy.data.objects.get('shut_boot'); shut = P1.eval_world(sh)[0] if sh else None
    if shut is not None: shut = np.r_[shut, shut * [1, -1, 1]]
    V, T = body_eval('render'); R['crown'] = crown(*body_eval('render', disable=('BOOLEAN',))); R['kink'] = k1_kink(V, T, shut=shut); R['chord'] = k1_chord(V, T, shut=shut)
    R['body_eval_nv'] = int(len(V)); R['cc1_cage'] = cc1_cage(body)
    bx = (K1[0], K1[1], K1[4], K1[5]); cen = chord_y(V, T, (0.0, -3.0, -6.0, -9.0, -12.0), bx, shut); cor = chord_y(V, T, np.arange(-22.0, -27.01, -0.5), bx, shut)
    cref = max([w for _, w in cen] or [0.0]); cmax = max(w for _, w in cor) if cor else None
    R['cc1_chord'] = dict(centre=cen, corner=cor, centre_ref=cref, corner_max=cmax, limit=round(cref + 0.05, 4), PASS=bool(cmax is not None and cmax <= cref + 0.05))
    R['cc1_kink_pass'] = bool(R['kink']['max'] <= 44.7)
    R['cc1_kink2a'] = kink_per_crease(V, T, body, shut=shut); print('CC1 kink per crease (2a)', R['cc1_kink2a'])
    print('CC1 cage', R['cc1_cage']); print('CC1 chord corner', cmax, 'centre ref', cref, R['cc1_chord']['PASS'], 'kink<=44.7', R['cc1_kink_pass'])
    print('K1 kink', R['kink']); print('K1 chord max', R['chord']['max'], R['chord']['at']); print('CROWN', R['crown'])
    R['strip_turn'] = strip_turn(); print('STRIP turn', R['strip_turn'])
    for n in ('spoiler', 'shut_boot_end', 'plate_pocket', 'strip_rear_chrome'): R['box_' + n] = obj_box(n)
    R['cc2'] = spoiler_lip(); print('CC2 lip', {k: v for k, v in R['cc2'].items() if k != 'rows'})
    print('SPOILER', R['box_spoiler']); print('SHUT_END', R['box_shut_boot_end'])
    if os.environ.get('CC_COUNTS', '1') == '1':
        R['gc4'] = P1.gc4_counts()
        R['gb7'] = {k: P1.gc4_counts(new=('dlo_chrome', 'b_pillar', 'divider', 'quarter_panel'), levels=('viewport', 'render'), box=b) for k, b in GB7_BOXES.items()}
    if os.environ.get('CC_FAST') != '1': R['hash'] = gc6_receipt(collar)
    R['cage'] = np.array([v.co for v in body.data.vertices]).tolist()
    json.dump(R, open(out, 'w')); print('PROBE ->', out)


def cc1(body):
    """CC1 lid corner roll, body cage only inside K1 plus the CC_COLLAR ids. CC1_CREASE {edge: crease} (both ends in the
    write set), CC1_MOVE {vertex: [dx, dy, dz]} (local cage), then the moved set is checked against the write set."""
    me = body.data; C = np.array([v.co for v in me.vertices]); ok = in_k1(C); collar = json.loads(os.environ.get('CC_COLLAR', '[]'))
    ok[collar] = True; ce = me.attributes['crease_edge']
    for e, c in json.loads(os.environ.get('CC1_CREASE', '{}')).items():
        ed = me.edges[int(e)]; assert all(ok[list(ed.vertices)]), ('crease outside write set', e)
        print('CC1 crease', e, tuple(ed.vertices), round(ce.data[int(e)].value, 2), '->', c); ce.data[int(e)].value = float(c)
    rings = int(os.environ.get('CC1_RINGS', '0'))          # §5.1: the collar widened by n edge rings around K1
    for _ in range(rings):
        nb = ok.copy()
        for ed in me.edges:
            a, b = ed.vertices
            if ok[a] or ok[b]: nb[a] = nb[b] = True
        ok = nb
    mv = {int(v): np.array(d, float) for v, d in json.loads(os.environ.get('CC1_MOVE', '{}')).items()}
    for v, d in mv.items():
        assert ok[v], ('move outside write set', v); me.vertices[v].co = (C[v] + d).tolist()
        print('CC1 move', v, np.round(C[v], 2).tolist(), d.tolist())
    fade = float(os.environ.get('CC1_FADE', '0'))          # §5.1: each move faded onto the unmoved write set over fade mm
    if fade > 0 and mv:
        n_f = 0
        for u in np.where(ok)[0]:
            if u in mv: continue
            w = {v: 0.5 * (1 + np.cos(np.pi * np.linalg.norm(C[u] - C[v]) / fade)) for v in mv if np.linalg.norm(C[u] - C[v]) < fade}
            if not w: continue
            sw = sum(w.values()); d = sum(w[v] * mv[v] for v in w) / max(1.0, sw)
            me.vertices[int(u)].co = (C[u] + d).tolist(); n_f += 1
        print('CC1 fade', fade, 'mm onto', n_f, 'vertices, rings', rings)
    me.update()


def _body_bvh():
    """Evaluated body (render level, as shipped) as a world-space BVH."""
    bpy = P1._bl()[0]; from mathutils.bvhtree import BVHTree
    saved = P1._set_levels('render'); V, T, _ = P1.eval_world(bpy.data.objects['body'])
    for m, v in saved: m.levels = v
    return BVHTree.FromPolygons([tuple(map(float, p)) for p in V], [tuple(map(int, t)) for t in T]), V


def _deck_z(bvh, x, y):
    from mathutils import Vector
    h = bvh.ray_cast(Vector((float(x), float(y), 40.0)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else None


def cc2(spo):
    """CC2 spoiler lip: the BASE stations (y, front x0, rear x0 + chord) kept; per station a flat-topped lip at
    z_top = deck(rear) + CC2_H, emerging tangent from the deck (top = smooth-max(deck - bury, z_top, CC2_K)), its rear face
    dropping to the lid rear edge (deck end), bottom = deck - CC2_SINK. The front stays on (or just under) the deck."""
    H = float(os.environ.get('CC2_H', '0.97')); K = float(os.environ.get('CC2_K', '0.06')); bury = float(os.environ.get('CC2_BURY', '0.03'))
    sink = float(os.environ.get('CC2_SINK', '0.08')); NS = int(os.environ.get('CC2_NS', '13')); RAMP = float(os.environ.get('CC2_RAMP', '0.35'))
    TL = float(os.environ.get('CC2_TAPER', '3.5')); NT = int(os.environ.get('CC2_NT', '14')); TZ = float(os.environ.get('CC2_TZERO', '0.6')); PULL = float(os.environ.get('CC2_PULL', '0.0'))
    bvh, _ = _body_bvh(); me = spo.data; C = np.array([v.co for v in me.vertices]); n_st = len(C) // 6; rings = []
    smax = lambda a, b: 0.5 * (a + b + np.sqrt((a - b) ** 2 + K * K))
    S0 = sorted([(C[6 * i, 1], C[6 * i, 0], C[6 * i + 1, 0]) for i in range(n_st)], key=lambda t: abs(t[0]))
    ys, xfs, xrs = (np.array(c) for c in zip(*S0)); sg = np.sign(ys[-1]) or -1.0; ay = np.abs(ys); yend = ay[-1]
    if TL > 0:      # outboard end: the lip height tapers to 0 over the last TL mm (dense stations), no square end cap
        keep = ay < yend - TL; at = np.r_[ay[keep], np.linspace(yend - TL, yend, NT)]
    else: at = ay
    stations = [(sg * a, float(np.interp(a, ay, xfs)), float(np.interp(a, ay, xrs)),
                 1.0 if TL <= 0 or a <= yend - TL else 0.5 * (1 + np.cos(np.pi * min(1.0, (a - (yend - TL)) / (TL - TZ))))) for a in at]
    H0 = H
    for y, xf, xr, f in stations:
        H = H0 * f
        xx = np.linspace(xf, xr, 60); dd = np.array([_deck_z(bvh, x, y) or -99.0 for x in xx]); sl = np.diff(dd) / np.diff(xx)
        if (sl < -1.5).any(): xr = min(xr, float(xx[int(np.argmax(sl < -1.5))]) - 0.02)      # the lid rear edge (deck end) moved forward
        xr -= PULL * (1.0 - f)      # Add.4: the fading end leaves the lid rear edge and dies out on the deck
        xs = np.linspace(xf, xr, NS); d = np.array([_deck_z(bvh, x, y) for x in xs[:-1]] + [_deck_z(bvh, xr - 0.03, y)], float)
        sa = np.linspace(0, 1, NS); w = np.clip(1 - sa / RAMP, 0, 1) ** 2          # front ramp: the top starts on the deck
        zt = d[-1] + H; top = smax(d - bury, zt + (d[0] - bury - zt) * w * (d[0] - bury < zt)); bot = d - sink
        ring = [(x, y, z) for x, z in zip(xs, bot)] + [(x, y, z) for x, z in zip(xs[::-1], top[::-1])]
        rings.append(ring)
    import bmesh
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in r] for r in rings]; m = len(rings[0])
    for a, b in zip(R[:-1], R[1:]):
        for i in range(m): bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
    if abs(rings[0][0][1]) > 1e-6: bm.faces.new(R[0][::-1])     # centre station on y=0: no cap, the Mirror welds the halves
    bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
    for md in spo.modifiers:
        if md.type == 'MIRROR': md.use_mirror_merge = True; md.merge_threshold = 0.001
    print('CC2 spoiler rebuilt', len(stations), 'stations x', m, 'H', H0, 'taper', TL)


def cc3(o):
    """CC3 shut_boot_end: a thin dark strip on the tail face along T2 (white-3 fit: y = CC3_Y + CC3_B (z - 28.5)), from the
    lamp top z CC3_Z0 up to the lid rear edge (last z whose -x surface hit still faces +x, n.x >= 0.6), sunk CC3_SINK into
    the skin so the Solidify (0.12, offset 1) stands ~0.09 proud. Mirror/Solidify/Bevel/material kept; mesh replaced."""
    from mathutils import Vector
    y0 = float(os.environ.get('CC3_Y', '-19.85')); b = float(os.environ.get('CC3_B', '-0.10')); z0 = float(os.environ.get('CC3_Z0', '27.2'))
    hw = float(os.environ.get('CC3_HW', '0.235')); sink = float(os.environ.get('CC3_SINK', '0.03'))
    bvh, _ = _body_bvh()
    def hit(y, z):
        h = bvh.ray_cast(Vector((76.0, float(y), float(z))), Vector((-1, 0, 0)))
        return (np.array(h[0]), np.array(h[1])) if h[0] is not None else (None, None)
    z = z0 + 0.12; top = None     # the lid's lower step face sits at z0; scan the tail face from just above it
    while z < 32.0:
        p, n = hit(y0 + b * (z - 28.5), z)
        if p is None or n[0] < 0.6: break
        top = z; z += 0.02
    zc = z0 + 0.12
    if os.environ.get('CC3_FOOTFIT', '0') == '1':
        # C06: the foot ends where the tail face itself ends (both edge rays still on the +x face within 0.05 of the face
        # above), so the last mm is hosted at its own z rather than copied down from the z0+0.12 clamp
        xa = {dy: hit(y0 + b * (zc - 28.5) + dy, zc)[0][0] for dy in (-hw, hw)}; zz = zc
        while zz - 0.005 > z0 - 0.2:
            ok = True
            for dy in (-hw, hw):
                p, n = hit(y0 + b * (zz - 0.005 - 28.5) + dy, zz - 0.005)
                if p is None or n[0] < 0.6 or abs(p[0] - xa[dy]) > 0.05: ok = False
                else: xa[dy] = p[0]
            if not ok: break
            zz -= 0.005
        z0 = zc = zz
    ext = float(os.environ.get('CC3_EXT', '0'))
    zs = np.r_[np.arange(z0, top, 0.25), top]; V = []; FB = []
    for zz in zs:
        yc = y0 + b * (zz - 28.5)
        fb = False
        for dy in (-hw, hw):
            p, n = hit(yc + dy, max(zz, zc))
            if p is None or n[0] < 0.6: p, n = hit(yc, max(zz, zc)); fb = True
            q = p - n * sink; q[2] = zz; V.append(q.tolist())
        FB.append(fb)
    if ext > 0:
        # C06: continue the top along T2 over the lid-edge roll, stepping 0.05 along the surface tangent and snapping to it,
        # from the last row whose both edges are hosted on the tail face (no centre fallback)
        while FB and FB[-1]: FB.pop(); V = V[:-2]
        cur = {}
        for k, dy in ((-2, -hw), (-1, hw)):
            loc, nn, _, _ = bvh.find_nearest(Vector(V[k])); cur[dy] = (np.array(loc), np.array(nn))
        walked = 0.0
        while walked < ext - 1e-9:
            st = min(float(os.environ.get('CC3_EXTSTEP', '0.05')), ext - walked); walked += st
            for dy in (-hw, hw):
                p, n = cur[dy]; tg = np.array([-n[2], 0.0, n[0]]); tg /= np.linalg.norm(tg); g = p + tg * st
                g[1] = y0 + b * (g[2] - 28.5) + dy; loc, nn, _, _ = bvh.find_nearest(Vector(g.tolist())); cur[dy] = (np.array(loc), np.array(nn))
            if True:
                for dy in (-hw, hw):
                    p, n = cur[dy]; V.append((p - n * sink).tolist())
        top = float(cur[hw][0][2])
    zs = np.arange(len(V) // 2)
    me = o.data; me.clear_geometry(); F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(zs) - 1)]
    me.from_pydata(V, [], F); me.update()
    if np.array(me.polygons[0].normal)[0] < 0: me.flip_normals(); me.update()
    o.matrix_world.identity(); print('CC3 shut_boot_end', dict(y0=y0, b=b, z0=round(z0, 3), z_top=round(top, 3), ext=ext, n=len(V)))


def cc5(bpy):
    """CC5 plate pocket: half-width |y| 9.70 -> CC5_HW (8.8), symmetric, for the visible pocket and its render-hidden
    cutter (body Recess_plate); only the outer y of each mesh moves."""
    hw = float(os.environ.get('CC5_HW', '8.8'))
    for n in ('plate_pocket', 'cut_plate'):
        o = bpy.data.objects[n]; mw = o.matrix_world; inv = mw.inverted()
        for v in o.data.vertices:
            w = mw @ v.co
            if abs(w.y) > 9.0: w.y = hw if w.y > 0 else -hw
            if n == 'plate_pocket' and os.environ.get('CC5_POCKET_BACK') and w.x < 71.93:
                w.x = float(os.environ['CC5_POCKET_BACK'])   # cc3: deepen the box so its sides close the slit to the rim
            v.co = inv @ w
        o.data.update()
    # the gap |y| hw..band_in reads black (C-A Addendum 2): a flush dark rim on the body skin (+CC5_LIFT), from just under
    # the pocket edge to under the tail panel's black edge (9.6); z = the pocket's z range. The visible pocket edge
    # (the panel standing ~0.2 proud) is at hw.
    from mathutils import Vector
    y0, y1 = hw - float(os.environ.get('CC5_RIM_IN', '0.25')), float(os.environ.get('CC5_RIM_OUT', '9.75')); lift = float(os.environ.get('CC5_LIFT', '0.02'))
    P = np.array([bpy.data.objects['plate_pocket'].matrix_world @ v.co for v in bpy.data.objects['plate_pocket'].data.vertices])
    z0, z1 = float(P[:, 2].min()), float(P[:, 2].max()); bvh, _ = _body_bvh(); ny, nz = 16, 44; V, F = [], []; pad = float(os.environ.get('CC5_RIM_PAD', '0'))
    for side in (-1, 1):
        base = len(V)
        for j in range(nz):
            for i in range(ny):
                y = side * (y0 + (y1 - y0) * i / (ny - 1)); z = z0 + (z1 - z0) * j / (nz - 1)
                yh = side * max(abs(y), y0 + pad)      # C03: host the inner column off the recess edge, keep its y
                h = bvh.ray_cast(Vector((78.0, yh, z)), Vector((-1, 0, 0)))
                V.append([*(np.array(h[0]) + np.array(h[1]) * lift)[[0]], y, (np.array(h[0]) + np.array(h[1]) * lift)[2]] if h[0] is not None else (71.6 + lift, y, z))
        for j in range(nz - 1):
            for i in range(ny - 1):
                a = base + j * ny + i; f = (a, a + 1, a + ny + 1, a + ny); F.append(f if side < 0 else f[::-1])
        if os.environ.get('CC5_RIM_WALL', '0') == '1':   # cc3: close the side slit between the pocket face and the rim
            xw = float(P[:, 0].max()); wb = len(V)
            for j in range(nz):
                V.append([xw, side * y0, V[base + j * ny][2]])
            for j in range(nz - 1):
                a = base + j * ny; F.append((a, wb + j, wb + j + 1, a + ny))
    me = bpy.data.meshes.new('plate_rim'); me.from_pydata(V, [], F); me.update()
    o = bpy.data.objects.get('plate_rim') or bpy.data.objects.new('plate_rim', me); o.data = me
    if o.name not in bpy.context.scene.collection.all_objects: bpy.data.objects['plate_pocket'].users_collection[0].objects.link(o)
    me.materials.append(bpy.data.materials[os.environ.get('CC5_RIM_MAT', 'tail_panel_black')])   # Add.3 4b: the panel's own material
    for poly in me.polygons:
        c = poly.center
        if abs(poly.normal.x) < 0.5:                  # wall faces look inboard, so Solidify thickens it outboard under the rim
            if poly.normal.y * np.sign(c.y) > 0: poly.flip()
        elif poly.normal.x < 0: poly.flip()
        poly.use_smooth = True
    if not any(m.type == 'SOLIDIFY' for m in o.modifiers):        # a closed shell (no open edges), seated into the skin
        sm = o.modifiers.new('Solidify', 'SOLIDIFY'); sm.thickness = 0.15; sm.offset = -1.0; sm.use_even_offset = True
    print('CC5 pocket half-width', hw, 'rim', round(y0, 3), y1, 'z', round(z0, 2), round(z1, 2))


def cc4(bpy):
    """CC4 rear chrome strip: a constant-section sweep (height CC4_H 0.92) hanging from the BASE upper edge (smoothed),
    plan path = the BASE strip's mid path rounded (Chaikin x CC4_CH) and resampled every 0.5 mm, the face CC4_PROUD (0.25)
    proud of the backing surfaces (strip_rear, bumper_rear_skin, body) hit along the plan normal. Mirror/Solidify/Bevel kept."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    Hs = float(os.environ.get('CC4_H', '0.92')); proud = float(os.environ.get('CC4_PROUD', '0.25')); nch = int(os.environ.get('CC4_CH', '4'))
    dz_top = float(os.environ.get('CC4_DZTOP', '0.0'))
    o = bpy.data.objects['strip_rear_chrome']; C = np.array([o.matrix_world @ v.co for v in o.data.vertices]); n = len(C) // 2
    lo, up = C[:n], C[n:]; plan = 0.5 * (lo[:, :2] + up[:, :2]); zt = up[:, 2]
    P = np.c_[plan, zt]; P = np.r_[P, P[-2::-1] * [1, -1, 1]]                       # mirrored across y=0: smooth through the seam
    for _ in range(nch):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]): Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        Q.append(P[-1]); P = np.array(Q)
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]; ss = np.linspace(0, s_[-1], int(s_[-1] / float(os.environ.get('CC4_STEP', '0.5'))) + 1)
    P = np.c_[[np.interp(ss, s_, P[:, k]) for k in range(3)]].T
    P = P[ss >= float(os.environ.get('CC4_TRIM', '1.0'))]     # C01: the run end starts on the backing's face, clear of its end cap
    i0 = int(np.argmax(P[:, 1] > 0)); t = -P[i0 - 1, 1] / (P[i0, 1] - P[i0 - 1, 1]); P = np.r_[P[:i0], [P[i0 - 1] + t * (P[i0] - P[i0 - 1])]]
    P[-1, 1] = 0.0; P = np.r_[P, P[-2::-1] * [1, -1, 1]]; nh = i0
    k = 5; zs = np.convolve(np.r_[[P[0, 2]] * k, P[:, 2], [P[-1, 2]] * k], np.ones(2 * k + 1) / (2 * k + 1), 'valid'); P[:, 2] = zs + dz_top
    # backing BVH (world)
    Vs, Ts, n0 = [], [], 0
    for nm in ('strip_rear', 'bumper_rear_skin', 'body'):
        ob = bpy.data.objects.get(nm)
        if ob is None: continue
        V, T, _ = P1.eval_world(ob); Vs.append(V); Ts.append(T + n0); n0 += len(V)
    V = np.concatenate(Vs); T = np.concatenate(Ts); bvh = BVHTree.FromPolygons([tuple(map(float, q)) for q in V], [tuple(map(int, t)) for t in T])
    tg = np.gradient(P[:, :2], axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; nrm = np.c_[tg[:, 1], -tg[:, 0]]
    if np.mean(np.sum(nrm * (P[:, :2] - [40.0, 0.0]), axis=1)) < 0: nrm = -nrm
    bands = [float(v) for v in os.environ.get('CC4_BANDS', '0.25,0.52,0.15').split(',') if v]   # Add.3 4a: dark bottom / chrome / dark top
    if abs(sum(bands) - Hs) > 1e-6 and len(bands) > 1: raise SystemExit('CC4_BANDS must sum to CC4_H')
    off = np.r_[0.0, np.cumsum(bands)] if len(bands) > 1 else np.array([0.0, Hs])     # heights above the bottom edge
    seat = float(os.environ.get('CC4_SEAT', '0.05')); ks = int(os.environ.get('CC4_DSMOOTH', '1'))
    # C01: per station and per row, the backing hit along the plan normal; the rear face sits `seat` into the backing,
    # the Solidify (offset +1, thickness proud + seat) puts the face `proud` off the backing; no path-level smoothing.
    raw = []
    for h in off:
        hz = np.clip(h, 0.03, Hs - 0.03); d = []
        for p, nn in zip(P, nrm):
            z = p[2] - Hs + hz; hit = bvh.ray_cast(Vector((p[0] + 4 * nn[0], p[1] + 4 * nn[1], z)), Vector((-nn[0], -nn[1], 0.0)), 8.0)
            d.append(float(np.dot(np.array(hit[0])[:2] - p[:2], nn)) if hit[0] is not None else np.nan)
        d = np.array(d); d[nh] = np.nan                       # the y = 0 ray runs down the backing's mirror seam: use its neighbour
        ok = ~np.isnan(d); d = np.interp(np.arange(len(d)), np.where(ok)[0], d[ok])
        if os.environ.get('CC4_DEBUG'): print('CC4D', round(float(h), 2), np.round(d[:nh + 1], 3).tolist())
        raw.append(d)
    raw = np.array(raw); fit = raw.copy()
    # the top edge overhangs the backing's top over the centre: the face there continues the rows below (linear in height)
    k2 = len(off) - 2; fit[-1] = fit[k2] + (fit[k2] - fit[k2 - 1]) * (off[-1] - off[k2]) / (off[k2] - off[k2 - 1])
    cl = float(os.environ.get('CC4_DCLIP', '0.03'))
    for r in range(len(off)):
        d = fit[r]
        if ks > 0:      # faired along the run, never more than CC4_DCLIP off the measured backing
            sm = np.convolve(np.r_[[d[0]] * ks, d, [d[-1]] * ks], np.ones(2 * ks + 1) / (2 * ks + 1), 'valid')
            d = (d + np.clip(sm - d, -cl, cl)) if r < len(off) - 1 else sm
        fit[r] = d
    T = proud + seat + float(os.environ.get('CC4_THK_EXTRA', '0.05'))   # Solidify: rear face at front - T, i.e. >= seat into the backing
    Drow = [fr + proud - T for fr in fit]
    slope = float(os.environ.get('CC4_TOPSLOPE', '0'))
    if slope > 0:
        _cc4_closed(bpy, o, P, nrm, nh, off, fit, proud, T, Hs, slope); return
    rows = [[(*(p[:2] + d * nn), p[2] - Hs + h) for p, nn, d in zip(P, nrm, Dr)] for h, Dr in zip(off, Drow)]
    rows = [r[:nh + 1] for r in rows]
    for r in rows: r[-1] = (r[-1][0], 0.0, r[-1][2])
    m = len(rows[0]); Vn = [q for r in rows for q in r]
    F = [(b * m + i, b * m + i + 1, (b + 1) * m + i + 1, (b + 1) * m + i) for b in range(len(off) - 1) for i in range(m - 1)]
    me = o.data; me.clear_geometry(); me.from_pydata([tuple(map(float, q)) for q in Vn], [], F); me.update()
    if np.mean([pl.normal.x * (pl.center.x - 40) + pl.normal.y * pl.center.y for pl in me.polygons]) < 0: me.flip_normals(); me.update()
    if len(off) == 4:
        mats = [mt.name for mt in me.materials]; chrome = mats[0] if mats else 'brightwork'
        me.materials.clear(); me.materials.append(bpy.data.materials['trim_black']); me.materials.append(bpy.data.materials[chrome])
        for k, poly in enumerate(me.polygons): poly.material_index = 1 if k // (m - 1) == 1 else 0
    for md in o.modifiers:
        if md.type == 'SOLIDIFY': md.thickness = T; md.offset = 1.0; md.use_even_offset = True
    for md in o.modifiers:
        if md.type == 'MIRROR': md.use_mirror_merge = True; md.merge_threshold = 0.001; md.use_clip = True   # one welded band, no seam caps
    o.matrix_world.identity(); print('CC4 strip sweep', m, 'stations, H', Hs, 'bands', bands, 'proud', proud)


def _cc4_closed(bpy, o, P, nrm, nh, off, fit, proud, T, Hs, slope):
    """Add.4 strip: an explicit closed section (no Solidify). Front face (4 rows, the accepted bands) `proud` off the backing;
    the top runs from the front top edge back and DOWN into the backing at `slope` deg (so the ledge faces away from views
    above); the rear face sits T - proud (= seat + extra) into the backing from the bottom up to where the slope meets it.
    Rows are row-major, m stations each: front 0..3, then rear top, rear mid, rear bottom; outer end capped, y=0 open (Mirror)."""
    import bmesh
    tn = np.tan(np.radians(slope)); hr = Hs - T * tn
    if hr <= off[1]: raise SystemExit('CC4_TOPSLOPE leaves no rear face above the bottom band')
    def fit_at(h):
        return np.array([np.interp(h, off, fit[:, i]) for i in range(fit.shape[1])])
    front = [(h, fit[r] + proud) for r, h in enumerate(off)]
    rear = [(hr, fit_at(hr) + proud - T), (0.5 * hr, fit_at(0.5 * hr) + proud - T), (0.0, fit[0] + proud - T)]
    sec = front + rear
    rows = [[(*(p[:2] + d * nn), p[2] - Hs + h) for p, nn, d in zip(P, nrm, D)][:nh + 1] for h, D in sec]
    for r in rows: r[-1] = (r[-1][0], 0.0, r[-1][2])
    m = len(rows[0]); k = len(rows)
    bm = bmesh.new(); Vv = [[bm.verts.new(q) for q in r] for r in rows]
    trim, chrome = bpy.data.materials['trim_black'], None
    mats = [mt.name for mt in o.data.materials]; chrome = bpy.data.materials[mats[1] if len(mats) > 1 else (mats[0] if mats else 'brightwork')]
    if chrome.name == 'trim_black': chrome = bpy.data.materials['brightwork']
    for j in range(k):
        jn = (j + 1) % k
        for i in range(m - 1):
            f = bm.faces.new((Vv[j][i], Vv[j][i + 1], Vv[jn][i + 1], Vv[jn][i])); f.material_index = 1 if j == 1 else 0; f.smooth = j < 3
    cap = bm.faces.new([Vv[j][0] for j in range(k)]); cap.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = o.data; me.clear_geometry(); me.materials.clear(); me.materials.append(trim); me.materials.append(chrome)
    bm.to_mesh(me); bm.free(); me.update()
    me['cc4_rows'] = k; me['cc4_top'] = 3; me['cc4_slope'] = slope; me['cc4_hr'] = float(hr); me['cc4_H'] = float(Hs)
    for md in list(o.modifiers):
        if md.type == 'SOLIDIFY': o.modifiers.remove(md)
    for md in o.modifiers:
        if md.type == 'MIRROR': md.use_mirror_merge = True; md.merge_threshold = 0.001; md.use_clip = True
    o.matrix_world.identity()
    print('CC4 strip closed section', m, 'stations, H', Hs, 'top slope', slope, 'rear top h', round(hr, 3), 'depth', round(T, 3))


def build(items, out):
    bpy = P1._bl()[0]; body = bpy.data.objects['body']
    if 'cc1' in items: cc1(body)
    if 'cc2' in items: cc2(bpy.data.objects['spoiler'])
    if 'cc3' in items: cc3(bpy.data.objects['shut_boot_end'])
    if 'cc4' in items: cc4(bpy)
    if 'cc5' in items: cc5(bpy)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILD', items, '->', out)


def raymap(out, views):
    bpy = P1._bl()[0]
    for n in [s for s in os.environ.get('CC_HIDE', '').split(',') if s]:
        if n in bpy.data.objects: bpy.data.objects[n].hide_render = True; print('HIDE', n)
    P1.ca_raymap(out, views)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'probe': probe(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'raymap': raymap(a[1], a[2].split(','))
    elif a[0] == 'build': build(a[1].split(','), a[2])
