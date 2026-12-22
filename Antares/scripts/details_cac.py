"""C-AC rear lamp finish. Run on the C-AA study with -- OUT.blend."""
import sys

import bpy
from mathutils import Matrix


RED = (0.12, 0.002, 0.005, 1.0)
CELL = (0.49, 0.017, 0.028, 1.0)
DARK = (0.005, 0.005, 0.005, 1.0)


def _cell(tree, shader):
    nodes, link = tree.nodes, tree.links.new
    coords = nodes.new('ShaderNodeTexCoord')
    coords.name = 'cac_tc'
    xyz = nodes.new('ShaderNodeSeparateXYZ')
    xyz.name = 'cac_sep'
    link(coords.outputs['Object'], xyz.inputs[0])

    def math_node(name, operation, source):
        node = nodes.new('ShaderNodeMath')
        node.name = name
        node.operation = operation
        link(source, node.inputs[0])
        return node

    side = math_node('cac_abs_y', 'ABSOLUTE', xyz.outputs['Y'])
    inner = math_node('cac_y_in', 'LESS_THAN', side.outputs[0])
    inner.inputs[1].default_value = 19.41 + 1e-6  # Include the boundary with a strict float32 comparison.
    upper = math_node('cac_z_up', 'GREATER_THAN', xyz.outputs['Z'])
    upper.inputs[1].default_value = 24.47
    mask = math_node('cac_mask', 'MULTIPLY', inner.outputs[0])
    link(upper.outputs[0], mask.inputs[1])

    mix = nodes.new('ShaderNodeMix')
    mix.name = 'cac_cell'
    mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = RED
    mix.inputs['B'].default_value = CELL
    link(mask.outputs[0], mix.inputs['Factor'])
    link(mix.outputs['Result'], shader.inputs['Base Color'])


def cac_mat(name, color, roughness, cell=False):
    # A copied lens can retain a sharp clear coat even with specular set to zero.
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    shader = tree.nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['IOR'].default_value = 1.5
    for key in ('Specular IOR Level', 'Coat Weight', 'Coat Roughness', 'Sheen Weight',
                'Transmission Weight', 'Emission Strength', 'Subsurface Weight', 'Metallic'):
        shader.inputs[key].default_value = 0.0
    tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    if cell:
        _cell(tree, shader)
    return mat


def cac():
    panel = bpy.data.objects['tail_panel_p1_lens']
    lamp = bpy.data.objects['tail_lamp_p1_lens']
    rim = bpy.data.objects['plate_rim']
    for obj, expected in ((panel, ['lens_red', 'tail_panel_black']),
                          (lamp, ['lens_red', 'lens_smoked', 'trim_black']),
                          (rim, ['tail_panel_black'])):
        if obj.matrix_world != Matrix.Identity(4) or obj.data.users != 1:
            raise RuntimeError(f'Unexpected C-AA transform or shared mesh: {obj.name}')
        if [s.material.name for s in obj.material_slots] != expected:
            raise RuntimeError(f'Unexpected C-AA material slots: {obj.name}')

    panel.material_slots[0].material = cac_mat('cac_red', RED, 0.80)
    lamp.material_slots[0].material = cac_mat('cac_red_lamp', RED, 0.80, cell=True)
    dark = cac_mat('cac_dark', DARK, 0.85)
    panel.material_slots[1].material = dark
    lamp.material_slots[1].material = dark
    rim.material_slots[0].material = dark


if __name__ == '__main__':
    destination, = sys.argv[sys.argv.index('--') + 1:]
    cac()
    bpy.ops.wm.save_as_mainfile(filepath=destination, compress=False)
