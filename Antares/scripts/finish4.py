"""R65 cycle 2 packet B finish (RULING c2 §1 Packet B, rows B1-B5): material changes only, no vertex moves.

Every selection is by object and position after the last geometry step, never by vertex index. Numbers are in
agents/ref/finish4.json.
- B1 headlamp glass. The outward lens faces of `headlamp` (normal -x, the 'lens field' set) split by (|y|, z) into three
  flat glass tones: a bright rim ring within 0.5 mm of the lens outline, a darker reflector bowl where the
  photo-front unwrap shows the round inboard bowl, and clear glass elsewhere. The indicator's rib materials get an
  amber-clear tint of their rib image, so the ribs stay colour bands.
- B2 arch lips. Every paint face of the `arch_lip_*` rolls goes to 'Matte lip': the same green, byte-identical, as a
  paint2 material with reflection gain 0 (flat, no bright ring). The gate counts bright-ring pixels on lip and body
  faces only (gates.B2.count_on); chrome strips and backdrop inside the annulus are not the ring.
- B3 shut lines. The groove faces (`shut_gap`, `shut_arch`, `shut_bonnet` and the door-shut walls of `body`) go from
  black to 'Shut tone', the paint green at CIELAB L* x 0.6. The printed groove is unchanged. The env
  FINISH4_SHUT_LSTAR overrides the scale (1.0 = groove in body colour, the guard's control). The gates add an INFO row
  (line darkness vs the photo at stations A/B/C), reported but not ruled.
- B4 valance and chin. Paint faces whose centre lies at x -75..-56, z <= 11 would go to 'Matte satin': the same green
  with half the paint2 reflection. WITHDRAWN (finish4.json valance.apply false, fallback 3): Step 178 already passes the
  row and satin moved the valance away from the photo; the gate still prints both numbers.
- B5 exhaust tip. The `exhaust`'s Alloy faces become 'Tip bright' (bright metal).

'Matte lip' and 'Matte satin' carry the custom property `paint2_gain`; paint2.py gives them their own gloss image
(green + gain x (studio - green)) and the same normal UVs, and counts them as paint in its masks. Run after every
geometry step (after exhaustplace, wheelform, mirrorform) and before paint2:

    Blender -b IN.blend  --python-exit-code 1 -P finish4.py -- build OUT.blend
    Blender -b X.blend   --python-exit-code 1 -P finish4.py -- masks DIR TAG    # zone masks + shut stations (from the candidate)
    Blender -b X.blend   --python-exit-code 1 -P paint2.py  -- shots DIR TAG photo-front photo-side photo-rear-left-2 photo-rear-left-refined
    ANTARES_PHOTOS=PHOTODIR python3 finish4.py gates DIR CTAG BASEDIR BTAG MASKDIR MTAG   # rows B1-B5, candidate and base

The base (Step 178) must fail every ruled row. The masks of the candidate are applied to both renders (the geometry is
the same). B6 (corner fold, bumperform.py) was dropped after two failed attempts and is not in this script.
"""
import hashlib, json, os, sys
from pathlib import Path
import numpy as np
try:
    import bpy
except ImportError:
    bpy = None

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE.parents[0] / 'agents' / 'ref' / 'finish4.json').read_text())
CAMS = HERE.parents[0] / 'agents' / 'ref' / 'cameras'
PHOTOS = Path(os.environ.get('ANTARES_PHOTOS', HERE.parents[0] / 'agents' / 'ref' / 'photos'))   # the owner photographs (not in git)
KEYS = {'rim': (255, 0, 0), 'bowl': (0, 255, 0), 'glass': (0, 0, 255), 'lip': (255, 255, 0), 'shut': (0, 255, 255),
        'valance': (255, 0, 255), 'shelf': (255, 128, 0), 'tip': (128, 0, 255), 'body': (128, 128, 128)}
VIEWS = ('photo-front', 'photo-side', 'photo-rear-left-2', 'photo-rear-left-refined')


