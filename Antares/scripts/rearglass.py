"""R51-01 rear glass: narrow the dark ring round the rear screen (`seal`); roof header band (`header`, dropped).

The ring is the `rear surround` bead: one swept tube, 1440 rings x 16 profile vertices (vertex = ring*16 + k; see
agents/ref/rearglass.json). `seal` repaints the bead's visible bands outside seal_dark_bands [lo, hi] (of 0..11) in the body
paint; the bands lo..hi and the hidden underside keep the seal paint. Shipped: top edge [2, 5], side and deck edges
[2, 6] (seal_dark_sides): the lip roll stays dark; the inner wall (bands 0-1, seen face-on from every view across the
glass) and the outer slope go body colour. [2, 6] on the top edge reads > 0.35 mm at c09 (0.383); [2, 5] everywhere
leaves the sides and deck at 0.08-0.10 mm, thinner than the photograph.
No vertex moves and no face is added: the bead stays flush with the body, with no new step.

`header` is dropped: on the owner's photograph (photo-rear-left, registered) the crease-to-glass band is 1.4-2.0 mm, not
the 2-2.5 mm the catalogue asked for (numbers in rearglass.json "premise"); a >= 2 mm band would over-build it.

    Blender -b BASE.blend --python-exit-code 1 -P rearglass.py -- build OUT.blend <seal|cand|ctl_ring|ctl_break>
    Blender -b X.blend    --python-exit-code 1 -P rearglass.py -- measure OUT.json
    python3 rearglass.py compare BASE.json X.json OUT.gates.json

cand = seal (the header is dropped). Controls: ctl_ring = the whole bead dark (the shipped ring), must fail the
width gate; ctl_break = crown bump, one deleted bead triangle, bead pushed into the body and a hole in the boot deck,
must fail the static, manifold, intersection and see-through gates. `measure` writes OUT.json and, beside it,
OUT.<cam>.bg.npy (background mask) for every camera.
"""
import hashlib, json, math, os, sys
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / 'agents' / 'ref'
CFG = json.loads((REF / 'rearglass.json').read_text())
G = CFG['gates']
N_RING, N_PROF = CFG['rings'], CFG['profile']


# ---------------------------------------------------------------- build
def slot(o, name):
    for i, s in enumerate(o.material_slots):
        if s.material and s.material.name == name:
            return i
    raise SystemExit(f'{o.name}: no material slot {name}')


def bead_bands(o):
    import numpy as np
    me = o.data
    assert len(me.vertices) == N_RING * N_PROF, 'rear surround layout changed'
    pv = np.zeros(len(me.polygons) * 3, dtype=np.int64)
    me.polygons.foreach_get('vertices', pv)
    k = pv.reshape(-1, 3) % N_PROF
    lo = k.min(1); hi = k.max(1)
    return np.where((lo == 0) & (hi == N_PROF - 1), N_PROF - 1, lo)  # band index k of face (k, k+1)


def paint_seal(o, dark_all=False):
    import numpy as np
    band = bead_bands(o)
    mi = np.zeros(len(o.data.polygons), dtype=np.int32)
    o.data.polygons.foreach_get('material_index', mi)
    seal, body = slot(o, CFG['seal_mat']), slot(o, CFG['body_mat'])
    if dark_all:
        mi[:] = seal
    else:
        lo, hi = (int(x) for x in os.environ.get('SEAL_DARK', '%d,%d' % tuple(CFG['seal_dark_bands'])).split(','))
        S = CFG.get('seal_dark_sides')
        slo, shi, ra, rb = (int(x) for x in os.environ.get('SEAL_SIDES', '%d,%d,%d,%d' % (*S['bands'], *S['rings']) if S else '%d,%d,0,-1' % (lo, hi)).split(','))
        pv = np.zeros(len(o.data.polygons) * 3, dtype=np.int64)
        o.data.polygons.foreach_get('vertices', pv)
        ring = pv.reshape(-1, 3).min(1) // N_PROF  # no face spans the ring-0 seam inside [ra, rb]
        side = (ring >= ra) & (ring < rb)  # side and deck edges; the rest is the top edge
        L = np.where(side, slo, lo); H = np.where(side, shi, hi)
        sel = (band <= CFG['body_bands_last']) & ((band < L) | (band > H))  # visible bands outside the dark range
        mi[sel] = body
    o.data.polygons.foreach_set('material_index', mi)
    o.data.update()
    return int((mi == body).sum())


