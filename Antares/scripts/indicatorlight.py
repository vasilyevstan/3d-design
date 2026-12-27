"""Brighter clear field for the corner indicators, four ribs kept (Catalogue 60, P67 / C12, RULING6_P67).

Finish only, `indicator` only. The exposed outer `Crystal` faces (optics.py::outer on the face centre) and every
`Optic band` face of the Step 119 bands move one-to-one to private copies of their own material
(`Crystal indicatorlight`, `Optic band indicatorlight`) whose viewport colour and Principled base colour are the
original times a common linear gain (Crystal gc, band gb, each channel capped at .97, so no hue change below the
cap). Roughness, metallic, alpha, nodes, UVs, normals and geometry are unchanged; the shared `Crystal` and the
original `Optic band` are retained untouched; `optics.build_bands` is not rerun. Gains: indicatorlight.json.

    Blender -b BASE.blend --python-exit-code 1 -P indicatorlight.py -- build OUT.blend [cand|fallback|<control>]
    Blender -b X.blend    --python-exit-code 1 -P indicatorlight.py -- render OUTDIR TAG [view,view,...]
    Blender -b X.blend    --python-exit-code 1 -P indicatorlight.py -- cov OUTDIR TAG [view,view,...]
    Blender -b X.blend    --python-exit-code 1 -P indicatorlight.py -- predict OUTDIR gc:gb[,gc:gb...] [variant]
    Blender -b X.blend    --python-exit-code 1 -P indicatorlight.py -- probe OUT.json
    Blender -b X.blend    --python-exit-code 1 -P indicatorlight.py -- sig OUT.json [mutation]
    python3 indicatorlight.py measure_field PHOTODIR RENDERDIR TAG COVDIR OUT.json   # boxes, ownership, masks
    python3 indicatorlight.py check_ribs RENDERDIR TAG COVDIR [OUT.json]               # four-rib contrasts
    python3 indicatorlight.py compare BASE.json CAND.json [gc gb]                     # data / isolation gates
    (set IL_EXPECT_BLEND to the absolute blend path; it is checked against bpy.data.filepath)

Controls (must fail): `bandonly` (band faces only, +25 display L), `swap` (classes exchanged), `white` (opaque
white ribless lens, also the must-lose), `flat` (both classes the trial clear colour: flattened row profile),
`spill` (gain written into the shared Crystal), `p54` (indicator rear edge moved, the failed P54 lengthening),
`wing` (wing paint next to the lens moved .01 mm); signature mutations `remote`, `mattespill`, `uvswap`,
`offmask`, `delface`, `flip`.
"""
import hashlib, json, math, sys, warnings
from pathlib import Path
import numpy as np
warnings.filterwarnings('ignore', message='.*encountered in matmul')
try:
    import bpy
    from mathutils import Vector
except ImportError:                     # measurement / compare run in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'indicatorlight.json').read_text())
LUMA = np.array([.2126, .7152, .0722])
CLASSES = 9                              # codes bottom -> top: clear0, band1, clear1, ..., band4, clear4


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


# ---------------------------------------------------------------- face classes (frozen rule)
def classes(o, names_c=None, names_b=None):
    """Per-face arrays: crystal-outer mask, band mask, code 0..8 (2j clear interval j, 2k-1 band k) or -1."""
    me = o.data; n = len(me.polygons)
    ctr = arr(me, 'polygons', 'center', n, k=3); nr = arr(me, 'polygons', 'normal', n, k=3)
    mi = arr(me, 'polygons', 'material_index', n, np.int64)
    names = np.array([s.material.name if s.material else '' for s in o.material_slots] + [''])
    nm = names[np.minimum(mi, len(names) - 1)]
    nc = names_c or (CFG['crystal'], CFG['private']['Crystal'])
    nb = names_b or (CFG['band'], CFG['private']['Optic band'])
    s = np.where(ctr[:, 1] >= 0, 1.0, -1.0)
    R = CFG['outer_rule']
    outer = ((-nr[:, 0] + s * nr[:, 1]) > R['dot']) & (np.abs(nr[:, 2]) < R['nz'])
    cs = np.isin(nm, nc) & outer
    bs = np.isin(nm, nb)
    zc = np.array(CFG['bands']['centres_mm'])
    code = np.full(n, -1)
    j = (ctr[:, 2][:, None] > zc[None, :]).sum(1)
    code[cs] = 2 * j[cs]
    k = np.abs(ctr[:, 2][:, None] - zc[None, :]).argmin(1)
    code[bs] = 2 * k[bs] + 1
    return cs, bs, code, ctr, mi, nm


