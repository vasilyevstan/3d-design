"""Windscreen surround, far-pillar follow-up to windscreen2.py (R48 W1 v3). Runs on a file that already has windscreen2 applied.

    Blender -b BASE.blend --python-exit-code 1 -P windscreen3.py -- build OUT.blend [uneven]

Seen across the car, the far pillar seal read 1.2-1.8 mm against 0.80-0.96 mm on the near one. Two things made it wide:
the pillar's inboard wall (the steep body face from the glass edge to the crown, facing the glass) was in the seal paint,
and the seal tube of 'front surround' stood 0.7-1.2 mm proud, so its glass-facing side showed full height.
1. Wall. Body 'Seal' faces on the pillars that face the glass (n . outward < WALL_N) and stand above the local tube foot
   become body paint ('Matte'), cut on that level. Towards the top corner and the foot the level rises by WALL_LIFT so
   no paint shows under the tube. From the near side these faces are back-facing.
2. Tube. Along the pillars its height above its own foot is scaled by TUBE_K, faded out over RAMP mm before the top
   corner and the foot. A vertex never drops closer than CLEAR to the body, tub or return face below it (no crossings).
3. Crown. The lower tube shows less over the near crown, so the seal paint on outboard-facing crown faces grows by
   LAND_DW (same fade), which keeps the near band where it was.
4. Seal tube. Its 'Seal' faces get 'Seal tube', a darker matt copy, so the lit tube reads no lighter than the strip.
A re-run on a built file is a no-op (guarded by the body property 'w3_applied'). Colours are assigned by material name.
'uneven' is the must-lose control: the wall is repainted on the upper half of each pillar only, so the far band steps
from narrow to wide halfway down.
"""
import os, sys, json
import numpy as np
import bpy, bmesh
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import windscreen2 as W  # noqa: E402  (outline, Field, level_cut, slot, in_box)

WALL_N = -0.5        # face normal . outward in-plane direction: below this the face looks at the glass
WALL_H = 0.0         # height above the local tube foot (mm) where the painted wall starts
WALL_LIFT = 0.5      # towards the top corner and foot the painted wall starts this much higher (no green under the tube)
NV_MAX = 0.5         # pillars only: outline normal up-the-glass component below this (corners ramp into the header)
TUBE_K = 0.65        # pillar tube: height above its own foot scaled by this (stood 0.7-1.2 mm proud, read wide across the car)
RAMP, RAMP_TOP, RAMP_BOT = 2.0, 0.5, 2.5   # mm along the pillar: tube lowering and crown seal fade out before the corner and foot
CLEAR = 0.03         # mm kept between a lowered tube vertex and the face below it
TUBE_R = 0.35        # plan radius (mm) for the local tube foot
TUBE = 'Seal tube'
LAND_DW = 0.06       # near side: the lowered tube shows less over the crown, so the seal paint on the outboard crown grows by this
LAND_N = 0.3         # ... on faces looking outboard (n . outward > LAND_N), which the far side does not see
TUBE_RGB = (0.0022, 0.0025, 0.0032)


def tube_material():
    m = bpy.data.materials.get(TUBE) or bpy.data.materials.new(TUBE)
    m.diffuse_color = (*TUBE_RGB, 1.0); m.roughness = 1.0; m.metallic = 0.0; m.specular_intensity = 0.0
    return m


class TubeFoot:
    """Local foot of the seal tube: lowest height above the glass edge (rel) of 'front surround' vertices within TUBE_R
    in plan. The wall is painted only above it, so nothing green shows in the gap under the tube from low cameras."""
    def __init__(self, F):
        P = W.world_co(bpy.data.objects['front surround'])
        P = P[W.in_box(P, *W.BOX)]
        X2, _ = W.to2(P)
        self.rel = F.query(P)[1]
        self.kd = KDTree(len(X2))
        for i, x in enumerate(X2):
            self.kd.insert((x[0], x[1], 0.0), i)
        self.kd.balance()

    def __call__(self, X3):
        X2, _ = W.to2(np.atleast_2d(X3))
        out = np.full(len(X2), np.inf)
        for k, x in enumerate(X2):
            hits = self.kd.find_range((x[0], x[1], 0.0), TUBE_R)
            if hits:
                out[k] = min(self.rel[i] for _, i, _ in hits)
        return out


