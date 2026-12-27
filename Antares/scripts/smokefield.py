"""Outer tail-lamp smoke finish (R55 catalogue, P44): break the flat grey of the outer unit's smoked middle tier.

Finish only. In the write set (|y| 20.19-26.01, z 22.34-24.52: the outer unit's 'Lamp smoke frame' outboard of the
Step 145 inboard reflector block) the frame faces of `tail_lamp_p1_lens` with centre |y| >= field.pin_u move to a
private copy of their own material ('Lamp smoke frame field', same flat colour) that carries one packed linear float
image through a new UV map `smokefield`; the Workbench TEXTURE colour type shows that image. The image is the frame
colour times one smooth greyscale factor in (u = |y|, z): one broad darker shoulder and one soft lighter return toward
the outer end, every ramp >= 0.45 mm, and the factor exactly 1 at pin_u. Every face of the P37 block ring (back-projected
u <= 21.98 mm in the rear views) keeps the original material, so the block contrast, the 0.50 mm pale strip, the
separators, the reds and the panel unit are unchanged (agents/ref/smokefield.json). No vertex moves; no shared
material is edited. Pattern: opticfield.py::lens_material (Step 148).

    Blender -b BASE.blend --python-exit-code 1 -P smokefield.py -- build OUT.blend [cand|flat|tint|checker|wide]
    Blender -b X.blend    --python-exit-code 1 -P smokefield.py -- render OUTDIR TAG
    Blender -b X.blend    --python-exit-code 1 -P smokefield.py -- sig OUT.json [remote|delface|spike|spill]
    python3 smokefield.py compare BASE.json CAND.json       # geometry / material / hash gates

Controls: `flat` (factor 1: identity), `tint` (flat -10 L over the write set), `checker` (alternating 0.3 mm checker);
`wide` is the ruling's fallback (the return broadened inside the free frame; never across the pinned ring).
"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np
try:
    import bpy
    from mathutils import Vector
except ImportError:                     # `compare` runs in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'smokefield.json').read_text())
NAME = CFG['material'] + CFG['suffix']


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def bump(a, b, c, d, x):
    return smoothstep(a, b, x) * (1 - smoothstep(c, d, x))


def face_names(o):
    names = [s.material.name if s.material else '' for s in o.material_slots]
    mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
    return np.array(names or [''], dtype=object)[mi]


def target_faces(o):
    """Frame faces that take the field: 'Lamp smoke frame' (or its field copy) inside the write set bbox with centre
    |y| >= field.pin_u, so every face of the pinned block ring keeps the original material bit for bit."""
    me = o.data; ctr = arr(me, 'polygons', 'center', len(me.polygons), k=3); b = CFG['bbox']; nm = face_names(o)
    u0 = max(b['u'][0], CFG['field']['pin_u'])
    ok = np.isin(nm, (CFG['material'], NAME)) & (np.abs(ctr[:, 1]) >= u0) & (np.abs(ctr[:, 1]) <= b['u'][1]) & \
         (ctr[:, 2] >= b['z'][0]) & (ctr[:, 2] <= b['z'][1])
    return np.nonzero(ok)[0]


def factor(U, Z, variant='cand'):
    """Greyscale factor on the frame colour (linear). Field weight is 0 for u <= pin_u (block ring pinned) and ramps in over
    pin_ramp; inside it a broad darker shoulder along a slightly tilted coordinate s = u + tilt (z - z_ref) and one soft
    lighter return outboard of it."""
    F = CFG['field']; C = CFG['controls']
    if variant == 'flat':
        return np.ones_like(U)
    g = smoothstep(F['pin_u'], F['pin_u'] + F['pin_ramp'], U)
    if variant == 'tint':
        return 1 + g * (C['tint']['f'] - 1)
    if variant == 'checker':
        c = C['checker']; p = c['pitch_mm']; k = (np.floor(U / p) + np.floor(Z / p)) % 2
        return 1 + g * (np.where(k == 0, c['f'][0], c['f'][1]) - 1)
    s = U + F['tilt'] * (Z - F['z_ref'])
    sh = F['shoulder']; rt = dict(F['return'], **(F['wide'] if variant == 'wide' else {}))
    ws = bump(*sh['s'], s) * (bump(*sh['z'], Z) if 'z' in sh else 1)
    wr = bump(*rt['s'], s) * (bump(*rt['z'], Z) if 'z' in rt else 1)
    return 1 + g * (ws * (sh['f'] - 1) + wr * (rt['f'] - 1))


def lens_material(cls, im):
    name = cls + CFG['suffix']
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials[cls].copy(); m.name = name
    m.use_nodes = True; nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = im; tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = CFG['uv']; nt.links.new(uvn.outputs['UV'], tex.inputs['Vector'])
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.nodes.active = tex
    return m


def grid():
    t = CFG['texel_mm']; b = CFG['bbox']; u0, u1 = b['u']; z0, z1 = b['z']
    W = int(math.ceil((u1 - u0) / t)) + 2; H = int(math.ceil((z1 - z0) / t)) + 2
    u = u0 - t + (np.arange(W) + 0.5) * t; z = z0 - t + (np.arange(H) + 0.5) * t
    return t, u0, z0, W, H, np.meshgrid(u, z)


def set_uv(o, idx, t, u0, z0, W, H):
    me = o.data
    uv = me.uv_layers.get(CFG['uv']) or me.uv_layers.new(name=CFG['uv'])
    me.uv_layers.active = uv; uv.active_render = True
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
    ls = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64); lt = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
    P = arr(me, 'vertices', 'co', len(me.vertices), k=3); UV = np.zeros((len(me.loops), 2), np.float32)
    loops = np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in idx]); Q = P[lv[loops]]
    UV[loops, 0] = (np.abs(Q[:, 1]) - (u0 - t)) / t / W
    UV[loops, 1] = (Q[:, 2] - (z0 - t)) / t / H
    uv.data.foreach_set('uv', UV.ravel())


def shade_outer(variant='cand'):
    """Move the outboard frame faces to a private textured copy of 'Lamp smoke frame'; returns design info."""
    o = bpy.data.objects[CFG['object']]; me = o.data
    assert o.matrix_world.is_identity and not o.modifiers, o.name
    idx = target_faces(o); t, u0, z0, W, H, (U, Z) = grid(); f = factor(U, Z, variant)
    base = np.array(bpy.data.materials[CFG['material']].diffuse_color[:3])
    col = np.minimum(base[None, None, :] * f[..., None], CFG['cap_linear'])
    px = np.dstack([col, np.ones_like(U)])                 # linear float image: factor 1 reproduces the flat colour exactly
    im = bpy.data.images.get(CFG['image'])
    if im:
        bpy.data.images.remove(im)
    im = bpy.data.images.new(CFG['image'], W, H, alpha=False, float_buffer=True)
    im.colorspace_settings.name = CFG['colorspace']; im.pixels.foreach_set(px.ravel().astype(np.float32)); im.update(); im.pack()
    set_uv(o, idx, t, u0, z0, W, H)
    m = lens_material(CFG['material'], im); me.materials.append(m); k = len(o.material_slots) - 1
    mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64); mi[idx] = k
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
    pin = U <= CFG['field']['pin_u']
    return dict(variant=variant, faces=int(len(idx)), image=[W, H], factor_min=round(float(f.min()), 3),
                factor_max=round(float(f.max()), 3), pinned_factor_max_dev=float(np.abs(f[pin] - 1).max()) if pin.any() else 0.0)


def cmd_build(out, variant):
    info = shade_outer(variant)
    print('INFO smokefield', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, flush=True)


# ---------------------------------------------------------------- renders (saved look) and projected masks
VIEWS = ('photo-rear-right', 'photo-rear-left', 'owner-rear', 'bumper_R')
FRAMES = (1, 9)


def camera(name):
    j = CFG['cameras'].get(name) or json.loads((REF / 'cameras' / f'{name}.json').read_text()); S = bpy.context.scene
    cd = bpy.data.cameras.new('sf_' + name); co = bpy.data.objects.new('sf_' + name, cd); S.collection.objects.link(co)
    cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36; cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0; cd.clip_start = 10; cd.clip_end = 2000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']


def shots():
    S = bpy.context.scene; out = []
    mk = {m.frame: m.camera for m in S.timeline_markers}
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    for v in VIEWS:
        out.append((v, lambda v=v: camera(v)))
    for f in FRAMES:
        def go(f=f):
            S.frame_set(f); S.camera = mk[f]
            S.render.resolution_x, S.render.resolution_y = 1440, 893
        out.append((f'c{f:02}', go))
    return out


MASK = {'field': (1, 0, 0), 'frame': (0, 1, 0), 'block': (0, 0, 1), 'strip': (1, 1, 0), 'red': (1, 0, 1), 'panel': (0, 1, 1)}


def cmd_render(outdir, tag):
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, shadows=sh.show_shadows, cavity=sh.show_cavity, view=S.view_settings.view_transform)
    print('LOOK saved', json.dumps(look), flush=True)
    assert look == dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
                        shadows=False, cavity=False, view='Standard'), look
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    sv = shots()
    for name, go in sv:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, name, flush=True)
    # class mask (flat, no AA): R field (write set), G pinned frame, B block, Y strip, M lamp reds, C panel-unit lens; else black
    o = bpy.data.objects[CFG['object']]; tgt = target_faces(o); nm = face_names(o)
    pnl = bpy.data.objects.get('tail_panel_p1_lens')
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    mats = {}
    for k, c in MASK.items():
        m = bpy.data.materials.new('mask ' + k); m.diffuse_color = (*c, 1); mats[k] = m
    for m in mats.values():
        o.data.materials.append(m)
    sl = {k: len(o.material_slots) - len(MASK) + i for i, k in enumerate(MASK)}
    mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64); old = mi.copy()
    mi[np.isin(nm, (CFG['material'], NAME))] = sl['frame']; mi[tgt] = sl['field']
    mi[nm == 'Lamp smoke block'] = sl['block']; mi[nm == 'Lamp sep light'] = sl['strip']
    mi[np.isin(nm, ('Lamp red v2', 'Lamp red tier v2'))] = sl['red']
    o.data.polygons.foreach_set('material_index', mi.astype(np.int32)); o.data.update()
    if pnl:
        pnl.data.materials.append(mats['panel']); pm = arr(pnl.data, 'polygons', 'material_index', len(pnl.data.polygons), np.int64)
        pn = face_names(pnl); pm[np.isin(pn, ('Lamp smoke mid',))] = len(pnl.material_slots) - 1
        pnl.data.polygons.foreach_set('material_index', pm.astype(np.int32)); pnl.data.update()
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False
    S.display.render_aa = 'OFF'
    for name, go in sv:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}_mask.png'; bpy.ops.render.render(write_still=True)
    # coordinate pass: every frame face (pinned ring included) shows u, z in R, G (linear, 16 bit), B = 1
    allf = np.nonzero(np.isin(nm, (CFG['material'], NAME)))[0]
    b = CFG['bbox']; U0, U1, Z0, Z1 = 17.6, 26.1, b['z'][0] - 0.1, b['z'][1] + 0.1; t = 0.01
    W = int((U1 - U0) / t) + 2; H = int((Z1 - Z0) / t) + 2
    uu, zz = np.meshgrid(U0 - t + (np.arange(W) + .5) * t, Z0 - t + (np.arange(H) + .5) * t)
    im = bpy.data.images.new('sf coord', W, H, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack([(uu - U0) / (U1 - U0), (zz - Z0) / (Z1 - Z0), np.ones_like(uu), np.ones_like(uu)]).ravel().astype(np.float32))
    im.update()
    m = bpy.data.materials.new('sf coord'); m.use_nodes = True; nt = m.node_tree
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.interpolation = 'Linear'; tx.extension = 'EXTEND'
    un = nt.nodes.new('ShaderNodeUVMap'); un.uv_map = 'sfcoord'; nt.links.new(un.outputs['UV'], tx.inputs['Vector']); nt.nodes.active = tx
    me = o.data; uvl = me.uv_layers.new(name='sfcoord'); me.uv_layers.active = uvl
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64); P = arr(me, 'vertices', 'co', len(me.vertices), k=3)
    UV = np.stack([(np.abs(P[lv, 1]) - (U0 - t)) / t / W, (P[lv, 2] - (Z0 - t)) / t / H], 1).astype(np.float32)
    uvl.data.foreach_set('uv', UV.ravel())
    o.data.materials.append(m); mi = old.copy()
    blk = bpy.data.materials.new('sf black'); blk.diffuse_color = (0, 0, 0, 1); o.data.materials.append(blk)
    mi[:] = len(o.material_slots) - 1; mi[allf] = len(o.material_slots) - 2
    o.data.polygons.foreach_set('material_index', mi.astype(np.int32)); o.data.update()
    sh.color_type = 'TEXTURE'; S.view_settings.view_transform = 'Standard'
    for mm in bpy.data.materials:
        if mm is not m and mm.node_tree:
            for n in mm.node_tree.nodes:
                if n.type == 'TEX_IMAGE':
                    n.image = None
    S.render.image_settings.color_depth = '16'
    for name, go in sv:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}_coord.png'; bpy.ops.render.render(write_still=True)
    Path(f'{outdir}/{tag}_coord.json').write_text(json.dumps(dict(U=[U0, U1], Z=[Z0, Z1], encoding='Standard view: sRGB OETF of linear (u-U0)/(U1-U0), (z-Z0)/(Z1-Z0); B=1 on frame faces')))
    print('MASKS DONE', flush=True)


# ---------------------------------------------------------------- geometry / material gates
def mesh_sig(o):
    me = o.data
    return (arr(me, 'vertices', 'co', len(me.vertices), k=3), arr(me, 'loops', 'vertex_index', len(me.loops), np.int64),
            arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64))


def topo(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    r = (sum(e.is_boundary for e in bm.edges), sum(not e.is_manifold for e in bm.edges))
    bm.free(); return r


def mat_sig(m):
    h = hashlib.sha256(); h.update(repr((tuple(m.diffuse_color), m.roughness, m.metallic)).encode())
    if m.node_tree:
        for n in sorted(m.node_tree.nodes, key=lambda n: n.name):
            h.update(n.name.encode() + n.bl_idname.encode())
            for i in n.inputs:
                if hasattr(i, 'default_value'):
                    try: h.update(repr(tuple(i.default_value)).encode())
                    except TypeError: h.update(repr(i.default_value).encode())
        for l in m.node_tree.links:
            h.update((l.from_node.name + l.from_socket.identifier + l.to_node.name + l.to_socket.identifier).encode())
    return h.hexdigest()


def obj_sig(o):
    h = hashlib.sha256()
    if o.type == 'MESH':
        for a in mesh_sig(o): h.update(a.tobytes())
        h.update(repr(face_names(o).tolist()).encode() if len(o.data.polygons) else b'')
        h.update(repr([s.material.name if s.material else None for s in o.material_slots]).encode())
        h.update(repr([u.name for u in o.data.uv_layers]).encode())
    h.update(np.array(o.matrix_world).tobytes()); h.update(repr((o.hide_render, o.parent.name if o.parent else None)).encode())
    return h.hexdigest()


def mutate(kind):
    o = bpy.data.objects[CFG['object']]; me = o.data
    if kind == 'remote':                                  # 0.01 mm move of a vertex far from the lamp
        b = bpy.data.objects['body'].data; P = arr(b, 'vertices', 'co', len(b.vertices), k=3)
        b.vertices[int(np.argmin(P[:, 0]))].co.z += 0.01; b.update()
    elif kind == 'delface':
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[int(target_faces(o)[0])]], context='FACES_ONLY'); bm.to_mesh(me); bm.free()
    elif kind == 'spike':                                 # 1 mm spike crossing the lens on a mid-field vertex
        ff = target_faces(o); me.vertices[me.polygons[int(ff[len(ff) // 2])].vertices[0]].co.x += 1.0
    elif kind == 'spill':                                 # shared-material spill: the shared frame colour itself edited
        bpy.data.materials[CFG['material']].diffuse_color = (0.07, 0.07, 0.09, 1)
    me.update()


def cmd_sig(out_json, kind=None):
    if kind:
        mutate(kind)
    objs = {o.name: o for o in bpy.data.objects}
    xs = [(o.matrix_world @ Vector(c)).x for o in objs.values() if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    o = objs[CFG['object']]; co, lv, ls = mesh_sig(o)
    np.savez_compressed(str(out_json) + '.npz', co=co, lv=lv, ls=ls, cls=face_names(o).astype(str))
    sig = dict(objects={n: obj_sig(x) for n, x in objs.items()}, materials={m.name: mat_sig(m) for m in bpy.data.materials},
               images=sorted(i.name for i in bpy.data.images), length=max(xs) - min(xs), topo=topo(o))
    Path(out_json).write_text(json.dumps(sig, indent=0)); print('SIG', out_json, kind, flush=True)


def compare(bj, cj):
    """Rows (name, value, pass) for candidate signature cj against base bj."""
    B, C = json.loads(Path(bj).read_text()), json.loads(Path(cj).read_text())
    b, c = np.load(bj + '.npz'), np.load(cj + '.npz'); rows = []
    out = sorted(n for n in B['objects'] if n != CFG['object'])
    diff = [n for n in out if B['objects'][n] != C['objects'].get(n)]
    rows.append(('objects outside write set hash-identical', f'{len(out) - len(diff)}/{len(out)} identical, differ={diff[:4]}', not diff))
    extra = sorted(set(C['objects']) - set(B['objects'])); rows.append(('no new objects', str(extra), not extra))
    chg = sorted(n for n in B['materials'] if C['materials'].get(n) != B['materials'][n])
    rows.append(('existing materials unchanged (no shared edits)', f'changed={chg}', not chg))
    same_t = b['co'].shape == c['co'].shape and np.array_equal(b['lv'], c['lv']) and np.array_equal(b['ls'], c['ls'])
    rows.append(('lamp lens topology identical', f"verts {len(b['co'])} -> {len(c['co'])}, faces {len(b['ls'])} -> {len(c['ls'])}", same_t))
    if b['co'].shape == c['co'].shape:
        d = np.abs(b['co'] - c['co']).max(1); mv = int((d > 0).sum()); dm = float(d.max())
    else:
        mv, dm = -1, float('nan')
    rows.append(('lamp lens moved vertices', f'{mv} (max {dm:.4g} mm)', mv == 0))
    rows.append(('lamp lens open/nonmanifold edges', f"{B['topo']} -> {C['topo']}", B['topo'] == C['topo']))
    if len(b['cls']) == len(c['cls']):
        fb, fc = b['cls'], c['cls']; mapped = np.where(fc == NAME, CFG['material'], fc)
        bad = int((fb != mapped).sum()); n = int((fc == NAME).sum())
        rows.append(('face classes identical (frame -> frame field only)', f'{bad} faces differ; {n} faces on {NAME}', bad == 0))
        if n and same_t:
            ls = list(c['ls']) + [len(c['lv'])]; idx = np.nonzero(fc == NAME)[0]
            ctr = np.array([c['co'][c['lv'][ls[i]:ls[i + 1]]].mean(0) for i in idx]); bb = CFG['bbox']
            u0 = max(bb['u'][0], CFG['field']['pin_u'])
            inside = (np.abs(ctr[:, 1]) >= u0) & (np.abs(ctr[:, 1]) <= bb['u'][1]) & (ctr[:, 2] >= bb['z'][0]) & (ctr[:, 2] <= bb['z'][1])
            rows.append(('field faces inside write set (|y| >= pin_u, bbox)', f'{int(inside.sum())}/{n}', bool(inside.all())))
    else:
        rows.append(('face classes identical (frame -> frame field only)', 'face count changed', False))
    rows.append(('car length mm', f"{B['length']:.4f} -> {C['length']:.4f}", abs(B['length'] - C['length']) < 1e-9 and abs(C['length'] - 150) < 0.05))
    return rows


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'render':
        cmd_render(a[1], a[2])
    elif a[0] == 'sig':
        cmd_sig(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'compare':
        rows = compare(a[1], a[2])
        for n, v, k in rows:
            print('GATE', 'PASS' if k else 'FAIL', n, '|', v)
        sys.exit(0 if all(k for *_, k in rows) else 3)
    else:
        sys.exit('usage: build OUT.blend [variant] | render OUTDIR TAG | sig OUT.json [remote|delface|spike|spill] '
                 '| compare BASE.json CAND.json (plain python)')
