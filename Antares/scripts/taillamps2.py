"""Rear lamp lens colours (R65 catalogue C65-03 and C65-04): smoked reds, a darker smoked middle tier, one bright red
tip on the outer unit's top tier, and the inner (lid) unit's middle bar in the panel black.

Colour only: face materials and slots on `tail_lamp_p1_lens` and `tail_panel_p1_lens`, plus the pixels of the
outer unit's private 'Lamp smoke frame field' image (Step 150). No vertex, edge or face is added, moved or removed;
the bright tip is a set of existing top-tier faces. Numbers, the photograph band measures and the base check are in
agents/ref/taillamps2.json.

    Blender -b BASE.blend --python-exit-code 1 -P taillamps2.py -- build OUT.blend [cand|ctl_pale|ctl_bar|ctl_bigtip]
    Blender -b X.blend    --python-exit-code 1 -P taillamps2.py -- render OUTDIR TAG [view,view,...]
    Blender -b X.blend    --python-exit-code 1 -P taillamps2.py -- manifest OUT.json
    Blender -b X.blend    --python-exit-code 1 -P taillamps2.py -- hash      # print the two lens hashes (geometry, full)
    python3 taillamps2.py photoref PHOTODIR                  # measure the photographs in the traced rectangles (once)
    python3 taillamps2.py gates BASEDIR BASETAG CANDDIR CANDTAG BASE_MANIFEST CAND_MANIFEST

build refuses a base whose two lens meshes (geometry and face materials) do not hash to Step 161's.
render writes TAG_<view>.png (the saved Workbench look) and TAG_<view>_id.png (8-bit Raw flat pass: R = |y|, G = z,
B = band id; see BANDS) for every view.
Controls (each must fail a gate): ctl_pale (the middle tier made paler than Step 161), ctl_bar (the lid bar kept
and widened into the red slats), ctl_bigtip (the tip over the whole inboard half of the top tier).
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
try:
    import bpy
except ImportError:                     # photoref / gates run in plain python
    bpy = None

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REF = ROOT / 'agents' / 'ref'
CFG = json.loads((REF / 'taillamps2.json').read_text())
OUTER, PANEL = 'tail_lamp_p1_lens', 'tail_panel_p1_lens'
REDS = ('Lamp red v2', 'Lamp red tier v2')
MID = ('Lamp smoke frame', 'Lamp smoke block', 'Lamp smoke frame field')
# band ids in the flat pass (B channel = id / 16); P_panel = the black panel beside the lid unit
BANDS = {1: 'O_top', 2: 'O_mid', 3: 'O_strip', 4: 'O_bot', 5: 'P_top', 6: 'P_bar', 7: 'P_bot', 8: 'P_panel'}
U0, U1, Z0, Z1 = 8.0, 28.0, 18.0, 28.0


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def faces(o):
    me = o.data; n = len(me.polygons)
    names = np.array([s.material.name if s.material else '' for s in o.material_slots] or [''], dtype=object)
    mi = arr(me, 'polygons', 'material_index', n, np.int64)
    return names[mi], arr(me, 'polygons', 'center', n, k=3), mi


def band_ids(o):
    """Band id per face (0 = none). Tier limits from the Step 144/145 cuts: top red above z_top, bottom red below z_bot."""
    nm, c, _ = faces(o); z = c[:, 2]; b = CFG['bands']; ids = np.zeros(len(nm), np.int64)
    red = np.array([any(str(x).startswith(r) for r in REDS) for x in nm], bool)
    if o.name == OUTER:
        ids[red & (z >= b['z_top'])] = 1; ids[np.isin(nm, MID + ('Lamp smoke frame dark', 'Lamp smoke block dark'))] = 2
        ids[nm == 'Lamp sep light'] = 3; ids[red & (z <= b['z_bot'])] = 4
        ids[nm == 'Lamp red tip'] = 1
    else:
        u = np.abs(c[:, 1]); unit = (u >= b['panel_u'][0]) & (u <= b['panel_u'][1])
        nx = arr(o.data, 'polygons', 'normal', len(nm), k=3)[:, 0]
        ids[(nm == 'Graphite') & (nx > 0.7) & (u <= b['panel_u'][1])] = 8
        ids[unit & red & (z >= b['z_top'])] = 5; ids[unit & red & (z <= b['z_bot'])] = 7
        ids[unit & (z > b['z_bot']) & (z < b['z_top'])] = 6
    return ids


def lens_hash(o):
    me = o.data; h = hashlib.sha256()
    h.update(arr(me, 'vertices', 'co', len(me.vertices), np.float32, 3).tobytes())
    h.update(arr(me, 'loops', 'vertex_index', len(me.loops), np.int64).tobytes())
    h.update(arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64).tobytes())
    geo = h.hexdigest(); nm, _, _ = faces(o); h.update('|'.join(nm).encode())
    return geo, h.hexdigest()


def srgb2lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def slot(me, mat):
    for i, m in enumerate(me.materials):
        if m == mat:
            return i
    me.materials.append(mat); return len(me.materials) - 1


def mat_copy(src, name, srgb):
    m = bpy.data.materials.get(name) or src.copy(); m.name = name
    m.diffuse_color = (*srgb2lin(srgb), 1.0)
    return m


# ---------------------------------------------------------------- build
def cmd_build(out, variant='cand'):
    P = CFG['palette']; base = CFG['base']
    lo, pa = bpy.data.objects[OUTER], bpy.data.objects[PANEL]
    for o in (lo, pa):
        g, full = lens_hash(o)
        if full != base[o.name]:
            sys.exit(f'REFUSED: {o.name} is not the Step 161 lens (hash {full[:12]})')
    # outer unit: reds, middle tier, tip
    nm, c, mi = faces(lo); u = np.abs(c[:, 1]); z = c[:, 2]; me = lo.data
    reds = {n: mat_copy(bpy.data.materials[n], n + ' smoked', P[n]) for n in REDS}
    mid = {n: P['mid_pale'][n] if variant == 'ctl_pale' else P['mid'][n] for n in MID[:2]}
    for n, rgb in mid.items():
        bpy.data.materials[n].diffuse_color = (*srgb2lin(rgb), 1.0)
    fld = bpy.data.materials['Lamp smoke frame field']
    k = CFG['palette']['field_scale_pale' if variant == 'ctl_pale' else 'field_scale']
    fld.diffuse_color = bpy.data.materials['Lamp smoke frame'].diffuse_color
    for nd in fld.node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image:
            im = nd.image; px = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(px)
            px = px.reshape(-1, 4); px[:, :3] *= k; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    for n in REDS:
        mi[nm == n] = slot(me, reds[n])
    t = CFG['tip']; tw = t['bigtip_u_mm'] if variant == 'ctl_bigtip' else t['u_mm']
    tip = np.isin(nm, REDS) & (z >= t['z_min']) & (u <= t['u_in'] + tw)
    mi[tip] = slot(me, mat_copy(bpy.data.materials['Lamp red v2'], 'Lamp red tip', P['tip']))
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
    # panel (lid) unit: reds and the middle bar
    nm, c, mi = faces(pa); me = pa.data; b = CFG['bands']; u = np.abs(c[:, 1]); z = c[:, 2]
    for n in REDS:      # the lid slats are a paler, greyer smoked red than the outer unit in both photographs
        mi[nm == n] = slot(me, mat_copy(bpy.data.materials[n], n + ' smoked lid', P['lid'][n]))
    unit = (u >= b['panel_u'][0]) & (u <= b['panel_u'][1])
    bar = np.isin(nm, ('Lamp smoke mid', 'Lamp sep light'))
    if variant == 'ctl_bar':
        w = CFG['controls']['bar_widen_mm']
        bar |= unit & np.isin(nm, REDS) & (z > b['z_bot'] - w) & (z < b['z_top'] + w)
        mi[bar] = slot(me, bpy.data.materials['Lamp smoke mid'])
    else:
        mi[bar] = slot(me, bpy.data.materials[CFG['panel_material']])
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()
    for o in (lo, pa):
        assert lens_hash(o)[0] == CFG['base_geo'][o.name], 'geometry changed'
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
    rep = dict(variant=variant, tip_faces=int(tip.sum()), bar_faces=int(bar.sum()))
    Path(out).with_suffix('.json').write_text(json.dumps(rep, indent=1)); print('BUILD', json.dumps(rep), flush=True)


# ---------------------------------------------------------------- render / id pass
def camera(view):
    d = json.loads((REF / 'cameras' / f'{view}.json').read_text()); S = bpy.context.scene
    cd = bpy.data.cameras.new('tl2-' + view); o = bpy.data.objects.new('tl2-' + view, cd); S.collection.objects.link(o)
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
    look = dict(engine=S.render.engine, light=sh.light, studio=sh.studio_light, color_type=sh.color_type,
                spec=sh.show_specular_highlight, view=S.view_settings.view_transform)
    assert look == dict(engine='BLENDER_WORKBENCH', light='STUDIO', studio='paint.sl', color_type='TEXTURE', spec=True,
                        view='Standard'), look
    views = views or CFG['views']
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    S.render.image_settings.color_depth = '8'
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, v, flush=True)
    # flat id pass: lens faces carry (|y|, z, band) as face-corner float colours; everything else white
    for o in S.objects:
        if o.type == 'MESH' and o.name not in (OUTER, PANEL):
            o.color = (1, 1, 1, 1)
    for on in (OUTER, PANEL):
        o = bpy.data.objects[on]; me = o.data; ids = band_ids(o)
        lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64); P = arr(me, 'vertices', 'co', len(me.vertices), k=3)
        ls = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
        fid = np.repeat(ids, ls)
        col = np.stack([(np.abs(P[lv, 1]) - U0) / (U1 - U0), (P[lv, 2] - Z0) / (Z1 - Z0), fid / 16.0, np.ones(len(lv))], 1)
        a = me.color_attributes.new('tl2id', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', col.astype(np.float32).ravel())
        me.color_attributes.active_color = a
    for o in S.objects:
        if o.type == 'MESH' and o.name not in (OUTER, PANEL):
            me = o.data
            a = me.color_attributes.new('tl2id', 'FLOAT_COLOR', 'CORNER') if 'tl2id' not in me.color_attributes else me.color_attributes['tl2id']
            a.data.foreach_set('color', np.ones(len(me.loops) * 4, np.float32)); me.color_attributes.active_color = a
    sh.light = 'FLAT'; sh.color_type = 'VERTEX'; sh.show_specular_highlight = False
    S.display.render_aa = 'OFF'; S.render.dither_intensity = 0.0
    S.view_settings.look = 'None'; S.view_settings.exposure = 0; S.view_settings.gamma = 1
    S.render.film_transparent = False; sh.background_type = 'VIEWPORT'; sh.background_color = (1, 1, 1)
    S.view_settings.view_transform = 'Raw'
    for v in views:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}_id.png'; bpy.ops.render.render(write_still=True)
    print('IDS DONE', flush=True)


def cmd_manifest(out):
    rows = {}
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data; h = hashlib.sha256()
        h.update(arr(me, 'vertices', 'co', len(me.vertices), np.float32, 3).tobytes())
        h.update(arr(me, 'loops', 'vertex_index', len(me.loops), np.int64).tobytes())
        h.update(np.array(o.matrix_world, np.float64).tobytes())
        geo = h.hexdigest()
        nm, _, _ = faces(o) if len(me.polygons) else (np.array([]), None, None)
        mats = sorted({s.material.name for s in o.material_slots if s.material})
        mh = hashlib.sha256(('|'.join(nm) + '#' + '|'.join(mats)).encode()).hexdigest()
        rows[o.name] = dict(geo=geo, mat=mh, verts=len(me.vertices), faces=len(me.polygons))
    colours = {m.name: [round(x, 6) for x in m.diffuse_color] for m in bpy.data.materials}
    Path(out).write_text(json.dumps(dict(objects=rows, materials=colours), indent=1)); print('MANIFEST', len(rows), flush=True)


# ---------------------------------------------------------------- plain-python measures
def load_id(p):
    from PIL import Image
    lin = np.asarray(Image.open(p).convert('RGB')).astype(np.float64) / 255.0
    band = np.rint(lin[..., 2] * 16).astype(int); band[lin[..., 2] > 0.97] = 0
    return band, U0 + lin[..., 0] * (U1 - U0), Z0 + lin[..., 1] * (Z1 - Z0)


def erode(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out &= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def luma(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def trimmed(px):
    l = luma(px); lo, hi = np.percentile(l, [10, 90]); t = px[(l >= lo) & (l <= hi)]
    return dict(n=int(len(px)), rgb=[round(float(x), 1) for x in t.mean(0)], luma=round(float(luma(t).mean()), 1))


def is_bright(px):
    return (px[:, 0] > CFG['tip']['bright_r']) & (px[:, 0] > 2.2 * px[:, 1])


def roi(v, n, shape):
    m = np.ones(shape, bool); r = CFG['model_roi'].get(v, {}).get(n[0])
    if r:
        m[:, :r[0]] = False; m[:, r[1]:] = False
    return m


def band_stats(v, img, band, u):
    """Trimmed (10-90 % luma) mean per band on the model's own id pass, inside the view's lamp-group ROI. The top tier
    is also split like the photo rectangles: O_tip (inboard tip span), O_top (outboard of it), O_toptier (whole)."""
    out = {}; t = CFG['tip']; edge = t['u_in'] + t['u_mm']
    for k, n in BANDS.items():
        m = erode(band == k, CFG['erode_px']) & roi(v, n, band.shape)
        parts = {'O_toptier': m, 'O_tip': m & (u <= edge), 'O_top': m & (u >= edge + 0.6)} if n == 'O_top' else {n: m}
        for pn, pm in parts.items():
            if pm.sum() >= 8:
                out[pn] = trimmed(img[pm]); out[pn]['bright'] = round(float(is_bright(img[pm]).mean()), 3)
    return out


def tip_profile(v, img, band, u):
    """Top-tier bright-red share by |y| bin."""
    m = erode(band == 1, CFG['erode_px']) & roi(v, 'O', band.shape); bins = CFG['tip']['bins']; rows = []
    for a, b in zip(bins[:-1], bins[1:]):
        s = m & (u >= a) & (u < b)
        if s.sum() >= 4:
            rows.append(dict(u=[a, b], n=int(s.sum()), bright=round(float(is_bright(img[s]).mean()), 3)))
    return rows


def rgb(p, size=None):
    from PIL import Image
    im = Image.open(p).convert('RGB')
    if size and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im).astype(np.float64)


def cmd_photoref(photodir):
    """Photograph band colours inside hand-traced rectangles (photo pixels; agents/ref/taillamps2.json photo_rects):
    trimmed mean, and the bright-red share of the top tier (tip rectangle area over the top-tier rectangle)."""
    res = {}
    for v, rects in CFG['photo_rects'].items():
        img = rgb(f'{photodir}/{v}.png'); bands = {}
        for n, rs in rects.items():
            px = np.concatenate([img[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in rs]); bands[n] = trimmed(px)
            bands[n]['bright'] = round(float(is_bright(px).mean()), 3)
        res[v] = dict(bands=bands, sha256=hashlib.sha256(Path(f'{photodir}/{v}.png').read_bytes()).hexdigest())
    CFG['photo'] = res; (REF / 'taillamps2.json').write_text(json.dumps(CFG, indent=1)); print(json.dumps(res, indent=1))


def dist(a, b):
    return float(np.sqrt(((np.array(a['rgb']) - np.array(b['rgb'])) ** 2).sum()))


def cmd_gates(bdir, btag, cdir, ctag, bman, cman):
    rows = []; G = CFG['gates']; t = CFG['tip']
    for v in CFG['photo_views']:
        P = CFG['photo'][v]['bands']
        bb, ub, _ = load_id(f'{bdir}/{btag}_{v}_id.png'); cb, uc, _ = load_id(f'{cdir}/{ctag}_{v}_id.png')
        bi, ci = rgb(f'{bdir}/{btag}_{v}.png'), rgb(f'{cdir}/{ctag}_{v}.png')
        B, C = band_stats(v, bi, bb, ub), band_stats(v, ci, cb, uc)
        for n in CFG['gate_bands']:
            db, dc = dist(B[n], P[n]), dist(C[n], P[n])
            rows.append((f'{v} {n} closer to photo (RGB distance)', f'161 {db:.1f} -> cand {dc:.1f}; L photo {P[n]["luma"]}, 161 {B[n]["luma"]}, cand {C[n]["luma"]}', dc < db))
        L, p = C['O_mid']['luma'], P['O_mid']['luma']
        rows.append((f'{v} centre band luma within +-{G["mid_luma_tol"]} of photo', f'cand {L} vs photo {p} (161 {B["O_mid"]["luma"]})', abs(L - p) <= G['mid_luma_tol']))
        cp = P['P_bar']['luma'] - P['P_panel']['luma']; cb_, cc = (S['P_bar']['luma'] - S['P_panel']['luma'] for S in (B, C))
        rows.append((f'{v} lid bar-minus-panel luma closer to the photo\'s', f'photo {cp:.1f}, 161 {cb_:.1f} -> cand {cc:.1f} (abs bar RGB dist 161 {dist(B["P_bar"], P["P_bar"]):.1f} -> cand {dist(C["P_bar"], P["P_bar"]):.1f})', abs(cc - cp) < abs(cb_ - cp)))
        bar, pnl = C['P_bar'], C['P_panel']; d = abs(bar['luma'] - pnl['luma']); ch = float(np.ptp(bar['rgb']))
        rows.append((f'{v} lid bar reads as the panel black (|bar-panel| <= {G["bar_panel_dl"]} L, chroma <= {G["bar_chroma"]})',
                     f'bar L {bar["luma"]} panel L {pnl["luma"]} chroma {ch:.0f} (161 bar L {B["P_bar"]["luma"]})', d <= G['bar_panel_dl'] and ch <= G['bar_chroma']))
        prof = tip_profile(v, ci, cb, uc); edge = t['u_in'] + t['u_mm']
        inner = [r['bright'] for r in prof if r['u'][1] <= edge + 1e-6]; outer = [r['bright'] for r in prof if r['u'][0] >= edge + 0.6]
        ok = bool(inner) and min(inner) >= 0.5 and bool(outer) and max(outer) <= 0.05
        rows.append((f'{v} bright tip at the inboard end of the top tier only', f'inner bins {inner}, outer max {max(outer) if outer else None}', ok))
        sh = C['O_toptier']['bright']; cap = P['O_toptier']['bright']
        rows.append((f'{v} bright tip no bigger than the photo (bright share of the top tier)', f'cand {sh:.3f} vs photo {cap:.3f}', 0 < sh <= cap))
    B = json.loads(Path(bman).read_text()); C = json.loads(Path(cman).read_text())
    geo = [k for k in B['objects'] if B['objects'][k]['geo'] != C['objects'].get(k, {}).get('geo')]
    mat = [k for k in B['objects'] if B['objects'][k]['mat'] != C['objects'].get(k, {}).get('mat')]
    rows.append(('geometry unchanged (every mesh object: vertices, loops, transform)', f'{len(B["objects"])} objects, differ {geo}', not geo and set(B['objects']) == set(C['objects'])))
    rows.append(('only the two lamp lenses change face materials/slots', f'differ {mat}', set(mat) <= {OUTER, PANEL}))
    chg = sorted(k for k in set(B['materials']) | set(C['materials']) if B['materials'].get(k) != C['materials'].get(k))
    rows.append(('changed or new material colours are lamp materials only', str(chg), all(k.startswith('Lamp') for k in chg)))
    return rows


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'render':
        cmd_render(a[1], a[2], a[3].split(',') if len(a) > 3 else None)
    elif a[0] == 'hash':
        print('HASH', json.dumps({n: lens_hash(bpy.data.objects[n]) for n in (OUTER, PANEL)}), flush=True)
    elif a[0] == 'manifest':
        cmd_manifest(a[1])
    elif a[0] == 'photoref':
        cmd_photoref(a[1])
    elif a[0] == 'gates':
        rows = cmd_gates(*a[1:7])
        for n, v, k in rows:
            print('GATE', 'PASS' if k else 'FAIL', n, '|', v)
        sys.exit(0 if all(k for *_, k in rows) else 3)
    else:
        sys.exit(__doc__)