def band_report(o):
    """z extent of each band (vertex z of its faces) per side: Step 119 centres / width / pitch preserved."""
    me = o.data; cs, bs, code, ctr, mi, nm = classes(o)
    co = arr(me, 'vertices', 'co', len(me.vertices), k=3)
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
    ls = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64); lt = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
    rep = {}
    for side, sm in (('-y', ctr[:, 1] < 0), ('+y', ctr[:, 1] >= 0)):
        for k in range(4):
            f = np.nonzero(bs & sm & (code == 2 * k + 1))[0]
            vs = np.unique(np.concatenate([lv[ls[i]:ls[i] + lt[i]] for i in f])) if len(f) else np.array([], int)
            z = co[vs, 2] if len(vs) else np.array([np.nan])
            rep[f'{side} band{k + 1}'] = dict(faces=int(len(f)), zmin=round(float(z.min()), 4), zmax=round(float(z.max()), 4),
                                             centre=round(float((z.min() + z.max()) / 2), 4), width=round(float(z.max() - z.min()), 4))
    return rep


# ---------------------------------------------------------------- the finish
def colour(m):
    bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None
    return bsdf


def gained(m, g, cap):
    """(diffuse, Base Color) of material m, each its own original linear RGB x g, per-channel cap."""
    b = colour(m)
    d = [min(c * g, cap) for c in m.diffuse_color[:3]]
    return d, ([min(c * g, cap) for c in b.inputs['Base Color'].default_value[:3]] if b is not None else None)


def set_colour(m, col):
    """col = (diffuse RGB, Base Color RGB or None); a single RGB sets both (control paint only)."""
    d, bcol = col if isinstance(col, tuple) else (col, col)
    m.diffuse_color = (*d, m.diffuse_color[3])
    b = colour(m)
    if b is not None:
        assert not b.inputs['Base Color'].links, m.name + ' base colour is linked'
        bc = b.inputs['Base Color'].default_value
        b.inputs['Base Color'].default_value = (*(bcol if bcol is not None else d), bc[3])


def private_finish(variant='cand', gc=None, gb=None):
    """Copy both materials privately and redirect exactly the frozen faces; variant controls are documented above."""
    o = bpy.data.objects[CFG['object']]; me = o.data
    assert o.matrix_world.is_identity and not o.modifiers, o.name
    assert bpy.data.materials.get(CFG['private']['Crystal']) is None, 'already finished'
    G = CFG['gains']; cap = G['cap']
    if gc is None:
        gc, gb = G['chosen'] if variant != 'fallback' else G['fallback']
    cs, bs, code, ctr, mi, nm = classes(o)
    srcC, srcB = bpy.data.materials[CFG['crystal']], bpy.data.materials[CFG['band']]
    info = dict(variant=variant, gc=gc, gb=gb, crystal_faces=int(cs.sum()), band_faces=int(bs.sum()))
    if variant == 'spill':                       # challenge: the gain written into the shared Crystal itself
        set_colour(srcC, gained(srcC, gc, cap)); me.update(); return info
    mC, mB = srcC.copy(), srcB.copy()
    mC.name, mB.name = CFG['private']['Crystal'], CFG['private']['Optic band']
    colC, colB = gained(srcC, gc, cap), gained(srcB, gb, cap)
    if variant == 'bandonly':                    # band faces only, gain chosen for +25 display L
        colC = (list(srcC.diffuse_color[:3]), list(colour(srcC).inputs['Base Color'].default_value[:3]) if colour(srcC) else None)
    elif variant == 'white':                     # opaque white ribless lens (must-lose)
        colC = colB = list(CFG['controls']['white'])
    elif variant == 'flat':                      # both classes the trial clear colour: flat row profile
        colB = colC
    set_colour(mC, colC); set_colour(mB, colB)
    for m in (mC, mB):
        me.materials.append(m)
    kC, kB = len(o.material_slots) - 2, len(o.material_slots) - 1
    mi2 = mi.copy()
    if variant == 'swap':                        # classes exchanged
        mi2[cs], mi2[bs] = kB, kC
    else:
        mi2[cs], mi2[bs] = kC, kB
    me.polygons.foreach_set('material_index', mi2.astype(np.int32))
    if variant in ('p54', 'wing'):
        if variant == 'p54':                     # rear edge of both lenses moved rearward (P54 lengthening)
            ob = o; P = arr(ob.data, 'vertices', 'co', len(ob.data.vertices), k=3)
            vs = P[:, 0] > P[:, 0].max() - CFG['controls']['p54_rear_edge_mm']
            P[vs, 0] += CFG['controls']['p54_rear_edge_mm']
        else:                                    # body (wing) paint within 1.5 mm of the lens, .01 mm outward in |y|
            ob = bpy.data.objects['body']; P = arr(ob.data, 'vertices', 'co', len(ob.data.vertices), k=3)
            I = arr(me, 'vertices', 'co', len(me.vertices), k=3)
            lo, hi = I.min(0) - 1.5, I.max(0) + 1.5
            vs = np.all((P >= lo) & (P <= hi), axis=1) & (np.abs(P[:, 1]) > 20)
            P[vs, 1] += np.sign(P[vs, 1]) * CFG['controls']['wing_mm']
        ob.data.vertices.foreach_set('co', P.ravel()); ob.data.update(); info['moved_vertices'] = int(vs.sum())
    me.update()
    info.update(colour_crystal=[round(c, 6) for c in mC.diffuse_color], colour_band=[round(c, 6) for c in mB.diffuse_color],
                roughness=(mC.roughness, mB.roughness), metallic=(mC.metallic, mB.metallic))
    return info


