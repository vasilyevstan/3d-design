"""Round 19 review rig (review37 ruling P0): matched full-resolution evidence and blind, counterbalanced A/B packets.

Blender side (one call per blend):
  Blender -b X.blend --python-exit-code 1 -P rig.py -- render OUT [--bad]
    g_<cam>.png   EEVEE real materials, sheet look, 2000 px wide (4 photo cameras)
    n_<cam>.png   neutral geometry pass: one grey gloss (base 0.24, roughness 0.2), no cabin tub, dark neutral world,
                  3 long area lights (4 photo + 8 owner cameras)
    f_<cam>.png   flat normals (faceting and kinks), Workbench, no tub (4 photo cameras)
    zebra-<box>.png / rake-<box>-{a,b}.png   per gate box (gates.BOX), body only, 13 px/mm
    --bad: the bad control, the A1 boot shut path (shut_boot, shut_boot_end) offset 2 mm up (off the
          surface; an outboard offset was rejected: it happens to resemble the photographed corner line)
System python (PIL):
  python3 rig.py compose OUT --prev DIR --cand DIR [--boxes A2_deck_corner,...] [--seed N] [--tag NAME]
    OUT/tri-<pass>-<cam>.png   photo | previous | candidate, 2000 px per panel (drive only: photo pixels)
    OUT/crop-<box>-<cam>.png   1:1 crops of the box at each camera where it is visible, photo | previous | candidate
    OUT/ab/<tag>-NN.png        blind pairs PHOTO | X | Y (whole views and box crops), X/Y randomised and
                               counterbalanced; OUT/key-<tag>.json
                               (not for the reviewer) holds the assignment
  python3 rig.py packet OUT DIR:REGEX [DIR:REGEX ...] [--seed N]   merge selected blind pairs into one reviewer folder
A/B validity: a null pair (two renders of the same blend) must tie and the bad control must be judged worse."""
import ast, json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '..', 'agents', 'ref')
CAMS = sorted(f[:-5] for f in os.listdir(os.path.join(REF, 'cameras')) if f.endswith('.json'))
PHOTO = [c for c in CAMS if c.startswith('photo-')]
OWNER = [c for c in CAMS if c.startswith('owner-')]
WPX = 2000
BOX = next(ast.literal_eval(n.value) for n in ast.parse(open(os.path.join(HERE, 'gates.py')).read()).body
           if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'BOX')
# crop-only regions (no gate row; b[7] None skips the zebra/rake pass)
BOX.update({'A1_boot_shut': ('A1', 58, 72, 16, 27, 26, 33, None, None),
            'A4_rear_arch': ('A4', 26, 51, 24, 29, 3, 22, None, None)})


