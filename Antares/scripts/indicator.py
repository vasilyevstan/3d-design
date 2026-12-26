"""Outer front indicator taper (S14): rake the outer cut, keep a small lower turn.

The lens, its two frames and the outer landing in `body` are moved together by one smooth tangential warp around the
wing corner (plan circle fitted to the lens), so seat offsets are kept and no air opens. The upper/middle end is pulled
forward most; the lower turn barely moves. The divider, inner lamp field and indicator bands (z-bisected) are outside
the warp or keep their z.

    Blender -b COPY.blend -P indicator.py -- build OUT.blend [unchanged|shift]   # candidate or control, prints gates
    Blender -b X.blend    -P indicator.py -- measure                             # gates for the blend as it is
Gates are measured against the photo-front camera (agents/ref/cameras) and the owner trace `lamp_opening_R`.
"""
import json, math, sys
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

REF = Path(__file__).resolve().parents[1] / 'agents' / 'ref'
IND, FT, FL, BODY = 'indicator', 'ind_frame_top', 'ind_frame_low', 'body'
WARPED = (IND, FT, FL, BODY)
SEAT = (BODY, FT, FL, 'headlamp', 'lamp_ledge')
W, H, PXMM = 1440, 960, 13.94                     # photo-front render size; catalogue's local px per mm
ROWS = (560, 570, 580, 590, 600, 610)
# warp: tangential shift (mm of arc on the lens circle) by height; upper/middle most, lower turn kept
SHIFT_Z = ((16.6, 0.0), (17.6, 0.5), (18.6, 1.6), (19.6, 2.6), (20.6, 2.8), (21.6, 2.8), (22.6, 2.8), (23.4, 0.0))
SHIFT_GAIN = 0.9
X_A, X_E, X_B = -69.0, -63.4, -58.0               # warp from beside the divider, peak just past the old end, fade on the wing
Z_LO, Z_HI = 16.6, 23.4
C = None


def arrays(o):
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def fit_skin():
    """Smooth plan skin |y| = Y(x, z) (cubic in x, quadratic in z) fitted, with outlier rejection, to the lens outer
    face and the wing skin behind it. Every point at one (x, z) gets the same |y| change, so lens/frame/landing offsets
    are kept exactly; Y only decides how the moved assembly sits against the unmoved wing."""
    def outer(p, x0, x1):
        m = (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > 20) & (p[:, 2] > 17.4) & (p[:, 2] < 22.0)
        q = p[m]
        key = np.round(q[:, 0] / 0.2).astype(int) * 1000 + np.round(q[:, 2] / 0.2).astype(int)
        o = np.lexsort((-q[:, 1], key)); k = key[o]
        return q[o][np.r_[True, k[1:] != k[:-1]]]
    q = np.concatenate([outer(arrays(bpy.data.objects[IND]), -68.6, -64.2), outer(arrays(bpy.data.objects[BODY]), -63.0, -58.0)])
    keep = np.ones(len(q), bool)
    for _ in range(4):
        X = q[:, 0] - X_E; Z = q[:, 2] - 20.0
        A = np.c_[np.ones(len(q)), X, X ** 2, X ** 3, Z, Z * X, Z * X ** 2, Z ** 2, Z ** 2 * X]
        c = np.linalg.lstsq(A[keep], q[keep, 1], rcond=None)[0]
        res = np.abs(A @ c - q[:, 1])
        keep = res < max(0.08, 2.5 * np.median(res[keep]))
    return c, float(np.percentile(res[keep], 95)), float(keep.mean())


def skin(c, x, z):
    X = x - X_E; Z = np.clip(z, 17.4, 22.0) - 20.0
    return c[0] + c[1] * X + c[2] * X ** 2 + c[3] * X ** 3 + c[4] * Z + c[5] * Z * X + c[6] * Z * X ** 2 + c[7] * Z ** 2 + c[8] * Z ** 2 * X