def pillar_weight(F, idx):
    """1 along the pillar, ramped to 0 over RAMP mm (in the glass plane) before the top corner and the pillar foot."""
    pil = np.abs(F.Nn[:, 1]) < 0.45
    vt, vb = F.Q[pil, 1].max(), F.Q[pil, 1].min()
    v = F.Q[idx, 1]
    w = np.clip((vt - RAMP_TOP - v) / RAMP, 0, 1) * np.clip((v - vb - RAMP_BOT) / RAMP, 0, 1)
    return w * pil[idx]


def neighbours_bvh():
    V, Fs, n0 = [], [], 0
    for nm in ('body', 'tub', 'win_return'):
        P = W.world_co(bpy.data.objects[nm])
        for p in bpy.data.objects[nm].data.polygons:
            c = P[list(p.vertices)].mean(0)
            if W.in_box(c[None], *W.BOX)[0]:
                Fs.append([n0 + i for i in p.vertices])
        V.append(P); n0 += len(P)
    return BVHTree.FromPolygons([tuple(v) for v in np.vstack(V)], Fs, epsilon=0.0)


def lower_tube(o, F, foot):
    """Pillar part of the tube: height above its local foot scaled by TUBE_K, ramped to 1 into the header and base.
    Guarded by a custom property so a re-run does not compound."""
    if o.get('w3_tube_k'):
        return 0
    M = W.wmat(o); Mi = np.linalg.inv(M)
    P = W.world_co(o)
    ok = np.where(W.in_box(P, *W.BOX))[0]
    _, rel, idx = F.query(P[ok])
    tb = foot(P[ok])
    s = 1 - (1 - TUBE_K) * pillar_weight(F, idx)
    dh = np.where(np.isfinite(tb) & (rel > tb), (rel - tb) * (1 - s), 0.0)
    # never into the neighbours: a vertex stops CLEAR short of the first body/tub/return face below it
    bvh = neighbours_bvh()
    dn = tuple(-W.N)
    for k in np.where(dh > 1e-6)[0]:
        hit = bvh.ray_cast(tuple(P[ok[k]]), dn, float(dh[k]) + CLEAR)
        if hit[0] is not None:
            dh[k] = max(0.0, min(dh[k], hit[3] - CLEAR))
    P2 = P.copy(); P2[ok] -= dh[:, None] * W.N[None]
    loc = P2 @ Mi[:3, :3].T + Mi[:3, 3]
    o.data.vertices.foreach_set('co', loc.ravel()); o.data.update()
    o['w3_tube_k'] = TUBE_K
    return int((dh > 1e-6).sum())


