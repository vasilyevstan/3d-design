"""Rebuild the lid perimeter from the published Step 194 study."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from deckwindow import ease, edit, studio_mask
from paint2 import arr
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import gaussian_filter1d


SOURCE = '714ba44fe5bf798f6485260f9ede2e8fb9bb974e02534698bff30c33d23900b5'


def shoulder_field(skin):
    tree = BVHTree.FromObject(skin, bpy.context.evaluated_depsgraph_get())
    xs = np.linspace(55, 69, 281)
    ys = np.linspace(19.8, 24.5, 189)
    fields = {}
    for sign in (-1, 1):
        # Limit the sampling kernel to the upper sheet, not the vertical end face.
        def height(x, y):
            hit = tree.ray_cast((x, sign * y, 55), (0, 0, -1))[0]
            return max(hit.z, 31.5) if hit else 31.5

        h = np.array([[height(x, y) for y in ys] for x in xs])
        target = gaussian_filter1d(h, .34 / .025, axis=1, truncate=3)
        fields[sign] = RectBivariateSpline(xs, ys, gaussian_filter1d(target, 2, axis=0))

    def fair(p, part):
        x, y, z = p.T
        a = np.abs(y)
        end = 23.1 - .54 * ease(65, 68, x)
        w = ease(55, 56, x) * (1 - ease(68, 69, x)) * ease(31.5, 31.9, z)
        w *= ease(20.95, 21.42, a) * (1 - ease(end - .6, end, a))
        q = p.copy()
        for sign, field in fields.items():
            keep = (w > 0) & (sign * y > 0)
            # Leave the buried return alone and retain a positive thickness derivative.
            delta = field.ev(x[keep], a[keep]) - z[keep]
            q[keep, 2] += .98 * w[keep] * (1 - ease(.025, .065, np.abs(delta))) * delta
        return q

    return fair


def ribbon(mesh):
    p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
    edges = arr(mesh, 'edges', 'vertices', len(mesh.edges), np.int32, 2)
    # The source has two open strips and unused vertices. Only crossbars exceed
    # 0.2 mm, including the two terminal crossbars on each strip.
    a, b = edges.T
    bars = edges[np.linalg.norm(p[a] - p[b], axis=1) > .2]
    if len(bars) != 1018 or not np.array_equal(np.sort(bars.ravel()), np.unique(edges)):
        raise ValueError('Not the two continuous source ribbons')
    centre = p[bars].mean(1)
    scale = 1 - (1 - .125 / .26) * ease(52.9, 54, centre[:, 0])
    q = p.copy()
    q[bars] = centre[:, None] + (p[bars] - centre[:, None]) * scale[:, None, None]
    q = q.astype(np.float32).astype(float)
    drift = np.linalg.norm(q[bars].mean(1) - centre, axis=1).max()
    faces = arr(mesh, 'loop_triangles', 'vertices', len(mesh.loop_triangles), np.int32, 3)
    check_faces(p, q, faces)
    if drift > .01:
        raise ValueError('Lid centreline moved')
    mesh.vertices.foreach_set('co', q.astype(np.float32).ravel())
    mesh.update()
    return dict(bars=len(bars), drift=float(drift), moved=int(np.any(p != q, axis=1).sum()))


def area_vectors(p, faces):
    a, b, c = p[faces].transpose(1, 0, 2)
    return np.cross(b - a, c - a)


def check_faces(p, q, faces):
    if not np.all((area_vectors(p, faces) * area_vectors(q, faces)).sum(1) > 0):
        raise ValueError('Folded or collapsed lid triangle')


def returns(mesh):
    # Two buried folds under the front of the lid. IDs belong to the digest above.
    ids = np.array([122178, 122222, 122464, 122527, 122599, 122717, 122750, 122842,
                    122907, 123007, 123046, 123103, 123157, 123292, 123355, 465940,
                    465984, 466225, 466288, 466359, 466477, 466509, 466601, 466665,
                    466765, 466804, 466860, 466914, 467049, 467111])
    p = arr(mesh, 'vertices', 'co', len(mesh.vertices), k=3)
    f = arr(mesh, 'loop_triangles', 'vertices', len(mesh.loop_triangles), np.int32, 3)
    f = f[np.isin(f, ids).any(1)]
    fixed = ~np.isin(f, ids)
    neighbours = [np.unique(f[(f == i).any(1)]) for i in ids]
    normals = area_vectors(p, f)
    area = np.linalg.norm(normals, axis=1)
    normals /= area[:, None]
    q = p.copy()
    for _ in range(5):
        q[ids] = [.8 * q[i] + .2 * q[ring].mean(0) for i, ring in zip(ids, neighbours)]
        # Enforce a positive projected area while relaxing the crumpled return.
        for _ in range(16):
            gap = .25 * area - (normals * area_vectors(q, f)).sum(1)
            if gap.max() < 1e-8:
                break
            a, b, c = q[f].transpose(1, 0, 2)
            for j in np.flatnonzero(gap > 0):
                grad = np.cross(normals[j], [c[j] - b[j], a[j] - c[j], b[j] - a[j]])
                grad[fixed[j]] = 0
                q[f[j]] += gap[j] * grad / (grad * grad).sum()
    q = q.astype(np.float32).astype(float)
    check_faces(p, q, f)
    for i in ids:
        mesh.vertices[int(i)].co = q[i]
    mesh.update()
    return dict(moved=len(ids), max_mm=float(np.linalg.norm(q[ids] - p[ids], axis=1).max()))


def main(out, report):
    source = Path(bpy.data.filepath)
    if len({Path(s).resolve() for s in (source, out, report)}) != 3:
        raise ValueError('Use separate input, output and report files')
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE:
        raise ValueError('Use the unmodified Step 194 study')
    skin = bpy.data.objects['boot_skin']
    result = dict(body=returns(bpy.data.objects['body'].data),
                  boot_shut=ribbon(bpy.data.objects['boot_shut'].data),
                  boot_skin=edit(skin, studio_mask(), shoulder_field(skin), preserve_encoding=True))
    if max(result['boot_skin']['max_mm']) > .15:
        raise ValueError('Shoulder displacement exceeded 0.15 mm')
    print('LID', result)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    Path(report).write_text(json.dumps(result, indent=2))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
