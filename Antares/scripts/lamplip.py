"""Seat the lower graphite return of the centre lamp panel (Step 219).

Blender -b STEP218.blend --python-exit-code 1 -P lamplip.py -- build OUT.blend
Blender -b STEP218.blend --python-exit-code 1 -P lamplip.py -- gates OUT.blend
"""
import hashlib
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backlight import arr, cKDTree
from details_p1 import crossings
import paint2


STEP218 = '0ca25bd6f6361b0e3d986f63543c3350ef12546fe3e90bfaf8ac3061e4c07c34'
PANEL = 'tail_panel_p1_lens'
ROWS = (1188, 1197, 1207, 1216, 1230, 1250, 1273, 1293, 1312, 1320, 1330)


def mesh_data(obj):
    m = obj.data
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    f = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    return p, f


def lip_rows(p, f, graphite):
    x, y, z = p.T
    a, b, c = p[f].transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-14)
    centre = p[f].mean(1)
    face = (n[:, 0] > .9) & (centre[:, 2] > 19.62) & (centre[:, 2] < 19.75)
    lanes = np.arange(.5, 18.)
    line = [np.median(centre[face & (np.abs(np.abs(centre[:, 1]) - t) < .5), 0]) for t in lanes]
    target = np.interp(np.abs(y), lanes, line)
    active = z < 19.60
    active[f[~graphite]] = False
    ids = np.flatnonzero(active)
    dist, mirror = cKDTree(p[ids]).query(p[ids] * [1, -1, 1])
    assert len(ids) == 1806 and dist.max() < .00005 and np.array_equal(mirror[mirror], np.arange(len(ids)))

    # Opposite sides of the thin sheet are staggered in z. Pair by distance,
    # not height, or the underside will stretch as the return is drawn in.
    inner = np.unique(f[(n[:, 0] < -.3) & (n[:, 2] < .25)])
    outer = np.unique(f[(n[:, 0] > .3) & (n[:, 2] > -.25)])
    outer = outer[active[outer]]
    dist, index = cKDTree(p[inner]).query(p[outer])
    back = inner[index]
    assert dist.max() < .04 and len(np.unique(back)) == len(back)
    free = active[back]
    i, j = outer[free], back[free]
    caps = np.setdiff1d(ids, np.union1d(inner, outer))
    assert len(caps) == 4 and np.all(z[np.setdiff1d(inner[active[inner]], back)] >= 19.49)
    return ids, mirror, i, j, caps, target


def seat(p, f, rows, body):
    ids, mirror, i, j, caps, target = rows
    x, y, z = p.T
    room = np.zeros(len(p))
    for k in ids:
        hit = body.ray_cast(Vector((80, y[k], z[k])), Vector((-1, 0, 0)), 25)[0]
        if hit is None:
            raise ValueError('Missing lamp backing')
        room[k] = x[k] - hit.x - .02
    limit = np.minimum(room[i], room[j])
    travel = np.zeros(len(p))
    travel[i] = travel[j] = np.maximum(0, np.minimum(x[i] - target[i], limit))
    for k in caps:
        v = np.unique(f[(f == k).any(1)])
        ends = v[(v != k) & (z[v] < 19.15) & (np.abs(y[v] - y[k]) < .02)]
        assert len(ends) == 2
        travel[k] = travel[ends].mean()
    travel[ids] = np.minimum(travel[ids], travel[ids[mirror]])
    q = p.copy()
    q[:, 0] -= travel
    return q.astype(np.float32).astype(float), room


def check_rows(p, q, rows, room):
    ids, mirror, i, j, caps, target = rows
    dx = p[:, 0] - q[:, 0]
    assert np.array_equal(p[:, 1:], q[:, 1:]) and np.isin(np.flatnonzero(dx), ids).all()
    assert np.array_equal(dx[ids], dx[ids[mirror]]) and np.all(dx >= 0)
    assert np.max(np.abs(dx[i] - dx[j])) <= .005
    seat_x = p[i, 0] - np.minimum(room[i], room[j])
    goal = np.minimum(p[i, 0], np.maximum(target[i], seat_x))
    return np.max(np.abs(q[i, 0] - goal))


def set_panel(q):
    m = bpy.data.objects[PANEL].data
    m.vertices.foreach_set('co', q.astype(np.float32).ravel())
    m.update()
    bpy.context.view_layer.update()