def cmd_build(out, variant):
    a = sys.argv[sys.argv.index('--') + 1:]
    g = [float(x) for x in a[3].split(':')] if len(a) > 3 else (None, None)
    info = private_finish(variant, *g)
    print('INFO indicatorlight', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, flush=True)


# ---------------------------------------------------------------- renders (saved look) and coverage
VIEWS = ('photo-front', 'photo-side', 'photo-rear-left', 'photo-rear-right', 'silver-front-left', 'green-side',
         'owner-high-front', 'owner-front34-high', 'owner-corner', 'm2', 'm10', 'm11', 'graze-side', 'graze-front')
LOOK = dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
            shadows=False, cavity=False, view='Standard')


MARKERS = {}


def strip_markers():
    """Bound timeline markers override scene.camera at render time: remember them, then remove (in memory only)."""
    S = bpy.context.scene
    for m in list(S.timeline_markers):
        MARKERS[str(m.frame)] = m.camera; S.timeline_markers.remove(m)


def camera(name):
    S = bpy.context.scene
    if name.startswith('m'):                     # saved timeline-marker camera, 1440 px wide like optics.py
        co = MARKERS[name[1:]]; assert co.name == CFG['markers'][name[1:]], co.name; S.camera = co
        S.render.resolution_x = 1440; S.render.resolution_y = 960
        return
    cd = bpy.data.cameras.new('il_' + name); co = bpy.data.objects.new('il_' + name, cd); S.collection.objects.link(co)
    cd.clip_start = 10; cd.clip_end = 3000
    if name in CFG['grazing']:
        g = CFG['grazing'][name]; t = Vector(g['target']); d = Vector(g['dir']).normalized()
        co.location = t + d * g['dist']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
        cd.lens = g['lens_mm']; cd.sensor_width = 36; S.camera = co
        S.render.resolution_x = g['width']; S.render.resolution_y = g['height']
        return
    j = json.loads((REF / 'cameras' / f'{name}.json').read_text())
    cd.type = j.get('type') or 'PERSP'; cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36
    cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']


def prep(depth='8'):
    S = bpy.context.scene
    if len(S.timeline_markers):
        strip_markers()
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    S.render.image_settings.color_depth = depth


def check_look():
    S = bpy.context.scene; sh = S.display.shading
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, shadows=sh.show_shadows, cavity=sh.show_cavity, view=S.view_settings.view_transform)
    assert look == LOOK, look


def cmd_render(outdir, tag, views=VIEWS, border=None):
    S = bpy.context.scene; Path(outdir).mkdir(parents=True, exist_ok=True); check_look(); prep()
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, v, flush=True)


def cmd_cov(outdir, tag, views=VIEWS):
    """Flat AA16 coverage renders. `I`: every indicator face white. `A`/`B`: owned classes as RGB-cube vertices
    (A: bands 1-4 distinct, clear white; B: clear 0-4 distinct, bands white); every other surface black. A pixel is a
    pure class pixel only when both renders give exact cube vertices (mixtures of distinct vertices never do)."""
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    o = bpy.data.objects[CFG['object']]; me = o.data
    cs, bs, code, ctr, mi, nm = classes(o)
    blk = bpy.data.materials.new('il cov black'); blk.diffuse_color = (0, 0, 0, 1)
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and ob is not o and len(ob.material_slots) == 0:
            ob.data.materials.append(blk)
    V = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (0, 1, 1)]
    pal = {'I': {c: (1, 1, 1) for c in range(-1, CLASSES)},
           'A': {**{2 * j: (1, 1, 1) for j in range(5)}, **{2 * k + 1: V[k] for k in range(4)}, -1: (0, 0, 0)},
           'B': {**{2 * j: V[j] for j in range(5)}, **{2 * k + 1: (1, 1, 1) for k in range(4)}, -1: (0, 0, 0)}}
    mats = {}
    for key, p in pal.items():
        for c, col in p.items():
            m = bpy.data.materials.new(f'il cov {key}{c}'); m.diffuse_color = (*col, 1); mats[key, c] = m
            me.materials.append(m)
    base = len(o.material_slots) - len(mats)
    slot = {kc: base + i for i, kc in enumerate(mats)}
    sh.color_type = 'MATERIAL'; sh.light = 'FLAT'; sh.show_specular_highlight = False
    sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0); sh.show_object_outline = False
    S.render.film_transparent = False; S.view_settings.view_transform = 'Standard'; S.render.dither_intensity = 0
    S.view_settings.exposure = 0; S.view_settings.gamma = 1; S.view_settings.look = 'None'; S.view_settings.use_curve_mapping = False
    for key in ('I', 'A', 'B'):
        mi2 = np.array([slot[key, int(c)] for c in code], np.int32)
        me.polygons.foreach_set('material_index', mi2); me.update()
        for v in views:
            if key != 'I' and v not in ('photo-side', 'photo-front'):
                continue
            prep('16'); camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_cov{key}.png'; bpy.ops.render.render(write_still=True)
            print('COV', tag, key, v, flush=True)


