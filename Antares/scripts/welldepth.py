"""Wheel-well depth (R55 catalogue, P47 / C06): a darker liner inside both wheel arches.

Finish only. In the owner's side photograph the wheel-well liners behind the tyres read near black (median 12.6 L front,
15.8 L rear on the matched low-photo subset) while the model's read 47-48 L, the same tone as the tyres, so well and tyre
merge into one grey disc. `shade_liners` moves only the visible inner Graphite faces of `liner_F`, `liner_wall_F`,
`liner_R` and `liner_wall_R` (both sides; a face counts as inner when it faces at least one listed camera mirrored to its
side) to one private copy of Graphite per axle (windowdepth.py::private): colour = Graphite x factor, one calibrated metallic
per axle (sheen), because Workbench STUDIO's dielectric specular floor holds a colour-only black at ~35 L.
No vertex moves; no shared material edits; the Step 149 wheel backs, tyres, discs, arch lips and Graphite itself stay
as they are. Numbers in agents/ref/welldepth.json.

    Blender -b BASE.blend --python-exit-code 1 -P welldepth.py -- build OUT.blend [cand|identity|flatblack|tyreblack|spill|seam|glow]
    Blender -b X.blend    --python-exit-code 1 -P welldepth.py -- render OUTDIR TAG [full|quick|cov]
    Blender -b X.blend    --python-exit-code 1 -P welldepth.py -- sig OUT.json [remote|delface|spike|shared|bump]
    python3 welldepth.py compare BASE.json CAND.json       # geometry / material gates

`render` writes the saved-look renders (asserted TEXTURE / STUDIO paint.sl, specular on, shadows and cavity off,
Standard, AA16), first-hit object ID renders (`_ids.png`, object codes in `_ids.json`) and a face-class mask
(`_mask.png`: R private liner faces, G liner faces left on Graphite, B tyres, alpha car); `cov` writes only the
sub-pixel liner coverage at AA16 (`_cov.png`), the target support for the outside-mask gate.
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
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'welldepth.json').read_text())
WD = json.loads((REF / 'windowdepth.json').read_text())
AXLES = ('F', 'R')
LINERS = [n for ax in AXLES for n in CFG['objects'][ax]]

if bpy is not None:
    sys.path.insert(0, str(HERE))
    from windowdepth import private, arr, mesh_sig, topo, mat_sig, face_mats, obj_sig     # noqa: E402


def cam_json(name):
    if name in WD['extra_cameras']:
        return dict(WD['extra_cameras'][name])
    return json.loads((REF / 'cameras' / f'{name}.json').read_text())


def camera(name, scale=1):
    j = cam_json(name); S = bpy.context.scene
    cd = bpy.data.cameras.new('wl_' + name); co = bpy.data.objects.new('wl_' + name, cd); S.collection.objects.link(co)
    cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36; cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0; cd.clip_start = 10; cd.clip_end = 2000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width'] * scale; S.render.resolution_y = j['height'] * scale
    return co


# ---------------------------------------------------------------- finish
def inner_faces(o):
    """Faces whose normal faces at least one facing camera (camera mirrored to the face's side)."""
    me = o.data; n = len(me.polygons)
    nrm = arr(me, 'polygons', 'normal', n, k=3); ctr = arr(me, 'polygons', 'center', n, k=3)
    ok = np.zeros(n, bool)
    for name in CFG['facing_cameras']:
        x, y, z = cam_json(name)['location']
        L = np.c_[np.full(n, x), np.where(ctr[:, 1] < 0, -abs(y), abs(y)), np.full(n, z)]
        ok |= ((L - ctr) * nrm).sum(1) > 0
    return np.nonzero(ok)[0]


def well_material(ax, factor, metallic):
    m = private(CFG['source_material'], CFG['material'][ax], factor)
    g = bpy.data.materials[CFG['source_material']]
    m.metallic = g.metallic if metallic is None else metallic
    if m.node_tree:
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            bsdf.inputs['Base Color'].default_value = tuple(m.diffuse_color)
            bsdf.inputs['Metallic'].default_value = m.metallic
    return m


def shade_liners(variant='cand'):
    info = dict(variant=variant, axles={})
    for ax in AXLES:
        if variant in ('identity', 'flatblack'):
            f, met = CFG['controls'][variant]['factor'], CFG['controls'][variant]['metallic']
        else:
            f, met = CFG['factor'][ax], CFG['metallic'][ax]
        m = well_material(ax, f, met); info['axles'][ax] = dict(factor=f, metallic=m.metallic, faces={})
        for name in CFG['objects'][ax]:
            o = bpy.data.objects[name]; me = o.data
            assert o.matrix_world.is_identity and not o.modifiers, name
            src = face_mats(o) == CFG['source_material']
            idx = np.intersect1d(inner_faces(o), np.nonzero(src)[0])
            o.data.materials.append(m); slot = len(o.material_slots) - 1
            mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64); mi[idx] = slot
            me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
            info['axles'][ax]['faces'][name] = [int(len(idx)), len(me.polygons)]
    return info


