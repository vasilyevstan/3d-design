"""R65 cycle 3 packet B finish5 (RULING c3 §2 Packet B; Addendum D: B1 first; then B2): material changes only, no vertex moves.

Every selection is by object, material and position after the last geometry step, never by face index. Numbers are in
agents/ref/finish5.json.
- B1 exhaust tip (Step 180's own overshoot: barrel L 226 against the photos' 160-180). The `exhaust`'s 'Tip bright'
  faces (finish4 B5) are split about the tip's own axis (the principal axis of those faces' vertices; the end is the
  +x end): faces whose centre lies inside the pipe (radius < bore_r) and the inner wall ('Graphite') become 'Tip bore'
  (near black, matt), so the end shows a dark bore of about 77 % of the tip's diameter (the inner roll of the lip
  included, leaving a thin bright rim as in the photos); the outer barrel, the outer lip and the end ring become 'Tip satin', a grey metal tone set so the barrel renders L 170 +- 10 with highlights <= 235 in the
  F0 look. No geometry: the 20 deg angled cut stays out (sub-millimetre, geometry).
- B2 headlamps and indicators (fallback 2: items 1, 3, 4; no crescent, because the bowl's dark sector moves with the
  camera). The `headlamp`'s 'Lens finish' image (finish4, through UV `opticfield`, u = |y|, so both lamps share one image
  and mirror by construction; the build checks mirror <= 0.3 mm) is redrawn with the bowl edge as a smoothstep over
  sd -edge_mm..+edge_mm about finish4's bowl ellipse (no visible outline), bowl and glass tones from lamps.lens.tones and
  finish4's rim kept. The `indicator`'s two rib materials share one rib image; it becomes one continuous shelf profile
  in z (image row -> z through each material's own UV fit): one shelf per pitch_mm, bright at the top and darker
  downward, with a soft drop over drop_mm, in place of finish4's hard line every 0.45 mm.

Run after finish4 and before paint2:

    Blender -b IN.blend --python-exit-code 1 -P finish5.py -- build OUT.blend [VARIANT]
        VARIANT: cand (default) | meas_flat (lens without bowl: gate w's shading reference) | ctl_matt | ctl_move
                 | ctl_sticker | ctl_crescent_flip | ctl_onelamp | ctl_move_lens   (controls, see below)
    Blender -b IN.blend --python-exit-code 1 -P finish5.py -- masks DIR TAG      # B1 key renders, on the input (same geometry)
    Blender -b IN.blend --python-exit-code 1 -P finish5.py -- lampkey DIR TAG    # B2 key: lens / rib pixel class, side, (|y|, z) per pixel
    Blender -b X.blend  --python-exit-code 1 -P paint2.py  -- shots DIR TAG photo-side photo-rear-left-2 photo-rear-left-refined
    Blender -b X.blend  --python-exit-code 1 -P paint2.py  -- shots DIR TAG photo-front silver-front-left
    python3 finish5.py gates DIR MASKDIR MTAG CTAG [CTL_TAG ...]               # B1; exit 3 on any FAIL of the candidate
    ANTARES_PHOTOS=DIR python3 finish5.py gates2 DIR KEYDIR KTAG CTAG [CTL_TAG:ids ...]   # B2; exit 3 on any FAIL

Masks: the barrel is the tip's outer cylinder (face centre radius >= barrel_r); the bore is the end disc of radius
bore_frac x the barrel radius at the end plane (a key disc placed there for the mask render only), cut by whatever
covers it in the view. Gate G-B1: barrel mean L (Rec.601 luma, as the critic's meas.py) within barrel_L and its 99th
percentile <= highlight_max in photo-side and photo-rear-left-2; bore mean L <= bore_L_max in every view that shows
>= bore_min_px of it. Controls: Step 180 (barrel 226) and ctl_matt (the cycle-2 matt tip, 'Alloy') must FAIL;
ctl_move (one tip vertex moved 0.05 mm) must fail the build's no-vertex-move check.

B2 gates (photo-front and silver-front-left, model renders keyed by lampkey; gates.B2 in the json; RULING Addendum F):
a (G-B2a'), mean |dL| against the photo in the critic's lamp boxes at least improve.gain_L below Step 180's render
(improve.ref_tag) per lamp; b, their |left - right|, retired, report only; m, the layout gate: shading-normalised lens L
binned by mirrored (|y|, z), mean |y+ - y-| <= 5; c, no step > 60 L per 0.2 mm across the
disc perimeter; w, the disc edge's 10-90 % width >= 0.8 mm (erf fit to the lens L divided by the meas_flat render, so
the lens's own shading does not count as an edge); d, 4-6 rib peaks in the indicator's vertical profile with contrast
<= 60; e, crescent sector L within 20 of the photo (INFO unless a crescent is admitted). Controls: Step 180 fails a, d,
w; ctl_sticker (crescent with a hard edge) fails a, c, w; ctl_crescent_flip (crescent painted upper-inner) fails e in both
cameras; ctl_onelamp (y < 0 keeps Step 180's lens and ribs) fails m; ctl_move_lens (one lens vertex moved 0.05 mm)
fails the build's no-vertex-move check.
"""
import hashlib, json, os, sys
from pathlib import Path
import numpy as np
try:
    import bpy
except ImportError:
    bpy = None

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE.parents[0] / 'agents' / 'ref' / 'finish5.json').read_text())
CAMS = HERE.parents[0] / 'agents' / 'ref' / 'cameras'
KEYS = {'barrel': (255, 0, 0), 'lip': (0, 255, 0), 'bore': (0, 0, 255)}