def cmd_predict(outdir, pairs, variant='cand'):
    """Prediction renders of the S and F lens regions (border, same pixels as a full render) for gain pairs,
    in the saved Workbench look, without saving any blend."""
    S = bpy.context.scene; Path(outdir).mkdir(parents=True, exist_ok=True); check_look()
    first = True
    for p in pairs.split(','):
        gc, gb = (float(x) for x in p.split(':'))
        if first:
            info = private_finish(variant, gc, gb); first = False
        mC, mB = bpy.data.materials[CFG['private']['Crystal']], bpy.data.materials[CFG['private']['Optic band']]
        srcC, srcB = bpy.data.materials[CFG['crystal']], bpy.data.materials[CFG['band']]
        cC = list(srcC.diffuse_color[:3]) if variant == 'bandonly' else gained(srcC, gc, CFG['gains']['cap'])
        set_colour(mC, cC); set_colour(mB, gained(srcB, gb, CFG['gains']['cap']))
        for v, bx in (('photo-side', (300, 1020, 560, 1240)), ('photo-front', (1450, 1120, 3300, 1550))):
            prep(); camera(v); W, H = S.render.resolution_x, S.render.resolution_y
            S.render.use_border = True; S.render.use_crop_to_border = False
            S.render.border_min_x, S.render.border_max_x = bx[0] / W, bx[2] / W
            S.render.border_min_y, S.render.border_max_y = 1 - bx[3] / H, 1 - bx[1] / H
            S.render.filepath = f'{outdir}/pred_{variant}_{gc:.3f}_{gb:.3f}_{v}.png'; bpy.ops.render.render(write_still=True)
            S.render.use_border = False
            print('PRED', variant, gc, gb, v, flush=True)


def cmd_probe(out_json):
    """First hit at the centre of the cross-check pixels (scene ray cast from the registered camera)."""
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); res = []
    for c in CFG['cross_checks']:
        camera(c['view']); co = S.camera; dg.update(); W, H = S.render.resolution_x, S.render.resolution_y
        fr = co.data.view_frame(scene=S)                     # tr, br, bl, tl in camera space
        u, v = (c['px'][0] + .5) / W, (c['px'][1] + .5) / H
        top = fr[3].lerp(fr[0], u); bot = fr[2].lerp(fr[1], u); p = top.lerp(bot, v)
        org = co.matrix_world.translation; d = (co.matrix_world @ p - org).normalized()
        hit, loc, nrm, fi, ob, mw = S.ray_cast(dg, org, d)
        mat = ob.material_slots[ob.data.polygons[fi].material_index].material.name if hit and ob.type == 'MESH' else None
        r = dict(c, hit_object=ob.name if hit else None, hit_face=fi, hit_material=mat, hit_point=[round(x, 4) for x in loc])
        r['pass'] = r['hit_object'] == c['object'] and mat == c['material'] and fi == c['face']
        res.append(r); print('PROBE', json.dumps(r), flush=True)
    Path(out_json).write_text(json.dumps(res, indent=1))


# ---------------------------------------------------------------- data / isolation signatures
def mesh_sig(o):
    me = o.data
    return (arr(me, 'vertices', 'co', len(me.vertices), k=3), arr(me, 'loops', 'vertex_index', len(me.loops), np.int64),
            arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64), arr(me, 'polygons', 'normal', len(me.polygons), k=3))


