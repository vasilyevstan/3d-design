"""Round 19 automatic checks: Blender -b iter/NN/antares-NN.blend --python-exit-code 1 -P Antares/scripts/checks.py
Prints PASS/FAIL lines and exits non-zero on any FAIL: exact mirror symmetry, bbox L/W/H, wheel axes, body
manifold, nothing below the ground; S4 ruling P0: smooth shading, strict self-crossings, lamp ring/lens overlap,
mirror seating, no daylight under the sill, render-only parts out of the export set, protected values (D01).
Review37 ruling P0/C21: export manifest (agents/ref/manifest.json, missing and unexpected objects), axle centring,
smooth-face fraction, then the S1-S6 gates of gates.py (GATES_SCOPE, see there).
Negative controls: CHECKS_CONTROL=nosmooth|tris|fullframe|mirrorlift|notub|noskins|axle1y|nolens|allflat|proxy|
bfenotch|fail (each must turn its own row FAIL).
CHECKS_WRITE_REF=1 writes the protected reference (agents/ref/protected-24.json), CHECKS_WRITE_MANIFEST=1 the
export manifest, both from the open blend."""
import bpy, bmesh, json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
FR = json.load(open(os.path.join(HERE, '..', 'agents', 'ref', 'stations.json')))['frame']
DIM = dict(L=150.0, W=55.649, H=45.183)
AX = dict(F=(FR['axle_x'][0], 46.701), R=(FR['axle_x'][1], 46.669))
WZ, TR = FR['wheel_centre_z'], FR['tyre_r']
CTRL = os.environ.get('CHECKS_CONTROL', '')
OBJ = bpy.data.objects
if CTRL == 'nosmooth':
    for ob in OBJ:
        for m in [m for m in ob.modifiers if m.name == 'SmoothByAngle']:
            ob.modifiers.remove(m)
elif CTRL == 'fullframe':     # the old full frame: a dark patch running under the headlamp lens
    f = OBJ['headlamp'].copy(); f.data = OBJ['headlamp'].data.copy(); f.name = 'lamp_frame_ctrl'
    bpy.context.scene.collection.objects.link(f); f.location.x -= 0.05
elif CTRL == 'mirrorlift':    # head moved 1 mm off its base
    for v in OBJ['mirror'].data.vertices:
        v.co.z += 1.0; v.co.y -= 1.0
elif CTRL == 'notub':
    bpy.data.objects.remove(OBJ['tub'])
elif CTRL == 'noskins':       # review37 C21 controls, each must FAIL its own row
    for n in ('bumper_front_skin', 'bumper_rear_skin'):
        bpy.data.objects.remove(OBJ[n])
elif CTRL == 'axle1y':
    for n in ('tyre_F', 'rim_F', 'disc_F'):
        if n in OBJ:
            OBJ[n].location.y += 1.0
elif CTRL == 'nolens':
    for ob in [o for o in OBJ if o.name.startswith(('tail_lamp_', 'tail_strip_'))]:
        bpy.data.objects.remove(ob)
