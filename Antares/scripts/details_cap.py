"""C-AP: rolled window returns and recessed mirrors on C-AO.

Run in Blender on the closed C-AO study, with -- frame-seat.json OUT.blend.
Frame rows hold the translation, outer bearing and body normal at each
four-vertex chrome section. The other rails fit the inboard cheek and
the underside of the housing. Dimensions are in mm on the left side.
"""
import json
import sys

import numpy as np


N = 48
ANGLE = np.linspace(0, 2*np.pi, N, endpoint=False)
CIRCLE = np.c_[np.cos(ANGLE), np.sin(ANGLE)]
QUARTER = (ANGLE // (np.pi/2)).astype(int)


def _inset(ring, distance):
    tangent = np.roll(ring, -1, axis=0) - np.roll(ring, 1, axis=0)
    normal = np.c_[tangent[:, 1], -tangent[:, 0]]
    return ring - distance * normal / np.linalg.norm(normal, axis=1)[:, None]


def _housing():
    # From the rounded nose to a planar rear rim. Keep the underside at the
    # belt and let the top of the section climb as the head fills out.
    stations = np.r_[np.linspace(-25.98, -23.4, 20, endpoint=False),
                     np.linspace(-23.4, -21.25, 4, endpoint=False),
                     np.linspace(-21.25, -20.55, 8, endpoint=False),
                     -20.55 + .30*np.sin(np.linspace(0, np.pi/2, 7))]
    exponents = 2 / np.array([2.6, 4.5, 4.5, 2.6])[QUARTER]
    pillow = np.sign(CIRCLE) * np.abs(CIRCLE)**exponents[:, None]
    corners = np.array([(1, 1), (-1, 1), (-1, -1), (1, -1)])[QUARTER]
    rings = []
    for x in stations:
        scale = np.sqrt(1 - min(0., (x + 23.4)/2.6)**2)
        lip = .30 - np.sqrt(max(.30**2 - max(0., x + 20.55)**2, 0.))
        shoulder = 1 - np.sqrt(1 - max(0., x + 21.25)**2)
        bow = .30 * max(0., 1 - max(0., x + 23.4)/(3.15*.45))**2
        width = 6.2 - bow
        half = np.array([width/2, 2.05 - .075*shoulder])*scale - lip
        centre = [23.6 + half[0] + lip, 28.35 + half[1] + lip]
        radius = min(1.05*scale, *half)*.999
        fillet = (half - radius)*corners + radius*CIRCLE
        blend = np.clip((x + 22.05)/1.5, 0., 1.)
        blend = blend*blend*(3 - 2*blend)
        yz = centre + ((1 - blend)*half*pillow + blend*fillet)
        sweep = 1.2 * np.clip((yz[:, 0] - 23.6)/width, 0., 1.)**2 * (1 - scale)
        rings.append(np.c_[x + sweep, -yz[:, 0], yz[:, 1]])
    return np.array(rings)


def _yaw(vertices):
    t = np.clip((vertices[:, 0] + 26.)/5.45, 0., 1.)
    sweep = t * (29.8 + vertices[:, 1])/6.2
    vertices -= np.c_[3.15*sweep, 1.80*sweep, .35*t]


def _head_and_glass():
    rings = _housing()
    rim = rings[-1]
    inside = _inset(rim[:, 1:]*[-1, 1], .345)
    pane = _inset(inside, .02)
    centre = rim.mean(axis=0)

    def section(x, yz):
        return np.c_[np.full(N, x), -yz[:, 0], yz[:, 1]]

    head = np.vstack([rings.reshape(-1, 3), rings[0].mean(axis=0) - [.02, 0, 0],
                      section(-20.25, inside), section(-20.55, inside), centre - [.30, 0, 0]])
    glass = np.vstack([section(-20.55, pane), section(-20.434, pane),
                       centre - [.30, 0, 0], centre - [.184, 0, 0]])
    _yaw(head)
    _yaw(glass)
    tip = len(rings)*N
    # The inboard columns must advance even where the rim sweeps forward.
    x = head[:tip, 0].reshape(-1, N)
    for i in range(len(x)-2, -1, -1):
        x[i] = np.minimum(x[i], x[i+1] - .01)

    faces, pane_faces = [], []
    for i in range(0, tip-N, N):
        for j in range(N):
            a, b = i+j, i+(j+1) % N
            faces.extend([(b+N, b, a), (a+N, b+N, a)])
    for j in range(N):
        faces.append((j, (j+1) % N, tip))
    r, p, q = tip-N, tip+1, tip+1+N
    for j in range(N):
        k = (j+1) % N
        faces.extend([(p+k, r+k, r+j), (p+j, p+k, r+j), (q+k, p+k, p+j),
                      (q+j, q+k, p+j), (len(head)-1, q+k, q+j)])
        pane_faces.extend([(N+k, k, j), (N+j, N+k, j), (j, k, 2*N), (N+k, N+j, 2*N+1)])
    return (head, faces), (glass, pane_faces)


STATIONS = np.arange(3674, 4683, 4)


def _unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def _ease(x, a, b):
    u = np.clip((x-a)/(b-a), 0., 1.)
    return u*u*(3-2*u)


def _outward(v, faces):
    t = np.array(faces)
    if np.einsum('ij,ij->', v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])) < 0:
        t = t[:, ::-1]
    return v, t.tolist()


