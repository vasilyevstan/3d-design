"""Boot end form (R61): the boot end rebuilt as one surface swept from section curves, as in the owner's boot photographs.

    Blender -b BASE.blend --python-exit-code 1 -P bootform.py -- build OUT.blend [--report OUT.json]
    Blender -b BASE.blend --python-exit-code 1 -P bootform.py -- verify [OUT.json]      (build without saving)
    Blender -b X.blend    --python-exit-code 1 -P bootform.py -- check [OUT.json]

Applies the frozen solution held in agents/ref/bootform.npz (numbers in bootform.json): new coordinates for the boot-end
vertices of `body`, `seam_core` and `shut_gap`. No topology changes and no other object moves. Build order for a
candidate: Step 166 -> bootform.py -> paint2.py build OUT cand (the gloss is rebuilt from the new normals).

  sections: per y-station (0.05 mm, 0.0025 mm at |y| 19.25-19.7) the old section deck -> face is replaced by the deck
            (held to x 65, blended over 65-67) -> one circular roll of radius R(y) = 2.8 -> 1.13 at the side shut
            (k^2 law, k = |y|/19.8) -> a straight face leaning 10 deg (centre) -> 4.2 deg (shut) down to the old face
            at z 27.0-27.3, where it meets the untouched lower face. Vertices are carried by an anchor-normalised
            arc-length parameter (start x 62.5, deck x 67.5, face z 28.6, end); inside the side-shut trench (|y|
            19.70-20.25) the depth below the bridged surface is kept, so the shut keeps its section; elsewhere the old
            lid lip (Step 161) is flattened into the roll. The rebuilt sections fade back into the old quarter over
            |y| 22-23.5; outboard (|y| 21.2-24.6) the old side-outline hook is removed by the smallest convexity
            correction, and the old deck ripple at x 63.5-64.2, |y| 16.2-19.6 likewise.
  hip:      none (roll + face only). The tried diagonal hip (a plane chamfer with a smooth-min blend, from the lid
            corner down to the tail lamp's top outer corner) shaved the far quarter's top corner in the owner's rear-left
            views (far-corner gap 0.73/0.93 mm against Step 166's 0.49/0.66), so it is not applied; the quarter
            corner keeps its Step 166 plan angle (about 18 deg from vertical).
  shell:    the inner skin follows the outer displacement (smoothed on the inner mesh) and is pushed so that the wall is
            never thinner than min(Step 166 wall, 0.9 mm).

Ownership: the edit owns the boot-end vertices it moves. `build` refuses to run unless they hold the recorded Step 166
coordinates, and compares (geometry only: coordinates and topology, no UVs) what the edit owns or rests on with the
recorded manifest: body vertices at x >= 57.5 outside the moved set, and seam_core / shut_gap outside their moved sets.
Audit: no face newly inverted against the local surface (normal more than 110 deg from the vertex normals smoothed 3
rings, dot < -0.35; faces within +-0.35 of perpendicular are walls or trench corners whose side is undefined, and sign
changes there are reported, not counted; faces already inverted in Step 166 are reported); base-relative flips only on
faces that were walls of the removed lip (|n_base . n_local| <= 0.35) and no more than recorded; no real folds, no new
degenerate faces, non-manifold count unchanged; no new self overlaps (body, seam_core, shut_gap) and no new overlaps
between the moved body faces and seam_core, shut_gap, tub and the tail lamp / tail panel lenses; wall from the moved
outer skin to the inner skin >= 0.6 mm (print floor); every mesh object identical outside the moved vertices.
`check` verifies an opened file carries the solution exactly and repeats the audit.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
REF_PATH = HERE.parent / 'agents' / 'ref' / 'bootform.npz'
X_FIX = 57.5
OBJS = ('body', 'seam_core', 'shut_gap')
NEAR = ('tub', 'tail_lamp_p1_lens', 'tail_panel_p1_lens')
WALL_MIN = 0.6
WALL_DOT = 0.35


def coords(me):
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def faces(me):
    n = len(me.polygons)
    ls = np.zeros(n, np.int64)
    lt = np.zeros(n, np.int64)
    me.polygons.foreach_get('loop_start', ls)
    me.polygons.foreach_get('loop_total', lt)
    lv = np.zeros(len(me.loops), np.int64)
    me.loops.foreach_get('vertex_index', lv)
    return ls, lt, lv


def normals_areas(co, ls, lt, lv, sel):
    nrm = np.zeros((len(sel), 3))
    for k in range(lt[sel].max()):
        has = lt[sel] > k + 1
        a = co[lv[ls[sel]]]
        b = co[lv[ls[sel] + np.minimum(k, lt[sel] - 1)]]
        c = co[lv[ls[sel] + np.minimum(k + 1, lt[sel] - 1)]]
        nrm[has] += np.cross(b[has] - a[has], c[has] - a[has])
    area = np.linalg.norm(nrm, axis=1) / 2
    return nrm / np.maximum(area[:, None] * 2, 1e-30), area


def local_normals(me, co, ls, lt, lv, tf, rings=3):
    """per face in tf: the new local surface normal (area-weighted vertex normals, smoothed over `rings` edge rings)"""
    allf = np.arange(len(ls))
    nf, af = normals_areas(co, ls, lt, lv, allf)
    vn = np.zeros((len(co), 3))
    np.add.at(vn, lv, np.repeat(nf * af[:, None], lt, axis=0))
    ev = np.zeros(len(me.edges) * 2, np.int64)
    me.edges.foreach_get('vertices', ev)
    e0, e1 = ev[0::2], ev[1::2]
    for _ in range(rings):
        acc = vn.copy()
        np.add.at(acc, e0, vn[e1])
        np.add.at(acc, e1, vn[e0])
        vn = acc / np.maximum(np.linalg.norm(acc, axis=1), 1e-30)[:, None]
    fr = np.add.reduceat(vn[lv], ls)[tf]
    return fr / np.maximum(np.linalg.norm(fr, axis=1), 1e-30)[:, None]


def overlaps(co_a, polys_a, co_b=None, polys_b=None):
    ta = BVHTree.FromPolygons(co_a.tolist(), polys_a)
    if co_b is None:
        sa = [set(p) for p in polys_a]
        return sum(1 for i, j in ta.overlap(ta) if i < j and not (sa[i] & sa[j]))
    return len(ta.overlap(BVHTree.FromPolygons(co_b.tolist(), polys_b)))


def real_folds(me, tf, nb, nn):
    """Edges whose two faces agreed in the base (normal dot > .1) and now oppose (< -.1)."""
    ei = np.zeros(len(me.loops), np.int64)
    me.loops.foreach_get('edge_index', ei)
    ls, lt, _ = faces(me)
    fe = np.concatenate([ei[ls[f]:ls[f] + lt[f]] for f in tf])
    ff = np.repeat(np.arange(len(tf)), lt[tf])
    o = np.argsort(fe, kind='stable')
    fe, ff = fe[o], ff[o]
    same = fe[1:] == fe[:-1]
    p, q = ff[:-1][same], ff[1:][same]
    return int((((nb[p] * nb[q]).sum(1) > .1) & ((nn[p] * nn[q]).sum(1) < -.1)).sum())


def non_manifold(me):
    ei = np.zeros(len(me.loops), np.int64)
    me.loops.foreach_get('edge_index', ei)
    return int((np.bincount(ei, minlength=len(me.edges)) != 2).sum())


def mesh_hash(ob, skip=None):
    me = ob.data
    co = coords(me)
    if skip is not None:
        keep = np.ones(len(co), bool)
        keep[skip] = False
        co = co[keep]
    h = hashlib.sha256(np.ascontiguousarray(co).tobytes())
    mi = np.zeros(len(me.polygons), np.int32)
    me.polygons.foreach_get('material_index', mi)
    h.update(mi.tobytes())
    h.update('|'.join(m.name if m else '' for m in me.materials).encode())
    for uv in me.uv_layers:
        a = np.zeros(len(me.loops) * 2, np.float32)
        uv.data.foreach_get('uv', a)
        h.update(uv.name.encode() + a.tobytes())
    return [len(me.vertices), len(me.edges), len(me.polygons), h.hexdigest()]


def geo_hash(me, keep):
    """coordinates of the kept vertices and the face topology (no UVs, no materials)"""
    co = coords(me)
    ls, lt, lv = faces(me)
    sel = np.where(keep)[0]
    h = hashlib.sha256(sel.astype(np.int64).tobytes() + np.ascontiguousarray(co[sel]).tobytes())
    h.update(lt.tobytes() + lv.tobytes())
    return [len(me.vertices), len(me.edges), len(me.polygons), h.hexdigest()]


def full_manifest(ref):
    """Every mesh object, the moved vertices left out (used before/after a build)."""
    return {ob.name: mesh_hash(ob, ref['idx_' + ob.name] if ob.name in OBJS else None)
            for ob in sorted(bpy.data.objects, key=lambda o: o.name) if ob.type == 'MESH'}


def owned_manifest(ref):
    """What the edit owns or rests on (geometry only): body x >= X_FIX and seam_core / shut_gap, moved vertices left out."""
    out = {}
    for name in OBJS:
        me = bpy.data.objects[name].data
        co = coords(me)
        keep = co[:, 0] >= X_FIX if name == 'body' else np.ones(len(co), bool)
        keep[ref['idx_' + name]] = False
        out[name] = geo_hash(me, keep)
    return out


def apply(ref, expect):
    """{name: (base, new)} if every edited object holds the `expect` ('old' or 'new') coordinates, else None"""
    out = {}
    for name in OBJS:
        me = bpy.data.objects[name].data
        co = coords(me)
        idx = ref['idx_' + name]
        if len(co) <= idx.max() or not np.array_equal(co[idx], ref[f'{expect}_{name}']):
            return None
        base, new = co.copy(), co.copy()
        base[idx], new[idx] = ref['old_' + name], ref['new_' + name]
        out[name] = (base, new)
    return out


def polys_of(ls, lt, lv, sel):
    return [list(lv[ls[f]:ls[f] + lt[f]]) for f in sel]


def wall(ref, co):
    """min distance from the moved outer skin to the inner skin of the boot end"""
    inner = ref['wall_inner']
    kd = KDTree(len(inner))
    for i, p in zip(inner, co[inner]):
        kd.insert(p.tolist(), int(i))
    kd.balance()
    return float(min(kd.find(p.tolist())[2] for p in co[ref['wall_outer']]))


def audit(ref, st):
    rep = {'fail': []}
    base, new = st['body']
    me = bpy.data.objects['body'].data
    moved = np.abs(new - base).max(1) > 0
    bad_x = int((moved & ((base[:, 0] < X_FIX) | (new[:, 0] < X_FIX))).sum())
    ls, lt, lv = faces(me)
    fm = np.add.reduceat(moved[lv].astype(np.int64), ls)
    tf = np.where(fm > 0)[0]
    nb, ab = normals_areas(base, ls, lt, lv, tf)
    nn, an = normals_areas(new, ls, lt, lv, tf)
    loc = local_normals(me, new, ls, lt, lv, tf)
    db, dn = (nb * local_normals(me, base, ls, lt, lv, tf)).sum(1), (nn * loc).sum(1)
    inv_b, inv_n = db < -WALL_DOT, (dn < -WALL_DOT) & (an > 1e-12)
    inverted, inverted_base = int((inv_n & ~inv_b).sum()), int(inv_b.sum())
    sign_only = int(((dn < 0) & (db >= 0) & ~inv_n).sum())
    flip = (nb * nn).sum(1) < 0
    wall_like = np.abs((nb * loc).sum(1)) <= WALL_DOT
    flips, flips_bad = int(flip.sum()), int((flip & ~wall_like).sum())
    deg_b, deg_n = int((ab < 1e-9).sum()), int((an < 1e-9).sum())
    folds = real_folds(me, tf, nb, nn)
    polys = polys_of(ls, lt, lv, tf)
    ov_b, ov_n = overlaps(base, polys), overlaps(new, polys)
    nm = non_manifold(me)
    w_b, w_n = wall(ref, base), wall(ref, new)
    rep['body'] = dict(moved=int(moved.sum()), max_disp=float(np.linalg.norm(new - base, axis=1).max()),
                       moved_below_xfix=bad_x, faces=int(len(tf)), inverted=inverted, inverted_base=inverted_base,
                       corner_sign_only=sign_only, flips_base_relative=flips,
                       flips_not_lip_wall=flips_bad, real_folds=folds, degenerate_base=deg_b, degenerate_new=deg_n,
                       non_manifold=nm, self_overlap_base=ov_b, self_overlap_new=ov_n, wall_base=w_b, wall_new=w_n)
    if bad_x:
        rep['fail'].append(f'{bad_x} moved vertices at x<{X_FIX}')
    if inverted:
        rep['fail'].append(f'{inverted} faces newly inverted against the local surface')
    if flips_bad:
        rep['fail'].append(f'{flips_bad} base-relative flips that were not lip walls')
    if flips > int(ref['flips_base_relative']):
        rep['fail'].append(f'base-relative flips {flips} > recorded {int(ref["flips_base_relative"])}')
    if folds:
        rep['fail'].append(f'{folds} real folds')
    if deg_n > deg_b:
        rep['fail'].append(f'degenerate faces {deg_b}->{deg_n}')
    if nm != int(ref['non_manifold_body']):
        rep['fail'].append(f'non-manifold edges {int(ref["non_manifold_body"])}->{nm}')
    if ov_n > ov_b:
        rep['fail'].append(f'self overlaps {ov_b}->{ov_n}')
    if w_n < min(w_b, WALL_MIN):
        rep['fail'].append(f'wall {w_n:.3f} < {min(w_b, WALL_MIN):.3f}')
    for name in OBJS[1:]:
        sb, sn = st[name]
        sme = bpy.data.objects[name].data
        sls, slt, slv = faces(sme)
        sm = np.abs(sn - sb).max(1) > 0
        stf = np.where(np.add.reduceat(sm[slv].astype(np.int64), sls) > 0)[0]
        snb, sab = normals_areas(sb, sls, slt, slv, stf)
        snn, san = normals_areas(sn, sls, slt, slv, stf)
        sp = polys_of(sls, slt, slv, np.arange(len(sls)))
        r = dict(moved=int(sm.sum()), max_disp=float(np.linalg.norm(sn - sb, axis=1).max()),
                 flips=int(((snb * snn).sum(1) < 0).sum()), real_folds=real_folds(sme, stf, snb, snn),
                 degenerate_base=int((sab < 1e-9).sum()), degenerate_new=int((san < 1e-9).sum()),
                 self_overlap_base=overlaps(sb, sp), self_overlap_new=overlaps(sn, sp),
                 body_overlap_base=overlaps(base, polys, sb, sp), body_overlap_new=overlaps(new, polys, sn, sp))
        rep[name] = r
        if r['flips'] or r['real_folds'] or r['degenerate_new'] > r['degenerate_base']:
            rep['fail'].append(f'{name}: flips {r["flips"]}, folds {r["real_folds"]}, degenerate '
                               f'{r["degenerate_base"]}->{r["degenerate_new"]}')
        if r['self_overlap_new'] > r['self_overlap_base']:
            rep['fail'].append(f'{name} self overlaps {r["self_overlap_base"]}->{r["self_overlap_new"]}')
        if r['body_overlap_new'] > r['body_overlap_base']:
            rep['fail'].append(f'body/{name} overlaps {r["body_overlap_base"]}->{r["body_overlap_new"]}')
    for name in NEAR:
        ob = bpy.data.objects[name]
        oco = coords(ob.data)
        ols, olt, olv = faces(ob.data)
        op = polys_of(ols, olt, olv, np.arange(len(ols)))
        xb, xn = overlaps(base, polys, oco, op), overlaps(new, polys, oco, op)
        rep['body_' + name] = [xb, xn]
        if xn > xb:
            rep['fail'].append(f'body/{name} overlaps {xb}->{xn}')
    rep['PASS'] = not rep['fail']
    return rep


def owned_ok(ref, rep):
    rep['owned_unchanged'] = owned_manifest(ref) == json.loads(str(ref['owned']))
    if not rep['owned_unchanged']:
        rep['fail'].append('owned region / seam_core / shut_gap differs from the recorded base')


def finish(rep, report):
    rep['PASS'] = not rep['fail']
    print(json.dumps(rep), flush=True)
    if report:
        Path(report).write_text(json.dumps(rep, indent=1))


def build(ref, out, report):
    man0 = full_manifest(ref)
    st = apply(ref, 'old')
    if st is None:
        sys.exit('base does not match the reference (boot end of Step 166 required)')
    rep = {'fail': []}
    owned_ok(ref, rep)
    for name in OBJS:
        me = bpy.data.objects[name].data
        me.vertices.foreach_set('co', st[name][1].ravel())
        me.update()
    a = audit(ref, st)
    rep['audit'] = a
    rep['fail'] += a['fail']
    rep['outside_unchanged'] = full_manifest(ref) == man0
    if not rep['outside_unchanged']:
        rep['fail'].append('change outside the moved vertices')
    finish(rep, report)
    if rep['fail']:
        sys.exit('audit failed: ' + '; '.join(rep['fail']))
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()))
        print('SAVED', out, flush=True)


def check(ref, report):
    rep = {'fail': []}
    st = apply(ref, 'new')
    if st is None:
        rep['fail'].append('boot end deviates from the solution')
    owned_ok(ref, rep)
    if st is not None:
        a = audit(ref, st)
        rep['audit'] = a
        rep['fail'] += a['fail']
    finish(rep, report)
    if rep['fail']:
        sys.exit('check failed')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    rp = a[a.index('--report') + 1] if '--report' in a else None
    REF = np.load(a[a.index('--ref') + 1] if '--ref' in a else REF_PATH)
    pos = [x for i, x in enumerate(a[1:], 1) if not x.startswith('--') and a[i - 1] not in ('--report', '--ref')]
    if a[0] == 'build':
        build(REF, pos[0], rp)
    elif a[0] == 'verify':
        build(REF, None, pos[0] if pos else rp)
    elif a[0] == 'check':
        check(REF, pos[0] if pos else rp)
    else:
        sys.exit('usage: build OUT.blend | verify | check  [--report R.json] [--ref REF.npz]')
