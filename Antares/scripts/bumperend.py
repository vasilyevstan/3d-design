"""Front bumper end wrapped round the wheel arch (owner remark R48, critic item R52-02).

    Blender -b BASE.blend --python-exit-code 1 -P bumperend.py -- build OUT.blend [wrap|open|hard]
    Blender -b X.blend    --python-exit-code 1 -P bumperend.py -- masks OUT.npz
    Blender -b X.blend    --python-exit-code 1 -P bumperend.py -- seethrough BASE.npz NEW.npz OUT.json

The owner photos show the bumper's outer end running diagonally down round the tyre as a continuation
of the arch lip, with a dark arch behind it. The model had a near-vertical cut about 1.2 mm before the
arch with a body-colour band between. `wrap` moves the skin and lip vertices; the body is split, not moved:
  edge   the end edge O(z) is a cubic fitted to the ray-cast photo picks (agents/ref/bumperend.json); it
         starts at the arch lip front at z_m with the lip's own value and slope, so the lip curve runs on
         into the bumper end with no corner, and below z_low it runs into the chin end;
  skin   bumper_front_skin is stretched or compressed along x over the last WINDOW mm so its end lies at
         O + skin_over; every vertex slides on the original body surface (y follows the body), so the
         face away from the end does not move and the strip stays seated;
  body   with body_mode 'recolor' (the shipped setting) the body's faces are split exactly along the new
         end line E_b(z) (O - body_tuck where the skin covers it, O below), down to the chin end, and every
         face behind it takes the arch liner's material (Graphite) - the dark arch of the photos; the body
         surface stays where it was (moving it folded the skin near the arch foot). Other body_mode values
         move the outer skin to that line instead, turning the end cap into a return ramp;
  lip    arch_lip_F below z_m is shifted forward under the skin end (its tail is sunk into the body),
         fading to no move over fade_z so the lip above the bumper is unchanged.
`open` is the see-through control (inner skin moved too, no return); `hard` is a straight 18 deg cut with
no blend into the lip (tangent control). `build` writes OUT.blend and OUT.json with gates and negative
controls and exits non-zero if a gate fails or a control passes. Both sides are treated alike.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

REF = Path(__file__).resolve().parent.parent / 'agents' / 'ref'
P = json.loads((REF / 'bumperend.json').read_text())
SKIN, BODY, LIP, STRIP, CHIN = 'bumper_front_skin', 'body', 'arch_lip_F', 'strip_front', 'spoiler_front'
XG = np.arange(-65.0, -54.99, 0.05)
ZG = np.arange(3.5, 17.51, 0.05)
ZONE = dict(x=(-66.0, -50.0), y=20.0, z=(3.0, 18.0))


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def get_co(o):
    a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


def set_co(o, V):
    o.data.vertices.foreach_set('co', np.ascontiguousarray(V, dtype=np.float64).ravel()); o.data.update()


def tris(o):
    me = o.data; me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', T)
    M = np.empty(len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('material_index', M)
    Pi = np.empty(len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('polygon_index', Pi)
    return T.reshape(-1, 3), M, Pi


def in_zone(V):
    return ((V[:, 0] > ZONE['x'][0]) & (V[:, 0] < ZONE['x'][1]) & (np.abs(V[:, 1]) > ZONE['y'])
            & (V[:, 2] > ZONE['z'][0]) & (V[:, 2] < ZONE['z'][1]))


def slice_pts(V, T, z):
    """points where the triangles' edges cross the plane z (two per crossing triangle), and the triangle index"""
    Pz = V[T][:, :, 2] - z
    out, idx = [], []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        m = Pz[:, a] * Pz[:, b] < 0
        t = Pz[m, a] / (Pz[m, a] - Pz[m, b])
        A, B = V[T[m, a]], V[T[m, b]]
        out.append(A + t[:, None] * (B - A)); idx.append(np.flatnonzero(m))
    return np.concatenate(out), np.concatenate(idx)


def tri_normals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