def pillar_wall(o, F, foot, uneven=False):
    M = W.wmat(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    mats = [s.material.name if s.material else '' for s in o.material_slots]
    if W.SEAL not in mats:
        bm.free(); return 0
    k_seal = mats.index(W.SEAL)
    vmin, vmax = F.Q[:, 1].min(), F.Q[:, 1].max()

    def pick():
        fs = [f for f in bm.faces if f.material_index == k_seal]
        if not fs:
            return [], None
        fc = np.array([f.calc_center_median() for f in fs]) @ M[:3, :3].T + M[:3, 3]
        ok = W.in_box(fc, *W.BOX)
        fs = [f for f, k in zip(fs, ok) if k]; fc = fc[ok]
        if not fs:
            return [], None
        d, rel, idx = F.query(fc)
        fn = np.array([f.normal for f in fs]) @ M[:3, :3].T
        fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
        eout = np.outer(F.Nn[idx, 0], W.U) + np.outer(F.Nn[idx, 1], W.V)
        sel = (F.base[idx] <= 0.5) & (F.Nn[idx, 1] < NV_MAX) & ((fn * eout).sum(1) < WALL_N) & (d >= 0) & (d < F.w[idx])
        if uneven:
            sel &= (F.Q[idx, 1] - vmin) / (vmax - vmin) > 0.5
        return [f for f, s in zip(fs, sel) if s], rel

    faces, _ = pick()
    cache = {}

    def rel_of(v):
        if v not in cache:
            p = np.array(M[:3, :3] @ np.array(v.co) + M[:3, 3])
            _, r, i = F.query(p[None])
            cache[v] = r[0] - min(foot(p)[0], 1e3) - WALL_LIFT * (1 - pillar_weight(F, i)[0])
        return cache[v]
    W.level_cut(bm, faces, rel_of, WALL_H)
    bm.faces.ensure_lookup_table()
    faces, rel = pick()
    k_m = W.slot(o, 'Matte')
    changed = 0
    if faces:
        fc = np.array([f.calc_center_median() for f in faces]) @ M[:3, :3].T + M[:3, 3]
        _, rel, idx = F.query(fc)
        rel = rel - foot(fc) - WALL_LIFT * (1 - pillar_weight(F, idx))
        for f, r in zip(faces, rel):
            if r > WALL_H:
                f.material_index = k_m; changed += 1
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return changed


def widen(o, F):
    """Body 'Matte' faces on the pillar crown just outboard of the seal (w <= d < w + LAND_DW) that look outboard
    become 'Seal', cut on d = w + LAND_DW (ramped to 0 into the header and base)."""
    M = W.wmat(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    mats = [s.material.name if s.material else '' for s in o.material_slots]
    if 'Matte' not in mats or W.SEAL not in mats:
        bm.free(); return 0
    k_m, k_s = mats.index('Matte'), mats.index(W.SEAL)

    def lim(idx):
        return F.w[idx] + LAND_DW * pillar_weight(F, idx)

    def pick():
        fs = [f for f in bm.faces if f.material_index == k_m]
        fc = np.array([f.calc_center_median() for f in fs]) @ M[:3, :3].T + M[:3, 3]
        ok = W.in_box(fc, *W.BOX)
        fs = [f for f, k in zip(fs, ok) if k]; fc = fc[ok]
        d, rel, idx = F.query(fc)
        fn = np.array([f.normal for f in fs]) @ M[:3, :3].T
        fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
        eout = np.outer(F.Nn[idx, 0], W.U) + np.outer(F.Nn[idx, 1], W.V)
        sel = (F.base[idx] <= 0.5) & ~F.nb[idx] & (pillar_weight(F, idx) > 0) & ((fn * eout).sum(1) > LAND_N) \
            & (d >= F.w[idx] - 0.05) & (d < lim(idx)) & (rel > -W.T_RET)
        return [f for f, k in zip(fs, sel) if k], d, idx
    faces, _, _ = pick()
    cache = {}

    def dv(v):
        if v not in cache:
            p = np.array(M[:3, :3] @ np.array(v.co) + M[:3, 3])[None]
            d, _, idx = F.query(p)
            cache[v] = d[0] - lim(idx)[0]
        return cache[v]
    W.level_cut(bm, faces, dv, 0.0)
    bm.faces.ensure_lookup_table()
    faces, d, idx = pick()
    n = 0
    if faces:
        fc = np.array([f.calc_center_median() for f in faces]) @ M[:3, :3].T + M[:3, 3]
        d, _, idx = F.query(fc)
        for f, dd, l in zip(faces, d, lim(idx)):
            if dd < l:
                f.material_index = k_s; n += 1
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return n


def seal_tube(o):
    mats = [s.material.name if s.material else '' for s in o.material_slots]
    if W.SEAL not in mats:
        return 0
    k_seal = mats.index(W.SEAL); k_t = W.slot(o, TUBE)
    mi = np.zeros(len(o.data.polygons), int); o.data.polygons.foreach_get('material_index', mi)
    hit = mi == k_seal
    mi[hit] = k_t
    o.data.polygons.foreach_set('material_index', mi); o.data.update()
    return int(hit.sum())


def build(out, uneven=False):
    if bpy.data.objects['body'].get('w3_applied'):  # published file already has it: a re-run is a no-op
        bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
        json.dump(dict(already_applied=True), open(out + '.json', 'w'), indent=1)
        print('BUILD_OK already applied'); return
    cen, Q, Nn, info = W.outline()
    F = W.Field(cen, Q, Nn, info['Q3'])
    tube_material()
    log = dict(outline_pts=int(len(Q)), uneven=uneven)
    foot = TubeFoot(F)
    log['body_wall'] = pillar_wall(bpy.data.objects['body'], F, foot, uneven)
    log['crown_seal'] = widen(bpy.data.objects['body'], F)
    log['tube_lowered_verts'] = lower_tube(bpy.data.objects['front surround'], F, foot)
    log['tube'] = seal_tube(bpy.data.objects['front surround'])
    bpy.data.objects['body']['w3_applied'] = 1
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    json.dump(log, open(out + '.json', 'w'), indent=1)
    print('BUILD_OK', log)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    if argv[0] == 'build':
        build(argv[1], uneven=len(argv) > 2 and argv[2] == 'uneven')
