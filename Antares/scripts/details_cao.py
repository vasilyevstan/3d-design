"""Park two articulated-looking, fixed wipers on the closed C-AM exterior."""
import math
import sys

import numpy as np


# Blade end, clip and tip, followed by arm root (model mm).
LAYOUT = {
    'wiper_r': ((-34.66, 13.45), (-34.12, 3.93), (-34.63, -4.60), (-37.02, 18.86)),
    'wiper_l': ((-34.25, -5.86), (-32.58, -13.81), (-31.60, -20.67), (-38.47, 1.74)),
}


def smooth(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)


def assembly(layout, height):
    """The arm grows from the side of the clip; blade, clip and pivot share a single skin."""
    start, centre, tip, pivot = layout
    xc, yc = centre
    xp, yp = pivot
    coeff = np.polyfit([p[1]-yc for p in layout[:3]], [p[0] for p in layout[:3]], 2)
    verts, faces, rubber = [], [], []

    def vertex(x, y, z):
        verts.append((x, y, height(x, y) + z))
        return len(verts)-1

    def join(a, b, skip=None):
        for i in range(len(a)):
            if i != skip:
                j = (i+1) % len(a)
                faces.append((a[i], a[j], b[j], b[i]))

    ends = np.array([start[1]-yc, yc-tip[1]])
    rings = []
    for side, length in zip([1, -1], ends):
        steps = np.r_[.19, .40, .53, .74, np.linspace(1., length-.45, 27), length-.15, length-.055, length]
        for d in (steps[::-1] if side > 0 else steps):
            y = yc + side*d
            x = float(np.polyval(coeff, y-yc))
            u = d / length
            clip = 1-smooth((d-.40)/.34)
            taper = .56+.44*smooth((length-d)/.15)
            half = (.15-.038*u + .105*clip)*taper
            arch = .17 + .21*(1-u*u) + .21*clip
            bevel = min(.052, .32*half)
            outline = [(-half, .085), (-half+bevel, .018), (half-bevel, .018),
                       (half, .085), (half, arch-.055), (half-bevel, arch),
                       (-half+bevel, arch), (-half, arch-.055)]
            ring = [vertex(x+dx, y, h) for dx,h in outline]
            if rings:
                root = side == -1 and d == .19
                rubber.extend([len(faces)+j for j in (0, 1, 2)])
                join(rings[-1], ring, 7 if root else None)
                if root:
                    socket = [rings[-1][7], rings[-1][0], ring[0], ring[7]]
            rings.append(ring)
    faces.extend((tuple(reversed(rings[0])), tuple(rings[-1])))

    # Sweep the elbow through 90 degrees, then taper the arm into the pivot housing.
    def arm(x, y, sn, cs, w, low, high):
        b = min(.34*w, .28*(high-low))
        section = [(w-b, high), (w, high-b), (w, low+b), (w-b, low),
                   (b-w, low), (-w, low+b), (-w, high-b), (b-w, high)]
        return [vertex(x+dx*sn, y+dx*cs, h) for dx, h in section]

    previous = socket
    elbow = xc-.255
    radius = .53
    for angle in np.linspace(0, math.pi/2, 10)[1:]:
        sn, cs = math.sin(angle), math.cos(angle)
        x, y = elbow-radius*sn, yc+radius*(1-cs)
        dz = smooth(angle*2/math.pi)
        low, high = .085+.13*dz, .535-.055*dz
        w = .19-.06*dz
        ring = arm(x, y, sn, cs, w, low, high)
        if previous is socket:
            for i in range(4):
                j = (i+1) % 4
                faces.append((socket[i], ring[2*i+1], ring[2*i]))
                faces.append((socket[i], socket[j], ring[2*j], ring[2*i+1]))
        else:
            join(previous, ring)
        previous = ring
    x0, y0 = elbow-radius, yc+radius
    for t in np.r_[np.linspace(.025, .82, 32), np.linspace(.835, .965, 10), .976, .985, .992, .997, 1.]:
        y = y0 + (yp-y0)*t
        x = x0 + (xp-x0)*t - .54*math.sin(math.pi*t)
        foot = smooth((t-.82)/.105)
        end = max(0., (t-.976)/.024)
        w = (.13+.035*t+.20*foot)*math.sqrt(1-.96*end*end)
        low = .215-.285*foot-.067*math.sin(math.pi*t)
        high = .48-.06*t+.115*foot-.16*end*end-.09*math.sin(math.pi*t)
        ring = arm(x, y, 1., 0., w, low, high)
        join(previous, ring)
        previous = ring
    faces.append(tuple(previous))
    return verts, faces, rubber