def arr(coll, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); coll.foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def srgb2lin(c):
    c = np.asarray(c, float) / 255; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin2srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def lab(rgb):
    c = srgb2lin(rgb); M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = M @ c / np.array([0.95047, 1.0, 1.08883]); f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def lab2srgb(L):
    fy = (L[0] + 16) / 116; fx = fy + L[1] / 500; fz = fy - L[2] / 200
    inv = lambda f: np.where(f ** 3 > 0.008856, f ** 3, (f - 16 / 116) / 7.787)
    xyz = np.array([inv(fx), inv(fy), inv(fz)]) * np.array([0.95047, 1.0, 1.08883])
    M = np.linalg.inv(np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]))
    return lin2srgb(M @ xyz) * 255


# ---------------------------------------------------------------- build
def geo_sig():
    out = {}
    for o in bpy.data.objects:
        h = hashlib.sha256(np.array(o.matrix_world).tobytes())
        if o.type == 'MESH':
            me = o.data
            for a in (arr(me.vertices, 'co', len(me.vertices), k=3), arr(me.loops, 'vertex_index', len(me.loops), np.int64),
                      arr(me.polygons, 'loop_start', len(me.polygons), np.int64)):
                h.update(a.tobytes())
        out[o.name] = h.hexdigest()
    return out


def full_sig(names):
    out = {}
    for n in names:
        o = bpy.data.objects[n]; me = o.data; h = hashlib.sha256(np.array(o.matrix_world).tobytes())
        for a in (arr(me.vertices, 'co', len(me.vertices), k=3), arr(me.polygons, 'material_index', len(me.polygons), np.int64)):
            h.update(a.tobytes())
        h.update(repr([s.name if s else None for s in me.materials]).encode()); out[n] = h.hexdigest()
    return out