# ---------------------------------------------------------------- body side surface
class Side:
    """the original body's outer side surface y(x, z) on one side (s = +1 / -1), smoothed near the opening"""

    def __init__(self, bvh, s):
        self.s = s
        Y = np.full((len(ZG), len(XG)), np.nan)
        d = Vector((0, -s, 0))
        for i, z in enumerate(ZG):
            for j, x in enumerate(XG):
                h = bvh.ray_cast(Vector((x, 40.0 * s, z)), d)
                if h[0] is not None and h[0].y * s > 23.0 and h[1].y * s > 0.2:
                    Y[i, j] = h[0].y * s
        self.Xe = np.full(len(ZG), np.nan); F = np.empty_like(Y)
        for i, z in enumerate(ZG):
            ok = np.isfinite(Y[i])
            if not ok.any():
                F[i] = np.nan; continue
            j1 = int(np.flatnonzero(ok).max())          # the opening edge: rearmost hit in front of the arch
            j0 = j1
            while j0 > 0 and ok[j0 - 1]: j0 -= 1
            lo, hi = XG[j1], XG[j1] + 0.05          # refine the opening edge
            for _ in range(12):
                mid = 0.5 * (lo + hi); h = bvh.ray_cast(Vector((mid, 40.0 * s, z)), d)
                if h[0] is not None and h[0].y * s > 23.0 and h[1].y * s > 0.2: lo = mid
                else: hi = mid
            xe = lo; self.Xe[i] = xe
            good = ok & (XG <= xe - 0.5) & (XG >= XG[j0])
            xs, ys = XG[good], Y[i, good]
            if len(xs) < 4:
                F[i] = np.nan; continue
            tail = xs >= xs[-1] - 0.5
            k = np.polyfit(xs[tail], ys[tail], 1)[0] if tail.sum() >= 2 else 0.0
            row = np.interp(XG, xs, ys)
            row[XG > xs[-1]] = ys[-1] + k * (XG[XG > xs[-1]] - xs[-1])
            F[i] = row
        okr = np.isfinite(F[:, 0])
        for j in range(len(XG)):
            F[:, j] = np.interp(ZG, ZG[okr], F[okr, j])
        self.Xe = np.interp(ZG, ZG[np.isfinite(self.Xe)], self.Xe[np.isfinite(self.Xe)])
        self.F = F

    def y(self, x, z):
        """bilinear |y| of the smoothed outer surface"""
        fx = np.clip((np.asarray(x) - XG[0]) / 0.05, 0, len(XG) - 1.001)
        fz = np.clip((np.asarray(z) - ZG[0]) / 0.05, 0, len(ZG) - 1.001)
        i, j = fz.astype(int), fx.astype(int); a, b = fz - i, fx - j
        F = self.F
        return ((1 - a) * ((1 - b) * F[i, j] + b * F[i, j + 1]) + a * ((1 - b) * F[i + 1, j] + b * F[i + 1, j + 1]))

    def xe(self, z):
        return np.interp(z, ZG, self.Xe)


# ---------------------------------------------------------------- profiles and the target edge
def profile(V, T, zs, s, fn, xr=(-63.0, -52.0)):
    out = np.full(len(zs), np.nan)
    for k, z in enumerate(zs):
        p, _ = slice_pts(V, T, z)
        p = p[(p[:, 1] * s > 24.0) & (p[:, 0] > xr[0]) & (p[:, 0] < xr[1])]
        if len(p): out[k] = fn(p[:, 0])
    return out


def fill(zs, v):
    ok = np.isfinite(v)
    return np.interp(zs, zs[ok], v[ok])


def target_edge(lip_front, zs, chin_end, variant):
    """O(z) on the grid zs, and the fit record"""
    zm = P['z_m']
    ok = (zs >= zm) & (zs <= zm + 0.4) & np.isfinite(lip_front)
    L0 = float(np.interp(zm, zs[np.isfinite(lip_front)], lip_front[np.isfinite(lip_front)]))
    L1 = float(np.polyfit(zs[ok], lip_front[ok], 1)[0])
    pts = np.array([[z, x] for v in P['edge_xz'].values() for x, z in v])
    pts = pts[(pts[:, 0] >= P['fit_z'][0]) & (pts[:, 0] <= P['fit_z'][1])]
    u = pts[:, 0] - zm
    a, b = np.linalg.lstsq(np.c_[u ** 2, u ** 3], pts[:, 1] - L0 - L1 * u, rcond=None)[0]
    cub = lambda z: L0 + L1 * (z - zm) + a * (z - zm) ** 2 + b * (z - zm) ** 3
    dcub = lambda z: L1 + 2 * a * (z - zm) + 3 * b * (z - zm) ** 2
    Vb = chin_end - P['chin_tuck']
    z0, z1 = P['z_low']
    if variant == 'hard':
        k = math.tan(math.radians(P['hard_control_deg']))
        cub = lambda z: L0 + k * (z - zm); dcub = lambda z: k
    O = cub(zs)
    lo = zs < z1
    h = z1 - z0; t = np.clip((zs[lo] - z0) / h, 0, 1)
    p0, m0, p1, m1 = Vb, 0.0, cub(z1), dcub(z1) * h        # cubic Hermite into the chin end, flat at z0
    O[lo] = ((2 * t ** 3 - 3 * t ** 2 + 1) * p0 + (t ** 3 - 2 * t ** 2 + t) * m0
             + (-2 * t ** 3 + 3 * t ** 2) * p1 + (t ** 3 - t ** 2) * m1)
    if variant == 'hard':
        O[lo] = np.maximum(cub(zs[lo]), Vb)
    hi = zs >= zm
    O[hi] = lip_front[hi]
    res = pts[:, 1] - cub(pts[:, 0])
    return O, dict(L0=L0, L1=L1, a=float(a), b=float(b), chin_end=float(chin_end), Vb=float(Vb),
                   fit_rms=float(np.sqrt((res ** 2).mean())), fit_max=float(np.abs(res).max()), n=len(pts))