# ------------------------------------------------------------------ Blender side
def render(out, bad=False):
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    os.makedirs(out, exist_ok=True)
    O = bpy.data.objects; sc = bpy.context.scene
    if bad:
        for n in ('shut_boot', 'shut_boot_end'):         # the A1 path lifted 2 mm off the deck and tail
            if n in O:
                O[n].location.z += 2.0
    sc.render.image_settings.file_format = 'PNG'; sc.render.resolution_percentage = 100
    cd = bpy.data.cameras.new('rig_cam'); co = bpy.data.objects.new('rig_cam', cd)
    sc.collection.objects.link(co); sc.camera = co
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.clip_start = 0.5; cd.clip_end = 5000

    def cam(c):
        J = json.load(open(os.path.join(REF, 'cameras', c + '.json'))); co.rotation_mode = 'QUATERNION'
        cd.lens = J['lens_mm']; cd.shift_x = J['shift_x']; cd.shift_y = J['shift_y']
        co.location = J['location']; co.rotation_quaternion = J['rotation_quat_wxyz']
        sc.render.resolution_x, sc.render.resolution_y = WPX, round(J['height']*WPX/J['width'])

    def shoot(name):
        sc.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)
        if not os.path.exists(sc.render.filepath):
            raise SystemExit('render missing ' + name)
    # g: the sheet look (sheet.RENDER), real materials
    sys.path.insert(0, HERE); import sheet
    R = sheet.RENDER; sc.render.engine = R['engine']; sc.view_settings.view_transform = R['view']
    sc.view_settings.exposure = R['exposure']; sc.eevee.taa_render_samples = R['samples']
    kind, size, dvec, dist, energy = R['key']; d = Vector(dvec).normalized()
    la = bpy.data.lights.new('rig_key', kind); la.size = size; la.energy = energy
    lo = bpy.data.objects.new('rig_key', la); sc.collection.objects.link(lo); lo.location = d*dist
    lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, R['ground'][1])); gr = bpy.context.object
    gm = bpy.data.materials.new('rig_ground'); gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*(R['ground'][0],)*3, 1.0)
    gr.data.materials.append(gm)
    for c in PHOTO:
        cam(c); shoot('g_' + c)
    # n: neutral geometry pass
    lo.hide_render = True; gr.hide_render = True
    for n in ('tub',):
        if n in O:
            O[n].hide_render = True
    grey = bpy.data.materials.new('rig_grey'); grey.use_nodes = True; p = grey.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (0.24, 0.24, 0.24, 1); p.inputs['Roughness'].default_value = 0.2
    p.inputs['Metallic'].default_value = 0.1
    for ob in O:
        if ob.type == 'MESH' and ob.name not in ('rig_ground',):
            ob.data.materials.clear(); ob.data.materials.append(grey)
            for s in ob.material_slots:
                s.link = 'OBJECT'; s.material = grey
    w = bpy.data.worlds.new('rig_world'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.02, 0.02, 1); sc.world = w
    for i, (loc, rot) in enumerate((((0, -60, 120), (0.45, 0, 0)), ((0, 60, 120), (-0.45, 0, 0)),
                                    ((-200, 0, 90), (0, -1.1, 0)))):
        a = bpy.data.lights.new(f'rig_bar{i}', 'AREA'); a.shape = 'RECTANGLE'; a.size, a.size_y = 180, 8
        a.energy = 3.0e5; b = bpy.data.objects.new(f'rig_bar{i}', a); sc.collection.objects.link(b)
        b.location = loc; b.rotation_euler = rot
    sc.view_settings.view_transform = 'Standard'
    for c in PHOTO + OWNER:
        cam(c); shoot('n_' + c)
    # f: flat normals, Workbench
    ng = bpy.data.node_groups.new('rig_flat', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi, go, ss = (ng.nodes.new(t) for t in ('NodeGroupInput', 'NodeGroupOutput', 'GeometryNodeSetShadeSmooth'))
    ss.inputs['Shade Smooth'].default_value = False
    ng.links.new(gi.outputs[0], ss.inputs['Geometry']); ng.links.new(ss.outputs[0], go.inputs[0])
    O['body'].modifiers.new('rig_flat', 'NODES').node_group = ng
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.6, 0.6, 0.58); sh.show_cavity = False
    for c in PHOTO:
        cam(c); shoot('f_' + c)
    O['body'].modifiers.remove(O['body'].modifiers['rig_flat'])
    # zebra and rake per gate box (body only, render subdivision), after the challenger's probe.trace()
    for ob in O:
        for m in ob.modifiers:
            if m.type == 'SUBSURF':
                m.levels = m.render_levels
    dg = bpy.context.evaluated_depsgraph_get(); ev = O['body'].evaluated_get(dg); me = ev.to_mesh()
    me.calc_loop_triangles(); M = np.array(O['body'].matrix_world)
    v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    t = np.empty(len(me.loop_triangles)*3, np.int64); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    cn = np.empty(len(me.loop_triangles)*9); me.loop_triangles.foreach_get('split_normals', cn); cn = cn.reshape(-1, 3, 3)
    ev.to_mesh_clear()
    tree = BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)
    for k, b in BOX.items():
        if b[7] is None:
            continue
        cx, cz = (b[1] + b[2])/2, (b[5] + b[6])/2; cy = -(b[3] + b[4])/2
        hit = tree.find_nearest(Vector((cx, cy - 30, cz)))       # outward normal near the box
        e = np.array(hit[1]); e /= np.linalg.norm(e); up = np.array((0, 0, 1.0)) if abs(e[2]) < 0.9 else np.array((1.0, 0, 0))
        u = np.cross(up, e); u /= np.linalg.norm(u); vv = np.cross(e, u)
        span = max(b[2] - b[1], b[4] - b[3], b[6] - b[5]) + 4; res = 13; W = H = int(span*res)
        c0 = np.array((cx, cy, cz)) + 60*e; img = {n: np.zeros((H, W, 4)) for n in ('zebra', 'a', 'b')}
        for j in range(H):
            for i in range(W):
                o = c0 + ((i - W/2)*u + (H/2 - j)*vv)/res
                p, _, ti, _ = tree.ray_cast(Vector(o), Vector(-e))
                if p is None:
                    for n in img:
                        img[n][H - 1 - j, i] = (0.1, 0.1, 0.12, 1)
                    continue
                q = np.array(p); V = v[t[ti]]; d1, d2, r = V[1] - V[0], V[2] - V[0], q - V[0]
                d00, d01, d11, d20, d21 = d1@d1, d1@d2, d2@d2, r@d1, r@d2; den = d00*d11 - d01*d01 or 1e-18
                q1, q2 = (d11*d20 - d01*d21)/den, (d00*d21 - d01*d20)/den
                nn = cn[ti, 0]*(1 - q1 - q2) + cn[ti, 1]*q1 + cn[ti, 2]*q2; nn /= np.linalg.norm(nn)
                rf = 2*(nn@e)*nn - e
                s = math.cos(17*math.atan2(rf@u, rf@e) + 0.3)
                img['zebra'][H - 1 - j, i] = (0.9, 0.93, 0.95, 1) if s > 0.1 else (0.13, 0.2, 0.26, 1)
                for n, dr in (('a', u), ('b', vv)):
                    L = 0.2*e + 0.9798*dr; Hh = (L + e)/np.linalg.norm(L + e)
                    c = min(1.0, (38 + 145*max(0, nn@L) + 112*max(0, nn@Hh)**32)/255)
                    img[n][H - 1 - j, i] = (c, c, c, 1)
        for n, A in img.items():
            im = bpy.data.images.new(f'rig_{n}', W, H); im.pixels.foreach_set(A.ravel().astype(np.float32))
            im.filepath_raw = os.path.join(out, ('zebra-' if n == 'zebra' else 'rake-') + k +
                                           ('' if n == 'zebra' else '-' + n) + '.png')
            im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    print('rig render done', out)