def arr(coll, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); coll.foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def srgb2lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def flat_mat(name, srgb, rough, metal):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    c = srgb2lin(srgb); m.diffuse_color = (*[float(x) for x in c], 1.0); m.roughness = rough; m.metallic = metal
    m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = m.diffuse_color; b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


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


def mat_sig(o):
    me = o.data; h = hashlib.sha256(arr(me.polygons, 'material_index', len(me.polygons), np.int64).tobytes())
    h.update(repr([s.name if s else None for s in me.materials]).encode())
    return h.hexdigest()


def tip_frame(o):
    """the tip's faces split by position about its own axis: centre, axis (+x end), face centre radius and axial position"""
    C = CFG['exhaust']; me = o.data; n = len(me.polygons); M = np.array(o.matrix_world)
    names = [s.name if s else '' for s in me.materials]; mi = arr(me.polygons, 'material_index', n, np.int64)
    mn = np.array(names + [''])[np.minimum(mi, len(names))]
    tip = mn == C['from']; assert tip.any(), f'no {C["from"]} faces on {o.name}'
    V = arr(me.vertices, 'co', len(me.vertices), k=3) @ M[:3, :3].T + M[:3, 3]
    vi = np.unique(np.concatenate([np.array(me.polygons[i].vertices) for i in np.nonzero(tip)[0]]))
    P = V[vi]; m0 = P.mean(0); ax = np.linalg.svd(P - m0)[2][0]; ax *= np.sign(ax[0])
    c = arr(me.polygons, 'center', n, k=3) @ M[:3, :3].T + M[:3, 3]; d = c - m0; t = d @ ax
    r = np.linalg.norm(d - np.outer(t, ax), axis=1)
    dv = P - m0; tv = dv @ ax; rv = np.linalg.norm(dv - np.outer(tv, ax), axis=1)
    return dict(m0=m0, ax=ax, r=r, t=t, mn=mn, tip=tip, R=float(rv.max()), t_end=float(tv.max()))


def assign(o, sel, mat):
    me = o.data
    assert me.users == 1, f'{o.name}: shared mesh'
    if not sel.any():
        return 0
    names = [s.name if s else None for s in me.materials]
    if mat.name not in names:
        me.materials.append(mat); names.append(mat.name)
    mi = arr(me.polygons, 'material_index', len(me.polygons), np.int64); mi[sel] = names.index(mat.name)
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
    return int(sel.sum())


# ---------------------------------------------------------------- B2 lamps
def f4():
    sys.path.insert(0, str(HERE))
    import finish4
    return finish4


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def lin2srgb(x):
    x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def bowl_frame(U, Z):
    """the bowl ellipse: normalised radius e, first-order signed distance sd (mm, inside < 0), angle (deg, 0 = outboard, 90 = up)"""
    b = CFG['lamps']['lens']['bowl']; dy, dz = (U - b['y']) / b['ry'], (Z - b['z']) / b['rz']; e = np.hypot(dy, dz)
    gr = np.hypot(dy / b['ry'], dz / b['rz']) / np.maximum(e, 1e-9)
    return e, (e - 1) / np.maximum(gr, 1e-9), np.degrees(np.arctan2(dz, dy))


def crescent_w(e, ang, centre, hard):
    """the controls' dark sector over e_in < e < 1, span_deg about centre: hard (finish4's 0.06 mm) or feathered (feather_mm)"""
    C = CFG['lamps']['crescent']; b = CFG['lamps']['lens']['bowl']; r = 0.5 * (b['ry'] + b['rz'])
    f = (C['sticker_edge_mm'] if hard else C['feather_mm']) / r; fa = np.degrees(f / 0.8)
    da = np.abs((ang - centre + 180) % 360 - 180)
    return smoothstep(C['e_in'] - f, C['e_in'] + f, e) * (1 - smoothstep(1 - f, 1 + f, e)) * (1 - smoothstep(C['span_deg'] / 2 - fa, C['span_deg'] / 2 + fa, da))


def new_image(name, px, w, h):
    im = bpy.data.images.new(name, w, h, alpha=True); im.colorspace_settings.name = 'sRGB'
    im.pixels.foreach_set(px.ravel().astype(np.float32)); im.update(); im.pack()
    return im


def swap_image(mats, old, px, keep_as=None):
    """the materials' texture node `old` -> a new packed image of the same name and size; the old image is kept as keep_as or removed"""
    w, h = old.size; name = old.name
    if keep_as:
        old.name = keep_as
    else:
        old.name = name + ' (old)'
    im = new_image(name, px, w, h)
    for m in mats:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image == old:
                n.image = im
    if not keep_as:
        bpy.data.images.remove(old)
    return im


def side_copy(o, mats, sel_side, suffix):
    """ctl_onelamp: faces on one side that carry `mats` get copies of them (with the current, Step 180 images)"""
    c, nn, mn = f4().faces(o); n = 0
    for m in mats:
        m2 = m.copy(); m2.name = m.name + suffix
        n += assign(o, (mn == m.name) & sel_side(c), m2)
    return n