def mat_sig(m, skip_colour=False):
    h = hashlib.sha256()
    h.update(repr(((None if skip_colour else tuple(m.diffuse_color)), m.diffuse_color[3], m.roughness, m.metallic,
                   m.blend_method if hasattr(m, 'blend_method') else None)).encode())
    if m.node_tree:
        for n in sorted(m.node_tree.nodes, key=lambda n: n.name):
            h.update(n.name.encode() + n.bl_idname.encode())
            if getattr(n, 'image', None):
                h.update(n.image.name.encode())
            for i in n.inputs:
                if skip_colour and i.name == 'Base Color':
                    h.update(repr(i.default_value[3]).encode()); continue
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
        h.update(repr([(u.name, u.active, u.active_render) for u in o.data.uv_layers]).encode())
        for u in o.data.uv_layers:
            h.update(arr(u, 'data', 'uv', len(o.data.loops), np.float32, 2).tobytes())
    h.update(np.array(o.matrix_world).tobytes()); h.update(repr((o.hide_render, o.parent.name if o.parent else None)).encode())
    if o.type == 'CAMERA':
        h.update(repr((o.data.lens, o.data.sensor_width, o.data.shift_x, o.data.shift_y)).encode())
    return h.hexdigest()


def mutate(kind):
    o = bpy.data.objects[CFG['object']]; me = o.data
    if kind in ('swap', 'spill'):                         # finish controls applied before signing (base blend)
        private_finish(kind); return
    if kind == 'remote':                                  # .01 mm move of one rear tyre vertex, far from the lens
        t = bpy.data.objects['tyre_R'].data; t.vertices[0].co.z += 0.01; t.update()
    elif kind == 'mattespill':                            # shared Matte (wing paint) colour nudged
        m = bpy.data.materials['Matte']; m.diffuse_color = (*[min(c * 1.02, 1) for c in m.diffuse_color[:3]], 1)
    elif kind == 'uvswap':                                # active UV of the body swapped to a new map
        b = bpy.data.objects['body'].data; u = b.uv_layers.new(name='il_swap'); b.uv_layers.active = u
    elif kind == 'offmask':                               # one inner (non-outer) Crystal face sent to the private copy
        cs, bs, code, ctr, mi, nm = classes(o)
        k = int(np.nonzero((nm == CFG['crystal']) & ~cs)[0][0])
        me.polygons[k].material_index = [s.material.name if s.material else '' for s in o.material_slots].index(CFG['private']['Crystal'])
    elif kind in ('delface', 'flip'):                     # delete / flip one owned face
        import bmesh
        cs, bs, code, ctr, mi, nm = classes(o); k = int(np.nonzero(bs)[0][0])
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        if kind == 'delface':
            bmesh.ops.delete(bm, geom=[bm.faces[k]], context='FACES_ONLY')
        else:
            bmesh.ops.reverse_faces(bm, faces=[bm.faces[k]])
        bm.to_mesh(me); bm.free()
    me.update()


def cmd_sig(out_json, kind=None):
    if kind:
        mutate(kind)
    S = bpy.context.scene; sh = S.display.shading
    objs = {o.name: o for o in bpy.data.objects}; o = objs[CFG['object']]; me = o.data
    co, lv, ls, nr = mesh_sig(o)
    cs, bs, code, ctr, mi, nm = classes(o, (CFG['crystal'],), (CFG['band'],))
    np.savez_compressed(str(out_json) + '.npz', co=co, lv=lv, ls=ls, nr=nr, mat=nm.astype(str), cs=cs, bs=bs, code=code)
    sig = dict(objects={n: obj_sig(x) for n, x in objs.items()}, ind_geom=obj_sig(o, skip_mat=True),
               materials={m.name: mat_sig(m) for m in bpy.data.materials},
               materials_nocolour={m.name: mat_sig(m, True) for m in bpy.data.materials},
               colours={m.name: [list(m.diffuse_color)] + ([list(colour(m).inputs['Base Color'].default_value)] if colour(m) else [])
                        for m in bpy.data.materials},
               images={i.name: img_sig(i) for i in bpy.data.images if i.size[0]},
               settings=repr((S.render.engine, sh.light, sh.studio_light, sh.color_type, sh.show_specular_highlight,
                              sh.show_shadows, sh.show_cavity, S.view_settings.view_transform, S.display.render_aa,
                              [(m.frame, m.camera.name if m.camera else None) for m in S.timeline_markers])),
               uv_layers={n: [(u.name, u.active, u.active_render) for u in x.data.uv_layers] for n, x in objs.items() if x.type == 'MESH'},
               bands=band_report(o) if kind != 'delface' else None)
    Path(out_json).write_text(json.dumps(sig, indent=0)); print('SIG', out_json, kind, flush=True)


