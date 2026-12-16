"""G-QFACET pass-only window probe: max adjacent-face normal jump on the rear-quarter skin (|n.y| >= 0.7),
x 48-56 design, z QF+excl..29 design, filler disc (53.3, 21.25) r 2.95 out.  args: -- tag excl [excl ...]"""
import bpy, math, sys
from mathutils import Vector
F = 1.0200238725679893; SH = 1.5017904043197632
a = sys.argv[sys.argv.index("--") + 1:]; tag = a[0]
QF = 18.0 + .30 / 1.02002
DC = Vector((53.3 * F - SH, 21.25 * F)); DR = 2.95 * F
deps = bpy.context.evaluated_depsgraph_get()
for ex in map(float, a[1:]):
    X0, X1, Z0, Z1 = 48 * F - SH, 56 * F - SH, (QF + ex) * F, 29 * F
    print(f"== {tag} exclude {a[1 + list(map(float, a[1:])).index(ex)]}")
    for L in "LR":
        ev = bpy.data.objects[f"{L} rear quarter"].evaluated_get(deps); me = ev.to_mesh(); M = ev.matrix_world
        N = [(M.to_3x3() @ p.normal).normalized() for p in me.polygons]; C = [M @ p.center for p in me.polygons]
        E = {}
        for i, p in enumerate(me.polygons):
            for k in p.edge_keys: E.setdefault(k, []).append(i)
        skin = lambda i: abs(N[i].y) >= .7 and X0 <= C[i].x <= X1 and Z0 <= C[i].z <= Z1 and (Vector((C[i].x, C[i].z)) - DC).length > DR
        J = [math.degrees(N[f[0]].angle(N[f[1]])) for f in E.values() if len(f) == 2 and skin(f[0]) and skin(f[1])]
        n = sum(1 for i in range(len(N)) if skin(i))
        print(f"{L} over2 {sum(j > 2 for j in J)} max {max(J, default=0)} n {n}")
        ev.to_mesh_clear()
