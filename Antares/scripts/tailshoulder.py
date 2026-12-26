"""R51-04 tail corner: the boot-lid/quarter shut seam (`seam` v1, `seam2` v2); crisp the shoulder ridge (`ridge`, dropped).

The body already carries the shut groove along each side of the boot lid (top run at |y| 20.9 -> 19.8 over x 49-69,
the turn over the spoiler roll, the vertical run on the rear face at |y| ~19.9 down to z ~27.5 above the lamps). It is
0.22-0.27 mm wide but only 0.04-0.07 mm deep and renders as a pale hairline; the owner's photographs show a crisp dark
line. `seam` keeps the path and the width and only deepens it (to target_mm, constant floor offset): trench
vertices inside the lip fence move inward along the seam normal; the trench (floor, walls, lip rim) takes the dark
paint so the seam reads as one dark line in the flat Workbench shading (no painted face reaches past paint_u_max
from the centreline); the rear-face run continues 0.4 mm to the lamp surround, where the base groove ends. The
see-through gate fails on any new background pixel except a 1 px outline shift where the change forms the outline
(touching base background and within outline_px of a projected moved vertex). See agents/ref/tailshoulder.json.

`ridge` is dropped: measured across the ridge, the shoulder at x 52-64 is already R 0.8-1.4 mm (x = 62: 0.90 mm),
the catalogue zone |y| 17-23 is near-flat deck, and the soft roll at x 66-70 is the spoiler turn (tailshoulder.json
"premise"). `measure` re-measures the x = 62 shoulder radius for every file.

`seam2` (v2; v1 read as a heavy black stripe with stepped edges at 1:1): the same trench, unpainted, with the
flipped slivers fixed, plus a separate swept insert `seam_core` seated in it and built from the smoothed path, so its
edges are smooth curves independent of the body triangulation: a body-paint overlay (covers the lip) on a quadratic
deck reference fitted outside the trench, a shallow bevel grading into a narrow Shadow slot (half-width hw, about half
v1's dark width, tapering to floor_hw so no floor glint shows at the elbow). Its gates (`measure` profiles the core at every path sample in the shaded close-ups and at the photo
cameras): core edge straightness, core width + wobble, continuity (gaps, flecks) at the four 1:1 close-ups, and
legibility + dashes at photo-rear-left/right and c09. The insert is the one allowed new object: inside the zone box,
closed, no self-intersection and no overlap with any nearby object.

    Blender -b BASE.blend --python-exit-code 1 -P tailshoulder.py -- seed            (writes stations into the json)
    Blender -b BASE.blend --python-exit-code 1 -P tailshoulder.py -- build OUT.blend <seam|seam2|ridge|cand|ctl_...>
    Blender -b X.blend    --python-exit-code 1 -P tailshoulder.py -- measure OUT.json
    python3 tailshoulder.py compare BASE.json X.json OUT.gates.json

cand = seam2 (the ridge is dropped). v2 controls: ctl_twin2 (seam2 + twin hairlines, must fail the side lobes), ctl_gap
(slot repainted body colour in short gaps, must fail continuity), ctl_gouge2 (seam2 with the trench driven to 0.8 mm,
must fail depth); `seam` (v1) must fail straightness and width. v1 controls: ctl_gouge = the same groove driven to 0.8 mm, must fail the depth gate;
ctl_twin = the seam plus two dark hairlines either side, must fail the luma side-lobe gate; ctl_break = roof dip (shrinks the
silhouette), a hole through the boot deck and a groove span pushed through the inner skin, must fail the static, manifold,
intersection and see-through gates. `measure` writes OUT.json and, beside it, OUT.co.npy (body vertices),
OUT.<cam>.bg.npy (background masks) and OUT.<closeup>.png (shaded 1:1 close-ups).
"""
import hashlib, json, math, os, sys
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / 'agents' / 'ref'
CFG_PATH = REF / 'tailshoulder.json'
CFG = json.loads(CFG_PATH.read_text())
G = CFG['gates']; SM = CFG['seam']; S2 = CFG['seam2']


def V(*a):
    from mathutils import Vector
    return Vector(a)


def body_bvh():
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromObject(bpy.data.objects[CFG['body']], bpy.context.evaluated_depsgraph_get())


# ---------------------------------------------------------------- seam section and probes
def section(bvh, side):
    """Outer (x, z) section of the deck, spoiler turn and rear face at y = side*section.y, resampled by arc length;
    returns points P (n,2) and outward normals N (n,2)."""
    import numpy as np
    sc = CFG['section']; y = side * sc['y']; pts = []
    x0, x1, dx = sc['top_x']
    for x in np.arange(x0, x1, dx):
        h = bvh.ray_cast(V(x, y, 60), V(0, 0, -1))
        if h[0] is not None:
            pts.append((h[0].x, h[0].z))
    ox, oz = sc['origin_xz']; a0, a1, da = sc['angles_deg']
    for a in np.radians(np.arange(a0, a1 + 1e-9, da)):
        d = V(math.sin(a), 0, math.cos(a))
        h = bvh.ray_cast(V(ox, y, oz) + d * 20, -d)
        if h[0] is not None and (h[0].x >= x1 or a > 0.2):
            pts.append((h[0].x, h[0].z))
    P = np.array(pts)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    keep = np.r_[True, np.diff(s) > 1e-4]; P, s = P[keep], s[keep]
    t = np.arange(0, s[-1], sc['step'])
    P = np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.c_[-T[:, 1], T[:, 0]]  # outward: up on the deck, rearward on the rear face
    return P, N


def probe(bvh, p, n, side, yc, half=None, step=None):
    """Rays along -n from 3 mm outside (p, n in the x-z plane) at y = side*(yc + u); returns u, h (height above the
    origin plane minus 3, i.e. outward offset of the surface relative to p)."""
    import numpy as np
    half = half or G['probe_half']; step = step or G['probe_step']
    u = np.arange(-half, half + 1e-9, step); h = np.full(len(u), np.nan)
    d = V(-n[0], 0, -n[1])
    for i, uu in enumerate(u):
        o = V(p[0] + 3 * n[0], side * (yc + uu), p[1] + 3 * n[1])
        hit = bvh.ray_cast(o, d, 6)
        if hit[0] is not None:
            h[i] = 3 - hit[3]
    return u, h


def groove(u, h):
    """Depth below the line fitted to the two lips (|u - uc| in lip), centre uc = deepest point, half-depth width."""
    import numpy as np
    lo, hi = SM['lip']
    ok = ~np.isnan(h)
    if ok.sum() < len(h) * 0.9:
        return None
    # first pass: centre = min of residual to a line through the window ends
    p = np.polyfit(u[ok], h[ok], 1); r = np.polyval(p, u) - h
    core = np.abs(u) <= G['probe_half'] - hi
    def mid(r, i0):  # the floor is flat: centre = middle of the contiguous half-depth run round the deepest sample
        i, j, thr = i0, i0, r[i0] / 2
        while i > 0 and r[i - 1] >= thr: i -= 1
        while j < len(r) - 1 and r[j + 1] >= thr: j += 1
        return i, j
    i0 = np.where(core)[0][np.nanargmax(r[core])]; i, j = mid(np.nan_to_num(r, nan=-1), i0)
    uc = (u[i] + u[j]) / 2
    m = ok & (np.abs(u - uc) >= lo) & (np.abs(u - uc) <= hi)
    if m.sum() < 6:
        return None
    r = np.nan_to_num(lip_ref(u[m], h[m], uc, u) - h, nan=-1)
    inner = np.abs(u - uc) < lo
    i0 = np.where(inner)[0][np.argmax(r[inner])]; dep = float(r[i0]); i, j = mid(r, i0)
    return {'uc': float((u[i] + u[j]) / 2), 'depth': dep, 'width': float(u[j] - u[i])}


def lip_ref(ul, hl, uc, u):
    """Reference surface over the groove: a line fitted to each lip, the lower of the two at u (where the boot-lid
    side carries the spoiler turn the lips differ in height; depth is read below the lower lip)."""
    import numpy as np
    a, b = ul < uc, ul > uc
    if a.sum() < 3 or b.sum() < 3:
        return np.polyval(np.polyfit(ul, hl, 1), u)
    return np.minimum(np.polyval(np.polyfit(ul[a], hl[a], 1), u), np.polyval(np.polyfit(ul[b], hl[b], 1), u))