# ---------------------------------------------------------------- build
class Model:
    def __init__(self):
        self.o = {n: bpy.data.objects[n] for n in (SKIN, BODY, LIP, STRIP, CHIN)}
        self.V0 = {n: get_co(o) for n, o in self.o.items()}
        self.T = {}
        for n in (SKIN, BODY, LIP):
            T, M, Pi = tris(self.o[n])
            keep = in_zone(self.V0[n])[T].all(1)
            self.T[n] = (T[keep], M[keep], Pi[keep])
        self.mat0 = {}
        me = self.o[BODY].data
        self.body_mesh0 = me.copy(); self.T0_body = self.T[BODY]
        self.mat0 = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', self.mat0)
        self.graphite = [i for i, sl in enumerate(self.o[BODY].material_slots) if sl.material and sl.material.name == 'Graphite'][0]
        dg = bpy.context.evaluated_depsgraph_get()
        bvh = BVHTree.FromObject(self.o[BODY], dg)
        self.side = {s: Side(bvh, s) for s in (1, -1)}
        self.zs = np.round(np.arange(3.5, 17.51, 0.05), 3)

    def restore(self):
        old = self.o[BODY].data
        if len(old.vertices) != len(self.V0[BODY]):          # a recolor build split body faces: put the original mesh back
            name = old.name; new = self.body_mesh0.copy(); self.o[BODY].data = new
            bpy.data.meshes.remove(old); new.name = name; self.T[BODY] = self.T0_body
        for n in (SKIN, BODY, LIP, STRIP):
            set_co(self.o[n], self.V0[n])
        self.o[BODY].data.polygons.foreach_set('material_index', self.mat0); self.o[BODY].data.update()

    def build(self, variant='wrap'):
        self.restore()
        rec = {}
        zs = self.zs
        cz = smoothstep(*P['cover_z'], zs); fz = smoothstep(*P['fade_z'], zs)
        W = P['window']
        wall = np.zeros(len(self.V0[BODY])); self.E_b = {}
        for s in (1, -1):
            sd = self.side[s]; key = 'L' if s < 0 else 'R'
            Ts, _, _ = self.T[SKIN]; Tl, _, _ = self.T[LIP]
            S_e = fill(zs, profile(self.V0[SKIN], Ts, zs, s, np.max, xr=(-63.0, -56.0)))
            lf = profile(self.V0[LIP], Tl, zs, s, np.min, xr=(-60.0, -52.0))
            lr = fill(zs, profile(self.V0[LIP], Tl, zs, s, np.max, xr=(-60.0, -52.0)))
            Vc = self.V0[CHIN]; chin_end = Vc[Vc[:, 1] * s > 24.0, 0].max()
            O, fit = target_edge(lf, zs, chin_end, variant)
            Xe = sd.xe(zs)
            E_b = (O - P['body_tuck'] * cz) * (1 - fz) + Xe * fz
            dlip = (O - P['lip_tuck'] * cz - lr) * (1 - fz)
            self.E_b[s] = (zs, E_b)
            rec[key] = dict(fit=fit, O={f'{z:.1f}': round(float(np.interp(z, zs, O)), 3) for z in np.arange(8.0, 16.6, 0.5)},
                            Xe_old={f'{z:.1f}': round(float(sd.xe(z)), 3) for z in np.arange(6.0, 16.6, 1.0)})

            # skin: stretch/compress the last W mm onto O + skin_over
            V = get_co(self.o[SKIN]); V0 = self.V0[SKIN]
            m = (V0[:, 1] * s > 20.0) & in_zone(V0)
            x, y, z = V0[m, 0], V0[m, 1] * s, V0[m, 2]
            endrow = np.flatnonzero(S_e > -59.8)            # rows that cut the end cap (not the rising top edge)
            zc = np.clip(z, zs[endrow[0]], zs[endrow[-1]])
            se = np.interp(zc, zs, S_e); d = np.interp(zc, zs, O) + P['skin_over'] - se
            Ws = P['window_skin']
            xn = x + np.clip((x - (se - Ws)) / Ws, 0, 1) * d
            yn = y + sd.y(xn, z) - sd.y(x, z)
            V[m, 0] = xn; V[m, 1] = yn * s; set_co(self.o[SKIN], V)

            # body: outer skin moves, inner skin stays (return ramp), unless 'open'
            V = get_co(self.o[BODY]); V0 = self.V0[BODY]
            m = (V0[:, 1] * s > 20.0) & in_zone(V0) & (V0[:, 2] < P['fade_z'][1] + 0.3)
            x, y, z = V0[m, 0], V0[m, 1] * s, V0[m, 2]
            zb = np.maximum(z, P['body_zclamp'])            # below the chin top one x-map for all rows (no shear)
            xe = sd.xe(zb); d = (np.interp(zb, zs, E_b) - xe) * smoothstep(*P['body_flare_z'], z)   # flare behind the chin stays
            w = 1.0 - smoothstep(0.35, 0.85, sd.y(np.minimum(x, xe - 0.02), z) - y)
            if variant == 'open': w = np.ones_like(w)
            w = 1.0 - (1.0 - w) * smoothstep(*P['body_low_fade'], z)   # low down the whole shell moves (no return ramp)
            if P['body_mode'] == 'recolor' and variant != 'open': w = np.zeros_like(w)
            wall[np.flatnonzero(m)] = w
            xn = x + w * np.clip((x - (xe - W)) / W, 0, 1) * d
            yn = y + w * (sd.y(xn, zb) - sd.y(x, zb))
            V[m, 0] = xn; V[m, 1] = yn * s; set_co(self.o[BODY], V)

            # lip: lower front part under the skin end, tail sunk
            V = get_co(self.o[LIP]); V0 = self.V0[LIP]
            m = (V0[:, 1] * s > 20.0) & (V0[:, 0] < -52.0) & (V0[:, 2] < P['fade_z'][1] + 0.05)
            x, y, z = V0[m, 0], V0[m, 1] * s, V0[m, 2]
            xn = x + np.interp(z, zs, dlip)
            sink = P['lip_sink'][0] * (1 - smoothstep(P['lip_sink'][1], P['lip_sink'][2], z))
            yn = y + sd.y(xn, z) - sd.y(x, z) - sink
            V[m, 0] = xn; V[m, 1] = yn * s; set_co(self.o[LIP], V)

        if P['body_mode'] == 'recolor' and variant != 'open':
            rec['ramp_faces'] = self._cut_and_recolor()
            return rec

        # return ramp faces take the liner's material
        me = self.o[BODY].data
        dx = np.abs(get_co(self.o[BODY])[:, 0] - self.V0[BODY][:, 0])
        nv = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_total', nv)
        lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
        st = np.concatenate([[0], np.cumsum(nv)[:-1]])
        wmx = np.maximum.reduceat(wall[lv], st); wmn = np.minimum.reduceat(wall[lv], st)
        dmx = np.maximum.reduceat(dx[lv], st)
        pc = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
        behind = np.zeros(len(pc), bool)
        for s, (zs_, eb) in self.E_b.items():         # everything left behind the new opening edge
            behind |= ((pc[:, 1] * s > 24.0) & (pc[:, 0] > np.interp(pc[:, 2], zs_, eb) + 0.05)
                       & (pc[:, 0] < -54.0) & (pc[:, 2] < P['fade_z'][1]) & (pc[:, 2] > 3.5))
        ramp = (((wmx - wmn > 0.3) & (dmx > 0.05)) | behind) & (self.mat0 == self._paint_index())
        mat = self.mat0.copy(); mat[ramp] = self.graphite
        me.polygons.foreach_set('material_index', mat); me.update()
        rec['ramp_faces'] = int(ramp.sum())
        return rec

    def _cut_and_recolor(self):
        """split the body's faces exactly along the new end line E_b(z) and paint everything behind it Graphite"""
        o = self.o[BODY]; me = o.data
        bm = bmesh.new(); bm.from_mesh(me)
        z0, z1 = P['cut_z'][0], P['fade_z'][1]; step = P['cut_step']
        for s, (zs_, eb) in self.E_b.items():
            zk = np.arange(z0, z1 + 1e-6, step)
            cand = {f for f in bm.faces if all(v.co.y * s > 23.0 and -63.0 < v.co.x < -55.0 and z0 - 1 < v.co.z < z1 + 1
                                               for v in f.verts)}
            for za, zb in zip(zk[:-1], zk[1:]):
                A = Vector((float(np.interp(za, zs_, eb)), 0.0, za)); B = Vector((float(np.interp(zb, zs_, eb)), 0.0, zb))
                t = B - A; n = Vector((t.z, 0.0, -t.x)).normalized()
                cand = {f for f in cand if f.is_valid}
                geom = [f for f in cand if min(v.co.z for v in f.verts) <= zb and max(v.co.z for v in f.verts) >= za]
                if not geom: continue
                edges = list({e for f in geom for e in f.edges})
                r = bmesh.ops.bisect_plane(bm, geom=geom + edges + list({v for f in geom for v in f.verts}),
                                           dist=1e-5, plane_co=A, plane_no=n)
                cand |= {g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)}
        bm.to_mesh(me); bm.free(); me.update()
        T, M, Pi = tris(o); keep = in_zone(get_co(o))[T].all(1); self.T[BODY] = (T[keep], M[keep], Pi[keep])
        mat = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mat)
        pc = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
        behind = np.zeros(len(pc), bool)
        for s, (zs_, eb) in self.E_b.items():
            behind |= ((pc[:, 1] * s > 23.0) & (pc[:, 0] > np.interp(pc[:, 2], zs_, eb) + 1e-3)
                       & (pc[:, 0] < -54.0) & (pc[:, 2] < z1) & (pc[:, 2] > 3.5))
        ramp = behind & (mat == self._paint_index())
        mat[ramp] = self.graphite; me.polygons.foreach_set('material_index', mat); me.update()
        return int(ramp.sum())

    def _paint_index(self):
        return [i for i, sl in enumerate(self.o[BODY].material_slots) if sl.material and sl.material.name == 'Matte'][0]

    # ------------------------------------------------------------ measurements
    def edge_points(self, s, zs):
        """visible bumper end per z: skin end where the skin is, else the painted body's outer end"""
        Vs = get_co(self.o[SKIN]); Ts, _, _ = self.T[SKIN]
        Vb = get_co(self.o[BODY]); Tb, Mb, Pb = self.T[BODY]
        me = self.o[BODY].data
        mat = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mat)
        paint = mat[Pb] == self._paint_index()
        nb = tri_normals(Vb, Tb); outer = (nb[:, 1] * s > 0.3) & paint
        out = []
        for z in zs:
            p, _ = slice_pts(Vs, Ts, z); p = p[(p[:, 1] * s > 24) & (p[:, 0] > -63) & (p[:, 0] < -52)]
            if len(p) == 0:
                q, ti = slice_pts(Vb, Tb[outer], z)
                p = q[(q[:, 1] * s > 24) & (q[:, 0] > -63) & (q[:, 0] < -52)]
            if len(p): out.append(p[np.argmax(p[:, 0])])
        return np.array(out)

    def paint_end(self, s, z):
        """rearmost painted point (skin, painted outer body, lip) at height z, x < -52"""
        Vb = get_co(self.o[BODY]); Tb, Mb, Pb = self.T[BODY]
        me = self.o[BODY].data
        mat = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mat)
        nb = tri_normals(Vb, Tb); keep = (nb[:, 1] * s > 0.3) & (mat[Pb] == self._paint_index())
        xs = []
        for n, V, T in ((BODY, Vb, Tb[keep]), (SKIN, get_co(self.o[SKIN]), self.T[SKIN][0]),
                        (LIP, get_co(self.o[LIP]), self.T[LIP][0])):
            p, _ = slice_pts(V, T, z); p = p[(p[:, 1] * s > 24) & (p[:, 0] > -63) & (p[:, 0] < -54)]
            if len(p): xs.append((float(p[:, 0].max()), n))
        return max(xs)

    def measure(self):
        r = {}
        cam = load_cam('photo-front')
        e = self.edge_points(1, np.arange(8.0, 16.01, 0.1))
        uv = np.array([project(cam, p) for p in e])
        pk = np.array(P['picks_px']['photo-front'])[P['photo_front_angle_picks'][0]:P['photo_front_angle_picks'][1] + 1]
        sel = (uv[:, 1] >= pk[:, 1].min()) & (uv[:, 1] <= pk[:, 1].max())   # the photo's rows
        uv = uv[sel]
        k = np.polyfit(uv[:, 1], uv[:, 0], 1)[0]
        r['angle_deg'] = float(math.degrees(math.atan(k)))
        r['angle_pts'] = int(sel.sum())
        kp = np.polyfit(pk[:, 1], pk[:, 0], 1)[0]; r['angle_photo_deg'] = float(math.degrees(math.atan(kp)))
        gaps, src = {}, {}
        for s in (1, -1):
            g = []
            for z in np.arange(12.5, 15.01, 0.25):
                se = self.edge_points(s, [z])[0, 0]
                pe, n = self.paint_end(s, z); g.append((pe - se, n, float(z)))
            k = max(g)
            gaps['L' if s < 0 else 'R'] = float(max(0.0, k[0])); src['L' if s < 0 else 'R'] = k[1:]
        r['gap_mm'] = gaps; r['gap_at'] = src
        tb = {}
        for s in (1, -1):
            zl = np.arange(*P['tangent_below'], 0.05); el = self.edge_points(s, zl)
            Vl = get_co(self.o[LIP]); Tl = self.T[LIP][0]
            zu = np.arange(*P['tangent_above'], 0.05); eu = []
            for z in zu:
                p, _ = slice_pts(Vl, Tl, z); p = p[(p[:, 1] * s > 24) & (p[:, 0] < -52) & (p[:, 0] > -60)]
                eu.append([p[:, 0].min(), 0, z])
            eu = np.array(eu)
            a1 = math.degrees(math.atan(np.polyfit(el[:, 2], el[:, 0], 1)[0]))
            a2 = math.degrees(math.atan(np.polyfit(eu[:, 2], eu[:, 0], 1)[0]))
            tb['L' if s < 0 else 'R'] = dict(below=a1, above=a2, brk=abs(a1 - a2))
        r['tangent'] = tb
        Vst = get_co(self.o[STRIP])
        r['strip_end'] = {k: float(Vst[Vst[:, 1] * s > 20, 0].max()) for k, s in (('L', -1), ('R', 1))}
        return r


