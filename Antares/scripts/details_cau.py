"""C-AU: loft the top of the rear lenses on the C-AP study. Blender: -- OUT.blend."""
import sys

import numpy as np


CORNER = 'tail_lamp_p1_lens'
INSERT = 'tail_panel_p1_lens'
# Each end of the insert needs an interior bearing opposite the last break edge.
ENDS = (
    ((1299, 874, 875), (875, 1341, 1299), (1299, 874, 1341), (1341, 874, 875)),
    ((1340, 807, 808), (807, 1340, 1382), (1340, 1382, 808), (1382, 807, 808)),
)


def smooth(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3 - 2*t)


def depth(p, lid):
    y, z = np.abs(p[:, 1]), p[:, 2]
    if lid:
        return 26.80 + .014*(y - 9.7) - z
    top = 27.18 + .009*(y - 19)
    top -= .19*smooth((18.4 - y)/.85) + .17*smooth((y - 24.32)/1.05)
    return top - z


def break_row(lid):
    return np.r_[874, 1299:1341, 808] if lid else np.r_[5128, 7014:7120, 5028]


def sample(p, faces, index, z):
    # x+y is monotonic even where the corner turns onto the side of the car.
    uv = np.column_stack((p[:, 0]+p[:, 1], p[:, 2]))
    a, b, c = uv[faces].transpose(1, 0, 2)
    u, v = b-a, c-a
    det = u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]
    if np.any(det <= 0):
        raise ValueError('Folded lens chart')
    result = []
    for i, h in zip(index, z):
        x, y = uv[i, 0]-a[:, 0], h-a[:, 1]
        s = (x*v[:, 1]-y*v[:, 0])/det
        t = (y*u[:, 0]-x*u[:, 1])/det
        hits = np.flatnonzero((s >= -1e-8) & (t >= -1e-8) & (s+t <= 1+1e-8))
        if not len(hits):
            raise ValueError(f'Outside the lens at vertex {i}')
        j = hits[0]
        result.append(np.array([1-s[j]-t[j], s[j], t[j]]) @ p[faces[j]])
    return np.array(result)


def loft(vertices, faces, lid):
    n = 4235 if lid else 7948
    p = vertices[:n]
    row = break_row(lid)
    width, height = (.82, .055) if lid else (.55, .042)
    s = p[:, 0]+p[:, 1]
    d = depth(p, lid)
    edge = np.sort(faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2))
    edges, use = np.unique(edge, axis=0, return_counts=True)
    fixed = np.unique(edges[use == 1])
    if not np.array_equal(np.intersect1d(fixed, row), np.sort(row[[0, -1]])):
        raise ValueError('Unexpected rim anchors')
    station = s[row[::-1]]
    before = np.interp(s, station, d[row[::-1]])
    after = width + (d[row[0]]-width)*smooth(1-(station[-1]-s)/.55)
    after += (d[row[-1]]-width)*smooth(1-(s-station[0])/.55)
    # Resample only the return. The original red rows below it carry the side silhouette.
    blend = np.clip((d-.15)/(before-.15), 0, 1)
    edit = np.zeros(n, bool)
    edit[faces] = True
    edit[fixed] = False
    edit[d > before] = False
    if not lid:
        edit[7677] = False  # The third point of the boot shut contact triangle.
    ids = np.flatnonzero(edit & (blend > 0))
    flat = p.copy()
    flat[ids] = sample(p, faces, ids, p[ids, 2] + blend[ids]*(before[ids]-after[ids]))
    arc = np.clip(depth(flat, lid)/after, 0, 1)
    arc[row] = 1
    dark = ((d-before)[faces].mean(axis=1) < 0)
    index = np.flatnonzero(edit & (arc > 0) & (arc < 1))
    normal = p[index] - vertices[n+index]
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    q = arc[index]
    rolled = flat.copy()
    relief = 4*height*q*(1-q)
    if not lid:
        relief *= 1 - smooth(1-abs(s[index]-s[7677])/.53)*smooth(1-(d[index]-.15)/.23)
    rolled[index] += normal * relief[:, None]
    return rolled, flat, arc, dark


