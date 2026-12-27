"""Wheel inner-window depth (R55 catalogue, P43): a darker back seen through the five wheel windows.

Finish only. In the owner's side photograph the five wheel windows read dark (p10 16.5 front / 22.6 rear) while the
model's read mid-grey (47 / 47): what shows through each window is the flat outboard face of `wheel_back_F/R`
(Graphite, 2.28 mm behind the disc face). `shade_back` moves only those outboard faces (both sides) to one private copy
of Graphite (`Graphite window depth`, same flat colour and roughness) that carries one packed greyscale image through a
new UV map `windowdepth`; the Workbench TEXTURE colour type shows that image. Graphite's dielectric studio specular alone
holds the window at 35 L even with a black colour, so the private copy is metallic (json `spec`): its specular then
follows the attenuated colour. The image is Graphite's own
colour times a smooth attenuation that covers what the gate cameras actually see through the windows: from every
backing texel an aperture ray is cast to every camera and the texel counts as exposed when nothing is hit on the way
(so the footprint is the true projection of the window openings onto the real backing, not a same-radius stencil). The
factor is full strength on the exposed interior and fades to none over `fade_mm` outside it (hidden behind the window
walls). The silver disc, spokes, window walls, rim dish, nuts and tyres are untouched; no vertex moves; no shared
material is edited. Numbers in agents/ref/windowdepth.json.

    Blender -b BASE.blend --python-exit-code 1 -P windowdepth.py -- build OUT.blend [cand|identity|black|blackflat|darksilver|sector14|rimarc]
    Blender -b X.blend    --python-exit-code 1 -P windowdepth.py -- render OUTDIR TAG [quick|close]
    Blender -b X.blend    --python-exit-code 1 -P windowdepth.py -- sig OUT.json [remote|delface|spike|spill]
    python3 windowdepth.py compare BASE.json CAND.json       # geometry / material gates

Controls: `identity` (factor 1 and Graphite's own finish: the base backing through the new material), `black` (pure
black plug over the whole outboard back), `blackflat` (black colour with Graphite's own finish: colour-only darkening at
its limit), `darksilver` (the trial plus a darker private silver on the outboard disc faces), `sector14` (the trial
plus P30's +-14 deg rim sector spill) and `rimarc` (the trial plus a separated dark rim arc).
"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np
try:
    import bpy
    from mathutils import Vector, Quaternion
except ImportError:                     # `compare` runs in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'windowdepth.json').read_text())
AXLES = ('F', 'R')


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def lin2srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def outboard_faces(o, ax):
    """Outboard (outward-facing, |y| = back_abs_y) faces of a wheel back, both sides."""
    me = o.data; n = len(me.polygons)
    nrm = arr(me, 'polygons', 'normal', n, k=3); ctr = arr(me, 'polygons', 'center', n, k=3)
    ok = (np.sign(ctr[:, 1]) * nrm[:, 1] > 0.99) & (np.abs(np.abs(ctr[:, 1]) - CFG['back_abs_y'][ax]) < 1e-3)
    return np.nonzero(ok)[0]


# ---------------------------------------------------------------- cameras
def cam_json(name):
    if name in CFG['extra_cameras']:
        return dict(CFG['extra_cameras'][name])
    return json.loads((REF / 'cameras' / f'{name}.json').read_text())


def camera(name, scale=1):
    j = cam_json(name); S = bpy.context.scene
    cd = bpy.data.cameras.new('wd_' + name); co = bpy.data.objects.new('wd_' + name, cd); S.collection.objects.link(co)
    cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36; cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0; cd.clip_start = 10; cd.clip_end = 2000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width'] * scale; S.render.resolution_y = j['height'] * scale
    return co


# ---------------------------------------------------------------- footprint and factor
def exposed(ax):
    """Boolean grid (z rows, x cols) on the backing plane of axle `ax`: texels that some footprint camera sees through a
    window, r >= window_rmin_mm (aperture ray from the texel to the camera hits nothing; hidden-render hits are skipped). The left face is
    tested with every camera moved to the left side (y = -|y|); the car is mirror-symmetric, so the right face uses the
    same footprint and both sides are identical."""
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    cx, cz = CFG['centre_xz'][ax]; yb = CFG['back_abs_y'][ax]; h = CFG['half_mm']; t = CFG['ray_texel_mm']
    g = np.arange(-h + t / 2, h, t); n = len(g); E = np.zeros((n, n), bool)
    rmax = 6.70; rmin = CFG['window_rmin_mm']        # rmin keeps the hub lug bores (backing seen at r < 2.3) out
    for name in CFG['footprint_cameras']:
        x, y, z = cam_json(name)['location']; L = Vector((x, -abs(y), z))
        for i, dz in enumerate(g):
            for k, dx in enumerate(g):
                if E[i, k] or not rmin * rmin <= dx * dx + dz * dz <= rmax * rmax:
                    continue
                p = Vector((cx + dx, -(yb + 1e-4), cz + dz)); d = L - p; dist = d.length; d.normalize()
                o = p; free = True
                for _ in range(4):
                    hit, loc_h, _, _, ob, _ = S.ray_cast(dg, o, d, distance=dist)
                    if not hit:
                        break
                    if ob.hide_render or ob.name.startswith('wd_'):
                        dist -= (loc_h - o).length + 1e-4; o = loc_h + d * 1e-4; continue
                    free = False; break
                E[i, k] = free
    return g, E


def disk_dilate(M, rad):
    """Boolean dilation by a disc of `rad` texels (FFT convolution)."""
    if rad <= 0:
        return M.copy()
    r = int(math.ceil(rad)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; K = (xx * xx + yy * yy <= rad * rad).astype(float)
    H, W = M.shape; P = np.zeros((H + 2 * r, W + 2 * r)); P[r:r + H, r:r + W] = M
    F = np.fft.rfft2(P, s=(H + 4 * r, W + 4 * r)) * np.fft.rfft2(K, s=(H + 4 * r, W + 4 * r))
    C = np.fft.irfft2(F, s=(H + 4 * r, W + 4 * r))[2 * r:2 * r + H, 2 * r:2 * r + W]
    return C > 0.5


def factor(ax, variant, E_tex):
    """Attenuation on the texture grid: 1 - (1 - f) * w, w = 1 on the exposed interior fading to 0 over fade_mm outside."""
    if variant in ('identity', 'black', 'blackflat'):
        return np.full(E_tex.shape, CFG['controls'][variant]['factor']), np.zeros(E_tex.shape)
    t = CFG['texel_mm']; nsteps = int(round(CFG['fade_mm'] / t))
    d = np.full(E_tex.shape, np.inf); d[E_tex] = 0.0; prev = E_tex
    for k in range(1, nsteps + 1):                 # outside distance to the exposed set, texel rings (disc dilations)
        cur = disk_dilate(E_tex, k); d[cur & ~prev] = k * t; prev = cur
    w = 1 - smoothstep(0.0, CFG['fade_mm'], d); w[~np.isfinite(d)] = 0.0
    f = CFG['factor'][ax]
    return 1 - (1 - f) * w, w


def private(src, name, f=None):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials[src].copy(); m.name = name
    if f is not None:
        m.diffuse_color = tuple(c * f for c in m.diffuse_color[:3]) + (1.0,)
    return m


def back_material(im, metallic):
    """opticfield.py::lens_material pattern: a private copy of Graphite showing the packed image through UV `windowdepth`,
    with the json's metallic so that its studio specular follows the attenuated colour (roughness kept)."""
    m = private(CFG['source_material'], CFG['material']); m.metallic = metallic
    m.use_nodes = True; nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = im; tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = CFG['uv']; nt.links.new(uvn.outputs['UV'], tex.inputs['Vector'])
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = metallic
    nt.nodes.active = tex
    return m


