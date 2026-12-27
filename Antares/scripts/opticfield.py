"""Headlamp reflector field (R55 catalogue, P38): broad light and shade across the clear fluted headlamp lens.

Lens finish only. The front lens faces of `headlamp` (Crystal / Prism / Frost flute faces and the Step 119 inboard
field and its edge, normal facing forward) move to private copies of their own materials (`<class> lens field`, same
flat colour) that carry one packed image through a new UV map `opticfield`; the Workbench TEXTURE colour type shows that
image. The image is each class's own colour times one smooth greyscale factor in (u = |y|, z): a bright inboard bowl
over the Step 119 field, an open soft shade on its outboard side (no ring), one broad bright return across the upper
middle, darker toward the slanted outer end and along the lower border (agents/ref/opticfield.json). The factor runs
continuously across the field outline, so its stepped edge gets no tonal line. Every face keeps its class, so the
fluting and the field outline are unchanged; the indicators and the fog lamps are untouched. No vertex moves; no shared
material is edited.

    Blender -b BASE.blend --python-exit-code 1 -P opticfield.py -- build OUT.blend [cand|flat|tint|checker|eye|erase]
    Blender -b X.blend    --python-exit-code 1 -P opticfield.py -- render OUTDIR TAG [quick]
    Blender -b X.blend    --python-exit-code 1 -P opticfield.py -- sig OUT.json [remote|delface|spike|bump]
    python3 opticfield.py compare BASE.json CAND.json       # geometry / material / hash gates

Controls: `flat` (factor 1: the base's flat lens), `tint` (uniform -40 L), `checker` (high-contrast 0.5 mm checker),
`eye` (the trial plus optics.py `build_eye` on the lamp: a recessed bright bowl with a dark ring) and `erase` (the
trial with every front flute face set to one class: fluting erased).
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
CFG = json.loads((REF / 'opticfield.json').read_text())
FIELD_MATS = ('Optic field', 'Optic field edge')


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def lin2srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def face_class(o):
    """Per face: the source material class (private ` lens field` copies map back to their class)."""
    names = [s.material.name if s.material else '' for s in o.material_slots]
    mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
    cls = np.array([n[:-len(CFG['suffix'])] if n.endswith(CFG['suffix']) else n for n in names] or [''], dtype=object)
    return cls[mi]


def front_faces(o, classes=None):
    """Indices of the front lens faces of `classes` (default: the flute classes) inside the lamp box."""
    me = o.data; n = len(me.polygons)
    nrm = arr(me, 'polygons', 'normal', n, k=3); ctr = arr(me, 'polygons', 'center', n, k=3)
    b = CFG['bbox']; cls = face_class(o)
    ok = np.isin(cls, classes or CFG['classes']) & (nrm[:, 0] < CFG['front_nx'])
    ok &= (ctr[:, 0] >= b['x'][0]) & (ctr[:, 0] <= b['x'][1]) & (np.abs(ctr[:, 1]) >= b['u'][0]) & \
          (np.abs(ctr[:, 1]) <= b['u'][1]) & (ctr[:, 2] >= b['z'][0]) & (ctr[:, 2] <= b['z'][1])
    return np.nonzero(ok)[0]


FY, FZ, FR = (10.9, 14.5), (18.6, 20.9), 0.8           # optics.py FIELD_Y / FIELD_Z / FIELD_R (Step 119 field)


def rr_dist(U, Z):
    """Vectorised optics.rr_dist: signed distance (mm) to the Step 119 field rounded rectangle, negative inside."""
    cy, cz = sum(FY) / 2, sum(FZ) / 2; hy, hz = (FY[1] - FY[0]) / 2 - FR, (FZ[1] - FZ[0]) / 2 - FR
    qy, qz = np.abs(np.abs(U) - cy) - hy, np.abs(Z - cz) - hz
    return np.hypot(np.maximum(qy, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qy, qz), 0) - FR


def outline(o, idx, h=0.1):
    """Lens outline in (u, z) from the shaded faces: lower edge z_low(u) and outer end u_out(z), lightly smoothed."""
    me = o.data; c = arr(me, 'polygons', 'center', len(me.polygons), k=3)[idx]; u, z = np.abs(c[:, 1]), c[:, 2]
    b = CFG['bbox']; ug = np.arange(b['u'][0], b['u'][1] + h, h); zg = np.arange(b['z'][0], b['z'][1] + h, h)
    iu = np.clip(((u - ug[0]) / h).astype(int), 0, len(ug) - 1); iz = np.clip(((z - zg[0]) / h).astype(int), 0, len(zg) - 1)
    zl = np.full(len(ug), np.nan); uo = np.full(len(zg), np.nan)
    np.fmin.at(zl, iu, z); np.fmax.at(uo, iz, u)
    ok = ~np.isnan(zl); zl = np.interp(ug, ug[ok], zl[ok]); ok = ~np.isnan(uo); uo = np.interp(zg, zg[ok], uo[ok])
    k = np.ones(5) / 5; sm = lambda a: np.convolve(np.pad(a, 2, mode='edge'), k, 'valid')
    return dict(ug=ug, zl=sm(zl), zg=zg, uo=sm(uo))


def bump(a, b, c, d, x):
    return smoothstep(a, b, x) * (1 - smoothstep(c, d, x))


def factor(U, Z, variant='cand', geo=None):
    """Greyscale factor on each class's own colour (linear). One smooth field over flutes and Step 119 field alike, so the
    finish is continuous across the field outline: bright inboard bowl, one broad bright return across the upper middle,
    an open soft shade on the bowl's outboard side only, darker toward the outer end and along the lower/outer border."""
    if variant in CFG['controls'] and variant != 'checker':
        return np.full_like(U, CFG['controls'][variant]['f'])
    if variant == 'checker':
        c = CFG['controls']['checker']; p = c['pitch_mm']
        k = (np.floor(U / p) + np.floor(Z / p)) % 2
        return np.where(k == 0, c['f'][0], c['f'][1])
    F = CFG['field']; d = rr_dist(U, Z); B = F['base']
    bw = 1 - smoothstep(F['bowl']['hold_mm'], F['bowl']['hold_mm'] + F['bowl']['ramp_mm'], d)
    r = F['return']; e = r['edge']
    rw = bump(r['u'][0] - e, r['u'][0] + e, r['u'][1] - e, r['u'][1] + e, U) * smoothstep(r['z_from'] - e, r['z_from'] + e, Z)
    f = B + bw * (F['bowl']['f'] - B) + (1 - bw) * rw * (r['f'] - B)
    c = F['crescent']
    R = np.hypot(U - sum(FY) / 2, Z - sum(FZ) / 2)       # arc about the bowl centre (a reflector rim, not a bar)
    cw = bump(*c['r'], R) * smoothstep(*c['guard_d'], d) * smoothstep(*c['u_side'], U) * bump(*c['z_open'], Z)
    uo = np.interp(Z, geo['zg'], geo['uo'])
    ow = 1 - smoothstep(0, F['outer']['span_mm'], uo - U)      # follows the slanted outer end, flat at the edge
    bd = F['border']; wd = bd['width_mm']
    zl = np.interp(U, geo['ug'], geo['zl'])
    brw = (1 - smoothstep(0, wd, Z - zl)) * smoothstep(*bd['u_from'], U)
    for w, fv in ((cw, c['f']), (ow, F['outer']['f']), (brw, bd['f'])):
        f = f * (1 - w * (1 - fv))
    return f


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