# ------------------------------------------------------------------ composition (system python3 + PIL)
def project(c, P, w):
    """Pixel (u, v) of world points P at camera c rendered w px wide (same model as raymap.py)."""
    import numpy as np
    J = json.load(open(os.path.join(REF, 'cameras', c + '.json'))); s = w/J['width']
    F = J['width']*J['lens_mm']/J['sensor_width_mm']*s
    ppx, ppy = (J['width']/2 - J['width']*J['shift_x'])*s, (J['height']/2 + J['width']*J['shift_y'])*s
    a, b, cc, d = J['rotation_quat_wxyz']
    R = np.array([[1 - 2*(cc*cc + d*d), 2*(b*cc - a*d), 2*(b*d + a*cc)],
                  [2*(b*cc + a*d), 1 - 2*(b*b + d*d), 2*(cc*d - a*b)],
                  [2*(b*d - a*cc), 2*(cc*d + a*b), 1 - 2*(b*b + cc*cc)]])
    X = (np.asarray(P, float) - J['location']) @ R
    return np.c_[ppx + F*X[:, 0]/-X[:, 2], ppy - F*X[:, 1]/-X[:, 2]]


def compose(out, prev, cand, boxes=(), seed=0, tag='ab'):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 40)
    os.makedirs(os.path.join(out, 'ab'), exist_ok=True)

    def lab(im, text):
        d = ImageDraw.Draw(im); d.rectangle((0, 0, 30*len(text) + 30, 56), fill=(255, 255, 255))
        d.text((12, 6), text, fill=(0, 0, 0), font=font); return im

    def photo(c, size):
        J = json.load(open(os.path.join(REF, 'cameras', c + '.json')))
        return Image.open(os.path.join(REF, 'photos', J['image'])).convert('RGB').resize(size, Image.LANCZOS)

    def strip(ims, names):
        W = sum(i.width for i in ims) + 20*(len(ims) - 1); S = Image.new('RGB', (W, max(i.height for i in ims)), 'white')
        x = 0
        for im, n in zip(ims, names):
            S.paste(lab(im.copy(), n), (x, 0)); x += im.width + 20
        return S
    views = []
    for ps, cams in (('g', PHOTO), ('n', PHOTO + OWNER), ('f', PHOTO)):
        for c in cams:
            a, b = (Image.open(os.path.join(d, f'{ps}_{c}.png')).convert('RGB') for d in (prev, cand))
            first = photo(c, a.size) if c in PHOTO else None
            ims, names = ([first] if first else []) + [a, b], (['photo'] if first else []) + ['previous', 'candidate']
            strip(ims, names).save(os.path.join(out, f'tri-{ps}-{c}.png'))
            views.append((ps, c, a, b, first))
            for k in boxes:
                bx = BOX[k]; eye = np.array(json.load(open(os.path.join(REF, 'cameras', c + '.json')))['location'])
                ys = (bx[3], bx[4]) if eye[1] > 0 else (-bx[4], -bx[3])          # the side facing the camera
                P = [(x, y, z) for x in bx[1:3] for y in ys for z in bx[5:7]]
                uv = project(c, P, a.width); m = 60
                l, t_ = uv.min(0) - m; r, btm = uv.max(0) + m
                if r < 0 or btm < 0 or l > a.width or t_ > a.height or (r - l) > 0.7*a.width:
                    continue
                box = tuple(int(round(q)) for q in (max(0, l), max(0, t_), min(a.width, r), min(a.height, btm)))
                cr = [i.crop(box) for i in ims]
                strip(cr, names).save(os.path.join(out, f'crop-{k}-{ps}-{c}.png'))
                views.append((f'{ps}:crop {k}', c, cr[-2], cr[-1], cr[0] if first else None))
    rng = random.Random(seed); order = list(range(len(views))); rng.shuffle(order)
    flips = [i % 2 == 0 for i in range(len(views))]; rng.shuffle(flips)      # counterbalanced: half each way
    key = {}
    for n, (i, fl) in enumerate(zip(order, flips)):
        ps, c, a, b, ph = views[i]; X, Y = (b, a) if fl else (a, b)
        ims = ([ph] if ph else []) + [X, Y]; names = (['PHOTO'] if ph else []) + ['X', 'Y']
        strip(ims, names).save(os.path.join(out, 'ab', f'{tag}-{n:02d}.png'))
        key[f'{tag}-{n:02d}'] = dict(view=c, pass_={'g': 'materials', 'n': 'neutral geometry', 'f': 'flat normals'}[ps[0]]
                                     + ps[1:], candidate='X' if fl else 'Y')
    json.dump(key, open(os.path.join(out, f'key-{tag}.json'), 'w'), indent=1)
    print('compose done', out, len(views), 'views')