def flat_mat(name, srgb=None, lin=None, rough=0.5, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    c = srgb2lin(srgb) if lin is None else np.asarray(lin, float)
    m.diffuse_color = (*[float(x) for x in c], 1.0); m.roughness = rough; m.metallic = metal
    m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = m.diffuse_color; b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def assign(o, sel, mat):
    me = o.data
    assert me.users == 1, f'{o.name}: shared mesh'
    assert all(s.link == 'DATA' for s in o.material_slots), f'{o.name}: object-linked slot'
    if not sel.any():
        return 0
    names = [s.name if s else None for s in me.materials]
    if mat.name not in names:
        me.materials.append(mat); names.append(mat.name)
    mi = arr(me.polygons, 'material_index', len(me.polygons), np.int64); mi[sel] = names.index(mat.name)
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
    return int(sel.sum())


def faces(o):
    me = o.data; n = len(me.polygons); M = np.array(o.matrix_world)
    c = arr(me.polygons, 'center', n, k=3) @ M[:3, :3].T + M[:3, 3]
    nn = arr(me.polygons, 'normal', n, k=3) @ np.linalg.inv(M[:3, :3])
    nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
    mi = arr(me.polygons, 'material_index', n, np.int64)
    names = np.array([s.name if s else '' for s in me.materials] + [''])
    return c, nn, names[np.minimum(mi, len(names) - 1)]


def _morph(m, it, grow):
    for _ in range(it):
        p = np.pad(m, 1, constant_values=not grow)
        nb = [p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]
        m = np.logical_or.reduce(nb) if grow else np.logical_and.reduce(nb)
    return m


def lens_zones(c, sel):
    """rim / bowl / glass labels for the selected lens faces from (|y|, z): a 0.05 mm occupancy grid of the face centres,
    closed, its outline cells, and each face's distance to the nearest outline cell."""
    L = CFG['lens']; g = L['grid_mm']; P = np.c_[np.abs(c[sel, 1]), c[sel, 2]]
    lo = P.min(0) - 1.0; ij = np.floor((P - lo) / g).astype(int); shp = ij.max(0) + 22
    occ = np.zeros(shp, bool); occ[ij[:, 0], ij[:, 1]] = True
    occ = _morph(_morph(occ, 4, True), 4, False)
    edge = occ & ~_morph(occ, 1, False)
    E = (np.argwhere(edge) + 0.5) * g + lo
    d = np.empty(len(P))
    for k in range(0, len(P), 4000):
        d[k:k + 4000] = np.sqrt(((P[k:k + 4000, None, :] - E[None]) ** 2).sum(-1)).min(1)
    b = L['bowl']; inb = ((P[:, 0] - b['y']) / b['ry']) ** 2 + ((P[:, 1] - b['z']) / b['rz']) ** 2 <= 1
    lab_ = np.where(d <= L['rim_mm'], 'rim', np.where(inb, 'bowl', 'glass'))
    return lab_


def tinted_image(img, tint, name):
    im = bpy.data.images.get(name)
    if im:
        bpy.data.images.remove(im)
    w, h = img.size; ch = img.channels
    px = np.empty(w * h * ch, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, ch)
    t = np.asarray(tint, float) / 255
    if img.colorspace_settings.name == 'sRGB':
        px[:, :3] = lin2srgb(srgb2lin(px[:, :3] * 255) * srgb2lin(np.array(tint)))
    else:
        px[:, :3] = px[:, :3] * srgb2lin(np.array(tint))
    del t
    im = bpy.data.images.new(name, w, h, alpha=ch == 4, float_buffer=img.is_float)
    im.colorspace_settings.name = img.colorspace_settings.name
    im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    return im


def build(out):
    D = bpy.data; src = Path(D.filepath); sha = hashlib.sha256(src.read_bytes()).hexdigest()
    matte = D.materials[CFG['paint_material']]; base = tuple(matte.diffuse_color)
    g0 = geo_sig(); prot = [o.name for o in D.objects if o.type == 'MESH' and (o.name.startswith('tail_lamp') or o.name.startswith('plate'))]
    p0 = full_sig(prot)
    rep = {}

    def paint_mat(name, gain, rough):
        m = matte.copy() if D.materials.get(name) is None else D.materials[name]
        m.name = name; m.diffuse_color = base; m.roughness = rough; m['paint2_gain'] = float(gain)
        if m.node_tree:      # the copy starts without Matte's gloss nodes; paint2 rebuilds them for this material
            for nn in ('paintgloss', 'paintgloss uv'):
                if m.node_tree.nodes.get(nn):
                    m.node_tree.nodes.remove(m.node_tree.nodes[nn])
            b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            b.inputs['Base Color'].default_value = base; b.inputs['Roughness'].default_value = rough
        return m

    # B2 arch lips
    C = CFG['lip']; lip = paint_mat(C['material'], C['paint2_gain'], C['roughness']); n = 0
    for on in C['objects']:
        o = D.objects[on]; c, nn, mn = faces(o); n += assign(o, mn == matte.name, lip)
    rep['B2 lip faces'] = n
    # B4 valance and chin
    C = CFG['valance']; rep['B4 valance faces'] = {} if C.get('apply', True) else 'withdrawn (finish4.json valance.withdrawn)'
    sat = paint_mat(C['material'], C['paint2_gain'], matte.roughness) if C.get('apply', True) else None
    for o in D.objects if sat else ():
        if o.type != 'MESH' or matte.name not in [s.name for s in o.data.materials if s]:
            continue
        c, nn, mn = faces(o)
        sel = (mn == matte.name) & (c[:, 0] >= C['x'][0]) & (c[:, 0] <= C['x'][1]) & (c[:, 2] <= C['zmax'])
        k = assign(o, sel, sat)
        if k:
            rep['B4 valance faces'][o.name] = k
    # B3 shut tone
    C = CFG['shut']; L0 = lab(lin2srgb(np.array(base[:3])) * 255); L1 = L0.copy()
    L1[0] *= float(os.environ.get('FINISH4_SHUT_LSTAR', C['lstar_scale']))     # 1.0 = the guard's control (groove = body colour)
    tone = flat_mat(C['material'], srgb=np.round(lab2srgb(L1)), rough=C['roughness'])
    rep['B3 tone'] = dict(body_Lab=L0.round(2).tolist(), tone_Lab=L1.round(2).tolist(), tone_srgb=np.round(lab2srgb(L1)).tolist())
    n = {}
    for on in C['objects']:
        o = D.objects[on]; n[on] = assign(o, np.ones(len(o.data.polygons), bool), tone)
    o = D.objects['body']; c, nn, mn = faces(o); n['body'] = assign(o, np.isin(mn, C['body_materials']), tone)
    rep['B3 groove faces'] = n
    # B5 exhaust tip
    C = CFG['exhaust']; tip = flat_mat(C['material'], srgb=C['srgb'], rough=C['roughness'], metal=C['metallic'])
    o = D.objects[C['object']]; c, nn, mn = faces(o); rep['B5 tip faces'] = assign(o, mn == C['from'], tip)
    # B1 lens zones
    C = CFG['lens']; o = D.objects[C['object']]; c, nn, mn = faces(o)
    front = np.char.find(mn.astype(str), C['front_tag']) >= 0
    z = lens_zones(c, front); rep['B1 lens faces'] = {}
    for k, (nm, rgb) in zip(('rim', 'bowl', 'glass'), C['materials'].items()):
        m = flat_mat(nm, srgb=rgb, rough=0.3); sel = np.zeros(len(c), bool); sel[np.where(front)[0][z == k]] = True
        rep['B1 lens faces'][k] = assign(o, sel, m)
    C = CFG['indicator']; o = D.objects[C['object']]; me = o.data
    for i, s in enumerate(me.materials):
        if s and s.name in C['materials']:
            m2 = s.copy(); m2.name = s.name + ' amber'
            tex = next(n for n in m2.node_tree.nodes if n.type == 'TEX_IMAGE')
            tex.image = tinted_image(tex.image, C['tint_srgb'], tex.image.name + ' amber'); me.materials[i] = m2
    rep['B1 indicator'] = [s.name for s in me.materials if s and s.name.endswith(' amber')]
    # checks: no vertex moved, Matte colour byte-identical, tail lamps / plates unchanged
    g1 = geo_sig(); moved = sorted(k for k in g0 if g0[k] != g1.get(k))
    assert not moved, f'geometry changed: {moved[:5]}'
    assert tuple(matte.diffuse_color) == base and tuple(lip.diffuse_color) == base and (sat is None or tuple(sat.diffuse_color) == base)
    p1 = full_sig(prot); assert p0 == p1, 'tail lamp / plate changed'
    rep.update(base_sha256=sha, matte_linear=list(base), geometry='unchanged', protected=len(prot))
    print('FINISH4', json.dumps(rep), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)


# ---------------------------------------------------------------- masks (from the candidate)
def camera(name):
    j = json.loads((CAMS / f'{name}.json').read_text()); S = bpy.context.scene
    cd = bpy.data.cameras.new('f4_' + name); co = bpy.data.objects.new('f4_' + name, cd); S.collection.objects.link(co)
    cd.type = j.get('type', 'PERSP'); cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36
    cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'; cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0
    cd.clip_start = 10; cd.clip_end = 3000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']


def cmd_masks(outdir, tag):
    D = bpy.data; S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    # shut stations: the ribbon's centre on the -y side (seen by photo-side), every 0.5 mm in z
    o = D.objects['shut_gap']; P = arr(o.data.vertices, 'co', len(o.data.vertices), k=3); M = np.array(o.matrix_world)
    P = P @ M[:3, :3].T + M[:3, 3]; Sd = P[P[:, 1] < -24]; st = []
    for z in np.arange(11.0, 28.01, 0.5):
        s = Sd[np.abs(Sd[:, 2] - z) < 0.25]; xs = np.sort(s[:, 0]); cl = []
        for x in xs:
            (cl[-1].append(x) if cl and x - cl[-1][-1] < 1.0 else cl.append([x]))
        for c in cl:
            k = 'A' if -40 < np.mean(c) < -25 else 'B' if -2 < np.mean(c) < 8 else 'C' if 25 < np.mean(c) < 40 else None
            if k:
                st.append([k, float(np.mean(c)), float(s[np.isin(s[:, 0], c), 1].min()), float(z)])
    hub = {}
    for on in ('rim_F', 'rim_R'):
        bb = np.array([D.objects[on].matrix_world @ __import__('mathutils').Vector(v) for v in D.objects[on].bound_box])
        hub[on] = [float((bb[:, 0].min() + bb[:, 0].max()) / 2), float((bb[:, 2].min() + bb[:, 2].max()) / 2)]
    Path(f'{outdir}/{tag}_stations.json').write_text(json.dumps(dict(shuts=st, hubs=hub)))
    K = {k: D.materials.new('f4 mask ' + k) for k in KEYS}
    for k, m in K.items():
        m.diffuse_color = (*srgb2lin(KEYS[k]), 1)       # the render shows these sRGB values
    black = D.materials.new('f4 mask black'); black.diffuse_color = (0, 0, 0, 1)
    zone = {'Lens rim': 'rim', 'Lens bowl': 'bowl', 'Lens glass': 'glass', CFG['lip']['material']: 'lip',
            CFG['shut']['material']: 'shut', CFG['valance']['material']: 'valance', CFG['exhaust']['material']: 'tip'}
    for o in D.objects:
        if o.type != 'MESH':
            continue
        me = o.data; c, nn, mn = faces(o); names = [s.name if s else '' for s in me.materials]
        new = np.zeros(len(mn), np.int64); key = np.full(len(mn), 'black', dtype=object)
        for nm, k in zone.items():
            key[mn == nm] = k
        if o.name == 'body':
            key[mn == CFG['paint_material']] = 'body'
        V = CFG['valance']      # the ruled box by position, whatever its material (B4 may be withdrawn)
        paint = np.isin(mn, [CFG['paint_material'], V['material']])
        key[paint & (c[:, 0] >= V['x'][0]) & (c[:, 0] <= V['x'][1]) & (c[:, 2] <= V['zmax'])] = 'valance'
        if o.name == 'bumper_front_skin':
            key[(mn == CFG['paint_material']) & (nn[:, 2] > 0.5)] = 'shelf'
        base = len(names)
        allk = ['black'] + list(KEYS)
        for k in allk:
            me.materials.append(black if k == 'black' else K[k])
        for j, k in enumerate(allk):
            new[key == k] = base + j
        me.polygons.foreach_set('material_index', new.astype(np.int32)); me.update()
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False; S.display.render_aa = 'OFF'
    sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0)
    S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    for v in VIEWS:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_f4mask.png'; bpy.ops.render.render(write_still=True)
        print('MASK', tag, v, flush=True)


