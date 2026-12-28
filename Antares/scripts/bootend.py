"""Boot end (Step 161): the side outline's hook and the hollow under it are filled, and the lid ends in one crisp
dark lip line, as in the owner's R57 photograph of the boot end.

    Blender -b BASE.blend --python-exit-code 1 -P bootend.py -- build OUT.blend [--report OUT.json]
    Blender -b BASE.blend --python-exit-code 1 -P bootend.py -- verify [OUT.json]      (build without saving)
    Blender -b X.blend    --python-exit-code 1 -P bootend.py -- check [OUT.json]

Applies the frozen solution held in agents/ref/bootend.npz: new coordinates for `body` vertices of the boot end
(x >= 69.5 mm, |y| <= 19.8). Nothing else moves and no topology changes.

  face: the side-outline hook and kink and the rear-face hollow below the lid edge are filled to the section hulls;
  lip:  at the deck-to-face break (section tangent 45 deg) the roll is undercut .11-.12 mm with a straight
        down-facing underside .15 mm long, so the line renders nearly as dark as before at whole-car size. Its return
        rises inside .19 mm below the crest and then decays (C2, convex) into the face over 2.5 mm, which keeps the
        bright shoulder below the line weak enough that one dark line renders. The lip runs at full depth to |y| 19.35
        and fades into the face by |y| 19.65 at the side shut, so the line meets the shut without a tick.
Vertices are mapped by arc-length parameter correspondence per section, then locally relaxed (2 rings).

Ownership: the edit owns only the boot-end `body` vertices it moves. `build` refuses to run unless those vertices
hold the recorded base coordinates (Step 159 or Step 160), and compares only what the edit owns or depends on with the
recorded manifest: body/seam_core topology, the body vertices at x >= 62 outside the moved set, and seam_core. Edits
elsewhere (Step 160's rear-window foot, x 40.8-60) therefore do not block it. The audit: no inverted, folded or new
degenerate faces, no new non-manifold edges, no new self or body/seam_core overlaps on the faces touching moved
vertices, and every mesh object byte-identical before and after outside the moved vertices. `check` verifies an
opened file carries the solution exactly and repeats the audit.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
REF_PATH = HERE.parent / 'agents' / 'ref' / 'bootend.npz'
X_FIX = 62.0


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


def full_manifest(ref):
    """Every mesh object, the moved body vertices left out (used before/after a build)."""
    return {ob.name: mesh_hash(ob, ref['idx_body'] if ob.name == 'body' else None)
            for ob in sorted(bpy.data.objects, key=lambda o: o.name) if ob.type == 'MESH'}


def owned_manifest(ref):
    """What the edit owns or rests on: body topology and its x >= 62 vertices outside the moved set, and seam_core."""
    me = bpy.data.objects['body'].data
    co = coords(me)
    keep = co[:, 0] >= X_FIX
    keep[ref['idx_body']] = False
    sel = np.where(keep)[0]
    h = hashlib.sha256(sel.astype(np.int64).tobytes() + np.ascontiguousarray(co[sel]).tobytes()).hexdigest()
    return {'body': [len(me.vertices), len(me.edges), len(me.polygons), h],
            'seam_core': mesh_hash(bpy.data.objects['seam_core'])}


def apply(ref, expect):
    me = bpy.data.objects['body'].data
    co = coords(me)
    idx = ref['idx_body']
    if len(co) <= idx.max() or not np.array_equal(co[idx], ref[expect]):
        return None
    base, new = co.copy(), co.copy()
    base[idx], new[idx] = ref['old_body'], ref['new_body']
    return base, new


def audit(base, new):
    rep = {'fail': []}
    me = bpy.data.objects['body'].data
    moved = np.abs(new - base).max(1) > 0
    bad_x = int((moved & ((base[:, 0] < X_FIX) | (new[:, 0] < X_FIX))).sum())
    ls, lt, lv = faces(me)
    fm = np.add.reduceat(moved[lv].astype(np.int64), ls)
    tf = np.where(fm > 0)[0]
    nb, ab = normals_areas(base, ls, lt, lv, tf)
    nn, an = normals_areas(new, ls, lt, lv, tf)
    flips = int(((nb * nn).sum(1) < 0).sum())
    deg_b, deg_n = int((ab < 1e-9).sum()), int((an < 1e-9).sum())
    folds = real_folds(me, tf, nb, nn)
    polys = [list(lv[ls[f]:ls[f] + lt[f]]) for f in tf]
    ov_b, ov_n = overlaps(base, polys), overlaps(new, polys)
    sc = bpy.data.objects['seam_core'].data
    sco = coords(sc)
    sls, slt, slv = faces(sc)
    spolys = [list(slv[sls[f]:sls[f] + slt[f]]) for f in range(len(sls))]
    xb, xn = overlaps(base, polys, sco, spolys), overlaps(new, polys, sco, spolys)
    nm = non_manifold(me)
    rep['body'] = dict(moved=int(moved.sum()), max_disp=float(np.linalg.norm(new - base, axis=1).max()),
                       moved_below_x62=bad_x, faces=int(len(tf)), flips=flips, real_folds=folds,
                       degenerate_base=deg_b, degenerate_new=deg_n, non_manifold=nm,
                       self_overlap_base=ov_b, self_overlap_new=ov_n)
    rep['cross_overlap_base'], rep['cross_overlap_new'] = xb, xn
    if bad_x:
        rep['fail'].append(f'{bad_x} moved vertices at x<{X_FIX}')
    if flips:
        rep['fail'].append(f'{flips} flipped faces')
    if folds:
        rep['fail'].append(f'{folds} real folds')
    if deg_n > deg_b:
        rep['fail'].append(f'degenerate faces {deg_b}->{deg_n}')
    if nm != int(ref_nm()):
        rep['fail'].append(f'non-manifold edges {ref_nm()}->{nm}')
    if ov_n > ov_b:
        rep['fail'].append(f'self overlaps {ov_b}->{ov_n}')
    if xn > xb:
        rep['fail'].append(f'body/seam_core overlaps {xb}->{xn}')
    rep['PASS'] = not rep['fail']
    return rep


REF = None


def ref_nm():
    return REF['non_manifold_body']


def owned_ok(ref, rep):
    rep['owned_unchanged'] = owned_manifest(ref) == json.loads(str(ref['owned']))
    if not rep['owned_unchanged']:
        rep['fail'].append('owned region / seam_core differs from the recorded base')


def finish(rep, report):
    rep['PASS'] = not rep['fail']
    print(json.dumps(rep), flush=True)
    if report:
        Path(report).write_text(json.dumps(rep, indent=1))


def build(ref, out, report):
    man0 = full_manifest(ref)
    r = apply(ref, 'old_body')
    if r is None:
        sys.exit('base does not match the reference (boot end of Step 159/160 required)')
    base, new = r
    rep = {'fail': []}
    owned_ok(ref, rep)
    me = bpy.data.objects['body'].data
    me.vertices.foreach_set('co', new.ravel())
    me.update()
    a = audit(base, new)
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
    r = apply(ref, 'new_body')
    if r is None:
        rep['fail'].append('body deviates from the solution')
    owned_ok(ref, rep)
    if r is not None:
        a = audit(*r)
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