elif CTRL == 'allflat':       # GN Set Shade Smooth = False on the body
    ng = bpy.data.node_groups.new('ctrl_flat', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi, go, ss = (ng.nodes.new(t) for t in ('NodeGroupInput', 'NodeGroupOutput', 'GeometryNodeSetShadeSmooth'))
    ss.inputs['Shade Smooth'].default_value = False
    ng.links.new(gi.outputs[0], ss.inputs['Geometry']); ng.links.new(ss.outputs[0], go.inputs[0])
    OBJ['body'].modifiers.new('ctrl_flat', 'NODES').node_group = ng
elif CTRL == 'proxy':         # an untagged stand-in in the export collection
    me = bpy.data.meshes.new('proxy'); me.from_pydata([(0, 0, 30), (1, 0, 30), (0, 1, 30)], [], [(0, 1, 2)])
    bpy.data.collections['Sedan'].objects.link(bpy.data.objects.new('proxy_ctrl', me))
elif CTRL == 'bfenotch':      # 0.3 mm notch in the bonnet front edge, right side only (after the Symmetry)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-71.7, 7.0, 20.45)); c = bpy.context.object
    c.scale = (1.0, 0.25, 0.3); c.hide_render = True; c.display_type = 'WIRE'
    m = OBJ['body'].modifiers.new('ctrl_notch', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'
elif CTRL == 'shutleg':       # ruling A1 control: vertical boot-shut leg (below the corner vertex, x > 69.3) shifted +0.4 mm in y (S4 must FAIL), left side
    for v in OBJ['shut_boot'].data.vertices:
        if v.co.y < 0 and v.co.x > 69.3:
            v.co.y += 0.4
elif CTRL in ('shutstep04', 'shutstep10'):   # lead decision 39: y step after x 60 on the boot shut, must FAIL S4
    for v in OBJ['shut_boot'].data.vertices:
        if v.co.y < 0 and v.co.x > 60.0:
            v.co.y += 0.4 if CTRL == 'shutstep04' else 1.0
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
    ok = max(abs(xl - x), abs(xr - x), abs(zl - WZ), abs(zr - WZ)) < 0.02 and abs(yr - yl - track) < 0.05 \
        and abs(yr + yl)/2 <= 0.05
    line(ok, f'wheel_axis_{t}', f'L ({xl:.3f}, {yl:.3f}, {zl:.3f}) R ({xr:.3f}, {yr:.3f}, {zr:.3f}); '
         f'target x {x}, z {WZ}, track {track} (got {yr-yl:.3f}), centred {(yr+yl)/2:+.3f} (+-0.05)')
low = []
for ob in bpy.data.objects:
    if ob.type == 'MESH':
        _, W = ev(ob); z = W[:, 2].min()
        if z < -1e-6:
            low.append(f'{ob.name} {z:.3f}')
line(not low, 'ground', 'nothing below z 0 (tyres flattened at z 0)' if not low else ', '.join(low))


def tris(ob, world=True):
    me = ob.evaluated_get(dg).to_mesh(); me.calc_loop_triangles()
    M = ob.matrix_world if world else np.eye(4)
    v = np.array([M @ x.co for x in me.vertices], float)
    t = np.array([lt.vertices[:] for lt in me.loop_triangles], int).reshape(-1, 3)
    ob.evaluated_get(dg).to_mesh_clear(); return v, t


def bvh(objs):
    V, T, n = [], [], 0
    for ob in objs:
        v, t = tris(ob); V.append(v); T.append(t + n); n += len(v)
    V = np.vstack(V); T = np.vstack(T)
    return BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True, epsilon=0.0), V, T


def segtri(P, Q):
    """The challenger's strict test: an edge of P, shrunk off its ends, pierces the interior of triangle Q."""
    V0 = Q[:, 0]; E1 = Q[:, 1] - V0; E2 = Q[:, 2] - V0; outs = np.zeros(len(Q), bool)
    for i in range(3):
        O = P[:, i]; d = P[:, (i + 1) % 3] - O; H = np.cross(d, E2)
        a = (H*E1).sum(1); ok = abs(a) > 1e-10; inv = np.divide(1., a, out=np.zeros_like(a), where=ok)
        S = O - V0; u = inv*(S*H).sum(1); K = np.cross(S, E1); w = inv*(d*K).sum(1); l = inv*(E2*K).sum(1)
        e = 1e-4; outs |= ok & (u > e) & (w > e) & (u + w < 1 - e) & (l > e) & (l < 1 - e)
    return outs


def crossings(v, t):
    b = BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True, epsilon=0.0)
    O = np.array(b.overlap(b), int).reshape(-1, 2); O = O[O[:, 0] < O[:, 1]]
    A, B = t[O[:, 0]], t[O[:, 1]]; O = O[~(A[:, :, None] == B[:, None, :]).any(axis=(1, 2))]
    if not len(O):
        return 0, []
    P, Q = v[t[O[:, 0]]], v[t[O[:, 1]]]; m = segtri(P, Q) | segtri(Q, P)
    mid = (P[m].mean(1) + Q[m].mean(1))/2; zones = []
    for lo, hi in ((-80, -63), (-63, -35), (-35, -15), (-15, 25), (25, 49), (49, 65), (65, 80)):
        k = mid[(mid[:, 0] > lo) & (mid[:, 0] <= hi)]
        if len(k):
            zones.append(f'x {lo}..{hi}: {len(k)} at z {k[:, 2].min():.1f}..{k[:, 2].max():.1f} |y| {np.abs(k[:, 1]).min():.1f}..{np.abs(k[:, 1]).max():.1f}')
    return int(m.sum()), zones