def shade_back(variant='cand'):
    """Move the outboard faces of both wheel backs to the private textured Graphite copy; returns design info."""
    t = CFG['texel_mm']; h = CFG['half_mm']; N = int(round(2 * h / t)); info = dict(variant=variant, axles={})
    base = np.array(bpy.data.materials[CFG['source_material']].diffuse_color[:3])
    tiles = []; foot = {}
    for ax in AXLES:
        o = bpy.data.objects[CFG['objects'][ax]]
        assert o.matrix_world.is_identity and not o.modifiers, o.name
        g, E = exposed(ax); foot[ax] = (g, E)
        tg = np.arange(-h + t / 2, h, t)[:N]
        ii = np.clip(((tg + h) / CFG['ray_texel_mm']).astype(int), 0, len(g) - 1)
        E_tex = E[np.ix_(ii, ii)]
        f, w = factor(ax, variant, E_tex)
        col = base[None, None, :] * f[..., None]
        tiles.append(np.dstack([lin2srgb(col), np.ones((N, N))]))
        info['axles'][ax] = dict(exposed_mm2=round(float(E.sum()) * CFG['ray_texel_mm'] ** 2, 3),
                                 footprint_mm2=round(float((w > 0).sum()) * t * t, 3),
                                 factor_min=round(float(f.min()), 3), factor_max=round(float(f.max()), 3))
    px = np.concatenate(tiles, 0)
    im = bpy.data.images.get(CFG['image'])
    if im:
        bpy.data.images.remove(im)
    im = bpy.data.images.new(CFG['image'], N, 2 * N, alpha=False)
    im.colorspace_settings.name = 'sRGB'; im.pixels.foreach_set(px.ravel().astype(np.float32)); im.update(); im.pack()
    metallic = CFG['spec']['metallic']
    if variant in ('black', 'blackflat'):
        metallic = CFG['controls'][variant]['metallic']
    elif variant == 'identity':
        metallic = bpy.data.materials[CFG['source_material']].metallic
    m = back_material(im, metallic); info['metallic'] = metallic
    for k, ax in enumerate(AXLES):
        o = bpy.data.objects[CFG['objects'][ax]]; me = o.data; idx = outboard_faces(o, ax)
        cx, cz = CFG['centre_xz'][ax]
        uv = me.uv_layers.get(CFG['uv']) or me.uv_layers.new(name=CFG['uv'])
        me.uv_layers.active = uv; uv.active_render = True
        lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
        P = arr(me, 'vertices', 'co', len(me.vertices), k=3)
        Q = P[lv]
        UV = np.c_[(Q[:, 0] - cx + h) / (2 * h), (k * N + (Q[:, 2] - cz + h) / t) / (2 * N)].astype(np.float32)
        uv.data.foreach_set('uv', UV.ravel())
        o.data.materials.append(m); slot = len(o.material_slots) - 1
        mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64); mi[idx] = slot
        me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
        info['axles'][ax]['faces'] = int(len(idx))
    info['image'] = [N, 2 * N]
    return info, foot