def packet(out, sources, seed=0):
    """Merge blind pairs from several compose outputs ('dir:regex' on view + pass) into one reviewer folder with new
    shuffled names p01.. ; OUT/../key-<name>.json keeps source, view, pass and which side is the candidate."""
    import re, shutil
    items = []
    for src in sources:
        d, rx = src.split(':', 1)
        for kf in [f for f in os.listdir(d) if f.startswith('key-')]:
            for name, v in json.load(open(os.path.join(d, kf))).items():
                if re.search(rx, v['view'] + ' ' + v['pass_']):
                    items.append((os.path.join(d, 'ab', name + '.png'), dict(v, source=os.path.basename(d))))
    random.Random(seed).shuffle(items); os.makedirs(out, exist_ok=True); key = {}
    for n, (f, v) in enumerate(items, 1):
        shutil.copy(f, os.path.join(out, f'p{n:02d}.png')); key[f'p{n:02d}'] = v
    json.dump(key, open(os.path.join(os.path.dirname(out.rstrip('/')), f'key-{os.path.basename(out.rstrip("/"))}.json'),
                        'w'), indent=1)
    print('packet', out, len(items), 'pairs')


if __name__ == '__main__':
    if '--' in sys.argv:
        a = sys.argv[sys.argv.index('--') + 1:]
        render(a[1], '--bad' in a)
    else:
        a = sys.argv[1:]

        def opt(k, d=None):
            return a[a.index(k) + 1] if k in a else d
        if a[0] == 'packet':
            packet(a[1], [x for x in a[2:] if ':' in x], int(opt('--seed', '0')))
        else:
            compose(a[1], opt('--prev'), opt('--cand'), [b for b in opt('--boxes', '').split(',') if b],
                    int(opt('--seed', '0')), opt('--tag', 'ab'))