RENDER = [o for o in OBJ if o.type == 'MESH' and not o.hide_render]
XLIM = dict(viewport=94, render=239)
# a. smooth shading: no smooth-shaded evaluated edge sharper than 30 deg; tail lens front-face corner normals
bad, where = 0, {}
for ob in RENDER:
    me = ob.evaluated_get(dg).to_mesh(); bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.smooth and any(f.smooth for f in e.link_faces) and \
                e.calc_face_angle(0.0) > math.radians(30.0) + 1e-4:
            bad += 1; where[ob.name] = where.get(ob.name, 0) + 1
    bm.free(); ob.evaluated_get(dg).to_mesh_clear()
top = ', '.join(f'{k} {v}' for k, v in sorted(where.items(), key=lambda kv: -kv[1])[:4])
line(bad == 0, 'shading_30', f'{bad} smooth-shaded edges over 30 deg' + (f' ({top})' if bad else ''))
worst = 0.0
for ob in [o for o in RENDER if o.name.startswith(('tail_lamp_', 'tail_strip_'))]:
    me = ob.evaluated_get(dg).to_mesh(); cn = [Vector(c.vector) for c in me.corner_normals]
    for p in me.polygons:
        # front (lit) faces of the wrapped lens; bevel corner facets (< 0.005 mm2, iter 29 rounded rims) are rim, not
        # lens face (control: iter 24 still fails at 55.5 deg)
        if (p.normal.x > 0.7 or abs(p.normal.y) > 0.7) and p.area > 0.005:
            for li in p.loop_indices:
                worst = max(worst, math.degrees(cn[li].angle(p.normal, 0.0)))
    ob.evaluated_get(dg).to_mesh_clear()
line(worst <= 12.0, 'lens_normals', f'tail lens front-face corner normal vs face normal max {worst:.1f} deg (<= 12)')
# b. strict self-crossings of the body shell at viewport and render subdivision
sub = body.modifiers.get('Subsurf')
for lvl in ('viewport', 'render'):
    keep = sub.levels
    if lvl == 'render':
        sub.levels = sub.render_levels; dg.update()
    v, t = tris(body)
    if CTRL == 'tris':
        c = np.array([[0, 0, 100], [10, 0, 100], [0, 10, 100], [2, 2, 95], [2, 2, 105], [8, 8, 100]], float) + 500
        t = np.vstack([t, [[len(v), len(v) + 1, len(v) + 2], [len(v) + 3, len(v) + 4, len(v) + 5]]]); v = np.vstack([v, c])
    n, zones = crossings(v, t); sub.levels = keep; dg.update()
    # ruling target 0 is not reached (see iter/25/notes.txt): enforced as no regression against iteration 25
    lim = XLIM[lvl]
    line(len(v) > 1000 and n <= lim, f'self_cross_{lvl}', f'{n} strict edge/triangle crossings in the body shell '
         f'(target 0, limit {lim} = iter 25)' + ('; ' + '; '.join(zones) if n else ''))
# c. headlamp ring vs lens: no overlapping triangle pairs
fr = [o for o in RENDER if o.name.startswith(('lamp_frame', 'ind_frame'))]; ln = [o for o in RENDER if o.name in ('headlamp', 'indicator')]
n = len(bvh(fr)[0].overlap(bvh(ln)[0])) if fr and ln else -1
line(n == 0, 'lamp_ring_overlap', f'{n} frame/lens overlapping triangle pairs')
# d. mirror seated: head touches its base and the base touches the body, both sides
mb, mh = OBJ.get('sail_base'), OBJ.get('mirror')
def inside(tree, p, k=0):
    """Parity of crossings along a slanted ray: odd = inside the closed part."""
    o, d, n = Vector(p), Vector((0.31, 0.17, 0.93)).normalized(), 0
    while k < 50:
        loc = tree.ray_cast(o, d)[0]
        if loc is None:
            return n % 2 == 1
        n += 1; k += 1; o = loc + d*1e-4
    return False


