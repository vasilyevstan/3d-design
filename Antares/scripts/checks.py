"""Round 19 automatic checks: Blender -b iter/NN/antares-NN.blend -P Antares/scripts/checks.py
Prints PASS/FAIL lines: exact mirror symmetry, bbox L/W/H, wheel axes, body manifold, nothing below the ground."""
import bpy, bmesh, json, os
import numpy as np
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
FR = json.load(open(os.path.join(HERE, '..', 'agents', 'ref', 'stations.json')))['frame']
DIM = dict(L=150.0, W=55.649, H=45.183)
AX = dict(F=(FR['axle_x'][0], 46.701), R=(FR['axle_x'][1], 46.669))
WZ, TR = FR['wheel_centre_z'], FR['tyre_r']
dg = bpy.context.evaluated_depsgraph_get()
res = []


def line(ok, name, msg):
    res.append(ok); print(f"{'PASS' if ok else 'FAIL'} {name}: {msg}")


def ev(ob):
    me = ob.evaluated_get(dg).to_mesh()
    return me, np.array([ob.matrix_world @ v.co for v in me.vertices], float)


body = bpy.data.objects['body']
# symmetry: the cage centreline lies exactly on y 0 and the Mirror modifier is the first modifier (exact by
# construction); the evaluated surface is checked vertex by vertex against its mirror image
cage = np.array([v.co for v in body.data.vertices], float)
cl = np.abs(cage[:, 1]) < 1e-3
mm = body.modifiers[0]
line(mm.type == 'MIRROR' and mm.use_axis[1] and np.abs(cage[cl, 1]).max() == 0.0 and cage[:, 1].max() <= 0.0,
     'symmetry_cage', f'{cl.sum()} centreline vertices at |y| max {np.abs(cage[cl, 1]).max():.1e}, mirror first')
me, V = ev(body)
kd = KDTree(len(V))
for i, p in enumerate(V):
    kd.insert(p, i)
kd.balance()
d = np.array([kd.find((p[0], -p[1], p[2]))[2] for p in V])
line(d.max() <= 1e-6, 'symmetry_surface', f'max mirror partner distance {d.max():.2e} mm over {len(V)} vertices')
lo, hi = V.min(0), V.max(0); size = hi - lo; size[2] = hi[2]   # height from the ground z 0
for k, i in (('L', 0), ('W', 1), ('H', 2)):
    line(abs(size[i] - DIM[k]) <= 0.3, f'bbox_{k}', f'{size[i]:.3f} vs {DIM[k]} (diff {size[i]-DIM[k]:+.3f})')
line(abs(lo[0] + 75) <= 0.3 and abs(hi[0] - 75) <= 0.3, 'bbox_ends', f'x {lo[0]:.3f} .. {hi[0]:.3f}')
bm = bmesh.new(); bm.from_mesh(me)
nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
seen, dbl = set(), 0
for f in bm.faces:
    k = frozenset(v.index for v in f.verts); dbl += k in seen; seen.add(k)
loose = sum(1 for v in bm.verts if not v.link_edges)
line(nm == 0 and dbl == 0 and loose == 0, 'body_manifold', f'non-manifold edges {nm}, doubled faces {dbl}, loose {loose}')
bm.free()
for t, (x, track) in AX.items():
    ob = bpy.data.objects.get('tyre_' + t)
    if ob is None:
        line(False, f'wheel_{t}', 'missing'); continue
    _, W = ev(ob); out = []
    for s in (-1, 1):
        S = W[W[:, 1]*s > 0]
        out.append(((S[:, 0].min() + S[:, 0].max())/2, S[:, 2].max() - TR, (S[:, 1].min() + S[:, 1].max())/2))
    (xl, zl, yl), (xr, zr, yr) = out
    ok = max(abs(xl - x), abs(xr - x), abs(zl - WZ), abs(zr - WZ)) < 0.02 and abs(yr - yl - track) < 0.05
    line(ok, f'wheel_axis_{t}', f'L ({xl:.3f}, {yl:.3f}, {zl:.3f}) R ({xr:.3f}, {yr:.3f}, {zr:.3f}); '
         f'target x {x}, z {WZ}, track {track} (got {yr-yl:.3f})')
low = []
for ob in bpy.data.objects:
    if ob.type == 'MESH':
        _, W = ev(ob); z = W[:, 2].min()
        if z < -1e-6:
            low.append(f'{ob.name} {z:.3f}')
line(not low, 'ground', 'nothing below z 0 (tyres flattened at z 0)' if not low else ', '.join(low))
print(f"CHECKS {'ALL PASS' if all(res) else 'FAILED'} ({sum(res)}/{len(res)})")
