"""Round 19 contact sheet: the same whole-car views every iteration.

python3 Antares/scripts/sheet.py iter/NN/antares-NN.blend [--best iter/MM] [--commit-views]
  1. runs Blender headless on the blend (this file in render mode):
     g_<cam>.png  EEVEE, real materials under the frozen S4 look (RENDER below; its hash is printed on the sheet)
     r_<cam>.png  Workbench neutral clay (single grey, no cavity), also the alpha used for the red outline
     notub.png    diagnostic: photo-side green with the cabin tub hidden
  2. composes with PIL: green rows photo | candidate | best at the 4 photo cameras (primary review image), the
     clay row, ortho views with the S1 blueprint lines, the 8 owner cameras in green -> <iter dir>/sheet.png.
Photos stay on the drive (pair-*.png, sheet.png); only model-only images go to Antares/views/r19/ (--commit-views).
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '..', 'agents', 'ref')
CAMS = sorted(f[:-5] for f in os.listdir(os.path.join(REF, 'cameras')) if f.endswith('.json'))
PHOTO = [c for c in CAMS if c.startswith('photo-')]
OWNER = [c for c in CAMS if c.startswith('owner-')]
PXMM = 10.0
ORTHO = {  # name: (rotation euler deg, location, width px, height px, centre (u-axis, v-axis) in mm)
    'side': ((90, 0, 0), (0, -300, 22.5), 1700, 560, (0.0, 22.5)),
    'front': ((90, 0, -90), (-300, 0, 22.5), 720, 560, (0.0, 22.5)),
    'rear': ((90, 0, 90), (300, 0, 22.5), 720, 560, (0.0, 22.5)),
    'top': ((0, 0, 0), (0, 0, 300), 1700, 700, (0.0, 0.0)),
}
DRIVE_W = 1400
# look: world (courtyard, desaturated to neutral grey) and colour management are saved in the blend by shell.look()
RENDER = dict(engine='BLENDER_EEVEE', view='AgX', exposure=0.0, world='courtyard.exr grey', strength=1.0, rot=0.0,
              key=('AREA', 300.0, (-0.5, -0.5, 0.707), 800.0, 2.0e6), ground=(0.3, -0.01), samples=64)
RHASH = __import__('hashlib').sha256(repr(sorted(RENDER.items())).encode()).hexdigest()[:10]


# ------------------------------------------------------------------ Blender side
def render_all(outdir):
    import bpy, math
    from mathutils import Vector
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'PNG'; sc.render.resolution_percentage = 100
    cd = bpy.data.cameras.new('sheet_cam'); co = bpy.data.objects.new('sheet_cam', cd)
    sc.collection.objects.link(co); sc.camera = co
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.clip_start = 0.5; cd.clip_end = 5000

    def shoot(name, w, h):
        sc.render.resolution_x, sc.render.resolution_y = int(w), int(h)
        sc.render.filepath = os.path.join(outdir, name + '.png'); bpy.ops.render.render(write_still=True)

    def cam(c):
        J = json.load(open(os.path.join(REF, 'cameras', c + '.json'))); co.rotation_mode = 'QUATERNION'
        cd.type = 'PERSP'; cd.lens = J['lens_mm']; cd.shift_x = J['shift_x']; cd.shift_y = J['shift_y']
        co.location = J['location']; co.rotation_quaternion = J['rotation_quat_wxyz']
        k = (DRIVE_W if c in PHOTO else 900)/J['width']
        return round(J['width']*k), round(J['height']*k)
    # green: EEVEE with the real materials, key light and a light-grey ground with contact shadow
    R = RENDER; sc.render.engine = R['engine']; sc.view_settings.view_transform = R['view']
    sc.view_settings.exposure = R['exposure']; sc.eevee.taa_render_samples = R['samples']
    sc.render.film_transparent = False
    kind, size, dvec, dist, energy = R['key']; d = Vector(dvec).normalized()
    la = bpy.data.lights.new('key', kind); la.size = size; la.energy = energy
    lo = bpy.data.objects.new('key', la); sc.collection.objects.link(lo); lo.location = d*dist
    lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, R['ground'][1])); gr = bpy.context.object
    gm = bpy.data.materials.new('ground'); gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*(R['ground'][0],)*3, 1.0)
    gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9; gr.data.materials.append(gm)
    for c in PHOTO + OWNER:
        shoot('g_' + c, *cam(c))
    tub = bpy.data.objects.get('tub')
    if tub:
        tub.hide_render = True; shoot('notub', *cam(PHOTO[-1] if 'side' in PHOTO[-1] else 'photo-side'))
        tub.hide_render = False
    # neutral clay: Workbench single grey, flat studio light, no cavity, transparent background (outline alpha)
    gr.hide_render = True; lo.hide_render = True
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sc.view_settings.view_transform = 'Standard'
    sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.6, 0.6, 0.58); sh.show_shadows = False
    sh.show_cavity = False; sh.show_specular_highlight = False
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; sc.display.render_aa = '8'
    for c in PHOTO:
        shoot('r_' + c, *cam(c))
    co.rotation_mode = 'XYZ'
    for n, (rot, loc, w, h, _) in ORTHO.items():
        cd.type = 'ORTHO'; cd.ortho_scale = w/PXMM; cd.shift_x = cd.shift_y = 0.0
        co.location = loc; co.rotation_euler = [math.radians(a) for a in rot]
        shoot('r_' + n, w, h)


# ------------------------------------------------------------------ composition (system python3 + PIL)
def ortho_uv(name, P):
    rot, loc, w, h, (cu, cv) = ORTHO[name]
    x, y, z = P
    u, v = {'side': (x, z), 'front': (-y, z), 'rear': (y, z), 'top': (x, y)}[name]
    return w/2 + (u - cu)*PXMM, h/2 - (v - cv)*PXMM


def compose(outdir, commit_dir=None, best=None):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    font = ImageFont.load_default()
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 26)
    except OSError:
        pass
    T = json.load(open(os.path.join(REF, 'stations.json')))
    BG = (236, 236, 232)

    def flat(im):
        bg = Image.new('RGBA', im.size, BG + (255,)); bg.alpha_composite(im.convert('RGBA')); return bg.convert('RGB')

    def label(im, text):
        d = ImageDraw.Draw(im); d.rectangle((0, 0, 12*len(text) + 20, 34), fill=(255, 255, 255))
        d.text((8, 3), text, fill=(0, 0, 0), font=font); return im
    tiles = {}
    for c in PHOTO:
        J = json.load(open(os.path.join(REF, 'cameras', c + '.json')))
        r = Image.open(os.path.join(outdir, 'r_' + c + '.png')).convert('RGBA')
        ph = Image.open(os.path.join(REF, 'photos', J['image'])).convert('RGB').resize(r.size, Image.LANCZOS)
        a = r.split()[3].point(lambda v: 255 if v > 127 else 0)
        edge = Image.fromarray(np.array(a.filter(ImageFilter.MaxFilter(5)), np.int16).clip(0, 255).astype('uint8'))
        edge = np.array(edge, int) - np.array(a.filter(ImageFilter.MinFilter(3)), int)
        pa = np.array(ph); pa[edge > 0] = (255, 0, 0); ph = Image.fromarray(pa)
        g = Image.open(os.path.join(outdir, 'g_' + c + '.png')).convert('RGB')
        pair = Image.new('RGB', (ph.width*2 + 10, ph.height), (255, 255, 255))
        pair.paste(label(ph.copy(), c + ' (photo, red = model outline)'), (0, 0))
        pair.paste(label(g.copy(), 'model'), (ph.width + 10, 0))
        pair.save(os.path.join(outdir, 'pair-' + c + '.png'))
        tiles['ph_' + c] = label(ph, c + ' photo, red = model outline')
        tiles['g_' + c] = label(g.copy(), f'candidate {os.path.basename(outdir)}')
        bp = best and os.path.join(best, 'g_' + c + '.png')
        tiles['b_' + c] = label(Image.open(bp).convert('RGB') if bp and os.path.exists(bp) else
                                Image.new('RGB', g.size, (255, 255, 255)), f'best {os.path.basename(best or "-")}')
        tiles[c] = label(flat(r), c + ' clay')
        if commit_dir:
            g.save(os.path.join(commit_dir, 'green-' + c.replace('photo-', 'cam-') + '.png'))
            flat(r).save(os.path.join(commit_dir, 'clay-' + c.replace('photo-', 'cam-') + '.png'))
    lines = T['polylines']
    for n in ORTHO:
        im = flat(Image.open(os.path.join(outdir, 'r_' + n + '.png')))
        d = ImageDraw.Draw(im)
        for key, pl in lines.items():
            pts = [p for p in pl['pts'] if all(v == v for v in p)]
            if len(pts) < 2:
                continue
            sides = [pts]
            if not key.endswith('_R') and n in ('front', 'rear', 'top'):
                sides.append([(p[0], -p[1], p[2]) for p in pts])
            for S in sides:
                if n == 'side' and any(p[1] > 0.5 for p in S):
                    continue
                d.line([ortho_uv(n, p) for p in S], fill=(220, 30, 30), width=2)
        label(im, f'{n} ortho, red = S1 blueprint lines')
        im.save(os.path.join(outdir, 'ortho-' + n + '.png')); tiles[n] = im
        if commit_dir:
            im.save(os.path.join(commit_dir, 'clay-ortho-' + n + '.png'))
    for c in OWNER:
        im = label(Image.open(os.path.join(outdir, 'g_' + c + '.png')).convert('RGB'), c)
        tiles[c] = im
        if commit_dir:
            im.save(os.path.join(commit_dir, 'green-' + c + '.png'))
    if os.path.exists(os.path.join(outdir, 'notub.png')):
        tiles['notub'] = label(Image.open(os.path.join(outdir, 'notub.png')).convert('RGB'), 'diagnostic: no cabin tub')
    W = 2820

    def row(names, height):
        ims = [tiles[n] for n in names]; ims = [i.resize((round(i.width*height/i.height), height), Image.LANCZOS)
                                                for i in ims]
        r = Image.new('RGB', (sum(i.width for i in ims) + 10*(len(ims) - 1), height), (255, 255, 255)); x = 0
        for i in ims:
            r.paste(i, (x, 0)); x += i.width + 10
        if r.width > W:
            r = r.resize((W, round(r.height*W/r.width)), Image.LANCZOS)
        return r
    rows = [row([p + c for p in ('ph_', 'g_', 'b_')], 600) for c in PHOTO]
    rows += [row(PHOTO, 330), row(['side', 'front', 'rear'], 380), row(['top'], 420),
             row(OWNER[:4], 330), row(OWNER[4:], 330)] + ([row(['notub'], 330)] if 'notub' in tiles else [])
    it = os.path.basename(outdir.rstrip('/'))
    head = Image.new('RGB', (W, 44), (255, 255, 255)); label(head, f'Round 19 S4 iteration {it}: green (EEVEE, look {RHASH}) photo | candidate | best, then clay, ortho, owner views')
    sheet = Image.new('RGB', (W, 44 + sum(r.height + 12 for r in rows)), (255, 255, 255))
    sheet.paste(head, (0, 0)); y = 44
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height + 12
    sheet.save(os.path.join(outdir, 'sheet.png'))
    print('sheet', os.path.join(outdir, 'sheet.png'))


if __name__ == '__main__':
    try:
        import bpy  # noqa: F401
        render_all(sys.argv[sys.argv.index('--') + 1])
    except ImportError:
        blend = os.path.abspath(sys.argv[1]); out = os.path.dirname(blend)
        env = dict(os.environ, TMPDIR=os.path.join(os.environ.get('ANTARES_DRIVE', '/Volumes/BigMac_Ext/copilot_tmp/antares_r19'), 'tmp'))
        for f in os.listdir(out):           # fail closed: no stale render can stand in for a missing one
            if f.endswith('.png') and f.startswith(('r_', 'g_', 'notub')):
                os.remove(os.path.join(out, f))
        subprocess.run(['/Applications/Blender.app/Contents/MacOS/Blender', '-b', blend, '--python-exit-code', '1',
                        '-P', os.path.abspath(__file__), '--', out], check=True, env=env, stdout=subprocess.DEVNULL)
        cdir = None
        if '--commit-views' in sys.argv:
            cdir = os.path.join(HERE, '..', 'views', 'r19'); os.makedirs(cdir, exist_ok=True)
        best = sys.argv[sys.argv.index('--best') + 1] if '--best' in sys.argv else os.environ.get('BEST')
        compose(out, cdir, best)