def ctl_break():
    import bmesh
    import numpy as np
    from mathutils import Vector
    B = CFG['break']
    body = bpy.data.objects['body']; me = body.data
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    cx, cy, r = B['crown']
    d = np.hypot(co[:, 0] - cx, co[:, 1] - cy)
    top = (d < r) & (co[:, 2] > 40)
    co[top, 2] += B['bump'] * (1 - d[top] / r)
    me.vertices.foreach_set('co', co.ravel()); me.update()
    hx, hy, hs = B['hole']
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [f for f in bm.faces if abs(f.calc_center_median().x - hx) < hs / 2 and abs(f.calc_center_median().y - hy) < hs / 2
            and f.calc_center_median().z > 30 and f.normal.z > 0.8]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free()
    s = bpy.data.objects[CFG['surround']]; sm = s.data
    a, b = B['rings']
    for v in sm.vertices[a * N_PROF:b * N_PROF]:
        v.co.z -= B['push']
    bm = bmesh.new(); bm.from_mesh(sm); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[len(bm.faces) // 2]], context='FACES_ONLY'); bm.to_mesh(sm); bm.free()
    print('ctl_break: crown verts', int(top.sum()), 'deck faces deleted', len(kill))


def build(out, mode):
    o = bpy.data.objects[CFG['surround']]
    if mode in ('header', 'ctl_noheader'):
        raise SystemExit(f'{mode}: dropped, the header premise fails on the owner photograph (rearglass.json premise)')
    if mode in ('seal', 'cand'):
        print('seal: faces repainted body', paint_seal(o))
    elif mode == 'ctl_ring':
        paint_seal(o, dark_all=True); print('ctl_ring: whole bead in', CFG['seal_mat'])
    elif mode == 'ctl_break':
        ctl_break()
    else:
        raise SystemExit('mode: seal|cand|ctl_ring|ctl_break')
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
    print('saved', out)


# ---------------------------------------------------------------- measure
def edge_counts(me):
    import numpy as np
    le = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('edge_index', le)
    c = np.bincount(le, minlength=len(me.edges))
    return int((c == 1).sum()), int((c > 2).sum()) + int((c == 0).sum())


def digest(me, attr, n, dtype):
    import numpy as np
    a = np.zeros(n * (3 if attr == 'co' else 1), dtype=dtype)
    (me.vertices if attr == 'co' else me.polygons).foreach_get(attr, a)
    return hashlib.sha256(a.tobytes()).hexdigest()[:16]


def tri_bvh(o):
    import bmesh
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    t = BVHTree.FromBMesh(bm); vs = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    return t, vs


def intersections():
    s, sv = tri_bvh(bpy.data.objects[CFG['surround']])
    self_pairs = sum(1 for i, j in s.overlap(s) if i < j and not set(sv[i]) & set(sv[j]))
    out = {'surround_self': self_pairs}
    for n in ('body', CFG['glass_obj'], 'quarter_panel', 'dlo_chrome'):
        t, _ = tri_bvh(bpy.data.objects[n]); out['surround_x_' + n] = len(s.overlap(t))
    return out


def crown():
    from mathutils import Vector
    S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); st = CFG['crown_stations']; h = {}
    for x in st['x']:
        for y in st['y']:
            hit, loc, *_ = S.ray_cast(dg, Vector((x, y, 100)), Vector((0, 0, -1)))
            h[f'{x},{y}'] = round(loc.z, 5) if hit else None
    return h