def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def warp_points(p, c, gain):
    """Pull forward (-x) by A(z) * h(x); |y| follows the fitted skin so offsets to the skin are kept."""
    s = np.sign(p[:, 1]); s[s == 0] = 1
    x, y, z = p[:, 0], np.abs(p[:, 1]), p[:, 2]
    h = np.where(x <= X_E, smooth((x - X_A) / (X_E - X_A)), smooth((X_B - x) / (X_B - X_E)))
    zs, vs = zip(*SHIFT_Z)
    d = np.interp(z, zs, vs) * gain * h * smooth((y - 20.5) / 1.5)
    x2 = x - d
    y2 = y + skin(C, x2, z) - skin(C, x, z)
    out = p.copy(); out[:, 0] = x2; out[:, 1] = s * y2
    return out, d > 0


def build_warp(gain):
    global C
    C, r95, rmax = fit_skin()
    print('SKIN fit residual p95 %.3f mm, inlier share %.2f' % (r95, rmax), flush=True)
    for n in WARPED:
        o = bpy.data.objects[n]
        assert o.matrix_world.is_identity, n
        p = arrays(o)
        z = (p[:, 0] > X_A) & (p[:, 0] < X_B) & (np.abs(p[:, 1]) > 20) & (p[:, 2] > Z_LO) & (p[:, 2] < Z_HI)
        q, moved = warp_points(p[z], C, gain)
        p[z] = q
        o.data.vertices.foreach_set('co', p.ravel()); o.data.update()
        print('WARP', n, 'verts moved', int(moved.sum()), flush=True)


# ---------------------------------------------------------------- measurement
def camera():
    j = json.loads((REF / 'cameras' / 'photo-front.json').read_text())
    w, x, y, z = j['rotation_quat_wxyz']
    from mathutils import Quaternion
    M = Matrix.Translation(Vector(j['location'])) @ Quaternion((w, x, y, z)).to_matrix().to_4x4()
    fx = j['lens_mm'] / j['sensor_width_mm'] * W        # horizontal sensor fit
    return M, fx


def ray(M, fx, u, v):
    d = Vector(((u - W / 2) / fx, -(v - H / 2) / fx, -1.0))
    return M.translation.copy(), (M.to_3x3() @ d).normalized()


def project(M, fx, p):
    q = M.inverted() @ Vector(p)
    return (W / 2 + fx * q.x / -q.z, H / 2 - fx * q.y / -q.z)


def local_tree(o, box=((-72, -58), (18, 29), (15.5, 24.5))):
    p = arrays(o)
    keep = np.all([(p[:, 0] > box[0][0]) & (p[:, 0] < box[0][1]), (np.abs(p[:, 1]) > box[1][0]),
                   (np.abs(p[:, 1]) < box[1][1]), (p[:, 2] > box[2][0]) & (p[:, 2] < box[2][1])], axis=0)
    me = o.data
    lv = np.empty(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv)
    ls = np.empty(len(me.polygons), dtype=np.int64); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), dtype=np.int64); me.polygons.foreach_get('loop_total', lt)
    kp = np.add.reduceat(keep[lv].astype(np.int64), ls) > 0
    polys = [lv[a:a + b].tolist() for a, b in zip(ls[kp], lt[kp])]
    return BVHTree.FromPolygons(p.tolist(), polys, all_triangles=False)


def contour(trees, M, fx, rows=range(554, 621), u0=640, u1=800, step=0.25):
    """Per row: outer (min u) and inner (max u) indicator edge; per column: top/bottom rows."""
    out = {}
    hit = {}
    for v in rows:
        line = []
        for k in range(int((u1 - u0) / step)):
            u = u0 + k * step
            o, d = ray(M, fx, u, v)
            best = (1e9, None)
            for n, t in trees.items():
                h = t.ray_cast(o, d)
                if h[0] is not None and h[3] < best[0]:
                    best = (h[3], n)
            line.append(best[1] == IND)
        line = np.array(line)
        if line.any():
            idx = np.nonzero(line)[0]
            out[v] = (u0 + idx[0] * step, u0 + idx[-1] * step)
        hit[v] = line
    return out


def cols(trees, M, fx, us=range(716, 800, 4), v0=540, v1=630, step=0.25):
    out = {}
    for u in us:
        line = []
        for k in range(int((v1 - v0) / step)):
            v = v0 + k * step
            o, d = ray(M, fx, u, v)
            best = (1e9, None)
            for n, t in trees.items():
                h = t.ray_cast(o, d)
                if h[0] is not None and h[3] < best[0]:
                    best = (h[3], n)
            line.append(best[1] == IND)
        idx = np.nonzero(line)[0]
        if len(idx):
            out[u] = (v0 + idx[0] * step, v0 + idx[-1] * step)
    return out