# ---------------------------------------------------------------- gates (plain python)
def _img(p):
    from PIL import Image
    return np.asarray(Image.open(p).convert('RGB')).astype(float)


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def cam(v):
    return json.loads((CAMS / f'{v}.json').read_text())


def project(v, P):
    j = cam(v); w, x, y, z = j['rotation_quat_wxyz']
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    c = (np.atleast_2d(np.asarray(P, float)) - np.array(j['location'])) @ R
    W, H = j['width'], j['height']; f = j['lens_mm'] / (j.get('sensor_width_mm') or 36) * W
    return np.c_[W / 2 + f * c[:, 0] / -c[:, 2] - (j.get('shift_x') or 0) * W, H / 2 - f * c[:, 1] / -c[:, 2] + (j.get('shift_y') or 0) * W]


def zmask(md, mt, v, k, erode=1):
    from scipy import ndimage as nd
    m = _img(f'{md}/{mt}_{v}_f4mask.png'); z = np.all(np.abs(m - KEYS[k]) < 8, axis=2)
    return nd.binary_erosion(z, iterations=erode) if erode else z


def dark_run(row, c, thr):
    d = row < thr; idx = np.where(d)[0]
    if not len(idx):
        return 0
    k = idx[np.argmin(np.abs(idx - c))]
    if abs(k - c) > 4:
        return 0
    a = b = k
    while a - 1 >= 0 and d[a - 1]:
        a -= 1
    while b + 1 < len(d) and d[b + 1]:
        b += 1
    return b - a + 1


