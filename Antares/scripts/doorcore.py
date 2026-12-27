"""Door cores (R55 catalogue P69): darker private finish on the existing front and centre door-shut cores.

Finish only, zero geometry. In the owner's side photograph the front door shut (`shut_A`) and the centre shut
(`shut_B`) read as clear black lines; on the model their existing `body/Graphite` groove cores read faint.
`shade` moves exactly those core faces (rederived from this file's numbers by material, box and the frozen path,
so it replays on a later `body`) to two private copies of `Graphite`: same alpha, viewport and Principled colour
times a scalar per segment, optionally a private roughness (fallback). Shared `Graphite`, every other face,
vertex, normal, UV map and object are untouched. Numbers in agents/ref/doorcore.json.

    Blender -b X.blend --python-exit-code 1 -P doorcore.py -- freeze                       # write frozen path/selection
    Blender -b X.blend --python-exit-code 1 -P doorcore.py -- run [options]
        --variant V        base | identity | cand | darkest | fallback | k:kA,kB[,rA,rB]
        --control C        A_erase1mm | A_stripe060 | B_erase | B_bridge | B_thruchrome   (on top of the variant)
        --bounds B         natural (default) | ruling
        --save OUT.blend   --render OUTDIR [--views a,b] [--idmask] --sig OUT.json [--mutant M] --select OUT.json
    python3 doorcore.py compare BASE_SIG.json CAND_SIG.json

Mutants (gate tests): remote, delface, spill, wrongadj, uvswap, hidden.
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
try:
    import bpy
    from mathutils import Vector
except ImportError:                     # `compare` runs in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parent / 'agents' / 'ref'
CFG_PATH = REF / 'doorcore.json'
CFG = json.loads(CFG_PATH.read_text())
SEGS = ('A', 'B')
PHOTO_VIEWS = ('photo-side', 'photo-front', 'photo-rear-left', 'photo-rear-right')


def arr(coll, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); coll.foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


# ---------------------------------------------------------------- face selection (geometry + material only)
def body_arrays():
    o = bpy.data.objects[CFG['object']]; me = o.data; nf = len(me.polygons)
    mi = arr(me.polygons, 'material_index', nf, np.int64)
    ctr = arr(me.polygons, 'center', nf, k=3)
    names = np.array([m.name if m else '' for m in me.materials], dtype=object)
    return o, me, mi, ctr, names


def path_x(seg, z):
    P = CFG['frozen'][seg]['path']; zz = np.array(P['z']); xx = np.array(P['x'])
    return np.interp(z, zz, xx)


def in_box(ctr, box):
    ay = np.abs(ctr[:, 1])
    return ((ctr[:, 0] > box['x'][0]) & (ctr[:, 0] < box['x'][1]) & (ay > box['abs_y'][0]) & (ay < box['abs_y'][1])
            & (ctr[:, 2] > box['z'][0]) & (ctr[:, 2] < box['z'][1]))


def select(seg, bounds, arrays=None, use_path=True):
    o, me, mi, ctr, names = arrays or body_arrays()
    S = CFG['segments'][seg]; box = S[bounds + '_box']
    own = np.isin(names[mi].astype(str), [CFG['source_material']] + [CFG['segments'][x]['material'] for x in SEGS])
    m = own & in_box(ctr, box)     # source or already-private faces, so a replay or a shaded file re-derives the same set
    if use_path and seg in CFG['frozen']:
        m &= np.abs(ctr[:, 0] - path_x(seg, ctr[:, 2])) <= S['path_tol_x']
    return np.flatnonzero(m)


def centre_hash(ctr, idx):
    return hashlib.sha256(np.round(ctr[np.sort(idx)], 3).astype(np.float64).tobytes()).hexdigest()


def components(me, idx):
    """Vertex-shared connected components of the faces idx (union-find)."""
    ls = arr(me.polygons, 'loop_start', len(me.polygons), np.int64); lt = arr(me.polygons, 'loop_total', len(me.polygons), np.int64)
    par = {}

    def find(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for i in idx:
        ra = find(('f', int(i)))
        for li in range(ls[i], ls[i] + lt[i]):
            rb = find(('v', me.loops[li].vertex_index))
            if ra != rb: par[rb] = ra
    roots = [find(('f', int(i))) for i in idx]
    return len(set(roots))


def freeze():
    """Freeze the path (median core x per 0.25 mm of z, left side) and both selections on the current file."""
    A = body_arrays(); o, me, mi, ctr, names = A; fr = {}
    for seg in SEGS:
        S = CFG['segments'][seg]; idx = select(seg, 'natural', A, use_path=False)
        left = idx[ctr[idx, 1] < 0]; zb = np.floor(ctr[left, 2] / .25)
        # follow the visible core: the outer half (by |y|) of each z bin, not the deep inner return strip
        keep = np.zeros(len(left), bool)
        for q in set(zb.tolist()):
            b = zb == q; keep[b] = -ctr[left[b], 1] >= np.median(-ctr[left[b], 1])
        left, zb = left[keep], zb[keep]
        zs = sorted(set(zb.tolist()))
        path = dict(z=[float(np.median(ctr[left[zb == q], 2])) for q in zs],
                    x=[float(np.median(ctr[left[zb == q], 0])) for q in zs],
                    abs_y=[float(np.median(-ctr[left[zb == q], 1])) for q in zs])
        fr[seg] = dict(path=path)
    CFG['frozen'] = fr
    for seg in SEGS:
        for b in ('natural', 'ruling'):
            idx = select(seg, b, A)
            fr[seg][b] = dict(faces=int(len(idx)), left=int((ctr[idx, 1] < 0).sum()), right=int((ctr[idx, 1] > 0).sum()),
                              centre_sha256=centre_hash(ctr, idx))
    CFG_PATH.write_text(json.dumps(CFG, indent=1))
    print('DOORCORE FROZEN', json.dumps({s: {b: fr[s][b] for b in ('natural', 'ruling')} for s in SEGS}), flush=True)


def selection_report(bounds):
    A = body_arrays(); o, me, mi, ctr, names = A; R = {}
    g = np.isin(names[mi].astype(str), [CFG['source_material']] + [CFG['segments'][x]['material'] for x in SEGS])
    for seg in SEGS:
        S = CFG['segments'][seg]; idx = select(seg, bounds, A); box = S[bounds + '_box']
        allg = np.flatnonzero(g & in_box(ctr, box))
        fz = CFG['frozen'][seg][bounds]
        r = dict(faces=int(len(idx)), left=int((ctr[idx, 1] < 0).sum()), right=int((ctr[idx, 1] > 0).sum()),
                 centre_sha256=centre_hash(ctr, idx), graphite_in_box=int(len(allg)),
                 graphite_in_box_not_selected=int(len(np.setdiff1d(allg, idx))),
                 z=[float(ctr[idx, 2].min()), float(ctr[idx, 2].max())], x=[float(ctr[idx, 0].min()), float(ctr[idx, 0].max())],
                 abs_y=[float(np.abs(ctr[idx, 1]).min()), float(np.abs(ctr[idx, 1]).max())])
        r['matches_frozen'] = (r['faces'] == fz['faces'] and r['centre_sha256'] == fz['centre_sha256'])
        mir = np.round(ctr[idx] * [1, -1, 1], 3); own = {tuple(v) for v in np.round(ctr[idx], 3)}
        r['mirror_pairs'] = int(sum(tuple(v) in own for v in mir))
        r['components_left'] = components(me, idx[ctr[idx, 1] < 0]); r['components_right'] = components(me, idx[ctr[idx, 1] > 0])
        # what lies just beyond each end along the path: Graphite core faces within 0.6 mm past the bound
        ends = {}
        for side, (lo, hi) in (('low', (box['z'][0] - .6, box['z'][0])), ('high', (box['z'][1], box['z'][1] + .6))):
            m = (g & (ctr[:, 0] > box['x'][0]) & (ctr[:, 0] < box['x'][1]) & (np.abs(ctr[:, 1]) > 23.0)
                 & (ctr[:, 2] >= lo) & (ctr[:, 2] <= hi) & (np.abs(ctr[:, 0] - path_x(seg, ctr[:, 2])) <= S['path_tol_x']))
            ends[side] = int(m.sum())
        r['core_faces_beyond_end_0p6mm'] = ends
        R[seg] = r
    return R


# ---------------------------------------------------------------- finish
def private(name, k, rough=None, metal=None):
    old = bpy.data.materials.get(name)
    if old: bpy.data.materials.remove(old)
    m = bpy.data.materials[CFG['source_material']].copy(); m.name = name
    a = m.diffuse_color[3]; m.diffuse_color = tuple(c * k for c in m.diffuse_color[:3]) + (a,)
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                bc = n.inputs['Base Color'].default_value; n.inputs['Base Color'].default_value = (bc[0] * k, bc[1] * k, bc[2] * k, bc[3])
                if rough is not None: n.inputs['Roughness'].default_value = rough
                if metal is not None: n.inputs['Metallic'].default_value = metal
    if rough is not None: m.roughness = rough
    if metal is not None: m.metallic = metal
    return m


def assign(o, idx, m):
    me = o.data; names = [s.material.name if s.material else '' for s in o.material_slots]
    if m.name in names: slot = names.index(m.name)
    else: me.materials.append(m); slot = len(o.material_slots) - 1
    mi = arr(me.polygons, 'material_index', len(me.polygons), np.int64); mi[idx] = slot
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()


def params(variant):
    if variant == 'identity': return {'A': (1.0, None, None), 'B': (1.0, None, None)}
    if variant == 'cand': return {s: (CFG['segments'][s]['seed'], None, None) for s in SEGS}
    if variant == 'darkest': return {s: (0.0, 1.0, 0.0) for s in SEGS}
    if variant == 'fallback':
        F = CFG['fallback']; return {s: (F[s]['k'], F[s].get('roughness'), 0.0 if F[s].get('roughness') is not None else None) for s in SEGS}
    if variant.startswith('k:'):
        v = [float(t) for t in variant[2:].split(',')]
        rA, rB = (v[2], v[3]) if len(v) > 2 else (None, None)
        return {'A': (v[0], rA, None if rA is None else 0.0), 'B': (v[1], rB, None if rB is None else 0.0)}
    raise SystemExit('unknown variant ' + variant)


def shade(variant, bounds, control=None):
    """shade_A / shade_B: exact core faces -> private darker copies. Returns the report."""
    o = bpy.data.objects[CFG['object']]; A = body_arrays(); ctr = A[3]; rep = {}
    if variant == 'base':
        P = None
    else:
        P = params(variant)
    sel = {s: select(s, bounds, A) for s in SEGS}
    for s in SEGS:
        if P is None: continue
        k, r, mt = P[s]
        m = private(CFG['segments'][s]['material'], k, r, mt); idx = sel[s]
        if control == 'A_erase1mm' and s == 'A':        # bad: a 1 mm stretch of the core repainted body colour
            gap = idx[(ctr[idx, 2] > 21.0) & (ctr[idx, 2] < 22.0)]; idx = np.setdiff1d(idx, gap)
            assign(o, gap, bpy.data.materials['Matte']); rep['erased_faces'] = int(len(gap))
        if control == 'B_erase' and s == 'B':           # bad / must-lose: centre core repainted body colour (absent shut)
            assign(o, idx, bpy.data.materials['Matte']); rep['erased_faces'] = int(len(idx)); continue
        assign(o, idx, m); rep[s] = dict(k=k, roughness=r, metallic=mt, faces=int(len(idx)))
    if control == 'A_stripe060':                        # must-lose: a .60 mm black stripe on the same path
        names = A[4]; mi = A[2]; box = CFG['segments']['A'][bounds + '_box']
        m = (np.abs(ctr[:, 0] - path_x('A', ctr[:, 2])) <= .30) & (np.abs(ctr[:, 1]) > 23.0) & \
            (ctr[:, 2] > box['z'][0]) & (ctr[:, 2] < box['z'][1])
        blk = private('doorcore control black', 0.0, 1.0, 0.0); assign(o, np.flatnonzero(m), blk); rep['stripe_faces'] = int(m.sum())
    if control in ('B_bridge', 'B_thruchrome'):          # bad: core finish carried across the bright window chrome
        ch = bpy.data.objects['dlo_chrome']; me = ch.data; n = len(me.polygons)
        c = arr(me.polygons, 'center', n, k=3) @ np.array(ch.matrix_world)[:3, :3].T + np.array(ch.matrix_world)[:3, 3]
        half = .09 if control == 'B_bridge' else .15
        m = (np.abs(c[:, 0] - path_x('B', np.minimum(c[:, 2], CFG['frozen']['B']['path']['z'][-1]))) <= half) & \
            (c[:, 2] > 27.8) & (c[:, 2] < 29.6) & (np.abs(c[:, 1]) > 22.5)
        mat = bpy.data.materials[CFG['segments']['B']['material']] if control == 'B_bridge' else private('doorcore control black', 0.0, 1.0, 0.0)
        assign(ch, np.flatnonzero(m), mat); rep['chrome_faces'] = int(m.sum())
    return rep


# ---------------------------------------------------------------- mutants (gate negative controls)
def mutate(name):
    o = bpy.data.objects[CFG['object']]; me = o.data
    if name == 'remote':
        co = arr(me.vertices, 'co', len(me.vertices), k=3); i = int(np.argmax(co[:, 0])); co[i, 0] += .01
        me.vertices.foreach_set('co', co.ravel()); me.update()
    elif name == 'delface':
        import bmesh
        i = int(select('A', 'natural')[0]); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i]], context='FACES_ONLY'); bm.to_mesh(me); bm.free(); me.update()
    elif name == 'spill':
        g = bpy.data.materials[CFG['source_material']]; g.diffuse_color = tuple(c * .9 for c in g.diffuse_color[:3]) + (g.diffuse_color[3],)
    elif name == 'wrongadj':
        A = body_arrays(); idx = select('A', 'natural', A); ctr = A[3]
        nb = np.flatnonzero((A[4][A[2]] == 'Matte') & (np.abs(ctr[:, 0] - path_x('A', ctr[:, 2])) < .35) & (ctr[:, 1] < -24) &
                            (ctr[:, 2] > 22) & (ctr[:, 2] < 23))[:1]
        assign(o, nb, bpy.data.materials[CFG['segments']['A']['material']])
    elif name == 'uvswap':
        uv = me.uv_layers.active; d = arr(uv.data, 'uv', len(uv.data), k=2); d[[0, 1]] = d[[1, 0]]
        d[0] += .001; uv.data.foreach_set('uv', d.ravel())
    elif name == 'hidden':
        bpy.data.objects['strip_side'].hide_render = True
    else:
        raise SystemExit('unknown mutant ' + name)


# ---------------------------------------------------------------- signature
def h(*arrays):
    x = hashlib.sha256()
    for a in arrays: x.update(np.ascontiguousarray(a).tobytes())
    return x.hexdigest()


def signature():
    dg = bpy.context.evaluated_depsgraph_get(); R = {'file': bpy.data.filepath, 'objects': {}, 'materials': {}, 'images': {}}
    for ob in bpy.data.objects:
        e = {'matrix': h(np.array(ob.matrix_world, np.float64)), 'hide_render': ob.hide_render, 'hide_viewport': ob.hide_viewport,
             'type': ob.type, 'slots': [s.material.name if s.material else '' for s in ob.material_slots]}
        if ob.type == 'MESH':
            me = ob.evaluated_get(dg).data; nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
            e['geometry'] = h(arr(me.vertices, 'co', nv, np.float32, 3), arr(me.loops, 'vertex_index', nl, np.int32),
                              arr(me.polygons, 'loop_total', nf, np.int32))
            try: e['normals'] = h(arr(me.corner_normals, 'vector', nl, np.float32, 3))
            except Exception as ex: e['normals'] = 'n/a ' + str(ex)
            e['uv'] = {l.name: h(arr(l.data, 'uv', nl, np.float32, 2)) for l in me.uv_layers}
            e['uv_active'] = me.uv_layers.active.name if me.uv_layers.active else None
            mi = arr(me.polygons, 'material_index', nf, np.int32); e['material_index'] = h(mi)
            names = np.array([m.name if m else '' for m in me.materials], dtype=object)
            fm = names[np.clip(mi, 0, max(len(names) - 1, 0))] if len(names) else np.array([])
            e['face_material_counts'] = {k: int(v) for k, v in zip(*np.unique(fm.astype(str), return_counts=True))} if len(fm) else {}
            if ob.name == CFG['object']:
                e['face_material_names_sha'] = h(np.array([hash(x) & 0xffffffff for x in fm.tolist()], np.int64)) if False else None
                e['_mi'] = mi
        R['objects'][ob.name] = e
    for m in bpy.data.materials:
        x = {'diffuse': [round(v, 9) for v in m.diffuse_color], 'roughness': round(m.roughness, 9), 'metallic': round(m.metallic, 9)}
        if m.node_tree:
            sig = []
            for n in sorted(m.node_tree.nodes, key=lambda n: n.name):
                sig.append([n.name, n.type] + [[i.name, str(list(i.default_value) if hasattr(i.default_value, '__len__') else i.default_value)]
                                               for i in n.inputs if hasattr(i, 'default_value')])
            sig.append(sorted([l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier] for l in m.node_tree.links))
            x['nodes'] = hashlib.sha256(json.dumps(sig).encode()).hexdigest()
        R['materials'][m.name] = x
    for im in bpy.data.images:
        try:
            px = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(px); R['images'][im.name] = h(px)
        except Exception as ex:
            R['images'][im.name] = 'n/a ' + str(ex)
    return R


def write_sig(path):
    R = signature(); mi = R['objects'][CFG['object']].pop('_mi')
    for e in R['objects'].values(): e.pop('_mi', None); e.pop('face_material_names_sha', None)
    np.save(str(path) + '.mi.npy', mi)
    A = body_arrays(); R['selection'] = {b: selection_report(b) for b in ('natural', 'ruling')}
    Path(path).write_text(json.dumps(R, indent=1, default=str)); print('DOORCORE SIG', path, flush=True)


# ---------------------------------------------------------------- render (the saved owner look)
def look(S):
    for mk in list(S.timeline_markers): S.timeline_markers.remove(mk)
    S.render.engine = 'BLENDER_WORKBENCH'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    S.view_settings.view_transform = 'Standard'; S.display.render_aa = '16'
    sh = S.display.shading; sh.color_type = 'TEXTURE'; sh.light = 'STUDIO'; sh.studio_light = 'paint.sl'
    sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = True; sh.background_type = 'WORLD'


def camera(S, name):
    p = REF / 'cameras' / (name + '.json')
    j = json.loads(p.read_text()) if p.exists() else CFG['views'][name]
    cd = bpy.data.cameras.new('doorcore-' + name); ob = bpy.data.objects.new('doorcore-' + name, cd); S.collection.objects.link(ob)
    ob.location = j['location']; ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = j['rotation_quat_wxyz']
    cd.type = j.get('type') or 'PERSP'; cd.lens = j.get('lens_mm') or 50; cd.sensor_width = j.get('sensor_width_mm') or 36
    cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'; cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0
    cd.clip_start = 10.0 if name.startswith('photo-') else 0.1; cd.clip_end = 3000
    S.camera = ob; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']
    return ob


def render(outdir, views, idmask=False):
    S = bpy.context.scene; look(S); out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    for v in views:
        camera(S, v); S.render.filepath = str(out / (v + '.png')); bpy.ops.render.render(write_still=True)
        print('DOORCORE RENDER', v, flush=True)
    if idmask:                      # first-hit ownership with AA coverage: A red, B green, controls blue, all else black
        sh = S.display.shading; sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False
        sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0)
        key = {CFG['segments']['A']['material']: (1, 0, 0, 1), CFG['segments']['B']['material']: (0, 1, 0, 1),
               'doorcore control black': (0, 0, 1, 1)}
        for m in bpy.data.materials: m.diffuse_color = key.get(m.name, (0, 0, 0, 1))
        for v in views:
            camera(S, v); S.render.filepath = str(out / (v + '-id.png')); bpy.ops.render.render(write_still=True)
            print('DOORCORE IDMASK', v, flush=True)


# ---------------------------------------------------------------- compare (plain python)
def compare(a_path, b_path):
    A = json.loads(Path(a_path).read_text()); B = json.loads(Path(b_path).read_text()); rows = []
    private = {CFG['segments'][s]['material'] for s in SEGS}
    for n in sorted(set(A['objects']) | set(B['objects'])):
        if n.startswith('doorcore-'): continue
        a, b = A['objects'].get(n), B['objects'].get(n)
        if a is None or b is None: rows.append([n, 'object added/removed']); continue
        for k in sorted(set(a) | set(b)):
            if a.get(k) == b.get(k): continue
            if n == CFG['object'] and k in ('slots', 'material_index', 'face_material_counts'): continue
            rows.append([n, k])
    ma = np.load(a_path + '.mi.npy'); mb = np.load(b_path + '.mi.npy'); sa, sb = A['objects'][CFG['object']]['slots'], B['objects'][CFG['object']]['slots']
    if len(ma) != len(mb): rows.append([CFG['object'], 'face count']); moved = {}
    else:
        if sb[:len(sa)] != sa: rows.append([CFG['object'], 'existing slots changed'])
        ch = np.flatnonzero(ma != mb); na = np.array(sa, dtype=object)[ma[ch]]; nb = np.array(sb, dtype=object)[mb[ch]]
        moved = {f'{x}->{y}': int(c) for (x, y), c in zip(*np.unique(np.c_[na, nb].astype(str), axis=0, return_counts=True))} if len(ch) else {}
        ok = all(k.split('->')[0] == CFG['source_material'] and k.split('->')[1] in private for k in moved)
        sel = sum(B['selection']['natural'][s]['faces'] for s in SEGS)
        if not ok: rows.append([CFG['object'], 'unauthorised face reassignment ' + json.dumps(moved)])
        elif moved and sum(moved.values()) != sel: rows.append([CFG['object'], f'reassigned {sum(moved.values())} != selected {sel}'])
    for n in sorted(set(A['materials']) | set(B['materials'])):
        if A['materials'].get(n) != B['materials'].get(n) and n not in private: rows.append(['material', n])
    for n in sorted(set(A['images']) | set(B['images'])):
        if A['images'].get(n) != B['images'].get(n): rows.append(['image', n])
    for s in SEGS:
        r = B['selection']['natural'][s]
        if not r['matches_frozen']: rows.append(['selection', s + ' does not match frozen correspondence'])
    out = {'unauthorised': rows, 'reassigned': moved}
    print(json.dumps(out, indent=1)); return out


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'compare':
        res = compare(a[1], a[2]); sys.exit(1 if res['unauthorised'] else 0)
    print('DOORCORE FILE', bpy.data.filepath, flush=True)
    if a[0] == 'freeze':
        freeze(); return
    opt = {}; i = 1
    while i < len(a):
        if a[i] == '--idmask': opt['idmask'] = True; i += 1
        else: opt[a[i][2:]] = a[i + 1]; i += 2
    if opt.get('expect') and Path(opt['expect']).resolve() != Path(bpy.data.filepath).resolve():
        raise SystemExit('opened file is not the expected file')
    bounds = opt.get('bounds', 'natural'); variant = opt.get('variant', 'base')
    for k in ('select', 'sig', 'save'):
        if opt.get(k): Path(opt[k]).parent.mkdir(parents=True, exist_ok=True)
    if opt.get('select'):
        Path(opt['select']).write_text(json.dumps(selection_report(bounds), indent=1)); print('DOORCORE SELECT', flush=True)
    rep = shade(variant, bounds, opt.get('control'))
    print('DOORCORE SHADE', json.dumps(rep), flush=True)
    if opt.get('mutant'): mutate(opt['mutant'])
    if opt.get('sig'): write_sig(opt['sig'])
    if opt.get('save'):
        bpy.ops.wm.save_as_mainfile(filepath=opt['save'], compress=True, copy=True); print('DOORCORE SAVED', opt['save'], flush=True)
    if opt.get('render'):
        views = opt.get('views', ','.join(PHOTO_VIEWS)).split(',')
        render(opt['render'], views, opt.get('idmask', False))


if __name__ == '__main__':
    main()