def load_cam(name):
    j = json.loads((REF / 'cameras' / (name + '.json')).read_text())
    return j


def project(j, p):
    W, H = j['width'], j['height']; f = j['lens_mm'] / (j.get('sensor_width_mm') or 36) * W
    cx = W / 2 - j['shift_x'] * max(W, H); cy = H / 2 + j['shift_y'] * max(W, H)
    q = Quaternion(j['rotation_quat_wxyz'])
    c = q.inverted() @ (Vector(p) - Vector(j['location']))
    return (cx + f * c.x / -c.z - 0.5, cy - f * c.y / -c.z - 0.5)


def topo(me):
    ne = len(me.edges); nl = len(me.loops)
    ei = np.empty(nl, np.int64); me.loops.foreach_get('edge_index', ei)
    c = np.bincount(ei, minlength=ne)
    return dict(open=int((c == 1).sum()), nonmanifold=int((c > 2).sum()), verts=len(me.vertices), faces=len(me.polygons))


def overlaps(o, centres, radius=7.0):
    me = o.data; V = get_co(o)
    pc = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
    tot = 0
    for c in centres:
        sel = np.flatnonzero(np.linalg.norm(pc - np.array(c), axis=1) < radius)
        polys = [tuple(me.polygons[i].vertices) for i in sel]
        if not polys: continue
        used = sorted({v for p in polys for v in p}); mp = {v: k for k, v in enumerate(used)}
        t = BVHTree.FromPolygons([tuple(V[v]) for v in used], [tuple(mp[v] for v in p) for p in polys], all_triangles=False)
        tot += len(t.overlap(t))
    return tot


