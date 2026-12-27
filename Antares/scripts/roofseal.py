"""Darker floor tone of the existing sunroof seal groove (R55 catalogue, P59 / S07, ruled fallback).

Finish only. The `body` faces of the existing seal groove cut by `details.py::item_c1` (original `Graphite` faces,
centre z > 42, |signed distance to the rounded rectangle c (.45, 0), half extents (6.75, 12.1), R3| <= .20 mm: floor
and both walls up to the original paint lip) move to one private copy of `Graphite` (`Graphite roof seal`) whose
viewport colour and Principled base colour are the Graphite colour times `floor` (roofseal.json); roughness and
metallic are unchanged. No vertex moves; no UV map or image is added; no shared material, image, UV map or setting
is edited, so the result is the same on Step 151 alone or after `auxreturn.py` (no private-name collision).
A UV-driven feathered field was tried first and rejected: the Workbench TEXTURE colour type samples the body's active
UV map (`auxreturn` after P55), not the material's UV Map node, so it would collide with any other body UV packet.

    Blender -b BASE.blend --python-exit-code 1 -P roofseal.py -- build OUT.blend [fallback|<control>]
    Blender -b X.blend    --python-exit-code 1 -P roofseal.py -- render OUTDIR TAG [view,view,...]
    Blender -b X.blend    --python-exit-code 1 -P roofseal.py -- cov OUTDIR TAG [view,view,...]
    Blender -b X.blend    --python-exit-code 1 -P roofseal.py -- sig OUT.json [remote|delface|flip]
    python3 roofseal.py compare BASE.json CAND.json        # geometry / material / UV / hash gates
    (set RS_EXPECT_BLEND to the absolute blend path; it is checked against bpy.data.filepath)

Controls (must fail): `deepen` (+.10 mm floor), `paintspill` (floor tone .20 mm onto the paint), `crown` (roof
+.01 mm), `gaps` (alternate 1 mm gaps), `blackrect` (broad black rectangle, the must-lose), challenge mutations
`spill` (tone written into shared Graphite), `uvadd` (a stray UV map), `offmask` (dark patch outside the groove)
and the signature edits `remote` / `delface` / `flip`.
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
try:
    import bpy
    from mathutils import Vector, Quaternion
except ImportError:                     # `compare` runs in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'roofseal.json').read_text())
G = CFG['groove']


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def lin2srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def sdf(p):
    """Signed distance (mm, xy) to the groove centre line (details.py::sdf_rrect); negative inside the panel."""
    c, h, R = np.asarray(G['centre']), np.asarray(G['half_extents']), G['radius']
    q = np.abs(p - c) - (h - R)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(np.maximum(q[:, 0], q[:, 1]), 0) - R


def groove_faces(o, mats=None):
    """The ruled face set: original Graphite (or its private copy) faces, centre z > z_min, |sdf| <= half width."""
    me = o.data; n = len(me.polygons)
    ctr = arr(me, 'polygons', 'center', n, k=3); mi = arr(me, 'polygons', 'material_index', n, np.int64)
    names = [s.material.name if s.material else '' for s in o.material_slots]
    ok = np.array([nm in (mats or (CFG['source_material'],)) for nm in names])[mi]
    ok &= (ctr[:, 2] > G['z_min']) & (np.abs(sdf(ctr[:, :2])) <= G['half_width'])
    return np.nonzero(ok)[0], ctr, mi, names


def control_faces(o, variant, idx, ctr, mi, names):
    """Face set for each variant (cand / fallback: exactly the ruled groove set)."""
    K = CFG['controls']; s = sdf(ctr[:, :2]); hi = ctr[:, 2] > G['z_min']
    paint = np.array([nm == 'Matte' for nm in names])[mi]
    if variant == 'gaps':                       # alternate 1 mm gaps along the groove keep the original Graphite
        per = K['gaps_period_mm']
        keep = ((np.floor(ctr[idx, 0] / per) + np.floor(ctr[idx, 1] / per)) % 2) == 0
        return idx[keep]
    if variant == 'paintspill':                 # the dark floor tone spills .20 mm onto the paint beyond the lip
        sp = paint & hi & (np.abs(s) > G['half_width']) & (np.abs(s) <= G['half_width'] + K['paint_spill_mm'])
        return np.union1d(idx, np.nonzero(sp)[0])
    if variant == 'blackrect':                  # broad black rectangle: the whole panel inside the lip
        return np.nonzero(hi & (s <= G['half_width'] + 1e-6) & (paint | np.isin(np.arange(len(mi)), idx)))[0]
    if variant == 'offmask':                    # a dark patch on the paint 2 mm inside the panel at the front crossing
        x0 = G['centre'][0] - G['half_extents'][0]
        pt = paint & hi & (ctr[:, 0] > x0 + K['offmask_dx_mm'] - .2) & (ctr[:, 0] < x0 + K['offmask_dx_mm'] + .2) & (np.abs(ctr[:, 1]) < 2)
        return np.union1d(idx, np.nonzero(pt)[0])
    return idx


def shade(variant='fallback'):
    o = bpy.data.objects[CFG['object']]; me = o.data
    assert o.matrix_world.is_identity and not o.modifiers, o.name
    assert bpy.data.materials.get(CFG['material']) is None, 'already shaded'
    idx, ctr, mi, names = groove_faces(o)
    sel = control_faces(o, variant, idx, ctr, mi, names)
    src = bpy.data.materials[CFG['source_material']]
    m = src if variant == 'spill' else src.copy()   # spill: challenge, the tone written into the shared Graphite
    if m is not src:
        m.name = CFG['material']
    col = [c * CFG['floor'] for c in src.diffuse_color[:3]]
    m.diffuse_color = (*col, 1.0)
    if m.use_nodes:
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        assert not bsdf.inputs['Base Color'].links, 'Graphite base colour is linked'
        bsdf.inputs['Base Color'].default_value = (*col, 1.0)
    if variant != 'spill':
        o.data.materials.append(m); k = len(o.material_slots) - 1
        mi2 = mi.copy(); mi2[sel] = k
        me.polygons.foreach_set('material_index', mi2.astype(np.int32))
    K = CFG['controls']
    if variant == 'uvadd':                       # challenge: a stray UV map on the body
        me.uv_layers.new(name='roofseal')
    if variant in ('deepen', 'crown'):
        P = arr(me, 'vertices', 'co', len(me.vertices), k=3)
        if variant == 'deepen':                  # the groove floor (full-depth vertices, |sdf| <= hw/2) .10 mm deeper
            lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
            ls = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64); lt = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
            vs = np.unique(lv[np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in idx])])
            vs = vs[np.abs(sdf(P[vs, :2])) <= G['half_width'] / 2 + 1e-4]; dz = -K['deepen_mm']
        else:                                    # the whole roof above z_min .01 mm up (crown 45.137 -> 45.147)
            vs = np.nonzero(P[:, 2] > G['z_min'])[0]; dz = K['crown_mm']
        P[vs, 2] += dz; me.vertices.foreach_set('co', P.ravel())
    me.update()
    return dict(variant=variant, faces=int(len(sel)), ruled_faces=int(len(idx)), floor=CFG['floor'],
                colour=[round(c, 6) for c in m.diffuse_color], roughness=m.roughness, metallic=m.metallic)


def cmd_build(out, variant):
    info = shade(variant)
    print('INFO roofseal', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, flush=True)


# ---------------------------------------------------------------- renders (saved look) and coverage masks
VIEWS = ('photo-front', 'photo-side', 'photo-rear-left', 'photo-rear-right', 'green-side', 'owner-high-front', 'silver-front-left')


def cam_json(name):
    return json.loads((REF / 'cameras' / f'{name}.json').read_text())


def camera(name):
    j = cam_json(name); S = bpy.context.scene
    cd = bpy.data.cameras.new('rs_' + name); co = bpy.data.objects.new('rs_' + name, cd); S.collection.objects.link(co)
    cd.type = j.get('type') or 'PERSP'; cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36
    cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'
    cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0; cd.clip_start = 10; cd.clip_end = 3000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']


def prep(views):
    S = bpy.context.scene
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    S.render.image_settings.color_depth = '8'
    return views


def cmd_render(outdir, tag, views=VIEWS):
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, shadows=sh.show_shadows, cavity=sh.show_cavity, view=S.view_settings.view_transform)
    assert look == dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
                        shadows=False, cavity=False, view='Standard'), look
    for v in prep(views):
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, v, flush=True)


def cmd_cov(outdir, tag, views=VIEWS):
    """AA coverage of the ruled groove faces: those faces white, every other surface and the background black, flat."""
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    o = bpy.data.objects[CFG['object']]; me = o.data
    idx, ctr, mi, names = groove_faces(o, (CFG['source_material'], CFG['material']))
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    w = bpy.data.materials.new('rs cov'); w.diffuse_color = (1, 1, 1, 1); me.materials.append(w)
    mi2 = mi.copy(); mi2[idx] = len(me.materials) - 1; me.polygons.foreach_set('material_index', mi2.astype(np.int32)); me.update()
    sh.color_type = 'MATERIAL'; sh.light = 'FLAT'; sh.show_specular_highlight = False
    sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0); sh.show_object_outline = False
    S.render.film_transparent = False
    for v in prep(views):
        S.render.image_settings.color_depth = '16'
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_cov.png'; bpy.ops.render.render(write_still=True)
        print('COV', tag, v, len(idx), flush=True)


# ---------------------------------------------------------------- geometry / material / UV gates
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
            if getattr(n, 'uv_map', None):
                h.update(n.uv_map.encode())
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
            h.update(repr([(u.name, u.active, u.active_render) for u in o.data.uv_layers]).encode())
            for u in o.data.uv_layers:
                h.update(arr(u, 'data', 'uv', len(o.data.loops), np.float32, 2).tobytes())
    h.update(np.array(o.matrix_world).tobytes()); h.update(repr((o.hide_render, o.parent.name if o.parent else None)).encode())
    if o.type == 'CAMERA':
        h.update(repr((o.data.lens, o.data.sensor_width, o.data.shift_x, o.data.shift_y)).encode())
    return h.hexdigest()


def mutate(kind):
    o = bpy.data.objects[CFG['object']]; me = o.data
    if kind == 'remote':                                  # 0.01 mm move of a body vertex far from the roof
        P = arr(me, 'vertices', 'co', len(me.vertices), k=3); me.vertices[int(np.argmin(P[:, 2]))].co.z += 0.01
    elif kind in ('delface', 'flip'):                     # delete / flip one groove face
        import bmesh
        sel = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == CFG['material']]
        mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64); k = int(np.nonzero(np.isin(mi, sel))[0][0])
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
    co, lv, ls, nr = mesh_sig(o); mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
    names = [s.material.name if s.material else '' for s in o.material_slots]
    grv = np.zeros(len(mi), bool); grv[groove_faces(o, (CFG['source_material'], CFG['material']))[0]] = True
    np.savez_compressed(str(out_json) + '.npz', co=co, lv=lv, ls=ls, nr=nr, mat=np.array(names, dtype=object)[mi].astype(str),
                        groove=grv)
    sig = dict(objects={n: obj_sig(x) for n, x in objs.items()}, body_geom=obj_sig(o, skip_mat=True),
               materials={m.name: mat_sig(m) for m in bpy.data.materials},
               images={i.name: img_sig(i) for i in bpy.data.images if i.size[0]},
               settings=repr((S.render.engine, sh.light, sh.studio_light, sh.color_type, sh.show_specular_highlight,
                              sh.show_shadows, sh.show_cavity, S.view_settings.view_transform, S.display.render_aa,
                              [(m.frame, m.camera.name if m.camera else None) for m in S.timeline_markers])),
               uv_layers={n: [(u.name, u.active, u.active_render) for u in x.data.uv_layers] for n, x in objs.items() if x.type == 'MESH'})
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
    rows.append(('existing images unchanged; no new image', f'changed={ichg} new={newi}', not ichg and not newi))
    rows.append(('saved look / markers unchanged', 'same' if B['settings'] == C['settings'] else 'DIFF', B['settings'] == C['settings']))
    ouv = sorted(n for n, v in C['uv_layers'].items() if v != B['uv_layers'].get(n))
    rows.append(('UV layers of every mesh unchanged (names, active, render flags)', f'changed={ouv[:3]}', not ouv))
    same_t = b['co'].shape == c['co'].shape and np.array_equal(b['lv'], c['lv']) and np.array_equal(b['ls'], c['ls'])
    rows.append(('body topology identical', f"verts {len(b['co'])} -> {len(c['co'])}, faces {len(b['ls'])} -> {len(c['ls'])}", same_t))
    if same_t:
        d = np.abs(b['co'] - c['co']).max(1); mv = int((d > 0).sum()); dm = float(d.max())
        nn = int((np.abs(b['nr'] - c['nr']).max(1) > 0).sum())
    else:
        mv, dm, nn = -1, float('nan'), -1
    rows.append(('body moved vertices / changed normals', f'{mv} (max {dm:.4g} mm) / {nn}', mv == 0 and nn == 0))
    if same_t:
        ch = b['mat'] != c['mat']; okm = bool((b['mat'][ch] == CFG['source_material']).all() and (c['mat'][ch] == CFG['material']).all())
        rows.append(('face material changes only Graphite -> private copy', f'{int(ch.sum())} faces', okm and bool(ch.any())))
        g = b['groove']
        rows.append(('changed faces = exactly the ruled groove set (Graphite, z>42, |sdf|<=.20)',
                     f'{int(ch.sum())} changed, {int(g.sum())} ruled, {int((ch & ~g).sum())} outside, {int((g & ~ch).sum())} missed',
                     bool((ch == g).all())))
    return rows


if __name__ == '__main__':
    if bpy is not None:
        import os
        want = os.environ.get('RS_EXPECT_BLEND')
        if want:
            assert os.path.realpath(bpy.data.filepath) == os.path.realpath(want), (bpy.data.filepath, want)
            assert '/3d_design/' not in bpy.data.filepath + '/', 'owner checkout'
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'fallback')
    elif a[0] == 'render':
        cmd_render(a[1], a[2], a[3].split(',') if len(a) > 3 else VIEWS)
    elif a[0] == 'cov':
        cmd_cov(a[1], a[2], a[3].split(',') if len(a) > 3 else VIEWS)
    elif a[0] == 'sig':
        cmd_sig(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'compare':
        bad = 0
        for name, val, ok in compare(a[1], a[2]):
            print(('PASS' if ok else 'FAIL'), '|', name, '|', val); bad += not ok
        print('COMPARE', 'PASS' if not bad else f'FAIL {bad}')
