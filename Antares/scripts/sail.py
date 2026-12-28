"""Black door sail under the mirror (R65 catalogue C65-11), sail only.

The photographs show the mirror sitting on a black sail triangle in the front corner of each front door glass, bounded
by the chrome frame at the front and top, the belt at the bottom and a near-vertical rear edge behind the mirror; the
model showed slate glass there. Here the front-door glass faces ahead of x = x_rear + slope (z - z_ref) are split along
that line and get a new material 'Sail' (the windscreen seal black). The mirror, its neck, glass, base and the chrome
are not touched; the windscreen seal band stays as Step 162 (0.42 mm header). Colour plus one level cut on `tub`: no
vertex moves off its surface. Run paint2.py build afterwards (it rebuilds the `paintgloss` UV from current geometry).
Numbers and photo measures are in agents/ref/sail.json.

    Blender -b BASE.blend --python-exit-code 1 -P sail.py -- build OUT.blend [cand|ctl_nosail|ctl_big]
    Blender -b X.blend    --python-exit-code 1 -P sail.py -- render OUTDIR TAG [view,view,...]
    Blender -b X.blend    --python-exit-code 1 -P sail.py -- manifest OUT.json
    Blender -b X.blend    --python-exit-code 1 -P sail.py -- hash
    python3 sail.py gates BASEDIR BASETAG CANDDIR CANDTAG BASE_MANIFEST CAND_MANIFEST   # photos: SAIL_PHOTOS or photo_dir

The base check hashes vertex positions, loops, world matrix and face material names of `tub`, the only
edited mesh (not UV maps), so a base with or without the `paintgloss` UV map is accepted.
render writes TAG_<view>.png (saved Workbench look, gloss on) and TAG_<view>_id.png (flat Raw pass: Seal and Seal tube
red, Sail green, glass blue, everything else black). Controls (each must fail a gate): ctl_nosail (the sail faces in
the body paint 'Matte'), ctl_big (the sail line 3 mm further back: too large).
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
try:
    import bpy, bmesh
except ImportError:
    bpy = None
HERE = Path(__file__).resolve().parent
REF = HERE.parent / 'agents' / 'ref'
CFG = json.loads((REF / 'sail.json').read_text())
EDIT = ('tub',)


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def faces(o):
    me = o.data; n = len(me.polygons)
    names = np.array([s.material.name if s.material else '' for s in o.material_slots] or [''], dtype=object)
    return names[arr(me, 'polygons', 'material_index', n, np.int64)]


def obj_hash(o):
    me = o.data; h = hashlib.sha256()
    h.update(arr(me, 'vertices', 'co', len(me.vertices), np.float32, 3).tobytes())
    h.update(arr(me, 'loops', 'vertex_index', len(me.loops), np.int64).tobytes())
    h.update(np.array(o.matrix_world, np.float64).tobytes())
    geo = h.hexdigest(); h.update('|'.join(faces(o)).encode())
    return geo, h.hexdigest()


# ---------------------------------------------------------------- build
def cmd_build(out, variant='cand'):
    sys.path.insert(0, str(HERE))
    import windscreen2 as W
    if variant == 'ctl_big':
        CFG['sail']['x_rear'] += CFG['sail']['big_mm']
    for n in EDIT:
        full = obj_hash(bpy.data.objects[n])[1]
        if full != CFG['base'][n]:
            sys.exit(f'REFUSED: {n} is not the Step 162-164 mesh (hash {full[:12]})')
    log = dict(variant=variant)
    # sail: front corner of each front door glass, ahead of x_rear(z)
    S = CFG['sail']; o = bpy.data.objects['tub']; M = W.wmat(o)
    sm = bpy.data.materials.get('Sail') or bpy.data.materials[W.SEAL].copy(); sm.name = 'Sail'
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    mats = [s.material.name if s.material else '' for s in o.material_slots]
    Mi = M[:3, :3]

    def xr(z):
        return S['x_rear'] + S['slope'] * (z - S['z_ref'])

    def sail_region(margin):
        fc = np.array([f.calc_center_median() for f in bm.faces]) @ Mi.T + M[:3, 3]
        fn = np.array([f.normal for f in bm.faces]) @ Mi.T
        nm = np.array([mats[f.material_index] for f in bm.faces])
        ok = (nm == 'Recess') & (np.abs(fn[:, 1]) > 0.6) & (np.abs(fc[:, 1]) > S['y_min'])
        ok &= (fc[:, 0] > S['x_front']) & (fc[:, 0] < xr(fc[:, 2]) + margin) & (fc[:, 2] > S['z_min']) & (fc[:, 2] < S['z_max'])
        return np.flatnonzero(ok), fc
    sel, _ = sail_region(1.0)
    W.level_cut(bm, [bm.faces[i] for i in sel], lambda v: (Mi @ np.array(v.co) + M[:3, 3])[0] - xr((Mi @ np.array(v.co) + M[:3, 3])[2]), 0.0)
    bm.faces.ensure_lookup_table()
    sel, fc = sail_region(0.0)
    target = 'Matte' if variant == 'ctl_nosail' else 'Sail'
    k = W.slot(o, target); n = 0
    for i in sel:
        bm.faces[i].material_index = k; n += 1
    log['sail_faces'] = n
    bm.to_mesh(o.data); bm.free(); o.data.update()
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    Path(out + '.json').write_text(json.dumps(log, indent=1)); print('BUILD_OK', log, flush=True)


# ---------------------------------------------------------------- render
def camera(view):
    d = json.loads((REF / 'cameras' / f'{view}.json').read_text()); S = bpy.context.scene
    cd = bpy.data.cameras.new('sail-' + view); o = bpy.data.objects.new('sail-' + view, cd); S.collection.objects.link(o)
    o.location = d['location']; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d['rotation_quat_wxyz']
    cd.type = d.get('type', 'PERSP'); cd.lens = d.get('lens_mm') or 50; cd.sensor_width = d.get('sensor_width_mm') or 36
    cd.sensor_fit = d.get('sensor_fit') or 'HORIZONTAL'; cd.shift_x = d.get('shift_x') or 0; cd.shift_y = d.get('shift_y') or 0
    if d.get('ortho_scale'):
        cd.ortho_scale = d['ortho_scale']
    cd.clip_start = 10.0 if d.get('image') else 0.1; cd.clip_end = 3000
    S.camera = o; S.render.resolution_x, S.render.resolution_y = d['width'], d['height']


def cmd_render(outdir, tag, views=None):
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    views = views or CFG['views']
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.render.image_settings.color_depth = '8'
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, v, flush=True)
    ID = {'Seal': (1, 0, 0), 'Seal tube': (1, 0, 0), 'Sail': (0, 1, 0), 'Recess': (0, 0, 1)}
    for m in bpy.data.materials:
        m.diffuse_color = (*ID.get(m.name, (0, 0, 0)), 1)
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False; sh.show_cavity = False
    sh.show_shadows = False; sh.show_xray = False; S.display.render_aa = 'OFF'; S.render.dither_intensity = 0.0
    S.view_settings.view_transform = 'Raw'; S.view_settings.look = 'None'; S.view_settings.exposure = 0; S.view_settings.gamma = 1
    sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0); S.render.film_transparent = False
    try:
        sh.show_object_outline = False
    except Exception:
        pass
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_id.png'; bpy.ops.render.render(write_still=True)
    print('IDS DONE', flush=True)


def cmd_manifest(out):
    rows = {}
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        geo, full = obj_hash(o)
        mats = sorted({s.material.name for s in o.material_slots if s.material})
        rows[o.name] = dict(geo=geo, full=full, mats=mats, verts=len(o.data.vertices), faces=len(o.data.polygons))
    colours = {m.name: [round(x, 6) for x in m.diffuse_color] for m in bpy.data.materials}
    Path(out).write_text(json.dumps(dict(objects=rows, materials=colours), indent=1)); print('MANIFEST', len(rows), flush=True)


# ---------------------------------------------------------------- plain-python measures
def img(p):
    from PIL import Image
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float64)


def ids(p):
    a = img(p) > 127
    return a[..., 0] & ~a[..., 1], a[..., 1] & ~a[..., 0], a[..., 2] & ~a[..., 0] & ~a[..., 1]


def run_at(mask, x, y0, y1, axis=0):
    """Longest true run along a column (axis 0) or row (axis 1) inside [y0, y1)."""
    line = mask[y0:y1, x] if axis == 0 else mask[x, y0:y1]
    best = cur = 0; start = beg = -1
    for i, b in enumerate(line):
        if b:
            if cur == 0:
                beg = i
            cur += 1
            if cur > best:
                best, start = cur, beg
        else:
            cur = 0
    return best, (y0 + start if best else None)


def photo(view):
    from PIL import Image
    f = CFG['photos'][view]
    import os
    d = Path(os.environ.get('SAIL_PHOTOS') or (REF / CFG['photo_dir']))
    return np.asarray(Image.open(d / f).convert('RGB')).astype(np.float64)


def luma(a):
    return a @ np.array([0.299, 0.587, 0.114])


def cmd_gates(bdir, btag, cdir, ctag, bman, cman):
    G = CFG['gates']; lines = []; ok_all = True

    def gate(name, ok, msg):
        nonlocal ok_all
        ok_all &= bool(ok); lines.append(f"{'PASS' if ok else 'FAIL'} {name}: {msg}")
    # G1 windscreen header band unchanged (Step 162 width kept)
    for h in G['header']:
        v = h['view']; sb, _, _ = ids(f'{bdir}/{btag}_{v}_id.png'); sc, _, _ = ids(f'{cdir}/{ctag}_{v}_id.png')
        nb, _ = run_at(sb, h['col'], *h['win']); nc, _ = run_at(sc, h['col'], *h['win'])
        gate(f"G1 header unchanged {v} col {h['col']}", nb == nc, f'base {nb} px, cand {nc} px')
    # G2 pillar band unchanged (row run at the traced rows)
    for q in G['pillar']:
        v = q['view']; sb, _, _ = ids(f'{bdir}/{btag}_{v}_id.png'); sc, _, _ = ids(f'{cdir}/{ctag}_{v}_id.png')
        nb, _ = run_at(sb, q['row'], *q['win'], axis=1); nc, _ = run_at(sc, q['row'], *q['win'], axis=1)
        gate(f"G2 pillar {v} row {q['row']}", abs(nc - nb) <= G['pillar_tol'], f'Step164 {nb} px, cand {nc} px (tol {G["pillar_tol"]})')
    # G3 sail: rear edge column against the photo's, rows where it shows above the mirror
    s = G['sail']; v = s['view']; _, sail, glass = ids(f'{cdir}/{ctag}_{v}_id.png')
    for r, px in zip(s['rows'], s['photo_rear_x']):
        xs = np.flatnonzero(sail[r, s['x_win'][0]:s['x_win'][1]])
        xe = int(s['x_win'][0] + xs.max()) if len(xs) else None
        gate(f'G3 sail rear edge {v} row {r}', xe is not None and abs(xe - px) <= s['tol_px'],
             f'photo x {px}, cand {xe} (tol {s["tol_px"]} px)')
    # G4 sail colour against the photo inside the traced box (visible sail above the mirror)
    for b in G['sail_colour']:
        v = b['view']

        def box(a, r):
            x0, y0, x1, y1 = r
            return a[y0:y1, x0:x1].reshape(-1, 3).mean(0)
        res = {}
        for k, a in (('photo', photo(v)), ('Step164', img(f'{bdir}/{btag}_{v}.png')), ('cand', img(f'{cdir}/{ctag}_{v}.png'))):
            s_, g_ = box(a, b['box']), box(a, b['glass'])
            res[k] = (float(luma(s_) / luma(g_)), float(s_[1] - s_[0]))
        rc, gc = res['cand']
        gate(f'G4 sail colour {v}', rc <= b['max_ratio'] and abs(gc) <= b['max_g_minus_r'],
             '; '.join(f'{k} sail/glass luma {r:.2f} G-R {g:+.0f}' for k, (r, g) in res.items())
             + f' (need ratio <= {b["max_ratio"]}, |G-R| <= {b["max_g_minus_r"]})')
    # G5 only the listed objects change; mirror parts untouched; one new material
    mb, mc = json.loads(Path(bman).read_text()), json.loads(Path(cman).read_text())
    ch = sorted(n for n in mc['objects'] if mb['objects'].get(n, {}).get('full') != mc['objects'][n]['full'])
    gate('G5 changed objects', set(ch) <= set(EDIT) and not set(ch) & set(G['untouched']), f'changed {ch}; untouched {G["untouched"]}')
    newm = sorted(set(mc['materials']) - set(mb['materials']))
    same = all(mb['materials'][k] == mc['materials'][k] for k in mb['materials'] if k in mc['materials'])
    gate('G5 materials', newm == ['Sail'] and same, f'new {newm}; existing colours unchanged {same}')
    lines.append('ALL PASS' if ok_all else 'SOME FAIL'); print('\n'.join(lines)); return ok_all


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'render':
        cmd_render(a[1], a[2], a[3].split(',') if len(a) > 3 else None)
    elif a[0] == 'manifest':
        cmd_manifest(a[1])
    elif a[0] == 'hash':
        print('HASH', json.dumps({n: obj_hash(bpy.data.objects[n])[1] for n in EDIT}), flush=True)
    elif a[0] == 'gates':
        sys.exit(0 if cmd_gates(*a[1:7]) else 1)
