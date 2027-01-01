"""Clear-coat gloss on the body paint (catalogue C65-01): broad light/dark reflection bands, same green.

Finish only. Under the Workbench studio light every painted panel rendered one flat value (luminance p5-p95 about 4-10
on 0-255), while the owner's photographs show broad reflection bands (90-150). Workbench has no reflections and its
studio specular barely depends on roughness, so the gloss is carried by the paint itself: the material 'Matte' gets one
packed 1-D image through a new UV map `paintgloss`, and every paint corner's UV is the elevation of its world-space
corner normal. The image is a fixed outdoor clear-coat reflection: the paint's own green (R48, unchanged) times `mul`
plus a cool sky reflection `add` (agents/ref/paint2.json `env`, by reflection elevation): a dim ground below the horizon,
a bright hazy band above it and a darker zenith, seen from the rear photographs' measured camera depression
(`view_depression_deg`, Step 172). No vertex moves; only 'Matte' changes (lamps, glass, wheels, trim and
'Matte aux return' keep their materials); the Workbench TEXTURE colour type of the render and of the owner's viewport
shows the image. Numbers in agents/ref/paint2.json.

F0 studio finish (R65, `cand3`): the 1-D image becomes a 2-D studio environment (paint2.json `studio3`) indexed by the
normal's |azimuth| and elevation at the same 17.5 deg view: a sky gradient, a dark horizon band, one long horizontal key
soft-box and two short side soft-boxes (edges 5 deg), over the same green. The studio image is scene-linear float, so an
over-exposed environment really clips (control `mirror3`: 0 deg edges, gain x3); `tint3` swaps the green for
(40,60,40). Gate F0-contrast (`f0render` + `f0check`): on the lid + quarter patch of P2 and P5, luminance std, p95 and
clipped share, and on the face above the tail lamps the mean luminance and the colour dE76 against the owner's green.

Paint variants (R65 c2, finish4.py): any material with the custom property `paint2_gain` and the R48 green (refused
otherwise) is paint too. It gets its own packed image, green + gain x (image - green), on the same `paintgloss` UVs
(gain 0 = the matt arch lips), and the masks and gates count it as paint. Without such materials the build is unchanged.
A paint variant may also carry `paint2_lobe` = [r0, r1, add] (studio3 only, R65 boot, bootskin.py): one more soft-edged
elevation band of sky `add` over reflection elevation r0..r1 before the gain, so a flat facet whose normal misses the key
strip (the boot's quarter facet, normal ~38 deg: r ~58) reflects a bright band like the photographs, on that material only.

    Blender -b BASE.blend --python-exit-code 1 -P paint2.py -- build OUT.blend [cand|weak|chrome|flat|cand3|mirror3|tint3] [--boot-only]
    Blender -b STEP214.blend --python-exit-code 1 -P paint2.py -- rear-seam OUT.blend     # local studio lookup only
    Blender -b X.blend    --python-exit-code 1 -P paint2.py -- render OUTDIR TAG        # 4 registered views + frame 11, masks
    Blender -b X.blend    --python-exit-code 1 -P paint2.py -- f0render OUTDIR TAG      # P2, P5 beauty + F0 patch masks
    python3 paint2.py f0check OUTDIR TAG                                                  # F0-contrast gate, exit 1 on any FAIL
    Blender -b X.blend    --python-exit-code 1 -P paint2.py -- shots OUTDIR TAG VIEW...  # beauty only, more cameras
    Blender -b X.blend    --python-exit-code 1 -P paint2.py -- sig OUT.json [move]     # geometry + content signature (move: control)
    python3 paint2.py photoref MASKDIR TAG PHOTODIR       # photo p5-p95 per panel into paint2.json
    python3 paint2.py check BASEDIR BTAG CANDDIR CTAG BASE.json CAND.json            # gates, exit 1 on any FAIL

Any base whose 'Matte' is the R48 green is accepted. The build is idempotent: an existing `paintgloss` image, nodes and
UV map are rebuilt from the current geometry (the non-paint corners re-read the remembered source map). Run paint2.py
build last; re-run it after any geometry step that touches paint-coloured faces.

Controls: `weak` (the same bands at 12 % strength: fails the range gate) and `chrome` (a mirror-like neutral
environment replacing the green, metallic 1, roughness 0: fails colour and clipping). `flat` is a null build: the same
image/UV pipeline carrying the flat green. Any image texture on the paint moves a few isolated wheel pixels in Workbench
(F 4, S 8, frame 11 ~12 px, max dL 5.6, also in `flat`), so non-paint pixels are also checked against the `flat` build,
where they must be identical: `check FLATDIR flat CANDDIR TAG ...`.
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
try:
    import bpy
except ImportError:                     # photoref / check run in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
REFP = HERE.parents[0] / 'agents' / 'ref' / 'paint2.json'
CFG = json.loads(REFP.read_text())
CAMS = HERE.parents[0] / 'agents' / 'ref' / 'cameras'
PANELS = {'bonnet': (255, 0, 0), 'door': (0, 255, 0), 'boot': (0, 0, 255), 'quarter': (255, 255, 0)}
PAINT_KEY = (255, 0, 255)
OWNER_FRAME = 11


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def lin2srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


# ---------------------------------------------------------------- build
def theta_profile(env, e):
    """(theta, mul, add) rows on a 0.25 deg grid of normal elevation from the environment by reflection elevation."""
    th = np.linspace(-90, 90, 721); env = np.array(env, float)
    r = np.where(th <= 45 + e / 2, 2 * th - e, 180 - (2 * th - e))
    return np.c_[th, np.interp(r, env[:, 0], env[:, 1]), np.interp(r, env[:, 0], env[:, 2])]


def profile_image(variant):
    """N x 1 sRGB pixels over normal elevation -90..90 deg: paint colour * mul + sky * add."""
    N = CFG['image_px']; th = np.linspace(-90, 90, N)
    prof = theta_profile(CFG['controls']['chrome']['env'] if variant == 'chrome' else CFG['env'], CFG['view_depression_deg'])
    mul = np.interp(th, prof[:, 0], prof[:, 1]); add = np.interp(th, prof[:, 0], prof[:, 2])
    s = CFG['smooth_deg'] / (180 / (N - 1)); k = np.exp(-0.5 * (np.arange(-int(4 * s), int(4 * s) + 1) / s) ** 2); k /= k.sum()
    pad = len(k) // 2
    sm = lambda a: np.convolve(np.r_[np.full(pad, a[0]), a, np.full(pad, a[-1])], k, 'valid')
    mul, add = sm(mul), sm(add)
    if variant in ('weak', 'flat'):
        g = CFG['controls'][variant]['gain']; mul, add = 1 + g * (mul - 1), g * add
    base = np.array(CFG['base_linear']); sky = np.array(CFG['sky_linear'])
    col = mul[:, None] * base[None] + add[:, None] * sky[None]
    return np.c_[lin2srgb(col), np.ones(N)], dict(mul=[float(mul.min()), float(mul.max())], add=[float(add.min()), float(add.max())])


STUDIO3 = ('cand3', 'mirror3', 'tint3')


def _soft_box(x, lo, hi, w):
    """1 inside [lo, hi], smoothstep edges of total width w (0: hard)."""
    if w <= 0:
        return ((x >= lo) & (x <= hi)).astype(float)
    s = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    return s((x - lo) / w + 0.5) * s((hi - x) / w + 0.5)


def studio_image(variant):
    """M x M sRGB pixels over (|normal azimuth|, normal elevation): studio3 environment (paint2.json `studio3`).

    Reflection by the same head-on 17.5 deg view as `env` (r = 2 theta - e, folded over the zenith). Elevation terms
    (ground, dark horizon band, sky gradient, long horizontal key strip) depend on r only; the two short side strips
    (mirror images, one per side) sit at |azimuth| `side.az` on faces below the zenith fold only, so the poles stay
    constant along a row and the image is mirror-symmetric (u = |azimuth| has no seam)."""
    C = CFG['studio3']; M = C['image_px']; e = CFG['view_depression_deg']
    soft = 0.0 if variant == 'mirror3' else C['soft_deg']
    gain = CFG['controls']['mirror3']['gain'] if variant == 'mirror3' else 1.0
    az = (np.arange(M) + 0.5) / M * 180.0                       # u: |azimuth| 0 (rear, +x) .. 180 (front)
    th = (np.arange(M) + 0.5) / M * 180.0 - 90.0                 # v: elevation -90 .. 90
    A, T = np.meshgrid(az, th)                                   # rows = v
    fold = T > 45 + e / 2
    r = np.where(fold, 180 - (2 * T - e), 2 * T - e)
    g = np.array(C['elev'], float)                               # rows: r, mul, add (linear, piecewise)
    mul, add = np.interp(r, g[:, 0], g[:, 1]), np.interp(r, g[:, 0], g[:, 2])
    ky = C['key']; add = add + ky['add'] * _soft_box(r, ky['r'][0], ky['r'][1], soft)
    sd = C['side']
    side = sd['add'] * _soft_box(r, sd['r'][0], sd['r'][1], soft) * _soft_box(2 * A, 2 * (sd['az'] - sd['half_deg']), 2 * (sd['az'] + sd['half_deg']), soft)
    add = add + np.where(fold, 0.0, side)
    add = add * gain
    base = np.array(CFG['controls']['tint3']['base_linear'] if variant == 'tint3' else CFG['base_linear'])
    col = mul[..., None] * base + add[..., None] * np.array(CFG['sky_linear'])
    px = np.concatenate([col, np.ones((M, M, 1))], axis=2)     # scene-linear, unclamped (float image): over-exposure can clip
    return px, dict(mul=[float(mul.min()), float(mul.max())], add=[float(add.min()), float(add.max())], px=M,
                    linear_max=float(col.max()))


def is_paint(m):
    """'Matte' and the paint variants that finish4.py derives from it (custom property `paint2_gain`: same green, the
    reflection scaled by the gain, e.g. 0.5 satin valance, 0 matt arch lips)."""
    return m is not None and (m.name == CFG['material'] or 'paint2_gain' in m)


def gain_pixels(px, s3, g):
    """The paint image with its reflection scaled by g: green + g x (image - green), in linear light."""
    base = np.array(CFG['base_linear'])
    lin = px[..., :3] if s3 else np.where(px[..., :3] <= 0.04045, px[..., :3] / 12.92, ((px[..., :3] + 0.055) / 1.055) ** 2.4)
    out = base + g * (lin - base)
    out = out if s3 else lin2srgb(out)
    return np.concatenate([out, px[..., 3:]], axis=-1)


def lobe_pixels(px, lobe):
    """studio3 pixels plus one sky band of `add` over reflection elevation r0..r1 (same fold and soft edges as the key)."""
    C = CFG['studio3']; M = C['image_px']; e = CFG['view_depression_deg']
    th = (np.arange(M) + 0.5) / M * 180.0 - 90.0
    r = np.where(th > 45 + e / 2, 180 - (2 * th - e), 2 * th - e)
    b = float(lobe[2]) * _soft_box(r, float(lobe[0]), float(lobe[1]), C['soft_deg'])
    out = px.copy(); out[..., :3] += b[:, None, None] * np.array(CFG['sky_linear'])
    return out


def gloss_nodes(m, im):
    m.use_nodes = True; nt = m.node_tree
    for name in ('paintgloss', 'paintgloss uv'):     # re-run: rebuild the gloss nodes from scratch
        if nt.nodes.get(name):
            nt.nodes.remove(nt.nodes[name])
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.name = 'paintgloss'; tex.image = im
    tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.name = 'paintgloss uv'; uvn.uv_map = CFG['uv']
    nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.nodes.active = tex
    return bsdf


def LINEAR_CS():
    return [i.name for i in bpy.types.ColorManagedInputColorspaceSettings.bl_rna.properties['name'].enum_items]


def build(out, variant='cand', boot_only=False):
    src = Path(bpy.data.filepath)
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    m = bpy.data.materials.get(CFG['material'])
    if m is None:
        raise SystemExit(f'REFUSED: {src.name} has no material {CFG["material"]}')
    got = np.array(m.diffuse_color[:3])
    if not np.allclose(got, CFG['base_linear'], atol=2e-5):
        raise SystemExit(f'REFUSED: Matte colour {got} is not the R48 green {CFG["base_linear"]}')
    s3 = variant in STUDIO3
    if s3:
        px, info = studio_image(variant); N = H = CFG['studio3']['image_px']; UVG = CFG['studio3']['uv_grid']
        azdep = np.any(np.abs(px[..., :3] - px[:, :1, :3]) > 0, axis=2)     # texels whose colour depends on azimuth
        for _ in range(2):                                                   # + the bilinear neighbours, with margin
            azdep = azdep | np.roll(azdep, 1, 0) | np.roll(azdep, -1, 0) | np.roll(azdep, 1, 1) | np.roll(azdep, -1, 1)
        info['azimuth_texels_pct'] = round(float(azdep.mean() * 100), 2)
    else:
        px, info = profile_image(variant); N, H = CFG['image_px'], 1
    im = bpy.data.images.get(CFG['image'])
    if boot_only:
        skin = bpy.data.objects.get('boot_skin')
        if variant != 'cand3' or not im or not skin or not skin.get('r70_surface'):
            raise SystemExit('boot-only requires an r70 skin with the existing cand3 finish')
        faces = paint_uvs([skin], s3, N, UVG, azdep)
        if not faces.get('boot_skin'):
            raise SystemExit('no boot paint faces')
        print('PAINT2', json.dumps(dict(variant=variant, faces=faces, base_sha256=sha)), flush=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
        return
    if im:
        bpy.data.images.remove(im)
    im = bpy.data.images.new(CFG['image'], N, H, alpha=False, float_buffer=s3)
    im.colorspace_settings.name = ('Linear Rec.709' if 'Linear Rec.709' in LINEAR_CS() else 'Linear') if s3 else 'sRGB'
    im.pixels.foreach_set(px.ravel().astype(np.float32)); im.update(); im.pack()
    bsdf = gloss_nodes(m, im)
    gains = {}
    for gm in bpy.data.materials:            # finish4.py paint variants: own image, same UVs
        if gm is m or not is_paint(gm):
            continue
        if not np.allclose(np.array(gm.diffuse_color[:3]), CFG['base_linear'], atol=2e-5):
            raise SystemExit(f'REFUSED: {gm.name} colour is not the R48 green')
        g = float(gm['paint2_gain']); nm = f"{CFG['image']} {gm.name}"
        old = bpy.data.images.get(nm)
        if old:
            bpy.data.images.remove(old)
        gi = bpy.data.images.new(nm, N, H, alpha=False, float_buffer=s3); gi.colorspace_settings.name = im.colorspace_settings.name
        src = px.reshape(H, N, 4) if s3 else px
        if s3 and 'paint2_lobe' in gm:
            src = lobe_pixels(src, list(gm['paint2_lobe'])); info.setdefault('lobes', {})[gm.name] = [float(v) for v in gm['paint2_lobe']]
        gi.pixels.foreach_set(gain_pixels(src, s3, g).ravel().astype(np.float32)); gi.update(); gi.pack()
        gloss_nodes(gm, gi); gains[gm.name] = g
    info['gain_materials'] = gains
    if variant == 'chrome':
        c = CFG['controls']['chrome']; m.metallic = c['metallic']; m.roughness = c['roughness']
        bsdf.inputs['Metallic'].default_value = c['metallic']; bsdf.inputs['Roughness'].default_value = c['roughness']
    faces = paint_uvs(bpy.data.objects, s3, N, UVG if s3 else None, azdep if s3 else None)
    info.update(variant=variant, faces=faces, base_sha256=sha)
    print('PAINT2', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)


def paint_uvs(objects, s3, N, UVG, azdep):
    faces = {}
    for o in objects:
        if o.type != 'MESH':
            continue
        me = o.data
        slots = [i for i, s in enumerate(me.materials) if is_paint(s)]
        if not slots:
            continue
        mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
        sel = np.isin(mi, slots)
        if not sel.any():
            continue
        assert not o.modifiers, o.name
        # Workbench reads the mesh's active UV map, so `paintgloss` becomes active and also carries the old active map's
        # UVs on every non-paint corner (body: `auxreturn`); the old map itself is kept unchanged.
        # The source map is remembered on the mesh, so a re-run (also after a geometry step) re-reads it, not `paintgloss`.
        src_uv = me.get('paintgloss_src')
        if src_uv is None:
            act = me.uv_layers.active
            src_uv = act.name if act and act.name != CFG['uv'] else ''
            me['paintgloss_src'] = src_uv
        old = me.uv_layers.get(src_uv) if src_uv else None
        UV0 = np.zeros((len(me.loops), 2), np.float32)
        if old:
            old.data.foreach_get('uv', UV0.ravel())
        uv = me.uv_layers.get(CFG['uv']) or me.uv_layers.new(name=CFG['uv'], do_init=False)
        me.uv_layers.active = uv; uv.active_render = True
        R = np.array(o.matrix_world.to_3x3().inverted().transposed())
        cn = arr(me, 'corner_normals', 'vector', len(me.loops), k=3) @ R.T
        cn /= np.linalg.norm(cn, axis=1, keepdims=True) + 1e-12
        th = np.degrees(np.arcsin(np.clip(cn[:, 2], -1, 1)))
        if s3:      # (|azimuth|, elevation) of the corner normal
            az = np.degrees(np.abs(np.arctan2(cn[:, 1], cn[:, 0])))
            uvc = np.round(np.c_[az / 180, (th + 90) / 180] * UVG) / UVG
            # where the image does not vary with azimuth (all but the side soft-boxes) u is set to column 0: the same
            # colour exactly, and few distinct UVs, so the packed file stays small
            # (whole polygons only: a face with one azimuth-dependent corner keeps true u on all corners, else the
            # interpolation across it would sweep a different stretch of the soft-box)
            iu = np.clip((uvc[:, 0] * N).astype(int), 0, N - 1); iv = np.clip((uvc[:, 1] * N).astype(int), 0, N - 1)
            ls0 = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64); lt0 = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
            pid = np.zeros(len(uvc), np.int64)
            pid[np.repeat(ls0, lt0) + np.arange(lt0.sum()) - np.repeat(np.cumsum(lt0) - lt0, lt0)] = np.repeat(np.arange(len(ls0)), lt0)
            pdep = np.zeros(len(ls0), bool); np.logical_or.at(pdep, pid, azdep[iv, iu]); dep = pdep[pid]
            uvc[~dep, 0] = 0.5 / N
        else:
            u = ((th + 90) / 180 * (N - 1) + 0.5) / N
            u = ((np.floor(u * N) + 0.5) / N).astype(np.float32)   # texel centres: few distinct values, so the packed file stays small
            uvc = np.c_[u, np.full(len(u), 0.5)]
        lp = np.zeros(len(me.loops), bool)
        ls = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64); lt = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
        lp[np.repeat(ls, lt) + np.arange(lt.sum()) - np.repeat(np.cumsum(lt) - lt, lt)] = np.repeat(sel, lt)
        UV = UV0.copy(); UV[lp] = uvc.astype(np.float32)[lp]
        uv.data.foreach_set('uv', UV.ravel()); me.update()
        faces[o.name] = int(sel.sum())
    return faces


def rear_seam(out):
    """Sample the rounded bumper edge once where the mirror seam splits its corner fan."""
    source = Path(bpy.data.filepath)
    if hashlib.sha256(source.read_bytes()).hexdigest() != '4ead29f72f2f4cf6a0eac78b225919f0948682852c5b36be554bc24605d3a4f6':
        raise ValueError('rear-seam requires the published Step 214 study')
    if Path(out).resolve() == source.resolve():
        raise ValueError('write the finished study to a separate file')
    me = bpy.data.objects['bumper_rear_skin'].data
    p = arr(me, 'vertices', 'co', len(me.vertices), k=3)
    edges = arr(me, 'edges', 'vertices', len(me.edges), np.int32, 2)
    x, y, z = p.T
    at_roll = (x > 73.1) & (abs(y) < 0.0001) & (z > 16.1) & (z < 16.4)
    pair, = edges[at_roll[edges].all(1)]
    assert 0 < np.linalg.norm(p[pair[0]] - p[pair[1]]) < 0.0003

    # The two slivers containing both endpoints describe the split, not the roll.
    f = arr(me, 'loop_triangles', 'vertices', len(me.loop_triangles), np.int32, 3)
    count = np.isin(f, pair).sum(1)
    fan = f[count == 1]
    assert len(fan) == 6 and np.count_nonzero(count == 2) == 2
    a, b, c = p[fan].transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    rays = p[fan[~np.isin(fan, pair)]].reshape(-1, 2, 3) - p[pair].mean(0)
    rays /= np.linalg.norm(rays, axis=2, keepdims=True)
    angles = np.arccos(np.clip((rays[:, 0] * rays[:, 1]).sum(1), -1, 1))
    assert abs(np.degrees(angles.sum()) - 360) < 0.01
    normal = np.average(normals, axis=0, weights=angles)
    normal /= np.linalg.norm(normal)
    assert normals[:, 0].min() > 0.9 and abs(normal[1]) < 0.0001

    layer = me.uv_layers[CFG['uv']]
    uv = arr(layer, 'data', 'uv', len(me.loops), np.float32, 2)
    corners = np.isin(arr(me, 'loops', 'vertex_index', len(me.loops), np.int32), pair)
    assert corners.sum() == 10 and np.all(uv[corners, 0] == 0.5 / CFG['studio3']['image_px'])
    grid = CFG['studio3']['uv_grid']
    uv[corners, 1] = np.round((np.arcsin(normal[2]) / np.pi + 0.5) * grid) / grid
    layer.data.foreach_set('uv', uv.ravel())
    me.update()
    print('REAR SEAM', pair, normal, uv[corners][0], flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)


# ---------------------------------------------------------------- render
def camera(name):
    j = json.loads((CAMS / f'{name}.json').read_text()); S = bpy.context.scene
    cd = bpy.data.cameras.new('p2_' + name); co = bpy.data.objects.new('p2_' + name, cd); S.collection.objects.link(co)
    cd.type = j.get('type', 'PERSP'); cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36
    cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'; cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0
    cd.clip_start = 10; cd.clip_end = 3000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']


def cmd_render(outdir, tag):
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, shadows=sh.show_shadows, cavity=sh.show_cavity, view=S.view_settings.view_transform)
    assert look == dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
                        shadows=False, cavity=False, view='Standard'), look
    vp = [sp.shading for a in bpy.data.screens['Layout'].areas if a.type == 'VIEW_3D' for sp in a.spaces if sp.type == 'VIEW_3D']
    print('VIEWPORT', [(v.type, v.light, v.studio_light, v.color_type) for v in vp], flush=True)
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    mk = {m.frame: m.camera for m in S.timeline_markers}
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    shots = [(v, lambda v=v: camera(v)) for v in CFG['gates']['views']]

    def owner():
        S.frame_set(OWNER_FRAME); S.camera = mk[OWNER_FRAME]; S.render.resolution_x, S.render.resolution_y = 1440, 893
    shots.append((f'c{OWNER_FRAME:02}', owner))
    for name, go in shots:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, name, flush=True)
    # masks: panel colours on the paint faces of `body`, magenta on every other paint face, black elsewhere
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    K = {}
    for k, c in list(PANELS.items()) + [('paint', PAINT_KEY)]:
        K[k] = bpy.data.materials.new('p2 mask ' + k); K[k].diffuse_color = (*(np.array(c) / 255), 1)
    P = CFG['panels']
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data; slots = [i for i, s in enumerate(me.materials) if is_paint(s)]
        if not slots:
            continue
        n = len(me.polygons); mi = arr(me, 'polygons', 'material_index', n, np.int64); isp = np.isin(mi, slots)
        base = len(me.materials)
        for k in ('paint',) + tuple(PANELS):
            me.materials.append(K[k])
        new = mi.copy(); new[isp] = base
        if o.name == 'body':
            c = arr(me, 'polygons', 'center', n, k=3); nn = arr(me, 'polygons', 'normal', n, k=3)
            for j, k in enumerate(PANELS, 1):
                p = P[k]; x, y, z = c.T
                s = (x > p['x'][0]) & (x < p['x'][1]) & (z > p['z'][0]) & (z < p['z'][1]) & (np.abs(y) < p.get('ay', 99))
                s &= (nn[:, 2] > p['nz']) if 'nz' in p else (np.abs(nn[:, 1]) > p['any'])
                new[isp & s] = base + j
        me.polygons.foreach_set('material_index', new.astype(np.int32)); me.update()
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False; S.display.render_aa = 'OFF'
    for name, go in shots:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}_mask.png'; bpy.ops.render.render(write_still=True)
        print('MASK', tag, name, flush=True)
    # paint coverage at the beauty pass's AA: white where any paint sample lands (sub-pixel slivers included), black elsewhere
    for k in K.values():
        k.diffuse_color = (1, 1, 1, 1)
    S.display.render_aa = '16'; S.render.dither_intensity = 0; S.render.film_transparent = False
    sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0)
    if S.world:
        S.world.color = (0, 0, 0)
    for name, go in shots:
        go(); S.render.filepath = f'{outdir}/{tag}_{name}_cov.png'; bpy.ops.render.render(write_still=True)
        print('COV', tag, name, flush=True)


F0KEY = {'lid': (0, 0, 255), 'quarter': (255, 255, 0), 'rearface': (0, 255, 255)}


def cmd_f0render(outdir, tag):
    """studio3 gate views (owner boot photograph P2, refined rear-left P5): beauty in the render look, then F0 region masks
    on `body` and `boot_skin` paint: lid and quarter = the paint2 `boot` and `quarter` panels, rearface = the face above the tail
    lamps (studio3.gate.rearface)."""
    S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    assert (S.render.engine, sh.light, sh.studio_light, sh.color_type) == ('BLENDER_WORKBENCH', 'STUDIO', 'paint.sl', 'TEXTURE')
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    G = CFG['studio3']['gate']; views = list(G['views'])
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, v, flush=True)
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    K = {}
    for k, c in list(F0KEY.items()) + [('paint', PAINT_KEY)]:
        K[k] = bpy.data.materials.new('f0 mask ' + k); K[k].diffuse_color = (*(np.array(c) / 255), 1)
    P = CFG['panels']; rf = G['rearface']
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data; slots = [i for i, s in enumerate(me.materials) if is_paint(s)]
        if not slots:
            continue
        n = len(me.polygons); mi = arr(me, 'polygons', 'material_index', n, np.int64); isp = np.isin(mi, slots)
        base = len(me.materials)
        for k in ('paint',) + tuple(F0KEY):
            me.materials.append(K[k])
        new = mi.copy(); new[isp] = base
        if o.name in ('body', 'boot_skin'):
            c = arr(me, 'polygons', 'center', n, k=3); nn = arr(me, 'polygons', 'normal', n, k=3); x, y, z = c.T
            for j, (k, pk) in enumerate((('lid', 'boot'), ('quarter', 'quarter')), 1):
                p = P[pk]
                s = (x > p['x'][0]) & (x < p['x'][1]) & (z > p['z'][0]) & (z < p['z'][1]) & (np.abs(y) < p.get('ay', 99))
                s &= (nn[:, 2] > p['nz']) if 'nz' in p else (np.abs(nn[:, 1]) > p['any'])
                new[isp & s] = base + j
            s = (nn[:, 0] > rf['nx']) & (x > rf['x']) & (z > rf['z'][0]) & (z < rf['z'][1]) & (np.abs(y) > rf['ay'][0]) & (np.abs(y) < rf['ay'][1])
            new[isp & s] = base + 3
        me.polygons.foreach_set('material_index', new.astype(np.int32)); me.update()
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False; S.display.render_aa = 'OFF'
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_f0mask.png'; bpy.ops.render.render(write_still=True)
        print('MASK', tag, v, flush=True)


def f0_rows(d, tag):
    """F0 gate rows (studio3): lid + quarter patch brightness spread, clipping, the dark face above the lamps and its hue."""
    from scipy import ndimage as nd
    G = CFG['studio3']['gate']; rows = []
    for v, t in G['views'].items():
        m = _img(f'{d}/{tag}_{v}_f0mask.png'); im = _img(f'{d}/{tag}_{v}.png')
        mk = {k: nd.binary_erosion(np.all(np.abs(m - c) < 8, axis=2), iterations=CFG['gates']['erode_px']) for k, c in F0KEY.items()}
        patch = mk['lid'] | mk['quarter']; L = lum(im)[patch]
        rows.append((f'{t} lid+quarter luminance std', f'{L.std():.1f} (>= {G["std_min"]}), {patch.sum()} px', L.std() >= G['std_min']))
        p95 = float(np.percentile(L, 95))
        rows.append((f'{t} lid+quarter luminance p95', f'{p95:.1f} (>= {G["p95_min"]})', p95 >= G['p95_min']))
        cl = float((im[patch] >= 255).any(1).mean() * 100)
        rows.append((f'{t} lid+quarter clipped (any channel 255)', f'{cl:.2f}% (<= {G["clip_max_pct"]}%)', cl <= G['clip_max_pct']))
        rf = im[mk['rearface']]; mL = float(lum(rf).mean())
        rows.append((f'{t} face above the lamps mean luminance', f'{mL:.1f} (<= {G["rearface_mean_max"]}), {len(rf)} px', mL <= G['rearface_mean_max']))
        mc = rf.mean(0); de = float(np.linalg.norm(lab(mc) - lab(G['hue_ref_srgb'])))
        rows.append((f'{t} face above the lamps mean colour dE76', f'{mc.round(1).tolist()} vs {G["hue_ref_srgb"]}: {de:.2f} (<= {G["de_max"]})', de <= G['de_max']))
    return rows


def cmd_f0check(d, tag):
    rows = f0_rows(d, tag); bad = 0
    for n, v, ok in rows:
        print(f'{"PASS" if ok else "FAIL"}  {n}: {v}'); bad += not ok
    print(f'{len(rows) - bad}/{len(rows)} PASS'); return 1 if bad else 0


def cmd_shots(outdir, tag, views):
    """Beauty renders only, in the render look, for extra registered cameras (sheet / blind set)."""
    S = bpy.context.scene; S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; Path(outdir).mkdir(parents=True, exist_ok=True)
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
        print('SHOT', tag, v, flush=True)


# ---------------------------------------------------------------- geometry signature
def cmd_sig(out_json, kind=None):
    if kind == 'move':                          # control: 0.01 mm move of one bonnet vertex
        me = bpy.data.objects['body'].data; P = arr(me, 'vertices', 'co', len(me.vertices), k=3)
        i = int(np.argmin(np.abs(P[:, 0] + 50) + np.abs(P[:, 1]))); me.vertices[i].co.z += 0.01; me.update()
    sig = {}
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        h = hashlib.sha256(np.array(o.matrix_world).tobytes())
        if o.type == 'MESH':
            me = o.data
            for a in (arr(me, 'vertices', 'co', len(me.vertices), k=3), arr(me, 'loops', 'vertex_index', len(me.loops), np.int64),
                      arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64),
                      arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)):
                h.update(a.tobytes())
            h.update(repr([s.name if s else None for s in me.materials]).encode())
        sig[o.name] = h.hexdigest()
    mats = {m.name: repr((tuple(round(c, 6) for c in m.diffuse_color), round(m.metallic, 6), round(m.roughness, 6),
                          sorted(n.bl_idname for n in m.node_tree.nodes) if m.node_tree else None)) for m in bpy.data.materials}
    # file content beyond geometry, for the rebuild / idempotence comparison: UV maps, images (pixels), full material graphs
    uvs = {}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            me = o.data; h = hashlib.sha256(repr((me.uv_layers.active.name if me.uv_layers.active else None,
                                                  [l.name for l in me.uv_layers])).encode())
            for l in me.uv_layers:
                h.update(arr(me.uv_layers[l.name], 'data', 'uv', len(me.loops), np.float32, 2).tobytes())
            uvs[o.name] = h.hexdigest()
    imgs = {}
    for im in bpy.data.images:
        if im.size[0] and im.has_data:
            px = np.empty(im.size[0] * im.size[1] * im.channels, np.float32); im.pixels.foreach_get(px)
            imgs[im.name] = hashlib.sha256(px.tobytes() + repr((tuple(im.size), im.colorspace_settings.name, bool(im.packed_file))).encode()).hexdigest()

    def val(v):
        try:
            return tuple(round(float(x), 6) for x in v)
        except TypeError:
            return round(float(v), 6) if isinstance(v, float) else repr(v)
    matfull = {}
    for m in bpy.data.materials:
        g = []
        if m.node_tree:
            for n in sorted(m.node_tree.nodes, key=lambda n: n.name):
                ins = [(i.name, val(i.default_value)) for i in n.inputs if hasattr(i, 'default_value') and not i.is_linked]
                ex = [getattr(n, k, None) for k in ('interpolation', 'extension', 'uv_map')] + [n.image.name if getattr(n, 'image', None) else None]
                g.append((n.name, n.bl_idname, ins, repr(ex)))
            g.append(sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in m.node_tree.links))
        matfull[m.name] = hashlib.sha256(repr((mats[m.name], g)).encode()).hexdigest()
    Path(out_json).write_text(json.dumps(dict(objects=sig, materials=mats, uv=uvs, images=imgs, matfull=matfull), indent=0))
    print('SIG', out_json, kind, flush=True)


# ---------------------------------------------------------------- measurement (plain python)
def _img(p):
    from PIL import Image
    return np.asarray(Image.open(p).convert('RGB')).astype(float)


def lum(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def masks(d, tag, view):
    from scipy import ndimage as nd
    m = _img(f'{d}/{tag}_{view}_mask.png'); e = CFG['gates']['erode_px']; out = {}
    for k, c in list(PANELS.items()):
        out[k] = nd.binary_erosion(np.all(np.abs(m - c) < 8, axis=2), iterations=e)
    anyp = np.zeros(m.shape[:2], bool)
    for c in list(PANELS.values()) + [PAINT_KEY]:
        anyp |= np.all(np.abs(m - c) < 8, axis=2)
    out['paint'] = nd.binary_erosion(anyp, iterations=e)
    cov = Path(f'{d}/{tag}_{view}_cov.png')
    near = anyp | (lum(_img(cov)) > 1) if cov.exists() else anyp
    out['nonpaint'] = ~nd.binary_dilation(near, iterations=CFG['gates']['keepout_px'])
    return out


def rng(L):
    return float(np.percentile(L, 95) - np.percentile(L, 5))


def lab(rgb):
    c = np.asarray(rgb, float) / 255; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = M @ c / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def cmd_photoref(maskdir, tag, photodir):
    from PIL import Image
    ref = {}
    for v in CFG['gates']['views']:
        M = masks(maskdir, tag, v)
        ph = np.asarray(Image.open(next(Path(photodir).glob(v + '.*'))).convert('RGB').resize(M['paint'].shape[::-1])).astype(float)
        ref[v] = {k: round(rng(lum(ph)[M[k]]), 1) for k in PANELS if M[k].sum() >= CFG['gates']['min_px']}
    CFG['photo_range'] = ref; REFP.write_text(json.dumps(CFG, indent=1)); print(json.dumps(ref))


def gate_rows(bd, bt, cd, ct, bsig, csig):
    G = CFG['gates']; rows = []
    B, C = json.loads(Path(bsig).read_text()), json.loads(Path(csig).read_text())
    diff = sorted(n for n in B['objects'] if B['objects'][n] != C['objects'].get(n)) + sorted(set(C['objects']) - set(B['objects']))
    rows.append(('geometry byte-identical (co, loops, faces, material index, transforms)',
                 f'{len(B["objects"]) - len(diff)}/{len(B["objects"])} objects, differ={diff[:4]}', not diff))
    chg = sorted(n for n in B['materials'] if n != CFG['material'] and C['materials'].get(n) != B['materials'][n])
    rows.append(('only Matte changed among materials', f'changed={chg}', not chg))
    for v, t in G['views'].items():
        Mb, Mc = masks(bd, bt, v), masks(cd, ct, v)
        b, c = _img(f'{bd}/{bt}_{v}.png'), _img(f'{cd}/{ct}_{v}.png')
        same = np.array_equal(Mb['paint'], Mc['paint'])
        for k in PANELS:
            mk = Mb[k]
            if mk.sum() < G['min_px']:
                continue
            rb, rc = rng(lum(b)[mk]), rng(lum(c)[mk]); rp = CFG.get('photo_range', {}).get(v, {}).get(k)
            prim = CFG['gates']['primary'][k] == v
            ok = rc >= G['range_min_x'] * rb and (rp is None or rc <= rp)
            rows.append((f'{t} {k} range p5-p95{" [primary]" if prim else ""}', f'{rb:.1f} -> {rc:.1f} = {rc / max(rb, 1e-6):.2f}x (>= {G["range_min_x"]}x), photo {rp}', ok))
            cl = float((c[mk].max(1) >= G['clip_level']).mean() * 100)
            rows.append((f'{t} {k} clipped (any channel >= {G["clip_level"]})', f'{cl:.2f}% (<= {G["clip_max_pct"]}%)', cl <= G['clip_max_pct']))
        mp = Mb['paint']
        de = float(np.linalg.norm(lab(np.median(c[mp], 0)) - lab(np.median(b[mp], 0))))
        rows.append((f'{t} median paint colour dE76', f'{np.median(b[mp], 0).round(1).tolist()} -> {np.median(c[mp], 0).round(1).tolist()}: {de:.2f} (<= {G["de_max"]})', de <= G['de_max']))
        npm = Mb['nonpaint'] & Mc['nonpaint']
        dl = np.abs(lum(c) - lum(b))[npm]
        rows.append((f'{t} non-paint pixels (lamps, glass, wheels, trim) |dL|', f'max {dl.max():.2f}, changed>0.5: {int((dl > 0.5).sum())} of {npm.sum()} (<= {G["dl_max"]}); masks equal {same}', dl.max() <= G['dl_max'] and same))
    v = f'c{OWNER_FRAME:02}'
    Mb = masks(bd, bt, v); b, c = _img(f'{bd}/{bt}_{v}.png'), _img(f'{cd}/{ct}_{v}.png')
    dl = np.abs(lum(c) - lum(b))[Mb['nonpaint']]; mp = Mb['paint']
    rows.append((f'owner view frame {OWNER_FRAME}: paint range / non-paint |dL|', f'{rng(lum(b)[mp]):.1f} -> {rng(lum(c)[mp]):.1f}; non-paint max {dl.max():.2f}', dl.max() <= G['dl_max']))
    return rows


def cmd_check(*a):
    rows = gate_rows(*a); bad = 0
    for n, v, ok in rows:
        print(f'{"PASS" if ok else "FAIL"}  {n}: {v}'); bad += not ok
    print(f'{len(rows) - bad}/{len(rows)} PASS'); return 1 if bad else 0


def main(argv):
    if argv[0] == 'build':
        build(argv[1], argv[2] if len(argv) > 2 else 'cand', boot_only='--boot-only' in argv[2:])
    elif argv[0] == 'rear-seam':
        rear_seam(argv[1])
    elif argv[0] == 'render':
        cmd_render(argv[1], argv[2])
    elif argv[0] == 'f0render':
        cmd_f0render(argv[1], argv[2])
    elif argv[0] == 'f0check':
        sys.exit(cmd_f0check(argv[1], argv[2]))
    elif argv[0] == 'shots':
        cmd_shots(argv[1], argv[2], argv[3:])
    elif argv[0] == 'sig':
        cmd_sig(argv[1], argv[2] if len(argv) > 2 else None)
    elif argv[0] == 'photoref':
        cmd_photoref(*argv[1:4])
    elif argv[0] == 'check':
        sys.exit(cmd_check(*argv[1:7]))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    if bpy is not None and '--' in sys.argv:
        main(sys.argv[sys.argv.index('--') + 1:])
    elif bpy is None:
        main(sys.argv[1:])