CENTRES = [(-59.0, 26.5, 12.0), (-59.0, -26.5, 12.0)]


def moved_outside(m, tol=1e-6):
    """vertices that moved although they are outside the end zones"""
    bad = 0
    for n in (SKIN, BODY, LIP):
        V0 = m.V0[n]; d = np.linalg.norm(get_co(m.o[n])[:len(V0)] - V0, axis=1) > tol
        zone = (np.abs(V0[:, 1]) > 20) & (V0[:, 0] > -65.5) & (V0[:, 0] < -52) & (V0[:, 2] < 16.8)
        bad += int((d & ~zone).sum())
        if (d & ~zone).any(): print('OUTSIDE', n, V0[d & ~zone][:4])
    face = m.V0[SKIN][:, 0] < -65.0
    face_move = float(np.abs(get_co(m.o[SKIN])[face] - m.V0[SKIN][face]).max()) if face.any() else 0.0
    return bad, face_move


def gates(meas, base, ov, ov0, topo_ok, outside, face_move):
    G = P
    g = dict(angle=G['angle_gate_deg'][0] <= meas['angle_deg'] <= G['angle_gate_deg'][1],
             gap=max(meas['gap_mm'].values()) <= G['gap_gate_mm'],
             tangent=all(v['brk'] <= G['tangent_gate_deg'] for v in meas['tangent'].values()),
             strip=all(abs(meas['strip_end'][k] - base['strip_end'][k]) < G['strip_gate_mm'] for k in 'LR'),
             outside_zero=outside == 0 and face_move == 0.0,
             topology=topo_ok, self_intersections=ov <= ov0)
    return g


