"""Wheel relief (Catalogue 60, P61): a brighter machined rim lip, darker window walls and a soft backing return.

Finish only, zero geometry. In the owner's side photograph the machined outer lip of each alloy wheel reads brighter
than the spoke dish (rim p90 234.6 L against the model's 203.6) and in the front three-quarter photograph the five
window walls read darker than the model's (owned oblique samples 142.6 against 182.4 L).

`shade_lip_wall` moves two exact face sets to private copies of `Wheel silver` (same flat colour, roughness and metallic)
that read private 1-D ramp images through a new UV map `wheelrelief` (disc and rim had no UV map):
  * lip  - the outboard faces of `rim_F/R` whose radius reaches the band `lip.r_in`..`lip.r_out`; the ramp is Wheel
           silver times a linear gain with smooth shoulders centred on the band edges (u = vertex radius);
  * wall - the faces of `disc_F/R` bounding the five aperture loops (|Ny| < `wall.abs_ny_max`, radius `wall.r_min`..
           `wall.r_max`, grouped by face adjacency, five components per side); the ramp is Wheel silver times a gain
           that fades to none over `wall.fade_mm` toward the outboard edge where the walls meet the untouched disc face
           (u = vertex distance to that edge).
`back_return` composes a soft dark-metal return ring (centre `back.r0`, sigma `back.sigma_r`) into a private copy of
P43's packed backing image, read through the existing `windowdepth` coordinates by a private copy of
`Graphite window depth` on the same 96 faces per wheel back. The ring is weighted by P43's own exposure footprint,
recomputed with windowdepth.py and checked byte-identical against P43's packed image, so it stays inside the visible
openings. Hub, spokes, nuts, tyres and every shared material and old image are untouched. Numbers in
agents/ref/wheelrelief.json.

    Blender -b BASE.blend --python-exit-code 1 -P wheelrelief.py -- build OUT.blend VARIANT [--src BASE.blend]
    Blender -b X.blend    --python-exit-code 1 -P wheelrelief.py -- render OUTDIR TAG [--src X.blend]
    Blender -b X.blend    --python-exit-code 1 -P wheelrelief.py -- sig OUT.json [MUTANT] [--src X.blend]
    python3 wheelrelief.py compare BASE.json CAND.json        # isolation / geometry / material gates

Variants: cand, fallback, identity and the controls mustlose, allsilver80, sector14, blanket, blackback, filledhole.
Mutants: remote, spill, uvswap, offtexel, delface, flip.
"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np
try:
    import bpy
    from mathutils import Vector
except ImportError:                     # `compare` runs in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
REF = HERE.parents[0] / 'agents' / 'ref'
CFG = json.loads((REF / 'wheelrelief.json').read_text())
AXLES = ('F', 'R')
WRITE = [CFG['objects'][k][ax] for k in ('disc', 'rim', 'back') for ax in AXLES]


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def lin2srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def srgb2lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- exact face classes (geometry only)
def mesh_arrays(o):
    me = o.data; nf = len(me.polygons); nl = len(me.loops)
    P = arr(me, 'vertices', 'co', len(me.vertices), k=3)
    ls = arr(me, 'polygons', 'loop_start', nf, np.int64); lt = arr(me, 'polygons', 'loop_total', nf, np.int64)
    lv = arr(me, 'loops', 'vertex_index', nl, np.int64)
    nrm = arr(me, 'polygons', 'normal', nf, k=3); ctr = arr(me, 'polygons', 'center', nf, k=3)
    return P, ls, lt, lv, nrm, ctr


def lip_w(r):
    c = CFG['lip']; s = c['shoulder_mm'] / 2
    return smoothstep(c['r_in'] - s, c['r_in'] + s, r) * (1 - smoothstep(c['r_out'] - s, c['r_out'] + s, r))


def lip_faces(ax):
    """Outboard lip faces of rim_<ax>, both sides: faces whose vertex radius reaches the shouldered band, that face
    outboard (sign(y) * Ny > min_outward_ny) and whose vertices all lie ahead of the dish (|y| >= min_abs_y)."""
    o = bpy.data.objects[CFG['objects']['rim'][ax]]; P, ls, lt, lv, nrm, ctr = mesh_arrays(o)
    cx, cz = CFG['centre_xz'][ax]; rv = np.hypot(P[:, 0] - cx, P[:, 2] - cz); ay = np.abs(P[:, 1])
    s = CFG['lip']['shoulder_mm'] / 2; sel = []
    for f in range(len(ls)):
        vs = lv[ls[f]:ls[f] + lt[f]]
        if (rv[vs].max() > CFG['lip']['r_in'] - s and rv[vs].min() < CFG['lip']['r_out'] + s
                and ay[vs].min() >= CFG['lip']['min_abs_y'] and np.sign(ctr[f, 1]) * nrm[f, 1] > CFG['lip']['min_outward_ny']):
            sel.append(f)
    return np.array(sel, np.int64), rv


def wall_faces(ax):
    """Faces of disc_<ax> bounding the five aperture loops on each side, by face adjacency, and per-vertex distance (mm)
    to the outboard boundary edges they share with untouched outward-facing disc faces."""
    o = bpy.data.objects[CFG['objects']['disc'][ax]]; P, ls, lt, lv, nrm, ctr = mesh_arrays(o); c = CFG['wall']
    cx, cz = CFG['centre_xz'][ax]; r = np.hypot(ctr[:, 0] - cx, ctr[:, 2] - cz)
    cand = (np.abs(nrm[:, 1]) < c['abs_ny_max']) & (r > c['r_min']) & (r < c['r_max'])
    edges = {}
    for f in range(len(ls)):
        vs = lv[ls[f]:ls[f] + lt[f]].tolist()
        for a, b in zip(vs, vs[1:] + vs[:1]):
            edges.setdefault((min(a, b), max(a, b)), []).append(f)
    adj = {}
    for fs in edges.values():
        for a in fs:
            for b in fs:
                if a != b:
                    adj.setdefault(a, set()).add(b)
    seen = set(); comps = []
    for s0 in np.nonzero(cand)[0].tolist():
        if s0 in seen:
            continue
        st = [s0]; seen.add(s0); cc = []
        while st:
            u = st.pop(); cc.append(u)
            for v in adj.get(u, ()):
                if cand[v] and v not in seen:
                    seen.add(v); st.append(v)
        comps.append(sorted(cc))
    sides = {-1: [], 1: []}
    for cc in comps:
        sides[int(np.sign(ctr[cc[0], 1]))].append(cc)
    assert all(len(v) == c['components'] for v in sides.values()), {k: [len(x) for x in v] for k, v in sides.items()}
    for v in sides.values():
        th = [np.degrees(np.ptp(np.unwrap(np.arctan2(ctr[cc, 2] - cz, ctr[cc, 0] - cx)))) for cc in v]
        assert max(th) < 72, th
    wall = np.zeros(len(ls), bool)
    for v in sides.values():
        for cc in v:
            wall[cc] = True
    front = []                                       # outboard boundary edges: wall face | outward-facing untouched face
    for (a, b), fs in edges.items():
        w = [f for f in fs if wall[f]]; u = [f for f in fs if not wall[f]]
        if w and u and all(np.sign(ctr[f, 1]) * nrm[f, 1] > 0 for f in u):
            front.append((a, b))
    A = P[[e[0] for e in front]]; B = P[[e[1] for e in front]]
    vw = np.unique(np.concatenate([lv[ls[f]:ls[f] + lt[f]] for f in np.nonzero(wall)[0]]))
    d = np.full(len(P), np.inf)
    for i in vw:                                      # point-to-segment distance to the outboard edge set
        p = P[i]; ab = B - A; t = np.clip(((p - A) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-18), 0, 1)
        d[i] = np.sqrt((((A + ab * t[:, None]) - p) ** 2).sum(1)).min()
    phases = [float(np.degrees(np.arctan2(ctr[cc, 2].mean() - cz, ctr[cc, 0].mean() - cx))) for cc in sides[-1]]
    return np.nonzero(wall)[0], d, dict(components={k: [len(x) for x in v] for k, v in sides.items()},
                                         front_edges=len(front), window_phase_deg=sorted(round(p, 2) for p in phases))


def back_faces(ax):
    o = bpy.data.objects[CFG['objects']['back'][ax]]
    names = [s.material.name if s.material else '' for s in o.material_slots]
    mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
    return np.nonzero(np.array(names, dtype=object)[mi] == CFG['back']['source_material'])[0]


# ---------------------------------------------------------------- private materials and images
def private(src, name, f=None):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials[src].copy(); m.name = name
    if f is not None:
        m.diffuse_color = tuple(min(1.0, c * f) for c in m.diffuse_color[:3]) + (1.0,)
    return m


def textured(src, name, im, uv):
    """windowdepth.py::back_material pattern: private copy of `src` showing `im` through UV map `uv` (finish kept)."""
    m = private(src, name); m.use_nodes = True; nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = im; tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = uv; nt.links.new(uvn.outputs['UV'], tex.inputs['Vector'])
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.nodes.active = tex
    return m


def ramp_image(name, lin_rows):
    """Float (scene-linear) W x 2 image from a W x 3 linear colour ramp, packed."""
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    W = len(lin_rows); im = bpy.data.images.new(name, W, 2, alpha=False, float_buffer=True)
    px = np.dstack([np.tile(lin_rows[None, :, c], (2, 1)) for c in range(3)] + [np.ones((2, W))])
    im.use_half_precision = False                   # full float on the GPU: identity ramp must equal Wheel silver exactly
    im.pixels.foreach_set(px.ravel().astype(np.float32)); im.file_format = 'OPEN_EXR'; im.update(); im.pack()
    return im


def assign(o, idx, m):
    me = o.data
    names = [s.material.name if s.material else '' for s in o.material_slots]
    if m.name in names:
        slot = names.index(m.name)
    else:
        me.materials.append(m); slot = len(o.material_slots) - 1
    mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64); mi[idx] = slot
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()


def set_uv(o, u):
    """New UV map `wheelrelief` on disc/rim: u per loop, v = 0.5."""
    me = o.data; assert CFG['uv'] not in me.uv_layers and len(me.uv_layers) == 0, (o.name, [x.name for x in me.uv_layers])
    uv = me.uv_layers.new(name=CFG['uv']); me.uv_layers.active = uv; uv.active_render = True
    UV = np.c_[u, np.full(len(u), 0.5)].astype(np.float32); uv.data.foreach_set('uv', UV.ravel())


def shade_lip_wall(lip_gain, wall_gain, sector=None):
    base = np.array(bpy.data.materials[CFG['source_silver']].diffuse_color[:3])
    L = CFG['lip']; W = CFG['wall']; info = {}
    ul = (np.arange(L['width']) + 0.5) / L['width']; rl = L['u_r0'] + ul * (L['u_r1'] - L['u_r0'])
    lip_ramp = base[None, :] * (1 + (lip_gain - 1) * lip_w(rl))[:, None]
    uw = (np.arange(W['width']) + 0.5) / W['width']; dw = uw * W['u_d1']
    wall_ramp = base[None, :] * (1 - (1 - wall_gain) * smoothstep(0.0, W['fade_mm'], dw))[:, None]
    mlip = textured(CFG['source_silver'], L['material'], ramp_image(L['image'], lip_ramp), CFG['uv'])
    mwall = textured(CFG['source_silver'], W['material'], ramp_image(W['image'], wall_ramp), CFG['uv'])
    for ax in AXLES:
        cx, cz = CFG['centre_xz'][ax]
        o = bpy.data.objects[CFG['objects']['rim'][ax]]; assert o.matrix_world.is_identity and not o.modifiers
        idx, rv = lip_faces(ax); lv = arr(o.data, 'loops', 'vertex_index', len(o.data.loops), np.int64)
        if sector is not None:                         # control: keep only lip faces inside +-sector deg of a window
            P, ls, lt, _, nrm, ctr = mesh_arrays(o); _, _, winfo = wall_faces(ax)
            ang = np.degrees(np.arctan2(ctr[idx, 2] - cz, ctr[idx, 0] - cx))
            off = np.min([np.abs((ang - p + 180) % 360 - 180) for p in winfo['window_phase_deg']], axis=0)
            idx = idx[off <= sector]
        set_uv(o, (rv[lv] - L['u_r0']) / (L['u_r1'] - L['u_r0'])); assign(o, idx, mlip)
        o2 = bpy.data.objects[CFG['objects']['disc'][ax]]; assert o2.matrix_world.is_identity and not o2.modifiers
        widx, d, winfo = wall_faces(ax); lv2 = arr(o2.data, 'loops', 'vertex_index', len(o2.data.loops), np.int64)
        dd = np.where(np.isfinite(d), d, 0.0)
        set_uv(o2, np.clip(dd[lv2] / W['u_d1'], 0, 1)); assign(o2, widx, mwall)
        info[ax] = dict(lip_faces=int(len(idx)), wall_faces=int(len(widx)), wall=winfo)
    info['lip_ramp_max_lin'] = [round(float(x), 4) for x in lip_ramp.max(0)]
    info['wall_ramp_min_lin'] = [round(float(x), 4) for x in wall_ramp.min(0)]
    return info


# ---------------------------------------------------------------- backing return (P43 coordinates and footprint)
def p43_footprint():
    """Recompute P43's exposure weight w (per tile, image grid) with windowdepth.py and check it byte-reproduces the packed
    P43 image. Returns (w tiles, tile texel radius grids, mismatch counts)."""
    sys.path.insert(0, str(HERE)); import windowdepth as WD
    im = bpy.data.images[CFG['back']['source_image']]; Wd, Hd = im.size
    px = np.empty(Wd * Hd * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(Hd, Wd, 4)
    t = WD.CFG['texel_mm']; h = WD.CFG['half_mm']; N = int(round(2 * h / t)); assert (Wd, Hd) == (N, 2 * N), (Wd, Hd, N)
    gbase = np.array(bpy.data.materials[WD.CFG['source_material']].diffuse_color[:3])
    tg = np.arange(-h + t / 2, h, t)[:N]; out = {}
    for k, ax in enumerate(AXLES):
        g, E = WD.exposed(ax)
        ii = np.clip(((tg + h) / WD.CFG['ray_texel_mm']).astype(int), 0, len(g) - 1)
        f, w = WD.factor(ax, 'cand', E[np.ix_(ii, ii)])
        mine = np.round(lin2srgb(gbase[None, None, :] * f[..., None]) * 255).astype(int)
        theirs = np.round(px[k * N:(k + 1) * N, :, :3] * 255).astype(int)
        Z, X = np.meshgrid(tg, tg, indexing='ij')
        out[ax] = dict(w=w, f=f, r=np.hypot(X, Z), mismatch=int((mine != theirs).any(-1).sum()))
    return px, N, gbase, out


def back_return(variant='cand'):
    B = CFG['back']; px, N, gbase, fp = p43_footprint(); new = px.copy(); info = {}
    silver = np.array(bpy.data.materials[CFG['source_silver']].diffuse_color[:3])
    for k, ax in enumerate(AXLES):
        tile = new[k * N:(k + 1) * N, :, :3]; lin = srgb2lin(tile); w = fp[ax]['w']; r = fp[ax]['r']
        if variant == 'blackback':
            lin = np.zeros_like(lin)
        elif variant == 'filledhole':
            lin = lin * (1 - w[..., None]) + silver[None, None, :] * w[..., None]
        else:
            G = np.exp(-0.5 * ((r - B['r0']) / B['sigma_r']) ** 2) * (np.abs(r - B['r0']) <= 4 * B['sigma_r'])
            add = B['peak_factor'][ax] * G * w
            lin = lin + gbase[None, None, :] * add[..., None]
            info[ax + '_support_texels'] = int((add > 0).sum())
        sup = np.abs(lin - srgb2lin(tile)).max(-1) > 0
        q = np.round(lin2srgb(lin) * 255) / 255
        tile[sup] = q[sup]; new[k * N:(k + 1) * N, :, :3] = tile
        info[ax] = dict(p43_mismatch_texels=fp[ax]['mismatch'], changed_texels=int(sup.sum()),
                        exposed_mm2=round(float((w >= 0.999).sum()) * (CFG['back'].get('texel_mm', 0.02)) ** 2, 3))
    old = bpy.data.images.get(B['image'])
    if old:
        bpy.data.images.remove(old)
    src = bpy.data.images[B['source_image']]
    im = bpy.data.images.new(B['image'], src.size[0], src.size[1], alpha=False)
    im.colorspace_settings.name = src.colorspace_settings.name
    im.pixels.foreach_set(new.ravel().astype(np.float32)); im.update(); im.pack()
    m = textured(B['source_material'], B['material'], im, B['uv'])
    if variant == 'blackback':
        pass                                            # keeps the private metallic: black colour, same finish
    for ax in AXLES:
        o = bpy.data.objects[CFG['objects']['back'][ax]]; me = o.data
        assert me.uv_layers.active and me.uv_layers.active.name == B['uv'] and len(me.uv_layers) == 1
        idx = back_faces(ax); assign(o, idx, m); info[ax]['faces'] = int(len(idx))
    return info


# ---------------------------------------------------------------- controls
def all_silver(name, f=None, colour=None, rough=None, metal=None, split=None):
    if split:                                         # blanket: |Ny| >= .8 -> split[0], |Ny| < .8 -> split[1]
        ma, mb = private(CFG['source_silver'], name + ' A', split[0]), private(CFG['source_silver'], name + ' B', split[1])
    else:
        m = private(CFG['source_silver'], name, f)
        if colour is not None:
            m.diffuse_color = (colour, colour, colour, 1.0)
        if rough is not None:
            m.roughness = rough
        if metal is not None:
            m.metallic = metal
    n = 0
    for k in ('disc', 'rim'):
        for ax in AXLES:
            o = bpy.data.objects[CFG['objects'][k][ax]]; me = o.data; nf = len(me.polygons)
            names = [s.material.name if s.material else '' for s in o.material_slots]
            mi = arr(me, 'polygons', 'material_index', nf, np.int64)
            sel = np.array(names, dtype=object)[mi] == CFG['source_silver']
            if split:
                ny = np.abs(arr(me, 'polygons', 'normal', nf, k=3)[:, 1])
                assign(o, np.nonzero(sel & (ny >= 0.8))[0], ma); assign(o, np.nonzero(sel & (ny < 0.8))[0], mb)
            else:
                assign(o, np.nonzero(sel)[0], m)
            n += int(sel.sum())
    return n


def black_back():
    m = private('Graphite', 'Graphite black control'); m.diffuse_color = (0, 0, 0, 1)
    for ax in AXLES:
        o = bpy.data.objects[CFG['objects']['back'][ax]]; assign(o, back_faces(ax), m)


def cmd_build(out, variant, save=True):
    info = dict(variant=variant)
    if variant in ('cand', 'sector14', 'blackback', 'filledhole'):
        info['lip_wall'] = shade_lip_wall(CFG['lip']['gain'], CFG['wall']['gain'], 14.0 if variant == 'sector14' else None)
        info['back'] = back_return(variant if variant in ('blackback', 'filledhole') else 'cand')
    elif variant == 'fallback':                          # P61b: wall-only retry, lip and backing as cand
        info['lip_wall'] = shade_lip_wall(CFG['lip']['gain'], CFG['fallback']['wall_gain'])
        info['back'] = back_return('cand')
    elif variant == 'identity':
        info['lip_wall'] = shade_lip_wall(1.0, 1.0)
        B = CFG['back']; keep = dict(B['peak_factor']); B['peak_factor'] = {'F': 0.0, 'R': 0.0}
        info['back'] = back_return('cand'); B['peak_factor'] = keep
    elif variant == 'mustlose':
        info['faces'] = all_silver('Wheel chalk control', colour=CFG['control_white_linear'], rough=0.9, metal=0.0); black_back()
    elif variant == 'allsilver80':
        info['faces'] = all_silver('Wheel silver x0.80 control', f=0.8)
    elif variant == 'blanket':
        info['faces'] = all_silver('Wheel blanket control', split=(1.24, 0.73))
    else:
        sys.exit(f'unknown variant {variant}')
    print('INFO wheelrelief', json.dumps(info), flush=True)
    if not save:
        return
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, flush=True)


# ---------------------------------------------------------------- renders (saved look), IDs and class masks
def cam_json(name):
    if name in CFG['extra_cameras']:
        return dict(CFG['extra_cameras'][name])
    return json.loads((REF / 'cameras' / f'{name}.json').read_text())


def camera(name):
    j = cam_json(name); S = bpy.context.scene
    cd = bpy.data.cameras.new('wr_' + name); co = bpy.data.objects.new('wr_' + name, cd); S.collection.objects.link(co)
    cd.type = 'PERSP'; cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36
    cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'; cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0
    cd.clip_start = 10 if name != 'owner55' else 0.1; cd.clip_end = 3000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']
    return co


def class_faces():
    """{object name: {class: face indices}} from geometry only (identical in base and every variant)."""
    out = {}
    for ax in AXLES:
        out[CFG['objects']['rim'][ax]] = {'lip': lip_faces(ax)[0]}
        out[CFG['objects']['disc'][ax]] = {'wall': wall_faces(ax)[0]}
        o = bpy.data.objects[CFG['objects']['back'][ax]]; me = o.data; nf = len(me.polygons)
        nrm = arr(me, 'polygons', 'normal', nf, k=3); ctr = arr(me, 'polygons', 'center', nf, k=3)
        out[o.name] = {'back': np.nonzero((np.sign(ctr[:, 1]) * nrm[:, 1] > 0.99) & (np.abs(np.abs(ctr[:, 1]) - 23.55) < 0.02))[0]}
    return out


CLASS_RGB = {'lip': (1, 0, 0), 'wall': (0, 1, 0), 'back': (0, 0, 1), 'silver': (1, 1, 0), 'nut': (1, 0, 1), 'tyre': (0, 1, 1),
             'backother': (0.5, 0.5, 1)}


def cmd_render(outdir, tag):
    S = bpy.context.scene; sh = S.display.shading; out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, shadows=sh.show_shadows, cavity=sh.show_cavity, view=S.view_settings.view_transform)
    assert look == dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
                        shadows=False, cavity=False, view='Standard'), look
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; sh.background_type = 'WORLD'
    mk = {m.frame: m.camera for m in S.timeline_markers}; shots = []
    for f in CFG['marker_frames']:
        def go(f=f):
            S.frame_set(f); S.camera = mk[f]; S.render.resolution_x, S.render.resolution_y = 1440, 893
        shots.append((f'c{f:02}', go))
    for v in CFG['views']:
        shots.append((v, lambda v=v: camera(v)))

    def render(name, suffix=''):
        S.render.filepath = str(out / f'{tag}_{name}{suffix}.png'); bpy.ops.render.render(write_still=True)

    for name, go in shots:
        for m in list(S.timeline_markers) if not name.startswith('c') else []:
            S.timeline_markers.remove(m)
        go(); render(name); print('RENDER', tag, name, flush=True)
    tubs = [o for o in bpy.data.objects if 'tub' in o.name.lower() and not o.hide_render]
    for o in tubs:
        o.hide_render = True
    for v in ('photo-front', 'photo-side'):
        camera(v); render(v, '_tubhidden')
    for o in tubs:
        o.hide_render = False
    (out / f'{tag}_tubhidden.json').write_text(json.dumps([o.name for o in tubs]))
    # first-hit object IDs (AA off)
    meshes = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render)
    keep = {o.name: tuple(o.color) for o in bpy.data.objects}
    sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_specular_highlight = False; sh.background_type = 'VIEWPORT'
    sh.background_color = (0, 0, 0); S.display.render_aa = 'OFF'
    for i, n in enumerate(meshes):
        bpy.data.objects[n].color = tuple(float(srgb2lin(v / 255)) for v in (4 * (i % 60 + 1), 40 + 40 * (i // 60), 80)) + (1,)
    for name, go in shots:
        go(); render(name, '_ids')
    (out / f'{tag}_ids.json').write_text(json.dumps(meshes))
    for n, c in keep.items():
        bpy.data.objects[n].color = c
    # geometry classes (AA off = first hit, AA16 = coverage)
    cf = class_faces()
    for m in bpy.data.materials:
        m.diffuse_color = (0, 0, 0, 1)
    mats = {}
    for k, c in CLASS_RGB.items():
        m = bpy.data.materials.new('cls ' + k); m.diffuse_color = tuple(c) + (1,); mats[k] = m
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data; nf = len(me.polygons)
        if o.name in cf:
            k0 = 'silver' if not o.name.startswith('wheel_back') else 'backother'
            me.materials.append(mats[k0]); s0 = len(o.material_slots) - 1; mi = np.full(nf, s0, np.int64)
            for k, idx in cf[o.name].items():
                me.materials.append(mats[k]); mi[idx] = len(o.material_slots) - 1
            me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
        elif o.name.startswith(('nut', 'tyre_')):
            k = 'nut' if o.name.startswith('nut') else 'tyre'
            me.materials.append(mats[k]); me.polygons.foreach_set('material_index', np.full(nf, len(o.material_slots) - 1, np.int32)); me.update()
    sh.color_type = 'MATERIAL'
    for aa, suf in (('OFF', '_cls'), ('16', '_cov')):
        S.display.render_aa = aa
        for name, go in shots:
            go(); render(name, suf)
    print('RENDERED', tag, flush=True)


# ---------------------------------------------------------------- signatures and isolation gates
def mesh_sig(o):
    me = o.data; nf = len(me.polygons)
    return dict(co=arr(me, 'vertices', 'co', len(me.vertices), k=3), lv=arr(me, 'loops', 'vertex_index', len(me.loops), np.int64),
                ls=arr(me, 'polygons', 'loop_start', nf, np.int64), fn=arr(me, 'polygons', 'normal', nf, k=3))


def topo(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    r = (sum(e.is_boundary for e in bm.edges), sum(not e.is_manifold for e in bm.edges)); bm.free(); return r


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
                    try:
                        h.update(repr(tuple(i.default_value)).encode())
                    except TypeError:
                        h.update(repr(i.default_value).encode())
        for l in m.node_tree.links:
            h.update((l.from_node.name + l.from_socket.identifier + l.to_node.name + l.to_socket.identifier).encode())
    return h.hexdigest()


def img_sig(im):
    a = np.empty(im.size[0] * im.size[1] * im.channels, np.float32); im.pixels.foreach_get(a)
    return hashlib.sha256(a.tobytes() + repr((tuple(im.size), im.colorspace_settings.name)).encode()).hexdigest()


def face_mats(o):
    names = [s.material.name if s.material else '' for s in o.material_slots] or ['']
    mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
    return np.array(names, dtype=object)[mi]


def uv_sig(o):
    me = o.data; h = hashlib.sha256()
    for u in me.uv_layers:
        a = np.empty(len(me.loops) * 2, np.float32); u.data.foreach_get('uv', a); h.update(u.name.encode() + a.tobytes())
    return dict(layers=[u.name for u in me.uv_layers], active=me.uv_layers.active.name if me.uv_layers.active else None,
                hash=h.hexdigest())


def obj_sig(o, dg):
    h = hashlib.sha256()
    if o.type == 'MESH':
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); h.update(a.tobytes())
        b = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', b); h.update(b.tobytes())
        c = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', c); h.update(c.tobytes())
        oe.to_mesh_clear()
        h.update(repr(face_mats(o).tolist()).encode() if len(o.data.polygons) else b'')
        h.update(repr([s.material.name if s.material else None for s in o.material_slots]).encode())
        h.update(json.dumps(uv_sig(o)).encode())
    h.update(np.array(o.matrix_world).tobytes()); h.update(repr((o.hide_render, o.parent.name if o.parent else None)).encode())
    return h.hexdigest()


def return_offsupport(cand_name, src_name, ax_tiles=True):
    """Texels of the return image that must equal P43's image: |r - r0| > 4 sigma, or outside P43's exposure footprint
    (recomputed weight w == 0; an 8-bit colour test misses partial-weight texels whose P43 value rounds to Graphite x 1).
    Returns count of differing texels there (None if the return image is absent)."""
    im = bpy.data.images.get(cand_name); src = bpy.data.images.get(src_name)
    if im is None or src is None:
        return None
    W, H = src.size; N = W; a = np.empty(W * H * 4, np.float32); b = np.empty(W * H * 4, np.float32)
    im.pixels.foreach_get(a); src.pixels.foreach_get(b); a = a.reshape(H, W, 4); b = b.reshape(H, W, 4)
    t = 0.02; h = N * t / 2; tg = np.arange(-h + t / 2, h, t)[:N]; Z, X = np.meshgrid(tg, tg, indexing='ij'); r = np.hypot(X, Z)
    fp = p43_footprint()[3]; B = CFG['back']; bad = 0
    for k, ax in enumerate(AXLES):
        ta, tb = a[k * N:(k + 1) * N, :, :3], b[k * N:(k + 1) * N, :, :3]
        outside = (np.abs(r - B['r0']) > 4 * B['sigma_r']) | (fp[ax]['w'] <= 0)
        bad += int(((np.round(ta * 255) != np.round(tb * 255)).any(-1) & outside).sum())
    return bad


def mutate(kind):
    if kind == 'remote':                                  # 0.01 mm move of a body vertex far from the wheels
        b = bpy.data.objects['body'].data; P = arr(b, 'vertices', 'co', len(b.vertices), k=3)
        b.vertices[int(np.argmax(P[:, 2]))].co.z += 0.01; b.update()
    elif kind == 'spill':                                 # shared Matte edited
        m = bpy.data.materials['Matte']; m.diffuse_color = tuple(c * 0.9 for c in m.diffuse_color[:3]) + (1.0,)
    elif kind == 'uvswap':                                # a second UV map made active on a wheel back
        me = bpy.data.objects[CFG['objects']['back']['F']].data; u = me.uv_layers.new(name='mutant'); me.uv_layers.active = u
    elif kind == 'offtexel':                              # one return-image texel near the hub (outside the ring support)
        im = bpy.data.images[CFG['back']['image']]; W, H = im.size; a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a)
        a = a.reshape(H, W, 4); a[W // 2, W // 2, :3] = 0.5; im.pixels.foreach_set(a.ravel()); im.update()
    elif kind == 'delface':
        import bmesh
        me = bpy.data.objects[CFG['objects']['disc']['F']].data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[int(wall_faces('F')[0][0])]], context='FACES_ONLY'); bm.to_mesh(me); bm.free(); me.update()
    elif kind == 'flip':                                  # flip one small wall sliver of disc_F
        import bmesh
        me = bpy.data.objects[CFG['objects']['disc']['F']].data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        w = wall_faces('F')[0]; ar = [bm.faces[int(i)].calc_area() for i in w]
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[int(w[int(np.argmin(ar))])]]); bm.to_mesh(me); bm.free(); me.update()
    else:
        sys.exit(f'unknown mutant {kind}')


def cmd_sig(out_json, kind=None):
    if kind:
        mutate(kind)
    dg = bpy.context.evaluated_depsgraph_get(); objs = {o.name: o for o in bpy.data.objects}
    xs = [(o.matrix_world @ Vector(c)).x for o in objs.values() if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    arrays = {}; cf = class_faces() if kind != 'delface' else {}
    for n in WRITE:
        o = objs[n]; s = mesh_sig(o)
        arrays.update({f'{k}_{n}': v for k, v in s.items()}); arrays[f'mat_{n}'] = face_mats(o).astype(str)
        for k, idx in cf.get(n, {}).items():
            arrays[f'cls_{n}'] = idx
    np.savez_compressed(str(out_json) + '.npz', **arrays)

    def ext(n, i):
        P = arr(objs[n].data, 'vertices', 'co', len(objs[n].data.vertices), k=3); return float(P[:, i].max() - P[:, i].min())

    def ymax(n):
        P = arr(objs[n].data, 'vertices', 'co', len(objs[n].data.vertices), k=3); return float(np.abs(P[:, 1]).max())
    sig = dict(objects={n: obj_sig(x, dg) for n, x in objs.items()}, materials={m.name: mat_sig(m) for m in bpy.data.materials},
               images={i.name: img_sig(i) for i in bpy.data.images if i.size[0] > 0},
               uv={n: uv_sig(objs[n]) for n in WRITE}, length=max(xs) - min(xs),
               topo={n: topo(objs[n]) for n in WRITE},
               dish={ax: ymax('rim_' + ax) - ymax('disc_' + ax) for ax in AXLES},
               tyre_span={ax: ext('tyre_' + ax, 0) for ax in AXLES},
               return_offsupport=return_offsupport(CFG['back']['image'], CFG['back']['source_image']))
    Path(out_json).write_text(json.dumps(sig, indent=0)); print('SIG', out_json, kind, flush=True)


ALLOWED = {'disc': (('Wheel silver', None), 'wall'), 'rim': (('Wheel silver', None), 'lip'),
           'back': (('Graphite window depth', None), 'back')}


def compare(bj, cj):
    """Rows (name, value, pass) for candidate signature cj against base bj."""
    B, C = json.loads(Path(bj).read_text()), json.loads(Path(cj).read_text())
    b, c = np.load(bj + '.npz', allow_pickle=False), np.load(cj + '.npz', allow_pickle=False); rows = []
    out = sorted(n for n in B['objects'] if n not in WRITE)
    diff = [n for n in out if B['objects'][n] != C['objects'].get(n)]
    rows.append(('objects outside write set hash-identical (evaluated mesh, normals, materials, UVs)', f'{len(out) - len(diff)}/{len(out)} identical, differ={diff[:4]}', not diff))
    extra = sorted(set(C['objects']) ^ set(B['objects'])); rows.append(('no new or removed objects', str(extra), not extra))
    chg = sorted(n for n in B['materials'] if C['materials'].get(n) != B['materials'][n])
    rows.append(('existing materials unchanged (no shared edits)', f'changed={chg}', not chg))
    ichg = sorted(n for n in B['images'] if C['images'].get(n) != B['images'][n])
    rows.append(('existing images pixel-identical', f'changed={ichg}', not ichg))
    for n in WRITE:
        kind = 'disc' if n.startswith('disc') else 'rim' if n.startswith('rim') else 'back'
        same_t = b[f'co_{n}'].shape == c[f'co_{n}'].shape and np.array_equal(b[f'ls_{n}'], c[f'ls_{n}'])
        rows.append((f'{n} topology (vertex/face counts, loop starts) identical',
                     f"verts {len(b[f'co_{n}'])} -> {len(c[f'co_{n}'])}, faces {len(b[f'ls_{n}'])} -> {len(c[f'ls_{n}'])}", same_t))
        if b[f'co_{n}'].shape == c[f'co_{n}'].shape:
            d = np.abs(b[f'co_{n}'] - c[f'co_{n}']).max(1); mv = int((d > 0).sum()); dm = float(d.max())
        else:
            mv, dm = -1, float('nan')
        rows.append((f'{n} moved vertices', f'{mv} (max {dm:.4g} mm)', mv == 0))
        if b[f'fn_{n}'].shape == c[f'fn_{n}'].shape and np.array_equal(b[f'lv_{n}'], c[f'lv_{n}']):
            fl = int((np.abs(b[f'fn_{n}'] - c[f'fn_{n}']).max(1) > 1e-6).sum()); ok = fl == 0
        else:
            fl, ok = 'loop order/count changed', False
        rows.append((f'{n} face normals and loop order identical', f'changed faces {fl}', ok))
        rows.append((f'{n} open/nonmanifold edges', f"{B['topo'][n]} -> {C['topo'][n]}", B['topo'][n] == C['topo'][n]))
        if len(b[f'mat_{n}']) == len(c[f'mat_{n}']) and f'cls_{n}' in b.files:
            fb, fc = b[f'mat_{n}'], c[f'mat_{n}']; ch = np.nonzero(fb != fc)[0]
            src = ALLOWED[kind][0][0]; cls = set(b[f'cls_{n}'].tolist())
            ok = bool(all(fb[i] == src for i in ch)) and bool(all(i in cls for i in ch)) and len(set(fc[ch].tolist())) <= 1
            rows.append((f'{n} material moves only {src} -> one private copy, only on frozen {ALLOWED[kind][1]} faces',
                         f'{len(ch)} faces moved to {sorted(set(fc[ch].tolist()))}; inside mask {sum(i in cls for i in ch)}/{len(ch)}', ok))
        else:
            rows.append((f'{n} material moves only on frozen faces', 'face count changed or class mask missing', False))
        bu, cu = B['uv'][n], C['uv'][n]
        if kind == 'back':
            ok = bu == cu
            rows.append((f'{n} UV unchanged (active windowdepth, data hash)', f"{bu['layers']}/{bu['active']} -> {cu['layers']}/{cu['active']}, data same {bu['hash'] == cu['hash']}", ok))
        else:
            ok = bu['layers'] == [] and cu['layers'] in ([], ['wheelrelief'])
            rows.append((f'{n} UV: none before, at most the one private map after', f"{bu['layers']} -> {cu['layers']}", ok))
    for ax in AXLES:
        rows.append((f'rim dish {ax} mm (0.719)', f"{B['dish'][ax]:.4f} -> {C['dish'][ax]:.4f}", abs(B['dish'][ax] - C['dish'][ax]) < 1e-9))
        rows.append((f'tyre span {ax} mm (19.332)', f"{B['tyre_span'][ax]:.4f} -> {C['tyre_span'][ax]:.4f}",
                     abs(B['tyre_span'][ax] - C['tyre_span'][ax]) < 1e-9))
    rows.append(('car length mm', f"{B['length']:.4f} -> {C['length']:.4f}", abs(B['length'] - C['length']) < 1e-9 and abs(C['length'] - 150) < 0.05))
    ro = C.get('return_offsupport')
    rows.append(('return image equals P43 image off the ring support', f'{ro} texels differ' if ro is not None else 'no return image', ro in (None, 0)))
    return rows


def check_src(a):
    if '--src' in a:
        want = str(Path(a[a.index('--src') + 1]).resolve()); have = str(Path(bpy.data.filepath).resolve())
        assert have == want, (have, want); print('SRC', have, flush=True)
        del a[a.index('--src'):a.index('--src') + 2]
    return a


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'compare':
        rows = compare(a[1], a[2])
        for n, v, k in rows:
            print('GATE', 'PASS' if k else 'FAIL', n, '|', v)
        sys.exit(0 if all(k for *_, k in rows) else 3)
    a = check_src(a)
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'preflight':                             # unsaved: build in memory, render the exact look
        cmd_build(None, a[3] if len(a) > 3 else 'cand', save=False); cmd_render(a[1], a[2])
    elif a[0] == 'render':
        cmd_render(a[1], a[2])
    elif a[0] == 'sig':
        cmd_sig(a[1], a[2] if len(a) > 2 else None)
    else:
        sys.exit('usage: build OUT.blend [variant] | preflight OUTDIR TAG [variant] | render OUTDIR TAG | sig OUT.json [mutant] | compare BASE.json CAND.json')
