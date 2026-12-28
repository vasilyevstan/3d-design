"""Front indicator: fine ribs (R60 candidate F2; catalogue 65 C65-07, indicator part only).

Finish only, one object: the front faces of `indicator` (both sides) move to private copies '<class> ribs' of its
two 'indicatorlight' materials; the copies carry one packed image ('Indicator ribs', UV map 'ribs') that draws fine
dark horizontal rib lines through the Step 147 bands (kept). No vertex is moved; no shared material, image or other
object is changed. Numbers, the photograph boxes and the gate limits are in agents/ref/frontlamps2.json.

    Blender -b Exterior-study.blend --python-exit-code 1 -P frontlamps2.py -- build OUT.blend [cand|coarse|bright]
    Blender -b X.blend --python-exit-code 1 -P frontlamps2.py -- hash                  # print the indicator hash
    Blender -b X.blend --python-exit-code 1 -P frontlamps2.py -- render OUTDIR VIEWS(comma) [tex,obj,mat]
    Blender -b X.blend --python-exit-code 1 -P frontlamps2.py -- sig OUT.json
    python3 frontlamps2.py compare BASE.json CAND.json                  # object-hash manifest
    python3 frontlamps2.py check BASE_RDIR CAND_RDIR PHOTO_DIR [tag=RDIR ...]   # image gates

`build` refuses a base whose indicator (geometry, face materials, slots and the slot materials) does not hash to
Step 161/162's. Controls: `coarse` (the fine ribs replaced by coarse dark bands at the Step 147 band pitch) and
`bright` (the rib lines lighter than the lens, the lens lifted: washed-out, too-bright ribs).
"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np
try:
    import bpy
except ImportError:
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'frontlamps2.json').read_text())
WHOLE = 1200 / (3207 - 135)


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def lin2srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def srgb2lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def indicator_hash():
    o = bpy.data.objects[CFG['ribs']['object']]; me = o.data; h = hashlib.sha256()
    h.update(arr(me, 'vertices', 'co', len(me.vertices), np.float32, 3).tobytes())
    h.update(arr(me, 'loops', 'vertex_index', len(me.loops), np.int64).tobytes())
    h.update(arr(me, 'polygons', 'material_index', len(me.polygons), np.int64).tobytes())
    h.update(np.array(o.matrix_world, np.float64).tobytes())
    h.update(repr([u.name for u in me.uv_layers]).encode())
    for s in o.material_slots:
        h.update((s.material.name + mat_sig(s.material)).encode())
    return h.hexdigest()


def base_check():
    h = indicator_hash()
    if h != CFG['base_indicator_hash']:
        sys.exit(f'REFUSED: {bpy.data.filepath}: indicator hash {h[:12]} is not Step 161/162 {CFG["base_indicator_hash"][:12]}')
    return h


def ribs(variant='cand'):
    R = dict(CFG['ribs'], **CFG['controls'].get(variant, {})); o = bpy.data.objects[R['object']]; me = o.data; n = len(me.polygons)
    assert o.matrix_world.is_identity and not o.modifiers
    nrm = arr(me, 'polygons', 'normal', n, k=3); ctr = arr(me, 'polygons', 'center', n, k=3)
    names = [s.material.name for s in o.material_slots]; mi = arr(me, 'polygons', 'material_index', n, np.int64)
    front = ((-nrm[:, 0] + np.sign(ctr[:, 1]) * nrm[:, 1]) > R['dot']) & (np.abs(nrm[:, 2]) < R['nz'])
    CL = sorted(set(names[i] for i in mi[front])); K = len(CL)
    t = R['texel_mm']; z0, z1 = R['z']; Hh = int(math.ceil((z1 - z0) / t)) + 2; W = 2
    z = z0 - t + (np.arange(Hh) + 0.5) * t; ph = np.mod(z - R['phase_mm'], R['pitch_mm'])
    line = smoothstep(0, R['soft'], ph) * (1 - smoothstep(R['line_mm'], R['line_mm'] + R['soft'], ph))
    f = (1 - line * (1 - R['f'])) * R.get('gain', 1.0)
    tiles = []
    for c in CL:
        base = np.array(bpy.data.materials[c].diffuse_color[:3])
        col = lin2srgb(np.minimum(base[None, :] * f[:, None], R['cap_linear']))
        tiles.append(np.repeat(np.concatenate([col, np.ones((Hh, 1))], 1)[:, None, :], W, 1))
    px = np.concatenate(tiles, 0)
    im = bpy.data.images.new(R['image'], W, K * Hh, alpha=False); im.colorspace_settings.name = 'sRGB'
    im.pixels.foreach_set(px.ravel().astype(np.float32)); im.update(); im.pack()
    uv = me.uv_layers.new(name=R['uv']); me.uv_layers.active = uv; uv.active_render = True
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
    ls = arr(me, 'polygons', 'loop_start', n, np.int64); lt = arr(me, 'polygons', 'loop_total', n, np.int64)
    P = arr(me, 'vertices', 'co', len(me.vertices), k=3); UV = np.zeros((len(me.loops), 2), np.float32); UV[:, 0] = 0.5
    cls = np.array(names, object)[mi]; new_mi = mi.copy(); per = {}
    for k, c in enumerate(CL):
        sel = np.nonzero(front & (cls == c))[0]; per[c] = int(len(sel))
        loops = np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in sel]); Q = P[lv[loops]]
        UV[loops, 1] = (k * Hh + (np.clip(Q[:, 2], z0, z1) - (z0 - t)) / t) / (K * Hh)
        m = bpy.data.materials[c].copy(); m.name = c + R['suffix']; m.use_nodes = True; nt = m.node_tree
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = im; tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = R['uv']; nt.links.new(uvn.outputs['UV'], tex.inputs['Vector'])
        bsdf = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        nt.nodes.active = tex; me.materials.append(m); new_mi[sel] = len(o.material_slots) - 1
    uv.data.foreach_set('uv', UV.ravel()); me.polygons.foreach_set('material_index', new_mi.astype(np.int32)); me.update()
    return dict(rib_faces=per, rib_image=[W, K * Hh])


def cmd_build(out, variant):
    if variant != 'cand' and variant not in CFG['controls']:
        sys.exit(f'unknown variant {variant}')
    info = dict(base_indicator=base_check()[:12], variant=variant); info.update(ribs(variant))
    print('INFO frontlamps2', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('SAVED', out, flush=True)


# ---------------------------------------------------------------- renders: the saved look (tex) and flat ID maps
def pal(i):
    i = (i * 37) % 215 + 1; return ((i // 36) % 6 / 5, (i // 6) % 6 / 5, i % 6 / 5)


def cmd_render(outdir, views, modes):
    S = bpy.context.scene; sh = S.display.shading; out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    look = (S.render.engine, sh.light, sh.studio_light, sh.color_type, sh.show_specular_highlight, sh.show_shadows,
            sh.show_cavity, S.view_settings.view_transform)
    assert look == ('BLENDER_WORKBENCH', 'STUDIO', 'paint.sl', 'TEXTURE', True, False, False, 'Standard'), look
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    S.render.resolution_percentage = 100; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    s2l = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    objs = sorted(o.name for o in bpy.data.objects if o.type == 'MESH'); mats = sorted(m.name for m in bpy.data.materials)
    for v in views:
        j = json.loads((REF / 'cameras' / f'{v}.json').read_text())
        cd = bpy.data.cameras.new('fl2_' + v); co = bpy.data.objects.new('fl2_' + v, cd); S.collection.objects.link(co)
        co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
        cd.lens = j.get('lens_mm') or 50; cd.sensor_width = j.get('sensor_width_mm') or 36
        cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'; cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0
        cd.clip_start = 10.0; cd.clip_end = 3000
        S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']
        for mode in modes:
            S.render.filepath = str(out / f'{v}-{mode}.png')
            if mode == 'tex':
                S.display.render_aa = '16'; sh.background_type = 'WORLD'; bpy.ops.render.render(write_still=True)
                continue
            keep = (sh.light, sh.color_type, sh.show_specular_highlight, sh.background_type, tuple(sh.background_color))
            S.display.render_aa = 'OFF'; sh.light = 'FLAT'; sh.show_specular_highlight = False
            sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0); saved = {}
            if mode == 'obj':
                sh.color_type = 'OBJECT'
                for i, nme in enumerate(objs):
                    o = bpy.data.objects[nme]; saved[nme] = tuple(o.color); o.color = (*[s2l(x) for x in pal(i + 1)], 1)
            else:
                sh.color_type = 'MATERIAL'
                for i, nme in enumerate(mats):
                    m = bpy.data.materials[nme]; saved[nme] = tuple(m.diffuse_color); m.diffuse_color = (*[s2l(x) for x in pal(i + 1)], 1)
            bpy.ops.render.render(write_still=True)
            for nme, c in saved.items():
                if mode == 'obj': bpy.data.objects[nme].color = c
                else: bpy.data.materials[nme].diffuse_color = c
            sh.light, sh.color_type, sh.show_specular_highlight, sh.background_type, sh.background_color = keep
        print('RENDER', v, modes, flush=True)
    (out / 'idkey.json').write_text(json.dumps(dict(objs=objs, mats=mats, pal=[[round(x * 255) for x in pal(i + 1)]
                                                                               for i in range(max(len(objs), len(mats)))])))


# ---------------------------------------------------------------- object-hash manifest
def mat_sig(m):
    h = hashlib.sha256(); h.update(repr((tuple(m.diffuse_color), m.roughness, m.metallic)).encode())
    if m.node_tree:
        for nd in sorted(m.node_tree.nodes, key=lambda x: x.name):
            h.update((nd.name + nd.bl_idname).encode())
            if getattr(nd, 'image', None): h.update(nd.image.name.encode())
            for i in nd.inputs:
                if hasattr(i, 'default_value'):
                    try: h.update(repr(tuple(i.default_value)).encode())
                    except TypeError: h.update(repr(i.default_value).encode())
        for l in m.node_tree.links:
            h.update((l.from_node.name + l.from_socket.identifier + l.to_node.name + l.to_socket.identifier).encode())
    return h.hexdigest()


def img_sig(i):
    a = np.empty(i.size[0] * i.size[1] * 4, np.float32)
    if i.size[0]: i.pixels.foreach_get(a)
    return hashlib.sha256(a.tobytes() + repr(tuple(i.size)).encode()).hexdigest()


def cmd_sig(out_json):
    objs, arrays = {}, {}
    for o in bpy.data.objects:
        h = hashlib.sha256(); h.update(np.array(o.matrix_world).tobytes()); h.update(repr((o.hide_render, o.parent.name if o.parent else None)).encode())
        rec = {}
        if o.type == 'MESH':
            me = o.data; co = arr(me, 'vertices', 'co', len(me.vertices), k=3)
            lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64); mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
            sl = [s.material.name if s.material else None for s in o.material_slots]
            rec = dict(geom=hashlib.sha256(co.tobytes() + lv.tobytes()).hexdigest(),
                       mi=hashlib.sha256(mi.tobytes()).hexdigest(), slots=sl, uv=[u.name for u in me.uv_layers])
            for u in me.uv_layers:
                a = np.empty(len(me.loops) * 2, np.float32); u.data.foreach_get('uv', a); rec['uv_' + u.name] = hashlib.sha256(a.tobytes()).hexdigest()
            if o.name == CFG['ribs']['object']:
                arrays[o.name + '_cls'] = np.array([sl[i] or '' for i in mi])
            h.update(json.dumps(rec, sort_keys=True).encode())
        objs[o.name] = dict(hash=h.hexdigest(), **rec)
    np.savez_compressed(str(out_json) + '.npz', **arrays)
    sig = dict(file=bpy.data.filepath, objects=objs, materials={m.name: mat_sig(m) for m in bpy.data.materials},
               images={i.name: img_sig(i) for i in bpy.data.images})
    Path(out_json).write_text(json.dumps(sig, indent=0)); print('SIG', out_json, flush=True)


def compare(bj, cj):
    B, C = json.loads(Path(bj).read_text()), json.loads(Path(cj).read_text()); rows = []; ind = CFG['ribs']['object']
    out = sorted(n for n in B['objects'] if n != ind)
    diff = [n for n in out if B['objects'][n]['hash'] != C['objects'].get(n, {}).get('hash')]
    rows.append(('objects other than the indicator hash-identical', f'{len(out) - len(diff)}/{len(out)}, differ={diff[:5]}', not diff))
    extra = sorted(set(C['objects']) - set(B['objects'])); rows.append(('no new objects', str(extra), not extra))
    b, c = B['objects'][ind], C['objects'][ind]
    rows.append(('indicator geometry (vertices + loops) identical', str(b['geom'] == c['geom']), b['geom'] == c['geom']))
    chg = sorted(n for n in B['materials'] if C['materials'].get(n) != B['materials'][n])
    rows.append(('existing materials unchanged', f'changed={chg}', not chg))
    new = sorted(set(C['materials']) - set(B['materials']))
    rows.append(('new materials: only the indicator rib copies', str(new), bool(new) and all(n.endswith(CFG['ribs']['suffix']) for n in new)))
    imgs = sorted(n for n in B['images'] if C['images'].get(n) != B['images'][n]); nimg = sorted(set(C['images']) - set(B['images']))
    rows.append(('existing images unchanged; new image only the rib image', f'changed={imgs}, new={nimg}', not imgs and nimg == [CFG['ribs']['image']]))
    sb, sc = b['slots'], c['slots']
    rows.append(('indicator slots: Step 162 slots kept, rib copies appended', str(sc[len(sb):]), sc[:len(sb)] == sb and all(s.endswith(CFG['ribs']['suffix']) for s in sc[len(sb):])))
    nb, nc = np.load(bj + '.npz'), np.load(cj + '.npz'); ib, ic = nb[ind + '_cls'], nc[ind + '_cls']
    pr = sorted(set(zip(ib[ib != ic].tolist(), ic[ib != ic].tolist())))
    rows.append(('indicator faces move only to their own rib copy', f'{int((ib != ic).sum())} faces {pr}', bool(pr) and all(t == f + CFG['ribs']['suffix'] for f, t in pr)))
    return rows


# ---------------------------------------------------------------- image gates (plain python)
def lum(p):
    from PIL import Image
    return np.asarray(Image.open(p).convert('L')).astype(float)


def idmap(d, v, mode):
    """Flat ID pass -> names; nearest palette colour per pixel (within 2 per channel), no channel wrap-around."""
    from PIL import Image
    k = json.loads((Path(d) / 'idkey.json').read_text()); names = k['objs'] if mode == 'obj' else k['mats']
    a = np.asarray(Image.open(Path(d) / f'{v}-{mode}.png').convert('RGB')).astype(np.int64)
    u, inv = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True); pal = np.array(k['pal'][:len(names)])
    d2 = np.abs(u[:, None, :] - pal[None]).max(2); j = d2.argmin(1)
    lab = np.where(d2[np.arange(len(u)), j] <= 2, np.array(names, object)[j], '-')
    return lab[inv.reshape(-1)].reshape(a.shape[:2])


def whole(a, box=False):
    from PIL import Image
    im = Image.fromarray(a.astype(np.float32)); sz = (round(a.shape[1] * WHOLE), round(a.shape[0] * WHOLE))
    return np.asarray(im.resize(sz, Image.BOX if box else Image.LANCZOS))


def ribstats(A, m, G):
    """Vertical rib measure inside mask m: high-pass each column (minus a masked 1-D gaussian), then the mean
    normalised autocorrelation over columns; period = first peak (lag >= min_lag) above ac_min; contrast = std of the
    high-passed values; tone = mean L."""
    from scipy import ndimage as nd
    sig = G['sigma_px'] * A.shape[0] / G['ref_h']; mf = m.astype(float)
    g = nd.gaussian_filter1d(A * mf, sig, axis=0) / np.maximum(nd.gaussian_filter1d(mf, sig, axis=0), 1e-6); h = A - g
    hm = nd.binary_erosion(m, iterations=G['erode_px']); L = int(G['max_lag_px'] * A.shape[0] / G['ref_h']) + 2
    ac = np.zeros(L); n = 0; minr = int(G['min_rows'] * A.shape[0] / G['ref_h'])
    for x in range(A.shape[1]):
        c = hm[:, x]
        if c.sum() < max(minr, L + 2): continue
        y = h[c, x] - h[c, x].mean(); a = np.correlate(y, y, 'full')[len(y) - 1:len(y) - 1 + L]
        if a[0] > 0: ac += a / a[0]; n += 1
    ac /= max(n, 1); lo = max(2, int(G['min_lag_px'] * A.shape[0] / G['ref_h']))
    pk = [l for l in range(lo, L - 1) if ac[l] > ac[l - 1] and ac[l] >= ac[l + 1] and ac[l] > G['ac_min']]
    v = h[hm]
    return dict(period=(pk[0] * G['ref_h'] / A.shape[0]) if pk else float('nan'), std=float(v.std()) if v.size else float('nan'),
                mean=float(A[hm].mean()) if v.size else float('nan'), cols=n)


def masks(v, d, G, shape=None):
    M = idmap(d, v, 'mat'); m = np.vectorize(lambda q: q.startswith(tuple(CFG['ribs']['classes'])))(M)
    c = G['views'][v]['model_cols']; m[:, :c[0]] = False; m[:, c[1]:] = False
    return m


def check(base_dir, cand_dir, photo_dir, extra=()):
    from PIL import Image
    G = CFG['gates']; rows = []; dirs = dict([('base', base_dir), ('cand', cand_dir)] + list(extra))
    for v, V in G['views'].items():
        shp = lum(Path(base_dir) / f'{v}-tex.png').shape
        P = np.asarray(Image.open(Path(photo_dir) / V['photo']).convert('L').resize((shp[1], shp[0]), Image.LANCZOS)).astype(float)
        pm = np.zeros(shp, bool); b = V['photo_box']; pm[b[1]:b[3], b[0]:b[2]] = True
        for scale in ('native', 'whole'):
            f = (lambda a: a) if scale == 'native' else whole; fm = (lambda a: a) if scale == 'native' else (lambda a: whole(a, True) >= 0.99)
            ps = ribstats(f(P), fm(pm), G)
            for t, d in dirs.items():
                s = ribstats(f(lum(Path(d) / f'{v}-tex.png')), fm(masks(v, d, G)), G)
                tag = f'[{t}] {v} {scale}'
                rows.append((f'{tag} rib period px (native-equivalent) within ±{G["period_tol"]:.0%} of photo {ps["period"]:.1f}',
                             f'{s["period"]:.1f} ({s["cols"]} cols)', abs(s['period'] - ps['period']) <= G['period_tol'] * ps['period']))
                rows.append((f'{tag} rib contrast (std) {G["std_ratio"][0]}..{G["std_ratio"][1]} x photo {ps["std"]:.2f}',
                             f'{s["std"]:.2f} ({s["std"] / ps["std"]:.2f}x)', G['std_ratio'][0] <= s['std'] / ps['std'] <= G['std_ratio'][1]))
                if scale == 'native':
                    rows.append((f'{tag} indicator tone (mean L) within ±{G["tone_tol"]} of photo {ps["mean"]:.1f}',
                                 f'{s["mean"]:.1f}', abs(s['mean'] - ps['mean']) <= G['tone_tol']))
    for t, d in dirs.items():
        if t == 'base': continue
        for v in ('photo-front', 'green-side', 'silver-front-left', 'photo-side'):
            if not (Path(d) / f'{v}-obj.png').exists(): continue
            ob, oc = idmap(base_dir, v, 'obj'), idmap(d, v, 'obj'); na = int((ob != oc).sum())
            rows.append((f'[{t}] {v} outline: object-ID pixels changed', str(na), na == 0))
    return rows


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'hash':
        print('HASH indicator', indicator_hash(), flush=True)
    elif a[0] == 'render':
        cmd_render(a[1], a[2].split(','), (a[3] if len(a) > 3 else 'tex,obj,mat').split(','))
    elif a[0] == 'sig':
        cmd_sig(a[1])
    elif a[0] in ('compare', 'check'):
        rows = compare(a[1], a[2]) if a[0] == 'compare' else check(a[1], a[2], a[3], [tuple(x.split('=', 1)) for x in a[4:]])
        for nme, v, k in rows:
            print('GATE', 'PASS' if k else 'FAIL', nme, '|', v)
        sys.exit(0 if all(k for nme, _, k in rows if a[0] == 'compare' or nme.startswith('[cand]')) else 3)
    else:
        sys.exit(__doc__)