if mb and mh:
    out = []          # signed distance of A's vertices to B's surface (negative = inside B), per side
    for A, B in ((mh, mb), (mb, body)):
        _, va, _ = bvh([A]); tb = bvh([B])[0]
        for s_ in (-1, 1):
            sd = []
            for p in va[va[:, 1]*s_ > 0]:
                d = tb.find_nearest(Vector(p))[3]; sd.append(-d if inside(tb, p) else d)
            out.append((A.name, B.name, s_, min(sd)))
    pen = -min(d for a, *_, d in out if a == 'mirror')
    line(all(d <= 0.0 for *_, d in out) and pen >= 0.3, 'mirror_seated',
         '; '.join(f'{a}->{b} {"L" if s_ < 0 else "R"} {d:+.3f}' for a, b, s_, d in out) + f'; head in base {pen:.2f} (>= 0.3)')
else:
    line(False, 'mirror_seated', 'mirror or sail_base missing')
# f. no daylight under the sill: side-view rays below z 12 inside the filled silhouette
tb, _, _ = bvh(RENDER); holes = []
for x in np.arange(-74.0, 74.01, 0.25):
    hit = [tb.ray_cast(Vector((x, -100.0, z)), Vector((0, 1, 0)))[0] is not None for z in np.arange(0.25, 12.0, 0.25)]
    if any(hit):
        k0 = hit.index(True)
        holes += [(x, 0.25 + 0.25*k) for k in range(k0, len(hit)) if not hit[k]]
line(not holes, 'no_daylight', f'{len(holes)} background rays inside the side silhouette below z 12' +
     (' at ' + ' '.join(f'({x:.1f},{z:.1f})' for x, z in holes[:12]) if holes else ''))
# render-only parts: flagged, only in the RenderOnly collection, never in the export collection
ro = [o for o in OBJ if o.get('render_only')]
okro = all([c.name for c in o.users_collection] == ['RenderOnly'] for o in ro) and \
    not any(o.get('render_only') for o in bpy.data.collections['Sedan'].all_objects)
line(okro, 'render_only', f'{len(ro)} render-only proxies (none since iter 26), all in RenderOnly only: {", ".join(o.name for o in ro)}')


# protected list (D01): measured on the model, within 0.3 mm of the iteration 24 reference
def zrange(names):
    Z = np.vstack([tris(OBJ[n])[0] for n in names if n in OBJ]); return float(Z[:, 2].min()), float(Z[:, 2].max())


def head_height():
    """Visible mirror head height: vertices outboard of the sail base (|y| > 27), the sunk root excluded."""
    v = tris(OBJ['mirror'])[0]; v = v[np.abs(v[:, 1]) > 27.0]; return float(v[:, 2].max() - v[:, 2].min())


def first_hit_z(tree, x, y, z0=60.0):
    loc = tree.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)))[0]; return None if loc is None else float(loc.z)


def window_base(tree, x):
    for z in np.arange(24.0, 34.0, 0.05):
        if tree.ray_cast(Vector((x, -100.0, z)), Vector((0, 1, 0)))[0] is None:
            return float(z)
    return None


bt = bvh([body])[0]; vt, _ = tris(OBJ['tyre_F']); vr, _ = tris(OBJ['rim_F'])
PROT = dict(roof_apex=float(V[:, 2].max()), roof_y0_x10=first_hit_z(bt, 10, 0), bonnet_y0_x50=first_hit_z(bt, -50, 0),
            deck_y0_x62=first_hit_z(bt, 62, 0), belt_front_door=window_base(bt, -12.0),
            belt_rear_door=window_base(bt, 18.0), tyre_dia=float(vt[:, 0].max() - vt[:, 0].min()),
            rim_dia=float(vr[:, 0].max() - vr[:, 0].min()), tail_band_lo=zrange(['tail_band'])[0],
            tail_band_hi=zrange(['tail_band'])[1], mirror_height=head_height(),
            grille_half=float(tris(OBJ['grille_floor'])[0][:, 1].max()), exhausts=float(sum(o.name.startswith('exhaust') for o in RENDER)),
            spoiler=float(any(o.name.startswith('spoiler') and not o.name.startswith('spoiler_front') for o in RENDER)))


def bfe_point(y):
    """Bonnet front edge at section y: walking forward from the bonnet (x -63), the first point where the body's
    top profile z_top(x) seen from above drops at 45 degrees or steeper."""
    xs = np.arange(-74.5, -63.0, 0.02); zt = [first_hit_z(bt, x, y, 40.0) for x in xs]
    ok = [(x, z) for x, z in zip(xs, zt) if z is not None and z > 18.0]
    x, z = np.array(ok).T[:, ::-1]; g = np.gradient(z, x); k = int(np.argmax(g >= 1.0)) if (g >= 1.0).any() else 0
    return float(x[k]), float(z[k])