def camera(name):
    from mathutils import Quaternion
    S = bpy.context.scene
    marks = {f'c{m.frame:02d}': m.camera for m in S.timeline_markers}
    if name in marks:
        return marks[name], S.render.resolution_x, S.render.resolution_y
    j = json.loads((REF / 'cameras' / (name + '.json')).read_text())
    d = bpy.data.cameras.new(name); c = bpy.data.objects.new(name, d); S.collection.objects.link(c)
    c.location = j['location']; c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Quaternion(j['rotation_quat_wxyz'])
    d.type = j['type']; d.lens = j['lens_mm']; d.sensor_width = j.get('sensor_width_mm') or 36
    for k in ('sensor_fit', 'shift_x', 'shift_y'):
        if j.get(k) is not None:
            setattr(d, k, j[k])
    if j.get('ortho_scale'):
        d.ortho_scale = j['ortho_scale']
    d.clip_start = 10; d.clip_end = 2000
    return c, j['width'], j['height']


CLS = {'bg': 0, 'body': 1, 'glass': 2, 'dark': 3, 'other': 4}
PAL = {1: (0, 1, 0), 2: (0, 0, 1), 3: (1, 0, 0), 4: (1, 1, 1)}


def id_setup():
    S = bpy.context.scene
    for m in list(S.timeline_markers):  # bound markers would override S.camera at render time
        S.timeline_markers.remove(m)
    for m in bpy.data.materials:
        k = 1 if m.name == CFG['body_mat'] else 2 if m.name == CFG['glass_mat'] else 3 if m.name in CFG['dark_mats'] else 4
        m.diffuse_color = (*PAL[k], 1)
    sh = S.display.shading
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = False
    sh.show_specular_highlight = False; sh.show_object_outline = False
    S.display.render_aa = 'OFF'; S.render.film_transparent = True
    S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'
    S.view_settings.exposure = 0; S.view_settings.gamma = 1
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
    S.render.resolution_percentage = 100


def id_render(cam, w, h, path):
    import numpy as np
    S = bpy.context.scene
    S.camera = cam; S.render.resolution_x = w; S.render.resolution_y = h
    bpy.context.view_layer.update()
    S.render.filepath = path; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path); px = np.zeros(w * h * 4, dtype=np.float32); im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    px = px.reshape(h, w, 4)[::-1]
    cls = np.full((h, w), CLS['other'], dtype=np.uint8)
    rgb = px[..., :3] > 0.5
    for k, c in PAL.items():
        cls[(rgb == np.array(c, bool)).all(-1)] = k
    cls[px[..., 3] < 0.5] = CLS['bg']
    return cls


def seal_widths(cam, w, h, cls):
    """Visible dark-ring width per sampled ring -> (ring, visible_mm, valid, chord_mm).
    visible_mm (the gate metric, the brief's "visible width"): the dark run through the lip, walked perpendicular to
    the projected ring tangent, in px divided by the isotropic px per mm at the lip's depth - how a photograph is read.
    Valid only if the walk leaves the run into glass (or the body-colour wall) on the inside and body on the outside (no dark run: width 0, valid
    if glass and body meet there). chord_mm (diagnostic): the same run walked along the projected lip->outer chord and
    divided by the chord's own foreshortened px per mm (a surface width; it over-reads walls seen face-on)."""
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    S = bpy.context.scene; o = bpy.data.objects[CFG['surround']]; me = o.data; M = o.matrix_world
    li, ou = CFG['lip_vertex'], CFG['outer_vertex']
    Mi = cam.matrix_world.inverted()
    def px(p):
        v = world_to_camera_view(S, cam, p); return np.array([v.x * w, (1 - v.y) * h]), v.z
    def run(a, d, lo, hi):
        ts = np.arange(lo, hi, 0.25)
        pts = a[None] + ts[:, None] * d[None]
        ix = np.clip(pts[:, 0].astype(int), 0, w - 1); iy = np.clip(pts[:, 1].astype(int), 0, h - 1)
        c = cls[iy, ix]; dark = c == CLS['dark']
        i0 = int(np.argmin(np.abs(ts)))
        near = np.where(dark & (np.abs(ts) <= 3))[0]
        if not len(near):  # no dark: glass must meet body within 3 px of the lip
            gl = np.where((c == CLS['glass']) & (np.abs(ts) <= 3) & (ts <= 0))[0]
            bo = np.where((c == CLS['body']) & (np.abs(ts) <= 3))[0]
            return 0.0, bool(len(gl) and len(bo))
        i0 = near[np.argmin(np.abs(ts[near]))]; i, j = i0, i0
        while i > 0 and dark[i - 1]: i -= 1
        while j < len(ts) - 1 and dark[j + 1]: j += 1
        # inside: the glass, or the body-colour wall when the wall is repainted; outside: the body
        ok = c[max(i - 4, 0)] in (CLS['glass'], CLS['body']) and c[min(j + 4, len(ts) - 1)] == CLS['body']
        return ts[j] - ts[i] + 0.25, bool(ok)
    res = []
    for r in range(0, N_RING, G['seal_ring_step']):
        P2 = M @ me.vertices[r * N_PROF + li].co; P11 = M @ me.vertices[r * N_PROF + ou].co
        a, za = px(P2); b, _ = px(P11)
        L = np.linalg.norm(b - a); chord = (P11 - P2).length
        face_on = cam.data.lens / cam.data.sensor_width * w / -(Mi @ P2).z
        scale = L / chord
        if za <= 0 or scale < 0.3 * face_on:  # behind the camera, or the bead seen edge-on
            continue
        d = (b - a) / L
        q, _ = px(M @ me.vertices[((r + 1) % N_RING) * N_PROF + li].co)
        p_, _ = px(M @ me.vertices[((r - 1) % N_RING) * N_PROF + li].co)
        t = q - p_; t = t / (np.linalg.norm(t) or 1); nrm = np.array([-t[1], t[0]])
        if nrm @ d < 0:
            nrm = -nrm  # point outward, from glass to body
        n2, ok = run(a, nrm, -16, L + 16)
        n1, ok1 = run(a, d, -16, L + 16)
        res.append((r, float(n2 / face_on), ok, float(n1 / scale) if ok1 else None))
    return res


