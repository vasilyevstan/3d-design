"""Windscreen surround (R47 A2, A3): one even dark rubber seal band with a painted pillar land; round washer jets.

    Blender -b BASE.blend --python-exit-code 1 -P windscreen2.py -- build OUT.blend [uneven]

Nothing is moved. The visible glass outline is found by casting rays along the glass normal, and every face of the surround
objects is recoloured by its signed distance d from that outline in the glass plane (faces are first cut along the level
lines, so each colour boundary is one clean line). All seal faces of all objects get one material (SEAL), so the band
reads as one dark strip instead of two differently lit dark strips:
    pillars and header:
        0 <= d < w       seal, any depth (folded return included)      -> SEAL      (w: pillar W_PILLAR, header W_HEADER)
        -tin <= d < 0    top corners only: dark backing (tub) curling up into the seal (read as a pale crescent) -> SEAL,
                         tin ramps 0 -> TUB_IN -> 0 round each corner so the rim has no step
        w <= d < D_OUT   land and old outer line, near the glass level  -> body paint (Matte)
                         deeper than T_RET (return, pillar side)        -> Graphite faces become SEAL, others unchanged
        within Z_CORNER of the base edge (pillar foot) only the seal is drawn; cowl and corner-piece faces are untouched.
    base (cowl): shapes, colours and vent slots are kept; only its Graphite seal faces become SEAL.
Washer-jet specks on the bonnet are repainted and replaced by 0.8 mm round domes (new object ws_jets).
'uneven' is the must-lose control: the pillar seal runs 0.6 mm at the header to 2.0 mm at the base.
"""
import sys, json, hashlib
import numpy as np
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

# glass frame (fit to the windscreen backing): origin, outward normal, lateral U, up-the-glass V
C0 = np.array([-21.574, 0.0, 38.455])
N = np.array([-0.5141, 0.0, 0.8577]); N /= np.linalg.norm(N)
U = np.array([0.0, 1.0, 0.0])
V = np.cross(U, N)  # (0.858, 0, 0.514): rearward and up
STEP = 0.04            # ray grid (mm)
R_TOP = None           # glass top-corner radius; None keeps the glass corners (a tightened corner showed a pale fill)
SEAL = 'Seal'          # one matt near-black material for the whole seal band (created if missing)
SEAL_RGB = (0.006, 0.007, 0.009)
TUB_IN = 0.35          # at the top corners the dark backing curls up into the seal and reads as a pale crescent
W_PILLAR, W_HEADER, W_BASE = 0.80, 0.42, 0.40
LAND = 0.5
T_RET = 0.6            # faces deeper than this below the glass edge are the folded return / pillar side: never painted
Z_CORNER = 3.0         # pillar outline within this of the base edge (pillar foot): seal only, no land paint
D_OUT = 2.4            # pillar/header recolour reach (removes the doubled line and the paint/green stripe mix)
BOX = (np.array([-37.0, -26.0, 28.0]), np.array([-8.0, 26.0, 45.0]))
OBJS = ('body', 'front surround', 'win_return', 'tub')
JET_D, JET_H = 0.8, 0.30


def wmat(o):
    return np.array(o.matrix_world)


def world_co(o):
    n = len(o.data.vertices); co = np.zeros(n * 3); o.data.vertices.foreach_get('co', co)
    M = wmat(o); return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def to2(P):
    Q = P - C0
    return np.c_[Q @ U, Q @ V], Q @ N


def seal_material():
    m = bpy.data.materials.get(SEAL) or bpy.data.materials.new(SEAL)
    m.diffuse_color = (*SEAL_RGB, 1.0); m.roughness = 1.0; m.metallic = 0.0; m.specular_intensity = 0.0
    return m


def slot(o, name):
    for i, s in enumerate(o.material_slots):
        if s.material and s.material.name == name:
            return i
    o.data.materials.append(bpy.data.materials[name])
    return len(o.material_slots) - 1


