"""Shut lines as dark continuous gaps (R65 catalogue C65-02): door shuts A, B, C (C down the rear arch), the bonnet
side shuts and the boot-lid side shuts, both sides.

One new object `shut_gap`: a 0.20 mm black ribbon (0.12 mm on the bonnet; private material 'Shut gap': black,
metallic 1 so the studio specular is black too, roughness 1) laid over each
shut groove, lifted 0.03 mm off the outermost surface of body / shut_bonnet / shut_arch / seam_core. Nothing else is
touched: no existing vertex, face, slot or material changes (the paint `Matte`, glass, lamps, wheels untouched).
Centrelines, widths, photo segments and gate limits are in agents/ref/shutlines.json.

    Blender -b BASE.blend --python-exit-code 1 -P shutlines.py -- build OUT.blend [cand|ctl_hairline|ctl_wide]
    Blender -b X.blend    --python-exit-code 1 -P shutlines.py -- render OUTDIR TAG [view,view,...]
    Blender -b X.blend    --python-exit-code 1 -P shutlines.py -- manifest OUT.json
    python3 shutlines.py gates PHOTODIR CANDDIR CANDTAG BASE_MANIFEST CAND_MANIFEST

build refuses a base that already has `shut_gap` or whose four surface objects do not hash to Step 162's.
Controls (each must fail a gate): ctl_hairline (shut C left as the Step 162 hairline), ctl_wide (0.45 mm ribbons, 0.27 mm on the bonnet: the catalogue's suggested width).
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
try:
    import bpy
except ImportError:
    bpy = None

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REF = ROOT / 'agents' / 'ref'
CFG = json.loads((REF / 'shutlines.json').read_text())


def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dt); getattr(me, what).foreach_get(attr, a)
    return a.reshape(n, k) if k > 1 else a


def geo_hash(o):
    me = o.data; h = hashlib.sha256()
    h.update(arr(me, 'vertices', 'co', len(me.vertices), np.float32, 3).tobytes())
    h.update(arr(me, 'loops', 'vertex_index', len(me.loops), np.int64).tobytes())
    h.update(arr(me, 'polygons', 'material_index', len(me.polygons), np.int64).tobytes())
    h.update(np.array(o.matrix_world, np.float64).tobytes())
    return h.hexdigest()


# ---------------------------------------------------------------- build
def ribbon(trees, P, g, w, lift, rad, skin):
    """Strip along centreline P (n x 3): left/right edge points lifted off the outermost hit surface."""
    from mathutils import Vector
    body = trees[0]; N = []
    for p in P:
        acc = np.zeros(3)
        for co, nr, _, _ in body.find_nearest_range(Vector(p), rad):
            nr = np.array(nr)
            if nr @ g > 0:
                acc += nr
        N.append(acc / (np.linalg.norm(acc) + 1e-12) if acc.any() else g / np.linalg.norm(g))
    N = np.array(N)
    Np = np.pad(N, ((2, 2), (0, 0)), mode='edge'); N = sum(Np[i:i + len(N)] for i in range(5))
    N /= np.linalg.norm(N, axis=1)[:, None]
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    U = np.cross(T, N); U /= np.linalg.norm(U, axis=1)[:, None]
    V = []
    for p, n, u in zip(P, N, U):
        h = -1e9
        for s in np.linspace(-w / 2 - skin, w / 2 + skin, 9):     # reach past the groove lips to the skin
            q = p + s * u
            for t in trees:
                hit = t.ray_cast(Vector(q + 2.0 * n), Vector(-n), 4.0)
                if hit[0] is not None:
                    h = max(h, float((np.array(hit[0]) - p) @ n))
        if h < -1e8:
            raise SystemExit(f'no surface under shut point {p}')
        c = p + (h + lift) * n
        V += [c - w / 2 * u, c + w / 2 * u]
    return np.array(V)


def cmd_build(out, variant='cand'):
    from mathutils.bvhtree import BVHTree
    if CFG['object'] in bpy.data.objects:
        sys.exit('REFUSED: shut_gap already present')
    for n, hsh in CFG['base'].items():
        got = geo_hash(bpy.data.objects[n])
        if got != hsh:
            sys.exit(f'REFUSED: {n} is not the Step 162 mesh (hash {got[:12]})')
    dg = bpy.context.evaluated_depsgraph_get()
    trees = [BVHTree.FromObject(bpy.data.objects[n], dg) for n in CFG['surfaces']]
    w = CFG['width_mm'][variant]; verts, faces, rep = [], [], {}
    for shut, P in CFG['centrelines_left'].items():
        if variant == 'ctl_hairline' and shut in CFG['hairline_omit']:
            continue
        for sgn in (-1, 1):
            Q = np.array(P) * [1, -sgn, 1] if sgn == 1 else np.array(P)
            g = np.array(CFG['guess_normal'][shut], float) * [1, 1 if sgn == -1 else -1, 1]
            ws = w * CFG['width_factor'].get(shut, 1.0)
            V = ribbon(trees, Q, g, ws, CFG['lift_mm'], CFG['normal_radius_mm'], CFG['skin_reach_mm'])
            b = len(verts); m = len(V) // 2
            verts += V.tolist()
            for i in range(m - 1):
                f = [b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2]
                faces.append(f if sgn == -1 else f[::-1])
            rep[f'{shut}{"L" if sgn == -1 else "R"}'] = dict(stations=m, width_mm=round(ws, 4))
    me = bpy.data.meshes.new(CFG['object']); me.from_pydata(verts, [], faces); me.update()
    mat = bpy.data.materials.new(CFG['material']); mat.diffuse_color = CFG['material_rgba']
    mat.roughness = CFG['roughness']; mat.metallic = CFG['metallic']; me.materials.append(mat)
    ob = bpy.data.objects.new(CFG['object'], me)
    for c in bpy.data.objects['shut_bonnet'].users_collection:
        c.objects.link(ob)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
    rep = dict(variant=variant, width_mm=w, stations=rep, faces=len(faces))
    Path(out).with_suffix('.json').write_text(json.dumps(rep, indent=1)); print('BUILD', json.dumps(rep), flush=True)


# ---------------------------------------------------------------- render / manifest
def camera(view):
    d = json.loads((REF / 'cameras' / f'{view}.json').read_text()); S = bpy.context.scene
    cd = bpy.data.cameras.new('shl-' + view); o = bpy.data.objects.new('shl-' + view, cd); S.collection.objects.link(o)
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
    S.display.render_aa = '16'; S.render.resolution_percentage = 100; S.render.use_border = False
    S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'
    S.render.image_settings.color_depth = '8'
    for v in views or CFG['views']:
        camera(v); S.render.filepath = f'{outdir}/{tag}_{v}.png'; bpy.ops.render.render(write_still=True)
        print('RENDER', tag, v, flush=True)


def cmd_manifest(out):
    rows = {}
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        rows[o.name] = dict(geo=geo_hash(o), mats=[s.material.name if s.material else '' for s in o.material_slots],
                            verts=len(o.data.vertices), faces=len(o.data.polygons))
    mats = {m.name: dict(diffuse=[round(x, 6) for x in m.diffuse_color], roughness=round(m.roughness, 6),
                         metallic=round(m.metallic, 6)) for m in bpy.data.materials}
    Path(out).write_text(json.dumps(dict(objects=rows, materials=mats), indent=1)); print('MANIFEST', len(rows), flush=True)


# ---------------------------------------------------------------- plain-python measures and gates
S_ = np.arange(-16, 16.01, 0.25)


def lum(p, scale=1.0):
    from PIL import Image
    im = Image.open(p).convert('L')
    if scale != 1.0:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    return np.asarray(im).astype(float)


def seg_measure(a, p0, p1, scale=1.0, search=10, step=4):
    """Perpendicular profiles every `step` px along a traced photo segment: (FWHM px, relative depth, low, base)."""
    from scipy.ndimage import map_coordinates
    p0 = np.array(p0) * scale; p1 = np.array(p1) * scale; L = np.linalg.norm(p1 - p0); t = (p1 - p0) / L
    d = np.array([-t[1], t[0]]); R = []
    e = max(3.0, 6 * scale); E = max(6.0, 12 * scale)
    for s in np.arange(0, L + 0.01, max(1.0, step * scale)):
        xy = (p0 + s * t)[None, :] + S_[:, None] * d[None, :]; r = map_coordinates(a, [xy[:, 1], xy[:, 0]], order=1)
        win = np.abs(S_) <= search * max(scale, 0.5); i = np.flatnonzero(win)[np.argmin(r[win])]; lo = r[i]; si = S_[i]
        fl = lambda x0, x1: r[(S_ >= x0) & (S_ <= x1)]
        base = min(np.median(fl(si - E, si - e)), np.median(fl(si + e, si + E))); half = lo + (base - lo) / 2
        a_ = i
        while a_ > 0 and r[a_] < half:
            a_ -= 1
        b = i
        while b < len(r) - 1 and r[b] < half:
            b += 1
        R.append(((b - a_) * 0.25, (base - lo) / max(base, 1.0), lo, base))
    return np.array(R)


def stats(img, p0, p1, scale=1.0):
    M = seg_measure(lum(img, scale), p0, p1, scale)
    return dict(w=float(np.median(M[:, 0])), rd=float(np.median(M[:, 1])),
                cont=float((M[:, 1] >= CFG['gate']['cont_rd']).mean()), lo=float(np.median(M[:, 2])))


def cmd_gates(photodir, cdir, ctag, bman, cman):
    G = CFG['gate']; ok = True

    def gate(name, cond, txt):
        nonlocal ok
        ok &= bool(cond); print(f'GATE {"PASS" if cond else "FAIL"} {name} | {txt}', flush=True)
    for v, segs in CFG['segments'].items():
        ws = CFG['whole_scale'][v]
        for k, (p0, p1) in segs.items():
            ph = stats(f'{photodir}/{v}.png', p0, p1); md = stats(f'{cdir}/{ctag}_{v}.png', p0, p1)
            phw = stats(f'{photodir}/{v}.png', p0, p1, ws); mdw = stats(f'{cdir}/{ctag}_{v}.png', p0, p1, ws)
            r = md['w'] / ph['w']
            gate(f'dark {v} {k}', md['rd'] >= G['rd_native_min'] and md['cont'] >= G['cont_min'],
                 f"model rd {md['rd']:.2f} cont {md['cont']:.2f} lo {md['lo']:.0f} (photo rd {ph['rd']:.2f} cont {ph['cont']:.2f}); "
                 f"need rd>={G['rd_native_min']} cont>={G['cont_min']}")
            gate(f'width {v} {k}', G['width_ratio'][0] <= r <= G['width_ratio'][1],
                 f"model FWHM {md['w']:.1f}px photo {ph['w']:.1f}px ratio {r:.2f} in {G['width_ratio']}")
            gate(f'whole {v} {k}', mdw['rd'] >= G['rd_whole_min'],
                 f"x{ws} model rd {mdw['rd']:.2f} (photo {phw['rd']:.2f}); need >={G['rd_whole_min']}")
    b = json.loads(Path(bman).read_text()); c = json.loads(Path(cman).read_text())
    changed = sorted(n for n in c['objects'] if b['objects'].get(n) != c['objects'][n])
    gone = sorted(set(b['objects']) - set(c['objects']))
    gate('scope objects', changed == [CFG['object']] and not gone, f'changed/added {changed} removed {gone}')
    mch = sorted(n for n in c['materials'] if b['materials'].get(n) != c['materials'][n])
    gate('scope materials', mch == [CFG['material']] and set(b['materials']) <= set(c['materials']),
         f"changed/added {mch}; Matte {c['materials'].get('Matte')}")
    print('ALL GATES', 'PASS' if ok else 'FAIL', flush=True)
    return ok


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2] if len(a) > 2 else 'cand')
    elif a[0] == 'render':
        cmd_render(a[1], a[2], a[3].split(',') if len(a) > 3 else None)
    elif a[0] == 'manifest':
        cmd_manifest(a[1])
    elif a[0] == 'hash':
        print(json.dumps({n: geo_hash(bpy.data.objects[n]) for n in CFG['surfaces']}))
    elif a[0] == 'gates':
        sys.exit(0 if cmd_gates(*a[1:6]) else 1)
