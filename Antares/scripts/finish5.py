"""R65 cycle 3 packet B finish5 (RULING c3 §2 Packet B; Addendum D: B1 first): material changes only, no vertex moves.

Every selection is by object, material and position after the last geometry step, never by face index. Numbers are in
agents/ref/finish5.json.
- B1 exhaust tip (Step 180's own overshoot: barrel L 226 against the photos' 160-180). The `exhaust`'s 'Tip bright'
  faces (finish4 B5) are split about the tip's own axis (the principal axis of those faces' vertices; the end is the
  +x end): faces whose centre lies inside the pipe (radius < bore_r) and the inner wall ('Graphite') become 'Tip bore'
  (near black, matt), so the end shows a dark bore of about 77 % of the tip's diameter (the inner roll of the lip
  included, leaving a thin bright rim as in the photos); the outer barrel, the outer lip and the end ring become 'Tip satin', a grey metal tone set so the barrel renders L 170 +- 10 with highlights <= 235 in the
  F0 look. No geometry: the 20 deg angled cut stays out (sub-millimetre, geometry).

Run after finish4 and before paint2:

    Blender -b IN.blend --python-exit-code 1 -P finish5.py -- build OUT.blend [cand|ctl_matt|ctl_move]
    Blender -b IN.blend --python-exit-code 1 -P finish5.py -- masks DIR TAG      # key renders, on the input (same geometry)
    Blender -b X.blend  --python-exit-code 1 -P paint2.py  -- shots DIR TAG photo-side photo-rear-left-2 photo-rear-left-refined
    python3 finish5.py gates DIR MASKDIR MTAG CTAG [CTL_TAG ...]               # exit 3 on any FAIL of the candidate

Masks: the barrel is the tip's outer cylinder (face centre radius >= barrel_r); the bore is the end disc of radius
bore_frac x the barrel radius at the end plane (a key disc placed there for the mask render only), cut by whatever
covers it in the view. Gate G-B1: barrel mean L (Rec.601 luma, as the critic's meas.py) within barrel_L and its 99th
percentile <= highlight_max in photo-side and photo-rear-left-2; bore mean L <= bore_L_max in every view that shows
>= bore_min_px of it. Controls: Step 180 (barrel 226) and ctl_matt (the cycle-2 matt tip, 'Alloy') must FAIL;
ctl_move (one tip vertex moved 0.05 mm) must fail the build's no-vertex-move check.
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


def build(out, variant='cand'):
    D = bpy.data; C = CFG['exhaust']; o = D.objects[C['object']]
    g0 = geo_sig(); others0 = {x.name: mat_sig(x) for x in D.objects if x.type == 'MESH' and x.name != o.name}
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
    g1 = geo_sig(); moved = sorted(k for k in g0 if g0[k] != g1.get(k))
    others1 = {x.name: mat_sig(x) for x in D.objects if x.type == 'MESH' and x.name != o.name}
    if moved:
        print('FINISH5 FAIL no-vertex-move:', moved, flush=True); sys.exit(4)
    assert others0 == others1, 'materials changed outside the exhaust'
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


def main(argv):
    if argv[0] == 'build':
        build(argv[1], argv[2] if len(argv) > 2 else 'cand')
    elif argv[0] == 'masks':
        cmd_masks(argv[1], argv[2])
    elif argv[0] == 'gates':
        sys.exit(cmd_gates(*argv[1:]))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    if bpy is not None and '--' in sys.argv:
        main(sys.argv[sys.argv.index('--') + 1:])
    elif bpy is None:
        main(sys.argv[1:])