def seed():
    """Stations along the seam on the base: section point, normal, groove centre |y| and base depth."""
    import numpy as np
    bvh = body_bvh(); out = []
    for side in SM['sides']:
        P, N = section(bvh, side)
        rows = []
        for p, n in zip(P, N):
            if p[0] < SM['x_min'] or p[1] < SM['z_min']:
                continue
            lo, hi = SM['y_band']; best = None
            for c in np.arange(lo + 0.5, hi - 0.45, 0.25):  # coarse scan of the band, keep the deepest
                g = groove(*probe(bvh, p, n, side, c, half=0.6, step=0.01))
                if g and (best is None or g['depth'] > best[1]['depth']):
                    best = (c, g)
            if best is not None:
                rows.append((p, n, best[0] + best[1]['uc']))
        # the section at y = section.y is the quarter, not the seam: move every station onto the groove floor itself
        # (rays at the groove centre), resample by arc length, take normals from the floor curve, re-probe; twice
        P = np.array([r[0] for r in rows]); N = np.array([r[1] for r in rows]); C = np.array([r[2] for r in rows])
        for _ in range(3):
            F = []
            for p, n, c in zip(P, N, C):
                h = bvh.ray_cast(V(p[0] + 3 * n[0], side * c, p[1] + 3 * n[1]), V(-n[0], 0, -n[1]), 6)
                F.append((h[0].x, h[0].z) if h[0] is not None else (np.nan, np.nan))
            F = np.array(F); ok = ~np.isnan(F[:, 0]); F, C = F[ok], C[ok]
            s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(F, axis=0).T))]
            t = np.arange(0, s_[-1] + 1e-9, CFG['section']['step'])
            P = np.c_[np.interp(t, s_, F[:, 0]), np.interp(t, s_, F[:, 1])]; C = np.interp(t, s_, C)
            T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
            N = np.c_[-T[:, 1], T[:, 0]]
            G_ = [groove(*probe(bvh, p, n, side, c)) for p, n, c in zip(P, N, C)]
            C = np.array([c + (g['uc'] if g else 0) for c, g in zip(C, G_)])
        for p, n, c, g in zip(P, N, C, G_):
            if g is None:
                continue
            out.append({'side': side, 'x': round(float(p[0]), 4), 'z': round(float(p[1]), 4),
                        'nx': round(float(n[0]), 5), 'nz': round(float(n[1]), 5), 'yc': round(float(c), 4),
                        'base_depth': round(g['depth'], 4), 'base_width': round(g['width'], 3)})
    CFG['stations'] = out
    CFG_PATH.write_text(json.dumps(CFG, indent=1))
    for s in out:
        print('ST %+d x %.2f z %.2f n (%.2f,%.2f) yc %.3f depth %.3f width %.3f' % (s['side'], s['x'], s['z'], s['nx'], s['nz'], s['yc'], s['base_depth'], s['base_width']))
    print('seeded', len(out), 'stations')


def stations(side):
    import numpy as np
    st = [s for s in CFG['stations'] if s['side'] == side]
    return (np.array([[s['x'], s['z']] for s in st]), np.array([[s['nx'], s['nz']] for s in st]),
            np.array([s['yc'] for s in st]), np.array([s['base_depth'] for s in st]))


# ---------------------------------------------------------------- build
def polyline(side):
    """Dense seam polyline in x-z for one side: points, unit normals, groove centre |y|, base depth smoothed along s,
    and the target depth with end tapers."""
    import numpy as np
    P0, N0, Y0, B0 = stations(side)
    # Catmull-Rom densify (0.25 mm stations are coarse against the R~0.5 mm spoiler turn)
    m = SM.get('densify', 1); Pe = np.r_[[2 * P0[0] - P0[1]], P0, [2 * P0[-1] - P0[-2]]]
    tt = np.arange(m) / m; Px = []
    for j in range(len(P0) - 1):
        a, b, c, d = Pe[j:j + 4]
        for t in tt:
            Px.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    Px = np.array(Px + [P0[-1]]); f = np.r_[np.arange(len(P0) - 1).repeat(m) + np.tile(tt, len(P0) - 1), len(P0) - 1]
    j = np.minimum(f.astype(int), len(P0) - 2); u = (f - j)[:, None]
    Nx = N0[j] * (1 - u) + N0[j + 1] * u
    Yc = Y0[j] * (1 - u[:, 0]) + Y0[j + 1] * u[:, 0]; Bd = B0[j] * (1 - u[:, 0]) + B0[j + 1] * u[:, 0]
    # normals from the curve tangent, oriented like the seeded ones
    T = np.gradient(Px, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    Nt = np.c_[-T[:, 1], T[:, 0]]; Nt *= np.sign((Nt * Nx).sum(1))[:, None]
    Nx = Nt
    ext = SM.get('rear_extend_mm', 0)
    if ext:  # the base groove runs on past the last station to the lamp seat: continue it along the end tangent
        k = np.arange(1, m + 1) / m * ext
        Px = np.r_[Px, Px[-1] + k[:, None] * T[-1]]; Nx = np.r_[Nx, np.repeat(Nx[-1:], m, 0)]
        Yc = np.r_[Yc, np.repeat(Yc[-1], m)]; Bd = np.r_[Bd, np.repeat(Bd[-1], m)]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(Px, axis=0).T))]
    w = SM['smooth_radius']
    Bs = np.array([Bd[np.abs(s - t) <= w / 2].mean() for t in s])
    tf, tr = SM['end_taper']
    ramp = np.clip(np.minimum((s - s[0]) / tf, (s[-1] - s) / tr), 0, 1); ramp = ramp * ramp * (3 - 2 * ramp)
    return Px, Nx, Yc, Bs, s, ramp


def project(Px, Nx, p):
    """Nearest point on the polyline to p (x-z): segment index, fraction, interpolated unit normal, distance."""
    import numpy as np
    A, B = Px[:-1], Px[1:]; AB = B - A
    t = np.clip(((p - A) * AB).sum(1) / (AB * AB).sum(1), 0, 1)
    Q = A + t[:, None] * AB; dist = np.linalg.norm(Q - p, axis=1); i = int(dist.argmin())
    n = Nx[i] * (1 - t[i]) + Nx[i + 1] * t[i]
    return i, float(t[i]), n / np.linalg.norm(n), float(dist[i])


def deepen(target, twin=None):
    import numpy as np
    o = bpy.data.objects[CFG['body']]; me = o.data
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    bvh = body_bvh(); new = co.copy(); moved = 0; depth_new = {}; uoff = {}
    for side in SM['sides']:
        Px, Nx, Yc, Bs, S_, ramp = polyline(side)
        ay = side * co[:, 1]
        cand = np.where((ay > SM['y_band'][0]) & (ay < SM['y_band'][1]) & (co[:, 0] >= SM['x_min']) &
                        (co[:, 2] >= SM['z_min']) & (co[:, 0] < Px[:, 0].max() + 1) & (co[:, 2] < Px[:, 1].max() + 1))[0]
        rows = []
        for vi in cand:
            v = co[vi]; p = np.array([v[0], v[2]])
            i, t, n, dist = project(Px, Nx, p)
            if dist > 1.0:
                continue
            c = Yc[i] * (1 - t) + Yc[i + 1] * t
            if abs(ay[vi] - c) >= SM['move_half']:
                continue
            uoff[int(vi)] = min(uoff.get(int(vi), 9.0), abs(ay[vi] - c))
            hit = bvh.ray_cast(V(p[0] + 3 * n[0], v[1], p[1] + 3 * n[1]), V(-n[0], 0, -n[1]), 6)
            if hit[0] is None or abs(3 - hit[3]) > SM['skin_max']:  # inner skin or hidden
                continue
            # height above the floor polyline (stations sit on the seeded groove floor); a per-vertex lip fit is
            # too noisy at the spoiler turn, where the two lips differ in height
            Q = Px[i] * (1 - t) + Px[i + 1] * t; e = float((p - Q) @ n)
            bs = Bs[i] * (1 - t) + Bs[i + 1] * t; rp = ramp[i] * (1 - t) + ramp[i + 1] * t
            d = bs - e
            r0, r1 = SM['r_band']; r = min(max((r1 - e / max(bs, SM['min_peak'])) / (r1 - r0), 0.0), 1.0)
            # lateral fence: the quarter falls away below floor height at the tail corner, so outside the
            # trench (|u| > u_fence) nothing moves however low it sits
            a0, a1 = SM['u_fence']; q = min(max((a1 - abs(ay[vi] - c)) / (a1 - a0), 0.0), 1.0)
            # inside the lateral core every vertex moves, so the trench edge follows the lip rows and not the
            # base groove's own 0.02 mm wobble in where its wall-top row sits
            c0, c1 = SM['u_core']; cq = min(max((c1 - abs(ay[vi] - c)) / (c1 - c0), 0.0), 1.0)
            r = max(r * r * (3 - 2 * r), cq * cq * (3 - 2 * cq))
            w = r * q * q * (3 - 2 * q)
            k = (target - bs) * rp * w
            rows.append((vi, w, k, n))
        if not rows:
            raise SystemExit(f'side {side}: no groove vertices')
        idx = np.array([r[0] for r in rows]); d = np.array([r[1] for r in rows]); k = np.array([r[2] for r in rows])
        nn = np.array([r[3] for r in rows])
        disp = k
        new[idx, 0] -= nn[:, 0] * disp; new[idx, 2] -= nn[:, 1] * disp
        moved += len(idx)
        for vi, wv in zip(idx, d):
            depth_new[int(vi)] = float(wv)  # trench weight (floor 1, lip 0), also inside the end tapers
        if os.environ.get('SEAM_DUMP'):
            np.savez(os.environ['SEAM_DUMP'] + f'{side:+d}.npz', idx=idx, co=co[idx], d=d, k=k, n=nn)
        print(f'side {side:+d}: {len(idx)} groove vertices, base depth (smoothed) {Bs.min():.3f}..{Bs.max():.3f}, '
              f'max move {disp.max():.3f} mm')
    me.vertices.foreach_set('co', new.ravel()); me.update()
    if SM.get('paint') or twin:
        paint(o, co, depth_new, twin, uoff)
    return moved