def trace():
    L = json.loads((REF / 'lines' / 'photo-front.json').read_text())['lines']['lamp_opening_R']['pts']
    s = W / 3410
    pts = [(u * s, v * s) for u, v in L]
    # outer (left) run: from the top-left corner down to the lower outer turn (u < 712)
    return [p for p in pts if p[0] < 712]


def seg_dist(p, a, b):
    p, a, b = map(np.array, (p, a, b))
    ab = b - a; t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-12), 0, 1)
    return float(np.linalg.norm(p - (a + t * ab)))


def poly_dist(p, poly):
    return min(seg_dist(p, poly[i], poly[i + 1]) for i in range(len(poly) - 1))


def row_u(poly, v):
    for a, b in zip(poly, poly[1:]):
        if (a[1] - v) * (b[1] - v) <= 0 and a[1] != b[1]:
            return a[0] + (v - a[1]) / (b[1] - a[1]) * (b[0] - a[0])
    return None


def outer_gate(c):
    T = sorted(trace(), key=lambda p: p[1])
    model = [(c[v][0], v) for v in sorted(c)]
    per = {}
    worst = 0.0
    for v in ROWS:
        if v not in c:
            return None, {v: 'missing'}
        a = poly_dist((c[v][0], v), T)
        ut = row_u(T, v)
        b = poly_dist((ut, v), model) if ut is not None else float('inf')
        per[v] = dict(model_u=c[v][0], trace_u=None if ut is None else round(ut, 1), mm=round(max(a, b) / PXMM, 3))
        worst = max(worst, a, b)
    return worst / PXMM, per


def pins(c, k, cb, kb):
    """Top/bottom rows on columns outside the wrap and the divider (inner end) per row; candidate vs base, mm."""
    dv = [abs(c[v][1] - cb[v][1]) for v in cb if v in c and 556 <= v <= 616]
    miss = sum(1 for v in cb if v not in c)
    top = [abs(k[u][0] - kb[u][0]) for u in kb if u in k]
    print('PIN top per column', {u: round(float(k[u][0] - kb[u][0]), 2) for u in kb if u in k}, flush=True)
    bot = [abs(k[u][1] - kb[u][1]) for u in kb if u in k]
    miss += sum(1 for u in kb if u not in k)
    r = dict(divider=max(dv) / PXMM, top=max(top) / PXMM, bottom=max(bot) / PXMM, missing=miss)
    r['pass'] = bool(miss == 0) and bool(max(r['divider'], r['top'], r['bottom']) <= 0.25)
    r = {k: float(v) if isinstance(v, np.floating) else v for k, v in r.items()}
    return r
    return r


def seated(ref_objs):
    """Indicator/frame vertices that touch a seat object in the reference (indices kept by the warp)."""
    trees = {n: local_tree(ref_objs[n]) for n in SEAT if n in ref_objs}
    sel = {}
    for n in (IND, FT, FL):
        p = arrays(ref_objs[n])
        idx = [i for i, q in enumerate(p) if q[0] > -67.5 and abs(q[1]) > 23]
        s = []
        for i in idx:
            d = min((trees[m].find_nearest(Vector(p[i]))[3] or 1e9) for m in trees if m != n)
            if d <= 0.05:
                s.append((i, d))
        sel[n] = s
    return sel


def seat_air(objs, sel):
    trees = {n: local_tree(objs[n]) for n in SEAT if n in objs}
    worst = 0.0
    for n, idx in sel.items():
        p = arrays(objs[n])
        for i, _ in idx:
            d = min((trees[m].find_nearest(Vector(p[i]))[3] or 1e9) for m in trees if m != n)
            if d > worst:
                worst = d; where = (n, i, [round(float(t), 3) for t in p[i]])
    print('SEAT worst', round(worst, 4), where, flush=True)
    return worst


def J(o):
    return o.item() if hasattr(o, 'item') else str(o)