# ---------------------------------------------------------------- bad controls
def window_phase(g, E, ax):
    """Window centre phase (deg) from the side camera's exposed set: angle of sum exp(5 i theta) over r 4-5.5."""
    cx, cz = CFG['centre_xz'][ax]; Z, X = np.meshgrid(g, g, indexing='ij'); r = np.hypot(X, Z)
    m = E & (r > 4.0) & (r < 5.5); th = np.arctan2(Z[m], X[m])
    return math.degrees(np.angle(np.exp(5j * th).sum()) / 5)


def paint_sector(ax, phi0, half, rr, max_abs_y=None, outward=False, name='Graphite control'):
    """Rim faces within +-half deg of a window centre at r in rr (optionally behind the disc face, or outward-facing only)
    to a private dark copy of Graphite (a control: never shipped)."""
    o = bpy.data.objects['rim_' + ax]; me = o.data; n = len(me.polygons)
    c = arr(me, 'polygons', 'center', n, k=3); nrm = arr(me, 'polygons', 'normal', n, k=3)
    cx, cz = CFG['centre_xz'][ax]; r = np.hypot(c[:, 0] - cx, c[:, 2] - cz)
    ang = np.degrees(np.arctan2(c[:, 2] - cz, c[:, 0] - cx)); off = (ang - phi0 + 36) % 72 - 36
    ok = (np.abs(off) <= half) & (r >= rr[0]) & (r <= rr[1])
    if max_abs_y is not None:
        ok &= np.abs(c[:, 1]) <= max_abs_y
    if outward:
        ok &= np.sign(c[:, 1]) * nrm[:, 1] > 0.5
    m = bpy.data.materials.get(name) or private(CFG['source_material'], name, CFG['control_dark_factor'])
    if m.name not in [s.material.name for s in o.material_slots if s.material]:
        o.data.materials.append(m)
    slot = [s.material.name for s in o.material_slots].index(m.name)
    mi = arr(me, 'polygons', 'material_index', n, np.int64); mi[ok] = slot
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
    return int(ok.sum())