# ------------------------------------------------------------------ outline
def glass_mask():
    """Orthographic first-hit map along -N: True where the windscreen backing is the first surface."""
    verts, polys, owner = [], [], []
    for k, nm in enumerate(OBJS + ('dlo_chrome', 'shut_bonnet')):
        o = bpy.data.objects[nm]; P = world_co(o)
        me = o.data; nf = len(me.polygons)
        c = np.zeros(nf * 3); me.polygons.foreach_get('center', c); c = (c.reshape(-1, 3) @ wmat(o)[:3, :3].T + wmat(o)[:3, 3])
        keep = np.flatnonzero(np.all((c > BOX[0] - 1) & (c < BOX[1] + 1), 1))
        if nm == 'tub':  # windscreen backing only (not the side glass)
            keep = keep[(c[keep] - C0) @ N > -3.0]
        base = len(verts) and sum(len(v) for v in verts)
        loops = [me.polygons[i].vertices[:] for i in keep]
        used = np.unique(np.concatenate([np.array(l) for l in loops]))
        remap = {int(v): j for j, v in enumerate(used)}
        verts.append(P[used]); polys += [[remap[v] + base for v in l] for l in loops]; owner += [k] * len(loops)
    verts = np.concatenate(verts)
    bvh = BVHTree.FromPolygons([Vector(v) for v in verts], polys)
    owner = np.array(owner)
    us = np.arange(-25.0, 25.0 + 1e-9, STEP); vs = np.arange(-14.0, 14.0 + 1e-9, STEP)
    hit = np.zeros((len(vs), len(us)), bool); dep = np.zeros((len(vs), len(us)))
    d = Vector(-N)
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            o = C0 + U * u + V * v + N * 12.0
            r = bvh.ray_cast(Vector(o), d, 30.0)
            if r[2] is not None and owner[r[2]] == 3:
                hit[j, i] = True; dep[j, i] = 12.0 - r[3]
    # keep the component holding the centre (geodesic reconstruction)
    comp = np.zeros_like(hit); comp[len(vs) // 2, len(us) // 2] = True
    while True:
        g = comp.copy()
        g[1:] |= comp[:-1]; g[:-1] |= comp[1:]; g[:, 1:] |= comp[:, :-1]; g[:, :-1] |= comp[:, 1:]
        g &= hit
        if (g == comp).all():
            break
        comp = g
    return us, vs, comp, dep


def polar_outline(us, vs, comp, nth=2880):
    cu = us[np.nonzero(comp.any(0))[0]].mean(); cv = vs[np.nonzero(comp.any(1))[0]].mean()
    th = np.linspace(-np.pi, np.pi, nth, endpoint=False)
    r = np.zeros(nth)
    rr = np.arange(0, 40, STEP / 4)
    for k, t in enumerate(th):
        pu = cu + rr * np.cos(t); pv = cv + rr * np.sin(t)
        i = np.round((pu - us[0]) / STEP).astype(int); j = np.round((pv - vs[0]) / STEP).astype(int)
        ok = (i >= 0) & (i < len(us)) & (j >= 0) & (j < len(vs))
        inside = np.zeros(len(rr), bool); inside[ok] = comp[j[ok], i[ok]]
        out = np.flatnonzero(~inside)
        r[k] = rr[out[0]] - STEP / 8 if len(out) else rr[-1]
    # light circular smoothing (removes the grid staircase, keeps the 0.8 mm corners)
    ker = np.exp(-0.5 * (np.arange(-6, 7) / 2.5) ** 2); ker /= ker.sum()
    r = np.convolve(np.r_[r[-6:], r, r[:6]], ker, 'valid')
    return np.array([cu, cv]), th, r


def tighten(cen, th, r, radius):
    """Re-fillet both top corners to `radius`; union with the old outline so nothing shrinks."""
    P = cen + np.c_[r * np.cos(th), r * np.sin(th)]
    out = r.copy()
    for side in (-1, 1):
        # header points: |u| within 2..7 mm of the corner; pillar points: 2..7 mm below it along the outline
        top = P[:, 1] > cen[1] + 4
        cand = np.flatnonzero(top & (np.sign(P[:, 0] - cen[0]) == side))
        k0 = cand[np.argmax(np.abs(P[cand, 0] - cen[0]) + (P[cand, 1] - cen[1]))]  # outermost top point = corner apex
        apex = P[k0]
        s = np.cumsum(np.r_[0, np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1)])[:-1]
        L = s[-1]
        ds = (s - s[k0] + L / 2) % L - L / 2  # signed arc from apex
        a_idx = np.flatnonzero((np.abs(ds) > 2.5) & (np.abs(ds) < 7.0))
        hdr = a_idx[np.abs(P[a_idx, 1] - apex[1]) < np.abs(P[a_idx, 0] - apex[0])]
        pil = a_idx[np.abs(P[a_idx, 1] - apex[1]) >= np.abs(P[a_idx, 0] - apex[0])]

        def fit(idx):
            Q = P[idx]; m = Q.mean(0); _, _, vt = np.linalg.svd(Q - m); dvec = vt[0]
            n = np.array([dvec[1], -dvec[0]])
            if (m - cen) @ n < 0:
                n = -n
            return n, n @ m           # half-plane n.x <= c is inside
        n1, c1 = fit(hdr); n2, c2 = fit(pil)

        def sdf(x):
            a = x @ n1 - c1 + radius; b = x @ n2 - c2 + radius
            return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - radius
        win = np.flatnonzero(np.abs(ds) < 6.0)
        for k in win:
            dirn = np.array([np.cos(th[k]), np.sin(th[k])])
            lo, hi = 0.0, 40.0
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                if sdf(cen + dirn * mid) < 0: lo = mid
                else: hi = mid
            wgt = np.clip((6.0 - abs(ds[k])) / 1.5, 0, 1)
            out[k] = max(r[k], r[k] + wgt * (lo - r[k]))
    return out