def polish():
    import bpy

    mat = bpy.data.materials.new('lens_return')
    mat.use_nodes = True
    mat.diffuse_color = (.006, .006, .007, 1)
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes['Principled BSDF'].inputs
    shader['Base Color'].default_value = mat.diffuse_color
    arc = nodes.new('ShaderNodeAttribute')
    arc.attribute_name = 'lens_arc'
    offset = nodes.new('ShaderNodeMath')
    offset.operation = 'SUBTRACT'
    offset.inputs[1].default_value = .37
    link(arc.outputs['Fac'], offset.inputs[0])
    distance = nodes.new('ShaderNodeMath')
    distance.operation = 'ABSOLUTE'
    link(offset.outputs[0], distance.inputs[0])
    # Only the finish varies; the highlight comes from the surroundings.
    for key, edge, seat in [('Roughness', .30, .73), ('Specular IOR Level', .54, .003)]:
        finish = nodes.new('ShaderNodeMapRange')
        finish.interpolation_type = 'SMOOTHERSTEP'
        finish.clamp = True
        finish.inputs['From Min'].default_value = .075
        finish.inputs['From Max'].default_value = .21
        finish.inputs['To Min'].default_value = edge
        finish.inputs['To Max'].default_value = seat
        link(distance.outputs[0], finish.inputs['Value'])
        link(finish.outputs['Result'], shader[key])
    return mat


def connect_ends(mesh, edges):
    faces = {tuple(f.vertices): f.index for f in mesh.polygons}
    for a, b, c, d in ENDS:
        key = tuple(sorted(set(a) & set(b)))
        new = tuple(sorted(set(c) & set(d)))
        if new in edges:
            raise ValueError('Duplicate insert diagonal')
        i = edges.pop(key)
        mesh.edges[i].vertices = new
        edges[new] = i
        for old, points in ((a, c), (b, d)):
            poly = mesh.polygons[faces[old]]
            for j, start, end in zip(poly.loop_indices, points, points[1:]+points[:1]):
                mesh.loops[j].vertex_index = start
                mesh.loops[j].edge_index = edges[tuple(sorted((start, end)))]
    mesh.update()


def form(obj, material, lid):
    from mathutils import Matrix

    mesh = obj.data
    n = 4235 if lid else 7948
    names = (['cam_red_lid', 'cac_dark'] if lid else
             ['cac_red_lamp', 'caj_dark_corner', 'trim_black', 'caj_red_lid'])
    if (obj.matrix_world != Matrix.Identity(4) or len(mesh.vertices) != 2*n
            or mesh.users != 1 or [m.name for m in mesh.materials] != names
            or [m.type for m in obj.modifiers] != ['MIRROR']):
        raise ValueError(f'Expected the C-AP lens: {obj.name}')
    edges = {tuple(sorted(e.vertices)): e.index for e in mesh.edges}
    if lid:
        connect_ends(mesh, edges)
    v = np.array([a.co[:] for a in mesh.vertices])
    upper = [f.index for f in mesh.polygons if f.material_index == 0 and f.use_smooth
             and min(v[i, 2] for i in f.vertices) > 24]
    triangles = np.array([mesh.polygons[i].vertices[:] for i in upper])
    rolled, _, arc, dark = loft(v, triangles, lid)
    v[:n] = rolled
    mesh.vertices.foreach_set('co', v.astype('f').ravel())
    mesh.materials.append(material)
    for i in np.asarray(upper)[dark]:
        mesh.polygons[int(i)].material_index = len(names)
    channel = mesh.attributes.new('lens_arc', 'FLOAT', 'POINT')
    channel.data.foreach_set('value', np.r_[arc, np.zeros(n)].astype('f'))
    row = break_row(lid)
    for a, b in zip(row, row[1:]):
        mesh.edges[edges[tuple(sorted((a, b)))]].use_edge_sharp = True
    mesh.update()
    if mesh.validate():
        raise ValueError(f'Invalid loft: {obj.name}')


if __name__ == '__main__':
    import bpy
    destination, = sys.argv[sys.argv.index('--')+1:]
    if 'lens_return' in bpy.data.materials:
        raise ValueError('Expected the original C-AP study')
    material = polish()
    form(bpy.data.objects[CORNER], material, False)
    form(bpy.data.objects[INSERT], material, True)
    bpy.ops.wm.save_as_mainfile(filepath=destination, compress=False)