def slot(o, name):
    for i, s in enumerate(o.material_slots):
        if s.material and s.material.name == name:
            return i
    raise SystemExit(f'{o.name}: no material slot {name}')


def paint(o, co, depth_new, twin, uoff):
    import numpy as np
    me = o.data
    mi = np.zeros(len(me.polygons), dtype=np.int32); me.polygons.foreach_get('material_index', mi)
    ls = np.zeros(len(me.polygons), dtype=np.int64); me.polygons.foreach_get('loop_start', ls)
    lv = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv)
    cnt_ = np.diff(np.r_[ls, len(lv)])
    pmean = lambda a: np.add.reduceat(a[lv], ls, axis=0) / (cnt_[:, None] if a.ndim > 1 else cnt_)
    if SM.get('paint'):
        # trench vertices: trench weight >= paint_min_w (independent of the end ramp, so the dark line runs on
        # through the end tapers to the groove ends)
        tw = np.zeros(len(co))
        for k_, v_ in depth_new.items():
            tw[k_] = v_
        mv = tw >= SM['paint_min_w']
        # the rim is the unmoved vertex chain bordering the trench (the lip): faces made only of trench and rim
        # vertices are painted, so the paint edge runs along the lip chain and not one triangle row beyond it
        ev = np.zeros(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
        e2 = ev[mv[ev[:, 0]] != mv[ev[:, 1]]]
        rim = np.zeros(len(co), bool); rim[e2.ravel()] = True; rim &= ~mv
        ok = (mv | rim)[lv].astype(np.int8)
        sel = (np.minimum.reduceat(ok, ls) > 0) & (np.maximum.reduceat(mv[lv].astype(np.int8), ls) > 0)
        # close the slivers along the lip whose vertices all belong to painted wall faces
        inv = np.zeros(len(co), bool); inv[lv[np.repeat(sel, cnt_)]] = True
        sel |= np.minimum.reduceat(inv[lv].astype(np.int8), ls) > 0
        # lateral cap: a painted face may not reach past the lip rows (a long rim triangle otherwise shows as a
        # dark spur beside the line)
        un = np.full(len(co), 9.0)
        for k_, v_ in uoff.items():
            un[k_] = v_
        cap = np.maximum.reduceat(un[lv], ls) <= SM['paint_u_max']
        print('paint: faces dropped by the lateral cap', int((sel & ~cap).sum()))
        sel &= cap
        mi[sel] = slot(o, SM['paint']); print('painted groove faces', int(sel.sum()))
    if twin:
        a, b = twin['offset']; cnt = 0; ctr = pmean(co)
        for side in SM['sides']:
            Px, _, Yc, _ = stations(side)
            pre = np.where((side * ctr[:, 1] > SM['y_band'][0] - 0.5) & (side * ctr[:, 1] < SM['y_band'][1] + 0.5) &
                           (ctr[:, 0] > SM['x_min'] - 0.5) & (ctr[:, 2] > SM['z_min'] - 0.5))[0]
            c2 = ctr[pre]
            near = np.linalg.norm(c2[:, None, [0, 2]] - Px[None], axis=2)
            j = near.argmin(1); ok = near[np.arange(len(c2)), j] < 0.3
            off = np.abs(side * c2[:, 1] - Yc[j])
            sel = pre[ok & (off >= a) & (off <= b)]
            mi[sel] = slot(o, twin['mat']); cnt += len(sel)
        print('ctl_twin: hairline faces', cnt)
    me.polygons.foreach_set('material_index', mi); me.update()


def ctl_break():
    import bmesh
    import numpy as np
    B = CFG['break']; o = bpy.data.objects[CFG['body']]; me = o.data
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    bx, by, bump, r = B['bump_at']
    top = (np.hypot(co[:, 0] - bx, co[:, 1] - by) < r) & (co[:, 2] > 40)
    co[top, 2] += bump * (1 - np.hypot(co[top, 0] - bx, co[top, 1] - by) / r)
    Px, Nx, Yc, _ = stations(-1); i = len(Px) // 3
    span = (np.abs(co[:, 0] - Px[i, 0]) < 0.8) & (np.abs(-co[:, 1] - Yc[i]) < 0.15) & (np.abs(co[:, 2] - Px[i, 1]) < 0.3)
    co[span, 2] -= 1.8
    me.vertices.foreach_set('co', co.ravel()); me.update()
    hx, hy, hs = B['hole']
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [f for f in bm.faces if abs(f.calc_center_median().x - hx) < hs and abs(f.calc_center_median().y - hy) < hs
            and f.calc_center_median().z > 25]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free()
    print('ctl_break: roof dip verts', int(top.sum()), 'groove span pushed', int(span.sum()), 'deck faces deleted', len(kill))


# ---------------------------------------------------------------- seam2: swept shut insert
def loclin(a, s, sigma):
    """Gaussian-weighted local linear fit of a along arc length s (unbiased at the run ends for a linear trend)."""
    import numpy as np
    a = np.asarray(a, float); flat = a.reshape(len(a), -1); out = np.empty_like(flat)
    for i in range(len(s)):
        d = s - s[i]; w = np.exp(-0.5 * (d / sigma) ** 2); m = w > 1e-4; w, d = w[m], d[m]
        q0, q1, q2 = w.sum(), (w * d).sum(), (w * d * d).sum(); det = q0 * q2 - q1 * q1
        T0 = (w[:, None] * flat[m]).sum(0); T1 = ((w * d)[:, None] * flat[m]).sum(0)
        out[i] = (q2 * T0 - q1 * T1) / det if det > 1e-12 else T0 / q0
    return out.reshape(a.shape)


def runs(mask):
    import numpy as np
    i = np.flatnonzero(np.diff(np.r_[0, mask.astype(np.int8), 0]))
    return list(zip(i[::2], i[1::2] - 1))


def core_path(side):
    """The shut path for the insert and the image gates: the seam polyline with the centre |y| smoothed along s."""
    Px, Nx, Yc, Bs, s, ramp = polyline(side)
    return Px, Nx, loclin(Yc, s, S2['yc_sigma_mm']), s, ramp


def fix_flips(o, co0, it=12):
    """Faces whose normal turned over (> 90 deg) after the move: give their vertices the face-mean displacement."""
    import numpy as np
    me = o.data
    ls = np.zeros(len(me.polygons), dtype=np.int64); me.polygons.foreach_get('loop_start', ls)
    lv = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv)
    cnt = np.diff(np.r_[ls, len(lv)])
    new = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', new); new = new.reshape(-1, 3)
    mv = np.abs(new - co0).max(1) > 0
    f = np.where(np.maximum.reduceat(mv[lv].astype(np.int8), ls) > 0)[0]
    a, b, c = lv[ls[f]], lv[ls[f] + 1], lv[ls[f] + 2]
    nrm = lambda X: np.cross(X[b] - X[a], X[c] - X[a])
    n0 = nrm(co0); first = None
    for k in range(it):
        bad = (nrm(new) * n0).sum(1) < 0
        if first is None:
            first = int(bad.sum())
        if not bad.any():
            break
        for fi in f[bad]:
            vs = lv[ls[fi]:ls[fi] + cnt[fi]]; d = new[vs] - co0[vs]; new[vs] = co0[vs] + d.mean(0)
    left = int(((nrm(new) * n0).sum(1) < 0).sum())
    me.vertices.foreach_set('co', new.ravel()); me.update()
    print(f'flip fix: flipped faces {first} -> {left} ({k + 1} passes)')
    return first, left