def cmd_build(out, variant):
    info = shade_liners('cand' if variant in ('tyreblack', 'spill', 'seam', 'glow') else variant)
    if variant == 'tyreblack':
        C = CFG['controls']['tyreblack']; m = private('Rubber', 'Rubber control', C['factor']); m.metallic = C['metallic']
        for ax in AXLES:
            o = bpy.data.objects['tyre_' + ax]; me = o.data; n = len(me.polygons)
            o.data.materials.append(m); me.polygons.foreach_set('material_index', np.full(n, len(o.material_slots) - 1, np.int32)); me.update()
    elif variant == 'seam':                               # walls left on Graphite: visible lighter arcs inside the well
        for ax in AXLES:
            o = bpy.data.objects[CFG['objects'][ax][1]]; me = o.data
            slot = [s.material.name if s.material else '' for s in o.material_slots].index(CFG['source_material'])
            me.polygons.foreach_set('material_index', np.full(len(me.polygons), slot, np.int32)); me.update()
    elif variant == 'glow':                               # light private liner: AA ring brighter than base
        for ax in AXLES:
            m = bpy.data.materials[CFG['material'][ax]]; m.diffuse_color = (0.6, 0.6, 0.6, 1.0); m.metallic = 0.0
    elif variant == 'spill':
        g = bpy.data.materials[CFG['source_material']]
        g.diffuse_color = tuple(c * CFG['controls']['spill']['factor'] for c in g.diffuse_color[:3]) + (1.0,)
    print('INFO welldepth', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, flush=True)


# ---------------------------------------------------------------- renders
VIEWS = ('photo-side', 'photo-front', 'photo-rear-left', 'photo-rear-right', 'silver-front-left', 'green-side', 'wing_FL', 'quarter_L')


def linear(v):
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4


