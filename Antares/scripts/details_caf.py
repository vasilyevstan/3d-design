"""C-AF: retrim the two mirrored front lenses on C-AC. Run with -- SPLIT.json OUT.blend."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix


def _lower_frames():
    lamp, indicator = (bpy.data.objects[n] for n in ('lamp_frame_low', 'ind_frame_low'))
    rows = []
    for obj in (lamp, indicator):
        mesh = obj.data
        if (obj.matrix_world != Matrix.Identity(4) or mesh.users != 1 or len(mesh.vertices) != 62
                or [tuple(p.vertices) for p in mesh.polygons] != _faces(31)):
            raise RuntimeError(f'Expected the original two-row lower frame: {obj.name}')
        rows.append(np.array([v.co[:] for v in mesh.vertices]).reshape(2, 31, 3))

    # End on the existing fourth edge's outer vertex, avoiding a sliver beside the new cut.
    left, right = rows
    gap = np.linalg.norm(right[:, 0] - left[:, -1], axis=1)
    start = right[:, 4]
    edge = right[:, 5] - start
    fraction = gap / np.linalg.norm(edge, axis=1)
    if not np.all((fraction > 0) & (fraction < 1)):
        raise RuntimeError('Lower frame gap does not fit the host edge')
    cut = start + fraction[:, None] * edge
    inner = np.concatenate((left, right[:, :5]), axis=1)
    outer = np.concatenate((cut[:, None, :], right[:, 5:]), axis=1)
    for obj, strip in ((lamp, inner), (indicator, outer)):
        mesh = obj.data
        mesh.clear_geometry()
        mesh.from_pydata(strip.reshape(-1, 3).tolist(), [], _faces(strip.shape[1]))
        mesh.update()


def _faces(columns):
    return [(i, i + 1, i + columns + 1, i + columns) for i in range(columns - 1)]


def caf(path):
    split = json.loads(Path(path).read_text())
    for name in ('headlamp', 'indicator'):
        obj = bpy.data.objects[name]
        mesh = obj.data
        if obj.matrix_world != Matrix.Identity(4) or mesh.users != 1:
            raise RuntimeError(f'Unexpected transform or shared lens: {name}')
        points = np.empty((len(mesh.vertices), 3), dtype='<f4')
        mesh.vertices.foreach_get('co', points.ravel())
        # The fitted rows address vertices in the original, unmirrored cage.
        table = split[name]
        if hashlib.sha256(points.tobytes()).hexdigest() != table['source_sha256']:
            raise RuntimeError(f'Expected the C-AC {name} cage in its original order')
        for index, x, y, z in table['vertices']:
            points[index] = x, y, z
        if not np.isfinite(points).all() or hashlib.sha256(points.tobytes()).hexdigest() != table['result_sha256']:
            raise RuntimeError(f'Invalid lens fit: {name}')
        mesh.vertices.foreach_set('co', points.ravel())
        mesh.update()
    _lower_frames()
    bpy.context.view_layer.update()


if __name__ == '__main__':
    table_path, destination = sys.argv[sys.argv.index('--') + 1:]
    caf(table_path)
    bpy.ops.wm.save_as_mainfile(filepath=destination, compress=False)