def _shell(grid, recess=None):
    # Keep the short diagonal at the door crease on both skins.
    j = np.arange(grid.size//3).reshape(grid.shape[:-1])
    v = grid.reshape(-1, 3)
    faces = []
    top = j[-1]
    if recess is not None:
        # Roll the painted shoulders over a narrower, recessed gasket.
        channel = grid[-1, :, :1] + np.array([.25, .75])[None, :, None]*np.diff(grid[-1], axis=1)
        channel += recess[:, None]
        middle = np.arange(len(v), len(v)+2*len(top)).reshape(-1, 2)
        top = np.column_stack([top[:, 0], middle, top[:, 1]])
        v = np.vstack([v, channel.reshape(-1, 3)])
    for plane in (j[:, :, 0], j[:, ::-1, 1], j[0], top[::-1], j[::-1, 0], j[:, -1]):
        for q, s in zip(plane, plane[1:]):
            for a, b, c, d in zip(q, q[1:], s[1:], s):
                if np.linalg.norm(v[a]-v[c]) <= np.linalg.norm(v[b]-v[d]):
                    faces.extend([(a, b, c), (a, c, d)])
                else:
                    faces.extend([(a, b, d), (b, c, d)])
    if recess is not None:
        for end in (top[0], top[-1]):
            for i in range(len(faces)-1, -1, -1):
                tri = faces[i]
                if end[0] in tri and end[-1] in tri:
                    k = tri.index(end[0])
                    line = end if tri[(k+1) % 3] == end[-1] else end[::-1]
                    other = next(x for x in tri if x not in end)
                    faces[i:i+1] = [(a, b, other) for a, b in zip(line, line[1:])]
                    break
            else:
                raise ValueError('Unclosed channel end')
    return _outward(v, faces)


def _return(r, seat, normal):
    across = _unit(np.cross(normal, np.gradient(seat, axis=0)))
    foot = np.stack([seat, seat + .008*across - .003*normal], axis=1)
    lip = r[:, :1] + np.array([.16, .84])[None, :, None]*(r[:, 1:2]-r[:, :1])
    lip += .008*_unit(r[:, :1]-r[:, 3:4])
    # The rise starts tangent to the skin, then grows as u^2.
    chord = lip-foot
    n = normal[:, None]
    rise = (chord*n).sum(2, keepdims=True)*n
    u = np.linspace(0, 1, 17)[:, None, None, None]
    depth = .017*_ease(STATIONS, 3674, 3890)*(1-_ease(STATIONS, 4386, 4562))
    return _shell(foot + u*chord - u*(1-u)*rise, depth[:, None]*_unit(r[:, 0]-r[:, 3]))


def _saddle(r, cap):
    # Land on the high edge of the rolled belt and flare under the housing.
    q = r[(STATIONS >= 4394) & (STATIONS <= 4466)]
    a = q[:, 2] + .036*_unit(q[:, 2]-q[:, 1])
    bottom = a[:, None] + np.array([0., .105])[None, :, None]*(q[:, 3:4]-q[:, 2:3])
    mid = (cap+bottom)*.5
    mid[:, :, 0] += .52*np.linspace(0, 1, len(a))[:, None]
    mid[:, :, 2] += .038
    t = np.linspace(0, 1, 12)[:, None, None, None]
    return _shell((1-t)**2*bottom + 2*t*(1-t)*mid + t**2*cap)


def _sail(r, tail):
    edge = r[(STATIONS >= 4066) & (STATIONS <= 4410)]
    inner = edge[:, 2]
    start = inner + .012*_unit(inner-edge[:, 3])
    tuck = .065 - .18*_ease(inner[:, 2], 30.4, 31.3)
    rim = start[:, None] + np.stack([tuck, tuck+.50], axis=1)[:, :, None]*(edge[:, 1]-inner)[:, None]
    tail[:, :, 0] += .105*np.exp(-((tail[:, :, 2]-28.16)/.17)**2)
    border = np.vstack([rim, tail])
    pole = np.array([[-26.95, -23.83, 29.68], [-26.95, -23.71, 29.68]])
    u = np.linspace(0, 1, 17, endpoint=False)[:, None, None, None]
    rings = (1-u)*border + u*pole
    n = len(border)
    # Common tangent through the centre avoids radial highlights on the sail.
    x, y, z = rings.transpose(3, 0, 1, 2)
    tangent = pole[:, 1] + .17*(x+26.95) + .295*(z-29.68)
    y += (tangent-y)*_ease(u[:, :, 0], 0., .85)
    a = -23.51-y[:, :, 0]
    lift = .5*(a+np.hypot(a, .045))
    y += lift[:, :, None]*_ease(x, -26.96, -26.)
    v = np.vstack([rings.reshape(-1, 3), pole])
    faces = []
    for j in range(n):
        a, b = j*2, (j+1) % n*2
        faces.extend([(b, a, a+1), (b, a+1, b+1)])
        for _ in range(len(u)-1):
            c, d = a+2*n, b+2*n
            faces.extend([(a, b, d), (a, d, c), (a+1, d+1, b+1), (a+1, c+1, d+1)])
            a, b = c, d
        faces.extend([(a, b, len(v)-2), (b+1, a+1, len(v)-1)])
    return _outward(v, faces)


def install(filename):
    import bpy
    from mathutils import Matrix

    def finish(name, color, roughness, metallic):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        inputs = material.node_tree.nodes['Principled BSDF'].inputs
        inputs['Base Color'].default_value = (*color, 1)
        inputs['Roughness'].default_value = roughness
        inputs['Metallic'].default_value = metallic
        return material

    with open(filename) as f:
        table = json.load(f)
    frame = np.array(table['frame'])
    tail = np.array(table['sail_tail'])
    cap = np.array(table['saddle_top'])
    chrome = bpy.data.objects['dlo_chrome']
    if (frame.shape != (len(STATIONS), 9) or tail.shape != (58, 2, 3) or cap.shape != (19, 2, 3)
            or not all(np.isfinite(a).all() for a in (frame, tail, cap))
            or len(chrome.data.vertices) != 7135 or chrome.matrix_world != Matrix.Identity(4)
            or 'parked_arm' not in bpy.data.materials or chrome.data.users != 1
            or any(n in bpy.data.objects for n in ('win_return', 'mirror_neck'))):
        raise RuntimeError('Expected the C-AO exterior and matching frame-seat table')
    indices = STATIONS[:, None]+np.arange(4)
    r = np.array([[tuple(chrome.data.vertices[i].co) for i in row] for row in indices])
    if not np.allclose(r[0, 0], [-16.6766, -19.623, 38.1834], atol=.0001):
        raise RuntimeError('Unexpected frame section order')
    r += frame[:, None, :3]
    for i, co in zip(indices.ravel(), r.reshape(-1, 3)):
        chrome.data.vertices[i].co = co
    chrome.data.update()
    graphite = finish('mirror_graphite', (.035, .037, .04), .45, 0)
    silver = finish('mirror_silver', (.74, .78, .80), .12, .8)
    head, glass = _head_and_glass()
    trim = bpy.data.materials['trim_black']
    for name, (vertices, faces), material in [
            ('mirror', head, graphite), ('mirror_glass', glass, silver),
            ('sail_base', _sail(r, tail), trim), ('mirror_neck', _saddle(r, cap), graphite),
            ('win_return', _return(r, frame[:, 3:6], frame[:, 6:]), bpy.data.materials['paint'])]:
        new = name in ('win_return', 'mirror_neck')
        if new:
            source = bpy.data.objects['sail_base']
            obj = source.copy()
            obj.name = name
            source.users_collection[0].objects.link(obj)
        else:
            obj = bpy.data.objects[name]
        if obj.matrix_world != Matrix.Identity(4) or (not new and obj.data.users != 1):
            raise RuntimeError(f'Expected a single local mesh: {name}')
        for mod in list(obj.modifiers):
            if mod.type in ('SUBSURF', 'SOLIDIFY', 'BEVEL'):
                obj.modifiers.remove(mod)
        if ([m.type for m in obj.modifiers] != ['MIRROR', 'NODES']
                or tuple(obj.modifiers[0].use_axis) != (False, True, False)):
            raise RuntimeError(f'Unexpected mirror stack: {name}')
        mesh = bpy.data.meshes.new(name + '_cap')
        mesh.from_pydata(vertices.tolist(), [], faces)
        if mesh.validate():
            raise RuntimeError(f'Invalid geometry: {name}')
        mesh.materials.append(material)
        if name == 'win_return':
            mesh.materials.append(trim)
            channel_start = len(vertices)-2*len(STATIONS)
            for p in mesh.polygons:
                if min(p.vertices) >= channel_start:
                    p.material_index = 1
        for polygon in mesh.polygons:
            polygon.use_smooth = True
        mesh.update()
        old = obj.data
        obj.data = mesh
        if not new:
            bpy.data.meshes.remove(old)


if __name__ == '__main__':
    import bpy
    filename, destination = sys.argv[sys.argv.index('--') + 1:]
    install(filename)
    bpy.ops.wm.save_as_mainfile(filepath=destination, compress=False)