def build_main(out, variant):
    m = Model()
    rep = dict(variant=variant, gates={}, controls={})
    names = (SKIN, BODY, LIP)
    t0 = {n: topo(m.o[n].data) for n in names}
    ov0 = sum(overlaps(m.o[n], CENTRES) for n in names)
    base = m.measure(); rep['base'] = base; rep['overlaps_base'] = ov0
    fails = []

    def ctl(name, failed, **kw):
        rep['controls'][name] = dict(failed=bool(failed), **kw)
        if not failed: fails.append('control passed: ' + name)

    if variant == 'wrap':
        # controls (all must fail their gate)
        ctl('angle_base', not (P['angle_gate_deg'][0] <= base['angle_deg'] <= P['angle_gate_deg'][1]), angle=base['angle_deg'])
        ctl('gap_base', max(base['gap_mm'].values()) > P['gap_gate_mm'], gap=base['gap_mm'])
        m.build('hard'); hard = m.measure()
        ctl('tangent_hard_18deg_cut', any(v['brk'] > P['tangent_gate_deg'] for v in hard['tangent'].values()),
            tangent=hard['tangent'], angle=hard['angle_deg'])
        m.restore()
        Vs = get_co(m.o[STRIP]); Vs[Vs[:, 0] < -59.0, 0] += 0.5; set_co(m.o[STRIP], Vs)
        sh = m.measure()['strip_end']; m.restore()
        ctl('strip_shift_0p5', any(abs(sh[k] - base['strip_end'][k]) >= P['strip_gate_mm'] for k in 'LR'), strip_end=sh)
        V = get_co(m.o[SKIN]); i = int(np.argmin(V[:, 0] + 100 * (np.abs(V[:, 1]) < 26)))
        V[i, 1] += 0.05 * np.sign(V[i, 1]); set_co(m.o[SKIN], V)
        b, fm = moved_outside(m); m.restore()
        ctl('outside_move_0p05', b > 0 or fm > 0, moved=b, face_move=fm)
        V = get_co(m.o[BODY]); s = (V[:, 1] > 25.9) & (np.abs(V[:, 0] + 61.5) < 0.6) & (np.abs(V[:, 2] - 12.0) < 0.6)
        V[s, 1] -= 1.3; set_co(m.o[BODY], V)
        ovc = sum(overlaps(m.o[n], CENTRES) for n in names); m.restore()
        ctl('selfint_push_1p3', ovc > ov0, overlaps=ovc)
    rep['build'] = m.build(variant)
    meas = m.measure(); rep['result'] = meas
    t1 = {n: topo(m.o[n].data) for n in names}
    ovn = {n: overlaps(m.o[n], CENTRES) for n in names}; ov1 = sum(ovn.values()); rep['overlaps_per_object'] = ovn
    b, fm = moved_outside(m)
    rep.update(topo_before=t0, topo_after=t1, overlaps_after=ov1, moved_outside=b, face_move=fm)
    topo_ok = all(t1[n]['open'] <= t0[n]['open'] and t1[n]['nonmanifold'] <= t0[n]['nonmanifold'] for n in names)
    rep['gates'] = gates(meas, base, ov1, ov0, topo_ok, b, fm)
    if variant == 'wrap':
        fails += ['gate ' + k for k, v in rep['gates'].items() if not v]
    disp = {}
    for n in (SKIN, BODY, LIP):
        D = get_co(m.o[n])[:len(m.V0[n])] - m.V0[n]; mv = np.linalg.norm(D, axis=1) > 1e-6
        disp[n + '_V0'] = m.V0[n][mv]; disp[n + '_D'] = D[mv]
        rep[n + '_moved'] = dict(n=int(mv.sum()), max=float(np.linalg.norm(D, axis=1).max()))
    np.savez_compressed(out.replace('.blend', '_disp.npz'), **disp)
    rep['fails'] = fails
    json.dump(rep, open(out.replace('.blend', '.json'), 'w'), indent=1, default=float)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('GATES', json.dumps(rep['gates'])); print('CONTROLS', {k: v['failed'] for k, v in rep['controls'].items()})
    print('FAILS', fails)
    if fails: sys.exit(1)