def refit(sel, passes=3):
    """Close any seat gap the shear opened: move each seated vertex towards its nearest seat point by the gap growth."""
    moved = 0
    for _ in range(passes):
        trees = {n: local_tree(bpy.data.objects[n]) for n in SEAT if n in bpy.data.objects}
        for n, idx in sel.items():
            o = bpy.data.objects[n]; p = arrays(o)
            for i, d0 in idx:
                best = None
                for m in trees:
                    if m == n:
                        continue
                    h = trees[m].find_nearest(Vector(p[i]))
                    if h[0] is not None and (best is None or h[3] < best[3]):
                        best = h
                if best and best[3] > d0 + 0.005:
                    q = Vector(p[i]); p[i] = q + (best[0] - q).normalized() * (best[3] - d0); moved += 1
            o.data.vertices.foreach_set('co', p.ravel()); o.data.update()
    print('REFIT seated vertex moves', moved, flush=True)


def topo(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    r = (sum(e.is_boundary for e in bm.edges), sum(not e.is_manifold for e in bm.edges))
    bm.free(); return r


def selfx(o, box=((-71, -59), (20, 29), (16, 24))):
    bm = bmesh.new(); bm.from_mesh(o.data)
    if o.name == BODY:
        p = arrays(o)
        keep = ((p[:, 0] > box[0][0]) & (p[:, 0] < box[0][1]) & (np.abs(p[:, 1]) > box[1][0]) &
                (np.abs(p[:, 1]) < box[1][1]) & (p[:, 2] > box[2][0]) & (p[:, 2] < box[2][1]))
        me = o.data
        lv = np.empty(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv)
        ls = np.empty(len(me.polygons), dtype=np.int64); me.polygons.foreach_get('loop_start', ls)
        kp = np.minimum.reduceat(keep[lv].astype(np.int64), ls) > 0
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(~kp)[0]], context='FACES_ONLY')
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    t = BVHTree.FromBMesh(bm, epsilon=0.0)
    vs = [set(v.index for v in f.verts) for f in bm.faces]
    n = sum(1 for a, b in t.overlap(t) if a < b and not (vs[a] & vs[b]))
    bm.free(); return n


def snapshot():
    return {n: bpy.data.objects[n] for n in SEAT + (IND,) if n in bpy.data.objects}


def readout(tag):
    M, fx = camera()
    objs = snapshot()
    trees = {n: local_tree(o) for n, o in objs.items()}
    c = contour(trees, M, fx); k = cols(trees, M, fx)
    return c, k


def copy_state(names):
    keep = {}
    for n in names:
        o = bpy.data.objects[n]
        keep[n] = arrays(o).copy()
    return keep


def restore(keep):
    for n, p in keep.items():
        o = bpy.data.objects[n]; o.data.vertices.foreach_set('co', p.ravel()); o.data.update()


