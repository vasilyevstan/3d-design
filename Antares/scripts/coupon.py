"""Full-size captive-hardware coupons; local only. Run with factory-startup:

  blender -b --factory-startup --python-exit-code 1 --python Antares/scripts/coupon.py

The nine independent samples are laid out in columns (0.35 / 0.40 / 0.50 mm).
Count the one/two/three raised bars on the fixed grips after separating them.
Front row: vertical door. Middle: two-station lid (the reversed 0.40 sample
is a 53-degree bonnet; outer columns are 52-degree boots). Back: wheel.
Put the supplied flat soles on the bed; do not generate support in a bearing.
Let cool and remove the entire sample before exercising it. On each wheel,
snip the thin link between the outboard post and silver head; do not pull
the post sideways against the axle. Hold the marked grip and turn the
unmarked paddle or tyre gently. These are geometry tests, not print results.

A fourth row holds two lid-on-landing samples (D24): 0.8 ribs and two
1.3 side rails under a 1.2 plate printed 0.24 (one bar) and 0.50 (three
bars) above a fixed landing. Lift each plate from its front overhang with
a fingernail.
Blender 5.2.3 check: 95.80 x 88.40 x 19.38 mm; 22 closed, oriented
solids (two per sample), all bed-contacting except the two landing lids. In both directions each door
stops at 34 degrees, the bonnet at 53, and both boots at 52. Named key/
crown contacts are checked at the endpoint, with intersections tested
0.01 degree before/after it and the onset bisected. The maximum measured
nominal production key-to-crown separation at contact was <0.000003 mm
across both rotation signs and all three gaps. The wheel clears 360
degrees, even with its post attached. Do not force any printed stop.
The printer's bridging, elephant foot, backlash and breakaway force,
and collisions with a separate car body, have not been verified by this.
"""

import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import joints as j


def xyz(x, y, z):
    return x, y, z


def block(name, x0, x1, y0, y1, z0, z1):
    return j._box(name, xyz, x0, x1, y0, y1, z0, z1)


def surfaces(objects):
    verts, faces = [], []
    for obj in objects:
        start = len(verts)
        obj.data.calc_loop_triangles()
        verts.extend(v.co.copy() for v in obj.data.vertices)
        faces.extend(tuple(start+i for i in tri.vertices) for tri in obj.data.loop_triangles)
    return verts, faces


def first_hit(fixed, moving, pivot, axis, sign, limit, required, endpoint=None):
    """Check actual triangle intersections at integer degrees, then bisect onset."""
    fverts, ffaces = surfaces(fixed)
    mverts, mfaces = surfaces(moving)
    tree = BVHTree.FromPolygons(fverts, ffaces, all_triangles=True)
    pivot = Vector(pivot)
    def hit(degrees):
        mat = Matrix.Rotation(math.radians(sign*degrees), 3, axis)
        vs = [mat @ (v-pivot) + pivot for v in mverts]
        other = BVHTree.FromPolygons(vs, mfaces, all_triangles=True)
        return bool(tree.overlap(other))
    if endpoint is not None:
        assert not hit(endpoint-0.01) and hit(endpoint+0.01), (axis, sign, endpoint)
    for angle in range(limit+1):
        if hit(angle):
            assert angle > required, (axis, sign, angle, "interference")
            lo, hi = angle-1, angle
            for _ in range(10):
                mid = (lo+hi)/2
                if hit(mid):
                    hi = mid
                else:
                    lo = mid
            if endpoint is not None:
                assert abs((lo+hi)/2-endpoint) < 0.002, (axis, sign, endpoint, lo, hi)
            return f"{lo:.3f}..{hi:.3f}"
    assert endpoint is None, (axis, sign, endpoint, "stop missed")
    return f"none through {limit}"


def stop_contacts(fixed, moving, pivot, axis, angle):
    """Classify exact-endpoint pairs; coplanar contact need not cross a triangle."""
    pivot, rot = Vector(pivot), Matrix.Rotation(math.radians(angle), 3, axis)
    def tree(obj, turn):
        vs, fs = surfaces([obj])
        if turn:
            vs = [rot @ (v-pivot)+pivot for v in vs]
        return BVHTree.FromPolygons(vs, fs, all_triangles=True), vs
    movers = [(m, *tree(m, True)) for m in moving]
    seen_f, seen_m = set(), set()
    for f in fixed:
        ft, fv = tree(f, False)
        for m, mt, mv in movers:
            if (ft.overlap(mt) or any(ft.find_nearest(v, 0.00005)[0] is not None for v in mv)
                    or any(mt.find_nearest(v, 0.00005)[0] is not None for v in fv)):
                assert "stop" in f.name and "stop" in m.name, (angle, f.name, m.name)
                seen_f.add(f.name)
                seen_m.add(m.name)
    assert seen_f == {f.name for f in fixed if 'stop' in f.name} and seen_f, (angle, seen_f)
    assert seen_m == {m.name for m in moving if 'stop' in m.name} and seen_m, (angle, seen_m)