def side_rows(side):
    scene = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    eye = Vector((10, side * 260, 40))
    rot = (Vector((0, 0, 22)) - eye).to_track_quat('-Z', 'Y')
    outline, hits, reach = [], 0, 0
    for v in np.arange(400.125, 407., .25):
        first = True
        for u in np.arange(82.125, 96., .25):
            ray = rot @ Vector((side * (u - 820), 360 - v, -1640 * 55 / 36))
            hit, pt, _, _, obj, _ = scene.ray_cast(dg, eye, ray.normalized(), distance=450)
            if not hit:
                continue
            if first:
                outline.append(-u)
                reach = max(reach, pt.x)
                first = False
            if u >= 91:
                break
            if v < 405.5 and obj.name == PANEL:
                hits += 1
        if first:
            raise ValueError('Missing side outline')
    return np.array(outline), hits, reach


def photo_rows(camera, rows, folder):
    """Native three-row 50% alpha crossing, not a threshold on the paint."""
    sc = bpy.context.scene
    sc.timeline_markers.clear()
    paint2.camera(camera)
    r = sc.render
    w, h = r.resolution_x, r.resolution_y
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.use_border = r.use_compositing = r.use_sequencer = False
    r.engine = 'BLENDER_WORKBENCH'
    r.film_transparent = True
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA'
    r.image_settings.color_depth = '16'
    sc.display.render_aa = '8'
    sh = sc.display.shading
    sh.light, sh.color_type = 'FLAT', 'SINGLE'
    sh.show_object_outline = sh.show_shadows = sh.show_cavity = sh.show_xray = False
    r.filepath = str(folder / 'mask.png')
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(r.filepath)
    pixels = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    alpha = pixels.reshape(h, w, 4)[::-1, :, 3]
    result = []
    for v in rows:
        a = alpha[v - 1:v + 2].mean(0)
        i = np.flatnonzero((a[:-1] >= .5) & (a[1:] < .5))[-1]
        result.append(i + (.5 - a[i]) / (a[i + 1] - a[i]))
    return np.array(result)


def projection(tag, folder):
    sides = [side_rows(s) for s in (1, -1)]
    native = photo_rows('photo-side', ROWS, folder)
    green = photo_rows('green-side', range(1369, 1392), folder)
    err = (native[0] - 3198.5) / 19.08
    print('GL2', tag, 'v1188 mm', err, 'tips / max X', [a[1:] for a in sides], flush=True)
    return np.concatenate([sides[0][0], sides[1][0], native, green]), err, sides


def check_outline(src, out, p, q):
    # Render the row envelope in the same cameras: projection includes perspective,
    # the painted metal behind the panel and the original antialiasing footprint.
    samples = {}
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        for tag in ('original', 'hidden', 'half', 'envelope', 'saved'):
            bpy.ops.wm.open_mainfile(filepath=str(out if tag == 'saved' else src), load_ui=False, use_scripts=False)
            if tag == 'hidden':
                obj = bpy.data.objects[PANEL]
                obj.hide_render = True
                obj.hide_set(True)
                bpy.context.view_layer.update()
            elif tag in ('half', 'envelope'):
                set_panel((p + q) / 2 if tag == 'half' else q)
            samples[tag] = projection(tag, Path(tmp))
    bound = np.maximum(samples['hidden'][0], samples['envelope'][0])
    for tag in ('original', 'half', 'saved'):
        delta = samples[tag][0] - bound
        print('GL2-L', tag, 'max excess px', delta.max())
        if tag == 'saved':
            assert delta.max() <= 0
        else:
            assert delta[:56].max() > 1 and delta[56] > .19
    actual, err, sides = samples['saved']
    assert all(hits == 0 for _, hits, _ in sides)
    assert np.max(np.abs(actual[57:67] - samples['original'][0][57:67])) <= .001 * 19.08
    assert err < .6176 and abs(samples['original'][1] - .617553) < .001
    print('GL2-L PASS; original GL2 OPEN', err, 'body floor', samples['hidden'][1])