# ---------------------------------------------------------------- see-through masks
def cameras():
    S = bpy.context.scene
    for mk in S.timeline_markers:
        if mk.camera: yield 'c%02d' % mk.frame, mk.camera, 1440, 893
    for f in sorted((REF / 'cameras').glob('*.json')):
        j = json.loads(f.read_text())
        d = bpy.data.cameras.new(f.stem); c = bpy.data.objects.new(f.stem, d); S.collection.objects.link(c)
        c.location = j['location']; c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Quaternion(j['rotation_quat_wxyz'])
        d.type = j['type']
        if d.type == 'PERSP': d.lens = j['lens_mm']
        else: d.ortho_scale = j['ortho_scale']
        for k in ('sensor_fit', 'shift_x', 'shift_y'):
            if j.get(k) is not None: setattr(d, k, j[k])
        d.sensor_width = j.get('sensor_width_mm') or 36; d.clip_start = 10; d.clip_end = 2000
        yield f.stem, c, j['width'], j['height']


def masks_main(out):
    from bpy_extras.object_utils import world_to_camera_view
    S = bpy.context.scene
    S.render.film_transparent = True; S.display.render_aa = 'OFF'
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
    S.render.resolution_percentage = 100
    box = [(x, s * y, z) for x in (-64.0, -54.0) for y in (21.0, 28.5) for z in (4.0, 18.0) for s in (1, -1)]
    res = {}
    scratch = Path(out).with_suffix('')
    for name, cam, W, H in list(cameras()):
        S.camera = cam; S.render.resolution_x = W; S.render.resolution_y = H
        bpy.context.view_layer.update()
        for side in (1, -1):
            pts = [world_to_camera_view(S, cam, Vector(p)) for p in box if p[1] * side > 0]
            if any(p.z <= 0 for p in pts): continue
            u0, u1 = max(0, min(p.x for p in pts)), min(1, max(p.x for p in pts))
            v0, v1 = max(0, min(p.y for p in pts)), min(1, max(p.y for p in pts))
            if u1 - u0 < 0.005 or v1 - v0 < 0.005: continue
            S.render.use_border = True; S.render.use_crop_to_border = True
            S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = u0, u1, v0, v1
            fp = str(scratch) + f'_{name}_{side:+d}.png'
            S.frame_set(int(name[1:]) if name[0] == 'c' and name[1:].isdigit() else 1)
            if not (name[0] == 'c' and name[1:].isdigit()):
                for mk in list(S.timeline_markers): mk.camera = None
            S.camera = cam
            S.render.filepath = fp; bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(fp); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a)
            a = a.reshape(im.size[1], im.size[0], 4)[:, :, 3]; bpy.data.images.remove(im)
            res[f'{name}_{side:+d}'] = a < 0.5
            Path(fp).unlink()
    np.savez_compressed(out, **res)
    print('MASKS', len(res))


