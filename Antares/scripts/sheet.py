"""Round 19 contact sheet: the same whole-car views every iteration.

python3 Antares/scripts/sheet.py /Volumes/BigMac_Ext/copilot_tmp/antares_r19/iter/NN/antares-NN.blend [--commit-views]
  1. runs Blender headless on the blend (this file in render mode) -> r_<view>.png (Workbench clay, alpha)
  2. composes with PIL: photo | model pairs with the model silhouette in red on the photo, ortho views with the
     S1 blueprint polylines, the 8 owner cameras -> <iter dir>/sheet.png and the single images.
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


# ------------------------------------------------------------------ Blender side
def render_all(outdir):
    import bpy, math
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False
    sh.show_cavity = True; sh.cavity_type = 'SCREEN'   # world cavity sampling mottled the clay; sh.show_object_outline = False
    sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'; sc.render.resolution_percentage = 100
    sc.display.render_aa = '8'
    cd = bpy.data.cameras.new('sheet_cam'); co = bpy.data.objects.new('sheet_cam', cd)
    sc.collection.objects.link(co); sc.camera = co
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.clip_start = 0.5; cd.clip_end = 5000
    co.rotation_mode = 'QUATERNION'

    def shoot(name, w, h):
        sc.render.resolution_x, sc.render.resolution_y = int(w), int(h)
        sc.render.filepath = os.path.join(outdir, 'r_' + name + '.png'); bpy.ops.render.render(write_still=True)
    for c in PHOTO + OWNER:
        J = json.load(open(os.path.join(REF, 'cameras', c + '.json')))
        cd.type = 'PERSP'; cd.lens = J['lens_mm']; cd.shift_x = J['shift_x']; cd.shift_y = J['shift_y']
        co.location = J['location']; co.rotation_quaternion = J['rotation_quat_wxyz']
        k = (DRIVE_W if c in PHOTO else 900)/J['width']
        shoot(c, round(J['width']*k), round(J['height']*k))
    # dark-green satin paint row (photo cameras): body almost-black green, black trim, silver brightwork
    sh.show_specular_highlight = True; sh.show_cavity = False
    GREEN = dict(clay_body=((0.012, 0.03, 0.02), 0.0, 0.3), clay_dark=((0.01, 0.01, 0.01), 0.0, 0.8),
                 clay_tyre=((0.015, 0.015, 0.015), 0.0, 0.9), clay_grille=((0.01, 0.01, 0.01), 0.0, 0.5),
                 clay_disc=((0.72, 0.72, 0.74), 0.0, 0.25), clay_exhaust=((0.6, 0.6, 0.6), 0.0, 0.3),
                 clay_chrome=((0.85, 0.85, 0.86), 0.0, 0.15), clay_lamp=((0.9, 0.92, 0.95), 0.0, 0.1),
                 clay_tail=((0.45, 0.02, 0.02), 0.0, 0.2), clay_smoke=((0.06, 0.03, 0.03), 0.0, 0.2),
                 clay_trim=((0.012, 0.012, 0.012), 0.0, 0.5), clay_ind=((0.86, 0.85, 0.82), 0.0, 0.1))
    keep = {m.name: (tuple(m.diffuse_color), m.metallic, m.roughness) for m in bpy.data.materials}
    for m in bpy.data.materials:
        if m.name in GREEN:
            c, mt, r = GREEN[m.name]; m.diffuse_color = (*c, 1.0); m.metallic = mt; m.roughness = r
    co.rotation_mode = 'QUATERNION'
    for c in PHOTO:
        J = json.load(open(os.path.join(REF, 'cameras', c + '.json')))
        cd.type = 'PERSP'; cd.lens = J['lens_mm']; cd.shift_x = J['shift_x']; cd.shift_y = J['shift_y']
        co.location = J['location']; co.rotation_quaternion = J['rotation_quat_wxyz']
        k = DRIVE_W/J['width']; shoot('g_' + c, round(J['width']*k), round(J['height']*k))
    for m in bpy.data.materials:
        if m.name in keep:
            m.diffuse_color, m.metallic, m.roughness = keep[m.name]
    sh.show_specular_highlight = False; sh.show_cavity = True
    co.rotation_mode = 'XYZ'
    for n, (rot, loc, w, h, _) in ORTHO.items():
        cd.type = 'ORTHO'; cd.ortho_scale = w/PXMM; cd.shift_x = cd.shift_y = 0.0
        co.location = loc; co.rotation_euler = [math.radians(a) for a in rot]
        shoot(n, w, h)


# ------------------------------------------------------------------ composition (system python3 + PIL)
def ortho_uv(name, P):
    rot, loc, w, h, (cu, cv) = ORTHO[name]
    x, y, z = P
    u, v = {'side': (x, z), 'front': (-y, z), 'rear': (y, z), 'top': (x, y)}[name]
    return w/2 + (u - cu)*PXMM, h/2 - (v - cv)*PXMM


def compose(outdir, commit_dir=None):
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
        m = flat(r)
        pair = Image.new('RGB', (ph.width*2 + 10, ph.height), (255, 255, 255))
        pair.paste(label(ph, c + ' (photo, red = model outline)'), (0, 0)); pair.paste(label(m, 'model'), (ph.width + 10, 0))
        pair.save(os.path.join(outdir, 'pair-' + c + '.png')); tiles[c] = pair
        if commit_dir:
            m.save(os.path.join(commit_dir, 'clay-' + c.replace('photo-', 'cam-') + '.png'))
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
    for c in PHOTO:
        im = label(flat(Image.open(os.path.join(outdir, 'r_g_' + c + '.png'))), c + ' dark green')
        tiles['g_' + c] = im
        if commit_dir:
            im.save(os.path.join(commit_dir, 'green-' + c.replace('photo-', 'cam-') + '.png'))
    for c in OWNER:
        im = label(flat(Image.open(os.path.join(outdir, 'r_' + c + '.png'))), c)
        tiles[c] = im
        if commit_dir:
            im.save(os.path.join(commit_dir, 'clay-' + c + '.png'))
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
    rows = [row(PHOTO[:2], 470), row(PHOTO[2:], 420), row(['side', 'front', 'rear'], 380), row(['top'], 420),
            row(OWNER[:4], 330), row(OWNER[4:], 330),
            row(['g_' + c for c in PHOTO], 330)]
    it = os.path.basename(outdir.rstrip('/'))
    head = Image.new('RGB', (W, 44), (255, 255, 255)); label(head, f'Round 19 S3 clay + dark green, iteration {it}')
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
        env = dict(os.environ, TMPDIR='/Volumes/BigMac_Ext/copilot_tmp/antares_r19/tmp')
        subprocess.run(['/Applications/Blender.app/Contents/MacOS/Blender', '-b', blend, '-P', os.path.abspath(__file__),
                        '--', out], check=True, env=env, stdout=subprocess.DEVNULL)
        cdir = None
        if '--commit-views' in sys.argv:
            cdir = os.path.join(HERE, '..', 'views', 'r19'); os.makedirs(cdir, exist_ok=True)
        compose(out, cdir)