def lens_mirror(o, front, OF, W, Hh, K):
    """item 3: where each lamp's texels land. Every lens loop's `opticfield` UV is mapped back to (|y|, z) mm and compared with
    the loop's own (|y|, z); returns the mean offset per side and the side-to-side difference (the disc's mirror error)."""
    me = o.data; M = np.array(o.matrix_world); t = OF['texel_mm']; u0, z0 = OF['bbox']['u'][0], OF['bbox']['z'][0]
    uv = arr(me.uv_layers[OF['uv']].data, 'uv', len(me.loops), k=2); lv = arr(me.loops, 'vertex_index', len(me.loops), np.int64)
    P = arr(me.vertices, 'co', len(me.vertices), k=3) @ M[:3, :3].T + M[:3, 3]
    ls = arr(me.polygons, 'loop_start', len(me.polygons), np.int64); lt = arr(me.polygons, 'loop_total', len(me.polygons), np.int64)
    li = np.concatenate([np.arange(a, a + b) for a, b in zip(ls[front], lt[front])]); p = P[lv[li]]; q = uv[li]
    vv = q[:, 1] * K * Hh; tile = np.clip(np.floor(q[:, 1] * K), 0, K - 1)
    imp = np.c_[u0 - t + q[:, 0] * W * t, z0 - t + (vv - tile * Hh) * t]; res = imp - np.c_[np.abs(p[:, 1]), p[:, 2]]
    out = {}
    for s, k in (('y+', p[:, 1] > 0), ('y-', p[:, 1] < 0)):
        out[s] = dict(loops=int(k.sum()), mean=[round(float(x), 4) for x in res[k].mean(0)], max=round(float(np.abs(res[k]).max()), 4))
    out['mirror_mm'] = round(float(np.hypot(*np.subtract(out['y+']['mean'], out['y-']['mean']))), 4)
    return out


def lamps(variant):
    """B2: redraw the headlamp lens image (soft bowl edge, tones) and the indicator rib image (5 soft shelves); controls"""
    D = bpy.data; F4 = f4(); L = CFG['lamps']; C = L['lens']; Cr = L['crescent']; rep = {}
    o = D.objects[C['object']]; c, nn, mn = F4.faces(o); front = mn == C['material']; assert front.any(), 'no lens faces'
    mat = D.materials[C['material']]; old = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
    assert old.name == C['image'], old.name
    OF, W, Hh, U, Z, d, _, _ = F4.lens_grid(o, front); K = old.size[1] // Hh; assert K * Hh == old.size[1] and old.size[0] == W
    R4 = F4.CFG['lens']; wr = 1 - smoothstep(R4['rim_mm'] - R4['rim_soft_mm'], R4['rim_mm'] + R4['rim_soft_mm'], d)
    e, sd, ang = bowl_frame(U, Z); edge = Cr['sticker_edge_mm'] if variant == 'ctl_sticker' else C['edge_mm']
    wb = 1 - smoothstep(-edge, edge, sd) if variant != 'meas_flat' else np.zeros_like(sd)   # meas_flat: no bowl (gate w's shading reference)
    T = {k: srgb2lin(v) for k, v in C['tones'].items()}
    inner = wb[..., None] * T['bowl'] + (1 - wb[..., None]) * T['glass']
    wc = (crescent_w(e, ang, Cr['centre_deg'], True) if variant == 'ctl_sticker' else
          crescent_w(e, ang, Cr['flip_deg'], False) if variant == 'ctl_crescent_flip' else np.zeros_like(e))
    inner = (1 - wc[..., None]) * inner + wc[..., None] * srgb2lin([Cr['tone']] * 3)
    col = wr[..., None] * T['rim'] + (1 - wr[..., None]) * inner
    px = np.tile(np.dstack([lin2srgb(col), np.ones_like(U)]), (K, 1, 1))
    I = L['indicator']; oi = D.objects[I['object']]; rib = [D.materials[n] for n in I['materials']]
    rold = next(n.image for n in rib[0].node_tree.nodes if n.type == 'TEX_IMAGE')
    assert all(rold in [n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'] for m in rib), 'rib materials do not share one image'
    if variant == 'ctl_onelamp':           # y < 0 keeps Step 180's lens and ribs (copies of the materials on the old images)
        rep['onelamp faces'] = dict(lens=side_copy(o, [mat], lambda c: c[:, 1] < 0, ' S180'),
                                    ribs=side_copy(oi, rib, lambda c: c[:, 1] < 0, ' S180'))
    keep = variant == 'ctl_onelamp'
    swap_image([mat], old, px, keep_as=old.name + ' S180' if keep else None)
    rep['lens'] = dict(edge_mm=edge, crescent_texels=int((wc > 0.5).sum()), tiles=K, size=[W, K * Hh])
    rep['mirror'] = lens_mirror(o, front, OF, W, Hh, K)
    # indicator ribs: image row -> z through each rib material's own UV fit (v = a z + b)
    me = oi.data; Mw = np.array(oi.matrix_world); uvn = next(n.uv_map for n in rib[0].node_tree.nodes if n.type == 'UVMAP')
    uv = arr(me.uv_layers[uvn].data, 'uv', len(me.loops), k=2)[:, 1]; lv = arr(me.loops, 'vertex_index', len(me.loops), np.int64)
    P = arr(me.vertices, 'co', len(me.vertices), k=3) @ Mw[:3, :3].T + Mw[:3, 3]
    ci, _, mni = F4.faces(oi); ls = arr(me.polygons, 'loop_start', len(me.polygons), np.int64)
    lt = arr(me.polygons, 'loop_total', len(me.polygons), np.int64); fits = []
    for m in rib:
        f = np.nonzero(mni == m.name)[0]; li = np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in f])
        z = P[lv[li], 2]; v = uv[li]; a, b = np.polyfit(z, v, 1); rms = float(np.sqrt(np.mean((a * z + b - v) ** 2)))
        assert rms < 1e-4, f'{m.name}: rib UV is not linear in z (rms {rms})'
        fits.append((a, b, v.min(), v.max()))
    w, h = rold.size; vr = (np.arange(h) + 0.5) / h
    dist = np.array([np.maximum(0, np.maximum(lo - vr, vr - hi)) for a, b, lo, hi in fits]); pick = dist.argmin(0)
    zr = np.array([(vr[i] - fits[k][1]) / fits[k][0] for i, k in enumerate(pick)])
    p, q = I['pitch_mm'], I['drop_mm'] / (2 * I['pitch_mm']); s = ((zr - I['top_z']) / p) % 1.0
    g = np.where(s < q, 0.5 - 0.5 * smoothstep(0, q, s), np.where(s > 1 - q, 1 - 0.5 * smoothstep(1 - q, 1, s), smoothstep(q, 1 - q, s)))
    tone = (I['lo'] + (I['hi'] - I['lo']) * g) / 255.0
    rpx = np.repeat(np.c_[tone, tone, tone, np.ones(h)][:, None, :], w, axis=1)
    swap_image(rib, rold, rpx, keep_as=rold.name + ' S180' if keep else None)
    rep['ribs'] = dict(rows=h, z=[round(float(zr.min()), 2), round(float(zr.max()), 2)], pitch=p, top_z=I['top_z'],
                       fits=[[round(a, 4), round(b, 4)] for a, b, _, _ in fits])
    return rep