def _grow(seed, allowed):
    """4-connected flood of seed inside allowed"""
    r = seed & allowed
    while True:
        g = r.copy()
        g[1:] |= r[:-1]; g[:-1] |= r[1:]; g[:, 1:] |= r[:, :-1]; g[:, :-1] |= r[:, 1:]
        g &= allowed
        if (g == r).all(): return r
        r = g


def seethrough_main(a, b, out):
    """new background per view, split into holes (not connected to the old background: see-through)
    and silhouette shift (connected to the old background: an outline moved inward)"""
    A, B = np.load(a), np.load(b)
    rep = {}
    for k in A.files:
        x, y = A[k], B[k]
        if x.shape != y.shape:
            rep[k] = dict(error='shape'); continue
        add = y & ~x
        holes = add & ~_grow(x, y)
        rep[k] = dict(base_bg=int(x.sum()), new_bg=int(y.sum()), added=int(add.sum()), removed=int((x & ~y).sum()),
                      holes=int(holes.sum()), silhouette=int((add & ~holes).sum()))
    tot = sum(v.get('added', 0) for v in rep.values()); hol = sum(v.get('holes', 0) for v in rep.values())
    json.dump(dict(per_view=rep, added_total=tot, holes_total=hol, silhouette_total=tot - hol), open(out, 'w'), indent=1)
    print('SEETHROUGH added', tot, 'holes', hol, 'silhouette', tot - hol)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'build': build_main(a[1], a[2] if len(a) > 2 else 'wrap')
    elif a[0] == 'masks': masks_main(a[1])
    elif a[0] == 'seethrough': seethrough_main(a[1], a[2], a[3])
    else: raise SystemExit('unknown command ' + a[0])


if __name__ == '__main__':
    main()
