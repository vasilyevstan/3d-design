"""Blender side of the S4 metrics: ray-cast every pixel (1000 px wide) of the four photo cameras through the
evaluated render-visible scene. Writes <out>/ray-<cam>.npz: obj (int16, -1 = miss), xyz (float32), names.
Run: Blender -b X.blend --python-exit-code 1 -P raymap.py -- <out>"""
import bpy, json, os, sys
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'agents', 'ref')
out = sys.argv[sys.argv.index('--') + 1]; os.makedirs(out, exist_ok=True)
WM = 1000
for ob in bpy.data.objects:            # render levels for the subdivision surfaces
    for m in ob.modifiers:
        if m.type == 'SUBSURF':
            m.levels = m.render_levels
dg = bpy.context.evaluated_depsgraph_get()
V, F, OI, names = [], [], [], []
n0 = 0
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.hide_render or ob.get('render_only_cutter'):
        continue
    ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    mw = np.array(ob.matrix_world)
    v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    v = v @ mw[:3, :3].T + mw[:3, 3]
    t = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get('vertices', t)
    t = t.reshape(-1, 3)
    ev.to_mesh_clear()
    if not len(t):
        continue
    V.append(v); F.append(t + n0); OI.append(np.full(len(t), len(names), np.int16)); names.append(ob.name); n0 += len(v)
V = np.concatenate(V); F = np.concatenate(F); OI = np.concatenate(OI)
bvh = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
print('triangles', len(F), 'objects', len(names))
for cam in ('photo-side', 'photo-front', 'photo-rear-left', 'photo-rear-right'):
    C = json.load(open(f'{REF}/cameras/{cam}.json'))
    W, H = C['width'], C['height']; s = WM/W; w, h = WM, round(H*s)
    Fp = W*C['lens_mm']/C['sensor_width_mm']*s
    ppx, ppy = (W/2 - W*C['shift_x'])*s, (H/2 + W*C['shift_y'])*s
    q = Quaternion(C['rotation_quat_wxyz']); R = np.array(q.to_matrix())
    eye = Vector(C['location'])
    obj = np.full((h, w), -1, np.int16); xyz = np.full((h, w, 3), np.nan, np.float32)
    for j in range(h):
        for i in range(w):
            d = R @ np.array(((i + 0.5 - ppx)/Fp, -(j + 0.5 - ppy)/Fp, -1.0))
            loc, nrm, k, dist = bvh.ray_cast(eye, Vector(d))
            if loc is not None:
                obj[j, i] = OI[k]; xyz[j, i] = loc
    np.savez_compressed(f'{out}/ray-{cam}.npz', obj=obj, xyz=xyz, names=np.array(names), F=Fp, pp=(ppx, ppy),
                        eye=np.array(C['location']))
    print(cam, w, h, 'hit', int((obj >= 0).sum()))