def compare(bj, cj, gc=None, gb=None):
    """Rows (name, value, pass) for candidate signature cj against base bj."""
    B, C = json.loads(Path(bj).read_text()), json.loads(Path(cj).read_text())
    b, c = np.load(bj + '.npz', allow_pickle=True), np.load(cj + '.npz', allow_pickle=True); rows = []
    PC, PB = CFG['private']['Crystal'], CFG['private']['Optic band']
    out = sorted(n for n in B['objects'] if n != CFG['object'])
    diff = [n for n in out if B['objects'][n] != C['objects'].get(n)]
    rows.append(('objects outside indicator hash-identical (incl. body/wing, cameras)', f'{len(out) - len(diff)}/{len(out)}, differ={diff[:4]}', not diff))
    extra = sorted(set(C['objects']) - set(B['objects'])); rows.append(('no new objects', str(extra), not extra))
    chg = sorted(n for n in B['materials'] if C['materials'].get(n) != B['materials'][n])
    rows.append(('existing materials unchanged (shared Crystal, original Optic band, Matte)', f'changed={chg}', not chg))
    newm = sorted(set(C['materials']) - set(B['materials']))
    rows.append(('new materials exactly the two private copies', str(newm), set(newm) == {PC, PB}))
    if set(newm) == {PC, PB}:
        same = all(C['materials_nocolour'][p] == B['materials_nocolour'][s] for p, s in ((PC, CFG['crystal']), (PB, CFG['band'])))
        rows.append(('private copies = originals except Base Color (roughness, metallic, alpha, nodes)', str(same), same))
        if gc is not None:
            cap = CFG['gains']['cap']; ok = True; v = []
            for p, s, g in ((PC, CFG['crystal'], gc), (PB, CFG['band'], gb)):
                for cb, cc in zip(B['colours'][s], C['colours'][p]):
                    want = [min(x * g, cap) for x in cb[:3]]
                    ok &= bool(np.allclose(want, cc[:3], atol=1e-6)); v.append([round(x, 4) for x in cc[:3]])
            rows.append((f'private colours = original x gain ({gc}, {gb}), cap {cap}', str(v), ok))
    ichg = sorted(n for n in B['images'] if C['images'].get(n) != B['images'][n]); newi = sorted(set(C['images']) - set(B['images']))
    rows.append(('images unchanged; no new image', f'changed={ichg} new={newi}', not ichg and not newi))
    rows.append(('saved look / markers unchanged', 'same' if B['settings'] == C['settings'] else 'DIFF', B['settings'] == C['settings']))
    ouv = sorted(n for n, v in C['uv_layers'].items() if v != B['uv_layers'].get(n))
    rows.append(('UV layers of every mesh unchanged', f'changed={ouv[:3]}', not ouv))
    same_t = b['co'].shape == c['co'].shape and np.array_equal(b['lv'], c['lv']) and np.array_equal(b['ls'], c['ls'])
    rows.append(('indicator topology identical', f"verts {len(b['co'])} -> {len(c['co'])}, faces {len(b['ls'])} -> {len(c['ls'])}", same_t))
    if same_t:
        d = np.abs(b['co'] - c['co']).max(1); mv = int((d > 0).sum()); dm = float(d.max())
        nn = int((np.abs(b['nr'] - c['nr']).max(1) > 0).sum())
    else:
        mv, dm, nn = -1, float('nan'), -1
    rows.append(('indicator moved vertices / changed normals', f'{mv} (max {dm:.4g} mm) / {nn}', mv == 0 and nn == 0))
    if same_t:
        ch = b['mat'] != c['mat']
        okc = bool((c['mat'][b['cs']] == PC).all()); okb = bool((c['mat'][b['bs']] == PB).all())
        other = ch & ~b['cs'] & ~b['bs']
        rows.append(('assignment one-to-one: outer Crystal -> Crystal indicatorlight, Optic band -> Optic band indicatorlight',
                     f"{int(ch.sum())} changed ({int(b['cs'].sum())} outer Crystal, {int(b['bs'].sum())} band), {int(other.sum())} other",
                     okc and okb and not other.any()))
    if B.get('bands') and C.get('bands'):
        bd = max(abs(B['bands'][k][f] - C['bands'][k][f]) for k in B['bands'] for f in ('zmin', 'zmax'))
        cen = [B['bands'][k]['centre'] for k in sorted(B['bands'])]
        rows.append(('Step 119 bands identical both sides (centres 18.45/19.35/20.25/21.15, w .50)',
                     f'max delta {bd:.2g} mm; base centres {cen}', bd == 0))
    return rows


# ---------------------------------------------------------------- plain-python measurement
def L(path):
    from PIL import Image, ImageOps
    im = Image.open(path); im = ImageOps.exif_transpose(im) if str(path).lower().endswith(('.jpg', '.jpeg')) else im
    return np.asarray(im.convert('RGB'), np.float64) @ LUMA