def core_section(D):
    """Insert cross-section (one side of the path): top points (u, depth below the deck chord), bottom offsets
    (du, dt), and the index range of the dark slot on the top ring. D = slot depth at this section."""
    import numpy as np
    hw, ub, uo, dc = S2['hw'], S2['u_bevel'], S2['u_outer'], S2['d_bevel']
    t, te, tw = S2['t'], S2['t_edge'], S2['t_wall']
    top, bot = [], []
    for u in np.linspace(-uo, -ub, S2['overlay_n']):
        top.append((u, 0.0)); bot.append((0.0, te if u == -uo else t))
    for j in range(1, S2['bevel_n'] + 1):
        u = -ub + (ub - hw) * j / S2['bevel_n']; x = (ub + u) / (ub - hw)
        top.append((u, dc * x * x)); bot.append((-tw if j == S2['bevel_n'] else 0.0, t))
    k0 = len(top) - 1
    fw = S2['floor_hw']  # tapered slot: a narrow floor, so no floor glint shows between the walls
    top.append((-fw, D)); bot.append((-tw, t))
    for j in range(1, S2['floor_n'] + 1):
        top.append((-fw + 2 * fw * j / (S2['floor_n'] + 1), D)); bot.append((0.0, t))
    left = list(zip(top[:k0 + 1], bot[:k0 + 1]))
    top.append((fw, D)); bot.append((tw, t)); k1 = len(top)
    for (u, h), (du, dt) in reversed(left):
        top.append((-u, h)); bot.append((-du, dt))
    return np.array(top), np.array(bot), k0, k1


def build_core():
    """Sweep the shut insert along each side's smoothed path; every vertex clears the (deepened) body by lift."""
    import numpy as np
    bvh = body_bvh(); o = bpy.data.objects[CFG['body']]
    ul = np.round(np.arange(-S2['u_ref'] - 0.01, S2['u_ref'] + 0.01 + 1e-9, S2['lat_step']), 6)
    verts, faces, fmat, sharp = [], [], [], []
    for side in SM['sides']:
        Px, Nx, Ys, s, ramp = core_path(side); n = len(s)
        E = np.full((n, len(ul)), np.nan)
        for i in range(n):
            d = V(-Nx[i, 0], 0, -Nx[i, 1])
            for j, u in enumerate(ul):
                h = bvh.ray_cast(V(Px[i, 0] + 3 * Nx[i, 0], side * (Ys[i] + u), Px[i, 1] + 3 * Nx[i, 1]), d, 6)
                if h[0] is not None:
                    E[i, j] = 3 - h[3]
        if np.isnan(E).any():
            raise SystemExit(f'side {side}: {int(np.isnan(E).sum())} missed body rays under the insert')
        # deck reference across the trench: per section a quadratic in u fitted to the body outside the trench
        # (u_fit <= |u| <= u_ref), smoothed along s, so the overlay follows the (curved) shoulder and its outer edge
        # meets the body without a shading step
        fm = (np.abs(ul) >= S2['u_fit']) & (np.abs(ul) <= S2['u_ref'] + 1e-9)
        Q = np.polyfit(ul[fm], E[:, fm].T, 2).T                     # (n, 3): a u^2 + b u + c
        Q = loclin(Q, s, S2['elev_sigma_mm'])
        ref = lambda u: Q[:, 0] * u * u + Q[:, 1] * u + Q[:, 2]
        # slot depth: d_slot where the trench leaves room, else as deep as the clearance allows
        wv = np.abs(ul) <= S2['hw'] + S2['t_wall'] + 0.01
        room = np.min(ref(ul[wv][None, :].T).T - E[:, wv], axis=1) - S2['lift'] - S2['t']
        D = np.minimum(S2['d_slot'], room)
        D = np.minimum(loclin(D, s, S2['elev_sigma_mm']), room)
        lowD = D < S2['d_bevel'] + S2['slot_gap_min']
        if lowD.any():
            print(f'side {side:+d}: shallow slot (< d_bevel + slot_gap_min) at s ' + ', '.join(
                f'{s[a]:.2f}-{s[b]:.2f} (min {D[a:b + 1].min():.3f})' for a, b in runs(lowD)) + f' of {s[-1]:.2f}')
            keep = max(runs(~lowD), key=lambda r: r[1] - r[0])  # the insert ends where the slot no longer fits
            sl = slice(keep[0], keep[1] + 1)
            Px, Nx, Ys, s, E, D, Q = Px[sl], Nx[sl], Ys[sl], s[sl], E[sl], D[sl], Q[sl]; n = len(s)
            print(f'side {side:+d}: insert trimmed to s {s[0]:.2f}-{s[-1]:.2f}')
        top0, bot0, k0, k1 = core_section(0.0); m = len(top0)
        slotk = np.array([k0 < k < k1 for k in range(m)]); slotk[k0] = slotk[k1] = True
        TU = np.zeros((n, m)); TE = np.zeros((n, m)); BU = np.zeros((n, m)); BE = np.zeros((n, m))
        for i in range(n):
            top, bot, _, _ = core_section(D[i])
            r = np.array([ref(u)[i] for u in top[:, 0]])
            TU[i], TE[i] = top[:, 0], r - top[:, 1]
            BU[i], BE[i] = top[:, 0] + bot[:, 0], r - top[:, 1] - bot[:, 1]
        # clearance: each bottom vertex above the highest body point under its lateral span (and the neighbour sections)
        half = np.r_[np.diff(BU[0])[:1], np.maximum(np.abs(np.diff(BU[0])[:-1]), np.abs(np.diff(BU[0])[1:])), np.diff(BU[0])[-1:]]
        half = np.maximum(np.abs(half), S2['lat_step'])
        Emx = np.maximum.reduce([np.r_[E[:1], E[:-1]], E, np.r_[E[1:], E[-1:]]])
        def clear():
            lo = np.zeros((n, m))
            for k in range(m):
                w = np.abs(ul - BU[0, k]) <= half[k] + 1e-9
                lo[:, k] = Emx[:, w].max(1) + S2['lift'] - BE[:, k]
            return np.maximum(lo, 0)
        for rnd in range(3):
            up = clear(); TE += up; BE += up
            if rnd < 2:
                TE, BE = loclin(TE, s, S2['elev_sigma_mm']), loclin(BE, s, S2['elev_sigma_mm'])
        up = clear(); TE += up; BE += up
        # the clearance raise can lift the slot floor up to the bevel where the trench is shallow: end the insert
        # where the visible slot (bevel foot above the highest floor/wall-foot vertex) is under wall_min
        dep = TE[:, k0] - TE[:, k0 + 1:k1].max(1)
        if (dep < S2['wall_min']).any():
            keep = max(runs(dep >= S2['wall_min']), key=lambda r: r[1] - r[0]); sl = slice(keep[0], keep[1] + 1)
            Px, Nx, Ys, s, D, TU, TE, BU, BE, up = Px[sl], Nx[sl], Ys[sl], s[sl], D[sl], TU[sl], TE[sl], BU[sl], BE[sl], up[sl]
            n = len(s); print(f'side {side:+d}: insert trimmed to s {s[0]:.2f}-{s[-1]:.2f} (visible slot >= {S2["wall_min"]} mm)')
        print(f'side {side:+d}: insert {n} sections x {2 * m} ring vertices; slot depth {D.min():.3f}..{D.max():.3f} mm '
              f'(d_slot {S2["d_slot"]}); last clearance raise max {up.max():.4f} mm')
        base = len(verts); ring = 2 * m
        for i in range(n):
            for U, Ee in ((TU[i], TE[i]), (BU[i][::-1], BE[i][::-1])):
                for u, e in zip(U, Ee):
                    verts.append((Px[i, 0] + Nx[i, 0] * e, side * (Ys[i] + u), Px[i, 1] + Nx[i, 1] * e))
        vid = lambda i, r: base + i * ring + r
        for i in range(n - 1):
            for r in range(ring):
                r2 = (r + 1) % ring
                faces.append((vid(i, r), vid(i + 1, r), vid(i + 1, r2), vid(i, r2)))
                fmat.append(1 if r < m - 1 and slotk[r] and slotk[r + 1] else 0)
        for i, flip in ((0, False), (n - 1, True)):
            for k in range(m - 1):
                f = (vid(i, k), vid(i, k + 1), vid(i, ring - 2 - k), vid(i, ring - 1 - k))
                faces.append(f[::-1] if flip else f); fmat.append(1 if slotk[k] and slotk[k + 1] else 0)
        for i in range(n - 1):  # longitudinal sharp edges: outer edges, slot corners and the whole bottom
            for r in [0, m - 1, k0, k0 + 1, k1 - 1, k1] + list(range(m, ring)):
                sharp.append((vid(i, r), vid(i + 1, r)))
        for i in (0, n - 1):
            for r in range(ring):
                sharp.append((vid(i, r), vid(i, (r + 1) % ring)))
    name = S2['object']
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    co = bpy.data.objects.new(name, me); o.users_collection[0].objects.link(co)
    for mn in (S2['paint'], S2['core']):
        me.materials.append(bpy.data.materials[mn])
    me.polygons.foreach_set('material_index', np.array(fmat, dtype=np.int32))
    # outward orientation: the first sweep face of the top ring must face along +n (out of the trench)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    ek = {tuple(sorted(e.vertices)): e.index for e in me.edges}
    sh = np.zeros(len(me.edges), bool)
    for a, b in sharp:
        sh[ek[tuple(sorted((a, b)))]] = True
    at = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE'); at.data.foreach_set('value', sh)
    me.update()
    op, nm = edge_counts(me)
    print(f'{name}: {len(verts)} vertices, {len(faces)} faces, slot faces {int(np.sum(fmat))}, open {op}, non-manifold {nm}')
    return co