def shade_lens(variant='cand'):
    """Move the front lens faces to private textured copies of their own classes; returns design info."""
    o = bpy.data.objects[CFG['object']]; me = o.data
    assert o.matrix_world.is_identity and not o.modifiers, o.name
    sys.path.insert(0, str(HERE)); import optics
    assert (optics.FIELD_Y, optics.FIELD_Z, optics.FIELD_R) == (FY, FZ, FR)
    for y, z in ((12.0, 19.0), (14.9, 21.3), (9.8, 17.7), (16.0, 20.0)):
        assert abs(optics.rr_dist(y, z) - float(rr_dist(np.array(y), np.array(z)))) < 1e-9
    CL = list(CFG['classes']) + list(FIELD_MATS)
    idx = front_faces(o, CL); cls = face_class(o)[idx]
    t = CFG['texel_mm']; b = CFG['bbox']; u0, u1 = b['u']; z0, z1 = b['z']
    W = int(math.ceil((u1 - u0) / t)) + 2; Hh = int(math.ceil((z1 - z0) / t)) + 2; K = len(CL)
    u = u0 - t + (np.arange(W) + 0.5) * t; z = z0 - t + (np.arange(Hh) + 0.5) * t
    U, Z = np.meshgrid(u, z); f = factor(U, Z, variant, outline(o, idx))
    tiles = []
    for c in CL:
        base = np.array(bpy.data.materials[c].diffuse_color[:3])
        col = np.minimum(base[None, None, :] * f[..., None], CFG['cap_linear'])
        tiles.append(np.dstack([lin2srgb(col), np.ones_like(U)]))
    px = np.concatenate(tiles, 0)
    im = bpy.data.images.get(CFG['image'])
    if im:
        bpy.data.images.remove(im)
    im = bpy.data.images.new(CFG['image'], W, K * Hh, alpha=False)
    im.colorspace_settings.name = 'sRGB'; im.pixels.foreach_set(px.ravel().astype(np.float32)); im.update(); im.pack()
    uv = me.uv_layers.get(CFG['uv']) or me.uv_layers.new(name=CFG['uv'])
    me.uv_layers.active = uv; uv.active_render = True
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
    ls = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64); lt = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
    P = arr(me, 'vertices', 'co', len(me.vertices), k=3)
    UV = np.zeros((len(me.loops), 2), np.float32)
    for k, c in enumerate(CL):
        sel = idx[cls == c]
        if not len(sel):
            continue
        loops = np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in sel]); Q = P[lv[loops]]
        UV[loops, 0] = (np.abs(Q[:, 1]) - (u0 - t)) / t / W
        UV[loops, 1] = (k * Hh + (Q[:, 2] - (z0 - t)) / t) / (K * Hh)
    uv.data.foreach_set('uv', UV.ravel())
    slots = {}
    for c in CL:
        m = lens_material(c, im); o.data.materials.append(m); slots[c] = len(o.material_slots) - 1
    mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
    for c in CL:
        mi[idx[cls == c]] = slots[c]
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
    fs = f[(U >= 10) & (U <= 23)]
    return dict(variant=variant, faces=int(len(idx)), per_class={c: int((cls == c).sum()) for c in CL},
                image=[W, K * Hh], factor_min=round(float(fs.min()), 3), factor_max=round(float(fs.max()), 3))