def build(out, variant='cand'):
    D = bpy.data; C = CFG['exhaust']; o = D.objects[C['object']]
    lamp_objs = {CFG['lamps']['lens']['object'], CFG['lamps']['indicator']['object']}
    g0 = geo_sig(); others0 = {x.name: mat_sig(x) for x in D.objects if x.type == 'MESH' and x.name != o.name and x.name not in lamp_objs}
    F = tip_frame(o); inner = (F['tip'] & (F['r'] < C['bore_r'])) | np.isin(F['mn'], C['inner'])
    outer = F['tip'] & ~inner
    if variant == 'ctl_matt':
        bar = D.materials[C['matt_control']]
    else:
        B = dict(C['barrel'])
        if os.environ.get('F5_TIP'):                # tuning sweep only: "r,g,b,roughness"
            v = [float(x) for x in os.environ['F5_TIP'].split(',')]; B.update(srgb=v[:3], roughness=v[3])
        bar = flat_mat(B['material'], B['srgb'], B['roughness'], B['metallic'])
    Bo = C['bore']; bore = flat_mat(Bo['material'], Bo['srgb'], Bo['roughness'], Bo['metallic'])
    rep = dict(variant=variant, axis=[round(float(x), 4) for x in F['ax']], R=round(F['R'], 3), t_end=round(F['t_end'], 3),
               barrel_faces=assign(o, outer, bar), bore_faces=assign(o, inner, bore))
    if variant == 'ctl_move':
        me = o.data; me.vertices[int(np.argmax(arr(me.vertices, 'co', len(me.vertices), k=3)[:, 0]))].co.z += 0.05; me.update()
    rep['B2'] = lamps(variant)
    if rep['B2']['mirror']['mirror_mm'] > 0.3:
        print('FINISH5 FAIL lens mirror:', json.dumps(rep['B2']['mirror']), flush=True); sys.exit(5)
    if variant == 'ctl_move_lens':
        hl = D.objects[CFG['lamps']['lens']['object']]; c, nn, mn = f4().faces(hl)
        f = int(np.nonzero(mn == CFG['lamps']['lens']['material'])[0][0]); me = hl.data
        me.vertices[me.polygons[f].vertices[0]].co.x += 0.05; me.update()
    g1 = geo_sig(); moved = sorted(k for k in g0 if g0[k] != g1.get(k))
    others1 = {x.name: mat_sig(x) for x in D.objects if x.type == 'MESH' and x.name != o.name and x.name not in lamp_objs}
    if moved:
        print('FINISH5 FAIL no-vertex-move:', moved, flush=True); sys.exit(4)
    assert others0 == others1, 'materials changed outside the exhaust, headlamp and indicator'
    rep.update(geometry='unchanged', others='unchanged')
    print('FINISH5', json.dumps(rep), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)


# ---------------------------------------------------------------- masks
def camera(name):
    j = json.loads((CAMS / f'{name}.json').read_text()); S = bpy.context.scene
    cd = bpy.data.cameras.new('f5_' + name); co = bpy.data.objects.new('f5_' + name, cd); S.collection.objects.link(co)
    cd.type = j.get('type', 'PERSP'); cd.lens = j['lens_mm']; cd.sensor_width = j.get('sensor_width_mm') or 36
    cd.sensor_fit = j.get('sensor_fit') or 'HORIZONTAL'; cd.shift_x = j.get('shift_x') or 0; cd.shift_y = j.get('shift_y') or 0
    cd.clip_start = 10; cd.clip_end = 3000
    co.location = j['location']; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = j['rotation_quat_wxyz']
    S.camera = co; S.render.resolution_x = j['width']; S.render.resolution_y = j['height']


