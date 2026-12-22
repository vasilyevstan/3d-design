"""C-AA: the C-Z2 broad roll on the body side, plus a fitted shut strip.

The rear quarters keep the C-Z2 field exactly (one symmetric smooth vertical field, last Geometry Nodes modifier "caa_roll" on
body, shut_boot_end, spoiler and tub):

    dz(x, y, z) = -T(x, |y|) * f(z) / f(ZR)
    T = [A * ss(x; X0, X1) * ss(|y|; Y0, Y1) ** K + A2 * ss(x; X2, X3) * (1 - ss(| |y| - YC |; 0, WC))] * (1 - ss(|y|; YO0, YO1))
    f(z) = min(t, W)^2 / (2 W) + max(t - W, 0),   t = max(z - ZB, 0)

The shut strip (shut_boot) is not moved by the field. Its upper run is redesigned as a thin closed section over the deck: z only,
x/y path, width and topology unchanged. A frozen per-vertex z table (design sheet, both evaluated resolutions of the reshaped
body) sets the fitted run's underside just above the skin and its top a fixed thickness above; the stations forward of the run
and the buried terminal section stay as they are, and one tuck station takes the top under the skin before the dive.

    blender -b IN.blend --python-exit-code 1 -P details_caa.py -- caa STRIP_Z.json OUT.blend
"""
import sys

import bpy

ROLL = dict(A=0.8189, X0=65.2866, X1=69.1862, Y0=21.1129, Y1=24.6209, K=2.4067, YO0=25.5994, YO1=26.9996,
           A2=0.0535, X2=67.0688, X3=67.6168, YC=24.4742, WC=0.6209, ZB=27.4, W=1.0, ZR=31.0)
ROLL_HOSTS = ('body', 'shut_boot_end', 'spoiler', 'tub')
ROLL_GROUP = 'caa_roll'


def _ss(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def _f(z):
    t = max(z - ROLL['ZB'], 0.0)
    return min(t, ROLL['W']) ** 2 / (2.0 * ROLL['W']) + max(t - ROLL['W'], 0.0)


def field(x, y, z):
    c, ay = ROLL, abs(y)
    T = (c['A'] * _ss((x - c['X0']) / (c['X1'] - c['X0'])) * _ss((ay - c['Y0']) / (c['Y1'] - c['Y0'])) ** c['K']
         + c['A2'] * _ss((x - c['X2']) / (c['X3'] - c['X2'])) * (1.0 - _ss(abs(ay - c['YC']) / c['WC'])))
    T *= 1.0 - _ss((ay - c['YO0']) / (c['YO1'] - c['YO0']))
    return -T * _f(z) / _f(c['ZR'])


def _group():
    g = bpy.data.node_groups.get(ROLL_GROUP)
    if g is not None:
        bpy.data.node_groups.remove(g)
    g = bpy.data.node_groups.new(ROLL_GROUP, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = g.nodes, g.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    pos = N.new('GeometryNodeInputPosition'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(pos.outputs[0], sep.inputs[0])
    x, z = sep.outputs['X'], sep.outputs['Z']

    def math(op, a, b=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def ss(v, lo, hi):
        n = N.new('ShaderNodeMapRange'); n.data_type = 'FLOAT'; n.interpolation_type = 'SMOOTHSTEP'; n.clamp = True
        L.new(v, n.inputs['Value']); n.inputs['From Min'].default_value = lo; n.inputs['From Max'].default_value = hi
        n.inputs['To Min'].default_value = 0.0; n.inputs['To Max'].default_value = 1.0
        return n.outputs['Result']

    c = ROLL
    ay = math('ABSOLUTE', sep.outputs['Y'])
    main = math('MULTIPLY', math('MULTIPLY', ss(x, c['X0'], c['X1']), math('POWER', ss(ay, c['Y0'], c['Y1']), c['K'])), c['A'])
    lobe = math('SUBTRACT', 1.0, ss(math('ABSOLUTE', math('SUBTRACT', ay, c['YC'])), 0.0, c['WC']))
    lobe = math('MULTIPLY', math('MULTIPLY', ss(x, c['X2'], c['X3']), lobe), c['A2'])
    T = math('MULTIPLY', math('ADD', main, lobe), math('SUBTRACT', 1.0, ss(ay, c['YO0'], c['YO1'])))
    t = math('MAXIMUM', math('SUBTRACT', z, c['ZB']), 0.0)
    tw = math('MINIMUM', t, c['W'])
    f = math('ADD', math('DIVIDE', math('MULTIPLY', tw, tw), 2.0 * c['W']), math('MAXIMUM', math('SUBTRACT', t, c['W']), 0.0))
    dz = math('MULTIPLY', math('MULTIPLY', T, f), -1.0 / _f(c['ZR']))
    off = N.new('ShaderNodeCombineXYZ'); L.new(dz, off.inputs['Z'])
    sp = N.new('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(off.outputs[0], sp.inputs['Offset'])
    L.new(sp.outputs[0], go.inputs[0])
    return g


def _strip(path):
    """Set shut_boot base-mesh z from the frozen table (its mirrored half; the Mirror modifier makes the other side); x/y must
    match to 1e-5 and the modifier stack must be the plain Mirror + SmoothByAngle it was designed on."""
    import json
    sb = bpy.data.objects['shut_boot']; me = sb.data; d = json.load(open(path))
    if [m.type for m in sb.modifiers] != ['MIRROR', 'NODES'] or len(me.vertices) != len(d['z']):
        raise RuntimeError('caa strip: shut_boot modifier stack or vertex count differs from the design')
    moved = 0
    for v, z, xy in zip(me.vertices, d['z'], d['xy']):
        if abs(v.co.x - xy[0]) > 1e-5 or abs(v.co.y - xy[1]) > 1e-5:
            raise RuntimeError(f'caa strip: vertex {v.index} x/y differs from the design table')
        if v.co.z != z:
            moved += 1
        v.co.z = z
    me.update()
    return moved


def caa(strip_path):
    from mathutils import Matrix
    g = _group()
    for name in ROLL_HOSTS:
        o = bpy.data.objects[name]
        if o.matrix_world != Matrix.Identity(4):
            raise RuntimeError(f'cz2: {name} matrix_world is not identity')
        m = o.modifiers.get(ROLL_GROUP) or o.modifiers.new(ROLL_GROUP, 'NODES')
        m.node_group = g
        o.modifiers.move(list(o.modifiers).index(m), len(o.modifiers) - 1)
    return _strip(strip_path)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if argv[:1] == ['caa']:
        print('CAA strip vertices moved', caa(argv[1]))
        bpy.ops.wm.save_as_mainfile(filepath=argv[2], compress=False)
        print('CAA saved', argv[2])
