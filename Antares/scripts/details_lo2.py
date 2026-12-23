"""LO2: claret rear lenses and a neutral smoked band. Run on C-AU with -- OUT.blend."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from details_caj import _Lens


class _Finish(_Lens):
    def __init__(self, obj, slot, name):
        self.material = obj.material_slots[slot].material
        if self.material.name != name or self.material.users != 1:
            raise RuntimeError(f'Expected a dedicated C-AU finish: {name}')
        self.tree = self.material.node_tree
        self.link = self.tree.links.new
        self.nodes = self.tree.nodes
        self.y = self.nodes['caj_05'].outputs[0]
        self.wrap = self.ramp(self.y, 23.3, 25.4, 0.0, 1.0)


def rear_optics():
    lamp = bpy.data.objects['tail_lamp_p1_lens']
    panel = bpy.data.objects['tail_panel_p1_lens']
    if (len(lamp.material_slots), len(panel.material_slots)) != (5, 3):
        raise RuntimeError('Expected the C-AU rolled rear lenses')
    lid = panel.material_slots[0].material
    if lid.name != 'cam_red_lid' or lid.users != 1:
        raise RuntimeError('Expected the dedicated C-AM lid finish')
    for slot, node in ((0, 'caj_16'), (1, 'caj_18')):
        if lamp.material_slots[slot].material.node_tree.nodes[node].inputs['A'].is_linked:
            raise RuntimeError('Expected the original C-AU field colours')

    red = _Finish(lamp, 0, 'cac_red_lamp')
    smoke = _Finish(lamp, 1, 'caj_dark_corner')
    upper = red.math('GREATER_THAN', red.nodes['caj_02'].outputs['Z'], 24.47)
    tint = red.mix(red.math('MAXIMUM', upper, red.wrap),
                   (0.032, 0.00755, 0.0109), (0.043, 0.00935, 0.01435))
    red.link(tint, red.nodes['caj_16'].inputs['A'])

    # The lower reflector fades toward the boot shut, inside the existing cell mask.
    lower = red.nodes['caj_15']
    lower.inputs['A'].default_value = (0.37, 0.001, 0.016, 1.0)
    lower.inputs['B'].default_value = (0.168, 0.008, 0.013, 1.0)
    cell = red.node('VectorMath', operation='SCALE')
    red.link(lower.outputs['Result'], cell.inputs[0])
    red.link(red.ramp(red.y, 17.75, 18.64, 0.29, 1.0), cell.inputs['Scale'])
    red.link(cell.outputs[0], red.nodes['caj_17'].inputs['B'])
    lid.node_tree.nodes['caj_03'].inputs['A'].default_value = (0.029, 0.0066, 0.0097, 1.0)

    grey = smoke.mix(smoke.wrap, (0.0167,) * 3, (0.0214,) * 3)
    smoke.link(grey, smoke.nodes['caj_18'].inputs['A'])
    smoke.nodes['caj_17'].inputs[0].default_value = (0.0215,) * 3


if __name__ == '__main__':
    destination, = sys.argv[sys.argv.index('--') + 1:]
    rear_optics()
    bpy.ops.wm.save_as_mainfile(filepath=destination, compress=False)