def measure(out):
    import numpy as np
    out = Path(out).resolve(); S = bpy.context.scene
    R = {'file_sha256': hashlib.file_digest(open(bpy.data.filepath, 'rb'), 'sha256').hexdigest(), 'objects': {}}
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type != 'MESH':
            continue
        me = o.data; op, nm = edge_counts(me)
        R['objects'][o.name] = {'v': len(me.vertices), 'f': len(me.polygons), 'open': op, 'nonmanifold': nm,
                                'co': digest(me, 'co', len(me.vertices), np.float32),
                                'mat': digest(me, 'material_index', len(me.polygons), np.int32),
                                'matrix': [round(x, 6) for row in o.matrix_world for x in row]}
    R['crown'] = crown()
    R['intersections'] = intersections()
    cams = {n: camera(n) for n in CFG['cams']}
    id_setup()
    R['bg'] = {}; R['seal'] = {}
    for n, (cam, w, h) in cams.items():
        k = G['seal_scale'] if n in G['seal_cams'] + G.get('seal_report_cams', []) else CFG['cam_scale']
        cls = id_render(cam, w * k, h * k, str(out.with_suffix(f'.{n}.id.png')))
        bg = cls == CLS['bg']; np.save(out.with_suffix(f'.{n}.bg.npy'), np.packbits(bg))
        R['bg'][n] = {'shape': list(bg.shape), 'count': int(bg.sum())}
        if n in G['seal_cams'] + G.get('seal_report_cams', []):
            sw = seal_widths(cam, w * k, h * k, cls)
            v = [x for _, x, ok, _ in sw if ok]
            va = [x for _, x, _, _ in sw]
            v2 = [y for _, _, _, y in sw if y is not None]
            R['seal'][n] = {'samples': len(sw), 'valid': len(v), 'median': float(np.median(v)) if v else None,
                            'p90': float(np.percentile(v, 90)) if v else None, 'max': float(max(v)) if v else None,
                            'chord_median': float(np.median(v2)) if v2 else None, 'chord_p90': float(np.percentile(v2, 90)) if v2 else None,
                            'chord_valid': len(v2), 'all_p90': float(np.percentile(va, 90)) if va else None,
                            'all_max': float(max(va)) if va else None,
                            'widths': [[r, round(x, 4) if ok else None, None if y is None else round(y, 4), round(x, 4)] for r, x, ok, y in sw]}
            print(f'SEAL {n}: valid {len(v)}/{len(sw)} median {R["seal"][n]["median"]} p90 {R["seal"][n]["p90"]} | chord (diagnostic) median {R["seal"][n]["chord_median"]} p90 {R["seal"][n]["chord_p90"]}')
    out.write_text(json.dumps(R, indent=1))
    print('measured', out)