def seam2(target, gap=None, twin=None):
    import numpy as np
    o = bpy.data.objects[CFG['body']]; me = o.data
    co0 = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co0); co0 = co0.reshape(-1, 3)
    pm = SM.get('paint'); SM['paint'] = None  # v2: the trench stays body paint
    try:
        print('seam2: trench vertices moved', deepen(target))
        fix_flips(o, co0)
        if twin:  # side-lobe control: two dark hairlines either side of the shut
            paint(o, co0, {}, twin, {})
    finally:
        SM['paint'] = pm
    core = build_core()
    if gap:  # continuity control: short gaps in the dark core (slot faces repainted body colour)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(core.data); bm.faces.ensure_lookup_table()
        kill = [f for f in bm.faces if f.material_index == 1 and (f.calc_center_median().x % gap['every']) < gap['len']
                and f.calc_center_median().x < gap['x_max']]
        for f in kill:
            f.material_index = 0
        bm.to_mesh(core.data); bm.free()
        print('ctl_gap: slot faces repainted body colour', len(kill))
    return core


def build(out, mode):
    if mode in ('ridge', 'ctl_ridge'):
        raise SystemExit('ridge: dropped, the premise fails (shoulder already R 0.8-1.4 mm across x 52-64; '
                         'tailshoulder.json premise.ridge)')
    if mode == 'seam':  # v1
        print('seam: vertices moved', deepen(SM['target_mm']))
    elif mode in ('seam2', 'cand'):
        seam2(SM['target_mm'])
    elif mode == 'ctl_twin2':
        seam2(SM['target_mm'], twin=CFG['controls']['ctl_twin'])
    elif mode == 'ctl_gouge2':
        seam2(CFG['controls']['ctl_gouge']['target_mm'])
    elif mode == 'ctl_gap':
        seam2(SM['target_mm'], gap=CFG['controls']['ctl_gap'])
    elif mode == 'ctl_gouge':
        print('ctl_gouge: vertices moved', deepen(CFG['controls']['ctl_gouge']['target_mm']))
    elif mode == 'ctl_twin':
        print('ctl_twin: vertices moved', deepen(SM['target_mm'], twin=CFG['controls']['ctl_twin']))
    elif mode == 'ctl_break':
        ctl_break()
    else:
        raise SystemExit('mode: seam|seam2|ridge|cand|ctl_gouge|ctl_twin|ctl_break|ctl_twin2|ctl_gouge2|ctl_gap')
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


def zone_box():
    sx = [s['x'] for s in CFG['stations']]; sz = [s['z'] for s in CFG['stations']]
    return [SM['x_min'] - 1, max(sx) + 1.5, SM['y_band'][0] - 0.5, SM['y_band'][1] + 0.5, SM['z_min'] - 1, max(sz) + 1.5]


def intersections():
    """Self-overlaps of body triangles inside the zone box (+1 mm), and zone triangles against nearby objects."""
    import bmesh
    import numpy as np
    from mathutils.bvhtree import BVHTree
    x0, x1, y0, y1, z0, z1 = zone_box()
    o = bpy.data.objects[CFG['body']]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    kill = [f for f in bm.faces if not (lambda c: x0 - 1 < c.x < x1 + 1 and y0 - 1 < abs(c.y) < y1 + 1 and z0 - 1 < c.z < z1 + 1)(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY'); bmesh.ops.triangulate(bm, faces=bm.faces)
    t = BVHTree.FromBMesh(bm); vs = [set(v.index for v in f.verts) for f in bm.faces]; nf = len(bm.faces); bm.free()
    out = {'zone_tris': nf, 'body_self': sum(1 for i, j in t.overlap(t) if i < j and not vs[i] & vs[j])}; near = {}
    for p in bpy.data.objects:
        if p.type != 'MESH' or p.name == CFG['body']:
            continue
        bb = [p.matrix_world @ V(*c) for c in p.bound_box]
        if (max(b.x for b in bb) < x0 - 1 or min(b.x for b in bb) > x1 + 1 or max(b.z for b in bb) < z0 - 1 or min(b.z for b in bb) > z1 + 1
                or min(abs(b.y) for b in bb) > y1 + 1 and min(b.y for b in bb) * max(b.y for b in bb) > 0):
            continue
        b2 = bmesh.new(); b2.from_mesh(p.data); b2.transform(p.matrix_world); bmesh.ops.triangulate(b2, faces=b2.faces)
        out['x_' + p.name] = len(t.overlap(BVHTree.FromBMesh(b2))); near[p.name] = b2
    core = near.pop(S2['object'], None)
    if core is not None:  # the v2 insert: self-overlaps (faces sharing no vertex) and overlaps with each nearby object
        tc = BVHTree.FromBMesh(core); core.faces.ensure_lookup_table(); cv = [set(v.index for v in f.verts) for f in core.faces]
        out['core_self'] = sum(1 for i, j in tc.overlap(tc) if i < j and not cv[i] & cv[j])
        for k, b2 in near.items():
            out['core_x_' + k] = len(tc.overlap(BVHTree.FromBMesh(b2)))
        core.free()
    for b2 in near.values():
        b2.free()
    return out


def ridge_radius(bvh, x):
    """Shoulder radius across the ridge at x: constant-x section by polar rays, normal turn 15-45 deg (and 10-50)."""
    import numpy as np
    res = {}
    for side in (-1, 1):
        c = V(x, side * 20.0, 28.5); P = []
        for a in np.radians(np.arange(5, 85, 0.05)):
            d = V(0, side * math.cos(a), math.sin(a))
            h = bvh.ray_cast(c + d * 25, -d)
            if h[0] is not None:
                P.append((side * h[0].y, h[0].z, math.degrees(math.atan2(side * h[1].y, h[1].z))))
        P = np.array(P[::-1]); P = P[P[:, 0] > 22.0]
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
        t = np.arange(0, s[-1], 0.005); ph = np.interp(t, s, P[:, 2])
        for lo, hi in ((15, 45), (10, 50)):
            a, b = np.argmax(ph > lo), np.argmax(ph > hi)
            res[f'{side:+d}_R{lo}_{hi}'] = round(float((t[b] - t[a]) / math.radians(hi - lo)), 3)
    return res


def camera(name):
    from mathutils import Quaternion
    S = bpy.context.scene
    marks = {f'c{m.frame:02d}': m.camera for m in S.timeline_markers}
    if name in marks:
        return marks[name], S.render.resolution_x, S.render.resolution_y
    d = bpy.data.cameras.new(name); c = bpy.data.objects.new(name, d); S.collection.objects.link(c)
    if name in CFG['closeups']:
        k = CFG['closeups'][name]
        c.location = k['loc']; c.rotation_euler = (V(*k['target']) - V(*k['loc'])).to_track_quat('-Z', 'Y').to_euler()
        d.lens = k['lens']; d.sensor_width = 36; d.clip_start = 5; d.clip_end = 2000
        return c, k['w'], k['h']
    j = json.loads((REF / 'cameras' / (name + '.json')).read_text())
    c.location = j['location']; c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Quaternion(j['rotation_quat_wxyz'])
    d.type = j['type']; d.lens = j['lens_mm']; d.sensor_width = j.get('sensor_width_mm') or 36
    for k in ('sensor_fit', 'shift_x', 'shift_y'):
        if j.get(k) is not None:
            setattr(d, k, j[k])
    if j.get('ortho_scale'):
        d.ortho_scale = j['ortho_scale']
    d.clip_start = 10; d.clip_end = 2000
    return c, j['width'], j['height']


def render(cam, w, h, path):
    import numpy as np
    S = bpy.context.scene
    S.camera = cam; S.render.resolution_x = w; S.render.resolution_y = h; S.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    S.render.filepath = path; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path); px = np.zeros(w * h * 4, dtype=np.float32); im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(h, w, 4)[::-1]


def seam_pixels(cam, w, h):
    """Projected groove centre per station (pixel coords) and the image-space normal across the seam."""
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    S = bpy.context.scene; out = []
    for side in SM['sides']:
        Px, Nx, Yc, Bd = stations(side)
        for i in range(len(Px)):
            if Bd[i] < G['gate_base_min']:
                continue
            p = V(Px[i, 0], side * Yc[i], Px[i, 1])
            q = V(Px[i, 0], side * (Yc[i] + 0.5), Px[i, 1])
            a, b = world_to_camera_view(S, cam, p), world_to_camera_view(S, cam, q)
            if a.z <= 0 or not (0.02 < a.x < 0.98 and 0.02 < a.y < 0.98):
                continue
            pa = np.array([a.x * w, (1 - a.y) * h]); pb = np.array([b.x * w, (1 - b.y) * h])
            nrm = pb - pa
            if np.linalg.norm(nrm) < 1.5:  # seam seen edge-on: lateral direction too foreshortened
                continue
            out.append((side, i, pa, nrm / np.linalg.norm(nrm), float(np.linalg.norm(nrm) / 0.5)))
    return out


def body_projection(cam, w, h):
    """4x4 body-local -> clip matrix for the camera at w x h px (outline allowance of the see-through gate)."""
    S = bpy.context.scene; S.render.resolution_x, S.render.resolution_y = w, h; S.render.resolution_percentage = 100
    P = cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=w, y=h)
    M = P @ cam.matrix_world.inverted() @ bpy.data.objects[CFG['body']].matrix_world
    return [list(r) for r in M]


