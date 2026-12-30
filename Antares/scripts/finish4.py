"""R65 cycle 2 packet B finish (RULING c2 §1 Packet B, rows B1-B5): material changes only, no vertex moves.

Every selection is by object and position after the last geometry step, never by vertex index. Numbers are in
agents/ref/finish4.json.
- B1 headlamp glass. The outward lens faces of `headlamp` (normal -x, the 'lens field' set) take one material, 'Lens
  finish', whose image (through the existing UV map `opticfield`) is computed per texel, not per face: a thin bright rim
  within rim_mm (0.10) of the lens outline, the round inboard reflector bowl (an ellipse at the photo's place) and clear
  glass, blended by smoothsteps on the texel's distance to the outline and to the ellipse, so the zone edges are smooth
  curves that do not follow the face strips. The indicator's two rib materials get ' clear' copies whose rib image is
  the neutral grey of each pixel's own luminance (clear/white ribs, no tint; each shared image is converted once).
- B2 arch lips. Every paint face of the `arch_lip_*` rolls goes to 'Matte lip': the same green, byte-identical, as a
  paint2 material with reflection gain 0 (flat, no bright ring). The gate counts bright-ring pixels on lip and body
  faces only (gates.B2.count_on); chrome strips and backdrop inside the annulus are not the ring.
- B3 shut lines. The groove faces (`shut_gap`, `shut_arch`, `shut_bonnet` and the door-shut walls of `body`) go from
  black to a metallic tone of the body green (linear green x k, metallic 1, roughness 1). k is set per shut by face-centre
  x on `shut_gap` and `body` (shut.zones): 'Shut tone' k 1.5 for shut A and every other line, 'Shut tone B' k 0.4 for
  the door-to-door shut, 'Shut tone C' k 3.5 for the rear door's rear shut, because at any one tone the model's C line
  reads ~2.4x its B line against the photo. The printed groove is unchanged. The env FINISH4_SHUT_K='kdef,kB,kC'
  overrides the three k for sweeps and controls. Gate: line darkness 0.8-1.25x the photo's at stations A/B/C.
- B4 valance and chin. Paint faces whose centre lies at x -75..-56, z <= 11 would go to 'Matte satin': the same green
  with half the paint2 reflection. WITHDRAWN (finish4.json valance.apply false, fallback 3): Step 178 already passes the
  row and satin moved the valance away from the photo; the gate still prints both numbers.
- B5 exhaust tip. The `exhaust`'s Alloy faces become 'Tip bright' (bright metal).

'Matte lip' and 'Matte satin' carry the custom property `paint2_gain`; paint2.py gives them their own gloss image
(green + gain x (studio - green)) and the same normal UVs, and counts them as paint in its masks. Run after every
geometry step (after exhaustplace, wheelform, mirrorform) and before paint2:

    Blender -b IN.blend  --python-exit-code 1 -P finish4.py -- build OUT.blend
    Blender -b X.blend   --python-exit-code 1 -P finish4.py -- masks DIR TAG    # zone masks + stations (from the candidate)
    Blender -b X.blend   --python-exit-code 1 -P paint2.py  -- shots DIR TAG photo-front photo-side photo-rear-left-2 photo-rear-left-refined
    Blender -b X.blend   --python-exit-code 1 -P finish4.py -- zoom DIR TAG     # photo-front at x1.5: beauty + albedo (B1 rim, staircase)
    ANTARES_PHOTOS=PHOTODIR python3 finish4.py gates DIR CTAG BASEDIR BTAG MASKDIR MTAG [PREVDIR PTAG]

Controls: BASE = Step 178, PREV = an earlier candidate (faf4dc0); each ruled row names the control(s) that must fail it
(B1 rim width, staircase and indicator, and B3 darkness also against faf4dc0); the others print as references. The
masks of the candidate are applied to every render (the geometry is the same). The B1 staircase gate is measured on the
albedo zoom (the lens flutes' shading adds ~1 px of noise to the beauty, which is printed too). B6 (corner fold,
bumperform.py) was dropped after two failed attempts and is not in this script.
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
        'valance': (255, 0, 255), 'shelf': (255, 128, 0), 'tip': (128, 0, 255), 'body': (128, 128, 128), 'ind': (255, 255, 255)}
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


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def lens_outline(o, front):
    """The lens outline in (|y|, z): the front lens faces rasterised at raster_mm (fan triangles, barycentric samples),
    closed and filled row/column-wise; returns a KD tree of the outline cells and an inside test."""
    from mathutils import kdtree
    me = o.data; L = CFG['lens']; g = L['raster_mm']; M = np.array(o.matrix_world)
    P = arr(me.vertices, 'co', len(me.vertices), k=3) @ M[:3, :3].T + M[:3, 3]; Q = np.c_[np.abs(P[:, 1]), P[:, 2]]
    lv = arr(me.loops, 'vertex_index', len(me.loops), np.int64)
    ls = arr(me.polygons, 'loop_start', len(me.polygons), np.int64); lt = arr(me.polygons, 'loop_total', len(me.polygons), np.int64)
    idx = np.where(front)[0]; tris = []
    for n in np.unique(lt[idx]):
        f = idx[lt[idx] == n]; v = lv[ls[f][:, None] + np.arange(n)[None]]
        for k in range(1, n - 1):
            tris.append(np.stack([Q[v[:, 0]], Q[v[:, k]], Q[v[:, k + 1]]], 1))
    T = np.concatenate(tris); lo = T.reshape(-1, 2).min(0) - 0.1; shp = np.ceil((T.reshape(-1, 2).max(0) + 0.1 - lo) / g).astype(int)
    occ = np.zeros(shp, bool); emax = np.max([np.linalg.norm(T[:, a] - T[:, b], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 0)
    ns = np.clip(np.ceil(emax / (0.7 * g)).astype(int), 1, 60)
    for n in np.unique(ns):
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); keep = (i + j) <= n
        w = np.c_[i[keep], j[keep], n - i[keep] - j[keep]] / n; Tn = T[ns == n]
        pts = np.einsum('mk,tkd->tmd', w, Tn).reshape(-1, 2); c = np.floor((pts - lo) / g).astype(int)
        occ[c[:, 0], c[:, 1]] = True
    occ = _morph(_morph(occ, 3, True), 3, False)
    rows = occ.any(1); cols = occ.any(0); fill = np.zeros_like(occ)
    for a in np.where(rows)[0]:
        w = np.where(occ[a])[0]; fill[a, w[0]:w[-1] + 1] = True
    fc = np.zeros_like(occ)
    for b in np.where(cols)[0]:
        w = np.where(occ[:, b])[0]; fc[w[0]:w[-1] + 1, b] = True
    occ = fill & fc
    edge = occ & ~_morph(occ, 1, False); E = (np.argwhere(edge) + 0.5) * g + lo
    kd = kdtree.KDTree(len(E))
    for i, e in enumerate(E):
        kd.insert((float(e[0]), float(e[1]), 0.0), i)
    kd.balance()

    def inside(U, Z):
        c = np.floor((np.c_[U, Z] - lo) / g).astype(int); ok = (c >= 0).all(1) & (c < shp).all(1)
        r = np.zeros(len(U), bool); r[ok] = occ[c[ok, 0], c[ok, 1]]; return r

    def sdist(U, Z):
        d = np.array([kd.find((float(u), float(z), 0.0))[2] for u, z in zip(U, Z)])
        return np.where(inside(U, Z), d, -d)
    return sdist


def bowl_sd(U, Z):
    b = CFG['lens']['bowl']; dy, dz = (U - b['y']) / b['ry'], (Z - b['z']) / b['rz']; e = np.hypot(dy, dz)
    gr = np.hypot(dy / b['ry'], dz / b['rz']) / np.maximum(e, 1e-9)
    return (e - 1) / np.maximum(gr, 1e-9)        # first-order signed distance to the ellipse, mm (inside < 0)


def lens_grid(o, front):
    """The `opticfield` texel grid (opticfield.json) with the outline distance d (inside > 0) and the bowl distance sd."""
    OF = json.loads((HERE.parents[0] / 'agents' / 'ref' / 'opticfield.json').read_text()); t = OF['texel_mm']
    u0, u1 = OF['bbox']['u']; z0, z1 = OF['bbox']['z']
    W = int(np.ceil((u1 - u0) / t)) + 2; Hh = int(np.ceil((z1 - z0) / t)) + 2
    U, Z = np.meshgrid(u0 - t + (np.arange(W) + 0.5) * t, z0 - t + (np.arange(Hh) + 0.5) * t)
    sdist = lens_outline(o, front); d = sdist(U.ravel(), Z.ravel()).reshape(U.shape)
    return OF, W, Hh, U, Z, d, bowl_sd(U, Z), sdist


def lens_weights(d, sd):
    L = CFG['lens']; r, sr, sb = L['rim_mm'], L['rim_soft_mm'], L['bowl_soft_mm']
    wr = 1 - smoothstep(r - sr, r + sr, d); wb = 1 - smoothstep(-sb, sb, sd)
    return wr, wb


def neutral_image(img, name):
    """The image with every pixel set to the neutral grey of its own luminance (linear light)."""
    im = bpy.data.images.get(name)
    if im:
        bpy.data.images.remove(im)
    w, h = img.size; ch = img.channels
    px = np.empty(w * h * ch, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, ch)
    s = img.colorspace_settings.name == 'sRGB'; lin = srgb2lin(px[:, :3] * 255) if s else px[:, :3]
    Y = lin @ np.array([0.2126, 0.7152, 0.0722]); px[:, :3] = (lin2srgb(Y) if s else Y)[:, None]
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
    C = CFG['shut']; ks = os.environ.get('FINISH4_SHUT_K')        # 'kdef,kB,kC': sweeps and controls
    ks = [float(k) for k in ks.split(',')] if ks else [C['k_default']] + [z['k'] for z in C['zones'].values()]
    g = np.array(base[:3]); tones = [flat_mat(C['material'], lin=np.minimum(g * ks[0], 1), rough=C['roughness'], metal=C['metallic'])]
    for (zk, Z), k in zip(C['zones'].items(), ks[1:]):
        tones.append(flat_mat(Z['material'], lin=np.minimum(g * k, 1), rough=C['roughness'], metal=C['metallic']))
    rep['B3 tone k'] = dict(zip(['default'] + list(C['zones']), ks)); n = {}
    for on in C['objects'] + ['body']:
        o = D.objects[on]; c, nn, mn = faces(o)
        sel = np.ones(len(c), bool) if on != 'body' else np.isin(mn, C['body_materials']); zone = np.zeros(len(c), int)
        for j, Z in enumerate(C['zones'].values(), 1):
            if on in C['zone_objects']:
                zone[(c[:, 0] >= Z['x'][0]) & (c[:, 0] <= Z['x'][1])] = j
        n[on] = [assign(o, sel & (zone == j), m) for j, m in enumerate(tones)]
    rep['B3 groove faces [default, ' + ', '.join(C['zones']) + ']'] = n
    # B5 exhaust tip
    C = CFG['exhaust']; tip = flat_mat(C['material'], srgb=C['srgb'], rough=C['roughness'], metal=C['metallic'])
    o = D.objects[C['object']]; c, nn, mn = faces(o); rep['B5 tip faces'] = assign(o, mn == C['from'], tip)
    # B1 lens zones
    C = CFG['lens']; o = D.objects[C['object']]; c, nn, mn = faces(o)
    front = np.char.find(mn.astype(str), C['front_tag']) >= 0
    OF, W, Hh, U, Z, d, sd, _ = lens_grid(o, front); wr, wb = lens_weights(d, sd)
    T = {k: srgb2lin(v) for k, v in C['tones'].items()}
    col = wr[..., None] * T['rim'] + (1 - wr[..., None]) * (wb[..., None] * T['bowl'] + (1 - wb[..., None]) * T['glass'])
    src = D.images[OF['image']]; K = src.size[1] // Hh; assert K * Hh == src.size[1] and src.size[0] == W, (src.size[:], W, Hh)
    px = np.tile(np.dstack([lin2srgb(col), np.ones_like(U)]), (K, 1, 1))        # every class tile the same
    im = D.images.get(C['image'])
    if im:
        D.images.remove(im)
    im = D.images.new(C['image'], W, K * Hh, alpha=False); im.colorspace_settings.name = 'sRGB'
    im.pixels.foreach_set(px.ravel().astype(np.float32)); im.update(); im.pack()
    m = flat_mat(C['material'], srgb=C['tones']['glass'], rough=0.3); nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = im; tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = OF['uv']; nt.links.new(uvn.outputs['UV'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'], next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']); nt.nodes.active = tex
    rep['B1 lens faces'] = assign(o, front, m)
    rep['B1 lens texels'] = dict(rim=int((wr > 0.5).sum()), bowl=int(((wr <= 0.5) & (wb > 0.5)).sum()), tiles=K, size=[W, K * Hh])
    C = CFG['indicator']; o = D.objects[C['object']]; me = o.data; made = {}
    for i, s in enumerate(me.materials):
        if s and s.name in C['materials']:
            m2 = s.copy(); m2.name = s.name + C['suffix']
            tex = next(n for n in m2.node_tree.nodes if n.type == 'TEX_IMAGE'); src = tex.image.name
            if src not in made:         # the two materials share one rib image: convert it once
                made[src] = neutral_image(tex.image, src + C['suffix'])
            tex.image = made[src]; me.materials[i] = m2
    rep['B1 indicator'] = {s.name: next(n.image.name for n in s.node_tree.nodes if n.type == 'TEX_IMAGE') for s in me.materials if s and s.name.endswith(C['suffix'])}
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
    # lens: the zone key image (rim / bowl / glass by the build's own weights) and the B1 stations on the lens surface
    L = CFG['lens']; o = D.objects[L['object']]; c, nn, mn = faces(o)
    front = (np.char.find(mn.astype(str), L['front_tag']) >= 0) | (mn == L['material']) | np.isin(mn, ['Lens rim', 'Lens bowl', 'Lens glass'])
    OF, W, Hh, U, Z, d, sd, sdist = lens_grid(o, front); wr, wb = lens_weights(d, sd)
    key = np.where(wr[..., None] > 0.5, KEYS['rim'], np.where(wb[..., None] > 0.5, KEYS['bowl'], KEYS['glass'])) / 255.0
    src = D.images[OF['image']]; K_ = src.size[1] // Hh
    keyim = D.images.new('f4 mask lens key', W, K_ * Hh, alpha=False)
    keyim.pixels.foreach_set(np.tile(np.dstack([key, np.ones_like(U)]), (K_, 1, 1)).ravel().astype(np.float32))
    from mathutils import Matrix, Vector
    Mi = Matrix(o.matrix_world).inverted(); Mw = Matrix(o.matrix_world)

    def surf(u, z, sgn):            # the lens surface point at (|y|, z): the first hit of a ray along +x
        hit, loc, nrm, fi = o.ray_cast(Mi @ Vector((-200.0, sgn * float(u), float(z))), (Mi.to_3x3() @ Vector((1.0, 0, 0))).normalized())
        assert hit, (u, z, sgn)
        return [float((Mw @ loc).x), sgn * float(u), float(z)]
    b = L['bowl']; bst = []; G1 = CFG['gates']['B1']
    for a in np.radians(np.arange(0, 360, G1['station_deg'])):
        u, z = b['y'] + b['ry'] * np.cos(a), b['z'] + b['rz'] * np.sin(a)
        if sdist([u], [z])[0] < L['rim_mm'] + G1['station_clear_mm']:
            continue
        n = np.array([np.cos(a) / b['ry'], np.sin(a) / b['rz']]); n /= np.linalg.norm(n); q = 0.1
        for sgn in (-1, 1):
            bst.append([sgn, float(np.degrees(a)), surf(u, z, sgn), surf(u + q * n[0], z + q * n[1], sgn)])
    rim = []        # the lens outline at the top and bottom edges, with a point 1 mm inward
    for u in np.arange(*G1['rim_u'], 0.25):
        col = d[:, np.argmin(np.abs(U[0] - u))]; j = np.where(col > 0)[0]
        if len(j):
            for edge, zt, inw in (('top', float(Z[j[-1], 0]) + OF['texel_mm'] / 2, -1.0), ('bottom', float(Z[j[0], 0]) - OF['texel_mm'] / 2, 1.0)):
                for sgn in (-1, 1):
                    rim.append([edge, sgn, float(u), surf(u, zt, sgn), surf(u, zt + inw, sgn)])
    Path(f'{outdir}/{tag}_stations.json').write_text(json.dumps(dict(shuts=st, hubs=hub, bowl=bst, rim=rim)))
    K = {k: D.materials.new('f4 mask ' + k) for k in KEYS}
    for k, m in K.items():
        m.diffuse_color = (*srgb2lin(KEYS[k]), 1)       # the render shows these sRGB values
    black = D.materials.new('f4 mask black'); black.diffuse_color = (0, 0, 0, 1)
    lensk = flat_mat('f4 mask lens', lin=(0, 0, 0)); nt = lensk.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = keyim; tex.interpolation = 'Closest'; tex.extension = 'EXTEND'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = OF['uv']; nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); nt.nodes.active = tex
    zone = {'Lens rim': 'rim', 'Lens bowl': 'bowl', 'Lens glass': 'glass', CFG['lip']['material']: 'lip',
            CFG['shut']['material']: 'shut', CFG['valance']['material']: 'valance', CFG['exhaust']['material']: 'tip'}
    zone.update({Z['material']: 'shut' for Z in CFG['shut']['zones'].values()})
    zone.update({m + CFG['indicator']['suffix']: 'ind' for m in CFG['indicator']['materials']})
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
        if o.name == L['object']:
            key[mn == L['material']] = 'lens'
        if o.name == CFG['indicator']['object']:
            key[np.isin(mn, CFG['indicator']['materials'])] = 'ind'     # Step 178 / faf4dc0 names (controls share these masks)
        base = len(names)
        allk = ['black', 'lens'] + list(KEYS)
        for k in allk:
            me.materials.append(black if k == 'black' else lensk if k == 'lens' else K[k])
        for j, k in enumerate(allk):
            new[key == k] = base + j
        me.polygons.foreach_set('material_index', new.astype(np.int32)); me.update()
    sh.light = 'FLAT'; sh.color_type = 'TEXTURE'; sh.show_specular_highlight = False; S.display.render_aa = 'OFF'
    sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0)
    S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    for v in VIEWS:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_f4mask.png'; bpy.ops.render.render(write_still=True)
        print('MASK', tag, v, flush=True)
    camera(G1['view']); S.render.resolution_percentage = int(round(G1['zoom'] * 100))
    S.render.filepath = f'{outdir}/{tag}_{G1["view"]}_zoom_f4mask.png'; bpy.ops.render.render(write_still=True)
    print('MASK', tag, 'zoom', flush=True)


def cmd_zoom(outdir, tag):
    """The B1 beauty at the review zoom (photo-front at gates.B1.zoom), in the render look, as paint2 shots."""
    S = bpy.context.scene; G1 = CFG['gates']['B1']; S.display.render_aa = '16'; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; Path(outdir).mkdir(parents=True, exist_ok=True)
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    camera(G1['view']); S.render.resolution_percentage = int(round(G1['zoom'] * 100))
    S.render.filepath = f'{outdir}/{tag}_{G1["view"]}_zoom.png'; bpy.ops.render.render(write_still=True)
    sh = S.display.shading; sh.light = 'FLAT'; sh.color_type = 'TEXTURE'; sh.show_specular_highlight = False
    S.render.filepath = f'{outdir}/{tag}_{G1["view"]}_zoom_albedo.png'; bpy.ops.render.render(write_still=True)    # the lens colour as drawn, no shading
    print('ZOOM', tag, flush=True)


# ---------------------------------------------------------------- gates (plain python)
def _img(p):
    from PIL import Image
    return np.asarray(Image.open(p).convert('RGB')).astype(float)


def lab_n(rgb):
    """CIELAB of N x 3 sRGB (0-255) pixels"""
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    with np.errstate(all='ignore'):        # numpy/Accelerate reports spurious matmul warnings on macOS
        x = srgb2lin(rgb) @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.c_[116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])]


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


def _profile(im, p, q, t, order=1):
    from scipy import ndimage as nd
    dv = (q - p) / np.linalg.norm(q - p); xy = p[None] + t[:, None] * dv[None]
    return nd.map_coordinates(im, [xy[:, 1], xy[:, 0]], order=order, mode='nearest')


def rim_width(im, S, sc, v):
    """per edge: the median width (mm) of the bright run (L >= rim_L) that starts within 0.1 mm of the lens outline"""
    G1 = CFG['gates']['B1']; res = {}
    for edge, sgn, u, P, Pi in S['rim']:
        p, q = project(v, [P, Pi]) * sc; ppm = np.linalg.norm(q - p); t = np.arange(-0.3 * ppm, 0.8 * ppm, 0.25)
        b = _profile(im, p, q, t) >= G1['rim_L']; w = 0.0
        for k in np.where(b & (np.abs(t) <= 0.1 * ppm))[0][:1]:
            a = k
            while a + 1 < len(b) and b[a + 1]:
                a += 1
            w = (t[a] - t[k] + 0.25) / ppm
        res.setdefault(edge, []).append(w)
    return {e: float(np.median(w)) for e, w in res.items()}


def bowl_steps(im, key, S, sc, v):
    """the bowl/glass boundary along the bowl ellipse: per station the mid-level crossing offset (px) along the boundary
    normal, lens (bowl/glass) pixels only; returns the stations used and the largest jump between neighbouring stations"""
    G1 = CFG['gates']['B1']; R = G1['station_r_mm']; off = {}
    for sgn, ang, P, Pn in S['bowl']:
        p, q = project(v, [P, Pn]) * sc; ppm = np.linalg.norm(q - p) / 0.1; t = np.arange(-R * ppm, R * ppm + 1e-9, 0.25)
        L = _profile(im, p, q, t); k = _profile(key, p, q, t, order=0).astype(int); ok = np.isin(k, (1, 2))
        a, b = ok & (t <= -R * ppm / 2), ok & (t >= R * ppm / 2)
        if ok.mean() < 0.8 or a.sum() < 3 or b.sum() < 3:
            continue
        hi, lo = np.median(L[a]), np.median(L[b])
        if hi - lo < G1['bowl_contrast_min']:
            continue
        f = np.interp(t, t[ok], L[ok]) - (hi + lo) / 2; c = np.where(np.sign(f[:-1]) != np.sign(f[1:]))[0]
        if not len(c):
            continue
        z = t[c] - f[c] * (t[c + 1] - t[c]) / (f[c + 1] - f[c]); off.setdefault(sgn, []).append((ang, float(z[np.argmin(np.abs(z))])))
    steps = []
    for sgn, a in off.items():
        a = np.array(sorted(a))
        da = np.diff(a[:, 0]); j = da <= 2.01 * G1['station_deg']; steps += list(np.abs(np.diff(a[:, 1]))[j])
    n = sum(len(a) for a in off.values())
    return n, len(S['bowl']), (float(np.max(steps)) if steps else float('inf')), (float(np.percentile(steps, 99)) if steps else float('inf'))


def rows_for(d, t, md, mt):
    from PIL import Image, ImageDraw
    from scipy import ndimage as nd
    G = CFG['gates']; out = []
    # B1
    v = G['B1']['view']; im = lum(_img(f'{d}/{t}_{v}.png')); ph = lum(_img(PHOTOS / cam(v)['image']))
    z = {k: zmask(md, mt, v, k) for k in ('rim', 'bowl', 'glass')}; mz = {k: float(im[m].mean()) for k, m in z.items()}
    pb = float(ph[z['bowl']].mean()); sd = float(np.std(list(mz.values())))
    ok = mz['rim'] - mz['bowl'] >= G['B1']['bowl_below_rim'] and abs(mz['bowl'] - pb) <= G['B1']['bowl_vs_photo'] and sd >= G['B1']['zone_std_min']
    out.append(('B1 headlamp zones (photo-front)', f'rim {mz["rim"]:.0f} bowl {mz["bowl"]:.0f} glass {mz["glass"]:.0f}; rim-bowl {mz["rim"] - mz["bowl"]:.0f} (>= 15), '
                f'bowl vs photo {pb:.0f}: {mz["bowl"] - pb:+.0f} (|.| <= 15), zone std {sd:.1f} (>= 10); px {[int(m.sum()) for m in z.values()]}', ok, 'base'))
    G1 = G['B1']; S = json.loads(Path(f'{md}/{mt}_stations.json').read_text()); sc = G1['zoom']
    zi = lum(_img(f'{d}/{t}_{v}_zoom.png')); km = _img(f'{md}/{mt}_{v}_zoom_f4mask.png')
    key = np.zeros(km.shape[:2], np.int8)
    for j, k in enumerate(('bowl', 'glass', 'rim'), 1):
        key[np.all(np.abs(km - KEYS[k]) < 8, axis=2)] = j
    rw = rim_width(zi, S, sc, v); w = max(rw.values())
    out.append((f'B1 headlamp rim width: bright run (L >= {G1["rim_L"]}) from the lens outline, top and bottom edges, |y| {G1["rim_u"][0]:g}-{G1["rim_u"][1]:g} ({v} x{sc:g})',
                ', '.join(f'{e} {x:.2f}' for e, x in rw.items()) + f' mm; widest {w:.2f} mm (<= {G1["rim_max_mm"]}; photo edge line 0.07-0.10)', w <= G1['rim_max_mm'], 'prev'))
    n, n0, st, p99 = bowl_steps(lum(_img(f'{d}/{t}_{v}_zoom_albedo.png')), key, S, sc, v); ok = n >= 0.5 * n0 and st <= G1['step_px_max']
    nb, _, sb, qb = bowl_steps(zi, key, S, sc, v)
    out.append((f'B1 bowl boundary staircase: largest jump of the boundary between neighbouring {G1["station_deg"]:g} deg stations ({v} x{sc:g}, lens colour as drawn)',
                f'{st:.2f} px (<= {G1["step_px_max"]:g}), p99 {p99:.2f} px; {n}/{n0} stations found (>= 50 %); '
                f'in the beauty (the flutes\' shading adds noise) {sb:.2f} px, p99 {qb:.2f}, {nb} stations', ok, 'prev'))
    ind = nd.binary_erosion(zmask(md, mt, v, 'ind', 0)); im3 = _img(f'{d}/{t}_{v}.png'); ph3 = _img(PHOTOS / cam(v)['image'])
    lm, lp = lab_n(im3[ind]).mean(0), lab_n(ph3[ind]).mean(0); dab = float(np.hypot(*(lm[1:] - lp[1:])))
    out.append((f'B1 indicator tint: mean a*b* vs photo ({v})', f'model L {lm[0]:.1f} a {lm[1]:+.2f} b {lm[2]:+.2f}; photo L {lp[0]:.1f} a {lp[1]:+.2f} b {lp[2]:+.2f}; '
                f'|da,db| {dab:.2f} (<= {G1["ind_dab_max"]}, one JND); {int(ind.sum())} px', dab <= G1['ind_dab_max'], 'prev'))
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
                f'{rest} more on chrome strips/backdrop, not counted)', cnt, 'base'))
    # B3
    v = G['B3']['view']; im = lum(_img(f'{d}/{t}_{v}.png')); ph = lum(_img(PHOTOS / cam(v)['image'])); thr = G['B3']['dark_L']
    res = {}
    for k, x, y, zz in S['shuts']:
        u, vv = np.round(project(v, [[x, y, zz]])[0]).astype(int)
        res.setdefault(k, []).append((dark_run(im[vv, u - 10:u + 11], 10, thr), dark_run(ph[vv, u - 10:u + 11], 10, thr),
                                      deficit(im[vv, u - 14:u + 15]), deficit(ph[vv, u - 14:u + 15])))
    worst = 0; qs = []; txt = []; txt2 = []; lo, hi = G['B3']['line_x']
    for k in sorted(res):
        a_ = np.array(res[k], float); r = a_[:, 0].mean() / max(a_[:, 1].mean(), 1e-6); worst = max(worst, r)
        q = a_[:, 2].mean() / max(a_[:, 3].mean(), 1e-6); qs.append(q)
        txt.append(f'{k} {a_[:, 0].mean():.2f}/{a_[:, 1].mean():.2f} px = {r:.2f}x')
        txt2.append(f'{k} {a_[:, 2].mean():.0f}/{a_[:, 3].mean():.0f} = {q:.2f}x')
    out.append(('B3 door-shut dark (L < 20) width vs photo (photo-side)', '; '.join(txt) + f'; worst {worst:.2f}x (<= {G["B3"]["max_x_photo"]})', worst <= G['B3']['max_x_photo'], 'base'))
    out.append((f'B3 shut line darkness vs photo at shuts A/B/C (sum of L below the flanks; photo-side)',
                '; '.join(txt2) + f'; range {min(qs):.2f}-{max(qs):.2f}x (each {lo}-{hi}x)', len(qs) == 3 and lo <= min(qs) and max(qs) <= hi, 'base prev'))
    # B4
    v = G['B4']['view']; im = lum(_img(f'{d}/{t}_{v}.png'))
    va, sh = zmask(md, mt, v, 'valance', 2), zmask(md, mt, v, 'shelf', 2)
    pv, ps = float(np.percentile(im[va], 95)), float(np.percentile(im[sh], 95))
    ph = lum(_img(PHOTOS / cam(v)['image'])); qv, qs = float(np.percentile(ph[va], 95)), float(np.percentile(ph[sh], 95))
    out.append(('B4 valance p95 vs bumper shelf p95 (photo-front)', f'valance {pv:.0f}, shelf {ps:.0f}: {ps - pv:+.0f} below (>= 30); '
                f'photo {qv:.0f}/{qs:.0f}: {qs - qv:+.0f} below; px {int(va.sum())}/{int(sh.sum())}', ps - pv >= G['B4']['below_shelf'], 'base'))
    # B5
    for v in G['B5']['views']:
        im = lum(_img(f'{d}/{t}_{v}.png')); tp = zmask(md, mt, v, 'tip', 1); mL = float(im[tp].mean())
        out.append((f'B5 exhaust tip mean L ({v})', f'{mL:.0f} (>= 150), {int(tp.sum())} px', mL >= G['B5']['mean_L_min'], 'base'))
    return out


def cmd_gates(d, t, bd, bt, md, mt, pd=None, pt=None):
    """candidate vs controls: base = Step 178 (bd/bt), prev = the earlier candidate faf4dc0 (pd/pt, optional);
    each row names the control(s) that must fail it, the others are printed for reference"""
    ctl = {'base': (bd, bt)}
    if pd:
        ctl['prev'] = (pd, pt)
    R = {k: rows_for(dd, tt, md, mt) for k, (dd, tt) in ctl.items()}; C = rows_for(d, t, md, mt); bad = 0
    for i, (n, vc, okc, must) in enumerate(C):
        oks = {k: R[k][i][2] for k in ctl}; vs = {k: R[k][i][1] for k in ctl}
        if n.startswith('B2'):
            okb = R['base'][i][2]
            for k in ctl:
                f = R[k][i][2] / max(okb, 1); oks[k] = f <= CFG['gates']['B2']['max_frac_of_base'] and k != 'base'
                vs[k] = f'{vs[k]} = {f * 100:.1f} % of base'
            frac = okc / max(okb, 1); okc = frac <= CFG['gates']['B2']['max_frac_of_base']
            vc = f'{vc} = {frac * 100:.1f} % of base (<= 10 %)'
        if n.startswith('B4') and not CFG['valance'].get('apply', True):
            print(f'WITHDRAWN  {n}: {vc}\n   Step 178 {bt}: {vs["base"]}  (the control passes too: no gate claim, fallback 3)')
            continue
        print(f'{"PASS" if okc else "FAIL"}  {n}: {vc}')
        need = [k for k in must.split() if k in ctl]
        for k in ctl:
            tag = ctl[k][1]
            if k in need:
                print(f'   control {tag}: {"PASS" if oks[k] else "FAIL (as it must)"}  {vs[k]}')
            else:
                print(f'   reference {tag}: {"pass" if oks[k] else "fail"}  {vs[k]}')
        bad += (not okc) + sum(bool(oks[k]) for k in need) + (not need)
    print('ALL ROWS PASS, ALL CONTROLS FAIL' if not bad else f'{bad} problem(s)')
    return 1 if bad else 0


def main(argv):
    if argv[0] == 'build':
        build(argv[1])
    elif argv[0] == 'masks':
        cmd_masks(argv[1], argv[2])
    elif argv[0] == 'zoom':
        cmd_zoom(argv[1], argv[2])
    elif argv[0] == 'gates':
        sys.exit(cmd_gates(*argv[1:9]))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    if bpy is not None and '--' in sys.argv:
        main(sys.argv[sys.argv.index('--') + 1:])
    elif bpy is None:
        main(sys.argv[1:])