def cmd_build(out, variant):
    o = bpy.data.objects[CFG['object']]; extra = {}
    if variant == 'erase':                      # every front flute face to the first class: fluting erased
        names = [s.material.name if s.material else '' for s in o.material_slots]; k = names.index(CFG['classes'][0])
        idx = front_faces(o); mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
        mi[idx] = k; o.data.polygons.foreach_set('material_index', mi.astype(np.int32)); o.data.update()
        extra['erase'] = f'{len(idx)} front flute faces set to {names[k]}'
    info = shade_lens('cand' if variant in ('eye', 'erase') else variant); info.update(extra)
    if variant == 'eye':
        sys.path.insert(0, str(HERE)); import optics
        optics.build_eye(o); info['eye'] = 'optics.build_eye on headlamp'
    print('INFO opticfield', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, flush=True)


# ---------------------------------------------------------------- renders (saved look) and projected masks
PHOTO_VIEWS = ('photo-front', 'photo-side', 'photo-rear-left', 'silver-front-left')
FRAMES = (2, 10, 11)


def camera(name):
    j = json.loads((REF / 'cameras' / f'{name}.json').read_text()); S = bpy.context.scene
    cd = bpy.data.cameras.new('of_' + name); co = bpy.data.objects.new('of_' + name, cd); S.collection.objects.link(co)
    cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36; cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0; cd.clip_start = 10; cd.clip_end = 2000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']


def shots(quick):
    """(name, setup) per view. Timeline markers bind cameras to frames, so they are read and removed (in memory)."""
    S = bpy.context.scene; out = []
    mk = {m.frame: m.camera for m in S.timeline_markers}
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    for v in (('photo-front',) if quick else PHOTO_VIEWS):
        out.append((v, lambda v=v: camera(v)))
    if not quick:
        for f in FRAMES:
            def go(f=f):
                S.frame_set(f); S.camera = mk[f]
                S.render.resolution_x, S.render.resolution_y = 1440, 893
            out.append((f'c{f:02}', go))
    return out


def cmd_render(outdir, tag, quick=False):
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, shadows=sh.show_shadows, cavity=sh.show_cavity, view=S.view_settings.view_transform)
    print('LOOK saved', json.dumps(look), flush=True)
    assert look == dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
                        shadows=False, cavity=False, view='Standard'), look
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    sv = shots(quick)
    for name, go in sv:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, name, flush=True)
    # masks: R = front lens flute faces (P38 target), G = Step 119 field + edge, B = fog lens; alpha = car
    o = bpy.data.objects[CFG['object']]; tgt = front_faces(o); cls = face_class(o)
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    def mk(nm, c):
        m = bpy.data.materials.new(nm); m.diffuse_color = c; return m
    mr, mg, mb = mk('mask R', (1, 0, 0, 1)), mk('mask G', (0, 1, 0, 1)), mk('mask B', (0, 0, 1, 1))
    for m in (mr, mg): o.data.materials.append(m)
    mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
    mi[tgt] = len(o.material_slots) - 2; mi[np.isin(cls, FIELD_MATS)] = len(o.material_slots) - 1
    o.data.polygons.foreach_set('material_index', mi.astype(np.int32)); o.data.update()
    fog = bpy.data.objects.get('fog_lens')
    if fog:
        fog.data.materials.append(mb); k = len(fog.material_slots) - 1; fc = face_class(fog)
        fm = arr(fog.data, 'polygons', 'material_index', len(fog.data.polygons), np.int64)
        fm[np.isin(fc, ('Fog lens',))] = k; fog.data.polygons.foreach_set('material_index', fm.astype(np.int32)); fog.data.update()
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False
    S.display.render_aa = 'OFF'; S.render.film_transparent = True; S.render.image_settings.color_mode = 'RGBA'
    for name, go in sv:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}_mask.png'; bpy.ops.render.render(write_still=True)
        print('MASK', tag, name, flush=True)