def cmd_build(out, variant):
    info, foot = shade_back('cand' if variant in ('darksilver', 'sector14', 'rimarc') else variant)
    if variant == 'darksilver':
        m = private('Wheel silver', 'Wheel silver control', CFG['controls']['darksilver']['silver_factor']); cnt = 0
        for ax in AXLES:
            o = bpy.data.objects['disc_' + ax]; me = o.data; n = len(me.polygons)
            c = arr(me, 'polygons', 'center', n, k=3); nrm = arr(me, 'polygons', 'normal', n, k=3)
            ok = (np.sign(c[:, 1]) * nrm[:, 1] > 0.5) & (np.abs(c[:, 1]) > 25.6)
            o.data.materials.append(m); mi = arr(me, 'polygons', 'material_index', n, np.int64); mi[ok] = len(o.material_slots) - 1
            me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update(); cnt += int(ok.sum())
        info['darksilver_faces'] = cnt
    elif variant in ('sector14', 'rimarc'):
        C = CFG['controls'][variant]; info[variant] = {}
        for ax in AXLES:
            phi0 = window_phase(*foot[ax], ax)
            if variant == 'sector14':
                k = paint_sector(ax, phi0, C['half_deg'], C['r'], max_abs_y=C['max_abs_y'])
            else:
                k = paint_sector(ax, phi0, C['half_deg'], C['r'], outward=True)
            info[variant][ax] = dict(phi0=round(phi0, 2), faces=k)
    print('INFO windowdepth', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, flush=True)


# ---------------------------------------------------------------- renders (saved look) and projected masks
PHOTO_VIEWS = ('photo-side', 'photo-front', 'photo-rear-left', 'silver-front-left', 'wing_FL', 'quarter_L')
CLOSE_VIEWS = ('photo-side', 'photo-front', 'wing_FL', 'quarter_L')
FRAMES = (2, 10, 11)


def shots(mode):
    """(name, setup) per view. Timeline markers bind cameras to frames, so they are read and removed (in memory)."""
    S = bpy.context.scene; out = []
    mk = {m.frame: m.camera for m in S.timeline_markers}
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    if mode == 'quick':
        return [('photo-side', lambda: camera('photo-side'))]
    if mode == 'close':                         # 2x close-ups for the continuity gate
        return [(f'{v}_2x', lambda v=v: camera(v, 2)) for v in CLOSE_VIEWS]
    for v in PHOTO_VIEWS:
        out.append((v, lambda v=v: camera(v)))
    for f in FRAMES:
        def go(f=f):
            S.frame_set(f); S.camera = mk[f]
            S.render.resolution_x, S.render.resolution_y = 1440, 893
        out.append((f'c{f:02}', go))
    return out


def cmd_render(outdir, tag, mode='full'):
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, shadows=sh.show_shadows, cavity=sh.show_cavity, view=S.view_settings.view_transform)
    print('LOOK saved', json.dumps(look), flush=True)
    assert look == dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
                        shadows=False, cavity=False, view='Standard'), look
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    sv = shots(mode)
    for name, go in sv:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, name, flush=True)
    # masks: R = wheel-back outboard faces (P43 target), G = silver disc + rim + nuts, B = tyres; alpha = car
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    def mk(nm, c):
        m = bpy.data.materials.new(nm); m.diffuse_color = c; return m
    mr, mg, mb = mk('mask R', (1, 0, 0, 1)), mk('mask G', (0, 1, 0, 1)), mk('mask B', (0, 0, 1, 1))
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data; n = len(me.polygons)
        if o.name in CFG['objects'].values():
            ax = o.name[-1]; o.data.materials.append(mr); mi = arr(me, 'polygons', 'material_index', n, np.int64)
            mi[outboard_faces(o, ax)] = len(o.material_slots) - 1
            me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
        elif o.name.startswith(('disc_', 'rim_', 'nut', 'lug')):
            o.data.materials.append(mg); me.polygons.foreach_set('material_index', np.full(n, len(o.material_slots) - 1, np.int32)); me.update()
        elif o.name.startswith('tyre_'):
            o.data.materials.append(mb); me.polygons.foreach_set('material_index', np.full(n, len(o.material_slots) - 1, np.int32)); me.update()
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False
    S.display.render_aa = 'OFF'; S.render.film_transparent = True; S.render.image_settings.color_mode = 'RGBA'
    for name, go in sv:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}_mask.png'; bpy.ops.render.render(write_still=True)
        print('MASK', tag, name, flush=True)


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