def cmd_masks(outdir, tag):
    """(on the finish5 input) flat key renders: barrel (outer cylinder), lip (the rest of the tip's outside), bore (the end disc of bore_frac x R)"""
    D = bpy.data; S = bpy.context.scene; sh = S.display.shading; Path(outdir).mkdir(parents=True, exist_ok=True)
    for m in list(S.timeline_markers):
        S.timeline_markers.remove(m)
    C = CFG['exhaust']; G = CFG['gates']['B1']; o = D.objects[C['object']]
    F = tip_frame(o)                                # run on the input (Step 180): geometry is equal in every variant
    K = {}
    for k, col in list(KEYS.items()) + [('black', (0, 0, 0))]:
        m = D.materials.new('f5key_' + k); m.diffuse_color = (*[c / 255.0 for c in col], 1.0); K[k] = m
    key = np.full(len(F['r']), 'black', dtype=object)
    side = F['tip'] & (F['r'] >= C['barrel_r']) & (F['t'] <= F['t_end'] - C['barrel_end_margin'])
    key[side] = 'barrel'; key[F['tip'] & ~side & (F['r'] >= C['bore_r'])] = 'lip'
    for x in D.objects:
        if x.type != 'MESH':
            continue
        me = x.data
        base = len(me.materials)
        for k in ('black', 'barrel', 'lip', 'bore'):
            me.materials.append(K[k])
        kk = key if x is o else np.full(len(me.polygons), 'black', dtype=object)
        me.polygons.foreach_set('material_index', np.array([base + ('black', 'barrel', 'lip', 'bore').index(s) for s in kk], np.int32)); me.update()
    # the bore key disc at the end plane, radius bore_frac x R
    import bmesh
    from mathutils import Vector
    me = D.meshes.new('f5_bore'); bm = bmesh.new(); ax = Vector([float(x) for x in F['ax']]); ctr = Vector([float(x) for x in F['m0']]) + ax * (F['t_end'] + 0.002)
    u = ax.orthogonal().normalized(); w = ax.cross(u).normalized(); rr = G['bore_frac'] * F['R']
    vs = [bm.verts.new(ctr + float(rr) * (float(np.cos(a)) * u + float(np.sin(a)) * w)) for a in np.linspace(0, 2 * np.pi, 96, endpoint=False)]
    bm.faces.new(vs); bm.to_mesh(me); bm.free(); me.materials.append(K['bore'])
    disc = D.objects.new('f5_bore', me); S.collection.objects.link(disc)
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = False; S.display.render_aa = 'OFF'
    sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0); sh.show_backface_culling = False
    S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    for v in G['views'] + G['report_views']:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_f5mask.png'; bpy.ops.render.render(write_still=True)
        print('MASK', tag, v, flush=True)


def cmd_lampkey(outdir, tag):
    """(on the finish5 input) every pixel of the lamp boxes in the B2 views ray-cast onto the scene: class (1 lens = 'Lens
    finish' faces, 2 rib = the indicator rib materials, 3 other lamp faces, 0 anything else), side, (|y|, z) and the lens
    outline distance d (mm, inside > 0) -> {outdir}/{tag}_lampkey.npz"""
    from mathutils import Vector
    D = bpy.data; S = bpy.context.scene; F4 = f4(); L = CFG['lamps']; Path(outdir).mkdir(parents=True, exist_ok=True)
    ho = D.objects[L['lens']['object']]; io = D.objects[L['indicator']['object']]
    c, nn, mn = F4.faces(ho); lens = mn == L['lens']['material']; sdist = F4.lens_outline(ho, lens)
    ci, _, mni = F4.faces(io); rib = np.isin(mni, L['indicator']['materials'])
    P = []
    for x in (ho, io):
        M = np.array(x.matrix_world); P.append(arr(x.data.vertices, 'co', len(x.data.vertices), k=3) @ M[:3, :3].T + M[:3, 3])
    P = np.concatenate(P); res = {}
    for v in CFG['gates']['B2']['views']:
        camera(v); bpy.context.view_layer.update(); co = S.camera; cd = co.data; W, H = S.render.resolution_x, S.render.resolution_y
        Mc = co.matrix_world; tr, br, bl, tl = [np.array(Mc @ p) for p in cd.view_frame(scene=S)]; org = np.array(co.location)
        Rm = np.array(Mc.to_3x3()); d0 = -((tl - org) @ Rm)[2]; x0, x1 = ((bl - org) @ Rm)[0], ((br - org) @ Rm)[0]
        y0, y1 = ((bl - org) @ Rm)[1], ((tl - org) @ Rm)[1]; UU, VV = [], []
        for s in (1, -1):               # one pixel box per side
            q = P[np.sign(P[:, 1]) == s]; pc = (q - org) @ Rm; f = -pc[:, 2]
            px = (pc[:, 0] / f * d0 - x0) / (x1 - x0) * W; py = (1 - (pc[:, 1] / f * d0 - y0) / (y1 - y0)) * H
            u0, u1 = int(max(px.min() - 4, 0)), int(min(px.max() + 4, W)); v0, v1 = int(max(py.min() - 4, 0)), int(min(py.max() + 4, H))
            if u1 > u0 and v1 > v0:
                a, b = np.meshgrid(np.arange(u0, u1), np.arange(v0, v1)); UU.append(a.ravel()); VV.append(b.ravel())
        U = np.concatenate(UU); V = np.concatenate(VV); k = np.unique(V.astype(np.int64) * W + U, return_index=True)[1]; U, V = U[k], V[k]
        pts = bl[None] + ((U + 0.5) / W)[:, None] * (br - bl)[None] + (1 - (V + 0.5) / H)[:, None] * (tl - bl)[None]
        dirs = pts - org; dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        cls = np.zeros(len(U), np.int8); hit = np.full((len(U), 3), np.nan, np.float32); dg = bpy.context.evaluated_depsgraph_get(); O = Vector(org)
        for i in range(len(U)):
            ok, loc, _, ix, ob, _ = S.ray_cast(dg, O, Vector(dirs[i]))
            if ok and ob.name in (ho.name, io.name):
                hit[i] = loc; cls[i] = 1 if ob.name == ho.name and lens[ix] else 2 if ob.name == io.name and rib[ix] else 3
        dd = np.full(len(U), np.nan, np.float32); m = cls == 1
        dd[m] = sdist(np.abs(hit[m, 1]), hit[m, 2])
        res[v] = dict(U=U.astype(np.int32), V=V.astype(np.int32), cls=cls, side=np.sign(np.nan_to_num(hit[:, 1])).astype(np.int8),
                      u=np.abs(hit[:, 1]), z=hit[:, 2], d=dd)
        print('LAMPKEY', v, 'lens px', int(m.sum()), 'rib px', int((cls == 2).sum()), flush=True)
    np.savez_compressed(f'{outdir}/{tag}_lampkey.npz', **{f'{v}__{k}': x for v in res for k, x in res[v].items()})