# ---------------------------------------------------------------- geometry / material gates
# `sig` (in Blender) writes each file's signature: per-object hashes, material hashes, car length and the headlamp
# arrays; `compare` (plain python) diffs two signatures. Mutations make the challenge controls that must fail.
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
        h.update(repr(face_class(o).tolist()).encode() if len(o.data.polygons) else b'')
        h.update(repr([s.material.name if s.material else None for s in o.material_slots]).encode())
        h.update(repr([u.name for u in o.data.uv_layers]).encode())
    h.update(np.array(o.matrix_world).tobytes()); h.update(repr((o.hide_render, o.parent.name if o.parent else None)).encode())
    return h.hexdigest()


def mutate(kind):
    o = bpy.data.objects[CFG['object']]; me = o.data
    if kind == 'remote':                                  # 0.01 mm move of a vertex far from the lamp
        b = bpy.data.objects['body'].data; P = arr(b, 'vertices', 'co', len(b.vertices), k=3)
        b.vertices[int(np.argmax(P[:, 0]))].co.z += 0.01; b.update()
    elif kind == 'delface':
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[int(front_faces(o)[0])]], context='FACES_ONLY'); bm.to_mesh(me); bm.free()
    elif kind == 'spike':                                 # 2 mm inward spike on a mid-lens vertex
        ff = front_faces(o); me.vertices[me.polygons[int(ff[len(ff) // 2])].vertices[0]].co.x += 2.0
    elif kind == 'bump':                                  # 0.5 mm outward bump of the outermost outline vertex
        P = arr(me, 'vertices', 'co', len(me.vertices), k=3); k = int(np.argmax(np.abs(P[:, 1])))
        me.vertices[k].co.y += 0.5 * float(np.sign(P[k, 1]))
    me.update()


def cmd_sig(out_json, kind=None):
    if kind:
        mutate(kind)
    objs = {o.name: o for o in bpy.data.objects}
    xs = [(o.matrix_world @ Vector(c)).x for o in objs.values() if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    o = objs[CFG['object']]; co, lv, ls = mesh_sig(o)
    np.savez_compressed(str(out_json) + '.npz', co=co, lv=lv, ls=ls, cls=face_class(o).astype(str))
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
    rows.append(('headlamp topology identical', f"verts {len(b['co'])} -> {len(c['co'])}, faces {len(b['ls'])} -> {len(c['ls'])}", same_t))
    if b['co'].shape == c['co'].shape:
        d = np.abs(b['co'] - c['co']).max(1); mv = int((d > 0).sum()); dm = float(d.max())
    else:
        mv, dm = -1, float('nan')
    rows.append(('headlamp moved vertices', f'{mv} (max {dm:.4g} mm)', mv == 0))
    rows.append(('headlamp open/nonmanifold edges', f"{B['topo']} -> {C['topo']}", B['topo'] == C['topo']))
    if len(b['cls']) == len(c['cls']):
        fb, fc = b['cls'], c['cls']; fm = np.isin(fb, FIELD_MATS)
        rows.append(('flute face class mask identical', f'{int((fb != fc).sum())} faces differ', bool((fb == fc).all())))
        rows.append(('Step 119 field/edge mask identical', f'{int(fm.sum())} faces, {int((np.isin(fc, FIELD_MATS) != fm).sum() + (fb[fm] != fc[fm]).sum())} differ',
                     bool((np.isin(fc, FIELD_MATS) == fm).all() and (fb[fm] == fc[fm]).all())))
    else:
        rows.append(('flute face class mask identical', 'face count changed', False))
    rows.append(('car length mm', f"{B['length']:.4f} -> {C['length']:.4f}", abs(B['length'] - C['length']) < 1e-9 and abs(C['length'] - 150) < 0.05))
    return rows


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'render':
        cmd_render(a[1], a[2], quick=len(a) > 3 and a[3] == 'quick')
    elif a[0] == 'sig':
        cmd_sig(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'compare':
        rows = compare(a[1], a[2])
        for n, v, k in rows:
            print('GATE', 'PASS' if k else 'FAIL', n, '|', v)
        sys.exit(0 if all(k for *_, k in rows) else 3)
    else:
        sys.exit('usage: build OUT.blend [variant] | render OUTDIR TAG [quick] | sig OUT.json [remote|delface|spike|bump] '
                 '| compare BASE.json CAND.json (plain python)')