def face_mats(o):
    names = [s.material.name if s.material else '' for s in o.material_slots] or ['']
    mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
    return np.array(names, dtype=object)[mi]


def obj_sig(o):
    h = hashlib.sha256()
    if o.type == 'MESH':
        for a in mesh_sig(o): h.update(a.tobytes())
        h.update(repr(face_mats(o).tolist()).encode() if len(o.data.polygons) else b'')
        h.update(repr([s.material.name if s.material else None for s in o.material_slots]).encode())
        h.update(repr([u.name for u in o.data.uv_layers]).encode())
    h.update(np.array(o.matrix_world).tobytes()); h.update(repr((o.hide_render, o.parent.name if o.parent else None)).encode())
    return h.hexdigest()


def mutate(kind):
    o = bpy.data.objects[CFG['objects']['F']]; me = o.data
    if kind == 'remote':                                  # 0.01 mm move of a vertex far from the wheels
        b = bpy.data.objects['body'].data; P = arr(b, 'vertices', 'co', len(b.vertices), k=3)
        b.vertices[int(np.argmax(P[:, 2]))].co.z += 0.01; b.update()
    elif kind == 'delface':
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[int(outboard_faces(o, 'F')[0])]], context='FACES_ONLY'); bm.to_mesh(me); bm.free()
    elif kind == 'spike':                                 # 2 mm spike of a backing vertex out through the disc
        k = int(np.argmin(arr(me, 'vertices', 'co', len(me.vertices), k=3)[:, 1])); me.vertices[k].co.y -= 2.0
    elif kind == 'spill':                                 # shared-material spill: edit Graphite itself
        m = bpy.data.materials[CFG['source_material']]; m.diffuse_color = tuple(c * 0.3 for c in m.diffuse_color[:3]) + (1.0,)
    me.update()


