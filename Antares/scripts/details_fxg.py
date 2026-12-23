"""Recessed grille finish. Run on C-LO2 with -- OUT.blend."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from details_caj import _Lens


class _Grille(_Lens):
    def __init__(self, material):
        self.tree = material.node_tree
        self.inputs = self.tree.nodes['Principled BSDF'].inputs
        self.link = self.tree.links.new
        # Retain the common input block of the five reviewed finishes.
        self.node('NewGeometry')
        coords = self.node('TexCoord')
        position = self.node('SeparateXYZ')
        self.link(coords.outputs['Object'], position.inputs[0])
        self.math('ABSOLUTE', position.outputs['Y'])
        self.y, self.z = position.outputs['Y'], position.outputs['Z']

    def blade(self, bottom):
        # Follow the slight rise at both ends of the moulding.
        level = self.math('SUBTRACT', self.z, self.math('MULTIPLY', .001, self.math('MULTIPLY', self.y, self.y)))
        edge = self.ramp(level, bottom, bottom + .12, 0., 1.)
        self.link(self.mix(edge, (.014,) * 3, (.26,) * 3), self.inputs['Base Color'])
        self.inputs['Metallic'].default_value = .55


def grille():
    edges = {'grille_slat': 18.10, 'grille_slat.001': 19.09}
    for name in (*edges, 'grille_floor', 'grille_bar', 'grille_bar.001'):
        obj = bpy.data.objects[name]
        source = bpy.data.materials['trim_black' if name == 'grille_floor' else 'grille_slat']
        if not obj.matrix_world.is_identity or obj.data.users != 1 or list(obj.data.materials) != [source]:
            raise ValueError(f'Expected the C-LO2 {name}')
        material = source.copy()
        material.name = 'fx_' + name
        obj.data.materials[0] = material
        finish = _Grille(material)
        if name in edges:
            finish.blade(edges[name])
        else:
            inputs = finish.inputs
            inputs['Base Color'].default_value = (.002, .002, .002, 1.)
            inputs['Specular IOR Level'].default_value = .065
            inputs['Roughness'].default_value = .62


if __name__ == '__main__':
    destination, = sys.argv[sys.argv.index('--') + 1:]
    path = Path(destination).resolve()
    if path.exists():
        raise FileExistsError(path)
    grille()
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=False)