def lobes(img, samples):
    """Luma profile across the seam at each sample: count dark runs (below the background level by lobe_dark) within
    lobe_mm, and the bright excursion (max above the background ring) inside the ring."""
    import numpy as np
    L = 0.2126 * img[..., 0] + 0.7152 * img[..., 1] + 0.0722 * img[..., 2]
    hgt, wid = L.shape; res = []
    for side, i, pa, nrm, ppm in samples:
        t = np.arange(-G['lobe_mm'] * ppm, G['lobe_mm'] * ppm + 0.01, G['lobe_step_px']); tm = t / ppm
        xy = pa[None] + t[:, None] * nrm[None]
        ix = np.clip(np.round(xy[:, 0]).astype(int), 0, wid - 1); iy = np.clip(np.round(xy[:, 1]).astype(int), 0, hgt - 1)
        prof = L[iy, ix]
        bg_m = (np.abs(tm) >= G['lobe_bg_mm'][0]) & (np.abs(tm) <= G['lobe_bg_mm'][1])
        bgl = float(np.median(prof[bg_m]))
        dark = prof < bgl - G['lobe_dark']
        runs = int(np.sum(dark[1:] & ~dark[:-1]) + dark[0])
        core = np.abs(tm) <= G['lobe_core_mm']
        res.append({'side': side, 'st': i, 'runs': runs, 'dark_core': bool(dark[core].any()),
                    'contrast': round(float(bgl - prof[core].min()), 4),
                    'bright': round(float(prof[np.abs(tm) < G['lobe_bg_mm'][0]].max() - bgl), 4), 'px_per_mm': round(ppm, 2)})
    return res


def core_samples(cam, w, h):
    """Dense samples along the smoothed shut path (every polyline point, ~0.025 mm): image position, unit image
    normal across the seam (from the lateral y direction), px/mm across, and whether the point is unoccluded."""
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); eye = cam.matrix_world.translation; out = []
    for side in SM['sides']:
        Px, Nx, Ys, s, ramp = core_path(side)
        _, _, _, Bs, _, _ = polyline(side)
        for i in range(len(s)):
            e = Bs[i] - S2['d_bevel']
            p = V(Px[i, 0] + Nx[i, 0] * e, side * Ys[i], Px[i, 1] + Nx[i, 1] * e)
            q = V(Px[i, 0] + Nx[i, 0] * e, side * (Ys[i] + 0.1), Px[i, 1] + Nx[i, 1] * e)
            a, b = world_to_camera_view(S, cam, p), world_to_camera_view(S, cam, q)
            if a.z <= 0 or not (0.01 < a.x < 0.99 and 0.01 < a.y < 0.99):
                continue
            pa = np.array([a.x * w, (1 - a.y) * h]); nrm = np.array([b.x * w, (1 - b.y) * h]) - pa
            ppm = float(np.linalg.norm(nrm) / 0.1)
            # visible: nothing lies in front of the shut mouth by more than occl_mm along the camera ray
            top = V(Px[i, 0] + Nx[i, 0] * Bs[i], side * Ys[i], Px[i, 1] + Nx[i, 1] * Bs[i])
            d = top - eye; L = d.length; hit = S.ray_cast(dg, eye, d / L, distance=L + 1)
            vis = not hit[0] or (hit[1] - eye).length > L - G['core']['occl_mm']
            out.append((side, round(float(s[i]), 4), pa, nrm / max(np.linalg.norm(nrm), 1e-9), ppm, vis))
    return out