def stopped_sweep(fixed, moving, pivot, axis, sign, target, named=False):
    for hand in (-sign, sign):
        onset = first_hit(fixed, moving, pivot, axis, hand, target+1, target-1, target)
        if named:
            stop_contacts(fixed, moving, pivot, axis, hand*target)
    return onset


def marks(base, count, mx, my, top):
    marks = [block("Raised gap index", mx+(n-(count-1)/2)*1.45-0.34,
                   mx+(n-(count-1)/2)*1.45+0.34, my-1.42, my+1.42,
                   top-0.19, top+0.55) for n in range(count)]
    return j._fuse(base, *marks)


def bodies():
    parts = defaultdict(list)
    def add(obj, group, colour):
        assert colour in {'black', 'silver'} and group in {'fixed', 'moving'}
        parts[group].append(obj)
    return parts, add


def door(g, count):
    z = 4.80
    parts, add = bodies()
    j.door_joint(add, "moving", 0, 0, z, 1, g)
    pivot = (0, 0, z)
    onset = stopped_sweep(parts['fixed'], parts['moving'], pivot, 'Z', 1, 34, named=True)
    grip = block("door hold", -11.60, -3.36, -3.40, 3.40, 0, 2.40)
    fixed = marks(j._fuse(*parts['fixed'], grip), count, -8.1, 0, 2.40)
    panel = block("door operate", 1.65, 13.40, -0.70, 1.50, 0, 10.80)
    # Independent moving toe starts on the bed inside the open side of the
    # fork. It gives the sleeve another foundation without tying it to the pin.
    toe = block("door sole", 0.15, 1.25, -2.22, -1.70, 0, z-3.20+g+0.42)
    moving = j._fuse(*parts['moving'], panel, toe)
    fixture_onset = stopped_sweep([fixed], [moving], pivot, 'Z', 1, 34)
    return fixed, moving, onset, fixture_onset


def lid(g, count):
    z = 2.24
    direction = -1 if count == 2 else 1
    target = 53 if direction < 0 else 52
    def piece(name, x0, x1, *rest):
        if direction < 0:
            x0, x1 = -x1, -x0
        return block(name, x0, x1, *rest)
    parts, add = bodies()
    j.lid_joint(add, "moving", 0, z, direction, g)
    pivot = (0, 0, z)
    onset = stopped_sweep(parts['fixed'], parts['moving'], pivot, 'Y', -direction, target, named=True)
    bridge = piece("lid fixed crossbar", -6.4, -3.36, -16.10, 16.10, 0, z+0.35)
    grip = piece("lid hold", -12.0, -5.75, -3.4, 3.4, 0, z+0.35)
    feet = []
    for yc in (-12, 12):
        for w0, w1 in ((-3.97, -2.64), (2.64, 3.97)):
            feet.append(piece("lid cheek foot", -4.5, 0.25, yc+w0, yc+w1, 0, z-0.67))
    fixed = marks(j._fuse(bridge, *parts['fixed'], grip, *feet),
                  count, -9.05*direction, 0, z+0.35)
    cross = piece("lid movable crossbar", 3.02, 6.40, -15.1, 15.1, 0, z+1.65)
    handle = piece("lid lift", 5.85, 13.80, -3.2, 3.2, 0, z+1.65)
    moving = j._fuse(cross, *parts['moving'], handle)
    fixture_onset = stopped_sweep([fixed], [moving], pivot, 'Y', -direction, target)
    return fixed, moving, onset, fixture_onset


def wheel(g, count):
    z = 9.60
    parts, add = bodies()
    j.wheel_joint(add, "moving", 0, 0, z, 1, g)
    pivot = (0, 0, z)
    onset = first_hit(parts['fixed'], parts['moving'], pivot, 'Y', 1, 360, 360)
    def wheel_frame(u, v, a):
        return u, a, z+v
    # Same 5.8-mm rim width and R3.75 empty bore as the vehicle interface.
    rim = j._turn("wheel hand rim", wheel_frame,
                  [(-2.90, 3.75), (-2.90, 9.78), (2.90, 9.78), (2.90, 3.75)],
                  floor=-z)
    moving = j._fuse(parts['moving'][0], rim)
    pedestal = block("wheel inner pedestal", -2.75, 2.75, -6.60, -3.57, 0, z+0.5)
    grip = block("wheel hold", -3.60, 3.60, -13.1, -6, 0, 2.40)
    j.wheel_print_stem(add, "moving", 0, 0, z, 1)
    fixed = marks(j._fuse(parts['fixed'][0], pedestal, grip, parts['fixed'][1]),
                  count, 0, -9.88, 2.4)
    fixture_onset = first_hit([fixed], [moving], pivot, 'Y', 1, 360, 360)
    return fixed, moving, onset, fixture_onset


