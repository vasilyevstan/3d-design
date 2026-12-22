"""C-AM: continuous upper rear lamp divider and darker lid inserts. Run on C-AJ with -- OUT.blend."""
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from details_caj import LID


def _upper_step(mesh):
    # Follow the same return around the corner. A cut in X leaves a silver stub.
    band = {}
    edges = {}
    for face in mesh.polygons:
        x, y, z = face.center
        if (face.material_index == 2 and 14 <= abs(y) <= 27
                and 24.20 <= z <= 24.60 and abs(face.normal.z) < 0.30):
            band[face.index] = x
            for edge in face.edge_keys:
                edges.setdefault(edge, []).append(face.index)
    selected = {i for i, x in band.items() if x >= 68}
    pending = list(selected)
    seeds = len(selected)
    while pending:
        for edge in mesh.polygons[pending.pop()].edge_keys:
            for neighbor in edges[edge]:
                if neighbor not in selected:
                    selected.add(neighbor)
                    pending.append(neighbor)
    if (seeds, len(selected)) != (562, 730):
        raise RuntimeError(f'Unexpected lamp step: {seeds} rear, {len(selected)} total')
    return selected


def rear_lamps():
    lamp = bpy.data.objects['tail_lamp_p1_lens']
    panel = bpy.data.objects['tail_panel_p1_lens']
    for obj, slots in ((lamp, ['cac_red_lamp', 'caj_dark_corner', 'trim_black']),
                       (panel, ['caj_red_lid', 'cac_dark'])):
        if (obj.matrix_world != Matrix.Identity(4) or obj.data.users != 1
                or [s.material.name for s in obj.material_slots] != slots):
            raise RuntimeError(f'Expected the C-AJ lens: {obj.name}')
    faces = _upper_step(lamp.data)
    red = panel.material_slots[0].material
    lamp.data.materials.append(red)
    for i in faces:
        lamp.data.polygons[i].material_index = 3
    lamp.data.update()

    # Keep the divider on the original red. Only the lid insert is darker.
    lid = red.copy()
    lid.name = 'cam_red_lid'
    colors = [s for n in lid.node_tree.nodes if n.bl_idname == 'ShaderNodeMix'
              for s in n.inputs if s.type == 'RGBA' and s.name == 'A'
              and all(abs(s.default_value[i] - c) < 1e-7 for i, c in enumerate(LID))]
    if len(colors) != 1:
        raise RuntimeError('Expected one C-AJ lid base colour')
    colors[0].default_value = (*[0.75 * c for c in LID], 1.0)
    panel.material_slots[0].material = lid


if __name__ == '__main__':
    destination, = sys.argv[sys.argv.index('--') + 1:]
    rear_lamps()
    bpy.ops.wm.save_as_mainfile(filepath=destination, compress=False)
