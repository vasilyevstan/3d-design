"""Boot edge (R63 BOOT): the rear edge of the lid and of the quarter tops beside it made a tight corner.

    Blender -b BASE.blend --python-exit-code 1 -P bootedge.py -- build OUT.blend [VARIANT] [--report OUT.json]
    Blender -b BASE.blend --python-exit-code 1 -P bootedge.py -- verify [VARIANT] [--report OUT.json]   (no save)
    Blender -b BASE.blend --python-exit-code 1 -P bootedge.py -- mkref                    (prints the base sha)

Step 168 rolls the deck into the rear face with a radius of about 5 mm (lid and quarter tops, |y| <= 24); the owner's
photos show a corner of about 0.6 mm (r63/boot/TARGETS.md T2, T3, T6). Per section y (x-z plane) the new outer
surface is the union of the old surface and a wedge:
  face   L2: x = x_f + lean (28 - z), fitted on the old face over z `face_fit` and extended up;
  corner C(y) on L2 at z_c = zc0 + (zc1 - zc0) (|y| / zc_a)^2 (TARGETS T2 at the centre, T3 at the side shut);
  deck   L1: the tangent from C to the old deck profile (the deck forward of the tangent point is untouched);
  round  the L1/L2 corner rounded with R (exact for lines); the union is taken with a C1 ramp of width `ramp`.
  fair   (preview 4) C, the slope of L1 and the lean of L2 are Gaussian-smoothed over y (sigma `y_smooth`), blended in
         over |y| in `y_smooth_a`: the side apex switches in at |y| ~ 19 and kinked the edge highlight near the shut.
The new depth along d = (1, 0, 1)/sqrt 2 is tabulated over (y, w) (w the in-plane coordinate) from the old outer
skin. Every vertex of body within `skin_depth` of the old outer skin, and every vertex of seam_core and shut_gap, in
the region, is moved along d by W (t_new - t_old)(y, w): the shut grooves move rigidly with the skin, so their
sections are kept; across the groove bands the table is interpolated in y between the two lips. W = 1 for
|y| <= y_full, smoothstep to 0 by y_end; nothing moves below z_lo (lamps, collars, tail panel and the quarter sides
below the shoulder stay at Step 168). The inner skin is not moved: the wall only thickens.
Numbers in agents/ref/bootedge.json.

Base check: the region's body vertices must hold the recorded Step 168 coordinates (sha).
Audit: no inverted face (moved faces keep their normal within 90 deg), no fold (edge-adjacent moved faces that were
< 30 deg apart end > 60 deg apart), no degenerate face, no skin vertex moved inward, no new overlaps of the moved body
faces with tub and the lamp lenses.

Variants (controls; never shipped): ctl_dent (a 0.15 mm dent pressed into the new edge at y 8), ctl_flip (30 moved
faces inverted), ctl_in (the moved region pushed 0.3 mm in).
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
try:
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parent / 'agents' / 'ref' / 'bootedge.json'
CFG = json.loads(REF.read_text())
if '--dump' in sys.argv:
    CFG['dump'] = sys.argv[sys.argv.index('--dump') + 1]
P = CFG['design']
S2 = np.sqrt(2.0)
D = np.array([1.0, 0.0, 1.0]) / S2
E = np.array([-1.0, 0.0, 1.0]) / S2
MOVE = ('body', 'seam_core', 'shut_gap')
NEAR = ('tub', 'tail_lamp_p1_lens', 'tail_panel_p1_lens')


def sstep(e0, e1, v):
    t = np.clip((np.asarray(v, float) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ramp(d, k):
    """C1 max(d, 0)"""
    d = np.asarray(d, float)
    return np.where(d >= k, d, np.where(d <= -k, 0.0, (d + k) ** 2 / (4 * k)))


def wcoord(p):
    return p[..., 0] * E[0] + p[..., 2] * E[2]


def tcoord(p):
    return p[..., 0] * D[0] + p[..., 2] * D[2]


def xz(w, t):
    return (t - w) / S2, (t + w) / S2


def world_co(ob):
    me = ob.data; M = np.array(ob.matrix_world)
    c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
    return c @ M[:3, :3].T + M[:3, 3]


def topo(me):
    nf = len(me.polygons)
    ls = np.empty(nf, np.int64); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(nf, np.int64); me.polygons.foreach_get('loop_total', lt)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    return ls, lt, lv


def region_mask(co):
    R = P['region']
    return (co[:, 0] >= R['x_min']) & (np.abs(co[:, 1]) <= R['a_max']) & (co[:, 2] >= R['z_min'])


def sha_coords(co):
    c = np.round(np.asarray(co, float), 5); c = c[np.lexsort(c.T[::-1])]
    return hashlib.sha256(c.tobytes()).hexdigest()


def sub_bvh(co, ls, lt, lv, faces):
    pl = [lv[ls[f]:ls[f] + lt[f]].tolist() for f in faces]
    vv = np.unique(np.concatenate(pl)); rm = np.full(len(co), -1); rm[vv] = np.arange(len(vv))
    return BVHTree.FromPolygons(co[vv].tolist(), [[int(rm[v]) for v in p] for p in pl])


def old_table(bvh):
    """t of the old outer skin over the (y, w) grid (NaN where the ray misses)"""
    G = P['grid']
    ys = np.round(np.arange(-G['a'], G['a'] + 1e-9, G['dy']), 6)
    ws = np.arange(G['w0'], G['w1'] + 1e-9, G['dw'])
    T = np.full((len(ys), len(ws)), np.nan)
    dn = Vector((-D).tolist())
    for i, y in enumerate(ys):
        for j, w in enumerate(ws):
            o = Vector((w * E[0] + 200.0 * D[0], y, w * E[2] + 200.0 * D[2]))
            h = bvh.ray_cast(o, dn, 400.0)
            if h[0] is not None:
                T[i, j] = (h[0][0] + h[0][2]) / S2
    return ys, ws, T


def bridge_grooves(ys, T):
    """inside the groove bands replace the table by the linear interpolation of the two lips"""
    g0, g1 = P['groove']
    out = T.copy()
    for s in (-1, 1):
        a, b = sorted((int(np.argmin(np.abs(ys - s * g0))), int(np.argmin(np.abs(ys - s * g1)))))
        for i in range(a + 1, b):
            f = (i - a) / (b - a)
            out[i] = (1 - f) * T[a] + f * T[b]
    return out


def section_design(y, ws, t_old, fix=None):
    """new t over ws for one section (t_old NaN = no skin); fix: apex (xc, zc) and slopes (m, lean) smoothed over y
    (y_smooth), replacing this section's own (the deck contact xT stays the section's own)"""
    ok = ~np.isnan(t_old)
    if ok.sum() < 20:
        return t_old.copy(), None
    x, z = xz(ws[ok], t_old[ok])
    fm = (z >= P['face_fit'][0]) & (z <= P['face_fit'][1])
    if fm.sum() < 5:
        return t_old.copy(), None
    A = np.c_[np.ones(fm.sum()), 28.0 - z[fm]]
    xf, lean = np.linalg.lstsq(A, x[fm], rcond=None)[0]
    # deck L1: the old deck's tangent line at deck_dx forward of the face top, lifted to touch the deck from above
    # (the deck carries flat to the edge); apex C = L1 x L2
    xg = xf + lean * (28.0 - P['z_face_top'])
    xt0 = xg - P['deck_dx']
    win = (np.abs(x - xt0) <= P['deck_half']) & (z > P['face_fit'][1])
    if win.sum() < 5:
        return t_old.copy(), None
    m = float(np.polyfit(x[win], z[win], 1)[0])
    zd = float(np.max(z[win] - m * x[win]))           # L1: z = zd + m x, supporting over the window
    kT = int(np.argmax(np.where(win, z - m * x, -np.inf))); xT = float(x[kT])
    # intersection with L2: x = xf + lean (28 - z)
    zc = (zd + m * (xf + 28.0 * lean)) / (1.0 + m * lean)
    xc = xf + lean * (28.0 - zc)
    if not (xT < xc - 0.3):
        return t_old.copy(), None
    # at the sides the photos hold the corner higher (T3): apex zs(y) on L2, capped at zs_lift over the old deck
    # zs_dx forward of it, and L1 the tangent from that apex to the old deck, when that apex is the higher one
    zs = P['zs0'] + (P['zs1'] - P['zs0']) * sstep(P['zs_a'][0], P['zs_a'][1], abs(y))
    xs = xf + lean * (28.0 - zs)
    o = np.argsort(x)
    zcap = float(np.interp(xs - P['zs_dx'], x[o], z[o])) + P['zs_lift']
    if zcap < zs:
        zs = zcap; xs = xf + lean * (28.0 - zs)
    if zs > zc:
        dm = (x < xs - 0.05) & (z > zs - 1.5)
        if dm.sum() >= 5:
            m_i = (z[dm] - zs) / (x[dm] - xs)
            k = int(np.argmin(m_i))
            zc, xc, m, xT = float(zs), float(xs), float(m_i[k]), float(x[dm][k])
    if fix is not None:
        xc, zc, m, lean = fix[:4]
    n1 = np.array([-m, 1.0]) / np.hypot(m, 1.0)          # L1 outward (up)
    n2 = np.array([1.0, lean]) / np.hypot(1.0, lean)     # L2 outward (rear)
    R = P['R']
    w = ws.copy(); tb = np.nan_to_num(t_old, nan=0.0)

    # exact round: the circle of radius R inside both lines, tangent to both
    Nm = np.array([n1, n2])
    cc = np.array([xc, zc]) - np.linalg.solve(Nm, np.array([R, R]))
    Ninv = np.linalg.inv(Nm.T)

    def g(t):
        px, pz = xz(w, t)
        fa = (px - xc) * n1[0] + (pz - zc) * n1[1]
        fb = (px - xc) * n2[0] + (pz - zc) * n2[1]
        rx, rz = px - cc[0], pz - cc[1]
        al = Ninv[0, 0] * rx + Ninv[0, 1] * rz; be = Ninv[1, 0] * rx + Ninv[1, 1] * rz
        cone = (al >= 0) & (be >= 0)
        return np.where(cone, np.hypot(rx, rz) - R, np.maximum(fa, fb))
    lo, hi = tb - 3.0, tb + 3.0
    valid = ok & (g(lo) <= 0) & (g(hi) >= 0)
    for _ in range(44):
        mid = 0.5 * (lo + hi); gm = g(mid)
        hi = np.where(gm > 0, mid, hi); lo = np.where(gm > 0, lo, mid)
    px, pz = xz(w, lo)
    valid &= px >= xT
    d = np.where(valid, lo - tb, -1.0)
    _, zz = xz(w, tb)
    Wz = sstep(P['z_lo'], P['z_lo'] + P['z_ramp'], zz)
    t_new = np.where(ok, tb + Wz * ramp(d, P['ramp']), np.nan)
    info = dict(y=float(y), xf=round(float(xf), 3), lean=round(float(lean), 4), zc=round(float(zc), 3),
                xc=round(float(xc), 3), m=round(float(m), 4), xT=round(float(xT), 3),
                fill_max=round(float(np.nanmax(t_new - t_old)), 3))
    return t_new, info


def design_table(ys, ws, Tb, variant):
    dT = np.zeros_like(Tb); infos = []
    fixes = [None] * len(ys)
    if P.get('y_smooth', 0) > 0:
        # the apex and tangent lines vary per section (the side apex branch switches in at |y| ~ 19, a kink in the
        # edge highlight): smooth them over y so the edge runs fair along its length
        keys = ('xc', 'zc', 'm', 'lean', 'xT')
        raw = np.full((len(ys), len(keys)), np.nan)
        for i, y in enumerate(ys):
            if abs(y) <= P['y_end']:
                _, info = section_design(y, ws, Tb[i])
                if info:
                    raw[i] = [info[k] for k in keys]
        ok = ~np.isnan(raw[:, 0])
        for i, y in enumerate(ys):
            if ok[i]:
                wgt = np.exp(-0.5 * ((ys[ok] - y) / P['y_smooth']) ** 2)
                a0, a1, a2, a3 = P['y_smooth_a']
                b = sstep(a0, a1, abs(y)) * (1 - sstep(a2, a3, abs(y)))
                fixes[i] = tuple(raw[i] + b * ((wgt[:, None] * raw[ok]).sum(0) / wgt.sum() - raw[i]))
    for i, y in enumerate(ys):
        if abs(y) > P['y_end']:
            continue
        tn, info = section_design(y, ws, Tb[i], fixes[i])
        dT[i] = np.nan_to_num(tn - Tb[i], nan=0.0) * (1 - sstep(P['y_full'], P['y_end'], abs(y)))
        if info:
            infos.append(info)
    if variant == 'ctl_dent':
        c = P['ctl']['dent']
        for i, y in enumerate(ys):
            if abs(y - c['y']) < c['half']:
                dT[i] -= c['depth'] * (1 - abs(y - c['y']) / c['half']) * (dT[i] > 0.02)
    if variant == 'ctl_in':
        dT = np.where(dT > 0.01, -0.3, dT)
    return dT, infos


def interp2(ys, ws, F, y, w):
    fy = np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.000001)
    fw = np.clip((w - ws[0]) / (ws[1] - ws[0]), 0, len(ws) - 1.000001)
    i = fy.astype(int); j = fw.astype(int); a = fy - i; b = fw - j
    return ((1 - a) * (1 - b) * F[i, j] + a * (1 - b) * F[i + 1, j] + (1 - a) * b * F[i, j + 1] + a * b * F[i + 1, j + 1])


def face_normals(ls, lt, lv, co):
    a = co[lv[ls]]; b = co[lv[ls + 1]]; c = co[lv[ls + lt - 1]]
    n = np.cross(b - a, c - a); L = np.linalg.norm(n, axis=1)
    return n / (L[:, None] + 1e-30), L


def apply(variant):
    obs = {n: bpy.data.objects[n] for n in MOVE}
    for ob in obs.values():
        assert not ob.modifiers and np.allclose(np.array(ob.matrix_world), np.eye(4)), ob.name
    body = obs['body']; me = body.data
    co = world_co(body)
    rm = region_mask(co)
    sha = sha_coords(co[rm])
    if CFG['base'].get('sha') and sha != CFG['base']['sha']:
        sys.exit('bootedge: base check failed: region sha %s != recorded %s' % (sha[:12], CFG['base']['sha'][:12]))
    ls, lt, lv = topo(me)
    fm = np.maximum.reduceat(rm[lv].astype(np.int8), ls).astype(bool)
    ys, ws, T = old_table(sub_bvh(co, ls, lt, lv, np.where(fm)[0]))
    Tb = bridge_grooves(ys, T)
    dT, infos = design_table(ys, ws, Tb, variant)
    if CFG.get('dump'):
        np.savez(CFG['dump'], ys=ys, ws=ws, T=T, Tb=Tb, dT=dT)
    rep = dict(variant=variant, base_sha=sha, region_n=int(rm.sum()),
               sections=[s for s in infos if abs(round(s['y'] * 10) % 20) == 0],
               table_max=float(dT.max()), table_min=float(dT.min()))
    moved = {}
    for n, ob in obs.items():
        c = world_co(ob)
        idx = np.where(region_mask(c))[0]
        p = c[idx]
        dd = interp2(ys, ws, dT, p[:, 1], wcoord(p))
        if n == 'body':
            depth = interp2(ys, ws, np.nan_to_num(Tb, nan=-1e3), p[:, 1], wcoord(p)) - tcoord(p)
            dd = np.where(depth < P['skin_depth'], dd, 0.0)
        keep = np.abs(dd) > 1e-6
        idx, dd = idx[keep], dd[keep]
        before = c.copy()
        c[idx] += dd[:, None] * D[None, :]
        ob.data.vertices.foreach_set('co', c.ravel())
        ob.data.update()
        moved[n] = dict(idx=idx, before=before, dd=dd)
        rep['moved_' + n] = int(len(idx))
        rep['move_range_' + n] = [round(float(dd.min()), 4), round(float(dd.max()), 4)] if len(dd) else [0, 0]
    if variant == 'ctl_flip':
        me = bpy.data.objects['body'].data
        moved['body']['topo0'] = topo(me)
        mv = np.zeros(len(me.vertices), bool); mv[moved['body']['idx']] = True
        k = 0
        for f in me.polygons:
            if k >= 30:
                break
            if mv[f.vertices[0]] and f.index % 97 == 0:
                f.flip(); k += 1
        me.update(); rep['ctl_flipped'] = k
    return rep, moved


def audit(rep, moved):
    fails = []
    me = bpy.data.objects['body'].data
    ls, lt, lv = topo(me)
    mb = moved['body']
    co_new = world_co(bpy.data.objects['body'])
    n1, L1 = face_normals(*mb.get('topo0', (ls, lt, lv)), mb['before'])
    if rep['variant'] == 'ctl_flip':
        ls2, lt2, lv2 = topo(me); n2, L2 = face_normals(ls2, lt2, lv2, co_new)
    else:
        n2, L2 = face_normals(ls, lt, lv, co_new)
    vm = np.zeros(len(co_new), bool); vm[mb['idx']] = True
    fm = np.maximum.reduceat(vm[lv].astype(np.int8), ls).astype(bool)
    f = np.where(fm & (L1 > 1e-12))[0]
    dots = (n1[f] * n2[f]).sum(1)
    inv = int((dots < 0).sum()); deg = int((L2[f] < 1e-12).sum())
    rep.update(faces_moved=int(len(f)), inverted=inv, degenerate=deg,
               max_turn_deg=float(np.degrees(np.arccos(np.clip(dots.min(), -1, 1)))) if len(f) else 0.0)
    le = np.empty(len(me.loops), np.int64); me.loops.foreach_get('edge_index', le)
    fi = np.repeat(np.arange(len(ls)), lt)
    lm = fm[fi]
    e, ff = le[lm], fi[lm]
    o = np.argsort(e, kind='stable'); e, ff = e[o], ff[o]
    same = e[1:] == e[:-1]
    pa, pb = ff[:-1][same], ff[1:][same]
    ok = (L1[pa] > 1e-12) & (L1[pb] > 1e-12)
    pa, pb = pa[ok], pb[ok]
    d_old = (n1[pa] * n1[pb]).sum(1); d_new = (n2[pa] * n2[pb]).sum(1)
    smooth = d_old > np.cos(np.radians(30))
    folds = int((smooth & (d_new < 0.5)).sum())
    rep['folds'] = folds
    rep['max_dihedral_smooth_new_deg'] = float(np.degrees(np.arccos(np.clip(d_new[smooth].min(), -1, 1)))) if smooth.any() else 0.0
    inward = int((mb['dd'] < -1e-4).sum())
    rep['skin_moved_inward'] = inward
    if inv:
        fails.append('%d inverted faces' % inv)
    if deg:
        fails.append('%d degenerate faces' % deg)
    if folds:
        fails.append('%d folds' % folds)
    if inward:
        fails.append('%d skin vertices moved inward (min %.3f)' % (inward, float(mb['dd'].min())))
    if len(f):
        tn = sub_bvh(co_new, ls, lt, lv, f); to = sub_bvh(mb['before'], ls, lt, lv, f)
        ov = {}
        for n in NEAR:
            ob = bpy.data.objects[n]; c2 = world_co(ob); a2, b2, v2 = topo(ob.data)
            bv = sub_bvh(c2, a2, b2, v2, np.arange(len(a2)))
            ov[n] = [len(to.overlap(bv)), len(tn.overlap(bv))]
            if ov[n][1] > ov[n][0]:
                fails.append('overlaps %s %d -> %d' % (n, ov[n][0], ov[n][1]))
        rep['overlaps_old_new'] = ov
    rep['fail'] = fails
    return rep


def run(out, variant, report):
    rep, moved = apply(variant)
    rep = audit(rep, moved)
    print('BOOTEDGE', json.dumps({k: v for k, v in rep.items() if k != 'sections'}), flush=True)
    for s in rep['sections']:
        print('SEC', json.dumps(s), flush=True)
    if report:
        Path(report).write_text(json.dumps(rep, indent=1))
    if rep['fail'] and variant == 'cand':
        sys.exit('bootedge audit failed: ' + '; '.join(rep['fail']))
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)


def main(argv):
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    report = None
    if '--dump' in args:
        i = args.index('--dump'); del args[i:i + 2]
    if '--report' in args:
        i = args.index('--report'); report = args[i + 1]; del args[i:i + 2]
    cmd = args[0]
    if cmd == 'build':
        run(args[1], args[2] if len(args) > 2 else 'cand', report)
    elif cmd == 'verify':
        run(None, args[1] if len(args) > 1 else 'cand', report)
    elif cmd == 'mkref':
        co = world_co(bpy.data.objects['body'])
        print('BOOTEDGE_REF', sha_coords(co[region_mask(co)]), flush=True)
    else:
        sys.exit('unknown command ' + cmd)


if __name__ == '__main__' and bpy is not None:
    main(sys.argv)