# ---------------------------------------------------------------- gates (python3)
def _img(p):
    from PIL import Image
    return np.asarray(Image.open(p).convert('RGB')).astype(float)


def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def kmask(md, mt, v, k, erode):
    from scipy import ndimage as nd
    m = _img(f'{md}/{mt}_{v}_f5mask.png'); z = np.all(np.abs(m - KEYS[k]) < 8, axis=2)
    return nd.binary_erosion(z, iterations=erode) if erode else z


def rows_for(d, t, md, mt):
    G = CFG['gates']['B1']; out = []
    for v in G['views'] + G['report_views']:
        im = luma(_img(f'{d}/{t}_{v}.png')); gated = v in G['views']
        b = kmask(md, mt, v, 'barrel', G['erode']); bL = float(im[b].mean()); hi = float(np.percentile(im[b], 99))
        ok = G['barrel_L'][0] <= bL <= G['barrel_L'][1] and hi <= G['highlight_max']
        out.append((f'B1 barrel L ({v})', f'mean {bL:.0f} (within {G["barrel_L"][0]}-{G["barrel_L"][1]}), p99 {hi:.0f} '
                    f'(<= {G["highlight_max"]}), max {im[b].max():.0f}, {int(b.sum())} px', ok if gated else None))
        q = kmask(md, mt, v, 'bore', G['erode'])
        if q.sum() >= G['bore_min_px']:
            qL = float(im[q].mean())
            out.append((f'B1 bore L ({v})', f'mean {qL:.0f} (<= {G["bore_L_max"]}), p90 {np.percentile(im[q], 90):.0f}, {int(q.sum())} px',
                        qL <= G['bore_L_max']))
        else:
            out.append((f'B1 bore L ({v})', f'{int(q.sum())} px (< {G["bore_min_px"]}: not measured in this view)', None))
    return out


def photo_rows(md, mt):
    """the photos' own barrel and bore tones on the same masks (reference only; the masks are the model's)"""
    G = CFG['gates']['B1']; P = Path(os.environ.get('ANTARES_PHOTOS', HERE.parents[0] / 'agents' / 'ref' / 'photos')); out = []
    for v in G['views'] + G['report_views']:
        f = next(P.glob({'photo-rear-left-refined': 'photo-rear-left'}.get(v, v) + '.*'), None)
        if f is None:
            continue
        im = luma(_img(f)); b = kmask(md, mt, v, 'barrel', G['erode'] + 1); q = kmask(md, mt, v, 'bore', G['erode'])
        out.append(f'photo {v}: barrel mean {im[b].mean():.0f} p99 {np.percentile(im[b], 99):.0f} ({int(b.sum())} px)' +
                   (f', bore mean {im[q].mean():.0f} ({int(q.sum())} px)' if q.sum() >= G['bore_min_px'] else ''))
    return out


def cmd_gates(d, md, mt, ct, *ctl):
    res = rows_for(d, ct, md, mt); bad = 0
    for n, s, ok in res:
        print(f'GATE {"PASS" if ok else "FAIL" if ok is not None else "INFO"} {n} | {s}')
        bad += ok is False
    for c in ctl:
        r = rows_for(d, c, md, mt); f = [n for n, s, ok in r if ok is False]
        print(f'CONTROL {c}: fails {", ".join(f) if f else "NOTHING"}  ({"ok" if f else "BAD: a control must fail"})')
        for n, s, ok in r:
            print(f'    {c} {n} | {s}')
        bad += not f
    for line in photo_rows(md, mt):
        print('REF', line)
    print('ALL GATES PASS' if not bad else f'{bad} FAIL')
    return 3 if bad else 0


# ---------------------------------------------------------------- B2 gates (python3)
def _photo(v):
    P = Path(os.environ.get('ANTARES_PHOTOS', HERE.parents[0] / 'agents' / 'ref' / 'photos'))
    return luma(_img(next(P.glob(v + '.*'))))


def _key(kd, kt, v):
    K = np.load(f'{kd}/{kt}_lampkey.npz'); return {k.split('__')[1]: K[k] for k in K.files if k.startswith(v + '__')}