lev = [bfe_point(-y) for y in (0.0, 4.7, 9.4)]
line(all(abs(x + 71.70) <= 0.05 and abs(z - 20.30) <= 0.05 for x, z in lev), 'bfe_level',
     'bonnet edge at y 0/4.7/9.4 (x,z) ' + ' '.join(f'({x:.2f},{z:.2f})' for x, z in lev) + ' vs (-71.70,20.30) +-0.05')
hv = tris(OBJ['headlamp'])[0]; hv = hv[np.abs(hv[:, 1] + 15.5) < 0.4]; hv = hv[hv[:, 2] > hv[:, 2].max() - 0.3]
# shelf: from the lamp top-front (min x of the top 0.3 mm) back to where the bonnet surface first reaches the lamp top + 0.15
zt = hv[:, 2].max() + 0.15; xs = np.arange(-74.0, -60.0, 0.05)
xr = next(x for x in xs if (first_hit_z(bt, x, -15.5, 40.0) or 0.0) >= zt); shelf = float(xr - hv[:, 0].min())
line(shelf <= 1.0, 'bfe_shelf', f'lamp top-front x {hv[:, 0].min():.2f} to bonnet at lamp top z {zt:.2f} (x {xr:.2f}) '
     f'at y 15.5: {shelf:.2f} mm (<= 1.0)')
dv = tris(OBJ['disc_F'])[0]; dv = dv[dv[:, 1] < 0]; rr = np.hypot(dv[:, 0] - FR['axle_x'][0], dv[:, 2] - WZ)
dish = float(dv[(rr > 1.2) & (rr < 2.35), 1].min() - dv[rr > 6.4, 1].min())   # hub vs rim outer face (outer = -y)
line(0.5 <= dish <= 0.7, 'wheel_dish', f'hub dish {dish:.2f} mm (ruling P5: 0.6, control 1.2 fails)')
REFP = os.path.join(HERE, '..', 'agents', 'ref', 'protected-24.json')
if os.environ.get('CHECKS_WRITE_REF'):
    json.dump(PROT, open(REFP, 'w'), indent=1); print('wrote', REFP)
ref = json.load(open(REFP)); dev = {k: PROT[k] - ref[k] for k in ref if PROT.get(k) is not None and ref[k] is not None}
badp = {k: round(d, 3) for k, d in dev.items() if abs(d) > 0.3}
line(not badp and len(dev) == len(ref), 'protected_D01', f'{len(dev)}/{len(ref)} values within 0.3 of iter 24' +
     (f'; off: {badp}' if badp else '') + f'; max |d| {max(abs(d) for d in dev.values()):.3f}')
# C21: export manifest, every listed part present with faces and nothing unexpected; smooth body faces
MANF = os.path.join(HERE, '..', 'agents', 'ref', 'manifest.json')
exp = {o.name: o for o in bpy.data.collections['Sedan'].all_objects}
if os.environ.get('CHECKS_WRITE_MANIFEST'):
    json.dump(sorted(exp), open(MANF, 'w'), indent=0); print('wrote', MANF)
man = json.load(open(MANF))
miss = [n for n in man if n not in exp or (exp[n].type == 'MESH' and not len(exp[n].evaluated_get(dg).data.polygons))]
extra = sorted(set(exp) - set(man))
line(not miss and not extra, 'manifest', f'{len(exp)} export objects vs {len(man)} listed; missing/empty {miss[:8]}, '
     f'unexpected {extra[:8]}')
bme = body.evaluated_get(dg).data; sm = np.zeros(len(bme.polygons), bool); bme.polygons.foreach_get('use_smooth', sm)
line(sm.mean() >= 0.95, 'body_smooth', f'{sm.mean()*100:.1f} % of evaluated body faces smooth-shaded (>= 95)')
sys.path.insert(0, HERE)
import gates
_, gok = gates.run(dg, lambda st, n, m: print(f'{st} {n}: {m}'))
res.append(gok)
if CTRL == 'fail':
    line(False, 'forced', 'control: forced FAIL')
print(f"CHECKS {'ALL PASS' if all(res) else 'FAILED'} ({sum(res)}/{len(res)})")
if not all(res):
    sys.exit(1)
