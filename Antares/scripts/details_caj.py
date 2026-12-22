"""C-AJ: rear lamp tiers and reflectors. Run on the C-AF study with -- OUT.blend."""
import heapq
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from details_cac import DARK, cac_mat


LID = (0.045, 0.0025, 0.0065)
CORNER = (0.080, 0.0035, 0.0075)
EDGE = (0.012, 0.0012, 0.003)
CELL_Y = 19.41


def _edge_distance(mesh):
    # Walk only red-face edges: a spatial nearest point could jump across the corner return.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    boundary = set()
    neighbors = {}
    for edge in bm.edges:
        count = sum(face.material_index == 0 for face in edge.link_faces)
        if not count:
            continue
        a, b = (v.index for v in edge.verts)
        if count < len(edge.link_faces) or len(edge.link_faces) == 1:
            boundary.update((a, b))
        length = edge.calc_length()
        neighbors.setdefault(a, []).append((b, length))
        neighbors.setdefault(b, []).append((a, length))
    bm.free()
    if not boundary:
        raise RuntimeError(f'No red tier boundary on {mesh.name}')
    distance = [0.30] * len(mesh.vertices)
    queue = [(0.0, v) for v in boundary]
    heapq.heapify(queue)
    for v in boundary:
        distance[v] = 0.0
    while queue:
        d, v = heapq.heappop(queue)
        if d > distance[v]:
            continue
        for w, length in neighbors[v]:
            if d + length < distance[w]:
                distance[w] = d + length
                heapq.heappush(queue, (distance[w], w))
    mesh.attributes.new('caj_edge', 'FLOAT', 'POINT').data.foreach_set('value', distance)


class _Lens:
    def __init__(self, name, color, roughness):
        self.material = cac_mat(name, (*color, 1.0), roughness)
        self.tree = self.material.node_tree
        self.inputs = self.tree.nodes['Principled BSDF'].inputs
        self.link = self.tree.links.new

    def node(self, kind, **settings):
        node = self.tree.nodes.new('ShaderNode' + kind)
        node.name = f'caj_{len(self.tree.nodes) - 2:02d}'
        for key, value in settings.items():
            setattr(node, key, value)
        return node

    def connect(self, source, socket):
        if isinstance(source, bpy.types.NodeSocket):
            self.link(source, socket)
        else:
            socket.default_value = (*source, 1.0) if isinstance(source, tuple) else source

    def math(self, operation, *values):
        node = self.node('Math', operation=operation)
        for i, value in enumerate(values):
            self.connect(value, node.inputs[i])
        return node.outputs[0]

    def ramp(self, source, start, end, low, high):
        node = self.node('MapRange', data_type='FLOAT', interpolation_type='SMOOTHERSTEP', clamp=True)
        self.link(source, node.inputs['Value'])
        for key, value in zip(('From Min', 'From Max', 'To Min', 'To Max'), (start, end, low, high)):
            node.inputs[key].default_value = value
        return node.outputs['Result']

    def mix(self, factor, a, b, kind='RGBA'):
        node = self.node('Mix', data_type=kind, blend_type='MIX', clamp_factor=True)
        self.link(factor, node.inputs['Factor'])
        self.connect(a, node.inputs['A'])
        self.connect(b, node.inputs['B'])
        return node.outputs['Result']

    def coordinates(self):
        coords = self.node('TexCoord')
        xyz = self.node('SeparateXYZ')
        self.link(coords.outputs['Object'], xyz.inputs[0])
        geometry = self.node('NewGeometry')
        normal = self.node('SeparateXYZ')
        self.link(geometry.outputs['True Normal'], normal.inputs[0])
        return self.math('ABSOLUTE', xyz.outputs['Y']), xyz.outputs['Z'], normal.outputs['X']

    def red_return(self, color):
        edge = self.node('Attribute', attribute_type='GEOMETRY', attribute_name='caj_edge')
        fade = self.ramp(edge.outputs['Fac'], 0.0, 0.20, 1.0, 0.0)
        self.link(self.mix(fade, color, EDGE), self.inputs['Base Color'])
        return self.material


def _corner():
    g = _Lens('cac_red_lamp', CORNER, 0.80)
    y, z, nx = g.coordinates()
    inner = g.math('LESS_THAN', y, CELL_Y + 1e-6)
    rear = g.math('MULTIPLY', inner, g.math('GREATER_THAN', nx, 0.5))
    upper = g.math('MULTIPLY', rear, g.math('GREATER_THAN', z, 24.47))
    lower = g.math('MULTIPLY', rear, g.math('LESS_THAN', z, 21.71))
    fade = g.ramp(y, 18.4, CELL_Y, 0.0, 1.0)
    top = g.mix(fade, (0.42, 0.012, 0.030), (0.20, 0.008, 0.016))
    bottom = g.mix(fade, (0.26, 0.010, 0.016), (0.14, 0.006, 0.010))
    g.red_return(g.mix(lower, g.mix(upper, CORNER, top), bottom))
    g.link(g.mix(g.math('ADD', upper, lower), 0.80, 0.70, 'FLOAT'), g.inputs['Roughness'])
    return g.material


def _smoked():
    g = _Lens('caj_dark_corner', DARK[:3], 0.85)
    y, z, _ = g.coordinates()
    band = g.math('MULTIPLY', g.math('GREATER_THAN', z, 21.96), g.math('LESS_THAN', z, 24.22))
    mask = g.math('MULTIPLY', band, g.ramp(y, 20.4, 21.2, 1.0, 0.0))
    wave = g.math('SINE', g.math('MULTIPLY', y, math.tau / 0.15))
    inboard = g.math('LESS_THAN', y, 20.0 + 1e-6)
    ribs = g.math('ADD', 1.0, g.math('MULTIPLY', g.math('MULTIPLY', wave, 0.15), inboard))
    reflector = g.node('VectorMath', operation='SCALE')
    reflector.inputs[0].default_value = (0.040, 0.034, 0.027)
    g.link(ribs, reflector.inputs['Scale'])
    g.link(g.mix(mask, DARK[:3], reflector.outputs[0]), g.inputs['Base Color'])
    g.link(g.mix(mask, 0.85, 0.55, 'FLOAT'), g.inputs['Roughness'])
    return g.material


def caj():
    lamp = bpy.data.objects['tail_lamp_p1_lens']
    panel = bpy.data.objects['tail_panel_p1_lens']
    for obj, slots in ((lamp, ['cac_red_lamp', 'cac_dark', 'trim_black']), (panel, ['cac_red', 'cac_dark'])):
        if (obj.matrix_world != Matrix.Identity(4) or obj.data.users != 1 or 'caj_edge' in obj.data.attributes
                or [s.material.name for s in obj.material_slots] != slots):
            raise RuntimeError(f'Expected the C-AF lens: {obj.name}')
    for obj in (lamp, panel):
        _edge_distance(obj.data)
    # Keep the two unassigned reds for a material-only rollback comparison.
    lamp.material_slots[0].material.name = 'cac_red_lamp_F'
    for obj in (lamp, panel):
        obj.material_slots[0].material.use_fake_user = True
    panel.material_slots[0].material = _Lens('caj_red_lid', LID, 0.80).red_return(LID)
    lamp.material_slots[0].material = _corner()
    lamp.material_slots[1].material = _smoked()


if __name__ == '__main__':
    destination, = sys.argv[sys.argv.index('--') + 1:]
    caj()
    bpy.ops.wm.save_as_mainfile(filepath=destination, compress=False)