def landing(g, count):
    """Lid-on-landing sample (D22-D24): 0.8 ribs capped by two 1.3 side rails under a 1.2 lid plate,
    printed g above a fixed landing. The rails stand for the ~12 mm boot rail-on-landing spans.
    The plate overhangs the base by 1.5 mm at its front for a fingernail peel."""
    top = 2.0
    fixed = marks(block("landing base", 0, 30.0, -6.0, 6.0, 0, top), count, 26.0, 0, top)
    ribs = [block("landing rib", x, x+0.8, -5.0, 5.0, top+g, top+g+1.0) for x in (1.0+2.7*k for k in range(8))]
    rails = [block("landing rail", 1.0, 20.7, a, a+1.3, top+g, top+g+1.0) for a in (-5.3, 4.0)]
    moving = j._fuse(block("landing lid", -1.5, 21.2, -5.5, 5.5, top+g+0.8, top+g+2.0), *ribs, *rails)
    return fixed, moving


def check_solid(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    try:
        assert bm.verts and all(e.is_manifold and e.is_contiguous for e in bm.edges), obj.name
        assert all(f.calc_area() > 0.0000001 for f in bm.faces), obj.name
        vol = bm.calc_volume(signed=True)
        assert vol > 0.01, (obj.name, vol)
        bm.verts.ensure_lookup_table()
        todo, seen = [bm.verts[0]], set()
        while todo:
            p = todo.pop()
            if p not in seen:
                seen.add(p)
                todo.extend(e.other_vert(p) for e in p.link_edges)
        assert len(seen) == len(bm.verts), (obj.name, "disconnected mesh")
    finally:
        bm.free()
    return vol


def readback(path):
    """Check the actual binary STL, including welded topology and winding."""
    data = path.read_bytes()
    n = struct.unpack_from('<I', data, 80)[0]
    assert len(data) == 84+50*n
    faces, incidence = [], defaultdict(list)
    for i in range(n):
        values = struct.unpack_from('<12fH', data, 84+50*i)
        a, b, c = (tuple(values[k:k+3]) for k in (3, 6, 9))
        assert len({a, b, c}) == 3, ("collapsed STL triangle", i)
        assert (Vector(b)-Vector(a)).cross(Vector(c)-Vector(a)).length > 1e-8, i
        faces.append((a, b, c))
        for p, q in ((a, b), (b, c), (c, a)):
            edge = (p, q) if p < q else (q, p)
            incidence[edge].append((i, p < q))
    adjacency = [[] for _ in faces]
    for edge, pair in incidence.items():
        assert len(pair) == 2 and pair[0][1] != pair[1][1], ("open/unoriented STL edge", edge, pair)
        (a, _), (b, _) = pair
        adjacency[a].append(b)
        adjacency[b].append(a)
    unseen, sizes, soles = set(range(n)), [], []
    while unseen:
        todo = [unseen.pop()]
        size = 0
        sole = 0.0
        while todo:
            a = todo.pop()
            size += 1
            p, q, r = faces[a]
            if p[2] == q[2] == r[2] == 0:
                sole += (Vector(q)-Vector(p)).cross(Vector(r)-Vector(p)).length/2
            for b in adjacency[a]:
                if b in unseen:
                    unseen.remove(b)
                    todo.append(b)
        sizes.append(size)
        soles.append(sole)
    floating = sum(s == 0 for s in soles)   # the two landing lids rest on their landings, not the bed
    assert len(sizes) == 22 and floating == 2 and min(s for s in soles if s) > 10, (len(sizes), soles)
    extrema = [(min(p[k] for f in faces for p in f), max(p[k] for f in faces for p in f))
               for k in range(3)]
    dims = tuple(round(hi-lo, 3) for lo, hi in extrema)
    assert max(abs(a-b) for a, b in zip(dims, (95.8, 88.40, 19.38))) < 0.01, dims
    print(f"STL: {len(sizes)} closed oriented components, {n} triangles, {dims} mm; "
          f"smallest bed sole {min(s for s in soles if s):.1f} mm²; {floating} lids rest on landings")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 0.001
    for col, gap in enumerate((0.35, 0.40, 0.50)):
        for func, y in ((door, 5), (lid, 30), (wheel, 66)):
            fixed, moving, onset, assembled = func(gap, col+1)
            for obj, role in ((fixed, "fixed"), (moving, "moving")):
                obj.name = f"{func.__name__} {gap:.2f} {role}"
                check_solid(obj)
                obj.data.transform(Matrix.Translation((13+35*col, y, 0)))
            print(f"{func.__name__:5s} {gap:.2f}: first positive opening intersection "
                  f"in degrees, hardware={onset}; fixture={assembled}", flush=True)
    for gap, count, x in ((0.24, 1, 4), (0.50, 3, 40)):
        for obj, role in zip(landing(gap, count), ("fixed", "moving")):
            obj.name = f"landing {gap:.2f} {role}"
            check_solid(obj)
            obj.data.transform(Matrix.Translation((x, 84, 0)))
    path = HERE.parent / 'stl' / 'coupon' / 'coupon.stl'
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.stl_export(filepath=str(path), ascii_format=False,
                          use_scene_unit=False, apply_modifiers=False)
    readback(path)


if __name__ == '__main__':
    main()
