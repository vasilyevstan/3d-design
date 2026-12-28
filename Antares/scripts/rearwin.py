"""Rear-window lower edge (Step 160): the glass foot moved aft onto the true edge traced in two of the owner's
photographs, flush on the deck, with no twin line under the glass edge.

    Blender -b BASE.blend --python-exit-code 1 -P rearwin.py -- build OUT.blend [--report OUT.json]
    Blender -b X.blend    --python-exit-code 1 -P rearwin.py -- check [OUT.json]

Applies the frozen solution held in agents/ref/rearwin.npz: new coordinates for the `body`, `tub` and `rear surround`
vertices around the glass bottom (x 40.8-60, |y| <= 21.9, z > 29.5). It was built in three passes:
  1. transport: every vertex is carried fore-aft by one plan field dx(x, |y|) (no lateral motion, so the plan map cannot
     fold), C2 quintic rise from 6 mm ahead of the old glass end to the sill and C2 decay aft to zero ahead of the seam
     core, which does not move. The sill travel follows the traced edge (x per |y|, corner at the three-view point) and
     is Lipschitz-limited near the corner, then smoothed across |y| so the edge is one curve without a kink where the
     corner limit takes over;
  2. foot seat: the body plate under the surround sliver is re-seated at the base gap below the sliver's underside, so
     no wedge window onto the glass opens between them (seen as a dotted twin line under the glass edge);
  3. drape: the glass/surround/plate stack is moved in z, one offset per (x, y) for all three, so its top surface lies on
     the base deck top. The side silhouette stays as in the base and the new glass foot sits flush on the deck.
Where a crease edge would still fold, one of its vertices takes a blend of its displacement toward that of a neighbour
on the crease (a few hundredths of a mm). The top edge and pillars ahead of x 40.8 are not touched.

`build` refuses to run unless the base coordinates of the moved vertices equal the recorded ones (Step 159), then audits:
  - per object: topology unchanged; on faces touching moved vertices no inverted faces, no real folds (an edge whose two
    faces agreed in the base and now oppose), no more degenerate or self-overlapping face pairs than the base;
  - clearance: face-pair overlaps between body, tub, rear surround and seam_core no more than the base has, and every
    pair of coincident vertices of different objects (gap-free joins) still coincident;
  - everything outside the moved vertices unchanged by the edit, and every object other than `body` equal to the
    recorded Step 159 manifest (so later edits to `body` elsewhere still check).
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
REF_PATH = HERE.parent / 'agents' / 'ref' / 'rearwin.npz'
OBJS = ('body', 'tub', 'rear surround')
KEY = {o: o.replace(' ', '_') for o in OBJS}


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


def face_normals_areas(co, ls, lt, lv, sel):
    nrm = np.zeros((len(sel), 3))
    for k in range(lt[sel].max()):
        has = lt[sel] > k + 1
        a = co[lv[ls[sel]]]
        b = co[lv[ls[sel] + np.minimum(k, lt[sel] - 1)]]
        c = co[lv[ls[sel] + np.minimum(k + 1, lt[sel] - 1)]]
        nrm[has] += np.cross(b[has] - a[has], c[has] - a[has])
    area = np.linalg.norm(nrm, axis=1) / 2
    return nrm / np.maximum(area[:, None] * 2, 1e-30), area


def touched(ls, lt, lv, moved_mask):
    fm = np.add.reduceat(moved_mask[lv].astype(np.int64), ls)
    return np.where(fm > 0)[0], np.where((fm > 0) & (fm < lt))[0]


def overlaps(co_a, polys_a, co_b=None, polys_b=None):
    ta = BVHTree.FromPolygons(co_a.tolist(), polys_a)
    if co_b is None:
        pairs = ta.overlap(ta)
        sa = [set(p) for p in polys_a]
        return sum(1 for i, j in pairs if i < j and not (sa[i] & sa[j]))
    return len(ta.overlap(BVHTree.FromPolygons(co_b.tolist(), polys_b)))


def real_folds(me, tf, nb, nn):
    ei = np.zeros(len(me.loops), np.int64)
    me.loops.foreach_get('edge_index', ei)
    ls, lt, _ = faces(me)
    fe = np.concatenate([ei[ls[f]:ls[f] + lt[f]] for f in tf])
    ff = np.repeat(np.arange(len(tf)), lt[tf])
    o = np.argsort(fe, kind='stable')
    fe, ff = fe[o], ff[o]
    same = fe[1:] == fe[:-1]
    p, q = ff[:-1][same], ff[1:][same]
    db = (nb[p] * nb[q]).sum(1)
    dn = (nn[p] * nn[q]).sum(1)
    return int(((db > .1) & (dn < -.1)).sum())


def non_manifold(me):
    ei = np.zeros(len(me.loops), np.int64)
    me.loops.foreach_get('edge_index', ei)
    return int((np.bincount(ei, minlength=len(me.edges)) != 2).sum())


def manifest(ref):
    out = {}
    for ob in sorted(bpy.data.objects, key=lambda o: o.name):
        if ob.type != 'MESH':
            continue
        me = ob.data
        co = coords(me)
        if ob.name in OBJS:
            keep = np.ones(len(co), bool)
            keep[ref['idx_' + KEY[ob.name]]] = False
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
        out[ob.name] = [len(me.vertices), len(me.edges), len(me.polygons), h.hexdigest()]
    return out


def state(ref, which):
    base, new, counts = {}, {}, {}
    for o in OBJS:
        me = bpy.data.objects[o].data
        k = KEY[o]
        counts[o] = (len(me.vertices), len(me.edges), len(me.polygons))
        co = coords(me)
        idx = ref['idx_' + k]
        if not np.array_equal(co[idx], ref[which + '_' + k]):
            return None
        b = co.copy()
        b[idx] = ref['old_' + k]
        n = co.copy()
        n[idx] = ref['new_' + k]
        base[o], new[o] = b, n
    return base, new, counts


def polys_of(me, sel=None):
    ls, lt, lv = faces(me)
    return [list(lv[ls[f]:ls[f] + lt[f]]) for f in (range(len(ls)) if sel is None else sel)]


def nearest(pts, q, tol=1e-5):
    t = KDTree(len(pts))
    for i, p in enumerate(pts):
        t.insert(p, i)
    t.balance()
    j = np.zeros(len(q), np.int64)
    ok = np.zeros(len(q), bool)
    for k, p in enumerate(q):
        _, i, d = t.find(p)
        j[k], ok[k] = i, d <= tol
    return j, ok


def audit_object(me, b, n):
    moved = np.abs(n - b).max(1) > 0
    ls, lt, lv = faces(me)
    tf, border = touched(ls, lt, lv, moved)
    nb, ab = face_normals_areas(b, ls, lt, lv, tf)
    nn, an = face_normals_areas(n, ls, lt, lv, tf)
    polys = polys_of(me, tf)
    return dict(moved=int(moved.sum()), max_disp=float(np.linalg.norm(n - b, axis=1).max()), faces=int(len(tf)),
                border_faces=int(len(border)), flips=int(((nb * nn).sum(1) < 0).sum()),
                real_folds=real_folds(me, tf, nb, nn), non_manifold=non_manifold(me),
                degenerate_base=int((ab < 1e-9).sum()), degenerate_new=int((an < 1e-9).sum()),
                self_overlap_base=overlaps(b, polys), self_overlap_new=overlaps(n, polys))


def audit(base, new, counts):
    rep = {'fail': []}
    for o in OBJS:
        me = bpy.data.objects[o].data
        if (len(me.vertices), len(me.edges), len(me.polygons)) != counts[o]:
            rep['fail'].append(f'{o}: topology changed')
            continue
        r = rep[o] = audit_object(me, base[o], new[o])
        if r['flips']:
            rep['fail'].append(f"{o}: {r['flips']} flipped faces")
        if r['degenerate_new'] > r['degenerate_base']:
            rep['fail'].append(f"{o}: degenerate faces {r['degenerate_base']}->{r['degenerate_new']}")
        if r['real_folds']:
            rep['fail'].append(f"{o}: {r['real_folds']} real folds")
        if r['self_overlap_new'] > r['self_overlap_base']:
            rep['fail'].append(f"{o}: self overlaps {r['self_overlap_base']}->{r['self_overlap_new']}")
    moved = {o: np.abs(new[o] - base[o]).max(1) > 0 for o in OBJS}
    tp = {}
    for o in OBJS:
        ls, lt, lv = faces(bpy.data.objects[o].data)
        tp[o] = polys_of(bpy.data.objects[o].data, touched(ls, lt, lv, moved[o])[0])
    sc = bpy.data.objects['seam_core'].data
    scc, scp = coords(sc), polys_of(sc)
    cl = {}
    for i, a in enumerate(OBJS):
        for b in OBJS[i + 1:]:
            cl[f'{a}/{b}'] = [overlaps(base[a], tp[a], base[b], tp[b]), overlaps(new[a], tp[a], new[b], tp[b])]
        cl[f'{a}/seam_core'] = [overlaps(base[a], tp[a], scc, scp), overlaps(new[a], tp[a], scc, scp)]
    gaps = {}
    for i, a in enumerate(OBJS):
        for b in OBJS[i + 1:]:
            ia, ib = np.where(moved[a])[0], np.where(moved[b])[0]
            if not len(ia) or not len(ib):
                continue
            # joins: vertices coincident in the base (within 1e-5 mm), moved or next to the moved region
            j, ok = nearest(base[a], base[b][ib])
            pa, pb = j[ok], ib[ok]
            j2, ok2 = nearest(base[b], base[a][ia])
            pa = np.r_[pa, ia[ok2]]
            pb = np.r_[pb, j2[ok2]]
            sep = np.linalg.norm(new[a][pa] - new[b][pb], axis=1) if len(pa) else np.zeros(0)
            gaps[f'{a}/{b}'] = [int(len(pa)), float(sep.max()) if len(sep) else 0.0]
            if len(sep) and sep.max() > 1e-5:
                rep['fail'].append(f'{a}/{b}: {int((sep > 1e-5).sum())} joined vertices separated (max {sep.max():.2e})')
    for k, (x0, x1) in cl.items():
        if x1 > x0:
            rep['fail'].append(f'{k}: overlaps {x0}->{x1}')
    rep['clearance_overlaps_base_new'] = cl
    rep['joins_count_maxsep'] = gaps
    rep['PASS'] = not rep['fail']
    return rep


def finish(rep, ref, man0, report):
    man = manifest(ref)
    rec = json.loads(str(ref['manifest']))
    rep['outside_unchanged_vs_159'] = man == rec
    rep['outside_unchanged_by_edit'] = man0 is None or man == man0
    rep['other_objects_unchanged'] = all(man[k] == rec[k] for k in rec if k != 'body')
    if not rep['outside_unchanged_by_edit']:
        rep['fail'].append('change outside the support')
    if not rep['other_objects_unchanged']:
        rep['fail'].append('another object differs from Step 159')
    rep['PASS'] = not rep['fail']
    print(json.dumps(rep), flush=True)
    if report:
        Path(report).write_text(json.dumps(rep, indent=1))


def build(ref, out, report):
    man0 = manifest(ref)
    r = state(ref, 'old')
    if r is None:
        sys.exit('base does not match the reference (Step 159)')
    base, new, counts = r
    for o in OBJS:
        me = bpy.data.objects[o].data
        me.vertices.foreach_set('co', new[o].ravel())
        me.update()
    rep = audit(base, new, counts)
    finish(rep, ref, man0, report)
    if not rep['PASS']:
        sys.exit('audit failed: ' + '; '.join(rep['fail']))
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()))
    print('SAVED', out, flush=True)


def check(ref, report):
    r = state(ref, 'new')
    if r is None:
        rep = {'fail': ['geometry deviates from the solution'], 'PASS': False}
        print(json.dumps(rep), flush=True)
        if report:
            Path(report).write_text(json.dumps(rep, indent=1))
        sys.exit('check failed')
    rep = audit(*r)
    finish(rep, ref, None, report)
    if not rep['PASS']:
        sys.exit('check failed')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    rp = a[a.index('--report') + 1] if '--report' in a else None
    ref = np.load(a[a.index('--ref') + 1] if '--ref' in a else REF_PATH)
    if a[0] == 'build':
        build(ref, a[1], rp)
    elif a[0] == 'check':
        check(ref, a[1] if len(a) > 1 and not a[1].startswith('--') else rp)
    else:
        sys.exit('usage: build OUT.blend [--report R.json] | check [R.json]   [--ref REF.npz]')