def outline():
    us, vs, comp, dep = glass_mask()
    cen, th, r = polar_outline(us, vs, comp)
    r2 = tighten(cen, th, r, R_TOP) if R_TOP else r.copy()
    P = cen + np.c_[r2 * np.cos(th), r2 * np.sin(th)]
    # dense resample
    seg = np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]; ss = np.arange(0, s[-1], 0.01)
    Q = np.c_[np.interp(ss, s, np.r_[P[:, 0], P[0, 0]]), np.interp(ss, s, np.r_[P[:, 1], P[0, 1]])]
    T = np.roll(Q, -3, 0) - np.roll(Q, 3, 0); T /= np.linalg.norm(T, axis=1)[:, None]
    Nn = np.c_[T[:, 1], -T[:, 0]]
    if ((Q - cen) * Nn).sum(1).mean() < 0:
        Nn = -Nn
    # glass depth along the outline: from the nearest glass cell, smoothed along the outline
    edge = comp & ~(np.roll(comp, 1, 0) & np.roll(comp, -1, 0) & np.roll(comp, 1, 1) & np.roll(comp, -1, 1))
    jj, ii = np.nonzero(edge)
    kd = KDTree(len(jj))
    for k, (j, i) in enumerate(zip(jj, ii)):
        kd.insert((us[i], vs[j], 0.0), k)
    kd.balance()
    h = np.array([dep[jj[kd.find((q[0], q[1], 0.0))[1]], ii[kd.find((q[0], q[1], 0.0))[1]]] for q in Q])
    ker = np.exp(-0.5 * (np.arange(-60, 61) / 20.0) ** 2); ker /= ker.sum()
    h = np.convolve(np.r_[h[-60:], h, h[:60]], ker, 'valid')
    Q3 = C0 + np.outer(Q[:, 0], U) + np.outer(Q[:, 1], V) + np.outer(h, N)
    return cen, Q, Nn, dict(mask=comp, us=us, vs=vs, r0=r, r2=r2, th=th, Q3=Q3)


# ------------------------------------------------------------------ fields
class Field:
    """Signed glass-plane distance d from the target outline, plus depth below the glass edge (rel < 0 is deeper): faces
    that lie under the seal in plan but dive down the pillar side (the folded return) are told apart by rel."""
    def __init__(self, cen, Q, Nn, Q3, uneven=False):
        self.Q, self.Nn, self.cen = Q, Nn, cen
        self.hq = (Q3 - C0) @ N
        self.kd = KDTree(len(Q))
        for i, q in enumerate(Q):
            self.kd.insert((q[0], q[1], 0.0), i)
        self.kd.balance()
        nv = Nn[:, 1]
        t_hdr = np.clip((nv - 0.55) / 0.25, 0, 1)    # header normal points up the glass
        t_base = np.clip((-nv - 0.55) / 0.25, 0, 1)  # base normal points down
        wp = np.full(len(Q), W_PILLAR)
        if uneven:  # control: 0.6 at the header end of the pillar to 2.0 at the base end
            vmin, vmax = Q[:, 1].min(), Q[:, 1].max()
            wp = 0.6 + 1.4 * np.clip((vmax - Q[:, 1]) / (vmax - vmin), 0, 1)
        self.w = wp * (1 - t_hdr - t_base) + W_HEADER * t_hdr + W_BASE * t_base
        self.base = t_base
        isb = t_base > 0.5
        Qb = Q[isb][::25]  # base edge, 0.25 mm spacing
        db = np.linalg.norm(Q[:, None, :] - Qb[None], axis=2).min(1) if len(Qb) else np.full(len(Q), 1e9)
        self.nb = (~isb) & (db < Z_CORNER)
        # top corners (outline normal between pillar and header): dark rim inside the outline, ramped to 0 at both ends
        self.tin = TUB_IN * np.clip(1 - np.abs(nv - 0.65) / 0.3, 0, 1)

    def query(self, X3):
        X2, h = to2(X3)
        idx = np.zeros(len(X2), int)
        for k, x in enumerate(X2):
            idx[k] = self.kd.find((x[0], x[1], 0.0))[1]
        D = X2 - self.Q[idx]
        d = np.linalg.norm(D, axis=1) * np.sign((D * self.Nn[idx]).sum(1) + 1e-12)
        return d, h - self.hq[idx], idx


