"""One-sided dark auxiliary recess beside the near fog lamp (R55 catalogue, P55 / S06).

Finish only, near (+Y) side only. The front-facing original `Matte` faces of `body` inside the patch box
(agents/ref/auxreturn.json `patch`, between the fog lamp and the intake slot) move to one private copy of `Matte`
(`Matte aux return`, same viewport colour, roughness and metallic) that carries one packed image through a new UV map
`auxreturn`; the Workbench TEXTURE colour type shows that image. The image is the paint colour times one smooth factor
in (y, z): a rounded dark inset (span 2.56 mm, height 0.68 mm, corner R0.16) with a lower soft lighter return, fading
back to exactly the paint colour well inside the patch, so the patch outline gets no tonal line. No vertex moves; no
shared material is edited; the opposite (-Y) side, the fog lamp cups and the intake are untouched.

    Blender -b BASE.blend --python-exit-code 1 -P auxreturn.py -- build OUT.blend [cand|fallback|floor|black|erase|shift|bridge|mirror|offmask|spill|uvshift]
    Blender -b X.blend    --python-exit-code 1 -P auxreturn.py -- render OUTDIR TAG [view,view,...]
    Blender -b X.blend    --python-exit-code 1 -P auxreturn.py -- masks OUTDIR TAG [view,view,...] [1|-1]   (-1: mirrored -Y patch)
    Blender -b X.blend    --python-exit-code 1 -P auxreturn.py -- rays OUT.json
    Blender -b X.blend    --python-exit-code 1 -P auxreturn.py -- sig OUT.json [remote|delface]
    python3 auxreturn.py compare BASE.json CAND.json       # geometry / material / hash gates

Controls (auxreturn.json `controls`): `black` flat black rectangle, `erase` trial without its return, `shift` trial
moved 0.45 mm toward the slot, `bridge` dark band to the slot, `mirror` trial on both sides (must lose); `floor` is the
preflight ideal-black inset (achievable contrast). Challenge mutations: `offmask` dark patch outside the box, `spill`
the cue written into shared `Matte`, `uvshift` the UV displaced 0.30 mm, `remote`/`delface` signature edits.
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
CFG = json.loads((REF / 'auxreturn.json').read_text())


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def lin2srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def rr_dist(Y, Z, c, sy, h, r):
    """Signed distance (mm) to the rounded rectangle centred c, full span sy x h, corner radius r; negative inside."""
    qy = np.abs(Y - c[0]) - (sy / 2 - r); qz = np.abs(Z - c[1]) - (h / 2 - r)
    return np.hypot(np.maximum(qy, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qy, qz), 0) - r


def params(variant):
    p = json.loads(json.dumps(CFG['inset']))
    if variant == 'fallback':
        fb = CFG['fallback']; p['f_in'] = fb['f_in']; p['return'] = fb['return']
    if variant in ('floor', 'erase'):
        p['return'] = None
    if variant == 'floor':
        p['f_in'] = 0.0
    if variant == 'shift':
        p['centre'] = [p['centre'][0] - 0.45, p['centre'][1]]
    return p


def factor(Y, Z, variant='cand'):
    """Linear factor on the paint colour: 1 outside the inset (exactly the paint), f_in inside, a soft lighter return
    along the straight lower edge of the inset, fading out toward both ends."""
    p = params(variant); c, sy, h, r = p['centre'], p['span_y'], p['height'], p['radius']
    Z = Z - p.get('tilt', 0.0) * (Y - c[0])      # the inset follows the D54 manual chord (shear about the centre)
    d = rr_dist(Y, Z, c, sy, h, r)
    if variant == 'black':                       # flat black rectangle: hard edge, no fade, no return
        return np.where(d <= 0, 0.0, 1.0)
    w = 1 - smoothstep(-p['edge_in'], p['edge_out'], d)
    f = 1 + w * (p['f_in'] - 1)
    rt = p['return']
    if rt:
        s = rt['soft']; zl = c[1] - h / 2
        band = smoothstep(zl - s, zl + s, Z) * (1 - smoothstep(zl + rt['height'] - s, zl + rt['height'] + s, Z))
        ends = smoothstep(0, rt['end_soft'], sy / 2 - r - np.abs(Y - c[0]))
        rw = band * ends * w
        f = f * (1 - rw) + rw * rt['f']
    if variant == 'bridge':                      # dark band at the inset height from the inset end to the slot
        y0 = c[0] - sy / 2; zz = np.abs(Z - c[1]) <= h / 2 - r
        f = np.where(zz & (Y <= y0 + r) & (Y >= CFG['bridge_y']), p['f_in'], f)
    return f


def target_faces(o, box, sign=1, mats=None):
    """Front-facing faces of `body` on the original paint slot(s) whose centre lies in the (signed) patch box."""
    me = o.data; n = len(me.polygons)
    nrm = arr(me, 'polygons', 'normal', n, k=3); ctr = arr(me, 'polygons', 'center', n, k=3)
    mi = arr(me, 'polygons', 'material_index', n, np.int64)
    names = [s.material.name if s.material else '' for s in o.material_slots]
    paint = np.array([nm in (mats or (CFG['source_material'],)) for nm in names])[mi]
    yy = sign * ctr[:, 1]
    ok = paint & (nrm[:, 0] < CFG['front_nx'])
    ok &= (ctr[:, 0] >= box['x'][0]) & (ctr[:, 0] <= box['x'][1]) & (yy >= box['y'][0]) & (yy <= box['y'][1]) \
        & (ctr[:, 2] >= box['z'][0]) & (ctr[:, 2] <= box['z'][1])
    return np.nonzero(ok)[0]


def shade(variant='cand'):
    o = bpy.data.objects[CFG['object']]; me = o.data
    assert o.matrix_world.is_identity and not o.modifiers, o.name
    assert me.uv_layers.get(CFG['uv']) is None and bpy.data.materials.get(CFG['material']) is None, 'already shaded'
    box = json.loads(json.dumps(CFG['patch']))
    if variant == 'shift':                       # keep the fade on paint: grow the face set by the shift
        box['y'][0] -= 0.45
    if variant == 'bridge':
        box['y'][0] = CFG['bridge_y'] - 0.05
    if variant == 'offmask':                     # challenge: same field written 3 mm higher, outside the patch box
        box = dict(x=[-73.6, -72.0], y=box['y'], z=[box['z'][0] + 3.0, box['z'][1] + 3.0])
    sides = [1, -1] if variant == 'mirror' else [1]
    idx = {s: target_faces(o, box, s) for s in sides}
    t = CFG['texel_mm']; y0, y1 = box['y']; z0, z1 = box['z']
    W = int(math.ceil((y1 - y0) / t)) + 2; H = int(math.ceil((z1 - z0) / t)) + 2
    yv = y0 - t + (np.arange(W) + 0.5) * t; zv = z0 - t + (np.arange(H) + 0.5) * t
    Y, Z = np.meshgrid(yv, zv)
    f = factor(Y, Z - (3.0 if variant == 'offmask' else 0.0), 'cand' if variant in ('mirror', 'offmask', 'spill', 'uvshift') else variant)
    src = bpy.data.materials[CFG['source_material']]
    base = np.array(src.diffuse_color[:3])
    col = np.clip(base[None, None, :] * f[..., None], 0, 1)
    px = np.dstack([lin2srgb(col), np.ones_like(Y)]).astype(np.float32)
    im = bpy.data.images.new(CFG['image'], W, H, alpha=False, float_buffer=False)
    im.colorspace_settings.name = 'sRGB'; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    uv = me.uv_layers.new(name=CFG['uv']); me.uv_layers.active = uv; uv.active_render = True
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
    ls = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64); lt = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
    P = arr(me, 'vertices', 'co', len(me.vertices), k=3)
    UV = np.zeros((len(me.loops), 2), np.float32)
    du = 0.30 / t / W if variant == 'uvshift' else 0.0
    for s, sel in idx.items():
        loops = np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in sel]); Q = P[lv[loops]]
        UV[loops, 0] = (s * Q[:, 1] - (y0 - t)) / t / W + du
        UV[loops, 1] = (Q[:, 2] - (z0 - t)) / t / H
    uv.data.foreach_set('uv', UV.ravel())
    if variant == 'spill':                       # challenge: the cue written into the shared paint material itself
        m = src
    else:
        m = src.copy(); m.name = CFG['material']
        if variant == 'fallback' and CFG['fallback'].get('roughness') is not None:
            m.roughness = CFG['fallback']['roughness']
    m.use_nodes = True; nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = im; tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = CFG['uv']; nt.links.new(uvn.outputs['UV'], tex.inputs['Vector'])
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.nodes.active = tex
    if variant != 'spill':
        o.data.materials.append(m); k = len(o.material_slots) - 1
        mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
        for sel in idx.values():
            mi[sel] = k
        me.polygons.foreach_set('material_index', mi.astype(np.int32))
    me.update()
    inner = f[(np.abs(Y - CFG['inset']['centre'][0]) < 0.8) & (np.abs(Z - CFG['inset']['centre'][1]) < 0.15)]
    edge = np.r_[f[0], f[-1], f[:, 0], f[:, -1]]
    return dict(variant=variant, faces={str(s): int(len(v)) for s, v in idx.items()}, image=[W, H],
                y_range=[float(min(P[me.polygons[i].vertices[0]][1] for i in v)) for v in idx.values()],
                factor_min=round(float(f.min()), 4), factor_max=round(float(f.max()), 4),
                factor_inner_median=round(float(np.median(inner)), 4), factor_on_box_edge=[round(float(edge.min()), 6), round(float(edge.max()), 6)])


def cmd_build(out, variant):
    info = shade(variant)
    print('INFO auxreturn', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, flush=True)


# ---------------------------------------------------------------- renders (saved look), masks and exact rays
VIEWS = ('photo-front', 'photo-side', 'photo-rear-left', 'photo-rear-right', 'silver-front-left', 'owner-front',
         'green-side', 'c02', 'c10', 'c11')


def cam_json(name):
    return json.loads((REF / 'cameras' / f'{name}.json').read_text())


def camera(name):
    j = cam_json(name); S = bpy.context.scene
    cd = bpy.data.cameras.new('ar_' + name); co = bpy.data.objects.new('ar_' + name, cd); S.collection.objects.link(co)
    cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36; cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0; cd.clip_start = 10; cd.clip_end = 2000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']


def setups(views):
    S = bpy.context.scene; mk = {m.frame: m.camera for m in S.timeline_markers}
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    out = []
    for v in views:
        if v.startswith('c') and v[1:].isdigit():
            def go(f=int(v[1:])):
                S.frame_set(f); S.camera = mk[f]; S.render.resolution_x, S.render.resolution_y = 1440, 893
        else:
            def go(v=v):
                camera(v)
        out.append((v, go))
    return out


def cmd_render(outdir, tag, views=VIEWS, masks_only=False, sign=1):
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, shadows=sh.show_shadows, cavity=sh.show_cavity, view=S.view_settings.view_transform)
    assert look == dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
                        shadows=False, cavity=False, view='Standard'), look
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    sv = setups(views)
    for name, go in ([] if masks_only else sv):
        go(); S.render.filepath = f'{outdir}/{tag}_{name}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, name, flush=True)
    # masks (flat, no AA): R = the ruled +Y patch faces (front-facing paint or private paint, centre in the box; fixed by
    # geometry, not by which faces carry the private material), G = fog lamp objects,
    # B = the intake slot / non-paint body faces near the recess; alpha = car
    o = bpy.data.objects[CFG['object']]; me = o.data
    names = [s.material.name if s.material else '' for s in o.material_slots]
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    def mk(nm, c):
        m = bpy.data.materials.new(nm); m.diffuse_color = c; return m
    mr, mb = mk('mask R', (1, 0, 0, 1)), mk('mask B', (0, 0, 1, 1)); mg = mk('mask G', (0, 1, 0, 1))
    n = len(me.polygons); ctr = arr(me, 'polygons', 'center', n, k=3); mi = arr(me, 'polygons', 'material_index', n, np.int64)
    nm = np.array(names, dtype=object)[mi]
    b = CFG['patch']
    inbox = lambda s: (ctr[:, 0] >= b['x'][0] - 1) & (ctr[:, 0] <= b['x'][1] + 1) & (s * ctr[:, 1] >= b['y'][0] - 4) & \
        (s * ctr[:, 1] <= b['y'][1] + 1) & (ctr[:, 2] >= b['z'][0] - 1) & (ctr[:, 2] <= b['z'][1] + 1)
    red = np.zeros(n, bool); red[target_faces(o, CFG['patch'], sign, (CFG['source_material'], CFG['material']))] = True
    me.materials.append(mr); me.materials.append(mb); kr, kb = len(me.materials) - 2, len(me.materials) - 1
    slot = (nm != CFG['source_material']) & (nm != CFG['material']) & (inbox(1) | inbox(-1))
    mi[slot] = kb; mi[red] = kr
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and ob.name.startswith('fog'):
            ob.data.materials.append(mg); k = len(ob.material_slots) - 1
            ob.data.polygons.foreach_set('material_index', np.full(len(ob.data.polygons), k, np.int32)); ob.data.update()
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False
    S.display.render_aa = 'OFF'; S.render.film_transparent = True; S.render.image_settings.color_mode = 'RGBA'
    for name, go in sv:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}_mask.png'; bpy.ops.render.render(write_still=True)
        print('MASK', tag, name, flush=True)


def ray(n, x, y, dg):
    """Exact centre ray through native pixel (x, y) of camera n: first hit object / material / point / face."""
    j = cam_json(n); q = Quaternion(j['rotation_quat_wxyz']); f = j['lens_mm'] / (j.get('sensor_width_mm') or 36) * j['width']
    d = q @ Vector(((x + .5 - j['width'] * (.5 - (j.get('shift_x') or 0))) / f,
                    -(y + .5 - j['height'] / 2 - j['width'] * (j.get('shift_y') or 0)) / f, -1))
    ok, p, no, idx, obj, _ = bpy.context.scene.ray_cast(dg, Vector(j['location']), d.normalized(), distance=3000)
    if not ok:
        return None
    e = obj.evaluated_get(dg).data; mat = e.materials[e.polygons[idx].material_index]
    return dict(P=[round(v, 4) for v in p], N=[round(v, 4) for v in no], object=obj.name,
                material=mat.name if mat else None, face=idx)


def cmd_rays(out_json):
    dg = bpy.context.evaluated_depsgraph_get(); F = CFG['photo_front']; out = dict(points=[], chord_row=[], slot=[])
    for x, y in F['rays']:
        out['points'].append(dict(uv=[x, y], hit=ray('photo-front', x, y, dg)))
    (a, b) = F['chord']
    for x in range(a[0] - 30, b[0] + 31):
        t = (x - a[0]) / (b[0] - a[0]); y = round(a[1] + t * (b[1] - a[1]))
        out['chord_row'].append(dict(uv=[x, y], hit=ray('photo-front', x, y, dg)))
    Path(out_json).write_text(json.dumps(out, indent=0)); print('RAYS', out_json, flush=True)


# ---------------------------------------------------------------- geometry / material gates
def mesh_sig(o):
    me = o.data
    return (arr(me, 'vertices', 'co', len(me.vertices), k=3), arr(me, 'loops', 'vertex_index', len(me.loops), np.int64),
            arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64), arr(me, 'polygons', 'normal', len(me.polygons), k=3))


def mat_sig(m):
    h = hashlib.sha256(); h.update(repr((tuple(m.diffuse_color), m.roughness, m.metallic)).encode())
    if m.node_tree:
        for n in sorted(m.node_tree.nodes, key=lambda n: n.name):
            h.update(n.name.encode() + n.bl_idname.encode())
            if getattr(n, 'image', None):
                h.update(n.image.name.encode())
            for i in n.inputs:
                if hasattr(i, 'default_value'):
                    try: h.update(repr(tuple(i.default_value)).encode())
                    except TypeError: h.update(repr(i.default_value).encode())
        for l in m.node_tree.links:
            h.update((l.from_node.name + l.from_socket.identifier + l.to_node.name + l.to_socket.identifier).encode())
    return h.hexdigest()


def img_sig(i):
    a = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(a)
    return hashlib.sha256(a.tobytes() + repr((tuple(i.size), i.colorspace_settings.name)).encode()).hexdigest()


def obj_sig(o, skip_mat=False):
    h = hashlib.sha256()
    if o.type == 'MESH':
        for a in mesh_sig(o): h.update(a.tobytes())
        if not skip_mat:
            h.update(arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64).tobytes())
            h.update(repr([s.material.name if s.material else None for s in o.material_slots]).encode())
            h.update(repr([u.name for u in o.data.uv_layers]).encode())
            for u in o.data.uv_layers:
                h.update(arr(u, 'data', 'uv', len(o.data.loops), np.float32, 2).tobytes())
    h.update(np.array(o.matrix_world).tobytes()); h.update(repr((o.hide_render, o.parent.name if o.parent else None)).encode())
    if o.type == 'CAMERA':
        h.update(repr((o.data.lens, o.data.sensor_width, o.data.shift_x, o.data.shift_y)).encode())
    return h.hexdigest()


def mutate(kind):
    o = bpy.data.objects[CFG['object']]; me = o.data
    if kind == 'remote':                                  # 0.01 mm move of a body vertex far from the recess
        P = arr(me, 'vertices', 'co', len(me.vertices), k=3); me.vertices[int(np.argmax(P[:, 0]))].co.z += 0.01
    elif kind == 'delface':                               # delete one patch face
        import bmesh
        sel = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == CFG['material']]
        mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64); k = int(np.nonzero(np.isin(mi, sel))[0][0])
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[k]], context='FACES_ONLY'); bm.to_mesh(me); bm.free()
    me.update()


def cmd_sig(out_json, kind=None):
    if kind:
        mutate(kind)
    S = bpy.context.scene; sh = S.display.shading
    objs = {o.name: o for o in bpy.data.objects}; o = objs[CFG['object']]
    co, lv, ls, nr = mesh_sig(o); mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
    names = [s.material.name if s.material else '' for s in o.material_slots]
    patch = np.zeros(len(mi), bool); patch[target_faces(o, CFG['patch'], 1, (CFG['source_material'], CFG['material']))] = True
    np.savez_compressed(str(out_json) + '.npz', co=co, lv=lv, ls=ls, nr=nr, mat=np.array(names, dtype=object)[mi].astype(str), patch=patch)
    sig = dict(objects={n: obj_sig(x) for n, x in objs.items()}, body_geom=obj_sig(o, skip_mat=True),
               materials={m.name: mat_sig(m) for m in bpy.data.materials},
               images={i.name: img_sig(i) for i in bpy.data.images if i.size[0]},
               settings=repr((S.render.engine, sh.light, sh.studio_light, sh.color_type, sh.show_specular_highlight,
                              sh.show_shadows, sh.show_cavity, S.view_settings.view_transform, S.display.render_aa,
                              [(m.frame, m.camera.name if m.camera else None) for m in S.timeline_markers])),
               uv_layers={n: [u.name for u in x.data.uv_layers] for n, x in objs.items() if x.type == 'MESH'})
    Path(out_json).write_text(json.dumps(sig, indent=0)); print('SIG', out_json, kind, flush=True)


def compare(bj, cj):
    """Rows (name, value, pass) for candidate signature cj against base bj."""
    B, C = json.loads(Path(bj).read_text()), json.loads(Path(cj).read_text())
    b, c = np.load(bj + '.npz', allow_pickle=True), np.load(cj + '.npz', allow_pickle=True); rows = []
    out = sorted(n for n in B['objects'] if n != CFG['object'])
    diff = [n for n in out if B['objects'][n] != C['objects'].get(n)]
    rows.append(('objects outside write set hash-identical (incl. cameras)', f'{len(out) - len(diff)}/{len(out)} identical, differ={diff[:4]}', not diff))
    extra = sorted(set(C['objects']) - set(B['objects'])); rows.append(('no new objects', str(extra), not extra))
    chg = sorted(n for n in B['materials'] if C['materials'].get(n) != B['materials'][n])
    rows.append(('existing materials unchanged (no shared edits)', f'changed={chg}', not chg))
    newm = sorted(set(C['materials']) - set(B['materials']))
    rows.append(('new materials only the private copy', str(newm), set(newm) <= {CFG['material']}))
    ichg = sorted(n for n in B['images'] if C['images'].get(n) != B['images'][n])
    newi = sorted(set(C['images']) - set(B['images']))
    rows.append(('existing images unchanged; new image only the field', f'changed={ichg} new={newi}', not ichg and set(newi) <= {CFG['image']}))
    rows.append(('saved look / markers unchanged', 'same' if B['settings'] == C['settings'] else 'DIFF', B['settings'] == C['settings']))
    ouv = {n: v for n, v in C['uv_layers'].items() if n != CFG['object'] and v != B['uv_layers'].get(n)}
    buv = C['uv_layers'].get(CFG['object'], []); bbuv = B['uv_layers'].get(CFG['object'], [])
    rows.append(('UV layers: only body gains `auxreturn`', f'body {bbuv}->{buv}, others changed={list(ouv)[:3]}',
                 not ouv and [u for u in buv if u not in bbuv] in ([], [CFG['uv']]) and all(u in buv for u in bbuv)))
    same_t = b['co'].shape == c['co'].shape and np.array_equal(b['lv'], c['lv']) and np.array_equal(b['ls'], c['ls'])
    rows.append(('body topology identical', f"verts {len(b['co'])} -> {len(c['co'])}, faces {len(b['ls'])} -> {len(c['ls'])}", same_t))
    if same_t:
        d = np.abs(b['co'] - c['co']).max(1); mv = int((d > 0).sum()); dm = float(d.max())
        nn = int((np.abs(b['nr'] - c['nr']).max(1) > 0).sum())
    else:
        mv, dm, nn = -1, float('nan'), -1
    rows.append(('body moved vertices / changed normals', f'{mv} (max {dm:.4g} mm) / {nn}', mv == 0 and nn == 0))
    if same_t:
        ch = b['mat'] != c['mat']; okm = (b['mat'][ch] == CFG['source_material']).all() and (c['mat'][ch] == CFG['material']).all()
        rows.append(('face material changes only Matte -> private copy', f'{int(ch.sum())} faces', bool(okm)))
        pt = b['patch']; inside = bool((ch == pt).all()) if ch.any() or not pt.any() else True
        rows.append(('changed faces = exactly the ruled +Y patch set (front-facing, centre in box)',
                     f'{int(ch.sum())} changed, {int(pt.sum())} patch, {int((ch & ~pt).sum())} outside, {int((pt & ~ch).sum())} missed', inside or not ch.any()))
    return rows


if __name__ == '__main__':
    if bpy is not None:
        import os
        want = os.environ.get('AUX_EXPECT_BLEND')
        assert not want or os.path.realpath(bpy.data.filepath) == os.path.realpath(want), (bpy.data.filepath, want)
        assert '/3d_design/' not in bpy.data.filepath + '/', 'owner checkout'
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] in ('render', 'masks'):
        cmd_render(a[1], a[2], a[3].split(',') if len(a) > 3 else VIEWS, masks_only=a[0] == 'masks',
                   sign=int(a[4]) if len(a) > 4 else 1)
    elif a[0] == 'rays':
        cmd_rays(a[1])
    elif a[0] == 'sig':
        cmd_sig(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'compare':
        rows = compare(a[1], a[2])
        for n, v, k in rows:
            print('GATE', 'PASS' if k else 'FAIL', n, '|', v)
        sys.exit(0 if all(k for *_, k in rows) else 3)
    else:
        sys.exit(__doc__)