def deficit(row):
    """darkness of a line across a 29 px window: the sum of (flank level - L) over its pixels, flank = median of the outer 6 px each side"""
    f = np.median(np.r_[row[:6], row[-6:]])
    return float(np.clip(f - row[6:-6], 0, None).sum())


def rows_for(d, t, md, mt):
    from PIL import Image, ImageDraw
    G = CFG['gates']; out = []
    # B1
    v = G['B1']['view']; im = lum(_img(f'{d}/{t}_{v}.png')); ph = lum(_img(PHOTOS / cam(v)['image']))
    z = {k: zmask(md, mt, v, k) for k in ('rim', 'bowl', 'glass')}; mz = {k: float(im[m].mean()) for k, m in z.items()}
    pb = float(ph[z['bowl']].mean()); sd = float(np.std(list(mz.values())))
    ok = mz['rim'] - mz['bowl'] >= G['B1']['bowl_below_rim'] and abs(mz['bowl'] - pb) <= G['B1']['bowl_vs_photo'] and sd >= G['B1']['zone_std_min']
    out.append(('B1 headlamp zones (photo-front)', f'rim {mz["rim"]:.0f} bowl {mz["bowl"]:.0f} glass {mz["glass"]:.0f}; rim-bowl {mz["rim"] - mz["bowl"]:.0f} (>= 15), '
                f'bowl vs photo {pb:.0f}: {mz["bowl"] - pb:+.0f} (|.| <= 15), zone std {sd:.1f} (>= 10); px {[int(m.sum()) for m in z.values()]}', ok))
    # B2
    v = G['B2']['view']; im = lum(_img(f'{d}/{t}_{v}.png')); S = json.loads(Path(f'{md}/{mt}_stations.json').read_text())
    body = zmask(md, mt, v, 'body', 2); p95 = float(np.percentile(im[body], 95))
    ann = Image.new('L', im.shape[::-1], 0); dr = ImageDraw.Draw(ann); r0, r1 = G['B2']['r_mm']; a = np.radians(np.linspace(0, 180, 91))
    for on, (hx, hz) in S['hubs'].items():
        y = -27.4
        outer = project(v, np.c_[hx + r1 * np.cos(a), np.full(len(a), y), hz + r1 * np.sin(a)])
        inner = project(v, np.c_[hx + r0 * np.cos(a[::-1]), np.full(len(a), y), hz + r0 * np.sin(a[::-1])])
        dr.polygon([tuple(p) for p in np.r_[outer, inner]], fill=255)
    ann = np.asarray(ann) > 0; on = np.logical_or.reduce([zmask(md, mt, v, k, 0) for k in G['B2']['count_on']])
    cnt = int((im[ann & on] > p95).sum()); rest = int((im[ann & ~on] > p95).sum())
    out.append(('B2 arch-lip annulus pixels brighter than body p95 (photo-side)',
                f'{cnt} on {"/".join(G["B2"]["count_on"])} faces (body p95 {p95:.1f}; annulus {int((ann & on).sum())} px; '
                f'{rest} more on chrome strips/backdrop, not counted)', cnt))
    # B3
    v = G['B3']['view']; im = lum(_img(f'{d}/{t}_{v}.png')); ph = lum(_img(PHOTOS / cam(v)['image'])); thr = G['B3']['dark_L']
    res = {}
    for k, x, y, zz in S['shuts']:
        u, vv = np.round(project(v, [[x, y, zz]])[0]).astype(int)
        res.setdefault(k, []).append((dark_run(im[vv, u - 10:u + 11], 10, thr), dark_run(ph[vv, u - 10:u + 11], 10, thr),
                                      deficit(im[vv, u - 14:u + 15]), deficit(ph[vv, u - 14:u + 15])))
    worst = 0; weak = 9.0; txt = []; txt2 = []
    for k in sorted(res):
        a_ = np.array(res[k], float); r = a_[:, 0].mean() / max(a_[:, 1].mean(), 1e-6); worst = max(worst, r)
        q = a_[:, 2].mean() / max(a_[:, 3].mean(), 1e-6); weak = min(weak, q)
        txt.append(f'{k} {a_[:, 0].mean():.2f}/{a_[:, 1].mean():.2f} px = {r:.2f}x')
        txt2.append(f'{k} {a_[:, 2].mean():.0f}/{a_[:, 3].mean():.0f} = {q:.2f}x')
    out.append(('B3 door-shut dark (L < 20) width vs photo (photo-side)', '; '.join(txt) + f'; worst {worst:.2f}x (<= {G["B3"]["max_x_photo"]})', worst <= G['B3']['max_x_photo']))
    out.append(('B3 INFO how strongly the shut line reads (line darkness = sum of L below the flanks, vs photo)',
                '; '.join(txt2) + f'; weakest {weak:.2f}x', True))
    # B4
    v = G['B4']['view']; im = lum(_img(f'{d}/{t}_{v}.png'))
    va, sh = zmask(md, mt, v, 'valance', 2), zmask(md, mt, v, 'shelf', 2)
    pv, ps = float(np.percentile(im[va], 95)), float(np.percentile(im[sh], 95))
    ph = lum(_img(PHOTOS / cam(v)['image'])); qv, qs = float(np.percentile(ph[va], 95)), float(np.percentile(ph[sh], 95))
    out.append(('B4 valance p95 vs bumper shelf p95 (photo-front)', f'valance {pv:.0f}, shelf {ps:.0f}: {ps - pv:+.0f} below (>= 30); '
                f'photo {qv:.0f}/{qs:.0f}: {qs - qv:+.0f} below; px {int(va.sum())}/{int(sh.sum())}', ps - pv >= G['B4']['below_shelf']))
    # B5
    for v in G['B5']['views']:
        im = lum(_img(f'{d}/{t}_{v}.png')); tp = zmask(md, mt, v, 'tip', 1); mL = float(im[tp].mean())
        out.append((f'B5 exhaust tip mean L ({v})', f'{mL:.0f} (>= 150), {int(tp.sum())} px', mL >= G['B5']['mean_L_min']))
    return out