def _erf_width(x, y):
    """10-90 % width (mm), inner and outer level of an erf step fitted to the profile y(x)"""
    from scipy.optimize import curve_fit
    from scipy.special import erfc
    f = lambda x, a, b, x0, sg: b + (a - b) * 0.5 * erfc((x - x0) / (sg * np.sqrt(2)))
    n = max(2, len(x) // 4); p0 = [y[:n].mean(), y[-n:].mean(), 0.0, 0.3]
    try:
        p, _ = curve_fit(f, x, y, p0=p0, bounds=([0, 0, -0.6, 0.005], [255, 255, 0.6, 2.0]), maxfev=20000)
    except Exception:
        return 0.0, p0[0], p0[1]
    return 2 * 1.2816 * p[3], p[0], p[1]


def _ellipse_sd(u, z):
    b = CFG['lamps']['lens']['bowl']; dy, dz = (u - b['y']) / b['ry'], (z - b['z']) / b['rz']; e = np.hypot(dy, dz)
    gr = np.hypot(dy / b['ry'], dz / b['rz']) / np.maximum(e, 1e-9)
    return e, (e - 1) / np.maximum(gr, 1e-9), np.degrees(np.arctan2(dz, dy))


def b2_rows(d, t, kd, kt):
    """the B2 gate rows of one render tag: (gate id, name, value text, pass/fail/None)"""
    from scipy.spatial import cKDTree
    from scipy.signal import find_peaks
    from scipy import ndimage as nd
    G = CFG['gates']['B2']; out = []
    im = {v: luma(_img(f'{d}/{t}_{v}.png')) for v in G['views']}
    fl = {v: luma(_img(f'{d}/{G["edge"]["norm_tag"]}_{v}.png')) for v in G['views']}   # the same lens without the bowl: divides out the lens shading
    ph = {v: _photo(v) for v in G['views']}
    # G-B2a' (Addendum F, improvement-only): mean |dL| over every pixel of the critic's boxes (photo-front), each lamp at
    # least gain_L below the reference render's (Step 180); the absolute 30 is withdrawn
    Ai = G['improve']; ref = luma(_img(f'{d}/{Ai["ref_tag"]}_photo-front.png')); a = {}
    for n, (x0, y0, x1, y1) in G['boxes'].items():
        P = ph['photo-front'][y0:y1, x0:x1]; a[n] = float(np.abs(im['photo-front'][y0:y1, x0:x1] - P).mean())
        lim = float(np.abs(ref[y0:y1, x0:x1] - P).mean()) - Ai['gain_L']
        out.append(('a', f"G-B2a' mean |dL| {n} (photo-front critic box)", f'{a[n]:.1f} (<= {Ai["ref_tag"]} - {Ai["gain_L"]} = {lim:.1f})', a[n] <= lim))
    dd = abs(a['lampL'] - a['lampR'])     # retired (Addendum F: blind to layout); m is the layout gate
    out.append(('b', 'G-B2b |left - right| mean |dL| (retired, report only)', f'{dd:.1f}', None))
    Pm, E, R, Cc = G['perimeter'], G['edge'], G['ribs'], G['crescent']; okc, okw, okd = [], [], []
    for v in G['views']:
        k = _key(kd, kt, v); L = im[v][k['V'], k['U']]; Lp = ph[v][k['V'], k['U']]; Lf = fl[v][k['V'], k['U']]
        for s, sn in ((1, 'y+'), (-1, 'y-')):
            m = (k['cls'] == 1) & (k['side'] == s) & (k['d'] >= Pm['d_min_mm'])
            if m.sum() < 2000:
                continue
            u, z, l = k['u'][m], k['z'][m], L[m]; tree = cKDTree(np.c_[u, z]); b = CFG['lamps']['lens']['bowl']
            # G-B2c: the perimeter gradient over 2 x half_mm across the ellipse
            g = []
            for th in np.radians(np.arange(-180, 180, Pm['step_deg'])):
                p0 = np.array([b['y'] + b['ry'] * np.cos(th), b['z'] + b['rz'] * np.sin(th)])
                nrm = np.array([np.cos(th) / b['ry'], np.sin(th) / b['rz']]); nrm /= np.linalg.norm(nrm)
                ii = [tree.query_ball_point(p0 + sg * Pm['half_mm'] * nrm, Pm['r_mm']) for sg in (1, -1)]
                if min(len(x) for x in ii) >= 3:
                    g.append(abs(np.median(l[ii[0]]) - np.median(l[ii[1]])))
            if len(g) >= 20:
                gm = float(np.max(g)); okc.append(gm <= Pm['grad_max'])
                out.append(('c', f'G-B2c disc perimeter gradient ({v} {sn})', f'max {gm:.0f} L per {2 * Pm["half_mm"]:g} mm over {len(g)} stations, '
                            f'p95 {np.percentile(g, 95):.0f} (<= {Pm["grad_max"]})', gm <= Pm['grad_max']))
            # item 1: the 10-90 % width of the bowl-to-plate transition: an erf step fitted to the median L by signed ellipse distance
            e, sd, ang = _ellipse_sd(u, z); w = np.abs(sd) <= E['span_mm']
            bins = np.arange(-E['span_mm'], E['span_mm'] + 1e-9, E['bin_mm']); idx = np.digitize(sd[w], bins)
            zc = 0.5 * (bins[1:] + bins[:-1])
            def _prof(x):
                return np.array([np.median(x[w][idx == i]) if (idx == i).sum() >= 20 else np.nan for i in range(1, len(bins))])
            lf = Lf[m]; prof, pph = _prof(l / np.maximum(lf, 1) * np.median(lf[w])), _prof(Lp[m]); ok = ~np.isnan(prof)
            if ok.sum() >= 0.8 * len(zc):
                wd, pin, pout = _erf_width(zc[ok], prof[ok]); okw.append(wd >= E['width_min_mm'])
                wp = _erf_width(zc[ok], pph[ok])
                out.append(('w', f'B2 item 1 disc edge 10-90 % width ({v} {sn})', f'{wd:.2f} mm (>= {E["width_min_mm"]}; erf fit, shading-normalised), bowl {pin:.0f} / plate {pout:.0f}'
                            f' (photo: {wp[0]:.2f} mm, {wp[1]:.0f} / {wp[2]:.0f})', wd >= E['width_min_mm']))
            # G-B2e (crescent only): the flipped crescent's region, model vs photo
            C = CFG['lamps']['crescent']; da = np.abs((ang - C['flip_deg'] + 180) % 360 - 180)
            cm = (e > C['e_in']) & (e < 1) & (da <= C['span_deg'] / 2)
            if cm.sum() >= Cc['min_px']:
                dl = float(l[cm].mean() - Lp[m][cm].mean())
                out.append(('e', f'G-B2e upper-inner sector L vs photo ({v} {sn})', f'model {l[cm].mean():.0f} photo {Lp[m][cm].mean():.0f} '
                            f'd {dl:+.0f} (|d| <= {Cc["dL_max"]}; crescent only)', abs(dl) <= Cc['dL_max']))
        # G-B2m, the layout gate (Addendum F; item 3, same layout both sides): shading-normalised lens L binned by mirrored (|y|, z), mean |y+ - y-|
        Q = G['pair_layout']; mm = (k['cls'] == 1) & (k['d'] >= Pm['d_min_mm'])
        ln = L[mm] / np.maximum(Lf[mm], 1) * np.median(Lf[mm]); key = np.c_[np.floor(k['u'][mm] / Q['bin_mm']), np.floor(k['z'][mm] / Q['bin_mm'])].astype(int)
        med = {}
        for s in (1, -1):
            ss = k['side'][mm] == s; kk, inv = np.unique(key[ss], axis=0, return_inverse=True); inv = inv.ravel()
            cnt = np.bincount(inv); srt = np.argsort(inv); grp = np.split(ln[ss][srt], np.cumsum(cnt)[:-1])
            med[s] = {tuple(kk[i]): float(np.median(grp[i])) for i in range(len(kk)) if cnt[i] >= Q['min_px']}
        both = sorted(set(med[1]) & set(med[-1]))
        if len(both) >= Q['min_bins']:
            pm = float(np.mean([abs(med[1][b] - med[-1][b]) for b in both]))
            out.append(('m', f'G-B2m mirrored lens layout (replaces G-B2b) |y+ - y-| ({v})', f'{pm:.1f} L mean over {len(both)} common {Q["bin_mm"]} mm bins '
                        f'(<= {Q["max"]}; shading-normalised)', pm <= Q['max']))
        # G-B2d: indicator ribs, vertical profile peaks
        for s, sn in ((1, 'y+'), (-1, 'y-')):
            m = (k['cls'] == 2) & (k['side'] == s) & (k['z'] >= R['z'][0]) & (k['z'] <= R['z'][1])
            if m.sum() < R['min_px']:
                continue
            z, l = k['z'][m], L[m]; bins = np.arange(R['z'][0], R['z'][1] + 1e-9, R['bin_mm']); idx = np.digitize(z, bins)
            prof = np.array([np.median(l[idx == i]) if (idx == i).sum() >= 5 else np.nan for i in range(1, len(bins))])
            zc = 0.5 * (bins[1:] + bins[:-1]); ok = ~np.isnan(prof); sm = nd.gaussian_filter1d(np.interp(zc, zc[ok], prof[ok]), 1)
            pk, pr = find_peaks(sm, prominence=R['prominence']); n = len(pk); cmax = float(pr['prominences'].max()) if n else 0.0
            good = R['count'][0] <= n <= R['count'][1] and cmax <= R['contrast_max']; okd.append(good)
            out.append(('d', f'G-B2d indicator ribs ({v} {sn})', f'{n} peaks (prominence >= {R["prominence"]}) at z {np.round(zc[pk], 2).tolist()}, '
                        f'max contrast {cmax:.0f} L (count {R["count"][0]}-{R["count"][1]}, contrast <= {R["contrast_max"]})', good))
    return out


def cmd_gates2(d, kd, kt, ct, *ctl):
    """B2 rows for the candidate (gates a, b, m, c, w, d must pass; e is crescent-only) and controls given as TAG:ids, each of
    which must FAIL every listed gate id (on at least one row of it; for e, on every camera)"""
    bad = 0
    for g, n, s, ok in b2_rows(d, ct, kd, kt):
        if g == 'e':
            ok = None
        print(f'GATE {"PASS" if ok else "FAIL" if ok is not None else "INFO"} {n} | {s}')
        bad += ok is not None and not ok
    for c in ctl:
        tag, ids = c.split(':'); ids = ids.split(','); r = b2_rows(d, tag, kd, kt); need = []
        for g in ids:
            rows = [x for x in r if x[0] == g]
            if g == 'e':
                cams = {}
                for x in rows:
                    cams.setdefault(x[1].split('(')[1].split()[0], []).append(bool(x[3]))
                f = bool(cams) and all(not all(v) for v in cams.values())
            else:
                f = any(x[3] is not None and not x[3] for x in rows)
            need.append((g, f))
        good = all(f for g, f in need)
        print(f'CONTROL {tag}: must fail {ids}: ' + ', '.join(f'{g} {"FAILS" if f else "passes"}' for g, f in need) + f'  ({"ok" if good else "BAD: a control must fail"})')
        for g, n, s, ok in r:
            print(f'    {tag} {n} | {s} | {"pass" if ok else "FAIL" if ok is not None else "-"}')
        bad += not good
    print('ALL B2 GATES PASS' if not bad else f'{bad} FAIL')
    return 3 if bad else 0


def main(argv):
    if argv[0] == 'build':
        build(argv[1], argv[2] if len(argv) > 2 else 'cand')
    elif argv[0] == 'masks':
        cmd_masks(argv[1], argv[2])
    elif argv[0] == 'lampkey':
        cmd_lampkey(argv[1], argv[2])
    elif argv[0] == 'gates':
        sys.exit(cmd_gates(*argv[1:]))
    elif argv[0] == 'gates2':
        sys.exit(cmd_gates2(*argv[1:]))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    if bpy is not None and '--' in sys.argv:
        main(sys.argv[sys.argv.index('--') + 1:])
    elif bpy is None:
        main(sys.argv[1:])