def whole(path, s):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
    im = im.resize((round(im.width * s), round(im.height * s)), Image.Resampling.LANCZOS)
    return np.asarray(im, np.float64) @ LUMA


def box_metrics(l, b):
    from scipy.ndimage import gaussian_filter1d
    x0, y0, x1, y1 = b; p = l[y0:y1, x0:x1].mean(1)
    return dict(mean=float(p.mean()), range=float(p.max() - p.min()), H=float(np.std(p - gaussian_filter1d(p, 5, mode='reflect'))))


def scaled(b, s):
    return [int(round(v * s)) for v in b]


def srgb_inv(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def cov_codes(covdir, tag, view):
    """Per pixel: pure class code 0..8 (both cube-vertex renders exact) or -1; any-indicator coverage in [0,1]."""
    import png                                   # pypng: PIL drops 16-bit RGB to 8 bit

    def rd(k):
        w, h, rows, info = png.Reader(filename=f'{covdir}/{tag}_{view}_cov{k}.png').asDirect()
        assert info['bitdepth'] == 16, info
        return np.vstack([np.asarray(r, np.uint16) for r in rows]).reshape(h, w, info['planes'])[..., :3].astype(np.float64)
    A, B, I = rd('A'), rd('B'), rd('I')
    top = I.max()                                # white encodes to this code value (Standard view), black to 0
    A, B, I = A / top, B / top, I / top
    V = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (0, 1, 1)]
    ex = lambda X, col: np.all(np.abs(X - np.array(col)) <= 3 / top, axis=2)
    code = np.full(A.shape[:2], -1)
    for j in range(5):
        code[ex(B, V[j]) & ex(A, (1, 1, 1))] = 2 * j
    for k in range(4):
        code[ex(A, V[k]) & ex(B, (1, 1, 1))] = 2 * k + 1
    one = lambda X: np.abs(X.max(2) - 1) <= 3 / top
    owned = ex(I, (1, 1, 1)) & one(A) & one(B)   # only owned glass in the pixel (pure or a band/clear AA mix)
    return code, srgb_inv(I.max(2)), owned


def lens_sides(code, view):
    """Split pure owned pixels into the two lenses by image x (largest gap)."""
    ys, xs = np.nonzero(code >= 0)
    u = np.unique(xs); gaps = np.diff(u); g = int(np.argmax(gaps)) if len(gaps) else 0
    if len(gaps) == 0 or gaps[g] < 50:
        return {'near': (u.min(), u.max() + 1)}
    a, b = (u.min(), u[g] + 1), (u[g + 1], u.max() + 1)
    na, nb = ((xs >= a[0]) & (xs < a[1])).sum(), ((xs >= b[0]) & (xs < b[1])).sum()
    return {'near': a, 'far': b} if na >= nb else {'near': b, 'far': a}


def rib_columns(code, xr):
    """Columns with all nine runs (clear4, band4 ... band1, clear0 top->bottom), each >= min_run pure px."""
    mr = CFG['ribs']['min_run_px']; cols = {}
    for x in range(*xr):
        c = code[:, x]; runs = []; y = 0
        while y < len(c):
            if c[y] < 0:
                y += 1; continue
            y1 = y
            while y1 < len(c) and c[y1] == c[y]:
                y1 += 1
            runs.append((int(c[y]), y, y1)); y = y1
        best = {}
        for cc, a, b in runs:
            if b - a >= mr and (cc not in best or b - a > best[cc][1] - best[cc][0]):
                best[cc] = (a, b)
        if len(best) == CLASSES and all(best[8 - i][1] <= best[7 - i][0] for i in range(8)):
            seq = [cc for cc, a, b in runs if b - a >= mr]
            if seq == list(range(8, -1, -1)):
                cols[x] = {cc: best[cc] for cc in best}
    return cols


def ribs(l, cols):
    t = CFG['ribs']['trim_px']; out = []
    for k in range(1, 5):
        v = []
        for x, R in cols.items():
            med = lambda cc: float(np.median(l[R[cc][0] + t:R[cc][1] - t, x]))
            v.append((med(2 * k - 2) + med(2 * k)) / 2 - med(2 * k - 1))
        v = np.array(v)
        if not len(v) or not np.all(np.isfinite(v)):
            raise ValueError('rib station missing or NaN')
        out.append(float(np.median(v)))
    return out


def check_ribs(rdir, tag, covdir, covtag='base', cols=None):
    res = {}
    for view in ('photo-side', 'photo-front'):
        code, cov, owned = cov_codes(covdir, covtag, view); l = L(f'{rdir}/{tag}_{view}.png')
        sides = lens_sides(code, view)
        for side, xr in sides.items():
            c = cols[f'{view} {side}'] if cols else rib_columns(code, xr)
            c = {int(k): {int(a): tuple(b) for a, b in v.items()} for k, v in c.items()}
            res[f'{view} {side}'] = dict(columns=len(c), ribs=ribs(l, c) if c else None)
    return res