def level_cut(bm, faces, value, level):
    """Split `faces` along value(v)=level; returns nothing, faces get cut in place."""
    fs = list(faces)  # ordered containers only: the cut order fixes the new vertex order (deterministic output)
    edges = list(dict.fromkeys(e for f in fs for e in f.edges))
    val = {}
    for e in edges:
        for v in e.verts:
            if v not in val:
                val[v] = value(v) - level
    newv = set()
    for e in edges:
        a, b = e.verts
        fa, fb = val[a], val[b]
        if fa * fb < 0 and abs(fa) > 1e-6 and abs(fb) > 1e-6:
            t = fa / (fa - fb)
            ne, nv = bmesh.utils.edge_split(e, a, t)
            newv.add(nv); val[nv] = 0.0
    for f in list(fs):
        if not f.is_valid:
            continue
        vs = [v for v in f.verts if v in newv]
        if len(vs) == 2:
            a, b = vs
            if not any(b in e.verts for e in a.link_edges if e in f.edges):
                try:
                    bmesh.utils.face_split(f, a, b)
                except Exception:
                    pass
    return val


# ------------------------------------------------------------------ build
def recolour(o, F, region_pred, rules, cuts):
    """Cut region faces of object o along the given level fields, then set material by rules(d, w, base, mat_name)."""
    M = wmat(o); Mi = np.linalg.inv(M)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    fc = np.array([f.calc_center_median() for f in bm.faces]) @ M[:3, :3].T + M[:3, 3]
    mats = [s.material.name if s.material else '' for s in o.material_slots]
    fmi = np.array([f.material_index for f in bm.faces])
    sel = np.flatnonzero(region_pred(fc, fmi, mats))
    faces = [bm.faces[i] for i in sel]
    cache = {}

    def dw(v):
        if v not in cache:
            p = np.array(M[:3, :3] @ np.array(v.co) + M[:3, 3])
            d, rel, idx = F.query(p[None])
            cache[v] = (d[0], F.w[idx[0]], F.base[idx[0]], rel[0], F.tin[idx[0]])
        return cache[v]
    for name, fn in cuts:
        level_cut(bm, faces, lambda v: fn(*dw(v)), 0.0)
        bm.faces.ensure_lookup_table()
        fc = np.array([f.calc_center_median() for f in bm.faces]) @ M[:3, :3].T + M[:3, 3]
        fmi = np.array([f.material_index for f in bm.faces])
        sel = np.flatnonzero(region_pred(fc, fmi, mats))
        faces = [bm.faces[i] for i in sel]
    d, rel, idx = F.query(fc[sel])
    fn = np.array([f.normal for f in faces]) @ M[:3, :3].T
    fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
    eout = np.outer(F.Nn[idx, 0], U) + np.outer(F.Nn[idx, 1], V)
    side = (fn @ N < 0.3) & ((fn * eout).sum(1) > 0.3)  # outboard-facing pillar side (door shut lines): keep
    changed = 0
    for f, dd, ii, sd, rr in zip(faces, d, idx, side, rel):
        if sd and dd > F.w[ii] + LAND:
            continue
        new = rules(dd, F.w[ii], F.base[ii], rr, mats[f.material_index], F.nb[ii], F.tin[ii])
        if new is not None:
            k = slot(o, new)
            if k != f.material_index:
                f.material_index = k; changed += 1
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return changed


def in_box(fc, lo, hi):
    return np.all((fc > lo) & (fc < hi), 1)