# ---------------------------------------------------------------- compare (plain python)
def compare(base, cand, out):
    import numpy as np
    B = json.loads(Path(base).read_text()); C = json.loads(Path(cand).read_text()); gates = []
    def gate(name, ok, line):
        gates.append({'gate': name, 'pass': bool(ok), 'detail': line}); print(f'GATE {name}: {"PASS" if ok else "FAIL"} {line}')
    for n in G['seal_cams']:
        s, b = C['seal'][n], B['seal'][n]
        okv = s['valid'] >= G['valid_min_fraction'] * s['samples']
        val = s[G['seal_stat']]
        gate(f'seal_width_{n}', okv and val is not None and val <= G['seal_max_mm'],
             f'visible {G["seal_stat"]} {val:.3f} mm (median {s["median"]:.3f}, max {s["max"]:.3f}; valid {s["valid"]}/{s["samples"]}; '
             f'all samples p90 {s["all_p90"]:.3f}; chord-walk diagnostic p90 {s["chord_p90"]:.3f}) '
             f'<= {G["seal_max_mm"]}; base {b[G["seal_stat"]]:.3f}')
    surround = CFG['surround']
    moved = [k for k in B['objects'] if k not in C['objects'] or C['objects'][k]['co'] != B['objects'][k]['co']
             or C['objects'][k]['matrix'] != B['objects'][k]['matrix']]
    repaint = [k for k in B['objects'] if k != surround and k in C['objects'] and C['objects'][k]['mat'] != B['objects'][k]['mat']]
    extra = [k for k in C['objects'] if k not in B['objects']]
    gate('static_outside_zone', not moved and not repaint and not extra,
         f'objects moved {moved or 0}, repainted outside the bead {repaint or 0}, added {extra or 0}')
    dz = [abs((C['crown'][k] or 0) - (B['crown'][k] or 0)) for k in B['crown']]
    gate('crown', max(dz) == 0, f'max |dz| {max(dz):.5f} mm at {len(dz)} stations')
    bad = [k for k in B['objects'] if k in C['objects'] and
           (C['objects'][k]['open'], C['objects'][k]['nonmanifold']) != (B['objects'][k]['open'], B['objects'][k]['nonmanifold'])]
    gate('manifold', not bad, 'open/non-manifold counts changed: ' + (', '.join(
        f'{k} {B["objects"][k]["open"]}/{B["objects"][k]["nonmanifold"]}->{C["objects"].get(k, {}).get("open")}/'
        f'{C["objects"].get(k, {}).get("nonmanifold")}' for k in bad) or 'none'))
    up = {k: (B['intersections'][k], C['intersections'][k]) for k in B['intersections'] if C['intersections'][k] > B['intersections'][k]}
    gate('intersections', not up, f'{C["intersections"]} (base {B["intersections"]})')
    new = {}
    for n in B['bg']:
        bb = np.unpackbits(np.load(Path(base).with_suffix(f'.{n}.bg.npy')))
        cb = np.unpackbits(np.load(Path(cand).with_suffix(f'.{n}.bg.npy')))
        k = int((cb & (1 - bb)).sum())
        if k:
            new[n] = k
    gate('no_see_through', not new, f'new background px per camera: {new or 0} ({len(B["bg"])} cameras)')
    Path(out).write_text(json.dumps({'base': B['file_sha256'], 'cand': C['file_sha256'], 'gates': gates,
                                     'all_pass': all(g['pass'] for g in gates)}, indent=1))
    print('ALL', 'PASS' if all(g['pass'] for g in gates) else 'FAIL')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'compare':
        compare(*a[1:4])
    else:
        import bpy
        {'build': lambda: build(a[1], a[2]), 'measure': lambda: measure(a[1])}[a[0]]()