def frozen():
    result = {}
    for obj in bpy.context.scene.objects:
        h = hashlib.sha256(np.asarray(obj.matrix_world).tobytes())
        if obj.type == 'MESH':
            m = obj.data
            h.update(repr([s.name if s else None for s in m.materials]).encode())
            if obj.name != PANEL:
                h.update(arr(m, 'vertices', 'co', len(m.vertices), np.float32, 3).tobytes())
                h.update(arr(m, 'corner_normals', 'vector', len(m.loops), np.float32, 3).tobytes())
            sharp = arr(m, 'edges', 'use_edge_sharp', len(m.edges), bool)
            if obj.name == PANEL:
                assert sharp.sum() == 1946 and not m.has_custom_normals and not m.uv_layers
            h.update(sharp.tobytes())
            for field, attr, width in [('edges', 'vertices', 2), ('polygons', 'material_index', 1),
                                       ('polygons', 'loop_total', 1), ('loops', 'vertex_index', 1)]:
                h.update(arr(m, field, attr, len(getattr(m, field)), np.int32, width).tobytes())
            h.update(arr(m, 'polygons', 'use_smooth', len(m.polygons), bool).tobytes())
            for u in m.uv_layers:
                h.update(u.name.encode())
                h.update(arr(u, 'data', 'uv', len(m.loops), np.float32, 2).tobytes())
        elif obj.type == 'CAMERA':
            c = obj.data
            h.update(np.asarray([c.lens, c.sensor_width, c.shift_x, c.shift_y]).tobytes())
        result[obj.name] = h.digest()
    return result


def check_crossings(p, f):
    bad = p.copy()
    bad[np.argmin(np.linalg.norm(p - [70.988, 13.6218, 26.7929], axis=1))] += [-.125, 0, .125]
    control = 0
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or obj.name == PANEL:
            continue
        v, t = mesh_data(obj)
        mat = np.asarray(obj.matrix_world)
        v = v @ mat[:3, :3].T + mat[:3, 3]
        if v[:, 0].max() <= 69:
            continue
        g = v[t]
        t = t[(g[:, :, 0].max(1) > 69) & (g[:, :, 2].min(1) < 28) & (g[:, :, 2].max(1) > 19)]
        if not len(t):
            continue
        ids, local = np.unique(t, return_inverse=True)
        for trial in (p, bad):
            hits, count, _ = crossings(trial, f, v[ids], local.reshape(-1, 3))
            assert count <= 100000
            if trial is p:
                assert not hits, (obj.name, hits)
            else:
                control += hits
    assert control > 0
    print('GL3 crossings 0; displaced control', control)


def cmd_gates(out, p, q, f, rows, room, body, moved):
    src = Path(bpy.data.filepath)
    before = frozen()
    ids, mirror, i, j, caps, target = rows
    straight_gap = np.min(room[j] + .02 - np.maximum(0, p[i, 0] - target[i]))
    assert straight_gap < 0
    print('GL3 straight control gap', straight_gap)
    for label, trial in [('original', p), ('half', (p + q) / 2)]:
        error = check_rows(p, trial, rows, room)
        print('GL1-F1', label, 'error mm', error)
        assert error > .010
    bpy.ops.wm.open_mainfile(filepath=str(out), load_ui=False, use_scripts=False)
    saved, faces = mesh_data(bpy.data.objects[PANEL])
    assert np.array_equal(saved, q) and np.array_equal(faces, f) and frozen() == before
    error = check_rows(p, saved, rows, room)
    assert error <= .010
    print('GL1-F1 PASS; row error mm', error, 'reach over face', np.max(saved[ids, 0] - target[ids]))
    gap = min(body.find_nearest(Vector(saved[k]))[3] for k in moved)
    assert gap >= .01
    check_crossings(saved, f)
    print('GL3 PASS; minimum clearance mm', gap, flush=True)
    check_outline(src, out, p, q)


def main(command, out):
    src = Path(bpy.data.filepath)
    if src.resolve() == out.resolve() or hashlib.sha256(src.read_bytes()).hexdigest() != STEP218:
        raise ValueError('Use Step 218 and a separate output file')
    obj = bpy.data.objects[PANEL]
    assert obj.matrix_world.is_identity and not obj.modifiers
    m = obj.data
    p, f = mesh_data(obj)
    mat = arr(m, 'loop_triangles', 'material_index', len(f), np.int32)
    assert m.materials[2].name.startswith('Graphite')
    rows = lip_rows(p, f, mat == 2)
    body = BVHTree.FromObject(bpy.data.objects['body'], bpy.context.evaluated_depsgraph_get())
    q, room = seat(p, f, rows, body)
    assert check_rows(p, q, rows, room) <= .010
    moved = np.flatnonzero(p[:, 0] != q[:, 0])
    print('Lamp return', len(moved), 'peak mm', np.max(p[:, 0] - q[:, 0]), flush=True)
    if command == 'build':
        if out.exists():
            raise FileExistsError(out)
        set_panel(q)
        bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    elif command == 'gates':
        cmd_gates(out, p, q, f, rows, room, body, moved)
    else:
        raise ValueError(command)


if __name__ == '__main__':
    command, dest = sys.argv[sys.argv.index('--') + 1:]
    main(command, Path(dest).resolve())
