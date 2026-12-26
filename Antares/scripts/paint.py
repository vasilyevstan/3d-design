"""Body colour (owner remark R48): dark bottle green, with body-colour bumpers and mirror housings.

    Blender -b BASE.blend --python-exit-code 1 -P paint.py -- build OUT.blend [--rgb R,G,B]
    Blender -b X.blend    --python-exit-code 1 -P paint.py -- tint OUT.blend --rgb R,G,B   # recolour only
    Blender -b X.blend    --python-exit-code 1 -P paint.py -- ids DIR      # parts left black shown in magenta

The paint is the material 'Matte'; --rgb sets its sRGB colour (default PAINT). The bumper skins, the
chin spoiler and the bumper zones of `body` move from 'Rubber' (shared with the tyres) to the paint;
the mirror housings move from 'Sill' to the paint. Tyres, grilles, lamps, trim and glass are untouched.
Faces are chosen by material and position only, so the script runs on any base.
`tint` sets only the colour of 'Matte' (base and viewport) and moves no faces, so it is safe on a file
that later steps have changed; re-running `build` there could repaint parts those steps own.
"""
import os
import sys

import numpy as np

PAINT = (27, 46, 40)          # sRGB 0-255, from the owner's dark-green sample photographs
BUMPER_OBJECTS = ('bumper_front_skin', 'bumper_rear_skin', 'spoiler_front')
BODY_BUMPER = dict(z_max=18.5, x_front=-55.0, x_rear=44.0)   # body faces of the bumpers and apron
MIRRORS = ('mirror',)


def to_linear(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def slot(obj, name):
    for i, m in enumerate(obj.data.materials):
        if m and m.name == name:
            return i
    return None


def move_faces(obj, src, dst, keep=None):
    me = obj.data
    n = len(me.polygons)
    mi = np.zeros(n, np.int32)
    me.polygons.foreach_get('material_index', mi)
    sel = mi == src
    if keep is not None:
        c = np.zeros(n * 3)
        me.polygons.foreach_get('center', c)
        sel &= keep(c.reshape(-1, 3))
    mi[sel] = dst
    me.polygons.foreach_set('material_index', mi)
    me.update()
    return int(sel.sum())


def set_colour(rgb):
    import bpy
    mat = bpy.data.materials['Matte']
    lin = to_linear(rgb)
    mat.diffuse_color = (*lin, 1.0)
    if mat.node_tree:
        for nd in mat.node_tree.nodes:
            if nd.type == 'BSDF_PRINCIPLED':
                nd.inputs['Base Color'].default_value = (*lin, 1.0)
    return {'paint_srgb': list(rgb), 'paint_linear': [round(float(v), 5) for v in lin]}


def tint(out, rgb):
    import bpy
    R = set_colour(rgb)
    print('TINT', R)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)


def build(out, rgb):
    import bpy
    R = set_colour(rgb)
    for name in BUMPER_OBJECTS:
        o = bpy.data.objects[name]
        R[name] = move_faces(o, slot(o, 'Rubber'), slot(o, 'Matte'))
    b = BODY_BUMPER
    body = bpy.data.objects['body']
    R['body'] = move_faces(body, slot(body, 'Rubber'), slot(body, 'Matte'),
                           keep=lambda c: (c[:, 2] <= b['z_max']) & ((c[:, 0] <= b['x_front']) | (c[:, 0] >= b['x_rear'])))
    for name in MIRRORS:
        o = bpy.data.objects[name]
        R[name] = move_faces(o, slot(o, 'Sill'), slot(o, 'Matte'))
    print('PAINT', R)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)


def ids(d):
    import bpy
    os.makedirs(d, exist_ok=True)
    s = bpy.context.scene
    bpy.data.materials['Rubber'].diffuse_color = (1, 0, 1, 1)
    bpy.data.materials['Sill'].diffuse_color = (1, 1, 0, 1)
    mk = {m.frame: m.camera for m in s.timeline_markers}
    W0, H0 = s.render.resolution_x, s.render.resolution_y
    for f in (11, 2, 1, 3):
        s.frame_set(f)
        s.camera = mk[f]
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1400, int(round(1400 * H0 / W0)), 100
        s.render.filepath = os.path.join(d, f'ids_cam{f:02d}.png')
        bpy.ops.render.render(write_still=True)


def main(argv):
    rgb = PAINT
    if '--rgb' in argv:
        rgb = tuple(float(v) for v in argv[argv.index('--rgb') + 1].split(','))
    if argv[0] == 'build':
        build(argv[1], rgb)
    elif argv[0] == 'tint':
        if '--rgb' not in argv:
            raise SystemExit('tint needs --rgb R,G,B')
        tint(argv[1], rgb)
    elif argv[0] == 'ids':
        ids(argv[1])
    else:
        raise SystemExit('usage: build OUT.blend [--rgb R,G,B] | tint OUT.blend --rgb R,G,B | ids DIR')


if __name__ == '__main__' and '--' in sys.argv:
    main(sys.argv[sys.argv.index('--') + 1:])