def jets(log):
    o = bpy.data.objects['body']; me = o.data; M = wmat(o)
    nf = len(me.polygons); c = np.zeros(nf * 3); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    mi = np.zeros(nf, int); me.polygons.foreach_get('material_index', mi)
    rub = slot(o, 'Rubber'); paint = 0
    sel = np.flatnonzero((mi == rub) & in_box(c, np.array([-43.0, -12.0, 29.5]), np.array([-40.5, 12.0, 31.0])))
    centres = []
    for side in (-1, 1):
        s = sel[np.sign(c[sel, 1]) == side]
        if len(s) == 0:
            continue
        centres.append(c[s].mean(0))
        for i in s:
            me.polygons[i].material_index = paint
    me.update()
    bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    nr, nring = 24, 6
    for p in centres:
        hit = bvh.ray_cast(Vector(p) + Vector((0, 0, 2)), Vector((0, 0, -1)), 5)
        n = np.array(hit[1]); n /= np.linalg.norm(n); base = np.array(hit[0])
        a = np.cross(n, [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(n, a)
        rings = []
        for k in range(nring):
            phi = (np.pi / 2) * k / nring
            rr = JET_D / 2 * np.cos(phi); hh = JET_H * np.sin(phi)
            ring = []
            for j in range(nr):
                t = 2 * np.pi * j / nr
                q = base + a * rr * np.cos(t) + b * rr * np.sin(t)
                h0 = bvh.ray_cast(Vector(q) + Vector(n * 1.0), Vector(-n), 2.0)
                q = (np.array(h0[0]) if h0[0] is not None else q) + n * (0.004 + hh)
                ring.append(bm.verts.new(q))
            rings.append(ring)
        top = bm.verts.new(base + n * (0.004 + JET_H))
        for k in range(nring - 1):
            for j in range(nr):
                bm.faces.new((rings[k][j], rings[k][(j + 1) % nr], rings[k + 1][(j + 1) % nr], rings[k + 1][j]))
        for j in range(nr):
            bm.faces.new((rings[-1][j], rings[-1][(j + 1) % nr], top))
        bm.faces.new(list(reversed(rings[0])))
    me2 = bpy.data.meshes.new('ws_jets'); bm.to_mesh(me2); bm.free()
    for p in me2.polygons:
        p.use_smooth = True
    me2.materials.append(bpy.data.materials['Rubber'])
    ob = bpy.data.objects.new('ws_jets', me2); bpy.data.objects['body'].users_collection[0].objects.link(ob)
    log['jets'] = [list(map(float, np.round(p, 3))) for p in centres]


def build(out, uneven=False):
    log = {}
    cen, Q, Nn, info = outline()
    F = Field(cen, Q, Nn, info['Q3'], uneven)
    seal_material()
    log['outline_pts'] = int(len(Q)); log['glass_centre_uv'] = [float(cen[0]), float(cen[1])]
    np.savez_compressed(out + '.outline.npz', Q=Q, Nn=Nn, w=F.w, base=F.base, hq=F.hq, r0=info['r0'], r2=info['r2'], th=info['th'])

    def seal_rule(d, w, base, rel, m, nb, tin):
        if base > 0.5:  # cowl: keep everything, only its seal faces get the seal material
            return SEAL if (m == 'Graphite' and -0.02 <= d < 1.0) else None
        if d < -0.02:
            return None
        if nb and m in ('Cowl', 'Sill'):
            return None
        if d < w:
            return SEAL
        if d < D_OUT:
            if rel < -T_RET or nb:
                return SEAL if m == 'Graphite' else None
            return 'Matte' if m in ('Graphite', 'Matte', 'Rubber') else None
        return None

    cuts = [('glass', lambda d, w, b, r, t: d), ('seal', lambda d, w, b, r, t: d - w),
            ('return', lambda d, w, b, r, t: (r + T_RET) if (b <= 0.5 and d < D_OUT) else 1.0)]
    lo, hi = BOX

    def body_pred(fc, fmi, mats):
        x2, h = to2(fc)
        nm = np.array([mats[i] for i in fmi])
        ok = in_box(fc, lo, hi) & np.isin(nm, ['Matte', 'Graphite', 'Cowl', 'Sill'])
        # skip the roof drip line and the wing: only faces within 5 mm of the glass plane band
        return ok & (h > -4.0) & (np.abs(x2[:, 0]) < 25.5)
    log['body'] = recolour(bpy.data.objects['body'], F, body_pred, seal_rule, cuts)

    def any_pred(fc, fmi, mats):
        return in_box(fc, lo, hi)
    for nm in ('front surround', 'win_return'):
        log[nm] = recolour(bpy.data.objects[nm], F, any_pred, seal_rule, cuts)

    def tub_rule(d, w, base, rel, m, nb, tin):
        if base <= 0.5 and -tin <= d < w:
            return SEAL
        return None

    def tub_pred(fc, fmi, mats):
        x2, h = to2(fc)
        return in_box(fc, lo, hi) & (h > -3.0)
    log['tub'] = recolour(bpy.data.objects['tub'], F, tub_pred, tub_rule, [('tub_in', lambda d, w, b, r, t: (d + t) if t > 0.02 else 1.0)] + cuts[:2])
    jets(log)
    log['uneven'] = uneven
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    json.dump(log, open(out + '.json', 'w'), indent=1)
    print('BUILD_OK', log)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    if argv[0] == 'build':
        build(argv[1], uneven=len(argv) > 2 and argv[2] == 'uneven')