def cmd_render(outdir, tag, mode='full'):
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, shadows=sh.show_shadows, cavity=sh.show_cavity, view=S.view_settings.view_transform)
    print('LOOK saved', json.dumps(look), flush=True)
    assert look == dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
                        shadows=False, cavity=False, view='Standard'), look
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False; S.render.dither_intensity = 0
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    views = ('photo-side',) if mode == 'quick' else VIEWS
    if mode == 'cov':
        return cmd_coverage(outdir, tag, views)
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
    # first-hit object IDs (cat57 ids3.py code scheme, every mesh object), same AA so mixed edge pixels decode to -1
    meshes = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render)
    sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_specular_highlight = False; sh.background_type = 'VIEWPORT'
    sh.background_color = (0, 0, 0)
    for i, n in enumerate(meshes):
        bpy.data.objects[n].color = tuple(linear(v / 255) for v in [4 * (i % 60 + 1), 40 + 40 * (i // 60), 80]) + (1,)
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_ids.png'; bpy.ops.render.render(write_still=True)
    Path(f'{outdir}/{tag}_ids.json').write_text(json.dumps(meshes))
    # face classes: R private well faces, G liner faces still Graphite, B tyres, alpha car
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    def mk(nm, c):
        m = bpy.data.materials.new(nm); m.diffuse_color = c; return m
    mr, mg, mb, mk0 = mk('mask R', (1, 0, 0, 1)), mk('mask G', (0, 1, 0, 1)), mk('mask B', (0, 0, 1, 1)), mk('mask K', (0, 0, 0, 1))
    priv = set(CFG['material'].values())
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data; n = len(me.polygons)
        if o.name in LINERS:
            fm = face_mats(o); cls = np.where(np.isin(fm, list(priv)), 0, 1)
            base = len(o.material_slots); o.data.materials.append(mr); o.data.materials.append(mg)
            me.polygons.foreach_set('material_index', (base + cls).astype(np.int32))
        else:
            o.data.materials.append(mb if o.name.startswith('tyre_') else mk0)
            me.polygons.foreach_set('material_index', np.full(n, len(o.material_slots) - 1, np.int32))
        me.update()
    sh.color_type = 'MATERIAL'; S.display.render_aa = 'OFF'; S.render.film_transparent = True
    S.render.image_settings.color_mode = 'RGBA'
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_mask.png'; bpy.ops.render.render(write_still=True)
    print('RENDERED', tag, views, flush=True)


def cmd_coverage(outdir, tag, views):
    """Sub-pixel liner coverage at the saved AA16: liners white, everything else black (flat). A pixel with any liner
    sample reads > 0, so liner slivers the single-sample mask misses are still counted as target support."""
    S = bpy.context.scene; sh = S.display.shading
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False
    sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0)
    w, k = bpy.data.materials.new('cov W'), bpy.data.materials.new('cov K'); w.diffuse_color = (1, 1, 1, 1); k.diffuse_color = (0, 0, 0, 1)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.data.materials.append(w if o.name in LINERS else k)
            o.data.polygons.foreach_set('material_index', np.full(len(o.data.polygons), len(o.material_slots) - 1, np.int32)); o.data.update()
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_cov.png'; bpy.ops.render.render(write_still=True)
    print('COVERAGE', tag, views, flush=True)


# ---------------------------------------------------------------- geometry / material signature
def mutate(kind):
    o = bpy.data.objects['liner_F']; me = o.data
    if kind == 'remote':                                  # 0.01 mm move of a vertex far from the wells
        b = bpy.data.objects['body'].data; P = arr(b, 'vertices', 'co', len(b.vertices), k=3)
        b.vertices[int(np.argmax(P[:, 2]))].co.z += 0.01; b.update()
    elif kind == 'delface':
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[int(inner_faces(o)[0])]], context='FACES_ONLY'); bm.to_mesh(me); bm.free()
    elif kind == 'spike':                                 # 2 mm outboard spike of a liner vertex through the arch
        P = arr(me, 'vertices', 'co', len(me.vertices), k=3); k = int(np.argmin(P[:, 1])); me.vertices[k].co.y -= 2.0
    elif kind == 'shared':                                # shared paint edit: Graphite itself
        m = bpy.data.materials[CFG['source_material']]; m.diffuse_color = tuple(c * 0.3 for c in m.diffuse_color[:3]) + (1.0,)
    elif kind == 'bump':                                  # 0.50 mm off-target outline bump on the front arch lip crest
        a = bpy.data.objects['arch_lip_F'].data; P = arr(a, 'vertices', 'co', len(a.vertices), k=3)
        a.vertices[int(np.argmax(P[:, 2]))].co.z += 0.5; a.update()
    me.update()