def cmd_build(out, variant):
    base_co = copy_state(WARPED)
    objs = snapshot()
    sel = seated(objs)
    print('SEATED verts', {n: len(v) for n, v in sel.items()}, flush=True)
    t0 = {n: topo(bpy.data.objects[n]) for n in WARPED}
    x0 = {n: selfx(bpy.data.objects[n]) for n in WARPED}
    cb, kb = readout('base')
    air0 = seat_air(objs, sel)
    M, fx = camera()
    res = {}

    def gates(label):
        c, k = readout(label)
        og, per = outer_gate(c)
        pn = pins(c, k, cb, kb)
        air = seat_air(snapshot(), sel)
        r = dict(outer_mm=og, outer_pass=og is not None and og <= 0.35, rows=per, pins=pn,
                 seat_air_mm=round(air, 4), seat_air_base_mm=round(air0, 4), seat_pass=air <= 0.05)
        print('GATES', label, json.dumps(r, default=J), flush=True)
        return r, c, k

    if variant in ('cand', 'all'):
        build_warp(SHIFT_GAIN)
        refit(sel)
        r, c, k = gates('cand')
        t1 = {n: topo(bpy.data.objects[n]) for n in WARPED}
        x1 = {n: selfx(bpy.data.objects[n]) for n in WARPED}
        r['topo'] = {n: [t0[n], t1[n]] for n in WARPED}; r['topo_pass'] = t0 == t1
        r['selfx'] = {n: [x0[n], x1[n]] for n in WARPED}; r['selfx_pass'] = all(x1[n] <= x0[n] for n in WARPED)
        r['contour'] = {v: c[v] for v in c}; r['base_contour'] = {v: cb[v] for v in cb}
        r['trace'] = trace()
        mv = {n: float(np.abs(arrays(bpy.data.objects[n]) - base_co[n]).max()) for n in WARPED}
        r['max_vertex_move_mm'] = mv
        res['cand'] = r
        print('GATE topo', r['topo'], 'PASS' if r['topo_pass'] else 'FAIL', flush=True)
        print('GATE selfx', r['selfx'], 'PASS' if r['selfx_pass'] else 'FAIL', flush=True)
        if variant == 'cand':
            bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
            print('SAVED', out, flush=True)
        cand_co = copy_state(WARPED)
        restore(base_co)
    if variant in ('unchanged', 'all'):
        r, *_ = gates('unchanged')
        r['must_fail'] = 'outer'; r['control_valid'] = not r['outer_pass']
        res['unchanged'] = r
        if variant == 'unchanged':
            bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    if variant in ('shift', 'all'):
        right = (M.to_3x3() @ Vector((1, 0, 0))).normalized()
        o = bpy.data.objects[IND]
        for v in o.data.vertices:
            s = 1 if v.co.y > 0 else -1
            v.co += Vector((right.x, s * right.y, right.z)) * 1.3
        o.data.update()
        r, *_ = gates('shift')
        r['must_fail'] = 'divider/seat'; r['control_valid'] = (not r['pins']['pass']) and not r['seat_pass']
        res['shift'] = r
        if variant == 'shift':
            bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
        restore(base_co)
    if variant == 'all':
        restore(cand_co)
        bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
        print('SAVED', out, flush=True)
    Path(out).with_suffix('.gates.json').write_text(json.dumps(res, indent=1, default=J))
    for n, r in res.items():
        print('SUMMARY', n, 'outer %.3f' % (r['outer_mm'] or -1), 'pins', r['pins'], 'air', r['seat_air_mm'],
              'valid' if r.get('control_valid', True) else 'CONTROL INVALID', flush=True)


def cmd_render(outdir, tag, gain=0.0):
    """Cams 2/10/11/7 at 1440 px and the photo-front camera (1440 x 960); optional warp gain for previews."""
    if gain:
        build_warp(gain)
    sc = bpy.context.scene
    sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'
    w0, h0 = sc.render.resolution_x, sc.render.resolution_y
    for f in (2, 10, 11, 7):
        sc.frame_set(f)
        sc.render.resolution_x = 1440; sc.render.resolution_y = round(h0 * 1440 / w0)
        sc.render.filepath = f'{outdir}/{tag}_c{f:02}.png'
        bpy.ops.render.render(write_still=True)
    j = json.loads((REF / 'cameras' / 'photo-front.json').read_text())
    from mathutils import Quaternion
    cd = bpy.data.cameras.new('pf'); co = bpy.data.objects.new('pf', cd); sc.collection.objects.link(co)
    co.matrix_world = Matrix.Translation(Vector(j['location'])) @ Quaternion(j['rotation_quat_wxyz']).to_matrix().to_4x4()
    cd.lens = j['lens_mm']; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = j['sensor_width_mm']
    cd.clip_start = 10; cd.clip_end = 2000
    for mk in list(sc.timeline_markers):
        sc.timeline_markers.remove(mk)
    sc.camera = co; sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.filepath = f'{outdir}/{tag}_pf.png'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', tag, flush=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'build':
        if len(a) > 3:
            SHIFT_GAIN = float(a[3])
        cmd_build(a[1], a[2] if len(a) > 2 else 'all')
    elif a[0] == 'render':
        cmd_render(a[1], a[2], float(a[3]) if len(a) > 3 else 0.0)
    elif a[0] == 'tune':
        M, fx = camera()
        print('PROJ known hit (676,571):', project(M, fx, (-63.978, 26.139, 20.180)), flush=True)
        base = copy_state(WARPED)
        for g in [float(x) for x in a[1:]]:
            if g:
                build_warp(g)
            c, k = readout('t')
            og, per = outer_gate(c)
            print('TUNE gain', g, 'outer', og, json.dumps(per), flush=True)
            restore(base)
    else:
        sys.exit('usage: build OUT.blend [all|cand|unchanged|shift] [gain]')