def bilinear(L, x, y):
    import numpy as np
    h, w = L.shape; x = np.clip(x, 0, w - 1.001); y = np.clip(y, 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - x0, y - y0
    return (L[y0, x0] * (1 - fx) * (1 - fy) + L[y0, x0 + 1] * fx * (1 - fy) + L[y0 + 1, x0] * (1 - fx) * fy
            + L[y0 + 1, x0 + 1] * fx * fy)


def core_profiles(img, samples):
    """Luma profile across the shut at every dense sample (bilinear, 0.25 px steps): background (median of the outer
    ring, then a running median along the path over +-bg_smooth_mm so a body highlight crossing the ring at one
    sample does not move the threshold), the dark core level (mean within 1 px of the profile minimum), contrast,
    and the sub-pixel 50 % edge crossings either side of the minimum (px along the image normal)."""
    import numpy as np
    L = 0.2126 * img[..., 0] + 0.7152 * img[..., 1] + 0.0722 * img[..., 2]
    C = G['core']; P = []
    for side, sv, pa, nrm, ppm, vis in samples:
        R = max(C['win_mm'] * ppm, C['win_min_px']); t = np.arange(-R, R + 1e-6, 0.25)
        prof = bilinear(L, pa[0] + t * nrm[0], pa[1] + t * nrm[1])
        ring = (np.abs(t) >= max(C['bg_mm'][0] * ppm, R - C['win_min_px'] / 2)) & (np.abs(t) <= R)
        cz = np.abs(t) <= max(C['core_mm'] * ppm, C['core_min_px'])
        i0 = np.where(cz)[0][np.argmin(prof[cz])]
        P.append((side, sv, pa, ppm, vis, t, prof, float(np.median(prof[ring])), i0))
    sd = np.array([p[0] for p in P]); sa = np.array([p[1] for p in P]); bg0 = np.array([p[7] for p in P]); res = []
    for k, (side, sv, pa, ppm, vis, t, prof, _, i0) in enumerate(P):
        m = (sd == side) & (np.abs(sa - sv) <= C['bg_smooth_mm']); bg = float(np.median(bg0[m]))
        cl = float(prof[np.abs(t - t[i0]) <= 1].mean()); con = bg - float(prof[i0]); thr = float(prof[i0]) + con / 2; e = [None, None]
        if con > 0:
            for q, step in ((0, -1), (1, 1)):
                j = i0
                while 0 <= j + step < len(t) and prof[j + step] < thr:
                    j += step
                if 0 <= j + step < len(t):
                    a_, b_ = prof[j], prof[j + step]
                    e[q] = float(t[j] + step * 0.25 * (thr - a_) / (b_ - a_)) if b_ != a_ else float(t[j])
        res.append({'side': side, 's': sv, 'x': round(float(pa[0]), 2), 'y': round(float(pa[1]), 2), 'ppm': round(ppm, 3),
                    'vis': vis, 'bg': round(bg, 4), 'bg_raw': round(float(bg0[k]), 4), 'core': round(cl, 4),
                    'contrast': round(con, 4), 'eL': None if e[0] is None else round(e[0], 3),
                    'eR': None if e[1] is None else round(e[1], 3)})
    return res

def measure(out):
    import numpy as np
    out = Path(out).resolve(); S = bpy.context.scene
    R = {'file_sha256': hashlib.file_digest(open(bpy.data.filepath, 'rb'), 'sha256').hexdigest(), 'objects': {}, 'zone': zone_box()}
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type != 'MESH':
            continue
        me = o.data; op, nm = edge_counts(me)
        R['objects'][o.name] = {'v': len(me.vertices), 'f': len(me.polygons), 'open': op, 'nonmanifold': nm,
                                'co': digest(me, 'co', len(me.vertices), np.float32),
                                'mat': digest(me, 'material_index', len(me.polygons), np.int32),
                                'matrix': [round(x, 6) for row in o.matrix_world for x in row],
                                'bbox': [[round(f(c[k] for c in [o.matrix_world @ V(*b) for b in o.bound_box]), 4) for k in range(3)]
                                         for f in (min, max)]}
    me = bpy.data.objects[CFG['body']].data
    co = np.zeros(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get('co', co)
    np.save(out.with_suffix('.co.npy'), co.reshape(-1, 3))
    bvh = body_bvh()
    R['seam'] = []
    for s in CFG['stations']:
        u, h = probe(bvh, (s['x'], s['z']), (s['nx'], s['nz']), s['side'], s['yc'])
        g = groove(u, h)
        R['seam'].append({'side': s['side'], 'x': s['x'], 'z': s['z'], 'base_depth': s['base_depth'],
                          'depth': round(g['depth'], 4) if g else None, 'width': round(g['width'], 3) if g else None,
                          'uc': round(g['uc'], 3) if g else None})
    R['ridge'] = ridge_radius(bvh, G['ridge_x'])
    print('RIDGE x=%g' % G['ridge_x'], R['ridge'])
    R['intersections'] = intersections(); print('INTERSECT', R['intersections'])
    cams = {n: camera(n) for n in CFG['cams']}
    clos = {n: camera(n) for n in CFG['closeups']}
    for m in list(S.timeline_markers):  # bound markers would override S.camera at render time
        S.timeline_markers.remove(m)
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
    # shaded 1:1 close-ups (the scene's own shading) and the side-lobe profiles
    R['lobes'] = {}
    R['core'] = {}
    for n, (cam, w, h) in clos.items():
        img = render(cam, w, h, str(out.with_suffix(f'.{n}.png')))
        R['lobes'][n] = lobes(img, seam_pixels(cam, w, h))
        R['core'][n] = core_profiles(img, core_samples(cam, w, h))
    for n in G['core']['photo_cams']:  # shaded renders at the registered photo cameras and c09 (legibility, dashes)
        cam, w, h = cams[n]
        img = render(cam, w, h, str(out.with_suffix(f'.{n}.png')))
        R['core'][n] = core_profiles(img, core_samples(cam, w, h))
    # flat masks for see-through
    sh = S.display.shading
    sh.light = 'FLAT'; sh.color_type = 'SINGLE'; sh.single_color = (1, 1, 1); sh.show_shadows = False; sh.show_cavity = False
    sh.show_specular_highlight = False; sh.show_object_outline = False
    S.display.render_aa = 'OFF'; S.render.film_transparent = True
    R['bg'] = {}
    for n, (cam, w, h) in list(cams.items()) + list(clos.items()):
        k = CFG['cam_scale'] if n in cams else 1
        px = render(cam, w * k, h * k, str(out.with_suffix(f'.{n}.id.png')))
        bg = px[..., 3] < 0.5; np.save(out.with_suffix(f'.{n}.bg.npy'), np.packbits(bg))
        R['bg'][n] = {'shape': list(bg.shape), 'count': int(bg.sum()), 'proj': body_projection(cam, w * k, h * k)}
    out.write_text(json.dumps(R, indent=1))
    print('measured', out)


# ---------------------------------------------------------------- compare (plain python)
def core_runs(prof, C_, sides=None):
    """Visible samples of one view inside the gated stretch, split per side into contiguous runs (sorted by s), with
    the arc length along the projected centre path in px."""
    import numpy as np
    out = []
    for side in sides or SM['sides']:
        p = sorted([q for q in prof if q['side'] == side and q['vis'] and C_['s_range'][0] <= q['s'] <= C_['s_range'][1]],
                   key=lambda q: q['s'])
        cur = []
        for q in p:
            if cur and q['s'] - cur[-1]['s'] > C_['run_gap_s']:
                out.append(cur); cur = []
            cur.append(q)
        if cur:
            out.append(cur)
    res = []
    for r in out:
        xy = np.array([[q['x'], q['y']] for q in r]); arc = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        if arc[-1] >= C_['min_run_px']:
            res.append((r, arc))
    return res


def smooth_resid(arc, v, half):
    """Residual of v to a moving quadratic fit over +-half px of arc (local regression evaluated at each sample)."""
    import numpy as np
    r = np.full(len(v), np.nan)
    for i in range(len(v)):
        m = np.abs(arc - arc[i]) <= half
        if m.sum() < 8:
            continue
        c = np.polyfit(arc[m] - arc[i], v[m], 2); r[i] = v[i] - c[-1]
    return r


def running_median(v, arc, half):
    import numpy as np
    return np.array([np.median(v[np.abs(arc - a) <= half]) for a in arc])


def core_gates(B, C, gate):
    """seam2 1:1 gates on the dark core at the four close-ups (edge straightness, core width + wobble, continuity:
    gaps and flecks), and core legibility + dashes at the registered photo cameras and c09 (near side)."""
    import numpy as np
    K = G['core']
    if 'core' not in C:
        return
    st, ct, wl = [], [], []; ok_s = ok_w = ok_c = True
    for n in K['closeups']:
        R = core_runs(C['core'][n], K); ends = K['end_px']
        if not R:
            ok_s = ok_w = ok_c = False; st.append(f'{n}: no visible core'); continue
        rs, ws, wr, gaps, flecks, cnt = [], [], [], 0, 0, 0
        for r, arc in R:
            e = np.array([[np.nan if q['eL'] is None else q['eL'], np.nan if q['eR'] is None else q['eR']] for q in r])
            con = np.array([q['contrast'] for q in r]); core = np.array([q['core'] for q in r])
            inner = (arc >= ends) & (arc <= arc[-1] - ends); cnt += int(inner.sum())
            med = running_median(con, arc, K['cont_half_px'])
            gaps += int((inner & ((con < K['gap_frac'] * med) | np.isnan(e).any(1))).sum())
            cm = running_median(core, arc, K['cont_half_px'])
            flecks += int((inner & (core - cm > K['fleck_frac'] * med)).sum())
            good = inner & ~np.isnan(e).any(1)
            if good.sum() < 8:
                continue
            for k in (0, 1):
                rr = smooth_resid(arc[good], e[good, k], K['fit_half_px']); rs += list(np.abs(rr[~np.isnan(rr)]))
            w = e[good, 1] - e[good, 0]; ws += list(w)
            rw = smooth_resid(arc[good], w, K['fit_half_px']); wr += list(np.abs(rw[~np.isnan(rw)]))
        if not rs or not ws:
            ok_s = ok_w = False; st.append(f'{n}: no core edges'); continue
        rs, ws, wr = np.array(rs), np.array(ws), np.array(wr)
        ppm = np.median([q['ppm'] for r, a in R for q in r]); wmm = float(np.median(ws) / ppm); wob = float(np.percentile(wr, 95))
        o1 = rs.max() <= K['straight_max_px']; o2 = K['width_mm'][0] <= wmm <= K['width_mm'][1] and wob <= K['wobble_p95_px']
        o3 = gaps == 0 and flecks == 0
        ok_s &= bool(o1); ok_w &= bool(o2); ok_c &= bool(o3)
        st.append(f'{n}: edge residual max {rs.max():.2f} p95 {np.percentile(rs, 95):.2f} px (n {len(rs)})')
        wl.append(f'{n}: core width median {np.median(ws):.1f} px = {wmm:.3f} mm, wobble p95 {wob:.2f} px')
        ct.append(f'{n}: gaps {gaps} flecks {flecks} of {cnt}, contrast median {np.median([q["contrast"] for r, a in R for q in r]):.3f}')
    gate('core_edge_straightness', ok_s, '; '.join(st) + f' [need max <= {K["straight_max_px"]} px to a moving quadratic over '
         f'+-{K["fit_half_px"]} px of arc; {K["end_px"]} px at each visible run end excluded]')
    gate('core_width', ok_w, '; '.join(wl) + f' [need median in {K["width_mm"]} mm, wobble p95 <= {K["wobble_p95_px"]} px]')
    gate('core_continuity_closeups', ok_c, '; '.join(ct) + f' [gap: contrast < {K["gap_frac"]} x running median (+-{K["cont_half_px"]} '
         f'px) or no edge; fleck: core luma > running core median + {K["fleck_frac"]} x contrast]')
    lg = []; ok_l = True
    for n in K['photo_cams']:
        sd = [K['photo_side'][n]]; R = core_runs(C['core'][n], K, sd); Rb = core_runs(B['core'][n], K, sd)
        if not R:
            ok_l = False; lg.append(f'{n}: no visible core'); continue
        con = np.concatenate([[q['contrast'] for q in r] for r, a in R])
        conb = np.concatenate([[q['contrast'] for q in r] for r, a in Rb]) if Rb else np.zeros(1)
        dash = tot = 0
        for r, arc in R:
            c = np.array([q['contrast'] for q in r]); inner = (arc >= K['end_px_photo']) & (arc <= arc[-1] - K['end_px_photo'])
            dash += int((inner & (c < K['dash_abs'])).sum()); tot += int(inner.sum())
        fr = dash / max(tot, 1); m = float(np.median(con)); mb = float(np.median(conb))
        ok_l &= bool(m >= K['legible_min'] and m >= K['legible_vs_base'] * mb and fr <= K['dash_frac_max'])
        lg.append(f'{n}: contrast median {m:.3f} (base {mb:.3f}), dash fraction {fr:.3f} ({dash}/{tot})')
    gate('core_legible_photo', ok_l, '; '.join(lg) + f' [near side; need median >= {K["legible_min"]} and >= {K["legible_vs_base"]} x base, '
         f'dashes (contrast < {K["dash_abs"]}) <= {K["dash_frac_max"]}]')


def compare(base, cand, out):
    import numpy as np
    B = json.loads(Path(base).read_text()); C = json.loads(Path(cand).read_text()); gates = []
    def gate(name, ok, line):
        gates.append({'gate': name, 'pass': bool(ok), 'detail': line}); print(f'GATE {name}: {"PASS" if ok else "FAIL"} {line}')
    # seam depth, continuous over every station where the base groove exists
    run = [s for s in C['seam'] if s['base_depth'] >= G['gate_base_min']]
    dep = [s['depth'] for s in run]
    bad = [(s['side'], s['x'], s['z'], s['depth']) for s in run if s['depth'] is None or not G['depth_min'] <= s['depth'] <= G['depth_max']]
    dv = [d for d in dep if d is not None]
    gate('seam_depth', not bad and dv,
         f'{len(run)} stations (both sides, top run + turn + rear face); depth min {min(dv):.3f} median {np.median(dv):.3f} '
         f'max {max(dv):.3f} mm in [{G["depth_min"]}, {G["depth_max"]}]; out of range {len(bad)}' + (f' e.g. {bad[:3]}' if bad else ''))
    wd = [s['width'] for s in run if s['width'] is not None]; bw = [s['width'] for s in B['seam'] if s['base_depth'] >= G['gate_base_min'] and s['width']]
    print(f'INFO seam half-depth width median {np.median(wd):.3f} (base {np.median(bw):.3f}) mm; centre shift max '
          f'{max(abs((c["uc"] or 0) - (b["uc"] or 0)) for c, b in zip(run, [s for s in B["seam"] if s["base_depth"] >= G["gate_base_min"]])):.3f} mm')
    # ridge (dropped): report only
    print('INFO ridge x=%g base %s cand %s (premise: base already <= %.1f mm, flag dropped)' % (G['ridge_x'], B['ridge'], C['ridge'], G['ridge_max_mm']))
    # static outside the zone
    body = CFG['body']
    others = [k for k in B['objects'] if k != body and (k not in C['objects'] or C['objects'][k]['co'] != B['objects'][k]['co']
              or C['objects'][k]['matrix'] != B['objects'][k]['matrix'] or C['objects'][k]['mat'] != B['objects'][k]['mat'])]
    extra = [k for k in C['objects'] if k not in B['objects']]
    cb = np.load(Path(base).with_suffix('.co.npy')); cc = np.load(Path(cand).with_suffix('.co.npy'))
    if cb.shape == cc.shape:
        d = np.linalg.norm(cc - cb, axis=1); mv = d > 0
        x0, x1, y0, y1, z0, z1 = B['zone']
        inz = (cb[:, 0] > x0) & (cb[:, 0] < x1) & (np.abs(cb[:, 1]) > y0) & (np.abs(cb[:, 1]) < y1) & (cb[:, 2] > z0) & (cb[:, 2] < z1)
        outside = int((mv & ~inz).sum()); big = float(d.max())
        line = f'body vertices moved {int(mv.sum())}, outside the seam zone {outside}, max move {big:.3f} mm (<= {G["max_move_mm"]})'
        ok = outside == 0 and big <= G['max_move_mm']
    else:
        ok = False; line = f'body vertex count {len(cb)} -> {len(cc)}'
    # v2: the swept shut insert is the one allowed new object; it must lie inside the seam zone box and be closed
    x0, x1, y0, y1, z0, z1 = B['zone']; ins = []
    for k in [k for k in extra if k == S2['object']]:
        lo, hi = C['objects'][k]['bbox']
        inside = x0 <= lo[0] and hi[0] <= x1 and z0 <= lo[2] and hi[2] <= z1 and max(abs(lo[1]), abs(hi[1])) <= y1
        ins.append(f'{k} bbox x {lo[0]:.2f}..{hi[0]:.2f} |y| <= {max(abs(lo[1]), abs(hi[1])):.2f} z {lo[2]:.2f}..{hi[2]:.2f} '
                   f'{"inside" if inside else "OUTSIDE"} the zone box')
        if inside:
            extra.remove(k)
    gate('static_outside_zone', ok and not others and not extra, f'{line}; other objects changed {others or 0}, added {extra or 0}'
         + (f'; allowed insert: {"; ".join(ins)}' if ins else ''))
    bad = [k for k in B['objects'] if k in C['objects'] and
           (C['objects'][k]['open'], C['objects'][k]['nonmanifold']) != (B['objects'][k]['open'], B['objects'][k]['nonmanifold'])]
    bad += [k for k in C['objects'] if k == S2['object'] and k not in B['objects'] and
            (C['objects'][k]['open'], C['objects'][k]['nonmanifold']) != (0, 0)]
    gate('manifold', not bad, 'open/non-manifold counts changed: ' + (', '.join(
        f'{k} {B["objects"].get(k, {"open": "-"})["open"]}/{B["objects"].get(k, {"nonmanifold": "-"})["nonmanifold"]}->'
        f'{C["objects"][k]["open"]}/{C["objects"][k]["nonmanifold"]}' for k in bad) or 'none')
         + (f'; new {S2["object"]} {C["objects"][S2["object"]]["open"]}/{C["objects"][S2["object"]]["nonmanifold"]} (need 0/0)'
            if S2['object'] in C['objects'] else ''))
    up = {k: (B['intersections'].get(k), v) for k, v in C['intersections'].items() if k != 'zone_tris' and v > B['intersections'].get(k, 0)}
    gate('intersections', not up, f'{ {k: v for k, v in C["intersections"].items()} } (base { {k: v for k, v in B["intersections"].items()} })')
    new = {}; allowed = {}
    for n in B['bg']:
        bb = np.unpackbits(np.load(Path(base).with_suffix(f'.{n}.bg.npy')))
        cbg = np.unpackbits(np.load(Path(cand).with_suffix(f'.{n}.bg.npy')))
        shp = B['bg'][n]['shape']; bb = bb[:shp[0] * shp[1]].reshape(shp); cbg = cbg[:shp[0] * shp[1]].reshape(shp)
        yx = np.argwhere(cbg & (1 - bb))
        if not len(yx):
            continue
        # the brief allows a 1 px outline shift only where the change forms the outline: a new background pixel passes
        # only if it touches base background and lies within outline_px of a projected moved body vertex
        P = np.array(C['bg'][n]['proj']); mv = np.abs(cc - cb).max(1) > 1e-6 if len(cc) == len(cb) else np.zeros(0, bool)
        q = np.einsum('ij,kj->ik', np.c_[cc[mv].astype(np.float64), np.ones(mv.sum())], P); q = q[q[:, 3] > 0]
        sp = np.c_[(q[:, 0] / q[:, 3] + 1) / 2 * shp[1], (1 - q[:, 1] / q[:, 3]) / 2 * shp[0]] if len(q) else np.full((1, 2), -1e9)
        pad = np.pad(bb, 1)
        touch = np.array([pad[y:y + 3, x:x + 3].any() for y, x in yx])
        near = np.array([np.hypot(sp[:, 0] - x - 0.5, sp[:, 1] - y - 0.5).min() <= G['outline_px'] for y, x in yx])
        bad_ = int((~(touch & near)).sum()); allowed[n] = int((touch & near).sum())
        if bad_:
            new[n] = bad_
    gate('no_see_through', not new, f'new background px per camera: {new or 0}; 1 px outline shifts at the seam '
         f'(allowed): {allowed or 0} ({len(B["bg"])} cameras incl. close-ups)')
    # luma side lobes at 1:1
    det = []; ok = True
    for n in C['lobes']:
        c, b = C['lobes'][n], B['lobes'][n]
        if not c:
            continue
        single = np.mean([s['runs'] == 1 and s['dark_core'] for s in c])
        bc = np.percentile([s['bright'] for s in c], 90); bb_ = np.percentile([s['bright'] for s in b], 90)
        o = single >= G['lobe_single_min_fraction'] and bc <= max(bb_, 0) + G['lobe_bright_tol']
        ok &= bool(o)
        det.append(f'{n}: single dark line {single:.2f} (base {np.mean([s["runs"] == 1 and s["dark_core"] for s in b]):.2f}), '
                   f'contrast median {np.median([s["contrast"] for s in c]):.3f} (base {np.median([s["contrast"] for s in b]):.3f}), '
                   f'bright p90 {bc:.3f} (base {bb_:.3f}), n {len(c)}')
    gate('luma_side_lobes', ok and det, '; '.join(det) + f' [need single >= {G["lobe_single_min_fraction"]}, bright <= base + {G["lobe_bright_tol"]}]')
    core_gates(B, C, gate)
    Path(out).write_text(json.dumps({'base': B['file_sha256'], 'cand': C['file_sha256'], 'gates': gates,
                                     'all_pass': all(g['pass'] for g in gates)}, indent=1))
    print('ALL', 'PASS' if all(g['pass'] for g in gates) else 'FAIL')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'compare':
        compare(*a[1:4])
    else:
        import bpy
        {'seed': seed, 'build': lambda: build(a[1], a[2]), 'measure': lambda: measure(a[1])}[a[0]]()