def cmd_gates(d, t, bd, bt, md, mt):
    C, B = rows_for(d, t, md, mt), rows_for(bd, bt, md, mt); bad = 0
    for (n, vc, okc), (_, vb, okb) in zip(C, B):
        if n.startswith('B2'):
            frac = okc / max(okb, 1); okc = frac <= CFG['gates']['B2']['max_frac_of_base']; okb = False
            vc = f'{vc} = {frac * 100:.1f} % of base (<= 10 %)'
        if n.startswith('B4') and not CFG['valance'].get('apply', True):
            print(f'WITHDRAWN  {n}: {vc}\n   Step 178 {bt}: {vb}  (the control passes too: no gate claim, fallback 3)')
            continue
        if 'INFO' in n:         # reported, not a ruled gate
            print(f'INFO  {n}: {vc}\n   base {bt}: {vb}')
            continue
        print(f'{"PASS" if okc else "FAIL"}  {n}: {vc}')
        print(f'   control {bt}: {"PASS" if okb else "FAIL (as it must)"}  {vb}')
        bad += (not okc) + bool(okb)
    print('ALL ROWS PASS, ALL CONTROLS FAIL' if not bad else f'{bad} problem(s)')
    return 1 if bad else 0


def main(argv):
    if argv[0] == 'build':
        build(argv[1])
    elif argv[0] == 'masks':
        cmd_masks(argv[1], argv[2])
    elif argv[0] == 'gates':
        sys.exit(cmd_gates(*argv[1:7]))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    if bpy is not None and '--' in sys.argv:
        main(sys.argv[sys.argv.index('--') + 1:])
    elif bpy is None:
        main(sys.argv[1:])