def cmd_sig(out_json, kind=None):
    if kind:
        mutate(kind)
    objs = {o.name: o for o in bpy.data.objects}
    xs = [(o.matrix_world @ Vector(c)).x for o in objs.values() if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    ys = [(o.matrix_world @ Vector(c)).y for o in objs.values() if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    arrays = {}
    for n in LINERS:
        co, lv, ls = mesh_sig(objs[n])
        arrays.update({f'co_{n}': co, f'lv_{n}': lv, f'ls_{n}': ls, f'mat_{n}': face_mats(objs[n]).astype(str)})
    np.savez_compressed(str(out_json) + '.npz', **arrays)
    sig = dict(objects={n: obj_sig(x) for n, x in objs.items()}, materials={m.name: mat_sig(m) for m in bpy.data.materials},
               images=sorted(i.name for i in bpy.data.images), length=max(xs) - min(xs), width=max(ys) - min(ys),
               topo={n: topo(objs[n]) for n in LINERS})
    Path(out_json).write_text(json.dumps(sig, indent=0)); print('SIG', out_json, kind, flush=True)


def compare(bj, cj):
    """Rows (name, value, pass) for candidate signature cj against base bj."""
    B, C = json.loads(Path(bj).read_text()), json.loads(Path(cj).read_text())
    b, c = np.load(bj + '.npz'), np.load(cj + '.npz'); rows = []
    out = sorted(n for n in B['objects'] if n not in LINERS)
    diff = [n for n in out if B['objects'][n] != C['objects'].get(n)]
    rows.append(('objects outside write set hash-identical', f'{len(out) - len(diff)}/{len(out)} identical, differ={diff[:4]}', not diff))
    extra = sorted(set(C['objects']) - set(B['objects'])); rows.append(('no new objects', str(extra), not extra))
    chg = sorted(n for n in B['materials'] if C['materials'].get(n) != B['materials'][n])
    rows.append(('existing materials unchanged (no shared edits)', f'changed={chg}', not chg))
    newm = sorted(set(C['materials']) - set(B['materials']))
    rows.append(('new materials only the private well copies', str(newm), set(newm) <= set(CFG['material'].values())))
    priv = {n: CFG['material'][ax] for ax in AXLES for n in CFG['objects'][ax]}
    for n in LINERS:
        same_t = b[f'co_{n}'].shape == c[f'co_{n}'].shape and np.array_equal(b[f'lv_{n}'], c[f'lv_{n}']) and \
            np.array_equal(b[f'ls_{n}'], c[f'ls_{n}'])
        rows.append((f'{n} topology identical', f"verts {len(b[f'co_{n}'])} -> {len(c[f'co_{n}'])}, faces "
                     f"{len(b[f'ls_{n}'])} -> {len(c[f'ls_{n}'])}", same_t))
        if b[f'co_{n}'].shape == c[f'co_{n}'].shape:
            d = np.abs(b[f'co_{n}'] - c[f'co_{n}']).max(1); mv = int((d > 0).sum()); dm = float(d.max())
        else:
            mv, dm = -1, float('nan')
        rows.append((f'{n} moved vertices', f'{mv} (max {dm:.4g} mm)', mv == 0))
        rows.append((f'{n} open/nonmanifold edges', f"{B['topo'][n]} -> {C['topo'][n]}", B['topo'][n] == C['topo'][n]))
        if len(b[f'mat_{n}']) == len(c[f'mat_{n}']):
            fb, fc = b[f'mat_{n}'], c[f'mat_{n}']; ch = fb != fc
            ok = bool(((fb[ch] == CFG['source_material']) & (fc[ch] == priv[n])).all())
            rows.append((f'{n} only Graphite -> {priv[n]}', f'{int(ch.sum())}/{len(fb)} faces moved, all Graphite->private: {ok}', ok))
        else:
            rows.append((f'{n} only Graphite -> {priv[n]}', 'face count changed', False))
    rows.append(('car length / width mm', f"{B['length']:.4f}/{B['width']:.4f} -> {C['length']:.4f}/{C['width']:.4f}",
                 abs(B['length'] - C['length']) < 1e-9 and abs(B['width'] - C['width']) < 1e-9))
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
        sys.exit('usage: build OUT.blend [variant] | render OUTDIR TAG [full|quick] | sig OUT.json [remote|delface|spike|shared|bump] '
                 '| compare BASE.json CAND.json (plain python)')