def measure_field(photodir, rdir, tag, covdir, out=None):
    """Mandatory preflight: owner boxes (native, whole), ownership of every box pixel, frozen rib columns."""
    res = dict(boxes={}, ownership={}, columns={})
    codes = {v: cov_codes(covdir, 'base', v) for v in ('photo-side', 'photo-front')}
    for k, bx in CFG['boxes'].items():
        v, b = bx['view'], bx['box']; s = CFG['scales'][v]
        cam = json.loads((REF / 'cameras' / f'{v}.json').read_text())
        ph, mo = L(f'{photodir}/{cam["image"]}'), L(f'{rdir}/{tag}_{v}.png')
        phw, mow = whole(f'{photodir}/{cam["image"]}', s), whole(f'{rdir}/{tag}_{v}.png', s)
        code, cov, owned = codes[v]; x0, y0, x1, y1 = b
        sub, own = code[y0:y1, x0:x1], owned[y0:y1, x0:x1]
        res['ownership'][k] = dict(pixels=int(sub.size), owned=int(own.sum()), pure_class=int((sub >= 0).sum()),
                                   band_clear_AA_mix=int((own & (sub < 0)).sum()), any_indicator=int((cov[y0:y1, x0:x1] > 0).sum()),
                                   classes={int(c): int((sub == c).sum()) for c in np.unique(sub)}, pass_=bool(own.all()))
        res['boxes'][k] = dict(native=dict(photo=box_metrics(ph, b), model=box_metrics(mo, b)),
                               whole=dict(box=scaled(b, s), photo=box_metrics(phw, scaled(b, s)), model=box_metrics(mow, scaled(b, s))))
    for v, (code, cov, owned) in codes.items():
        for side, xr in lens_sides(code, v).items():
            m = np.zeros_like(owned); m[:, xr[0]:xr[1]] = True
            res.setdefault('lens_map', {})[f'{v} {side}'] = dict(owned=int((owned & m).sum()), pure_class=int(((code >= 0) & m).sum()),
                                                                 any_indicator=int(((cov > 0) & m).sum()),
                                                                 per_class={int(c): int(((code == c) & m).sum()) for c in range(CLASSES)})
            c = rib_columns(code, xr)
            res['columns'][f'{v} {side}'] = {str(x): {str(cc): list(r) for cc, r in R.items()} for x, R in c.items()}
            res.setdefault('lens_x', {})[f'{v} {side}'] = [int(xr[0]), int(xr[1])]
    if out:
        Path(out).write_text(json.dumps(res, indent=1))
    return res


if __name__ == '__main__':
    if bpy is not None:
        import os
        want = os.environ.get('IL_EXPECT_BLEND')
        if want:
            assert os.path.realpath(bpy.data.filepath) == os.path.realpath(want), (bpy.data.filepath, want)
        assert '/3d_design/' not in bpy.data.filepath + '/', 'owner checkout'
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'render':
        cmd_render(a[1], a[2], a[3].split(',') if len(a) > 3 else VIEWS)
    elif a[0] == 'cov':
        cmd_cov(a[1], a[2], a[3].split(',') if len(a) > 3 else VIEWS)
    elif a[0] == 'predict':
        cmd_predict(a[1], a[2], a[3] if len(a) > 3 else 'cand')
    elif a[0] == 'ctl':                          # control variant rendered in memory (never saved): RGB then coverage I
        g = [float(x) for x in a[5].split(':')] if a[5] != '-' else (None, None)
        vs = a[6].split(',') if len(a) > 6 else VIEWS
        print('INFO ctl', json.dumps(private_finish(a[4], *g)), flush=True)
        cmd_render(a[1], a[3], vs); cmd_cov(a[2], a[3], vs)
    elif a[0] == 'probe':
        cmd_probe(a[1])
    elif a[0] == 'sig':
        cmd_sig(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'measure_field':
        r = measure_field(*a[1:6]); print(json.dumps({k: r[k] for k in ('boxes', 'ownership')}, indent=1))
        print('COLUMNS', {k: len(v) for k, v in r['columns'].items()})
    elif a[0] == 'check_ribs':
        print(json.dumps(check_ribs(a[1], a[2], a[3]), indent=1))
    elif a[0] == 'compare':
        g = [float(x) for x in a[3:5]] if len(a) > 4 else (None, None)
        bad = 0
        for name, val, ok in compare(a[1], a[2], *g):
            print(('PASS' if ok else 'FAIL'), '|', name, '|', val); bad += not ok
        print('COMPARE', 'PASS' if not bad else f'FAIL {bad}')