def cmd_sig(out_json, kind=None):
    if kind:
        mutate(kind)
    objs = {o.name: o for o in bpy.data.objects}
    xs = [(o.matrix_world @ Vector(c)).x for o in objs.values() if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    arrays = {}
    for ax in AXLES:
        o = objs[CFG['objects'][ax]]; co, lv, ls = mesh_sig(o)
        arrays.update({f'co_{ax}': co, f'lv_{ax}': lv, f'ls_{ax}': ls, f'mat_{ax}': face_mats(o).astype(str)})
    np.savez_compressed(str(out_json) + '.npz', **arrays)
    def ext(n, i):
        P = arr(objs[n].data, 'vertices', 'co', len(objs[n].data.vertices), k=3); return float(P[:, i].max() - P[:, i].min())
    def ymax(n):
        P = arr(objs[n].data, 'vertices', 'co', len(objs[n].data.vertices), k=3); return float(np.abs(P[:, 1]).max())
    sig = dict(objects={n: obj_sig(x) for n, x in objs.items()}, materials={m.name: mat_sig(m) for m in bpy.data.materials},
               images=sorted(i.name for i in bpy.data.images), length=max(xs) - min(xs),
               topo={ax: topo(objs[CFG['objects'][ax]]) for ax in AXLES},
               dish={ax: ymax('rim_' + ax) - ymax('disc_' + ax) for ax in AXLES},
               tyre_span={ax: ext('tyre_' + ax, 0) for ax in AXLES})
    Path(out_json).write_text(json.dumps(sig, indent=0)); print('SIG', out_json, kind, flush=True)


def compare(bj, cj):
    """Rows (name, value, pass) for candidate signature cj against base bj."""
    B, C = json.loads(Path(bj).read_text()), json.loads(Path(cj).read_text())
    b, c = np.load(bj + '.npz'), np.load(cj + '.npz'); rows = []
    ws = set(CFG['objects'].values())
    out = sorted(n for n in B['objects'] if n not in ws)
    diff = [n for n in out if B['objects'][n] != C['objects'].get(n)]
    rows.append(('objects outside write set hash-identical', f'{len(out) - len(diff)}/{len(out)} identical, differ={diff[:4]}', not diff))
    extra = sorted(set(C['objects']) - set(B['objects'])); rows.append(('no new objects', str(extra), not extra))
    chg = sorted(n for n in B['materials'] if C['materials'].get(n) != B['materials'][n])
    rows.append(('existing materials unchanged (no shared edits)', f'changed={chg}', not chg))
    for ax in AXLES:
        same_t = b[f'co_{ax}'].shape == c[f'co_{ax}'].shape and np.array_equal(b[f'lv_{ax}'], c[f'lv_{ax}']) and \
            np.array_equal(b[f'ls_{ax}'], c[f'ls_{ax}'])
        rows.append((f'wheel_back_{ax} topology identical', f"verts {len(b[f'co_{ax}'])} -> {len(c[f'co_{ax}'])}, faces "
                     f"{len(b[f'ls_{ax}'])} -> {len(c[f'ls_{ax}'])}", same_t))
        if b[f'co_{ax}'].shape == c[f'co_{ax}'].shape:
            d = np.abs(b[f'co_{ax}'] - c[f'co_{ax}']).max(1); mv = int((d > 0).sum()); dm = float(d.max())
        else:
            mv, dm = -1, float('nan')
        rows.append((f'wheel_back_{ax} moved vertices', f'{mv} (max {dm:.4g} mm)', mv == 0))
        rows.append((f'wheel_back_{ax} open/nonmanifold edges', f"{B['topo'][ax]} -> {C['topo'][ax]}", B['topo'][ax] == C['topo'][ax]))
        if len(b[f'mat_{ax}']) == len(c[f'mat_{ax}']):
            fb, fc = b[f'mat_{ax}'], c[f'mat_{ax}']; ch = fb != fc
            ok = bool(((fb[ch] == CFG['source_material']) & (fc[ch] == CFG['material'])).all())
            rows.append((f'wheel_back_{ax} only Graphite -> {CFG["material"]}', f'{int(ch.sum())} faces moved, all Graphite->private: {ok}', ok))
        else:
            rows.append((f'wheel_back_{ax} only Graphite -> {CFG["material"]}', 'face count changed', False))
        rows.append((f'rim dish {ax} mm (0.719)', f"{B['dish'][ax]:.4f} -> {C['dish'][ax]:.4f}", abs(B['dish'][ax] - C['dish'][ax]) < 1e-9))
        rows.append((f'tyre span {ax} mm (19.332)', f"{B['tyre_span'][ax]:.4f} -> {C['tyre_span'][ax]:.4f}",
                     abs(B['tyre_span'][ax] - C['tyre_span'][ax]) < 1e-9))
    rows.append(('car length mm', f"{B['length']:.4f} -> {C['length']:.4f}", abs(B['length'] - C['length']) < 1e-9 and abs(C['length'] - 150) < 0.05))
    return rows


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'render':
        cmd_render(a[1], a[2], a[3] if len(a) > 3 else 'full')
    elif a[0] == 'sig':
        cmd_sig(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'compare':
        rows = compare(a[1], a[2])
        for n, v, k in rows:
            print('GATE', 'PASS' if k else 'FAIL', n, '|', v)
        sys.exit(0 if all(k for *_, k in rows) else 3)
    else:
        sys.exit('usage: build OUT.blend [variant] | render OUTDIR TAG [full|quick|close] | sig OUT.json [remote|delface|spike|spill] '
                 '| compare BASE.json CAND.json (plain python)')