def scuttle(body):
    import bpy

    # These four source quads run from the side of the vent to the mirror plane.
    # Subdivision carries their boundary through both resolutions.
    mesh = body.data
    for i in range(160, 164):
        if tuple(mesh.polygons[i].vertices) != (i+17, i+32, i+33, i+18):
            raise RuntimeError('Unexpected screen-base cage')
    # An extra source material slot also recolours unrelated Boolean cuts.
    band = mesh.attributes.new('scuttle', 'BOOLEAN', 'FACE')
    for i in range(160, 164):
        band.data[i].value = True
    mesh.update()

    group = bpy.data.node_groups.new('scuttle_pan', 'GeometryNodeTree')
    group.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    new, link = group.nodes.new, group.links.new
    src, dst = new('NodeGroupInput'), new('NodeGroupOutput')
    sep = new('ShaderNodeSeparateXYZ')
    link(new('GeometryNodeInputPosition').outputs[0], sep.inputs[0])
    x, y, z = sep.outputs

    def op(kind, *args):
        node = new('ShaderNodeMath')
        node.operation = kind
        for value, socket in zip(args, node.inputs):
            if isinstance(value, (float, int)):
                socket.default_value = value
            else:
                link(value, socket)
        return node.outputs[0]

    def ramp(value, lo, hi, fall=False):
        node = new('ShaderNodeMapRange')
        node.interpolation_type = 'SMOOTHSTEP'
        node.clamp = True
        link(value, node.inputs['Value'])
        node.inputs['From Min'].default_value = lo
        node.inputs['From Max'].default_value = hi
        node.inputs['To Min'].default_value = 1 if fall else 0
        node.inputs['To Max'].default_value = 0 if fall else 1
        return node.outputs['Result']

    # Confine the shallow dish to the outer skin, clear of the inner return.
    crown = op('ADD', 31.50, op('MULTIPLY', .22, op('ADD', x, 36.)))
    crown = op('SUBTRACT', crown, op('MULTIPLY', .0045, op('MULTIPLY', y, y)))
    depth = op('MULTIPLY', -.085, ramp(op('SUBTRACT', z, crown), -.42, -.18))
    for factor in (ramp(x, -37.6, -35.65), ramp(x, -34.95, -32.96, True),
                   ramp(op('ABSOLUTE', y), 18.5, 20.4, True)):
        depth = op('MULTIPLY', depth, factor)
    offset = new('ShaderNodeCombineXYZ')
    link(depth, offset.inputs['Z'])
    move = new('GeometryNodeSetPosition')
    link(src.outputs[0], move.inputs['Geometry'])
    link(offset.outputs[0], move.inputs['Offset'])
    mask = new('GeometryNodeInputNamedAttribute')
    mask.data_type = 'BOOLEAN'
    mask.inputs['Name'].default_value = band.name
    shade = new('GeometryNodeSetMaterial')
    shade.inputs['Material'].default_value = bpy.data.materials['trim_black']
    link(mask.outputs['Attribute'], shade.inputs['Selection'])
    link(move.outputs[0], shade.inputs['Geometry'])
    link(shade.outputs[0], dst.inputs[0])
    body.modifiers.new('scuttle_pan', 'NODES').node_group = group


def install():
    import bpy
    from mathutils import Matrix
    from mathutils.bvhtree import BVHTree

    body = bpy.data.objects['body']
    parts = [bpy.data.objects[name] for name in LAYOUT]
    if ('cam_red_lid' not in bpy.data.materials or body.matrix_world != Matrix.Identity(4)
            or [m.name for m in body.data.materials] != ['paint'] or body.data.users != 1
            or any(o.matrix_world != Matrix.Identity(4) or o.data.users != 1
                   or len(o.data.vertices) != 48 or [m.name for m in o.data.materials] != ['trim_black']
                   for o in parts)):
        raise RuntimeError('Expected the closed C-AM study and both original wipers')
    scuttle(body)
    bpy.context.view_layer.update()
    host = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())

    def height(x, y):
        hit, normal, _, _ = host.ray_cast((x, y, 36), (0, 0, -1), 8)
        if hit is None or normal.z < .75:
            raise ValueError(f'Blade outside its seat at {x}, {y}')
        return hit.z

    finish = bpy.data.materials['trim_black'].copy()
    finish.name = 'parked_arm'
    shader = finish.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .42
    shader.inputs['Metallic'].default_value = .26
    shader.inputs['Specular IOR Level'].default_value = .24
    for o in parts:
        v, f, rubber = assembly(LAYOUT[o.name], height)
        me = o.data
        me.clear_geometry()
        me.from_pydata(v, [], f)
        if me.validate():
            raise RuntimeError(f'Invalid assembly: {o.name}')
        me.materials.append(finish)
        for p in me.polygons:
            p.material_index = 1
            p.use_smooth = True
        for i in rubber:
            me.polygons[i].material_index = 0
        me.update()


if __name__ == '__main__':
    import bpy
    destination, = sys.argv[sys.argv.index('--')+1:]
    install()
    bpy.ops.wm.save_as_mainfile(filepath=destination, compress=False)
